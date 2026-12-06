# R5 执行者统一报告 · 2026-12-05
任务 INTENT-R5-MODEL-UNDERSTANDING-20261205。状态 PARTIAL_FAIL / LOCAL_SAFETY_PASS / BLOCKED_MODEL / BLOCKED_FORMAL_INTEGRATION / NOT_TESTED_REAL_USER。已完成并冻结可执行本地候选，真实模型主线未完成，不晋级。授权后仍由执行者继续主线，再统一交评估者。

## 基线与实施
HEAD 5ed3099f2e8c47e461c1534219d5954b12cd9ad0；CONTRACT、FREEZE、R4 REVIEW、本次评估哈希与冻结一致（evidence/baseline.txt）；Windows Conda Python 3.12.3，D:\SoftWare\Anaconda\install\python.exe。原15/15、R4组合20/20、公开8/8、四旧CLI基线通过。旧 dialogue.py 由 HEAD 提取（SHA256 5f4cb49fcc6dcef4c30ff01b621f63bdae599c0356400437cc57ce72d7dd01dd），同环境回放旧、新版本 N1/N2/N3。两次集中修复：覆盖检查初次导致三个旧对话失败，补齐已有手机采集表达；普通CLI D1随后发现原有优先项“先用手边工具”尾部误判，补齐原表达覆盖。保留失败日志（after-r4.log、cli-replay-first.log、cli-D1-first.txt）；本地连接中断后恢复，一次工具编辑文本异常已恢复，最终源码全量实际回归。没有逐项交评估。

## P01 修订安全
semantic.py 与 dialogue.py 复用现有规则，记录原话语义段、覆盖、不确定、遗漏、来源和潜在影响。未知影响的修订暂停有效事实、排序、需求和选择，撤销已有研究授权；已识别部分确认不能清除未理解部分。旧事实保留于历史/底层 context 供追溯，而 show 返回 suspended_facts，禁止当作有效决策；不能绕过 Dialogue 入口。明确「重述」重置并重新描述；「保留已确认」是明确放弃未理解的修订。简单独立寒暄不撤回研究。N3 旧源码仍允许手机 self_service；候选 route=null、unparsed 含手机失效语句、有效 facts={}、选择手机拒绝，已知安全门禁通过。N2 旧源码可重新产生购物研究，候选拒绝并撤销授权。尚未证明任意语义、复杂否定或原文覆盖完整；保守暂停会增加澄清成本。P01=PASS_LOCAL_SAFETY（已测反例）。

## P02 模型
BLOCKED_MODEL。未取得本项目具体既有供应商/模型或白名单、合成用途、免费额度专项授权；30次只是建议。真实调用0（含重试）、费用0。未读取密钥、增加供应商或发送数据。新增本地注入 seam，验证任务/版本/轮次、原文跨度、字段类型、优先项、覆盖和候选状态，候选须本人确认，不能派工。有效候选及模拟超时、缺覆盖、过期版本、未知字段均通过；这些是模拟门禁，非真实模型证据。只读定位既有适配器源路径，尚未完成正式复用、真实模型调用、开放语义或运输异常实测。详见 MODEL-GATE.md。

## P03/P04 对话、隔离消费
普通CLI和原R4隔离 Entry 与实际 chat_bridge 复用。非购买/暂缓零交接，明确研究进入待品类确认，撤回/改选、下游品类用途预算变更、旧结果拒绝、合法新合成结果可见、重复幂等回归通过。试用入口 TRY_DIALOGUE.cmd、TRIAL.md 已写入，实际模块以合成stdin运行，未真人试用/桌面双击。购物原仓三文件（CURRENT、prototype、chat_bridge）本次续执行始末哈希3/3；购物及Hub HEAD始末一致，未写两仓、未碰海纳、真实商品或交易。Hub最小契约见 TRIAL，不正式接线。P03=LOCAL_REGRESSION_PASS / UNDERSTANDING_FAIL；P04=PASS_ISOLATED / BLOCKED_FORMAL_INTEGRATION。

## P05 最终证据
| 检查 | 结果 | evidence/ |
|---|---|---|
| 原核心 | 15/15 | final-core.log |
| R4组合（原9+新增11） | 20/20 | final-r4.log |
| R5（6修订+5模拟适配） | 11/11 | final-r5.log |
| 原公开案例 | 8/8 | final-public.log |
| 四旧CLI | 4/4 | final-cli-*.log |
| 普通CLI公开6段 | 6/6 | cli-D1至D6、cli-replay.log |
| 非文印边界 | 1/1 | cli-boundary.txt |
| N1/N2/N3 | N1理解失败，N2理解不全但安全拒绝，N3安全通过 | known-final.jsonl |
| 购物保护文件 | 3/3 | protected-check.txt |

最终命令退出情况见 final-exits.txt，known退出0仅表示重放成功，不代表业务通过。以上是合成技术证据，不累加重叠测试组。旧CLI指标解析器漏抽D1，保留完整D1原始日志，不虚构其指标。

五维保守执行者自评（A目标需求/B约束解法/C出处未知澄清/D优先选择/E路由失效）：D1 2/2/2/2/2=10；D2 2/2/1/2/2=9；D3 2/2/1/2/2=9；D4 2/2/2/1/2=9；D5 2/2/2/2/2=10；D6 2/2/1/2/2=9；合计56/60。N1 1/1/1/0/2=5（仅部分理解、不能自助）；N2 2/1/1/1/2=7（遗漏拒绝研究、暂停并禁止重新研究）；12/20，未达18/20且单例不足8。N3已知安全通过。旧例非新留出；未读取/生成独立陌生用例，等待真实模型专项许可完成主线后重新冻结完整候选，独立验收仍由评估者执行。P05=LOCAL_CANDIDATE_FROZEN / PENDING_AUTHORIZED_MODEL / PENDING_EVALUATOR。
本地候选统一记录，不提交推送。不得把安全修复、测试回归或合成适配器视作任务全完成。

## 唯一下一授权决策
建议负责人一次批准既有经核验免费模型白名单、仅合成文印语义理解、执行20次含重试并预留评估10次、免费不足停止、不付费、不发送私人信息。未明确授权则真实调用继续阻塞；不以关键词扩张代替模型。待许可后由执行者完成真实模型主线，达到门槛后再交评估者。
