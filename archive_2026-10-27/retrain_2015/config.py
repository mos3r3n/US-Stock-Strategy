import pandas as pd
# 2026-10-27 retrain: training 2015-01-01 .. 2025-10-24, last year sealed as holdout
CUTOFF   = pd.Timestamp('2025-10-24')   # last day usable for building the strategy
HOLD6    = pd.Timestamp('2025-10-27')   # sealed holdout start (1 year; name kept for compatibility)
HOLD3    = pd.Timestamp('2026-04-27')   # last-6-months sub-window start
DEV_START= pd.Timestamp('2015-01-01')   # dev window 2015-01 .. 2025-10-24 (~10.8y)
HORIZONS = {'1周':5, '1月':21, '1季':63}
BENCH = ['SPY','QQQ','^VIX','^TNX']
