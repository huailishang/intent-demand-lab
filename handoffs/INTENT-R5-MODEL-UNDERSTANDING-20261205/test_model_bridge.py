"""Offline R5 protocol smoke test. No provider, credentials, live grant or real inference."""
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT.parent/"organization-os"/"src")]
from organization_os.live_text_candidate import prepare_text,classify_text
from intent_demand.model_bridge import prepare,decode,decode_bound_reply
from intent_demand.dialogue import Dialogue

MODEL="Qwen/Qwen3.8-Flash-Next"

class Protocol(unittest.TestCase):
    def test_existing_protocol_and_dialogue(self):
        d=Dialogue(enable_shopping=True)
        d.turn("交电子文件，只有这一次，手边有手机，对方接受手机采集")
        d.turn("确认")
        def synthetic(request):
            messages,url,body=prepare(request,MODEL,prepare_text)
            self.assertEqual(url,"https://api-inference.modelscope.cn/v1/chat/completions")
            self.assertEqual(json.loads(body)["messages"],messages)
            self.assertNotIn("tools",json.loads(body))
            fixture={**{k:request[k] for k in ("task_id","revision","turn")},
                     "units":[{"quote":"手机被同事拿走了","status":"understood","candidates":[{"field":"phone_available","value":False}]},
                              {"quote":"纸件不能外带","status":"understood","candidates":[{"field":"papers_must_stay_home","value":True}]}]}
            raw=json.dumps({"model":MODEL,"choices":[{"finish_reason":"stop","message":{"role":"assistant","content":json.dumps(fixture,ensure_ascii=False)}}]},ensure_ascii=False).encode("utf8")
            reply=classify_text(200,raw,MODEL)
            self.assertEqual(reply["outcome"],"success")
            # This receipt is explicitly a synthetic shape, not a broker grant.
            receipt={"provider":"modelscope","model":MODEL,**reply}
            print(json.dumps({"mode":"SYNTHETIC_PROTOCOL_ONLY","provider":receipt["provider"],"model":MODEL,"outcome":reply["outcome"],"fixture":fixture},ensure_ascii=False))
            return decode_bound_reply(request,MODEL,receipt,reply["text"])
        d.synthetic_understander=synthetic
        v=d.turn("手机被同事拿走了，纸件不能外带")
        self.assertEqual({x["field"]:x["value"] for x in v["proposals"]},{"phone_available":False,"papers_must_stay_home":True})
        self.assertTrue(d.session.context.phone_available)
        with self.assertRaises(ValueError): d.turn("选择 手机")
        v=d.turn("确认")
        self.assertFalse(v["facts"]["phone_available"])
        self.assertTrue(v["facts"]["papers_must_stay_home"])
        with self.assertRaises(ValueError): d.turn("选择 手机")
        self.assertIsNone(d.session.active_draft)
    def test_reject_nonliteral_or_uncovered(self):
        r={"task_id":"fixture","revision":1,"turn":1,"text":"手机坏了，纸件不能外带","facts":{},"sources":{},"question":None}
        b={"task_id":"fixture","revision":1,"turn":1,"units":[{"quote":"纸件不能外带","status":"understood","candidates":[{"field":"papers_must_stay_home","value":True}]}]}
        with self.assertRaises(ValueError):decode(r,json.dumps(b,ensure_ascii=False))
        b["units"][0]["quote"]="手机不见了"
        with self.assertRaises(ValueError):decode(r,json.dumps(b,ensure_ascii=False))
    def test_provider_rejection(self):
        r={"task_id":"fixture","revision":1,"turn":1,"text":"纸件不能外带","facts":{},"sources":{},"question":None}
        with self.assertRaises(PermissionError):prepare(r,"unlisted-model",prepare_text)
        reply=classify_text(429,b'{"error":{"code":"429001"}}',MODEL)
        self.assertNotEqual(reply["outcome"],"success")
        with self.assertRaises(ValueError):decode_bound_reply(r,MODEL,{"provider":"modelscope","model":MODEL,**reply},None)
    def test_duplicate_and_stale_binding(self):
        r={"task_id":"fixture","revision":1,"turn":1,"text":"纸件不能外带"}
        with self.assertRaises(ValueError):
            decode(r,'{"task_id":"fixture","task_id":"fixture","revision":1,"turn":1,"units":[]}')
        with self.assertRaises(ValueError):
            decode(r,'{"task_id":"fixture","revision":0,"turn":1,"units":[]}')

if __name__=="__main__":
    unittest.main(verbosity=2)
