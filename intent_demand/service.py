"""R7 ordinary-user CLI; explicit local operator file bridge, NOT automatic inference."""
import argparse
import json
from pathlib import Path
import tempfile
import time
from uuid import uuid4
from .dialogue import Dialogue,LABELS,DIRECTION_LABELS,ROUTES
from .priority import PRIORITIES
from .model_bridge import R7_SYSTEM,decode

def action_label(a):
    return {"choose":DIRECTION_LABELS,"need":{"delivery":"本次交付","recurring":"长期处理",None:"保留并列"},
            "priority":{**PRIORITIES,None:"保留并列"},"defer":{None:"暂缓或撤回"}}[a["kind"]][a["key"]]

def value(x):
    return "待核" if x is None else ("是" if x else "否") if type(x) is bool else PRIORITIES.get(x,x) if isinstance(x,str) else str(x)

def user_view(v):
    if v.get("stale_session"):return "当前任务已由其他窗口更新，旧窗口不可操作，请退出并重新打开。"
    confirmed=[n["outcome"] for n in v.get("needs",[]) if n["confirmation"]=="confirmed"]
    # Initial wording is evidence, not the current goal after a correction.
    if confirmed:
        lines=["当前目标："+"；".join(confirmed)]
    elif v.get("domain")=="document" and v.get("facts"):
        lines=["当前目标：尚需确认"]
    else:
        lines=["目标候选："+(v.get("goal_candidate") or (v.get("intent_candidate") or {}).get("goal_quote") or v.get("original") or "请描述你的问题")]
    if v.get("pending_action"):
        a=v["pending_action"];lines.append("请确认是否："+action_label(a)+"（你的原话："+a["quote"]+"）")
    if v.get("proposals"):
        lines.append("请核对这次理解：")
        lines.extend("  "+LABELS[p["field"]]+"："+str(value(p["value"]))+"（"+p["quote"]+"）" for p in v["proposals"])
    if v.get("facts"):
        lines.append("已确认条件："+ "；".join(LABELS[k]+"："+str(value(x)) for k,x in v["facts"].items()))
    if v.get("research_declined") and not v.get("proposals"):
        lines.append("当前限制：本人已拒绝设备研究。")
    if v.get("unknown"):
        lines.append("还有待核实的信息："+ "；".join(LABELS.get(k,"未理解内容")+"："+str(x) for k,x in v["unknown"].items()))
    if not v.get("proposals") and not v.get("pending_action"):
        for n in v.get("needs",[]):
            lines.append(("当前需求：" if n["key"]==v.get("need") else "候选需求：")+n["outcome"]+("（待核）" if n["confirmation"]!="confirmed" else ""))
        if v.get("explanation"):lines.append(v["explanation"])
        for d in v.get("directions",[]):
            tag=("不可选：" if d["status"]=="conflict" else "待核实：" if d["status"]=="conditional"
                 else "首选：" if d["key"] in v.get("first",[]) else "备选：")
            lines.append(tag+d["title"]+"｜"+d["reason"])
    if v.get("route"):lines.append("当前方案："+ROUTES[v["route"]]+"。"+str(v.get("next_step") or ""))
    shop=v.get("shopping") or {}
    if shop.get("active"):
        lines.append("购物研究（隔离演示，无购买权限）："+shop["question"])
        if shop.get("research_result"):lines.append(shop["research_result"]["synthetic_research"])
        if v.get("demo_notice"):lines.append("研究回执："+v["demo_notice"])
    elif v.get("research_feedback"):
        feedback=v["research_feedback"]
        reason={"NO_QUALIFIED_CANDIDATE":"无合格候选","HARD_CONSTRAINT_CONFLICT":"硬约束冲突"}.get(feedback.get("reason"),"研究暂停")
        lines.append("研究回传："+reason+"。"+feedback["question"])
    elif v.get("feedback_unavailable"):
        lines.append("研究状态不可核实，已安全暂停。")
    for q in v.get("questions",[])[:2]:lines.append("需要核实："+q)
    if v.get("domain")!="document":lines.append(v.get("note",""))
    return "\n".join(lines)

def menu(d,v):
    out=[]
    def add(label,command):out.append((label,command))
    if v.get("stale_session"):
        add("退出旧窗口","退出")
        return out
    if v.get("research_feedback"):
        add("保持原要求并停止研究","保持原要求")
        add("调整要求（需重新确认）","调整要求")
        add("刷新当前研究状态","刷新")
        add("撤回当前研究","撤回")
        add("退出","退出")
        return out
    if v.get("feedback_unavailable"):
        add("刷新当前研究状态","刷新")
        add("撤回当前研究","撤回")
        add("退出","退出")
        return out
    if v.get("pending_action") or v.get("proposals"):
        add("确认这次理解/操作","确认");add("取消这次候选","取消")
    if "unparsed" in v.get("unknown",{}):
        add("重新理解上一条","重试理解");add("放弃未理解的修改，保留已确认条件","保留已确认")
    if not v.get("pending_action") and not v.get("proposals") and "unparsed" not in v.get("unknown",{}):
        opts=d._action_options()
        for direction in v.get("directions",[]):
            if direction["key"] in opts.get("choose",[]):
                add(("首选：" if direction["key"] in v.get("first",[]) else "")+direction["title"],"选择 "+DIRECTION_LABELS[direction["key"]])
        for n in v.get("needs",[]):
            if n["key"] in opts.get("need",[]) and n["key"]!=v.get("need"):
                add("先解决："+n["outcome"],"需求 "+{"delivery":"本次","recurring":"长期"}[n["key"]])
        for k,label in (("avoid_device_purchase","现有工具"),("try_this_batch","本批"),("research_home_workflow","长期研究"),("budget","预算"),(None,"并列")):
            if k in opts.get("priority",[]) and k!=v.get("priority"):add("优先："+(PRIORITIES[k] if k else "保留并列"),"优先 "+label)
        shop=v.get("shopping") or {}
        if shop.get("active") and shop.get("question"):
            add("回答当前购物研究问题","@shop_answer")
        if shop.get("active"):add("查看合成研究结果（演示）","演示结果")
    add("暂缓/撤回","撤回");add("重新描述整个问题","重述");add("退出","退出")
    return out

class LocalOperator:
    """File exchange in a fresh local directory; human transfers each reply.
    No provider, credentials, background agent, or network transport.
    """
    def __init__(self,folder,timeout=180):
        self.folder=Path(folder)
        self.folder.mkdir(parents=True,exist_ok=False)
        self.timeout=timeout
    def __call__(self,request):
        ident=uuid4().hex
        req=self.folder/(ident+".request.json");res=self.folder/(ident+".response.json")
        part=req.with_suffix(".tmp")
        part.write_text(json.dumps({"mode":"CHAT_MODEL_MANUAL","prompt":R7_SYSTEM,"request":request},ensure_ascii=False,indent=2),encoding="utf8")
        part.replace(req)
        print("正在等待独立模型操作员理解（人工协作，不是自动推理）。",flush=True)
        until=time.monotonic()+self.timeout
        while time.monotonic()<until:
            if res.is_file():
                # Operator publishes via atomic rename. Decode checks task/revision/turn.
                if res.stat().st_size>131072:raise ValueError("invalid candidate text")
                return decode(request,res.read_text(encoding="utf8"))
            time.sleep(.15)
        (self.folder/(ident+".expired")).touch()
        raise TimeoutError("operator response timeout")

def operator(folder):
    folder=Path(folder)
    if not folder.is_dir():raise SystemExit("请先启动普通用户窗口，再指定该协作目录。")
    print("模型操作员窗口：仅合成案例。复制请求到当前 ChatGPT 会话，将实际候选原样粘贴。非自动模型。")
    while True:
        pending=[p for p in sorted(folder.glob("*.request.json"))
                 if not p.with_name(p.name.replace(".request.",".response.")).exists()
                 and not p.with_name(p.name.replace(".request.json",".expired")).exists()]
        if not pending:
            if input("暂无请求，回车刷新；输入退出结束：").strip()=="退出":break
            continue
        req=pending[0]
        obj=json.loads(req.read_text(encoding="utf8"))
        print(obj["prompt"]);print(json.dumps(obj["request"],ensure_ascii=False))
        raw=input("模型候选（一行JSON，退出结束）> ").strip()
        if raw=="退出":break
        res=req.with_name(req.name.replace(".request.",".response."))
        if req.with_name(req.name.replace(".request.json",".expired")).exists():
            print("该请求已超时，忽略旧回复。");continue
        tmp=res.with_suffix(".tmp")
        # Leave malformed replies for the engine to diagnose, never grant authority here.
        tmp.write_text(raw,encoding="utf8");tmp.replace(res)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--offline",action="store_true")
    ap.add_argument("--operator",type=Path)
    ap.add_argument("--operator-dir",type=Path)
    ap.add_argument("--timeout",type=int,default=180)
    ap.add_argument("--vertical-db",type=Path,help="R8 local synthetic research state database")
    ap.add_argument("--resume-task",help="恢复指定任务的待处理研究回传（仅本地合成实验）")
    a=ap.parse_args()
    if a.resume_task and not a.vertical_db:ap.error("--resume-task requires --vertical-db")
    if a.operator:return operator(a.operator)
    if a.offline:
        cb=None;print("保守规则模式：不具备开放语言理解。")
    else:
        folder=a.operator_dir or (Path(tempfile.gettempdir())/("intent-r7-"+uuid4().hex))
        cb=LocalOperator(folder,min(300,max(1,a.timeout)))
        print("当前为人工模型协作；仅使用合成文印案例。")
        print("模型操作员协作目录："+str(folder))
        print("另开操作员窗口，不需要用户填写JSON。")
    kwargs={}
    if a.vertical_db:
        from .vertical import assemble
        kwargs["session_factory"],kwargs["entry_factory"]=assemble(a.vertical_db,a.resume_task)
    try:d=Dialogue(enable_shopping=True,chat_model_understander=cb,**kwargs)
    except ValueError as exc:
        print("拒绝恢复："+str(exc));return 2
    if a.resume_task:print("正在恢复本地任务："+a.resume_task,flush=True)
    elif a.vertical_db:print("本地实验任务 ID："+d.session.context.task_id,flush=True)
    v=d.show()
    while True:
        print("\n"+user_view(v),flush=True)
        controls=menu(d,v)
        for i,(label,_) in enumerate(controls,1):print(f"{i}. {label}")
        try:raw=input("你（直接描述或选序号）> ").strip()
        except (EOFError,KeyboardInterrupt):break
        if raw=="退出":break
        current=d.show()
        if (current.get("research_feedback")!=v.get("research_feedback") or
            current.get("feedback_unavailable")!=v.get("feedback_unavailable") or
            current.get("route")!=v.get("route") or
            (current.get("shopping") or {}).get("active")!=(v.get("shopping") or {}).get("active")):
            v=current
            print("研究状态已变化，已刷新并暂停旧操作；请按最新提示选择。",flush=True)
            continue
        if raw.isdecimal():
            i=int(raw)
            if not 1<=i<=len(controls):
                print("请选择当前展示的序号，或直接描述。");continue
            raw=controls[i-1][1]
        if raw=="退出":break
        if raw=="@shop_answer":
            raw="购物答复 "+input("请回答上面的购物研究问题> ").strip()
        try:v=d.turn(raw)
        except (ValueError,PermissionError) as exc:
            print("未执行："+str(exc));v=d.show()
    print("本次试用结束。未进行交易。")

if __name__=="__main__":raise SystemExit(main())
