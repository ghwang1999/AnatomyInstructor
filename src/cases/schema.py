from pydantic import BaseModel


class KnowledgeNode(BaseModel):
    node_id: str
    title: str
    goal: str
    hint: str
    reference_answers: list[str] = []
    transition_prompt: str = ""


class TeachingCase(BaseModel):
    case_id: str
    case_name: str
    opening_script: str
    knowledge_nodes: list[KnowledgeNode]
    summary_script: str
    closing_script: str
