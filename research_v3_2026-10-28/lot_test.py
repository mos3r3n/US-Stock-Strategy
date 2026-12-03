"""Same frozen policy; only how a repeat signal on a stock already held is handled:
 separate = each signal is its own lot with its own TP/SL/63 days (current rule);
 merge    = buy the new lot, and all open lots of that stock switch to the new lot's TP/SL and 63-day clock;
 update   = do not buy; the open lots switch to the new signal's TP/SL and clock (only if the new limit order would fill)."""
import json,sys,pandas as pd,numpy as np
from scipy.optimize import brentq
from load import load
import portfolio_merge as PF
m,fr,_=load(); last=fr['SPY'].index[-1]; CUT=pd.Timestamp('2025-10-24'); PR=json.load(open('policy.json'))
MODES={'分开算（现行）':'separate','继续买入并合并更新':'merge','不买入只更新':'update'}
def sim(a,b,mode,**kw): return PF.simulate(fr,pd.Timestamp(a),pd.Timestamp(b),PR=PR,rule=PR['exclude_rule'],select=PR['select'],weekly_k=PR['weekly_k'],monthly_max=PR['monthly_max'],lot_mode=mode,**kw)
if sys.argv[1]=='win':
    W=[('训练期全段','2015-01-02',CUT),('2015-2018','2015-01-02','2018-12-31'),('2019-2022','2019-01-02','2022-12-30'),('2023-2025.10','2023-01-03',CUT),('封存期(近1年)','2025-10-27',last)]
    rows=[]
    for name,mode in MODES.items():
        for n,a,b in W:
            E,P,O=sim(a,b,mode); c=P[P.status!='持仓中']
            rows.append(dict(mode=name,window=n,**{k:float(v) for k,v in PF.stats(E).items()},lots=len(P),updated=int(P.get('updated',pd.Series(dtype=bool)).fillna(False).sum()) if len(P) else 0,
                             win=float((c.pnl>0).mean()),avg_ret=float(c.ret.mean()) if 'ret' in c else np.nan))
    R=pd.DataFrame(rows); R.to_csv('lot_windows.csv',index=False)
    print(R[['mode','window','cagr','sharpe','maxdd','util','lots','updated','win']].round(3).to_string(index=False))
else:
    start=pd.Timestamp('2024-01-02'); INIT=30000.0; cut=pd.Timestamp('2025-10-27')
    contribs={'2024-04-01':5000,'2024-07-01':5000,'2024-10-01':5000,'2025-01-02':5000,'2025-04-01':5000}
    out={}
    for name,mode in MODES.items():
        E,P,O=sim(start,last,mode,capital=INIT,contribs=contribs); fl={start:INIT,**{d:v for d,v in E.attrs['contribs']}}
        eq=E.equity; u=(1+pd.Series([(eq.iloc[i]-fl.get(eq.index[i],0))/eq.iloc[i-1]-1 for i in range(1,len(eq))],index=eq.index[1:])).cumprod()
        fin=float(eq.iloc[-1]); f=[(d,-v) for d,v in fl.items()]+[(last,fin)]
        x=brentq(lambda r: sum(v/(1+r)**((d-start).days/365) for d,v in f),-0.9,3)
        out[name]=dict(final=fin,profit=fin-55000,xirr=x,maxdd=float((u/u.cummax()-1).min()),holdout=float(u.iloc[-1]/u.asof(cut)-1),lots=len(P),
                       updated=int(P['updated'].fillna(False).sum()) if 'updated' in P else 0)
    json.dump(out,open('lot_dca.json','w'),ensure_ascii=False,indent=1); print(pd.DataFrame(out).T.round(4).to_string())
