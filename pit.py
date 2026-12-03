"""Point-in-time representatives, rule M (used by v4): on the first trading day D of each year, using only prices
before D, pick the N stocks with the largest point-in-time market cap in each category.

Point-in-time market cap ~= snapshot market cap x close on the day before D / close on the snapshot day
(closes are split-adjusted, not dividend-adjusted; share counts are assumed constant, so heavy buyback companies are
slightly understated in early years). The snapshot and its date are stored in the policy's ``pit_rule``, so the lists
never change when new prices arrive. Universe and categories are the policy's ``cats`` (2025-10 top 100 + TSM),
so survivorship bias at the universe level remains."""
import pandas as pd


def first_day(idx, year):
    """First trading day of ``year`` in ``idx``, or None."""
    d = idx[(idx >= f'{year}-01-01') & (idx < f'{year + 1}-01-01')]
    return d[0] if len(d) else None


def picks_at(fr, rule, cats, D):
    """Representatives {category: [tickers]} for date D, using only data before D."""
    anchor = pd.Timestamp(rule['anchor']); mc = rule['mcap']; rows = []
    for s, c in cats.items():
        if s not in fr or s not in mc: continue
        px = fr[s].Craw.loc[:D - pd.Timedelta(days=1)].dropna()
        if len(px) < int(rule.get('min_history', 252)): continue
        rows.append((s, str(c), float(mc[s]) * float(px.iloc[-1]) / float(fr[s].Craw.asof(anchor))))
    T = pd.DataFrame(rows, columns=['s', 'cat', 'mcap']).sort_values('mcap', ascending=False).head(int(rule.get('top', 100)))
    return {c: list(T[T.cat == c].s.head(int(n))) for c, n in rule['n'].items()}


def schedule(fr, rule, cats, years):
    out = []
    for y in years:
        D = first_day(fr['SPY'].index, y)
        if D is not None: out.append({'from': str(D.date()), 'picks': picks_at(fr, rule, cats, D)})
    return out


def extend(PR, fr, end=None):
    """Extend ``picks_schedule`` with ``PR['pit_rule']`` up to the year of ``end`` (default: last day of data).
    Only new years are appended; existing years are never changed."""
    sched = sorted(PR.get('picks_schedule') or [], key=lambda e: e['from'])
    rule = PR.get('pit_rule')
    if not rule: return sched
    end = pd.Timestamp(end) if end is not None else fr['SPY'].index[-1]
    last = int(sched[-1]['from'][:4]) if sched else int(rule.get('first_year', 2015)) - 1
    return sched + schedule(fr, rule, PR['cats'], range(last + 1, end.year + 1))
