# Phase 6 tools

| File | What it does | Contract |
|---|---|---|
| `start_point_check.py` | the start-point checker for P6-S1 / VP-R3 / AC-5 (OFFLINE_TOOLCHAIN T5) under the R-65 attribution rule | ARCH §20.2 R-65; VALIDATION_PLAN §3.4 P6-S1 as amended by DEV-3, DEV-48 and DEV-49; §1.3 as amended by DEV-47 |
| `tests/test_start_point_check.py` | 57 unit tests on hand-built synthetic records: every attribution branch and the boundaries | — |

**Preparation only.** VALIDATION_PLAN is frozen (`../prereg.sha256`) and P6-S1 is a pre-registered statistic. Do not
run the checker on real SUT-R or SUT-P output before Phase 6 reads P6-S1. The tests use synthetic records only.

> **TODO: target rule.** The S9 milestone T5 ruling for the target plots was **not in ARCH** when this tool was
> started (2026-12-11). While the tool was being finished, it was being written into ARCH §20.2 as R-67, R-68 and
> R-69, with VALIDATION_PLAN DEV-50 to follow (uncommitted at the time):
> - **R-67:** typed provenance attribution for the target prices (causes W, P, U, S), fail-closed, with a 2% cap,
>   planted controls and the prime skips 1,009 / 5,003.
> - **R-68:** a seed-law class for ATR-unit float plots such as the distances.
>
> This tool does not implement them. `attribute_targets()` in `start_point_check.py` is a placeholder for R-65's
> unchanged strict 2·H rule: no target disagreement is attributed. Every report says so (`target_rule`,
> `target_rule_final: false`; the summary prints "PLACEHOLDER").
>
> To implement the ruling:
> 1. Implement it in that one function. It returns the attributed bars and any extra gates, such as the cap. The
>    prices are evaluated first, and their results are in `c.target_results`, so a distance plot can take its
>    side's price verdict (R-68).
> 2. Set `TARGET_RULE` and `TARGET_RULE_FINAL`.
> 3. Add the ruling's tests.
>
> R-67 and R-68 also need per-bar exports that SUT-R does not record yet: the selection inputs, a near-set per side,
> the decision records, ATR200 and OHLC (`../ref/notes/start_point.md` ECR-2).

## Usage

```bash
PY=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/apexvenv/bin/python
$PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_check.py -v

# two runs of one system on the same data; the later run starts d bars later
$PY -I apex/APEX_TESTS/phase6/tools/start_point_check.py EARLY.json LATE.json.gz \
    [--offset D] [--H 60] [--mode FAST|BALANCED] [--range-needed "Provisional allowed"|Full] [--w-cal 10000] \
    [--tail 1000] [--min-agree 0.98] [--tol 1e-9] [--target-fields tgtUp,tgtDn,dUp,dDn] \
    [--vstate-block=-1,2] [--cone-allowed 2,3] [--report-fields volPct,vState] [--no-identity] \
    [--details 20] [--out REPORT.json] [--quiet]
```

Exit codes:

| Code | Meaning |
|---|---|
| 0 | PASS |
| 1 | FAIL: a gated check failed |
| 2 | input error |
| 3 | INCOMPLETE: nothing failed, but a precondition is not met or the K4 identity is NOT RUN, so the run cannot pass |

From Python:

```python
import sys; sys.path.insert(0, 'apex/APEX_TESTS/phase6/tools'); import start_point_check as S
rep = S.check(early, late, offset=1000, H=60, mode='FAST', w_cal=10000)   # early / late: paths or dicts
print(S.summary(rep))
```

`S.sutr_dump(out, skip, path)` writes a SUT-R `run()` output in the shape the checker reads. It keeps the meta H,
mode, inputs and hc, and adds the start offset as `meta.skip`.

## Inputs

There is one input per run: a `.json` or `.json.gz` file, or a dict. Three shapes are read:

- **SUT-R.** The `run()` dict, or its `sutr_dump`. `records` hold the field names of
  `../ref/README.md` "The per-bar record". `meta` gives H, mode, `inputs.rangeNeeded` and `hc.W_cal`, and
  `meta.skip` gives the start offset.
- **PineTS** (`run_pinets.mjs --out`, probe appended). `plots` are keyed by the README titles and mapped to field
  names by `TITLE_TO_FIELD`. The export also has `times` and `meta.skip`. Na is `null`. H and mode come from the
  command line.
- **A plain `{field: [values]}` mapping.**

**Fields read:**

| Purpose | Fields |
|---|---|
| The P6-S1 outputs | `markEvt` (plot 2), `sgState` (plot 1), `stop` (plot 11), `crrP` (plot 12), `tgtUp`, `tgtDn`, `dUp`, `dDn` (plots 3-6) |
| Attribution | `reasonCode` (plot 17), `vState` (`_p Hys-B`), `coneStatus` (`_p cone status`) |
| Identity checks | `dsUp`, `dsDn` (plots 7-8), `k4On` (plot 18) |

`vState` defaults to the exported codes of ARCH §20.2 R-73 (WARMUP −1, COMPRESSED 0, NORMAL 1, EXPANDED 2; the
built S9 constants), `coneStatus` to SUT-R's numbers (NONE 0, U0 1, PROVISIONAL 2, NORMAL 3). A probe that numbers them differently passes `--vstate-block` / `--cone-allowed`, or `Codes(...)`.

**Alignment.** The offset d is the later run's start minus the earlier run's start, in chart bars. It is read from
`--offset`, else from `meta.skip` of both runs, else from the bar times. When both runs carry times, every compared
bar's time is checked.

**How the later run must be made.** The harness's `--skip` semantics apply: chart bars [s, N), with the HTF and
lower-TF series keeping their earlier history. SUT-R's `run()` has no such option yet
(`../ref/notes/start_point.md` ECR-1).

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
| Attributed disagreements | Reported separately: count, `bars_to_converge`, episodes, longest episode, causes. They are not gated, except through the tail |

An output passes when every one of its series passes.

**Attribution** (R-65 / DEV-49, as written; the readings where the text is silent are SP-1 … SP-14 in
`../ref/notes/start_point.md`):

| Output | Attributed when |
|---|---|
| Marker event at e (q = e in FAST, e − 1 in BALANCED) | **Either** the run without that marker shows plot 17 = N0, N5, N7, N8, N15, N16 or N19 on q or on e; **or** the runs differ on q or on e in Hys-B being in or out of {EXPANDED, WARMUP}; **or** they differ there in the cone status being allowed or not by "Range needed". N18 never attributes |
| State on t | A marker-event disagreement lies in [t − H − 1, t] |
| Stop and CRR′ on t | Either run is LIVE on t (plot 1 ≠ 0), **and** a marker-event disagreement lies in [t − H − 1, t] |
| Targets | `attribute_targets()`: the strict placeholder above |

For the windows, every bar before the later run's first bar counts as a marker-event disagreement. So a state
disagreement on t ≤ d + H is always attributed, and so is a stop or CRR′ disagreement there while a run is LIVE.

**Identity checks:**

- **Draw Score** must be identical on the tail window (VP W9, DEV-3).
- **"K4 gate on"** must be identical there, but only where the later run holds ≥ 2·W_cal + H + 513 bars before the
  window. Otherwise the check is NOT RUN: the agreement and the last differing bar are reported, and it is never
  counted as passed (DEV-48).

**Preconditions.** The P6-S1 procedure needs ≥ W_cal + H + 513 bars after the later start, and the tail needs its
full `--tail` bars. When either is unmet, or W_cal is unknown, the run is INCOMPLETE, unless something already
failed.

## Output (`--out`)

The report is strict JSON (NaN is written as `null`). It holds:

| Key | Content |
|---|---|
| `params` | Offset, compared range, H, 2·H, mode, Range needed, W_cal, tail, the attribution code sets, the target fields |
| `preconditions` | The P6-S1 length and tail checks above |
| `outputs` | Per output (`marker`, `state`, `stop`, `crrP`, `targets`) a `series` entry per field, each with `compared`, `mismatches`, `agree_pct`, the `tail_*` items, `bars_to_converge_all`, `attributed` (`n`, `bars_to_converge`, `episodes`, `longest`, `first`, `last` (i and j), `causes`), `unattributed` (the same items, no `causes`), `converge_pass`, `gates` and `pass`. With `--details N` the series also lists its first N disagreements, with the earlier and later values, the cause and the marker detail (q, e, which run lacks the marker, codes, V parts) |
| `identity` | `drawScore` and `k4On` (with `status` PASS, FAIL or NOT RUN, and `why_not_run`) |
| `report_only` | Statistics for `--report-fields`, ungated |
| `target_rule`, `target_rule_final` | The target rule in force, and whether it is final |
| `failed`, `incomplete`, `verdict` | The gated checks that failed, the unmet conditions, and the verdict |

**How to use it for P6-S1 (Phase 6, not now):**

1. Run SUT-P through `repaint_test.mjs --mode start` with `--keep`, or `run_pinets.mjs --skip` with the probe, to
   get the two exports. The skips are 250 and 1,000 (P6-S1), plus the prime 1,009 if R-67 is committed.
2. Run SUT-R from the full history and from offsets 5,000 and 20,000 (plus 5,003 under R-67), once ECR-1 exists.
3. Pass each (earlier, later) pair to the checker.

"The larger start offset" of DEV-3 is the later run's start, so `bars_to_converge` counts from d.
