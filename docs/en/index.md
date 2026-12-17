# US weekly pullback strategy

A rule-based strategy on 21 representative stocks from the US top 100: each week, place limit buy orders on pullbacks, exit at a fixed take profit or stop loss, hold at most one quarter, and keep 30% in QQQ long term. Parameters were chosen only with data from 2015-01 to 2025-10-24 and then frozen; since then the strategy only receives new prices and is tested with a USD 90,000 paper portfolio.

Source code: [github.com/mos3r3n/US-Stock-Strategy](https://github.com/mos3r3n/US-Stock-Strategy)

```{admonition} Note
:class: warning
For research only, not investment advice. The backtest uses today's top-100 list going back in time, so it has survivorship bias.
```

## Where things stand

- **v3** (`policy.json`) is the only policy in use and is frozen; its paper portfolio since 2025-10-27 is a true out-of-sample record.
- **v4** (`policy_v4.json`) runs in parallel: representatives are re-picked every January by market cap at the time, at most 10% of equity per stock, 2 names per category per week. It removes v3's hindsight in choosing stocks, but its recent lead comes mostly from a particular stock list meeting a particular market, see [v3 vs v4 analysis](results/v3-vs-v4.md).
- v3's post-freeze result comes mainly from one heavy MSFT position and drops sharply under small changes to the simulation assumptions; v4 is far more stable, see [Research → Execution and price assumptions](results/research.md).
- Neither has a statistically significant edge over "70% QQQ + 30% T-bills", see [Research → Validation](results/research.md). v4's forward record starts at the 2026-12-04 close.

## Latest status

Use the "Strategy" buttons above to switch between v3 (in use) and v4 (candidate); the cards here and the "Orders and holdings", "Trades" and "Performance" pages follow the choice.

```{include} _generated/kpis.md
```

```{include} _generated/market.md
```

## Return chart

Pick a period and the strategies; "Drawdown" shows the fall from the highest point within the range. The table below is recomputed for the selected range. Dashed lines mark the freeze date (2025-10-24) and the start of v4's forward record.

```{raw} html
<div class="ts-chart" data-default="v3,v4,B70,SPY"></div>
```

## v4 forward comparison

v4 (point-in-time representatives; at most 10% per stock, 2 per category per week, order size x3) runs side by side with v3; v3 remains the policy in use. Differences: [v4 candidate](strategy/candidates.md).

```{include} _generated/v4.md
```

## Alerts

```{include} _generated/alerts.md
```

## Start here

```{raw} html
<div class="navcards">
<a href="https://github.com/mos3r3n/US-Stock-Strategy"><b>GitHub repository</b><span>all code, policy files, research records and the sources of these docs</span></a>
<a href="summaries/daily.html"><b>Daily summaries</b><span>alerts, market, paper portfolios, fills and pending orders each trading day</span></a>
<a href="summaries/weekly.html"><b>Weekly summaries</b><span>the week's moves, day by day, fills and alerts, next week</span></a>
<a href="daily/orders.html"><b>Orders and holdings</b><span>next week's buy orders, paper holdings, all representatives</span></a>
<a href="daily/trades.html"><b>Trades</b><span>every paper trade, win rate and profit factor</span></a>
<a href="daily/macro.html"><b>Macro and volume</b><span>release calendar, rates, inflation, jobs, volume ratios</span></a>
<a href="strategy/rules.html"><b>Rules</b><span>universe, weekly selection, limit buys, exits, sizing</span></a>
<a href="results/performance.html"><b>Performance</b><span>return chart for any period and strategy, strategy vs benchmarks</span></a>
<a href="results/v3-vs-v4.html"><b>v3 vs v4 analysis</b><span>where the difference comes from and whether it can last</span></a>
<a href="results/research.html"><b>Research</b><span>sizing grid, selection bias, validation, dropped variants</span></a>
<a href="guide/quickstart.html"><b>Quick start</b><span>install, view results, update prices, run research</span></a>
<a href="guide/pipeline.html"><b>Data and pipeline</b><span>daily flow, scheduled tasks, dashboard, alerts</span></a>
<a href="guide/training.html"><b>Training and research</b><span>flow, parameter reference, YAML configs</span></a>
<a href="guide/code.html"><b>Code guide</b><span>what each file does and the code path of one decision</span></a>
</div>
```

```{toctree}
:caption: Daily
:hidden:

daily/orders
daily/trades
daily/macro
```

```{toctree}
:caption: Summaries
:hidden:

summaries/daily
summaries/weekly
```

```{toctree}
:caption: Strategy
:hidden:

strategy/rules
strategy/candidates
```

```{toctree}
:caption: Results
:hidden:

results/performance
results/v3-vs-v4
results/research
```

```{toctree}
:caption: Guides
:hidden:

guide/quickstart
guide/pipeline
guide/training
guide/code
```

```{toctree}
:caption: Reference
:hidden:

reference/glossary
reference/research-log
reference/changelog
reference/api
```
