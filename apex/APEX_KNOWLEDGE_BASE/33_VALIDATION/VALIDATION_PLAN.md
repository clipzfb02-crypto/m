# APEX ∞ · Phase 6 validation plan (pre-registered)

- **Status:** PRE-REGISTRATION for Phase 6. Written 2026-12-03 by the Phase 4 specification writer, before APEX exists and before any APEX output has been computed on any dataset.
- **Freeze rule:** before the first Phase 6 run reads an APEX output, the SHA-256 of this file is written with a UTC timestamp to `apex/APEX_TESTS/phase6/prereg.sha256`. After that, any change goes to an appendix "Deviations" that quotes the old and the new text, the reason and the time, and says whether results had been seen (the E17 Part A / Part C convention).
- **Contract:** `apex/APEX_ARCHITECTURE.md` (ARCH §n), especially §15 (repaint design), §19 (provisional items and the Phase 6 pre-registrations P6-M1…P6-S1) and §23 (falsifiers W1-W10); `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (row N, C-NN, Part 4 claims); `BUILD_PLAN.md` (S20 release candidate, definition of done); `DOL_V2_MIGRATION.md` (M-IDs, AI-1…AI-10). Where this plan found the architecture inconsistent it says so in §8 instead of diverging.
- **Specs:** APEX ∞ Part XVIII (zero-repaint standard, §26.1 historical/live equivalence), Part XX (§28 chronological validation, baselines, trading and forecast metrics, overfitting controls), Part XXI (the 60 red-team tests and the failure protocol), Part XXVI (definition of done), Part XXVII (prohibitions 7-11, 17, 19, 22).
- **Tools (exist, not re-run for this plan):** PineTS 0.13.1 harness `apex/validation/pine/{validate.cjs, run_pinets.mjs, repaint_test.mjs}` (OFFLINE_TOOLCHAIN, cited "OT"); the E13 stress suite `apex/validation/stress/` (50 scenarios, checks C1-C9, `run_stress.mjs`, `run_python_ref.py`, `check_stress.py`, `selftest.py`, `dst_check.py`); `apex/validation/python/{apexdata.py, apexstats.py}` (E5, R10-verified, 54/54 unit tests); `apex/APEX_TESTS/math/apex_math_reference.py` (EX-01…EX-30) and `rt_math_gate_sim.py` (RT_math).
- **Verification flags (ARCH §1.3):** [P-E2] [P-E10] [P-E11] [P-E14] [P-E17] provisional; [NR-E13] not run. Phase 6 does not wait for them, but every test whose consequence depends on one says so (§9).

---

## 0. What Phase 6 can and cannot establish

1. **Conformance:** that `APEX_ULTIMATE.pine` implements the architecture (static checks, formula checks, Pine ↔ Python parity, invariants).
2. **Integrity:** that confirmed values never change later (prefix, reload, start-point and live-approximation tests), and that the platform budgets hold (requests, plots, objects, memory).
3. **Honesty:** that every number is typed, no "%" appears before the K4 gate, no L5 word appears, and the tested-record text is the measured one.
4. **Harm and conformance statistics on real data:** that markers are not worse than random entries (the P6-M1 kill rule), are rare but alive (P6-M2), that the calibration gate does not false-label (P6-P1), that the cone covers as stated (P6-F1, W5), and that the Draw Score orders reach as claimed.
5. **Cannot establish offline (NOT RUN):** the TradingView compile, Bar Replay, true realtime ticks, server-side alert delivery, symbol/timeframe change and chart reload as UI actions, plan-dependent history depth and execution-time limits (Profiler), visual rendering and mobile tooltips (OT §6). These go to the user's in-platform checklist (§6.3). PineTS results are reported as "under PineTS 0.13.1 semantics" and live-mode results as "approximated (offline)".
6. **Cannot establish a new edge** on data that the research phase already used to choose the design (§2.2). A "BEATS" verdict changes no wording until it replicates on a fresh period (ARCH §19.2 P6-M1).

---

## 1. Systems under test, parity contract and exposure

### 1.1 The two systems

| ID | System | Built from | Runs on |
|---|---|---|---|
| **SUT-P** | `apex/APEX_ULTIMATE.pine` at the S20 release-candidate commit (SHA-256 recorded) under PineTS 0.13.1 | Phase 5 (BUILD_PLAN S0-S20) | the stress suite and real windows of ≤ 20,000 bars (v2 needed 583-624 s for the two 20k-bar scenarios, `baseline_v2`; APEX's every-bar engine is slower) |
| **SUT-R** | `apex/APEX_TESTS/phase6/ref/apex_ref.py`, a Python implementation of ARCH §3-§14 | the Phase 5 module references in `apex/APEX_TESTS/phase5/ref/` (S5 E7 pivots, S6 E8 sessions, S9 E4/E1 volatility and cone, S11 E1, S12 probe brute force, S13 E12 costs, S15 O7 re-simulation) assembled into one engine | the stress suite (via `run_python_ref.py`, interface `run(candles, scenario, confirmed)`) and the full histories (NQL 2022-2025, BTC 2017-2026, all CME files) |

- **Independence rule:** the SUT-R author writes from ARCH and the math reference and does not read `APEX_ULTIMATE.pine`. A disagreement is triaged against ARCH; neither side is copied into the other.
- **HTF aggregation in SUT-R** follows `run_pinets.mjs --agg session` (exchange trading date, session-anchored intraday buckets), with `[1]` + `lookahead_on` semantics; R-1 of OT §5 applies to W and M bars.
- **Why two systems:** the large-sample statistics (P6-M1, M2, P1, F1, B1, VP-D) need multi-year histories that PineTS cannot run in reasonable time. SUT-R runs them, and its use is valid only because **AC-3 parity** holds on every dataset both systems can run.

### 1.2 Parity definition (OT T8, extended)

For every exported series x on bar i after the declared warm-up:
- integers, booleans, states, reason codes, event flags, keys: `x_P(i) == x_R(i)`;
- floats: `abs(x_P − x_R) ≤ 1e-9 · max(1, abs(x_R))`, `na == na`;
- alerts: identical sets of (bar, class, side, key, message);
- drawings: identical end-of-run object sets (type, x, y, text) for markers, outcome tags, target lines, path and cone points.

Every residual difference is classified as (a) a SUT-P defect, (b) a SUT-R defect, (c) a PineTS divergence from the OT §5 register (R-1…R-12) or (d) an architecture ambiguity. Only (c) may remain, and it must be named.

### 1.3 Exposure (contract and probe)

- **Contract** `apex/validation/stress/contracts/apex.json`, copied from `apex_TEMPLATE.json` and mapped to the ARCH §13.6 plot names: "APEX state −1/0/+1 [L4]" (state), "APEX marker event −1/0/+1 [L4]" (buy/sell events), "Target ▲/▼ price [L1]", "Dist ▲/▼ ATR [L2]", "Draw Score ▲/▼ [K2·L4]" (range [0, 100]), "Reach ▲/▼ H [K4·L4, na until calibrated]", "Stop price [L3]", "CRR′ [L2]", "Range q10/q90 at H [L2]" (projection plots), "Range coverage [R]", "Vol percentile [L2]" (range [0, 100]), "Reason code N", "K4 gate on".
- **Probe** `apex/validation/stress/probes/apex_probe.pine` (appended at run time, so the shipped script keeps 33 plot counts; the probe itself must stay ≤ 31 plot counts if the probed file is ever compiled on TradingView, so flags are packed into bitmask plots: the list below is ≈ 33-37 single plots unpacked, and PineTS does not enforce the 64 limit; RT_pine, ARCH §16.2) exposes globals that ARCH §13.6 does not export but the E13 checks need (AI-V3): per side the target top, bottom and `key0` hash; ATR14; `barstate.isconfirmed`; lifecycle event code per side; insert-bar flag; `tgtChgWhy`; alert class bitmask and level key of the bar; Hys-B state; cone status and n_eff; GAP and HOLE flags; session-in flags; collection sizes; invariant counters. BUILD_PLAN rule 3 already keeps module outputs global; S17-S19 must keep these names global.
- **Signal plots** for C6/T4 = every contract and probe plot (all are causal). **History-dependent displays** for T5 (declared in advance): Draw Score (500-bar ring), K4 gate and Reach (W_cal window), Range q10/q90 (cone rings, W_g = 33·H per tercile), Range coverage (25·H/S origins), the marker/placebo records (300-record rings), and anything gated by them (marker events, through the cone-status check).

---

## 2. Data, splits and data-touch accounting

### 2.1 Datasets (all from `apex/validation/data/`, loaded with `apexdata.py`; exclusions per DATA_CATALOG)

| ID | Data | Span | Role |
|---|---|---|---|
| D1 | CME 1h: ES, NQ, YM, RTY, GC, CL (+ MES, MNQ for cost presets) | 2025-03-21 → 2026-04-15 (≈ 6,270 bars each) | P6-M1/M2 (1h), VP-D, parity |
| D2 | CME 1m/5m/15m: same roots | 2026-01-20 → 2026-04-15 | P6-M1/M2 (5m, 15m), 1m report, parity, T4 (ES 5m) |
| D3 | NQL 1m → 5m/15m/1h | 2022-12 → 2025-12 | long-history CME evidence; P6-S1 (1h); walk-forward by year |
| D4 | BTC Bitstamp 1m → 5m/1h (from 2017; 8 outage windows excluded) | 2017-01 → 2026-11-29 | 24×7 class; P6-P1 real streams; replication |
| D5 | **Fresh CME tails:** MES_SK and MNQ_SK 1m (MNQ_SK rows before 2026-03-05 are synthetic and excluded) | 2026-04-15 → 2026-05-01/04 (≈ 13 trading days) | replication only |
| D6 | EURUSD 15m/1h (OANDA export) | DATA_CATALOG | FX smoke (costs INCOMPLETE by design) |
| D7 | 49 further CME roots, 1m quarter | 2026-01/03 → 2026-04-15 | breadth smoke (asset classes, tick sizes) |
| D8 | E13 stress suite S01-S50 + variants (§4.1) | synthetic and real segments | the 60 red-team tests |
| D9 | E12 per-position records (gap, halt and event losses) | E12 outputs | P6-B1 |
| D10 | E1 cone datasets (CME 5m/1h, BTC 1h, NQL) | E1 | P6-F1 |

### 2.2 Data-touch accounting (step VP-0, before any result)

- **Everything in D1-D3 and D7 was used by E1-E17 to choose the design.** Phase 6 statistics on them are *design-in-sample*: they can show conformance and harm (worse than placebo, under-coverage, false labels), not a new edge.
- **Fresh windows:** E15 D3.3 names two: CME after 2026-04-15 and BTC after 2025-01-07. E2, E3 and E17 used BTC 1h only up to 2025-01-07. But the data-lab files (built 2026-11-29) hold BTC to 2026-11-29, and R10 passes that read the data lab (e.g. E1's `e1_r10c_*` scripts) may have touched it.
- **VP-0 audit:** before Phase 6 computes any APEX result, a script lists for every E1-E17 script (and R10 script) the date filters it applied to each dataset and writes `apex/APEX_TESTS/phase6/DATA_TOUCH.md`. A window counts as fresh for Phase 6 only if no design decision was fitted on it. Descriptive verification passes that fitted nothing are recorded but do not disqualify the window.
- **Consequence:** a positive marker verdict (BEATS) or any re-tuned parameter must replicate on D5 and on BTC after 2025-01-07 (if still fresh after VP-0) before wording changes. No CME 1h/5m fresh data exists offline beyond D5 (AI-V8).

### 2.3 Splits and what may be fitted

- APEX ships **no parameter fitted in Phase 6**. The frozen prior, the gate constants, the cost presets and the lifecycle parameters come from Phase 4. On-chart learners (OE50, the gate, the ledgers) are causal by construction.
- Only three pre-registered adjustments may change a value: P6-M2 (persistence or the range requirement, never the cost check), P6-M3 (range requirement default), P6-P1 (W_cal and the off-hysteresis inside the simulation). Each adjustment is chosen on **DEV = the first 70% of each dataset by time** and confirmed once on **TEST = the last 30%** (E17 A convention), with an embargo of H + 513 bars between them, and then replicated on the fresh windows. P6-P1 adjustments are chosen on simulation seeds 1-500 and confirmed on seeds 501-1,000.
- Never: shuffled bars, random K-fold, or repeated looks at TEST.

---

## 3. Hypotheses and tests

### 3.0 VP-0 pre-flight (all must hold before any other test is read)

| ID | Check | Pass |
|---|---|---|
| VP-0a | prereg hash written; script, data and code SHA-256 recorded; PineTS version recorded | file present |
| VP-0b | data-touch audit (§2.2) | `DATA_TOUCH.md` present |
| VP-0c | harness controls `repaint_test.mjs --self-test --with-live` on NQ 1h, GC 1h, ES 5m, BTC 1h (OT T3) | 12/12 on each; a failed control voids T4-T7 on that dataset |
| VP-0d | stress self-test `selftest.py` | all 13 planted defects detected; the clean model passes C1, C2, C4-C8 |
| VP-0e | SUT-R unit tests against `apex_math_reference.py` (EX-01…EX-30, incl. the RT_math lines) | 0 failures |

### 3.1 Conformance

| ID | Hypothesis / check | Procedure | Pass |
|---|---|---|---|
| VP-C1 | static gate (OT T1, BUILD_PLAN G1-G3) | `validate.cjs`; `pine_parse.sh` against the S19 snapshot; `lint_apex.sh` with all six lints blocking (L-PCT, L-WORDS, L-LBI, L-TIME, L-REQ, L-TAG) | 0 validator errors; 0 APX1/APX3/APX6/APX7; every APX2 fixed or justified; 0 lint hits |
| VP-C2 | formulas implemented as specified | constructed-input debug runs in SUT-P compared with EX values: p₀(d, 60) = 0.5 at d = 3.265; RESEARCH curve (lvr 0) crosses 0.5 at 3.397; d_app(60) = 0.33·60^0.57 = 3.405; turning point d* = 0.0485; u(v) at n = 5,180, deff 5 gives u/n = 0.0500; BE example (CRR 0.03, RR_net 0.81) = 0.553; W_blk, B_max and pending bounds of EX-21; ETA50 grid | every value within 1e-6 relative |
| VP-C3 | module parity (OT T8) | for each module output (M01 dq/GAP/HOLE; M02 A, Ā, lvr, u; M03 pivot events; M12 session H/L + exact flags; M13 s_k, q_k, new-period flags; M04 pool keys and sizes; M05 regions; M06 lifecycle events; M07 FVG records; M09 percentile, Hys-B, tercile, shock; M17 targets, ranks, pPrior, DS; M20 q10/q50/q90 at H, EM_H, coverage; M21 probes, block sums, OE50 shifts, gate clauses (a)-(g); M22 I, c, CRR, CRR′, CMR_H, tradeState; M23 Q predicates, reason code, markers, ledger records; M24 alert keys) on NQ 1h, ES 5m, GC 1h and BTC 1h | §1.2 parity on ≥ 2 datasets per output, every dataset for the M17/M23 outputs |
| VP-C4 | end-to-end parity on the stress suite | both SUTs on S01-S50 and the §4.1 variants; same `check_stress.py` verdicts; per-bar parity of every contract and probe plot | identical check verdicts; §1.2 parity |
| VP-C5 | invariants (Debug counters, ARCH §6.2 + §2) | X-EVT, X-MERGE, X-ARRIVE, X-CAPS on every run; **learner independence** X-LEARN; **permission monotonicity** X-PERM; **volume invariance** X-VOLINV (§4.2) | 0 violations |

### 3.2 Repaint, reload and realtime (ARCH §15; spec Part XVIII)

| ID | Test | Procedure | Pass |
|---|---|---|---|
| VP-R1 | no repaint, prefix (OT T4) | `repaint_test.mjs --mode prefix --alerts`, 6 cuts over the last 500 bars, calculation window covering all bars, on NQ 1h, ES 5m, GC 1h, BTC 1h; and C6 on every stress scenario with a cut, both SUTs | 0 mismatches on every signal plot at every cut; 0 differing alert keys or messages |
| VP-R2 | reload dependence, default inputs (OT T6) | as VP-R1 with default inputs | 0 mismatches (v2: DOL Price differed on 186-779 bars, alerts on 130-406 keys, OT §4.4b) |
| VP-R3 | start-point parity (OT T5) | = P6-S1 (§3.4) | P6-S1 |
| VP-R4 | live approximation (OT T7) and C7 | `--mode live --live-bars 24 --ticks 3`, plus real sub-bars `--ticks-from ES_5@5` on ES 1h; stress C7 on S47, S48 | 0 confirmed mismatches; 0 confirmed-only events or `freq_once_per_bar_close` alerts on unconfirmed ticks; non-zero churn only on `…Live` plots; reported "approximated (offline)" |
| VP-R5 | static repaint lints | L-LBI, L-TIME, L-REQ (APX3, APX7), APX6 | 0 hits |
| VP-R6 | signal placement (spec §26 "use the actual confirmation time") | from plot 2 and SUT-R: each marker's emission bar = qualifying bar (FAST) or qualifying bar + 1 (BALANCED); each outcome tag at its resolution bar; the end-of-run label x of every alive marker equals its emission bar (drawings are only compared as end state, OT §8) | 0 misplacements |
| VP-R7 | HTF reads | R1-R6 values vs SUT-R's `[1]`-shifted aggregation on ≥ 275 D checks per dataset (E14 P6 design); new-period flags from `time[1]` | 0 mismatches outside named R-1 cases |

### 3.3 Honesty and typing (ARCH §7)

| ID | Check | Pass |
|---|---|---|
| VP-H1 | L-PCT, L-WORDS ("smart money", "institutional", "manipulation", "stop hunt", "inducement" as intent, "absorption", "accumulation/distribution", "accuracy", "win rate", "edge" outside the verdict builder, "high probability", "strong"), L-TAG lints | 0 hits |
| VP-H2 | runtime typing (X-K4): over every run, "Reach ▲/▼ [K4]" is na on every bar where "K4 gate on" = 0; every rendered string (labels, tooltips, table cells, alert messages in the result JSON) that contains "%" also contains "±" (K4) or "n " (R) | 0 violations |
| VP-H3 | tested-record text | the marker tooltip equals the ARCH §12.7 template; the E2 and E17 sentences carry "provisional" while [P-E2]/[P-E17] are pending; quoted numbers equal the reports | exact match |
| VP-H4 | no number of type K1-K3 printed with "%"; Draw Score always with the word "rank" on the Classic label | 0 violations |
| VP-H5 | every label, tooltip, alert and data-window title carries an evidence tag `[L…]`, `[K…]` or `[R]` | 0 missing |

### 3.4 The ARCH §19.2 pre-registrations, with exact definitions

Notation: r_i = net R of a closed O7 trade (ARCH §12.8: entry at the next open, stop by touch filled at I or at the open on a gap, target by one-tick trade-through, stop first when both on one bar, time exit at emission + H, cost charged once, R unit S = abs(C_decision − I)). Blocks g = calendar weeks (Monday 00:00 UTC), pooled across instruments of a TF group. u(v) = √((v + ρ)·ln((v + ρ)/(ρ·α²))), ρ = 10, α = 0.05 (ARCH §10.5).

**P6-M1 · Do markers do worse than random entries? (kill rule)**
- **Data and runs:** SUT-R, default inputs, H = Auto, both modes, on D1 + D2 (5m, 15m) + D3 (5m, 15m, 1h); TF groups 5m, 15m, 1h, CME instruments pooled; BTC 1h (D4) reported separately; fresh windows (D5, fresh BTC) reported separately as replication.
- **Estimand:** Δ = E[r | marker] − E[r | placebo], per TF group and mode, with r = R before costs (net R + CRR; RT_math pass 2). The placebo is the causal placebo ledger (τ mod H = 0, hashed side, median marker geometry, opened only where the same non-directional permissions Q, V and C hold for its own geometry; ARCH §12.8) on the same bars. *Why gross and permission-matched:* under zero drift E[net R] = −CRR per record, so a net-R difference against a placebo that skips the cost filter has expectation CRR̄_P − CRR̄_M > 0. That leans toward BEATS and away from KILL with no directional content (+0.017 R in `rt_math2_checks.py` R2-10, against the 0.02 R margin). Net R per ledger and net expectancy are reported as secondaries.
- **Estimator:** Δ̂ = r̄_M − r̄_P.
- **Cluster-robust variance:** V̂_Δ = G/(G − 1) · Σ_g [ Σ_{i∈M_g}(r_i − r̄_M)/n_M − Σ_{j∈P_g}(r_j − r̄_P)/n_P ]².
- **Confidence sequence:** Δ ∈ [Δ̂ − h, Δ̂ + h] with h = u(n_M²·V̂_Δ)/n_M (the same statistic as the on-chart verdict, MATH F-67 as amended by RT_math; the earlier F-67 spec-fill used a wider union bound of two one-ledger CS).
- **Decisive interval for KILL (RT_math):** the fixed-sample cluster-robust 95% interval Δ̂ ± 1.96·√V̂_Δ, because this analysis is run once, at a pre-registered time, so no optional-stopping correction is needed. The anytime half-width h is 1.6-1.8× wider at n_M = 300-3,000 and would only cost power, against a protective rule. The anytime CS is reported beside it and is the interval for BEATS and NO MATERIAL EDGE (positive claims stay conservative).
- **Verdict:** KILL (= WORSE) if Δ̂ + 1.96·√V̂_Δ < −0.02 R (fixed-sample, as above); otherwise, with the anytime h: NO MATERIAL EDGE if [Δ̂ − h, Δ̂ + h] ⊂ [−0.02, +0.02]; BEATS if Δ̂ − h > +0.02; else INCONCLUSIVE with the fixed-sample MDE = 0.02 + 2.80·√V̂_Δ printed (the harm KILL detects with 80% power, the margin included; RT_math pass 2: the margin was missing). No verdict below 30 effective markers (n_M / deff_M) or 20 blocks.
- **Consequence (applied per TF group and per mode; AI-V5):** KILL on CME → markers of that mode default OFF for that TF group; the status line says "markers off: worse than random entries in testing"; the user is told before release. NO MATERIAL EDGE or INCONCLUSIVE → markers stay with the "no edge" record. BEATS → no wording change until it replicates on the fresh windows. No multiplicity correction is applied to KILL, because the rule is protective (a correction would make it harder to switch off a harmful marker).
- **Sensitivity (computed here, per-trade variance 1 R², deff 1):** h = 0.180 / 0.104 / 0.063 / 0.036 R at n_M = 300 / 1,000 / 3,000 / 10,000 (0.224 / 0.129 / 0.078 at variance 1.5). These ignore the placebo's own variance (n_P ≫ n_M). RT_math: the placebo opens every H bars (≈ 17 per 1,000 bars at H = 60) while markers are capped at 10 per side per 1,000 bars, so n_P ≈ n_M to 2·n_M. With n_P = n_M, h = 0.262 / 0.151 / 0.091 / 0.052 R (n_P = 2·n_M: 0.224 / 0.129 / 0.078 / 0.045). With the fixed-sample KILL interval and n_P = n_M the half-width is 0.160 / 0.088 / 0.051 R at n_M = 300 / 1,000 / 3,000, so KILL needs Δ̂ < −0.11 R at n_M = 1,000 (−0.17 R with the anytime h). **Power (computed here):** E17 T6 measured the 1h nearest-pool geometry at −0.02 to −0.05 R against matched random entries. Detecting a true −0.05 R with 80% power needs ≈ 17,400 markers per ledger with the fixed-sample interval (≈ 50,000 with the anytime CS), more than D1-D3 can yield at ≤ 10 markers per side per 1,000 bars. P6-M1 therefore protects only against large harm. Corrected in RT_math pass 2 (R2-11): with the 0.02 R margin and n_P = n_M, the 80%-power MDE is 0.42 / 0.25 / 0.15 / 0.09 R at n_M = 100 / 300 / 1,000 / 3,000 (not "≳ 0.1 R"), and an MDE of 0.10 R needs ≈ 2,450 markers per ledger. INCONCLUSIVE is the expected result and must be reported with its MDE, never as "no harm".
- **Secondary (reported, not decisive):** stationary block bootstrap 95% CI of Δ over weeks (2,000 reps, mean block from `optimal_block_length`); r̄_M vs 0 (net expectancy); marker vs mirror; gross vs net; by instrument, year, session and volatility state.

**P6-M2 · Are markers rare but alive?**
- **Rate:** ρ_s = 1,000·N_s / N_bars per side s, where N_s = markers on side s and N_bars = confirmed bars with bar index ≥ 513 (all of them, eligible or not, because a marker that never becomes eligible is dead to the user). Secondary: per 1,000 eligible bars (Q and V checks passed).
- **Live share:** L = (bars with a LIVE scenario) / N_bars.
- **Pass (BALANCED, default inputs, CME 5m, 15m and 1h datasets of D1-D3):** for every dataset and both sides, ρ_s ≤ 10 and ρ_s ≥ 0.5 (≥ 1 per 2,000 bars), on the point estimates; Garwood 95% intervals reported. Soft target L ≤ 1/3. 1m and BTC reported separately (costs may keep 1m below the floor).
- **Failure:** adjust only persistence (cooldown, per-level rule) or the range requirement, never the cost check, on DEV; confirm once on TEST; replicate on the fresh windows (§2.3). W3 (≈ 0 markers per 2,000 bars on 5m-15m CME) triggers this path.

**P6-M3 · Range requirement:** P6-M1 and P6-M2 with "Provisional allowed" (default) and "Full". Keep the default unless the P6-M1 verdicts differ between them (one KILL, one not), in which case the non-KILL setting becomes the default.

**P6-P1 · Availability and false-label rate of the exact K4 gate**
- **Engine:** SUT-R's M21 (resolve, block ring, OE50 + PAV, clauses (a)-(g), off-hysteresis), parity-checked against SUT-P on NQ 1h and BTC 1h (VP-C3).
- **Synthetic streams (decisive):** 1,000 streams per pattern (minimum 400 if run time forces it, with Wilson bounds reported), 20,000 bars each. Price: Gaussian increments 0.625·A per bar with 12 Brownian-bridge sub-steps per bar for the high and low; A switches between three levels by a persistent Markov chain so terciles exist; bars carry a 4-bucket session clock. Candidates: at every issue bar each (side, bucket) cell is occupied with the occupancy measured by SUT-R on D1/D2, at a distance uniform inside the bucket. **Truth** p_true(d, H) from a 10⁶-path Monte Carlo of the same simulator. **Injected miscalibration** on the prior: p_prior = clamp(p_true + δ, 0.01, 0.99), with OE50 running as built.
- **Patterns:** calibrated (δ = 0); uniform δ ∈ {±0.02, ±0.05, ±0.07, ±0.10}; tercile-only δ = ±0.10 in one tercile (3 × 2); session-only δ = ±0.10 in one session bucket (4 × 2). Reported, not decisive (RT_math): role-1-only δ = ±0.10 (the selected targets), because clause (f) is still a fail-open "not proven" guard; if it false-labels > 2%, (f) becomes an equivalence like (e)/(e′) before release.
- **False label:** on a resolution bar the gate is ON while the true calibration-in-the-large of the displayed values over the gate window, CITL_true = mean(p_true − p_disp), satisfies abs(CITL_true) > 0.05, overall or in the current tercile/session cell. **FLR_ever** = share of streams with ≥ 1 false-label bar.
- **Prediction recorded before any run (RT_math, `apex/APEX_TESTS/math/rt_math_gate_sim.py`):** with (e)/(e′) written as "no proven bias" (the first ARCH text), a reduced version of this simulator (zero drift, constant volatility, cell labels independent of outcomes, OE50 per bucket, final-bar check) put K4 ON with the current cell off by > 0.05 in 72-86% of one-tercile and 96-99% of one-session ±0.10 streams, at 10k and 20k bars. This gate would fail the pass rule below by construction, and the W4 re-tune of W_cal and the off-threshold cannot repair it. ARCH §10.5 therefore now states (e)/(e′) as equivalences for the current cell (A-22), which blocked every such stream and was ON at the end of 95% / 100% of calibrated streams (10k / 20k bars). SUT-R implements the amended gate; the first form is run once as a reported comparator, never shipped.
- **Pass:** FLR_ever ≤ 2% (point estimate) for every pattern with abs(δ) = 0.10; availability (share of resolution bars with K4 ON after the first W_cal bars) reported for δ = 0 and abs(δ) = 0.02 at 5k / 10k / 20k bars. For reference, 20 of 1,000 has a Wilson interval of [1.3%, 3.1%].
- **Real streams (descriptive):** SUT-R on D1-D4 with the outcomes as they are; oracle truth = per-dataset isotonic fit of y on p_disp (in-sample, labelled as such); the same δ injections; streams = start offsets every 2,000 bars. Reported, not decisive (few independent streams).
- **Falsifier W4:** FLR > 2%, or availability = 0 on calibrated 1h streams with ≥ 10,000 bars → re-tune W_cal ∈ {5,000, 10,000, 20,000} and the off-threshold ∈ {0.05, 0.06, 0.07} on seeds 1-500, confirm on seeds 501-1,000; report the number of configurations and PBO (`pbo_cscv`, 16 blocks); a configuration with PBO > 0.5 is rejected. If no configuration passes, K4 stays disabled (Draw Score only).

**P6-P1b · Debiased ECE veto:** ECE_deb = ECE_obs − ECE₀, with ECE₀ = the median ECE of 500 simulated perfectly calibrated streams with the same displayed values (y ~ Bernoulli(p̂)), same 10 bins and n. Veto when ECE_deb > 0.05. Adopt only if its ever-false-veto rate on calibrated streams is ≤ 2% **and** it lowers FLR_ever on miscalibrated streams (paired over streams, exact McNemar p < 0.05).

**P6-F1 · √k cone interpolation**
- **Data:** D10, H ∈ {20, 60, 120}; origins every S = max(1, round(H/12)) bars where the current tercile's k = H ring has n_eff ≥ 25.
- **Interpolated quantile:** Q̃_k = Q̂_{k_a} + (Q̂_{k_b} − Q̂_{k_a})·(√k − √k_a)/(√k_b − √k_a) between adjacent anchors k_a < k < k_b (Hazen estimator at anchors).
- **Coverage:** cover_k = 1{q̃10 ≤ z_k ≤ q̃90}, z_k = (C_{t+k} − C_t)/A_t, over every non-anchor k; ĉ_interp(H) pooled over datasets with a Wilson interval on n_eff = count·S/H.
- **Pass:** abs(ĉ_interp(H) − 0.80) ≤ 0.02 **and** abs(ĉ_interp − ĉ_anchor) ≤ 0.01 on the same origins, for each H (ARCH §19.2 as amended by RT_math). The second clause isolates interpolation error from window error.
- **Fail:** if only the interpolation clause fails, draw the anchors only (ARCH §19.2). If ĉ_anchor itself misses 0.80 by as much as ĉ_interp, the failure is the window's, not the interpolation's: it goes to W5 / AC-13 (relabel or widen), and "anchors only" is not applied, because it would not change coverage.

**P6-B1 · Survival-weighted break cost**
- **Data:** D9 (E12 positions: NQ/ES/YM/RTY structural-stop positions, 1h and 5m, crossing a daily halt, a weekend/holiday or an RTH-only overnight).
- **Predicted per position:** π_i = Σ_{breaks j in (t, t+H]} N(k_j)·g_j with N(k) = 1 − Π(a, b; k) − Π(b, a; k) (zero drift, σ1 = 0.625) and g_j the E12 C5 defaults (halt 0.02 R, weekend 0.225 R, RTH overnight 0.33 R).
- **Realised:** X_i = the loss beyond the planned stop caused by a gap fill at an open beyond I, in R (0 otherwise).
- **Pass:** π̄ lies inside the 95% week-block bootstrap CI of X̄, overall and for each break class, **and** that CI's half-width is ≤ 0.05 R (RT_math). A wider CI is INCONCLUSIVE, not a pass: a non-rejection test passes trivially when few positions cross a break. The ARCH §11.3 bands are 0.05 R apart, which sets this precision. Also report π̄ − X̄ with the share of positions that exited before the break, because N(k) assumes the zero-drift two-barrier race and E12 positions may not have carried the same target.
- **Fail consequence:** not specified by ARCH (AI-V7). Proposed: re-estimate one g per break class on DEV, confirm on TEST, record as a deviation.

**P6-R1 · Every-bar engine within TradingView's time limit:** user-run (NOT RUN here). Profiler on 1m and 5m charts with 20k-40k bars, three runs each; pass if the median total time is ≤ 50% of the time at which the plan aborts the script; else apply the ARCH §16.6 ladder in order (never `last_bar_index`).

**P6-S1 · Start-point parity (OT T5)**
- **Procedure:** `repaint_test.mjs --mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within 2H` with ≥ W_cal + H + 513 bars after the larger skip (10,573 at H = 60, so ≥ 11,573 bars loaded with the 1,000-bar skip). Datasets: ES 5m (D2), NQL 1h (D3), BTC 1h last 20,000 bars (D4). NQ 1h (D1, ≈ 6,270 bars) is too short (AI-V6). SUT-R repeats it on full histories with start offsets 0 / 5,000 / 20,000 bars.
- **Pass:** state, marker event, targets, stop and CRR′ agree on ≥ 98% of the last 1,000 bars and disagreements vanish within 2·H bars; Draw Score and "K4 gate on" are identical on the last 1,000 bars (W9).

### 3.5 Real-data conformance checks (claims the product makes; ledger Part 4.1)

| ID | Claim checked | Procedure (SUT-R, D1-D4, default inputs) | Pass / report |
|---|---|---|---|
| VP-D1 | "the Draw Score ranks targets by how easily they are reached" (claim 1, K2) | bar-level leading targets of both sides, binned by DS decile; realised O1 rate per decile r_q; Spearman ρ(q, r_q) per dataset; pooled slope of r_q on q with a week-block bootstrap CI | ρ > 0 on every dataset; pooled CI above 0 |
| VP-D2 | the frozen prior is what the research said (K3) | CITL, slope and ECE of p_prior on O5 probes per dataset, tercile and session; the RESEARCH cell (EQIDX/ENERGY ≤ 15m, H = 60) compared with E3 B.7's leave-one-instrument-out band | report only: the RESEARCH cell's CITL on D2 index/energy 5m is compared with E3 B.7's ±4.3 pp leave-one-instrument-out band (a reproduction check, no pass rule); D5 reported alone |
| VP-D3 | OE50 helps where the prior is p₀ | log loss of p_disp vs p_prior on O5 | report (E4: small gain without a validated surface; 0.3-1.3% cost with a good prior) |
| VP-D4 | "80% of closes H bars ahead fell inside this range" (claim 4) | live self-check coverage ĉ per dataset, H ∈ {20, 60, 120}, tercile, NORMAL vs PROVISIONAL; Wilson on n_eff | W5: ĉ ≥ 0.74 at n_eff ≥ 25, else relabel "≈ x% observed"; PROVISIONAL reported against E1 §11.5's 0.74-0.80 |
| VP-D5 | volatility regime is persistent and descriptive (claim 6) | Hys-B switches per 1,000 bars; run-length ratio vs shuffled | report vs E4 R1 (17-22 switches per 1,000 bars; 2.5-2.7× shuffled) |
| VP-D6 | lifecycle bookkeeping matches E6 | shares of rejected / reclaimed / accepted / consumed per TF | inside E6's reported ranges, or the difference explained by the candidate set |
| VP-D7 | sessions are exact | session H/L vs SUT-R (and E8's reference) on grid-aligned and non-aligned cells | 0 errors where R7 data exist; "approximate" flag elsewhere |
| VP-D8 | "costs use x of your risk; at POOR a zero-edge trade loses ≈ y R" (claim 7) | placebo trades binned by CRR quintile: realised mean net R vs predicted drag −CRR (the O7 unit R = S that the ledgers use; E12's unit gives −CRR/(1 + CRR)); Spearman ρ(−CRR, r). RT_math pass 2: not −CRR′. O7 fills gaps at the open on both sides, so the break term adds no expected loss under zero drift; it is tested as stop-side excess loss by P6-B1 | ρ > 0 on ≥ 2/3 of cells (E12 C1: 23/25) |
| VP-D9 | K4 availability in practice | share of bars with K4 ON per dataset and H; time to first K4 | report (feeds the user guide) |
| VP-D10 | warm-up length (AI-V2) | bars to: bar 513; Hys-B out of WARMUP; cone PROVISIONAL; cone NORMAL; first eligible bar; per TF | report; flag any TF whose typical history never leaves WARMUP |
| VP-D11 | why NEUTRAL | histogram of the first failing check (N0-N19) per TF and mode | report (diagnoses P6-M2) |
| VP-D12 | first-touch geometry stays K3 (claim 10) | calibration of P↑ against O2a and of "neither within H" | report only; never K4 in v1 |

Descriptive VP-D flags across datasets use Benjamini-Hochberg q = 0.10; only VP-D1, VP-D4 and VP-D8 have pass rules.

### 3.6 Research tests carried by the ledger and ARCH (non-blocking unless stated)

| ID | Question | Status in Phase 6 | What changes if it passes |
|---|---|---|---|
| RT-1 VOL-X11 | E4 Hys-B vs the deseasonalised z-hysteresis axis (C-01) | run on D1-D3 (persistence and reach-level information) | nothing in v1 unless Hys-B is dominated; documented |
| RT-2 LIQ-E3 | EQ cluster strength (C-19) | run (pool reach by eqCount at matched distance) | weight stays 0 in v1; reason-code wording |
| RT-3 LIQ-E12 | opposing FVG beyond crypto (C-17; AI-6 of the migration) | run on CME 1h/5m | the crypto OPTIONAL-OFF term could be built in v1.x |
| RT-4 LIQ-E13 | γ expected-reach objective (C-07) | run (UX metric: ATR delivered per target) | OPTIONAL-OFF input |
| RT-5 P3/P4 | gated online Platt challenger vs OE50 (C-06) | run on D1-D4 | replaces OE50 only if it wins on DEV and TEST and on fresh data |
| RT-6 STR-X7, STR-X12b | structure fixes whipsaw; TradingView pivot tie rule (C-23) | STR-X7 run; STR-X12b needs TradingView (NOT RUN) | documentation |
| RT-7 E15 D3.3 | HEUR2 + session clock on fresh data (C-02, W10) | run only on fresh windows | clock term enters the level (never ranking) |
| RT-8 E3 R10.2 #2 | CME 1h lvr weight | needs CME 1h after 2026-04-15: **DEFERRED** (no data offline) | the 1h-like curve stays unused |
| RT-9 V-F11b | fresh HTF read on the closing bar (row 5; AI-2 of the migration) | NOT RUN offline (OT R-11/R-12); user Bar Replay | OPTIONAL-OFF display |
| RT-10 E13 | the 60 red-team tests | §4 (blocking) | — |

### 3.7 Baselines and performance reporting (spec §28.2-28.4 → `APEX_PERFORMANCE_REPORT.md`)

- **Baselines on the same bars, costs and O7 fills:** no trade (0 R); the causal placebo; the mirror; buy-and-hold over the window (context, not in R); the E2/E16 rules (EMA-cross trend, momentum, mean reversion, previous-high/low target "toward the nearer liquidity" = E2 C3), re-run by SUT-R with O7 fills; the matched random-entry benchmark with the same geometry (E16 R10 design).
- **Trading metrics, gross and net separately:** trade count, hit rate with its break-even rate beside it, average win and loss, net expectancy with CI, profit factor, maximum and average drawdown, Sharpe, Sortino, Calmar, recovery factor, return distribution and tail loss (5% CVaR), time in market, turnover, longest losing run; by regime (Hys-B), session, instrument, year. On the chart none of these appears except the R records (ARCH §13.1 "never shown").
- **Forecast metrics per registered outcome:** O1/O5 Brier, log loss, CITL, slope, ECE (with its noise floor) for K3 and, where on, K4; O6 interval coverage by H and tercile; the Expected Path's MAE and RMSE vs the random walk (identical by construction, stated as such); directional accuracy is reported for the scenario colour only as a descriptive R (APEX makes no directional forecast; E1, E17 T1).
- **Ablation (spec §27.3):** E15 is the evidence for the feature groups. Phase 6 repeats it only for what ships: prior with vs without the lvr term in the RESEARCH cell, and OE50 on vs off (VP-D3).

---

## 4. The 60 red-team tests (APEX ∞ Part XXI)

### 4.1 Runs and variants

- **Default run:** BALANCED, Day Trading, Display Clean, Look APEX, Horizon Auto, costs Auto preset BASE, event list empty; `run_stress.mjs --script apex/APEX_ULTIMATE.pine --contract contracts/apex.json --tag apex` and `run_python_ref.py --module apex_ref --tag apex_py`, both judged by `check_stress.py` and the APEX checker `apex/APEX_TESTS/phase6/check_apex.py` (the X-assertions below).
- **Variants** (own `--tag`, input overrides by title through the contract): V-FAST (mode FAST); V-H120 (Horizon 120); V-H20 (Horizon 20); V-H5 (Custom, Horizon 5); V-ALERTS (all 16 alert toggles ON, provisional alert ON); V-MAXOBJ (Display Debug + Look Classic + every Detailed layer ON); V-COST (Manual costs set so c/A is equal across the tick-size trio); V-LEARN (level learner Off); V-COST0 / V-STRESS (Manual cost 0 / STRESS scenario); V-EVENTS (a constructed event list on S27).
- **Control scenarios** added by `make_stress.py` 1.2.0 without changing S01-S50's bytes: S15c, S16c, S17c, S18c = the same bars with the original volume (for X-VOLINV).

### 4.2 APEX-specific assertions (pre-registered; computed by `check_apex.py` from both SUTs' results and the probe)

| ID | Assertion |
|---|---|
| X-PAR | SUT-P equals SUT-R per §1.2 |
| X-BAND | every displayed leading target has 0.25 ≤ d ≤ 6; otherwise the side shows "no target within 6 ATR" |
| X-ARRIVE | no level is inserted on a bar whose own high/low already traded through it (C4(c) evaluated on insertion bars; migration AI-1) |
| X-EVT | ≤ 1 lifecycle event per side per bar; ≤ 1 sweep event per pool key; the four ARCH §6.2 invariant counters stay 0 |
| X-MERGE | no duplicate keys; no same-side pair within 0.10·A; on S42 exactly one live BSL pool at 101.00 and one SSL pool at 100.00 while untraded |
| X-LIFE | the lifecycle event sequence (state, bar, key) equals SUT-R's on the planted constructions (S06, S11, S43, S48, S49) |
| X-RARE | one marker per (side, creation key `key0`), including after an outward merge (migration AI-3); ≥ 6 bars between same-side markers; none while that side's scenario is live |
| X-PERM | V-COST0 markers ⊇ default markers ⊇ V-STRESS markers (bar, side, key); events, volatility and data checks only remove |
| X-LEARN | V-LEARN vs default: targets, ranks, DS, Approaching flags and markers bit-identical (only K3/K4 readouts may differ; ARCH principle 10) |
| X-VOLINV | every price-only plot of S15/S16/S17/S18 equals its control; volume readouts show "n/a" or UNAVAILABLE; the volume dq state is DEGRADED, not BLOCKED |
| X-K4 | VP-H2 |
| X-WARM | no marker, probe or ledger record before bar 513; warming values are na or "warming", never 0; status shows N0 |
| X-GAP | GAP flags exactly where abs(O − C[1]) > 4·A[1] (SUT-R oracle); per planted gap (S05) and per documented roll step (S23-S26) the flag fired or not is listed (migration AI-10) |
| X-HTFQ | a row whose TF is ≤ the chart TF has q_k = 0 and reads "N/A" (auto-fit off) or steps up the ladder (auto-fit on) |
| X-DST | `dst_check.py` D1-D3 with the APEX session flags: 0 offset errors; Tokyo windows do not move with US/EU DST |
| X-SCALE | V-COST trio: target identity agrees on ≥ 99% of bars, abs(DS difference) ≤ 1 on ≥ 99% of bars, marker Jaccard ≥ 0.95 (in addition to E13's C8) |
| X-REGIME | no marker while Hys-B ∈ {EXPANDED, WARMUP} or within ⌈H/4⌉ bars after a bar with TR ≥ 3·A[1] |
| X-PATH | path end = last confirmed close exactly; q10 ≤ q50 ≤ q90; cone status = NORMAL / PROVISIONAL / NONE exactly at n_eff ≥ 25 / 10-25 / < 10 (U0 when the current tercile's n_eff < 10 but the pooled n_eff ≥ 10; MATH F-40, AI-6) |
| X-SCEN | a scenario ends at the first of stop touch, one-tick target trade-through, or emission + H; its tag sits on the resolution bar; O7 net R equals SUT-R to 1e-9 |
| X-CONF | FAST emission = qualifying bar; BALANCED emission = qualifying bar + 1 with E16 A.6 true (close beyond C_t, neither T nor I touched); T, I and S frozen at the qualifying bar; a failed confirmation shows N18 and emits nothing |
| X-WHY | every change of a side's leading target has a cause code (lifecycle event, band exit, challenger takeover, budget trim, ejection); unexplained changes = 0 |
| X-CAPS | live objects ≤ 400 per type and ≤ the ARCH §16.3 worst case; polylines ≤ 8; the live target's objects exist at the end (no garbage-collection loss); every array < 100,000 elements |
| X-ALERT | ≤ 1 bundled `alert()` per bar; no (class, side, key) repeated inside its dedupe scope (classes 8-12: 10 bars; classes 1-2: never for the same `key0`); no class on ≥ 4 of 5 consecutive bars; the provisional alert fires only when opted in and starts with "PROVISIONAL" |
| X-NEUTRAL | markers ≤ 10 per side per 1,000 bars in the trendless constructions (S02, S08, S14) |

Status codes: **RUN** = runs offline in both SUTs; **APPROX** = offline approximation, the TradingView behaviour itself NOT RUN; **PARTIAL** = part runs offline; **NOT RUN** = cannot run here (reason given). Pass = every listed E13 check and X-assertion passes on every listed scenario and variant.

### 4.3 Data and market tests (1-12)

| # | Test | Scenarios / data | Procedure and APEX expectation | Checks | Status |
|---|---|---|---|---|---|
| 1 | Low-volume market | S13, S14, S18; D7 thin roots | THIN flag (RVOL ≤ 0.3) is a readout only [P-E10]; thin-window cost m = 1.5 (CME 16:00-18:00 ET) raises CRR′ | C1-C3, X-VOLINV (S18 vs S18c), X-NEUTRAL (S14) | RUN |
| 2 | Missing volume | S15, S16, S17 (+ controls) | volume features UNAVAILABLE; no na propagation; price-only outputs unchanged | C2, X-VOLINV | RUN |
| 3 | Sudden volume spike | S18 | RVOL finite, not latched after the ×50 bar and the ×10 block; nothing price-only changes | C2b, X-VOLINV | RUN |
| 4 | Extremely low ATR | S01, S02, S14, S36 | no Inf/na from divisions by A; d → large, so the band empties ("no target"); no marker in the flat block; merge tolerance never creates a pool per bar | C2, C4d, X-BAND, X-MERGE, X-NEUTRAL | RUN |
| 5 | Extremely high ATR | S03, S04 | Hys-B EXPANDED → N5; shock → N6; percentiles in [0, 100]; cone widens, stays in bounds | C2c, C3c, C4d, C5, X-REGIME, X-PATH | RUN |
| 6 | Large gap | S05; D1 weekend gaps | GAP flagged when abs(O − C[1]) > 4·A[1]; a gap-through is "no sweep evidence"; levels jumped over are terminal next bar; horizons containing the gap show N3 | C3b, C4b, C4c, X-GAP, X-EVT | RUN |
| 7 | Futures rollover | S23, S24, S25, S26; D1 roll days | which roll steps trip GAP (AI-10); pools across the step behave per the lifecycle; no stale target is shown | C4c, C4d, C5, X-GAP, X-BAND | RUN |
| 8 | Unusual tick size | S33-S36, S25; D7 (0.00001 to 1.0 ticks) | scale invariance; tick-quantised ATR; no zero-width zones | C8, X-SCALE, X-MERGE | RUN |
| 9 | Overnight session | S27, S28, S29 | CME trading day 17:00 CT; daily halt is a scheduled break inside CRR′; sessions final at the containing bar | C1, C2, X-DST (S27 session flags), VP-D7 | RUN |
| 10 | Daylight-saving transition | S30, S31, S32 | home-zone sessions follow their own clocks across US and EU changes | X-DST, C6 | RUN |
| 11 | Exchange holiday | S13 | short and missing sessions: HOLE flag inside a session; no partial day shown as a complete PD; sessions flagged APPROX | C1, C2a, X-GAP (HOLE) | RUN |
| 12 | Different asset class | S28 GC, S29 CL, S37 FX, S38 BTC; D4, D6, D7 | asset class 𝒞 from `syminfo`; RESEARCH prior only for EQIDX/ENERGY ≤ 15m at H = 60, p₀ elsewhere; FX and other roots INCOMPLETE costs (N2, no markers); crypto 12.5 bp; "unvalidated market" in K3 tooltips (R-15) | C1, C2, X-PAR | RUN |

### 4.4 Structure tests (13-22)

| # | Test | Scenarios | Procedure and APEX expectation | Checks | Status |
|---|---|---|---|---|---|
| 13 | No clear swing structure | S08 | structure state may flip (weight 0) but nothing it feeds may storm; markers ≤ ceiling | C3c, X-NEUTRAL, X-WHY | RUN |
| 14 | Repeated equal highs | S42 | 27 prints at 101.00 → one pool; eqCount an attribute; leftmost-wins tie | X-MERGE, X-RARE, C3b | RUN |
| 15 | Repeated equal lows | S42 | as 14 at 100.00 | X-MERGE, X-RARE | RUN |
| 16 | Repeated pivot changes | S42, S08 | pivots appear at i + p, never backdated; provisional pivots (states 1-2) display only | C6, VP-R5 (APX6), X-EVT | RUN |
| 17 | Fake breakout | S06 (wick spikes at bars 200, 400, 800, 801) | trade-through with a close back inside → Rejected (8), WP/SR by penetration vs 0.33·A; no close-rule BOS; no marker from a sweep | X-LIFE, X-EVT | RUN |
| 18 | Genuine breakout | S06 (close-through at 600), S43 (acceptance at 1021) | 7b Swept → 10 Accepted after K = 3 closes; BOS by close; the level leaves the target set | X-LIFE, C4c | RUN |
| 19 | Wick-only penetration | S06 | as 17; touches at exactly P are state 6, not sweeps | X-LIFE | RUN |
| 20 | Close beyond structure | S06, S43 | close-rule BOS/CHoCH at the closing bar; protected references update | X-LIFE, C6 | RUN |
| 21 | Multiple overlapping ranges | S44 | regions with span ≤ 0.75·A; FVG void merge; caps | C5, C3c, X-CAPS, X-MERGE | RUN |
| 22 | Contradictory HTF structure | S12 | rows disagree; A_c computed; BALANCED abstains only at A_c = −1 (N17) [P-E11]; otherwise markers unaffected; no HTF repaint | C6, X-PAR, X-HTFQ | RUN |

### 4.5 Liquidity tests (23-33)

| # | Test | Scenarios | Procedure and APEX expectation | Checks | Status |
|---|---|---|---|---|---|
| 23 | Pool formation | S42, S43, S49 | a pool appears at its confirmation bar with `confT`; display anchor at the print candle | X-LIFE, X-ARRIVE, C6 | RUN |
| 24 | Repeated pool interaction | S43 | touches are attributes; the first trade-through ends the pool's life; the dead-keys ring stops re-entry | X-EVT, X-LIFE | RUN |
| 25 | Sweep | S43, S48 | one event per pool; the confirmed sweep alert only at the close; the provisional tag only live | X-EVT, C7b, X-ALERT (V-ALERTS) | RUN |
| 26 | Sweep and reclaim | S11 | 7b → 9 Reclaimed when a close ≤ P within N = 3 closes; no direction, no marker effect | X-LIFE | RUN |
| 27 | Acceptance beyond pool | S43 | 7b → 10 after 3 closes; 10 → 9 (FB) on a close back within M = 11 bars, else 12 Consumed | X-LIFE, C4c | RUN |
| 28 | Partial mitigation | S49 (10 gaps traded into) | fill < delivery setting → state 11, range cropped, still Active | X-LIFE, C4a | RUN |
| 29 | Full mitigation | S49 (10 gaps closed through) | removed; never an active target afterwards | C4c, X-LIFE | RUN |
| 30 | Expiration | S49 (4 never revisited) | no age-based expiry (E6 B.6); removal only by ejection (15·`atrE`) or budget trim (state 14), each with an event | X-WHY, X-EVT | RUN |
| 31 | Multiple competing targets | S44 | per-side rank = distance order; equal priors → no leading side (N10); challenger 1/2 bars; both sides drawn with equal weight | C3c, X-WHY | RUN |
| 32 | Cluster duplication | S42, S44 | no duplicate keys; each pool counted once in a region | X-MERGE | RUN |
| 33 | Target disappearing incorrectly | S49, S44, S05 | every target change has a cause code | X-WHY, C4c | RUN |

### 4.6 Signal tests (34-43)

| # | Test | Scenarios | Procedure and APEX expectation | Checks | Status |
|---|---|---|---|---|---|
| 34 | Strong trend | S09, S10, S50 | no target on the wrong side; markers obey Q (rarity); path flat at C_t | C4b, C5, X-RARE, X-PATH | RUN |
| 35 | Sideways market | S08 | NEUTRAL most of the time; no storms | X-NEUTRAL, C3c | RUN |
| 36 | Reversal | S11 | a live scenario ends by stop touch with "✕" at that bar; I1-I4 events are reason codes, not withdrawals [P-E17] | X-SCEN, X-PAR | RUN |
| 37 | Trend exhaustion | S50 | nothing claims a direction; DS follows distance; targets above the stall high stay until ejection | C3c, C4b, X-WHY | RUN |
| 38 | Conflicting features | S12 | structure and HTF disagree with the leading destination: only N17 in BALANCED changes anything; tooltips explain the disagreement | X-PAR, VP-H3 | RUN |
| 39 | Missing feature | S17 (volume), S19-S21 (history), empty event list | a check whose input is not VALID is NOT-PASSED with its reason, never a 0 score; empty events = "unknown", disclosed, not blocking | X-WARM, X-VOLINV, VP-H2 | RUN |
| 40 | Threshold boundary | S48 (closes ±1-3 ticks around 20,000.00) + constructed SUT-R/SUT-P unit cases | equality is not a trade-through; CRR′ = 0.05 → MARGINAL, 0.10 → POOR; pPrior = 0.5 → Approaching; d = 0.25 and 6 in band; b = 0.5 and 8 allowed; n_eff = 10 and 25 at the upper status | X-LIFE, unit cases, C7 | RUN |
| 41 | Duplicate signal | S43, S42, S44 | one marker per (side, `key0`); one bundled alert per bar; no re-announcement | X-RARE, X-ALERT, C3a | RUN |
| 42 | Signal invalidation | S11, S50 | stop touch → INVALIDATED at that bar; a gap through I fills at the open; plan lines removed; path grey dashed for ⌈H/6⌉ bars | X-SCEN | RUN |
| 43 | Delayed confirmation | S48, S11 (V-FAST vs default) | BALANCED emits at t + 1 only when A.6 holds; FAST emits at t | X-CONF, VP-R6 | RUN |

### 4.7 Forecast tests (44-52)

| # | Test | Scenarios | Procedure and APEX expectation | Checks | Status |
|---|---|---|---|---|---|
| 44 | Flat market | S02 | path = C_t; cone NONE or PROVISIONAL per n_eff; no Inf while A → 0 | C2b, X-PATH | RUN |
| 45 | Strong trend | S09, S50 | the path stays flat by design (no drift detected); live coverage reports any under-coverage honestly (R) | X-PATH, C5, VP-D4 wording | RUN |
| 46 | Sudden reversal | S06, S11 | cone re-anchored every bar; shock window blocks markers | X-REGIME, X-PATH | RUN |
| 47 | Target reached early | S09, S10, S50 | TARGET at the one-tick trade-through bar, "✓" tag, no time exit | X-SCEN | RUN |
| 48 | Target never reached | S02, S50 | EXPIRED at emission + H, "EXP" tag, net R at that close | X-SCEN | RUN |
| 49 | Volatility shock | S03 | TR ≥ 3·A[1] → N6 for ⌈H/4⌉ bars; EXPANDED → N5; no markers | X-REGIME, C3c | RUN |
| 50 | Long forecast horizon | V-H120 on S02, S03, S09, S11, S50, S45 | W_g = 3,960 per ring (24 rings ≈ 95,000 floats); W_cal = 13,000; NONE/PROVISIONAL/NORMAL per the ARCH §9.2 history table | X-PATH, X-CAPS, C5 | RUN |
| 51 | Short forecast horizon | V-H20, V-H5 on the same set + S41 (1m) | CMR_H > 0.10 → "H too short for costs" → C check MARGINAL → no markers (e.g. 1m at H ≤ 40 [P-E17]); block ring at H = 5 ≤ 253 blocks × 144 floats, also with W_cal = 20,000 (AI-V1; ARCH §10.4 floor, RT_pine) | X-CAPS, X-PERM, C2 | RUN |
| 52 | Conflicting target ranking | S44 | equal priors → no leading side; Classic zone 2-bar challenger | C3c, X-WHY | RUN |

### 4.8 Pine tests (53-60)

| # | Test | Scenarios / method | Procedure | Checks | Status |
|---|---|---|---|---|---|
| 53 | Maximum drawing objects | S45, S46 with V-MAXOBJ | objects alive per type vs caps and ARCH §16.3; per-bar pool sizes from the probe | C5, X-CAPS, OT T10 | PARTIAL: object state RUN; on-screen rendering NOT RUN (no TradingView) |
| 54 | Maximum practical historical window | S45 (20,000 1m bars); D3 in SUT-R | run time per bar (C9, a relative proxy); memory per array | C1, C9, X-CAPS | PARTIAL: TradingView's plan depth and time limit NOT RUN → P6-R1 (user Profiler) |
| 55 | Insufficient warm-up data | S19 (12 bars), S20 (50), S21 (150); `--bars 300` | no error; na or "warming", never 0; no marker or ledger before bar 513; N0 shown | C1, C2a, X-WARM, VP-D10 | RUN |
| 56 | Realtime updates | S47, S48; OT T7 | confirmed values after replay equal history; confirmed-only events never on an unconfirmed tick | C7, VP-R4 | APPROX: true realtime ticks NOT RUN |
| 57 | Bar Replay | offline proxy only: VP-R1 prefix + S47 replay | — | — | **NOT RUN**: Bar Replay exists only inside TradingView (no access). User checklist: Bar Replay Forward over 200 bars vs a fresh load |
| 58 | Symbol change | proxy: fresh runs per symbol preset (S33-S38, D6, D7) | state must depend only on the chart's own data and inputs | X-PAR per preset | **NOT RUN** as a UI action (no TradingView); proxy RUN |
| 59 | Timeframe change | proxy: fresh runs at 1m (S41), 5m, 1h, D (S40), W (S39) | ladder auto-fit; rows below the chart N/A or stepped up; H-derived constants recomputed | X-HTFQ, C1 | **NOT RUN** as a UI action; proxy RUN |
| 60 | Chart reload | proxy: VP-R2 (T6 prefix, default inputs) and P6-S1 (T5 start-point) | — | VP-R2, P6-S1 | **NOT RUN** as a UI action; proxy RUN |

### 4.9 Failure protocol (spec Part XXI)

For every FAIL: (1) **reproduce** on the smallest scenario and bar range that shows it; (2) **document** in `apex/APEX_TESTS/phase6/FAILURES.md` (test #, scenario, bar, expected, observed, both SUTs' values); (3) **root cause** class: SUT-P defect, SUT-R defect, PineTS divergence (R-1…R-12, named), architecture ambiguity; (4) **fix** under the Phase 5 rules (single writer, BUILD_PLAN step gate G1-G6, snapshot); (5) **re-run** the failed test plus the full C6/VP-R1 regression and every test touching the changed module; (6) **remaining limitation** recorded in `APEX_DATA_LIMITATIONS.md` and, for anything repaint-related, `APEX_REPAINT_AUDIT.md`. A test is never re-scored by changing its pass rule after seeing the result (§5 rule 1).

---

## 5. Statistical protections

1. **Pre-registration and freeze:** this file's hash before any APEX output is read; deviations appended with both texts (§0 freeze rule).
2. **Data-touch accounting and the fresh-window rule** (§2.2): design-in-sample data supports conformance and harm claims only; positive claims need fresh data.
3. **Chronology only:** no shuffled bars; DEV/TEST by time; embargo H + 513 bars between them; overlapping labels purged with `apexstats.purge_embargo`; any learned component evaluated walk-forward (`walk_forward_splits`), and the on-chart learners are causal by construction.
4. **Dependence:**
   - trade statistics cluster by calendar week (CME pooled across instruments; BTC by ISO week);
   - overlapping-window outcomes use deff = V/Σ p(1 − p) and n_eff = n/H (row 174; deff 4-28 in the research);
   - bootstrap = stationary block bootstrap, mean block from `optimal_block_length`, ≥ 2,000 reps. E5 R10 found it anti-conservative at n ≈ 500 with strong autocorrelation (coverage 0.92), so every interval uses the **larger** of the bootstrap and the HAC (Newey-West, Andrews lags) standard error, and small-n results are labelled approximate.
5. **Anytime validity** wherever a statistic is watched over time (the on-chart verdict, the K4 gate): the normal-mixture confidence sequence u(v) with ρ = 10, α = 0.05. P6-M1 reports it, but its one-look KILL decision uses the fixed-sample interval (§3.4, RT_math). The on-chart statistics run on sliding windows (W_cal; the 300-record ring), where the guarantee is approximate. Under H₀ the chance of ever crossing rose from 1.8% over one window to 3.5% over four (`rt_math2_checks.py` R2-8). P6-P1 reports the "ever" false-label rate against the number of windows elapsed (RT_math pass 2).
6. **Multiple testing:**
   - the P6 hypotheses are separate decisions with separate consequences, each at α = 0.05;
   - the KILL rule is protective and uncorrected (§3.4);
   - within VP-D families, BH q = 0.10 for flags;
   - research tests RT-1…RT-7 use Holm within each test's own family, as their atlas pre-registrations state.
7. **No tuning on TEST.** Any re-tuned value (P6-M2, M3, P1) reports the number of configurations tried, the PBO (`pbo_cscv`, 16 blocks) and, for trading metrics, the deflated Sharpe ratio with n_trials = configurations (`deflated_sharpe_from_trials`). PBO > 0.5 rejects the configuration.
8. **Minimum samples and MDE:** no verdict words below 30 effective markers and 20 blocks; every rate printed with n and an interval; every null printed with its MDE.
9. **Baselines everywhere:** placebo, mirror, no trade, the E2/E16 rules and matched random entries on the same bars and fills (§3.7).
10. **Cost realism:** BASE presets primary, LOW and STRESS as sensitivity; thin-window m = 1.5; crypto 12.5 bp; gross and net always separate; symbols without a preset stay INCOMPLETE (no invented costs).
11. **Survivorship and selection:** every dataset in §2.1 is reported, including failures; no dataset is dropped after results are seen; exclusions are the pre-listed DATA_CATALOG ones (MNQ_SK synthetic window, BTC before 2017, BTC outage windows, interleaved and stale CME bars).
12. **Negative results are reported** in full (prohibition 11); the E13 report's `RESULTS_PLACEHOLDER` is replaced by the APEX results beside the v2 baseline.
13. **Stability:** every headline number also by year (D3, D4), instrument and session, with sign consistency stated.
14. **Reproducibility:** each result quotes the script SHA-256, the data SHA-256, the PineTS version, the Python package versions and the exact command (OT §7.1 rule).
15. **Simulation hygiene** (P6-P1): seeds fixed and recorded; tuning seeds disjoint from confirmation seeds; the Monte Carlo truth table uses ≥ 10⁶ paths and is shipped with its own SHA-256.

---

## 6. Acceptance criteria

### 6.1 Release gates

| ID | Criterion | Source tests | Blocking? | If it fails |
|---|---|---|---|---|
| AC-1 | static gate clean | VP-C1, VP-R5 | yes | fix (Phase 5 rules) |
| AC-2 | formulas exact | VP-C2, VP-0e | yes | fix |
| AC-3 | Pine ↔ Python parity on every dataset both can run; residuals only named PineTS divergences | VP-C3, VP-C4, X-PAR | yes (the SUT-R statistics are void without it) | fix SUT-P or SUT-R |
| AC-4 | no repaint: T3 12/12, T4 and C6 identical, T6 0 mismatches, T7/C7 0 confirmed mismatches, placement exact | VP-0c, VP-R1, VP-R2, VP-R4, VP-R6, VP-R7 | yes | fix; no "no repaint" wording until it passes |
| AC-5 | start-point parity | P6-S1 | yes | fix the bounded-window implementation (W9) |
| AC-6 | invariants and honesty: 0 violations | VP-C5, VP-H1-H5 | yes | fix |
| AC-7 | the 60 red-team tests: each PASS, or FAIL → fixed → PASS, or a documented and disclosed limitation; NOT RUN items listed with reasons; E13 checks C1-C5 and C8 PASS on every applicable scenario (v2 failed C3 on 47/50, §10 of the migration) | §4 | yes | §4.9 |
| AC-8 | budgets: 8 requests / 60 tuple elements; ≤ 64 plot counts (33 declared); objects ≤ caps; every array < 100,000 elements, including Custom H = 5 with W_cal = 20,000 on 4h and daily data (≤ 253 blocks × 144 = 36,432 floats under the ARCH §10.4 W_blk floor; without the floor 1,002 blocks = 144,288 floats would halt the script, RT_pine) | X-CAPS, OT T10, test 50/51 | yes | ARCH §16.5-16.6 mitigation |
| AC-9 | P6-M1 executed and its consequence applied | §3.4 | consequence is mandatory | markers OFF for the KILLed TF group/mode; user told |
| AC-10 | P6-M2 rare but alive | §3.4 | yes, with the pre-registered remedy | adjust persistence/range only; re-measure on fresh data |
| AC-11 | P6-P1 FLR ≤ 2% | §3.4 | yes for K4 display | K4 disabled (Draw Score only) until a configuration passes |
| AC-12 | P6-F1 | §3.4 | yes for interpolation | anchors only |
| AC-13 | cone coverage ≥ 0.74 at n_eff ≥ 25 | VP-D4 (W5) | wording | relabel "≈ x% observed" or widen by a documented factor |
| AC-14 | P6-B1 | §3.4 | wording/defaults | AI-V7 proposal |
| AC-15 | Draw Score orders reach | VP-D1 | yes (claim 1) | the rank claim is withdrawn from the user guide and tooltips |
| AC-16 | the user's in-platform checklist (§6.3) | — | blocks TradingView claims, not delivery | the NOT RUN wording stays |

### 6.2 Wording that each result unlocks (ledger Part 4)

| Wording | Requires |
|---|---|
| "Confirmed values do not change on later bars (tested offline: prefix, reload, start-point, live approximation)" | AC-4, AC-5, AC-7 tests 55-60 proxies |
| "… and in TradingView Bar Replay" | the above + the user's Bar Replay check |
| "Compiles in TradingView" | the user's compile (BUILD_PLAN checkpoint 3) |
| "PoT(H): x% ± y (calibrated on this chart)" on any chart | AC-11 + that chart's gate ON |
| "80% of closes H bars ahead fell inside this range" | AC-12 + AC-13 |
| "Nearer liquidity in ATR is reached more often; the Draw Score ranks that" | AC-15 |
| Marker "Here / Placebo / verdict" lines | ≥ 30 effective markers and ≥ 20 blocks on that chart |
| Any edge, win-rate or accuracy claim | never in v1 (E2, E16, E15; ledger 4.2 #2) |

### 6.3 In-platform checklist for the user (NOT RUN here; no TradingView access)

1. Paste and compile; record errors and warnings (a 1-hour ban follows 3 warnings in a row, ARCH R-10, so compile only the release candidate).
2. Bar Replay Forward over 200 bars on NQ1! 5m and on BTCUSD 1h; compare markers, targets, stop lines and the status line with a fresh load at the end bar.
3. Create one bundled alert; let one confirmed event fire live; reload the chart and confirm the event sits on the same bar.
4. Profiler on a 20k-bar 1m chart and a 40k-bar 5m chart (P6-R1).
5. Optional: open a marker tooltip on TradingView mobile (ARCH §22.2).

---

## 7. Outputs and file layout

| Path | Content |
|---|---|
| `apex/APEX_TESTS/phase6/prereg.sha256` | hash of this file + UTC time |
| `apex/APEX_TESTS/phase6/DATA_TOUCH.md` | VP-0 audit |
| `apex/APEX_TESTS/phase6/ref/apex_ref.py` | SUT-R |
| `apex/APEX_TESTS/phase6/check_apex.py` | X-assertions |
| `apex/APEX_TESTS/phase6/sim/` | P6-P1/P1b simulator, truth table, seeds |
| `apex/validation/stress/contracts/apex.json`, `probes/apex_probe.pine` | exposure (§1.3) |
| `apex/APEX_TESTS/phase6/out/` (git-ignored) | raw results |
| `apex/APEX_TESTS/phase6/RESULTS.md`, `REDTEAM_60.md`, `FAILURES.md` | results with hashes and commands |
| `apex/research/experiments/E13_stress_suite.md` | placeholder replaced by APEX vs v2 results |
| `APEX_STATISTICAL_VALIDATION.md`, `APEX_REPAINT_AUDIT.md`, `APEX_PERFORMANCE_REPORT.md`, `APEX_DATA_LIMITATIONS.md` | the Part XXIX deliverables built from the above |

---

## 8. Architecture issues (recorded, not silently resolved)

| ID | Where | Issue | Evidence | Plan handling / recommended fix |
|---|---|---|---|---|
| **AI-V1** | ARCH §6.1, §6.4 vs §10.4 | The block stride is "135 statistics" in §6.1/§6.4 but §10.4 lists 4 + 21 + 9 + 12 + 3 + 60 + 30 + 1 + 2 = **142**. §10.4 also says B_max ≤ 252 "(worst case H = 20 on a 1h chart)": at H = 20 it is 127; 252 occurs at H = 10 (Custom) on charts with ≤ 40 bars per day; Custom H = 5 gives 419 (1h) to 502 (4h) blocks = 71,284 floats in one array (still < 100,000). The pending-probe bound is 210 at H = 40, not 182. | EX-21 of `apex_math_examples.out.txt` | AC-8 checks the real worst case; fix §6.1, §6.4, §10.4 text |
| **AI-V2** | ARCH §6.3 (pct_ds warm-up), §12.3 N0 | N0 reads "warming up 412/513", but Hys-B stays WARMUP until every slot used in the last 500 bars has ≥ 20 sessions of history, then needs 500 percentile values: ≈ 960 bars on CME 1h, ≈ 2,340 on 15m, ≈ 6,020 on 5m and **≈ 28,100 on 1m** (computed here: 20 sessions × bars per session + 500). V blocks every marker until then, so 1m charts with a typical history load may never leave WARMUP; risk R-3 does not mention it. | ARCH §6.3, §12.2 V | VP-D10 measures it; N0's denominator should show the real requirement; P6-M2 reports 1m separately |
| **AI-V3** | ARCH §13.6 vs the E13 contract | The 18 data-window plots lack fields the E13 checks need (target top/bottom/id, lifecycle events, confirmed flag, ATR, alert class and key). | `contracts/apex_TEMPLATE.json` | probe of globals (§1.3); S17-S19 keep those names global |
| **AI-V4** | ARCH §14 messages vs E13 C3(b) | C3(b) keys on "`<kind>: … @ <price>`"; APEX's message templates do not use that form, so C3(b) would pass vacuously. | `check_stress.py` C3 text | X-ALERT through the probe's per-class key plots |
| **AI-V5** | ARCH §19.2 P6-M1 | "BALANCED and FAST … markers default OFF for that TF group" does not say whether a KILL in one mode switches off both; BTC 1h has no stated consequence (R-5 names BTC). | ARCH §19.2, §23.1 | applied per mode (§3.4); BTC reported to the user without a default change |
| **AI-V6** | ARCH §19.2 P6-S1 | "≥ W_cal + H + 513 bars" (≥ 11,573 with the 1,000-bar skip at H = 60) cannot be met on the CME 1h files (≈ 6,270 bars). | DATA_CATALOG | P6-S1 on ES 5m, NQL 1h, BTC 1h |
| **AI-V7** | ARCH §19.2 P6-B1 | no failure consequence is stated | — | proposal in §3.4; to be confirmed by the lead architect before Phase 6 starts |
| **AI-V8** | ARCH §19.2 P6-M1/M2 "fresh period" | offline, fresh CME data exist only as ≈ 13 trading days of MES/MNQ 1m (D5); fresh 1h/5m CME does not exist, and BTC after 2025-01-07 is fresh only if VP-0 confirms it | DATA_CATALOG; E15 D3.3 | a CME "BEATS" cannot be confirmed in Phase 6; stated as a limitation |
| **AI-V9** | ARCH §12.2 Q·Data "roll flag" | no module defines it; 6 of 8 ES/NQ 1h roll steps are below 4·A[1] | migration AI-10 | X-GAP reports it per roll step |
| **AI-V10** | ARCH §3.3 edge E-5 | the "confirming bar lies inside the level's window" argument fails for R1/R2/R4-R6 levels | migration AI-1 | X-ARRIVE tests the insert-time guards |

---

## 9. Provisional dependencies

| Test or consequence | Rests on | If the pending verdict reverses |
|---|---|---|
| O7 fill rules used by P6-M1, X-SCEN; I1-I4 as reason codes (test 36); Auto H and the 15m cone cap (tests 50-51) | [P-E17] | rules change in one place (ARCH §19.1); the affected tests are re-run |
| Marker "Tested" text checked by VP-H3 | [P-E2], [P-E17] | the text and VP-H3's expected strings change |
| BALANCED abstention at A_c = −1 (tests 22, 38) | [P-E11] | BALANCED = confirmation only; X-CONF and P6-M1 re-run |
| Volume-trust readouts (tests 1-3) | [P-E10] | wording only; X-VOLINV unaffected (volume has weight 0) |
| Every Pine mechanic (rings, HTF reads, alerts, polylines) | [P-E14]; TradingView NOT RUN | fixed after the user's compile and Bar Replay |
| Any "non-repainting" wording | [NR-E13] → this plan's AC-4 and AC-7 | not stated until both pass |

*End of VALIDATION_PLAN.md. The kill-rule sensitivities, the gate sample sizes (790 / 5,180 / 8,950, reproducing ARCH §10.4), the warm-up lengths and the Wilson bounds were computed for this plan from the stated formulas; no experiment was re-run and no APEX result exists yet.*
