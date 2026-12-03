import pickle
from engine import *
from load import load
from select_model import FOLDS, qtable, TAUS
D=pickle.load(open('panel.pkl','rb')); P=D['P']; cats=D['cats']; U=D['U']
m,fr,_=load()
import json as _j
SIG=_j.load(open('model_choice.json'))['sig']
# 1) per-stock walk-forward calibration error of chosen model
err={}
for H in HORIZONS.values():
    for name,fe,ts,te in FOLDS:
        fit=P[(P[f'end_{H}']<=fe)&P[SIG].notna()]
        tab=qtable(fit,SIG,H,None)[0]
        test=P[(P.t>=ts)&(P[f'end_{H}']<=te)&P[SIG].notna()]
        sc=test[SIG]*np.sqrt(H)
        for s,g in test.groupby('s'):
            yu=g[f'zmax_{H}']; yd=-g[f'zmin_{H}']; s_=sc[g.index]
            e=0
            for i,tau in enumerate(TAUS):
                e+=abs((yu<=tab[0][i]*s_[g.index]).mean()-tau)+abs((yd<=tab[1][i]*s_[g.index]).mean()-tau)
            err.setdefault(s,[]).append(e/6)
err={s:np.mean(v) for s,v in err.items()}
# 2) centrality & liquidity (dev window only)
C=pd.DataFrame({s:fr[s].C for s in U}).loc[DEV_START:CUTOFF]
W=np.log(C.resample('W-FRI').last()).diff().iloc[1:]
DV=pd.DataFrame({s:(fr[s].Craw*fr[s].V) for s in U}).loc[DEV_START:CUTOFF].median()
rows=[]
for s in U:
    mem=[x for x in U if cats[x]==cats[s] and x!=s]
    cen=W[s].corr(W[mem].mean(axis=1))
    nobs=fr[s].loc[:CUTOFF].shape[0]
    rows.append(dict(s=s,cat=cats[s],central=cen,dollarvol=DV[s]/1e9,calib_err=err.get(s,np.nan),
                     full_hist=fr[s].index[0]<=pd.Timestamp('2014-12-31'),
                     sector=m.loc[s,'sector'],industry=m.loc[s,'industry'],name=m.loc[s,'name']))
T=pd.DataFrame(rows)
T['score']=0.0
for c,g in T.groupby('cat'):
    r=0.5*g.central.rank(pct=True)+0.25*g.dollarvol.rank(pct=True)+0.25*(-g.calib_err).rank(pct=True)
    T.loc[g.index,'score']=r
T.loc[~T.full_hist,'score']=-1
picks={}
for c,g in T.sort_values('score',ascending=False).groupby('cat',sort=False):
    g=g[g.score>=0]; chosen=[]
    for rule in ['sector','industry',None]:
        for _,r in g.iterrows():
            if len(chosen)==3 or r.s in chosen: continue
            if rule and r[rule] in set(T.set_index('s').loc[chosen,rule]) : continue
            chosen.append(r.s)
    picks[c]=chosen
T.to_csv('rep_scores.csv',index=False)
pickle.dump(picks,open('picks.pkl','wb'))
if __name__=='__main__':
    for c in sorted(picks):
        g=T[T.cat==c].sort_values('score',ascending=False)
        print(f'\n== cat {c}: picks {picks[c]}'); print(g.head(8)[['s','sector','industry','central','dollarvol','calib_err','score']].round(3).to_string(index=False))
