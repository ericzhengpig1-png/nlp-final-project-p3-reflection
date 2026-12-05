# R04 正式留出集本地评估

本轮使用原来登记的 30 道 `valid_unseen` 任务，固定主种子 4051，对比 A 无反思、B 原版反思和 C（R04）。共 90 个任务条件单元，每题最多三次尝试、每次最多 30 个环境动作；成功后停止重试。C 复用现有短重试指令，放在最后的 `New plan:` 之前，不改变行动提示、示例、模型、采样或记忆机制。

运行状态与证据见 [2026-12-05 记录](../reports/heldout-r04-local-20261205.md)。进行中的快照不是最终成绩，也不能与开发集成绩合并。正式运行已启动时，不要重复执行启动命令。

## 已冻结的输入

[协议声明](../../configs/heldout-r04.json)列出完整任务 ID、条件和种子；实际入口也检查以下原文件的 LF 文本 SHA-256，并在首次模型请求前保存实际配置、任务文件和全部运行源码哈希。

| 文件 | SHA-256 |
| --- | --- |
| `configs/baseline.json` | `5edb6c26f616cec8a76586ced9a9b0681375101f86582de9bac619f1c251ef44` |
| `configs/task_registry.json` | `badfd3eaccf12cffaeb1d11769bd0f10e60b6c41789d24dd968c07f2d3667da2` |
| R04 指令 | `7a0104f3d890060f84987040b2c1e35f6297fbc93a07503f754c74490a43ce05` |

外部日志使用 C 标签，内部仅为复用 `run_task` 将它映射为 `SLocal`。B 调用原版反思生成函数；C 调用已有 `before-plan` 拼装方式。没有改变环境、控制器或提示词内容。

## 运行环境与准备

本轮为 Windows RTX 4060 Laptop GPU（驱动 560.94），固定 llama.cpp b12244 Windows Vulkan，ALFWorld 0.4.2、TextWorld 1.6.2 运行于 Ubuntu 22.04 WSL / Python 3.10。实际 NVIDIA 设备为 `Vulkan1`，`Vulkan0` 是核显。启动器明确选择 RTX 4060，并验证所有模型层已加载到 GPU。本轮不与队友 RTX 5060 或学校 A30 的得分、耗时混算。

在 Windows 安装 Ubuntu 22.04 WSL 后，以 root 在 WSL 中创建本轮独立环境。以下命令中的 `REPO` 指向仓库的实际 Linux 路径：

```bash
apt-get update
apt-get install -y python3-venv python3-dev build-essential cmake git curl libffi-dev
python3 -m venv /root/p3-heldout-venv
export PATH=/root/p3-heldout-venv/bin:$PATH
python -m pip install --upgrade pip
python -m pip install -r "$REPO/requirements-baseline.txt"
python -m pip check
```

将虚拟环境放入 PATH 是必要的：`fast-downward-textworld` 的构建程序会直接调用 `python`。本轮首次安装在这里失败，修正 PATH 后使用同一份锁定依赖安装成功，没有放宽版本约束。实际依赖清单随本轮证据保存。

如果 Windows 使用 localhost 代理，WSL 默认 NAT 模式可能无法访问代理。本轮新建环境采用 `.wslconfig` 的 `networkingMode=mirrored`、`dnsTunneling=true`、`autoProxy=true`，使 WSL 能访问现有代理和 Windows 模型服务的 `127.0.0.1` 地址。设置文件属于本机，不随仓库上传。

在 Windows 仓库根目录运行资源准备脚本：

```powershell
python scripts/prepare_heldout_assets.py
```

它校验固定数据包、上游 Reflexion 文件和模型权重，只提取登记的 10 道开发题与 30 道留出题，并下载校验官方 b12244 Vulkan 运行库。权重、发行包和数据不提交 Git。

## 启动前检查与正式执行

在 WSL 仓库根目录运行：

```bash
export PATH=/root/p3-heldout-venv/bin:$PATH
python -m unittest discover -s tests -p test_baseline.py
python -m unittest discover -s tests -p test_local_reflection_position.py
python -m unittest discover -s tests -p test_heldout.py
python scripts/run_heldout.py --check-only
```

三组测试共 8 项。`--check-only` 检查 30 个登记任务、固定版本、源文件哈希和 C 的插入位置，不连接模型服务器。

在 Windows 仓库根目录启动：

```powershell
python scripts/launch_heldout_windows.py
```

启动器先运行原开发集第一题的 A/B/C 检查，再运行 30 道留出题。开发题的成功率不决定是否进入正式评估；只要求三组执行完整、首轮记录一致。正式任务内轮转 A/B/C 顺序，逐项保存结果。每个任务均核对三组首次尝试的动作、反馈和结束结果指纹，不一致立即保留错误并停止。

启动器针对本轮 RTX 4060 和 `/root/p3-heldout-venv/bin/python` 环境编写，不是任意机器的自动部署工具。迁移设备时应明确记录新的硬件和运行库，不伪造本轮设备标识。

## 结果与复算

每次运行使用新的日志目录，不覆盖旧运行。`manifest.json` 保存冻结输入和执行源码哈希；`trace.jsonl` 保存逐步观察、动作、模型请求与回复、反思和重试记忆；`task_results.jsonl` 保存完成的单元；`summary.json` 在单元完成后更新，未完成时明确标记 `running`、`failed` 或 `interrupted`。启动器另记录 GPU、运行库、服务命令和总墙钟时间。

只有全部 90 单元成功结束，才运行：

```powershell
python scripts/analyze_heldout.py logs/<heldout-run-id>
```

分析脚本需要 `matplotlib`、`numpy`，它们用于画图，不属于推理设置。它先独立核对完整覆盖、首轮一致性、状态重置、记忆传递、动作上限和成本，再导出 CSV、JSON、PNG、可编辑 SVG 和矢量 PDF。部分结果会被拒绝作为正式完整报告。

恢复率分母为各组实际首次失败数；不将三次尝试当作三道独立任务。`inference_seconds` 是后端 prompt 与 generation 时间之和，不能与 GPU 内核时间、完整服务墙钟或学校分配时长混用。没有依据汇总成功数补造显著性或置信区间。

## 技术中断后的恢复

若运行因服务超时退出，保留原日志并在同一设备恢复：

```powershell
python scripts/launch_heldout_windows.py --resume-from logs/<failed-heldout-run-id>
```

恢复前核对原任务、种子、配置、C 内容与位置、游戏文件、底层 agent 源码、GPU 和运行库哈希。已完成单元原样保留，只从初始状态重新执行未完成单元。新单元的首次尝试继续与保留结果核对；技术失败成本单独记入 `recovery.previous_incomplete_cost`，不计为一个有效任务结果。超时未返回部分的 token 与推理时间可能缺失，明确标为记录下界。启动器运行期间阻止系统自动休眠，不更改模型推理参数。
