# v3 vs v4 analysis

This page answers "why do the two strategies perform differently, and can the difference last". Every table is regenerated at each build from the latest data (`dash/`, `dash/v4/` and `dash/v4_decomp|yearly|regimes.json` written by `v4.py`); where the text and a table disagree, the table wins.

```{admonition} The short answer
:class: tip
- The rules differ in only two ways: **how representatives are chosen** (v3: fixed 21 names; v4: re-picked every January by market cap at that time) and **how positions are sized** (v4: at most 10% per stock, 2 names per category per week, order size x3).
- Since 2025-10-27, v4's lead comes mainly from stock trades: its list held stocks that rose a lot, and 2 names per category per week let it buy them more often. It also holds less QQQ, so it lost less in the months QQQ fell.
- That lead **does not show v4 is better**: changing only the list or only the sizing did worse than v3, and since 2015 v4 beat v3 in only about half the years, with no stable "better in bear markets" pattern.
- The real test is the forward record from 2026-12-04.
```

## 1. The two paper portfolios since the freeze

```{include} ../_generated/v34_overview.md
```

**Key points (generated)**

```{include} ../_generated/v34_points.md
```

## 2. Is it the list or the sizing?

Over the same period (from 2025-10-27), each combination of sizing rules and representative list is simulated:

```{include} ../_generated/v34_decomp.md
```

How to read it: the first row is v3 and the last row is v4. If v4's edge came from one change on its own, making only that change (row two or three) should also beat v3. If only both changes together beat v3, the edge comes from "a particular list meeting a particular market", and it is doubtful that it lasts.

## 3. P&L by category and by stock

```{include} ../_generated/v34_cat.md
```

```{include} ../_generated/v34_stocks.md
```

- v3's representatives are fixed; its cyclical names are JPM, CAT and CVX. v4 re-picks every year by market cap; its cyclical names are JPM, XOM and CVX, and its semis include NVDA, AMD and AVGO. Different lists buy different stocks.
- v3 sometimes puts a large part of its capital into one stock (MSFT once reached 54% of the paper portfolio); when that bet works, most of the profit comes from that one name. v4 caps each stock at 10%, so its P&L is spread over more names.

## 4. Month by month: the link to QQQ

```{include} ../_generated/v34_monthly.md
```

v4 holds more in stocks and buys less QQQ with idle cash, so it moves less with QQQ: it usually lags in strong QQQ months and loses less in weak ones. QQQ rose little after the freeze, which helped v4.

## 5. The long run: years and market regimes

```{include} ../_generated/v34_yearly.md
```

```{include} ../_generated/v34_regimes.md
```

- Year by year the two take turns, mostly within a few percentage points.
- Grouped by QQQ's return over the past year, v4 beats v3 in roughly half the cases in each group: **there is no stable "better in bear markets" or "better in bull markets" pattern**. An earlier simulation that restarted every year showed v4 losing less in 2018 and 2022, but with continuous simulation (carrying open lots and pauses into the next year) that difference does not hold, so it is not a property of v4.
- v3 in these tables uses hindsight-picked representatives, so its early years look better than they should; with point-in-time picks v3 falls further behind (see [Research → Selection bias](research.md#selection-bias-point-in-time-representatives)).

## 6. What to make of it

| Question | Answer |
|---|---|
| Is v4's recent lead due to better rules? | Not enough evidence. The lead comes from the list meeting the market; each change alone did worse than v3. |
| What is good about v4? | Its rules are "cleaner": representatives are not picked with hindsight, and positions are spread so no stock reaches half of equity. |
| Is v3's post-freeze result reliable? | Not very. It comes mainly from one heavy MSFT position; small assumptions such as fill-day exits or stop slippage drop its CAGR from about 13% to 4%–7%. v4 is far more stable under the same changes (see [Research → Execution and price assumptions](research.md)). |
| What is the risk? | In markets where QQQ surges and pulled-back stocks do not rebound, it can lag both v3 and QQQ. |
| When can we decide? | When the forward record (from 2026-12-04) has run for more than a year and still has an edge over "70% QQQ + 30% T-bills". |

For research only, not investment advice.
