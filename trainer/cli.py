"""Command line: python3 -m trainer {run|eval|show|params} [config.yaml] [--workers N] [--out DIR] [--policy FILE ...]"""
import argparse, json, os, sys, time
from . import config as CF, params as PM, search as SR, output as OU, data, evaluate as EV, schema

def base_policy(cfg, root):
    """Starting policy = base_policy file + `defaults` for missing fields + `overrides`."""
    P = PM.with_defaults(json.load(open(os.path.join(root, cfg['base_policy']))), cfg.get('defaults'))
    return PM.apply(P, cfg.get('overrides'))

def changed(P0, P1, prefix=''):
    out = {}
    for k in sorted(set(P0) | set(P1)):
        a, b = P0.get(k), P1.get(k); p = f'{prefix}{k}'
        if isinstance(a, dict) and isinstance(b, dict): out.update(changed(a, b, p + '.'))
        elif a != b and k not in ('name', 'version', 'note', 'trained_on'): out[p] = (PM.fmt(a), PM.fmt(b))
    return out

def compare_rows(cfg, root, ev, extra):
    """Compare table: the policies listed under `compare` (with optional `set` changes) plus this run's result, on every window."""
    items = []
    for c in cfg.get('compare', []):
        P = PM.with_defaults(json.load(open(os.path.join(root, c['policy']))), cfg.get('defaults')) if c.get('policy') else base_policy(cfg, root)
        items.append((c['label'], SR.prepare(cfg, PM.apply(P, c.get('set')))))
    items += extra
    names = list(cfg['windows'])
    res = ev.results([P for _, P in items], names)
    return [dict(variant=lab, window=n, **r[n]) for (lab, _), r in zip(items, res) for n in names]

def show_params(policies, root):
    """Print every policy parameter with its meaning and the value in each policy file."""
    Ps = [(os.path.basename(p), json.load(open(os.path.join(root, p)))) for p in policies]
    for g in schema.GROUPS:
        print(f'\n== {g}')
        for p in [x for x in schema.P if x['group'] == g]:
            vals = '  '.join(f"{n}={schema.value(P, p['path'])}" for n, P in Ps)
            print(f"  {p['path']:<26} [{schema.KIND_EN[p['kind']]}] {p['en']}\n  {'':<26} values: {p['values_en']}   now: {vals}")

def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -m trainer', description='YAML-driven training / backtests (research only; never modifies policy.json)')
    ap.add_argument('cmd', choices=['run', 'eval', 'show', 'params'],
                    help='run = search and compare; eval = compare only; show = print the merged config and check it; params = list all policy parameters')
    ap.add_argument('config', nargs='?', help='experiment YAML (not needed for `params`)')
    ap.add_argument('--workers', type=int, help='parallel processes (0 = CPU cores - 1)'); ap.add_argument('--out', help='output folder')
    ap.add_argument('--policy', nargs='*', default=['policy.json', 'policy_v4.json'], help='policy files shown by `params`')
    a = ap.parse_args(argv)
    root = data.root_dir()
    if root not in sys.path: sys.path.insert(0, root)
    if a.cmd == 'params': return show_params(a.policy, root)
    if not a.config: ap.error('this command needs a config file')
    cfg = CF.load_config(a.config)
    if a.workers is not None: cfg.setdefault('settings', {})['workers'] = a.workers
    if a.out: cfg['output_dir'] = a.out
    CF.validate(cfg, need_search=(a.cmd == 'run'))
    if a.cmd == 'show':
        import yaml; print(yaml.safe_dump({k: v for k, v in cfg.items() if not k.startswith('_')}, allow_unicode=True, sort_keys=False)); print('config OK'); return
    d = OU.out_dir(cfg, root); t0 = time.time()
    logf = open(os.path.join(d, 'log.txt'), 'w')
    def log(s): print(s, flush=True); logf.write(s + '\n'); logf.flush()
    # cutoff / paper_start / latest in the windows are resolved once, from the starting policy and the current data,
    # so every candidate is evaluated on exactly the same dates
    PB = base_policy(cfg, root); fr = data.prices(cfg.get('settings', {}).get('prices'))
    for n, w in cfg['windows'].items():
        s0, s1 = EV.resolve_dates(w, fr, PB); w["start"], w["end"] = str(s0.date()), str(s1.date())
    log('windows: ' + '; '.join(f"{n} {w['start']}..{w['end']} ({w.get('role')})" for n, w in cfg['windows'].items()))
    ev = SR.Evaluator(cfg, root, log)
    try:
        P0 = base_policy(cfg, root); best, sel, extra = None, [], []
        if a.cmd == 'run':
            mode = cfg['search'].get('mode', 'coordinate')
            best, sel = (SR.coordinate if mode == 'coordinate' else SR.grid)(cfg, ev, P0)
            extra = [(cfg.get('result_label', f"{cfg['name']} (this run)"), best)]
        comp = compare_rows(cfg, root, ev, extra)
        OU.write(cfg, root, d, sel, comp, best, changed(SR.prepare(cfg, P0), best) if best is not None else {})
        log(f'done in {time.time()-t0:.0f}s, results in {os.path.relpath(d, root)}/')
    finally:
        ev.close(); logf.close()
