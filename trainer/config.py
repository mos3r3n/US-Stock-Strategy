"""Read an experiment YAML. `extends` (a relative path or a list, any depth) is deep-merged first; then required
fields and every parameter name/value used in the file are checked against trainer.schema."""
import copy, os
try:
    import yaml
except ImportError as e:  # pragma: no cover
    raise SystemExit('PyYAML is required: python3 -m pip install --user pyyaml') from e

def deep_merge(a, b):
    """b overrides a; dicts are merged key by key, anything else (lists included) is replaced."""
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out

def load_config(path):
    path = os.path.abspath(path)
    with open(path, encoding='utf-8') as f:
        cfg = yaml.safe_load(f) or {}
    parents = cfg.pop('extends', None) or []
    if isinstance(parents, str): parents = [parents]
    base = {}
    for p in parents:
        base = deep_merge(base, load_config(os.path.join(os.path.dirname(path), p)))
    cfg = deep_merge(base, cfg)
    cfg['_file'] = path
    return cfg

def validate(cfg, need_search=True, log=print):
    """Stop with a clear message if the config is incomplete or names an unknown parameter / invalid value."""
    from . import schema
    errs = []
    for k in ['name', 'base_policy', 'windows', 'objective']:
        if k not in cfg: errs.append(f'missing `{k}`')
    if 'windows' in cfg and not any(w.get('role') == 'score' for w in cfg['windows'].values()):
        errs.append('`windows` needs at least one window with role: score')
    if need_search and 'search' not in cfg: errs.append('missing `search` (needed by `run`)')
    if need_search and 'search' in cfg and not (cfg['search'].get('grid') or cfg['search'].get('steps')):
        errs.append('`search` needs `grid` (mode: grid) or `steps` (mode: coordinate)')
    from .evaluate import METRICS
    o = cfg.get('objective') or {}
    for m in [o.get('metric', 'sharpe')] + list(o.get('constraints') or {}) + list(o.get('penalty') or {}):
        if m not in METRICS: errs.append(f'objective: unknown metric `{m}` (choose from {", ".join(METRICS)})')
    if o.get('aggregate', 'mean') not in ('mean', 'min', 'median'): errs.append('objective.aggregate must be mean, min or median')
    e2, warns = schema.check_config(cfg); errs += e2
    for w in warns: log('note: ' + w)
    if errs: raise SystemExit('config error (' + cfg.get('_file', '?') + '):\n  ' + '\n  '.join(errs))
    return cfg
