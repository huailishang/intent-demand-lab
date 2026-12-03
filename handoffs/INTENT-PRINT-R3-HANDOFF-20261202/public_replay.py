"""R3 public-only replay using the current decision entry, no holdout."""
from test_r3 import SelectionSession, TaskContext, Entry, replace, asdict, log, result
from intent_demand.needs import propose_needs
from intent_demand.priority import rank_needs
def c(**facts):
    return TaskContext("public-r3",1,"公开合成文印任务",**facts)
def check(case,s,comparison,decision=None):
    log(case,needs=[asdict(n) for n in propose_needs(s.context)],
        comparison=asdict(comparison) if comparison else None,
        decision=asdict(decision) if decision else None,
        event=s.current_event(),active_draft=s.active_draft)
def no_draft(s,d):
    assert d.shopping_handoff is None and s.active_draft is None
    assert s.current_event()["draft"] is None and s.current_event()["scope"]=="none"
s=SelectionSession(c(delivery_required=True,household_scanning_recurs=False,phone_available=True,phone_capture_accepted=True,batch="一页"))
x=s.compare("delivery","avoid_device_purchase")
assert x.first==("phone",) and [n.key for n in propose_needs(s.context)]==["delivery"]
d=s.select(x,"phone");assert d.route=="self_service";no_draft(s,d);check("D01",s,x,d)
s=SelectionSession(c(delivery_required=False,household_scanning_recurs=True,papers_must_stay_home=True,batch="每月多批"))
x=s.compare("recurring","budget");assert not x.first and next(d for d in x.directions if d.key=="store").status=="conflict"
d=s.select(x,None);no_draft(s,d);check("D02",s,x,d)
s=SelectionSession(c(delivery_required=True,household_scanning_recurs=False,phone_available=True,deadline="今天"))
x=s.compare("delivery");assert "device" not in x.first and "接收方" in x.clarifications[0]
d=s.select(x,"phone");assert d.route=="verify_conditions";no_draft(s,d);check("D03",s,x,d)
s=SelectionSession(c(delivery_required=True,household_scanning_recurs=True,phone_available=True,phone_capture_accepted=True))
assert set(rank_needs(s.context))=={"delivery","recurring"}
assert rank_needs(s.context,"delivery")==("delivery",) and rank_needs(s.context,"recurring")==("recurring",)
a=s.compare("delivery","avoid_device_purchase");assert a.first==("phone",)
b=s.compare("recurring","research_home_workflow");assert b.first==("device",)
d=s.select(b,None);no_draft(s,d);check("D04",s,b,d);log("D04.previous",comparison=asdict(a))
s=SelectionSession(c(delivery_required=False,household_scanning_recurs=True))
x=s.compare("recurring","research_home_workflow");d=s.select(x,"device")
assert d.shopping_handoff["category"] is None and "budget" not in d.shopping_handoff["confirmed_context"]
assert s.select(x,"device")==d and d.shopping_handoff["scope"]=="read_only_product_research"
e=Entry(s);assert e.receive(s.current_event())=="shopping_research" and e.view()["field"]=="category"
check("D05",s,x,d);log("D05.consumer",state=e.view())
s=SelectionSession(c(delivery_required=True,household_scanning_recurs=True,phone_available=True,phone_capture_accepted=True))
x=s.compare("recurring","research_home_workflow");d=s.select(x,"device");old=s.current_event()
e=Entry(s);assert e.receive(old)=="shopping_research";r=result(e);assert e.receive_result(r)=="accepted"
y=s.compare("delivery","avoid_device_purchase");d=s.select(y,"phone");assert e.receive(s.current_event())=="self_service";no_draft(s,d)
s.withdraw();assert e.receive(s.current_event())=="deferred";s.revise(replace(s.context,revision=2));assert e.receive(s.current_event())=="deferred"
before=e.view()
for fn,arg in ((e.receive,old),(e.receive_result,r)):
    try:fn(arg)
    except ValueError:pass
    else:raise AssertionError("old event accepted")
assert e.view()==before and s.active_draft is None
check("D06",s,None);log("D06.consumer",state=e.view(),old_result_rejected=True)
s=SelectionSession(c(delivery_required=False,household_scanning_recurs=False))
assert not propose_needs(s.context);d=s.withdraw();no_draft(s,d);check("D07",s,None,d)
s=SelectionSession(c(delivery_required=True,household_scanning_recurs=False))
x=s.compare("delivery");d=s.select(x,None);no_draft(s,d);check("D07.refusal",s,x,d)
s=SelectionSession(c(delivery_required=True,household_scanning_recurs=False,existing_scanner_available=True,existing_scanner_accepted=True,papers_must_stay_home=False,store_service_confirmed=True))
for key in ("existing_scanner","store"):
    x=s.compare("delivery","avoid_device_purchase");assert key in x.first;d=s.select(x,key);assert d.route=="self_service";no_draft(s,d);check("D08."+key,s,x,d)
s=SelectionSession(c(delivery_required=True))
x=s.compare("delivery");assert all(next(d for d in x.directions if d.key==k).status=="conditional" for k in ("existing_scanner","store"))
d=s.select(x,"store");assert d.route=="verify_conditions";no_draft(s,d);check("D08.unknown",s,x,d)
log("public_replay_complete",passed=8,total=8)
