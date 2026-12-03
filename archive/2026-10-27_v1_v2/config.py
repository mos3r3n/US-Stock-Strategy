import pandas as pd
CUTOFF   = pd.Timestamp('2026-04-22')   # last day usable for building the strategy
HOLD6    = pd.Timestamp('2026-04-23')   # sealed holdout start (6m)
HOLD3    = pd.Timestamp('2026-07-23')   # 3m sub-window start
DEV_START= pd.Timestamp('2021-01-01')   # dev window 2021-01 .. 2026-04-22 (~5.3y)
HORIZONS = {'1周':5, '1月':21, '1季':63}
BENCH = ['SPY','QQQ','^VIX','^TNX']
