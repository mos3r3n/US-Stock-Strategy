"""Day-by-day portfolio simulation (long-term sleeve and idle cash go to PR['park'], default SPY; cash earns PR['cash_rate'] if set, else the 13-week T-bill rate) with cash interest and optional stock exclusion.
Capital split equally across the 5 categories, inverse-vol inside a category
(renormalised over stocks not excluded), each stock budget split into max_positions slots."""
import numpy as np,pandas as pd
import live
from load import dividends
from engine import decision_dates
COST=0.0005  # per side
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

def simulate(fr, start, end, capital=90000.0, PR=None, rule='none', interest=True, select=None, weekly_k=None, monthly_max=None, slot_mult=None, spy_frac=None, regime=None, contribs=None):
    """Simulate the policy PR day by day from start to end with `capital` dollars.

    Returns (E, P, O): E = daily equity / invested / cash / park-ETF values (DataFrame indexed by date),
    P = every filled lot (buy, shares, tp, sl, status, exit), O = every weekly decision per stock (status, rank, shares).
    Optional policy switches: cap_single (max share of equity per stock at order time), per_cat (picks per category per week)."""
    PR=PR or live.PR; cap=PR.get('max_positions',3); rule=PR.get('exclude_rule',rule) if rule=='auto' else rule
    select=select or PR.get('select','all'); weekly_k=weekly_k or PR.get('weekly_k',99); monthly_max=monthly_max or PR.get('monthly_max',999)
    month_count={}
    per_cat=int(PR.get('per_cat',1)); cap_single=PR.get('cap_single')   # v4 switches; absent in v3 = unchanged
    slot_mult=slot_mult if slot_mult is not None else PR.get('slot_mult',1.0); spy_frac=spy_frac if spy_frac is not None else PR.get('spy_frac',0.0); regime=regime or PR.get('regime','none')
    park=PR.get('park','SPY'); spyC=fr[park].C.reindex(fr['SPY'].index).ffill(); spyMA=fr['SPY'].C.rolling(200).mean(); spy_sh=0.0; core_sh=0.0; sleeve=PR.get('spy_sleeve',0.0) if PR.get('cat_weight') else 0.0
    reps=sum(PR['picks'].values(),[]); catn={s:c for c,pk in PR['picks'].items() for s in pk}; cat_of={s:pk for pk in PR['picks'].values() for s in pk}
    # point-in-time universe (research): PR['picks_schedule'] = [{'from': 'YYYY-MM-DD', 'picks': {cat: [..]}}, ...].
    # At each decision only the representatives valid on that date can get new orders; open lots run to their exit as usual.
    sched=sorted(PR.get('picks_schedule') or [], key=lambda e: e['from'])
    if PR.get('pit_rule'):   # v4: add each new year's picks by the frozen rule (pit.py), from data before that year only
        import pit; sched=pit.extend(PR,fr,end)
    if sched:
        reps=list(dict.fromkeys(s for e in sched for pk in e['picks'].values() for s in pk))
        catn={s:c for e in sched for c,pk in e['picks'].items() for s in pk}
    sig={s:live.sigma_at(fr[s],PR.get('sigma_key')) for s in reps}
    # Execution prices. 'adjusted' (in use): fills, stops and marks on dividend-adjusted OHLC. 'split' (research): fills, stops and marks on
    # split-adjusted (as traded) OHLC, with cash dividends credited to open lots on the ex-date. Signals (sigma, ranking) always use adjusted prices.
    exec_split=PR.get('exec_prices','adjusted')=='split'; FX={}; DIV={}
    if exec_split:
        for s in reps:
            d=fr[s]; f=(d.C/d.Craw); FX[s]=pd.DataFrame({'O':d.O/f,'H':d.H/f,'L':d.L/f,'C':d.Craw},index=d.index)
            DIV[s]=dividends(d).to_dict()   # ex-date cash dividend per share (load.dividends)
    PX=(lambda s: FX[s]) if exec_split else (lambda s: fr[s]); div_total=0.0
    cal=fr['SPY'].index; cal=cal[(cal>=start)&(cal<=end)]
    daily=PR.get('decision','weekly')=='daily'     # research switch: decide every trading day instead of each week's last day
    dec=set(cal) if daily else set(t for t in decision_dates(fr['SPY'].index) if start<=t<=end)
    min_z=PR.get('min_z'); day_k=int(PR.get('day_k',1)); week_count={}
    C=pd.DataFrame({s:fr[s].C for s in reps})
    trend_ma=PR.get('trend_ma'); trend_band=float(PR.get('trend_band',1.0))   # research: only buy stocks above band x their N-day average
    MAS=C.rolling(int(trend_ma)).mean() if trend_ma else None
    irx=fr['^IRX'].C.reindex(fr['SPY'].index).ffill().fillna(0) if '^IRX' in fr else pd.Series(0.0,index=fr['SPY'].index)
    Cx=pd.DataFrame({s:PX(s).C for s in reps}); Cc=Cx.reindex(cal).ffill()   # marking prices (= C unless exec_prices is 'split')
    cash=capital; reserved={}; pending=[]; openp=[]; closed=[]; allpos=[]; orders=[]; eq=[]; interest_total=0.0; prev=None; excl_log=[]
    contribs=sorted((pd.Timestamp(k),v) for k,v in (contribs or {}).items()); contrib_log=[]
    first=True
    for day in cal:
        if first and sleeve>0:
            px_=float(spyC.asof(day)); core_sh=capital*sleeve/px_; cash-=capital*sleeve*(1+COST)
        first=False
        while contribs and contribs[0][0]<=day:
            k,v=contribs.pop(0); cash+=v; capital+=v; contrib_log.append((day,v))
            if sleeve>0: px_=float(spyC.asof(day)); core_sh+=v*sleeve/px_; cash-=v*sleeve*(1+COST)
        if prev is not None and interest:
            r=PR['cash_rate'] if PR.get('cash_rate') is not None else float(irx.asof(prev))/100
            if PR.get('apply_cash_spread'): r=max(r-float(PR.get('cash_spread',0) or 0),0.0)   # research: broker rate below T-bills
            gain=cash*r*(day-prev).days/365; cash+=gain; interest_total+=gain
        if exec_split:
            for p in openp:
                dv=DIV[p['s']].get(day)
                if dv and p['fill_date']<day: cash+=p['shares']*dv; div_total+=p['shares']*dv
        # fills
        for o in [o for o in pending if o['fill_date']==day]:
            pending.remove(o); cash-=o['cost']; openp.append(o)
        if cash<0 and spy_sh>0:
            px_=float(spyC.asof(day)); need=min(spy_sh,(-cash)/(px_*(1-COST))); spy_sh-=need; cash+=need*px_*(1-COST)
        # exits
        for p in [p for p in openp if p['exit_date'] is not None and p['exit_date']==day]:
            openp.remove(p); proceeds=p['shares']*p['exit']*(1-COST); cash+=proceeds
            p['pnl']=proceeds-p['cost']; p['ret']=p['pnl']/p['cost']; closed.append(p)
        # expire unfilled reservations
        for k in [k for k,v in reserved.items() if v['until']<=day]: reserved.pop(k)
        if day in dec:
            if sched:
                cur=[e for e in sched if pd.Timestamp(e['from'])<=day]; cur=(cur[-1] if cur else sched[0])['picks']
                PRd={**PR,'picks':cur}; reps_now=sum(cur.values(),[]); cat_of={s:pk for pk in cur.values() for s in pk}
            else: PRd=PR; reps_now=reps
            ctx=dict(closed=closed,cat_of=cat_of,
                     mom={s:float(C[s].asof(day)/C[s].asof(day-pd.Timedelta(days=182))-1) for s in reps_now},
                     mom12={s:float(C[s].asof(day)/C[s].asof(day-pd.Timedelta(days=365))-1) for s in reps_now})
            ex={s for s in reps_now if RULES[rule](ctx,s,day)}
            excl_log.append((day,sorted(ex)))
            sn={s:float(sig[s].asof(day)) for s in reps_now}; w=weights(sn,PRd,ex)
            avail=cash-sum(v['amt'] for v in reserved.values())
            elig=[]
            for s in reps_now:
                d=fr[s]
                if day not in d.index or not np.isfinite(sn[s]): continue
                if cat_share(PR,catn[s])<=0: orders.append(dict(s=s,t=day,status='不交易·改用SPY')); continue
                if s in ex: orders.append(dict(s=s,t=day,status='剔除暂停')); continue
                n_open=sum(1 for p in openp if p['s']==s)+sum(1 for p in pending if p['s']==s)+sum(1 for k in reserved if k[0]==s)
                if n_open>=cap: orders.append(dict(s=s,t=day,status='满仓跳过')); continue
                wk=float(np.log(C[s].asof(day)/C[s].asof(day-pd.Timedelta(days=7))))/(sn[s]*np.sqrt(5))
                if min_z is not None and wk>min_z: orders.append(dict(s=s,t=day,status='跌幅未达门槛')); continue
                if MAS is not None and float(C[s].asof(day))<trend_band*float(MAS[s].asof(day)): orders.append(dict(s=s,t=day,status='长期趋势向下')); continue
                score={'rev':wk,'mom':-ctx['mom'][s],'fewest':n_open+wk*0.01,'all':0}[select]
                elig.append((score,s,n_open))
            elig.sort()
            mk=day.strftime('%Y-%m'); left=monthly_max-month_count.get(mk,0)
            wkk=day.strftime('%G-%V'); kcap=min(day_k,weekly_k-week_count.get(wkk,0)) if daily else weekly_k
            chosen=[]; usedc=set()
            for sc,s,n_open in elig:
                if len(chosen)>=min(kcap,left): break
                if select!='all' and sum(1 for x in chosen if catn[x]==catn[s])>=per_cat: continue
                chosen.append(s); usedc.add(catn[s])
            for sc,s,n_open in elig:
                if s not in chosen: orders.append(dict(s=s,t=day,status='本周未入选')); continue
                d=fr[s]
                slot=capital*w[s]/cap*slot_mult
                if regime=='half' and float(fr['SPY'].C.asof(day))<float(spyMA.asof(day)): slot*=0.5
                elif regime not in ('none','half'): slot*=regime_mult(regime,fr,day,spyMA)
                PRs={**PR,**PR['exit_by_cat'][catn[s]]} if catn[s] in PR.get('exit_by_cat',{}) else PR
                r=live.track(PX(s),day,sn[s],PRs); amt=min(slot,max(avail+spy_sh*float(spyC.asof(day))*(1-COST),0))
                if cap_single:   # v4: one stock (open + pending + reserved + this order) <= cap_single x current equity
                    pxs=float(spyC.asof(day)); eqnow=cash+(spy_sh+core_sh)*pxs+sum(p['shares']*float(Cx[p['s']].asof(day)) for p in openp)
                    expo=sum(p['shares']*float(Cx[s].asof(day)) for p in openp if p['s']==s)+sum(o['cost'] for o in pending if o['s']==s)+sum(v['amt'] for k,v in reserved.items() if k[0]==s)
                    amt=min(amt,max(cap_single*eqnow-expo,0))
                sh=int(amt//r['buy'])
                orders.append(dict(s=s,t=day,status=r['status'],buy=r['buy'],shares=sh,slot=slot,rank=chosen.index(s)+1))
                if sh==0: continue
                month_count[mk]=month_count.get(mk,0)+1
                week_count[wkk]=week_count.get(wkk,0)+1
                if r['status'] in ('未成交','待挂单'): continue
                cost=sh*r['buy']*(1+COST)
                if r['status']=='挂单中':
                    reserved[(s,day)]=dict(amt=cost,until=day+pd.Timedelta(days=8)); avail-=cost; continue
                ex_d=r['exit_date'] if r['status']!='持仓中' else None
                o=dict(s=s,t=day,fill_date=r['fill_date'],exit_date=ex_d if (ex_d is not None and ex_d<=end) else None,
                       status=r['status'] if (ex_d is not None and ex_d<=end) else '持仓中',shares=sh,buy=r['buy'],cost=cost,tp=r['tp'],sl=r['sl'],exit=r['exit'])
                if o['fill_date']>end: continue
                pending.append(o); allpos.append(o); avail-=cost
                if o['fill_date']<=day: pending.remove(o); cash-=cost; openp.append(o)
            # park idle cash in SPY: keep reserved orders + one week of new orders in cash
            if spy_frac>0:
                px_=float(spyC.asof(day)); avg_slot=capital/len(reps_now)/cap*slot_mult
                keep=sum(v['amt'] for v in reserved.values())+sum(o['cost'] for o in pending)+weekly_k*avg_slot
                tot=cash+spy_sh*px_; target=spy_frac*max(tot-keep,0); diff=target-spy_sh*px_
                if abs(diff)>500:
                    if diff>0: spy_sh+=diff/px_; cash-=diff*(1+COST)
                    else: spy_sh+=diff/px_; cash+=(-diff)*(1-COST)
        mv=sum(p['shares']*Cc.at[day,p['s']] for p in openp)+(spy_sh+core_sh)*float(spyC.asof(day))
        eq.append((day,cash+mv,sum(p['cost'] for p in openp),cash,spy_sh*float(spyC.asof(day)),core_sh*float(spyC.asof(day))))
        prev=day
    E=pd.DataFrame(eq,columns=['date','equity','invested','cash','spy','spy_core']).set_index('date')
    P=pd.DataFrame(allpos)
    if len(P):
        P['pnl']=[p.get('pnl',np.nan) for p in allpos]
    E.attrs['interest']=interest_total; E.attrs['dividends']=div_total; E.attrs['contribs']=contrib_log; E.attrs['excluded']=excl_log
    return E,P,pd.DataFrame(orders)
def stats(E, capital=90000.0):
    """Total return, CAGR, annualised vol, max drawdown, average invested share, Sharpe (rf = 0) and interest earned."""
    r=E.equity.pct_change().dropna(); yrs=len(E)/252; tot=E.equity.iloc[-1]/capital-1
    return dict(total=tot,cagr=(1+tot)**(1/yrs)-1,vol=r.std()*np.sqrt(252),maxdd=(E.equity/E.equity.cummax()-1).min(),
                util=(E.invested/E.equity).mean(),sharpe=r.mean()/r.std()*np.sqrt(252),interest=E.attrs.get('interest',0.0))
def bench(fr, start, end, capital=90000.0, PR=None, kind='SPY'):
    """Buy-and-hold benchmark equity: SPY, QQQ, or the representative stocks at inverse-vol weights."""
    PR=PR or live.PR; cal=fr['SPY'].index; cal=cal[(cal>=start)&(cal<=end)]
    if kind in ('SPY','QQQ'):
        p=fr[kind].C.reindex(cal); eq=capital*p/p.iloc[0]
    else:
        reps=sum(PR['picks'].values(),[]); sn={s:float(live.sigma_at(fr[s]).asof(cal[0])) for s in reps}; w=weights(sn,PR)
        eq=sum(capital*w[s]*fr[s].C.reindex(cal).ffill()/fr[s].C.reindex(cal).ffill().iloc[0] for s in reps)
    return pd.DataFrame({'equity':eq,'invested':eq})
