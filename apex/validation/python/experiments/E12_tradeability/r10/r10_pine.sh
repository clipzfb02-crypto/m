#!/bin/bash
# R10: checks of the M22 sketch. usage: bash r10/r10_pine.sh ORIGINAL_SKETCH.pine WORKDIR
#   ORIGINAL_SKETCH.pine = E12's version before the R10 revision (git show 30ee4d6:<path>), for the live-test comparison.
set -u
HERE=$(cd "$(dirname "$0")/.." && pwd); PINE=$(cd "$HERE/../../../pine" && pwd); DATA=$(cd "$HERE/../../../data" && pwd)
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
NEW=$HERE/m22_tradeability_sketch.pine; ORIG=$1; W=$2; mkdir -p "$W"
IN=$HERE/r10/r10_pinets_inputs.json
cd "$PINE"
echo "### static validator"; node validate.cjs "$NEW"
echo "### pynescript, whole file (the chunked pine_parse.sh splits at a column-0 'else' and reports a false FAIL)"
for f in "$ORIG" "$NEW"; do echo "$(basename "$f"): $(timeout 1700 "$SP/venv/bin/python" -I "$SP/tools/parse_one.py" "$f" 2>&1 | tail -1)"; done
echo "### PineTS run, NQ 5m (data lab), events from r10_pinets_inputs.json, debug plots appended"
node run_pinets.mjs --script "$NEW" --data "$DATA/NQ_5m.csv.gz" --tf 5 --symbol NQ --inputs "$IN" --append "$HERE/r10/r10_dbg_append.pine" --out "$W/nq5.json" 2>&1 | tail -4
echo "### parity with E12 Python (event windows, break flag, stop, cost)"
PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1 "$SP/venv_E12_tradeability/bin/python" "$HERE/r10/r10_pine_parity.py" "$W/nq5.json"
echo "### prefix repaint test"
node repaint_test.mjs --script "$NEW" --data "$DATA/NQ_5m.csv.gz" --tf 5 --symbol NQ --inputs "$IN" --mode prefix --out "$W/prefix.json" 2>&1 | tail -8
for v in revised original; do
  f=$NEW; [ $v = original ] && f=$ORIG
  echo "### live (intrabar) test, $v sketch, real 1m ticks"
  node repaint_test.mjs --script "$f" --data "$DATA/NQ_5m.csv.gz" --tf 5 --symbol NQ --inputs "$IN" --mode live --live-bars 12 \
    --ticks-from "$DATA/NQ_1m.csv.gz@1" --live-window 1500 --out "$W/live_$v.json" 2>&1 | tail -5
done
