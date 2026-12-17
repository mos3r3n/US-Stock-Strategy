# 代码导览

项目里每个文件做什么、读什么、写什么，以及一次每周决策在代码里是怎么走的。代码和配置用英文书写；面向你的输出（仪表板、文档站、提示）用中文。

## 1. 文件一览

核心代码是 `usstrat/` 包，按层次分模块：每个模块只依赖它上面的层，不反过来依赖。根目录只留策略文件、命令入口和 `run.sh`。

```
usstrat/
  paths.py  config.py  policy.py      文件位置；冻结日等常量；读策略文件、当期代表股
  data.py                             行情文件 → 每只股票一个 DataFrame；现金股息；实际成交价（按拆股调整）
  signals.py                          波动率特征与估计（SIGMAS、sigma_at）、每周决策日
  rangemodel.py                       冻结的区间模型：未来区间、交易计划（只用于展示）
  execution.py                        单笔交易：限价成交、止盈 / 止损 / 到期
  rules.py                            个股资金权重、暂停规则、大盘过滤
  pit.py                              时点选股规则 M（v4 每年的代表股）
  portfolio.py                        逐日组合模拟、统计、基准
  metrics.py                          风险调整指标、70/30 基准、收益来源拆分
  report.py  compare.py  alerts.py    每日任务：单个策略的报告、v3 与 v4 对照、风险提示
  context.py  merge.py                成交量与宏观、并入行情更新
  __main__.py                         命令行：python3 -m usstrat {merge|report|compare|check|context|run}
```

| 文件 | 作用 | 读 | 写 |
|---|---|---|---|
| `policy.json` / `policy_v4.json` | v3（在用、冻结）/ v4（并行候选）参数；v4 含每年代表股 `picks_schedule` 和规则 `pit_rule` | — | — |
| `usstrat/paths.py`、`config.py`、`policy.py` | 项目路径；冻结日 `CUTOFF`、模拟盘起点 `PAPER` 等常量；`load_policy('v3'|'v4'|路径)`、`current_picks` | 策略文件 | — |
| `usstrat/data.py` | `load()` 读行情（复权 O/H/L/C、成交量、原始收盘价）；`dividends()` 从复权因子算现金股息；`as_traded()` 只按拆股调整的实际价格 | `data/us_prices.json.gz` | — |
| `usstrat/signals.py` | 波动率特征与估计（`SIGMAS`、`sigma_at`）、每周决策日（`decision_dates`）、区间模型拟合用的工具 | 行情 | — |
| `usstrat/rangemodel.py` | “未来区间”（`ranges`）与交易计划（`plan`） | v3 策略的分位表 | — |
| `usstrat/execution.py` | 单笔交易：限价、成交、止盈止损、到期（`track`），以及成交缓冲、止损滑点、成交当天的处理 | 策略 | — |
| `usstrat/rules.py` | `weights`（类别权重 × 1/σ）、暂停规则 `RULES`、大盘过滤 `regime_mult` | 策略 | — |
| `usstrat/pit.py` | 时点选股规则 M：每年 1 月按当时市值生成名单（`extend`） | 策略的 `pit_rule` | — |
| `usstrat/portfolio.py` | 逐日组合模拟（`simulate`）：选股、下单、资金、QQQ 长期仓、闲置资金、利息、股息；`stats`、`bench` | 行情、策略 | — |
| `usstrat/metrics.py` | 扣无风险夏普、Sortino、Calmar、β/α、70/30 基准、收益来源拆分 | 净值、交易 | — |
| `usstrat/report.py` | 一个策略的完整报告：推荐买单、模拟盘、交易（含每笔盈亏）、回测统计、收益来源 | 行情、策略、财报日期 | `dash/*.json`（v3）或 `dash/v4/*.json` |
| `usstrat/compare.py` | v3 与 v4 并排：前向状态、持仓、新单、累计收益、每年名单、对比分析数据 | 两个策略文件 | `dash/v4_*.json` |
| `usstrat/alerts.py` | 风险提示：大盘、VIX、模拟盘成交 / 止损 / 止盈、财报临近 | 行情、`dash/picks.json` | `dash/alerts.json` |
| `usstrat/context.py` | 成交量与宏观数据（只作展示和提醒） | 行情、宏观缓存 | `dash/volume*`、`dash/macro*`，追加提示 |
| `usstrat/merge.py` | 把雅虎更新文件并入行情文件 | 更新文件 | `data/us_prices.json.gz` |
| `report.py`、`v4.py`、`daily_check.py`、`context.py`、`merge.py` | 根目录入口，只调用 `usstrat` 里对应的 `main()`；保留给 `run.sh`、定时任务和习惯用法 | — | — |
| `run.sh` | 一次跑完每日流程（等同 `python3 -m usstrat run`，另外在装了 Sphinx 时重建文档） | — | — |
| `fetch_recent.js`、`fetch_macro.js` | 在浏览器里取雅虎日线、FRED 宏观数据 | 网页 | 下载文件 |
| `trainer/` | 训练框架（见 [训练与研究](training.md)），通过 `usstrat.portfolio` 模拟，和每日流程用同一套代码 | YAML、策略 | `research/runs/` |
| `configs/` | 实验配置（YAML，英文，带注释） | — | — |
| `tests/test_core.py` | 单元测试：股息接口、每个模拟开关在已知价格路径上的效果、默认值等于现行做法、v4 名单可复现、配置检查。`python3 -m unittest discover tests` | — | — |
| `tools/` | `build_docs.py` 构建文档（中英文）；`audit_prices.py` 行情与股息审计 → `reports/`；`build_metadata.py` 证券主表与每年名单 → `metadata/`；`local_update.sh`、`docs_autobuild.sh` 本机重算与自动重建；`fill_fetch.py` 生成取数脚本 | — | — |
| `docs/_ext/gen_results.py`、`curves.py` | 构建文档时按语言生成表格和收益曲线数据 | `dash/`、`research/` | `_generated/`、`_static/gen/` |
| `research/` | 按日期的研究脚本与结果（`2026-10-28_v3/` 按改包之前的目录写成，只作记录） | — | — |

## 2. 每日流程（`run.sh`）

```
us_prices_update.json.gz ─► merge.py ─► data/us_prices.json.gz
                                              │
          ┌───────────────────────────────────┼────────────────────────────┐
          ▼                                   ▼                            ▼
   report.py（v3）                 report.py policy_v4.json dash/v4      v4.py
   dash/*.json                     dash/v4/*.json                       dash/v4_*.json
          │
          ▼
   daily_check.py ─► dash/alerts.json ◄─ context.py（成交量、宏观提醒）
          │
          ▼
   tools/build_docs.py（装了 Sphinx 时）─► 文档站
```

## 3. 一次每周决策在代码里怎么走

以 `portfolio.simulate` 的一个决策日（每周最后一个交易日）为例：

1. **当期名单**：v3 用固定的 `picks`；v4 从 `picks_schedule` 取当天有效的名单，新的一年由 `pit.extend` 按 `pit_rule` 补上。
2. **暂停**：`rules.RULES[exclude_rule]`（`track52`）检查每只股票过去 52 周已平仓交易，平均亏损就暂停。
3. **权重**：`rules.weights()` 按类别权重 `cat_weight` 分资金，类内按 1/σ 分给各股票（σ 来自 `signals.sigma_at` → `signals.SIGMAS[sigma_key]`）。
4. **候选**：跳过不交易的类别、暂停的股票、已有 `max_positions` 批的股票。
5. **排序**：`select = rev` 时按本周收益 ÷ (σ·√5) 从小到大，即折算后跌得最多的先买。
6. **选股**：依次取，直到每周 `weekly_k`、每月 `monthly_max` 的名额用完；同一类最多 `per_cat` 只。
7. **下单**：单笔额度 = 本金 × 个股权重 ÷ `max_positions` × `slot_mult`；有 `cap_single` 时再截到单只上限；不超过可用资金（可以卖出闲置的 QQQ 补足）。
8. **成交与卖出**（价格默认用股息复权价；`exec_prices: split` 时改用实际成交价，现金股息由 `load.dividends` 算出、在除息日记入）：`execution.track` 计算限价 B = 收盘价 × exp(−`entry_a` · σ · √5)，接下来 5 个交易日最低价触及就成交；然后按 `exit_by_cat` / `tp_fixed` / `sl_fixed` 挂止盈止损，最长持有 `hold` 天。
9. **闲置资金**：扣除挂单和一周预留后，余额的 `spy_frac` 买 `park`（QQQ）；现金按 13 周国库券利率逐日计息。

`usstrat/report.py` 在最新一天调用同样的逻辑，得到“下周推荐买入”：同一套代码既做回测，也给出实际买单，避免两者不一致。

## 4. 研究流程

```
configs/experiments/*.yaml ─► python3 -m trainer run|eval ─► research/runs/<name>/
research/2026-12-03_pit/pit_universe.py ─► policy_v4.json、research/2026-12-03_pit/policy_v3_pitM.json
research/2026-12-03_validation/validate.py ─► walk-forward、PBO、Deflated Sharpe、退市情景、Carhart 归因
```

研究只产生新的策略文件和结果表，从不改写 `policy.json` 和 `policy_v4.json`（`pit_universe.py` 只重写 v4 的名单字段，结果与现有名单一致时文件不变）。

## 5. 中文与英文

- 配置文件（`configs/*.yaml`）、代码、注释用英文。
- 策略文件里的 `cn`（中文股票名）、`catname`（类别名）以及报告里的状态（如“止盈”“持仓中”）是给面板显示的中文数据。
- 文档站有简体中文、繁體中文和英文三套，右上角可以切换；繁體版由简体版构建后用 OpenCC（`tools/vendor/opencc/`）自动转换；英文版里股票只显示代码，状态翻译成英文。
