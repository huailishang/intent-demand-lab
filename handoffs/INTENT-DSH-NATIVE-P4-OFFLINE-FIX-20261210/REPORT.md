# P4 业务语义证据与逐项确认离线修复
2026-12-10 Executor。Owner 指示完成离线修复。仅独立合成文印候选、无真实模型额度调用。原 P0/P1–P4 历史候选、intent_demand 核心、生产配置不改；不引入新 runtime。

状态：OFFLINE_REPAIR_CANDIDATE_PASS / NATIVE_LOOPBACK_2_OF_2 / REAL_SEMANTIC_RETEST_PENDING / PENDING_EVALUATOR。

## 实现
- semantic_review.py：明确关键字段主体、含义与证据边界（设备可用、接收方认可、门店已核实、明确优先项等）。新 persona 复用上一版 C04 并增加语义说明；现有 decode、validate_model_units、validate_intent、validate_action 不降低标准。仅对四个易混字段增加保守证据资格检查；精确匹配当前澄清问题的明确短答可用。逐个原始 span 核查，拒绝无门店主体/服务证据、扫描设备可用当作接收方认可等情况。未知值保留待核；该检查不是完整语义推理器，也不能识别所有极性、复杂跨分句关系或隐含错误。
- review_pilot.py：ReviewedCandidate 复用原 Correlation、Authority、可信 receipt 绑定；在 CANDIDATE 前完成原 schema/意图/附加证据核查，错误返回 REJECTED，不应用事实。ReviewDialogue 复用原 Dialogue/CAS，逐项列编号、字段、值、原话与状态，核对命令绑定当前 task/event/清单摘要。裸“确认”、漏项、重复/额外编号、旧清单拒绝；全部逐项明确正确才原子提交；任何错/待核整批不提交且暂停比较，需重述/重试或明确保留既有事实。纯动作仍用原本人确认机制。逐项 review 当前仅候选交互入口，未切换原普通入口；清单保留在当前会话，未声称跨进程恢复待核清单。
- role-modelscope-offline-fixed.patch.yml 新真实角色候选；role-loopback-fixed.patch.yml 仅用同一 persona + 原 lab-fixture provider，不复制真实凭据。旧真实请求账本与原绑定基础 R7_SYSTEM 摘要不变；新 persona 文件单独版本化与哈希记录，下一真实接线需明确绑定实际配置版本，不宣称已验证真实 provider。
 
## 实际执行证据
Windows 原生 agent Conda：
1. test_offline_fix.py 6/6 unittest 方法，含10个历史真实回包逐个复验、17个新合成正/反/歧义证据资格子例、逐项核对成功/漏项/拒绝/待核/过期等。历史真实回包 slots 1/2/4/7/8/10 接受，3/5/6/9 拒绝（4/4已知缺陷）；原 slot9 无依据门店事实和错误扫描仪认可引文均被拒，不进入新合成 DB。不能把历史回包修复验证算作新模型理解准确率。
2. 原 P0 Python 14/14、Node 17/17 通过，原候选不变。
3. run_native_offline.py 实际 DSH Windows native Session 两次（独立合成 Profile、原生 role、零工具、固定 loopback SSE、请求绑定与回执终止），两次都验证新 persona 实际发送且宿主回收。正例“家里的扫描仪工作正常，收件方接受扫描件” -> CANDIDATE -> 逐项确认后仅两个正确事实落库；原 slot9 重绑定固定回包 -> REJECTED、事实空。native-offline.json 保留结构化证据，原 logs/DB/profile 留 runs/ 并忽略。外部真实模型调用0，额度仍耗尽。
 
## 后续真实验收
- 新授权后，使用最终固定 prompt 与实际配置摘要绑定的 trusted transport，调用 assemble_review_pilot；不得复用耗尽旧 grant，先测试新领域边界与真实新文印案例。
- 冻结前至少预定义新样本：设备可用但接收方拒绝、接收方认可但无门店信息、确有门店且服务满足、门店拒绝/不确定、上下文短答、显式优先取舍/非显式取舍、非文印、完整多轮及独立留出。校验**完整字段集合**、正确值、正确原话、无额外事实、确认前无业务落库，错误不因最终路线正确而通过。
- 新候选不是通用事实审查器：保守资格检查可能拒绝陌生同义表达，也无法保证字段值及复杂语义必然正确。保留未知和本人逐项确认，需真实语义复验、独立评估、用户交互体验验证后方可进入 Hub。无生产安全验收，护栏后置。未提交推送。
