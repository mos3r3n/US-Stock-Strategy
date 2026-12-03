"""Retrain step 2: volatility model (walk-forward), representative stocks, trade grid, base freeze.
Only data whose outcomes end on/before CUTOFF are used."""
import json, pickle, subprocess, sys, numpy as np, pandas as pd
from config import *; from load import load
import select_model as SM
from engine import norm_excursions
# 1) volatility model
SM.main()
R = pd.read_csv('model_selection.csv'); S = R.groupby(['sig', 'by', 'H']).loss.mean().unstack('H'); S['rank'] = S.rank().mean(axis=1)
S = S.sort_values('rank'); best = S.index[0]; g = S.xs('global', level='by').sort_values('rank').index[0]
choice = dict(sig=g, best_overall=list(best), note='freeze uses one global quantile table; best global sigma model by mean rank of walk-forward pinball loss')
json.dump(choice, open('model_choice.json', 'w')); print('model choice', choice)
# 2) representative stocks
print(subprocess.run([sys.executable, 'reps.py'], capture_output=True, text=True).stdout[-3000:])
# 3) trade grid, hold 63
import trade as TR
D = pickle.load(open('panel.pkl', 'rb')); m, fr, _ = load()
T = TR.simulate(fr, D['U'], D['cats'], sig=choice['sig'], HOLD=63); T.to_pickle('trades_63.pkl')
import select_trade as ST
dev = T[T.end <= CUTOFF]; full = ST.table(dev); full.to_csv('trade_grid_dev_63.csv', index=False)
X = full[full.flt == 'none'].assign(o=lambda x: ST.objective(x)).sort_values('o', ascending=False)
print(X.head(10)[['a', 'b', 'c', 'fill', 'mean', 'sr', 'win', 'ptp', 'psl', 'pto']].round(4).to_string(index=False))
A, B, Cc = [float(X.iloc[0][k]) for k in 'abc']
# walk-forward check of the chosen cell
wf = []
for name, fe, ts, te in SM.FOLDS:
    fit = ST.table(dev[dev.end <= fe]); test = ST.table(dev[(dev.t >= ts) & (dev.end <= te)])
    if fit is None or not len(fit) or not len(test): continue
    fb = fit[fit.flt == 'none']; bb = fb.loc[ST.objective(fb).idxmax()]
    tr = test.set_index(['flt', 'a', 'b', 'c']).loc[('none', bb.a, bb.b, bb.c)]
    wf.append(dict(fold=name, a=bb.a, b=bb.b, c=bb.c, test_sr=tr.sr, test_mean=tr['mean']))
print(pd.DataFrame(wf).round(4).to_string(index=False))
# 4) base freeze (global quantile tables, trade probabilities)
P = D['P']; picks = pickle.load(open('picks.pkl', 'rb')); SIG = choice['sig']
GRID = np.round(np.arange(0.01, 1.0, 0.01), 2); qt = {}
for hn, H in HORIZONS.items():
    fit = P[(P[f'end_{H}'] <= CUTOFF) & P[SIG].notna()]
    up, dn = norm_excursions(fit, SIG, H); ok = up.notna() & dn.notna()
    qt[H] = {'up': np.quantile(up[ok], GRID).tolist(), 'dn': np.quantile(dn[ok], GRID).tolist(), 'n': int(ok.sum())}
bi, ci = TR.B_GRID.index(B), TR.C_GRID.index(Cc); dv = dev[dev.a == A]
def probs(x):
    f = x[x.filled]; Rr = np.array([r[bi, ci] for r in f.ret]); K = np.array([k[bi, ci] for k in f.typ])
    return dict(n=len(x), fill=len(f) / len(x), p_tp=(K == 1).mean(), p_sl=(K == 2).mean(), p_to=(K == 3).mean(),
                mean=float(np.mean(np.exp(Rr) - 1)), win=float((Rr > 0).mean()), p5=float(np.quantile(np.exp(Rr) - 1, 0.05)), to_mean=float(np.mean(np.exp(Rr[K == 3]) - 1)))
pr = {'all': probs(dv)}
for c in sorted(dv.cat.unique()): pr[str(int(c))] = probs(dv[dv.cat == c])
OLD = json.load(open('params.json'))
base = dict(cutoff=str(CUTOFF.date()), dev_start=str(DEV_START.date()), sigma=SIG, sigma_key=SIG, entry_a=A, tp_b=B, sl_c=Cc, hold=63, entry_days=5, cost=0.001,
            qgrid=GRID.tolist(), qt=qt, probs=pr, picks={str(k): v for k, v in picks.items()}, catname=OLD['catname'],
            cats={k: int(v) for k, v in D['cats'].items()}, universe=D['U'], cn=OLD['cn'], max_positions=3, capital=90000,
            weekly_k=OLD['weekly_k'], monthly_max=OLD['monthly_max'], cat_weight=OLD['cat_weight'], spy_sleeve=OLD['spy_sleeve'])
json.dump(base, open('params_base.json', 'w'), ensure_ascii=False, indent=1)
print('picks', base['picks']); print('A,B,C', A, B, Cc)
