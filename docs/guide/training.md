# 训练与研究：`trainer`（YAML 配置）

`trainer` 是只做研究的训练框架。它读取一个策略文件作起点，按 YAML 里写的时间窗口、评分、约束和搜索空间去搜索参数，输出结果表和候选策略文件。它从不改动 `policy.json`，日常运行（`run.sh`）也不依赖它。

```bash
python3 -m pip install --user -r requirements.txt        # 含 pyyaml
python3 -m trainer show configs/experiments/v4_cap_grid.yaml  # 打印合并后的完整配置，不运行
python3 -m trainer eval configs/experiments/compare_current.yaml   # 只对照，不搜索（约 1 分钟）
python3 -m trainer run  configs/experiments/v4_cap_grid.yaml  --workers 4   # 搜索（约 1 分钟）
```

- `--workers N`：并行进程数。0 = CPU 核数 − 1；M 芯片 MacBook Air 建议 4–6。
- `--out DIR`：输出目录，默认取配置里的 `output_dir`。

## 1. 模块

| 模块 | 作用 |
|---|---|
| `trainer/config.py` | 读 YAML，处理 `extends` 继承（深合并），检查必填项 |
| `trainer/params.py` | 按点分路径读写参数（如 `exit_by_cat.2.tp_fixed`），展开搜索选项，计算派生参数，补默认值 |
| `trainer/data.py` | 行情只读一次（每个并行进程各一次） |
| `trainer/evaluate.py` | 调用 `portfolio.simulate` 跑一个窗口，算 total / cagr / vol / maxdd / sharpe / util / trades / max_single |
| `trainer/objective.py` | 评分（指标 + 汇总方式 + 惩罚项）与约束（不满足即淘汰） |
| `trainer/search.py` | 网格搜索、逐项（坐标）搜索；结果按“参数 + 窗口”缓存，可并行 |
| `trainer/output.py` | 写 `selection.csv`、`compare.csv`、`policy_<name>.json`、`config.resolved.yaml`、`summary.md`、`log.txt` |
| `trainer/cli.py` | 命令行入口（`run`、`eval`、`show`） |

模拟本身仍由根目录的 `portfolio.py`、`live.py`、`engine.py` 完成，与每日报告用的是同一份代码，所以研究结果和模拟盘口径一致。

## 2. 配置文件

所有实验继承 `configs/base.yaml`，只写需要改的部分：

```yaml
extends: ../base.yaml          # 可以多层继承，字典逐层合并，列表整体替换
name: my_experiment            # 输出文件名用
title: 我的实验
output_dir: research/runs/my_experiment

base_policy: policy.json       # 起点
overrides:                     # 起点上先改的参数（可选）
  spy_frac: 0.5

objective:
  metric: sharpe_rf            # sharpe_rf（推荐）| sharpe | sortino | calmar | cagr | vol | maxdd | alpha_qqq | beta_qqq | max_single | share_stocks …
  aggregate: mean              # 评分窗口之间：mean | min | median
  constraints:                 # 每个评分窗口都要满足，否则淘汰
    maxdd: {min: -0.21}
    max_single: {max: 0.15}
  penalty: {vol: 0.5}          # 可选：评分 -= 0.5 × 评分窗口平均波动

search:
  mode: coordinate             # coordinate（逐项）| grid（全网格）
  derive:                      # 每个候选都重算
    weekly_k: 4 * per_cat
    monthly_max: 15 * per_cat
  steps:                       # coordinate 用
    - {name: 单股上限, param: cap_single, values: [null, 0.15, 0.10]}
    - name: 额度与闲置资金
      grid: {slot_mult: [2, 3], spy_frac: [0, 0.5]}          # 笛卡尔积
    - name: 手工列出
      options:
        - {label: 保守, set: {slot_mult: 1.5, spy_frac: 0}}
        - {label: 激进, set: {slot_mult: 4, spy_frac: 1}}
  # grid:                      # grid 模式用：{路径: [取值…]}

compare:                       # 对照表（全部窗口都跑）
  - {label: v3 现行, policy: policy.json}
  - {label: v3 但不暂停, policy: policy.json, set: {exclude_rule: none}}
```

### 窗口

`configs/base.yaml` 定义了 5 个窗口。日期可以写 `YYYY-MM-DD`，也可以写 `cutoff`、`paper_start`（取起点策略里的值）或 `latest`（数据最后一天）：

| 窗口 | 区间 | role |
|---|---|---|
| train_2015_18 | 2015-01-02 ～ 2018-12-31 | score |
| train_2019_22 | 2019-01-02 ～ 2022-12-30 | score |
| train_2023_25 | 2023-01-03 ～ cutoff（2025-10-24） | score |
| train_full | 2015-01-02 ～ cutoff | report |
| reference | 2025-10-27（v3 模拟盘起点）～ latest | reference |

- `score`：参与评分。
- `report`：只出现在对照表。
- `reference`：冻结后的数据，只能看，不能用来挑。这段已经被反复看过，所以它也不算真正的样本外。

每个窗口都从 9 万美元重新开始模拟。

### 可调参数（路径）

| 路径 | 含义 | v3 取值 |
|---|---|---|
| `cap_single` | 单股上限（占净值） | null |
| `per_cat` | 每类每周最多几只 | 1 |
| `weekly_k` / `monthly_max` | 每周 / 每月新单上限 | 4 / 15 |
| `max_positions` | 同一只股票最多几批 | 3 |
| `slot_mult` | 单笔额度倍数 | 2.0 |
| `spy_frac` | 闲置资金买 QQQ 的比例 | 0.5 |
| `spy_sleeve` | 长期 QQQ 仓比例 | 0.3 |
| `cat_weight.<类>` | 各类资金权重（"1"…"5"） | 见 [规则](../strategy/rules.md) |
| `exit_by_cat.2.tp_fixed` / `.sl_fixed` | 科技类止盈 / 止损 | 0.08 / 0.04 |
| `exit_by_cat.3.tp_fixed` / `.sl_fixed` | 半导体类止盈 / 止损 | 0.12 / 0.04 |
| `tp_fixed` / `sl_fixed` | 其余类止盈 / 止损 | 0.10 / 0.08 |
| `hold` | 最长持有交易日 | 63 |
| `entry_a` | 限价折扣（× σ√5） | 0.5 |
| `exclude_rule` | 暂停规则：none / track52 / track26 / mom6 / rel12 | track52 |
| `select` | 排序：rev / mom / fewest / all | rev |
| `decision` / `entry_window` / `min_z` / `day_k` | 决策频率 weekly / daily；限价单有效交易日数；跌幅门槛（按周波动率折算）；每日检查时每天最多选几只 | weekly / 5 / 无 / 1 |
| `trend_ma` / `trend_band` | 个股趋势过滤：只买收盘价 ≥ band × N 日均线的股票 | 无 / 1.0 |
| `regime` | none / half / ma50 / pause / vix / three（大盘过滤，见研究过程页） | none |
| `park` | 长期仓和闲置资金买什么：QQQ / SPY | QQQ |

`picks`（代表股）和 `cats`（分类）也能改，但改了就要重新做分类与代表股选择（见 `archive/`），不建议在这里直接改。

## 把新实验加到网站上

不需要改任何代码，四步：

1. 写一个新的 YAML，例如 `configs/experiments/exp_myidea.yaml`，文件名必须以 `exp_` 开头。可以参考 `v4_cap_grid.yaml`，或存档里的旧实验（`archive/2026-12-03_rejected/configs/exp_regime.yaml`，复制回来后把 `extends` 改成 `../base.yaml`）。基础策略写 `base_policy: policy_v4m.json`。
2. 改里面的 `name`（与文件名相同）、`title`、`description`、`output_dir: research/runs/exp_myidea` 和 `search` 里的选项。保留 `settings: {report_all_windows: true}`，网站表格才会有训练全段和参考期的年化、回撤列。第一个选项写成“现行做法”（`set: {}`），网站上的“较第一行”就以它为基准。
3. 运行：`python3 -m trainer run configs/experiments/exp_myidea.yaml --workers 4`。想在另一个基础上再测一次，再建一个 `exp_myidea_v3.yaml`，内容只写 `extends: exp_myidea.yaml`、`name`、`base_policy: policy.json`、`output_dir: research/runs/exp_myidea_v3`，同组结果会排在一起（后缀可用 `_v3`、`_v4m`）。
4. 重建文档：双击 `Docs.command`，或 `python3 tools/build_docs.py --open`。新实验会出现在“结果 → 研究过程 → 新实验”里。决定不采用后，把配置和结果移到 `archive/`，网站上就不再显示，在“已放弃的方案”表里补一行原因。

不想显示某个实验，在它的 YAML 里加一行 `docs: false`。想让不以 `exp_` 开头的实验也显示，加 `docs: true`。结论文字（采用或不采用、原因）是手写的，写在 `docs/results/research.md`。

## 3. 现有实验

| 配置 | 方式 | 说明 | 输出 |
|---|---|---|---|
| `compare_current.yaml` | eval | v3 与 v4M 在 5 个窗口上的对照（也是收益曲线的策略列表） | `research/compare_current/` |
| `v4_cap_grid.yaml` | grid | 单股上限 × 每类只数 × 额度，24 组 × 5 个窗口（v4M 仓位参数的来源） | `research/runs/v4_cap_grid/` |
| `pit_compare.yaml` | eval | 固定代表股与时点选股对照（选择偏差） | `research/runs/pit_compare/` |
| `pit_cap_grid.yaml` | grid | 同一网格，基础换成时点选股的 v3（稳健性检查） | `research/runs/pit_cap_grid/` |

`v4_cap_grid` 的结果与 2026-12-03 的原始脚本（`research/2026-12-03_v4_cap/`）逐项一致，以此作为框架的回归测试。已放弃方案的配置（全面重训、大盘过滤、每日策略等）在 `archive/2026-12-03_rejected/configs/`。

## 4. 从研究到上线（约定）

1. 只用 `score` 窗口挑选；`reference` 只看不挑。
2. 选出的参数写成新文件（如 `policy_v5.json`），不覆盖 `policy.json`。
3. 先作为并行对照跑前向模拟（加进 `v4.py` 的版本列表），记录起算日。
4. 前向积累足够长（建议至少半年、几十笔交易）再考虑替换 v3，并在 `docs/reference/changelog.md` 记录。

## 5. 小心过拟合

- 搜索的参数越多、取值越细，训练期成绩越好看，前向越容易失望。逐项搜索每一步都在挑最好的，会放大这种偏差。
- 选中的值落在搜索范围边缘（如额度 ×4），说明结果还在往极端走，要警惕。
- 相邻取值之间评分跳动大（如科技类 +6%/−8% 与其他组合差 0.1 以上），说明是噪声。
- 优先接受“训练期几乎不变、风险明显变小”的改动（如单股上限），而不是“训练期大幅变好”的改动。
