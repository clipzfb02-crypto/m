#!/usr/bin/env bash
# rc_tests.sh: the S20b release-candidate harness dry run, OFFLINE_TOOLCHAIN §7.1 T2, T3, T4 / T6, T7, T9 and T10's per-bar part (BUILD_PLAN
# S20 "Full harness dry run"), on apex/APEX_ULTIMATE.pine. T1 is the step gate's G1, T4 / T6 on NQ 1h and GC 1h and T3
# on NQ 1h and GC 1h are its G5, T5 is its milestone, T10's ms/bar is behavioural/S20.sh B9's back-to-back S20a / RC runs and
# T8 is cited per step (RC_RESULTS.md). Run from the repository root:
#   RC_DIR=<scratch>/rc bash apex/APEX_TESTS/phase5/rc/rc_tests.sh [T2 T3 T46 T7 T9 T10]   (default: all six)
# A run whose script, tool, arguments and data (SHA-256) are unchanged is reused from $RC_DIR/runs. Every PineTS run
# is sequential (the machine runs the gate's ES 5m runs beside it; ES full runs are not used here). Summaries go to
# $RC_DIR/T*.txt and are read by rc_report.py. Pass criteria are OFFLINE_TOOLCHAIN §7.1's, applied by rc_report.py.
set -u
P5=apex/APEX_TESTS/phase5; VP=apex/validation/pine; DATA=apex/validation/data; PINE=apex/APEX_ULTIMATE.pine
SCR=${APEX_SCRATCH:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PY="$SCR/apexvenv/bin/python -I"
RC=${RC_DIR:-$SCR/rc}; mkdir -p "$RC/runs" "$RC/data"
STAGES=${*:-T2 T3 T46 T7 T9 T10}
sha() { sha256sum "$1" | awk '{print $1}'; }
log() { echo "[$(date -u +%H:%M:%S)] $*" | tee -a "$RC/progress.log"; }
# run NAME DATAFILE run_pinets-args...: cached plain run of the RC file with --drawings
run() {
  local name=$1 data=$2; shift 2
  local key a xsha=""; for a in "$@"; do [ -f "$a" ] && xsha="$xsha $(sha "$a")"; done   # an appended probe is keyed too
  key=$(printf '%s\n' "$(sha $PINE)" "$(sha $VP/run_pinets.mjs)" "$(sha $data)" "$*$xsha" | sha256sum | awk '{print $1}')
  if [ -f "$RC/runs/$name.json" ] && [ "$(cat "$RC/runs/$name.key" 2>/dev/null)" = "$key" ]; then log "run $name: reused"; return 0; fi
  rm -f "$RC/runs/$name.json" "$RC/runs/$name.key"   # a failed re-run must not leave the previous build's result
  NODE_OPTIONS=--max-old-space-size=6000 node $VP/run_pinets.mjs --script $PINE --data "$data" "$@" --drawings --quiet \
    --out "$RC/runs/$name.json" > "$RC/runs/$name.log" 2>&1
  local e=$?; [ $e -eq 0 ] && echo "$key" > "$RC/runs/$name.key"; log "run $name: exit $e"; return $e
}
# rt NAME ARGS...: cached repaint_test.mjs call (report JSON + text)
rt() {
  local name=$1; shift
  local key; key=$(printf '%s\n' "$(sha $PINE)" "$(sha $VP/repaint_test.mjs)" "$(sha $VP/run_pinets.mjs)" "$*" | sha256sum | awk '{print $1}')
  if [ -f "$RC/runs/$name.txt" ] && [ "$(cat "$RC/runs/$name.key" 2>/dev/null)" = "$key" ]; then log "rt $name: reused"; return 0; fi
  rm -f "$RC/runs/$name.json" "$RC/runs/$name.key" "$RC/runs/$name.txt" "$RC/runs/$name.exit"
  NODE_OPTIONS=--max-old-space-size=6000 node $VP/repaint_test.mjs "$@" --out "$RC/runs/$name.json" > "$RC/runs/$name.txt" 2>&1
  local e=$?; echo "$e" > "$RC/runs/$name.exit"; [ $e -le 1 ] && echo "$key" > "$RC/runs/$name.key"; log "rt $name: exit $e"; return 0
}
NQ=(--tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5)
GC=(--tf 60 --symbol GC --lower $DATA/GC_5m.csv.gz@5)
BTC=(--tf 60 --symbol BTC --lower $DATA/BTC_15m.csv.gz@15)
ES5=(--tf 5 --symbol ES)
log "rc_tests.sh on $PINE sha256 $(sha $PINE); stages: $STAGES"

for st in $STAGES; do case $st in
T2)  # smoke matrix: Operating Mode x Display on 4 datasets (3,000 bars each); Trading Style and Look on NQ 1h
  for ds in NQ60 ES5 BTC60 GC60; do
    case $ds in NQ60) f=NQ_1h; a=("${NQ[@]}") ;; ES5) f=ES_5m; a=("${ES5[@]}") ;; BTC60) f=BTC_1h; a=("${BTC[@]}") ;; GC60) f=GC_1h; a=("${GC[@]}") ;; esac
    for m in BALANCED FAST; do for v in Clean Detailed Debug; do
      run T2_${ds}_${m}_$v $DATA/$f.csv.gz "${a[@]}" --bars 3000 --inputs "{\"Operating Mode\":\"$m\",\"Display\":\"$v\"}"; done; done
  done
  for s in Scalping Swing Custom; do run T2_NQ60_style_$s $DATA/NQ_1h.csv.gz "${NQ[@]}" --bars 3000 --inputs "{\"Trading Style\":\"$s\"}"; done
  run T2_NQ60_classic $DATA/NQ_1h.csv.gz "${NQ[@]}" --bars 3000 --inputs '{"Look":"Classic DOL look"}' ;;
T3)  # controls on the two datasets the gate's G5 does not run
  rt T3_ES5 --self-test --with-live --data $DATA/ES_5m.csv.gz --tf 5 --symbol ES
  rt T3_BTC60 --self-test --with-live --data $DATA/BTC_1h.csv.gz --tf 60 --symbol BTC ;;
T46) # prefix no-repaint / reload dependence, default inputs, every plot and alert, 6 cuts over the last 500 bars, on the
     # first 8,000 bars of ES 5m and BTC 1h (repaint_test.mjs has no --bars: perturb.py --first-only writes the files)
  : > $RC/T46_files.txt
  for f in ES_5m BTC_1h; do $PY $P5/rc/perturb.py --src $DATA/$f.csv.gz --bars 8000 --first-only --out-dir $RC/data >> $RC/T46_files.txt 2>&1 || log "perturb.py --first-only $f failed"; done
  rt T46_ES5 --script $PINE --data $RC/data/ES_5m_first8000.csv.gz "${ES5[@]}" --mode prefix --alerts
  rt T46_BTC60 --script $PINE --data $RC/data/BTC_1h_first8000.csv.gz "${BTC[@]}" --mode prefix --alerts ;;
T7)  # live approximation (offline): synthetic ticks on NQ 1h; real 5m sub-bars on ES 1h
  rt T7_NQ60 --script $PINE --data $DATA/NQ_1h.csv.gz "${NQ[@]}" --bars 3000 --mode live --live-bars 24 --ticks 3 --live-window 1200 --alerts
  rt T7_ES60_ticks5 --script $PINE --data $DATA/ES_1h.csv.gz --tf 60 --symbol ES --lower $DATA/ES_5m.csv.gz@5 --mode live --live-bars 6 \
     --ticks-from $DATA/ES_5m.csv.gz@5 --live-window 1200 --alerts ;;
T9)  # perturbations
  $PY $P5/rc/perturb.py --src $DATA/NQ_1h.csv.gz --bars 3000 --out-dir $RC/data > $RC/T9_files.txt 2>&1 || log "perturb.py failed"
  run T9_volnan $RC/data/NQ_1h_volnan.csv.gz "${NQ[@]}"
  run T9_del $RC/data/NQ_1h_del.csv.gz "${NQ[@]}"
  run T9_roll $RC/data/NQ_1h_roll.csv.gz "${NQ[@]}"
  run T9_dst_spring_ES5 $DATA/ES_5m.csv.gz "${ES5[@]}" --bars 10500 --skip 6000
  run T9_dst_autumn_ES60 $DATA/ES_1h.csv.gz --tf 60 --symbol ES --lower $DATA/ES_5m.csv.gz@5 --bars 4200 --skip 1200
  run T9_ES1m $DATA/ES_1m.csv.gz --tf 1 --symbol ES --bars 3000
  run T9_ES1D $DATA/ES_1D.csv.gz --tf 1D --symbol ES
  run T9_bars300 $DATA/NQ_1h.csv.gz "${NQ[@]}" --bars 300 ;;
T10) # objects alive after every bar (t10_pools.pine), with the default inputs and with every drawing toggle on in Debug
  ON='{"Display":"Debug","Other-side target":true,"Forward path":true,"80% range cone":true,"Bias table":true,"Session levels":true,"HTF levels":true,"Structure labels":true,"Liquidity map (candidate pool)":true,"Imbalance boxes (FVG / OB / iFVG)":true,"Ghosts":true,"Order Blocks":true,"Breaker Blocks":true}'
  for ds in NQ60 ES5; do
    case $ds in NQ60) f=NQ_1h; a=("${NQ[@]}") ;; ES5) f=ES_5m; a=("${ES5[@]}" --bars 8000) ;; esac
    run T10_${ds}_default $DATA/$f.csv.gz "${a[@]}" --append $P5/rc/t10_pools.pine
    run T10_${ds}_allon $DATA/$f.csv.gz "${a[@]}" --append $P5/rc/t10_pools.pine --inputs "$ON"; done ;;
*) log "unknown stage $st" ;;
esac; done
log "rc_tests.sh done"
