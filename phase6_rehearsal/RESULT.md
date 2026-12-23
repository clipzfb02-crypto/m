# Phase 6 rehearsal: RUNNING

- Commit `8896d03763821406be15ab916fc31c032b4e3216`, .pine sha256 `3d5718de30d63adc8c2f60c1c791d1a7a207db53ee0e8b45e25f5730293a0252`
- Machine: 4 cores, 15.7 GB. Written 2026-12-23T03:43:32Z
- Synthetic data only. No result here is a Phase 6 result.

| Step | rc | Minutes | Result |
|---|---|---|---|
| bootstrap.sh --for run | - | - | not run |
| data_touch_audit.py check | - | - | not run |
| plan.py --dry-run | - | - | not run |
| VP-C1 through the runner | - | - | not run |
| shard, runner and parity tests | - | - | not run |
| dry single run, bounded | - | - | not run |
| dry shard 0/3, bounded | - | - | not run |
| dry shard 1/3, bounded | - | - | not run |
| dry shard 2/3, bounded | - | - | not run |
| merge_proof.py | - | - | not run |
| both_controls.py on S02 | - | - | not run |

**What the bound leaves out of the single run and the shards:** every stress scenario but S01 S02 S48b; the variants V-FAST, V-H5, V-H20,
V-H120, V-MAXOBJ and V-EVENTS; the BTC pair of DEV-92 (the NQ pair is in); VP-C1/pine-parse (run once, alone, above). As in every dry run,
tests on real data are printed and not run. The DEV-98 control with the old build c48b7274 is not here: it needs that build's runs.
Minutes are those of the last attempt; a step after a restart goes on where it was. rc 124 or 137 is a time limit.
