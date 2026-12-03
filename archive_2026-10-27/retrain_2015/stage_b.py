"""Retrain step 3: portfolio rules chosen on the training window only, then v2b, then comparison.
Selection score = mean Sharpe over three training sub-windows (2015-18, 2019-22, 2023-2025.10),
coordinate search starting from the current settings. User preferences (category weights, 30% SPY,
9万 cap, 4/week, 15/month) are kept fixed."""
import json, copy, itertools, numpy as np, pandas as pd
from config import *; from load import load
import portfolio as PF, live
m, fr, _ = load(); last = fr['SPY'].index[-1]
BASE = json.load(open('params_base.json')); OLD = json.load(open('params.json')); OLD2 = json.load(open('params_v2.json'))
SUBW = [('2015-2018', pd.Timestamp('2015-01-02'), pd.Timestamp('2018-12-31')), ('2019-2022', pd.Timestamp('2019-01-02'), pd.Timestamp('2022-12-30')),
        ('2023-2025.10', pd.Timestamp('2023-01-03'), CUTOFF)]
TRAIN = ('训练期全段', pd.Timestamp('2015-01-02'), CUTOFF); HOLD = ('封存期(近1年)', HOLD6, last)
log = []
def run(PR, a, b):
    E, P, O = PF.simulate(fr, a, b, PR=PR, rule=PR['exclude_rule'], select=PR['select'], weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])
    s = PF.stats(E); c = P[P.status != '持仓中'] if len(P) else P
    return dict(**{k: float(v) for k, v in s.items()}, trades=len(P), p_tp=float((c.status == '止盈').mean()) if len(c) else None, p_sl=float((c.status == '止损').mean()) if len(c) else None)
def score(PR, step, label):
    r = [run(PR, a, b) for _, a, b in SUBW]; sc = float(np.mean([x['sharpe'] for x in r]))
    log.append(dict(step=step, option=label, score=sc, **{f'sharpe_{n}': x['sharpe'] for (n, _, _), x in zip(SUBW, r)}, **{f'cagr_{n}': x['cagr'] for (n, _, _), x in zip(SUBW, r)}))
    print(step, label, round(sc, 3), flush=True); return sc
def search(PR, step, options):
    best = None
    for label, ov in options:
        X = copy.deepcopy(PR)
        for k, v in ov.items():
            if v is None: X.pop(k, None)
            else: X[k] = v
        sc = score(X, step, label)
        if best is None or sc > best[0]: best = (sc, label, X)
    print('>>', step, 'chosen', best[1]); return best[2]
# start from current settings
PR = copy.deepcopy(BASE); PR.update(exclude_rule=OLD['exclude_rule'], select=OLD['select'], slot_mult=OLD['slot_mult'], spy_frac=OLD['spy_frac'], regime=OLD['regime'], tp_fixed=0.15, sl_fixed=0.10)
PR = search(PR, '止盈止损', [(f"波动率 +{BASE['tp_b']}σ/−{BASE['sl_c']}σ", dict(tp_fixed=None, sl_fixed=None, trail=None)), ('固定 +10%/−8%', dict(tp_fixed=.10, sl_fixed=.08, trail=None)),
                            ('固定 +15%/−10%', dict(tp_fixed=.15, sl_fixed=.10, trail=None)), ('固定 +20%/−12%', dict(tp_fixed=.20, sl_fixed=.12, trail=None)),
                            ('+15%/−10%，涨8%后止损移到成本', dict(tp_fixed=.15, sl_fixed=.10, trail=dict(trigger=.08, stop='be'))),
                            ('−10%起步，涨10%后回撤8%离场·不设止盈', dict(tp_fixed=.15, sl_fixed=.10, trail=dict(trigger=.10, stop=.08, no_tp=True))),
                            ('−10%起步，涨15%后回撤10%离场·不设止盈', dict(tp_fixed=.15, sl_fixed=.10, trail=dict(trigger=.15, stop=.10, no_tp=True)))])
PR = search(PR, '暂停规则', [(r, dict(exclude_rule=r)) for r in ['none', 'track52', 'track26']])
PR = search(PR, '选股排序', [(r, dict(select=r)) for r in ['rev', 'mom', 'fewest']])
PR = search(PR, '额度与闲置资金', [(f'额度×{a}·闲置{b:.0%}买SPY·{"弱市减半" if c == "half" else "不减半"}', dict(slot_mult=a, spy_frac=b, regime=c))
                               for a, b, c in itertools.product([1.0, 1.5, 2.0], [0.0, 0.5, 1.0], ['none', 'half'])])
PR['version'] = 'v1b'; json.dump(PR, open('params_v1b.json', 'w'), ensure_ascii=False, indent=1)
# v2b: same structure as v2 (6 tech reps, drop storage + AVGO, tighter tech exits) on the new training data
import pandas as _pd
T = _pd.read_csv('rep_scores.csv'); EXC = OLD2['excluded_names']
def pick(cat, n):
    g = T[(T.cat == cat) & (T.score >= 0) & (~T.s.isin(EXC))].sort_values('score', ascending=False); ch = []
    for rule in ['sector', 'industry', None]:
        for _, r in g.iterrows():
            if len(ch) == n or r.s in ch: continue
            if rule and r[rule] in set(g.set_index('s').loc[ch, rule]): continue
            ch.append(r.s)
    return ch
P2 = copy.deepcopy(PR); P2['picks']['2'] = pick(2, 6); P2['picks']['3'] = pick(3, 3); P2['excluded_names'] = EXC
P2 = search(P2, 'v2b 科技类止盈止损', [(f'+{tp:.0%}/−{sl:.0%}', dict(exit_by_cat={'2': dict(tp_fixed=tp, sl_fixed=sl, trail=None)})) for tp, sl in itertools.product([.06, .08, .10, .12], [.04, .05, .06, .07, .08])])
P2['version'] = 'v2b'; json.dump(P2, open('params_v2b.json', 'w'), ensure_ascii=False, indent=1)
pd.DataFrame(log).to_csv('retrain_selection.csv', index=False)
# comparison on the new split
cmp = []
for lab, X in [('v1 现行', OLD), ('v2', OLD2), ('v1b 新训练', PR), ('v2b 新训练', P2)]:
    for n, a, b in [TRAIN] + SUBW + [HOLD]:
        cmp.append(dict(variant=lab, window=n, **run(X, a, b)))
for n, a, b in [TRAIN] + SUBW + [HOLD]:
    cmp.append(dict(variant='标普500', window=n, **{k: float(v) for k, v in PF.stats(PF.bench(fr, a, b, kind='SPY')).items()}))
C = pd.DataFrame(cmp); C.to_csv('retrain_compare.csv', index=False)
print(C[['variant', 'window', 'cagr', 'sharpe', 'maxdd', 'vol', 'trades', 'p_tp', 'p_sl']].round(3).to_string(index=False))
print('v1b', {k: PR[k] for k in ['exclude_rule', 'select', 'slot_mult', 'spy_frac', 'regime', 'entry_a', 'tp_b', 'sl_c']}, PR.get('tp_fixed'), PR.get('sl_fixed'), PR['picks'])
print('v2b', P2['picks'], P2['exit_by_cat'])
