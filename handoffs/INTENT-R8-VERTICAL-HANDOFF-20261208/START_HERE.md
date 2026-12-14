# R8 执行入口

先读 [项目当前状态](../../CURRENT.md)、[项目规则](../../AGENTS.md)、[基线评估](BASELINE_REVIEW.md)、[合同](CONTRACT.md)、[验收计划](VALIDATION_PLAN.md) 与 [冻结清单](FREEZE.json)。本包只含两个 P0 和一个 P1，共同验收家庭文印。

在意图项目根目录用 Windows PowerShell 运行以下命令。第一条校验冻结件及 R7 基线，第二段复现原入口报错并显示两项投影缺失。

```powershell
$pack = 'handoffs/INTENT-R8-VERTICAL-HANDOFF-20261208'
& "$pack/VERIFY_FREEZE.ps1" -Start
$py = 'D:\SoftWare\Anaconda\workspace\.conda\envs\agent\python.exe'
& $py -B -X utf8 "$pack/evidence/baseline_projection_probe.py"
```

冻结件或 R7 基线不符时保留差异并核对。购物或支付参考件漂移单独记录，按合同继续彼此独立的工作。评估实现候选时可去掉 `-Start`，核对冻结文件和参考件。

1. 复跑基线上游测试，阅读购物和支付两个项目的 `CURRENT.md`。核查获准自动模型的实际调用条件，缺条件后继续其余任务。
2. 集中完成 P0-A、P0-B，再实现 P1。先跑一次完整主路径和失败路径，保留失败后按合同集中修复。购物仓只读，用其冻结源码在意图仓的隔离运行中验收。H109 引用可用时完成下游本地合成受理检查。
3. 逐项执行验收计划，统一交 `REPORT.md`、实际启动与复跑说明、原始证据及唯一 `CANDIDATE.sha256`。报告列出每项状态、实际覆盖、失败、变更路径、调用或交易次数、费用与剩余条件。历史冻结件和基线证据保留，新证据放入新的子目录。
4. 冻结候选后交 Evaluator 做陌生会话和跨进程复核。工作保持本地。
