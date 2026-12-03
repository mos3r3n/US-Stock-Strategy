#!/bin/bash
# Weekly refresh: merge new prices, rebuild report data and dashboard files.
set -e
cd "$(dirname "$0")"
python3 merge.py "$1"
python3 report_data.py > /dev/null
python3 export_dash.py
# real account section (needs data/holdings.csv + data/account.json)
if [ -f data/holdings.csv ] && [ -f data/account.json ]; then python3 real_account.py; fi
# v2 parallel trial (frozen params_v2.json)
if [ -f params_v2.json ]; then python3 v2_report.py > /dev/null; fi
# daily risk check -> dash/alerts.json
python3 daily_check.py "$1"
