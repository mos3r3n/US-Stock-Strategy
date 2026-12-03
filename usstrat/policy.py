"""Policy files. A policy is a plain dict read from JSON; `trainer/schema.py` documents every field.

DEFAULT is v3 (policy.json), the frozen policy in use; it also supplies the range model (qgrid / qt) shared by v3 and v4."""
import json
from .paths import POLICY_V3, POLICY_V4, root_path

def load_policy(which='v3'):
    """'v3', 'v4', or a path (relative to the project root)."""
    path = {'v3': POLICY_V3, 'v4': POLICY_V4}.get(which, root_path(which))
    with open(path, encoding='utf-8') as f:
        return json.load(f)

DEFAULT = load_policy('v3')

def current_picks(PR, fr, asof):
    """Representatives valid at `asof`: the fixed `picks`, or the latest point-in-time list for a policy with `pit_rule`."""
    if not PR.get('pit_rule'): return PR['picks']
    from .pit import extend
    return extend(PR, fr, asof)[-1]['picks']
