# 模块概述

## 分层结构

- `config`：配置 schema 与加载器，提供默认参数入口。
- `cases`：教学案例结构定义与 markdown 解析。
- `corpus`：语料读取抽象、格式 reader 与 chunk 切分。
- `knowledge`：知识库构建（BM25 + Chroma）与查询门面，按 `case_id` 隔离索引。
- `converters`：文档转换器，支持将 PDF、Word 等格式转换为 Markdown。
- `retrieval`：混合检索、精确匹配、深入阅读抽象工具。
- `llm`：DashScope 兼容客户端封装。
- `agent`：流程化教学状态机与回复编排。
- `ui`：Streamlit 交互界面。
- `scripts/convert_documents.py`：Word/PDF 到 Markdown 转换工具脚本。
- `main.py`：根目录统一命令行入口，支持 `python main.py` 直跑模式。
- `src/cli.py`：CLI 参数解析与调度实现。
- `app_logging`：统一 Logger 前缀 `anatomy_instructor.*`；流程与 LLM 分文件，stderr 仅镜像流程日志。

## 日志

- 目录：项目根下 `logs/`（与 `config.yaml` 同根的 CLI 以该根为准；Streamlit 以启动时工作目录为准）。
- 文件（同一次启动共用同一时间戳）：`run_{timestamp}.log`（`anatomy_instructor.*` 中除 `anatomy_instructor.llm.*` 以外的记录，含教学流程等）、`llm_trace_{timestamp}.log`（仅 `anatomy_instructor.llm.*`，即 LLM 完整入出）。
- 控制台：stderr 仍输出流程类记录，便于 tail；LLM 详细入出仅写入 `llm_trace_*.log`，避免刷屏与泄露到终端。
- 入口：`cli.main` 解析 `--config` 后调用 `configure_logging(project_root=...)`；`ui/streamlit_app.main` 使用 `Path.cwd()`。默认级别 `INFO`，环境变量 `ANATOMY_INSTRUCTOR_LOG_LEVEL`（如 `DEBUG`）可调整。
- 教学流程：`agent/teacher_agent` 在 `reply_stream`、阶段切换、检索完成、节点轮次等处写流程日志。
- LLM：`llm/dashscope_client` 在每次 `chat` / `chat_stream` 调用时记录模型名、完整 system/user 输入，以及完整 assistant 输出（流式为拼接后的全文）。

## 关键接口

- `CorpusReader`：统一文档读取抽象，便于新增 PDF/Word reader。
- `KnowledgeBase`：统一封装 case 级建库、BM25 检索、向量检索与 chunk 查询。
- `hybrid_search`：并行调用 BM25 与向量检索后合并去重。
- `exact_match_search`：关键词/正则的 grep 风格精确匹配。
- `DeepReadTool.read_neighbors`：邻接 chunk 翻页接口（当前为预留 stub）。
- `TeacherAgent.reply`：while 状态机的单轮推进入口。

## Agent 流程

`OPENING -> NODE_GUIDE(loop) -> SUMMARY -> CLASS_END -> DONE`

- `OPENING`：输出案例固定开场引导。
- `NODE_GUIDE`：围绕当前知识点目标做引导式问答；每轮结合混合检索上下文。
- 达到 `max_turns_per_node` 后自动推进到下一个知识点。
- 全部节点完成后进入总结与下课。

## 评分机制

- 计算学生回答与参考答案的向量余弦相似度（范围 0~1）。
- 达到 `score_similarity_threshold` 阈值即给满分（100分）。
- 低于阈值时按比例缩放：`分数 = (相似度 / 阈值) × 100`。
- 节点完成条件：`相似度 >= score_similarity_threshold`。
- 平均分数按已完成节点计算（满分100）。

## 案例目录规范

- 案例根目录：`cases_root/`
- 案例子目录：`cases_root/<case_id>/`
- 关键文件和目录：
  - `case.md`：案例结构化定义
  - `corpus/`：该案例语料
  - `indexes/bm25/`：该案例 BM25 索引目录
  - `indexes/vector/`：该案例向量索引目录

## 扩展点建议

- 新增语料格式：
  - 方式一：实现 `CorpusReader` 子类并注册到 `KnowledgeBase`（运行时读取）。
  - 方式二：实现 `DocumentConverter` 子类，使用 `scripts/convert_documents.py` 转换工具预先转换为 Markdown。
- 引入重排：在 `hybrid_search` 后增加 rerank 阶段。
- 深入阅读：在 `DeepReadTool` 中接入邻接 chunk 查询。
- 教学策略：按节点难度配置不同提问模板与推进规则。
