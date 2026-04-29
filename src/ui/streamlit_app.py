from pathlib import Path
import queue
import sys
import threading
from html import escape

import streamlit as st

# Support direct streamlit execution without package installation.
if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app_logging import configure_logging, get_logger
from agent.teacher_agent import TeacherAgentBuilder
from cases.loader import load_case_by_id, load_cases
from config.loader import load_config
from knowledge.models import build_knowledge_base


def _inject_custom_styles():
    """Inject custom CSS for a modern, polished UI."""
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* Message bubbles with animation */
    .message-wrapper {
        display: flex;
        justify-content: flex-start;
        margin: 16px 0;
        animation: slideIn 0.3s ease-out;
    }

    .message-wrapper.user {
        justify-content: flex-end;
    }

    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateY(10px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    .message-bubble {
        max-width: 75%;
        padding: 16px 20px;
        border-radius: 20px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
        transition: all 0.2s ease;
    }

    .message-bubble:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0,0,0,0.15);
    }

    .message-bubble.user {
        background: linear-gradient(135deg, #38bdf8 0%, #0ea5e9 100%);
        color: white;
        border-radius: 20px 20px 4px 20px;
    }

    .message-bubble.assistant {
        background: rgba(255, 255, 255, 0.8);
        backdrop-filter: blur(10px);
        color: #1e293b;
        border-radius: 20px 20px 20px 4px;
        border: 1px solid rgba(0,0,0,0.1);
    }

    .message-role {
        font-size: 0.75rem;
        font-weight: 600;
        margin-bottom: 8px;
        opacity: 0.85;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    .message-content {
        white-space: pre-wrap;
        line-height: 1.6;
        font-size: 0.95rem;
    }

    /* Progress panel styling */
    .progress-section {
        background: rgba(255, 255, 255, 0.8);
        backdrop-filter: blur(10px);
        border-radius: 16px;
        padding: 20px;
        margin-bottom: 20px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.08);
        border: 1px solid rgba(0,0,0,0.1);
    }

    .progress-header {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 16px;
        padding-bottom: 12px;
        border-bottom: 1px solid rgba(0,0,0,0.1);
    }

    .progress-header h3 {
        margin: 0;
        font-size: 1.1rem;
        font-weight: 600;
    }

    .progress-item {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 10px 12px;
        border-radius: 10px;
        margin: 6px 0;
        transition: all 0.2s ease;
        background: rgba(0,0,0,0.05);
    }

    .progress-item:hover {
        background: rgba(0,0,0,0.08);
        transform: translateX(4px);
    }

    .progress-item.done {
        border-left: 3px solid #10b981;
    }

    .progress-item.active {
        border-left: 3px solid #3b82f6;
        background: linear-gradient(90deg, rgba(59, 130, 246, 0.1), transparent);
    }

    .progress-item.pending {
        border-left: 3px solid #94a3b8;
        opacity: 0.6;
    }

    .progress-icon {
        font-size: 1.2rem;
        width: 24px;
        text-align: center;
    }

    .progress-text {
        flex: 1;
        font-size: 0.9rem;
    }

    .progress-score {
        font-size: 0.85rem;
        font-weight: 600;
        padding: 4px 10px;
        border-radius: 12px;
        background: rgba(0,0,0,0.05);
        color: #64748b;
    }

    .progress-score.high {
        background: rgba(16, 185, 129, 0.2);
        color: #10b981;
    }

    .progress-time {
        font-size: 0.75rem;
        color: #94a3b8;
        padding-left: 8px;
    }

    /* Progress bar */
    .overall-progress {
        margin-top: 16px;
        padding-top: 16px;
        border-top: 1px solid rgba(0,0,0,0.1);
    }

    .progress-bar-container {
        height: 8px;
        background: rgba(0,0,0,0.1);
        border-radius: 4px;
        overflow: hidden;
        margin-bottom: 8px;
    }

    .progress-bar {
        height: 100%;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 4px;
        transition: width 0.5s ease;
    }

    .total-score {
        display: flex;
        justify-content: space-between;
        align-items: center;
    }

    .total-score .label {
        font-size: 0.9rem;
        color: #64748b;
    }

    .total-score .value {
        font-size: 1.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }

    /* Settings section styling */
    .settings-section {
        background: rgba(255, 255, 255, 0.8);
        backdrop-filter: blur(10px);
        border-radius: 12px;
        padding: 12px 16px;
        margin-bottom: 16px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.08);
        border: 1px solid rgba(0,0,0,0.1);
    }

    .settings-header {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 4px;
    }

    .settings-header h3 {
        margin: 0;
        font-size: 1rem;
        font-weight: 600;
    }

    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #0ea5e9 0%, #0284c7 100%);
        border: none;
        border-radius: 12px;
        padding: 12px 24px;
        font-weight: 600;
        transition: all 0.2s ease;
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0,0,0,0.15);
    }

    /* RAG details styling */
    .rag-details {
        background: rgba(255, 255, 255, 0.8);
        backdrop-filter: blur(10px);
        border-radius: 12px;
        padding: 16px;
        margin-top: 12px;
        border: 1px solid rgba(0,0,0,0.1);
    }

    .rag-item {
        padding: 10px;
        margin: 8px 0;
        border-radius: 8px;
        background: rgba(0,0,0,0.05);
        border-left: 3px solid #3b82f6;
    }

    .rag-item-header {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 0.8rem;
        color: #64748b;
        margin-bottom: 6px;
    }

    .rag-item-header code {
        background: rgba(0, 0, 0, 0.05);
        padding: 2px 6px;
        border-radius: 4px;
        font-family: monospace;
        font-size: 0.75rem;
    }

    .rag-score {
        background: rgba(59, 130, 246, 0.2);
        color: #3b82f6;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.75rem;
        font-weight: 600;
    }

    .rag-text {
        font-size: 0.85rem;
        line-height: 1.4;
    }

    /* Title styling */
    .main-title {
        text-align: center;
        padding: 30px 0 20px;
        margin-bottom: 20px;
    }

    .main-title h1 {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin: 0;
    }

    .main-title p {
        color: #64748b;
        font-size: 1rem;
        margin-top: 8px;
    }

    /* Spinner animation */
    .spinner {
        display: inline-block;
        width: 24px;
        height: 24px;
        border: 3px solid rgba(14, 165, 233, 0.3);
        border-radius: 50%;
        border-top-color: #0ea5e9;
        animation: spin 1s ease-in-out infinite;
    }

    @keyframes spin {
        to {
            transform: rotate(360deg);
        }
    }

    /* Typing animation for thinking text */
    .thinking-container {
        display: flex;
        align-items: center;
        gap: 12px;
    }

    .thinking-text {
        font-family: 'Inter', sans-serif;
        font-size: 0.95rem;
        color: #0ea5e9;
        font-weight: 500;
        display: inline-block;
    }

    .thinking-text::after {
        content: '';
        animation: dots 1.5s steps(4, end) infinite;
    }

    @keyframes dots {
        0%, 20% { content: ''; }
        40% { content: '.'; }
        60% { content: '..'; }
        80%, 100% { content: '...'; }
    }

    /* Responsive */
    @media (max-width: 768px) {
        .chat-container {
            padding: 15px 20px;
        }

        .message-bubble {
            max-width: 90%;
        }
    }
    </style>
    """, unsafe_allow_html=True)


def _render_message(role: str, content: str, placeholder=None, is_html=False) -> None:
    is_user = role == "user"
    wrapper_class = "user" if is_user else "assistant"
    bubble_class = "user" if is_user else "assistant"
    label = "👤 你" if is_user else "🧑‍🏫 导师"
    content_html = content if is_html else escape(content)
    html = (
        f'<div class="message-wrapper {wrapper_class}">'
        f'<div class="message-bubble {bubble_class}">'
        f'<div class="message-role">{label}</div>'
        f'<div class="message-content">{content_html}</div>'
        '</div></div>'
    )
    target = placeholder if placeholder is not None else st
    target.markdown(html, unsafe_allow_html=True)


def _render_progress_panel(agent) -> None:
    snapshot = agent.get_progress_snapshot()
    total_nodes = len(snapshot["nodes"])
    completed_nodes = sum(1 for item in snapshot["nodes"] if item["status"] == "done")
    progress_percent = (completed_nodes / total_nodes * 100) if total_nodes > 0 else 0

    items_html = ""
    for item in snapshot["nodes"]:
        status_class = item["status"]
        if item["status"] == "done":
            icon = "✅"
            score_class = "high" if item["score"] >= 0.8 else ""
        elif item["status"] == "active":
            icon = "▶️"
            score_class = ""
        else:
            icon = "⏳"
            score_class = ""

        time_html = ""
        duration = item.get("duration")
        if duration:
            time_html = f'<div class="progress-time">{duration}</div>'

        items_html += f'<div class="progress-item {status_class}"><div class="progress-icon">{icon}</div><div class="progress-text">{item["title"]}</div><div class="progress-score {score_class}">{item["score"]:.1f}</div>{time_html}</div>'

    html = f'<div class="progress-section"><div class="progress-header"><span>📊</span><h3>学习进度</h3></div><div class="progress-items">{items_html}</div><div class="overall-progress"><div class="total-score"><span class="label">总完成度</span><span class="value">{progress_percent:.0f}%</span></div><div class="progress-bar-container"><div class="progress-bar" style="width: {progress_percent}%"></div></div><div class="total-score"><span class="label">平均分数（满分100）</span><span class="value">{snapshot["total_score"]:.1f}</span></div><p style="font-size:0.8rem; color:#64748b; margin-top:8px;">达标阈值: {snapshot["threshold"]:.2f}</p></div></div>'
    st.markdown(html, unsafe_allow_html=True)


def _bootstrap():
    root = Path.cwd()
    config = load_config(root / "config.yaml")
    cases_root = config.paths.abs_cases_root_dir(root)
    cases = load_cases(cases_root, config.paths.case_file_name)
    return root, config, cases


def _build_agent(case_id: str):
    root, config, _ = _bootstrap()
    kb = build_knowledge_base(config, root, case_id)
    kb.build_from_case_directory()
    case_data = load_case_by_id(
        config.paths.abs_cases_root_dir(root),
        case_id,
        config.paths.case_file_name,
    )
    return TeacherAgentBuilder(config=config, kb=kb, case_data=case_data).build()


def main() -> None:
    logger = get_logger(__name__)
    configure_logging(project_root=Path.cwd())
    st.set_page_config(
        page_title="Anatomy Instructor",
        layout="wide",
        page_icon="🧬",
        initial_sidebar_state="expanded"
    )

    # Inject custom styles
    _inject_custom_styles()

    # Show loading spinner during initialization
    loading_placeholder = st.empty()
    loading_placeholder.markdown("""
    <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 100px 0; gap: 20px;">
        <div class="spinner" style="width: 48px; height: 48px; border-width: 4px;"></div>
        <span style="font-family: 'Inter', sans-serif; font-size: 1.2rem; color: #0ea5e9; font-weight: 500;">加载中...</span>
    </div>
    """, unsafe_allow_html=True)

    # Custom title
    st.markdown("""
    <div class="main-title">
        <h1>🧬 Anatomy Instructor</h1>
        <p>智能翻转课堂解剖学教学系统</p>
    </div>
    """, unsafe_allow_html=True)

    root, config, cases = _bootstrap()
    case_ids = list(cases.keys())
    if not case_ids:
        st.error("❌ 未找到可用案例，请检查 paths.root_dir 与 case.md。")
        return

    # Sidebar - Settings
    with st.sidebar:
        st.markdown("""
        <div class="settings-section">
            <div class="settings-header">
                <span>⚙️</span>
                <h3>教学设置</h3>
            </div>
        </div>
        """, unsafe_allow_html=True)

        selected_case = st.selectbox("📚 选择教学案例", options=case_ids, index=0)
        model_options = config.ui.chat_model_options
        preferred_model = config.ui.default_chat_model or config.llm.chat_model
        default_model_index = model_options.index(preferred_model) if preferred_model in model_options else 0
        selected_model = st.selectbox("🤖 文本模型", options=model_options, index=default_model_index)
        turns = st.number_input("🔄 每个知识点轮次", min_value=1, max_value=8, value=config.teaching.max_turns_per_node)
        sim_threshold = st.slider(
            "🎯 节点达标阈值（相似度）",
            min_value=0.5,
            max_value=0.95,
            value=float(config.teaching.score_similarity_threshold),
            step=0.01,
        )

        st.markdown("<br>", unsafe_allow_html=True)
        rebuild = st.button("🚀 初始化课堂", use_container_width=True)

    # Clear loading placeholder after sidebar is rendered
    loading_placeholder.empty()

    if "agent" not in st.session_state or rebuild:
        config.llm.chat_model = selected_model
        config.teaching.max_turns_per_node = int(turns)
        config.teaching.score_similarity_threshold = float(sim_threshold)

        # Show loading spinner during agent initialization
        with st.spinner("🚀 初始化课堂中，请稍候..."):
            kb = build_knowledge_base(config, root, selected_case)
            kb.build_from_case_directory()
            st.session_state.agent = TeacherAgentBuilder(
                config=config,
                kb=kb,
                case_data=cases[selected_case],
            ).build()
            st.session_state.messages = []
            opening_messages = st.session_state.agent.build_opening_messages()
            for message in opening_messages:
                st.session_state.messages.append({"role": "assistant", "content": message})
        st.rerun()

    with st.sidebar:
        _render_progress_panel(st.session_state.agent)

    # Render chat messages in a container
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.messages:
            _render_message(msg["role"], msg["content"])

    q = st.chat_input("💬 请输入你的问题...")
    if q:
        st.session_state.messages.append({"role": "user", "content": q})
        _render_message("user", q)
        agent = st.session_state.agent
        waiting_placeholder = st.empty()
        answer_placeholder = st.empty()
        answer_parts: list[str] = []
        piece_queue: queue.Queue[str | None] = queue.Queue()

        def _produce_stream() -> None:
            try:
                for piece in agent.reply_stream(q):
                    piece_queue.put(piece)
                piece_queue.put(None)
            except Exception as exc:  # noqa: BLE001
                piece_queue.put(f"__STREAM_ERROR__:{exc}")
                piece_queue.put(None)

        producer = threading.Thread(target=_produce_stream, daemon=True)
        producer.start()

        got_first_piece = False
        stream_done = False
        empty_ticks = 0
        max_empty_ticks = 600

        # Show initial waiting message with spinner
        _render_message("assistant", '<div class="thinking-container"><div class="spinner"></div><span class="thinking-text">thinking</span></div>', placeholder=waiting_placeholder, is_html=True)

        while not stream_done:
            try:
                piece = piece_queue.get(timeout=0.06)
            except queue.Empty:
                empty_ticks += 1
                if empty_ticks >= max_empty_ticks:
                    break
                continue

            empty_ticks = 0
            if piece is None:
                stream_done = True
                break

            if piece.startswith("__STREAM_ERROR__:"):
                error_msg = piece.split(":", 1)[1]
                waiting_placeholder.empty()
                _render_message("assistant", f"❌ 流式请求失败：{error_msg}", placeholder=answer_placeholder)
                answer_parts = [f"流式请求失败：{error_msg}"]
                stream_done = True
                break

            if not got_first_piece:
                got_first_piece = True
                waiting_placeholder.empty()

            answer_parts.append(piece)
            _render_message("assistant", "".join(answer_parts), placeholder=answer_placeholder)

        if not got_first_piece:
            waiting_placeholder.empty()
        answer = "".join(answer_parts)
        if not answer:
            _render_message(
                "assistant",
                "⚠️（等待超时或无回复，请检查模型配置/API Key/网络连通性）",
                placeholder=answer_placeholder,
            )
        st.session_state.messages.append({"role": "assistant", "content": answer})

        # 检查是否需要自动输出课堂总结（最后一个节点完成后）
        from agent.state import TeachingStage
        if st.session_state.agent.state.stage == TeachingStage.AWAITING_SUMMARY_CONFIRMATION:
            logger.info("前端检测到AWAITING_SUMMARY_CONFIRMATION状态，输出课堂总结")
            if agent.case_data.summary_script:
                st.session_state.messages.append({"role": "assistant", "content": agent.case_data.summary_script})
                _render_message("assistant", agent.case_data.summary_script)
            if agent.case_data.closing_script:
                st.session_state.messages.append({"role": "assistant", "content": agent.case_data.closing_script})
                _render_message("assistant", agent.case_data.closing_script)
            agent.state.stage = TeachingStage.DONE

        st.rerun()

    # Only show RAG details if there are messages
    if st.session_state.messages:
        trace = getattr(st.session_state.agent, "trace_items", [])
        with st.sidebar:
            with st.expander("🔍 RAG 检索详情", expanded=False):
                st.caption("🔒 默认收起，避免在主对话区暴露检索依据。")
                if not trace:
                    st.caption("📭 当前暂无检索命中。")
                else:
                    rag_items = ""
                    for item in trace:
                        escaped_text = escape(item["text"])
                        rag_items += f'<div class="rag-item"><div class="rag-item-header"><code>{escape(item["chunk_id"])}</code><span>•</span><span>{escape(item["source"])}</span><span class="rag-score">{item["score"]:.4f}</span></div><div class="rag-text">{escaped_text}</div></div>'
                    rag_html = f'<div class="rag-details">{rag_items}</div>'
                    st.markdown(rag_html, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
