"""No retraining: same frozen rules, only the parking/long-term asset SPY is replaced by QQQ (30% sleeve + idle cash)."""
import json,sys,pandas as pd,numpy as np
from scipy.optimize import brentq
from load import load
import portfolio as PF
m,fr,_=load(); last=fr['SPY'].index[-1]; CUT=pd.Timestamp('2025-10-24')
frQ=dict(fr); frQ['SPY']=fr['QQQ']
r=(fr['SPY'].C.pct_change().fillna(0)+fr['QQQ'].C.pct_change().fillna(0))/2
frH=dict(fr); frH['SPY']=pd.DataFrame({'C':100*(1+r).cumprod()},index=fr['SPY'].index)   # 50/50 SPY+QQQ, rebalanced daily
assert fr['QQQ'].index.equals(fr['SPY'].index)
POL={'现行策略':json.load(open('policy.json'))}
mode=sys.argv[1]
if mode=='win':
    W=[('训练期全段','2015-01-02',CUT),('2015-2018','2015-01-02','2018-12-31'),('2019-2022','2019-01-02','2022-12-30'),('2023-2025.10','2023-01-03',CUT),('封存期(近1年)','2025-10-27',last)]
    rows=[]
    for pn,PR in POL.items():
        for an,F in [('SPY',fr),('QQQ',frQ),('各半',frH)]:
            for n,a,b in W:
                E,P,O=PF.simulate(F,pd.Timestamp(a),pd.Timestamp(b),PR=PR,rule=PR['exclude_rule'],select=PR['select'],weekly_k=PR['weekly_k'],monthly_max=PR['monthly_max'])
                rows.append(dict(policy=pn,asset=an,window=n,**{k:float(v) for k,v in PF.stats(E).items()}))
    for an,F in [('SPY',fr),('QQQ',frQ),('各半',frH)]:
        for n,a,b in W: rows.append(dict(policy='买入持有',asset=an,window=n,**{k:float(v) for k,v in PF.stats(PF.bench(F,pd.Timestamp(a),pd.Timestamp(b))).items()}))
    R=pd.DataFrame(rows); R.to_csv('mix_windows.csv',index=False)
    print(R.pivot_table(index=['policy','asset'],columns='window',values=['cagr','sharpe','maxdd'],sort=False).round(3).to_string())
else:
    start=pd.Timestamp('2024-01-02'); INIT=30000.0; cut=pd.Timestamp('2025-10-27')
    contribs={'2024-04-01':5000,'2024-07-01':5000,'2024-10-01':5000,'2025-01-02':5000,'2025-04-01':5000}
    flows={start:INIT,**{pd.Timestamp(k):float(v) for k,v in contribs.items()}}; inv=sum(flows.values())
    curves={}
    for pn,PR in POL.items():
        for an,F in [('SPY',fr),('QQQ',frQ),('各半',frH)]:
            E,P,O=PF.simulate(F,start,last,capital=INIT,PR=PR,rule=PR['exclude_rule'],select=PR['select'],weekly_k=PR['weekly_k'],monthly_max=PR['monthly_max'],contribs=contribs)
            curves[f'{pn}+{an}']=E.equity
    cal=curves['现行策略+SPY'].index
    for an,c in [('SPY',fr['SPY'].C),('QQQ',fr['QQQ'].C),('各半',frH['SPY'].C)]:
        sh=0; s=[]
        for d in cal:
            if d in flows: sh+=flows[d]/c[d]
            s.append(sh*c[d])
        curves[f'只买{an}' if an!='各半' else '只买SPY+QQQ各半']=pd.Series(s,index=cal)
    fl_d={d:flows[d] for d in cal if d in flows}
    def twr(eq): return (1+pd.Series([(eq.iloc[i]-fl_d.get(eq.index[i],0))/eq.iloc[i-1]-1 for i in range(1,len(eq))],index=eq.index[1:])).cumprod()
    def xirr(fin):
        fl=[(d,-v) for d,v in fl_d.items()]+[(last,fin)]
        return brentq(lambda r: sum(v/(1+r)**((d-start).days/365) for d,v in fl),-0.9,3)
    out={}
    for k,eq in curves.items():
        u=twr(eq); fin=float(eq.iloc[-1])
        out[k]=dict(final=fin,profit=fin-inv,xirr=xirr(fin),maxdd=float((u/u.cummax()-1).min()),holdout=float(u.iloc[-1]/u.asof(cut)-1))
    pd.DataFrame(curves).to_csv('mix_dca_equity.csv'); json.dump(out,open('mix_dca.json','w'),ensure_ascii=False,indent=1)
    print(pd.DataFrame(out).T.round(4).to_string())
