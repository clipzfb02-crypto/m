#!/usr/bin/env bash
# step_gate.sh: the common Phase 5 step gate G1-G6 (apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md §1).
#
#   apex/APEX_TESTS/phase5/step_gate.sh <k> [--no-record] [--g5] [--no-g5] [--milestone] [--no-milestone] [--skip-g4]
#
#   <k>          step number (0-20, "S" prefix allowed)
#   --no-record  dry run: write out/S<k>_gate.md only (no STEP_LOG.md entry, no snapshot)
#   --g5/--no-g5 force G5 on/off (default: on when gate_steps.conf names G5 signal plots for the step)
#   --milestone  force the milestone gate (default: from gate_steps.conf; S9, S16, S20)
#   --no-milestone  skip the milestone gate (dry runs only; a recorded gate never skips a configured milestone)
#   --skip-g4    skip the PineTS smoke runs (dry runs only; a recorded gate never skips G4)
#
# Gates (each must pass; all run from the repository root):
#   G1 static   validate.cjs on apex/APEX_ULTIMATE.pine: 0 validator errors, 0 APX1/APX3 errors, 0 APX6/APX7,
#               0 unsuppressed APX2, every APX suppression with a written reason (gate_eval.mjs g1)
#   G2 syntax   dev-notes/tools/pine_parse.sh FILE snapshots/S<k-1>.pine, or the latest earlier one (diff mode; S0 diffs against
#               indicators/dol_engine.pine): 0 parse errors. The pynescript venv is $PYNE_VENV (default: the
#               session scratchpad's venv); when dev-notes/venv is absent the unchanged script runs from a scratch
#               copy whose ../venv links to $PYNE_VENV.
#   G3 lints    lint_selftest.sh (controls for both tools) then lint_apex.sh --step <k> (the step's blocking lints
#               must pass) and the Pine-reality checks reality_apex.mjs --step <k> --base <G2 baseline> (BUILD_PLAN §1:
#               plot budget, no global reassignment in functions, history calls, collection caps, drawing x;
#               RC-PLOT/RC-GLOB always block, the other three block on the step's new or changed lines)
#   G4 smoke    run_pinets.mjs on NQ 1h (full), ES 5m (--bars 8000) and BTC 1h (--bars 8000); gate_eval.mjs g4
#               (in parallel; env G4_JOBS=1 runs them one at a time, logged: added at S12 for memory)
#               with the step's core plots and warm-up from gate_steps.conf. From S6 the 1h runs get the R7
#               intrabars (ARCH §16.1) as --lower NQ_5m@5 / BTC_15m@15 (G5: NQ_5m@5 / GC_5m@5); without them the
#               30m request is a missing timeframe, which gate_eval g4 fails
#   G5 prefix   repaint_test.mjs --self-test --with-live (12/12 controls, OFFLINE_TOOLCHAIN T3) on NQ 1h and GC 1h,
#               then --mode prefix --alerts (6 cuts over the last 500 bars) on both; IDENTICAL required
#   milestone   repaint_test.mjs --mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within 2H
#               on NQ 1h and ES 5m (S9, S16, S20). When gate_steps.conf gives the milestone classes (fields 7-9,
#               from S9; ARCH §20.2 R-31), repaint_test runs once per dataset on all of them with --tail 1000
#               --min-agree 0.98 and gate_eval.mjs ms decides: strict plots need the tail and bars_to_converge <= 2H,
#               tail-only (history-dependent) plots the tail only, reported plots never gate.
#               R-67 mode (when the config line has field 11, the skips; from S9 as ruled: ARCH §20.2 R-67, R-68;
#               VALIDATION_PLAN DEV-50, DEV-52): t5/mk_controls.py builds the unmodified copy, the planted
#               controls of field 13 and their twins in $T5_MS_DIR (default $SCR/t5_ms_S<k>); run_pinets.mjs runs each
#               on the full NQ 1h and ES 5m files (the datasets of the manifest) from bar 0 and from every skip, with
#               the probe of field 12 appended ($T5_JOBS runs at a time, default 3, each with a V8 heap of $T5_HEAP_MB MB,
#               default 11000: the S20b probe's whole-ES 5m runs exceed 8 GB; a run whose script, probe, tool,
#               arguments and data files (SHA-256) are unchanged is reused); then t5/t5_eval.py milestone (python -I, $T5_PY, default the
#               apexvenv) runs the control stage first (every control FAILS and is exercised, every twin PASSES) and
#               then reads the unmodified copy's verdict: attributed targets (field 7), tail-only plots (8), seed-law
#               plots (10), 2H (6). Output: out/S<k>_ms.txt, out/S<k>_t5.txt, out/S<k>_t5.json
#               Field 14 (optional, from S20b; ARCH §20.2 R-151): a hook patch (t5/t5_hooks.py). When set, it writes a
#               scratch copy of the file with the T5 probe hooks ($T5_MS_DIR/hooked.pine) and mk_controls.py builds the
#               unmodified copy and the controls from that copy; the shipped file holds no hooks.
#   B           behavioural/S<k>.sh when it exists (the step card's behavioural acceptance)
#   G6 record   on PASS: copy the file to snapshots/S<k>.pine and append the gate log (with SHA-256 of the script,
#               the gate tools and the data) to STEP_LOG.md; on FAIL: append the log marked FAILED (rollback rule).
#               The commit is made by the step writer with an explicit pathspec (printed at the end).
# Exit 0 = every gate passed.
set -u
cd "$(dirname "$0")/../../.." || exit 2
ROOT=$(pwd)
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; PINE=apex/APEX_ULTIMATE.pine; DATA=apex/validation/data; VP=apex/validation/pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PYNE_VENV=${PYNE_VENV:-$SCR/venv}

[ $# -ge 1 ] || { sed -n '2,12p' "$0"; exit 2; }
K="${1#S}"; shift
case "$K" in ''|*[!0-9]*) echo "step must be a number" >&2; exit 2 ;; esac
RECORD=1; G5F=""; MSF=""; SKIPG4=0
while [ $# -gt 0 ]; do case "$1" in
  --no-record) RECORD=0 ;; --g5) G5F=1 ;; --no-g5) G5F=0 ;; --milestone) MSF=1 ;; --no-milestone) MSF=0 ;; --skip-g4) SKIPG4=1 ;;
  *) echo "unknown option $1" >&2; exit 2 ;; esac; shift; done
[ "$RECORD" = 1 ] && [ "$SKIPG4" = 1 ] && { echo "--skip-g4 is only allowed with --no-record" >&2; exit 2; }
[ "$RECORD" = 1 ] && [ "$MSF" = 0 ] && { echo "--no-milestone is only allowed with --no-record" >&2; exit 2; }
# GATE_CONF: another config file, for testing step_gate.sh itself (dry runs only)
CONFF=${GATE_CONF:-$P5/gate_steps.conf}
[ "$RECORD" = 1 ] && [ "$CONFF" != "$P5/gate_steps.conf" ] && { echo "GATE_CONF is only allowed with --no-record" >&2; exit 2; }
[ -f "$PINE" ] || { echo "missing $PINE" >&2; exit 2; }
mkdir -p "$OUT" "$P5/snapshots"

# ---- step configuration (largest step <= K in gate_steps.conf; of several lines for that step, the last) ----
CONF=$(awk -F'|' -v k="$K" '/^S[0-9]+\|/ { s = substr($1, 2) + 0; if (s <= k && s >= best) { best = s; line = $0 } } BEGIN { best = -1 } END { print line }' "$CONFF")
[ -n "$CONF" ] || { echo "no gate_steps.conf line for step <= $K" >&2; exit 2; }
IFS='|' read -r C_STEP C_CORE C_WARM C_G5 C_MS C_2H C_MSS C_MST C_MSR C_SEED C_SKIPS C_PROBE C_CTRL C_HOOK <<< "$CONF"
G5ON=$([ -n "$C_G5" ] && echo 1 || echo 0); [ -n "$G5F" ] && G5ON=$G5F
MSON=${C_MS:-0}; [ -n "$MSF" ] && MSON=$MSF
# the previous step's snapshot; from S16 the latest earlier one (R-106 removed S13-S15, so S16's baseline is S12)
if [ "$K" -eq 0 ]; then BASE=indicators/dol_engine.pine
else BASE=$P5/snapshots/S$((K - 1)).pine; j=$((K - 1))
  while [ ! -f "$BASE" ] && [ "$j" -gt 0 ]; do j=$((j - 1)); BASE=$P5/snapshots/S$j.pine; done; fi
[ -f "$BASE" ] || { echo "missing G2 baseline $BASE (the previous step's snapshot)" >&2; exit 2; }

LOG=$OUT/S${K}_gate.md; : > "$LOG"
say() { printf '%s\n' "$*" | tee -a "$LOG"; }
block() { printf '```\n' >> "$LOG"; cat "$1" >> "$LOG"; printf '```\n' >> "$LOG"; cat "$1"; }
declare -A RES
sha() { sha256sum "$1" | awk '{print $1}'; }

say "## S${K} gate · $(date -u +%Y-%m-%dT%H:%M:%SZ)"
say ""
say "- file: \`$PINE\` sha256 \`$(sha $PINE)\` ($(wc -l < $PINE) lines); G2 baseline \`$BASE\` sha256 \`$(sha $BASE)\`"
say "- git HEAD \`$(git rev-parse --short HEAD)\`; config line ($CONFF): \`$CONF\`"
say "- tools: node $(node --version), PineTS $(node -e "console.log(require('./$VP/node_modules/pinets/package.json').version)" 2>/dev/null || echo '?'), validator $(node -e "console.log(require('./$VP/node_modules/pinescript-v6-validator/package.json').version)" 2>/dev/null || echo '?')"
for f in $P5/step_gate.sh $P5/lint_apex.sh $P5/lint_selftest.sh $P5/reality_apex.mjs $P5/gate_eval.mjs $P5/compare_runs.mjs $VP/validate.cjs $VP/run_pinets.mjs $VP/repaint_test.mjs dev-notes/tools/pine_parse.sh $P5/t5/t5_eval.py $P5/t5/mk_controls.py $P5/t5/t5_hooks.py; do
  say "  - \`$f\` sha256 \`$(sha $f)\`"; done
say ""

# ---- G1 static ----
say "### G1 static"
node $VP/validate.cjs --json $OUT/S${K}_validate.json --quiet $PINE > $OUT/S${K}_g1_raw.txt 2>&1
node $P5/gate_eval.mjs g1 $OUT/S${K}_validate.json $PINE > $OUT/S${K}_g1.txt 2>&1; RES[G1]=$([ $? -eq 0 ] && echo PASS || echo FAIL)
block $OUT/S${K}_g1.txt

# ---- G2 syntax ----
say "### G2 syntax (pynescript, changed chunks vs \`$BASE\`)"
if [ -x dev-notes/venv/bin/python ]; then PARSE=dev-notes/tools/pine_parse.sh
else
  W="$SCR/phase5_parse"; mkdir -p "$W/tools" && cp dev-notes/tools/pine_parse.sh dev-notes/tools/split.py dev-notes/tools/parse_one.py "$W/tools/" && ln -sfn "$PYNE_VENV" "$W/venv"
  PARSE="$W/tools/pine_parse.sh"
fi
if [ -x "$PYNE_VENV/bin/python" ] || [ -x dev-notes/venv/bin/python ]; then
  bash "$PARSE" $PINE $BASE > $OUT/S${K}_g2.txt 2>&1
  if grep -q '^SUMMARY:' $OUT/S${K}_g2.txt && ! grep -q '^FAIL' $OUT/S${K}_g2.txt; then RES[G2]=PASS; else RES[G2]=FAIL; fi
else echo "pynescript venv not found at $PYNE_VENV (set PYNE_VENV)" > $OUT/S${K}_g2.txt; RES[G2]=FAIL; fi
echo "G2: ${RES[G2]}" >> $OUT/S${K}_g2.txt
block $OUT/S${K}_g2.txt

# ---- G3 APEX lints ----
say "### G3 APEX lints (ARCH §7.3; schedule for S${K}) and Pine-reality checks (BUILD_PLAN §1)"
{ bash $P5/lint_selftest.sh; s1=$?; bash $P5/lint_apex.sh --step $K --max-show 8 $PINE; s2=$?
  node $P5/reality_apex.mjs --step $K --base $BASE --max-show 8 $PINE; s3=$?
  echo "G3: $([ $s1 -eq 0 ] && [ $s2 -eq 0 ] && [ $s3 -eq 0 ] && echo PASS || echo FAIL)"; } > $OUT/S${K}_g3.txt 2>&1
RES[G3]=$(tail -1 $OUT/S${K}_g3.txt | awk '{print $2}')
block $OUT/S${K}_g3.txt

# ---- G4 smoke ----
say "### G4 smoke (PineTS)"
# R7 intrabars (S6 on): the lower series each 1h run is served for request.security_lower_tf
LW_NQ=(); LW_BTC=(); LW_GC=()
if [ "$K" -ge 6 ]; then LW_NQ=(--lower $DATA/NQ_5m.csv.gz@5); LW_BTC=(--lower $DATA/BTC_15m.csv.gz@15); LW_GC=(--lower $DATA/GC_5m.csv.gz@5); fi
if [ "$SKIPG4" = 1 ]; then say "SKIPPED (--skip-g4, dry run)"; RES[G4]=SKIPPED
else
  # G4_JOBS=1 runs the three smoke runs one after another (added at S12: PineTS keeps every series' history, about
  # 0.5 MB per bar, and three parallel runs were killed by the kernel when other work shared the machine). The default
  # (3, in parallel) is unchanged; the choice is written to the log, because PineTS ms/bar depends on it.
  G4J=${G4_JOBS:-3}; say "- G4 runs: $([ "$G4J" = 1 ] && echo "one at a time (G4_JOBS=1)" || echo "three in parallel")"
  g4run() { node $VP/run_pinets.mjs --script $PINE "$@"; }
  if [ "$G4J" = 1 ]; then
    g4run --data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session "${LW_NQ[@]}" --out $OUT/S${K}_NQ60.json > $OUT/S${K}_NQ60.log 2>&1; e1=$?
    g4run --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000 --out $OUT/S${K}_ES5.json > $OUT/S${K}_ES5.log 2>&1; e2=$?
    g4run --data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 "${LW_BTC[@]}" --out $OUT/S${K}_BTC60.json > $OUT/S${K}_BTC60.log 2>&1; e3=$?
  else
  node $VP/run_pinets.mjs --script $PINE --data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session "${LW_NQ[@]}" --out $OUT/S${K}_NQ60.json > $OUT/S${K}_NQ60.log 2>&1 & p1=$!
  node $VP/run_pinets.mjs --script $PINE --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES --bars 8000 --out $OUT/S${K}_ES5.json > $OUT/S${K}_ES5.log 2>&1 & p2=$!
  node $VP/run_pinets.mjs --script $PINE --data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 "${LW_BTC[@]}" --out $OUT/S${K}_BTC60.json > $OUT/S${K}_BTC60.log 2>&1 & p3=$!
  wait $p1; e1=$?; wait $p2; e2=$?; wait $p3; e3=$?
  fi
  : > $OUT/S${K}_g4.txt; g4=PASS
  for pair in "NQ60:$e1" "ES5:$e2" "BTC60:$e3"; do
    n=${pair%%:*}; e=${pair##*:}
    { echo "[$n] run_pinets exit $e"; head -3 $OUT/S${K}_$n.log | sed 's/^/  | /'; } >> $OUT/S${K}_g4.txt
    if [ "$e" -ne 0 ]; then echo "  FAIL  runtime/transpile error (see out/S${K}_$n.log)" >> $OUT/S${K}_g4.txt; g4=FAIL; continue; fi
    node $P5/gate_eval.mjs g4 $OUT/S${K}_$n.json --core "$C_CORE" --warmup "${C_WARM:-0}" --name $n >> $OUT/S${K}_g4.txt 2>&1 || g4=FAIL
  done
  echo "G4: $g4" >> $OUT/S${K}_g4.txt; RES[G4]=$g4
  block $OUT/S${K}_g4.txt
fi

# ---- G5 prefix ----
say "### G5 prefix (no-repaint)"
if [ "$G5ON" = 1 ]; then
  SIG=(); [ -n "$C_G5" ] && [ "$C_G5" != all ] && SIG=(--signals "$C_G5")
  : > $OUT/S${K}_g5.txt; g5=PASS
  for ds in "NQ_1h.csv.gz:60:NQ:NQ60" "GC_1h.csv.gz:60:GC:GC60"; do
    IFS=: read -r f tf sym tag <<< "$ds"
    node $VP/repaint_test.mjs --self-test --with-live --data $DATA/$f --tf $tf --symbol $sym > $OUT/S${K}_selftest_$tag.txt 2>&1; e=$?
    ok=$(grep -c '^  control: OK' $OUT/S${K}_selftest_$tag.txt); bad=$(grep -c '^  control: FAIL' $OUT/S${K}_selftest_$tag.txt)
    echo "[$tag] self-test --with-live: exit $e, controls OK $ok, FAIL $bad (need 12/12)" >> $OUT/S${K}_g5.txt
    { [ $e -eq 0 ] && [ "$ok" -eq 12 ] && [ "$bad" -eq 0 ]; } || g5=FAIL
    LW=(); [ "$tag" = NQ60 ] && LW=("${LW_NQ[@]}"); [ "$tag" = GC60 ] && LW=("${LW_GC[@]}")
    node $VP/repaint_test.mjs --script $PINE --data $DATA/$f --tf $tf --symbol $sym "${LW[@]}" --mode prefix --alerts "${SIG[@]}" --out $OUT/S${K}_prefix_$tag.json > $OUT/S${K}_prefix_$tag.txt 2>&1; e=$?
    echo "[$tag] prefix (6 cuts over the last 500 bars, --alerts${LW:+, ${LW[*]}}${SIG:+, signals: $C_G5}): exit $e" >> $OUT/S${K}_g5.txt
    sed 's/^/  | /' $OUT/S${K}_prefix_$tag.txt | tail -12 >> $OUT/S${K}_g5.txt
    [ $e -eq 0 ] || g5=FAIL
  done
  echo "G5: $g5" >> $OUT/S${K}_g5.txt; RES[G5]=$g5; block $OUT/S${K}_g5.txt
else say "not required for S${K} (step card; gate_steps.conf names no G5 signals)"; RES[G5]=N/A; fi

# ---- milestone ----
if [ "$MSON" = 1 ] && [ -n "${C_SKIPS:-}" ]; then
  # R-67 mode: probe-appended runs of the unmodified copy and the planted controls, then t5_eval.py milestone
  say "### Milestone gate (start-point parity, OFFLINE_TOOLCHAIN T5; R-67 mode: ARCH §20.2 R-67, R-68, R-31)"
  T5PY=${T5_PY:-$SCR/apexvenv/bin/python}; T5J=${T5_JOBS:-3}; T5HEAP=${T5_HEAP_MB:-11000}; MSD=${T5_MS_DIR:-$SCR/t5_ms_S$K}
  MSO=$OUT/S${K}_ms.txt; : > $MSO; ms=PASS
  if [ -z "${C_2H:-}" ] || [ -z "${C_PROBE:-}" ] || [ ! -f "${C_PROBE:-/nonexistent}" ] || [ -z "${C_CTRL:-}" ] || [ -n "${C_MSR:-}" ] || [ ! -x "$T5PY" ]; then
    echo "R-67 mode needs 2H (field 6), the probe file (12), the controls (13), no reported class (9) and the venv python $T5PY" >> $MSO; ms=FAIL
  else
    echo "probe \`$C_PROBE\` sha256 \`$(sha $C_PROBE)\`; evaluator python $($T5PY --version 2>&1); work dir $MSD; $T5J runs at a time" >> $MSO
    echo "classes: attributed targets \"$C_MSS\"; tail-only \"${C_MST:-}\"; seed-law \"${C_SEED:-}\"; 2H = $C_2H; skips $C_SKIPS; controls $C_CTRL" >> $MSO
    mkdir -p "$MSD/runs"
    MSBASE=$PINE
    if [ -n "${C_HOOK:-}" ]; then
      # R-151: the T5 hooks are a test-time patch; the controls and the unmodified copy are built from the hooked copy
      echo "hook patch \`$C_HOOK\` sha256 \`$(sha $C_HOOK)\`" >> $MSO
      "$T5PY" -I "$C_HOOK" --base $PINE --out "$MSD/hooked.pine" >> $MSO 2>&1 && MSBASE="$MSD/hooked.pine" || ms=FAIL
    fi
    [ "$ms" = PASS ] && { "$T5PY" -I $P5/t5/mk_controls.py --base "$MSBASE" --out "$MSD" --controls "$C_CTRL" >> $MSO 2>&1 || ms=FAIL; }
  fi
  if [ "$ms" = PASS ]; then
    # one job per variant x dataset x {0, skips}: "variant dataset skip"
    JOBS=$("$T5PY" -I -c 'import json, sys
m = json.load(open(sys.argv[1]))
for v, c in sorted(m["variants"].items()):
    for ds in c["datasets"]:
        for s in [0] + [int(x) for x in sys.argv[2].split(",") if x.strip()]:
            print(v, ds, s, c["file"])' "$MSD/manifest.json" "$C_SKIPS")
    : > "$MSD/jobs.txt"; nrun=0; nreuse=0
    while read -r v ds s f; do
      case "$ds" in
        NQ60) DA=(--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session "${LW_NQ[@]}") ;;
        ES5)  DA=(--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES) ;;
        *) echo "unknown dataset $ds in the manifest" >> $MSO; ms=FAIL; continue ;;
      esac
      SK=(); [ "$s" -gt 0 ] && SK=(--skip $s)
      o="$MSD/runs/${v}_${ds}_s${s}"
      # the reuse key: script, probe, tool, arguments and the SHA-256 of every data file the run reads (--data and
      # --lower; STEP_LOG S9 fix-review residual 3, closed at S10)
      DSH=(); for a in "${DA[@]}"; do [ -f "${a%@*}" ] && DSH+=("$(sha "${a%@*}")"); done
      key=$(printf '%s\n' "$(sha $f)" "$(sha $C_PROBE)" "$(sha $VP/run_pinets.mjs)" "${DA[*]} ${SK[*]}" "${DSH[@]}" | sha256sum | awk '{print $1}')
      if [ -f "$o.json" ] && [ -f "$o.key" ] && [ "$(cat $o.key)" = "$key" ] && grep -q '^OK PineTS' "$o.log" 2>/dev/null; then nreuse=$((nreuse + 1)); continue; fi
      rm -f "$o.json" "$o.key"
      echo "NODE_OPTIONS=--max-old-space-size=$T5HEAP node $VP/run_pinets.mjs --script $f --append $C_PROBE ${DA[*]} ${SK[*]} --out $o.json > $o.log 2>&1 && echo $key > $o.key" >> "$MSD/jobs.txt"
      nrun=$((nrun + 1))
    done <<< "$JOBS"
    echo "runs: $nrun to run, $nreuse reused ($(printf '%s\n' "$JOBS" | wc -l) in all)" >> $MSO
    [ "$nrun" -gt 0 ] && xargs -P "$T5J" -I{} bash -c '{}' < "$MSD/jobs.txt"
    while read -r v ds s f; do
      o="$MSD/runs/${v}_${ds}_s${s}"
      if [ -f "$o.key" ] && grep -q '^OK PineTS' "$o.log" 2>/dev/null; then echo "  $(basename $o): $(grep '^OK PineTS' $o.log)" >> $MSO
      else echo "  $(basename $o): FAILED (see $o.log)" >> $MSO; ms=FAIL; fi
    done <<< "$JOBS"
  fi
  if [ "$ms" = PASS ]; then
    "$T5PY" -I $P5/t5/t5_eval.py milestone --manifest "$MSD/manifest.json" --runs "$MSD/runs" --data "NQ60=$DATA/NQ_1h.csv.gz,ES5=$DATA/ES_5m.csv.gz" \
      --skips "$C_SKIPS" --targets "$C_MSS" --seed "${C_SEED:-}" --tail-only "${C_MST:-}" --within $C_2H --json $OUT/S${K}_t5.json > $OUT/S${K}_t5.txt 2>&1; e=$?
    cat $OUT/S${K}_t5.txt >> $MSO
    [ $e -eq 0 ] || ms=FAIL
  fi
  echo "MILESTONE: $ms" >> $MSO; RES[MS]=$ms; block $MSO
elif [ "$MSON" = 1 ]; then
  say "### Milestone gate (start-point parity, OFFLINE_TOOLCHAIN T5)"
  [ -n "${C_2H:-}" ] || { say "gate_steps.conf has no 2H value for this milestone"; RES[MS]=FAIL; }
  if [ -n "${C_2H:-}" ]; then
    SIG=(); [ -n "$C_G5" ] && [ "$C_G5" != all ] && SIG=(--signals "$C_G5")
    : > $OUT/S${K}_ms.txt; ms=PASS
    for ds in "NQ_1h.csv.gz:60:NQ:NQ60" "ES_5m.csv.gz:5:ES:ES5"; do
      IFS=: read -r f tf sym tag <<< "$ds"
      LW=(); [ "$tag" = NQ60 ] && LW=("${LW_NQ[@]}")
      if [ -n "${C_MSS:-}" ]; then
        # classes from gate_steps.conf (R-31): one run on every named plot, tail rule in the harness, classes in gate_eval
        MSIG="$C_MSS"; [ -n "${C_MST:-}" ] && MSIG="$MSIG,$C_MST"; [ -n "${C_MSR:-}" ] && MSIG="$MSIG,$C_MSR"
        node $VP/repaint_test.mjs --script $PINE --data $DATA/$f --tf $tf --symbol $sym "${LW[@]}" --mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --signals "$MSIG" --out $OUT/S${K}_start_$tag.json > $OUT/S${K}_start_$tag.txt 2>&1; e=$?
        echo "[$tag] start --skips 250,1000 --tail 1000 --min-agree 0.98 (classes: strict \"$C_MSS\", tail-only \"${C_MST:-}\", reported \"${C_MSR:-}\"; 2H = $C_2H): exit $e" >> $OUT/S${K}_ms.txt
        sed 's/^/  | /' $OUT/S${K}_start_$tag.txt | tail -8 >> $OUT/S${K}_ms.txt
        [ $e -le 1 ] || ms=FAIL
        node $P5/gate_eval.mjs ms $OUT/S${K}_start_$tag.json --strict "$C_MSS" --tail-only "${C_MST:-}" --reported "${C_MSR:-}" --within $C_2H --min-agree 0.98 --name $tag >> $OUT/S${K}_ms.txt 2>&1 || ms=FAIL
      else
        node $VP/repaint_test.mjs --script $PINE --data $DATA/$f --tf $tf --symbol $sym "${LW[@]}" --mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within $C_2H "${SIG[@]}" --out $OUT/S${K}_start_$tag.json > $OUT/S${K}_start_$tag.txt 2>&1; e=$?
        echo "[$tag] start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within $C_2H: exit $e" >> $OUT/S${K}_ms.txt
        sed 's/^/  | /' $OUT/S${K}_start_$tag.txt | tail -8 >> $OUT/S${K}_ms.txt
        [ $e -eq 0 ] || ms=FAIL
      fi
    done
    echo "MILESTONE: $ms" >> $OUT/S${K}_ms.txt; RES[MS]=$ms; block $OUT/S${K}_ms.txt
  fi
fi

# ---- behavioural acceptance (step card) ----
if [ -f "$P5/behavioural/S${K}.sh" ]; then
  say "### Behavioural acceptance (\`$P5/behavioural/S${K}.sh\`, sha256 \`$(sha $P5/behavioural/S${K}.sh)\`)"
  bash "$P5/behavioural/S${K}.sh" > $OUT/S${K}_b.txt 2>&1; RES[B]=$([ $? -eq 0 ] && echo PASS || echo FAIL)
  echo "B: ${RES[B]}" >> $OUT/S${K}_b.txt; block $OUT/S${K}_b.txt
fi

# ---- data provenance ----
say "### Data"
DFILES="NQ_1h ES_5m BTC_1h GC_1h"; [ "$K" -ge 6 ] && DFILES="$DFILES NQ_5m BTC_15m GC_5m"
for f in $DFILES; do say "- \`$DATA/$f.csv.gz\` sha256 \`$(sha $DATA/$f.csv.gz)\`"; done

# ---- summary + G6 ----
ALL=PASS; SUMMARY=""
for g in G1 G2 G3 G4 G5 MS B; do [ -n "${RES[$g]+x}" ] || continue; SUMMARY="$SUMMARY $g=${RES[$g]}"
  case "${RES[$g]}" in PASS|N/A) ;; *) ALL=FAIL ;; esac; done
say "### Summary"
say "-$SUMMARY"
if [ "$ALL" = PASS ] && [ "$RECORD" = 1 ]; then
  cp $PINE $P5/snapshots/S${K}.pine
  say "- G6 record: snapshot \`$P5/snapshots/S${K}.pine\` sha256 \`$(sha $P5/snapshots/S${K}.pine)\`; log appended to \`$P5/STEP_LOG.md\`"
  say "- **S${K} GATE: PASS**"
elif [ "$RECORD" = 1 ]; then say "- **S${K} GATE: FAILED** (no snapshot written; rollback rule: record, fix, re-run; split at the card's split point after a second failure)"
else say "- S${K} gate (dry run, not recorded): $ALL"; fi
if [ "$RECORD" = 1 ]; then { echo; cat "$LOG"; } >> $P5/STEP_LOG.md; fi
[ "$ALL" = PASS ] && [ "$RECORD" = 1 ] && echo "commit with: git add -- $PINE $P5/snapshots/S${K}.pine $P5/STEP_LOG.md <the step's other $P5 files>"
[ "$ALL" = PASS ] && exit 0 || exit 1
