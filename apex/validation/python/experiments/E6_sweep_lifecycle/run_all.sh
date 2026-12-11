#!/bin/bash
# Full E6 pipeline (outputs in out/). Usage: bash run_all.sh
set -e
cd "$(dirname "$0")"
mkdir -p out/r10
PY=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/venv_E6_sweep_lifecycle/bin/python
nice -n 10 $PY qc.py > out/qc_stdout.txt
nice -n 10 $PY build.py 1h 15m 5m > out/build_stdout.txt
nice -n 10 $PY analyze.py 1h 15m 5m > out/analyze_stdout.txt
nice -n 10 $PY unc.py 1h 15m 5m > out/unc_stdout.txt
nice -n 10 $PY expiry_hetero.py 1h 15m 5m > out/expiry_hetero_stdout.txt
nice -n 10 $PY expiry_tod.py 1h 15m 5m > out/expiry_tod_stdout.txt
nice -n 10 $PY summarize.py 1h 15m 5m > out/summary_stdout.txt
# report tables, A.8 flags, and the 2026-11-30 exploratory checks / verification (Part C: C0, C9-C11)
nice -n 10 $PY flags.py > out/flags.txt
nice -n 10 $PY report_tables.py | tee out/report_tables.txt > out/report_tables_stdout.txt
nice -n 10 $PY explore_K.py > out/explore_K_stdout.txt
nice -n 10 $PY explore_fail.py > out/explore_fail_stdout.txt
nice -n 10 $PY explore_Mmatched.py > out/explore_Mmatched_stdout.txt
nice -n 10 $PY verify_independent.py ES 1h > out/verify_ES_1h.txt
nice -n 10 $PY verify_independent.py ES 5m > out/verify_ES_5m.txt
nice -n 10 $PY verify_numbers.py > out/verify_numbers.txt
echo PIPELINE_DONE >> out/analyze_stdout.txt
# R10 red-team verification (2026-11-30): independent re-implementation, island (contract-interleaving) scan,
# re-derived statistics with stress tests. BTC 1h and NQL 5m independent runs take several minutes each.
nice -n 10 $PY -W ignore r10_islands.py > out/r10/islands_stdout.txt
nice -n 10 $PY -W ignore r10_stats.py > out/r10/stats_stdout.txt
nice -n 10 $PY -W ignore r10_stats2.py > out/r10/stats2_stdout.txt
# R10 (2026-12-04): the from-scratch build covers all 21 series (was 5 on 2026-11-30)
for a in "ES 1h" "NQ 1h" "YM 1h" "RTY 1h" "CL 1h" "NQL 1h" "BTC 1h" "NQL 15m" "ES 15m" "NQ 15m" "YM 15m" "RTY 15m" \
         "CL 15m" "NQL 5m" "ES 5m" "NQ 5m" "YM 5m" "RTY 5m" "CL 5m" "6E 5m" "6B 5m"; do
  nice -n 10 $PY -W ignore r10_independent.py $a > /dev/null; done
for a in "ES 1h" "CL 1h"; do nice -n 10 $PY -W ignore r10_samples.py $a > /dev/null; done
# R10 (2026-12-01): reach baseline S pooled vs side-specific (pre-registered) vs side x hour; own d50 / beta
nice -n 10 $PY -W ignore r10_sideS.py > out/r10/sideS.txt
# R10 (2026-12-03): DST duplicate-hour audit, independent re-check of the headline numbers from the frames / JSON
nice -n 10 $PY -W ignore r10_dst.py > /dev/null
nice -n 10 $PY -W ignore r10_recheck.py > /dev/null
# R10 (2026-12-03): placebo-draw (10 alternative draws) and sampling-phase (5 phases) sensitivity
nice -n 10 $PY -W ignore r10_seeds.py > /dev/null
nice -n 10 $PY -W ignore r10_phase.py > /dev/null
# R10 (2026-12-04): bootstrap-seed knife edges (30 seeds) and the failure hazard by bar for K = 3 / 6
nice -n 10 $PY -W ignore r10_knife.py 30 > /dev/null
nice -n 10 $PY -W ignore r10_hazard.py > /dev/null
# outputs before vs after the R10 fixes (only if the pre-fix copies exist):
#   pre_r10 = before the 2026-11-30 fixes (cumulative diff), pre_r10c = before the 2026-12-03 BTC DST fix
if [ -d out/pre_r10 ]; then nice -n 10 $PY -W ignore r10_diff.py pre_r10 diff.txt > /dev/null; fi
if [ -d out/pre_r10c ]; then nice -n 10 $PY -W ignore r10_diff.py pre_r10c diff_dst.txt > /dev/null; fi
echo R10_DONE >> out/analyze_stdout.txt
