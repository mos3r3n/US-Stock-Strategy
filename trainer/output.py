"""Write results: selection.csv (every candidate), compare.csv (compare table), policy_<name>.json (best policy, `run` only),
config.resolved.yaml (the merged config actually used) and summary.md."""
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
                                                note=f"trainer result ({os.path.relpath(cfg['_file'], root)}). Research only, not in use.")
        B = dict(best, **{k: v for k, v in meta.items()})
        json.dump(B, open(os.path.join(d, f"policy_{cfg['name']}.json"), 'w'), ensure_ascii=False, indent=1)
    # summary
    L = [f"# {cfg.get('title', cfg['name'])}", '', f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} from `{os.path.relpath(cfg['_file'], root)}`", '']
    if cfg.get('description'): L += [cfg['description'].strip(), '']
    o = cfg['objective']
    L += [f"Score: {o.get('aggregate', 'mean')} of {o.get('metric', 'sharpe')} over the scoring windows ({', '.join(n for n, w in cfg['windows'].items() if w.get('role') == 'score')})"
          + (f"; constraints {json.dumps(o['constraints'], ensure_ascii=False)}" if o.get('constraints') else ''), '']
    if changed:
        L += ['## Selected parameters (changed from the starting policy)', '', '| parameter | start | result |', '|---|---|---|'] + [f'| `{k}` | {a} | {b} |' for k, (a, b) in changed.items()] + ['']
    if len(C):
        for m, lab, f in [('sharpe_rf', 'Sharpe (excess of T-bills)', '{:.2f}'), ('cagr', 'CAGR', '{:.1%}'), ('maxdd', 'Max drawdown', '{:.1%}'), ('max_single', 'Max single-stock share', '{:.0%}')]:
            T = C.pivot(index='variant', columns='window', values=m).reindex(index=list(dict.fromkeys(C.variant)), columns=list(dict.fromkeys(C.window)))
            L += [f'## {lab}', '', '| variant | ' + ' | '.join(T.columns) + ' |', '|---' * (len(T.columns) + 1) + '|']
            L += [f'| {i} | ' + ' | '.join(f.format(v) for v in r) + ' |' for i, r in T.iterrows()] + ['']
    roles = {n: w.get('role') for n, w in cfg['windows'].items()}
    if 'reference' in roles.values():
        L += ['Windows with role: reference are never used for selection, but if that data was looked at before, they are not a true out-of-sample test.', '']
    L += ['For research only. Not investment advice.']
    open(os.path.join(d, 'summary.md'), 'w').write('\n'.join(L) + '\n')
