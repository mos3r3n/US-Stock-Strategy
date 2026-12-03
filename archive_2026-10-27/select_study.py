import pandas as pd, numpy as np, sys
from load import load; from config import *; import portfolio as PF
m,fr,_=load(); out=[]
W=[('2021-07~2023',pd.Timestamp('2021-07-01'),pd.Timestamp('2023-12-29')),('2024~2026.4',pd.Timestamp('2024-01-02'),CUTOFF),('训练期全段',pd.Timestamp('2021-07-01'),CUTOFF)]
for rule in ['track52','none']:
  for sel in ['rev','mom','fewest']:
    for name,a,b in W:
        E,P,O=PF.simulate(fr,a,b,rule=rule,select=sel,weekly_k=4,monthly_max=15); s=PF.stats(E)
        n=O[O.get('rank').notna()] if 'rank' in O else O
        out.append(dict(rule=rule,select=sel,window=name,**s,orders=len(n),fills=len(P)))
    print(rule,sel,flush=True)
R=pd.DataFrame(out); R.to_csv('select_study.csv',index=False); print(R.round(4).to_string(index=False))
