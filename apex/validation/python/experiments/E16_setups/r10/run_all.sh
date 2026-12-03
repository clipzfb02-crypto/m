#!/usr/bin/env bash
# R10 red-team verification of E16_setups. Outputs and logs go to ../out/r10/ (git-ignored).
# Pass 1 (2026-11-30): rerun .. misc. Pass 2 (2026-12-01): lastbar, resim, decisions, b7_coverage (and dsr_pbo extended).
# Pass 3 (2026-12-03): rand_all (M = 10 and M = 50), gc_coverage, context_robustness (needs rand_all and headline).
# About 10 minutes with numba on 4 cores. PY defaults to `python`; set PY to a venv with numpy, pandas, scipy, numba.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python}
L=../out/r10; mkdir -p $L
run() { local log=$1; shift; nice -n 10 $PY "$@" 2>&1 | grep -v Warning | tee $L/$log; }
run r10_rerun.log r10_rerun.py ES_1h CL_15m RTY_5m NQL_1h CL_1h BTC_1h NQL_15m
run r10_prefix_features.log r10_prefix_features.py
run r10_headline.log r10_headline.py
run r10_dsr_pbo.log r10_dsr_pbo.py
run r10_retest.log r10_retest.py
run r10_retest_variants.log r10_retest_variants.py
run r10_misc.log r10_misc.py
run r10_lastbar.log r10_lastbar.py
run r10_resim.log r10_resim.py
run r10_decisions.log r10_decisions.py
run r10_b7_coverage.log r10_b7_coverage.py
run r10_rand_all.log r10_rand_all.py
run r10_rand_all_m50.log r10_rand_all.py --M 50 --R 100 --seed 20261204 --tag _m50
run r10_gc_coverage.log r10_gc_coverage.py
run r10_context_robustness.log r10_context_robustness.py
