# 数据与运行流程

## 1. 数据

| 文件 | 来源 | 更新 | 说明 |
|---|---|---|---|
| `data/us_prices.json.gz` | 雅虎财经日线 | 每个交易日（`merge.py`） | 121 个代码，2014-01 起：101 只股票池、SPY、QQQ、^VIX、^TNX、^IRX 等。字段：t o h l c v a（a = 复权收盘价） |
| `data/earnings.json` | 雅虎财经 quoteSummary | 随行情 | 21 只代表股的下次财报日期，只作提醒 |
| `data/extra_prices.json` | 雅虎财经 | 随行情 | 股票池之外的代码缓存（成交量页用） |
| `data/macro_fred.json` | FRED（圣路易斯联储） | 每周一 | 利率、通胀、就业序列和 CPI / 非农 / PCE 发布日 |
| `data/macro_cal.json` | 美联储官网 | 每周一 | FOMC 议息日期 |

`load.py` 把日线转成复权 OHLC（O/H/L 按 a/c 比例调整），`C` 为复权收盘价，`Craw` 为原始收盘价。

## 2. 每次更新做什么（`run.sh`）

```
bash run.sh <us_prices_update.json.gz>
```

| 步骤 | 脚本 | 输入 | 输出 |
|---|---|---|---|
| 1 并入行情 | `merge.py` | 更新文件 | `data/us_prices.json.gz` |
| 2 v3 报告 | `report.py` | 行情、`policy.json`、财报日期 | `dash/meta, market, picks, portfolio, trades, equity, stats, attribution.json`（stats 含扣无风险夏普、β/α 和混合基准） |
| 3 v4 对照 | `v4.py` | `policy.json`、`policy_v4a.json`、`policy_v4c.json` | `dash/v4_summary, v4_positions, v4_orders, v4_curve.json` |
| 4 风险检查 | `daily_check.py` | 行情、`dash/picks.json`、财报日期 | `dash/alerts.json` |
| 5 成交量与宏观 | `context.py` | 行情、宏观缓存 | `dash/volume, volume_daily, macro, macro_monthly, macro_events.json`；向 `alerts.json` 追加提示 |

第 3、5 步失败只打印 WARNING，不影响 v3。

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

## 4. 仪表板

仪表板是一个 Claude 私有页面，页面代码存在它自己的数据库里（`dash/index.html` 是一份本地副本）。每个数据集指向一份上传的 JSON 文件：

| 页签 | 数据集（= `dash/*.json`） |
|---|---|
| 概览 | alerts、market、portfolio、meta |
| 下单与持仓 | picks（下周推荐、全部代表股）、trades（模拟盘交易记录、当前持仓） |
| v4 对照 | v4_summary、v4_positions、v4_orders、v4_curve |
| 回测 | equity、stats、attribution |
| 宏观与成交量 | macro、macro_monthly、macro_events、volume、volume_daily |
| 规则 | meta |

“真实账户”“我的交易”两个页签已隐藏，对应的数据集为空。

### 在 Mac 上本地查看

`tools/build_dashboard.py` 把 `dash/index.html`、全部 `dash/*.json`、d3（`tools/vendor/`，ISC 许可）和一个小运行时打包成一个独立的 `dashboard.html`：

- 运行时模拟 Claude 仪表板的接口（`dash.data`、`dash.onData`、`dash.calc`、`dash.params` 等），所以页面代码不用改，两边显示一致。
- 不联网，也不上传任何东西；跟随系统深浅色。
- `--open`：生成后用浏览器打开（`Dashboard.command` 就是这条命令）。
- `--serve PORT`：只监听 127.0.0.1 的本地服务，每次刷新都重新读取 `dash/*.json`。
- `dashboard.html` 是生成文件，已写入 `.gitignore`。

修改仪表板页面时，先改 Claude 仪表板，再把页面代码同步到 `dash/index.html`，两边才会一致。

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

## 6. 训练与研究

研究不在每日流程里，用 `python3 -m trainer`，配置写在 `configs/`。见 [训练框架](training.md)。
