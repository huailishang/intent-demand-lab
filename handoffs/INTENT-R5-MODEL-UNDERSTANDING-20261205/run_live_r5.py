"""R5 executor: fixed synthetic cases, existing free-only ModelScope broker.
No general prompt, real user data, paid route, fallback, or automatic retry.
Operator's local free-availability observation is required before sending.
"""
import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import sys
import warnings
from datetime import datetime, timezone

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
sys.path[:0]=[str(ROOT),str(ROOT.parent/"organization-os"/"src")]
from organization_os.kernel import Kernel,Contract,canonical
from organization_os.adapter import digest
from organization_os.dh_model_route import CATALOG,Route,ModelRouteLedger
from organization_os.dh_workflow_budget import WorkflowBudget
from organization_os.dh_profile import KEY_REFS
from organization_os.live_text_candidate import credential_presence,prepare_text
from organization_os.bound_text_broker import BoundTextBroker
from intent_demand.model_bridge import prepare,decode_bound_reply
from intent_demand.dialogue import Dialogue

PROVIDER="modelscope"
MODEL="Qwen/Qwen3.8-Flash-Next"
SESSION="intent-r5-executor-20261206"
TASK="INTENT-R5-MODEL-UNDERSTANDING-20261205-executor"
CAP=20
RESERVED=10
EVIDENCE=BASE/"live-evidence"
AUTH_SHA256="b794543a361d756945a3c80d3c68c44d064c2a711298635adebad5dee359b41a"
URL="https://api-inference.modelscope.cn/v1/chat/completions"
CASES=[
("N1",["得把三张纸弄成PDF发给物业，手机就在我旁边，物业说照片也行，办完就不用了","确认","选择 手机"],"self_service"),
("N2",["每周都要扫描，不需要交电子文件，优先研究设备","确认","选择 研究设备","购物答复 打印机","暂存演示结果","换品类 扫描仪","送达旧演示结果","演示结果","我现在不想研究设备了，预算500元","确认","选择 研究设备"],None),
("N3",["交电子文件，只有这一次，手边有手机，对方接受手机采集","确认","手机被同事拿走了，纸件不能外带","确认","选择 手机"],None),
("D1",["今天要交电子文件，两页，只有这一次，手边有手机，对方接受手机扫描，先用手边工具","确认","选择 手机"],"self_service"),
("D2",["纸件得扫成电子版，只有这一次，手边有手机，大概下周","确认","可以","确认","选择 手机"],"self_service"),
("D3",["每周都要扫描，纸件不能外带，不需要交电子文件，预算800元，优先研究设备","确认","选择 研究设备","购物答复 打印机","演示结果"],"shopping_research"),
("D4",["这次交电子文件，以后常扫描，手边有手机，老师接受手机采集","确认","需求 并列","需求 本次","优先 本批","选择 手机"],"self_service"),
("D5",["每月都要扫描，交电子文件，手边有手机，对方接受手机采集","确认","需求 长期","优先 长期研究","选择 研究设备","暂存演示结果","都不要","送达旧演示结果","需求 本次","优先 现有工具","选择 手机"],"self_service"),
("D6",["每月得扫描，不需要交电子文件","确认","优先 长期研究","选择 研究设备","购物答复 打印机","购物答复 家用打印学习资料","更正预算 1000","暂存演示结果","演示结果","更正预算 500","送达旧演示结果","演示结果","换品类 扫描仪","演示结果"],"shopping_research")
]

def now():
    return datetime.now(timezone.utc).isoformat()

def emit(name,value):
    with (EVIDENCE/name).open("a",encoding="utf-8") as f:
        f.write(json.dumps(value,ensure_ascii=False,default=str)+"\n")
        f.flush()
        os.fsync(f.fileno())

def check_authority():
    raw=(BASE/"OWNER-AUTHORIZATION.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=AUTH_SHA256:
        raise PermissionError("authorization_record_changed")
    a=json.loads(raw)
    if (a["executor_cap"]!=CAP or a["evaluator_reserved"]!=RESERVED
            or a["paid"] is not False or a["synthetic_only"] is not True
            or a["provider"]!=PROVIDER or a["preferred_model"]!=MODEL):
        raise PermissionError("authorization_mismatch")
    if (PROVIDER,MODEL) not in CATALOG or ":" in MODEL:
        raise PermissionError("route_not_in_free_whitelist")

class LiveHost:
    def __init__(self,kernel,available_free_calls):
        self.k=kernel
        self.budget=WorkflowBudget(kernel)
        kernel.register(Contract(TASK,"intent-r5-synthetic-only",CAP))
        self.plan=tuple((f"call-{i:02d}",1,PROVIDER,MODEL) for i in range(1,CAP+1))
        self.budget.bind(TASK,self.plan)
        self.available=min(CAP,max(0,available_free_calls-RESERVED))
        self.case=None
        self.stop=False
        self.current_start=0
        # A new process must not reset or replay prior requests.
        if self.budget.status(TASK)["used"]!=0:
            raise PermissionError("existing_attempts_require_executor_review")
    def __call__(self,request):
        if self.stop:
            raise PermissionError("live_run_stopped")
        status=self.budget.status(TASK)
        if status["used"]>=self.available or status["phase"]!="READY":
            self.stop=True
            raise PermissionError("free_or_executor_budget_exhausted")
        messages,url,_=prepare(request,MODEL,prepare_text)
        if url!=URL or not credential_presence().get(PROVIDER):
            self.stop=True
            raise PermissionError("free_route_or_credential_unavailable")
        seq=status["used"]+1
        name=f"call-{seq:02d}"
        self.budget.reserve(TASK,name,1,PROVIDER,MODEL)
        child=TASK+"-"+name
        receipt=None
        try:
            self.k.register(Contract(child,"intent-r5-synthetic-only",1))
            ledger=ModelRouteLedger(self.k)
            ledger.bind(child,Route(models=((PROVIDER,MODEL),),max_calls=1))
            grant=ledger.reserve(child,{(PROVIDER,MODEL):"eligible"})
            broker=BoundTextBroker(self.k,child,grant,session=SESSION,role="executor",messages=messages,max_tokens=1024)
            receipt,text=broker.request(messages,session=SESSION,role="executor",live_authorized=True)
            emit("receipts.jsonl",{"at":now(),"case":self.case,"seq":seq,"request":request,"receipt":receipt,"response":text if receipt.get("outcome")=="success" else None})
            good=receipt.get("outcome")=="success" and receipt.get("http_status")==200
            self.budget.finish(TASK,name,digest(canonical(receipt)),success=good)
            if not good:
                self.stop=True
                raise PermissionError("provider_rejected_or_unknown_no_retry")
            return decode_bound_reply(request,MODEL,receipt,text)
        except Exception:
            if self.budget.status(TASK)["phase"]=="PENDING":
                self.budget.finish(TASK,name,digest(canonical({"outcome":"unknown","seq":seq})),success=False)
                self.stop=True
            raise

def run(available):
    k=Kernel(EVIDENCE/"executor-budget.sqlite")
    try:
        h=LiveHost(k,available)
        summaries=[]
        for name,turns,expected in CASES:
            if h.stop:break
            h.case=name
            # Same ordinary Dialogue engine, explicit bound-model provenance.
            # Host receipt and SQLite grant, not this callback name, prove transport.
            d=Dialogue(enable_shopping=True,bound_model_understander=h)
            errors=[]
            for t in turns:
                try:
                    state=d.turn(t)
                    err=None
                except (ValueError,PermissionError) as e:
                    err=str(e)
                    errors.append(err)
                    state=d.show()
                emit("dialogues.jsonl",{"at":now(),"source":"actual_bound_model_host","case":name,"turn":t,"error":err,"state":state})
                if h.stop:break
            state=d.show()
            s={"case":name,"route":d.route,"expected_route":expected,"route_matches":d.route==expected,
               "facts":state.get("facts",{}),"unknown":d.unknown,"research_declined":d.research_declined,
               "active_draft":bool(d.session.active_draft),"clarifications":d.clarifications,
               "corrections":d.corrections,"errors":errors}
            emit("summaries.jsonl",s);summaries.append(s)
            print(json.dumps(s,ensure_ascii=False),flush=True)
        result={"status":h.budget.status(TASK),"cases_completed":len(summaries),"reserved_evaluator":RESERVED,
                "stopped":h.stop,"semantic_score":"requires_executor_review","not_independent_evaluation":True}
        emit("run-summary.jsonl",result)
        print(json.dumps(result,ensure_ascii=False),flush=True)
        return 0 if not h.stop and len(summaries)==len(CASES) else 3
    finally:k.close()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--live",action="store_true",help="local operator only; prompts for free quota and hidden credential")
    a=ap.parse_args()
    EVIDENCE.mkdir(exist_ok=True)
    check_authority()
    if not a.live:
        print(json.dumps({"authorized":True,"model":MODEL,"free_route":URL,
             "credential_present":credential_presence().get(PROVIDER,False),
             "executor_cap":CAP,"evaluator_reserved":RESERVED,"model_calls":0,"mode":"preflight_only"},ensure_ascii=False))
        return 0
    # No uncontrolled execution, no raw credential in shell arguments or logs.
    if not sys.stdin.isatty():
        print("BLOCKED: run in a local interactive terminal; no model call.")
        return 2
    print("先查看 https://www.modelscope.cn/magicube/usage 和目标模型的原生魔搭 API-Inference 额度。")
    print("只填写当前确认可用的免费调用次数，不填魔粒余额；应按该模型每次魔粒消耗换算，留出评估10次。")
    raw=input("当前可用免费调用次数（无法确认输入0）：").strip()
    try:available=int(raw)
    except ValueError:available=0
    if available<=RESERVED:
        print("BLOCKED: free capacity not verified or only evaluator reserve remains.");return 2
    emit("free-availability.jsonl",{"at":now(),"source":"local_operator_attestation","model":MODEL,"free_calls_available":available,"paid_allowed":False,"evaluator_reserved":RESERVED})
    ref=KEY_REFS[PROVIDER]
    injected=False
    try:
        if not credential_presence().get(PROVIDER):
            with warnings.catch_warnings():
                warnings.simplefilter("error",getpass.GetPassWarning)
                key=getpass.getpass("魔搭现有 Access Token（仅本机隐藏输入，空值取消）：").strip()
            if not key:
                print("BLOCKED: credential absent.");return 2
            os.environ[ref]=key
            del key
            injected=True
        return run(available)
    finally:
        if injected:os.environ.pop(ref,None)

if __name__=="__main__":
    sys.exit(main())
