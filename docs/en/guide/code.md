# Code guide

What each file in the project does, what it reads and writes, and how one weekly decision runs through the code. Code and configs are written in English; output meant for you (dashboard, this site, alerts) is in Chinese, with this English site alongside.

## 1. Files

| File | Role | Reads | Writes |
|---|---|---|---|
| `policy.json` | v3 frozen parameters (in use) | — | — |
| `policy_v4.json` | v4 parameters (parallel candidate), including the yearly lists `picks_schedule` and the rule `pit_rule` | — | — |
| `config.py` | constants from `policy.json`: freeze date `CUTOFF`, paper start `PAPER`, ... | `policy.json` | — |
| `load.py` | reads the price file into one DataFrame per stock (adjusted O/H/L/C, volume, raw close) | `data/us_prices.json.gz` | — |
| `engine.py` | volatility features and estimators (`SIGMAS`), weekly decision dates (`decision_dates`), range-model tools | prices | — |
| `live.py` | one trade: limit, fill, take profit / stop, time exit (`track`), and "expected ranges" (`ranges`) | policy | — |
| `portfolio.py` | day-by-day portfolio simulation (`simulate`): selection, orders, cash, QQQ sleeve, idle cash, interest; pause rules `RULES` | prices, policy | — |
| `pit.py` | point-in-time rule M: a new list every January by market cap at the time (`extend`) | the policy's `pit_rule` | — |
| `metrics.py` | metrics: excess Sharpe, Sortino, Calmar, beta/alpha, 70/30 blend, P&L attribution | equity, trades | — |
| `report.py` | full report for one policy: buy orders, paper portfolio, trades, backtest statistics, P&L sources | prices, policy, earnings dates | `dash/*.json` (v3) or `dash/v4/*.json` (v4) |
| `v4.py` | v3 and v4 side by side: forward status, holdings, orders, cumulative return, yearly lists, analysis data | both policies | `dash/v4_*.json` |
| `daily_check.py` | alerts: market, VIX, paper fills / stops / take profits, earnings | prices, `dash/picks.json` | `dash/alerts.json` |
| `context.py` | volume and macro data (display and reminders only) | prices, macro cache | `dash/volume*`, `dash/macro*`, extra alerts |
| `merge.py` | merges a Yahoo update into the price file | update file | `data/us_prices.json.gz` |
| `fetch_recent.js`, `fetch_macro.js` | fetch Yahoo daily bars / FRED macro data in a browser | web pages | downloaded files |
| `run.sh` | runs the daily flow in one go | — | — |
| `trainer/` | training framework (see [Training and research](training.md)) | YAML, policies | `research/runs/` |
| `configs/` | experiment configs (YAML, English, commented) | — | — |
| `research/` | dated research scripts and results | — | — |
| `tools/build_docs.py` | builds this site (Chinese and English) | `docs/`, `docs/en/` | `docs/_build/html` |
| `tools/local_update.sh`, `tools/docs_autobuild.sh` | recompute the reports locally and rebuild the docs; install / remove the auto-rebuild | — | — |
| `tools/fill_fetch.py` | writes a fetch script to paste into the browser console | — | — |
| `tests/test_core.py` | unit tests: dividend interface, each simulation switch on a known price path, defaults equal the policy in use, v4 lists reproducible, config checks. `python3 -m unittest discover tests` | — | — |
| `tools/audit_prices.py` | price integrity, dividend and adjustment audit; impact of as-traded prices | prices | `reports/` |
| `tools/build_metadata.py` | security master and yearly universe lists | prices, both policies | `metadata/` |
| `docs/_ext/gen_results.py`, `curves.py` | generate the tables and chart data at build time, in the build's language | `dash/`, `research/` | `_generated/`, `_static/gen/` |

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
2. **Pause**: `RULES[exclude_rule]` (`track52`) checks each stock's closed trades over the past 52 weeks and pauses it if they lost money on average.
3. **Weights**: `weights()` splits capital by `cat_weight` and, within a category, by 1/sigma (sigma from `live.sigma_at` → `engine.SIGMAS[sigma_key]`).
4. **Candidates**: skip untraded categories, paused stocks and stocks that already have `max_positions` lots.
5. **Ranking**: with `select = rev`, this week's return / (sigma · sqrt(5)), smallest first, i.e. the largest scaled drop first.
6. **Selection**: take names in order until the weekly `weekly_k` or monthly `monthly_max` limit is used up; at most `per_cat` per category.
7. **Order**: size = capital x stock weight / `max_positions` x `slot_mult`; cut to `cap_single` when set; never more than available cash (idle QQQ can be sold to fund it).
8. **Fill and exit** (dividend-adjusted prices by default; with `exec_prices: split`, as-traded prices, with cash dividends from `load.dividends` credited on ex-dates): `live.track` sets the limit B = close x exp(−`entry_a` · sigma · sqrt(5)); it fills if a low touches B within 5 trading days; then take profit / stop come from `exit_by_cat` / `tp_fixed` / `sl_fixed`, with a maximum holding of `hold` days.
9. **Idle cash**: after reserving pending orders and one week of new orders, `spy_frac` of the rest buys `park` (QQQ); cash earns the 13-week T-bill rate day by day.

`report.py` runs the same logic on the latest day to produce "next week's buy orders": one code path does both the backtest and the live orders, so they cannot disagree.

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
