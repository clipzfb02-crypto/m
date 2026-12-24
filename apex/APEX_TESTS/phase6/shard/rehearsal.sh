#!/usr/bin/env bash
# rehearsal.sh: a fresh helper machine rehearses the Phase 6 run on synthetic data (VALIDATION_PLAN DEV-84, DEV-98, DEV-99).
#
#   bash apex/APEX_TESTS/phase6/shard/rehearsal.sh --branch NAME     start detached, return at once
#   bash apex/APEX_TESTS/phase6/shard/rehearsal.sh --wait            block until DONE or FAILED, print that one line
# Steps: bootstrap.sh --for run, the data-use audit, the full dry plan, VP-C1/pine-parse through the runner, the tests, one dry
# single run, the same as three dry shards, merge_proof.py with every planted fault, the DEV-98 controls. No statistic on real
# data: every run has --dry-run. The same start command again resumes: finished steps are kept, a run goes on with its own --resume.
# Sends one file, phase6_rehearsal/RESULT.md, to --branch. Everything else stays in $REHEARSAL_OUT (default ~/rehearsal).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"; cd "$ROOT"; SELF="$HERE/$(basename "${BASH_SOURCE[0]}")"
OUT="${REHEARSAL_OUT:-$HOME/rehearsal}"; mkdir -p "$OUT"
P6=apex/APEX_TESTS/phase6; PINE=apex/APEX_ULTIMATE.pine; SUITE=$P6/runner/suite.json; SC="S01 S02 S48b"; N=3; CAP=135
BRANCH=""; FG=0; STEP=""; ARGS=("$@")
while [ $# -gt 0 ]; do case "$1" in
  --branch) BRANCH="${2:-}"; shift; shift ;; --fg) FG=1; shift ;; --step) STEP="${2:-}"; shift; shift ;;
  --wait) until [ -f "$OUT/DONE" ] || [ -f "$OUT/FAILED" ] || ! { [ -f "$OUT/pid" ] && kill -0 "$(cat "$OUT/pid")" 2>/dev/null; }; do sleep 15; done
          sleep 1; if [ -f "$OUT/DONE" ]; then cat "$OUT/DONE"; exit 0; fi; cat "$OUT/FAILED" 2>/dev/null || echo "FAILED: the rehearsal stopped (container restart?)"; exit 1 ;;
  *) echo "unknown option $1"; exit 2 ;; esac; done
SHA="$(git rev-parse HEAD)"; W="$OUT/${SHA:0:12}"; mkdir -p "$W/steps"
[ -d "$ROOT/.apexvenv-node" ] && export PATH="$ROOT/.apexvenv-node/node_modules/node-linux-x64/bin:$PATH"
PY="$ROOT/.apexvenv/bin/python"
dry() { "$@"; [ $? = 4 ]; }                                      # p6_run.py ends every finished dry run with 4 (EXIT_DRY), never with 0; row() then reads the tasks
say() { printf '%s\n' "$*" > "$W/steps/$STEP.line"; }            # the step's one line in the result file

# ------------------------------------------------------------------------------------------------------------- steps
s_bootstrap() { bash "$HERE/bootstrap.sh" --for run; local rc=$?; say "$(tail -1 "$W/$STEP.log" | cut -c1-160)"; return $rc; }
s_audit() { "$PY" -I $P6/data_touch_audit.py check > "$W/audit.out" 2>&1; local rc=$?; say "exits $rc $(grep -E '^(OK|FAIL)' "$W/audit.out" | tail -1 | cut -c1-200)"; return $rc; }
s_plan() { "$PY" -I "$HERE/plan.py" --dry-run --pine $PINE --machines 20 --out "$W/plan20.json" > "$W/plan20.txt" || return 1
  say "whole suite, 20 machines, dry plan $(awk 'NR==1{print substr($2,1,12)}' "$W/plan20.txt"), $("$PY" -I -c 'import json,sys; print(sum(m["processes"] for m in json.load(open(sys.argv[1]))["machines"]))' "$W/plan20.json") processes"; }
s_parse() { dry "$PY" -I $P6/runner/p6_run.py --pine $PINE --dry-run --only VP-C1 --jobs 2 --out "$W/parse" --runid parse --resume || return 1
  row "$W/parse/runner/parse" VP-C1/pine-parse; }
s_tests() { local bad=0 all="" t n; for t in $P6/shard/tests/test_*.py $P6/runner/tests/test_*.py $P6/parity/tests/test_*.py; do
    "$PY" -W ignore -I "$t" > "$W/test.out" 2>&1; local rc=$?; cat "$W/test.out"
    n="$(grep -oE '^Ran [0-9]+' "$W/test.out" | tail -1 | cut -c5-)"; { [ $rc = 0 ] && [ "${n:-0}" -gt 0 ] && all+="$(basename "$t" .py) ${n}, "; } || { bad=1; all+="**$(basename "$t" .py) FAILED** (rc $rc), "; }
  done; say "${all%, }"; return $bad; }
s_single() { local i; for i in 1 2 3; do dry "$PY" -I $P6/runner/p6_run.py --pine $PINE --dry-run --out "$W/one" --runid single --resume || return 1
    row "$W/one/runner/single" "" && return 0; done; return 1; }
s_shard() { local k="$1"; "$PY" -I "$HERE/plan.py" --dry-run --pine $PINE --machines $N --out "$W/plan.json" > "$W/plan.txt" || return 1
  mkdir -p "$W/w$k"; rm -f "$W/w$k/DONE" "$W/w$k/FAILED"
  SHARD_OUT="$W/w$k" SHARD_RUNS="$W/s$k" bash "$HERE/worker.sh" --shard "$k/$N" --pine-sha "$(sha256sum $PINE | cut -c1-64)" --plan-sha "$(awk 'NR==1{print $2}' "$W/plan.txt")" --branch "rehearsal-local-$k" --dry-run --no-push --fg 2>&1 | tee -a "$W/w$k/worker.log"
  local rc=${PIPESTATUS[0]}; say "$(cat "$W/w$k/DONE" "$W/w$k/FAILED" 2>/dev/null | head -1 | cut -c1-200)"; return "$rc"; }
s_shard0() { s_shard 0; }; s_shard1() { s_shard 1; }; s_shard2() { s_shard 2; }
s_proof() { local id k d=(); id="$("$PY" -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["runid"])' "$W/plan.json")"; for ((k = 0; k < N; k++)); do d+=("$W/s$k/runner/$id"); done
  "$PY" -I "$HERE/tests/merge_proof.py" --plan "$W/plan.json" --pine $PINE --single "$W/one/runner/single" --shards "${d[@]}" --work "$W/mw" > "$W/proof.out" 2>&1; local rc=$?; cat "$W/proof.out"
  local g; g="$(grep -cE '^refused +(no gate record|a gate record of another build|a gate record that says FAILED):' "$W/proof.out")"; [ "$g" = 3 ] || rc=1
  say "$(grep '^PROOF' "$W/proof.out" || echo 'no verdict'): $(grep -c '^IDENTICAL' "$W/proof.out") files identical, $(grep -c '^DIFFERENT' "$W/proof.out") different; $(grep -c '^refused' "$W/proof.out") planted faults refused, $(grep -c '^NOT REFUSED' "$W/proof.out") not; of the three DEV-99 gate controls $g refused"; return $rc; }
s_dev98() { "$PY" -W ignore -I $P6/parity/both_controls.py --results "$W/one/runner/single/stress_results" --manifest apex/validation/stress/out/manifest.json --id S02_flatline_synth --out "$W/dev98.json" > "$W/dev98.out" 2>&1; local rc=$?; cat "$W/dev98.out"
  say "$(tail -1 "$W/dev98.out" | cut -c1-120): $(grep -c '^FAIL, as it must' "$W/dev98.out") planted faults FAIL, $(grep -c '^NOT CAUGHT' "$W/dev98.out") not caught; S02 $(grep '^unmodified' "$W/dev98.out" | cut -c13-200)"; return $rc; }
row() { # run folder, task id or "" for all: the step's line; rc 1 when a task ended in ERROR or the named one has no PASS
  "$PY" -I - "$1" "$2" > "$W/steps/$STEP.line" <<'P'
import collections, json, sys
t = json.load(open(sys.argv[1] + "/RESULTS.json", encoding="utf-8"))["tests"]
if sys.argv[2]:
    r = next(x for x in t if x["id"] == sys.argv[2])
    print(f"{r['id']}: {r['status']}; {' '.join((r.get('reason') or '').replace('|', '/').split())[:160]}")
    sys.exit(r["status"] != "PASS")
c, bad = collections.Counter(x["status"] for x in t), [x["id"] for x in t if x["status"] == "ERROR"]
print(f"{len(t)} tasks: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())) + "; FAIL: " + (", ".join(x["id"] for x in t if x["status"] == "FAIL")[:400] or "none") + "; ERROR: " + (", ".join(bad)[:300] or "none"))
sys.exit(bool(bad))
P
}
full() { git checkout -q -- $SUITE; }
bounded() { full && python3 -I - $SUITE $SC <<'P'
import json, sys
p, keep = sys.argv[1], sys.argv[2:]
s = json.load(open(p, encoding="utf-8"))


def drop(x):
    i = str(x.get("id", "")) if isinstance(x, dict) else ""
    return i == "VP-C1/pine-parse" or (i.startswith("VP-C3/SYN/") and "counter" not in i) or (i.startswith("V-") and str(x.get("tag", "")).startswith("v_") and i not in ("V-ALERTS", "V-LEARN"))


def walk(o):
    if isinstance(o, dict):
        if "synthetic_stress" in o:
            assert set(keep) <= set(o["synthetic_stress"]), "a scenario of the bound is not in the suite"
            o["synthetic_stress"] = keep
        for v in o.values():
            walk(v)
    elif isinstance(o, list):
        o[:] = [x for x in o if not drop(x)]
        for v in o:
            walk(v)


walk(s)
json.dump(s, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
P
}
if [ -n "$STEP" ]; then declare -F "s_$STEP" > /dev/null || { echo "no step $STEP"; exit 2; }; "s_$STEP"; exit $?; fi

# ------------------------------------------------------------------------------------------------------------- start
[[ "$BRANCH" =~ ^[A-Za-z0-9._/-]+$ ]] && [ "$BRANCH" != claude/determined-lovelace-erktyz ] || { echo "usage: --branch NAME (a branch of its own for the result file)"; exit 2; }
if [ "$FG" = 0 ]; then
  if [ -f "$OUT/pid" ] && kill -0 "$(cat "$OUT/pid")" 2>/dev/null; then echo "already running, pid $(cat "$OUT/pid")"; exit 0; fi
  rm -f "$OUT/DONE" "$OUT/FAILED"
  setsid nohup bash "$SELF" --fg "${ARGS[@]}" >> "$OUT/rehearsal.log" 2>&1 < /dev/null & echo $! > "$OUT/pid"; echo "started, pid $(cat "$OUT/pid"), log $OUT/rehearsal.log"; exit 0
fi
die() { echo "FAILED rehearsal ${SHA:0:12}: $*" | tee "$OUT/FAILED"; exit 1; }
full || die "the suite cannot be read from git"                     # a stopped run can leave the bounded suite behind
[ -z "$(git status --porcelain --untracked-files=no)" ] || die "this checkout has changed files"
git var GIT_COMMITTER_IDENT > /dev/null 2>&1 || die "git has no identity here, the result could not be committed"
trap full EXIT

# the branch: absent, or holding only a result file of this script
B="$OUT/branch-$(basename "$BRANCH")"; TR="$(git log -1 --format=%B | grep -E '^(Co-Authored-By|Claude-Session):' || true)"
LS="$(git ls-remote origin "refs/heads/$BRANCH")" || die "origin cannot be read"
if [ -n "$LS" ]; then git fetch -q --depth 1 origin "refs/heads/$BRANCH" || die "fetch of $BRANCH"
  [ "$(git ls-tree --name-only FETCH_HEAD)" = phase6_rehearsal ] || die "$BRANCH holds something else; it was not touched"; fi
if [ ! -e "$B/.git" ]; then
  git worktree prune; git worktree add -q --detach --no-checkout "$B" HEAD || die "worktree"
  if [ -n "$LS" ]; then git -C "$B" checkout -q -f --detach FETCH_HEAD || die "checkout of $BRANCH"
  else git -C "$B" symbolic-ref HEAD "refs/heads/_rehearsal_$$"; git -C "$B" rm -rq --cached . 2>/dev/null; fi
fi

ORDER="bootstrap audit plan parse tests single shard0 shard1 shard2 proof dev98"
what() { case "$1" in bootstrap) echo "bootstrap.sh --for run" ;; audit) echo "data_touch_audit.py check" ;; plan) echo "plan.py --dry-run" ;; parse) echo "VP-C1 through the runner" ;;
  tests) echo "shard, runner and parity tests" ;; single) echo "dry single run, bounded" ;; shard*) echo "dry shard ${1#shard}/$N, bounded" ;; proof) echo "merge_proof.py" ;; dev98) echo "both_controls.py on S02" ;; esac; }
result() { # state
  mkdir -p "$B/phase6_rehearsal"
  { echo "# Phase 6 rehearsal: $1"; echo
    echo "- Commit \`$SHA\`, .pine sha256 \`$(sha256sum $PINE | cut -c1-64)\`"
    echo "- Machine: $(nproc) cores, $(awk '/MemTotal/{printf "%.1f", $2/1048576}' /proc/meminfo) GB. Written $(date -u +%FT%TZ)"
    echo "- Synthetic data only. No result here is a Phase 6 result."; echo
    echo "| Step | rc | Minutes | Result |"; echo "|---|---|---|---|"
    for s in $ORDER; do if [ -f "$W/steps/$s.rc" ]; then read -r rc min < "$W/steps/$s.rc"; echo "| $(what "$s") | $rc | $min | $(head -1 "$W/steps/$s.line" 2>/dev/null | tr '|' '/') |"; else echo "| $(what "$s") | - | - | not run |"; fi; done
    echo; echo "**What the bound leaves out of the single run and the shards:** every stress scenario but $SC; the variants V-FAST, V-H5, V-H20,"
    echo "V-H120, V-MAXOBJ and V-EVENTS; the BTC pair of DEV-92 (the NQ pair is in); VP-C1/pine-parse (run once, alone, above). As in every dry run,"
    echo "tests on real data are printed and not run. The DEV-98 control with the old build c48b7274 is not here: it needs that build's runs."
    echo "Minutes are those of the last attempt; a step after a restart goes on where it was. rc 124 or 137 is a time limit."
  } > "$B/phase6_rehearsal/RESULT.md"
  git -C "$B" add -A phase6_rehearsal && { git -C "$B" diff --cached --quiet || git -C "$B" commit -q -m "Phase 6 rehearsal ${SHA:0:12}: $1"$'\n\n'"$TR"; } || return 1
  local i; for i in 1 2 3 4; do git -C "$B" push -q origin "HEAD:refs/heads/$BRANCH" && return 0; sleep $((i * 5)); done; return 1; }
result RUNNING || die "push of $BRANCH"                              # found out now, not after two hours

T0=$(date +%s)
step() { # name, limit in minutes, steps it needs
  local s="$1" lim="$2" x left t rc; shift 2
  [ -f "$W/steps/$s.rc" ] && [ "$(cut -d' ' -f1 "$W/steps/$s.rc")" = 0 ] && return 0
  rm -f "$W/steps/$s.rc" "$W/steps/$s.line"
  for x in "$@"; do [ "$(cut -d' ' -f1 "$W/steps/$x.rc" 2>/dev/null)" = 0 ] || { echo "not run: $x has no rc 0" > "$W/steps/$s.line"; echo "- -" > "$W/steps/$s.rc"; return 1; }; done
  left=$((CAP - ($(date +%s) - T0) / 60)); [ $left -lt "$lim" ] && lim=$left
  [ "$lim" -gt 0 ] || { echo "not run: the $CAP minutes were used up" > "$W/steps/$s.line"; echo "- -" > "$W/steps/$s.rc"; return 1; }
  t=$(date +%s); timeout -k 60 "${lim}m" bash "$SELF" --step "$s" > "$W/$s.log" 2>&1; rc=$?
  [ -s "$W/steps/$s.line" ] || tail -1 "$W/$s.log" | cut -c1-200 > "$W/steps/$s.line"
  echo "$rc $(awk "BEGIN{printf \"%.1f\", ($(date +%s) - $t) / 60}")" > "$W/steps/$s.rc"; echo "$(date -u +%T) $s rc $rc"; return $rc; }

step bootstrap 45
step audit 5 bootstrap; step plan 5 bootstrap
step parse 60 bootstrap & J=$!; step tests 40 bootstrap; wait $J      # both read the whole suite; the bounded one comes after them
bounded || die "the bounded suite could not be made"
step single 60 bootstrap; for k in 0 1 2; do step shard$k 40 bootstrap; done
step proof 20 single shard0 shard1 shard2
full; step dev98 15 single
BAD=""; for s in $ORDER; do [ "$(cut -d' ' -f1 "$W/steps/$s.rc" 2>/dev/null)" = 0 ] || BAD+=" $s"; done
if [ -n "$BAD" ]; then result "FAILED:$BAD" || die "steps$BAD; push of $BRANCH failed too"; die "steps$BAD; see phase6_rehearsal/RESULT.md on $BRANCH"; fi
result DONE || die "every step has rc 0, but the push of $BRANCH failed"
echo "DONE rehearsal ${SHA:0:12}: ${ORDER// /, } all rc 0; phase6_rehearsal/RESULT.md on $BRANCH" | tee "$OUT/DONE"
