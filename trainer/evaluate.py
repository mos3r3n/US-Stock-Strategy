"""Run one policy on one time window with portfolio.simulate and compute its metrics."""
import numpy as np, pandas as pd
from usstrat import portfolio as PF, metrics as MX
from . import data

# Metrics usable in objective.metric, objective.constraints and objective.penalty.
# sharpe = historical definition (no risk-free deduction); sharpe_rf = excess over 13-week T-bills (recommended).
# max_single = highest share of equity in one stock; share_stocks = share of P&L from stock trades; util = average invested share.
METRICS = ['total', 'cagr', 'vol', 'maxdd', 'sharpe', 'sharpe_rf', 'sortino', 'calmar', 'beta_qqq', 'alpha_qqq', 'beta_spy', 'alpha_spy',
           'util', 'trades', 'max_single', 'share_stocks']

def resolve_dates(win, fr, PR):
    """A window end can be a date, or cutoff / paper_start / dev_start (read from the policy), or latest (last day of data)."""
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
    s = PF.stats(E, cap); x = MX.perf(E.equity, fr); at = MX.attribution(E, P, fr, cap, PF.COST)
    return dict(start=str(a.date()), end=str(b.date()), total=float(s['total']), cagr=float(s['cagr']), vol=float(s['vol']),
                maxdd=float(s['maxdd']), sharpe=float(s['sharpe']), sharpe_rf=x['sharpe_rf'], sortino=x['sortino'],
                calmar=float(s['cagr'] / abs(s['maxdd'])) if s['maxdd'] < 0 else np.nan,
                beta_qqq=x.get('beta_qqq'), alpha_qqq=x.get('alpha_qqq'), beta_spy=x.get('beta_spy'), alpha_spy=x.get('alpha_spy'),
                util=float(s['util']), trades=int(len(P)), max_single=max_single(P, E, fr, settings.get('max_single_step', 5)),
                share_stocks=at['share_stocks'], pnl_stocks=at['pnl_stocks'], pnl_qqq=at['pnl_qqq'], pnl_interest=at['pnl_interest'])
