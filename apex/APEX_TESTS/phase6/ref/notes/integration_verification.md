# SUT-R integration: independent verification (Phase 6 preparation)

Role: independent verifier of the integration (`sutr_engine.py`, README, `notes/integration.md`, commit 9d86d98). I did
not write the integration. Preparation only: no pre-registered statistic (P6-M1, M2, M3, P1, F1, B1, R1, S1, VP-D)
was computed or looked at; no marker, tag, alert or outcome count was taken (the marker bar below is the first one
of a run, found with `next(...)`). Nothing under `APEX_ULTIMATE.pine`, `phase5/snapshots/`, `dol_engine.pine` or the
Pine harness outputs was opened. VALIDATION_PLAN.md was read, never edited.

## 1. Tests, plain runs, record contract

- Unit tests: 17 files, 685 tests, all pass, no skip (before the fix); after the fix 18 files, 689 tests, all pass
  (`tests/test_engine_verify.py` adds 4).
- `tests/run_plain.py --twice`, NQ 1h, ES 5m, BTC 1h (last 10,000 bars) and GC 1h, BALANCED and FAST (BTC FAST with
  `--prior none`): all OK, every M26 invariant counter 0, `invHits` 0 on the last bar, audit only the info keys
  (`pathChecked`, `coneChecked`), both runs identical. Digests equal the integrator's (NQ 7bab8f945524 /
  89d39f612007, ES 64db08688941 / 2811b9812d09, BTC d69842b06732 / 8a255198ef76, GC aab626efdad0 / b1e73997c529);
  operation counts equal the README table. After the fix NQ 1h BALANCED and ES 5m FAST were re-run: same digests
  (no non-engine bar carries the latch on these runs).
- README "The per-bar record" (113 rows) against `RECORD_FIELDS`: number, name, title, kind and step agree on every
  row (after the row 84 fix); 53 plots; the first 18 titles are ARCH §13.6's, in table order.

## 2. Independent recomputation (10 bars, 4 datasets)

Script: `$SP/verify_integ/recompute_bars.py` (scratchpad). Independent route: TR and Wilder RMA (F-01/F-02), atrE
(R-53), lvr and u (F-03), GAP and HOLE with the CME break template (F-06, R-25/R-60), dataOK, warm (513), tercile by
`percentrank(A/C, 500)` (F-19), shock age (F-20), session mask in the home zones with `zoneinfo` (F-23), D/W/M rolls
(CME trading day = NY date of t + 6 h; crypto UTC), PD levels, d = |P − C|/A (F-04), p0 with `math.erfc` (F-28),
RESEARCH logistic (F-29), OE50 display clamp with the recorded shift of the recomputed bucket (F-50), leading side
(F-31), the DS ring of η* over [t − 499, t] (F-33), the cone rings R_{H,g}, Hazen q10/q90 and live coverage
(F-37, F-38, F-42), M21 outcomes y = 1{max high(b0+1..b0+H) > P} (§10.1/§10.2), the sweep conditions (F-15) and the
marker permissions Q/V/C (ARCH §12). Only the raw bars (`refcommon.load`) are read.

| # | Dataset / bar | Kind | Result |
|---|---|---|---|
| 1 | NQ 1h 3006 (2025-09-24 02:00 ET) | London session open | 27 values OK (ATR family, flags, terc, shock age, sessIn 2, d/p0/pDisp/lead, DS 17/32 on a 933-entry ring) |
| 2 | NQ 1h 4010 (2025-11-24 18:00 ET) | CME day roll | 28 OK incl. PDH 24993.5, PDL 24361.75, pdT |
| 3 | NQ 1h 4490 (2025-12-25 18:00 ET) | HOLE (28 h gap, 26 h net of breaks) | 19 OK (holeBar 1, no target on either side) |
| 4 | NQ 1h 2512 | BSL sweep 7b (key (0, 94274, formT), P 23568.5) | 32 OK: P = high at formT, fractal pivot, no trade-through since insertion (2506), H > P and C > P at t, label NONE |
| 5 | NQ 1h FAST 1598 | first marker (side −1) | 36 OK: reason code na, side = lead, d in [0.25, 6], vState, shock age ≥ H/4, cone status, CRR′ < 0.05, stop and CRR′ plots = the side's plan |
| 6 | NQ 1h 4554 | cone coverage scored | 29 OK: q10H/q90H (Hazen), rangeQ10, covHat 0.68667 |
| 7 | NQ 1h 2003 | M21 resolution (4 probes) | 29 OK: n resolved, calN Δ 4, calK Δ 3 from the raw H-bar highs/lows, frozen pPrior/bucket/stride |
| 8 | ES 5m FAST 15000 | RESEARCH prior cell | 27 OK (pPrior exact to 1e-16, DS 62/46) |
| 9 | BTC 1h 8148 | UTC weekly roll | 27 OK (newMask D+W, sessIn Asia) |
| 10 | GC 1h 1001 | COMEX late bar | 27 OK (DS 13/80) |

Whole-run sweeps: holeBar on NQ, ES, BTC, GC and gapBar on NQ, BTC: 0 mismatches; sessIn and ATR14 on NQ: 0; cone q10H/q90H on
3,810 NORMAL/PROVISIONAL NQ bars and covHat on every NQ engine bar: 0. newMask D/W/M: my first (calendar) reading
flagged the first roll after the data start (NQ 142, ES 73, BTC 15, GC 77); ARCH §15 rule 3 / MATH F-26 define a new
period as a change of the request's own `time[1]`, which goes na → value on that roll, so it is not new (as
`sutr_htf` says). With that rule: 0 mismatches on all four datasets, and the NQ counts 275 / 55 / 12 equal README's.
p0 agrees with `math.erfc` to ≤ 6e-8 (SUT-R uses the Numerical Recipes erfc of F-28; expected).
Total 291 comparisons OK (281 at the 10 bars, 10 whole-run sweeps); the 2 DIFFs (the newMask sweeps) were my
reading, resolved above.

## 3. Schedule and read order

- `SCHEDULE` follows the ARCH §3.2 topological order (M02 → … → M26, M11/M15/M19 excluded); Phase A order M02, M01,
  M13, M12, M03, M08, M09, M10, M21; Phase B E0-E17 only on confirmed dataOK bars; live, Phase C and M26 after.
- Dynamic audit (`$SP/verify_integ/read_order_audit.py`, NQ 1h 1,500 bars, real-time last bar, provisional sweep):
  logging subclasses of `BarOutputs` and `EngineState`. No module read a same-bar output slot before its producer
  ran. Back-edge reads of later modules' state (t − 1): M06 → es.m04 (E-5), M06 → es.m17 (E-2; T± and rank at
  t − 1), M07 → es.m04 (the pool after M06's E3, E-5), Phase A → es.m09/es.m10 (E-6), the read API M17 → M21
  `f_shift` at E10 (E-1), live → es.m06/m17, Phase C → es.m20/m23/m25.
- **Open (ARCH documentation gap, no code change):** M04 → es.m17 at E6 (`sutr_liquidity._incumbents`: the budget
  trim never removes the incumbent targets T₊/T₋, DOL trim row / F-14) reads M17's choice of t − 1. It is the only
  causal reading (M17 runs at E10), but it is not one of ARCH §3.3's six edges ("no other back-edge exists").
  Request: ARCH §3.3 should list it (or E-2 should name M04 as well as M06).

## 4. Independence audit

`grep` of every file under `phase6/ref/` for `APEX_ULTIMATE`, `snapshots`, `dol_engine`, `.pine`, `pinets`,
`results`, `open(` and `read_`: only docstring mentions; the file reads are the data lab (`refcommon.load`), the
stress scenario JSONs and manifest (`_lower_loader`, tests), README (scaffold test) and `run_pinets.mjs` presets
(test_types; harness inputs, not outputs). The Phase 5 references imported (refcommon atr/cmp/data_path/highest/load/
lowest/percentrank/round/shift, ref_s3..ref_s15) read no forbidden path. Clean.

## 5. Stress suite

`run_stress_sutr.py --tag apex_py_verify` (three parallel `--only` groups): 56 / 56 scenarios ran to completion
(full run ok on all 56, prefix run ok on the 53 that have one, real-time replay S47 / S48 / S48b: 48 / 8 / 8 ticks
and the post bar ok), `_p invariant hits` 0 everywhere. Only ok / error and the invariant plot were read.

## 6. Defect fixed

- **`driftFired` recorded as EVENT** (`sutr_engine.RECORD_FIELDS`, README row 84). M21 exports `st.drift`, the F-51
  drift-audit latch (ref_s12 `drift_step`: "latched readout"); notes/calibration.md ECR-5 asked for PERSIST fields
  at E2, and every other ECR-5 field is PERSIST. As EVENT the record read 0 on every non-engine bar while the latch
  was on: on NQ 1h 1,000 bars with an unconfirmed last bar, bars 998 / 999 read 1 / 0 (after the fix 1 / 1).
  Fix: kind PERSIST (default 0 unchanged) and README row 84. Regression: `tests/test_engine_verify.py`
  (fails on the old kind, passes now).

## 7. Observations (no change)

- `tests/run_plain.py` op `m21DriftFired` counts engine bars on which the latch is ON, not the times it fired
  (NQ 1h 5,336 bars); the name reads like an event count. It is not in README's operation table.
- The M04 → M17 t − 1 read (section 3) is the one ARCH item this verification adds.
