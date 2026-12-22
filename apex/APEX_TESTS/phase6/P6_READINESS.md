# Phase 6 readiness (DOL only)

- **Date:** 2026-12-22. **Script checked:** `apex/APEX_ULTIMATE.pine`, sha256 `1dc279c5d553...` (release candidate, still
  uncommitted and under review). A changed file needs a new dry run.
- **State: tooling ready, real run blocked** (section 4). Nothing here is a Phase 6 result. No pre-registered statistic was
  computed on real data.

## 1. Commands

```bash
PY=/path/to/apexvenv/bin/python            # run from the repository root
$PY -I apex/APEX_TESTS/phase6/runner/p6_run.py --pine apex/APEX_ULTIMATE.pine --out apex/APEX_TESTS/phase6/out --jobs 4
# after an interruption: the same command plus  --resume --runid ID
# rehearsal on synthetic data: the same command plus  --dry-run
```

`--plan` gives 75 h to 83 h of known work with 4 jobs, or 11 h to 19 h without its three background tasks
(`VP-R4/ES_1h-live`, `VP-R4/ES_1h-ticks-from-ES_5m`, `sim/P6-P1/run`). Tasks with no recorded time come on top. The largest
process declares 13.2 GB, so the machine must be free.

## 2. Run order

0 header and frozen hash; 1 VP-0 pre-flight; 2 static gates; 3 repaint (VP-R1, R2, R4); 4 stress suite, both SUTs;
5 start-point pairs (P6-S1, AC-5) and record dumps; 6 assertions, parity, simulation, statistics, red-team table.
Read stage 1 first: if a VP-0 row is not PASS, nothing after it counts.

## 3. What was checked

- **Unit tests:** every file under `ref`, `tools`, `parity`, `runner`, `rt`, `vpd`, `xassert`, `vpc2` and `sim` returns 0.
- **Parity on synthetic data** (S20 probe against SUT-R, details in `parity/README.md`): X-PAR FAILS on every scenario, for
  the reasons in rows 2, 3 and 12 of section 4. On three 5m walks of 1,850 to 2,000 bars every compared hold field agrees
  on every bar. A fourth walk, with a later start, shows row 2. The 1h stress scenarios show row 3.
- **Dry run** (344 tasks, synthetic data): 161 real-data commands printed and not run, 93 DONE, 35 PASS, 30 FAIL, 20 NOT RUN,
  4 ERROR, 1 NOT BUILT. Most FAIL rows trace to section 4. The two dry start-point checks (SUT-P and SUT-R) fail the same
  four clauses on a 1,500-bar synthetic file, which is plumbing evidence only.
- **The 4 ERROR rows** are SUT-P stress runs (S01, S02, S06, S35) that ran out of memory under this session's 1.5 GB limit.
  They were not completed, so SUT-P's C6 is NOT RUN there. S33, S34, S43b and S48b ran without that limit and used 1.8 to
  3.0 GB.

## 4. What blocks the real run

| # | Blocker | Owner |
|---|---|---|
| 1 | The release candidate is not a gated build: its sha256 is not in `STEP_LOG.md` (`VP-0a/gated-build` FAIL) | Phase 5 |
| 2 | SUT-P differs from ARCH R-79: session trackers also read bars before the first engine bar, which can change the shown target early in a run (`parity/README.md`, 20-bar fixture) | Pine engineer or architect |
| 3 | Architect rulings: which name a merged session level keeps, and one table of level names. Until then VP-C3, VP-C4 and X-PAR fail | Architect, then the twin or the script |
| 4 | DEV-66's three blind controls do not exist, so VP-R3 and AC-5 cannot PASS. They need a session that has not read the evaluators | New session |
| 5 | `contracts/apex.json` names no `confirmed_plot`, so SUT-P's C7 fails with "emulation valid False". `t5 engine` is 0 on all 8 unconfirmed ticks of S48b and could serve | Contract owner |
| 6 | C2's 1e12 bound rejects the probe's millisecond times and packed ids, for both SUTs | Contract or plan owner |
| 7 | AC-8: 66 tuple elements against a limit of 60, with no DEV entry | Plan owner |
| 8 | X-K4 rejects the range label "80% range", which ARCH whitelists (`BAND_TXT`) | Plan owner |
| 9 | Two APX5 notes (lines 1715 and 2883) need an explanation in `FAILURES.md` (DEV-5), written on the final script | Phase 6 lead |
| 10 | The checker's C2 clause fails on SUT-P because PineTS rounds stored numbers: 374 of 2,974 and 309 of 2,474 values miss the 1e-9 relative tolerance on the dry pair, SUT-R misses none. VP 1.2's own tolerance would still leave 1 and 2. AC-5 cannot PASS on SUT-P until this is ruled | Plan owner |
| 11 | `start_point_check` reads "t5 m20 q10H..q90H" as the ring quantile for SUT-P and as the displayed band for SUT-R, so the M20 clause compares different quantities (ARCH R-87) | Plan owner, then tools |
| 12 | The PineTS register has no entry for `str.tostring(x, format.mintick)` or for the rounding of stored numbers, so those residuals cannot be named class (c) | Toolchain owner |

Will read NOT RUN whatever the script does: `VP-C1/pine-parse` (`dev-notes/venv` is absent), the R-120 precondition (EURUSD
pairs, DEV-65), SUT-R's V-ALERTS variant, 1h stress scenarios without lower-timeframe files (DEV-62), RT-18 to RT-20, and
94 parity rows without a title or a field on one side. V-ALERTS on SUT-P also fails C3: the data-quality alert repeats
(225 windows on S01).
