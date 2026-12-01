#!/usr/bin/env bash
# R10 red-team verification of E16_setups. Outputs and logs go to ../out/r10/ (git-ignored).
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python}
L=../out/r10; mkdir -p $L
nice -n 10 $PY r10_rerun.py ES_1h CL_15m RTY_5m NQL_1h CL_1h BTC_1h NQL_15m 2>&1 | grep -v Warning | tee $L/r10_rerun.log
nice -n 10 $PY r10_prefix_features.py 2>&1 | tee $L/r10_prefix_features.log
nice -n 10 $PY r10_headline.py 2>&1 | tee $L/r10_headline.log
nice -n 10 $PY r10_dsr_pbo.py 2>&1 | grep -v Warning | tee $L/r10_dsr_pbo.log
nice -n 10 $PY r10_retest.py 2>&1 | tee $L/r10_retest.log
nice -n 10 $PY r10_retest_variants.py 2>&1 | grep -v Warning | tee $L/r10_retest_variants.log
nice -n 10 $PY r10_misc.py 2>&1 | grep -v Warning | tee $L/r10_misc.log
