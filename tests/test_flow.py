import unittest
from dataclasses import replace

from intent_demand.__main__ import run_case
from intent_demand.context import TaskContext
from intent_demand.handoff import choose
from intent_demand.priority import compare


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.context = TaskContext("household-case", 1, "考虑买打印机来传回纸质文件",
                                   phone_available=True, phone_capture_accepted=True)

    def test_four_sample_routes(self):
        expected = {
            "self-service": "self_service",
            "device-research": "shopping_research",
            "undecided": "deferred",
            "revise": "shopping_research",
        }
        for case, route in expected.items():
            with self.subTest(case=case):
                result = run_case(case)
                self.assertEqual(result["decision"]["route"], route)
                if route != "shopping_research":
                    self.assertIsNone(result["decision"]["shopping_handoff"])
        self.assertEqual(run_case("revise")["before"]["route"], "self_service")

    def test_priority_changes_first_direction_with_same_context(self):
        self.assertEqual(compare(self.context, "delivery", "avoid_device_purchase").first, ("phone",))
        self.assertEqual(compare(self.context, "delivery", "research_home_workflow").first, ("device",))
        self.assertEqual(compare(self.context, "delivery").first, ("phone", "device"))

    def test_outdated_choice_fails(self):
        old = compare(self.context, "delivery")
        revised = replace(self.context, revision=2, phone_capture_accepted=False)
        with self.assertRaisesRegex(ValueError, "条件已经改变"):
            choose(revised, old, "device")

    def test_missing_fact_and_conflict_are_distinct(self):
        missing = replace(self.context, phone_capture_accepted=None)
        self.assertEqual(choose(missing, compare(missing, "delivery"), "phone").route, "verify_conditions")
        rejected = replace(self.context, phone_capture_accepted=False)
        with self.assertRaisesRegex(ValueError, "拒绝手机采集"):
            choose(rejected, compare(rejected, "delivery"), "phone")

    def test_store_blocked_when_papers_must_stay_home(self):
        current = replace(self.context, papers_must_stay_home=True)
        with self.assertRaisesRegex(ValueError, "不能带出家门"):
            choose(current, compare(current, "delivery"), "store")

    def test_shopping_draft_has_no_inferred_category_or_unknown_facts(self):
        current = replace(self.context, papers_must_stay_home=False)
        draft = choose(current, compare(current, "delivery"), "device").shopping_handoff
        self.assertEqual(draft["scope"], "read_only_product_research")
        self.assertIsNone(draft["category"])
        self.assertIs(draft["confirmed_context"]["papers_must_stay_home"], False)
        self.assertNotIn("deadline", draft["confirmed_context"])

    def test_invalid_need_and_direction_are_rejected(self):
        with self.assertRaises(ValueError):
            compare(self.context, "unsupported")
        with self.assertRaises(ValueError):
            choose(self.context, compare(self.context, "delivery"), "checkout")
