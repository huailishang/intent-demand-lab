# R7 试用与复跑

仅合成文印案例；没有真人测试许可，不输入个人敏感资料。不下单、不支付。默认是人工模型协作，不是自动推理。

从项目根目录运行：
```powershell
$py = 'D:\SoftWare\Anaconda\workspace\.conda\envs\agent\python.exe'
& $py -B -X utf8 -m intent_demand.service
```

用户窗口显示协作目录。另开一个 PowerShell，切回项目根目录：
```powershell
$py = 'D:\SoftWare\Anaconda\workspace\.conda\envs\agent\python.exe'
& $py -B -X utf8 -m intent_demand.service --operator '替换为用户窗口显示的协作目录'
```
操作员将请求复制到当前已授权的 ChatGPT 会话，再把实际模型候选一行 JSON 原样返回。普通用户不处理 JSON，只用自然语言和序号选择、确认、纠正、撤回。每次模型候选须用户确认。没有操作员时可运行 `& $py -B -X utf8 -m intent_demand.service --offline`，但仅保守规则，不具备开放自然语言理解。也可双击 TRY_R7.cmd，或传 offline 参数。

用户试用示例（不是独立盲测）：描述经常需要把纸质材料扫描成电子文件；确认理解；选择研究设备；查看隔离合成研究结果；告知已有扫描仪且不买设备；确认修订并选择使用现有扫描仪。旧研究结果应消失，不能再恢复旧授权。也可直接暂缓或退出。

复跑（从根目录，评估者使用全新输出目录，勿覆盖执行证据）：
```powershell
& $py -B -X utf8 -m unittest discover -s tests -v
& $py -B -X utf8 handoffs/INTENT-R4-NATURAL-DIALOGUE-20261203/test_r4.py
& $py -B -X utf8 handoffs/INTENT-R5-MODEL-UNDERSTANDING-20261205/test_r5.py
& $py -B -X utf8 handoffs/INTENT-R5-MODEL-UNDERSTANDING-20261205/test_model_bridge.py
& $py -B -X utf8 handoffs/INTENT-R6-INTERACTIVE-CLOSURE-20261206/test_recovery.py
& $py -B -X utf8 handoffs/INTENT-R6-INTERACTIVE-CLOSURE-20261206/replay_r6.py --evidence review-r6-new
& $py -B -X utf8 handoffs/INTENT-R7-USABLE-SERVICE-20261206/test_action_boundary.py
& $py -B -X utf8 handoffs/INTENT-R7-USABLE-SERVICE-20261206/replay_r7.py --evidence review-r7-new
& $py -B -X utf8 handoffs/INTENT-R7-USABLE-SERVICE-20261206/probe_service.py --evidence review-service-new
```
回放使用既有模型候选，不计自动调用，不计真人和独立陌生会话。评估者应在冻结后另编两段陌生会话并分别记录模型候选、本人动作与实际结果。
