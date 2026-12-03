import pandas as pd, numpy as np, json, copy
from load import load; from config import *; import portfolio as PF, live
m,fr,_=load(); last=fr['SPY'].index[-1]
P0=copy.deepcopy(live.PR); P1=copy.deepcopy(live.PR)
P1['cat_weight']={'1':0.0,'2':0.3,'3':0.2,'4':0.0,'5':0.2}; P1['spy_sleeve']=0.3
kw=dict(rule='track52',select='rev',weekly_k=4,monthly_max=15)
out=[]
for per,a,b in [('训练期',pd.Timestamp('2021-07-01'),CUTOFF),('封存期(参考)',HOLD6,last)]:
    for lab,PR in [('原配置（五类）',P0),('新配置（科技×1.5·防守改SPY）',P1)]:
        E,P,O=PF.simulate(fr,a,b,PR=PR,**kw); out.append(dict(period=per,variant=lab,**PF.stats(E)))
    out.append(dict(period=per,variant='标普500 买入持有',**PF.stats(PF.bench(fr,a,b,kind='SPY'))))
print(pd.DataFrame(out).round(4).to_string(index=False))
