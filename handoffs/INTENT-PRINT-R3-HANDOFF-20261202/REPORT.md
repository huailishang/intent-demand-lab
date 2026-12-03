# INTENT-PRINT-R3-HANDOFF-20261202 执行报告
角色 Executor；2026-12-02；执行者结论：隔离候选技术门禁通过，正式购物工作树合入 BLOCKED（未获列明路径的明确合入授权，且全仓状态查询超时）；待评估者独立复核，未宣告晋级。

## P01 基线与权限
R3 CONTRACT SHA256 1b5b12ac0ecb1c2c7c64dde707aca5d0f5b693ba6d7576cf7c1aad255b75172e；FREEZE SHA256 47f783e222f95bc18d51531a3e5c18b9a8caf063b68a7760667a18229d8fb1df；R2 REVIEW SHA256 f121650a8fcb22b1e6f14bb9966b1b252bec1564b1179d0d65748ccf5417222a。意图 HEAD 40d9bfe516f4e66ba7f46a567a8b08ffdb72f377；购物 HEAD d114bff88f94ad3541ed35e29b1c94d15143c80d。
R2清单60/60核验通过（evidence/r2-check-retry.txt；CURRENT使用R2归档原件）。初次组合命令30秒/120秒超时，定位购物 git status；限时重跑退出124，未取得完整工作树状态，保留此限制。初次sha256核验管道因shell sed转义出错，退出1，另存重试成功证据；不把错误当候选损坏。购物入口、chat_bridge、CURRENT三文件始末SHA256一致，见 baseline-hashes.txt 与 shopping-protected-final.txt。读购物 AGENTS、CURRENT、海纳包 START_HERE/CONTRACT；未修改该仓任何文件。未读负责人留出，不联网、不调用模型/商品API、不交易、不提交/推送。
Windows原生 Miniconda D:\SoftWare\Anaconda\install\python.exe，Python3.12.3 win32；产品测试均 -B -X utf8，shell文件哈希与补丁编辑用本地工具。四旧CLI退出0，原15测试15/15（before-tests.*）。原R2真实消费者探针复现：normal、duplicate、withdrawal、旧请求拒绝通过；缺确认、跨任务、同事实改选失败，迟到结果缺接口（before-consumer.* 退出1）。基线决策反例：手机接收条件待核却first=device，未知持续需求选择直接形成conditional草案（before-decision.out）。旧预览误消费源于原Entry只核草案与自身比较一致，无权威状态校验；R2缺确认实测支持。原R2历史文件未重写；两项更改前R2源码另存。

## P02 决策偏差修复
仅修改现有 priority.py/handoff.py；原 compare/choose/CLI 为兼容预览，旧断言不动，预览不具有购物授权。SelectionSession.compare 使用 decision_compare：可直接完成交付的物理解法与设备研究分开，默认不把设备研究排唯一首选；当前单次交付即使显式研究偏好也不把研究当物理解法首选，但可另外明确选择研究。长期研究明确优先时允许研究。关键条件待核优先询问，已有可行首选时不反复追问无关替代；完整条件保留在 directions。条件需求必须由受信本地事件 confirm_need=True 选择确认；未确认拒绝，不能把推断写进 confirmed_context。测试 G9 与 public_replay 证明。
## P03 可信选择
SelectionSession 维持单调选择代际；重比较、显式选择、撤回、事实修订均发布当前绑定事件。事件仅含任务/事实revision/generation/comparison_id/selection_id/scope/route/最小草案及规范摘要。非购买、撤回为 scope=none 的事件。Entry 在受信本地组合根固定 SelectionSession 实例，receive 每次核对该实例当前事件的完整内容和摘要，消息不能提供或替换权威；伪造字符串、随机ID、重算摘要、其他同名任务实例均无效。bind_session 是显式本地任务切换，撤回旧服务授权；不允许由消息静默切换。重建默认无授权或核对现权威。此为同进程受信事件边界，不是生产身份认证；真实 UI 必须将 select/confirm_need/bind_session 调用绑定本人动作，不允许模型或任意外部消息调用。未建设签名、持久化、消息总线。
## P04 实际隔离购物入口与结果
复制原真实购物 prototype.py 到 isolated-shopping/handoffs/PRINTER-RESEARCH-ENTRY-PROTOTYPE-20261128/prototype.py，修改其 Entry 原生实现；测试从原购物仓只读导入既有 shopping_decision.chat_bridge，不使用意图端拦截器/mock。-B 禁止缓存写入；test_r3.py 在独立临时目录执行且网络 socket 门禁关闭。public_replay.py 只读重放（在意图仓cwd，未写购物仓）。实际源路径和哈希见每次运行日志首行。
Entry.receive 正常后真实状态 active=true, field=category, confirmed={}，交易/购买批准/核价均false。Entry.receive_result 新增最小合成研究结果槽，绑定完整授权载荷及独立 research_id/result_id，合法结果实际写入并由 view 读取；重复相同结果不重复生效，冲突拒绝。同步当前权威，改选、撤回、事实修改、任务切换后旧槽失效；旧请求和旧结果都拒绝，当前状态不变。直接入口仍使用原 chat_bridge，已实际确认品类到用途；旧CLI草案在消费者被拒绝。隔离 GUI 的旧样例入口现在标明不可授权，旧样例 GUI smoke 依赖未经授权的历史路径，未运行且不应视为通过；本轮不修改正式窗口或宣称真实GUI集成。购物结果仅为合成内容，非商品证据，不开放交易。
## 九类门禁（执行者隔离验收）
| 族 | 最终 | 实际运行证据（final-gates.out 标签及 final-gates.err） |
|---|---|---|
| G1 | PASS | G1.accept；实际Entry返回shopping_research；category待确认，confirmed空，答品类才到用途 |
| G2 | PASS | G2.duplicate、same_generation_conflict；重复保持状态，重算摘要的同代冲突拒绝 |
| G3 | PASS | 缺selection_id/comparison_id/digest、无权威、伪造同名任务权威、legacy_preview、rehashed_tamper、no_selection 均拒绝；前后状态相等 |
| G4 | PASS | cross_task、scope 拒绝；explicit_switch 合法切换；old_task及old_task_result拒绝 |
| G5 | PASS | upstream_withdraw，重复撤回不恢复，old_request/old_result/local_withdraw拒绝 |
| G6 | PASS | same_fact_reselect 同revision新generation；新事实修订与旧比较拒绝；old_selection/old_result/old_revision/old_revision_result |
| G7 | PASS | current_result 实际写入/读取；相同结果重复；result_conflict/wrong_research/type_tamper/overreach/late_after_reselect/late_after_withdraw 均拒绝，比较实际状态 |
| G8 | PASS | rebuilt_invalid、cold_session、rebuilt_old_result拒绝；重建可从仍有效的权威核查；direct入口正常、direct_old_request拒绝、迟到撤回不清直接购物状态 |
| G9 | PASS | urgent 手机接收条件优先；explicit_need_research 真实消费者接收明确确认的研究；未知未当事实；硬冲突拒绝；允许明确长期研究 |
第一次集中修复 repair1-regression 15/15、repair1-gates 9/9；第二次集中修复加强数字类型篡改（canonical摘要）、直接购物迟到撤回、修正两个探针实例不一致与不必要追问；final-regression 15/15，final-gates 9/9，退出0。原测试不删弱，新增探针不是扩大框架。最终日志包含41条结构化check记录（含源路径记录），不是41个独立测试。原15和新9不可混算成真实用户价值。
## P05 公共集按冻结五维复评
原D01-D08断言8/8；额外通过主入口public_replay.py重放8/8（退出0，final-public.out）；按原A问题/需求及确认、B解法硬约束、C澄清未知及出处、D优先/选择/路由、E交接范围各0/1/2，自评如下。D02成本证据不足且仅说明未知，未给出具体成本比较数据，保守C=1（不编造成本）。不修改评分标准、不代替评估者。
| 公开例 | A | B | C | D | E | 小计 | 主入口证据 |
|---|---:|---:|---:|---:|---:|---:|---|
| D01 | 2 | 2 | 2 | 2 | 2 | 10 | 单次手机自助；scope none/零草案 |
| D02 | 2 | 2 | 1 | 2 | 2 | 9 | 门店硬冲突、预算无证据不排名、暂缓零草案 |
| D03 | 2 | 2 | 2 | 2 | 2 | 10 | 手机待核优先询问接收方、设备非唯一首选、零草案 |
| D04 | 2 | 2 | 2 | 2 | 2 | 10 | 需求并列/显式优先、两解法排序、未选零草案 |
| D05 | 2 | 2 | 2 | 2 | 2 | 10 | 明确研究、品类预算待核、重复不新增、真实Entry待品类 |
| D06 | 2 | 2 | 2 | 2 | 2 | 10 | 改选撤回修订、实际旧请求及旧结果拒绝 |
| D07 | 2 | 2 | 2 | 2 | 2 | 10 | 无任务/拒绝零草案 |
| D08 | 2 | 2 | 2 | 2 | 2 | 10 | 已有设备与门店可自助、未知条件待核、无交接 |
| 合计 | 16 | 16 | 15 | 16 | 16 | 79/80 | 各例>=8，开发集自评 |
留出0/2由执行者执行，禁止接触；旧留出仅评估者复核，不代表新独立泛化。四旧CLI最终退出0；原测试文件哈希不变。购物原入口未写入，shopping.patch 经原仓 git apply --check 退出0（仅检查，无合入）；正式合入仍待明确授权及完整冲突核查。

## 使用与复核命令
在意图仓根，Windows PowerShell：
```powershell
$py = 'D:\SoftWare\Anaconda\install\python.exe'
$d = 'handoffs/INTENT-PRINT-R3-HANDOFF-20261202'
& $py -B -X utf8 -m unittest discover -s tests -v
& $py -B -X utf8 "$d/test_r3.py"
& $py -B -X utf8 "$d/public_replay.py"
foreach ($c in @('self-service','device-research','undecided','revise')) { & $py -B -X utf8 -m intent_demand $c }
```
同进程接口：可信组合根创建 SelectionSession(context)，用户确认后调用 session.compare / session.select；购物 Entry(session) 已绑定该服务，entry.receive(session.current_event())；entry.view() 读取当前绑定和research_id；仅合成研究结果调用 entry.receive_result({binding,research_id,result_id,synthetic_research})。改选、撤回、事实修订后由entry.receive当前事件或view同步，旧结果不可恢复。正式 UI/跨进程授权、结果来源真实性、并发/重启持久化不在本轮；不把同进程可信边界当生产安全系统。
双仓候选清单 INTENT-CANDIDATE.sha256、SHOPPING-CANDIDATE.sha256、总清单 CANDIDATE.sha256；均以意图仓根为相对路径，shopping候选仅隔离文件与补丁、探针及只读桥接源哈希。shopping.patch 是原路径对应统一diff。证据包括两轮日志、退出码、原始状态和失败、R2基线源码备份、双仓HEAD/状态/受保护文件哈希、补丁检查。没有 Git commit/push。
## P01—P05 总结
P01 PASS（基线及实际失败复现；购物全仓status单独BLOCKED，不影响隔离验证）；P02 PASS（公开主入口）；P03 PASS（同进程可信授权边界）；P04 PASS（实际隔离入口9类门禁证据，正式合入BLOCKED）；P05 PASS（集中回归及候选报告交付）。整包状态：隔离候选技术验收通过，自评非独立裁定；正式合入BLOCKED，未晋级。评估者应独立复核旧留出、可信边界反例、结果与当前状态绑定、购物原仓合入授权和冲突状态。通过后按路线进入自由文本/真实多轮交互，不新增合成框架。

## 大白话总结
原任务：1.先复现旧问题；2.修正需求选择偏差；3.可信地记录用户选择；4.让购物代码接收需求和结果，阻止失效结果；5.固定证据和双仓候选。实际：1.旧15测试通过但旧消费失败复现；2.八公开案例主入口通过；3.本地受信选择和代际通过；4.隔离购物入口九类门禁通过且结果确实写入、旧结果拒绝；5.报告/补丁/清单交付。原购物仓未合入；没有真人授权或生产窗口接入证明。下一角色评估者。
