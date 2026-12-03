"""Sphinx 扩展：每次构建前，从项目数据生成页面里的表格、卡片和交互图数据。

只读：dash/*.json、research/compare_current/compare.csv、research/runs/v4_cap_grid/selection.csv、
各策略文件（configs/experiments/compare_current.yaml 的 compare 列表）。
写出（都在 .gitignore 里）：
  docs/_generated/*.md         被各页面 ``{include}``
  docs/_static/gen/curves.js   交互收益曲线的数据（内嵌，file:// 也能打开）
  docs/_static/gen/d3.min.js   d3（从 tools/vendor 复制）
  docs/_static/dashboard.html  离线仪表板
任何一步缺数据只写一行说明，不让构建失败。"""
import json, os, shutil, sys, datetime as dt

DOCS = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(DOCS)
GEN = os.path.join(DOCS, '_generated'); STATIC = os.path.join(DOCS, '_static', 'gen')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def _j(name):
    p = os.path.join(ROOT, 'dash', name + '.json')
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

# ---------------------------------------------------------------- 首页
def kpis():
    M, P = _j('meta'), _j('portfolio')
    if not (M and P): return write('kpis.md', '_没有找到 dash/meta.json 或 dash/portfolio.json，先运行 `bash run.sh`。_\n')
    m, p = M[0], P[0]
    cards = [('模拟盘净值', num(p['equity']), f"9 万美元，{p['start']} 起", None),
             ('累计收益', pct(p['ret']), 'v3 封存期（样本外）', p['ret']),
             ('最大回撤', pct(p['maxdd'], False), '封存期以来', None),
             ('个股持仓', f"{p['n_open']} 笔", f"成本 {num(p['invested'])}", None),
             ('QQQ', num((p.get('spy_core') or 0) + (p.get('spy_idle') or 0)), '长期仓 + 闲置资金', None),
             ('现金', num(p['cash']), f"利息累计 {num(p.get('interest'))}", None),
             ('下周新单', num(p['next_total']), f"本月已用 {p['month_used']}/{p['monthly_max']}", None),
             ('大盘', p['regime'].replace('标普', '标普 '), '只提示，不减仓', None)]
    html = '<div class="kpis">' + ''.join(
        f'<div class="kpi"><div class="k">{k}</div><div class="v{cls(c)}">{v}</div><div class="s">{s}</div></div>' for k, v, s, c in cards) + '</div>'
    write('kpis.md', f"数据截至 **{m['asof']}** 美东收盘，文档生成于 {dt.date.today()}。暂停买入：{p['paused']}。\n\n```{{raw}} html\n{html}\n```\n")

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

# ---------------------------------------------------------------- 结果页
def v3_stats():
    S = _j('stats')
    if not S: return write('v3_stats.md', '_没有 dash/stats.json。_\n')
    f2 = lambda v: '—' if v is None else f'{v:.2f}'
    write('v3_stats.md', table(['区间', '对象', '累计', '年化', '年化波动', '最大回撤', '夏普（不扣）', '夏普（扣无风险）', 'Sortino', 'Calmar', 'β（QQQ）', '年化 α（QQQ）'],
        [[s['window'], s['who'], pct(s['total']), pct(s['cagr']), pct(s['vol'], False), pct(s['maxdd'], False), f2(s['sharpe']), f2(s.get('sharpe_rf')),
          f2(s.get('sortino')), f2(s.get('calmar')), f2(s.get('beta_qqq')), pct(s.get('alpha_qqq'))] for s in S],
        ['---', '---'] + ['---:'] * 10))

def attribution():
    A = _j('attribution')
    if not A: return write('attribution.md', '_没有 dash/attribution.json。_\n')
    write('attribution.md', table(['区间', '来源', '盈亏（美元）', '占比'], [[a['window'], a['part'], num(a['pnl']), '—' if a['share'] is None else f"{a['share']:.0%}"] for a in A],
                                  ['---', '---', '---:', '---:']))

EXPS = [('exp_regime', '大盘环境过滤', [('v4C', ''), ('v3', '_v3')]),
        ('exp_trailing', '移动止盈 / 涨后止损上移', [('v4C', ''), ('v3', '_v3')]),
        ('exp_trailing_robust', '涨后止损移到成本：触发点稳健性', [('v4C', ''), ('v4A', '_v4a')]),
        ('exp_volstop', '按波动率止损', [('v4C', ''), ('v3', '_v3')])]

def experiments():
    """三项重测：每个实验在 v4C 和 v3 两个基础上的结果（训练期三段扣无风险夏普平均 = 评分；参考期只看）。"""
    import pandas as pd
    out = []
    for e, title, bases in EXPS:
        out.append(f'### {title}\n')
        for base, suffix in bases:
            p = os.path.join(ROOT, 'research', 'runs', e + suffix, 'selection.csv')
            if not os.path.exists(p): out.append(f'_{base} 基础：还没有结果（`python3 -m trainer run configs/experiments/{e}{suffix}.yaml`）。_\n'); continue
            S = pd.read_csv(p); best = S.score.idxmax(); base_row = S.iloc[0]
            rows = []
            for i, r in S.iterrows():
                rows.append([('**' + r.option + '**') if i == best else r.option, f'{r.score:.2f}', f"{r.score - base_row.score:+.2f}",
                             pct(r['cagr|train_full'], False), pct(r['maxdd|train_full'], False), f"{r['sharpe_rf|train_full']:.2f}",
                             pct(r['cagr|reference'], False), pct(r['maxdd|reference'], False)])
            out.append(f'以 **{base}** 为基础（第一行是现行做法）：\n')
            out.append(table(['方案', '评分', '较现行', '训练年化', '训练回撤', '训练夏普（扣无风险）', '参考期年化', '参考期回撤'], rows,
                             ['---'] + ['---:'] * 7))
    write('experiments.md', '\n'.join(out))

WLAB = {'train_2015_18': '2015–18', 'train_2019_22': '2019–22', 'train_2023_25': '2023–25.10', 'train_full': '训练全段', 'reference': '参考期*'}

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
    out.append(f"\n\\*参考期 = {ref.start} 至 {ref.end}。挑选 v4 时已看过，不算样本外。表格来自 `research/compare_current/compare.csv`。\n")
    write('compare.md', '\n'.join(out))

def capgrid(top=10):
    p = os.path.join(ROOT, 'research', 'runs', 'v4_cap_grid', 'selection.csv')
    if not os.path.exists(p): return write('capgrid.md', '_没有 research/runs/v4_cap_grid/selection.csv。_\n')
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
        c, k, m = lab(r.option); tag = {('15%', '1', '×2'): '（v4A）', ('10%', '2', '×3'): '（v4C）', ('无', '1', '×2'): '（v3）'}.get((c, k, m), '')
        if r['rank'] <= top or tag:
            rows.append([r['rank'], c + tag, k, m, f'{r.score:.2f}', pct(r['cagr|train_full'], False), pct(r['maxdd|train_full'], False),
                         pct(r['vol|train_full'], False), f"{r['max_single|train_full']:.0%}"])
    write('capgrid.md', table(['名次', '单股上限', '每类每周', '额度', '平均夏普', '训练年化', '训练回撤', '年化波动', '单股最高'], rows)
          + f"\n共 {len(S)} 组；完整结果见 `research/runs/v4_cap_grid/selection.csv`。\n")

def policy_diff():
    """各对照策略相对 v3 改了哪些参数（读策略文件，不手写）。"""
    import curves
    S = curves.strategies(); base = S[0]['P']; keys = []
    def flat(P, pre=''):
        o = {}
        for k, v in P.items():
            if k in ('name', 'version', 'note', 'trained_on', 'paper_start', 'probs', 'qt', 'qgrid', 'universe', 'cats', 'cn', 'catname', 'picks'): continue
            if isinstance(v, dict): o.update(flat(v, pre + k + '.'))
            else: o[pre + k] = v
        return o
    fb = flat(base); fs = [flat(s['P']) for s in S]
    for f in fs:
        for k, v in f.items():
            if fb.get(k) != v and k not in keys: keys.append(k)
    show = lambda v: '无' if v is None else (f'{v:g}' if isinstance(v, float) else str(v))
    rows = [[f'`{k}`'] + [show(f.get(k)) for f in fs] for k in keys]
    write('policy_diff.md', table(['参数'] + [s['id'] for s in S], rows, ['---'] + [':---:'] * len(S)) + '\n只列出与 v3 不同的参数，读自各策略文件。\n')

# ---------------------------------------------------------------- 静态资源
def assets():
    import curves
    os.makedirs(STATIC, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, 'tools', 'vendor', 'd3.v7.9.0.min.js'), os.path.join(STATIC, 'd3.min.js'))
    data = curves.build(); data = {k: v for k, v in data.items() if k != 'fingerprint'}
    open(os.path.join(STATIC, 'curves.js'), 'w', encoding='utf-8').write('window.__CURVES__ = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')

def dashboard():
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import build_dashboard
    open(os.path.join(DOCS, '_static', 'dashboard.html'), 'w', encoding='utf-8').write(build_dashboard.build())

def generate(app=None):
    for f in (kpis, market, alerts, v4, v4_orders, v3_stats, attribution, experiments, compare, capgrid, policy_diff, assets, dashboard):
        try: f()
        except Exception as e: print(f'[gen_results] {f.__name__} 失败：{e}')

def setup(app):
    app.connect('builder-inited', lambda app: generate(app))
    return {'version': '2.0', 'parallel_read_safe': True}
