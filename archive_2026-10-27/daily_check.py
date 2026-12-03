"""Daily risk check (after weekly.sh has merged the latest prices). No parameter is changed.
usage: python3 daily_check.py [update.json.gz]   (the update file supplies prices of held tickers outside the universe)
Writes dash/alerts.json (one row per alert; an 'ok' row when nothing triggered) and prints them."""
import json, os, sys, gzip, csv, datetime as dt
import numpy as np, pandas as pd
from load import load; from config import *
import portfolio as PF, live
BASE = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(BASE, 'dash')
m, fr, fetched = load(os.path.join(BASE, 'data', 'us_prices.json.gz')); asof = fr['SPY'].index[-1]; prev = fr['SPY'].index[-2]
UPD = json.load(gzip.open(sys.argv[1])) if len(sys.argv) > 1 and sys.argv[1].endswith('.gz') else ({} if len(sys.argv) < 2 else json.load(open(sys.argv[1])))
PR1 = live.PR; PR2 = json.load(open(os.path.join(BASE, 'params_v2.json')))
try: EARN = json.load(open(os.path.join(BASE, 'data', 'earnings.json')))['dates']
except Exception: EARN = {}
ALIAS = {'GOOG': 'GOOGL', 'BRK.B': 'BRK-B'}
A = []
def add(level, kind, s, msg, **kw): A.append(dict(id=f'{kind}|{s}', level=level, kind=kind, s=s, msg=msg, asof=str(asof.date()), **kw))
pct = lambda x: f'{x:+.1%}'
# 1) market
spy = fr['SPY']; r = float(spy.Craw.iloc[-1] / spy.Craw.iloc[-2] - 1); ma = float(spy.C.rolling(200).mean().iloc[-1]); ma_p = float(spy.C.rolling(200).mean().iloc[-2])
if r <= -0.03: add('高', '大盘急跌', 'SPY', f'标普500 ETF 单日 {pct(r)}，收 {spy.Craw.iloc[-1]:.2f}')
below, below_p = spy.C.iloc[-1] < ma, spy.C.iloc[-2] < ma_p
if below and not below_p: add('高', '跌破200日线', 'SPY', f'标普500 ETF 收盘跌破200日线（{ma:.2f}），现行版本新单按规则减半')
elif below_p and not below: add('中', '站回200日线', 'SPY', f'标普500 ETF 收盘重新站上200日线（{ma:.2f}）')
vix = fr['^VIX'].Craw; v, vp = float(vix.iloc[-1]), float(vix.iloc[-2])
if v >= 30 or v / vp - 1 >= 0.30: add('高' if v >= 30 else '中', 'VIX飙升', '^VIX', f'VIX 收 {v:.2f}（前一日 {vp:.2f}）')
# 2) simulated portfolios: fills and exits on the latest day
for lab, PR in [('现行', PR1), ('v2', PR2)]:
    E, P, Od = PF.simulate(fr, HOLD6, asof, PR=PR, rule=PR['exclude_rule'], select=PR['select'], weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])
    if not len(P): continue
    for _, p in P[P.fill_date == asof].iterrows():
        add('中', f'{lab}模拟成交', p.s, f'{lab}模拟组合 {PR["cn"].get(p.s, p.s)}({p.s}) 限价 {p.buy:.2f} 成交 {int(p.shares)} 股，止盈 {p.tp:.2f}，止损 {p.sl:.2f}')
    for _, p in P[(P.exit_date == asof) & (P.status != '持仓中')].iterrows():
        add('高' if p.status in ('止损', '移动止损') else '中', f'{lab}模拟{p.status}', p.s, f'{lab}模拟组合 {PR["cn"].get(p.s, p.s)}({p.s}) {p.status}，{p.exit:.2f} 卖出（买入 {p.buy:.2f}，{pct(p.exit / p.buy - 1)}）')
    for _, p in P[P.status == '持仓中'].iterrows():
        px = float(fr[p.s].C.iloc[-1])
        if px <= p.sl * 1.02: add('中', f'{lab}接近止损', p.s, f'{lab}模拟组合 {PR["cn"].get(p.s, p.s)}({p.s}) 收 {px:.2f}，距止损 {p.sl:.2f} 不到 2%')
# 3) real holdings
hp = os.path.join(BASE, 'data', 'holdings.csv')
if os.path.exists(hp):
    for h in csv.DictReader(open(hp, encoding='utf-8-sig')):
        t = h['ticker'].strip().upper(); s = ALIAS.get(t, t); cost = float(h['cost'])
        if s in fr: c = fr[s].Craw; last, lastp = float(c.iloc[-1]), float(c.iloc[-2])
        elif t in UPD.get('data', {}):
            cc = [x for x in UPD['data'][t]['c'] if x is not None]
            if len(cc) < 2: continue
            last, lastp = cc[-1], cc[-2]
        else: continue
        dr = last / lastp - 1
        if dr <= -0.05: add('高', '持仓急跌', t, f'持仓 {h["name"]}({t}) 单日 {pct(dr)}，收 {last:.2f}（成本 {cost:.2f}）')
        if s in fr:
            sl, tp = cost * (1 - PR1['sl_fixed']), cost * (1 + PR1['tp_fixed'])
            if last <= sl and lastp > sl: add('高', '持仓跌破止损参考', t, f'持仓 {h["name"]}({t}) 收 {last:.2f}，跌破止损参考 {sl:.2f}（成本 {cost:.2f} −10%）')
            if last >= tp and lastp < tp: add('中', '持仓达到止盈参考', t, f'持仓 {h["name"]}({t}) 收 {last:.2f}，达到止盈参考 {tp:.2f}（成本 +15%）')
# 4) earnings in the next trading day or two
held = set()
if os.path.exists(hp): held = {ALIAS.get(h['ticker'].strip().upper(), h['ticker'].strip().upper()) for h in csv.DictReader(open(hp, encoding='utf-8-sig'))}
watch = set(sum(PR1['picks'].values(), [])) | set(sum(PR2['picks'].values(), [])) | held
for s in sorted(watch):
    e = (EARN.get(s) or '').split('/')[0]
    if not e: continue
    d = (pd.Timestamp(e) - asof).days
    if 1 <= d <= 3: add('中', '财报临近', s, f'{PR1["cn"].get(s, s)}({s}) {e} 发财报' + ('（你持有）' if s in held else ''))
if not A: add('无', '平安', '—', f'{asof.date()} 收盘后未触发任何风险提示')
json.dump(A, open(os.path.join(O, 'alerts.json'), 'w'), ensure_ascii=False)
for a in A: print(a['level'], a['kind'], a['msg'])
