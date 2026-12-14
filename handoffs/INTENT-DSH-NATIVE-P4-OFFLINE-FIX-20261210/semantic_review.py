"""P4 narrow candidate evidence review; no provider or host calls.
Conservative eligibility checks, not a general natural-language truth oracle.
"""
import re
from intent_demand.model_bridge import decode
from intent_demand.semantic import validate_model_units,validate_intent
from intent_demand.dialogue import LABELS,RULES,PRIORITIES

FIELD_DEFINITIONS={
 "phone_available":"当前本人能否使用手机；拥有手机不必然可用。",
 "phone_capture_accepted":"接收方明确接受/拒绝手机拍摄或扫描产物；不等于手机可用。",
 "existing_scanner_available":"本人已有扫描设备当前可用/不可用；不等于接收方接受输出。",
 "existing_scanner_accepted":"接收方明确接受/拒绝已有扫描设备产生的文件；不等于设备可用或门店服务可用。",
 "store_service_confirmed":"明确核实外部门店/打印店/文印店的扫描服务条件满足或不满足；认可扫描件绝不等于门店已核实。",
 "research_declined":"本人明确拒绝/接受研究新设备；已有设备不自动等于拒绝购买。",
 "household_scanning_recurs":"明确持续、重复处理纸件才为 true；一次性为 false。",
 "delivery_required":"本次需交付电子文件；不能由其他条件推断。",
 "papers_must_stay_home":"明确限制纸件外带。",
 "priority":"本人明确表达取舍或优先顺序；一次性、已有设备不是优先级。",
}
PROMPT_ADDENDUM="""【字段和证据语义】每项候选对应本轮原话明确支持的主体、条件、极性。字段名不可混用。"""
PROMPT_ADDENDUM+="\n"+"\n".join(k+"："+v for k,v in FIELD_DEFINITIONS.items())
PROMPT_ADDENDUM+="""
对多项事实分别引用最小足以支持的连续原文；同一片段只有同时明确支持多个事实时才复用。
既有扫描仪可以使用与接收方认可扫描输出分别是两个事实，接收方认可扫描件不是门店条件。
若当前 question 精确指向某字段，明确短答可以引用当前短答；否则没有主体或条件证据则保留未知，不补充事实。
事实候选与动作候选必须互斥；不要输出另一种结构的 null 字段。当前 text 才能作为引用；历史 goal/facts/sources 只用于理解上下文。
needs 只能包含本轮明确为 true 的对应需求，优先项必须有明确取舍证据。无新目标则 goal_quote=null，needs=[]。
输出前自查每个字段是否有本轮证据、有无额外事实、引文和极性是否一致；无法确认则标为 uncertain/unresolved。"""
# Only four confusion-prone fields are covered here. These are conservative
# evidence eligibility checks, not inferred business facts or a replacement model.
PHONE=r"手机|移动电话"
SCANNER=r"扫描仪|扫描设备|扫描机|扫描件|扫描输出|扫描文件"
STORE=r"门店|打印店|文印店|复印店|图文店|扫描店|店家|店里|店铺|商家|外部服务|外面的店"
ACCEPT=r"认可|接受|接收|同意|允许|拒绝|不收|能收|可收|收下|不认|不让|不允许|符合|合格|不行|可以|没问题"
SERVICE=r"确认|核实|问过|答复|告诉|承诺|提供|能做|不能做|可以|不可以|满足|不满足|可用|不可用|支持|不支持|能扫|不能扫|不行|没问题"
AVAILABLE=r"可用|可以用|能用|不能用|不.*用|有|没有|坏|维修|故障|借走|拿走|手边|闲置|正常|无法|不在"
SHORT_YES={"是","对","可以","有","认可","接受","没问题","行","嗯"}
SHORT_NO={"不是","否","不行","没有","不可以","不接受","不认可","不能"}
def compact(q):return re.sub(r"[，。；！？,;\s]+","",q)
def evidence_issue(request,field,value,quote):
    if value is None:return None
    if field not in {"phone_capture_accepted","existing_scanner_available","existing_scanner_accepted","store_service_confirmed"}:return None
    q=compact(quote)
    # Only an exact current question permits a context-dependent short answer.
    if request.get("question")==field and q in (SHORT_YES if value is True else SHORT_NO):
        return None
    if field=="store_service_confirmed":
        if not re.search(STORE,q) or not re.search(SERVICE,q):return "store_subject_or_service_missing"
    elif field=="existing_scanner_available":
        if not re.search(SCANNER,q) or not re.search(AVAILABLE,q):return "scanner_availability_evidence_missing"
    else:
        subject=PHONE if field=="phone_capture_accepted" else SCANNER
        if not re.search(subject,q) or not re.search(ACCEPT,q):return "acceptance_subject_or_evidence_missing"
        # '设备可以用' is availability, not recipient acceptance.
        if not re.search(r"对方|接收方|收件|收件人|老师|单位|客户|审核|认可|接受|接收|同意|允许|拒绝|不收|能收|可收|收下|不认|不让|合格|符合",q):
            return "recipient_acceptance_evidence_missing"
    return None

def validate_candidate(request,text):
    decoded=decode(request,text)
    if "action" in decoded:return decoded
    units,raw=validate_model_units(request,decoded,LABELS,RULES,PRIORITIES)
    meta=validate_intent(request,decoded,raw,LABELS)
    issues=[]
    # Inspect each original evidence span, before grouping/merging can mask mismatch.
    for u in decoded["units"]:
        if u["status"]!="understood":continue
        q=request["text"][u["start"]:u["end"]]
        for c in u["candidates"]:
            issue=evidence_issue(request,c["field"],c["value"],q)
            if issue:issues.append({"field":c["field"],"quote":q,"reason":issue})
    if request.get("domain")=="document" and not meta["legacy"] and meta["domain"]!="document":
        issues.append({"reason":"domain_change_requires_restatement"})
    if issues:raise ValueError("semantic_evidence_mismatch",issues)
    return decoded
