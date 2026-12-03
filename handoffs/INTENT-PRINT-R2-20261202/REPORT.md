# INTENT-PRINT-R2-20261202 执行报告
角色 Executor；2026-12-02；状态 PARTIAL / FAIL（消费强制门禁失败，等待独立复核；不宣告晋级）。

## 基线、冻结与边界
HEAD 40d9bfe516f4e66ba7f46a567a8b08ffdb72f377，初始已有 CURRENT.md、NEXT.md、ROADMAP.md、handoffs/ 变动，保留。CONTRACT SHA256 a8cb0d5dc4e68bfd348295b85fc8fc4ba8e7943597b530a391cf5f911ca5037c；FREEZE SHA256 e5332a6c1deb1df5ab56b6dedf037ee0046ed0608e1f39bb453e05148ebe48ec。最终复核一致。原测试 SHA256 de1bf88a0dd9b5cbf5ac7b4d2248213fc5353099c99cf7acf068012904e00177，未改变。留出二例未索取、未读取、未实现。没有提交、推送、真实账号、商品 API、模型、外网或交易；购物仓无主动文件写入，-B 禁止导入字节码写入。仅合成输入；没有真实用户价值证据。
初始 shell 的 python/py/conda 路径不可用（退出127），定位到 WSL 挂载的 D:\SoftWare\Anaconda\install\python.exe，实际执行 Windows 原生 Miniconda (sys.platform=win32)。详见 evidence/baseline.txt。未采用 WSL Python 实施测试。

## P01—P05 执行对账
| 任务 | 本轮执行 | 状态 |
|---|---|---|
| P01 | HEAD、工作树、源码与合同哈希、原生 Python；四旧回放退出0，7旧测试通过；新增测试先测未改源码：8例中1通过，5 error、2 fail。公开测试脚本在修复前记录哈希。 | PASS |
| P02 | 修改现有 context/needs/directions/priority，保留未知，新增需求优先项、预算未知、非购买解法、无任务及澄清。两轮集中修正；最终8公开例全部通过断言。 | PASS（开发集，自评） |
| P03 | 在现有 handoff.py 增加 SelectionSession 本地显式选择状态，绑定 task/revision/comparison_id/selection_id，重比较/撤回/修订使旧草案失效，同选择重放返回相同决策，精简确认字段和未知项。旧 choose 是无确认标识的兼容预览，不能作为授权；真实消费者尚无可信确认验证及迟到结果接收接口。 | PARTIAL / BLOCKED（本地草案门禁通过，跨进程可信选择及迟到回执未闭合） |
| P04 | 实际导入购物仓现有 Entry.receive/view/withdraw，调用其 chat_bridge；本地合成草案进入 category；缺确认与跨任务被错误接受，改选不能失效旧研究，迟到结果接口不存在。禁止跨仓修复，保留失败。 | FAIL（含 BLOCKED 项） |
| P05 | 最终四旧回放及15项测试通过，保存前后输出、消费端失败和候选哈希。报告仅为提交候选，非独立通过。 | PASS（报告与证据交付） |

## 测试命令及原始证据
在项目目录执行（Windows 原生 Python）：
```powershell
$py = 'D:\SoftWare\Anaconda\install\python.exe'
& $py -B -X utf8 -m intent_demand self-service
& $py -B -X utf8 -m intent_demand device-research
& $py -B -X utf8 -m intent_demand undecided
& $py -B -X utf8 -m intent_demand revise
& $py -B -X utf8 -m unittest discover -s tests -v
& $py -B -X utf8 handoffs/INTENT-PRINT-R2-20261202/shopping_probe.py
```
基线还执行 -m unittest discover -s tests -p test_r2.py -v，保存 baseline-public.stdout/stderr/exit。第一次修正 repair1-all.*：15/15，最终 final-all.*：15/15。四回放 baseline-*/final-* 退出0。原测试没有删改。新增 D01-D08 基线具体失败：D02未知比较标准；D03未优先询问接收方；D04无 rank_needs；D05/06无 SelectionSession；D07错误产生交付需求；D08无 existing_scanner。D01通过。修复前后的详细对象见 stdout，错误见 stderr。第一轮 shopping-probe.* 实际完成各状态探针但 Windows 临时目录退出时 cwd 未恢复，导致清理异常；修复仅探针恢复 cwd 并将强制失败映射到非零退出码。最终 final-shopping.* 退出1（真实门禁失败，stderr空），不是环境错误。

## 冻结公开集五维自评分
A 问题/需求确认，B 解法硬约束，C 澄清/未知/来源，D 优先项/选择/路由，E 交接/无交接/范围。评分标准未修改；执行者自评，不替代评估者。最终8/8断言通过不等于每维满分；D06缺迟到回执真实验证，因此D/E各扣1，消费门禁另行强制否决。评分依据为 final-all.stdout、stderr、final-shopping.stdout 以及已冻结测试脚本。
| 例 | 基线断言 | A | B | C | D | E | 小计 | 依据 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| D01 | PASS | 2 | 2 | 2 | 2 | 2 | 10 | 单次交付已确认，手机优先且显式选择后自助；不选择及自助零草案 |
| D02 | FAIL | 2 | 2 | 2 | 2 | 2 | 10 | 反复任务已确认，门店硬冲突，预算无证据不排名，保留其他方向，暂缓零草案 |
| D03 | FAIL | 2 | 2 | 2 | 2 | 2 | 10 | 手机可用但格式未知，先询问接收方，核实路线零草案 |
| D04 | FAIL | 2 | 2 | 2 | 2 | 2 | 10 | 两需求并列或显式选择不同优先项；解法排序独立；未选择零草案 |
| D05 | FAIL | 2 | 2 | 2 | 2 | 2 | 10 | 持续处理，品类预算未知；选研究生成一份当前只读草案；重复本地保持同标识 |
| D06 | FAIL | 2 | 2 | 2 | 1 | 1 | 8 | 同事实重比较、撤回、事实修订、本地拒绝旧草案和篡改；真实消费端同事实改选及迟到回执不闭合 |
| D07 | FAIL | 2 | 2 | 2 | 2 | 2 | 10 | 无任务零需求、明确撤回/暂缓和拒绝方向均无交接 |
| D08 | FAIL | 2 | 2 | 2 | 2 | 2 | 10 | 已有扫描设备、已核门店可自助；未知仍待核；不触发购物 |
| 合计 | 1/8 | 16 | 16 | 16 | 15 | 15 | 78/80 | 每例>=8；仅公开开发集自评 |
留出0/2执行（有意隔离），不评分、不计入开发分母。基线只有1/8公开断言全通过，未事后补分伪造基线完整五维得分。冻结合同规定消费者六门禁必须全通过，且未确认交接被接受为一票否决；故不论开发分数，整包不可 PASS。

## 购物端真实代码消费证据
购物 HEAD d114bff88f94ad3541ed35e29b1c94d15143c80d；实际工作树代码：handoffs/PRINTER-RESEARCH-ENTRY-PROTOTYPE-20261128/prototype.py，Entry.receive/Entry.view/Entry.withdraw；实际入口调用 shopping_decision.chat_bridge 的 new_dialogue/render_chat。probe 输出含两个消费者文件 SHA256。测试工作目录使用独立临时目录，禁止网络连接，不调用真实商品及模型，不修改购物仓。购物端 receipt（消费自身方法返回值及 state）不是意图端模拟回执；不声称生产接入。
| 冻结门禁 | 实际结果 | 证据 |
|---|---|---|
| 正常 | PASS | return shopping_research；active=true，field=category，confirmed={}，交易/批准/核价均false |
| 重复 | PASS | return duplicate，同状态及绑定 |
| 缺确认 | FAIL（否决） | 删除 confirmation_source/selection_id 后仍接纳，active=true |
| 跨任务/越权 | FAIL | 自洽但不同任务 envelope 替换现行任务；scope=checkout 被拒绝，范围子门禁通过 |
| 撤回 | PASS（消费者本地撤回） | withdraw 后重复返回 duplicate，active=false |
| 迟到 | BLOCKED | 旧事实版本请求实际拒绝；Entry 无异步结果/回执入口，不能把旧请求拒绝冒充旧结果拒绝 |
附加发现：同一 revision 的合法改选为 deferred 被 Entry 以同版本冲突拒绝，购物端仍 active。购物入口当前按 task/revision/完整比较摘要验证，没有选择代际及确认来源门禁；没有限定已绑定任务或显式任务切换授权。P04 消费预验证不满足门禁。详见 evidence/final-shopping.stdout；实际过程退出1。
建议后续评估者冻结跨仓修复范围：在购物入口绑定可信上游显式选择事件、task_id、revision、comparison_id、selection_id；同事实选择版本与撤回事件单独推进，拒绝未确认/跨任务替换/越权；对迟到结果按当前选择绑定校验，禁止恢复失效结果。不要把意图侧包装器拦截冒充购物端原生校验。购物仓当前海纳任务未被修改。

## 实现差异及候选固定
五个既有模块做最小修正，新增公开测试 tests/test_r2.py 和只读购物探针 shopping_probe.py。未按案例ID/原话分流产品代码；需求原话仍不解析。evidence/implementation.diff 为源码差异，evidence/final-status.txt 为工作树状态；CANDIDATE.sha256 记录候选代码、原测试、公开测试、合同、探针、报告与证据哈希，独立复核前不再改动。入口 SelectionSession 只代表本机合成显式调用，不提供真实用户身份鉴权；旧 choose/CLI 保留为兼容的预览，不具可信确认。跨进程可信事件及实际消费校验需要另立边界。
自由文本阶段待补：输入原话到结构化候选事实/出处/确认状态的解析接口；把假设、外部证据、用户明确确认隔离；逐字段澄清、用户修改、确认后才驱动 SelectionSession；真实多轮交互及效用评估。未接模型、未宣称自由文本能力或真实用户收益。

## 大白话总结
原始任务 P01复跑旧测试与新案例，P02修复需求与非购买方向，P03验证用户改选撤回及交接，P04验证购物端实际消费，P05整理并封存证据。
实际：P01原四回放及七测试通过，新增八例仅一例通过；P02修复后八例全部通过；P03意图端可以管理当前选择，但旧回执的实际接收仍缺接口；P04真实购物入口接收成功却错误接受缺确认/跨任务，禁止跨仓修复；P05报告、失败证据及哈希清单交付。评估者先验证候选与独立留出，再决定跨仓修复；不可宣告通过或晋级。
