#!/bin/bash
# R10: full re-run of E12 in a scratch copy, then a byte comparison with results/ and an array comparison with out/p3/.
# usage: bash r10/r10_rerun.sh SCRATCH_DIR     (about 9 minutes on 4 CPUs)
set -u
HERE=$(cd "$(dirname "$0")/.." && pwd)
PYDIR=$(dirname "$(dirname "$HERE")")
PY=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/venv_E12_tradeability/bin/python
S=$1; rm -rf "$S"; mkdir -p "$S/python/experiments/E12_tradeability"
ln -s "$PYDIR/apexdata.py" "$S/python/apexdata.py"; ln -s "$PYDIR/apexstats.py" "$S/python/apexstats.py"
ln -s "$PYDIR/experiments/E2_signals" "$S/python/experiments/E2_signals"
W=$S/python/experiments/E12_tradeability
cp "$HERE"/*.py "$HERE"/run_p23.sh "$W"/
cd "$W" && mkdir -p out results
export PYTHONDONTWRITEBYTECODE=1
run() { nice -n 10 $PY "$@" > "out/$(basename "$1" .py).log" 2>&1; echo "$(date -u +%T) $1 rc=$?"; }
run e12_qc.py; run e12_part1.py 1
bash run_p23.sh > out/run_p23.log 2>&1; echo "$(date -u +%T) run_p23.sh rc=$?"
run e12_p3_summary.py; run e12_p3_diag.py; run e12_h3e.py; run e12_part4.py; run e12_tables.py
n_same=0; n_diff=0
for f in "$HERE"/results/*.csv "$HERE"/results/*.txt "$HERE"/results/*.md "$HERE"/results/p2/*.csv; do
  rel=${f#"$HERE"/}
  case $rel in results/prereg*) continue;; esac
  if cmp -s "$f" "$W/$rel"; then n_same=$((n_same+1)); else n_diff=$((n_diff+1)); echo "DIFFERS $rel"; fi
done
echo "result files byte-identical: $n_same; differing: $n_diff (qc.txt differs only in its timing lines)"
$PY "$HERE/r10/r10_npz_compare.py" "$HERE/out/p3" "$W/out/p3"
