# Performance

Every simulation starts with USD 90,000 and includes trading costs (0.05% per side) and cash interest. The tables on this page are regenerated from the project data at every build.

```{admonition} Note
:class: warning
For research only, not investment advice. Every backtest here is a **fixed-universe retrospective backtest**: the 2025-10 top-100 list applied to the past, so it has survivorship bias (see `metadata/`).
```

## Return chart

Pick a period and the strategies; the table below recomputes return, CAGR, volatility, max drawdown, Sharpe in excess of T-bills, Calmar and beta to QQQ for the selected range. "70% QQQ + 30% T-bills" is a passive mix with a similar market exposure and is a fairer benchmark than 100% SPY or QQQ.

```{raw} html
<div class="ts-chart" data-default="v3,v4,B70,QQQ"></div>
```

## Strategy vs benchmarks

The table follows the v3 / v4 buttons above. The training period is the data used to choose parameters; the "sealed period" starts on 2025-10-27 and is a true out-of-sample test for v3, but only a reference for v4 (v4's forward record starts on 2026-12-04). The notes below refer to v3.

```{include} ../_generated/v3_stats.md
```

- **Two Sharpe ratios**: "raw" is the early research definition; "excess" subtracts the 13-week T-bill return first and is the fairer one to use. The strategy's cash already earns T-bill interest, so the raw Sharpe flatters it.
- **Beta and alpha**: v3's beta to QQQ is about 0.65, roughly a 65% position in QQQ. Net of that, it earned about 3% a year more in the training period (alpha).
- **The right benchmark**: compared with "70% QQQ + 30% T-bills", which has a similar beta, v3 had a higher CAGR, a shallower drawdown and a higher Sharpe in training, but the edge is much smaller than against 100% SPY.

## Where the returns come from

```{include} ../_generated/attribution.md
```

In training, about three quarters of v3's profit came from QQQ (sleeve plus idle cash) and about one fifth from stock pullback trades, because stocks were only about 16% of equity on average. v4's sizing puts more into stocks, and stock trades contributed about 28% (switch to v4 to see; details in `research/2026-12-03_audit/`).

## v3 and v4

Five windows: the three training segments (used for selection), the full training period, and the reference period after the freeze.

```{include} ../_generated/compare.md
```

**How to read it**

- **Similar in training, but not like for like.** v3 uses representatives chosen with hindsight in 2025, so its training numbers look better than they should; v4 re-picks every year by market cap at the time and has no such bias. With point-in-time representatives, v3's excess Sharpe is only 0.84 against v4's 1.00 (see [Research → Selection bias](research.md#selection-bias-point-in-time-representatives)).
- **v4 is more diversified.** Its largest single stock in training was about 11% of equity, against 39% for v3 (and 54% at one point in the paper portfolio).
- **The reference period is not evidence.** v4's sizing was chosen after this data was seen, so its 16% CAGR there is only a reference; the real test starts on 2026-12-04.
- **Little edge over a passive mix.** "70% QQQ + 30% T-bills", with a similar risk, had an excess Sharpe of about 0.81 and a max drawdown of about −25% in training; v4 has 1.00 and −21%. Survivorship bias in the universe is not corrected, and correcting it would shrink the gap further.
