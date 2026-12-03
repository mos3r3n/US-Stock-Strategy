"""Earnings filter test on the live policy (v3-QQQ, cash = T-bill - 0.3%). Earnings dates: Yahoo history to ~2025-05,
later quarters projected (+364 days), upcoming ones from data/earnings.json. After-close reports count from the next day."""
import json,sys,copy,pandas as pd
from scipy.optimize import brentq
from load import load
import portfolio_earn as PF
m,fr,_=load(); last=fr['SPY'].index[-1]; CUT=pd.Timestamp('2025-10-24')
B=json.load(open('policy_final.json')); B['earn_file']='earn_events.json'
V={'不过滤（现行）':{},'挂单周内有财报就不买（7天）':dict(earn_skip_days=7),'两周内有财报就不买（14天）':dict(earn_skip_days=14),
   '两周内有财报买一半':dict(earn_half_days=14),'挂单周内有财报买一半':dict(earn_half_days=7)}
POL={k:{**copy.deepcopy(B),**v} for k,v in V.items()}
def sim(PR,a,b,**kw): return PF.simulate(fr,pd.Timestamp(a),pd.Timestamp(b),PR=PR,rule=PR['exclude_rule'],select=PR['select'],weekly_k=PR['weekly_k'],monthly_max=PR['monthly_max'],**kw)
if sys.argv[1]=='win':
    W=[('训练期全段','2015-01-02',CUT),('2015-2018','2015-01-02','2018-12-31'),('2019-2022','2019-01-02','2022-12-30'),('2023-2025.10','2023-01-03',CUT),('封存期(近1年)','2025-10-27',last)]
    rows=[]
    for k,PR in POL.items():
        for n,a,b in W:
            E,P,O=sim(PR,a,b); c=P[P.status!='持仓中']
            rows.append(dict(rule=k,window=n,**{x:float(y) for x,y in PF.stats(E).items()},trades=len(P),p_sl=float((c.status=='止损').mean()),
                             worst=float(c.ret.min()),skipped=int((O.status=='财报前跳过').sum()) if len(O) else 0))
    R=pd.DataFrame(rows); R.to_csv('earn_windows.csv',index=False)
    print(R[['rule','window','cagr','sharpe','maxdd','trades','p_sl','worst','skipped']].round(3).to_string(index=False))
else:
    start=pd.Timestamp('2024-01-02'); INIT=30000.0; cut=pd.Timestamp('2025-10-27')
    contribs={'2024-04-01':5000,'2024-07-01':5000,'2024-10-01':5000,'2025-01-02':5000,'2025-04-01':5000}; out={}
    for k,PR in POL.items():
        E,P,O=sim(PR,start,last,capital=INIT,contribs=contribs); fl={start:INIT,**{d:v for d,v in E.attrs['contribs']}}; eq=E.equity
        u=(1+pd.Series([(eq.iloc[i]-fl.get(eq.index[i],0))/eq.iloc[i-1]-1 for i in range(1,len(eq))],index=eq.index[1:])).cumprod()
        fin=float(eq.iloc[-1]); f=[(d,-v) for d,v in fl.items()]+[(last,fin)]
        out[k]=dict(profit=fin-55000,xirr=brentq(lambda r: sum(v/(1+r)**((d-start).days/365) for d,v in f),-0.9,3),maxdd=float((u/u.cummax()-1).min()),holdout=float(u.iloc[-1]/u.asof(cut)-1),trades=len(P))
    json.dump(out,open('earn_dca.json','w'),ensure_ascii=False,indent=1); print(pd.DataFrame(out).T.round(4).to_string())
