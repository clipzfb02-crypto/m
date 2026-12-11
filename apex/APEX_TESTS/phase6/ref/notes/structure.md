# SUT-R structure (M03 Market Structure, M08 Trend Engine, M18 Directional Engine): notes

Provider file: `sutr_structure.py` (version 1.0.0). Tests: `tests/test_structure.py` (49 tests: 40 by the writer, 9 `TestVerification` cases by the verifier). Smoke:
`tests/smoke_structure.py`. Written from ARCH (§2, §3.1 rows 03/08/18, §3.2-§3.3, §4.1-§4.2, §6.2, §8.5, §15, §17.2,
§17.4, §20.2 R-7/R-10/R-47/R-54/R-58), MATH (§0.3, F-02, F-08, F-09, F-21, F-26, F-27), REG (STR-01..08, TRD-01,
HTF-01, HTF-03), BUILD_PLAN S5 and DOL T6 / §3.5. All of these were read only. The .pine, its snapshots,
`indicators/dol_engine.pine` and the Pine harness outputs were not opened. No pre-registered statistic was computed.

## What it implements

| Function | Output | Source |
|---|---|---|
| `series_m03(ctx)` | `m03_pvH3/L3/H5/L5` (price) and `...Bar` (pivot bar, −1 if none); `m03_lo6`, `m03_hi6` (FIX seeds); `m03_nr7`, `m03_onNR`; `m03_hh10`, `m03_ll10` | MATH F-08 (`ref_s5_structure.pivots_f08`, imported); E7 S15 NR7 / onNR (`ref_s5.nr7_box` global part, imported) |
| `init_m03(ctx)` | `M03State` | the `var` state of I(3), S(5), failed breaks, MSS pools, EQ, the box; plus the cached nine-digit comparison operands |
| `step_m03(ctx, es, bar, bo)` | `M03OutX` (subclass of `M03Out`) | E4. The output fields are listed below the table. |
| `series_m08(ctx)` | `m08_er20`, `m08_erPct` | F-21 (`ref_s5.er20`, `refcommon.percentrank`; both imported) |
| `init_m08(ctx)` / `step_m08(...)` | `M08State` / `M08OutX` | E8. F-21 hysteresis (adapted from `ref_s5.trend_state`, ties "arch") |
| `step_m18(ctx, es, bar, bo)` | `M18OutX` (subclass of `M18Out`) | E11, stateless. The output fields are listed below the table. |

**`step_m03` output.**
- The declared fields: `pivots`, `protH`, `protL`, `sStr`, `bos`, `choch`, `rangeFreeze` and `rcBits`.
- The extras:
  - `brkS5`, `lvlS5`, `brkI3`, `lvlI3`, `sI3`;
  - `weakH`, `weakL`;
  - `fb`, `fbS5`, `mss`, `eq`;
  - `labH5`, `labL5`;
  - `boxTop`, `boxBot`, `boxEv`, `nr7`.

**`step_m18` output.**
- The declared fields: `sStr` (M03's) and `Ac` (raw, F-27/R-47).
- The extras: `q`, `s`, `sumQ`, `rows`, `rung`, `rho` and `tiltUp`.
- The property `nEff` gives n_eff,rows (F-27).
- The method `f_Ac(side)` is the BUILD_PLAN S5 interface.

The engine-state parts of `ref_s5_structure.compute` were adapted bar by bar rather than imported. These are:
- the internal machine I(3);
- the ARCH C-16 swing machine S(5);
- failed breaks;
- MSS;
- EQ marks;
- the NR7 box;
- the F-21 hysteresis.

They are cross-checked against `ref_s5_structure.compute` (all PARAMS defaults) on every engine bar.

**Unit tests (`test_structure.py`): bit-identical on all columns.**
- Runs: NQ 1h (2,000 bars) and ES 5m (bars 2,000-6,000).
- The columns:
  - brkI3, lvlI3, sI3;
  - brkS5, lvlS5, sStr;
  - protH, protL, weakH, weakL;
  - fb, fbS5, mss, eq, labH5, labL5;
  - boxTop, boxBot, boxEv;
  - trState, trDwell;
  - the emitted pivot events vs pvH3/pvL3/pvH5/pvL5 and pvH5_formT;
  - the Phase A pivots, erPct and nr7.

**Preparation runs (same comparison): 0 mismatching columns.**

| Run | Engine bars |
|---|---|
| NQ 1h, full 6,271 bars | 6,258 |
| ES 5m, bars 8,000-16,000 | 7,987 |
| BTC 1h, first 8,000 bars | 7,985 |

- BTC 1h covers the 2012 decimal-tick NR7 ties.
- On these runs the FIX running extremes (RS-2) equal ARCH's span min, because every bar from 13 (BTC: 15) is an engine bar.

## Readings chosen for ARCH ambiguities

Each reading is also an archIssue in the Phase 6 report. The docstring of `sutr_structure.py` carries the same list.

| # | ARCH text | Reading |
|---|---|---|
| RS-1 | §2 principle 3, §4.1/§4.2: pivots are global, the machines are engine state | Every machine, reason code, mark and the box move only on `confirmed and dataOK` bars. A pivot confirmed on a non-engine bar is never registered or emitted (counter `pivotsSkippedNonEngine`: 2 on NQ 1h, 3 on ES 5m, all in the warm-up bars 0-12). |
| RS-2 | C-16 / F-09 FIX: P_L = min low over [bar(R^H), t] | Each registered swing keeps a running min low / max high. They are seeded at registration with ta.lowest(low, 6) / ta.highest(high, 6) and updated on every engine bar before the break test. This follows BUILD_PLAN "Pine reality": the look-back reaches 4,239 bars on BTC, beyond the 500-offset rule. It equals ARCH's span min when every bar of the span is an engine bar, and skips a non-engine bar inside the span. W_H/W_L move on engine bars only. |
| RS-3 | R-54 visibility "prev"; DOL §3.5 does not fix the event order | A pivot confirmed at t registers after bar t's break tests, MSS raids and fire tests. `M03Out.pivots` order: p 5 high, p 5 low, p 3 high, p 3 low. |
| RS-4 | ARCH row 03 "close-rule BOS/CHoCH" with two machines (I(3), S(5)) and one `bos`/`choch` pair in `M03Out` | `bos`/`choch` come from S(5), the machine behind `sStr`. INIT and BOS set `bos`; CHoCH sets `choch`. I(3) is the extra `brkI3`. |
| RS-5 | F-09 failed break "within 5 bars"; R-7 counts M06 windows in engine closes | The failed-break reason code comes from the I(3) breaks (the ref_s5 "fb" plot), with a strict re-close: a close at the level is not a failure. The S(5) variant is the extra `fbS5` and sets no rcBits bit. The fb, MSS, box hysteresis and box life windows are bar_index differences checked on engine bars. A time hole does not stretch them (test). |
| RS-6 | DOL §12.3 defines no M03 reason bits | SUT-R numbering (README AI-R2): FB_UP 1, FB_DN 2, MSS_BULL 4, MSS_BEAR 8, EQH 16, EQL 32. |
| RS-7 | R-54 "MSS raid pools against registered swings", UNSW_CAP = 1,000; R-58 | The pool holds the registered, unswept swing (5) prices. A raid sweeps every pooled price it exceeds and arms with the latest registered internal (3) swing of the other side. It fires at the first engine bar in [s, s+8] with a strict close through that level, once. A new raid re-arms. ARCH does not say which entry leaves a full pool: SUT-R evicts the oldest. The cap never binds: max pool 31 (NQ 2,000 bars), 43 (NQ full), 68 (BTC 8,000). |
| RS-8 | DOL T6 "the freeze bar, if the box has not broken" | `rangeFreeze` is emitted on the first non-breaking engine bar after the start without onNR. It is suppressed if the box expires on that same bar (counter `freezeOnExpiry`). Edges are the raw box prices. formT = time[t0 − 9], the start of the 10-bar window the box was born from (DOL §3.5 "window start"). |
| RS-9 | MATH §0.3 nine-digit operator rounding; ref_s5 "tv9" default | Comparison operands are round9'd ("tv9"). `scenario["m03_compare"] = "raw"` gives raw operands. On tick-grid data only the NR7 range test is tie-sensitive (unit test with 20.3 − 20.0 vs 100.3 − 100.0). |
| RS-10 | ARCH row 03 lists "M13 tuples" as an input | M03 reads no M13 value: the row states s_k are M13's outputs (REG HTF-01) and M18 reads them from `bo.m13`. |
| RS-11 | F-21 / REG TRD-01 "INSUFFICIENT → no label" | ER20 is 0 when the denominator is 0. erPct uses the docs na rule (na until bar 520). Entry is strict (> 70 / < 30), exits at < 60 / > 40, dwell 5; an na erPct holds. `trState` is None (int na) before the first valid erPct. |
| RS-12 | ARCH row 18 "structure state (context, not a forecast)" | M18's `sStr` = M03's S(5) `sStr`. |
| RS-13 | F-27 A_c = s · Σ q_k s_k / Σ q_k; R-47 | `M18Out.Ac` is the raw consensus (M23 applies the side, AI-S3). It is na when Σ q_k = 0. `f_Ac(side)` = side · A_c. |
| RS-14 | F-27 priors "(top-mid, mid-chart, top-chart)"; §17.2 + R-54 keyed by the rung after auto-fit | top = HTF, mid = STF, chart = EXE, so ρ applies to (H,S), (S,E), (H,E). Scalping values only for rows 1H/15m/5m; Day values otherwise, Custom included. The rows come from `bo.m13` (sutr_htf's `M13OutX`), else its rung, else the series `m13_rung`. |
| RS-15 | ARCH row 18 "first-touch tilt (K3)"; MATH gives no formula | tiltUp = ftUp / (ftUp + ftDn) from `bo.m17.geom`, i.e. P(up target first, given one is touched). It is na when geom is None (Display not Detailed/Debug, ARCH E10) or the sum is not > 0. |
| RS-16 | F-09 EQH/EQL, R-54 EQ_ATR = 0.10 | At a swing (5) confirmation the swing is compared with the previously registered swing of the same side: \|x − x_prev\| ≤ 0.10·A_t, where A_t = `bo.m02.atr14` and both sides are round9'd. Otherwise the label is HH/LH or HL/LL. The previous swing moves on even when A is na. |
| RS-17 | E7 S15 box start "[min low, max high] of bars t−9..t" | ta.lowest / ta.highest(10) as plain min/max. An na inside the window gives an na edge, as in ref_s5; this never happens on dataOK bars of chart data. |

## Interface gaps

- `M13Out` has no field for the rows in force after auto-fit. F-27's n_eff needs them (R-54 rung keying).
  - SUT-R reads `M13OutX.htfTf/stfTf/exeTf/rung` from `sutr_htf.py` by attribute.
  - This is the same gap as R-L5 in notes/sessions_htf.md.
- `M03Out` has one `bos`/`choch` pair, but ARCH has two close-rule machines (BUILD_PLAN S5 gates both brkI3 and brkS5).
  - It has no field for W_H/W_L, for the failed-break/MSS/EQ codes separately, or for the box.
  - All of these are extras of `M03OutX`.
- `M08Out.trState: int = 0`: 0 is also the TRANSITION code. SUT-R returns None before the first valid percentile.
- `M18Out` has no field for n_eff,rows (REG HTF-03 output) or for the first-touch tilt (ARCH row 18 output). Both are extras of `M18OutX`.
- `RECORD_FIELDS` records no M03/M08/M18 value (sStr, protH/protL, trState, A_c), so they are not in the run record.

## Engine / README change requests (exact function or field)

| # | Where | Request |
|---|---|---|
| EC-1 | `sutr_types.M13Out` | Add `htfTf: str = ""`, `stfTf: str = ""`, `exeTf: str = ""`, `rung: int = -1` (the rows in force after auto-fit), so that `M18OutX.nEff` never depends on the subclass. Same as sessions_htf R-L5. |
| EC-2 | `sutr_types.M08Out.trState` | Type `Optional[int] = None` (int na before the first valid erPct; the default 0 reads as TRANSITION). |
| EC-3 | `sutr_types.M18Out` | Add `nEff: float = NaN` (REG HTF-03 readout) and `tiltUp: float = NaN` (ARCH row 18 K3 tilt). Optional: a `f_Ac(side)` helper (BUILD_PLAN S5 interface). |
| EC-4 | `sutr_engine.RECORD_FIELDS` | Add `sStr` (o.m03.sStr), `protH`, `protL` (o.m03), `trState` (o.m08.trState), `Ac` (o.m18.Ac): the M15 rows STR-02, TRD-01, HTF-03 and the data-window values M26 reads. |
| EC-5 | `README.md` | Update three places for `sutr_structure.py`. Module map rows M03/M08/M18: written (S5 reference imported/adapted). Test/smoke status: structure 40 tests, smoke E0-E11 invariants 0. List of missing providers: remove `sutr_structure.py`. |
| EC-6 | `tests/smoke_liquidity.py`, `smoke_ranking.py`, `smoke_signal.py` (their owners) | Replace the M03, M08 and M18 stand-ins with the real provider. The M03 stand-in's pivot events equal the real ones on every engine bar (smoke check `standinPivots` 0). The M18 stand-in's A_c from closes is not F-27. |

## NotImplemented

- `M18OutX.nEff` raises `NotImplementedError` when it is read with Σ q_k > 0 and the rows in force are unknown. That happens when `bo.m13` carries neither rows nor rung and there is no `m13_rung` series (EC-1).
- With the real `sutr_htf.py` the rows are known and nEff is always computed: the smoke reads it on every bar with Σ q_k > 0.
- Nothing else is left unimplemented.

## Edge cases covered by the unit tests

| Case | What the test checks |
|---|---|
| Warm-up | The first engine bar is 13. A pivot confirmed at bar 6 is never registered. |
| na inputs | An na high in a pivot window gives no pivot. An all-na bar is not an engine bar. |
| Engine gap | A pivot confirmed on a non-engine bar is not registered and is counted. |
| Time gap | A 48 h hole inside the failed-break window does not change the window (bar_index). |
| DST | Across 2026-03-08 the times are taken verbatim. |
| Ties | Leftmost-wins pivots; a close exactly at the level (no break, no failure); equal-priced R^H candidates (earliest wins, and the P_L it gives); EQ tolerance under the nine-digit compare; the NR7 range tie. |
| Windows | The fb window of 5 bars and the MSS window of 8 bars, with expiry. |
| MSS | Same-bar raid and fire; a raid with no level. |
| Pool | Cap eviction. |
| Box | Freeze, break, and expiry on the freeze bar. |
| M08 | Hysteresis at the exact thresholds 70/60/40/30, dwell 5, and an na hold. |
| M18 | EX-23 (n_eff 9/4.18 and 9/4.38; A_c −1, −2/3, −1/3); Σq = 0; rung keying (a Scalping chart auto-fitted to D/4H/1H reads Day values); unknown rows; tilt. |

Session boundaries and day rolls do not enter M03, M08 or M18.

## Verification run (2026-12-10)

**Unit tests.** `python -I tests/test_structure.py`: 40 tests OK. Every SUT-R `tests/test_*.py` passes (see the report).

**Smoke.** `python -I tests/smoke_structure.py --scalp-check` runs E0-E11, bar by bar.
- Real providers: M01/M02, M12/M13/M14, M06, M04/M05/M07 and M17.
- Stand-ins: M21 (inert) and M09/M10/M16.

| Run | Engine bars | Time | Pivot events | Range freezes | Bars with Σq > 0 (nEff read) | ρ |
|---|---|---|---|---|---|---|
| NQ 1h, 2,000 bars | 1,987 | 3.7 s | 619 | 38 | 1,882 | Day |
| ES 5m, 2,000 bars | 1,987 | 2.9 s | 611 | 23 | 1,749 | Day |
| ES 5m Scalping (rows 60/15/5) | 1,987 | 3.4 s | 611 | 23 | 1,911 | Scalp |

- Every invariant counter is 0 on all three runs, including the comparison with the old M03 stand-in's pivot events.
- On the first two runs M04 consumed the real M03 pivots and range freezes.
- The run prints no state shares, no A_c distribution and no pre-registered statistic.

## Verification

Independent verifier, 2026-12-11 (Phase 6 preparation). The module was checked against ARCH / MATH / REG / E7 / atlas 04
and the BUILD_PLAN S5 card, not against the writer's readings. The writer imports `ref_s5_structure` (pivots_f08,
nr7_box, er20) and `refcommon` (percentrank, round9), so ref_s5 was **not** used as the independent route.

**Verdict: pass. No defect found; `sutr_structure.py` is unchanged.** Added: `TestVerification` (9 hand-computed
cases) in `tests/test_structure.py`. The workflow sync commit bebb406 swept it into history together with the rest of the working tree, so this note is the verifier's own commit.

### Independence

- Grep of `sutr_structure.py`, `tests/test_structure.py`, `tests/smoke_structure.py` and this file: the only
  mentions of `APEX_ULTIMATE.pine`, `phase5/snapshots` and `dol_engine.pine` are the docstring lines saying they were
  not opened. No Pine harness output is read.
- Data come only from `refcommon.load` (validation/data).
- The verifier did not open those paths either.

### Route 1: a separate re-implementation

A separate re-implementation was written from the spec text only. It is a scratchpad script and is not committed.
- It brute-forces the F-08 windows.
- It computes the FIX / W_H spans as nanmin / nanmax over every bar of [bar(R^H), t], not as running extremes.
- Its machines are written from the text: I(3), S(5), fb, fbS5, MSS pool, EQ, the NR7 box and freeze, ER20, percentrank (docs na rule), the F-21 hysteresis and F-27.
- It was driven on the engine bars exactly as the engine drives them. The comparison covered every output column, `rangeFreeze`, the pivot events (t, p, side, price, formT, with confT = time_close) and the Phase A series.

| Data | Engine bars | Result |
|---|---|---|
| NQ 1h: 2,000 / 3,000 (also raw compare) / full 6,271 bars | 1,987 / 2,987 / 6,258 | 0 mismatches |
| ES 5m bars 8,000-16,000; ES 1h full | 7,987; 6,257 | 0 |
| BTC 1h full (130,206 bars; FIX look-back > 500; max MSS pool 557) | 130,191 | 0 on every M03 column and on erPct. ER20 differs in the last bit on 17 bars, from the summation order of Σ\|ΔC\| (DOCS-SILENT). |
| BTC 5m, first 150,000 bars (max MSS pool 418) | 149,021: 979 bars are non-engine although their OHLC is valid. They are zero-range flats where A decays and its nine-digit value is 0. | 0 on every M03 column, every event and erPct. ER20 differs in the last bit on 5 bars (at most 4e-17), the same summation-order effect. |
| 6E 5m, 6J 5m, 6J 1h, YM 1m (30,000), CL 15m, GC 1D | 7,657 / 7,659 / 626 / 29,987 / 5,527 / 35 | 0 |
| Synthetic random walks: ticks 0.25, 1.0 (many ties), 0.01, 0.0001, 0.1; 1-2 % all-na bars; 48 h holes. Run in tv9 and raw compare. | 2,987-3,987 each | 0 |

**Causality.** The outputs on bars < k equal those of a run on the first k bars only. Checked on NQ 1h with k = 1,777 and on ES 5m with k = 2,501: every column and every event is equal.

### Route 2: hand cases (`TestVerification`)

| # | Case | Rule |
|---|---|---|
| V1 | Equal lows 0, 0: the left one is the pivot. The right side ties (non-strict). | F-08 mirrored |
| V2 | FIX_C reflected through 200: INIT / BOS / CHoCH down and up. The earliest of the equal swing lows is R^L, so P_H = 94.5 from the probe. protH is emitted only on b = −1 and protL only on b = +1. fbS5 {24: 2, 38: 2, 40: 1}; EQL at 35. | C-16, R-54, F-09 |
| V3 | A close exactly at R^H gives no INIT; the next bar's INIT takes the FIX span up to that bar. A close exactly at P_L gives no CHoCH. With b = +1 and no swing high registered at or after the BOS bar, there is no BOS. | F-09 strict close |
| V4 | End to end: fb at t_b + 5 is inside the window; a tie at t_b + 5 followed by a re-close at t_b + 6 is no fb. | F-09 / E7 S8 |
| V5 | A second NR7 at t0 + 3 does not restart the box but extends onNR: the freeze moves from 23 to 26 and the edges grow. formT = time[t0 − 9]. | E7 S15, DOL T6 |
| V6 | A 48 h hole (two day rolls) between t0 − 9 and t0: formT is the time of bar t0 − 9, not clock arithmetic. | DOL §3.5 |
| V7 | erPct: linear closes give 100 → TREND at bar 520. Linear then zigzag: ER(490) = 0.5; ER(520) = 0 with 21 of the previous 500 values ≤ 0, so erPct = 4.2 → RANGE. Bar 521: 4.4. | F-21, docs percentrank |
| V8 | q = (0.5, 1, 0.8), s = (+1, −1, +1): A_c = 0.3 / 2.3; n_eff = 5.29 / 2.654 (Day), 5.29 / 2.78 (Scalp). | F-27, §17.2 |
| V9 | A pivot confirmed AT the first engine bar 13 is registered (the boundary is inclusive) and then breaks at bar 15. | ARCH §4.2, RS-1 |

### Pine semantics

- **na.** It propagates: an na in an F-08 window gives no pivot, and an na in the box window gives an na edge. Only `confirmed and dataOK` bars move state.
- **Comparisons.** Nine-digit comparison operands (tv9) apply everywhere in M03; erPct uses raw comparisons. No tick rounding is needed: M03 emits raw bar prices.
- **No HTF reads, RMA or modulo.** M03/M08/M18 make no `request.security` read. M18 reads M13's outputs. A comes from M02. These modules use no RMA or modulo of their own.
- **Previous-bar edges.** Visibility is "prev": pivots register after the bar's tests. I(3) and S(5) read only es.m03 from earlier bars.
- **Schedule.** Reads go only to earlier steps: bo.m02 (E0) at E4; bo.m13 (E1), bo.m03 (E4) and bo.m17 (E10) at E11; the Phase A series m13_rung. Nothing is called from a later module.
- **Order.** It is deterministic: pivot events come as p5 H, p5 L, p3 H, p3 L, checked by the cross-check test and the smoke `pivotOrder` 0.

### Interface

- **README signatures.** All seven exist with the README arguments: `series_m03`, `init_m03`, `step_m03`, `series_m08`, `init_m08`, `step_m08` and `step_m18`. The step results are subclasses of M03Out / M08Out / M18Out.
- **Consumers.**
  - M04 reads `pivots` (p = 5, price, formT ms, confT = time_close) and `rangeFreeze` (top, bot, formT ms). M07 reads `pivots`.
  - M23 reads `m18.Ac`, raw (side applied by M23, R-47).
  - Ranking `route_counts` reads `protH` / `protL`.
  - sutr_volatility reads `m08.trState` by getattr: None (warm-up) and the codes 1 / 0 / −1.
- **Full run.** `E.run_df` on NQ 1h, 2,000 bars, with every real provider (M09/M10/M16/M21 included) ran to completion: 1,987 engine bars, no exception.

### Tests and smoke (this run)

- **Unit tests.** `tests/test_structure.py`: 49 OK. All 16 SUT-R `tests/test_*.py`: 656 tests OK.
- **Smoke.** `tests/smoke_structure.py --scalp-check` (NQ 1h; ES 5m Day; ES 5m Scalping): every invariant counter is 0.

### Residuals (no code change; ARCH rulings or later work)

- **RV-1 (= RS-5).** It is not settled which machine's breaks carry the failed-break reason code.
  - E7 §E S8 pairs the failed break with the S6 internal BOS, which is I(3), and the writer follows that.
  - F-09 and REG STR-04 word it against "the protected reference", which is S(5).
  - Both are computed (`fb`, `fbS5`); only `fb` sets rcBits. An ARCH ruling is needed.
- **RV-2 (= RS-7).** ARCH does not say which level MSS uses. F-09 says only "a close through the pre-run swing". The writer uses the latest registered p = 3 swing of the other side at the raid. The eviction of the oldest entry from a full pool is also unspecified; the cap never bound on any run (max 557).
- **RV-3.** The box can start at t ≥ 10 (as ref_s5), while E7's window t − 9..t allows t ≥ 9. This cannot be observed, because the first engine bar is 13.
- **RV-4 (= RS-2).** The running FIX extremes skip a non-engine bar inside the span; ARCH's span min would include it.
  - On chart data such a bar is a warm-up bar (seeded by lo6 / hi6) or a bar with valid OHLC whose A is 0 after nine-digit rounding.
  - The second kind occurs: 979 bars in the first 150,000 BTC 5m bars (2012). Each is a zero-range flat inside a long no-trade stretch, where A decays below 5e-10.
  - Such a flat sits at the last traded price, inside the previous range, so it cannot move a span min or max. The brute-force span comparison included these bars and found 0 mismatches.
  - The reading is therefore unobservable on this data. A flat that opened outside the prior range would show it.
- **RV-5.** A partial-na bar (high valid, low na) inside the 6-bar seed window gives an na seed, and that swing's running extreme then stays na. `min(nan, x)` is nan, as Pine's math.min.
  - Chart OHLC is all-or-nothing, so this is pathological. It is noted for the Pine twin.
- **RV-6.** With a constant ER over 500 bars, for example 500+ flat bars, erPct = 100 and the state becomes TREND, because percentrank counts ties. This is correct per the docs formula, but semantically odd. It is descriptive only (weight 0).
- **RV-7 (nit).** `_rows_of` reads `m13_rung[0]`, not `[t]`. This is equivalent today because sutr_htf fills the series with one value. It would need `[t]` if the rung ever varied per bar.
- **RV-8.** The summation order of ER20's Σ|ΔC| is DOCS-SILENT.
  - The module sums the window oldest to newest, as ref_s5 does. Pine's math.sum may keep a sliding sum.
  - A last-bit difference (17 BTC 1h bars against a pairwise sum) can move erPct only on an exact tie of ER values.
  - ref_s5's erPct was matched to PineTS in Phase 5, so this is noted for the Pine twin only.

### Change requests (open; not applied by the verifier)

- **EC-1..EC-4 stand.** M13Out rows / rung; M08Out.trState Optional; M18Out nEff / tiltUp; RECORD_FIELDS.
- **EC-5, README.**
  - The module map rows M03 / M08 / M18 still say "not yet written".
  - The structure test count is now 49.
- **EC-6, smoke stand-ins.**
  - smoke_liquidity still runs its own M03 stand-in; smoke_ranking stubs M08; smoke_signal stubs M18.
  - `tests/smoke_structure.py` keeps M21 and M09/M10/M16 stand-ins although `sutr_calibration.py` and `sutr_volatility.py` now exist. The full `E.run_df` run above shows that the real ones work together.
