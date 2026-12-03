"""Project paths. Everything is resolved from the project root (the folder that contains policy.json)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
DASH = os.path.join(ROOT, 'dash')
PRICES = os.path.join(DATA, 'us_prices.json.gz')
POLICY_V3 = os.path.join(ROOT, 'policy.json')
POLICY_V4 = os.path.join(ROOT, 'policy_v4.json')

def root_path(*parts):
    """Path relative to the project root (absolute paths are returned unchanged)."""
    p = os.path.join(*parts)
    return p if os.path.isabs(p) else os.path.join(ROOT, p)
