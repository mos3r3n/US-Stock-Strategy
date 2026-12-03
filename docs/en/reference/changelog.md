# Changelog

The Chinese changelog has the full detail; this is the English summary.

## 2026-12-03

**Representative refresh study (user question: renew quarterly, by 6- or 12-month performance)**
- `usstrat/pit.py` gains research options (absent in `pit_rule` = the old rule M; v4's lists are identical): `freq` (Y yearly / H half-yearly / Q quarterly), `rank` (`mcap`, or `ret126` / `ret252` / `ret252_21` = past 6 months / 12 months / 12 months skipping the last one) and `pool` (first the pool x N largest caps of the category, then the best performers). Each list uses only prices before its date. `trainer/schema.py` documents the new parameters.
- `configs/experiments/rep_refresh.yaml`: v3, v4 and eight refresh variants; results in `research/runs/rep_refresh/`.
- Result: **not adopted, v4 unchanged**. Re-picking by return swings from window to window (quarterly + 12-month return: excess Sharpe 1.14 in 2015-18 but 0.58 in 2019-22). The best three-window averages are yearly + 12-month return (1.19) and quarterly + 12-1 month return (1.17), only slightly above v4 (1.11), and both are clearly worse in the sealed reference period (Sharpe 0.25 / 0.32 against 1.27 for v4). Quarterly refresh by market cap does not lift the worst window either. The universe is the 2025-10 top 100, which already leans toward names that kept growing and helps return-ranking in particular, so small training-period leads are not reliable.

**P&L amount for every trade**
- `trades.json` (report.py) and `v4_positions.json` (v4.py) gain `pnl` (USD after 0.05% costs on each side; realised for closed lots, at the latest close for open ones). The Trades page shows a P&L column, totals and the best / worst trade; the dashboard's trade and v4 position tables show it too.

**Execution and price assumptions, data audit, security metadata (third external review)**
- New simulation switches (defaults unchanged; v3 / v4 output byte-for-byte the same): `exec_prices: split` (fills, exits and marks on as-traded prices, cash dividends credited on ex-dates, dividends derived from the adjustment factor by `load.dividends`), `fill_day_exits`, `fill_buffer`, `stop_slip`, `apply_cash_spread`.
- `configs/experiments/execution_check.yaml`: v3 / v4 under each assumption and all together. Training conclusions hold; v3's post-freeze result depends on one heavy MSFT position and is fragile, v4 is far more stable.
- `tools/audit_prices.py`: price integrity, OHLC consistency, dividend events, large adjustments and the impact of as-traded prices, written to `reports/`.
- `tests/test_core.py`: 13 unit tests checking on constructed price paths that each simulation switch really changes fills / exits, that defaults equal the policy in use, plus the dividend interface, v4 lists and config checks (they found `cat_weight` and `exit_by_cat` missing from the parameter reference, now added).
- The Carhart attribution reports a 95% confidence interval for alpha (Newey-West).
- `tools/build_metadata.py`: `metadata/security_master.csv`, `metadata/universe_history.csv`; the docs now label every backtest a "fixed-universe retrospective backtest".

**Docs and training framework; Chinese and English docs**
- New pages: "v3 vs v4 analysis" (generated: P&L sources of the two paper portfolios, list x sizing split, P&L by category and stock, monthly, yearly and by market regime), "Code guide", "Glossary". The home page gets "Where things stand".
- Correction: v4 was earlier described as "losing less in bear markets, earning less in bull markets". That came from simulations restarted every year; with continuous simulation the pattern does not hold, and the text was corrected.
- `trainer`: new `python3 -m trainer params` (every parameter, its meaning and current values) and `trainer/schema.py` (the parameter reference); wrong parameter names or values in a config stop the run with a suggestion; search values can be ranges `{from, to, step}`; output and messages are in English.
- "Training and research" rewritten: end-to-end flow, windows, score and constraints, both search modes, the parameter reference (generated from `trainer/schema.py`), config fields, output files, adding an experiment, going live.
- Config files (`configs/*.yaml`) and code comments are in English, with an explanation for each option in the configs; Chinese display names for config labels come from `docs/_ext/labels.py`.
- The docs site exists in Chinese and English (`docs/en/`), switched with the button at the top right; alerts carry an English message (`msg_en`).
- `v4.py` also writes `v4_decomp`, `v4_yearly`, `v4_regimes`; `v4_curve` includes QQQ.

**v4M renamed v4; v3 and v4 both run in full, switchable on the pages**
- `policy_v4m.json` → `policy_v4.json`; rules and lists unchanged.
- Other v4 variants (v4A, v4C, v4R, v4L), rule S and rejected experiments deleted (recoverable from git commit 2ec72e6). "v4 rules with fixed picks" in the selection-bias comparison is built from `policy_v4.json` with `set`.
- `report.py` produces a full report for any policy: `python3 report.py policy_v4.json dash/v4`; `run.sh` and `tools/local_update.sh` run it every time.
- Docs: "Strategy: v3 / v4" buttons on the home, orders, trades and performance pages (`docs/_static/strat.js`), remembered in the browser.

**Validation layer**
- `research/2026-12-03_validation/validate.py`: yearly walk-forward over the 24-combination point-in-time grid (real restarts with switching costs), PBO via CSCV, Deflated Sharpe, delisting-scenario Monte Carlo, Carhart four-factor + QQQ attribution (Newey-West t-stats). Factor data in `data/ff_factors_daily.csv`. No parameter changed.

**Only sensible variants kept**
- `pit.py` (rule M) and the point-in-time candidate (then v4M) with the frozen 2025-10-24 market-cap snapshot; fixed a bug where historical market caps were converted with the latest price. Robustness check `pit_cap_grid.yaml`.

**All tables in the docs site; offline dashboard removed**
- "Daily" pages (orders and holdings, trades, macro and volume) generated from `dash/*.json`; `tools/docs_autobuild.sh` rebuilds the site after each data write-back.

**Point-in-time representatives, data and universe audit, experiment collection**
- `portfolio.py` supports `picks_schedule`; `research/2026-12-03_pit/`; `research/2026-12-03_data_audit/`; experiments under `research/runs/exp_*` are collected on the research page automatically.

**Research: daily decisions, thresholds, short holds, trend filter**
- Research switches `decision`, `entry_window`, `min_z`, `day_k`, `trend_ma`, `trend_band` (defaults leave v3 unchanged). Every daily variant was worse than weekly decisions; not adopted.

**Risk-adjusted metrics and three retests (after an external review)**
- `metrics.py`: excess Sharpe, Sortino, Calmar, beta / alpha to QQQ and SPY, the 70/30 blend, P&L attribution; added to `dash/stats.json` and `dash/attribution.json`. Market filters and volatility stops rejected.

**Docs site, interactive chart, training framework, project layout**
- Sphinx site (MyST, Furo) built by `tools/build_docs.py`; interactive return chart with selectable periods and strategies; `trainer/` with YAML configs, grid / coordinate search, derived parameters, parallelism and caching; research in `research/` by date, old versions in `archive/`.

**Strategy and privacy**
- `cap_single` and `per_cat` switches in `portfolio.py` (absent from `policy.json`, so v3 is byte-for-byte unchanged). Real-account data and scripts deleted; `.gitignore` still blocks those file names.

## 2026-11-10
- Real-account display paused (user request).

## 2026-11-05
- Volume and macro data added (`context.py`, `fetch_macro.js`), display and reminders only.

## 2026-10-28
- v3-QQQ becomes the only frozen policy in use (`policy.json`).

## 2026-10-27
- 2015–2025 retraining (v1b / v2b); training ends 2025-10-24, sealed afterwards; paper portfolio from 2025-10-27.
