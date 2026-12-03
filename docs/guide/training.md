# 训练与研究：`trainer`

`trainer` 是只做研究的训练框架：读入一个策略文件作为起点，按 YAML 配置里写的时间窗口、评分、约束和搜索空间，逐个模拟候选参数、打分、挑出最好的一组，并写出结果表和候选策略文件。它**从不修改** `policy.json` 和 `policy_v4.json`，每日流程（`run.sh`）也不依赖它。

配置文件和代码都用英文书写，配置里的注释解释了每个选项；本页用中文说明。

## 1. 一次训练的完整流程

```
configs/experiments/xxx.yaml
        │  extends: ../base.yaml（逐层合并）
        ▼
 trainer.config  读取并合并配置 ── trainer.schema  检查参数名和取值（写错直接报错并提示正确名字）
        │
        ▼
 起点策略 = base_policy 文件 + defaults（补缺失字段）+ overrides（改写）
        │
        ▼
 trainer.cli  把窗口里的 cutoff / latest 换成具体日期（所有候选用同一组日期）
        │
        ▼
 trainer.search  生成候选：grid（全部组合）或 coordinate（逐步，每步在上一步最优上试）
        │          每个候选先按 search.derive 重算派生参数（如 weekly_k = 4 × per_cat）
        ▼
 trainer.evaluate  对每个候选、每个窗口调用 portfolio.simulate（逐日模拟），算指标
        │          结果按“参数 + 窗口”缓存；--workers N 时多进程并行
        ▼
 trainer.objective  在 role: score 的窗口上取 metric，按 aggregate 汇总，扣 penalty，检查 constraints
        │
        ▼
 trainer.output  写出 selection.csv、compare.csv、summary.md、policy_<name>.json、config.resolved.yaml、log.txt
```

## 2. 常用命令

```bash
python3 -m pip install --user -r requirements.txt                          # pandas、numpy、pyyaml
python3 -m trainer params                                                  # 列出全部策略参数、含义、v3 / v4 的当前值
python3 -m trainer show configs/experiments/v4_cap_grid.yaml               # 打印合并后的配置并检查，不运行
python3 -m trainer eval configs/experiments/compare_current.yaml           # 只对照 compare 里的策略，不搜索（约 1 分钟）
python3 -m trainer run  configs/experiments/v4_cap_grid.yaml --workers 4   # 搜索（24 组，约 1 分钟）
```

- `--workers N`：并行进程数。0 = CPU 核数 − 1；M 芯片 MacBook Air 建议 4–6。
- `--out DIR`：输出目录，默认取配置里的 `output_dir`。
- `params --policy a.json b.json`：查看任意策略文件的参数值。

## 3. 时间窗口：用哪段数据挑参数

| 窗口 | 区间 | 角色 | 用途 |
|---|---|---|---|
| `train_2015_18` | 2015-01 至 2018-12 | `score` | 评分 |
| `train_2019_22` | 2019-01 至 2022-12 | `score` | 评分 |
| `train_2023_25` | 2023-01 至 2025-10-24（冻结日） | `score` | 评分 |
| `train_full` | 2015-01 至 2025-10-24 | `report` | 只列在表里 |
| `reference` | 2025-10-27 至最新 | `reference` | 只列在表里，从不参与挑选 |

- **为什么分三段**：每段从 9 万美元重新模拟，评分取三段的平均（或最差）。一组参数要在牛市、熊市和震荡里都过得去，而不是只靠某一段大行情。
- **为什么不用 `reference` 挑选**：这是冻结后的数据。看过它再挑参数，它就不再是样本外检验了。
- 每个窗口都是独立的一次模拟，起点没有持仓。

## 4. 评分、约束和惩罚

```yaml
objective:
  metric: sharpe_rf        # Sharpe of returns in excess of 13-week T-bills (recommended)
  aggregate: mean          # mean | min | median across the scoring windows
  constraints:             # optional: reject a candidate if any scoring window breaks a limit
    maxdd: {min: -0.22}    #   max drawdown no deeper than -22%
    max_single: {max: 0.20}
  penalty: {vol: 0.5}      # optional: score -= 0.5 x mean annual volatility
```

| 指标 | 含义 |
|---|---|
| `sharpe_rf` | 扣 13 周国库券后的年化夏普（推荐） |
| `sharpe` | 不扣无风险利率的夏普（早期研究的口径，复现旧结果时用） |
| `sortino`、`calmar` | 只看下行波动的夏普；年化收益 ÷ 最大回撤 |
| `cagr`、`total`、`vol`、`maxdd` | 年化收益、累计收益、年化波动、最大回撤 |
| `alpha_qqq`、`beta_qqq`（及 `_spy`） | 对 QQQ（或 SPY）的回归：β 和年化 α |
| `max_single` | 期间单只股票占净值的最高比例 |
| `share_stocks`、`util`、`trades` | 个股交易占总盈亏的比例、平均投入比例、交易笔数 |

- `aggregate: min` 更保守：一组参数的分数由它最差的那一段决定。
- 不满足约束的候选分数记为 −∞，原因写在 `selection.csv` 的 `rejected` 列。
- 配置检查会拒绝不认识的指标名。

## 5. 搜索方法

**网格（`mode: grid`）**：把每个参数的取值做笛卡尔积，全部评估。适合 2–3 个参数、每个几档取值。

```yaml
search:
  mode: grid
  grid:
    cap_single: [null, 0.15, 0.10]              # null = no cap
    per_cat: [1, 2]
    entry_a: {from: 0.3, to: 0.7, step: 0.1}    # a range, both ends included
```

**逐项（`mode: coordinate`）**：按顺序一步调一组参数，每步在上一步选出的最优参数上试该步全部选项，取最高分（并列取先写的那个）。适合参数多、全网格太慢的情况，但每一步都在“挑最好的”，训练期成绩会偏高。

```yaml
search:
  mode: coordinate
  steps:
    - {name: sizing, grid: {slot_mult: [2, 3], spy_frac: [0.5, 1.0]}}
    - {name: tech exits, param: exit_by_cat.2.tp_fixed, values: [0.06, 0.08, 0.10]}
    - name: pause rule
      options:                                  # listed alternatives, each may change several parameters
        - {label: track52, set: {exclude_rule: track52}}
        - {label: none, set: {exclude_rule: none}}
```

**派生参数**（`search.derive`）：每个候选设置完参数后重算，表达式只能用参数名、数字、`+ - * / // ( )` 和 `min`、`max`、`round`。`base.yaml` 里设了 `weekly_k: 4 * per_cat`、`monthly_max: 15 * per_cat`，所以只改 `per_cat` 时每周、每月上限会跟着变。

**参数检查**：所有写在 `search`、`overrides`、`defaults`、`compare.set` 里的参数名和取值都会对照下面的参数表检查。写错名字（如 `slot_multi`）会直接停下并提示“是不是 `slot_mult`”；有固定选项的参数（如 `regime`）取值不对也会报错。如果搜索里出现“流程生成”或“记录”类参数，会给出提示。

## 6. 策略参数说明

下表由 `trainer/schema.py` 生成，v3 / v4 两列是策略文件里的当前值（“—”表示文件里没有这个字段，按默认值处理）。

- **可调**：可以放进搜索。
- **研究开关**：做过实验的选项，v3 / v4 都没用。
- **流程生成**：由分类、区间模型或时点选股流程生成，不要在 trainer 里直接改。
- **记录**：说明性字段，模拟不读。

路径里的 `<c>` 是类别编号：1 医药、2 大型科技、3 半导体与 AI 硬件、4 防御与消费、5 经济周期。例如 `exit_by_cat.2.tp_fixed` 是大型科技类的止盈。

```{include} ../_generated/params.md
```

## 7. 实验配置字段

| 字段 | 说明 |
|---|---|
| `extends` | 继承的配置（相对路径，可以是列表、可多层）。字典逐层合并，列表整体替换 |
| `name`、`title`、`description` | 名称（也是输出文件名的一部分）、标题、说明 |
| `base_policy` | 起点策略文件 |
| `defaults` | 策略文件缺失时补上的值 |
| `overrides` | 在起点策略上直接改写的参数（不参与搜索） |
| `settings` | `capital` 本金、`workers` 进程数、`max_single_step` 单股占比检查间隔、`report_all_windows` 是否每个候选都跑全部窗口 |
| `windows` | 时间窗口与角色（见第 3 节） |
| `objective` | 评分（见第 4 节） |
| `search` | `mode`、`grid` 或 `steps`、`derive`（见第 5 节） |
| `compare` | 结果表里一起列出的策略：`id`、`label`、`policy`，可选 `set` 在该策略上临时改参数 |
| `output_dir` | 输出目录 |
| `result_label`、`result_policy` | 本次结果在对照表里的名字；写出的策略文件的 `name` / `version` / `note` |
| `docs` | `true` / `false`：是否在“研究过程 → 新实验”里显示 |

## 8. 输出文件

| 文件 | 内容 |
|---|---|
| `selection.csv` | 每个候选的评分、淘汰原因和各窗口指标（列名 `指标|窗口`） |
| `compare.csv` | `compare` 列出的策略（加上本次结果）在全部窗口上的指标 |
| `summary.md` | 可读的摘要：选出的参数、各窗口夏普 / 年化 / 回撤 / 单股占比 |
| `policy_<name>.json` | 本次选出的策略（只有 `run` 才写），研究用，不会被每日流程读取 |
| `config.resolved.yaml` | 实际使用的完整配置（合并后，日期已换成具体值） |
| `log.txt` | 运行日志 |

## 9. 现有实验

| 配置 | 方式 | 说明 | 输出 |
|---|---|---|---|
| `compare_current.yaml` | eval | v3 与 v4 在 5 个窗口上的对照；也是首页收益曲线的策略列表 | `research/compare_current/` |
| `v4_cap_grid.yaml` | grid | 单股上限 × 每类只数 × 单笔额度，24 组（v4 仓位参数的来源） | `research/runs/v4_cap_grid/` |
| `pit_compare.yaml` | eval | 固定代表股与时点选股的对照（选择偏差） | `research/runs/pit_compare/` |
| `pit_cap_grid.yaml` | grid | 同一网格，基础换成时点选股的 v3（稳健性检查） | `research/runs/pit_cap_grid/` |

`v4_cap_grid` 的结果与原始脚本 `research/2026-12-03_v4_cap/cap_test.py` 逐项一致，可以当作框架的回归测试。训练之外的检验（walk-forward、过拟合概率、退市情景、因子归因）在 `research/2026-12-03_validation/validate.py`，见 [研究过程](../results/research.md)。

## 10. 新增一个实验并显示在网站上

1. 新建 `configs/experiments/exp_<名字>.yaml`（文件名以 `exp_` 开头），写 `extends: ../base.yaml`、`name`、`title`、`description`、`base_policy`（通常是 `policy_v4.json`）、`output_dir: research/runs/exp_<名字>` 和 `search`。第一个选项写现行做法，表格里的“较第一行”就以它为基准。保留 `settings: {report_all_windows: true}`，网站表格才有训练全段和参考期的列。
2. 先检查：`python3 -m trainer show configs/experiments/exp_<名字>.yaml`。
3. 运行：`python3 -m trainer run configs/experiments/exp_<名字>.yaml --workers 4`。想在 v3 上再测一次，建 `exp_<名字>_v3.yaml`，只写 `extends`、`name`、`base_policy: policy.json`、`output_dir`。
4. 重建文档（双击 `Docs.command`），结果出现在“研究过程 → 新实验”。结论文字写在 `docs/results/research.md`。决定不采用后，把配置和结果删掉，并在“已放弃的方案”表里补一行原因。

## 11. 从研究到上线

1. 只用 `score` 窗口挑选；`reference` 只看不挑。
2. 选出的参数写成新文件（如 `policy_v5.json`），不覆盖 `policy.json`。
3. 先作为并行候选跑前向模拟：`python3 report.py policy_v5.json dash/v5` 出完整报告，并加进 `v4.py` 的对照列表，记录前向起算日。
4. 用 `research/2026-12-03_validation/validate.py` 的方法检查：walk-forward、过拟合概率、相对 70/30 组合的 Deflated Sharpe。
5. 前向积累足够长（建议至少一年、上百笔交易）且相对 70/30 组合仍有优势，再考虑替换，并在 [变更记录](../reference/changelog.md) 里写明。

## 12. 小心过拟合

- 搜索的参数越多、取值越细，训练期成绩越好看，前向越容易失望。逐项搜索每一步都在挑最好的，会放大这种偏差。
- 选中的值落在搜索范围边缘（如额度 ×4），说明结果还在往极端走。
- 相邻取值之间评分跳动大，说明是噪声。
- 参数平面很平（很多组分数差不多）时，挑“最好”的那组没有意义，选最简单、最分散的。
- 优先接受“训练期几乎不变、风险明显变小”的改动（如单股上限），而不是“训练期大幅变好”的改动。
- 代表股、分类这类“流程生成”的东西如果用了事后信息，训练再严谨也会偏乐观；先修正它们（见“选择偏差”），再谈调参。
