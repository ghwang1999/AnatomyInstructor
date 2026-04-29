from pathlib import Path

import yaml

from cases.schema import TeachingCase


def _split_front_matter(content: str) -> tuple[str, str]:
    if not content.startswith("---"):
        raise ValueError("Case markdown must start with YAML front matter.")
    parts = content.split("---", 2)
    if len(parts) < 3:
        raise ValueError("Invalid front matter format.")
    return parts[1], parts[2].strip()


def load_case_file(path: Path) -> TeachingCase:
    text = path.read_text(encoding="utf-8")
    front_matter, body = _split_front_matter(text)
    data = yaml.safe_load(front_matter) or {}

    sections = [s.strip() for s in body.split("\n## ") if s.strip()]
    section_map: dict[str, str] = {}
    for idx, sec in enumerate(sections):
        if idx == 0 and sec.startswith("## "):
            title, _, value = sec.partition("\n")
            section_map[title.replace("## ", "").strip()] = value.strip()
        else:
            title, _, value = sec.partition("\n")
            section_map[title.strip()] = value.strip()

    if "opening_script" not in data:
        data["opening_script"] = section_map.get("开场案例引导", "")
    if "summary_script" not in data:
        data["summary_script"] = section_map.get("课堂总结", "")
    if "closing_script" not in data:
        data["closing_script"] = section_map.get("下课套语", "")

    return TeachingCase.model_validate(data)


def load_cases(cases_root_dir: Path, case_file_name: str = "case.md") -> dict[str, TeachingCase]:
    result: dict[str, TeachingCase] = {}
    direct_case_file = (cases_root_dir / case_file_name).resolve()
    if direct_case_file.exists():
        case_data = load_case_file(direct_case_file)
        result[case_data.case_id] = case_data
        return result

    for case_dir in sorted(cases_root_dir.glob("*")):
        if not case_dir.is_dir():
            continue
        file = case_dir / case_file_name
        if not file.exists():
            continue
        case_data = load_case_file(file)
        result[case_data.case_id] = case_data
    return result


def load_case_by_id(cases_root_dir: Path, case_id: str, case_file_name: str = "case.md") -> TeachingCase:
    direct_case_file = (cases_root_dir / case_file_name).resolve()
    if direct_case_file.exists():
        case_data = load_case_file(direct_case_file)
        if case_data.case_id != case_id:
            raise FileNotFoundError(
                f"Case id mismatch for direct case root: expected={case_id}, actual={case_data.case_id}"
            )
        return case_data

    case_file = (cases_root_dir / case_id / case_file_name).resolve()
    if not case_file.exists():
        raise FileNotFoundError(f"Case file not found: {case_file}")
    return load_case_file(case_file)
