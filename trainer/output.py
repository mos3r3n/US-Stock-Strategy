"""写结果：selection.csv（每个候选）、compare.csv（对照表）、policy_<name>.json、config.resolved.yaml、summary.md。"""
import json, os, datetime as dt
import pandas as pd, yaml

def out_dir(cfg, root):
    d = cfg.get('output_dir') or os.path.join('research', f"{dt.date.today()}_{cfg['name']}")
    d = d if os.path.isabs(d) else os.path.join(root, d)
    os.makedirs(d, exist_ok=True); return d

def write(cfg, root, d, selection, compare, best, changed):
    clean = {k: v for k, v in cfg.items() if not k.startswith('_')}
    yaml.safe_dump(clean, open(os.path.join(d, 'config.resolved.yaml'), 'w'), allow_unicode=True, sort_keys=False)
    if selection: pd.DataFrame(selection).to_csv(os.path.join(d, 'selection.csv'), index=False, encoding='utf-8-sig')
    C = pd.DataFrame(compare); C.to_csv(os.path.join(d, 'compare.csv'), index=False, encoding='utf-8-sig')
    if best is not None:
        meta = cfg.get('result_policy') or dict(name=f"policy-{cfg['name']}", version=cfg['name'],
                                                note=f"trainer 结果（{os.path.relpath(cfg['_file'], root)}）。研究版本，未启用。")
        B = dict(best, **{k: v for k, v in meta.items()})
        json.dump(B, open(os.path.join(d, f"policy_{cfg['name']}.json"), 'w'), ensure_ascii=False, indent=1)
    # summary
    L = [f"# {cfg.get('title', cfg['name'])}", '', f"生成：{dt.datetime.now():%Y-%m-%d %H:%M}　配置：`{os.path.relpath(cfg['_file'], root)}`", '']
    if cfg.get('description'): L += [cfg['description'].strip(), '']
    o = cfg['objective']
    L += [f"评分：评分窗口（{', '.join(n for n, w in cfg['windows'].items() if w.get('role') == 'score')}）的 {o.get('metric', 'sharpe')} 取 {o.get('aggregate', 'mean')}"
          + (f"；约束 {json.dumps(o['constraints'], ensure_ascii=False)}" if o.get('constraints') else ''), '']
    if changed:
        L += ['## 选出的参数（与起点不同的项）', '', '| 参数 | 起点 | 结果 |', '|---|---|---|'] + [f'| `{k}` | {a} | {b} |' for k, (a, b) in changed.items()] + ['']
    if len(C):
        for m, lab, f in [('sharpe', '夏普', '{:.2f}'), ('cagr', '年化收益', '{:.1%}'), ('maxdd', '最大回撤', '{:.1%}'), ('max_single', '单股最高占比', '{:.0%}')]:
            T = C.pivot(index='variant', columns='window', values=m).reindex(index=list(dict.fromkeys(C.variant)), columns=list(dict.fromkeys(C.window)))
            L += [f'## {lab}', '', '| 方案 | ' + ' | '.join(T.columns) + ' |', '|---' * (len(T.columns) + 1) + '|']
            L += [f'| {i} | ' + ' | '.join(f.format(v) for v in r) + ' |' for i, r in T.iterrows()] + ['']
    roles = {n: w.get('role') for n, w in cfg['windows'].items()}
    if 'reference' in roles.values():
        L += ['role 为 reference 的窗口挑选时没有使用，但如果之前看过这段数据，就不能算真正的样本外检验。', '']
    L += ['仅供研究参考，不构成投资建议。']
    open(os.path.join(d, 'summary.md'), 'w').write('\n'.join(L) + '\n')
