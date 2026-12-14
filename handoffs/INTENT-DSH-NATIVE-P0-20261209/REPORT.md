# 2026-12-09 独立意图专业角色 P0 修复增量交付
Owner 本轮会话批准按最新裁定继续执行。依据 handoffs/2026-12-09_DSH原生意图智能体_架构复评与试点合同草案.md。状态：P0_LOCAL_COUNTEREXAMPLES_PASS / P0_REMAINING_ACCEPTANCE_PENDING / NATIVE_HOST_GATE_BLOCKED / PENDING_EVALUATOR。此报告不代替评估者冻结；原候选、原合同、原业务入口保持，不启动真实宿主。
## 执行
- 新独立目录复制原四个候选文件并最小修复，不覆盖原候选。pilot.py 普通 inspect_task 使用 SQLite mode=ro、query_only、同一读事务，取消原检查时隐式状态变更；显式 recover_cold 仅接受可信宿主提供的精确请求持有者停止证明，原请求 ID 与状态 CAS 更新，不重发、不自动应用。测试中退出证明为已 join 的合成子进程，真实宿主证明实现待验。
- native-session.mjs 查询检查明确空 queue、pendingInput、稳定 cursor、连续事件、末尾 turn/end 与 cursor 对齐；缺失、截断、冷态 null 或可信宿主同 cursor inbox 证明缺失均 UNKNOWN。不把观测完成当业务确认。实际 DSH 事件序列与持久 inbox 仍须验；当前 query 返回状态字符串，详细原生回执仍待实现。
- 两个评估者反例已在本地测试通过，附加未知、重复、撤回、旧回包、无确认写入、队列、缺失和截断测试。未声称全部 P0 门槛独立通过，错主体完整绑定、迟到确认覆盖专项与真实宿主证据尚待收口。
## 实测
Windows 原生 Conda agent Python 11/11；Node.exe controller 替身 16/16；原基础回归 15/15，均 exit0。早期 conda/Windows 路径经 bash 直接调用 exit127，改 WSL 挂载路径调用 Windows exe 成功；初次 Python 新只读上下文关闭顺序有缺陷，修复后两次 11/11。最终原始命令、退出码和输出见 evidence/。真实 Session、真实模型、外部业务动作、提交、推送均0。
## 宿主与通道清单（静态，非验收）
- 本机 D:/SoftWare/DSH/install/resources/app.asar 实测 SHA256 5ec8acd9e72b93b6680c953c1be44a729fd3a5170e472e8025690a1713d20f69，与评估者基线一致；桌面 exe 存在。
- 复用旧候选 loopback-connection/launch-loopback.cjs 的 Electron RUN_AS_NODE + CLI 路径、合成 DSH_HOME、HOME、USERPROFILE、APPDATA、TEMP、独立 cwd、环境变量允许清单、--no-open、127.0.0.1、固定合成 provider。旧 launcher 证据明确 strongIsolation=false，不可当成原生角色安全门禁。
- 候选 preset 沿用 intent-semantic-pilot；Python 经未来受信本机有限 I/O transport 提交/query/cancel；受信 Node 宿主内 ctx.sessionController；须实际验证 profile 插件清单、工具表为空、无 Worker/子代理/外部连接器、原生事件与 inbox、进程所有权和关闭、无真实凭据/仅合成文件可达/外部路由拦截。当前没有可验收的外部路由拦截与真实文件隔离，未读取个人 profile/凭据，未启动宿主，不能越过 P1。
## 后续
P0 增量候选交独立评估；宿主门禁实际证据与精确范围冻结后执行 P1 原生角色固定回包、P2 独立多轮业务、P3 断点撤回。P4 真实模型和真人另授权；P5 Hub 短委派另冻结。不要改原 51 裁定，不宣告 P1–P5 完成。