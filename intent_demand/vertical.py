"""R8 isolated, local synthetic vertical handoff. SQLite is the authority, not the envelope.
No platform calls. The publisher and consumer are bound by local composition, not remote authentication.
"""
import hashlib
import importlib.util
import json
import re
import sqlite3
from contextlib import contextmanager
from copy import copy, deepcopy
from dataclasses import fields
from pathlib import Path
from .handoff import SelectionSession, Decision
from .context import TaskContext
from .priority import PRIORITIES

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'handoffs/INTENT-R8-VERTICAL-HANDOFF-20261208'
SCOPE = 'read_only_product_research'

class StaleSession(ValueError):
    """A window pinned to an old event may not mutate or adopt the latest choice."""

FACT_FIELDS={f.name for f in fields(TaskContext)}-{'task_id','revision','statement'}
BOOL_FIELDS=FACT_FIELDS-{'batch','deadline','budget'}
META_FIELDS=FACT_FIELDS|{'priority','research_declined'}


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)

def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()

class Authority:
    def __init__(self, path):
        self.path = Path(path)
        with self.tx() as db:
            db.execute('CREATE TABLE IF NOT EXISTS auth(task TEXT PRIMARY KEY, event TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS research(id TEXT PRIMARY KEY, task TEXT NOT NULL, event TEXT NOT NULL, actions TEXT NOT NULL, epoch INTEGER NOT NULL, current TEXT, selected TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS receipts(research TEXT, key TEXT, payload TEXT, receipt TEXT, PRIMARY KEY(research,key))')
            db.execute('CREATE TABLE IF NOT EXISTS history(task TEXT, event TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS intent_state(task TEXT PRIMARY KEY, event_digest TEXT NOT NULL, payload TEXT NOT NULL, payload_digest TEXT NOT NULL)')
    @contextmanager
    def tx(self):
        db=sqlite3.connect(self.path,timeout=5)
        try:
            db.execute('BEGIN IMMEDIATE'); yield db; db.commit()
        except BaseException:
            db.rollback(); raise
        finally: db.close()
    def publish(self,event,*,expected,snapshot):
        # Check the exact predecessor under the same write transaction as both updates.
        with self.tx() as db:
            old=self.current(db,event['task_id'])
            if old!=expected:raise StaleSession('当前任务已由其他窗口更新；旧窗口不能修改，请退出并重新打开。')
            generation=old['generation'] if old else 0
            if event['generation']!=generation+1 or (old and event['revision']<old['revision']):
                raise StaleSession('invalid next generation or revision')
            self.validate_snapshot(event,snapshot)
            db.execute('INSERT INTO history VALUES (?,?)',(event['task_id'],encode(event)))
            db.execute('INSERT OR REPLACE INTO auth VALUES (?,?)',(event['task_id'],encode(event)))
            db.execute('INSERT OR REPLACE INTO intent_state VALUES (?,?,?,?)',
                       (event['task_id'],event['digest'],encode(snapshot),digest(snapshot)))
    def validate_snapshot(self,event,snapshot):
        if (not isinstance(snapshot,dict) or snapshot.get('schema_version')!=1 or snapshot.get('task_id')!=event['task_id']
            or snapshot.get('revision')!=event['revision'] or snapshot.get('event_digest')!=event['digest']):
            raise ValueError('intent snapshot binding mismatch')
        facts=snapshot.get('facts')
        if not isinstance(facts,dict) or set(facts)-FACT_FIELDS:raise ValueError('invalid intent facts')
        for k,v in facts.items():
            if (type(v) is not bool if k in BOOL_FIELDS else not isinstance(v,str)):
                raise ValueError('invalid intent fact type')
        draft=event.get('draft')
        if draft and any(k not in facts or facts[k]!=v for k,v in draft['confirmed_context'].items()):
            raise ValueError('intent snapshot disagrees with research projection')
        meta=snapshot.get('metadata')
        if not isinstance(meta,dict):raise ValueError('invalid intent metadata')
        sources=meta.get('sources',{});unknown=meta.get('unknown',{})
        if (not isinstance(sources,dict) or set(sources)-META_FIELDS
            or not isinstance(unknown,dict) or set(unknown)-META_FIELDS
            or any(not isinstance(v,dict) or not isinstance(v.get('quote'),str)
                   or not isinstance(v.get('source'),str) or type(v.get('turn')) is not int for v in sources.values())
            or any(not isinstance(v,str) for v in unknown.values())
            or meta.get('priority') not in (None,*PRIORITIES)
            or type(meta.get('research_declined',False)) is not bool
            or type(meta.get('turn',0)) is not int):
            raise ValueError('invalid intent metadata fields')
    def read_snapshot(self,db,event):
        row=db.execute('SELECT event_digest,payload,payload_digest FROM intent_state WHERE task=?',(event['task_id'],)).fetchone()
        if not row or row[0]!=event['digest']:
            raise ValueError('缺少当前意图事实快照，不能从购物草案恢复。')
        snapshot=json.loads(row[1])
        if digest(snapshot)!=row[2]:raise ValueError('意图事实快照损坏，拒绝恢复。')
        self.validate_snapshot(event,snapshot)
        return snapshot
    def current(self,db,task):
        row=db.execute('SELECT event FROM auth WHERE task=?',(task,)).fetchone()
        return json.loads(row[0]) if row else None
    def session(self,ctx): return PersistentSelection(ctx,self)
    def pending_feedback(self,db,event):
        if not event or event.get('route')!='shopping_research': return None
        if self.current(db,event['task_id'])!=event: return None
        rid=event['selection_id']
        row=db.execute('SELECT event,epoch FROM research WHERE id=? AND task=?',(rid,event['task_id'])).fetchone()
        if not row or json.loads(row[0])!=event or row[1]>=0: return None
        expected=[event['task_id'],event['revision'],event['generation'],rid,-row[1]]
        matches=[]
        for key,payload in db.execute("SELECT key,payload FROM receipts WHERE research=? AND receipt='feedback'",(rid,)):
            item=json.loads(payload)
            if not isinstance(item,dict):continue
            reason=item.get('reason')
            receipt_id=digest([expected,reason,'feedback']) if reason in ('NO_QUALIFIED_CANDIDATE','HARD_CONSTRAINT_CONFLICT') else None
            if (item.get('binding')==expected and item.get('receipt_id')==receipt_id
                and key=='feedback:'+str(receipt_id) and item.get('next_actor')=='user'
                and item.get('question')=='是否由本人调整相关要求？当前硬约束保持不变。'):
                matches.append(item)
        if len(matches)!=1: raise ValueError('paused research feedback is missing or ambiguous')
        return matches[0]
    def resume_paused(self,task):
        with self.tx() as db:
            event=self.current(db,task)
            if not event or event.get('route')!='shopping_research':
                raise ValueError('no current paused research for task')
            row=db.execute('SELECT event,epoch FROM research WHERE id=? AND task=?',(event['selection_id'],task)).fetchone()
            if not row or json.loads(row[0])!=event or row[1]>=0:
                raise ValueError('task is not in a persisted paused state')
            snapshot=self.read_snapshot(db,event)
        draft=event['draft']
        ctx=TaskContext(task,event['revision'],'恢复的已确认研究任务',**snapshot['facts'])
        session=PersistentSelection(ctx,self)
        session._generation=event['generation']
        session._event=event
        session._comparison_id=event.get('comparison_id')
        session._selected=draft.get('selected_direction')
        session._decision=Decision('shopping_research','购物研究已暂停，等待本人决定。',draft)
        session._intent_metadata=deepcopy(snapshot['metadata'])
        return session

class PersistentSelection(SelectionSession):
    def __init__(self,ctx,authority):
        self.authority=authority; super().__init__(ctx)
        self._intent_metadata={}
        self._pending_metadata=None
    def set_intent_metadata(self,*,sources,unknown,priority,research_declined,turn):
        self._pending_metadata={
            'sources':{k:deepcopy(v) for k,v in sources.items() if k in META_FIELDS},
            'unknown':{k:v for k,v in unknown.items() if k in META_FIELDS},
            'priority':priority,'research_declined':research_declined,'turn':turn}
    def restored_metadata(self):
        return deepcopy(self._intent_metadata)
    def assert_current(self):
        with self.authority.tx() as db:
            if self.authority.current(db,self.context.task_id)!=self.current_event():
                raise StaleSession('当前任务已由其他窗口更新；旧窗口不能修改，请退出并重新打开。')
    def _transition(self,method,*args,**kwargs):
        # Run the base transition on a detached candidate. Rejection/DB failure
        # leaves every live session field (including comparison identity) untouched.
        try:
            self.assert_current()
            candidate=copy(self)
            if candidate._pending_metadata is not None:
                candidate._intent_metadata=candidate._pending_metadata
                candidate._pending_metadata=None
            result=method(candidate,*args,**kwargs)
        except Exception:
            self._pending_metadata=None
            raise
        self.__dict__.update(candidate.__dict__)
        return result
    def compare(self,*args,**kwargs):
        return self._transition(SelectionSession.compare,*args,**kwargs)
    def revise(self,*args,**kwargs):
        return self._transition(SelectionSession.revise,*args,**kwargs)
    def withdraw(self,*args,**kwargs):
        return self._transition(SelectionSession.withdraw,*args,**kwargs)
    def select(self,*args,**kwargs):
        return self._transition(SelectionSession.select,*args,**kwargs)
    def _publish(self,*args,**kwargs):
        expected=self.current_event()
        super()._publish(*args,**kwargs)
        event=self.current_event()
        facts=self.context.confirmed_facts()
        metadata=deepcopy(self._intent_metadata)
        metadata['sources']={k:v for k,v in metadata.get('sources',{}).items()
                             if k in facts or k in ('priority','research_declined')}
        metadata['unknown']={k:v for k,v in metadata.get('unknown',{}).items() if k not in facts}
        snapshot={'schema_version':1,'task_id':event['task_id'],'revision':event['revision'],
                  'event_digest':event['digest'],'facts':facts,'metadata':metadata}
        self.authority.publish(event,expected=expected,snapshot=snapshot)
    @property
    def active_draft(self):
        draft=super().active_draft
        if draft is None:return None
        try:
            with self.authority.tx() as db:
                event=self.current_event()
                if self.authority.current(db,self.context.task_id)!=event:return None
                if self.authority.pending_feedback(db,event):return None
                return draft
        except (ValueError,sqlite3.Error):
            return None

# Adapt only the minimal, independently authorized projection to the frozen legacy entry.
def legacy(event):
    d=event['draft']; ctx={'task_id':event['task_id'],'revision':event['revision'],**d['confirmed_context']}
    return {'comparison':{'context':ctx,'need':{'key':d['selected_need'],'outcome':d['outcome']},'directions':[{'key':'device','status':'available'}]},'decision':{'route':'shopping_research','shopping_handoff':d,'next_step':'核对品类与需求验收标准'}}

def load_original():
    import sys
    base=PACK/'isolated-shopping'
    source=base/'handoffs/PRINTER-RESEARCH-ENTRY-PROTOTYPE-20261128/prototype.py'
    if hashlib.sha256(source.read_bytes()).hexdigest()!='222d1af1c3fb5b8ac1f1c31380062ae31a1a32c655d71389096754e5906b7706': raise ValueError('shopping source mismatch')
    sys.path.insert(0,str(base))
    spec=importlib.util.spec_from_file_location('r8_frozen_shopping',source); mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    import shopping_decision.chat_bridge as bridge
    if not Path(bridge.__file__).resolve().is_relative_to(base.resolve()):raise ValueError('shopping import not isolated')
    return mod.Entry

class Consumer:
    def __init__(self,authority,task,*,trusted=False,expected_event=None):
        if not trusted:raise PermissionError('unbound local caller')
        self.authority=authority; self.task=task; self.original=load_original(); self.expected_event=expected_event
    def _auth(self,db):
        event=self.authority.current(db,self.task)
        if self.expected_event is not None and event!=self.expected_event():
            raise StaleSession('旧窗口的购物操作已失效。')
        if not event or event['route']!='shopping_research' or event['scope']!=SCOPE:raise ValueError('no current research authority')
        d=event['draft'];
        if not d or d['selection_id']!=event['selection_id'] or d['generation']!=event['generation'] or d['confirmation_source']!='explicit_user_selection':raise ValueError('invalid authority binding')
        return event
    def _load(self,db):
        event=self._auth(db); rid=event['selection_id']; row=db.execute('SELECT event,actions,epoch,current,selected FROM research WHERE id=? AND task=?',(rid,self.task)).fetchone()
        if not row or json.loads(row[0])!=event or row[2]<1:raise ValueError('not accepted current research or paused for user')
        entry=self.original(); entry.receive(legacy(event)); actions=json.loads(row[1])
        for action,field,text in actions:
            if action=='answer':entry.answer(text)
            elif action=='category':entry.change_category(text)
            elif action=='condition':
                from shopping_decision.chat_bridge import submit_message
                entry.state=submit_message(entry.state,field,text);entry.focus=None
        return event,entry,actions,row[2],json.loads(row[3]) if row[3] else None,json.loads(row[4]) if row[4] else None
    def receive(self,event):
        with self.authority.tx() as db:
            current=self._auth(db)
            if event!=current or event['task_id']!=self.task:raise ValueError('stale or wrong task request')
            d=event['draft'];
            if d.get('schema_version')!='1' or not d.get('success_check') or d['scope']!=SCOPE:raise ValueError('invalid projection')
            rid=event['selection_id']; old=db.execute('SELECT event,epoch FROM research WHERE id=?',(rid,)).fetchone()
            receipt=self._acceptance(event)
            if old:
                if json.loads(old[0])!=event or old[1]<1:raise ValueError('research conflict or paused')
                return receipt
            entry=self.original();entry.receive(legacy(event));assert entry.view()['field']=='category'
            db.execute('INSERT INTO research VALUES (?,?,?,?,?,?,?)',(rid,self.task,encode(event),'[]',1,None,None))
            return receipt
    def _acceptance(self,event):
        return {'status':'accepted','receipt_id':event['selection_id'],'binding':self._binding(event,1)}
    def _binding(self,event,epoch):return [self.task,event['revision'],event['generation'],event['selection_id'],epoch]
    def view(self):
        try:
            with self.authority.tx() as db:
                event,entry,_,epoch,result,selected=self._load(db); v=entry.view()
                return {**v,'binding':self._binding(event,epoch),'research_id':event['selection_id'],'research_result':result,'selected':selected,'receipt':self._acceptance(event)}
        except (ValueError,sqlite3.Error):return {'active':False,'question':'','research_result':None}
    def _change(self,action,field,text):
        with self.authority.tx() as db:
            event,entry,actions,epoch,_,_=self._load(db)
            actual_field=entry.view()['field'] if action=='answer' else field
            if actual_field=='budget_max_cny' and event['draft']['confirmed_context'].get('budget') is not None:
                # Budget text is upstream-confirmed. Unknown interpretations must be clarified upstream.
                original=event['draft']['confirmed_context']['budget']
                n=re.fullmatch(r'(?:预算|最多|上限|不超过|预算上限)\s*(\d+)\s*(?:元|块)?',original)
                entered=re.fullmatch(r'(\d+)\s*(?:元|块)?',text.strip())
                if not n or not entered or int(n.group(1))!=int(entered.group(1)):raise ValueError('预算硬约束须回上游由本人重新确认')
            if action=='answer':entry.answer(text)
            elif action=='category':entry.change_category(text)
            else:
                from shopping_decision.chat_bridge import submit_message
                entry.state=submit_message(entry.state,field,text)
            actions.append([action,field,text]);db.execute('UPDATE research SET actions=?,epoch=?,current=NULL,selected=NULL WHERE id=?',(encode(actions),epoch+1,event['selection_id']))
        return self.view()
    def answer(self,text):return self._change('answer',None,text)
    def change_category(self,text):return self._change('category','category',text)
    def change_condition(self,field,text):return self._change('condition',field,text)
    def receive_result(self,result,*,abort=False):
        with self.authority.tx() as db:
            event,entry,_,epoch,_,_=self._load(db); rid=event['selection_id']; key=result.get('result_id') if isinstance(result,dict) else None
            if (not isinstance(key,str) or not key or result.get('binding')!=self._binding(event,epoch) or result.get('research_id')!=rid or not entry.view()['confirmed'].get('category') or not isinstance(result.get('synthetic_research'),str)):raise ValueError('stale or unbound result')
            old=db.execute('SELECT payload,receipt FROM receipts WHERE research=? AND key=?',(rid,key)).fetchone()
            if old:
                if json.loads(old[0])!=result:raise ValueError('idempotency conflict')
                return json.loads(old[1])
            receipt={'status':'accepted','receipt_id':digest([rid,key]),'binding':self._binding(event,epoch),'result_id':key}
            db.execute('INSERT INTO receipts VALUES (?,?,?,?)',(rid,key,encode(result),encode(receipt)))
            db.execute('UPDATE research SET current=?,selected=NULL WHERE id=?',(encode(result),rid))
            if abort:
                import os
                os._exit(91) # isolated test only; SQLite must roll back both writes
            return receipt
    def select_result(self,ref,*,explicit=False):
        if not explicit:raise PermissionError('explicit synthetic user choice required')
        with self.authority.tx() as db:
            event,_,_,epoch,result,_=self._load(db)
            if not result or not isinstance(result.get('candidate_refs'),list) or not isinstance(ref,str) or ref not in result['candidate_refs']:raise ValueError('not current candidate')
            selected={'selected_ref':ref,'binding':self._binding(event,epoch),'result_id':result['result_id']}
            db.execute('UPDATE research SET selected=? WHERE id=?',(encode(selected),event['selection_id']))
            return selected
    def pending_feedback(self,event):
        if not event or event.get('task_id')!=self.task:return None
        with self.authority.tx() as db:return self.authority.pending_feedback(db,event)
    def feedback(self,reason,*,binding):
        if reason not in ('NO_QUALIFIED_CANDIDATE','HARD_CONSTRAINT_CONFLICT'):raise ValueError('invalid feedback')
        with self.authority.tx() as db:
            event=self._auth(db);rid=event['selection_id']
            row=db.execute('SELECT event,epoch FROM research WHERE id=? AND task=?',(rid,self.task)).fetchone()
            if not row or json.loads(row[0])!=event:raise ValueError('research not current')
            if row[1]<0:
                previous=self.authority.pending_feedback(db,event)
                if previous['binding']!=binding or previous['reason']!=reason:raise ValueError('stale or conflicting feedback')
                return previous
            epoch=row[1];expected=self._binding(event,epoch)
            if binding!=expected:raise ValueError('stale or wrong-task feedback binding')
            receipt_id=digest([expected,reason,'feedback'])
            feedback={'binding':expected,'reason':reason,'receipt_id':receipt_id,
                      'next_actor':'user','question':'是否由本人调整相关要求？当前硬约束保持不变。'}
            db.execute('UPDATE research SET current=NULL,selected=NULL,epoch=? WHERE id=?',(-epoch,rid))
            db.execute('INSERT INTO receipts VALUES (?,?,?,?)',(rid,'feedback:'+receipt_id,encode(feedback),'feedback'))
            return feedback

def assemble(path,resume_task=None):
    authority=Authority(path)
    factory=authority.session if resume_task is None else lambda _ctx:authority.resume_paused(resume_task)
    return factory,lambda session:Consumer(authority,session.context.task_id,trusted=True,expected_event=session.current_event)
