import json,pickle,numpy as np,pandas as pd
from config import *; from load import load; from live import *
from engine import norm_excursions
D=pickle.load(open('panel.pkl','rb')); P=D['P']; m,fr,_=load()
last=fr['SPY'].index[-1]; reps=sum(PR['picks'].values(),[])
def coverage(X,H):
    X=X[X['mix3'].notna()]; s=X['mix3']*np.sqrt(H); yu=X[f'zmax_{H}']; yd=-X[f'zmin_{H}']
    r={}
    for p in [.1,.5,.9]:
        r[f'max≤q{int(p*100)}']=(yu<=qfun(H,'up',p)*s).mean(); r[f'min浅于q{int(p*100)}']=(yd<=qfun(H,'dn',p)*s).mean()
    r['n']=len(X); return r
rows=[]
for wname,ws in [('近6个月',HOLD6),('近3个月',HOLD3),('训练期(2021-26.4)',DEV_START)]:
    for grp,G in [('全部100只',P),('15只代表股',P[P.s.isin(reps)])]:
        for hn,H in HORIZONS.items():
            we = CUTOFF if ws==DEV_START else last
            X=G[(G.t>=ws)&(G[f'end_{H}']<=we)&G[f'end_{H}'].notna()]
            if ws!=DEV_START: X=X[X.t>=ws]
            if len(X)<20: continue
            rows.append(dict(window=wname,group=grp,H=hn,**coverage(X,H)))
Cv=pd.DataFrame(rows); print(Cv.round(3).to_string(index=False)); Cv.to_csv('holdout_coverage.csv',index=False)
# trades in holdout with frozen rule
tr=[]
for s in PR['universe']:
    d=fr[s]; sg=sigma_at(d)
    for t in decision_dates(d.index):
        if t<HOLD6: continue
        r=track(d,t,sg[t]); r.update(s=s,cat=PR['cats'][s],t=t,P0=d.C[t]); tr.append(r)
TR=pd.DataFrame(tr); TR.to_pickle('holdout_trades.pkl')
TR['ret']=TR.exit/TR.buy-1-0.001
done=TR[TR.status.isin(['止盈','止损','到期平仓'])]; filled=TR[~TR.status.isin(['未成交','挂单中','待挂单'])]
dec=TR[TR.status!='挂单中']
print('\n决策数',len(TR),' 成交率 %.3f (训练期预测 %.3f)'%((~dec.status.isin(['未成交'])).mean(),PR['probs']['all']['fill']))
print(TR.status.value_counts())
c=done.status.value_counts(normalize=True); print('已了结交易 n=%d'%len(done)); print(c.round(3))
print('已了结平均收益 %.4f 胜率 %.3f'%(done.ret.mean(),(done.ret>0).mean()))
print('持仓中浮动收益 %.4f'%TR[TR.status=='持仓中'].ret.mean())
# completeness-aware comparison: decisions whose 63d window completed
comp=TR[TR.t<=fr['SPY'].index[-64]]
print('窗口完整的决策 n=%d, 成交率 %.3f'%(len(comp),(~comp.status.isin(['未成交'])).mean()))
cf=comp[~comp.status.isin(['未成交'])]; print(cf.status.value_counts(normalize=True).round(3)); print('完整窗口平均收益 %.4f 胜率 %.3f p5 %.3f'%(cf.ret.mean(),(cf.ret>0).mean(),cf.ret.quantile(.05)))
bh=[]
for s in PR['universe']:
    d=fr[s]
    for t in decision_dates(d.index):
        if t<HOLD6 or t>fr['SPY'].index[-64]: continue
        i=d.index.get_loc(t); bh.append(d.C.iloc[i+63]/d.C.iloc[i]-1-0.001)
print('同期买入持有63天: mean %.4f win %.3f'%(np.mean(bh),np.mean(np.array(bh)>0)))
print(cf.groupby('cat').apply(lambda g: pd.Series({'n':len(g),'tp':(g.status=='止盈').mean(),'sl':(g.status=='止损').mean(),'ret':g.ret.mean()})).round(3))
