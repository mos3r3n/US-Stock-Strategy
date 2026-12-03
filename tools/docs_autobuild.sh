#!/bin/bash
# 让文档站在每日数据写回后自动更新（macOS launchd 用户任务）：先在本机重算 v3 报告与 v4 对照，再重建文档。
#   安装：bash tools/docs_autobuild.sh install
#   卸载：bash tools/docs_autobuild.sh uninstall
#   状态：bash tools/docs_autobuild.sh status
# 原理：监视 dash/meta.json（每日检查写回数据时一定会更新它），一变化就运行 tools/local_update.sh。
# 只在你登录、电脑开着时运行；日志在 tools/docs_autobuild.log。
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
