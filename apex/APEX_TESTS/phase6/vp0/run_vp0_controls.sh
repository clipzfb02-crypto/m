#!/bin/bash
# VP-0c and VP-0d harness controls (VALIDATION_PLAN §3.0). These test the harness, not APEX.
# Usage: bash apex/APEX_TESTS/phase6/vp0/run_vp0_controls.sh [PYTHON]
# Reports go to git-ignored out/ directories; summarize_vp0.py condenses them into vp0_summary.json.
set -u
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
PY="${1:-python3}"
PINE="$ROOT/apex/validation/pine"
STRESS="$ROOT/apex/validation/stress"
mkdir -p "$PINE/out/vp0c"

# VP-0c: built-in repaint controls with the live approximation, one run per dataset (12 assertions each).
vp0c() {  # name report-prefix timename tf symbol file [extra args...]
  local name=$1 pre=$2 tname=$3 tf=$4 sym=$5 file=$6 t0; shift 6
  t0=$(date -u +%s)
  echo "start $(date -u +%FT%TZ)" > "$PINE/out/vp0c/$tname.time"
  (cd "$PINE" && nice -n 5 node repaint_test.mjs --self-test --with-live --data "../data/$file" --tf "$tf" --symbol "$sym" "$@" \
      --out "out/vp0c/${pre}_$name.json" > "out/vp0c/${pre}_$name.log" 2>&1)
  local rc=$?
  echo "end $(date -u +%FT%TZ) rc=$rc wall_s=$(( $(date -u +%s) - t0 ))" >> "$PINE/out/vp0c/$tname.time"
}
vp0c BTC_1h selftest BTC_1h 60 BTC BTC_1h.csv.gz &
( vp0c NQ_1h selftest NQ_1h 60 NQ NQ_1h.csv.gz; vp0c GC_1h selftest GC_1h 60 GC GC_1h.csv.gz; vp0c ES_5m selftest ES_5m 5 ES ES_5m.csv.gz
  # supplementary (not pre-registered): ES 1h with real 5-minute sub-bar ticks, the T7 / VP-R4 tick path
  vp0c ES_1h_ticks5m supp_selftest supp_ES_1h_ticks5m 60 ES ES_1h.csv.gz --ticks-from ../data/ES_5m.csv.gz@5 ) &

# VP-0d: stress-suite self-test (13 planted defects; clean control must pass C1, C2, C4-C8).
# The suite data in out/ must be the generator's output; regenerate with `$PY -I make_stress.py` if absent.
(cd "$STRESS" && "$PY" -I selftest.py > "$STRESS/out/vp0d_selftest.log" 2>&1; echo "rc=$?" >> "$STRESS/out/vp0d_selftest.log")
wait
grep -H "RESULT:" "$PINE"/out/vp0c/*selftest_*.log
tail -n 2 "$STRESS/out/vp0d_selftest.log"
"$PY" -I "$ROOT/apex/APEX_TESTS/phase6/vp0/summarize_vp0.py"
