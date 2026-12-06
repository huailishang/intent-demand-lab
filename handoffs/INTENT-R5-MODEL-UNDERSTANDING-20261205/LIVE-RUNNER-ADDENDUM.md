# R5 2026-12-06 授权后真实运行入口 · 执行增量
状态 AUTHORIZED / LOCAL_BROKER_WIRING_PASS / BLOCKED_CREDENTIAL_AND_FREE_AVAILABILITY。不是最终验收。
- 负责人在当前会话明确授权本项目魔搭既有免费白名单、优先千问、仅合成文印、执行最多20次含重试、评估预留10次、禁止付费。OWNER-AUTHORIZATION.json 已写入；不再请求同一授权。冻结合同未改。
- 2026-12-06 本次本地连接恢复；官方模型页面 https://modelscope.cn/models/Qwen/Qwen3.8-Flash-Next/summary 列原生 API-Inference 入口；官方魔粒公告 https://modelscope.cn/posts/435591 说明平台免费激励积分抵扣模型调用。原生路由仅 https://api-inference.modelscope.cn/v1/chat/completions，禁止外部付费 API-Provider 后缀/回退。官方公开说明不等于本账号额度可用，账户当前可用免费次数尚未确认。
- Windows Conda 预检调用现有 direct_provider.preflight：TLS verified，HTTP 200，GET 模型目录；未发凭证，无生成。现有 host credential_presence 返回 false。Base、Conda agent 与 organization-os 环境的 ORG_OS_MODELSCOPE_API_KEY、MODELSCOPE_API_KEY、MODELSCOPE_TOKEN、MODELSCOPE_API_TOKEN 四种参考名称均不存在于当前进程。仅检测存在性，未读取/输出密钥值。原有交互输入方案可在本机隐藏输入。
- 新增 run_live_r5.py，直接复用 Organization OS 的 Kernel、WorkflowBudget、ModelRouteLedger、BoundTextBroker 与已有 model_bridge codec；固定合成案例 N1/N2/N3、D1-D6，不允许通用真实用户输入。新增 Dialogue 的 bound_model_understander 区分真实绑定模型候选与原合成 seam；仅提供候选，既有确定性决策/确认门禁不变。已有授权文件哈希校验；SQLite 每次预留计入20次上限、留10次给独立评估；本地可用免费次数不足则进一步缩减执行上限。未知/拒绝不重试、不换供应商，旧预算不可重置。评估者实际可用额度尚待真实确认。
- 原始候选68/68、桥接增量8/8 在修改前实际核验，旧 dialogue.py、semantic.py 原始字节归档 live-evidence/pre-live-core/。历史合同和候选清单不覆盖；原 dialogue.py 路径已变化，后续复核旧清单应以归档内容替代对应路径。新运行入口增量清单单列。
- Windows Conda agent 实测：运行入口预检成功；非交互 --live 无调用拒绝（exit 2，未生成预算库）；原核心15/15、R4组合20/20、R5安全11/11、桥接4/4均过。临时库 mock transport 单次现有 Broker+持久预算+codec 接线成功，重启预算拒绝；不是外部真实调用。未验证真实模型生成、最终得分、额度消耗或真人价值。
- 真实调用0次、费用0；未提交推送，未写 Organization OS、Hub、购物原仓。不交评估者最终验收，下一角色仍执行者。
## 本机启动
先打开 https://www.modelscope.cn/magicube/usage 查看当前可用免费魔粒，并核对上述目标模型的魔粒扣减/原生免费额度，换算可调用次数。不要在聊天中发 Token。双击本目录 RUN_LIVE_R5.cmd，输入当前可确认的免费调用次数（无法确认输入0），现有专用环境变量缺失时仅在本地隐藏提示输入已有 Access Token。程序会以本机确认的可用次数减10为执行额度上限，最多20次；若不足则不调用。真实回执、逐轮对话、预算账本写入 live-evidence/，不保存密钥。不再请求相同授权。该入口尚未实际完成一次真实模型请求；若出现模型输出截断或请求失败，按证据集中修复，不能宣告完整。
