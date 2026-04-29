from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime


class TeachingStage(str, Enum):
    OPENING = "OPENING"
    NODE_GUIDE = "NODE_GUIDE"
    AWAITING_SUMMARY_CONFIRMATION = "AWAITING_SUMMARY_CONFIRMATION"
    SUMMARY = "SUMMARY"
    CLASS_END = "CLASS_END"
    DONE = "DONE"


@dataclass
class AgentState:
    stage: TeachingStage = TeachingStage.OPENING
    current_node_index: int = 0
    turn_in_node: int = 0
    node_scores: list[float] = field(default_factory=list)
    node_similarities: list[float] = field(default_factory=list)
    node_best_ref_index: list[int] = field(default_factory=list)
    completed_nodes: list[bool] = field(default_factory=list)
    node_start_times: list[datetime | None] = field(default_factory=list)
    node_durations: list[float | None] = field(default_factory=list)  # 耗时（秒）
