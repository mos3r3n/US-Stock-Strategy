#!/bin/bash
# One-shot refresh after new prices arrive (used by the daily check and the weekly report).
#   usage: bash run.sh <us_prices_update.json.gz>
# merge new prices -> v3 report -> v4 report -> v3 vs v4 comparison -> risk check -> market context. No parameter is fitted.
set -e
cd "$(dirname "$0")"
python3 merge.py "$1"            # append the Yahoo update to data/us_prices.json.gz
python3 report.py                # v3 (policy.json): picks, paper portfolio, trades, backtest -> dash/*.json
python3 report.py policy_v4.json dash/v4 || echo "WARNING: v4 report failed (dash/v4 not updated)"   # v4: same report -> dash/v4/*.json
# v3 vs v4 side by side (summary, positions, orders, curve); v3 stays the policy in use
python3 v4.py || echo "WARNING: v4.py failed (v4 comparison not updated)"
python3 daily_check.py "$1"      # risk alerts -> dash/alerts.json
# volume and macro context: display and reminders only, never read by the strategy
python3 context.py "$1" || echo "WARNING: context.py failed (volume/macro not updated)"
# daily and weekly summary pages for the docs site (docs/summaries, docs/en/summaries); display only, never read by the strategy
python3 tools/summaries.py > /dev/null || echo "WARNING: summaries.py failed (summary pages not updated)"
# rebuild the docs site from the fresh dash/*.json when Sphinx is installed (skipped in the cloud routine)
if [ -f tools/build_docs.py ] && python3 -c "import sphinx, myst_parser, furo" 2>/dev/null; then python3 tools/build_docs.py --quiet || echo "WARNING: docs build failed"; fi
