"""Freeze all strategy parameters using ONLY data whose outcomes end on/before CUTOFF."""
import json, pickle, numpy as np, pandas as pd
from config import *
from engine import norm_excursions
from trade import B_GRID, C_GRID
D=pickle.load(open('panel.pkl','rb')); P=D['P']; picks=pickle.load(open('picks.pkl','rb'))
SIG='mix3'; A,B,Cc,HOLD=0.5,1.0,2.0,63
GRID=np.round(np.arange(0.01,1.0,0.01),2)
qt={}
for hn,H in HORIZONS.items():
    fit=P[(P[f'end_{H}']<=CUTOFF)&P[SIG].notna()]
    up,dn=norm_excursions(fit,SIG,H); ok=up.notna()&dn.notna()
    qt[H]={'up':np.quantile(up[ok],GRID).tolist(),'dn':np.quantile(dn[ok],GRID).tolist(),'n':int(ok.sum())}
T=pd.read_pickle(f'trades_{HOLD}.pkl'); dv=T[(T.end<=CUTOFF)&(T.a==A)]
bi,ci=B_GRID.index(B),C_GRID.index(Cc)
def probs(x):
    f=x[x.filled]; R=np.array([r[bi,ci] for r in f.ret]); K=np.array([k[bi,ci] for k in f.typ])
    return dict(n=len(x),fill=len(f)/len(x),p_tp=(K==1).mean(),p_sl=(K==2).mean(),p_to=(K==3).mean(),
                mean=float(np.mean(np.exp(R)-1)),win=float((R>0).mean()),p5=float(np.quantile(np.exp(R)-1,0.05)),
                to_mean=float(np.mean(np.exp(R[K==3])-1)))
pr={'all':probs(dv)}
for c in sorted(dv.cat.unique()): pr[int(c)]=probs(dv[dv.cat==c])
CATNAME={1:'防御型（必需消费·医药·电信·公用）',2:'大型科技与互联网平台',3:'半导体与AI硬件',4:'利率敏感型优质股（零售·医疗器械·铁路·地产）',5:'经济周期型（银行·能源·工业·传媒）'}
params=dict(cutoff=str(CUTOFF.date()),sigma='mix3 = (EWMA94 + 63日 + 252日波动率)/3',
            entry_a=A,tp_b=B,sl_c=Cc,hold=HOLD,entry_days=5,cost=0.001,qgrid=GRID.tolist(),qt=qt,
            probs={str(k):v for k,v in pr.items()},picks={str(k):v for k,v in picks.items()},catname={str(k):v for k,v in CATNAME.items()},
            cats={k:int(v) for k,v in D['cats'].items()},universe=D['U'])
json.dump(params,open('params.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(pr,indent=1))
for H in qt: print(H,'q10/50/90 up',np.round(np.array(qt[H]['up'])[[9,49,89]],2),'dn',np.round(np.array(qt[H]['dn'])[[9,49,89]],2))
