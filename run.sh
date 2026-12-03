#!/bin/bash
# Refresh everything for the single policy: merge new prices -> report -> real account -> risk check.
# usage: bash run.sh <us_prices_update.json.gz>
set -e
cd "$(dirname "$0")"
python3 merge.py "$1"
# keep each real lot's low/high since purchase current (needs data/lots_market.json)
if [ -f data/lots_market.json ]; then python3 update_lots.py "$1"; fi
python3 report.py
if [ -f data/holdings.csv ] && [ -f data/account.json ]; then python3 real_account.py; fi
# my trading evaluation (needs data/moomoo_exports/fills_*.csv)
if ls data/moomoo_exports/fills_*.csv >/dev/null 2>&1; then python3 my_trades.py; fi
# real account under the policy (needs data/lots_market.json, refreshed from Yahoo)
if [ -f data/lots_market.json ] && [ -f data/holdings.csv ]; then python3 real_policy.py > /dev/null; fi
# risk check last, so it can read the lot-by-lot plan
python3 daily_check.py "$1"
# market context for the dashboard (volume, macro; display and reminders only, never read by the strategy)
python3 context.py "$1" || echo "WARNING: context.py failed (volume/macro not updated)"
