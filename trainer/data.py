"""Load prices once per process (each worker process loads its own copy)."""
import os
_FR = {}

def root_dir():
    """Project root (the folder that contains policy.json)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def prices(path=None):
    from usstrat.data import load
    path = path or os.path.join(root_dir(), 'data', 'us_prices.json.gz')
    if path not in _FR: _FR[path] = load(path)[1]
    return _FR[path]
