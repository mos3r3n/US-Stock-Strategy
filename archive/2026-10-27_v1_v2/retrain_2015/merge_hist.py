"""Prepend older history (us_prices_2014_2020.json.gz) to data/us_prices.json.gz.
Raw OHLC/volume are kept as downloaded; the old adjusted close is rescaled so it joins the
current adjusted series at the first common date. usage: python3 merge_hist.py <hist.json.gz> <base.json.gz> <out.json.gz>"""
import gzip, json, sys, datetime as dt
H = json.load(gzip.open(sys.argv[1])); B = json.load(gzip.open(sys.argv[2]))
day = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).date()
K = ['o', 'h', 'l', 'c', 'v', 'a']; rep = {}
for s, b in B['data'].items():
    h = H['data'].get(s)
    if not h or not h['t'] or not b['t']: rep[s] = 0; continue
    first = day(b['t'][0]); hd = {day(t): j for j, t in enumerate(h['t'])}
    common = [d for d in sorted(hd) if d >= first]
    ratio = 1.0
    if common:
        j = hd[common[0]]; i = [day(t) for t in b['t']].index(common[0]) if common[0] in {day(t) for t in b['t']} else None
        if i is not None and h['a'][j] and b['a'][i]: ratio = b['a'][i] / h['a'][j]
    keep = [j for j, t in enumerate(h['t']) if day(t) < first and h['c'][j] is not None]
    for k in K:
        old = [h[k][j] for j in keep]
        if k == 'a': old = [None if v is None else round(v * ratio, 4) for v in old]
        b[k] = old + b[k]
    b['t'] = [h['t'][j] for j in keep] + b['t']
    rep[s] = len(keep)
B['history_from'] = '2014-01-02'
json.dump(B, gzip.open(sys.argv[3], 'wt'))
print('prepended rows:', sum(rep.values()), 'symbols with history:', sum(v > 0 for v in rep.values()))
print({s: n for s, n in rep.items() if n < 1500})
