import pandas as pd, numpy as np, json
from load import load; import portfolio as PF, live
from scipy.optimize import brentq
m,fr,_=load(); PR=live.PR
start=pd.Timestamp('2024-01-02'); end=fr['SPY'].index[-1]
contribs={'2024-04-01':5000,'2024-07-01':5000,'2024-10-01':5000,'2025-01-02':5000,'2025-04-01':5000}
E,P,O=PF.simulate(fr,start,end,capital=30000.0,rule=PR['exclude_rule'],select=PR['select'],weekly_k=PR['weekly_k'],monthly_max=PR['monthly_max'],contribs=contribs)
flows=[(start,-30000.0)]+[(d,-v) for d,v in E.attrs['contribs']]
# SPY with same flows
spy=fr['SPY'].C; sh=30000/spy.asof(start); 
for d,v in E.attrs['contribs']: sh+=v/spy.asof(d)
cal=E.index; spy_eq=pd.Series(0.0,index=cal); sh_t=0.0; cf=dict([(start,30000.0)]+E.attrs['contribs'])
for d in cal:
    if d in cf: sh_t+=cf[d]/spy[d]
    spy_eq[d]=sh_t*spy[d]
def xirr(fl,final):
    fl=fl+[(end,final)]; t0=fl[0][0]
    f=lambda r: sum(v/(1+r)**((d-t0).days/365) for d,v in fl)
    return brentq(f,-0.9,1.0)
invested=30000+sum(contribs.values())
def dd(x): return float((x/x.cummax()-1).min())
# drawdown on a contribution-adjusted basis: use unit value (time-weighted)
def twr(eq):
    r=[]; prev=None
    for d in eq.index:
        if prev is not None:
            add=cf.get(d,0.0) if d!=start else 0.0
            r.append((eq[d]-add)/eq[prev]-1)
        prev=d
    u=(1+pd.Series(r,index=eq.index[1:])).cumprod(); return u
us=twr(E.equity); ub=twr(spy_eq)
res={}
for name,eq,u in [('策略',E.equity,us),('标普500',spy_eq,ub)]:
    fin=float(eq.iloc[-1])
    res[name]=dict(final=fin,profit=fin-invested,ret=fin/invested-1,xirr=xirr(flows,fin),twr=float(u.iloc[-1]-1),maxdd=dd(u))
print('总投入',invested,'期间',start.date(),'~',end.date())
print(pd.DataFrame(res).T.round(4))
# split: in-sample (to 2026-04-22) vs after
cut=pd.Timestamp('2026-04-22')
for name,eq in [('策略',E.equity),('标普500',spy_eq)]:
    print(name,'2026-04-22净值',round(float(eq.asof(cut))),' 之后涨幅',round(float(eq.iloc[-1]/eq.asof(cut)-1),4))
print('利息',round(E.attrs['interest']),'成交笔数',len(P),'当前持仓',int((P.status=='持仓中').sum()) if len(P) else 0,'当前SPY',round(float(E.spy.iloc[-1])),'现金',round(float(E.cash.iloc[-1])))
yr=E.equity.resample('YE').last(); print('年末净值',yr.round(0).to_dict())
# by year closed trades
if len(P):
    c=P[P.status!='持仓中'].copy(); c['ret']=c.pnl/c.cost
    print(c.groupby(c.exit_date.dt.year).agg(n=('ret','size'),win=('ret',lambda x:(x>0).mean()),pnl=('pnl','sum')).round(3))
    print('按股票盈亏', P.assign(pnl=P.pnl.fillna(0)).groupby('s').pnl.sum().sort_values().round(0).to_dict())
E.to_csv('dca_equity.csv'); spy_eq.to_csv('dca_spy.csv')
json.dump({k:{kk:float(vv) for kk,vv in v.items()} for k,v in res.items()},open('dca_result.json','w'),ensure_ascii=False)
