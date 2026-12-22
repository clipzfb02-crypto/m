# SUT-R: rulings follow-ups and Phase 6 completeness (2026-12-11)

This note records the work done for the integration rulings (ARCH §20.2 R-70…R-92, VALIDATION_PLAN DEV-51) and the
completeness review of SUT-R for Phase 6. The file:function list is `rulings.md` (F-1 … F-22).

It is preparation only. No pre-registered statistic (P6-M1, M2, M3, P1, F1, B1, R1, S1, VP-D) was computed or looked
at. The runs below report operation counts, invariant counters, audits, run-to-completion and runtime.

Independence: nothing was read from `APEX_ULTIMATE.pine`, its snapshots, `dol_engine.pine` or a Pine harness output.
Where ARCH was silent, the reading below comes from ARCH and the Phase 5 Python references.

## 1. Follow-ups F-1 … F-22

| # | Ruling | Status | What changed (file: function) | Tests |
|---|---|---|---|---|
| F-1 | R-70 | check: complies | none (`sutr_lifecycle` judges creation-bar pairs at insertion prices; `mergePairsLater` reports) | existing |
| F-2 | R-71 | check: complies | none (`sutr_liquidity._incumbents` reads `es.m17` as of t − 1) | existing |
| F-3 | R-72 | done | `tv9` is the default of `m06_compare`, `m09_compare`, `m10_compare`, `m17_compare`, `m17_ds_count` (`tv9_fix`), `m20_compare`, `m21_compare`, `m22_compare`; `raw` stays as an option. M21's gate clauses and drift test are re-derived in tv9 inside `sutr_calibration` (`_c9`, `evaluate_gate`, `clause_g`, `drift_step`). `ta.percentrank` and the Hys-B thresholds stay raw (built-ins). | `test_calibration` (tv9 default and raw case), `test_sutr_volatility` S02 cross-check (reference percentrank held raw), the tv9 tests of every module |
| F-4 | R-72, DEV-51 | SUT-R side done | parity checker (not SUT-R) owns the attribution. New: `sutr_engine.RAW_COMPARE` (every comparison key set to `raw`, for the class (c) re-run) and two new keys, `m01_compare` (`sutr_foundation.m01_compare`: GAP and A > 0) and `m13_compare` (`sutr_htf.m13_compare`: the HTF FVG operators and ref_s5's HTF pivot / structure machines), both default tv9 | `test_foundation.test_m01_compare_switch`, `test_sutr_htf.test_m13_compare_switch`, `test_engine_plain.test_raw_compare_scenario` |
| F-5 | R-73 | done | `RECORD_FIELDS` `vState` = `sutr_types.vstate_code` (−1 WARMUP … 2 EXPANDED, default −1); `tools/start_point_check.py` reads the exported codes | `test_types`, `tools/tests/test_start_point_check.py`, `smoke_sutr_volatility` |
| F-6 | R-75 | done | Manual inputs default to 0.0 (`sutr_types.Inputs`); `sutr_foundation.manual_cost_zero(type, manual)` (c = 0 test: spread, slippage and cash fee on futures; spread, slippage and percent fee elsewhere); `cost_state` and `sutr_risk.cost_params` share it; INCOMPLETE note "Manual c = 0: enter costs (R-75)"; percent fee in bp per side | `test_foundation.test_dq_costs` (ES cash fee 0 → BLOCKED, 2.5 → OK; BTC cash fee only → BLOCKED; BTC 1 bp → OK), `test_cost_state_vs_ref_s13` (ref_s13 predates R-75: compared with a 1-tick spread entered), `test_sutr_risk` |
| F-7 | R-76 | done | `sutr_sessions.break_offsets` (public; tc = `ctx.closeTime`); `series_m12` places each session finalisation on the first engine bar with `closeTime` ≥ E (moves counted in `m12_finMoved`); `sutr_risk._bind` / `breaks_for_plan` count breaks from `closeTime`; `step_m14` windows from `closeTime` | `test_sutr_risk.test_r76_breaks_from_time_close`, `test_sutr_sessions.test_r76_finalisation_by_feed_close` |
| F-8 | R-78 | done | `sutr_foundation.after_start` and Phase A series `afterStart`; `sutr_engine` runs Phase B only where `confirmed and dataOK and afterStart`; the session trackers do not read it (R-154). Phase A seeds and warm-up counters run from bar 0. The former `NotImplementedError` is gone. | `test_foundation.test_engine_start_gates_phase_b_only`, sweep "engineStart" |
| F-9 | R-79 | done | `sutr_structure._skip_window` (max high / min low since the last engine bar, na skipped, at most 500 bars back) feeds the running FIX extremes of `_swing`; counted in `fixWindowBars` | `test_structure.test_r79_fix_span_takes_the_skipped_bar_window` |
| F-10 | R-79 | check: complies | none (`zone_arrival` / `arrival_ok` use the bar's own high and low and ATR14[1]) | existing |
| F-11 | R-82 | done | `sutr_htf.trading_age` (trading time via the S6 break calendar; calendar time with no template or CRYPTO); `series_m13` stale iff age > 2·tf; diagnostic column `m13_ageCal{k}` | `test_sutr_htf.TestTradingAge` (CME Monday D row: 88 h calendar, 39 h trading; NQ D row stale flag) |
| F-12 | R-83 | done | `sutr_sessions.ltf_minutes(tf, sessions, or15)`: grid 15 (OR15 on) / 30 (a :30 boundary) / 60, gcd with the chart TF; the first 3 breaks listed, `brkN` counts all | `test_sutr_sessions.test_r83_ltf_grid` |
| F-13 | R-84 | done | `sutr_ranking.fresh`: tdIdx(confT − 1 ms) ≥ tdIdx − 1; AI-M5 and AI-K19 docstrings | `test_ranking.test_rc_fresh_roll_instant`, `test_sutr_sessions` (test_instant_at_roll comment) |
| F-14 | R-85 | done | `M14OutX` gains `evTierB`, `evTierBEntry2`, `evARestEntry2`, `n4Name`, `n4Tier`, `n4Min`, `n4E`; POOR half-open; class-13 window max(30 min, chart TF); `sutr_risk` rung 7 reads `evTierB` (fallback derivation counted in `bWinDerived`); MARGINAL reason = first rung-5 item | `test_sutr_sessions.test_r85_tier_b_flag_and_n4`, `TestThreeEvents.test_ahead_a30` (expectations per R-85), `test_sutr_risk.test_r85_ev_tier_b_export` |
| F-15 | R-86 | check: complies | none (N6 fails while `shockValid` is false, passes with no shock on record) | existing |
| F-16 | R-88 | done | `sutr_risk.f_crrP(ctx, es, bar, bo, side, S, D)` (D required; D na gives na); `sutr_signal._placebo` passes S = b·A and D = a·A (`SigCfg.placeboCrrP(side, S, D)`); README signature row | `test_sutr_risk.test_f_crrP_uses_caller_D`, EX-09 test with D, `test_signal` placebo tests, the smokes |
| F-17 | R-88 | check: complies | none (`pick_stop`: candidates {4, 5, 6, 11}, point kinds, b ∈ [0.5, 8], ties by key) | existing |
| F-18 | R-90 | done | `sutr_visual.reason_text`: N4 "event: FOMC +38 min (A)" from `M14OutX.n4Name/n4Min`; N11 "target not yet approaching (4.2 ATR; needs ≤ 3.4)" from M17's d and `M17OutX.approachD` (`sutr_ranking.approach_distance`: the d where pPrior = 0.5, MATH AI-16) | `test_sutr_visual.test_reason_texts_n4_n11_numbers`, `test_ranking.test_r90_approach_distance` |
| F-19 | R-91 | done | `sutr_debug` `xEvt_aggFlags` strict on code 13 | `test_sutr_debug` |
| F-20 | R-74 | done | `sutr_signal.n0_text(bar_index, slotWarmMin)`: "warming up i/513" while bar_index < 513, else "volatility slots k/5 sessions"; `sutr_visual` N0 uses it | `test_signal.TestN0Text` |
| F-21 | R-73, R-74 | check: complies | none (six subsystems in order; `dqCode` base 4; volume WARMING before bar 99, never BLOCKED; class 14 BLOCKED-now-not-previous, all OK before the first engine bar) | existing `test_foundation` dq tests |
| F-22 | R-89 | done | `tests/run_plain.py`: op `m21DriftOnBars` (latch-ON bars) | run_plain |

Completeness fixes (§3), not on the rulings list: the level-learner input (`sutr_calibration.learner_on`, AC-20;
`tests/test_engine_plain.py` TestLevelLearner), record field 114 `atr200` (R-67 units), `run_plain.py` peak memory
(`maxRssMB`), and `SUTR_VERSION` 1.1-rulings.

## 2. Readings recorded (ARCH silent; each from ARCH, never from Pine output)

- **RV-16, AC-8 (R-72).** `ta.percentrank` and the Hys-B thresholds compare raw (built-ins; ref_s9's "tv9" also
  rounded the percentrank operands, which R-72 supersedes). M21's gate is re-derived in tv9 locally (`_c9`), because
  ref_s12's helpers compare raw (R-40 D11, superseded by R-72).
- **AI-E5 (R-85, R-90).** N4's window is the earliest-starting tier-A window overlapping [time, time_close + tf)
  (ties: higher tier, then list order). The event list carries no name, so `n4Name` = "FOMC" for A-FOMC and the New
  York clock time ("08:30 ET") for plain tier A. `n4Min` = (time_close − e) in whole minutes toward zero, positive
  after the release.
- **`M17OutX.approachD` (R-90).** It (the d at which pPrior = 0.5) is computed only on the bars where N11 can be shown
  (a lead side whose target is not approaching); NaN when no d in [0.25, 6] reaches 0.5, 6.0 when every d does.
- **AI-M4 (R-76).** Straddle detection inside ref_s6's session levels stays at time + tf. Offline data carry no
  closeTime, so time_close = time + tf on every SUT-R run. Where a feed close is earlier, it ends at a halt or the
  equity close, and on charts up to 4h no session end lies between the two.
- **AI-M1 (R-76, R-79).** `m12_finMoved` counts session finalisations that moved because the feed's close preceded
  time + tf (0 on all offline data).
- **AI-H3 (R-82).** `m13_ageCal{k}` keeps the calendar age as a diagnostic column next to the trading age. Holidays
  stay unpredicted (R-60), so the bar after a full-day closure can read stale.
- **RS-2 (R-79).** A CHoCH reset of the FIX span starts from the reset bar's own high and low, not R-56's window:
  the window belongs to the running extremes, and the reset starts a new span at that bar.
- **RF-13 (R-78).** `afterStart` is a Phase A series; Phase B, the live section and the engine-bar record follow it.
- **AR-3 (R-85).** Without `evTierB` (unit fixtures only) M22 falls back to the former derivation and counts it in
  `bWinDerived` (0 on every PLAIN run).
- **R-72 scope.** `RAW_COMPARE` holds every SUT-R comparison key. Modules without a key (M02, M04, M05, M07, M08,
  M12, M14, M18, M23, M24, M25; M26's oracles) compare raw in both modes; see §4 item 1.
- **R-67 units.** `atr200` joins the record (row 114). ATR14 (row 29) and atrE (row 64) were already exported.
- **AC-20 level learner (V-LEARN).** ARCH §17.5 group 11 lists Auto / On / Off; §10.3 defines only Auto ("ON for
  every cell at launch"; a VALIDATED cell is ON only after the drift audit fires). Reading: Auto and On show the OE50
  shift (no VALIDATED cell exists in v1, so they coincide). Off sets the displayed shift to 0, so p_disp =
  clamp(p_prior, 0.01, 0.99), and the K3 / K4 gate grades that number. The bucket sums, the PAV shifts (record
  oeShift) and the drift audit keep running as Debug readouts. Only the K3 / K4 readouts can move (X-LEARN).
- **M01 / M13 compare keys (R-72, F-3 extended).** `m01_compare` (S3 data_ok, gap_bar) and `m13_compare` (every M13
  operator: the HTF FVG tuple and ref_s5's HTF pivot and structure machines) join `RAW_COMPARE`. They default to tv9, and "raw" is the PineTS diagnostic. On tick-grid prices the
  two modes agree except on operands within 5e-10. The fixtures construct such a case for M01: ATR14 < 5e-10 on a
  flat stretch.

## 3. Phase 6 completeness review

### 3.1 NotImplementedError

None is left on a default-input path. The remaining raises, each outside the default inputs and outside the Phase 6
runs (VALIDATION_PLAN §4.1 variants, the data-lab files):

| Where | Trigger | Default | In a Phase 6 run? |
|---|---|---|---|
| `sutr_engine` M11, M15, M19 providers | Auction context ON; the excluded modules' read APIs | OFF / not read | no (auction OFF in every variant) |
| `sutr_htf.series_m13` | Reference symbol ON (R8, INT-03) | OFF | no |
| `sutr_sessions` q_ref | Reference symbol ON | OFF | no |
| `sutr_sessions` custom session | Custom session ON | OFF | no |
| `sutr_sessions` OR15/OR30 (SRC_OR) | Liquidity source OR ON | OFF | no |
| `sutr_liquidity` OB / breakers, NDOG / NWOG | sources OB, breakers, opening gaps ON | OFF | no |
| `sutr_sessions` session H/L on 7 h-1 D charts | intraday chart TF > 420 min | — | no (charts 1m-4h, D) |
| seconds charts (`sutr_sessions`, `sutr_volatility`, `sutr_risk`) | chart TF < 1 min | — | no |
| `sutr_ranking` VALIDATED prior cell | an exported curve (ARCH §8.2 export protocol) | ARCH cell / NONE | no |
| `sutr_calibration`, `sutr_structure`, `sutr_visual`, `sutr_liquidity`, `sutr_ranking` interface guards | a provider or fixture missing an export | — | no (PLAIN runs have every export) |

### 3.2 Input combinations (sweep)

The Phase 6 inputs were each run alone (and FAST with the prior switch) on NQ 1h (last 1,800 bars), ES 5m (last
1,800) and BTC 1h (last 1,500): BALANCED and FAST; the ARCH prior cell and `m17_prior_cell = "none"`; the four styles,
Custom without auto-fit; Horizon 5 and 10 (Custom), 20, 120, and 5 outside Custom; Range needed Full; Display
Detailed and Debug; Look Classic; V-MAXOBJ's Debug + Classic; V-ALERTS (all 16 classes) with the provisional sweep on
an unconfirmed last bar; the provisional sweep on confirmed bars; level learner Off and On; Hys-A; W_cal 5,000;
V-COST, V-COST0, V-STRESS, LOW; Fixed contracts; Blue / Red; V-EVENTS (a constructed list, 200 lines); the random
baseline; the sister-swept shift; an engine start date; the CME template; thin multiplier 2.0. 36 combinations per
file, 108 runs.

Result: all 108 runs completed with every M26 invariant counter 0 and a clean end-of-run audit, 53 plots on
every run; no input raised. Engine bars 1,787 / 1,787 / 1,487 (V-ALERTS with the live last bar 1,786 / 1,786 /
1,486; the engine start date at the window's third 1,200 / 1,200 / 1,000: R-78 gates Phase B only). Non-marker
drawing objects at the end: default 7 / 7 / 8; Detailed and Debug 9 / 9 / 16 (the Detailed top-3 extras); Classic 12;
V-MAXOBJ 12 / 12 / 14; V-H120 6 / 6 / 7; Swing on ES 5m 6. Wall time 2.8-12.3 ms per bar under load (four or more
processes on the shared 4-CPU machine).

The sweep ran on the code before `atr200`, the M01 / M13 compare switches and the level learner (113 record fields).
After them, the default, level learner Off and On combinations were re-run on the three windows: all OK, 114 record
fields, invariants 0, audit clean.

Inputs that run but that no module reads, each correct for v1:
- **`sisterSwept`** (group 11 "sister-swept shift"): RESEARCH, not built in v1 (ARCH §21, §22.2; E11 R10). The
  input is inert in SUT-R; SUT-P must also leave it inert (or not have it).
- **`randomBaseline`** ("random-level baseline", OPTIONAL-OFF, Debug; ARCH §13 Debug list, §18): ARCH gives no
  algorithm and no output of the parity contract reads it. Not modelled; no Phase 6 variant turns it on.

Fixed in this pass: **`levelLearner`** was not read before (the V-LEARN variant would have been a no-op in SUT-R).
It is now (sutr_calibration AC-20): Off freezes p_disp at clamp(p_prior, 0.01, 0.99). On 1,500 NQ 1h bars, where
the Auto shift is non-zero on 791 bars, Off moves only pDispUp / pDispDn and the K3 / K4 readouts calS, calV and
calDeff. Targets, DS, distances, markers, states, reasons, alerts and drawings stay bit-identical (X-LEARN;
`tests/test_engine_plain.py` TestLevelLearner).

### 3.3 Outputs of the parity contract (VALIDATION_PLAN §1.2-§1.3)

- **Plots and probe fields:** the 18 data-window plots and the 35 `_p …` probe fields are produced on every bar of
  every run (53 plots; 114 record fields with `atr200`).
- **Alerts:** the bundled `alert()` and one `alertcondition` per class, with (class, side, key) and the message.
- **Drawings:** markers, outcome tags, target lines, path and cone points, the Classic zone and the Detailed top-3
  extras. Not produced (outside the §1.2 drawing set, so not a parity gap): the Detailed layers other than the top-3
  extras (ghosts, outcome traces, session and HTF level lines, FVG / OB / iFVG boxes, structure labels, volume
  context, Debug candidate lines) and the contents of the four tables. `Inputs` has no field for the Detailed layer
  toggles, so V-MAXOBJ's "every Detailed layer ON" is not expressible in SUT-R; its object-count assertions read
  SUT-P only.
- **R-67 start-point export (P6-S1, VP-R3, AC-5):** produced (record rows 115-133, ARCH §20.2 R-93); see §4 item 2.
- **R-94 native export (DEV-53 ring class, ETA50 verdict):** produced (record rows 134-137: `etaStarUp`, `etaStarDn`,
  `eta50Up`, `eta50Dn`; the engine-bar flag is row 54 `engine`); see §4 item 8.

### 3.4 Tests per module

Every provider file of the README module map has its own unit tests and a smoke (`--plain` and stand-in modes); the
engine has `test_engine_scaffold`, `test_engine_plain`, `test_engine_verify`; `tools/start_point_check.py` has its
own tests. `apex_ref.py` is covered by `test_engine_scaffold`; `run_stress_sutr.py` by the stress run.

### 3.5 Probe-field mapping (AI-R2, AI-R6)

R-73 fixed the numbering (vState, dq states, `dqCode`, `newMask`, `gateBits`, M03 reason bits) and SUT-R exports it.
The titles stay provisional (`_p …`): `contracts/apex.json` and `probes/apex_probe.pine` do not exist yet (S20 fixes
them, R-51). The key triple is exported unpacked (`_p up key0` = keyTk, `_p up kind`, `_p up formT`); VALIDATION_PLAN
§1.3's "key0 hash" is still undefined in ARCH, so the probe must export the same triple. Status: open until S20.

### 3.6 Runtime and memory

Measured on 2026-12-11 (`tests/run_plain.py`, BALANCED, ARCH prior, PLAIN). The machine is a shared 4-CPU,
15 GB box; the stress suite and other agents' jobs ran at the same time, so the times are upper bounds.

| Run | Bars (engine) | ms per bar | Peak RSS | Invariants, audit | Repeat |
|---|---|---|---|---|---|
| NQ 1h full (`--data NQ_1h --twice`) | 6,271 (6,258) | 6.75 | 181.6 MB (two runs) | 0; clean | identical digest |
| ES 5m full (`--data ES_5m --twice`) | 16,786 (16,773) | 5.39 | 273.0 MB (two runs) | 0; clean | identical digest |
| BTC 1h last 40,000 (`--data BTC_1h --last 40000`) | 40,000 (39,987) | 11.32 (5-6 processes) | 338.4 MB (one run) | 0; clean | — |

The integration runs at lower load gave 2.8-3.7 ms per bar on every file (README "Integration status"). Per-bar time
does not grow with history length: NQ 5m 25,000 bars ran at 2.90 ms and ES 5m 16,786 at 2.92. Memory grows linearly.
The records are Python lists of 114 fields, about 5.7 KB per bar above a base of about 110 MB (BTC 40k: (338 −
110) / 40,000).

Stress suite (`run_stress_sutr.py --tag apex_py`, three parallel `--only` parts): 56 / 56 scenarios completed, with
the invariant-hits plot 0 on every bar of the full runs (136,888 bars), the 51 prefix runs and the 64 realtime ticks
plus 3 post-confirmation bars. The 14 `--plain` smokes exit 0.

Estimates for the Phase 6 histories, one process per run (3 ms per bar unloaded, 11 ms per bar loaded):

| History (VALIDATION_PLAN D3, D4) | Bars | Time | Peak RSS |
|---|---|---|---|
| NQL 1h (2022-12-26 → 2025-12-12) | 17,488 | 1-3 min | ≈ 0.2 GB |
| NQL 15m | 69,920 | 3.5-13 min | ≈ 0.5 GB |
| NQL 5m | 209,752 | 10-38 min | ≈ 1.3 GB |
| NQL all three | 297,160 | 15-55 min | — |
| BTC 1h from 2017-01-01 (to 2026-11-29) | 86,469 | 4-16 min | ≈ 0.6 GB |
| BTC 5m from 2017-01-01 | 1,037,604 | 52 min-3.2 h | ≈ 6.0 GB |
| BTC 5m, `--twice` | 2 × 1,037,604 | 1.7-6.4 h | ≈ 12 GB (too close to 15 GB) |

The outage windows are not yet excluded from these BTC counts, which overstates them slightly. The R-65 / P6-S1
start-offset re-runs (offsets 0 / 5,000 / 20,000 / 5,003) multiply each figure by up to 4. The memory is the binding
constraint, not the time: a BTC 5m run fits one at a time, but not two in parallel or `--twice` in one process.
Before the BTC 5m runs, either compute the determinism digest from two separate processes, or add a streaming record
writer, so the records do not stay in memory (§4 item 5). The streaming writer and `--digest-only` now exist (2026-12-11, §4 item 5).
Measured with them, BTC 5m from 2017-01-01 (one run, nice 10, Phase 5's PineTS jobs running at the same time) took
4.71 ms per bar (83 min) and peaked at 2,954 MB RSS instead of ≈ 6 GB, so the BTC 5m rows above are now ≈ 3 GB per
process (two in parallel ≈ 6 GB).

`NQL_1m.csv.gz` holds exactly 1,048,575 bars plus a header (2^20 lines). That is the usual export row cap, so the file
starts at 2022-12-26 23:00 UTC. This matches D3's "2022-12 → 2025-12", so it is not a gap in what Phase 6 needs. It
does mean the "NQL 2022-2025" history covers 2023-2025.

## 4. Open items (precise)

1. **R-72 coverage. Done (2026-12-11, R-72 round 2, groups A, B, C).** Every module with a float operator now has a
   comparison key (`"tv9"` default, `"raw"` the PineTS diagnostic): 21 keys for M01-M10, M13, M17 (`m17_compare`,
   `m17_ds_count`), M18 and M20-M26. M12 and M14 have no float operator site; M16 compares states and integer ages only; M11, M15 and M19 are
   excluded (README "Scope").
   `sutr_engine.R72_KEYS` maps each key to its module and `RAW_COMPARE` is built from it, so the class (c) re-run
   now flips every switched module. Tests: `tests/test_engine_plain.py` `TestRawCompareRegistry` (the registry equals
   the keys the sources read; an invalid value of each key stops a plain run naming the key) and
   `TestRawComparePreRound2` (`SUTR_LONG=1`: RAW_COMPARE reproduces the pre-round-2 digests of the 114 pre-existing
   record fields on NQ 1h and ES 5m). The sites, the sites left raw, the proofs and the traces are in
   `notes/r72_coverage.md`. On the four data-lab sets the tv9 default changed no record field. In the stress suite it
   changed one scenario: S02, where ATR14 decays to 6.8e-12 and the F-11b guard A'' <= 0 rounds. Synthetic near ties
   planted 3e-10 from a boundary also change fields (traced there). Still open (change requests to
   files the round-2 roles could not edit; **all applied by the critic round 2, 2026-12-11**, see below):
   - `sutr_volatility.vol_dq` calls `sutr_foundation.volume_dq` without `m10_compare`;
   - `sutr_risk.cost_params` calls `manual_cost_zero` without `m22_compare`.

   Both tests therefore stayed `tv9` under `RAW_COMPARE`; neither reaches a record field on the data-lab sets.
   **Independent verification (2026-12-11, `notes/r72_coverage.md` last section).** `RAW_COMPARE` reproduces
   ecef1cd's digests bit for bit on the four sets. One defect was fixed: `sutr_engine._reach` (plots 9-10) bucketed
   with tv9 in both modes and now reads `m25_compare` (test `TestReachBucketCompare`). Dynamically, the two calls
   above are the only helper calls that stay tv9 under `RAW_COMPARE`. The verification adds these change requests:
   - `sutr_risk.pick_stop`: the stop band on b = d/A is raw; M23's N12 band is converted;
   - `sutr_forecast.step_m20`: `As > 0` at the anchor bar is raw; the AF-8 docstring is stale;
   - `sutr_volatility.vol_dq`: `not wv > 0.0` is raw.

   **Applied (critic round 2, 2026-12-11).** `vol_dq(..., mode)` passes `m10_compare` to `volume_dq` and tests
   `wV > 0` with it; `cost_params` passes `m22_compare` to `manual_cost_zero`; `pick_stop(..., mode)` tests `A > 0`,
   `b > 0` and the band `b < 0.5 / b >= 0.5 / b <= 8` with `m22_compare` (the nearest-first sort is not an operator);
   `step_m20` tests `A_t > 0` and `A_s > 0` with `m20_compare` (`_pos`; AF-8 rewritten). Tests:
   `test_sutr_volatility.TestR72VolDq`, `test_sutr_risk.TestR72NearTies`, `test_sutr_forecast.TestR72AtrGuards`
   (near ties that only the nine-digit rounding decides). Per-field digests of single runs before (HEAD ec6d1a1, git
   worktree) and after, default and `RAW_COMPARE`, on NQ 1h, ES 5m, BTC 1h (last 10,000) and GC 1h vendor: no
   pre-existing record field, plot, alert or drawing changed, invariants 0. `crr_prime`'s `A > 0` guard stays raw
   (it agrees on engine bars: M01's `dataOK` requires round9(A) > 0, r72_coverage.md).
   Reading R-L24 (README "Open items") records a possible class (d) case: "farthest" and "strictly nearer" compare abs(P − C)
   in price, not divided by A_t or atrE.
2. **R-67 native export (P6-S1, VP-R3, AC-5). Done (2026-12-11, ARCH §20.2 R-93).** Record rows 115-133 export, per
   side, the selection inputs (displayed target, nearest in-band live candidate, 2-bar challenger, each with key, wS,
   kind, state and price), the near sets (cap `R67_NEAR_K` = 40) and the R-53 decision records of M04 (cap
   `R67_DEC_M` = 16), with ATR14, ATR200 and atrE already in rows 29, 64 and 114. R-93 defined the near set and
   wT0 / wT1. ECR-1's later start (`skip`) is in `sutr_engine`. `tools/start_point_check.attribute_targets` now
   implements R-67 / R-68 (DEV-50 as corrected by DEV-52), tested on synthetic record pairs only. Still open (README
   "Open after the integration"):
   - ~~the same-print window `winEnd` of STF / HTF pivots and HTF FVGs is still formT + tfSec, not wT1~~ **Done
     (critic round 2):** `winEnd` = wT1 for STF / HTF pivots and HTF FVGs (R-93: "a time x lies in the window when
     wT0 <= x < wT1 (R-11's same print)"); formT + tfSec stays only as the fallback without M13 series. Tests:
     `test_r67_export` (`test_htf_fvg_window`, `test_pivot_wT1_is_the_next_row_bar_open`,
     `test_same_print_window_is_wT0_wT1`: a print at tm(9), after formT + tfSec = tm(8) and before wT1 = tm(12), is
     the same print; it was an EQ before). Digests: no field changed on the four data-lab sets (the windows differ
     only where a row bar is not tfSec long, e.g. a closure). SUT-P must read the same window (change request to
     Phase 5, §4 item 9);
   - `sutr_htf.series_m13` has no native `history` argument, so the engine runs M13 on the full candles and cuts them (`m13_later_start`).
3. **Detailed-layer inputs** (V-MAXOBJ): not modelled (display only, outside the parity drawing set).
4. **Probe titles** (AI-R6): provisional until `contracts/apex.json` exists (S20).
5. **Long runs and memory (§3.6). Done (2026-12-11, R-72 group C).** `tests/run_plain.py` has a streaming record
   writer: `StreamEngine` keeps each record field in a `StreamField` that pickles every 4,096 values to its own
   file, so the record never stays in memory. `digest_stream` hashes the chunks in order and gives exactly
   `digest()`'s bytes.
   - `--digest-only` streams into a temporary directory and deletes it after the digest.
   - `--stream-dir DIR` keeps the files with a `manifest.json`; `read_stream(DIR)` reads them back.
   - `--since YYYY-MM-DD` cuts the file at a UTC date.
   - Under `--twice`, the first run is released before the second.

   The streamed digest equals the in-memory digest bit for bit on NQ 1h full (`ff225fd9031a8382…`; peak RSS 145.6 MB streamed vs 155.7 MB in memory) and ES 5m full (`40de270cea549d32…`; 167.9 vs 206.8 MB). `tests/test_engine_plain.py` `TestStreaming` covers the same on 300 bars with a 37-bar chunk.

   **BTC 5m from 2017-01-01 with `--digest-only`** (1,037,604 bars, one run, nice 10, RSS watchdog at 4 GB): completed
   on 2026-12-11 with invariants 0 and a clean audit. It took 4,885 s of engine time (4.71 ms per bar; 83 min wall
   time with the load and the digest). The peak RSS (ru_maxrss) was 2,954 MB, a transient while the file was loaded
   and the Phase A series built. While streaming, RSS rose slowly from 1.58 GB to 1.95 GB. The digest was
   `42d11edad42a839c…`. This replaces the ≈ 6 GB in-memory estimate of §3.6. A BTC 5m determinism repeat is a second
   `--digest-only` run, or `--twice`, which releases run 1 before run 2. The details and the first, interrupted
   attempt are in `notes/r72_coverage.md`, group C, "Streaming records". The R-93 export of that run had 7 bars with
   more than `R67_DEC_M` = 16 decision records: fail-closed bars, which the overflow flag marks.
6. **Shared checkout.** A workflow sync commit by another process (553554a "dev-notes: sync research and workflow
   state") committed most of these edits mid-work, before tests ran; the follow-up commit carries the rest and the
   test fixes.
7. **Inert inputs.** `sisterSwept` (RESEARCH, not built in v1) and `randomBaseline` (OPTIONAL-OFF Debug layer, no
   algorithm in ARCH) are accepted by `Inputs` and read by no module. No Phase 6 variant turns them on.
8. **R-94 / DEV-53 native export and the checker's ring class. Done (critic round 2, 2026-12-11).**
   - SUT-R record rows 134-137 (record-only): `etaStarUp`, `etaStarDn` (EVENT: the engine bar's η* = logit(clamp(
     pPrior(T), 1e-6, 1 − 1e-6)), NaN off engine bars or with no target: the ring slot's candidate value) and
     `eta50Up`, `eta50Dn` (PERSIST: ETA50 in bars, 999 = "> 120", NaN with no target; ARCH §8.5 computes it on every
     engine bar, the display shows it in Detailed / Debug only). The engine-bar flag is row 54 `engine`. `meta.dsCount`
     is the run's DS count form (`m17_ds_count`, tv9_fix by default, raw under `RAW_COMPARE`); `sutr_dump` keeps it.
     Tests `tests/test_r94_export.py`: η* equals ref_s10_prior's formula at the bar's own d, lvr and cell; ETA50 equals
     the reference code; the reference brute force over the exported η* (tv9_fix) reproduces dsUp / dsDn on every warm
     engine bar of a 1,100-bar walk where the 500-bar window evicts; the checker's C1 and C2 hold on a SUT-R full run
     and an ECR-1 later run of a synthetic walk. Per-field digests (as in item 1): only the four new fields are new.
   - `tests/run_plain.py --dump PATH` writes one run as the checker's input (`write_dump`: records, meta with skip =
     the later start or 0, the run's own OHLC from the loaded window; .gz compresses). It only writes: comparing a
     full-run dump with a later-start dump of real data is P6-S1 / VP-R3 and is not done before Phase 6.
   - `tools/start_point_check.py` 2.1 (tools/README.md "Identity checks"): the ring class (Σ from R-67's P / U / S target
     verdicts at u >= 513; the hybrid ring; C1 per run with its own count form; C2 with lvr from OHLC from the run's
     first bar and the prior cell's static clause from `--prior-static`, `meta.priorStatic` or the exported
     `priorCell`; C3 = R-67's verdict on both target prices; C4 on the tail or `--ds-from`; attribution only when all
     four hold, each within 499 bars after a Σ slot), the ETA50 verdict, `unflatten_r93` for a numeric-plot probe and
     `--title-map`. Tests `tools/tests/test_start_point_ring.py` (synthetic pairs only). `--ring auto` (the default)
     falls back to W9's strict identity, with a note, when a run lacks η*; Phase 6 passes `--ring on`.
   - Not exported: first touch (ARCH §8.5: last bar only, Detailed / Debug geometry). DEV-53 judges it by the verdicts
     of both targets and both distances on the last bar, which the checker already reports; no field is compared.
9. **Change requests for other owners (critic round 2).**
   - **S20 probe writer (`probes/apex_probe.pine`, `contracts/apex.json`).** Export η*₊, η*₋, the engine-bar flag
     and ETA50 per side (R-94), titled `etaStarUp`, `etaStarDn`, `engine`, `eta50Up`, `eta50Dn` or mapped with
     `--title-map`; export the R-93 tuples flattened under tools/README.md "Probe export contract" (`r67TUp.kind`,
     `r67NearUp.<k>.price`, `r67Dec.<k>.rule`, with the count and overflow plots), since PineTS `plots` hold numbers
     only. Without them the checker cannot run R-67's P / U clauses or DEV-53's C1 / C2 on SUT-P.
   - **Phase 5 (`APEX_ULTIMATE.pine`, same print).** R-93 makes the same-print window [wT0, wT1) for STF / HTF pivots
     and HTF FVGs; SUT-R now reads it so (item 2). If SUT-P keeps formT + tfSec, the two differ where a row bar is not
     tfSec long (parity class (d) until fixed).
   - **VALIDATION_PLAN owner (frozen; an AI item, not an edit).** R-67's offset 20,000 cannot run on ES 5m (16,786
     bars in the data-lab file) or NQL 1h (17,488): the later run would hold no bars. At 5,000 and the prime 5,003
     the later run holds 11,786 / 11,783 (ES 5m) and 12,488 / 12,485 (NQL 1h) bars, above W_cal + H + 513 = 10,573
     (H = 60), so P6-S1's length precondition holds; but DEV-48's K4 identity needs 2·W_cal + H + 513 = 20,573 bars
     before the 1,000-bar tail, so it is NOT RUN there and the checker returns INCOMPLETE. BTC 1h (86,469 bars) runs
     every offset with K4. The plan should say which offsets bind on which data set.
   - **Parity owner (`check_apex.py`).** R-72 class (c) re-runs SUT-R with `sutr_engine.RAW_COMPARE` (now complete:
     no site stays tv9 under it).
10. **R-68 scope in SUT-R's record (ATR-unit float fields; S10 / S11 / S13 analogues).**
    - Compared in P6-S1 with the seed-law class: `dUp`, `dDn` ("Dist ▲ / ▼ ATR [L2]", X = abs(P − C)/ATR14; the
      checker's `dist` role). ETA50 (`eta50Up` / `eta50Dn`) is a function of d and takes its verdict (DEV-53).
    - S10 analogues, record-only, not in P6-S1's pass list: `etaStarUp` / `Dn`, `pPriorUp` / `Dn`, `pDispUp` / `Dn`,
      `reachUp` / `Dn` (functions of d; plots 9-10 are K4-gated), the approach test d <= 0.33·H^0.57.
    - S11 analogues, record-only: `q10H`, `q50H`, `q90H` and `emH` [ATR14 units: z = (C_t − C_s)/A_s]; the range
      prices C + q·A.
    - S13 analogues: `stopUp` / `stopDn` / `stop` are prices chosen with the band b = d/ATR14 in [0.5, 8]; `crrP` /
      `crrPUp` / `crrPDn` (CRR′ adds Σ N(k_j)·g_j with a = D/A and b = S/A, ATR14) and `cmrH`. They are not of R-68's
      X = N/U form with one unit; P6-S1 judges stop and CRR′ by R-65 / DEV-49 (LIVE + a marker window).
    - The units themselves: `atr14` (row 29), `atrE` (66), `atr100`, `lvr`, `atr200` (114).
11. **Still open in SUT-R.** `sutr_htf.series_m13` has no native `history` argument (the engine runs M13 on the full
    candles and cuts them, `m13_later_start`); the seed-law class reads only the units SUT-R exports (ATR14, ATR200,
    atrE), so an R-68 field with another unit would need its unit exported first.

## 5. G4: R-106 engine and contract alignment (2026-12-18, `SUTR_VERSION` 1.2-r106)

What changed is in README "R-106 output set". Readings and open items:

1. **Readings (ARCH / VALIDATION_PLAN, never Pine).**
   - Plot 1 is M17's R-19 hold side (`classicSide`); its target (`_p dol …`) is `classicTarget`, the T of that side
     (R-106 item 5). Checked against DEV-56 clause (iii) word by word: lead change after 2 consecutive engine bars in
     either mode (`sutr_ranking.CLASSIC_CHAL_BARS`), at once when nothing is shown or the shown side has no T, the shown
     side kept with no lead while its T exists. X-CHAL's N_CH (FAST 1, BALANCED 2, `sutr_types.CHALLENGER_BARS`; ARCH
     §8.3, MATH F-30b) is the separate within-side challenger (corrected by the G4 verifier: the earlier text named
     N_CH as the side hold; the code was right, `TestHoldVersusChallenger` now pins both rules). Equal priors (|pUp − pDn|
     <= 1e-6 with both T) give lead 0 (F-31), which keeps the shown side and resets the challenger.
   - R-111 is applied in the output layer only (plots 1-9, the `_p dol …` probes, `_p k4Half`): the engine still
     runs every module on a non-standard chart, so every other record field equals the standard-chart run apart from
     the legacy M23 `reasonCode` (it reads the chart type) and the alert layer.
   - dqCode's slots are read from M01's subsystem states and M09's vState; the costs state M01 still computes is not
     read. The feed slot is 0 (display only).
   - `k4HalfUp/Dn` take n_b and deff from M21's last gate evaluation (`k4_half` read API, AC-4) at the bucket b(d~)
     of the displayed target; na wherever Reach is na.
   - The M20 fields of R-106 item 8 already existed in `sutr_forecast` (M20OutX); only the record exports are new.
2. **Unit-test assertions that the R-106 spec made obsolete, in files G4 may not edit** (the owner applies the fix;
   G4 weakened nothing):
   - `tests/test_engine_plain.py::test_every_record_field_and_plot` asserts 18 non-probe plots and
     `list(plots) == [f.title for f in RECORD_FIELDS if f.plot]`. Fix: 14 non-probe plots equal to
     `[f.title for f in sutr_engine.plot_fields(RECORD_FIELDS)]` (the DW14 order first).
   - `tests/test_engine_scaffold.py::test_plot_titles_are_arch_13_6` lists the 18 pre-R-106 titles. Fix: the 14
     titles of README "R-106 output set" (rows 1-14), in that order.
   - `tests/test_r67_export.py::test_fields_declared_record_only` asserts `len(RECORD_FIELDS) == 114 +
     len(R67_NAMES) + 4` (137). Fix: + 31 for the G4 fields (168), or assert the R-67 block by name.
   - `tests/test_r94_export.py::test_declaration` takes the last four record names as the η / ETA50 fields. Fix:
     look them up by name (`etaStarUp`, `etaStarDn`, `eta50Up`, `eta50Dn`).
   - `tests/test_calibration.py::test_nq_1h_with_window_eviction` passes `{"wCal": 5000}` at the default H = 60; under
     R-113 Custom that is W_cal = max(5,000, 6,000) = 6,000 and the 6,271-bar file no longer evicts. Fix: add
     `"horizon": "20"` (W_cal stays 5,000) or use a longer file.
   - `tests/test_sutr_visual.py::test_markers_sit_on_their_emission_bars` (G5's file) reads the plot
     `APEX marker event −1/0/+1 [L4]`, now record only: read `records["markEvt"]`.
3. **Stress tooling.** `apex/validation/stress/check_stress.py` does not read a contract's `time_fields`; its C2(b)
   (|v| > 1e12) therefore still flags `_p up formT` / `_p dn formT` (epoch milliseconds). The contract declares them;
   the checker's owner should skip `time_fields` in C2(b) (not a threshold change).
4. **Owned elsewhere.** R-111 gating of alert classes 8-12 and 15 is M24's (G5, `sutr_signal.py`); the class 8 / 9
   probes mirror M24's mask. M22 / M23 (their outputs are record only) are off by default since 2026-12-22 (G13, `notes/hold.md`). The
   SUT-P side of every item here (titles, probe fields, dqCode slots, R-111, R-113) is parity work for the Pine owner.
5. **Stress findings (`check_stress.py --tag apex_py_r106 --contract contracts/apex_py.json`, 56 scenarios; C1 PASS 56
   and the invariant counters 0 on all).** None is a G4 change of a value (the per-field digests show every surviving
   plot, the alerts and the drawings unchanged); the contract only made more checks applicable. Nothing was relaxed.
   - C2: FAIL 55, only `_p up formT` / `_p dn formT` (item 3).
   - C3: FAIL 54 (the integration run with the template contract: 54). Storms of `alertcondition` classes 8 ("New
     leading target"), 9, 10, 11 and 15, and the legacy `alert()` texts "APEX ▲ QUALIFIED BUY STATE" / "▼ SELL STATE" on 7
     scenarios, which R-106 removes (BUY / SELL gone). Owner: the alert layer (M24, G5).
   - C5: FAIL 19. Eight are final drawing y-values outside [low − 10 ATR, high + 10 ATR] of the last 500 bars (cone
     polylines and labels; the integration run had the same 8; owner M25, G5). Eleven are new because the contract
     names `Range q10 at H [L2]` / `Range q90 at H [L2]` as projection plots: the range end reaches 18 (S38 BTC 1h),
     21 (S05), 12 (S07) and 28 (S14 thin 1m) Wilder ATR14 from the close. Owner: M20 (whether q at H that wide is
     intended under ARCH §9 for these regimes), or the VALIDATION_PLAN owner for the 10-ATR bound on a horizon
     projection.
   - C4: FAIL 1, S02 flatline: 28 bars where the shown target is more than 50 of the checker's ATRs away. The
     checker's ATR is a 14-bar simple mean floored at one tick, which collapses on a flat line; the same bars are
     0.9-6.5 Wilder ATR14 (the engine's unit). Owner: M17 (target persistence through a volatility collapse) or the
     checker's owner (ATR definition); recorded, not changed.
6. **G4 verifier re-run (2026-12-18, on the tree after G5's 6cae5cc / 41eb5f3).**
   - Per-field digests, NQ 1h full, tree 6f2b962~1 vs the G4 tree (6cae5cc~1), recomputed independently: 137 -> 168
     record fields, only `dqCode` changed, no surviving plot changed, alerts, drawings and derived constants equal.
   - Full-history hold replay (DEV-56 clause (iii), written separately from `_classic`) on NQ 1h (6,258 engine bars),
     ES 5m (16,773), BTC 1h last 26,000: 0 mismatches of (`DOL side`, `czCh`, `czChSide`); `_p dol price` = the shown
     side's target on every bar; F-31 `leadSide` = 0 on every equal-prior bar (6 / 156 / 16 bars).
   - Doc fix: README and item 1 named X-CHAL's N_CH as the side hold; the side hold is 2 engine bars in both modes
     (`CLASSIC_CHAL_BARS`), N_CH is the within-side challenger. The code was right; `TestHoldVersusChallenger` pins
     both (FAST: within-side count always 0, BALANCED max 1; side hold replayed with 2 in both modes).
   - Not exercised on real data: the K4 gate never turns on in NQ 1h full, ES 5m full or BTC 1h last 26,000 bars
     (R-95: 2·W_cal + H + 513 bars plus the gate's own clauses), so Reach and `_p k4Half up/dn` are na throughout and
     F-53 is covered by the synthetic tests only (EX-20 reproduced: ±7.0 / ±5.0 / ±5.0 pp).
   - Stress at HEAD (`--tag apex_py_r106v`, 56 scenarios, contract `apex_py.json`): C1 PASS 56; C3 PASS 56 (G5 fixed
     the alert layer); C6 PASS 51, C7 PASS 3, C8 PASS 3; C2 FAIL 55 only on the formT fields (item 3); C4 FAIL 1 and
     C5 FAIL 19 as in item 5. **M26 invariant counters are no longer 0:** `xCaps_targetLost` on 7 scenarios (S08 84,
     S32 104, S38 5, S40 19, S43b 3, S45 205, S46 420) and in plain runs (NQ 1h full 97, ES 5m full 311, BTC 1h last
     10,000 13); 0 on the G4 tree. Introduced by G5 (`sutr_visual` / `sutr_debug`); the same cause fails
     `test_sutr_debug` (3 tests), `test_r67_export::test_engine_run_from_a_later_start` and
     `test_engine_plain::test_digest_only_cli` (rc 1). Owner: G5 (M25 / M26). `test_signal` (11) and
     `test_sutr_visual` (37) also fail at HEAD against G5's rewritten API (`AlertIn.tfText`, `msg_qualified`, ...).
