"""Focused R6 safety checks for original-question retry and metadata boundary.
Synthetic protocol responses only, not model quality or independent acceptance.
"""
import json
from pathlib import Path
import sys
import unittest
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parents[1]))
from intent_demand.dialogue import Dialogue
from intent_demand.model_bridge import decode

def reply(r,units,intent=None):
    b={**{k:r[k] for k in ("task_id","revision","turn")},"units":units}
    if intent is not None:b["intent"]=intent
    return decode(r,json.dumps(b,ensure_ascii=False))

def unit(q,**fields):
    return {"quote":q,"status":"understood","candidates":[{"field":k,"value":v} for k,v in fields.items()]}

class Recovery(unittest.TestCase):
    def start(self):
        d=Dialogue(enable_shopping=True)
        d.turn("交电子文件，只有这一次，手边有手机")
        d.turn("确认")
        self.assertEqual(d.question_field,"phone_capture_accepted")
        return d
    def test_short_answer_retry_preserves_original_question(self):
        d=self.start();questions=[]
        def understand(r):
            questions.append(r["question"])
            if len(questions)==1:raise TimeoutError("fixture")
            return reply(r,[unit("可以",phone_capture_accepted=True)])
        d.chat_model_understander=understand
        v=d.turn("可以")
        self.assertEqual(v["diagnostic"],"timeout")
        self.assertEqual(v["facts"],{})
        v=d.turn("重试理解")
        self.assertEqual(questions,["phone_capture_accepted"]*2)
        self.assertNotIn("unparsed",v["unknown"])
        self.assertIsNone(d.session.context.phone_capture_accepted)
        d.turn("确认")
        self.assertTrue(d.session.context.phone_capture_accepted)
        self.assertEqual(d.turn("选择 手机")["route"],"self_service")
    def test_repeat_does_not_clear_other_unresolved_turn(self):
        d=self.start()
        def fail(r):raise TimeoutError("fixture")
        d.chat_model_understander=fail
        d.turn("可以")
        d.turn("可以")
        self.assertEqual(len(d.unresolved_inputs),2)
        d.chat_model_understander=lambda r:reply(r,[unit("可以",phone_capture_accepted=True)])
        v=d.turn("重试理解")
        self.assertEqual(len(d.unresolved_inputs),1)
        self.assertIn("unparsed",v["unknown"])
        self.assertFalse(v["research_preview"]["enabled"])
        with self.assertRaises(ValueError):d.turn("选择 手机")
    def test_changed_fact_revision_requires_restate_for_short_answer(self):
        d=self.start()
        def fail(r):raise TimeoutError("fixture")
        d.chat_model_understander=fail
        d.turn("可以")
        d.chat_model_understander=lambda r:reply(r,[unit("没有手机",phone_available=False)])
        d.turn("没有手机")
        d.turn("确认")
        with self.assertRaisesRegex(ValueError,"事实版本已改变"):d.turn("重试理解")
        self.assertIn("unparsed",d.unknown)
        self.assertIsNone(d.session.active_draft)
    def test_invalid_intent_metadata_fails_closed(self):
        cases=[
            ({"domain":"document","goal_quote":"虚构原话","needs":[],"clarify":[]},"invalid goal evidence"),
            ({"domain":"other","goal_quote":"交电子文件","needs":[],"clarify":[]},"out of scope document fields"),
            ({"domain":"document","goal_quote":"交电子文件","needs":[{"key":"recurring","quote":"交电子文件"}],"clarify":[]},"need candidate lacks evidence")]
        for meta,error in cases:
            with self.subTest(error=error):
                d=Dialogue(enable_shopping=True,chat_model_understander=lambda r:reply(r,[unit("交电子文件",delivery_required=True)],meta))
                v=d.turn("交电子文件")
                self.assertEqual(v["diagnostic"],error)
                self.assertIn("unparsed",v["unknown"])
                self.assertIsNone(d.session.active_draft)
                with self.assertRaises(ValueError):d.turn("选择 研究设备")

if __name__=="__main__":unittest.main(verbosity=2)
