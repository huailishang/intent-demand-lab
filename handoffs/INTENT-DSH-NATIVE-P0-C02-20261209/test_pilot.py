"""Native Windows synthetic checks; no DSH or model execution."""
import sys,json,subprocess,unittest,tempfile,sqlite3
from pathlib import Path
from pilot import assemble_pilot,Correlation,Authority,inspect_task
from intent_demand.handoff import SelectionSession
from intent_demand.model_bridge import decode
from intent_demand.dialogue import Dialogue
from intent_demand.service import user_view
TEXT='长期扫描纸质材料，家里有扫描仪，接受扫描仪输出，不研究设备'
def raw(request):
    return json.dumps({**{k:request[k] for k in ('task_id','revision','turn')},'units':[
      {'quote':q,'status':'understood','candidates':[{'field':k,'value':v}]}
      for q,k,v in [('长期扫描纸质材料','household_scanning_recurs',True),('家里有扫描仪','existing_scanner_available',True),('接受扫描仪输出','existing_scanner_accepted',True),('不研究设备','research_declined',True)]]},ensure_ascii=False)
def reply(p):
    return {**{k:p[k] for k in ('subject','goal','session_id','request_id','request_digest','observed_event')},'status':'COMPLETED','tool_calls':0,'text':raw(p['request'])}
class TestPilot(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def make(self,transport):
        return assemble_pilot(self.root/'pilot.db',transport)
    def test_same_business(self):
        seen=[]
        def t(p):seen.append(p);return reply(p)
        d,l=self.make(t)
        old=Authority(self.root/'baseline.db')
        baseline=Dialogue(enable_shopping=False,chat_model_understander=lambda r:decode(r,raw(r)),session_factory=old.session)
        for cmd in (TEXT,'确认','需求 长期','优先 现有工具','选择 扫描仪'):
            a=baseline.turn(cmd);b=d.turn(cmd)
            for k in ('facts','proposals','route','need','priority','research_declined','questions'):
                self.assertEqual(a.get(k),b.get(k),k)
        self.assertEqual(b['route'],'self_service')
        self.assertEqual(len(seen),1)
        s=l.inspect(d.session.context.task_id)
        self.assertTrue(s['snapshot']['facts']['existing_scanner_available'])
        self.assertEqual(s['event']['route'],'self_service')
        result=subprocess.run([sys.executable,'-B','-X','utf8',str(Path(__file__).with_name('pilot.py')),'--vertical-db',str(self.root/'pilot.db'),'--inspect-task',d.session.context.task_id],capture_output=True,encoding='utf8',timeout=15,check=True)
        self.assertEqual(json.loads(result.stdout)['business'],s)
        self.assertEqual(json.loads(result.stdout)['requests'][0]['status'],'CANDIDATE')
    def test_binding_mismatch(self):
        d,l=self.make(lambda p:{**reply(p),'request_id':'wrong'})
        v=d.turn(TEXT)
        self.assertFalse(v.get('proposals'));self.assertEqual(l.recover(d.session.context.task_id)[0]['status'],'REJECTED')
        self.assertEqual(l.inspect(d.session.context.task_id)['snapshot']['facts'],{})
    def test_tools_rejected(self):
        d,l=self.make(lambda p:{**reply(p),'tool_calls':1})
        self.assertFalse(d.turn(TEXT).get('proposals'))
        self.assertEqual(l.recover(d.session.context.task_id)[0]['status'],'REJECTED')
    def test_malformed(self):
        d,l=self.make(lambda p:{**reply(p),'text':'{'})
        self.assertFalse(d.turn(TEXT).get('proposals'))
        self.assertEqual(l.recover(d.session.context.task_id)[0]['status'],'REJECTED')
    def test_timeout_unknown(self):
        def fail(p):raise TimeoutError
        d,l=self.make(fail)
        self.assertFalse(d.turn(TEXT).get('proposals'))
        self.assertEqual(l.recover(d.session.context.task_id)[0]['status'],'UNKNOWN')
    def test_duplicate_no_dispatch(self):
        seen=[]
        def t(p):seen.append(p);return reply(p)
        d,l=self.make(t);d.turn(TEXT)
        p=seen[0]
        with self.assertRaises(ValueError):l.claim(p['request'],d.session.current_event())
        self.assertEqual(len(seen),1)
        self.assertFalse(l.finish(p,'CANDIDATE',reply(p)))
    def test_stale_receipt(self):
        d=None
        def t(p):
            d.session.withdraw()
            return reply(p)
        d,l=self.make(t)
        self.assertFalse(d.turn(TEXT).get('proposals'))
        self.assertEqual(l.recover(d.session.context.task_id)[0]['status'],'REJECTED')
    def test_cold_crash_and_query_no_resend(self):
        # Actual child exits AFTER durable claim and BEFORE any response.
        code="""import os,sys
from pilot import assemble_pilot
def t(p):
 print(p['request']['task_id'],flush=True)
 os._exit(91)
d,l=assemble_pilot(sys.argv[1],t)
d.turn('长期扫描纸质材料，家里有扫描仪，接受扫描仪输出，不研究设备')
"""
        r=subprocess.run([sys.executable,'-B','-X','utf8','-c',code,str(self.root/'pilot.db')],cwd=Path(__file__).parent,capture_output=True,encoding='utf8',timeout=15)
        self.assertEqual(r.returncode,91,r.stderr)
        task=r.stdout.strip()
        l=Correlation(Authority(self.root/'pilot.db'))
        before=l.inspect(task);queries=[]
        def query(sid,rid):queries.append((sid,rid));return 'OBSERVED_COMPLETE_NOT_APPLIED'
        rows=l.recover(task)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['status'],'DISPATCHING')
        with self.assertRaises(ValueError):l.recover_cold(task,rows[0]['logical'],lambda _:False)
        # subprocess.run has joined the exact test child; proof is synthetic only.
        item=l.recover_cold(task,rows[0]['logical'],lambda x:r.returncode==91 and x==rows[0],query)
        rows=[item];self.assertEqual(item['status'],'UNKNOWN')
        self.assertEqual(len(queries),1);self.assertEqual(l.inspect(task),before)
        p=rows[0]
        self.assertFalse(l.finish(p,'CANDIDATE',{}))
        self.assertEqual(l.recover(task)[0]['status'],'UNKNOWN')
    def test_revoked_inflight_result_rejected(self):
        d=l=None
        def t(p):
            self.assertTrue(l.revoke(p['request']['task_id'],p['logical']))
            return reply(p)
        d,l=self.make(t)
        self.assertFalse(d.turn(TEXT).get('proposals'))
        self.assertEqual(l.recover(d.session.context.task_id)[0]['status'],'CANCELLED')
        self.assertEqual(l.inspect(d.session.context.task_id)['snapshot']['facts'],{})
    def test_no_implicit_confirmation(self):
        d,l=self.make(reply);v=d.turn(TEXT)
        self.assertTrue(v.get('proposals'))
        self.assertEqual(l.inspect(d.session.context.task_id)['snapshot']['facts'],{})
        d.turn('取消')
        self.assertEqual(l.inspect(d.session.context.task_id)['snapshot']['facts'],{})
    def test_live_inspection_no_invalidation(self):
        d=l=None
        def t(p):
            task=p['request']['task_id']
            before=l.recover(task)
            self.assertEqual(before[0]['status'],'DISPATCHING')
            self.assertEqual(inspect_task(self.root/'pilot.db',task)['requests'],before)
            self.assertEqual(l.recover(task),before)
            return reply(p)
        d,l=self.make(t)
        self.assertTrue(d.turn(TEXT).get('proposals'))
        self.assertEqual(l.recover(d.session.context.task_id)[0]['status'],'CANDIDATE')
    def test_wrong_subject_and_goal_receipt(self):
        for field,value in [('subject','synthetic:other'),('goal','synthetic:other')]:
            with self.subTest(field=field):
                d,l=assemble_pilot(self.root/(field+'.db'),lambda p:{**reply(p),field:value})
                self.assertFalse(d.turn(TEXT).get('proposals'))
                self.assertEqual(l.recover(d.session.context.task_id)[0]['status'],'REJECTED')
                self.assertEqual(l.inspect(d.session.context.task_id)['snapshot']['facts'],{})
    def test_wrong_subject_cannot_complete_claim(self):
        d=l=None
        def t(p):
            self.assertFalse(l.finish({**p,'subject':'synthetic:other'},'CANDIDATE',reply(p)))
            self.assertFalse(l.finish({**p,'request':{**p['request'],'turn':999}},'CANDIDATE',reply(p)))
            self.assertEqual(l.recover(p['request']['task_id'])[0]['status'],'DISPATCHING')
            return reply(p)
        d,l=self.make(t)
        self.assertTrue(d.turn(TEXT).get('proposals'))
    def test_stale_confirmation_cannot_replace_newer_state(self):
        from copy import copy
        from dataclasses import replace
        d,l=self.make(reply)
        self.assertTrue(d.turn(TEXT).get('proposals'))
        other=copy(d.session)
        other.revise(replace(other.context,revision=other.context.revision+1,existing_scanner_available=False))
        before=l.inspect(d.session.context.task_id)
        self.assertEqual(before['snapshot']['facts']['existing_scanner_available'],False)
        with self.assertRaises(ValueError):d.turn('确认')
        self.assertEqual(l.inspect(d.session.context.task_id),before)
if __name__=='__main__':unittest.main(verbosity=2)
