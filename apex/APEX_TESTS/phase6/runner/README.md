# Phase 6 runner (gap G1)

`p6_run.py` runs the whole DOL-only VALIDATION_PLAN suite against one `.pine` snapshot and writes one pass/fail
report. `suite.json` is the registry: it lists every VP family, its scope, the stage command templates, the inputs,
the pass rule and the AC mapping. The runner is plumbing. The pass rules are the VP's, copied from the tools that
already implement them (repaint_test.mjs, check_stress.py, start_point_check.py, lint_apex.sh, validate.cjs, selftest.py
and the plug-ins). None of those tools was changed, and no threshold was changed.

```
PY=/path/to/apexvenv/bin/python          # Python 3.11+ (stdlib only for the runner itself)
$PY -I apex/APEX_TESTS/phase6/runner/p6_run.py --pine apex/APEX_ULTIMATE.pine --out apex/APEX_TESTS/phase6/out
    [--dry-run] [--only VP-C1,VP-R1,...] [--jobs N] [--resume] [--list] [--suite FILE]
$PY -I apex/APEX_TESTS/phase6/runner/tests/test_runner.py        # acceptance tests (about 5 s, no PineTS, no real data)
```

Output goes to `<out>/runner/<UTC stamp>-<pine sha[:12]>-<dry|full>/`. `phase6/out/` is git-ignored. The run
directory holds:

- `RESULTS.json` and `RESULTS.md`;
- `logs/<task>.log`, with one log per command;
- `stress_results/`, `contracts/` and `manifests/`, which hold the per-run copies;
- `data/`, the last-N windows;
- `plugins/`;
- `cache.json`.

## Stages

| stage | what | source |
|---|---|---|
| 0 header | The VP `head -n 482` sha256 must match `suite.json` `vp.sha256`, or the run aborts with exit 3, writes `ABORT.txt` and writes no RESULTS. The header records the git SHA and any dirty recorded files, plus the SHA-256 of the .pine and of every harness file (suite `harness_files`, including the runner and suite.json). It also records the SHA-256 of every data file a command actually read, the node, PineTS and Python versions, and the packages. It then checks `missing_timeframes` / `unknown_tickers` across all report metas (DEV-62) and the gated build, i.e. the .pine sha256 in STEP_LOG.md (DEV-62). | VP §3.0, DEV-62 |
| 1 VP-0 | VP-0a covers prereg.sha256 (first token = the VP hash). VP-0b covers DATA_TOUCH.md. VP-0c runs the repaint self-test with `--with-live` on NQ 1h, GC 1h, ES 5m and BTC 1h; the pass rule is 12/12 checks. VP-0d runs selftest.py (13 DETECTED, the clean controls C1, C2 and C4-C8, the C8 trio and SELFTEST PASS) plus the DEV-36 R10 controls: leakD caught by C6 and C7, lastDep and rtCount by C6, evUnconf by C7b, cleanD clean, and devD not caught by C7 under devsig. VP-0e runs the math reference test plus every SUT-R `ref/tests/test_*.py`. | VP §3.0, DEV-36 |
| 2 static | VP-C1 covers validate.cjs (0 errors, 0 APX1/3/6/7), `pine_parse.sh` (call only) and `lint_apex.sh` with every lint blocking. VP-R5, VP-H1, VP-H4 and VP-H5 read the same lint log. AC-8 checks the budgets: 22 plot counts = 14 plots + 8 alertcondition (the runner checks 14 plot-family calls, 8 alertcondition and declared ≤ 64), probe ≤ 42, request.security ≤ 8 and tuple elements ≤ 60. The last two come from the lint log. | VP §3.1, §6.1 AC-8 |
| 3 repaint | VP-R1/R2 run prefix `--alerts`, 6 cuts over the last 500 bars on NQ 1h, ES 5m, GC 1h and BTC 1h. VP-R4 runs `--live-bars 24 --ticks 3` on ES 1h, plus `--ticks-from ES_5@5`. | VP §3.2 |
| 4 stress | run_stress.mjs (SUT-P) and ref/run_stress_sutr.py (SUT-R) on the default set and on V-FAST, V-H120, V-H20, V-H5, V-ALERTS (classes 8-15, DEV-71), V-MAXOBJ, V-LEARN, V-EVENTS (DEV-40 list) and the tick trio. Then check_stress.py runs on both tags. The derived rows are S4.1 C1-C5, RT60 (C1-C5 and C8 trio), VP-R1 C6, VP-R4 C7 and VP-C4 verdict identity. | VP §4.1, DEV-56/57/71 |
| 5 start point | P6-S1 pairs per DEV-54/55/56. SUT-P skips 0/250/1000/1009 on ES 5m, NQL 1h and the last 20,000 bars of BTC 1h. SUT-R uses skips 5000/5003 on ES 5m and NQL 1h, and 5000/5003/20000 on BTC 1h from 2017, where the K4 identity must pass. Each pair is checked by start_point_check.py with H 60 and W_cal 10000; the prior is static (ES 5m research, others none). The R-120 EURUSD replay precondition is DEV-65 / G11. | VP §3.2 VP-R3, DEV-54/55/65 |
| 6 plug-ins | check_apex (G2), parity (G3), sim (G7), vpd (G8), vpc2 (G9) and rt (G10). An absent entry file gives NOT BUILT for each of its families. | P6_READINESS §3 |

## Statuses and the roll-up

| status | meaning | counts as a pass? |
|---|---|---|
| PASS | the VP pass rule held | yes |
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
- 4: dry run finished (never 0).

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
  - the .pine, every harness file and every input file;
  - every code file (`.py .mjs .cjs .js .pine .sh`) in the cwd and in the directory, and its parent, of each file the
    command names, so a changed imported module (e.g. `ref/sutr_*.py` under `ref/tests/test_*.py`) re-runs the task;
  - the evidence hashes of its dependencies.
- `--resume` reuses the latest run directory for the same .pine and mode. It skips a task only when that key and the
  SHA-256 of its recorded evidence still match.
- Editing p6_run.py or suite.json invalidates every key, because both are harness files.

## Plug-in contract

A plug-in entry (`suite.json` `plugins[].entry`) is a Python file run as `$PY -I <entry> <cmd args>`:

- exit 0 = PASS, 1 = FAIL, 3 = NOT RUN, and anything else = ERROR;
- it may write the JSON named in `cmd`/`json`, with `{"families": {"VP-D1": "PASS", ...}}`, to give per-family
  statuses;
- in a dry run it receives its `dry_args` (default `--dry-run`) and must then stay off the real data lab;
- rc 2 in a dry run is read as "no dry mode" (DRY RUN, printed).

check_apex.py (G2, built in parallel by another task) has its own reader (`eval: check_apex`). Its verdicts
{tag: {scenario: {check: status}}}, run-level verdicts and red-team rows are mapped to families with `family_keys`:

| check_apex keys | family |
|---|---|
| VP-C5 | VP-C5 |
| VP-R6, VP-H2, VP-H3 | the family of the same name |
| X-* | S4.2-X |
| X-CAPS | AC-8 budgets |
| redteam | RT60 |

How verdicts roll up:

- PARTIAL, INCOMPLETE and NOT APPLICABLE alone are not passes;
- OUT OF SCOPE is dropped;
- check_apex rc 1 forces FAIL.

## Runs on record (2026-12-18, `phase6/out/runner/`, git-ignored)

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

## Honest limitations (as built, 2026-12-17; updated 2026-12-18)

1. **Absent inputs, so these rows are NOT BUILT.**
   - `contracts/apex.json` (G12): the SUT-P stress stage, which in a full run is NOT BUILT.
   - `probes/apex_probe.pine` (G12): the probe budget and the SUT-P P6-S1 checks.
   - The DOL classes in start_point_check (G6).
   - The R-120 evaluator and its EURUSD replay (G11, DEV-65).
   - REDTEAM_60.md / FAILURES.md: the Phase 6 and Phase 7 writers.
   - The plug-ins sim, vpd, vpc2 and rt (G7-G10).

   The dry run uses the stress `contracts/apex_TEMPLATE.json` only as plumbing. `contracts/apex_py.json` (G4) landed in
   commit 8c53596, so a full run now runs the SUT-R stress stage, the SUT-R P6-S1 pairs and their checks.
2. **`pine_parse.sh` is NOT RUN.** It needs `dev-notes/venv/bin/python` (pynescript), which is absent in this checkout.
   The runner checks for it first, because the script would otherwise create `dev-notes/runs/parse.*`.
3. **Variant input titles are provisional.** The V-ALERTS and V-MAXOBJ titles ("Alert class N: …" and the layer
   toggles) follow ARCH §17.5 / R-106 and are not yet in any snapshot.
   - On a .pine that lacks a title, the variant is NOT RUN and the reason names the title.
   - SUT-R V-ALERTS is NOT RUN, because SUT-R alert toggles are a dict keyed by int class and cannot be set from
     JSON.
   - R7 lower-timeframe grid: TBD (R-83/R-112).
4. **Plug-in CLIs are assumed for the unbuilt plug-ins.** check_apex.py (G2, commit 9cffd59) and parity/parity.py
   (G3, commit 29cbe7b) are committed, and their argparse was re-checked on 2026-12-18 against the suite entries:
   check_apex `--tag --results --manifest --redteam --json [--only]`, and parity `--results --manifest --out
   [--dry-run]` (stress mode, exit 0/1/3, `{"families": ...}` JSON), which matches the generic contract. The sim,
   vpd, vpc2 and rt entries assume the generic contract above, so their builders must match it or update the suite
   entry. On 2026-12-18 an uncommitted `sim/p6p1_sim.py` (G7, in progress) has a subcommand CLI (`run|w4|report
   --out ...`) and none of the suite's sim entry names, so P6-P1 stays NOT BUILT until G7 lands and the `sim` suite
   entry is pointed at it.
5. **Reporting additions not implemented.** The DEV-63, DEV-64 and DEV-66 additions are not done (per-run confidence
   intervals, flake re-run, the extra per-family fields). The header carries the DEV-62 fields only.
6. **Shared output folder.** selftest.py (VP-0d) and the R10 controls write into `apex/validation/stress/out/results/`,
   because their CLIs fix that path. All other stress output goes to the run directory.
7. **The S11 dry run is not a Phase 6 result.** S11 (sha256 3f8d214d…) is the S11 gated build in STEP_LOG, so
   VP-0a/gated-build passes. It predates the R-106 restructure (S16-S20), however. On S11, AC-8 static budgets fail
   (45 plot calls, 3 alertcondition), lint L-WORDS (2) and L-TAG (9) fail, and the SUT-P start-pair check is NOT BUILT
   (no P6-S1 record fields without the probe). The stress C2/C3 fails come from the plumbing contract template. These
   are expected at that step.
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
   - VP-R1 is NOT BUILT (row `VP-R1/dev2-htf-cuts`) until the DEV-2 cut rule is wired in: `--cuts` with at least 2
     cuts strictly inside a 240, D and W bucket, and a per-HTF planted leak control that FAILs on the same cuts. The
     runner still passes `--ncuts 6 --cut-span 500`. `phase5/probes/s4_cuts.py --pick` is the Phase 5 cut chooser.

## Files

- `p6_run.py`: the runner (stdlib only).
- `suite.json`: the registry; see `schema`, `families`, `acs`, `tests`, `stress`, `plugins`, `dry_run` and `datasets`.
- `tests/test_runner.py`: the acceptance tests:
  - registry coverage, including the DEV-56 out-of-scope list typed independently;
  - OOS, USER and NOT RUN never PASS;
  - a missing plug-in gives NOT BUILT;
  - a header hash mismatch aborts;
  - the evaluator units;
  - the dry-run data guard.
