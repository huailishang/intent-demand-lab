# 独立意图角色 P1 宿主与通道冻结前复核
2026-12-10 Executor，Owner 指示继续独立意图智能体先行。状态：P0_RECHECK_PASS / HOST_GATE_BLOCKED / P1_FREEZE_PENDING。只做本地预检；不替代独立评估、不扩大运行授权。

## 本次实际证据
- P0-C02 CANDIDATE.sha256 8/8、P1-ASSEMBLY CANDIDATE.sha256 14/14（sha256sum -c，退出0）。原候选未改。
- 原生 agent Conda：`/mnt/d/SoftWare/Anaconda/workspace/.conda/envs/agent/python.exe -B -X utf8 handoffs/INTENT-DSH-NATIVE-P0-C02-20261209/test_pilot.py`，14/14 exit0；其中只读检查不误伤在途、冷恢复不重发、旧确认拒绝、错主体及目标、业务撤销均通过。
- 原生 Node：`/mnt/d/SoftWare/nodejs/install/node.exe --test handoffs/INTENT-DSH-NATIVE-P0-C02-20261209/test_native_session.mjs`，17/17 exit0；其中排队、pending、cold null、缺/移动 cursor、截断及断号拒绝通过。controller 为替身，不是实际 DSH。
- 本机 app.asar SHA256 = 5ec8acd9e72b93b6680c953c1be44a729fd3a5170e472e8025690a1713d20f69，与评估者基线一致。
- 只读 Windows 防火墙 ActiveStore 查询 exit0：Domain/Private/Public 均 Enabled=1、DefaultOutboundAction=2（原始枚举数值）；对 Program 匹配 *DeepSeek Harness.exe 或 *DSH*node.exe 的应用过滤器未返回规则。此窄查询不是所有规则枚举或实际拦截试验，不能证明真实宿主外部路由受限。没有改防火墙、访问外部目标或读取真实凭据。
- 实际宿主/Session/prompt/模型调用均0；不将本次31项重复回归计为新增业务用例。

## 供评估者冻结的精确宿主与通道清单
| 项 | 拟复用/限制 | 当前证据与缺口 |
|---|---|---|
| 安装件 | D:/SoftWare/DSH/install/DeepSeek Harness.exe；resources/app.asar 中 dsh-desktop-host/lib/cli.js；固定上述哈希 | 本次哈希匹配 |
| 启动方式 | 复用 loopback-connection/launch-loopback.cjs 的 Electron CLI 方式：ELECTRON_RUN_AS_NODE=1、--expose-internals、--no-open、127.0.0.1、专属子进程；不得原样启动旧 LLM probe | 既有组件实测，不代表新原生角色 |
| Profile | P1-ASSEMBLY/restricted-role.patch.yml，独立新合成 DSH_HOME、cwd、HOME/USERPROFILE/APPDATA/TEMP、GH/Lark 目录；仅标准系统环境允许清单及固定合成 fixture key；不读个人 profile | 静态导出47项禁用，实际插件激活与 OS 文件边界未知 |
| Provider | lab-fixture，127.0.0.1:3099/v1，固定 SSE 无真实凭据 | 静态配置已核；实际唯一 provider、外部路由阻断需验证 |
| 角色与接口 | intent-semantic-pilot；复用 P0-C02/native-session.mjs 和 pilot.py；实际 ctx.sessionController create/resolveAgent/prompt/wait/events/state/cancel；零工具、无 Worker | 替身通过，实际角色和工具枚举待核 |
| Transport | 候选优先复用可信父子进程/本机有限 I/O；只允许 submit/query/cancel 与绑定身份、目标、摘要、session/request ID；不开放通用执行接口 | 精确 I/O 实现、权限、事件持久化及关闭需冻结后核验；不另建通用 runtime |
| 关闭 | 只关闭本试验自有进程；超时 UNKNOWN、查询原 ID，不自动重发 | 既有 launcher 有 finally 关闭证据；本路径未实际验证 |
| 写入 | 建议仅新试点目录与独立合成 vertical-db；旧核心及生产入口不改 | 待评估者明确候选清单、路径与预算 |

## 仍阻塞与下一步
现行合同草案第52–57行要求先证明外部路由受限、仅合成数据可达、宿主允许清单并冻结实际试点。此前相邻项目同 Windows 身份文件/网络隔离未通过，本次无新增可证明该门禁通过的证据。Conda、独立 Profile、空工具表均非 OS 沙箱。请评估者在既有要求内选取可验证的最小隔离方案；若拟对固定回包零工具试点采用不同风险边界，须明确差异和 Owner 风险接受，不能由执行者擅自降低门禁。不得自动启动 Docker/VM、改变系统策略、读取真实资料或使用真实模型。

满足冻结后按 P1 一条固定 SSE 原生 Session → P2 合成多轮澄清、纠正、本人确认、独立读回 → P3 在途退出/冷态查询、撤回、迟到拒绝及不重发连续执行；P4 真实模型/真人、P5 Hub 短委派另案。当前未修改业务核心、历史候选或生产 DSH，未提交推送。
