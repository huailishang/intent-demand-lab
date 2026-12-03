"""Replay the actual ordinary CLI via stdin; synthetic inputs only."""
from pathlib import Path
import json
import subprocess
import sys
import re

base=Path(__file__).resolve().parent
repo=base.parents[1]
cases=[
("D1",["今天要交电子文件，两页，只有这一次，手边有手机，对方接受手机扫描，先用手边工具","确认","选择 手机"],["当前分流：自助解决"],0),
("D2",["纸件得扫成电子版，只有这一次，手边有手机，大概下周","确认","可以","确认","选择 手机"],["接收方接受手机采集","待核/未理解：交付时间","当前分流：自助解决"],0),
("D3",["每周都要扫描，纸件不能外带，不需要交电子文件，预算800元，优先研究设备","确认","选择 研究设备","购物答复 打印机","演示结果"],["当前分流：只读购物研究","主要用来做什么","演示结果：accepted"],0),
("D4",["这次交电子文件，以后常扫描，手边有手机，老师接受手机采集","确认","需求 并列","需求 本次","优先 本批","选择 手机"],["这次交出合格的电子文件","在家持续处理纸质材料","当前分流：自助解决"],0),
("D5",["每月都要扫描，交电子文件，手边有手机，对方接受手机采集","确认","需求 长期","优先 长期研究","选择 研究设备","暂存演示结果","都不要","送达旧演示结果","需求 本次","优先 现有工具","选择 手机"],["当前分流：暂缓或撤回","未执行：无当前研究授权","当前分流：自助解决"],1),
("D6",["每月得扫描，不需要交电子文件","确认","优先 长期研究","选择 研究设备","购物答复 打印机","购物答复 家用打印学习资料","更正预算 1000","暂存演示结果","演示结果","更正预算 500","送达旧演示结果","演示结果","换品类 扫描仪","演示结果"],["当前分流：只读购物研究","演示结果：accepted","未执行：结果不绑定当前研究","扫描仪"],1),
("boundary",["最近准备学习嵌入式开发，但下班时间不固定","优先把基础知识学清楚"],["本人提出的优先候选","目前完整离线决策只支持纸件数字化"],0),
]
summary=[]
for name,turns,expected,errors in cases:
    cmd=[sys.executable,"-B","-X","utf8","-m","intent_demand.dialogue","--isolated-shopping"]
    p=subprocess.run(cmd,cwd=repo,input="\n".join(turns+["退出"])+"\n",encoding="utf-8",
                     capture_output=True,timeout=60)
    content="COMMAND: "+repr(cmd)+"\nINPUT (synthetic):\n"+"\n".join(turns+["退出"])+"\nEXIT: "+str(p.returncode)+"\nSTDOUT:\n"+p.stdout+"\nSTDERR:\n"+p.stderr
    (base/"evidence"/("cli-"+name+".txt")).write_text(content,encoding="utf-8")
    missing=[x for x in expected if x not in p.stdout]
    count=p.stdout.count("未执行：")
    passed=p.returncode==0 and not missing and count==errors
    summary.append(dict(case=name,turns=len(turns),exit=p.returncode,expected_refusals=errors,actual_refusals=count,missing=missing,pass_=passed))
    print(summary[-1])
metrics=[]
for line in (base/"evidence/repair2-r4.log").read_text(encoding="utf8").splitlines():
    if '"turn": "metrics"' not in line:continue
    try:
        o=json.loads(line[line.index('{"case":'):])
        if o["case"].startswith("D"):
            metrics.append({"case":o["case"],"clarifications":o["clarifications"],"corrections":o["corrections"],"route_at_metrics":o["state"].get("route")})
    except (ValueError,KeyError):continue
(base/"evidence/cli-summary.json").write_text(json.dumps({"cli":summary,"turn_api_metrics":metrics},ensure_ascii=False,indent=2),encoding="utf8")
print("metrics:",metrics)
sys.exit(not all(row["pass_"] for row in summary))
