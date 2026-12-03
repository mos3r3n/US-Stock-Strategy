"""Write the security master and the year-by-year universe history used by the backtests.

    python3 tools/build_metadata.py     -> metadata/security_master.csv, metadata/universe_history.csv

IMPORTANT: the universe is a FIXED snapshot (top 100 US stocks by market cap in 2025-10, plus TSM). These files record
exactly what the backtest can see; they are not historical index constituents. Every backtest on this project is
therefore a "fixed-universe retrospective backtest"; v4 adds point-in-time selection of representatives *within* that
fixed universe, which removes the hindsight in choosing the 21 names but not the survivorship of the universe itself.

security_master.csv : one row per ticker in the price file (ticker, names, sector, industry, category, in_universe,
                      first / last price date, market cap at the snapshot, snapshot date, role in v3 / v4).
universe_history.csv: for each January since 2015, every universe stock with its point-in-time market cap, its rank in its
                      category, whether it was eligible (>= 1 year of prices, inside the point-in-time top 100) and whether
                      it was a v4 representative that year / a fixed v3 representative."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import pandas as pd
from usstrat.data import load
from usstrat import pit

def main():
    meta, fr, fetched = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))
    V3 = json.load(open(os.path.join(ROOT, 'policy.json'))); V4 = json.load(open(os.path.join(ROOT, 'policy_v4.json')))
    rule = V4['pit_rule']; cats = {s: str(c) for s, c in V3['cats'].items()}
    v3set = {s for pk in V3['picks'].values() for s in pk}
    sched = pit.extend(V4, fr)
    v4ever = {s for e in sched for pk in e['picks'].values() for s in pk}
    out = os.path.join(ROOT, 'metadata'); os.makedirs(out, exist_ok=True)
    rows = []
    for s, d in sorted(fr.items()):
        m = meta.loc[s] if s in meta.index else {}
        rows.append(dict(ticker=s, name=m.get('name', '') if len(m) else '', name_cn=V3['cn'].get(s, ''), sector=m.get('sector', '') if len(m) else '',
                         industry=m.get('industry', '') if len(m) else '', category=cats.get(s, ''), in_universe=s in cats,
                         first_price=str(d.index[0].date()), last_price=str(d.index[-1].date()),
                         mcap_snapshot=rule['mcap'].get(s, ''), snapshot_date=rule['anchor'] if s in rule['mcap'] else '',
                         v3_representative=s in v3set, v4_representative_any_year=s in v4ever))
    pd.DataFrame(rows).to_csv(os.path.join(out, 'security_master.csv'), index=False)
    H = []
    for e in sched:
        D = pd.Timestamp(e['from']); picked = {s for pk in e['picks'].values() for s in pk}; pc = []
        for s, c in cats.items():
            if s not in fr or s not in rule['mcap']: continue
            px = fr[s].Craw.loc[:D - pd.Timedelta(days=1)].dropna()
            ok = len(px) >= int(rule.get('min_history', 252))
            mc = float(rule['mcap'][s]) * float(px.iloc[-1]) / float(fr[s].Craw.asof(pd.Timestamp(rule['anchor']))) if len(px) else None
            pc.append(dict(year=D.year, from_date=e['from'], ticker=s, category=c, pit_mcap_bn=None if mc is None else round(mc / 1e9, 1), history_ok=ok))
        T = pd.DataFrame(pc)
        elig = T[T.history_ok].sort_values('pit_mcap_bn', ascending=False).head(int(rule.get('top', 100)))
        T['eligible'] = T.ticker.isin(elig.ticker)
        T['rank_in_category'] = T[T.eligible].groupby('category').pit_mcap_bn.rank(ascending=False, method='first')
        T['v4_representative'] = T.ticker.isin(picked); T['v3_representative'] = T.ticker.isin(v3set)
        H.append(T)
    U = pd.concat(H).sort_values(['year', 'category', 'rank_in_category'])
    U.to_csv(os.path.join(out, 'universe_history.csv'), index=False)
    print(f"security_master.csv: {len(rows)} tickers; universe_history.csv: {len(U)} rows, years {U.year.min()}-{U.year.max()}")
    chk = U[U.v4_representative]
    bad = chk[(chk.rank_in_category > chk.category.map(lambda c: rule['n'][c]))]
    print('consistency with policy_v4 lists:', 'OK' if bad.empty else f'{len(bad)} mismatches')

if __name__ == '__main__':
    main()
