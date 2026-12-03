#!/bin/bash
# One-shot refresh after new prices arrive (used by the daily check and the weekly report).
#   usage: bash run.sh <us_prices_update.json.gz>
# merge new prices -> v3 report -> v4 comparison -> risk check -> market context. No parameter is fitted.
set -e
cd "$(dirname "$0")"
python3 merge.py "$1"            # append the Yahoo update to data/us_prices.json.gz
python3 report.py                # v3 (policy.json): picks, paper portfolio, trades, backtest -> dash/*.json
# v4 candidates A and C run in parallel with v3 for comparison only; v3 stays the frozen policy
python3 v4.py || echo "WARNING: v4.py failed (v4 comparison not updated)"
python3 daily_check.py "$1"      # risk alerts -> dash/alerts.json
# volume and macro context: display and reminders only, never read by the strategy
python3 context.py "$1" || echo "WARNING: context.py failed (volume/macro not updated)"
