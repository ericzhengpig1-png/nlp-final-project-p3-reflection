# P3｜从失败中学习

AIAA 4051 自然语言处理课程项目

2026-12-06：正式留出评估与独立复算已完成 90/90，A=17/30；B=16/30；C=15/30。直接查看[完整结果与图表](docs/reports/heldout-r04-final.md)。已记录 55/90 超时中断、保留结果和补跑成本。

2026-12-05：新增 [R04 本地正式留出评估](docs/experiments/heldout-local-r04.md)，使用原 30 道留出任务、种子 4051、A/B/C 共 90 单元。状态与证据见[本轮记录](docs/reports/heldout-r04-local-20261205.md)；进行中的快照不代表最终成绩。

我们想知道：**智能体在 ALFWorld 做错一次之后，能不能利用文字反思，在下一次尝试里改变行动、少犯同样的错？**

当前优先在学校 GPU 比较 **A/B/S1/S4**，S2/S3/S5 暂不提交：见[一期短作业运行流程](docs/experiments/school-phase1.md)。先做独立四组冒烟，成功后运行 20 个短批次，共 80 个正式单元，再自动校验合并。实际作业状态见 [AI_SYNC.md](AI_SYNC.md)。历史 M1 复现和结果见 [ALFWorld 与 A/B 基线](docs/experiments/baseline.md)。

## 仓库导航

| 我想做什么 | 从这里开始 |
| --- | --- |
| 查计划、实验说明、论文笔记和历史交接 | [文档索引](docs/README.md)；[研究执行计划](docs/planning/plan.md) · [一页速览](docs/planning/plan.html) |
| 复现 A/B 基线 | `scripts/run_baseline.py` → `configs/` → `src/` |
| 上传仓库并使用学校 GPU | [学校 GPU 操作流程](docs/experiments/school-gpu-runbook.md)：七组共用入口、Slurm/容器脚本、预检和日志回收 |
| 看 Agent 如何执行和反思 | `src/agent/`、`src/environment/`、`src/reflection/` |
| 核对原始提示词、反思和模型版本 | [基线说明](docs/experiments/baseline.md)及 `configs/baseline.json` |
| A/B/C 留出对照 | M2–M3 规划，开发集验证后冻结 C |
| 查成功率、图表或失败案例 | `results/tables/`、`results/figures/`、`results/failure_analysis/` |
| 找某次运行的完整轨迹 | 从结果里的运行编号查 `logs/README.md` 的定位方式 |
| 接手队友的工作 | [AI_SYNC.md](AI_SYNC.md) 看近期交接；共享 Notion 看负责人、截止日期和验收标准 |

## 目录结构

以下是按 Notion 规划整理的目标目录，文件随里程碑逐步加入。实际安装和运行命令在 M1 基线验证后补到本页。

```text
nlp-final-project-p3-reflection/
├── README.md                         # 仓库入口与复现指南
├── AI_SYNC.md                        # 两人的进展、证据和下一棒
├── .github/
│   └── pull_request_template.md      # 改动、验证和证据的填写模板
├── .gitignore                        # 排除凭据、本地环境和大型产物
├── requirements.txt                  # Python 包依赖
├── environment.yml                   # Conda 环境和 Python 版本
├── configs/
│   ├── model.yaml                     # 模型版本、上下文和解码设置
│   ├── alfworld.yaml                  # ALFWorld 环境和数据路径
│   └── experiment.yaml                # A/B/C 条件、种子、任务划分及重试上限
├── prompts/
│   ├── original_reflection.txt        # B 组的原始 Reflexion 反思提示词
│   └── student_reflection.txt         # C 组的自定义反思提示词
├── src/
│   ├── agent/                         # 生成动作，组织交互和重试循环
│   ├── environment/                   # 封装 ALFWorld 的重置、观察和动作接口
│   ├── reflection/                    # 生成反思，将文本交给下一次尝试
│   ├── evaluation/                    # 计算成功率、恢复率和成本
│   └── utils/                         # 共用的配置读取和日志写入
├── scripts/
│   ├── run_baseline.py                # A/B 基线入口，调用 src/ 中的公共实现
│   ├── run_experiment.py              # A/B/S1–S5 开发集筛选与配对汇总
│   ├── run_school_gpu.sh              # 学校分配节点内的服务和实验管理
│   ├── school_gpu.sbatch              # 一张 GPU 串行七组的 Slurm 模板
│   ├── school_gpu_phase1.sh           # 当前学校账号的 UniScheduler 入口
│   └── analyze_results.py             # 从日志生成指标表和图表
├── tests/                             # 验证环境重置、尝试上限和指标计算
├── docs/
│   ├── README.md                      # 文档用途与位置索引
│   ├── planning/                      # 宏观计划 plan.md 与一页速览 plan.html
│   ├── experiments/                   # baseline.md、anchor_attempt1.md
│   ├── papers/                        # 论文阅读笔记（当前仅占位）
│   ├── handoffs/                      # 历史交接与本次迁移检查记录
│   ├── experiment_protocol.md         # 实验变量、任务划分与指标定义（待补）
│   └── decisions/                     # 影响复现的技术决定及证据
├── data/
│   └── README.md                      # 数据来源、获取方式和固定任务 ID 的位置
├── logs/
│   └── README.md                      # 日志字段、运行编号及完整轨迹的定位方法
└── results/
    ├── tables/                        # 基线和正式评测的指标表，区分数据划分
    ├── figures/                       # 用于报告与海报的结果图表
    └── failure_analysis/              # 失败分类、案例分析和对应轨迹证据
```

## 基线代码和实验结果怎么放

- **基线代码进仓库。** `scripts/run_baseline.py` 是 A/B 组的运行入口，复用 `src/` 的 Agent、环境和评估逻辑。把对应的依赖、模型与实验配置、B 组提示词、固定任务编号一并版本化。复用的 ALFWorld 和 Reflexion 上游代码记录来源和固定版本，并在复现说明里写清获取方式。
- **可公开的结果进 `results/`。** 保存基线与正式评测的汇总表、图表和失败案例。表格注明开发集或留出集、A/B/C 条件、运行编号和对应 Git 提交。每次运行关联配置、模型与提示词版本、任务 ID、随机种子、指标与 GPU 耗时。
- **完整轨迹按运行编号归档。** 日志包含每步观察、动作、环境反馈、反思及运行成本，也保留失败运行。小型且可公开的轨迹可以随案例提交，大量或受限日志放团队共享的实验产物位置。通过 `logs/README.md` 说明日志格式和查找方式，在 Notion「实验与结果」中维护内部链接。模型权重、大型原始数据和凭据由本地或团队存储管理。

## 初始化顺序

| 阶段 | 进仓库的内容 |
| --- | --- |
| 首次提交 | `README.md`、`AI_SYNC.md`、`.gitignore`、PR 模板 |
| M1 基线跑通 | A/B 入口和公共实现、环境配置、B 组提示词、任务划分、实测复现命令、基线结果和日志索引 |
| M2–M3 对照实验 | C 组提示词、冻结后的实验协议与配置、A/B/C 运行和分析脚本、正式结果和日志索引 |

## 实验设计

在文本交互环境 ALFWorld 中复用 Reflexion 实现，固定一个开源指令微调模型，只做推理实验。

开发筛选使用 `configs/seven_arm.json`：A/B/S1–S5 × 固定 10 题 × 种子 4051/4052；原 `baseline.json` 保持不变。学校准备环境执行 `python scripts/run_experiment.py --check-only` 可校验冻结资源，不加载模型。正式启动与获批预算分开，命令见学校流程。C 由开发结果决定，当前入口不读取留出任务。

| 条件 | 第一次失败后怎么重试 |
| --- | --- |
| A · 无反思 | 从相同初始状态重试，重试时无反思记忆 |
| B · 原始反思 | 使用原始 Reflexion 反思提示词和记忆机制 |
| C · 自定义反思 | 替换反思提示词，其余设置与 B 保持一致 |

- **开发与评测**：用固定 10 个开发任务调试。在 30 个留出任务上正式评测，评测前冻结 C。每个任务最多尝试 3 次，每次最多 30 个环境动作。每次重试恢复相同初始环境，成功即停。
- **评估**：统计首次成功率、三次内累计成功率、首次失败后的恢复率，以及模型调用数、输入输出词元和 GPU 耗时。恢复率按各组实际分子和分母报告。
- **证据**：样本充足时分析 5–10 组失败到重试的真实轨迹，区分反思错误、反思正确但行动未纠正、行动得到纠正。团队预算上限为 30 GPU 小时。

## 分工与进度

| 暂定角色 | 主责 | 需要给队友留下的东西 |
| --- | --- | --- |
| 实验与工程 | 环境、模型部署、A/B 基线、运行脚本、日志和指标 | 可复现命令、配置版本、PR、运行编号与产物链接 |
| 研究与分析 | 文献、C 组提示词、失败分类、案例、报告与海报 | 设计理由、提示词版本、标注依据和报告可用的证据 |

双方交叉复核关键实验，能各自讲清 A/B/C 流程及关键代码。具体人名、分工和调整以共享 Notion 为准。

**M0 准备 → M1 跑通 A/B → M2 设计并冻结 C → M3 完成对照评测 → M4 分析与海报 → M5 复现与交付**

海报展示为 **2026-12-07**，代码与最终报告截止为 **2026-12-14**。当前阶段与任务状态见 Notion。

## 怎样让队友看得见你的进展

- **开始任务**：在 Notion 确认负责人和验收标准。工程任务在同一条 Notion 记录挂 GitHub Issue 或 PR。项目状态统一在 Notion 更新。
- **提交代码**：一个功能分支对应一件事，`main` 保持可运行。PR 写清做了什么、如何验证、结果或日志在哪，由另一人复核。
- **交接关键进展**：阶段变化、重要决策、实验完成或出现阻塞时，先更新 Notion 或 GitHub 的原始记录，再在 `AI_SYNC.md` 记一条交接。用一句话写明「谁做了什么 → 证据在哪 → 谁接手、什么时候完成」。先拉取最新 `main`，通过 PR 保留双方的更新。
- **记录实验**：每次运行有唯一编号，关联 Git 提交、模型/提示词版本、任务 ID、种子和解码配置，并附指标、GPU 耗时与轨迹位置。失败运行也保留记录。
- **积累评分证据**：可运行命令和 PR 对应代码，带轨迹的结果表和案例对应报告分析，流程图和图表对应海报。Notion「评分标准与交付物」关联这些证据。

**填写示例（仅示范）**：实验负责人完成 A 组开发集试跑 → PR `#编号`、运行 `run_id` → 研究负责人在约定日期前复核失败轨迹。
