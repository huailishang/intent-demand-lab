"""Compare real DSH static dumps. No runtime activation or JS evaluation."""
import sys,json,yaml
from pathlib import Path
class Loader(yaml.SafeLoader):pass
Loader.add_multi_constructor("",lambda loader,suffix,node:{"unresolved_tag":suffix})
def read(p):
    items=yaml.load(Path(p).read_text(encoding="utf8"),Loader=Loader)
    ids=[x["id"] for x in items if isinstance(x,dict) and "id" in x]
    assert len(ids)==len(set(ids)), "duplicate ids"
    return {x["id"]:x for x in items if isinstance(x,dict) and "id" in x}
before,after=read(sys.argv[1]),read(sys.argv[2])
patch=yaml.load(Path(sys.argv[3]).read_text(encoding="utf8"),Loader=Loader)
required={x["id"] for x in patch if x.get("disabled") is True}
assert all(after.get(k,{}).get("disabled") is True for k in required)
assert after["agent-preset-registry"]["config"]["default"]=="intent-semantic-pilot"
role=after["intent-semantic-pilot-preset"]["config"]
assert role["id"]=="intent-semantic-pilot" and [x["name"] for x in role["plugins"]]==["@deepseek-ai/dsh-persona"]
assert role==before["intent-semantic-pilot-preset"]["config"]
providers=after["llm-pi-ai"]["config"]["providers"]
assert list(providers)==["lab-fixture"] and providers["lab-fixture"]["baseURL"]=="http://127.0.0.1:3099/v1"
assert after["session-controller"].get("disabled",False) is False
changed=sorted(k for k in required if before.get(k,{}).get("disabled") is not True)
remaining=sorted(k for k,v in after.items() if v.get("disabled",False) is not True)
out={"explicit_disabled_verified":len(required),"newly_disabled":changed,"newly_disabled_count":len(changed),"default_preset":role["id"],"persona_unchanged":True,"providers":["lab-fixture"],"remaining_static_or_conditional":remaining,"session_controller_config_retained":True,"runtime_verified":False,"os_isolation_verified":False,"external_model_calls":0}
Path(sys.argv[2]).parent.joinpath("restricted-audit.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps(out,ensure_ascii=False))
