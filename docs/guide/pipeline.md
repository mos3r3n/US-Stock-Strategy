# 数据与运行流程

## 1. 数据

| 文件 | 来源 | 更新 | 说明 |
|---|---|---|---|
| `data/us_prices.json.gz` | 雅虎财经日线 | 每个交易日（`merge.py`） | 121 个代码，2014-01 起：101 只股票池、SPY、QQQ、^VIX、^TNX、^IRX 等。字段：t o h l c v a（a = 复权收盘价） |
| `data/earnings.json` | 雅虎财经 quoteSummary | 随行情 | 21 只代表股的下次财报日期，只作提醒 |
| `data/extra_prices.json` | 雅虎财经 | 随行情 | 股票池之外的代码缓存（成交量页用） |
| `data/macro_fred.json` | FRED（圣路易斯联储） | 每周一 | 利率、通胀、就业序列和 CPI / 非农 / PCE 发布日 |
| `data/macro_cal.json` | 美联储官网 | 每周一 | FOMC 议息日期 |
| `data/ff_factors_daily.csv` | Kenneth French 数据库 | 手动 | Fama-French 因子与动量因子，用于因子归因 |

`load.py` 把日线转成复权 OHLC（O/H/L 按 a/c 比例调整），`C` 为复权收盘价，`Craw` 为原始收盘价。

## 2. 每次更新做什么（`run.sh`）

```
bash run.sh <us_prices_update.json.gz>
```

| 步骤 | 脚本 | 输入 | 输出 |
|---|---|---|---|
| 1 并入行情 | `merge.py` | 更新文件 | `data/us_prices.json.gz` |
| 2 v3 报告 | `report.py` | 行情、`policy.json`、财报日期 | `dash/meta, market, picks, portfolio, trades, equity, stats, attribution.json`（stats 含扣无风险夏普、β/α 和混合基准） |
| 2b v4 报告 | `report.py policy_v4.json dash/v4` | 行情、`policy_v4.json`、财报日期 | `dash/v4/` 下同样的文件 |
| 3 v3 与 v4 对照 | `v4.py`（调用 `pit.py`） | `policy.json`、`policy_v4.json` | `dash/v4_summary, v4_positions, v4_orders, v4_curve, v4_picks.json`，以及对比分析用的 `v4_decomp, v4_yearly, v4_regimes.json` |
| 4 风险检查 | `daily_check.py` | 行情、`dash/picks.json`、财报日期 | `dash/alerts.json`（中文 `msg` 和英文 `msg_en`） |
| 5 成交量与宏观 | `context.py` | 行情、宏观缓存 | `dash/volume, volume_daily, macro, macro_monthly, macro_events.json`；向 `alerts.json` 追加提示 |

第 2b、3、5 步失败只打印 WARNING，不影响 v3。

### 取行情

雅虎财经不允许从服务器直接抓，所以 `fetch_recent.js` 在浏览器里、`query1.finance.yahoo.com` 页面上运行：它按代码批量请求日线，打包成 gzip 并下载为 `us_prices_update.json.gz`。

- 定时任务：在 Claude 内置浏览器里自动运行（每日取 7 天，周报取 16 天）。
- 手动：`python3 tools/fill_fetch.py 7 > /tmp/fetch.js`，在浏览器打开 `https://query1.finance.yahoo.com/v8/finance/chart/SPY`，开发者控制台粘贴运行。

`fetch_macro.js` 同理，分别在 FRED 和美联储 FOMC 日程页面运行，生成 `macro_fred.json`、`macro_cal.json`。

## 3. 定时任务（Claude）

| 任务 | 时间（北京时间） | 做什么 |
|---|---|---|
| 美股每日风险检查 | 周二至周五 10:30 | 取 7 天行情 → `run.sh` → 上传仪表板数据 → 有“高”“中”级提示时推送到手机 |
| 美股策略周报 | 周一 10:30 | 取 16 天行情和宏观数据 → `run.sh` → 上传 → 发周报 |

两个任务都只喂新行情，不改任何参数，并把结果写回电脑上的项目文件夹。提交到 GitHub 由你决定：

```bash
git add . && git commit -m "update $(date +%F)" && git push
```

## 4. 查看结果：文档站与 Claude 仪表板

同一份 `dash/*.json` 有两个出口，内容一致：

| 本文档站（`docs/`） | Claude 仪表板 | 数据（`dash/*.json`） |
|---|---|---|
| 首页（可切换 v3 / v4） | 概览 | alerts、market、portfolio、meta（v4 读 `dash/v4/`） |
| 每日 → 下单与持仓 | 下单与持仓 | picks、trades |
| 每日 → 交易记录 | 下单与持仓 | trades |
| 每日 → 宏观与成交量 | 宏观与成交量 | macro、macro_monthly、macro_events、volume |
| 策略 → v4 候选 | v4 对照 | v4_summary、v4_positions、v4_orders、v4_curve、v4_picks |
| 结果 → v3 与 v4 对比分析 | — | `dash/`、`dash/v4/` 的 portfolio、attribution、trades，v4_decomp、v4_yearly、v4_regimes |
| 结果 → 表现 | 回测 | equity、stats、attribution（文档站另有全部策略的交互曲线） |
| 策略 → 规则 | 规则 | meta |

- **文档站**在你的 Mac 上构建，表格和图都在构建时从 `dash/*.json` 生成。装了自动重建（`bash tools/docs_autobuild.sh install`）后，每日数据一写回就会自动重建，浏览器里刷新即可。每日检查把新数据写回项目文件夹后，双击 `Docs.command` 就会重建并打开，看到的就是最新数据；手动运行 `bash run.sh` 时，如果装了 Sphinx，也会顺带重建文档。
- **Claude 仪表板**由定时任务上传数据，适合在手机上看。页面代码存在仪表板自己的数据库里，`dash/index.html` 是一份本地副本，只作备份。“真实账户”“我的交易”两个页签已隐藏，对应的数据集为空。

## 5. 风险提示（`dash/alerts.json`）

| 级别 | 种类 | 条件 |
|---|---|---|
| 高 | 大盘急跌 | SPY 单日 ≤ −3% |
| 高 | 跌破200日线 | SPY 收盘由上转下穿过 200 日线（策略不减仓，仅提示） |
| 中 | 站回200日线 | 由下转上 |
| 高 / 中 | VIX飙升 | VIX ≥ 30（高），或单日涨 ≥ 30%（中） |
| 中 | 模拟盘模拟成交 | v3 模拟盘当天有限价单成交 |
| 高 / 中 | 模拟盘止损 / 止盈 / 到期平仓 | 当天卖出（止损为高） |
| 中 | 模拟盘接近止损 | 持仓收盘价距止损不到 2% |
| 中 | 财报临近 | 交易类别的代表股 1–3 天内发财报 |
| 中 | 买单遇财报 | 本周推荐买单的股票 7 天内发财报（规则不因此跳过） |
| 中 | 宏观发布临近 | 3 个交易日内有 FOMC / CPI / 非农 / PCE（`context.py`） |
| 中 | 放量下跌 | 代表股当天下跌且成交量 ≥ 20 日均量 2 倍（`context.py`） |
| 无 | 平安 | 以上都没有 |

宏观与成交量提示只作参考，不改变策略规则。

## 6. 数据审计与元数据

- `python3 tools/audit_prices.py` → `reports/price_audit.md|csv`、`reports/dividend_events.csv`、`reports/execution_impact.csv`：覆盖率、缺失日、OHLC 一致性、异常跳动、股息事件、单日超过 2% 的复权调整，以及用实际成交价重放后结果改变的交易笔数。
- `python3 tools/build_metadata.py` → `metadata/security_master.csv`（每个代码的名称、行业、类别、快照市值、在 v3 / v4 中的角色）和 `metadata/universe_history.csv`（每年 1 月每只股票的时点市值、排名、是否入选）。股票池是 2025-10 的固定快照，不是历史成分股。

## 7. 训练与研究

研究不在每日流程里，用 `python3 -m trainer`，配置写在 `configs/`。见 [训练框架](training.md)。
