# 意图理解与需求生成实验室

先和用户弄清要解决的问题，再比较解法。用户明确选择研究购买时，本项目生成一份只读研究的交接草案，由购物决策智能体后续接收。用户也可以选择用手边工具、核实服务条件或暂缓。

先读 [CURRENT](CURRENT.md)。首版为家庭文印离线原型，输入是脚本预设的用户原话、已确认上下文和选择。它验证模块和交接形状，自由文本理解、真实用户价值及购物接线仍需验证。

## 模块

| 模块 | 负责什么 | 本地实现 |
|---|---|---|
| 意图与上下文 | 记录原话、当前任务、本人已说明的条件、未知和修订 | [context.py](intent_demand/context.py) |
| 需求生成 | 把问题展开成候选结果与验证方法，由本人选这次先解决什么 | [needs.py](intent_demand/needs.py) |
| 解法生成 | 列出用手机、核门店和研究在家设备等方向，说明前提、冲突和待查项 | [directions.py](intent_demand/directions.py) |
| 个人取舍 | 对本人选定的需求采用本人声明的优先标准安排下一步。允许并列，保留条件式方向 | [priority.py](intent_demand/priority.py) |
| 选择与交接 | 校验选择引用的是当前比较。输出自助、核条件、暂缓或购物研究草案 | [handoff.py](intent_demand/handoff.py) |

曾鸣《智能》第三章 C3-02 支持从模糊表达理解意图与任务，C3-03 讨论和用户共同形成需求，C3-04 讨论优先处理哪个需求以及依照谁的价值标准。解法候选、排序规则和交接约定是本项目据此提出的实现假设。案例尚不足以证明作者的供需生成愿景或独立商业价值。[商业认知库原文整理](../commercial-opportunity-lab/prototypes/曾鸣-智能/02_论点论据示例.md) · [详细架构与走读](../shopping-decision-agent/docs/10_任务意图与需求确认.md)

## 本地回放

在项目目录用 Python 3.10 或更新版本执行。仅用标准库。

```powershell
python -X utf8 -m intent_demand self-service
python -X utf8 -m intent_demand device-research
python -X utf8 -m intent_demand undecided
python -X utf8 -m intent_demand revise
python -X utf8 -m unittest discover -s tests -v
```

单独提到“想买打印机”不会把案例直接送入购物。明确选“研究在家使用的设备”后，输出任务版本、所选目标、本人陈述和待补项。此时品类仍可为空，需本人决定要研究打印机一体机还是其他设备。购物端后续负责品类确认、证据、商品事实和候选比较，并按权威平台核验动态信息。研究选择不承载交易授权。[购物项目当前入口](../shopping-decision-agent/CURRENT.md) · [企业 Agent 总控登记](../enterprise-agent-lab/docs/CURRENT.md)
