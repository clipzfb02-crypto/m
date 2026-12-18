# Parity comparator (Phase 6 gap G3)

`parity.py` compares a SUT-P run (the Pine script under PineTS) with a SUT-R run
(`ref/sutr_engine.run`) under VALIDATION_PLAN §1.2 and reports the families
**X-PAR**, **VP-C3** (module parity), **VP-C4** (stress parity) and **VP-R7**
(HTF reads). It imports SUT-R from `../ref` read-only and never reads
`APEX_ULTIMATE.pine` logic: SUT-P is seen only through its plot titles
(ARCH §13.6 and the run output) and its alerts and drawings.

Files: `parity.py` (library + CLI), `title_map_sutr.json` (title map),
`tests/test_parity.py` (stdlib unittest, 31 tests).

## Comparison rules (VP §1.2, DEV-37/38/51/56/57)

| output | rule |
|---|---|
| ints, states, keys, flags | exact |
| floats | `abs(p - r) <= 1e-9 * max(1, abs(r))`; na equals na only |
| packed codes | unpacked per digit before comparing: `dqCode` base 4, slots j = 0..5 = price, volatility, chart, events, volume, feed (R-106 item 12, DEV-57); `newMask` base 2 = D, W, M, HTF, STF, EXE (R-73); `gateBits` base 2 = a, c, d, e, e', f (R-73) |
| alerts | multiset of (bar, message); when both sides carry classes and keys, of (bar, class, side, key, message). M24 class 14 key = (14, subsystem j, transition time) |
| drawings | end-state object sets, DOL-only list (DEV-56): target line, target label, other-side target line and label, classic zone, glow, tether and label, path and cone polylines. Hidden fixed-pool objects with na coordinates are dropped; labels compared on (x, yloc, text cut to 80 chars) (DEV-51). Roles out of scope: marker, tag, invalidation line and label, status, pathEnd. M22/M23 are out of scope (DEV-56) |

Every differing bar of every series is a residual and gets a class:

- **(c)** PineTS divergence: either named in a `--residuals` file against the
  register R-1..R-13 (OT §5, DEV-37), or resolved mechanically: SUT-R is
  re-run with `sutr_engine.RAW_COMPARE` (all 21 keys raw) and the bar no longer
  differs (DEV-51 nine-digit comparison). Printed as `c:nine-digit comparison`.
  The re-run happens only when residuals exist.
- **(a)** SUT-P defect, **(b)** SUT-R defect, **(d)** architecture ambiguity:
  a human verdict, given in `--residuals` with a note citing ARCH. The tool
  never guesses (a), (b) or (d); a residual nobody classified stays
  `unclassified` and fails the series.

`--residuals` format:

```json
{"named":  [{"series": "vState", "bars": [812], "register": "R-4", "note": "..."}],
 "triage": [{"series": "m09*", "bars": "all", "class": "b", "note": "ARCH §7.2 ..."}]}
```

`series` is an id, an id prefix ending in `*`, `alerts` or `drawings`.

A series passes only if every residual is class (c). Status values per row:
`compared`, `no SUT-R field` (SUT-R does not export it yet), `title-map miss (SUT-R)`,
`no SUT-P title` (title not fixed yet), `title-map miss (SUT-P)` (the title is in
the map but not in the run), `out-of-scope`. SUT-P plots that no map entry names
are listed as `unmapped plots`. Output: JSON plus markdown with, per series,
agreement share, first and last differing bar and the class counts.

## Title map (`title_map_sutr.json`)

`series` holds 112 entries `{id, module, kind, r, p, p_fixed, vp_c3, scope, src, note}`:
`r` is the SUT-R record field (null where SUT-R does not export it yet),
`p` the SUT-P plot title. Only the 14 data-window titles of ARCH §13.6 (after
R-106) are fixed (`p_fixed: true`); every record-only output has `p: null`
until S20 fixes the probe titles in `contracts/apex.json` (R-73: "the
comparison layer maps titles, never values"). Pass the fixed titles with
`--p-titles contracts/apex.json` (key `parity_titles`) or a plain
`{id: title}` file. `vp_r7` lists the R1-R6 read series (R4-R6 D/W/M high[1],
low[1], time[1], new flag; R1-R3 time, new, quality, state, pivots, FVG) and
`min_d_checks: 275`. `overlays.S11` is the temporary dry-run map for the
S11 snapshot (Target, Dist, Draw Score, range, coverage, vol percentile and
the PARITY S9-S11 transient plots); it compares only its own entries.

## Running

Python: the Phase 6 venv, always `-I`.

```sh
PY=<venv>/bin/python
# one pair of runs (a PineTS run JSON or run_stress result vs a SUT-R run or run_plain --dump file)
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
triage needs the S16b probe definition (R-106 item 8). Separately, the SUT-R
self-check finds dq slot 2 non-zero on every bar: SUT-R still packs `costs`
at j = 2 while DEV-57 puts the chart state there (0 offline) — a class (b)
candidate for G4.

## Limitations (honest)

- **SUT-P probe titles are not fixed.** Only the 14 §13.6 titles are; every
  record-only output (most of VP-C3) reports `no SUT-P title` until S20 writes
  `contracts/apex.json` (G12). Alert class/side/key are compared only when the
  SUT-P probe exports them (alertMask/alertKey); otherwise alerts are compared
  on (bar, message).
- **SUT-R exports missing:** M03 pivot events, M12 session H/L and exact
  flags, M04 per-object keys, M07 records, M17 ranks. Their rows show
  `no SUT-R field`. Since G4, "DOL side" maps to SUT-R's `dolSide` (R-106
  item 5 hold side; `leadSide` is the separate `_p leadSide` probe), `slotMin`
  maps to SUT-R's `slotMin`, and dq slot 2 is chart type (`DQ_SLOTS_R106`).
- **Coverage is part of the verdict.** SUT-P bars after the warm-up without a
  SUT-R bar (`bars.p_unmatched`) turn a PASS into INCOMPLETE; VP-C4 is
  INCOMPLETE while any manifest scenario was not compared or a run lacks the
  check_stress verdict comparison. Label text is compared on its first 80
  characters only (run_stress.mjs export limit; stated in each report).
- **VP-C3 and VP-R7 are not run.** They need the finished Pine on the real
  datasets; stress scenarios are too short for 275 D checks. No real-data run
  was made here (the task allowed synthetic data only).
- The S11 overlay is a dry-run aid, not a contract; it is not used for any
  Phase 6 verdict.
- Drawing matching is greedy within tolerance; two objects of one role that
  differ only beyond 1e-9 could pair differently than intended (none seen).
- Pass/fail stays strictly VP §1.2: no tolerance or threshold is relaxed;
  (a)/(b)/(d) are human verdicts only.
