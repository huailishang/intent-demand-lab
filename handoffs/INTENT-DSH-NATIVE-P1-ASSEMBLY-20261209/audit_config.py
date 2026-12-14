"""Static audit of synthetic effective config. No plugin execution, no credential lookup."""
import json,sys
from pathlib import Path
import yaml
class Loader(yaml.SafeLoader):pass
def unknown(loader,suffix,node):
    return {"unresolved_tag":suffix}  # Never execute JS tags.
Loader.add_multi_constructor("",unknown)
p=Path(sys.argv[1]); data=yaml.load(p.read_text(encoding="utf-8"),Loader=Loader)
assert isinstance(data,list)
plugins=[]
for item in data:
    if not isinstance(item,dict):continue
    v=item.get("disabled",False)
    plugins.append({"id":item.get("id"),"name":item.get("name"),"disabled":v if isinstance(v,bool) else "conditional_or_unknown"})
roles=[x for x in data if isinstance(x,dict) and x.get("id")=="intent-semantic-pilot-preset"]
assert len(roles)==1
role=roles[0]["config"]
assert role["id"]=="intent-semantic-pilot"
assert [p["name"] for p in role["plugins"]]==["@deepseek-ai/dsh-persona"]
providers=[x for x in data if isinstance(x,dict) and x.get("id")=="llm-pi-ai"]
assert len(providers)==1
provider=providers[0]["config"]["providers"]
result={"top_level_plugins":plugins,"preset_id":role["id"],"preset_plugins":[p["name"] for p in role["plugins"]],"provider_ids":list(provider),"fixture_url":provider["lab-fixture"]["baseURL"],"actual_tool_table_verified":False,"actual_host_started":False,"actual_os_isolation_verified":False}
out=p.parent/"static-inventory.json";out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(result,ensure_ascii=False))
