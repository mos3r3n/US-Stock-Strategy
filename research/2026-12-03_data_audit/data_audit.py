"""数据审计（2026-12-03，回应外部评估“Yahoo 价格可用但需审计”）。只读 data/us_prices.json.gz 和 dash/trades 的模拟，不改任何东西。
用法（项目根目录）：python3 research/2026-12-03_data_audit/data_audit.py
检查：
 1. 21 只代表股 + SPY/QQQ 的行情完整性：缺失交易日、重复日期、空值、零成交量。
 2. 异常跳动：单日涨跌超过 ±25%（复权后），以及复权因子（复权收盘 ÷ 原始收盘）单日变化超过 2%（可能是拆股或股息处理错误）。
 3. 复权口径对止损的影响：策略在“股息复权”后的价格上模拟止盈止损；真实账户看到的是原始价格，除息日会跳低。
    用原始价格重放 v3 训练期 + 封存期的每一笔交易，统计结果（止盈 / 止损 / 到期）改变的笔数。
结果写到本目录 audit_*.csv 和 summary.txt。"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = HERE
while not os.path.exists(os.path.join(ROOT, 'policy.json')): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from usstrat.data import load
from usstrat import portfolio as PF
m, fr, fetched = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))
PR = json.load(open(os.path.join(ROOT, 'policy.json')))
reps = [s for c in sorted(PR['picks']) for s in PR['picks'][c]]
cal = fr['SPY'].index; cal = cal[cal >= '2014-01-02']
out = []
rows = []
for s in reps + ['SPY', 'QQQ']:
    d = fr[s]; d = d[d.index >= '2014-01-02']
    f = d.C / d.Craw
    r = d.C.pct_change()
    miss = cal.difference(d.index); miss = miss[miss >= d.index[0]]
    jumps = r[r.abs() > 0.25]
    fj = (f / f.shift() - 1).abs(); fj = fj[fj > 0.02]
    rows.append(dict(s=s, first=str(d.index[0].date()), days=len(d), missing_days=len(miss), nan_close=int(d.C.isna().sum()),
                     zero_volume=int((d.V == 0).sum()), moves_gt25pct=len(jumps), factor_jumps_gt2pct=len(fj),
                     jump_dates=';'.join(f'{t.date()}:{v:+.0%}' for t, v in jumps.items())[:200],
                     factor_jump_dates=';'.join(f'{t.date()}:{v:.1%}' for t, v in fj.items())[:200]))
Q = pd.DataFrame(rows); Q.to_csv(os.path.join(HERE, 'audit_quality.csv'), index=False, encoding='utf-8-sig')
out.append('== 1-2 行情完整性与异常跳动 ==\n' + Q.drop(columns=['jump_dates', 'factor_jump_dates']).to_string(index=False))
odd = Q[(Q.moves_gt25pct > 0) | (Q.factor_jumps_gt2pct > 0) | (Q.missing_days > 0)]
if len(odd): out.append('\n需要看的：\n' + odd[['s', 'missing_days', 'jump_dates', 'factor_jump_dates']].to_string(index=False))

# 3) replay every v3 lot on raw (unadjusted-for-dividends) prices
def replay(P, start_note):
    chg = []; n = 0
    for _, p in P.iterrows():
        if p.status == '持仓中' and pd.isna(p.get('exit_date')): pass
        d = fr[p.s]; f = d.C / d.Craw
        fd = pd.Timestamp(p.fill_date); idx = d.index; i0 = idx.get_loc(fd)
        fill_raw = p.buy / f[fd]; tp_pct = p.tp / p.buy - 1; sl_pct = 1 - p.sl / p.buy
        tp_r, sl_r = fill_raw * (1 + tp_pct), fill_raw * (1 - sl_pct)
        Lr, Hr = d.L / f, d.H / f
        days = idx[i0:i0 + PR['hold'] + 1]; res = '到期平仓'; ex = None
        for j, k in enumerate(days):
            if Lr[k] <= sl_r: res = '止损'; ex = k; break
            if j > 0 and Hr[k] >= tp_r: res = '止盈'; ex = k; break
        if ex is None and len(days) < PR['hold'] + 1: res = '持仓中'
        n += 1
        orig = p.status if p.status != '移动止损' else '止损'
        if res != orig: chg.append(dict(s=p.s, fill=str(fd.date()), adjusted=orig, raw=res, adj_exit=str(pd.Timestamp(p.exit_date).date()) if pd.notna(p.exit_date) else '—',
                                        raw_exit=str(ex.date()) if ex is not None else '—', ret_adj=round(float(p.exit / p.buy - 1), 4)))
    return n, pd.DataFrame(chg)
for lab, a, b in [('训练期', '2015-01-02', PR['cutoff']), ('封存期', PR['paper_start'], str(cal[-1].date()))]:
    E, P, O = PF.simulate(fr, pd.Timestamp(a), pd.Timestamp(b), capital=90000., PR=PR, rule=PR['exclude_rule'], select=PR['select'], weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])
    n, C = replay(P, lab)
    C.to_csv(os.path.join(HERE, f'audit_rawprice_{lab}.csv'), index=False, encoding='utf-8-sig')
    out.append(f'\n== 3 {lab}：v3 共 {n} 笔，按原始价格重放后结果改变 {len(C)} 笔 ==')
    if len(C): out.append(C.groupby(['adjusted', 'raw']).size().to_string() + '\n' + C.head(12).to_string(index=False))
txt = '\n'.join(out); open(os.path.join(HERE, 'summary.txt'), 'w').write(txt + '\n'); print(txt)
