# R5 续执行 · 既有模型协议接线（2026-12-05）
状态 LOCAL_PROTOCOL_PASS / BLOCKED_MODEL。原本地候选68项哈希保持，原 REPORT/FREEZE 不修改；本增量只解决原报告“尚未复用实际协议”的可执行部分，不修改评估阈值、不给自己授予真实调用权限。
- 新增 intent_demand/model_bridge.py：复用 Organization OS src/organization_os/live_text_candidate.py 的 prepare_text / classify_text 协议函数，读取 dh_model_route.py 的既有白名单与 bound_text_broker.py 的接口约束。无独立供应商客户端、无网络实现、无密钥读取/输出。魔搭 Qwen/Qwen3.8-Flash-Next 仅作为白名单内合成测试路线，并不表明已获准或当前免费可用。协议准备使用现有最大1024输出token限制。
- 模型候选提示词要求回显任务、版本和轮次、输出逐字原文语义片段与状态/候选值；本地将逐字片段转为原 schema offset，拒绝遗漏、非原文、重复JSON键和错绑。既有 Dialogue 的 synthetic_understander seam 实际执行候选确认及安全控制。decode_bound_reply 仅校验接收形状，真实授权来源与请求绑定须由现有受控宿主 Broker 验证；没有启用真实调用入口，不宣称真实 Broker 已接线。
- 实测 Windows Conda：test_model_bridge.py 4/4（协议+Dialogue、非原文/遗漏、白名单/429、重复键/过期绑定），退出0。N3 合成协议返回两项修订，确认前不允许选择，确认后 phone_available=false、papers_must_stay_home=true，仍禁止手机路径及无授权购物。模型输出由测试固定生成，不是真实大模型生成；N1/N2 评分不重算，不晋级。
- 现有 Organization OS 受控 Broker 明确要求单次绑定 grant、真实调用授权、账户计费边界；其代码不提供免费额度查询。未确认本项目专项授权及当前免费可用性，真实 API 0次、费用0、未读取任何凭证值、未修改上游仓。没有用公开白名单或其他项目许可替代专项权限。
- 后续唯一真实主线：负责人明确授权已存在的魔搭免费白名单路线用于合成文印理解，执行最多20次含重试、评估预留10次、免费不可确认停止；随后核实免费额度、通过原受控 Broker 执行真实同入口 N1/N2/N3、公开及独立门禁，禁止擅自付费/扩框架。未满足前保持 BLOCKED_MODEL。
- 原 CANDIDATE.sha256 不改；补充清单 MODEL-BRIDGE-CANDIDATE.sha256 单独绑定本增量与既有依赖。执行者保留职责，尚不交评估者最终验收。
