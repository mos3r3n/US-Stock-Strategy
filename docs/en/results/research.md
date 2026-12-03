# Research

All selection used only the training period (2015-01-02 to 2025-10-24). Scores are the average Sharpe over the three training segments (2015–18, 2019–22, 2023–2025.10). The single-stock-cap grid keeps the definition used at the time (no risk-free deduction); the point-in-time comparison uses the excess-return Sharpe. Configs are in `configs/experiments/`, results in `research/runs/`, and everything can be reproduced with `python3 -m trainer` (see [Training and research](../guide/training.md)).

This page keeps only research relevant to the policies in use (v3, v4). Dropped variants are listed at the end.

## Single-stock-cap grid

Config `v4_cap_grid.yaml`: change only three parameters of v3 (single-stock cap, names per category per week, order size), 24 combinations. The table shows the top 10 plus the rows for v3 and the one v4 uses.

```{include} ../_generated/capgrid.md
```

The top scores differ by only a few percent, which is noise. v4 uses the second row (cap 10%, 2 per category, x3) rather than the first because it is more diversified and has the lowest volatility, which was the goal.

## Selection bias: point-in-time representatives

v3's 21 representatives were chosen in October 2025 with 2015–2025 data, and MU, AAPL and TSM were added at the user's request. Back-tested, that means knowing in advance which companies would grow. To measure this bias, representatives are instead **re-picked every January using only data available then** (following btlab's point-in-time universe approach): new orders only go to that year's names, while lots already bought run to their take profit, stop or time exit.

Rule M: in each category, the largest market caps at that time, with the same count per category as v3; returns are never looked at and nothing is added or removed by hand. Point-in-time market cap = market cap on 2025-10-24 x price at the time / price on 2025-10-24 (constant share count assumed).

```{include} ../_generated/pit.md
```

**Conclusions**

- **The bias is real.** With point-in-time picks, v3's training excess Sharpe falls from 0.99 to 0.84 and its alpha to QQQ from about 2.8% to about 0.7%; most of v3's stock edge came from hindsight. v4's rules with fixed picks have a Sharpe of 1.12 and alpha of about 4.6%; with point-in-time picks (that is, v4) they fall to 1.00 and about 2.9%.
- **Diversified rules hold up better.** With the same point-in-time picks, v4's Sharpe is about 0.16 higher than v3's with a shallower drawdown, and it is better or equal in all three training segments. That is why v4 was kept and v4A and fixed-pick v4C were dropped.
- **What is still not corrected.** The universe is still the 2025-10 top 100. Large companies of 2015 that later declined, were acquired or delisted (Yahoo has no prices for them) are missing, and the categories are those of 2025. The numbers above are therefore still optimistic.
- **The forward record is still the most credible.** v3's paper portfolio after the freeze (from 2025-10-27) does not have this problem; v4's starts on 2026-12-04.

Scripts are in `research/2026-12-03_pit/` (the rule itself is `pit.py` in the project root) and the comparison in `research/runs/pit_compare/`. The first version converted historical market caps with the latest price instead of the snapshot-day price, so its lists drifted with new data; that was fixed, and the first version is in git history (commit 2ec72e6).

## Robustness: the grid with point-in-time representatives

v4 was not retrained. To check that its three sizing parameters do not depend on hindsight-picked names, the same 24-combination grid was re-run with point-in-time v3 as the base (config `pit_cap_grid.yaml`; a check only, no parameter changed):

```{include} ../_generated/pit_capgrid.md
```

- v4's parameters rank 4th, about 2% behind the first, within noise; its full-period excess Sharpe of 1.00 is among the highest of the top rows.
- Combinations with "2 per category per week" take 8 of the top 9 places. v3's settings (no cap, 1 per category, x2) rank last. Diversified beats concentrated whichever way representatives are chosen.

## Validation: walk-forward, overfitting probability, delisting scenarios, factor attribution

Following the four method families the external review recommended (btlab and AlphaForge for walk-forward and PBO / Deflated Sharpe, pitbacktest for delisting scenarios, QuantMine for Carhart attribution). These are checks only; no parameter is changed. The candidate set is the 24-combination point-in-time grid above, which includes v4. Script: `research/2026-12-03_validation/validate.py`; results in the same folder.

### Walk-forward: choosing parameters with past data only

Every January, one of the 24 combinations is chosen using all earlier years (excess-return Sharpe); that year is then simulated from a fresh USD 90,000 rather than by splicing continuous curves, with a 0.1% switching cost each year. Fixed parameters are simulated year by year the same way for a fair comparison.

```{include} ../_generated/val_wf.md
```

```{include} ../_generated/val_wf_sum.md
```

- **Choosing parameters brings no out-of-sample benefit.** The combination chosen from past data ranks about 13th–14th of 24 on average the following year, no better than picking at random; the walk-forward CAGR is within 1 point of fixed v4 and of the median of the 24. The parameter surface is flat: v4 was not obtained by parameter picking, and another combination would do about as well.
- **The edge over 70/30 comes mostly from 2022.** Every method beats 70/30 in only a little over half the years; the worst year is about −10% against −23% for 70/30. The edge comes from losing less in bear markets rather than earning more in bull markets.

### Probability of backtest overfitting (PBO) and Deflated Sharpe

PBO uses CSCV: the training daily returns are split into 16 blocks, half are used as in-sample and half as out-of-sample, for 12,870 splits; PBO is the share of splits in which the in-sample best ranks in the bottom half out of sample. The Deflated Sharpe removes the luck of "trying many combinations and keeping the best", for 24, 100 and 300 trials.

```{include} ../_generated/val_pbo.md
```

```{include} ../_generated/val_dsr.md
```

- **The excess-of-T-bills Sharpe is fine**, but it comes mostly from holding QQQ and says nothing about the trading rules.
- **The edge over 70/30 is not significant.** Choosing parameters by performance relative to 70/30 gives a PBO of about 44%, close to a coin flip. v4's information ratio against 70/30 is about 0.31: about 85% significant without accounting for trials, and only 43%–58% after deflating for the combinations tried, short of the usual 95%.

### Delisting scenarios (pitbacktest approach)

The data has no stocks that later declined, were acquired or delisted. Instead of claiming a correction, part of v4's 1,224 training-period stock trades is replaced with a "delisting return" (−30% or −60%) to see how much it takes to overturn the conclusion. "Tilted to volatile stocks" means more volatile stocks are more likely to be hit.

```{include} ../_generated/val_stress.md
```

- No actual trade lost more than 17%: the stops worked in this universe, and the main risk is a gap the stop cannot catch.
- If 1 trade in 100 hits a −30% gap, v4's Sharpe almost surely stays above 70/30; at 1 in 50 that probability falls to about 60%. With −60% gaps, 1 in 100 already brings it to about 55%. Real delistings among the US top 100 are rare, but **the edge cannot absorb many unseen losses**.

### Carhart four-factor attribution

Daily excess returns are regressed on market, size (SMB), value (HML) and momentum (MOM); a second model adds QQQ to separate the beta from the QQQ sleeve and idle cash.

```{include} ../_generated/val_carhart.md
```

- **With the four factors alone, even the 70/30 mix shows about 2% "alpha"**, because QQQ itself beat the broad market. Four-factor alpha therefore does not measure trading skill.
- **With QQQ added, what remains is the rules' own contribution**: v4 about +2.8% a year (t ≈ 2.7), v3 with fixed picks about +2.9% (t ≈ 3.5), v3 with point-in-time picks only +0.7% (t ≈ 0.8). v3's alpha comes mainly from hindsight; v4's diversified rules keep a significant alpha after the correction on its own, but given 24 or more combinations tried it is only borderline.
- There are only about 230 trading days after the freeze, too few for any conclusion.

### Summary

v4 is the most defensible policy now, but the evidence is limited: what it adds over the 70/30 mix is mostly smaller losses in bear markets, about 1–3 points a year, and that edge is not robust to multiple testing or to delisting scenarios. Only the forward record from 2026-12-04 can tell whether it is really better.

## New experiments

Experiments in `research/runs/` whose names start with `exp_` appear here automatically (how: [Training and research](../guide/training.md#add-a-new-experiment-and-show-it-on-the-site)). Rejected experiments disappear once they are deleted.

```{include} ../_generated/experiments.md
```

## Dropped variants

These were deleted on 2026-12-03 and no longer appear in the daily flow, the chart or the tables; they can be recovered from git history (commit 2ec72e6).

| Variant | Why it was dropped |
|---|---|
| v4A (v3 + single stock ≤15%) | Only lowered concentration; ranks low with point-in-time picks (all "1 per category" combinations lag) |
| v4C (fixed picks) | Its rules live on as v4; fixed picks carry hindsight bias and were replaced by the point-in-time version |
| v4R full retrain | Best-looking in training, but by raising order size and putting all idle cash into QQQ, with deeper drawdowns; order size x4 sits at the edge of the search range, a typical overfitting sign |
| v4L constrained retrain | Full-period drawdown still deeper than v3, Sharpe below v4C |
| Point-in-time rule S (correlation + dollar-volume score) | Reuses a score designed on the whole training period; worst after the freeze; rule M is simpler with fewer degrees of freedom |
| Market filters (200-day average, VIX, ...) | No filter and "halve below the 200-day" are about equal, the rest are worse: they miss the rebound buys after declines |
| Volatility-based stops | Inconsistent across the three training segments, worse in the reference period |
| Raise the stop to cost after a gain | Better only on v4C, no improvement on v3 or v4A, mechanism unclear |
| Daily checks with a drop threshold | All 7 settings worse than weekly decisions: fewer trades, buying stocks that keep falling, weekly slots used up early |
| Daily orders + short holds + stock trend filter | All 10 settings worse than weekly decisions; the trend filter removes the best pullback opportunities |

## Guarding against overfitting

- Select only on the scoring windows; data after the freeze is looked at, never used to select.
- A chosen value at the edge of the search range, or large score jumps between neighbouring values, are signs of noise.
- Prefer changes that leave training results almost unchanged while clearly lowering risk.
- New parameters go into a new file and run in parallel as a forward test; `policy.json` is never overwritten.
