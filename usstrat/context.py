"""Market context for the dashboard: daily volume and US macro data. Display and reminders only: nothing here is read
by the strategy, and no policy file is changed.

Usage::

    python3 -m usstrat context [us_prices_update.json.gz]      # run after the alerts job

Inputs: data/us_prices.json.gz; the update file (for tickers outside the universe, cached in data/extra_prices.json);
data/macro_fred.json and data/macro_cal.json (from fetch_macro.js; optional).
Outputs: dash/volume.json, dash/volume_daily.json, dash/macro.json, dash/macro_monthly.json, dash/macro_events.json, and
extra rows appended to dash/alerts.json (a release within 3 trading days; volume at least 2x its 20-day average on a down day)."""
import json, os, sys, gzip, csv, datetime as dt
import numpy as np, pandas as pd
from .paths import ROOT, DATA, DASH
from .policy import DEFAULT


def main(argv=None):
    """Run the job (argv: command-line arguments without the program name)."""
    argv = sys.argv[1:] if argv is None else list(argv)
    BASE = ROOT; D = DATA; O = DASH
    PR = DEFAULT
    day = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime('%Y-%m-%d')
    r2 = lambda x, n=2: None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), n)
    VOL_X, VOL_N, LOOK = 2.0, 20, 60          # reminder threshold, average window, days kept for the chart

    # ---------- prices: universe file + cache of held tickers outside it ----------
    B = json.load(gzip.open(os.path.join(D, 'us_prices.json.gz')))['data']
    XP = os.path.join(D, 'extra_prices.json'); X = json.load(open(XP)) if os.path.exists(XP) else {}
    if len(argv) > 0 and os.path.exists(argv[0]):
        U = json.load(gzip.open(argv[0]) if argv[0].endswith('.gz') else open(argv[0]))['data']
        for s, u in U.items():
            if s in B: continue
            old = {d: (c, v) for d, c, v in X.get(s, [])}
            for i, t in enumerate(u['t']):
                if u['c'][i] is not None: old[day(t)] = (u['c'][i], u['v'][i])
            X[s] = [[d, c, v] for d, (c, v) in sorted(old.items())][-300:]
        json.dump(X, open(XP, 'w'))
    def series(s):
        if s in B:
            b = {k: B[s][k][-(LOOK + VOL_N + 10):] for k in ('t', 'c', 'v')}
            rows = [(day(t), c, v) for t, c, v in zip(b['t'], b['c'], b['v']) if c is not None]
        elif s in X: rows = [tuple(r) for r in X[s]][-(LOOK + VOL_N + 10):]
        else: return None
        df = pd.DataFrame(rows, columns=['date', 'c', 'v']).drop_duplicates('date', keep='last').set_index('date')
        df['v'] = df['v'].astype(float); df['avg'] = df['v'].shift(1).rolling(VOL_N, min_periods=VOL_N).mean()
        return df

    asof = day(B['SPY']['t'][-1])
    held, hname = [], {}
    hp = os.path.join(D, 'holdings.csv')
    if os.path.exists(hp):
        for h in csv.DictReader(open(hp, encoding='utf-8-sig')):
            t = h['ticker'].strip().upper(); held.append(t); hname[t] = h.get('name') or t
    reps = [s for c in sorted(PR['picks']) for s in PR['picks'][c]]
    CN = dict(PR.get('cn', {})); CN.update({'SPY': '标普500 ETF', 'QQQ': '纳指100 ETF'}); CN.update({k: v for k, v in hname.items() if k not in CN})
    groups = [('大盘', ['SPY', 'QQQ'])] + [('持仓', held)] + [('代表股', [s for s in reps if s not in held])]
    VR, VD, seen = [], [], set()
    for g, syms in groups:
        for s in syms:
            if s in seen: continue
            seen.add(s); df = series(s)
            if df is None or len(df) < 2 or df.index[-1] != asof and s in B: continue
            last = df.iloc[-1]; prev = df.iloc[-2]; ratio = last.v / last.avg if last.avg and last.avg > 0 else None
            w5 = df['v'].iloc[-5:].mean(); w20 = df['v'].iloc[-25:-5].mean() if len(df) >= 25 else None
            chg = last.c / prev.c - 1
            flag = '—' if ratio is None else ('放量下跌' if ratio >= VOL_X and chg < 0 else '放量上涨' if ratio >= VOL_X else '缩量' if ratio <= 0.5 else '正常')
            VR.append(dict(s=s, name=CN.get(s, s), group=g, date=df.index[-1], close=r2(last.c), chg=r2(chg, 4), vol=int(last.v),
                           avg20=None if last.avg is None or not np.isfinite(last.avg) else int(last.avg), ratio=r2(ratio),
                           wk_ratio=r2(w5 / w20) if w20 else None, flag=flag, note='' if s in B or s in X and len(X[s]) > VOL_N else '历史不足 20 天'))
            for d, row in df.iloc[-LOOK:].iterrows():
                VD.append(dict(id=f'{s}|{d}', s=s, date=d, c=r2(row.c), v=int(row.v), avg20=None if not np.isfinite(row.avg) else int(row.avg)))
    json.dump(VR, open(os.path.join(O, 'volume.json'), 'w'), ensure_ascii=False)
    json.dump(VD, open(os.path.join(O, 'volume_daily.json'), 'w'), ensure_ascii=False)

    # ---------- macro ----------
    MF, MC = os.path.join(D, 'macro_fred.json'), os.path.join(D, 'macro_cal.json')
    F = json.load(open(MF)) if os.path.exists(MF) else None; C = json.load(open(MC)) if os.path.exists(MC) else None
    events, MR, MM = [], [], []
    if F:
        S = {k: pd.Series({d: v for d, v in rows}, dtype=float).sort_index() for k, rows in F['series'].items()}
        for k in S: S[k].index = pd.to_datetime(S[k].index)
        # monthly series can have holes (e.g. no CPI for 2025-10 after the shutdown): put them on a full monthly
        # calendar so shift(12) is always "same month last year" and a missing month stays missing
        for k in ('EFFR', 'DGS2', 'DGS10', 'CPIAUCSL', 'CPILFESL', 'PCEPI', 'PCEPILFE', 'UNRATE', 'PAYEMS'):
            if k in S and len(S[k]): S[k] = S[k].reindex(pd.date_range(S[k].index[0], S[k].index[-1], freq='MS'))
        yoy = lambda k: (S[k] / S[k].shift(12) - 1) * 100
        mom = lambda k: (S[k] / S[k].shift(1) - 1) * 100
        def ym(ts): return ts.strftime('%Y-%m')
        def add(id, group, label, s, unit, digits=1, note='', diff_unit='百分点'):
            s = s.dropna()
            if not len(s): return
            v, p = s.iloc[-1], (s.iloc[-2] if len(s) > 1 else None)
            MR.append(dict(id=id, group=group, label=label, value=r2(v, digits), unit=unit, period=ym(s.index[-1]) if group != '利率' or id.endswith('_m') else s.index[-1].strftime('%Y-%m-%d'),
                           prev=r2(p, digits), chg=r2(r2(v, digits) - r2(p, digits), digits) if p is not None else None, chg_unit=diff_unit, note=note))
        up, lo = S['DFEDTARU'], S['DFEDTARL']
        # last change of the target range
        ch = up[up.diff().fillna(0) != 0]
        last_ch = f"{ch.index[-1]:%Y-%m-%d} {'加息' if ch.iloc[-1] > up[up.index < ch.index[-1]].iloc[-1] else '降息'} {abs(ch.iloc[-1] - up[up.index < ch.index[-1]].iloc[-1]) * 100:.0f} 个基点" if len(ch) else ''
        MR.append(dict(id='fed_target', group='利率', label='联邦基金目标区间（上限）', value=r2(up.iloc[-1]), unit='%', period=up.index[-1].strftime('%Y-%m-%d'),
                       prev=None, chg=None, chg_unit='', note=f"{lo.iloc[-1]:.2f}%–{up.iloc[-1]:.2f}%；最近一次调整：{last_ch}"))
        add('effr_m', '利率', '有效联邦基金利率（月均）', S['EFFR'], '%', 2)
        add('dgs2', '利率', '2年期美债收益率', S['DGS2_d'], '%', 2, '日数据')
        add('dgs10', '利率', '10年期美债收益率', S['DGS10_d'], '%', 2, '日数据')
        sp = (S['DGS10_d'] - S['DGS2_d']).dropna()
        add('spread', '利率', '10年减2年利差', sp, '百分点', 2, '负值为收益率倒挂')
        add('cpi_yoy', '通胀', 'CPI 同比', yoy('CPIAUCSL'), '%', 1)
        add('cpi_mom', '通胀', 'CPI 环比（季调）', mom('CPIAUCSL'), '%', 1)
        add('core_cpi_yoy', '通胀', '核心 CPI 同比', yoy('CPILFESL'), '%', 1, '不含食品和能源')
        add('core_cpi_mom', '通胀', '核心 CPI 环比（季调）', mom('CPILFESL'), '%', 1)
        add('pce_yoy', '通胀', 'PCE 物价同比', yoy('PCEPI'), '%', 1)
        add('core_pce_yoy', '通胀', '核心 PCE 物价同比', yoy('PCEPILFE'), '%', 1, '美联储 2% 目标所用口径')
        add('unrate', '就业', '失业率', S['UNRATE'], '%', 1)
        pay = S['PAYEMS'].diff()
        add('payrolls', '就业', '非农就业新增', pay, '千人', 0, f"近 3 个月平均 {pay.dropna().iloc[-3:].mean():.0f} 千人", '千人')
        ic = S['ICSA'].dropna() / 1000
        add('claims', '就业', '首次申领失业金（周）', ic, '千人', 0, f"近 4 周平均 {ic.iloc[-4:].mean():.0f} 千人；周数据，截至 {ic.index[-1]:%m-%d}", '千人')
        for r in MR:
            if r['id'] == 'claims': r['period'] = ic.index[-1].strftime('%Y-%m-%d')
        m = pd.DataFrame({'cpi_yoy': yoy('CPIAUCSL'), 'core_cpi_yoy': yoy('CPILFESL'), 'pce_yoy': yoy('PCEPI'), 'core_pce_yoy': yoy('PCEPILFE'),
                          'unrate': S['UNRATE'], 'payrolls': pay, 'effr': S['EFFR'], 'dgs2': S['DGS2'], 'dgs10': S['DGS10']})
        m['fed_upper'] = up.reindex(pd.date_range(up.index[0], m.index.max() + pd.offsets.MonthEnd(0))).ffill().resample('MS').last()
        m = m[m.index >= '2015-01-01']
        for d, row in m.iterrows():
            MM.append(dict(month=d.strftime('%Y-%m'), **{k: r2(v, 0 if k == 'payrolls' else 2) for k, v in row.items()}))
        for k, lab in [('cpi', 'CPI 通胀数据'), ('jobs', '非农就业报告'), ('pce', 'PCE 物价（个人收入与支出）')]:
            for d in F.get('releases', {}).get(k, []): events.append(dict(date=d, kind=k, label=lab, note='美东 8:30' if k != 'pce' else '美东 8:30 前后'))
    if C:
        for mtg in C.get('fomc', []): events.append(dict(date=mtg['end'], kind='fomc', label='FOMC 利率决议', note='美东 14:00 公布' + ('，含点阵图与经济预测' if mtg.get('sep') else '')))
    a0 = pd.Timestamp(asof)
    EV = []
    for e in sorted(events, key=lambda e: e['date']):
        d = pd.Timestamp(e['date'])
        if d <= a0 or d > a0 + pd.Timedelta(days=75): continue
        e['tdays'] = int(np.busday_count(a0.date() + dt.timedelta(days=1), d.date()) + 1)   # 1 = next trading day
        e['id'] = f"{e['kind']}|{e['date']}"; EV.append(e)
    json.dump(MR, open(os.path.join(O, 'macro.json'), 'w'), ensure_ascii=False)
    json.dump(MM, open(os.path.join(O, 'macro_monthly.json'), 'w'), ensure_ascii=False)
    json.dump(EV, open(os.path.join(O, 'macro_events.json'), 'w'), ensure_ascii=False)

    # ---------- reminders (appended to alerts.json written by daily_check.py) ----------
    AP = os.path.join(O, 'alerts.json'); A = json.load(open(AP)) if os.path.exists(AP) else []
    A = [a for a in A if a.get('kind') not in ('宏观发布临近', '放量下跌')]
    EV_EN = {'jobs': 'Jobs report (nonfarm payrolls)', 'cpi': 'CPI inflation', 'pce': 'PCE prices (personal income and outlays)', 'fomc': 'FOMC rate decision'}
    new = []
    for e in EV:
        if 1 <= e['tdays'] <= 3:
            new.append(dict(id=f"宏观发布临近|{e['id']}", level='中', kind='宏观发布临近', s=e['kind'].upper(), msg=f"{e['label']} {e['date']}（{e['note']}），发布前后波动可能加大；仅提示，规则不变",
                            msg_en=f"{EV_EN.get(e['kind'], e['kind'])} on {e['date']}; volatility may rise around the release (reminder only, rules unchanged)", asof=asof))
    for r in VR:
        if r['group'] != '大盘' and r['flag'] == '放量下跌':
            new.append(dict(id=f"放量下跌|{r['s']}", level='中', kind='放量下跌', s=r['s'], msg=f"{r['name']}({r['s']}) {r['group']}：成交量 {r['vol']:,} 股，是 20 日均量的 {r['ratio']:.1f} 倍，当日 {r['chg']:+.1%}，收 {r['close']:.2f}（仅提示，规则不变）",
                            msg_en=f"{r['s']}: volume {r['vol']:,} shares, {r['ratio']:.1f}x its 20-day average, {r['chg']:+.1%} on the day, closed {r['close']:.2f} (reminder only)", asof=asof))
    if new: A = [a for a in A if a.get('kind') != '平安'] + new
    if not A: A = [dict(id='平安|—', level='无', kind='平安', s='—', msg=f'{asof} 收盘后未触发任何风险提示', msg_en=f'no alerts after the {asof} close', asof=asof)]
    json.dump(A, open(AP, 'w'), ensure_ascii=False)
    print('volume rows', len(VR), 'macro rows', len(MR), 'months', len(MM), 'events', len(EV))
    for a in new: print(a['level'], a['kind'], a['msg'])

if __name__ == '__main__':
    main()
