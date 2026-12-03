"""Volatility features and estimators (SIGMAS), weekly decision dates, and helpers used to fit the range model."""
import numpy as np, pandas as pd
from .config import *

QS = [0.05,0.10,0.25,0.50,0.75,0.90,0.95]

def features(d, vix=None):
    """Volatility features at each day t using only data up to t."""
    r = np.log(d.C).diff()
    f = pd.DataFrame(index=d.index)
    f['r']=r
    for lam,name in [(0.94,'ew94'),(0.97,'ew97')]:
        f[name]=np.sqrt((r**2).ewm(alpha=1-lam, adjust=False, min_periods=20).mean())
    for n in [21,63,252]:
        f[f'v{n}']=r.rolling(n, min_periods=int(n*0.8)).std()
    # Garman-Klass daily variance
    lo=np.log(d.O/d.C.shift()); hl=np.log(d.H/d.L); co=np.log(d.C/d.O)
    gk = lo**2 + 0.5*hl**2 - (2*np.log(2)-1)*co**2
    f['gk21']=np.sqrt(gk.rolling(21,min_periods=15).mean())
    f['ma50']=d.C.rolling(50).mean(); f['ma200']=d.C.rolling(200).mean()
    f['mom']=np.log(d.C/d.C.shift(63))
    return f

SIGMAS = {
 'v63':   lambda f: f.v63,
 'ew94':  lambda f: f.ew94,
 'ew+252':lambda f: 0.5*f.ew94+0.5*f.v252,
 'mix3':  lambda f: (f.ew94+f.v63+f.v252)/3,
 'gk+252':lambda f: 0.5*f.gk21+0.5*f.v252,
}

def forward(d, H):
    """max High and min Low over days t+1..t+H, and close at t+H."""
    h = d.H[::-1].rolling(H, min_periods=H).max()[::-1].shift(-1)
    l = d.L[::-1].rolling(H, min_periods=H).min()[::-1].shift(-1)
    c = d.C.shift(-H)
    end = pd.Series(d.index, index=d.index).shift(-H)
    return h, l, c, end

def decision_dates(idx):
    s = pd.Series(idx, index=idx)
    return pd.DatetimeIndex(s.groupby(s.dt.to_period('W-FRI')).max().values)

def build_panel(fr, symbols, cats):
    rows=[]
    for s in symbols:
        d=fr[s]; f=features(d)
        dd=decision_dates(d.index); dd=dd[dd>=DEV_START]
        base=pd.DataFrame({'P0':d.C, **{k:fn(f) for k,fn in SIGMAS.items()},
                           'trend': (d.C>f.ma50).astype(int), 'above200':(d.C>f.ma200).astype(int)}, index=d.index)
        for hn,H in HORIZONS.items():
            h,l,c,end=forward(d,H)
            base[f'zmax_{H}']=np.log(h/d.C); base[f'zmin_{H}']=np.log(l/d.C)
            base[f'ret_{H}']=np.log(c/d.C); base[f'end_{H}']=end
        b=base.loc[dd].copy(); b['s']=s; b['cat']=cats[s]; b['t']=b.index
        rows.append(b)
    return pd.concat(rows, ignore_index=True)

def norm_excursions(P, sig, H):
    sc = P[sig]*np.sqrt(H)
    return P[f'zmax_{H}']/sc, -P[f'zmin_{H}']/sc   # up >=0, down >=0 (positive = depth)

def pinball(y, q, tau):
    e=y-q; return np.mean(np.maximum(tau*e,(tau-1)*e))


def sigma_at(d, key=None):
    """Daily volatility series of one stock with estimator `key` (default: the frozen policy's sigma_key)."""
    from .policy import DEFAULT
    return SIGMAS[key or DEFAULT.get('sigma_key', 'mix3')](features(d))
