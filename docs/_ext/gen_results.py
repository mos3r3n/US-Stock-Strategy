"""Sphinx 扩展：每次构建前，从项目数据生成首页用的结果表和图。

读取（只读）：dash/meta|portfolio|market|alerts|stats|equity|v4_summary|v4_curve.json、
research/compare_current/compare.csv。
写出：docs/_generated/*.md（被 index.md include）、docs/_static/gen/*.svg、docs/_static/dashboard.html（离线仪表板）。
数据缺失时写一行说明，不让构建失败。"""
import json, os, sys, datetime as dt

DOCS = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(DOCS)
GEN = os.path.join(DOCS, '_generated'); IMG = os.path.join(DOCS, '_static', 'gen')

def _j(name):
    p = os.path.join(ROOT, 'dash', name + '.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

pct = lambda x, s=True: '—' if x is None else (f'{x:+.1%}' if s else f'{x:.1%}')
num = lambda x: '—' if x is None else f'{x:,.0f}'

def table(head, rows, align=None):
    align = align or ['---'] + ['---:'] * (len(head) - 1)
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '| ' + ' | '.join(align) + ' |'] + ['| ' + ' | '.join(map(str, r)) + ' |' for r in rows]) + '\n'

def write(name, text):
    os.makedirs(GEN, exist_ok=True); open(os.path.join(GEN, name), 'w', encoding='utf-8').write(text)

def status():
    M, P, K, A = _j('meta'), _j('portfolio'), _j('market'), _j('alerts')
    if not (M and P): return write('status.md', '_没有找到 dash/meta.json 或 dash/portfolio.json，先运行 `bash run.sh`。_\n')
    m, p = M[0], P[0]
    out = [f"数据截至 **{m['asof']}** 美东收盘（文档生成于 {dt.date.today()}）。\n",
           table(['v3 模拟盘（9 万美元，' + p['start'] + ' 起）', '数值'], [
               ['净值', num(p['equity'])], ['累计收益', pct(p['ret'])], ['最大回撤', pct(p['maxdd'], False)],
               ['现金', num(p['cash'])], ['QQQ（长期仓 + 闲置资金）', num((p.get('spy_core') or 0) + (p.get('spy_idle') or 0))],
               ['个股持仓', f"{p['n_open']} 笔，成本 {num(p['invested'])}"], ['下周新单合计', num(p['next_total'])],
               ['大盘', p['regime']], ['暂停的股票', p['paused']]], ['---', '---:'])]
    if K: out.append('\n' + table(['指标', '最新', '本周', '近1月', '年初至今'], [[k['label'], k['last'], pct(k['wk']), pct(k['m1']), pct(k['ytd'])] for k in K]))
    if A:
        rows = [[a['level'], a['kind'], a['msg']] for a in A]
        out.append('\n**最新风险提示**\n\n' + table(['级别', '种类', '内容'], rows, ['---', '---', '---']))
    write('status.md', '\n'.join(out))

def v3_stats():
    S = _j('stats')
    if not S: return write('v3_stats.md', '_没有 dash/stats.json。_\n')
    write('v3_stats.md', table(['区间', '对象', '累计', '年化', '年化波动', '最大回撤', '夏普'],
        [[s['window'], s['who'], pct(s['total']), pct(s['cagr']), pct(s['vol'], False), pct(s['maxdd'], False), f"{s['sharpe']:.2f}"] for s in S],
        ['---', '---', '---:', '---:', '---:', '---:', '---:']))

def v4():
    V = _j('v4_summary')
    if not V: return write('v4.md', '_没有 dash/v4_summary.json。_\n')
    rows = [[r['label'], '未开始' if str(r['status']).startswith('前向记录从') else r['status'], pct(r.get('fwd_ret')), pct(r.get('fwd_maxdd'), False), num(r['equity_now']), r['n_names'], f"{r['top_weight']:.0%}",
             pct(r['ref_ret']), pct(r['ref_maxdd'], False), f"{r['ref_max_single']:.0%}", f"{r['train_sharpe']:.2f}"] for r in V]
    write('v4.md', table(['方案', '前向状态', '前向收益', '前向回撤', '当前净值', '个股只数', '最大单股', '参考期收益', '参考期回撤', '参考期单股最高', '训练期夏普'], rows,
                         ['---', '---'] + ['---:'] * 9))

def compare():
    p = os.path.join(ROOT, 'research', 'compare_current', 'compare.csv')
    if not os.path.exists(p): return write('compare.md', '_没有 research/compare_current/compare.csv，运行 `python3 -m trainer eval configs/experiments/compare_current.yaml`。_\n')
    import pandas as pd
    C = pd.read_csv(p); order = list(dict.fromkeys(C.variant)); wins = list(dict.fromkeys(C.window))
    S = C.pivot(index='variant', columns='window', values='sharpe').reindex(index=order, columns=wins)
    out = ['**夏普（训练期三段、训练全段、参考期）**\n', table(['方案'] + wins, [[i] + [f'{v:.2f}' for v in r] for i, r in S.iterrows()])]
    T = C[C.window == 'train_full'].set_index('variant').reindex(order); R = C[C.window == 'reference'].set_index('variant').reindex(order)
    out += ['\n**训练全段与参考期**\n', table(['方案', '训练年化', '训练波动', '训练回撤', '训练单股最高', '参考期年化', '参考期回撤', '参考期单股最高'],
        [[i, pct(T.cagr[i], False), pct(T.vol[i], False), pct(T.maxdd[i], False), f'{T.max_single[i]:.0%}', pct(R.cagr[i], False), pct(R.maxdd[i], False), f'{R.max_single[i]:.0%}'] for i in order])]
    write('compare.md', '\n'.join(out))

def charts():
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, pandas as pd
    os.makedirs(IMG, exist_ok=True)
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.alpha': .3, 'svg.fonttype': 'none'})
    E, M = _j('equity'), _j('meta')
    if E:
        d = pd.DataFrame(E); d['date'] = pd.to_datetime(d.date); cap = 90000.0
        fig, ax = plt.subplots(figsize=(9, 3.6))
        ax.plot(d.date, d.policy / cap - 1, label='Strategy (v3)', color='#3b73b9', lw=1.6)
        ax.plot(d.date, d.spy / cap - 1, label='S&P 500 (SPY)', color='#9a968c', lw=1.2)
        if M: ax.axvline(pd.Timestamp(M[0]['cutoff']), color='#555', ls='--', lw=.8); ax.text(pd.Timestamp(M[0]['cutoff']), ax.get_ylim()[1] * .95, ' freeze', fontsize=8, color='#555')
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0)); ax.legend(frameon=False, loc='upper left')
        fig.tight_layout(); fig.savefig(os.path.join(IMG, 'equity.svg'), transparent=False); plt.close(fig)
    V = _j('v4_curve')
    if V:
        d = pd.DataFrame(V); d['date'] = pd.to_datetime(d.date)
        fig, ax = plt.subplots(figsize=(9, 3.4))
        for k, lab, c, ls in [('v3', 'v3', '#9a968c', '-'), ('v4A', 'A: cap 15%', '#3b73b9', '-'), ('v4C', 'C: cap 10%, 2/cat, x3', '#d0743c', '-'), ('spy', 'S&P 500', '#555', '--')]:
            ax.plot(d.date, d[k], label=lab, color=c, lw=1.4 if k in ('v4A', 'v4C') else 1.1, ls=ls)
        S = _j('v4_summary')
        if S: st = pd.Timestamp(S[0]['start']); ax.axvline(st, color='#555', ls=':', lw=.8) if st <= d.date.max() else None
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0)); ax.legend(frameon=False, loc='upper left', ncol=2)
        fig.tight_layout(); fig.savefig(os.path.join(IMG, 'v4_curve.svg')); plt.close(fig)

def dashboard():
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    try:
        import build_dashboard
        open(os.path.join(DOCS, '_static', 'dashboard.html'), 'w', encoding='utf-8').write(build_dashboard.build())
    except Exception as e:
        print('[gen_results] 离线仪表板未生成：', e)

def generate(app=None):
    for f in (status, v3_stats, v4, compare, charts, dashboard):
        try: f()
        except Exception as e: print(f'[gen_results] {f.__name__} 失败：{e}')

def setup(app):
    app.connect('builder-inited', lambda app: generate(app))
    return {'version': '1.0', 'parallel_read_safe': True}
