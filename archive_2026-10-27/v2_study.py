"""Strategy v2 (2026-10-27 user request), built ONLY from data on/before CUTOFF:
 - drop storage/memory and high-volatility names SNDK, WDC, MU, AVGO from the semiconductor reps;
 - big-tech category gets 6 reps instead of 3 (same scoring + diversity rule as reps.py, rep_scores.csv);
 - big-tech trades use a tighter fixed take-profit / stop-loss, chosen on a grid by training-period
   portfolio Sharpe (2021-07-01 .. CUTOFF). Everything else is copied unchanged from params.json (v1).
Writes params_v2.json and v2_study.csv. Holdout results are printed for reference only."""
import json, copy, itertools, pandas as pd
from load import load; from config import *
import portfolio as PF, live

EXCLUDE = ['SNDK', 'WDC', 'MU', 'AVGO']
N_PICKS = {'2': 6, '3': 3}
TP_GRID = [0.06, 0.08, 0.10, 0.12]
SL_GRID = [0.04, 0.05, 0.06, 0.07, 0.08]
TRAIN = (pd.Timestamp('2021-07-01'), CUTOFF)
SUB = [('前段2021-07~2023', pd.Timestamp('2021-07-01'), pd.Timestamp('2023-12-29')), ('后段2024~2026.4', pd.Timestamp('2024-01-02'), CUTOFF)]

def pick(T, cat, n, excl):
    g = T[(T.cat == cat) & (T.score >= 0) & (~T.s.isin(excl))].sort_values('score', ascending=False)
    chosen = []
    for rule in ['sector', 'industry', None]:
        for _, r in g.iterrows():
            if len(chosen) == n or r.s in chosen: continue
            if rule and r[rule] in set(g.set_index('s').loc[chosen, rule]): continue
            chosen.append(r.s)
    return chosen

T = pd.read_csv('rep_scores.csv')
V1 = live.PR
PR2 = copy.deepcopy(V1)
for c, n in N_PICKS.items(): PR2['picks'][c] = pick(T, int(c), n, EXCLUDE)
PR2['excluded_names'] = EXCLUDE
m, fr, _ = load(); last = fr['SPY'].index[-1]

def run(PR, a, b):
    E, P, O = PF.simulate(fr, a, b, PR=PR, rule=PR['exclude_rule'], select=PR['select'], weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])
    s = PF.stats(E); c = P[P.status != '持仓中'] if len(P) else P
    t2 = c[c.s.isin(PR['picks']['2'])] if len(c) else c
    return dict(**{k: float(v) for k, v in s.items()}, trades=len(P), p_tp=float((c.status == '止盈').mean()), p_sl=float((c.status == '止损').mean()),
                tech_trades=len(t2), tech_mean=float(t2.ret.mean()) if len(t2) else None)

rows = []
for tp, sl in itertools.product(TP_GRID, SL_GRID):
    PR = copy.deepcopy(PR2); PR['exit_by_cat'] = {'2': dict(tp_fixed=tp, sl_fixed=sl)}
    rows.append(dict(tp=tp, sl=sl, window='训练期全段', **run(PR, *TRAIN)))
    for name, a, b in SUB: rows.append(dict(tp=tp, sl=sl, window=name, **run(PR, a, b)))
R = pd.DataFrame(rows)
tr = R[R.window == '训练期全段'].sort_values('sharpe', ascending=False)
best = tr.iloc[0]; TP, SL = float(best.tp), float(best.sl)
PR2['exit_by_cat'] = {'2': dict(tp_fixed=TP, sl_fixed=SL)}
PR2['version'] = 'v2'; PR2['v2_note'] = f'科技类6只代表股、止盈+{TP:.0%}/止损-{SL:.0%}（训练期网格按夏普选）；剔除' + '、'.join(EXCLUDE)
json.dump(PR2, open('params_v2.json', 'w'), ensure_ascii=False, indent=1)

# comparison v1 vs v2 (holdout = reference only)
cmp = []
for lab, PR in [('v1 现行', V1), ('v2', PR2)]:
    for name, a, b in [('训练期全段', *TRAIN)] + SUB + [('封存期(参考)', HOLD6, last)]:
        cmp.append(dict(variant=lab, window=name, **run(PR, a, b)))
C = pd.DataFrame(cmp)
R.to_csv('v2_study.csv', index=False); C.to_csv('v2_compare.csv', index=False)
print('picks v2:', PR2['picks']); print('chosen tech TP/SL:', TP, SL)
print(tr[['tp', 'sl', 'sharpe', 'cagr', 'maxdd', 'p_sl', 'tech_trades', 'tech_mean']].round(3).head(10).to_string(index=False))
print(R.pivot_table(index=['tp', 'sl'], columns='window', values='sharpe').round(2).to_string())
print(C[['variant', 'window', 'cagr', 'sharpe', 'maxdd', 'vol', 'trades', 'p_tp', 'p_sl', 'tech_mean']].round(3).to_string(index=False))
