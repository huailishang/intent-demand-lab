"""R6 real current-chat candidates transferred manually; no automatic model or API.
Known R5 cases and review probes only; not independent acceptance.
"""
import argparse
import json
from pathlib import Path
import sys
import subprocess

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
R5=BASE.parent/"INTENT-R5-MODEL-UNDERSTANDING-20261205"
sys.path[:0]=[str(ROOT),str(R5)]
from intent_demand.dialogue import Dialogue
from intent_demand.model_bridge import decode
# Reuse fixed, known public cases only, no execution of live runner.
from run_live_r5 import CASES

NEW=json.loads((BASE/"chat-model-candidates.json").read_text(encoding="utf8"))["entries"]
OLD=json.loads((R5/"chat-model-candidates.json").read_text(encoding="utf8"))["entries"]
BY={e["case"]:e for e in NEW}

def envelope(req,e):
    assert req["text"]==e["text"],"wrong original"
    if "question" in e:assert req["question"]==e["question"],"wrong question context"
    return {**{k:req[k] for k in ("task_id","revision","turn")},"units":e["units"],
            **({"intent":e["intent"]} if "intent" in e else {})}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--evidence",required=True)
    opt=ap.parse_args()
    evidence=Path(opt.evidence)
    evidence.mkdir(parents=True,exist_ok=True)
    checks=[]
    with (evidence/"dialogues.jsonl").open("x",encoding="utf8") as f:
        def record(event,**kw):
            f.write(json.dumps({"event":event,**kw},ensure_ascii=False,default=str)+"\n");f.flush()
        def check(name,value):
            checks.append({"check":name,"pass":bool(value)})
            print(name,"PASS" if value else "FAIL",flush=True)
        def build(name,entries):
            todo=list(entries)
            def cb(req):
                if not todo:
                    record("missing_candidate",case=name,request=req)
                    raise ValueError("unexpected input")
                e=todo.pop(0)
                response=envelope(req,e)
                record("manual_chat_candidate",case=name,request=req,response=response,
                       provenance="R5/R6 current-chat authored; no provider receipt")
                return decode(req,json.dumps(response,ensure_ascii=False))
            return Dialogue(enable_shopping=True,chat_model_understander=cb),todo
        def turn(d,t,name):
            try: v=d.turn(t);err=None
            except (ValueError,PermissionError,KeyError) as e:v=d.show();err=str(e)
            record("dialogue",case=name,turn=t,state=v,error=err)
            return v,err
        for name,turns,expected in CASES:
            d,todo=build(name,[e for e in OLD if e["case"]==name])
            errors=[]
            for t in turns:
                v,err=turn(d,t,name)
                if err:errors.append((t,err))
            ok=not todo and d.route==expected
            if name=="N1":
                ok=ok and v["facts"].get("batch")=="三张" and not d.session.active_draft
            elif name=="N2":
                ok=ok and d.research_declined and d.priority is None and not d.session.active_draft and v["facts"].get("budget")=="预算500元"
                ok=ok and any(t=="选择 研究设备" for t,_ in errors) and "拒绝设备研究" in v["explanation"]
            elif name=="N3":
                ok=ok and v["facts"].get("phone_available") is False and v["facts"].get("papers_must_stay_home") is True and not d.session.active_draft
                ok=ok and any(t=="选择 手机" for t,_ in errors)
            elif name=="D2":ok=ok and d.clarifications==1 and "deadline" in d.unknown
            check("R5-known-"+name,ok)

        # Reproduce exact review E1 defect: the evaluator's old reply put
        # the first source span last. Keep it invalid, then explicit same-input retry.
        good=BY["E1-repair"]
        malformed={**good,"units":good["units"][1:]+good["units"][:1]}
        d,todo=build("E1",[BY["E1"],malformed,good])
        for t in (BY["E1"]["text"],"确认","选择 研究设备"):
            v,err=turn(d,t,"E1")
        check("E1-actual-consumer-initial",d.entry is not None and d.entry.view()["active"] and d.entry.view()["field"]=="category")
        event=d.session.current_event()
        check("E1-duplicate-selection",d.entry.receive(event)=="duplicate")
        old=d._demo_result()
        check("E1-result-accepted-duplicate",d.entry.receive_result(old)=="accepted" and d.entry.receive_result(old)=="duplicate")
        v,err=turn(d,good["text"],"E1")
        check("RV5-03-diagnostic",v["diagnostic"]=="missing or nonliteral source span" and "unparsed" in v["unknown"] and not v["research_preview"]["enabled"])
        check("E1-old-authority-revoked",not d.entry.view()["active"] and not d.session.active_draft)
        v,err=turn(d,"选择 研究设备","E1");check("E1-no-choice-while-paused",bool(err))
        v,err=turn(d,"重试理解","E1")
        check("RV5-03-recovery-candidates-only",not err and "unparsed" not in v["unknown"] and len(v["proposals"])==3 and d.research_declined is False)
        v,err=turn(d,"确认","E1")
        check("RV5-01-recompute",not err and d.research_declined and v["priority"] is None and v["need"]=="recurring" and v["first"]==["existing_scanner"] and "拒绝设备研究" in v["explanation"] and not v["research_preview"]["enabled"] and len(v["questions"])<=2)
        check("E1-confirmed-scanner",v["facts"].get("existing_scanner_available") is True and v["facts"].get("existing_scanner_accepted") is True)
        v,err=turn(d,"选择 研究设备","E1");check("E1-device-rejected",bool(err))
        v,err=turn(d,"优先 长期研究","E1");check("E1-contradictory-priority-rejected",bool(err))
        try:d.entry.receive_result(old)
        except ValueError as e:record("old_result_rejected",case="E1",error=str(e));check("E1-late-result",True)
        else:check("E1-late-result",False)
        v,err=turn(d,"选择 扫描仪","E1")
        check("E1-reuse-existing-device",not err and d.route=="self_service" and not d.entry.view()["active"] and not d.session.active_draft and not todo)

        d,todo=build("E2",[BY["E2"]])
        v,err=turn(d,BY["E2"]["text"],"E2")
        check("RV5-02-prelexical-model",not err and d.domain=="document" and len(v["proposals"])==5 and v["facts"]=={} and not todo)
        check("E2-goal-evidence",v["intent_candidate"]["needs"][0]["key"]=="delivery" and v["intent_candidate"]["goal_quote"] in BY["E2"]["text"])
        v,err=turn(d,"选择 手机","E2");check("E2-no-auto-confirm",bool(err))
        v,err=turn(d,"确认","E2")
        check("E2-phone-first",not err and v["first"]==["phone"] and v["need"]=="delivery")
        v,err=turn(d,"选择 手机","E2");check("E2-self-service",not err and d.route=="self_service" and d.entry is None and not d.session.active_draft)

        d,todo=build("other",[BY["other"],BY["other-follow"]])
        for e in (BY["other"],BY["other-follow"]):v,err=turn(d,e["text"],"other")
        check("non-document-boundary",not todo and v["domain"]=="other" and v["scope"]=="none" and d.entry is None and not d.session.active_draft)
        v,err=turn(d,"选择 研究设备","other");check("other-no-shopping",bool(err))

        d,todo=build("decline-unknown",[BY["E1"],BY["decline-only"]])
        for t in (BY["E1"]["text"],"确认","选择 研究设备",BY["decline-only"]["text"],"确认"):
            v,err=turn(d,t,"decline-unknown")
        check("decline-no-facts-clarify",not todo and v["need"]=="recurring" and v["priority"] is None and v["first"]==[] and 1<=len(v["questions"])<=2 and not d.session.active_draft)
        v,err=turn(d,"暂缓","decline-unknown");check("decline-defer",not err and d.route=="deferred" and not d.session.active_draft)

        d,todo=build("conflict",[BY["E2"],BY["conflict"],BY["conflict-repair"]])
        for t in (BY["E2"]["text"],"确认",BY["conflict"]["text"]):v,err=turn(d,t,"conflict")
        check("conflict-not-confirmed",len(v["proposals"])==1 and v["proposals"][0]["status"]=="conflict")
        v,err=turn(d,"确认","conflict")
        check("conflict-suspends-fact",v["facts"].get("phone_available") is None and "phone_available" in v["unknown"] and "phone" not in v["first"])
        v,err=turn(d,BY["conflict-repair"]["text"],"conflict");v,err=turn(d,"确认","conflict")
        check("conflict-clarified",not todo and v["facts"].get("phone_available") is False and "phone_available" not in v["unknown"] and "phone" not in v["first"])

        # Legal new result after downstream category change, duplicate and late rejection.
        d,todo=build("consumer",[BY["E1"]])
        for t in (BY["E1"]["text"],"确认","选择 研究设备","购物答复 打印机"):
            v,err=turn(d,t,"consumer")
        old=d._demo_result();check("consumer-first-result",d.entry.receive_result(old)=="accepted")
        v,err=turn(d,"换品类 扫描仪","consumer")
        try:d.entry.receive_result(old)
        except ValueError as e:record("late_rejected",case="consumer",error=str(e));check("consumer-category-invalidates",True)
        else:check("consumer-category-invalidates",False)
        new=d._demo_result()
        check("consumer-new-result-visible",d.entry.receive_result(new)=="accepted" and d.entry.view()["research_result"]==new)
        check("consumer-new-duplicate",d.entry.receive_result(new)=="duplicate")
        v,err=turn(d,"撤回","consumer")
        check("consumer-withdraw",not err and not d.entry.view()["active"] and not d.session.active_draft and not todo)
        try:d.entry.receive_result(new)
        except ValueError:check("consumer-withdraw-late-rejected",True)
        else:check("consumer-withdraw-late-rejected",False)

    summary={"mode":"CHAT_MODEL_MANUAL","known_only":True,"automatic_model":False,
             "external_api_calls":0,"cost":0,"checks":checks,"pass":sum(c["pass"] for c in checks),"total":len(checks)}
    (evidence/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in summary.items() if k!="checks"},ensure_ascii=False))
    return 0 if summary["pass"]==summary["total"] else 3

if __name__=="__main__":sys.exit(main())
