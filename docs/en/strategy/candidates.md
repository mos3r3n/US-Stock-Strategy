# v4 candidate

Only two policies are kept:

| Policy | File | Role |
|---|---|---|
| **v3** | `policy.json` | Frozen and in use. Its paper portfolio since 2025-10-27 is a true out-of-sample record |
| **v4** | `policy_v4.json` | The only parallel candidate; its forward record starts at the 2026-12-04 close |

All other v4 variants (v4A, v4C with fixed representatives, the two full retrains v4R / v4L) and the rejected changes were deleted; the reasons are in [Research → Dropped variants](../results/research.md#dropped-variants). v4 used to be called v4M.

**Viewing each strategy**: the home page and the "Orders and holdings", "Trades" and "Performance" pages have "Strategy: v3 / v4" buttons; the choice is remembered in your browser. Both strategies run in full every day (`report.py` and `report.py policy_v4.json dash/v4`).

## What v4 is

v4 differs from v3 in two ways; every other rule (limit buys, exits, holding period, 30% QQQ sleeve, pause rule, category weights) is the same:

1. **More diversified sizing** (from the single-stock-cap grid, where this combination was called v4C):
   - A single stock may not exceed 10% of equity (`cap_single`). At order time, holdings + unfilled + pending orders + the new order in that stock must stay under the cap; the order is cut to fit. Price rises never force a sale.
   - At most 2 names per category per week (`per_cat`); the weekly / monthly limits become 8 / 30.
   - Order size x3 (`slot_mult`).
2. **Representatives re-picked every year** (`pit_rule`): on the first trading day of each year, using only earlier prices, the largest market caps in each category at that time; the count per category is the same as v3 (healthcare 3, tech 6, semis 6, defensive 3, cyclical 3). Returns are never looked at and nothing is added or removed by hand. `pit.py` adds each new year from the frozen rule; the year's list only affects new orders, open lots run to their exit as usual.

**No retraining**: the three sizing parameters are taken unchanged from the grid, and the selection rule has no tunable parameter. Re-running the same grid with point-in-time representatives, this combination still ranks 4th of 24, about 2% behind the first, see [Research](../results/research.md#robustness-the-grid-with-point-in-time-representatives).

## Parameters that differ (generated)

```{include} ../_generated/policy_diff.md
```

## Representatives by year (v4)

```{include} ../_generated/v4_picks.md
```

Point-in-time market cap = market cap on 2025-10-24 x price at the time / price on 2025-10-24 (share counts assumed constant, so heavy buyback companies are slightly understated in early years). The universe is still the 2025-10 US top 100 plus TSM, so survivorship bias at the universe level remains.

## Forward status

Both run continuously from 2025-10-27 with the same kind of history (pauses, open lots); v4's forward record starts at the 2026-12-04 close.

```{include} ../_generated/v4.md
```

```{include} ../_generated/v4_book.md
```
