import numpy as np, pandas as pd, pickle, itertools
from trade import A_GRID,B_GRID,C_GRID
from select_model import FOLDS
from config import *
import sys
def stats(sub):
    """sub: rows for one a. returns dict of arrays over (b,c)."""
    n=len(sub); f=sub[sub.filled]
    if len(f)<30: return None
    R=np.stack(f.ret.values); K=np.stack(f.typ.values)
    return dict(n=n, fill=len(f)/n, mean=R.mean(0), std=R.std(0), win=(R>0).mean(0),
                ptp=(K==1).mean(0), psl=(K==2).mean(0), pto=(K==3).mean(0), nf=len(f))
def table(D):
    rows=[]
    for flt in ['none','a200']:
        DD=D if flt=='none' else D[D.a200]
        for a in A_GRID:
            st=stats(DD[DD.a==a])
            if st is None: continue
            for bi,b in enumerate(B_GRID):
                for ci,c in enumerate(C_GRID):
                    rows.append(dict(flt=flt,a=a,b=b,c=c,fill=st['fill'],mean=st['mean'][bi,ci],std=st['std'][bi,ci],
                        win=st['win'][bi,ci],ptp=st['ptp'][bi,ci],psl=st['psl'][bi,ci],pto=st['pto'][bi,ci],nf=st['nf'],
                        per_dec=st['fill']*st['mean'][bi,ci]))
    X=pd.DataFrame(rows); X['sr']=X['mean']/X['std']; return X
def objective(X): return X.sr.where(X.fill>=0.4,-9)
if __name__=='__main__':
    HOLD=int(sys.argv[1]) if len(sys.argv)>1 else 21
    T=pd.read_pickle(f'trades_{HOLD}.pkl'); P=pickle.load(open('panel.pkl','rb'))['P']
    dev=T[T.end<=CUTOFF]
    wf=[]
    for name,fe,ts,te in FOLDS:
        fit=table(dev[dev.end<=fe]); test=table(dev[(dev.t>=ts)&(dev.end<=te)])
        best=fit.loc[objective(fit).idxmax()]
        k=['flt','a','b','c']
        tr=test.set_index(k).loc[tuple(best[k])]
        bb=P[(P.t>=ts)&(P[f'end_{HOLD}']<=te)][f'ret_{HOLD}']-0.001
        base=bb.mean(); base_sr=bb.mean()/bb.std()
        wf.append(dict(fold=name,**best[k].to_dict(),fit_sr=best.sr,test_sr=tr.sr,test_mean=tr['mean'],test_fill=tr.fill,
                       test_win=tr.win,test_ptp=tr.ptp,test_psl=tr.psl,base_mean=base,base_sr=base_sr))
        top=fit.assign(o=objective(fit)).sort_values('o',ascending=False).head(5)
        print(name,'fit top5:\n',top[['flt','a','b','c','fill','mean','sr','win','ptp','psl']].round(4).to_string(index=False))
    print(pd.DataFrame(wf).round(4).to_string(index=False))
    full=table(dev); full.to_csv(f'trade_grid_dev_{HOLD}.csv',index=False)
    bb=P[P[f'end_{HOLD}']<=CUTOFF][f'ret_{HOLD}']-0.001; print('BASE buy@close hold: mean %.4f sr %.4f'%(bb.mean(),bb.mean()/bb.std()))
    print('\nFULL DEV top10'); print(full.assign(o=objective(full)).sort_values('o',ascending=False).head(10)[['flt','a','b','c','fill','mean','sr','win','ptp','psl','pto']].round(4).to_string(index=False))
