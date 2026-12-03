"""单股上限（v4 候选）研究脚本 —— 只读 policy.json，不改它。
用法（在 us_strategy 目录里）：  python3 research_v4_cap_2026-12-03/cap_test.py
挑选只看训练期三段（2015–18、2019–22、2023–2025.10.24）平均夏普，和 v3 的挑选方法一致；
封存期（2025-10-27 起）结果只作参考，不参与挑选。结果写到本目录 results.csv。"""
import os, sys, copy, time, types, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import numpy as np, pandas as pd
import warnings; warnings.filterwarnings('ignore')
from load import load
import live, portfolio as PF

# 在内存里给 portfolio.simulate 加两个开关：PERCAT（每类每周最多几只）和 CAPW（单股占净值上限，按下单时计算）
src = open(os.path.join(ROOT, 'portfolio.py')).read()
a = "if select!='all' and catn[s] in usedc: continue"
b = "r=live.track(d,day,sn[s],PRs); amt=min(slot,max(avail+spy_sh*float(spyC.asof(day))*(1-COST),0)); sh=int(amt//r['buy'])"
assert a in src and b in src, 'portfolio.py 已变化，脚本需要更新'
src = src.replace(a, "if select!='all' and sum(1 for x in chosen if catn[x]==catn[s])>=PERCAT: continue")
src = src.replace(b, """r=live.track(d,day,sn[s],PRs); amt=min(slot,max(avail+spy_sh*float(spyC.asof(day))*(1-COST),0))
                if CAPW<1:
                    pxs=float(spyC.asof(day)); eqnow=cash+(spy_sh+core_sh)*pxs+sum(p['shares']*float(C[p['s']].asof(day)) for p in openp)
                    expo=sum(p['shares']*float(C[s].asof(day)) for p in openp if p['s']==s)+sum(o['cost'] for o in pending if o['s']==s)+sum(v['amt'] for k,v in reserved.items() if k[0]==s)
                    amt=min(amt,max(CAPW*eqnow-expo,0))
                sh=int(amt//r['buy'])""")
M = types.ModuleType('pf_v4'); M.__dict__.update(PERCAT=1, CAPW=1.0); exec(compile(src, 'pf_v4', 'exec'), M.__dict__)

m, fr, _ = load(os.path.join(ROOT, 'data', 'us_prices.json.gz')); PR0 = live.PR
SEGS = {'训练1 2015-18': ('2015-01-02', '2018-12-31'), '训练2 2019-22': ('2019-01-01', '2022-12-31'),
        '训练3 2023-25.10': ('2023-01-01', PR0['cutoff']), '训练全段': ('2015-01-02', PR0['cutoff']),
        '封存期(仅参考)': (PR0['paper_start'], str(fr['SPY'].index[-1].date()))}

def maxw(P, E):
    if not len(P): return 0.0
    P = P.copy(); P['fd'] = pd.to_datetime(P.fill_date); P['ed'] = pd.to_datetime(P.exit_date); out = 0.0
    for d in E.index[::3]:
        o = P[(P.fd <= d) & (P.ed.isna() | (P.ed > d))]
        if len(o): out = max(out, max((g.shares * fr[s].C.asof(d)).sum() for s, g in o.groupby('s')) / E.equity.asof(d))
    return out

def run(seg, capw, percat, slot_mult):
    M.CAPW, M.PERCAT = capw, percat; PR = copy.deepcopy(PR0); PR['slot_mult'] = slot_mult
    a, b = SEGS[seg]
    E, P, O = M.simulate(fr, pd.Timestamp(a), pd.Timestamp(b), capital=90000.0, PR=PR, rule=PR['exclude_rule'],
                         select=PR['select'], weekly_k=PR['weekly_k'] * percat, monthly_max=PR['monthly_max'] * percat)
    s = PF.stats(E)
    return dict(seg=seg, capw=capw, percat=percat, slot_mult=slot_mult, total=s['total'], cagr=s['cagr'], vol=s['vol'],
                maxdd=s['maxdd'], sharpe=s['sharpe'], util=s['util'], trades=len(P), max_single=maxw(P, E))

if __name__ == '__main__':
    grid = [(c, k, sm) for c in [1.0, 0.25, 0.20, 0.15, 0.12, 0.10] for k in [1, 2] for sm in [2.0, 3.0]]
    rows = []; t0 = time.time()
    for seg in SEGS:
        for c, k, sm in grid:
            r = run(seg, c, k, sm); rows.append(r)
            print(f"{time.time()-t0:6.0f}s {seg:14s} 上限{c:>4} 每类{k} 倍数{sm} 年化{r['cagr']:+.1%} 回撤{r['maxdd']:.1%} 夏普{r['sharpe']:.2f} 单股最高{r['max_single']:.0%}", flush=True)
    R = pd.DataFrame(rows); R.to_csv(os.path.join(HERE, 'results.csv'), index=False, encoding='utf-8-sig')
    tr = R[R.seg.str.startswith('训练') & (R.seg != '训练全段')].groupby(['capw', 'percat', 'slot_mult']).agg(
        avg_sharpe=('sharpe', 'mean'), min_sharpe=('sharpe', 'min'), worst_dd=('maxdd', 'min')).reset_index()
    print(tr.sort_values('avg_sharpe', ascending=False).to_string(index=False))
