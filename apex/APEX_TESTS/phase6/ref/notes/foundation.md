# SUT-R foundation (M01 Data Integrity, M02 Instrument Normalisation): notes

Provider file: `sutr_foundation.py` (version 1.0.0). Tests: `tests/test_foundation.py` (40 tests). Smoke:
`tests/smoke_foundation.py`. Written from ARCH, MATH, REG, BUILD_PLAN S3/S17 and VALIDATION_PLAN (read only). The
.pine, its snapshots, `indicators/dol_engine.pine` and the Pine harness outputs were not opened.

## What it implements

| Function | Output | Source |
|---|---|---|
| `series_m02(ctx)` | tr, atr14, atr100, atr200, atrE, lvr, uBl | MATH F-01..F-03; ref_s3_atr.m02_series (imported); atrE through `sutr_types.atr_e` (R-53) |
| `step_m02(ctx, es, bar, bo)` | `M02Out` | ARCH §3.1 row 02; asset class R-22 (`sutr_types.asset_class`); TV = mintick · pointvalue; TF group ≤ 900 s |
| `series_m01(ctx)` | dataOK, warm, gapBar, holeBar | ARCH §4.2 E0, RT_pine P-15/P-20; MATH F-06/F-07; R-25 as corrected by R-60 |
| `init_m01(ctx)` | `M01StateX` (subclass of `M01State`) | the run's template, cost state and parsed event list |
| `step_m01(ctx, es, bar, bo)` | `M01Out` | integrity ring, integInH, integShareH, warm, warmText, dq, dqBlockedNow, stdChart |

Imported Phase 5 references: `ref_s3_atr` (m02_series, gap_bar, data_ok, warm_flag) and `ref_s6_sessions`
(break_calendar, trading_time, parse_events). Adapted parts, each cross-checked bit for bit on real data in
`test_foundation.py`:

- `hole_flags`: ref_s6 and ref_s11 `hole_flags`, with the previous close read from the bars. NQ 1h gives 5 HOLEs
  (the holiday reopens listed in the ref_s6 card); ES 5m gives 1 (2026-04-05 18:00 ET).
- `cost_state`: ref_s13 `cost_model`, on 14 symbols × 2 cost sources.
- The integrity window: ref_s3 `integ_in_h` and ref_s11 `qData`, on NQ 1h with H = 60.
- `event_list_state`: ref_s6 `event_state` `evList`, bar by bar on NQ 1h.

## Readings chosen for ARCH ambiguities

Each reading is also an archIssue in the Phase 6 report.

| Id | Where ARCH is silent or conflicting | Reading |
|---|---|---|
| RF-1 | R-25 measures `[time_close_{t-1}, time_t)`; ref_s6 and ref_s11 use `time_{t-1} + tf` | Use `ctx.closeTime`, ARCH's literal text. The two agree on harness and data-lab bars. |
| RF-2 | Which template HOLE uses; holidays (R-25, R-60, §17.5 group 5) | The session-template input. "Auto" means the R-30 map. The breaks come from ref_s6's calendar (DST-exact). Holidays are not predicted, so the CME holiday halt (4.0 h net) and a 13:00 ET equity early close (3.0 h) are not HOLEs, and a full-day closure is. With no template, or CRYPTO, every gap > 4 h is a HOLE. Bar 0 is never a HOLE. |
| RF-3 | MATH F-06 defines integInH over the bars (t − H, t]. ARCH §3.1 gives M01 a ring updated at E0, which runs only on engine bars. | The ring holds every bar's GAP-or-HOLE flag: step_m01 catches up the non-engine bars from the Phase A series. A HOLE on a bar whose dataOK is false still counts, as in ref_s11 qData. integShareH = flags / H, with denominator H from the start of the data (R-38). |
| RF-4 | dq "price" | OK on every engine bar. dataOK is the required-input check, and M01 runs only where it holds, so price BLOCKED cannot be seen at E0. See EC-2. |
| RF-5 | dq "volatility" | WARMING while not warm (§6.3 INSUFFICIENT → WARMING; §13.1 chip "○ warming 412/513"), else OK. The slot warm-up (M09, E8) is not visible at E0. |
| RF-6 | dq "costs" | §11.1 cost state mapped by §6.3 and §13.1: MANUAL → OK, ESTIMATED → DEGRADED ("◐ costs ESTIMATED"), INCOMPLETE → BLOCKED ("● costs unknown: enter costs"). Manual counts as entered whatever its values (None = 0, because a Pine input always holds a value). mintick ≤ 0, or a futures tick value ≤ 0, stays INCOMPLETE. |
| RF-7 | dq "events"; conflict with BUILD_PLAN S17 | The list is parsed once with the R-30 parser. EMPTY or STALE (every e < the bar's open) → DEGRADED (§6.3; §11.3: "disclosed on every marker, alert and chip"); else OK. Rejected lines leave the state alone (the parse count is M14's text). **Conflict:** with the default empty list the chip is always present, but S17's acceptance says "chip absent on ES 5m with Manual costs". §6.3 and §11.3 govern; S17 is read as tested with a current list. |
| RF-8 | dq "volume" is not in §6.3's list; X-VOLINV says "DEGRADED, not BLOCKED" | DEGRADED when volume is unavailable on the bar, else WARMING while bar_index < 99 (F-22 INSUFFICIENT), else OK. Unavailable means any of: wFeed = 0 for the type (index, economic, fundamental), volume_t is na, or Σ₅₀ nz(volume) = 0. Unavailability outranks warm-up. F-22's constant-volume and zero-share rules belong to M10's wV, not to this availability state. |
| RF-9 | dq "feed" and `delayedLive` | OK. A delayed feed matters only in realtime and never gates (§6.3). `delayedLive` needs `timenow`, which harness bars lack, and it is display only, so it is not computed. |
| RF-10 | Alert class 14, "a subsystem changes to BLOCKED", on the first bar | A subsystem counts when it is BLOCKED now and was not BLOCKED on the previous engine bar. Before the first engine bar every subsystem reads OK (the chip's rest state), so EURUSD on Auto costs reports `["costs"]` once, on bar 13. Order follows DQ_SUBSYSTEMS. Under this reading nothing else in SUT-R can ever become BLOCKED: costs are constant per run and price is never BLOCKED at E0. |
| RF-11 | N0 counter text | "warming up {bar_index}/513" until bar 513 (F-07: warm iff bar_index ≥ 513), "" after. |
| RF-12 | stdChart | `scenario["chart_is_standard"]` (R-47), default True. |
| RF-13 | `Inputs.engineStart` (§16.6 rung 6) | NotImplementedError (see below). |
| RF-14 | atrE | Through `sutr_types.atr_e` (R-53). Bit-identical to ref_s3's "fallback" rule on NQ 1h. |
| RF-15 | GAP and A > 0 comparisons | Nine-digit operator rounding ("tv9", ref_s3; TYPE §'float'). A comparison with na is false. The test pins it: a gap of 4·A[1] + 1e-12 is not a GAP, though a raw float compare would flag it. |

## Interface gaps

- `M01Out` has no field for the feature-level states (VALID … UNAVAILABLE) or for `delayedLive`, which ARCH §3.1 row
  01 lists. No current consumer reads them.
- `M01Out.warmText` carries only the bar-count part of N0. The "volatility slots k/5 sessions" part needs
  `M09Out.slotWarmMin`, which runs at E8, after M01 at E0.
- `M01StateX` is a subclass of `M01State` (README rule 2). It adds `lastBar`, `template`, `costState`, `events`,
  `evReport`, `evMax` and `blockedEvents` (a counter for the smoke). No `sutr_types` edit was needed.

## Engine / README change requests (exact function or field)

- **EC-1, `sutr_engine.RECORD_FIELDS`.** VP-C3 lists "M01 dq/GAP/HOLE" as parity outputs, but the record has only
  `gapBar` and `holeBar`. Proposal: PERSIST fields at E0 for `integInH` (`o.m01.integInH`), `integShareH`, and one
  packed dq code, for example `sum(dq[k] * 4**j for j, k in enumerate(DQ_SUBSYSTEMS))`, or one field per subsystem.
- **EC-2, README M25 note.** If the chip must show "price BLOCKED" on a last bar that is not an engine bar, M25
  (Phase C) has to read `ctx.series["dataOK"][last]` itself, because step_m01 never runs on that bar.
- **EC-3, `sutr_signal.gather_m24`, the field `AlertIn.dq = dict(bo.m01.dq)`.** If ARCH means the
  chip's volume state to be M10's wV-based `M10Out.volDq`, the merge belongs where AlertIn is built
  (`{**bo.m01.dq, "volume": bo.m10.volDq}`). As written, SUT-R reports M01's availability reading (RF-8).
- **EC-4, README.** List `sutr_foundation.py` as written (integrator; M01/M02). The stand-ins in
  `smoke_liquidity.py`, `smoke_lifecycle.py`, `smoke_ranking.py` and `smoke_signal.py` can now load the real provider
  (their `step_m01` stand-in returned `integInH = False` and no dq).
- **EC-5, README.** Record the BUILD_PLAN S17 / ARCH §11.3 conflict (RF-7) next to AI-S5 so that the S17 gate and
  SUT-R use the same event list.

## NotImplemented

- `Inputs.engineStart` (ARCH §16.6 rung 6, the fixed-date engine start, default none) raises NotImplementedError in
  `series_m01`. ARCH does not say whether the start gates only the engine block, or also restarts the ATR seeds and
  the warm-up counter. Both readings change dataOK, warm and every downstream ring, so no value is guessed.

## Verification run (2026-12-10)

- `tests/test_foundation.py`: 40 tests OK. Every other `tests/test_*.py` file still passes: types 42, engine
  scaffold 21, liquidity 65, lifecycle 50, ranking 46, signal 60.
- `tests/smoke_foundation.py` ran through `sutr_engine.run(upto="E0")` with the real provider and no stand-ins, on:
  - the first 2,000 bars of NQ 1h, ES 5m and BTC 1h;
  - S15, S16, S17, S22, S30, S32 and S37 to completion.

  Invariant violations: 0. Volume was never BLOCKED: DEGRADED on every engine bar of S15 and S16, and on 444 bars of
  S17. Only S37 (EURUSD, Auto costs) reports a `dqBlockedNow`, once.

## Verification (independent verifier, 2026-12-10)

The verifier wrote a second route from ARCH (§3.1 rows 01-02, §4.2 E0, §6.3, §11.1, §11.3, §13.1, §14 class 14,
R-22, R-25, R-30, R-38, R-47, R-53, R-60), MATH (F-01..F-07, F-22, F-56) and the BUILD_PLAN S3 card. It does not
follow the readings above. The second route has its own ta.tr and ta.rma (na skipped, SMA seed on the first n
non-na values), its own nine-digit half-even operator rounding (Decimal), and HOLE by explicit break-overlap
arithmetic over its own CME, FX and EQUITY calendar (zoneinfo DST). It does not use the trading-time clock adapted
from ref_s6. The forbidden paths appear only in disclaimer text (the `sutr_foundation.py` docstring and this file),
and nothing reads them. **No defect was found. `sutr_foundation.py` is unchanged.**

Checks (0 mismatches each):

1. The second route was compared on 10 data-lab sets: NQ 1h, 4h and 1D; ES 5m; GC 1h; CL 1h; YM 1h; EURUSD 1h;
   the first 12,000 bars of BTC 1h; and GOOG 1D typed as a stock. It covered the M02 series (tr, atr14, atr100,
   atr200, atrE, lvr, uBl, within 1e-12 relative), gapBar, holeBar, dataOK, warm, engine bars versus dataOK,
   integInH, integShareH and every `M02Out` field. The tv9 and raw GAP compares never differed on real data.
   HOLE bars by data set (ET):
   - NQ 1h: 5.
   - ES 5m: 1.
   - CL 1h: 7.
   - EURUSD 1h (FX): 2, at 2017-12-25 17:00 and 2018-01-01 17:00.
   - NQ 4h: 5.
   - NQ 1D: 3.
   - GOOG 1D (EQUITY): 77, the exchange holidays.

   The NQ 2025-11-30 18:00 HOLE is a gap in the data lab: Friday 11-28 is missing. The Thanksgiving halt on NQ 1h,
   from 13:00 to 18:00 ET, is 5 h raw minus a 1 h scheduled break, so 4.0 h net. It is correctly not a HOLE.
2. 60 seeded fuzz runs used:
   - na injections in O/H/L/C;
   - flat (A = 0) stretches;
   - random session gaps of 2-72 h, some 1 min off the hour, across DST months;
   - every template input;
   - NQ, ES, GC, BTC, EURUSD and CL on 5, 15, 60 and 240.

   They produced 513 GAP bars, 595 HOLE bars and 1,261 bars with dataOK false. The checks also covered the volume
   dq and the volatility dq.
3. All 56 scenarios in `apex/validation/stress/out/manifest.json` went through the second route. They include:
   - S02, the flatline;
   - S19, 12 bars: 0 engine bars and no crash;
   - S25, interleaved bars: 50 GAPs;
   - S28, GC: 9 HOLEs, each checked by hand as raw, scheduled and net hours (Good Friday: 73 h − 50 h = 23 h);
   - S39, weekly, and S40, daily.
4. Pine semantics:
   - na propagation: an na high or low gives an na TR, and RMA skips it. A compare with na is false.
   - Wilder seeds: bar 13, bar 99 and bar 199.
   - R-53 fallback.
   - F-03 A > 0 and Ā > 0 guard under tv9.
   - Previous-bar edges: GAP reads C[1] and A[1]; HOLE reads time_close[1].
   - The integrity window is (t − H, t] with denominator H.
   - warm switches between 512 and 513.

   pine_round, tau modulo, tick rounding and `[1]` + lookahead_on HTF reads are not used by M01 or M02. There is no
   call into a later module. Order is deterministic: no clock, no randomness, no set iteration.
5. Interface:
   - The README signatures of `series_m02`, `step_m02`, `series_m01`, `init_m01` and `step_m01` match, with the
     right arguments and return types.
   - Every `M01Out` and `M02Out` field is filled with the `sutr_types` units and codes.
   - These consumers read only those fields: `sutr_signal` (with the dq suffix in alert messages), `sutr_forecast`
     (qData), `sutr_ranking`, `sutr_liquidity`, `sutr_structure`, `sutr_risk`, `sutr_calibration`,
     `sutr_volatility` (imports `volume_dq`) and `sutr_lifecycle` (`holeBar`, `atr14[1]`). So do the test
     stand-ins.
   - `sutr_sessions.template_of` uses the same R-30 map and input override.
6. Tests and smoke:
   - Added `TestVerification` (4 tests) to `tests/test_foundation.py`. It covers a seeded fuzz run against the second
     route, FX real HOLEs, CME 4h and 1D real HOLEs, and EQUITY daily HOLEs by overlap. The file now has 44 tests,
     all OK.
   - Every SUT-R unit test file passes: calibration 25, engine scaffold 21, foundation 44, lifecycle 50,
     liquidity 65, ranking 46, signal 60, structure 40, forecast 17, htf 25, risk 20, sessions 47,
     volatility 53, types 42.
   - `smoke_foundation.py`: 0 invariant violations.

Residuals. None is a defect against ARCH's text. Each is a reading or a change request for the Phase 6 report.

- **V-1 (RF-8, volume dq; low parity risk).** There are two differences from a Pine-literal reading:
  - Before bar 49, the Σ₅₀ nz(volume) = 0 test sums the bars that exist. Pine's `math.sum(x, 50)` is na until bar
    49, and a compare with na is false.
  - "Unavailable outranks warm-up" gives DEGRADED where F-22 / R-34 (wV = 0, INSUFFICIENT until bar 99) would give
    WARMING.

  Both change only the volume dq label (DEGRADED or WARMING), only on engine bars 13-98 of a run whose volume is
  all zero or na (S15, S16). That label reaches the M24 alert message dq suffix, which VALIDATION_PLAN §1.2 compares.
  It was not changed: X-VOLINV's literal text supports the reading, and `sutr_volatility.vol_dq` imports
  `volume_dq`. Settle it together with EC-3.
- **V-2 (RF-3).** The integrity ring also counts flags on bars where dataOK is false: bars 0-12, and bars with an na
  input or A = 0. A Pine ring updated only at E0 would leave those out. ref_s11 qData counts them, as SUT-R does.
  Only a GAP or HOLE on such a bar can change integInH, integShareH, qData or N3. EC-1 (record fields) stands.
- **V-3 (F-56).** Literally, F-56 makes a na or 0 pointvalue INCOMPLETE. The crypto Auto preset is always ESTIMATED,
  as in ref_s13 and `sutr_risk`. No harness symbol has pointvalue 0.
- **V-4 (R-60 consequence, archIssue).** On daily and weekly charts under EQUITY or CME, every exchange holiday is a
  HOLE: 77 on GOOG 1D, 3 on NQ 1D. Each one makes the next H bars integInH (N3, qData lower). Both systems agree.
- **V-5 (engine change request: `sutr_engine.build_context`, `ct = a["time"] + tf_ms`).** When the candles carry no
  closeTime, the close falls back to time + tf. On a monthly chart tf = 2,628,003 s, so a 31-day month leaves a
  gap of about 14 h. With no template, or CRYPTO, that gap would be a HOLE. Proposal: require closeTime for M and W
  charts, or derive it from the next calendar boundary. The data lab has no monthly set, so no result changes
  today.
- **V-6 (carried over).** RF-7 (the S17 chip conflict, EC-5), RF-10 (the first-bar BLOCKED reading), RF-13
  (`engineStart` NotImplementedError) and EC-1 to EC-5 stay open.
