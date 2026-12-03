"""按点分路径读写策略参数，并展开搜索选项。

路径例子：``slot_mult``、``cap_single``、``exit_by_cat.2.tp_fixed``（类别键是字符串）。
派生参数：``derive: {weekly_k: "4 * per_cat"}``，表达式只能引用参数名和 + - * / // ( ) 数字、min、max、round。"""
import ast, copy, itertools, json, math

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
    X = copy.deepcopy(P)
    for k, v in (changes or {}).items(): put(X, k, v)
    return X

_OK = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Name, ast.Load, ast.Constant, ast.Call,
       ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.USub)
_FN = {'min': min, 'max': max, 'round': round}

def derive(P, rules):
    """按 rules 计算派生参数（如 weekly_k = 4 * per_cat）。"""
    X = copy.deepcopy(P)
    for k, expr in (rules or {}).items():
        tree = ast.parse(str(expr), mode='eval')
        for n in ast.walk(tree):
            if not isinstance(n, _OK) or (isinstance(n, ast.Call) and getattr(n.func, 'id', None) not in _FN):
                raise ValueError(f'派生表达式不允许：{expr}')
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} - set(_FN)
        env = {nm: get(X, nm) for nm in names}
        val = eval(compile(tree, '<derive>', 'eval'), {'__builtins__': {}, **_FN}, env)
        put(X, k, int(val) if isinstance(val, float) and val.is_integer() else val)
    return X

def fmt(v):
    if v is None: return '无'
    if isinstance(v, float): return f'{v:g}'
    return str(v)

def options(step):
    """把一个搜索步骤展开成 ``[(标签, {路径: 值})]`` 列表。

    支持三种写法：

    .. code-block:: yaml

        - {name: 单个参数, param: cap_single, values: [null, 0.15]}
        - {name: 笛卡尔积, grid: {slot_mult: [2, 3], spy_frac: [0, 0.5]}}
        - {name: 逐个列出, options: [{label: A, set: {slot_mult: 2}}]}
    """
    out = []
    if 'param' in step:
        for v in step['values']: out.append((fmt(v), {step['param']: v}))
    elif 'grid' in step:
        keys = list(step['grid'])
        for combo in itertools.product(*[step['grid'][k] for k in keys]):
            out.append(('·'.join(f'{k.split(".")[-1]}={fmt(v)}' for k, v in zip(keys, combo)), dict(zip(keys, combo))))
    elif 'options' in step:
        for i, o in enumerate(step['options']): out.append((o.get('label', f'选项{i+1}'), o.get('set', {})))
    else:
        raise ValueError(f"搜索步骤 {step.get('name')} 需要 param/values、grid 或 options")
    return out

def with_defaults(P, defaults):
    """缺失的参数补默认值（如 v3 的 policy.json 没有 per_cat、cap_single）。"""
    X = copy.deepcopy(P)
    for k, v in (defaults or {}).items():
        if get(X, k, '__missing__') == '__missing__': put(X, k, v)
    return X

def key(P):
    return json.dumps(P, sort_keys=True, ensure_ascii=False, default=str)
