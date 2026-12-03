import pandas as pd, copy
from load import load; from config import *; import portfolio as PF, live
m,fr,_=load(); last=fr['SPY'].index[-1]; out=[]
V=[('现行：+1σ / −2σ',{}),('固定 +15% / −10%',dict(tp_fixed=.15,sl_fixed=.10)),('固定 +10% / −8%',dict(tp_fixed=.10,sl_fixed=.08)),
   ('固定 +20% / −12%',dict(tp_fixed=.20,sl_fixed=.12)),('止损封顶 −25%',dict(sl_cap=.25)),('止损封顶 −15%',dict(sl_cap=.15))]
W=[('前段2021-07~2023',pd.Timestamp('2021-07-01'),pd.Timestamp('2023-12-29')),('后段2024~2026.4',pd.Timestamp('2024-01-02'),CUTOFF),
   ('训练期全段',pd.Timestamp('2021-07-01'),CUTOFF),('封存期(参考)',HOLD6,last)]
for lab,ov in V:
    PRx=copy.deepcopy(live.PR); PRx.update(ov)
    for name,a,b in W:
        E,P,O=PF.simulate(fr,a,b,PR=PRx,rule='track52',select='rev',weekly_k=4,monthly_max=15); s=PF.stats(E)
        c=P[P.status!='持仓中'] if len(P) else P
        out.append(dict(variant=lab,window=name,**s,trades=len(P),p_tp=(c.status=='止盈').mean(),p_sl=(c.status=='止损').mean()))
    print(lab,flush=True)
R=pd.DataFrame(out); R.to_csv('exit_study.csv',index=False)
for k in ['cagr','sharpe','maxdd','p_sl']: print(k); print(R.pivot(index='variant',columns='window',values=k).round(3).to_string())
