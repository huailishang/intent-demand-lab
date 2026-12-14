"""Offline repaired candidate entry. Reuse original authority, correlation and Dialogue.
No automatic transport or external provider. Caller supplies trusted native receipt transport.
"""
import sys,re
from pathlib import Path
from dataclasses import asdict
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'INTENT-DSH-NATIVE-P0-C02-20261209'))
from pilot import Correlation,Authority,BoundCandidate
from intent_demand.dialogue import Dialogue,LABELS,human_text
from intent_demand.vertical import digest
from semantic_review import validate_candidate

class ReviewedCandidate(BoundCandidate):
    def __call__(self,request):
        packet=self.ledger.claim(request,self.session_getter().current_event())
        try:r=self.transport(packet)
        except Exception:
            self.ledger.finish(packet,'UNKNOWN');raise ValueError('candidate_unavailable_or_invalid')
        try:
            if type(r) is not dict or any(r.get(k)!=packet[k] for k in ('subject','goal','session_id','request_id','request_digest','observed_event')):
                raise ValueError('receipt binding mismatch')
            if r.get('status')!='COMPLETED' or type(r.get('tool_calls')) is not int or r['tool_calls']!=0:
                raise ValueError('receipt not complete')
            decoded=validate_candidate(request,r['text'])
        except Exception:
            self.ledger.finish(packet,'REJECTED',r if type(r) is dict else None)
            raise ValueError('candidate_unavailable_or_invalid')
        if not self.ledger.finish(packet,'CANDIDATE',r):raise ValueError('stale adapter response')
        return decoded

class ReviewDialogue(Dialogue):
    """Explicit, version-bound field review; all facts commit together via original CAS."""
    def _review(self):
        if not self.pending:return None
        items=[{"id":i,"label":LABELS[p.field],**asdict(p)} for i,p in enumerate(self.pending,1)]
        event=self.session.current_event()
        return {"token":digest({"task":self.session.context.task_id,"event":event["digest"],
                               "items":items}),"items":items}
    def show(self):
        v=super().show()
        if not v.get('stale_session') and self.pending:
            v["fact_review"]=self._review()
        return v
    def confirm(self):
        if self.pending and self.pending_action is None:
            raise ValueError('请按当前逐项核对清单明确确认，不能一键确认。')
        return super().confirm()
    def turn(self,text):
        self._assert_current()
        text=text.strip()
        if text.startswith('核对 '):
            self._ensure_feedback_resolved()
            review=self._review()
            parts=text.split()
            if not review or len(parts)<3 or parts[1]!=review["token"]:
                raise ValueError('核对清单已过期，请刷新。')
            votes={}
            for x in parts[2:]:
                m=re.fullmatch(r'([1-9][0-9]*)=(对|错|待核)',x)
                if not m or int(m[1]) in votes:raise ValueError('逐项核对格式错误。')
                votes[int(m[1])]=m[2]
            if set(votes)!=set(range(1,len(review["items"])+1)):
                raise ValueError('必须逐项核对，不得漏项或添加额外项。')
            self.turn_number+=1
            if all(v=='对' for v in votes.values()):
                return super().confirm()
            # No partial commit. Wrong/unknown items require restating the
            # current revision; the original decision remains invalidated.
            rejected=[p for p in review["items"] if votes[p["id"]]!='对']
            previous=self.semantic_history[-1] if self.semantic_history else {}
            original='；'.join(u["quote"] for u in previous.get("units",[]))
            self.pending=()
            self._record_unresolved(original or '；'.join(p["quote"] for p in rejected),
                [p["quote"] for p in rejected],self.question_field,self.session.context.revision)
            v=self.show()
            v['review_rejected_items']=rejected
            v['review_notice']='本轮未提交任何候选；请补充或重述正确条件，或明确保留已确认事实。'
            return v
        return super().turn(text)

def assemble_review_pilot(path,transport):
    a=Authority(path);ledger=Correlation(a);holder={}
    cb=ReviewedCandidate(ledger,transport,lambda:holder['dialogue'].session)
    d=ReviewDialogue(enable_shopping=False,bound_model_understander=cb,session_factory=a.session)
    holder['dialogue']=d
    return d,ledger

def render_review(v):
    if not v.get('fact_review'):return human_text(v)
    review=v['fact_review']
    lines=['本轮候选尚未提交，请逐项核对：']
    for item in review['items']:
        val={True:'是',False:'否',None:'待核'}.get(item['value'],str(item['value']))
        lines.append(f"{item['id']}. {item['label']} = {val}；依据：{item['quote']}；状态：{item['status']}")
    lines.append('每项填 对/错/待核；任何错或待核都暂停整批提交。')
    lines.append('核对 '+review['token']+' '+' '.join(str(i['id'])+'=对/错/待核' for i in review['items']))
    return '\n'.join(lines)
