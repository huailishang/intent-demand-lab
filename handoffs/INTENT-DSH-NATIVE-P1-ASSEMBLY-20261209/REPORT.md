# P1 原生意图角色受限配置装配候选
2026-12-09 Executor。Owner 继续推进。状态 NATIVE_RESTRICTED_CONFIG_STATIC_PASS / RUNTIME_ACTIVATION_UNVERIFIED / HOST_GATE_BLOCKED / PENDING_EVALUATOR。
## 实际工作
1. 读取当前入口和相邻 SuperAgent 最新隔离及飞书报告。原生 Worker/子代理固定回包通过的证据仍不等于本意图路径的文件和网络隔离。相邻项目暂缓全隔离的授权不能自动变更本试点合同。
2. 使用既有 Windows 原生 Node、DSH rc.5 CLI，分别新建两套合成 Profile，用官方 --dump-config 实际导出原意图角色配置与受限候选。两次初始化和两次 patched dump 均 exit0，安装件 SHA256 与原基线相同。仅合成目录，无个人 Profile 或真实凭据读取，未启动监听宿主。
3. 使用 PyYAML SafeLoader 解析真实 CLI 导出；未知 !!js 等标签只记录为未解析，绝不执行。原配置的意图 preset 仅有 persona，但宿主默认 standard，其他预设（包括 minimal）仍带工具，顶层还有远程访问、网页、子代理、MCP、调度、遥测等组件。
4. 受限 overlay 使用原生配置项显式禁用非必要组件和其他四个 preset，默认 preset 改为 intent-semantic-pilot。前后结构对比实际 exit0：47 项明确禁用均出现在有效导出，其中相较前一试验配置新增40项禁用；专业 persona 完全一致，llm-pi-ai 配置仅 lab-fixture、地址 127.0.0.1:3099/v1，保留 SessionController 配置。其余未禁用/条件组件完整清单在 restricted-audit.json。没有修改生产 Profile。
5. 原 P0-C02 8/8、P1 配置预检4/4 候选摘要保持。新候选独立保存。
## 证据
- runs/config-047c9f82-73af-41f5-82fd-2b44a13ca63e/：原合成有效导出、结构化 static-inventory.json、CLI result.json。
- runs/config-fae4b7ec-e58e-497a-99f4-5e14ee9bef4b/：受限候选有效导出、restricted-audit.json、CLI result.json。
- restricted-role.patch.yml：供评估者审查的候选 overlay，不自动启用。
## 未完成及明确风险
静态禁用不等于组件实际未加载，不等于空工具表，不等于外部网络或文件系统隔离。默认 Web bundle 仍带诸多宿主/UI组件，条件标签及依赖实际解析尚未验；禁用组件可能引入依赖缺失或 SessionController 无法激活。不得把配置导出 exit0 称为运行通过。实际 native Session、外部模型、交易、提交推送均0。
## 下一执行门槛
评估者应先审查本受限 overlay 与 P0-C02，并冻结零工具固定本地回包的最小运行范围；给出实际宿主门禁与精确入口。然后复用旧一次性 CLI 启动方式和 P0-C02 的 native-session.mjs，先核实际插件装配、role 解析、工具空表、provider 唯一及实际网络/文件边界，再发一条固定回包语义请求、回收真实事件和业务候选。若无法证明门禁则仍停在预检，不通过新增自建运行器、启动 Docker/VM 或更改系统策略绕开。P2/P3 待 P1，P4/P5 另案。