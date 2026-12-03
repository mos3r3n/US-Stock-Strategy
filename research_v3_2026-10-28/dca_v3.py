"""User's deposit plan (from the earlier study dca_backtest.py): $30,000 on 2024-01-02, then $5,000 at the start of each
quarter 2024-04 .. 2025-04 (total $55,000). No user holdings or trade records are used: every account starts in cash.
Compares the current policy, v3 and SPY bought with the same deposits. Writes dca_v3.json and dca_v3_equity.csv."""
import json, numpy as np, pandas as pd
from scipy.optimize import brentq
from load import load
import portfolio as PF
m, fr, _ = load(); end = fr['SPY'].index[-1]
start = pd.Timestamp('2024-01-02'); INIT = 30000.0
contribs = {'2024-04-01': 5000, '2024-07-01': 5000, '2024-10-01': 5000, '2025-01-02': 5000, '2025-04-01': 5000}
invested = INIT + sum(contribs.values()); cut = pd.Timestamp('2025-10-27')   # holdout start
POL = {'现行策略': json.load(open('policy.json')), 'v3 新训练': json.load(open('policy_v3.json')), 'v3 闲置全买SPY': json.load(open('policy_v3b.json'))}
curves, flows_d = {}, None
res = {}
for name, PR in POL.items():
    E, P, O = PF.simulate(fr, start, end, capital=INIT, PR=PR, rule=PR['exclude_rule'], select=PR['select'],
                          weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'], contribs=contribs)
    curves[name] = E.equity; flows_d = dict([(start, INIT)] + E.attrs['contribs'])
    c = P[P.status != '持仓中'] if len(P) else P
    res[name] = dict(trades=len(P), closed=len(c), win=float((c.pnl > 0).mean()) if len(c) else None,
                     by_stock={k: round(float(v)) for k, v in P.assign(pnl=P.pnl.fillna(0)).groupby('s').pnl.sum().sort_values().items()},
                     cash_end=float(E.cash.iloc[-1]), spy_end=float(E.spy.iloc[-1] + E.spy_core.iloc[-1]), open_now=int((P.status == '持仓中').sum()))
spy = fr['SPY'].C; cal = curves['现行策略'].index; sh = 0.0; s_eq = []
for d in cal:
    if d in flows_d: sh += flows_d[d] / spy[d]
    s_eq.append(sh * spy[d])
curves['标普500（同样入金）'] = pd.Series(s_eq, index=cal)
def twr(eq):
    r = [(eq.iloc[i] - (flows_d.get(eq.index[i], 0.0)) ) / eq.iloc[i - 1] - 1 for i in range(1, len(eq))]
    return (1 + pd.Series(r, index=eq.index[1:])).cumprod()
def xirr(final):
    fl = [(start, -INIT)] + [(d, -v) for d, v in flows_d.items() if d != start] + [(end, final)]
    return brentq(lambda r: sum(v / (1 + r) ** ((d - start).days / 365) for d, v in fl), -0.9, 2.0)
out = {}
for name, eq in curves.items():
    u = twr(eq); fin = float(eq.iloc[-1])
    out[name] = dict(final=fin, profit=fin - invested, ret=fin / invested - 1, xirr=xirr(fin), twr=float(u.iloc[-1] - 1),
                     maxdd=float((u / u.cummax() - 1).min()), at_holdout=float(eq.asof(cut)),
                     holdout_gain=float(u.iloc[-1] / u.asof(cut) - 1), **res.get(name, {}))
json.dump(dict(start=str(start.date()), end=str(end.date()), invested=invested, initial=INIT, contribs=contribs, results=out),
          open('dca_v3.json', 'w'), ensure_ascii=False, indent=1)
pd.DataFrame(curves).to_csv('dca_v3_equity.csv')
print('总投入', invested, start.date(), '~', end.date())
print(pd.DataFrame({k: {kk: v[kk] for kk in ['final', 'profit', 'ret', 'xirr', 'twr', 'maxdd', 'at_holdout', 'holdout_gain']} for k, v in out.items()}).T.round(4).to_string())
for k in POL: print(k, {kk: out[k][kk] for kk in ['trades', 'closed', 'win', 'cash_end', 'spy_end', 'open_now']}, out[k]['by_stock'])
