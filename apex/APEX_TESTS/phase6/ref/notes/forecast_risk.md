# SUT-R forecast and risk (M20 Forecast Engine, M22 Risk Assessment): notes

Provider files: `sutr_forecast.py` (M20, E12) and `sutr_risk.py` (M22, E13, plus the read API `f_crrP`). Tests:
`tests/test_sutr_forecast.py` (17 tests) and `tests/test_sutr_risk.py` (20 tests). Smoke: `tests/smoke_sutr_forecast.py`
and `tests/smoke_sutr_risk.py`. Written from ARCH (§3.1 rows 20 and 22; §4.2 E12, E13; §6.1 QBuf; §6.3 cone status and
the two caps; §9.1-§9.5; §11.1-§11.3; §17.3; §17.5 groups 1 and 3; §20.1 A-42; §20.2 R-26, R-27, R-35 … R-38, R-42,
R-43, R-48, R-66), MATH (§0.3, F-06, F-24, F-25, F-34, F-37 … F-43, F-56 … F-59, EX-07 … EX-10), the FORECASTING
specification §3-§4 and BUILD_PLAN S11 / S13, as reconciled in SPEC_RECONCILIATION. The .pine, its snapshots,
`indicators/dol_engine.pine` and the Pine harness outputs were not opened.

Note on the history: the provider files and the two unit-test files were first committed by the workflow's
"dev-notes: sync research and workflow state" commit (21ebf22), which picked them up from the shared checkout while
this writer was still working. The smoke script for M22 and these notes went in with this writer's own commit.

## What it implements

| Function | Output | Source |
|---|---|---|
| `init_m20(ctx)` | `M20StateX` (subclass of `M20State`): 3 × \|K(H)\| rings `QBuf(cap = 33 H)` keyed (k, g), sorted mirrors only at k = H; the coverage ring and pending origins | §6.1, §9.2; F-37 |
| `step_m20(ctx, es, bar, bo)` | `M20OutX` (subclass of `M20Out`) | E12: ring appends → coverage scoring → k = H read-outs and status → coverage origin → FQS (ref_s11 `run_cone` order) |
| `cone_q(st, k, g, p)` | Hazen quantile of ring (k, g) | BUILD_PLAN S11 `coneQ` |
| `init_m22(ctx)` | `M22State`: the cost model, the session template, the run's ladder settings; the plan break list is bound at the first step | §11.1; A-42; R-30 |
| `step_m22(ctx, es, bar, bo)` | `M22OutX` (subclass of `M22Out`) with `SidePlanX` (subclass of `SidePlan`) per side | E13: stop, cost, CRR, CRR′, CRR′_fix, CMR_H, RR_g, RR_n, BE, drag, gap_R, L_real, tradeState / reason (§11.1-§11.3) |
| `f_crrP(ctx, es, bar, bo, side, S)` | float | R-48 read API (README signature; M23 placebo through `ctx.api`) |
| `crr_prime(st, side, S, D=None)` | float | the same value with an optional target distance (see EC-3) |
| `pick_stop(pool, side, C, A)` | (Liq or None, b, skipped) | §11.1 structural stop (AR-1) |

M20 fills every `M20Out` field: `q10H`, `q50H`, `q90H`, `rangeQ10`, `rangeQ90`, `coneStatus`, `nEffH`, `nEffPooled`,
`needBarsTercile`, `needBarsPooled`, `EM_H`, `emFallback`, `M_Hg`, `covHat`, `covNeff`, `fqs`; `M20OutX` adds the
tercile used, the tercile ring's own quantiles, the raw status, the cap, style, status text code and string,
`rangeOk`, ring sizes, per-bar appends, the coverage counts (origins, scored, in / below / above, pending,
discarded), the raw coverage and its Wilson interval, and the four FQS factors.

M22 fills every `SidePlan` field (`stop`, `stopKey`, `b`, `S`, `D`, `c`, `costState`, `crr`, `crrP`, `crrPfix`,
`gapR`, `cmr`, `rrG`, `rrN`, `be`, `drag`, `lReal`, `tradeState`, `tradeReason`) and `M22Out.cmrH` and
`M22Out.gapUnknown` (the interface the README lists under "Interfaces the integrator files must now fill").
`SidePlanX` adds the target price, a = D/A, `stopSkip`, the N(k_j) values and kept terms, `survNeed` (R-43 D7), the
ladder rung, the ARCH reason number N, every failing rung as a bit set, and `tradeCode` = 100 · state + N.
`M22OutX` adds the cost in ticks, the thin flag, the template, the plan's break list and types, the break count and
the four event flags read from M14.

Phase 5 references. Imported unchanged from `ref_s11_cone`: `anchors_for`, `horizon_constants` (asserted equal to
`ctx.hc` at init), `cone_cap`, `cone_status`, `cone_text`, `quantile_sorted` (Hazen), `median_abs_hazen`, `wilson`,
`fqs_parts`, the CAP and TEXT tables. Imported unchanged from `ref_s13_risk`: `cost_model`, `cost_price`, `CostModel`,
`survival_vec` (F-34 / F-58, σ₁ = 0.625), `breaks_for_plan` (the S6 calendar with R-26, R-27, R-66 and the BALANCED
shift), `RUNGS`, `RUNG_ORDER`, `_params`, `_cmp`. Adapted per bar from their vectorised loops in the same operation
order: `run_cone` (M20) and `risk_core` (the ratios, the survival-weighted gap term and the ladder of M22). The stop
pool rule is SUT-R's own (ref_s13 has only surrogate pool streams); the event flags come from M14
(`sutr_sessions`), the template from `sutr_sessions.template_of`.

Cross-checks (unit tests; bit-identical on every engine bar, every compared field):
- M20 against `ref_s11_cone.run_cone` (38 output pairs per bar): NQ 1h H = 20 on 6,000 bars (every status reached,
  two DST changes inside), NQ 1h H = 60 on 2,500 bars (the CME cap: never NORMAL), ES 5m H = 60 on 3,000 bars.
- M22 against `ref_s13_risk.risk_core` with the same stops (the ref's pivot surrogate pool rebuilt per bar as `Liq`
  objects, picked by M22's own stop rule), targets, EM_H = A · 0.42156 · √H and a five-line event list through the real
  M14: NQ 5m BALANCED (3,000 bars; thin bars, breaks, kept and dropped terms, every trade state and all four event
  rungs reached), NQ 5m FAST + Fixed contracts (2,500 bars), BTC 1h (2,000 bars; no thin bar, no break). Every column
  (stop, S, D, b, a, c, ticks, thin, k_j, N_j, gap_R, CRR, CRR′, CRR′_fix, RR_g, RR_n, BE, drag, L_real, terms,
  survival need, state, reason, rung, code, rung bits, stop skip) agrees.
- Negative controls (scratch, not committed): moving the coverage target to 0.79 breaks the M20 cross-check on qCov;
  moving the halt gap to 0.0200000001 breaks the M22 cross-check on gap_R / CRR′ / CRR′_fix / L_real; moving the
  0.05 band to 0.06 breaks it on the trade state. The cross-checks are sensitive.

## Readings chosen for ARCH ambiguities

Each reading is also an archIssue in the Phase 6 report. Readings come from ARCH; none from Pine output.

| Id | Where ARCH is silent or conflicting | Reading |
|---|---|---|
| AF-1 | §9.2 "the origin's tercile" g_s: M20 needs g at past bars s = t − k, M09Out carries only g_t | Read M09's Phase A series `m09_terc` (whole-run, causal, defined on non-engine bars, as ref_s11's `terc`). Without it (stand-in assemblies) M20 keeps bo.m09.g of every engine bar and reads na for the others (`fallbackG` counts those reads). g_t itself is bo.m09.g (In(t)); a disagreement with the series is counted (`gMismatch`; 0 on every smoke run). |
| AF-2 | Where HOLE (F-06, R-25, R-60) and A_s come from | M01's Phase A series `holeBar` and M02's `atr14`; C is the chart close. |
| AF-3 | §6.3: both caps on one chart (CAP_15_30: 15-30 min with H > 20; the CME cap: EQIDX / ENERGY at 5-60 min with H ≥ 40) | CAP_15_30 wins (ref_s11's DESIGN-SILENT reading, adopted by R-38); a chart that is not a whole number of minutes, or ≥ 1 day, has no cap. |
| AF-4 | Status text codes | SPEC_RECONCILIATION / ref_s11 TEXT_NAME: 0 NORMAL, 1 PROVISIONAL, 2 PROVISIONAL under the 15m-30m cap, 3 PROVISIONAL under the CME cap, 4 U0, 5 NONE "needs ~ N more bars" with N = max(0, 10 H − pooled); N7's wait = 3 (10 H − n_T). |
| AF-5 | "Range needed for markers" (§17.5 group 1; §12.3 N7) as an M20 readout | `rangeOk` = NORMAL, or PROVISIONAL when the input allows it; U0 and NONE never (R-47). M23 keeps its own check. |
| AF-6 | `M20Out.q10H/q50H/q90H` "for g_t, or pooled under U0" vs ref_s11's q10H (the tercile ring, also in NONE) | The M20Out fields hold the BAND (na in NONE); the tercile ring's own quantiles are `M20OutX.q10T/q50T/q90T`, and coverage origins freeze those (equal to the band in NORMAL / PROVISIONAL). |
| AF-7 | Coverage warm-up "bar ≥ 513" | bar_index (FORECAST §4.1; ref_s11 warm_bars), not M01's warm flag. |
| AF-8 | Comparisons (coverage q10 ≤ z ≤ q90) | Raw doubles by default; scenario key `"m20_compare": "tv9"` applies the nine-digit operator rounding. |
| AR-1 | §11.1 "the nearest opposite-side Active pool … pool sources only; FVG zones excluded" | A `Liq` of `es.m04.lqPool` (after E6) whose state is in LIVE_TARGET_STATES {4, 5, 6, 11} (CONFIRMED 3 is not yet active), whose side is −σ and whose price lies beyond C (b > 0); every zone kind (FVG, OB, GAP) is excluded; parked zones are not pools. Pools nearer than 0.5 ATR are skipped (`stopSkip`); the first at b ≥ 0.5 is the stop iff b ≤ 8, else no stop. Ties in b break by the key (kind, keyTk, formT). |
| AR-2 | The plan's break list: M12Out.brkK lists k ≤ H − 1 (FAST), but BALANCED (R-43 D3: k = max(0, k_FAST − 1)) keeps k_FAST ≤ H, one break more | M22 builds its own list once from the bar times with ref_s13 `breaks_for_plan` (the S6 calendar; causal, no price data) and checks M12's list against it (`m12BrkMismatch`: FAST equality, BALANCED prefix; 0 on every run). See EC-5. |
| AR-3 | §11.3 rung 7 "tier-B window on the decision or entry bar": M14 exports evPoor, tierARemainder, evInH, evMarginal and the tiers of the decision and entry bars, but no tier-B flag | Rung 7 = tierDecision == B or tierEntry1 == B, or evMarginal without tierARemainder and evInH (`bWinDerived` counts the second case). Where a B window and an A remainder overlap with no POOR part, the reason reads N4 (rung 8) where an exact flag gives N14 (rung 7); the state (MARGINAL) is the same. See EC-1. |
| AR-4 | Manual costs: scenario, percent fee unit, inputs left unset (sutr_types Inputs default None) | The scenario is inactive (R-43 D2); "Percent fee (bp)" is basis points per side (D6: c adds 2 · bp/10⁴ · C; passed to ref_s13 as pct = bp/100); an unset input counts 0; Manual with all four unset is INCOMPLETE ("enter costs"; F-56 "zero cost is never assumed", §11.1 "INCOMPLETE until the user enters Manual costs"). This differs from sutr_foundation RF-6; see gap G-6 and EC-6. |
| AR-5 | `f_crrP(side, S)` (R-48) carries no target distance, but gap_R depends on a = D/A | a = D_side/A of this bar's plan target (the only target M22 knows); CRR′_fix under Fixed contracts; na without a template (R-42), cost, target (R-43 D4), or for S na / ≤ 0. Readable only after step_m22 of the same bar (raises otherwise). For the plan's own S it equals plan.crrP / crrPfix bit for bit (unit test and smoke). See EC-3. |
| AR-6 | Non-engine bars | step_m22 / step_m20 are not called; the engine holds the last outputs (README "persist"). ref_s11 / ref_s13 write na there; the cross-checks compare engine bars. |
| AR-7 | Comparisons (0.05 / 0.10 bands, CMR_H 0.10, the N cut 0.005) | Raw by default; scenario key `"m22_compare": "tv9"` uses ref_s13's nine-digit comparisons. |
| AR-8 | R-42 "no template" and the cost presets on a futures symbol of an unknown exchange | The preset still applies by root (A-42: presets by `syminfo.type == "futures"` and root) while the template is None: cost ESTIMATED, CRR a readout, CRR′ / CRR′_fix / gap_R / L_real na, rung 11 "gap risk unknown: no session template" (after rung 1), `gapUnknown` True (unit test: an EUREX prefix). |

## Interface gaps

- G-1 (AR-3) M14 has no flag for the tier-B window on the decision / entry bar; M22 derives it.
- G-2 (AR-2) `M12Out.brkK` cannot carry the BALANCED plan's extra break (k_FAST = H), so M22 recomputes the list from
  the calendar instead of reading M12; it checks agreement on every bar.
- G-3 (AR-5) The README `f_crrP` signature has no target distance. sutr_signal's placebo calls it with its own S = b·A;
  gap_R then uses the plan target of this bar, not the placebo's.
- G-4 `EngineState` declares no `m22` field, and its docstring lists M22 among the modules without state. M22 has
  state (the cost model, the break list, the f_crrP cache). The engine stores it with `setattr`, which works.
- G-5 (AF-1) M20 reads the Phase A series `m09_terc` (M09) and `atr14` (M02) by name; neither is in the README's list
  of series a module may rely on (only `dataOK, warm, gapBar, holeBar` and `hiH, loH` are).
- G-6 (AR-4) Manual costs with nothing entered: sutr_foundation RF-6 reports the dq chip "costs" as MANUAL (None = 0),
  M22 reports the plan's costState INCOMPLETE. The same run can show an OK costs chip with an INCOMPLETE plan.
- G-7 (AF-6) `M20Out.q10H` semantics: the sutr_types comment fits the band reading; ref_s11's q10H is the tercile
  ring's quantile. The tercile values are in `M20OutX.q10T/q50T/q90T`.

## Engine / README change requests (exact function or field)

| Id | Where | Request |
|---|---|---|
| EC-1 | `sutr_types.M14Out` (or `sutr_sessions.M14OutX`) | Add `evTierB: bool`, a tier-B window on the decision or entry bar (§11.3 rung 7), so M22 need not derive it (AR-3). |
| EC-2 | `sutr_types.EngineState` | Add `m22: Any = None` and remove M22 from the docstring's "modules without state". |
| EC-3 | README M22 row and `sutr_signal.cfg_m23` (`placeboCrrP`) | Let the read API take the target distance: `f_crrP(ctx, es, bar, bo, side, S, D=None)` (D = the placebo's own target distance; None = the plan target). `sutr_risk.crr_prime(st, side, S, D)` already does this. |
| EC-4 | README "Phase A series a module may rely on" and REQUIRED_SERIES | Add `m09_terc` (owner M09, read by M20 for g_s) and `atr14` (owner M02, read by M20 for A_s). |
| EC-5 | `sutr_types.M12Out` | Carry the BALANCED plan list (or the k_FAST = H break as `brkKH` / `brkTypeH`) so M22 can read M12 instead of recomputing (AR-2). |
| EC-6 | `sutr_foundation.cost_state` (RF-6) vs `sutr_risk.cost_params` (AR-4) | One rule for Manual with nothing entered. Proposed: INCOMPLETE (F-56; §11.1). The alternative is Inputs defaults of 0.0 for the four Manual fields, if the Pine inputs default to 0 (then Manual is always "entered" and both modules give MANUAL). |
| EC-7 | `sutr_types.M20Out` comment on `q10H` | State "the band: the tercile ring in NORMAL / PROVISIONAL, the pooled band in U0, na in NONE" (AF-6). |

## NotImplemented

- M22 on a seconds chart: `sutr_risk._tf_min` raises `NotImplementedError`. The S6 break calendar
  (`breaks_for_plan`) counts minutes; SUT-R data are ≥ 1 minute. M20 runs on any chart (no cap below one minute).

## Edge cases covered by the unit tests

- M20 (hand-counted on H = 5, C_t = 100 + 0.5 t, A = 1, so every z at k = 5 is 2.5): ring capacity 33 H and eviction
  counts, the status thresholds (PROVISIONAL at t = 54, NORMAL at t = 129, NONE waits), range and EM_H with its
  fallback, coverage origins from bar 513 and covHat from n_eff,cov = 25 (bar 642), FQS; warm-up with g na (nothing
  appended, NONE, FQS na); HOLE in an append window and in an origin's horizon (skip, discard, coverage counts); the
  U0 pooled band; the tau stride across a one-bar time gap; the CME cap and "Range needed = Full"; the series
  fallback (AF-1); missing inputs (RuntimeError); coneQ; DST changes inside the real cross-check windows.
- M22: MATH EX-07 (survival), EX-08 (ES thin 3.46 ticks), EX-09 (MNQ 5m FAST daily halt k = 15: CRR 0.0274, N 0.1889,
  CRR′ 0.0312, RR 0.857 / 0.808, BE 0.553, L_real 1.031), the halt at the decision bar's close (k = 0, N = 1), the
  Friday-before-DST weekend (gap_R 0.225, POOR N13) and the next bar across the DST change, the 4h bar that closes
  inside the halt (R-26), R-66 at the horizon end in both modes, the BALANCED shift, R-42 (EUREX prefix), crypto
  without thin, FX auto (INCOMPLETE with RR_g still computed, R-43 D8), FX Manual percent fee, a stock with root CL,
  Manual with nothing entered, Manual futures with the scenario inactive, the stop rule (b = 0.5 accepted, nearer
  skipped, zone, CONFIRMED, wrong side, beyond 8, A na), every ladder rung including the order of rungs 1 / 11 and
  2 / 3, Fixed contracts, f_crrP (equality, na cases, read before step), A na and EM_H na.

## Verification run (2026-12-10)

- Unit tests (`python -I`): `test_sutr_forecast.py` 17 OK, `test_sutr_risk.py` 20 OK. All SUT-R unit tests:
  calibration 25, engine scaffold 21, foundation 40, lifecycle 50, liquidity 65, signal 60, structure 40, sutr_htf 25,
  sutr_sessions 47, sutr_volatility 53, types 42 OK; `test_ranking.py` 45 of 46 (one error, not in these files:
  `TestOutputs.test_p_disp` now resolves the real `sutr_calibration.f_shift`, which reads `es.m21.shift` from an
  `EngineState` whose `m21` the ranking test rig never initialised).
- `tests/smoke_sutr_forecast.py` (E0-E12): NQ 1h, ES 5m, BTC 1h (2,000 bars each, with a 1,500-bar prefix re-run) and
  twelve stress scenarios (S05, S13, S19, S22, S24, S30, S31, S32, S37, S38, S39, S40): every invariant counter 0.
- `tests/smoke_sutr_risk.py` (E0-E13): the same data plus NQ 1h FAST + Fixed contracts + STRESS costs: every invariant
  counter 0 (M20 and M22 invariants, f_crrP = plan value on every side of every engine bar, prefix runs identical,
  m12BrkMismatch = m12TplMismatch = 0).
- A scratch run through E14 (real `sutr_signal` on top, M21 stand-in) on NQ 1h (both settings) and ES 5m ran to
  completion; the placebo read `f_crrP` through `ctx.api`.
- No pre-registered statistic (P6-M1 … VP-D) was computed or looked at; the smoke scripts print operation counts and
  invariant counters only.

## Verification (independent verifier, 2026-12-11)

The verifier did not write sutr_forecast.py or sutr_risk.py. The second route was written from the contract, not from
the readings above: ARCH §6.3, §9.2-9.3, §11.1-11.3, §12.3, §17.3, §20.2 (R-26, R-27, R-36..R-38, R-42, R-43, R-48,
R-66), MATH F-37..F-43 and F-55..F-59 (EX-07, EX-08, EX-09, EX-13, EX-22), FORECAST FI-13, and the BUILD_PLAN S11 / S13
/ S14 cards. The writer imports ref_s11_cone and ref_s13_risk, so the verifier did not use them, nor ref_s6's calendar.
The second route has its own anchors with floor(x + 0.5), deque rings capped at 33 H, numpy's Hazen percentile, status,
caps, U0 merge, EM_H, coverage origins, Wilson and FQS. It also has its own stop rule, ratios and ladder, a CME
calendar from zoneinfo (Mon-Thu 17:00-18:00 halts, Fri 17:00 to Sun 18:00 weekend), trading time, the FAST and BALANCED
plan lists, and the F-58 odd-n survival series. The .pine, its snapshots, `indicators/dol_engine.pine` and the Pine
harness outputs were not opened. A grep of both modules, their tests, smokes and these notes finds no read of them
(only docstring mentions). The imported Phase 5 refs read no such path either.

**Checks run**

- Bar-by-bar second route (scratch, not committed) on the real engine: Capture subclass, E0-E13, M20 at 1e-12 relative,
  Wilson at 1e-9, stops exact, gap / CRR′ / CRR′_fix / L_real / f_crrP at 1e-9, integer codes exact. **0 mismatches**
  on all seven runs:
  - NQ 1h, 2,500 bars, H 20, BALANCED;
  - NQ 1h, 6,000 bars, H 20, through E12 (all four statuses, 250 scored origins);
  - NQ 5m, 3,000 bars, H 60, FAST + Fixed contracts + STRESS (CME cap);
  - ES 5m, 3,000 bars, H 60, BALANCED (rung 10 reached);
  - BTC 1h, 2,500 bars, H 60 (CRYPTO, no breaks);
  - NQ 1h, 3,000 bars, H 60, FAST (CME cap, breaks across the DST change);
  - NQ 15m, 3,000 bars, H 40, FAST (CAP_15_30 wins over the CME cap; rungs 3-6 reached).
- Hand cases (scratch `hand_m22.py`, 111 checks; `hand_m20.py`, 93 checks; all pass):
  - EX-09 in both sizings: c 1.535, CRR 0.027411, k 15, N(15) 0.1889, CRR′ 0.0312, CRR′_fix, RR 0.857 / 0.808, BE
    0.553, L_real 1.031, OK; f_crrP at S = 1.3 A from the own series.
  - EX-07: N(6) 0.617, N(24) 0.0707 (NQ 5m 14:55, k 24), weekend 0.139.
  - R-26: the NQ 5m 16:55 halt at the close (k 0, thin, MARGINAL N14), and the NQ 4h 14:00 bar in progress. That bar
    lists [0, 6, 12] (halt, halt, weekend; ceil(23/4) and ceil(46/4) in trading time). The NQ 1h Fri 16:00 bar gives
    weekend k 0, POOR N13.
  - R-66 in both modes: FAST 12:00 → 59 and 11:55 → none; BALANCED 11:55 → 59 and 11:50 → none; 16:50 → 0 (BALANCED)
    and 1 (FAST).
  - Stop edges: b 0.5 and b 8 are accepted, b > 8 gives none (N12). Zones (KD 2-5, 10), states 3 and 7 and same-side
    pools are skipped. Ties go to the smaller key. SELL mirrors BUY.
  - Exact band edges on binary numbers: CRR′ = 0.05 gives MARGINAL and 0.10 gives POOR.
  - CMR_H = 0.10 is not > 0.10; EM_H na gives no N8.
  - Ladder order: 1 before 11, 2 before 3, 4 before 5, 9 before 10.
  - R-42: an EUREX ES keeps its cost, gets rung 11 and CRR′ na.
  - EX-13 shuffled: q10 −2.56, q50 0.20, q90 3.28, median |z| 1.40, NONE, waits 39 / 117.
  - Status exactly at 10 H and 25 H (bars 53/54, 128/129), the 33 H cap.
  - HOLE skips (1+2+3+4+5) and 5 coverage discards.
  - Coverage, Wilson and FQS on the last bar; EX-22 (ĉ_s 0.7892, FQS 50.0).
  - U0 pooled band, warm-up and g_t na, the tau stride across a missing hour (S 2).
- Pine semantics: na never enters a ring (A_s na / ≤ 0, g_s na, na z skipped and counted). Anchors and S use floor(x +
  0.5). The stride uses tau = floor(time / tf) and N_cov = ceil(25 H / S). Costs are c_ticks · mintick on tick-priced
  pools, with no re-rounding. Prior bars are read only from Phase A causal series at s < t (close, `atr14`,
  `m09_terc`, `holeBar`), and the break list comes from bar times only. Neither module calls a later module: M20 reads
  M01 / M02 / M09 / M16 (E0, E8, E9), and M22 reads M02 / M12 / M14 / M17 / M20 and `es.m04` (E0, E1, E10, E12, E6).
  Order is deterministic (sorted mirrors, ties by key). The smokes' prefix re-runs are identical.
- Interface:
  - The README signatures exist: `init_m20(ctx)`, `step_m20(ctx, es, bar, bo) -> M20OutX(M20Out)`, `init_m22(ctx)`,
    `step_m22(...) -> M22OutX(M22Out)` and `f_crrP(ctx, es, bar, bo, side, S) -> float`.
  - The record fields carry the right units: `rangeQ10/90` in price, `covHat` a fraction (na below n_eff 25),
    `coneStatus` a ConeStatus int, `nEffH` = n_T/H, and `tradeStateUp/Dn` TradeState ints.
  - Every field that sutr_signal, sutr_visual, sutr_debug and the engine read is filled with the right code. These
    include `plan[s].stop, b, tradeState, c, crrP, crrPfix, costState, rrG, rrN, be, tradeReason`, `gapUnknown`,
    `cmrH`, and `coneStatus, rangeQ10/90, needBarsTercile` plus the ring state.
- Tests: `tests/smoke_sutr_forecast.py` (15 runs) and `tests/smoke_sutr_risk.py` (16 runs) give every invariant counter
  0. All 16 SUT-R unit test files pass, 669 tests in all. `test_ranking.py` is now 46 of 46; its earlier error is gone.
- Added regression tests (verifier route, own survival series and numpy Hazen):
  - `test_sutr_risk.py::TestVerifierHandCases` has 8 tests: EX-09 + f_crrP geometry in both sizings, survival values,
    the 4h in-progress three-break list, the weekend 6 bars after entry, R-66 near the close, exact band edges, the
    CMR boundary + ladder order, and stop edges.
  - `test_sutr_forecast.py::TestVerifierHandCases` has 5 tests: EX-13 shuffled, rings + status + coverage + Wilson +
    FQS on the own route, EX-22, U0 + g na, and the tau stride across a gap.
- No pre-registered statistic (P6-M1 … VP-D) was computed or looked at.

**Defects:** none. sutr_forecast.py and sutr_risk.py are unchanged.

**Residuals** (readings confirmed or left open; none changes a number on the runs above)

- **VFR-1 (AR-1, reading kept).** The stop set is {4, 5, 6, 11}. DOL §12.1 row 13 says "the nearest opposite-side
  live point pool", and DOL §5.2 defines live as states 3-6 and 11, so state 3 would be included. ARCH §11.1 / MATH
  F-55 say "Active pool", and ARCH uses "Active" for exactly that set: §12.1 row 3 has "T_s Active", which §12.2's D
  row writes as `st` ∈ {4, 5, 6, 11} (R-15), as does MATH F-60. ARCH governs, so the reading stands. ARCH RT_math
  M-20 ("a Touched pool or one inserted at t can break [b > a]") hints that a pool inserted at t can be a stop. Under
  this reading a pool CONFIRMED at E6 of bar t becomes a stop candidate from bar t + 1 only. Excluding every zone kind
  matches DOL's "point pool".
- **VFR-2 (AR-2, reading confirmed).** R-66 for BALANCED (k_FAST ≤ H, k = k_FAST − 1) is consistent once the BALANCED
  emission bar is t + 1 (BUILD_PLAN S14: "emit at t + 1", entry O_{t+2}). The time-exit bar is then t + 1 + H, and
  both R-66 phrasings ("k_b ≤ H − 1 from the entry bar" and "B_s at or before the open of the time-exit bar") give the
  same list.
- **VFR-3 (AR-5 / G-3 / EC-3, open).** `f_crrP(side, S)` uses the plan target's a = D/A of that side. ARCH §12.8 /
  F-65 ask for the placebo's "own side and geometry" (a = the median a/A). With no M17 target on that side, f_crrP is
  na and the placebo slot is skipped. This is a README signature request (EC-3); it is not a module defect.
- **VFR-4 (AR-3 / G-1 / EC-1, open).** Rung 7 is derived from M14's tiers. When a tier-B window and a tier-A remainder
  overlap with no POOR part, the reason reads N4 where an exact flag gives N14. The state (MARGINAL) is the same.
- **VFR-5 (time_close).** M12 (ref_s6) and M22 (ref_s13) take time_close = time + tf, not the engine's `closeTime`.
  For a bar cut short by a template break the two give the same membership and k, because trading time is flat
  inside a break, as the 4h 14:00 case shows. They can differ only for an unscheduled early close, and F-24 predicts
  no holidays.
- **VFR-6 (Wilson z).** M20 uses z = 1.959964 (ref_s11's 6-dp constant). F-42 names no digits, and F-66 prints 1.96.
  The bounds differ from the exact quantile by ≤ 2e-9. `covLo` / `covHi` have no consumer, so the difference is
  display only.
- **VFR-7 (interpolation form).** numpy's Hazen (x_i + f (x_{i+1} − x_i)) and F-38's x_i (1 − f) + x_{i+1} f differ in
  the last one or two bits, so parity with Pine's `array.percentile_linear_interpolation` should keep F-38's 1e-10
  tolerance. The regression tests compare interpolated values at 1e-12 relative.
- **VFR-8 (raw compare at the bands).** The default compare is raw. A CRR that is 0.05 in decimal but
  0.04999999999999999 in binary (NQ c = 0.913, S = 100 − 81.74) reads OK, while `m22_compare = "tv9"` reads MARGINAL.
  ARCH is silent, and AR-7 records the switch. A Pine-parity run should use the mode that matches Pine's operators.
- **VFR-9 (G-4 / G-5 / EC-2 / EC-4, open).** `EngineState` has no `m22` field, and M20 reads `m09_terc` / `atr14`,
  which REQUIRED_SERIES does not list. These are engine / README change requests and are left to their owners.
