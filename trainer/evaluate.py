"""用 portfolio.simulate 跑一个策略在一个时间窗的结果，并算指标。"""
import numpy as np, pandas as pd
import portfolio as PF
from . import data

METRICS = ['total', 'cagr', 'vol', 'maxdd', 'sharpe', 'util', 'trades', 'max_single']

def resolve_dates(win, fr, PR):
    """窗口端点可写日期，或 cutoff / paper_start（取策略里的值）/ latest（数据最后一天）。"""
    def one(x):
        if x == 'latest': return fr['SPY'].index[-1]
        if x in ('cutoff', 'paper_start', 'dev_start'): return pd.Timestamp(PR[x])
        return pd.Timestamp(str(x))
    return one(win['start']), one(win['end'])

def max_single(P, E, fr, step):
    if not step or not len(P): return 0.0
    Q = P.copy(); Q['fd'] = pd.to_datetime(Q.fill_date); Q['ed'] = pd.to_datetime(Q.exit_date); out = 0.0
    for d in E.index[::step]:
        o = Q[(Q.fd <= d) & (Q.ed.isna() | (Q.ed > d))]
        if len(o): out = max(out, max((g.shares * fr[s].C.asof(d)).sum() for s, g in o.groupby('s')) / E.equity.asof(d))
    return float(out)

def run(PR, win, settings):
    fr = data.prices(settings.get('prices'))
    a, b = resolve_dates(win, fr, PR)
    cap = float(settings.get('capital', PR.get('capital', 90000)))
    E, P, O = PF.simulate(fr, a, b, capital=cap, PR=PR, rule=PR['exclude_rule'], select=PR['select'],
                          weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])
    s = PF.stats(E, cap)
    return dict(start=str(a.date()), end=str(b.date()), total=float(s['total']), cagr=float(s['cagr']), vol=float(s['vol']),
                maxdd=float(s['maxdd']), sharpe=float(s['sharpe']), util=float(s['util']), trades=int(len(P)),
                max_single=max_single(P, E, fr, settings.get('max_single_step', 5)))
