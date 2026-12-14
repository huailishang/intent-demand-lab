"""Narrow intent/DSH correlation. Synthetic pilot only; no real host bootstrap.
The injected transport is a trusted local boundary, NOT model-authored evidence.
"""
import hashlib,json,sys,sqlite3
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from intent_demand.vertical import Authority,encode,digest
from intent_demand.dialogue import Dialogue
from intent_demand.model_bridge import R7_SYSTEM,decode
from intent_demand.service import user_view,menu

class Correlation:
    def __init__(self,authority):
        self.a=authority
        with self.a.tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS dsh_intent_binding(
              logical TEXT PRIMARY KEY, task TEXT NOT NULL, revision INTEGER NOT NULL, turn INTEGER NOT NULL,
              observed TEXT NOT NULL, request_digest TEXT NOT NULL,
              session_id TEXT NOT NULL UNIQUE, request_id TEXT NOT NULL UNIQUE,
              status TEXT NOT NULL, receipt_digest TEXT,
              UNIQUE(task,revision,turn))""")
    def claim(self,request,event):
        if not event or event['task_id']!=request['task_id'] or event['revision']!=request['revision']:
            raise ValueError('missing current event')
        body={'subject':'synthetic:owner','goal':'synthetic:document','request':request,
              'instruction_sha':digest(R7_SYSTEM),'observed':event['digest']}
        key=digest([request['task_id'],request['revision'],request['turn']])
        rd=digest(body)
        with self.a.tx() as db:
            if self.a.current(db,request['task_id'])!=event:raise ValueError('stale request')
            if db.execute('SELECT 1 FROM dsh_intent_binding WHERE logical=?',(key,)).fetchone():
                raise ValueError('request already recorded; query original only')
            ids={'logical':key,'session_id':'session-'+uuid4().hex,'request_id':uuid4().hex,'request_digest':rd,'observed':event['digest']}
            db.execute('INSERT INTO dsh_intent_binding VALUES(?,?,?,?,?,?,?,?,?,NULL)',(key,request['task_id'],request['revision'],request['turn'],event['digest'],rd,ids['session_id'],ids['request_id'],'DISPATCHING'))
        return {**ids,**body,'request_digest':rd,'observed_event':event['digest']}
    def finish(self,packet,status,receipt=None):
        if packet.get('subject')!='synthetic:owner' or packet.get('goal')!='synthetic:document':
            return False
        req=packet.get('request')
        if not isinstance(req,dict):return False
        body={k:packet.get(k) for k in ('subject','goal','request','instruction_sha','observed')}
        if packet.get('instruction_sha')!=digest(R7_SYSTEM) or packet.get('observed_event')!=packet.get('observed') or digest(body)!=packet.get('request_digest'):
            return False
        if status not in ('CANDIDATE','UNKNOWN','REJECTED','CANCELLED'):raise ValueError('invalid status')
        with self.a.tx() as db:
            row=db.execute('SELECT task,observed,status,request_digest,session_id,request_id FROM dsh_intent_binding WHERE logical=?',(packet['logical'],)).fetchone()
            if not row or row[2]!='DISPATCHING' or row[3:]!=(packet['request_digest'],packet['session_id'],packet['request_id']):
                return False
            event=self.a.current(db,row[0])
            if not event or event['digest']!=row[1]:status='REJECTED'
            db.execute('UPDATE dsh_intent_binding SET status=?,receipt_digest=? WHERE logical=?',(status,digest(receipt) if receipt is not None else None,packet['logical']))
            return status=='CANDIDATE'
    def revoke(self,task,logical):
        """Local authority revocation before any host cancel. No external action."""
        with self.a.tx() as db:
            return db.execute("UPDATE dsh_intent_binding SET status='CANCELLED' WHERE task=? AND logical=? AND status='DISPATCHING'",(task,logical)).rowcount==1
    @contextmanager
    def read_only(self):
        db=sqlite3.connect(self.a.path.resolve().as_uri()+'?mode=ro',uri=True,timeout=5)
        try:
            db.execute('PRAGMA query_only=ON')
            db.execute('BEGIN')
            yield db
        finally:db.close()
    def recover(self,task,query=None):
        """Read-only observation. No dispatch, invalidation or business apply."""
        with self.read_only() as db:
            rows=db.execute('SELECT logical,session_id,request_id,request_digest,status FROM dsh_intent_binding WHERE task=? ORDER BY revision,turn',(task,)).fetchall()
        out=[]
        for logical,sid,rid,rd,status in rows:
            item=dict(logical=logical,session_id=sid,request_id=rid,request_digest=rd,status=status)
            if query and status in ('DISPATCHING','UNKNOWN'):
                try:item['host_observation']=query(sid,rid)
                except Exception:item['host_observation']='UNAVAILABLE'
            out.append(item)
        return out
    def recover_cold(self,task,logical,prove_owner_stopped,query=None):
        """Explicit recovery; trusted host proof must bind the exact request.
        Proof provider must be implemented by the host; no CLI assertion or default.
        """
        rows=[r for r in self.recover(task) if r['logical']==logical]
        if len(rows)!=1:raise ValueError('unknown binding')
        row=rows[0]
        if row['status']=='DISPATCHING':
            if not callable(prove_owner_stopped) or prove_owner_stopped(dict(row)) is not True:
                raise ValueError('OWNER_EXIT_OR_REVOCATION_UNPROVEN')
            with self.a.tx() as db:
                changed=db.execute("UPDATE dsh_intent_binding SET status='UNKNOWN' WHERE task=? AND logical=? AND session_id=? AND request_id=? AND request_digest=? AND status='DISPATCHING'",(task,logical,row['session_id'],row['request_id'],row['request_digest'])).rowcount
                if changed!=1:raise ValueError('binding changed during recovery')
        return next(r for r in self.recover(task,query) if r['logical']==logical)
    def inspect(self,task):
        with self.read_only() as db:
            e=self.a.current(db,task)
            return {'event':e,'snapshot':self.a.read_snapshot(db,e) if e else None}

class BoundCandidate:
    def __init__(self,ledger,transport,session_getter):
        self.ledger,self.transport,self.session_getter=ledger,transport,session_getter
    def __call__(self,request):
        packet=self.ledger.claim(request,self.session_getter().current_event())
        try:r=self.transport(packet)
        except Exception:
            self.ledger.finish(packet,'UNKNOWN');raise ValueError('candidate_unavailable_or_invalid')
        try:
            if type(r) is not dict or any(r.get(k)!=packet[k] for k in ('subject','goal','session_id','request_id','request_digest','observed_event')):
                raise ValueError('receipt binding mismatch')
            if r.get('status')!='COMPLETED' or r.get('tool_calls')!=0 or type(r.get('tool_calls')) is not int:
                raise ValueError('receipt not complete')
            raw=r['text']
            if not isinstance(raw,str) or len(raw.encode('utf8'))>131072:raise ValueError('oversized')
            decoded=decode(request,raw)
        except Exception:
            self.ledger.finish(packet,'REJECTED');raise ValueError('candidate_unavailable_or_invalid')
        if not self.ledger.finish(packet,'CANDIDATE',r):raise ValueError('stale adapter response')
        return decoded

def assemble_pilot(path,transport):
    """One existing business Dialogue and one Authority, not an agent runtime.
    Shopping disabled in this pilot; original R8/R9 entrances unchanged.
    """
    a=Authority(path); ledger=Correlation(a)
    holder={}
    cb=BoundCandidate(ledger,transport,lambda:holder['dialogue'].session)
    d=Dialogue(enable_shopping=False,bound_model_understander=cb,session_factory=a.session)
    holder['dialogue']=d
    return d,ledger

def inspect_task(path,task):
    # Opening existing synthetic pilot db only. No resend, no auto-confirm.
    if not Path(path).is_file():raise ValueError('pilot database missing')
    a=Authority.__new__(Authority); a.path=Path(path)
    ledger=Correlation.__new__(Correlation); ledger.a=a
    with ledger.read_only() as db:
        e=a.current(db,task)
        business={'event':e,'snapshot':a.read_snapshot(db,e) if e else None}
        rows=db.execute('SELECT logical,session_id,request_id,request_digest,status FROM dsh_intent_binding WHERE task=? ORDER BY revision,turn',(task,)).fetchall()
    return {'business':business,'requests':[dict(zip(('logical','session_id','request_id','request_digest','status'),r)) for r in rows]}

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description='Synthetic pilot inspection only; native host not enabled')
    ap.add_argument('--vertical-db',required=True,type=Path)
    ap.add_argument('--inspect-task',required=True)
    args=ap.parse_args()
    print(json.dumps(inspect_task(args.vertical_db,args.inspect_task),ensure_ascii=False))
