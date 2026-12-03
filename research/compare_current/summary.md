# Policies in use

Generated 2026-12-03 08:28 from `configs/experiments/compare_current.yaml`

No search; run the `compare` policies on all windows.

Score: mean of sharpe_rf over the scoring windows (train_2015_18, train_2019_22, train_2023_25)

## Sharpe (excess of T-bills)

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 (in use, frozen) | 1.04 | 0.81 | 1.57 | 0.99 | 0.71 |
| v4 (candidate, point-in-time picks) | 0.87 | 0.88 | 1.57 | 1.00 | 1.27 |

## CAGR

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 (in use, frozen) | 13.5% | 14.4% | 27.2% | 16.5% | 12.9% |
| v4 (candidate, point-in-time picks) | 10.5% | 14.9% | 26.4% | 15.8% | 16.2% |

## Max drawdown

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 (in use, frozen) | -15.6% | -20.7% | -15.1% | -21.6% | -8.7% |
| v4 (candidate, point-in-time picks) | -15.8% | -17.6% | -14.7% | -21.2% | -7.3% |

## Max single-stock share

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 (in use, frozen) | 39% | 24% | 18% | 39% | 54% |
| v4 (candidate, point-in-time picks) | 11% | 11% | 11% | 11% | 11% |

Windows with role: reference are never used for selection, but if that data was looked at before, they are not a true out-of-sample test.

For research only. Not investment advice.
