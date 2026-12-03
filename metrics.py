"""Performance metrics shared by research, reports and docs. Computation only, no file I/O.

- Two Sharpe ratios: ``sharpe`` (no risk-free deduction, the historical definition) and ``sharpe_rf`` (excess over
  13-week T-bills ^IRX, recommended).
- ``sortino``, ``calmar``: downside-risk and drawdown based ratios.
- ``beta_qqq`` / ``alpha_qqq``, ``beta_spy`` / ``alpha_spy``: regression of daily excess returns on the benchmark's
  excess returns; alpha is annualised.
- ``attribution``: P&L split into stock trades, QQQ (sleeve + idle cash) and cash interest."""
import numpy as np, pandas as pd

def rf_daily(fr, idx):
    """Risk-free return per trading day (13-week T-bill annual rate x calendar days since the previous trading day / 365),
    the same convention portfolio.simulate uses for cash interest."""
    irx = fr['^IRX'].C.ffill() if '^IRX' in fr else pd.Series(0.0, index=idx)
    days = pd.Series(idx, index=idx).diff().dt.days.fillna(0)
    return (irx.reindex(idx, method='ffill').fillna(0) / 100 * days / 365)

def blend(fr, idx, w_qqq, other='TBILL'):
    """Daily-rebalanced benchmark mix, starting at 1: w_qqq x QQQ + (1 - w_qqq) x T-bills (or SPY)."""
    q = fr['QQQ'].C.reindex(idx).ffill().pct_change().fillna(0)
    o = rf_daily(fr, idx) if other == 'TBILL' else fr['SPY'].C.reindex(idx).ffill().pct_change().fillna(0)
    return (1 + w_qqq * q + (1 - w_qqq) * o).cumprod()

def perf(equity, fr, bench=('QQQ', 'SPY')):
    """Equity series (indexed by date) -> dict of metrics."""
    eq = equity.astype(float); idx = eq.index
    r = eq.pct_change().dropna(); rf = rf_daily(fr, idx).reindex(r.index); ex = r - rf
    yrs = len(eq) / 252; tot = eq.iloc[-1] / eq.iloc[0] - 1; cagr = (1 + tot) ** (1 / yrs) - 1 if yrs > 0 else np.nan
    mdd = float((eq / eq.cummax() - 1).min()); down = ex[ex < 0].std() * np.sqrt(252)
    out = dict(total=float(tot), cagr=float(cagr), vol=float(r.std() * np.sqrt(252)), maxdd=mdd,
               sharpe=float(r.mean() / r.std() * np.sqrt(252)) if r.std() > 0 else np.nan,
               sharpe_rf=float(ex.mean() / ex.std() * np.sqrt(252)) if ex.std() > 0 else np.nan,
               sortino=float(ex.mean() * 252 / down) if down > 0 else np.nan,
               calmar=float(cagr / abs(mdd)) if mdd < 0 else np.nan)
    for b in bench:
        if b not in fr: continue
        bx = fr[b].C.reindex(idx).ffill().pct_change().reindex(r.index) - rf
        X = pd.DataFrame({'p': ex, 'b': bx}).dropna()
        if len(X) > 20 and X.b.var() > 0:
            beta = float(np.cov(X.p, X.b)[0, 1] / X.b.var()); alpha = float((X.p.mean() - beta * X.b.mean()) * 252)
        else: beta = alpha = np.nan
        out[f'beta_{b.lower()}'] = beta; out[f'alpha_{b.lower()}'] = alpha
    return out

def attribution(E, P, fr, capital, cost=0.0005):
    """P&L split in USD: stock trades (closed + open at market, after costs), cash interest, and QQQ (total minus the other two)."""
    end = E.index[-1]; stocks = 0.0
    for _, p in (P.iterrows() if len(P) else []):
        if p.status == '持仓中': stocks += p.shares * float(fr[p.s].C.asof(end)) * (1 - cost) - p.cost
        else: stocks += float(p.pnl) if pd.notna(p.get('pnl')) else p.shares * p.exit * (1 - cost) - p.cost
    total = float(E.equity.iloc[-1] - capital); interest = float(E.attrs.get('interest', 0.0))
    return dict(pnl_total=total, pnl_stocks=stocks, pnl_interest=interest, pnl_qqq=total - stocks - interest,
                share_stocks=stocks / total if total else np.nan, avg_invested=float((E.invested / E.equity).mean()))
