"""Compare directions using an explicitly selected need and priority."""

from dataclasses import dataclass

from .context import TaskContext
from .directions import Direction, propose_directions
from .needs import Need, propose_needs

PRIORITIES = {
    "avoid_device_purchase": "先用现有工具",
    "try_this_batch": "先试着处理本批",
    "research_home_workflow": "优先研究长期在家处理做法",
}


@dataclass(frozen=True)
class Comparison:
    context: TaskContext
    need: Need
    priority: str | None
    first: tuple[str, ...]
    directions: tuple[Direction, ...]
    explanation: str


def compare(context: TaskContext, need_key: str, priority: str | None = None) -> Comparison:
    need = next((item for item in propose_needs(context) if item.key == need_key), None)
    if need is None:
        raise ValueError("请先选择当前可用的需求。")
    if priority is not None and priority not in PRIORITIES:
        raise ValueError("未知的比较标准。")
    directions = propose_directions(context)
    available = tuple(item for item in directions if item.status == "available")
    if priority is None:
        return Comparison(
            context, need, priority, tuple(item.key for item in available),
            directions, "尚无本人优先标准，可用方向保留并列。",
        )
    first = tuple(item.key for item in available if priority in item.strengths)
    explanation = (
        f"按本人选择的「{PRIORITIES[priority]}」安排下一步。"
        if first else "当前没有已知符合该优先标准的方向，先核可行条件。"
    )
    return Comparison(context, need, priority, first, directions, explanation)
