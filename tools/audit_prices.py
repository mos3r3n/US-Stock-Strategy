"""Price-data integrity audit, reproducible:  python3 tools/audit_prices.py  -> reports/price_audit.csv, reports/price_audit.md

For every ticker in data/us_prices.json.gz (raw Yahoo fields: o h l c = split-adjusted as traded, a = split- and
dividend-adjusted close):
- coverage: first / last date, missing trading days against SPY's calendar, duplicate dates, empty closes, zero volume;
- OHLC consistency: low <= open, close <= high and positive prices (as traded);
- large moves: one-day moves beyond +-25% on adjusted closes;
- corporate actions: dividend events implied by the adjustment factor a/c (load.dividends: ex-date, cash per share,
  trailing yield), and adjustments above 2% in one day (special dividends, spin-offs or bad data; listed for a manual look);
- execution impact: how many training trades of v3 / v4 change outcome when simulated on as-traded prices with cash
  dividends instead of dividend-adjusted prices (see configs/experiments/execution_check.yaml for the full comparison).
Reads only; changes nothing."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import numpy as np, pandas as pd
from usstrat.data import load, dividends

def main():
    meta, fr, fetched = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))
    cal = fr['SPY'].index
    rows, events = [], []
    for s, d in sorted(fr.items()):
        if s.startswith('^'): continue
        f = d.C / d.Craw; O, H, L = d.O / f, d.H / f, d.L / f; c = d.Craw
        span = cal[(cal >= d.index[0]) & (cal <= d.index[-1])]
        bad_ohlc = int(((L > np.minimum(O, c) * (1 + 1e-6)) | (H < np.maximum(O, c) * (1 - 1e-6))).sum())
        r = d.C.pct_change()
        dv = dividends(d)
        odd = (f / f.shift(1) - 1).abs(); odd = odd[odd > 0.02]
        last = d.index[-1]; ttm = dv[dv.index > last - pd.Timedelta(days=365)].sum()
        for k, v in dv.items(): events.append(dict(ticker=s, ex_date=str(k.date()), cash=round(float(v), 4)))
        rows.append(dict(ticker=s, first=str(d.index[0].date()), last=str(last.date()), days=len(d), missing_days=len(span.difference(d.index)),
                         duplicate_dates=int(d.index.duplicated().sum()), empty_close=int(d.C.isna().sum()), zero_volume=int((d.V == 0).sum()),
                         nonpositive_price=int((L <= 0).sum()), ohlc_inconsistent=bad_ohlc, moves_gt_25pct=int((r.abs() > 0.25).sum()),
                         dividend_events=len(dv), ttm_dividend=round(float(ttm), 4), ttm_yield=round(float(ttm / c.iloc[-1]), 4) if c.iloc[-1] else None,
                         large_adjustments_gt_2pct=len(odd)))
    out = os.path.join(ROOT, 'reports'); os.makedirs(out, exist_ok=True)
    R = pd.DataFrame(rows); R.to_csv(os.path.join(out, 'price_audit.csv'), index=False)
    pd.DataFrame(events).to_csv(os.path.join(out, 'dividend_events.csv'), index=False)
    # execution impact on trade outcomes (training period, both policies)
    from usstrat import portfolio as PF
    imp = []
    for name, f_ in [('v3', 'policy.json'), ('v4', 'policy_v4.json')]:
        P0 = json.load(open(os.path.join(ROOT, f_))); a, b = pd.Timestamp('2015-01-02'), pd.Timestamp(P0['cutoff'])
        res = {}
        for mode in ('adjusted', 'split'):
            P = dict(P0, exec_prices=mode)
            E, T, _ = PF.simulate(fr, a, b, capital=float(P['capital']), PR=P, rule=P['exclude_rule'], select=P['select'], weekly_k=P['weekly_k'], monthly_max=P['monthly_max'])
            res[mode] = (E, T)
        A = res['adjusted'][1].set_index(['s', 't']); S = res['split'][1].set_index(['s', 't'])
        both = A.index.intersection(S.index)
        imp.append(dict(policy=name, trades_adjusted=len(A), trades_split=len(S), same_orders=len(both),
                        outcome_changed=int((A.loc[both, 'status'] != S.loc[both, 'status']).sum()),
                        dividends_received=round(res['split'][0].attrs.get('dividends', 0.0), 2),
                        cagr_adjusted=round(PF.stats(res['adjusted'][0], 90000)['cagr'], 4), cagr_split=round(PF.stats(res['split'][0], 90000)['cagr'], 4)))
    I = pd.DataFrame(imp); I.to_csv(os.path.join(out, 'execution_impact.csv'), index=False)
    flags = R[(R.missing_days > 0) | (R.duplicate_dates > 0) | (R.empty_close > 0) | (R.nonpositive_price > 0) | (R.ohlc_inconsistent > 0)]
    md = [f'# Price audit ({fetched[:10]})', '', f'{len(R)} tickers checked. Tickers with any coverage / consistency flag: {len(flags)}.', '']
    if len(flags): md += [flags.to_markdown(index=False) if hasattr(flags, 'to_markdown') else flags.to_string(index=False), '']
    big = R[R.large_adjustments_gt_2pct > 0]
    md += ['Adjustments above 2% in one day (special dividends, spin-offs or data errors; check by hand): ' + (', '.join(f'{r.ticker} {r.large_adjustments_gt_2pct}' for r in big.itertuples()) or 'none'), '']
    md += ['Large one-day moves (> 25%, adjusted): ' + (', '.join(f'{r.ticker} {r.moves_gt_25pct}' for r in R[R.moves_gt_25pct > 0].itertuples()) or 'none'), '',
           f'Dividend events found: {len(events)} (details in dividend_events.csv).', '', '## Execution impact (training period)', '', I.to_string(index=False), '',
           'outcome_changed = orders placed on the same day and stock whose result (take profit / stop / time exit) differs between the two price modes.']
    open(os.path.join(out, 'price_audit.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))

if __name__ == '__main__':
    main()
