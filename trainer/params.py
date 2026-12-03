"""Read and write policy parameters by dotted path, derive dependent parameters, and expand search options.

Paths: ``slot_mult``, ``cap_single``, ``exit_by_cat.2.tp_fixed`` (category keys are strings "1".."5").
Derived parameters: ``derive: {weekly_k: "4 * per_cat"}``; an expression may only use parameter names, numbers,
+ - * / // ( ) and min, max, round."""
import ast, copy, itertools, json
from .schema import expand

def get(P, path, default=None):
    cur = P
    for k in str(path).split('.'):
        if not isinstance(cur, dict) or k not in cur: return default
        cur = cur[k]
    return cur

def put(P, path, value):
    ks = str(path).split('.'); cur = P
    for k in ks[:-1]:
        if not isinstance(cur.get(k), dict): cur[k] = {}
        cur = cur[k]
    cur[ks[-1]] = value

def apply(P, changes):
    """Return a copy of policy P with {path: value} changes applied."""
    X = copy.deepcopy(P)
    for k, v in (changes or {}).items(): put(X, k, v)
    return X

_OK = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Name, ast.Load, ast.Constant, ast.Call,
       ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.USub)
_FN = {'min': min, 'max': max, 'round': round}

def derive(P, rules):
    """Recompute derived parameters (e.g. weekly_k = 4 * per_cat) after every change."""
    X = copy.deepcopy(P)
    for k, expr in (rules or {}).items():
        tree = ast.parse(str(expr), mode='eval')
        for n in ast.walk(tree):
            if not isinstance(n, _OK) or (isinstance(n, ast.Call) and getattr(n.func, 'id', None) not in _FN):
                raise ValueError(f'expression not allowed in derive: {expr}')
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} - set(_FN)
        env = {nm: get(X, nm) for nm in names}
        val = eval(compile(tree, '<derive>', 'eval'), {'__builtins__': {}, **_FN}, env)
        put(X, k, int(val) if isinstance(val, float) and val.is_integer() else val)
    return X

def fmt(v):
    if v is None: return 'none'
    if isinstance(v, float): return f'{v:g}'
    return str(v)

def options(step):
    """Expand one search step into ``[(label, {path: value})]``. Three forms:

    .. code-block:: yaml

        - {name: one parameter, param: cap_single, values: [null, 0.15]}
        - {name: a range,       param: entry_a, values: {from: 0.3, to: 0.7, step: 0.1}}   # both ends included
        - {name: cartesian,     grid: {slot_mult: [2, 3], spy_frac: [0, 0.5]}}
        - {name: listed,        options: [{label: A, set: {slot_mult: 2}}, {label: B, set: {slot_mult: 3, cap_single: 0.1}}]}
    """
    out = []
    if 'param' in step:
        for v in expand(step['values']): out.append((fmt(v), {step['param']: v}))
    elif 'grid' in step:
        keys = list(step['grid'])
        for combo in itertools.product(*[expand(step['grid'][k]) for k in keys]):
            out.append(('·'.join(f'{k.split(".")[-1]}={fmt(v)}' for k, v in zip(keys, combo)), dict(zip(keys, combo))))
    elif 'options' in step:
        for i, o in enumerate(step['options']): out.append((o.get('label', f'option{i+1}'), o.get('set', {})))
    else:
        raise ValueError(f"search step {step.get('name')} needs param/values, grid or options")
    return out

def with_defaults(P, defaults):
    """Fill parameters missing from the policy file (e.g. v3's policy.json has no per_cat or cap_single)."""
    X = copy.deepcopy(P)
    for k, v in (defaults or {}).items():
        if get(X, k, '__missing__') == '__missing__': put(X, k, v)
    return X

def key(P):
    return json.dumps(P, sort_keys=True, ensure_ascii=False, default=str)
