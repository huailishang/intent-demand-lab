"""Rank needs and directions separately by explicit user preference."""
from dataclasses import dataclass, replace
from .context import TaskContext
from .directions import Direction, propose_directions
from .needs import Need, propose_needs

PRIORITIES = {
    "avoid_device_purchase": "先用现有工具或服务",
    "try_this_batch": "先试着处理本批",
    "research_home_workflow": "优先研究长期在家处理做法",
    "budget": "优先控制预算",
}

def rank_needs(context: TaskContext, preferred: str | None = None) -> tuple[str, ...]:
    """Return first-tier needs only; no user preference means no forced ranking."""
    keys = tuple(n.key for n in propose_needs(context))
    if preferred is None:
        return keys
    if preferred not in keys:
        raise ValueError("本人优先需求不在当前候选中。")
    return (preferred,)

@dataclass(frozen=True)
class Comparison:
    context: TaskContext
    need: Need
    priority: str | None
    first: tuple[str, ...]
    directions: tuple[Direction, ...]
    explanation: str
    clarifications: tuple[str, ...] = ()

def compare(context: TaskContext, need_key: str, priority: str | None = None) -> Comparison:
    need = next((item for item in propose_needs(context) if item.key == need_key), None)
    if need is None:
        raise ValueError("请先选择当前可用的需求。")
    if priority is not None and priority not in PRIORITIES:
        raise ValueError("未知的比较标准。")
    directions = propose_directions(context)
    available = tuple(item for item in directions if item.status == "available")
    questions = tuple(d.next_step for d in directions if d.status == "conditional")
    if context.phone_available is True and context.phone_capture_accepted is None and need_key == "delivery":
        questions = ("先确认接收方是否接受手机采集及文件格式。",) + tuple(q for q in questions if "手机采集" not in q)
    if priority is None:
        return Comparison(context, need, priority, tuple(item.key for item in available),
                          directions, "尚无本人优先标准，可用方向保留并列。", questions)
    first = tuple(item.key for item in available if priority in item.strengths)
    explanation = (
        f"按本人选择的「{PRIORITIES[priority]}」安排下一步。"
        if first else "缺少符合本人优先标准的已确认依据；先核条件，不编造成本或推荐。"
    )
    return Comparison(context, need, priority, first, directions, explanation, questions)

def decision_compare(context: TaskContext, need_key: str, priority: str | None = None) -> Comparison:
    """Current decision entry; legacy compare is a compatibility preview."""
    base = compare(context, need_key, priority)
    physical = tuple(d for d in base.directions if d.action_kind == "physical"
                     and d.status != "conflict")
    # Explicit long-term research preference is a research decision, not a physical fix.
    if priority == "research_home_workflow":
        first = ("device",) if need_key == "recurring" else ()
        explanation = ("按本人明确的长期研究优先项；研究不等于完成交付。"
                       if first else "设备研究不能直接完成本次交付；可由本人另外选择研究。")
    else:
        first = tuple(k for k in base.first if k != "device")
        explanation = ("先比较可直接完成任务的方向；研究设备另列，不自动推荐购买。"
                       if priority is None else base.explanation)
    pending = [d for d in physical if d.status == "conditional"]
    if priority == "research_home_workflow" and need_key == "recurring":
        questions = ()
    elif pending and (not first or priority == "budget"):
        # One actionable next question; all pending conditions remain in directions.
        questions = (base.clarifications[0],) if base.clarifications else ()
    else:
        questions = ()
    if base.need.confirmation == "conditional":
        questions = (base.need.clarification,) + questions
    return replace(base, first=first, explanation=explanation, clarifications=questions)
