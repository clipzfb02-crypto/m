#!/usr/bin/env bash
# worker.sh: one helper machine's shard of the real Phase 6 run (VALIDATION_PLAN DEV-84).
#
#   bash worker.sh --shard K/N --pine-sha SHA256 --plan-sha SHA256 --real-run [--branch NAME]    start detached, return at once
#   bash worker.sh --wait                                                                        block until DONE or FAILED
# Without --real-run it refuses: the shard computes the pre-registered statistics on real data. --dry-run is the rehearsal
# on synthetic data. The same start command again resumes: finished tasks, sim streams and live ticks are kept.
# Sealed (VALIDATION_PLAN DEV-99): the Phase 5 gate may still run on the same bytes. This script prints one line, DONE or FAILED
# with a technical cause (a task that could not run, never a verdict or a number of a test). The log and the results stay unread.
# Memory: the runner's own guard (p6_guard.py) admits a task only when its declared need fits. Sends one small package to its
# own branch; raw records and market data stay on this machine.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"; cd "$ROOT"
OUT="${SHARD_OUT:-$HOME/shard_run}"; LOG="$OUT/worker.log"; mkdir -p "$OUT"
SHARD=""; PINE=""; PLAN=""; REAL=0; DRY=0; BRANCH=""; PUSH=1; FG=0; ARGS=("$@")
while [ $# -gt 0 ]; do case "$1" in
  --shard) SHARD="$2"; shift 2 ;; --pine-sha) PINE="$2"; shift 2 ;; --plan-sha) PLAN="$2"; shift 2 ;; --branch) BRANCH="$2"; shift 2 ;;
  --real-run) REAL=1; shift ;; --dry-run) DRY=1; shift ;; --no-push) PUSH=0; shift ;; --fg) FG=1; shift ;;
  --wait) until [ -f "$OUT/DONE" ] || [ -f "$OUT/FAILED" ] || ! { [ -f "$OUT/pid" ] && kill -0 "$(cat "$OUT/pid")" 2>/dev/null; }; do sleep 15; done
          sleep 1; if [ -f "$OUT/DONE" ]; then cat "$OUT/DONE"; exit 0; fi; cat "$OUT/FAILED" 2>/dev/null || echo "FAILED: the worker stopped (container restart?)"; exit 1 ;;
  *) echo "unknown option $1"; exit 2 ;; esac; done
K="${SHARD%/*}"; N="${SHARD#*/}"
[[ "$SHARD" =~ ^[0-9]+/[0-9]+$ ]] && [ "$K" -lt "$N" ] && [ ${#PINE} = 64 ] && [ ${#PLAN} = 64 ] || { echo "usage: --shard K/N (K from 0) --pine-sha SHA256 --plan-sha SHA256 --real-run"; exit 2; }
[ $((REAL + DRY)) = 1 ] || { echo "refused: this shard computes statistics on real data; that needs --real-run (or --dry-run for the rehearsal)"; exit 2; }
BRANCH="${BRANCH:-claude/determined-lovelace-erktyz-shard-$K}"
if [ "$FG" = 0 ]; then
  if [ -f "$OUT/pid" ] && kill -0 "$(cat "$OUT/pid")" 2>/dev/null; then echo "already running, pid $(cat "$OUT/pid")"; exit 0; fi
  rm -f "$OUT/DONE" "$OUT/FAILED"
  setsid nohup bash "$0" --fg "${ARGS[@]}" >> "$LOG" 2>&1 < /dev/null & echo $! > "$OUT/pid"; echo "started, pid $(cat "$OUT/pid"), log $LOG"; exit 0
fi
fail() { echo "FAILED shard $SHARD: $*" | tee "$OUT/FAILED"; exit 1; }
[ "$(sha256sum apex/APEX_ULTIMATE.pine | awk '{print $1}')" = "$PINE" ] || fail "this checkout's .pine is not ${PINE:0:12}"
bash "$HERE/bootstrap.sh" --for run || fail "bootstrap: $(tail -1 "$LOG")"
[ -d "$ROOT/.apexvenv-node" ] && export PATH="$ROOT/.apexvenv-node/node_modules/node-linux-x64/bin:$PATH"
PY="${APEX_VENV:-$ROOT/.apexvenv}/bin/python"; MODE=(--real-run); D=(); [ $DRY = 1 ] && { MODE=(--dry-run); D=(--dry-run); }
"$PY" -I "$HERE/plan.py" --pine apex/APEX_ULTIMATE.pine --machines "$N" --out "$OUT/plan.json" "${D[@]}" > "$OUT/plan.txt" || fail "plan"
[ "$(awk 'NR==1{print $2}' "$OUT/plan.txt")" = "$PLAN" ] || fail "the plan made here is $(awk 'NR==1{print $2}' "$OUT/plan.txt" | cut -c1-12), not ${PLAN:0:12}"
# DEV-99: a branch that holds the package of another plan or .pine is neither built on nor written over; that run needs another --branch
mine() { [ $PUSH = 0 ] || "$PY" -I "$HERE/merge.py" branch --plan "$OUT/plan.json" --shard "$K" --branch "$BRANCH" || fail "branch $BRANCH holds another run's package or cannot be read; it was not touched"; }
mine
RUNS="${SHARD_RUNS:-apex/APEX_TESTS/phase6/out}"; ID="$("$PY" -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["runid"])' "$OUT/plan.json")"
rc=1; for try in 1 2 3; do                # a task that ended in ERROR is not stored, so --resume runs it again
  "$PY" -I apex/APEX_TESTS/phase6/runner/p6_run.py --pine apex/APEX_ULTIMATE.pine --out "$RUNS" --jobs "${SHARD_JOBS:-4}" ${SHARD_MEM:+--mem-limit-gb $SHARD_MEM} --shard "$K" --shard-plan "$OUT/plan.json" --resume "${MODE[@]}"; rc=$?
  [ $rc -le 1 ] || break; [ $rc = 0 ] && break; echo "try $try: unfinished tasks"
done
[ $rc -le 1 ] || fail "the runner ended with $rc"
NOTE=""; [ $rc = 1 ] && NOTE=", tasks that could not run: $(grep '^SHARD' "$LOG" | tail -1 | grep -oE '[0-9]+ unfinished( \([^)]*\))?' | cut -c1-200)"
"$PY" -I "$HERE/merge.py" pack --run "$RUNS/runner/$ID" --out "$OUT/pack" || fail "pack"
mine; W="$OUT/branch-${PLAN:0:12}-$(basename "$BRANCH")"; TR="$(git log -1 --format=%B | grep -E '^(Co-Authored-By|Claude-Session):' || true)"
if [ ! -e "$W/.git" ]; then
  git worktree prune; git worktree add -q --detach --no-checkout "$W" HEAD || fail "worktree"
  if [ $PUSH = 1 ] && git fetch -q --depth 1 origin "$BRANCH" 2>/dev/null; then git -C "$W" checkout -q -f --detach FETCH_HEAD || fail "checkout of $BRANCH"
  else git -C "$W" symbolic-ref HEAD "refs/heads/_shard_$K"; git -C "$W" rm -rq --cached . 2>/dev/null; fi
fi
rm -rf "$W/phase6_shard"; cp -r "$OUT/pack" "$W/phase6_shard"
git -C "$W" add -A phase6_shard && { git -C "$W" diff --cached --quiet || git -C "$W" commit -q -m "Phase 6 shard $SHARD: results"$'\n\n'"$TR"; } || fail "commit"
if [ $PUSH = 1 ]; then ok=0; for i in 1 2 3 4 5; do git -C "$W" push -q origin "HEAD:refs/heads/$BRANCH" && { ok=1; break; }; sleep $((i * 10)); done; [ $ok = 1 ] || fail "push of $BRANCH"; fi
MB="$(du -sm "$OUT/pack" | cut -f1) MB on $BRANCH"
[ -z "$NOTE" ] || fail "sent $MB$NOTE"
echo "DONE shard $SHARD: $MB" | tee "$OUT/DONE"
