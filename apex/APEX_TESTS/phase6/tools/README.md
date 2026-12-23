# Phase 6 tools

| File | What it does | Contract |
|---|---|---|
| `start_point_check.py` | the start-point checker for P6-S1 / VP-R3 / AC-5 (OFFLINE_TOOLCHAIN T5), version 3.2. **In force (rule `dev56`):** R-67 typed provenance attribution for the target prices; R-68 seed-law class for the ATR-unit distances with R-119's floored reading reported beside it; the shown target and "DOL side" under R-142 with R-148's "hold phase (R-142)" cause (`--hold r19` = the superseded R-19 reading); the M20 class with its binding rule and "PASS (M20 NOT RUN)"; Vol percentile (and Hys-B) tail-only; R-94's ring class for Draw Score and the ETA50 verdict; K4; marker event, state, stop and CRR′ OUT OF SCOPE. **Legacy (`--legacy`, history only):** R-65 / DEV-49 attribution for marker event, state, stop and CRR′ with DEV-50's Markers clause | ARCH §20.2 R-19, R-67, R-68, R-93, R-94, R-119; VALIDATION_PLAN §3.4 P6-S1 as amended by DEV-3, DEV-48, DEV-50, DEV-52…DEV-57 (DEV-49 superseded; DEV-50's Markers clause void); §1.3 as amended by DEV-47 and DEV-56 |
| `tests/test_start_point_check.py` | 120 unit tests on hand-built synthetic records and bar series: every attribution branch and its boundaries, the planted-control analogues, the CLI | — |
| `tests/test_start_point_adversarial.py` | 23 adversarial cases written by the independent verifier (round 2, 2026-12-11): S after U, P on j − 2 only, the U cause on a later object with the same key ticks, units off by 2e-9, decision and near-set counts beyond their slots, unreadable (na) fields, one-side overflow, the cap at exactly 2 %, Swept lag at the episode edges, a seed-law break on n* − 1 | — |
| `tests/test_start_point_dol.py` | 31 unit tests of the DEV-56 / DEV-57 classes on synthetic pairs (G6, 2026-12-18): the R-19 hold step (2 bars, nothing shown, shown side without T, no leading side), the replay, each of (i) / (ii) / (iii) failing alone, the equal-target `leadSide` case, the cap (a W-anchored hold on j ≥ 13 counts) and NOT APPLICABLE, the struck clauses, the M20 binding boundary (N_cov·S + H − 1 vs + H bars) and NOT RUN, "PASS (M20 NOT RUN)" (exit 4, never PASS) and `aggregate`, the PC-CZ1 analogue on skips 250 / 1,000 / 1,009, R-119's floor, the title map, the CLI | — |
| `hold_replay.py` | library: a free-running replay of R-142's shown-target hold for one run, from its own probe export (ARCH R-142, R-144, R-148, R-150) | ARCH §20.2; VP DEV-73…DEV-75 |
| `tests/test_start_point_hold.py` | 44 tests of the R-142 class: each R-148 condition failing alone and in either run, PC-HOLD1 on a pair whose clean twin passes, a failing twin as no evidence, engine gaps, FAST, planted delta / N_hold / flag defects, missing fields (NOT RUN), the independent verifier's cases (`TestVerifierRound`), the S20 titles and unpacking, the CLI | — |
| `tests/test_start_point_ring.py` | 19 unit tests of the DEV-53 ring class and the ETA50 verdict on synthetic pairs (critic round 2, 2026-12-11): the brute force against a naive one in both count forms, Σ from attributed target slots, a W slot or a seed residue in d not in Σ (C4 fails), partial Σ, C1 / C2 detecting a wrong DS / η*, the carry on non-engine bars, the count form from meta, `--ds-from`, the flattened probe export round trip, the CLI flags | — |

**Preparation only.** VALIDATION_PLAN is frozen (`../prereg.sha256`) and P6-S1 is a pre-registered statistic. Do not
run the checker on real SUT-R or SUT-P output before Phase 6 reads P6-S1, and do not compare a full SUT-R run with a
later-start SUT-R run on real data. The tests use synthetic records and synthetic bar series only. (The G6 smoke below ran the
checker on one real SUT-R run against a slice of itself, which carries no start-point information; no pair of starts
was compared.)

**Independence.** The DEV-56 classes (DOL side hold replay, M20 binding, R-119 floor) are written from the
VALIDATION_PLAN (DEV-55, DEV-56, DEV-57) and ARCH (R-19, R-119, §9 coverage self-check) text; the test file's hold
simulator is a separate implementation of the same sentence. The R-67 / R-68 part is a second implementation written from the ARCH (R-67, R-68, R-93) and
VALIDATION_PLAN (DEV-50, DEV-52) text. It does not read the Phase 5 evaluator, probe or `t5_analysis` code, the
`.pine` or its outputs. It recomputes ATR14, ATR200 and atrE from OHLC itself (`recompute_units`).

## Usage

```bash
PY=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/apexvenv/bin/python
$PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_check.py -v
$PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_adversarial.py -v
$PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_ring.py -v
$PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_dol.py -v
$PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_hold.py -v

# two runs of one system on the same data; the later run starts d bars later
$PY -I apex/APEX_TESTS/phase6/tools/start_point_check.py EARLY.json LATE.json.gz \
    [--offset D] [--H 60] [--mode FAST|BALANCED] [--range-needed "Provisional allowed"|Full] [--w-cal 10000] \
    [--tail 1000] [--min-agree 0.98] [--tol 1e-9] [--target-fields tgtUp,tgtDn,dUp,dDn] \
    [--role FIELD=price:SIDE | FIELD=swept:PRICE | FIELD=dist:PRICE[:UNIT]] \
    [--ohlc BARS.csv|BARS.json[.gz]] [--ohlc-offset ROW] [--clean CLEAN_REPORT.json] \
    [--vstate-block=-1,2] [--cone-allowed 2,3] [--report-fields volPct,vState] [--no-identity] \
    [--ring auto|on|off] [--ds-count raw|tv9_fix|earlier=MODE,later=MODE] [--prior-static research|none] \
    [--ds-from J] [--eta50 auto|on|off] [--title-map TITLES.json] \
    [--rule auto|dev56|legacy | --legacy] [--whole-file | --file-rows ROWS] [--m20-S S] [--m20-fields F1,F2] \
    [--sut SUT-R|SUT-P] [--hold r142|r19] [--tf 5] [--dataset NAME] [--details 20] [--out REPORT.json] [--quiet]

# DEV-56's M20 clause over the pair reports of one or more SUTs (exit 0 pass, 1 not, 2 input error)
$PY -I apex/APEX_TESTS/phase6/tools/start_point_check.py aggregate REPORT1.json REPORT2.json ... [--out AGG.json]
```

Exit codes:

| Code | Meaning |
|---|---|
| 0 | PASS |
| 1 | FAIL: a gated check failed |
| 2 | input error |
| 3 | INCOMPLETE: nothing failed, but a precondition is not met, the K4 identity is NOT RUN or the DOL side cap is NOT APPLICABLE (not a whole-file pair, DEV-55), so the run cannot pass |
| 4 | PASS (M20 NOT RUN): nothing failed and the only unmet item is the M20 clause's binding condition (DEV-56). Never reported as PASS. The same code covers "PASS (M20 NOT RUN; amended rule only)" |
| 5 | PASS (amended rule only): the amended rule passes and the pre-results reading below fails (DEV-66). Never reported as PASS; AC-5 stays FAIL on it (DEV-72) |

**Two readings (3.2, DEV-66).** `verdict` is reading (i), the rule in force. `pre_results` is reading (ii), the rule as it
stood before the 2026-12 results: the same pair with no attribution. Every target price, ATR distance, the shown target
and its side need at least 98 % agreement in the tail, and every disagreement gone within 2·H bars. Draw Score needs its
strict identity on the tail, and K4 follows DEV-48. An item that did not run makes the reading NOT RUN, never PASS.
`reported` is the label to use. DEV-56 added the shown target and its side after DEV-50, so counting them in reading (ii)
is the stricter choice. Reading (ii) never turns a FAIL of reading (i) into anything else. Tests:
`tests/test_start_point_readings.py`.

With `--clean` (a planted control, see below) the codes are: 0 = the control FAILS as R-67 requires (detected),
1 = not detected (it passes: stop and return to the architect; or it fails only as its unmodified copy does: no
evidence), 2 = input error.

From Python:

```python
import sys; sys.path.insert(0, 'apex/APEX_TESTS/phase6/tools'); import start_point_check as S
rep = S.check(early, late, offset=1000, H=60, mode='FAST', w_cal=10000)   # early / late: paths or dicts
print(S.summary(rep))
ctl = S.control_outcome(control_report, clean_report)                    # R-67 / DEV-52 control criterion
```

`S.sutr_dump(out, skip, path=None, candles=None)` writes a SUT-R `run()` output in the shape the checker reads. It
keeps the meta H, mode, inputs, hc and firstTime, and adds the start offset as `meta.skip`. With `candles` (the data
the run was cut from, or exactly its n bars) it also stores the run's own bars and times as `ohlc`; it checks that
the first bar's time is `meta.firstTime`. The R-93 tuples are written as JSON lists; `meta.dsCount` (the run's DS
count form) is kept. From the command line, `../ref/tests/run_plain.py --dump PATH [--later-start S]` does the same
for a data-lab window.

## The shown target under R-142 (tool 3.1, `--hold r142`, the default)

`outputs.dolSide` has two series, both graded: `dolTarget` (the shown key and side) and `dolSide` ("DOL side −1/0/+1").
A disagreement is attributed to **"hold phase (R-142)"** only when all three of R-148's conditions hold:

1. both runs' shown targets are live in both runs' pools;
2. each run's R-142 replay from its own probe reproduces its shown target;
3. the disagreement ends on the first engine bar where both runs start a new hold.

Everything else is unattributed, with the failing condition in `detail.why`. Gates per series: the tail (≥ 98%, every
disagreement counted, attributed or not), 2·H on the unattributed, the 2% cap on the attributed (whole-file pairs,
DEV-55), and `replay`: no replay mismatch on any bar of either run. `hold_replay.py` never reads the fields it
compares (key, side, `hCh`, `dolWhy`, start bar, rival). After a mismatch it goes on from the exported state, so one
planted error is one mismatch.

The replay reads the engine's priors, so it also checks them (verifier, 2026-12-22): d of the shown and of the previous
target must be its near price's distance, and on one bar the priors of the previous target, the shown one, c₊ and c₋ must
not rise with d clamped to [0.25, 6] (§8.2: one curve and one cell per bar). Without this an engine that decides on a stale
prior and exports it replays clean. The size of a prior is still not recomputed: the contract has no `priorCell` or `lvr`
title, so a curve that is wrong but falling is not caught here (`dol_hold_eval.py` recomputes it, DEV-74).

| # | Reading where the text is silent |
|---|---|
| SP-38 | The replay is itself a gate: a mismatch anywhere fails `dolSide`, also where the runs agree. This is what makes PC-HOLD1 FAIL when its planted `hCh` changes no shown key |
| SP-39 | An episode is a maximal run of consecutive disagreeing bars. (2) and (3) are judged on the whole episode; a common start before its end, its first bar included, fails (3), and so does an episode open at the data end. (1) must hold from a bar to the episode's end, so attributed bars are an end part of it. "Live in a pool" = member of the exported near set (live state, d ≤ 6.6); an overflowed near set fails closed |

**Missing hold fields.** When a run lacks an R-148 field the class is NOT RUN with its cause ("SUT-R hold pending" for
SUT-R, DEV-73) and the verdict is INCOMPLETE (exit 3), never PASS. **Side flips.** The report's `side_flip` is
DEV-66's rate under R-142: the share of compared bars whose shown side differs, with the attributed, unattributed and
tail counts, and the bars where the two targets lie on opposite sides of the close. It is report-only; `--tf` and
`--dataset` label it.

**Nothing compared is not a PASS.** A run with no engine bar fails the replay gate. A pair in which neither run ever shows a
target is INCOMPLETE, and so is a run that exports `t5 hCh` but is graded with `--hold r19`.

**Planted control.** PC-HOLD1 (`hCh` off by one on one bar) must FAIL. `--clean` counts as detection only what the
unmodified copy does not show: a newly failed clause, a new unattributed bar at j ≥ 13, or more replay mismatch bars. A
class that is NOT RUN in the copy is no evidence (`not_run_in_clean`), and reports graded with different settings (H, mode,
tail, tolerances, W_cal, whole-file, rule, `--hold`) are an input error.

**S20 probe, synthetic walk (2026-12-22; plumbing, not a P6-S1 result).** SUT-P files written by the S20 probe load as
they are (`t5 …` titles; H, W_cal and the R-93 tuples are read from the plots). A pair at skips 0 and 250 on 2,000
bars of made-up 5m data:

- PC-HOLD1 on both runs against the clean pair: FAILS (detected), one replay mismatch bar per run ("hCh: replay 0,
  exported 1" on bar 1,500). The clean pair against itself: NOT DETECTED (no evidence).
- The replay of one run also flags PC-HOLD2 … PC-HOLD8 (skip 0, 1,500 bars): 95, 76, 16, 161, 182, 180 and 43 mismatch
  bars, against 0 on the clean run.
- The clean pair has 0 replay mismatches and 102 shown-target disagreements in 7 episodes; none is attributed. In all 7
  the two shown targets are not both live in both pools on the last bar (1), and none ends on the first common start (3).
- The same pair on 2,400 bars adds an eighth episode (j 1987-2013) that fails (3) alone. On j 1987 both runs replace
  their target on the same bar, by different ones (the full run's new target is not in the later run's pool); the full
  run changes twice more, both targets are live on the last 21 bars, and the runs meet on the common start of j 2014.

The section below keeps the DEV-56 class. Its `dolSide` row (carried hold state under R-19) applies only with
`--hold r19`; the other rows are unchanged.

## P6-S1 per DEV-56 / DEV-57 (tool 3.0, rule `dev56`)

`--rule` picks the rule: `dev56` (P6-S1 in force), `legacy` (`--legacy`: the superseded DEV-49 / DEV-50 rule, kept for
history and its tests) or `auto` (default): `dev56` whenever either run exports `dolSide` or `leadSide`, else
`legacy`, labelled `rule_in_force: legacy` with a LEGACY note (SP-37). The report's `rule_in_force` says which ran.

| Class | Rule | Gates |
|---|---|---|
| Marker event, state, stop, CRR′ | Struck (DEV-56): `outputs.marker/state/stop/crrP` = `{"status": "OUT OF SCOPE (DEV-56)", "pass": null}`. The fields are not read; DEV-49's attribution and DEV-50's Markers clause never reach a verdict | none (never PASS, never in `failed`) |
| Targets, Dist | R-67 / R-68 unchanged (DEV-50, DEV-52) | tail, 2·H, cap (targets) |
| R-119 (beside R-68) | Every R-68 tolerance τ also read as max(τ, E), q = 1e-10: unit identity max(1e-9·U, q); seed law and n* max(1e-9·U_F,j, 2q); X identity max(1e-9·max(1, X), q + q·(1 + X)/U). `rule.r119` per Dist series: the floored n*, attributed / unattributed counts, `pass`, `differs_from_frozen`, and `floor_binds` (per form the compared bars with E > τ, their count and first j, and the first 50 j of the union) | reported only; the frozen verdict stands |
| "DOL side −1/0/+1 [K2·L4]" (`dolSide`) | A disagreement on j is attributed only as carried hold state: (i) the latest bar i ≤ j where either side's target (`tgtUp`, `tgtDn`: price or presence) differs is attributed by W, P, U or S (every differing side); (ii) `leadSide` agrees on (i, j]; (iii) R-19's hold replayed from i (the run's own DOL side and, where exported, `czCh` / `czChSide` on i; its own `leadSide` and target presence; non-engine bars carry) reproduces both runs' DOL side on (i, j]. Cause `<root>:hold@<j of i>`, root W when every differing side on i is W; the cap exempts W only on later bars j < 13 (a hold carried from a W bar onto j ≥ 13 counts, as R-67's S after W does). No target difference at or before j: unattributed. `rule.lead_diff_equal_targets` lists every bar where the targets agree and `leadSide` differs, with both runs' `leadSide`, atr14, dUp / dDn and pUp / pDn (DEV-57) | tail (≥ 98%, every disagreement), 2·H on the unattributed, cap (non-W ≤ 2% of compared bars j ≥ 13) only with `--whole-file` / `--file-rows`; else `cap_status` NOT APPLICABLE, reported with the break-evens, verdict at best INCOMPLETE (DEV-55) |
| M20 (`rangeQ10`, `rangeQ90`, `covHat`; probe `coneStatus`, the displayed band `q10H`, `q50H`, `q90H`, the ring quantiles `q10Ring`, `q50Ring`, `q90Ring` (needed on both runs, else NOT RUN; DEV-82), `mHg`, `emH`, `nH0..2`, `covN`, `covIn`, `covBelow`, `covAbove`, `fqs` where both runs export them; `--m20-fields` adds more, e.g. a probe band) | Tail-only. Binds only when the later run's `nH0..nH2` are all ≥ W_g = 33·H at the first tail bar j0 and have been since a bar f with j0 − f ≥ N_cov·S + H (S = max(1, round(H/12)) with Pine's round, N_cov = ⌈25·H/S⌉; `--m20-S` overrides S). Else `m20.status` = "PASS (M20 NOT RUN)" with `agree_pct_min` and `last_differing_j` | binding pair: every field ≥ 98% over the tail. `aggregate`: the clause passes only if every binding pair passes and ≥ 1 pair binds per `--sut` |
| Vol percentile (`volPct`), Hys-B (`vState`, where exported) | Tail-only (DEV-47) | ≥ 98% over the tail |
| Draw Score, K4, ETA50 | Unchanged (DEV-48, DEV-53…DEV-55, R-94) | as before |

Verdict: FAIL if any gated class fails; else INCOMPLETE if a precondition, the K4 identity or the DOL side cap is not
met; else "PASS (M20 NOT RUN)" (exit 4) if only the M20 binding is missing; else PASS. The `incomplete` list names
each item ("M20 NOT RUN (...)", "DOL side cap NOT APPLICABLE (...)"). Required fields: the target fields, `tgtUp`,
`tgtDn`, `dolSide`, `volPct`, `rangeQ10`, `rangeQ90`, `covHat`; without `leadSide` in both runs no DOL side
disagreement is attributed (noted). Title map (built in; `--title-map` adds SUT-P probe titles): "DOL side −1/0/+1
[K2·L4]" → `dolSide` (SUT-R's pre-G4 record name `classicSide` is read as `dolSide`), "_p leadSide", "_p czCh",
"_p czChSide", "_p pUp" / "_p pDn" → `pPriorUp` / `pPriorDn`, "Range q10 at H [L2]", "Range q90 at H [L2]", "Range
coverage [R]", "_p q10H", "_p q50H", "_p q90H", "_p EM_H" → `emH`, "_p M_Hg" → `mHg`, "_p nH g0..2" → `nH0..2`,
"_p covN", "_p covIn", "_p covBelow", "_p covAbove", "_p FQS" → `fqs`.

PC-CZ1 with `--clean`: the control is detected when its verdict fails (the DOL side clause), as for the other
controls; `control_outcome` adds the new unattributed target bars as before. (Since 3.1 a clause that the unmodified copy
fails too is no evidence.)

| # | Reading where the DEV-56 / DEV-57 text is silent |
|---|---|
| SP-35 | R-19 hold step: a leading side without a T counts as no leading side; a bar whose leading side is the shown side, or none, ends a challenge ("2 consecutive engine bars"); with no leading side and nothing (or no T) shown, nothing is shown. The replay starts from the run's exported state on i (count 0 when `czCh` is not exported, side = its `leadSide` on i when only `czChSide` is missing). Any mismatch leaves the bar unattributed (fail-closed) |
| SP-36 | M20 "has had it full for n bars" at j0 = j0 − f ≥ n, f the first bar of the run of full-ring bars ending at j0 (the stricter of the two counts; it binds one bar later than the inclusive count). The binding reads only the ring sizes; `covN` on j0 is reported |
| SP-37 | `auto` grades a pair that exports neither `dolSide` nor `leadSide` by the legacy rule (the 162 pre-DEV-56 tests call the default). Such a report says `rule_in_force: legacy` and is not a P6-S1 verdict. A post-S16 SUT-P export has the DOL side plot and no struck plots, and post-G4 SUT-R exports `dolSide`, so neither reaches the legacy path |

**R-119 note (for the architect).** On a file where the seed floor binds (U_F < 0.2 price units), the floored n*
(|D_j| ≤ 2q) comes before the frozen one, while X still differs there by X·|D_j|/U > 1e-9·X. "From n* on, X is
strict", so the floored reading leaves the X differences on [n*_floored, n*_frozen) unattributed: it tightens, not
loosens, that clause (fail-closed; `test_floor_reported_beside_the_frozen_reading` shows it at U = 0.01). The tool
reports it as the ruling reads; the frozen verdict is unaffected.

**Smoke (2026-12-18, plumbing only).** One SUT-R NQ 1h run of 1,600 bars (FAST, `run_plain.py --dump`) against a
slice of itself from row 250 (not a later-start run: every field agrees by construction, so no P6-S1 statistic was
computed and no full / later-start pair was compared). It loaded the post-G4 record names, ran the DOL side class,
the M20 class (NOT RUN: the k = H rings hold 605 of 1,980 values), R-119 (floor binds on 0 bars), `aggregate` and
`--legacy`, in 1.2 s. The Draw Score ring class reads C1 / C4 FAIL on such a slice (its first DS values come from
bars the slice does not hold), as expected for a non-run.

## Inputs

There is one input per run: a `.json` or `.json.gz` file, or a dict. Three shapes are read:

- **SUT-R.** The `run()` dict, or its `sutr_dump`. `records` hold the field names of
  `../ref/README.md` "The per-bar record". `meta` gives H, mode, `inputs.rangeNeeded`, `hc.W_cal` and `firstTime`,
  and `meta.skip` gives the start offset. A later-start SUT-R run is `run(..., skip=s)` (ECR-1).
- **PineTS** (`run_pinets.mjs --out`, probe appended). `plots` are keyed by the README titles and mapped to field
  names by `TITLE_TO_FIELD` plus `--title-map` (a JSON file {title: field}); a plot without a title there is read
  under its own name. The probe's R-93 tuples arrive flattened ("Probe export contract" below) and are rebuilt by
  `unflatten_r93`. The export also has `times` and `meta.skip`. Na is `null`. H and mode come from the command line.
- **A plain `{field: [values]}` mapping.**

Any of them may carry `ohlc`: the run's own bars as `{time, open, high, low, close}` lists (or a list of bar dicts;
`openTime` is read as time). Without it, `--ohlc` / `ohlc=` gives the data file (CSV with a header, JSON, a DataFrame
or a column mapping), and its row of the earlier run's bar 0 comes from `--ohlc-offset`, else the earlier run's first
bar time, else its `meta.skip`. The later run's bars must equal the earlier run's [d, N) and the bar times must
increase; `meta.firstTime` of each run, when present, must be its first bar's time.

**Fields read:**

| Purpose | Fields |
|---|---|
| The P6-S1 outputs | `markEvt` (plot 2), `sgState` (plot 1), `stop` (plot 11), `crrP` (plot 12), `tgtUp`, `tgtDn`, `dUp`, `dDn` (plots 3-6) |
| R-65 attribution | `reasonCode` (plot 17), `vState` (`_p Hys-B`), `coneStatus` (`_p cone status`) |
| R-67 (per side Up / Dn) | `r67T*`, `r67C*`, `r67K*` (the selection inputs), `r67Near*` and `r67NearOvf*` (the near set); per bar `r67Dec`, `r67DecOvf`, `r67ReRan`, `r67EjRan` (README rows 115-133, R-93) |
| Units | `atrE` (R-67 U); the distance plots' unit (`atr14` for `dUp` / `dDn`; `atr200` or `atrE` by role) |
| R-68 production bar | `engine` when present (the persist plots carry the last engine bar's value) |
| Identity checks | `dsUp`, `dsDn` (plots 7-8), `k4On` (plot 18) |
| DEV-53 ring class (R-94) | `etaStarUp`, `etaStarDn` (η* of the engine bar), `engine`, `dUp`, `dDn`; `priorCell` or `meta.priorStatic` (C2's static clause); `meta.dsCount` |
| ETA50 (R-94) | `eta50Up`, `eta50Dn` (bars; 999 = "> 120") |

The R-93 tuples are read by position: a selection input is (kind, keyTk, formT, wS, state, price, src), a near-set
member (src, kind, state, price), a decision record (kind, keyTk, formT, rule, q, u), the same order as
`sutr_engine.R67_*_FIELDS` (a test asserts it). A selection input may carry three optional trailing elements no
export writes yet: the arrival time aT and the zone's original range oTop, oBot (SP-20, CR-1).

**Probe export contract** (a numeric-plot export such as PineTS `plots`; SUT-R exports tuples natively). Field
names are the plot titles after `TITLE_TO_FIELD` / `--title-map`:

| Tuple field | Flattened plots |
|---|---|
| selection input F (`r67TUp`, `r67CUp`, `r67KUp`, `r67TDn`, `r67CDn`, `r67KDn`) | `F.kind`, `F.keyTk`, `F.formT`, `F.wS`, `F.state`, `F.price`, `F.src` (optional `F.aT`, `F.oTop`, `F.oBot`); `F.kind` na = no input |
| near set F (`r67NearUp`, `r67NearDn`) | `F.<k>.src`, `F.<k>.kind`, `F.<k>.state`, `F.<k>.price` for k < `r67NearN<side>`; `r67NearOvf<side>` = 1 means overflowed (read as unrecorded) |
| decision records `r67Dec` | `r67Dec.<k>.kind`, `.keyTk`, `.formT`, `.rule`, `.q`, `.u` for k < `r67DecN`; `r67DecOvf` = 1 means overflowed |

A member count above the plots present is an input error. The integer elements (kind, keyTk, formT, wS, state, src,
rule, aT) are read as integers, the rest as floats.

**S16b probe fields** (`apex/APEX_TESTS/phase5/probes/S16_t5_probe.pine`, BUILD_PLAN S16 "Tools work"; ARCH §20.2
R-106 items 8 and 9, R-113; DEV-56 §1.3, DEV-57 §1.3). They are plain numeric plots, one row per chart bar, with the
engine state after the bar (var state: a bar that is not an engine bar repeats the last engine bar's). S20 moves these
titles into `contracts/apex.json`:

| Plot title | Value | While the ring is not calibrated |
|---|---|---|
| `t5 engine` | 1 on an engine bar (`barstate.isconfirmed and dataOK`), else 0 | — |
| `t5 leadSide`, `t5 czCh`, `t5 czChSide` | M17's leading side (MATH F-31) and R-19's challenger count and side | — |
| `t5 pUp`, `t5 pDn` | M17's priors of T₊ / T₋ (`pPrior`; the values `leadSide` compares with the 1e-6 margin) | na when the side has no target |
| `t5 dUp`, `t5 dDn` | the distances of T₊ / T₋ in ATR (`dAtr`) | na when the side has no target |
| `t5 m20 st`, `t5 m20 stRaw` | M20's cone status (§01 `CS_*`) and the n_eff class before the cap | always a value (NONE's code before the first engine bar) |
| `t5 m20 q10H`, `t5 m20 q50H`, `t5 m20 q90H` (read as `q10Ring`, `q50Ring`, `q90Ring`, DEV-82) | the Hazen q10 / q50 / q90 of R_{H,g} in ATR units | **a value** as soon as R_{H,g} holds one element, whatever the status (NONE, U0, PROVISIONAL, NORMAL); na only while the tercile g is na or the ring is empty. A value does not mean "calibrated": read the status and the ring sizes (this is why Phase 6 parity sees q·H where SUT-R holds na, `phase6/parity/README.md`) |
| `t5 m20 M_Hg`, `t5 m20 EM_H` | M_{H,g} (ATR units; na like q50H) and EM_H (price; the model fallback 0.42156·√H·A while the ring is short, R-37) | M_Hg as q50H; EM_H always a value once ATR14 exists |
| `t5 m20 nH0`, `t5 m20 nH1`, `t5 m20 nH2` | the sizes of the three k = H rings (full at W_g = 33·H) | the current size (0 upward) |
| `t5 m20 nCov`, `t5 m20 nIn`, `t5 m20 nBel`, `t5 m20 nAbv` | the coverage ring's scored origins (≤ N_cov) and its inside / below / above counts | 0 upward |
| `t5 m20 FQS` | FQS (K1, 0-100) | na while g is na |
| `t5 m20 H`, `t5 m20 WG`, `t5 m20 S`, `t5 m20 Ncov` | H, W_g = 33·H, S = H_SP, N_cov = ⌈25·H/S⌉: R-106 item 8's length condition (every k = H ring full, and full for ≥ N_cov·S + H bars, at the tail start) reads these with the ring sizes | — |
| `t5 k4On` | M21's K4 gate state (O1 at H) | 0 |
| `t5 reachUp`, `t5 reachDn` | the Reach values: `pDispUp` / `pDispDn` while the side's target exists, `k4On` holds and clause (g) holds for the side's bucket | na |
| `t5 CAL_W`, `t5 CAL_WBLK` | M21's calibration window and block length (R-113: Custom raised to 100·H) | — |

`vState` defaults to the exported codes of ARCH §20.2 R-73 (WARMUP −1, COMPRESSED 0, NORMAL 1, EXPANDED 2; the
built S9 constants), `coneStatus` to SUT-R's numbers (NONE 0, U0 1, PROVISIONAL 2, NORMAL 3). A probe that numbers
them differently passes `--vstate-block` / `--cone-allowed`, or `Codes(...)`. The kind and source numbers are R-50's
(`sutr_types`), the same in SUT-R and SUT-P.

**Target roles.** Each target field has a role: `price` (R-67 on the selection inputs of a side: +1 `tgtUp`, −1
`tgtDn`), `swept` (the j − 1 lag of a price plot), or `dist` (R-68 on abs(P − C)/U with its side's price plot and a
unit: `dUp` / `dDn` use ATR14, ARCH §13.6 5). The defaults cover `tgtUp`, `tgtDn`, `dUp`, `dDn`; `--role` adds or
replaces one (a probe's "Swept DOL Price" is `--role swUp=swept:tgtUp`). Prices are evaluated first, then swept, then
distances; a price plot a role names but `--target-fields` leaves out is evaluated, not reported.

With the default target rule and a non-empty `--target-fields`, the R-93 fields and OHLC are required (input error
otherwise). `--target-fields ""` or a custom `target_hook` needs neither.

**Alignment.** The offset d is the later run's start minus the earlier run's start, in chart bars. It is read from
`--offset`, else from `meta.skip` of both runs, else from the bar times. When both runs carry times, every compared
bar's time is checked. T0 is bar d's open time.

**How the later run must be made.** The harness's `--skip` semantics apply: chart bars [s, N), with the HTF and
lower-TF series keeping their earlier history. SUT-R: `run(..., skip=s)`.

## What it computes

Bars are indexed in the earlier run (i). The later run's bar is j = i − d. The compared bars are [d, N), and the
tail window is the last `--tail` of them.

For each output series:

| Item | Meaning |
|---|---|
| Disagreement | The harness's `same()` fails: relative 1e-9 of max(1, \|a\|, \|b\|), and na equals na |
| Tail gate | Agreement over the tail is ≥ 98%. Every disagreement counts, attributed or not. The share is compared exactly as a fraction |
| `bars_to_converge` | Last disagreeing bar + 1 − d. It is reported for all disagreements, for the attributed ones and for the unattributed ones |
| Strict gate | The unattributed `bars_to_converge` is ≤ 2·H |
| Cap gate (target prices, swept) | R-67: attributed disagreements other than W ≤ 2% of the compared bars with j ≥ 13, as an exact fraction |
| Attributed disagreements | Reported separately: count, `bars_to_converge`, episodes, longest episode, causes, and the same per cause. Not gated, except through the tail and the cap |

An output passes when every one of its series passes.

**Attribution, R-65 / DEV-49** (readings SP-1 … SP-15 in `../ref/notes/start_point.md`):

| Output | Attributed when |
|---|---|
| Marker event at e (q = e in FAST, e − 1 in BALANCED) | **Either** the run without that marker shows plot 17 = N0, N5, N7, N8, N15, N16 or N19 on q or on e; **or** the runs differ on q or on e in Hys-B being in or out of {EXPANDED, WARMUP}; **or** they differ there in the cone status being allowed or not by "Range needed"; **or** (R-67, from S14) on q or e the target of the marker's side disagrees and that disagreement is attributed by P, U or S. N18 never attributes |
| State on t | A marker-event disagreement lies in [t − H − 1, t] |
| Stop and CRR′ on t | Either run is LIVE on t (plot 1 ≠ 0), **and** a marker-event disagreement lies in [t − H − 1, t] |
| Target prices | R-67 below |
| ATR-unit distances | R-68 below |

For the windows, every bar before the later run's first bar counts as a marker-event disagreement. So a state
disagreement on t ≤ d + H is always attributed, and so is a stop or CRR′ disagreement there while a run is LIVE.

**Attribution, R-67** (target prices; DEV-50 as corrected by DEV-52). A disagreement on later bar j is attributed
only by:

| Cause | Attributed when |
|---|---|
| W | j < 13 |
| P | a selection input (T, C or K) of either run on j or j − 1, on the plot's side, with wS < T0, that (i) has no member of the other run's near set on that bar equal on (src, kind, price, state), never on the key, and (ii) is live by the holding run's own bars from its arrival (or that run's first bar) to j: no trade-through of a point level, no delivery at CE of a zone. A chart-sourced input with wS < T0 held by the later run is a defect, never P |
| U | a recorded R-53 decision of one run on bar t (ejection q > 15·u; registry or park re-entry q ≤ 10·u) that the other run, which ran the same pass and recorded no such decision, would not take with its own unit on the same q; both runs' exported atrE equal the recomputed ones and u equals the decider's atrE (1e-9). The object is then a cause on every bar from t where it is a selection input of either run, while the run that kept it still holds it |
| S | ≤ 2 bars after a W, P or U bar of the same episode; never from an S bar |
| Swept | "Swept DOL Price" on j is attributed iff its price plot on j − 1 is (`lag:` + that cause) |

Fail-closed: an overflowed near set or decision list attributes nothing through that read. Precedence: W, then P,
then U, then S.

**Attribution, R-68** (seed-law class, X = abs(P − C)/U). Where the side's target disagrees, X takes its verdict
(`target:` + the price's cause, or unattributed). Where it agrees, X is attributed (`seed`) iff on the production bar
e (the last engine bar ≤ i, the same in both runs):

- in each run U recomputed from OHLC equals the exported unit (1e-9 relative) and X = abs(P − C_e)/U within
  1e-9·max(1, |X|);
- Δ_j = U_L − U_F follows Δ_j = α·Δ_(j−1) within 1e-9·U_F (α = 13/14 from later bar 14 for ATR14, 0.995 from bar
  200 for ATR200; atrE by its active branch, which must be the same in both runs on e and e − 1);
- j < n*, n* = the first later bar with |Δ| ≤ 1e-9·U_F, and n* ≤ the ceiling (324 for ATR14, 4,793 for ATR200).

n*, α, the ceiling, the `seed` count and why each unattributed bar failed are reported.

**Readings of R-67 / R-68 where the text is silent** (kept here because `../ref/notes/start_point.md` belongs to
another role; CR-3 asks to copy them there):

| # | Reading |
|---|---|
| SP-16 | P(i) presence compares the price with the harness `same()` (1e-9 of max(1, \|a\|, \|b\|)) and src, kind, state exactly. An empty recorded near set means absent |
| SP-17 | "Chart-sourced" = src SWING, SWING_INT, RANGE or IMB, or kind RNG_H / RNG_L, or wS < formT (R-93: only a chart swing or chart FVG has its window start before formT). A defect input is skipped and counted (`stats.defect_reads`, `chart_prestart_defects`); another input on the same bar may still give P |
| SP-18 | Fail-closed works per read: an overflowed near set disqualifies the inputs whose (i) test reads it; an unrecorded decision list of either run on t disqualifies every U on t; an overflowed keeper near set gives no U on that bar |
| SP-19 | P reads all three slots of both runs, on the side of the plot's role (side 0 = both), on j and on j − 1 |
| SP-20 | The export has no arrival time, so (ii) is checked from the first bar after formT (or after aT when the tuple carries it), or the run's first bar if later, to j inclusive. This is a superset of the bars after arrival for window levels (R-11: untraded inside their own window), chart swings (the pivot bar is the window's extreme) and chart FVGs (the third candle is the bar after formT). Points: strictly beyond the price by the bar's high (side +1) or low (−1). Zones: with oTop / oBot, delivered when the bar reaches CE (δ = 0.5); without them, beyond the held near edge, which fails closed after a partial fill (DOL Z4). Known fail-closed cases: an HTF FVG (its middle-candle chart bars come after formT), the NR7 freeze bar, a void-merged chart FVG |
| SP-21 | U: the deciding run A has a record (rule, q, u) on t; the other run B has no record with that rule for the same (kind, keyTk), formT ignored; both ran the pass (`r67ReRan` for rule 1; `r67EjRan` for rules 2 and 3); the outcome flips with B's exported atrE on t. The keeper is B for an ejection, A for a re-entry. B's evaluation of the object is not exported; it is presumed when B ran the pass, and the keeper condition bounds it (ARCH issue AI-2) |
| SP-22 | U cause bars start on t itself (the export is written after the decision, E10 after E6). "Still holds" = the key is a selection input of the keeper (either side) or its near set on that side has a member equal on (src, kind, price), any state. The cause ends at the first such bar where the keeper's recorded near set lacks it |
| SP-23 | S counts from the same plot's W, P and U bars: S on i when i − 1 is a base bar, or i − 1 disagrees and i − 2 is a base bar |
| SP-24 | The cap applies per price and swept plot (S and `lag:` of a non-W cause count). The distance plots have no cap: R-68 names the tail and 2·H gates only, and their `target:` verdicts are capped on the price |
| SP-25 | R-68 on the persist plots: all four conditions are read on the production bar e; the identity tolerance is the fixed harness 1e-9 (not `--tol`); the law uses the exported units; n* not reached in the data fails closed; atrE's ceiling is 4,793 once the ATR200 branch is active in either run before n*, else 324. W does not apply to the distances: a distance disagreement with j < 13 and an agreeing target stays unattributed (AI-3) |
| SP-26 | The marker clause reads the price plots of the targets output whose role side is the marker's side (or 0); only P, U and S count (not W, not a `target:` verdict) |
| SP-27 | Units: TR = ta.tr(true) (a run's first bar: high − low); RMA(n) seeded with the SMA of the first n TRs (ATR14 first on run bar 13, ATR200 on 199); atrE = A while ATR200 is na, else max(A, ATR200) (R-53). Unit equality is 1e-9 relative without a floor (`rel_eq`) |
| SP-28 | Fail-closed on the export's own consistency (R-93 "n, the member count", "m, all decisions on t"): a near set or decision list whose count field (`r67NearN*`, `r67DecN`) differs from its filled slots, or that holds a member / record with a missing or na element, is read as unrecorded. A count field the dump does not carry is not checked (verifier round 2) |
| SP-29 | An input whose kind, state, price or src is na never gives P (`stats.unreadable_reads`); a later-run input whose kind, src, wS or formT is na is read as chart-sourced (a defect, never P); wS na (None or NaN) is "no window start" (verifier round 2) |
| SP-30 | U's object is the decided object (kind, keyTk) formed no later than the decision bar t (formT ≤ time[t]): a later object that reuses the key ticks is a new object and does not carry the cause; the keeper's "still holds" test reads the same identity (verifier round 2) |
| SP-31 | ETA50's "otherwise identical" is gated: a disagreement on a bar where neither Target σ nor Dist σ disagrees is an identity breach and fails the series, even inside 2·H (critic round 2) |
| SP-32 | C2 compares η* with the formula at 1e-9 relative (`rel_eq`, no floor); na equals na. Both runs are checked on every engine bar, both sides (critic round 2). On a PineTS 0.13.1 run the formula is evaluated through that version's number storage (`pinets_store.py`, DEV-80); the tolerance is the same, and the count against the plain formula is reported as `mismatches_plain_formula` |
| SP-33 | DS on a bar that is not an engine bar carries the last engine bar's value (the record's PERSIST kind, ARCH §4.3 V5); the ring evicts by bar index, not by engine bars (critic round 2) |
| SP-34 | DOL §9's tv9_fix count differs from raw only when the ranked value is not itself in the ring; the own slot always is, so in C1 / C4 a raw / tv9 split can arise only from a slot whose presence differs. It is reported, never attributed (critic round 2) |

**Identity checks:**

- **Draw Score**, DEV-53 ring class (ARCH §20.2 R-94), when both runs export η*, the engine flag and the distances
  (`--ring auto`), or always with `--ring on` (input error if a field is missing; Phase 6 passes it). F is the
  earlier run, L the later one; a ring slot (u, σ) is present when u ≥ 513 by the run's own count, u is an engine bar
  and η*σ,u is not na.
  - **Σ**: the later bars u ≥ 513 where Target σ disagrees and R-67 attributes it P, U or S (never W, never a
    seed residue in d).
  - **C1**: each run's exported DS equals the brute force over its own η* (window [t − 499, t], DS from bar 513 on
    an engine bar whose own slot is present, na below 100 values, round half up), with the run's own count form:
    `--ds-count`, else `meta.dsCount`, else tv9_fix for a SUT-R run, else raw (B2 on PineTS). A mismatch that the
    other form would match is reported as `raw_tv9_split` (R-72 class (c)) and still fails C1.
  - **C2**: η* equals ref_s10_prior's formula at the run's own d (`dUp` / `dDn`) on every engine bar, lvr recomputed
    from OHLC from the run's first bar, the prior cell's static clause from `--prior-static`, `meta.priorStatic` or
    the exported `priorCell` (unknown fails closed).
  - **C3**: R-67's verdict on both target prices passes.
  - **C4**: the brute force over the hybrid ring (L's slots, with F's η* and presence on Σ slots), in F's count form,
    equals F's exported DS on every compared bar: the tail, or later bars j ≥ `--ds-from` (BUILD_PLAN's b).
  - Verdict: pass iff C1-C4 hold; then every DS difference is attributed `ring:Σ@u` (the tool asserts it lies within
    499 bars after a Σ slot). Otherwise the DS series fails. With `--ring off`, or under `auto` without the fields
    (a note says so), W9's strict identity on the tail applies (VP W9, DEV-3).
- **ETA50** (R-94 / DEV-53; `--eta50 auto|on|off`, `auto` runs it when both runs export `eta50Up` / `eta50Dn`). Where
  Target σ disagrees, ETA50σ takes that verdict; otherwise where Dist σ disagrees, the distance's verdict;
  otherwise it must be identical. Gated as a P6-S1 series (tail, 2·H) plus 0 identity breaches; reported under
  `eta50`. First touch is not compared: ARCH §8.5 evaluates it on the last bar only, where the target and distance
  verdicts above already decide it.
- **"K4 gate on"** must be identical there, but only where the later run holds ≥ 2·W_cal + H + 513 bars before the
  window. Otherwise the check is NOT RUN: the agreement and the last differing bar are reported, and it is never
  counted as passed (DEV-48).

**Preconditions.** The P6-S1 procedure needs ≥ W_cal + H + 513 bars after the later start, and the tail needs its
full `--tail` bars. When either is unmet, or W_cal is unknown, the run is INCOMPLETE, unless something already
failed.

**Planted controls** (R-67, DEV-52). `control_outcome(control, clean)` (CLI `--clean`) reads two reports made at the
same file and skip (same offset and compared range, else input error). A control FAILS (is detected) when its
verdict fails on a clause that the unmodified copy passes, when a target plot has an unattributed disagreement with
j ≥ 13 on a bar where the unmodified copy's report has none, or when it has more R-142 replay mismatch bars. A control
that fails only as its copy does is reported NOT DETECTED (3.1; before, any failing verdict counted). The 2·H allowance never passes a control. The tests exercise synthetic analogues of a
`bar_index`-parity schedule (PC-1 / PC-5), a phantom pre-start chart level (PC-3) and a sticky level (PC-HD8); each
FAILS while its clean twin PASSES.

## Output (`--out`)

The report is strict JSON (NaN is written as `null`). It holds:

| Key | Content |
|---|---|
| `params` | Offset, compared range, H, 2·H, mode, Range needed, W_cal, tail, the attribution code sets, the target fields and roles, T0 |
| `preconditions` | The P6-S1 length and tail checks above |
| `outputs` | Per output (`marker`, `state`, `stop`, `crrP`, `targets`) a `series` entry per field, each with `compared`, `mismatches`, `agree_pct`, the `tail_*` items, `bars_to_converge_all`, `attributed` (`n`, `bars_to_converge`, `episodes`, `longest`, `first`, `last` (i and j), `causes`, `by_cause`), `unattributed` (the same items without causes; for target fields also every unattributed `j`), `converge_pass`, `gates` (`cap`: `non_W`, `compared_j13`, `share`, `limit`, `pass`) and `pass`. Target series add `rule`: R-67 diagnostics (`T0`, `stats`, `u_objects`, `u_rejected`, `chart_prestart_defects`, `unit_mismatches`) or R-68's (`unit`, `alpha`, `law_from`, `n_star`, `ceiling`, `seed_n`, `unattributed_why`). With `--details N` the series also lists its first N disagreements with the earlier and later values, the cause and its detail (the P input, the U decision, the marker parts) |
| `identity` | `drawScore` (`rule`: the DEV-53 ring class or W9; per DS field `compared`, `mismatches`, `attributed_ring`, `unattributed`, `last_unattributed`; `ring`: counts, C1-C4 with their first mismatches and `raw_tv9_split`, `sigma`, `last_sigma_j`, `attributed`, `pass`; or `status` NOT RUN and `why`) and `k4On` (with `status` PASS, FAIL or NOT RUN, and `why_not_run`) |
| `eta50` | Per ETA50 field a series entry as above plus `identity_breaches` and `identity_breach_first_j` |
| `notes` | Checks not run under `auto` (the ring class, ETA50) |
| `report_only` | Statistics for `--report-fields`, ungated |
| `target_rule`, `target_rule_final` | `R-67/R-68 (DEV-50, DEV-52)` and true (a custom hook: its docstring and null) |
| `control` | With `--clean`: `detected`, the new unattributed j per target plot, both verdicts, `newly_failed_clauses`, the replay mismatch bars of both, `status` |
| `failed`, `incomplete`, `verdict` | The gated checks that failed, the unmet conditions, and the verdict |

**How to use it for P6-S1 (Phase 6, not now):**

1. Run SUT-P through `repaint_test.mjs --mode start` with `--keep`, or `run_pinets.mjs --skip` with the probe, to
   get the two exports and the bars. The skips are 250, 1,000 and the prime 1,009 (R-67).
2. Run SUT-R from the full history and with `skip` 5,000, 20,000 and the prime 5,003, and dump each with
   `sutr_dump(..., candles=...)` or `../ref/tests/run_plain.py --dump PATH --later-start S`. Offset 20,000 needs a
   file longer than 20,000 + 10,573 bars (BTC 1h; not ES 5m or NQL 1h), and on ES 5m / NQL 1h the K4 identity is
   NOT RUN at 5,000 and 5,003, so those pairs end INCOMPLETE (`../ref/notes/followups.md` §4 item 9).
3. Pass each (earlier, later) pair to the checker with `--ring on` (and `--ds-from b` for a BUILD_PLAN gate). For each planted control, run it and its unmodified copy at the
   same file and skip, then the control with `--clean` on the copy's report.

"The larger start offset" of DEV-3 is the later run's start, so `bars_to_converge` counts from d.

## Known limits and change requests

- **CR-1 (R-93 export):** the selection-input tuple has no arrival time and no zone range, so P(ii) starts after
  formT and tests a zone on its held near edge (SP-20); both only fail closed. Adding aT and oTop / oBot as trailing
  elements would let the tool test R-67's wording exactly; the reader already accepts them.
- **CR-2 (dumps):** done: `sutr_dump(candles=...)` and `../ref/tests/run_plain.py --dump` write the bars.
- **CR-3 (notes):** copy SP-16 … SP-30 into `../ref/notes/start_point.md`, whose ECR-2 and target-placeholder
  entries are now done.
- **G6 open items (DEV-56 / DEV-57):** (a) closed: the S20 probe's titles are built in;
  (b) closed: the runner maps exits 4 and 5 and the `incomplete` items, and passes `--ohlc`, `--file-rows` (the N of
  DEV-54's binding pairs) and `--sut`; (c) DEV-55's
  NOT APPLICABLE reading of the target tail and cap on non-whole-file pairs is not applied to the target series
  (only to the DOL side cap, as the G6 task asks); (d) `test_start_point_check.py`'s three CLI tests call the
  default rule on pre-DEV-56 fixtures, which is why `auto` keeps the legacy fallback (SP-37): passing `--legacy`
  there would let `auto` be removed; (e) the R-119 n* note above.
- **CR-4 (S20 probe):** done: the probe exports η*₊ / η*₋, the engine flag, ETA50 per side, the flattened R-93 tuples
  and the R-148 hold fields.
- **CR-5 (R-148):** "the first engine bar where both runs start a new hold": SP-39 counts a common start on the
  disagreement's own first bar, so such an episode (the eighth above) stays unattributed. If only starts after the first
  bar were meant, its last 21 bars would be hold phase. The tool keeps the stricter reading; a ruling before P6-S1 is
  read would settle it.

## explain_c4c5.py

Says whether a FAIL of `check_stress.py` in C4 d or C5 has the cause that VALIDATION_PLAN DEV-102 d names (C4 d: the check's 14-bar ATR is one tick on a
flat market; C5: 10% of the earlier moves of the same volatility third went that far, which is what an 80% range must show). The FAIL stays a FAIL. Exit 0: named cause, 1: a finding, 2: nothing to read.
Tests with planted faults: `tests/test_explain_c4c5.py`.
