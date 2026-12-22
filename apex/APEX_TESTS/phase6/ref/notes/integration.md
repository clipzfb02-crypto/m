# SUT-R integration (2026-12-11): notes

Integrator run for APEX ∞ Phase 6 preparation (VALIDATION_PLAN §1.1). Every provider file exists; this run wired them
into one PLAIN engine run (no stand-ins), applied the change requests of the seven group notes that belong to the
engine or that were needed for a clean run, and ran the data-lab matrix, the stress suite, the `--plain` smokes and
every unit test. Written from ARCH, MATH, DOL, REG and the group notes. The .pine, its snapshots,
`indicators/dol_engine.pine` and the Pine harness outputs were not opened. No pre-registered statistic (P6-M1, M2,
M3, P1, F1, B1, R1, S1, VP-D) was computed or looked at; no marker, tag or alert count and no outcome rate is
printed by any tool used here.

## 1. Change requests of the group notes

Applied (where, and the ARCH text the reading rests on):

| Request | Applied in | What |
|---|---|---|
| foundation EC-1; structure EC-4; calibration ECR-5; VALIDATION_PLAN VP-C3 | `sutr_engine.RECORD_FIELDS` | 52 record-only fields (plot False): M01 `integInH`, `integShareH`, `dqCode` (E0); M02 `atr100`, `atrE`, `lvr`, `uBl` (series); M13 `newMask` (event) and `qH/qS/qE`, `sH/sS/sE` (E1); M21 `calN`, `calK`, `calS`, `calV`, `calDeff`, `calG`, `nBlk`, `gateBits`, `oeShift1..7`, `driftFired` (E2); M03 `sStr`, `protH`, `protL` (E4); M08 `trState`, M09 `terc`, `shockAge` (E8); M17 `pPriorUp/Dn`, `priorCell` (E10); M18 `Ac` (E11); M20 `q10H`, `q50H`, `q90H`, `emH` (E12); M22 `stopUp/Dn`, `costRT`, `crrUp/Dn`, `crrPUp/Dn`, `cmrH` (E13). 113 record fields, 53 plots. |
| calibration ECR-1; visual_debug AI-V9 | `sutr_engine._reach`, `sutr_visual._reach_tail` | DOL §10.4 / §10.5: a K4 number only when the gate is ON **and** clause (g) holds for b(clamp(d, 0.25, 6)) of the displayed target (`M21ResolveOutX.gBucket`); na d gives na. A state without `gBucket` (stand-in) falls back to the gate alone. |
| calibration ECR-2; visual_debug ECR-V8 | `sutr_engine.PROVIDERS["M21"]`, README | `k4_half(es: EngineState, outcome: int, b: int, p: float) -> float` (MATH F-53). |
| visual_debug ECR-V3 | `sutr_engine.Engine.run`, `PROVIDERS["M26"]` | Optional `audit_m26(ctx, es) -> Dict[str, int]` after `drawings_m25` on a full run (trace step "end"), stored in `output["meta"]["audit"]`. |
| visual_debug R-2 (CR-1); AI-L19 (b); ARCH §20.2 R-8, DEV-44 | `sutr_lifecycle._check_before` / `_moved`, `M06StateX.prevPx`; `sutr_liquidity.LiqX.insPrice` | The only non-zero invariant on real data (`m06_inv2_mergeTol`: NQ 1h bar 5483, ES 5m from bar 12053, BTC 1h last 10,000 bar 8057, CL 1h skip 1500 bar 2407). Root cause: an outward merge on the creation bar (a same-bar print merged into the new candidate) moved it within 0.10·A of an older member after the creation-time test had passed. Fix at the owner: a pair counts only when neither price moved on the creation bar (new candidate: price = its insertion price `LiqX.insPrice`; older member: price = its price at the end of the previous engine bar). Unit test `test_inv2_merge_tolerance_ignores_outward_moves`. |
| forecast_risk EC-6; foundation RF-6 vs risk AR-4 (G-6) | `sutr_foundation.cost_state`, `_manual_costs` | One rule for Manual costs with nothing entered: INCOMPLETE (ARCH §11.1 line 836 "INCOMPLETE until the user enters Manual costs"; MATH F-56 "zero cost is never assumed"), so the dq "costs" chip is BLOCKED and the M22 plan INCOMPLETE together. Any of the four inputs entered (0.0 included) makes it MANUAL. |
| volatility EC-3 (VV-2) | `sutr_signal.SigIn.shockValid`, `v_fails`, `gather_m23` | N6 fails while the shock flag is na (REG VOL-05; ARCH §7.5 line 550 "a gate whose input is not VALID evaluates to NOT-PASSED"). Read from `M09OutX.shockValid` (default True for a stand-in). |
| forecast_risk EC-4 | `sutr_engine.REQUIRED_SERIES` | `M09: m09_terc` (M20 g_s, M21 clause (e)); `atr14` was already required from M02. |
| sessions_htf R-L2 | `sutr_engine._lower_loader`, `_data_lab_rows`; `tests/run_plain.py --lower` | Lower-TF entries `{"tf": "5", "data": ["NQ", "5m"]}` (or `"NQ_5m"`) read through `refcommon.load` and cut to the chart's time range, so R7 runs on data-lab windows. NQ 1h last 2,000 bars with `--lower 5=NQ_5m`: 16,781 5m rows, 2,799 aggregated intrabars. |
| sessions_htf (build_context KeyError) | `sutr_engine.build_context` | Unknown `sessTemplate` raises `ValueError` naming the allowed values. |
| foundation V-5 (monthly closeTime) | `sutr_engine.build_context`, `_month_close` | Candles without close times on a monthly chart close one calendar month (k for kM) after the open, same UTC clock, day clamped, instead of time + 2,628,003 s (which left up to ~14 h, a false HOLE without a template). Harness candles carry closeTime and are unchanged. Test `test_monthly_close_is_the_next_calendar_month`. |
| ranking (Phase 6 ablation "prior with vs without", VALIDATION_PLAN §2) | `sutr_ranking.OPTIONS["m17_prior_cell"]`, `prior_cell` | Scenario key `m17_prior_cell` = `"arch"` (default, ARCH §8.2's cell) or `"none"` (the NONE cell, p0, on every bar). A SUT-R switch, not an ARCH input. |
| sessions_htf, calibration ECR-3, structure EC-5, volatility EC-2, foundation EC-4 | README | Module map, files table, status, signatures (`series_m12` text), run instructions. |
| all groups, smoke stand-ins (foundation EC-4, structure EC-6, volatility EC-2, calibration ECR-3) | `tests/smoke_*.py --plain` | Every smoke runs with the real providers under `--plain`; the default mode keeps its labelled stand-ins (the module writers' isolation runs). |

Not applied (the subclass carries the field, or the request needs a ruling or another owner). `sutr_types.py` was not
edited: no request was indispensable, since the engine reads the subclasses by attribute and the plain run passes the
type checks.

| Request | Status |
|---|---|
| structure EC-1 / sessions_htf R-L5: `M13Out` rows / rung | `M13OutX.htfTf/stfTf/exeTf/rung` (sutr_htf). |
| structure EC-2: `M08Out.trState: Optional[int]` | `step_m08` returns None before the first valid erPct; the record field writes it as na. |
| structure EC-3: `M18Out.nEff`, `tiltUp` | `M18OutX`. |
| sessions_htf R-L3: `M12Out.brkN`, `M14Out` parse counts | `M12OutX`, `M14OutX`. |
| forecast_risk EC-1 (VFR-4): `M14Out.evTierB` | M22 derives rung 7 (AR-3); open. |
| forecast_risk EC-2, volatility EC-5: `EngineState.m22`, `m16` | set by the engine with `setattr`; works. |
| forecast_risk EC-3 (VFR-3, AR-5): `f_crrP(..., D)` | not applied: ARCH §20.2 R-48 fixes `f_crrP(side, S)` without D. The placebo's gap_R uses this bar's plan target. Open. |
| forecast_risk EC-5: BALANCED break list in `M12Out` | M22 recomputes from the calendar and checks M12 (`m12BrkMismatch` 0). |
| forecast_risk EC-7, calibration ECR-6: `sutr_types` comments / annotations | not edited (comments only). |
| visual_debug ECR-V4/V5/V7 (`M23Out.ended`, `M17Out.retained/rankViol/classicTarget`, `M14Out.evName/evMinutes`, the N11 threshold) | `M23OutX.ended`, `M17OutX`; N4 / N11 status texts lack their numbers (IG-1, IG-2). |
| visual_debug ECR-V6 (cone rings as a contract) | M25 reads `M20StateX.rings / anchors / H` (README M20 row). |
| visual_debug ECR-V1/V2 (parity checker: drop hidden objects; labels with belowbar / abovebar compared on (x, yloc, text)) | the checker is not written yet (VP-C3 / §1.2); requests stand. |
| volatility EC-1 (VV-1): `vState` numbering | open (A-9 below). |
| foundation EC-3, volatility EC-6: `AlertIn.dq["volume"]` | M01's availability reading kept (RF-8); open (A-6). |
| volatility EC-4 (VV-3, RV-18): dataOK tv9 vs raw | open (A-12). |
| foundation EC-2: price BLOCKED on a non-engine last bar | tables (V3) are not compared; open (A-5). |
| calibration ECR-4: `test_ranking.test_p_disp` without M21 | passes through AC-19 (no `init_m21`); ranking writer's file, left as is. |

## 2. Runs

All runs used `tests/run_plain.py` (PLAIN, every provider, no stand-ins) on a shared 4-CPU machine with other agents'
jobs running. Runtimes are wall time and upper bounds. Only operation counts, invariant counters, the audit, sizes,
runtimes and record digests were read. No marker, tag or alert count and no outcome rate was printed.

**Dataset matrix** (2026-12-11). Each dataset ran in four configurations: BALANCED and FAST, each with the ARCH prior
cell (`arch`) and with `m17_prior_cell = "none"`. B·arch and F·none ran twice (`--twice`); every repeat gave the
same SHA-256 over the records and plots. Every run finished "OK", with `invNonZero` {}, the invariant-hits plot 0 on
the last bar, every audit counter 0 (`xPath_*`, `xCaps_*`), 113 record fields and 53 plots.

| Run | Bars (engine) | ms/bar B·arch / F·arch / B·none / F·none | Digest B·arch / F·arch / B·none / F·none (first 12) |
|---|---|---|---|
| `NQ_1h` full | 6,271 (6,258) | 3.62 (re-run at low load; first 7.44) / 7.51 (heavier load) / 3.92 / 3.67 | 7bab8f945524 / 89d39f612007 / 7bab8f945524 / 89d39f612007 |
| `ES_5m` full | 16,786 (16,773) | 2.92 / 2.88 / 2.88 / 2.81 | 64db08688941 / 2811b9812d09 / 92b9b3f476d1 / 94c76df6e2eb |
| `NQL_5m --symbol NQ --last 25000` | 25,000 (24,987) | 2.90 (second run; first 5.84) / 2.87 / 2.87 / 2.86 | 3ba35a63eeb1 / ba140baf6b19 / 0a887508f40e / 0b222466e86a |
| `BTC_1h --last 10000` | 10,000 (9,987) | 3.04 / 3.02 / 3.20 / 3.05 | d69842b06732 / 8a255198ef76 / d69842b06732 / 8a255198ef76 |
| `GC_1h` full | 1,087 (1,074) | 3.61 / 3.62 / 3.62 / 3.68 | aab626efdad0 / b1e73997c529 / aab626efdad0 / b1e73997c529 |
| `GC_1h_vendor --symbol GC` full | 6,067 (6,054) | 3.73 / 3.64 / 3.70 / 3.79 | 3d6dbd1e8eca / bcaabad1e2cd / 3d6dbd1e8eca / bcaabad1e2cd |

- **Dataset sizes.** `ES_5m` holds 16,786 bars, fewer than the 20,000 the task names. The ≥ 20,000-bar 5m run is
  therefore `NQL_5m` (last 25,000 bars). `GC_1h` holds 1,087 bars; `GC_1h_vendor` (6,067) was added as a longer GC
  1h run.
- **Prior modes on 1h.** On the 1h charts `arch` and `none` give identical digests, as ARCH §8.2 predicts: the
  RESEARCH cell needs TF ≤ 15 min (`sutr_ranking.RESEARCH_TF_MAX_SEC`), so the ARCH cell is NONE on every 1h bar. On
  the 5m charts the digests differ.
- **Audit coverage.** The audit checks the path and the cone on every run except `GC_1h`, which has no cone at the
  end (`coneChecked` 0).

The operation counts are identical across the four configurations; they are listed in README ("Integration
status"). Sizes and reports (BALANCED / FAST where they differ; sizes are equal in both modes):

| Run | max nPool / nReg / nPark / nWatch / nRegions / nFvg / nIfvg | max M21 pending probes | mergePairsLater | xBandRetained B / F (arch cell) | gapUnchecked |
|---|---|---|---|---|---|
| NQ 1h | 40 / 60 / 3 / 10 / 23 / 22 / 10 | 111 | 1,144 | 205 / 228 | 1 |
| ES 5m | 24 / 60 / 3 / 8 / 18 / 24 / 10 | 82 | 852 | 582 / 569 | 1 |
| NQ 5m 25k | 26 / 60 / 2 / 9 / 20 / 24 / 10 | 88 | 2,834 | 813 / 776 | 1 |
| BTC 1h 10k | 37 / 60 / 5 / 11 / 27 / 21 / 10 | 117 | 2,205 | 324 / 402 | 1 |
| GC 1h | 36 / 59 / 0 / 7 / 21 / 16 / 10 | 105 | 644 | 27 / 32 | 1 |
| GC 1h vendor | 40 / 60 / 3 / 9 / 22 / 40 / 10 | 123 | 4,913 | 442 / 523 | 1 |

Before the M06 fix (section 1), `m06_inv2_mergeTol` was non-zero on four data-lab windows: NQ 1h at bar 5483, ES 5m
from bar 12053, BTC 1h last 10,000 at bar 8057, and CL 1h skip 1500 at bar 2407. After the fix it is 0 everywhere.

**Stress suite** (`run_stress_sutr.py --tag apex_py`, as three parallel `--only` parts, 12 min wall). All 56
scenarios ran to completion (C1): the full run on all 56, the prefix run on 51, and on S47, S48 and S48b the 64
intrabar ticks plus the post-confirmation bar. The invariant-hits plot is 0 on every bar of every run. That is
136,888 full-run bars, about 7.9 ms per bar under contention. The checker read only `ok`, `error` and the
`_p invariant hits` plot.

**Smokes.** All 14 `tests/smoke_*.py` exit 0 with every invariant and check counter 0, both with `--plain` (every
real provider) and in the default stand-in mode. In the foundation smoke, S37 (EURUSD on "Auto preset") reads
costs BLOCKED on every bar. This is the ARCH §11.1 rule: no Auto preset exists for FX, so the cost state is INCOMPLETE
(`sutr_foundation.cost_state`). Its first-bar alert follows RF-10. It is expected, not a failure.

**Unit tests.** 17 files, 685 tests, all pass (README "Integration status").

## 3. Open ARCH ambiguities (all groups, deduplicated)

Each row: the question, the reading SUT-R implements, and where. Readings come from ARCH (never from Pine output);
the group notes and module docstrings hold the full text. Items settled by ARCH §20.2 rulings are not repeated; ruled
items whose ruling left a detail open are. "tv9" = nine-digit operator rounding (MATH §0.3).

| Id | From | Question (ARCH silent or conflicting) | Reading implemented | Where |
|---|---|---|---|---|
| A-1 | integration; AI-L19 (b), R-8, DEV-44; visual_debug R-1/R-2 | Invariant 2 at the creation bar when an outward merge on that same bar moves a member into tolerance | A pair counts only when neither price moved on the creation bar; M26's own `xMerge_creation` counts definite violations only, later pairs are reported (`mergePairsLater`) | `sutr_lifecycle._check_before` / `_moved`; `sutr_debug.step_m26` |
| A-2 | integration; foundation RF-6, risk AR-4 (G-6, EC-6) | Manual costs with nothing entered (a Pine input always holds a value; `Inputs` defaults are None); percent-fee unit | INCOMPLETE until any of the four inputs is entered (§11.1, F-56); an unset input counts 0; "Percent fee (bp)" = basis points per side | `sutr_foundation.cost_state` / `_manual_costs`; `sutr_risk.cost_params` |
| A-3 | integration; volatility RV-9 / EC-3 | V check when the shock flag is na (`M09Out.shockAge` None means both "none on record" and "na") | N6 fails while `shockValid` is False (REG VOL-05; §7.5 "not VALID → NOT-PASSED") | `sutr_signal.v_fails`, `gather_m23`; `sutr_volatility.step_m09` |
| A-4 | integration; VP-C3; AI-R2, AI-R6 | Packing and titles of the parity outputs ARCH does not number (dq states, new-period flags, gate bits, the probe titles) | SUT-R packing: `dqCode` = Σ dq[k]·4^j in `DQ_SUBSYSTEMS` order, `newMask` = newD + 2 newW + 4 newM + 8 newHTF + 16 newSTF + 32 newEXE, `gateBits` = M21's clause bits; record-only fields; the `_p …` titles and `INPUT_TITLES` provisional until the probe and `contracts/apex.json` exist | `sutr_engine._dq_code`, `_new_mask`, `RECORD_FIELDS`; `sutr_types.INPUT_TITLES` |
| A-5 | foundation RF-4, EC-2 | dq "price" BLOCKED, and the chip on a last bar that is not an engine bar | price OK on every engine bar (M01 runs only where dataOK holds); M25 does not read `dataOK[last]` (tables are not compared) | `sutr_foundation.step_m01`; `sutr_visual.v23_m25` |
| A-6 | foundation RF-8, EC-3; volatility RV-11, EC-6 | dq "volume" (not in §6.3's list) and which reading the alert chip uses | M01: DEGRADED when unavailable (wFeed 0, na volume, Σ₅₀ nz(volume) = 0), WARMING before bar 99, else OK; M10's `volDq` adds wV = 0 → DEGRADED; `AlertIn.dq` carries M01's | `sutr_foundation.volume_dq`; `sutr_volatility.vol_dq`; `sutr_signal.gather_m24` |
| A-7 | foundation RF-5 | dq "volatility" at E0 | WARMING while not warm, else OK (the slot warm-up at E8 is not visible at E0) | `sutr_foundation.step_m01` |
| A-8 | foundation RF-7 | dq "events" vs BUILD_PLAN S17 "chip absent on ES 5m with Manual costs" | EMPTY or STALE list → DEGRADED (§6.3, §11.3 govern); S17 read as tested with a current list | `sutr_foundation.events_dq` |
| A-9 | foundation RF-9 | dq "feed", `delayedLive` | OK; `delayedLive` not computed (needs `timenow`, display only) | `sutr_foundation.step_m01` |
| A-10 | foundation RF-10 | Alert class 14 on the first bar | BLOCKED now and not BLOCKED on the previous engine bar; every subsystem reads OK before the first engine bar | `sutr_foundation.step_m01` |
| A-11 | foundation RF-11; foundation interface gap | N0 counter text | "warming up {bar_index}/513" only; the slot part needs M09 (E8) | `sutr_foundation.warm_text` |
| A-12 | foundation RF-15; volatility RV-18, EC-4 (VV-3) | Comparison mode of dataOK (A > 0) and GAP | tv9 in every mode, while the other modules default to raw; differs only where 0 < A < 5e-10 (S02: 59 bars) | `sutr_foundation.series_m01` |
| A-13 | AI-L18, AI-K23, RS-9, R-V2, RV-16, AF-8, AR-7 (VFR-8), AC-8 | Nine-digit comparison rounding (TradingView rounds, PineTS 0.13.1 does not); not ruled | raw by default with scenario switches `m06_compare`, `m09_compare`, `m10_compare`, `m20_compare`, `m21_compare`, `m22_compare`, `m03_compare` = "raw" / "tv9"; M03 and M13 default to tv9 (their ref_s5 / ref_s4 defaults); a Pine-parity run must pick the mode matching Pine's operators | `sutr_structure.compare_mode`; `sutr_htf.series_m13`; `sutr_lifecycle._r9`; `sutr_volatility._compare_mode`; `sutr_forecast._compare_mode`; `sutr_risk._compare_mode`; `sutr_calibration._hit` |
| A-14 | foundation RF-1, RF-2, V-4; VFR-5 | HOLE inputs: which time_close, which template, holidays | `ctx.closeTime` (R-25 literal); the session-template input (Auto = R-30 map), breaks from the ref_s6 calendar; holidays are not predicted (CME holiday halt 4.0 h net is not a HOLE, a full-day closure is; GOOG 1D shows 77 holiday HOLEs); no template or CRYPTO: every gap > 4 h; M12 / M22 use time + tf for break membership | `sutr_foundation.hole_flags`; `sutr_sessions.step_m12`; `sutr_risk.step_m22` |
| A-15 | foundation RF-3 | M01's integrity ring is engine state, F-06 counts every bar of (t − H, t] | the ring catches up the non-engine bars from the Phase A flags; denominator H from the start (R-38) | `sutr_foundation.step_m01` |
| A-16 | foundation RF-13 | `Inputs.engineStart` (§16.6 rung 6): engine block only, or also the ATR seeds and warm-up | NotImplementedError (no value guessed) | `sutr_foundation.series_m01` |
| A-17 | foundation RF-12 | Standard chart flag | `scenario["chart_is_standard"]`, default True (R-47) | `sutr_foundation.chart_is_standard` |
| A-18 | structure RS-1 | Pivots are global, the machines engine state | every machine, code, mark and the box move on engine bars only; a pivot confirmed on a non-engine bar is never registered | `sutr_structure.step_m03` |
| A-19 | structure RS-2, RV-4, RV-5 | C-16 / F-09 FIX span extremes beyond the 500-offset rule | running min / max per swing seeded with ta.lowest / highest(6), updated on engine bars (a non-engine bar inside the span is skipped; unobservable on the data); an na seed stays na | `sutr_structure._swing` |
| A-20 | structure RS-3, RS-4, RS-12 | Event order in a bar; which machine feeds `bos` / `choch` / `sStr` | a pivot registers after the bar's break, raid and fire tests; S(5) feeds bos / choch and sStr (M18 = M03's S(5)); I(3) is `brkI3` | `sutr_structure.step_m03`, `step_m18` |
| A-21 | structure RS-5 (RV-1) | Which breaks carry the failed-break code (E7 S8 pairs it with I(3); F-09 / REG STR-04 word it against S(5)) | I(3) breaks with a strict re-close set the bit; the S(5) variant `fbS5` sets none; windows in bar_index on engine bars | `sutr_structure._fb_step` |
| A-22 | structure RS-6 | M03 reason bits (DOL §12.3 defines none) | FB_UP 1, FB_DN 2, MSS_BULL 4, MSS_BEAR 8, EQH 16, EQL 32 | `sutr_structure.step_m03` |
| A-23 | structure RS-7 (RV-2) | MSS level and the full raid pool (UNSW_CAP) | the latest registered internal (3) swing of the other side at the raid; fire in [s, s+8] with a strict close; the oldest entry leaves a full pool (never bound) | `sutr_structure._mss`, `_pool_add` |
| A-24 | structure RS-8, RS-17, RV-3 | rangeFreeze emission, box window | first non-breaking engine bar after the start without onNR, suppressed on an expiry bar; formT = time[t0 − 9]; plain min / max over t−9..t (na inside gives na); start at t ≥ 10 | `sutr_structure._box` |
| A-25 | structure RS-11, RV-6, RV-8 | TRD-01 "INSUFFICIENT → no label", ER20 details | ER20 = 0 when the denominator is 0; erPct na until bar 520; entry > 70 / < 30, exit < 60 / > 40, dwell 5; `trState` None before the first valid erPct; ties count in percentrank (flat → TREND); Σ\|ΔC\| oldest to newest | `sutr_structure.trend_next`, `step_m08` |
| A-26 | structure RS-13 | A_c sign and na | raw consensus (M23 applies the side); na when Σ q_k = 0 | `sutr_structure.consensus` |
| A-27 | structure RS-14 | F-27 priors keyed by the rows after auto-fit | top = HTF, mid = STF, chart = EXE; Scalping values for 1H/15m/5m only, Day values otherwise (Custom included) | `sutr_structure.n_eff_rows` |
| A-28 | structure RS-15 | ARCH row 18 first-touch tilt has no formula | tiltUp = ftUp / (ftUp + ftDn) from M17's geom; na when geom is None (Display not Detailed / Debug) | `sutr_structure.tilt_up` |
| A-29 | structure RS-16 | EQH / EQL reference swing | the previously registered swing of the same side, \|x − x_prev\| ≤ 0.10·A_t, tv9 | `sutr_structure._eq` |
| A-30 | sessions_htf AI-H1 | The auto-fit ladder (v2 L71-96 not in ARCH) | 5, 15, 60, 240, D, W, M; rung r = (L[r+2], L[r+1], L[r]); lowest rung above the chart, else the top; an EXE row ≤ chart TF is discarded | `sutr_htf.resolve_rows` |
| A-31 | sessions_htf AI-H2 | HTF row state s_k | S(3) on the HTF bars, I(3) while S(3) = 0, read with `[1]` | `sutr_htf.series_m13` |
| A-32 | sessions_htf AI-H3 (R-V1) | HTF_AGE clock | calendar time: the CME D row is stale on every Monday (NQ 1h: 17 % of engine bars); a trading-time age needs a ruling | `sutr_htf.series_m13` |
| A-33 | sessions_htf AI-H4, AI-H5, AI-H6 | HTF FVG and pivot event shape; events of a new period on a non-engine bar | F-11 on the HTF series (A = HTF ATR14, k_f 0.15, tv9), delivered on newHTF, no void merge across HTF bars; pivots p = 3 with formT / confT from HTF bars, arriving on the first chart bar of HTF bar i + 4; events on non-engine bars are lost | `sutr_htf.series_m13`, `step_m13` |
| A-34 | sessions_htf AI-H8, R-L1 | A TF the chart cannot aggregate (M on a W chart) | the row or level is missing (q why 5; level na) | `sutr_htf.series_m13` |
| A-35 | sessions_htf AI-M1, AI-M2 | Session trackers inside the engine block; sessions on charts above 1h | *R-154:* every confirmed bar with valid OHLC and time, finalised on the first such bar with time_close ≥ E, delivered only if it is an engine bar; delivered up to 7 h, NotImplementedError between 7 h and 1 D when asked for | `sutr_sessions.step_m12`, `series_m12` |
| A-36 | sessions_htf AI-M3 (R-L2) | R7 lower TF | ltfTf = gcd(30, chart TF) from `ctx.lower` (stress `lower` files or data-lab entries); without them a straddled instance is APPROX | `sutr_sessions.ltf_minutes`, `_intrabars`; `sutr_engine._lower_loader` |
| A-37 | sessions_htf AI-M4; risk AR-2 (VFR-2) | Breaks in the horizon: more than 3, and the BALANCED list | the first three in time order (`brkN` counts all), k in trading time from the entry bar's open, k ≤ H − 1 (R-66); M22 builds its own list (BALANCED k_FAST ≤ H) and checks M12's | `sutr_sessions.step_m12`; `sutr_risk.step_m22` |
| A-38 | sessions_htf AI-M5 = ranking AI-K27 | A level confirmed exactly at the day roll | belongs to the new trading day (no − 1 ms) | `sutr_types.trading_day_index` via `sutr_sessions.step_m12`; `sutr_ranking.fresh` |
| A-39 | sessions_htf AI-M6, AI-M7 (R-V6) | Session bucket and sessIn on charts ≥ 1 D | Asia / London / NY / other by the bar's open (no overlaps); on ≥ 1 D charts too (BTC D reads Asia) | `sutr_sessions.series_m12`, `step_m12` |
| A-40 | sessions_htf AI-E1, AI-E2, AI-E4 | POOR interval (closed in §11.3 / F-25, half-open in EX-26); per-interval tier split | EX-26: [a, b) is POOR iff a < e + 15 min and b > e − pre; highest overlapping tier per interval; evPoor on t and t + 1, evPoorEntry2 on t + 2; EMPTY / STALE lists give no windows | `sutr_sessions._overlap`, `_interval_state`, `step_m14` |
| A-41 | sessions_htf AI-E3 (R-V5) | Alert 13 "within 30 min of a tier-A event" | announced on the first engine bar with 0 ≤ e − time_close ≤ 30 min, once; missed between closes > 30 min apart | `sutr_sessions.step_m14` |
| A-42 | volatility RV-1 (VV-1, EC-1) | vState numbers (ARCH row 09 names only) | WARMUP 0, COMPRESSED 1, NORMAL 2, EXPANDED 3 = ref_s9 code + 1; the record field `vState` exports these, the comparison layer maps | `sutr_volatility.step_m09`; `sutr_engine.RECORD_FIELDS` |
| A-43 | volatility RV-2, RV-3, RV-4 | Slot source, the "session" of a slot, when a mean enters the ring | M12's `m12_slotIdx`; occurrence key (home-zone date, slot), a repeated DST hour is one occurrence; pushed when the next occurrence opens on an engine bar | `sutr_volatility._slots`, `_occ_keys`, `step_m09`, `step_m10` |
| A-44 | volatility RV-5, RV-6 | The warm-up latch on non-engine bars; dwell while undefined | caught up at the next engine bar from `m09_pi`; dwell 0 while undefined | `sutr_volatility._catch_up`, `hys_step` |
| A-45 | volatility RV-7 | What plot 16 shows | π unmasked (pct_ds on ≤ 1h with a template, else pct_raw), not masked by WARMUP; engine value held on the unconfirmed bar (R-49) | `sutr_volatility.step_m09` |
| A-46 | volatility RV-8, RV-10 (VV-7) | ds ratio fallback; tercile age | TR / slotM if slotN ≥ 5 and slotM > 0, else 1.0; gAge 0 on the change bar, Q_reg = 1.0 iff gAge ≥ ⌈H/6⌉ | `sutr_volatility.pre_bar_m09`, `series_m09` |
| A-47 | volatility RV-12 | THIN while RVOL is na | False, with `thinValid` | `sutr_volatility.step_m10` |
| A-48 | volatility RV-13, RV-14, RV-15 | Regime label text, change event, M10 as an M16 input | "<VState> · <trend> · abnormal"; a change excludes WARMUP; M10 not in the label | `sutr_volatility.regime_label`, `step_m16` |
| A-49 | forecast_risk AF-1 | The origin's tercile g_s | M09's Phase A series `m09_terc` | `sutr_forecast._g_at` |
| A-50 | forecast_risk AF-3, AF-4, AF-5 | Both caps on one chart; status codes; "range needed for markers" | CAP_15_30 wins; codes 0 NORMAL … 5 NONE with "needs ~N more bars"; rangeOk = NORMAL, or PROVISIONAL when allowed | `sutr_forecast.step_m20`, `_text` |
| A-51 | forecast_risk AF-6 (G-7, EC-7) | `M20Out.q10H/q50H/q90H` semantics | the band (na in NONE); the tercile ring's quantiles are `M20OutX.q10T/q50T/q90T` | `sutr_forecast.step_m20` |
| A-52 | forecast_risk AF-7, VFR-6, VFR-7 | Coverage warm-up; Wilson z; interpolation form | bar_index ≥ 513; z = 1.959964; Hazen form (parity tolerance 1e-10 per F-38) | `sutr_forecast.step_m20`, `cone_q` |
| A-53 | forecast_risk AR-1 (VFR-1) | "nearest opposite-side Active pool" for the stop | states {4, 5, 6, 11}, every zone kind excluded, parked zones excluded, ≥ 0.5 ATR, ≤ 8 ATR, ties by key | `sutr_risk.pick_stop` |
| A-54 | forecast_risk AR-3 (VFR-4, EC-1) | §11.3 rung 7 needs a tier-B flag M14 does not export | derived from M14's tiers; an overlap of a B window and an A remainder with no POOR part reads N4 where an exact flag gives N14 | `sutr_risk.step_m22` |
| A-55 | forecast_risk AR-5 (VFR-3, G-3, EC-3) | `f_crrP(side, S)` (R-48) has no target distance, F-65 wants the placebo's own geometry | a = D/A of this bar's plan target on that side; na without one (the placebo slot is skipped) | `sutr_risk.f_crrP`; `sutr_signal._placebo` |
| A-56 | forecast_risk AR-8 | No template and a futures cost preset | preset by root applies; CRR′ / gap_R na; rung 11 "gap risk unknown" | `sutr_risk.cost_params`, `step_m22` |
| A-57 | calibration AC-1, AC-2 | §10.5 gate "per outcome O5/O1" vs §10.4's statistics | one gate per H on the O5 window, clause (f) on the role-1 subset; O1 reads the O5 shift | `sutr_calibration.resolve_m21`, `f_isK4`, `f_shift` |
| A-58 | calibration AC-4 | n_b and deff between resolution bars | those of the last gate evaluation | `sutr_calibration.resolve_m21`, `k4_half` |
| A-59 | calibration AC-7, AC-9 | HOLE window; the hit rule's window | bars bar0+1..bar0+H, late tested first; y from Phase A hiH / loH at bar0 + H (Pine's window skips na) | `sutr_calibration.resolve_m21`, `_hit` |
| A-60 | calibration AC-10, AC-11 | Clause (e) at E2 needs the tercile of bar t (M09 runs at E8); session bucket | `m09_terc` of bar t; `M12Out.sessBucket` | `sutr_calibration._terc_now`, `resolve_m21`, `issue_m21` |
| A-61 | calibration AC-12, AC-13, AC-14, AC-15 | Probe population, na prior, frozen values | M17 selects (M21 checks and counts); na pPrior not issued; frozen pDisp = M21's clamp(pPrior + shift); d unclamped, P = `Liq.price` | `sutr_calibration.issue_m21` |
| A-62 | calibration AC-18 | Readout refresh | drift, ECE and floor refreshed on update bars only | `sutr_calibration.resolve_m21` |
| A-63 | visual_debug AI-V1, AI-V2, AI-V17 | Outcome-tag pool; tag source and the "↺" price | a tag belongs to its marker record (FIFO 50); source = M23's scenario end; ↺ at the close of the replacing bar; past x through f_x | `sutr_visual._tag`, `_delete_marker`, `events_m25`, `f_x` |
| A-64 | visual_debug AI-V3; ECR-V2 | Marker y under belowbar / abovebar | y exported na; the checker should compare (x, yloc, text) | `sutr_visual._marker` |
| A-65 | visual_debug AI-V4 | Path anchor when the last confirmed bar fails dataOK (X-PATH "last confirmed close") | the last engine bar; `audit_m26.anchorNotLastConfirmed` flags it | `sutr_visual.v1_m25`; `sutr_debug.audit_m26` |
| A-66 | visual_debug AI-V5, AI-V6, AI-V7, AI-V14 | Path style, V1 signature, target and invalidation lines | §9.1 styles; signature (x0, H, style, cone status, tick-rounded points); lines x0 → x0 + H, the frozen T while LIVE; invalidation at the frozen I, or the leading side's stop in Detailed NEUTRAL | `sutr_visual.path_style`, `v1_m25`, `v23_m25` |
| A-67 | visual_debug AI-V8 | "✓ swept" | 3 bars after T traded through and left {4, 5, 6, 11}, or a TARGET end | `sutr_visual.v23_m25` |
| A-68 | visual_debug AI-V9 | Label text, PoT replacement, the no-target label's y | "<name> ▲ 1.8 ATR · DS 74", PoT after K4 (gate ON and clause (g)), C ± 6 A for "no target within 6 ATR" | `sutr_visual.build_display`, `_reach_tail` |
| A-69 | visual_debug AI-V10 | R-16 retention [0, 6.6] vs X-BAND [0.25, 6] | M25 draws M17's T; M26 reports a retained incumbent (`xBandRetained`), counts anything else | `sutr_debug.step_m26` |
| A-70 | visual_debug AI-V11, AI-V12 | Tags on labels vs the §12.5 texts; price format vs the "21,346.25" examples | glyph texts exact, every other label gets its tag; format.mintick without thousands separator (R-51) | `sutr_visual.f_tag`, `_label`, `tostr0` |
| A-71 | visual_debug AI-V13, AI-V15, AI-V16; IG-1, IG-2 | Label collisions, status texts, Detailed / Classic geometry | one move to x0 + 25 under 0.5 A; N4 / N11 texts without the numbers no module exports; Detailed top 3 by M17 rank, Classic zone box f_x(anchorBar) → x0 + 20 | `sutr_visual.v23_m25`, `reason_text` |
| A-72 | visual_debug AI-D2, AI-D6, AI-D7, AI-D9 | X-RARE, X-CONF, X-BAND scopes | marked set of 200; a live same-side marker counts unless that scenario ended this bar; BALANCED decision bar = emission − 1; only the Clean target line in state "target" | `sutr_debug.step_m26` |
| A-73 | visual_debug AI-D3, AI-D5, AI-D8 | X-GAP, X-SCEN and X-PATH oracles | X-GAP raw on engine bars (A na reported); resolution stop first, then one-tick target, then emitBar + H; cone status from n_T / pooled counts | `sutr_debug.step_m26`, `scen_resolution`, `_cone_status_want` |
| A-74 | visual_debug R-4, R-5 | Checks M26 does not count | X-ALERT dedupe scopes and the 4-of-5 rule, X-WARM, xBand under Classic; `xEvt_aggFlags` lenient on code 13 | `sutr_debug.step_m26` |
| A-75 | signal AI-S25 | N4 scope | the whole tier-A window (POOR part and remainder) on the decision or entry bar | `sutr_signal.event_fails` |
| A-76 | signal AI-S26 | R-42 "gap risk unknown" | fails N2 (`M22Out.gapUnknown` or the plan reason) | `sutr_signal.gap_unknown`, `q_data_fails` |
| A-77 | signal AI-S27, AI-S29 | Alert classes 9-12: which event, which name | the one selected lifecycle event per side (DOL §5.4); the object as shown at the previous engine bar | `sutr_signal.select_life_event`, `m24_core` |
| A-78 | signal AI-S28, AI-S34 | Type tags in alert messages; clock times | tag after "(not an edge)" per class; times = bar open, New York | `sutr_signal.m24_core`, `hhmm` |
| A-79 | signal AI-S31 | M23's inputs (§3.1 row 23 lists no M14) | M23 reads M14Out (legal at E1) | `sutr_signal.gather_m23` |
| A-80 | signal AI-S32, AI-S33 | Ring order of records closing on one bar; plot 12 under fixed sizing | (exit bar, open order); CRR′ (not CRR′_fix) | `sutr_signal.m23_core` |
| A-81 | ranking AI-K24, AI-K25, AI-K26 | dTk formula; RC_PRIOR_SWEEP scope; RC_ROUTE counts | round(\|P − C\|/mintick); per side over 24 engine bars; route counts on T only (open interval C..P) | `sutr_ranking.step_m17`, `route_counts` |
| A-82 | liquidity R-L23 | A chart FVG gated out by F-11b | tracked in imFvg without a `Liq`; the next consecutive FVG opens its own zone; BOS on bar t counts for an FVG confirmed on t | `sutr_liquidity.step_m07`, `fvg_quality` |
| A-83 | calibration (verification residual) | DOL §10.2 "PAV over bucket midpoints" vs ARCH §10.3 / AI-2 weighted PAV (weights 50 + n_b) | ARCH: weighted PAV; the DOL text should follow | `sutr_calibration.resolve_m21` |
