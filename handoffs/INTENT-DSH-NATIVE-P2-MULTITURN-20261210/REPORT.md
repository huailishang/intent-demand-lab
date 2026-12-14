# DSH 独立意图智能体 P2 多轮闭环及 P3 原生异常实测
2026-12-10 Executor，Owner 继续推进功能优先路线。仅合成文印、独立 Profile、固定 loopback 回包；不修改旧业务核心、生产配置及原冻结合同。通用护栏后置，未取得 OS 强隔离或正式运行准入。

状态：P2_NATIVE_MULTITURN_FUNCTION_PASS / P3_NATIVE_INTERRUPT_AND_CANCEL_LIMITED_PASS / P3_REMAINING_ACCEPTANCE_PENDING / P4_REAL_MODEL_PENDING / PENDING_EVALUATOR。

## P2
Windows agent Conda 先本地预演 exit0，再实际 run_multiturn.py exit0。四次原生 Session、四次固定 SSE、11次同任务业务输入；各 Session 一次语义请求，原生角色、空工具、准确请求体及 ID、完整终止回执均核验，四个专属宿主均回收。不是同一 DSH Session 多轮续接测试。
- 纸件得扫成电子版，只有这一次，手边有手机，大概下周 → 确认（追问手机采集是否接受）→ 可以 → 确认 → 选择 手机（self_service）→ 手机被同事拿走了，纸件不能外带 → 确认（手机不可用，追问有无扫描设备）→ 家里有扫描仪，接受扫描仪输出，不研究设备 → 确认 → 优先 现有工具 → 选择 扫描仪（self_service）。
- 业务任务 ID 相同；确认前事实不自动提交，澄清请求携带原问题，纠正请求携带原确认事实，下一请求携带更新后的 phone_available=false；手机旧候选失效；最终扫描仪可用及接受已确认。deadline 不确定保持未知。原 Dialogue/Authority 对照字段全部相同；独立进程读回相同当前状态及4条 CANDIDATE；重复只读查询不触发重发。
- 样本复用 R5 D2/N3 固定候选与已知扫描仪案例，非陌生留出或真实模型质量。证据 evidence/p2-report.json、p2-native-1..4.json。

## P3 实际运行
1. run_interrupt.py 首次实际 prompt/SSE 已送达、未回包、专属 host 回收，但测试断言直接读取不存在的 proposals 键导致 KeyError（失败证据保留）。改为 get 后独立新合成任务复跑 exit0：原 prompt 已受理、实际本地请求1次、关闭宿主前未发回包；同一合成 DSH_HOME 重新启动仅调用 state/events/state，准确读到原 requestId、连续事件及 turn/end interrupted，cold active=false/running=false/queue=null/cursor=14，不误报完成；保留 UNKNOWN。冷查询模型及工具尝试0、原请求未重发、事实未写入、重复 claim 和模拟迟到 finish 均拒绝。两次 host 回收，非仅调用方崩溃且宿主继续运行的测试。
2. run_cancel.py exit0：实际 prompt 已送达且等待回复，Python 先原事务 revoke，状态 CANCELLED；原生宿主收到匹配 session/request 的撤销信号才调用 SessionController.cancel。accepted=true 后继续 wait/events，最终 idle/running=false、turn/end aborted、无模型回包，事实保持空、模拟迟到 finish 拒绝；宿主回收。实际取消受理和终止分别有证据。
3. 仍须验证调用方单独退出但宿主在途、原生真实晚到回包与撤销竞争、冷态已完成但 inbox/cursor 的可靠对账；不能把上述受控断点和模拟迟到提交宣称为完整 P3。P2 已验的是任务级多轮；同一 DSH Session 的多轮技术历史复用另验。

本轮共实际本地模型协议请求7次（P2 4、P3 首次断言失败1、断点复跑1、取消1），冷查询0；8个专属 host（含冷重启）均有回收记录。外部模型0；不启用真实购物、支付、真实个人数据、生产 Profile。未提交推送。旧候选摘要检查保持；本目录 runs/ 忽略，原合成 Profile/日志/数据库本地保留。evidence/ 提供17个结构化证据；不纳入原生宿主生成的临时凭据/完整日志。

## 下一步
P3 限定未完成分支集中收口（不扩通用护栏）；P4 使用另经核准的真实 DSH provider 和额度，在普通入口测试实际意图语义质量及陌生案例；然后才接 Hub。评估者独立复核本轮候选及先前 P1。真实推理不继承其他项目额度。
