"""Build the weekly report data (frozen params; latest prices only as inputs)."""
import json,pickle,numpy as np,pandas as pd,sys
from config import *; from load import load; from live import *
from engine import decision_dates
import os
BASE=os.path.dirname(os.path.abspath(__file__))
path=sys.argv[1] if len(sys.argv)>1 else os.path.join(BASE,'data','us_prices.json.gz')
m,fr,fetched=load(path)
asof=fr['SPY'].index[-1]
# reference = last completed week-end strictly before asof's week
wk=decision_dates(fr['SPY'].index)
prev=wk[wk<asof][-1] if wk[-1]==asof else wk[-1]
if wk[-1]!=asof: prev=wk[-1]
prev=[w for w in wk if w<asof][-1]
def ret(s,a,b):
    d=fr[s].C; return float(d.asof(b)/d.asof(a)-1)
ytd0=pd.Timestamp(f'{asof.year-1}-12-31'); m1=asof-pd.Timedelta(days=30)
mkt={s:dict(last=float(fr[s].Craw.iloc[-1]),wk=ret(s,prev,asof),m1=ret(s,m1,asof),ytd=ret(s,ytd0,asof)) for s in ['SPY','QQQ','^VIX','^TNX']}
cats={}
for c,name in PR['catname'].items():
    mem=[s for s,k in PR['cats'].items() if str(k)==c]
    w=[ret(s,prev,asof) for s in mem]; mo=[ret(s,m1,asof) for s in mem]; y=[ret(s,ytd0,asof) for s in mem]
    best=sorted(mem,key=lambda s:ret(s,prev,asof))
    cats[c]=dict(name=name,n=len(mem),members=mem,wk=float(np.mean(w)),m1=float(np.mean(mo)),ytd=float(np.mean(y)),
                 breadth=float(np.mean(np.array(w)>0)),top=best[-2:][::-1],bottom=best[:2],picks=PR['picks'][c],
                 hist=PR['probs'][c])
import portfolio as PF
PORT_CAP=float(PR.get('capital',90000))
PORT_E,PORT_P,PORT_O=PF.simulate(fr,HOLD6,asof,capital=PORT_CAP,rule=PR['exclude_rule'],select=PR['select'],weekly_k=PR['weekly_k'],monthly_max=PR['monthly_max'])
_open=PORT_P[PORT_P.status=='持仓中'] if len(PORT_P) else PORT_P
_lastO=PORT_O[PORT_O.t==PORT_O.t.max()]
_mk=asof.strftime('%Y-%m'); _mo=PORT_O[(PORT_O.t.dt.strftime('%Y-%m')==_mk)&PORT_O.get('rank').notna()&(PORT_O.get('shares',0)>0)]
try:
    EARN=json.load(open(os.path.join(BASE,'data','earnings.json')))['dates']
except Exception: EARN={}
reps=[]
for c,pk in PR['picks'].items():
    for s in pk:
        d=fr[s]; sg=sigma_at(d); P0=float(d.C.iloc[-1]); s0=float(sg.iloc[-1])
        f=d.C; ma50=f.rolling(50).mean().iloc[-1]; ma200=f.rolling(200).mean().iloc[-1]
        rg=ranges(P0,s0); pl=plan(P0,s0)
        # last week's 1w forecast check
        sp=float(sg.asof(prev)); Pp=float(d.C.asof(prev)); rp=ranges(Pp,sp)[5]
        after=d.loc[d.index>prev]
        chk=dict(base=Pp,min10=rp['min10'],max90=rp['max90'],min50=rp['min50'],max50=rp['max50'],
                 actual_low=float(after.L.min()),actual_high=float(after.H.max()),days=int(len(after)))
        # paper-trading trades from frozen rule in recent decisions
        trades=[]
        myP=PORT_P[PORT_P.s==s] if len(PORT_P) else PORT_P
        for _,p in (myP[myP.t>asof-pd.Timedelta(days=95)].iterrows() if len(myP) else []):
            px_=float(p.exit) if p.status!='持仓中' else float(d.C.iloc[-1])
            trades.append(dict(t=str(p.t.date()),status=p.status,buy=float(p.buy),shares=int(p.shares),fill_date=str(p.fill_date.date()),
                               tp=float(p.tp),sl=float(p.sl),exit=px_,exit_date=str(p.exit_date.date()) if p.status!='持仓中' else str(asof.date())))
        openp=myP[myP.status=='持仓中'] if len(myP) else myP
        holding=len(openp); pending=0; cap=PR.get('max_positions',3)
        o=_lastO[_lastO.s==s]; o=o.iloc[0] if len(o) else None
        rank=int(o['rank']) if o is not None and pd.notna(o.get('rank')) else None
        next_sh=int(o['shares']) if rank else 0
        status={'满仓跳过':'满仓暂停','剔除暂停':'近一年亏损·暂停','本周未入选':'本周未入选','不交易·改用SPY':'不交易（改用SPY）'}.get(o['status'] if o is not None else '', '—')
        next_ok=bool(rank and next_sh>0)
        if rank: status=f'推荐 第{rank}位' if next_sh>0 else '推荐但资金不足'
        w=float(o['slot'])*cap/PORT_CAP if rank else 0.0
        slot=float(o['slot']) if rank else 0.0
        pos_sh=int(openp.shares.sum()) if holding else 0; pos_cost=float(openp.cost.sum()) if holding else 0.0
        pos_val=pos_sh*float(d.C.iloc[-1])
        reps.append(dict(s=s,name=m.loc[s,'name'],cat=c,industry=m.loc[s,'industry'],price=float(d.Craw.iloc[-1]),
            wk=ret(s,prev,asof),m1=ret(s,m1,asof),ytd=ret(s,ytd0,asof),vs_spy=ret(s,prev,asof)-mkt['SPY']['wk'],
            vol_ann=s0*np.sqrt(252),above50=bool(f.iloc[-1]>ma50),above200=bool(f.iloc[-1]>ma200),
            ranges={str(H):{k:float(v) for k,v in r.items()} for H,r in rg.items()},
            plan=dict(buy=float(pl['buy']),tp=float(pl['tp']),sl=float(pl['sl']),p_fill=float(pl['p_fill']),
                      tp_pct=float(pl['tp']/pl['buy']-1),sl_tight=float(pl['buy']*np.exp(-PR['sl_c_tight']*s0*np.sqrt(PR['hold']))),sl_tight_pct=float(np.exp(-PR['sl_c_tight']*s0*np.sqrt(PR['hold']))-1),p_sl_tight={str(H):float(1-cdf(H,'dn',np.log(P0/(pl['buy']*np.exp(-PR['sl_c_tight']*s0*np.sqrt(PR['hold']))))/(s0*np.sqrt(H)))) for H in [5,21,63]},sl_pct=float(pl['sl']/pl['buy']-1),buy_pct=float(pl['buy']/P0-1),
                      touch={str(H):v for H,v in pl['touch'].items()}),
            check=chk,trades=trades,holding=holding,pending=pending,cap=cap,next_ok=next_ok,earn=EARN.get(s,''),rec=status,rank=rank,cn=PR['cn'][s],weight=w,slot=slot,next_shares=next_sh,next_amt=next_sh*pl['buy'],pos_shares=pos_sh,pos_cost=pos_cost,pos_value=pos_val))
cov=pd.read_csv(os.path.join(BASE,'holdout_coverage.csv')).to_dict('records')
_spy=fr['SPY'].C; _weak=bool(_spy.iloc[-1]<_spy.rolling(200).mean().iloc[-1])
port=dict(spy_core=float(PORT_E.spy_core.iloc[-1]),spy_value=float(PORT_E.spy.iloc[-1]),regime=('标普跌破200日线·新单减半' if _weak else '标普在200日线上方·正常额度'),capital=PORT_CAP,equity=float(PORT_E.equity.iloc[-1]),cash=float(PORT_E.cash.iloc[-1]),interest=float(PORT_E.attrs['interest']),rate=float(fr['^IRX'].C.iloc[-1]),month_used=int(len(_mo)),monthly_max=PR['monthly_max'],weekly_k=PR['weekly_k'],excluded='、'.join(PORT_E.attrs['excluded'][-1][1]) or '无',invested=float(_open.cost.sum()) if len(_open) else 0.0,start=str(HOLD6.date()),
          ret=float(PORT_E.equity.iloc[-1]/PORT_CAP-1),maxdd=float((PORT_E.equity/PORT_E.equity.cummax()-1).min()),n_open=int(len(_open)))
out=dict(port=port,asof=str(asof.date()),prev=str(prev.date()),fetched=fetched,cutoff=PR['cutoff'],hold6=str(HOLD6.date()),hold3=str(HOLD3.date()),
         mkt=mkt,cats=cats,reps=reps,coverage=cov,params={k:PR[k] for k in ['entry_a','tp_b','sl_c','hold','sigma']},probs=PR['probs'],probs_tight=PR['probs_tight'],holdout_trades=PR['holdout_trades'],dev_buyhold=PR['dev_buyhold'])
json.dump(out,open(os.path.join(BASE,'report.json'),'w'),ensure_ascii=False,indent=1,default=float)
if __name__=='__main__':
    print(out['asof'],out['prev']); print(json.dumps(mkt,indent=0))
    for c in cats.values(): print(c['name'],round(c['wk'],4),c['top'],c['bottom'])
    for r in reps:
        p=r['plan']; g=r['ranges']
        print(f"{r['s']:5} {r['price']:8.2f} wk{r['wk']:+.3f} 1w[{g['5']['min10']:.1f},{g['5']['max90']:.1f}] 1m[{g['21']['min10']:.1f},{g['21']['max90']:.1f}] 1q[{g['63']['min10']:.1f},{g['63']['max90']:.1f}] buy{p['buy']:.2f}({p['buy_pct']:+.3f}) tp{p['tp']:.2f}({p['tp_pct']:+.3f}) sl{p['sl']:.2f}({p['sl_pct']:+.3f}) pf{p['p_fill']:.2f} tpq{p['touch']['63']['tp']:.2f} slq{p['touch']['63']['sl']:.2f} ntr{len(r['trades'])} {[t['status'] for t in r['trades']]}")
