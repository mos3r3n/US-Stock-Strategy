"""v3 retrain (2026-10-28 user request), built ONLY from training data 2015-01 .. 2025-10-24:
 - MU back in as the memory-chip representative (SNDK, WDC, AVGO stay excluded);
 - AAPL and TSM added to the representative stocks. TSM joins the universe (Yahoo daily bars 2014-),
   its category by mean market-residual weekly correlation (training window) -> semis/AI hardware.
   AAPL's category (big tech vs semis/hardware) is chosen by training score like the other steps.
 - then coordinate search, score = mean Sharpe over three training sub-windows (as stage_b):
   semis exits, tech exits, pause rule, ranking, slot size / idle cash.
   User preferences stay fixed: category weights, 30% SPY sleeve, 4 per week, 15 per month, 3 per stock.
Holdout (2025-10-27 ..) is reported for reference only. Writes policy_v3.json, v3_selection.csv, v3_compare.csv."""
import json, copy, itertools, numpy as np, pandas as pd
from load import load
import portfolio as PF
m, fr, _ = load(); last = fr['SPY'].index[-1]
CUR = json.load(open('policy.json')); CUT = pd.Timestamp(CUR['cutoff'])
SUBW = [('2015-2018', pd.Timestamp('2015-01-02'), pd.Timestamp('2018-12-31')), ('2019-2022', pd.Timestamp('2019-01-02'), pd.Timestamp('2022-12-30')),
        ('2023-2025.10', pd.Timestamp('2023-01-03'), CUT)]
TRAIN = ('训练期全段', pd.Timestamp('2015-01-02'), CUT); HOLD = ('封存期(近1年)', pd.Timestamp(CUR['paper_start']), last)
log = []
def run(PR, a, b):
    E, P, O = PF.simulate(fr, a, b, PR=PR, rule=PR['exclude_rule'], select=PR['select'], weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])
    s = PF.stats(E); c = P[P.status != '持仓中'] if len(P) else P
    return dict(**{k: float(v) for k, v in s.items()}, trades=len(P), p_tp=float((c.status == '止盈').mean()) if len(c) else None,
                p_sl=float((c.status == '止损').mean()) if len(c) else None)
def score(PR, step, label):
    r = [run(PR, a, b) for _, a, b in SUBW]; sc = float(np.mean([x['sharpe'] for x in r]))
    log.append(dict(step=step, option=label, score=sc, **{f'sharpe_{n}': x['sharpe'] for (n, _, _), x in zip(SUBW, r)},
                    **{f'cagr_{n}': x['cagr'] for (n, _, _), x in zip(SUBW, r)}, **{f'maxdd_{n}': x['maxdd'] for (n, _, _), x in zip(SUBW, r)}))
    print(step, label, round(sc, 3), flush=True); return sc
def search(PR, step, options):
    best = None
    for label, fn in options:
        X = copy.deepcopy(PR); fn(X); sc = score(X, step, label)
        if best is None or sc > best[0] + 1e-9: best = (sc, label, X)
    print('>>', step, 'chosen', best[1], flush=True); return best[2]

# ---- base: current policy + new names --------------------------------------------------------
B = copy.deepcopy(CUR)
B['universe'] = CUR['universe'] + ['TSM']; B['cats']['TSM'] = 3; B['cn']['TSM'] = '台积电'
B['excluded_names'] = ['SNDK', 'WDC', 'AVGO']
B['picks']['3'] = CUR['picks']['3'] + ['MU', 'TSM']
def aapl_in(c):
    def f(X):
        X['cats']['AAPL'] = c
        for k in ('2', '3'): X['picks'][k] = [s for s in X['picks'][k] if s != 'AAPL']
        X['picks'][str(c)].append('AAPL')
    return f
PR = search(B, '苹果归类', [('苹果归入大型科技（止盈止损较紧）', aapl_in(2)), ('苹果留在半导体与硬件类（聚类结果）', aapl_in(3))])
def ex(cat, tp, sl):
    def f(X): X.setdefault('exit_by_cat', {})[cat] = dict(tp_fixed=tp, sl_fixed=sl, trail=None)
    return f
GRID = list(itertools.product([.06, .08, .10, .12, .15], [.04, .06, .08, .10]))
PR = search(PR, '半导体类止盈止损', [(f'+{tp:.0%}/−{sl:.0%}', ex('3', tp, sl)) for tp, sl in GRID])
PR = search(PR, '科技类止盈止损', [(f'+{tp:.0%}/−{sl:.0%}', ex('2', tp, sl)) for tp, sl in GRID])
def setk(**kw):
    def f(X): X.update(kw)
    return f
PR = search(PR, '暂停规则', [(r, setk(exclude_rule=r)) for r in ['none', 'track52', 'track26']])
PR = search(PR, '选股排序', [(r, setk(select=r)) for r in ['rev', 'mom', 'fewest']])
PR = search(PR, '额度与闲置资金', [(f'额度×{a}·闲置{b:.0%}买SPY', setk(slot_mult=a, spy_frac=b)) for a, b in itertools.product([1.0, 1.5, 2.0], [0.0, 0.5, 1.0])])
PR['version'] = 'v3'; PR['name'] = 'policy-2026-10-v3'
PR['catname']['3'] = '半导体与AI硬件（含台积电·美光·甲骨文·思科）' + ('' if PR['cats']['AAPL'] == 2 else '·苹果')
if PR['cats']['AAPL'] == 2: PR['catname']['2'] = '大型科技与互联网平台（含苹果）'
PR['note'] = ('v3：加入美光（存储代表）、苹果、台积电；闪迪、西部数据、博通仍剔除。只用 2015-01 至 2025-10-24 训练，'
              '按三段训练子区间平均夏普逐项选：苹果归类、半导体类止盈止损、科技类止盈止损、暂停规则、排序、额度与闲置资金。')
PR['trained_on'] = '2015-01-02..2025-10-24'
json.dump(PR, open('policy_v3.json', 'w'), ensure_ascii=False, indent=1)
pd.DataFrame(log).to_csv('v3_selection.csv', index=False)
cmp = []
for lab, X in [('现行策略', CUR), ('v3 新训练', PR)]:
    for n, a, b in [TRAIN] + SUBW + [HOLD]: cmp.append(dict(variant=lab, window=n, **run(X, a, b)))
for n, a, b in [TRAIN] + SUBW + [HOLD]:
    cmp.append(dict(variant='标普500', window=n, **{k: float(v) for k, v in PF.stats(PF.bench(fr, a, b, kind='SPY')).items()}))
C = pd.DataFrame(cmp); C.to_csv('v3_compare.csv', index=False)
print(C[['variant', 'window', 'cagr', 'sharpe', 'maxdd', 'vol', 'trades', 'p_tp', 'p_sl']].round(3).to_string(index=False))
print('v3 picks', PR['picks']); print('exits', PR['exit_by_cat'], PR['tp_fixed'], PR['sl_fixed'])
print({k: PR[k] for k in ['exclude_rule', 'select', 'slot_mult', 'spy_frac']})
