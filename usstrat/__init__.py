"""usstrat -- the US weekly pullback strategy as a Python package.

Layers (each module only imports from the layers above it):

    paths, config, policy        where files are; constants and policy files (v3 policy.json, v4 policy_v4.json)
    data                         price file -> one frame per ticker; dividends; as-traded (split-adjusted) prices
    signals                      volatility features and estimators, weekly decision dates
    rangemodel                   frozen range model: expected high / low ranges, trade plan
    execution                    one trade: limit fill, take profit / stop / time exit
    rules                        capital weights per stock, pause rules, market filters
    pit                          point-in-time selection of representatives (rule M, v4)
    portfolio                    day-by-day portfolio simulation, summary statistics, benchmarks
    metrics                      risk-adjusted metrics, blended benchmark, P&L attribution
    report, compare, alerts,     the daily jobs: report for one policy, v3 vs v4, risk alerts,
    context, merge               volume / macro context, merging a price update

Command line:  python3 -m usstrat {merge|report|compare|check|context|run} ...  (see usstrat/__main__.py)
The root scripts report.py, v4.py, daily_check.py, context.py and merge.py are thin wrappers kept for run.sh."""
__version__ = '2026.12.03'
