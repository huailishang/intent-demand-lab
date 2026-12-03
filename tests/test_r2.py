"""Frozen public development cases only. Synthetic, no external calls."""
import dataclasses as dc
import json
import unittest
from intent_demand.context import TaskContext
from intent_demand.needs import propose_needs
from intent_demand.priority import compare
from intent_demand.handoff import choose
from intent_demand import handoff, priority

def ctx(statement, **facts):
    allowed = {f.name for f in dc.fields(TaskContext)}
    unsupported = sorted(set(facts) - allowed)
    if unsupported:
        print("unsupported fields:", unsupported)
    return TaskContext("public-test", 1, statement, **{k:v for k,v in facts.items() if k in allowed})

def log(value):
    print(json.dumps(value, ensure_ascii=False, default=lambda x: dc.asdict(x)))

def directions(c):
    comp = compare(c, "delivery")
    log(comp)
    return {d.key:d for d in comp.directions}

class PublicCases(unittest.TestCase):
    def test_D01(self):
        c = ctx("单次一页", delivery_required=True, batch="一页", phone_available=True,
                phone_capture_accepted=True, household_scanning_recurs=False)
        log(propose_needs(c))
        self.assertEqual([n.key for n in propose_needs(c)], ["delivery"])
        comp = compare(c, "delivery", "avoid_device_purchase")
        log(comp)
        self.assertEqual(comp.first, ("phone",))
        d = choose(c, comp, "phone")
        log(d)
        self.assertEqual(d.route, "self_service")
        self.assertIsNone(d.shopping_handoff)
        self.assertIsNone(choose(c, comp, None).shopping_handoff)

    def test_D02(self):
        c = ctx("每月多批纸不得外带，门店也许便宜", batch="每月多批",
                household_scanning_recurs=True, papers_must_stay_home=True,
                delivery_required=False)
        ds = directions(c) if not hasattr(priority, "rank_needs") else {d.key:d for d in compare(c,"recurring").directions}
        log(list(ds.values()))
        self.assertEqual(ds["store"].status, "conflict")
        comp = compare(c, "recurring", "budget")
        log(comp)
        self.assertNotIn("store", comp.first)
        self.assertTrue(any(d.status in ("available", "conditional") for d in comp.directions if d.key != "store"))
        self.assertFalse(comp.first) # no confirmed comparative costs
        self.assertIsNone(choose(c, comp, None).shopping_handoff)

    def test_D03(self):
        c = ctx("单次急用", delivery_required=True, deadline="今天", phone_available=True,
                household_scanning_recurs=False)
        ds = directions(c)
        self.assertEqual(ds["phone"].status, "conditional")
        comp = compare(c, "delivery", "avoid_device_purchase")
        d = choose(c, comp, "phone")
        log(d)
        self.assertEqual(d.route, "verify_conditions")
        self.assertIn("接收", d.next_step)
        self.assertIsNone(d.shopping_handoff)

    def test_D04(self):
        c = ctx("既要立即交付又要改善长期流程", delivery_required=True,
                household_scanning_recurs=True, phone_available=True, phone_capture_accepted=True)
        log(propose_needs(c))
        self.assertEqual(set(n.key for n in propose_needs(c)), {"delivery","recurring"})
        self.assertEqual(compare(c, "delivery", "avoid_device_purchase").first, ("phone",))
        self.assertEqual(compare(c, "recurring", "research_home_workflow").first, ("device",))
        self.assertEqual(set(priority.rank_needs(c)), {"delivery","recurring"})
        self.assertEqual(priority.rank_needs(c,"delivery"), ("delivery",))
        self.assertEqual(priority.rank_needs(c,"recurring"), ("recurring",))
        log({"need_order":[priority.rank_needs(c),priority.rank_needs(c,"delivery"),priority.rank_needs(c,"recurring")]})
        self.assertIsNone(choose(c,compare(c,"delivery"),None).shopping_handoff)

    def test_D05(self):
        c = ctx("持续扫描，预算和品类未知", delivery_required=False, household_scanning_recurs=True)
        comp = compare(c, "recurring", "research_home_workflow")
        legacy = choose(c,comp,"device")
        log(legacy)
        self.assertIsNone(legacy.shopping_handoff["category"])
        self.assertNotIn("budget",legacy.shopping_handoff["confirmed_context"])
        self.assertEqual(legacy.shopping_handoff["scope"],"read_only_product_research")
        s = handoff.SelectionSession(c)
        active = s.compare("recurring","research_home_workflow")
        self.assertIsNone(s.active_draft)
        d = s.select(active,"device")
        log(d)
        draft = d.shopping_handoff
        self.assertEqual(draft["confirmation_source"],"explicit_user_selection")
        self.assertTrue(draft["selection_id"])
        self.assertEqual(draft["unknowns"]["budget"], None)
        self.assertEqual(s.select(active,"device"),d)
        self.assertEqual(s.active_draft,draft)
        self.assertTrue(s.accepts(draft))
        self.assertFalse(s.accepts(dict(draft, scope="checkout")))

    def test_D06(self):
        c = ctx("持续扫描后改选", delivery_required=True, household_scanning_recurs=True,
                phone_available=True, phone_capture_accepted=True)
        old = compare(c,"delivery","research_home_workflow")
        new = compare(c,"delivery","avoid_device_purchase")
        log({"old":old,"new":new,"legacy_old_result":choose(c,old,"device")})
        s = handoff.SelectionSession(c)
        a = s.compare("delivery","research_home_workflow")
        draft = s.select(a,"device").shopping_handoff
        b = s.compare("delivery","avoid_device_purchase")
        self.assertFalse(s.accepts(draft))
        with self.assertRaises(ValueError): s.select(a,"device")
        self.assertEqual(s.select(b,"phone").route,"self_service")
        s.withdraw()
        self.assertIsNone(s.active_draft)
        with self.assertRaises(ValueError): s.select(b,"device")
        self.assertFalse(s.accepts(draft))
        s.revise(dc.replace(c,revision=2,phone_capture_accepted=False))
        self.assertFalse(s.accepts(draft))
        with self.assertRaises(ValueError): s.select(a,"device")
        self.assertIsNone(s.active_draft)
        fresh=s.compare("recurring","research_home_workflow")
        self.assertIsNone(s.active_draft)
        fresh_d=s.select(fresh,"device").shopping_handoff
        self.assertNotEqual(fresh_d["selection_id"],draft["selection_id"])
        self.assertFalse(s.accepts(dict(fresh_d,task_id="different")))
        self.assertFalse(s.accepts(dict(fresh_d,confirmation_source=None)))
        self.assertFalse(s.accepts(draft))
        log({"old":draft,"fresh":fresh_d,"old_accepted":s.accepts(draft)})

    def test_D07(self):
        c = ctx("没有需要解决的任务", delivery_required=False, household_scanning_recurs=False)
        log(propose_needs(c))
        self.assertEqual(propose_needs(c), ())
        s=handoff.SelectionSession(c)
        self.assertEqual(s.withdraw().route,"deferred")
        self.assertIsNone(s.active_draft)
        c2=ctx("拒绝所有方向", delivery_required=True, household_scanning_recurs=False)
        s2=handoff.SelectionSession(c2)
        a=s2.compare("delivery")
        self.assertIsNone(s2.select(a,None).shopping_handoff)
        self.assertIsNone(s2.active_draft)

    def test_D08(self):
        c=ctx("已有可用扫描设备，门店可按时交付", delivery_required=True,
              household_scanning_recurs=False, existing_scanner_available=True,
              existing_scanner_accepted=True, papers_must_stay_home=False,
              store_service_confirmed=True)
        ds=directions(c)
        self.assertEqual(ds["existing_scanner"].status,"available")
        self.assertEqual(ds["store"].status,"available")
        comp=compare(c,"delivery","avoid_device_purchase")
        self.assertIn("existing_scanner",comp.first)
        for key in ("existing_scanner","store"):
            d=choose(c,comp,key)
            log(d)
            self.assertEqual(d.route,"self_service")
            self.assertIsNone(d.shopping_handoff)
        unknown=ctx("设备与门店条件未确认",delivery_required=True)
        ud=directions(unknown)
        self.assertEqual(ud["existing_scanner"].status,"conditional")
        self.assertEqual(ud["store"].status,"conditional")
        self.assertIsNone(choose(unknown,compare(unknown,"delivery"),"store").shopping_handoff)

if __name__ == "__main__":
    unittest.main(verbosity=2)
