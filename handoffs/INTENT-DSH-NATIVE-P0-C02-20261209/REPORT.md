# 独立意图专业智能体 P0-C02 续执行交付
2026-12-09，执行者。Owner 本轮继续推进。状态 P0_LOCAL_CANDIDATE_PASS / PENDING_INDEPENDENT_REVIEW / P1_HOST_GATE_BLOCKED。原 P0 候选与业务核心不覆盖，不冻结 P1 或修改评估者裁定。
## 新增工作
1. 原 P0 目录复制成独立 C02 候选。业务关联 finish 重新核对合成主体、目标、指令摘要、完整请求摘要及观察事件；可信 transport 回执必须回显主体、目标及原请求四项关联。错误主体、目标、改写轮次不得改变合法在途记录。主体为固定合成身份，不是多用户鉴权验收。
2. 复用 Authority 原 CAS，新增旧窗口持候选、新窗口先提交否定事实、旧窗口再确认的测试。旧确认被拒，业务持久快照不变；未新建状态机。
3. queryNative 改为结构化观察回执：status、session_id、request_id，完成观察另含 turn、cursor、first_seq、last_seq、terminal_reason；UNKNOWN 仍不重发、不应用。完成依赖真实宿主未来提供同 cursor 持久 inbox 的可靠证据，目前只验替身。原 P0 只读检查与冷恢复分离保留。
## 真实执行结果
- Windows 原生 agent Python 14/14，Node.exe controller 替身 17/17，均 exit0；原 P0 清单 9/9 未变。本次不重复计入此前基础15/15。
- Node 第一次 11/17，原因是升级为结构化观察后四处测试断言还比较旧字符串；修复断言，未放宽拒绝条件，复跑17/17。最终证据见 evidence/。
- 真实 DSH Session、外部模型、真实业务动作、真实个人资料读取、提交推送均0。
## P1 复用路线与当前阻塞
只读核对相邻 dsh-superagent-prototype 当日三个文件：
- docs/local/2026-12-09-automatic-subagent-acceptance.md：实际 native router/worker/child 固定回包和返回证据已具备，9 个本地模型协议请求，真实 child 一次；可复用宿主内 Session 装配和事件观察模式，不必再开发通用 runtime 或依赖完整 Worker 做意图试点。
- docs/local/2026-12-09-worker-fixture-controller-acceptance.md：已有独立 DSH_HOME、环境允许清单、loopback provider、合成 profile 及 owned host 关闭方式；不是 OS 隔离。
- docs/local/2026-12-09-native-boundary-and-source-revocation.md：同 Windows 身份 ACL 外部读取及网络限制不足；现有 MXC、独立账号仍有失败，Docker 服务停止；未有可复用且验收通过的 OS 边界。自动子代理通过亦明确不等于强隔离。
当前意图合同仍明确要求该路径无真实凭据、合成数据可达边界、外部路由拦截。不能以相邻项目暂缓通用隔离或固定回包成功替代本合同。禁止擅自启动 Docker/VM、改系统策略或读取真实凭据。
## 最短后续交付
向评估者提交 C02 本地证据，并请求对 P1 的零工具、固定本地回包路径作独立范围裁定：如果能复用实际受限宿主则提供证据后冻结；否则明确选用经许可的隔离底座，或由评估者另行制定严格限于零工具、可信固定输入输出的更小实验及对应风险验收条件。后者不是自动放行，也不证明强隔离。不得把普通会话、真实模型、真人试用或 Hub 委派提前宣告完成。P2/P3 依原顺序，P4/P5 另授权/冻结。