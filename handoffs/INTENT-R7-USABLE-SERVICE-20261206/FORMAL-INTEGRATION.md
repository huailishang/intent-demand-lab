# R7 正式购物集成准备（只读核对，未合入）
本轮消费方为原 R4 隔离 Entry 与购物原仓现有 chat_bridge 的内存状态接口。隔离原型负责可信 SelectionSession 绑定、选择代际、结果绑定；购物 bridge 负责品类/用途/条件问答及比较。没有调用真实商品或付款。
| 接口 | 当前隔离实现 | 购物原仓入口差异 |
|---|---|---|
| Entry 初始化 | Entry(authority)，bind_session | 原原型 Entry()，没有可信实时授权绑定 |
| receive | task_id/revision/generation/comparison_id/selection_id/scope/route/draft/digest，必须等于当前可信会话 | 原原型接受 comparison/decision 旧结构，以 revision/digest 防重复；不足以证明现行选择 |
| 消费结果 | receive_result(binding/research_id/result_id/synthetic_research)，检查现行研究与重复 | 原原型无该入口 |
| 改品类/条件 | change_category、change_condition，变更时研究ID轮换、旧结果失效 | 原原型有 change_category，无统一 change_condition |
| 用户界面 | view/answer/withdraw；非购买零研究；本地授权 | 原原型同名方法，但不可视为协议完全兼容 |
最小投影沿用 R6 TRIAL.md：仅当前任务/事实版本、已确认相关条件及来源、本人选定需求/方向、比较与选择代际及只读研究 scope；旧版本不得恢复旧结果。不得把模型动作候选当授权。正式生产需鉴权、可信调用方、结果来源/权限、幂等与撤回持久化设计；当前内存原型不是生产鉴权。
正式合入待负责人明确限定路径：购物仓 handoffs/PRINTER-RESEARCH-ENTRY-PROTOTYPE-20261128/prototype.py（或另定正式入口）、shopping_decision/chat_bridge.py 仅在确有必要时，独立合同明确测试与权限；避免触及真实海纳、商品购买链、在途包。先核当前购物任务与工作区变更，购物 R7 本轮读到正在执行/待执行 PRINTER-FULL-RESPONSE-TO-PURCHASE-20261206，禁止干扰。先隔离适配并独立复核，未获授权不改原仓。Hub 仍按最小投影契约，不写入。Organization OS 同样只读。
本轮只读核对：购物 CURRENT、原 prototype、chat_bridge 始末哈希一致，HEAD b5993170301ce4faaa89bf6613c4a739c5548134；Organization OS CURRENT 未变，HEAD 6de6496ec62101312dd702d04ebddd93b97031a9。Hub CURRENT 在本轮期间被其他工作更新（50号独立评估追加，HEAD 5d307837be7e2b9fd8a581583ab0c7a109975391 未变）；执行者未向其写入，不覆盖、不回滚，不能声称全体保护文件始末一致。见 evidence/protected-after.log。
