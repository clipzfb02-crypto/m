# check_apex.py: the APEX X-assertions (VALIDATION_PLAN §4.2, §7)

`apex/APEX_TESTS/phase6/check_apex.py` reads the result JSONs that `run_stress.mjs` (SUT-P) and `run_python_ref.py`
(SUT-R) write under `apex/validation/stress/out/results/<tag>/`. It works on either SUT. For each scenario it returns
one verdict per assertion of VP §4.2, as amended by DEV-44, DEV-51 and DEV-56 to DEV-58 and DEV-71. With
`--redteam` it also turns those verdicts into one row for each of the 60 red-team tests (§4.3-§4.8).

It reads outputs only: plots, probe fields, alerts, drawings and the scenario candles. It never reads the logic in
`APEX_ULTIMATE.pine`. The strings it checks (R-106 item 5 label lines, R-107 tested sentence, R-108 visible line, R-94
and R-109 sentences, the data-quality words of R-106 item 12, the drawing worst case, the §17 session windows) are
parsed from `apex/APEX_ARCHITECTURE.md` at run time. If an anchor is missing, the clause that needs it reports NOT
APPLICABLE. It never passes.

## Usage

```
P=<venv>/bin/python
$P -I apex/APEX_TESTS/phase6/check_apex.py --tag apex_py [--brief] [--json OUT]
   [--pair-tag apex]            # X-LIFE / X-PAR: the other SUT's tag
   [--learn-tag apex_py_vlearn] # X-LEARN: the V-LEARN run
   [--exact-trio DIR]           # X-SCALE exact trio: r10_e13_checks.py --write-exact-trio output, run through a SUT
   [--variant V-ALERTS|V-FAST|...] [--mode FAST|BALANCED] [--class8 on|off] [--provisional on|off] [--classes 8,9,...]
   [--titlemap MAP.json]        # extra/alias titles per role (merged before the defaults)
   [--redteam --variant-tag V-ALERTS=TAG --variant-tag V-FAST=TAG ...]
$P -I apex/APEX_TESTS/phase6/xassert/tests/test_check_apex.py     # 126 positive/negative controls
```

The exit code is 1 when any verdict is FAIL, else 0.

## Verdicts

- **PASS**: every clause was evaluated and passed.
- **FAIL**: at least one clause failed. A checker exception is also reported as FAIL ("checker error").
- **PARTIAL**: no clause failed, at least one passed, and at least one could not be evaluated.
- **NOT APPLICABLE** (with its reason), **NOT RUN** (a needed run is missing, for example `--pair-tag`), **NOT BUILT** (X-PAR without `phase6/parity`), **OUT OF SCOPE** (X-RARE, X-PERM, X-SCEN, X-CONF, X-REGIME and X-NEUTRAL; DEV-56).

Only PASS counts as a pass.

Red-team rows are PASS, FAIL, INCOMPLETE or NOT RUN. A row is PASS only when every non-struck check passes on every
listed scenario and the row has no external part. Rows 57 and 60 are NOT RUN by design.

## Inputs: roles and the title map

`DEFAULT_TITLEMAP` maps each role to its candidate titles; the first title present wins. There are two groups:

- **The R-106 contract plots** (DEV-56 §1.3, the 14 data-window plots): `DOL side −1/0/+1 [K2·L4]`, the two `Target`,
  `Dist`, `Draw Score` and `Reach` plots, `Range q10/q90 at H [L2]`, `Range coverage [R]`, `Vol percentile [L2]` and
  `K4 gate on`.
- **The Phase 6 probe fields** (`_p …`). `apex_probe.pine` is not written yet, so these titles are the names this
  checker proposes. A probe can export different titles and map them with `--titlemap`. For example:
  - `_p up key0`, `_p up kind`, `_p up formT`, `_p up top/bottom`: target identity;
  - `_p engine bar` (else `_p confirmed`);
  - `_p leadSide`, `_p czCh`, `_p czChSide`;
  - `s16 alMask` / `s16 alHeld` (ARCH §20.2 R-129: bit class − 8), else SUT-R's record field `_p alert mask` (sutr_types `classMask`: bit class − 1); the offset is per title (`mask_bit_offsets`, fallback `alert_mask_bit_offset` = −8);
  - `_p held mask`, `_p alert key`, `_p class8 side/key0`;
  - `_p up tt dest`: the trade-through destination state;
  - `_p up sel dest`, `_p up sel ranked`: the selected event's destination, and whether it was ranked at t−1;
  - `_p up tgtChgWhy`;
  - `_p up life event`, `_p up life count`, `_p up life key0`;
  - `_p insert bar/price/side`, `_p insert near ATR`;
  - `_p up cand key0`, `_p up cand pPrior`, `_p pUp/pDn`: the F-30b inputs;
  - `_p cone status` (NONE 0, U0 1, PROVISIONAL 2, NORMAL 3), `_p n_eff`, `_p n_eff pooled`, `_p q10H`/`_p q50H`/`_p q90H` (X-PATH orders q50H against q10H/q90H, never against the plotted price range), `_p H`;
  - `_p GAP`, `_p HOLE`;
  - `_p session-in` (bits: Asia, London, NY AM, NY PM), `_p dnew`, `_p wnew`;
  - `_p invariant hits`, `_p dqCode` (Σ c_j·4^j);
  - `_p n <collection>` sizes.

X-HTFQ needs `htf_rows` in the title map. It has none until the bias-table rows are exported.

## Files

- `xassert/redteam_map.json` maps tests 1-60 to their scenarios and checks: E13 C1-C9 sub-letters and the X- and VP-ids, with each check's variant. It records the VP status, the expectation (the DEV-56 re-pointed text where there is one), the struck clauses (markers, costs, N-codes and out-of-scope X-ids, kept as `struck` so they are listed and skipped), the external parts and the DEVs. Tests 57 and 60 have `evaluate: false`. Tests 58 and 59 are proxy rows. The JSON is the maintained source; edit it directly.
- `xassert/tests/test_check_apex.py` covers every assertion with at least one clean fixture that must PASS and one planted violation that must FAIL. It also covers the frozen VP head-482 hash, the ARCH anchors, the helper replays (R-19 hold, the DEV-58 class 8 rule), the red-team map and its aggregation, and a CLI smoke.
- `xassert/tests/fixtures/titlemap_alias.json` is the title-map alias fixture.

## Smoke on the existing SUT-R results (`--tag apex_py`; a checker smoke, not a Phase 6 result)

The checker ran in about 11 s over 56 scenarios with no checker errors. The `apex_py` results predate R-106: they
have marker and state plots and no `DOL side`, and their alert classes and messages are the old ones. Most DOL clauses
are therefore NOT APPLICABLE, and the failures show the old build, not the checker. Per assertion:

| Assertion | Smoke result |
|---|---|
| X-ARRIVE, X-GAP, X-WHY, X-K4 = VP-H2 | PASS on 55 |
| X-PATH | PASS 44, PARTIAL 12 |
| X-BAND, X-MERGE, X-EVT, X-WARM | PARTIAL (each lacks a probe field) |
| X-DST | PARTIAL 4: D1 passes on S27 and S30-S32; D2/D3 need `dnew`/`wnew` |
| X-VOLINV | PARTIAL on S15-S18 |
| X-ALERT | FAIL 54 (dedupe and 4-of-5 on the old class numbering) |
| VP-H3 | FAIL 55 (old messages carry "(not an edge)", not "not a trade signal") |
| X-CAPS | FAIL 4 (S08 and others draw up to 104 labels against the ARCH worst case of 54) |
| X-DOL, X-CHAL, VP-R6 | NOT APPLICABLE |
| X-LIFE, X-LEARN | NOT RUN (no pair or learn tag) |
| X-PAR | NOT BUILT |

At run level, X-SCALE fails on the tick trio (S33 vs S35 target identity 0.989 < 0.99), and the exact trio is NOT RUN.
The red-team rows come out as 26 FAIL, 20 INCOMPLETE, 13 NOT RUN and 1 PASS.

## Honest limitations

1. **The Phase 6 probe does not exist yet.** Every DOL clause that needs a `_p` field reports NOT APPLICABLE until
   `apex_probe.pine` and the SUT-R export provide it, so a real Phase 6 verdict needs the probe. The probe semantics
   assumed here, recorded so the probe author can match them or override them in the title map, are:
   - candidate fields are the F-30b inputs read before that bar's takeover decision;
   - `tt dest` is the destination state of the shown target's trade-through on that bar;
   - `sel dest` is the M06 selected event's destination;
   - `insert near ATR` is the new point candidate's distance to the nearest live candidate of its merge class.
2. **Engine bars.** Without `_p engine bar`, engine bars are read as confirmed bars with a defined `_p ATR14` (R-78: an engine bar needs `dataOK`; R-32: the first engine bar is 13), and without those as every bar.
   This only matters where the engine TF differs from the chart.
3. **APPROX modes:**
   - X-ARRIVE without the insertion price uses the first appearance of a key on an insertion bar.
   - X-EVT without `life key0` keys a sweep by the side's t−1 target only when that target left by lifecycle (why 2); other sweeps are counted as unkeyed.
   - Class 9 without `tt dest` uses candles plus a key change.
   - X-BAND, X-WHY and X-MERGE without key exports read identity from price.
4. **Not observable in the result schema:**
   - X-EVT "one event per side per bar" needs `life count`.
   - X-MERGE creation pairs need `insert near ATR`.
   - X-HTFQ needs exported rows.
   - X-CHAL needs the candidate fields.
   - VP-R6 classes 10-12 need `sel dest`/`sel ranked`.
   - Class 13 (event time) and class 15 keys are only deduped through `alert key`; their triggers are not derived.
5. **SUT-P strings.** `run_stress.mjs` keeps no tooltips and cuts label text at 80 characters. On SUT-P runs the
   VP-H3 tooltip clauses are NOT APPLICABLE, and a label of exactly 80 characters skips the last-line clause. SUT-R
   results (`implementation: python`) are judged in full.
6. **VP-H3 (g)-(j)** are not covered here. They are the script-source and R-112 clauses: no input or table text
   outside the rendered strings, and the chart notice. They need the source lint or a TradingView look.
7. **R-19 replay.** A bar with no leading side breaks the takeover count. With no leading side the shown side is kept
   while its T exists, and it is dropped when T goes.
8. **Default runs.** Class 9 is the only enabled class unless `--class8 on` or V-ALERTS is used (DEV-71). Class 8
   placement is read only with class 8 on. Default runs assert 0 class 8 messages.
9. **X-DST D1.** D1 compares windows by local date in the session's zone. A window cut by the file start or end (or
   by a start-up gate at bar 0) is judged on its inner edge only. A shift of exactly one hour is an offset error. Any
   Asia shift breaks the fixed-Tokyo rule. Other mismatches are reported, not failed.
10. **X-PAR** delegates to `apex/APEX_TESTS/phase6/parity` (entry `x_par`, `check_pair` or `compare`). It is NOT BUILT
    until that module exists.
11. **Red-team checks owned by other tools are external**, so their rows are INCOMPLETE at best. These are VP-D4,
    VP-D7, VP-D10, VP-R2, VP-R4, VP-R5, P6-S1, OT T7/T10, the dataset runs D1-D7 and the unit cases. C-ids are read from
    `check_stress.py`'s `summary.json`; a sub-letter (C2a, C3c, …) is read from its main check.
