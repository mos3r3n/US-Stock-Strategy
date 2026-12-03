"""时点代表股（2026-12-03，回应外部评估：point-in-time 股票池）。只读行情和 policy 文件，生成每年的代表股名单与策略文件。
用法（项目根目录）：python3 research/2026-12-03_pit/pit_universe.py
每年第一个交易日 D，只用 D 之前的数据：
  可选股票：行情文件里已上市满 1 年的个股（即今天的市值前 100 加台积电；类别沿用 policy.json 的 cats）。
  时点市值 ≈ 今天市值 × D 前一日收盘价 ÷ 今天收盘价（假设股本不变，回购多的公司早年会被低估）。
  规则 M：每类按时点市值取前 N 只。
  规则 S：原 v2b/v3 打分法的时点版——0.5 × 与同类股票的周收益相关性（剔除大盘、过去 3 年）+ 0.5 × 过去 1 年成交额中位数，
          各取类内百分位；先保证行业不重复，再按分数补足。原打分里的“区间模型校准误差”需要整套模型重拟合，这里省略。
  N 与 v3 相同（医药 3、科技 6、半导体 6、防御 3、周期 3），不剔除任何股票、不做人工增删。
输出：schedule_M.json、schedule_S.json（每年名单），policy_v3_pitM.json 等 4 个策略文件（v3 / v4C × M / S）。"""
import os, sys, json, copy
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = HERE
while not os.path.exists(os.path.join(ROOT, 'policy.json')): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from load import load
meta, fr, _ = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))
V3 = json.load(open(os.path.join(ROOT, 'policy.json'))); V4C = json.load(open(os.path.join(ROOT, 'policy_v4c.json')))
CATS = {s: str(c) for s, c in V3['cats'].items()}
NPER = {c: len(pk) for c, pk in V3['picks'].items()}
spy = fr['SPY']
years = range(2015, int(str(spy.index[-1].year)) + 1)

def day0(y):
    idx = spy.index[spy.index >= f'{y}-01-01']; return idx[0]

def snapshot(D):
    rows = []
    for s, c in CATS.items():
        if s not in fr: continue
        d = fr[s].loc[:D - pd.Timedelta(days=1)]
        if len(d) < 252: continue
        mc = float(meta.loc[s, 'mcap']) * float(d.Craw.iloc[-1]) / float(fr[s].Craw.iloc[-1]) / 1e9
        dv = float((d.Craw * d.V).iloc[-252:].median()) / 1e9
        rows.append(dict(s=s, cat=c, mcap=mc, dollarvol=dv, industry=meta.loc[s, 'industry'], sector=meta.loc[s, 'sector']))
    T = pd.DataFrame(rows).sort_values('mcap', ascending=False)
    T = T.head(100)                                   # 时点市值前 100
    # centrality: trailing 3y weekly market-residual returns, correlation with own category's mean
    W = np.log(pd.DataFrame({s: fr[s].C for s in list(T.s) + ['SPY']}).loc[D - pd.Timedelta(days=3 * 365):D - pd.Timedelta(days=1)].resample('W-FRI').last()).diff().iloc[1:]
    m = W.pop('SPY'); R = {}
    for s in T.s:
        x = W[s]; ok = x.notna() & m.notna()
        b = np.cov(x[ok], m[ok])[0, 1] / m[ok].var() if ok.sum() > 20 else 1.0
        R[s] = x - b * m
    R = pd.DataFrame(R)
    T['central'] = [R[s].corr(R[[x for x in T[T.cat == c].s if x != s]].mean(axis=1)) if R[s].notna().sum() > 30 else np.nan for s, c in zip(T.s, T.cat)]
    return T

def pick(T, rule):
    out = {}
    for c, n in NPER.items():
        g = T[T.cat == c].copy()
        if rule == 'M':
            out[c] = list(g.sort_values('mcap', ascending=False).s.head(n)); continue
        g['score'] = 0.5 * g.central.rank(pct=True).fillna(0) + 0.5 * g.dollarvol.rank(pct=True)
        g = g.sort_values('score', ascending=False); chosen = []
        for key in ['industry', None]:
            for _, r in g.iterrows():
                if len(chosen) == n or r.s in chosen: continue
                if key and r[key] in set(g.set_index('s').loc[chosen, key]): continue
                chosen.append(r.s)
        out[c] = chosen
    return out

sched = {'M': [], 'S': []}
for y in years:
    D = day0(y); T = snapshot(D)
    for r in sched: sched[r].append(dict(**{'from': str(D.date())}, picks=pick(T, r)))
    print(y, 'M:', {c: ','.join(v) for c, v in sched['M'][-1]['picks'].items() if c in ('2', '3', '5')})
    print(y, 'S:', {c: ','.join(v) for c, v in sched['S'][-1]['picks'].items() if c in ('2', '3', '5')})
for r, S in sched.items():
    json.dump(S, open(os.path.join(HERE, f'schedule_{r}.json'), 'w'), ensure_ascii=False, indent=1)
    for base, P in [('v3', V3), ('v4c', V4C)]:
        Q = copy.deepcopy(P); Q['picks_schedule'] = S; Q['excluded_names'] = []
        Q.update(name=f'policy-{base}-pit{r}', version=f'{base}-pit{r}', note=f'{base} 的全部规则不变，代表股改为每年按时点规则 {r} 重选（research/2026-12-03_pit）。研究用。')
        json.dump(Q, open(os.path.join(HERE, f'policy_{base}_pit{r}.json'), 'w'), ensure_ascii=False, indent=1)
# how often the fixed v3 names are in the dynamic list
fixed = set(s for c in ('2', '3', '5') for s in V3['picks'][c])
for r, S in sched.items():
    share = [len(fixed & set(s for c in ('2', '3', '5') for s in e['picks'][c])) / len(fixed) for e in S]
    print(f'规则 {r}：交易类别里与 v3 固定名单重合的比例，按年：', ' '.join(f'{x:.0%}' for x in share))
