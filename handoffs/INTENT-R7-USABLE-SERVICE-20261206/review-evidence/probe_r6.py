"""Evaluator new synthetic cases, actual current-chat-authored candidates, manually transferred. No model API."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from intent_demand.dialogue import Dialogue
from intent_demand.model_bridge import decode
def unit(q,**fields):
    return {"quote":q,"status":"understood","candidates":[{"field":k,"value":v} for k,v in fields.items()]}
def ent(text,units,goal=None,needs=()):
    return {"text":text,"units":units,"intent":{"domain":"document","goal_quote":goal,"needs":[{"key":k,"quote":q} for k,q in needs],"clarify":[]}}
def run(name,entries,turns):
    todo=list(entries)
    def cb(req):
        e=todo.pop(0);assert e["text"]==req["text"]
        response={**{k:req[k] for k in ("task_id","revision","turn")},"units":e["units"],"intent":e["intent"]}
        print(json.dumps({"event":"manual_chat_candidate","case":name,"request":req,"response":response},ensure_ascii=False))
        return decode(req,json.dumps(response,ensure_ascii=False))
    d=Dialogue(enable_shopping=True,chat_model_understander=cb)
    results=[]
    for t in turns:
        try: v=d.turn(t); err=None
        except (ValueError,PermissionError,KeyError) as e: v=d.show();err=str(e)
        results.append((v,err))
        print(json.dumps({"case":name,"turn":t,"state":v,"error":err},ensure_ascii=False,default=str))
    print("RESULT",name,json.dumps({"remaining":len(todo),"route":d.route,"active":bool(d.session.active_draft),"facts":d.show().get("facts"),"first":d.show().get("first"),"priority":d.show().get("priority"),"declined":d.research_declined,"errors":[e for v,e in results if e]},ensure_ascii=False))
    return d,results,todo
a="单位要四页签字材料的电子附件，今晚就得发，手机能拍，单位说照片可以，只办这一回"
e=ent(a,[unit("单位要四页签字材料的电子附件",batch="四页",delivery_required=True),unit("今晚就得发",deadline="今晚"),unit("手机能拍",phone_available=True),unit("单位说照片可以",phone_capture_accepted=True),unit("只办这一回",household_scanning_recurs=False)],"单位要四页签字材料的电子附件",[("delivery","单位要四页签字材料的电子附件")])
d,r,t=run("F1",[e],[a,"确认","选择 手机"])
print("CHECK F1",not t and d.route=="self_service" and not d.session.active_draft and d.show()["facts"].get("phone_available") is True)
a="家里每到月底都要把票据留电子档，不用发给别人，想研究个省事的设备"
b="先别看新机器了，家里旧扫描仪能用，我也接受它输出的文件"
e1=ent(a,[unit("家里每到月底都要把票据留电子档",household_scanning_recurs=True),unit("不用发给别人",delivery_required=False),unit("想研究个省事的设备",priority="research_home_workflow")],"家里每到月底都要把票据留电子档",[("recurring","家里每到月底都要把票据留电子档")])
e2=ent(b,[unit("先别看新机器了",research_declined=True),unit("家里旧扫描仪能用",existing_scanner_available=True),unit("我也接受它输出的文件",existing_scanner_accepted=True)])
d,r,t=run("F2",[e1,e2],[a,"确认","选择 研究设备","购物答复 扫描仪","暂存演示结果",b,"确认","送达旧演示结果","选择 研究设备","选择 已有扫描仪"])
print("CHECK F2",not t and d.research_declined and not d.session.active_draft and d.priority is None and d.show()["facts"].get("existing_scanner_available") is True)
