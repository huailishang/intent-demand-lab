"""Generate distinct demand hypotheses for the household scanning sample."""

from dataclasses import dataclass

from .context import TaskContext


@dataclass(frozen=True)
class Need:
    key: str
    outcome: str
    success_check: str


def propose_needs(context: TaskContext) -> tuple[Need, ...]:
    delivery = Need("delivery", "这次交出合格的电子文件", "按接收方的格式要求验一份文件")
    if context.household_scanning_recurs is False:
        return (delivery,)
    recurring = Need("recurring", "在家持续处理纸质材料", "用一批材料核对质量和实际用时")
    return delivery, recurring
