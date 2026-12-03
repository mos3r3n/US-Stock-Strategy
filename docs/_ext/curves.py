"""交互收益曲线的数据：每个策略的每日净值（两种起点：2015-01-02 起连续模拟；v3 模拟盘起点 2025-10-27 起
重新用 9 万美元模拟，与模拟盘一致），以及 SPY、QQQ 买入持有。

策略列表取自 configs/experiments/compare_current.yaml 的 compare（id、label、policy、set），
所以新增一个对照策略只需改那份 YAML。结果按“策略文件 + 行情文件 + 核心代码”的指纹缓存在
docs/_generated/curves_cache.json，数据没变时不重算（首次约 30 秒）。"""
import hashlib, json, os, sys
DOCS = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(DOCS)
CFG = os.path.join(ROOT, 'configs', 'experiments', 'compare_current.yaml')
CACHE = os.path.join(DOCS, '_generated', 'curves_cache.json')
START = '2015-01-02'
COLORS = {'v3': '#4e79a7', 'v4A': '#f28e2b', 'v4C': '#59a14f', 'v4R': '#b07aa1', 'v4L': '#e15759', 'SPY': '#8c8c8c', 'QQQ': '#76b7b2', 'B70': '#9c755f', 'v3M': '#a0cbe8', 'v4CM': '#8cd17d'}

def _fingerprint(items):
    h = hashlib.sha256(b'curves-v3')   # 改数据格式时换这个标记
    for p in [os.path.join(ROOT, 'data', 'us_prices.json.gz')]:
        st = os.stat(p); h.update(f'{p}{st.st_size}{st.st_mtime_ns}'.encode())
    for f in ['portfolio.py', 'live.py', 'engine.py', 'load.py']:
        h.update(open(os.path.join(ROOT, f), 'rb').read())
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
    from load import load
    import portfolio as PF
    _, fr, _ = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))
    end = fr['SPY'].index[-1]
    v3 = json.load(open(os.path.join(ROOT, S[0]['policy'])))
    v4s = [json.load(open(os.path.join(ROOT, s['policy']))).get('paper_start') for s in S[1:]]
    labels = {s['id']: s['label'] for s in S}; labels.update(SPY='标普500（SPY）', QQQ='纳指100（QQQ）', B70='70% QQQ + 30% 国库券')
    import metrics as MX

    def run(a):
        """每个策略从日期 a 起用 9 万美元模拟到最新一天，外加 SPY、QQQ 买入持有。"""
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
        series['B70'] = MX.blend(fr, idx, 0.7)          # 与策略市场暴露相近的被动组合（每日再平衡）
        rf = MX.rf_daily(fr, idx)                        # 每日无风险收益，用于扣无风险利率的夏普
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
