# Phase 6 readiness map (DOL-only scope)

- **Date:** 2026-12-17. **Build:** Phase 5 at S12 (S12, S16-S20 left). **Scope:** ARCH §20.2 R-106 (DOL only), VALIDATION_PLAN (VP) frozen part plus DEV-1…DEV-58. DEV-59 and later (Phase 3c: V-1…V-15, CR-1…3/5, EP-11, EP-16) were not written yet. Items that need them are marked **3c**.
- **VP freeze check:** `head -n 482 VALIDATION_PLAN.md | sha256sum` = `95f9b2da…a47f3`, which equals `prereg.sha256`.
- **What this file is:** a readiness map only. No pre-registered statistic was computed. No real-data start-point pair, VP-D or P6 number was read. The smokes below test tools, not APEX.
- **Status words:**
  - **READY** = the tool exists and its smoke passed.
  - **R106** = the tool exists but predates R-106 or DEV-56…58, and needs the change named.
  - **GAP Gn** = nothing exists; the gap list below says what to build.
  - **OOS** = out of scope by DEV-56. It is never run and never counted as a pass.
  - **PHASE 6** = needs the finished S16-S20 `.pine`. **USER** = TradingView only (NOT RUN here).

## 1. Smoke checks run for this map (2026-12-17, scratch outputs only)

| Check | Result |
|---|---|
| SUT-R unit tests: 25 files under `ref/tests/test_*.py` | all rc 0, about 4 min |
| Tools unit tests: `tools/tests/test_start_point_{check,adversarial,ring}.py` | rc 0: 120 + 23 + 19 tests. With SUT-R, 992 unittest cases in all |
| SUT-R plain run, `run_plain.py --data NQ_1h --last 800` | OK: 787 engine bars, 6.1 ms per bar, invariants 0, 137 record fields |
| `validate.cjs` on `phase5/snapshots/S11.pine` | PASS (0 errors) |
| `lint_apex.sh` on S11 (all lints blocking, the S20 mode) | runs. FAIL is expected at S11 (L-TAG is scheduled for S17, plus the v2 renderer's leftovers) |
| `check_stress.py --tag apex_py` with `contracts/apex_TEMPLATE.json` | runs in 3 s, but the verdicts mean nothing. The template names plots SUT-R lacks ("APEX state", "APEX ATR"), the epoch-ms `formT` probe fields trip C2's bound, and SUT-R still emits BUY/SELL alerts (S45: "APEX ▲ QUALIFIED BUY STATE" storm) → G4, G5 |
| `apex/APEX_TESTS/math/test_apex_math_reference.py` (VP-0e base) | 6 tests OK |
| `apexstats` import; `wilson_ci(20, 1000)` | [1.30%, 3.07%], which equals VP §3.4. `test_apexstats.py` needs `pytest`, which the venv does not have |
| Harness hashes vs the VP-0c record | `repaint_test.mjs` is now `829e3447…`, while `vp0_summary.json` holds `15797e0e…` (pre-H-17). The stress files changed on 2026-12-06 (generator 1.2.0), after VP-0d. So VP-0c and VP-0d must be re-run at the DEV-1 pinned commit → G1 |

## 2. Family map

| Family (VP ref) | DOL-only scope (DEV) | Tooling | Status | Gap |
|---|---|---|---|---|
| VP-0a prereg + hashes (§3.0, DEV-35) | applies | `prereg.sha256`. Per-run SHA headers (script, data, harness, PineTS/node) are not automated | GAP | G1 |
| VP-0b data-touch (§2.2) | applies | `data_touch_audit.py`, `DATA_TOUCH.md` (another owner is editing it for CR-5) | READY (CR-5: 3c) | — |
| VP-0c harness controls (§3.0, DEV-1) | applies | `repaint_test.mjs --self-test --with-live`, `vp0/run_vp0_controls.sh` | READY tool; stale record (pre-H-17), re-run at the pinned commit | G1 |
| VP-0d stress self-test | applies | `stress/selftest.py`, `planted_ref.py` | READY tool; re-run (generator 1.2.0 came after VP-0d) | G1 |
| VP-0e SUT-R vs math reference | applies | `apex_math_reference.py` + the SUT-R unit tests | READY | — |
| VP-C1 static gate | applies | `validate.cjs`, `dev-notes/tools/pine_parse.sh`, `lint_apex.sh` (6 lints + L-BIX) | READY | G1 (wiring) |
| VP-C2 constructed-input formulas | applies without the BE example (DEV-56) | EX values in `apex_math_reference.py`. No SUT-P constructed-input fixture exists for p₀, the RESEARCH curve, d_app, d*, u(v), W_blk/B_max/EX-21 or ETA50 (Phase 5 twins cover single steps only) | GAP | G9 |
| VP-C3 module parity (DEV-56/57: no M22/M23; dqCode per R-106 item 12; class-14 key) | applies | SUT-R records (137 fields). No Phase 6 comparator (§1.2 classes (a)-(d), DEV-51, R-72 class (c) via `RAW_COMPARE`) | GAP | G3 (+G4 exports) |
| VP-C4 stress end-to-end parity | applies | `run_stress.mjs`, `run_stress_sutr.py`, `check_stress.py`; no per-bar comparator | R106 + GAP | G3, G4 |
| VP-C5 invariants (no X-PERM) | applies | the SUT-R M26 counters; no checker | GAP | G2 |
| VP-R1/R2 prefix, reload | applies | `repaint_test.mjs --mode prefix --alerts` | READY (PHASE 6 run) | G1 |
| VP-R3 = P6-S1 | applies (DEV-56/57: DOL side class, M20 class, PC-CZ1; state, marker, stop and CRR′ struck) | `tools/start_point_check.py` (R-65/67/68/94 classes, synthetic tests). It has no DOL-side or M20 class and still runs the marker and state clauses. SUT-R `--dump`/`--later-start` work | R106 | G6 (+G4 exports) |
| VP-R4 live approx + C7 | applies | `repaint_test.mjs --mode live`, stress C7 | READY (PHASE 6 run) | G1 |
| VP-R5 static repaint lints | applies | `lint_apex.sh`, `validate.cjs` | READY | G1 |
| VP-R6 DOL alert placement (DEV-56/57) | applies, re-pointed to classes 8 and 9 | SUT-R M24 is pre-R-106 (classes 1-7, markers) | R106 + GAP | G5, G2 |
| VP-R7 HTF reads | applies | SUT-R `sutr_htf` `[1]`-shifted M13; no comparator | GAP | G3 |
| VP-H1/H4/H5 lints | applies (VP-H1: no verdict builder) | `lint_apex.sh` L-WORDS/L-PCT/L-TAG | READY | G1 |
| VP-H2 runtime typing (X-K4) | applies | none | GAP | G2 |
| VP-H3 tested-record text (DEV-56/57; R-107/R-108 wording) | applies | none; SUT-R label text is pre-R-106 | GAP (exact strings may move with 3c) | G2, G5 |
| P6-M1, M2, M3, B1; the §3.4 notation | **OOS** (DEV-56) | `ref_s13_risk.py`, `ref_s15_o7.py` (history) | OOS | — |
| P6-P1 / P1b K4 gate simulation (AC-11) | applies | `math/rt_math_gate_sim.py` (reduced, prediction only); no `sim/` | GAP (V-11, EP-11, R-113 add-ons: 3c) | G7 |
| P6-F1 √k interpolation (AC-12) | applies | SUT-R M20; no evaluator | GAP (3c: V-10, V-12) | G8 |
| P6-R1 profiler | USER | — | NOT RUN here | — |
| VP-D1…D7, D9, D10, D12 (AC-13, AC-15) | applies (D10 list per DEV-56) | SUT-R dumps + `apexstats` (Wilson, block bootstrap, BH, PBO); no analyser | GAP (3c: V-1, V-5, V-9, V-10) | G8 |
| VP-D8 costs, VP-D11 why-NEUTRAL | **OOS** | — | OOS | — |
| RT-1…RT-7 research (non-blocking) | applies | E-scripts under `apex/validation/python/experiments` (pre-APEX) | GAP (3c: V-3, V-11, V-14) | G10 |
| RT-8, RT-9 | DEFERRED / NOT RUN by design | — | — | — |
| §3.7 trade baselines + trading metrics | **OOS** | — | OOS | — |
| §3.7 forecast metrics + ablation | applies | `apexstats`; SUT-R `m17_prior_cell=none`, `levelLearner=Off` | GAP | G8 |
| §4.1 default run + V-FAST, V-H120/H20/H5, V-ALERTS (classes 8-15), V-MAXOBJ, V-LEARN, V-EVENTS, tick trio | applies (DEV-56) | `run_stress.mjs` input overrides by title; SUT-R `Inputs` titles | R106 (no `apex.json`; SUT-R contract missing) | G4 (SUT-R contract), G1, PHASE 6 (`apex.json` at S20) |
| V-COST, V-COST0, V-STRESS | **OOS** | — | OOS | — |
| X-BAND, X-ARRIVE, X-EVT, X-MERGE, X-LIFE, X-LEARN, X-VOLINV, X-K4, X-WARM, X-GAP, X-HTFQ, X-SCALE, X-PATH, X-WHY, X-CAPS, X-ALERT, X-DOL, X-CHAL (§4.2 + DEV-56/57/58) | applies | `check_apex.py` absent; `dst_check.py` (X-DST) and `r10_e13_checks.py --write-exact-trio` (X-SCALE) exist | GAP | G2 |
| X-PAR | applies | none | GAP | G3 |
| X-RARE, X-PERM, X-SCEN, X-CONF, X-REGIME, X-NEUTRAL | **OOS** | — | OOS | — |
| Red-team tests 1-60 (§4.3-4.8, re-pointed by DEV-56/57) | applies; marker, cost and N-code clauses struck; 57 and 60 NOT RUN by design; 54 partial | stress suite + C1-C9 + X-assertions; no test → verdict map | GAP | G2 (map), G1 (roll-up) |
| §5 statistical protections | applies (items 9 and 10 OOS) | `apexstats.py` | READY | — |
| §6.1 AC-1…8, 11-13, 15, 16 | applies; AC-9, 10, 14 OOS | no roll-up | GAP | G1 |
| §6.3 user checklist | USER | — | NOT RUN here | — |
| §7 outputs: RESULTS, REDTEAM_60, FAILURES; Part XXIX reports | applies | none | GAP (writers belong to Phase 6/7) | G1 (RESULTS skeleton) |

## 3. Open SUT-R follow-ups that still matter under DOL-only

1. **SUT-R is pre-R-106.** It has no "DOL side" plot: the R-19 hold exists as `classicSide` in `sutr_ranking` but is not exported. It has no `czCh`/`czChSide`. Its plots are still the 18-plot set (state, marker, stop, CRR′, reason code), not R-106's 14. M24 still has classes 1-7 and BUY/SELL text. M25 still draws markers. → G4, G5.
2. **S12 card alignment.**
   - Aligned: `_reach` = pDisp only while `k4On` holds and `k4G(b(clamp(d, 0.25, 6)))` holds; the level learner is Auto/On/Off.
   - Missing:
     - R-113's Custom W_cal = max(input, 100·H) (`derive_constants` uses the input raw);
     - exports of `k4HalfUp/Dn`, `k4G` per bucket, `oeShift[7]`, `CAL_W`, `CAL_WBLK`;
     - an input-title match with Pine's `wCalMode` plus the W_cal input.
   - Ledger: SUT-R never modelled the v2 accuracy ledger. Its M23 marker, mirror and placebo ledgers are out of scope and still run (cost only). → G4; turning M22/M23 off by default after G5 is G13.
3. **M20 class (DEV-56/57) needs SUT-R's own ring and coverage counts.** The k = H ring size per tercile, the coverage counts, FQS and M_Hg are not exported, and the "≥ 1 binding pair per SUT" clause needs them. → G4.
4. **Stress results are stale.** `apex_py` dates from 2026-12-11 06:38, before the R-72 verification and critic-round-2 commits (16:27-17:02 that day). C1 + invariants must be re-run after G4/G5 (G4 acceptance).
5. **H-9:** closed. `baseline_v2` BTC re-ran identically (stress README). SUT-R does not use PineTS.
6. **Data-lab integration runs** (NQ 1h, ES 5m, NQ 5m 25k, BTC 1h 10k, GC 1h/vendor; FAST/BALANCED × prior arch/none; invariants 0): done 2026-12-11. They need a digest re-run after R-106 (G4 acceptance).
7. **R-72 group B:** done (followups §4 item 1; `RAW_COMPARE` complete). Its M23 conversions are moot. The new R-106 M24/M25 code must take `m24_compare`/`m25_compare` (G5).
8. **Still open, small:**
   - R-L24 class (d) candidate: "farthest" and "strictly nearer" compare price, not ATR (README Open items);
   - `sutr_htf.series_m13` has no native `history`;
   - the SUT-P same-print window [wT0, wT1) (Phase 5) stays class (d) until fixed;
   - the S20 probe change requests (η*, ETA50, flattened R-93 tuples, R-106 `leadSide`/`czCh`/`czChSide`, M20 ring fields, `CAL_W`/`CAL_WBLK`) belong to the Pine side.
9. **R-120:** before any binding P6-S1 run, SUT-R replays the EURUSD 1h +1,000/+2,000 pairs with M04/M05 decision records → G11 (3c: V-7).

## 4. Gap list (G1-G8 are independently buildable now, with disjoint files; none needs S16-S20 Pine)

| Gap | Title | Files | 3c | Size |
|---|---|---|---|---|
| G1 | Phase 6 orchestrating runner + one RESULTS report (dry run on S11) | `phase6/runner/**` | no | L |
| G2 | `check_apex.py` X-assertions (DOL-only), VP-H2/H3, VP-R6, the red-team 1-60 map | `phase6/check_apex.py`, `phase6/xassert/**` | no | L |
| G3 | Parity comparator: X-PAR, VP-C3, VP-C4, VP-R7 | `phase6/parity/**` | no | L |
| G4 | SUT-R R-106 engine + contract (DOL side, 14 plots, probe fields, R-111, R-113, exports, `apex_py.json`, re-runs) | `ref/sutr_{engine,ranking,forecast,calibration,types}.py`, `ref/tests/test_r106_engine.py`, `ref/README.md`, `ref/notes/followups.md`, `validation/stress/contracts/apex_py.json` | no | L |
| G5 | SUT-R R-106 M24 DOL alerts (classes 8-15, DEV-57/58) + M25 Clean DOL drawing | `ref/sutr_signal.py`, `ref/sutr_visual.py`, `ref/tests/test_r106_alerts.py`, `ref/notes/r106_alerts.md` | no | L |
| G6 | `start_point_check.py` DEV-56/57 classes + PC-CZ1 + R-119 floor | `tools/start_point_check.py`, `tools/tests/test_start_point_dol.py`, `tools/README.md` | no (V-4, V-6 reporting later) | M |
| G7 | P6-P1/P1b simulator through SUT-R M21 | `phase6/sim/**` | no (V-11, EP-11 add-ons later) | L |
| G8 | VP-D + P6-F1 + §3.7 forecast analyser on SUT-R dumps | `phase6/vpd/**` | **yes** | L |
| G9 | VP-C2 SUT-P constructed-input fixtures (needs the S12 snapshot for u(v), W_blk, B_max) | `phase6/vpc2/**` | no | M |
| G10 | RT-1…RT-7 research runners | `phase6/rt/**` | yes | M |
| G11 | R-120 EURUSD replay + planted controls | `ref/tests/r120_*`, `ref/notes/r120.md` | yes | S |
| G12 | `contracts/apex.json` + `probes/apex_probe.pine` for SUT-P | stress contracts/probes | — | PHASE 6 (S16b/S20) |
| G13 | Turn M22/M23 off by default in SUT-R (after G5) | `ref/sutr_engine.py` | no | S (after G4/G5) |

Order for the shortest Phase 6 wall time:
1. G4 ∥ G5 ∥ G6 ∥ G7 ∥ G2 ∥ G3 ∥ G1, all in parallel. G1, G2 and G3 use stub inputs until G4 and G5 land.
2. G8 once DEV-59+ exist.
3. Phase 6 itself: `runner/p6_run.py --pine apex/APEX_ULTIMATE.pine` (final S20), with G12 from S20.
