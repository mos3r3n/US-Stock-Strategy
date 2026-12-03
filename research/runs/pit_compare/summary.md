# Point-in-time vs. fixed representatives

Generated 2026-12-03 08:28 from `configs/experiments/pit_compare.yaml`

Same rules, two ways of choosing the representatives.

Score: mean of sharpe_rf over the scoring windows (train_2015_18, train_2019_22, train_2023_25)

## Sharpe (excess of T-bills)

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 rules + fixed picks (hindsight) | 1.04 | 0.81 | 1.57 | 0.99 | 0.71 |
| v3 rules + point-in-time picks | 0.71 | 0.72 | 1.44 | 0.84 | 0.35 |
| v4 rules + fixed picks (hindsight) | 1.11 | 0.90 | 1.66 | 1.12 | 0.57 |
| v4 rules + point-in-time picks (= v4) | 0.87 | 0.88 | 1.57 | 1.00 | 1.27 |

## CAGR

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 rules + fixed picks (hindsight) | 13.5% | 14.4% | 27.2% | 16.5% | 12.9% |
| v3 rules + point-in-time picks | 8.6% | 12.5% | 24.9% | 14.2% | 7.4% |
| v4 rules + fixed picks (hindsight) | 13.8% | 14.8% | 28.3% | 17.7% | 9.9% |
| v4 rules + point-in-time picks (= v4) | 10.5% | 14.9% | 26.4% | 15.8% | 16.2% |

## Max drawdown

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 rules + fixed picks (hindsight) | -15.6% | -20.7% | -15.1% | -21.6% | -8.7% |
| v3 rules + point-in-time picks | -15.7% | -23.9% | -15.1% | -23.0% | -10.6% |
| v4 rules + fixed picks (hindsight) | -17.4% | -21.7% | -14.6% | -21.0% | -9.4% |
| v4 rules + point-in-time picks (= v4) | -15.8% | -17.6% | -14.7% | -21.2% | -7.3% |

## Max single-stock share

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 rules + fixed picks (hindsight) | 39% | 24% | 18% | 39% | 54% |
| v3 rules + point-in-time picks | 32% | 33% | 29% | 32% | 18% |
| v4 rules + fixed picks (hindsight) | 11% | 11% | 11% | 11% | 11% |
| v4 rules + point-in-time picks (= v4) | 11% | 11% | 11% | 11% | 11% |

Windows with role: reference are never used for selection, but if that data was looked at before, they are not a true out-of-sample test.

For research only. Not investment advice.
