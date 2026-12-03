"""Read-only probe of the existing shopping-side implementation, not a mock.
Run from the intent repo with Windows Python -B. Synthetic public D05/D06 only.
"""
from copy import deepcopy
from dataclasses import asdict, replace
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import tempfile

repo = Path.cwd()
sys.path.insert(0, str(repo))
from intent_demand.context import TaskContext
from intent_demand.handoff import SelectionSession

shopping = repo.parent / "shopping-decision-agent"
entry_path = shopping / "handoffs/PRINTER-RESEARCH-ENTRY-PROTOTYPE-20261128/prototype.py"

def no_network(*args, **kwargs):
    raise RuntimeError("offline probe: network prohibited")
socket.socket.connect = no_network
socket.socket.connect_ex = no_network
socket.create_connection = no_network
socket.getaddrinfo = no_network
sys.dont_write_bytecode = True

spec = importlib.util.spec_from_file_location("shopping_actual_entry", entry_path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
Entry = module.Entry
print(json.dumps({"actual_consumer": str(entry_path), "sha256": hashlib.sha256(entry_path.read_bytes()).hexdigest(),
                  "chat_bridge_sha256": hashlib.sha256((shopping/"shopping_decision/chat_bridge.py").read_bytes()).hexdigest(),
                  "entry_module": Entry.__module__},ensure_ascii=False))

context = TaskContext("public-shopping-probe", 1, "持续扫描，预算品类未知",
                      household_scanning_recurs=True, delivery_required=False)
def envelope(c):
    session = SelectionSession(c)
    comparison = session.compare("recurring","research_home_workflow")
    decision = session.select(comparison,"device")
    assert session.accepts(decision.shopping_handoff)
    return {"comparison":asdict(comparison),"decision":asdict(decision)}

env = envelope(context)
def view(e):
    v = e.view()
    return {k:v.get(k) for k in ("active","field","confirmed","binding","safe","notice")}

def invoke(e, payload):
    try:
        return {"return":e.receive(payload),"state":view(e)}
    except Exception as ex:
        return {"exception":type(ex).__name__,"message":str(ex),"state":view(e)}

outcomes = []
def record(gate,passed,detail):
    outcomes.append(passed)
    print(json.dumps({"gate":gate,"pass":passed,"detail":detail},ensure_ascii=False,default=str))

with tempfile.TemporaryDirectory(prefix="intent-shopping-probe-") as work:
    os.chdir(work)
    e = Entry()
    a = invoke(e,env)
    v=a["state"]
    normal = a.get("return")=="shopping_research" and v["field"]=="category" and v["confirmed"]=={} and not any(v["safe"].values())
    record("normal",normal,a)
    before=deepcopy(e.state)
    b=invoke(e,env)
    record("duplicate",b.get("return")=="duplicate" and before==e.state and v["binding"]==b["state"]["binding"],b)
    missing=deepcopy(env)
    missing["decision"]["shopping_handoff"].pop("confirmation_source")
    missing["decision"]["shopping_handoff"].pop("selection_id")
    miss=invoke(Entry(),missing)
    record("missing_confirmation",miss.get("exception") is not None and not miss["state"]["active"],miss)
    other=envelope(replace(context,task_id="different-public-task"))
    cross=invoke(e,other)
    scoped=deepcopy(env)
    scoped["decision"]["shopping_handoff"]["scope"]="checkout"
    scope=invoke(Entry(),scoped)
    record("cross_task_or_overreach",cross.get("exception") is not None and scope.get("exception") is not None,
           {"different_task":cross,"scope_tamper":scope})
    e=Entry();invoke(e,env);e.withdraw()
    wd=invoke(e,env)
    record("withdrawal",wd.get("return")=="duplicate" and not wd["state"]["active"],wd)
    e=Entry();invoke(e,env); newer=envelope(replace(context,revision=2))
    accepted_new=invoke(e,newer); late=invoke(e,env)
    record("late_old_request",accepted_new.get("return")=="shopping_research" and late.get("exception") is not None and accepted_new["state"]["binding"]==late["state"]["binding"],{"new":accepted_new,"old":late})
    # No asynchronous result-ingress interface in Entry: old request is not late result.
    record("late_result",False,{"reason":"Entry has no asynchronous receipt/result acceptance interface; old-request rejection is not result rejection"})
    session=SelectionSession(context); comp=session.compare("recurring","research_home_workflow")
    initial=asdict(session.select(comp,"device"))
    e=Entry();invoke(e,{"comparison":asdict(comp),"decision":initial})
    comp2=session.compare("recurring","budget")
    changed=asdict(session.select(comp2,None))
    changed_result = invoke(e,{"comparison":asdict(comp2),"decision":changed})
    record("same_revision_reselection",changed_result.get("return")=="deferred" and not changed_result["state"]["active"],changed_result)
    os.chdir(repo)

# Failed safety gates must not yield a successful process exit.
raise SystemExit(0 if all(outcomes) else 1)
