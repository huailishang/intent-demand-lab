# DSH 原生意图角色最小迁移候选
2026-12-09，执行者。状态 **LOCAL_SEAM_PASS / NATIVE_HOST_BLOCKED / PENDING_INDEPENDENT_REVIEW**。Owner 批准继续实现，边界见 SCOPE.md。继承 Hub R1 复评与 REPORT-R1-FOLLOWUP，保持原 R8/R9 锁定候选。此次新增隔离候选，不宣告完整实际 DSH 迁移成功。

## 实现
- pilot.py：直接装配原 Dialogue、Authority、原 model_bridge.decode 与单一 bound_model_understander。使用原 Authority SQLite 事务增加唯一业务关联表 dsh_intent_binding，仅保存任务/版本/轮次、观察事件、请求摘要、SessionId/requestId、候选状态及回执摘要；发送前原子 claim，重复键拒绝，回包版本不符拒绝，撤销先改本地资格，UNKNOWN 不重发。无新模型循环、调度器或通用恢复器。CANDIDATE 表示收到并通过 codec 的候选，非业务确认或语义质量验收。最终确认仍由原 Dialogue/CAS 完成。首试关闭购物，旧入口保持。
- native-session.mjs：以本机 rc.5 实际 SessionController 源码为基线的窄 Node 适配函数，调用原 create/resolveAgent/state/prompt/wait/events/cancel。源代码确认 turn/start 先于 user/message（dsh-agent-loop/lib/index.js:740–748,873–879）；strict 单用户/单回合/单文本/完成终止，拒绝工具事件、截断、其它用户或不完整回包。真实运行日志可能有 runtime-context 等额外用户事件，此版保守拒绝，待实际宿主验证后依据证据修正，不扩大授权。可信 host gate 必须先核身份/隔离、任务绑定、角色、撤销，实际工具表必须空；测试中的 gate 只是替身。无宿主启动器、无凭据或实际模型访问。cancel accepted 仅表示请求取消，不是停止完成。
- preset-generated.json：用现有 R7_SYSTEM 生成专业角色配置，原生 dsh-agent-preset + dsh-persona，未加载；不注册业务工具或 shell/file/web/subagent。preset-candidate.yml 为说明模板，实际试点以生成件为候选，不证明工具注册表实际为零。
- pilot.py --vertical-db <已存在的本地合成库> --inspect-task <task_id>：新进程读取已确认事实/选择及请求关联，并将遗留 DISPATCHING 安全标 UNKNOWN（不是纯只读操作，不能对正在运行的库执行）。仅能检查和阻断旧请求，不自动重建完整普通对话。query 回调仅查询原 ID，观测完成也不自动提交。一般普通入口的完整恢复和取消 UI 尚未实施。
- 此候选保持在 handoffs 目录，原 service.main 仍使用旧入口；真实 Python→Node host transport 尚未连通。已有原生接口代码和业务接缝可供后续接线，不能把二者并列存在称为端到端集成。

## 实测
Windows 原生 agent Conda Python 3.12.13、Node v24.12.0，四组均退出0：
| 组 | 结果 | 实际范围 |
|---|---|---|
| pilot-final.log | 10/10 | 固定文本回包 A/B 对照（原 Dialogue 人工 callback/新 callback，不是真人或实际 LocalOperator 文件搬运）、业务自助选择、独立进程 SQLite 读回、真正子进程 os._exit(91) 后原关联可查询、重复/错绑定/坏JSON/工具/超时/迟到/本地撤销拒绝、确认前事实为空 |
| native-contract-final.log | 10/10 | Node 原生适配函数及事件解析，测试替身 controller，未调用实际 Harness |
| regression-final.log | 15/15 | 原基础回归 |
| action-boundary-final.log | 5/5 | 原动作门禁 |

R9 原候选 33/33 摘要一致。此前实际读到的 service/dialogue/model_bridge/vertical 四文件摘要一致；R9 包保护 handoff 等，历史证据不改。不重新执行 R8 跨仓纵向或真人试用，不将固定回复计为自动模型理解。实际 DSH/模型/商品/API/交易0，未新安装/外部服务启动/提交推送。

## 仍阻塞与最短下一步
实际宿主的受限独立专业角色、空工具表、真实 transport、持久事件刷盘/取消与断点查询未验；强隔离未通过。相邻仓最新 2026-12-09-native-boundary-and-source-revocation.md SHA d7eba32b36514f250f349ef5af7f584f3e82f633b57d87c76cb7814249071201 仍确认 Windows ACL 越界读/网络限制不足、无已验成熟隔离 runner，Docker 服务停止，禁止未批准启动。相邻仓 SubAgent 9/9 直接工具测试仅验证权限传播，不代表实际自动回合。复用底座验证，不重复搭沙箱、不放宽安全策略。
1. 底座项目交付可验证的独立合成宿主与调用接口，固定版本/配置、无凭据无外网、实际 tool schema 空表；意图角色不必通过 SuperAgent 的 GitHub/Ticket 入口。
2. 将该宿主的受控 transport 接到本候选唯一 callback；用固定 loopback 回包跑原业务入口与两个独立库的 A/B。核一次实际 DSH 请求、真实日志、正确回包及事实确认。
3. 核断点查询、取消实际终止及异常回包；由评估者决定普通用户入口切换、通用会话恢复范围和后续真人/模型授权。不自动继承其他执行包的费用额度。

本轮执行者自测通过仅表示限定本地接缝候选可评估，未关闭 R9 BLOCKED_AUTO_MODEL、正式接入及真人门禁。