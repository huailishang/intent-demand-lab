# P3 独立意图智能体原生恢复三项缺口收口
2026-12-10 Executor，Owner 继续功能优先。复用已验证 Windows 原生 DSH rc.5、agent Conda、独立合成 Profile、原 Authority/Correlation。固定本地 SSE，外部模型0。不修改生产配置、业务核心、原冻结合同或历史候选，不宣告 OS 强隔离。

状态：P3_THREE_REMAINING_FUNCTIONAL_BRANCHES_PASS / P3_REVIEW_PENDING / P4_REAL_MODEL_PENDING_AUTHORIZATION。

## 实际原生执行
| 分支 | 证据和实际结果 |
|---|---|
| 调用方单独退出 | run_race.py caller_exit：业务 Python 调用方持久 claim，独立 supervisor 启动原生 host，固定 SSE 实际收到原 prompt 后扣留回复。仅调用方 os._exit(91)，host launcher 仍存活；可信 supervisor 已 join 原调用方，按精确原绑定 recover_cold 转 UNKNOWN。随后释放真实本地 SSE，原生 turn/end completed、原请求/回包校验通过；原业务 finish(CANDIDATE,实际回执) 拒绝，原事实不变，重复 claim 拒绝。 |
| 实际迟到结果与撤销竞争 | run_race.py revoke：同一真实原生调用在途时，调用方仍存活，先由独立 supervisor 事务 revoke 为 CANCELLED，再释放固定 SSE。原生正常完成；业务调用方实际收到回执、BoundCandidate 拒绝应用、无待确认提案或事实。再次 finish 与重复 claim 拒绝。不是模拟迟到文本；实际固定模型协议回包。 |
| 冷态完成对账 | 对上述两个真实完成 Session 各启动一次同一合成宿主目录的只读查询。核实本机 DSH dsh-agent-loop 持久 inboxProjectionDefinition，以及 dsh-api-session-controller 的 projections(request,signal) 原生接口。冷态 state.queue=null 不作为完成证据；实际调用 state/events/projections/state，完整 seq 0–15，目标 requestId/原文/终止回执验证；前后 cursor=15、native projection.kind=sequenced、asOfSeq=15，inbox 两队列为空，pendingInput=[]、active/running=false。两个 Session 均 OBSERVED_COMPLETE_NOT_APPLIED，查询模型/工具尝试0。业务仍 UNKNOWN/CANCELLED，独立进程只读核验事实空、原绑定各一条；不恢复旧业务资格、不重发。 |

run_race.py Windows agent Python exit0，两次原生 prompt 各本地 SSE 1；两个冷宿主均 exit0，四个专属 host 均有关闭记录。实际原生回合2，冷读取2，外部模型0。没有用户真实资料、购物、支付操作。

## 回归与证据
- cold-observation.mjs 提取窄原生读回验收函数，复用原生 projections，不另建 inbox 状态机。首次冷探针实际通过，第二个使用提取函数的冷探针也通过；随后增加拒绝 live queue 非空的条件，用原生冷事件最小投影回归 19/19（1个真实记录正例，18个构造反例）。覆盖 next-turn/next-step 待处理、pending question、投影缺失/过期/migration hint、游标变化、截断/缺事件、错请求/原文、中断、意外调用、active/running 等。非空队列反例属于基于实际投影的本地变异，不是本轮真实宿主排队触发。
- evidence/caller-exit-*、revoke-* 保留实际运行回执，cold-native-fixture.json 只含合成语义及事件必要字段，不保留 request/header 内容。cold-tests.log 19/19，business-readback.json 独立业务只读验证。原生原始 logs/profile/DB 在 runs/（gitignore），不提交。
- 复核 P0-C02、P1-ASSEMBLY 候选摘要保持。未提交推送。
- 本轮测试入口为专用实验脚本和固定样本；不是普通生产入口、真人试用或真实模型质量验收。同一 DSH Session 多轮续接非此前每语义请求一个 Session 的 P2 合同验收项，未实测。原正式安全门禁未完成，独立评估者仍需复核 P1–P3，尤其实际原生 pending 队列反例与试验 transport 边界。

## 下一阶段 P4 建议
不重复固定回包。用同一业务入口和独立专业角色，选择获准 provider（ModelScope 优先、SenseTime 次优，禁官方 DeepSeek/付费），明确该项目调用预算后以新的合成文印自由文本案例进行真实语义测试。至少覆盖模糊目标、上下文澄清回答、明确否定与事实纠正、多条件、非文印域/不猜测、自然语言改选。实际模型候选仍经 codec/Authority 和本人确认；对照预期语义、澄清价值、拒绝和需求选择，不要求逐字一致。不直接复用其他项目额度或读取/输出真实凭据；本轮不发送外部请求。P5 Hub 短委派等独立角色真实质量验证后另案。
