"""Generate candidate outcomes, keeping unknown needs conditional."""
from dataclasses import dataclass
from typing import Literal
from .context import TaskContext

@dataclass(frozen=True)
class Need:
    key: str
    outcome: str
    success_check: str
    confirmation: Literal["confirmed", "conditional"] = "conditional"
    clarification: str = ""

def propose_needs(context: TaskContext) -> tuple[Need, ...]:
    needs = []
    if context.delivery_required is not False:
        needs.append(Need("delivery", "这次交出合格的电子文件",
                          "按接收方的格式要求验一份文件",
                          "confirmed" if context.delivery_required is True else "conditional",
                          "" if context.delivery_required is True else "是否有本次交付任务？"))
    if context.household_scanning_recurs is not False:
        needs.append(Need("recurring", "在家持续处理纸质材料",
                          "用一批材料核对质量和实际用时",
                          "confirmed" if context.household_scanning_recurs is True else "conditional",
                          "" if context.household_scanning_recurs is True else "是否反复发生扫描任务？"))
    return tuple(needs)
