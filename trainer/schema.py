"""Policy parameter reference: what each field means, which values it takes, where in the code it acts, and whether
it should be tuned in training.

Used by:

- ``python3 -m trainer params [--policy policy_v4.json ...]``: print every parameter with its current values;
- ``trainer.config.validate``: every parameter name and value in an experiment YAML (search, overrides, defaults, compare.set, derive) is checked here, so a typo such as ``slot_multi`` stops the run with a suggestion instead of silently evaluating an unchanged policy;
- the docs pages (parameter tables are generated from this list; ``zh`` / ``values_zh`` are the Chinese display text, ``en`` / ``values_en`` the English one).

``kind``:

- ``search``: a regular parameter, fine to put in a search;
- ``research``: an experimental switch, off by default and unused by v3 and v4;
- ``frozen``: produced by the classification, range-model or point-in-time pipeline; do not edit it in trainer (re-run that pipeline instead);
- ``meta``: descriptive only; the simulation does not read it.

``<c>`` in a path stands for a category key "1".."5" (1 healthcare, 2 big tech, 3 semis & AI hardware,
4 defensive/consumer/payments, 5 cyclical), e.g. ``exit_by_cat.2.tp_fixed``."""
import difflib, re

GROUP_ZH = {'universe': '股票池与代表股', 'vol': '波动率与区间模型', 'entry': '选股与下单', 'exit': '卖出', 'sizing': '仓位与资金', 'meta': '说明字段'}
KIND_EN = {'search': 'tunable', 'research': 'research switch', 'frozen': 'pipeline output', 'meta': 'record only'}
KIND_ZH = {'search': '可调', 'research': '研究开关', 'frozen': '流程生成', 'meta': '记录'}

def _p(path, group, kind, en, values_en, zh, values_zh, code, choices=None):
    return dict(path=path, group=group, kind=kind, en=en, values_en=values_en, zh=zh, values_zh=values_zh, code=code, choices=choices)

P = [
    # ---------------------------------------------------------------- universe and representatives
    _p('universe', 'universe', 'frozen', 'Stock universe: top 100 US stocks by market cap at the freeze date (2025-10) plus TSM', 'list of tickers',
       '股票池：冻结日（2025-10）美股市值前 100 加台积电', '代码列表', 'archive/2026-10-27_v1_v2/retrain_2015'),
    _p('cats', 'universe', 'frozen', 'Category of each stock (clustered on weekly returns in the training period)', '"1".."5"',
       '每只股票属于哪一类（按训练期周收益相关性聚类）', '1–5', 'usstrat/portfolio.py, usstrat/pit.py'),
    _p('catname', 'universe', 'meta', 'Category names (display)', 'text', '类别名称', '文字', 'usstrat/report.py'),
    _p('cn', 'universe', 'meta', 'Chinese stock names (display)', 'text', '中文名', '文字', 'usstrat/report.py'),
    _p('picks', 'universe', 'frozen', 'Representatives {category: [tickers]}. v3: fixed 21 names; v4: copy of the current year, picks_schedule is what counts',
       '{cat: [tickers]}', '代表股。v3 固定 21 只；v4 是当年名单的副本，实际以 picks_schedule 为准', '{类别: [代码]}', 'portfolio.simulate'),
    _p('picks_schedule', 'universe', 'frozen', 'Dated lists of representatives (v4: one per January). New orders only for the current list; open lots run to their exit',
       '[{from, picks}]', '按日期切换的代表股名单（v4 每年 1 月一份）。只给当期名单下新单，已有持仓照常走完', '[{from, picks}]', 'portfolio.simulate'),
    _p('pit_rule', 'universe', 'frozen', 'Point-in-time selection rule and the 2025-10-24 market-cap snapshot; pit.py adds each new year from it',
       '{rule, anchor, top, min_history, first_year, n, mcap}', '时点选股规则与 2025-10-24 市值快照；新的一年由 pit.py 按它自动生成名单', '{rule, anchor, top, …}', 'usstrat/pit.py'),
    _p('pit_rule.n.<c>', 'universe', 'search', 'Point-in-time rule: how many names per category (largest point-in-time market caps)', 'integer; now 3/6/6/3/3',
       '时点选股：每类选几只（时点市值最大的前 N 只）', '整数；现行 3/6/6/3/3', 'usstrat/pit.py'),
    _p('pit_rule.top', 'universe', 'search', 'Point-in-time rule: keep the top N by point-in-time market cap before picking by category', 'integer; now 100',
       '时点选股：先取时点市值前多少名，再按类别挑', '整数；现行 100', 'usstrat/pit.py'),
    _p('pit_rule.min_history', 'universe', 'search', 'Point-in-time rule: trading days of history a stock needs to be eligible', 'integer; now 252 (~1 year)',
       '时点选股：至少要有多少个交易日的行情', '整数；现行 252（约 1 年）', 'usstrat/pit.py'),
    _p('pit_rule.freq', 'universe', 'search', 'Point-in-time rule: how often the list is renewed (Y yearly in January, H half-yearly, Q quarterly)', 'Y | H | Q; now Y',
       '时点选股：多久换一次名单（Y 每年 1 月，H 每半年，Q 每季度）', 'Y | H | Q；现行 Y', 'usstrat/pit.py', choices=['Y', 'H', 'Q']),
    _p('pit_rule.rank', 'universe', 'search', 'Point-in-time rule: how names are ranked within a category (market cap, or past 6 / 12 / 12-minus-1 month return)', 'mcap | ret126 | ret252 | ret252_21; now mcap',
       '时点选股：类内排序依据（市值，或过去 6 个月 / 12 个月 / 12 个月去掉最近 1 个月的涨幅）', 'mcap | ret126 | ret252 | ret252_21；现行 mcap', 'usstrat/pit.py', choices=['mcap', 'ret126', 'ret252', 'ret252_21']),
    _p('pit_rule.pool', 'universe', 'search', 'Point-in-time rule with a return ranking: only the pool x N largest caps of the category are eligible', 'integer or absent (whole category); now absent',
       '按涨幅排序时：只在本类市值最大的 pool×N 只里挑', '整数，或不设（全类）；现行不设', 'usstrat/pit.py'),
    _p('excluded_names', 'universe', 'meta', 'Names removed by hand (record only; the simulation does not read it)', 'list of tickers',
       '人工剔除的股票（记录用，模拟不读）', '代码列表', '—'),
    # ---------------------------------------------------------------- volatility and range model
    _p('sigma_key', 'vol', 'search', 'Daily volatility estimator used for limit prices, ranking and position weights',
       'gk+252 (1/2 Garman-Klass 21d + 1/2 252d stdev), v63, ew94, ew+252, mix3',
       '日波动率 σ 的估计方法，用于限价、排序和仓位权重', 'gk+252（½ Garman-Klass 21 日 + ½ 252 日标准差）、v63、ew94、ew+252、mix3',
       'signals.SIGMAS, signals.sigma_at', ['gk+252', 'v63', 'ew94', 'ew+252', 'mix3']),
    _p('sigma', 'vol', 'meta', 'Same as sigma_key (old field)', 'text', '同 sigma_key（旧字段）', '文字', '—'),
    _p('qgrid', 'vol', 'frozen', 'Probability grid of the range model', '0.01–0.99', '区间模型的概率网格', '0.01–0.99', 'rangemodel.ranges'),
    _p('qt', 'vol', 'frozen', 'Range model: quantiles of 5/21/63-day highs and lows in units of sigma·sqrt(H) (shown as "future ranges"; does not affect trading)',
       'quantile table', '区间模型：5/21/63 日最高价、最低价相对 σ·√H 的分位数（页面上的“未来区间”，不影响买卖）', '分位表', 'rangemodel.ranges'),
    _p('probs', 'vol', 'frozen', 'Range-model calibration results (record)', 'table', '区间模型拟合时的检验结果（记录）', '表', '—'),
    # ---------------------------------------------------------------- selection and orders
    _p('select', 'entry', 'search', 'How weekly candidates are ranked',
       'rev = largest volatility-scaled drop this week first; mom = weakest 6-month momentum first; fewest = fewest open lots first; all = no ranking, no per-week limit',
       '每周候选的排序方式', 'rev = 本周按 σ 折算跌得最多的先买；mom = 半年动量最弱的先买；fewest = 持仓批数少的先买；all = 不排序、不限只数',
       'portfolio.simulate', ['rev', 'mom', 'fewest', 'all']),
    _p('weekly_k', 'entry', 'search', 'Max new orders per week (derived as 4 x per_cat in the experiments)', 'integer; v3 4, v4 8',
       '每周最多下几笔新单（实验里由 4 × per_cat 派生）', '整数；v3 4，v4 8', 'portfolio.simulate'),
    _p('monthly_max', 'entry', 'search', 'Max new orders per calendar month (derived as 15 x per_cat)', 'integer; v3 15, v4 30',
       '每月最多下几笔新单（由 15 × per_cat 派生）', '整数；v3 15，v4 30', 'portfolio.simulate'),
    _p('per_cat', 'entry', 'search', 'Max names per category per week', 'integer; v3 1, v4 2', '同一类每周最多选几只', '整数；v3 1，v4 2', 'portfolio.simulate'),
    _p('max_positions', 'entry', 'search', 'Max open + pending lots in one stock', 'integer; now 3', '同一只股票最多同时持有 / 挂单几批', '整数；现行 3', 'portfolio.simulate'),
    _p('exclude_rule', 'entry', 'search', 'Pause rule: when a stock gets no new orders',
       'track52 = >=3 closed trades in 52 weeks with a negative average; track26 = same over 26 weeks; mom6 = down over 6 months and weakest in its category; rel12 = 12-month return >20 pts below its category; none',
       '暂停规则：什么情况下某只股票暂停下新单',
       'track52 = 过去 52 周已平仓 ≥ 3 笔且平均亏损；track26 = 同上 26 周；mom6 = 半年下跌且类内最弱；rel12 = 12 个月落后类平均 20 个百分点以上；none = 不暂停',
       'rules.RULES', ['track52', 'track26', 'mom6', 'rel12', 'none']),
    _p('regime', 'entry', 'search', 'Market filter on new order size (never sells open lots)',
       'none; half = halve when SPY < 200d MA; pause = no new orders when SPY < 200d MA; ma50 = halve when 50d MA < 200d MA; vix = halve at VIX>=25, stop at >=35; three = combined',
       '大盘环境过滤（只影响新单大小，不卖出已有持仓）',
       'none；half = SPY 跌破 200 日线新单减半；pause = 跌破则暂停；ma50 = 50 日线低于 200 日线减半；vix = VIX ≥ 25 减半、≥ 35 暂停；three = 三档组合',
       'rules.regime_mult', ['none', 'half', 'pause', 'ma50', 'vix', 'three']),
    _p('entry_a', 'entry', 'search', 'Limit depth: limit B = decision-day close x exp(-a · sigma · sqrt(days valid))', 'number; now 0.5 (about half a weekly sigma below the close)',
       '限价深度：限价 B = 决策日收盘价 × exp(−a · σ · √有效天数)', '小数；现行 0.5（约低于收盘价半个周波动）', 'execution.track'),
    _p('entry_window', 'entry', 'research', 'Trading days a limit order stays valid (default 5 = the next week)', 'integer',
       '限价单有效的交易日数（默认 5，即下一周）', '整数', 'execution.track'),
    _p('entry_days', 'entry', 'meta', 'Old field (the simulation uses entry_window)', 'integer', '旧字段（模拟用 entry_window）', '整数', '—'),
    _p('decision', 'entry', 'research', 'Decision frequency', 'weekly (in use: last trading day of each week) / daily',
       '决策频率', 'weekly（现行，每周最后一个交易日）/ daily', 'portfolio.simulate', ['weekly', 'daily']),
    _p('min_z', 'entry', 'research', "Drop threshold: only order if this week's sigma-scaled return is below this value", 'negative number, e.g. -1',
       '跌幅门槛：本周按 σ 折算的收益低于该值才下单', '负数，如 −1', 'portfolio.simulate'),
    _p('day_k', 'entry', 'research', 'With daily decisions: max new orders per day', 'integer', '每日决策时每天最多下几笔', '整数', 'portfolio.simulate'),
    _p('trend_ma', 'entry', 'research', 'Stock trend filter: only buy when the close is above trend_band x its N-day average', 'integer days, e.g. 200',
       '个股趋势过滤：只买收盘价高于 trend_band × N 日均线的股票', '整数天数，如 200', 'portfolio.simulate'),
    _p('trend_band', 'entry', 'research', 'Multiplier used with trend_ma', 'number, default 1.0', '与 trend_ma 配合的倍数', '小数，默认 1.0', 'portfolio.simulate'),
    # ---------------------------------------------------------------- exits
    _p('tp_fixed', 'exit', 'search', 'Take profit at fill x (1 + tp_fixed), except categories overridden in exit_by_cat', 'number; now 0.10',
       '止盈：成交价 × (1 + tp_fixed)；exit_by_cat 覆盖的类别除外', '小数；现行 0.10', 'execution.track'),
    _p('sl_fixed', 'exit', 'search', 'Stop loss at fill x (1 - sl_fixed)', 'number; now 0.08', '止损：成交价 × (1 − sl_fixed)', '小数；现行 0.08', 'execution.track'),
    _p('exit_by_cat', 'exit', 'search', 'Per-category exits {category: {tp_fixed, sl_fixed, trail}} overriding tp_fixed / sl_fixed', '{category: {...}}',
       '按类别覆盖止盈止损 {类别: {tp_fixed, sl_fixed, trail}}', '{类别: {...}}', 'portfolio.simulate -> execution.track'),
    _p('exit_by_cat.<c>.tp_fixed', 'exit', 'search', 'Take profit for one category', 'number; big tech 0.08, semis 0.12',
       '某一类单独的止盈比例', '小数；科技 0.08，半导体 0.12', 'portfolio.simulate -> execution.track'),
    _p('exit_by_cat.<c>.sl_fixed', 'exit', 'search', 'Stop loss for one category', 'number; big tech and semis 0.04',
       '某一类单独的止损比例', '小数；科技、半导体 0.04', 'portfolio.simulate -> execution.track'),
    _p('exit_by_cat.<c>.trail', 'exit', 'research', 'Trailing stop for one category: once up by trigger, raise the stop to cost (stop: be) or to peak x (1 - stop)',
       '{trigger, stop, no_tp} or null', '移动止损：涨到 trigger 后把止损抬到成本（stop: be）或高点回撤 stop', '{trigger, stop, no_tp} 或 null', 'execution.track'),
    _p('trail', 'exit', 'research', 'Trailing stop for all categories (as above)', '{trigger, stop, no_tp} or null',
       '全部类别的移动止损（同上）', '{trigger, stop, no_tp} 或 null', 'execution.track'),
    _p('tp_b', 'exit', 'search', 'Volatility take profit when tp_fixed is empty: fill x exp(b · sigma · sqrt(hold))', 'number; overridden by the fixed % now',
       '波动率止盈：tp_fixed 为空时止盈 = 成交价 × exp(b · σ · √hold)', '小数；现行被固定比例覆盖', 'execution.track'),
    _p('sl_c', 'exit', 'search', 'Volatility stop when sl_fixed is empty: fill x exp(-c · sigma · sqrt(hold))', 'number; overridden by the fixed % now',
       '波动率止损：sl_fixed 为空时止损 = 成交价 × exp(−c · σ · √hold)', '小数；现行被固定比例覆盖', 'execution.track'),
    _p('sl_cap', 'exit', 'research', 'Cap a volatility stop at this % below the fill', 'number', '波动率止损最多不超过成交价的这个比例', '小数', 'execution.track'),
    _p('hold', 'exit', 'search', 'Max holding period in trading days; sold at the close on the last day', 'integer; now 63 (~one quarter)',
       '最长持有交易日数，到期按收盘价卖出', '整数；现行 63（约一季）', 'execution.track'),
    _p('cost', 'exit', 'meta', 'Record only; the simulation uses portfolio.COST = 0.05% per side', 'number', '记录用；模拟实际用 portfolio.COST = 每边 0.05%', '小数', '—'),
    # ---------------------------------------------------------------- execution assumptions (research switches; defaults = what v3 / v4 use)
    _p('exec_prices', 'exit', 'research', 'Prices used for fills, stops and marks: adjusted = dividend-adjusted OHLC (in use); split = split-adjusted prices as traded, with cash dividends credited to open lots on the ex-date',
       'adjusted (in use) / split', '成交、止盈止损和持仓估值用哪种价格：adjusted = 股息复权价（现行）；split = 只按拆股调整的实际成交价，现金股息在除息日计入', 'adjusted（现行）/ split', 'portfolio.simulate', ['adjusted', 'split']),
    _p('fill_day_exits', 'exit', 'research', 'Exits checked on the fill day (daily bars cannot tell the order of events): sl = stop only (in use); none = neither; both = both, stop first',
       'sl (in use) / none / both', '成交当天检查哪些卖出（日线分不清先后）：sl = 只查止损（现行）；none = 都不查；both = 都查、止损优先', 'sl（现行）/ none / both', 'execution.track', ['sl', 'none', 'both']),
    _p('fill_buffer', 'entry', 'research', 'Limit fills only if the low goes this fraction below the limit (queue / partial-fill risk)', 'number, default 0',
       '只有最低价低于限价这个比例才算成交（排队、部分成交的风险）', '小数，默认 0', 'execution.track'),
    _p('stop_slip', 'exit', 'research', 'Stops fill this fraction worse than the stop price', 'number, default 0', '止损成交价比止损价再差这个比例', '小数，默认 0', 'execution.track'),
    _p('apply_cash_spread', 'sizing', 'research', 'Deduct cash_spread from the T-bill rate for cash interest', 'true / false (default false)',
       '现金利息按国库券利率减去 cash_spread 计算', 'true / false（默认 false）', 'portfolio.simulate', [True, False]),
    # ---------------------------------------------------------------- sizing and cash
    _p('capital', 'sizing', 'meta', 'Starting capital (trainer uses settings.capital)', 'USD; 90000', '起始本金（trainer 用 settings.capital）', '美元；90000', 'portfolio.simulate'),
    _p('cat_weight', 'sizing', 'search', 'Capital weight of each category {category: share}; see cat_weight.<c>', '{"1".."5": number}',
       '每类占本金的比例 {类别: 比例}；见 cat_weight.<c>', '{类别: 小数}', 'rules.weights'),
    _p('cat_weight.<c>', 'sizing', 'search', 'Share of capital per category; 0 = the category is not traded', 'number; now big tech 0.3, semis 0.2, cyclical 0.2, others 0',
       '每类占本金的比例；0 = 这一类不交易', '小数；现行 科技 0.3、半导体 0.2、周期 0.2，其余 0', 'rules.weights'),
    _p('slot_mult', 'sizing', 'search', 'Order size = capital x stock weight / max_positions x slot_mult (stock weights are 1/sigma within a category)', 'number; v3 2, v4 3',
       '单笔额度 = 本金 × 个股权重 ÷ max_positions × slot_mult（类内按 1/σ 分配权重）', '小数；v3 2，v4 3', 'portfolio.simulate'),
    _p('cap_single', 'sizing', 'search', 'Single-stock cap: at order time, holdings + pending + new order in one stock <= cap_single x equity (limits buying only)',
       'number or null; v3 none, v4 0.10', '单只股票上限：下单时该股持仓 + 挂单 + 新单 ≤ cap_single × 当前净值（只限制买入）', '小数或 null；v3 无，v4 0.10', 'portfolio.simulate'),
    _p('spy_sleeve', 'sizing', 'search', 'Long-term sleeve: share of capital put into `park` on day one and held', 'number; now 0.3',
       '长期仓：第一天用本金的这个比例买 park 并一直持有', '小数；现行 0.3', 'portfolio.simulate'),
    _p('spy_frac', 'sizing', 'search', 'Share of idle cash (after pending orders and one week of new orders) put into `park`', '0–1; now 0.5',
       '闲置资金（扣除挂单和一周预留后）买 park 的比例', '0–1；现行 0.5', 'portfolio.simulate'),
    _p('park', 'sizing', 'search', 'What the sleeve and idle cash buy', 'QQQ (in use) / SPY', '长期仓与闲置资金买什么', 'QQQ（现行）/ SPY', 'portfolio.simulate', ['QQQ', 'SPY']),
    _p('cash_rate', 'sizing', 'search', 'Cash interest per year; null = 13-week T-bill (^IRX) day by day', 'number or null',
       '现金年利率；null = 用 13 周国库券（^IRX）逐日计息', '小数或 null', 'portfolio.simulate'),
    _p('cash_spread', 'sizing', 'meta', 'Broker rate below T-bills (record only; not deducted, so interest is slightly optimistic)', 'number; 0.003',
       '券商利率比国库券低多少（记录用，模拟目前不扣，利息略偏乐观）', '小数；0.003', '—'),
    # ---------------------------------------------------------------- descriptive fields
    *[_p(k, 'meta', 'meta', e, 'text / date', z, '文字 / 日期', c) for k, e, z, c in [
        ('cutoff', 'Last day of the training period (freeze date)', '训练期最后一天（冻结日）', 'usstrat/config.py, trainer windows'),
        ('dev_start', 'Start of the training data', '训练数据起点', 'usstrat/config.py'),
        ('paper_start', 'Start of the forward record', '前向记录起点', 'usstrat/report.py, usstrat/compare.py'),
        ('trained_on', 'Training period (record)', '训练区间（记录）', '—'), ('name', 'Policy file name (record)', '策略文件名（记录）', '—'),
        ('version', 'Version id', '版本号', 'usstrat/report.py'), ('note', 'Free-text note', '说明', '—')]],
]

GROUPS = list(dict.fromkeys(p['group'] for p in P))
_RX = [(re.compile('^' + re.escape(p['path']).replace(re.escape('<c>'), '[1-5]') + '$'), p) for p in P]

def find(path):
    """Path -> reference entry. Sub-fields of snapshot data (e.g. pit_rule.mcap.AAPL) map to their parent entry."""
    for rx, p in _RX:
        if rx.match(path): return p
    head = path.split('.')[0]
    if head in ('pit_rule', 'picks', 'picks_schedule', 'cats', 'cn', 'qt', 'probs', 'catname'):
        return next((p for p in P if p['path'] == head), None)
    return None

def check(path, value=None):
    """Return an error message, or None if the path (and value, for parameters with fixed choices) is valid."""
    p = find(path)
    if p is None:
        near = difflib.get_close_matches(path, [x['path'].replace('<c>', '2') for x in P], n=3, cutoff=0.5)
        return f'unknown parameter `{path}`' + (f' (did you mean {", ".join(near)}?)' if near else '') + '; list them with: python3 -m trainer params'
    if value is not None and p.get('choices') and value not in p['choices']:
        return f'`{path}` = {value!r} is not one of {p["choices"]}'
    return None

def check_config(cfg):
    """Check every parameter name/value an experiment config uses. Returns (errors, notes)."""
    errs, notes = [], []
    def chk(path, v=None, where=''):
        e = check(path, v)
        if e: errs.append(f'{where}: {e}'); return
        k = find(path)['kind']
        if k in ('frozen', 'meta') and where.startswith('search'):
            notes.append(f'{where}: `{path}` is a "{KIND_EN[k]}" field and is normally not tuned')
    for k, v in (cfg.get('defaults') or {}).items(): chk(k, v, 'defaults')
    for k, v in (cfg.get('overrides') or {}).items(): chk(k, v, 'overrides')
    s = cfg.get('search') or {}
    for k in (s.get('derive') or {}): chk(k, None, 'search.derive')
    for k, vs in (s.get('grid') or {}).items():
        for v in expand(vs): chk(k, v, 'search.grid')
    for st in s.get('steps') or []:
        nm = f"search.steps[{st.get('name', '?')}]"
        if 'param' in st:
            for v in expand(st.get('values', [])): chk(st['param'], v, nm)
        for k, vs in (st.get('grid') or {}).items():
            for v in expand(vs): chk(k, v, nm)
        for o in st.get('options') or []:
            for k, v in (o.get('set') or {}).items(): chk(k, v, nm)
    for c in cfg.get('compare') or []:
        for k, v in (c.get('set') or {}).items(): chk(k, None, f"compare[{c.get('id', c.get('label'))}]")
    return list(dict.fromkeys(errs)), list(dict.fromkeys(notes))

def expand(vs):
    """A list of values, or a range written as {from: 0.3, to: 0.7, step: 0.1} (both ends included)."""
    if isinstance(vs, dict) and {'from', 'to', 'step'} <= set(vs):
        a, b, st = float(vs['from']), float(vs['to']), float(vs['step'])
        n = int(round((b - a) / st)); out = [round(a + i * st, 10) for i in range(n + 1)]
        return [int(x) for x in out] if all(isinstance(vs[k], int) for k in ('from', 'to', 'step')) else out
    return list(vs)

def value(Pd, path):
    """Display value of a parameter in a policy dict; <c> paths list every category that has a value."""
    from .params import get, fmt
    if '<c>' in path:
        got = [(c, get(Pd, path.replace('<c>', c))) for c in '12345']
        return ', '.join(f'{c}: {fmt(v)}' for c, v in got if v is not None) or '—'
    v = get(Pd, path, '—')
    if isinstance(v, (dict, list)): return f'({len(v)} items)'
    return '—' if v == '—' else fmt(v)

def table_zh(policies):
    """[(label, policy dict)] -> Markdown parameter tables in Chinese for the docs site."""
    out = []
    for g in GROUPS:
        out.append(f'### {GROUP_ZH[g]}\n')
        out.append('| 参数 | 类型 | 含义 | 取值 | ' + ' | '.join(l for l, _ in policies) + ' | 生效位置 |')
        out.append('|---|---|---|---|' + '---|' * len(policies) + '---|')
        for p in [x for x in P if x['group'] == g]:
            vals = ' | '.join(value(Pd, p['path']).replace('none', '无').replace('items', '项') for _, Pd in policies)
            out.append(f"| `{p['path']}` | {KIND_ZH[p['kind']]} | {p['zh']} | {p['values_zh']} | {vals} | {p['code']} |")
        out.append('')
    return '\n'.join(out)

def table_en(policies):
    """[(label, policy dict)] -> Markdown parameter tables in English for the docs site."""
    names = {'universe': 'Universe and representatives', 'vol': 'Volatility and range model', 'entry': 'Selection and orders', 'exit': 'Exits',
             'sizing': 'Sizing and cash', 'meta': 'Descriptive fields'}
    out = []
    for g in GROUPS:
        out.append(f'### {names[g]}\n')
        out.append('| Parameter | Kind | Meaning | Values | ' + ' | '.join(l for l, _ in policies) + ' | Used in |')
        out.append('|---|---|---|---|' + '---|' * len(policies) + '---|')
        for p in [x for x in P if x['group'] == g]:
            vals = ' | '.join(('(text)' if re.search('[\u4e00-\u9fff]', value(Pd, p['path'])) else value(Pd, p['path'])) for _, Pd in policies)
            out.append(f"| `{p['path']}` | {KIND_EN[p['kind']]} | {p['en']} | {p['values_en']} | {vals} | {p['code']} |")
        out.append('')
    return '\n'.join(out)
