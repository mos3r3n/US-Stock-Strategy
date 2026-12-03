"""Frozen range model (fitted in the 2015-2025 retraining): quantiles of future highs / lows in units of sigma*sqrt(H).
Used for the "expected ranges" on the pages and for `plan`; it does not drive the trading rules."""
import numpy as np
from .policy import DEFAULT as PR
from .signals import sigma_at

def qfun(H, side, p):        # normalized excursion quantile at prob p
    g=np.array(PR['qgrid']); v=np.array(PR['qt'][str(H)][side]); return np.interp(p,g,v)
def cdf(H, side, z):          # P(normalized excursion <= z)
    g=np.array(PR['qgrid']); v=np.array(PR['qt'][str(H)][side]); return float(np.interp(z,v,g,left=0.0,right=1.0))
def ranges(P0, sg):
    out={}
    for H in [5,21,63]:
        s=sg*np.sqrt(H)
        out[H]=dict(max10=P0*np.exp(qfun(H,'up',.10)*s), max50=P0*np.exp(qfun(H,'up',.50)*s), max90=P0*np.exp(qfun(H,'up',.90)*s),
                    min50=P0*np.exp(-qfun(H,'dn',.50)*s), min10=P0*np.exp(-qfun(H,'dn',.90)*s), min90=P0*np.exp(-qfun(H,'dn',.10)*s))
    return out
def plan(P0, sg):
    a,b,c,Hh=PR['entry_a'],PR['tp_b'],PR['sl_c'],PR['hold']
    B=P0*np.exp(-a*sg*np.sqrt(5)); tp=B*np.exp(b*sg*np.sqrt(Hh)); sl=B*np.exp(-c*sg*np.sqrt(Hh))
    if PR.get('tp_fixed'): tp=B*(1+PR['tp_fixed'])
    if PR.get('sl_fixed'): sl=B*(1-PR['sl_fixed'])
    if PR.get('sl_cap'): sl=max(sl,B*(1-PR['sl_cap']))
    # touch probabilities from frozen range model (relative to entry price, approx from P0)
    p_fill=1-cdf(5,'dn',a)
    touch={}
    for H in [5,21,63]:
        s=sg*np.sqrt(H)
        touch[H]=dict(tp=1-cdf(H,'up',np.log(tp/P0)/s), sl=1-cdf(H,'dn',np.log(P0/sl)/s))
    return dict(buy=B,tp=tp,sl=sl,p_fill=p_fill,touch=touch)
