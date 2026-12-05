#!/bin/bash
# E12 Part 2/3 jobs (one per price series). Run from this folder.
PY=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/venv_E12_tradeability/bin/python
cat <<JOBS | xargs -P 3 -L 1 bash -c 'nice -n 10 '"$PY"' e12_part23.py "$@" > out/p23_$(echo "$@" | tr " " "_").log 2>&1' _
NQL NQ 1m 1 --p3
NQL NQ 5m 1 --p3
NQL NQ 15m 1 --p3
NQL NQ 1h 1 --p3
C1M ES 1m 1
C1M ES 5m 1 --p3
C1M ES 15m 1 --p3
C1H ES 1h 1 --p3
C1M YM 1m 1
C1M YM 5m 1 --p3
C1M YM 15m 1 --p3
C1H YM 1h 1 --p3
C1M RTY 1m 1
C1M RTY 5m 1 --p3
C1M RTY 15m 1 --p3
C1H RTY 1h 1 --p3
C1M GC 1m 1
C1M GC 5m 1 --p3
C1M GC 15m 1 --p3
C1M GC 1h 1
C1M CL 1m 1
C1M CL 5m 1 --p3
C1M CL 15m 1 --p3
C1M CL 1h 1
MBT1M BTC 1m 1
MBT1M BTC 5m 1
MBT1M BTC 15m 1
BTC1H BTC 1h 1 --p3
C1M ES 5m 2 --p3
C1M ES 15m 2 --p3
C1H ES 1h 2 --p3
C1M YM 5m 2 --p3
C1M YM 15m 2 --p3
C1H YM 1h 2 --p3
C1M RTY 5m 2 --p3
C1M RTY 15m 2 --p3
C1H RTY 1h 2 --p3
JOBS
# R10 (2026-12-03): merge the registered-guard Part 2 tables into results/p2_all.csv, which e12_tables.py reads.
# This step was missing; the committed p2_all.csv is byte-identical to its output.
nice -n 10 $PY -c "import glob, pandas as pd; fs = sorted(f for f in glob.glob('results/p2/*.csv') if not f.endswith('_g2.csv')); pd.concat([pd.read_csv(f) for f in fs], ignore_index=True).to_csv('results/p2_all.csv', index=False, float_format='%.5g')"
echo ALL_DONE
