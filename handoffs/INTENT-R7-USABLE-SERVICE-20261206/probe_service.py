"""Actual separate user CLI process, manual-chat candidates delivered via local files.
Known-case harness plays user and operator roles; no model requests, no real user."""
import argparse,json,queue,re,subprocess,sys,tempfile,threading,time
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
sys.path.insert(0,str(ROOT))
from replay_r7 import F2,REV,response

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--evidence",required=True);a=ap.parse_args()
    evidence=Path(a.evidence);evidence.mkdir(parents=True,exist_ok=False)
    transcript=[];exchanges=[];checks=[]
    def check(label,ok):
        checks.append({"check":label,"pass":bool(ok)})
        if not ok:raise AssertionError(label)
    with tempfile.TemporaryDirectory(prefix="intent-r7-probe-") as tmp:
        folder=Path(tmp)/"operator"
        cmd=[sys.executable,"-B","-X","utf8","-u","-m","intent_demand.service","--operator-dir",str(folder),"--timeout","20"]
        p=subprocess.Popen(cmd,cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf8",bufsize=1)
        q=queue.Queue()
        def drain():
            for l in p.stdout:q.put(l)
            q.put(None)
        threading.Thread(target=drain,daemon=True).start()
        seen=set()
        def supply():
            for req in sorted(folder.glob("*.request.json")):
                if req.name in seen:continue
                obj=json.loads(req.read_text(encoding="utf8"));r=obj["request"];b=response(r)
                res=req.with_name(req.name.replace(".request.",".response."))
                part=res.with_suffix(".tmp");part.write_text(json.dumps(b,ensure_ascii=False),encoding="utf8");part.replace(res)
                seen.add(req.name);exchanges.append({"mode":"manual_replay_of_chat_authored_candidate","request":r,"response":b})
        def menu():
            lines=[];deadline=time.monotonic()+25
            while time.monotonic()<deadline:
                supply()
                try:l=q.get(timeout=.1)
                except queue.Empty:continue
                if l is None:raise RuntimeError("CLI closed prematurely")
                transcript.append(l);lines.append(l)
                if re.match(r"^\d+\. 退出\s*$",l):return "".join(lines)
            raise TimeoutError("menu not reached")
        def send(t):
            transcript.append("USER> "+t+"\n");p.stdin.write(t+"\n");p.stdin.flush()
        def select(view,label):
            m=re.search(r"(?:^|\n)(\d+)\. "+re.escape(label)+r"\s*$",view,re.M)
            if not m:raise AssertionError("menu option missing: "+label)
            send(m.group(1))
        try:
            v=menu();send(F2);v=menu()
            check("facts-await-confirm","请核对这次理解" in v)
            select(v,"确认这次理解/操作");v=menu()
            send("那先看看设备怎么选吧");v=menu()
            check("action-await-confirm","请确认是否：研究设备" in v and "购物研究（隔离演示" not in v)
            select(v,"确认这次理解/操作");v=menu()
            check("confirmed-research","购物研究（隔离演示" in v)
            select(v,"回答当前购物研究问题");send("扫描仪");v=menu()
            select(v,"查看合成研究结果（演示）");v=menu()
            check("current-result-visible","合成演示结果" in v)
            send(REV);v=menu()
            check("revision-invalidates-result","合成演示结果" not in v and "购物研究（隔离演示" not in v)
            select(v,"确认这次理解/操作");v=menu()
            check("current-goal-no-retired-preference","当前目标：在家持续处理纸质材料" in v and "想研究个省事的设备" not in v)
            check("rejected-device-not-an-option","不可选：研究在家使用的设备" in v and "备选：研究在家使用的设备" not in v)
            send("选择 已有扫描仪");v=menu()
            check("natural-choice-await-confirm","请确认是否：扫描仪" in v)
            select(v,"确认这次理解/操作");v=menu()
            check("self-service","当前方案：自助解决" in v and "购物研究（隔离演示" not in v)
            select(v,"退出");p.stdin.close();p.wait(timeout=10)
            while not q.empty():
                l=q.get_nowait()
                if l:transcript.append(l)
            check("process-exit-zero",p.returncode==0)
            combined="".join(transcript)
            check("operator-technical-fields-not-in-user-output","action_binding" not in combined and "模型操作员候选JSON" not in combined)
            check("four-manual-requests",len(exchanges)==4)
        finally:
            if p.poll() is None:
                p.stdin.close()
                try:p.wait(timeout=3)
                except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=3)
            (evidence/"user-transcript.txt").write_text("".join(transcript),encoding="utf8")
            (evidence/"operator-exchanges.json").write_text(json.dumps(exchanges,ensure_ascii=False,indent=2),encoding="utf8")
            (evidence/"summary.json").write_text(json.dumps({"command":cmd,"checks":checks,"mode":"CHAT_MODEL_MANUAL","api_calls":0,"operator_process":"test harness replays actual prior/current chat-authored replies","real_user":False},ensure_ascii=False,indent=2),encoding="utf8")
    for c in checks:print(c["check"],"PASS" if c["pass"] else "FAIL")
    print("ACTUAL USER CLI",len(checks),"/",len(checks),"PASS")
if __name__=="__main__":main()
