"""Six public dialogue transcripts, R3 regression on R4 consumer, new downstream cases.
All inputs are synthetic; no network or private input."""
import importlib.util
import hashlib
import json
from pathlib import Path
import sys
import unittest
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"INTENT-PRINT-R3-HANDOFF-20261202"))
import test_r3 as old
from intent_demand.dialogue import Dialogue, load_entry, SHOP_SOURCE
old.Entry=load_entry()
old.mod=importlib.util.module_from_spec(importlib.util.spec_from_file_location("r4gate",SHOP_SOURCE))
old.mod.__spec__.loader.exec_module(old.mod)
old.Entry=old.mod.Entry
print(json.dumps({'actual_r4_source':str(SHOP_SOURCE),'sha256':hashlib.sha256(SHOP_SOURCE.read_bytes()).hexdigest(),'bridge':str(old.chat_bridge.__file__)},ensure_ascii=False),flush=True)

def record(case,turn,state,**extra):
    print(json.dumps({"case":case,"turn":turn,"state":state,**extra},ensure_ascii=False,default=str),flush=True)

def result(e, text="合成研究结果，不是真实商品证据"):
    v=e.view()
    return dict(binding=v["binding"],research_id=v["research_id"],result_id=uuid4().hex,synthetic_research=text)

def reject(e,payload):
    before=e.view()
    try: e.receive_result(payload)
    except ValueError as exc:
        assert before==e.view(), "拒绝后状态改变"
        return str(exc)
    raise AssertionError("旧结果竟被接收")

class Downstream(unittest.TestCase):
    def start(self):
        s=old.session(); e=old.Entry(s); e.receive(old.grant(s))
        e.answer("打印机")
        return e
    def test_category(self):
        e=self.start(); r=result(e); self.assertEqual(e.receive_result(r),"accepted")
        before=e.view(); e.change_category("扫描仪"); after=e.view()
        self.assertIsNone(after["research_result"]);self.assertNotEqual(before["research_id"],after["research_id"])
        err=reject(e,r);new=result(e); self.assertEqual(e.receive_result(new),"accepted")
        self.assertEqual(e.view()["research_result"],new)
        self.assertEqual(e.receive_result(new),"duplicate")
        record("P01-category","更换品类",e.view(),old=before,after=after,rejection=err)
    def test_usage(self):
        e=self.start()
        e.answer("家用打印学习资料")
        r=result(e);e.receive_result(r);before=e.view()
        # Explicit correction uses the actual bridge, not direct field mutation.
        e.change_condition("usage","办公室合同文印")
        after=e.view();self.assertNotEqual(before["confirmed"]["usage"],after["confirmed"]["usage"])
        self.assertIsNone(after["research_result"]);err=reject(e,r)
        record("P01-usage","更换用途",after,old=before,rejection=err)
    def test_constraint_and_late(self):
        e=self.start(); e.answer("家用打印学习资料");e.change_condition("budget_max_cny","1000")
        r=result(e); old_id=e.view()["research_id"]
        e.change_condition("budget_max_cny","500")
        after=e.view();self.assertNotEqual(old_id,after["research_id"])
        self.assertIsNone(after["research_result"]);err=reject(e,r)
        new=result(e);self.assertEqual(e.receive_result(new),"accepted")
        e.select_topic("needs_color");self.assertEqual(e.view()["research_result"],new)
        e.change_condition("budget_max_cny","500")
        self.assertEqual(e.receive_result(new),"duplicate")
        self.assertEqual(e.view()["research_result"],new)
        record("P01-constraint","先改预算，再到旧结果；仅切换关注点",e.view(),old=r,after=after,rejection=err)
        e.change_condition("budget_max_cny","300")
        self.assertIsNone(e.view()["research_result"]);reject(e,new)

class Public(unittest.TestCase):
    def run_dialogue(self,name,turns):
        d=Dialogue(enable_shopping=True)
        for t in turns:
            state=d.turn(t)
            assert len(state.get("questions",[]))<=2
            record(name,t,state)
        record(name,"metrics",d.show(),clarifications=d.clarifications,corrections=d.corrections)
        return d
    def test_D1_existing(self):
        d=self.run_dialogue("D1",["今天要交电子文件，两页，只有这一次，手边有手机，对方接受手机扫描","确认","优先 现有工具","选择 手机"])
        self.assertEqual(d.route,"self_service");self.assertIsNone(d.entry);self.assertIsNone(d.session.active_draft)
    def test_D2_unclear(self):
        d=self.run_dialogue("D2",["纸件得扫成电子版，只有这一次，手边有手机，大概下周","确认","可以","确认","选择 手机"])
        self.assertEqual(d.route,"self_service");self.assertIsNone(d.session.context.deadline);self.assertIsNone(d.session.active_draft)
    def test_D3_research(self):
        d=self.run_dialogue("D3",["每周都要扫描，纸件不能外带，不需要交电子文件，预算800元","确认","优先 长期研究","选择 研究设备","购物答复 打印机"])
        self.assertEqual(d.route,"shopping_research");self.assertEqual(d.entry.view()["field"],"usage")
        r=result(d.entry);self.assertEqual(d.entry.receive_result(r),"accepted")
        record("D3","合法结果",d.entry.view())
    def test_D4_multi(self):
        d=self.run_dialogue("D4",["这次交电子文件，以后常扫描，手边有手机，老师接受手机采集","确认","需求 本次","优先 本批","选择 手机"])
        self.assertEqual(d.route,"self_service");self.assertIsNone(d.entry)
    def test_D5_reselect(self):
        d=self.run_dialogue("D5",["每月都要扫描，交电子文件，手边有手机，对方接受手机采集","确认","需求 长期","优先 长期研究","选择 研究设备"])
        r=result(d.entry);d.entry.receive_result(r)
        for turn in ["都不要","需求 本次","优先 现有工具","选择 手机"]:
            record("D5",turn,d.turn(turn))
        self.assertEqual(d.route,"self_service");self.assertIsNone(d.session.active_draft);self.assertFalse(d.entry.view()["active"])
        record("D5","迟到结果",d.entry.view(),rejection=reject(d.entry,r))
    def test_D6_downstream(self):
        d=self.run_dialogue("D6",["每月得扫描，不需要交电子文件","确认","优先 长期研究","选择 研究设备","购物答复 打印机"])
        r=result(d.entry);self.assertEqual(d.entry.receive_result(r),"accepted")
        record("D6","换品类 扫描仪",d.turn("换品类 扫描仪"))
        record("D6","旧结果迟到",d.entry.view(),rejection=reject(d.entry,r))
        new=result(d.entry);self.assertEqual(d.entry.receive_result(new),"accepted");record("D6","新结果",d.entry.view())
    def test_other(self):
        d=self.run_dialogue("boundary",["最近准备学习嵌入式开发，但下班时间不固定","优先把基础知识学清楚"])
        self.assertEqual(d.domain,"other");self.assertIsNone(d.session.active_draft);self.assertIsNone(d.entry)
    def test_conflict(self):
        d=self.run_dialogue("conflict",["交电子文件，只有这一次，纸件不能外带，纸件能外带","确认"])
        self.assertIsNone(d.session.context.papers_must_stay_home);self.assertIn("papers_must_stay_home",d.unknown)
        # Unparsed correction cannot revive an old authorization; explicit rejection is safe.
        d=Dialogue(enable_shopping=True)
        for turn in ["每周都要扫描，不需要交电子文件，优先研究设备","确认","选择 研究设备","现在不按原先那个做了"]:
            record("correction",turn,d.turn(turn))
        self.assertFalse(d.entry.view()["active"])
        with self.assertRaises(ValueError):d.turn("选择 研究设备")
        d.turn("保留已确认");d.turn("不研究设备");d.turn("确认")
        self.assertTrue(d.research_declined)
        with self.assertRaises(ValueError):d.turn("选择 研究设备")
        d.turn("都不要");self.assertIsNone(d.session.active_draft)
        d=Dialogue(enable_shopping=True)
        for turn in ["想买打印机","先打出纸上的学习资料"]:
            record("print_boundary",turn,d.turn(turn))
        self.assertIsNone(d.session.active_draft);self.assertNotEqual(d.domain,"document")
if __name__=="__main__":
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(old.Gates),unittest.defaultTestLoader.loadTestsFromTestCase(Downstream),unittest.defaultTestLoader.loadTestsFromTestCase(Public)])
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(not outcome.wasSuccessful())
