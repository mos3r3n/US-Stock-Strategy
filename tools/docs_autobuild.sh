#!/bin/bash
# Rebuild the docs site automatically after the daily data is written back (macOS launchd user agent):
# recompute the v3/v4 reports locally (tools/local_update.sh), then rebuild.
#   install:   bash tools/docs_autobuild.sh install
#   uninstall: bash tools/docs_autobuild.sh uninstall
#   status:    bash tools/docs_autobuild.sh status
# How: watch dash/meta.json (the daily check always rewrites it) and run tools/local_update.sh when it changes. Runs only while you are logged in and the Mac is on; log in tools/docs_autobuild.log.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.us-strategy.docs-autobuild"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG="$ROOT/tools/docs_autobuild.log"

case "${1:-}" in
  install)
    PY="$(command -v python3)"
    if ! "$PY" -c "import pandas, numpy, yaml, sphinx, myst_parser, furo, matplotlib" 2>/dev/null; then
      echo "先安装依赖：$PY -m pip install --user -r $ROOT/requirements.txt -r $ROOT/docs/requirements.txt"; exit 1
    fi
    mkdir -p "$HOME/Library/LaunchAgents"
    cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>/bin/bash</string><string>-c</string>
    <string>sleep 30; cd "$ROOT" &amp;&amp; PYTHON="$PY" /bin/bash tools/local_update.sh</string>
  </array>
  <key>WatchPaths</key><array><string>$ROOT/dash/meta.json</string></array>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
  <key>ThrottleInterval</key><integer>60</integer>
</dict></plist>
PL
    launchctl unload "$PLIST" 2>/dev/null || true
    launchctl load "$PLIST"
    echo "已安装：每日数据写回后自动重算 v3/v4 并重建文档（用 $PY）。日志：$LOG"
    ;;
  uninstall)
    launchctl unload "$PLIST" 2>/dev/null || true
    rm -f "$PLIST"; echo "已卸载。"
    ;;
  status)
    if launchctl list | grep -q "$LABEL"; then echo "运行中：$PLIST"; else echo "未安装"; fi
    [ -f "$LOG" ] && { echo "最近日志："; tail -5 "$LOG"; } || true
    ;;
  *) echo "用法：bash tools/docs_autobuild.sh install | uninstall | status"; exit 1 ;;
esac
