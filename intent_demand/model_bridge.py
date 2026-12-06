"""Thin R5 candidate codec for the existing Organization OS text protocol.

No credential access, provider transport, grant creation, or live CLI. The host
must use its existing bound broker and a separately authorized free-only grant.
"""
import json
import re

SYSTEM = """你只负责从合成家庭文印对话提取待本人确认的语义候选，不作决定。
输入是 JSON。只输出一个 JSON 对象，不写 Markdown，原样回显 task_id、revision、turn。
units 是按原文顺序排列的语义项，每项包含 quote（原文连续片段，逐字不改）、status、candidates。
status 只能为 understood、uncertain、unresolved、non_decision。候选只含 field、value。
覆盖当前 text 中全部非分隔符内容，遗漏或不能确定的语义必须另列 unresolved，不猜测或忽略。
字段：delivery_required（本次交电子文件）、household_scanning_recurs（持续处理纸件）、
phone_available、phone_capture_accepted、papers_must_stay_home、existing_scanner_available、
existing_scanner_accepted、store_service_confirmed、research_declined 均是布尔或 null；
batch、deadline、budget 为原文片段或 null；priority 为 avoid_device_purchase、
try_this_batch、research_home_workflow、budget 或 null。明确事实/否定才给值；
推断、未知、不确定给 null；同一句多项修订分别列出，不能用旧事实填空。
unresolved 或 non_decision 的 candidates 必须为空。不要输出选择、确认、派工或购物授权。"""

R6_SYSTEM = SYSTEM + """
R6 推荐增加 intent 对象：domain 为 document（纸件数字化）/other/unknown；
goal_quote 为当前原话目标的连续片段（没有则 null）；
needs 为明确需求候选列表，每项仅 key（delivery/recurring）与 quote；
clarify 为建议核实的字段名列表（最多2项），程序独立决定是否必要。
先理解目标与领域，不依赖扫描关键词；其他领域或未知不套用文印字段。
同一片段可含多个字段；同字段重复一致可合并，冲突待核；片段按原话顺序排列。
不得代替用户确认、选择或授权。
"""

R7_SYSTEM = R6_SYSTEM + """
若整句仅表达动作（选择/改选解法、需求、优先项、撤回），不要把它当事实；
返回 task_id/revision/turn/units=[]/action，action 仅包含 kind（choose/need/priority/defer）、
key（从请求 action_options[kind] 中选择，歧义时不要猜）、quote（完整原话）、binding（原样回显 action_binding）。
choose: phone=手机，store=门店，existing_scanner=已有扫描设备，device=研究设备；need: delivery=本次交付，recurring=长期处理，null=并列；priority 按请求现有候选；defer 的 key=null。
有事实修订或混合歧义时走语义候选协议，不能同时输出动作。模型动作只是待本人确认的候选。
"""

def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate model JSON field")
        result[key]=value
    return result

def prepare(request, model, prepare_text):
    """Reuse existing host protocol validation, return messages + bounded payload."""
    needed=("text","task_id","revision","turn","facts","sources","question")
    packet={key:request[key] for key in needed}
    messages=[{"role":"system","content":SYSTEM},
              {"role":"user","content":json.dumps(packet,ensure_ascii=False,separators=(",",":"),allow_nan=False)}]
    url,body=prepare_text("modelscope",model,messages,max_tokens=1024)
    return messages,url,body

def decode(request, text):
    """Strict quote-to-offset binding; schema validation remains in Dialogue."""
    if not isinstance(text,str) or not text.strip() or len(text)>32768:
        raise ValueError("invalid candidate text")
    data=json.loads(text,object_pairs_hook=_unique,
                    parse_constant=lambda _: (_ for _ in ()).throw(ValueError("invalid JSON constant")))
    if type(data) is not dict or set(data) not in ({"task_id","revision","turn","units"},{"task_id","revision","turn","units","intent"},{"task_id","revision","turn","units","action"}):
        raise ValueError("invalid candidate envelope")
    for key in ("task_id","revision","turn"):
        if type(data[key]) is not type(request[key]) or data[key]!=request[key]:
            raise ValueError("candidate binding mismatch")
    if "action" in data:
        from .semantic import validate_action
        validate_action(request,data)
        return data
    if type(data["units"]) is not list or not 1<=len(data["units"])<=100:
        raise ValueError("invalid candidate units")
    source=request["text"]
    pos=0; units=[]
    for unit in data["units"]:
        if type(unit) is not dict or set(unit)!={"quote","status","candidates"}:
            raise ValueError("invalid semantic item")
        quote=unit["quote"]
        if type(quote) is not str or not quote.strip():
            raise ValueError("empty semantic quote")
        start=source.find(quote,pos)
        if start<0 or re.search(r"[^，。；！？,;\s]",source[pos:start]):
            raise ValueError("missing or nonliteral source span")
        end=start+len(quote)
        units.append({"start":start,"end":end,"status":unit["status"],"candidates":unit["candidates"]})
        pos=end
    if re.search(r"[^，。；！？,;\s]",source[pos:]):
        raise ValueError("missing source tail")
    return {**{k:data[k] for k in ("task_id","revision","turn")},"units":units,**({"intent":data["intent"]} if "intent" in data else {})}

def decode_bound_reply(request, model, receipt, text):
    """Convert an existing broker receipt; this function does not activate it.
    Receipt provenance/grant and request digest must be verified by the host.
    """
    if (type(receipt) is not dict or receipt.get("provider")!="modelscope"
            or receipt.get("model")!=model or receipt.get("outcome")!="success"
            or receipt.get("http_status")!=200):
        raise ValueError("no successful bound provider receipt")
    return decode(request,text)
