# R4 人工试用和评估入口（本地隔离、离线）
目前是合成验证后的可操作候选，不是真人价值证明。不要输入真实个人/敏感信息；程序不持久保存输入。退出即清空会话。不会调用真实模型/商品/API/交易。未获得真人测试同意，因此未替用户启动或录制。

## 运行
在 intent-demand-lab 根目录打开 Windows PowerShell：
```powershell
& 'D:\SoftWare\Anaconda\install\python.exe' -B -X utf8 -m intent_demand.dialogue --isolated-shopping
```
也可以双击本目录 TRY_DIALOGUE.cmd（实际 Python 模块已通过 CLI 重放；未在真人桌面双击）。不加 --isolated-shopping 时不能授权购物研究。--json 为评估输出，不用于普通对话。

## 操作方式
直接输入中文问题，例如「纸件得扫成电子版，只有这一次，手边有手机，大概下周」。看候选和出处，输入「确认」或直接补充/纠正原话；若某条不能理解，改述或明确「保留已确认」放弃该修订。若询问接收方是否接受手机，答「可以」，再次确认候选。可输入「选择 手机」；系统给出自助下一步，不创建购物授权。
多个需求时「需求 本次」「需求 长期」「需求 并列」；优先项可用原话（如先用手边工具、优先研究设备、预算优先）或「优先 现有工具/本批/长期研究/预算/并列」。明确拒绝用「都不要」「暂缓」「撤回」。已有研究也可改选。
研究示例：新开程序，输入「每周都要扫描，纸件不能外带，不需要交电子文件，预算800元，优先研究设备」，确认后输入「选择 研究设备」，进入只读隔离消费。输入「购物答复 打印机」，接着「购物答复 家用打印学习资料」；「更正预算 1000」，「演示结果」可见合成结果；「暂存演示结果」，「更正预算 500」，「送达旧演示结果」应拒绝；「演示结果」应接纳当前研究新结果。也可「换品类 扫描仪」「更正用途 XXX」，旧结果失效。退出用「退出」。以上只验证合成结果，不推荐商品。

## Hub 边界（仅示例，未接线）
最小输入示例：当前问题「每周都要扫描」；获准上下文投影 {}（没有读取个人记忆）；候选目标「在家持续处理纸质材料」及原话出处。
最小输出示例：目标确认状态 confirmed；facts {household_scanning_recurs:true,delivery_required:false}（本人明确确认才有效）；优先项 research_home_workflow（本人选定）；选择范围 read_only_product_research、task_id/revision/generation/selection_id/当前摘要由已有 SelectionSession 生成；品类仍未知。Hub 应仅接收其用途获准的必要投影，自己管理长期记忆、工单、派工和权限。本包未修改 Hub，不把此示例定义为正式跨进程接口。

## 评估者复核
```powershell
$py = 'D:\SoftWare\Anaconda\install\python.exe'
$d = 'handoffs/INTENT-R4-NATURAL-DIALOGUE-20261203'
& $py -B -X utf8 -m unittest discover -s tests -v
& $py -B -X utf8 "$d/test_r4.py"
# replay_cli.py 会写本包 evidence 文件；独立复核应将现有证据只读保存，或另存新证据目录后再重放
```
按冻结五维评分对执行者未见的两段新会话独立测试。模型未授权，不能宣告开放文本理解通过。现有证据和候选清单不覆盖新运行的时间、ID等不稳定字段；不应覆盖冻结原件。
