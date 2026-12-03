"""Constants of the frozen policy (v3): training start, freeze date, paper-portfolio start, range horizons."""
import pandas as pd
from .policy import DEFAULT as _P
DEV_START = pd.Timestamp(_P['dev_start'])      # training window start
CUTOFF    = pd.Timestamp(_P['cutoff'])         # last day used to build the policy
PAPER     = pd.Timestamp(_P['paper_start'])    # paper portfolio (sealed test) start
HORIZONS  = {'1周': 5, '1月': 21, '1季': 63}   # display labels (Chinese) -> trading days
