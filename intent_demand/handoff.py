"""Local explicit selection state; no consumer receipt or transaction authority."""
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
from typing import Literal
from uuid import uuid4
from .context import TaskContext
from .priority import Comparison, compare, decision_compare

@dataclass(frozen=True)
class Decision:
    route: Literal["self_service", "verify_conditions", "shopping_research", "deferred"]
    next_step: str
    shopping_handoff: dict | None = None

# Only constraints relevant to the downstream research request.
RESEARCH_FIELDS = ("batch", "deadline", "papers_must_stay_home",
                   "household_scanning_recurs", "delivery_required", "budget")

def choose(current: TaskContext, comparison: Comparison, selected: str | None) -> Decision:
    """Stateless legacy preview; a draft here is NOT an active confirmed handoff."""
    if current != comparison.context:
        raise ValueError("本次条件已经改变，请看更新后的比较再选择。")
    if comparison not in (compare(current, comparison.need.key, comparison.priority),
                          decision_compare(current, comparison.need.key, comparison.priority)):
        raise ValueError("比较内容与当前事实不符。")
    if selected is None:
        return Decision("deferred", "保留这些方向和待核项，等本人决定。")
    direction = next((item for item in comparison.directions if item.key == selected), None)
    if direction is None:
        raise ValueError("请从本次比较的方向中选择。")
    if direction.status == "conflict":
        raise ValueError(direction.reason)
    if direction.status == "conditional":
        return Decision("verify_conditions", direction.next_step)
    if direction.action_kind != "research":
        return Decision("self_service", direction.next_step)
    facts = {k: v for k, v in current.confirmed_facts().items() if k in RESEARCH_FIELDS}
    return Decision("shopping_research", direction.next_step, {
        "task_id": current.task_id,
        "revision": current.revision,
        "selected_need": comparison.need.key,
        "outcome": comparison.need.outcome,
        "schema_version": "1",
        "success_check": comparison.need.success_check,
        "priority": comparison.priority,
        "priority_source": "explicit_user_preference" if comparison.priority else "no_rank_confirmed",
        "selected_direction": direction.key,
        "confirmed_context": facts,
        "fact_sources": {k: "user_structured_confirmation" for k in facts},
        "category": None,
        "unknowns": {**{k: None for k in RESEARCH_FIELDS if k not in facts}, "category": None},
        "pending": ["本人选择商品品类", "批量处理与耗时"] + (["可接受预算"] if current.budget is None else []),
        "need_confirmation": comparison.need.confirmation,
        "scope": "read_only_product_research",
        "confirmation_source": None,
        "selection_id": None,
        "comparison_id": None,
    })

class SelectionSession:
    """In-memory synthetic/local user-event boundary, not authentication or persistence.

    Call compare/revise/withdraw for new user events; select only from the current
    comparison. Integration must bind select to an actual explicit user event.
    """
    def __init__(self, context: TaskContext):
        if not context.task_id or context.revision < 1:
            raise ValueError("任务或版本无效。")
        self._context = context
        self._comparison = None
        self._comparison_id = None
        self._selected = None
        self._decision = None
        self._generation = 0
        self._event = None
        self._provenance = {}
        self._unknown_sources = {}

    def set_provenance(self, sources, unknown):
        # Only source references needed for this request, never the conversation.
        self._provenance = {k: {"source": v.get("source"), "turn": v.get("turn")} for k,v in sources.items() if k in (*RESEARCH_FIELDS,"priority")}
        self._unknown_sources = {k: "user_unknown_or_external_check" for k in unknown if k in RESEARCH_FIELDS}

    @property
    def context(self):
        return self._context

    @property
    def active_draft(self):
        return deepcopy(self._decision.shopping_handoff) if self._decision else None

    def current_event(self):
        """Trusted in-process read interface; the caller pins this instance, not an envelope-supplied service."""
        return deepcopy(self._event)

    def _publish(self, route, draft=None, comparison_id=None, selection_id=None):
        self._generation += 1
        payload = {"task_id": self._context.task_id, "revision": self._context.revision,
                   "generation": self._generation, "comparison_id": comparison_id,
                   "selection_id": selection_id, "scope": "read_only_product_research" if draft else "none",
                   "route": route, "draft": deepcopy(draft)}
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                                           separators=(",", ":")).encode()).hexdigest()
        self._event = {**payload, "digest": digest}

    def _invalidate(self):
        self._comparison = None
        self._comparison_id = None
        self._decision = None
        self._selected = None

    def compare(self, need_key: str, priority: str | None = None) -> Comparison:
        comparison = decision_compare(self._context, need_key, priority)
        self._invalidate()
        self._comparison = comparison
        self._comparison_id = uuid4().hex
        self._publish("deferred", comparison_id=self._comparison_id)
        return comparison

    def revise(self, context: TaskContext):
        if context.task_id != self._context.task_id or context.revision <= self._context.revision:
            raise ValueError("只接受当前任务的新事实版本。")
        self._invalidate()
        self._context = context
        self._publish("deferred")

    def withdraw(self) -> Decision:
        self._invalidate()
        self._publish("deferred")
        return Decision("deferred", "已撤回，等待本人重新选择。")

    def select(self, comparison: Comparison, selected: str | None, *, confirm_need: bool = False) -> Decision:
        """Trusted local explicit user-event handler; never expose as arbitrary model/message input."""
        if comparison is not self._comparison or self._comparison_id is None:
            raise ValueError("比较已失效，必须重新确认。")
        if self._decision is not None:
            if selected == self._selected:
                return deepcopy(self._decision)
            raise ValueError("本次比较已经选择；改选须创建新比较。")
        if selected is not None and comparison.need.confirmation == "conditional" and confirm_need is not True:
            raise ValueError("先由本人确认该候选需求。")
        decision = choose(self._context, comparison, selected)
        selection_id = uuid4().hex
        if decision.shopping_handoff is not None:
            decision.shopping_handoff.update(confirmation_source="explicit_user_selection",
                                             selection_id=selection_id,
                                             comparison_id=self._comparison_id,
                                             generation=self._generation + 1,
                                             need_confirmation="confirmed",
                                             need_confirmation_source=("explicit_user_selection" if comparison.need.confirmation == "conditional" else "user_structured_confirmation"))
        if decision.shopping_handoff is not None:
            draft=decision.shopping_handoff
            draft["source_refs"]={k:v for k,v in self._provenance.items() if k in draft["confirmed_context"] or k=="priority"}
            draft["unknown_sources"]={k:self._unknown_sources.get(k,"not_yet_confirmed") for k in draft["unknowns"]}
        self._selected = selected
        self._decision = decision
        self._publish(decision.route, decision.shopping_handoff, self._comparison_id, selection_id)
        return deepcopy(decision)

    def accepts(self, draft: dict) -> bool:
        """Only check live local authorization binding; never a consumer receipt."""
        current = self.active_draft
        return current is not None and current == draft
