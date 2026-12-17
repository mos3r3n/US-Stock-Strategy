"""Daily and weekly summaries for the docs site (Chinese docs/summaries/, English docs/en/summaries/).

Reads only files the pipeline already wrote (dash/*.json, dash/v4/*.json, data/us_prices.json.gz, data/earnings.json);
changes no parameter and feeds nothing back into the strategy. Run after run.sh (run.sh calls it last):

    python3 tools/summaries.py            # daily page for the latest data date + the page of its week
    python3 tools/summaries.py --week 2026-12-11   # (re)build the weekly page of the week containing that date

Writes
  data/summary_log/<date>.json            snapshot of the day's alerts and key numbers (the weekly page lists the
                                          alerts of each day from these, because dash/alerts.json only holds today's)
  docs/summaries/daily/<date>.md          docs/en/summaries/daily/<date>.md
  docs/summaries/weekly/<YYYY>-W<ww>.md   docs/en/summaries/weekly/<YYYY>-W<ww>.md   (rewritten on every run of that
                                          week, marked "in progress" until the week's last trading day is in the data)
Each page is rebuilt from the data, so running it twice gives the same result.
"""
import argparse, datetime as dt, gzip, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASH, DATA = os.path.join(ROOT, 'dash'), os.path.join(ROOT, 'data')
LOG = os.path.join(DATA, 'summary_log')
OUT = {'zh': os.path.join(ROOT, 'docs', 'summaries'), 'en': os.path.join(ROOT, 'docs', 'en', 'summaries')}


def J(*p, default=None):
    f = os.path.join(DASH, *p)
    if not os.path.exists(f): return default
    with open(f, encoding='utf-8') as fh: return json.load(fh)


def one(x):  # dash files are lists of one row for single records
    return (x[0] if isinstance(x, list) and x else x) or {}


# ---------- formatting ----------
def pct(x, d=1):
    return '—' if x is None else f'{x * 100:+.{d}f}%'

def pct0(x, d=1):
    return '—' if x is None else f'{x * 100:.{d}f}%'

def money(x):
    return '—' if x is None else f'{x:,.0f}'

def num(x, d=2):
    return '—' if x is None else f'{x:,.{d}f}'

def table(head, rows):
    if not rows: return ''
    out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    out += ['| ' + ' | '.join('' if c is None else str(c) for c in r) + ' |' for r in rows]
    return '\n'.join(out) + '\n'

WD = {'zh': '一二三四五六日', 'en': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']}
def wday(d, lang):
    w = dt.date.fromisoformat(d).weekday()
    return ('周' + WD['zh'][w]) if lang == 'zh' else WD['en'][w]

LEVEL = {'高': 'High', '中': 'Medium', '低': 'Low', '平安': 'All clear'}
LEVEL_ORDER = {'高': 0, '中': 1, '低': 2, '平安': 3}
STATUS = {'持仓中': 'open', '止损': 'stop loss', '止盈': 'take profit', '到期': 'time exit', '到期卖出': 'time exit',
          '待挂单': 'to place', '运行中': 'running'}
REGIME = {'标普跌破200日线': 'S&P 500 below its 200-day line', '正常': 'normal'}
MKT_EN = {'SPY': 'S&P 500 ETF', 'QQQ': 'Nasdaq-100 ETF', '^VIX': 'VIX', '^TNX': '10-year Treasury yield'}
KIND_EN = {'pce': 'PCE prices', 'cpi': 'CPI', 'nfp': 'Nonfarm payrolls', 'fomc': 'FOMC rate decision'}

def tr(s, m, lang):
    return s if lang == 'zh' or s is None else m.get(s, s)

L = {
 'zh': dict(daily='每日小结', weekly='周小结', asof='数据截至美股 {d} 收盘', policy='在用策略 {v}（冻结），v4 为并行候选',
            gen='由 tools/summaries.py 从 dash/*.json 生成', key='要点', alerts='风险提示', market='大盘',
            paper='模拟盘（9 万美元起，2025-10-27 开始）', fills='当日成交', orders='待挂限价买单', paused='暂停买入',
            calendar='近期日程', volume='放量（量比 ≥ 2）', none_alert='无风险提示（平安）。', none='无。',
            h_alert=['级别', '类别', '内容'], h_mkt=['指标', '收盘', '当日', '近一周', '近一月', '今年'],
            h_pap=['版本', '净值', '当日', '累计', '最大回撤', '现金', 'QQQ', '个股持仓'],
            h_fill=['版本', '类型', '代码', '名称', '价格', '股数', '收益', '盈亏（美元）'],
            h_ord=['版本', '排序', '代码', '名称', '限价', '股数', '金额', '止盈', '止损', '财报'],
            h_cal=['日期', '事项', '说明'], h_vol=['代码', '名称', '收盘', '当日', '量比', '提示'],
            buy='买入', sell='卖出', sma='标普 500 ETF 收于 {c}，200 日均线 {m}（{side}，相差 {g}）。',
            above='在均线上方', below='在均线下方', regime='模拟盘市况：{r}。',
            disclaimer='宏观与成交量只作参考，不改变策略规则。仅供研究参考，不构成投资建议。',
            k_mkt='标普 500 ETF {spy}（{sd}），纳指 100 ETF {qqq}（{qd}），VIX {vix}。',
            k_pap='v3 模拟盘净值 {e}（当日 {d}，累计 {r}）；v4 净值 {e4}（当日 {d4}，累计 {r4}）。',
            k_alert='{n} 条高/中级提示，见下方。', k_noalert='没有高/中级提示。',
            earn='财报 {d}', earn_cal='{s} {n} 发财报', w_title='{y} 年第 {w} 周（{a} 至 {b}）',
            w_prog='本周尚未结束，数据截至 {d}，之后的运行会更新本页。', w_perf='本周表现', w_days='每日变化',
            w_trades='本周成交', w_alerts='本周风险提示', w_end='周末状态', w_latest='最新状态', w_next='下周日程', w_daily='本周每日小结',
            h_wperf=['项目', '上周末', '本周末', '本周变化'], h_wday=['日期', '标普 500 ETF', '纳指 100 ETF', 'VIX', 'v3 模拟盘', 'v4 模拟盘'],
            h_walert=['日期', '级别', '类别', '内容'], w_noalog='本周还没有提示记录（记录从 2026-12-16 起保存）。',
            w_real='本周已平仓 {n} 笔，实现盈亏 {p} 美元。', lvl=lambda x: x, v3='v3 模拟盘', v4='v4 模拟盘',
            in_week='所在周：[第 {w} 周小结](../weekly/{f}.md)', idx_daily='每日小结', idx_weekly='周小结'),
 'en': dict(daily='Daily summary', weekly='Weekly summary', asof='Data as of the US close on {d}',
            policy='Policy in use: {v} (frozen); v4 runs alongside as a candidate', gen='Generated by tools/summaries.py from dash/*.json',
            key='Key points', alerts='Risk alerts', market='Market', paper='Paper portfolios ($90k, from 2025-10-27)',
            fills="Today's fills and exits", orders='Pending limit buys', paused='Buying paused', calendar='Coming up',
            volume='Heavy volume (ratio ≥ 2)', none_alert='No alerts (all clear).', none='None.',
            h_alert=['Level', 'Type', 'Message'], h_mkt=['Indicator', 'Close', 'Day', '1 week', '1 month', 'YTD'],
            h_pap=['Version', 'Equity', 'Day', 'Since start', 'Max drawdown', 'Cash', 'QQQ', 'Stock lots'],
            h_fill=['Version', 'Side', 'Ticker', 'Name', 'Price', 'Shares', 'Return', 'P&L ($)'],
            h_ord=['Version', 'Rank', 'Ticker', 'Name', 'Limit', 'Shares', 'Amount', 'Take profit', 'Stop', 'Earnings'],
            h_cal=['Date', 'Event', 'Note'], h_vol=['Ticker', 'Name', 'Close', 'Day', 'Volume ratio', 'Flag'],
            buy='buy', sell='sell', sma='SPY closed at {c}; 200-day average {m} ({side}, {g}).',
            above='above', below='below', regime='Paper-portfolio regime: {r}.',
            disclaimer='Macro and volume data are for reference only and do not change the rules. For research only, not investment advice.',
            k_mkt='SPY {spy} ({sd}), QQQ {qqq} ({qd}), VIX {vix}.',
            k_pap='v3 paper equity {e} (day {d}, since start {r}); v4 {e4} (day {d4}, since start {r4}).',
            k_alert='{n} high/medium alert(s), listed below.', k_noalert='No high or medium alerts.',
            earn='earnings {d}', earn_cal='{s} reports earnings', w_title='{y} week {w} ({a} to {b})',
            w_prog='The week is not over: data to {d}; later runs update this page.', w_perf='The week', w_days='Day by day',
            w_trades="This week's fills and exits", w_alerts="This week's alerts", w_end='State at the end of the week', w_latest='Latest state',
            w_next='Next week', w_daily='Daily summaries this week',
            h_wperf=['Item', 'Previous week end', 'This week end', 'Change'], h_wday=['Date', 'SPY', 'QQQ', 'VIX', 'v3 paper', 'v4 paper'],
            h_walert=['Date', 'Level', 'Type', 'Message'], w_noalog='No alerts recorded for this week yet (kept from 2026-12-16 on).',
            w_real='{n} position(s) closed this week, realized P&L ${p}.', lvl=lambda x: LEVEL.get(x, x),
            v3='v3 paper', v4='v4 paper', in_week='Week: [week {w} summary](../weekly/{f}.md)', idx_daily='Daily summaries', idx_weekly='Weekly summaries'),
}


# ---------- data ----------
def load_prices():
    f = os.path.join(DATA, 'us_prices.json.gz')
    with gzip.open(f, 'rt', encoding='utf-8') as fh: d = json.load(fh)['data']
    out = {}
    for s in ('SPY', 'QQQ', '^VIX', '^TNX'):
        x = d.get(s)
        if not x: continue
        days = [dt.datetime.fromtimestamp(t, dt.timezone(dt.timedelta(hours=-5))).date().isoformat() for t in x['t']]
        out[s] = {k: v for k, v in zip(days, x['c']) if v is not None}
    return out

def close_on_or_before(series, day):
    ks = [k for k in series if k <= day]
    return (max(ks), series[max(ks)]) if ks else (None, None)

def prev_close(series, day):
    ks = [k for k in series if k < day]
    return series[max(ks)] if ks else None

def sma(series, day, n=200):
    ks = sorted(k for k in series if k <= day)[-n:]
    return sum(series[k] for k in ks) / len(ks) if len(ks) == n else None

def curve_map():
    return {r['date']: r for r in (J('v4_curve.json', default=[]) or [])}

def curve_change(cm, key, day, prev_day=None):
    """Change of a cumulative-return series from prev_day's (or the previous row's) close to day's close."""
    ks = sorted(cm)
    if day not in cm: return None
    if prev_day is None:
        i = ks.index(day)
        if i == 0: return None
        prev_day = ks[i - 1]
    if prev_day not in cm: return None
    a, b = cm[prev_day].get(key), cm[day].get(key)
    return None if a is None or b is None else (1 + b) / (1 + a) - 1

def earnings_dates():
    f = os.path.join(DATA, 'earnings.json')
    if not os.path.exists(f): return {}
    with open(f, encoding='utf-8') as fh: return json.load(fh).get('dates', {})


# ---------- sections ----------
def sec_alerts(alerts, lang, t):
    al = sorted(alerts or [], key=lambda a: LEVEL_ORDER.get(a.get('level'), 9))
    al = [a for a in al if a.get('level') != '平安']
    if not al: return t['none_alert'] + '\n'
    return table(t['h_alert'], [[t['lvl'](a['level']), a.get('kind', '') if lang == 'zh' else a.get('kind_en', a.get('s', '')),
                                 a['msg'] if lang == 'zh' else a.get('msg_en', a['msg'])] for a in al])

def sec_market(day, P, lang, t):
    mk = J('market.json', default=[]) or []
    rows = []
    for m in mk:
        s = m['sym']; ser = P.get(s, {})
        c = ser.get(day); pc = prev_close(ser, day)
        dchg = (c / pc - 1) if c and pc else None
        label = m['label'] if lang == 'zh' else MKT_EN.get(s, s)
        rows.append([f'{label} ({s})', num(m['last']), pct(dchg, 2), pct(m.get('wk')), pct(m.get('m1')), pct(m.get('ytd'))])
    out = table(t['h_mkt'], rows)
    spy = P.get('SPY', {}); c = spy.get(day); m200 = sma(spy, day)
    if c and m200:
        out += '\n' + t['sma'].format(c=num(c), m=num(m200), side=t['above'] if c >= m200 else t['below'], g=pct(c / m200 - 1)) + '\n'
    reg = one(J('portfolio.json')).get('regime')
    if reg: out += '\n' + t['regime'].format(r=tr(reg, REGIME, lang)) + '\n'
    return out

def paper_rows(day, cm, lang, t):
    rows = []
    for ver, pf in (('v3', one(J('portfolio.json'))), ('v4', one(J('v4', 'portfolio.json')))):
        if not pf: continue
        rows.append([t[ver], money(pf.get('equity')), pct(curve_change(cm, ver, day), 2), pct(pf.get('ret')),
                     pct(pf.get('maxdd')), money(pf.get('cash')),
                     money((pf.get('spy_core') or 0) + (pf.get('spy_idle') or 0)), pf.get('n_open')])
    return table(t['h_pap'], rows)

def trades_of(ver):
    return J('trades.json', default=[]) if ver == 'v3' else J('v4', 'trades.json', default=[])

def fill_rows(days, lang, t):
    rows, realized, nclosed = [], 0.0, 0
    for ver in ('v3', 'v4'):
        for x in trades_of(ver) or []:
            nm = x.get('cn', '') if lang == 'zh' else ''
            if x.get('fill_date') in days:
                rows.append((x['fill_date'], ver, t['buy'], x['s'], nm, num(x['buy']), x.get('shares'), '', ''))
            if x.get('exit_date') in days:
                st = tr(x.get('status'), STATUS, lang)
                rows.append((x['exit_date'], ver, f"{t['sell']}（{st}）" if lang == 'zh' else f"{t['sell']} ({st})", x['s'], nm,
                             num(x.get('exit')), x.get('shares'), pct(x.get('ret')), money(x.get('pnl'))))
                realized += x.get('pnl') or 0; nclosed += 1
    rows.sort()
    return rows, realized, nclosed

def sec_orders(lang, t, E, day):
    rows = []
    for o in J('v4_orders.json', default=[]) or []:
        ed = E.get(o['s'], '')
        soon = ed and day < ed <= (dt.date.fromisoformat(day) + dt.timedelta(days=14)).isoformat()
        rows.append([o['ver'], o.get('rank'), o['s'], o.get('cn', '') if lang == 'zh' else '', num(o['buy']), o.get('shares'),
                     money(o.get('amount')), num(o.get('tp')), num(o.get('sl')), (('⚠ ' if soon else '') + ed) if ed else ''])
    return table(t['h_ord'], rows) if rows else t['none'] + '\n'

def sec_paused(lang, t):
    out = []
    for ver, pf in (('v3', one(J('portfolio.json'))), ('v4', one(J('v4', 'portfolio.json')))):
        if pf.get('paused'): out.append(f"- {ver}：{pf['paused']}" if lang == 'zh' else f"- {ver}: {pf['paused']}")
    return '\n'.join(out) + '\n' if out else t['none'] + '\n'

def sec_calendar(day, lang, t, E, horizon_days=10):
    end = (dt.date.fromisoformat(day) + dt.timedelta(days=horizon_days)).isoformat()
    rows = []
    for e in J('macro_events.json', default=[]) or []:
        if day < e['date'] <= end:
            rows.append([e['date'], e['label'] if lang == 'zh' else KIND_EN.get(e.get('kind'), e['label']),
                         e.get('note', '') if lang == 'zh' else ''])
    picks = {p['s']: p.get('cn', p['s']) for p in J('picks.json', default=[]) or []}
    for s, d in sorted(E.items(), key=lambda kv: kv[1]):
        if d and day <= d <= end:
            rows.append([d, t['earn_cal'].format(s=s, n=picks.get(s, '')) if lang == 'zh' else f'{s} reports earnings', ''])
    rows.sort()
    return table(t['h_cal'], rows) if rows else t['none'] + '\n'

def sec_volume(lang, t):
    rows = [[v['s'], v.get('name', '') if lang == 'zh' else '', num(v.get('close')), pct(v.get('chg')), num(v.get('ratio')),
             v.get('flag', '') if lang == 'zh' else '']
            for v in J('volume.json', default=[]) or [] if (v.get('ratio') or 0) >= 2]
    return table(t['h_vol'], rows) if rows else t['none'] + '\n'


# ---------- pages ----------
def daily_page(day, lang, P, cm, E, meta):
    t = L[lang]; alerts = J('alerts.json', default=[]) or []
    hm = [a for a in alerts if a.get('level') in ('高', '中')]
    mk = {m['sym']: m for m in J('market.json', default=[]) or []}
    spy, qqq = P.get('SPY', {}), P.get('QQQ', {})
    def dchg(ser):
        c, pc = ser.get(day), prev_close(ser, day)
        return (c / pc - 1) if c and pc else None
    p3, p4 = one(J('portfolio.json')), one(J('v4', 'portfolio.json'))
    key = [t['k_alert'].format(n=len(hm)) if hm else t['k_noalert']]
    key += [f"{t['lvl'](a['level'])}：{a['msg']}" if lang == 'zh' else f"{t['lvl'](a['level'])}: {a.get('msg_en', a['msg'])}"
            for a in sorted(hm, key=lambda a: LEVEL_ORDER.get(a['level'], 9))]
    key.append(t['k_mkt'].format(spy=num(mk.get('SPY', {}).get('last')), sd=pct(dchg(spy), 2), qqq=num(mk.get('QQQ', {}).get('last')),
                                 qd=pct(dchg(qqq), 2), vix=num(mk.get('^VIX', {}).get('last'))))
    key.append(t['k_pap'].format(e=money(p3.get('equity')), d=pct(curve_change(cm, 'v3', day), 2), r=pct(p3.get('ret')),
                                 e4=money(p4.get('equity')), d4=pct(curve_change(cm, 'v4', day), 2), r4=pct(p4.get('ret'))))
    rows, _, _ = fill_rows({day}, lang, t)
    title = f"{day}（{wday(day, lang)}）{t['daily']}" if lang == 'zh' else f"{t['daily']}: {wday(day, lang)} {day}"
    out = [f'# {title}', '',
           f"{t['asof'].format(d=day)} · {t['policy'].format(v=meta.get('version', 'v3'))} · {t['gen']}", '',
           t['in_week'].format(w=week_bounds(day)[1], f='{}-W{:02d}'.format(*week_bounds(day)[:2])), '',
           f"## {t['key']}", '', '\n'.join('- ' + k for k in key), '',
           f"## {t['alerts']}", '', sec_alerts(alerts, lang, t),
           f"## {t['market']}", '', sec_market(day, P, lang, t),
           f"## {t['paper']}", '', paper_rows(day, cm, lang, t),
           f"## {t['fills']}", '', table(t['h_fill'], [r[1:] for r in rows]) if rows else t['none'] + '\n',
           f"## {t['orders']}", '', sec_orders(lang, t, E, day),
           f"## {t['paused']}", '', sec_paused(lang, t),
           f"## {t['calendar']}", '', sec_calendar(day, lang, t, E),
           f"## {t['volume']}", '', sec_volume(lang, t),
           '---', '', t['disclaimer'], '']
    return '\n'.join(out)


def week_bounds(day):
    d = dt.date.fromisoformat(day); mon = d - dt.timedelta(days=d.weekday())
    y, w, _ = d.isocalendar()
    return y, w, mon.isoformat(), (mon + dt.timedelta(days=4)).isoformat()

def weekly_page(day, lang, P, cm, E, latest):
    t = L[lang]; y, w, mon, fri = week_bounds(day)
    spy = P.get('SPY', {})
    days = sorted(k for k in spy if mon <= k <= fri)
    if not days: return None
    last = days[-1]
    prev = max([k for k in spy if k < mon], default=None)
    # the week is over once a later trading day exists in the data, or Friday itself is in
    complete = last == fri or any(k > fri for k in spy)
    title = t['w_title'].format(y=y, w=w, a=mon[5:], b=fri[5:])
    out = [f'# {title}', '', f"{t['asof'].format(d=last)} · {t['gen']}", '']
    if not complete: out += ['```{note}', t['w_prog'].format(d=last), '```', '']
    # performance over the week
    rows = []
    for s in ('SPY', 'QQQ', '^VIX', '^TNX'):
        ser = P.get(s, {})
        a, b = ser.get(prev) if prev else None, ser.get(last)
        name = MKT_EN.get(s, s) if lang == 'en' else {'SPY': '标普 500 ETF', 'QQQ': '纳指 100 ETF', '^VIX': 'VIX',
                                                       '^TNX': '10 年期美债收益率'}[s]
        rows.append([f'{name} ({s})', num(a), num(b), pct(b / a - 1) if a and b else '—'])
    for ver in ('v3', 'v4'):
        a = cm.get(prev, {}).get(ver) if prev else None; b = cm.get(last, {}).get(ver)
        rows.append([t[ver] + (' 累计' if lang == 'zh' else ' since start'), pct(a), pct(b),
                     pct((1 + b) / (1 + a) - 1) if a is not None and b is not None else '—'])
    out += [f"## {t['w_perf']}", '', table(t['h_wperf'], rows)]
    c, m200 = spy.get(last), sma(spy, last)
    if c and m200:
        out += [t['sma'].format(c=num(c), m=num(m200), side=t['above'] if c >= m200 else t['below'], g=pct(c / m200 - 1)), '']
    # day by day
    drows = []
    for d in days:
        def ch(s):
            ser = P.get(s, {}); a, b = prev_close(ser, d), ser.get(d)
            return pct(b / a - 1, 2) if a and b else '—'
        drows.append([f'{d}（{wday(d, lang)}）' if lang == 'zh' else f'{wday(d, lang)} {d}', ch('SPY'), ch('QQQ'),
                      num(P.get('^VIX', {}).get(d)), pct(curve_change(cm, 'v3', d), 2), pct(curve_change(cm, 'v4', d), 2)])
    out += [f"## {t['w_days']}", '', table(t['h_wday'], drows)]
    # trades
    rows, realized, n = fill_rows(set(days), lang, t)
    out += [f"## {t['w_trades']}", '']
    if rows:
        hd = (['日期'] if lang == 'zh' else ['Date']) + t['h_fill']
        out += [table(hd, rows)]
        if n: out += [t['w_real'].format(n=n, p=money(realized)), '']
    else:
        out += [t['none'], '']
    # alerts logged during the week
    arows = []
    for d in days:
        f = os.path.join(LOG, d + '.json')
        if not os.path.exists(f): continue
        with open(f, encoding='utf-8') as fh: snap = json.load(fh)
        for a in sorted(snap.get('alerts', []), key=lambda a: LEVEL_ORDER.get(a.get('level'), 9)):
            if a.get('level') in ('高', '中'):
                arows.append([d, t['lvl'](a['level']), a.get('kind', '') if lang == 'zh' else a.get('s', ''),
                              a['msg'] if lang == 'zh' else a.get('msg_en', a['msg'])])
    out += [f"## {t['w_alerts']}", '', table(t['h_walert'], arows) if arows else t['w_noalog'] + '\n']
    # end-of-week state: only when the current dash files describe this week's last day
    if latest == last:
        out += [f"## {t['w_end'] if complete else t['w_latest']}", '', paper_rows(last, cm, lang, t),
                f"### {t['orders']}", '', sec_orders(lang, t, E, last),
                f"### {t['paused']}", '', sec_paused(lang, t),
                f"## {t['w_next'] if complete else t['calendar']}", '', sec_calendar(last, lang, t, E, horizon_days=9)]
    links = [d for d in days if os.path.exists(os.path.join(LOG, d + '.json'))]   # a daily page is written with each snapshot
    if links:
        out += [f"## {t['w_daily']}", ''] + [f'- [{d}（{wday(d, lang)}）](../daily/{d}.md)' if lang == 'zh'
                                             else f'- [{wday(d, lang)} {d}](../daily/{d}.md)' for d in links] + ['']
    out += ['---', '', t['disclaimer'], '']
    return f'{y}-W{w:02d}', '\n'.join(out)


INDEX = {
 'zh': {'daily': '# 每日小结\n\n每个美股交易日收盘后由每日风险检查（周二至周五）和周一周报生成：风险提示、大盘、v3/v4 模拟盘、当日成交、待挂单、近期日程。最新的在最上面。\n\n仅供研究参考，不构成投资建议。\n\n```{toctree}\n:maxdepth: 1\n:glob:\n:reversed:\n\ndaily/*\n```\n',
        'weekly': '# 周小结\n\n每周一页：本周大盘与两个模拟盘的变化、每日走势、本周成交和风险提示、周末状态与下周日程。本周尚未结束时随每日运行更新。最新的在最上面。\n\n仅供研究参考，不构成投资建议。\n\n```{toctree}\n:maxdepth: 1\n:glob:\n:reversed:\n\nweekly/*\n```\n'},
 'en': {'daily': '# Daily summaries\n\nWritten after each US trading day by the daily risk check (Tuesday to Friday) and the Monday weekly report: alerts, market, v3/v4 paper portfolios, fills, pending orders, upcoming events. Newest first.\n\nFor research only, not investment advice.\n\n```{toctree}\n:maxdepth: 1\n:glob:\n:reversed:\n\ndaily/*\n```\n',
        'weekly': '# Weekly summaries\n\nOne page per week: market and paper-portfolio change, day by day, fills and alerts, end-of-week state and next week. Updated by each run until the week is over. Newest first.\n\nFor research only, not investment advice.\n\n```{toctree}\n:maxdepth: 1\n:glob:\n:reversed:\n\nweekly/*\n```\n'},
}


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh: fh.write(text)
    print('wrote', os.path.relpath(path, ROOT))


def main():
    ap = argparse.ArgumentParser(description='Daily and weekly summaries for the docs site')
    ap.add_argument('--week', help='also rebuild the weekly page of the week containing this date (YYYY-MM-DD)')
    ap.add_argument('--no-daily', action='store_true', help='skip the daily page and snapshot')
    a = ap.parse_args()
    meta = one(J('meta.json'))
    day = meta.get('asof')
    if not day: sys.exit('dash/meta.json has no asof date: run run.sh first')
    P, cm, E = load_prices(), curve_map(), earnings_dates()
    for lang in ('zh', 'en'):
        for k in ('daily', 'weekly'):
            write(os.path.join(OUT[lang], k + '.md'), INDEX[lang][k])
    if not a.no_daily:
        alerts = J('alerts.json', default=[]) or []
        snap = {'date': day, 'alerts': alerts, 'market': J('market.json', default=[]),
                'v3': one(J('portfolio.json')), 'v4': one(J('v4', 'portfolio.json'))}
        write(os.path.join(LOG, day + '.json'), json.dumps(snap, ensure_ascii=False, indent=1))
        for lang in ('zh', 'en'):
            write(os.path.join(OUT[lang], 'daily', day + '.md'), daily_page(day, lang, P, cm, E, meta))
    for d in sorted({day} | ({a.week} if a.week else set())):
        for lang in ('zh', 'en'):
            r = weekly_page(d, lang, P, cm, E, day)
            if r: write(os.path.join(OUT[lang], 'weekly', r[0] + '.md'), r[1])


if __name__ == '__main__':
    main()
