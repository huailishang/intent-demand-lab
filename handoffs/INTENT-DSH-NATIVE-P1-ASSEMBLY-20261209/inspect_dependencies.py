import yaml,json,sys
from pathlib import Path
class Loader(yaml.SafeLoader):pass
Loader.add_multi_constructor("",lambda loader,suffix,node:{"unresolved_tag":suffix})
p=Path(sys.argv[1]); data=yaml.load(p.read_text(encoding="utf-8"),Loader=Loader)
ids={"preset-minimal","preset-standard","intent-semantic-pilot-preset","session-controller","remote-access","api-remotes","agent-preset-registry","agent","tools","webserver","web-runtime","llm-pi-ai","agent-default-model"}
for x in data:
    if isinstance(x,dict) and x.get("id") in ids:
        c=x.get("config",{})
        if not isinstance(c,dict):c={}
        print(json.dumps({"id":x["id"],"config_keys":list(c),"preset_id":c.get("id"),"plugins":[{"id":y.get("id"),"name":y.get("name"),"disabled":y.get("disabled")} for y in c.get("plugins",[]) if isinstance(y,dict)]},ensure_ascii=False))
