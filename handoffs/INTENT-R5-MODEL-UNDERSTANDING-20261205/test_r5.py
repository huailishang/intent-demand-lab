"""R5 local safety regressions. All input and adapter output are synthetic."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from intent_demand.dialogue import Dialogue

class RevisionSafety(unittest.TestCase):
    def start(self):
        d=Dialogue(enable_shopping=True)
        for t in ("交电子文件，只有这一次，手边有手机，对方接受手机采集","确认"):
            d.turn(t)
        self.assertTrue(d.session.context.phone_available)
        return d
    def test_N3_partial_revision(self):
        d=self.start()
        v=d.turn("手机被同事拿走了，纸件不能外带")
        self.assertIn("unparsed",v["unknown"])
        self.assertEqual(v["facts"],{})
        self.assertEqual(v["directions"],[])
        v=d.turn("确认")
        self.assertIn("unparsed",v["unknown"])
        self.assertFalse(v["research_preview"]["enabled"])
        with self.assertRaises(ValueError): d.turn("选择 手机")
        self.assertIsNone(d.session.active_draft)
    def test_same_clause_revision(self):
        d=self.start()
        v=d.turn("手机被同事拿走了纸件不能外带")
        self.assertIn("unparsed",v["unknown"])
        with self.assertRaises(ValueError): d.turn("选择 手机")
    def test_restate(self):
        d=self.start()
        d.turn("手机被同事拿走了，纸件不能外带")
        d.turn("重述")
        self.assertIsNone(d.session.context.phone_available)
        d.turn("交电子文件，只有这一次，没有手机，纸件不能外带")
        v=d.turn("确认")
        self.assertFalse(v["facts"]["phone_available"])
        self.assertNotIn("unparsed",v["unknown"])
    def test_no_implicit_restore(self):
        d=self.start()
        d.turn("手机被同事拿走了，纸件不能外带")
        d.turn("确认")
        d.turn("谢谢")
        with self.assertRaises(ValueError): d.turn("选择 手机")
        d.turn("保留已确认")
        self.assertNotIn("unparsed",d.unknown)
    def test_N2_research_revoked(self):
        d=Dialogue(enable_shopping=True)
        for t in ("每周都要扫描，不需要交电子文件，优先研究设备","确认","选择 研究设备","购物答复 打印机"):
            d.turn(t)
        old=d._demo_result()
        d.entry.receive_result(old)
        d.turn("我现在不想研究设备了，预算500元")
        d.turn("确认")
        self.assertFalse(d.entry.view()["active"])
        with self.assertRaises(ValueError): d.turn("选择 研究设备")
        with self.assertRaises(ValueError): d.entry.receive_result(old)
        self.assertIsNone(d.session.active_draft)
    def test_social_does_not_withdraw(self):
        d=Dialogue(enable_shopping=True)
        for t in ("每周都要扫描，不需要交电子文件，优先研究设备","确认","选择 研究设备"):
            d.turn(t)
        self.assertTrue(d.entry.view()["active"])
        d.turn("谢谢")
        self.assertTrue(d.entry.view()["active"])

class SyntheticAdapterSafety(RevisionSafety):
    # Do not inherit and double-count the base tests.
    def adapter(self,request,units):
        return {**{k:request[k] for k in ("task_id","revision","turn")},"units":units}
    def test_valid_revision_is_only_candidate(self):
        d=self.start()
        d.synthetic_understander=lambda r:self.adapter(r,[{"start":0,"end":len(r["text"]),"status":"understood","candidates":[{"field":"phone_available","value":False}]}])
        v=d.turn("手机已经不在我这里")
        self.assertEqual(v["proposals"][0]["value"],False)
        self.assertTrue(d.session.context.phone_available)
        with self.assertRaises(ValueError):d.turn("选择 手机")
        v=d.turn("确认")
        self.assertFalse(v["facts"]["phone_available"])
    def test_adapter_timeout_fails_closed(self):
        d=self.start()
        def fail(r):raise TimeoutError("synthetic")
        d.synthetic_understander=fail
        v=d.turn("手机已经不在我这里")
        self.assertIn("unparsed",v["unknown"])
        self.assertEqual(v["facts"],{})
        with self.assertRaises(ValueError):d.turn("选择 手机")
    def test_adapter_missing_coverage_fails_closed(self):
        d=self.start()
        d.synthetic_understander=lambda r:self.adapter(r,[{"start":0,"end":2,"status":"understood","candidates":[{"field":"phone_available","value":True}]}])
        v=d.turn("手机被拿走了")
        self.assertIn("unparsed",v["unknown"])
        self.assertEqual(v["facts"],{})
    def test_adapter_stale_version_fails_closed(self):
        d=self.start()
        d.synthetic_understander=lambda r:{**self.adapter(r,[{"start":0,"end":len(r["text"]),"status":"understood","candidates":[{"field":"phone_available","value":False}]}]),"revision":r["revision"]-1}
        self.assertIn("unparsed",d.turn("手机不能用")["unknown"])
    def test_adapter_unknown_field_fails_closed(self):
        d=self.start()
        d.synthetic_understander=lambda r:self.adapter(r,[{"start":0,"end":len(r["text"]),"status":"understood","candidates":[{"field":"confirmed","value":True}]}])
        self.assertIn("unparsed",d.turn("确认一下手机")["unknown"])

if __name__=="__main__":
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(RevisionSafety),unittest.TestSuite(SyntheticAdapterSafety(n) for n in SyntheticAdapterSafety.__dict__ if n.startswith("test_"))])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(not result.wasSuccessful())
