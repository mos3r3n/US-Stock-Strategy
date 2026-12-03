"""命令行：python3 -m trainer {run|eval|show} <config.yaml> [--workers N] [--out DIR]"""
import argparse, json, os, sys, time
from . import config as CF, params as PM, search as SR, output as OU, data, evaluate as EV

def base_policy(cfg, root):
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
    """对照：config 里 compare 列出的策略 + 本次结果，全部窗口都跑。"""
    items = []
    for c in cfg.get('compare', []):
        P = PM.with_defaults(json.load(open(os.path.join(root, c['policy']))), cfg.get('defaults')) if c.get('policy') else base_policy(cfg, root)
        items.append((c['label'], SR.prepare(cfg, PM.apply(P, c.get('set')))))
    items += extra
    names = list(cfg['windows'])
    res = ev.results([P for _, P in items], names)
    return [dict(variant=lab, window=n, **r[n]) for (lab, _), r in zip(items, res) for n in names]

def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -m trainer', description='YAML 驱动的策略训练 / 回测（只做研究，不改 policy.json）')
    ap.add_argument('cmd', choices=['run', 'eval', 'show']); ap.add_argument('config')
    ap.add_argument('--workers', type=int, help='并行进程数（0 = CPU 核数 − 1）'); ap.add_argument('--out', help='输出目录')
    a = ap.parse_args(argv)
    root = data.root_dir()
    if root not in sys.path: sys.path.insert(0, root)
    cfg = CF.load_config(a.config)
    if a.workers is not None: cfg.setdefault('settings', {})['workers'] = a.workers
    if a.out: cfg['output_dir'] = a.out
    CF.validate(cfg, need_search=(a.cmd == 'run'))
    if a.cmd == 'show':
        import yaml; print(yaml.safe_dump({k: v for k, v in cfg.items() if not k.startswith('_')}, allow_unicode=True, sort_keys=False)); return
    d = OU.out_dir(cfg, root); t0 = time.time()
    logf = open(os.path.join(d, 'log.txt'), 'w')
    def log(s): print(s, flush=True); logf.write(s + '\n'); logf.flush()
    # 窗口里的 cutoff / paper_start / latest 按起点策略和当前数据一次性换成具体日期，所有候选用同一组日期
    PB = base_policy(cfg, root); fr = data.prices(cfg.get('settings', {}).get('prices'))
    for n, w in cfg['windows'].items():
        s0, s1 = EV.resolve_dates(w, fr, PB); w["start"], w["end"] = str(s0.date()), str(s1.date())
    log('窗口：' + '；'.join(f"{n} {w['start']}～{w['end']}（{w.get('role')}）" for n, w in cfg['windows'].items()))
    ev = SR.Evaluator(cfg, root, log)
    try:
        P0 = base_policy(cfg, root); best, sel, extra = None, [], []
        if a.cmd == 'run':
            mode = cfg['search'].get('mode', 'coordinate')
            best, sel = (SR.coordinate if mode == 'coordinate' else SR.grid)(cfg, ev, P0)
            extra = [(cfg.get('result_label', f"{cfg['name']}（本次结果）"), best)]
        comp = compare_rows(cfg, root, ev, extra)
        OU.write(cfg, root, d, sel, comp, best, changed(SR.prepare(cfg, P0), best) if best is not None else {})
        log(f'完成，用时 {time.time()-t0:.0f} 秒，结果在 {os.path.relpath(d, root)}/')
    finally:
        ev.close(); logf.close()
