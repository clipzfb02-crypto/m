# Phase 6 rehearsal: FAILED: proof

- Commit `557efda16059730ed485c26fb5b8ab3b16af496b`, .pine sha256 `3d5718de30d63adc8c2f60c1c791d1a7a207db53ee0e8b45e25f5730293a0252`
- Machine: 4 cores, 15.7 GB. Written 2026-12-23T03:42:39Z
- Synthetic data only. No result here is a Phase 6 result.

| Step | rc | Minutes | Result |
|---|---|---|---|
| bootstrap.sh --for run | 0 | 2.6 | [bootstrap 02:51:50] ready (run): /home/user/m/.apexvenv/bin/python |
| data_touch_audit.py check | 0 | 0.2 | exits 0  |
| plan.py --dry-run | 0 | 0.0 | whole suite, 20 machines, dry plan 0c64b4ab5d4d, 583 processes |
| VP-C1 through the runner | 0 | 0.0 | VP-C1/pine-parse: PASS; 1217 chunks; 0 FAIL |
| shard, runner and parity tests | 0 | 5.6 | test_shard 13, test_guard_resume 42, test_runner 33, test_verify 21, test_parity 32, test_parity_both 9, test_parity_r14 12, test_parity_r15 10, test_parity_titles 37, test_probe2 18 |
| dry single run, bounded | 0 | 0.6 | 549 tasks: DONE 78, DRY RUN 203, FAIL 10, NOT RUN 219, PASS 39; FAIL: VP-0a/gated-build, VP-0a/missing-timeframes, RT60/stress-C1-C5/P, RT60/stress-C1-C5/R, S4.1-RUNS/default/P/C1-C5, S4.1-RUNS/default/R/C1-C5, VP-R3/dry/P-pair-check, VP-R3/dry/R-pair-check, plugin/check_apex/apex, plugin/check_apex/apex_py; ERROR: none |
| dry shard 0/3, bounded | 0 | 7.7 | DONE shard 0/3: 1 MB on rehearsal-local-0 |
| dry shard 1/3, bounded | 0 | 4.5 | DONE shard 1/3: 1 MB on rehearsal-local-1 |
| dry shard 2/3, bounded | 0 | 2.6 | DONE shard 2/3: 1 MB on rehearsal-local-2 |
| merge_proof.py | 1 | 0.9 | PROOF FAILED (2): 67 files identical, 2 different; 14 planted faults refused, 0 not; of the three DEV-99 gate controls 3 refused |
| both_controls.py on S02 | 0 | 1.4 | CONTROLS OK: 7 planted faults FAIL, 0 not caught; S02 164 PASS, 0 FAIL, 0 NOT RUN, 41 NOT EXERCISED, 1 NOT APPLICABLE, 16 OUT OF SCOPE, 141 PASS with R-72 and R-15, 4 PASS with R-15; FAIL []; 1130 lines listed |

**What the bound leaves out of the single run and the shards:** every stress scenario but S01 S02 S48b; the variants V-FAST, V-H5, V-H20,
V-H120, V-MAXOBJ and V-EVENTS; the BTC pair of DEV-92 (the NQ pair is in); VP-C1/pine-parse (run once, alone, above). As in every dry run,
tests on real data are printed and not run. The DEV-98 control with the old build c48b7274 is not here: it needs that build's runs.
Minutes are those of the last attempt; a step after a restart goes on where it was. rc 124 or 137 is a time limit.
