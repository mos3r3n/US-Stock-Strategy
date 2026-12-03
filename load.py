import gzip, json, numpy as np, pandas as pd
def load(path=None):
    """Read data/us_prices.json.gz -> (meta, {symbol: DataFrame O H L C V Craw}, fetched). O/H/L/C are split- and dividend-adjusted; Craw is the raw close."""
    import os
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','us_prices.json.gz')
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
