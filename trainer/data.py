"""行情只读一次；在并行子进程里各自加载一次。"""
import os
_FR = {}

def root_dir():
    d = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return d

def prices(path=None):
    from load import load
    path = path or os.path.join(root_dir(), 'data', 'us_prices.json.gz')
    if path not in _FR: _FR[path] = load(path)[1]
    return _FR[path]
