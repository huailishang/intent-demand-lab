"""R7 focused protocol tests, synthetic replies only, not model quality."""
import json,sys,unittest
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parents[1]))
from intent_demand.dialogue import Dialogue
from intent_demand.model_bridge import decode

class Boundary(unittest.TestCase):
    def start(self):
        d=Dialogue(enable_shopping=True)
        d.turn("每周都要扫描，不需要交电子文件，手边有手机，对方接受手机采集")
        d.turn("确认")
        return d
    def action(self,r,kind="choose",key="device",**overrides):
        a={"kind":kind,"key":key,"quote":r["text"],"binding":r["action_binding"],**overrides}
        return {**{k:r[k] for k in ("task_id","revision","turn")},"units":[],"action":a}
    def install(self,d,**overrides):
        d.chat_model_understander=lambda r:decode(r,json.dumps(self.action(r,**overrides),ensure_ascii=False))
    def test_cancel_never_grants(self):
        d=self.start();self.install(d)
        v=d.turn("先研究一下新机器")
        self.assertEqual(v["pending_action"]["key"],"device")
        self.assertIsNone(d.session.active_draft)
        d.turn("取消")
        with self.assertRaises(ValueError):d.turn("确认")
        self.assertIsNone(d.session.active_draft)
    def test_stale_current_event_rejects(self):
        d=self.start();self.install(d)
        d.turn("先研究一下新机器")
        d.session.withdraw()
        with self.assertRaisesRegex(ValueError,"过期"):d.turn("确认")
        self.assertIsNone(d.session.active_draft)
    def test_invalid_binding_and_option_fail_closed(self):
        for override,code in (({"binding":"stale"},"stale action binding"),({"key":"unknown"},"action outside current options"),({"quote":"虚构证据"},"invalid action evidence")):
            with self.subTest(code=code):
                d=self.start();self.install(d,**override)
                v=d.turn("先研究一下新机器")
                self.assertEqual(v["diagnostic"],code)
                self.assertIsNone(v["pending_action"])
                self.assertIn("unparsed",v["unknown"])
                self.assertIsNone(d.session.active_draft)
    def test_mixed_fact_and_action_rejected(self):
        d=self.start()
        def mixed(r):
            b=self.action(r);b["units"]=[{"quote":r["text"],"status":"understood","candidates":[{"field":"phone_available","value":False}]}]
            return decode(r,json.dumps(b,ensure_ascii=False))
        d.chat_model_understander=mixed
        v=d.turn("手机坏了还想研究新机器")
        self.assertEqual(v["diagnostic"],"mixed action and facts")
        self.assertEqual(v["facts"],{})
        self.assertIsNone(d.session.active_draft)
    def test_new_explicit_action_supersedes(self):
        d=self.start();self.install(d)
        d.turn("先研究一下新机器")
        d.turn("撤回")
        with self.assertRaises(ValueError):d.turn("确认")
        self.assertEqual(d.route,"deferred")
        self.assertIsNone(d.session.active_draft)
if __name__=="__main__":unittest.main(verbosity=2)
