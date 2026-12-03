"""Price data: read the Yahoo price file, derive cash dividends and as-traded (split-adjusted) prices."""
import gzip, json, numpy as np, pandas as pd
from .paths import PRICES
def load(path=None):
    """Read data/us_prices.json.gz -> (meta, {symbol: DataFrame O H L C V Craw}, fetched). O/H/L/C are split- and dividend-adjusted; Craw is the raw close."""
    path = path or PRICES
    p = json.load(gzip.open(path))
    meta = pd.DataFrame(p['meta']).set_index('s')
    fr = {}
    for s, d in p['data'].items():
        idx = pd.to_datetime(d['t'], unit='s').normalize()
        df = pd.DataFrame({k: d[k] for k in ['o','h','l','c','a','v']}, index=idx, dtype=float)
        df = df[~df.index.duplicated(keep='last')].dropna(subset=['c'])
        f = df['a']/df['c']           # adjustment factor
        out = pd.DataFrame({'O':df.o*f,'H':df.h*f,'L':df.l*f,'C':df.a,'V':df.v,'Craw':df.c})
        fr[s] = out
    return meta, fr, p['fetched']

def dividends(d):
    """Cash dividends per share on their ex-dates, implied by the adjustment factor C / Craw of one load() frame.

    A cash dividend D on day t raises the factor: f[t-1] / f[t] = 1 - D / Craw[t-1]. Yahoo's adjusted close carries small
    rounding noise (large for some ADRs such as TSM), which moves the factor both ways; real dividends only move it up.
    So an event needs a rise larger than 5x the 99th percentile of that stock's downward moves (at least 0.002%)."""
    f = d.C / d.Craw; ch = f / f.shift(1) - 1
    noise = float((-ch[ch < 0]).quantile(0.99)) if (ch < 0).any() else 0.0
    thr = max(2e-5, 5 * noise)
    dv = d.Craw.shift(1) * (1 - f.shift(1) / f)
    return dv[ch > thr]


def as_traded(d):
    """Split-adjusted OHLC as traded (no dividend adjustment) for one load() frame: O H L C."""
    f = d.C / d.Craw
    return pd.DataFrame({'O': d.O / f, 'H': d.H / f, 'L': d.L / f, 'C': d.Craw}, index=d.index)
