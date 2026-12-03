"""Validation layer (2026-12-03, following the external review: btlab / pitbacktest / AlphaForge / QuantMine methods).
Reads prices, policy files and factor data only; changes no parameter.
Usage (project root): python3 research/2026-12-03_validation/validate.py [curves|wf|pbo|stress|carhart|all]
Each step writes a *.csv in this folder; intermediate data goes to cache/ (git-ignored).

Candidate set: the 24 combinations of the single-stock-cap grid (cap x names per category x order size) on v3 with
point-in-time representatives (research/2026-12-03_pit/policy_v3_pitM.json); v4 is one of them (10% · 2 · x3).

1. curves: the 24 candidates + v3 with fixed picks, simulated continuously from 2015-01-02 to the last day.
2. wf (walk-forward): every January pick a candidate using only earlier data (expanding window, excess-return Sharpe),
   then simulate that year from USD 90k (a real re-start, not a splice of the continuous curves), charging 0.1% to
   switch. Fixed parameters are simulated the same way so the comparison is fair.
3. pbo: CSCV (Bailey, Borwein, Lopez de Prado, Zhu 2017) probability of backtest overfitting; v4's Deflated Sharpe
   (Bailey, Lopez de Prado 2014) for N = 24 / 100 / 300 trials, both excess of T-bills and relative to 70% QQQ + 30% T-bills.
4. stress (delisting scenarios, pitbacktest style): the data has no stocks that later declined or were delisted; instead of
   claiming a correction, replace a share of v4's training-period stock trades with a "delisting return" and report the
   distribution over 500 Monte Carlo runs.
5. carhart: daily excess returns regressed on the Fama-French factors + momentum (Newey-West t-stats), and once more
   with QQQ added to separate the beta of the long-term QQQ sleeve."""
import os, sys, json, itertools, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = HERE
while not os.path.exists(os.path.join(ROOT, 'policy.json')): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)
import numpy as np, pandas as pd
from statistics import NormalDist
from usstrat.data import load
from usstrat import portfolio as PF, metrics as MX
from trainer import params as PM

CACHE = os.path.join(HERE, 'cache'); os.makedirs(CACHE, exist_ok=True)
_, fr, _ = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))
CAL = fr['SPY'].index; ASOF = CAL[-1]
V3 = json.load(open(os.path.join(ROOT, 'policy.json')))
BASE = json.load(open(os.path.join(ROOT, 'research', '2026-12-03_pit', 'policy_v3_pitM.json')))
START, CUT = pd.Timestamp('2015-01-02'), pd.Timestamp(V3['cutoff'])
GRID = dict(cap_single=[None, 0.25, 0.20, 0.15, 0.12, 0.10], per_cat=[1, 2], slot_mult=[2.0, 3.0])
DERIVE = {'weekly_k': '4 * per_cat', 'monthly_max': '15 * per_cat'}
V4 = '10%·2·×3'; V3M = '无·1·×2'
SWITCH = 0.001          # 每年重新开始时的切换成本（卖出 + 买入，各 0.05%）

def label(c):
    return f"{'无' if c['cap_single'] is None else format(c['cap_single'], '.0%')}·{c['per_cat']}·×{c['slot_mult']:g}"

CFG = {}
for vals in itertools.product(*GRID.values()):
    c = dict(zip(GRID, vals)); CFG[label(c)] = PM.derive(PM.apply(BASE, c), DERIVE)
CFG['v3 固定'] = V3

def sim(args):
    k, a, b = args; P = CFG[k]
    E, T, _ = PF.simulate(fr, pd.Timestamp(a), pd.Timestamp(b), capital=float(P['capital']), PR=P, rule=P['exclude_rule'], select=P['select'],
                          weekly_k=P['weekly_k'], monthly_max=P['monthly_max'])
    return k, a, E.equity, T

def pmap(jobs, n=4):
    import multiprocessing as mp
    with mp.get_context('fork').Pool(n) as pool: return pool.map(sim, jobs)

def sr(r):            # 年化夏普（r 已是超额收益）
    return float(r.mean() / r.std() * np.sqrt(252)) if r.std() > 0 else np.nan

def rf(idx): return MX.rf_daily(fr, idx)

# ---------------------------------------------------------------- 1. 连续净值
def curves():
    out = pmap([(k, START, ASOF) for k in CFG])
    pd.DataFrame({k: e for k, _, e, _ in out}).to_csv(os.path.join(CACHE, 'curves.csv'))
    for k, _, _, T in out:
        if k == V4: T.to_csv(os.path.join(CACHE, 'trades_v4.csv'), index=False)
    print('curves', len(out))

def load_curves():
    C = pd.read_csv(os.path.join(CACHE, 'curves.csv'), index_col=0, parse_dates=True)
    C['B70'] = MX.blend(fr, C.index, 0.7) * 90000
    return C

# ---------------------------------------------------------------- 2. walk-forward
def years():
    return [y for y in range(2016, ASOF.year + 1)]

def yr_bounds(y):
    d = CAL[(CAL >= f'{y}-01-01') & (CAL <= f'{y}-12-31')]; return d[0], d[-1]

def wf():
    C = load_curves(); R = C.pct_change().iloc[1:]; X = R.sub(rf(C.index).reindex(R.index), axis=0)
    cands = [k for k in CFG if k != 'v3 固定']
    # 每个候选每一年都从 9 万美元重新模拟一次（walk-forward 只会用到被选中的那一组，全部跑出来便于检查选中者的样本外名次）
    jobs = [(k, *yr_bounds(y)) for y in years() for k in CFG]
    Y = {}
    for k, a, e, _ in pmap(jobs):
        Y[(k, a.year)] = float(e.iloc[-1] / e.iloc[0] - 1) - SWITCH
    rows = []
    for y in years():
        a, b = yr_bounds(y)
        ins = X[(X.index >= START) & (X.index < a)]
        score = {k: sr(ins[k]) for k in cands}
        pick = max(score, key=score.get)
        oos = {k: Y[(k, y)] for k in cands}
        rank = 1 + sum(v > oos[pick] for v in oos.values())
        bl = C['B70']; bret = float(bl[b] / bl[CAL[CAL < a][-1]] - 1)
        part = bool(y == ASOF.year)      # 当年还没过完
        rows.append(dict(year=y, partial=part, frac=(len(CAL[(CAL >= a) & (CAL <= b)]) / 252 if part else 1.0), picked=pick, is_sharpe=round(score[pick], 3),
                         ret_picked=oos[pick], oos_rank=rank, n=len(cands), ret_v4=Y[(V4, y)], ret_v3m=Y[(V3M, y)],
                         ret_v3=Y[('v3 固定', y)], ret_b70=bret, median_cand=float(np.median(list(oos.values())))))
    W = pd.DataFrame(rows); W.to_csv(os.path.join(HERE, 'walkforward_years.csv'), index=False)
    # 汇总：把每年收益复利成净值，算年化、最大回撤（按年）、夏普（按年收益，粗略）
    summ = []
    for col, name in [('ret_picked', 'walk-forward：每年按过去数据选参数'), ('ret_v4', 'v4 参数固定'), ('ret_v3m', 'v3 参数 · 时点选股'),
                      ('ret_v3', 'v3 固定代表股（有选股偏差）'), ('ret_b70', '70% QQQ + 30% 国库券'), ('median_cand', '24 组的中位数')]:
        for lab, sub in [('2016–2025', W[W.year <= 2025]), ('2016–至今', W)]:
            g = (1 + sub[col]).cumprod(); n_years = float(sub.frac.sum())     # 当年未满一年按已过的交易日折算
            summ.append(dict(method=name, span=lab, cagr=float(g.iloc[-1] ** (1 / n_years) - 1), worst_year=float(sub[col].min()),
                             beat_b70=int((sub[col] > sub.ret_b70).sum()), years=len(sub)))
    pd.DataFrame(summ).to_csv(os.path.join(HERE, 'walkforward_summary.csv'), index=False)
    print(W.to_string()); print(pd.DataFrame(summ).to_string())

# ---------------------------------------------------------------- 3. PBO 与 Deflated Sharpe
def cscv(M, S=16):
    """M：T × N 的收益矩阵。返回 PBO、样本内外夏普对（用于看衰减）。"""
    T = len(M) // S * S; M = M.iloc[:T]; blocks = np.array_split(np.arange(T), S); logits, pairs = [], []
    A = M.values
    for comb in itertools.combinations(range(S), S // 2):
        i_is = np.concatenate([blocks[j] for j in comb]); i_os = np.concatenate([blocks[j] for j in range(S) if j not in comb])
        a, b = A[i_is], A[i_os]
        s_is = a.mean(0) / a.std(0); s_os = b.mean(0) / b.std(0)
        n = int(np.argmax(s_is)); w = (s_os < s_os[n]).sum() + 0.5 * ((s_os == s_os[n]).sum() - 1)
        rel = (w + 1) / (len(s_os) + 1); logits.append(math.log(rel / (1 - rel))); pairs.append((s_is[n] * np.sqrt(252), s_os[n] * np.sqrt(252)))
    L = np.array(logits); P = np.array(pairs)
    return dict(pbo=float((L <= 0).mean()), logit_median=float(np.median(L)), n_splits=len(L),
                is_sharpe=float(P[:, 0].mean()), oos_sharpe=float(P[:, 1].mean()), slope=float(np.polyfit(P[:, 0], P[:, 1], 1)[0]))

def dsr(r, trials_sr, N):
    """Deflated Sharpe（非年化口径）。r：被检验策略的日收益（已扣基准）；trials_sr：各试验的日夏普。"""
    nd = NormalDist(); g = 0.5772156649
    s = r.mean() / r.std(); T = len(r); sk = float(((r - r.mean()) ** 3).mean() / r.std() ** 3); ku = float(((r - r.mean()) ** 4).mean() / r.std() ** 4)
    v = float(np.var(trials_sr, ddof=1))
    sr0 = math.sqrt(v) * ((1 - g) * nd.inv_cdf(1 - 1 / N) + g * nd.inv_cdf(1 - 1 / (N * math.e)))
    z = (s - sr0) * math.sqrt(T - 1) / math.sqrt(1 - sk * s + (ku - 1) / 4 * s ** 2)
    z0 = s * math.sqrt(T - 1) / math.sqrt(1 - sk * s + (ku - 1) / 4 * s ** 2)
    return dict(sr_ann=s * np.sqrt(252), sr0_ann=sr0 * np.sqrt(252), psr0=nd.cdf(z0), dsr=nd.cdf(z))

def pbo():
    C = load_curves(); C = C[(C.index >= START) & (C.index <= CUT)]
    R = C.pct_change().iloc[1:]; rfd = rf(C.index).reindex(R.index)
    cands = [k for k in CFG if k != 'v3 固定']
    X = R[cands].sub(rfd, axis=0); A = R[cands].sub(R['B70'], axis=0)
    rows = []
    for name, M in [('扣无风险利率', X), ('相对 70% QQQ + 30% 国库券', A)]:
        rows.append(dict(test=name, **cscv(M)))
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'pbo.csv'), index=False); print(pd.DataFrame(rows).to_string())
    out = []
    for name, M in [('扣无风险利率', X), ('相对 70% QQQ + 30% 国库券', A)]:
        tr = (M.mean() / M.std()).values
        for N in (24, 100, 300):
            out.append(dict(test=name, trials=N, **dsr(M[V4], tr, N)))
    pd.DataFrame(out).to_csv(os.path.join(HERE, 'dsr.csv'), index=False); print(pd.DataFrame(out).round(3).to_string())

# ---------------------------------------------------------------- 4. 退市情景
def stress(n_mc=500, seed=7):
    C = load_curves(); C = C[(C.index >= START) & (C.index <= CUT)]
    T = pd.read_csv(os.path.join(CACHE, 'trades_v4.csv'), parse_dates=['t', 'fill_date', 'exit_date'])
    T = T[T.exit_date.notna() & (T.exit_date <= CUT)].reset_index(drop=True)
    eq = C[V4]; idx = eq.index; rfd = rf(idx); b70 = C['B70']
    vol = np.array([float(fr[s].C.pct_change().loc[:d].iloc[-63:].std()) for s, d in zip(T.s, T.fill_date)])
    pos = np.searchsorted(idx.values, T.exit_date.values)
    def stats(e):
        r = e.pct_change().iloc[1:]; x = r - rfd.reindex(r.index); a = r - b70.pct_change().iloc[1:]
        yrs = len(e) / 252
        return (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1, sr(x), float((e / e.cummax() - 1).min()), sr(a)
    base = stats(eq); bb = stats(b70)
    print('实际交易里亏损超过 20% 的比例：', f"{(T.ret <= -0.2).mean():.2%}", '超过 10%：', f"{(T.ret <= -0.1).mean():.2%}", '最差：', f"{T.ret.min():.1%}")
    rng = np.random.default_rng(seed); rows = []
    for mode in ('随机', '偏向高波动'):
        w = np.ones(len(T)) if mode == '随机' else vol / vol.sum() * len(T)
        for d in (-0.3, -0.6):
            for f in (0.005, 0.01, 0.02, 0.05):
                res = []
                for _ in range(n_mc):
                    p = np.minimum(1, f * w); hit = rng.random(len(T)) < p
                    delta = np.zeros(len(idx))
                    np.add.at(delta, pos[hit], ((d - T.ret.values[hit]) * T.cost.values[hit]))
                    res.append(stats(eq * np.cumprod(1 + delta / eq.values)))   # 损失按当时净值的比例计，之后的仓位随净值缩小
                R = np.array(res)
                rows.append(dict(mode=mode, delist_ret=d, frac=f, n_trades=len(T), cagr_med=np.median(R[:, 0]), cagr_p05=np.percentile(R[:, 0], 5),
                                 sharpe_rf_med=np.median(R[:, 1]), sharpe_rf_p05=np.percentile(R[:, 1], 5), maxdd_med=np.median(R[:, 2]),
                                 active_sr_med=np.median(R[:, 3]), p_beat_b70=float((R[:, 1] > bb[1]).mean())))
    S = pd.DataFrame(rows)
    S = pd.concat([pd.DataFrame([dict(mode='原始', delist_ret=0, frac=0, n_trades=len(T), cagr_med=base[0], cagr_p05=base[0], sharpe_rf_med=base[1],
                                      sharpe_rf_p05=base[1], maxdd_med=base[2], active_sr_med=base[3], p_beat_b70=float(base[1] > bb[1])),
                                 dict(mode='70% QQQ + 30% 国库券', delist_ret=0, frac=0, n_trades=0, cagr_med=bb[0], cagr_p05=bb[0], sharpe_rf_med=bb[1],
                                      sharpe_rf_p05=bb[1], maxdd_med=bb[2], active_sr_med=np.nan, p_beat_b70=np.nan)]), S])
    S.to_csv(os.path.join(HERE, 'stress.csv'), index=False); print(S.round(3).to_string())

# ---------------------------------------------------------------- 5. Carhart 四因子
def nw_ols(y, X, lags=5):
    X = np.column_stack([np.ones(len(X)), X]); b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; n = len(y)
    XtXi = np.linalg.inv(X.T @ X); S = (X * e[:, None]).T @ (X * e[:, None])
    for l in range(1, lags + 1):
        w = 1 - l / (lags + 1); G = (X[l:] * e[l:, None]).T @ (X[:-l] * e[:-l, None]); S += w * (G + G.T)
    se = np.sqrt(np.diag(XtXi @ S @ XtXi)); r2 = 1 - e.var() / y.var()
    return b, b / se, r2

def carhart():
    F = pd.read_csv(os.path.join(ROOT, 'data', 'ff_factors_daily.csv'), index_col=0, parse_dates=True)
    C = load_curves(); R = C.pct_change().iloc[1:]
    q = fr['QQQ'].C.reindex(C.index).ffill().pct_change().iloc[1:]
    rows = []
    for span, a, b in [('训练期 2015-01 至 2025-10', START, CUT), ('冻结后 2025-10-27 至因子最新日', pd.Timestamp(V3['paper_start']), F.index[-1])]:
        D = R[(R.index > a) & (R.index <= b)].join(F, how='inner'); qq = q.reindex(D.index) - D.rf
        for k, name in [('v3 固定', 'v3 现行（固定代表股）'), (V4, 'v4'), (V3M, 'v3 · 时点选股'), ('B70', '70% QQQ + 30% 国库券')]:
            y = (D[k] - D.rf).values
            for model, cols in [('Carhart 四因子', ['mkt_rf', 'smb', 'hml', 'mom']), ('四因子 + QQQ', ['mkt_rf', 'smb', 'hml', 'mom', 'qqq'])]:
                Z = D[['mkt_rf', 'smb', 'hml', 'mom']].assign(qqq=qq)[cols].values
                bt, t, r2 = nw_ols(y, Z)
                se = abs(bt[0] / t[0]) * 252 if t[0] else float('nan')   # Newey-West standard error of the annualised alpha
                row = dict(span=span, strategy=name, model=model, days=len(y), alpha_ann=bt[0] * 252, t_alpha=t[0], alpha_lo=bt[0] * 252 - 1.96 * se, alpha_hi=bt[0] * 252 + 1.96 * se, r2=r2)
                for c, v, tv in zip(cols, bt[1:], t[1:]): row[c] = v; row['t_' + c] = tv
                rows.append(row)
    O = pd.DataFrame(rows); O.to_csv(os.path.join(HERE, 'carhart.csv'), index=False); print(O.round(3).to_string())

if __name__ == '__main__':
    step = sys.argv[1] if len(sys.argv) > 1 else 'all'
    for name, f in [('curves', curves), ('wf', wf), ('pbo', pbo), ('stress', stress), ('carhart', carhart)]:
        if step in (name, 'all'): f()
