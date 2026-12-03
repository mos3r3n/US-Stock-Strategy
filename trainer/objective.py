"""评分：对 role: score 的窗口取某个指标再汇总（mean / min / median），并检查约束。
约束不满足时 score = -inf（候选被淘汰），结果表里记下原因。配置示例::

  objective:
    metric: sharpe_rf       # 任一指标：sharpe_rf sharpe sortino calmar cagr maxdd vol alpha_qqq max_single …
    aggregate: mean         # mean | min | median
    constraints:            # 可选；每项对所有评分窗口检查
      maxdd: {min: -0.22}   # 每个评分窗口最大回撤不深于 −22%
      max_single: {max: 0.20}
    penalty: {vol: 0.0}     # 可选：score -= 系数 × 评分窗口该指标的平均值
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
