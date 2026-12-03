#!/bin/bash
# Local update: with the prices already written back (data/us_prices.json.gz), recompute the v3 and v4 reports and the v3/v4 comparison, then rebuild the docs.
# Downloads nothing and changes no parameter. Called by the agent installed with tools/docs_autobuild.sh after each data write-back; can also be run by hand:
#   bash tools/local_update.sh
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
echo "== $(date)  data: $("$PY" -c "import json;print(json.load(open('dash/meta.json'))[0]['asof'])" 2>/dev/null)"
"$PY" report.py > /dev/null && echo "report.py ok (stats, attribution, picks, portfolio, trades, equity)" || echo "WARNING: report.py failed"
"$PY" report.py policy_v4.json dash/v4 > /dev/null && echo "report.py v4 ok (dash/v4)" || echo "WARNING: v4 report failed"
"$PY" v4.py > /dev/null && echo "v4.py ok (v4_summary, v4_positions, v4_orders, v4_curve)" || echo "WARNING: v4.py failed"
"$PY" tools/build_docs.py --quiet && echo "docs ok" || echo "WARNING: docs build failed"
