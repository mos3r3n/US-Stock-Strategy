"""v4M 候选与 v3 并行的模拟盘。只读 policy.json、policy_v4m.json，不改任何参数。
v4M = v4C 的仓位规则 + 每年 1 月按时点市值重选代表股（pit.py）；新年份的名单由冻结的规则自动生成，并写入 dash/v4_picks.json。
两套都从 v3 模拟盘起点（2025-10-27）起连续模拟，带着同样的暂停与持仓历史；前向成绩从 v4M 的 paper_start（2026-12-04 收盘）起算。
2025-10-27 至 2026-12-04 这段挑选 v4 时已看过，只作参考；另附训练期 2015-01 至 2025-10-24 的结果。
输出 dash/v4_summary.json、v4_positions.json、v4_orders.json、v4_curve.json。"""
import json, os, numpy as np, pandas as pd
from load import load
import portfolio as PF, live, pit
BASE = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(BASE, 'dash')
r2 = lambda x: None if x is None or not np.isfinite(float(x)) else round(float(x), 2)
r4 = lambda x: None if x is None or not np.isfinite(float(x)) else round(float(x), 4)
VERS = [('v3', 'policy.json', 'v3 现行（冻结）'), ('v4M', 'policy_v4m.json', 'v4M：时点选股、单股 ≤10%、每类 2 只、单笔 ×3')]
PRS = {k: json.load(open(os.path.join(BASE, f))) for k, f, _ in VERS}
m, fr, _ = load(os.path.join(BASE, 'data', 'us_prices.json.gz')); asof = fr['SPY'].index[-1]
START = pd.Timestamp(PRS['v4M']['paper_start']); REF = pd.Timestamp(PRS['v3']['paper_start'])
TRAIN = (pd.Timestamp('2015-01-02'), pd.Timestamp(PRS['v3']['cutoff']))

def sim(PR, a, b):
    return PF.simulate(fr, a, b, capital=float(PR['capital']), PR=PR, rule=PR['exclude_rule'], select=PR['select'], weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])

def open_pos(P, d):
    if not len(P): return P
    P = P.copy(); P['fd'] = pd.to_datetime(P.fill_date); P['ed'] = pd.to_datetime(P.exit_date)
    return P[(P.fd <= d) & (P.ed.isna() | (P.ed > d))]

def max_single(P, E, step=1):
    out = 0.0
    for d in E.index[::step]:
        o = open_pos(P, d)
        if len(o): out = max(out, max((g.shares * fr[s].C.asof(d)).sum() for s, g in o.groupby('s')) / E.equity.asof(d))
    return out

summary, positions, orders, curves = [], [], [], {}
for k, _, label in VERS:
    PR = PRS[k]; cn = PR['cn']; CAP = float(PR['capital']); row = dict(id=k, version=PR['version'], label=label, start=str(START.date()))
    # one continuous simulation since v3's paper start, so all three carry the same kind of history (pauses, open lots);
    # the forward record is measured from the v4 start date's close
    E, P, Od = sim(PR, REF, asof); sr = PF.stats(E, CAP)
    op = open_pos(P, asof); eq = float(E.equity.iloc[-1])
    w = {s: float((g.shares * fr[s].C.iloc[-1]).sum()) / eq for s, g in op.groupby('s')} if len(op) else {}
    row.update(equity_now=r2(eq), cash=r2(E.cash.iloc[-1]), qqq=r2(E.spy.iloc[-1] + E.spy_core.iloc[-1]), invested=r2(sum(w.values()) * eq),
               n_lots=int(len(op)), n_names=len(w), top_weight=r4(max(w.values()) if w else 0.0))
    if asof >= START:
        Ef = E[E.index >= START]; base = float(Ef.equity.iloc[0])
        row.update(status='运行中', days=int(len(Ef) - 1), fwd_base=r2(base), fwd_ret=r4(Ef.equity.iloc[-1] / base - 1),
                   fwd_maxdd=r4((Ef.equity / Ef.equity.cummax() - 1).min()), fwd_max_single=r4(max_single(P, Ef)))
    else:
        row.update(status=f'前向记录从 {START.date()} 收盘起算', days=0, fwd_base=None, fwd_ret=None, fwd_maxdd=None, fwd_max_single=None)
    row.update(ref_from=str(REF.date()), ref_ret=r4(sr['total']), ref_cagr=r4(sr['cagr']), ref_maxdd=r4(sr['maxdd']), ref_sharpe=r4(sr['sharpe']), ref_max_single=r4(max_single(P, E, 2)))
    for _, p in op.iterrows():
        px = float(fr[p.s].C.iloc[-1])
        positions.append(dict(id=f'{k}|{p.s}-{p.t.date()}', ver=k, s=p.s, cn=cn.get(p.s, p.s), fill_date=str(pd.Timestamp(p.fill_date).date()), buy=r2(p.buy),
                              shares=int(p.shares), cost=r2(p.cost), price=r2(px), value=r2(p.shares * px), weight=r4(p.shares * px / eq),
                              ret=r4(px / p.buy - 1 - 0.001), tp=r2(p.tp), sl=r2(p.sl)))
    if len(Od) and 'rank' in Od:
        last = Od[(Od.t == Od.t.max()) & Od['rank'].notna() & (Od.get('shares', 0) > 0)]
        cur = pit.extend(PR, fr, asof)[-1]['picks'] if PR.get('pit_rule') else PR['picks']
        catn = {s: c for c, pk in cur.items() for s in pk}
        for _, o in last.sort_values('rank').iterrows():
            ex = PR.get('exit_by_cat', {}).get(catn[o.s], {}); tpf = ex.get('tp_fixed', PR['tp_fixed']); slf = ex.get('sl_fixed', PR['sl_fixed'])
            orders.append(dict(id=f'{k}|{o.s}', ver=k, rank=int(o['rank']), s=o.s, cn=cn.get(o.s, o.s), decided=str(o.t.date()), status=o.status,
                               buy=r2(o.buy), shares=int(o.shares), amount=r2(o.buy * o.shares), tp=r2(o.buy * (1 + tpf)), sl=r2(o.buy * (1 - slf))))
    Et, Pt, _ = sim(PR, *TRAIN); s_t = PF.stats(Et, CAP)
    row.update(train_cagr=r4(s_t['cagr']), train_vol=r4(s_t['vol']), train_maxdd=r4(s_t['maxdd']), train_sharpe=r4(s_t['sharpe']), train_max_single=r4(max_single(Pt, Et, 5)))
    summary.append(row); curves[k] = E.equity / CAP - 1

spy = fr['SPY'].C.reindex(curves['v3'].index).ffill()
curve = [dict(date=str(d.date()), **{k: r4(curves[k][d]) for k, _, _ in VERS}, spy=r4(spy[d] / spy.iloc[0] - 1)) for d in curves['v3'].index]
sched = pit.extend(PRS['v4M'], fr, asof)
v4_picks = [dict(id=f"{e['from']}|{c}", **{'from': e['from']}, cat=c, catname=PRS['v4M']['catname'].get(c, c), picks=' '.join(e['picks'][c])) for e in sched for c in sorted(e['picks'])]
for n, dta in dict(v4_summary=summary, v4_positions=positions, v4_orders=orders, v4_curve=curve, v4_picks=v4_picks).items():
    json.dump(dta, open(os.path.join(O, n + '.json'), 'w'), ensure_ascii=False)
for r in summary:
    print(r['id'], r['status'], '净值', r['equity_now'], '持仓', r['n_names'], '只', f"最大单股{r['top_weight']:.0%}", '| 参考期', f"{r['ref_ret']:+.1%}", '回撤', f"{r['ref_maxdd']:.1%}", '单股最高', f"{r['ref_max_single']:.0%}", '| 训练夏普', r['train_sharpe'])
print('v4 下周新单', len(orders), '笔')
