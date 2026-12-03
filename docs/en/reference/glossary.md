# Glossary

| Term | Meaning |
|---|---|
| Representatives | The few stocks per category that are actually traded (v3: fixed 21; v4: re-picked every January by market cap) |
| Category | The universe split into 5 groups by weekly-return correlation: healthcare, big tech, semis & AI hardware, defensive & consumer, cyclical |
| Pullback limit buy | At the end of each week, a limit buy below the close on representatives that fell the most, valid for the next 5 trading days |
| Sigma (volatility) | Daily volatility estimate of a stock (1/2 Garman-Klass 21-day + 1/2 252-day stdev), used for limit depth, ranking and sizing |
| Take profit / stop loss | Sell orders at fixed percentages of the fill price; if both are touched on the same day the stop counts |
| Maximum holding | 63 trading days (about a quarter); sold at the close on the last day |
| Pause | A stock whose closed strategy trades over the past 52 weeks number at least 3 and lost money on average gets no new orders |
| Long-term sleeve | QQQ bought with 30% of capital on day one and held |
| Idle cash | Cash left after reserving pending orders and one week of new orders; half of it buys QQQ |
| Single-stock cap | v4: at order time, one stock (holdings + pending + new order) stays under 10% of equity |
| Paper portfolio | A USD 90,000 portfolio simulated day by day under the rules (not a real account) |
| Training period | 2015-01-02 to 2025-10-24; the only data used to choose parameters |
| Freeze date / sealed period | Parameters frozen on 2025-10-24; later data is out of sample for v3 |
| Forward record | Results on data that appeared after the parameters were chosen: v3 from 2025-10-27, v4 from the 2026-12-04 close |
| Reference period | 2025-10-27 to date. Already seen when v4 was chosen, so not out of sample for v4 |
| Point-in-time selection | Choosing representatives with only the data available at the time, so the backtest does not "know" who will grow |
| Selection / survivorship bias | The backtest uses information known only later (who became large, who was not delisted), which makes results look better |
| 70/30 mix | 70% QQQ + 30% T-bills, rebalanced daily; a passive benchmark with a similar market exposure |
| Sharpe (excess) | Mean of (daily return − daily T-bill return) / its stdev x sqrt(252) |
| Beta / alpha | Regression on QQQ: beta is how much the strategy moves with QQQ, alpha the annual excess return net of that |
| Walk-forward | Choose parameters each year with past data only, test them on the next year, roll forward |
| PBO | Probability of backtest overfitting: over many splits of the data in two halves, how often the in-sample best ranks in the bottom half out of sample |
| Deflated Sharpe | The probability that a Sharpe ratio is still significant after removing the luck of trying many combinations and keeping the best |
| Carhart four factors | Market, size, value and momentum; the regression intercept is the return the factors cannot explain |
| Delisting scenario | Replace a share of trades with large losses to see how many "unseen bad outcomes" the conclusion can absorb |
