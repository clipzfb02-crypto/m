#!/bin/bash
# R10 verification of E8 (2026-12-03). Outputs: ../out/r10/ (git-ignored). PY defaults to the session apexvenv.
set -e
cd "$(dirname "$0")"
PY=${PY:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/apexvenv/bin/python}
O=../out/r10; mkdir -p $O
nice -n 10 $PY r10_nql_clock.py      > $O/nql_clock.txt 2>/dev/null   # NQL label convention (bar-close, ET with DST)
nice -n 10 $PY r10_rerun.py p3       > $O/rerun_p3.log 2>&1           # unchanged E8 Part 3 into out/r10/rerun_out
diff ../out/p3_drive.txt $O/rerun_out/p3_drive.txt > $O/rerun_p3_diff.txt && echo "p3_drive.txt identical" >> $O/rerun_p3_diff.txt
nice -n 10 $PY r10_indep_p1.py       > $O/indep_p1.log 2>&1           # independent Part 1 cell (NQL 15m H60)
nice -n 10 $PY r10_indep_p2.py       > $O/indep_p2.log 2>&1           # independent H2b, H2d, H2c
nice -n 10 $PY r10_indep_h3a.py      > $O/indep_h3a.log 2>&1          # independent H3a (+ near+far)
nice -n 10 $PY r10_p1b_weekclust.py  > $O/p1b_weekclust.log 2>&1      # P1b with week-cluster bootstrap
nice -n 10 $PY r10_p1a_mde.py        > /dev/null 2>&1                 # P1a power (MDE)
nice -n 10 $PY r10_rw_hetero.py      > $O/rw_hetero.log 2>&1          # heteroskedastic RW benchmark (C.5)
nice -n 10 $PY r10_ext_clock.py      2>/dev/null | grep -v Warn > $O/ext_clock.txt   # EXT holdout, full-day clock
nice -n 10 $PY r10_h2c_sunday.py     2>/dev/null | grep -v Warn > $O/h2c_sunday.txt  # DST-class fix for H2c Tokyo
echo done
