"""Weekly v2 (parallel trial) report: simulate v2 from the holdout start with frozen params_v2.json and
list next week's orders. Writes dash/v2_summary.json, dash/v2_orders.json, dash/v2_compare.json."""
import json, os, numpy as np, pandas as pd
from load import load; from config import *
import portfolio as PF, live
BASE = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(BASE, 'dash')
PR2 = json.load(open(os.path.join(BASE, 'params_v2.json')))
m, fr, fetched = load(os.path.join(BASE, 'data', 'us_prices.json.gz')); asof = fr['SPY'].index[-1]
CAPITAL = float(PR2.get('capital', 90000))
E, P, Od = PF.simulate(fr, HOLD6, asof, capital=CAPITAL, PR=PR2, rule=PR2['exclude_rule'], select=PR2['select'], weekly_k=PR2['weekly_k'], monthly_max=PR2['monthly_max'])
s = PF.stats(E, CAPITAL)
try: EARN = json.load(open(os.path.join(BASE, 'data', 'earnings.json')))['dates']
except Exception: EARN = {}
catn = {x: c for c, pk in PR2['picks'].items() for x in pk}
last = Od[Od.t == Od.t.max()]
r2 = lambda x: None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 2)
orders = []
for _, o in last.iterrows():
    c = catn[o.s]; ex = PR2.get('exit_by_cat', {}).get(c, {}); tp_f = ex.get('tp_fixed', PR2['tp_fixed']); sl_f = ex.get('sl_fixed', PR2['sl_fixed'])
    rank = int(o['rank']) if pd.notna(o.get('rank')) else None
    sh = int(o['shares']) if rank and pd.notna(o.get('shares')) else 0
    e = (EARN.get(o.s) or '').split('/')[0]
    dd = (pd.Timestamp(e) - asof).days if e else 99
    st = {'满仓跳过': '满仓暂停', '剔除暂停': '近一年亏损·暂停', '本周未入选': '本周未入选', '不交易·改用SPY': '不交易（改用SPY）'}.get(o.status, f'推荐 第{rank}位' if rank and sh else o.status)
    buy = float(o['buy']) if pd.notna(o.get('buy')) else None
    orders.append(dict(s=o.s, cn=PR2['cn'].get(o.s, o.s), cat=int(c), catname=PR2['catname'][c], status=st, rank=rank if sh else None,
                       buy=r2(buy), shares=sh, amount=r2(sh * buy) if sh else 0.0,
                       tp=r2(buy * (1 + tp_f)) if buy else None, sl=r2(buy * (1 - sl_f)) if buy else None, tp_pct=tp_f, sl_pct=-sl_f,
                       earn=e or '—', earn_note=('下周发财报' if 1 <= dd <= 8 else '两周内发财报' if 8 < dd <= 15 else '')))
op = P[P.status == '持仓中'] if len(P) else P
v1 = json.load(open(os.path.join(O, 'portfolio.json')))[0]
summary = [dict(asof=str(asof.date()), start=str(HOLD6.date()), note=PR2.get('v2_note', ''), equity=r2(E.equity.iloc[-1]), cash=r2(E.cash.iloc[-1]),
                spy_core=r2(E.spy_core.iloc[-1]), ret=round(float(s['total']), 4), maxdd=round(float(s['maxdd']), 4), n_open=int(len(op)),
                next_total=r2(sum(o['amount'] for o in orders)), v1_equity=v1['equity'], v1_ret=v1['ret'], v1_maxdd=v1['maxdd'],
                tech_picks='、'.join(PR2['picks']['2']), semi_picks='、'.join(PR2['picks']['3']), excluded='、'.join(PR2.get('excluded_names', [])))]
C = pd.read_csv(os.path.join(BASE, 'v2_compare.csv'))
cmp = [dict(id=f"{r.variant}|{r.window}", variant=r.variant, window=r.window, cagr=round(r.cagr, 4), sharpe=round(r.sharpe, 3), maxdd=round(r.maxdd, 4),
            vol=round(r.vol, 4), trades=int(r.trades), p_tp=round(r.p_tp, 4), p_sl=round(r.p_sl, 4)) for r in C.itertuples()]
for n, d in dict(v2_summary=summary, v2_orders=orders, v2_compare=cmp).items():
    json.dump(d, open(os.path.join(O, n + '.json'), 'w'), ensure_ascii=False)
print(json.dumps(summary[0], ensure_ascii=False))
for o in orders:
    if o['rank']: print(o)

# long-run daily equity of all versions + SPY for the comparison chart (2015-01-02 .. latest)
START = pd.Timestamp('2015-01-02')
VERS = [('v1', live.PR), ('v2', PR2)]
for k, f in [('v1b', 'params_v1b.json'), ('v2b', 'params_v2b.json')]:
    if os.path.exists(os.path.join(BASE, f)): VERS.append((k, json.load(open(os.path.join(BASE, f)))))
curves = {}
for lab, PRx in VERS:
    Ex, _, _ = PF.simulate(fr, START, asof, capital=CAPITAL, PR=PRx, rule=PRx['exclude_rule'], select=PRx['select'], weekly_k=PRx['weekly_k'], monthly_max=PRx['monthly_max'])
    curves[lab] = Ex.equity
idx = curves['v1'].index
spy = fr['SPY'].C.reindex(idx).ffill()
curve = [dict(date=str(d.date()), **{k: r2(c.get(d)) for k, c in curves.items()}, spy=r2(CAPITAL * spy[d] / spy.iloc[0])) for d in idx]
json.dump(curve, open(os.path.join(O, 'v2_curve.json'), 'w'), ensure_ascii=False)
print('curve rows', len(curve), curve[-1])
