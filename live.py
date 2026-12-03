"""Frozen-parameter functions: range forecasts, trade plan, and trade tracking (incl. open trades)."""
import json, numpy as np, pandas as pd
from engine import features, SIGMAS, decision_dates
import os
BASE=os.path.dirname(os.path.abspath(__file__))
PR=json.load(open(os.path.join(BASE,'policy.json')))
def qfun(H, side, p):        # normalized excursion quantile at prob p
    g=np.array(PR['qgrid']); v=np.array(PR['qt'][str(H)][side]); return np.interp(p,g,v)
def cdf(H, side, z):          # P(normalized excursion <= z)
    g=np.array(PR['qgrid']); v=np.array(PR['qt'][str(H)][side]); return float(np.interp(z,v,g,left=0.0,right=1.0))
def sigma_at(d, key=None):
    f=features(d); return SIGMAS[key or PR.get('sigma_key','mix3')](f)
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
def track(d, t, sg, PRx=None):
    """simulate the frozen rule for decision at t using whatever data exists; status can be open."""
    PRx=PRx or PR
    a,b,c,Hh=PRx['entry_a'],PRx['tp_b'],PRx['sl_c'],PRx['hold']
    idx=d.index; i=idx.get_loc(t); P0=d.C.iloc[i]
    days=int(PRx.get('entry_window',5))          # limit order valid for this many trading days (weekly policy: 5)
    B=P0*np.exp(-a*sg*np.sqrt(days))
    win=idx[i+1:i+1+days]
    if len(win)==0: return dict(status='待挂单',buy=B)
    buf=float(PRx.get('fill_buffer',0) or 0)    # research: require the low to go this fraction below the limit (queue / partial-fill risk)
    hit=[k for k in win if d.L[k]<=B*(1-buf)]
    if not hit: return dict(status='未成交' if len(win)==days else '挂单中',buy=B)
    fd=hit[0]; fill=min(d.O[fd],B); sm=sg*np.sqrt(Hh)
    tp=fill*np.exp(b*sm); sl=fill*np.exp(-c*sm)
    if PRx.get('tp_fixed'): tp=fill*(1+PRx['tp_fixed'])
    if PRx.get('sl_fixed'): sl=fill*(1-PRx['sl_fixed'])
    if PRx.get('sl_cap'): sl=max(sl, fill*(1-PRx['sl_cap']))
    fi=idx.get_loc(fd); days=idx[fi:fi+Hh+1]
    tr=PRx.get('trail')   # optional: {'trigger':g,'stop':'be'|trail_pct,'no_tp':bool} -- raise the stop once a trade is up g
    if tr and tr.get('no_tp'): tp=float('inf')
    peak=fill; armed=False
    fde=PRx.get('fill_day_exits','sl')   # fill day (daily bars cannot tell the order of events): 'sl' = only the stop is checked (in use); 'none' = neither; 'both' = both, stop first
    slip=float(PRx.get('stop_slip',0) or 0)   # research: stops fill this fraction worse
    for j,k in enumerate(days):
        chk_sl = j>0 or fde in ('sl','both'); chk_tp = j>0 or fde=='both'
        if chk_sl and d.L[k]<=sl: return dict(status='止损' if sl<fill else '移动止损',buy=fill,fill_date=fd,exit=(min(d.O[k],sl) if j>0 else sl)*(1-slip),exit_date=k,tp=tp,sl=sl)
        if chk_tp and d.H[k]>=tp: return dict(status='止盈',buy=fill,fill_date=fd,exit=max(d.O[k],tp) if j>0 else tp,exit_date=k,tp=tp,sl=sl)
        if tr and j>0:
            peak=max(peak,d.H[k]); armed=armed or peak>=fill*(1+tr['trigger'])
            if armed: sl=max(sl, fill*1.001 if tr['stop']=='be' else peak*(1-tr['stop']))
    if len(days)==Hh+1: return dict(status='到期平仓',buy=fill,fill_date=fd,exit=d.C[days[-1]],exit_date=days[-1],tp=tp,sl=sl)
    return dict(status='持仓中',buy=fill,fill_date=fd,exit=d.C.iloc[-1],exit_date=idx[-1],tp=tp,sl=sl)

def run_capped(d, sg, dates, cap=None):
    """Chronological signals for one stock with at most `cap` concurrent positions.
    A new limit order is placed at decision t only if positions still open at t
    (filled, exit after t or still holding) are fewer than cap."""
    cap = cap or PR.get('max_positions', 3)
    out=[]; opened=[]
    for t in dates:
        live_now=[o for o in opened if o.get('fill_date') is not None and o['fill_date']<=t and (o['status']=='持仓中' or o['exit_date']>t)]
        if len(live_now)>=cap:
            out.append(dict(status='满仓跳过',t=t,open_n=len(live_now))); continue
        r=track(d,t,float(sg[t])); r['t']=t; r['open_n']=len(live_now)
        out.append(r)
        if r['status'] not in ('未成交','挂单中','待挂单'): opened.append(r)
    return out
