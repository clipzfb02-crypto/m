# Phase 6 runner (gap G1)

`p6_run.py` runs the whole DOL-only VALIDATION_PLAN suite against one `.pine` snapshot and writes one pass/fail
report. `suite.json` is the registry: it lists every VP family, its scope, the stage command templates, the inputs,
the pass rule and the AC mapping. The runner is plumbing. The pass rules are the VP's, copied from the tools that
already implement them (repaint_test.mjs, check_stress.py, start_point_check.py, lint_apex.sh, validate.cjs, selftest.py
and the plug-ins). None of those tools was changed, and no threshold was changed.

```
PY=/path/to/apexvenv/bin/python          # Python 3.11+ (stdlib only for the runner itself)
$PY -I apex/APEX_TESTS/phase6/runner/p6_run.py --pine apex/APEX_ULTIMATE.pine --out apex/APEX_TESTS/phase6/out
    [--dry-run] [--only VP-C1,VP-R1,...] [--jobs N] [--resume] [--runid NAME] [--suite FILE]
    [--mem-limit-gb N] [--mem-wait-min N] [--list | --plan]
$PY -I apex/APEX_TESTS/phase6/runner/tests/test_runner.py          # acceptance tests (no PineTS, no real data)
$PY -I apex/APEX_TESTS/phase6/runner/tests/test_guard_resume.py    # guard, resume, DEV-2, reports, plan (stub commands)
$PY -I apex/APEX_TESTS/phase6/runner/tests/test_verify.py          # the verifier's adversarial checks (stub commands)
```

Output goes to `<out>/runner/<UTC stamp>-<pine sha[:12]>-<dry|full>/`. `phase6/out/` is git-ignored. The run
directory holds:

- `RESULTS.json` and `RESULTS.md`;
- `logs/<task>.log`, with one log per command;
- `stress_results/`, `contracts/` and `manifests/`, which hold the per-run copies;
- `data/`, the last-N windows (`.csv.gz`);
- `hooked.pine` and `hooked.json`, the test-time copy with the T5 hooks (R-151);
- `cuts/`, `dev62/`, `repaint/`, `start/`, `xhold/`, `dumps/` and `sim/`, the inputs and reports of those tests;
- `REDTEAM_60.md` and `FAILURES.md`. A complete full run also publishes both to `phase6/`;
- `plugins/`;
- `cache.json`.

## Stages

| stage | what | source |
|---|---|---|
| 0 header | The VP `head -n 482` sha256 must match `suite.json` `vp.sha256`, or the run aborts with exit 3, writes `ABORT.txt` and writes no RESULTS. The header records the git SHA and any dirty recorded files, plus the SHA-256 of the .pine and of every harness file (suite `harness_files`, including the runner and suite.json). It also records the SHA-256 of every data file a command actually read, the node, PineTS and Python versions, and the packages. It then checks `missing_timeframes` / `unknown_tickers` across all report metas (DEV-62) and the gated build, i.e. the .pine sha256 in STEP_LOG.md (DEV-62). | VP §3.0, DEV-62 |
| 1 VP-0 | VP-0a covers prereg.sha256 (first token = the VP hash). VP-0b covers DATA_TOUCH.md. VP-0c runs the repaint self-test with `--with-live` on NQ 1h, GC 1h, ES 5m and BTC 1h; the pass rule is 12/12 checks. VP-0d runs selftest.py (13 DETECTED, the clean controls C1, C2 and C4-C8, the C8 trio and SELFTEST PASS) plus the DEV-36 R10 controls: leakD caught by C6 and C7, lastDep and rtCount by C6, evUnconf by C7b, cleanD clean, and devD not caught by C7 under devsig. VP-0e runs the math reference test plus every SUT-R `ref/tests/test_*.py`. | VP §3.0, DEV-36 |
| 2 static | VP-C1 covers validate.cjs (0 errors, 0 APX1/3/6/7), `pine_parse.sh` (call only) and `lint_apex.sh` with every lint blocking. VP-R5, VP-H1, VP-H4 and VP-H5 read the same lint log. AC-8 checks the budgets: 22 plot counts = 14 plots + 8 alertcondition (the runner checks 14 plot-family calls, 8 alertcondition and declared ≤ 64), probe ≤ 42, request.security ≤ 8 and tuple elements ≤ 60. The last two come from the lint log. | VP §3.1, §6.1 AC-8 |
| 3 repaint | VP-R1/R2 run prefix `--alerts` with the 6 DEV-2 cuts (see "The DEV-2 cut rule") on NQ 1h, ES 5m, GC 1h and the last 20,000 bars of BTC 1h (VP §1: SUT-P windows are at most 20,000 bars). VP-R4 runs `--live-bars 24 --ticks 3` on ES 1h, plus `--ticks-from ES_5m@5`. A 400-bar run per row shows that no timeframe is missing (DEV-62). `R-151/hooked-copy` makes the copy that only the probed runs read. | VP §3.2, DEV-2, DEV-62, R-151 |
| 4 stress | run_stress.mjs (SUT-P) and ref/run_stress_sutr.py (SUT-R) on the default set and on V-FAST, V-H120, V-H20, V-H5, V-ALERTS (classes 8-15, DEV-71), V-MAXOBJ, V-LEARN, V-EVENTS (DEV-40 list) and the tick trio. Then check_stress.py runs on both tags. The derived rows are S4.1 C1-C5, RT60 (C1-C5 and C8 trio), VP-R1 C6, VP-R4 C7 and VP-C4 verdict identity. | VP §4.1, DEV-56/57/71 |
| 5 start point | P6-S1 pairs per DEV-54/55/56. SUT-P skips 0/250/1000/1009 on ES 5m, NQL 1h and the last 20,000 bars of BTC 1h. SUT-R uses skips 5000/5003 on ES 5m and NQL 1h, and 5000/5003/20000 on BTC 1h from 2017, where the K4 identity must pass. The planted control PC-HOLD1 runs first on NQ 1h (0 against 1,009). If the checker does not detect it, no SUT-P pair is read (DEV-73/74). It runs on ES 5m too. Each pair is checked by start_point_check.py with H 60 and W_cal 10000; the prior is static (ES 5m research, others none). The R-120 EURUSD replay precondition is DEV-65 / G11. | VP §3.2 VP-R3, DEV-54/55/65 |
| 5 dumps | One SUT-R record dump per dataset and horizon (suite `dumps`) for vpd.py and rt.py. | VP §3.6 |
| 6 plug-ins | X-HOLD (4 synthetic walks, both modes, dol_hold_eval.py `replay` and `causes`, plus the X-HOLD key of check_apex), the simulator's decisive P6-P1 run, check_apex (G2), parity (G3), sim (G7), vpd (G8), vpc2 (G9) and rt (G10, with the report-only rows RT-21 and RT-22). An absent entry file gives NOT BUILT for each of its families. The last rows write REDTEAM_60.md, FAILURES.md and RESULTS. | P6_READINESS §3, DEV-73 to 76, VP §4.9, §7 |

## Statuses and the roll-up

| status | meaning | counts as a pass? |
|---|---|---|
| PASS | the VP pass rule held | yes |
| PASS (amended rule only) | start_point_check passes DEV-50/52/56's rule but not the pre-results reading (DEV-66) | yes for VP-R3, no for AC-5 (DEV-72) |
| PASS (K4 NOT RUN) | start_point_check was INCOMPLETE only because of the K4 identity, on a pair where DEV-54 says K4 does not bind | yes (DEV-54) |
| FAIL | the pass rule failed | no |
| ERROR | harness error, missing report, crash | no |
| NOT RUN (reason) | requirement or environment absent, missing timeframe, a dependency not run, or a scope listed NOT RUN | no |
| NOT BUILT | the tool, contract, probe or plug-in does not exist yet (gap id given) | no |
| OUT OF SCOPE (DEV-56) | DEV-56 scope list; never run | no, ever |
| USER | TradingView-only rows (§6.3, AC-16) | no |
| DONE | a step that produced evidence (a run before its check) | neutral |
| DRY RUN | any verdict of a `--dry-run`; "DRY RUN, not a Phase 6 result" | no, ever |

A family's status is the worst status across its tests. With `--only`, a family whose tests exist but were not selected reads "NOT RUN (not selected
by --only)"; a family with no registered test reads NOT BUILT. An AC passes only if every one of its families is PASS. The
one exception is a family the AC lists as `not_run_ok`: AC-7 lists RT60-57 and RT60-60, which DEV-56 marks NOT RUN.
Such a family is shown in the row but never adds a pass. If the PRE row (VP-0a-e) is not PASS, no other AC can pass
(§3.0). An OUT OF SCOPE, USER or NOT RUN family or AC never becomes PASS: plug-in output is ignored for those scopes,
and `tests/test_runner.py` checks this.

Exit codes:

- 0: every blocking AC passed (full run);
- 1: at least one blocking AC did not pass;
- 2: usage error;
- 3: header abort;
- 4: dry run finished (never 0);
- 5: another runner, or a process that one left behind, works in the same output root; nothing was started;
- 130: stopped by a signal; continue with `--resume --runid`.

## The DEV-2 cut rule (VP-R1, inherited by VP-R2)

For each dataset, in this order:

1. `ref_s4_htf_levels.py` lists the 240, D and W buckets on every chart bar.
2. `p6_steps.py cuts` calls `probes/s4_cuts.py --pick`: 6 cuts in the last 500 bars, each strictly inside a bucket of
   240, D and W, never on a boundary. It checks them again and writes the list.
3. `VP-R1/<ds>` runs the shipped file on these cuts.
4. `controls/htf_leak.pine` runs on the same cuts. It asks for the 240, D and W high and low with lookahead and no
   shift (the leak), and again with `[1]` (the clean twin).
5. `VP-R1/dev2-htf-cuts/<ds>` passes only if at least 2 cuts are verified, the leak differs for each of 240, D and W at
   every cut, the clean twin never differs, and the build ran exactly these cuts.

## Missing timeframes (DEV-62)

A run that asked for a timeframe it was not given is NOT RUN, never a pass.

- run_pinets.mjs and run_stress.mjs report the two lists (missing timeframes, unknown tickers). A result without them is an
  ERROR, not an empty list.
- `repaint_test.mjs` does not report them. For each VP-R1, VP-R2 and VP-R4 row the runner first makes a 400-bar
  run_pinets.mjs run of the same script, chart file and lower files (`VP-R1/dev62/<ds>`, `VP-R4/dev62/ES_1h`). The row can
  PASS only if that run lists nothing missing and both runs carry the same script and data SHA-256, chart timeframe,
  symbol, inputs and lower files. Otherwise it is NOT RUN, and the long run does not start.
- `VP-0a/dev62-control` is the planted run that DEV-62 asks for: NQ 1h without its 5m file. It must come out NOT RUN.
- The VP-0c built-in controls ask for "D" only. That run has no DEV-62 list; a "D" that was not served fails its checks.

## Which file is tested (R-151)

The shipped `.pine` is the file under test everywhere except where the S20 probe is needed. `p6_steps.py hook` calls
`phase5/t5/t5_hooks.py` on it and proves that the copy only adds lines. The probe
(`phase5/probes/S20_t5_probe.pine`) is appended to that copy only, for the stress suite and P6-S1. The header records
both SHA-256 values. `apex.json` is the contract. If its probe path finds no file, the runner uses the registered probe of
the same file name and says so in a note.

## Memory guard (`p6_guard.py`)

- Each task declares a RAM need: `ram_gb`, or base + MB per bar from recorded peaks (0.5 GB + 0.65 MB for PineTS, 1.5 GB +
  0.6 MB with the S20 probe, 0.4 GB + 0.015 MB for SUT-R). A live run holds two runs at once, so it declares twice the
  0.65 MB. Node gets a heap limit that fits inside the need.
- A task starts only if the declared needs of all running tasks stay at or under the limit (default MemTotal - 1.5 GB)
  and MemAvailable covers what is still to be used. So it also sees memory that other programs hold.
- At most one task of 6 GB or more runs at a time. Two whole ES 5m runs never overlap, whatever the limit is.
- A need above the limit is NOT RUN. So is a task that waits longer than `--mem-wait-min` (120) for memory that other
  programs hold. Neither is a pass.
- A task blocked for 10 minutes gets the next free memory: no new task of 1 GB or more starts before it.
- Children run in their own process group and are the kernel's first choice if memory runs out. The peak RSS of each task
  is recorded next to its declared need.
- Below 2 GB of free disk nothing new starts (NOT RUN). Result files of the stress suite are packed after their last reader.
- check_apex.py holds every result file it is given in memory; parity.py loads one scenario at a time. The runner starts
  them once per result folder (check_apex also once per scenario; the trio S33-S35 stays together) and merges the parts
  with the tools' own roll-up functions.

## One run over several machines (DEV-84)

The task list is the same with and without shards. `shard/plan.py` splits it, `p6_run.py --shard K --shard-plan PLAN.json
--real-run` makes one part, `shard/merge.py` joins the parts and writes the usual files. How to launch: `shard/WORKER_PROMPT.md`.

- **Simulation:** 200 tasks `sim/P6-P1/part/A-B` of 5 seeds. `sim/P6-P1/truth` starts only after every VP-0 row passed and the
  occupancy file exists. `sim/P6-P1/run` joins the parts.
- **ES live replays:** 24 tasks `.../bar/K` for each of the two rows, then the join under the old id.
- **On one machine:** tasks linked by raw records stay together. Cheap ones that several shards need are made on each of them.
- **Merge:** each shard is checked by itself (same plan, tools, data, script; every task key; every file hash), its verdicts are
  evaluated again from the files it sent, and only then are the shards united. Verdicts on raw records that stay on the shard
  machine are taken with their input hashes.
- **Blind controls (DEV-85):** `VP-R3/DEV-66/blind/build` writes three hashes into the header and `HEADER_BLIND.json` before the
  first check of a control starts.

## Parity rows: labels and synthetic pairs (DEV-92 to DEV-96)

- **NOT EXERCISED:** both sides were na, 0 or empty on every bar. Over all pairs, a family with a row that no pair exercised reads
  INCOMPLETE and names it. `parity-datasets` makes this verdict over the stress pairs, the four datasets and the synthetic pairs.
- **PASS with R-15:** a series that is equal only after the mechanical storage test. The family's reason names it with bars and size.
- **PASS with R-72 and R-15** (DEV-98): equal only to the re-run with both engine differences, on a market whose ATR is below 1e-7.
  RESULTS.md lists each target, state, alert, gate bit and drawing with scenario, bars and both values.
- **`VP-C3/SYN/*` and `VP-C3/SYN-NQ/*`:** the two pairs of `parity/exercise_pair.py`. They are synthetic, so a dry run makes them too.
- **`VP-C3/SYN/counter-controls`:** planted faults for `invHits` and `rankViol`. Only these two may pass on 0, and only with it.
- **`VP-0b/data-touch`** runs `data_touch_audit.py check` at every start; `shard/plan.py` refuses the real plan when it fails.

## Full-run plan (`--plan`)

`--plan` adds up recorded timings only (`timings.json`, each entry with its source). A process with no record counts
as "unknown" and adds nothing. For the release candidate at `--jobs 4` with a 14.2 GB limit:

| Stage | Work | Processes | Known work (sum over processes) | Heavy runs (one at a time) | Largest declared RAM | Unknown |
|---|---|---|---|---|---|---|
| 0 | header | 0 | none | 0 | 0.0 GB | 0 of 0 |
| 1 | VP-0 pre-flight | 37 | 3 min to 5 min | 0 | 3.0 GB | 23 of 37 |
| 2 | static gates | 5 | 1 s | 0 | 0.6 GB | 3 of 5 |
| 3 | repaint (VP-R1, R2, R4) | 72 | 37.3 h to 39.0 h | 52: 37.0 h to 38.4 h | 13.2 GB | 18 of 72 |
| 4 | stress suite, both SUTs | 925 | 24.0 h to 40.8 h | 40: 4.8 h to 7.9 h | 13.2 GB | 42 of 925 |
| 5 | start-point parity (P6-S1) and SUT-R record dumps | 116 | 6.5 h to 12.0 h | 27: 4.3 h to 7.5 h | 13.2 GB | 27 of 116 |
| 6 | assertions, parity, simulation, statistics, outputs | 269 | 192.6 h to 192.7 h | 8: 30 min to 35 min | 8.1 GB | 60 of 269 |

Simulated wall time, known work only: 79.0 h to 89.3 h on one machine. The unknown processes come on top. Over several
machines, counting each unknown process as 60 s, the slowest one takes about 10.0 h (10 machines), 6.8 h (15), 5.3 h (20) or
4.6 h (24). The floor is 4.1 h: the default and V-LEARN stress runs, which must stay on one machine.

No recorded time (unknown): R-151/hooked-copy, VP-0a/dev62-control, VP-0d/r10-check, VP-0d/r10-devsig-check, VP-0d/r10-devsig-run, VP-0d/r10-run, VP-0d/selftest, VP-0e/sutr x17, VP-C3/SYN x3, VP-C3/SYN-NQ x2, VP-C3/data x4, VP-R1/dev2 x12, VP-R1/dev62 x4, VP-R3/DEV-66 x4, VP-R3/P x9, VP-R3/PC-HOLD1 x4, VP-R3/R x7, VP-R4/dev62, VP-R5/control-validate, VP-R5/positive-control, X-HOLD/causes x8, X-HOLD/replay x8, X-HOLD/walks, plugin/check_apex x20, plugin/parity x10, plugin/parity-datasets, plugin/rt, plugin/sim, plugin/vpd, sim/P6-P1 x3, stress/P/V-ALERTS x4, stress/P/V-EVENTS, stress/P/V-FAST x4, stress/P/V-H120 x4, stress/P/V-H20 x4, stress/P/V-H5 x4, stress/P/V-LEARN x4, stress/P/V-MAXOBJ x4, stress/P/default x4, stress/R/V-ALERTS, stress/R/V-EVENTS, stress/R/V-FAST, stress/R/V-H120, stress/R/V-H20, stress/R/V-H5, stress/R/V-LEARN, stress/R/V-MAXOBJ, stress/R/default.

## Dry run (`--dry-run`)

No pre-registered statistic is computed on real data (VP §2.2):

- A test registered `dry: print` prints its exact command and gets DRY RUN with "command printed, not run". Every
  repaint test except the first dataset, VP-0d selftest.py, the R10 devsig control, the P6-S1 real pairs and SUT-R
  unit test files that load the data lab (`dry_print_if_grep`) are registered this way.
- A `plumb` test runs its `dry_cmd` on the synthetic stress file `S01_lowvol_synth`, with fewer cuts and bars.
- As a backstop, any dry command that names a file under `apex/validation/data/` is printed, not run.
- The stress stage runs only the synthetic scenarios S01, S02, S06, S43b, S48b and S33-S35. S19 is dropped because the
  manifest marks it real; the run notes say so.
- The variants run on S01 only, without the repaint or realtime passes.
- The P6-S1 plumbing uses synthetic later-start pairs: SUT-P run_pinets skips 0/250 on S01, and SUT-R uses
  `p6_run.py _sutr_pair`, which refuses non-synthetic scenarios. Each pair then goes through start_point_check.py.
- Plug-ins get their `dry_args`; check_apex gets `--only <synthetic ids>`.
- Every family still gets a status, and the AC table reads "NOT PASSED (DRY RUN)".

## Resume, parallelism

- Tasks run in a thread pool (`--jobs`, default min(4, CPUs)) under `nice -n 10`. run_stress.mjs gets `--jobs 2` on
  top of that.
- Scheduling is longest first. A task is handed to a worker only when one is free, and among the ready tasks the one
  with the longest wall time in the latest finished run of the same mode goes first. With no history, stress runs go
  first (the SUT-P default stress run is the critical path, about 13 min on S11). While short tasks (< 60 s expected)
  wait, long tasks take at most `jobs - 1` workers and the kept worker takes the shortest waiting task, so the static
  and VP-0 rows still come in early. This changes only
  the start order, never a command, an input or a verdict.
- `--only` keeps the dependencies of what it selects. A family fed by a plug-in that reads the stress results
  (AC-8-BUDGETS via check_apex X-CAPS, VP-C5, VP-R6, VP-H2, VP-H3, S4.2-X, RT60) therefore pulls in the whole stress
  stage on both SUTs; a quick smoke should select static and VP-0 families only.
- A family that is not selected reads "NOT RUN (not selected by --only)" even when some of its rows ran as
  dependencies (e.g. VP-C1 lint and validate under `--only VP-R5`, without pine_parse): a subset is never a pass.
- Each task's cache key is a SHA-256 over:
  - the task id, command and cwd;
  - every input file the command names (the .pine, probe, contract, data) and the declared further inputs;
  - every code file (`.py .mjs .cjs .js .sh`) in the cwd and in the directory, and its parent, of each file the
    command names, so a changed imported module (e.g. `ref/sutr_*.py` under `ref/tests/test_*.py`) re-runs the task;
  - the keys and output hashes of its dependencies;
  - the node, PineTS and Python versions.
- `--resume` continues the latest run directory for the same .pine and mode, or the one named by `--runid`. It reuses a
  finished command only when that key and the SHA-256 of its files still match. Its evaluator runs again on the stored files.
- The cache is written and synced after each finished command, so a container stop loses only the commands that were
  running. An ERROR is never stored.
- The key covers what a command reads and nothing else. Editing p6_run.py or suite.json does not throw away finished
  runs unless a command line changes. Editing the .pine, a probe, a contract, a tool or an imported module does.
- The .pine is hashed before and after every command. If it is not the build in the header, the command does not start, or
  its result is an ERROR and is not stored. A change that is undone while one command runs is not seen.
- The simulator run (P6-P1) also resumes inside the task, from its own `streams.jsonl`. Every other task starts again from
  the beginning, including the two VP-R4 live runs.
- One runner per output root (`.lock`). If a killed runner left child processes, the next start names them and stops.

## Plug-in contract

A plug-in entry (`suite.json` `plugins[].entry`) is a Python file run as `$PY -I <entry> <cmd args>`:

- exit 0 = PASS, 1 = FAIL, 3 = NOT RUN, and anything else = ERROR;
- it may write the JSON named in `cmd`/`json`, with `{"families": {"VP-D1": "PASS", ...}}`, to give per-family
  statuses;
- in a dry run it receives its `dry_args` (default `--dry-run`) and must then stay off the real data lab;
- rc 2 in a dry run is read as "no dry mode" (DRY RUN, printed).

check_apex.py (G2) has its own reader (`eval: check_apex`). Its verdicts
{tag: {scenario: {check: status}}}, run-level verdicts and red-team rows are mapped to families with `family_keys`:

| check_apex keys | family |
|---|---|
| VP-C5 | VP-C5 |
| VP-R6, VP-H2, VP-H3 | the family of the same name |
| X-* | S4.2-X |
| X-HOLD | X-HOLD |
| X-CAPS | AC-8 budgets |
| redteam | RT60 |

How verdicts roll up:

- PARTIAL, INCOMPLETE and NOT APPLICABLE alone are not passes;
- OUT OF SCOPE is dropped;
- check_apex rc 1 forces FAIL;
- X-LEARN compares the default run with the V-LEARN run. On the other variants the merge reads it as NOT APPLICABLE;
- a tag that was not compared keeps parity from PASS.

## Earlier runs on record (2026-12-18, S11, before the release-candidate changes)

| run | what | wall | exit |
|---|---|---|---|
| `20261218T091231Z-3f8d214db6c1-dry` | `--dry-run` on S11 with the final code, all 186 tasks, plug-ins check_apex and parity included, load 6-8 on 4 cores | 1045 s (17.4 min) | 4 |
| `20261218T083516Z-3f8d214db6c1-dry` | the same, before the short-task worker rule | 979 s (16.3 min) | 4 |
| verifier, scratchpad `p6w/…102626Z…-dry` | `--dry-run` on S11 after the verifier fixes (189 tasks), load 7-8 from other agents | 1860 s (31 min) | 4 |
| verifier, scratchpad `p6v/…100605Z…-dry` | `--dry-run` on S11 before the fixes, load 5-7 | 1214 s (20.2 min) | 4 |
| `20261218T090319Z-3f8d214db6c1-full` | real-data smoke, `--only VP-0a,VP-0b,VP-0c,VP-C1,VP-R5,VP-H1,VP-H4,VP-H5` | 113 s | 1 |

The wall time follows the machine load: the verifier's added rows take < 1 s, and the 31-min run shared 4 cores with
other agents' jobs (load 7-8). All four dry runs gave all 63 families a status (27 DRY RUN, 9 DRY RUN (NOT BUILT), 23 OUT OF SCOPE (DEV-56), 2 USER and 2
NOT RUN by design), every in-scope AC read "NOT PASSED (DRY RUN)", every test row carries the DRY RUN label, and no
command read a file under `apex/validation/data/`. The critical path is the SUT-P default stress plumbing (about
12-13 min) followed by parity (about 4 min); with the short-task worker, 125 of 186 tasks were done after 2 min.
An earlier attempt on the same day ran 30 min while other agents held the CPUs (load 10 on 4 cores), so wall time
depends on the machine. The smoke gave VP-0c 12/12 on NQ 1h,
GC 1h, ES 5m and BTC 1h, VP-0a/0b PASS (VP-0a/missing-timeframes is NOT RUN, because no harness meta was read), VP-R5
and VP-H4 PASS, VP-C1/VP-H1/VP-H5 FAIL on S11 (L-WORDS 2, L-TAG 9, expected at that step), and 28 families
"NOT RUN (not selected by --only)".

## Honest limitations (updated 2026-12-22)

1. **Absent inputs.** The R-120 evaluator and its EURUSD replay (G11, DEV-65) are read by file pattern; without them the
   row is NOT RUN. The SUT-R twin has the hold rule (1.3-r142); a dump without it still reads "SUT-R hold pending" (DEV-73).
2. **`pine_parse.sh` needs `dev-notes/venv`** (pynescript), which `shard/bootstrap.sh --for run` makes (DEV-99). Without it the
   task is NOT RUN. It takes about 30 minutes with 2 processes. The runner checks for it first, because the script would otherwise create `dev-notes/runs/parse.*`.
3. **SUT-R V-ALERTS is NOT RUN**, because the SUT-R alert switches are a dict keyed by class number and cannot be set
   from JSON.
4. **Memory of the largest runs is a declared value.** The 20,000-bar BTC 1h run with the probe declares 13.2 GB. No such
   run has been recorded. It needs the machine to itself. The 2.5 GB of a check_apex part and the 3.0 GB of a parity part
   and of a BTC 1h start-point check are also declared, not measured on files of that size. So are the 8.5 GB of the two
   VP-R4 runs: the two-runs rule was measured at 600 and 1,500 bars, not at 6,270.
5. **Reporting additions.** The DEV-63 and DEV-64 additions are not done (per-run confidence intervals, flake re-run, the
   extra per-family fields). For DEV-66, both readings of every start-point pair are reported: a pair that passes only
   the amended rule gets "PASS (amended rule only)", which counts for VP-R3 and leaves AC-5 at FAIL (DEV-72), and a report
   without the second reading is NOT RUN. The three blind controls are wired (DEV-85): a control
   that passes under either reading makes its row FAIL. Their first evaluation is in the real run.
   The dry SUT-P pair runs the hooked copy with the probe, like the full run (it ran the bare script until 2026-12-22).
6. **Shared output folder.** selftest.py (VP-0d) and the R10 controls write into `apex/validation/stress/out/results/`,
   because their CLIs fix that path. All other stress output goes to the run directory.
7. **VP-R4 runs the full history on every tick** (about 97 and 313 full runs of 6,270 bars). A container stop loses the whole
   task. They start only after every run of 1 GB or more has started.
8. **The AC-8 static count is a source scan.** It counts plot-family calls, fill, hline and alertcondition with
   comments and strings stripped. It is not a compiler count. The exact compile-time 64-plot budget needs
   TradingView (USER).

9. **Verifier additions (2026-12-18).** Checked against VP §3.2 as amended:
   - AC-4 reads VP-R5 (DEV-29: "static commit-vs-reload lints clean").
   - VP-R5 runs its DEV-5 positive control first: `lint_apex.sh` and `validate.cjs` on
     `stress/controls/r10_planted_controls.pine` must flag `leakD`, `devD` and `rtCount` with the VP-R5 lints or ids
     (L-LBI, L-TIME, L-REQ; APX3, APX6, APX7). A finding counts for a name on a line that assigns it, or on the
     `if` line whose body does. VP-R5/validate-apx also fails while any APX5 note is not explained, by line number,
     in `phase6/FAILURES.md` (DEV-5). On S11 that is 2 notes (lines 1508, 2672) and no FAILURES.md, so VP-R5 FAILs.
10. **RT60 cannot PASS from the runner alone.** 17 of the 60 tests name evidence outside check_apex.py
    (`xassert/redteam_map.json`, `external`), and tests 57 and 60 are NOT RUN by design. The exact X-SCALE trio
    (`--exact-trio`) is not run here.
11. **BTC 5m record dumps are not in the suite**, because the memory need of their readers was not measured. RT-7 and
    RT-14 need D11 data and are NOT RUN.
12. **DEV-62 on the stress suite.** The 1h scenarios of the manifest have no lower-timeframe file, and the build asks for
    30m bars there. Their runs list a missing timeframe, so no row that reads them can PASS (NOT RUN; a FAIL stays a FAIL)
    and VP-0a/missing-timeframes FAILs, until the manifest gets those files or the plan is amended.
13. **C2(b) of check_stress.py and the S20 probe.** The check fails any plot above 1e12. The probe exports times in ms
    and packed ids that are larger, so C2 FAILs on every probed run of both SUTs seen so far. The runner reports it as is.
14. **AC-8 tuple elements.** VALIDATION_PLAN says 60. R-97 raised the build to 66 and no DEV entry changes AC-8, so
    AC-8/static-budgets FAILs. The runner keeps 60.
15. **The W4 follow-up** of P6-P1 (run only if the falsifier fires) is a manual command; see `sim/README.md`.

## Files

- `p6_run.py`: the runner (stdlib only).
- `p6_guard.py`: the memory guard, child processes and run lock.
- `p6_steps.py`: the DEV-2 cuts, the hooked copy, the simulator verdict and the merge of split tools.
- `p6_plan.py` and `timings.json`: the wall-time plan and its recorded timings.
- `p6_reports.py`: REDTEAM_60.md and FAILURES.md. Text outside the marked region of FAILURES.md is kept.
- `controls/htf_leak.pine`: the planted DEV-2 leak control.
- `suite.json`: the registry; see `schema`, `families`, `acs`, `tests`, `stress`, `plugins`, `dumps`, `dry_run` and `datasets`.
- `tests/test_guard_resume.py`: stub tests of the guard, resume after a kill, DEV-2, the hold rows, reports and plan.
- `tests/test_verify.py`: the independent verifier's adversarial checks (DEV-62, the guard, the build hash, AC-5).
- `tests/test_runner.py`: the acceptance tests:
  - registry coverage, including the DEV-56 out-of-scope list typed independently;
  - OOS, USER and NOT RUN never PASS;
  - a missing plug-in gives NOT BUILT;
  - a header hash mismatch aborts;
  - the evaluator units;
  - the dry-run data guard.
