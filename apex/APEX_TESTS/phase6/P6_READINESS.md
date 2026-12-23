# Phase 6 readiness (DOL only)

- **Date:** 2026-12-23. **Script checked:** `apex/APEX_ULTIMATE.pine`, sha256
  `3d5718de30d63adc8c2f60c1c791d1a7a207db53ee0e8b45e25f5730293a0252` (build with the R-162 a guard; its Phase 5 gate is running).
  Section 3 names the build of each check.
  A changed file needs a new dry run and a new shard plan.
- **State: tooling ready for one machine or many; the real run waits for section 4.** Nothing here is a Phase 6 result. No
  pre-registered statistic was computed on real data.

## 1. Commands

**Over several machines** (DEV-84). On the main machine, on the final commit:

```bash
bash apex/APEX_TESTS/phase6/shard/bootstrap.sh --for run          # tools and data, every hash checked
.apexvenv/bin/python -I apex/APEX_TESTS/phase6/shard/plan.py --pine apex/APEX_ULTIMATE.pine --machines 20 --out PLAN.json
# runs data_touch_audit.py check first and refuses the plan unless it exits 0 (DEV-96); prints PLANSHA and the time of each machine; then one helper per shard with the prompt in shard/WORKER_PROMPT.md B:
bash apex/APEX_TESTS/phase6/shard/worker.sh --shard K/20 --pine-sha SHA --plan-sha PLANSHA --real-run
# when every helper says DONE and the gate has passed on the same .pine:
.apexvenv/bin/python -I apex/APEX_TESTS/phase6/shard/merge.py join --plan PLAN.json --pine apex/APEX_ULTIMATE.pine \
  --out apex/APEX_TESTS/phase6/out --branches claude/determined-lovelace-erktyz-shard- --real-run
```

**Sealed run beside the gate (DEV-99).** The shards may run while the Phase 5 gate of the same `.pine` runs. Workers print only DONE or
FAILED, and nobody opens a shard's results. `merge.py gate --plan PLAN.json` says whether the gate record is there; `join` refuses
without it. If the gate fails or the script changes, the old branches stay unread (they cannot be deleted from here) and the new run
gets a new branch prefix, for example `...-shardb-`. The merge and the workers refuse a branch made for another `.pine` or plan.

| Machines | Slowest machine, expected | Merge |
|---|---|---|
| 1 | 79 h to 89 h | none |
| 10 | 10.0 h | 16 min |
| 15 | 6.8 h | 16 min |
| 20 | 5.3 h | 16 min |
| 24 | 4.6 h | 16 min |

These are estimates: tasks without a recorded time are counted as 60 s. Bootstrap comes on top. At 20 machines the slowest is shard 0
(283 processes, 43 without a recorded time). The floor is 4.1 h: the default and V-LEARN stress runs, which must stay on one
machine because X-LEARN compares them.

**On one machine:** `p6_run.py --pine apex/APEX_ULTIMATE.pine --out apex/APEX_TESTS/phase6/out --jobs 4`; after an interruption add
`--resume --runid ID`; for the rehearsal on synthetic data add `--dry-run`. The largest process declares 13.2 GB, so a machine must
be free.

## 2. Run order

0 header and frozen hash; 1 VP-0 pre-flight; 2 static gates; 3 repaint (VP-R1, R2, R4); 4 stress suite, both SUTs;
5 start-point pairs (P6-S1, AC-5), blind controls and record dumps; 6 assertions, parity, simulation, statistics, red-team table.
The simulation does not start unless every VP-0 row passed. Read stage 1 first: if a VP-0 row is not PASS, nothing after it counts.

## 3. What was checked

- **Merge proof on synthetic data, commit 5aa0a90:** 3 shards made by `worker.sh` in a fresh clone and merged against one single run:
  all 69 verdict files identical apart from times and run folders; 11 of 11 planted faults refused (missing shard, shard twice,
  another `.pine` here or there, another plan, another tool, damaged package, unfinished shard, changed result, stale key, FAIL turned
  into PASS). The suite was reduced to stress S01 and S48b, V-ALERTS and V-LEARN, without the DEV-92 BTC pair. Finished runs of an
  earlier commit were reused where key and file hash matched. An earlier attempt was refused by the merge: a shard did not send the
  synthetic series that the keys of its readers need. That is fixed, and `test_shard.py` checks it for every such file.
- **Parity, synthetic pairs only**, build `c48b7274`, SUT-R 3b2b848, comparison code of DEV-97:

  | Pair | PASS | PASS with R-15 | FAIL | NOT RUN | NOT EXERCISED | VP-R7 (PASS / NOT EXERCISED) | Alerts | Drawings |
  |---|---|---|---|---|---|---|---|---|
  | 900 bars, NQ | 299 | 4 | 0 | 0 | 47 | 39 / 10 | PASS under R-14 | PASS |
  | S48b | 310 | 4 | 0 | 0 | 36 | 42 / 7 | PASS under R-14 | PASS |
  | DEV-92 BTC | 328 | 5 | 0 | 0 | 17 | 42 / 7 | PASS | PASS |
  | DEV-92 NQ | 311 | 7 | 0 | 0 | 32 | 42 / 7 | PASS under R-14 | PASS |
  | S33, FX scale | 278 | 37 | 0 | 0 | 35 | 42 / 7 | PASS | PASS |
  | S37, EURUSD | 269 | 44 | 0 | 0 | 37 | 42 / 7 | PASS | PASS |

  Every pair also has 1 row NOT APPLICABLE and 16 OUT OF SCOPE. DEV-92 NQ is partly recorded on 32 bars up (88 members) and 28 down (57).
- **Both engine differences together (DEV-98)**, build `3d5718de`, SUT-R 9ee72f6: the flat markets S02 and X5 have 0 FAIL
  (S02: 163 PASS, 4 with R-15, 141 with R-72 and R-15; X5: 234, 31, 52), each with 1 row NOT RUN (`confirmed`, not exported by the
  rehearsal's hooked copy). All seven planted faults on S02 FAIL, and an eighth for the ATR condition.
- **Counter controls (DEV-93), build `c48b7274`:** `invHits` with "a swept level stays alive" 113,841 hits, unmodified 0; `rankViol`
  with "the prior rises with distance" 965, unmodified 0.
- **Bootstrap:** both modes from a fresh clone; every package, data and stress file has its pinned hash. The stress scenarios made
  from the public raw files alone are identical to the pinned 121 files.
- **Parity after R-163**, build `3d5718de`, SUT-R 46c1079: S36 311 PASS, 5 with R-15, 0 FAIL; S14 301, 17, 0 FAIL, VP-R7 25 PASS,
  0 FAIL, 24 NOT EXERCISED.
- **PineTS's comparison at the boundary:** two numbers exactly 1e-10 apart are different for the operators (`d == 0` false, `d > 0` true),
  9.9e-11 apart are equal. Read in the bundle that runs and seen in a PineTS run. Only the array functions use `<= 1e-10`.
- **Not tried:** a shard or the full bootstrap on a real helper machine, a merge proof on this commit (section 5 does both), and any shard on
  real data.

## 4. What blocks the real run

| # | Blocker | State |
|---|---|---|
| 1 | The script is not a gated build until the Phase 5 gate passes on it | **open for `3d5718de`**, gate running; `c48b7274` passed. The shards may run meanwhile (DEV-99), the merge waits |
| 2 | SUT-P against ARCH R-79, session trackers | settled (R-154: the script is right; SUT-R follows) |
| 3 | Name of a merged session level, one table of level names, zone wording | settled (R-155, R-156) |
| 4 | DEV-66's three blind controls | **controls written and wired (DEV-85), evaluation pending** in the real run. The author's disclosure: the permitted plan and ARCH text quotes the rule clauses and the existing PC-* controls |
| 5 | No `confirmed_plot` in `contracts/apex.json` | cleared (DEV-78) |
| 6 | C2's 1e12 bound on times and packed ids | cleared (DEV-79): bounds by type, no plot skipped |
| 7 | AC-8, tuple elements | met, 47 of 60 (R-152); the final gate confirms it |
| 8 | X-K4 against "80% range" | cleared (DEV-81) |
| 9 | Two APX5 notes need an explanation in `FAILURES.md` (DEV-5) | done; the notes are written |
| 10 | C2 clause of the start-point check against PineTS's rounded numbers | cleared (DEV-80): the clause follows the tool's own storage rule, no fitted tolerance |
| 11 | "q10H..q90H" meant two quantities | cleared (DEV-82) |
| 12 | Register entries for `format.mintick` and stored numbers | cleared (DEV-83: R-14, R-15) |
| 13 | Parity rows without a counterpart, the comparison rules | cleared (DEV-86 to DEV-95, DEV-97; R-157 to R-161) |
| 14 | SUT-R's cap on near levels | cleared (48e02c3). The effect on the BTC 1h history was not measured |
| 15 | SUT-R fixes of R-161 (a) and (b) | cleared (3b2b848); every synthetic pair was run again on it |
| 16 | Data-use audit | clean (exit 0); **to be repeated before the launch** on the final commit. A new file that reads real data needs its entry first |
| 17 | Division by an ATR of 0 on a flat market | cleared (R-162 a, build `3d5718de`) |
| 18 | Synthetic parity rehearsal over all stress pairs | **open**, the remaining cases run on `3d5718de` with the corrected SUT-R |
| 20 | S36: one level more in SUT-R; S14: `R1.H.fvT` on 935 bars | cleared (R-163 a and b, SUT-R 46c1079; script unchanged). Both pairs repeated on `3d5718de`: 0 FAIL |
| 21 | Rehearsal on a fresh helper machine (`shard/rehearsal.sh`) | **open**, script written, not yet run on a helper (section 5) |
| 22 | The opt-in layers (other-side target, path, cone) were never compared; V-MAXOBJ could only FAIL | rule and variants V-DRAW, V-DRAWC written (R-164, DEV-101); **open** until their synthetic runs are read |
| 23 | C1-C7 on every synthetic scenario and variant (`shard/long_case.sh VARIANT`, `LONG_SCEN=all`) | **open**, one variant per helper machine |
| 19 | `PLAN.json` | **to be made on the final commit** |

**Will read NOT RUN whatever the script does:** the R-120 precondition (EURUSD
pairs, DEV-65), RT-18 to RT-20. (The hourly stress scenarios have their lower timeframe since DEV-102 a.)

**Will read FAIL, named before the run (DEV-102 d):** S02 in C4 d; S05, S09, S10, S11, S14, S26, S43, S46, S49 and S50 in C5. `tools/explain_c4c5.py --results R --tag T` says whether
the cause is the named one; anything else is a finding.

**Will read NOT EXERCISED, so X-PAR reads INCOMPLETE and never a plain PASS:** `dqCode.price`, `dqCode.chart`, `dqCode.feed`, `unit`,
`r67DecOvf`. No offline pair can make them occur (ARCH R-161 c).

**Known limits:** on a market whose ATR is below 1e-7 the script under PineTS and the script on TradingView differ; RESULTS.md lists
each such target, state, alert and gate bit (DEV-98). At FX scale parity proves equality only up to PineTS's storage of the ATR, and TradingView's own number storage was
not tested (DEV-97). If K4 opens on an FX pair, the reach rows can FAIL by up to 2.2e-8, because K4 has no R-15 path. Every result on
D1-D7, D9 and D10 is design-in-sample (DATA_TOUCH §5 item 1), and RESULTS.md says so.

## 5. Rehearsal on a fresh helper machine

```bash
bash apex/APEX_TESTS/phase6/shard/rehearsal.sh --branch NAME      # returns at once; the same command resumes after a restart
bash apex/APEX_TESTS/phase6/shard/rehearsal.sh --wait             # prints one line, DONE or FAILED
```

- **Steps:** `bootstrap.sh --for run`, the data-use audit, the dry plan of the whole suite, `VP-C1/pine-parse` through the runner, the shard,
  runner and parity tests, one dry single run, the same as three dry shards, `merge_proof.py` with its 14 planted faults (three of them for
  the gate record, DEV-99), the DEV-98 controls on S02. Synthetic data only.
- **Expected time:** 1 h 20 min to 1 h 50 min on 4 cores and 15 GB. This is an estimate from the parts, not a measured run. A hard limit stops
  it after 135 minutes per start; the same command then goes on.
- **Result:** `phase6_rehearsal/RESULT.md` on the branch: rc, minutes and one line for each step, and what the bound leaves out.
- **The bound:** stress S01, S02 and S48b, the variants V-ALERTS and V-LEARN, the NQ pair of DEV-92. Left out: every other scenario and variant,
  the BTC pair of DEV-92, and the DEV-98 control that needs the old build `c48b7274`.
