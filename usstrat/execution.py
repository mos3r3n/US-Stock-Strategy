"""One trade under the rules: limit order valid for a few days, fill, then take profit / stop / time exit.
Prices come from the frame passed in (dividend-adjusted by default, as-traded when exec_prices is 'split')."""
import numpy as np
from .policy import DEFAULT as PR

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
