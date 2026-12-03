# Representative refresh - frequency and ranking

Generated 2026-12-03 09:34 from `configs/experiments/rep_refresh.yaml`

v4 rules; representatives renewed yearly / half-yearly / quarterly, ranked by market cap or past return.

Score: mean of sharpe_rf over the scoring windows (train_2015_18, train_2019_22, train_2023_25)

## Sharpe (excess of T-bills)

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 (in use) | 1.04 | 0.81 | 1.57 | 0.99 | 0.71 |
| v4: yearly, market cap | 0.87 | 0.88 | 1.57 | 1.00 | 1.27 |
| quarterly, market cap | 0.96 | 0.72 | 1.67 | 1.02 | 1.03 |
| yearly, 12-month return | 0.99 | 0.79 | 1.78 | 1.00 | 0.25 |
| half-yearly, 6-month return | 0.93 | 0.84 | 1.34 | 1.01 | 0.55 |
| quarterly, 6-month return | 0.69 | 0.86 | 1.49 | 0.91 | 0.44 |
| quarterly, 12-month return | 1.14 | 0.58 | 1.47 | 1.10 | 0.30 |
| quarterly, 12-1 month return | 1.13 | 0.92 | 1.45 | 1.12 | 0.32 |
| quarterly, 6-month return among 2N largest | 0.86 | 0.80 | 1.59 | 0.98 | -0.12 |
| quarterly, 12-month return among 2N largest | 0.90 | 0.82 | 1.52 | 0.99 | 0.28 |

## CAGR

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 (in use) | 13.5% | 14.4% | 27.2% | 16.5% | 12.9% |
| v4: yearly, market cap | 10.5% | 14.9% | 26.4% | 15.8% | 16.2% |
| quarterly, market cap | 11.7% | 12.0% | 27.6% | 16.2% | 13.9% |
| yearly, 12-month return | 11.9% | 13.1% | 30.7% | 16.1% | 6.3% |
| half-yearly, 6-month return | 11.6% | 14.2% | 24.1% | 16.4% | 10.6% |
| quarterly, 6-month return | 9.0% | 14.6% | 25.9% | 15.1% | 9.0% |
| quarterly, 12-month return | 14.3% | 9.8% | 26.0% | 17.5% | 7.1% |
| quarterly, 12-1 month return | 14.2% | 15.3% | 26.4% | 17.7% | 7.2% |
| quarterly, 6-month return among 2N largest | 11.3% | 13.5% | 27.0% | 15.9% | 1.3% |
| quarterly, 12-month return among 2N largest | 11.4% | 13.5% | 26.4% | 16.1% | 6.4% |

## Max drawdown

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 (in use) | -15.6% | -20.7% | -15.1% | -21.6% | -8.7% |
| v4: yearly, market cap | -15.8% | -17.6% | -14.7% | -21.2% | -7.3% |
| quarterly, market cap | -15.1% | -18.4% | -14.7% | -19.2% | -7.5% |
| yearly, 12-month return | -15.5% | -19.6% | -14.7% | -21.4% | -10.2% |
| half-yearly, 6-month return | -16.9% | -19.1% | -16.7% | -20.6% | -11.3% |
| quarterly, 6-month return | -18.9% | -19.7% | -15.7% | -20.5% | -13.9% |
| quarterly, 12-month return | -15.5% | -22.9% | -16.3% | -19.5% | -13.5% |
| quarterly, 12-1 month return | -15.3% | -17.1% | -16.7% | -17.6% | -12.5% |
| quarterly, 6-month return among 2N largest | -18.3% | -19.3% | -16.1% | -21.3% | -14.2% |
| quarterly, 12-month return among 2N largest | -17.8% | -20.0% | -16.1% | -21.0% | -9.4% |

## Max single-stock share

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 (in use) | 39% | 24% | 18% | 39% | 54% |
| v4: yearly, market cap | 11% | 11% | 11% | 11% | 11% |
| quarterly, market cap | 11% | 11% | 11% | 11% | 11% |
| yearly, 12-month return | 11% | 11% | 10% | 11% | 11% |
| half-yearly, 6-month return | 11% | 11% | 10% | 11% | 11% |
| quarterly, 6-month return | 11% | 11% | 11% | 11% | 11% |
| quarterly, 12-month return | 11% | 11% | 10% | 11% | 11% |
| quarterly, 12-1 month return | 11% | 11% | 11% | 11% | 10% |
| quarterly, 6-month return among 2N largest | 11% | 11% | 11% | 11% | 11% |
| quarterly, 12-month return among 2N largest | 11% | 11% | 11% | 11% | 10% |

Windows with role: reference are never used for selection, but if that data was looked at before, they are not a true out-of-sample test.

For research only. Not investment advice.
