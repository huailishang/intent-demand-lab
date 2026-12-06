# R5 普通交互试用（离线安全候选）
Windows 原生 Conda，合成文印数据。未获得真人试用或真实模型授权，不录制真人输入，不调用任何模型/商品/交易接口。
双击同目录 TRY_DIALOGUE.cmd，或在项目根目录运行：
```powershell
& 'D:\SoftWare\Anaconda\install\python.exe' -B -X utf8 -m intent_demand.dialogue --isolated-shopping
```
不加 --isolated-shopping 则禁止购物研究。--json 仅作技术复核。普通中文输入后，核对候选并输入「确认」；选择和授权仍由本人明确操作。

## 合成试用
1. 输入「交电子文件，只有这一次，手边有手机，对方接受手机采集」，确认后可选择 手机。
2. 输入「手机被同事拿走了，纸件不能外带」，确认已识别部分。系统暂停全部相关决策；选择 手机应被拒绝。输入「重述」后完整描述当前条件（例如「交电子文件，只有这一次，没有手机，纸件不能外带」），确认后不再沿用旧手机事实。只有确实放弃尚未理解的修改时才输入「保留已确认」；它不等同于自动澄清。
3. 新开对话：输入「每周都要扫描，不需要交电子文件，优先研究设备」，确认、选择 研究设备、购物答复 打印机。只能进入隔离研究；暂存演示结果、换品类 扫描仪、送达旧演示结果应拒绝。演示结果仅为合成绑定验证。输入「撤回」后旧研究授权失效。
4. 超出纸件数字化的场景仅识别边界，不产生购物任务。遇到口语、指代或无法理解的修订，当前离线基线可能要求重述；不要当作真实模型理解。

## 最小 Hub 契约说明（未接线）
输入投影：task_id、revision、当前原话、必要已确认事实/出处、当前澄清问题；由 Hub 管理上下文许可与个人记忆，本文只约定最小投影，不读取私人信息。输出：目标原话与候选/确认状态，必要事实/出处、未决语义、需求与本人优先项、任务/需求版本、本人明确选择及研究范围。购物交接仍由 SelectionSession 生成 task/revision/generation/selection_id，并依现有消费者门禁校验。Hub 未修改，接口未正式集成。

## 复核命令
```powershell
$py='D:\SoftWare\Anaconda\install\python.exe'
$p='handoffs/INTENT-R5-MODEL-UNDERSTANDING-20261205'
& $py -B -X utf8 -m unittest discover -s tests -v
& $py -B -X utf8 handoffs/INTENT-R4-NATURAL-DIALOGUE-20261203/test_r4.py
& $py -B -X utf8 "$p/test_r5.py"
& $py -B -X utf8 "$p/replay_known.py"
```
replay_cli.py 会写本包 evidence/，评估者应另存输出、复制到独立目录或自行启动普通入口，避免覆盖冻结证据。独立陌生案例只由评估者生成；无真实模型不宣告开放自然语言通过。
