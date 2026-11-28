"""Build solution directions and check their prerequisites."""

from dataclasses import dataclass
from typing import Literal

from .context import TaskContext

Status = Literal["available", "conditional", "conflict"]


@dataclass(frozen=True)
class Direction:
    key: str
    title: str
    next_step: str
    status: Status = "available"
    reason: str = ""
    strengths: tuple[str, ...] = ()


def propose_directions(context: TaskContext) -> tuple[Direction, ...]:
    phone_checks = (context.phone_available, context.phone_capture_accepted)
    phone_status: Status = "available"
    phone_reason = "本人确认有手机，且接收方接受手机采集。"
    if False in phone_checks:
        phone_status, phone_reason = "conflict", "手边没有手机或接收方拒绝手机采集。"
    elif None in phone_checks:
        phone_status, phone_reason = "conditional", "需确认设备可用、接收方接受手机采集。"
    phone = Direction(
        "phone", "用手边手机试扫", "先做一页，核对清晰度与文件格式。",
        phone_status, phone_reason, ("avoid_device_purchase", "try_this_batch"),
    )
    if context.papers_must_stay_home is True:
        store = Direction(
            "store", "查询门店扫描", "保留其他可在家执行的方向。",
            "conflict", "纸件不能带出家门。",
        )
    else:
        store = Direction(
            "store", "查询门店扫描", "核对纸件能否带出、营业时间和服务价格。",
            "conditional", "门店能否按时交付、价格及地点待核。",
        )
    device = Direction(
        "device", "研究在家使用的设备", "核对批量处理能力、实际耗时与预算。",
        reason="设备研究可以开始，实际省时、适用品类及机型待核。",
        strengths=("research_home_workflow",),
    )
    return phone, store, device
