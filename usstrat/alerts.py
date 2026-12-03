"""Daily risk check for the frozen policy (run by run.sh after report.py). No parameter is changed.
usage: python3 daily_check.py [update.json.gz]   (argument kept for run.sh compatibility; not needed)
Checks: S&P 500 one-day drop / 200-day line / VIX; v3 paper-portfolio fills, exits and near-stop lots;
earnings within 3 days for traded representative stocks; this week's buy orders that meet an earnings date.
Writes dash/alerts.json (one row per alert, Chinese `msg` plus English `msg_en`; a '平安' (all clear) row when nothing triggered) and prints them.
context.py appends macro-release and volume reminders afterwards.
Usage: python3 -m usstrat check
"""
import sys
import json, os
import numpy as np, pandas as pd
from .data import load
from .config import *
from . import portfolio as PF
from .policy import DEFAULT
from .paths import ROOT, DASH, PRICES


def main(argv=None):
    """Run the job (argv: command-line arguments without the program name)."""
    argv = sys.argv[1:] if argv is None else list(argv)
    BASE = ROOT; O = DASH
    m, fr, fetched = load(PRICES); asof = fr['SPY'].index[-1]; prev = fr['SPY'].index[-2]
    PR1 = DEFAULT
    try: EARN = json.load(open(os.path.join(BASE, 'data', 'earnings.json')))['dates']
    except Exception: EARN = {}
    A = []
    def add(level, kind, s, msg, en='', **kw): A.append(dict(id=f'{kind}|{s}', level=level, kind=kind, s=s, msg=msg, msg_en=en, asof=str(asof.date()), **kw))
    pct = lambda x: f'{x:+.1%}'
    EXIT_EN = {'止盈': 'take profit', '止损': 'stop loss', '移动止损': 'trailing stop', '到期平仓': 'time exit'}
    # 1) market
    spy = fr['SPY']; r = float(spy.Craw.iloc[-1] / spy.Craw.iloc[-2] - 1); ma = float(spy.C.rolling(200).mean().iloc[-1]); ma_p = float(spy.C.rolling(200).mean().iloc[-2])
    if r <= -0.03: add('高', '大盘急跌', 'SPY', f'标普500 ETF 单日 {pct(r)}，收 {spy.Craw.iloc[-1]:.2f}', f'SPY {pct(r)} in one day, closed at {spy.Craw.iloc[-1]:.2f}')
    below, below_p = spy.C.iloc[-1] < ma, spy.C.iloc[-2] < ma_p
    if below and not below_p: add('高', '跌破200日线', 'SPY', f'标普500 ETF 收盘跌破200日线（{ma:.2f}），（本策略不因此减仓，仅提示）', f'SPY closed below its 200-day average ({ma:.2f}); reminder only, the strategy does not cut positions')
    elif below_p and not below: add('中', '站回200日线', 'SPY', f'标普500 ETF 收盘重新站上200日线（{ma:.2f}）', f'SPY closed back above its 200-day average ({ma:.2f})')
    vix = fr['^VIX'].Craw; v, vp = float(vix.iloc[-1]), float(vix.iloc[-2])
    if v >= 30 or v / vp - 1 >= 0.30: add('高' if v >= 30 else '中', 'VIX飙升', '^VIX', f'VIX 收 {v:.2f}（前一日 {vp:.2f}）', f'VIX closed at {v:.2f} (previous day {vp:.2f})')
    # 2) simulated portfolios: fills and exits on the latest day
    for lab, PR in [('模拟盘', PR1)]:
        E, P, Od = PF.simulate(fr, PAPER, asof, capital=float(PR['capital']), PR=PR, rule=PR['exclude_rule'], select=PR['select'], weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])
        if not len(P): continue
        for _, p in P[P.fill_date == asof].iterrows():
            add('中', f'{lab}模拟成交', p.s, f'{lab}模拟组合 {PR["cn"].get(p.s, p.s)}({p.s}) 限价 {p.buy:.2f} 成交 {int(p.shares)} 股，止盈 {p.tp:.2f}，止损 {p.sl:.2f}', f'paper portfolio: {p.s} limit {p.buy:.2f} filled, {int(p.shares)} shares, take profit {p.tp:.2f}, stop {p.sl:.2f}')
        for _, p in P[(P.exit_date == asof) & (P.status != '持仓中')].iterrows():
            add('高' if p.status in ('止损', '移动止损') else '中', f'{lab}模拟{p.status}', p.s, f'{lab}模拟组合 {PR["cn"].get(p.s, p.s)}({p.s}) {p.status}，{p.exit:.2f} 卖出（买入 {p.buy:.2f}，{pct(p.exit / p.buy - 1)}）', f'paper portfolio: {p.s} {EXIT_EN.get(p.status, p.status)}, sold at {p.exit:.2f} (bought {p.buy:.2f}, {pct(p.exit / p.buy - 1)})')
        for _, p in P[P.status == '持仓中'].iterrows():
            px = float(fr[p.s].C.iloc[-1])
            if px <= p.sl * 1.02: add('中', f'{lab}接近止损', p.s, f'{lab}模拟组合 {PR["cn"].get(p.s, p.s)}({p.s}) 收 {px:.2f}，距止损 {p.sl:.2f} 不到 2%', f'paper portfolio: {p.s} closed at {px:.2f}, within 2% of its stop {p.sl:.2f}')
    # 3) earnings within 1-3 days for the stocks the strategy trades
    watch = {s for c, pk in PR1['picks'].items() if PR1['cat_weight'].get(c, 0) > 0 for s in pk}
    for s in sorted(watch):
        e = (EARN.get(s) or '').split('/')[0]
        if not e: continue
        d = (pd.Timestamp(e) - asof).days
        if 1 <= d <= 3: add('中', '财报临近', s, f'{PR1["cn"].get(s, s)}({s}) {e} 发财报', f'{s} reports earnings on {e}')
    # 4) this week's strategy buy orders (dash/picks.json from report.py) whose stock reports within 7 days
    try: PK = [x for x in json.load(open(os.path.join(O, 'picks.json'))) if x.get('rank')]
    except Exception: PK = []
    for b in PK:
        e = (EARN.get(b['s']) or '').split('/')[0]
        if e and 1 <= (pd.Timestamp(e) - asof).days <= 7:
            add('中', '买单遇财报', b['s'], f"本周策略买单 {b['cn']}({b['s']}) {b['shares']} 股 @{b['buy']} 在 {e} 财报前后有效；规则不因财报跳过（回测里跳过反而少赚），止损单遇跳空可能以更差价格成交",
                f"this week's order {b['s']} {b['shares']} shares @{b['buy']} is live around its {e} earnings; the rule does not skip earnings (skipping earned less in the backtest); a gap can fill the stop at a worse price")
    if not A: add('无', '平安', '—', f'{asof.date()} 收盘后未触发任何风险提示', f'no alerts after the {asof.date()} close')
    json.dump(A, open(os.path.join(O, 'alerts.json'), 'w'), ensure_ascii=False)
    for a in A: print(a['level'], a['kind'], a['msg'])

if __name__ == '__main__':
    main()
