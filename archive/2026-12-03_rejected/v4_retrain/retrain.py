"""v4 重新训练（2026-12-03 用户要求）—— 只用训练期 2015-01-02 至 2025-10-24 的数据。
在 v3-QQQ 基础上加入单股上限 cap_single 与每类每周只数 per_cat，然后逐项坐标搜索（与 v3_study.py 同一方法）：
单股上限 → 每类只数 → 单笔额度与闲置资金 → 科技/半导体/其余三类的止盈止损 → 暂停规则 → 排序 → 再检查一次单股上限与额度。
评分 = 三段训练子区间（2015–18、2019–22、2023–2025.10）夏普的平均。股票池、类别权重、30% QQQ 长期仓、每股最多 3 批、持有 63 天不变。
封存期（2025-10-27 起）只作参考，不参与挑选。输出 policy_v4r.json、selection.csv、compare.csv。
用法（在 us_strategy 目录）：python3 research/2026-12-03_v4_retrain/retrain.py"""
import os, sys, json, copy, time, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = HERE
while not os.path.exists(os.path.join(ROOT, 'policy.json')): ROOT = os.path.dirname(ROOT)   # project root, wherever this folder sits
sys.path.insert(0, ROOT)
from load import load
import portfolio as PF
m, fr, _ = load(os.path.join(ROOT, 'data', 'us_prices.json.gz')); last = fr['SPY'].index[-1]
CUR = json.load(open(os.path.join(ROOT, 'policy.json'))); CUT = pd.Timestamp(CUR['cutoff'])
SUBW = [('2015-18', '2015-01-02', '2018-12-31'), ('2019-22', '2019-01-02', '2022-12-30'), ('2023-25.10', '2023-01-03', str(CUT.date()))]
WIN = SUBW + [('训练全段', '2015-01-02', str(CUT.date())), ('封存期(参考)', CUR['paper_start'], str(last.date()))]
log = []; t0 = time.time()

def run(PR, a, b):
    E, P, O = PF.simulate(fr, pd.Timestamp(a), pd.Timestamp(b), capital=90000.0, PR=PR, rule=PR['exclude_rule'], select=PR['select'], weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])
    s = PF.stats(E); mw = 0.0
    if len(P):
        Q = P.copy(); Q['fd'] = pd.to_datetime(Q.fill_date); Q['ed'] = pd.to_datetime(Q.exit_date)
        for d in E.index[::5]:
            o = Q[(Q.fd <= d) & (Q.ed.isna() | (Q.ed > d))]
            if len(o): mw = max(mw, max((g.shares * fr[x].C.asof(d)).sum() for x, g in o.groupby('s')) / E.equity.asof(d))
    return dict(cagr=s['cagr'], vol=s['vol'], maxdd=s['maxdd'], sharpe=s['sharpe'], util=s['util'], trades=len(P), max_single=mw)

def score(PR, step, label):
    r = [run(PR, a, b) for _, a, b in SUBW]; sc = float(np.mean([x['sharpe'] for x in r]))
    log.append(dict(step=step, option=label, score=sc, min_sharpe=min(x['sharpe'] for x in r), worst_dd=min(x['maxdd'] for x in r),
                    max_single=max(x['max_single'] for x in r), **{f'sharpe_{n}': x['sharpe'] for (n, _, _), x in zip(SUBW, r)}))
    print(f"{time.time()-t0:5.0f}s {step} | {label} | 平均夏普 {sc:.3f} 最差回撤 {log[-1]['worst_dd']:.1%} 单股最高 {log[-1]['max_single']:.0%}", flush=True); return sc

def search(PR, step, options):
    best = None
    for label, fn in options:
        X = copy.deepcopy(PR); fn(X); sc = score(X, step, label)
        if best is None or sc > best[0] + 1e-9: best = (sc, label, X)
    print('>>', step, '选中', best[1], flush=True); return best[2]

def set_cap(c):
    def f(X): X['cap_single'] = c
    return f
def set_percat(k):
    def f(X): X['per_cat'] = k; X['weekly_k'] = 4 * k; X['monthly_max'] = 15 * k
    return f
def set_slot(sm, sf):
    def f(X): X['slot_mult'] = sm; X['spy_frac'] = sf
    return f
def set_exit(cat, tp, sl):
    def f(X):
        if cat == 'other': X['tp_fixed'] = tp; X['sl_fixed'] = sl
        else: X.setdefault('exit_by_cat', {}).setdefault(cat, {'trail': None}); X['exit_by_cat'][cat].update(tp_fixed=tp, sl_fixed=sl)
    return f
def setk(k, v):
    def f(X): X[k] = v
    return f

B = copy.deepcopy(CUR); B['cap_single'] = None; B['per_cat'] = 1
CAPS = [None, 0.25, 0.20, 0.15, 0.12, 0.10]
B = search(B, '1 单股上限', [(f'{c:.0%}' if c else '无', set_cap(c)) for c in CAPS])
B = search(B, '2 每类每周只数', [(f'{k} 只', set_percat(k)) for k in [1, 2, 3]])
B = search(B, '3 单笔额度与闲置资金', [(f'额度×{sm}·闲置{sf:.0%}买QQQ', set_slot(sm, sf)) for sm in [1.5, 2.0, 3.0, 4.0] for sf in [0.0, 0.5, 1.0]])
B = search(B, '4 科技类止盈止损', [(f'+{tp:.0%}/−{sl:.0%}', set_exit('2', tp, sl)) for tp in [0.06, 0.08, 0.10, 0.12] for sl in [0.04, 0.06, 0.08]])
B = search(B, '5 半导体类止盈止损', [(f'+{tp:.0%}/−{sl:.0%}', set_exit('3', tp, sl)) for tp in [0.08, 0.10, 0.12, 0.15] for sl in [0.04, 0.06, 0.08]])
B = search(B, '6 其余类止盈止损', [(f'+{tp:.0%}/−{sl:.0%}', set_exit('other', tp, sl)) for tp in [0.08, 0.10, 0.12] for sl in [0.06, 0.08, 0.10]])
B = search(B, '7 暂停规则', [(r, setk('exclude_rule', r)) for r in ['none', 'track52', 'track26', 'mom6', 'rel12']])
B = search(B, '8 排序', [(s, setk('select', s)) for s in ['rev', 'mom', 'fewest']])
B = search(B, '9 再查单股上限', [(f'{c:.0%}' if c else '无', set_cap(c)) for c in CAPS])
B = search(B, '10 再查额度与闲置资金', [(f'额度×{sm}·闲置{sf:.0%}买QQQ', set_slot(sm, sf)) for sm in [1.5, 2.0, 3.0, 4.0] for sf in [0.0, 0.5, 1.0]])

B.update(name='policy-v4r-2026-12-03', version='v4R-retrain', trained_on=f"2015-01-02..{CUT.date()}",
         note='v4R：在 v3-QQQ 上加入单股上限与每类每周只数后，用训练期三段平均夏普逐项重选额度、闲置资金、三类止盈止损、暂停规则与排序（research/2026-12-03_v4_retrain/retrain.py）。封存期未参与挑选。研究版本，未启用。')
json.dump(B, open(os.path.join(HERE, 'policy_v4r.json'), 'w'), ensure_ascii=False, indent=1)
pd.DataFrame(log).to_csv(os.path.join(HERE, 'selection.csv'), index=False, encoding='utf-8-sig')

A = copy.deepcopy(CUR); A['cap_single'] = 0.15
Cc = copy.deepcopy(CUR); Cc.update(cap_single=0.10, per_cat=2, slot_mult=3.0, weekly_k=8, monthly_max=30)
rows = []
for name, PR in [('v3 现行', CUR), ('A 单股≤15%', A), ('C 单股≤10%·每类2只·×3', Cc), ('v4R 重新训练', B)]:
    for w, a, b in WIN:
        rows.append(dict(variant=name, window=w, **run(PR, a, b)))
R = pd.DataFrame(rows); R.to_csv(os.path.join(HERE, 'compare.csv'), index=False, encoding='utf-8-sig')
pd.set_option('display.width', 200)
print(R.pivot(index='variant', columns='window', values='sharpe').round(2).to_string())
print(R[R.window.isin(['训练全段', '封存期(参考)'])].round(3).to_string(index=False))
keys = ['cap_single', 'per_cat', 'weekly_k', 'monthly_max', 'slot_mult', 'spy_frac', 'exclude_rule', 'select', 'tp_fixed', 'sl_fixed']
print('v4R', {k: B.get(k) for k in keys}, B['exit_by_cat'])
print(f'用时 {time.time()-t0:.0f} 秒')
