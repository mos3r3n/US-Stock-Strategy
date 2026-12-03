import numpy as np, pandas as pd, pickle
from engine import *
A_GRID=[0.0,0.25,0.5,0.75,1.0]          # entry discount in units of weekly sigma
B_GRID=[0.5,0.75,1.0,1.25,1.5,2.0]      # take-profit in units of monthly sigma
C_GRID=[0.5,0.75,1.0,1.25,1.5,2.0,2.5,3.0]  # stop-loss in units of holding-period sigma
ENTRY_DAYS=5; COST=0.001       # 0.1% round trip

def simulate(fr, symbols, cats, sig='mix3', HOLD=21):
    """Returns a long table: one row per (decision, a) with outcomes for every (b,c)."""
    out=[]
    for s in symbols:
        d=fr[s]; f=features(d); sigma=SIGMAS[sig](f).values
        O,H,L,C=[np.log(d[k].values) for k in 'OHLC']
        a200=(d.C>f.ma200).values
        idx=d.index; pos={t:i for i,t in enumerate(idx)}
        for t in decision_dates(idx):
            if t<DEV_START: continue
            i=pos[t]; sg=sigma[i]
            if not np.isfinite(sg) or i+ENTRY_DAYS+HOLD>=len(idx): continue
            sw, sm = sg*np.sqrt(5), sg*np.sqrt(HOLD)
            for a in A_GRID:
                B=C[i]-a*sw
                win=np.arange(i+1,i+1+ENTRY_DAYS)
                hit=np.where(L[win]<=B)[0]
                if len(hit)==0:
                    out.append((s,cats[s],t,a,False,a200[i],np.nan,None,None,idx[win[-1]])); continue
                fi=win[hit[0]]; fill=min(O[fi],B)
                days=np.arange(fi,fi+HOLD+1)
                lo=(L[days]-fill)/sm; hi=(H[days]-fill)/sm; op=(O[days]-fill)/sm; cl=(C[days[-1]]-fill)/sm
                hi[0]=-np.inf; op[0]=0.0          # fill day: only stop can trigger (conservative)
                res=np.empty((len(B_GRID),len(C_GRID))); typ=np.empty_like(res,dtype=np.int8)
                for ci,c in enumerate(C_GRID):
                    sl=np.where(lo<=-c)[0]; jsl=sl[0] if len(sl) else 10**6
                    for bi,b in enumerate(B_GRID):
                        tp=np.where(hi>=b)[0]; jtp=tp[0] if len(tp) else 10**6
                        if jsl<=jtp and jsl<10**6:   # stop first (ties -> stop)
                            r=min(op[jsl],-c) if jsl>0 else -c; k=2
                        elif jtp<10**6:
                            r=max(op[jtp],b); k=1
                        else: r=cl; k=3
                        res[bi,ci]=r*sm-COST; typ[bi,ci]=k
                out.append((s,cats[s],t,a,True,a200[i],fill-C[i],res,typ,idx[days[-1]]))
    return pd.DataFrame(out,columns=['s','cat','t','a','filled','a200','disc','ret','typ','end'])

if __name__=='__main__':
    from load import load
    D=pickle.load(open('panel.pkl','rb'))
    m,fr,_=load()
    for H in [21,63]:
        T=simulate(fr,D['U'],D['cats'],HOLD=H)
        T.to_pickle(f'trades_{H}.pkl'); print(H,T.shape, T.filled.mean())
