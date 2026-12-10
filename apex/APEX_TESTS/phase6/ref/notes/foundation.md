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
