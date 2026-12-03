"""Per-trade statistics of the live rule (portfolio simulation) for the report tables."""
import pandas as pd, numpy as np, json, copy
from load import load; from config import *; import portfolio as PF, live
m,fr,_=load(); last=fr['SPY'].index[-1]
PN=copy.deepcopy(live.PR); PV=copy.deepcopy(live.PR); PV.pop('tp_fixed',None); PV.pop('sl_fixed',None)
rows=[]; cats={}
for per,a,b in [('训练期',pd.Timestamp('2021-07-01'),CUTOFF),('封存期',HOLD6,last)]:
    for lab,PR in [('固定 +15% / −10%（现行）',PN),('波动率 +1σ / −2σ（原规则）',PV)]:
        E,P,O=PF.simulate(fr,a,b,PR=PR,rule='track52',select='rev',weekly_k=4,monthly_max=15)
        c=P[P.status!='持仓中'].copy(); c['ret']=c.pnl/c.cost
        placed=O[O.get('rank').notna()&(O.get('shares',0)>0)] if 'rank' in O else O
        rows.append(dict(id=f'{per}-{lab}',period=per,variant=lab,fill=len(P)/max(len(placed),1),p_tp=(c.status=='止盈').mean(),p_sl=(c.status=='止损').mean(),
                         p_to=(c.status=='到期平仓').mean(),mean=c.ret.mean(),win=(c.ret>0).mean(),p5=c.ret.quantile(.05),n=int(len(c))))
        if PR is PN:
            c['cat']=c.s.map({s:k for k,pk in PR['picks'].items() for s in pk})
            for k,g in c.groupby('cat'):
                cats.setdefault(k,{})[per]=dict(n=int(len(g)),p_tp=float((g.status=='止盈').mean()),p_sl=float((g.status=='止损').mean()),mean=float(g.ret.mean()))
json.dump(dict(strategy=rows,cats=cats),open('trade_stats.json','w'),ensure_ascii=False,default=float)
print(pd.DataFrame(rows).round(3).to_string(index=False)); print(json.dumps(cats,ensure_ascii=False)[:600])
