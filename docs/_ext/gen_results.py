"""Sphinx 扩展：每次构建前，从项目数据生成页面里的表格、卡片和交互图数据。

只读：dash/*.json、research/compare_current/compare.csv、research/runs/v4_cap_grid/selection.csv、
各策略文件（configs/experiments/compare_current.yaml 的 compare 列表）。
写出（都在 .gitignore 里）：
  docs/_generated/*.md         被各页面 ``{include}``
  docs/_static/gen/curves.js   交互收益曲线的数据（内嵌，file:// 也能打开）
  docs/_static/gen/d3.min.js   d3（从 tools/vendor 复制）
  docs/_static/gen/macro.svg    宏观月度图
任何一步缺数据只写一行说明，不让构建失败。"""
import json, os, shutil, sys, datetime as dt

DOCS = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(DOCS)
GEN = os.path.join(DOCS, '_generated'); STATIC = os.path.join(DOCS, '_static', 'gen')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

STRATS = [('v3', 'v3（在用）', 'dash'), ('v4', 'v4（候选）', os.path.join('dash', 'v4'))]   # 页面上的 v3 / v4 切换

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

def both(fn, name):
    """每个策略各生成一份，包在 <div class="strat" data-strat="..."> 里，页面顶部的切换按钮决定显示哪一份。"""
    parts = []
    for sid, lab, d in STRATS:
        try: body = fn(d) or ''
        except Exception as e: body = f'_{lab} 的数据生成失败：{e}_\n'
        if not os.path.exists(os.path.join(ROOT, d, 'meta.json')): body = f'_还没有 {lab} 的数据（{d}/），运行 `bash run.sh` 或 `bash tools/local_update.sh`。_\n'
        parts.append(f'```{{raw}} html\n<div class="strat" data-strat="{sid}">\n```\n\n{body}\n\n```{{raw}} html\n</div>\n```\n')
    write(name, '\n'.join(parts))

def per_strategy():
    for fn, name in [(kpis, 'kpis.md'), (orders, 'orders.md'), (holdings, 'holdings.md'), (picks_all, 'picks_all.md'), (trades, 'trades.md'),
                     (v3_stats, 'v3_stats.md'), (attribution, 'attribution.md')]:
        both(fn, name)

# ---------------------------------------------------------------- 首页
def kpis(d='dash'):
    M, P = _j('meta', d), _j('portfolio', d)
    if not (M and P): return ('_没有找到 dash/meta.json 或 dash/portfolio.json，先运行 `bash run.sh`。_\n')
    m, p = M[0], P[0]
    cards = [('模拟盘净值', num(p['equity']), f"9 万美元，{p['start']} 起", None),
             ('累计收益', pct(p['ret']), ('封存期（样本外）' if m['paper_start'] <= p['start'] else f"参考；前向从 {m['paper_start']} 起算"), p['ret']),
             ('最大回撤', pct(p['maxdd'], False), '封存期以来', None),
             ('个股持仓', f"{p['n_open']} 笔", f"成本 {num(p['invested'])}", None),
             ('QQQ', num((p.get('spy_core') or 0) + (p.get('spy_idle') or 0)), '长期仓 + 闲置资金', None),
             ('现金', num(p['cash']), f"利息累计 {num(p.get('interest'))}", None),
             ('下周新单', num(p['next_total']), f"本月已用 {p['month_used']}/{p['monthly_max']}", None),
             ('大盘', p['regime'].replace('标普', '标普 '), '只提示，不减仓', None)]
    html = '<div class="kpis">' + ''.join(
        f'<div class="kpi"><div class="k">{k}</div><div class="v{cls(c)}">{v}</div><div class="s">{s}</div></div>' for k, v, s, c in cards) + '</div>'
    return (f"数据截至 **{m['asof']}** 美东收盘，文档生成于 {dt.date.today()}。暂停买入：{p['paused']}。\n\n```{{raw}} html\n{html}\n```\n")

def market():
    K = _j('market')
    if not K: return write('market.md', '')
    write('market.md', table(['指标', '最新', '本周', '近1月', '年初至今'], [[k['label'], k['last'], pct(k['wk']), pct(k['m1']), pct(k['ytd'])] for k in K]))

def alerts():
    A = _j('alerts')
    if not A: return write('alerts.md', '_没有 dash/alerts.json。_\n')
    write('alerts.md', table(['级别', '种类', '内容'], [[a['level'], a['kind'], a['msg']] for a in A], ['---', '---', '---']))

def v4():
    V = _j('v4_summary')
    if not V: return write('v4.md', '_没有 dash/v4_summary.json。_\n')
    rows = [[r['label'], '未开始' if str(r['status']).startswith('前向记录从') else r['status'], pct(r.get('fwd_ret')), pct(r.get('fwd_maxdd'), False),
             num(r['equity_now']), r['n_names'], f"{r['top_weight']:.0%}"] for r in V]
    write('v4.md', f"前向成绩从 **{V[0]['start']}** 收盘起算。\n\n" + table(['方案', '前向状态', '前向收益', '前向回撤', '当前净值', '个股只数', '最大单股'], rows, ['---', '---'] + ['---:'] * 5))

def v4_orders():
    O, P = _j('v4_orders'), _j('v4_positions')
    out = []
    if P: out += ['**当前个股持仓**\n', table(['方案', '股票', '买入日', '买入价', '股数', '市值', '占净值', '收益', '止盈价', '止损价'],
        [[r['ver'], f"{r['cn']}（{r['s']}）", r['fill_date'], r['buy'], r['shares'], num(r['value']), f"{r['weight']:.1%}", pct(r['ret']), r['tp'], r['sl']] for r in P],
        ['---', '---', '---'] + ['---:'] * 7)]
    if O: out += ['\n**下周新单**\n', table(['方案', '排序', '股票', '限价', '股数', '金额', '止盈价', '止损价'],
        [[r['ver'], r['rank'], f"{r['cn']}（{r['s']}）", r['buy'], r['shares'], num(r['amount']), r['tp'], r['sl']] for r in O], ['---', '---:', '---'] + ['---:'] * 5)]
    write('v4_book.md', '\n'.join(out) or '_没有数据。_\n')


def v4_picks():
    """v4 每年 1 月按时点市值重选的代表股（dash/v4_picks.json，由 v4.py 写出）。"""
    S = _j('v4_picks')
    if not S: return write('v4_picks.md', '_没有 dash/v4_picks.json。_\n')
    import pandas as pd
    D = pd.DataFrame(S); names = dict(zip(D.cat, D.catname)); T = D.pivot(index='from', columns='cat', values='picks').sort_index(ascending=False)
    write('v4_picks.md', table(['生效日'] + [names[c].split('（')[0] for c in T.columns], [[i] + list(r) for i, r in T.iterrows()], ['---'] * (len(T.columns) + 1)))


# ---------------------------------------------------------------- 每日页面（原 Claude 仪表板的内容）
def asof_line(d='dash'):
    M = _j('meta', d); return f"数据截至 **{M[0]['asof']}** 美东收盘。" if M else ''

def orders(d='dash'):
    K = _j('picks', d); P = _j('portfolio', d); M = _j('meta', d)
    if not K: return ('_没有 dash/picks.json。_\n')
    rk = sorted([k for k in K if k.get('rank')], key=lambda k: k['rank'])
    hold = M[0]['hold'] if M else 63
    out = [asof_line(d) + f" 限价单下周 5 个交易日内有效；成交后同时挂止盈和止损，都没触发就在第 {hold} 个交易日收盘卖出。按本周跌幅（以波动率折算）从大到小排序，每类每周最多 {(M[0].get('per_cat') or 1) if M else 1} 只" + (f"，单只股票不超过净值 {M[0]['cap_single']:.0%}" if M and M[0].get('cap_single') else '') + "。\n"]
    if rk:
        out.append(table(['排序', '股票', '现价', '限价买入', '股数', '金额', '止盈价', '止盈', '止损价', '止损', '下次财报', '提醒'],
            [[k['rank'], f"{k['cn']}（{k['s']}）", k['price'], k['buy'], k['shares'], num(k['amount']), k['tp'], f"+{k['tp_pct']:.0%}", k['sl'], f"{k['sl_pct']:.0%}", k['earn'], k['earn_note'] or ''] for k in rk],
            ['---:', '---'] + ['---:'] * 9 + ['---']))
        if P: out.append(f"\n合计 **{num(P[0]['next_total'])}** 美元；本月已用 {P[0]['month_used']}/{P[0]['monthly_max']} 笔。\n")
    else:
        out.append('本周没有推荐：候选都已满仓、被暂停，或本月名额已用完。\n')
    return ('\n'.join(out))

def holdings(d='dash'):
    T = _j('trades', d)
    if not T: return ('_没有 dash/trades.json。_\n')
    H = [t for t in T if t['status'] == '持仓中']
    if not H: return ('模拟盘目前没有个股持仓。\n')
    rows = [[f"{t['cn']}（{t['s']}）", t['fill_date'], t['buy'], t['shares'], num(t['buy'] * t['shares']), t['exit'], num(t['exit'] * t['shares']),
             num((t['exit'] - t['buy']) * t['shares']), pct(t['ret']), t['tp'], t['sl']] for t in H]
    return (table(['股票', '买入日', '买入价', '股数', '成本', '现价', '市值', '浮动盈亏', '收益', '止盈价', '止损价'], rows, ['---', '---'] + ['---:'] * 9)
          + '\n成本 = 买入价 × 股数，市值 = 最新收盘价 × 股数；收益扣除往返成本。\n')

def picks_all(d='dash'):
    K = _j('picks', d)
    if not K: return ('_没有 dash/picks.json。_\n')
    short = {1: '医药', 2: '科技', 3: '半导体', 4: '防御消费', 5: '周期'}
    rows = [[f"{k['cn']}（{k['s']}）", short.get(k['cat'], k['cat']), k['status'], k['price'], pct(k['wk']), pct(k['m1']), pct(k['vol_ann'], False),
             k['w_lo'], k['w_hi'], k['q_lo'], k['q_hi'], k['earn']] for k in sorted(K, key=lambda k: k['cat'])]
    return (table(['股票', '类别', '本周状态', '现价', '本周', '近1月', '年化波动', '1周下沿', '1周上沿', '1季下沿', '1季上沿', '下次财报'], rows,
                                ['---', '---', '---'] + ['---:'] * 9)
          + '\n“下沿 / 上沿”：以最新收盘价为起点，未来一段时间最低价的 10% 分位和最高价的 90% 分位（约 80% 的情况落在其间）。“近一年亏损·暂停”：这只股票过去 52 周已平仓的策略交易平均亏损，暂停下新单。\n')

def trades(d='dash'):
    T = _j('trades', d)
    if not T: return ('_没有 dash/trades.json。_\n')
    C = [t for t in T if t['status'] != '持仓中']
    if C:
        n = len(C); win = sum(1 for t in C if t['ret'] > 0); avg = sum(t['ret'] for t in C) / n
        by = {}
        for t in C: by[t['status']] = by.get(t['status'], 0) + 1
        gains = sum(t['ret'] for t in C if t['ret'] > 0); losses = -sum(t['ret'] for t in C if t['ret'] < 0)
        head = (f"已平仓 **{n}** 笔：" + '、'.join(f'{k} {v} 笔' for k, v in sorted(by.items(), key=lambda x: -x[1]))
                + f"。胜率 {win / n:.0%}，每笔平均收益 {pct(avg)}，盈亏比（盈利合计 ÷ 亏损合计，按收益率）{gains / losses:.2f}。持仓中 {len(T) - n} 笔。\n")
    else: head = ''
    rows = [[f"{t['cn']}（{t['s']}）", t['fill_date'], t['buy'], t['shares'], t['status'], t['exit_date'], t['exit'], pct(t['ret'])] for t in T]
    return (head + '\n' + table(['股票', '买入日', '买入价', '股数', '状态', '卖出日', '卖出价 / 现价', '收益'], rows, ['---', '---', '---:', '---:', '---', '---', '---:', '---:']))

def macro():
    M, E = _j('macro'), _j('macro_events')
    out = []
    if E:
        out += ['### 未来的数据发布与议息\n', table(['日期（美东）', '事件', '说明', '距今交易日'], [[e['date'], e['label'], e['note'], e['tdays']] for e in E], ['---', '---', '---', '---:']),
                '\n3 个交易日以内的会出现在风险提示里。\n']
    if M:
        fmtv = lambda r: '—' if r['value'] is None else (f"{r['value']:,.0f}" if r['unit'] == '千人' else f"{r['value']:.2f}")
        chg = lambda r: '—' if r.get('chg') is None else f"{r['chg']:+.2f} {r.get('chg_unit') or ''}".strip()
        for g in dict.fromkeys(r['group'] for r in M):
            out += [f'### {g}\n', table(['指标', '最新', '单位', '时间', '较上期', '说明'],
                    [[r['label'], fmtv(r), r['unit'], r['period'], chg(r), r.get('note') or ''] for r in M if r['group'] == g], ['---', '---:', '---', '---', '---:', '---'])]
    out.append('\n来源：FRED（圣路易斯联储）与美联储官网，每周一更新。只作参考，不进入任何买卖规则。\n')
    write('macro.md', '\n'.join(out) if (M or E) else '_没有宏观数据（dash/macro.json）。_\n')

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
    if not V: return write('volume.md', '_没有 dash/volume.json。_\n')
    rows = [[r['group'], f"{r['name']}（{r['s']}）", r['close'], pct(r['chg']), f"{r['vol']:,}", f"{r['avg20']:,}",
             '—' if r['ratio'] is None else f"{r['ratio']:.2f}", '—' if r.get('wk_ratio') is None else f"{r['wk_ratio']:.2f}", r['flag']] for r in V]
    write('volume.md', table(['组', '股票', '收盘', '当日', '成交量', '20 日均量', '量比', '近5日量比', '标记'], rows, ['---', '---'] + ['---:'] * 6 + ['---'])
          + '\n量比 = 当日成交量 ÷ 之前 20 日平均。下跌且量比 ≥ 2 标为“放量下跌”，会出现在风险提示里。只作参考，不进入买卖规则。\n')

# ---------------------------------------------------------------- 结果页
def v3_stats(d='dash'):
    S = _j('stats', d)
    if not S: return ('_没有 dash/stats.json。_\n')
    f2 = lambda v: '—' if v is None else f'{v:.2f}'
    return (table(['区间', '对象', '累计', '年化', '年化波动', '最大回撤', '夏普（不扣）', '夏普（扣无风险）', 'Sortino', 'Calmar', 'β（QQQ）', '年化 α（QQQ）'],
        [[s['window'], s['who'], pct(s['total']), pct(s['cagr']), pct(s['vol'], False), pct(s['maxdd'], False), f2(s['sharpe']), f2(s.get('sharpe_rf')),
          f2(s.get('sortino')), f2(s.get('calmar')), f2(s.get('beta_qqq')), pct(s.get('alpha_qqq'))] for s in S],
        ['---', '---'] + ['---:'] * 10))

def attribution(d='dash'):
    A = _j('attribution', d)
    if not A: return ('_没有 dash/attribution.json。_\n')
    return (table(['区间', '来源', '盈亏（美元）', '占比'], [[a['window'], a['part'], num(a['pnl']), '—' if a['share'] is None else f"{a['share']:.0%}"] for a in A],
                                  ['---', '---', '---:', '---:']))

BASE_LABEL = {'policy.json': 'v3', 'policy_v4.json': 'v4', 'research/2026-12-03_pit/policy_v3_pitM.json': 'v3（时点选股）'}
SUFFIXES = ('_v3', '_v4')

def experiments():
    """自动收集 research/runs/ 下所有实验，生成“研究过程”页的结果表。

    规则：目录名以 ``exp_`` 开头的都会出现（YAML 里写 ``docs: false`` 可隐藏，写 ``docs: true`` 可让别的名字也出现）。
    同名加 ``_v3`` / ``_v4`` 后缀的实验归为一组（同一个改动换个基础再测），组标题取主实验 YAML 的 ``title``，
    说明取 ``description``。排列顺序按主实验的运行时间。新增实验只要写 YAML、运行 trainer、再重建文档，不用改代码。"""
    import glob, pandas as pd, yaml
    runs = {}
    for d in sorted(glob.glob(os.path.join(ROOT, 'research', 'runs', '*'))):
        name = os.path.basename(d); sel = os.path.join(d, 'selection.csv'); cfgp = os.path.join(d, 'config.resolved.yaml')
        if not (os.path.exists(sel) and os.path.exists(cfgp)): continue
        cfg = yaml.safe_load(open(cfgp, encoding='utf-8')) or {}
        show = cfg.get('docs', name.startswith('exp_'))
        if not show: continue
        key = name
        for suf in SUFFIXES:
            if name.endswith(suf): key = name[: -len(suf)]
        runs.setdefault(key, []).append((name, cfg, sel, os.path.getmtime(sel)))
    if not runs: return write('experiments.md', '_目前没有进行中的实验。_\n')
    order = sorted(runs, key=lambda k: min(r[3] for r in runs[k]))
    out = []
    for key in order:
        group = sorted(runs[key], key=lambda r: (r[0] != key, r[0]))   # 主实验在前
        main = group[0][1]
        out.append(f"### {main.get('title', key).split('（')[0]}\n")
        if main.get('description'): out.append(' '.join(str(main['description']).split()) + '\n')
        out.append(f"配置：`configs/experiments/{key}.yaml`；结果：" + '、'.join(f'`research/runs/{n}/`' for n, *_ in group) + '。\n')
        for name, cfg, sel, _ in group:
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
            head = ['方案', '评分', '较第一行']
            if 'cagr|train_full' in S.columns: head += ['训练年化', '训练回撤', '训练夏普（扣无风险）']
            if has_ref: head += ['参考期年化', '参考期回撤']
            base = BASE_LABEL.get(cfg.get('base_policy'), cfg.get('base_policy'))
            metric = (cfg.get('objective') or {}).get('metric', 'sharpe')
            out.append(f'以 **{base}** 为基础（第一行是现行做法；评分 = 评分窗口 {metric} 的平均，加粗为最高）：\n')
            out.append(table(head, rows, ['---'] + ['---:'] * (len(head) - 1)))
    write('experiments.md', '\n'.join(out))


def validation():
    """验证层的表格（research/2026-12-03_validation/*.csv，由 validate.py 生成）。"""
    import pandas as pd
    D = os.path.join(ROOT, 'research', '2026-12-03_validation')
    if not os.path.exists(os.path.join(D, 'walkforward_years.csv')):
        for n in ('val_wf', 'val_wf_sum', 'val_pbo', 'val_dsr', 'val_stress', 'val_carhart'): write(n + '.md', '_没有验证结果，运行 `python3 research/2026-12-03_validation/validate.py all`。_\n')
        return
    W = pd.read_csv(os.path.join(D, 'walkforward_years.csv'))
    write('val_wf.md', table(['年份', '按过去数据选中的参数', '样本外名次', '选中参数', 'v4 固定', 'v3 · 时点选股', 'v3 固定代表股', '70/30 组合'],
        [[f"{r.year}{'（至今）' if r.partial else ''}", r.picked, f'{r.oos_rank} / {r.n}', pct(r.ret_picked), pct(r.ret_v4), pct(r.ret_v3m), pct(r.ret_v3), pct(r.ret_b70)] for r in W.itertuples()],
        ['---', '---'] + ['---:'] * 6) + '\n参数写法：单股上限 · 每类每周只数 · 单笔额度。每年从 9 万美元重新开始模拟，已扣 0.1% 切换成本。\n')
    S = pd.read_csv(os.path.join(D, 'walkforward_summary.csv')); S = S[S.span == '2016–至今']
    write('val_wf_sum.md', table(['做法', '年化（2016 至今）', '最差一年', '跑赢 70/30 的年数'],
        [[r.method, pct(r.cagr, False), pct(r.worst_year), f'{r.beat_b70} / {r.years}'] for r in S.itertuples()], ['---'] + ['---:'] * 3))
    P = pd.read_csv(os.path.join(D, 'pbo.csv'))
    write('val_pbo.md', table(['检验', '过拟合概率 PBO', '样本内最优的夏普', '它在样本外的夏普', '拆分次数'],
        [[r.test, f'{r.pbo:.0%}', f'{r.is_sharpe:.2f}', f'{r.oos_sharpe:.2f}', f'{r.n_splits:,}'] for r in P.itertuples()], ['---'] + ['---:'] * 4))
    Q = pd.read_csv(os.path.join(D, 'dsr.csv'))
    write('val_dsr.md', table(['检验', '假设试过的组合数', 'v4 夏普', '运气能达到的夏普', '不扣试验次数的显著性', 'Deflated Sharpe'],
        [[r.test, r.trials, f'{r.sr_ann:.2f}', f'{r.sr0_ann:.2f}', f'{r.psr0:.0%}', f'{r.dsr:.0%}'] for r in Q.itertuples()], ['---'] + ['---:'] * 5))
    T = pd.read_csv(os.path.join(D, 'stress.csv'))
    rows = []
    for r in T.itertuples():
        head = [r.mode, '—', '—'] if r.frac == 0 else [r.mode, f'{r.frac:.1%}', f'{r.delist_ret:.0%}']
        rows.append(head + [pct(r.cagr_med, False), f'{r.sharpe_rf_med:.2f}', f'{r.sharpe_rf_p05:.2f}', pct(r.maxdd_med, False),
                            '—' if pd.isna(r.p_beat_b70) else f'{r.p_beat_b70:.0%}'])
    write('val_stress.md', table(['选哪些交易', '换掉的比例', '退市收益', '年化（中位数）', '夏普（中位数）', '夏普（最差 5%）', '最大回撤（中位数）', '夏普仍高于 70/30 的概率'],
        rows, ['---', '---:', '---:'] + ['---:'] * 5) + '\n每种设置蒙特卡洛 500 次，v4 训练期（2015-01 至 2025-10）。\n')
    C = pd.read_csv(os.path.join(D, 'carhart.csv'))
    def f(v, t): return '—' if pd.isna(v) else f'{v:.2f}（{t:.1f}）'
    rows = [[r.span.split(' ')[0], r.strategy, r.model, f'{r.alpha_ann:+.1%}（{r.t_alpha:.1f}）', f(r.mkt_rf, r.t_mkt_rf), f(r.smb, r.t_smb), f(r.hml, r.t_hml),
             f(r.mom, r.t_mom), f(r.qqq, r.t_qqq) if 'qqq' in C and not pd.isna(r.qqq) else '—', f'{r.r2:.2f}'] for r in C.itertuples() if not (r.strategy.startswith('70%') and 'QQQ' in r.model)]
    write('val_carhart.md', table(['区间', '策略', '模型', '年化 α（t 值）', '市场', '规模 SMB', '价值 HML', '动量 MOM', 'QQQ', 'R²'], rows, ['---'] * 3 + ['---:'] * 7)
          + '\n括号里是 Newey-West t 值（5 天滞后），|t| > 2 大致相当于 5% 显著。因子数据来自 Kenneth French 数据库（`data/ff_factors_daily.csv`）。\n')

WLAB = {'train_2015_18': '2015–18', 'train_2019_22': '2019–22', 'train_2023_25': '2023–25.10', 'train_full': '训练全段', 'reference': '参考期*'}

def pit():
    p = os.path.join(ROOT, 'research', 'runs', 'pit_compare', 'compare.csv')
    if not os.path.exists(p): return write('pit.md', '_没有 research/runs/pit_compare/compare.csv。_\n')
    import pandas as pd
    C = pd.read_csv(p); order = list(dict.fromkeys(C.variant))
    T = C[C.window == 'train_full'].set_index('variant').reindex(order); R = C[C.window == 'reference'].set_index('variant').reindex(order)
    S = C.pivot(index='variant', columns='window', values='sharpe_rf').reindex(index=order)
    rows = [[i, pct(T.cagr[i], False), pct(T.maxdd[i], False), f'{T.sharpe_rf[i]:.2f}', pct(T.alpha_qqq[i]),
             ' / '.join(f'{S.loc[i, w]:.2f}' for w in ['train_2015_18', 'train_2019_22', 'train_2023_25']), pct(R.cagr[i], False)] for i in order]
    write('pit.md', table(['方案', '训练年化', '训练回撤', '训练夏普（扣无风险）', '年化 α（对 QQQ）', '三段夏普', '参考期年化'], rows))

def compare():
    p = os.path.join(ROOT, 'research', 'compare_current', 'compare.csv')
    if not os.path.exists(p): return write('compare.md', '_没有 research/compare_current/compare.csv，运行 `python3 -m trainer eval configs/experiments/compare_current.yaml`。_\n')
    import pandas as pd
    C = pd.read_csv(p); order = list(dict.fromkeys(C.variant)); wins = list(dict.fromkeys(C.window))
    S = C.pivot(index='variant', columns='window', values='sharpe').reindex(index=order, columns=wins)
    out = ['**夏普**\n', table(['方案'] + [WLAB.get(w, w) for w in wins], [[i] + [f'{v:.2f}' for v in r] for i, r in S.iterrows()])]
    T = C[C.window == 'train_full'].set_index('variant').reindex(order); R = C[C.window == 'reference'].set_index('variant').reindex(order)
    out += ['\n**训练全段与参考期**\n', table(['方案', '训练年化', '训练波动', '训练回撤', '训练单股最高', '参考期年化', '参考期回撤', '参考期单股最高'],
        [[i, pct(T.cagr[i], False), pct(T.vol[i], False), pct(T.maxdd[i], False), f'{T.max_single[i]:.0%}', pct(R.cagr[i], False), pct(R.maxdd[i], False), f'{R.max_single[i]:.0%}'] for i in order])]
    ref = C[C.window == 'reference'].iloc[0]
    out.append(f"\n\\*参考期 = {ref.start} 至 {ref.end}。对 v3 是样本外；挑选 v4 时已看过，对 v4 不算样本外。表格来自 `research/compare_current/compare.csv`。\n")
    write('compare.md', '\n'.join(out))

def capgrid(run='v4_cap_grid', out='capgrid.md', top=10):
    p = os.path.join(ROOT, 'research', 'runs', run, 'selection.csv')
    if not os.path.exists(p): return write(out, f'_没有 research/runs/{run}/selection.csv。_\n')
    import pandas as pd
    S = pd.read_csv(p); S['rank'] = S.score.rank(ascending=False, method='first').astype(int); S = S.sort_values('rank')
    def val(x):
        x = str(x)
        if x in ('无', 'None', 'null'): return None
        return float(x[:-1]) / 100 if x.endswith('%') else float(x)
    def lab(o):   # 'cap_single=0.15·per_cat=1·slot_mult=3'（旧版标签里可能是 15% 或 3.0）
        d = {k: val(v) for k, v in (x.split('=') for x in o.split('·'))}
        c = d.get('cap_single')
        return ('无' if c is None else f'{c:.0%}'), str(int(d.get('per_cat', 1))), f"×{d.get('slot_mult', 2):g}"
    rows = []
    for _, r in S.iterrows():
        c, k, m = lab(r.option); tag = {('10%', '2', '×3'): '（v4 采用）', ('无', '1', '×2'): '（v3）'}.get((c, k, m), '')
        if r['rank'] <= top or tag:
            rows.append([r['rank'], c + tag, k, m, f'{r.score:.2f}', pct(r['cagr|train_full'], False), pct(r['maxdd|train_full'], False),
                         pct(r['vol|train_full'], False), f"{r['max_single|train_full']:.0%}"])
    write(out, table(['名次', '单股上限', '每类每周', '额度', '平均夏普', '训练年化', '训练回撤', '年化波动', '单股最高'], rows)
          + f"\n共 {len(S)} 组；完整结果见 `research/runs/{run}/selection.csv`。\n")

def pit_capgrid():
    capgrid('pit_cap_grid', 'pit_capgrid.md')

def policy_diff():
    """各对照策略相对 v3 改了哪些参数（读策略文件，不手写）。"""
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
    for f in fs:
        for k, v in f.items():
            if fb.get(k) != v and k not in keys: keys.append(k)
    show = lambda v: '无' if v is None else (f'{v:g}' if isinstance(v, float) else str(v))
    rows = [[f'`{k}`'] + [show(f.get(k)) for f in fs] for k in keys]
    rows.append(['代表股'] + [('每年 1 月按时点市值重选（`pit_rule`）' if s['P'].get('pit_rule') else '固定 ' + str(sum(len(v) for v in s['P']['picks'].values())) + ' 只') for s in S])
    write('policy_diff.md', table(['参数'] + [s['id'] for s in S], rows, ['---'] + [':---:'] * len(S)) + '\n只列出与 v3 不同的参数，读自各策略文件。\n')

# ---------------------------------------------------------------- 静态资源
def assets():
    import curves
    os.makedirs(STATIC, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, 'tools', 'vendor', 'd3.v7.9.0.min.js'), os.path.join(STATIC, 'd3.min.js'))
    data = curves.build(); data = {k: v for k, v in data.items() if k != 'fingerprint'}
    open(os.path.join(STATIC, 'curves.js'), 'w', encoding='utf-8').write('window.__CURVES__ = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')

def generate(app=None):
    for f in (per_strategy, market, alerts, v4, v4_orders, macro, macro_chart, volume,
              v4_picks, experiments, validation, pit, compare, capgrid, pit_capgrid, policy_diff, assets):
        try: f()
        except Exception as e: print(f'[gen_results] {f.__name__} 失败：{e}')

def setup(app):
    app.connect('builder-inited', lambda app: generate(app))
    return {'version': '2.0', 'parallel_read_safe': True}
