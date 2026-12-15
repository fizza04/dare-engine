#!/usr/bin/env bash
# Mission 022 desktop lifecycle verification (consolidated).
set -u
RUNTIME="$HOME/Library/Application Support/com.clipdesk.missions/runtime"
OUT=/Users/mac/Desktop/products/clipdesk-m022/docs/mission-022/evidence/desktop/lifecycle-test.txt
LOG=/private/var/folders/m_/fv6fjwk9751_3_tknv5ff7ww0000gn/T/opencode/lifecycle-app.log

procs() { ps -o pid,ppid,command -ax | grep -E "Clipdesk.app/Contents/MacOS/clipdesk-missions|Resources/app/api|Resources/app/worker|web-standalone" | grep -v grep | cut -c1-110; }
ports() { lsof -nP -iTCP:3120 -iTCP:3121 -iTCP:3122 -sTCP:LISTEN 2>/dev/null | tail -n +2; }
step() { echo; echo "--- $1 ---"; echo "[$(date -u +%H:%M:%S)]"; procs; echo "ports:"; ports; echo "children.json: $(cat "$RUNTIME/children.json" 2>/dev/null || echo '(none)')"; }
app_pid() { pgrep -f "Clipdesk.app/Contents/MacOS/clipdesk-missions" | head -1; }

: > "$OUT"
{
  echo "=== Mission 022 desktop lifecycle verification ==="
  date -u
  echo "app binary sha256: $(shasum -a 256 /Applications/Clipdesk.app/Contents/MacOS/clipdesk-missions | cut -d' ' -f1)"
} >> "$OUT"

pkill -f "Clipdesk.app/Contents/MacOS/clipdesk-missions" 2>/dev/null
sleep 4

echo "=== 1. normal start ===" | tee -a "$OUT"
open -a /Applications/Clipdesk.app
sleep 35
step "after normal start" | tee -a "$OUT"
P=$(app_pid); echo "app pid: $P" | tee -a "$OUT"

echo "=== 2. unexpected exit (SIGKILL) ===" | tee -a "$OUT"
kill -9 "$P" 2>/dev/null
sleep 6
step "after SIGKILL (children orphaned, record left)" | tee -a "$OUT"

echo "=== 3. restart (reaper) ===" | tee -a "$OUT"
open -a /Applications/Clipdesk.app
sleep 35
step "after restart (orphans reclaimed, fresh children, same ports)" | tee -a "$OUT"
P2=$(app_pid); echo "app pid: $P2" | tee -a "$OUT"
echo "api identity: $(curl -s --max-time 5 http://127.0.0.1:3121/healthz/runtime | head -c 200)" | tee -a "$OUT"

echo "=== 4. normal quit ===" | tee -a "$OUT"
osascript -e 'quit app "Clipdesk"' >/dev/null 2>&1
sleep 8
step "after normal quit (children stopped, record forgotten)" | tee -a "$OUT"
echo "app log tail:" | tee -a "$OUT"
tail -5 "$LOG" | tee -a "$OUT"
