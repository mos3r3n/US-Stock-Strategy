"""Scoring: take one metric on every window with role: score, aggregate it (mean / min / median), apply penalties and
check constraints. A candidate that breaks a constraint gets score = -inf (rejected) and the reason is recorded.
Example::

  objective:
    metric: sharpe_rf       # any metric in evaluate.METRICS: sharpe_rf sharpe sortino calmar cagr maxdd vol alpha_qqq max_single ...
    aggregate: mean         # mean | min | median across the scoring windows
    constraints:            # optional; each one is checked on every scoring window
      maxdd: {min: -0.22}   # max drawdown no deeper than -22% in each window
      max_single: {max: 0.20}
    penalty: {vol: 0.0}     # optional: score -= coefficient x mean of that metric over the scoring windows
"""
import numpy as np

AGG = {'mean': np.mean, 'min': np.min, 'median': np.median}

def score(results, windows, obj):
    names = [n for n, w in windows.items() if w.get('role') == 'score']
    vals = [results[n][obj.get('metric', 'sharpe')] for n in names]
    sc = float(AGG[obj.get('aggregate', 'mean')](vals))
    for m, c in (obj.get('penalty') or {}).items():
        sc -= float(c) * float(np.mean([results[n][m] for n in names]))
    bad = []
    for m, lim in (obj.get('constraints') or {}).items():
        for n in names:
            v = results[n][m]
            if 'min' in lim and v < lim['min']: bad.append(f'{n} {m}={v:.3f}<{lim["min"]}')
            if 'max' in lim and v > lim['max']: bad.append(f'{n} {m}={v:.3f}>{lim["max"]}')
    return (float('-inf') if bad else sc), '; '.join(bad)
