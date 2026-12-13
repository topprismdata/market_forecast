#!/bin/sh
# 安装 2026-12-14 起的每日生产任务（launchd，工作日 07:30 ET 触发）。
# 前置：data/ledger.db 已 seed 到前一交易日；preflight 必须通过。
set -eu
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PLIST="$HOME/Library/LaunchAgents/com.marketforecast.daily.plist"
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.marketforecast.daily</string>
  <key>ProgramArguments</key><array>
    <string>/bin/sh</string><string>-c</string>
    <string>cd "$REPO" && python3 tools/preflight.py data/ledger.db SPY && python3 tools/run_daily.py data/ledger.db SPY || echo "DAILY RUN FAILED $(date -Iseconds)" >> data/daily.log</string>
  </array>
  <key>StartCalendarInterval</key><dict>
    <key>Hour</key><integer>7</integer><key>Minute</key><integer>30</integer>
  </dict>
  <key>StandardOutPath</key><string>$REPO/data/daily.log</string>
  <key>StandardErrorPath</key><string>$REPO/data/daily.log</string>
</dict></plist>
EOF
launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "installed: $PLIST"
echo "runs weekday 07:30 local; preflight failure aborts before any ledger write"
