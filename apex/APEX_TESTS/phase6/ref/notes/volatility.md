# SUT-R volatility (M09 Volatility Engine, M10 Volume Engine, M16 Regime Engine): notes

Provider file: `sutr_volatility.py` (version 1.0.0). Tests: `tests/test_sutr_volatility.py` (53 tests). Smoke:
`tests/smoke_sutr_volatility.py`. Written from ARCH (§3.1 rows 09, 10, 16; §3.3 E-6; §4.1; §4.2 E8, E9; §6.3; §6.4;
§20.2 R-28, R-31..R-34), MATH (§0.3, F-16..F-22, F-43), REG (VOL-01..07, VLM-01..04, SES-01, TRD-01) and BUILD_PLAN
S9. The .pine, its snapshots, `indicators/dol_engine.pine` and the Pine harness outputs were not opened.

## What it implements

| Function | Output | Source |
|---|---|---|
| `series_m09(ctx)` | `m09_occKey`, `m09_pctRaw`, `m09_psi`, `m09_terc`, `m09_gAge`, `m09_shock` (+ `m09_slotIdx` when M12 gave no `m12_slotIdx`) | F-16, F-19, F-20; R-32 occurrence key and gAge |
| `pre_bar_m09(ctx, es, bar)` | `m09_slotN`, `m09_slotM`, `m09_dsRatio`, `m09_dsX`, `m09_pctDs`, `m09_pi` (> 1h or no template: `m09_pi` = pct_raw) | F-17 with the TR table as of t−1 (E-6); R-28 |
| `init_m09(ctx)` | `M09State` | Hys-B / Hys-A from `Inputs.volHysteresis` (F-18) |
| `step_m09(ctx, es, bar, bo)` | `M09OutX` (subclass of `M09Out`) | E8: WARMUP counter and latch (§6.3, R-32), Hys-B (F-18), shock clock (F-20), tercile (F-19), TR table write |
| `series_m10(ctx)` | `m10_wFeed`, `m10_wV`, `m10_noVol`, `m10_constV`, `m10_zeroShr` (+ `m10_slotIdx`, `m10_occKey` when M09's series did not run) | F-22, R-34, REG VLM-01 |
| `pre_bar_m10(ctx, es, bar)` | `m10_volSlotN`, `m10_volSlotMed`, `m10_rvol`, `m10_thin` | F-22, R-33 with the volume table as of t−1 |
| `init_m10(ctx)` / `step_m10(...)` | `M10State` / `M10OutX` (subclass of `M10Out`) | E8: volume table write (mean volume per bar per occurrence, R-33), wV, RVOL, THIN, volDq |
| `init_m16(ctx)` / `step_m16(...)` | `M16State` / `M16OutX` (subclass of `M16Out`) | E9: label (§3.1 row 16, VOL-06), regime-change event, Q_reg (F-43), EXPANDED flag |

Imported Phase 5 references: `refcommon` (percentrank with the docs na rule, round9/cmp9, shift), `ref_s9_vol`
(tercile, tercile_age, volume_trust with the R-34 rule, w_feed, the `_cmp` helper) and `ref_s6_sessions` (slot_index
as the fallback for M12's series, local_fields, TEMPLATES). Adapted bar by bar from `ref_s9_vol`: the slot tables
(`SlotTable`, mean for TR and median for volume), `ds_ratio`, the Wilder RMA of `refcommon.rma` (`WilderRma`), the
500-bar percentrank (`PctRank`), `used_slot_min`, the warm latch, `hys_classify` (`hys_step`), `shock_clock`, `q_reg`
and `rvol_from_table`.

Cross-check: every series and every engine-bar output above is **bit-identical** to `ref_s9_vol.compute` (rulings
R-28, R-31..R-34 applied there) on NQ 1h, ES 5m, BTC 1h, NQ 15m (2,500 bars each), NQ 4h (R-28, pct_raw), EURUSD 1h
(tick volume, wFeed 0.4), NQ 1h with "tv9" and with Hys-A, eight E13 stress scenarios (S02 flat line, S05 gaps, S16
na volume, S17 partial volume, S22 data holes, S30 / S32 DST, S37 FX), and three synthetic fixtures (constant TR, the
non-engine-bar latch, the DST fall-back hour). Table diagnostics (commits, empty occurrences, same-slot new
occurrences) match too. A wider one-off scratch run (full NQ 1h, GC 1h; 12,000-30,000 bars of ES 5m, BTC 1h, NQ 1m,
CL 5m, EURUSD 15m; tv9 and Hys-A variants) also gave 0 mismatches. The one documented difference is RV-18.

## Readings chosen for ARCH ambiguities

Each reading is also an archIssue in the Phase 6 report. R-32 settles most S9 details; the rows below are what it
leaves open, or where SUT-R's own contract adds a choice.

| Id | Where ARCH is silent or conflicting | Reading |
|---|---|---|
| RV-1 | `vState` numbers: `sutr_types.VState` (WARMUP 0 … EXPANDED 3, "Numbers are SUT-R's") vs ref_s9_vol and its probe plot (−1 … 2) | M09Out carries VState; VState = ref code + 1 (`VSTATE_OF_REF`). The record field `vState` ("_p Hys-B") therefore exports SUT-R numbers. See EC-1. |
| RV-2 | Where M09/M10 get the slot (§3.1 row 09 input "M12 slot") | M12's Phase A series `m12_slotIdx`. Without it (a stand-in M12) the same `ref_s6.slot_index` of the session-template input, under the name `m09_slotIdx`. R-28: no template or above 1h → no slot. |
| RV-3 | The "session" of a slot (F-17 "per session") | R-32's (home-zone date, slot): key = datekey · 100 + slot. A repeated DST fall-back hour on 1h is one occurrence (one mean of both bars; test). A data hole of whole days starts a new occurrence of the same slot. |
| RV-4 | When a session's mean enters the ring | When the next occurrence opens on an engine bar (E8), not at the session's end. After a hole, the last occurrence is pushed on the first engine bar after it. An occurrence with no valid value is not pushed (S16: 1,486 empty occurrences, 0 commits). Reads at Phase A of bar t see the table as of t−1 (E-6). |
| RV-5 | The latch on bars where the engine does not run | §6.3 "stays WARMUP until" is a `var` latch evaluated on every confirmed bar; a non-engine bar uses the counter held from the last engine bar. SUT-R catches the non-engine bars up at the next engine bar from the Phase A series `m09_pi` (vState only changes at E8, so the outputs are the same). The unconfirmed last bar never moves it. A synthetic fixture where the latch closes on a non-engine bar and the next engine bar alone would not warm up matches ref_s9 bit for bit. |
| RV-6 | Dwell while the Hys machine is undefined | Hys-B is fed π masked until the latch (R-32); its first valid input starts it with dwell 0. `M09Out.dwell` is 0 while undefined. |
| RV-7 | What plot 16 / `volPct` shows | π unmasked: pct_ds on ≤ 1h with a template, else pct_raw; na until its 500-bar window holds no na. It is not masked by WARMUP. |
| RV-8 | ds ratio rules | TR / slotM if slotN ≥ 5 and slotM > 0, else 1.0 (F-17; R-32). The RMA14 and the percentrank run over every chart bar, bars 0..12 included. |
| RV-9 | VOL-05 "INSUFFICIENT → V check NOT-PASSED" vs `M09Out.shockAge: None = none on record` | shock na while A[1] is na or ≤ 0 (MATH §0.3). shockAge counts from the last engine bar with a shock; None before the first. The na flag is exported as `M09OutX.shockValid`; M23 decides (sutr_signal passes None). See EC-3. |
| RV-10 | tercile age (DESIGN-SILENT in the ref card) | R-32: 0 on the change bar, restarts at 0 after an na; counted over chart bars (Phase A). g is None while ψ is na. Q_reg = 1.0 iff gAge ≥ ⌈H/6⌉, else 0.8 (also while na, VOL-07). |
| RV-11 | `M10Out.volDq` (not in §6.3's list) | DEGRADED if volume is unavailable (sutr_foundation RF-8: wFeed-0 type, na volume, Σ₅₀ nz(volume) = 0); else WARMING before bar 99 (R-34); else DEGRADED if wV = 0 (constant volume: readouts hidden, X-VOLINV "DEGRADED, not BLOCKED"); else OK. A heavy zero share halves wV and stays OK. |
| RV-12 | `M10Out.thin` is a bool, THIN is na while RVOL is na | False while RVOL is na (VLM-03 "INSUFFICIENT → not shown"); `M10OutX.thinValid` says which. An na volume bar adds nothing to its occurrence; RVOL is na on it. |
| RV-13 | Label text (§3.1 row 16 "volatility · trend · abnormal") | `"<VState name> · <TREND / TRANSITION / RANGE> · abnormal"`, separator " · ". WARMUP shown as such (VOL-06). The trend part is omitted while M08's trState is None (TRD-01 "INSUFFICIENT → no label"). "abnormal" while shockAge < ⌈H/4⌉ (RI-8). M08 codes 1 / 0 / −1 are ref_s5's (sutr_structure TR_TREND / TR_TRANSITION / TR_RANGE). |
| RV-14 | The regime-change event | vState ≠ vState[1], neither WARMUP (leaving WARMUP is not a change; ref_s9 regimeChg). Since vState only changes at E8, vState[1] = the previous engine bar's value, which M16State keeps (a history read; ARCH gives M16 no owned structure). |
| RV-15 | `M16Out.expanded`; M10 as an M16 input | expanded = vState == EXPANDED (N5). ARCH lists M10 as an M16 input but names no volume term in the label, so M10 does not enter it. |
| RV-16 | Nine-digit comparisons | Raw by default; scenario `"m09_compare"` / `"m10_compare"` = `"tv9"` switches the ratio, percentrank, tercile, shock, wV and RVOL comparisons (the AI-L18 pattern). The Hys thresholds compare raw in both modes (ref_s9; π is a multiple of 0.2). |
| RV-17 | R-31 (S9 T5 on vState: tail agreement only) | A harness gate rule; nothing to implement. |
| RV-18 | Which dataOK defines the engine bars | M01's: A > 0 with the nine-digit rounding in every mode (sutr_foundation RF-15). ref_s9_vol's default data_ok is raw. They differ only where 0 < A < 5e-10 (S02 flat line: 59 bars), where SUT-R writes no table and steps no machine. With "tv9" on both sides they agree bit for bit (test). See EC-4. |

## Interface gaps

- `M09Out` has no field for the tercile ψ, the latch, the Hys machine code, the shock flag's validity, `shockWin`,
  `vStatePrev` or the slot read; `M10Out` none for wFeed, the table read or THIN's validity; `M16Out` none for the
  label parts. All are in the subclasses `M09OutX`, `M10OutX`, `M16OutX` (README rule 2). No `sutr_types` edit was
  made.
- `EngineState` has no `m16` field. The engine's `init_states` sets it with `setattr` (works); `step_m16` also creates
  it if a test calls it without `init_m16`.
- `M09Out.shockAge = None` means both "no shock on record" and, before bar 14 or on an A[1] ≤ 0 bar, "shock flag na".
  REG VOL-05 wants the second to fail the V check (see EC-3).
- The series names (all `m09_` / `m10_` prefixed, owner M09 / M10) are listed in the table above; no other module
  reads them yet. The pre-bar values are written by `Engine._pre_bar`, which creates the arrays on first sight.

## Engine / README change requests (exact function or field)

- **EC-1, `sutr_engine.RECORD_FIELDS`, field `vState` ("_p Hys-B").** It exports `int(o.m09.vState)` in SUT-R numbers
  (WARMUP 0 … EXPANDED 3, default 0). ref_s9_vol and its probe plot "vState [L2]" use −1 … 2. Either the comparison
  layer maps (Pine = SUT-R − 1), or the record lambda becomes `int(o.m09.vState) - 1` with default −1. The Pine side
  was not opened, so SUT-R does not choose.
- **EC-2, README "sutr_volatility.py" and the stand-ins.** List the file as written (integrator; M09, M10, M16), with
  the scenario keys `m09_compare` / `m10_compare` ("raw" / "tv9"). `tests/smoke_ranking.py`, `tests/smoke_signal.py`
  and `tests/smoke_structure.py` can now load the real provider instead of the default-output stand-in (M23's N0, N5
  and N6 then see real `vState` and `shockAge`).
- **EC-3, `sutr_types.M09Out` (or `sutr_signal`'s N6 check).** Add `shockValid: bool` (here `M09OutX.shockValid`) so
  that M23 can fail the V check while the shock flag is na (REG VOL-05). As written, sutr_signal passes N6 on
  `shockAge is None`. On engine bars this only concerns bar 13 (A[12] is na) and bars after an A[1] ≤ 0 bar.
- **EC-4, `sutr_foundation.series_m01` (dataOK) vs the raw default.** M01 compares A > 0 with the nine-digit rounding
  even when every other module compares raw (README "the default stays raw"). If parity with the raw references is
  wanted, dataOK needs the same scenario switch; otherwise RV-18 is the documented difference.
- **EC-5, `sutr_types.EngineState`.** Add `m16: Any = None` for symmetry with the other states (the engine already
  sets it with `setattr`).
- **EC-6, `sutr_signal.gather_m24` (`AlertIn.dq`).** As foundation EC-3: if the chip's volume state should be M10's
  trust state, merge `{"volume": bo.m10.volDq}` there; M10's reading (RV-11) extends RF-8 by the wV = 0 rule.

## NotImplemented

- Slot tables on a seconds chart (tfSec < 60 or not a whole minute, ≤ 1h, with a template): `init_m09`, `init_m10`
  and `series_m09` raise NotImplementedError, as M12 does. The slot index is minute-based (MATH F-17); SUT-R data are
  ≥ 1m.

## Verification run (2026-12-10)

- `tests/test_sutr_volatility.py`: 53 tests OK (hand fixtures for the slot tables, RMA, percentrank, Hys-B / Hys-A,
  label, volDq; synthetic constant-TR, non-engine latch, DST fall-back, na volume, unconfirmed last bar, no template,
  above 1h, template input; bit-identical cross-checks listed above). Every other `tests/test_*.py` file still passes:
  engine scaffold 21, foundation 40, lifecycle 50, liquidity 65, ranking 46, signal 60, structure 40, htf 25,
  sessions 47, types 42.
- `tests/smoke_sutr_volatility.py` part 1: E0-E11 on the first 2,000 bars of NQ 1h, ES 5m and BTC 1h with every
  provider file that exists (M21 stand-in only), plus a 1,500-bar prefix re-run (causality: identical outputs on
  every shared engine bar). Part 2: E0-E9 to completion on S02, S05, S13, S15-S19, S22, S24, S30-S32, S37-S40 with
  real M01/M02/M08/M12/M14 and stand-ins for M03-M07, M13, M21. Invariant violations: 0 everywhere. Only operation
  counts and invariant counters are printed: no state shares, switch rates, warm-up timing or pre-registered
  statistic.

## Verification (independent verifier, 2026-12-11)

The verifier wrote a second route from the contract, not from the readings above. The contract is ARCH (§3.1 rows 09,
10 and 16, §3.3 E-6, §4.2 E8 and E9, §6.3, §6.4, §20.2 R-28 and R-31..R-34), MATH (§0.3, F-16..F-22, F-43), REG
(VOL-01..07, VLM-01..04) and the BUILD_PLAN S9 card. The second route has its own pieces:

- `ta.percentrank(·, 500)`, with na while any of the 500 previous values is na;
- the Wilder RMA, seeded with an SMA;
- slot rings keyed on the (home-zone date, slot) occurrence, committed at E8 when a new key arrives. Phase A reads
  the rings as of t−1;
- the slot index from zoneinfo: America/New_York for CME, FX and EQUITY, UTC for CRYPTO; 60-minute slots on 1h,
  30-minute slots below;
- the R-32 latch: min(slotN, 5) over the last 500 engine bars, evaluated on confirmed bars;
- a fresh transcription of F-18;
- the F-20 shock clock, F-22 wV, the F-21 RVOL median, the label and Q_reg.

From SUT-R it takes only tr / atr14 (M02), dataOK (M01) and `template_of` (M12). It does not use `ref_s9_vol`. The
forbidden paths appear only in disclaimer text (the `sutr_volatility.py` docstring and this file), and nothing reads
them. **No defect was found. `sutr_volatility.py` is unchanged.**

Checks (0 mismatches each):

1. **Second route against the provider, every bar.** The compared values were:
   - the Phase A series: slotN, slotM, ratio, dsX, pct_ds, pct_raw, π, ψ, g, gAge, shock, the volume ring's count
     and median, RVOL, THIN, wV;
   - the set of engine bars, and on each one: vState, dwell, pct, g, shockAge, slotWarmMin, wV, rvol, thin, qReg,
     regimeChange, expanded, regimeLbl;
   - the warm bar.

   Data sets:
   - real windows: NQ 1h, 15m and 4h (no slots, pct_raw); ES 5m and 15m; BTC 1h and 5m; EURUSD 1h (FX);
     CL 5m; GC 1h; RTY 1h;
   - NQ 1h with Hys-A, and NQ 1h with an unconfirmed last bar;
   - all 56 scenarios of `apex/validation/stress/out/manifest.json`. They include S02 (flat line), S15 and S16
     (zero or na volume), S19 (12 bars, no engine bar), the DST scenarios S30-S32, S39 and S40 (weekly and
     daily, no slots) and S45 (1m, 20,000 bars).

   That is 69 runs, 0 mismatching columns.

   Warm bars, all equal on both sides: NQ 1h 627, ES 5m 1892, BTC 1h 634, NQ 15m 972, NQ 4h 513, EURUSD 1h 632,
   CL 5m 1891, GC 1h 627, ES 15m 972, RTY 1h 627, BTC 5m 2386, S45 (1m, 20,000 bars) 7410.
2. **Hand cases (51).** Each case was derived on paper from ARCH or MATH and then run. The main ones are now tests
   (item 5).
   - F-18: an exhaustive Hys-B and Hys-A grid against the second transcription (4 states × dwell 0-12 × π 0..100
     in steps of 0.2, plus na: 40,160 cases). Ties: N at π = 15.0 goes to C; C at 35.0 stays C; E at 65.0 stays E;
     dwell 9 blocks.
   - R-32 warm bar on BTC 5m with constant TR. slotN is 4 at bar 1451 (day 5, slot 1) and 5 at bar 1452, so the
     first warm bar is 1451 + 500 = 1951. slotWarmMin is 4 / 5 there, and the state moves from WARMUP to EXPANDED.
   - E-6, a hole of whole days whose last and first bars share slot 5 (crypto 1h). slotN is 9 on the first bar
     after the hole (the pre-hole occurrence is pushed at that bar's E8), 9 at the next slot, 11 and 10 one day
     later. slotM is the plain mean of the 11 occurrence TRs. The volume ring is the same.
   - F-21 RVOL. 9 sessions give na. The median of an even count gives 22 / 11 = 2.0. A full ring gives
     3 / 12 = 0.25, THIN. Volume 0 gives RVOL 0.
   - F-22 / R-34 wV. 0 at bar 98 and 0.6 at bar 99. A 10 % zero share keeps 0.6; 11 % gives 0.3. 19 identical
     values keep it; 20 give 0. An na volume gives 0 and DEGRADED.
   - F-20 shock. TR = 6 = 3·A[1] with A = 2.0 exactly is a shock; 5.99 is not; bar 13 is na. shockAge is None,
     then 0, then 14 (abnormal, < ⌈60/4⌉ = 15), then 15 (not abnormal).
   - F-43 Q_reg. 0.8 at gAge 9 and 1.0 at gAge 10 (H = 60); ⌈20/6⌉ = 4.
   - F-19 tercile cuts. 33.2 gives 0, 33.4 gives 1, 66.6 gives 1, 66.8 gives 2, na gives None. The tercile age
     restarts at 0 on a change and after an na.
   - VOL-06 regime change over W, N, E, E, N: leaving WARMUP is not a change.
   - F-16 percentrank ties use ≤.
3. **Pine semantics.**
   - na propagation: TR or A[1] na makes the shock flag na, and a compare with na is false. The tables skip na.
   - Wilder RMA14 of the ratio: the SMA seed is exactly 1.0 here, so the seed reading cannot matter.
   - ⌈H/4⌉ and ⌈H/6⌉ use `math.ceil`.
   - E-6: Phase A reads the tables as of t−1. The unconfirmed last bar neither writes a table nor moves the latch.
   - M16 reads only `bo.m08` and `bo.m09`, which are earlier steps. Iteration order is deterministic.
   - pine_round, tau modulo, tick rounding and `[1]` + lookahead_on HTF reads are not used by M09, M10 or M16.
4. **Interface.**
   - Every README signature exists with the right arguments and return types: `series_m09`, `pre_bar_m09`,
     `init_m09`, `step_m09`, the same four for M10, and `init_m16` and `step_m16`. The registry resolves them.
   - The outputs subclass `M09Out`, `M10Out` and `M16Out`, and every declared field is filled with the
     `sutr_types` units and codes.
   - The consumers read only filled fields: `sutr_signal` (vState, shockAge for N0, N5 and N6), `sutr_forecast`
     (g, qReg, series `m09_terc`), `sutr_calibration` (`m09_terc` at E2, g at E15), `sutr_visual` (pct,
     shockAge, g) and `sutr_debug` (vState, shockAge against `hc.shockWin` = ⌈H/4⌉). The record fields `volPct`
     and `vState` match the outputs (smoke "record" counter). The other groups' stand-ins read nothing from these
     outputs.
5. **Tests and smoke.**
   - Added `TestVerifierHandCases` (7 tests) to `tests/test_sutr_volatility.py`. They cover the F-18 grid, the
     BTC 5m warm bar, the E-6 same-slot hole, the RVOL ring and THIN, the wV boundaries, the shock boundary and
     clock, and the Q_reg boundary. The file now has 60 tests, all OK.
   - Every SUT-R unit test file passes: calibration 25, engine scaffold 21, foundation 44, lifecycle 50,
     liquidity 65, ranking 46, signal 60, structure 40, debug 45, forecast 17, htf 27, risk 20, sessions 47,
     visual 38, volatility 60, types 42.
   - `tests/smoke_sutr_volatility.py` exits 0. Part 1 (NQ 1h, ES 5m, BTC 1h, E0-E11, prefix causality) and part 2
     (17 stress scenarios, E0-E9) report 0 invariant violations everywhere. Only operation counts and invariant
     counters were looked at; no pre-registered statistic was computed.

Residuals. None is a defect against ARCH's text. Each is a reading or a change request for the Phase 6 report.

- **VV-1 (EC-1, open).** The record field `vState` exports SUT-R numbers (WARMUP 0 … EXPANDED 3). ref_s9 and its
  probe use −1 … 2. The comparison layer must map one to the other (AI-R2 / R-50). Until then, every vState
  comparison is off by one.
- **VV-2 (EC-3, open).** `M09OutX.shockValid` exists, but `sutr_signal` N6 does not read it. REG VOL-05 wants an na
  shock flag (INSUFFICIENT) to fail the V check. On engine bars this concerns only bar 13 and bars after an
  A[1] ≤ 0 bar, where N0 or dataOK usually fails first.
- **VV-3 (EC-4 / RV-18, open).** M01's dataOK uses the nine-digit A > 0 test, while this module defaults to raw. The
  engine bars differ only where 0 < A < 5e-10 (S02).
- **VV-4 (EC-5, open).** `EngineState` has no `m16` field. `setattr` works.
- **VV-5 (RV-4, parity watch-point).** Under E-6 with commit-on-arrival, the occurrence that precedes a hole of
  whole days is not readable on the first bar after the hole when both bars share a slot (hand case: slotN 9, not
  10). This is R-32-consistent and is now a test. A Pine port that commits at session end instead would differ on
  exactly those bars.
- **VV-6 (RV-13, display only).** While vState is WARMUP and M08 has a trend, the label reads "WARMUP · TREND".
  ARCH §3.1 row 16 does not say whether the trend part is dropped during WARMUP.
- **VV-7 (RV-10 / F-43 reading).** gAge is 0 on the bar where g changes, so Q_reg = 1.0 needs ⌈H/6⌉ further bars
  without a change. Q_reg is 0.8 while gAge is na. Both follow R-32 and the ref.
- **VV-8 (coverage).** The second route checked the default raw compare only. The `"tv9"` switch (`m09_compare` /
  `m10_compare`) is covered only by the writer's cross-checks against `ref_s9_vol`, and the seconds-chart
  NotImplementedError only by the writer's tests. `volDq` is covered by a hand case (na volume) and the smoke
  invariant counter, not by the second route.
- **VV-9 (carried over).** EC-2 (other groups' smokes still use M09 / M10 / M16 stand-ins) and EC-6 (`AlertIn.dq`
  volume chip) stay open.
