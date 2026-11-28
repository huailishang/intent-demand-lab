"""Bind an explicit choice to its comparison before routing."""

from dataclasses import dataclass
from typing import Literal

from .context import TaskContext
from .priority import Comparison


@dataclass(frozen=True)
class Decision:
    route: Literal["self_service", "verify_conditions", "shopping_research", "deferred"]
    next_step: str
    shopping_handoff: dict | None = None


def choose(current: TaskContext, comparison: Comparison, selected: str | None) -> Decision:
    if current != comparison.context:
        raise ValueError("本次条件已经改变，请看更新后的比较再选择。")
    if selected is None:
        return Decision("deferred", "保留这些方向和待核项，等本人决定。")
    direction = next((item for item in comparison.directions if item.key == selected), None)
    if direction is None:
        raise ValueError("请从本次比较的方向中选择。")
    if direction.status == "conflict":
        raise ValueError(direction.reason)
    if direction.status == "conditional":
        return Decision("verify_conditions", direction.next_step)
    if direction.key != "device":
        return Decision("self_service", direction.next_step)
    return Decision("shopping_research", direction.next_step, {
        "task_id": current.task_id,
        "revision": current.revision,
        "selected_need": comparison.need.key,
        "outcome": comparison.need.outcome,
        "selected_direction": direction.key,
        "confirmed_context": current.confirmed_facts(),
        "category": None,
        "pending": ["本人选择商品品类", "批量处理与耗时", "可接受预算"],
        "scope": "read_only_product_research",
    })
