import argparse
from pathlib import Path

from app_logging import configure_logging
from agent.teacher_agent import TeacherAgentBuilder
from cases.loader import load_case_by_id
from config.loader import load_config
from knowledge.models import build_knowledge_base


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python main.py")
    parser.add_argument("--config", default="config.yaml", help="Path to config yaml.")
    parser.add_argument("--case-id", default=None, help="Case ID for cli-chat mode.")
    parser.add_argument("--ui", action="store_true", help="Show streamlit launch hint.")
    parser.add_argument("--build-index", action="store_true", help="Build KB indexes.")
    parser.add_argument("--cli-chat", action="store_true", help="Run simple CLI chat loop.")
    return parser


def run_cli_chat(config_path: str, case_id: str | None) -> None:
    config = load_config(config_path)
    root = Path(config_path).resolve().parent
    selected_id = case_id or config.ui.default_case_id
    kb = build_knowledge_base(config, root, selected_id)
    kb.build_from_case_directory()
    case = load_case_by_id(config.paths.abs_cases_root_dir(root), selected_id, config.paths.case_file_name)
    agent = TeacherAgentBuilder(config=config, kb=kb, case_data=case).build()

    print("输入 quit 退出。")
    while True:
        q = input("学生提问> ").strip()
        if q.lower() in {"quit", "exit"}:
            break
        print(agent.reply(q))


def main() -> None:
    args = build_arg_parser().parse_args()
    root = Path(args.config).resolve().parent
    configure_logging(project_root=root)
    config = load_config(args.config)

    if args.build_index:
        selected_id = args.case_id or config.ui.default_case_id
        kb = build_knowledge_base(config, root, selected_id)
        kb.build_from_case_directory()
        print(f"案例 {selected_id} 索引构建完成。")

    if args.ui:
        print("请执行: streamlit run src/ui/streamlit_app.py")

    if args.cli_chat:
        run_cli_chat(args.config, args.case_id)


if __name__ == "__main__":
    main()
