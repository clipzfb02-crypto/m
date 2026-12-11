# Start-point checker (P6-S1 / VP-R3 / AC-5): notes

**Tool:** `../../tools/start_point_check.py` (version 1.0). **Tests:** `../../tools/tests/test_start_point_check.py`
(57 tests, synthetic records only). **Usage:** `../../tools/README.md`.

**Written from:**
- ARCH §20.2 R-65, R-31, R-39, R-47, R-49; ARCH §12.2-§12.3 and §13.6.
- VALIDATION_PLAN §1.2, §1.3 (with DEV-47), §3.2 VP-R3, §3.4 P6-S1 (with DEV-3, DEV-48, DEV-49) and §6.1 AC-5.
- BUILD_PLAN line 37 (the milestone gate).
- The harness interface `repaint_test.mjs --mode start`: `same()`, `bars_to_converge`, `--tail`, `--min-agree`.

**Files not opened:** the .pine, its snapshots, `indicators/dol_engine.pine` and the Pine harness outputs. The T5
analysis files read were `apex/APEX_TESTS/phase5/t5_analysis/attribution.md` §2, §4, §6 and §8, and the summary of
`adversarial.md`, both for the shape of the pending target ruling. Its result data (`attribution/*.json`, `*.txt`)
were not opened.

**No real data was run.** P6-S1 is a pre-registered statistic, and VALIDATION_PLAN is frozen.

## Status of the target rule (TODO)

**When this tool was started (2026-12-11),** the S9 milestone T5 ruling for the target plots was not in ARCH §20.2 or
VALIDATION_PLAN: there was no R-67 and no DEV-50.

**While it was being finished,** another workflow was writing it into ARCH §20.2 (uncommitted in the working tree):
- **R-67:** typed provenance attribution for "DOL Price" / "Swept DOL Price", that is, the target prices. The causes
  are W (later bar j < 13), P (pre-start provenance of a selection input), U (unit straddle of a recorded threshold
  decision, units recomputed from OHLC) and S (selection release ≤ 2 bars). It is fail-closed, with a 2% cap on
  non-W attributed bars, planted controls, the prime skips 1,009 / 5,003, and the L-BIX lint.
- **R-68:** a seed-law class for ATR-unit float plots (the distance plots). On a bar where the target disagrees, the
  distance takes the target's verdict. Otherwise it is attributed when the numerator identity holds, the unit
  difference follows its RMA seed law, and j < n\*, with a ceiling of 324 for ATR14.
- **R-69:** the user disclosure.
- **DEV-50** was cited but not yet appended to VALIDATION_PLAN.

**What the tool implements.** As the task instructs for a ruling not in ARCH at the start, it implements R-65's
unchanged strict 2·H rule for targets as a placeholder, in one function: `attribute_targets(c, name, dis) ->
TargetAttribution`.
- It attributes nothing.
- Every report carries `target_rule` and `target_rule_final = false`, and the summary prints "PLACEHOLDER".
- R-67 / R-68 could not be implemented "exactly" here in any case. Their causes read per-bar exports that SUT-R does
  not record (ECR-2).

**To implement it, use that one function.**
- It returns the attributed bars, with causes.
- It returns the extra gates in `gates`, such as R-67's 2% cap on attributed bars other than W over the compared bars
  j ≥ 13. A failing gate fails the series.
- The prices (`tgtUp`, `tgtDn`) are evaluated before the distances (`dUp`, `dDn`). Each result is stored in
  `c.target_results`, so R-68's "the distance takes the target's verdict" can read it (tested).

Then set `TARGET_RULE` / `TARGET_RULE_FINAL` and add the ruling's tests, including its planted controls. The checker
refuses a hook that attributes a bar that does not disagree.

## Readings where R-65 / DEV-49 is silent (SP-*)

| Id | Question | Reading implemented | Why |
|---|---|---|---|
| SP-1 | Which plots are "targets"? | `tgtUp`, `tgtDn` (plots 3-4, "target identity") **and** `dUp`, `dDn` (plots 5-6). Each is a series of the targets output, and the output passes when all four pass. `--target-fields` overrides the list. Under the strict placeholder, the distance plots fail by design while the ATR14 seed residue lasts (≈ 250-290 bars in the S9 analysis), which is the case the pending ruling's seed bound addresses | The S9 T5 ruling scope names the distance plot "DOL Dist ATR [L2]" inside the target class. R-68 (being written) gates the ATR-unit distances as a seed-law class that takes the target's verdict where the target disagrees. P6-S1 lists "targets" without naming plots. The S9 "Swept DOL Price" has no §13.6 plot, so it has no SUT-R field |
| SP-2 | Opposite markers on one bar (+1 vs −1): which is "the run without that marker"? | Each run lacks the other's marker, so each missing marker needs its own attributing code: the earlier run's for the later run's marker, and the later run's for the earlier run's. The V clause attributes the bar as a whole | Fail-closed. One run's code says nothing about the other side's marker |
| SP-3 | q = e − 1 (BALANCED) before the later run's first bar | The later run has no plot 17 there, so only e is read for it, and no V comparison is made on q. The "bars before the later start count as marker disagreements" rule is applied only where R-65 states it: the [t − H − 1, t] windows | R-65 scopes that rule to "these windows". In practice the later run's first 513 bars show N0, which attributes on e anyway |
| SP-4 | na in `vState` or `coneStatus` | A part with na on either run cannot attribute | Fail-closed: an unknown state cannot show a history-dependent difference |
| SP-5 | Windows: "a marker-event disagreement" means attributed ones only, or any? | Any marker-event disagreement, attributed or not | R-65 does not qualify it. An unattributed marker fails its own strict rule, so the defect is not hidden; the state, stop and CRR′ follow the live scenario that the marker opened |
| SP-6 | "LIVE on t" | plot 1 ≠ 0 in either run (`sgState`, the live scenario side; na counts as not LIVE) | ARCH §13.6 row 1; `M23Out.sgState` |
| SP-7 | Equality | The harness's `same()`: \|a − b\| ≤ 1e-9·max(1, \|a\|, \|b\|), na == na | T5 compares one system with itself. The SUT-P vs SUT-R form of VP §1.2 (max(1, \|x_R\|)) is for parity, not T5. Codes are compared exactly |
| SP-8 | The 98% threshold | Compared exactly as a fraction, (n − bad) / n ≥ 0.98, so 980/1,000 passes and 979/1,000 fails | The harness compares `agree_pct` rounded to 4 decimals. With n ≤ 1,000 the two forms cannot differ |
| SP-9 | Preconditions | Verdict INCOMPLETE (never PASS) when any of these holds: N − d < W_cal + H + 513 (P6-S1 procedure); the tail has fewer than `--tail` bars; W_cal is unknown | P6-S1 states the length. A short tail would test fewer bars than the plan says |
| SP-10 | Draw Score | Identical on the tail window (VP W9 via DEV-3). The R-24 / R-61 setting (RESEARCH charts compared from bar 1,349 of the later run) is a milestone-gate setting and is not applied | R-61 says "VP W9 unchanged" |
| SP-11 | K4 | DEV-48: identity on the tail only when the later run holds ≥ 2·W_cal + H + 513 bars before the window. The earlier run holds more, so the later run binds. Otherwise NOT RUN, with the share and the last differing bar reported, and the verdict INCOMPLETE, never PASS | DEV-48 "never counted as passed" |
| SP-12 | Probe numbering | `vState` and `coneStatus` use SUT-R's numbers by default (integration A-42). A probe with other numbers passes `Codes` (`--vstate-block`, `--cone-allowed`). Plot 17 numbers are ARCH's (N0-N19 = 0-19) | ARCH names these states only |
| SP-13 | "The larger start offset" (DEV-3) when both runs start late (SUT-R 5,000 vs 20,000) | `bars_to_converge` counts from the later run's start: d = later start − earlier start in the earlier run's index | That is the same quantity as the harness's last + 1 − s when the earlier run starts at 0 |
| SP-14 | Marker disagreement with no marker shown (na vs 0) | It is a disagreement, but it has no "run without the marker", so only the V clause can attribute it | Fail-closed |
| SP-15 | Does R-68's scope ("the stop distance and CRR′ of S13 where their unit is ATR14") reach plots 11-12? | No. Plot 11 is a price and plot 12 is CRR′ = cost / R (price over price), so neither has the form N/U with an RMA-seeded unit. They keep R-65's rule | R-68 defines its class as X = N/U with U = ATR14, ATR200 or atrE. A later ATR-unit stop-distance plot would take the class |

## Interface gaps and change requests

**ECR-1 (engine; `sutr_engine.py`, `sutr_htf.py`): start offset with the harness's `--skip` semantics.**
- P6-S1 has SUT-R repeat T5 with start offsets 0, 5,000 and 20,000. The comparison is only like-for-like if the later
  run sees what `run_pinets.mjs --skip K` sees: chart bars [K, N), with the HTF series (M13 R1-R6) and the lower-TF
  data (R7) keeping the earlier history (`buildSeries`: `history = chart.slice(0, end)`).
- Today `series_m13` aggregates from the run's own chart bars only, so a run on `candles[K:]` loses the pre-start HTF
  levels. Mechanism 1 of the S9 T5 analysis shows those levels matter.
- Request: `run(candles, scenario, skip=K)`, or `scenario['skip']`. Phase A HTF requests and the R7 lower-TF window
  would be built from the full candles and cut to [K, N). The chart engine, `bar_index` and the warm-up would start
  at K. `meta['skip']` would be K.
- The checker already reads `meta.skip` (`sutr_dump` writes it).

**ECR-2 (record; `sutr_ranking.py`, `sutr_lifecycle.py`, `sutr_liquidity.py`, `sutr_foundation.py`, `sutr_engine.py`
`RECORD_FIELDS`): the exports the target ruling reads.**
- R-67 says "SUT-R … exports the same fields natively". Per bar and per side, its probe exports:
  - the selection inputs (displayed target, nearest in-band live candidate, 2-bar challenger), each with its key, its
    window start wS, kind, state and price;
  - a near-set export per side;
  - the decision records (object key, rule, raw quantity, the engine's unit, ran flags) for R-53 ejection /
    re-entry and the other threshold decisions;
  - ATR14, ATR200 and atrE.
- R-68 also needs ATR14 recomputed from OHLC per run.
- SUT-R records today: `atr14`, `atrE`, `atr100` and the displayed target's key triple (`tgtKey0*`, `tgtKind*`,
  `tgtFormT*`).
- **Not recorded:** ATR200, wS, the candidate and the challenger, the near-sets and the decision records. OHLC is not
  in the record, so the checker would take it from the data file.

**README request (`../README.md`, not edited here: shared file).**
- "Residual rulings 2026-12-10", the R-65 bullet, says the checker is "not written yet". It can now point to
  `../tools/start_point_check.py`.
- The checker reads exactly the five fields that bullet lists (`reasonCode`, `vState`, `coneStatus`, `sgState`,
  `markEvt`), plus the output plots and `dsUp`, `dsDn`, `k4On`.

## Verification

- **Tests:** `tests/test_start_point_check.py`, 57 tests, all pass, in 0.4 s. Each case is a hand-built pair of
  records.
- **What the tests cover:**
  - the harness equality;
  - alignment: offset, `meta.skip`, times, a mismatch, a missing field, inconsistent meta, PineTS titles with nulls,
    `sutr_dump` meta;
  - each attributing code (N0, N5, N7, N8, N15, N16, N19) on e, and every other code, N18 included, failing to
    attribute;
  - only the run without the marker counts;
  - the BALANCED q = e − 1, q / e / e − 2 and the FAST q = e;
  - opposite markers;
  - Hys-B in or out of the block (in/out, both in, both out, na, on q);
  - the cone status under both "Range needed" settings, and U0;
  - probe numbering;
  - na vs 0;
  - q before the later start;
  - the state window [t − 6, t] at both edges, and the pre-start window t ≤ d + H vs d + H + 1;
  - stop / CRR′ LIVE in either run, neither, and without a marker;
  - 2·H: `bars_to_converge` 10 passes, 11 fails;
  - attributed disagreements beyond 2·H are reported, not gated;
  - episodes;
  - 98%: 980/1,000 passes, 979/1,000 fails; the tail window edges;
  - the target placeholder: strict, distance plots included, a custom hook, a failing gate, a bad hook, and a
    distance hook reading its price result;
  - Draw Score and K4 identity (PASS, FAIL, NOT RUN);
  - the preconditions;
  - the CLI exit codes 0 / 1 / 2 / 3, strict JSON output, and a `python -I` run.
- **Not done:** the checker was not run on any SUT-R or SUT-P output. That would compute P6-S1.
