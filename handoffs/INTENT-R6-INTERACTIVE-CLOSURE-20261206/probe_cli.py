"""Actual standard CLI, current-chat E2 candidate transferred by test operator.
No API, no real user; program requests an operator reply with its actual binding.
"""
import json
from pathlib import Path
import subprocess
import sys
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
e=next(x for x in json.loads((BASE/"chat-model-candidates.json").read_text(encoding="utf8"))["entries"] if x["case"]=="E2")
args=[sys.executable,"-B","-X","utf8","-u","-m","intent_demand.dialogue","--chat-manual","--isolated-shopping"]
p=subprocess.Popen(args,cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf8",bufsize=1)
lines=[]
try:
    p.stdin.write(e["text"]+"\n");p.stdin.flush()
    request=None
    for _ in range(100):
        line=p.stdout.readline()
        if not line:break
        lines.append(line)
        try:obj=json.loads(line)
        except ValueError:continue
        if isinstance(obj,dict) and obj.get("text")==e["text"] and "task_id" in obj:
            request=obj;break
    assert request is not None,"CLI did not emit a bound model request"
    response={**{k:request[k] for k in ("task_id","revision","turn")},"units":e["units"],"intent":e["intent"]}
    p.stdin.write(json.dumps(response,ensure_ascii=False)+"\n确认\n选择 手机\n退出\n")
    p.stdin.flush()
    lines.append(p.stdout.read())
    rc=p.wait(timeout=10)
    result="".join(lines)
    print("COMMAND",args)
    print("USER",e["text"])
    print("OPERATOR_RESPONSE",json.dumps(response,ensure_ascii=False))
    print(result)
    print("EXIT",rc)
    assert rc==0 and "模型操作员候选JSON>" in result
    assert "当前分流：自助解决" in result and "未执行：" not in result
    print("ACTUAL_CLI_MANUAL PASS; AUTO_MODEL NOT_TESTED; external API 0")
finally:
    if p.poll() is None:
        # Child owned by this synchronous test only; no detached job.
        p.stdin.close()
        p.wait(timeout=10)
