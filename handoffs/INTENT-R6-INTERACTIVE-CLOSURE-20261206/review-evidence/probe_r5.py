"""Evaluator-authored new synthetic turns, manually transferred GPT candidates, not automated model integration."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from intent_demand.dialogue import Dialogue
from intent_demand.model_bridge import decode
def unit(q,**fields):
    return {"quote":q,"status":"understood","candidates":[{"field":k,"value":v} for k,v in fields.items()]}
def run(name,entries,turns):
    calls=[]
    def understand(req):
        calls.append(req["text"])
        return decode(req,json.dumps({**{k:req[k] for k in ("task_id","revision","turn")},"units":entries[req["text"]]},ensure_ascii=False))
    d=Dialogue(enable_shopping=True,synthetic_understander=understand)
    for t in turns:
        try: state=d.turn(t); error=None
        except (ValueError,PermissionError) as e: state=d.show();error=str(e)
        print(json.dumps({"case":name,"turn":t,"state":state,"error":error},ensure_ascii=False,default=str))
    print(json.dumps({"case":name,"calls":calls,"final":d.show(),"active_draft":bool(d.session.active_draft)},ensure_ascii=False,default=str))
    return d,calls
a="隔三岔五就得扫描家里的材料，不用交给别人，先看看设备怎么选"
b="还是算了，机器不研究了，手头那台扫描仪能用，也认可它的输出"
d,c=run("E1",{a:[unit("隔三岔五就得扫描家里的材料",household_scanning_recurs=True),unit("不用交给别人",delivery_required=False),unit("先看看设备怎么选",priority="research_home_workflow")],b:[unit("机器不研究了",research_declined=True),unit("手头那台扫描仪能用",existing_scanner_available=True),unit("也认可它的输出",existing_scanner_accepted=True),{"quote":"还是算了","status":"understood","candidates":[{"field":"research_declined","value":True}]}]},[a,"确认","选择 研究设备",b,"确认","选择 研究设备"])
print("E1_RESULT",json.dumps({"declined":d.research_declined,"active":bool(d.session.active_draft),"priority":d.show().get("priority"),"first":d.show().get("first"),"explanation":d.show().get("explanation"),"calls":len(c)},ensure_ascii=False))
x="把这三页材料弄成一个附件发给老师，她说照片可以，我手里有手机，只用这一回"
d,c=run("E2",{x:[unit("把这三页材料弄成一个附件发给老师",delivery_required=True,batch="三页"),unit("她说照片可以",phone_capture_accepted=True),unit("我手里有手机",phone_available=True),unit("只用这一回",household_scanning_recurs=False)]},[x])
print("E2_RESULT",json.dumps({"domain":d.domain,"calls":len(c),"active":bool(d.session.active_draft)},ensure_ascii=False))
