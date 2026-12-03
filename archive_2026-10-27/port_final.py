import pandas as pd, numpy as np, copy
from load import load; from config import *; import portfolio as PF, live
m,fr,_=load(); last=fr['SPY'].index[-1]; out=[]
base=dict(rule='track52',select='rev',weekly_k=4,monthly_max=15)
PN=copy.deepcopy(live.PR); PO=copy.deepcopy(live.PR); PO.pop('cat_weight',None); PO.pop('spy_sleeve',None)
V=[('当前配置（科技×1.5·防守改SPY·固定+15%/−10%）',dict(PR=PN,slot_mult=1.5,spy_frac=0.5,regime='half')),
   ('五类配置（额度×1.5·闲置一半买SPY·弱市减半）',dict(PR=PO,slot_mult=1.5,spy_frac=0.5,regime='half')),
   ('五类保守方案（仅弱市减半）',dict(PR=PO,slot_mult=1.0,spy_frac=0.0,regime='half'))]
for per,a,b in [('训练期',pd.Timestamp('2021-07-01'),CUTOFF),('封存期(参考)',HOLD6,last)]:
    for lab,kw in V:
        E,P,O=PF.simulate(fr,a,b,**base,**kw); out.append(dict(period=per,variant=lab,**PF.stats(E)))
    for k,lab in [('SPY','标普500 买入持有'),('reps','15只五类同配比买入持有')]:
        out.append(dict(period=per,variant=lab,**PF.stats(PF.bench(fr,a,b,kind=k,PR=PO))))
    print(per,flush=True)
R=pd.DataFrame(out); R.to_csv('port_stats.csv',index=False); print(R.round(4).to_string(index=False))
