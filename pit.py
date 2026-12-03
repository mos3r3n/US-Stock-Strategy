"""时点代表股，规则 M（v4M 用）：每年第一个交易日 D，只用 D 之前的行情，每类取“时点市值”最大的 N 只。

时点市值 ≈ 快照市值 × D 前一交易日收盘价 ÷ 快照日收盘价（收盘价已按拆股调整、未按分红调整；假设股本不变，
回购多的公司早年会被略微低估）。快照市值与快照日写在策略文件的 ``pit_rule`` 里，所以结果不随以后的行情变化。
股票池与类别沿用 ``cats``（2025-10 的美股百强 + 台积电），仍有股票池层面的幸存者偏差。"""
import pandas as pd


def first_day(idx, year):
    """``idx`` 里 ``year`` 年的第一个交易日；没有则返回 None。"""
    d = idx[(idx >= f'{year}-01-01') & (idx < f'{year + 1}-01-01')]
    return d[0] if len(d) else None


def picks_at(fr, rule, cats, D):
    """日期 D 的代表股 {类别: [股票]}，只用 D 之前的数据。"""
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
    """按 ``PR['pit_rule']`` 把 ``picks_schedule`` 补到 ``end``（默认行情最新日）所在年份。只追加新年份，已有年份不改。"""
    sched = sorted(PR.get('picks_schedule') or [], key=lambda e: e['from'])
    rule = PR.get('pit_rule')
    if not rule: return sched
    end = pd.Timestamp(end) if end is not None else fr['SPY'].index[-1]
    last = int(sched[-1]['from'][:4]) if sched else int(rule.get('first_year', 2015)) - 1
    return sched + schedule(fr, rule, PR['cats'], range(last + 1, end.year + 1))
