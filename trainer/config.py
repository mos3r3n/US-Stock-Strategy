"""读取实验 YAML：支持 ``extends`` 字段（相对路径，可多层）做深合并，并检查必填项。"""
import copy, os
try:
    import yaml
except ImportError as e:  # pragma: no cover
    raise SystemExit('需要 PyYAML：python3 -m pip install --user pyyaml') from e

def deep_merge(a, b):
    """b 覆盖 a；字典逐层合并，其他类型（含列表）整体替换。"""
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

def validate(cfg, need_search=True):
    errs = []
    for k in ['name', 'base_policy', 'windows', 'objective']:
        if k not in cfg: errs.append(f'缺少 {k}')
    if 'windows' in cfg and not any(w.get('role') == 'score' for w in cfg['windows'].values()):
        errs.append('windows 里至少要有一个 role: score 的窗口')
    if need_search and 'search' not in cfg: errs.append('缺少 search')
    if errs: raise SystemExit('配置错误（' + cfg.get('_file', '?') + '）：\n  ' + '\n  '.join(errs))
    return cfg
