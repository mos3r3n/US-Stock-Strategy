import json, os, pandas as pd
_P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'policy.json')))
DEV_START = pd.Timestamp(_P['dev_start'])      # training window start
CUTOFF    = pd.Timestamp(_P['cutoff'])         # last day used to build the policy
PAPER     = pd.Timestamp(_P['paper_start'])    # paper portfolio (sealed test) start
HORIZONS  = {'1周': 5, '1月': 21, '1季': 63}
