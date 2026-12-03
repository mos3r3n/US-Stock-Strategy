# Code guide

What each file in the project does, what it reads and writes, and how one weekly decision runs through the code. Code and configs are written in English; output meant for you (dashboard, this site, alerts) is in Chinese, with this English site alongside.

## 1. Files

The core code is the `usstrat/` package, split into layered modules: each module depends only on the layers above it, never the other way round. The project root keeps only the policy files, entry points and `run.sh`.

```
usstrat/
  paths.py  config.py  policy.py      file locations; constants such as the freeze date; reading policies, current representatives
  data.py                             price file -> one DataFrame per stock; cash dividends; as-traded (split-adjusted) prices
  signals.py                          volatility features and estimators (SIGMAS, sigma_at), weekly decision dates
  rangemodel.py                       frozen range model: expected ranges, trade plan (display only)
  execution.py                        one trade: limit fill, take profit / stop / time exit
  rules.py                            capital weights per stock, pause rules, market filters
  pit.py                              point-in-time rule M (v4's yearly representatives)
  portfolio.py                        day-by-day portfolio simulation, statistics, benchmarks
  metrics.py                          risk-adjusted metrics, 70/30 benchmark, P&L attribution
  report.py  compare.py  alerts.py    daily jobs: report for one policy, v3 vs v4, risk alerts
  context.py  merge.py                volume and macro context, merging a price update
  __main__.py                         command line: python3 -m usstrat {merge|report|compare|check|context|run}
```

| File | Role | Reads | Writes |
|---|---|---|---|
| `policy.json` / `policy_v4.json` | v3 (in use, frozen) / v4 (parallel candidate) parameters; v4 includes the yearly lists `picks_schedule` and the rule `pit_rule` | — | — |
| `usstrat/paths.py`, `config.py`, `policy.py` | project paths; constants such as `CUTOFF` and `PAPER`; `load_policy('v3'|'v4'|path)`, `current_picks` | policy files | — |
| `usstrat/data.py` | `load()` reads prices (adjusted O/H/L/C, volume, raw close); `dividends()` derives cash dividends from the adjustment factor; `as_traded()` gives split-adjusted prices as traded | `data/us_prices.json.gz` | — |
| `usstrat/signals.py` | volatility features and estimators (`SIGMAS`, `sigma_at`), weekly decision dates (`decision_dates`), range-model fitting helpers | prices | — |
| `usstrat/rangemodel.py` | "expected ranges" (`ranges`) and the trade plan (`plan`) | v3's quantile table | — |
| `usstrat/execution.py` | one trade: limit, fill, take profit / stop, time exit (`track`), plus fill buffer, stop slippage and fill-day handling | policy | — |
| `usstrat/rules.py` | `weights` (category weight x 1/sigma), pause rules `RULES`, market filter `regime_mult` | policy | — |
| `usstrat/pit.py` | point-in-time rule M: a new list every January by market cap at the time (`extend`) | the policy's `pit_rule` | — |
| `usstrat/portfolio.py` | day-by-day simulation (`simulate`): selection, orders, cash, QQQ sleeve, idle cash, interest, dividends; `stats`, `bench` | prices, policy | — |
| `usstrat/metrics.py` | excess Sharpe, Sortino, Calmar, beta/alpha, 70/30 benchmark, P&L attribution | equity, trades | — |
| `usstrat/report.py` | full report for one policy: buy orders, paper portfolio, trades (with P&L per trade), statistics, P&L sources | prices, policy, earnings dates | `dash/*.json` (v3) or `dash/v4/*.json` |
| `usstrat/compare.py` | v3 and v4 side by side: forward status, holdings, orders, cumulative return, yearly lists, analysis data | both policies | `dash/v4_*.json` |
| `usstrat/alerts.py` | alerts: market, VIX, paper fills / stops / take profits, earnings | prices, `dash/picks.json` | `dash/alerts.json` |
| `usstrat/context.py` | volume and macro data (display and reminders only) | prices, macro cache | `dash/volume*`, `dash/macro*`, extra alerts |
| `usstrat/merge.py` | merges a Yahoo update into the price file | update file | `data/us_prices.json.gz` |
| `report.py`, `v4.py`, `daily_check.py`, `context.py`, `merge.py` | root entry points that just call the matching `main()` in `usstrat`; kept for `run.sh`, the scheduled tasks and habit | — | — |
| `run.sh` | runs the daily flow (same as `python3 -m usstrat run`, plus a docs rebuild when Sphinx is installed) | — | — |
| `fetch_recent.js`, `fetch_macro.js` | fetch Yahoo daily bars / FRED macro data in a browser | web pages | downloaded files |
| `trainer/` | training framework (see [Training and research](training.md)); simulates through `usstrat.portfolio`, the same code as the daily flow | YAML, policies | `research/runs/` |
| `configs/` | experiment configs (YAML, English, commented) | — | — |
| `tests/test_core.py` | unit tests: dividend interface, each simulation switch on a known price path, defaults equal the policy in use, v4 lists reproducible, config checks. `python3 -m unittest discover tests` | — | — |
| `tools/` | `build_docs.py` builds the docs (Chinese and English); `audit_prices.py` price and dividend audit → `reports/`; `build_metadata.py` security master and yearly lists → `metadata/`; `local_update.sh`, `docs_autobuild.sh` local recompute and auto-rebuild; `fill_fetch.py` writes the fetch script | — | — |
| `docs/_ext/gen_results.py`, `curves.py` | generate the tables and chart data at build time, in the build's language | `dash/`, `research/` | `_generated/`, `_static/gen/` |
| `research/` | dated research scripts and results (`2026-10-28_v3/` was written for the pre-package layout and is kept as a record) | — | — |

## 2. Daily flow (`run.sh`)

```
us_prices_update.json.gz ─► merge.py ─► data/us_prices.json.gz
                                              │
          ┌───────────────────────────────────┼────────────────────────────┐
          ▼                                   ▼                            ▼
   report.py (v3)                 report.py policy_v4.json dash/v4      v4.py
   dash/*.json                    dash/v4/*.json                       dash/v4_*.json
          │
          ▼
   daily_check.py ─► dash/alerts.json ◄─ context.py (volume, macro reminders)
          │
          ▼
   tools/build_docs.py (when Sphinx is installed) ─► this site
```

## 3. One weekly decision in the code

For one decision day (the last trading day of a week) in `portfolio.simulate`:

1. **Current list**: v3 uses its fixed `picks`; v4 takes the list valid on that day from `picks_schedule`, and `pit.extend` adds new years from `pit_rule`.
2. **Pause**: `rules.RULES[exclude_rule]` (`track52`) checks each stock's closed trades over the past 52 weeks and pauses it if they lost money on average.
3. **Weights**: `rules.weights()` splits capital by `cat_weight` and, within a category, by 1/sigma (sigma from `signals.sigma_at` → `signals.SIGMAS[sigma_key]`).
4. **Candidates**: skip untraded categories, paused stocks and stocks that already have `max_positions` lots.
5. **Ranking**: with `select = rev`, this week's return / (sigma · sqrt(5)), smallest first, i.e. the largest scaled drop first.
6. **Selection**: take names in order until the weekly `weekly_k` or monthly `monthly_max` limit is used up; at most `per_cat` per category.
7. **Order**: size = capital x stock weight / `max_positions` x `slot_mult`; cut to `cap_single` when set; never more than available cash (idle QQQ can be sold to fund it).
8. **Fill and exit** (dividend-adjusted prices by default; with `exec_prices: split`, as-traded prices, with cash dividends from `load.dividends` credited on ex-dates): `execution.track` sets the limit B = close x exp(−`entry_a` · sigma · sqrt(5)); it fills if a low touches B within 5 trading days; then take profit / stop come from `exit_by_cat` / `tp_fixed` / `sl_fixed`, with a maximum holding of `hold` days.
9. **Idle cash**: after reserving pending orders and one week of new orders, `spy_frac` of the rest buys `park` (QQQ); cash earns the 13-week T-bill rate day by day.

`usstrat/report.py` runs the same logic on the latest day to produce "next week's buy orders": one code path does both the backtest and the live orders, so they cannot disagree.

## 4. Research flow

```
configs/experiments/*.yaml ─► python3 -m trainer run|eval ─► research/runs/<name>/
research/2026-12-03_pit/pit_universe.py ─► policy_v4.json, research/2026-12-03_pit/policy_v3_pitM.json
research/2026-12-03_validation/validate.py ─► walk-forward, PBO, Deflated Sharpe, delisting scenarios, Carhart attribution
```

Research only produces new policy files and result tables and never rewrites `policy.json` or `policy_v4.json` (`pit_universe.py` only rewrites v4's list fields, and leaves the file unchanged when the lists are the same).

## 5. Chinese and English

- Config files (`configs/*.yaml`), code and comments are in English.
- `cn` (Chinese stock names) and `catname` (category names) in the policy files, and statuses in the reports (e.g. "止盈", "持仓中"), are Chinese display data for the dashboard.
- This site exists in Chinese and English (button at the top right). On the English site, stocks are shown by ticker and statuses are translated.
