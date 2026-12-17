# 变更记录

## 2026-12-17

**繁體中文（用户要求）**
- 文档站新增繁體中文版（`docs/_build/html/zh-tw/`），右上角“简体 · 繁體 · English”切换。繁體版不另写源文件：`tools/build_docs.py` 用简体源文件构建后，把页面、脚本和数据（含收益曲线标签、小结页）用 OpenCC `s2tw` 逐字转换。转换器 `opencc-python-reimplemented`（Apache-2.0）放在 `tools/vendor/opencc/`，不需要另装。

**每日小结与周小结（用户要求）**
- 新增 `tools/summaries.py`，`run.sh` 最后一步调用：每个交易日写 `docs/summaries/daily/<日期>.md`，每周写 `docs/summaries/weekly/<年>-W<周>.md`（本周未结束时随每日运行更新），英文版在 `docs/en/summaries/`。内容只来自 `dash/*.json` 和行情文件，不进入策略、不改任何参数。
- 每天的提示与关键数字另存 `data/summary_log/<日期>.json`，周小结据此列出本周每天的提示（记录从 2026-12-16 起）。
- 文档站加 GitHub 仓库链接：每页页脚的 GitHub 图标、每页右上角“在 GitHub 查看源文件”按钮、首页链接与卡片。
- 文档站侧栏新增“小结”。每日风险检查和周一周报两个定时任务会自动生成并写回。

## 2026-12-03

**代表股更新频率与排序依据的研究（用户提出：按季度、按半年或一年的表现更新）**
- `usstrat/pit.py` 增加研究选项（`pit_rule` 里不写就是原来的规则 M，v4 的名单逐项相同）：`freq`（Y 每年 / H 每半年 / Q 每季度）、`rank`（`mcap` 市值，或 `ret126` / `ret252` / `ret252_21` 过去 6 个月 / 12 个月 / 12 个月去掉最近 1 个月的涨幅）、`pool`（先取本类市值最大的 pool×N 只再按涨幅挑）。每份名单只用该日之前的价格。`trainer/schema.py` 补了对应的参数说明。
- `configs/experiments/rep_refresh.yaml`：v3、v4 和 8 种更新方式的对比，结果在 `research/runs/rep_refresh/`。
- 结论：**不采用，v4 不变**。按涨幅换名单在三个训练窗口里忽好忽坏（例如“每季度、12 个月涨幅”的超额夏普在 2015–18 为 1.14，2019–22 只有 0.58）；三段平均最好的是“每年、12 个月涨幅”（1.19）和“每季度、12–1 个月涨幅”（1.17），只比 v4（1.11）高一点，而冻结后的参考期两者都明显更差（夏普 0.25 / 0.32，v4 为 1.27）。每季度按市值更新也没有改善最差窗口。另外股票池是 2025 年 10 月的前 100 名，本身偏向后来涨得多的股票，对按涨幅选股尤其有利，所以训练期的小幅领先不可靠。

**每笔交易的盈亏金额**
- `report.py` 的 `trades.json` 和 `v4.py` 的 `v4_positions.json` 增加 `pnl`（美元，扣两边各 0.05% 成本；已平仓为实现盈亏，持仓中按最新收盘价计）。文档“交易记录”页加“盈亏（美元）”列和合计、单笔最多赚 / 亏；“下单与持仓”的浮动盈亏改用这个字段；Claude 仪表板的交易记录和 v4 持仓表也加了这一列。

**成交与价格口径、数据审计、证券元数据（回应第三份外部审查）**
- 新的模拟开关（默认不变，v3 / v4 输出与之前逐字节相同）：`exec_prices: split`（按实际成交价成交、止盈止损和估值，现金股息在除息日记入，股息由 `load.dividends` 从复权因子算出）、`fill_day_exits`（成交当天查哪些卖出）、`fill_buffer`（成交要求最低价低于限价多少）、`stop_slip`（止损滑点）、`apply_cash_spread`（现金利率扣 0.3%）。
- `configs/experiments/execution_check.yaml`：v3 / v4 在这些假设下逐项和叠加的对比。训练期结论不变；v3 的冻结后成绩依赖一次重仓微软，很脆弱，v4 稳定得多。
- `tools/audit_prices.py`：行情完整性、OHLC 一致性、股息事件、大幅调整、实际成交价重放影响，写到 `reports/`。
- `tests/test_core.py`：13 个单元测试，在构造的价格路径上逐个验证模拟开关确实改变成交 / 卖出，默认值与现行做法一致，股息接口、v4 名单和配置检查（发现并补上了参数说明表里缺的 `cat_weight`、`exit_by_cat`）。
- Carhart 归因增加 α 的 95% 置信区间（Newey-West）。
- `tools/build_metadata.py`：`metadata/security_master.csv`、`metadata/universe_history.csv`；文档明确标注“固定股票池回溯”。

**文档与训练框架整理；中英文文档**
- 新页面：“v3 与 v4 对比分析”（自动生成：两个模拟盘的收益来源、名单 × 仓位规则拆分、按类别 / 股票盈亏、逐月、逐年、不同市况）、“代码导览”、“术语表”。首页加“当前结论”。
- 更正：之前说 v4“熊市少亏、牛市少赚”，来自每年重新开始的模拟；连续模拟下这个规律不成立，已改正。
- `trainer`：新增 `python3 -m trainer params`（全部参数、含义、当前值）和 `trainer/schema.py`（参数说明表）；配置里写错参数名或取值会直接报错并提示；搜索取值可以写成区间 `{from, to, step}`；输出与提示改为英文。
- “训练与研究”页重写：完整流程、窗口、评分与约束、两种搜索、参数说明表（由 `trainer/schema.py` 生成）、配置字段、输出文件、新增实验、上线流程。
- 配置文件（`configs/*.yaml`）和代码注释改为英文，配置里逐项加了说明；文档表格里的中文名称由 `docs/_ext/labels.py` 对照。
- 文档站有中文和英文两套，右上角切换（`docs/en/`）。
- `v4.py` 另写出 `v4_decomp`、`v4_yearly`、`v4_regimes`，`v4_curve` 加 QQQ。

**v4M 改名为 v4；v3 与 v4 同时完整运行，页面可切换**
- `policy_v4m.json` 改名为 `policy_v4.json`，策略 id 从 v4M 改为 v4，规则和名单不变。下面较早的条目仍写作 v4M。
- 其它 v4 方案（v4A、v4C、v4R、v4L）、规则 S 和被否决的实验已删除（`archive/2026-12-03_rejected/`），可在 git 历史提交 2ec72e6 找回。时点选股对照里的“v4 规则 · 固定代表股”改用 `set` 从 `policy_v4.json` 生成。
- `report.py` 可以给任何策略出完整报告：`python3 report.py policy_v4.json dash/v4`。`run.sh` 和 `tools/local_update.sh` 每次都会生成 v4 的报告。
- 文档站：首页卡片、“下单与持仓”“交易记录”“表现”页顶部加“查看策略：v3 / v4”按钮（`docs/_static/strat.js`），选择记在浏览器里。
- `research/2026-12-03_audit/audit.py` 改为对比 v3 与 v4。

**验证层（walk-forward、PBO、Deflated Sharpe、退市情景、Carhart 归因）**
- `research/2026-12-03_validation/validate.py`：24 组时点选股网格的逐年 walk-forward（每年重新开始真实模拟，含切换成本）、CSCV 求 PBO、v4M 的 Deflated Sharpe、退市情景蒙特卡洛、Carhart 四因子 + QQQ 归因（Newey-West t 值）。
- 新增因子数据 `data/ff_factors_daily.csv`（Kenneth French 数据库，2014 起，日频）。
- 结论写进“研究过程 → 验证”。不改任何参数。

**只保留合理的方案：v3 + v4M**
- 新增 `policy_v4m.json`（v4C 的仓位规则 + 每年按时点市值重选代表股），取代 v4A、v4C 成为唯一的并行候选，前向从 2026-12-04 收盘起算。没有重新训练。
- 新增 `pit.py`：规则 M 的实现。策略文件里的 `pit_rule` 冻结了规则和 2025-10-24 的市值快照，`portfolio.simulate` 遇到新的一年自动按规则补上名单，`v4.py` 把每年名单写到 `dash/v4_picks.json`。
- 修正时点市值的换算：初版用最新股价作分母，名单会随以后的行情变化；改为固定用 2025-10-24 的股价。
- 稳健性检查 `configs/experiments/pit_cap_grid.yaml`：时点选股下重跑单股上限网格，v4M 的参数排第 4（共 24 组）。
- 归档到 `archive/2026-12-03_rejected/`：`policy_v4a.json`、`policy_v4c.json`、v4R / v4L 重训、规则 S、全部被否决的 `exp_*` 实验。每日流程、交互曲线、对照表只显示 v3、v4M 和基准。
- 仪表板与文档里的 v4 对照只剩 v3 与 v4M。

**全部表格进文档站，去掉离线仪表板**
- 新增“每日”一组页面：下单与持仓（下周推荐、模拟盘持仓、全部代表股状态与未来区间）、交易记录（含胜率与盈亏比）、宏观与成交量（发布日程、最新数据、月度走势图、量比）。都在构建时从 `dash/*.json` 生成。
- 删除 `tools/build_dashboard.py` 与 `Dashboard.command`：原来离线仪表板里的内容现在都在文档站里。
- `tools/docs_autobuild.sh`：可选的 macOS 后台任务，监视 `dash/meta.json`，每日数据写回后自动重建文档。
- `run.sh` 末尾：本机装了 Sphinx 时顺带重建文档（定时任务的云端环境没有 Sphinx，会自动跳过）。

**时点代表股（point-in-time）**
- `portfolio.py` 支持 `picks_schedule`（按日期切换的代表股名单）：每次决策只给当时名单里的股票下新单，已有持仓照常走完。默认不启用，v3 输出不变。
- `research/2026-12-03_pit/pit_universe.py` 生成每年名单与 4 个研究策略文件；`configs/experiments/pit_compare.yaml` 对照；时点版 v3 / v4C 加入交互曲线和对照表。

**数据与股票池审计**
- `research/2026-12-03_data_audit/`：行情完整性、异常跳动、复权因子检查；用原始价格重放全部交易；查明股票池与代表股的选择时间和规则。结论写进“研究记录”的已知弱点。

**文档：实验结果自动收集**
- “研究过程”页的实验表格自动收集 `research/runs/` 下所有 `exp_*` 实验（同名加 `_v3` / `_v4m` 等后缀的归为一组），新增实验只要写 YAML、运行、重建文档。步骤见“训练框架”页。

**研究：每日下单 + 短持有期 + 个股趋势过滤**
- `portfolio.py` 增加研究开关 `trend_ma`、`trend_band`（默认关闭，v3 输出不变）；实验 `configs/experiments/exp_daily2.yaml`：全部不如每周决策，不采用。

**研究：每日检查、按门槛下单**
- `portfolio.py`、`live.py` 增加研究开关 `decision`（weekly / daily）、`entry_window`、`min_z`、`day_k`；默认值与现行完全一致，v3 输出不变。
- 实验 `configs/experiments/exp_daily*.yaml`：所有每日做法都比每周决策差，不采用。见“研究过程”。

**风险调整指标与三项重测（回应外部评估）**
- 新增 `metrics.py`：扣 13 周国库券的夏普（`sharpe_rf`）、Sortino、Calmar、对 QQQ / SPY 的 β 与年化 α、“70% QQQ + 30% 国库券”混合基准、收益来源拆分（个股 / QQQ / 现金利息）。
- `report.py`：`dash/stats.json` 增加上述指标和混合基准行；新增 `dash/attribution.json`。Claude 仪表板“回测”页的表格增加这些列，并新增“收益从哪里来”表。v3 的其他输出不变。
- `trainer`：结果表增加以上指标；`configs/base.yaml` 的默认评分改为 `sharpe_rf`（v4 两项旧研究在各自配置里保留原口径，可以照旧复现）；参考期起点固定为 2025-10-27。
- `portfolio.py`：`regime` 增加 `pause`、`ma50`、`vix`、`three` 四种大盘过滤（`none`、`half` 不变）。
- 三项重测（`configs/experiments/exp_*.yaml`，结果在 `research/runs/exp_*`）：大盘过滤、按波动率止损不采用；“涨后止损移到成本”只在 v4C 上有效，记为待验证假设。见文档“研究过程”。
- 核查脚本 `research/2026-12-03_audit/`。
- 文档：首页与“表现”页的交互图增加“70% QQQ + 30% 国库券”，表格改为扣无风险夏普、Calmar、β。

**文档站结构与交互图**
- 文档分为四组：策略（规则、v4 候选）、结果（表现、研究过程）、使用指南（快速开始、运行流程、训练框架）、参考（研究记录、变更记录、代码参考）。
- 首页：KPI 卡片、交互收益曲线、v4 前向对照、风险提示、入口卡片。
- 交互收益曲线（`docs/_static/charts.js`）：选时间段（全部、训练期、v3 封存期、v4 前向、今年、近 3 年、近 1 年、近 6 个月、自定义日期）、选策略（v3、v4A、v4C、v4R、v4L、SPY、QQQ）、累计收益或回撤、对数坐标；表格按所选区间重算区间收益、年化、波动、最大回撤、夏普。
- 两种模拟起点：2015-01-02 起连续模拟，或 2025-10-27 起重新用 9 万美元模拟（与模拟盘一致；选封存期或 v4 前向时自动切换）。
- 曲线数据由 `docs/_ext/curves.py` 生成，策略列表取自 `configs/experiments/compare_current.yaml`；按数据指纹缓存，数据没变不重算。
- 参数对照、单股上限网格、v4 持仓与新单等表格都改为从数据生成，不再手写。

**文档站（Sphinx）**
- `docs/` 改为 Sphinx 项目（MyST 解析 Markdown，Furo 主题）：首页显示最新状态、v3 回测图表、v4 对照和研究方案对照，每次构建时由 `docs/_ext/gen_results.py` 从 `dash/*.json` 和 `research/compare_current/compare.csv` 重新生成；离线仪表板一并放进站点。
- 新增“代码参考”页（autodoc：核心模块、`trainer`、工具），补了 `portfolio.simulate`、`stats`、`bench`、`load` 的文档字符串（不影响计算）。
- 构建：`python3 tools/build_docs.py --open`，或双击 `Docs.command`。Sphinx 设置写在 `tools/build_docs.py` 里，不需要 `docs/conf.py`。

**本地仪表板**
- `tools/build_dashboard.py` 与 `Dashboard.command`：在 Mac 上离线查看同一份仪表板（单个 HTML 文件，或 `--serve` 本地服务）。
- `dash/index.html` 同步为当前仪表板页面（含“v4 对照”页和“模拟盘当前持仓”表）。

**整理与文档**
- 目录重排：研究归入 `research/`（按日期），旧版本归入 `archive/`。日常运行的脚本留在根目录不动（定时任务按这些路径取文件）。
- 新文档：`README.md`、`docs/STRATEGY.md`、`docs/RESULTS.md`、`docs/PIPELINE.md`、`docs/TRAINING.md`、`docs/RESEARCH_LOG.md`、本文件。
- 新增 `requirements.txt`，以及 `tools/fill_fetch.py`（生成可在浏览器控制台运行的取行情脚本）。

**训练框架 `trainer/`（YAML 配置）**
- `python3 -m trainer run|eval|show <config.yaml>`：窗口、评分、约束、搜索空间都写在 `configs/` 里，支持继承、网格 / 逐项搜索、派生参数、并行和缓存。
- 用它重跑了单股上限网格和 v4 重新训练，结果与原始脚本逐项一致；重训用时约 4 分钟，原脚本约 9 分钟（2 核并行加缓存）。
- 新实验 `v4_retrain_lowrisk.yaml`：带回撤与单股约束的重新训练（研究）。

**策略与运行**
- `portfolio.py` 增加两个开关 `cap_single`（单股上限）、`per_cat`（每类每周只数）。`policy.json` 没有这两项，v3 输出与之前逐字节相同。
- 新增 v4 候选 `policy_v4a.json`、`policy_v4c.json` 与 `v4.py`（并行对照，前向从 2026-12-04 收盘起算）；仪表板新增“v4 对照”页。
- `daily_check.py`：删去真实账户相关检查；“买单遇财报”改为读 v3 本周推荐（`dash/picks.json`）。此前它读的是已经删除的真实账户买单，因此一直不会触发。
- `run.sh`：删去真实账户步骤，加入 `v4.py`。
- 仪表板“下单与持仓”页新增“模拟盘当前持仓”表。

**隐私**
- 删除持仓、现金、挂单、券商导出数据，以及 `real_account.py`、`real_policy.py`、`my_trades.py`、`update_lots.py`、`tools/` 下的 moomoo 工具；`.gitignore` 继续挡住这些文件名。

## 2026-11-10
- 真实账户暂停显示（用户要求）。

## 2026-11-05
- 加入成交量与宏观数据（`context.py`、`fetch_macro.js`），只作展示与提醒。

## 2026-10-28
- v3-QQQ 成为唯一在用的冻结策略（`policy.json`）。

## 2026-10-27
- 2015–2025 重新训练（v1b / v2b），训练期截至 2025-10-24，之后封存；模拟盘从 2025-10-27 开始。
