"""Known-case replay, current-chat manual candidates, no API or independent evaluation."""
import argparse,json,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
sys.path.insert(0,str(ROOT))
from intent_demand.dialogue import Dialogue
from intent_demand.model_bridge import decode
from intent_demand.service import user_view,menu
def load_rows():
    return [json.loads(l) for l in (BASE/"evidence/baseline/probe.log").read_text(encoding="utf8").splitlines() if l.startswith("{")]
FACTS={r["request"]["text"]:r["response"] for r in load_rows() if r.get("event")=="manual_chat_candidate"}
F1,F2,REV=list(FACTS)
ACTS={e["text"]:e for e in json.loads((BASE/"chat-actions.json").read_text(encoding="utf8"))["entries"]}
def response(req):
    text=req["text"]; b={k:req[k] for k in ("task_id","revision","turn")}
    if text in FACTS:
        e=FACTS[text];b.update(units=e["units"],intent=e["intent"])
    elif text in ACTS:
        e=ACTS[text]
        if "kind" in e:b.update(units=[],action={"kind":e["kind"],"key":e["key"],"quote":text,"binding":req["action_binding"]})
        else:b.update(units=e["units"])
    else:raise ValueError("no known manual candidate")
    return b
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--evidence",required=True);opt=ap.parse_args()
    folder=Path(opt.evidence);folder.mkdir(parents=True,exist_ok=True)
    checks=[]
    with (folder/"dialogues.jsonl").open("x",encoding="utf8") as f:
        def rec(event,**kw):f.write(json.dumps({"event":event,**kw},ensure_ascii=False,default=str)+"\n");f.flush()
        def check(k,v):checks.append({"check":k,"pass":bool(v)});print(k,"PASS" if v else "FAIL",flush=True)
        def build(name):
            def cb(req):
                b=response(req);rec("manual_chat_candidate",case=name,request=req,response=b,mode="CHAT_MODEL_MANUAL");return decode(req,json.dumps(b,ensure_ascii=False))
            return Dialogue(enable_shopping=True,chat_model_understander=cb)
        def turn(d,t,name):
            try:v=d.turn(t);err=None
            except (ValueError,PermissionError) as e:v=d.show();err=str(e)
            rec("dialogue",case=name,turn=t,state=v,error=err,action_history=d.action_history)
            return v,err
        d=build("F1")
        for t in (F1,"确认","还是用手边的手机吧"):
            v,err=turn(d,t,"F1")
        check("F1-natural-action-unconfirmed",not err and v["pending_action"]["key"]=="phone" and not d.route and not d.session.active_draft)
        v,err=turn(d,"确认","F1")
        check("F1-natural-action-confirmed",not err and d.route=="self_service" and d.entry is None)
        d=build("F2")
        for t in (F2,"确认","那先看看设备怎么选吧"):v,err=turn(d,t,"F2")
        check("F2-no-research-before-confirm",not err and v["pending_action"]["key"]=="device" and d.entry is None and not d.session.active_draft)
        v,err=turn(d,"确认","F2")
        check("F2-confirmed-research-consumed",not err and d.entry.view()["active"] and d.entry.view()["field"]=="category")
        check("F2-selection-idempotent",d.entry.receive(d.session.current_event())=="duplicate")
        v,err=turn(d,"购物答复 扫描仪","F2");old=d._demo_result()
        check("F2-result-and-duplicate",d.entry.receive_result(old)=="accepted" and d.entry.receive_result(old)=="duplicate")
        v,err=turn(d,REV,"F2");check("F2-revision-revokes",not err and not d.session.active_draft and not d.entry.view()["active"])
        v,err=turn(d,"确认","F2");check("F2-recomputed-scanner",not err and v["priority"] is None and v["first"]==["existing_scanner"])
        try:d.entry.receive_result(old)
        except ValueError as e:rec("late_rejected",case="F2",error=str(e));check("F2-late-rejected",True)
        else:check("F2-late-rejected",False)
        v,err=turn(d,"选择 研究设备","F2");check("F2-denied-device",bool(err))
        v,err=turn(d,"选择 已有扫描仪","F2")
        check("RV6-01-exact-natural-expression",not err and v["pending_action"]["key"]=="existing_scanner" and not d.route and not d.session.active_draft)
        v,err=turn(d,"确认","F2")
        check("F2-final-self-service",not err and d.route=="self_service" and not d.session.active_draft and not d.entry.view()["active"])
        rec("ordinary_view",case="F2",view=user_view(v),controls=menu(d,v))
        d=build("actions")
        for t in (F1,"确认","长期的事先放一边，先把这次交付办好"):v,err=turn(d,t,"actions")
        check("natural-need-proposal",not err and v["pending_action"]["kind"]=="need")
        v,err=turn(d,"确认","actions");check("natural-need-confirm",not err and d.need=="delivery")
        v,err=turn(d,"我更看重先用现成的东西","actions")
        check("natural-priority-proposal",not err and v["pending_action"]["kind"]=="priority" and d.priority is None)
        v,err=turn(d,"确认","actions");check("natural-priority-confirm",not err and d.priority=="avoid_device_purchase")
        v,err=turn(d,"还是用手边的手机吧","actions");v,err=turn(d,"确认","actions")
        check("natural-selection",not err and d.route=="self_service")
        v,err=turn(d,"这事暂时先不办了","actions")
        check("natural-defer-proposal",not err and v["pending_action"]["kind"]=="defer" and not d.session.active_draft)
        v,err=turn(d,"确认","actions");check("natural-defer-confirm",not err and d.route=="deferred")
        d=build("ambiguous")
        for t in (F1,"确认","那个比较好？"):v,err=turn(d,t,"ambiguous")
        check("ambiguous-no-implicit-selection",not err and v["pending_action"] is None and "unparsed" in v["unknown"] and not d.session.active_draft)
        v,err=turn(d,"确认","ambiguous");check("ambiguity-confirm-rejected",bool(err))
        d=Dialogue(enable_shopping=True)
        for t in ("交电子文件，只有这一次，手边有手机，对方接受手机采集","确认"):v,err=turn(d,t,"offline")
        for t in ("选择 已有扫描仪","优先 随便","需求 别的事情"):
            v,err=turn(d,t,"offline");check("offline-friendly-"+t,bool(err) and "没有识别" in err)
    summary={"mode":"CHAT_MODEL_MANUAL","known_only":True,"automatic_model":False,"api_calls":0,"checks":checks,"pass":sum(x["pass"] for x in checks),"total":len(checks)}
    (folder/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({k:v for k,v in summary.items() if k!="checks"},ensure_ascii=False))
    return 0 if summary["pass"]==summary["total"] else 3
if __name__=="__main__":sys.exit(main())
