"""Retrain step 1: universe (top 100 by market cap at CUTOFF), five categories, decision panel.
Categories: Ward clustering of market-residual weekly returns over the training window
(DEV_START..CUTOFF, stocks with >= 3 years of weeks); the 5 clusters are matched to the existing
category names by maximum overlap with the current assignment (Hungarian). Stocks with < 3 years
keep their current category (or the closest cluster by average residual correlation)."""
import json, pickle, numpy as np, pandas as pd
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import squareform
from config import *; from load import load; from universe import universe
from engine import build_panel
m, fr, _ = load()
OLD = json.load(open('params.json'))
U, mc = universe(m, fr, 100)
W = np.log(pd.DataFrame({s: fr[s].C for s in U + ['SPY']}).loc[DEV_START:CUTOFF].resample('W-FRI').last()).diff().iloc[1:]
spy = W.pop('SPY')
res = {}
for s in U:
    x = W[s]; ok = x.notna() & spy.notna()
    b = np.cov(x[ok], spy[ok])[0, 1] / spy[ok].var() if ok.sum() > 20 else 1.0
    res[s] = x - b * spy
R = pd.DataFrame(res)
elig = [s for s in U if R[s].notna().sum() >= 156]
C = R[elig].corr(min_periods=104).fillna(0)
D = np.sqrt(np.clip(2 * (1 - C.values), 0, None)); np.fill_diagonal(D, 0)
lab = fcluster(linkage(squareform(D, checks=False), 'ward'), 5, 'maxclust')
cl = dict(zip(elig, lab))
# match clusters to old category ids
old = {s: int(c) for s, c in OLD['cats'].items()}
M = np.zeros((5, 5))
for s, k in cl.items():
    if s in old: M[k - 1, old[s] - 1] += 1
ri, ci = linear_sum_assignment(-M)
mp = {r + 1: c + 1 for r, c in zip(ri, ci)}
cats = {s: mp[k] for s, k in cl.items()}
for s in U:
    if s in cats: continue
    if s in old: cats[s] = old[s]; continue
    sc = {c: R[[x for x in cats if cats[x] == c]].corrwith(R[s]).mean() for c in range(1, 6)}
    cats[s] = max(sc, key=lambda c: sc[c] if np.isfinite(sc[c]) else -9)
agree = np.mean([cats[s] == old[s] for s in U if s in old])
P = build_panel(fr, U, cats)
pickle.dump(dict(P=P, cats=cats, U=U, mcap=mc, short=[s for s in U if s not in elig]), open('panel.pkl', 'wb'))
print('universe', len(U), 'eligible for clustering', len(elig), 'agreement with current categories %.2f' % agree)
for c in range(1, 6):
    mem = [s for s in U if cats[s] == c]
    print(c, OLD['catname'][str(c)], len(mem), mem)
print('new to universe:', [s for s in U if s not in old], 'dropped:', [s for s in old if s not in U])
print('panel', P.shape)
