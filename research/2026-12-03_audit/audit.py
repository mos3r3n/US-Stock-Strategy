"""组合风险与回测可靠性快速核查（2026-12-03，回应外部评估）。只读策略文件，不改参数。
用法（项目根目录）：python3 research/2026-12-03_audit/audit.py
内容：扣除国库券利率的夏普 / Sortino / Calmar；与 QQQ、SPY 的 Beta 与 Alpha；混合基准（QQQ + 国库券、QQQ + SPY）；
收益来源拆分（个股交易 / QQQ / 现金利息）；交易成本敏感性；成交当天触及止盈的交易数。"""
import os, sys, json, copy, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = HERE
while not os.path.exists(os.path.join(ROOT, 'policy.json')): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)
import numpy as np, pandas as pd
from load import load
import portfolio as PF, live
from trainer import params as PM
_, fr, _ = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))
D = {'per_cat': 1, 'cap_single': None}
POL = {'v3': json.load(open(os.path.join(ROOT, 'policy.json'))), 'v4A': json.load(open(os.path.join(ROOT, 'archive', '2026-12-03_rejected', 'policies', 'policy_v4a.json'))), 'v4C': json.load(open(os.path.join(ROOT, 'archive', '2026-12-03_rejected', 'policies', 'policy_v4c.json')))}
POL = {k: PM.with_defaults(v, D) for k, v in POL.items()}
END = fr['SPY'].index[-1]
WIN = {'训练期 2015-01~2025-10': ('2015-01-02', '2025-10-24'), '封存期 2025-10-27~': ('2025-10-27', str(END.date()))}
irx = fr['^IRX'].C.ffill()

def sim(P, a, b, cost=None):
    old = PF.COST
    if cost is not None: PF.COST = cost
    try: return PF.simulate(fr, pd.Timestamp(a), pd.Timestamp(b), capital=90000., PR=P, rule=P['exclude_rule'], select=P['select'], weekly_k=P['weekly_k'], monthly_max=P['monthly_max'])
    finally: PF.COST = old

def metrics(eq, idx):
    r = eq.pct_change().dropna()
    days = pd.Series(idx, index=idx).diff().dt.days.reindex(r.index).fillna(1)
    rf = (irx.reindex(r.index, method='ffill') / 100 * days / 365)
    ex = r - rf
    yrs = len(eq) / 252; tot = eq.iloc[-1] / eq.iloc[0] - 1; cagr = (1 + tot) ** (1 / yrs) - 1
    dd = (eq / eq.cummax() - 1).min()
    down = ex[ex < 0].std() * np.sqrt(252)
    return dict(cagr=cagr, vol=r.std() * np.sqrt(252), maxdd=dd, sharpe0=r.mean() / r.std() * np.sqrt(252),
                sharpe_rf=ex.mean() / ex.std() * np.sqrt(252), sortino=ex.mean() * 252 / down if down > 0 else np.nan,
                calmar=cagr / abs(dd) if dd < 0 else np.nan), r, rf

def blend(w_qqq, idx, other='TBILL'):
    q = fr['QQQ'].C.reindex(idx).ffill().pct_change().fillna(0)
    days = pd.Series(idx, index=idx).diff().dt.days.fillna(0)
    o = (irx.reindex(idx, method='ffill') / 100 * days / 365) if other == 'TBILL' else fr['SPY'].C.reindex(idx).ffill().pct_change().fillna(0)
    return (1 + w_qqq * q + (1 - w_qqq) * o).cumprod()    # daily rebalanced

out = []
for wn, (a, b) in WIN.items():
    base = None
    for k, P in POL.items():
        E, Pp, O = sim(P, a, b); idx = E.index
        m, r, rf = metrics(E.equity, idx)
        if base is None:
            base = idx; spy = fr['SPY'].C.reindex(idx).ffill(); qqq = fr['QQQ'].C.reindex(idx).ffill()
        X = pd.DataFrame({'p': r - rf, 'q': qqq.pct_change().reindex(r.index) - rf, 's': spy.pct_change().reindex(r.index) - rf}).dropna()
        bq = np.polyfit(X.q, X.p, 1); bs = np.polyfit(X.s, X.p, 1)
        # attribution
        last = {s: float(fr[s].C.asof(pd.Timestamp(b))) for s in fr}
        tr = 0.0
        for _, p in Pp.iterrows():
            if p.status == '持仓中': tr += p.shares * last[p.s] * (1 - PF.COST) - p.cost
            else: tr += p.pnl if pd.notna(p.get('pnl')) else p.shares * p.exit * (1 - PF.COST) - p.cost
        tot = E.equity.iloc[-1] - 90000; intr = E.attrs['interest']
        out.append(dict(win=wn, who=k, **m, beta_qqq=bq[0], alpha_qqq=bq[1] * 252, beta_spy=bs[0], alpha_spy=bs[1] * 252,
                        pnl_total=tot, pnl_stocks=tr, pnl_interest=intr, pnl_qqq=tot - tr - intr, avg_invested=(E.invested / E.equity).mean(), trades=len(Pp)))
    for lab, w, oth in [('SPY', None, None), ('QQQ', None, None), ('30% QQQ + 70% 国库券', .3, 'TBILL'), ('50% QQQ + 50% 国库券', .5, 'TBILL'),
                        ('70% QQQ + 30% 国库券', .7, 'TBILL'), ('30% QQQ + 70% SPY', .3, 'SPY')]:
        eq = (fr[lab].C.reindex(base).ffill() if w is None else blend(w, base, oth))
        m, r, rf = metrics(eq / eq.iloc[0], base); out.append(dict(win=wn, who=lab, **m))
R = pd.DataFrame(out); R.to_csv(os.path.join(HERE, 'audit.csv'), index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(R[['win', 'who', 'cagr', 'vol', 'maxdd', 'sharpe0', 'sharpe_rf', 'sortino', 'calmar', 'beta_qqq', 'alpha_qqq', 'beta_spy', 'alpha_spy']].round(3).to_string(index=False))
print(R[R.pnl_total.notna()][['win', 'who', 'pnl_total', 'pnl_stocks', 'pnl_qqq', 'pnl_interest', 'avg_invested', 'trades']].round(2).to_string(index=False))
# cost sensitivity (training, v3 and v4C)
for c in [0.0005, 0.001, 0.002]:
    for k in ['v3', 'v4C']:
        E, _, _ = sim(POL[k], *WIN['训练期 2015-01~2025-10'], cost=c); m, _, _ = metrics(E.equity, E.index)
        print('cost/side', c, k, f"cagr {m['cagr']:.3f} sharpe_rf {m['sharpe_rf']:.2f} maxdd {m['maxdd']:.3f}")
# same-day take-profit: trades whose fill-day high reached TP
E, Pp, _ = sim(POL['v3'], '2015-01-02', str(END.date()))
n = 0; m_ = 0
for _, p in Pp.iterrows():
    d = fr[p.s]; fd = pd.Timestamp(p.fill_date)
    if d.H[fd] >= p.tp: n += 1; m_ += (p.status != '止盈')
print('v3 trades', len(Pp), 'fill-day high >= TP:', n, 'of which not exited at TP:', m_)
