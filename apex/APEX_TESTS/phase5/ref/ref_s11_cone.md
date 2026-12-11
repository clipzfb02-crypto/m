# ref_s11_cone · usage card (BUILD_PLAN S11 behavioural reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s11_cone.py`.
  - Library + CLI: `compute` (the default command), `e1-check` and `poly-check`.
  - Tests: `tests/test_ref_s11_cone.py`.
  - Pine twin: `tests/fixtures/s11_probe.pine` (48 plots, one cone polyline).
- **For:**
  - the S11 step writer (BUILD_PLAN S11, M20 Forecast: U3 cone, coverage ring, EM_H, FQS; split S11a rings + quantiles, S11b coverage + FQS + rendering);
  - Phase 6 SUT-R (VALIDATION_PLAN §1.1).
- **Written:** 2026-12-06 by the S11 test-support agent (BUILD_PLAN process rule 6).
- **Verified:** 2026-12-06 by an independent verifier, who did not write it (section 9). A second implementation written from ARCH §9.2/§9.3/§6.3 and MATH F-19/F-37…F-43 (its own Pine ATR, `ta.percentrank` tercile and dt HOLE; brute-force re-sort of every ring on every bar) equals the reference on every compared column and bar of nine runs, apart from three documented conventions. No formula defect was found. Changes: a `u0_band: "tercile"` option (FORECAST §8.3's literal formula for plots 13-14 in U0), the template-HOLE wording in section 2.1, and a note that the E1 verbatim check at W = W_g is vacuous on these files.
- **Independence:** written only from these sources:
  - ARCH §9.2, §9.3, §6.1, §6.3, §6.4, §4.2 E0/E12, §4.3 V1, §13.5, §13.6, §16.2, §17.3, and the red teams RT_pine P-16 and RT_math M-3, M-13, M-15, M-28;
  - MATH F-02, F-05, F-06, F-19, F-37…F-43, EX-13, EX-14, EX-15, EX-22, EX-29;
  - FORECAST §3.1-§3.7, §4.1-§4.3, §7.3, FI-1/2/3/13/16;
  - E1 `e1_eval.py` (`rolling_q_group`, the U3 band code: agreement only) and E14 `e14ref.py`;
  - the Pine docs mirror (`math.round`, `ta.percentrank`, `ta.atr`, `array.binary_search_*`, `array.includes`, `syminfo.root`, `syminfo.type`);
  - `refcommon.py`, `ref_s3_atr.py`, `ref_s6_sessions.py`, `ref_s9_vol.py` and `compare_pinets.py`.

  It never reads `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`.
- **Rule when documents differ:** ARCH wins. Section 5 names every difference and its measured size.

## 1. What the S11 card compares, and what this reference supplies

| S11 acceptance bullet | What is compared | Gate | Status (section 6) |
|---|---|---|---|
| "q10/q50/q90 at k = H equal E1's U3 Python band code (`e1_eval.py`, same ring contents) to ≤ 1e-9 ATR on NQ 1h and ES 5m" | `e1-check`: E1's band code (its grouping, window and lag, with the ARCH Hazen estimator, E1) is run on the ring contents the Pine builds. The inputs are the closes, the ATR, the Pine's own `terc [L2]` and HOLE plots, and the HOLE skip. It is compared with the Pine's `PARITY S11 q10H/q50H/q90H [L2]`. `compare_pinets` also checks the same plots against the reference columns `q10H/q50H/q90H` | \|Δ\| ≤ 1e-9·max(1, \|q\|), na == na, every bar | twin: 0 mismatches. NQ 1h max 5.6e-11 on 5,614 bars; ES 5m 4.7e-10 on 7,356 bars. Reference: engine vs E1 port ≤ 1.5e-13 on every run; port vs E1 verbatim (type 7) 0.0 |
| **A-19:** "k = H quantiles from the incremental mirror equal a full re-sort on every bar of a 3,000-bar window" | (a) offline (recommended, no Pine code): `e1-check` recomputes every bar's quantiles from scratch over the ring window (`np.quantile`, Hazen), so a pass on ≥ 3,000 consecutive bars is the A-19 parity. (b) in-Pine (optional): `PARITY S11 a19Diff [L2]` over a debug window vs the reference's `a19Diff` (`--a19 3000 --a19-start BAR`) | (a) the e1-check gate. (b) a19Diff == 0 on every window bar, na outside | reference: 0 mismatches in 27,000 comparisons (3 p × 3 terciles × 3,000 bars) on all 9 runs |
| "full-history coverage on NQ 1h is within 3 pp of 0.80 (E1 U3)" | `summary.coverage_full`. Every bar whose displayed band is the tercile band (NORMAL/PROVISIONAL) is scored at t + H. It becomes the Pine's number once the Pine's q10H/q90H equal the reference | literal: \|ĉ − 0.80\| ≤ 0.03 | **CONFLICT:** NQ 1h at H = 60 gives 0.7363 (−6.4 pp; Wilson on n_eff 62.5 [0.616, 0.830]). This is the ARCH algorithm, not a defect (section 5, E9). At H = 20 it gives 0.7801 (passes) and on NQL_1h at H = 60 0.7887 (passes). Proposed reading in section 4 |
| "status changes occur at the bar counts predicted by ARCH §9.2 (± tercile variation; reported) where no cap applies (NQ 1h at H = 20; BTC 1h at H = 60)" | `PARITY S11 coneCode [L2]` vs `coneCode` (exact, every bar); `summary.status_timeline` (first bar of each status, actual vs MATH F-40/EX-15) | exact; the timeline is reported | NQ 1h H = 20: U0 732 (pred 732), PROVISIONAL 790 (1,120), NORMAL 1,231 (2,020). BTC 1h H = 60: 1,174 (1,174), 1,941 (2,360), 4,625 (5,060). Early by tercile variation (section 6) |
| **caps:** ES 5m and NQ 1h at H = 60 stay PROVISIONAL with the CME text at every n_eff ≥ 10; ES 5m at H = 20 and BTC 1h at H = 60 reach NORMAL at n_eff ≥ 25; a 15m chart at H = 40 shows the 15m cap text | `coneCode` (status, style, text, cap, raw class) exact; `summary.cap_check` | exact; `cap_check.pass` | pass on all 9 runs: ES 5m 0 NORMAL in 5,581 (full: 14,367) n_eff ≥ 10 bars; NQ 1h 0 in 3,810; ES 5m H = 20 NORMAL from bar 1,975; BTC NORMAL from 4,625; NQ 15m H = 40 cap 1, text 2, never NORMAL |
| "with *Range needed for markers = Full* no marker appears there" | not observable before markers exist; this reference supplies the status (never NORMAL on those runs) | marker step | — |
| "the polyline rebuild count ≤ the number of signature changes" | `poly-check`: at the end of the run there is exactly one closed cone polyline with 2(H + 1) points, equal to the reference polygon. The count itself is a desk check (section 2.5) | points 1e-9·max(1, \|price\|) | twin: 122 points, max 6.9e-9 (NQ), 9.2e-10 (ES) |
| G5 IDENTICAL on the q10/q90 plots | harness (`step_gate.sh`), not this reference | — | — |
| Interfaces `coneQ(k, τ)`, `coneStatus`, `nEffH`, `EM_H`, `M_Hg`, `covHat`, `fqs` | same-named reference columns; `cone_at()` for coneQ on the last bar | 1e-9 / exact | twin: all 48 columns MATCH |

## 2. What S11 must add to the Pine

### 2.1 The formulas (`tests/fixtures/s11_probe.pine` is a complete, running twin)

These points are where a plausible implementation diverges. The twin implements every one of them, and its plots equal the reference on 6,271 + 8,000 + 8,000 bars.

```pine
// constants (ARCH §17.3, §9.2, §9.3; MATH F-37, F-42)
W    = 33 * H                                    // every anchor, every tercile; push to W, then overwrite the oldest
S    = math.max(1, math.round(H / 12.0))         // math.round: ties UP (docs); H = 60 -> 5, H = 20 -> 2, H = 40 -> 3
NCOV = math.ceil(25.0 * H / S)                   // H = 60 -> 300, 20 -> 250, 40 -> 334 (RT_math M-13: ceil)
EMC  = 0.42156 * math.sqrt(H)                    // F-41 fallback (ARCH prose rounds it to 0.4216)
K    = {1, 3, round(H/6), round(H/3), round(H/2), round(2H/3), round(5H/6), H}, de-duplicated, ascending
       // H = 60: 1 3 10 20 30 40 50 60; H = 20: 1 3 7 10 13 17 20 (round(10/3) = 3 duplicates 3)

// tercile (F-19, the S9 export): psi = ta.percentrank(A/C, 500); g = psi < 33.33 ? 0 : psi < 66.67 ? 1 : 2; na until bar 513
// HOLE (F-06): the time from the previous bar's close to this bar's open, MINUS the scheduled break time inside it
//   (daily halt, weekend; S6 template), exceeds 240 min. Holidays and early closes are not predicted (F-24), so they
//   count: NQ 1h has 5 (Good Friday x2, Thanksgiving, Dec 24-25, Jan 1); a 13:00 -> 18:00 holiday halt is 4 h after
//   the 17:00 break is removed, so it is not a HOLE (ARCH §20.2 R-60). The S11 Pine reads the S3/S6 flag; it does not recompute it.

// 1. ring appends, engine bars only (ARCH §4.2 E12): for each k in K, s = bar_index - k
//    skip if s < 0, A[k] na or <= 0, terc[k] na, or ANY HOLE on bars s+1..t   (GAP windows are kept, RT_math M-3)
holeCum += hole ? 1 : 0                          // var int; "no HOLE in (s, t]" == holeCum - holeCum[k] == 0
z = (close - close[k]) / A[k]   ->  ring (k, terc[k])     // the ORIGIN's tercile, not the current one

// 2. sorted mirror at k = H only: remove the overwritten value, insert z. Use a lower bound for both, as in the twin:
//    array.binary_search_leftmost returns "the next smallest element to the left" when the value is NOT found (docs),
//    so it is not an insert position; array.binary_search_rightmost(m, z) is one when z is absent (the size-0 case
//    needs its own branch). Removal: the old value is always present.
// 3. q10H/q50H/q90H = Hazen of the CURRENT tercile's k = H mirror; kappa = p*n/100 - 0.5, clamp to x(0) / x(n-1)
//    (MATH F-38, EX-13). Not array.percentile_linear_interpolation (rule undocumented).
// 4. status from the k = H ring sizes (nT = current tercile, pooled = all three; MATH F-40, ARCH §6.3):
stRaw = na(terc) ? NONE : nT >= 25*H ? NORMAL : nT >= 10*H ? PROVISIONAL : pooled >= 10*H ? U0 : NONE
capC  = 15m..30m and H > 20 ? 1 : (EQIDX or ENERGY) and 5m..60m and H >= 40 ? 2 : 0   // the 15m cap wins
st    = capC != 0 and stRaw == NORMAL ? PROVISIONAL : stRaw
style = NORMAL solid; PROVISIONAL dashed; U0 solid iff pooled >= 25H and capC == 0, else dashed; NONE none
// asset class (MATH F-05): only when syminfo.type == "futures": root in ES MES NQ MNQ YM MYM RTY M2K -> EQIDX,
// CL MCL -> ENERGY. A stock called "ES" is not EQIDX.
// 5. band: NORMAL/PROVISIONAL = q10H/q90H; U0 = Hazen of the union of the three k = H rings; NONE = na
//    (U0 is DESIGN-SILENT for the plots: FORECAST §8.3 literally gives the current tercile's q there; section 5)
//    rangeQ10/rangeQ90 = close + A * band (price)
// 6. M_Hg = Hazen median of |z| over the current tercile's k = H ring (the twin's two-sorted-run selection, no sort);
//    EM_H = A * (nT >= 10H ? M_Hg : EMC); emModel = nT < 10H or terc na
// 7. coverage ring (F-42, FI-13): an origin on an engine bar with tau % S == 0, bar_index >= 513 and st in
//    {NORMAL, PROVISIONAL}, freezing (bar, C, A, q10H, q90H, terc). It is scored on the first engine bar with
//    bar - bar0 >= H using C at bar0 + H. A HOLE on bars bar0+1..bar0+H discards it (counted). The ring keeps the
//    last NCOV scored origins. covHat = in/count, shown only when count*S/H >= 25. tau = floor(time / tf_ms).
// 8. FQS (F-43): 100 * qN * qCov * qData * qReg, na while terc is na (EX-22: 50.0)
// 9. last bar (ARCH §4.3 V1): sort every anchor ring of terc (all three terciles in U0) once; Qhat_k(10/90) Hazen;
//    Qtilde_0 = 0; sqrt(k) interpolation between adjacent anchors (F-39, EX-14); empty anchors are skipped.
//    polygon = (T + k, C + A*Qtilde_k(90)) for k = 0..H, then (T + k, C + A*Qtilde_k(10)) for k = H..0, closed.
```

### 2.2 The export contract (titles, units, na rules)

Permanent data-window plots (ARCH §13.6, `display.data_window`). These stay after S20:

| # | Title | Reference column | Unit | na rule and warm-up | Compare |
|---|---|---|---|---|---|
| 13 | `Range q10 at H [L2]` | `rangeQ10` | price | na while the status is NONE or A is na. In U0 it is the **pooled** band (the drawn band; DESIGN-SILENT, section 5: if the Pine follows FORECAST §8.3 literally, C + A·q10H of the current tercile, run the reference with `--params '{"u0_band": "tercile"}'` and record it). First non-na bar: 1,172 on NQ 1h at H = 60 | 1e-9·max(1, \|x\|) |
| 14 | `Range q90 at H [L2]` | `rangeQ90` | price | as row 13 | 1e-9·max(1, \|x\|) |
| 15 | `Range coverage [R]` | `covHat` | **fraction 0-1** (plot the fraction, not percent: `compare_pinets` has no scale) | na until covNeff = count·S/H ≥ 25. First bar 4,019 on NQ 1h with the template HOLE; **never** with the dt HOLE (section 2.3) | 1e-9 |

Transient parity plots (titles start with `PARITY`; S20 removes them). ARCH §16.2 allows at most 31 at any step, and S3 already uses 10, so count these in `STEP_LOG.md`. **Required (9):**

| Title | Column | Unit / type | na rule | Compare |
|---|---|---|---|---|
| `PARITY S11 q10H [L2]`, `… q50H [L2]`, `… q90H [L2]` | `q10H`, `q50H`, `q90H` | z (ATR units) of the current tercile's k = H ring | na when terc is na or that ring is empty. Defined in **every** status, U0 and NONE included. First value bar 595 on NQ 1h | 1e-9·max(1, \|q\|); also the `e1-check` input |
| `PARITY S11 coneCode [L2]` | `coneCode` | `st + 10·style + 100·text + 1000·capC + 10000·stRaw` (int). Codes: st/stRaw 0 NONE, 1 U0, 2 PROVISIONAL, 3 NORMAL; style 0/1/2 none/solid/dashed; text 0-5 (below); capC 0/1/2 | never na | exact |
| `PARITY S11 nHPack [L2]` | `nHPack` | `n0 + 1e4·n1 + 1e8·n2` (the three k = H ring sizes) | never na | exact |
| `PARITY S11 covPack [L2]` | `covPack` | `covN + 1e3·covIn + 1e6·covBelowN + 1e9·covAboveN` (the scored ring) | never na | exact |
| `PARITY S11 EM_H [L2]` | `EM_H` | price | na when A is na or ≤ 0 | 1e-9·max(1, \|x\|) |
| `PARITY S11 M_Hg [L2]` | `M_Hg` | ATR units | na when terc is na or the ring is empty | 1e-9·max(1, \|x\|) |
| `PARITY S11 fqs [L2]` | `fqs` | 0-100 | na while terc is na | 1e-9·max(1, \|x\|) |

The text codes are the path-end label line 2 and the status text (`TEXT_NAME`):
- 0: "" (NORMAL);
- 1: "range provisional (n_eff X)";
- 2: "range provisional beyond 20 bars on 15m (E17)";
- 3: "range provisional beyond 40 bars on CME 5m-1h (E17)";
- 4: "not regime-adjusted" (U0);
- 5: "not enough history for a range (needs ≈ N more bars)", with N = max(0, 10H − pooled) (RT_math M-28).

**Optional** (triage or debug; each one counts toward the 31):
- `PARITY S11 noneWait [L2]` (`noneWait`: N on NONE bars, else na; exact);
- `PARITY S11 n7Wait [L2]` (`n7Wait` = 3·(10H − nT) while terc is valid and nT < 10H, else na; the N7 reason count; exact);
- `PARITY S11 a19Diff [L2]` (`a19Diff`: max |mirror − re-sort| over p ∈ {10, 50, 90} and the three terciles on every bar of a debug window, 0 even with empty rings, na outside; compare with a reference run at the same `--a19 N --a19-start BAR`);
- `PARITY S11 covHatRaw [L2]` / `covNeff` (1e-9).

The reference writes 54 per-bar columns (plus `time`). The twin's 48 plots cover all of them except `integFlag`, `nEffH` and `nEffPool` (both derivable from `nHPack`), `covLo`/`covHi` and `a19Diff`.

**Inputs the reference takes from the same run** (`--inputs-from-pinets RUN.json`):
- `terc [L2]` (the S9 export; `--terc-title`);
- the HOLE flag `PARITY S3 HOLE flag [L3]` (`--hole-title`).

This makes "same ring contents" literal. If the S9 or S3 titles have changed by then, pass the new titles. Without `--hole-title`, the reference uses its own rule: `template` (the ARCH F-06 rule with the S6 break calendar), or `--params '{"hole_rule": "dt"}'` (the S3 rule today).

### 2.3 Harness facts found by running the twin

1. **The HOLE rule decides the ring contents.**
   - S3's HOLE today is the "dt" rule (`dtMin − tf > 240`; STEP_LOG S3 Decision 1). On NQ 1h it flags 64 bars, weekends included. ARCH F-06's rule ("not a scheduled break", S6 template) flags 5 (holidays).
   - Under the dt rule at H = 60 on NQ 1h:
     - 3,192 of 5,698 k = H windows are skipped (template: 240);
     - U0 starts at bar 1,917 (template: 1,172) and PROVISIONAL at 2,943 (1,594);
     - the coverage ring discards 152 of 288 origins, so `Range coverage [R]` is **never** shown (n_eff stops at 10.4);
     - full-history coverage is 0.710 on 1,405 bars.
   - ES 5m (7 dt HOLE bars) is barely affected.
   - S11 therefore needs S6's narrowed HOLE. If the Pine's HOLE is still the dt rule at S11, the parity gates still hold when the reference reads the Pine's HOLE plot, but the timeline, caps and coverage numbers of section 6 do not apply. Run the reference with `--params '{"hole_rule": "dt"}'` to get the matching numbers, and record it in STEP_LOG.
2. **PineTS stores series values rounded to 10 decimals.**
   - z = ΔC/A then differs from full precision by ≤ 1e-10 relative: e1-check max 5.6e-11 on NQ 1h and 4.7e-10 on ES 5m (|q| up to 13), inside 1e-9.
   - On BTC 1h 2012 (A ≈ 0.002-0.05 USD) the rounding of A moves the quantiles by up to 4e-7. The quantile, band, range, M_Hg and EM_H columns then fail the 1e-9 rule; every exact column, the coverage ring and the polygon still match.
   - `--params '{"atr_round": 10}'` rounds A the same way and gives MATCH on all 48 columns (e1-check 5.0e-11). TradingView does not round, and the S11 gate datasets are NQ 1h and ES 5m.
3. **A historical run rebuilds the polylines once** (at `barstate.islastconfirmedhistory`). `run_pinets.mjs --drawings` returns the end state, so `poly-check` sees one closed polyline of 2(H + 1) points. An Expected Path polyline or line with another point count is ignored. A NONE status on the last bar means no cone polyline may exist.
4. **Tercile variation is large on short files.**
   - On NQ 1h the first tercile reaches 10H at bar 1,594 and 25H at 4,212, while the other two reach 25H only at 5,407 and 5,648.
   - The status flips PROVISIONAL ↔ U0 114 times as g changes, and every flip is a status change. Compare `coneCode` exactly, not the timeline.
5. **Cost:** the 48-plot twin with its polyline runs in 3.5 s (NQ 1h, 6,271 bars) and 4.1 s (8,000 bars of ES 5m or BTC 1h). `--drawings` adds no measurable time.

### 2.4 What the reference cannot see

- The marker gate ("Range needed for markers = Full") and the cone's colour (S17).
- The path-end label text, as a string (the code is exported).
- The tooltip wording ("80% of closes H bars ahead fell inside this range"; the L-PCT whitelist).
- Any realtime-tick behaviour. The cone stays anchored at the last confirmed bar on unconfirmed ticks (ARCH §13.5); the offline tick replay owns that.

### 2.5 Static checks PineTS cannot make (grep or desk check)

- Mirrors exist for k = H only. Every other anchor ring is sorted only inside the last-bar block (A-19; ARCH §4.3 V1).
- Polyline rebuild:
  - it happens only on `barstate.islastconfirmedhistory or (barstate.islast and barstate.isconfirmed)` **and** a changed signature (ARCH §4.3 V1: x0, H, scenario state, cone status, rounded quantiles);
  - a `var` rebuild counter ≤ a `var` signature-change counter (Debug display) is the S11 card's "rebuild count ≤ signature changes".
- Ring appends happen inside the engine block (`barstate.isconfirmed and dataOK`), and the HOLE test covers bars s+1..t, not only bar t.
- The coverage origin freezes q10H/q90H of the **current tercile** (not the U0 pooled band: U0 issues no origin, FI-13).
- Each cap is one constant block (`CAP_RULES` in the reference), so a VP-D4 lift is a one-line change.
- `syminfo.type == "futures"` is tested before the root (F-05).
- The ring storage is `var`. W·|K|·3 = 1,980·8·3 = 47,520 floats at H = 60, and 95,040 at H = 120 (ARCH §6.4 budget).

## 3. Commands

Run from the repository root. `out/` directories are git-ignored.

```bash
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref; P5=apex/APEX_TESTS/phase5; D=apex/validation/data
EX=$($PY -c "import sys; sys.path.insert(0, '$R'); import ref_s11_cone as s; print(','.join(s.EXACT_COLUMNS))")

# 1. PineTS runs of the S11 script, WITH --drawings (the cone polyline for poly-check). Default Horizon (Auto):
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/NQ_1h.csv.gz  --tf 60 --symbol NQ  --drawings --out $P5/out/S11_NQ60.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/ES_5m.csv.gz  --tf 5  --symbol ES  --bars 8000 --drawings --out $P5/out/S11_ES5.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --drawings --out $P5/out/S11_BTC60.json
#    the cap / timeline runs set the Horizon input (keyed by its title; match the option type of your input):
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/NQ_1h.csv.gz  --tf 60 --symbol NQ  --inputs '{"Horizon": "20"}' --drawings --out $P5/out/S11_NQ60_H20.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/ES_5m.csv.gz  --tf 5  --symbol ES  --bars 8000 --inputs '{"Horizon": "20"}' --drawings --out $P5/out/S11_ES5_H20.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/NQ_15m.csv.gz --tf 15 --symbol NQ  --inputs '{"Horizon": "40"}' --drawings --out $P5/out/S11_NQ15_H40.json

# 2. the reference on the SAME ring inputs (terc and HOLE read from the run), one per PineTS run.
#    Add --params '{"H": 20}' / '{"H": 40}' for the Horizon runs (the reference's H must equal the script's).
$PY $R/ref_s11_cone.py --data NQ_1h --inputs-from-pinets $P5/out/S11_NQ60.json --terc-title "terc [L2]" \
     --hole-title "PARITY S3 HOLE flag [L3]" --out $P5/out/ref_S11_NQ60.csv.gz          # (+ .meta.json, .summary.json)
$PY $R/ref_s11_cone.py --data ES_5m --bars 8000 --inputs-from-pinets $P5/out/S11_ES5.json --terc-title "terc [L2]" \
     --hole-title "PARITY S3 HOLE flag [L3]" --out $P5/out/ref_S11_ES5.csv.gz
#    (same pattern for BTC 60 and the three Horizon runs; BTC 2012 in PineTS: add --params '{"atr_round": 10}', 2.3 item 2)

# 3. per-bar parity (exit 0 match, 1 mismatch, 2 cannot compare)
$PY $R/compare_pinets.py --pinets $P5/out/S11_NQ60.json --ref $P5/out/ref_S11_NQ60.csv.gz \
     --map "Range q10 at H [L2]=rangeQ10" --map "Range q90 at H [L2]=rangeQ90" --map "Range coverage [R]=covHat" \
     --map "PARITY S11 q10H [L2]=q10H" --map "PARITY S11 q50H [L2]=q50H" --map "PARITY S11 q90H [L2]=q90H" \
     --map "PARITY S11 coneCode [L2]=coneCode" --map "PARITY S11 nHPack [L2]=nHPack" \
     --map "PARITY S11 covPack [L2]=covPack" --map "PARITY S11 EM_H [L2]=EM_H" --map "PARITY S11 M_Hg [L2]=M_Hg" \
     --map "PARITY S11 fqs [L2]=fqs" --exact coneCode,nHPack,covPack --report $P5/out/S11_cmp_NQ60.md
#    (+ --map "PARITY S11 noneWait [L2]=noneWait" --map "PARITY S11 n7Wait [L2]=n7Wait" with --exact noneWait,n7Wait
#     for the optional plots; the warm-up map comes from the sidecar: do not pass --warmup)

# 4. the E1 U3 bullet in its literal form, and A-19 (offline re-sort on every bar); exit 0 / 1 / 2
$PY $R/ref_s11_cone.py e1-check --pinets $P5/out/S11_NQ60.json --data NQ_1h --hole-title "PARITY S3 HOLE flag [L3]" \
     --report $P5/out/S11_e1_NQ60.json
$PY $R/ref_s11_cone.py e1-check --pinets $P5/out/S11_ES5.json --data ES_5m --bars 8000 --hole-title "PARITY S3 HOLE flag [L3]"
#    defaults: --q-titles "PARITY S11 q10H [L2],PARITY S11 q50H [L2],PARITY S11 q90H [L2]" --terc-title "terc [L2]"

# 5. the cone polygon at the end of the run (needs --drawings in step 1 and the step-2 summary of the same run)
$PY $R/ref_s11_cone.py poly-check --pinets $P5/out/S11_NQ60.json --summary $P5/out/ref_S11_NQ60.summary.json

# 6. coverage, status timeline and caps: read the step-2 summaries (no Pine-side computation needed)
$PY -c "import json,sys; s=json.load(open(sys.argv[1])); print(s['coverage_full']['all'], s['status_timeline']['first_bar'], s['status_timeline']['predicted_bar'], s['cap_check'])" $P5/out/ref_S11_NQ60.summary.json

# 7. optional in-Pine A-19: a debug window [BAR, BAR + 3000) in the script, plotted as "PARITY S11 a19Diff [L2]"
$PY $R/ref_s11_cone.py --data NQ_1h --inputs-from-pinets $P5/out/S11_NQ60.json --hole-title "PARITY S3 HOLE flag [L3]" \
     --a19 3000 --a19-start 3271 --out $P5/out/ref_S11_NQ60_a19.csv.gz
$PY $R/compare_pinets.py --pinets $P5/out/S11_NQ60.json --ref $P5/out/ref_S11_NQ60_a19.csv.gz --map "PARITY S11 a19Diff [L2]=a19Diff"

# 8. the reference alone on the lab (what section 6 records)
$PY $R/ref_s11_cone.py --data NQ_1h --a19 3000 --e1-parity            # -> out/ref_s11_cone_NQ_1h.csv.gz (+ sidecars)
$PY $R/ref_s11_cone.py --data NQ_1h --params '{"H": 20}' --a19 3000 --e1-parity
$PY $R/ref_s11_cone.py --data ES_5m --bars 8000 --a19 3000 --e1-parity
$PY $R/ref_s11_cone.py --data ES_5m --bars 8000 --params '{"H": 20}' --a19 3000 --e1-parity
$PY $R/ref_s11_cone.py --data BTC_1h --bars 8000 --a19 3000 --e1-parity
$PY $R/ref_s11_cone.py --data NQ_15m --bars 8000 --params '{"H": 40}' --a19 3000
$PY $R/ref_s11_cone.py --data ES_5m --a19 3000 --e1-parity
$PY $R/ref_s11_cone.py --data NQL_1h --tf 60 --symbol NQ --a19 3000 --e1-parity
$PY $R/ref_s11_cone.py --data BTC_1h --a19 3000

# 9. the twin end to end (what section 6 records; the twin's HOLE is the dt rule, its titles are the column names)
node apex/validation/pine/run_pinets.mjs --script $R/tests/fixtures/s11_probe.pine --data $D/NQ_1h.csv.gz --tf 60 --symbol NQ \
     --drawings --out $R/out/s11/probe_NQ60.json
$PY $R/ref_s11_cone.py --data NQ_1h --inputs-from-pinets $R/out/s11/probe_NQ60.json --terc-title terc --hole-title holeBar \
     --out $R/out/s11/ref_NQ60.csv.gz
$PY $R/compare_pinets.py --pinets $R/out/s11/probe_NQ60.json --ref $R/out/s11/ref_NQ60.csv.gz --auto-map --exact "$EX"
$PY $R/ref_s11_cone.py e1-check --pinets $R/out/s11/probe_NQ60.json --data NQ_1h --q-titles q10H,q50H,q90H \
     --terc-title terc --hole-title holeBar
$PY $R/ref_s11_cone.py poly-check --pinets $R/out/s11/probe_NQ60.json --summary $R/out/s11/ref_NQ60.summary.json

# 10. self-tests (41 tests, about 70 s including three PineTS twin runs; TMPDIR keeps temp files in the scratchpad)
PATH=/opt/node22/bin:$PATH TMPDIR=$SP/tmp $PY $R/tests/test_ref_s11_cone.py -v
```

Triage parameters (`--params`, recorded in the sidecar):
- `hole_rule`: `"template"` (default, F-06), `"dt"` (S3 today) or `"none"`.
- `quantile`: `"linear"` (E1's pandas type 7) to show an estimator slip. Hazen and type 7 differ by up to 0.80 ATR on the same rings.
- `atr_round: 10` for the PineTS rounding of A.
- `u0_band: "tercile"` (FORECAST §8.3 literal for plots 13-14 in U0) or `"na"`, `cov_status: "any"` (FI-13 off), `cap_15_30` / `cap_cme: false` (what a VP-D4 lift would show).
- `asset_class`: overrides the F-05 class of `--symbol`.
- `engine: "all"`.

## 4. Tolerances and gates

- **Float columns:** |Δ| ≤ 1e-9·max(1, |ref|), na == na (VALIDATION_PLAN §1.2; the `compare_pinets` default). This applies to:
  - the quantiles (ATR units);
  - range q10/q90 and EM_H (price);
  - M_Hg, covHat and fqs.

  The S11 card states "≤ 1e-9 ATR" for the quantiles. Values reach |q| ≈ 13, so 1e-9·max(1, |q|) is at most 1.3e-8 ATR; the measured worst case is 4.7e-10.
- **Exact columns:** `EXACT_COLUMNS` (terc, HOLE/GAP/integ flags, engine, ring sizes, every status/style/text/cap code, coneCode, the waits, emModel, every coverage counter and covPack, gAge, qReg).
- **Warm-up:** `terc` and `gAge` are compared from bar 513. PineTS's unguarded `ta.percentrank` has values on bars 500-512, which the S9 card gates. Every cone column is compared from bar 0, because the na pattern is part of the contract. The sidecar carries the map; do not pass `--warmup`.
- **e1-check:** the same rule on the three q plots, every bar, plus na == na. It passes only if at least one bar has values.
- **poly-check:** exactly one closed polyline with 2(H + 1) points, each within 1e-9·max(1, |price|) and with the same bar index. With reference status NONE, no such polyline may exist.
- **A-19:** a19Diff == 0 exactly (the mirror and the re-sort hold the same multiset, so the Hazen values are bit-identical).
- **Caps:** `cap_check.pass`, i.e. under a cap there is no NORMAL bar and text code 2/3 is on every PROVISIONAL bar. `coneCode` must match exactly.
- **Full-history coverage on NQ 1h (proposed reading; the step writer records the decision):**
  1. Pine = reference exactly, through rangeQ10/rangeQ90 and q10H/q90H. Then the Pine's full-history coverage **is** the reference's 0.7363 at H = 60.
  2. The "within 3 pp" check is read where no cap applies:
     - NQ 1h at H = 20: 0.7801 (−2.0 pp);
     - or the longer NQL_1h at H = 60: 0.7887 (−1.1 pp).
  3. The H = 60 figure is recorded as the known CME 1h shortfall behind the ARCH §6.3 cap (E9). ARCH §9.2's tooltip itself states "CME 1h: as low as 0.69".

  The literal bullet on NQ 1h at H = 60 fails by 3.4 pp, and no correct implementation can pass it on this file.

## 5. Known differences (ARCH vs research code; ARCH wins)

| # | Difference | Size measured | Where handled |
|---|---|---|---|
| E1 | **Estimator:** E1's band code uses pandas `.quantile` (type 7, linear); ARCH F-38 uses Hazen (type 5) | up to 0.80 ATR on the same rings (q10 at H = 60) | the parity runs E1's grouping/window/lag with Hazen (`e1_u3_band(method="hazen")`); the port is checked against E1 verbatim (type 7): max \|Δ\| 0.0-1.4e-17 on every run |
| E2 | **Window:** E1's pre-registered U3 = W // 3 = 666 per tercile with min_periods = W; E1's U3c = 33·k; ARCH: W_g = 33·H for every anchor, with quantiles from the first value (the status gate decides what is shown) | NQ 1h H = 60 coverage: W 666 0.747-0.753, W 1,000 0.756/0.779, W 1,980 0.736 (`e1_parity.coverage_by_window`) | ARCH's W_g; the e1-check uses W_g and min_periods 1 ("same ring contents") |
| E3 | **HOLE skip:** E1 keeps every window; ARCH skips a window containing a HOLE (GAP windows kept) | 240 of 5,698 k = H windows on NQ 1h (template); 3,192 (dt) | E1's code is fed the origins ARCH keeps (`ring_origins`) |
| E4 | **Tercile:** E1 uses the ewm-ATR/close rank including the current bar; ARCH uses `ta.percentrank` of Pine ATR/close | 99.75-99.91 % agreement (S9 card D3) | both sides get the same g (the Pine's `terc [L2]`) |
| E5 | **U0:** E1's U0 = the last W origins; ARCH's U0 = the union of the three k = H rings, used only while nT < 10H and pooled ≥ 10H | U0 band coverage on NQ 1h: 0.821 (1,289 bars) | ARCH |
| E6 | **Live self-check:** E1 §11.7 says "last 200 cones"; ARCH uses a τ-keyed stride S, ring ⌈25H/S⌉, origins only in NORMAL/PROVISIONAL (FI-13 spec-fill) | — | ARCH |
| E7 | **Scoring:** E14 P2 scores every origin cumulatively with a 3-state gate; ARCH uses the ring above | — | ARCH |
| E8 | **Caps:** E1 has none. ARCH §6.3 / A-44 (decision 2026-12-05): the CME cap from E17 R10.5 and the 15m-30m cap from E17 B1 T5 | they change only the status/style/text; rings, quantiles and the coverage ring are unchanged (a capped PROVISIONAL cone still issues origins) | `CAP_RULES` |
| E9 | **Full-history coverage on NQ 1h at H = 60 = 0.7363**, outside the card's "within 3 pp of 0.80" | see below | section 4 reading |

**E9 in numbers.** The data-lab NQ_1h has 6,271 bars (2025-03-21 … 2026-04-15, SHA-256 `d32fe8a350e78e97…`).
- **Sample:** the tercile band exists on 3,750 scored bars, which is 62.5 independent H = 60 horizons. Wilson 95 % on n_eff is [0.616, 0.830] and contains 0.80.
- **By tercile:** 0.711 / 0.782 / 0.719.
- **By n_eff:** 0.686 on the 993 bars with n_eff ≥ 25, and 0.754 on n_eff 10-25.
- **Other measures:** the stride sample gives 0.730 (n 703); with HOLE "none" it is 0.735. 500-bar blocks swing from 0.54 to 0.99.
- **E1's band code on the same rings:** 0.747-0.779 across W = 666-1,000, Hazen or type 7, and min_periods 10H or W.
- **E1's own pre-registered U3:** 0.773 (holdout 0.787) on its NQ_1h sample, which is a different file.
- **Same file, other horizons and markets:**
  - NQ 1h at H = 20: 0.780;
  - ES_1h at H = 60: 0.724 (H = 20: 0.776);
  - CL_1h at H = 60: 0.765 (H = 20: 0.782);
  - NQL_1h (17,488 bars, 2022-12 … 2025-12) at H = 60: 0.789 (n_eff ≥ 25: 0.808).
- **Conclusion:** the numbers are consistent with regime and sampling noise on a 13-month file, concentrated on CME 1h at long H (the engine matches E1's band code on the same rings). This is the cell ARCH §6.3 caps at PROVISIONAL with no coverage claim.

**DESIGN-SILENT choices.** Each is a parameter; the default follows the nearest ARCH/FORECAST text.
- `hole_rule` "template": the holiday calendar is not predicted, so an unscheduled holiday gap is a HOLE.
- `u0_band` "pooled": the U0 values of plots 13-14 equal the drawn U0 band (FORECAST §3.6 "quantiles from the three rings pooled") and are non-na whenever the status is not NONE (FORECAST §8.3 "na when status NONE"). **Verifier note (2026-12-06):** FORECAST §8.3 writes the plot as C_t + A_t·Q_{H,g_t}, and §3.4 feeds plots 13-14 from the per-tercile k = H mirror, while §3.6 sorts the pooled rings on the last bar only. A Pine that follows §8.3 literally (cheaper: no per-bar pooled selection, which ARCH §16.4 does not budget) plots the current tercile's q10H/q90H in U0. The two differ on every U0 bar (NQ 1h H = 60: 1,289 bars, median 0.95 ATR at q10, up to 4.9; BTC 1h b8000: up to 19.6 ATR), so the step writer picks one, records it in STEP_LOG, and runs the reference with `--params '{"u0_band": "tercile"}'` for the literal reading. Every other column and the drawn polygon are the same under both.
- `cov_status` "band": FI-13.
- On a CME 15m-30m chart with H ≥ 40 the 15m cap text wins (the S11 card: "on a 15m chart at H = 40 the 15m cap text shows").
- `noneWait` is clipped at 0 when g is na after the pooled count has reached 10H.
- `em_fallback_c` = 0.42156: MATH F-41 and FORECAST §3.7. ARCH prose writes 0.4216; the difference is 4e-5·√H ATR. Use 0.42156.
- The status is NONE and EM_H uses the fallback while g is na.
- qData's denominator is H at the start of the data.
- c_s = 0.80 when there is no scored origin.
- Outputs on non-engine bars come from the held state.
- The coverage origin needs q10H and q90H non-na (always true in NORMAL/PROVISIONAL).


### Design rulings that fix the governing setting (ARCH §20.2, 2026-12-06)

| Ruling | Governing setting |
|---|---|
| **R-35** coverage bullet (E9) | Pine = this reference exactly; NQ 1h at **H = 20** within 3 pp of 0.80 (0.780), with Wilson on n_eff; NQ 1h H = 60 (0.736, A-44-capped) and NQL_1h H = 60 (0.789) reported, not gated (BUILD_PLAN S11 and FORECAST §9.2 corrected) |
| **R-36** plots 13-14 in U0 | **`u0_band` "pooled"** (the default) governs; FORECAST §3.4, §8.3 corrected |
| **R-37** constant | 0.42156·√H for the EM_H fallback |
| **R-38** design-silent | `hole_rule` "template" (with R-25's net-of-breaks HOLE), `cov_status` "band", the 15m cap text wins when both caps apply, `noneWait` clipped at 0, status NONE and the EM fallback while g is na, Q_data's denominator H, ĉ_s = 0.80 with no scored origin, outputs held on non-engine bars |

## 6. Recorded runs (2026-12-06; PineTS 0.13.1)

### Inputs

| Dataset | Rows | Span | SHA-256 (first 16) |
|---|---|---|---|
| `NQ_1h` | 6,271 | 2025-03-21 … 2026-04-15 | `d32fe8a350e78e97` |
| `ES_5m` (`--bars 8000` / full) | 8,000 / 16,786 | 2026-01-20 … 2026-03-02 / … 2026-04-15 | `f3d575147e4e7d9d` |
| `BTC_1h` (`--bars 8000` / full) | 8,000 / 130,206 | 2012-01-01 … 2012-11-29 / … 2026-11-29 | `3167d04c12a79065` |
| `NQ_15m` (`--bars 8000` = the whole file) | 5,597 | 2026-01-20 … 2026-04-15 | `9ec9c7f5b462ec09` |
| `NQL_1h` (`--tf 60 --symbol NQ`) | 17,488 | 2022-12-26 … 2025-12-12 | `961545e399139a05` |

### Key statistics (`compute`, default parameters, template HOLE)

| Run | H | Cap | HOLE bars | Full-history coverage (n; n_eff) | Stride sample | First U0 / PROV / NORMAL shown (n_eff-class NORMAL) | MATH EX-15 prediction | Last bar | M_Hg median | EM_H/A median |
|---|---|---|---|---|---|---|---|---|---|---|
| NQ_1h | 60 | CME (2) | 5 | **0.7363** (3,750; 62.5) | 0.7297 (703) | 1,172 / 1,594 / — (4,212) | 1,172 / 2,360 / 5,060 | PROV, covHat 0.747 | 3.632 | 3.452 |
| NQ_1h | 20 | none | 5 | 0.7801 (5,097; 254.9) | 0.7748 (2,531) | 732 / 790 / 1,231 | 732 / 1,120 / 2,020 | NORMAL, 0.708 | 2.066 | 2.042 |
| ES_5m b8000 | 60 | CME (2) | 0 | 0.7812 (5,521; 92.0) | 0.7837 (1,105) | 1,172 / 2,197 / — (4,600) | 1,172 / 2,360 / 5,060 | PROV, 0.760 | 3.792 | 3.265 |
| ES_5m b8000 | 20 | none | 0 | 0.7851 (6,814; 340.7) | 0.7813 (3,407) | 732 / 1,115 / 1,975 | 732 / 1,120 / 2,020 | NORMAL, 0.752 | 1.865 | 1.885 |
| BTC_1h b8000 | 60 | none | 0 | 0.8570 (5,575; 92.9) | 0.8546 (1,114) | 1,174 / 1,941 / 4,625 | 1,174 / 2,360 / 5,060 | NORMAL, 0.930 | 4.301 | 3.599 |
| NQ_15m | 40 | 15m (1) | 1 | 0.7769 (3,788; 94.7) | 0.7720 (1,237) | 952 / 1,564 / — (3,060) | 952 / 1,740 / 3,540 | PROV, 0.668 | 2.670 | 2.666 |
| ES_5m full | 60 | CME (2) | 1 | 0.7844 (14,307; 238.5) | 0.7825 (2,850) | 1,172 / 2,197 / — (4,600) | as above | PROV, 0.773 | 3.896 | 3.728 |
| NQL_1h | 60 | CME (2) | 10 | 0.7887 (14,985; 249.8) | 0.7812 (2,902) | 1,172 / 2,216 / — (4,902) | as above | PROV, 0.807 | 4.191 | 4.066 |
| BTC_1h full | 60 | none | 6 | 0.7929 (127,781; 2,129.7) | 0.7942 (25,483) | 1,174 / 1,941 / 4,625 | as above | NORMAL, 0.743 | 3.033 | 3.041 |

On all nine runs:
- **A-19:** 0 mismatches / 27,000 over the last 3,000 bars.
- **cap_check:** pass.
- **E1 parity** (the seven `--e1-parity` runs):
  - engine vs E1 port (Hazen, same rings): max |Δ| ≤ 1.5e-13;
  - port vs E1 verbatim `rolling_q_group` (type 7, min_periods = W): max |Δ| ≤ 1.4e-17. At W = W_g a tercile ring rarely holds W_g values on these files (NQ 1h: E1 gives no value at W = 1,980, which passes vacuously), so the comparison that carries the validation is the one at E1's pre-registered W = 666 (NQ 1h: 3,353 bars with a value); `port_validated_against_e1` requires at least one non-vacuous window;
  - `port_validated_against_e1` true.

**The cap bullet, by run:**

| Run | Cap | Result |
|---|---|---|
| ES 5m H = 60, b8000 | CME | 5,581 n_eff ≥ 10 bars, 0 NORMAL, text 3 on every one of them |
| ES 5m H = 60, full | CME | 14,367 bars, 0 NORMAL |
| NQ 1h H = 60 | CME | 3,810 bars, 0 NORMAL (n_eff-class NORMAL from bar 4,212, shown PROVISIONAL) |
| ES 5m H = 20 | none | 5,945 NORMAL bars from 1,975 |
| BTC 1h H = 60 | none | 2,921 NORMAL bars (b8000) from 4,625 |
| NQ 15m H = 40 | 15m-30m | `coneCap` 1 on every bar, text 2 on every PROVISIONAL bar, 0 NORMAL |

**The timeline bullet.** U0 starts exactly at the prediction: it is pooled, so it does not depend on the tercile split. PROVISIONAL and NORMAL come 5-850 bars **early**, because MATH EX-15 assumes each tercile receives 1/3 of the origins, while the first tercile to fill (often the current one) gets more. This is the "± tercile variation". The per-tercile fill bars are in `status_timeline.tercile_ring_fill_bar`; for NQ 1h at H = 20, tercile 0 reaches 10H at bar 790, 25H at 1,227 and full 33H at 1,617.

**BTC 1h 2012 (b8000) coverage is 0.857**, above 0.80 by 5.7 pp; across the full 130,206 bars it is 0.793. This is information only: no S11 bullet applies to BTC coverage.

### The twin in PineTS (`tests/fixtures/s11_probe.pine`, dt HOLE, terc and HOLE read from the run)

| Run | compare_pinets (48 columns) | e1-check (max \|Δ\|) | poly-check |
|---|---|---|---|
| NQ 1h (6,271) | MATCH, 299,982 values | pass: q10 5.6e-11, q50 5.2e-11, q90 5.3e-11 (5,614 bars) | pass: 122 points, max 6.9e-9 |
| ES 5m b8000 | MATCH, 382,974 values | pass: 4.7e-10 / 2.0e-10 / 2.5e-10 (7,356 bars) | pass: 9.2e-10 |
| BTC 1h b8000 | MISMATCH on the 10 A-scaled float columns only (PineTS A rounding, 2.3 item 2); MATCH with `atr_round: 10` | fail (4.0e-7) / pass (5.0e-11) with `atr_round: 10` | pass: 5.4e-9 |

### Negative controls (tests; each one must and does fail)

- A q90 plot moved by 1e-6 makes `e1-check` exit 1.
- A polygon point moved by 1e-3 makes `poly-check` exit 1.
- A missing terc plot makes it exit 2, and a different data hash makes it exit 2.
- The BTC 2012 run without `atr_round` fails exactly on the A-scaled columns, with max relative error < 5e-8 and no na mismatch.

## 7. Tests (`tests/test_ref_s11_cone.py`, 41 tests, 69 s, all pass)

| Class | What it pins |
|---|---|
| `TestConstants` | the F-37 anchor sets (ties up, de-dup); the FORECAST §7.3 table (W_g, S, N_cov, NORMAL/PROVISIONAL bars, EM fallback); `math.round` ties up; params validation; the F-05 asset class (`futures` only); the §6.3 caps (15m wins over CME); the status texts |
| `TestQuantiles` | Hazen EX-13, the edges, numpy `method="hazen"` agreement, the two-sorted-run k-th smallest \|z\| vs brute force, Wilson EX-29 |
| `TestSqrtK` | EX-14; exact on a √k law; empty anchors skipped |
| `TestQBuf` | the mirror equals the sorted ring after random pushes and overwrites; capacity validation |
| `TestStatusAndFQS` | F-40 thresholds incl. cap ints; FQS EX-22 = 50.0 |
| `TestEngine` | the engine vs a brute-force replay; the HOLE skip with GAP kept; the U0 pooled band; the coverage ring vs a replay; stride and warm-up; EM fallback and the per-bar status, text, waits and pack identities; the CME cap columns on a synthetic H = 40 run; the polygon |
| `TestHoleRules` | the dt and template rules |
| `TestE1Port` | the port equals E1 `rolling_q_group` verbatim; ring origins feed the engine rings |
| `TestDataLab` | the causal prefix; A-19 on NQ 1h; E1 parity on the same rings; ES 5m parity; the recorded numbers (NQ 1h at H = 60: timeline, cap, coverage 0.736267, the `coverage_by_window` entries); the card caps and timelines (NQ 1h H = 20, ES 5m H = 60/20, BTC 1h H = 60, NQ 15m H = 40); the CLI with the e1-check and poly-check exit codes |
| `TestPineTSProbe` | the twin vs the reference on every column (NQ 1h, ES 5m); BTC 2012 PineTS rounding (fails only on the A-scaled columns, matches with `atr_round: 10`); poly-check; e1-check on the twin |

## 8. Library API (for SUT-R)

`PARAMS`, `STATUS_NAME`, `CAP_NAME`, `CAP_RULES`, `TEXT_NAME`, `COLUMNS`, `EXACT_COLUMNS`, `TOL_COLUMNS`, `WARMUP_BARS` and `Q_TITLES` are module constants.

- **Constants and status:**
  - `horizon_constants(H, tf_min, asset_class)`: H, S, anchors, W_g, N_cov, the EX-15 bar counts, the cap;
  - `anchors_for(H)`, `asset_class_of(root, type_)`, `cone_cap(tf_min, H, asset_class)`, `cone_text(status, cap)`;
  - `cone_status(n_terc, n_pooled, H, g_valid, cap)` returns (status, style, emModel);
  - `fqs_parts(...)`.
- **Quantile primitives:** `hazen`, `quantile_sorted`, `kth_smallest_abs`, `median_abs_hazen`, `wilson`, `QBuf` (ring + sorted mirror).
- **Engine:**
  - `build_inputs(df, tf_min, symbol, params, terc=None, hole=None)` and `hole_flags`;
  - `run_cone(...)` returns (columns, state), and `compute(df, tf_min, symbol, params, terc, hole, a19_window)` returns the per-bar DataFrame;
  - `cone_at(state, ...)` (the last-bar cone with Q̃_k) and `sqrtk_interp`.
- **Agreement with E1:** `ring_origins`, `e1_u3_band`, `e1_parity`.
- **Summaries:** `coverage_full`, `status_timeline`, `summarize`.
- **Checks on a PineTS run:** `e1_check(run, df, tf_min, symbol, ...)` and `poly_check(run, summary)`.
- **CLI:** `main`.

## 9. Independent verification (2026-12-06)

**Method.** A second engine (about 240 lines, scratchpad only) was written from ARCH §9.2, §9.3, §6.3 and MATH F-19, F-37…F-43 before reading `run_cone`. It computes its own `ta.atr(14)` (RMA seeded by the SMA of the first 14 TR, docs `ta.atr`/`ta.rma`), its own tercile (`ta.percentrank`: the share of the previous 500 values ≤ the current one, na if any value in the window is na), its own dt HOLE and GAP, keeps the rings in plain deques, and re-sorts every ring on every bar (so it is also a whole-file A-19 check). The caps were set by hand from ARCH §6.3.

**Per-bar agreement** (50 columns; relative 1e-9, na == na):

| Run | HOLE fed to the second engine | Result |
|---|---|---|
| NQ 1h, H = 60 | its own dt rule (reference `hole_rule: "dt"`, 64 HOLE bars) | every column equal (quantiles ≤ 1.5e-15 relative) except the conventions below |
| NQ 1h, H = 60 | the reference's template flags (5 bars) | same |
| ES 5m b8000, H = 60 and H = 20 | template (0 bars) | same |
| BTC 1h b8000, H = 60 | template (0 bars) | same, plus `engine` on bars 13-14 (A = 0 there; the reference follows S3's `dataOK` = A > 0) |
| NQ 15m, H = 40 (15m cap) | template (1 bar) | same |
| NQ 1h `--bars 1300` (last bar U0), `--bars 1000` (last bar NONE), ES 5m H = 20 `--bars 1100` (last bar U0), NQ 1h H = 20 `--skip 1000 --bars 5000` | template | same |

The three conventions that differ are documented choices, not defects:
- `gAge`/`qReg`: the second engine counted the bars that hold the current tercile (1 on a change bar); the reference counts bars since the change (0 on a change bar), exactly as `ref_s9_vol` (S9 card: `qReg [L2]` is an S9 export). `fqs` differs only on the bars where `qReg` does.
- `emModel` is na, not 1, on the bars before the first engine bar (held state).

**Last-bar polygon** (√k interpolation, Q̃_0 = 0): equal to ≤ 3.6e-12 in price, same bar indices, on NQ 1h, ES 5m (H = 60 and 20), BTC 1h, NQ 15m and both U0 runs (pooled anchors); no polygon on the NONE run.

**Hand checks (a third, vectorised route: every origin s ≤ t − H with g_s = g_t, A_s > 0 and no HOLE on s+1..s+H, the last W_g of them, numpy Hazen):**
- q10H/q50H/q90H and M_Hg at NQ 1h bars 595 (one value in the ring), 1,172, 2,500 (both U0), 4,079 (the Thanksgiving HOLE bar), 4,100 and 6,270 equal the reference to 10 decimals; the pooled U0 band and the EM_H fallback A·0.42156·√60 at bars 1,172 and 2,500 too.
- The HOLE skip: `nHPack` is constant on bars 4,079-4,138 and moves again at 4,139.
- The first U0 bar is 1,172 = 513 + 60 + 600 − 1 (pooled count 600); the first `Range coverage [R]` bar is 4,019 (300 scored origins, n_eff 25.0); no coverage origin has τ mod 5 ≠ 0 (760 origins, across the 2025-11-02 DST change).
- EX-13 (q10 −2.56, q50 0.20, q90 3.28, median |z| 1.40), EX-22 (FQS 49.97 ≈ 50.0) and EX-29 (Wilson [0.576, 0.892]) by hand.
- Full-history coverage recomputed from the second engine's bands: 0.736267 on 3,750 bars (NQ 1h, H = 60), 0.781199 (ES 5m), 0.785148 (ES 5m H = 20), 0.857040 (BTC 1h), the reference's numbers exactly. The E9 conflict is therefore real on this file, not a reference error.

**Pine semantics checked against the docs mirror:** `math.round` (ties up), `ta.percentrank` (previous values ≤ current; na rule), `ta.atr`/`ta.rma`/`ta.tr(true)` (bar 0 = high − low, first A at bar 13), `array.binary_search_leftmost`/`_rightmost` (the not-found returns that make leftmost unusable as an insert position), `array.percentile_linear_interpolation` (rule undocumented), `polyline.new` (one polyline carries both `fill_color` and a dashed `line_style`, so "exactly one closed cone polyline" is achievable in PROVISIONAL).

**Runs of the card's own commands:** the 41 self-tests pass (61 s); `compute` on NQ 1h with `--a19 3000 --e1-parity` (A-19 0 mismatches; E1 parity max 3.2e-14; port vs E1 verbatim 0.0 at W = 666); `--a19 3000 --a19-start 3271` gives `a19Diff` = 0 on exactly bars 3,271-6,270; section 3 step 9 end to end on the twin (compare_pinets MATCH 299,982 values in 48 columns, e1-check max 5.6e-11, poly-check 122 points max 6.9e-9).

**Changes made:**
1. `u0_band: "tercile"` (module, tests, sections 2.2, 3 and 5). FORECAST §8.3 writes plots 13-14 as C_t + A_t·Q_{H,g_t} and §3.4 feeds them from the per-tercile mirror, while the reference's default plots the pooled band in U0. The default is unchanged; the step writer chooses and records it.
2. Section 2.1: the template HOLE rule is "gap minus the scheduled break time inside it > 240 min", not "the gap is not scheduled break time" (a 13:00 → 18:00 holiday halt is not a HOLE).
3. Section 6: the E1 verbatim check at W = W_g passes vacuously on NQ 1h (no value at W = 1,980); the validation rests on W = 666.
