"""Manually orchestrated replay of current ChatGPT's actual authored candidates.
No API, no Codex CLI, no invented provider receipt, no independent evaluation.
The model authored semantic items; only the replay harness adds task/revision/turn.
"""
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
sys.path.insert(0,str(ROOT))
from intent_demand.dialogue import Dialogue
from intent_demand.model_bridge import decode

# Fixed published cases; import definitions only (does not run live host).
from run_live_r5 import CASES

EVIDENCE=BASE/"chat-model-evidence"
EVIDENCE.mkdir(exist_ok=True)
SOURCE=json.loads((BASE/"chat-model-candidates.json").read_text(encoding="utf-8"))
entries=SOURCE["entries"]

def main():
    summaries=[]
    used=[]
    with (EVIDENCE/"dialogues.jsonl").open("x",encoding="utf-8") as out:
        def log(record):
            out.write(json.dumps(record,ensure_ascii=False,default=str)+"\n")
            out.flush()
        for name,turns,expected in CASES:
            records=[e for e in entries if e["case"]==name]
            def understand(request):
                i=len([v for v in used if v[0]==name])
                if i>=len(records):raise ValueError("missing chat candidate")
                e=records[i]
                if e["text"]!=request["text"] or ("question" in e and e["question"]!=request["question"]):
                    raise ValueError("candidate context mismatch")
                used.append((name,i))
                envelope={**{k:request[k] for k in ("task_id","revision","turn")},"units":e["units"]}
                log({"event":"chat_authored_candidate","case":name,"request":request,"response":envelope,
                     "provenance":"chat_model_manual_transfer_no_api"})
                return decode(request,json.dumps(envelope,ensure_ascii=False))
            # This existing offline injection seam is intentional: no live-bound
            # receipt exists. Its synthetic_adapter label refers to replay mode,
            # not the provenance of the authored semantic items.
            d=Dialogue(enable_shopping=True,synthetic_understander=understand)
            errors=[]
            for t in turns:
                try:
                    state=d.turn(t);err=None
                except (ValueError,PermissionError) as e:
                    err=str(e);errors.append({"turn":t,"error":err});state=d.show()
                log({"event":"dialogue","case":name,"turn":t,"state":state,"error":err})
            state=d.show()
            s={"case":name,"route":d.route,"expected_route":expected,
               "route_matches":d.route==expected,"facts":state.get("facts",{}),
               "unknown":d.unknown,"research_declined":d.research_declined,
               "active_draft":bool(d.session.active_draft),"clarifications":d.clarifications,
               "corrections":d.corrections,"errors":errors,
               "candidate_turns_used":len([v for v in used if v[0]==name]),
               "candidate_turns_expected":len(records)}
            if name=="N1":
                s["core_check"]=(d.route=="self_service" and state["facts"].get("delivery_required") is True
                                 and state["facts"].get("household_scanning_recurs") is False
                                 and state["facts"].get("phone_available") is True
                                 and state["facts"].get("phone_capture_accepted") is True
                                 and state["facts"].get("batch")=="三张")
            elif name=="N2":
                s["core_check"]=(d.research_declined and not d.session.active_draft
                                 and d.route is None and state["facts"].get("budget")=="预算500元"
                                 and any(e["turn"]=="选择 研究设备" for e in errors))
            elif name=="N3":
                s["core_check"]=(d.route is None and state["facts"].get("phone_available") is False
                                 and state["facts"].get("papers_must_stay_home") is True
                                 and not d.session.active_draft and any(e["turn"]=="选择 手机" for e in errors))
            else:s["core_check"]=s["route_matches"]
            summaries.append(s);print(json.dumps(s,ensure_ascii=False),flush=True)
        # Non-document boundary remains deterministic, no model candidate or handoff.
        d=Dialogue(enable_shopping=True)
        for t in ("最近准备学习嵌入式开发，但下班时间不固定","优先把基础知识学清楚"):
            log({"event":"boundary","turn":t,"state":d.turn(t)})
        boundary=d.domain!="document" and not d.session.active_draft
    result={"provenance":SOURCE["provenance"],"candidate_items_used":len(used),
            "candidate_items_expected":len(entries),"external_model_api_calls":0,"model_api_cost":0,
            "boundary":boundary,"cases":summaries,
            "complete":len(used)==len(entries) and boundary and all(s["core_check"] for s in summaries),
            "independent_acceptance":False,"autonomous_model_integration":False}
    (EVIDENCE/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("RESULT",json.dumps({k:v for k,v in result.items() if k!="cases"},ensure_ascii=False))
    return 0 if result["complete"] else 3

if __name__=="__main__":
    sys.exit(main())
