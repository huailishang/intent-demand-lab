"""R4: bounded offline Chinese dialogue, reusing the R3 decision/selection core.
No external model, API, persistence or generic natural-language understanding claim.
"""
from dataclasses import dataclass, replace, asdict
from pathlib import Path
from uuid import uuid4
import importlib.util
import json
import re
import sys
from .context import TaskContext
from .handoff import SelectionSession, RESEARCH_FIELDS
from .needs import propose_needs
from .priority import PRIORITIES, rank_needs
from .semantic import review_rule_units, validate_model_units, validate_intent, validate_action

PACKAGE = Path(__file__).resolve().parents[1] / "handoffs/INTENT-R4-NATURAL-DIALOGUE-20261203"
SHOP_SOURCE = PACKAGE / "isolated-shopping/handoffs/PRINTER-RESEARCH-ENTRY-PROTOTYPE-20261128/prototype.py"
LABELS = {
    "delivery_required":"本次需要交电子文件", "household_scanning_recurs":"持续处理纸件",
    "phone_available":"有可用手机", "phone_capture_accepted":"接收方接受手机采集",
    "papers_must_stay_home":"纸件不能外带", "existing_scanner_available":"有扫描设备",
    "existing_scanner_accepted":"接收方接受扫描设备输出", "store_service_confirmed":"门店服务条件满足",
    "batch":"本次数量", "deadline":"交付时间（原话）", "budget":"预算（原话）",
    "priority":"比较优先项", "research_declined":"不考虑设备研究",
}
# Independent field cues. No full-case response tables or sample IDs.
RULES = {
    "delivery_required": (r"(?:不用|无需|不需要)(?:再)?(?:交|提交|上传|发)电子(?:文件|版)", r"(?:交|提交|上传|发)(?:个|一份)?(?:电子(?:文件|版)|PDF|pdf)|(?:扫描|扫成)(?:电子(?:文件|版)|PDF|pdf)"),
    "household_scanning_recurs": (r"只(?:有)?这一次|就这一次|不(?:再|会|常)扫|不是长期", r"(?:每周|每月|经常|反复|长期|以后常)(?:都)?(?:要|得|需要)?(?:处理|扫描|扫|文印|打印)|持续(?:处理|扫描|扫)"),
    "phone_available": (r"没有(?:可用)?手机|手机坏了|手机不能用", r"(?:手边|家里|我)(?:就)?有(?:一部|个|可用)?手机|手机能用"),
    "phone_capture_accepted": (r"(?:对方|接收方|老师|单位)(?:说)?不(?:接受|收|让用)手机|手机(?:拍|扫)的?不(?:行|接受)", r"(?:对方|接收方|老师|单位)(?:说)?(?:接受|可以用|允许)手机|手机(?:拍|扫)的?可以"),
    "papers_must_stay_home": (r"纸(?:件|质材料|张|材料)(?:可以|能)(?:带出去|外带|带出门)", r"纸(?:件|质材料|张|材料)(?:必须留家|不能(?:带出去|外带|带出门)|不许外带)"),
    "existing_scanner_available": (r"没有(?:可用)?扫描仪|扫描仪坏了", r"(?:家里|手边|我)有(?:一台|个)?扫描仪"),
    "existing_scanner_accepted": (r"不接受扫描仪(?:扫的|输出)", r"接受扫描仪(?:扫的|输出)"),
    "store_service_confirmed": (r"门店(?:不能|不行|不满足)", r"门店(?:已确认|确认)(?:可用|满足要求)"),
    "research_declined": (r"可以考虑(?:买|研究)设备|愿意研究设备",r"不考虑(?:买|研究)设备|坚决不买|绝对不买|不研究设备"),
}
PREFERENCE = (
    ("avoid_device_purchase",r"先用(?:现有|手边)|先不买|不想买"),
    ("try_this_batch",r"先解决这次|先交这次|先弄这批|本批优先"),
    ("research_home_workflow",r"更在意长期|先研究长期|优先研究设备|优先长期"),
    ("budget",r"预算优先|成本优先|省钱优先"),
)
UNCERTAIN = re.compile(r"不知道|不确定|没问|还没|可能|也许|大概|估计|好像|是否|能不能|可不可以")
SCAN = re.compile(r"扫描|扫成|纸件|纸质|电子版|电子文件|PDF|pdf|拍成|手机拍")
PRINT = re.compile(r"文印|打印")
DIRECTION_LABELS = {"phone":"手机","existing_scanner":"扫描仪","store":"门店","device":"研究设备"}
ROUTES = {"self_service":"自助解决","verify_conditions":"先核实条件","shopping_research":"只读购物研究","deferred":"暂缓或撤回"}

@dataclass(frozen=True)
class Proposal:
    field: str
    value: object
    quote: str
    status: str = "candidate"

def parse(text, pending=None):
    """Field-level candidates only. Validate type and literal evidence before accepting."""
    out = []
    clauses = re.split(r"[，。；！？,\n;]", text)
    if pending in RULES and text.strip() in ("是","对","可以","有","不是","否","不行","没有","不知道","不确定"):
        val = None if text in ("不知道","不确定") else text in ("是","对","可以","有")
        out.append(Proposal(pending,val,text,"unknown" if val is None else "candidate"))
    else:
        for clause in clauses:
            if not clause.strip(): continue
            unsure=bool(UNCERTAIN.search(clause))
            for key,(neg,pos) in RULES.items():
                n,p=re.search(neg,clause),re.search(pos,clause)
                if n or p:
                    unknown=unsure or (n is not None and p is not None and not (n.start()<=p.start() and n.end()>=p.end()))
                    out.append(Proposal(key,None if unknown else not bool(n),clause,"unknown" if unknown else "candidate"))
            for key, pattern in (("deadline",r"今天|明天|后天|下周|月底|今晚|尽快"),("batch",r"[0-9一二两三四五六七八九十百]+[页张份]"),("budget",r"(?:预算|最多|上限|不超过)[^，。；]{0,8}?[0-9]+(?:元|块)?")):
                m=re.search(pattern,clause)
                if m: out.append(Proposal(key,None if unsure else m.group(),clause,"unknown" if unsure else "candidate"))
            for key, pattern in PREFERENCE:
                if re.search(pattern,clause):
                    out.append(Proposal("priority",None if unsure else key,clause,"unknown" if unsure else "candidate"))
    grouped={}
    for p in out:
        if p.field not in LABELS or p.quote not in text: raise ValueError("解析字段或出处无效")
        if p.value is not None:
            valid=type(p.value) is bool if p.field in RULES else (
                p.value in PRIORITIES if p.field=="priority" else isinstance(p.value,str) and len(p.value)<=100)
            if not valid: raise ValueError("候选类型无效")
        old=grouped.get(p.field)
        if old is not None and (old.status=="conflict" or old.value!=p.value):
            grouped[p.field]=Proposal(p.field,None,old.quote+"；"+p.quote,"conflict")
        else: grouped[p.field]=p
    return tuple(grouped.values())

def load_entry():
    sys.path.insert(0,str(PACKAGE.parents[1].parent/"shopping-decision-agent"))
    spec=importlib.util.spec_from_file_location("r4_isolated_entry",SHOP_SOURCE)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod.Entry

class Dialogue:
    def __init__(self, *, enable_shopping=False, synthetic_understander=None, bound_model_understander=None, chat_model_understander=None, session_factory=SelectionSession, entry_factory=None):
        self.enable_shopping=enable_shopping
        self.session=session_factory(TaskContext(uuid4().hex,1,""))
        self.entry_factory=entry_factory
        self.entry=None
        self.statement=""
        self.domain=None
        self.pending=()
        self.sources={}
        self.unknown={}
        self.question_field=None
        self.need=None
        self.priority=None
        self.research_declined=False
        self.comparison=None
        self.route=None
        self.selected=None
        self.next_step=None
        self.clarifications=0
        self.corrections=0
        self.turn_number=0
        self.generic_priority=None
        self.saved_result=None
        self.demo_notice=None
        self.semantic_history=[]
        if sum(x is not None for x in (synthetic_understander,bound_model_understander,chat_model_understander))>1:
            raise ValueError('only one understander is permitted')
        self.synthetic_understander=synthetic_understander
        self.bound_model_understander=bound_model_understander
        self.chat_model_understander=chat_model_understander
        self.model_intent=None
        self.model_goal=None
        self.unresolved_inputs={}
        self.last_failed_input=None
        self.retired_preferences=[]
        self.pending_action=None
        self.action_history=[]
        self.research_feedback=None
        self.feedback_unavailable=False
        restored=self.session.current_event()
        if restored and restored.get("route")=="shopping_research" and self.entry_factory is not None:
            draft=restored["draft"]
            self.domain="document"
            self.statement="恢复的已确认研究任务"
            self.need=draft.get("selected_need")
            self.priority=draft.get("priority")
            meta=self.session.restored_metadata()
            self.sources=meta.get("sources",{})
            self.unknown=meta.get("unknown",{})
            self.research_declined=meta.get("research_declined",False)
            self.turn_number=meta.get("turn",0)
            self.route="shopping_research"
            self.selected=draft.get("selected_direction","device")
            self.next_step="恢复当前研究状态并等待本人确认。"
            self.entry=self.entry_factory(self.session)
    def _sync_feedback(self):
        if self.entry is None or not hasattr(self.entry,"pending_feedback"):
            return
        if self.route not in ("shopping_research","verify_conditions") or self.selected!="device":
            return
        try:
            report=self.entry.pending_feedback(self.session.current_event())
            self.feedback_unavailable=False
            if report:
                self.research_feedback=report
                self.route="verify_conditions"
                self.next_step="购物研究已暂停，等待本人决定。"
            elif not self.entry.view().get("active"):
                self.research_feedback=None
                self.feedback_unavailable=True
                self.route="verify_conditions"
                self.next_step="当前研究状态不可核实，已暂停。"
            else:
                self.research_feedback=None
        except Exception:
            self.research_feedback=None
            self.feedback_unavailable=True
            self.route="verify_conditions"
            self.next_step="当前研究状态不可核实，已暂停。"
    def _assert_current(self):
        if hasattr(self.session,"assert_current"):self.session.assert_current()
    def _save_intent_metadata(self):
        if hasattr(self.session,"set_intent_metadata"):
            self.session.set_intent_metadata(sources=self.sources,unknown=self.unknown,
                priority=self.priority,research_declined=self.research_declined,turn=self.turn_number)
    def _ensure_feedback_resolved(self):
        self._assert_current()
        self._sync_feedback()
        if self.research_feedback or self.feedback_unavailable:
            raise ValueError("购物研究回传尚未处理；请先保持原要求、调整要求或撤回。")
    def invalidate(self):
        self._assert_current()
        self._save_intent_metadata()
        self.session.withdraw()
        self.pending_action=None
        self.research_feedback=None;self.feedback_unavailable=False
        self.comparison=None;self.route=None;self.selected=None;self.next_step=None
        if self.entry is not None:self.entry.view()
    def _action_options(self):
        options={"defer":[None]}
        if self.domain!="document" or self.pending or "unparsed" in self.unknown:return options
        ctx=self.session.context
        options["need"]=[n.key for n in propose_needs(ctx)]+[None]
        options["priority"]=[k for k in PRIORITIES if k!="research_home_workflow" or not self.research_declined]+[None]
        comp=self.comparison
        if comp and comp.need.confirmation=="confirmed" and comp.context==ctx:
            options["choose"]=[d.key for d in comp.directions if d.status!="conflict"
                and (d.key!="device" or (self.enable_shopping and not self.research_declined))]
        return options
    def _event_binding(self):
        event=self.session.current_event()
        return event["digest"] if event else None
    def _propose_action(self,request,response,mode):
        a=validate_action(request,response)
        self.show()
        options=self._action_options()
        if a["kind"] not in options or a["key"] not in options[a["kind"]]:
            raise ValueError("action outside current options")
        self.pending_action={**a,"task_id":self.session.context.task_id,
            "revision":self.session.context.revision,"turn":request["turn"],
            "current_binding":self._event_binding(),"mode":mode}
        self.action_history.append({"event":"proposed","candidate":self.pending_action.copy()})
        return self.show()
    def confirm_action(self):
        self._ensure_feedback_resolved()
        a=self.pending_action
        if not a:raise ValueError("没有待确认的操作。")
        self.pending_action=None
        options=self._action_options()
        if (a["task_id"]!=self.session.context.task_id or a["revision"]!=self.session.context.revision
            or a["current_binding"]!=self._event_binding() or a["kind"] not in options or a["key"] not in options[a["kind"]]):
            raise ValueError("操作已过期或不再适用，请重新选择。")
        self.action_history.append({"event":"explicit_user_confirmation","candidate":a,"turn":self.turn_number})
        if a["kind"]=="choose":return self.choose(a["key"])
        if a["kind"]=="need":return self.set_need(a["key"])
        if a["kind"]=="priority":return self.set_priority(a["key"])
        return self.choose("defer")
    def _record_unresolved(self,text,quotes,question,revision,retry_key=None):
        # An explicit retry replaces only the original unresolved turn, not
        # another identical short answer in a different question context.
        key=self.turn_number if retry_key is None else retry_key
        if quotes:
            self.unresolved_inputs[key]={"text":text,"quotes":list(quotes),"question":question,"revision":revision}
        else:
            self.unresolved_inputs.pop(key,None)
        self.last_failed_input=next(reversed(self.unresolved_inputs),None)
        if self.unresolved_inputs:
            self.unknown["unparsed"]="；".join(q for item in self.unresolved_inputs.values() for q in item["quotes"])
        else:self.unknown.pop("unparsed",None)
    def say(self,text,*,retry_key=None):
        self._ensure_feedback_resolved()
        if not isinstance(text,str) or not text.strip() or len(text)>2000:
            raise ValueError("请用不超过2000字的原话描述。")
        text=text.strip()
        if text in ("你好","谢谢","好的","明白了"):
            return self.show()
        options=self._action_options()
        action_binding=self._event_binding() or uuid4().hex
        self.invalidate()
        prior_domain=self.domain
        if not self.statement:self.statement=text
        ctx=self.session.context
        question=self.question_field
        if retry_key is not None:
            original=self.unresolved_inputs[retry_key]
            if original["text"]!=text:raise ValueError("重试原话不匹配。")
            if original["question"] and original["revision"]!=ctx.revision:
                raise ValueError("原澄清所依据的事实版本已改变；请重述完整当前条件。")
            question=original["question"]
        adapter=self.bound_model_understander or self.chat_model_understander or self.synthetic_understander
        diagnostic=None
        if adapter is None:
            # Only the no-model fallback uses lexical routing.
            if self.domain in (None,"undetermined"):
                if SCAN.search(text):self.domain="document"
                elif self.domain is None:self.domain="undetermined" if PRINT.search(text) else "other"
                elif re.search(r"打(?:印|出).*纸|纸上|电子.*打印",text):self.domain="other"
            if self.domain!="document":
                if self.statement!=text:self.statement += "；"+text
                if re.match(r"优先|最重要的是|先把",text):self.generic_priority=text
                return self.show()
            fresh=parse(text,question)
            units=review_rule_units(text,question,parse,RULES,PREFERENCE)
            mode="bounded_offline_rule"
        else:
            # Model sees the user's goal before any lexical domain decision.
            mode=("bound_model_candidate" if self.bound_model_understander is not None else
                  "chat_model_manual" if self.chat_model_understander is not None else "synthetic_adapter")
            request={"text":text,"task_id":ctx.task_id,"revision":ctx.revision,
                     "turn":self.turn_number,"facts":ctx.confirmed_facts() if prior_domain=="document" else {},
                     "sources":self.sources.copy() if prior_domain=="document" else {},
                     "question":question,"domain":prior_domain,"goal":self.model_goal,
                     "pending_unknowns":self.unknown.copy(),"action_options":options,
                     "action_binding":action_binding}
            try:
                response=adapter(request)
                if isinstance(response,dict) and "action" in response:
                    return self._propose_action(request,response,mode)
                units,raw=validate_model_units(request,response,LABELS,RULES,PRIORITIES)
                meta=validate_intent(request,response,raw,LABELS)
                proposed=meta["domain"]
                if meta["legacy"] and proposed=="unknown" and prior_domain=="document":proposed="document"
                if prior_domain=="document" and proposed!="document":
                    raise ValueError("domain change requires explicit restatement")
                self.model_intent=meta
                if meta["goal_quote"] is not None:self.model_goal=meta["goal_quote"]
                self.domain="undetermined" if proposed=="unknown" else proposed
                units=[{**u,"source":mode+" candidate"} for u in units]
                fresh=tuple(Proposal(**p) for p in raw)
                if self.domain!="document":
                    self.pending=()
                    if self.statement!=text:self.statement += "；"+text
                    self.semantic_history.append({"turn":self.turn_number,"revision":ctx.revision,"mode":mode,"units":units,"intent":meta})
                    self._record_unresolved(text,[],question,ctx.revision,retry_key)
                    return self.show()
            except Exception as exc:
                # Safe static error codes, not arbitrary provider exception payloads.
                known=("missing or nonliteral source span","missing source tail","duplicate model JSON field","invalid candidate envelope","candidate binding mismatch","invalid candidate units","invalid semantic item","empty semantic quote","invalid adapter response","stale adapter response","invalid units","invalid unit","invalid span","uncovered content","uncovered tail","invalid status","empty candidate","unexpected candidate","invalid candidate","unknown field","invalid field value","invalid intent metadata","invalid goal evidence","invalid intent proposals","invalid clarification field","out of scope document fields","invalid need candidate","invalid need evidence","need candidate lacks evidence","domain change requires explicit restatement","invalid action envelope","stale action response","mixed action and facts","invalid action candidate","invalid action evidence","stale action binding","action outside current options")
                msg=str(exc) if type(exc) is ValueError else ""
                diagnostic=msg if msg in known else ("timeout" if isinstance(exc,TimeoutError) else "candidate_unavailable_or_invalid")
                units=[{"quote":text,"status":"unresolved","fields":[],"impact":"unknown","source":mode+"_failed"}]
                fresh=()
                self.pending=()
                self.model_intent=None
                self.domain="document" if prior_domain=="document" else "undetermined"
        self.semantic_history.append({"turn":self.turn_number,"revision":ctx.revision,"mode":mode,"units":units,
                                      "intent":self.model_intent,"diagnostic":diagnostic,
                                      "prior_facts":ctx.confirmed_facts(),"prior_sources":self.sources.copy()})
        unresolved=[u["quote"] for u in units if u["status"]=="unresolved"]
        self._record_unresolved(text,unresolved,question,ctx.revision,retry_key)
        if fresh:
            self.pending=tuple({**{p.field:p for p in self.pending},**{p.field:p for p in fresh}}.values())
        return self.show()
    def confirm(self):
        self._ensure_feedback_resolved()
        if self.pending_action is not None:return self.confirm_action()
        if not self.pending:raise ValueError("没有待确认候选。")
        changes={}
        priority=self.priority;declined=self.research_declined
        sources=self.sources.copy();unknown=self.unknown.copy()
        retired=self.retired_preferences.copy();corrections=self.corrections
        for p in self.pending:
            old=priority if p.field=="priority" else (declined if p.field=="research_declined" else getattr(self.session.context,p.field))
            if old is not None and old!=p.value:corrections+=1
            if p.field=="priority":priority=p.value
            elif p.field=="research_declined":declined=p.value is not False
            else:changes[p.field]=p.value
            if p.status=="candidate":
                sources[p.field]={"quote":p.quote,"source":"本人明确确认","turn":self.turn_number}
                unknown.pop(p.field,None)
            else:
                sources.pop(p.field,None);unknown[p.field]=p.quote
        if declined and priority=="research_home_workflow":
            retired.append({"priority":priority,"source":sources.pop("priority",None),
                            "reason":"research_declined","turn":self.turn_number})
            priority=None
        if hasattr(self.session,"set_intent_metadata"):
            self.session.set_intent_metadata(sources=sources,unknown=unknown,priority=priority,
                research_declined=declined,turn=self.turn_number)
        self.session.revise(replace(self.session.context,revision=self.session.context.revision+1,statement=self.statement,**changes))
        self.priority=priority;self.research_declined=declined
        self.sources=sources;self.unknown=unknown
        self.retired_preferences=retired;self.corrections=corrections
        self.pending=()
        if self.need not in {n.key for n in propose_needs(self.session.context)}:self.need=None
        return self.show()
    def cancel(self):
        self._assert_current();self.invalidate();self.pending=();return self.show()
    def keep_confirmed(self):
        self._ensure_feedback_resolved()
        # Explicit abandonment of an unparsed correction; not inferred by the parser.
        self.unknown.pop("unparsed",None);self.unresolved_inputs.clear();self.last_failed_input=None;self.invalidate();return self.show()
    def set_need(self,key):
        self._ensure_feedback_resolved()
        if self.domain!="document" or self.pending or "unparsed" in self.unknown:raise ValueError("先核对当前需求及未理解的修订。")
        if key is not None and key not in rank_needs(self.session.context):raise ValueError("不是当前候选需求。")
        self.invalidate();self.need=key
        return self.show()
    def set_priority(self,key):
        self._ensure_feedback_resolved()
        if self.domain!="document" or self.pending or "unparsed" in self.unknown:raise ValueError("先核对当前需求及未理解的修订。")
        if key is not None and key not in PRIORITIES:raise ValueError("不是当前优先项。")
        if key=="research_home_workflow" and self.research_declined:raise ValueError("本人已拒绝设备研究；先明确更正该限制。")
        self.invalidate();self.priority=key
        self.sources["priority"]={"quote":PRIORITIES.get(key,"并列"),"source":"本人明确选择","turn":self.turn_number}
        return self.show()
    def _clarify(self,ctx,needs,comp):
        if self.unknown.get("unparsed"):
            return ["上一条原话未理解，请改述；如明确放弃该修改，可输入「保留已确认」。"]
        if self.need is None:
            for field in ("delivery_required","household_scanning_recurs"):
                if getattr(ctx,field) is None and field not in self.unknown:
                    self.question_field=field;break
            if not self.question_field and needs:return ["多个候选需求，哪个先解决？也可保留并列。"]
        elif comp and comp.clarifications:
            if comp.need.confirmation=="conditional":
                field="delivery_required" if self.need=="delivery" else "household_scanning_recurs"
                if field not in self.unknown:self.question_field=field
                else:return ["该需求仍待核，暂不能授权研究。可补充事实或暂缓。"]
            else:
                for direction,keys in (("phone",("phone_available","phone_capture_accepted")),("existing_scanner",("existing_scanner_available","existing_scanner_accepted")),("store",("papers_must_stay_home","store_service_confirmed"))):
                    if any(d.key==direction and d.status=="conditional" for d in comp.directions):
                        field=next((k for k in keys if getattr(ctx,k) is None and k not in self.unknown),None)
                        if field:self.question_field=field;break
                if not self.question_field:return ["可行性仍待核，可选择先核实一个方向或暂缓；无需重复答不知道。"]
        if self.question_field:return ["请确认："+LABELS[self.question_field]+"吗？（影响候选解法或需求是否成立）"]
        return []
    def show(self):
        try:self._assert_current()
        except ValueError:
            return {"domain":self.domain,"route":"deferred","next_step":"旧窗口已失效，请退出并重新打开。",
                    "stale_session":True,"facts":{},"directions":[],"questions":["当前任务已由其他窗口更新。"],
                    "shopping":{"active":False},"pending_action":None}
        self._sync_feedback()
        v=self._show()
        if self.research_feedback:
            v["research_feedback"]=self.research_feedback.copy()
            v["questions"]=[self.research_feedback["question"]]
            v["directions"]=[];v["first"]=[]
            v["explanation"]="购物研究已暂停。原有硬约束保持不变，等待本人决定下一步。"
            if v.get("research_preview"):v["research_preview"]["enabled"]=False
        elif self.feedback_unavailable:
            v["feedback_unavailable"]=True
            v["questions"]=["当前研究状态暂不可核实，已安全暂停。请刷新或撤回。"]
            v["directions"]=[];v["first"]=[]
            if v.get("research_preview"):v["research_preview"]["enabled"]=False
        v["pending_action"]=self.pending_action.copy() if self.pending_action else None
        if self.pending_action:
            v["questions"]=[]
            if v.get("research_preview"):v["research_preview"]["enabled"]=False
        return v
    def _show(self):
        diagnostic=self.semantic_history[-1].get("diagnostic") if self.semantic_history else None
        if self.domain!="document":
            questions=["是要将纸件转成电子文件，还是把电子文件打印出来？"] if self.domain=="undetermined" else ["最希望达成什么结果，哪个限制最重要？"]
            if "unparsed" in self.unknown:questions=["本轮理解未完成；可输入「重试理解」重新理解同一原话，或「重述」。"]
            return {"domain":self.domain,"goal_candidate":self.model_goal or self.statement,"priority_candidate":self.generic_priority,
                "intent_candidate":self.model_intent,"diagnostic":diagnostic,"unknown":self.unknown.copy(),"original":self.statement,
                "confirmation":"待本人确认","questions":questions,
                "route":self.route,"scope":"none","note":"目前完整离线决策只支持纸件数字化；其他场景仅保留原话/优先候选，不购物或套用扫描字段。"}
        ctx=self.session.context
        if "unparsed" in self.unknown:
            self.comparison=None
            self.question_field=None
            return {"domain":"document","original":self.statement,"facts":{},"sources":{},
                    "suspended_facts":ctx.confirmed_facts(),"suspended_sources":self.sources.copy(),
                    "semantic_units":self.semantic_history[-1]["units"] if self.semantic_history else [],
                    "unknown":self.unknown.copy(),"proposals":[asdict(p) for p in self.pending],
                    "needs":[],"need":None,"priority":None,"research_declined":self.research_declined,
                    "intent_candidate":self.model_intent,"diagnostic":diagnostic,
                    "questions":["有未理解的修订，已暂停决策。可输入「重试理解」重试原话，明确放弃修订（保留已确认），或输入「重述」。"],
                    "directions":[],"first":[],"explanation":"未决修订可能影响旧事实，暂不排序。",
                    "research_preview":{"scope":"read_only_product_research","enabled":False,"confirmed_context":{},"category":None,"not_authorized":["购物研究","付款及交易"]},
                    "route":self.route,"next_step":self.next_step,"shopping":self.entry.view() if self.entry is not None else None,"demo_notice":self.demo_notice}
        needs=propose_needs(ctx)
        if self.need is None and len(needs)==1:self.need=needs[0].key
        self.question_field=None
        if not self.pending and not self.route and self.need and self.comparison is None:
            self._save_intent_metadata()
            self.comparison=self.session.compare(self.need,self.priority)
        comp=self.comparison
        questions=self._clarify(ctx,needs,comp) if not self.pending and not self.route else []
        directions=[asdict(d) for d in comp.directions] if comp else []
        if self.research_declined:
            for d in directions:
                if d["key"]=="device":d.update(status="conflict",reason="本人不考虑设备研究或该限制尚待核。")
        explanation=comp.explanation if comp else ""
        if self.research_declined and comp:
            explanation="本人已拒绝设备研究；长期需求仍可保留。"+("先比较已确认可用的非购买方向；" if any(d["status"]=="available" and d["action_kind"]!="research" for d in directions) else "尚无已确认可行的非购买方向，先核实条件或暂缓。")+("保留本人当前优先标准。" if self.priority is not None else "尚无新的本人优先标准，可用方向保留并列。")
        return {"domain":"document","original":self.statement,"facts":ctx.confirmed_facts(),"sources":self.sources.copy(),
                "intent_candidate":self.model_intent,"diagnostic":diagnostic,"retired_preferences":self.retired_preferences.copy(),
                "unknown":self.unknown.copy(),"proposals":[asdict(p) for p in self.pending],
                "semantic_units":self.semantic_history[-1]["units"] if self.semantic_history else [],
                "needs":[asdict(n) for n in needs],"need":self.need,"priority":self.priority,
                "research_declined":self.research_declined,"questions":questions[:2],"directions":directions,
                "first":[k for k in comp.first if k!="device" or not self.research_declined] if comp else [],
                "explanation":explanation,
                "research_preview":{"scope":"read_only_product_research","enabled":self.enable_shopping and not self.research_declined and not self.pending,
                     "confirmed_context":{k:v for k,v in ctx.confirmed_facts().items() if k in RESEARCH_FIELDS},
                     "category":None,"not_authorized":["真实商品检索","购买建议批准","付款及交易"]},
                "route":self.route,"next_step":self.next_step,
                "shopping":self.entry.view() if self.entry is not None else None,"demo_notice":self.demo_notice}
    def choose(self,key):
        if key!="defer":self._ensure_feedback_resolved()
        if key=="defer":
            self.pending=();self.invalidate();self.route="deferred";self.next_step="保留当前确认的事实；没有购物授权。";return self.show()
        if self.pending or self.pending_action or self.domain!="document" or "unparsed" in self.unknown:raise ValueError("先核对候选事实和未理解的修改。")
        if self.comparison is None:raise ValueError("先明确本轮要解决的需求。")
        if self.comparison.need.confirmation!="confirmed":raise ValueError("先确认候选需求是否成立。")
        if key=="device" and (not self.enable_shopping or self.research_declined):raise ValueError("购物门禁未启用或本人不考虑研究。")
        if self.route and self.selected==key:return self.show()
        if self.route:
            # Explicit same-fact re-selection creates a new generation.
            self._save_intent_metadata()
            self.comparison=self.session.compare(self.need,self.priority)
        if hasattr(self.session,"set_provenance"):
            self.session.set_provenance(self.sources,self.unknown)
        self._save_intent_metadata()
        decision=self.session.select(self.comparison,key)
        self.route=decision.route;self.selected=key;self.next_step=decision.next_step
        if decision.shopping_handoff is not None:
            if self.entry is None:self.entry=(self.entry_factory or load_entry())(self.session)
            self.entry.receive(self.session.current_event())
        elif self.entry is not None:self.entry.view()
        return self.show()
    def _demo_result(self):
        if self.entry is None or not self.entry.view()["active"]:raise ValueError("没有当前研究授权。")
        v=self.entry.view()
        return {"binding":v["binding"],"research_id":v["research_id"],"result_id":uuid4().hex,
                "synthetic_research":"合成演示结果：仅验证当前研究绑定，不是真实商品证据。"}
    def turn(self,text):
        self._assert_current()
        self.turn_number+=1;self.demo_notice=None
        text=text.strip()
        self._sync_feedback()
        if text=="刷新":return self.show()
        if self.feedback_unavailable and not self.research_feedback:
            if text in ("好的","明白了","谢谢","刷新"):return self.show()
            if text in ("撤回","暂缓","都不要"):
                self.invalidate();self.pending=();self.question_field=None
                self.route="deferred";self.next_step="研究状态不可核实，已停止当前研究。"
                return self.show()
            raise ValueError("研究状态不可核实，不能继续或调整；请刷新或撤回。")
        if self.research_feedback:
            if text in ("好的","明白了","谢谢"):return self.show()
            if text in ("保持原要求","调整要求","撤回","暂缓","都不要"):
                self.invalidate()
                self.pending=()
                self.question_field=None
                self.route="deferred"
                self.next_step={"保持原要求":"原有要求保持不变，购物研究已停止。",
                                "调整要求":"购物研究已停止，请说明需要调整的条件；新条件须重新确认。",
                                "撤回":"已撤回当前购物研究，旧请求和迟到结果均失效。",
                                "暂缓":"已暂缓当前研究。","都不要":"已停止当前研究。"}.get(text,"已撤回当前购物研究。")
                return self.show()
            raise ValueError("购物研究已暂停。请先选择保持原要求、调整要求或撤回。")
        if text=="确认":return self.confirm()
        if self.pending_action and text not in ("你好","谢谢","好的","明白了"):
            self.pending_action=None
        if text=="取消":return self.cancel()
        if text=="保留已确认":return self.keep_confirmed()
        if text=="重试理解":
            if self.last_failed_input is None:raise ValueError("没有待重试的原话。")
            key=self.last_failed_input
            return self.say(self.unresolved_inputs[key]["text"],retry_key=key)
        if text=="重述":
            self.invalidate()
            ctx=self.session.context
            self.session.revise(TaskContext(ctx.task_id,ctx.revision+1,""))
            self.statement="";self.domain=None;self.pending=();self.sources={};self.unknown={}
            self.question_field=None;self.need=None;self.priority=None;self.research_declined=False
            self.generic_priority=None;self.model_intent=None;self.model_goal=None
            self.unresolved_inputs.clear();self.last_failed_input=None;self.retired_preferences=[]
            return self.show()
        if text in ("暂缓","都不要","撤回"):return self.choose("defer")
        for prefix,mapping,handler in (
            ("需求 ",{"本次":"delivery","长期":"recurring","并列":None},self.set_need),
            ("优先 ",{"现有工具":"avoid_device_purchase","本批":"try_this_batch","长期研究":"research_home_workflow","预算":"budget","并列":None},self.set_priority),
            ("选择 ",{v:k for k,v in DIRECTION_LABELS.items()},self.choose)):
            if text.startswith(prefix):
                label=text[len(prefix):].strip()
                if label in mapping:return handler(mapping[label])
                if any(x is not None for x in (self.chat_model_understander,self.bound_model_understander,self.synthetic_understander)):
                    return self.say(text)
                raise ValueError("没有识别出这个选项。请从当前展示的方向或需求中选择，或补充说明。")
        if text in ("研究无合格结果","研究约束冲突"):
            if self.entry is None or not hasattr(self.entry,"feedback"):raise ValueError("无现行研究回传入口")
            current=self.entry.view()
            report=self.entry.feedback("NO_QUALIFIED_CANDIDATE" if text=="研究无合格结果" else "HARD_CONSTRAINT_CONFLICT",binding=current["binding"])
            return self.show()
        if text=="暂存演示结果":
            self.saved_result=self._demo_result();self.demo_notice="已暂存合成结果，尚未送达。";return self.show()
        if text in ("演示结果","送达旧演示结果"):
            if self.entry is None:raise ValueError("尚无购物研究授权")
            r=self._demo_result() if text=="演示结果" else self.saved_result
            if r is None:raise ValueError("没有暂存演示结果。")
            receipt=self.entry.receive_result(r)
            self.demo_notice=("已受理合成研究结果，回执："+receipt["receipt_id"] if isinstance(receipt,dict) else receipt);return self.show()
        for prefix,field in (("购物答复 ",None),("换品类 ","category"),("更正用途 ","usage"),("更正预算 ","budget_max_cny")):
            if text.startswith(prefix):
                if self.entry is None:raise ValueError("尚无购物研究授权")
                answer=text[len(prefix):]
                if field is None:self.entry.answer(answer)
                elif field=="category":self.entry.change_category(answer)
                else:self.entry.change_condition(field,answer)
                return self.show()
        if self.question_field:self.clarifications+=1
        return self.say(text)

def human_text(v):
    def val(x):
        if x is None:return "待核"
        if type(x) is bool:return "是" if x else "否"
        return PRIORITIES.get(x,str(x)) if isinstance(x,str) else str(x)
    lines=[]
    if v["domain"]!="document":
        lines=["目前理解（候选）："+v["goal_candidate"],v["note"]]
        if v.get("priority_candidate"):lines.append("本人提出的优先候选："+v["priority_candidate"])
    else:
        lines=["当前理解："+v["original"]]
        for k,x in v["facts"].items():
            lines.append("已确认："+LABELS[k]+" = "+val(x)+"；依据："+v["sources"].get(k,{}).get("quote","本人确认"))
        for k,x in v["unknown"].items():lines.append("待核/未理解："+LABELS.get(k,k)+"；原话："+x)
        if v["proposals"]:
            lines.append("请核对本轮候选（尚未确认）：")
            for p in v["proposals"]:lines.append("  "+LABELS[p["field"]]+" = "+val(p["value"])+"；依据："+p["quote"]+"；"+p["status"])
            lines.append("输入「确认」，或直接补充/纠正原话；「取消」放弃本轮候选。")
        else:
            for n in v["needs"]:lines.append("需求"+("（当前）" if v["need"]==n["key"] else "")+"："+n["outcome"]+"（"+("已确认" if n["confirmation"]=="confirmed" else "待核")+ "）")
            if not v["needs"]:lines.append("目前没有已确认的文印任务，可暂缓。")
            if v["priority"]:lines.append("本人优先项："+val(v["priority"]))
            if v["explanation"]:lines.append(v["explanation"])
            for d in v["directions"]:
                lines.append(("优先 · " if d["key"] in v["first"] else "")+d["title"]+"｜"+{"available":"可尝试","conditional":"待核","conflict":"不适用"}[d["status"]]+"｜"+d["reason"]+
                             ("；输入「选择 "+DIRECTION_LABELS[d["key"]]+"」" if d["status"]!="conflict" else ""))
            if v["research_preview"]["enabled"]:lines.append("研究范围预览：仅传递已确认的最小约束，品类待确认；无真实商品API、购买或支付权限。")
        if v["route"]:lines.append("当前分流："+ROUTES[v["route"]]+"。"+str(v["next_step"] or ""))
        s=v["shopping"]
        if s and s["active"]:
            lines.append("隔离购物研究："+str(s["confirmed"])+"；"+s["question"])
            lines.append("输入「购物答复 内容」；可换品类、更正用途、更正预算。")
            if s["research_result"]:lines.append(s["research_result"]["synthetic_research"])
            if v["demo_notice"]:lines.append("演示结果："+v["demo_notice"])
    if v.get("pending_action"):
        a=v["pending_action"]
        label=({"choose":DIRECTION_LABELS,"need":{"delivery":"本次","recurring":"长期",None:"并列"},
                "priority":{**PRIORITIES,None:"并列"},"defer":{None:"暂缓或撤回"}}[a["kind"]]).get(a["key"],"")
        lines.append("待本人确认的操作："+label+"；依据："+a["quote"]+"。输入「确认」才执行，或「取消」。")
    if v.get("diagnostic"):lines.append("理解诊断："+v["diagnostic"])
    if v.get("intent_candidate") and v["intent_candidate"].get("goal_quote"):
        lines.append("模型目标候选（待本人核对）："+v["intent_candidate"]["goal_quote"])
    for q in v.get("questions",[]):lines.append("需要澄清："+q)
    return "\n".join(lines)

def main():
    import argparse
    parser=argparse.ArgumentParser(description="R6 中文交互；默认保守规则，显式手工模型模式；无真实交易")
    parser.add_argument("--isolated-shopping",action="store_true",help="仅启用已通过本地门禁的隔离研究")
    parser.add_argument("--json",action="store_true",help="仅供实验复核的结构化输出")
    parser.add_argument("--chat-manual",action="store_true",help="由独立会话模型操作员传递候选；非自动调用，不输入私人信息")
    args=parser.parse_args()
    def manual(request):
        from .model_bridge import R7_SYSTEM,decode
        print("=== 模型操作员区：仅合成文印，复制提示和请求给当前会话模型；不由普通用户填结构体 ===")
        print(R7_SYSTEM)
        print(json.dumps(request,ensure_ascii=False))
        return decode(request,input("模型操作员候选JSON> "))
    d=Dialogue(enable_shopping=args.isolated_shopping,chat_model_understander=manual if args.chat_manual else None)
    print("请直接输入想解决的问题。需求 本次/长期/并列；优先 现有工具/本批/长期研究/预算/并列；选择 手机/扫描仪/门店/研究设备；暂缓/撤回；退出。输入不会保存。")
    while True:
        try: text=input("你> ")
        except (EOFError,KeyboardInterrupt):break
        if text.strip()=="退出":break
        try:
            v=d.turn(text)
            print(json.dumps(v,ensure_ascii=False) if args.json else human_text(v))
        except (ValueError,KeyError) as e:print("未执行："+str(e))
if __name__=="__main__":main()
