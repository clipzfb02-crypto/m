# Parity comparator (Phase 6 gap G3)

`parity.py` compares a SUT-P run (the Pine script under PineTS) with a SUT-R run
(`ref/sutr_engine.run`) under VALIDATION_PLAN §1.2 and reports the families
**X-PAR**, **VP-C3** (module parity), **VP-C4** (stress parity) and **VP-R7**
(HTF reads). It imports SUT-R from `../ref` read-only and never reads
`APEX_ULTIMATE.pine` logic: SUT-P is seen only through its plot titles
(ARCH §13.6 and the run output) and its alerts and drawings.

Files: `parity.py` (library + CLI), `title_map_sutr.json` (title map),
`tests/test_parity.py` (stdlib unittest, 32 tests: the comparison rules, triage, families, CLI) and
`tests/test_parity_titles.py` (title coverage, probe layout, slot families, R-148 hold rows, adversarial cases) and
`tests/test_parity_r14.py` (the R-14 rule and its controls), `tests/test_parity_r15.py` (R-15 on eta*, `calS` and the Draw Score) and
`tests/test_probe2.py` (second probe, held forms, NOT EXERCISED). `p2_probe.pine` is the second probe (DEV-89),
`exercise_pair.py` makes the two synthetic pairs (DEV-92), `counter_controls.py` plants faults for `invHits` and `rankViol` (DEV-93).

## Comparison rules (VP §1.2, DEV-37/38/51/56/57)

| output | rule |
|---|---|
| ints, states, keys, flags | exact |
| floats | `abs(p - r) <= 1e-9 * max(1, abs(r))`; na equals na only |
| packed codes | unpacked per digit before comparing: `dqCode` base 4, slots j = 0..5 = price, volatility, chart, events, volume, feed (R-106 item 12, DEV-57); `newMask` base 2 = D, W, M, HTF, STF, EXE (R-73); `gateBits` base 2 = a, c, d, e, e', f (R-73) |
| alerts | multiset of (bar, message); when both sides carry classes and keys, of (bar, class, side, key, message). M24 class 14 key = (14, subsystem j, transition time) |
| drawings | end-state object sets, DOL-only list (DEV-56): target line or zone, target label, "no target" and non-standard-chart labels, other-side target line and label, classic zone, glow, tether and label, path (with its end label) and cone polylines. Hidden fixed-pool objects with na coordinates are dropped; labels compared on (x, yloc, text cut to 80 chars) (DEV-51). Roles out of scope: marker, tag, invalidation line and label, status. M22/M23 are out of scope (DEV-56) |

Every differing bar of every series is a residual and gets a class:

- **(c)** PineTS divergence: either named in a `--residuals` file against the
  register R-1..R-15 (OT §5, DEV-37, DEV-83), or resolved mechanically: SUT-R is
  re-run with the named engine differences of PineTS and then gives SUT-P's
  value (DEV-51, DEV-98, below). Printed as `c:nine-digit comparison`, `c:R-15`
  or `c:R-72 and R-15`.
  The re-run happens only when residuals exist.
- **(a)** SUT-P defect, **(b)** SUT-R defect, **(d)** architecture ambiguity:
  a human verdict, given in `--residuals` with a note citing ARCH. The tool
  never guesses (a), (b) or (d); a residual nobody classified stays
  `unclassified` and fails the series.

**Alert prices, R-14.** PineTS 0.13.1 prints `str.tostring(x, format.mintick)` with max(0, −⌊log10(mintick)⌋) decimals,
half up, SUT-R with the tick's own decimals. `compare_alerts` first counts the alerts that are equal as printed
(`n_common`). For the rest it rewrites the price fields of SUT-R's text by that rule, taken from the PineTS source, and
counts the pairs that are then equal in every character (`n_equal_r14`). When only such pairs differed, the verdict is
"PASS under R-14": never PASS, exit code 3. The rule is used only when all of this holds, else the difference is a FAIL:

- SUT-P is a run of PineTS 0.13.1, both ticks are known and equal, and no two prices on the tick grid print alike;
- SUT-R exports the unrounded prices of the line (`prices`), each is on the tick grid and is the one printed.

`run_pinets.mjs` names the symbol in its output but not the tick: give it with `--p-mintick`. The report states the tick,
the decimals or why the rule was not used. An R-14 entry in `--residuals` for `alerts` is refused.

`--residuals` format:

```json
{"named":  [{"series": "vState", "bars": [812], "register": "R-4", "note": "..."}],
 "triage": [{"series": "m09*", "bars": "all", "class": "b", "note": "ARCH §7.2 ..."}]}
```

`series` is an id, an id prefix ending in `*`, `alerts` or `drawings`.

A series passes only if every residual is class (c). Status values per row:
`compared`, `no SUT-R field` (SUT-R does not export it yet), `title-map miss (SUT-R)`,
`no SUT-P title` (title not fixed yet), `title-map miss (SUT-P)` (the title is in
the map but not in the run), `SUT-R hold pending` (an R-148 hold row whose SUT-R field is absent: NOT RUN, DEV-73),
`out-of-scope`. Output: JSON plus markdown with, per series,
agreement share, first and last differing bar and the class counts.

**Titles without a mapping block PASS.** `compare` checks three lists and reports them (JSON `unmapped_p_plots`,
`contract_unmapped`, `contract_missing_in_run`; markdown and stdout too). Any of them non-empty turns a PASS into
INCOMPLETE (`pass_blocked_by`), and a difference still reads FAIL:

- a plot of the SUT-P run that no map entry names;
- a title of the contract that no map entry names;
- a title of the contract that the SUT-P run does not export.

A title that only an out-of-scope entry names counts as unmapped, because such an entry compares nothing. A packed code with
more digits than its map entry is a difference, not a dropped digit.

The contract is `apex/validation/stress/contracts/apex.json` (`data_window_plots` + `probe_titles`), read only.
`--contract FILE` names another one, `--contract none` skips the last two lists and so blocks PASS, and `--overlay` does not
use them.

**Later start.** For a SUT-P file made with `run_pinets.mjs --skip K`, give the whole file as `--candles`: the in-process
SUT-R then starts at bar K and keeps the higher-timeframe history before it (ECR-1). Two runs whose `skip` differ are an
input error. A SUT-R run on candles cut at K has lost that history and differs for this reason alone.

## Title map (`title_map_sutr.json`)

`series` holds 348 entries `{id, module, kind, r, p, p_fixed, vp_c3, scope, src, note}`: `r` is the SUT-R record
field (null where SUT-R does not export it), `p` the SUT-P plot title, which is always a title of the contract or
null. The map names all 1,000 contract titles; the 986 of them that the probe plots are the literal titles of
`phase5/probes/S20_t5_probe.pine`. Further keys:

| Key | Meaning |
|---|---|
| `p_slots {t, f, k, n}` | a slot family: titles `t` with `{k}` = 0..k−1 and `{f}` over the fields `f`, and the count title `n`. Compared as a multiset of tuples per bar, so the pool order does not matter. A slot filled at or above the count, or empty below it, is "malformed" and never equal to anything. A count above k is an overflow, equal only to an overflow (SUT-R: na) |
| `r_fn` | how the SUT-P value is derived from SUT-R fields when the two layouts differ (packed level key, `sq` code, packed counts, a constant of the probe) |
| `digits [div, base]` | one digit of a packed SUT-P code (`t5 flags`, `t5 m20 coneCode`): each digit is a row of its own, so a digit SUT-R does not export stays NOT RUN |
| `mask: "engine"` | SUT-P plots na off the engine bars, SUT-R keeps the last value: SUT-R is masked with its own engine flag |
| `mask: "pvLive"` | "t5 Pv pPrior" / "t5 Pv dAtr" on the bar where the target of t−1 ended (hold note H-10): SUT-R has none, SUT-P prints the last stored value. Read as na only when SUT-P's own `dolWhy` is 2 or 3 and it shows another object; the count is `ended_bars` |
| `hold` | an R-148 hold row |
| `r_title` | a provisional SUT-R plot title (`_p …`), no SUT-P title exists |

Every key and packed integer is compared exactly; the 1e-9 tolerance applies to prices and other floats only.

`parity.py coverage` checks the names without a value comparison:

```sh
$PY -I parity.py coverage [--contract apex.json|none] [--probe ../../phase5/probes/S20_t5_probe.pine] [--p run.json] [--out cov.json]
```

Exit 0 when the map, the contract, the probe's literal titles and (with `--p`) the run's plots are the same set, 1 when
any title is missing somewhere (each is listed), 2 on an input error. It is a check of names, never a parity result.

`--p-titles` still replaces titles by id. `vp_r7` lists the R1-R6 read series (R4-R6 D/W/M high[1],
low[1], time[1], new flag; R1-R3 time, new, quality, state, pivots, FVG) and
`min_d_checks: 275`. `overlays.S11` is the temporary dry-run map for the
S11 snapshot (Target, Dist, Draw Score, range, coverage, vol percentile and
the PARITY S9-S11 transient plots); it compares only its own entries.

## Running

Python: the Phase 6 venv, always `-I`.

```sh
PY=<venv>/bin/python
# one pair of runs (--warmup 513 is the contract's warm-up, VP §1.2; the default is 0) (a PineTS run JSON or run_stress result vs a SUT-R run or run_plain --dump file)
$PY -I parity.py compare --p <pinets.json> --r <sutr_run.json> [--r-raw <raw_run.json> | --candles <csv> --scenario <json>] \
    --dataset NQ_1h --out out/parity_nq.json
# stress results (run_stress.mjs layout); pairs apex* with apex_py*, or give --tag-p/--tag-r
$PY -I parity.py stress --results <results dir> [--manifest <manifest>] [--only S01,S06] --out <file>
# VP-C3 verdict over the per-dataset compare reports
$PY -I parity.py vpc3 --reports out/parity_*.json --out out/vpc3.json
# tests
$PY -I tests/test_parity.py
```

Runner plug-in (`runner/suite.json`): the runner calls
`--extra-layers` (V-MAXOBJ only, DEV-101) compares the drawings one way: every SUT-R object must exist on SUT-P; a line, box or
label of SUT-P alone is counted (`extra_layers_not_compared`), a polyline or a label that names the DOL, the other side, the
scenario or the range still FAILS. Without the flag the comparison is strict both ways.

`parity.py --results R --manifest M --out O [--dry-run]`; mode defaults to
`stress` when `--results` is given. Exit codes: 0 PASS, 1 FAIL, 3 NOT RUN,
2 input error. The JSON carries `{"families": {"X-PAR", "VP-C3", "VP-C4",
"VP-R7"}}`. In `stress` mode SUT-R is re-run in process on the scenario
candles (and compared against the SUT-R result file when one exists); the
check_stress verdicts of both sides are compared when both `summary.json`
files exist. `--dry-run` accepts only scenarios whose manifest source is
`synthetic` and labels every output "DRY RUN, not a Phase 6 result".

VP-C3 rule: per module, parity on at least two of NQ_1h, ES_5m, GC_1h,
BTC_1h; M17 on all four. VP-R7: per R1-R6 row, SUT-P values against SUT-R's
[1]-shifted M13 aggregation (`sutr_htf.series_m13`); a row passes only if all
residuals are register R-1; D checks are bars where SUT-R's `m13_pdNew` is 1
and must number at least 275 per dataset, otherwise the row is
`INCOMPLETE`; new-period flags must equal "time[1] changed" on both sides.

## Dry run (synthetic only)

`phase5/snapshots/S11.pine` through `run_stress.mjs` (probe null, no
repaint/realtime passes) on S01_lowvol_synth, S06_spikes_synth and
S43b_planted_sweep_synth, then
`parity.py stress --results out/parity_dry/results --tag-p parity_dry_s11 --overlay S11 --dry-run --out out/parity_dry/parity_s11.json`
(report in `phase6/out/parity_dry/`, git-ignored). Result: rc 1.

| family | status |
|---|---|
| X-PAR | FAIL |
| VP-C4 | FAIL |
| VP-R7 | NOT RUN (overlay has no R1-R6 titles) |
| VP-C3 | NOT RUN (needs real-dataset runs) |

On all three scenarios Target ▲/▼, Dist ▲/▼, Draw Score ▲/▼, range q10/q90,
coverage, vol percentile, vState, terc, pPriorUp/Dn and EM_H agree on 100 %
of bars. `q10H/q50H/q90H` (PARITY S11 transient plots) differ: S01 39.13 %
agreement (bars 586-1499), S06 39.47 % (573-1499), S43b 31.12 % / 31.38 %
(575-2446). SUT-P plots a value where the SUT-R record is na; the RAW re-run
does not resolve it, so the residuals are unclassified. This is most likely
an export-definition difference of the temporary map (what the transient plot
holds while the ring is not calibrated), not yet a defect of either side;
see the S20 table below. (SUT-R's dq slot 2 has since been 0 offline, as DEV-57 asks.)

## S20 probe end to end (synthetic walk, 2,400 bars of 5m, 2026-12-22)

SUT-P: `APEX_ULTIMATE.pine` with the S20 probe attached by `phase5/t5/t5_hooks.py`, run by `run_pinets.mjs`. SUT-R:
1.3-r142 in process on the same bars. Both were uncommitted working copies of other agents, warm-up 0. **Not a Phase 6
result.** `coverage` exits 0 (1,000 / 1,000 / 986 / 1,000 titles). X-PAR FAIL: 238 rows PASS, 18 FAIL, 91 NOT RUN (46
without a SUT-R field, 45 without a SUT-P title). The RAW re-run resolves none of the differences.

| Rows | Bars that differ | What differs |
|---|---|---|
| `q10H`, `q50H`, `q90H` | 1,740 / 1,740 / 1,739, bars 612-2,399 | the probe plots M20's raw quantiles while SUT-R holds R-87's displayed band |
| `dolPvPPrior`, `dolPvDAtr` | 170 | SUT-P exports the previous target's last values when it is no longer live, SUT-R na |
| `calS` | 13 warm-up bars, 140 bars in 831-1,366 | up to about 4e-9 absolute, over the 1e-9 rule |
| 12 calibration, gate and atrE rows | bars 0-12 only | SUT-P 0, SUT-R na before the first engine bar (inside the 513-bar warm-up) |
| alerts | 216 of 1,362 | class 9 texts: level names (`BSL` / `Swing H`) and the price format |

All other R-148 hold fields agree on all 2,400 bars. PC-HOLD1 (one planted bar) differs from the clean run in `t5 hCh`
on exactly one bar.

### Integration proof (2026-12-22, `.pine` sha256 `1dc279c5...`, synthetic only, not a Phase 6 result)

The first two rows of the table above are now settled in the map. `q10H..q90H` compare with SUT-R's ring quantiles
(`q10Ring..`), and the displayed band has rows of its own (`band.q10..`, NOT RUN, no SUT-P title). `dolPv*` uses `pvLive`.
Every scenario is 5m, and later start = bars dropped from the front of walk 1.

| Scenario | Bars | FAIL rows, 513-bar warm-up (the contract's) | FAIL rows, no warm-up |
|---|---|---|---|
| a: walk 1, BALANCED | 2,000 | `calS` (140 bars), alerts | + 12 rows on bars 0-12 |
| b: seed 20261222, FAST | 2,000 | `calS` (73), alerts | + 12 rows on bars 0-12 |
| c: walk 1 from bar 150 | 1,850 | `calS` (60), alerts | + 12 rows on bars 0-12, `newMask.EXE` on bar 6 |
| d: walk 1 from bar 250 | 1,750 | alerts | **99 rows**, target rows on bars 14-194 |

In a, b and c every compared hold field agrees on every bar of both windows. Classes (VP 1.2; only (c) may remain):

- **Settled by R-154: the script was right, SUT-R now feeds every valid bar.** Was "(a) SUT-P, scenario d": ARCH R-79: "Session trackers take engine bars only". The script feeds them every valid bar,
  so NY PM's high includes bar 11, before the first engine bar (13): 20,233.5 against 20,217.25. The shown target
  differs. Smallest case: `parity/fixtures/r79_tracker_before_engine.csv` (20 bars, NQ 5m); first difference at bar 14, `Target ▲ price [L1]`.
  The warm-up window hides it.
- **Settled by R-155 (the level there first keeps its name on a tie; SUT-R follows).** Was (d) name of a merged session level, seen on the 1h stress scenarios S33, S34, S43b and S48b and on S01 in every
  compared variant, not on the walks. DOL spec line 130 orders the display source "... PD > session > OR ..." and gives no
  order between two sessions. SUT-P keeps the existing name, SUT-R ranks Asia first. On S48b bar 532 the Asia low 19,600.5
  joins the NY AM low 19,599.5: `t5 T src` is 5 in SUT-P and 3 in SUT-R, and SUT-R logs one more decision record. Target
  prices agree. In a scratch copy where sessions tie in SUT-R, all 14 to 25 such rows per scenario agreed and no new row
  differed.
- **Settled by R-155 (one name table) and R-153 (zone wording).** Was (d) alert texts: ARCH had no table of level names (`BSL` / `Swing H`, `BEAR FVG` / `BEFVG`, `ASIA H` / `Asia H`).
- **Settled by R-156 (a): the range in a class 15 line** when several FVGs of one side invert on one bar and merge. Was
  (d), 4 lines on S01: SUT-R printed the union after the merge; it now prints the dated gap's own range, as SUT-P does.
- **Price digits in alert texts (R-14): compared mechanically, "PASS under R-14".** S01, script sha256 `c48b7274...`,
  every class on, synthetic: 1,110 of 1,837 alerts equal as printed, 1,837 of 1,837 under R-14.
- **In the PineTS register since DEV-83 (R-15):** `calS` differs by up to 7.3e-8 on the synthetic pairs. Proven for `calS` and the
  Draw Score (DEV-93): PineTS rounds every stored number to 1e-10, and SUT-R with that rounding gives the script's values.
  The stress scenarios show the same kind of difference: up to 2.3e-8 on NQ prices, and up to 1.4e-7 (30 rows: distances,
  priors, quantiles) on S33, whose prices are near 1.15.
  With names and price digits removed, a, b and c have the same alerts on the same bars.
- **Export convention, inside the warm-up:** SUT-P's calibration, gate and `atrE` exports are 0 before the first engine
  bar where SUT-R has na, and SUT-P sets the EXE event flag on a bar before it.

## Limitations (honest)

- **Rows that no offline pair can exercise** (DEV-93): `dqCode.price`, `dqCode.chart`, `dqCode.feed`, `unit`, `r67DecOvf`. They read
  NOT EXERCISED by name, so X-PAR reads INCOMPLETE and never a plain PASS (ARCH R-161 c). Alert class, side and key are compared only
  when the probe exports them; otherwise alerts are compared on (bar, message).
- **The `r_fn` constants** (`unit`, `rankViol`, `ruleset`, WG, S, N_cov) check SUT-P against the value ARCH fixes, not
  against a SUT-R record.
- **Drawings** are compared only when the SUT-P run was made with `run_pinets.mjs --drawings` (else counts only: NOT
  RUN). The real run makes them on every stress pair and on both synthetic pairs.
- **Coverage is part of the verdict.** SUT-P bars after the warm-up without a
  SUT-R bar (`bars.p_unmatched`), or SUT-R bars from the first compared one on that SUT-P lacks (`bars.r_missing_in_p`:
  a run that stopped early), turn a PASS into INCOMPLETE; VP-C4 is
  INCOMPLETE while any manifest scenario was not compared or a run lacks the
  check_stress verdict comparison. Label text is compared on its first 80
  characters only (run_stress.mjs export limit; stated in each report).
- **VP-C3 and VP-R7** are made in the real run on the four datasets (DEV-87, `p6_steps.py parity-data` and `parity-datasets`).
  No real-data run was made here. Every row has both sides since DEV-90.
- **More than 32 near levels on one side** (DEV-94): the probe exports 32. The rest is covered by the count only (PARTLY RECORDED).
- **R-15** is tested by the tool on each differing bar: η\* (`r15_setup`, DEV-88), then the closed list `STORED` of rows that hold a
  number PineTS rounds (`stored_setup`, DEV-93, DEV-95, DEV-97): SUT-R once more with PineTS's storage must give SUT-P's value. Such
  a series reads "PASS with R-15". Every other named residual needs an entry.
- **Both engine differences together** (DEV-98): SUT-R once more with PineTS's comparison and storage (`tools/pinets_store.py`,
  `engine_run`). It explains the float rows of `STORED` on any bar, every other row (targets, states, alerts, gate bits, counts,
  drawings) only from the first bar with 0 <= ATR14 < 1e-7. Such a row reads "PASS with R-72 and R-15" and each bar is listed with both
  values: there the script under PineTS and the script on TradingView differ. Before that bar only DEV-51's re-run counts; a row
  that would need the storage half stays FAIL and is named. `both_controls.py` runs the planted faults.
- **DEV-103:** the re-run's alert lines take the R-14 price form before they are compared (`_alert_tuples_r14`). The higher-timeframe
  series use the run's own settings. K4 rows have no storage path: at FX scale they can FAIL in the last digits, and that stays a FAIL.
- **At FX scale** the comparison proves equality only up to PineTS's storage of the ATR (10 decimals). TradingView's own number
  storage was not tested.
- The S11 overlay is a dry-run aid, not a contract; it is not used for any
  Phase 6 verdict.
- Drawing matching is greedy within tolerance; two objects of one role that
  differ only beyond 1e-9 could pair differently than intended (none seen).
- Pass/fail stays strictly VP §1.2: no tolerance or threshold is relaxed;
  (a)/(b)/(d) are human verdicts only.
