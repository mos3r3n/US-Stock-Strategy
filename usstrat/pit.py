"""Point-in-time representatives (used by v4): at the start of each period, using only prices before that day,
pick N names per category.

Rule M (v4, the defaults): once a year (``freq: Y``), the N largest point-in-time market caps per category.
Point-in-time market cap ~= snapshot market cap x close on the day before D / close on the snapshot day
(closes are split-adjusted, not dividend-adjusted; share counts are assumed constant, so heavy buyback companies are
slightly understated in early years). The snapshot and its date are stored in the policy's ``pit_rule``, so the lists
never change when new prices arrive. Universe and categories are the policy's ``cats`` (2025-10 top 100 + TSM),
so survivorship bias at the universe level remains.

Research options in ``pit_rule`` (absent = rule M, so v4 is unchanged):

* ``freq``: ``Y`` (first trading day of each year), ``H`` (January / July) or ``Q`` (January / April / July / October).
* ``rank``: ``mcap`` (default), ``ret126`` (past ~6 months total return), ``ret252`` (~12 months) or ``ret252_21``
  (12 months skipping the last month, the usual momentum measure). Returns use dividend-adjusted closes before D.
* ``pool``: with a return ranking, first keep the ``pool`` x N largest market caps of the category, then take the N
  best performers among them (e.g. ``pool: 2``); absent = the whole category. Names without enough history for the
  return are skipped; if that leaves fewer than N, the rest is filled by market cap (only early 2015, where the
  price file starts in 2014-01).
"""
import pandas as pd

FREQ_MONTHS = {'Y': (1,), 'H': (1, 7), 'Q': (1, 4, 7, 10)}
LOOKBACK = {'ret126': (126, 0), 'ret252': (252, 0), 'ret252_21': (252, 21)}


def first_day(idx, year, month=1):
    """First trading day of ``year``-``month`` in ``idx``, or None."""
    start = pd.Timestamp(year, month, 1)
    d = idx[(idx >= start) & (idx < start + pd.offsets.MonthBegin(1))]
    return d[0] if len(d) else None


def period_starts(idx, freq, first_year, end):
    """First trading days of every period from ``first_year`` up to ``end``."""
    out = []
    for y in range(int(first_year), pd.Timestamp(end).year + 1):
        for m in FREQ_MONTHS[freq]:
            D = first_day(idx, y, m)
            if D is not None and D <= pd.Timestamp(end): out.append(D)
    return out


def _ret(f, D, key):
    n, skip = LOOKBACK[key]
    c = f.C.loc[:D - pd.Timedelta(days=1)].dropna()
    if len(c) < n + 1: return None
    return float(c.iloc[-1 - skip] / c.iloc[-1 - n] - 1)


def picks_at(fr, rule, cats, D):
    """Representatives {category: [tickers]} for date D, using only data before D."""
    anchor = pd.Timestamp(rule['anchor']); mc = rule['mcap']; rows = []
    for s, c in cats.items():
        if s not in fr or s not in mc: continue
        px = fr[s].Craw.loc[:D - pd.Timedelta(days=1)].dropna()
        if len(px) < int(rule.get('min_history', 252)): continue
        rows.append((s, str(c), float(mc[s]) * float(px.iloc[-1]) / float(fr[s].Craw.asof(anchor))))
    T = pd.DataFrame(rows, columns=['s', 'cat', 'mcap']).sort_values('mcap', ascending=False).head(int(rule.get('top', 100)))
    rank = rule.get('rank', 'mcap')
    if rank == 'mcap':
        return {c: list(T[T.cat == c].s.head(int(n))) for c, n in rule['n'].items()}
    out = {}
    for c, n in rule['n'].items():
        G = T[T.cat == c]
        if rule.get('pool'): G = G.head(int(rule['pool']) * int(n))
        r = [(s, _ret(fr[s], D, rank)) for s in G.s]
        r = sorted([x for x in r if x[1] is not None], key=lambda x: -x[1])
        pk = [s for s, _ in r[:int(n)]]
        pk += [s for s in G.s if s not in pk][:int(n) - len(pk)]   # too little history for the return: fill by market cap
        out[c] = pk
    return out


def schedule(fr, rule, cats, dates):
    """Lists for ``dates`` (timestamps), or for the first trading day of each year when given plain years."""
    dates = [first_day(fr['SPY'].index, d) if isinstance(d, int) else d for d in dates]
    dates = [D for D in dates if D is not None]
    return [{'from': str(D.date()), 'picks': picks_at(fr, rule, cats, D)} for D in dates]


def extend(PR, fr, end=None):
    """Extend ``picks_schedule`` with ``PR['pit_rule']`` up to ``end`` (default: last day of data).
    Only new periods are appended; existing lists are never changed."""
    sched = sorted(PR.get('picks_schedule') or [], key=lambda e: e['from'])
    rule = PR.get('pit_rule')
    if not rule: return sched
    end = pd.Timestamp(end) if end is not None else fr['SPY'].index[-1]
    dates = period_starts(fr['SPY'].index, rule.get('freq', 'Y'), rule.get('first_year', 2015), end)
    if sched: dates = [D for D in dates if D > pd.Timestamp(sched[-1]['from'])]
    return sched + schedule(fr, rule, PR['cats'], dates)
