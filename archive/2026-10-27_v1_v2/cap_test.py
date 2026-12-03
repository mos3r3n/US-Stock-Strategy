import json,numpy as np,pandas as pd
from config import *; from load import load; import live
from engine import decision_dates
m,fr,_=load(); U=live.PR['universe']; last63=fr['SPY'].index[-64]
res=[]
for sl in [2.0,1.0]:
    live.PR['sl_c']=sl
    for cap in [None,3]:
        rows=[]
        for s in U:
            d=fr[s]; sg=live.sigma_at(d); dd=[t for t in decision_dates(d.index) if t>=DEV_START and np.isfinite(sg[t])]
            if cap: tr=live.run_capped(d,sg,dd,cap)
            else:
                tr=[]; 
                for t in dd: r=live.track(d,t,float(sg[t])); r['t']=t; tr.append(r)
            for r in tr: r['s']=s; r['cat']=live.PR['cats'][s]
            rows+=tr
            # concurrency
        X=pd.DataFrame(rows)
        X['ret']=X.exit/X.buy-1-0.001
        for per,mask in [('训练期',(X.t>=DEV_START)&(X.exit_date<=CUTOFF)),('封存期',(X.t>=HOLD6)&(X.t<=last63))]:
            sub=X[mask|((X.status.isin(['未成交','满仓跳过']))&((X.t<=CUTOFF-pd.Timedelta(days=100)) if per=='训练期' else ((X.t>=HOLD6)&(X.t<=last63))))]
            dec=sub; f=sub[sub.status.isin(['止盈','止损','到期平仓','持仓中'])]
            res.append(dict(sl=sl,cap=cap or '不限',period=per,decisions=len(dec),skipped=int((dec.status=='满仓跳过').sum()),
                trades=len(f),p_tp=(f.status=='止盈').mean(),p_sl=(f.status=='止损').mean(),mean=f.ret.mean(),win=(f.ret>0).mean(),p5=f.ret.quantile(.05)))
        if cap:
            # average / max concurrent positions per stock on Fridays in dev
            X.to_pickle(f'capped_{sl}.pkl')
live.PR['sl_c']=2.0
R=pd.DataFrame(res); R.to_csv('cap_test.csv',index=False); print(R.round(4).to_string(index=False))
