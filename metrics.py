"""统一的绩效指标（研究、报告、文档共用）。只做计算，不读写文件。

- 夏普有两种：``sharpe``（不扣无风险利率，历史口径）和 ``sharpe_rf``（扣 13 周国库券 ^IRX，推荐口径）。
- ``sortino``、``calmar``：下行风险与回撤口径。
- ``beta_qqq`` / ``alpha_qqq``、``beta_spy`` / ``alpha_spy``：日超额收益对基准超额收益回归，Alpha 为年化。
- ``attribution``：盈亏拆成个股交易、QQQ（长期仓 + 闲置资金）、现金利息三部分。"""
import numpy as np, pandas as pd

def rf_daily(fr, idx):
    """每个交易日的无风险收益（13 周国库券年化利率 × 距上一交易日的自然日数 / 365），与 portfolio 的现金计息口径一致。"""
    irx = fr['^IRX'].C.ffill() if '^IRX' in fr else pd.Series(0.0, index=idx)
    days = pd.Series(idx, index=idx).diff().dt.days.fillna(0)
    return (irx.reindex(idx, method='ffill').fillna(0) / 100 * days / 365)

def blend(fr, idx, w_qqq, other='TBILL'):
    """每日再平衡的混合基准净值（起点 = 1）：w_qqq × QQQ + (1 − w_qqq) × 国库券或 SPY。"""
    q = fr['QQQ'].C.reindex(idx).ffill().pct_change().fillna(0)
    o = rf_daily(fr, idx) if other == 'TBILL' else fr['SPY'].C.reindex(idx).ffill().pct_change().fillna(0)
    return (1 + w_qqq * q + (1 - w_qqq) * o).cumprod()

def perf(equity, fr, bench=('QQQ', 'SPY')):
    """净值序列 → 指标字典。equity 以日期为索引。"""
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
    """盈亏拆分（美元）：个股交易（已平仓 + 持仓浮动，扣成本）、现金利息、QQQ（总盈亏减去前两项）。"""
    end = E.index[-1]; stocks = 0.0
    for _, p in (P.iterrows() if len(P) else []):
        if p.status == '持仓中': stocks += p.shares * float(fr[p.s].C.asof(end)) * (1 - cost) - p.cost
        else: stocks += float(p.pnl) if pd.notna(p.get('pnl')) else p.shares * p.exit * (1 - cost) - p.cost
    total = float(E.equity.iloc[-1] - capital); interest = float(E.attrs.get('interest', 0.0))
    return dict(pnl_total=total, pnl_stocks=stocks, pnl_interest=interest, pnl_qqq=total - stocks - interest,
                share_stocks=stocks / total if total else np.nan, avg_invested=float((E.invested / E.equity).mean()))
