# Data and pipeline

## 1. Data

| File | Source | Updated | Notes |
|---|---|---|---|
| `data/us_prices.json.gz` | Yahoo Finance daily bars | every trading day (`merge.py`) | 121 tickers from 2014-01: the 101-stock universe, SPY, QQQ, ^VIX, ^TNX, ^IRX, ... Fields: t o h l c v a (a = adjusted close) |
| `data/earnings.json` | Yahoo Finance quoteSummary | with prices | next earnings dates of the representatives, reminders only |
| `data/extra_prices.json` | Yahoo Finance | with prices | cache for tickers outside the universe (volume page) |
| `data/macro_fred.json` | FRED (St. Louis Fed) | Mondays | rates, inflation, jobs series and CPI / payrolls / PCE release dates |
| `data/macro_cal.json` | Federal Reserve website | Mondays | FOMC meeting dates |
| `data/ff_factors_daily.csv` | Kenneth French data library | by hand | Fama-French factors + momentum, for the factor attribution |

`load.py` turns the bars into adjusted OHLC (O/H/L scaled by a/c); `C` is the adjusted close, `Craw` the raw close.

## 2. What each update does (`run.sh`)

```
bash run.sh <us_prices_update.json.gz>
```

| Step | Script | Input | Output |
|---|---|---|---|
| 1 merge prices | `merge.py` | update file | `data/us_prices.json.gz` |
| 2 v3 report | `report.py` | prices, `policy.json`, earnings dates | `dash/meta, market, picks, portfolio, trades, equity, stats, attribution.json` (stats include the excess Sharpe, beta/alpha and the blended benchmark) |
| 2b v4 report | `report.py policy_v4.json dash/v4` | prices, `policy_v4.json`, earnings dates | the same files under `dash/v4/` |
| 3 v3 vs v4 | `v4.py` (uses `pit.py`) | `policy.json`, `policy_v4.json` | `dash/v4_summary, v4_positions, v4_orders, v4_curve, v4_picks.json`, plus `v4_decomp, v4_yearly, v4_regimes.json` for the analysis page |
| 4 risk check | `daily_check.py` | prices, `dash/picks.json`, earnings dates | `dash/alerts.json` (Chinese `msg` and English `msg_en`) |
| 5 volume and macro | `context.py` | prices, macro cache | `dash/volume, volume_daily, macro, macro_monthly, macro_events.json`; appends reminders to `alerts.json` |

Steps 2b, 3 and 5 only print a WARNING on failure; v3 is not affected.

### Fetching prices

Yahoo Finance does not allow direct server downloads, so `fetch_recent.js` runs in a browser on a `query1.finance.yahoo.com` page: it requests daily bars in batches, gzips them and downloads `us_prices_update.json.gz`.

- Scheduled tasks: run automatically in Claude's built-in browser (7 days daily, 16 days for the weekly report).
- By hand: `python3 tools/fill_fetch.py 7 > /tmp/fetch.js`, open `https://query1.finance.yahoo.com/v8/finance/chart/SPY`, paste into the developer console.

`fetch_macro.js` works the same way on the FRED and FOMC calendar pages and produces `macro_fred.json` and `macro_cal.json`.

## 3. Scheduled tasks (Claude)

| Task | Time (Beijing) | What it does |
|---|---|---|
| Daily risk check | Tue–Fri 10:30 | fetch 7 days of prices → `run.sh` → upload dashboard data → phone notification for "high" / "medium" alerts |
| Weekly report | Mon 10:30 | fetch 16 days of prices and macro data → `run.sh` → upload → send the weekly report |

Both only feed new prices, never change a parameter, and write the results back to the project folder on your computer. Pushing to GitHub is up to you:

```bash
git add . && git commit -m "update $(date +%F)" && git push
```

## 4. Viewing the results: this site and the Claude dashboard

| This site (`docs/`, `docs/en/`) | Claude dashboard | Data |
|---|---|---|
| Home (v3 / v4 switch) | Overview | alerts, market, portfolio, meta (v4 reads `dash/v4/`) |
| Daily → Orders and holdings | Orders and holdings | picks, trades |
| Daily → Trades | Orders and holdings | trades |
| Daily → Macro and volume | Macro and volume | macro, macro_monthly, macro_events, volume |
| Strategy → v4 candidate | v4 comparison | v4_summary, v4_positions, v4_orders, v4_curve, v4_picks |
| Results → v3 vs v4 analysis | — | portfolio, attribution, trades of `dash/` and `dash/v4/`; v4_decomp, v4_yearly, v4_regimes |
| Results → Performance | Backtest | equity, stats, attribution (this site also has the interactive chart) |
| Strategy → Rules | Rules | meta |

- **This site** is built on your Mac; every table and chart is generated from `dash/*.json` at build time, in Chinese and in English. With the auto-rebuild installed (`bash tools/docs_autobuild.sh install`), it is rebuilt after every data write-back; just refresh the browser. Double-clicking `Docs.command` also rebuilds and opens it.
- **The Claude dashboard** gets its data from the scheduled tasks and is handy on a phone. Its page code lives in the dashboard's own database; `dash/index.html` is a local backup copy. The "real account" tabs are hidden and their datasets are empty.

## 5. Alerts (`dash/alerts.json`)

| Level | Kind | Condition |
|---|---|---|
| High | Market drop | SPY down ≥ 3% in a day |
| High | Below 200-day | SPY closes below its 200-day average after being above (reminder only) |
| Medium | Back above 200-day | the reverse |
| High / Medium | VIX spike | VIX ≥ 30 (high), or up ≥ 30% in a day (medium) |
| Medium | Paper fill | a v3 paper limit order filled today |
| High / Medium | Paper stop / take profit / time exit | sold today (stop = high) |
| Medium | Near stop | an open lot closed within 2% of its stop |
| Medium | Earnings soon | a traded representative reports within 1–3 days |
| Medium | Order near earnings | this week's buy order reports within 7 days (the rule does not skip it) |
| Medium | Macro release soon | FOMC / CPI / payrolls / PCE within 3 trading days (`context.py`) |
| Medium | Heavy-volume drop | a representative fell on ≥ 2x its 20-day average volume (`context.py`) |
| None | All clear | none of the above |

Macro and volume alerts are reminders only and never change the rules.

## 6. Data audit and metadata

- `python3 tools/audit_prices.py` → `reports/price_audit.md|csv`, `reports/dividend_events.csv`, `reports/execution_impact.csv`: coverage, missing days, OHLC consistency, large moves, dividend events, one-day adjustments above 2%, and how many trades change outcome when replayed on as-traded prices.
- `python3 tools/build_metadata.py` → `metadata/security_master.csv` (name, industry, category, snapshot market cap and role in v3 / v4 for every ticker) and `metadata/universe_history.csv` (every January: each stock's point-in-time market cap, rank and whether it was picked). The universe is a fixed 2025-10 snapshot, not historical index membership.

## 7. Training and research

Research is not part of the daily flow; it uses `python3 -m trainer` with configs in `configs/`. See [Training and research](training.md).
