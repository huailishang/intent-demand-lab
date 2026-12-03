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
    action_kind: str = "physical"

def _tool(key, title, available, accepted, label):
    if available is False or accepted is False:
        return Direction(key, title, "保留其他方向。", "conflict",
                         f"手边没有{label}或接收方拒绝{label}采集。")
    if available is None or accepted is None:
        pending = []
        if available is None:
            pending.append(f"本人是否有可用{label}")
        if accepted is None:
            pending.append(f"接收方是否接受{label}采集及文件格式")
        question = "先确认" + "、".join(pending) + "。"
        return Direction(key, title, question, "conditional", question)
    return Direction(key, title, "先做一页，核对清晰度与文件格式。",
                     reason=f"本人确认有{label}，且接收方接受采集。",
                     strengths=("avoid_device_purchase", "try_this_batch"))

def propose_directions(context: TaskContext) -> tuple[Direction, ...]:
    phone = _tool("phone", "用手边手机试扫", context.phone_available,
                  context.phone_capture_accepted, "手机")
    scanner = _tool("existing_scanner", "使用已有扫描设备",
                    context.existing_scanner_available, context.existing_scanner_accepted, "扫描设备")
    if context.papers_must_stay_home is True:
        store = Direction("store", "查询门店扫描", "保留其他可在家执行的方向。",
                          "conflict", "纸件不能带出家门。")
    elif context.store_service_confirmed is False:
        store = Direction("store", "查询门店扫描", "保留其他方向。",
                          "conflict", "本人确认该门店条件不满足。")
    elif context.papers_must_stay_home is False and context.store_service_confirmed is True:
        store = Direction("store", "使用已核实门店服务", "按已确认条件核对本次交付。",
                          reason="本人确认可外带且服务条件满足。",
                          strengths=("avoid_device_purchase",))
    else:
        store = Direction("store", "查询门店扫描", "核对纸件能否带出、交付时间和服务价格。",
                          "conditional", "外带许可或门店服务条件待核。")
    device = Direction("device", "研究在家使用的设备", "核对批量处理能力、实际耗时与预算。",
                       reason="仅研究可开始；实物可行性、品类、成本及实际省时仍待核。",
                       strengths=("research_home_workflow",), action_kind="research")
    return phone, store, scanner, device
