# R04 正式留出集完整结果

2026-12-06，原固定 30 道 `valid_unseen` 任务的 A/B/C 共 90/90 单元已完成，并独立复算通过。主种子 4051，C 为冻结 R04。三次内成功数为 A=17/30；B=16/30；C=15/30。本结果不与开发集分数合并，也不代表整个 ALFWorld 基准。

## 结果表

| 条件 | 首次成功 | 三次内成功 | 首败后恢复 | 调用数 | 输入 / 输出 tokens | 后端推理秒 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 12/30 | 17/30 | 5/18 | 2111 | 4363801 / 26712 | 1243.00 |
| B | 12/30 | 16/30 | 4/18 | 2141 | 4994129 / 39421 | 1441.01 |
| C | 12/30 | 15/30 | 3/18 | 2111 | 4821449 / 35156 | 1373.79 |

A 无反思，B 原版反思，C 为相同短重试指令置于最后 `New plan:` 之前的 R04。首次尝试三组逐题指纹一致；每组首次失败集合一致，恢复分母按实际失败数报告。

![正式结果图](../../results/evidence/heldout-r04-final/heldout_results.png)

[CSV](../../results/evidence/heldout-r04-final/heldout_results.csv) · [JSON](../../results/evidence/heldout-r04-final/heldout_results.json) · [可编辑 SVG](../../results/evidence/heldout-r04-final/heldout_results.svg) · [矢量 PDF](../../results/evidence/heldout-r04-final/heldout_results.pdf)

本轮 C 比 B 少成功 1 题、比 A 少成功 2 题。开发集观察到的小幅优势没有在这批留出任务上复现；这不等于证明反思在其他模型或任务上无效。

## 受控比较

C 相对 A：仅 C 成功 1 题，仅 A 成功 3 题，净变化 -2 题。

C 相对 B：仅 C 成功 2 题，仅 B 成功 3 题，净变化 -1 题。

本轮检验完整 R04 变体相对 A/B 的表现，未在留出集另外评估 R03，不能仅凭本表把变化归因为指令位置的某个内部机制。未根据留出结果修改提示或筛选任务。

## 技术中断与恢复

首轮在 55/90 时因 HTTP 模型请求超时退出。具体外部触发未确定。恢复时保留已完成的 55 个单元，仅重启未完成单元，再补齐其余任务；模型、提示内容及位置、任务、种子、底层 agent 和运行库哈希均核对未变。新完成单元继续与保留结果核对首轮指纹。启动器增加运行期间阻止自动休眠的调用，不改变推理行为。

[中断汇总](../../results/evidence/heldout-r04-final/interrupted.summary.json)和[完整中断轨迹](../../results/evidence/heldout-r04-final/trace.interrupted.jsonl.gz)单独保留。未完成单元额外记录成本为 `{"model_calls": 55, "input_tokens": 103906, "output_tokens": 717, "inference_seconds": 31.730481999997664, "env_actions": 51}`。超时请求没有完整返回，相关 token 和推理时间为记录下界，不能当作完整精确耗时。90 个有效单元的表格成本不包含这部分废弃调用。

累计两段评估进程墙钟约 81.44 分钟，包含首轮失败片段；与表中后端推理秒和 GPU 内核时间分别对待。

## 完整性核验与证据

复算确认原 30 题 × A/B/C 无重复、无缺失；三组首轮一致；各次重置状态、A 空记忆、B/C 反思传递、动作上限和 C 指令位置均正确；有效轨迹请求与响应数相等，逐组成本与结果行一致。

[全部有效轨迹](../../results/evidence/heldout-r04-final/trace.complete.jsonl.gz) · [逐任务结果](../../results/evidence/heldout-r04-final/task_results.jsonl) · [冻结清单](../../results/evidence/heldout-r04-final/manifest.json) · [完整汇总](../../results/evidence/heldout-r04-final/summary.json) · [恢复执行源码](../../results/evidence/heldout-r04-final/recovery-source.zip) · [校验和](../../results/evidence/heldout-r04-final/checksums.json)。原始首次执行源码继续保留在 [24/90 不可变快照](../../results/evidence/heldout-r04-local-20261205/)。

复现命令与环境见[运行流程](../experiments/heldout-local-r04.md)。
