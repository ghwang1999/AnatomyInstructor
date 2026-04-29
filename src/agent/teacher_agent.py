import math
from dataclasses import dataclass, field
from pathlib import Path
from datetime import datetime

from openai import OpenAI
import yaml

from app_logging import get_logger
from agent.state import AgentState, TeachingStage
from cases.schema import TeachingCase
from config.schema import AppConfig
from knowledge.models import KnowledgeBase
from llm.dashscope_client import DashScopeLLMClient
from retrieval.hybrid import hybrid_search

logger = get_logger(__name__)

DEFAULT_PROMPT_CONFIG = {
    "system": {
        "base": (
            "你是翻转课堂解剖学教师。请严格围绕当前节点目标回复，避免发散。"
            "输出最多三段：肯定一句、核心讲解一句、下一步一句。"
            "若学生已达评分阈值，请简短总结后推进下一节点。"
        )
    },
    "node_guide": {
        "user_template": (
            "当前案例: {case_name}\n"
            "当前节点: {node_title}\n目标: {node_goal}\n提示: {node_hint}\n参考答案: {reference_answers}\n\n"
            "评分阈值: {threshold:.2f}\n"
            "当前相似度: {current_similarity:.4f}\n"
            "评分状态: {score_status}\n\n"
            "学生回答: {student_answer}\n\n"
            "可用RAG上下文:\n{context}\n\n"
            "请给出简短、聚焦、可推进的教学回复。"
        )
    },
}


@dataclass
class TeacherAgent:
    config: AppConfig
    case_data: TeachingCase
    kb: KnowledgeBase
    llm: DashScopeLLMClient
    state: AgentState = field(default_factory=AgentState)
    trace_items: list[dict] = field(default_factory=list)
    _embedding_client: OpenAI = field(init=False, repr=False)
    _prompt_config: dict = field(init=False, repr=False)

    def _load_prompt_config(self) -> dict:
        prompt_file = Path.cwd() / "prompts" / "teacher_prompt.yaml"
        if not prompt_file.exists():
            return DEFAULT_PROMPT_CONFIG
        try:
            parsed = yaml.safe_load(prompt_file.read_text(encoding="utf-8")) or {}
        except Exception:
            logger.exception("提示词配置加载失败，回退默认配置 file=%s", prompt_file)
            return DEFAULT_PROMPT_CONFIG
        system_base = parsed.get("system", {}).get("base")
        node_template = parsed.get("node_guide", {}).get("user_template")
        if not system_base or not node_template:
            logger.warning("提示词配置缺少关键字段，回退默认配置 file=%s", prompt_file)
            return DEFAULT_PROMPT_CONFIG
        return parsed

    def __post_init__(self) -> None:
        self._embedding_client = OpenAI(api_key=self.config.llm.api_key, base_url=self.config.llm.base_url)
        self._prompt_config = self._load_prompt_config()
        node_count = len(self.case_data.knowledge_nodes)
        if len(self.state.node_scores) != node_count:
            self.state.node_scores = [0.0] * node_count
        if len(self.state.node_similarities) != node_count:
            self.state.node_similarities = [0.0] * node_count
        if len(self.state.node_best_ref_index) != node_count:
            self.state.node_best_ref_index = [-1] * node_count
        if len(self.state.completed_nodes) != node_count:
            self.state.completed_nodes = [False] * node_count
        if len(self.state.node_start_times) != node_count:
            self.state.node_start_times = [None] * node_count
        if len(self.state.node_durations) != node_count:
            self.state.node_durations = [None] * node_count

    def _format_context(self, question: str) -> str:
        hits = hybrid_search(
            kb=self.kb,
            query=question,
            bm25_top_k=self.config.retrieval.bm25_top_k,
            vector_top_k=self.config.retrieval.vector_top_k,
        )
        self.trace_items = [
            {"chunk_id": h.chunk_id, "source": h.source, "score": h.score, "text": h.text[:180]}
            for h in hits[:8]
        ]
        context = "\n\n".join(f"[{h.chunk_id}|{h.source}|{h.score:.4f}] {h.text}" for h in hits[:8])
        logger.info(
            "混合检索完成 query 预览=%r 命中数=%s trace 条数=%s",
            question[:200] + ("…" if len(question) > 200 else ""),
            len(hits),
            len(self.trace_items),
        )
        return context

    def _advance_stage_if_needed(self) -> None:
        if self.state.stage != TeachingStage.NODE_GUIDE:
            return
        if self.state.current_node_index >= len(self.case_data.knowledge_nodes):
            self.state.stage = TeachingStage.SUMMARY

    def _cosine_similarity(self, left: list[float], right: list[float]) -> float:
        left_norm = math.sqrt(sum(v * v for v in left))
        right_norm = math.sqrt(sum(v * v for v in right))
        if left_norm == 0 or right_norm == 0:
            return 0.0
        return sum(l * r for l, r in zip(left, right)) / (left_norm * right_norm)

    def _score_similarity(self, student_text: str, reference_answers: list[str]) -> tuple[float, int]:
        student = student_text.strip()
        refs = [r.strip() for r in reference_answers if r.strip()]
        if not student or not refs:
            return 0.0, -1
        resp = self._embedding_client.embeddings.create(
            model=self.config.models.embedding,
            input=[student, *refs],
        )
        vectors = [d.embedding for d in resp.data]
        student_vec = vectors[0]
        ref_vecs = vectors[1:]
        best_index = -1
        best_similarity = 0.0
        for idx, ref_vec in enumerate(ref_vecs):
            sim = self._cosine_similarity(student_vec, ref_vec)
            if sim > best_similarity:
                best_similarity = sim
                best_index = idx
        return max(0.0, min(1.0, best_similarity)), best_index

    def _update_score_from_student_answer(self, student_text: str) -> None:
        idx = self.state.current_node_index
        if idx < 0 or idx >= len(self.case_data.knowledge_nodes):
            return
        node = self.case_data.knowledge_nodes[idx]
        similarity, best_ref = self._score_similarity(student_text, node.reference_answers)
        threshold = self.config.teaching.score_similarity_threshold

        # 评分逻辑：达到阈值即满分（100分），低于阈值按比例缩放
        if similarity >= threshold:
            score = 100.0
        else:
            # 线性缩放：0~threshold 映射到 0~100
            score = round(similarity / threshold * 100, 1)

        self.state.node_similarities[idx] = similarity
        self.state.node_best_ref_index[idx] = best_ref
        self.state.node_scores[idx] = score
        logger.info(
            "评分更新 node=%s similarity=%.4f threshold=%.4f score=%.1f best_ref_index=%s",
            node.title,
            similarity,
            threshold,
            score,
            best_ref,
        )

    def _is_node_completed(self, node_index: int) -> bool:
        if node_index < 0 or node_index >= len(self.case_data.knowledge_nodes):
            return False
        return self.state.node_similarities[node_index] >= self.config.teaching.score_similarity_threshold

    def _move_to_next_node(self) -> str:
        current_idx = self.state.current_node_index
        transition = ""
        if 0 <= current_idx < len(self.case_data.knowledge_nodes):
            self.state.completed_nodes[current_idx] = True
            # 计算当前节点耗时
            start_time = self.state.node_start_times[current_idx]
            if start_time:
                duration = (datetime.now() - start_time).total_seconds()
                self.state.node_durations[current_idx] = duration
            transition = self.case_data.knowledge_nodes[current_idx].transition_prompt.strip()
        self.state.turn_in_node = 0
        self.state.current_node_index += 1
        # 记录下一个节点的开始时间
        if self.state.current_node_index < len(self.case_data.knowledge_nodes):
            self.state.node_start_times[self.state.current_node_index] = datetime.now()
        if self.state.current_node_index >= len(self.case_data.knowledge_nodes):
            self.state.stage = TeachingStage.SUMMARY
            logger.info("流程: 全部节点完成 -> SUMMARY")
        else:
            logger.info(
                "流程: 进入下一知识点 index=%s/%s",
                self.state.current_node_index,
                len(self.case_data.knowledge_nodes),
            )
        return transition

    def _average_score(self) -> float:
        if not self.state.node_scores:
            return 0.0
        completed_count = sum(1 for completed in self.state.completed_nodes if completed)
        if completed_count == 0:
            return 0.0
        completed_scores = [score for score, completed in zip(self.state.node_scores, self.state.completed_nodes) if completed]
        return round(sum(completed_scores) / completed_count, 1)

    def get_progress_snapshot(self) -> dict:
        nodes: list[dict] = []
        for idx, node in enumerate(self.case_data.knowledge_nodes):
            status = "pending"
            if idx < len(self.state.completed_nodes) and self.state.completed_nodes[idx]:
                status = "done"
            elif idx == self.state.current_node_index and self.state.stage == TeachingStage.NODE_GUIDE:
                status = "active"
            duration = None
            if idx < len(self.state.node_durations):
                dur = self.state.node_durations[idx]
                if dur is not None:
                    if dur < 60:
                        duration = f"{dur:.0f}秒"
                    else:
                        minutes = int(dur // 60)
                        seconds = int(dur % 60)
                        duration = f"{minutes}分{seconds}秒"
            nodes.append(
                {
                    "title": node.title,
                    "status": status,
                    "score": self.state.node_scores[idx] if idx < len(self.state.node_scores) else 0.0,
                    "similarity": self.state.node_similarities[idx] if idx < len(self.state.node_similarities) else 0.0,
                    "duration": duration,
                }
            )
        return {
            "nodes": nodes,
            "total_score": self._average_score(),
            "threshold": self.config.teaching.score_similarity_threshold,
        }

    def _build_node_prompts(
        self,
        student_question: str,
        retrieval_query: str | None = None,
        student_answer_for_prompt: str | None = None,
    ) -> tuple[str, str]:
        node = self.case_data.knowledge_nodes[self.state.current_node_index]
        question = student_question.strip()
        query_for_retrieval = (retrieval_query or question).strip()
        if not query_for_retrieval:
            query_for_retrieval = f"{node.title} {node.goal} {node.hint}".strip()
        context = self._format_context(query_for_retrieval)
        current_similarity = self.state.node_similarities[self.state.current_node_index]
        score_status = (
            "已达阈值，可准备推进下一节点"
            if current_similarity >= self.config.teaching.score_similarity_threshold
            else "未达阈值，继续围绕当前节点引导"
        )
        student_answer_text = student_answer_for_prompt or question or "（学生尚未作答）"
        reference_answers_text = "\n".join(
            f"- {answer.strip()}" for answer in node.reference_answers if answer.strip()
        ) or "无"
        system_prompt = self._prompt_config["system"]["base"]
        user_prompt = self._prompt_config["node_guide"]["user_template"].format(
            case_name=self.case_data.case_name,
            node_title=node.title,
            node_goal=node.goal,
            node_hint=node.hint,
            reference_answers=reference_answers_text,
            threshold=self.config.teaching.score_similarity_threshold,
            current_similarity=current_similarity,
            score_status=score_status,
            student_answer=student_answer_text,
            context=context,
        )
        logger.info("node_prompt_built=true reference_answers_exposed=true")
        return system_prompt, user_prompt

    def build_opening_messages(self) -> list[str]:
        if self.state.stage != TeachingStage.OPENING:
            return []
        logger.info("流程: OPENING -> NODE_GUIDE，opening_with_first_node_hint=true")
        self.state.stage = TeachingStage.NODE_GUIDE
        # 记录第一个节点的开始时间
        if self.state.current_node_index < len(self.case_data.knowledge_nodes):
            self.state.node_start_times[self.state.current_node_index] = datetime.now()
        messages = [self.case_data.opening_script]
        if self.state.current_node_index >= len(self.case_data.knowledge_nodes):
            return messages
        node = self.case_data.knowledge_nodes[self.state.current_node_index]
        system_prompt, user_prompt = self._build_node_prompts(
            student_question="",
            retrieval_query=f"{node.title} {node.goal} {node.hint}",
            student_answer_for_prompt="（学生尚未作答，请先给出本节点第一步引导）",
        )
        first_node_hint = "".join(self.llm.chat_stream(system_prompt, user_prompt)).strip()
        if first_node_hint:
            messages.append(first_node_hint)
        return messages

    def reply_stream(self, student_question: str):
        logger.info(
            "reply_stream 开始 case=%s stage=%s node_index=%s turn_in_node=%s 学生问题预览=%r",
            self.case_data.case_name,
            self.state.stage.name,
            self.state.current_node_index,
            self.state.turn_in_node,
            student_question[:300] + ("…" if len(student_question) > 300 else ""),
        )
        score_applied = False
        while True:
            if self.state.stage == TeachingStage.OPENING:
                for opening_msg in self.build_opening_messages():
                    yield opening_msg
                return

            if self.state.stage == TeachingStage.NODE_GUIDE:
                self._advance_stage_if_needed()
                if self.state.stage != TeachingStage.NODE_GUIDE:
                    logger.info("流程: NODE_GUIDE 内推进阶段 -> %s", self.state.stage.name)
                    continue
                student_text = student_question.strip()
                if not student_text:
                    logger.info("流程: NODE_GUIDE 等待学生输入，未构造节点prompt")
                    return
                if not score_applied:
                    self._update_score_from_student_answer(student_question)
                    score_applied = True

                # 检查节点是否完成
                is_completed = self._is_node_completed(self.state.current_node_index)
                if is_completed:
                    logger.info(
                        "流程: 当前节点达到相似度阈值 node_index=%s sim=%.4f threshold=%.4f",
                        self.state.current_node_index,
                        self.state.node_similarities[self.state.current_node_index],
                        self.config.teaching.score_similarity_threshold,
                    )
                    # 检查是否是最后一个节点
                    is_last_node = self.state.current_node_index == len(self.case_data.knowledge_nodes) - 1
                    # 获取transition前先调用LLM给出简短确认（提示词会控制内容为简洁确认）
                    system_prompt, user_prompt = self._build_node_prompts(student_text)
                    node = self.case_data.knowledge_nodes[self.state.current_node_index]
                    logger.info(
                        "流程: NODE_GUIDE 节点完成，调用LLM生成简短确认 节点=%s is_last=%s",
                        node.title,
                        is_last_node,
                    )
                    for piece in self.llm.chat_stream(system_prompt, user_prompt):
                        yield piece

                    # 确认完成后推进到下一节点
                    transition = self._move_to_next_node()
                    if transition:
                        yield "\n\n" + transition

                    # 如果已进入SUMMARY（最后一个节点），改为进入AWAITING_SUMMARY_CONFIRMATION状态
                    if self.state.stage == TeachingStage.SUMMARY:
                        logger.info("流程: 最后节点完成，进入AWAITING_SUMMARY_CONFIRMATION等待前端触发总结")
                        self.state.stage = TeachingStage.AWAITING_SUMMARY_CONFIRMATION
                        return

                    # 否则结束本次调用等待学生输入
                    return

                # 未完成，正常调用LLM生成引导
                system_prompt, user_prompt = self._build_node_prompts(student_text)
                node = self.case_data.knowledge_nodes[self.state.current_node_index]
                logger.info(
                    "流程: NODE_GUIDE 调用 LLM 节点=%s max_turns=%s",
                    node.title,
                    self.config.teaching.max_turns_per_node,
                )
                for piece in self.llm.chat_stream(system_prompt, user_prompt):
                    yield piece

                self.state.turn_in_node += 1
                logger.info(
                    "流程: NODE_GUIDE 本轮结束 turn_in_node=%s/%s",
                    self.state.turn_in_node,
                    self.config.teaching.max_turns_per_node,
                )
                if self.state.turn_in_node >= self.config.teaching.max_turns_per_node:
                    transition = self._move_to_next_node()
                    if transition:
                        yield "\n\n" + transition
                    student_question = ""
                    continue
                return

            if self.state.stage == TeachingStage.SUMMARY:
                logger.info("流程: SUMMARY -> CLASS_END，输出总结脚本并继续下课")
                self.state.stage = TeachingStage.CLASS_END
                yield self.case_data.summary_script
                continue

            if self.state.stage == TeachingStage.CLASS_END:
                logger.info("流程: CLASS_END -> DONE，输出下课脚本")
                self.state.stage = TeachingStage.DONE
                yield self.case_data.closing_script
                return

            logger.info("流程: 已结束 DONE，返回固定结束语")
            yield "本次课程已结束。"
            return

    def reply(self, student_question: str) -> str:
        return "".join(self.reply_stream(student_question))


class TeacherAgentBuilder:
    def __init__(self, config: AppConfig, kb: KnowledgeBase, case_data: TeachingCase) -> None:
        self._config = config
        self._kb = kb
        self._case_data = case_data

    def build(self) -> TeacherAgent:
        llm = DashScopeLLMClient(
            api_key=self._config.llm.api_key,
            base_url=self._config.llm.base_url,
            model_name=self._config.llm.chat_model,
        )
        return TeacherAgent(config=self._config, case_data=self._case_data, kb=self._kb, llm=llm)
