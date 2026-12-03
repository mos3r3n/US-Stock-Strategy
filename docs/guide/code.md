# 代码导览

项目里每个文件做什么、读什么、写什么，以及一次每周决策在代码里是怎么走的。代码和配置用英文书写；面向你的输出（仪表板、文档站、提示）用中文。

## 1. 文件一览

| 文件 | 作用 | 读 | 写 |
|---|---|---|---|
| `policy.json` | v3 冻结参数（在用） | — | — |
| `policy_v4.json` | v4 参数（并行候选），含每年代表股名单 `picks_schedule` 和规则 `pit_rule` | — | — |
| `config.py` | 从 `policy.json` 读出冻结日 `CUTOFF`、模拟盘起点 `PAPER` 等常量 | `policy.json` | — |
| `load.py` | 读行情文件，转成每只股票一个 DataFrame（复权 O/H/L/C、成交量、原始收盘价） | `data/us_prices.json.gz` | — |
| `engine.py` | 波动率特征与估计（`SIGMAS`）、每周决策日（`decision_dates`）、区间模型工具 | 行情 | — |
| `live.py` | 单笔交易：限价、成交、止盈止损、到期（`track`），以及“未来区间”（`ranges`） | 策略参数 | — |
| `portfolio.py` | 逐日组合模拟（`simulate`）：选股、下单、资金、QQQ 长期仓、闲置资金、现金利息；暂停规则 `RULES` | 行情、策略 | — |
| `pit.py` | 时点选股规则 M：每年 1 月按时点市值生成新名单（`extend`） | 策略的 `pit_rule` | — |
| `metrics.py` | 指标：扣无风险夏普、Sortino、Calmar、β/α、70/30 混合基准、盈亏拆分 | 净值、交易 | — |
| `report.py` | 一个策略的完整报告：推荐买单、模拟盘、交易、回测统计、收益来源 | 行情、策略、财报日期 | `dash/*.json`（v3）或 `dash/v4/*.json`（v4） |
| `v4.py` | v3 与 v4 并排：前向状态、持仓、新单、累计收益、每年名单、对比分析数据 | 两个策略文件 | `dash/v4_*.json` |
| `daily_check.py` | 风险提示：大盘、VIX、模拟盘成交 / 止损 / 止盈、财报临近 | 行情、`dash/picks.json` | `dash/alerts.json` |
| `context.py` | 成交量与宏观数据（只作展示和提醒） | 行情、宏观缓存 | `dash/volume*`、`dash/macro*`，追加提示 |
| `merge.py` | 把雅虎更新文件并入行情文件 | 更新文件 | `data/us_prices.json.gz` |
| `fetch_recent.js`、`fetch_macro.js` | 在浏览器里取雅虎日线、FRED 宏观数据 | 网页 | 下载文件 |
| `run.sh` | 一次跑完每日流程 | — | — |
| `trainer/` | 训练框架（见 [训练与研究](training.md)） | YAML、策略 | `research/runs/` |
| `configs/` | 实验配置（YAML，英文，带注释） | — | — |
| `research/` | 按日期的研究脚本与结果 | — | — |
| `tools/build_docs.py` | 构建文档站（中文和英文两套） | `docs/` | `docs/_build/html` |
| `tools/local_update.sh`、`tools/docs_autobuild.sh` | 本机重算报告并重建文档；安装 / 卸载自动重建 | — | — |
| `tools/fill_fetch.py` | 生成可以粘贴到浏览器控制台的取数脚本 | — | — |
| `tests/test_core.py` | 单元测试：股息接口、每个模拟开关在已知价格路径上的效果、默认值等于现行做法、v4 名单可复现、配置检查。`python3 -m unittest discover tests` | — | — |
| `tools/audit_prices.py` | 行情完整性与股息、复权审计；实际成交价重放的影响 | 行情 | `reports/` |
| `tools/build_metadata.py` | 证券主表和每年股票池名单 | 行情、两个策略文件 | `metadata/` |
| `docs/_ext/gen_results.py`、`curves.py` | 构建文档时生成表格和收益曲线数据 | `dash/`、`research/` | `docs/_generated/` |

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
2. **暂停**：`RULES[exclude_rule]`（`track52`）检查每只股票过去 52 周已平仓交易，平均亏损就暂停。
3. **权重**：`weights()` 按类别权重 `cat_weight` 分资金，类内按 1/σ 分给各股票（σ 来自 `live.sigma_at` → `engine.SIGMAS[sigma_key]`）。
4. **候选**：跳过不交易的类别、暂停的股票、已有 `max_positions` 批的股票。
5. **排序**：`select = rev` 时按本周收益 ÷ (σ·√5) 从小到大，即折算后跌得最多的先买。
6. **选股**：依次取，直到每周 `weekly_k`、每月 `monthly_max` 的名额用完；同一类最多 `per_cat` 只。
7. **下单**：单笔额度 = 本金 × 个股权重 ÷ `max_positions` × `slot_mult`；有 `cap_single` 时再截到单只上限；不超过可用资金（可以卖出闲置的 QQQ 补足）。
8. **成交与卖出**（价格默认用股息复权价；`exec_prices: split` 时改用实际成交价，现金股息由 `load.dividends` 算出、在除息日记入）：`live.track` 计算限价 B = 收盘价 × exp(−`entry_a` · σ · √5)，接下来 5 个交易日最低价触及就成交；然后按 `exit_by_cat` / `tp_fixed` / `sl_fixed` 挂止盈止损，最长持有 `hold` 天。
9. **闲置资金**：扣除挂单和一周预留后，余额的 `spy_frac` 买 `park`（QQQ）；现金按 13 周国库券利率逐日计息。

`report.py` 在最新一天调用同样的逻辑，得到“下周推荐买入”：同一套代码既做回测，也给出实际买单，避免两者不一致。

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
- 文档站有中文和英文两套，右上角可以切换；英文版里股票只显示代码，状态翻译成英文。
