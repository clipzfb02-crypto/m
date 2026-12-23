# Phase 6 rehearsal: DONE

- Commit `0c80a39e52667abd145a3aef89475d4952c7d2e0`, .pine sha256 `3d5718de30d63adc8c2f60c1c791d1a7a207db53ee0e8b45e25f5730293a0252`
- Machine: 4 cores, 15.7 GB. Written 2026-12-23T07:31:19Z
- Synthetic data only. No result here is a Phase 6 result.

| Step | rc | Minutes | Result |
|---|---|---|---|
| bootstrap.sh --for run | 0 | 0.1 | [bootstrap 06:44:42] ready (run): /home/user/m/.apexvenv/bin/python |
| data_touch_audit.py check | 0 | 0.1 | exits 0  |
| plan.py --dry-run | 0 | 0.0 | whole suite, 20 machines, dry plan 20603dbe26f3, 678 processes |
| VP-C1 through the runner | 0 | 16.1 | VP-C1/pine-parse: PASS; 1217 chunks; 0 FAIL |
| shard, runner and parity tests | 0 | 5.0 | test_shard 13, test_guard_resume 42, test_runner 34, test_verify 21, test_parity 34, test_parity_both 10, test_parity_r14 12, test_parity_r15 11, test_parity_titles 37, test_probe2 18 |
| dry single run, bounded | 0 | 12.8 | 549 tasks: DONE 78, DRY RUN 203, FAIL 10, NOT RUN 214, PASS 44; FAIL: VP-0a/gated-build, VP-0a/missing-timeframes, RT60/stress-C1-C5/P, RT60/stress-C1-C5/R, S4.1-RUNS/default/P/C1-C5, S4.1-RUNS/default/R/C1-C5, VP-R3/dry/P-pair-check, VP-R3/dry/R-pair-check, plugin/check_apex/apex, plugin/check_apex/apex_py; ERROR: none |
| dry shard 0/3, bounded | 0 | 7.9 | DONE shard 0/3: 1 MB on rehearsal-local-0 |
| dry shard 1/3, bounded | 0 | 4.3 | DONE shard 1/3: 1 MB on rehearsal-local-1 |
| dry shard 2/3, bounded | 0 | 2.9 | DONE shard 2/3: 1 MB on rehearsal-local-2 |
| merge_proof.py | 0 | 1.0 | PROOF OK: 69 files identical, 0 different; 14 planted faults refused, 0 not; of the three DEV-99 gate controls 3 refused |
| both_controls.py on S02 | 0 | 1.4 | CONTROLS OK: 7 planted faults FAIL, 0 not caught; S02 167 PASS, 0 FAIL, 0 NOT RUN, 40 NOT EXERCISED, 1 NOT APPLICABLE, 16 OUT OF SCOPE, 139 PASS with R-72 and R-15, 4 PASS with R-15; FAIL []; 1131 lines listed |

**What the bound leaves out of the single run and the shards:** every stress scenario but S01 S02 S48b; the variants V-FAST, V-H5, V-H20,
V-H120, V-MAXOBJ and V-EVENTS; the BTC pair of DEV-92 (the NQ pair is in); VP-C1/pine-parse (run once, alone, above). As in every dry run,
tests on real data are printed and not run. The DEV-98 control with the old build c48b7274 is not here: it needs that build's runs.
Minutes are those of the last attempt; a step after a restart goes on where it was. rc 124 or 137 is a time limit.
