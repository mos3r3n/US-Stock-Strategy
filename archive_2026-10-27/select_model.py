import pickle, itertools
from engine import *
D=pickle.load(open('panel.pkl','rb')); P=D['P']
FOLDS=[('2023',pd.Timestamp('2022-12-31'),pd.Timestamp('2023-01-01'),pd.Timestamp('2023-12-31')),
       ('2024',pd.Timestamp('2023-12-31'),pd.Timestamp('2024-01-01'),pd.Timestamp('2024-12-31')),
       ('2025-26.4',pd.Timestamp('2024-12-31'),pd.Timestamp('2025-01-01'),CUTOFF)]
TAUS=[0.1,0.5,0.9]
def qtable(fit, sig, H, by):
    up,dn=norm_excursions(fit,sig,H)
    g = fit[by] if by else pd.Series(0,index=fit.index)
    out={}
    for k in g.unique():
        mk=(g==k)&up.notna()&dn.notna()
        out[k]=(np.quantile(up[mk],TAUS), np.quantile(dn[mk],TAUS))
    return out
def evaluate(test, tab, sig, H, by):
    g = test[by] if by else pd.Series(0,index=test.index)
    sc=test[sig]*np.sqrt(H); yu=test[f'zmax_{H}']; yd=-test[f'zmin_{H}']
    L=0; cov=[]
    for i,tau in enumerate(TAUS):
        qu=np.array([tab[k][0][i] for k in g])*sc; qd=np.array([tab[k][1][i] for k in g])*sc
        L+=pinball(yu,qu,tau)+pinball(yd,qd,tau)
        cov.append(((yu<=qu).mean()+(yd<=qd).mean())/2)
    return L, cov
def main():
  res=[]
  for sig,by in itertools.product(SIGMAS, [None,'cat','trend','s']):
      for H in HORIZONS.values():
          for name,fe,ts,te in FOLDS:
              fit=P[(P[f'end_{H}']<=fe)&P[sig].notna()]
              test=P[(P.t>=ts)&(P[f'end_{H}']<=te)&P[sig].notna()]
              if by=='s': test=test[test.s.isin(fit.s.unique())]
              tab=qtable(fit,sig,H,by); L,cov=evaluate(test,tab,sig,H,by)
              res.append((sig,by or 'global',H,name,L*1000,*cov))
  R=pd.DataFrame(res,columns=['sig','by','H','fold','loss','c10','c50','c90'])
  R.to_csv('model_selection.csv',index=False)
  S=R.groupby(['sig','by','H']).loss.mean().unstack('H')
  S['rank']=S.rank().mean(axis=1)
  print(S.sort_values('rank').round(3).to_string())

if __name__=='__main__': main()
