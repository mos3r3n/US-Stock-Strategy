"""Sphinx extension: before every build, generate the tables, cards and chart data used by the pages.

The site is built twice (tools/build_docs.py): Chinese from docs/ and English from docs/en/. The language comes from
the Sphinx `language` setting; Chinese text is the default and `t(zh, en)` / `tr(x)` give the English version.
Data files keep their Chinese labels (they are also shown on the Claude dashboard); `tr` translates known labels,
stock names are shown as tickers on the English site.

Reads only: dash/*.json and dash/v4/*.json, research/compare_current/compare.csv, research/runs/*/ (grids, point-in-time
study), research/2026-12-03_validation/*.csv, and the policy files listed in configs/experiments/compare_current.yaml.
Writes (all git-ignored), under the source folder of the build (docs/ or docs/en/):
  _generated/*.md         included by the pages with ``{include}``
  _static/gen/curves.js   data for the interactive chart (inlined, so file:// works)
  _static/gen/d3.min.js   d3 (copied from tools/vendor)
  _static/gen/macro.svg   monthly macro chart
A missing input only writes a one-line note; it never fails the build."""
import json, os, re, shutil, sys, datetime as dt

DOCS = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(DOCS)
GEN = os.path.join(DOCS, '_generated'); STATIC = os.path.join(DOCS, '_static', 'gen'); LANG = 'zh'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

STRATS = [('v3', 'v3（在用）', 'dash'), ('v4', 'v4（候选）', os.path.join('dash', 'v4'))]   # strategies behind the v3 / v4 switch: (id, display name, data folder)

# ---------------------------------------------------------------- language helpers
def t(zh, en):
    return en if LANG == 'en' else zh

EN = {
    # trade and order status
    '止盈': 'take profit', '止损': 'stop loss', '移动止损': 'trailing stop', '到期平仓': 'time exit', '持仓中': 'open',
    '满仓暂停': 'full (max lots)', '近一年亏损·暂停': 'paused (lost over 52 weeks)', '本周未入选': 'not selected this week',
    '不交易（改持QQQ）': 'not traded (held as QQQ)', '待挂单': 'order to place', '挂单中': 'order working', '未成交': 'not filled', '—': '—',
    '下周发财报': 'earnings next week', '两周内发财报': 'earnings within 2 weeks', '标普在200日线上方': 'S&P above 200-day', '标普跌破200日线': 'S&P below 200-day',
    # report windows and rows
    '训练期 2015-01 至 2025-10': 'Training 2015-01 to 2025-10', '封存期·模拟盘（2025-10-27 起）': 'Sealed period, paper portfolio (from 2025-10-27)',
    '策略': 'Strategy', '标普500': 'S&P 500 (SPY)', '纳指100': 'Nasdaq-100 (QQQ)', '70% QQQ + 30% 国库券': '70% QQQ + 30% T-bills',
    '个股交易': 'Stock trades', 'QQQ（长期仓 + 闲置资金）': 'QQQ (sleeve + idle cash)', '现金利息': 'Cash interest', '合计': 'Total',
    '标普500 ETF': 'S&P 500 ETF', '纳指100 ETF': 'Nasdaq-100 ETF', 'VIX 恐慌指数': 'VIX', '10年期美债收益率': '10-year Treasury yield',
    # alerts
    '高': 'High', '中': 'Medium', '无': 'None', '大盘急跌': 'Market drop', '跌破200日线': 'Below 200-day', '站回200日线': 'Back above 200-day',
    'VIX飙升': 'VIX spike', '模拟盘模拟成交': 'Paper fill', '模拟盘模拟止盈': 'Paper take profit', '模拟盘模拟止损': 'Paper stop loss',
    '模拟盘模拟移动止损': 'Paper trailing stop', '模拟盘模拟到期平仓': 'Paper time exit', '模拟盘接近止损': 'Near stop', '财报临近': 'Earnings soon',
    '买单遇财报': 'Order near earnings', '宏观发布临近': 'Macro release soon', '放量下跌': 'Heavy-volume drop', '放量上涨': 'Heavy-volume rise', '平安': 'All clear',
    # macro and volume
    '利率': 'Rates', '通胀': 'Inflation', '就业': 'Jobs', '百分点': 'pp', '千人': 'thousand', '%': '%',
    '联邦基金目标区间（上限）': 'Fed funds target (upper)', '有效联邦基金利率（月均）': 'Effective fed funds (monthly avg)', '2年期美债收益率': '2-year Treasury yield',
    '10年减2年利差': '10y minus 2y spread', 'CPI 同比': 'CPI YoY', 'CPI 环比（季调）': 'CPI MoM (SA)', '核心 CPI 同比': 'Core CPI YoY',
    '核心 CPI 环比（季调）': 'Core CPI MoM (SA)', 'PCE 物价同比': 'PCE prices YoY', '核心 PCE 物价同比': 'Core PCE prices YoY', '失业率': 'Unemployment rate',
    '非农就业新增': 'Nonfarm payrolls change', '首次申领失业金（周）': 'Initial jobless claims (weekly)',
    '不含食品和能源': 'ex food and energy', '日数据': 'daily data', '美联储 2% 目标所用口径': 'the measure behind the Fed 2% target', '负值为收益率倒挂': 'negative = inverted curve',
    '非农就业报告': 'Jobs report', 'CPI 通胀数据': 'CPI inflation', 'PCE 物价（个人收入与支出）': 'PCE prices (personal income and outlays)', 'FOMC 利率决议': 'FOMC rate decision',
    '美东 8:30': '8:30 ET', '美东 8:30 前后': 'around 8:30 ET', '美东 14:00 公布': '14:00 ET', '美东 14:00 公布，含点阵图与经济预测': '14:00 ET, with dot plot and projections',
    '大盘': 'Market', '代表股': 'Representatives', '持仓': 'Holdings', '正常': 'normal', '缩量': 'low volume', '历史不足 20 天': 'less than 20 days of history',
    # v3 / v4 analysis
    'v3 规则': 'v3 rules', 'v4 规则': 'v4 rules', '固定名单': 'fixed list', '每年重选的名单': 're-picked yearly',
    'QQQ 一年下跌': 'QQQ down over the year', 'QQQ 一年涨 0–15%': 'QQQ up 0–15%', 'QQQ 一年涨 15–30%': 'QQQ up 15–30%', 'QQQ 一年涨 30% 以上': 'QQQ up over 30%',
    'v3 现行（冻结）': 'v3 (in use, frozen)', 'v4：时点选股、单股 ≤10%、每类 2 只、单笔 ×3': 'v4: point-in-time picks, ≤10% per stock, 2 per category, x3',
    '运行中': 'running',
    # validation
    'walk-forward：每年按过去数据选参数': 'walk-forward: pick each year from past data', 'v4 参数固定': 'v4 parameters fixed', 'v3 参数 · 时点选股': 'v3 parameters, point-in-time picks',
    'v3 固定代表股（有选股偏差）': 'v3 fixed picks (selection bias)', '24 组的中位数': 'median of the 24', '扣无风险利率': 'excess of T-bills',
    '相对 70% QQQ + 30% 国库券': 'relative to 70% QQQ + 30% T-bills', '原始': 'original', '随机': 'random', '偏向高波动': 'tilted to volatile stocks',
    'v3 现行（固定代表股）': 'v3 (fixed picks)', 'v3 · 时点选股': 'v3, point-in-time picks', 'Carhart 四因子': 'Carhart 4-factor', '四因子 + QQQ': '4-factor + QQQ',
    '训练期': 'Training', '冻结后': 'Post-freeze',
}
CAT_EN = {'1': 'Healthcare', '2': 'Big tech & internet', '3': 'Semis & AI hardware', '4': 'Defensive, consumer & payments', '5': 'Cyclical'}

def tr(x):
    """Translate a Chinese data label for the English site (unknown text is returned unchanged)."""
    if LANG != 'en' or not isinstance(x, str): return x
    if x in EN: return EN[x]
    m = re.match(r'推荐 第(\d+)位', x)
    if m: return f'buy #{m.group(1)}'
    m = re.match(r'(.*?)；最近一次调整：(\S+) 加息 (\d+) 个基点', x)
    if m: return f'{m.group(1)}; last change {m.group(2)}: +{m.group(3)} bp'
    m = re.match(r'(.*?)；最近一次调整：(\S+) 降息 (\d+) 个基点', x)
    if m: return f'{m.group(1)}; last change {m.group(2)}: -{m.group(3)} bp'
    m = re.match(r'近 (\d+) 个月平均 (\d+) 千人', x)
    if m: return f'{m.group(1)}-month average {m.group(2)}k'
    m = re.match(r'近 (\d+) 周平均 (\d+) 千人；周数据，截至 (\S+)', x)
    if m: return f'{m.group(1)}-week average {m.group(2)}k; weekly, as of {m.group(3)}'
    return x

def name(cn, s):
    """Stock label: 中文名（TICKER） on the Chinese site, TICKER on the English site."""
    return s if LANG == 'en' else f'{cn}（{s}）'

def catname(c, zh_name):
    return CAT_EN.get(str(c), zh_name) if LANG == 'en' else zh_name.split('（')[0]

# ---------------------------------------------------------------- formatting
def _j(name, d='dash'):
    p = os.path.join(ROOT, d, name + '.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

def pct(x, sign=True):
    if x is None: return '—'
    return f'{x:+.1%}' if sign else f'{x:.1%}'
num = lambda x: '—' if x is None else f'{x:,.0f}'
cls = lambda x: '' if x is None else (' up' if x > 0 else ' dn' if x < 0 else '')

def table(head, rows, align=None):
    align = align or ['---'] + ['---:'] * (len(head) - 1)
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '| ' + ' | '.join(align) + ' |']
                     + ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows]) + '\n'

def write(name, text):
    os.makedirs(GEN, exist_ok=True); open(os.path.join(GEN, name), 'w', encoding='utf-8').write(text)

def missing(what):
    return t(f'_没有 {what}。_\n', f'_No {what}._\n')

def both(fn, name):
    """Generate one copy per strategy, each wrapped in <div class="strat" data-strat="...">; the switch at the top of the page (strat.js) shows one."""
    parts = []
    for sid, lab, d in STRATS:
        lab = t(lab, sid)
        try: body = fn(d) or ''
        except Exception as e: body = t(f'_{lab} 的数据生成失败：{e}_\n', f'_Could not generate {lab}: {e}_\n')
        if not os.path.exists(os.path.join(ROOT, d, 'meta.json')):
            body = t(f'_还没有 {lab} 的数据（{d}/），运行 `bash run.sh` 或 `bash tools/local_update.sh`。_\n', f'_No data for {lab} yet ({d}/); run `bash run.sh` or `bash tools/local_update.sh`._\n')
        parts.append(f'```{{raw}} html\n<div class="strat" data-strat="{sid}">\n```\n\n{body}\n\n```{{raw}} html\n</div>\n```\n')
    write(name, '\n'.join(parts))

def per_strategy():
    for fn, name in [(kpis, 'kpis.md'), (orders, 'orders.md'), (holdings, 'holdings.md'), (picks_all, 'picks_all.md'), (trades, 'trades.md'),
                     (v3_stats, 'v3_stats.md'), (attribution, 'attribution.md')]:
        both(fn, name)

# ---------------------------------------------------------------- home page
def kpis(d='dash'):
    M, P = _j('meta', d), _j('portfolio', d)
    if not (M and P): return missing('dash/meta.json / dash/portfolio.json')
    m, p = M[0], P[0]
    sealed = m['paper_start'] <= p['start']
    cards = [(t('模拟盘净值', 'Paper equity'), num(p['equity']), t(f"9 万美元，{p['start']} 起", f"USD 90k from {p['start']}"), None),
             (t('累计收益', 'Return'), pct(p['ret']), t('封存期（样本外）', 'sealed period (out of sample)') if sealed else t(f"参考；前向从 {m['paper_start']} 起算", f"reference; forward from {m['paper_start']}"), p['ret']),
             (t('最大回撤', 'Max drawdown'), pct(p['maxdd'], False), t('封存期以来', 'since the start'), None),
             (t('个股持仓', 'Open lots'), t(f"{p['n_open']} 笔", f"{p['n_open']}"), t(f"成本 {num(p['invested'])}", f"cost {num(p['invested'])}"), None),
             ('QQQ', num((p.get('spy_core') or 0) + (p.get('spy_idle') or 0)), t('长期仓 + 闲置资金', 'sleeve + idle cash'), None),
             (t('现金', 'Cash'), num(p['cash']), t(f"利息累计 {num(p.get('interest'))}", f"interest so far {num(p.get('interest'))}"), None),
             (t('下周新单', 'Next week orders'), num(p['next_total']), t(f"本月已用 {p['month_used']}/{p['monthly_max']}", f"used this month {p['month_used']}/{p['monthly_max']}"), None),
             (t('大盘', 'Market'), tr(p['regime']).replace('标普', '标普 '), t('只提示，不减仓', 'reminder only'), None)]
    html = '<div class="kpis">' + ''.join(
        f'<div class="kpi"><div class="k">{k}</div><div class="v{cls(c)}">{v}</div><div class="s">{s}</div></div>' for k, v, s, c in cards) + '</div>'
    paused = p['paused'] if LANG == 'zh' else (p['paused'].replace('、', ', ') if p['paused'] != '无' else 'none')
    return t(f"数据截至 **{m['asof']}** 美东收盘，文档生成于 {dt.date.today()}。暂停买入：{paused}。",
             f"Data as of the **{m['asof']}** US close; built {dt.date.today()}. Paused: {paused}.") + f"\n\n```{{raw}} html\n{html}\n```\n"

def market():
    K = _j('market')
    if not K: return write('market.md', '')
    write('market.md', table(t(['指标', '最新', '本周', '近1月', '年初至今'], ['Indicator', 'Last', 'Week', '1 month', 'YTD']),
                             [[tr(k['label']), k['last'], pct(k['wk']), pct(k['m1']), pct(k['ytd'])] for k in K]))

def alerts():
    A = _j('alerts')
    if not A: return write('alerts.md', missing('dash/alerts.json'))
    write('alerts.md', table(t(['级别', '种类', '内容'], ['Level', 'Kind', 'Message']),
                             [[tr(a['level']), tr(a['kind']), a['msg'] if LANG == 'zh' else (a.get('msg_en') or a['msg'])] for a in A], ['---', '---', '---']))

def v4():
    V = _j('v4_summary')
    if not V: return write('v4.md', missing('dash/v4_summary.json'))
    rows = [[tr(r['label']), t('未开始', 'not started') if str(r['status']).startswith('前向记录从') else tr(r['status']), pct(r.get('fwd_ret')), pct(r.get('fwd_maxdd'), False),
             num(r['equity_now']), r['n_names'], f"{r['top_weight']:.0%}"] for r in V]
    write('v4.md', t(f"前向成绩从 **{V[0]['start']}** 收盘起算。", f"The forward record starts at the **{V[0]['start']}** close.") + "\n\n"
          + table(t(['方案', '前向状态', '前向收益', '前向回撤', '当前净值', '个股只数', '最大单股'], ['Strategy', 'Forward', 'Forward return', 'Forward drawdown', 'Equity', 'Stocks held', 'Largest stock']),
                  rows, ['---', '---'] + ['---:'] * 5))

def v4_orders():
    O, P = _j('v4_orders'), _j('v4_positions')
    out = []
    if P: out += [t('**当前个股持仓**\n', '**Open stock positions**\n'),
                  table(t(['方案', '股票', '买入日', '买入价', '股数', '市值', '占净值', '收益', '浮动盈亏', '止盈价', '止损价'], ['Strategy', 'Stock', 'Bought', 'Price', 'Shares', 'Value', 'Weight', 'Return', 'Unrealised P&L', 'Take profit', 'Stop']),
        [[r['ver'], name(r['cn'], r['s']), r['fill_date'], r['buy'], r['shares'], num(r['value']), f"{r['weight']:.1%}", pct(r['ret']), f"{r.get('pnl', 0):+,.0f}", r['tp'], r['sl']] for r in P],
        ['---', '---', '---'] + ['---:'] * 8)]
    if O: out += [t('\n**下周新单**\n', '\n**Orders for next week**\n'),
                  table(t(['方案', '排序', '股票', '限价', '股数', '金额', '止盈价', '止损价'], ['Strategy', 'Rank', 'Stock', 'Limit', 'Shares', 'Amount', 'Take profit', 'Stop']),
        [[r['ver'], r['rank'], name(r['cn'], r['s']), r['buy'], r['shares'], num(r['amount']), r['tp'], r['sl']] for r in O], ['---', '---:', '---'] + ['---:'] * 5)]
    write('v4_book.md', '\n'.join(out) or t('_没有数据。_\n', '_No data._\n'))

def v4_picks():
    """v4 representatives re-picked every January by point-in-time market cap (dash/v4_picks.json, written by v4.py)."""
    S = _j('v4_picks')
    if not S: return write('v4_picks.md', missing('dash/v4_picks.json'))
    import pandas as pd
    D = pd.DataFrame(S); names = dict(zip(D.cat, D.catname)); T = D.pivot(index='from', columns='cat', values='picks').sort_index(ascending=False)
    write('v4_picks.md', table([t('生效日', 'From')] + [catname(c, names[c]) for c in T.columns], [[i] + list(r) for i, r in T.iterrows()], ['---'] * (len(T.columns) + 1)))

# ---------------------------------------------------------------- daily pages
def asof_line(d='dash'):
    M = _j('meta', d)
    return t(f"数据截至 **{M[0]['asof']}** 美东收盘。", f"Data as of the **{M[0]['asof']}** US close.") if M else ''

def orders(d='dash'):
    K = _j('picks', d); P = _j('portfolio', d); M = _j('meta', d)
    if not K: return missing('dash/picks.json')
    rk = sorted([k for k in K if k.get('rank')], key=lambda k: k['rank'])
    hold = M[0]['hold'] if M else 63; per = (M[0].get('per_cat') or 1) if M else 1; cap = M[0].get('cap_single') if M else None
    out = [asof_line(d) + t(f" 限价单下周 5 个交易日内有效；成交后同时挂止盈和止损，都没触发就在第 {hold} 个交易日收盘卖出。按本周跌幅（以波动率折算）从大到小排序，每类每周最多 {per} 只"
                            + (f"，单只股票不超过净值 {cap:.0%}" if cap else '') + "。\n",
                            f" Limit orders are valid for the next 5 trading days; once filled, take-profit and stop orders are placed, and the lot is sold at the close of day {hold} if neither triggers."
                            f" Ranked by this week's volatility-scaled drop, at most {per} per category per week" + (f", no stock above {cap:.0%} of equity" if cap else '') + ".\n")]
    if rk:
        out.append(table(t(['排序', '股票', '现价', '限价买入', '股数', '金额', '止盈价', '止盈', '止损价', '止损', '下次财报', '提醒'],
                           ['Rank', 'Stock', 'Price', 'Limit', 'Shares', 'Amount', 'Take profit', 'TP %', 'Stop', 'Stop %', 'Next earnings', 'Note']),
            [[k['rank'], name(k['cn'], k['s']), k['price'], k['buy'], k['shares'], num(k['amount']), k['tp'], f"+{k['tp_pct']:.0%}", k['sl'], f"{k['sl_pct']:.0%}", k['earn'], tr(k['earn_note']) or ''] for k in rk],
            ['---:', '---'] + ['---:'] * 9 + ['---']))
        if P: out.append(t(f"\n合计 **{num(P[0]['next_total'])}** 美元；本月已用 {P[0]['month_used']}/{P[0]['monthly_max']} 笔。\n",
                           f"\nTotal **USD {num(P[0]['next_total'])}**; {P[0]['month_used']}/{P[0]['monthly_max']} orders used this month.\n"))
    else:
        out.append(t('本周没有推荐：候选都已满仓、被暂停，或本月名额已用完。\n', 'No orders this week: candidates are full, paused, or the monthly limit is used up.\n'))
    return '\n'.join(out)

def holdings(d='dash'):
    T = _j('trades', d)
    if not T: return missing('dash/trades.json')
    H = [x for x in T if x['status'] == '持仓中']
    if not H: return t('模拟盘目前没有个股持仓。\n', 'The paper portfolio holds no stocks right now.\n')
    rows = [[name(x['cn'], x['s']), x['fill_date'], x['buy'], x['shares'], num(x['buy'] * x['shares']), x['exit'], num(x['exit'] * x['shares']),
             f"{(x['pnl'] if x.get('pnl') is not None else (x['exit'] - x['buy']) * x['shares']):+,.0f}", pct(x['ret']), x['tp'], x['sl']] for x in H]
    return (table(t(['股票', '买入日', '买入价', '股数', '成本', '现价', '市值', '浮动盈亏', '收益', '止盈价', '止损价'],
                    ['Stock', 'Bought', 'Price', 'Shares', 'Cost', 'Last', 'Value', 'Unrealised P&L', 'Return', 'Take profit', 'Stop']), rows, ['---', '---'] + ['---:'] * 9)
            + t('\n成本 = 买入价 × 股数，市值 = 最新收盘价 × 股数；收益扣除往返成本。\n', '\nCost = price x shares, value = last close x shares; returns are after round-trip costs.\n'))

def picks_all(d='dash'):
    K = _j('picks', d)
    if not K: return missing('dash/picks.json')
    short = t({1: '医药', 2: '科技', 3: '半导体', 4: '防御消费', 5: '周期'}, {1: 'Health', 2: 'Tech', 3: 'Semis', 4: 'Defensive', 5: 'Cyclical'})
    rows = [[name(k['cn'], k['s']), short.get(k['cat'], k['cat']), tr(k['status']), k['price'], pct(k['wk']), pct(k['m1']), pct(k['vol_ann'], False),
             k['w_lo'], k['w_hi'], k['q_lo'], k['q_hi'], k['earn']] for k in sorted(K, key=lambda k: k['cat'])]
    return (table(t(['股票', '类别', '本周状态', '现价', '本周', '近1月', '年化波动', '1周下沿', '1周上沿', '1季下沿', '1季上沿', '下次财报'],
                    ['Stock', 'Category', 'This week', 'Price', 'Week', '1 month', 'Volatility', '1w low', '1w high', '1q low', '1q high', 'Next earnings']), rows,
                  ['---', '---', '---'] + ['---:'] * 9)
            + t('\n“下沿 / 上沿”：以最新收盘价为起点，未来一段时间最低价的 10% 分位和最高价的 90% 分位（约 80% 的情况落在其间）。“近一年亏损·暂停”：这只股票过去 52 周已平仓的策略交易平均亏损，暂停下新单。\n',
                '\n"Low / high": from the last close, the 10% quantile of the future low and the 90% quantile of the future high (about 80% of outcomes fall in between). "Paused": the stock\'s closed strategy trades over the past 52 weeks lost money on average, so it gets no new orders.\n'))

def trades(d='dash'):
    T = _j('trades', d)
    if not T: return missing('dash/trades.json')
    C = [x for x in T if x['status'] != '持仓中']
    if C:
        n = len(C); win = sum(1 for x in C if x['ret'] > 0); avg = sum(x['ret'] for x in C) / n
        by = {}
        for x in C: by[x['status']] = by.get(x['status'], 0) + 1
        gains = sum(x['ret'] for x in C if x['ret'] > 0); losses = -sum(x['ret'] for x in C if x['ret'] < 0)
        Opn = [x for x in T if x['status'] == '持仓中']
        real = sum(x.get('pnl') or 0 for x in C); unreal = sum(x.get('pnl') or 0 for x in Opn)
        bw = max(C, key=lambda x: x.get('pnl') or 0); bl = min(C, key=lambda x: x.get('pnl') or 0)
        parts = sorted(by.items(), key=lambda x: -x[1])
        head = t(f"已平仓 **{n}** 笔：" + '、'.join(f'{k} {v} 笔' for k, v in parts)
                 + f"。胜率 {win / n:.0%}，每笔平均收益 {pct(avg)}，盈亏比（盈利合计 ÷ 亏损合计，按收益率）{gains / losses:.2f}。持仓中 {len(T) - n} 笔。\n\n"
                 + f"已平仓盈亏合计 **{real:+,.0f}** 美元，持仓浮动盈亏 **{unreal:+,.0f}** 美元。单笔最多赚 {bw.get('pnl') or 0:+,.0f}（{name(bw['cn'], bw['s'])}，{bw['exit_date']}），最多亏 {bl.get('pnl') or 0:+,.0f}（{name(bl['cn'], bl['s'])}，{bl['exit_date']}）。盈亏已扣两边各 0.05% 的成本。\n",
                 f"**{n}** closed trades: " + ', '.join(f'{tr(k)} {v}' for k, v in parts)
                 + f". Win rate {win / n:.0%}, average return per trade {pct(avg)}, profit factor (sum of gains / sum of losses, in returns) {gains / losses:.2f}. {len(T) - n} still open.\n\n"
                 + f"Realised P&L **USD {real:+,.0f}**, unrealised on open lots **USD {unreal:+,.0f}**. Best trade {bw.get('pnl') or 0:+,.0f} ({name(bw['cn'], bw['s'])}, {bw['exit_date']}), worst {bl.get('pnl') or 0:+,.0f} ({name(bl['cn'], bl['s'])}, {bl['exit_date']}). P&L is after 0.05% costs on each side.\n")
    else: head = ''
    pnl = lambda x: x['pnl'] if x.get('pnl') is not None else (x['exit'] - x['buy']) * x['shares']
    rows = [[name(x['cn'], x['s']), x['fill_date'], x['buy'], x['shares'], tr(x['status']), x['exit_date'], x['exit'], pct(x['ret']), f"{pnl(x):+,.0f}"] for x in T]
    return head + '\n' + table(t(['股票', '买入日', '买入价', '股数', '状态', '卖出日', '卖出价 / 现价', '收益', '盈亏（美元）'], ['Stock', 'Bought', 'Price', 'Shares', 'Status', 'Sold', 'Exit / last', 'Return', 'P&L (USD)']),
                               rows, ['---', '---', '---:', '---:', '---', '---', '---:', '---:', '---:'])

def macro():
    M, E = _j('macro'), _j('macro_events')
    out = []
    if E:
        out += [t('### 未来的数据发布与议息\n', '### Upcoming releases and meetings\n'),
                table(t(['日期（美东）', '事件', '说明', '距今交易日'], ['Date (ET)', 'Event', 'Note', 'Trading days away']), [[e['date'], tr(e['label']), tr(e['note']), e['tdays']] for e in E], ['---', '---', '---', '---:']),
                t('\n3 个交易日以内的会出现在风险提示里。\n', '\nEvents within 3 trading days appear in the alerts.\n')]
    if M:
        fmtv = lambda r: '—' if r['value'] is None else (f"{r['value']:,.0f}" if r['unit'] == '千人' else f"{r['value']:.2f}")
        chg = lambda r: '—' if r.get('chg') is None else f"{r['chg']:+.2f} {tr(r.get('chg_unit') or '')}".strip()
        for g in dict.fromkeys(r['group'] for r in M):
            out += [f'### {tr(g)}\n', table(t(['指标', '最新', '单位', '时间', '较上期', '说明'], ['Indicator', 'Latest', 'Unit', 'Period', 'Change', 'Note']),
                    [[tr(r['label']), fmtv(r), tr(r['unit']), r['period'], chg(r), tr(r.get('note') or '')] for r in M if r['group'] == g], ['---', '---:', '---', '---', '---:', '---'])]
    out.append(t('\n来源：FRED（圣路易斯联储）与美联储官网，每周一更新。只作参考，不进入任何买卖规则。\n',
                 '\nSources: FRED (St. Louis Fed) and the Federal Reserve website, updated every Monday. Reference only; never used by any trading rule.\n'))
    write('macro.md', '\n'.join(out) if (M or E) else missing('macro data (dash/macro.json)'))

def macro_chart():
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, pandas as pd
    D = _j('macro_monthly')
    if not D: return
    d = pd.DataFrame(D); d['month'] = pd.to_datetime(d.month)
    plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.alpha': .3, 'svg.fonttype': 'none'})
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.2))
    for k, lab, c in [('cpi_yoy', 'CPI YoY', '#4e79a7'), ('core_pce_yoy', 'Core PCE YoY', '#f28e2b'), ('fed_upper', 'Fed funds (upper)', '#59a14f'), ('dgs10', '10Y Treasury', '#9c755f')]:
        ax[0].plot(d.month, d[k], label=lab, color=c, lw=1.4)
    ax[0].set_ylabel('%'); ax[0].legend(frameon=False, fontsize=8, ncol=2)
    ax[1].plot(d.month, d.unrate, color='#e15759', lw=1.4, label='Unemployment rate (%)'); ax[1].legend(frameon=False, fontsize=8)
    fig.tight_layout(); os.makedirs(STATIC, exist_ok=True); fig.savefig(os.path.join(STATIC, 'macro.svg')); plt.close(fig)

def volume():
    V = _j('volume')
    if not V: return write('volume.md', missing('dash/volume.json'))
    rows = [[tr(r['group']), name(r['name'], r['s']), r['close'], pct(r['chg']), f"{r['vol']:,}", f"{r['avg20']:,}",
             '—' if r['ratio'] is None else f"{r['ratio']:.2f}", '—' if r.get('wk_ratio') is None else f"{r['wk_ratio']:.2f}", tr(r['flag'])] for r in V]
    write('volume.md', table(t(['组', '股票', '收盘', '当日', '成交量', '20 日均量', '量比', '近5日量比', '标记'], ['Group', 'Stock', 'Close', 'Day', 'Volume', '20-day avg', 'Ratio', '5-day ratio', 'Flag']),
                             rows, ['---', '---'] + ['---:'] * 6 + ['---'])
          + t('\n量比 = 当日成交量 ÷ 之前 20 日平均。下跌且量比 ≥ 2 标为“放量下跌”，会出现在风险提示里。只作参考，不进入买卖规则。\n',
              '\nRatio = volume / previous 20-day average. A down day with ratio >= 2 is flagged "heavy-volume drop" and appears in the alerts. Reference only; not used by any rule.\n'))

# ---------------------------------------------------------------- results pages
def v3_stats(d='dash'):
    S = _j('stats', d)
    if not S: return missing('dash/stats.json')
    f2 = lambda v: '—' if v is None else f'{v:.2f}'
    return table(t(['区间', '对象', '累计', '年化', '年化波动', '最大回撤', '夏普（不扣）', '夏普（扣无风险）', 'Sortino', 'Calmar', 'β（QQQ）', '年化 α（QQQ）'],
                   ['Period', 'Series', 'Total', 'CAGR', 'Volatility', 'Max drawdown', 'Sharpe (raw)', 'Sharpe (excess)', 'Sortino', 'Calmar', 'Beta (QQQ)', 'Alpha (QQQ)']),
        [[tr(s['window']), tr(s['who']), pct(s['total']), pct(s['cagr']), pct(s['vol'], False), pct(s['maxdd'], False), f2(s['sharpe']), f2(s.get('sharpe_rf')),
          f2(s.get('sortino')), f2(s.get('calmar')), f2(s.get('beta_qqq')), pct(s.get('alpha_qqq'))] for s in S],
        ['---', '---'] + ['---:'] * 10)

def attribution(d='dash'):
    A = _j('attribution', d)
    if not A: return missing('dash/attribution.json')
    return table(t(['区间', '来源', '盈亏（美元）', '占比'], ['Period', 'Source', 'P&L (USD)', 'Share']),
                 [[tr(a['window']), tr(a['part']), num(a['pnl']), '—' if a['share'] is None else f"{a['share']:.0%}"] for a in A], ['---', '---', '---:', '---:'])

BASE_LABEL = {'policy.json': 'v3', 'policy_v4.json': 'v4', 'research/2026-12-03_pit/policy_v3_pitM.json': 'v3 (point-in-time)'}
SUFFIXES = ('_v3', '_v4')

def experiments():
    """Collect every experiment under research/runs/ for the "new experiments" section of the research page.

Folders whose name starts with ``exp_`` are shown (``docs: false`` in the YAML hides one, ``docs: true`` shows another
name too). Experiments named with a ``_v3`` / ``_v4`` suffix are grouped with the main one (same change, another
base policy). The group heading is the main YAML's ``title``; the text is its ``description``; groups are ordered by
run time. Adding an experiment needs no code change: write the YAML, run trainer, rebuild the docs."""
    import glob, pandas as pd, yaml
    runs = {}
    for d in sorted(glob.glob(os.path.join(ROOT, 'research', 'runs', '*'))):
        nm = os.path.basename(d); sel = os.path.join(d, 'selection.csv'); cfgp = os.path.join(d, 'config.resolved.yaml')
        if not (os.path.exists(sel) and os.path.exists(cfgp)): continue
        cfg = yaml.safe_load(open(cfgp, encoding='utf-8')) or {}
        if not cfg.get('docs', nm.startswith('exp_')): continue
        key = nm
        for suf in SUFFIXES:
            if nm.endswith(suf): key = nm[: -len(suf)]
        runs.setdefault(key, []).append((nm, cfg, sel, os.path.getmtime(sel)))
    if not runs: return write('experiments.md', t('_目前没有进行中的实验。_\n', '_No experiments in progress._\n'))
    out = []
    for key in sorted(runs, key=lambda k: min(r[3] for r in runs[k])):
        group = sorted(runs[key], key=lambda r: (r[0] != key, r[0]))   # main experiment first
        main = group[0][1]
        out.append(f"### {main.get('title', key)}\n")
        if main.get('description'): out.append(' '.join(str(main['description']).split()) + '\n')
        out.append(t('配置：', 'Config: ') + f"`configs/experiments/{key}.yaml`" + t('；结果：', '; results: ') + t('、', ', ').join(f'`research/runs/{n}/`' for n, *_ in group) + '\n')
        for nm, cfg, sel, _ in group:
            S = pd.read_csv(sel); best = S.score.idxmax(); base_row = S.iloc[0]
            has_ref = 'cagr|reference' in S.columns
            rows = []
            for i, r in S.iterrows():
                row = [('**' + r.option + '**') if i == best else r.option, f'{r.score:.2f}', f"{r.score - base_row.score:+.2f}"]
                if 'cagr|train_full' in S.columns:
                    row += [pct(r['cagr|train_full'], False), pct(r['maxdd|train_full'], False)]
                    row += [f"{r['sharpe_rf|train_full']:.2f}" if 'sharpe_rf|train_full' in S.columns else '—']
                if has_ref: row += [pct(r['cagr|reference'], False), pct(r['maxdd|reference'], False)]
                rows.append(row)
            head = t(['方案', '评分', '较第一行'], ['Option', 'Score', 'vs. first row'])
            if 'cagr|train_full' in S.columns: head += t(['训练年化', '训练回撤', '训练夏普（扣无风险）'], ['Train CAGR', 'Train drawdown', 'Train Sharpe (excess)'])
            if has_ref: head += t(['参考期年化', '参考期回撤'], ['Reference CAGR', 'Reference drawdown'])
            base = BASE_LABEL.get(cfg.get('base_policy'), cfg.get('base_policy'))
            metric = (cfg.get('objective') or {}).get('metric', 'sharpe')
            out.append(t(f'以 **{base}** 为基础（第一行是现行做法；评分 = 评分窗口 {metric} 的平均，加粗为最高）：\n',
                         f'Base **{base}** (first row = current setting; score = mean {metric} over the scoring windows; best in bold):\n'))
            out.append(table(head, rows, ['---'] + ['---:'] * (len(head) - 1)))
    write('experiments.md', '\n'.join(out))

def v34():
    """Generated parts of the v3 vs v4 analysis page (results/v3-vs-v4.md)."""
    import pandas as pd
    POL = json.load(open(os.path.join(ROOT, 'policy.json'), encoding='utf-8')); CAT = {s: str(c) for s, c in POL['cats'].items()}
    data = {}
    for sid, lab, d in STRATS:
        P, A, T = _j('portfolio', d), _j('attribution', d), _j('trades', d)
        if not (P and A and T): return write('v34_overview.md', t('_还没有 v3 或 v4 的报告数据，运行 `bash tools/local_update.sh`。_\n', '_No v3 or v4 report data yet; run `bash tools/local_update.sh`._\n'))
        T = pd.DataFrame(T); T['cost'] = T.buy * T.shares; T['pnl'] = (T.exit - T.buy) * T.shares - 0.001 * T.cost
        T['cat'] = [catname(CAT.get(s), POL['catname'].get(CAT.get(s), '')) for s in T.s]
        T['name'] = [name(c, s) for c, s in zip(T.cn, T.s)]
        A = {a['part']: a['pnl'] for a in A if a['window'].startswith('封存')}
        data[sid] = dict(P=P[0], A=A, T=T, closed=T[T.status != '持仓中'])
    v3, v4 = data['v3'], data['v4']
    def stat(x, k):
        c = x['closed']
        return {'eq': x['P']['equity'], 'ret': x['P']['ret'], 'dd': x['P']['maxdd'], 'stk': x['A'].get('个股交易'), 'qqq': x['A'].get('QQQ（长期仓 + 闲置资金）'),
                'int': x['A'].get('现金利息'), 'n': len(x['T']), 'win': (c.pnl > 0).mean() if len(c) else None, 'avg': c.ret.mean() if len(c) else None,
                'tp': int((c.status == '止盈').sum()), 'sl': int(c.status.isin(['止损', '移动止损']).sum()), 'size': x['T'].cost.mean()}[k]
    rows = [[t('模拟盘净值（美元）', 'Paper equity (USD)'), num(stat(v3, 'eq')), num(stat(v4, 'eq'))], [t('累计收益', 'Return'), pct(stat(v3, 'ret')), pct(stat(v4, 'ret'))],
            [t('最大回撤', 'Max drawdown'), pct(stat(v3, 'dd'), False), pct(stat(v4, 'dd'), False)],
            [t('个股交易盈亏', 'Stock-trade P&L'), num(stat(v3, 'stk')), num(stat(v4, 'stk'))], [t('QQQ（长期仓 + 闲置资金）盈亏', 'QQQ P&L (sleeve + idle cash)'), num(stat(v3, 'qqq')), num(stat(v4, 'qqq'))],
            [t('现金利息', 'Cash interest'), num(stat(v3, 'int')), num(stat(v4, 'int'))], [t('个股交易笔数', 'Stock trades'), stat(v3, 'n'), stat(v4, 'n')],
            [t('止盈 / 止损笔数', 'Take profits / stops'), f"{stat(v3, 'tp')} / {stat(v3, 'sl')}", f"{stat(v4, 'tp')} / {stat(v4, 'sl')}"],
            [t('胜率（已平仓）', 'Win rate (closed)'), f"{stat(v3, 'win'):.0%}", f"{stat(v4, 'win'):.0%}"], [t('每笔平均收益', 'Average return per trade'), pct(stat(v3, 'avg')), pct(stat(v4, 'avg'))],
            [t('每笔平均金额（美元）', 'Average trade size (USD)'), num(stat(v3, 'size')), num(stat(v4, 'size'))]]
    write('v34_overview.md', t(f"两个模拟盘都从 **{v3['P']['start']}** 起用 9 万美元模拟到最新一天。", f"Both paper portfolios start on **{v3['P']['start']}** with USD 90k and run to the latest day.")
          + "\n\n" + table(['', 'v3', 'v4'], rows, ['---', '---:', '---:']))
    def by(key):
        g = {sid: x['T'].groupby(key).agg(n=('pnl', 'size'), pnl=('pnl', 'sum')) for sid, x in data.items()}
        idx = sorted(set(g['v3'].index) | set(g['v4'].index), key=lambda i: -(g['v4'].pnl.get(i, 0) - g['v3'].pnl.get(i, 0)))
        return [[i, int(g['v3'].n.get(i, 0)), num(g['v3'].pnl.get(i, 0)), int(g['v4'].n.get(i, 0)), num(g['v4'].pnl.get(i, 0)),
                 num(g['v4'].pnl.get(i, 0) - g['v3'].pnl.get(i, 0))] for i in idx]
    H = lambda first: [first] + t(['v3 笔数', 'v3 盈亏', 'v4 笔数', 'v4 盈亏'], ['v3 trades', 'v3 P&L', 'v4 trades', 'v4 P&L']) + ['v4 − v3']
    write('v34_cat.md', table(H(t('类别', 'Category')), by('cat')))
    R = by('name'); keep = R[:6] + [['…', '', '', '', '', '']] + R[-4:] if len(R) > 11 else R
    write('v34_stocks.md', table(H(t('股票', 'Stock')), keep)
          + t('\n按“v4 − v3”从大到小排列，只列两头。盈亏含持仓中的浮动盈亏，扣往返 0.1% 成本。\n',
              '\nSorted by "v4 − v3"; only both ends are shown. P&L includes open positions at market, after 0.1% round-trip costs.\n'))
    D = _j('v4_decomp')
    if D:
        write('v34_decomp.md', table(t(['仓位规则', '代表股名单', '累计收益', '最大回撤', '个股盈亏', 'QQQ 盈亏', '笔数', '胜率'],
                                       ['Sizing rules', 'Representatives', 'Return', 'Max drawdown', 'Stock P&L', 'QQQ P&L', 'Trades', 'Win rate']),
            [[tr(r['rules']), tr(r['picks']), pct(r['ret']), pct(r['maxdd'], False), num(r['pnl_stocks']), num(r['pnl_qqq']), r['trades'],
              '—' if r['win'] is None else f"{r['win']:.0%}"] for r in D], ['---', '---'] + ['---:'] * 6))
    Cv = _j('v4_curve')
    if Cv:
        C = pd.DataFrame(Cv); C['date'] = pd.to_datetime(C.date); C = C.set_index('date')
        cols = [c for c in ('v3', 'v4', 'qqq') if c in C]; E = 1 + C[cols]
        M = E.resample('ME').last(); M = M / M.shift(1).fillna(1.0) - 1
        rows = [[d.strftime('%Y-%m'), *[pct(r[c]) for c in cols], pct(r['v4'] - r['v3'])] for d, r in M.iterrows()]
        foot = ''
        if 'qqq' in M and len(M):
            up, dn = M[M.qqq > 0], M[M.qqq <= 0]
            foot = t(f"\nQQQ 上涨的 {len(up)} 个月里，v4 有 {int((up.v4 > up.v3).sum())} 个月好于 v3；QQQ 下跌的 {len(dn)} 个月里，有 {int((dn.v4 > dn.v3).sum())} 个月好于 v3。第一个月从 2025-10-27 算起，最后一个月到最新一天。\n",
                     f"\nIn the {len(up)} months QQQ rose, v4 beat v3 in {int((up.v4 > up.v3).sum())}; in the {len(dn)} months QQQ fell, it beat v3 in {int((dn.v4 > dn.v3).sum())}. The first month starts on 2025-10-27, the last ends at the latest day.\n")
        write('v34_monthly.md', table([t('月份', 'Month')] + [c.upper() if c == 'qqq' else c for c in cols] + ['v4 − v3'], rows) + foot)
    Y = _j('v4_yearly')
    if Y:
        full = [r for r in Y if not r['partial']]
        write('v34_yearly.md', table([t('年份', 'Year'), 'v3', 'v4', 'v4 − v3', 'QQQ', t('70/30 组合', '70/30 mix')],
            [[f"{r['year']}{t('（至今）', ' (YTD)') if r['partial'] else ''}", pct(r['v3']), pct(r['v4']), pct(r['v4'] - r['v3']), pct(r['qqq']), pct(r['b70'])] for r in Y])
            + t(f"\n完整年份里 v4 好于 v3 的有 {sum(r['v4'] > r['v3'] for r in full)} / {len(full)} 年。两个策略都从 2015-01-02 起连续模拟；v3 用的是 2025 年事后挑定的代表股，早年成绩偏乐观，v4 每年按当时市值重选。\n",
                f"\nv4 beat v3 in {sum(r['v4'] > r['v3'] for r in full)} of {len(full)} complete years. Both are simulated continuously from 2015-01-02; v3 uses representatives picked with hindsight in 2025 (early years look better than they should), v4 re-picks every year by market cap at the time.\n"))
    G = _j('v4_regimes')
    if G:
        write('v34_regimes.md', table(t(['市况（QQQ 过去一年）', '样本数', 'QQQ', 'v3', 'v4', '70/30 组合', 'v4 好于 v3 的比例'],
                                        ['Market (QQQ over the past year)', 'Samples', 'QQQ', 'v3', 'v4', '70/30 mix', 'Share where v4 beat v3']),
            [[tr(r['bucket']), r['n'], pct(r['qqq']), pct(r['v3']), pct(r['v4']), pct(r['b70']), f"{r['v4_better']:.0%}"] for r in G], ['---'] + ['---:'] * 6)
            + t('\n每月取一次过去一年的收益（2016 起，窗口互相重叠），按 QQQ 同期涨幅分组后取平均。\n',
                '\nOne-year returns sampled every month from 2016 (windows overlap), grouped by QQQ\'s return over the same year, then averaged.\n'))
    pts = []
    d_ret = stat(v4, 'ret') - stat(v3, 'ret')
    pts.append(t(f"- **差距**：v4 累计 {pct(stat(v4, 'ret'))}，v3 {pct(stat(v3, 'ret'))}，相差 {d_ret * 100:+.1f} 个百分点。个股交易 v4 比 v3 多赚 {num(stat(v4, 'stk') - stat(v3, 'stk'))} 美元，QQQ 部分少赚 {num(stat(v3, 'qqq') - stat(v4, 'qqq'))} 美元。",
                 f"- **Gap**: v4 {pct(stat(v4, 'ret'))}, v3 {pct(stat(v3, 'ret'))}, a difference of {d_ret * 100:+.1f} points. v4 made USD {num(stat(v4, 'stk') - stat(v3, 'stk'))} more on stock trades and USD {num(stat(v3, 'qqq') - stat(v4, 'qqq'))} less on QQQ."))
    g3 = v3['T'].groupby('name').pnl.sum().sort_values(ascending=False); g4 = v4['T'].groupby('name').pnl.sum().sort_values(ascending=False)
    top4 = t('、', ', ').join(f'{i}（{num(v)}）' if LANG == 'zh' else f'{i} ({num(v)})' for i, v in g4.head(3).items())
    pts.append(t(f"- **盈利来源**：v3 个股盈利最多的是 {g3.index[0]}（{num(g3.iloc[0])}，占 v3 个股盈亏的 {g3.iloc[0] / max(stat(v3, 'stk'), 1):.0%}）；v4 前三是 {top4}。",
                 f"- **Where the profit came from**: v3's biggest stock was {g3.index[0]} ({num(g3.iloc[0])}, {g3.iloc[0] / max(stat(v3, 'stk'), 1):.0%} of v3's stock P&L); v4's top three were {top4}."))
    if D:
        dd = {r['id']: r for r in D}
        only_combo = dd['v3p']['ret'] < dd['v3']['ret'] and dd['v4f']['ret'] < dd['v3']['ret'] < dd['v4']['ret']
        pts.append(t(f"- **拆分**：只换名单（v3 规则）{pct(dd['v3p']['ret'])}，只换仓位规则（固定名单）{pct(dd['v4f']['ret'])}，两项都换（v4）{pct(dd['v4']['ret'])}，v3 {pct(dd['v3']['ret'])}。"
                     + ('两项单独都不如 v3，只有组合在一起才更好，说明这段优势依赖特定名单和特定行情。' if only_combo else ''),
                     f"- **Split**: new list only (v3 rules) {pct(dd['v3p']['ret'])}, new sizing only (fixed list) {pct(dd['v4f']['ret'])}, both (v4) {pct(dd['v4']['ret'])}, v3 {pct(dd['v3']['ret'])}."
                     + (' Each change alone did worse than v3; only the combination did better, so this lead depends on a particular list meeting a particular market.' if only_combo else '')))
    pts.append(t(f"- **交易质量**：v4 胜率 {stat(v4, 'win'):.0%}、每笔平均 {pct(stat(v4, 'avg'))}；v3 胜率 {stat(v3, 'win'):.0%}、每笔平均 {pct(stat(v3, 'avg'))}。",
                 f"- **Trade quality**: v4 win rate {stat(v4, 'win'):.0%}, average {pct(stat(v4, 'avg'))} per trade; v3 {stat(v3, 'win'):.0%}, {pct(stat(v3, 'avg'))}."))
    if Y:
        full = [r for r in Y if not r['partial']]; k = sum(r['v4'] > r['v3'] for r in full)
        pts.append(t(f"- **长期看**：2015 起逐年比较，v4 只在 {k} / {len(full)} 个完整年份好于 v3，没有“熊市更好”或“牛市更好”的稳定规律（见下文“不同市况”）。",
                     f"- **Long run**: year by year since 2015, v4 beat v3 in only {k} of {len(full)} complete years, with no stable \"better in bear markets\" or \"better in bull markets\" pattern (see the market-regime table below)."))
    write('v34_points.md', '\n'.join(pts) + '\n')

def params_table():
    """Parameter reference for the training page, generated from trainer/schema.py with v3 / v4 values."""
    sys.path.insert(0, ROOT)
    from trainer import schema
    Ps = [(lab, json.load(open(os.path.join(ROOT, f), encoding='utf-8'))) for lab, f in [('v3', 'policy.json'), ('v4', 'policy_v4.json')]]
    write('params.md', schema.table_en(Ps) if LANG == 'en' else schema.table_zh(Ps))

def validation():
    """Validation tables (research/2026-12-03_validation/*.csv, written by validate.py)."""
    import pandas as pd
    D = os.path.join(ROOT, 'research', '2026-12-03_validation')
    if not os.path.exists(os.path.join(D, 'walkforward_years.csv')):
        for n in ('val_wf', 'val_wf_sum', 'val_pbo', 'val_dsr', 'val_stress', 'val_carhart'):
            write(n + '.md', t('_没有验证结果，运行 `python3 research/2026-12-03_validation/validate.py all`。_\n', '_No validation results; run `python3 research/2026-12-03_validation/validate.py all`._\n'))
        return
    W = pd.read_csv(os.path.join(D, 'walkforward_years.csv'))
    write('val_wf.md', table(t(['年份', '按过去数据选中的参数', '样本外名次', '选中参数', 'v4 固定', 'v3 · 时点选股', 'v3 固定代表股', '70/30 组合'],
                               ['Year', 'Picked from past data', 'Out-of-sample rank', 'Picked', 'v4 fixed', 'v3, point-in-time', 'v3 fixed picks', '70/30 mix']),
        [[f"{r.year}{t('（至今）', ' (YTD)') if r.partial else ''}", r.picked if LANG == 'zh' else r.picked.replace('无', 'none'), f'{r.oos_rank} / {r.n}', pct(r.ret_picked), pct(r.ret_v4), pct(r.ret_v3m), pct(r.ret_v3), pct(r.ret_b70)] for r in W.itertuples()],
        ['---', '---'] + ['---:'] * 6) + t('\n参数写法：单股上限 · 每类每周只数 · 单笔额度。每年从 9 万美元重新开始模拟，已扣 0.1% 切换成本。\n',
                                            '\nParameters: single-stock cap · names per category per week · order-size multiplier. Each year restarts from USD 90k, with a 0.1% switching cost.\n'))
    S = pd.read_csv(os.path.join(D, 'walkforward_summary.csv')); S = S[S.span == '2016–至今']
    write('val_wf_sum.md', table(t(['做法', '年化（2016 至今）', '最差一年', '跑赢 70/30 的年数'], ['Method', 'CAGR (2016 to date)', 'Worst year', 'Years beating 70/30']),
        [[tr(r.method), pct(r.cagr, False), pct(r.worst_year), f'{r.beat_b70} / {r.years}'] for r in S.itertuples()], ['---'] + ['---:'] * 3))
    P = pd.read_csv(os.path.join(D, 'pbo.csv'))
    write('val_pbo.md', table(t(['检验', '过拟合概率 PBO', '样本内最优的夏普', '它在样本外的夏普', '拆分次数'], ['Test', 'PBO', 'Sharpe of in-sample best', 'Its out-of-sample Sharpe', 'Splits']),
        [[tr(r.test), f'{r.pbo:.0%}', f'{r.is_sharpe:.2f}', f'{r.oos_sharpe:.2f}', f'{r.n_splits:,}'] for r in P.itertuples()], ['---'] + ['---:'] * 4))
    Q = pd.read_csv(os.path.join(D, 'dsr.csv'))
    write('val_dsr.md', table(t(['检验', '假设试过的组合数', 'v4 夏普', '运气能达到的夏普', '不扣试验次数的显著性', 'Deflated Sharpe'],
                                ['Test', 'Trials assumed', 'v4 Sharpe', 'Sharpe reachable by luck', 'Significance (no deflation)', 'Deflated Sharpe']),
        [[tr(r.test), r.trials, f'{r.sr_ann:.2f}', f'{r.sr0_ann:.2f}', f'{r.psr0:.0%}', f'{r.dsr:.0%}'] for r in Q.itertuples()], ['---'] + ['---:'] * 5))
    T = pd.read_csv(os.path.join(D, 'stress.csv'))
    rows = []
    for r in T.itertuples():
        head = [tr(r.mode), '—', '—'] if r.frac == 0 else [tr(r.mode), f'{r.frac:.1%}', f'{r.delist_ret:.0%}']
        rows.append(head + [pct(r.cagr_med, False), f'{r.sharpe_rf_med:.2f}', f'{r.sharpe_rf_p05:.2f}', pct(r.maxdd_med, False),
                            '—' if pd.isna(r.p_beat_b70) else f'{r.p_beat_b70:.0%}'])
    write('val_stress.md', table(t(['选哪些交易', '换掉的比例', '退市收益', '年化（中位数）', '夏普（中位数）', '夏普（最差 5%）', '最大回撤（中位数）', '夏普仍高于 70/30 的概率'],
                                   ['Which trades', 'Share replaced', 'Delisting return', 'CAGR (median)', 'Sharpe (median)', 'Sharpe (worst 5%)', 'Max drawdown (median)', 'P(Sharpe still above 70/30)']),
        rows, ['---', '---:', '---:'] + ['---:'] * 5) + t('\n每种设置蒙特卡洛 500 次，v4 训练期（2015-01 至 2025-10）。\n', '\n500 Monte Carlo runs per setting, v4 training period (2015-01 to 2025-10).\n'))
    C = pd.read_csv(os.path.join(D, 'carhart.csv'))
    def f(v, tt): return '—' if pd.isna(v) else (f'{v:.2f}（{tt:.1f}）' if LANG == 'zh' else f'{v:.2f} ({tt:.1f})')
    rows = [[tr(r.span.split(' ')[0]), tr(r.strategy), tr(r.model), (f'{r.alpha_ann:+.1%}（{r.t_alpha:.1f}）' if LANG == 'zh' else f'{r.alpha_ann:+.1%} ({r.t_alpha:.1f})'),
             (f'{r.alpha_lo:+.1%} ~ {r.alpha_hi:+.1%}' if 'alpha_lo' in C else '—'),
             f(r.mkt_rf, r.t_mkt_rf), f(r.smb, r.t_smb), f(r.hml, r.t_hml), f(r.mom, r.t_mom), f(r.qqq, r.t_qqq) if 'qqq' in C and not pd.isna(r.qqq) else '—', f'{r.r2:.2f}']
            for r in C.itertuples() if not (r.strategy.startswith('70%') and 'QQQ' in r.model)]
    write('val_carhart.md', table(t(['区间', '策略', '模型', '年化 α（t 值）', 'α 的 95% 置信区间', '市场', '规模 SMB', '价值 HML', '动量 MOM', 'QQQ', 'R²'],
                                    ['Period', 'Strategy', 'Model', 'Alpha p.a. (t)', 'Alpha 95% CI', 'Market', 'Size SMB', 'Value HML', 'Momentum MOM', 'QQQ', 'R²']), rows, ['---'] * 3 + ['---:'] * 8)
          + t('\n括号里是 Newey-West t 值（5 天滞后），|t| > 2 大致相当于 5% 显著。因子数据来自 Kenneth French 数据库（`data/ff_factors_daily.csv`）。\n',
              '\nNewey-West t-statistics (5 lags) in brackets; |t| > 2 is roughly significant at 5%. Factor data from the Kenneth French library (`data/ff_factors_daily.csv`).\n'))


def execution():
    """Execution-assumption sensitivity (research/runs/execution_check/compare.csv, from configs/experiments/execution_check.yaml)."""
    p = os.path.join(ROOT, 'research', 'runs', 'execution_check', 'compare.csv')
    if not os.path.exists(p): return write('exec.md', missing('research/runs/execution_check/compare.csv'))
    import pandas as pd
    ZH = {'in use': '现行', 'traded prices + dividends': '实际成交价 + 现金股息', 'no exits on fill day': '成交当天不查止盈止损',
          'both exits on fill day': '成交当天两者都查（止损优先）', 'fill needs 0.25% below limit': '最低价低于限价 0.25% 才成交',
          'stop slippage 0.5%': '止损多滑 0.5%', 'cash rate minus 0.3%': '现金利率减 0.3%', 'all conservative': '以上不利假设全部叠加'}
    C = pd.read_csv(p); order = list(dict.fromkeys(C.variant))
    T = C[C.window == 'train_full'].set_index('variant'); R = C[C.window == 'reference'].set_index('variant')
    rows = []
    for v in order:
        strat, a = [x.strip() for x in v.split('|')]
        rows.append([strat, ZH.get(a, a) if LANG == 'zh' else a, pct(T.cagr[v], False), f'{T.sharpe_rf[v]:.2f}', pct(T.maxdd[v], False), int(T.trades[v]),
                     pct(R.cagr[v], False), f'{R.max_single[v]:.0%}'])
    write('exec.md', table(t(['策略', '模拟假设', '训练年化', '训练夏普（扣无风险）', '训练回撤', '训练交易笔数', '参考期年化', '参考期单股最高'],
                             ['Policy', 'Assumption', 'Train CAGR', 'Train Sharpe (excess)', 'Train drawdown', 'Train trades', 'Reference CAGR', 'Reference max single']),
                           rows, ['---', '---'] + ['---:'] * 6)
          + t('\n配置 `configs/experiments/execution_check.yaml`；策略参数都不变，只换模拟方式。\n', '\nConfig `configs/experiments/execution_check.yaml`; strategy parameters unchanged, only the simulation assumptions differ.\n'))

def wlab(w):
    return {'train_2015_18': '2015–18', 'train_2019_22': '2019–22', 'train_2023_25': '2023–25.10', 'train_full': t('训练全段', 'Train full'), 'reference': t('参考期*', 'Reference*')}.get(w, w)

def label(x):
    from labels import zh
    return zh(x) if LANG == 'zh' else x

def pit():
    p = os.path.join(ROOT, 'research', 'runs', 'pit_compare', 'compare.csv')
    if not os.path.exists(p): return write('pit.md', missing('research/runs/pit_compare/compare.csv'))
    import pandas as pd
    C = pd.read_csv(p); C['variant'] = C.variant.map(label); order = list(dict.fromkeys(C.variant))
    T = C[C.window == 'train_full'].set_index('variant').reindex(order); R = C[C.window == 'reference'].set_index('variant').reindex(order)
    S = C.pivot(index='variant', columns='window', values='sharpe_rf').reindex(index=order)
    rows = [[i, pct(T.cagr[i], False), pct(T.maxdd[i], False), f'{T.sharpe_rf[i]:.2f}', pct(T.alpha_qqq[i]),
             ' / '.join(f'{S.loc[i, w]:.2f}' for w in ['train_2015_18', 'train_2019_22', 'train_2023_25']), pct(R.cagr[i], False)] for i in order]
    write('pit.md', table(t(['方案', '训练年化', '训练回撤', '训练夏普（扣无风险）', '年化 α（对 QQQ）', '三段夏普', '参考期年化'],
                            ['Variant', 'Train CAGR', 'Train drawdown', 'Train Sharpe (excess)', 'Alpha vs QQQ', 'Sharpe by segment', 'Reference CAGR']), rows))

def compare():
    p = os.path.join(ROOT, 'research', 'compare_current', 'compare.csv')
    if not os.path.exists(p): return write('compare.md', missing('research/compare_current/compare.csv'))
    import pandas as pd
    C = pd.read_csv(p); C['variant'] = C.variant.map(label); order = list(dict.fromkeys(C.variant)); wins = list(dict.fromkeys(C.window))
    S = C.pivot(index='variant', columns='window', values='sharpe').reindex(index=order, columns=wins)
    out = [t('**夏普**\n', '**Sharpe**\n'), table([t('方案', 'Variant')] + [wlab(w) for w in wins], [[i] + [f'{v:.2f}' for v in r] for i, r in S.iterrows()])]
    T = C[C.window == 'train_full'].set_index('variant').reindex(order); R = C[C.window == 'reference'].set_index('variant').reindex(order)
    out += [t('\n**训练全段与参考期**\n', '\n**Full training period and reference period**\n'),
            table(t(['方案', '训练年化', '训练波动', '训练回撤', '训练单股最高', '参考期年化', '参考期回撤', '参考期单股最高'],
                    ['Variant', 'Train CAGR', 'Train volatility', 'Train drawdown', 'Train max single', 'Reference CAGR', 'Reference drawdown', 'Reference max single']),
        [[i, pct(T.cagr[i], False), pct(T.vol[i], False), pct(T.maxdd[i], False), f'{T.max_single[i]:.0%}', pct(R.cagr[i], False), pct(R.maxdd[i], False), f'{R.max_single[i]:.0%}'] for i in order])]
    ref = C[C.window == 'reference'].iloc[0]
    out.append(t(f"\n\\*参考期 = {ref.start} 至 {ref.end}。对 v3 是样本外；挑选 v4 时已看过，对 v4 不算样本外。表格来自 `research/compare_current/compare.csv`。\n",
                 f"\n\\*Reference = {ref.start} to {ref.end}. Out of sample for v3; already seen when v4 was chosen, so not out of sample for v4. From `research/compare_current/compare.csv`.\n"))
    write('compare.md', '\n'.join(out))

def capgrid(run='v4_cap_grid', out='capgrid.md', top=10):
    p = os.path.join(ROOT, 'research', 'runs', run, 'selection.csv')
    if not os.path.exists(p): return write(out, missing(f'research/runs/{run}/selection.csv'))
    import pandas as pd
    S = pd.read_csv(p); S['rank'] = S.score.rank(ascending=False, method='first').astype(int); S = S.sort_values('rank')
    def val(x):
        x = str(x)
        if x in ('无', 'None', 'null', 'none'): return None
        return float(x[:-1]) / 100 if x.endswith('%') else float(x)
    def lab(o):   # 'cap_single=0.15·per_cat=1·slot_mult=3' (older labels may say 15% or 3.0; none/无 = no cap)
        d = {k: val(v) for k, v in (x.split('=') for x in o.split('·'))}
        c = d.get('cap_single')
        return (None if c is None else f'{c:.0%}'), str(int(d.get('per_cat', 1))), f"×{d.get('slot_mult', 2):g}"
    rows = []
    for _, r in S.iterrows():
        c, k, m = lab(r.option); tag = {('10%', '2', '×3'): t('（v4 采用）', ' (v4)'), (None, '1', '×2'): ' (v3)' if LANG == 'en' else '（v3）'}.get((c, k, m), '')
        if r['rank'] <= top or tag:
            rows.append([r['rank'], (c or t('无', 'none')) + tag, k, m, f'{r.score:.2f}', pct(r['cagr|train_full'], False), pct(r['maxdd|train_full'], False),
                         pct(r['vol|train_full'], False), f"{r['max_single|train_full']:.0%}"])
    write(out, table(t(['名次', '单股上限', '每类每周', '额度', '平均夏普', '训练年化', '训练回撤', '年化波动', '单股最高'],
                       ['Rank', 'Single-stock cap', 'Per category / week', 'Size', 'Mean Sharpe', 'Train CAGR', 'Train drawdown', 'Volatility', 'Max single']), rows)
          + t(f"\n共 {len(S)} 组；完整结果见 `research/runs/{run}/selection.csv`。\n", f"\n{len(S)} combinations; full results in `research/runs/{run}/selection.csv`.\n"))

def pit_capgrid():
    capgrid('pit_cap_grid', 'pit_capgrid.md')

def policy_diff():
    """Which parameters each compared policy changes relative to v3 (read from the policy files)."""
    import curves
    S = curves.strategies(); base = S[0]['P']; keys = []
    def flat(P, pre=''):
        o = {}
        for k, v in P.items():
            if k in ('name', 'version', 'note', 'trained_on', 'paper_start', 'probs', 'qt', 'qgrid', 'universe', 'cats', 'cn', 'catname', 'picks', 'picks_schedule', 'pit_rule'): continue
            if isinstance(v, dict): o.update(flat(v, pre + k + '.'))
            else: o[pre + k] = v
        return o
    fb = flat(base); fs = [flat(s['P']) for s in S]
    for fx in fs:
        for k, v in fx.items():
            if fb.get(k) != v and k not in keys: keys.append(k)
    show = lambda v: t('无', 'none') if v is None else (f'{v:g}' if isinstance(v, float) else str(v))
    rows = [[f'`{k}`'] + [show(fx.get(k)) for fx in fs] for k in keys]
    rows.append([t('代表股', 'Representatives')] + [(t('每年 1 月按时点市值重选（`pit_rule`）', 're-picked every January by point-in-time market cap (`pit_rule`)') if s['P'].get('pit_rule')
                                                    else t('固定 ', 'fixed ') + str(sum(len(v) for v in s['P']['picks'].values())) + t(' 只', ' names')) for s in S])
    write('policy_diff.md', table([t('参数', 'Parameter')] + [s['id'] for s in S], rows, ['---'] + [':---:'] * len(S))
          + t('\n只列出与 v3 不同的参数，读自各策略文件。\n', '\nOnly parameters that differ from v3, read from the policy files.\n'))

# ---------------------------------------------------------------- static assets
def assets():
    import curves
    os.makedirs(STATIC, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, 'tools', 'vendor', 'd3.v7.9.0.min.js'), os.path.join(STATIC, 'd3.min.js'))
    data = curves.build(); data = {k: v for k, v in data.items() if k != 'fingerprint'}
    if LANG == 'en':
        data['labels'] = {k: curves.LABEL_EN.get(k, v) for k, v in data['labels'].items()}
    open(os.path.join(STATIC, 'curves.js'), 'w', encoding='utf-8').write('window.__CURVES__ = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')

def generate(app=None):
    global LANG, GEN, STATIC
    if app is not None:
        LANG = 'en' if str(app.config.language or '').lower().startswith('en') else 'zh'
        GEN = os.path.join(app.srcdir, '_generated'); STATIC = os.path.join(app.srcdir, '_static', 'gen')
    for f in (per_strategy, market, alerts, v4, v4_orders, macro, macro_chart, volume,
              v4_picks, v34, params_table, experiments, validation, execution, pit, compare, capgrid, pit_capgrid, policy_diff, assets):
        try: f()
        except Exception as e: print(f'[gen_results] {f.__name__} failed: {e}')

def setup(app):
    app.connect('builder-inited', lambda app: generate(app))
    return {'version': '3.0', 'parallel_read_safe': True}
