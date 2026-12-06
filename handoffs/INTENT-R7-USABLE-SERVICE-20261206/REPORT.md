# R7 执行报告 · 2026-12-06

任务 INTENT-R7-USABLE-SERVICE-20261206。执行者条件候选，待独立评估；不宣布整包通过或产品晋级。

## P01 基线与自然交互
HEAD 5ed3099；合同、评估、验收计划、冻结前 CURRENT、R6 清单的 SHA256 均与 FREEZE 一致。初始 R6 候选 66/66（evidence/baseline/r6-verify.log）；R7 修改的 dialogue、semantic、model_bridge 原字节已归档且三项哈希与 R6 清单一致。保留旧合同与历史证据。
模型提议动作由程序校验原话、任务版本和当前选项，待用户明确确认后执行；新选择与修订使旧授权失效，歧义及不合法选项安全拒绝。F2 原“选择 已有扫描仪”异常关闭，最终确认后完成自助。未扩大关键词库作为主方案。

## P02 自动模型
BLOCKED_AUTO_MODEL。已使用当前会话生成的候选，经手工协作/已知回放进入可替换的模型协议；无可核实、已授权、零新增费用的程序自动调用通道。本轮外部模型 API 0 次、费用 0；没有自动推理成功记录，不能以历史候选回放替代两段自动模型完整对话。不调用魔搭、不新增凭证、不调用付费 API。

## P03 用户入口
新增 intent_demand.service，普通用户输入自然语言或选序号，操作员单独窗口负责搬运模型候选。实际 Windows agent Conda 子进程连续交互（合成用户、已知人工模型候选），确认、研究、展示回执、修订、旧结果失效、选已有设备、自助结束；技术字段不进入普通用户输出。第二轮修正退休偏好在目标展示中残留及不可选设备仍出现在选项的问题，新增两条检查。规则离线模式明确不具备开放理解。详见 TRIAL.md 和 evidence/round2/service/。

## P04 隔离消费
R7 F2 实际进入隔离购物代码品类确认、合成结果、重复幂等、改选后旧研究与迟到结果拒绝；F1 自助零购物派发，R6 回放覆盖撤回及新合法结果。保留非购买/暂缓，模型建议非授权。正式接口映射、限定路径和在途冲突见 FORMAL-INTEGRATION.md。原购物仓三项受保护文件哈希一致，Organization OS CURRENT 一致；Hub CURRENT 并行更新至 51 号评估，哈希不一致，未写入或回滚，详见 evidence/protected-after.log。不能据此断言所有其他仓库文件始末相同。无真实商品、支付或交易，正式接入未验收。

## P05 运行证据与交付
Windows 原生 Conda Python 3.12.13（D:\SoftWare\Anaconda\workspace\.conda\envs\agent\python.exe）。第一轮动作安全 5/5、R7 已知回放24/24、普通入口10/10；第二轮普通入口补充两条检查后 12/12。
第二轮原分组回归 core 15/15、R4 20/20、R5 11/11、bridge 4/4、recovery 4/4，共54项；R6 40/40、R7 24/24、action-boundary 5/5、service 12/12。详见 evidence/round1/、evidence/round2/ 原日志及 JSONL/summary。数字有交叉覆盖，不相加冒充独立样本。当前收尾核对既有真实运行记录，不伪称本次聊天重新执行全部测试。启动与独立复跑命令见 TRIAL.md。
唯一候选 CANDIDATE.sha256，覆盖现行实现、依赖、测试、合同、运行证据与试用说明；冻结后不得修改候选。未提交或推送。

## 结论与评估门禁
LOCAL_KNOWN_PASS / CHAT_MODEL_MANUAL_KNOWN_PASS / BLOCKED_AUTO_MODEL / ISOLATED_INTEGRATION_KNOWN_PASS / FORMAL_INTEGRATION_NOT_TESTED / REAL_USER_NOT_TESTED / PENDING_EVALUATOR。
评估者核对候选哈希并独立复跑，再新编至少两段陌生自然对话，五维每项0/1/2，每段>=8/10、合计>=18/20。旧 F1/F2 仅回归；未经授权交接、误确认、失效事实、硬约束违反、虚构证据一票否决。人工与自动、隔离与正式、合成与真人分开裁定。新陌生会话及真人收益未验，不给独立评分。自动模型通道仍是产品化主要缺口，条件候选不等于完整产品。
