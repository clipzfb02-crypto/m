#!/bin/bash
# Full E6 pipeline (outputs in out/). Usage: bash run_all.sh
set -e
cd "$(dirname "$0")"
PY=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/venv_E6_sweep_lifecycle/bin/python
nice -n 10 $PY qc.py > out/qc_stdout.txt
nice -n 10 $PY build.py 1h 15m 5m > out/build_stdout.txt
nice -n 10 $PY analyze.py 1h 15m 5m > out/analyze_stdout.txt
nice -n 10 $PY unc.py 1h 15m 5m > out/unc_stdout.txt
nice -n 10 $PY expiry_hetero.py 1h 15m 5m > out/expiry_hetero_stdout.txt
nice -n 10 $PY expiry_tod.py 1h 15m 5m > out/expiry_tod_stdout.txt
nice -n 10 $PY summarize.py 1h 15m 5m > out/summary_stdout.txt
echo PIPELINE_DONE >> out/analyze_stdout.txt
