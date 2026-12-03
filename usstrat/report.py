"""Report for one policy (weekly / daily). Inputs: data/us_prices.json.gz, data/earnings.json. No parameter is fitted here.

Usage::

    python3 -m usstrat report                          # v3 (policy.json) -> dash/*.json (scheduled tasks, dashboard)
    python3 -m usstrat report policy_v4.json dash/v4   # v4 -> dash/v4/*.json (same files; v3 / v4 switch on the docs site)

Both paper portfolios start on v3's paper start (2025-10-27); a policy's own paper_start marks where its forward record
begins. Outputs: meta, market, picks, portfolio, trades (with P&L per trade), equity, stats (risk-free-adjusted Sharpe,
Sortino, Calmar, beta / alpha vs QQQ, a 70% QQQ + 30% T-bill benchmark) and attribution (P&L from stocks / QQQ / cash
interest)."""
import json, os, sys, numpy as np, pandas as pd
from .config import *
from .data import load
from .signals import decision_dates, sigma_at
from .rangemodel import ranges
from . import portfolio as PF, metrics as MX
from .policy import DEFAULT, current_picks
from .paths import ROOT, PRICES, root_path


def main(argv=None):
    """Run the job (argv: command-line arguments without the program name)."""
    argv = sys.argv[1:] if argv is None else list(argv)
    PR = json.load(open(root_path(argv[0]))) if len(argv) > 0 else DEFAULT; CAP = float(PR['capital'])
    O = root_path(argv[1] if len(argv) > 1 else 'dash'); os.makedirs(O, exist_ok=True)
    m, fr, fetched = load(PRICES); asof = fr['SPY'].index[-1]
    if PR.get('pit_rule'):   # v4: this year's representatives by the frozen point-in-time rule (display and orders only; the simulation reads the schedule)
        PR = {**PR, 'picks': current_picks(PR, fr, asof)}
    prev = [w for w in decision_dates(fr['SPY'].index) if w < asof][-1]
    r2 = lambda x: None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 2)
    r4 = lambda x: None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 4)
    try: EARN = json.load(open(os.path.join(ROOT, 'data', 'earnings.json')))['dates']
    except Exception: EARN = {}
    def ret(s, a, b): d = fr[s].C; return float(d.asof(b) / d.asof(a) - 1)
    ytd0 = pd.Timestamp(f'{asof.year - 1}-12-31'); m1 = asof - pd.Timedelta(days=30)
    def sim(a, b): return PF.simulate(fr, a, b, capital=CAP, PR=PR, rule=PR['exclude_rule'], select=PR['select'], weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'])
    def exits(c): ex = PR.get('exit_by_cat', {}).get(c, {}); return ex.get('tp_fixed', PR['tp_fixed']), ex.get('sl_fixed', PR['sl_fixed'])
    # market
    spyC = fr['SPY'].C; ma200 = float(spyC.rolling(200).mean().iloc[-1])
    lab = {'SPY': '标普500 ETF', 'QQQ': '纳指100 ETF', '^VIX': 'VIX 恐慌指数', '^TNX': '10年期美债收益率'}
    market = [dict(sym=s, label=l, last=r2(fr[s].Craw.iloc[-1]), wk=r4(ret(s, prev, asof)), m1=r4(ret(s, m1, asof)), ytd=r4(ret(s, ytd0, asof))) for s, l in lab.items()]
    # paper portfolio (sealed test since paper_start)
    E, P, Od = sim(PAPER, asof)
    last = Od[Od.t == Od.t.max()]; catn = {s: c for c, pk in PR['picks'].items() for s in pk}
    op = P[P.status == '持仓中'] if len(P) else P
    picks = []
    for c, pk in PR['picks'].items():
        for s in pk:
            d = fr[s]; sg = sigma_at(d, PR.get('sigma_key')); s0 = float(sg.iloc[-1]); P0 = float(d.C.iloc[-1])
            rg = ranges(P0, s0); B = P0 * np.exp(-PR['entry_a'] * s0 * np.sqrt(5)); tpf, slf = exits(c)
            o = last[last.s == s]; o = o.iloc[0] if len(o) else None
            rank = int(o['rank']) if o is not None and pd.notna(o.get('rank')) and pd.notna(o.get('shares')) and int(o['shares']) > 0 else None
            st = '—' if o is None else {'满仓跳过': '满仓暂停', '剔除暂停': '近一年亏损·暂停', '本周未入选': '本周未入选', '不交易·改用SPY': f"不交易（改持{PR.get('park', 'SPY')}）"}.get(o.status, f'推荐 第{rank}位' if rank else o.status)
            sh = int(o['shares']) if rank else 0
            mine = op[op.s == s] if len(op) else op
            e = (EARN.get(s) or '').split('/')[0]; dd = (pd.Timestamp(e) - asof).days if e else 99
            picks.append(dict(s=s, cn=PR['cn'].get(s, s), cat=int(c), catname=PR['catname'][c], traded=PR['cat_weight'].get(c, 0) > 0,
                              price=r2(d.Craw.iloc[-1]), wk=r4(ret(s, prev, asof)), m1=r4(ret(s, m1, asof)), ytd=r4(ret(s, ytd0, asof)), vol_ann=r4(s0 * np.sqrt(252)),
                              w_lo=r2(rg[5]['min10']), w_hi=r2(rg[5]['max90']), m_lo=r2(rg[21]['min10']), m_hi=r2(rg[21]['max90']), q_lo=r2(rg[63]['min10']), q_hi=r2(rg[63]['max90']),
                              status=st, rank=rank, buy=r2(B), tp=r2(B * (1 + tpf)), sl=r2(B * (1 - slf)), tp_pct=tpf, sl_pct=-slf, shares=sh, amount=r2(sh * B),
                              lots=int(len(mine)), pos_shares=int(mine.shares.sum()) if len(mine) else 0, pos_cost=r2(mine.cost.sum()) if len(mine) else 0.0,
                              pos_value=r2(sum(float(r.shares) * float(d.C.iloc[-1]) for _, r in mine.iterrows())) if len(mine) else 0.0,
                              earn=e or '—', earn_note=('下周发财报' if 1 <= dd <= 8 else '两周内发财报' if 8 < dd <= 15 else '')))
    st = PF.stats(E, CAP); mk = asof.strftime('%Y-%m')
    used = Od[(Od.t.dt.strftime('%Y-%m') == mk) & Od.get('rank').notna() & (Od.get('shares', 0) > 0)] if len(Od) else Od
    portfolio = [dict(start=str(PAPER.date()), capital=CAP, equity=r2(E.equity.iloc[-1]), cash=r2(E.cash.iloc[-1]), spy_core=r2(E.spy_core.iloc[-1]), spy_idle=r2(E.spy.iloc[-1]),
                      invested=r2(E.invested.iloc[-1]), n_open=int(len(op)), ret=r4(st['total']), maxdd=r4(st['maxdd']), interest=r2(E.attrs.get('interest', 0)),
                      next_total=r2(sum(x['amount'] for x in picks)), month_used=int(len(used)), monthly_max=PR['monthly_max'],
                      regime='标普在200日线上方' if spyC.iloc[-1] >= ma200 else '标普跌破200日线', paused='、'.join(x['s'] for x in picks if x['status'].startswith('近一年')) or '无')]
    trades = []
    for _, p in (P.sort_values('fill_date', ascending=False).iterrows() if len(P) else []):
        px = float(p.exit) if p.status != '持仓中' else float(fr[p.s].C.iloc[-1])
        trades.append(dict(id=f'{p.s}-{p.t.date()}', s=p.s, cn=PR['cn'].get(p.s, p.s), fill_date=str(p.fill_date.date()), buy=r2(p.buy), shares=int(p.shares), tp=r2(p.tp), sl=r2(p.sl),
                           status=p.status, exit_date=str(p.exit_date.date()) if p.status != '持仓中' else '—', exit=r2(px), ret=r4(px / p.buy - 1 - 0.001),
                           # P&L in USD after costs on both sides (0.05% each): realised for closed lots, at the latest close for open ones
                           pnl=r2(float(p.pnl) if p.status != '持仓中' and pd.notna(p.get('pnl')) else p.shares * px * (1 - PF.COST) - float(p.cost))))
    # long-run backtest curve and window statistics
    START = pd.Timestamp('2015-01-02')
    EL, _, _ = sim(START, asof); spy = spyC.reindex(EL.index).ffill()
    equity = [dict(date=str(d.date()), policy=r2(v), spy=r2(CAP * spy[d] / spy.iloc[0])) for d, v in EL.equity.items()]
    stats, attribution = [], []
    for name, a, b in [('训练期 2015-01 至 2025-10', START, CUTOFF), ('封存期·模拟盘（2025-10-27 起）', PAPER, asof)]:
        Ex, Px = (E, P) if a == PAPER else sim(a, b)[:2]
        bs, bq = PF.bench(fr, a, b, kind='SPY'), PF.bench(fr, a, b, kind='QQQ')
        bm = MX.blend(fr, Ex.index, 0.7) * CAP; bm = pd.DataFrame({'equity': bm, 'invested': bm})
        for who, X in [('策略', Ex), ('标普500', bs), ('纳指100', bq), ('70% QQQ + 30% 国库券', bm)]:
            x = PF.stats(X, CAP); m = MX.perf(X.equity, fr)
            stats.append(dict(id=f'{name}|{who}', window=name, who=who, total=r4(x['total']), cagr=r4(x['cagr']), vol=r4(x['vol']), maxdd=r4(x['maxdd']),
                              sharpe=r4(x['sharpe']), sharpe_rf=r4(m['sharpe_rf']), sortino=r4(m['sortino']),
                              calmar=r4(x['cagr'] / abs(x['maxdd'])) if x['maxdd'] < 0 else None,
                              beta_qqq=r4(m.get('beta_qqq')) if who != '纳指100' else 1.0, alpha_qqq=r4(m.get('alpha_qqq')) if who != '纳指100' else 0.0))
        at = MX.attribution(Ex, Px, fr, CAP, PF.COST)
        for part, lab in [('pnl_stocks', '个股交易'), ('pnl_qqq', 'QQQ（长期仓 + 闲置资金）'), ('pnl_interest', '现金利息')]:
            attribution.append(dict(id=f'{name}|{part}', window=name, part=lab, pnl=r2(at[part]), share=r4(at[part] / at['pnl_total']) if at['pnl_total'] else None))
        attribution.append(dict(id=f'{name}|total', window=name, part='合计', pnl=r2(at['pnl_total']), share=1.0))
    meta = [dict(asof=str(asof.date()), prev=str(prev.date()), fetched=fetched[:10], name=PR['name'], version=PR['version'], cutoff=PR['cutoff'], paper_start=PR['paper_start'],
                 trained_on=PR['trained_on'], note=PR['note'], per_cat=int(PR.get('per_cat', 1)), cap_single=PR.get('cap_single'), pit=bool(PR.get('pit_rule')), capital=CAP, weekly_k=PR['weekly_k'], monthly_max=PR['monthly_max'], max_positions=PR['max_positions'],
                 slot_mult=PR['slot_mult'], spy_frac=PR['spy_frac'], spy_sleeve=PR['spy_sleeve'], tp=PR['tp_fixed'], sl=PR['sl_fixed'],
                 tech_tp=exits('2')[0], tech_sl=exits('2')[1], semi_tp=exits('3')[0], semi_sl=exits('3')[1], park=PR.get('park', 'SPY'), cash_rate=PR.get('cash_rate'), hold=PR['hold'], entry_a=PR['entry_a'], excluded='、'.join(PR.get('excluded_names', [])))]
    for n, dta in dict(meta=meta, market=market, picks=picks, portfolio=portfolio, trades=trades, equity=equity, stats=stats, attribution=attribution).items():
        json.dump(dta, open(os.path.join(O, n + '.json'), 'w'), ensure_ascii=False)
    print(json.dumps(portfolio[0], ensure_ascii=False))
    for x in picks:
        if x['rank']: print('ORDER', x['rank'], x['s'], x['cn'], x['buy'], x['shares'], x['amount'], x['tp'], x['sl'], x['earn_note'])

if __name__ == '__main__':
    main()
