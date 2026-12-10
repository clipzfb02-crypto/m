# SUT-R calibration (M21 Calibration Engine): notes

Provider file: `sutr_calibration.py` (version 1.0.0). Tests: `tests/test_calibration.py` (25 tests). Smoke:
`tests/smoke_calibration.py`. Written from ARCH (§3.1 row 21, §3.3 E-1, §4.2 E0/E2/E15, §6.1 Probe, §10.1-§10.6,
§13.6 plot 18, §20.2 R-20, R-39, R-40, R-49, R-64), MATH (B12: F-44..F-54, §A8, AI-2, AI-3, AI-11, EX-18..EX-21), DOL
§10 and BUILD_PLAN S12. The .pine, its snapshots, `indicators/dol_engine.pine` and the Pine harness outputs were not
opened.

## What it implements

| Function | Output | Source |
|---|---|---|
| `series_m21(ctx)` | `hiH` = ta.highest(high, H), `loH` = ta.lowest(low, H) (current bar included, na skipped) | ARCH §10.2; `refcommon.highest/lowest` window "nonna" |
| `init_m21(ctx)` | `M21StateX` (subclass of `M21State`) | per-H constants from `ctx.hc` (S_p, W_cal, W_blkTau, B_max, pendingMax) |
| `resolve_m21(ctx, es, bar, bo)` | `M21ResolveOutX` (subclass of `M21ResolveOut`) | E2: FIFO resolution (late > 400 first, then HOLE, else strict hit), block ring add / close (D2) / evict (D3), slope refresh on τ mod 50 = 0 (D6), on a bar with ≥ 1 record (D5): OE50 + weighted PAV, the gate (a)-(f) with hysteresis, (g) per bucket, drift audit, ECE readout |
| `issue_m21(ctx, es, bar, bo)` | `M21IssueOutX` (subclass of `M21IssueOut`) | E15: on warm bars with τ mod S_p = 0, one probe per (side, bucket) of M17's probe candidates, pDisp = clamp(pPrior + shift_b, 0.01, 0.99) frozen |
| `f_shift(es, outcome, b)` | OE50 shift of bucket b after PAV (O1 = O5) | ARCH §10.3, edge E-1 |
| `f_isK4(es, outcome)` | the gate (O1 = O5; O2a False) | ARCH §10.5, §10.6 |
| `k4_half(es, outcome, b, p)` | max(0.05, 1.96 √(deff p (1 − p) / n_b)) | MATH F-53 (p: see AC-3) |

`f_pPrior` (M21's fourth read API) stays in `sutr_ranking.py`; this file never computes a prior.

Imported Phase 5 reference: `ref_s12_calib` (its pure statistics functions, used as they are so every float of the
window sums is formed in the reference's order: `record_vector`, `_block_terms`, `oe50_shifts` + `pav_nonincreasing`,
`irls_slope`, `evaluate_gate`, `clause_g`, `group_variance`, `deff_of`, `u_cs`, `drift_step`, `ece_readout`,
`k4_interval`, the I_* offsets and the 10 variance groups) and `refcommon` (highest/lowest, cmp9). Adapted, not
imported: `ref_s12_calib.run_engine`'s bar loop (path A), rewritten as the two engine steps on the engine's own inputs.

Cross-check: driven bar by bar as the engine schedules it, M21 is **bit-identical** to `ref_s12_calib.run_engine`
(params `compare: raw`) fed the same probe stream (`ref_s12.surrogate_issuer`, a surrogate pool, passed to SUT-R as M17
probe candidates) and the same engine / warm / HOLE / tercile / session arrays from SUT-R's real Phase A series. Per
engine bar: n, k, S, ΣV, V, deff, G, ring size, span, gate bits, k4On, drift, pending, the 7 PAV shifts and the 7 raw
shifts, the cumulative late / HOLE discards and window evictions, the update flag; per probe: bar0, side, bucket,
role, session, tercile, the frozen pDisp, status, y and resolution bar. Windows: NQ 1h all 6,271 bars with W_cal
5,000 (30 blocks, 29 closed, 4 window evictions, 185 HOLE discards), ES 5m bars 8,000-12,000, BTC 1h last 5,000 bars
(142 HOLE discards), NQ 4h all 1,637 bars ((e′) off). M01's `holeBar` equals ref_s12's own HOLE rule on each window,
and the constants of `ctx.hc` equal `ref_s12.horizon_constants` (EX-21: NQ 1h H 60 → S_p 5, W_blk 240,
W_blkτ 353, B_max 45, pending 182).

## Readings chosen for ARCH ambiguities

Each reading is also an archIssue in the Phase 6 report (the module docstring holds the same list).

| Id | Where ARCH is silent or conflicting | Reading |
|---|---|---|
| AC-1 | §10.5 heads the gate "per outcome O5/O1", but §10.4's 142 statistics keep only n, S, SV of the role-1 (O1) subset; an O1 gate would need k, the 20 logit bins and the tercile / session cells of the O1 records | One gate per H, on the O5 window (all probes), with clause (f) grading the role-1 subset. `f_isK4(O1) = f_isK4(O5) = k4On`; `M21State.gate = {1: k4On, 5: k4On}`; `M21ResolveOut.gate = {"O1": g, "O5": g}` (the same dict). O2a: `f_isK4` False (§10.6, K3 only in v1); O6 / O7: ValueError. Agrees with README AI-R8 (plot 18 = `M21ResolveOut.k4On`). |
| AC-2 | Which shift O1 reads | The O5 shift (one set of bucket sums; §10.2 / R-20 "pDisp uses the O5 shift of b(d̃)"). `f_shift(O2A)` raises ValueError; b outside 1..7 raises. |
| AC-3 | F-53 needs the displayed p; README's `k4_half(es, outcome, b)` has none | `k4_half(es, outcome, b, p=NaN)`; without p it raises NotImplementedError naming the gap (ECR-2). |
| AC-4 | Which n_b and deff the interval and clause (g) use between resolution bars (eviction and block closes change the window without a re-evaluation, D5) | Those of the last gate evaluation, so the K4 number (its shift), the gate and its interval come from one set of sums. `calN` / `calDeff` report the current window after this bar's eviction (as ref_s12's per-bar n / deff). |
| AC-5 | Clause (g) is per displayed target | Exported per bucket (`M21ResolveOutX.gBucket`, n_b / deff ≥ 150 with the overall deff); the engine's `_reach` ignores it (ECR-1). |
| AC-6 | Window constants | `ctx.hc` (`sutr_types.derive_constants`) = `ref_s12.horizon_constants` on every chart tested; `B_d = max(1, round(86,400 / tf_s))` differs from ref_s12 only above one day. |
| AC-7 | HOLE window | Bars bar0+1 .. bar0+H (the window ta.highest covers on the due bar, "(t₀, t₀ + H]"), from M01's Phase A `holeBar` (R-25/R-60); a HOLE on a non-engine bar counts; late (lag > 400) is tested first (ref_s12 D8, R-40). GAP windows are kept (M21 never reads `gapBar`). |
| AC-8 | Hit rule operands | Raw floats, strict (`high > P` / `low < P`), as sutr_ranking AI-K23's default; scenario `m21_compare = "tv9"` rounds both to nine decimals (`refcommon.cmp9`). |
| AC-9 | y = 1{hiH[lag] > P} vs a brute-force H-bar window | The Phase A `hiH` / `loH` at bar bar0 + H (Pine's window skips na highs); ref_s12 grades with a strict H-bar window. They differ only when a high or low in the window is na (none in the shipped data; the smoke's brute-force check agrees on every kept probe). |
| AC-10 | Clause (e) needs the tercile of bar t at E2, but M09 runs at E8 | The Phase A series `m09_terc` of bar t (equal to `M09Out.g` of that bar). The probe's frozen g is `bo.m09.g` at E15. Without the series the gate raises NotImplementedError. |
| AC-11 | Session bucket source | `M12Out.sessBucket` (E1) at E2 (current bar, clause (e′)) and E15 (frozen s): the bar's open against the F-23 windows (MATH F-45; sessions AI-M6). Equal to `ref_s12.session_bucket` on NQ 1h (all bars, four DST changes) and ES 5m across the US and London spring changes (through the engine, test section 4). |
| AC-12 | Who selects the probe population | M17 at E10 (`probeCands`, `role1`; sutr_ranking AI-K15/K16; R-20, R-64). M21 does not re-select; it checks state ∈ {4, 5, 6, 11}, b = bucket_of(clamp(d)), ≤ 1 role-1 probe per side, role-1 key = T_σ's, and counts violations without repairing them. With a plain `M17Out` (no `role1`), role 1 = the candidate that is `bestUp` / `bestDn`. Issue order: side +1 then −1, buckets ascending. |
| AC-13 | A candidate with na pPrior | Not issued (no frozen display value to grade, clause (b)); counted (`naPrior`). |
| AC-14 | Which pDisp is frozen | M21's own clamp(pPrior + shift_b) with the shifts of this bar's E2; it equals M17's `pDispByKey` (same shifts, edge E-1); differences are counted, never adopted (0 in every run). |
| AC-15 | Frozen d and P | d = M17's `dAtr` (unclamped; eligible candidates lie in [0.25, 6]); P = `Liq.price` (the level, or a zone's near edge, §6.1). |
| AC-16 | Pending bound 14 (⌈H/S_p⌉ + 1) | A size statement, not a cap: nothing is dropped; a queue above it is counted (`queueOver`; 0 everywhere, max 104 of 182). |
| AC-17 | Storage of the ring | `M21State.blocks` = one numpy row of 144 floats per block (142 statistics + first / last issue bar_index, na while empty); the flat ring of §10.4 is `np.concatenate(blocks)` (`flat_ring`). `acc` is a numpy vector; `blockIndex` the τ block index per row; both in ascending index order. |
| AC-18 | Readout refresh | Drift audit, ECE and its floor are refreshed on update bars (D5) only and held otherwise. |
| AC-19 | A read API with no M21 state (`es.m21` None) | NotImplementedError (no M21 to read: the registry's answer for a missing provider file). |
| — | ref_s12 D1-D13 as adopted by R-40 | Inherited unchanged: block created on its first record (D1), close rule (D2), window eviction t − lastIssueBar > W_cal (D3), ē over the window (D4), update only on resolution bars (D5), slope on τ mod 50 = 0 of engine bars (D6), span = max lastIssueBar − min firstIssueBar (D7, R-40 over MATH's spec-fill), late before HOLE (D8), the bins (D9), the latched drift readout (D10). |

## Interface gaps

- `k4_half` has no p in README's signature (AC-3).
- `M21ResolveOut` has no clause-(g) field per bucket and no K4-interval input; `M21ResolveOutX` adds `gBucket`,
  `oeShiftRaw`, `records` (every probe resolved this bar), `updated`, `discLate` / `discHole`, `nPending`, `nBlk`,
  `G`, `span`, `calK`, `calS`, `calSV`, `calV`, `gateBits`, `ece`, `eceFloor`, `eceShown`. `M21IssueOutX` adds
  `probes`, `nPending`, `skippedNaPrior`, `candViolations`, `pDispMismatch`. No `sutr_types` edit was made.
- `M17Out` (base) has no `role1` / `pDispByKey`; M21 reads them from `M17OutX` when present (AC-12, AC-14).
- E2 needs the current tercile but M09 runs at E8 (AC-10): the Phase A series `m09_terc` is the interface.
- `M21State.gate` stays `{1: int, 5: int}` (0 / 1 = `GateState.OFF` / `ON`).
- The engine records only `k4On` and `nPending` for M21; the Debug readouts (n, deff, gate bits, drift, ECE) have no
  record field (ECR-5).

## Engine / README change requests (exact function or field)

- **ECR-1, `sutr_engine._reach(p, bo)` (record fields `reachUp` / `reachDn`, data window plots 9-10).** DOL §10.4 /
  §10.5 show a K4 number only when the gate is ON **and clause (g) holds for b(d̃) of the displayed target**. Replace
  `_reach(o.m17.pDispUp, o)` by a form that also reads `bo.m21r.gBucket[bucket_of(min(max(T.dAtr, 0.25), 6.0))]` with
  T = `o.m17.bestUp` (`bestDn` for plot 10); NaN when T is None or the bucket is False.
- **ECR-2, README "sutr_calibration.py" row and `sutr_engine.PROVIDERS["M21"]` Fn `k4_half`.** Signature
  `k4_half(es: EngineState, outcome: int, b: int, p: float) -> float` (AC-3).
- **ECR-3, README M21 rows.** Mark `sutr_calibration.py` as written (integrator; M21 E2/E15 and three read APIs), with
  the scenario key `m21_compare` ("raw" / "tv9") and the E2 inputs: M01 `holeBar`, M09 `m09_terc` (Phase A),
  M12 `sessBucket` (E1); E15 inputs: M01 `warm`, M09 `g`, M12 `sessBucket`, M17 `probeCands` / `role1` /
  `pDispByKey`. The stand-ins of `tests/smoke_ranking.py`, `smoke_signal.py`, `smoke_structure.py` and
  `smoke_sutr_volatility.py` (f_shift = 0) can now load the real provider.
- **ECR-4, `tests/test_ranking.py` `TestOutputs.test_p_disp`, case `make_ctx(with_m21=False)`.** It expects
  NotImplementedError because `sutr_calibration.py` did not exist; it now passes only through AC-19 (the rig never
  runs `init_m21`). Pointing that registry at an empty `ref_dir`, as `tests/test_engine_scaffold.py` does, would keep
  the test's meaning (ranking writer's file; not edited here).
- **ECR-5, `sutr_engine.RECORD_FIELDS` (optional).** If Phase 6 compares the S12 parity plots, add PERSIST fields at
  E2 reading `M21ResolveOutX`: `calN`, `calK`, `calS`, `calV`, `calDeff`, `G`, `nBlk`, `gateBits`, `driftFired`,
  `oeShift[0..6]`.
- **ECR-6, `sutr_types.M21State` annotations.** `acc` is a numpy vector and `blocks` a list of 144-float rows in
  SUT-R (AC-17); `List[float]` could read `Any`. `M21ResolveOut` could carry `gBucket: Dict[int, bool]` so `_reach`
  (ECR-1) does not depend on the subclass.

## NotImplemented

- `k4_half(es, outcome, b)` without p: NotImplementedError (README signature gap, AC-3 / ECR-2).
- `resolve_m21` without M01's `holeBar` series, without M09's `m09_terc` series (raised at the first update), or
  without `bo.m12` at an update; `issue_m21` without `bo.m17` on an issue bar: NotImplementedError naming the input.
- A read API with `es.m21` None: NotImplementedError (AC-19).
- An O1-only gate (separate O1 sums for k, the logit bins and the tercile / session cells) is not implementable from
  the §10.4 statistics; it is replaced by AC-1 rather than raised.
- ARCH §10.4's optional full recompute at each block close is not run in the engine step (ref_s12's default
  `recompute_at_close: False`); `audit_window` performs it for tests and the smoke (max relative drift ≤ 3.1e-16).

## Verification run (2026-12-10)

- `tests/test_calibration.py`: 25 tests OK. Hand fixtures: EX-21 constants and `ctx.hc` = ref_s12 constants on six
  charts, the W_blk floor at Custom H 5 / 4h / W_cal 20,000 (B_max 253), EX-18 OE50 (+0.040) and a weighted-PAV pool,
  EX-19 u(v), EX-20 K4 interval through `k4_half`, hiH / loH (current bar included, na skipped); resolution exactly
  H bars after issue, the issue bar outside the window, strict trade-through at equality (BSL and SSL), the 142
  statistics of four hand records and the OE50 + PAV shifts after them, frozen pDisp and the 0.99 clamp, b = 7 at
  d = 6; late at lag 401 vs kept at 400, HOLE on bars bar0+1..bar0+H only, late before HOLE, GAP kept; stride on τ
  (a 1-hour hole shifts the parity) and no issue before bar 513; role 1 = T_σ (R-64), candidate and pDisp checks
  counted; na prior skipped, na tercile → no tercile cell; block close at τ ≥ end and only after the FIFO head
  passed it (D2), window eviction at t − last > W_cal (D3), the full-ring hard guard; the gate wiring and read-API
  errors; (e′) off above 1h and (e) false on a na tercile; missing inputs raise; the four bit-identical real-window
  cross-checks above; M12's session bucket = F-45 through the engine (E0-E2) on NQ 1h and ES 5m across DST.
- Every `tests/test_*.py` file passes: calibration 25, engine scaffold 21, foundation 40, lifecycle 50, liquidity 65,
  ranking 46, signal 60, structure 40, htf 25, sessions 47, volatility 53, types 42, plus the untracked
  `test_sutr_forecast.py` 17 and `test_sutr_risk.py` 20 of another writer (present in the working tree, not mine).
- `tests/smoke_calibration.py`: E0-E15 on the first 2,000 bars of NQ 1h and ES 5m with every provider file that exists
  (inert stand-ins only for M20, M22, M23, which M21 does not read), each with a 1,500-bar prefix re-run (identical M21
  outputs on every shared engine bar), and to completion on S05, S19, S21, S22, S24, S30. Invariant violations: 0
  everywhere (drain, lag, late / HOLE status, y against a brute-force window, update ⇔ records, shifts = OE50 + PAV of
  the window sums, gate and read APIs, calN, issue schedule, ≤ 14 probes, one per (side, bucket), bucket of d, live
  state, one role-1 probe = T_σ and present whenever T_σ is in [0.25, 6] (R-64), pDisp = M17's, FIFO, pending bound,
  ring audit, record fields, prefix). Only operation counts and invariant counters are printed: no hit counts, window
  sums, shifts, deff or gate states, no pre-registered statistic.
