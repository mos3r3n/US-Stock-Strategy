#!/bin/bash
# 本机更新：用已经写回的最新行情（data/us_prices.json.gz）在本机重算 v3、v4 报告和两者对照，再重建文档站。
# 不下载任何东西，不改任何参数。由 tools/docs_autobuild.sh 安装的后台任务在每日数据写回后自动调用，也可以手动运行：
#   bash tools/local_update.sh
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
echo "== $(date)  data: $("$PY" -c "import json;print(json.load(open('dash/meta.json'))[0]['asof'])" 2>/dev/null)"
"$PY" report.py > /dev/null && echo "report.py ok (stats, attribution, picks, portfolio, trades, equity)" || echo "WARNING: report.py failed"
"$PY" report.py policy_v4.json dash/v4 > /dev/null && echo "report.py v4 ok (dash/v4)" || echo "WARNING: v4 report failed"
"$PY" v4.py > /dev/null && echo "v4.py ok (v4_summary, v4_positions, v4_orders, v4_curve)" || echo "WARNING: v4.py failed"
"$PY" tools/build_docs.py --quiet && echo "docs ok" || echo "WARNING: docs build failed"
