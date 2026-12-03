"""Capital weights per stock, pause rules (`exclude_rule`) and market filters (`regime`)."""
import numpy as np, pandas as pd
def cat_share(PR, c):
    cw=PR.get('cat_weight')
    if not cw: return 1/len(PR['picks'])
    return cw.get(str(c),0.0)
def weights(sig_now, PR, excluded=()):
    w={}
    for c,pk in PR['picks'].items():
        act=[s for s in pk if s not in excluded and cat_share(PR,c)>0]
        inv={s:1/sig_now[s] for s in act}; tot=sum(inv.values()) or 1
        for s in pk: w[s]=(inv[s]/tot*cat_share(PR,c)) if s in act else 0.0
    return w
RULES={
 'none':  lambda ctx,s,t: False,
 # pause a stock whose own closed strategy trades over the past 52 weeks lost money on average (>=3 trades)
 'track52': lambda ctx,s,t: (lambda x: len(x)>=3 and np.mean(x)<0)([p['ret'] for p in ctx['closed'] if p['s']==s and t-pd.Timedelta(weeks=52)<p['exit_date']<=t]),
 'track26': lambda ctx,s,t: (lambda x: len(x)>=3 and np.mean(x)<0)([p['ret'] for p in ctx['closed'] if p['s']==s and t-pd.Timedelta(weeks=26)<p['exit_date']<=t]),
 # pause a stock that is the weakest in its category over 6 months AND down over 6 months
 'mom6':  lambda ctx,s,t: ctx['mom'][s] < 0 and ctx['mom'][s]==min(ctx['mom'][x] for x in ctx['cat_of'][s]),
 # pause a stock whose 12-month return trails its category average by more than 20 points
 'rel12': lambda ctx,s,t: ctx['mom12'][s] - np.mean([ctx['mom12'][x] for x in ctx['cat_of'][s]]) < -0.20,
}
def regime_mult(regime, fr, day, spyMA):
    """Market-regime multiplier for new orders (1 = normal, 0.5 = half size, 0 = no new orders). 'none' and 'half' are handled inline.
    pause     : SPY below its 200-day average -> 0
    ma50      : SPY 50-day average below its 200-day average -> 0.5
    vix       : VIX >= 25 -> 0.5, VIX >= 35 -> 0
    three     : normal 1; SPY below 200-day OR VIX >= 25 -> 0.5; SPY below 200-day AND VIX >= 30 -> 0"""
    spy=float(fr['SPY'].C.asof(day)); below=spy<float(spyMA.asof(day))
    vix=float(fr['^VIX'].Craw.asof(day)) if '^VIX' in fr else 0.0
    if regime=='pause': return 0.0 if below else 1.0
    if regime=='ma50': return 0.5 if float(fr['SPY'].C.rolling(50).mean().asof(day))<float(spyMA.asof(day)) else 1.0
    if regime=='vix': return 0.0 if vix>=35 else 0.5 if vix>=25 else 1.0
    if regime=='three': return 0.0 if (below and vix>=30) else 0.5 if (below or vix>=25) else 1.0
    raise ValueError(f'unknown regime {regime}')

