# R8 执行者条件候选报告 · 2026-12-08

任务 INTENT-R8-VERTICAL-HANDOFF-20261208；PARTIAL / BLOCKED_AUTO_MODEL / PENDING_EVALUATOR。授权范围内本地纵向候选已实现并复测，整包不得标记全部通过。

## 基线
意图 HEAD 334d05ae808f5c5af274aa361c36c0ee249c6e66；FREEZE 自身哈希与 CURRENT 相符，冻结件 10/10、R7 128/128、购物 2/2、支付 5/5。首轮 PowerShell 命令在 WSL 退出127且连接中断；恢复后用等价 Python SHA256/HEAD 核验及基线探针，日志 executor-evidence/freeze.log、baseline.log。基线真实复现 KeyError: 'comparison'、缺 priority、缺 success_check，预算未知。原 handoff/dialogue/service 源码按旧哈希归档；其他原候选不覆盖。

## 实施与验收
- P0-A/A1 BLOCKED_AUTO_MODEL：现有 GPT/Codex 自动通道、授权及零额外费用未能共同核实，未调用外部模型、未新增凭证，不以历史人工候选或离线规则冒充自动理解。自动两段对话和新陌生对话未验。model-gate.log 记录本机 PATH/常见入口检查，不代表机器不存在其他 Codex 安装。
- A2 LOCAL_KNOWN_PASS：复用 Dialogue 候选确认、出处、修订和动作门禁；已知 R7 24/24、动作边界 5/5，基础 15/15，Windows agent Python 3.12.13 最终均退出0。R8 普通 service --offline --vertical-db 实际进程完成研究、显示合成回执、约束冲突回传、撤回；复合修订到已有扫描仪自助见纵向证据。模型候选与本人选择分离；规则模式仅有限文印，不证明开放语义理解。
- P0-B/B1 ISOLATED_KNOWN_PASS：在现有请求补 schema_version、priority/priority_source、success_check、source_refs、unknown_sources。预算优先与预算上限分离，未确认金额保留 null。新 intent_demand/vertical.py 使用独立权威状态验证最小投影，再适配原购物 Entry.receive 的 comparison/decision 协议；实际原购物问答进入 category、usage。购物原仓未改，故无购物源码补丁，适配限定在意图仓。隔离副本源码及本地知识 84/84 与当前原仓文件字节一致，冻结两关键文件仍匹配。该副本不是正式合入，也未真实商品查询。
- B2 LOCAL_KNOWN_PASS：错任务、错 scope、缺选择、未绑定本地调用方拒绝，优先预算未知和硬预算拒绝覆盖实测。权限取自 SQLite 当前事件而非消息自报。受控本地调用方由装配显式绑定，不是生产身份认证、操作系统权限隔离或远程防伪证明。
- P1/C1 LOCAL_KNOWN_PASS：SQLite 保存选择代际、事实版本、研究版本、原始事件、受理与结果记录；每次消费在事务内重新核对权威授权；独立消费者子进程重启后读取同一任务状态。改选已有扫描仪、明确撤回后拒绝旧请求及迟到结果；历史仍可由本地证据查询。服务进程重启恢复消费端状态已验证，普通 CLI 不恢复完整旧对话或自动恢复原用户任务选择。
- C2 LOCAL_KNOWN_PASS：重复请求/结果返回完全相同的绑定回执；同幂等键不同内容拒绝；事务中止退出91后重试仅一个有效结果；改品类使旧结果失效；无合格候选/硬约束冲突回传原因并暂停研究，不能静默改预算。普通 CLI 验证硬约束冲突回传。最终纵向探针 44 条证据记录、23 次独立子进程，非44个独立测试；退出0。未做分布式故障、文件篡改、长期并发或跨机器认证测试。合成具体商品为测试夹具，非真实商品推荐；未证明所有未知约束或真实商品证据质量。
- D PAYMENT_LOCAL_SYNTHETIC_PASS：同一 B1 任务及选择代际/购物结果引用，合成用户测试动作选中 synthetic-printer-A；隔离复制 H109 接收器和支付 src，构造独立固定商品 ID 的订单、授权、本人确认夹具，不由自报 selected_ref 生成商品。实测 WAIT_ORDER → WAIT_AUTHORIZATION → NEEDS_CONFIRMATION → VALIDATED；订单 v2 持旧确认退回 NEEDS_CONFIRMATION / ORDER_VERSION_CHANGED；真实原生纯校验调用1次；订单操作0、支付操作0。非真实交易、非支付正式准入。

## 实际失败和集中修复
保留 vertical-round1：隔离购物缺 knowledge/printer_cards.json，在用途确认时报 FileNotFoundError；补本地只读知识依赖。vertical-round2 的 Linux 执行记录到支付验证后未完整结束，不能作为整链通过证据；Windows vertical-native 初次子进程编码错误，统一 -X utf8 后全链通过（vertical-native-final）。最终核对发现重复仅返回 duplicate 文本不符合稳定回执，集中修复为稳定 ID/绑定，冲突回传同时暂停研究，最后 vertical-receipt-final.jsonl / stderr.log、final-core.log、final-action.log、final-r7.log、service-native.log 为交付证据。历史失败日志不覆盖。环境迁移和编码重跑单列，不作新独立样本。

## 变更与保护
intent_demand/handoff.py、dialogue.py、service.py、vertical.py；本执行包隔离原购物源码/知识、probe_r8.py、执行证据、TRIAL.md、REPORT.md、CANDIDATE.sha256；CURRENT.md 只追加导航。未修改购物、支付、Hub、Organization OS 原仓；购物/支付冻结参考哈希和 HEAD 复核匹配（protected-final.log），不宣称其他并行仓全部文件未变。未提交、未推送。真实商品 API、外部模型 API、平台操作、下单、真实/测试支付均0；新增费用0。

## 交付与独立复核
下一角色 Evaluator。核对候选清单，独立复跑 B1/B2/C1/C2/D 和普通入口，另编至少两段未见文印对话。自动模型条件未满足前保留 BLOCKED_AUTO_MODEL；人工/规则回放只能辅助。正式购物合入、真人收益、实际支付准入及生产身份认证分别未验；不得宣布 R8 全部通过或阶段晋级。


## 2026-12-08 评估缺陷修复增量（C2）

评估者原报告 `REVIEW.md` 保持不变，原失败证据 `review-evidence/composite.jsonl` 保留。执行者已按反例复现 `FAIL_C2_CROSS_PROCESS_FEEDBACK`，退出码 2，原候选清单 158/158 核验后归档于 `repair-evidence/baseline/`。

### 修复内容

1. **权威回传查询**：购物消费者写入反馈时，使用任务、修订、选择代际、研究 epoch 绑定；反馈回执使用稳定 ID。同一绑定和原因重复提交返回同一回执；同一旧绑定跨到新选择、错任务、错原因均拒绝。
2. **意图侧主动读取**：`Dialogue.show()` 及每轮用户输入前查询 SQLite 当前授权及待处理反馈。收到 `NO_QUALIFIED_CANDIDATE` / `HARD_CONSTRAINT_CONFLICT` 后，关闭购物活动状态、清空可选方向、显示具体原因及问题，禁用直接 `choose/say/confirm` 等绕过路径。
3. **本人决策**：菜单提供“保持原要求并停止研究”“调整要求（需重新确认）”“撤回”。保持原要求不改硬约束；调整要求先结束旧研究，再让用户提交并确认新事实，重新选定后生成新选择 ID / generation；旧反馈和迟到结果不能作用于新选择。
4. **进程重启**：增加 `--resume-task`，仅恢复 SQLite 中仍处于暂停状态且有有效反馈回执的指定任务。恢复的是已确认事实、当前选择绑定和待处理问题，不声称恢复完整自然语言对话历史。普通 CLI 启动时打印本地任务 ID，便于本地恢复。
5. **失败关闭**：暂停 epoch 存在但回执缺失、损坏或歧义时，不恢复购物；只提供刷新或撤回。等待输入期间收到新回传时，丢弃旧菜单操作并刷新。

### 修复后验证

Windows 原生 Conda Python 3.12.13 最终复测：基础 15/15；动作边界 5/5；R7 已知对话断言 24/24；R8 全路径纵向探针退出 0，47 条证据记录、25 次独立子进程，含 H109 合成校验；复合回传探针退出 0，覆盖：独立购物子进程回传后意图窗口刷新、稳定幂等回执、保持原约束、调整预算并重新确认、新选择拒绝旧反馈、重启后普通用户入口恢复待处理问题、反馈记录缺失时安全暂停。最终候选清单 244/244 SHA256 校验通过；`py_compile` 与 `git diff --check` 均退出 0。最终原始日志见 `repair-evidence/final-*.log`、`final-r8.jsonl`、`final-feedback.jsonl`。

### 状态边界

C2 反例已由执行者修复并通过本地合成复测，等待评估者独立复核；不将执行者自测等同于评估通过。P0-A 自动模型仍 `BLOCKED_AUTO_MODEL`；没有调用外部模型 API、真实商品 API、平台操作、下单或支付，新增费用 0。购物、支付原仓仍只读，H109 仍仅合成受理。正式集成、真人收益及生产跨机身份认证仍未验。未提交、未推送。


## 2026-12-08 第二次评估修复（P1 状态原子性与事实恢复）

裁定待复核：`EXECUTOR_REPAIR2_CANDIDATE / PENDING_RE-EVALUATOR / BLOCKED_AUTO_MODEL`。依据 `RE-REVIEW.md` 两个新反例，原修复候选244/244核验并归档；原评估者探针未经修改，修复前退出2（旧窗口第5次撤回覆盖新选择，恢复后扫描仪路线为 verify_conditions），修复后退出0（8次拒绝且旧代际保持5；扫描仪路线 self_service）。

实现：`Authority.publish` 在同一 SQLite BEGIN IMMEDIATE 事务中核对精确前驱事件、下一代际和版本，原子写入历史、当前授权与独立意图快照。`PersistentSelection` 使用分离候选状态执行 compare/revise/withdraw/select，提交成功才采纳；拒绝或写入失败不推进原会话代际和事件。确认事实的本地来源、优先项和计数亦在提交成功后更新。旧意图窗口拒绝操作，绑定到该窗口的购物消费者在事务内核对窗口事件，不能操作新选择。旧窗口须退出，不能静默获得新选择权限。

独立 `intent_state` 仅供意图侧使用：完整结构化已确认事实、任务/修订/事件摘要及必要来源、待核字段和优先项等元数据，校验快照摘要及绑定。购物草案继续保持原最小投影，不携带扫描仪和手机条件等非购物字段。恢复当前暂停任务时读取意图快照，不从购物草案猜测；缺失/损坏/绑定错误拒绝恢复，旧版数据库无快照时同样拒绝，不伪造历史事实。仅支持暂停任务的本地恢复，不是完整会话历史、任意活动任务接管或远程身份认证。

证据 `repair2-evidence/`：原候选及评估反例保留；before.jsonl（退出2）、final-review.jsonl（退出0）、atomic-first.jsonl（实际双进程同前驱竞争仅一成功、历史+1；三次故障注入事务回滚；五个旧窗口直接调用拒绝；完整事实和最小投影独立；缺失/损坏快照普通入口均退出2）；final-core.log 15/15、final-action.log 5/5、final-r7.log 24/24、final-r8.jsonl 47条记录含25次消费者子进程、final-c2.jsonl 67条记录，均退出0。记录数不是独立测试个数。原评估脚本和上一轮证据保持原字节；冻结10/10、外部参考7/7、三个HEAD与基线一致；上一候选除明确修复的6个文件外238/238一致（protected.log）。原生 Windows Conda 环境，编译通过。所有外部API、真实商品、下单、支付和新增费用为0；购物和支付原仓不写入。自动模型、正式合入、真人收益、完整活动会话恢复及生产认证不在本次通过范围。未提交、未推送。下一角色 Evaluator 独立复核。
