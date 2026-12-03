# Price audit (2026-12-03)

118 tickers checked. Tickers with any coverage / consistency flag: 0.

Adjustments above 2% in one day (special dividends, spin-offs or data errors; check by hand): BX 5, CME 8, COST 5, DHR 1, KLAC 1, MO 12, NEM 1, PGR 8, SCCO 1, SNDK 1, T 12, TSM 6, VZ 1, WFC 1, XOM 1

Large one-day moves (> 25%, adjusted): AMD 1, COP 1, CRM 1, DELL 2, DHR 1, FTNT 2, IBM 1, INTC 2, META 1, MPC 1, MRVL 2, NET 1, NFLX 1, NOW 1, NVDA 2, ORCL 1, PANW 1, PLTR 3, SNDK 3, SNOW 2, UBER 1, VLO 1, VRTX 1

Dividend events found: 4586 (details in dividend_events.csv).

## Execution impact (training period)

policy  trades_adjusted  trades_split  same_orders  outcome_changed  dividends_received  cagr_adjusted  cagr_split
    v3              824           800          693               10             7313.57         0.1651      0.1629
    v4             1235          1177         1086               14             9534.96         0.1584      0.1557

outcome_changed = orders placed on the same day and stock whose result (take profit / stop / time exit) differs between the two price modes.
