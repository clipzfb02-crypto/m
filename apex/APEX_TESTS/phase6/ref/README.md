# SUT-R: the independent Python implementation of APEX (Phase 6)

SUT-R is the second system under test of VALIDATION_PLAN §1.1: a Python implementation of ARCH §3-§14
(`apex/APEX_ARCHITECTURE.md`). Phase 6 uses it for two things:

1. **Multi-year statistics.** P6-M1, M2, P1, F1, B1 and VP-D need histories that PineTS cannot run in reasonable time
   (NQL 2022-2025, BTC 2017-2026, all CME files). SUT-R runs them.
2. **Parity (AC-3).** SUT-R's use for those statistics is valid only while it matches SUT-P (`APEX_ULTIMATE.pine` under
   PineTS 0.13.1) on every dataset both systems can run, under the contract of VALIDATION_PLAN §1.2 (below).

**Status: integrated, rulings applied; R-106 output set since 2026-12-18 ("R-106 output set" below); the shown-target
hold of R-142 … R-150 since 2026-12-22 (`SUTR_VERSION` 1.3-r142, "R-142 hold" below), with M22 / M23 off by default
(G13).** The integration rulings (ARCH §20.2
R-70…R-92, VALIDATION_PLAN DEV-51) are applied: F-1 … F-22 of `notes/rulings.md`, with the readings and the Phase 6
completeness review in `notes/followups.md`. Every provider file exists. A PLAIN run (every
module from its SUT-R file, no stand-ins) executes Phase A, E0-E17, the live section, Phase C, the alerts, the
drawings and the end-of-run audit. On every data-lab run below (NQ 1h full, ES 5m full, NQ 5m 25,000 bars, BTC 1h
last 10,000, GC 1h; FAST and BALANCED; ARCH prior cell and NONE) it completed with every M26 invariant counter 0 and a
clean audit. Every repeated run gave a bit-identical record. All 56 stress scenarios ran to completion (C1) with the
invariant counters 0 (re-run after the rulings follow-ups: same result). 36 input combinations (the Phase 6 variants of
VALIDATION_PLAN §4.1, the styles, FAST / BALANCED, both prior modes) ran on three files without an exception or an
invariant hit. The R-67 native start-point export (ARCH §20.2 R-93, record rows 115-133) and ECR-1's later-start
option (`skip`) are in since 2026-12-11 ("R-67 start-point export and later start" below). R-72's comparison switch now reaches every module with a float operator (21
keys, `sutr_engine.RAW_COMPARE`), and `tests/run_plain.py --digest-only` runs BTC 5m from 2017 in bounded memory. Open
for Phase 6 (`notes/followups.md` §4): the probe titles and the probe's flattened R-93 / R-94 export (S20). Critic
round 2 (2026-12-11) added the R-94 native export (rows 134-137), `run_plain.py --dump`, the same-print window
[wT0, wT1), the last R-72 sites, and the checker's DEV-53 ring class. A module whose file were missing would
still raise `NotImplementedError` naming the module, its file and the exact signature: SUT-R never returns
placeholder values. The integration record (change requests applied or open, the runs, the consolidated list of open
ARCH ambiguities) is `notes/integration.md`; each group's detailed record stays in its own `notes/*.md`. No
pre-registered statistic (P6-M1, M2, M3, P1, F1, B1, R1, S1, VP-D) has been computed from SUT-R.

## Independence rule (VALIDATION_PLAN §1.1, hard rule)

- Write from ARCH, `apex/APEX_MATHEMATICS.md`, the DOL / FORECASTING / FEATURE_REGISTRY specifications and the maths.
- **Never open or read** `apex/APEX_ULTIMATE.pine`, `apex/APEX_TESTS/phase5/snapshots/` or `indicators/dol_engine.pine`.
- The Phase 5 Python references in `apex/APEX_TESTS/phase5/ref/` (also written from ARCH) may be imported or adapted;
  so may `apex/APEX_TESTS/math/apex_math_reference.py`. The harness files (`apex/validation/pine/run_pinets.mjs`,
  `apex/validation/stress/`) may be read for interfaces and presets.
- A disagreement with SUT-P is triaged against ARCH; neither side is copied into the other. Where ARCH is silent or
  self-contradictory, the module writer records it under "Open items" below (class (d) of §1.2) and picks the reading
  stated there, never the one that happens to match the Pine output.

## Files

| File | Content | Written by |
|---|---|---|
| `sutr_types.py` | na and rounding helpers; module catalogue; every state model of ARCH §6.2-§6.3 as `IntEnum`; reason codes N0-N19; alert classes; RC_* bits; ARCH constants with sources; `Inputs` (§17.5); horizon constants (§17.3, §10.4 with RT_pine); harness symbol presets; the UDTs of §6.1 (`Liq`, `Watch`, `Region`, `Zone`, `Ext`, `Probe`, `Trade`, `Scen`, `Marker`, `Feat`, `QBuf`); per-module state containers and per-bar outputs; `RunContext`, `BarView` | architect; additive follow-ups after the rulings |
| `sutr_engine.py` | provider registry (`PROVIDERS`), the schedule (`SCHEDULE`), the bar loop (`Engine`), the per-bar record (`RECORD_FIELDS`), `run()`, `build_context` (data-lab lower TF, template check), the end-of-run audit hook | architect (scaffold); integrator (wiring, record fields, audit) |
| `apex_ref.py` | the entry point VALIDATION_PLAN §1.1/§4.1 name (`--module apex_ref`); re-exports `run` | architect |
| `run_stress_sutr.py` | runs `apex/validation/stress/run_python_ref.py` with this directory on `sys.path` | architect |
| `sutr_liquidity.py`, `sutr_lifecycle.py`, `sutr_ranking.py`, `sutr_signal.py` | M04/M05/M07, M06, M17 (+ M21 `f_pPrior`), M23 and M24 | module writers; integration fixes (M06 invariant 2, N6, `m17_prior_cell`) by the integrator |
| `sutr_foundation.py` (M01, M02), `sutr_htf.py` (M13), `sutr_sessions.py` (M12, M14), `sutr_structure.py` (M03, M08, M18), `sutr_volatility.py` (M09, M10, M16), `sutr_forecast.py` (M20), `sutr_calibration.py` (M21), `sutr_risk.py` (M22), `sutr_visual.py` (M25), `sutr_debug.py` (M26) | the remaining modules, assembled from the Phase 5 references | provider writers (foundation, sessions_htf, structure, volatility, forecast_risk, calibration, visual_debug groups), each checked by an independent verifier; integration fix (Manual costs) by the integrator |
| `notes/<group>.md` | per group: what the file implements, the readings chosen for ARCH ambiguities, interface gaps, change requests, NotImplemented items, the verification | provider writers and verifiers |
| `notes/integration.md` | change requests applied or open, the integration readings, the dataset and stress runs, the consolidated list of open ARCH ambiguities | integrator |
| `tests/test_types.py`, `tests/test_engine_scaffold.py` | unit tests of the types and of the schedule (stdlib `unittest`) | architect |
| `tests/test_<file>.py` for every provider file (`test_liquidity`, `test_lifecycle`, `test_ranking`, `test_signal`, `test_foundation`, `test_structure`, `test_calibration`, `test_sutr_htf`, `test_sutr_sessions`, `test_sutr_volatility`, `test_sutr_forecast`, `test_sutr_risk`, `test_sutr_visual`, `test_sutr_debug`) | unit tests with hand-computed fixtures | module and provider writers |
| `tests/smoke_*.py` | smoke runs on short real windows with labelled stand-ins (operation counts and invariants only); `--plain` runs the same checks with every real provider | module and provider writers; `--plain` by the integrator |
| `tests/run_plain.py` | one PLAIN run on a data-lab window: operation counts, invariant counters, audit, runtime per bar, determinism digest (`--twice`); `--digest-only` / `--stream-dir` stream the record to disk in chunks (`StreamEngine`, bounded memory); `--dump PATH` writes the start-point checker's input | integrator; streaming: R-72 group C; `--dump`: critic round 2 (2026-12-11) |
| `tests/test_engine_plain.py` | unit test: a 500-bar PLAIN run on NQ 1h completes, has every record field and plot, invariants 0, deterministic; the R-72 registry (`RAW_COMPARE` lists and reaches every switched module; the pre-round-2 digest class is retired); the streamed record and `--digest-only` give the in-memory digest | integrator; registry and streaming: R-72 group C |
| `tests/test_r67_export.py` | unit tests of the R-67 / R-93 start-point export (M04 windows and decision records, M17 selection inputs and near sets, the engine record fields, overflow) and of ECR-1's later start on synthetic series (first-bar semantics, ATR seeding, M13 history against ref_s4's native `history`) | R-67 export writer (2026-12-11) |
| `tests/test_r94_export.py` | unit tests of the R-94 native export (η*, ETA50; the reference brute force over η* reproduces DS), `run_plain.py --dump`, and the checker's C1 / C2 on SUT-R runs of a synthetic walk | critic round 2 (2026-12-11) |
| `tests/test_engine_verify.py` | regression tests of the integration verification (`notes/integration_verification.md`): a 1,000-bar PLAIN run on NQ 1h with an unconfirmed last bar, checked against ARCH values recomputed in the test (drift latch carried, ECR-5 fields PERSIST, first period roll not new, ATR and sessions) | integration verifier |
| `tests/test_r106_engine.py` | unit tests of the R-106 output set (G4, 2026-12-18): the 14 plots and the legacy fields, the R-19 hold against VALIDATION_PLAN DEV-56 clause (iii) (synthetic and 800 NQ 1h bars), F-31 `leadSide`, the shown-target probes, the dqCode slots, the M20 / M21 probes, R-111, R-113, F-53 `k4Half` | Phase 6 tool builder (G4) |
| `sutr_hold.py` | the R-148 / R-150 export of the shown-target hold: the "t5 …" plots, the per-bar `hold` tuple, the RUN.json of `phase5/tools/dol_hold_eval.py`, the packed-key and near-set titles of `tools/hold_replay.py` | Phase 6 tool builder (SUT-R hold, 2026-12-22) |
| `tests/test_hold.py`, `tests/hold_proof.py` | unit tests of the hold (each step, options, texts, export, both replays on 1,500 synthetic bars) and the DEV-74 proof runner with its planted controls | Phase 6 tool builder (SUT-R hold, 2026-12-22) |
| `sutr_vpdx.py` | the vpd exports (TASK SUTR-X, 2026-12-18): per-probe O5 records, per-object M06 lifecycle rows, session levels with EXACT/APPROX and the R7 coverage (k, r7From), the per-bar first-touch triple, the M20 k = H ring push log, `m17_prior_cell`; an engine mixin that only reads, output under `out["vpdx"]` (section "vpd exports" below) | Phase 6 tool builder (SUTR-X) |
| `tests/test_vpc3_export.py` | unit tests of the parity export: VP-C3 sets, X-PAR probe fields, VP-R7 request values, against the candles or the engine state after M17 | SUT-R |
| `tests/test_vpdx_export.py` | unit tests of the vpd exports on a synthetic walk: digest invariance (whole and per field, in memory and streamed), probe bookkeeping, lifecycle rows = the engine's M06 event log, bar fields, the dump keys, the stream directory read back and read by `vpd.load_run` | Phase 6 tool builder (SUTR-X) |

## How to run

```bash
PY=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/apexvenv/bin/python   # Python 3.13, numpy, pandas
$PY -I apex/APEX_TESTS/phase6/ref/tests/test_types.py -v
$PY -I apex/APEX_TESTS/phase6/ref/tests/test_engine_scaffold.py -v
$PY -I apex/APEX_TESTS/phase6/ref/tests/test_engine_plain.py -v     # 500-bar PLAIN run, record, invariants, determinism
$PY -I apex/APEX_TESTS/phase6/ref/tests/test_r67_export.py -v       # R-67 export + later start (synthetic series only)
$PY -I apex/APEX_TESTS/phase6/ref/tests/test_hold.py -v             # the R-142 hold, its export and both replays (synthetic)
$PY -I apex/APEX_TESTS/phase6/ref/tests/test_hold_verify.py -v      # the hold recomputed from the pool, no export read (synthetic, 3-4 min)
$PY -I apex/APEX_TESTS/phase6/ref/tests/test_r94_export.py -v       # R-94 export, --dump, ring C1/C2 (synthetic only)
$PY -I apex/APEX_TESTS/phase6/ref/tests/test_r106_engine.py -v      # R-106 plots, hold, probes, R-111, R-113 (NQ 1h 800 bars)
for f in apex/APEX_TESTS/phase6/ref/tests/test_*.py; do $PY -I $f || echo "FAILED $f"; done   # every unit test

# smokes: labelled stand-ins by default, every real provider with --plain
$PY -I apex/APEX_TESTS/phase6/ref/tests/smoke_ranking.py            # E0-E10 on 2,000 NQ 1h bars (stand-ins upstream)
$PY -I apex/APEX_TESTS/phase6/ref/tests/smoke_ranking.py --plain    # the same checks, no stand-ins

# PLAIN runs on the data lab (operation counts, invariants, audit, ms per bar; --twice = determinism)
nice -n 10 $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data NQ_1h --mode BALANCED --twice
nice -n 10 $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data NQL_5m --symbol NQ --last 25000 --mode FAST
nice -n 10 $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data BTC_1h --last 10000 --prior none --json out.json
nice -n 10 $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data NQ_1h --last 2000 --lower 5=NQ_5m   # R7 intrabars

# long runs in bounded memory: the record is streamed to disk in chunks of 4,096 bars per field (StreamEngine), the
# digest is computed from the chunks (bit-identical to the in-memory digest), the temporary directory is deleted
# (--digest-only) or kept with a manifest (--stream-dir DIR; tests/run_plain.read_stream(DIR) reads it back).
# --since YYYY-MM-DD cuts the file at a UTC date. The summary's "records" says memory / stream.
nice -n 10 $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data BTC_5m --since 2017-01-01 --digest-only --json out.json
nice -n 10 $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data ES_5m --stream-dir /path/to/dir

# the long registry proof (test_engine_plain.py TestRawComparePreRound2) is retired: see "Tests"

# one run from Python
$PY -I -c "import sys; sys.path.insert(0, 'apex/APEX_TESTS/phase6/ref'); import sutr_engine as E; \
           import json; c = json.load(open('apex/validation/stress/out/S01_lowvol_synth.json')); \
           out = E.run(c, {'symbol': 'NQ', 'tf': '60'}); print(out['meta']['audit'])"

# a real window through apexdata / refcommon (DataFrame with time, open, high, low, close, volume)
#   out = E.run_df(df, 'ES', '5', scenario={'m17_prior_cell': 'none'})

# ECR-1 later start s: the run starts at candle s as if it were the chart's first bar (bar_index 0, every chart
# series seeded there); only M13's request.security series see candles [0, s) (run_pinets.mjs --skip semantics).
# Output bar j = candle s + j; meta['skip'], meta['firstTime'].
#   out = E.run_df(df, 'NQ', '60', skip=1000)          # or scenario={'skip': 1000}
# VALIDATION_PLAN: never compare a later-start run with a full run on real data (P6-S1 / VP-R3) outside the
# pre-registered evaluation; tests/test_r67_export.py does it on synthetic series only.

# the start-point checker's input (critic round 2): --dump writes records + meta (skip, dsCount, version) + the
# run's own OHLC; then tools/start_point_check.py full.json.gz later.json.gz --ring on (Phase 6 only).
#   nice -n 10 $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data NQ_1h --dump full.json.gz
#   nice -n 10 $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data NQ_1h --later-start 5000 --dump later.json.gz

# the stress suite (VALIDATION_PLAN §4.1); any exception is recorded as a C1 failure of the scenario
nice -n 10 $PY -I apex/APEX_TESTS/phase6/ref/run_stress_sutr.py --tag apex_py            # all 56 (about 12 min as 3 parallel --only parts)
$PY -I apex/APEX_TESTS/phase6/ref/run_stress_sutr.py --tag apex_py --only S01
```

Scenario keys SUT-R reads besides `tf`, `symbol`, `symbol_info`, `inputs`, `events`, `lower`: `chart_is_standard`
(R-47), the R-72 comparison switches (`"tv9"` default / `"raw"`), one per module with a float operator:
`m01_compare` … `m10_compare`, `m13_compare`, `m17_compare` and `m17_ds_count`, `m18_compare`, `m20_compare` …
`m26_compare` (21 keys; `sutr_engine.R72_KEYS` maps each key to its module and `sutr_engine.RAW_COMPARE` sets them all
to `"raw"`, the DEV-51 class (c) re-run; an invalid value raises `ValueError` naming the key), the other ranking options of
`sutr_ranking.OPTIONS`, and `m17_prior_cell` (`"arch"` = ARCH §8.2's cell, default; `"none"` = the NONE cell p0 on
every bar, the "prior with vs without" ablation), `skip` (ECR-1 later start, see above), `m17_hold` (`"r142"`
default / `"r19"`) and `legacy_m22_m23` (default false: M22 / M23 do not run; "R-142 hold" below), and the R-93 export caps
`r67_near_k` / `r67_dec_m` (defaults `sutr_engine.R67_NEAR_K` = 40, `R67_DEC_M` = 16; tests lower them to force an
overflow). `lower` entries are
`{"tf": "5", "json": <file>}` (stress scenarios) or `{"tf": "5", "data": ["NQ", "5m"]}` / `"NQ_5m"` (data lab, cut
to the chart's time range).

`python -I` ignores `PYTHONPATH`: every script inserts its own `sys.path` entries.

## Execution model (ARCH §3-§4)

`run(candles, scenario=None, confirmed=True, *, inputs=None, providers=None, ref_dir=None, upto=None, trace=None)`:

1. **Context.** `build_context` reads the candles (harness list of dicts with `openTime`/`closeTime`, or a DataFrame
   with `time`), the chart TF (`scenario['tf']`, else inferred), `syminfo` (run_pinets.mjs preset of
   `scenario['symbol']`, default NQ, overlaid with `scenario['symbol_info']`), the inputs (ARCH §17.5 defaults,
   overridden by `scenario['inputs']` and `inputs`, by field name or ARCH title), H (`resolve_horizon`) and the
   horizon constants (`derive_constants`).
2. **`var` initialisation.** `init_mNN(ctx)` for every module in schedule order; the result is `es.mNN`
   (`EngineState`).
3. **Phase A (ARCH §4.1).** `series_mNN(ctx)` returns whole-run causal arrays (value i depends on bars 0..i only), in
   the order M02, M01, M13, M12, M03, M08, M09, M10, M21. Every series name has one owner (ARCH principle 9; the engine
   refuses a second owner). The engine requires `tr, atr14, atr100, atr200, atrE, lvr, uBl` (M02),
   `dataOK, warm, gapBar, holeBar` (M01), `m09_terc` (M09: the tercile M20 reads at past origins and M21's clause (e)
   reads at E2) and `hiH, loH` (M21). Series that read `var` tables of bar t−1 (edge E-6:
   the deseasonalised TR ratio, its RMA14 and percentrank, RVOL) come from `pre_bar_m09` / `pre_bar_m10`, called at
   the start of each bar before the engine.
4. **Phase B (ARCH §4.2)** when `barstate.isconfirmed and dataOK` (`dataOK` excludes the warm-up, RT_pine): the call
   sites of `Engine._engine_bar`, one per module, in the order of the schedule below. A module reads same-bar outputs
   of earlier modules from `bo` (`BarOutputs`, In(t)) and anything older from `es` (`EngineState`, In(t−1)); it
   mutates its own state only, except the ownership splits ARCH declares (M06 writes the price-event states of `Liq`
   objects in M04's `lqPool`; M17 writes the derived state 4 ↔ 5 and its caches; edges E-2 and E-5). Each output is
   type-checked against `sutr_types` (`ContractError` otherwise).
5. **Live section (ARCH §4.3 V5).** On an unconfirmed bar with "Provisional sweep tag and alert" ON: `live_m06`
   (state 7a, never written to state) and `live_m24` (the `PROVISIONAL` alert, `once_per_bar`). Nothing else runs on
   an unconfirmed bar.
6. **Phase C (ARCH §4.3).** V1 (`v1_m25`) at `islastconfirmedhistory or (islast and isconfirmed)`; V2-V3 (`v23_m25`)
   at `islast`; `drawings_m25` once at the end for the end-of-run object sets; then, on a full run, `audit_m26` (the
   X-PATH / X-CAPS audit of the objects left; trace step "end"), stored in `meta['audit']`.
7. **Record.** After each bar, one value per field of `RECORD_FIELDS` (below).

`upto='E6'` (for example) runs Phase B only through that step and returns only the record fields produced by then:
a partial assembly for module writers, flagged in `meta['upto']`, never a full run. `trace=[]` receives
`(bar, step, module, function)` for every call.

### Phase B schedule (ARCH §3.2 topological order; §4.2 steps)

| Step | Module | Call | `bo` slot | Output type |
|---|---|---|---|---|
| E0 | M02 | `step_m02` | m02 | M02Out |
| E0 | M01 | `step_m01` | m01 | M01Out |
| E1 | M13 | `step_m13` | m13 | M13Out |
| E1 | M12 | `step_m12` | m12 | M12Out |
| E1 | M14 | `step_m14` | m14 | M14Out |
| E2 | M21 | `resolve_m21` | m21r | M21ResolveOut |
| E3 | M06 | `step_m06` | m06 | M06Out |
| E4 | M03 | `step_m03` | m03 | M03Out |
| E5 | M07 | `step_m07` | m07 | M07Out |
| E6 | M04 | `step_m04` | m04 | M04Out |
| E7 | M05 | `step_m05` | m05 | M05Out |
| E8 | M08 | `step_m08` | m08 | M08Out |
| E8 | M09 | `step_m09` | m09 | M09Out |
| E8 | M10 | `step_m10` | m10 | M10Out |
| E8 | M11 | `(excluded)` | m11 | Excluded |
| E9 | M16 | `step_m16` | m16 | M16Out |
| E9 | M15 | `(excluded)` | m15 | Excluded |
| E10 | M17 | `step_m17` | m17 | M17Out |
| E11 | M18 | `step_m18` | m18 | M18Out |
| E11 | M19 | `(excluded)` | m19 | Excluded |
| E12 | M20 | `step_m20` | m20 | M20Out |
| E13 | M22 | `step_m22` | m22 | M22Out |
| E14 | M23 | `step_m23` | m23 | M23Out |
| E15 | M21 | `issue_m21` | m21i | M21IssueOut |
| E16 | M24 | `step_m24` | m24 | M24Out |
| E16 | M25 | `events_m25` | — | None |
| E17 | M26 | `step_m26` | m26 | M26Out |

M11, M15 and M19 are excluded (see "Scope"); their call sites set an `Excluded` sentinel whose attribute access
raises, so a consumer that tries to read them fails loudly. V4 (marker and outcome-tag label pools at the event bar)
runs inside the engine right after M24, as ARCH §3.2 states for M25's label pools.

## Module map

| Module | Name | Step | File | Written by | Phase 5 reference it may import or adapt |
|---|---|---|---|---|---|
| M01 | Data Integrity | E0 | `sutr_foundation.py` | provider writer (foundation) | ref_s3_atr.py (gap_bar, data_ok, warm_flag), ref_s6_sessions.py (break_calendar, trading_time, parse_events); hole_flags / cost_state / integrity window adapted from ref_s6, ref_s11, ref_s13 |
| M02 | Instrument Normalisation | E0 | `sutr_foundation.py` | provider writer (foundation) | ref_s3_atr.py (m02_series; atrE through `sutr_types.atr_e`, R-53) |
| M03 | Market Structure | E4 | `sutr_structure.py` | provider writer (structure) | ref_s5_structure.py (E7 pivots and machines, imported and adapted bar by bar) |
| M04 | Liquidity Database | E6 | `sutr_liquidity.py` | module writer (liquidity) | none (S7 has no Phase 5 reference; from ARCH §3.1 row 04, DOL §3) |
| M05 | Liquidity Clustering | E7 | `sutr_liquidity.py` | module writer (liquidity) | none (from ARCH §3.1 row 05, DOL §4.3) |
| M06 | Liquidity Lifecycle | E3 | `sutr_lifecycle.py` | module writer (lifecycle) | none (S8 has no Phase 5 reference; from ARCH §6.2 and DOL §5) |
| M07 | Imbalance Engine | E5 | `sutr_liquidity.py` | module writer (liquidity) | none (S7 has no Phase 5 reference; from ARCH §3.1 row 07, DOL §3.1) |
| M08 | Trend Engine | E8 | `sutr_structure.py` | provider writer (structure) | ref_s5_structure.py (ER20 hysteresis) |
| M09 | Volatility Engine | E8 | `sutr_volatility.py` | provider writer (volatility) | ref_s9_vol.py (slot tables, Hys-B, shock, tercile; ref_s6 slot index) |
| M10 | Volume Engine | E8 | `sutr_volatility.py` | provider writer (volatility) | ref_s9_vol.py (wV, RVOL slot table) |
| M11 | Auction Engine (OPTIONAL-OFF) | E8 | excluded | — | — (OPTIONAL-OFF auction context; no consumer in the parity contract) |
| M12 | Session Engine | E1 | `sutr_sessions.py` | provider writer (sessions_htf) | ref_s6_sessions.py (templates, R7 aggregation, slots, break calendar) |
| M13 | Higher-Timeframe Engine | E1 | `sutr_htf.py` | provider writer (sessions_htf) | ref_s4_htf_levels.py (new_period, `[1]` + lookahead_on aggregation), ref_s5_structure.py (HTF pivots) |
| M14 | Intermarket & Events | E1 | `sutr_sessions.py` | provider writer (sessions_htf) | ref_s6_sessions.py (parse_events, event_state) |
| M15 | Feature Registry | E9 | excluded | — | — (feature-registry snapshot feeds only M25 tables and M26) |
| M16 | Regime Engine | E9 | `sutr_volatility.py` | provider writer (volatility) | ref_s9_vol.py (regimeChg) |
| M17 | DOL Ranking | E10 | `sutr_ranking.py` | module writer (ranking) | ref_s10_prior.py (f_p0, eta_research, f_pPrior, f_eta, eta50, race_triple, count_le, ds_round) |
| M18 | Directional Engine | E11 | `sutr_structure.py` | provider writer (structure) | ref_s5_structure.py (structure state), MATH F-27 (A_c, n_eff) |
| M19 | Setup Engine | E11 | excluded | — | — (setup tags are display only; their M25 labels are outside the parity set) |
| M20 | Forecast Engine | E12 | `sutr_forecast.py` | provider writer (forecast_risk) | ref_s11_cone.py (cone rings, caps, coverage, status texts) |
| M21 | Calibration Engine | E2, E15 | `sutr_calibration.py` | provider writer (calibration) | ref_s12_calib.py (probe ring, blocks, gate clauses, PAV, drift; D1-D13 per R-40) |
| M22 | Risk Assessment | E13 | `sutr_risk.py` | provider writer (forecast_risk) | ref_s13_risk.py (stop, cost model, breaks_for_plan, CRR / CRR′ / CMR) |
| M23 | Signal Engine | E14 | `sutr_signal.py` | module writer (signal) | ref_s15_o7.py (O7 fill rules D1-D3; re-implemented bar by bar) |
| M24 | Alert Engine | E16 | `sutr_signal.py` | module writer (signal) | none (from ARCH §14) |
| M25 | Visual Engine | E16 | `sutr_visual.py` | provider writer (visual_debug) | none (from ARCH §13, §4.3) |
| M26 | Debug & Diagnostics | E17 | `sutr_debug.py` | provider writer (visual_debug) | none (from ARCH §6.2, DOL §5.5, VALIDATION_PLAN X-*) |

## Function signatures the provider files must implement

Common contract for every function below:
- `ctx: RunContext` (run constants, inputs, symbol, H and `ctx.hc`, OHLCV arrays, `ctx.series`, `ctx.api(module,
  name)` for read APIs, `ctx.lower(tf)` for lower-TF candles shipped with a stress scenario or named from the data
  lab); `es: EngineState`;
  `bar: BarView` (`bar.i`, `bar.open/high/low/close/volume`, `bar.time`, `bar.timeClose`, `bar.tau`,
  `bar.s(name, k)` = Phase A series `name[k]`); `bo: BarOutputs` (this bar's outputs of the modules already run).
- Return exactly the declared type (a subclass with extra fields is allowed; declared fields are never removed or
  renamed). Never return a placeholder: a feature that is not implemented raises `NotImplementedError` naming it.
- Pine semantics: na is `NaN` (floats) or `None` (ints, objects); `pine_round` = floor(x + 0.5); `tau` for every
  modulo rule (never `bar_index % n`, ARCH principle 6); comparisons and tick rounding as MATH §0.3. Keys are
  `(kind, keyTk, formT)` (`Liq.key()`), never the run-local `id`.
- Determinism: no wall clock, no randomness except the F-65 placebo hash; iteration order of every collection is the
  ARCH order (insertion order, or the stated sort with its tie rule).

### `sutr_liquidity.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M07 | `init_m07(ctx: RunContext) -> M07State` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m07 |
| M07 | `step_m07(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M07Out` | engine | E5: FVG detect, void merge, mitigation crop, FVG -> iFVG; candidates for M04 |
| M04 | `init_m04(ctx: RunContext) -> M04State` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m04 |
| M04 | `step_m04(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M04Out` | engine | E6: inserts, merge at creation, arrival guards (E-5), re-entry, parking, ejection, budget trim |
| M05 | `init_m05(ctx: RunContext) -> M05State` | engine, optional | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m05 |
| M05 | `step_m05(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M05Out` | engine | E7: per-side sort; bounded-span regions; attributes |

### `sutr_lifecycle.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M06 | `init_m06(ctx: RunContext) -> M06State` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m06 |
| M06 | `step_m06(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M06Out` | engine | E3: HOLE segment break first, then the lifecycle on lqPool and lqWatch as of t-1 |
| M06 | `live_m06(ctx: RunContext, es: EngineState, bar: BarView) -> M06Live` | engine, optional | unconfirmed bars only, when the provisional-sweep input is on; never writes state |

### `sutr_ranking.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M21 | `f_pPrior(ctx: RunContext, d: float, lvr: float, H: int) -> Tuple[float, int]` | read API (`ctx.api`) | read API (ARCH §3.1 row 21): the K3 prior and its PriorCell (ARCH §8.2: RESEARCH curve or p0); provided by sutr_ranking.py, its first caller (M17 at E10), adapting the S10 prior reference |
| M17 | `init_m17(ctx: RunContext) -> M17State` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m17 |
| M17 | `step_m17(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M17Out` | engine | E10: d, pPrior, ranks, challenger, leading side, Approaching, DS ring, ETA50 |

### `sutr_signal.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M23 | `init_m23(ctx: RunContext) -> M23State` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m23 |
| M23 | `step_m23(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M23Out` | engine | E14: scenario and ledger resolution, BALANCED confirmation, Q predicates, markers, reason code, placebo and mirror opens |
| M24 | `init_m24(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m24 |
| M24 | `step_m24(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M24Out` | engine | E16: event flags, dedupe keys, the bundled message |
| M24 | `live_m24(ctx: RunContext, es: EngineState, bar: BarView, live: M06Live) -> List[AlertEvent]` | engine, optional | the opt-in provisional sweep alert (alert() only, once_per_bar, 'PROVISIONAL') |

### `sutr_foundation.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M02 | `series_m02(ctx: RunContext) -> Dict[str, np.ndarray]` | engine | Phase A: tr, atr14, atr100, atr200, atrE, lvr, uBl (MATH F-01..F-03) |
| M02 | `step_m02(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M02Out` | engine | E0: binds the bar's units |
| M01 | `series_m01(ctx: RunContext) -> Dict[str, np.ndarray]` | engine | Phase A: dataOK, warm, gapBar, holeBar (ARCH §4.2 E0; RT_pine P-15/P-20) |
| M01 | `init_m01(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m01 |
| M01 | `step_m01(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M01Out` | engine | E0: dq states, warm-up counter text, integrity ring |

### `sutr_htf.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M13 | `series_m13(ctx: RunContext) -> Dict[str, np.ndarray]` | engine | Phase A: the eight requests of ARCH §16.1, aggregated as run_pinets.mjs --agg session |
| M13 | `init_m13(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m13 |
| M13 | `step_m13(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M13Out` | engine | E1: new-period flags from time[1]; q_k; D/W/M levels; HTF pivots and FVGs |

### `sutr_sessions.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M12 | `series_m12(ctx: RunContext) -> Dict[str, np.ndarray]` | engine, optional | Phase A: sessIn, session H/L finalisations per instance (m12_fin*), slotIdx, thinWin, the break plan (brkN, brkK1-3, brkT1-3) |
| M12 | `init_m12(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m12 |
| M12 | `step_m12(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M12Out` | engine | E1: session trackers finalise at the containing bar; slots; scheduled breaks |
| M14 | `init_m14(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m14 |
| M14 | `step_m14(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M14Out` | engine | E1: event state for t, the entry bar(s) and (t, t + H] |

### `sutr_structure.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M03 | `series_m03(ctx: RunContext) -> Dict[str, np.ndarray]` | engine | Phase A: the p = 3 and p = 5 fractal pivots in MATH F-08's form |
| M03 | `init_m03(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m03 |
| M03 | `step_m03(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M03Out` | engine | E4: confirm pivots; close-rule events; protH/protL; range box; EQ marks |
| M08 | `series_m08(ctx: RunContext) -> Dict[str, np.ndarray]` | engine, optional | Phase A: ER20 inputs |
| M08 | `init_m08(ctx: RunContext) -> Any` | engine, optional | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m08 |
| M08 | `step_m08(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M08Out` | engine | E8: ER hysteresis (descriptive, weight 0) |
| M18 | `step_m18(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M18Out` | engine | E11: structure state; A_c |

### `sutr_volatility.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M09 | `series_m09(ctx: RunContext) -> Dict[str, np.ndarray]` | engine, optional | Phase A series that do not read the slot tables |
| M09 | `pre_bar_m09(ctx: RunContext, es: EngineState, bar: BarView) -> Dict[str, float]` | engine, optional | Phase A of bar t reading the slot tables as of t-1 (edge E-6): pct_ds, its RMA14, percentrank |
| M09 | `init_m09(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m09 |
| M09 | `step_m09(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M09Out` | engine | E8: TR slot update; Hys-B; shock clock; tercile |
| M10 | `series_m10(ctx: RunContext) -> Dict[str, np.ndarray]` | engine, optional |  |
| M10 | `pre_bar_m10(ctx: RunContext, es: EngineState, bar: BarView) -> Dict[str, float]` | engine, optional | Phase A RVOL from the t-1 table (E-6) |
| M10 | `init_m10(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m10 |
| M10 | `step_m10(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M10Out` | engine | E8: volume trust and slot table |
| M16 | `init_m16(ctx: RunContext) -> Any` | engine, optional | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m16 |
| M16 | `step_m16(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M16Out` | engine | E9: regime label |

### `sutr_forecast.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M20 | `init_m20(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m20 |
| M20 | `step_m20(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M20Out` | engine | E12: cone ring appends, k = H mirror, coverage, FQS, EM_H |

M25 draws the cone from M20's state, not its output: `es.m20` is `M20StateX` and its `rings`, `anchors` and `H` are part
of the contract (visual_debug IG-4, ECR-V6).

### `sutr_calibration.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M21 | `series_m21(ctx: RunContext) -> Dict[str, np.ndarray]` | engine | Phase A: hiH = ta.highest(high, H), loH = ta.lowest(low, H) |
| M21 | `init_m21(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m21 |
| M21 | `resolve_m21(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M21ResolveOut` | engine | E2 |
| M21 | `issue_m21(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M21IssueOut` | engine | E15 |
| M21 | `f_shift(es: EngineState, outcome: int, b: int) -> float` | read API (`ctx.api`) | read API (edge E-1): OE50 shift of bucket b after PAV, as of the resolutions applied at E2 |
| M21 | `f_isK4(es: EngineState, outcome: int) -> bool` | read API (`ctx.api`) | read API: gate ON |
| M21 | `k4_half(es: EngineState, outcome: int, b: int, p: float) -> float` | read API (`ctx.api`) | read API: K4 interval half-width max(5 pp, 1.96 sqrt(deff p (1-p) / n_b)) at the displayed p (MATH F-53; calibration ECR-2) |

### `sutr_risk.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M22 | `init_m22(ctx: RunContext) -> Any` | engine, optional | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m22 |
| M22 | `step_m22(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M22Out` | engine | E13: stop per side, costs, CRR, CRR', CMR, RR, BE, drag, tradeState |
| M22 | `f_crrP(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs, side: int, S: float, D: float) -> float` | read API (`ctx.api`) | read API (M23 placebo permission, ARCH §12.8, MATH F-65; README AI-S9; R-88): CRR' of this bar's cost with R unit S and target distance D on `side` (CRR'_fix under fixed-contract sizing), the value §11.3 compares with 0.05; the placebo passes S = b·A and D = a·A |

### `sutr_visual.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M25 | `init_m25(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m25 |
| M25 | `events_m25(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> None` | engine | V4: marker and outcome-tag pools at the event bar |
| M25 | `v1_m25(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> None` | engine | V1: cone sort, path and cone polylines on signature change |
| M25 | `v23_m25(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> None` | engine | V2-V3: persistent objects and tables on the last bar |
| M25 | `drawings_m25(ctx: RunContext, es: EngineState) -> Drawings` | engine | end-of-run object sets for the parity contract (VALIDATION_PLAN §1.2) |

### `sutr_debug.py`

| Module | Signature | Called | Role |
|---|---|---|---|
| M26 | `init_m26(ctx: RunContext) -> Any` | engine | called once before bar 0 (Pine `var` initialisation); the result is stored in es.m26 |
| M26 | `step_m26(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M26Out` | engine | E17: log ring; invariant counters |
| M26 | `audit_m26(ctx: RunContext, es: EngineState) -> Dict[str, int]` | engine, optional | end of a full run, after drawings_m25: X-PATH / X-CAPS audit of the objects V1-V3 left -> output['meta']['audit'] (visual_debug ECR-V3) |

### What the four module writers deliver

**`sutr_liquidity.py`: M07 (E5), M04 (E6), M05 (E7).** Sources: ARCH §3.1 rows 04, 05, 07; §6.1 (`Liq`, `Ext`,
`Zone`, `Region`), §6.4 caps, §8.1; DOL §3 (candidate types, `Liq` fields, merging, the external registry), §4.3
(regions). M07 reads `bo.m02`, `bo.m13` (HTF FVGs), `bo.m03` and its own `es.m07`; it returns the zones that became
candidates in `M07Out.toInsert` / `toInsertHtf` (they enter the pool through M04 at E6) and `newIfvg` (alert 15).
M04 reads `bo.m03.pivots`, `bo.m03.rangeFreeze`, `bo.m13` (HTF/STF pivots, PD/PW/PM), `bo.m12.levels` (sessions, OR),
`bo.m07`, and `es.m06.deadKeys`; it creates `Liq` objects with `new_liq` (state 3, frozen `keyTk`), merges at
creation within 0.10·A inside a merge class (`MERGE_CLASS`; zones never merge with points), applies the arrival
guards of edge E-5 (a level whose arrival bar already traded through it is not inserted; its key goes to the dead-keys
ring), keeps `lqReg` (≤ 60, re-entry within 10·`atrE` on `tau % 5 == 0` or a new entry), parks HTF zones in `imPark`,
ejects beyond 15·`atrE` (state 13) and trims the budget farthest first (state 14). `M04Out` lists the keys inserted,
merged and refused, and the lifecycle events it caused. M05 rebuilds `lqRegions` from the pool and writes
`Liq.regionId` and the region reason bits.

**`sutr_lifecycle.py`: M06 (E3).** Sources: ARCH §6.2 (the 14 states, parameters N = 3, K = 3, M = 11, the WP/SR
0.33·A label, origin lockout 3 bars and 1·A for zones), §3.3 E-2/E-5; DOL §5 (L1-L11, Z1-Z4, AI-19 segment break).
On each engine bar: first the HOLE segment break (a HOLE on this bar invalidates levels whose window it cuts), then
every price event on `es.m04.lqPool` and `es.m06.lqWatch` **as they stood at the end of t−1** (candidates M04 inserts
at t enter the lifecycle at t + 1), the dead-keys ring (64) and the removal of raided registry entries. It owns the
price-event states (touch 6, sweep 7b, reject 8, reclaim 9, accept 10, partial 11, consume 12, invalidate 13, expire
14); state 4 ↔ 5 belongs to M17. Touch is `high ≥ P − tick and high ≤ P` (BSL; mirrored), trade-through `high > P`
(equality is no hit): use `Liq.touched` / `Liq.tradedThrough`. `M06Out.events` holds one `LifeEvent` per transition;
`evCode[σ]` is the per-side probe code (AI-R3); `tradedBest[σ]` compares against `es.m17.bestUp/bestDn` of t−1.
`live_m06` (only with the provisional sweep input ON) computes 7a for the unconfirmed bar and writes nothing.

**`sutr_ranking.py`: M17 (E10) and M21's read API `f_pPrior`.** Sources: ARCH §8.1-§8.5, §10.3 (p^disp), §3.3 E-1,
E-2, E-4; MATH (p0, the RESEARCH curve, ETA50, first-touch; twins in `apex_math_reference.py`: `p0`, `p_curve`,
`eta50`, `race_H`). `f_pPrior(ctx, d, lvr, H)` returns (p_prior, `PriorCell`): RESEARCH when the asset class is EQIDX
or ENERGY, the chart TF ≤ 15 min, H = 60 and lvr is valid (η = 1.548 − 1.053 ln d̃ − 0.174 (ln d̃)² − 0.573 lvr,
p = 1/(1 + e^−η)); else p₀ = 2Φ(−d̃ / (0.625 √H)); d̃ = clamp(d, 0.25, 6); uncapped. `step_m17` computes d, `pPrior`
and the within-side rank of the live-target candidates in the 0.25-6 band, the best target per side with the
challenger rule on `es.m17` (BALANCED 2 bars, FAST 1; immediate when the incumbent dies), the leading side (strictly
larger prior by 1e-6, else none), Approaching (`pPrior ≥ 0.5`, derived state 5), the Draw Score ring (pushed only when
warm; "DS —" = `None` below 100 values; `binary_search_rightmost` semantics with the §8.4 equality fix), p^disp =
p_prior + OE50 shift from `ctx.api('M21', 'f_shift')` (clamped 0.01-0.99), the probe candidates per (side, bucket)
for M21's issue step, `tgtChgWhy`, the new-leading-target flags (alert 8), and `geom` (ETA50, first touch) only when
Display is Detailed or Debug.

**`sutr_signal.py`: M23 (E14).** Sources: ARCH §12.1-§12.8, §9.5, §6.3 (signal machine), §3.3 E-3/E-4; the O7
rules of the outcome registry (§10.1). In order on each engine bar: resolve the live scenario and the open O7
records (entry at the next open, stop by touch with gaps, target by one-tick trade-through, stop first on a bar with
both, time exit at emission + H, R = S = abs(C − I), invalid fills counted); the BALANCED pending confirmation of the
previous bar; the Q± predicates (D, V, C, Q, M) for the leading side; the reason code (plot 17: na on emission
bars, N18 while pending, N19 while the leading side's scenario is live, else the first failing check in §12.3 order;
§13.6, R-47); the persistence rules (one marker per (side, key) via the 200-key marked set, 6-bar
cooldown per side, none while that side's scenario is LIVE); emission (FAST at t; BALANCED pending to t + 1 with
A_c ≠ −1); marker, mirror and placebo ledgers (placebo on `tau % H == 0`, permission-matched, F-65 hash mod
67,108,859, default geometry 2.0 / 1.9 until 30 markers and then excluded from the verdict; rings of 300; ≤ 64 open);
the verdict on gross R. `M23Out.stopShown` / `crrPShown` are the values of data-window plots 11-12 (AI-R1).

**`sutr_signal.py`: M24 (E16).** Sources: ARCH §14 (classes, priority, templates, dedupe), §15 rule 10, R-5, R-51.
One bundled `alert()` per confirmed bar (`once_per_bar_close`) joining the toggled classes in `ALERT_PRIORITY_SUTR`
order (class 9 right after 8), the 15 `alertcondition()` flags on the deduped events whatever the toggles, the probe's
`classMask` / `levelKey`, and `live_m24` for the opt-in provisional sweep (`once_per_bar`, needs its input and
toggle 16, writes no state).

Delivered (signal writer): M23 and M24 as above, with the logic in the pure functions `m23_core(M23StateX, SigIn,
SigCfg)` and `m24_core(M24StateX, AlertIn)`; every value they read from another module is a plain field of `SigIn` /
`AlertIn`, filled by `gather_m23` / `gather_m24` from `bo` and `es`. Not in this file (BUILD_PLAN S15b / M25,
AI-S21): the three-way verdict (F-67), the "Here" interval and CS, the tooltip, outcome tags and labels; the rings
and counters they read are kept on `M23StateX`. Tests: `tests/test_signal.py` (60: 58 hand-checked, 2
cross-checks); smoke: `tests/smoke_signal.py` (NQ 1h, 2,000 bars, FAST and BALANCED, through E16 with labelled
stand-ins for M09, M18, M20, M22, M21 issue and M25).

Independent verification (2026-12-10): the O7 engine matches `ref_s15_o7.o7_trade` and a third transcription of
§12.8 / R-44 on 19,401 random NQ 1h trades (statuses, bars, fills, exits, net R, tie and gap flags; advanced with
random engine skips); the scenario display matches a transcription of §9.5 / R-44 on 10,000 cases; the F-65 hash
matches the reference's int and float forms on 25,000 τ (EX-27 statistics reproduce); EX-09 gives +0.816 / −1.041 R;
an independent M23 state machine agrees on markers, `sm`, plots 1, 11, 12 and 17 over 1,200 fuzzed runs of 400 bars
(FAST and BALANCED, both Range settings). Fixed: plot 17 now shows N19 whenever the leading side's scenario is live
and N18 on the arming bar (§13.6, R-47; the draft showed N15/N16 first, AI-S30), and `checkBits["M"]` includes a
failed confirmation when an earlier check fails (R-47 "evaluated completely"). `TestCrossCheck` in
`tests/test_signal.py` keeps the O7 and hash comparisons with `ref_s15_o7` as regression tests.

## The per-bar record (`records`, `plots`)

`run()` returns `{"plots", "alerts", "drawings", "records", "meta"}`. `plots` maps each plot title to one value per
bar (the schema of `run_python_ref.py`); `records` maps each field name to the same list and adds record-only fields.
Kinds: **persist** = a `var` value carried unchanged on bars where the engine did not run (warm-up gaps, `dataOK`
false, the unconfirmed real-time bar: "everything is anchored at the last confirmed bar", ARCH §4.3 V5); **event** =
defined on engine bars, its default elsewhere; **series** = a Phase A global, defined on every bar; **engine** = 1 on
bars where Phase B ran. Since R-106 (2026-12-18) the first 14 titles of `plots` are the data-window plots of ARCH §13.6
as R-106 amends it (order and titles: "R-106 output set" below; the table here keeps the row numbers of the record and
the pre-R-106 titles of the five legacy fields, now record only); the `_p …` titles are the probe fields of
VALIDATION_PLAN §1.3 with provisional titles (AI-R6).
Rows 62-113 (integration, 2026-12-11) are record-only fields for the module parity outputs VALIDATION_PLAN VP-C3
lists (M01 dq / integrity, M02 units, M13 new periods and q / s per row, M21 calibration state, M03 / M08 / M09 / M17 /
M18 / M20 / M22 values); `dqCode` packs the dq states base 4 (since R-106 in the six `DQ_SLOTS_R106` slots, "R-106 output set" below) and `newMask` the new-period
flags as bits (newD 1, newW 2, newM 4, newHTF 8, newSTF 16, newEXE 32; on a confirmed non-engine bar the flags Phase A
delivers there, and `terc` is the Phase A tercile of that bar: R-162 (b)); the probe must use the same packing or export
the unpacked values (AI-R2 pattern). ARCH §20.2 R-73 adopted these packings, the `vState` codes −1 … 2 and the M03
reason bits. Row 114 (`atr200`, 2026-12-11) completes R-67's unit triple (ATR14, ATR200, atrE). Rows 115-133
(2026-12-11) are the R-67 start-point export of ARCH §20.2 R-93 (record-only; "R-67 start-point export and later
start" below gives their types).

| # | Field (`records`) | Plot title (`plots`) | Kind | Step | Source |
|---|---|---|---|---|---|
| 1 | `sgState` | `APEX state −1/0/+1 [L4]` | persist | E14 | ARCH §13.6 1 |
| 2 | `markEvt` | `APEX marker event −1/0/+1 [L4]` | event | E14 | ARCH §13.6 2 |
| 3 | `tgtUp` | `Target ▲ price [L1]` | persist | E10 | ARCH §13.6 3 |
| 4 | `tgtDn` | `Target ▼ price [L1]` | persist | E10 | ARCH §13.6 4 |
| 5 | `dUp` | `Dist ▲ ATR [L2]` | persist | E10 | ARCH §13.6 5 |
| 6 | `dDn` | `Dist ▼ ATR [L2]` | persist | E10 | ARCH §13.6 6 |
| 7 | `dsUp` | `Draw Score ▲ [K2·L4]` | persist | E10 | ARCH §13.6 7 |
| 8 | `dsDn` | `Draw Score ▼ [K2·L4]` | persist | E10 | ARCH §13.6 8 |
| 9 | `reachUp` | `Reach ▲ H [K4·L4, na until calibrated]` | persist | E10 | ARCH §13.6 9 (ECR-1) |
| 10 | `reachDn` | `Reach ▼ H [K4·L4, na until calibrated]` | persist | E10 | ARCH §13.6 10 (ECR-1) |
| 11 | `stop` | `Stop price [L3]` | persist | E14 | ARCH §13.6 11 (AI-R1) |
| 12 | `crrP` | `CRR′ [L2]` | persist | E14 | ARCH §13.6 12 (AI-R1) |
| 13 | `rangeQ10` | `Range q10 at H [L2]` | persist | E12 | ARCH §13.6 13 |
| 14 | `rangeQ90` | `Range q90 at H [L2]` | persist | E12 | ARCH §13.6 14 |
| 15 | `covHat` | `Range coverage [R]` | persist | E12 | ARCH §13.6 15 |
| 16 | `volPct` | `Vol percentile [L2]` | persist | E8 | ARCH §13.6 16 (AI-R7) |
| 17 | `reasonCode` | `Reason code N [—]` | persist | E14 | ARCH §13.6 17 (AI-R4) |
| 18 | `k4On` | `K4 gate on [—]` | persist | E2 | ARCH §13.6 18 (AI-R8) |
| 19 | `tgtTopUp` | `_p up top` | persist | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 20 | `tgtBotUp` | `_p up bottom` | persist | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 21 | `tgtKey0Up` | `_p up key0` | persist | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) (AI-R2) |
| 22 | `tgtKindUp` | `_p up kind` | persist | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) (AI-R2) |
| 23 | `tgtFormTUp` | `_p up formT` | persist | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) (AI-R2) |
| 24 | `tgtTopDn` | `_p dn top` | persist | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 25 | `tgtBotDn` | `_p dn bottom` | persist | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 26 | `tgtKey0Dn` | `_p dn key0` | persist | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) (AI-R2) |
| 27 | `tgtKindDn` | `_p dn kind` | persist | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) (AI-R2) |
| 28 | `tgtFormTDn` | `_p dn formT` | persist | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) (AI-R2) |
| 29 | `atr14` | `_p ATR14` | series | A | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 30 | `confirmed` | `_p confirmed` | series | A | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 31 | `lifeEvUp` | `_p up life event` | event | E3 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) (AI-R3) |
| 32 | `lifeEvDn` | `_p dn life event` | event | E3 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) (AI-R3) |
| 33 | `insertBar` | `_p insert bar` | event | E6 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 34 | `tgtChgWhyUp` | `_p up tgtChgWhy` | event | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 35 | `tgtChgWhyDn` | `_p dn tgtChgWhy` | event | E10 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 36 | `alertMask` | `_p alert mask` | event | E16 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 37 | `alertKey` | `_p alert key` | event | E16 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 38 | `vState` | `_p Hys-B` | persist | E8 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 39 | `coneStatus` | `_p cone status` | persist | E12 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 40 | `nEffH` | `_p n_eff` | persist | E12 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 41 | `gapBar` | `_p GAP` | series | A | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 42 | `holeBar` | `_p HOLE` | series | A | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 43 | `sessIn` | `_p session-in` | persist | E1 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 44 | `nPool` | `_p n lqPool` | persist | E6 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 45 | `nReg` | `_p n lqReg` | persist | E6 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 46 | `nPark` | `_p n imPark` | persist | E6 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 47 | `nWatch` | `_p n lqWatch` | persist | E3 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 48 | `nRegions` | `_p n lqRegions` | persist | E7 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 49 | `nFvg` | `_p n imFvg` | persist | E5 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 50 | `nIfvg` | `_p n imIfvg` | persist | E5 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 51 | `nPending` | `_p n probes` | persist | E15 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 52 | `nOpen` | `_p n O7 open` | persist | E14 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 53 | `invHits` | `_p invariant hits` | persist | E17 | VALIDATION_PLAN §1.3 probe (title provisional, AI-R6) |
| 54 | `engine` | (record only) | engine | A | confirmed and dataOK |
| 55 | `dataOK` | (record only) | series | A | ARCH §4.2 E0 |
| 56 | `warm` | (record only) | series | A | ARCH §4.2 E0 |
| 57 | `leadSide` | (record only) | persist | E10 | ARCH §8.4 |
| 58 | `pDispUp` | (record only) | persist | E10 | ARCH §10.3 |
| 59 | `pDispDn` | (record only) | persist | E10 | ARCH §10.3 |
| 60 | `tradeStateUp` | (record only) | persist | E13 | ARCH §11.3 |
| 61 | `tradeStateDn` | (record only) | persist | E13 | ARCH §11.3 |
| 62 | `integInH` | (record only) | persist | E0 | VALIDATION_PLAN VP-C3 M01 (foundation EC-1) |
| 63 | `integShareH` | (record only) | persist | E0 | VALIDATION_PLAN VP-C3 M01 |
| 64 | `dqCode` | `_p dqCode` (since R-106) | persist | E8 | ARCH §20.2 R-106 item 12: base 4 over `DQ_SLOTS_R106` (before 2026-12-18: M01 dq in DQ_SUBSYSTEMS order, E0) |
| 65 | `atr100` | (record only) | series | A | VALIDATION_PLAN VP-C3 M02 A-bar |
| 66 | `atrE` | (record only) | series | A | VALIDATION_PLAN VP-C3 M02 (R-53) |
| 67 | `lvr` | (record only) | series | A | VALIDATION_PLAN VP-C3 M02 |
| 68 | `uBl` | (record only) | series | A | VALIDATION_PLAN VP-C3 M02 u |
| 69 | `newMask` | (record only) | event | E1 | VALIDATION_PLAN VP-C3 M13 new-period flags (D, W, M, HTF, STF, EXE bits) |
| 70 | `qH` | (record only) | persist | E1 | VALIDATION_PLAN VP-C3 M13 q_k |
| 71 | `qS` | (record only) | persist | E1 | VALIDATION_PLAN VP-C3 M13 q_k |
| 72 | `qE` | (record only) | persist | E1 | VALIDATION_PLAN VP-C3 M13 q_k |
| 73 | `sH` | (record only) | persist | E1 | VALIDATION_PLAN VP-C3 M13 s_k |
| 74 | `sS` | (record only) | persist | E1 | VALIDATION_PLAN VP-C3 M13 s_k |
| 75 | `sE` | (record only) | persist | E1 | VALIDATION_PLAN VP-C3 M13 s_k |
| 76 | `calN` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 (ECR-5) |
| 77 | `calK` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 (ECR-5) |
| 78 | `calS` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 (ECR-5) |
| 79 | `calV` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 (ECR-5) |
| 80 | `calDeff` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 (ECR-5) |
| 81 | `calG` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 G (ECR-5) |
| 82 | `nBlk` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 (ECR-5) |
| 83 | `gateBits` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 clauses a + 2c + 4d + 8e + 16e' + 32f (ECR-5) |
| 84 | `driftFired` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 (ECR-5) |
| 85 | `oeShift1` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 1 after PAV (ECR-5) |
| 86 | `oeShift2` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 2 after PAV (ECR-5) |
| 87 | `oeShift3` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 3 after PAV (ECR-5) |
| 88 | `oeShift4` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 4 after PAV (ECR-5) |
| 89 | `oeShift5` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 5 after PAV (ECR-5) |
| 90 | `oeShift6` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 6 after PAV (ECR-5) |
| 91 | `oeShift7` | (record only) | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 7 after PAV (ECR-5) |
| 92 | `sStr` | (record only) | persist | E4 | VALIDATION_PLAN VP-C3 M03 (structure EC-4) |
| 93 | `protH` | (record only) | persist | E4 | VALIDATION_PLAN VP-C3 M03 |
| 94 | `protL` | (record only) | persist | E4 | VALIDATION_PLAN VP-C3 M03 |
| 95 | `trState` | (record only) | persist | E8 | VALIDATION_PLAN VP-C3 M08 (na before the first valid erPct; structure EC-2/EC-4) |
| 96 | `terc` | (record only) | persist | E8 | VALIDATION_PLAN VP-C3 M09 tercile g |
| 97 | `shockAge` | (record only) | persist | E8 | VALIDATION_PLAN VP-C3 M09 (na = no shock on record) |
| 98 | `pPriorUp` | (record only) | persist | E10 | VALIDATION_PLAN VP-C3 M17 (K3; record only, never displayed) |
| 99 | `pPriorDn` | (record only) | persist | E10 | VALIDATION_PLAN VP-C3 M17 (K3; record only, never displayed) |
| 100 | `priorCell` | (record only) | persist | E10 | ARCH §8.2 PriorCell (m17_prior_cell switch) |
| 101 | `Ac` | (record only) | persist | E11 | VALIDATION_PLAN VP-C3 M18 A_c (structure EC-4) |
| 102 | `q10H` | (record only) | persist | E12 | VALIDATION_PLAN VP-C3 M20 [ATR] |
| 103 | `q50H` | (record only) | persist | E12 | VALIDATION_PLAN VP-C3 M20 [ATR] |
| 104 | `q90H` | (record only) | persist | E12 | VALIDATION_PLAN VP-C3 M20 [ATR] |
| 105 | `emH` | (record only) | persist | E12 | VALIDATION_PLAN VP-C3 M20 EM_H |
| 106 | `stopUp` | (record only) | persist | E13 | VALIDATION_PLAN VP-C3 M22 I |
| 107 | `stopDn` | (record only) | persist | E13 | VALIDATION_PLAN VP-C3 M22 I |
| 108 | `costRT` | (record only) | persist | E13 | VALIDATION_PLAN VP-C3 M22 c (round trip, price; one cost per bar) |
| 109 | `crrUp` | (record only) | persist | E13 | VALIDATION_PLAN VP-C3 M22 |
| 110 | `crrDn` | (record only) | persist | E13 | VALIDATION_PLAN VP-C3 M22 |
| 111 | `crrPUp` | (record only) | persist | E13 | VALIDATION_PLAN VP-C3 M22 |
| 112 | `crrPDn` | (record only) | persist | E13 | VALIDATION_PLAN VP-C3 M22 |
| 113 | `cmrH` | (record only) | persist | E13 | VALIDATION_PLAN VP-C3 M22 CMR_H |
| 114 | `atr200` | (record only) | series | A | ARCH §20.2 R-67 start-point units (ATR14 = row 29, atrE = row 66) |
| 115 | `r67TUp` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: displayed target T+ after F-30b |
| 116 | `r67TDn` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: displayed target T- after F-30b |
| 117 | `r67CUp` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: nearest in-band live candidate c+ |
| 118 | `r67CDn` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: nearest in-band live candidate c- |
| 119 | `r67KUp` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: 2-bar challenger kappa+ (c+'s fields), None = none |
| 120 | `r67KDn` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: 2-bar challenger kappa- (c-'s fields), None = none |
| 121 | `r67ChUp` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: challenger count ch+ (BALANCED 0/1, FAST 0) |
| 122 | `r67ChDn` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: challenger count ch- (BALANCED 0/1, FAST 0) |
| 123 | `r67NearUp` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: near set side +1 (st 4/5/6/11, d <= 6.6) |
| 124 | `r67NearDn` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: near set side -1 (st 4/5/6/11, d <= 6.6) |
| 125 | `r67NearNUp` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: n+ (members, also when > K) |
| 126 | `r67NearNDn` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: n- (members, also when > K) |
| 127 | `r67NearOvfUp` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: n+ > K (near set unrecorded) |
| 128 | `r67NearOvfDn` | (record only) | persist | E10 | ARCH §20.2 R-67 / R-93 start-point export: n- > K (near set unrecorded) |
| 129 | `r67Dec` | (record only) | event | E6 | ARCH §20.2 R-67 / R-93 start-point export: decision records (rule 1 registry re-entry, 2 park re-entry, 3 ejection) |
| 130 | `r67DecN` | (record only) | event | E6 | ARCH §20.2 R-67 / R-93 start-point export: m (all decisions on t, also when > M) |
| 131 | `r67DecOvf` | (record only) | event | E6 | ARCH §20.2 R-67 / R-93 start-point export: m > M (no decision on t recorded) |
| 132 | `r67ReRan` | (record only) | event | E6 | ARCH §20.2 R-67 / R-93 start-point export: registry re-entry pass ran (tau mod 5 = 0 or a push) |
| 133 | `r67EjRan` | (record only) | event | E6 | ARCH §20.2 R-67 / R-93 start-point export: ejection pass ran (every engine bar; park re-entry too) |
| 134 | `etaStarUp` | (record only) | event | E10 | ARCH §20.2 R-94 / §8.4: η*₊ = logit(clamp(pPrior(T₊), 1e-6, 1 − 1e-6)) of the engine bar (the ring slot's value; NaN off engine bars or with no T₊) |
| 135 | `etaStarDn` | (record only) | event | E10 | ARCH §20.2 R-94 / §8.4: η*₋ of the engine bar |
| 136 | `eta50Up` | (record only) | persist | E10 | ARCH §8.5 / R-94: ETA50 of T₊ in bars (999 = "> 120", NaN = no target) |
| 137 | `eta50Dn` | (record only) | persist | E10 | ARCH §8.5 / R-94: ETA50 of T₋ |

### R-106 output set (2026-12-18, `SUTR_VERSION` 1.2-r106; Phase 6 gap G4)

ARCH §20.2 R-106 (the user's decision: DOL only, BUY/SELL removed) replaces the 18 data-window plots of ARCH §13.6 by
14, in this order and with these titles; `plots` lists them first (`sutr_engine.DW14`), then every probe field. The
step calls are unchanged: every module still runs, and a field the plot set dropped stays in `records`.

- **Legacy, record only** (`sutr_engine.LEGACY_R106`, `plot=False`): `sgState`, `markEvt`, `stop`, `crrP`,
  `reasonCode`. M22 / M23 are off by default since 2026-12-22 (G13): these fields hold their defaults unless scenario
  `legacy_m22_m23` is true.
- **Plot 1, `DOL side −1/0/+1 [K2·L4]`** = the side of the shown target, `czSide`, under R-142's hold ("R-142 hold"
  below), carried on bars where the engine did not run. The rest of this item describes the R-19 hold it replaced
  (`sutr_ranking._classic`; scenario `m17_hold` = "r19", and `r19Side`, `_p czCh`, `_p czChSide` on every run). It follows VALIDATION_PLAN DEV-56 clause (iii) as written: the leading side
  (MATH F-31: +1 when T₊ exists and there is no T₋ or pUp > pDn + 1e-6; equal priors give 0) is shown; another leading
  side takes over after 2 consecutive engine bars in either mode (`sutr_ranking.CLASSIC_CHAL_BARS`; the clause names no
  mode), and at once when nothing is shown or the shown side has no T; with no leading side the shown side is kept
  while its T exists. X-CHAL's N_CH (FAST 1, BALANCED 2; ARCH §8.3, MATH F-30b, `sutr_types.CHALLENGER_BARS`) is the
  separate within-side challenger that picks each side's T. `tests/test_r106_engine.py` replays the clause
  independently on synthetic sequences and on 800 NQ 1h bars, in FAST and BALANCED (G4 verifier).
- **R-111** (`chart.is_standard` false, scenario key `chart_is_standard`): DOL side is 0 and every target and Reach
  plot (2-9) is na, as are the `_p dol …` probes and `_p k4Half up/dn`; the engine itself is unchanged (every other
  record field is identical to the standard-chart run except the legacy M23 reason code and the alert layer, whose
  R-111 gating of classes 8-12 and 15 belongs to M24 / G5). dqCode's chart-type slot reads BLOCKED (2).
- **R-113** (`Inputs.wCalMode` "Auto" / "Custom", titles `Calibration window W_cal` and `Custom calibration window`,
  ARCH §17.5 ⑪): Custom gives W_cal = max(input, 100·H) with the input in [5,000, 20,000]; Auto keeps
  max(10,000, 1,300·S_p). W_blk follows MATH F-48 from the effective W_cal. The legacy `Inputs.wCal` (not None) means
  Custom with that input. Fixture: Custom 5,000 at H = 120 gives W_cal 12,000 and W_blk 480 (`_p CAL_W`, `_p CAL_WBLK`).
- **dqCode** (R-106 item 12) = Σ c_j·4^j over `DQ_SLOTS_R106` = (price, volatility, chart type, events, volume, feed),
  with c = OK 0, DEGRADED 1, BLOCKED 2, WARMING 3: price = M01's; volatility = WARMING while M01's `warm` is false or
  M09's vState is WARMUP; chart type at j = 2 = BLOCKED on a non-standard chart; events and volume = M01's; feed = 0
  (real-time display flag, outside parity). The costs subsystem is gone and is not read. This replaces R-73's packing
  of row 64 (the only pre-existing record field whose values changed).
- **R-106 items 5, 8, 9 and BUILD_PLAN S12 probes**: `_p leadSide` (F-31), `_p czCh` / `_p czChSide` (the hold's
  challenger count and side after the bar), `_p pUp` / `_p pDn`, `_p dol price/top/bottom/key0` (the shown target),
  the M20 start-point class (`_p H`, the k = H ring sizes per tercile `_p nH g0..g2`, the coverage counts
  `_p covN/covIn/covBelow/covAbove`, `_p FQS`, `_p M_Hg`, `_p q10H/q50H/q90H`, `_p EM_H`), and the M21 export
  (`_p oeShift b1..b7`, `_p k4G b1..b7`, `_p k4Half up/dn` = MATH F-53 max(0.05, 1.96·sqrt(deff·p(1−p)/n_b)) from
  M21's `k4_half` read API, na where Reach is na, `_p CAL_W`, `_p CAL_WBLK`), and the alert classes 8 / 9 as events
  (`_p class8 event`, `_p class9 event` = bits 7 / 8 of `_p alert mask`). `_p up formT` / `_p dn formT` are epoch
  milliseconds; the stress contract declares them as `time_fields`.

| # | Field (`records`) | Plot title (`plots`) | Kind | Step | Source |
|---|---|---|---|---|---|
| 1 | `dolSide` | `DOL side −1/0/+1 [K2·L4]` | persist | E10 | ARCH §13.6 as amended by R-106 (plot 1) and R-142: czSide, the side of the shown target dolLv; 0 under R-111 |
| 2 | `tgtUp` | `Target ▲ price [L1]` | persist | E10 | ARCH §13.6 3 (R-111) |
| 3 | `tgtDn` | `Target ▼ price [L1]` | persist | E10 | ARCH §13.6 4 (R-111) |
| 4 | `dUp` | `Dist ▲ ATR [L2]` | persist | E10 | ARCH §13.6 5 (R-111) |
| 5 | `dDn` | `Dist ▼ ATR [L2]` | persist | E10 | ARCH §13.6 6 (R-111) |
| 6 | `dsUp` | `Draw Score ▲ [K2·L4]` | persist | E10 | ARCH §13.6 7 (R-111) |
| 7 | `dsDn` | `Draw Score ▼ [K2·L4]` | persist | E10 | ARCH §13.6 8 (R-111) |
| 8 | `reachUp` | `Reach ▲ H [K4·L4, na until calibrated]` | persist | E10 | ARCH §13.6 9 (ECR-1; R-111) |
| 9 | `reachDn` | `Reach ▼ H [K4·L4, na until calibrated]` | persist | E10 | ARCH §13.6 10 (ECR-1; R-111) |
| 10 | `rangeQ10` | `Range q10 at H [L2]` | persist | E12 | ARCH §13.6 13 |
| 11 | `rangeQ90` | `Range q90 at H [L2]` | persist | E12 | ARCH §13.6 14 |
| 12 | `covHat` | `Range coverage [R]` | persist | E12 | ARCH §13.6 15 |
| 13 | `volPct` | `Vol percentile [L2]` | persist | E8 | ARCH §13.6 16 (AI-R7) |
| 14 | `k4On` | `K4 gate on [—]` | persist | E2 | ARCH §13.6 18 (AI-R8) |
| 50 | `leadSide` | `_p leadSide` | persist | E10 | ARCH §8.4 / MATH F-31; R-106 item 9 probe |
| 51 | `dqCode` | `_p dqCode` | persist | E8 | ARCH §20.2 R-106 item 12: sum c_j 4^j over DQ_SLOTS_R106 (G4: was R-73's costs packing) |
| 52 | `oeShift1` | `_p oeShift b1` | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 1 after PAV (ECR-5; G4 probe) |
| 53 | `oeShift2` | `_p oeShift b2` | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 2 after PAV (ECR-5; G4 probe) |
| 54 | `oeShift3` | `_p oeShift b3` | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 3 after PAV (ECR-5; G4 probe) |
| 55 | `oeShift4` | `_p oeShift b4` | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 4 after PAV (ECR-5; G4 probe) |
| 56 | `oeShift5` | `_p oeShift b5` | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 5 after PAV (ECR-5; G4 probe) |
| 57 | `oeShift6` | `_p oeShift b6` | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 6 after PAV (ECR-5; G4 probe) |
| 58 | `oeShift7` | `_p oeShift b7` | persist | E2 | VALIDATION_PLAN VP-C3 M21 OE50 shift of bucket 7 after PAV (ECR-5; G4 probe) |
| 59 | `pPriorUp` | `_p pUp` | persist | E10 | VALIDATION_PLAN VP-C3 M17 (K3; record only, never displayed) |
| 60 | `pPriorDn` | `_p pDn` | persist | E10 | VALIDATION_PLAN VP-C3 M17 (K3; record only, never displayed) |
| 61 | `q10H` | `_p q10H` | persist | E12 | VALIDATION_PLAN VP-C3 M20 [ATR]; R-106 item 8 |
| 62 | `q50H` | `_p q50H` | persist | E12 | VALIDATION_PLAN VP-C3 M20 [ATR]; R-106 item 8 |
| 63 | `q90H` | `_p q90H` | persist | E12 | VALIDATION_PLAN VP-C3 M20 [ATR]; R-106 item 8 |
| 64 | `emH` | `_p EM_H` | persist | E12 | VALIDATION_PLAN VP-C3 M20 EM_H; R-106 item 8 |
| 65 | `czCh` | `_p czCh` | persist | E10 | R-106 item 9: the R-19 hold's challenger count after this bar (replayed beside R-142) |
| 66 | `czChSide` | `_p czChSide` | persist | E10 | R-106 item 9: the side challenging R-19's shown side (0 none) |
| 67 | `dolPx` | `_p dol price` | persist | E10 | R-106 item 5: price of the shown DOL target (dolLv); na without one or under R-111 |
| 68 | `dolTop` | `_p dol top` | persist | E10 | R-106 item 5 |
| 69 | `dolBot` | `_p dol bottom` | persist | E10 | R-106 item 5 |
| 70 | `dolKey0` | `_p dol key0` | persist | E10 | R-106 item 5 (AI-R2) |
| 71 | `slotMin` | `_p slotMin` | persist | E8 | R-106 item 12 / DEV-57: M09 slot counter k (fewest sessions, capped at SLOT_WARM 5) |
| 72 | `hH` | `_p H` | series | A | ARCH §17.3 effective horizon |
| 73 | `calW` | `_p CAL_W` | series | A | R-113: effective W_cal (Custom: max(input, 100 H)) |
| 74 | `calWblk` | `_p CAL_WBLK` | series | A | R-113: W_blk (MATH F-48) |
| 75 | `nH0` | `_p nH g0` | persist | E12 | R-106 item 8: size of the k = H ring of tercile 0 (full at W_g = 33 H) |
| 76 | `nH1` | `_p nH g1` | persist | E12 | R-106 item 8: size of the k = H ring of tercile 1 (full at W_g = 33 H) |
| 77 | `nH2` | `_p nH g2` | persist | E12 | R-106 item 8: size of the k = H ring of tercile 2 (full at W_g = 33 H) |
| 78 | `covN` | `_p covN` | persist | E12 | R-106 item 8: scored coverage origins in the ring (<= N_cov) |
| 79 | `covIn` | `_p covIn` | persist | E12 | R-106 item 8 |
| 80 | `covBelow` | `_p covBelow` | persist | E12 | R-106 item 8 |
| 81 | `covAbove` | `_p covAbove` | persist | E12 | R-106 item 8 |
| 82 | `fqs` | `_p FQS` | persist | E12 | R-106 item 8: FQS (F-43) |
| 83 | `mHg` | `_p M_Hg` | persist | E12 | R-106 item 8: M_{H,g} [ATR] |
| 84 | `k4G1` | `_p k4G b1` | persist | E2 | BUILD_PLAN S12 k4G: clause (g) of bucket 1 at the last gate evaluation |
| 85 | `k4G2` | `_p k4G b2` | persist | E2 | BUILD_PLAN S12 k4G: clause (g) of bucket 2 at the last gate evaluation |
| 86 | `k4G3` | `_p k4G b3` | persist | E2 | BUILD_PLAN S12 k4G: clause (g) of bucket 3 at the last gate evaluation |
| 87 | `k4G4` | `_p k4G b4` | persist | E2 | BUILD_PLAN S12 k4G: clause (g) of bucket 4 at the last gate evaluation |
| 88 | `k4G5` | `_p k4G b5` | persist | E2 | BUILD_PLAN S12 k4G: clause (g) of bucket 5 at the last gate evaluation |
| 89 | `k4G6` | `_p k4G b6` | persist | E2 | BUILD_PLAN S12 k4G: clause (g) of bucket 6 at the last gate evaluation |
| 90 | `k4G7` | `_p k4G b7` | persist | E2 | BUILD_PLAN S12 k4G: clause (g) of bucket 7 at the last gate evaluation |
| 91 | `k4HalfUp` | `_p k4Half up` | persist | E10 | BUILD_PLAN S12 k4HalfUp: MATH F-53 next to Reach ▲; na where Reach is na |
| 92 | `k4HalfDn` | `_p k4Half dn` | persist | E10 | BUILD_PLAN S12 k4HalfDn: MATH F-53 next to Reach ▼; na where Reach is na |
| 93 | `class8` | `_p class8 event` | event | E16 | R-106 item 6: class 8 'New DOL target' fired (alertMask bit 7) |
| 94 | `class9` | `_p class9 event` | event | E16 | R-106 item 6: class 9 'DOL target reached' fired (alertMask bit 8) |

Plots 15-49 are the probe fields of the record table above, unchanged. Stress contract:
`apex/validation/stress/contracts/apex_py.json` (always-defined, ranges, joint-defined sets, the DOL target, the
projection and signal plots, the confirmed events, `time_fields`, the drawing caps).

**Proofs (2026-12-18).** Per-field digests before (the tree before G4) and after, on NQ 1h full, ES 5m full, BTC 1h
last 10,000 and GC 1h: 136 of the 137 pre-existing record fields are bit-identical on all four, `dqCode` differs (the
intended R-106 item 12 repacking), 31 fields are new; no plot whose title survived changed a value; alerts, drawings and
the derived constants are identical; the M26 invariant counters stay 0. `tests/test_r106_engine.py` (31 tests since the G4 verifier): the
plot order and titles, the hold against DEV-56 clause (iii), F-31, the shown-target probes, the dqCode slots, the M20 /
M21 probes, R-111 and R-113. Stress suite (`run_stress_sutr.py --tag apex_py_r106`, 56 scenarios): C1 PASS 56, the M26
invariant counters 0 on all 56. `check_stress.py --tag apex_py_r106 --contract contracts/apex_py.json`: C6 repaint
PASS 51 (n/a 5), C7 PASS 3, C8 PASS (alert Jaccard 0.9885-0.9948, side agreement 0.995-0.9985), C4 PASS 55; C2 FAIL 55
on `_p up/dn formT` only (the checker ignores `time_fields`); C3 FAIL 54 (alert storms of classes 8-11 and 15, and
legacy BUY / SELL `alert()` texts: the alert layer, as on the integration run's 54); C5 FAIL 19 (8 drawing y-values
as before, 11 newly checked because the contract now names the projection plots: `Range q10/q90 at H` up to 18-28
ATR14 from the close); C4 FAIL 1 (S02 flatline: the shown target is more than 50 of the checker's tick-floored
SMA-14 ATRs away on 28 bars, 0.9-6.5 Wilder ATR14). `notes/followups.md` §5 routes each. G4 verifier re-run on the tree after G5
(`notes/followups.md` §5 item 6): digests and hold replay confirmed; C3 now PASS 56; the M26 counter `xCaps_targetLost`
is non-zero on 7 stress scenarios and the long plain runs since G5's M25 / M26 change (0 on the G4 tree; owner G5).

### R-142 hold (2026-12-22, `SUTR_VERSION` 1.3-r142; ARCH §20.2 R-142 … R-150; VALIDATION_PLAN DEV-73 … DEV-76)

The shown target is one held object (`dolLv`), not "T of the held side". On each engine bar, in this order:

1. **Outcome** (R-144): `high > dolP1` (buy side) or `low < dolP1` (sell side), with `dolP1` = the near price stored on the
   previous engine bar. One tick through ends the hold as reached, for points and zones. The object gets `dolHit` and is
   never a candidate again. This is class 9.
2. **Removal**: the object left lqPool or the live states (cause 3), or its raw d left [0, 6.6] (cause 4).
3. **Rival**: the best other candidate must have `pPrior` ≥ the shown target's + 0.20 on N_CH engine bars in a row
   (BALANCED 2, FAST 1); then it replaces the shown target (cause 5).
4. **Start**: F-31 on the two sides' candidates, on the same bar.

A side's candidate c_σ is T_σ, or, while T_σ carries `dolHit`, the first unflagged object in §8.3's order. Readings:
`notes/hold.md`; AI-K27 and AI-K28 in `sutr_ranking.py`. M04's trim protects the shown target. R-146: `dsShown` is the Draw
Score of the shown target. R-147: the label's "previous: …" line and the tooltip's cause line come from `dolWhy`.
Scenario `m17_hold` = "r19" restores the superseded side hold for VP RT-21.

Titles are those of `contracts/apex.json` and the S20 probe. `hid` = (keyTk·16 + kind)·4e7 + floor(formT / 60000).
`Pv` is the shown target of t−1 with its d and `pPrior` on t; `cP` / `cM` are c₊ / c₋; `riv` is step 3's rival. `dolP1`
(row 189) is the value stored at the end of the bar, so the price step 1 tested on t is row 189 of the previous engine
bar. `hold` holds the rest (`sutr_hold.SNAP_FIELDS`): the flagged key, F-30b's c per side (R-150) and, while T_σ is
flagged, the side's 10 nearest eligible objects and their number (DEV-76). `run_plain.py --dump` adds
`sutr_hold.contract_plots`: the "t5 …" plots, `Tu / Td / Cu / Cd hid` and the near sets with keys, which is what
`tools/start_point_check.py` needs for the "hold phase (R-142)" cause.

| # | Field (`records`) | Plot title (`plots`) | Kind | Step | Source |
|---|---|---|---|---|---|
| 169 | `czSide` | `t5 czSide` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 170 | `hCh` | `t5 hCh` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 171 | `dolWhy` | `t5 dolWhy` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 172 | `dolTHid` | `t5 T hid` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 173 | `dolTKeyTk` | `t5 T keyTk` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 174 | `dolTKind` | `t5 T kind` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 175 | `dolTFormT` | `t5 T formT` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 176 | `dolTSrc` | `t5 T src` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 177 | `dolTSide` | `t5 T side` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 178 | `dolTSt` | `t5 T st` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 179 | `dolTPrice` | `t5 T price` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 180 | `dolTCe` | `t5 T ce` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 181 | `dolTPPrior` | `t5 T pPrior` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 182 | `dolTDAtr` | `t5 T dAtr` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 183 | `rivSide` | `t5 rivSide` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 184 | `rivKeyTk` | `t5 riv keyTk` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 185 | `rivKind` | `t5 riv kind` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 186 | `rivFormT` | `t5 riv formT` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 187 | `rivP` | `t5 rivP` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 188 | `hStartB` | `t5 hStartB` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 189 | `dolP1` | `t5 dolP1` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 190 | `dolPvHid` | `t5 Pv hid` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 191 | `dolPvPPrior` | `t5 Pv pPrior` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 192 | `dolPvDAtr` | `t5 Pv dAtr` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 193 | `cPHid` | `t5 cP hid` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 194 | `cPPPrior` | `t5 cP pPrior` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 195 | `cPDAtr` | `t5 cP dAtr` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 196 | `cMHid` | `t5 cM hid` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 197 | `cMPPrior` | `t5 cM pPrior` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 198 | `cMDAtr` | `t5 cM dAtr` | persist | E10 | ARCH §20.2 R-148 (title: contracts/apex.json) |
| 199 | `mintick` | `t5 mintick` | series | A | ARCH §20.2 R-148 |
| 200 | `dsShown` | (record only) | persist | E10 | ARCH §20.2 R-146: Draw Score of the shown target |
| 201 | `r19Side` | (record only) | persist | E10 | the superseded R-19 side hold replayed on this run's T+ / T- (VALIDATION_PLAN RT-21) |
| 202 | `holdNear` | (record only) | persist | E10 | ARCH §20.2 R-93 / R-148: (near set of +1, of -1) with keys, ((src, kind, state, price), key) each |
| 203 | `hold` | (record only) | persist | E16 | ARCH §20.2 R-148 / R-150, DEV-75 / DEV-76: sutr_hold.SNAP_FIELDS tuple |

**Proof** (DEV-74's "SUT-R implements"; synthetic walks only, no market data; one process, 25-45 minutes):

```bash
$PY -I apex/APEX_TESTS/phase6/ref/tests/hold_proof.py --out DIR --controls --r19
```

- Replay (i) (`phase5/tools/dol_hold_eval.py`) on SUT-R's own fields: 0 disagreements on all 11,987 engine bars of each of
  the seeds 1-4, in BALANCED and in FAST; `causes` clean on all eight; no near tie.
- `tools/hold_replay.py`, a second replay by another author, agrees on every bar of the 1,500-bar runs in `test_hold.py`.
- Mean rates over the four walks, a sanity check and no plan statistic. BALANCED against R-149's replay value: changes per
  100 engine bars 14.737 (14.7), per-bar reach 0.699 (0.699), rival-lead share 0.094 (0.094), abandoned then reached
  0.175 (0.175), ping-pong 0.035 (0.035), reached while shown 0.585 (0.585). FAST: 21.029 (19.4), 0.736 (0.727), 0.000
  (0.000), 0.234 (0.225), 0.105 (0.089), 0.543 (0.543). R-149's FAST column is N_CH = 1 replayed on BALANCED T₊ / T₋
  (`checks/r142_dol_hold_sim.py` runs BALANCED only); the FAST values that `phase5/STEP_LOG.md` reports for SUT-P's real
  FAST run on the same walks (21.029, 0.736, 0.234) equal SUT-R's.
- Eight planted copies of `sutr_ranking.py` (N_CH + 1; margin 0.15; the held target's prior read from T; the prior without
  lvr; the count reset when the rival changes; no `dolHit`; the last unflagged object as c_σ; equality as a hit) each
  FAIL replay (i) on at least one 4,000-bar walk (R-149's wording). The equality copy passes on seed 1, which has no bar
  whose price equals the shown target, and fails on seed 2.
- `tests/test_hold_verify.py` (independent verification, 2026-12-22): replay (i) takes `dolP1`, the liveness flag and the
  distances from the export, so a wrong stored price passes it (shown there with a planted copy). This file copies the
  pool as it leaves E10 and recomputes the hold, the Draw Score of the shown target and every export field from it: 0
  differences on 1,500-bar walks, also with skipped bars, a time hole, a 0.1 tick with float dust and the raw compare mode
  (Draw Score under tv9 only). Not shown by any plain walk: dolWhy 3 (removed) is 0 on seeds 1-4 of the proof, so only
  the time-hole walk and the unit cases test it, and only a unit case tests M04's trim protection.
- With `m17_hold` = "r19" and `legacy_m22_m23` = true, a 2,500-bar synthetic run reproduces 168 of the 170 per-field digests
  (168 fields, alerts, drawings) of the tree before this change, BALANCED and FAST. The two that differ are intended:
  `invHits` (the stale pre-R-106 `targetLost` audit rule is fixed) and `drawings` (R-146's label words).
- Stress suite (`run_stress_sutr.py --tag apex_py_hold`, 56 scenarios, then `check_stress.py` with `apex_py.json`): C1, C3
  PASS 56, C4 PASS 55, C6 PASS 51 (n/a 5), C7 PASS 3, C8 PASS, and the M26 invariant counters are 0 on all 56 (they were not
  since G5: `notes/followups.md` §5 item 6). C2 FAIL 55, only on time and packed-key plots (`time_fields`, `id_fields`:
  the checker does not read them yet); C4 FAIL 1 (S02) and C5 FAIL 19, the same counts as before (§5 item 5).

### R-67 start-point export and later start (2026-12-11; ARCH §20.2 R-67, R-93; ECR-1)

What the SUT-R start-point checker reads, per bar, from `records` (one value per bar like every field):

| Fields | Type per bar | Meaning (ARCH §20.2 R-93) |
| --- | --- | --- |
| `r67TUp`, `r67TDn` | tuple `(kind, keyTk, formT, wS, state, price, src)` or `None` | displayed target T after F-30b's update |
| `r67CUp`, `r67CDn` | same tuple or `None` | nearest in-band live candidate c: `lqPool`, side, `st` ∈ {4, 5, 6, 11}, 0.25 ≤ d ≤ 6, smallest d (tv9 comparison), ties to the smaller key (kind, keyTk, formT); a retained out-of-band incumbent is never c |
| `r67KUp`, `r67KDn` | same tuple or `None` | F-30b's stored challenger κ after the update (its fields are c's); `None` = none |
| `r67ChUp`, `r67ChDn` | int | challenger count ch (BALANCED 0 or 1; FAST always 0) |
| `r67NearUp`, `r67NearDn` | tuple of `(src, kind, state, price)` tuples (sorted; a set), or `None` on overflow | near set: `lqPool`, side, `st` ∈ {4, 5, 6, 11}, d ≤ 6.6 (d na: no member) |
| `r67NearNUp`, `r67NearNDn` | int | n, the member count (also when n > K) |
| `r67NearOvfUp`, `r67NearOvfDn` | int 0/1 | n > K: that side's near set is unrecorded (`None`) |
| `r67Dec` | tuple of `(kind, keyTk, formT, rule, q, u)` tuples in execution order, `()` when none, `None` on overflow | decision records: rule 1 registry re-entry (an `lqReg` entry with q ≤ 10u inserted, or merged with a field change; the entry's key), 2 park re-entry, 3 ejection (q > 15u); q = abs(P − C_t) [price], u = `atrE` on t [price] |
| `r67DecN` | int | m, all decisions on t (also when m > M) |
| `r67DecOvf` | int 0/1 | m > M: no decision on t counts as recorded |
| `r67ReRan`, `r67EjRan` | int 0/1 | the registry re-entry pass ran (τ mod 5 = 0 or a push on t); the ejection pass ran (every engine bar; park re-entry runs on the same bars) |
| `atr14` (row 29), `atr200` (114), `atrE` (66) | float (NaN = na) | the units, every bar |

- `kind`, `keyTk`, `formT`, `state` (`st`), `src` are ints (`KD_*`, ticks, epoch ms, 3-14, `SRC_*` with `src` the
  display source); `price` is the price as held; `wS` is epoch ms or `None` (OB, breaker, gap, and a chart swing
  whose pivot bar is < 5: never P). Element orders: `sutr_engine.R67_SEL_FIELDS`, `R67_NEAR_FIELDS`, `R67_DEC_FIELDS`.
- Export time: the bar as it leaves E10. Selection inputs and near sets are **persist** fields: on a bar that is not
  an engine bar they repeat the last engine bar's export (`None` / `()` / 0 before the first). The decision fields are
  **event** fields: no records and both ran flags 0 on a non-engine bar. Units every bar.
- Caps: K = 40 near-set slots per side (the pool cap bounds n, so K = 40 never overflows) and M = 16 decision slots
  (the S9 probe's value); scenario keys `r67_near_k`, `r67_dec_m`.
- wS per kind (R-93), frozen at creation with the key and never changed by a merge (a merged object keeps its
  creating source's wS; `src` shows the display source): chart swing `time[i − 5]`; chart FVG `time[t − 2]`; NR7
  range edge, registry (STF / HTF pivot, PD / PW / PM, session, OR) and HTF FVG: wS = wT0 = formT. `Liq.wT0/wT1/wS`
  and `Ext.wT0/wT1` (sutr_types, ARCH §6.1) carry the window; registry re-entry copies it. wT1 of STF / HTF pivots
  (row bar i + 1) and HTF FVGs (the third candle) is a row-bar open time of the request
  (`sutr_liquidity.row_open_after`: M13's t1 column, the history's at a later start), never formT + tfSec; wT1 is
  not exported. The same-print window [winStart, winEnd) of those kinds is [wT0, wT1) (R-93 "R-11's same print";
  critic round 2, was formT + tfSec).
- R-94 / DEV-53 (rows 134-137): `etaStarUp` / `etaStarDn` and the engine flag (row 54) are what the checker's ring
  class reads (C1: DS = the brute force over the run's own η*; C2: η* = ref_s10_prior's formula at the run's own d);
  `meta.dsCount` names the DS count form (`m17_ds_count`). `tests/run_plain.py --dump PATH` writes a run as the
  checker's input (records, meta with skip, the run's own OHLC).
- `sutr_ranking` counts the bars where c (smallest d) differs from F-30b's rank-1 c (`M17StateX.r67CMismatch`;
  R-93 says they coincide).

**Later start (ECR-1).** `run(..., skip=s)` / `run_df(..., skip=s)` / `scenario['skip']` start the run at candle s
as if it were the chart's first bar, as `run_pinets.mjs --skip` and `repaint_test --mode start` do: bar_index 0,
Pine `var` initialisation, every chart series seeded at candle s (ATR14 first at later bar 13, ATR200 at 199, atrE =
A while ATR200 is na), τ from time as always. Only the request.security series (`sutr_engine.HISTORY_SERIES` = M13)
see candles [0, s): `series_m13` runs on the full candles and is cut at s, then `m13_later_start()` redoes the two
things that read the chart's own previous bar (a level whose TF equals the chart TF is na on the first later bar;
every new-period flag is recomputed as `t1 != t1[1]` on the later chart). `tests/test_r67_export.py` checks the
result against `series_m13` run on the later chart with ref_s4's native `HtfProvider(history=...)` (the harness
model), on synthetic series. R7 intrabars stay those inside the later chart's bars (Pine reads only the current
bar's intrabars). `confirmed` flags, when given as a list, are per candle of the input. `tests/run_plain.py
--later-start S` makes one later-start run (its `--skip` instead cuts the file with no history); comparing a
later-start run with a full run on real data is P6-S1 / VP-R3, which no preparation tool does.

**Alerts** are `{"type", "id", "title", "message", "freq", "bar", "classes", "keys"}`: the bundled `alert()` per
confirmed bar (`id` "alert", `freq` "once_per_bar_close") and one `alertcondition` per firing class
(`id` "alertcondition_<class>", `title` the class title); `classes` and `keys` carry (class, side, level key) for the
parity comparison. **Drawings** are the end-of-run sets of M25 (`Drawings`): `lines` `{x1, y1, x2, y2, role}`,
`boxes`, `labels` `{x, y, yloc, text, role}`, `polylines` `{points: [{index, price}], role}`.

### vpd exports (2026-12-18; TASK SUTR-X; Phase 6 gap G8 follow-up)

`sutr_vpdx.py` gives the VP-D analyser (`phase6/vpd`) the records it reported as NOT COMPUTABLE. It is ADDITIVE:
`VpdxMixin` runs the engine step first and only reads the bar's outputs (`bo`) and state (`es`) afterwards; its
output is the separate key `out["vpdx"]`, never a `records` field, so `run_plain.digest()` (records, plots, alerts,
drawings) is byte-identical with and without it.

| Part | Content |
| --- | --- |
| `tables.probes` | one row per M21 probe resolved or discarded at E2: `bar` (resolve bar), `bar0` (issue bar), `issueT`, `side`, `b` (OE50 bucket), `kind`, `keyTk`, `formT`, `P`, `d`, `pPrior`, `pDisp`, `g`, `s`, `role`, `status` (0 kept, 1 late > 400, 2 HOLE), `y` (O5, kept only), `lag`. Pending probes at the end are counted (`meta.probes.pendingAtEnd`), never rows: rows + pending = issued. |
| `tables.life` | one row per M06 transition (M06OutX.events): `bar`, `kind`, `keyTk`, `formT`, `side`, `obj` (pool / park / watch), `rule` (L4..L11, Z3, Z4, HOLE), `fromSt`, `toSt`, `label`, `gap`, `k`, `j`, `pen`, `wasBest`. Equal one for one to the engine's own `es.m06.eventLog` (scenario `m06_event_log`). |
| `tables.sessions` | one row per level M12 finalised (sessions Asia 3, London 4, NY AM 5, NY PM 9; PD 6, PW 7, PM 8): `bar`, `src`, `startT`, `endT`, `high`, `low`, `exact`. |
| `tables.ltf` | the R7 intrabars M12 read (`time`, `high`, `low`), only when the run shipped lower-TF data. |
| `bars.*` | one value per bar, None off engine bars: `ftA`, `ftB` (d of T+ / T- in ATR), `ftPxUp`, `ftPxDn`, `ftUp` = Π(a,b;H), `ftDn` = Π(b,a;H), `ftNeither`, `ftPUp` (P_up of decided races), on every engine bar with both targets (phase5 `ref_s10_prior.race_triple`, MATH F-34; M17 itself computes it on the last confirmed bar only); `m20PushG`, `m20PushZ`: the tercile and value pushed into the k = H ring on that bar (the rings replay exactly, FIFO of capacity `meta.m20.W_g`). |
| `meta` | `m17_prior_cell`, `H`, `tfSec`, the M20 constants, the probe status codes, the lifecycle zone kinds and state / label names, the session codes and the R7 coverage of DEV-63 (`ltfMin`, `k` = chart minutes / ltfMin, `r7From` = open time of the first chart bar holding an R7 intrabar, None when none does; `k` = 1: R7 unused), the export's counters. |

Usage:

```
out = sutr_vpdx.run_with_export(candles, {"symbol": "BTC", "tf": "60"}, True, inputs={"horizon": "20"})
# run_plain: --vpdx auto|on|off (auto = on with --dump or --stream-dir)
$PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data NQ_1h --dump run.json.gz        # dump key "vpdx", meta.m17_prior_cell
$PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data NQ_1h --stream-dir DIR          # + vpdx.json, vpdx_*.pkl, meta.json, ohlc.json.gz
$PY -I apex/APEX_TESTS/phase6/ref/tests/test_vpdx_export.py -v                              # about 70 s
```

`--stream-dir` now also writes `meta.json` (the dump's meta keys, `skip`, `m17_prior_cell`) and `ohlc.json.gz` (the
run's own window), so `vpd` reads a stream directory like a dump (`read_stream_vpdx(DIR)` reads the exports back).

Additivity proofs (no VP statistic computed):

- Synthetic walk of `test_r67_export` (5 cases: BTC 1h H20 3,000 bars; H60 FAST 2,500; H20 Debug 1,600; NQ 5m
  2,000; H20 `m17_prior_cell` none 1,500): the whole digest and all 170 per-field digests (168 record fields,
  alerts, drawings) equal before (the tree before this change, plain `E.run`) and after (`run_with_export`), re-run
  after the final edit: `323439d8…`, `5c896104…`, `f0e0a6c0…`, `0eea2bbd…`, `9def1fa7…`.
- One real single run, digest only (`run_plain.py --data NQ_1h --last 3000 --digest-only`, the R-72 practice): the
  digest `32a11f0c…ee96ef` is the same before the change, after it with `--vpdx on` and with `--vpdx off`. Only the
  export's row counts were looked at (engine bars 2,987; probe rows 2,716 of 2,743 issued; life rows 2,548; session
  rows 681; first-touch bars 2,570; ring pushes 2,187, none multiple). That run prints NOT OK for a reason that is
  not this change: the invariant counter `xScen_tag` is 8 at HEAD too (`invNonZero`).
- `tests/test_vpdx_export.py` (6 tests, OK). Pre-existing failures, identical on a clean checkout of HEAD and not
  touched here: `test_engine_plain` 2 (the plot list now starts with the R-106 DOL side plot; `--digest-only` rc 1
  from the `xScen_tag` invariant), `test_r67_export` 2 and `test_r94_export` 1 (the record grew after rows 134-137:
  `k4HalfUp`, `k4HalfDn`, `class8`, `class9`). Fixed 2026-12-22 with the R-142 hold (stale expectations).
- Independent verification (2026-12-18, SUTR-X verifier): `tests/test_vpdx_export.py` now 7 tests, OK; the new
  `TestRingPushLogWrap` runs H = 5 (Custom style, W_g = 165) so every tercile ring wraps, and the push log replayed
  into FIFO deques equals the engine's own k = H rings value for value (and nH0..nH2 on every engine bar); the
  H = 20 cases never fill a ring (W_g = 660). Digest identity re-proved against a worktree of the commit before
  SUTR-X on 4 synthetic cases (whole digest and all 168 per-field digests; BTC 1h H20, NQ 5m, NQ 1h with a shipped
  30m R7 series so `r7_coverage` calls `ctx.lower`, NQ 1h prior none) and on the real NQ_1h `--last 3000
  --digest-only` run (`32a11f0c…ee96ef` before, `--vpdx on`, `--vpdx off`; row counts only). Full SUT-R suite at
  HEAD: 17 of 25 files rc 0; the 8 failing files (`test_calibration` 1, `test_engine_plain` 2,
  `test_engine_scaffold` 1, `test_r67_export` 2, `test_r94_export` 1, `test_signal` 1 + 10 errors, `test_sutr_debug`
  3 + 3, `test_sutr_visual` 15 + 22) fail with the identical FAIL/ERROR lists on that pre-SUTR-X worktree, so none
  comes from this export (they follow the R-106 G4/G5 output-set changes; fixed 2026-12-22).

Session trackers take every confirmed valid bar (ARCH §20.2 R-154), so only a window that opens before the chart's
first bar is a partial instance; vpd keeps those out of the VP-D7 checks and lists them (vpd README open
interpretation 23).

### Parity export (2026-12-22; VP-C3, X-PAR, VP-R7; ARCH §20.2 R-157 to R-159)

Record-only fields for the parity comparison. Nothing in the engine reads them, and every earlier field, plot, alert
and drawing is unchanged. `sutr_engine.PARITY_FIELDS` lists them (`VPC3_FIELDS` = the six sets). They are read in
process: `dump_records()` leaves them out, so the files of `run_plain.py --dump` and `r120_replay.py` stay as they were.
**Export time** (R-93): each field describes engine bar t as it leaves E10. On a bar the engine skips, *persist* fields
repeat the last engine bar, *event* fields read their default, and *series* fields have a value on every bar. Prices are
unrounded, times are epoch ms, codes are ARCH integers, flags are 0 / 1. A set is a sorted tuple of member tuples.

| Field | Definition | Recorded | Without a value | ARCH |
|---|---|---|---|---|
| `m03PivotEvents` | (p, side, price, formT) of each chart pivot, p = 3 and 5, side +1 high / −1 low | event, bar i + p | `()` | §3.1 row 03; F-08 |
| `m12SessHL` | (SRC, high, low) of the latest final instance per session (Asia 3, London 4, NY AM 5, NY PM 9) | persist; from the first valid bar with `time_close` ≥ the end | session left out | row 12; R-50, R-154 |
| `m12Exact` | (SRC, 1 EXACT / 0 APPROX) of the same instances | persist | as above | row 12; F-23 |
| `m04Keys` | (kind, keyTk, formT) of each `lqPool` object | persist | `()` | §6.1; R-50, R-93 |
| `m07Records` | (isIfvg, dir, top, bottom, ce, formT, mitig) of `imFvg` and `imIfvg`; top and bottom are the live (cropped) bounds, ce the middle of the whole gap | persist | `()` | row 07; §6.1 `Zone` |
| `m17Ranks` | (kind, keyTk, formT, rank), rank 1 … n within the key's side; a retained out-of-band target is ranked too | persist | `()` | §8.1, §8.3; R-17 |
| `coneStyle` | outline: 0 none, 1 solid, 2 dashed † | persist | 0 | §9.2; F-40 |
| `coneText` | status text: 0 NORMAL, 1 PROVISIONAL, 2 / 3 PROVISIONAL under the 15m-30m / CME cap, 4 U0, 5 NONE † | persist | 5 | R-87 |
| `coneCap` | cap in force on the chart: 0 none, 1 15m-30m, 2 CME † | series | 0 | §6.3; R-87 |
| `coneStatusRaw` | cone status before the cap, coded as `coneStatus` (0 NONE, 1 U0, 2 PROVISIONAL, 3 NORMAL) † | persist | 0 | §6.3 |
| `calDisc`, `calDiscBar` | probes discarded: total since the first bar; on this bar | persist; event | 0 | §4.2 E2 |
| `qReg` | Q_reg: 1 once the tercile is unchanged for ⌈H/6⌉ bars, else (also without a tercile) 0.8 | persist | na | F-43 |
| `m03rc` | M03 reason bits | event | 0 | R-73 |
| `r7From` | `time` of the first chart bar with R7 intrabars, na before that bar; the first bar when k = 1 | series | na (no lower-TF bars supplied) | R-112 (the last 100,000 intrabars, one cut for session H/L, marks and this field) |
| `r7k` | chart TF / ltfTf; 1 above 1h, where no session is read | series | never | §16.1; R-112 |
| `ringN` | #𝓡 after this bar's push | persist | na on a confirmed non-engine bar | F-33; R-162 (b) |
| `apprUp`, `apprDn` | Approaching(T₊), Approaching(T₋) | persist | na on a confirmed non-engine bar | §8.3; F-32; R-162 (b) |
| `pCUp`, `pCDn` | pPrior of the rank-1 candidate c₊, c₋ | persist | na | R-23; F-30b |
| `dIncUp`, `dIncDn` | raw d on t of the target of the previous engine bar, while it is in `lqPool` with st 4, 5, 6 or 11, kept or not | persist | na | R-159 (c) |
| `{T,C,K}{u,d}WT0`, `…Ce`, `…ConfT` | wT0, CE and confT of T, c and the challenger κ per side (`TuWT0`, `KdCe`, …) | persist | na without the object | R-93, R-159 (a); §6.1 |
| `dolTWT0`, `dolTConfT` | the same of the shown target | persist | na | R-142, R-159 (a) |
| `nkUp`, `nkDn` | (kind, keyTk, formT) of each near-set member | persist | `()`; `None` on an overflow, as `r67NearUp` | R-93 |
| `decPx` | (P,) per decision record, in the order of `r67Dec`; P = the price the rule reads (registry re-entry: the entry's, also when it merges) | event | `()`; `None` on an overflow | R-93 |

† ARCH names the states; the numbers are those of `ref_s11_cone.py` and `sutr_types.ConeStatus`.
`…WT0` is formT for every kind (R-159 (a)). Only the export says so: `Liq.wT0` stays None for a chart swing or chart FVG,
`wS` stays R-93's, and no start-point rule recognises a kind by its wT0. `…Ce` = (oTop + oBot)/2 (DOL §5.3), the price itself for a point level, as `dolTCe`.

**Request values of VP-R7** (`sutr_htf.series_m13`, on every chart bar, [1]-shifted; k = H (R1), S (R2), E (R3)). They
are Phase A series, not record fields; `parity.sutr_side(htf=True)` reads them all.

| Series | Definition | na | ARCH |
|---|---|---|---|
| `m13_t1{k}`; `m13_pd…`, `pw…`, `pm…` + `H`, `L`, `T` (existing) | row time; R4-R6 high, low, time | no completed row bar | §16.1 |
| `m13_sw{k}`, `m13_in{k}` | bias S(3) and internal bias I(3) ∈ {−1, 0, +1}, apart; `m13_s{k}` stays the combined state | no completed row bar, or a discarded row | R-157, R-158 (c) |
| `m13_hph{k}`, `m13_hpl{k}` | price of the latest confirmed row pivot high / low, held until the next | before the first pivot | R-157 (c) |
| `m13_hphT{k}`, `m13_hplT{k}` (H, S) | open time of that pivot's row bar | as the price | R-157 (c) |
| `m13_hphN{k}`, `m13_hplN{k}` (H, S) | open time of the row bar after the pivot's | as the price | R-97 |
| `m13_hphU{k}`, `m13_hplU{k}` (H, S) | unswept flag: 1 while no row bar after that pivot's bar has traded strictly beyond its price (raw; an equal print keeps it) | never (0 without a pivot) | R-159 (b) |
| `m13_rfvDir`, `m13_rfvTop`, `m13_rfvBot`, `m13_rfvT` (R1) | FVG of the row bar: direction 0 without one, bounds, open of the previous row bar (the middle one of a gap) | bounds at direction 0; time without a predecessor; all before the first completed row bar | R-158 (b), R-163 (b) |
| `m13_phN{k}`, `m13_plN{k}`, `m13_warm{k}` | event form of the N element beside `m13_ph{k}`; 1 once both pivots exist | off the event | R-97 |

- `protH` / `protL` already follow R-158 (a) on every bar (na outside their state of S(5)).
- **Proof** (synthetic): S01 (1,500 bars) plain with alert classes 8-15 on, from a later start (skip 250) and under `RAW_COMPARE`, and
  the 20-bar R-154 fixture: all 334-389 earlier per-field digests (records, plots, plot order, alerts, drawings, M13
  series) are equal before and after. Tests: `tests/test_vpc3_export.py` (35).

## Parity contract (VALIDATION_PLAN §1.2, OT T8 extended)

For every exported series x on bar i after the declared warm-up:
- integers, booleans, states, reason codes, event flags, keys: `x_P(i) == x_R(i)`;
- floats: `abs(x_P − x_R) ≤ 1e-9 · max(1, abs(x_R))`, `na == na`;
- alerts: identical sets of (bar, class, side, key, message);
- drawings: identical end-of-run object sets (type, x, y, text) for markers, outcome tags, target lines, path and
  cone points.

Every residual difference is classified as (a) a SUT-P defect, (b) a SUT-R defect, (c) a PineTS divergence from the
OT §5 register (R-1 … R-12) or (d) an architecture ambiguity. Only (c) may remain, and it must be named. Consequences
for SUT-R: exported floats must be computed in the order Pine computes them where rounding matters (Wilder RMA
seeding, nine-digit operator rounding where the Phase 5 references document it); integer codes must use the numbers
ARCH fixes (lifecycle states, N codes, alert classes) and, where ARCH fixes only names, the mapping the probe
declares (AI-R2). HTF aggregation follows `run_pinets.mjs --agg session` with `[1]` + `lookahead_on` (§1.1).

## Scope

SUT-R reproduces every module whose output reaches the parity contract or the Phase 6 statistics. Three modules feed
only M25 objects outside the compared drawing sets and the M26 dashboard (ARCH §3.1 rows 11, 15, 19) and are
excluded: **M11** Auction Engine (OPTIONAL-OFF; a run with "Auction context" ON is refused), **M15** Feature Registry
(per-bar snapshot for the tables), **M19** Setup Engine (setup tags). Display-only inputs (colours, text size, label
position) are not modelled. Tables (V3) are not compared.

## Open items (architecture ambiguities, class (d) candidates)

Recorded while writing the scaffold; each states the reading SUT-R uses until ARCH or the probe settles it.

- **AI-R1. Plots 11-12 name no side.** `Stop price [L3]` and `CRR′ [L2]` are single plots, but M22 computes a stop
  and CRR′ per side. SUT-R exports whatever M23 puts in `stopShown` / `crrPShown`; proposed reading: the live
  scenario's side while a scenario is LIVE, else the leading side, else na. The per-side values stay in
  `M22Out.plan[±1]`.
- **AI-R2. Numeric codes and the `key0` hash.** ARCH fixes numbers for the lifecycle states, N codes and alert
  classes, but only names for kinds (`KD_*`), sources (`SRC_*`) and the other state models, and VALIDATION_PLAN §1.3
  names a "`key0` hash" that ARCH never defines. SUT-R exports the key triple as three fields (`_p up key0` = keyTk,
  `_p up kind`, `_p up formT`); the probe must either export the same triple or define the hash so both sides
  compute it. Kind numbers follow ARCH's listing order from 0, consistent with DOL §3.1 (BUFVG = 2, BEFVG = 3).
  Ruled by §20.2 R-50: the built S3 constants (KD 0-5, 8-10; SRC 0-14), the triple as `key0`; applied 2026-12-10.
- **AI-R3. "Lifecycle event code per side".** Undefined when several objects of one side change state on one bar.
  SUT-R's field is `M06Out.evCode[σ]` = a destination state number. Fixed by the lifecycle writer (AI-L3) to DOL
  §5.4: of the side's events with destination 7, 8, 9, 10, 11, 12 or 13 (touch 6 and revert 4 are per-object
  records only), the object with the lowest `rank` at t−1, unranked objects (watches, state 3, out of band) last,
  ties by the smaller key (kind, keyTk, formT); 0 when there is none. The interface flags are the selected event's.
  (The scaffold's earlier proposal, "best target first, else the priority 13, 12, 9, 10, 8, 7, 11, 6, 14", is
  withdrawn.) The probe must match.
- **AI-L1 … AI-L25. Lifecycle (M06, `sutr_lifecycle.py`).** Each reading is stated in full in the module docstring;
  in short:
  - AI-L1 dead-key push: ARCH §6.2 "terminal states 8, 9, 12, 13, 14" vs DOL §3.3/§5.2 "7b, 8 and zone 12"; SUT-R
    pushes at 7b, 8 and zone 12 (not 9/AH, already pushed at 7b; not HOLE 13, status unknown).
  - AI-L2 registry raid-drop and the HOLE clearing of `lqReg` push no dead key (unspecified).
  - AI-L3 the per-side aggregate (above, AI-R3); whether the flags are "any object" or the selected event's: the
    selected event's; `M06OutX.evAny[σ]` keeps the "any" view.
  - AI-L4 zone partial: ARCH "zone 4/5 → 11 touched but fill < δ" (and no zone-delivery row) vs DOL Z3/Z4
    (trade-through from 3/4/5/6/11; 12 at fill ≥ 0.5): DOL.
  - AI-L5 touch on states 3 and 11 undefined: L4 moves 4/5 → 6 only; touch attributes on 4/5/6 only; parked zones
    take Z2-Z4 only.
  - AI-L6 `KD_GAP` is a zone for merging (`ZONE_KINDS`) but a point level for the lifecycle (DOL §5.3): L-rules.
  - AI-L7 ARCH §3.1 row 06 lists "M01 GAP" as input; the GAP flag is open beyond P (DOL §6.1): event flag from the
    open, M01's gapBar only copied out.
  - AI-L8 k, j: ARCH "closes since ts" vs DOL `t − ts` (bar_index); they differ after skipped engine bars, where a
    bar difference can jump over k = 2: SUT-R counts engine closes.
  - AI-L9 maxAway: A′ (DOL Z2, ARCH §6.2) vs A_u (MATH F-12); zones only (DOL AI-3) vs every candidate (MATH F-12):
    A′, every live candidate (M06 never reads it).
  - AI-L10 ARCH E3 names lqPool and lqWatch only; DOL adds imPark and the registry: all four.
  - AI-L11 a parked zone's state: ARCH "13 … or parked" vs DOL "pool states": any `st` accepted, Z4 → 11, Z3 → 12;
    a non-zone in imPark raises.
  - AI-L12 Watch FIFO eviction (> 32) has no transition: evicted without an event, counted, episode unresolved.
  - AI-L13 order inside E3 beyond "descending loops": pool, park, watches of t−1, append new watches, registry.
  - AI-L14 duplicates in the dead-keys ring: not pushed twice.
  - AI-L15 A′ na or ≤ 0: pen na, label NONE, maxAway unchanged; transitions unaffected.
  - AI-L16 event codes: shock TR ≥ 3·A′; displacement's A unspecified → A′; MSS post hoc, not M06's.
  - AI-L17 ARCH §6.2 gives the segment break to M04 (E6); ARCH §4.2 E3 and DOL AI-19 to M06 at the start of E3:
    E3. "Window it cuts" = every object present.
  - AI-L18 TradingView rounds float comparisons to 9 digits, PineTS does not: raw default (= `Liq.touched` /
    `tradedThrough`), scenario `"m06_compare": "tv9"` switches.
  - AI-L19 invariant 2 at E3 is checkable only as duplicate live keys and a new point candidate within 0.10·A_conf
    of its merge class: both counted.
  - AI-L20 S8 "inside E6's reported ranges": E6 gives one value per TF, GAP inside the denominator (rows sum to
    100, 15m 100.1): `compare_e6` reports the per-TF value and the cross-TF min-max.
  - AI-L21 VALIDATION_PLAN test 6 "levels jumped over are terminal next bar" vs ARCH/DOL (8 or 7b on the gap bar):
    ARCH (plan untouched).
  - AI-L22 a trade-through on a non-engine bar (dataOK false) is no lifecycle event; counted at the next engine bar
    (`inv6_untradedSince`, DOL inv 6).
  - AI-L23 repeated partial crops are events 11 → 11 (Z4 lists 11 as a source).
  - AI-L24 `tradedBest[σ]` counts any trade-through of the best target (L6, L7, Z3, Z4).
  - AI-L25 the dead-keys ring is M06's state but M04's arrival guards push to it (edge E-5): `push_dead()`.
- **R-L1 … R-L25. Liquidity (M04, M05, M07, `sutr_liquidity.py`).** Each reading is stated in full in the module
  docstring; in short:
  - R-L1 FVG quality gate (ARCH §17.4 fvgQMin, DOL T9): no quality formula in ARCH/MATH; not applied, ON raises.
    Ruled by §20.2 R-10 (MATH F-11b): applied 2026-12-10 (gate ON, q ≥ 0.45; see the docstring).
  - R-L2 origin lockout: every candidate (ARCH §6.2, MATH F-12) vs zones only (DOL AI-3, LIQ-05): zones only.
  - R-L3 HTF zone maxAway at arrival: DOL Z1 "arrival gap/A" vs MATH F-12 (empty window on the arrival bar): DOL,
    floored at 0, 0 when A is na. Ruled by §20.2 R-1: A′ instead of A (applied 2026-12-10).
  - R-L4 dead keys: ARCH "every terminal state" vs DOL (7b, 8, 12, arrivals; ejected registry levels re-enter): M04
    pushes arrival rejections only, and never a key that is live in the pool (the key triple is not unique across
    sources; verifier fix).
  - R-L5 insert order: ARCH §4.2 E6 list vs DOL §3.5 sequence: DOL.
  - R-L6 registry levels enter the pool only through re-entry (countEq false); RC_REENTRY on registry and park entries.
  - R-L7 PD/PW/PM: M12Out vs M13Out; M13Out has no window start (formT): M12 levels first, else M13 + pdT/pwT/pmT,
    else NotImplementedError (interface gap).
  - R-L8 M13 pivots carry tfSec only: `row` attribute, else tfSec against the style's nominal rows. Ruled by §20.2
    R-11: pivots carry their row, `src` from the row (applied 2026-12-10; the tfSec fallback is gone).
  - R-L9 styles: Swing "HTF swings" = HTF only; sessions OFF above 1h in every style (R-11; verifier fix); Custom =
    Day Trading column; EQ regions OFF
    keeps de-duplication; OB, breakers, opening gaps ON raise (v2-only definitions or the M12 break calendar).
  - R-L10 same print: within 0.5 tick on the anchor bar or inside the print's own window; chart prints = swings and
    range edges.
  - R-L11 anchor scan limited to 300 bars (older bars assumed untraded); tfOpenBar unused; the scan starts at the END
    of the formation window (R-11, DOL §3.3: pivots at confT, HTF FVGs at confT, windows at their end); the display
    anchor (same print) is still found from formT (verifier fix). An HTF FVG enters on its arrival bar only while price
    is strictly outside the gap: a touch rejects it (R-163 (a)).
  - R-L12 HOLE inside an arrival window: not inserted, no dead key (ARCH §6.2 vs DOL AI-19 on the segment-break owner);
    the whole formation window is scanned, no 300-bar cap (R-3; verifier fix). Times are compared: a HOLE bar that
    opens after the window's first instant T0 blocks, also when it is the first bar in the window (R-161 (a)).
  - R-L13 re-entry into a full pool: strictly nearer than the farthest non-incumbent, which is trimmed; park re-entry
    every bar (no cadence given).
  - R-L14 ejected HTF zones: event 13, then imPark with st 3 (ARCH "13 or parked" vs DOL "imPark holds 3-6, 11");
    park eviction event 14; registry eviction no event.
  - R-L15 "farthest" ties: the larger key goes; merge ties to the earliest member.
  - R-L16 tracker mitigation thresholds, crop, inversion (strict close beyond the far edge, wins), age 500; HTF FVGs
    not tracked in imFvg.
  - R-L17 void merge: same kind, extended at t−1, untouched, Liq live; union bounds, key kept.
  - R-L18 iFVG upkeep (close back through, > 2 closes inside, age 500) from DOL_V2_MIGRATION M050 only.
  - R-L19 regions: centre (lo+hi)/2 (DOL, not MATH's mean); primary = nearest (pPrior is t−1's at E7); cap 40 total
    (ARCH) vs per side (DOL); SRC_IMB has no family bit; RC_FRESH left to M17. Ruled by §20.2 R-13/R-57: families
    per member, zone members in the imbalance family only (applied 2026-12-10).
  - R-L20 merge tolerance at creation only (DOL §5.5) vs VALIDATION_PLAN X-MERGE "no same-side pair within 0.10·A":
    A growth brings pairs within tolerance later (NQ 1h smoke: 361 of 1987 bars). The plan is not edited.
  - R-L21 registry entries merged into another member re-merge every tau mod 5 = 0 bar: idempotent; a merge that
    changes no field is not listed in `M04Out.merged` (R-4; verifier fix).
  - R-L22 eligibility {4, 5} (MATH F-12) vs {4, 5, 6, 11} (DOL AI-1): not M04's; left to the ranking writer.
  - R-L23 (rulings follow-ups, 2026-12-10) a chart FVG gated out by F-11b (q < 0.45 or q na) is tracked in `imFvg`
    (mitigation, inversion, age) but has no `Liq` and opens no zone; the void merge (R-L17) needs the earlier zone's
    `Liq` live, so the next consecutive FVG does not extend a gated one but opens its own zone and is gated on its
    own q (an FVG that does extend a live zone is not gated again); the BOS tracker steps before the FVG test of the
    bar, so a BOS on bar t counts for an FVG confirmed on bar t; A″ =
    nz(ATR14[t−2], A_t) is read from the Phase A series `atr14`; an HTF arrival's `maxAway` term uses the arrival
    bar's own high/low against A′.
  - R-L24 (R-72 group C, 2026-12-11) "farthest" (trim, registry / park caps) and "strictly nearer" (re-entry into a
    full pool) compare abs(P − C) in price in both comparison modes (R-L15: A_t and atrE are positive common factors,
    so the order is the same); under `tv9` the price distance is rounded to nine digits. A Pine form that divides by
    A_t or atrE first and compares d could resolve a near tie (within 5e-10 after rounding) the other way; that would
    be a DEV-51 class (d) residual for the architect, not a SUT-R defect (`notes/r72_coverage.md` group C).
  - R-L25 (R-72 group C, 2026-12-11) the guards `A_t > 0`, `A' > 0`, `A'' > 0` (F-11b) and `atrE > 0` are MATH
    §0.3's "Zero and sign" rule written out (A ≤ 0 or na → INVALID), so they are operators and round under `tv9`;
    A'' and atrE are read as ATR units under that rule. On S02 (stress, flat block) A'' = 6.76e-12 rounds to 0, so
    the chart FVG of bar 1,001 has q na and is gated out; a Pine form relying on x/0 = na instead of a guard would
    give it a q (class (d) candidate).
- **AI-K1 … AI-K24. Ranking (M17, `sutr_ranking.py`).** Each reading is stated in full in the module docstring; in
  short:
  - AI-K1 retention: ARCH §8.3 "immediately when the incumbent dies" only vs DOL §8.3 / AI-4 (retain while live and
    0 < d ≤ 6.6, below 0.25 too; ARCH §8.2's RT_math note presupposes it): DOL; leaving (0, 6.6] is a BAND death,
    d = 0 is not retained. Ruled by §20.2 R-16: 0 ≤ d ≤ 6.6, d = 0 included (fixed in the verification,
    2026-12-10).
  - AI-K2 a retained incumbent outside the band is ranked and listed in `M17Out.ranks` (DOL §8.1) although ARCH §8.3
    ranks in-band candidates only (the scaffold said "in-band keys").
  - AI-K3 ties: ARCH orders by pPrior only; DOL adds smaller d, then smaller key (lexicographic (kind, keyTk, formT)).
  - AI-K4 eligible states: ARCH "Active" vs MATH F-12 {4, 5} vs DOL AI-1 {4, 5, 6, 11}: DOL (closes R-L22).
  - AI-K5 leading side: ARCH "the other side has no in-band target" vs MATH F-31 "T− is none": F-31 (ARCH's wording
    lets both sides lead when both T are retained outside the band).
  - AI-K6 Approaching: derived 4 ↔ 5 on every pool object in 4/5 (ARCH §6.2) vs "T or any eligible candidate" (DOL);
    RC_APPROACH on live objects; `approachingUp/Dn` is T's predicate in any state; stBar untouched.
  - AI-K7 the d_app fallback never binds (pPrior is na only when d is na); implemented, bound cases counted.
  - AI-K8 ring window: bar_index [t−499, t] (ARCH "500 confirmed bars") vs RT_pine slot form vs 500 engine bars;
    option `m17_ring_window`. AI-K9 the ring includes bar t. AI-K10 DS only on warm bars.
  - AI-K11 η*: MATH F-33 η vs ARCH/DOL logit(pPrior); equal up to float rounding (can reorder exact ties); option
    `m17_eta_form`. Ruled by §20.2 R-18: logit of the clamped pPrior in both cells, now the default `dol` (the
    default was `arch`; fixed in the verification, 2026-12-10).
  - AI-K12 MATH F-33 text "binary_search_leftmost" vs ARCH §8.4 / DOL AI-6 rightmost + equality fix: bisect_right;
    option `m17_ds_count` = `tv9_fix` for the Pine nine-digit form.
  - AI-K13 ETA50: §8.5 "Detailed/Debug only" vs §4.2 E10 and BUILD_PLAN S10 interfaces: computed every engine bar,
    copied to `geom` in Detailed/Debug; p0(d) vs p0(d̃) identical; "> 120" = 999 (S10 export code).
  - AI-K14 first-touch on raw d of both T (NaN without both), on the last confirmed engine bar.
  - AI-K15 no role-1 probe while T is outside [0.25, 6] (DOL AI-5 covers only below 0.25; ARCH "always probed").
  - AI-K16 probe population: ARCH/scaffold "nearest Active" vs DOL "nearest eligible": DOL.
  - AI-K17 p^disp uses the O5 shift (ARCH keeps one set of per-bucket sums), bucket b(d̃).
  - AI-K18 `tgtChgWhy` numbers are SUT-R's (X-WHY names causes, ARCH numbers none): 1 first, 2 lifecycle, 3 eject,
    4 trim, 5 band, 6 challenger, 7 unexplained (AI-R2).
  - AI-K19 M17 writes RC_APPROACH and RC_IMMINENT; RC_FRESH, RC_PRIOR_SWEEP and RC_ROUTE_* have no owner and an
    undefined unit; not written. Ruled by §20.2 R-14 (M17 owns RC_FRESH, RC_PRIOR_SWEEP and RC_ROUTE_*): RC_PRIOR_SWEEP and
    RC_ROUTE_* are written since the verification (2026-12-10; readings AI-K25, AI-K26); RC_FRESH since the rulings
    follow-ups (2026-12-10; reading AI-K27), from `M12Out.tdIdx`.
  - AI-K25 (verification) RC_PRIOR_SWEEP: a `bo.m06` event with toSt 7 or 8 on side σ within the last 24 engine bars
    (bar t included) sets the bit on every `lqPool` object of side σ.
  - AI-K26 (verification) RC_ROUTE_* on T only: the open route (C_t, P_T); live (4, 5, 6, 11) `lqPool` objects other
    than T: `_FVG` opposing FVGs by near edge (KD_FVG_DN for +1, KD_FVG_UP for −1), `_POOL` same-side point kinds,
    `_RANGE` KD_RNG_H/L; `_PROT` M03's protH/protL inside the route; counts in `M17OutX.route`.
  - AI-K20 the prior cell can flip after warm-up when lvr becomes na, which ARCH §8.4 says cannot happen; counted.
  - AI-K21 `sutr_types.asset_class` omits ARCH §8.2's `syminfo.type == "futures"` clause; f_pPrior uses
    `asset_class_arch`; mismatches counted. Ruled by §20.2 R-22: `asset_class` itself applies the clause (applied
    2026-12-10); `asset_class_arch` delegates, so the mismatch counter stays 0.
  - AI-K27 (rulings follow-ups) RC_FRESH: set on every `lqPool` object whose `confT` falls in the current or the
    previous trading day, `trading_day_index(confT, tdTpl) >= tdIdx - 1` (`sutr_types.trading_day_index`: the
    template's day roll, CME +6 h, FX +7 h, EQUITY 0 h New York, counted in weekdays with Saturday and Sunday rolled
    to Monday; CRYPTO and no template use UTC days). With no `bo.m12` the bit is not written (counted in
    `M17StateX.freshNoM12`); an `M12Out` without `tdIdx` raises `NotImplementedError`.
  - AI-K22 Classic zone: T of the shown side; another leading side takes over after 2 consecutive engine bars
    (immediately when nothing is shown or the shown side has no T); with no leading side the side is kept while its
    T exists; updated every engine bar.
  - AI-K23 comparisons: `m17_compare` = `tv9` by default since R-72 (`raw` = the PineTS diagnostic); Φ is the NR
    erfc (`m17_phi`).
  - AI-K24 dTk = round(|P − C| / mintick) (ARCH gives no formula); imPark is not ranked.
- **AI-S1 … AI-S34. Signal (M23/M24, `sutr_signal.py`).** Each reading is stated in full in the module docstring.
  AI-S1 … AI-S24 were ruled in §20.2 (table below). Added with the rulings:
  - AI-S25 N4 covers the whole tier-A window (POOR part and remainder) on the decision or entry bar (§12.2 C-Cost,
    N4's "FOMC +38 min (A)" example, ref_s13 rung 8); §12.3's N14 text does not name the remainder. The t + 2 test of
    the BALANCED confirmation uses the same flag of the entry bar (`M14Out.tierEntry1` at t + 1).
  - AI-S26 R-42 "gap risk unknown: no session template" fails N2. Read from `M22Out.gapUnknown` when present, else from
    an INCOMPLETE side plan whose `tradeReason` says so. `M22Out.gapUnknown` (default False) is in `sutr_types` since
    2026-12-10; the flag or the plan reason fails N2.
  - AI-S27 classes 10-12 come from the one selected lifecycle event per side (DOL §5.4 / R-5: destinations 7b-13,
    lowest rank at t−1, unranked last, ties by the smaller key): 8 → class 10 only when ranked at t−1, 9 → 11,
    10 → 12; any other selected destination fires none of them.
  - AI-S28 type tags: ARCH names none per class and no position. SUT-R puts the tag after "(not an edge)": 1/2 [L4]
    (plus one tag per line), 3/4/6 [L3], 5/7 [L4], 8 [K2·L4], 9-12 [L3], 13 [L1], 14 [L2], 15 [L3], provisional [L3].
  - AI-S29 classes 9-12 name the object as shown at the previous engine bar (it left the pool at E3): M24 keeps a
    one-bar snapshot of T± (name, price, DS) and a name cache of pool keys; the distance is (P − C_t)/A_t.
  - AI-S30 plot 17 while a scenario is live follows §13.6 / R-47 (fixed in the verification, 2026-12-10): N19
    whenever the leading side's scenario is live, N18 on the arming bar, na on emission bars, else the first failing
    check in §12.3 order (the draft kept §12.3's order and showed N15/N16 first, against the ruling).
  - AI-S31 §3.1 row 23 lists M23's inputs without M14, but N4 and the placebo permission need the event windows;
    M23 reads `M14Out` (legal: M14 runs at E1).
  - AI-S32 ring order (R-59 D9): records closing on one engine bar enter the rings by (exit bar, open order).
  - AI-S33 plot 12 under fixed sizing: CRR′ (the plot's title), not CRR′_fix.
  - AI-S34 clock times in messages ("from 14:35", "the 15:20 bar") are the bar's open time, New York.
- **AI-R4. Reason code on non-NEUTRAL bars.** §12.3 defines the first failing check for the leading side; the value
  of plot 17 on an emission bar (all checks pass) is not stated. SUT-R: na on emission bars; N18 while BALANCED is
  pending; N19 while the leading side's scenario is LIVE.
- **AI-R5. Alert class 9 has no place in the bundled order.** ARCH §14 lists 14 classes in priority order; "Leading
  target traded through" (9) is missing. SUT-R puts it right after "new leading target" (8).
- **AI-R6. Titles not fixed yet.** The Pine input titles (ARCH §17.5 gives labels, `contracts/apex.json` does not exist
  yet) and the probe plot titles (`probes/apex_probe.pine` does not exist yet). `INPUT_TITLES` and the `_p …` titles
  are provisional; the integrator aligns them once S20 and the probe fix them. The probe may pack flags into bitmask
  plots (§1.3); the record keeps them unpacked.
- **AI-R7. Plot 16 on the real-time bar.** The volatility percentile is a Phase A global (computed every bar), while
  ARCH §4.3 V5 anchors every display at the last confirmed bar. SUT-R exports the engine value `M09Out.pct`
  (persisting on the unconfirmed bar); if SUT-P plots the global series, plot 16 differs on the real-time bar only.
- **AI-R8. One "K4 gate on" plot, two gates.** The gate exists per (outcome, H) for O1 and O5 (§10.5); plot 18 is
  one value. SUT-R exports the gate of the outcome behind the displayed Reach (O1, the best target) at the selected
  H (`M21ResolveOut.k4On`).
- **AI-R9. The math reference predates RT_pine P-1.** `apex_math_reference.py` computes W_blk without the
  ⌈W_cal/250⌉ floor and B_max with + 2; ARCH (RT_pine) floors W_blk and adds 3. SUT-R follows ARCH
  (`derive_constants`; `tests/test_types.py` documents the difference).
- **AI-R10. Engine-step names clash with research ids.** ARCH §4.2 steps E0-E17 share names with research experiments
  (e.g. "E16 A.6" confirmation, "E17 T6" fills). In this directory "step E14" is the engine step; research ids are
  written "research E16".

Known items already registered elsewhere (not repeated): VALIDATION_PLAN AI-V1 … AI-V10.

### Open after the integration (2026-12-11), and their status after the rulings follow-ups

The provider groups recorded their own readings in `notes/<group>.md` (RF-*, RS-*, AI-H* / AI-M* / AI-E*, RV-*,
AF-* / AR-*, AC-*, AI-V* / AI-D*). `notes/integration.md` §3 merges all of them, deduplicated, into 83 rows
(A-1 … A-83). ARCH §20.2 R-70…R-92 ruled every row; `notes/rulings.md` lists the SUT-R follow-ups F-1 … F-22 and
`notes/followups.md` records how each was applied (all applied or checked, 2026-12-11). The items this list used to
carry, with their status:

- **Comparison mode (A-12, A-13): ruled (R-72), applied in every module with a float operator (2026-12-11).** `tv9`
  is the default; 21 keys switch M01-M10, M13, M17 (two keys), M18, M20-M26 (`sutr_engine.R72_KEYS`; M12 and M14
  have no float operator), and `sutr_engine.RAW_COMPARE` switches them all to raw for the class (c) re-run. The
  per-module sites and proofs are in `notes/r72_coverage.md` (groups A, B, C). The last sites (`vol_dq`,
  `cost_params`, `pick_stop`, `step_m20`'s ATR guards) take their module's key since critic round 2
  (`notes/followups.md` §4 item 1); no site stays `tv9` under `RAW_COMPARE`.
- **`vState` numbers (A-42): ruled (R-73), applied.** Exported as −1 WARMUP … 2 EXPANDED.
- **Record packing (A-4): ruled (R-73), SUT-R's packings adopted.** Titles (AI-R6): still provisional until
  `contracts/apex.json` exists (S20).
- **HTF_AGE clock (A-32): ruled (R-82), applied.** Trading time net of the template's breaks.
- **`f_crrP` and the placebo geometry (A-55): ruled (R-88), applied.** `f_crrP(side, S, D)`.
- **Rung 7 (A-54): ruled (R-85), applied.** M14 exports `evTierB`.
- **Volume chip (A-6), events chip (A-8), failed-break machine (A-21), alert 13 (A-41), sessIn on daily charts
  (A-39), holidays and HOLE (A-14), Manual costs (A-2), creation-bar merges (A-1), PAV text (A-83), AC-9 window
  (A-59):** ruled (R-70, R-74, R-75, R-76, R-80, R-83, R-85, R-89); the changes among them are applied.
- **Parity checker requests (A-64; ECR-V1, ECR-V2):** ruled (R-91); they bind the comparison layer, not SUT-R.
- **R-67 start-point export: applied (2026-12-11, R-93).** Rows 115-133 export the selection inputs, the near sets
  and the R-53 decision records natively; ECR-1's later start (`skip`) keeps the HTF history like
  `run_pinets.mjs --skip`. wT1 of STF / HTF pivots and HTF FVGs is the next row bar's open (R-93), read from M13's
  t1 column (round 2). (a) The same-print window `winEnd` of those kinds is wT1 since critic round 2 (R-11's
  [wT0, wT1); no field changed on the four data-lab sets, `notes/followups.md` §4 item 2); wS (= wT0) is exact. (b)
  `sutr_htf.series_m13` builds its `HtfProvider` without ref_s4's `history`; the engine therefore runs it on the full
  candles and cuts (`m13_later_start`). A native `history` argument would remove the fix-up.
- **Level learner input (V-LEARN):** was not read by any module; now modelled (`sutr_calibration` AC-20, the
  readings in `notes/followups.md` §2).
- **M01 and M13 comparisons:** now switched too (`m01_compare`, `m13_compare`, both in `RAW_COMPARE`).
- **Memory on BTC 5m:** `tests/run_plain.py --digest-only` streams the record to disk (`notes/followups.md` §4 item 5).
  BTC 5m from 2017 (1,037,604 bars) completed with a peak RSS of 2,954 MB, against the ≈ 6 GB in-memory estimate.

## Design rulings (2026-12-06; 2026-12-11)

The lead architect ruled on every open item above in `apex/APEX_ARCHITECTURE.md` §20.2, "Design rulings 2026-12-06" (ids R-1…R-55; R-56…R-59 were added by the independent rulings check the same day). The residual rulings R-60…R-66 (2026-12-10) are folded into the tables below and the lists at the end of this section. The governing text was then corrected in ARCH, MATH, DOL, FORECASTING, the REGISTRY and BUILD_PLAN S7-S20.

**What SUT-R must do:**
- Where a ruling adopts SUT-R's reading, keep it.
- Where a ruling differs, change the module. Each such change is listed under "Code follow-ups" at the end of this section.
- Comparison mode: since ARCH §20.2 R-72 (2026-12-11) the default is `tv9` (TradingView's nine-digit operator rule) in every module; `raw` stays as the PineTS diagnostic, and a residual that the raw re-run explains is class (c) (VALIDATION_PLAN DEV-51).
- The SUT-R integration rulings R-70…R-92 (2026-12-11) rule every row of `notes/integration.md` §3 (A-1…A-83), the verifier's residual and the items listed under "Open after the integration" above. Their map is "Integration rulings (2026-12-11)" at the end of this section, and their code follow-ups are in `notes/rulings.md`.

**Ruling for each item:**

| Item | Ruling | Effect on SUT-R |
|---|---|---|
| AI-R1 plots 11-12 | R-49 | adopted (LIVE scenario's frozen I and decision-bar CRR′, else the leading side's plan, else na) |
| AI-R2 codes, `key0` | R-50 | **change** (applied in the rulings follow-ups, 2026-12-10): KD/SRC numbers follow the built S3 constants (`KD_OB_UP` 4, `KD_OB_DN` 5, 6-7 reserved, `KD_RNG_H` 8, `KD_RNG_L` 9, `KD_GAP` 10; `SRC_*` 0-14 as in R-50) in `sutr_types`; `ZONE_KINDS` (merge class) = KD 2-5 and 10, `LIFE_ZONE_KINDS` (lifecycle zones, R-56) = KD 2-5; `key0` = the triple, no hash |
| AI-R3 lifecycle event code | R-5 | adopted (DOL §5.4 selection; the earlier priority list stays withdrawn) |
| AI-R4 plot 17 | R-47 | adopted (na on emission bars, N18 pending, N19 live) |
| AI-R5 class 9 order | R-51 | adopted (directly after class 8) |
| AI-R6 titles | R-51, R-73 | provisional until S20 fixes them in `contracts/apex.json`; the packings are R-73's |
| AI-R7 plot 16 | R-49 | adopted (engine value, held on the unconfirmed bar) |
| AI-R8 plot 18 | R-49 | adopted (O1 gate at the selected H) |
| AI-R9 B_max | R-40 | adopted (ARCH: floor ⌈W_cal/250⌉, + 3); applied to `apex_math_reference.py` by its owner (commit 0f79526) and asserted by `apex/APEX_TESTS/math/test_apex_math_reference.py` (2026-12-11) |
| AI-R10 step names | — | no ruling needed; this directory's convention stands |
| AI-L1 dead-key push | R-2 | adopted (7b, 8, zone 12, arrival guards only) |
| AI-L2 raid-drop / HOLE | R-2, R-3 | adopted (no dead key) |
| AI-L3 aggregate | R-5 | adopted (flags = selected event; `evAny` any-object); parked zones are ranked last even when they still hold a stale `rank` from their last E10 in `lqPool` (DOL §5.4; fixed in the verification, 2026-12-10) |
| AI-L4 zone partial | R-6 | adopted (DOL Z1-Z6, CE δ = 0.5) |
| AI-L5 touch on 3 and 11 | R-6 | adopted (touch moves and updates only 4-6) |
| AI-L6 `KD_GAP` | R-6 | adopted (point lifecycle, zone merge class) |
| AI-L7 GAP flag | R-7 | adopted (open beyond P) |
| AI-L8 k, j | R-7 | adopted (engine closes) |
| AI-L9 maxAway | R-1 | **change** (done in the verification, 2026-12-10): A′, unchanged while A′ na, kept on lifecycle zones only (KD 2-5, R-1, R-56); point levels are no longer written |
| AI-L10 E3 collections | R-7, R-3 | adopted (pool, park, watch, registry) |
| AI-L11 parked zone state | R-6 | adopted (`st` 3, keeps `maxAway`, `fill`, key) |
| AI-L12 watch FIFO eviction | R-7 | adopted (counted, no event, unresolved) |
| AI-L13 E3 order | R-7 | adopted (segment break → pool → park → watches of t−1 → new watches → raid-drop) |
| AI-L14 ring duplicates | R-2 | adopted (unique FIFO 64) |
| AI-L15 A′ na | R-7 | adopted |
| AI-L16 event codes | R-7 | adopted (shock TR ≥ 3·A′; displacement A′; MSS is M03's) |
| AI-L17 segment-break owner | R-3 | adopted (M06 at the start of E3) |
| AI-L18 nine-digit comparisons | R-72 | **change**: `tv9` is the default in every module (operators round to nine digits, built-ins compare raw); `raw` is the PineTS diagnostic |
| AI-L19 invariant 2 | R-8 | adopted (creation bars only) |
| AI-L20 S8 ranges | R-9 | adopted (per-TF and cross-TF min-max, differences explained) |
| AI-L21 test 6 | R-9 | adopted (8 or 7b on the gap bar; VALIDATION_PLAN DEV-43) |
| AI-L22 non-engine trade-through | R-7 | **change** (done in the verification, 2026-12-10): the next engine bar tests the max high / min low over the bars since the last engine bar (≤ 500 bars back) and stamps the event on itself; `inv6_untradedSince` is checked bar by bar at the end of E3 |
| AI-L23 repeated crops | R-6 | adopted (11 → 11 events) |
| AI-L24 `tradedBest` | R-7 | adopted (L6, L7, Z3, Z4) |
| AI-L25 ring ownership | R-2 | adopted (one write path `f_pushDead`, M06 state, M04 guards call it) |
| R-L1 FVG quality gate | R-10 | **change** (applied in the rulings follow-ups, 2026-12-10): the gate is **kept**; MATH F-11b in `sutr_liquidity.fvg_quality` (q ≥ 0.45 on chart FVGs, with the BOS-within-3-bars term from the swing-5 BOS tracker `_bos_step` in `M07StateX`); HTF FVGs ungated; "ON raises" removed; gated FVGs are tracked in `imFvg` with no `Liq` and counted in `M07OutX.gated` |
| R-L2 origin lockout | R-1 | adopted (zones only) |
| R-L3 HTF zone at arrival | R-1 | **change** (applied in the rulings follow-ups, 2026-12-10): the arrival-bar term uses A′ = ATR14[1] (not A_t), floored at 0, 0 when A′ is na (`sutr_liquidity.zone_arrival`) |
| R-L4 dead keys | R-2 | adopted |
| R-L5 insert order | R-4 | adopted (DOL §3.5 governs ARCH §4.2 E6) |
| R-L6 registry path | R-4 | adopted (re-entry only, `countEq` false, `RC_REENTRY` on registry and park entrants); the merge path now carries `RC_REENTRY` too (applied in the rulings follow-ups, 2026-12-10) |
| R-L7 PD/PW/PM | R-11 | adopted (`formT` = R4-R6 `time[1]`); `M13Out.pdT`/`pwT`/`pmT` added to `sutr_types` (applied in the rulings follow-ups, 2026-12-10) |
| R-L8 pivots carry tfSec | R-11 | **change** (applied in the rulings follow-ups, 2026-12-10): `PivotEvent.row` ("HTF" / "STF") in `sutr_types`; M04 takes `src` from the row (SRC_HTF / SRC_STF) and raises `NotImplementedError` for an M13 pivot without a row |
| R-L9 styles | R-11 | adopted |
| R-L10 same print | R-11 | adopted |
| R-L11 anchor scan | R-11 | adopted (≤ 300 bars; `tfOpenBar` display only; HTF FVGs from `confT`) |
| R-L12 HOLE in an arrival window | R-3, R-161 (a) | **change** (applied 2026-12-22): the test compares times (HOLE bar's open > T0), no longer the bars after the first one in the window; not inserted, no dead key |
| R-L13 re-entry into a full pool | R-4 | adopted (strictly nearer than the farthest non-incumbent) |
| R-L14 ejected HTF zones | R-6 | adopted (event 13, then park) |
| R-L15 "farthest" ties | R-4 | adopted (larger key goes) |
| R-L16 tracker thresholds | R-12 | adopted |
| R-L17 void merge | R-12 | adopted |
| R-L18 iFVG upkeep | R-12 | adopted |
| R-L19 regions | R-13 | **change** (applied in the rulings follow-ups, 2026-12-10): centre = (lo + hi)/2 (already so); families counted per member by `sutr_liquidity.member_families` (a zone member counts in the imbalance family only, R-57), `Region.nFam` |
| R-L20 merge tolerance | R-8 | adopted (VALIDATION_PLAN DEV-44) |
| R-L21 re-merge every τ mod 5 | R-4 | adopted (a no-op re-merge is not counted) |
| R-L22 eligibility | R-15 | adopted ({4, 5, 6, 11}) |
| R-L24 operand of "farthest" / "strictly nearer" | R-72, R-4 | SUT-R reading (2026-12-11): abs(P − C) in price, rounded under `tv9`; a divided-first Pine form is a class (d) candidate |
| R-L25 ATR guards (A, A′, A″, atrE > 0) | R-72, MATH §0.3 | SUT-R reading (2026-12-11): operators (the "Zero and sign" rule), rounded under `tv9`; a guard-free Pine form is a class (d) candidate |
| AI-K1 retention | R-16 | **change** (done in the verification, 2026-12-10): retain while 0 ≤ d ≤ 6.6 (d = 0 included) |
| AI-K2 out-of-band incumbent listed | R-15 | adopted |
| AI-K3 ties | R-17 | adopted (pPrior, d, key) |
| AI-K4 eligible states | R-15 | adopted |
| AI-K5 leading side | R-17 | adopted (MATH F-31) |
| AI-K6 Approaching | R-17 | adopted (every pool object in 4/5) |
| AI-K7 d_app guard | R-17 | adopted (guard only, counted) |
| AI-K8 / K9 / K10 ring window | R-18 | adopted (`bar_index` [t−499, t], bar t included, DS on warm bars) |
| AI-K11 η* | R-18 | adopted (logit of the clamped pPrior in both cells; the default `m17_eta_form` was the pre-ruling `arch` and is `dol` since the verification, 2026-12-10) |
| AI-K12 leftmost vs rightmost | R-18 | adopted (rightmost + equality fix; MATH F-33 corrected) |
| AI-K13 ETA50 | R-19, R-63 | adopted (every engine bar; Detailed/Debug only; `ETA50_GT120 = 999` = "> 120 bars", a censored label; None = no target) |
| AI-K14 first touch | R-19 | adopted |
| AI-K15 role-1 probe | R-20, R-64 | adopted (none while T is outside [0.25, 6]; T in its own bucket also during challenger periods, as `role1` already does) |
| AI-K16 probe population | R-20 | adopted (nearest eligible) |
| AI-K17 pDisp shift | R-20 | adopted |
| AI-K18 `tgtChgWhy` | R-21, R-62 | adopted (1 first, 2 lifecycle, 3 eject, 4 trim, 5 band, 6 challenger, 7 unexplained; 5 is the d band only, a state exit is 2/3/4, as `_death_cause` already does) |
| AI-K19 RC owners | R-14 | **change**: M17 writes `RC_FRESH` (from M12 `tdIdx`), `RC_PRIOR_SWEEP` (7b/8 on that side in the last 24 engine bars), `RC_ROUTE_*` (T_σ only); M05 writes `RC_REGION_MULTI`, `RC_CONFLUENCE`. Done in the verification (2026-12-10) for `RC_PRIOR_SWEEP` and `RC_ROUTE_*` (AI-K25, AI-K26); `RC_FRESH` (applied in the rulings follow-ups, 2026-12-10) from `M12Out.tdIdx` (reading AI-K27) |
| AI-K20 prior cell flip | R-22 | adopted (per bar, counted, ring kept; ARCH §8.4 corrected) |
| AI-K21 asset class | R-22 | **change** (applied in the rulings follow-ups, 2026-12-10): `sutr_types.asset_class` applies ARCH §8.2's `syminfo.type == "futures"` clause; `sutr_ranking.asset_class_arch` delegates to it |
| AI-K22 Classic zone | R-19 | adopted |
| AI-K23 comparisons, Φ | R-72 | **change**: `m17_compare` = `tv9` and `m17_ds_count` = `tv9_fix` by default; the rank sort stays raw (a built-in); Φ = the Pine's erfc |
| AI-K24 dTk, imPark | R-19 | adopted |
| AI-S1 transition rule | R-47 | adopted |
| AI-S2 BALANCED confirmation | R-47 | adopted |
| AI-S3 A_c | R-47 | adopted (raw consensus; na never abstains) |
| AI-S4 cooldown clock | R-47 | adopted |
| AI-S5 check readings | R-47 | adopted; `M01Out.stdChart` (default True) and the M14 split `evPoor`, `evPoorEntry2`, `evMarginal` are in `sutr_types`, and `sutr_signal` reads `stdChart` (applied in the rulings follow-ups, 2026-12-10) |
| AI-S6 "Range needed" | R-47 | adopted (U0 fails N7 in both settings) |
| AI-S7 O7 conventions | R-44 | adopted |
| AI-S8 scenario display | R-44 | adopted |
| AI-S9 placebo | R-48, R-88 | adopted; **change** (R-88): `f_crrP(side, S, D)` with the placebo's own D = a·A (read by `sutr_signal` through `ctx.api`) |
| AI-S10 mirror | R-44 | adopted |
| AI-S11 plots 11-12 | R-49 | adopted |
| AI-S12 message = decision bar | R-51 | adopted |
| AI-S13 formatting | R-51 | adopted (`format.mintick`, no thousands separator, U+2212) |
| AI-S14 templates for other classes | R-51 | adopted; every class 1-12 message adds "(not an edge)" and its type tag (present; checked 2026-12-10) |
| AI-S15 dedupe | R-51 | adopted |
| AI-S16 class triggers | R-51 | adopted |
| AI-S17 toggles | R-51 | adopted |
| AI-S18 provisional sweep | R-51 | adopted |
| AI-S19 CRR′fix | R-51 | adopted; the label reads "CRR′fix" (present; checked 2026-12-10) |
| AI-S20 M24 placement | — | no ruling needed (code organisation) |
| AI-S21 out of scope | — | no ruling needed (BUILD_PLAN S15b / M25) |
| AI-S22 `sm` | R-47 | adopted |
| AI-S23 `checkBits` | R-47 | adopted |
| AI-S24 arming and confirmation | R-47 | adopted |

**Other rulings that bind SUT-R:**
- **R-25** HOLE: a gap net of the template's scheduled breaks > 4 h.
  - **R-60** (2026-12-10): strictly > 4 h; HOLE is not a holiday rule, so the CME holiday halt (exactly 4.0 h net) is not a HOLE, and a full-day closure is.
- **R-26** break membership: B_e ≥ `time_close`.
  - **R-66** (2026-12-10): the horizon end is the open of the time-exit bar in trading time, so k_b ≤ H − 1 from the entry bar.
- **R-27** k_b in trading time.
- **R-30** session template map (futures with a CME/CBOT/COMEX/NYMEX prefix → CME, other futures → none, forex → FX,
  crypto → CRYPTO, stock/fund/dr/index → EQUITY, any other type → none) and **R-40** (ref_s12 D12) ρ_tpl = 1.0 with no
  template: `sutr_types.session_template`, `rho_key` and `default_template` (the engine's W_blkτ sizing).
- **R-28** no template → `slotIdx` na.
- **R-33** RVOL stores per-session mean volume per bar.
- **R-34** wV warm-up and na volume.
- **R-36** U0 plots 13-14 pooled.
- **R-37** 0.42156.
- **R-42** no template → INCOMPLETE "gap risk unknown".
- **R-45** verdict in gross R, the 30 − 1e-9 guard and the S15 tolerances.
- **R-53** `atrE` = A while ATR200 is na.
- **R-56** (rulings check) point trade-throughs from state 3 too (DOL L6-L7); lifecycle zones are KD 2-5, range edges and `KD_GAP` follow the point rules; after skipped bars the window's max high / min low replace high_t / low_t in every E3 price test (L4, L6-L7, Z2-Z4).
- **R-57** (rulings check) region families are counted per member; a zone member counts in the imbalance family only, so a lone HTF FVG is one family.
- **R-59** (rulings check) `ref_s15_o7` D4, D8, D9, D11-D15 adopted as written (D9: rings of 300 closed records per role, closed in (exit bar, open order)).
- **R-61** (2026-12-10) S10 T5 on RESEARCH charts: ES 5m skip ≥ 1,000 **and** DS compared from bar 1,349 of the later run.
- **R-65** (2026-12-10; VALIDATION_PLAN DEV-49) start-point parity: ≥ 98% tail agreement for all five outputs; targets keep the strict 2·H rule; for marker event, state, stop and CRR′ the 2·H rule applies to disagreements not attributed to plot 17 = N0, N5, N7, N8, N15, N16 or N19 on the qualifying or emission bar, to a difference in the Hys-B or cone-status part of the V check, or (state, stop, CRR′) to a marker disagreement in [t − H − 1, t]. N18 never attributes. SUT-R applies it after its largest start offset.

**Code follow-ups for this directory** (status after the rulings follow-ups, 2026-12-10; every item checked against
the ARCH §20.2 text, the lead-architect rulings and the rulings check):
- `sutr_types` (all applied 2026-12-10):
  - KD/SRC renumbering (R-50): `KD_OB_UP` 4, `KD_OB_DN` 5, 6-7 reserved, `KD_RNG_H` 8, `KD_RNG_L` 9, `KD_GAP` 10;
    `SRC_SWING` 0 … `SRC_SWING_INT` 14; `ZONE_KINDS` = {2, 3, 4, 5, 10} (merge class), `LIFE_ZONE_KINDS` = {2, 3, 4,
    5} (lifecycle zones, R-56);
  - `asset_class` futures clause (R-22): a root maps to its class only when `syminfo.type == "futures"`;
  - `M13Out.pdT/pwT/pmT` and `PivotEvent.row` (R-11);
  - `M01Out.stdChart` (R-47; default True until `sutr_foundation` sets it);
  - M14 POOR/MARGINAL split (R-47): `M14Out.evPoor`, `evPoorEntry2`, `evMarginal`;
  - `atrE` fallback (R-53): `atr_e(a, atr200)` = A while ATR200 is na, else max(A, ATR200);
  - `M12Out.tdIdx` / `tdTpl` and `trading_day_index(t_ms, tpl)` (R-14, for `RC_FRESH`);
  - `M22Out.gapUnknown` (R-42, AI-S26); `Region.nFam` (R-57).
  - template map and ρ_tpl (R-30, R-40 / ref_s12 D12; fixed in the verification, 2026-12-10): `session_template`
    (the R-30 map; names = `TD_RULES` keys, so the M12 provider can fill `tdTpl` from it), `rho_key` (ARCH §10.4 with
    "none" = 1.0, equal to `ref_s12.rho_tpl` on every template and TF tested) and `default_template`; the old mapping
    gave non-CME futures ρ 0.68 and unlisted types (e.g. cfd) ρ 0.19. `sutr_engine` sizes a manual template through
    `rho_key` too (daily 0.71, weekly 1.0).
- `sutr_liquidity` (all applied 2026-12-10):
  - F-11b quality gate (R-10): `fvg_quality`, the swing-5 BOS tracker `_bos_step` (`M07StateX`), gate q ≥ 0.45 on
    chart FVGs, HTF FVGs ungated, "ON raises" removed; `M07OutX.gated` counts the FVGs tracked without a `Liq`;
  - arrival `maxAway` with A′ = ATR14[1], floored at 0, 0 while A′ is na (R-1); HTF FVG arrivals carry
    `RC_SRC_HTF`;
  - region centre (lo + hi)/2 (already so) and families per member, zone members in the imbalance family only (R-13,
    R-57): `member_families`, `Region.nFam` (the old `bin(mask).count("1")` counted source bits);
  - `RC_REENTRY` on every registry and park entrant, the merge path included (R-4);
  - M13 pivots: `src` from the row, a pivot without a row raises (R-11);
  - origin lockout and the HTF-zone fallback on `LIFE_ZONE_KINDS` (R-56).
- `sutr_lifecycle` (done in the verification, 2026-12-10): non-engine trade-through window, used by every E3 price
  test (L4, L6-L7, Z2-Z4, the watch penetration and the raid-drop; R-7, R-56); `maxAway` on zones only (R-1); parked
  zones unranked in the aggregate (R-5). Checked again 2026-12-10: its own zone set equals
  `sutr_types.LIFE_ZONE_KINDS` after the renumbering (asserted in `tests/test_types.py`).
- `sutr_ranking` (done in the verification, 2026-12-10, `RC_FRESH` in the follow-ups):
  - retention at d = 0 (R-16);
  - η* default = logit of the clamped pPrior (R-18);
  - the RC owners of R-14: `RC_PRIOR_SWEEP` and `RC_ROUTE_*` (verification); `RC_FRESH` from `M12Out.tdIdx`
    (applied 2026-12-10, reading AI-K27);
  - export the rank-1 key and `pPrior` for the F-30b replay (`M17OutX.rank1Key`, `rank1P`; R-23);
  - `asset_class_arch` delegates to the corrected `asset_class` (R-22, applied 2026-12-10).
- `sutr_signal` (done in the signal delivery and the verification):
  - "(not an edge)" and type tags on classes 1-12, the "CRR′fix" label, `f_crrP` read (checked present 2026-12-10);
  - also R-5 selection for classes 10-12, R-42 N2, R-59 D9 ring order, complete `checkBits` (R-47);
  - in the verification (2026-12-10): plot 17 precedence (N19 while the leading side is live, N18 pending; R-47) and
    the N18 part of `checkBits["M"]` evaluated completely;
  - applied 2026-12-10: `stdChart` read from `M01Out.stdChart`; N2 reads `M22Out.gapUnknown` or the plan reason.
- `apex_math_reference.py`: B_max + 3 and the W_blk floor, applied by its owner (commit 0f79526, 2026-12-06); `apex/APEX_TESTS/math/test_apex_math_reference.py` asserts it (2026-12-11).
- Residual rulings 2026-12-10:
  - no change for R-60 (HOLE strictly > 4 h; SUT-R reads `holeBar` from M01's Phase A series, so the rule lands in
    `sutr_foundation`), R-61 (S10 T5 bound; a gate setting, no SUT-R code), R-62 (`_death_cause`), R-63
    (`ETA50_GT120` = 999) or R-64 (`role1`);
  - R-66 (horizon end k_b ≤ H − 1) is applied in `sutr_sessions.step_m12` (k ≤ H − 1 from the entry bar) and
    `sutr_risk.step_m22` (BALANCED: k_FAST ≤ H, k = k_FAST − 1; forecast_risk VFR-2);
  - R-65 / DEV-49 and R-67 / R-68 / DEV-50 / DEV-52: the start-point checker (P6-S1 / VP-R3) is
    `../tools/start_point_check.py` (usage, inputs and readings SP-16 … SP-27: `../tools/README.md`; 120 synthetic
    tests). It reads per bar from both runs plot 17 (`reasonCode`), the Hys-B state (`vState`), the cone status
    (`coneStatus`), the LIVE flag (`sgState`), the marker event (`markEvt`), the R-93 export (`r67*`), `atr14`,
    `atr200`, `atrE` and `engine`, plus each run's OHLC and bar times (`sutr_dump(..., candles=...)`). Do not run it
    on real data before Phase 6 reads P6-S1.

**Interfaces the provider files fill** (added to `sutr_types` by the follow-ups; the module-writer files read them;
all filled, the plain run reads every one): `M01Out.stdChart` (scenario `chart_is_standard`); `M02Out.atrE` through `atr_e`; `M12Out.tdIdx` and
`tdTpl` (the template name `"CME"`, `"FX"`, `"EQUITY"`, `"CRYPTO"` or None; `trading_day_index`); `M13Out.pdT`,
`pwT`, `pmT`; `PivotEvent.row` on every M13 pivot; `M14Out.evPoor`, `evPoorEntry2`, `evMarginal`;
`M22Out.gapUnknown`.

**Test and smoke status before the integration (2026-12-10).** Module-writer tests and smokes passed with labelled
stand-ins for the providers that did not exist yet; a plain run stopped at the first missing provider. Superseded by
"Integration status" below.

**S9 milestone T5 ruling (2026-12-11; ARCH §20.2 R-67…R-69, VALIDATION_PLAN DEV-50).** In `tools/start_point_check.py`,
the hook `attribute_targets()` applies R-67 to the targets and R-68 (the seed law) to the ATR-unit float plots. Under
R-67, a target disagreement is attributed only by one of four causes:
- W: later bar j < 13;
- P: a pre-start selection input that is absent or different in the other run and live by its own run's bars;
- U: a recorded ejection or re-entry straddle, with the units recomputed from OHLC;
- S: a release ≤ 2 bars after an attributed bar.

Anything unrecorded is unattributed. Attributed bars other than W are capped at 2% of the compared bars. The offsets
are 0 / 5,000 / 20,000 plus the prime 5,003. Markers are also attributed through their side's target when that
target's disagreement is P-, U- or S-attributed. The record needs, for both runs, the per-side selection inputs (key,
wS, kind, state, price), the near-set exports, the M04 decision records, and ATR14 / ATR200 / atrE. No SUT-R code was
edited with this ruling.

**R-67 export definitions (2026-12-11; ARCH §20.2 R-93).** R-93 fills the two gaps of `notes/followups.md` §4
item 2. The near set of a side is every `lqPool` object of that side with `st` ∈ {4, 5, 6, 11} and d ≤ 6.6
after E10, as (src, kind, state, price) plus the count; K ≥ 32, and a count > K is unrecorded. `wT0` is formT
for every windowed kind: chart bar t0 − 9 (range edge), the row bar holding an STF/HTF pivot, the middle HTF
FVG candle, the completed period's open (R4-R6 `time[1]`), and the session or OR start instant in its home
zone. wS = wT0 for those kinds. R-93 also fixes the nearest in-band candidate (F-30b's c), the challenger
export (κ, ch) and the decision records (rules 1-3, effectual decisions only, M ≥ 16 plus a count,
`reRan`/`ejRan`). SUT-R follow-ups: the native export; `winEnd` of STF/HTF pivots and HTF FVGs set to the next
row bar's open, not formT + tfSec (wrong on M rows); and later-start runs that keep the HTF history, as
`run_pinets.mjs --skip` does. No SUT-R code was edited with this ruling.

**Integration rulings (2026-12-11; ARCH §20.2 R-70…R-92, VALIDATION_PLAN DEV-51).** These rulings settle every row of `notes/integration.md` §3 and the residuals listed above. "change" means SUT-R code must change; the file:function list is in `notes/rulings.md`.

| Items | Ruling | Effect on SUT-R (status 2026-12-11: `notes/followups.md`) |
|---|---|---|
| A-1 (creation-bar outward merge) | R-70 | adopted as built (judged at insertion prices; `mergePairsLater`) |
| verifier: M17 → M04 trim read | R-71 | adopted (t − 1 read); the back-edge is recorded as E-7 |
| A-12, A-13, AI-L18, AI-K23 (comparisons) | R-72 | **change**: `tv9` default everywhere; `raw` = PineTS diagnostic; **applied** |
| A-4, A-22, A-42, AI-R6 (packings, titles) | R-73 | **change**: `vState` −1…2; **applied** |
| A-5…A-11, A-17 (DQ subsystems, chip, class 14) | R-74 | **change**: N0 text from M09's slot counter after bar 513; **applied** |
| A-2 (Manual costs) | R-75 | **change**: inputs default 0; INCOMPLETE iff c = 0; percent fee in bp; **applied** |
| A-14 (`time_close`) | R-76 | **change**: one `bar.timeClose` in M12, M14, M22; **applied** |
| A-15 (integInH) | R-77 | adopted |
| A-16 (`engineStart`) | R-78 | optional (Phase B only); **applied** (`afterStart`) |
| A-18, A-19, A-33, A-35; the R-1 arrival after skipped bars | R-79 | **change**: FIX span on the R-56 window; arrival = its own high and low; **applied** |
| A-20…A-29 (structure) | R-80 | adopted |
| A-30, A-31, A-34 (ladder, s_k, missing TF) | R-81, R-161 (b) | adopted; s_k = 0 whenever q_k = 0 (**change**, applied 2026-12-22) |
| A-32 (HTF age) | R-82 | **change**: age net of the template's breaks; **applied** |
| A-36, A-37, A-39 (ltfTf, breaks) | R-83 | **change**: grid 15 with OR15 / 30 / 60; **applied** |
| A-38, AI-K27 (RC_FRESH at the day roll) | R-84 | **change**: tdIdx(confT − 1 ms); **applied** |
| A-40, A-41, A-54, A-75, IG-1 (events) | R-85 | **change**: `evTierB`, N4 name and minutes, class-13 window; **applied** |
| A-3, A-43…A-48 (volatility) | R-86 | adopted (shock validity flag, as built) |
| A-49…A-52 (forecast) | R-87 | adopted |
| A-53, A-55, A-56 (stop, CRR′) | R-88 | **change**: `f_crrP(side, S, D)`; **applied** |
| A-57…A-62, A-83 (calibration) | R-89 | adopted |
| A-63, A-66…A-68, A-70, A-71, IG-2 (visual) | R-90 | **change**: N4 and N11 numbers from the M14 and M17 exports; **applied** |
| A-64, A-65, A-69, A-72…A-74 (debug, oracles) | R-91 | **change**: aggregate flags strict on event 13; **applied** |
| A-76…A-82 (signal, ranking, liquidity) | R-92 | adopted |

## Integration status (2026-12-11; re-run after the rulings follow-ups the same day)

Details, the change requests applied or left open and the full list of open ARCH ambiguities: `notes/integration.md`.

**Unit tests** (`python -I tests/test_<x>.py`, stdlib `unittest`; re-run after the R-72 verification, 2026-12-11):

| File | Tests | File | Tests |
|---|---|---|---|
| `test_types.py` | 42 | `test_calibration.py` | 31 |
| `test_engine_scaffold.py` | 22 | `test_sutr_htf.py` | 30 |
| `test_engine_plain.py` | 18 (1 retired, always skipped) | `test_sutr_sessions.py` | 50 |
| `test_foundation.py` | 50 | `test_sutr_volatility.py` | 62 |
| `test_structure.py` | 57 | `test_sutr_forecast.py` | 23 |
| `test_liquidity.py` | 91 | `test_sutr_risk.py` | 34 |
| `test_lifecycle.py` | 52 | `test_sutr_visual.py` | 45 |
| `test_ranking.py` | 48 | `test_sutr_debug.py` | 56 |
| `test_signal.py` | 71 | `test_engine_verify.py` | 4 |
| `test_r67_export.py` | 37 | `test_r94_export.py` | 7 |
| | | **all 20 files** | **830, all pass** (critic round 2) |

The skipped test is `TestRawComparePreRound2` (NQ 1h and ES 5m full runs). **Retired 2026-12-23:** it compared with stored
digests of the SUT-R before R-72 round 2; the rulings R-161, R-162 and R-163 change `s_k`, the hole test, the export on
non-engine bars and the HTF FVG arrival on purpose, so the digests are stale. They are not re-based: a digest of today's
code would prove nothing about that commit. It passed when it was last run, before these rulings; it is no pass now.

`apex/APEX_TESTS/phase6/tools/tests/` (the start-point checker 2.1): `test_start_point_check.py` 120,
`test_start_point_adversarial.py` 23, `test_start_point_ring.py` 19 (the DEV-53 ring class, ETA50, the flattened
probe export), all pass (critic round 2).

`test_engine_plain.py` runs 500 NQ 1h bars twice through every provider: the run completes (E0-E17, Phase C, audit),
`records` holds exactly `RECORD_FIELDS` and `plots` exactly the 53 plot titles (the 18 data-window plots first),
every invariant counter and the audit are 0, the two runs are bit-identical, an unconfirmed last bar with the
provisional sweep input carries the persist fields, and `m17_prior_cell = "none"` gives the NONE cell on every bar.
Since the rulings follow-ups it also runs `RAW_COMPARE` (the R-72 / DEV-51 class (c) re-run: same schema,
invariants 0, the same selection outputs on these bars) and the level learner Off on 1,500 bars (V-LEARN / X-LEARN:
p_disp = clamp(p_prior), and only pDisp and the K3 / K4 readouts move). Since R-72 group C it also checks the registry
(`R72_KEYS` / `RAW_COMPARE` equal the keys the sources read, and an invalid value of each key stops an 80-bar run
naming the key, so every switched module reads its key), (until R-161) the pre-round-2 digests under `RAW_COMPARE` (retired)
and the streamed record (`StreamEngine`, `digest_stream`, `--digest-only`) against the in-memory digest. Since the R-72
verification it also checks that plots 9-10 (`reachUp` / `reachDn`) bucket d with `m25_compare`, as the K4 label does
(`TestReachBucketCompare`; `notes/r72_coverage.md` last section).

**Smokes with `--plain`** (every module from its SUT-R file; NQ 1h 2,000 bars unless the script says otherwise;
operation counts and invariants only): all 14 scripts exit 0 with every invariant and check counter 0 (foundation,
lifecycle, liquidity, ranking, signal, structure, calibration, sutr_forecast, sutr_htf, sutr_risk, sutr_sessions,
sutr_volatility, sutr_debug, sutr_visual). Without `--plain` they keep their labelled stand-ins (the isolation runs of
each writer); in that mode, too, all 14 exit 0 with every counter 0.

**Dataset runs** (`tests/run_plain.py`; FAST and BALANCED, each with the ARCH prior cell and with
`m17_prior_cell = "none"`; BALANCED / arch and FAST / none run twice for determinism):

| Run (`--data`) | Bars (engine bars) | ms per bar: B·arch / F·arch / B·none / F·none | Invariants, audit | Repeat runs |
|---|---|---|---|---|
| NQ 1h, full file (`NQ_1h`) | 6,271 (6,258) | 3.62 / 7.51* / 3.92 / 3.67 | 0 on all 4; audit clean | identical |
| ES 5m, full file (`ES_5m`) | 16,786 (16,773) | 2.92 / 2.88 / 2.88 / 2.81 | 0 on all 4; audit clean | identical |
| NQ 5m, last 25,000 (`NQL_5m --symbol NQ --last 25000`) | 25,000 (24,987) | 2.90 / 2.87 / 2.87 / 2.86 | 0 on all 4; audit clean | identical |
| BTC 1h, last 10,000 (`BTC_1h --last 10000`) | 10,000 (9,987) | 3.04 / 3.02 / 3.20 / 3.05 | 0 on all 4; audit clean | identical |
| GC 1h, full file (`GC_1h`) | 1,087 (1,074) | 3.61 / 3.62 / 3.62 / 3.68 | 0 on all 4; audit clean (no cone at the end) | identical |
| GC 1h vendor, full file (`GC_1h_vendor --symbol GC`) | 6,067 (6,054) | 3.73 / 3.64 / 3.70 / 3.79 | 0 on all 4; audit clean | identical |

B = BALANCED, F = FAST; arch = ARCH §8.2's prior cell, none = `m17_prior_cell = "none"`. Every run recorded 113 fields
(114 since `atr200`) and 53 plots and ends with the M26 invariant-hits plot 0. The runtimes are wall time per bar, measured on a shared
4-CPU machine while other agents' jobs were running, so they are upper bounds. The starred figure ran under heavier
load, while the default-mode smokes and other jobs ran too. The NQ 1h B·arch figure comes from a re-run at low load
(the first measurement was 7.44 under the same load), and the NQ 5m B·arch figure from the second of its two runs (the first was 5.84).

**Re-run after the rulings follow-ups (2026-12-11, `SUTR_VERSION` 1.1-rulings; B·arch, `--twice`).** NQ 1h full:
6.75 ms per bar, peak RSS 181.6 MB. ES 5m full: 5.39 ms per bar, 273.0 MB. Both under heavier load than the table:
the stress suite and other jobs ran at the same time. Both runs ended with invariants 0 and a clean audit, and both
repeats gave an identical digest. The operation counts below are unchanged, row by row, and each run records 114
fields. BTC 1h, last 40,000 bars, one run: 11.32 ms per bar (five to six processes), 338.4 MB, invariants 0. Estimates
for the multi-year histories (`notes/followups.md` §3.6): NQL 5m 209,752 bars in 10-38 min at ≈ 1.3 GB; BTC 1h from
2017, 86,469 bars, in 4-16 min at ≈ 0.6 GB; BTC 5m from 2017, 1,037,604 bars, in 52 min to 3.2 h at ≈ 6 GB in
memory (≈ 5.7 KB per bar of record). Measured since R-72 group C with `--digest-only` (the record streamed to disk):
BTC 5m from 2017 in one run, nice 10, with Phase 5's PineTS jobs running at the same time. The 1,037,604 bars took
4.71 ms per bar (83 min). Peak RSS was 2,954 MB, a transient of the load and the Phase A series; while streaming,
RSS was 1.6-1.95 GB. Invariants were 0 and the audit clean (`notes/r72_coverage.md` group C). Run a BTC 5m
determinism repeat as a second `--digest-only` process, or with `--digest-only --twice`.

**Input sweep (2026-12-11, `notes/followups.md` §3.2).** 36 combinations were run on each of NQ 1h (last 1,800 bars),
ES 5m (last 1,800) and BTC 1h (last 1,500), 108 runs in all. They cover the four styles, FAST / BALANCED, both prior
modes, Horizon 5 / 10 / 20 / 120, Range needed Full, Detailed / Debug, the Classic DOL look, V-MAXOBJ, V-ALERTS with
the provisional sweep on a live last bar, V-LEARN, V-COST, V-COST0, V-STRESS, V-EVENTS, the engine start date and
the CME template. Every run completed with invariants 0 and a clean audit. The level learner input was inert before
this pass and is modelled now (`sutr_calibration` AC-20). `sisterSwept` (RESEARCH, not built in v1) and
`randomBaseline` (an OPTIONAL-OFF Debug layer) stay inert.

ES 5m has 16,786 bars in the data lab, so the ≥ 20,000-bar 5m run is NQ 5m (last 25,000 bars). On the 1h charts the
two prior modes give bit-identical records. This is expected: ARCH §8.2's RESEARCH cell needs a chart TF ≤ 15 min, so
the ARCH cell is NONE on every 1h bar. On the 5m charts they differ.

Operation counts (`tests/run_plain.py`; the same in all four configurations of a dataset):

| Run | M03 pivots | M04 inserted / merged / arrival-rejected / events | M06 events | M07 new FVG / to M04 / HTF | M12 levels | M13 new D / W / M | M21 issued / resolved / discarded |
|---|---|---|---|---|---|---|---|
| NQ 1h | 1,884 | 3,243 / 1,538 / 99 / 2,663 | 5,297 | 805 / 567 / 35 | 1,427 | 275 / 55 / 12 | 6,138 / 5,833 / 278 |
| ES 5m | 5,226 | 3,990 / 1,122 / 32 / 3,270 | 6,819 | 2,034 / 1,564 / 8 | 316 | 61 / 11 / 2 | 13,592 / 13,513 / 53 |
| NQ 5m 25k | 7,802 | 5,988 / 1,694 / 39 / 4,972 | 9,726 | 2,898 / 2,266 / 12 | 473 | 91 / 17 / 3 | 21,023 / 20,900 / 75 |
| BTC 1h 10k | 3,268 | 4,946 / 2,063 / 71 / 3,876 | 8,156 | 1,211 / 931 / 60 | 2,159 | 420 / 59 / 13 | 11,607 / 11,195 / 348 |
| GC 1h | 346 | 551 / 241 / 22 / 459 | 860 | 110 / 88 / 5 | 242 | 46 / 8 / 1 | 745 / 661 / 0 |
| GC 1h vendor | 2,061 | 3,112 / 1,389 / 105 / 2,323 | 5,515 | 1,819 / 570 / 30 | 1,419 | 273 / 55 / 12 | 6,360 / 5,951 / 384 |

The runs also produce reports, which are not violations. `mergePairsLater` counts pair-bars: same-class pairs of live
candidates within the merge tolerance that invariant 2 does not judge. These are pairs of older members, which
R-8 / DEV-44 let drift together after creation, and creation-bar pairs where an outward merge moved a price (A-1 in
`notes/integration.md`).
`xBandRetained` counts retained incumbents outside the X-BAND [0.25, 6] that R-16 still allows (A-69).
`gapUnchecked` is 1: the X-GAP oracle needs the previous bar's ATR, which is na on the first engine bar.

**Stress suite** (`run_stress_sutr.py --tag apex_py`, all 56 scenarios of `apex/validation/stress/out/manifest.json`;
results in `apex/validation/stress/out/results/apex_py/`, git-ignored):

All 56 scenarios run to completion (C1) with the invariant-hits plot 0 on every bar of every run: the full run on
all 56; the prefix run on the 51 scenarios that have one; and on the three realtime scenarios (S47, S48, S48b),
every intrabar tick (64 in all) plus the post-confirmation bar. That covers 136,888 full-run bars. The two
20,000-bar runs are S45 (real 1m) and S46 (synthetic, object-heavy). The suite took 12 min wall time as three
parallel processes on a shared 4-CPU machine with other jobs running (about 7.9 ms per full-run bar there). The
suite's pre-registered statistics are not computed here.

Re-run after the rulings follow-ups (2026-12-11, `SUTR_VERSION` 1.1-rulings, three parallel `--only` parts): the
same result. All 56 scenarios completed (C1), and the invariant-hits plot was 0 on every bar of every run: 136,888
full-run bars, the 51 prefix runs, and the 64 realtime ticks plus 3 post-confirmation bars of S47, S48 and S48b.

## Rules for module writers (checklist)

1. Implement exactly the signatures above in the named file; add private helpers freely. Put tests in
   `tests/test_<file stem>.py` (stdlib `unittest`, run with `python -I`), with hand-computed fixtures and the ARCH
   section each assertion checks.
2. Use the `sutr_types` names and units; extend a dataclass by subclassing, never by renaming.
3. Read In(t) from `bo`, In(t−1) from `es`; respect the six previous-bar edges (ARCH §3.3). Never call a module that
   runs later in the schedule.
4. Raise `NotImplementedError` for anything not yet implemented; never return a placeholder.
5. Never open the files the independence rule forbids. Record every ARCH ambiguity under "Open items" with the
   reading you chose.
6. Smoke runs on fixtures or short real windows are fine; the pre-registered statistics are not computed during
   preparation.
