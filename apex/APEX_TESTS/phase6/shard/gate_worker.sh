#!/usr/bin/env bash
# gate_worker.sh: one helper machine's slice of the gate's pre-runs, taken from the END of the chain's list.
#
#   bash gate_worker.sh --slice K/N --pine-sha SHA256 [--nq 30] [--branch NAME] [--no-push]     start detached, return at once
#   bash gate_worker.sh --wait                                                                  block until DONE or FAILED
# Resumable: the same start command again goes on with the runs that are not on the branch yet. One ES run at a time (11 GB),
# two NQ runs at a time (7 GB each). Each finished run is packed (xz), committed to its own orphan branch and pushed.
# It makes run files only. It reads no result and computes no statistic.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"; cd "$ROOT"
OUT="${GATE_OUT:-$HOME/shard_gate}"; LOG="$OUT/worker.log"; mkdir -p "$OUT"
SLICE=""; SHA=""; NQ=30; BRANCH=""; PUSH=1; FG=0; TESTN=""
while [ $# -gt 0 ]; do case "$1" in
  --slice) SLICE="$2"; shift 2 ;; --pine-sha) SHA="$2"; shift 2 ;; --nq) NQ="$2"; shift 2 ;; --branch) BRANCH="$2"; shift 2 ;;
  --no-push) PUSH=0; shift ;; --fg) FG=1; shift ;; --test) TESTN="$2"; shift 2 ;;                 # --test BARS: one short run
  --wait) until [ -f "$OUT/DONE" ] || [ -f "$OUT/FAILED" ] || ! { [ -f "$OUT/pid" ] && kill -0 "$(cat "$OUT/pid")" 2>/dev/null; }; do sleep 15; done
          sleep 1; if [ -f "$OUT/DONE" ]; then cat "$OUT/DONE"; exit 0; fi; cat "$OUT/FAILED" 2>/dev/null || echo "FAILED: the worker stopped: $(tail -1 "$LOG")"; exit 1 ;;
  *) echo "unknown option $1"; exit 2 ;; esac; done
K="${SLICE%/*}"; N="${SLICE#*/}"
[[ "$SLICE" =~ ^[0-9]+/[0-9]+$ ]] && [ "$K" -lt "$N" ] && [ ${#SHA} = 64 ] || { echo "usage: --slice K/N (K from 0) --pine-sha SHA256"; exit 2; }
BRANCH="${BRANCH:-claude/determined-lovelace-erktyz-shard-gate-$K}"
if [ "$FG" = 0 ]; then
  if [ -f "$OUT/pid" ] && kill -0 "$(cat "$OUT/pid")" 2>/dev/null; then echo "already running, pid $(cat "$OUT/pid")"; exit 0; fi
  rm -f "$OUT/DONE" "$OUT/FAILED"
  A=(--fg --slice "$SLICE" --pine-sha "$SHA" --nq "$NQ" --branch "$BRANCH"); [ "$PUSH" = 0 ] && A+=(--no-push); [ -n "$TESTN" ] && A+=(--test "$TESTN")
  setsid nohup bash "$0" "${A[@]}" >> "$LOG" 2>&1 < /dev/null & echo $! > "$OUT/pid"; echo "started, pid $(cat "$OUT/pid"), log $LOG"; exit 0
fi
fail() { echo "FAILED slice $SLICE: $*" | tee "$OUT/FAILED"; exit 1; }
lg() { echo "$(date -u +%T) $*"; }
[ "$(sha256sum apex/APEX_ULTIMATE.pine | awk '{print $1}')" = "$SHA" ] || fail "this checkout's .pine is $(sha256sum apex/APEX_ULTIMATE.pine | cut -c1-12), not ${SHA:0:12}"
bash "$HERE/bootstrap.sh" --for gate || fail "bootstrap: $(tail -1 "$LOG")"
[ -d "$ROOT/.apexvenv-node" ] && export PATH="$ROOT/.apexvenv-node/node_modules/node-linux-x64/bin:$PATH"
export PY="${APEX_VENV:-$ROOT/.apexvenv}/bin/python -I"; source "$HERE/gate_lib.sh"
export -f one sha args; export P5 VP DATA P MSD DSD
gate_build || fail "build of the copies"
list > "$OUT/list.txt" && [ -s "$OUT/list.txt" ] || fail "no run list"
# the last NQ runs first (the chain makes those now), then every ES run; both from the end, dealt out in turn
{ grep NQ60 "$OUT/list.txt" | tail -n "$NQ" | tac; } | awk -v k="$K" -v n="$N" '(NR-1)%n==k' > "$OUT/nq.txt"
{ grep -v NQ60 "$OUT/list.txt" | tac; } | awk -v k="$K" -v n="$N" '(NR-1)%n==k' > "$OUT/es.txt"
[ "$NQ" = 0 ] && : > "$OUT/nq.txt"
[ "$K" = 0 ] && echo "$MSD unmod NQ60 250" >> "$OUT/nq.txt"          # one run the chain has made too: a cross-machine check
if [ -n "$TESTN" ]; then export GATE_TEST_BARS="$TESTN"; echo "$MSD unmod NQ60 0" > "$OUT/nq.txt"; : > "$OUT/es.txt"; fi
W="$OUT/branch"; TR="$(git log -1 --format=%B | grep -E '^(Co-Authored-By|Claude-Session):' || true)"
if [ ! -e "$W/.git" ]; then
  git worktree prune; git worktree add -q --detach --no-checkout "$W" HEAD || fail "worktree"
  if [ "$PUSH" = 1 ] && git fetch -q --depth 1 origin "$BRANCH" 2>/dev/null; then git -C "$W" checkout -q -f --detach FETCH_HEAD || fail "checkout of $BRANCH"
  else git -C "$W" symbolic-ref HEAD "refs/heads/_shard_gate_$K"; git -C "$W" rm -rq --cached . 2>/dev/null; fi
fi
mkdir -p "$W/gate"
push_one() { # under a lock
  git -C "$W" add gate && { git -C "$W" diff --cached --quiet || git -C "$W" commit -q -m "gate pre-run slice $SLICE: $1"$'\n\n'"$TR"; } || return 1
  [ "$PUSH" = 1 ] || return 0
  local i; for i in 1 2 3 4 5; do git -C "$W" push -q origin "HEAD:refs/heads/$BRANCH" && return 0; sleep $((i * 10)); done; return 1; }
job() { # GB dir variant dataset skip
  local gb=$1 i f; shift; f="$W/gate/$(basename "$1")__${2}_${3}_s$4"
  [ -f "$f.meta.json" ] && return 0
  for i in $(seq 1 180); do [ "$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)" -ge "$gb" ] && break; sleep 20; done
  for i in 1 2; do one "$@" < /dev/null; [ -f "$1/runs/${2}_${3}_s$4.key" ] && break; done
  $PY "$HERE/gate_import.py" pack --dir "$1" --variant "$2" --dataset "$3" --skip "$4" --out "$f" || { lg "NOT MADE $*"; return 1; }
  ( flock 9; push_one "$2 $3 $4" ) 9> "$OUT/lock" || { lg "NOT PUSHED $*"; return 1; }
  rm -f "$1/runs/${2}_${3}_s$4.json"; lg "sent $2 $3 $4, $(du -k "$f.json.xz" | cut -f1) KB"; }
export -f job push_one lg; export W OUT HERE SLICE TR PUSH BRANCH
BAD=0; NGB=7; [ -n "$TESTN" ] && NGB=2
xargs -r -a "$OUT/nq.txt" -L 1 -P 2 bash -c 'job '"$NGB"' "$@"' _ || BAD=1
xargs -r -a "$OUT/es.txt" -L 1 -P 1 bash -c 'job 11 "$@"' _ || BAD=1
( flock 9; push_one "last push" ) 9> "$OUT/lock" || BAD=1
n=$(cat "$OUT/nq.txt" "$OUT/es.txt" | wc -l); m=$(ls "$W/gate/"*.meta.json 2>/dev/null | wc -l)
[ $BAD = 0 ] && [ "$m" -ge "$n" ] || fail "$m of $n runs sent"
echo "DONE slice $SLICE: $m of $n runs on $BRANCH, $(du -sm "$W/gate" | cut -f1) MB" | tee "$OUT/DONE"
