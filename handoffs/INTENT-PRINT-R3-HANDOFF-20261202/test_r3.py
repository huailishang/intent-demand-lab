"""R3 frozen gate families. Actual isolated shopping Entry and original chat_bridge."""
from copy import deepcopy
from dataclasses import replace, asdict
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
SHOP = REPO.parent / "shopping-decision-agent"
SOURCE = Path(__file__).resolve().parent / "isolated-shopping/handoffs/PRINTER-RESEARCH-ENTRY-PROTOTYPE-20261128/prototype.py"
sys.path.insert(0,str(REPO))
sys.path.insert(0,str(SHOP))
sys.dont_write_bytecode=True
def prohibit(*a, **k):
    raise RuntimeError("offline R3: network prohibited")
socket.socket.connect=prohibit
socket.socket.connect_ex=prohibit
socket.create_connection=prohibit
socket.getaddrinfo=prohibit
from intent_demand.context import TaskContext
from intent_demand.handoff import SelectionSession, choose
from intent_demand.priority import compare
from shopping_decision import chat_bridge
spec=importlib.util.spec_from_file_location("actual_shopping_candidate",SOURCE)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
Entry=mod.Entry
def log(tag, **data):
    print(json.dumps({"check":tag,**data},ensure_ascii=False,default=str),flush=True)
log("actual_source",source=str(SOURCE),sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    bridge=str(chat_bridge.__file__),bridge_sha256=hashlib.sha256(Path(chat_bridge.__file__).read_bytes()).hexdigest())
def session(task="r3-public"):
    return SelectionSession(TaskContext(task,1,"合成文印研究",delivery_required=True,
           household_scanning_recurs=True,phone_available=True,phone_capture_accepted=True))
def grant(s):
    c=s.compare("recurring","research_home_workflow")
    s.select(c,"device")
    return s.current_event()
def result(e, text="合成研究结果，非真实商品证据"):
    v=e.view()
    return {"binding":v["binding"],"research_id":v["research_id"],"result_id":"result-one","synthetic_research":text}
class Gates(unittest.TestCase):
    def reject(self,e,fn,payload,tag):
        before=e.view()
        with self.assertRaises(ValueError) as ex: fn(payload)
        after=e.view()
        self.assertEqual(before,after)
        log(tag,error=str(ex.exception),before=before,after=after)
    def start(self):
        s=session(); ev=grant(s); e=Entry(s)
        self.assertEqual(e.receive(ev),"shopping_research")
        return s,e,ev
    def test_G1_normal(self):
        s,e,ev=self.start(); v=e.view()
        self.assertTrue(v["active"]);self.assertEqual(v["field"],"category")
        self.assertEqual(v["confirmed"],{});self.assertIsNone(v["draft"]["category"])
        self.assertFalse(any(v["safe"].values()))
        self.assertEqual(v["binding"]["generation"],ev["generation"])
        log("G1.accept",returned="shopping_research",event=ev,state=v)
        self.assertEqual(e.answer("打印机")["field"],"usage")
        self.assertNotIn("usage",e.view()["confirmed"])
    def test_G2_duplicate_conflict(self):
        s,e,ev=self.start();before=e.view()
        ret=e.receive(ev);self.assertEqual(ret,"duplicate");self.assertEqual(before,e.view())
        log("G2.duplicate",returned=ret,before=before,after=e.view())
        bad=deepcopy(ev);bad["draft"]["outcome"]="改变授权载荷"
        bad["digest"]=mod.fingerprint({k:v for k,v in bad.items() if k!="digest"})
        self.reject(e,e.receive,bad,"G2.same_generation_conflict")
    def test_G3_missing_forged_preview_tamper(self):
        s,e,ev=self.start()
        for key in ("selection_id","comparison_id","digest"):
            bad=deepcopy(ev);bad.pop(key)
            self.reject(e,e.receive,bad,"G3.missing_"+key)
        unbound=Entry();self.reject(unbound,unbound.receive,ev,"G3.no_authority")
        other=session();fake=grant(other)
        self.reject(e,e.receive,fake,"G3.forged_authority_same_task")
        c=compare(s.context,"recurring","research_home_workflow")
        preview={"comparison":asdict(c),"decision":asdict(choose(s.context,c,"device"))}
        self.reject(e,e.receive,preview,"G3.legacy_preview")
        bad=deepcopy(ev);bad["draft"]["confirmed_context"]["budget"]="999999"
        bad["digest"]=mod.fingerprint({k:v for k,v in bad.items() if k!="digest"})
        self.reject(e,e.receive,bad,"G3.rehashed_tamper")
        # Public-looking confirmation string and IDs without an explicit event.
        no=session("no-select");no.compare("recurring","research_home_workflow")
        unselected=Entry(no);self.reject(unselected,unselected.receive,ev,"G3.no_selection")
    def test_G4_switch_scope(self):
        s,e,ev=self.start();old_result=result(e); other=session("other-task");other_event=grant(other)
        self.reject(e,e.receive,other_event,"G4.cross_task")
        bad=deepcopy(ev);bad["scope"]="checkout";bad["draft"]["scope"]="checkout"
        bad["digest"]=mod.fingerprint({k:v for k,v in bad.items() if k!="digest"})
        self.reject(e,e.receive,bad,"G4.scope")
        e.bind_session(other);ret=e.receive(other_event);self.assertEqual(ret,"shopping_research")
        self.assertEqual(e.view()["binding"]["task_id"],"other-task")
        log("G4.explicit_switch",returned=ret,state=e.view())
        self.reject(e,e.receive,ev,"G4.old_task")
        self.reject(e,e.receive_result,old_result,"G4.old_task_result")
    def test_G5_withdrawal(self):
        s,e,ev=self.start();r=result(e);self.assertEqual(e.receive_result(r),"accepted")
        s.withdraw();rev=s.current_event()
        ret=e.receive(rev);self.assertEqual(ret,"deferred")
        before=e.view();self.assertFalse(before["active"]);self.assertIsNone(before["research_result"])
        self.assertEqual(e.receive(rev),"duplicate");self.assertEqual(before,e.view())
        log("G5.upstream_withdraw",returned=ret,state=before)
        self.reject(e,e.receive,ev,"G5.old_request")
        self.reject(e,e.receive_result,r,"G5.old_result")
        ev=grant(s);self.assertEqual(e.receive(ev),"shopping_research");e.withdraw()
        self.assertFalse(e.view()["active"]);self.reject(e,e.receive,ev,"G5.local_withdraw")
    def test_G6_reselect_revision(self):
        s,e,ev=self.start();r=result(e);e.receive_result(r)
        comp=s.compare("delivery","avoid_device_purchase")
        self.assertFalse(e.view()["active"])
        s.select(comp,"phone");new=s.current_event()
        self.assertEqual(new["revision"],ev["revision"]);self.assertGreater(new["generation"],ev["generation"])
        self.assertEqual(e.receive(new),"self_service");self.assertFalse(e.view()["active"])
        log("G6.same_fact_reselect",event=new,state=e.view())
        self.reject(e,e.receive,ev,"G6.old_selection")
        self.reject(e,e.receive_result,r,"G6.old_result")
        s.revise(replace(s.context,revision=2));changed=s.current_event()
        self.assertEqual(e.receive(changed),"deferred")
        with self.assertRaises(ValueError): s.select(comp,"phone")
        fresh=grant(s);self.assertEqual(e.receive(fresh),"shopping_research")
        self.assertEqual(e.view()["binding"]["revision"],2)
        self.reject(e,e.receive,ev,"G6.old_revision")
        self.reject(e,e.receive_result,r,"G6.old_revision_result")
    def test_G7_result_slot(self):
        s,e,ev=self.start();r=result(e);before=e.view()
        self.assertIsNone(before["research_result"])
        ret=e.receive_result(r);self.assertEqual(ret,"accepted")
        after=e.view();self.assertEqual(after["research_result"],r)
        self.assertEqual(after["confirmed"],before["confirmed"])
        self.assertFalse(any(after["safe"].values()))
        log("G7.current_result",returned=ret,before=before,after=after)
        self.assertEqual(e.receive_result(r),"duplicate");self.assertEqual(after,e.view())
        self.reject(e,e.receive_result,dict(r,synthetic_research="同ID不同内容"),"G7.result_conflict")
        self.reject(e,e.receive_result,dict(r,research_id="wrong"),"G7.wrong_research")
        bad=deepcopy(r);bad["binding"]["revision"]=True
        self.reject(e,e.receive_result,bad,"G7.type_tamper")
        self.reject(e,e.receive_result,dict(r,transaction=True),"G7.overreach")
        fresh=grant(s);self.assertEqual(e.receive(fresh),"shopping_research")
        r2=result(e,"新选择的合成结果");self.assertEqual(e.receive_result(r2),"accepted")
        self.reject(e,e.receive_result,r,"G7.late_after_reselect")
        self.assertEqual(e.view()["research_result"],r2)
        s.withdraw();self.assertFalse(e.view()["active"])
        self.reject(e,e.receive_result,r2,"G7.late_after_withdraw")
    def test_G8_rebuild_direct(self):
        s,e,ev=self.start();r=result(e);s.withdraw()
        rebuilt=Entry(s);self.reject(rebuilt,rebuilt.receive,ev,"G8.rebuilt_invalid")
        cold=Entry(session());self.reject(cold,cold.receive,ev,"G8.cold_session")
        current=grant(s);new=Entry(s);self.assertEqual(new.receive(current),"shopping_research")
        self.reject(new,new.receive_result,r,"G8.rebuilt_old_result")
        new.direct();v=new.view();self.assertEqual(v["field"],"category");self.assertEqual(v["confirmed"],{})
        self.assertEqual(new.answer("打印机")["field"],"usage")
        self.reject(new,new.receive,current,"G8.direct_old_request")
        before=new.view();self.assertEqual(new.receive(s.current_event()),"duplicate");self.assertEqual(before,new.view())
        log("G8.direct_delayed_revocation",state=before)
        direct=Entry();direct.direct();self.assertEqual(direct.view()["field"],"category")
        log("G8.direct",state=direct.view())
    def test_G9_decision(self):
        c=TaskContext("new-general",1,"急需传文件",delivery_required=True,household_scanning_recurs=False,phone_available=True)
        s=SelectionSession(c);comp=s.compare("delivery")
        self.assertNotIn("device",comp.first);self.assertIn("接收方",comp.clarifications[0])
        self.assertEqual(len(comp.clarifications),1)
        self.assertEqual(s.select(comp,"phone").route,"verify_conditions")
        log("G9.urgent",comparison=asdict(comp),event=s.current_event())
        c2=replace(c,task_id="conditional",delivery_required=None,household_scanning_recurs=None)
        s=SelectionSession(c2);comp=s.compare("recurring","research_home_workflow")
        self.assertEqual(comp.need.confirmation,"conditional")
        self.assertIn("反复",comp.clarifications[0])
        with self.assertRaises(ValueError): s.select(comp,"device")
        self.assertIsNone(s.active_draft)
        self.assertEqual(s.select(comp,"device",confirm_need=True).route,"shopping_research")
        ev=s.current_event();self.assertEqual(ev["draft"]["need_confirmation"],"confirmed")
        self.assertNotIn("household_scanning_recurs",ev["draft"]["confirmed_context"])
        e=Entry(s);self.assertEqual(e.receive(ev),"shopping_research")
        log("G9.explicit_need_research",event=ev,state=e.view())
        s=session();comp=s.compare("recurring","research_home_workflow")
        self.assertEqual(comp.first,("device",));self.assertEqual(s.select(comp,"device").route,"shopping_research")
        s=SelectionSession(replace(c,papers_must_stay_home=True));comp=s.compare("delivery","budget")
        self.assertNotIn("store",comp.first)
        with self.assertRaises(ValueError):s.select(comp,"store")
        self.assertIsNone(s.active_draft)
if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="intent-r3-offline-") as folder:
        prior=Path.cwd();os.chdir(folder)
        try:
            suite=unittest.defaultTestLoader.loadTestsFromTestCase(Gates)
            outcome=unittest.TextTestRunner(verbosity=2).run(suite)
        finally:
            os.chdir(prior)
    sys.exit(not outcome.wasSuccessful())
