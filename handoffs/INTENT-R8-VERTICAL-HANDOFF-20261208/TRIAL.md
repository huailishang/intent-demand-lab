# R8 本地复跑（仅合成文印）

从项目根目录，Windows PowerShell：

```powershell
$py = 'D:\SoftWare\Anaconda\workspace\.conda\envs\agent\python.exe'
$p = 'handoffs/INTENT-R8-VERTICAL-HANDOFF-20261208'
& $py -B -X utf8 -m unittest discover -s tests
& $py -B -X utf8 handoffs/INTENT-R7-USABLE-SERVICE-20261206/test_action_boundary.py
& $py -B -X utf8 handoffs/INTENT-R7-USABLE-SERVICE-20261206/replay_r7.py --evidence "$env:TEMP/r8-r7-review-$([guid]::NewGuid())"
& $py -B -X utf8 "$p/probe_r8.py"
$db = "$env:TEMP/r8-demo-$([guid]::NewGuid()).db"
& $py -B -X utf8 -m intent_demand.service --offline --vertical-db $db
```

普通入口依次输入：长期扫描纸质材料，纸件不能外带，预算优先；确认；需求 长期；优先 预算；选择 研究设备；购物答复 打印机；演示结果；研究约束冲突；保持原要求；退出。此路径只读隔离购物，无真实商品、下单或支付。替换 --offline 为原人工操作员模式仍不是自动模型。

纵向探针每个消费步骤使用独立子进程和临时 SQLite，故意终止一个子进程（91）验证事务回滚。H109 在临时隔离副本中调用纯校验，要求相邻支付项目仍有冻结参考与依赖。不要使用真实个人数据；禁止付费或真实平台操作。

候选核验：从项目根目录读取 CANDIDATE.sha256 各行（SHA256 两空格相对路径），逐项 Get-FileHash。旧 R7 已改动的三个源码在 executor-evidence/baseline-source/ 保留原字节，不能把 R7 清单直接用于现行源码。


## C2 回传复测与重启恢复

启动普通入口时，记录屏幕打印的“本地实验任务 ID”。购物侧独立进程报告无合格结果或硬约束冲突后，意图窗口在下一轮输入/刷新时读取状态；若输入的是旧菜单序号，会先丢弃该操作并展示最新状态。

暂停状态下可选择：
- `保持原要求`：不改变任何已确认硬约束，结束本次购物研究。
- `调整要求`：结束旧研究；随后描述要改的事实，重新核对、确认并重新选择。新选择生成新绑定，旧反馈不能复用。
- `撤回`：结束当前研究并使旧请求失效。

如果进程已关闭，可在项目根目录恢复仍有有效待处理反馈的本地任务：

```powershell
& $py -B -X utf8 -m intent_demand.service --offline --vertical-db $db --resume-task '<上一步记录的本地实验任务 ID>'
```

`--resume-task` 只恢复已确认的结构化事实、当前研究绑定和待处理回传，不恢复完整原始对话；仅用于本地合成实验。若 SQLite 回执缺失或不一致，程序安全暂停，仅允许刷新或撤回，不继续购物研究。所有上述动作不连接真实商品、下单或支付服务。


## 第二次评估修复复测

```powershell
& $py -B -X utf8 "$p/re-review-evidence/resume_boundary_probe.py"
& $py -B -X utf8 "$p/repair2-evidence/atomic_probe.py"
```

第一条是评估者原样探针，第二条额外验证两个真实子进程竞争、事务故障回滚和快照缺失/损坏等。恢复仅限当前暂停任务（`--resume-task`）。旧窗口因前驱失效拒绝写入并提示退出；不能自动接管其他窗口新选择。意图侧完整事实独立保存，购物仍接收最小投影。历史版本数据库没有意图快照时拒绝恢复，不进行猜测迁移；请使用新的合成任务重建已确认事实。
