# Research log and methods

## 1. Versions

| Date | Version | Change | Files |
|---|---|---|---|
| late 2026-10 | v1 | Data from 2020-07, training 2021-01 to 2026-04-22, then six months sealed. Top 100 by market cap, five clusters, 3 representatives per category; volatility ranges and limit buys; take profit +15% / stop −10%; up to 3 lots per stock; 4 a week, 15 a month; largest drop first; pause after a losing 52 weeks | `archive/2026-10-27_v1_v2/` |
| 2026-10-27 | v2 | Removed SNDK, WDC, MU, AVGO; tech representatives raised to 6; tech exits +6% / −4% | same |
| 2026-10-27 | v1b / v2b | Data extended to 2014-01; **training period 2015-01 to 2025-10-24**, sealed from 2025-10-27. Categories, representatives, volatility model and trade grids redone; portfolio rules chosen step by step on the average Sharpe of three training segments | `archive/2026-10-27_v1_v2/retrain_2015/`, `archive/policy_v2b_2026-10-27.json` |
| 2026-10-28 | **v3** | MU back in semis; AAPL and TSM added as representatives; semis +12% / −4%, tech +8% / −4%. User preferences: the 30% sleeve becomes QQQ, idle cash half in QQQ and half in cash (these two were not retrained) | `policy.json`, `research/2026-10-28_v3/` |
| 2026-12-03 | v4A / v4C | Single-stock-cap study: A = v3 + single stock ≤15%; C = ≤10%, 2 per category, size x3. Deleted; C's sizing rules live on in v4 | `research/2026-12-03_v4_cap/` (old files in git 2ec72e6) |
| 2026-12-03 | v4R / v4L | Full retrains (unconstrained / with risk constraints). Good training numbers but deeper drawdowns; deleted | git 2ec72e6 |
| 2026-12-03 | Data and universe audit | No missing or wrong prices; selection bias confirmed; the adjustment method changes about 0.1 point a year | `research/2026-12-03_data_audit/` |
| 2026-12-03 | Checks and retests, daily strategies | Excess Sharpe, beta/alpha, blended benchmark, P&L attribution; market filters, trailing stops, volatility stops, daily orders all rejected | `research/2026-12-03_audit/` (rejected experiments deleted, in git 2ec72e6) |
| 2026-12-03 | Point-in-time representatives | Representatives re-picked every year by market cap at the time to measure selection bias: most of v3's alpha came from hindsight | `pit.py`, `research/2026-12-03_pit/`, `research/runs/pit_compare/` |
| 2026-12-03 | **v4** | v4C's sizing + point-in-time picks, not retrained; with point-in-time picks the grid still ranks it near the top. Runs in full alongside v3; forward record from 2026-12-04. Formerly v4M; other v4 variants deleted | `policy_v4.json`, `research/runs/pit_cap_grid/` |
| 2026-12-03 | Validation layer | Walk-forward: picking parameters adds nothing out of sample; PBO (vs 70/30) about 44%; Deflated Sharpe vs 70/30 not significant; four-factor + QQQ alpha of v4 about 2.8% (t ≈ 2.7), point-in-time v3 not significant | `research/2026-12-03_validation/` |
| 2026-12-03 | Representative refresh study | Quarterly / half-yearly / yearly re-picks by market cap or past 6 / 12-month return: unstable across windows, worse in the sealed reference period; not adopted, v4 unchanged | `configs/experiments/rep_refresh.yaml`, `research/runs/rep_refresh/` |

## 2. Methods

0. **Score**: from 2026-12-03 new experiments use the Sharpe in excess of 13-week T-bills (`sharpe_rf`); older studies used the raw Sharpe and keep it in their configs for reproducibility.
1. **Time split**: training 2015-01-02 to 2025-10-24 (`cutoff`); every parameter is chosen on this data only. From 2025-10-27 is the sealed period, tested by feeding only new prices to the paper portfolio.
2. **Scoring**: the training period is split into three segments (2015–18, 2019–22, 2023–2025.10), each simulated from a fresh USD 90,000, and the three Sharpe ratios are averaged, so a parameter set must work in different markets rather than one big bull run.
3. **Coordinate search**: tune one group of parameters at a time in a fixed order, keeping the best score at each step (ties: the option listed first). User preferences (category weights, 30% sleeve, weekly / monthly limits, 3 lots per stock) are not searched by default.
4. **Costs**: 0.05% per side; a limit fills only when the low touches it; take profit and stop on the same day count as the stop; gaps fill at the open.
5. **New versions never overwrite old ones**: new parameters go into a new file and run in parallel with v3 as a forward test.

## 3. An honest note on the "sealed period"

Data after 2025-10-27 appeared after v3 was chosen, so v3's results there are truly out of sample. v4 was chosen after this year of data had been seen, so for v4 it is only a reference. v4's out-of-sample test starts at the **2026-12-04 close**.

## 4. Known weaknesses

- **Survivorship (selection) bias**: the universe is the 2025-10 top 100. v3's representatives were scored in 2025-10 on 2015–2025 data (correlation, dollar volume and model error, not returns), and MU, AAPL and TSM were added at the user's request, which amounts to knowing who would grow. Correcting the universe needs historical constituents and prices of delisted stocks. v3's sealed period (from 2025-10-27) is not affected and is the most credible. Details: `research/2026-12-03_data_audit/`.
- **Size of the selection bias**: with representatives re-picked every year by market cap (`research/2026-12-03_pit/`), training alpha to QQQ falls from 2.8% to 0.7% for v3 and from 4.6% to 2.9% for v4's rules. v4 no longer has this bias; the universe-level bias remains.
- **Price adjustment**: trades are simulated on dividend-adjusted prices; a real account triggers a few more stops on ex-dividend days. Replaying with raw prices changes 11 of 824 training trades, about 0.1 point a year.
- **Tech concentration**: the sleeve and idle cash are QQQ, and tech plus semis take 50% of the stock budget. QQQ fell about 35% in 2022; the training max drawdown is about −22%.
- **Single-stock concentration** (v3): when many stocks are paused, the budget concentrates on a few; MSFT reached 54% of the paper portfolio at one point. v4's single-stock cap addresses this.
- **Strong one-way trends are missed**: stocks like MU and TSM are often stopped out at −4%.
- **Gaps**: stops can fill at a worse price after a gap. The backtest uses the open; reality can be worse.
- **Most of the return comes from QQQ**: about 74% of v3's training profit is QQQ (sleeve plus idle cash) and about 21% stock trades. v3's beta to QQQ is about 0.65, so it should be compared with a passive mix such as "70% QQQ + 30% T-bills".
- **Cash interest is slightly optimistic**: interest uses the 13-week T-bill rate without subtracting `cash_spread` (0.3%).
- **Bias of step-by-step search**: every step keeps the best, so training results are naturally optimistic. The dropped v4R's order size x4 at the edge of the search range is a typical sign.

## 5. Research folders

| Folder | Contents |
|---|---|
| `research/2026-10-28_v3/` | v3 retrain script and results (`v3_study.py`), contribution-plan backtest |
| `research/2026-12-03_v4_cap/` | original single-stock-cap script `cap_test.py` and `results.csv` |
| `research/2026-12-03_audit/` | checks after the external review: excess Sharpe, beta/alpha, blends, attribution, costs |
| `research/2026-12-03_data_audit/` | price quality, raw-price replay, how the universe and representatives were chosen |
| `research/2026-12-03_validation/` | walk-forward, PBO, Deflated Sharpe, delisting scenarios, Carhart attribution (`validate.py`) |
| `research/2026-12-03_pit/` | point-in-time representatives: writes `policy_v4.json` and v3's point-in-time version (`pit_universe.py`), yearly lists |
| `research/runs/` | `trainer` results from the YAML configs: `v4_cap_grid`, `pit_compare`, `pit_cap_grid`, `rep_refresh` |
| `research/compare_current/` | v3 / v4 on five windows |
| `archive/` | all scripts and parameters of v1, v2, v2b and the 2015–2025 retraining pipeline (`retrain_2015/`) |
