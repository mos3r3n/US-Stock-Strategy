import pandas as pd, numpy as np
from load import load
from config import *
def universe(m, fr, n=100):
    rows=[]
    for s in m.index:
        d=fr[s]
        if d.index[0] > CUTOFF - pd.Timedelta(days=5): continue
        pc=d.loc[:CUTOFF,'Craw'].iloc[-1]; pn=d['Craw'].iloc[-1]
        rows.append((s, m.loc[s,'mcap']*pc/pn/1e9))
    u=pd.DataFrame(rows,columns=['s','mcap_cut']).sort_values('mcap_cut',ascending=False).head(n)
    return list(u.s), dict(zip(u.s,u.mcap_cut))
