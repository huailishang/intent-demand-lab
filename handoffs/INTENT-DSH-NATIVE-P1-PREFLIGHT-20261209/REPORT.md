# DSH 原生意图专业角色 P1 配置预检
2026-12-09 · Executor · Owner 本轮要求继续尝试用 DSH 完成原意图业务。
状态 NATIVE_CLI_ROLE_CONFIG_DUMP_PASS / ACTUAL_ROLE_SESSION_NOT_RUN / HOST_GATE_BLOCKED / PENDING_EVALUATOR。属于 P1 冻结前的配置预检，不修改原 P0 候选、业务核心、旧入口或评估合同。
## 实际操作
- 复用已验证 Windows 原生 Node + installed DSH Electron RUN_AS_NODE CLI，固定 app.asar；创建本目录内全新合成 DSH_HOME、HOME、AppData、TEMP、GH/Lark 配置路径，子进程环境变量采用原已验证的允许清单，只有固定合成测试 key，不读取原个人 Profile 或其凭据。
- 复用原 preset-generated.json 的 intent-semantic-pilot 专业角色与 persona（R7_SYSTEM），合并已验证的 loopback.patch.yml。通过 DSH 官方 CLI --from-default-profile web --dump-config 初始化，再通过同一 CLI --dump-config 导出 patched 配置。仅导出配置，不启动监听宿主、不创建 Session、不发送 prompt。
- Windows Node 实测 exit0；原生初始化 exit0、patched dump exit0。app.asar SHA256 与评估者基线一致。Profile dependencies={}，bundles 为 dsh-base 与 dsh-web-app。导出内容 51201 字符，包含专业 preset、业务 persona 原文、lab-fixture 和 127.0.0.1:3099/v1；导出摘要见 runs/config-2c3bb097-e04e-4dbd-8123-a3b99d3034d0/result.json。输出不披露配置全文。
## 能支持与不能支持的结论
原意图提示词可以通过真实安装件的 CLI 配置导出进入 DSH 专业角色配置；此次用实际 DSH 而非 controller 替身检查配置。当前为字符串存在检查，不证明角色已解析或激活、不证明实际 provider 唯一、实际工具表为空或文件/网络隔离，不证明真实推理。未启动宿主/Worker，未调用模型/真实数据/外部业务，未提交推送。
## 最短下一步
沿用 P0-C02 的 native-session.mjs 和 Python Dialogue/Authority，复用现有一次性 CLI 启动器与本机 transport；在评估者确认 P1 精确范围、插件允许表及宿主实际门禁后，先 resolveAgent、枚举实际工具，使用一个固定回包原生 Session 接回意图候选；随后原业务多轮澄清、本人确认与恢复。不能把本次 dump 或相邻 SuperAgent 的固定回包成功作为门禁证据。不重复开发运行框架；不擅自修改系统或启动隔离平台。