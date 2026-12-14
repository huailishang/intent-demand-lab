"""Direct Worker candidate: trusted local composition, atomic confirmation receipts.
No model/provider selection here. The host injects its existing bounded semantic transport.
The original Authority remains the only writer of intent facts.
"""
from contextlib import contextmanager
from pathlib import Path
import json, sqlite3
from .vertical import Authority, encode, digest

KEYS=("ticket","delegation","subject","task","operation","trigger","text")
def validate_binding(b):
    if set(b)!=set(KEYS) or any(not isinstance(b[k],str) or not b[k].strip() or len(b[k])>2000 for k in KEYS):
        raise ValueError("invalid operation binding")

class WorkerAuthority(Authority):
    """Reuse original publish/transaction. Insert proof before the same COMMIT.
    One instance per business dialogue; no concurrent calls on an instance.
    """
    def __init__(self,path):
        self._confirmation=None
        self._publish_proof=None
        super().__init__(path)
        with super().tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS professional_confirmation(
              operation TEXT PRIMARY KEY, task TEXT NOT NULL, binding TEXT NOT NULL,
              receipt TEXT NOT NULL, receipt_digest TEXT NOT NULL,
              UNIQUE(task, operation))""")
    @contextmanager
    def tx(self):
        with super().tx() as db:
            yield db
            if self._publish_proof is not None:
                b,r=self._publish_proof
                db.execute("INSERT INTO professional_confirmation VALUES(?,?,?,?,?)",
                           (b["operation"],b["task"],encode(b),encode(r),digest(r)))
    @contextmanager
    def confirmation(self,b,review,prior):
        validate_binding(b)
        if self._confirmation is not None or b["task"]!=prior["event"]["task_id"]:
            raise ValueError("confirmation already active or task mismatch")
        expected_text="核对 "+review["token"]+" "+" ".join(str(i["id"])+"=对" for i in review["items"])
        if b["text"]!=expected_text or not review["items"] or digest({"task":b["task"],"event":prior["event"]["digest"],"items":review["items"]})!=review["token"]:
            raise ValueError("not current explicit review")
        self._confirmation=(dict(b),review,prior)
        try:yield
        finally:self._confirmation=None
    def publish(self,event,*,expected,snapshot):
        c=self._confirmation
        if c is not None:
            b,review,prior=c
            if expected==prior["event"] and event["task_id"]==b["task"] and event["revision"]==prior["snapshot"]["revision"]+1:
                fields={i["field"]:i for i in review["items"]}
                facts=snapshot["facts"]; meta=snapshot["metadata"]
                for k,i in fields.items():
                    actual=meta["priority"] if k=="priority" else meta["research_declined"] if k=="research_declined" else facts.get(k)
                    src=meta["sources"].get(k,{})
                    if i["status"]!="candidate" or actual!=i["value"] or src.get("quote")!=i["quote"] or src.get("source")!="本人明确确认":
                        raise ValueError("confirmation proof disagrees with authority")
                r={"schema":"intent-confirmation/1","binding":b,"event_digest":event["digest"],"revision":event["revision"],"review_token":review["token"],"snapshot_digest":digest(snapshot),"confirmed_fields":sorted(fields),"status":"batch-confirmed"}
                self._publish_proof=(b,r)
        try:super().publish(event,expected=expected,snapshot=snapshot)
        finally:self._publish_proof=None

def query_confirmation(path,b,*,current=True):
    """Only actual atomic receipts; never infer from matching facts, never resend.
    Later same-revision generations can be legitimate; require exact confirmed
    fields and no later business revision for current adoption.
    """
    validate_binding(b)
    db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True,timeout=5)
    try:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        row=db.execute("SELECT binding,receipt,receipt_digest FROM professional_confirmation WHERE operation=?",(b["operation"],)).fetchone()
        if row is None:return None
        stored,r,rd=json.loads(row[0]),json.loads(row[1]),row[2]
        if stored!=b or r["binding"]!=b or digest(r)!=rd:raise ValueError("receipt binding mismatch")
        events=[json.loads(x[0]) for x in db.execute("SELECT event FROM history WHERE task=?",(b["task"],))]
        if len([e for e in events if e["digest"]==r["event_digest"] and e["revision"]==r["revision"]])!=1:
            raise ValueError("missing authoritative event")
        a=Authority.__new__(Authority);a.path=Path(path)
        event=a.current(db,b["task"]);snap=a.read_snapshot(db,event)
        if current and event["revision"]!=r["revision"]:raise ValueError("stale receipt")
        return {"receipt":r,"digest":rd,"current":event["revision"]==r["revision"],"snapshot":snap}
    finally:db.close()

class IntentWorker:
    """Reusable callable business entry for a trusted host. No fixed text or tool forwarding.
    dialogue/ledger must be composed with this WorkerAuthority and the existing
    reviewed candidate implementation. Pending reviews are live-session only;
    after process loss query exact committed operation, otherwise return unknown.
    """
    def __init__(self,authority,dialogue,ledger):
        self.a=authority;self.d=dialogue;self.ledger=ledger
        self.owner=None
    def start(self,*,ticket,delegation,subject,text):
        if self.owner is not None:raise ValueError("worker already bound")
        self.owner=(ticket,delegation,subject)
        return self.d.turn(text)
    def answer(self,b):
        validate_binding(b)
        if self.owner!=(b["ticket"],b["delegation"],b["subject"]) or self.d.session.context.task_id!=b["task"]:raise ValueError("wrong worker binding")
        old=query_confirmation(self.a.path,b)
        if old is not None:return {"duplicate":True,"proof":old}
        if b["text"].startswith("核对 "):
            review=self.d._review()
            if not review:raise ValueError("no current review")
            if all(x.endswith("=对") for x in b["text"].split()[2:]):
                prior=self.ledger.inspect(b["task"])
                with self.a.confirmation(b,review,prior):
                    view=self.d.turn(b["text"])
                proof=query_confirmation(self.a.path,b)
                if proof is None:raise ValueError("no atomic receipt")
                return {"duplicate":False,"proof":proof,"view":view}
        return {"view":self.d.turn(b["text"])}
