import pandas as pd, numpy as np
from load import load; from config import *; import portfolio as PF
m,fr,_=load(); out=[]
W=[('2021-07~2023',pd.Timestamp('2021-07-01'),pd.Timestamp('2023-12-29')),('2024~2026.4',pd.Timestamp('2024-01-02'),CUTOFF),('训练期全段',pd.Timestamp('2021-07-01'),CUTOFF)]
for rule in ['none','track52','track26','mom6','rel12']:
    for name,a,b in W:
        E,P,O=PF.simulate(fr,a,b,rule=rule); s=PF.stats(E)
        out.append(dict(rule=rule,window=name,**s,skipped=int((O.status=='剔除暂停').sum())))
    print(rule,'done',flush=True)
R=pd.DataFrame(out); R.to_csv('excl_study.csv',index=False); print(R.round(4).to_string(index=False))
