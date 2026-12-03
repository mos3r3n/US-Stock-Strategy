# Execution and price assumptions

Generated 2026-12-03 09:02 from `configs/experiments/execution_check.yaml`

How much the v3 / v4 results depend on prices (dividend-adjusted vs as traded), fill-day exits, fill and stop slippage, and cash interest.

Score: mean of sharpe_rf over the scoring windows (train_2015_18, train_2019_22, train_2023_25)

## Sharpe (excess of T-bills)

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 | in use | 1.04 | 0.81 | 1.57 | 0.99 | 0.71 |
| v3 | traded prices + dividends | 0.95 | 0.83 | 1.53 | 0.97 | 0.73 |
| v3 | no exits on fill day | 1.05 | 0.81 | 1.57 | 0.99 | 0.12 |
| v3 | both exits on fill day | 1.03 | 0.81 | 1.59 | 0.98 | 0.71 |
| v3 | fill needs 0.25% below limit | 1.12 | 0.71 | 1.53 | 0.96 | 0.31 |
| v3 | stop slippage 0.5% | 0.90 | 0.75 | 1.45 | 0.92 | 0.06 |
| v3 | cash rate minus 0.3% | 1.03 | 0.80 | 1.56 | 0.99 | 0.70 |
| v3 | all conservative | 0.78 | 0.69 | 1.45 | 0.88 | -0.26 |
| v4 | in use | 0.87 | 0.88 | 1.57 | 1.00 | 1.27 |
| v4 | traded prices + dividends | 0.91 | 0.84 | 1.51 | 0.98 | 1.21 |
| v4 | no exits on fill day | 1.01 | 0.90 | 1.56 | 1.03 | 1.26 |
| v4 | both exits on fill day | 0.85 | 0.89 | 1.55 | 0.97 | 1.22 |
| v4 | fill needs 0.25% below limit | 0.78 | 0.71 | 1.44 | 0.95 | 1.01 |
| v4 | stop slippage 0.5% | 0.82 | 0.72 | 1.47 | 0.97 | 0.98 |
| v4 | cash rate minus 0.3% | 0.84 | 0.88 | 1.55 | 0.97 | 1.26 |
| v4 | all conservative | 0.73 | 0.60 | 1.34 | 0.91 | 0.59 |

## CAGR

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 | in use | 13.5% | 14.4% | 27.2% | 16.5% | 12.9% |
| v3 | traded prices + dividends | 12.5% | 14.7% | 26.8% | 16.3% | 13.1% |
| v3 | no exits on fill day | 13.6% | 14.4% | 27.3% | 16.5% | 4.5% |
| v3 | both exits on fill day | 13.4% | 14.4% | 27.6% | 16.4% | 12.9% |
| v3 | fill needs 0.25% below limit | 13.7% | 12.6% | 26.5% | 15.7% | 7.0% |
| v3 | stop slippage 0.5% | 11.7% | 13.3% | 25.8% | 15.6% | 3.7% |
| v3 | cash rate minus 0.3% | 13.4% | 14.3% | 27.1% | 16.4% | 12.8% |
| v3 | all conservative | 9.3% | 12.2% | 25.4% | 14.7% | -0.3% |
| v4 | in use | 10.5% | 14.9% | 26.4% | 15.8% | 16.2% |
| v4 | traded prices + dividends | 11.0% | 13.9% | 25.5% | 15.6% | 15.2% |
| v4 | no exits on fill day | 12.1% | 15.2% | 26.3% | 16.4% | 16.1% |
| v4 | both exits on fill day | 10.3% | 14.9% | 26.1% | 15.5% | 15.8% |
| v4 | fill needs 0.25% below limit | 9.3% | 11.7% | 24.3% | 15.1% | 13.7% |
| v4 | stop slippage 0.5% | 10.1% | 12.1% | 25.2% | 15.6% | 13.3% |
| v4 | cash rate minus 0.3% | 10.3% | 14.9% | 26.2% | 15.5% | 16.1% |
| v4 | all conservative | 8.7% | 9.9% | 23.0% | 14.6% | 9.3% |

## Max drawdown

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 | in use | -15.6% | -20.7% | -15.1% | -21.6% | -8.7% |
| v3 | traded prices + dividends | -15.2% | -21.4% | -15.0% | -21.9% | -9.6% |
| v3 | no exits on fill day | -15.3% | -20.7% | -15.0% | -22.6% | -10.6% |
| v3 | both exits on fill day | -15.6% | -20.7% | -15.1% | -22.5% | -8.7% |
| v3 | fill needs 0.25% below limit | -15.1% | -22.3% | -15.1% | -23.8% | -9.5% |
| v3 | stop slippage 0.5% | -16.2% | -22.5% | -15.5% | -23.7% | -11.0% |
| v3 | cash rate minus 0.3% | -15.6% | -20.7% | -15.1% | -21.6% | -8.7% |
| v3 | all conservative | -16.4% | -23.3% | -15.3% | -24.4% | -13.3% |
| v4 | in use | -15.8% | -17.6% | -14.7% | -21.2% | -7.3% |
| v4 | traded prices + dividends | -16.9% | -16.8% | -14.9% | -25.5% | -8.0% |
| v4 | no exits on fill day | -14.8% | -17.7% | -14.9% | -18.7% | -7.3% |
| v4 | both exits on fill day | -17.3% | -17.1% | -14.7% | -23.5% | -7.3% |
| v4 | fill needs 0.25% below limit | -15.0% | -18.1% | -15.1% | -20.2% | -7.8% |
| v4 | stop slippage 0.5% | -17.2% | -18.9% | -15.5% | -22.3% | -8.4% |
| v4 | cash rate minus 0.3% | -17.4% | -17.7% | -14.8% | -23.6% | -7.3% |
| v4 | all conservative | -16.9% | -20.2% | -16.0% | -21.0% | -9.4% |

## Max single-stock share

| variant | train_2015_18 | train_2019_22 | train_2023_25 | train_full | reference |
|---|---|---|---|---|---|
| v3 | in use | 39% | 23% | 18% | 39% | 54% |
| v3 | traded prices + dividends | 30% | 15% | 26% | 30% | 54% |
| v3 | no exits on fill day | 39% | 23% | 18% | 39% | 25% |
| v3 | both exits on fill day | 40% | 23% | 18% | 40% | 54% |
| v3 | fill needs 0.25% below limit | 36% | 24% | 18% | 36% | 25% |
| v3 | stop slippage 0.5% | 40% | 24% | 25% | 40% | 25% |
| v3 | cash rate minus 0.3% | 39% | 23% | 18% | 39% | 54% |
| v3 | all conservative | 22% | 17% | 19% | 22% | 26% |
| v4 | in use | 11% | 11% | 11% | 11% | 11% |
| v4 | traded prices + dividends | 10% | 10% | 10% | 11% | 11% |
| v4 | no exits on fill day | 11% | 11% | 11% | 11% | 11% |
| v4 | both exits on fill day | 11% | 11% | 11% | 11% | 11% |
| v4 | fill needs 0.25% below limit | 11% | 11% | 11% | 11% | 11% |
| v4 | stop slippage 0.5% | 11% | 11% | 11% | 11% | 11% |
| v4 | cash rate minus 0.3% | 11% | 11% | 11% | 11% | 11% |
| v4 | all conservative | 10% | 11% | 10% | 11% | 10% |

Windows with role: reference are never used for selection, but if that data was looked at before, they are not a true out-of-sample test.

For research only. Not investment advice.
