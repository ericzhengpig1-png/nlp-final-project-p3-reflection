# R04 本机正式留出评估记录

本页保留 24/90 公开检查点；后续已完成 90/90，见[完整结果](heldout-r04-final.md)。

2026-12-05，按用户授权在本机新建 Ubuntu 22.04 WSL，复用冻结的 Qwen2.5-1.5B Q4_K_M 与 llama.cpp b12244 Vulkan，运行原 30 道 `valid_unseen` 任务的 A/B/C 比较，种子 4051、共 90 单元。C 是 R04，指令内容及 `before-plan` 位置未变。

## 首次公开检查点

快照时间为 `2026-12-05T10:51:16.795641+00:00`，运行状态 `running`，已完成 **24/90** 单元。A/B/C 已完成分母分别为 8/8/8，不是各 30 题最终成绩。完整正式比较尚未结束，海报正式结果位置继续留空。

[状态快照](../../results/evidence/heldout-r04-local-20261205/snapshot.json) · [完成单元](../../results/evidence/heldout-r04-local-20261205/task_results.snapshot.jsonl) · [部分汇总](../../results/evidence/heldout-r04-local-20261205/summary.snapshot.json)

## 已验证的内容

发布目录重新运行 8 项测试：环境重置及尝试上限 2 项、提示位置 3 项、留出选择和恢复分母 3 项，均通过。无模型预检确认 30 题、90 单元、种子 4051，模型请求为 0。开发集第一题的 A/B/C 试跑已完成 3/3，耗时 203.6 秒，三组首轮一致；开发题成功率未作为进入正式评估的门槛。正式运行已完成单元的首轮核对均通过。

本机为 RTX 4060 Laptop GPU，驱动 560.94；明确使用 `Vulkan1`，29/29 层卸载到 GPU。数据包、上游文件、模型权重、baseline、registry 和 R04 指令均通过哈希校验。没有因为留出表现更换任务或修改提示。

## 可复算证据

[冻结清单与实际源码哈希](../../results/evidence/heldout-r04-local-20261205/manifest.snapshot.json)、[调度表](../../results/evidence/heldout-r04-local-20261205/schedule.json)、[实际依赖](../../results/evidence/heldout-r04-local-20261205/environment-freeze.txt)、[开发题检查汇总](../../results/evidence/heldout-r04-local-20261205/development-pilot.summary.json)均随快照保存。

[压缩轨迹](../../results/evidence/heldout-r04-local-20261205/trace.snapshot.jsonl.gz)仅包含快照中已完成单元和服务初始化事件，共 5586 条；仍在执行的单元未收入。独立复算确认轨迹中的请求数、输入输出 token 和推理时间与已完成单元一致。[执行源码存档](../../results/evidence/heldout-r04-local-20261205/executed-source.snapshot.zip)保留 manifest 中每个 Python 源文件，逐个校验哈希。[文件校验和](../../results/evidence/heldout-r04-local-20261205/checksums.json)覆盖快照产物。

活动日志位于运行电脑的 `logs/heldout-r04-local-20261205-170504/`，服务日志和实际 GPU 信息位于 `logs/launcher-r04-local-20261205-170504/`。快照是不可变检查点，不表示后台停止或结束；后续状态以新的运行记录为准。

## 完成后的交接

等待本次 90/90 单元完整结束，再运行 `python scripts/analyze_heldout.py logs/heldout-r04-local-20261205-170504`。分析入口会拒绝不完整结果，核对首轮一致性、环境重置、记忆接入和成本后导出完整 CSV、JSON 和矢量图。最终结论、恢复率和成本表应基于该完整产物。

运行与安装命令见[本地评估流程](../experiments/heldout-local-r04.md)。本轮执行基于公开 R04 分支提交 `94e6334d83f51a2ae405442205eed53b092e66cb` 加执行源码存档中的本地入口；发布工作在独立目录进行，未修改运行中的 checkout。
