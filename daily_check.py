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
PR1 = live.PR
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
if below and not below_p: add('高', '跌破200日线', 'SPY', f'标普500 ETF 收盘跌破200日线（{ma:.2f}），（本策略不因此减仓，仅提示）')
elif below_p and not below: add('中', '站回200日线', 'SPY', f'标普500 ETF 收盘重新站上200日线（{ma:.2f}）')
vix = fr['^VIX'].Craw; v, vp = float(vix.iloc[-1]), float(vix.iloc[-2])
if v >= 30 or v / vp - 1 >= 0.30: add('高' if v >= 30 else '中', 'VIX飙升', '^VIX', f'VIX 收 {v:.2f}（前一日 {vp:.2f}）')
# 2) simulated portfolios: fills and exits on the latest day
for lab, PR in [('模拟盘', PR1)]:
    E, P, Od = PF.simulate(fr, PAPER, asof, capital=float(PR['capital']), PR=PR, rule=PR['exclude_rule'], select=PR['select'], weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])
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
            ex = PR1.get('exit_by_cat', {}).get(str(PR1['cats'].get(s, '')), {}); TPf, SLf = ex.get('tp_fixed', PR1['tp_fixed']), ex.get('sl_fixed', PR1['sl_fixed'])
            sl, tp = cost * (1 - SLf), cost * (1 + TPf)
            if not os.path.exists(os.path.join(O, 'real_lots.json')):   # fallback when lots are unknown: average-cost reference
                if last <= sl and lastp > sl: add('高', '持仓跌破止损参考', t, f'持仓 {h["name"]}({t}) 收 {last:.2f}，跌破止损参考 {sl:.2f}（成本 {cost:.2f} −{SLf:.0%}）')
                if last >= tp and lastp < tp: add('中', '持仓达到止盈参考', t, f'持仓 {h["name"]}({t}) 收 {last:.2f}，达到止盈参考 {tp:.2f}（成本 +{TPf:.0%}）')
# 4) earnings in the next trading day or two
held = set()
if os.path.exists(hp): held = {ALIAS.get(h['ticker'].strip().upper(), h['ticker'].strip().upper()) for h in csv.DictReader(open(hp, encoding='utf-8-sig'))}
watch = {s for c, pk in PR1['picks'].items() if PR1['cat_weight'].get(c, 0) > 0 for s in pk} | held
for s in sorted(watch):
    e = (EARN.get(s) or '').split('/')[0]
    if not e: continue
    d = (pd.Timestamp(e) - asof).days
    if 1 <= d <= 3: add('中', '财报临近', s, f'{PR1["cn"].get(s, s)}({s}) {e} 发财报' + ('（你持有）' if s in held else ''))
# 5) real account, lot by lot (dash/real_lots.json from real_policy.py): lots that hit their stop / take-profit /
#    63-day limit on the latest day -> concrete action; plus the strategy's own buy orders whose stock reports soon
try:
    RL = json.load(open(os.path.join(O, 'real_lots.json'))); RB = json.load(open(os.path.join(O, 'real_buys.json')))
    RP = json.load(open(os.path.join(O, 'real_plan.json')))[0]
except Exception: RL, RB, RP = [], [], {}
for r in RL:
    if r.get('today') == '止损': add('高', '真实持仓触及止损', r['id'], f"{r['name']}({r['ticker']}) {r['qty']:g} 股（{r['buy_date']} 买入 @{r['buy']}）触及止损 {r['sl']}，按规则卖出这 {r['qty']:g} 股（现价 {r['price']}）")
    elif r.get('today') == '止盈': add('中', '真实持仓触及止盈', r['id'], f"{r['name']}({r['ticker']}) {r['qty']:g} 股（买入 @{r['buy']}）触及止盈 {r['tp']}，按规则卖出这 {r['qty']:g} 股")
    elif r.get('today') == '到期': add('中', '真实持仓到期', r['id'], f"{r['name']}({r['ticker']}) {r['qty']:g} 股（买入 @{r['buy']}）已持有满 {PR1['hold']} 个交易日，按规则收盘前卖出")
pend = [r for r in RL if r['action'].startswith('卖出') and not r.get('today')]
if pend and asof.weekday() == 0:   # once a week: lots the rules say should already have been sold
    add('中', '待处理卖出', 'lots', f"仍有 {len(pend)} 批持仓按规则应卖出（合计约 ${sum(r['value'] or 0 for r in pend):,.0f}），见仪表板“真实账户”")
for b in RB:
    e = (EARN.get(b['s']) or '').split('/')[0]
    if e and 1 <= (pd.Timestamp(e) - asof).days <= 7:
        add('中', '买单遇财报', b['s'], f"本周策略买单 {b['cn']}({b['s']}) {b['shares']} 股 @{b['buy']} 在 {e} 财报前后有效；规则不因财报跳过（回测里跳过反而少赚），止损单可能因跳空以更差价格成交")
if not A: add('无', '平安', '—', f'{asof.date()} 收盘后未触发任何风险提示')
json.dump(A, open(os.path.join(O, 'alerts.json'), 'w'), ensure_ascii=False)
for a in A: print(a['level'], a['kind'], a['msg'])
