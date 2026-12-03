"""Data for the interactive return chart: daily equity of each policy for two starting points (continuous from
2015-01-02, and a fresh USD 90k from v3's paper start 2025-10-27, which matches the paper portfolios), plus SPY and QQQ
buy-and-hold and a 70% QQQ + 30% T-bill blend.

The policies come from `compare` in configs/experiments/compare_current.yaml (id, label, policy, set), so adding a line
there adds a line to the chart. Results are cached in docs/_generated/curves_cache.json under a fingerprint of the
policies, the price file and the core code; nothing is recomputed while those are unchanged (first build ~30 s)."""
import hashlib, json, os, sys
DOCS = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(DOCS)
CFG = os.path.join(ROOT, 'configs', 'experiments', 'compare_current.yaml')
CACHE = os.path.join(DOCS, '_generated', 'curves_cache.json')
START = '2015-01-02'
LABEL_EN = {'v3': 'v3 (in use)', 'v4': 'v4 (candidate)', 'SPY': 'S&P 500 (SPY)', 'QQQ': 'Nasdaq-100 (QQQ)', 'B70': '70% QQQ + 30% T-bills'}   # English site labels
COLORS = {'v3': '#4e79a7', 'v4': '#59a14f', 'SPY': '#8c8c8c', 'QQQ': '#76b7b2', 'B70': '#9c755f'}

def _fingerprint(items):
    h = hashlib.sha256(b'curves-v4')   # bump this tag when the cached data format changes
    for p in [os.path.join(ROOT, 'data', 'us_prices.json.gz')]:
        st = os.stat(p); h.update(f'{p}{st.st_size}{st.st_mtime_ns}'.encode())
    for f in ['portfolio.py', 'execution.py', 'signals.py', 'data.py', 'pit.py', 'rules.py']:
        h.update(open(os.path.join(ROOT, 'usstrat', f), 'rb').read())
    h.update(json.dumps(items, sort_keys=True, ensure_ascii=False, default=str).encode())
    return h.hexdigest()

def strategies():
    sys.path.insert(0, ROOT)
    from trainer import config as CF, params as PM
    cfg = CF.load_config(CFG); out = []
    for c in cfg.get('compare', []):
        P = PM.with_defaults(json.load(open(os.path.join(ROOT, c['policy']))), cfg.get('defaults'))
        P = PM.derive(PM.apply(P, c.get('set')), cfg.get('search', {}).get('derive'))
        out.append(dict(id=c.get('id') or c['label'], label=c['label'], policy=c['policy'], P=P))
    return out

def build():
    sys.path.insert(0, ROOT)
    S = strategies()
    fp = _fingerprint([(s['id'], s['P']) for s in S])
    if os.path.exists(CACHE):
        c = json.load(open(CACHE))
        if c.get('fingerprint') == fp: return c
    import pandas as pd
    from usstrat.data import load
    from usstrat import portfolio as PF
    _, fr, _ = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))
    end = fr['SPY'].index[-1]
    v3 = json.load(open(os.path.join(ROOT, S[0]['policy'])))
    v4s = [json.load(open(os.path.join(ROOT, s['policy']))).get('paper_start') for s in S[1:]]
    from labels import zh
    labels = {s['id']: zh(s['label']) for s in S}; labels.update(SPY='标普500（SPY）', QQQ='纳指100（QQQ）', B70='70% QQQ + 30% 国库券')
    from usstrat import metrics as MX

    def run(a):
        """Simulate every policy from date a with USD 90k to the latest day, plus SPY and QQQ buy-and-hold."""
        series = {}
        for s in S:
            cap = float(s['P'].get('capital', 90000))
            E, _, _ = PF.simulate(fr, pd.Timestamp(a), end, capital=cap, PR=s['P'], rule=s['P']['exclude_rule'], select=s['P']['select'],
                                  weekly_k=s['P']['weekly_k'], monthly_max=s['P']['monthly_max'])
            series[s['id']] = E.equity / cap
            print(f"[curves] {a} {s['id']} 完成", flush=True)
        idx = series[S[0]['id']].index
        for b in ('SPY', 'QQQ'):
            c = fr[b].C.reindex(idx).ffill(); series[b] = c / c.iloc[0]
        series['B70'] = MX.blend(fr, idx, 0.7)          # passive mix with a similar market exposure (rebalanced daily)
        rf = MX.rf_daily(fr, idx)                        # daily risk-free return, for the excess-return Sharpe
        return dict(start=a, dates=[d.strftime('%Y-%m-%d') for d in idx], rf=[round(float(x), 7) for x in rf.values],
                    series={k: [round(float(x), 5) for x in v.values] for k, v in series.items()})

    out = dict(fingerprint=fp, order=[s['id'] for s in S] + ['SPY', 'QQQ', 'B70'], labels=labels,
               colors={k: COLORS.get(k, '#999') for k in labels},
               default=[S[0]['id']] + [s['id'] for s in S[1:3]] + ['SPY'],
               research=[s['id'] for s in S if '研究' in s['label']],
               marks=dict(cutoff=v3['cutoff'], paper_start=v3['paper_start'], v4_start=max([x for x in v4s if x], default=None)),
               bases=dict(full=run(START), paper=run(v3['paper_start'])))
    os.makedirs(os.path.dirname(CACHE), exist_ok=True); json.dump(out, open(CACHE, 'w'), ensure_ascii=False)
    return out
