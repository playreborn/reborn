#!/usr/bin/env bash
# One observation run under ADR 0044, 0045 and 0049: arm the proxy, start a
# game through the official client, wait, close it normally, disarm, and
# print which interface positions it called.
#
# Usage: tools/shim/run.sh <app id> [seconds after Steam loaded] [seconds to wait for Steam]
# Environment: NOAPP=1 arms without --app (no shadow or answer mode);
#              PIDARG=<pid> passes --pid (experiment 6 only);
#              EXE=<image name> counts the first [S_API] process with this
#              image name instead of the first [S_API] process, and writes
#              an "image" line before the "log" line in starts.log
#              (pick_pid.py; experiment 59).
#
# Limits (ADR 0045, 0052): at least 1 minute between starts, no daily cap;
# the start log is shim-observe/starts.log in Reborn's data folder.
# Must run outside the Claude desktop app (its registry is virtualized,
# see docs/shim/tools/README.md).
set -u
APP="$1"; WAIT="${2:-40}"; CAPTURE="${3:-60}"
HERE="$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
D="$LOCALAPPDATA/Reborn/data/shim-observe"
STARTS="$D/starts.log"
mkdir -p "$D"
# The official client must use the test account (experiment 38 ran with
# another account signed in). Checked before anything is armed or logged.
python -I "$HERE/check_account.py" || { echo "not started: sign the official client in to the test account"; exit 1; }
LAST=$(tail -1 "$STARTS" 2>/dev/null | cut -c1-19)
if [ -n "$LAST" ]; then
  GAP=$(( $(date +%s) - $(date -d "$LAST" +%s) ))
  if [ "$GAP" -lt 65 ]; then echo "waiting $((65 - GAP))s for the 1-minute gap"; sleep $((65 - GAP)); fi
fi
echo "$(date '+%F %T') start $APP" >> "$STARTS"
MARK="$D/run-start.mark"; touch "$MARK"
cd "$ROOT" || exit 1
ARGS=(arm --proxy "$(pwd -W 2>/dev/null || pwd)/target/debug/reborn_shim_observe.dll")
[ -z "${NOAPP:-}" ] && ARGS+=(--app "$APP")
[ -n "${PIDARG:-}" ] && ARGS+=(--pid "$PIDARG")
./target/debug/reborn-observe.exe "${ARGS[@]}" | head -3
# The capture is printed only after it ends; run-live.txt shows it while it
# runs ("launched", S_API lines), for a game that waits at a dialog
# (experiment 37's Outcore runs).
echo "capture output while it runs: <Reborn data>/shim-observe/run-live.txt"
OUT=$(powershell -NoProfile -ExecutionPolicy Bypass -File "$HERE/dbwin.ps1" -Seconds "$CAPTURE" -Launch -AppId "$APP" | tee "$D/run-live.txt")
echo "$OUT"
# A game that loaded the official DLL instead of the proxy recorded nothing
# (for example: armed from inside the Claude desktop app, whose registry is
# virtualized). Such a run does not count.
if echo "$OUT" | grep -q "SteamAPI_Init(): Loaded" && ! echo "$OUT" | grep -q "shim-observe"; then
  echo "PROXY NOT LOADED: the game loaded the official steamclient64.dll; this run does not count"
fi
PID_=$(echo "$OUT" | grep -oE 'pid [0-9]+' | head -1 | cut -d' ' -f2)
# A helper can load the Steam API before the game (experiment 58:
# Satisfactory's stub, Cyberpunk 2077's launcher). With EXE set, the run
# counts the first [S_API] process of that image name, read while it runs.
IMG=""
if [ -n "${EXE:-}" ] && [ -n "$PID_" ]; then
  PICK=$(python -I "$HERE/pick_pid.py" "$D/run-live.txt" "$EXE")
  echo "$PICK"
  PID_=$(echo "$PICK" | tail -1 | sed -n 's/^chosen \([0-9][0-9]*\) .*$/\1/p')
  IMG=$(echo "$PICK" | tail -1 | sed -n 's/^chosen [0-9][0-9]* //p')
fi
if [ -z "$PID_" ]; then
  echo "no S_API line seen${EXE:+ of $EXE}"
  DIR=$(grep -m1 '"installdir"' "/c/Program Files (x86)/Steam/steamapps/appmanifest_$APP.acf" | cut -d'"' -f4)
  powershell -NoProfile -ExecutionPolicy Bypass -File "$HERE/shot.ps1" -Out "$D/nosapi-$APP.png" >/dev/null
  PIDS=$(powershell -NoProfile -Command "Get-Process | Where-Object { \$_.Path -like '*\\steamapps\\common\\$DIR\\*' } | ForEach-Object { \$_.Id }" | tr -d '\r')
  echo "processes of the game: ${PIDS:-none}"
  # Only a log written during this run (process IDs are reused).
  for p in $PIDS; do [ "$D/observe-$p.log" -nt "$MARK" ] && { echo "log observe-$p.log"; echo "$(date '+%F %T') log $APP observe-$p.log" >> "$STARTS"; }; done
  for p in $PIDS; do taskkill //PID "$p" >/dev/null 2>&1; done
  # Up to two minutes after the close request, as in the normal branch
  # below (ADR 0044, 0060), before a process counts as still running.
  for i in $(seq 1 24); do
    LEFT=""
    for p in $PIDS; do tasklist //FI "PID eq $p" //NH | grep -q "$p" && LEFT="$LEFT $p"; done
    [ -z "$LEFT" ] && { echo "exited after ~$((i*5))s"; break; }
    sleep 5
  done
  for p in $PIDS; do tasklist //FI "PID eq $p" //NH | grep -q "$p" && echo "pid $p STILL RUNNING after 2 minutes; left as it is"; done
  ./target/debug/reborn-observe.exe disarm
  exit 1
fi
sleep "$WAIT"
tasklist //FI "PID eq $PID_" //NH | grep -q "$PID_" || echo "game already gone before close request"
taskkill //PID "$PID_" >/dev/null 2>&1
for i in $(seq 1 24); do tasklist //FI "PID eq $PID_" //NH | grep -q "$PID_" || { echo "exited after ~$((i*5))s"; break; }; sleep 5; done
tasklist //FI "PID eq $PID_" //NH | grep -q "$PID_" && echo "STILL RUNNING after 2 minutes; left as it is"
./target/debug/reborn-observe.exe disarm
echo "log observe-$PID_.log"
[ -n "$IMG" ] && echo "$(date '+%F %T') image $APP observe-$PID_.log $IMG" >> "$STARTS"
echo "$(date '+%F %T') log $APP observe-$PID_.log" >> "$STARTS"
