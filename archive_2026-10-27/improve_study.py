import pandas as pd, numpy as np, itertools, sys
from load import load; from config import *; import portfolio as PF, live
m,fr,_=load(); out=[]
base=dict(rule='track52',select='rev',weekly_k=4,monthly_max=15)
W=[('前段2021-07~2023',pd.Timestamp('2021-07-01'),pd.Timestamp('2023-12-29')),('后段2024~2026.4',pd.Timestamp('2024-01-02'),CUTOFF)]
for sm,sf,rg in itertools.product([1.0,1.5,2.0],[0.0,0.5,1.0],['none','half']):
    for name,a,b in W:
        E,P,O=PF.simulate(fr,a,b,slot_mult=sm,spy_frac=sf,regime=rg,**base); st=PF.stats(E)
        out.append(dict(slot_mult=sm,spy_frac=sf,regime=rg,window=name,**st))
    print(sm,sf,rg,flush=True)
R=pd.DataFrame(out); R.to_csv('improve_study.csv',index=False)
