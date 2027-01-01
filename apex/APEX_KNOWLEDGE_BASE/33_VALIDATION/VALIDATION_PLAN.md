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

---

## Deviations (appended after the freeze)

The plan above was frozen at 2026-12-04T09:18:53Z (`apex/APEX_TESTS/phase6/prereg.sha256`, SHA-256 `95f9b2da…a47f3`) and is not edited. Each entry quotes the frozen text and the new text, gives the reason and the UTC time, and says whether results had been seen (the header's freeze rule, line 4; the E17 Part A / Part C convention). Where an entry and the body disagree, the entry governs. The frozen plan is every byte up to and including the "*End of VALIDATION_PLAN.md …*" line above; that prefix is unchanged, so its SHA-256 still equals `prereg.sha256`. DEV-1 to DEV-12 come from the atlas and data-lab red-teams (R5-R9b, D1); DEV-13 to DEV-42 from the E10-E17 verifications. All were written on 2026-12-05 in the Phase 4 reconciliation (ARCH §20.1, "Verification reconciliation, 2026-12-04").

### DEV-1 · VP-0c on the pinned post-H-17 harness (§3.0)

- **Old:** | VP-0c | harness controls `repaint_test.mjs --self-test --with-live` on NQ 1h, GC 1h, ES 5m, BTC 1h (OT T3) | 12/12 on each; a failed control voids T4-T7 on that dataset |
- **New:**
  - Phase 6 pins one repository commit for the harness (`validate.cjs`, `run_pinets.mjs`, `repaint_test.mjs`) and the E13 stress suite, and runs every VP-0, VP-C, VP-R, P6-S1 and §4 test at that commit.
  - The pinned commit includes H-17 (a plot with an `offset` is also compared at its computing bar), H-18 (lint fixes), H-19 (CSV loader) and H-20 (exit code 2 on a harness error) (OT §4.5, R10 third pass).
  - VP-0c runs at that commit on NQ 1h, GC 1h, ES 5m and BTC 1h. The pass rule is unchanged: 12/12 on each; a failed control voids T4-T7 on that dataset.
  - The VP-0c run of 2026-12-04 09:20-09:30 UTC (HEAD `6a62e59`, `apex/APEX_TESTS/phase6/VP0_CONTROLS.md`) used the pre-H-17 `repaint_test.mjs`, so it does not count for the pinned commit.
  - Every result quotes the pinned commit and the SHA-256 of the three harness files (§5 item 14).
- **Reason:** H-17 changed `repaint_test.mjs` after the freeze (commit `1ffeb99`, 2026-12-04T20:14Z). After H-17 only NQ 1h was re-run (12/12, identical numbers), and OT T3 still asks for all four datasets (OT §7.1 T3, §11 issue 11, R10 residual concern 9). The E13 R10 review also found harness drift (`run_pinets.mjs` was d7528a16 at run time and has changed since) and asks Phase 6 to pin the harness commit it runs with.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-2 · VP-R1 compares offset plots at their computing bar and cuts inside HTF buckets (§3.2)

- **Old:** | VP-R1 | no repaint, prefix (OT T4) | `repaint_test.mjs --mode prefix --alerts`, 6 cuts over the last 500 bars, calculation window covering all bars, on NQ 1h, ES 5m, GC 1h, BTC 1h; and C6 on every stress scenario with a cut, both SUTs | 0 mismatches on every signal plot at every cut; 0 differing alert keys or messages |
- **New:** | VP-R1 | no repaint, prefix (OT T4) | `repaint_test.mjs --mode prefix --alerts`, 6 cuts over the last 500 bars, calculation window covering all bars, on NQ 1h, ES 5m, GC 1h, BTC 1h; the cuts are passed with `--cuts` so that at least 2 fall strictly inside a bucket of every requested HTF (240, D, W; from the request's own `time[1]`), never on a bucket boundary, and a planted per-HTF leak control (`lookahead_on` without `[1]`) run on the same cuts FAILS for each HTF; and C6 on every stress scenario with a cut, both SUTs | 0 mismatches on every signal plot at every cut, both at the display position and, for every plot with a non-zero `offset`, at its computing bar (`computing_bar_mismatches` = 0); 0 differing alert keys or messages; the leak control flagged for every HTF | VP-R2 ("as VP-R1") inherits the computing-bar comparison.
- **Reason:** before H-17 (OT R10 third pass), `prefix` compared plots only where they are displayed. A plot shown with a positive `offset` could therefore hide a `lookahead_off` read or a `last_bar_index` window: control C3 gave 0 mismatches at 6 cuts before the fix and was caught at every cut after it. The harness verdict now requires both counts to be 0 (OT §7 step 4, T4), while the frozen text names only the first. This makes the test stricter. Cut rule (E14 R10): E14's cut at bar 6,021 ended exactly on a 240 bucket, so its 240 leak control FAILed at 5,771 and 6,258 but was IDENTICAL at 6,021; a cut on a bucket boundary cannot see an HTF leak, and the planted per-HTF control shows that each HTF is actually exercised. Both changes make the test stricter.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-3 · P6-S1: the strict convergence reading (§3.4)

- **Old:** - **Pass:** state, marker event, targets, stop and CRR′ agree on ≥ 98% of the last 1,000 bars and disagreements vanish within 2·H bars; Draw Score and "K4 gate on" are identical on the last 1,000 bars (W9).
- **New:**
  - **Pass:** state, marker event, targets, stop and CRR′ agree on ≥ 98% of the last 1,000 bars, and disagreements vanish within 2·H bars. "Vanish" is read strictly, as OT T5 pre-registers: for each listed output, the last disagreeing bar + 1 − the larger start offset (the harness's `bars_to_converge`) is ≤ 2·H. SUT-R applies the same rule after its largest start offset.
  - Episode statistics (number of runs of disagreeing bars, longest run) are reported beside the verdict and do not decide it.
  - Draw Score and "K4 gate on" are identical on the last 1,000 bars (W9).
  - If the owner of PENG-10 (pine_eng; OT §11 issue 10) prefers the episode reading, that change is appended here before any APEX start-point result is computed.
- **Reason:**
  - PENG-10's rule admits two readings (OT §11 issue 10): the last disagreement within 2·H bars of the later start (strict), or every run of disagreements ending within 2·H bars (episodes).
  - DOL v2 fails under both readings, but an APEX result near the boundary may not (OT R10 residual concern 5).
  - OT T5 pinned the strict reading in the R10 third pass, after this plan's freeze. Fixing the reading before any result is seen prevents choosing it afterwards.
  - The same rule binds VP-R3 (= P6-S1) and AC-5.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-4 · VP-C1: lint counts after H-18, and lints reported as heuristics (§3.1)

- **Old:** | VP-C1 | static gate (OT T1, BUILD_PLAN G1-G3) | `validate.cjs`; `pine_parse.sh` against the S19 snapshot; `lint_apex.sh` with all six lints blocking (L-PCT, L-WORDS, L-LBI, L-TIME, L-REQ, L-TAG) | 0 validator errors; 0 APX1/APX3/APX6/APX7; every APX2 fixed or justified; 0 lint hits |
- **New (pass column):**
  - 0 validator errors.
  - 0 APX1/APX3/APX6/APX7 at the pinned linter (DEV-1). The H-18 lint changes do not narrow what counts: an APX3 finding on a variable offset (`high[n]`; an error at the freeze, a warning since H-18) counts, and so does an APX7 finding on an unresolved, non-literal `lookahead` argument.
  - Every APX2 fixed or justified. Since H-18, APX2 also flags user functions and methods whose body uses `ta.*`, `request.*` or `[]` in a lazy `and`/`or` operand. False positives are possible, so a justification names the function and says why skipping it on some bars cannot change a signal.
  - 0 lint hits.
  - VP-C1 is reported as a heuristic check with known misses: APX3 mixed expressions such as `close[1] + high` and returns inside blocks; APX1 wrapped headers and nested calls; timeframes and offsets held in variables; only the last overload of a user function is examined (OT §2.2, R10 residual concern 2). It is never cited alone as evidence of no repaint; VP-R1 is the backstop for plotted values.
- **Reason:** H-18 (OT R10 third pass, after the freeze) changed the lints' severities and coverage. APX3 variable offsets went from error to warning, because the lint cannot tell whether n ≥ 1. APX7 now reports unresolved arguments separately. APX1 now checks single-line bodies, and APX2 covers user functions. Without this entry, a variable-offset read that failed VP-C1 at the freeze could be read as passing it now.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-5 · VP-R5: commit-vs-reload constructs, a positive control, and the same counting reported as a heuristic (§3.2)

- **Old:** | VP-R5 | static repaint lints | L-LBI, L-TIME, L-REQ (APX3, APX7), APX6 | 0 hits |
- **New:** | VP-R5 | static repaint lints (the only offline check of commit-vs-reload constructs, E13 R10.3) | L-LBI, L-TIME (incl. `barstate.ishistory`), L-REQ (APX3, APX7), APX6, at the pinned linter (DEV-1), and every validator APX5 note reviewed; positive control first: the same lints and validator run on `apex/validation/stress/controls/r10_planted_controls.pine` must flag `leakD`, `devD` and `rtCount`, else VP-R5 has no demonstrated sensitivity | 0 hits, counted as in DEV-4 (the APX3 variable-offset warning and the APX7 unresolved-argument finding count); every APX5 note on APEX explained in `FAILURES.md` or removed; the positive control flagged. Reported as a heuristic check: the lints can miss APX3 mixed expressions and returns inside blocks, timeframes or offsets held in variables (APX5, APX6, APX7), and all but the last overload of a user function (OT §2.2, R10 residual concern 2). A VP-R5 pass never supports a "no repaint" statement alone; VP-R1 with the VP-0c controls carries that for plotted values |
- **Reason:** as DEV-4. The lints are heuristics with documented misses, and H-18 changed their severities after the freeze. E13 R10.3: C7 recomputes each bar as historical, so commit-vs-reload divergence (`request.security` without `[1]`, `barstate.isrealtime`/`ishistory`, `timenow`, `varip`) must be caught statically, and the R10 planted file is the positive control that shows the lints can see it.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-6 · D1 spans as the data lab builds them (§2.1)

- **Old:** | D1 | CME 1h: ES, NQ, YM, RTY, GC, CL (+ MES, MNQ for cost presets) | 2025-03-21 → 2026-04-15 (≈ 6,270 bars each) | P6-M1/M2 (1h), VP-D, parity |
- **New:**
  - D1 uses the data lab's default 1h files:
    - ES, NQ, MES, MNQ: vendor 1h, 2025-03-21 → 2026-04-15 (6,270-6,272 bars);
    - CL: vendor 1h, 2025-06-01 → 2026-04-15 (4,520 bars, LOW QUALITY);
    - YM and RTY: rebuilt from 1m, 2026-01-20 → 2026-04-15 (1,400 bars each);
    - GC: rebuilt from de-interleaved 1m, 2026-01-20 → 2026-03-26 (1,087 bars).
  - "≈ 6,270 bars each" holds for ES, NQ, MES and MNQ only.
  - The excluded `1h_vendor` files of YM, RTY and GC are not used. A result that uses one is labelled post hoc (DATA_CATALOG §6 item 12).
  - P6-M1/M2 (1h) and the VP-D checks report n per dataset, so the one-quarter YM, RTY and GC series show their own, smaller samples.
- **Reason:** the frozen span holds only if YM, RTY and GC are read from their excluded vendor files (rule (a): off-contract share > 1%; GC 12.9%). The data lab's R10 review, committed 2026-12-04T09:43Z, made any such use post hoc. The spans above are from `apex/validation/data_catalog.json`.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-7 · QC flags have look-ahead: report with and without them (§2.1, §5 item 11)

- **Old:** ### 2.1 Datasets (all from `apex/validation/data/`, loaded with `apexdata.py`; exclusions per DATA_CATALOG)
- **New:**
  - The data lab's QC flags are offline filters with look-ahead: `clean=True` and `drop_thin=True` are computed over whole files, so they select bars with information a live chart does not have (DATA_CATALOG §6 item 10, R10).
  - The filtered files remain the primary sample, as pre-registered.
  - P6-M1, P6-M2 and the VP-D checks with pass rules (VP-D1, VP-D4, VP-D8) are also reported on the CME datasets (D1, D2, D7, where they run) loaded with `clean=False, drop_thin=False`.
  - A verdict that differs between the two runs is reported as filter-dependent in `RESULTS.md` and `FAILURES.md`. Neither run equals the TradingView series (APEX_DATA_LIMITATIONS §3 P4); together they bracket the filters' effect.
- **Reason:** the data lab's R10 review documented the look-ahead in the flags and asks that results be reported with and without them where the difference could matter. Marker verdicts and the coverage and cost claims are such cases.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-8 · D5 is the same vendor as D1, D2 and D7 (§2.1, §2.2)

- **Old:** | D5 | **Fresh CME tails:** MES_SK and MNQ_SK 1m (MNQ_SK rows before 2026-03-05 are synthetic and excluded) | 2026-04-15 → 2026-05-01/04 (≈ 13 trading days) | replication only |
- **New:** D5 comes from the same vendor as D1, D2 and D7 (TopstepX). MES_SK equals MES on 29,427 bars, and MNQ_SK equals MNQ on every bar from 2026-03-05 (DATA_CATALOG §6 item 3; R10 residual concern 1). A replication on D5 (§2.2) is a later-period replication from the same source, not an independent-source one, and is worded that way in `RESULTS.md` and the user-facing text.
- **Reason:** the data lab's R10 review confirmed that both `_SK` second sources are the same vendor and that no independent CME source exists on disk. Vendor-specific artefacts therefore cannot be ruled out by a D5 replication.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-9 · The post-hoc M2K window is not a pre-listed exclusion (§5 item 11)

- **Old:** 11. **Survivorship and selection:** every dataset in §2.1 is reported, including failures; no dataset is dropped after results are seen; exclusions are the pre-listed DATA_CATALOG ones (MNQ_SK synthetic window, BTC before 2017, BTC outage windows, interleaved and stale CME bars).
- **New:**
  - The M2K 1m/5m/15m window 2026-03-08 22:00 → 03-13 20:59 UTC (`POST_HOC_EXCLUDED` in `apexdata.py`; 6,891 1m bars) entered the data lab at 2026-12-04T09:43Z. That was after this plan's freeze and after the data had been seen (DATA_CATALOG §5.3, §6 item 12).
  - It is not one of the pre-listed exclusions. M2K results in D7 are reported both with and without it and are labelled post hoc.
  - Any other post-hoc data choice, such as an excluded `1h_vendor` file, is labelled the same way.
- **Reason:** the data lab's R10 review added the window after seeing the data and requires results that depend on it to say so. `clean=True` drops it silently, so without this entry it would pass as a pre-listed exclusion.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-10 · Test 7: which D1 roll days, and their table status (§4.3)

- **Old:** | 7 | Futures rollover | S23, S24, S25, S26; D1 roll days | which roll steps trip GAP (AI-10); pools across the step behave per the lifecycle; no stale target is shown | C4c, C4d, C5, X-GAP, X-BAND | RUN |
- **New:**
  - "D1 roll days" are the confirmed switches in DATA_CATALOG §5.5, at the pinned data-lab commit, that fall inside each D1 file's span.
  - Results are reported separately for two groups:
    - roots with validated tables (ES, NQ, MES, MNQ), where every quarterly switch was checked against a reference or a sibling;
    - YM, RTY, GC and CL, whose tables are incomplete or doubtful: YM's 2026-03-15 size is probably ≈ 80 points too large, GC's 2026-01-20 ≈ 19:59 UTC switch is missing from the table, and CL's 2026-02-01 switch is doubtful.
  - The missing GC switch is listed as a known omission, not added silently.
  - GAP is judged on the raw unadjusted step (abs(O − C[1]) > 4·A[1]), so the ≈ ±0.1% size uncertainty of residual-sized switches does not enter.
  - Panama-adjusted series of the `PANAMA_CAVEATS` roots are not used.
- **Reason:** the data lab's R10 review validated the roll tables only for ES, NQ, MES, MNQ and MYM and found gaps and doubtful entries elsewhere. A missed switch is an untested roll day, and a wrong one tests a non-roll bar.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-11 · RT-1 tests the documented z-hysteresis rule (§3.6)

- **Old:** | RT-1 VOL-X11 | E4 Hys-B vs the deseasonalised z-hysteresis axis (C-01) | run on D1-D3 (persistence and reach-level information) | nothing in v1 unless Hys-B is dominated; documented |
- **New:**
  - RT-1 implements atlas 09 #4 as documented: deseasonalised z of ln L_f/L_s; enter at ±0.43, leave at ±0.30; minimum dwell 3.
  - It does not use R6-T7's tested code, which had no minimum dwell (atlas 09 R10). The no-dwell variant is reported as a sensitivity.
  - ±0.43 are terciles only under normality, and R10 measured skew −0.18 to +0.51 and excess kurtosis +0.24 to +0.80 on 7 series. RT-1 therefore reports each rule's state shares beside persistence and reach-level information.
  - D1 is used as DEV-6 defines it.
  - The v1 consequence is unchanged: nothing changes unless Hys-B is dominated.
- **Reason:** atlas 09's R10 review found that the z-hysteresis code R6 tested differs from the documented rule (no dwell) and that its tercile thresholds rest on an approximate normality. The comparison has to name which rule it tests before any result exists.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-12 · Add RT-11: atlas 11's CME statistics on repaired files (§3.6)

- **Old:** | RT-10 E13 | the 60 red-team tests | §4 (blocking) | — | (last row of §3.6; no RT-11 exists)
- **New:** add the row | RT-11 atlas 11 R10 | atlas 11's CME descriptive statistics (moment table, kurtosis decomposition, Gaussian band coverage, design effects, correlation table) on files repaired with `apex/validation/python/experiments/E1_forecast_paths/e1_r10_clean.py`, beside R5's unrepaired values | run on D1 and D2 (report only, non-blocking; no hypothesis test, so no Holm family) | nothing in v1 (no on-chart constant comes from these tables); MATH A2 and APEX_DATA_LIMITATIONS §5 N19 are updated with the repaired values |
- **Reason:** atlas 11's R10 review found that R5 computed these statistics on unrepaired vendor files, that only GC was recomputed, and that Phase 6 must rerun them on repaired files.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-13 · Verification flags after the E10, E11, E13, E14 and E17 verdicts (header, line 8)

- **Old:** - **Verification flags (ARCH §1.3):** [P-E2] [P-E10] [P-E11] [P-E14] [P-E17] provisional; [NR-E13] not run. Phase 6 does not wait for them, but every test whose consequence depends on one says so (§9).
- **New:** - **Verification flags (ARCH §1.3):** [P-E2] provisional. Cleared after the freeze: E10 and E11 (VC, 2026-12-04); E17 (VC after R10 + R10b, 2026-12-04; resolved 2026-12-05); E14 (VC in PineTS, R10 2026-12-04; TradingView compile, Bar Replay and realtime alerts NOT RUN); E13 (VC on DOL v2, R10 2026-12-04), run on APEX by this plan. Phase 6 does not wait for [P-E2], but every test whose consequence depends on it says so (§9).
- **Reason:** E10 R10 R5, E11 R10 R6, E17 R10 and R10b, E14 R10 and E13 R10 landed after the freeze (2026-12-04T09:18:53Z). Flag resolution only: no test, threshold or pass rule changes in this entry (the E13 and E14 corrections that do change tests are DEV-2, DEV-5 and DEV-23 to DEV-39).
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-14 · Provisional dependencies after the verdicts (§9)

- **Old:**

  ```
  | O7 fill rules used by P6-M1, X-SCEN; I1-I4 as reason codes (test 36); Auto H and the 15m cone cap (tests 50-51) | [P-E17] | rules change in one place (ARCH §19.1); the affected tests are re-run |
  | Marker "Tested" text checked by VP-H3 | [P-E2], [P-E17] | the text and VP-H3's expected strings change |
  | BALANCED abstention at A_c = −1 (tests 22, 38) | [P-E11] | BALANCED = confirmation only; X-CONF and P6-M1 re-run |
  | Volume-trust readouts (tests 1-3) | [P-E10] | wording only; X-VOLINV unaffected (volume has weight 0) |
  | Every Pine mechanic (rings, HTF reads, alerts, polylines) | [P-E14]; TradingView NOT RUN | fixed after the user's compile and Bar Replay |
  | Any "non-repainting" wording | [NR-E13] → this plan's AC-4 and AC-7 | not stated until both pass |
  ```
- **New:**

  ```
  | O7 fill rules used by P6-M1, X-SCEN; I1-I4 as reason codes (test 36); Auto H and the 15m cone cap (tests 50-51) | E17 VC (resolved 2026-12-05) | all stand; the CME 5m-1h cap (ARCH §6.3) is added to test 50 and VP-D4 (DEV-16, DEV-18) |
  | Marker "Tested" text checked by VP-H3 | [P-E2] (E17 resolved 2026-12-05) | the E17 string is fixed in its corrected form (DEV-15); only the E2 string can still change |
  | Every Pine mechanic (rings, HTF reads, alerts, polylines) | E14 VC in PineTS (R10 2026-12-04); TradingView NOT RUN | fixed after the user's compile and Bar Replay |
  | Any "non-repainting" wording | this plan's AC-4 and AC-7 (E13 is VC on DOL v2 only; C7 cannot see commit-vs-reload divergence, so AC-4 includes VP-R5, DEV-30) | not stated until both pass |
  ```
- **Reason:** Flag resolution (E10 R5, E11 R6, E17 R10/R10b, E14 R10, E13 R10). The BALANCED (tests 22, 38) and volume-trust (tests 1-3) rows are withdrawn: E10 and E11 landed on 2026-12-04 as confirmed with corrections; those tests run as written, and no re-run is pending on these flags. The non-repainting row also records E13 R10.3's C7 scope limit, which DEV-30 builds into AC-4.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-15 · VP-H3: the E17 tested-record string in its corrected form (§3.3)

- **Old:** the E2 and E17 sentences carry "provisional" while [P-E2]/[P-E17] are pending; quoted numbers equal the reports
- **New:** the E2 sentence carries "provisional" while [P-E2] is pending; the E17 sentence carries no flag and states the corrected T6 result (no positive net R in any of 32 cells, CI below 0 in 22; on 1h worse than matched random entries at H = 5, 20, 40, 120); no text contains "32 of 32", "32/32" or "all 32"; quoted numbers equal the reports as corrected by their R10 sections
- **Reason:** E17 B1 T6 [R10b]: the net CI excludes 0 in only 22 of 32 cells, and the 1h matched-random CI also excludes 0 at H = 40.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-16 · VP-D4: capped cones reported as their own group (§3.5)

- **Old:** | VP-D4 | "80% of closes H bars ahead fell inside this range" (claim 4) | live self-check coverage ĉ per dataset, H ∈ {20, 60, 120}, tercile, NORMAL vs PROVISIONAL; Wilson on n_eff | W5: ĉ ≥ 0.74 at n_eff ≥ 25, else relabel "≈ x% observed"; PROVISIONAL reported against E1 §11.5's 0.74-0.80 |
- **New:** the same row with these additions: in the third cell, "capped cells (EQIDX/ENERGY 5m-1h at H ≥ 40; 15m-30m at H > 20, ARCH §6.3) reported as their own group, per dataset, beside E17 R10.5's per-dataset TEST values"; in the fourth cell, "W5 applies to capped cells by n_eff, not by status; the CME cap lifts per root and TF only when ĉ is within ±5 pp pooled and ±8 pp per tercile at n_eff ≥ 25 on fresh data; n_eff-provisional cells (not capped ones) are reported against E1 §11.5's 0.74-0.80"
- **Reason:** E17 R10.5/R10b found per-dataset DEV-fitted band coverage failing ±5/±8 pp in 49 of 136 TEST cells (every CME 5m set at H ≥ 40-60; CME 1h), and ARCH §6.3 now caps those cones; the test must measure the cap's lift condition and keep capped cells out of the 0.74-0.80 comparison.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-17 · Test 36: I1-I4 as reason codes after E17's verdict (§4.6)

- **Old:** I1-I4 events are reason codes, not withdrawals [P-E17]
- **New:** I1-I4 events are reason codes, not withdrawals (E17 VC: no withdrawal rule passed the pre-registered test; absence of evidence, I3 leans negative)
- **Reason:** [P-E17] resolved; E17 R10.6 items 11 and 15.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-18 · Test 50: status after the CME cap (§4.7)

- **Old:** NONE/PROVISIONAL/NORMAL per the ARCH §9.2 history table
- **New:** NONE/PROVISIONAL/NORMAL per the ARCH §9.2 history table, after the ARCH §6.3 caps (on an EQIDX/ENERGY 5m-1h dataset at H = 120 the status stays PROVISIONAL with "range provisional beyond 40 bars on CME 5m-1h (E17)" at any n_eff ≥ 10)
- **Reason:** ARCH §6.3 CME cap decision (E17 R10.5, Part D item 5 [R10b]).
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-19 · Test 51: the 1m example after E17's verdict (§4.7)

- **Old:** (e.g. 1m at H ≤ 40 [P-E17])
- **New:** (e.g. 1m at H ≤ 40; E17 VC)
- **Reason:** [P-E17] resolved; the 1m cost rule is unchanged by R10.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-20 · Test 1: the THIN flag after E10's verdict (§4.3)

- **Old:** THIN flag (RVOL ≤ 0.3) is a readout only [P-E10];
- **New:** THIN flag (RVOL ≤ 0.3) is a readout only (E10 VC);
- **Reason:** Flag resolution only; test 1 runs unchanged.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-21 · Test 22: BALANCED abstention after E11's verdict (§4.4)

- **Old:** BALANCED abstains only at A_c = −1 (N17) [P-E11];
- **New:** BALANCED abstains only at A_c = −1 (N17; E11 VC);
- **Reason:** Flag resolution only; test 22 runs unchanged.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-22 · Rule 4: intervals from few blocks are calibrated before a non-protective verdict (§5)

- **Old:**    - bootstrap = stationary block bootstrap, mean block from `optimal_block_length`, ≥ 2,000 reps. E5 R10 found it anti-conservative at n ≈ 500 with strong autocorrelation (coverage 0.92), so every interval uses the **larger** of the bootstrap and the HAC (Newey-West, Andrews lags) standard error, and small-n results are labelled approximate.
- **New:**    - bootstrap = stationary block bootstrap, mean block from `optimal_block_length`, ≥ 2,000 reps. E5 R10 found it anti-conservative at n ≈ 500 with strong autocorrelation (coverage 0.92), so every interval uses the **larger** of the bootstrap and the HAC (Newey-West, Andrews lags) standard error, and small-n results are labelled approximate. E9 R10 found a block bootstrap on 9-55 blocks rejecting 7-18% of true-null tests at nominal 5% (true SD 5-26% above the median bootstrap SE; HAC did not fix it, median ratio 1.04). So any interval resting on fewer than 30 blocks or clusters is labelled approximate, and it supports a non-protective verdict (BEATS, NO MATERIAL EDGE, a VP-D flag cleared, an RT pass) only after its standard error is calibrated by a null simulation or placebo of the same shape (same n, block count and autocorrelation). Protective decisions (the P6-M1 KILL rule, harm flags) are unchanged: an anti-conservative interval makes them fire more often, not less.
- **Reason:** E9 R10.6 general lesson: an IC CI from a block bootstrap with fewer than about 30 blocks should be calibrated by simulation or placebo before it is called significant. The plan's 'larger of bootstrap and HAC' rule does not cover it (HAC median ratio 1.04), and rule 8 allows verdicts from 20 blocks. Tightens the plan; weakens nothing.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-23 · Test 24 uses a scenario with a planted level (§4.5)

- **Old:** | 24 | Repeated pool interaction | S43 | touches are attributes; the first trade-through ends the pool's life; the dead-keys ring stops re-entry | X-EVT, X-LIFE | RUN |
- **New:** | 24 | Repeated pool interaction | S43b (generator 1.2.0: a pool planted at L before the first wick, later wicks above it, asserted in the generator; S01-S50 stay byte-identical and VP-0d is re-run for the new generator hash), S06, S11; S43 for SUT-P/SUT-R parity only | touches are attributes; the first trade-through ends the pool's life; the dead-keys ring stops re-entry | X-EVT, X-LIFE | RUN (PARTIAL until generator 1.2.0 exists: S06, S11 and code reading) |
- **Reason:** E13 R10.2: S43 has no level at 20,000.00 (the highest high before bar 45 is 19,985.75, and the other 11 wicks are lower or equal highs), so it does not exercise repeated sweeps of one level. The pinned data cannot change.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-24 · Test 25: S43b and S48b replace the level-less sweeps (§4.5)

- **Old:** | 25 | Sweep | S43, S48 | one event per pool; the confirmed sweep alert only at the close; the provisional tag only live | X-EVT, C7b, X-ALERT (V-ALERTS) | RUN |
- **New:** | 25 | Sweep | S43b, S48b (generator 1.2.0; S48b = S43b truncated at a wick bar whose ticks cross the planted level), S06, S11; S43/S48 for parity only | one event per pool; the confirmed sweep alert only at the close; the provisional tag only live | X-EVT, C7b, X-ALERT (V-ALERTS) | RUN (PARTIAL until generator 1.2.0 exists: S06, S11 and code reading) |
- **Reason:** E13 R10.2: S48 is S43 truncated at bar 770, and its 'swept level' is not a level. FM3's '1 of 12 constructed sweeps alerted' is withdrawn.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-25 · Test 27: S43b and S06 (§4.5)

- **Old:** | 27 | Acceptance beyond pool | S43 | 7b → 10 after 3 closes; 10 → 9 (FB) on a close back within M = 11 bars, else 12 Consumed | X-LIFE, C4c | RUN |
- **New:** | 27 | Acceptance beyond pool | S43b (generator 1.2.0), S06 (close-through at 600); S43 for parity only | 7b → 10 after 3 closes; 10 → 9 (FB) on a close back within M = 11 bars, else 12 Consumed | X-LIFE, C4c | RUN (PARTIAL until generator 1.2.0 exists) |
- **Reason:** E13 R10.2 lists ∞#27 among the tests whose S43 coverage is weak.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-26 · Test 40: the threshold boundary on S48b (§4.6)

- **Old:** | 40 | Threshold boundary | S48 (closes ±1-3 ticks around 20,000.00) + constructed SUT-R/SUT-P unit cases |
- **New:** | 40 | Threshold boundary | S48b (generator 1.2.0: closes ±1-3 ticks around the planted level L) + constructed SUT-R/SUT-P unit cases; S48 is not used for the level clauses (20,000.00 is not a level in S43/S48; the active target sat 81 points away) |
- **Reason:** E13 R10.2: S48's tick closes cross 20,000.00, which is not a level, so the 'equality is not a trade-through' clause cannot be exercised there.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-27 · Test 41: S43b; S43 for parity only (§4.6)

- **Old:** | 41 | Duplicate signal | S43, S42, S44 |
- **New:** | 41 | Duplicate signal | S43b (generator 1.2.0), S42, S44, S06, S11; S43 for parity only |
- **Reason:** E13 R10.2 lists ∞#41 among the tests whose S43 coverage is weak.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-28 · Test 56: realtime updates beyond S48 (§4.8)

- **Old:** | 56 | Realtime updates | S47, S48; OT T7 | confirmed values after replay equal history; confirmed-only events never on an unconfirmed tick | C7, VP-R4 | APPROX: true realtime ticks NOT RUN |
- **New:** | 56 | Realtime updates | S47, S48 (S48b once generator 1.2.0 exists; S48's ticks cross no level); OT T7 | confirmed values after replay equal history; confirmed-only events never on an unconfirmed tick | C7, VP-R4, VP-R5 (commit-vs-reload constructs, which C7 cannot see) | APPROX: true realtime ticks NOT RUN |
- **Reason:** E13 R10.2 (S48) and R10.3 (C7 scope). R10.6: C7 PASS was weak evidence for v2 because the intrabar sweep alert never fired.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-29 · VP-R4: what C7 can and cannot see (§3.2)

- **Old:** | VP-R4 | live approximation (OT T7) and C7 | `--mode live --live-bars 24 --ticks 3`, plus real sub-bars `--ticks-from ES_5@5` on ES 1h; stress C7 on S47, S48 | 0 confirmed mismatches; 0 confirmed-only events or `freq_once_per_bar_close` alerts on unconfirmed ticks; non-zero churn only on `…Live` plots; reported "approximated (offline)" |
- **New:** | VP-R4 | live approximation (OT T7) and C7 | `--mode live --live-bars 24 --ticks 3`, plus real sub-bars `--ticks-from ES_5@5` on ES 1h; stress C7 on S47, S48 (S48b once generator 1.2.0 exists) | 0 confirmed mismatches; 0 confirmed-only events or `freq_once_per_bar_close` alerts on unconfirmed ticks; non-zero churn only on `…Live` plots; reported "approximated (offline)" with its scope stated: the replay recomputes each bar as historical, so it cannot see commit-vs-reload divergence (developing HTF values, `barstate.isrealtime`/`ishistory`, `timenow`, `varip`); those rest on VP-R5 and the user's Bar Replay |
- **Reason:** E13 R10.3: a planted developing HTF value declared as a signal gave 0 C7 mismatches, and the §2.3 'rollback model' claim was narrowed.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-30 · AC-4 includes the static check (§6.1)

- **Old:** | AC-4 | no repaint: T3 12/12, T4 and C6 identical, T6 0 mismatches, T7/C7 0 confirmed mismatches, placement exact | VP-0c, VP-R1, VP-R2, VP-R4, VP-R6, VP-R7 | yes | fix; no "no repaint" wording until it passes |
- **New:** | AC-4 | no repaint: T3 12/12, T4 and C6 identical, T6 0 mismatches, T7/C7 0 confirmed mismatches, static commit-vs-reload lints clean, placement exact | VP-0c, VP-R1, VP-R2, VP-R4, VP-R5, VP-R6, VP-R7 | yes | fix; no "no repaint" wording until it passes |
- **Reason:** The 'no repaint' gate relied on C7 for live behaviour. E13 R10.3 shows that C7 cannot see commit-vs-reload divergence, so the static check must be part of the gate that unlocks the wording.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-31 · The unlocked "confirmed values" wording stays within the offline tests (§6.2)

- **Old:** | "Confirmed values do not change on later bars (tested offline: prefix, reload, start-point, live approximation)" | AC-4, AC-5, AC-7 tests 55-60 proxies |
- **New:** | "Confirmed values do not change on later bars (tested offline: prefix, reload, start-point, live approximation, static lints; the live approximation cannot see commit-vs-reload differences)" | AC-4, AC-5, AC-7 tests 55-60 proxies |
- **Reason:** Keeps the unlocked wording within what the offline tests show (E13 R10.3).
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-32 · X-SCALE: the exact trio separates rounding from scale defects (§4.2)

- **Old:** | X-SCALE | V-COST trio: target identity agrees on ≥ 99% of bars, abs(DS difference) ≤ 1 on ≥ 99% of bars, marker Jaccard ≥ 0.95 (in addition to E13's C8) |
- **New:** | X-SCALE | V-COST trio: target identity agrees on ≥ 99% of bars, abs(DS difference) ≤ 1 on ≥ 99% of bars, marker Jaccard ≥ 0.95 (in addition to E13's C8); plus the exact integer-tick trio (`r10_e13_checks.py --write-exact-trio`): target identity, DS and markers identical, side agreement and marker Jaccard 1.0, every difference listed and classified |
- **Reason:** E13 R10.4: C8's shortfall from 1.0 is tick-grid rounding of the pinned trio. The exact trio gives Jaccard 1.0 and side agreement 1.0 on v2, so it separates rounding from real scale defects.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-33 · Item 12: APEX results are added beside, not over, the E13 records (§5)

- **Old:** 12. **Negative results are reported** in full (prohibition 11); the E13 report's `RESULTS_PLACEHOLDER` is replaced by the APEX results beside the v2 baseline.
- **New:** 12. **Negative results are reported** in full (prohibition 11); the APEX results are added to the E13 report as a new section beside its R10-verified v2 baseline (the report no longer has a `RESULTS_PLACEHOLDER`; its results and R10 sections are not edited).
- **Reason:** The placeholder was replaced by the v2 results and an R10 section (E13 report, 2026-12-04). Overwriting them would destroy verified records.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-34 · Deliverables: a new APEX vs v2 section in the E13 report (§7)

- **Old:** | `apex/research/experiments/E13_stress_suite.md` | placeholder replaced by APEX vs v2 results |
- **New:** | `apex/research/experiments/E13_stress_suite.md` | a new APEX vs v2 results section (the v2 results and R10 sections stay as written) |
- **Reason:** Same reason as the item-12 entry.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-35 · VP-0a records the harness file hashes (§3.0)

- **Old:** | VP-0a | prereg hash written; script, data and code SHA-256 recorded; PineTS version recorded | file present |
- **New:** | VP-0a | prereg hash written; script, data and code SHA-256 recorded, including the harness files `run_pinets.mjs`, `repaint_test.mjs`, `validate.cjs` and `run_stress.mjs` with their commit; PineTS version recorded; any later T4-T7 or C6/C7 run on a different harness hash repeats VP-0c/VP-0d first | file present |
- **Reason:** E13 R10.1/R10.6: `run_pinets.mjs` was d7528a16 at the E13 run and 90eb105c at HEAD, and another session was editing it. R10 says 'Phase 6 should pin the harness commit it runs with.' E14 R10 also notes harness changes during its run.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-36 · VP-0d adds the R10 Pine positive controls (§3.0)

- **Old:** | VP-0d | stress self-test `selftest.py` | all 13 planted defects detected; the clean model passes C1, C2, C4-C8 |
- **New:** | VP-0d | stress self-test `selftest.py`, plus the R10 Pine positive controls (`run_stress.mjs --script controls/r10_planted_controls.pine --contract contracts/r10_planted.json --only S01,S41,S47`, then `check_stress.py` with the same contract) | all 13 planted defects detected; the clean model passes C1, C2, C4-C8; the Pine controls reproduce E13 R10.3: `leakD` caught by C6 and C7, `cleanD` clean, `lastDep` and `rtCount` by C6, `evUnconf` by C7b; `devD` (contract `r10_planted_devsig.json`) is expected NOT to be caught by C7 and is recorded as C7's scope limit |
- **Reason:** E13 R10.3: `selftest.py` plants defects only in Python result files. The new Pine controls check that PineTS itself exposes real repaint patterns, and R10 asks Phase 6 to re-run them with the pinned harness.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-37 · Residual class (c) names the OT §5 register through R-13 (§1.2)

- **Old:** (c) a PineTS divergence from the OT §5 register (R-1…R-12)
- **New:** (c) a PineTS divergence from the OT §5 register (R-1…R-13; R-13 (a)-(c) are the time functions on another timeframe that E14 first proposed as R-11…R-13)
- **Reason:** The register now has R-13 (E14 R10 item 4; OT §5 L483); without it, a residual from R-13 could not be classified.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-38 · Failure protocol step 3 names the register through R-13 (§4.9)

- **Old:** PineTS divergence (R-1…R-12, named)
- **New:** PineTS divergence (R-1…R-13, named)
- **Reason:** Same reason as the §2 entry.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-39 · RT-9 cites the register IDs as renumbered (§3.6)

- **Old:** | RT-9 V-F11b | fresh HTF read on the closing bar (row 5; AI-2 of the migration) | NOT RUN offline (OT R-11/R-12); user Bar Replay | OPTIONAL-OFF display |
- **New:** | RT-9 V-F11b | fresh HTF read on the closing bar (row 5; AI-2 of the migration) | NOT RUN offline (OT §5 R-13 (a)/(b), first proposed in E14 as R-11/R-12); user Bar Replay | OPTIONAL-OFF display |
- **Reason:** Register ID collision (E14 R10 item 4): the frozen row cites R-11/R-12, the IDs E14 first proposed; OT §5 lists these time functions as R-13 (a)/(b).
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-40 · V-EVENTS includes a malformed line and an unknown tier (§4.1)

- **Old:** V-EVENTS (a constructed event list on S27).
- **New:** V-EVENTS (a constructed event list on S27, including one malformed line and one line with an unknown tier letter, which must be rejected and counted, never given a default tier; E12 R10.4).
- **Reason:** E12 R10.4: an unknown tier letter was silently read as tier A, and malformed lines were skipped silently. The plan's event variant tests neither case.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-41 · Test 9: the halt at the decision bar's close (§4.3)

- **Old:** | 9 | Overnight session | S27, S28, S29 | CME trading day 17:00 CT; daily halt is a scheduled break inside CRR′; sessions final at the containing bar | C1, C2, X-DST (S27 session flags), VP-D7 | RUN |
- **New:** | 9 | Overnight session | S27, S28, S29 | CME trading day 17:00 CT; daily halt is a scheduled break inside CRR′, including for the bar that closes exactly at the halt start (that day's halt with k = 0, never the next day's; E12 R10.4c); sessions final at the containing bar | C1, C2, X-DST (S27 session flags), VP-D7 | RUN |
- **Reason:** E12 R10.4c: in E12's sketch the bar closing at 17:00 ET took the next day's halt (60 of 720 NQ 5m bars unflagged).
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-42 · Test 12: asset-class and template fixtures (§4.3)

- **Old:** | 12 | Different asset class | S28 GC, S29 CL, S37 FX, S38 BTC; D4, D6, D7 | asset class 𝒞 from `syminfo`;
- **New:** | 12 | Different asset class | S28 GC, S29 CL, S37 FX, S38 BTC; D4, D6, D7; plus E12's symbol-info fixtures `r10c_sym_stock_cl.json` (a stock whose root is CL) and `r10c_sym_eurex.json` (a EUREX futures symbol) | asset class 𝒞 from `syminfo` (root sets only for `syminfo.type == "futures"`: the CL stock is OTHER with INCOMPLETE costs; the EUREX symbol gets no CME template, so no halt, no thin multiplier and gap risk INCOMPLETE; E12 R10 pass 2);
- **Reason:** E12 R10 pass 2 found both defects in PineTS on E12's sketch with these fixtures. Test 12 is where APEX's asset-class and template rules are checked.
- **Time:** 2026-12-05T07:57Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX), and the Phase 5 build gates S0-S3 (static lints, PineTS parity against Python reference twins, behavioural fixtures), which compute none of this plan's statistics.

### DEV-43 · Test 6: a level jumped over leaves the target set on the gap bar (§4.3)

- **Old:** | 6 | Large gap | S05; D1 weekend gaps | GAP flagged when abs(O − C[1]) > 4·A[1]; a gap-through is "no sweep evidence"; levels jumped over are terminal next bar; horizons containing the gap show N3 | C3b, C4b, C4c, X-GAP, X-EVT | RUN |
- **New:** | 6 | Large gap | S05; D1 weekend gaps | GAP flagged when abs(O − C[1]) > 4·A[1]; a gap-through is "no sweep evidence"; a level the open jumps over leaves the target set **on the gap bar**: state 8 if that bar closes back at or through P, else 7b with the GAP flag; it becomes terminal later, by L8-L11 (ARCH §20.2 R-9); horizons containing the gap show N3 | C3b, C4b, C4c, X-GAP, X-EVT | RUN |
- **Reason:** ARCH §20.2 R-9. The trade-through happens on the gap bar and the engine records it at that bar's close (ARCH §6.2, DOL §5.3). State 7b is not terminal, so "terminal next bar" contradicted the lifecycle the test checks.
- **Time:** 2026-12-06T16:08Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX); the Phase 5 build gates S0-S5 (static lints, PineTS parity against Python reference twins, behavioural fixtures); the Phase 5 module reference twins in `apex/APEX_TESTS/phase5/ref/` run on D1-D4 files; and the SUT-R scaffold smoke run of `apex/APEX_TESTS/phase6/ref/`. None of these computes this plan's statistics.

### DEV-44 · X-MERGE checks the merge rule at creation (§4.2)

- **Old:** | X-MERGE | no duplicate keys; no same-side pair within 0.10·A; on S42 exactly one live BSL pool at 101.00 and one SSL pool at 100.00 while untraded |
- **New:** | X-MERGE | no duplicate live keys (always a violation); on each creation bar, no new point candidate within 0.10·A_t of a live candidate of its merge class; pairs that fall within 0.10·A later (A grew, or an outward merge moved a price) are counted and reported, not violations (ARCH §20.2 R-8; ARCH §6.2 invariant 2); on S42 exactly one live BSL pool at 101.00 and one SSL pool at 100.00 while untraded |
- **Reason:** ARCH §20.2 R-8. DOL §5.5 and E6 D.1 define merging at creation only. An every-bar reading flags pairs that the design never merges, so it would fail a correct engine.
- **Time:** 2026-12-06T16:08Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX); the Phase 5 build gates S0-S5 (static lints, PineTS parity against Python reference twins, behavioural fixtures); the Phase 5 module reference twins in `apex/APEX_TESTS/phase5/ref/` run on D1-D4 files; and the SUT-R scaffold smoke run of `apex/APEX_TESTS/phase6/ref/`. None of these computes this plan's statistics. Disclosed: the SUT-R scaffold smoke on NQ 1h found same-side pairs within 0.10·A on 361 of 1,987 bars, which its README attributes to A growing after creation. That count motivated the question; it is a smoke run of the reference, not this plan's X-MERGE run.

### DEV-45 · Test 11: the previous-day level after a CME holiday (§4.3)

- **Old:** | 11 | Exchange holiday | S13 | short and missing sessions: HOLE flag inside a session; no partial day shown as a complete PD; sessions flagged APPROX | C1, C2a, X-GAP (HOLE) | RUN |
- **New:** | 11 | Exchange holiday | S13 | short and missing sessions: HOLE flag inside a session; no partial day shown as a complete PD; sessions flagged APPROX; PD/PDH/PDL follow the exchange's D bar (R4). Offline parity of PDH/PDL on the trade date after a CME holiday is **NOT RUN**: the harness gives the holiday session its own D bar, while the exchange folds it into the next business day (H-S4-2; ARCH §20.2 R-55). It is listed as NOT RUN and never counted as passed | C1, C2a, X-GAP (HOLE) | RUN (post-holiday PDH/PDL parity NOT RUN) |
- **Reason:** ARCH §20.2 R-55. The harness cannot reproduce the exchange's trade-date fold, so a PASS on those dates would compare the harness with itself. A stated gap is more honest than a false PASS.
- **Time:** 2026-12-06T16:08Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX); the Phase 5 build gates S0-S5 (static lints, PineTS parity against Python reference twins, behavioural fixtures); the Phase 5 module reference twins in `apex/APEX_TESTS/phase5/ref/` run on D1-D4 files; and the SUT-R scaffold smoke run of `apex/APEX_TESTS/phase6/ref/`. None of these computes this plan's statistics. Disclosed: H-S4-2 was recorded during the S4 build (STEP_LOG) as a property of the harness's session aggregation; no APEX statistic was computed.

### DEV-46 · The probe exports the `key0` triple, not a hash (§1.3)

- **Old:** per side the target top, bottom and `key0` hash;
- **New:** per side the target top, bottom and `key0` as its three fields (keyTk, kind, formT; there is no hash, ARCH §20.2 R-50; this adds up to four single plots to the count above, and kind can share a bitmask plot);
- **Reason:** ARCH §20.2 R-50. A hash could collide, and the triple is exact. The built S3 constants and the creation key (kind, keyTk, formT) govern, and SUT-R exports the same triple.
- **Time:** 2026-12-06T16:08Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX); the Phase 5 build gates S0-S5 (static lints, PineTS parity against Python reference twins, behavioural fixtures); the Phase 5 module reference twins in `apex/APEX_TESTS/phase5/ref/` run on D1-D4 files; and the SUT-R scaffold smoke run of `apex/APEX_TESTS/phase6/ref/`. None of these computes this plan's statistics.

### DEV-47 · T5 history-dependent displays include the volatility state (§1.3)

- **Old:** **History-dependent displays** for T5 (declared in advance): Draw Score (500-bar ring), K4 gate and Reach (W_cal window), Range q10/q90 (cone rings, W_g = 33·H per tercile), Range coverage (25·H/S origins), the marker/placebo records (300-record rings), and anything gated by them (marker events, through the cone-status check).
- **New:** **History-dependent displays** for T5 (declared in advance): Draw Score (500-bar ring), K4 gate and Reach (W_cal window), Range q10/q90 (cone rings, W_g = 33·H per tercile), Range coverage (25·H/S origins), the marker/placebo records (300-record rings), Vol percentile and the probe's Hys-B state (the warm-up latch, the 20-session slot rings and the Hys-B memory; ARCH §20.2 R-31), and anything gated by them (marker events, through the cone-status check and the EXPANDED/WARMUP block). These are gated on tail agreement (≥ 98% of the last 1,000 bars), with `bars_to_converge` and the episodes reported.
- **Reason:** ARCH §20.2 R-31. The volatility state carries a latch, slot rings and hysteresis memory by design (ARCH §6.3, MATH F-17), so a later start converges later than 2·H. The other T5 outputs are unchanged, and the P6-S1 pass list (§3.4, DEV-3) is not changed by this entry.
- **Time:** 2026-12-06T16:08Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX); the Phase 5 build gates S0-S5 (static lints, PineTS parity against Python reference twins, behavioural fixtures); the Phase 5 module reference twins in `apex/APEX_TESTS/phase5/ref/` run on D1-D4 files; and the SUT-R scaffold smoke run of `apex/APEX_TESTS/phase6/ref/`. None of these computes this plan's statistics. Disclosed: the S9 reference twin (`ref_s9_vol`) measured `bars_to_converge` for `vState` of 840 and 696 bars on NQ 1h and 5,501 and 5,989 bars on ES 5m (skips 250 and 1,000), against 2·H = 120. That measurement prompted the ruling.

### DEV-48 · P6-S1: "K4 gate on" identity needs two calibration windows (§3.4, as amended by DEV-3)

- **Old:**   - Draw Score and "K4 gate on" are identical on the last 1,000 bars (W9).
- **New:**
  - Draw Score is identical on the last 1,000 bars (W9).
  - "K4 gate on" is identical on the last 1,000 bars where both runs hold ≥ 2·W_cal + H + 513 bars before that window (ARCH §20.2 R-39). On a dataset that does not meet this, the "K4 gate on" identity is **NOT RUN**: the share of agreeing bars and the last differing bar are reported, and it is never counted as passed.
  - The same rule binds VP-R3 (= P6-S1) and AC-5.
- **Reason:** ARCH §20.2 R-39. S, V and the logit bins sum the p_disp frozen at issue, so they converge about W_cal bars after p_disp, which itself is identical once both runs hold ≥ W_cal + H + 513 bars (plus at most one block). §1.3 already declared the K4 gate history-dependent, so the old clause contradicted the plan's own declaration. The new clause keeps the strict identity where it is reachable and reports it honestly where it is not.
- **Time:** 2026-12-06T16:08Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output. Seen so far: the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX); the Phase 5 build gates S0-S5 (static lints, PineTS parity against Python reference twins, behavioural fixtures); the Phase 5 module reference twins in `apex/APEX_TESTS/phase5/ref/` run on D1-D4 files; and the SUT-R scaffold smoke run of `apex/APEX_TESTS/phase6/ref/`. None of these computes this plan's statistics. Disclosed: the S12 reference twin (`ref_s12_calib`, a surrogate run on NQL 1h at H = 20, skips 250 and 1,000) showed `k4On` differing on 276 bars, the last at bar 15,728 of 16,488, between start offsets. That measurement prompted the ruling.

### DEV-49 · P6-S1: the 2·H rule for marker event, state, stop and CRR′ applies to unattributed disagreements (§3.4 as amended by DEV-3; §1.3 as amended by DEV-47)

- **Old:**   - **Pass:** state, marker event, targets, stop and CRR′ agree on ≥ 98% of the last 1,000 bars, and disagreements vanish within 2·H bars. "Vanish" is read strictly, as OT T5 pre-registers: for each listed output, the last disagreeing bar + 1 − the larger start offset (the harness's `bars_to_converge`) is ≤ 2·H. SUT-R applies the same rule after its largest start offset.
- **New:**
  - **Pass:** state, marker event, targets, stop and CRR′ agree on ≥ 98% of the last 1,000 bars. For targets, disagreements vanish within 2·H bars: the last disagreeing bar + 1 − the larger start offset (the harness's `bars_to_converge`) is ≤ 2·H. For marker event, state, stop and CRR′, the same strict rule applies to the **unattributed** disagreements: their `bars_to_converge` is ≤ 2·H. SUT-R applies the same rule after its largest start offset.
  - **Attribution** (computed from the two runs' exported plots and probe values, before any verdict is read):
    - A marker-event disagreement at emission bar e has a qualifying bar q (q = e in FAST, q = e − 1 in BALANCED). It is attributed when, on q or on e, the run without that marker shows reason code (plot 17) N0, N5, N7, N8, N15, N16 or N19.
    - It is also attributed when the two runs differ, on q or on e, in the V check's history-dependent parts, read from the probe: the Hys-B state (in or out of {EXPANDED, WARMUP}), or the cone status (allowed or not by "Range needed").
    - A state disagreement on bar t is attributed when a marker-event disagreement lies in [t − H − 1, t].
    - A stop or CRR′ disagreement on bar t is attributed when either run is LIVE on t and a marker-event disagreement lies in [t − H − 1, t].
    - For these windows, every bar before the later run's first bar counts as a marker-event disagreement.
    - N18 never attributes.
  - Attributed disagreements are reported beside the verdict (count, their `bars_to_converge`, episodes) and do not decide it.
  - The same rule binds VP-R3 (= P6-S1) and AC-5.
- **Reason:** ARCH §20.2 R-65.
  - §1.3 already declared the marker events history-dependent "through the cone-status check", and DEV-47 added the EXPANDED/WARMUP block. Both still left the P6-S1 pass list unchanged, so the frozen strict rule failed markers by design. The S9 reference measured `vState` converging after 696-5,989 bars, against 2·H = 120.
  - The later run's own 513-bar warm-up (N0) also exceeds 2·H, so the frozen rule could not pass on any dataset.
  - Each code in the list reads something with memory, so a later start can change it for longer than 2·H by design:
    - N0: the warm-up latch;
    - N5: Hys-B;
    - N7: the cone n_eff;
    - N8: the cone-ring median EM_H;
    - N15: the 200-key marked set;
    - N16: the cooldown;
    - N19: the live scenario.
  - State, stop and CRR′ follow the live scenario, which lasts at most H bars after its emission (ARCH §20.2 R-44, R-49).
  - Plain tail gating of these four outputs would also pass a real defect. Keeping the strict rule for every disagreement not traced to a history-dependent check is the conservative reading.
  - N18 is excluded because a pending confirmation can mask a cost or target difference on the qualifying bar.
  - **Targets are not changed.** The plan does not declare them history-dependent, so their strict rule stands.
- **Time:** 2026-12-10T13:52Z.
- **Results seen:** no. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output, and no SUT has computed a start-point comparison of the marker event, state, stop or CRR′ plots.
  - Seen so far:
    - the 2026-12-04 VP-0c/VP-0d harness controls and the VP-0b data-touch audit (they test the harness and the data, not APEX);
    - the Phase 5 build gates S0-S6 (static lints, PineTS parity against Python reference twins, behavioural fixtures; S7 in progress);
    - the Phase 5 module reference twins in `apex/APEX_TESTS/phase5/ref/` run on D1-D4 files;
    - the SUT-R scaffold, its module verifications and their smoke runs in `apex/APEX_TESTS/phase6/ref/`.
  - None of these computes this plan's statistics.
  - Disclosed:
    - the S9 `vState` convergence already disclosed in DEV-47;
    - the ref_s10 surrogate (rolling extremes over up to 270 bars) converged its target sequence within 265 bars of the later start on NQ 1h, more than 2·H = 120 at H = 60 (ref_s10 D9). Whether APEX's pool memory does the same is unknown until S14, and this entry does not change the targets rule because of it.

### DEV-50 · P6-S1: the 2·H rule for the targets applies to disagreements not attributed by a recorded cause; the seed-law class for ATR-unit plots; a prime skip (§3.4 as amended by DEV-3 and DEV-49; §1.3)

- **Old:**
  - §3.4 P6-S1 procedure (frozen): "`repaint_test.mjs --mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within 2H` with ≥ W_cal + H + 513 bars after the larger skip (10,573 at H = 60, so ≥ 11,573 bars loaded with the 1,000-bar skip). … SUT-R repeats it on full histories with start offsets 0 / 5,000 / 20,000 bars."
  - DEV-49, New, pass rule: "For targets, disagreements vanish within 2·H bars: the last disagreeing bar + 1 − the larger start offset (the harness's `bars_to_converge`) is ≤ 2·H."
  - DEV-49, Reason: "**Targets are not changed.** The plan does not declare them history-dependent, so their strict rule stands."
- **New:**
  - **Procedure:** `repaint_test.mjs --mode start --skips 250,1000,1009 --tail 1000 --min-agree 0.98 --converge-within 2H`, with ≥ W_cal + H + 513 bars after the larger skip (≥ 11,582 bars loaded at H = 60). The test-time probe of §1.3 is appended, and the evaluator below reads it. SUT-R uses start offsets 0 / 5,000 / 20,000 and the prime 5,003. Skip 1,009 is prime, so it breaks the `bar_index` mod k alignment that 250 and 1,000 share (both are multiples of 5).
  - **Pass for targets** ("Target ▲/▼ price [L1]"; in Phase 5 "DOL Price" and "Swept DOL Price"):
    - ≥ 98% agreement on the last 1,000 bars, counting all disagreements;
    - the unattributed disagreements have `bars_to_converge` ≤ 2·H;
    - attributed disagreements other than W are ≤ 2% of the compared bars (later-run bars j ≥ 13), per target plot and run pair, on the full files.
  - **Attribution** is computed from the two runs' exported plots, the probe and raw OHLC, before any verdict is read. T0 is the later run's first bar. The selection inputs of a run on a bar are:
    - its displayed target;
    - its nearest in-band live candidate;
    - its 2-bar challenger.
    The window start wS of an object is the open time of the first chart bar its detection reads: formT − 5 bars for a chart swing; formT − 1 bar for a chart FVG; the object's `wT0` for range edges and for registry, session, prior-period, STF and HTF levels. A disagreement on later bar j is attributed only by one of these causes:
    - **W:** j < 13 (the later run's ATR14 is na).
    - **P:** a selection input of either run, on j or j − 1, with wS < T0 that meets both conditions:
      - (i) it is absent from the other run's near-set export, or present there in another state or at another price. A chart-sourced object with wS < T0 in the later run is a defect, never P;
      - (ii) it is live by the holding run's own bars: no trade-through of a point level, and no delivery at CE of a zone, between its arrival (or that run's first bar, if later) and j.
    - **U:** a recorded threshold decision on one object at one bar. Both runs evaluated it on the same raw quantity, and the outcomes differ only because the seeded units differ.
      - Admitted decisions: ejection, abs(P − C) > 15·atrE, and re-entry, ≤ 10·atrE, on a bar where both runs ran re-entry. Other unit decisions count only once they are recorded the same way.
      - The evaluator recomputes ATR14, ATR200 and atrE of each run from OHLC, starting at that run's first bar. The engine's exported unit must equal the recomputed one (1e-9 relative).
      - The object is then a cause on every later bar where it is a selection input of either run, for as long as the run that kept it holds it.
    - **S:** a disagreement ≤ 2 bars after an attributed bar of the same episode.
    - "Swept DOL Price" on j is attributed if and only if "DOL Price" on j − 1 is.
  - **Markers:** a marker-event disagreement (DEV-49) is also attributed when, on q or e, the target of its side disagrees and that disagreement is attributed by P, U or S.
  - **Fail-closed:** an unrecorded decision or a near-set overflow leaves the disagreement unattributed. A blanket window after T0, a tenure clause, eviction, trim or merge chains, and the episode reading are not causes.
  - **Planted controls:** before the result is read, each of PC-1, PC-3, PC-5, PC-HD5, PC-HD7 and PC-HD8 (BUILD_PLAN S9) must FAIL, and the unmodified script must PASS, on the same files. A control that never reaches a selection input is made live, or it blocks as NOT EXERCISED. A control that passes blocks the verdict.
  - **Lint L-BIX** (blocking): no `bar_index` modulus or absolute `bar_index` test in the engine, apart from the listed exceptions.
  - **Seed-law class** for float plots X = N/U ("Dist ▲/▼ ATR [L2]"; in Phase 5 "DOL Dist ATR [L2]"), where N is a price distance and U is ATR14, ATR200 or atrE. A disagreement on j is attributed if and only if all four hold:
    - the target agrees on j; otherwise X takes the target's verdict;
    - X_F·U_F = X_L·U_L within 1e-9 relative, with U recomputed from OHLC and equal to the exported unit;
    - Δ_j = U_L,j − U_F,j satisfies Δ_j = α·Δ_{j−1} within 1e-9·U_F,j (α = 13/14 for ATR14 from later bar 14; α = 0.995 for ATR200 from bar 200);
    - j < n\*, the first later bar with abs(Δ_j) ≤ 1e-9·U_F,j. From n\* on, X is strict.
    The ceiling is n\* ≤ 324 for ATR14 and ≤ 4,793 for ATR200; a larger n\* is unattributed. The tail gate and the 2·H rule on unattributed bars apply.
  - **Reporting:** attributed disagreements are reported beside the verdict (count by cause, their `bars_to_converge`, episodes, the cap share, n\*).
  - The same rule binds VP-R3 (= P6-S1), AC-5 and the BUILD_PLAN milestone gate after S9, S14 and S20.
- **Reason:** ARCH §20.2 R-67, R-68 (and R-69 for the user disclosure).
  - **The targets are history-dependent by specification.** DOL §3.4 keeps an untraded level with no age cap, and §5.1 has no expiry, so a level formed before a later start can stay the full run's target for thousands of bars. R-53's ATR14 fallback before bar 199 makes a later run eject at 15·A a zone that the full run keeps (max(A, ATR200) ≥ A). This is a start dependence by arithmetic. "Park instead of eject" only reverses its direction, so it was rejected.
  - The frozen strict rule therefore fails by design on ES 5m. DEV-49's premise, that the plan does not declare targets history-dependent, is wrong for the DOL specification the plan tests.
  - A plain tail gate, the episode reading, or an age cap would each pass a real defect, or delete session and prior-period levels. The rule above is the narrowest found under which every planted control fails.
  - **This entry relaxes the rule for targets after a result was seen.** It is therefore tied to recorded causes, a cap, a prime skip, a lint and controls that must fail.
  - It also tightens two points: the third skip, and a gated (not "reported") class for the distance plot.
- **Time:** 2026-12-11T05:05Z.
- **Results seen:** yes — the S9 milestone runs on ES 5m / NQ 1h.
  - The S9 milestone (STEP_LOG S9):
    - ES 5m (16,786 bars): "DOL Price" `bars_to_converge` 188 at skip 250 and 2,289 at skip 1,000; "Swept DOL Price" 2,290; "DOL Dist ATR [L2]" 287 and 2,289; tail agreement 100%;
    - NQ 1h: targets pass (52, 52/53); "DOL Dist ATR [L2]" 282 and 273;
    - S8's milestone failed the same way.
  - Analyst A's runs (`apex/APEX_TESTS/phase5/t5_analysis/attribution.md`): ES 5m, NQ 1h, GC 5m and BTC 1h (last 10,000 bars); skips 250 and 1,000; with a probe.
  - Analyst B's runs (`adversarial.md`): ES 5m, first 3,400 bars; PC-1 and PC-5.
  - The lead's scratch runs (`apex/APEX_TESTS/phase5/t5_analysis/lead/`), evaluated under A's rule and under this rule: ES 5m, first 3,400 bars; skips 250, 1,000 and 1,009; the unmodified S9 and the controls PC-1, PC-3, PC-5, PC-HD5 and PC-HD8.
    - Under this rule, every control fails at one skip or more, and the unmodified copy passes at all three skips. At skip 250 that pass needs one U straddle (bars 185-187; later bar 151, ratios 15.391 and 5.802), measured by B.
    - A's W = 199 rule passes PC-3 and PC-5.
    - On A's eight full-length runs, every disagreement after j = 13 is P or S, apart from that straddle.
    - PC-HD7 was not run.
    - No run applied the cap on a full milestone file with the event records.
  - The fixer must reproduce the controls' FAIL and the unmodified PASS on the full milestone files, from the recorded event and near-set exports, before S9 is read.
  - No P6-S1 run on the plan's datasets (D2, D3 and D4 at ≥ 11,582 bars) has been made, and no other Phase 6 test or acceptance criterion has been evaluated on APEX output.

### DEV-51 · SUT-R integration rulings: class (c) names the nine-digit comparison; X-MERGE judges creation-bar pairs at insertion prices; the X-PATH anchor; X-BAND and R-16's retained incumbents; the drawing comparison (§1.2, §4.2)

- **Old:**
  - §1.2 class (c), as amended by DEV-37: "(c) a PineTS divergence from the OT §5 register (R-1…R-13; R-13 (a)-(c) are the time functions on another timeframe that E14 first proposed as R-11…R-13)".
  - §1.2 drawings: "- drawings: identical end-of-run object sets (type, x, y, text) for markers, outcome tags, target lines, path and cone points."
  - §4.2 X-MERGE, as amended by DEV-44: "on each creation bar, no new point candidate within 0.10·A_t of a live candidate of its merge class; pairs that fall within 0.10·A later (A grew, or an outward merge moved a price) are counted and reported, not violations".
  - §4.2 X-PATH: "path end = last confirmed close exactly".
  - §4.2 X-BAND: "every displayed leading target has 0.25 ≤ d ≤ 6; otherwise the side shows "no target within 6 ATR"".
- **New:**
  - **Class (c)** also names "nine-digit comparison": TradingView compares float operands rounded to nine fractional digits, and PineTS 0.13.1 compares raw doubles (MATH §0.3; ARCH §20.2 R-72). A residual on a bar belongs to this class only when SUT-R, re-run with raw comparisons on the same file, reproduces SUT-P's value on that bar. It is counted per module. Any other residual keeps classes (a), (b) and (d).
  - **Drawings:** objects of a fixed-count pool that are hidden (they exist with na coordinates) are dropped before the set comparison. Labels styled below or above the bar are compared on (x, yloc, text), because their y is not a price.
  - **X-MERGE:** a pair whose member was moved into tolerance by an outward merge on the creation bar itself is judged with the new candidate at its insertion price and the older member at its price at the end of the previous engine bar. It is counted and reported with the later pairs, not as a violation (ARCH §20.2 R-70). The rest of DEV-44 stands.
  - **X-PATH:** path end = the close of the last engine bar exactly (the path anchors at the last engine bar, ARCH §4.3 V5; ARCH §20.2 R-91).
  - **X-BAND:** every displayed leading target has 0.25 ≤ d ≤ 6, or is an incumbent that R-16 retains (d in [0, 6.6]), which is reported, not a violation; otherwise the side shows "no target within 6 ATR" (ARCH §20.2 R-16, R-91).
- **Reason:** ARCH §20.2 R-70, R-72 and R-91.
  - Without the nine-digit class, every operator tie that TradingView rounds would be an unclassifiable residual in the PineTS parity runs, although the documented TradingView behaviour is the design (R-72).
  - The other four changes make the assertions test what the design specifies, not something stricter:
    - merging happens at creation, at insertion prices (DOL §5.5);
    - the path is anchored on engine bars (§6.3);
    - R-16 keeps an incumbent to 6.6 ATR on purpose;
    - hidden objects and the y of a bar-anchored label are not chart content.
- **Time:** 2026-12-11T12:40Z.
- **Results seen:** no for these definitions.
  - No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output, apart from the S9 milestone runs disclosed in DEV-50, which concern P6-S1 only.
  - Disclosed: the SUT-R integration runs (`apex/APEX_TESTS/phase6/ref/notes/integration.md` §2) reported their own operation counts:
    - `mergePairsLater` (644 to 4,913 per data-lab run) and `xBandRetained` (27 to 813);
    - `m06_inv2_mergeTol`, which was non-zero on four windows before the SUT-R fix of the creation-bar case;
    - a 59-bar difference between nine-digit and raw `dataOK` on the flat-line scenario S02.
  - These are counts from the Python reference's own runs. They are not this plan's statistics, and no SUT-P output was compared.

### DEV-52 · P6-S1: DEV-50 corrected by the S9 T5 ruling check: S does not chain; P matches presence without the key; the numerator identity at export precision; what a planted control's FAIL is (§3.4 as amended by DEV-50)

- **Old (DEV-50):**
  - "**S:** a disagreement ≤ 2 bars after an attributed bar of the same episode."
  - "(i) it is absent from the other run's near-set export, or present there in another state or at another price."
  - "X_F·U_F = X_L·U_L within 1e-9 relative, with U recomputed from OHLC and equal to the exported unit;"
  - "**Planted controls:** before the result is read, each of PC-1, PC-3, PC-5, PC-HD5, PC-HD7 and PC-HD8 (BUILD_PLAN S9) must FAIL, and the unmodified script must PASS, on the same files."
- **New:**
  - **S:** a disagreement ≤ 2 bars after a bar of the same episode attributed by W, P or U. An S bar opens no new S window.
  - **P (i):** presence in the other run's near-set export is matched on (src, kind, price, state). The key's formT is not compared.
  - **Numerator identity:** checked on each run as X = abs(P − C)/U within 1e-9·max(1, abs(X)) (the harness tolerance), where P is the agreed target, C the close, and U the unit recomputed from OHLC and equal to the exported unit (1e-9).
  - **Planted controls:** a control FAILS when its verdict fails, or when it leaves an unattributed disagreement (j ≥ 13) on a bar where the unmodified copy has none, at the same file and skip. The 2·H allowance never passes a control.
  - The rest of DEV-50 is unchanged.
- **Reason:** ARCH §20.2 R-67 and R-68, as corrected by the S9 T5 ruling check (STEP_LOG, 2026-12-11).
  - **S.** Read literally, S chains from S bars. One attributed bar then covers any later run of consecutive disagreements, which is the episode reading that DEV-50 excludes. On NQ 1h at skip 250, the chain turns the unmodified copy's unattributed bars 15-19 into S.
  - **P (i).** The same registry level can carry another formT in each run. NQ 1h, skip 1,000, later bar 52: a prior-week high at 21562.25 has formT 2025-05-19 22:00 UTC in the later run and 2025-05-20 00:00 in the full run. Matched on the key, a planted defect that drops pre-start levels from the later run's selection passed as P on NQ 1h: all 17 of its new bars at skip 1,000.
  - **Numerator identity.** Plot exports carry 10 decimals, so the product test at 1e-9 relative fails on small distances: ES 5m, skip 1,009, later bar 26, N = 0.25, relative error 1.3e-9.
  - **Controls.** DEV-50's "every control fails" rested on an evaluation without U, in which PC-3's run also kept the unmodified copy's straddle (185-187) unattributed. With U, PC-3's own disagreements are unattributed but end before 2·H, so its verdict passes on both files. A control tests whether attribution excuses the planted defect; the 2·H allowance is the frozen T5 rule and is not what is under test.
  - Each change narrows what is attributed or what a control may pass. None widens the rule.
- **Time:** 2026-12-11T05:55Z.
- **Results seen:** yes — the S9 T5 ruling check's scratch runs (STEP_LOG, "S9 T5 ruling check"). PineTS 0.13.1 ran the S9 file with the FOLLOW-UP hooks (no plots) and an appended probe (near set K = 32, records M = 16). The hooks change no shipped plot (ES 5m, first 3,400 bars, skips 0, 250 and 1,000).
  - **Unmodified, full files, this entry's rule:**
    - ES 5m PASSES at 250, 1,000 and 1,009, with 0 unattributed bars. Skip 250 bars 185-187 are U (later bar 151; 15.391 against 5.802). The cap share is at most 0.31%, and n\* is 287, 248 and 259;
    - NQ 1h PASSES at 250, 1,000 and 1,009. At skip 250, bars 15-19 are unattributed (an unrecorded unit decision; `bars_to_converge` 20). The cap share is at most 0.58%, and n\* is 282, 273 and 209.
    - The (src, kind, price) match changes no result of the unmodified copy.
  - **Controls** (ES 5m first 3,400 bars, except as noted):
    - PC-1 fails at all three skips;
    - PC-3 is detected at 250 only (bars 36-37), with its verdict passing there and on the full ES 5m and NQ 1h files;
    - PC-5 fails at 1,009;
    - PC-HD5 and PC-HD8 fail at all three skips;
    - PC-HD7 is NOT EXERCISED at the cap of 40 on NQ 1h. With the cap at 16 it fails at all three skips, and its twin passes.
  - **Two checker defects:**
    - a leaked first-bar time in target eligibility fails on ES 5m at 1,000 and 1,009. On NQ 1h at 1,000, its 17 new bars were all P under key matching; 7 are unattributed under the (src, kind, price) match;
    - a challenger counter that advances only on even bars fails at 1,009.
  - No P6-S1 run on the plan's datasets has been made.

### DEV-53 · P6-S1: a Draw Score difference caused by an attributed target difference in its ring is attributed (the ring class); the build's DS start-point gate (§3.4 as amended by DEV-48 and DEV-50)

- **Old:**
  - DEV-48, New: "Draw Score is identical on the last 1,000 bars (W9)."
  - DEV-50, New: "The same rule binds VP-R3 (= P6-S1), AC-5 and the BUILD_PLAN milestone gate after S9, S14 and S20." DEV-50's attribution covers the target, seed-law and marker plots. The Draw Score has none.
  - Not frozen, quoted for the record: the BUILD_PLAN S10 card, from ARCH §20.2 R-24 and R-61, reads "a T5 start-point run shows DS identical after 513 + 500 bars on NONE charts; on RESEARCH charts the ES 5m run uses skip ≥ 1,000 **and** compares DS from bar 1,349 of the later run, in every mode; a DS difference before bar 1,349 is reported, one at or after it fails".
- **New:**
  - **Draw Score ▲ / ▼** is identical on the compared bars, except on bars that the ring class below attributes.
    - In P6-S1, VP-R3 and AC-5, the compared bars are the last 1,000 bars (W9).
    - In the BUILD_PLAN gates (S10's B6, and the S14 and S20 milestones), they are every later bar j ≥ b. b = 1,013 on NONE charts; on RESEARCH charts, b = 1,349 with skip ≥ 1,000 (ARCH §20.2 R-24, R-61). A difference before b is reported.
    - Attributed bars are reported beside the verdict as W9's pool-driven differences (ARCH §23.2 W9).
    - "K4 gate on" is unchanged (DEV-48).
  - **Ring class** (ARCH §20.2 R-94). It is evaluated on one pair: a full run F and a later run L, where j and u are later-run bars.
    - **Σ:** the slots (u, σ) with u ≥ 513 where "Target σ price [L1]" disagrees between the runs and that disagreement is attributed by DEV-50's P, U or S (as corrected by DEV-52). A key difference at an equal price is not in Σ.
    - **Hybrid ring:** each Σ slot takes F's exported η* and presence. Every other slot keeps L's. Values are copied, not recomputed.
    - **C1:** on every bar, each run's exported DS equals the brute force over its own exported η*. The brute force uses the window `bar_index` ∈ [t − 499, t], warm from 513, na below 100 values, and rounding half up.
    - **C2:** each run's exported η* equals the reference formula at its own d of T, with lvr recomputed from OHLC from that run's first bar.
    - **C3:** DEV-50's verdict (as corrected by DEV-52) on "Target ▲ price [L1]" and "Target ▼ price [L1]" passes for the pair.
    - **C4:** on every compared bar, the brute force over the hybrid ring gives DS ▲ and DS ▼ equal to F's exported values, exactly (integers; na equals na only).
    - **Verdict:** the pair passes if and only if C1-C4 hold. Every difference on a compared bar is then attributed, and it lies within 499 bars after a Σ slot. Any failed clause fails the test, and nothing on that pair is attributed.
    - **No cap of its own:** C3 carries DEV-50's 2% cap on the cause. Reported: Σ per side, the last Σ slot, the attributed DS bars per side with their share, and the last attributed bar.
    - **Scope:** every chart, NONE and RESEARCH. SUT-R applies the same class with its native η* export.
  - **ETA50** of a side takes the verdict of its target where the target disagrees. Otherwise it takes the verdict of its ATR distance (DEV-50's seed-law class). Otherwise it must be identical (its code, exactly).
  - **First touch** is computed on the last bar only. It takes the verdicts of both targets and both distances on that bar.
  - **Planted controls** come before the result is read: PC-DS1 … PC-DS6 (ARCH §20.2 R-94). Each must be detected by its named clause, and its twin must pass on the same file and skip.
    - A control is detected when the pair fails, or when it leaves an unattributed DS difference on a compared bar where its twin has none.
    - A control that passes, or never changes DS or η*, blocks the verdict.
  - **S10 runs:** NQ 1h at skip 250, and ES 5m at skips 1,000 and 1,009, in BALANCED and FAST.
- **Reason:** ARCH §20.2 R-94.
  - The S10 gate failed B6 on ES 5m at skip 1,000. DS differs from later bar 1,349 because T₋ differs, and it differs because a level formed before the later start exists only in the full run. DEV-50 attributes that target disagreement as P. The ring holds η* of both sides, so each such slot moves both Draw Scores for up to 500 bars. A rule that fails DS while it admits the target difference that causes it contradicts DEV-50.
  - DS reads only η*, and η* reads only T's price, the close, ATR14 and lvr. With C1, C2 and C3 holding, C4 proves that each attributed difference is caused by DEV-50-attributed target slots alone. It also keeps R-24 and R-61's residue bound exact on every other slot. It excuses nothing else.
  - ARCH §23.2 W9 was part of the plan's contract at the freeze, and it already sets pool-driven DS differences apart: "unless their candidate pools differ … P6-S1 first compares the pools and reports pool-driven differences separately". The frozen P6-S1 text did not carry that caveat. This entry makes it a mechanical test.
  - A tail-only class (as in DEV-47) was rejected. It would drop the residue bound, so a slow seed or a start-dependent push could pass.
  - **This entry relaxes the DS rule after a result was seen.** It is therefore exact, tied to DEV-50's recorded causes and cap, and gated by controls that must fail. The prime skip 1,009 is added before it is run.
  - It also tightens one point: C1 and C2 become part of the start-point test itself.
- **Time:** 2026-12-11T15:59Z.
- **Results seen:** yes — the S10 gate (STEP_LOG "S10 gate · 2026-12-11T14:57:36Z", git HEAD `eaa7013`) and its behavioural re-run (from 15:31Z).
  - NQ 1h (NONE), skip 250: DS ▲ / ▼ is identical on every later bar from 1,013 (4,476 / 4,846 non-na bars), in both modes.
  - ES 5m (RESEARCH), skip 1,000:
    - DS ▲ / ▼ differs on 485 / 510 (BALANCED) and 517 / 513 (FAST) later bars at or after 1,349, the last at 2,796;
    - T₋ differs by key or price on 53 / 47 warm later bars, the last at 2,302;
    - "Target ▼ price [L1]" has 87 disagreements, {W 13, P 74}, 0 unattributed, with a cap share of 0.47%.
  - The writer's diagnostic held T equal on bars where T₊ or T₋ differs by key or price. It left 0 / 0 DS differences at or after 1,349 in both modes. Σ narrows that substitution to price disagreements that R-67 attributes, so the fixer measures C4 again.
  - Not yet run: the controls PC-DS1 … PC-DS6, ES 5m at skip 1,009, and C1 and C2 on the later runs.
  - No P6-S1 run on the plan's datasets has been made, and no other Phase 6 test or acceptance criterion has been evaluated on APEX output.

### DEV-54 · P6-S1: which start-point pairs bind on which dataset, and what a K4 identity that is NOT RUN does to a verdict; C2's prior-cell static clause is a declared input (§3.4 as amended by DEV-48, DEV-50 and DEV-53)

- **Old:**
  - §3.4 P6-S1 procedure (frozen): "SUT-R repeats it on full histories with start offsets 0 / 5,000 / 20,000 bars."
  - DEV-50, New, Procedure: "SUT-R uses start offsets 0 / 5,000 / 20,000 and the prime 5,003."
  - DEV-48, New: "On a dataset that does not meet this, the "K4 gate on" identity is **NOT RUN**: the share of agreeing bars and the last differing bar are reported, and it is never counted as passed."
  - DEV-53, New: "**C2:** each run's exported η* equals the reference formula at its own d of T, with lvr recomputed from OHLC from that run's first bar." It does not say where the prior cell's static clause comes from.
- **New:**
  - **Binding pairs.** On a file of N chart bars, a pair (full run, later start d):
    - binds iff N − d ≥ W_cal + H + 513 (10,573 at H = 60), with the 1,000-bar tail inside it;
    - binds the "K4 gate on" identity iff N − d ≥ 2·W_cal + H + 513 + 1,000 (21,573 at H = 60);
    - otherwise is not applicable: it is listed with N and d, never run as a result, and never counted.
  - **Binding pairs on the plan's datasets** (H = 60, W_cal = 10,000; the later run's bars N − d in brackets):
    - SUT-R, ES 5m (D2, 16,786 bars): 5,000 (11,786) and 5,003 (11,783) bind, K4 NOT RUN; 20,000 is not applicable.
    - SUT-R, NQL 1h (D3, 17,488 bars): 5,000 (12,488) and 5,003 (12,485) bind, K4 NOT RUN; 20,000 is not applicable.
    - SUT-R, BTC 1h from 2017 (D4, 86,469 bars): 5,000 (81,469), 5,003 (81,466) and 20,000 (66,469) bind, and the K4 identity binds on all three.
    - SUT-P, skips 250, 1,000 and 1,009: ES 5m (16,536 / 15,786 / 15,777), NQL 1h (17,238 / 16,488 / 16,479) and BTC 1h last 20,000 bars (19,750 / 19,000 / 18,991) all bind; the K4 identity is NOT RUN on every one.
  - **Pair verdict:** FAIL if a gated item fails; else INCOMPLETE if the pair's own length or tail precondition, or an input, is missing; else PASS where the K4 identity ran and passed, and **PASS (K4 NOT RUN)** where it does not bind. PASS (K4 NOT RUN) is never reported as PASS, and it carries DEV-48's agreement share and last differing bar.
  - **Pass for P6-S1, VP-R3 and AC-5:** every binding pair of both SUTs passes its gated items, **and** the K4 identity passes on the three SUT-R BTC 1h pairs. If any of those three is missing, not run or failed, the test does not pass.
    - SUT-P's own K4 identity is NOT RUN on all three datasets and is reported as such.
    - The test's K4 clause rests on SUT-R's BTC 1h pairs together with AC-3's per-bar parity of `k4On` (VP-C3, M21). The report says so.
  - **C2's static clause** (DEV-53): the prior cell's static clause (ARCH §8.2) is a declared run input.
    - The runner derives it from the dataset's declared symbol information (the root and the symbol type give the asset class), the chart TF and H, as Phase 5's C2 does (`ref_s10_prior.prior_cell_static`): ES 5m RESEARCH, NQL 1h NONE, BTC 1h NONE.
    - It is never read from an export of the system under test. An exported per-bar cell is a cross-check only: it must equal the static clause and lvr valid (lvr recomputed from OHLC), else C2 fails.
    - An unknown symbol is an input error.
  - **Confirmed without change** (ARCH §20.2 R-98, R-99, R-101):
    - first touch is not compared as a field; its verdict is derived from both targets and both distances on the last bar (DEV-53);
    - ETA50's "otherwise identical" clause is a gated identity. A breach fails even inside 2·H, including a straddle of a 0.5 crossing inside the distance's tolerance;
    - in C1 and C4 the ranked value is always in the ring, so the raw and nine-digit counts agree there. A reported raw / nine-digit split in C1 or C4 is a checker defect and fails the run.
- **Reason:** ARCH §20.2 R-95 and R-100 (R-98, R-99 and R-101 for the confirmations).
  - The frozen offsets were written without testing the file lengths. Offset 20,000 is ≥ N on ES 5m and NQL 1h, so those runs never existed, and no result is dropped.
  - DEV-48 keeps a K4 identity that is NOT RUN from counting as passed, but it does not say what that does to the rest of a pair. Read as INCOMPLETE, it would make P6-S1 unpassable on every SUT-P file. Counted as passed, it would leave K4 untested everywhere. Requiring it where it binds keeps it tested and fail-closed.
  - Reading the static clause from the engine's own export is circular: an engine that never sets RESEARCH would make C2 compare against the wrong cell and pass. This part tightens the rule.
  - No number is new. 10,573 is the frozen length, 2·W_cal + H + 513 is DEV-48's, the offsets are DEV-50's, and N is each file's row count (BTC 1h from 2017-01-01, §2.1 D4). A substitute offset or a longer SUT-P window was rejected, because either would be a number chosen now.
- **Time:** 2026-12-11T17:27Z.
- **Results seen:** no P6-S1 result.
  - No P6-S1 run on the plan's datasets has been made, and the start-point checker (`apex/APEX_TESTS/phase6/tools/start_point_check.py`) has not been run on real data.
  - Seen so far: the S9 milestone runs (DEV-50), the S10 gate and its review (DEV-53), and single-run SUT-R per-field digests on NQ 1h, ES 5m, BTC 1h (10,000 bars) and GC 1h (the SUT-R round-2 critique, commit `e6de41f`). The only K4 start-point measurement remains DEV-48's ref_s12 surrogate.
  - The lengths above are the row counts of the D2-D4 files. The count identity was confirmed by a scratch check of `ref_s10_prior.count_le` on random rings (ARCH §20.2 R-101).

### DEV-55 · P6-S1 and the build's start-point gates: where DEV-50's tail and cap are read (NOT APPLICABLE never passes); the files the controls run on; a presence check in C1; b is derived; the ring window statement is a consequence (§3.4 as amended by DEV-50, DEV-53 and DEV-54)

- **Old:**
  - DEV-50, New, pass for targets: "≥ 98% agreement on the last 1,000 bars, counting all disagreements" (no files named), and "attributed disagreements other than W are ≤ 2% of the compared bars (later-run bars j ≥ 13), per target plot and run pair, on the full files."
  - DEV-53, New, compared bars in the BUILD_PLAN gates: "b = 1,013 on NONE charts; on RESEARCH charts, b = 1,349 with skip ≥ 1,000 (ARCH §20.2 R-24, R-61)."
  - DEV-53, New: "**C1:** on every bar, each run's exported DS equals the brute force over its own exported η*."
  - DEV-53, New, verdict: "Every difference on a compared bar is then attributed, and it lies within 499 bars after a Σ slot."
  - DEV-53, New, planted controls: "Each must be detected by its named clause, and its twin must pass on the same file and skip. A control is detected when the pair fails, or when it leaves an unattributed DS difference on a compared bar where its twin has none." No file is named.
  - Not frozen, quoted for the record: ARCH §20.2 R-94's work list (STEP_LOG "ARCHITECT RULING R-94 (2026-12-11)", item 3) runs the DS controls on "ES 5m (the full file or its first 4,000 bars)", and names PC-DS5's clause "an unattributed DS bar whose ring holds no Σ slot".
- **New:**
  - **Where DEV-50's tail and cap are read.** They, and every class that carries them (the seed-law class, DEV-49's markers through their target, DEV-53's C3), are read:
    - in the BUILD_PLAN gates (S10's B6 pairs and DS controls, the S14 and S20 milestones and every control stage), only on a pair whose full run reads the whole milestone file the gate names (NQ 1h or ES 5m: the run's bar count equals the file's row count, and the file's SHA-256 is recorded) and whose later run is its suffix at a declared skip;
    - in P6-S1, VP-R3 and AC-5, only on DEV-54's binding pairs (unchanged).
  - **NOT APPLICABLE.** On any other pair, the tail and the cap are computed and reported, with their break-even lengths, and read NOT APPLICABLE.
    - Break-evens, per plot and pair: the cap needs n_L ≥ ⌈non-W / 0.02⌉ + 13 later-run bars; the tail needs at most 20 disagreements in the last 1,000 bars.
    - NOT APPLICABLE is never counted as passed. Such a pair can fail by any other clause, but it cannot pass, it cannot be a passing twin or the unmodified script's pass, and a control stage cannot be read on it.
    - A full file shorter than a plot's break-even fails that pair. The file, the skip, the cap and the tail are not changed to make it pass.
  - **The controls' files.** DEV-50's and DEV-53's planted controls, their twins and the unmodified script run on the whole NQ 1h file (the DS controls at skips 0 and 250) and the whole ES 5m file (skips 0, 1,000 and 1,009), and on no other dataset. The 4,000-bar option is struck.
  - **C1 adds a presence check.** On every warm engine bar of each run, for each side, η* is present if and only if "Target σ price [L1]" is not na. A bar with one and not the other fails the pair.
  - **b is derived** from the prior cell's declared static clause (DEV-54) and the skip: 1,013 on NONE charts; 1,349 on a RESEARCH chart with skip ≥ 1,000 whose bound is stated (ES 5m, ARCH §20.2 R-61). A RESEARCH pair with skip < 1,000, or with no stated bound, is an input error, never a pass. P6-S1's compared bars (the last 1,000) are unchanged.
  - **The window statement is a consequence.** With C1 and C4 holding, every DS difference on a compared bar has a Σ slot within the 499 bars before it (ARCH §20.2 R-105 gives the proof).
    - Its check is a checker sentinel: it still fails the pair, and no planted control is named for it.
    - PC-DS5 is named for C1.
    - A control is detected when its pair fails with its named clause among the failing ones. An unattributed DS difference occurs only on a failing pair, so it is reported and adds no detection.
- **Reason:** ARCH §20.2 R-102…R-105.
  - The tail and the cap are shares of the run, but a correct engine's P disagreements are set by the chart's history. On the first 4,000 bars of ES 5m, the unmodified script fails the cap and the tail on "Target ▼ price [L1]" with the same P bars that are 0.47% of the full file.
  - A minimum length cannot be derived without fitting it to those bars: from the rule's own constants it is 1,013 bars, which every tail run meets, and clearing ES 5m needs 3,713, ES 5m's own number. A fixed set of files removes the choice that made the S10 dataset switch a forking path. DEV-50 already names the full files for the cap.
  - NOT APPLICABLE never passes, so nothing that was gated becomes a pass. The cap stays exercised on every binding pair, with a non-zero numerator on ES 5m (74 / 65 non-W bars).
  - The presence check closes a gap. Σ reads the target plot and the ring reads η*, and C2 ties η* to the distance, but nothing tied either one to the target. It tightens the rule.
  - A derived b removes a caller-passed bound that could be wrong without notice. It tightens the rule.
  - The window statement follows from C1 and C4, so a clause named after it could fire only on a pair that already fails.
  - No number is new.
- **Time:** 2026-12-12T00:50Z.
- **Results seen:** yes — the S10 fix (STEP_LOG "S10 fix · 2026-12-11", commit `49b3ec5`) and the independent S10 re-review (verdict pass_with_issues; every number reproduced).
  - Full files: B6 and B6c pass; "Target ▼ price [L1]" has {W 13, P 74} at skip 1,000 and {W 13, P 65} at skip 1,009, 0 unattributed, cap 0.47% / 0.41%, tail 100%.
  - The interrupted attempt's 4,000-bar runs (unmodified script, "Target ▼ price [L1]"): at skip 1,000, tail 96.9% and cap 2.4774% (74 / 2,987); at skip 1,009, tail 96.9% and cap 2.1827% (65 / 2,978). C1 and C4 had 0 mismatches, and every control was detected.
  - The presence check, measured on S10's unmodified runs: 0 bars either way on NQ 1h (skips 0 and 250) and on the full ES 5m file (skips 0 and 1,009).
  - No P6-S1 run on the plan's datasets has been made, and no other Phase 6 test or acceptance criterion has been evaluated on APEX output.

### DEV-56 · User scope decision (2026-12-16): the DOL only; BUY/SELL, risk and marker tests are out of scope; P6-S1, the assertions and the red-team expectations re-pointed (§0, §1.1-§1.3, §2, §3.1-§3.7, §4.1-§4.8, §5, §6, §8, §9; DEV-49 superseded; DEV-50, DEV-53 and DEV-55 amended)

- **Old** (the frozen text, or the text as amended, that this entry changes; a clause is quoted where only that clause goes):
  - **§0 item 3:** "… no L5 word appears, and the tested-record text is the measured one."
  - **§0 item 4:** "**Harm and conformance statistics on real data:** that markers are not worse than random entries (the P6-M1 kill rule), are rare but alive (P6-M2), that the calibration gate does not false-label (P6-P1), that the cone covers as stated (P6-F1, W5), and that the Draw Score orders reach as claimed."
  - **§0 item 6:** "A "BEATS" verdict changes no wording until it replicates on a fresh period (ARCH §19.2 P6-M1)."
  - **§1.1 SUT-R:** "… S13 E12 costs, S15 O7 re-simulation) assembled into one engine".
  - **§1.2 drawings** (as amended by DEV-51): "identical end-of-run object sets (type, x, y, text) for markers, outcome tags, target lines, path and cone points".
  - **§1.3 Contract:** "… mapped to the ARCH §13.6 plot names: "APEX state −1/0/+1 [L4]" (state), "APEX marker event −1/0/+1 [L4]" (buy/sell events), "Target ▲/▼ price [L1]", "Dist ▲/▼ ATR [L2]", "Draw Score ▲/▼ [K2·L4]" (range [0, 100]), "Reach ▲/▼ H [K4·L4, na until calibrated]", "Stop price [L3]", "CRR′ [L2]", "Range q10/q90 at H [L2]" (projection plots), "Range coverage [R]", "Vol percentile [L2]" (range [0, 100]), "Reason code N", "K4 gate on"."
  - **§1.3 Probe:** "(appended at run time, so the shipped script keeps 33 plot counts; the probe itself must stay ≤ 31 plot counts if the probed file is ever compiled on TradingView, …)"; its list "… Hys-B state; cone status and n_eff; …".
  - **§1.3 History-dependent displays** (as amended by DEV-47): "… Range coverage (25·H/S origins), the marker/placebo records (300-record rings), Vol percentile and the probe's Hys-B state (…), and anything gated by them (marker events, through the cone-status check and the EXPANDED/WARMUP block). These are gated on tail agreement (≥ 98% of the last 1,000 bars), with `bars_to_converge` and the episodes reported."
  - **§2.1 roles:** D1 "P6-M1/M2 (1h), VP-D, parity"; D2 "P6-M1/M2 (5m, 15m), 1m report, parity, T4 (ES 5m)"; D9 "P6-B1".
  - **§2.2 Consequence:** "a positive marker verdict (BEATS) or any re-tuned parameter must replicate on D5 and on BTC after 2025-01-07 …".
  - **§2.3:** "The frozen prior, the gate constants, the cost presets and the lifecycle parameters come from Phase 4. On-chart learners (OE50, the gate, the ledgers) are causal by construction." and "Only three pre-registered adjustments may change a value: P6-M2 (persistence or the range requirement, never the cost check), P6-M3 (range requirement default), P6-P1 (W_cal and the off-hysteresis inside the simulation)."
  - **§3.1:** VP-C2 "BE example (CRR 0.03, RR_net 0.81) = 0.553"; VP-C3 "M22 I, c, CRR, CRR′, CMR_H, tradeState; M23 Q predicates, reason code, markers, ledger records;" and "every dataset for the M17/M23 outputs"; VP-C5 "**permission monotonicity** X-PERM".
  - **§3.2 VP-R6:** "from plot 2 and SUT-R: each marker's emission bar = qualifying bar (FAST) or qualifying bar + 1 (BALANCED); each outcome tag at its resolution bar; the end-of-run label x of every alive marker equals its emission bar (drawings are only compared as end state, OT §8)".
  - **§3.3:** VP-H1 ""edge" outside the verdict builder"; VP-H3 "the marker tooltip equals the ARCH §12.7 template; the E2 and E17 sentences carry "provisional" while [P-E2]/[P-E17] are pending; quoted numbers equal the reports".
  - **§3.4:** the notation paragraph ("Notation: r_i = net R of a closed O7 trade …"); P6-M1, P6-M2, P6-M3 and P6-B1 in full. P6-S1's pass list, as amended by DEV-3 and DEV-49: "**Pass:** state, marker event, targets, stop and CRR′ agree on ≥ 98% of the last 1,000 bars. … For marker event, state, stop and CRR′, the same strict rule applies to the **unattributed** disagreements: their `bars_to_converge` is ≤ 2·H." DEV-49's attribution list in full. DEV-50, New: "**Markers:** a marker-event disagreement (DEV-49) is also attributed when, on q or e, the target of its side disagrees and that disagreement is attributed by P, U or S." and "The same rule binds VP-R3 (= P6-S1), AC-5 and the BUILD_PLAN milestone gate after S9, S14 and S20." DEV-53, New: "the S14 and S20 milestones". DEV-55, New: "every class that carries them (the seed-law class, DEV-49's markers through their target, DEV-53's C3)" and "the S14 and S20 milestones".
  - **§3.5:** VP-D8 and VP-D11 in full; VP-D10 "… cone NORMAL; first eligible bar; per TF".
  - **§3.7:** "**Baselines on the same bars, costs and O7 fills:** …" and "**Trading metrics, gross and net separately:** …" in full; "directional accuracy is reported for the scenario colour only as a descriptive R (APEX makes no directional forecast; E1, E17 T1)".
  - **§4.1:** default run "… Horizon Auto, costs Auto preset BASE, event list empty"; variants "V-ALERTS (all 16 alert toggles ON, provisional alert ON)", "V-COST (Manual costs set so c/A is equal across the tick-size trio)" and "V-COST0 / V-STRESS (Manual cost 0 / STRESS scenario)".
  - **§4.2:** X-RARE, X-PERM, X-SCEN, X-CONF, X-REGIME and X-NEUTRAL in full. X-LEARN "targets, ranks, DS, Approaching flags and markers bit-identical". X-WARM "no marker, probe or ledger record before bar 513; warming values are na or "warming", never 0; status shows N0". X-SCALE, as amended by DEV-32: "V-COST trio: target identity agrees on ≥ 99% of bars, abs(DS difference) ≤ 1 on ≥ 99% of bars, marker Jaccard ≥ 0.95 (in addition to E13's C8); plus the exact integer-tick trio (`r10_e13_checks.py --write-exact-trio`): target identity, DS and markers identical, side agreement and marker Jaccard 1.0, every difference listed and classified". X-ALERT "(classes 8-12: 10 bars; classes 1-2: never for the same `key0`)".
  - **§4.3-§4.8 expectations** (clauses; the scenarios stand unless stated):
    - test 1: "thin-window cost m = 1.5 (CME 16:00-18:00 ET) raises CRR′" and "X-NEUTRAL (S14)";
    - test 4: "no marker in the flat block" and "X-NEUTRAL";
    - test 5: "Hys-B EXPANDED → N5; shock → N6" and "X-REGIME";
    - test 6: "horizons containing the gap show N3";
    - test 9: "daily halt is a scheduled break inside CRR′";
    - test 12: "FX and other roots INCOMPLETE costs (N2, no markers); crypto 12.5 bp";
    - test 13: "markers ≤ ceiling" and "X-NEUTRAL";
    - tests 14 and 15: "X-RARE";
    - test 17: "no marker from a sweep";
    - test 22, as amended by DEV-21: "BALANCED abstains only at A_c = −1 (N17; E11 VC); otherwise markers unaffected";
    - test 26: "no marker effect";
    - test 31: "equal priors → no leading side (N10)";
    - test 34: "markers obey Q (rarity)" and "X-RARE";
    - test 35: "NEUTRAL most of the time" and "X-NEUTRAL";
    - test 36, as amended by DEV-17, in full ("a live scenario ends by stop touch with "✕" at that bar; I1-I4 events are reason codes, not withdrawals (E17 VC: …)" | X-SCEN, X-PAR);
    - test 38: "only N17 in BALANCED changes anything";
    - test 39: "a check whose input is not VALID is NOT-PASSED with its reason";
    - test 40: "CRR′ = 0.05 → MARGINAL, 0.10 → POOR" and "b = 0.5 and 8 allowed";
    - tests 41 (as amended by DEV-27), 42 and 43 in full;
    - test 46: "shock window blocks markers" and "X-REGIME";
    - tests 47 and 48 in full;
    - test 49: "EXPANDED → N5; no markers";
    - test 51, as amended by DEV-19: "CMR_H > 0.10 → "H too short for costs" → C check MARGINAL → no markers (e.g. 1m at H ≤ 40; E17 VC)" and "X-PERM";
    - test 55: "no marker or ledger before bar 513; N0 shown".
  - **§5:** item 5 "(the on-chart verdict, the K4 gate)" and "(W_cal; the 300-record ring)"; item 7 "(P6-M2, M3, P1)" and "for trading metrics, the deflated Sharpe ratio"; item 8 "no verdict words below 30 effective markers and 20 blocks"; items 9 and 10 in full.
  - **§6.1:** AC-4 (as amended by DEV-30) "placement exact" through VP-R6; AC-8 "(33 declared)"; AC-9, AC-10 and AC-14 in full.
  - **§6.2:** the row "Marker "Here / Placebo / verdict" lines | ≥ 30 effective markers and ≥ 20 blocks on that chart".
  - **§6.3:** item 2 "compare markers, targets, stop lines and the status line with a fresh load at the end bar"; item 5 "Optional: open a marker tooltip on TradingView mobile (ARCH §22.2)."
  - **§8:** AI-V2 "V blocks every marker until then"; AI-V3 "The 18 data-window plots"; AI-V5, AI-V7 and AI-V8 in full.
  - **§9** (as amended by DEV-14): the rows "O7 fill rules used by P6-M1, X-SCEN; I1-I4 as reason codes (test 36); Auto H and the 15m cone cap (tests 50-51)", "Marker "Tested" text checked by VP-H3" and "BALANCED abstention at A_c = −1 (tests 22, 38)".
- **New:**
  - **Scope.** APEX ships no BUY/SELL marker, no scenario, no stop, no cost or reward-to-risk number and no track record. M19, M22 and M23 are not built (ARCH §20.2 R-106). The items below are **OUT OF SCOPE by user decision**. They are not run, never counted as passed, and never reported as "not applicable, so pass". The release makes no claim about markers, trades, costs or a marker record, and no wording that needed them is unlocked:
    - P6-M1, P6-M2, P6-M3 and P6-B1, and the §3.4 notation paragraph (O7 trades);
    - VP-D8 (costs) and VP-D11 (why NEUTRAL);
    - X-RARE, X-PERM, X-SCEN, X-CONF, X-REGIME and X-NEUTRAL;
    - the variants V-COST, V-COST0 and V-STRESS;
    - §3.7's trade baselines (no trade, the causal placebo, the mirror, buy-and-hold, the E2/E16 rules, matched random entries) and every trading metric;
    - every marker, scenario, stop, cost, reason-code (N0-N19) and ledger clause of the §4 expectations (quoted under Old);
    - AC-9, AC-10 and AC-14, and the §6.2 marker-lines row;
    - §5 items 9 (trade baselines) and 10 (cost realism), and the marker and trading parts of items 5, 7 and 8;
    - §8 AI-V5, AI-V7 and AI-V8, and AI-V2's marker consequence;
    - §9's O7, marker-text and BALANCED-abstention rows;
    - DEV-49 in full; the marker parts of DEV-17, DEV-19, DEV-21, DEV-32, DEV-50 and DEV-55; D9's role.
  - **§0:**
    - item 3 ends "… no L5 word appears, and the one tested sentence the DOL tooltip quotes (E3 H1b) is the measured one";
    - item 4 reads "**Conformance statistics on real data:** that the calibration gate does not false-label (P6-P1), that the cone covers as stated (P6-F1, W5), and that the Draw Score orders reach as claimed (VP-D1)";
    - item 6's second sentence is void (no marker verdict exists), and its first sentence stands.
  - **§1.1:** SUT-R covers ARCH §3-§10, §13 and §14 as amended by R-106. The S13 and S15 module references stay in the repository as history and are outside SUT-R's release scope.
  - **§1.2 drawings:** "… for the shown DOL's line or zone and its label, the other-side target, target lines, path and cone points" (markers and outcome tags struck; DEV-51's dropping and label rules stand).
  - **§1.3 Contract:** mapped to the ARCH §13.6 plot names as amended by R-106, in this order: "DOL side −1/0/+1 [K2·L4]" (the side of the DOL target the Clean view shows), "Target ▲/▼ price [L1]", "Dist ▲/▼ ATR [L2]", "Draw Score ▲/▼ [K2·L4]" (range [0, 100]), "Reach ▲/▼ H [K4·L4, na until calibrated]", "Range q10/q90 at H [L2]" (projection plots), "Range coverage [R]", "Vol percentile [L2]" (range [0, 100]), "K4 gate on". That is 14 plots.
  - **§1.3 Probe:** "(appended at run time, so the shipped script keeps 22 plot counts, 14 plots and 8 `alertcondition`s; the probe itself must stay ≤ 42 plot counts if the probed file is ever compiled on TradingView, …)". The probe list adds `leadSide`, `czCh` and `czChSide` (ARCH §20.2 R-106 item 9).
  - **§1.3 History-dependent displays:** "Draw Score (500-bar ring), K4 gate and Reach (W_cal window), Range q10/q90 (cone rings, W_g = 33·H per tercile), Range coverage (25·H/S origins) and the M20 count probes (ring sizes, coverage counts, FQS), Vol percentile and the probe's Hys-B state (the warm-up latch, the 20-session slot rings and the Hys-B memory; ARCH §20.2 R-31), and anything gated by them (Reach, through the K4 gate)." Vol percentile and the Hys-B state keep DEV-47's tail gate. The M20 displays are tail-only under the length condition in P6-S1 below. The Draw Score and the K4 gate keep their own rules (DEV-48, DEV-53, DEV-54, DEV-55).
  - **§2:**
    - §2.1: D1 and D2 keep their other roles ("VP-D, parity"; "1m report, parity, T4 (ES 5m)"); D9 has no role;
    - §2.2: "any re-tuned parameter must replicate on D5 and on BTC after 2025-01-07 …" (the marker verdict is struck);
    - §2.3: "The frozen prior, the gate constants and the lifecycle parameters come from Phase 4. On-chart learners (OE50, the gate) are causal by construction." and "Only one pre-registered adjustment may change a value: P6-P1 (W_cal and the off-hysteresis inside the simulation)." The rest of §2.3 stands.
  - **§3.1:**
    - VP-C2 without the break-even example;
    - VP-C3 without the M22 and M23 outputs, and "every dataset for the M17 outputs"; "M24 alert keys" stays;
    - VP-C5 without X-PERM.
  - **§3.2 VP-R6 (re-pointed to the DOL alerts' placement):** from the alert records, the exported plots and the probe, and from SUT-R, each class 8 event sits on the engine bar where the shown target's key or "DOL side" changes, and each class 9 event on the bar where the shown target trades through by one tick. Pass: 0 misplacements. AC-4's "placement exact" reads this VP-R6.
  - **§3.3:**
    - VP-H1: "edge" only in the lint's listed negations ("not an edge", "no edge", "no measured edge", "zero-edge"); no verdict builder exists;
    - VP-H3 (re-pointed): the DOL tooltip's tested sentence equals ARCH §20.2 R-106 item 5 ("The nearer liquidity, not a direction call: in testing, price moved toward the nearer level about half the time (E3 H1b) [L4]"), and the tooltip and every alert message carry "Not a trade signal." / "not a trade signal" where R-106 items 5 and 6 put them. Pass: exact match.
  - **§3.4 P6-S1 pass** (as amended by DEV-3, DEV-48, DEV-50, DEV-52…DEV-55 and by this entry):
    - **Targets** ("Target ▲/▼ price [L1]"): DEV-50's rule, as corrected by DEV-52 and read per DEV-55. Unchanged.
    - **"DOL side −1/0/+1 [K2·L4]":** the target class. Agreement is ≥ 98% on the last 1,000 bars; the unattributed disagreements have `bars_to_converge` ≤ 2·H; and the attributed disagreements other than W are ≤ 2% of the compared bars, read only on whole-file pairs (DEV-55).
      - A disagreement on later bar j is attributed only as **carried hold state**. All three conditions must hold:
        - (i) the latest bar i ≤ j on which either side's target (price or presence) differs between the runs is attributed by W, P, U or S (DEV-50, DEV-52);
        - (ii) the two runs' probe `leadSide` agree on every bar of (i, j];
        - (iii) replaying R-19's hold from bar i, on each run's own probe `leadSide` and target presence, reproduces both runs' exported values on every bar of (i, j]. The hold: the leading side is shown; another leading side takes over after 2 consecutive engine bars, and at once when nothing is shown or the shown side has no T; with no leading side, the shown side is kept while its T exists.
      - Anything else is unattributed and fails closed. With equal targets, the leading side is the nearer target in ATR (ARCH §8.3). Tick-grid distances that differ give priors that differ by far more than 1e-6, so a `leadSide` difference there is not expected from a correct engine.
    - **Dist** follows DEV-50's seed-law class. **Draw Score** follows DEV-53…DEV-55. **K4 gate on** and **Reach** follow DEV-48 and DEV-54 (NOT RUN on the SUT-P datasets).
    - **M20 class** ("Range q10/q90 at H [L2]", "Range coverage [R]", and the probe's status code, band, q·H, M_Hg, EM_H, ring-size, coverage-count and FQS fields):
      - tail-only: ≥ 98% agreement over the last 1,000 bars;
      - it **binds only** on a pair whose later run, at the first bar of the tail window, has every tercile's k = H ring full (W_g = 33·H values) and has had it full for ≥ N_cov·S + H bars (N_cov = ⌈25·H/S⌉). Both are read from the later run's exported counts;
      - on any other pair it is **NOT RUN**. The pair verdict is "PASS (M20 NOT RUN)", which is never reported as PASS and carries the agreement share and the last differing bar (DEV-54's pattern);
      - the M20 clause of P6-S1 passes only if every binding pair passes it **and** at least one pair binds on each SUT. Otherwise the test does not pass.
    - **Vol percentile** stays tail-only (DEV-47).
    - **State, marker event, stop and CRR′** are struck: the plots do not exist. DEV-49 is superseded in full. DEV-50's "Markers" clause and DEV-55's "DEV-49's markers through their target" are void.
    - **Planted controls:** DEV-50's and DEV-53's controls stand, and **PC-CZ1** is added. In it, the shown-side hold length reads `bar_index` parity (2 or 3 bars). On the same whole files (DEV-55), it must FAIL on the "DOL side" clause with every target agreeing, while the unmodified script passes.
    - The same rule binds VP-R3 (= P6-S1), AC-5 and the BUILD_PLAN milestone gate after **S9, S16 and S20**. S14 is removed, so "S14" in DEV-50, DEV-53 and DEV-55 reads "S16".
  - **§3.5 VP-D10:** "bars to: bar 513; Hys-B out of WARMUP; cone PROVISIONAL; cone NORMAL; the first Draw Score rank; the first K4 ON; per TF".
  - **§3.7:**
    - the forecast metrics and the ablation stand; "directional accuracy … for the scenario colour" is struck;
    - `APEX_PERFORMANCE_REPORT.md` reports the forecast and DOL conformance statistics and states that trading metrics are out of scope by user decision.
  - **§4.1:**
    - default run: "BALANCED, Day Trading, Display Clean, Look APEX, Horizon Auto, event list empty" (no cost input exists);
    - V-FAST, V-H120, V-H20, V-H5, V-MAXOBJ, V-LEARN and V-EVENTS stand;
    - "V-ALERTS (the 8 class toggles, classes 8-15, ON; provisional alert ON)";
    - the tick-size trio runs with default inputs.
  - **§4.2:**
    - X-LEARN: "targets, ranks, DS, Approaching flags and "DOL side" bit-identical (only K3/K4 readouts may differ; ARCH principle 10)".
    - X-WARM: "no Draw Score rank and no K4 value before bar 513; warming values are na or "warming", never 0; the DOL label shows the warming data-quality line (R-106 item 5)".
    - X-SCALE: "tick-size trio (default inputs): target identity agrees on ≥ 99% of bars and abs(DS difference) ≤ 1 on ≥ 99% of bars (in addition to E13's C8); plus the exact integer-tick trio (`r10_e13_checks.py --write-exact-trio`): target identity, DS and "DOL side" identical, side agreement 1.0, every difference listed and classified".
    - X-ALERT: "(classes 8-12: 10 bars)". The rest stands.
    - **New X-DOL:**
      - on every engine bar, "DOL side" equals R-19's hold replayed from the probe's `leadSide` and the target presence;
      - the drawn DOL (line or zone and label) is the target of that side, or the grey "DOL: no target within 6 ATR [L2]" label when that side has none;
      - class 8 fires exactly where the shown target's key or side changes, and class 9 exactly where it trades through by one tick.
    - **New X-CHAL:** a challenger replaces a live incumbent only after leading the side for N_CH confirmed engine bars (1 in FAST, 2 in BALANCED), and at once only when the incumbent dies (ARCH §8.3, MATH F-30b). SUT-R is equal.
  - **§4.3-§4.8:** the clauses quoted under Old are struck. The scenarios and the remaining checks stand. Re-pointed rows:
    - test 5: "Hys-B EXPANDED and the shock flag are readouts; percentiles in [0, 100]; cone widens, stays in bounds" (C2c, C3c, C4d, C5, X-PATH);
    - test 22: "rows disagree; A_c is computed as a readout and changes no target and no "DOL side"; no HTF repaint" (C6, X-PAR, X-HTFQ);
    - test 31: "equal priors → no leading side; the shown DOL keeps its side while its T exists (R-19)" (C3c, X-WHY, X-DOL);
    - test 35: "no storms: "DOL side" changes only through R-19's hold" (C3c, X-DOL, X-ALERT);
    - test 36 "Reversal" (S11): "the shown target ends at its terminal event with its cause code; the other side takes over through R-19's hold" (X-WHY, X-DOL, X-PAR);
    - test 38: "structure and HTF disagree with the leading destination: nothing changes the shown DOL; tooltips explain the disagreement" (X-PAR, VP-H3);
    - test 39: "a readout whose input is not VALID shows its reason, never a 0 score; empty events = "unknown", disclosed, not blocking";
    - test 41 "Duplicate alert" (S43b, S42, S44, S06, S11; S43 for parity only): "one event per (class, side, key) inside its dedupe scope; one bundled alert per bar; no re-announcement of the same shown target" (X-ALERT, C3a);
    - test 42 "Target lifecycle" (S11, S50): "the shown target ends on its terminal bar (one-tick trade-through, sweep, acceptance beyond, consumption, ejection, band exit or replacement), with its cause code; a gap through it ends it on the gap bar (DEV-43)" (X-WHY, X-LIFE, X-DOL);
    - test 43 "Challenger timing" (S48, S11, S44; V-FAST vs default): "a within-side takeover shows after 1 engine bar in FAST and 2 in BALANCED" (X-CHAL, X-PAR);
    - test 47 "Target reached early" (S09, S10, S50): "class 9 and "Reached ✓ [L1]" on the one-tick trade-through bar of the shown target; no time exit" (X-DOL, X-ALERT);
    - test 48 "Target never reached" (S02, S50): "a live in-band target stays shown with no time expiry (E6 B.6)" (X-DOL, X-WHY);
    - test 49: "TR ≥ 3·A[1] sets the shock readout; EXPANDED shown; readouts only" (C3c);
    - test 51: "block ring at H = 5 ≤ 253 blocks × 144 floats, also with W_cal = 20,000 (AI-V1; ARCH §10.4 floor, RT_pine)" (X-CAPS, C2);
    - test 55: "no error; na or "warming", never 0; "DS — (rank warms up)" until the DS ring holds data; the warming line shown" (C1, C2a, X-WARM, VP-D10).
  - **§5:**
    - item 5 reads "(the K4 gate)" and "(W_cal)";
    - item 7 reads "(P1)" and drops the trading-metrics clause;
    - item 8 reads "every rate printed with n and an interval; every null printed with its MDE";
    - items 9 and 10 are out of scope. The forecast baseline (the random walk for the path, §3.7) stands.
  - **§6.1:**
    - AC-4 reads the re-pointed VP-R6;
    - AC-6 reads VP-C5 without X-PERM and the re-pointed VP-H3;
    - AC-7 reads the §4 tests as amended here. An out-of-scope clause is never counted as a PASS;
    - AC-8 reads "(22 declared: 14 plots + 8 `alertcondition`s)";
    - AC-9, AC-10 and AC-14 are out of scope.
  - **§6.2:** the marker-lines row is struck. "Any edge, win-rate or accuracy claim | never in v1" stands.
  - **§6.3:**
    - item 2: "compare the shown DOL (line or zone and label), the other-side target when it is on, and the alerts with a fresh load at the end bar";
    - item 5: "Optional: open the DOL label tooltip on TradingView mobile (ARCH §22.2)."
  - **§8:**
    - AI-V2 stands for Vol percentile and VP-D10, without the marker consequence;
    - AI-V3 reads "The 14 data-window plots";
    - AI-V5, AI-V7 and AI-V8 are void.
  - **§9:** "Auto H and the 15m cone cap (tests 50-51) | E17 VC" stands. The O7, marker-text and BALANCED-abstention rows are void.
  - **Acceptance criteria, restated.** The release gates are:
    - AC-1 static gate;
    - AC-2 formulas (VP-C2 as amended);
    - AC-3 Pine ↔ Python parity (VP-C3 as amended);
    - AC-4 no repaint, placement exact (VP-R6 re-pointed);
    - AC-5 start-point parity (P6-S1 as amended here; the M20 and K4 identities reported as NOT RUN where they do not bind);
    - AC-6 invariants and honesty;
    - AC-7 the 60 red-team tests as re-pointed;
    - AC-8 budgets (22 declared plot counts; probe ≤ 42);
    - AC-11 P6-P1;
    - AC-12 P6-F1;
    - AC-13 cone coverage;
    - AC-15 Draw Score orders reach (VP-D1);
    - AC-16 the user's in-platform checklist.
    No release gate reads an out-of-scope test.
- **Reason:** ARCH §20.2 R-106.
  - **The user decided the scope** (2026-12-16, about 21:50 UTC: "u dont neeed to show buy sell only the DOL needed to show"):
    - BUY/SELL is "Remove completely": markers, the stop and reward-to-risk maths, and the track record;
    - the chart default is "DOL only".
  - **Out of scope, not passed:** the struck tests have no object left. Reading them as "not applicable, so pass" would let a release gate cite a test that never ran. "Out of scope" states that no claim is made.
  - **"DOL side" is the Clean view's main output,** so it takes the strict target class. The only relaxation is what R-19's 2-bar hold carries from a target difference that is already attributed:
    - clause (ii) keeps the leading side itself strict;
    - PC-CZ1 shows that the clause can fail;
    - the clause tightens ARCH §20.2 R-106 item 9, which now carries the same condition.
  - **The M20 class follows from the ring construction, not from a fitted number.** Two runs agree on R_{H,g} only after every tercile's k = H ring has taken W_g appends after the later start, and the coverage ring needs N_cov·S + H more bars.
    - Gating a pair that cannot meet this fails every short file by design. Passing it would claim what was not tested.
    - NOT RUN is the honest state, as for K4 (DEV-48, DEV-54). The "at least one binding pair per SUT" clause keeps the M20 clause testable and fail-closed.
    - It relaxes no verdict: no M20 start-point gate has been read before, and a NOT RUN pair never passes.
  - **The re-pointed tests and assertions** (VP-R6, VP-H3, tests 36 and 41-48, X-DOL, X-CHAL) test what the DOL view now claims: which target is shown, when it changes, and when it ends. Most of them were marker tests, so they gain DOL clauses.
  - No number is new. W_g = 33·H, N_cov = ⌈25·H/S⌉, the 2-bar hold, N_CH and the 14 + 8 plot counts are ARCH's.
- **Time:** 2026-12-16T22:39Z.
- **Results seen:** no Phase 6 run has been made. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output, and no start-point comparison of "DOL side" exists (the plot is first built at S16).
  - **Seen and disclosed:**
    - **The M20 start-point numbers.** The S11 build gate's B8 (`ref_s11_cone.py`, whose M20 columns equal the S11 Pine's exactly by B2), NQ 1h full file against skip 250: tail agreement 0.326 for the band, q·H, M_Hg and EM_H; 0.273 for covHat; 0.267 for FQS; 0.958 for the status code; 0.000 for the count packs. The S11 writer's ES 5m run, skip 1,000: 1.000 on every column, with the last differing later bar at 6,898 / 8,165 / 5,271. These prompted the writer's ruling request (STEP_LOG S11) and so this class. The rule is set from the construction above, and these numbers are disclosed because they were seen. Under it, NQ 1h at H = 60 is NOT RUN, and ES 5m binds.
    - **The Phase 5 references** `ref_s13_risk.py` and `ref_s15_o7.py` computed costs, O7 ledgers, a placebo and a verdict on D1-D4 files with a surrogate marker stream. Those are not this plan's statistics; no P6-M1, P6-M2 or P6-B1 statistic was computed. The removal is the user's scope decision and was not prompted by any of these numbers.
    - The S9 and S10 milestone and gate results already disclosed in DEV-50, DEV-53 and DEV-55.

### DEV-57 · R-106 verifier fixes (2026-12-16): class 9 is "reached" (the shown target leaves the live states; a Z4 crop is not reached); classes 10-12 from M06's selected events; the M20 length condition read from the T5 probe; the data-quality subsystems of ARCH §20.2 R-106 item 12 and the alert suffix; R-94's sentence and the restored tooltips (§1.3, §3.1, §3.2, §3.3, §4.2, §4.8 test 47; DEV-56 amended) · amended in place 2026-12-17 (§2.1 D6; the class 14 key; DEV-56's `leadSide` sentence and PC-CZ1 pairs; round 2: the probe that the ≤ 42 bound names)

- **Old** (the DEV-56 text that this entry changes, quoted):
  - **DEV-56 §1.3 Probe:** "The probe list adds `leadSide`, `czCh` and `czChSide` (ARCH §20.2 R-106 item 9)."
  - **DEV-56 §3.1:** "VP-C3 without the M22 and M23 outputs, and "every dataset for the M17 outputs"; "M24 alert keys" stays;"
  - **DEV-56 §3.2 VP-R6:** "… each class 8 event sits on the engine bar where the shown target's key or "DOL side" changes, and each class 9 event on the bar where the shown target trades through by one tick. Pass: 0 misplacements."
  - **DEV-56 §3.3 VP-H3 (re-pointed):** "the DOL tooltip's tested sentence equals ARCH §20.2 R-106 item 5 ("The nearer liquidity, not a direction call: in testing, price moved toward the nearer level about half the time (E3 H1b) [L4]"), and the tooltip and every alert message carry "Not a trade signal." / "not a trade signal" where R-106 items 5 and 6 put them. Pass: exact match."
  - **DEV-56 P6-S1, M20 class:** "Both are read from the later run's exported counts;"
  - **DEV-56 New X-DOL, third bullet:** "class 8 fires exactly where the shown target's key or side changes, and class 9 exactly where it trades through by one tick."
  - **DEV-56 test 47:** "class 9 and "Reached ✓ [L1]" on the one-tick trade-through bar of the shown target; no time exit" (X-DOL, X-ALERT).
  - **§2.1 D6 (the frozen table row's role, added 2026-12-17):** "FX smoke (costs INCOMPLETE by design)"
  - **DEV-56 P6-S1, "DOL side" class (added 2026-12-17):** "With equal targets, the leading side is the nearer target in ATR (ARCH §8.3). Tick-grid distances that differ give priors that differ by far more than 1e-6, so a `leadSide` difference there is not expected from a correct engine."
  - **DEV-56 P6-S1, planted controls (added 2026-12-17):** "On the same whole files (DEV-55), it must FAIL on the "DOL side" clause with every target agreeing, while the unmodified script passes."
- **New:**
  - **§1.3 Probe:** the probe list adds, besides `leadSide`, `czCh` and `czChSide`:
    - the M20 fields of ARCH §20.2 R-106 item 8: the status code, q10H/q50H/q90H, M_Hg, EM_H, the three k = H ring sizes, the coverage counts and FQS, packed as the S11 parity plots pack them (9 plot counts) or unpacked;
    - `dqCode` as R-106 item 12 packs it: R-73's slots j = 0…5 are price, volatility, chart type, events, volume and feed (chart type takes the slot R-73 gave costs; the feed slot is 0);
    - per side, M06's selected destination with a flag for an object ranked at t−1, and the shown target's trade-through destination (0 when none);
    - M21's K4 gate state and the two Reach values (BUILD_PLAN S16b), so that the S16 milestone can report them NOT RUN;
    - M17's priors `pUp`/`pDn` (the values `leadSide` compares) and M09's `slotMin` (the counter in the volatility words of R-106 item 12) (added 2026-12-17).
    DEV-56's ≤ 42 bound binds only on a probed file compiled on TradingView: the Phase 6 probe of §1.3 (`apex/validation/stress/probes/apex_probe.pine`, not yet written) if it is ever compiled there. The T5 probe that milestone runs append (`apex/APEX_TESTS/phase5/probes/S10_t5_probe.pine`, 387 plot calls) runs on PineTS only, is never compiled on TradingView and has no plot bound. S20's size report gives the Phase 6 probe's plot count once that file exists, never the T5 probe's (amended in place 2026-12-17, round 2: the earlier text, "S20's size report counts the probe against it", did not say which probe).
  - **P6-S1, M20 class:** "Both are read from the later run's probe M20 fields (the three k = H ring sizes and the coverage counts). The transient S11 count plots are not a source once S20 has removed them;". The rest of DEV-56's M20 class stands.
  - **§3.1 VP-C3:** "M24 alert keys" stays. The class 14 key is (14, subsystem j of R-106 item 12, the engine bar time of the transition), so a new transition after a recovery is a new key (amended 2026-12-17; it read "(14, subsystem j of R-106 item 12, state)", which would have suppressed that event). `dqCode` is compared per item 12; SUT-R writes the chart state at j = 2 (0 offline) and no costs state.
  - **§3.2 VP-R6:** "… each class 8 event sits on the engine bar where the shown target's key or "DOL side" changes. Each class 9 event sits on the bar where the shown target of the previous engine bar is traded through by one tick and leaves the live states {4, 5, 6, 11}: a point level's L6 or L7, a zone's Z3 (filled to its midpoint). A bar with only a Z4 crop of the shown zone has no class 9 event. Each class 10, 11 and 12 event sits on a bar where the side's selected event has destination 8 (its object ranked at t−1), 9 and 10 respectively (ARCH §20.2 R-5, R-51, R-92, R-106 item 6). Pass: 0 misplacements."
  - **§3.3 VP-H3** keeps DEV-56's clauses and adds:
    - (a) every target tooltip carries R-94's sentence verbatim: "Draw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another target (a level formed before this chart's first bar), both Draw Scores can differ for up to 500 bars [L1]." Detailed's history-start cell carries it with R-69's Detailed sentence;
    - (b) the cone tooltip carries ARCH §9.2's "past coverage on this chart, not a promise" text, and the range check carries §9.3's detection-limit tooltip, both in decimals;
    - (c) the path-end tooltip has no clause "colour = live qualified state, not a predicted direction";
    - (d) every alert message on a bar whose worst subsystem (R-106 item 12) is not OK ends with that subsystem's words; no message carries the feed's words.
    Pass: exact match.
  - **X-DOL, third bullet:** "class 8 fires exactly where the shown target's key or side changes. Class 9 fires exactly where the shown target of t−1 is traded through by one tick and leaves the live states (L6, L7 or Z3), never on a Z4 crop and at most once per target; the label's "Reached ✓ [L1]" starts on the same bar."
  - **X-ALERT, class 14:** class 14 fires on each engine bar where a subsystem of R-106 item 12 moves from OK or WARMING to DEGRADED or BLOCKED. An event after a recovery is a new transition, not a repeated key. Price and the feed never raise it.
  - **Test 47 "Target reached early"** (S09, S10, S50): "class 9 and "Reached ✓ [L1]" on the bar where the shown target is reached: a point level's one-tick trade-through, or a zone filled to its midpoint. A partial fill moves the zone's near boundary and is not reached. No time exit" (X-DOL, X-ALERT).
  - **§2.1 D6 role (added 2026-12-17):** "FX smoke (no costs subsystem after R-106)".
  - **DEV-56 P6-S1, "DOL side" class (added 2026-12-17):** "With equal targets a `leadSide` difference is unattributed and fails closed, knowingly. It can occur in a correct engine: `pPrior` reads the clamped distance clamp(d, 0.25, 6.0) in every cell, so two targets beyond the same clamp bound have equal priors and no side leads, and a small ATR difference between the runs (the atr14 seed, DEV-50's seed-law class) can move one distance across a clamp bound, or a near tie across the 1e-6 margin. `t5_eval.py` lists every bar where the targets agree and `leadSide` differs, with both runs' atr14, distances and priors (`pUp`/`pDn`), before PC-CZ1 is read (ARCH §20.2 R-106 item 9)."
  - **DEV-56 P6-S1, planted controls (added 2026-12-17):** "On the same whole files (DEV-55), it must FAIL on the "DOL side" clause on the (full, skip 1,009) pair, the only pair whose later start changes `bar_index` parity, with every target agreeing, while the unmodified script passes. The (full, 250) and (full, 1,000) pairs are expected not to detect it; that is recorded and not counted as a miss."
- **Reason:** two verifiers reviewed the R-106 re-plan (commit `4f8e898`). Their findings were checked against the documents and the built `APEX_ULTIMATE.pine` (read only, sha256 `3f8d214d…`):
  - The built confirmed sweep path (`sweepAlert`, L5063-5069) is R-7's `tradedBest` on the shown DOL. DOL_V2_MIGRATION M190 had mapped it to class 10. It fires on the destinations 8, 7, 12 and 11, so a partly filled zone would announce "reached" while it stays the shown target. ARCH §20.2 R-106 item 6 now defines class 9 by R-90's "✓" rule (destinations 7, 8 and 12). Classes 10-12 read M06's one selected event per side (`selTo`, `selRank`, L1133-1134).
  - The S20 clean-up removes the S11 parity plots that the M20 length condition read, and the probe exported no M20 field (the S10 T5 probe has none).
  - R-73 still packed costs at j = 2, the S17 card listed a chart-type subsystem that R-73 lacked, and the built `dqData` merges price with the warm-up. Class 14, the alert suffix and P6-S1's `dqCode` comparison each need one fixed list: R-106 item 12.
  - R-94's disclosure, §9.2's cone tooltip, §9.3's detection-limit tooltip and ARCH §14's data-quality suffix had no carrier in the re-planned cards.
  - No threshold or number is new. W_g, N_cov, 513, 99, the 20-session slot ring, the 5-session slot counter (`SLOT_WARM`), the clamp 0.25-6.0 and R-73's codes are ARCH's or the built file's.
  - **Amended in place 2026-12-17.** The round-1 fix pass was interrupted after this entry was appended. No Phase 6 run had been made, so the entry is corrected in place rather than superseded. The amendment changes: the class 14 key (a key carrying the state would have suppressed a second transition after a recovery); D6's role (R-106 removes the costs subsystem); DEV-56's `leadSide` sentence (false at the clamp of `f_dt`, `APEX_ULTIMATE.pine` L4513-4514, L4552, L5534); PC-CZ1's pairs (T5 pairs the whole-file run with each later start, `repaint_test.mjs` L155-164, so only the skip 1,009 changes parity); the probe fields `pUp`/`pDn` and `slotMin`; and test 47's "near boundary" (the `.pine` tooltip may not carry the bare word "edge", L-WORDS). The round-2 fix pass (2026-12-17) amended it in place once more, for the same reason (still no Phase 6 run), and changed only the sentence on the probe bound, which named no probe.
- **Time:** 2026-12-16T23:10Z; amended in place 2026-12-17T10:05Z and, round 2, 2026-12-17T10:40Z.
- **Results seen:** no Phase 6 run has been made. No Phase 6 test or acceptance criterion of this plan has been evaluated on APEX output, and no alert of classes 8-15 has run (they are first built at S16). The verifiers reviewed documents and the built `.pine`, not results. The only numbers seen are those already disclosed in DEV-56. The 2026-12-17 amendment saw no results either: it rests on the documents, the built `.pine` and `lint_apex.sh` run on a scratch copy of it. The round-2 amendment rests on the documents and a count of the T5 probe's plot calls (387); the alert-rate numbers that round 2 computed belong to DEV-58 and are disclosed there.

### DEV-58 · Alert scope rules built into the class flags: class 8 is announced by the shown target's (side, key) within X-ALERT's 10-bar and 4-of-5 rules; a held-back event of classes 9-15 is counted, not sent late (§1.2 X-ALERT, unchanged; DEV-57's X-DOL and VP-R6; DEV-56's test 41; §1.3 Probe) · heading amended in place 2026-12-17 (DEV-57 does not amend test 41; the Old quotes name their sources)

- **Old** (quoted):
  - **§1.2 X-ALERT** (frozen; DEV-56 kept it with "(classes 8-12: 10 bars). The rest stands."): "≤ 1 bundled `alert()` per bar; no (class, side, key) repeated inside its dedupe scope (classes 8-12: 10 bars; classes 1-2: never for the same `key0`); no class on ≥ 4 of 5 consecutive bars; the provisional alert fires only when opted in and starts with "PROVISIONAL"".
  - **DEV-57 X-DOL, third bullet:** "class 8 fires exactly where the shown target's key or side changes. Class 9 fires exactly where the shown target of t−1 is traded through by one tick and leaves the live states (L6, L7 or Z3), never on a Z4 crop and at most once per target; the label's "Reached ✓ [L1]" starts on the same bar."
  - **DEV-57 §3.2 VP-R6:** "… each class 8 event sits on the engine bar where the shown target's key or "DOL side" changes. Each class 9 event sits on the bar where the shown target of the previous engine bar is traded through by one tick and leaves the live states {4, 5, 6, 11}: a point level's L6 or L7, a zone's Z3 (filled to its midpoint). A bar with only a Z4 crop of the shown zone has no class 9 event. Each class 10, 11 and 12 event sits on a bar where the side's selected event has destination 8 (its object ranked at t−1), 9 and 10 respectively (ARCH §20.2 R-5, R-51, R-92, R-106 item 6). Pass: 0 misplacements."
  - **DEV-56 test 41** "Duplicate alert": "one event per (class, side, key) inside its dedupe scope; one bundled alert per bar; no re-announcement of the same shown target" (X-ALERT, C3a).
- **New:**
  - **X-ALERT** is not changed. Its scopes apply to classes 8-15 and are met by construction (ARCH §20.2 R-106 item 6 as amended 2026-12-17, round 2), counted in engine bars. Engine bars are a subset of chart bars, so a scope met over engine bars is met over chart bars: 10 engine bars span at least 10 chart bars, and 5 consecutive chart bars hold at most 5 consecutive engine bars. The rules are:
    - (R1) a (class, side, key) that fired does not fire again on the next 10 engine bars;
    - (R2) a class that fired on 3 of the previous 4 engine bars does not fire on this one.
    Keys: class 8, the shown target's (side, key) with key = (kind, keyTk, formT) (the T5 probe's "t5 T side" and "t5 T hid"); classes 9-12 and 15, (side, level key); class 13, the event time; class 14, (j, the engine bar time of the transition) (DEV-57).
  - **X-DOL, third bullet:** "class 8 fires on an engine bar exactly when (a) the shown target's (side, key) differs from the last (side, key) class 8 announced, the last one being reset to none on an engine bar with no shown target, (b) that (side, key) did not fire class 8 on the previous 10 engine bars, and (c) class 8 fired on at most 2 of the previous 4 engine bars. A change held back by (b) or (c) is announced on the first later engine bar on which it is still shown and (b) and (c) allow it. Class 9 fires exactly where the shown target of t−1 is traded through by one tick and leaves the live states (L6, L7 or Z3), never on a Z4 crop and at most once per target, except on an engine bar where (R2) holds class 9 back; such an event is not sent later, and the probe's held mask flags it. The label's "Reached ✓ [L1]" starts on the event's bar in either case."
  - **§3.2 VP-R6:** "… each class 8 event sits on an engine bar where (a)-(c) of X-DOL hold, and every engine bar where they hold has a class 8 event. Each class 9 event sits on the bar where the shown target of the previous engine bar is traded through by one tick and leaves the live states {4, 5, 6, 11}: a point level's L6 or L7, a zone's Z3 (filled to its midpoint). A bar with only a Z4 crop of the shown zone has no class 9 event. Each class 10, 11 and 12 event sits on a bar where the side's selected event has destination 8 (its object ranked at t−1), 9 and 10 respectively (ARCH §20.2 R-5, R-51, R-92, R-106 item 6). For classes 9-15, every such bar without its event is flagged held by the probe. Pass: 0 misplacements and 0 unflagged missing events."
  - **Test 41** "Duplicate alert" (S43b, S42, S44, S06, S11; S43 for parity only): "no (class, side, key) repeated on the next 10 engine bars; no class on 4 of 5 consecutive bars; one bundled alert per bar; no class 8 re-announcement of the same shown (side, key) within 10 engine bars" (X-ALERT, X-DOL, C3a).
  - **§1.3 Probe** adds the bar's per-class held mask (beside the alert class bitmask and level key that §1.3 already lists) and class 8's announced (side, key).
- **Reason:** the round-2 verifiers of the R-106 re-plan (findings R2-B1 and V2-B2) showed that the rule "class 8 fires where the shown target's key or side changes" fails X-ALERT. The shown target changes side through R-19's 2-bar hold and changes within a side through the FAST/BALANCED challenger, and it returns to a recently shown key, so the same (side, key) is announced again inside 10 bars and class 8 fires on 4 of 5 bars in stretches (numbers under "Results seen"). X-ALERT is frozen and pre-registered; DEV-56's and DEV-57's X-DOL and VP-R6 texts were written in this re-plan, and no Phase 6 run has been made. This entry therefore keeps X-ALERT and restates the newer texts so that the engine meets X-ALERT by construction:
  - the rules use only X-ALERT's own numbers (10 bars; 4 of 5), so no threshold is new;
  - class 8 is a state ("this is the target shown now"), so a held-back announcement is still true later and is deferred. Classes 9-15 are events of one bar: a late message would misplace the event (VP-R6), so it is dropped, counted and flagged instead;
  - the key, not the object id, decides (the built code compares object ids, `APEX_ULTIMATE.pine` L5592-5603, L5843-5847; S16 replaces that bookkeeping);
  - class 9 does not depend on class 8 (DEV-57), so a deferred class 8 announcement does not move a class 9 event.
  The rules are written into ARCH §20.2 R-106 item 6, the ARCH §14 note and BUILD_PLAN S16, and S16 reports the measured rates. Class 8's default stays ON, as the user chose it (R-106); its rate is raised with the user, not changed here.
- **Time:** 2026-12-17T10:40Z.
- **Results seen:** yes, before this entry was written. No Phase 6 run has been made, and classes 8-15 are first built at S16. The numbers below come from the S10 T5 probe runs already on disk (`apex/APEX_TESTS/phase5/out/S10P_NQ60.json`, NQ 1h, 6,271 bars; `S10P_ES5F.json`, ES 5m, 16,786 bars) and the built v2 alert records in the same files. They are simulations on the probe's shown-target fields ("t5 T hid", "t5 T side"; one probe row per chart bar), not APEX alert output:
  - **the bare rule** (fire whenever the shown (side, key) changes): NQ 1h 2,002 fires (0.319 per bar), 202 five-bar windows with ≥ 4 fires, 297 re-fires of a (side, key) within 10 bars; ES 5m 3,613 (0.215), 89 windows, 525 re-fires. The built v2 "New DOL Target Active" records match these counts (2,002 and 3,613). Of the NQ 1h fires, 1 is the first target, 8 follow a bar with no shown target, 825 are side changes, 1,168 are within-side changes to a new price and 0 are key changes at an unchanged price; 364 announce a (side, key) shown in the previous 10 bars (ES 5m: 1, 12, 1,857, 1,743, 0 and 801);
  - **variants tried** (state-based, the last announced (side, key) reset on a bar with no shown target): R1 only: NQ 1h 1,777 fires, 86 windows, 0 re-fires. R1 + R2, **adopted**: NQ 1h 1,758 fires (0.280 per bar), 0 windows, 0 re-fires, 83 shown targets announced late and 233 never announced (74 of them shown for ≥ 3 bars); ES 5m 3,299 (0.197), 0 windows, 0 re-fires, 215 late, 258 never announced (97 shown for ≥ 3 bars). A 2-bar settle with R1: NQ 1h 1,337 fires, every announcement one bar late, 611 never announced; ES 5m 2,742 and 757: not adopted, because it delays every announcement. R2 only: NQ 1h 1,961 fires, 0 windows, 278 re-fires: fails R1. Five variants were simulated before the choice; the adopted one is the only one tried that meets both rules without delaying an unblocked change;
  - **class 9, approximated** (the shown target of t−1 is absent from its side's near set at t and bar t traded through its price by one tick; the S10 probe has no destination field, which S16b adds): NQ 1h 840 events (0.134 per bar), 11 windows with ≥ 4 in 5; ES 5m 1,445 (0.086), 14 windows. Under R2, 6 events are held back on each file. The built v2 "DOL Target Swept" records (the pre-R-106 rule, Z4 crops included, gated by `lastAnnId`) have 982 events and 48 windows on NQ 1h, 1,857 and 66 on ES 5m; "New iFVG Formed" (class 15's source) 618 and 8, 1,614 and 5.
  The numbers informed only which of these rules to adopt; the adopted rules use X-ALERT's own numbers and nothing else. S16's rate report measures the built alerts on the same files.

### DEV-59 · VP-H3: the strings the 2026-12-17 rulings fix (R-107's tested sentence, R-108's visible "not a trade signal" line, R-109's Draw Score sentence, and the texts of R-110, R-111, R-112 and R-114) (§3.3 VP-H3 as amended by DEV-56 and DEV-57)

- **Old** (quoted):
  - **DEV-56 §3.3 VP-H3 (re-pointed):** "the DOL tooltip's tested sentence equals ARCH §20.2 R-106 item 5 ("The nearer liquidity, not a direction call: in testing, price moved toward the nearer level about half the time (E3 H1b) [L4]"), and the tooltip and every alert message carry "Not a trade signal." / "not a trade signal" where R-106 items 5 and 6 put them. Pass: exact match."
  - **DEV-57 §3.3 VP-H3:** "keeps DEV-56's clauses and adds: (a) every target tooltip carries R-94's sentence verbatim: … (b) the cone tooltip carries ARCH §9.2's "past coverage on this chart, not a promise" text, and the range check carries §9.3's detection-limit tooltip, both in decimals; (c) the path-end tooltip has no clause "colour = live qualified state, not a predicted direction"; (d) every alert message on a bar whose worst subsystem (R-106 item 12) is not OK ends with that subsystem's words; no message carries the feed's words. Pass: exact match."
- **New:** VP-H3 reads as follows. DEV-57's (a), (c) and (d) stand unchanged.
  - **Tested sentence (ARCH §20.2 R-107):** the DOL tooltip's tested sentence equals, verbatim, "The nearer liquidity, not a direction call: in a test on prior-day highs and lows, the day's close moved toward the nearer one about half the time (E3 H1b) [L4]". The sentence it replaces ("… in testing, price moved toward the nearer level about half the time (E3 H1b) [L4]") occurs in no rendered string. The tooltip and every alert message carry "Not a trade signal." / "not a trade signal" where R-106 items 5 and 6 put them.
  - **(b)** as DEV-57. In addition, while the cone is on, the end label's tooltip carries R-110's sentence after §9.2's: "The range is learned from this chart's own history, so charts that load different history can show different ranges [L1]."
  - **(e) Visible line (R-108):** in both looks the DOL label's last visible line is "not a trade signal". In the APEX look it follows line 3 and the status lines. In the Classic look it is the last line of the neon-zone label. The grey no-target label and the non-standard-chart notice do not carry it.
    - Offline: the label-text scan reads the last line of every DOL label on the default run (APEX look) and on V-MAXOBJ (Classic look).
    - On TradingView: the user's phone-width screenshot of the default chart shows the line (BUILD_PLAN S20 user checklist). It stays NOT RUN until the user reports it (§6.3).
  - **(f) Draw Score sentence (R-109):** with <n> the shown Draw Score, the target tooltip's Draw Score sentence equals "Draw Score <n>: this target's reach prior ranks at or above <n> of every 100 leading targets this chart showed over the last 500 bars. The prior is built from distance in ATR and the volatility regime, so this is mostly a distance rank, not a probability or a strength [K2·L4]".
    - While the Draw Score warms up, the label reads "DS — (rank warms up)" and the tooltip has no Draw Score sentence.
    - R-106's sentence ("Draw Score: this level's rank among this chart's recent targets by reach prior; not a probability [K2·L4]") occurs in no rendered string.
  - **(g) Non-standard chart (R-111):** the script holds these strings verbatim and no other non-standard-chart wording:
    - "● non-standard chart: DOL off; use standard candles or bars [L1]" for the grey label;
    - "● non-standard chart: DOL off [L1]" for the chip, the label line and the alert suffix.
    Offline runs read `chart.is_standard` = true, so the display itself is checked by the user's Heikin-Ashi switch (BUILD_PLAN S20). That check stays NOT RUN until the user reports it.
  - **(h) R7 coverage sentence (R-112):** the Detailed history-start cell carries "Session highs and lows before <date> NY are approximate: the platform sent no lower-timeframe bars for them [L1]." It appears exactly on the bars where the probe's `r7From` is after the first bar and sessions are read, and on no other bar. Checked on the V-MAXOBJ runs, which turn every Detailed layer on.
  - **(i) Volume-context tooltip (R-114):** it equals "Volume relative to the median, over the last 20 sessions, of the mean volume per bar in this time-of-day slot (30 minutes; 60 minutes on a 1h chart). On charts below 30 minutes it reads higher early in a slot and lower late in it [L2]."
  - **(j) Header (R-110, EP-10):** the script header's honesty statement contains "no machine-learning model; one on-chart calibration estimator (OE50)".
  - **Pass:** exact match on every clause, and 0 occurrences of the two replaced sentences.
- **Reason:** ARCH §20.2 R-107 to R-112 and R-114 (2026-12-17) fix or add strings that VP-H3 checks. R-107 and R-108 route VP-H3 to the VP owner.
  - R-107 narrows the tested sentence to what E3 H1b tested: prior-day highs and lows, with the day's close as the outcome.
  - R-108 makes the honesty words visible, because tooltips cannot be reached on mobile (ARCH §23.1 R-13).
  - R-109 fixes the Draw Score text that R-106 named but left unwritten.
  - The other clauses check strings that the rulings fix verbatim.
  - No clause of DEV-56 or DEV-57 is removed. Only the tested sentence changes, as R-107 rules. The pass rule stays "exact match".
- **Time:** 2026-12-17T19:47Z.
- **Results seen:** no. No Phase 6 run has been made. The strings come from ARCH §20.2 as written. S16-S18 build them, so the built script renders none of them yet.

### DEV-60 · Claim 1: the §6.2 wording names distance, not liquidity (R-109), and VP-D1 gains a report-only matched random-level arm (V-1) (§6.2, frozen line 423; §3.5 VP-D1)

- **Old** (frozen):
  - **§6.2:** "| "Nearer liquidity in ATR is reached more often; the Draw Score ranks that" | AC-15 |"
  - **§3.5 VP-D1:** "| VP-D1 | "the Draw Score ranks targets by how easily they are reached" (claim 1, K2) | bar-level leading targets of both sides, binned by DS decile; realised O1 rate per decile r_q; Spearman ρ(q, r_q) per dataset; pooled slope of r_q on q with a week-block bootstrap CI | ρ > 0 on every dataset; pooled CI above 0 |"
- **New:**
  - **§6.2:** "| "Levels nearer in ATR are reached more often within H bars than farther ones, as any price at that distance would be; the Draw Score ranks targets by that distance." | AC-15 |". AC-15 is unchanged.
  - **VP-D1:** the procedure and the pass rule are unchanged. A **matched random-level arm** is added, report only:
    - Take each leading target in VP-D1's sample (bar t, side σ, distance d in ATR14, horizon H). Draw five placebo origins t′ without replacement from the same dataset's bars on which the engine ran, in the same volatility tercile and at least H bars from t (seed 20261217).
    - Each placebo level is a level-free price, C_{t′} + σ·d·A_{t′}. Its O1 outcome uses the target's touch rule and horizon.
    - Per DS decile q, report the placebo reach rate r_q^rand and the difference r_q − r_q^rand with a week-block bootstrap CI. Also report Spearman ρ(q, r_q^rand) per dataset.
    - The report states that in the NONE cell the Draw Score is a strictly monotone function of distance (agent 10 RA4 §5), so any price at those distances gives ρ > 0. Only the arm, not ρ, speaks to whether liquidity levels differ from arbitrary prices.
    - The arm has no pass rule. AC-15 is decided by VP-D1's frozen pass rule alone. BUILD_PLAN S19's Debug readout ("displayed targets vs random levels at the same distance") is a display, not this arm.
- **Reason:** R-109 rules the wording of ledger claim 1 and routes §6.2's frozen line 423 to the VP owner. The old row reads as an effect of liquidity, but the evidence supports distance:
  - E3's RAND, a distance-matched random level, differs from BASEown by −0.0035 to +0.0076 Brier, and E6 passes 0 of 42 real-minus-placebo tests (both as R-109 quotes them);
  - agent 10 RA4 (`agents/checks/ra4_geometry_baseline.out.txt` §2-§5) finds that a price with no liquidity at all is reached within 1 pp of p₀ on Gaussian bars, and that the NONE-cell logit is strictly decreasing in d̃ at every H tested.
  V-1 (synthesis §5.4; agent 10 D1, G2, F5; agent 03 D6, U1) adds the arm so that VP-D1's result cannot be read as a liquidity effect. The entry adds a report and changes no pass rule.
- **Time:** 2026-12-17T19:47Z.
- **Results seen:** no Phase 6 result. RA4 is a simulation without any levels. It informed the wording, not a threshold.

### DEV-61 · P6-P1: the W4 grid at the effective W_cal (R-113); a held-out real-stream false-label arm and the K4 release-wording rule (EP-11); each stream's level-error bound (V-11) (§3.4 P6-P1; §6.2 row 4)

- **Old** (frozen):
  - **Falsifier W4:** "**Falsifier W4:** FLR > 2%, or availability = 0 on calibrated 1h streams with ≥ 10,000 bars → re-tune W_cal ∈ {5,000, 10,000, 20,000} and the off-threshold ∈ {0.05, 0.06, 0.07} on seeds 1-500, confirm on seeds 501-1,000; report the number of configurations and PBO (`pbo_cscv`, 16 blocks); a configuration with PBO > 0.5 is rejected. If no configuration passes, K4 stays disabled (Draw Score only)."
  - **Real streams:** "**Real streams (descriptive):** SUT-R on D1-D4 with the outcomes as they are; oracle truth = per-dataset isotonic fit of y on p_disp (in-sample, labelled as such); the same δ injections; streams = start offsets every 2,000 bars. Reported, not decisive (few independent streams)."
  - **§6.2:** "| "PoT(H): x% ± y (calibrated on this chart)" on any chart | AC-11 + that chart's gate ON |"
- **New:**
  - **W4.** The grid values are Custom inputs. Each cell is run and reported at its effective window, W_cal = max(input, 100·H) (ARCH §20.2 R-113).
    - On ARCH's horizon grid the floor binds only at (H, input) = (60, 5,000), (80, ≤ 7,000), (100, ≤ 9,000) and (120, ≤ 11,000).
    - So the 5,000 cell runs as 6,000 / 8,000 / 10,000 / 12,000 at H = 60 / 80 / 100 / 120, and the 10,000 cell runs as 12,000 at H = 120.
    - Cells whose effective (W_cal, off-threshold) coincide are one configuration. They are run once and counted once in the number of configurations and in PBO.
    - The report lists, for every cell, the input, the effective W_cal, W_blk and G.
    - The FLR and availability rules, the seeds, PBO and the "K4 stays disabled" consequence are unchanged.
  - **Real streams.** The frozen descriptive arm stands (in-sample oracle, labelled as such). A **held-out arm** is added, also descriptive:
    - per dataset of D1-D4, the oracle is the isotonic fit of y on p_disp over DEV (the first 70% by time). FLR is scored on TEST (the last 30%), after an embargo of H + 513 bars, with streams = start offsets every 2,000 bars inside TEST;
    - a second oracle is fitted on the other datasets of the same TF group (leave one dataset out) and scored on the left-out dataset;
    - each is reported as FLR_ever with its Wilson interval and the number of streams, labelled "oracle fitted on DEV" or "oracle fitted on other datasets".
  - **Level-error bound per stream (V-11).** For every P6-P1 probe stream, synthetic and real, the report gives ½·c²/E[p(1 − p)] (agent 07 MD1 Part 4), where c is the stream's CITL of p_prior. It stands beside the realised log-loss gain of each calibrator: OE50 as built, and the RT-5 arms of DEV-68.
  - **§6.2** splits the row in two:
    - on the chart: "| "PoT(H): x% ± y (calibrated on this chart)" on any chart | AC-11 + that chart's gate ON |", unchanged. ARCH's on-chart rule (K4 only when `k4On`) is unchanged.
    - in release wording (the user guide, the release notes, the script header and any text outside the chart that states a K4 "%" or calls the displayed values calibrated probabilities): "| a K4 "%" figure, or the statement that the indicator shows calibrated probabilities | AC-11 **and** the held-out real-stream FLR of this entry reported for D1-D4 |". Until both hold, release text describes K4 without a "%" figure.
- **Reason:**
  - **R-113 (CR-4)** changes what a Custom W_cal means. Without this entry the frozen grid would test a 5,000-bar window at H ≥ 60 that the engine never runs. The check `36_APEX_ARCHITECTURE/checks/r113_wcal_floor.py` was re-run for this entry (`python3 -I r113_wcal_floor.py`, 2026-12-17). It prints "rows 1024 all W_blk >= 4H: yes; all B_max <= 253: yes", a minimum G of 24 at (1m, H 5, input 5,000), and the binding pairs listed above. Counting identical configurations once keeps the PBO count honest.
  - **EP-11** (synthesis §5.3; agent 10 D5, F6; agent 07 D2; synthesis X2): the only real-stream evidence for a K4 gate is atlas 13 R8-G's, for a predecessor gate form, graded exploratory. The frozen real-stream arm scores against an in-sample oracle. The held-out arm and the release rule add requirements and remove none.
  - **V-11** (agent 07 decision 15): the bound separates level errors from shape errors.
- **Time:** 2026-12-17T19:47Z.
- **Results seen:** no P6-P1 result exists. The r113 check reads no data. MD1 Part 4 is a formula with a simulation check.

### DEV-62 · Result headers: the build and harness identity, `missing_timeframes`, and no result on an un-gated build (V-15, V-8) (§3.0 VP-0a as amended by DEV-35; §5 item 14)

- **Old** (quoted):
  - **VP-0a, as DEV-35 amended it:** "| VP-0a | prereg hash written; script, data and code SHA-256 recorded, including the harness files `run_pinets.mjs`, `repaint_test.mjs`, `validate.cjs` and `run_stress.mjs` with their commit; PineTS version recorded; any later T4-T7 or C6/C7 run on a different harness hash repeats VP-0c/VP-0d first | file present |"
  - **§5 item 14 (frozen):** "**Reproducibility:** each result quotes the script SHA-256, the data SHA-256, the PineTS version, the Python package versions and the exact command (OT §7.1 rule)."
- **New:**
  - **VP-0a** adds a header that every Phase 6 result carries: the build SHA-256 (`APEX_ULTIMATE.pine`), the harness file hashes, the PineTS and node versions, the data SHA-256, and the run meta's `missing_timeframes` and `unknown_tickers`. The pass adds: `missing_timeframes` = [] and `unknown_tickers` = [] on every result that is read.
  - **Missing timeframe.** A run is NOT RUN with the cause "missing timeframe", never a pass, when its meta lists a missing timeframe, or when it has no `--lower` file on a chart where R7 requests a lower timeframe (k > 1, ARCH §16.1 R7 grid).
    - `t5_eval.py` and `repaint_test.mjs` refuse such a run or label it NOT RUN.
    - One such run is planted as a control and must come out NOT RUN.
  - **Gated builds only.** The build SHA-256 in a header must be that of a commit whose step gate passed before that commit, as STEP_LOG records it. A result on any other build is not read.
  - **§5 item 14** adds the node version, the build SHA-256, the harness file hashes and `missing_timeframes`.
- **Reason:**
  - V-15 (agent 10 D10, F12): a workflow sync commit put un-gated build edits into git, and the gate was re-run only afterwards.
  - V-8 (agent 10 D16, F17): the start-point and prefix verdicts do not check that every requested timeframe was served. Agent 10's RA2-RA5 runs lacked the `--lower` file; RA3L and RA5L re-ran with it.
  - The tooling half goes to BUILD_PLAN S20 as a carried item for `t5_eval.py`, a build tool, and to Phase 6 preparation for `repaint_test.mjs`. The entry adds requirements only.
- **Time:** 2026-12-17T19:47Z.
- **Results seen:** no Phase 6 result. The RA runs are agent 10's audit runs on the S11 build, not this plan's tests.

### DEV-63 · P6-S1 and VP-D7: session-derived fields are compared only inside R7's intrabar coverage (R-112) (§3.4 P6-S1 as amended by DEV-56; §3.5 VP-D7) · amended in place 2026-12-17 (rulings-vp verifier F2: the clause is keyed on k, not on the timeframe)

- **Old** (quoted):
  - **DEV-56, §3.4 P6-S1 pass:** "**§3.4 P6-S1 pass** (as amended by DEV-3, DEV-48, DEV-50, DEV-52…DEV-55 and by this entry):" followed by the clauses for targets, "DOL side", Dist, Draw Score, K4 gate on and Reach, the M20 class and Vol percentile. No clause names R7's intrabar coverage.
  - **§3.5 VP-D7 (frozen):** "| VP-D7 | sessions are exact | session H/L vs SUT-R (and E8's reference) on grid-aligned and non-aligned cells | 0 errors where R7 data exist; "approximate" flag elsewhere |"
- **New:**
  - **P6-S1** (and VP-R3, AC-5 and the milestone gates that DEV-56 binds to it): a session-derived field (session highs and lows, the EXACT/APPROX flag) is compared on a pair only where both runs' `r7From` are at or before the later run's first bar. Otherwise the field is NOT RUN with the cause "R7 coverage", never a pass, and the report gives both `r7From` values (ARCH §20.2 R-112).
    - With `calc_bars_count = 100000`, R7 covers the last ⌊100,000/k⌋ chart bars, where k = chart TF / ltfTf and ltfTf = gcd(chart minutes, the session grid) (ARCH §16.1 R7 grid; §20.2 R-112 as amended in place 2026-12-17). The grid is 30 with the default inputs and 15 with OR15. A custom-session zone whose UTC offset ends in :45, or a session input edited off the :00 / :30 minutes, lowers it further.
    - The clause applies on every pair whose chart has k > 1, whatever the timeframe. R7 is unused, and the clause does not apply, only when ltfTf equals the chart TF (k = 1).
    - A residual is any chart whose ⌊100,000/k⌋ is below the chart bars of the plan it is loaded on (Ultimate 40,000, so k ≥ 3; Basic 5,000, so k ≥ 21). Examples: 45m (k = 3: 33,333); 1h with OR15 (k = 4: 25,000); custom timeframes such as 25m (k = 5: 20,000), 20m with OR15 (k = 4: 25,000), 40m (k = 4: 25,000; with OR15 k = 8: 12,500) and 50m (k = 5: 20,000). With OR15, 2m, 10m and 30m have k = 2 (50,000): inside the coverage on every plan, but the clause still applies.
    - k is computed from the run's inputs (chart TF, the sessions in use, the OR setting, the custom-session zone), never from the timeframe's name.
    - Each P6-S1 report lists k, both runs' `r7From` and the clause's verdict.
  - **VP-D7:** "where R7 data exist" reads "on bars at or after the run's `r7From`, or on every bar of a run whose k = 1 (ltfTf equals the chart TF, k computed from the run's inputs as above)". The pass rule adds two checks:
    - on bars before `r7From`, every session level carries the APPROX flag (0 EXACT bars before `r7From`);
    - DEV-59 (h)'s sentence is present on those bars.
    The report lists `r7From` and the share of bars before it, per file.
- **Reason:** R-112 (EP-9). Without `calc_bars_count`, R7 received as many intrabars as there are chart bars. So the older half of a 1h chart had APPROX session levels, and the boundary moved with the chart's first bar, which is a reload dependence. With the literal 100,000, a residual remains on 1h with OR15 and on 45m on the largest plan. R-112 routes P6-S1 / V-8 to the VP owner. The VP-D7 addition makes "where R7 data exist" checkable. The entry adds checks; NOT RUN never counts as a pass.
- **Time:** 2026-12-17T19:48Z.
- **Results seen:** no. The coverage figures are ⌊100,000/k⌋ (arithmetic) and the plan caps that R-112 quotes from the Pine manual.
- **Amendment in place (2026-12-17, rulings-vp verifier F2):**
  - **Old** (this entry as first written): "That is 50,000 bars on 1h at the default grid (k = 2). The residuals are 1h with OR15 (k = 4: 25,000) and 45m (k = 3: 33,333), both below the Ultimate plan's 40,000 chart bars." · "At 30m and below k = 1, R7 is unused and the clause does not apply." · VP-D7: "…or on every bar where k = 1".
  - **New:** the four P6-S1 sub-bullets above that start "With `calc_bars_count = 100000`", "The clause applies", "A residual is" and "k is computed", and VP-D7's "or on every bar of a run whose k = 1 …".
  - **Reason:** the built rule is ltfMin = gcd(chart minutes, sessGrid), with sessGrid the gcd of 60, the custom zone's offset minutes and every session boundary in use (`APEX_ULTIMATE.pine` L2869-2871, read only; default sessions 0930/1330 New York give 30, OR15's end 0945 gives 15). Under it the old text was false: 30m with OR15 has gcd(30, 15) = 15, so k = 2; 25m has k = 5; 20m with OR15 has k = 4; 40m has k = 4 (k = 8 with OR15); 50m has k = 5. An evaluator using "30m and below" could apply VP-D7's k = 1 branch to a chart with k > 1. The on-chart `r7From` is measured, so the indicator's display was never wrong. The amendment widens where the clause applies and relaxes nothing.
  - **Time:** 2026-12-17T20:10Z.
  - **Results seen:** no Phase 6 result. The k values are arithmetic, k = m / gcd(m, grid) for chart minutes m = 1-60 and grids 60, 30 and 15 (computed for this amendment); the plan bars are ARCH §10.4's.

### DEV-64 · P6-S1: R-68's tolerances are floored at the export quantum (R-119); the frozen reading is reported beside the floored one; each plan file's median ATR14 is declared first (V-6) (§3.4 P6-S1 as amended by DEV-50, DEV-52 and DEV-56)

- **Old** (quoted):
  - **DEV-50, U cause:** "The engine's exported unit must equal the recomputed one (1e-9 relative)."
  - **DEV-50, seed-law class:** "X_F·U_F = X_L·U_L within 1e-9 relative, with U recomputed from OHLC and equal to the exported unit;" "Δ_j = U_L,j − U_F,j satisfies Δ_j = α·Δ_{j−1} within 1e-9·U_F,j …;" "j < n\*, the first later bar with abs(Δ_j) ≤ 1e-9·U_F,j. From n\* on, X is strict."
  - **DEV-52, numerator identity:** "checked on each run as X = abs(P − C)/U within 1e-9·max(1, abs(X)) (the harness tolerance) …"
- **New:**
  - Every R-68 tolerance τ is read as max(τ, E), where E is the first-order bound that ARCH §20.2 R-119 defines: the error that rounding every exported input of the tested expression to q = 1e-10 can produce. `t5_eval.py` computes E per bar.
    - Unit identity: max(1e-9·U, q).
    - Seed law and n\*: max(1e-9·U_F,j, 2q).
    - X (numerator) identity: max(1e-9·max(1, X), q + q·(1 + X)/U).
    - Any other R-68 tolerance uses E as R-119 defines it.
  - `t5_eval.py` reports, per file, the bars where E > τ (the floor binds).
  - **Two readings where the floor binds.** A pair on which the floor binds on any bar is reported under the floored reading and, beside it, under the frozen form. If the frozen form fails there, the pair's verdict is "PASS (floored tolerance only)", never plain PASS. This applies to DEV-54's binding pairs too.
  - **Declared before any small-unit result:**
    - the P6-S1 report first lists, per plan file (D1-D7), the median ATR14 in price units and the share of bars with ATR14 < 0.25. R-119 states that the floor changes nothing on bars with U ≥ 0.25 price units;
    - for reference, agent 10's RA5 measured median ATR14 0.329933 on CL 1h and 0.0014314 on EURUSD 1h (`agents/checks/ra5_startpoint_attribution.out.txt`, (c) lines).
- **Reason:** R-119 (V-6; agent 10 D13, G9, F14). PineTS stores 10 decimals (`Context.precision`), and R-68 itself notes that "Plot exports carry 10 decimals". On EURUSD 1h, RA5 found the seed-law class failing with the reason "exported unit != recomputed" on 146-189 bars per plot, and 3,369 to 4,513 record unit mismatches. Those are false FAILs from rounding, not engine defects.
  - The floor changes nothing wherever τ ≥ E, which R-119 shows on every bar with U ≥ 0.25 price units.
  - The dual reading and the "floored tolerance only" label keep any pass that depends on the floor visible. This follows V-6's "leave binding pairs under the frozen form" as far as R-119 allows.
  - The ATR14 list makes the boundary explicit before any result is read.
- **Time:** 2026-12-17T19:48Z.
- **Results seen:** no Phase 6 result. The RA5 figures are agent 10's audit runs on the S11 build. They motivated R-119; they set no threshold here.

### DEV-65 · P6-S1: no binding run before the EURUSD 1h later-start pairs are replayed and ruled; "indirect P" fails closed; both cases become planted controls (R-120, V-7) (§3.4 P6-S1 as amended by DEV-50, DEV-52 and DEV-56)

- **Old** (quoted):
  - **DEV-50, fail-closed:** "**Fail-closed:** an unrecorded decision or a near-set overflow leaves the disagreement unattributed. A blanket window after T0, a tenure clause, eviction, trim or merge chains, and the episode reading are not causes."
  - **DEV-56, planted controls:** "**Planted controls:** DEV-50's and DEV-53's controls stand, and **PC-CZ1** is added. …"
- **New:**
  - **Precondition.** No binding P6-S1 run (DEV-54's binding pairs) is read until both of these hold:
    1. SUT-R, with the later-start option ECR-1 and M04/M05 decision records, has replayed:
       - the EURUSD 1h +1,000 pair (`EURUSD_1H_1h.csv.gz`). RA5: "DOL Price" unattributed at later bar 172; "Target ▲ price" unattributed at 163 and 172-174; the 2017-06-26 NY AM level has the price set [1.12186] in one run and [1.12186, 1.12197] in the other;
       - the 15m-built EURUSD 1h +2,000 pair (`EURUSD_15M_1h.csv.gz`). RA5L: "DOL Price" unattributed at 567-568.
    2. The architect has ruled between a defect fix and a new cause.
  - **Until then,** R-67's causes W, P, U and S stand as written. An "indirect P" (a pre-start partner that changes a level formed after the later start) is not a cause, so such bars stay unattributed and fail closed.
  - **Planted controls PC-EU1** (the +1,000 pair, later bars 163-174) and **PC-EU2** (the 15m-built +2,000 pair, later bars 567-568) are added as Phase 6 controls on their own files. They are not part of the build's milestone controls (DEV-55).
    - Until the ruling, each must leave its named bars unattributed.
    - After the ruling, each is re-specified by the ruling's text before any binding run, and must give the ruling's verdict.
    - A control that does not behave as specified blocks the P6-S1 verdict (DEV-50, DEV-52).
- **Reason:** R-120 (V-7; agent 10 D14, F15). A ruling without the decision records would guess at the mechanism, and failing closed is the conservative interim. The entry adds a precondition and two controls.
- **Time:** 2026-12-17T19:48Z.
- **Results seen:** no Phase 6 result. The bars come from agent 10's audit runs on the S11 build: `agents/checks/ra5_startpoint_attribution.out.txt` lines 35-36 and 92, and `ra5L_startpoint_attribution.out.txt` line 47.

### DEV-66 · P6-S1 reporting: the pre-results reading beside the amended one, blind adversarial controls, and the side-flip rate (V-4; R-110) (§3.4 P6-S1 as amended by DEV-3, DEV-48, DEV-50 and DEV-52…DEV-56)

- **Old** (quoted):
  - **§3.4 P6-S1 pass (frozen):** "**Pass:** state, marker event, targets, stop and CRR′ agree on ≥ 98% of the last 1,000 bars and disagreements vanish within 2·H bars; Draw Score and "K4 gate on" are identical on the last 1,000 bars (W9)."
  - **DEV-56:** "**§3.4 P6-S1 pass** (as amended by DEV-3, DEV-48, DEV-50, DEV-52…DEV-55 and by this entry): …"
- **New:**
  - **Two readings.** Every P6-S1 result is reported under two rules:
    - (i) the amended rule: DEV-50, DEV-52 to DEV-56 and the entries after them;
    - (ii) the **pre-results rule**: §3.4 with DEV-3, DEV-48 and DEV-49 as they were written, before DEV-50. Under (ii) no disagreement is attributed. Targets and the ATR-unit plots need ≥ 98% agreement on the last 1,000 bars, with every disagreement gone within 2·H bars. Draw Score and "K4 gate on" must be identical, with K4 NOT RUN where DEV-48 and DEV-54 make it so. Plots that DEV-56 struck (state, marker event, stop, CRR′) exist in neither reading.
    - A pair or dataset that passes only under (i) is reported as "PASS (amended rule only)", never plain PASS. AC-5's line in the Phase 6 report quotes both readings.
  - **Blind adversarial controls.** Before the binding run, at least three planted controls are written by a session that has not read `t5_eval.py`, `start_point_check.py` or their tests.
    - That session works from ARCH §20.2 R-67, R-68, R-94 and R-106 items 8-9 and from this plan only, and says so in each control's header.
    - Each control plants a defect that the rules must not excuse, for example a selection that depends on pre-start history through a path the cause list does not name.
    - Their SHA-256 values are recorded in the result header before the evaluator runs on them.
    - Each must FAIL. A blind control that passes is reported as an evaluator gap and blocks a P6-S1 PASS.
  - **Side-flip rate** (ARCH §20.2 R-110 EP-6 gives it to the VP owner). Reported beside P6-S1:
    - the share of bars whose shown side ("DOL side") differs between the full chart and the later-start chart, attributed or not;
    - by TF and later-start depth, on D1-D4 and one D6 EURUSD file;
    - with the count of bars on which the two shown targets lie on opposite sides of price.
    Report only. The figures go to the Phase 7 user guide.
  - R-69's three disclosures are S20 release blockers (R-110 EP-6). A miss is not recorded as a Phase 6 item.
- **Reason:** V-4 (synthesis §5.4; agent 10 D8, D4, F4, G3).
  - RA1 found that four of the nine deviations that amend P6-S1 (DEV-50, DEV-52, DEV-53 and DEV-55) state "Results seen: yes". Rules written after results can fit the evaluator to the data. The pre-results reading beside them, and controls written blind, show how much of a pass depends on those rules.
  - The side-flip rate is the user's measure of R-67's class P (`agents/checks/ra5_startpoint_attribution.out.txt` (a) lines):
    - across the four RA5 pairs, 126 bars had the two DOLs on opposite sides of the close (23 + 43 + 18 + 42), 119 of them attributed;
    - on EURUSD 1h +2,000, 22 such bars at j = 1,274-1,457, all attributed P.
  - The entry adds reports and controls and relaxes no rule.
- **Time:** 2026-12-17T19:48Z.
- **Results seen:** no Phase 6 result. The figures are agent 10's audit runs on the S11 build.

### DEV-67 · DOL-P1, DOL-P2, DOL-P4 and DOL-P5 get VALIDATION_PLAN rows; DOL-P2's estimand is the realised rate at each threshold (R-118, V-2) (§3.5 VP-D6; §3.6)

- **Old** (quoted):
  - **§3.6 (last row, added by DEV-12):** "| RT-11 atlas 11 R10 | atlas 11's CME descriptive statistics … | run on D1 and D2 (report only, non-blocking; no hypothesis test, so no Holm family) | nothing in v1 … |". There are no DOL-P rows.
  - **§3.5 VP-D6 (frozen):** "| VP-D6 | lifecycle bookkeeping matches E6 | shares of rejected / reclaimed / accepted / consumed per TF | inside E6's reported ranges, or the difference explained by the candidate set |"
- **New:**
  - **VP-D6** is also DOL-P5 (APEX_DOL_SPECIFICATION §14: "Per TF, the shares of §6.1 fall inside E6's ranges (BUILD_PLAN S8 acceptance); differences from the candidate set are explained"). The row's text and pass rule are unchanged.
  - Three rows are added to §3.6:

| ID | Question | Status in Phase 6 | What changes if it passes |
|---|---|---|---|
| RT-12 DOL-P1 | cluster stability (DOL §14; merge tolerance 0.10·A and region span 0.75·A are uncalibrated) | run on D1-D4, report only: region-membership churn per 1,000 bars and merge share, by lvr tercile and TF | nothing in v1; a tolerance change needs its own pre-registered rule |
| RT-13 DOL-P2 | Approaching threshold: p₀'s 0.42156·√H vs E6's 0.33·H^0.57 (ARCH §20.2 R-118) | estimand fixed before the run: the realised O1 reach rate of levels whose distance lies within ±0.10 ATR of each threshold, at H = 20 and H = 120, on CME 5m, 15m and 1h. The **blind set** is YM, RTY and CL (D1 1h, D2 5m/15m) and D11 (DEV-70) where it holds them. ES, NQ, NQL and GC series (LD3's series and period) are reported but labelled "not blind" | E6's law is adopted on NONE cells only (DOL §14) and only if its at-threshold rate is closer to 0.5 than p₀'s at **both** H on **each** of 5m, 15m and 1h of the blind set; otherwise p₀'s threshold stays |
| RT-14 DOL-P4 | the 5m PD/PW deficit, E3 R10.4's candidate (DOL §14) | run on fresh data only, before any type term is considered: D11 (DEV-70) or a window classed FRESH by DATA_TOUCH; otherwise NOT RUN | documentation of the deficit; no v1 change |

- **Reason:** R-118 (V-2; agent 03 D2 and §U).
  - LD3 (`00_PROJECT_CONSTITUTION/agents/checks/ld3_p2_estimand.out.txt`) showed that the DOL spec's flagged-set reading ("which threshold's flagged set is reached nearer 0.5") always picks the larger threshold. Its frozen verdict line reads "VERDICT S3: holds (6 of 6 series: the flagged-set rule picks the larger threshold at both H)", with flagged rates 0.641-0.746. That reading cannot test the question, so the estimand moves to the rate at each threshold.
  - The at-threshold rates have already been read on LD3's six series (NQL 5m, NQL 1h, ES 5m, GC 5m, BTC 1h, BTC 15m). E6's threshold was closer to 0.5 on 5 of 6 at H = 20 and on 3 of 6 at H = 120 (the "boundary +-0.10 … closer" fields of the same file, counted here). R-118 therefore requires the run outside LD3's series and period, or the label "not blind". The blind set uses roots LD3 did not read.
  - DOL-P1, P2, P4 and P5 were proposed in the DOL spec (§14, "to be frozen by the validation-plan owner") with no plan row (synthesis V-2). DOL-P3 is S10's behavioural acceptance and stays with BUILD_PLAN.
- **Time:** 2026-12-17T19:52Z.
- **Results seen:** no Phase 6 result. LD3's figures (agent 03's check) motivated the estimand and the blind set. No threshold was chosen from them.

### DEV-68 · Research rows: RT-2 states the engine's merge definition; RT-5 gains two arms; LIQ-E11 range-keyed; FM-X01-X03; the volume items of CR-1 (V-3, V-11, V-13, V-14, CR-1) (§3.6 RT-2, RT-5; new RT-15…RT-20)

- **Old** (quoted, frozen):
  - "| RT-2 LIQ-E3 | EQ cluster strength (C-19) | run (pool reach by eqCount at matched distance) | weight stays 0 in v1; reason-code wording |"
  - "| RT-5 P3/P4 | gated online Platt challenger vs OE50 (C-06) | run on D1-D4 | replaces OE50 only if it wins on DEV and TEST and on fresh data |"
- **New:**
  - **RT-2** adds three things; the pass rule is unchanged.
    - eqCount is counted with the engine's own merge definition (M04/M05 as built, which counts EXACT and INSIDE near-equal pairs as one pool), stated in the report with its tolerance.
    - An optional lineage arm counts relative-equal pairs whose second pivot traded BEYOND the first as a sweep plus a fresh pool, and reports pool reach for both counts.
    - It is run on D1-D4.
  - **RT-5** has three arms on D1-D4, scored on the same O5 probes:
    - (a) OE50 as built (m = 50);
    - (b) the gated online Platt challenger as registered;
    - (c) OE50 with m = 50·deff, where deff = max(1, V/Σp̂(1 − p̂)) is read causally from the same window as the gate (KB15 §8).
    Each arm reports the log-loss cost where the prior is right and the repair where it is wrong, per TF, beside DEV-61's per-stream level-error bound. The replacement rule is unchanged: an arm replaces OE50 only if it wins on DEV and TEST and on fresh data.
  - Rows added to §3.6:

| ID | Question | Status in Phase 6 | What changes if it passes |
|---|---|---|---|
| RT-15 LIQ-E11 / VX-02-4 | is a post-sweep volatility effect more than a large-bar effect? (range-keyed) | MS1's six series (NQL 5m, NQL 1h, ES 5m, GC 5m, BTC 1h, BTC 15m) plus D2 5m. Compare forecast-band coverage and pBase calibration for probes opened within 3 bars of a bar with a large x = TR/A_{t−1} (x deciles), with and without a TR/A_{t−1} term; then test whether a sweep or closed-through indicator adds anything over x | nothing in v1 (σ_eff stays out; LEDGER row 75 OPTIONAL-OFF) |
| RT-16 FM-X01 | are bars the right unit on thin roots? | D7 and D2 1m: O1 reach rates at identical d and H, on thin 1m roots (FM1 share > 1.10 above 50%) vs liquid roots, in bars and in clock-matched horizons. Pass: the bar-matched calibration slope is closer to 1 than the clock-matched one on ≥ 4 of 5 thin roots. With fewer than 5 thin roots in the data: INCONCLUSIVE | documentation; a FAIL reopens ARCH §20.2 R-117 (H stays in chart bars until then) |
| RT-17 FM-X02 | first-bar FVG share on cash-index charts | needs cash-index bars: NOT RUN offline (no cash-index data in §2.1). Prediction registered: ≥ 2× the share on the futures chart of the same index | documentation |
| RT-18 FM-X03 | does the engine rank a pool at a limit price? | no limit day in the offline data: NOT RUN offline; a TradingView replay of 2020-03 or 2024-08-05 by the user. Pass: no pool at the limit price ranked as the best target | an `ADMIN_LIMIT` tag stays RESEARCH-ONLY |
| RT-19 VX-08-5 | breakout volume on a time hold-out (KB11) | D5 (after 2026-04-15), with D5's DATA_TOUCH class stated, then replicated on D11 (DEV-70) | nothing in v1 (VX-08-1 failed) |
| RT-20 VX-08-4b | VWAP band coverage on ES | D2 ES 1m, the same procedure as N1's NQ run | documentation; no v1 change |

- **Reason:**
  - **V-3** (agent 03 D1): LD2 (`agents/03_LIQUIDITY_DOL_RESEARCH.md` §E, the LD2 table) found that 39.4% of relative-equal pairs, pooled, traded BEYOND the first pivot (0.341-0.448 by series). How the engine counts them changes eqCount.
  - **V-11** (agent 07 dec. 14): MD1 Part 3 measured OE50's cost where the prior is right falling from 1.7-3.2% to 0.08-0.37% at deff 10 with m = 50·deff (agent 07 dec. 14, quoting MD1).
  - **V-14** (agent 02 §I): MS1 (`agents/02_MARKET_MICROSTRUCTURE.md`, MS1 table) found the post-sweep burst ≈ 1 after matching on the sweep bar's own range on 4 of 6 series, so the test must be keyed on range.
  - **V-13** (agent 01 §16): FM1 (`checks/fm1_bar_clock_horizon.out.txt` line 63) counts 10 of 57 roots on 1m with share > 1.10 above 50%. So FM-X01 has enough thin roots on 1m.
  - **CR-1**: KB11 lists VX-08-5 as its only open test and records that ES band coverage was not run (`11_VOLUME_ANALYSIS/VOLUME_ANALYSIS.md` lines 639, 821, 1064-1066). CR-1's Pine part (`ta.vwap` parity, `array.median`'s na behaviour) belongs to the Pine engineer, not to this plan.
  - Every row is report-only or non-blocking, and no existing rule is relaxed.
- **Time:** 2026-12-17T19:52Z.
- **Results seen:** no Phase 6 result. LD2, MD1, MS1 and FM1 are the agents' checks; they set no threshold here.

### DEV-69 · Reporting splits, the finite-sample cone reference, interval-forecast tests, a prequential σ-scale arm and VR1 on 15m (V-9, V-10, V-12, CR-2, CR-3) (§3.4 P6-F1; §3.5 VP-D2, VP-D3, VP-D4, VP-D12; §3.7)

- **Old** (quoted, frozen):
  - **VP-D2:** "| VP-D2 | the frozen prior is what the research said (K3) | CITL, slope and ECE of p_prior on O5 probes per dataset, tercile and session; … |"
  - **VP-D3:** "| VP-D3 | OE50 helps where the prior is p₀ | log loss of p_disp vs p_prior on O5 | report (E4: small gain without a validated surface; 0.3-1.3% cost with a good prior) |"
  - **VP-D4:** "… live self-check coverage ĉ per dataset, H ∈ {20, 60, 120}, tercile, NORMAL vs PROVISIONAL; Wilson on n_eff | W5: ĉ ≥ 0.74 at n_eff ≥ 25, else relabel "≈ x% observed"; …"
  - **VP-D12:** "| VP-D12 | first-touch geometry stays K3 (claim 10) | calibration of P↑ against O2a and of "neither within H" | report only; never K4 in v1 |"
  - **P6-F1 pass:** "abs(ĉ_interp(H) − 0.80) ≤ 0.02 **and** abs(ĉ_interp − ĉ_anchor) ≤ 0.01 on the same origins, for each H …"
  - **§3.7:** "… O6 interval coverage by H and tercile; …"
- **New** (each item adds a report; every pass rule above is unchanged):
  - **V-9 splits:**
    - **VP-D2** is also reported by distance bucket, with d ≥ 3 ATR as its own bucket.
    - **VP-D3** is reported per OE50 bucket (the buckets of MATH F-49).
    - **NONE-cell probes on CME 1h** (D1, D3 1h) are reported by UTC hour of origin and by F-49's four session buckets (Asia, London, NY, other), with whether clause (e′) of the K4 gate keeps K4 off while an hour bias persists.
    - **The shipped prior's calibration** is reported by vState and by g, with the RESEARCH cell and p₀ apart.
    - **VP-D4** adds cone coverage by the origin's time-of-day slot on CME 5m, 15m and 1h, beside the tercile split.
  - **CR-3:** before the vState/g split is read, agent 06's VR1 (`00_PROJECT_CONSTITUTION/agents/checks/vr1_vol_state_objects.py`) is run on 15m: ES, CL and GC 15m (D2) and NQL 15m (D3). The output is filed beside VR1's 5m and 1h rows.
  - **V-10 (finite-sample reference):**
    - P6-F1 and VP-D4 also report the finite-sample expectation of a correct Hazen [q10, q90] band, 0.8c/(c + 1), with c the number of effective reference windows stated. It is 0.769 at c = 25 and 0.776 at c = 33 (computed here from the formula; agent 05 §11 lists 0.777 at c = 33 from F-chk Part 1).
    - A P6-F1 miss of the first clause whose ĉ lies within 0.02 of 0.8c/(c + 1) is labelled "consistent with the finite-sample expectation". It stays a miss, is never reported as PASS, and is routed by P6-F1's frozen Fail text.
    - The second clause (abs(ĉ_interp − ĉ_anchor) ≤ 0.01) does not depend on c.
  - **V-12 (interval-forecast tests, §3.7 O6, offline only):** on non-overlapping origins (every H bars, so the indicator sequence is not autocorrelated by construction), for each dataset, H and tercile, the report adds:
    - Kupiec's proportion-of-failures likelihood ratio for the 80% band (against 0.20 and against 1 − 0.8c/(c + 1));
    - Christoffersen's independence and conditional-coverage likelihood ratios;
    - the CRPS of the ring's empirical distribution, beside the same score for the pooled ring (no tercile split). This is computed where SUT-R's M20 records hold the ring's values and is otherwise NOT RUN for that dataset.
    These are report only, with no pass rule, and no engine change.
  - **CR-2 (VP-D12 arm, report only):** a prequential per-chart σ scale for F-34's race. c_t is refitted at each origin from the races resolved before t on the same chart (expanding window, at least 200 resolved races before the first use). The arm reports the calibration of P↑ and of "neither within H" with F-34(c_t) beside F-34(0.625).
- **Reason:**
  - **V-9:**
    - QM1's Q8 lines (`agents/checks/qm1_fallback_prior.out.txt`) show that on CME 1h at H = 20, origins at 00-11 UTC touch at d = 2 7.2-13.3 pp above p₀, while origins at 12-23 UTC are within −1.8 to +2.3 pp (agent 05 §0, finding 4). OE50 averages over hours, so it cannot repair this.
    - Agent 05 D3 proposes the NONE-cell hour audit.
    - Agent 06 decisions 15-16 ask for the vState/g split and the time-of-day cone split. They cite E4 §6.2 (a ±4-8 pp state bias) and VR1, which finds vState and g are different states intraday.
  - **CR-3:** VR1 ran ES, NQL, CL and GC 5m, ES and NQL 1h, and BTC 1h only (its job list, lines 275-278). Agent 06 states "15m was not run, so the RESEARCH cell's own TF (≤ 15m) is bracketed by 5m and 1h, not measured" (line 779).
  - **V-10:** agent 05 D7 says that offline pooled tests with large n against 0.80 "will flag a correct cone". Changing P6-F1's centre would relax a frozen rule, so the reference is reported beside it instead. VP W5's 0.74 floor is already compatible (agent 05 D11).
  - **V-12:** agent 07 decision 16 (KB20 §0 row 10; Kupiec 1995, Christoffersen 1998).
  - **CR-2:** PM1 (`agents/checks/pm1_range_choice_race.out.txt` line 76) found 12 of 30 cells with an F-34(c) slope CI excluding 1, and per-chart scales of 0.77-1.23 fitted in sample (synthesis CR-2). A prequential fit is the out-of-sample version.
- **Time:** 2026-12-17T19:53Z.
- **Results seen:** no Phase 6 result. QM1, VR1, PM1 and F-chk are the agents' checks; they set no threshold here.

### DEV-70 · Forward holdout D11 (cut date 2026-12-16); the knowledge-base scan root in VP-0b; R-114's per-bar-slot marking (V-5, CR-5, R-114) (§2.1, §2.2, §3.5 VP-D2, VP-D4)

- **Old** (quoted, frozen):
  - **§2.1, last row:** "| D10 | E1 cone datasets (CME 5m/1h, BTC 1h, NQL) | E1 | P6-F1 |"
  - **§2.2:** "**Consequence:** a positive marker verdict (BEATS) or any re-tuned parameter must replicate on D5 and on BTC after 2025-01-07 (if still fresh after VP-0) before wording changes. No CME 1h/5m fresh data exists offline beyond D5 (AI-V8)."
  - **§2.2 VP-0 audit:** "… writes `apex/APEX_TESTS/phase6/DATA_TOUCH.md`. A window counts as fresh for Phase 6 only if no design decision was fitted on it. …"
- **New:**
  - **§2.1 adds D11 (forward holdout):**
    - bars with open time at or after 2026-12-17 00:00 UTC (cut date 2026-12-16), from any export the user supplies, on any instrument and TF;
    - class FRESH by declaration, because no design decision can have been fitted on bars that did not exist at the cut;
    - each D11 file is recorded with its SHA-256 and its first and last bar times before any statistic is computed on it.
  - **§2.2:**
    - VP-D2 and VP-D4 run on D11 before any wording upgrade (any change of a K-level or of a release sentence that cites VP-D2 or VP-D4).
    - The existing replication rule (D5 and BTC after 2025-01-07) stands unchanged and is in addition to this.
    - With no D11 file, the D11 rows are NOT RUN and no wording upgrade can be made.
  - **VP-0b scope:** DATA_TOUCH's scan now includes `apex/APEX_KNOWLEDGE_BASE/` (CR-5). This covers the LD, QM, MS, FM, PM, VR, MD and RA checks of the agents' documents. The re-run (DATA_TOUCH §8, 2026-12-17) gave:

    | Quantity | Before | After |
    |---|---|---|
    | files scanned | 689 | 734 |
    | candidate-fresh readers | 147 | 160 |
    | unresolved readers | 75 | 75 |
    | uncovered pairs | 0 | 0 |
    | bad tags | — | 0 |
    | exit code | 1 | 1 |

    Window classes are unchanged. The non-zero exit comes from the 75 unresolved pre-existing readers, and stays with the audit owner.
    A re-run at commit time (about 20:00 UTC) scanned 735 files and found 161 candidate-fresh readers, 76 of them unresolved. The extra reader is `apex/APEX_TESTS/phase5/behavioural/S12.sh`, a build-workflow file added in the meantime, which reaches only the data-lab id `BTC` (DATA_TOUCH §8).
  - **X-SIL** rests on one judgment, recorded here: agent 01's FM1 reads only the time and volume columns, so it is counted as DESCRIPTIVE on X-SIL. A reader who counts its support for R-117's wording as a design decision would make X-SIL FITTED. No plan dataset depends on X-SIL.
  - **R-114:** any THIN or RVOL rate from atlas 08, E10 or KB11 quoted in a Phase 6 report is marked "(per-bar slots)". A search of this plan found no such rate quoted. Test 1 and DEV-20 name only the flag "THIN flag (RVOL ≤ 0.3)".
- **Reason:**
  - **V-5** (agent 10 D9, F2, F10): everything offline is design-in-sample except D5 and possibly BTC after 2025-01-07. A dated forward cut is the only window that is fresh by construction.
  - **CR-5:** the agents' check scripts read plan data from outside DATA_TOUCH's scan roots, so a fitted reading could have gone unrecorded. The re-run shows it did not change any window's class.
  - **R-114** routes the marking to the VP owner.
- **Time:** 2026-12-17T19:53Z.
- **Results seen:** no Phase 6 result. The DATA_TOUCH counts are VP-0b's audit of the code (which scripts read which windows), not an APEX statistic.

### DEV-71 · Class 8 defaults OFF by user decision (EP-5): DEV-58's sentence updated; the class 8 assertions read on runs with class 8 on (DEV-58; §4.1 V-ALERTS)

- **Old** (quoted, DEV-58): "Class 8's default stays ON, as the user chose it (R-106); its rate is raised with the user, not changed here."
- **New:**
  - Class 8 ("New DOL target") defaults **OFF**, by the user's decision of 2026-12-17 (ARCH top, "Binding user decision (2026-12-17, about 19:00 UTC; synthesis EP-5)"; R-106 amendment; commit `c68a897`). Its toggle stays available, and class 9 and every other class keep their defaults.
  - The class 8 assertions (DEV-57's X-DOL third bullet and VP-R6, DEV-56's test 41 and DEV-58's rules) are read on V-ALERTS runs (all alert toggles ON) and on any run with class 8 switched on. On default runs, X-ALERT additionally asserts 0 class 8 messages.
  - No rate and no rule of DEV-58 changes.
- **Reason:** the user made this decision. This entry records it in the plan, and the validation-plan owner does not decide it. DEV-58 measured 0.280 class 8 fires per bar on NQ 1h and 0.197 on ES 5m (the figures the ARCH record quotes), and the user was asked on that evidence.
- **Time:** 2026-12-17T19:53Z.
- **Results seen:** no Phase 6 result. DEV-58's rates are simulator measurements of the alert rules, quoted by ARCH.

### DEV-72 · How the labelled verdicts count: "PASS (floored tolerance only)" (DEV-64) and "PASS (amended rule only)" (DEV-66) in P6-S1, VP-R3, AC-5 and the S16 and S20 milestone gates (rulings-vp verifier F3) (DEV-64; DEV-66; §6.1 AC-5)

- **Old** (quoted):
  - **DEV-64:** "If the frozen form fails there, the pair's verdict is "PASS (floored tolerance only)", never plain PASS. This applies to DEV-54's binding pairs too."
  - **DEV-66:** "A pair or dataset that passes only under (i) is reported as "PASS (amended rule only)", never plain PASS. AC-5's line in the Phase 6 report quotes both readings."
  - **§6.1 AC-5 (frozen):** "| AC-5 | start-point parity | P6-S1 | yes | fix the bounded-window implementation (W9) |"
  - Neither entry says whether its label passes P6-S1, VP-R3, AC-5 or a milestone gate that DEV-56 binds to P6-S1 ("The same rule binds VP-R3 (= P6-S1), AC-5 and the BUILD_PLAN milestone gate after **S9, S16 and S20**").
- **New:** one rule per label, fixed before any Phase 6 result:

  | Label | P6-S1 and VP-R3 (= P6-S1) | BUILD_PLAN milestone gates after S16 and S20 | AC-5 (release gate) |
  |---|---|---|---|
  | "PASS (floored tolerance only)" (DEV-64) | counts as a pass | counts as a pass | counts as a pass |
  | "PASS (amended rule only)" (DEV-66) | counts as a pass | counts as a pass | counts only with the user's recorded acceptance; without it, AC-5 = FAIL |

  - **Floored label, condition.** It counts only where DEV-64's declarations (each plan file's median ATR14 and its share of bars with ATR14 < 0.25) were written before the result, and the report lists, per file, the bars where the floor binds. Without both, the label counts as FAIL in every column. A frozen-form failure on a bar where E ≤ τ is a failure under both readings, so it never carries this label.
  - **Amended label, the acceptance.** The user is asked after the Phase 6 report is written, with both readings and the list of pairs that pass only under (i) in front of them. The answer is recorded as a dated line in the Phase 6 report that quotes it. Nobody else can give it. Until it is recorded, AC-5 = FAIL and no §6.2 wording row that cites AC-5 may be used.
  - **Both labels on one pair:** the amended label's column applies.
  - **Quoting.** A labelled pass keeps its label in every verdict line that it feeds, with the number of labelled pairs, for example "P6-S1: PASS (floored tolerance only on 3 pairs)". It is never rewritten as plain PASS.
  - **Unchanged:** DEV-56's "PASS (M20 NOT RUN)" keeps its own rule, and NOT RUN is never a pass. The S9 milestone ran before these labels existed and is not re-read.
- **Reason:** verifier F3. As written, whether AC-5 passes with labelled pairs was left open and could have been settled after the results were seen, which defeats the pre-registration that DEV-64 and DEV-66 add.
  - **Floored:** DEV-64 already makes max(τ, E) the rule ("Every R-68 tolerance τ is read as max(τ, E)"). R-119 shows that where the label arises the frozen τ is below what the 10-decimal export can resolve, so failing there fails the rounding, not the engine. The label keeps the dependence visible.
  - **Amended:** DEV-66 records that four of the amending entries (DEV-50, DEV-52, DEV-53 and DEV-55) state "Results seen: yes". P6-S1 and the build's milestone gates test the engine under the plan's binding rule, so they count the pass. AC-5 backs a release sentence (§6.2, "Confirmed values do not change on later bars (tested offline: prefix, reload, start-point, …)"), so a pass that exists only under rules written after results needs the user's acceptance. This tightens AC-5 and relaxes nothing.
- **Time:** 2026-12-17T20:12Z.
- **Results seen:** no Phase 6 result. Neither label has been reported by any run: a search of `apex/APEX_TESTS/phase5/` for "floored tolerance only" and "amended rule only" finds nothing (2026-12-17).

### DEV-73 · The shown-target hold and the one-tick zone reach (ARCH §20.2 R-142…R-149): X-DOL, VP-R6 and tests 31, 35, 36, 47 restated; new X-HOLD; report-only hold rows; the P6-S1 "hold phase" cause (§1.2 X-DOL as amended by DEV-56 and DEV-58; §3.2 VP-R6 as amended by DEV-58; §4.3-§4.8 tests as re-pointed by DEV-56; §3.4 P6-S1; §3.6)

- **Old** (quoted):
  - **DEV-56 X-DOL, first bullet:** "on every engine bar, "DOL side" equals R-19's hold replayed from the probe's `leadSide` and the target presence;"
  - **DEV-58 X-DOL, third bullet (part):** "Class 9 fires exactly where the shown target of t−1 is traded through by one tick and leaves the live states (L6, L7 or Z3), never on a Z4 crop and at most once per target, except on an engine bar where (R2) holds class 9 back;"
  - **DEV-58 §3.2 VP-R6 (part):** "Each class 9 event sits on the bar where the shown target of the previous engine bar is traded through by one tick and leaves the live states {4, 5, 6, 11}: a point level's L6 or L7, a zone's Z3 (filled to its midpoint). A bar with only a Z4 crop of the shown zone has no class 9 event."
  - **DEV-56 tests:** 31 "equal priors → no leading side; the shown DOL keeps its side while its T exists (R-19)"; 35 "no storms: "DOL side" changes only through R-19's hold"; 36 "the shown target ends at its terminal event with its cause code; the other side takes over through R-19's hold"; 47 "class 9 and "Reached ✓ [L1]" on the one-tick trade-through bar of the shown target; no time exit".
- **New:**
  - **X-DOL, first bullet:** "on every engine bar, the shown (side, key) and "DOL side" equal ARCH §20.2 R-142's hold replayed from the probe's R-148 fields (the replay reads the exported priors and never recomputes a distance);"
  - **X-DOL, class 9 sentence:** "Class 9 fires exactly where the shown target of t−1 is traded through by one tick of its near price as of t−1 (a point level's L6 or L7; a zone's first entry, Z3 or Z4), at most once per hold, except on an engine bar where (R2) holds class 9 back;" the rest of DEV-58's bullet stands. The label's outcome line "previous: … reached ✓ [L1]" (R-147) replaces "Reached ✓ [L1]" and starts on the event's bar.
  - **VP-R6, class 9 part:** "Each class 9 event sits on the bar where the shown target of the previous engine bar is traded through by one tick of its near price as of t−1: a point level's L6 or L7, a zone's first entry (Z3 or Z4). A later Z4 crop or the Z3 delivery of a zone already reached in that hold has no class 9 event." The class 8 and classes 10-15 parts stand.
  - **New X-HOLD** (S17 and Phase 6; SUT-R equal once R-148's follow-up is done): every change of the shown target carries a cause 1-5 (first, reached, removed, left the band, replaced) and none is unexplained; a cause-5 change sits on the last of N_hold consecutive engine bars on which the best other target's `pPrior` ≥ `pPrior` of the shown target + 0.20 (N_hold = ⌈H/5⌉ BALANCED, ⌈H/10⌉ FAST); no N_hold consecutive engine bars hold two cause-5 changes; the hold reads no DS, K4, HTF, structure or trend value.
  - **Tests:** 31 "equal priors → no leading side; a held target stays shown, and a new hold with no leading side takes the T with the smaller raw d (R-142)"; 35 "no storms: "DOL side" changes only with a change of the shown target under R-142 (X-HOLD)"; 36 "the shown target ends at its terminal event with its cause code; a new hold starts on T of `leadSide` (R-142)"; 47 "class 9 and the outcome line "previous: … reached ✓ [L1]" on the bar of the first one-tick trade-through of the shown target's near price, zones included (R-144); no time exit". Test 48 ("a live in-band target stays shown with no time expiry") stands: R-142 has no expiry.
  - **§3.6, new row** (report only, non-blocking; no hypothesis test, so no Holm family):

| ID | Question | Status in Phase 6 | What changes if it passes |
|---|---|---|---|
| RT-21 DOL-H | how often the shown DOL changes and how often it is reached while shown, under R-142 and under R-19 (the S16 rule), both in SUT-R | run on D1-D4 and D11 (DEV-70) per TF and per H of the style: changes per 100 engine bars, reached while shown, abandoned then reached within H of its start, ping-pong (a key shown again within 10 bars), cause shares, with ARCH R-149's synthetic values beside them; D1-D4 labelled design-in-sample (DATA_TOUCH §5 item 1) | nothing in v1; any change of Δ_hold 0.20 or N_hold needs its own pre-registered rule and a FRESH window |

  - **§3.4 P6-S1:** a shown-target disagreement between a full and a later-start run is attributed to "hold phase (R-142)" only under ARCH §20.2 R-148's three conditions; otherwise it is unattributed. The planted control PC-HOLD1 (`hCh` off by one on one bar of the later-start run) joins the controls that run first and must FAIL. Until SUT-R implements R-142, R-144 and R-146 (R-148), the shown-target fields of P6-S1 and VP-R6 are NOT RUN with the cause "SUT-R hold pending", never a pass. DEV-66's side-flip report is computed under R-142.
- **Reason:** ARCH §20.2 R-142…R-149 (the user's NQ 5m complaint of 2026-12-18 on the S11 file: targets "never reached" and "keep changing"; a high-confidence-only filter was refused).
  - Under R-19 the shown side is the nearer side held for 2 engine bars, and any nearer level replaces T_σ after 2 bars. On synthetic zero-drift 5m walks run through SUT-R (`36_APEX_ARCHITECTURE/checks/r142_dol_hold_sim.out.txt`) the shown target changed 23.9 times per 100 engine bars and only 0.444 of shown targets were reached while shown, although 0.755 were traded through within H = 60 bars of first being shown. Replaying R-142 on the same near sets gives 7.8 changes and 0.687.
  - The old class 9 zone rule (midpoint, Z3) disagreed with O1, the distance and the rank, which all use the near edge; 0.243 of zone targets were entered while shown and kept with a moved edge.
  - The new texts restate the rules in the engine's terms; X-ALERT and its numbers are unchanged, and no threshold of this plan is relaxed. The S17 gates of R-149 are build gates on generated data, not plan statistics; RT-21 is report only, so no real-data rate can tune Δ_hold or N_hold in Phase 6.
- **Time:** 2026-12-18T18:30Z.
- **Results seen:** no Phase 6 result and no D1-D10 window read. The synthetic replay above (generated data, DATA_TOUCH §5 item 4) chose Δ_hold and N_hold. The real-data figure cited in ARCH R-142's intro (ES 5m shown (side, key) changing on 0.215 of bars, 22% returns within 10 bars) is DEV-58's, already disclosed there and not recomputed.

### DEV-74 · DEV-73 revised after review: the hold counts N_CH bars; a reached target is never shown again; the replay recomputes what it checks; RT-21 gains per-bar columns; new RT-22 (HTF opposition, report only) (DEV-73; ARCH §20.2 R-142, R-144, R-145, R-148, R-149 as revised 2026-12-18)

- **Old** (quoted, DEV-73):
  - **X-DOL, first bullet:** "on every engine bar, the shown (side, key) and "DOL side" equal ARCH §20.2 R-142's hold replayed from the probe's R-148 fields (the replay reads the exported priors and never recomputes a distance);"
  - **X-DOL, class 9 sentence (part):** "… (a point level's L6 or L7; a zone's first entry, Z3 or Z4), at most once per hold, …"
  - **New X-HOLD (part):** "(N_hold = ⌈H/5⌉ BALANCED, ⌈H/10⌉ FAST)"
  - **Test 47 (part):** "class 9 and the outcome line "previous: … reached ✓ [L1]" on the bar of the first one-tick trade-through of the shown target's near price, zones included (R-144)"
  - **RT-21 (Phase 6 status, part):** "changes per 100 engine bars, reached while shown, abandoned then reached within H of its start, ping-pong (a key shown again within 10 bars), cause shares"
  - **§3.4 P6-S1 (part):** "Until SUT-R implements R-142, R-144 and R-146 (R-148), the shown-target fields of P6-S1 and VP-R6 are NOT RUN with the cause "SUT-R hold pending", never a pass."
- **New:**
  - **X-DOL, first bullet:** "on every engine bar, the shown (side, key) and "DOL side" equal ARCH §20.2 R-142's hold replayed by `dol_hold_eval.py` replay (i): step 1 recomputed from OHLC and the exported `dolP1` on the tick grid, the candidates from the T₊/T₋ keys and the replay's own `dolHit` set, and every compared `pPrior` recomputed from the exported d, H, `priorCell` and lvr; `hCh`, `dolWhy`, the flag events and the exported rival are compared, never taken as inputs;"
  - **X-DOL, class 9 sentence (part):** "… (a point level's L6 or L7; a zone's first entry, Z3 or Z4; compared on the tick grid, equality not a hit), at most once per object (R-144's `dolHit`), …"; the rest of DEV-73's sentence stands.
  - **X-HOLD (part):** "(N_hold = N_CH: 2 BALANCED, 1 FAST)", and it gains: "an object whose hold ended as reached never starts a hold or counts as a rival again; on at most N_hold − 1 consecutive engine bars is the shown target's `pPrior` 0.20 or more below the best candidate's".
  - **Test 47 (part):** "class 9 and the outcome line "previous: … reached ✓ [L1]" on the bar of the first one-tick trade-through of the shown target's near price, zones included, and never again for that object (R-144)".
  - **RT-21 (Phase 6 status, part):** "changes per 100 engine bars, per-bar reach within H (the shown target of an engine bar traded through within the next H bars), the share of bars on which a candidate's `pPrior` is ≥ the shown target's + 0.20, the mean prior shortfall, reached while shown, abandoned then reached within H of its start, ping-pong (the same R-148 key (kind, keyTk, formT) starting a hold within 10 engine bars of an earlier start), cause shares"; the rest of RT-21 stands.
  - **§3.4 P6-S1 (part):** the sentence stands, and "SUT-R implements" means: SUT-R's own hold agrees on every engine bar with `dol_hold_eval.py` replay (i) run on SUT-R's R-148 fields. `36_APEX_ARCHITECTURE/checks/r142_dol_hold_sim.py` is evidence for the parameter choice only and is not a parity oracle.
  - **§3.6, new row** (report only, non-blocking; no hypothesis test, so no Holm family):

| ID | Question | Status in Phase 6 | What changes if it passes |
|---|---|---|---|
| RT-22 DOL-HTF | on 5m charts with the D, 4H and 1H bias rows, is a shown target whose side at least 2 of the 3 rows oppose reached within H less often than one not opposed, at the same distance? | run on D1-D4 and D11 (DEV-70), 5m only, SUT-R: reach within H of the shown target, opposed (≥ 2 of 3 rows) vs not, matched on d in 0.5-ATR bins, with a block-bootstrap CI; D1-D4 labelled design-in-sample (DATA_TOUCH §5 item 1) | nothing in v1 (ARCH R-145: no weight without a passed pre-registered test); a gap would only route a pre-registered test on a FRESH window |

- **Reason:** two independent reviews of ARCH R-142…R-149 (commit fc6e09e), re-run on the revised `checks/r142_dol_hold_sim.py` (synthetic walks only, SUT-R's own keys and priors):
  - the first hold (Δ 0.20 for ⌈H/5⌉ = 12 bars at H = 60) raised "reached while shown" only by holding longer. The target shown on an engine bar was traded through within H on 0.596 of bars, against 0.745 under R-19, and a candidate at least 0.20 more likely was available on 0.357 of bars. R-142 now holds for N_CH bars: 14.7 changes per 100 engine bars (R-19 23.9), per-bar reach 0.699, that share 0.094;
  - a reached zone, cropped outward by Z4, stayed T of its side and was shown again on the same bar (ping-pong by key 0.141 against DEV-73's figure of 0.001, which keyed on price);
  - the plan's replay read the engine's own rival and priors, so a wrong `pPrior(dolLv)` or a wrong constant could pass; the rates cannot catch a wrong constant, so S17 adds planted controls PC-HOLD2-PC-HOLD7 (ARCH R-149);
  - R-145's evidence covered D/4H on 1H charts and 1H/15m on 5m charts, not D/4H/1H on 5m; RT-22 reports that case without giving it a weight.
  - No threshold of this plan is relaxed: X-DOL, X-HOLD and test 47 become stricter, RT-21 and RT-22 are report only, and P6-S1's NOT RUN cause stands.
- **Time:** 2026-12-18T19:05Z.
- **Results seen:** no Phase 6 result and no D1-D10 window read. The values above come from generated walks (DATA_TOUCH §5 item 4); they chose N_hold = N_CH. The user is asked to confirm Δ_hold and N_hold before S17 (SPEC_RECONCILIATION row 12-13); a different choice changes the constants and ARCH R-149's gate values, not this entry's rules.

### DEV-75 · Replay (i)'s flagged-target clause follows ARCH §20.2 R-150 (F-30b's c, not every unflagged candidate) (DEV-74 X-DOL first bullet; ARCH §20.2 R-149, R-150)

- **Old** (ARCH R-149's flagged-target clause, which DEV-74's replay (i) carried by reference): where T_σ is flagged (`dolHit`), the shown target of that side is no less likely than every unflagged candidate of that side.
- **New:** where T_σ is flagged, replay (i) checks the candidate c_σ against F-30b's c for that side (exported by `probes/S17_hold_probe.pine` as `h Cu` / `h Cd`, R-148 as amended): c_σ equals c when c is unflagged; when c is flagged, c_σ is unflagged, inside the band [0.25, 6] and no more likely than c. The literal R-149 count is still printed by `dol_hold_eval.py replay` and is not a gate. The rest of DEV-74's X-DOL bullet stands.
- **Reason:** S17b's replay (i) of the S17 file was otherwise exact, but the literal clause fired on side-bars where F-30b's own order (not `pPrior`) picks c: walk 1, 1,263 flagged side-bars, 51 with c_σ more likely than T_σ; walks 2-4: 34 / 1,048, 54 / 1,234, 31 / 1,159; FAST walks 0. The engine was never specified to choose by `pPrior` there, so the clause tested something outside R-142 / F-30b. No threshold or tolerance of this plan changes; the planted controls PC-HOLD2-PC-HOLD7 still FAIL replay (i) and the unmodified copy PASSES (STEP_LOG "S17b").
- **Time:** 2026-12-20.
- **Results seen:** no Phase 6 result. The counts above come from generated walks (DATA_TOUCH §5 item 4); the S17 acceptance replay equality checks on NQ 1h, GC 1h, BTC 1h and ES 5m (Phase 5 gate runs, equality only, no rate) showed the same shape (31 / 424, 4 / 39, 11 / 195, 21 / 794 flagged side-bars).

### DEV-76 · Replay (i) also recomputes c_σ exactly where T_σ is flagged; planted control PC-HOLD8 (S17b review; DEV-75; ARCH §20.2 R-148, R-150 review addendum)

- **Old** (DEV-75): where T_σ is flagged and F-30b's c is flagged too, replay (i) checks only that c_σ is unflagged, inside the band [0.25, 6] and no more likely than c.
- **New:** replay (i) keeps that check and adds an exact one: from the side's eligible set exported by `probes/S17_hold_probe.pine` while T_σ is flagged (`h sU<k>` / `h sD<k>`: the 10 nearest live in-band objects, flagged or not, with key and d; `h nU` / `h nD`: the set's size), it takes the first object outside its own `dolHit` set in §8.3 order (prior desc, d asc, key asc) and requires c_σ to be that object (none when there is none). Where the set is larger than the 10 slots and the pick could lie beyond them, or the export is missing, it counts a disagreement (fails closed). Planted control PC-HOLD8 (`mk_controls.py`: c_σ is the last unflagged object in §8.3 order where F-30b's c is flagged) joins PC-HOLD2-PC-HOLD7 in `behavioural/S17.sh` B8.
- **Reason:** the bound alone leaves c_σ's rank among the unflagged objects unchecked on about half of the flagged side-bars (synthetic walk 1: F-30b's c flagged on 634 of 1,263). PC-HOLD8 PASSES the replay of S17b commit 4f69c33 on walk 1 (0 disagreements) and FAILS the revised replay (347 candidate disagreements). The unmodified file (sha a018b714) PASSES the revised replay with 0 disagreements on the four synthetic walks (BALANCED and FAST) and on NQ 1h, GC 1h, BTC 1h and ES 5m. No threshold, tolerance or gate of this plan changes.
- **Time:** 2026-12-20.
- **Results seen:** no Phase 6 result. The control counts come from generated walks (DATA_TOUCH §5 item 4); the real-file runs are the S17 acceptance's replay equality checks (equality only, no rate).

### DEV-77 · Alert texts: wording clarifications from the verifier of the S16 rulings (DEV-57 VP-H3 (d) and §1.3 probe; DEV-58 keys and held mask; §1.3 alert class bitmask; ARCH §20.2 R-122…R-139)

- **Old:**
  - **VP-H3 (d)** (DEV-57, kept by DEV-59): "every alert message on a bar whose worst subsystem (R-106 item 12) is not OK ends with that subsystem's words; no message carries the feed's words."
  - **§1.3 Probe** (DEV-57, part): "per side, M06's selected destination with a flag for an object ranked at t−1, and the shown target's trade-through destination (0 when none)".
  - **Keys** (DEV-58, part): "classes 9-12 and 15, (side, level key)".
  - **Masks:** "alert class bitmask and level key of the bar" (§1.3) and "the bar's per-class held mask" (DEV-58), with no bit order given.
  - **Printed numbers in alert messages:** no text says how an exact rounding tie is compared.
- **New** (each states what the ruling of 2026-12-18 already fixes):
  1. **VP-H3 (d):** "every line of the bundled `alert()` (ARCH R-123) on a bar whose worst subsystem (R-106 item 12) is not OK ends with that subsystem's words; no message carries the feed's words." The opt-in provisional line (R-138: live bar, no suffix) and the eight constant `alertcondition` messages (R-139) carry no suffix, so clause (d) does not apply to them. All their other checks stand.
  2. **§1.3 Probe:** "…, and the trade-through destinations of both sides' targets of t−1 (`bestToUp` / `bestToDn`, 0 when none)". Class 9 reads the side σ(t−1), the DOL side of the previous engine bar (R-125). Its firing condition stays DEV-73's and DEV-74's (the first one-tick trade-through of the shown target's near price, at most once per object, R-144); the destinations are exported for the check of the other classes and are not that condition.
  3. **Keys:** class 9, (σ(t−1), the key of T_σ(t−1)); classes 10-12, (side, `selKind`, `selTk`, `selFt`) of M06's selected event of that side; class 15, (side, the inverted FVG's `formT`). An FVG inverts once, so R1 never holds class 15 (R-132). Classes 8, 13 and 14 stand.
  4. **Masks:** bit (class − 8) in both masks: 8 → 1, 9 → 2, 10 → 4, 11 → 8, 12 → 16, 13 → 32, 14 → 64, 15 → 128. Both are 0 on a bar that is not an engine bar (R-129). The class mask is gated by `stdChart` (R-111); the held mask is not (R-127).
  5. **Message comparison:** a printed price or ATR value that lies exactly halfway between two printable values may differ by one step between SUT-P and SUT-R. It is reported as "rounding tie" and is not a failure (R-137). Any other difference stays a failure.
- **Reason:** the verifier of the S16 rulings found five places where this plan's words are looser than, or predate, the rulings they check, and routed them here ("vp_routes"). No rule, threshold, tolerance or control changes: items 1-4 name what is checked, and item 5 names the one case in which the two printed texts have no documented common value (Pine's rounding of ties is DOCS-SILENT).
- **Time:** 2026-12-22.
- **Results seen:** no Phase 6 result.

### DEV-80 · The C2 clause of the start-point checker evaluates η*'s formula through PineTS's number storage on PineTS runs (DEV-53 ring class C2; ARCH §20.2 R-94)

- **Old:** C2: every exported η* equals the frozen formula (MATH F-28, F-29, F-33) at the run's own d within 1e-9 relative, na equal to na.
- **New:** the same clause with the same tolerance. On a run made by PineTS 0.13.1 (its meta names the version) the formula is evaluated with that version's storage roundings at the places its source applies them (`phase6/tools/pinets_store.py`). A SUT-R run and any other PineTS version keep the plain formula. The number of misses against the plain formula is still counted and printed (`mismatches_plain_formula`).
- **Reason:** PineTS's `Context.precision` keeps every number below 900,719.93 on a grid of 1e-10. The transpiler applies it to each `:=`, each `var` and the value every user function returns. η* passes through six such roundings, and the logit then multiplies the last one of p by 1/(p(1 − p)). Near η* = 0 the result can differ from the unrounded formula by more than 1e-9 relative without any difference in the engine.
- **Why it is not weaker:** no tolerance changed. The storage rule was read from the package source, not fitted: with it every compared value is reproduced (below). Planted controls: a relative error of 1.5e-9 in η*, one of 1e-8 in d and one of 1e-6 in η* each FAIL (`tests/test_start_point_store.py`). For small |η*| the clause is now tighter than before, because a wrong value can no longer hide behind the rounding noise.
- **Time:** 2026-12-22.
- **Results seen:** no Phase 6 result. Synthetic runs only: S01 pair (NONE cell) 374 of 2,974 and 309 of 2,474 plain misses, 0 with the storage; a generated NQ 5m walk (RESEARCH cell) 260 of 3,974 and 236 of 3,474, 0 with the storage.

### DEV-82 · M20 class of P6-S1: ring quantiles and displayed band are two quantities (DEV-56 M20 class; DEV-57; ARCH §20.2 R-87)

- **Old:** the checker read SUT-P's "t5 m20 q10H / q50H / q90H" and SUT-R's `q10H / q50H / q90H` under one name. R-87 gives the name to the displayed band (na in NONE); the S20 probe exports the quantiles of the tercile ring R_{H,g} there. A probe field that only one run exports was left out without a word.
- **New:** "t5 m20 q10H / q50H / q90H" are read as `q10Ring / q50Ring / q90Ring`, SUT-R's own record names of the ring quantiles. SUT-R pairs are now compared on both the band and the ring quantiles. A pair whose two runs do not both export the three ring quantiles does not bind (NOT RUN, never PASS), and the fields that were not compared are listed (`fields_not_compared`).
- **Reason:** the comparison is between two starts of one SUT, so no SUT-P value was compared with a SUT-R value, but the two SUTs' M20 clauses checked different quantities under one name.
- **Why it is not weaker:** SUT-P keeps every comparison it had (its displayed band is compared through "Range q10 / q90 at H"); SUT-R gains three fields; missing fields now block. The 98% rule, the tail and the binding condition are unchanged. SUT-P has no export of the band's median, which is listed as not compared.
- **Time:** 2026-12-22.
- **Results seen:** no Phase 6 result.

### DEV-78 · The confirmed flag of the C7 replay check is a plot of the test-time copy (§4.1 C7; ARCH §20.2 R-151)

- **Old:** `contracts/apex.json` names no `confirmed_plot`. `check_stress.py` then looks for "_p confirmed", which SUT-P does not have, and C7 fails with "emulation valid False".
- **New:** the runner's hook step (`p6_steps.py hook`) adds one last line to the test-time copy, `plot(barstate.isconfirmed ? 1 : 0, "_p confirmed", …)`, and the contract names that title. The step still proves that the copy is the shipped file plus added lines only. Parity compares the plot with SUT-R's own confirmed flag.
- **Reason:** the flag shows that the replayed bar was unconfirmed on every tick. `t5 engine` was not used: it also needs `dataOK`, so it can read 0 on a confirmed bar and would then hide a broken replay.
- **Why it is not weaker:** C7's rule is unchanged, and the shipped script gains nothing. A run without the plot still fails C7.
- **Time:** 2026-12-22.
- **Results seen:** no Phase 6 result; C7's failure was seen on the synthetic dry run (S48b).

### DEV-79 · C2 clause (b): times and packed identities get bounds of their own type (§4.1 C2)

- **Old:** no plot may hold Inf or |v| > 1e12, whatever it means.
- **New:** the contract lists, title by title, the plots that hold a millisecond time (`time_fields`) or a packed identity (`id_fields`, `quote_id_fields`). `phase6/tools/check_stress_typed.py` replaces the 1e12 bound for these plots only:
  - **time:** finite, an integer, not after the close of its own bar, not earlier than 31 days before the first bar (a month bucket may open before the file);
  - **`f_calKey` identity:** finite, an integer, below 2^53, a kind the engine has, its time inside the time bound, |price| ≤ 1e12;
  - **`f_t5sq` identity:** finite, an integer, below 2^53, a source, kind and state the engine has;
  - where the run also exports the parts, the identity must be the pack of its parts on every bar.
  Every other plot keeps 1e12, and `check_stress.py` still judges everything else.
- **Reason:** a time in 2026 is about 1.8e12 and a packed key about 5e13, so clause (b) rejected correct values of both SUTs.
- **Why it is not weaker:** no plot is skipped and Inf is still rejected everywhere. The ceiling of the listed plots is higher than 1e12, because their correct values are; in exchange each value is held to its type. The new bounds catch a future time, seconds in place of milliseconds, a fraction, an unknown kind and a wrong pack, which the old bound did not test. Planted cases of each FAIL (`tools/tests/test_check_stress_typed.py`).
- **Time:** 2026-12-22.
- **Results seen:** no Phase 6 result. On the synthetic dry run, four SUT-P scenarios went from 113-117 violations to 0 with 247 typed plots checked, eight SUT-R scenarios from 8 to 0.

### DEV-81 · X-K4 / VP-H2: ARCH's one whitelisted band name is not an untyped percentage (§4.2 X-K4; ARCH §17 L-PCT)

- **Old:** every rendered string with "%" must also carry "±" or "n ".
- **New:** the band name that ARCH's L-PCT rule whitelists ("80% range", read from ARCH, not typed in the tool) is first taken out as a whole word. Every "%" that is left must be typed as before. If the ARCH sentence is not found, nothing is taken out.
- **Reason:** ARCH L-PCT allows this one constant because it names a quantile band, not a probability; the assertion contradicted it.
- **Why it is not weaker:** one exact text is exempt. "180% range", "90% range", "80%", "80% ranges" and "80% range · Reach 45%" still FAIL. It is slightly stricter in one case: "±" or "n " must now stand beside a "%" other than the band's.
- **Time:** 2026-12-22.
- **Results seen:** no Phase 6 result; the clash was seen on the synthetic dry run.

### DEV-83 · PineTS register: R-14 (`format.mintick`) and R-15 (stored numbers) (DEV-37; OFFLINE_TOOLCHAIN §5)

- **Old:** the register ends at R-13, so a parity residual of either kind could not be named class (c).
- **New:** two entries, both read from the source of PineTS 0.13.1. **R-14:** `str.tostring(x, format.mintick)` keeps max(0, −⌊log10(mintick)⌋) decimals, so 19968.75 prints "19968.8" at mintick 0.25. **R-15:** a stored number below 900,719.93 in magnitude is rounded to a grid of 1e-10. `parity.py` accepts the two ids.
- **Reason:** both residuals appear on synthetic runs and are the tool's, not the script's.
- **Why it is not weaker:** no tolerance changes and nothing is classified on its own. A residual becomes (c) only by a residuals entry that names the series and bars, as for R-1 to R-13, and R-15 may be named only for a value that reproduces with the storage rule (as in DEV-80).
- **Time:** 2026-12-22.
- **Results seen:** no Phase 6 result.

### DEV-84 · One Phase 6 run over several machines (§3.0; §3.4 P6-P1; VP-R4; DEV-9)

- **Old:** the plan does not say on how many machines the run is made. The runner made each simulation and each live replay as one task, and the simulation could start while VP-0 rows were still open.
- **New:**
  - The tests are the same for one machine and for many. The runner's list has the P6-P1 simulation as 200 parts of 5 seeds (seeds 1 to 1000, each once) and each of the two ES live replays as 24 parts, one per live bar. A join task makes the original output, and the original evaluator judges only that.
  - The simulation starts only when every VP-0 row passed and the measured occupancy file exists. Otherwise it is NOT RUN.
  - `shard/plan.py` splits the list over N machines. `shard/merge.py` checks every shard, evaluates again what was sent, makes the tasks that need all shards, and writes the usual verdict files. It refuses a missing, repeated, unfinished, stale or changed part, and a shard of another script, plan, suite, tool set or data set.
  - Raw records stay on their machine. For a check that reads them, the shard sends the verdict and the hashes of the inputs.
  - A task key names the run folder, repository and interpreters by role, not by path. The versions of the interpreters and packages stay in the key.
  - A shard or a merge on real data needs `--real-run`.
- **Reason:** the run takes about three days on one machine.
- **Why it is not weaker:** no test, threshold, seed, path count, window or control changes. The random streams are fixed per seed and each live bar is replayed from the same closed bars, so a part does not depend on the others. The evidence that joined and single output are equal, with the planted faults, is in `shard/tests/` and `P6_READINESS.md`. One limit is open: a verdict whose raw records stayed on a shard machine is taken from that shard, not evaluated a second time.
- **Time:** 2026-12-22.
- **Results seen:** no Phase 6 result; synthetic runs only.

### DEV-85 · The three blind controls are part of the run (DEV-66)

- **Old:** DEV-66 asks for at least three blind controls, each of which must FAIL. The runner's row said NOT BUILT.
- **New:**
  - The run checks `blind_controls/SHA256SUMS`, patches three copies of the script under test and writes their three sha256 into the result header and `HEADER_BLIND.json`. Only then does the evaluator read a control.
  - Each control runs on ES 5m from the first bar and with a start skip of 1,009 bars. 1,009 is not a multiple of 12, so BC1 is exercised, and it is above 1,000, because the author measured BC2 and BC3 as weak at 250.
  - A control counts as caught only when both readings of DEV-66, amended and pre-results, say FAIL. If either passes, the row is FAIL ("evaluator gap") and P6-S1 cannot PASS. Any other outcome is NOT RUN, which is not a pass.
- **Reason:** DEV-66 requires the controls before the binding run counts.
- **Why it is not weaker:** the rows replace a missing control and nothing is relaxed. The skip was chosen from the author's notes on the script's outputs, not from an evaluator result.
- **Disclosure by the author of the controls:** the permitted plan and ARCH text quotes the rule clauses and the existing PC-* controls.
- **Time:** 2026-12-22.
- **Results seen:** none. The evaluator has not been run on these controls. Its first evaluation of them is in the real run.

### DEV-86 · Follow-up to DEV-83: "PASS under R-14" for alert texts (§1.2 alerts; X-PAR; VP-C4; AC-3)

- **Old:** DEV-83 lets a residuals entry name R-14 for any series, alert texts included. The runner reads every exit 3 of `parity.py` as NOT RUN.
- **New:**
  - For alert texts R-14 is no longer named in a residuals entry (`parity.py` refuses one). `parity.py` applies the PineTS 0.13.1 `format.mintick` rule to SUT-R's price fields only, where both ticks are known and equal, the price is on the tick grid and no two grid prices print alike. Every other character must match. Both counts (equal as printed, equal under R-14) are reported, and the verdict is "PASS under R-14", never PASS.
  - **Ruling:** because that mapping loses no information, "PASS under R-14" satisfies the alert part of X-PAR. It is always shown under its own label and with both counts, and never as a plain PASS.
  - The runner follows the ruling: X-PAR, and VP-C4, whose parity part is X-PAR's, keep the label, and an acceptance row that rests on it reads "PASS under R-14" too. A label without its counts, and every other exit 3, reads NOT RUN as before. A scenario or tag that was not compared leaves VP-C4 INCOMPLETE under this label as it does under PASS.
- **Reason:** PineTS prints fewer decimals than TradingView at a tick of 0.25, so no alert with such a price could match as printed.
- **Why it is not weaker:** the rule is one-to-one on the tick grid, so two different prices never become equal, and a wrong price, word or order still FAILS. A hand-written entry can no longer excuse an alert line.
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result; synthetic runs only.

### DEV-87 · VP-C3 and VP-R7 are made on the four datasets (§3.1 VP-C3; §3.2 VP-R7; AC-3; AC-4)

- **Old:** VP-C3 names NQ 1h, ES 5m, GC 1h and BTC 1h, and VP-R7 asks for 275 daily checks per dataset. The runner made neither comparison, so both could only read NOT RUN.
- **New:**
  - `parity.py compare` runs on each of the four datasets, from bar 513, with SUT-R made in the same process on the same bars. ES 5m, NQ 1h and BTC 1h use the SUT-P runs that VP-R3 already makes. BTC 1h is its last 20,000 bars (DEV-54). GC 1h is a new SUT-P run.
  - VP-C3 is decided by the tool's own rule: two datasets per output, all four for M17.
  - VP-R7 needs a PASS with at least 275 daily checks on NQ 1h and on BTC 1h. ES 5m and GC 1h hold about 62 and 47 daily periods, so they can never reach 275. A mismatch on any dataset or stress run FAILS VP-R7.
  - X-PAR FAILS when any of the four comparisons does. It never passes because of them, since these runs export no drawings.
- **Reason:** a missing part of the run, found while the label of DEV-86 was wired.
- **Why it is not weaker:** the rows add comparisons that were missing. The two VP-R7 datasets were chosen by the number of daily periods in the files, not by a result.
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result. One synthetic 900-bar run: every series with a name on both sides agrees.

### DEV-88 · R-15 on η* is tested by the tool (follow-up to DEV-83)

- **Old:** DEV-83: a residual becomes class (c) R-15 only by a residuals entry that names the series and bars, for a value that reproduces with the storage rule.
- **New:** for the four η* series `parity.py` makes that test itself on every differing bar and names R-15 only when all of this holds, each at §1.2's tolerance: both distances are equal, SUT-R's η* is the plain formula at its own distance, and SUT-P's η* is the same formula through PineTS's storage (`tools/pinets_store.py`, DEV-80). The prior cell is read from SUT-R's side alone. The count of R-15 bars stays in the report. Every other series still needs an entry.
- **Reason:** nearly every long run has such bars, and an entry can be written only after the run, when the raw records are on another machine.
- **Why it is not weaker:** the condition is DEV-83's own, now computed instead of claimed. A relative error of 3e-9 in η*, a wrong SUT-R value and another PineTS version all still FAIL (`parity/tests/test_parity_r15.py`).
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result. One synthetic 900-bar run: three bars, all reproduced.

### DEV-89 · The second probe, and what the parity rows compare (R-157, R-158; §1.2, §3.1 VP-C3, §3.2 VP-R7, §4.2 X-PAR; AC-3, AC-4)

- **Old:** the S20 probe is the only probe. No SUT-P plot carries the R1-R6 values or 53 of the parity series, so VP-R7, VP-C3 and X-PAR could only read NOT RUN. The title map lists the six rows phC, plC (R1, R2), fvC and fvA (R1) as request values and `band.q50` as an output, and compares pivots at their confirmation only.
- **New:**
  - `phase6/parity/p2_probe.pine` (911 plots, titles "p2 ...") exports those values. The .pine and the S20 probe are not changed. It runs on the shipped script without hooks, under PineTS only.
  - Every scenario of every stress variant, and NQ 1h, ES 5m, GC 1h and BTC 1h (last 20,000 bars), run once more with it. `parity.py` takes its plots only when the two runs are the same run: same bars, and every plot, alert and drawing that both carry identical with no tolerance. Otherwise the comparison is refused and counts as a FAIL. Without the second run its rows read NOT RUN.
  - **R-157:** VP-R7 compares the elements the requests return, in their held form on every chart bar: bias, internal bias, pivot prices and times, the open of the row bar after each pivot, the unswept flags, the FVG elements, `time[1]`, for R3 its five; and D, W, M high, low and `time[1]`. New-period flags and q_k stay. A row that §16.1's validity rule discards reads na.
  - **NOT APPLICABLE:** the six request rows above and `band.q50`, by name, with R-157's reason. The list is closed in `parity.py`; a map that marks any other row is refused. The label is never a pass, and its count is shown next to PASS, FAIL and NOT RUN in every report and in the reasons of X-PAR, VP-C3 and VP-R7. Any other row without a counterpart reads NOT RUN.
  - **R-158 (a):** `protH` and `protL` are outputs only while S(5)'s state is -1 and +1. SUT-P's raw field is read through SUT-P's own state. A level that SUT-R shows outside SUT-R's own state is a difference. Every bar is compared, na against na included, and the raw field's count of differing bars is reported.
  - **R-158 (b), (c):** R1's FVG elements and the two bias values are compared in the returned form once SUT-R exports it. Until then the rows read FAIL or NOT RUN.
  - V-ALERTS has a SUT-R run (alert classes 8-15 on, provisional sweep on). It read NOT RUN because SUT-R could not read the toggles.
- **Reason:** outputs that VP-C3 and VP-R7 name could not be read, and two forms were open in ARCH.
- **Why it is not weaker:** 77 rows that could not be compared now can be. Seven rows leave the count because no such value exists, by a ruling and by name. The held form compares every bar, not only events. No tolerance changes. Controls that must FAIL: a level one tick off, missing on either side, shown by SUT-R outside its state, a changed state on either side; a second run that differs in one plot value, alert, drawing or bar; an unlisted NOT APPLICABLE row (`parity/tests/test_probe2.py`).
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result. One synthetic 900-bar comparison was seen before R-158: every row with values on both sides agreed on every bar, and four rows differed in how they show "no valid value". Read-only proof on synthetic bars: plots, colors, alerts, warnings and drawings identical with and without the probe.

### DEV-90 · Every parity row has both sides (R-159; follow-up to DEV-89; §1.2, §3.2 VP-R7, §4.2 X-PAR; AC-3, AC-4)

- **Old:** 46 X-PAR and VP-C3 rows and 24 VP-R7 rows had no SUT-R field and read NOT RUN. ARCH did not define `wT0` of a chart swing or chart FVG, R1's and R2's unswept flags, or `dInc`.
- **New:**
  - The title map names SUT-R's parity fields (`phase6/ref/README.md`, "Parity export"). SUT-R's author wrote them from ARCH without reading the script.
  - **R-159:** `wT0` of a chart swing or chart FVG is `formT` and is compared on every bar. No row compares `wT1` of these two kinds. The unswept flags are compared in the held form. `dInc` is the distance of the previous engine bar's target while it is in the pool in state 4, 5, 6 or 11, else na.
  - Two rewrites of layout, each one to one: the probe's session instance number becomes ARCH's SRC code (an unknown number equals none), and SUT-R's near-set members are packed with the key formula that the S20 probe uses for the same set.
- **Reason:** VP-C3, VP-R7 and X-PAR need both sides of every row.
- **Why it is not weaker:** rows go from NOT RUN to compared, with no tolerance changed and none removed. Controls that must FAIL: `wT0` one bar off or missing, a flag flipped on an equal print, `dInc` present in a state that is not live, a wrong session, a near-set member one tick off (`parity/tests/test_probe2.py`).
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result. Two synthetic pairs (900 bars, and stress scenario S48b): of the rows with a counterpart, all 350 and 49 agree. Before R-159 the seven `wT0` rows differed on the first pair in the one form that R-159 (a) rules on.

### DEV-91 · Cone states by name, the discard total, and idle rows (follow-up to DEV-90; §4.2 X-PAR, VP-C3; R-87, R-112)

- **Old:** cone status, style, text and cap were compared as numbers, although ARCH gives names only. SUT-P's two packed discard counts had no rule against SUT-R's one total. A row whose two sides were na, 0 or empty on every bar read PASS like any other.
- **New:**
  - The cone rows are compared by ARCH's names through one code table per side (`code_names` in the title map). A code without a name matches nothing.
  - `calDisc` is compared as the running total since the first bar: SUT-P's `late + 1000 * hole` is split and added. SUT-R's per-bar count `calDiscBar` has no SUT-P plot and is not compared.
  - The report lists every PASS row without a value on any compared bar. The verdict does not change.
- **Known limit (R-112):** SUT-R applies the cap of 100,000 intrabars to `r7From`, not to its session exactness flags. The files NQL 5m (209,752 bars) and BTC 15m (520,812) exceed it; NQ, ES and GC 5m do not. This concerns SUT-R's start-point runs and record dumps on NQL 1h and BTC 1h. No SUT-P against SUT-R comparison is concerned: its BTC 1h run reads the last 20,000 bars, which need 80,000 intrabars.
- **Why it is not weaker:** every bar is still compared and no tolerance changes. Controls that must FAIL: two names swapped, a code without a name, a wrong total (`parity/tests/test_probe2.py`).
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result; the two synthetic pairs of DEV-90, same counts. 43 rows had no value on either pair (EXE requests on a 1h chart, coverage and Reach before calibration, among others); only the real datasets can exercise them.

### DEV-92 · NOT EXERCISED, two synthetic pairs, and a correction of DEV-91 (§3.1 VP-C3, §3.2 VP-R7, §4.2 X-PAR; AC-3, AC-4; R-112, R-161)

- **Old:** a row whose two sides were na, 0 or empty on every compared bar read PASS and was only listed (DEV-91). VP-C3 looked at its four datasets alone.
- **New:**
  - Such a row reads **NOT EXERCISED**, with its own count per pair. Over all pairs, a row passes only if at least one pair exercised it and none failed. While a row is exercised nowhere, its family reads INCOMPLETE and names the row.
  - A difference on any pair fails the VP-C3 output, also outside the four datasets. A pair no longer than the warm-up exercises none of the rows that need it.
  - Two synthetic 1h pairs join the run (`parity/exercise_pair.py`, pinned bytes): BTC (8,380 bars, three holes, 300 bars without volume, a walk on which the calibration gate opens) and NQ (2,819 bars on exchange sessions over a clock change, with hours missing at session starts, at week starts, inside a session and before its end, and two stairs of close levels). Both run with both probes and with drawings.
  - The report lists its rows in registry order, not in finishing order.
- **Correction of DEV-91:** its "Known limit" is wrong. The cap of R-112 counts 30-minute request bars, not rows of the 5m or 15m file. NQL 1h needs 34,976 and is not concerned; BTC 1h from 2017 needs 172,938 and is, in its record dumps and start-point runs. SUT-R now applies one cap to every reader (commit 48e02c3). The effect on the BTC 1h history was not measured.
- **Reason:** 0 = 0 says nothing about a row, and 43 rows had no value on the pairs seen.
- **Why it is not weaker:** PASS becomes harder to reach, nothing becomes easier. No tolerance changes. Controls (`test_probe2.py`, `test_guard_resume.py`): an idle row never gives a family PASS, one difference on one pair fails it.
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result. The synthetic pairs only. The BTC pair first gave 100 FAIL rows: SUT-R's hole test counted bars, SUT-R kept a row state while q_k = 0 (both ruled in R-161 and fixed in SUT-R, commit 3b2b848), and calS (DEV-93).

### DEV-93 · PineTS storage in calS and the Draw Score; counters whose right value is 0 (§1.2; register R-15; R-161 (c); follow-up to DEV-88)

- **Old:** DEV-88 tests the R-15 storage residual on eta* only. `calS`, `dsUp` and `dsDn` had no such test. `invHits` and `rankViol` could never be exercised.
- **New:**
  - PineTS 0.13.1 rounds to 1e-10 in `:=`, `var`, function returns, ta.* returns, and in `array.set`, `array.push`, `array.fill` and `array.new_float` (read from its source; `tools/pinets_store.py`). When one of the three rows differs, SUT-R runs once more with that rounding at the places where the script stores the value. The class is c:R-15 only if this run gives SUT-P's value, under the unchanged tolerance of §1.2, with the same calibration counts on every bar. The largest raw difference is always reported. Any other difference stays FAIL.
  - `calS` is a sum near 0 of thousands of rounded probabilities. The Draw Score is a rank: two ring values closer than 1e-10 are a tie in the script and not in SUT-R.
  - `invHits` and `rankViol` pass on 0 only if `parity/counter_controls.py` made the same counter count on the same script bytes with a planted fault, while the unmodified copy stayed at 0. The report names the fault. No other row gets this exception.
- **Reason:** R-161 (c) and the ruling on calS of 2026-12-22. The Draw Score is the same storage and gets the same test.
- **Why it is not weaker:** no tolerance changes, and the test is a second computation, not a bound. Controls that must FAIL: calS moved by 1.5 times the tolerance, another PineTS version, no candles; a control report of another script, a fault that does not count, an unmodified copy that does (`test_parity_r15.py`, `test_guard_resume.py`).
- **Known limits:** `dqCode.price`, `dqCode.chart`, `dqCode.feed`, `unit` and `r67DecOvf` stay NOT EXERCISED. M01 runs only where the price is valid (a NaN bar was tried), PineTS has no non-standard chart, the engine sets the feed state to OK, and no input tried gave more than 32 decisions on one bar (11 at most).
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result. BTC pair: calS off by at most 7.3e-8 on 3,861 bars, all reproduced. NQ pair: calS on 1,152 bars and the Draw Score by 1 on 111 bars, all reproduced. Planted faults on build c48b7274: 113,841 and 965 counts.

### DEV-94 · Near sets with more members than the probe has slots (§4.2 X-PAR; R-93)

- **Old:** on a bar where one side has more than 32 near levels, the S20 probe exports 32 of them and sets its flag. SUT-R records all of them and sets its own flag only when its list is lost. The eight rows `r67Near`, `r67NearOvf`, `nq` and `nk` (Up, Dn) read FAIL there.
- **New:** R-93 defines the case: 32 slots, the slots are a set, more members than slots is an overflow. The probe's flag is compared with "SUT-R's count is above 32" on every bar, both ways. On an overflow bar the counts must be equal, and the 32 exported members must be members of SUT-R's set, each in all its fields and never more often than SUT-R holds it. The report lists these bars as PARTLY RECORDED with the number of members that were not compared. A P(i) test that reads the near set of such a bar still fails closed.
- **Reason:** two meanings of one flag. Neither side is changed.
- **Why it is not weaker:** every exported value is compared, and the count covers the rest. No tolerance changes. Controls that must FAIL (`test_parity_titles.py`): one wrong entry among the 32, an entry exported too often, an empty slot, a count off by one on either side, SUT-R's own list lost, the flag missing, the flag set at exactly 32.
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result. NQ pair of DEV-92: 32 bars up and 28 down; 88 and 57 members not compared; all else equal.

### DEV-95 · "PASS with R-15" (follow-up to DEV-88 and DEV-93; §1.2; register R-15)

- **Old:** a series that is equal only after the mechanical R-15 test read PASS, with its class beside it. DEV-93's test for `calS`, `dsUp` and `dsDn` did not look at eta*.
- **New:** such a series reads **PASS with R-15**, never a plain PASS, with its number of bars and its largest raw difference. The families name these series in their reason. For the three rows of DEV-93, eta* of the same side (both sides for `calS`) must also pass on that bar or be R-15 itself. The re-run covers the whole run and is a diagnostic: SUT-R as it is stays the reference for every other row and for all statistics. A displayed target, a state, an alert, a gate bit or a K4 bar has no such path: a difference there is a FAIL.
- **Reason:** ruling of 2026-12-22.
- **Why it is not weaker:** one more condition and a visible label. Controls that must FAIL (`test_parity_r15.py`): the Draw Score off by one on a bar without a near tie, off by two on a bar with one, calS off by 1e-6 and by 1.5 times the tolerance, an unexplained eta*.
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result; the two synthetic pairs of DEV-92, whose verdicts do not change except for the label.

### DEV-96 · VP-0b data-touch re-check, and the audit at every start (§2.2, §3.0 VP-0b; DATA_TOUCH)

- VP-0b data-touch re-check (DATA_TOUCH section 9), 2026-12-22. `check` exited 1 (125 unresolved readers, 1 uncovered pair); all are now resolved and it exits 0. No scope, pattern or exit rule changed. Window classes are unchanged: D8s and X-SIL DESCRIPTIVE-ONLY, all others FITTED. Preparation computed coverage, hit-rate, calibration, sweep-share and reach readouts on real data (listed in section 9), on windows that were not fresh; Phase 6 results may not treat them as unseen. The S11 coverage criterion placement is recorded as a DECIDE use of D1. No Phase 6 statistic was computed.
- **Old:** the VP-0b row passed when DATA_TOUCH.md was present.
- **New:** it passes only when `data_touch_audit.py check` also exits 0 on the checkout that runs. It runs at every start, in every shard and in the merge, and is never reused. `shard/plan.py` refuses to make the plan of the real run on a non-zero exit, so no shard can be launched. RESULTS.md says that every result on D1-D7, D9 and D10 is design-in-sample (DATA_TOUCH §5 item 1).
- **Why it is not weaker:** the row asks for more. Control: an audit that exits 1 fails the row and stops the plan (`test_guard_resume.py`).
- **Time:** 2026-12-22, before the real run. **Results seen:** none.

### DEV-97 · R-15 on the rows that hold a number PineTS rounds (§1.2 class (c), §4.2 X-PAR, VP-C3 and VP-C4; follow-up to DEV-93 and DEV-95; register R-15)

- **Old:** the storage re-run of DEV-93 may explain only `calS`, `dsUp` and `dsDn`. On FX prices 37 float rows read FAIL.
- **New:** the same path, bar by bar, for the closed list below. On each differing bar the whole-run re-run of SUT-R with PineTS's storage must give SUT-P's value under §1.2's tolerance, na against na included. The row then reads "PASS with R-15" with its bars and its largest raw difference, absolute and relative, and the families name it. Being on the list gives a row nothing by itself. A row off the list that differs stays FAIL. A flip of a target, state, alert or gate bit is a FAIL and is triaged under §4.9.
- **Reason:** `ta.atr` and `ta.rma` of PineTS 0.13.1 return `context.precision(...)`, 10 decimals. At an ATR of 0.003 that is about 1.7e-8 of the value, above the tolerance of 1e-9. ATR14 and `lvr` were found as the cause after the S33 differences had been seen, and `oeShift1` to `oeShift7` were added after S37 had been seen. The list was then derived from the formulas (MATH, ARCH, the script), before the real run, so that no row is added failure by failure.

**The closed list: 55 float rows (DEV-93's two Draw Score rows come on top).** "Seen" names the pair on which a row differed.

| Rows | What PineTS rounds on the way | Seen to differ |
|---|---|---|
| `dUp`, `dDn`, `d17Up`, `d17Dn`, `dIncUp`, `dIncDn`, `dolTDAtr`, `dolPvDAtr`, `cPDAtr`, `cMDAtr` | the return of `ta.atr(14)`, the divisor | S33, S37 |
| `lvr` | the returns of `ta.atr(14)`, `ta.tr` and `ta.rma(TR, 100)` | S33, S37 |
| `pPriorUp`, `pPriorDn`, `pS10Up`, `pS10Dn`, `pCUp`, `pCDn`, `rivP`, `dolTPPrior`, `dolPvPPrior`, `cPPPrior`, `cMPPrior` | the distance and `lvr` as above, and the returns inside `f_pPrior` | S33, S37 |
| `etaStarUp`, `etaStarDn`, `r96.etaStarUp`, `r96.etaStarDn` | the stored probability, before the logit | S33, S37, S33 times 10,000, both pairs of DEV-92 |
| `pDispUp`, `pDispDn` | the stored probability and the stored shift | S33, S37 |
| `oeShift1` to `oeShift7` | M21's sums and the shift arrays | S37 |
| `calS` | M21's sums of stored probabilities | all pairs above |
| `calV`, `calDeff` | M21's sums, and the returns of `f_calVar` and `f_calDeff` | S33, S37 |
| `q10H`, `q50H`, `q90H`, `band.q10`, `band.q90`, `mHg` | `ta.atr(14)`, the cone ring's elements, the return of the quantile | S33, S37 |
| `rangeQ10`, `rangeQ90`, `emH` | `ta.atr(14)` and the stored quantile | not seen; listed from the formula |
| `atr14`, `r96.atr14`, `atr100`, `atr200`, `r96.atr200`, `atrE`, `r96.atrE`, `uBl` | the returns of `ta.atr` and `ta.rma` | not seen; listed from the formula |

**Float rows that are not on the list, and why.**

- Prices of levels and targets: `tgtUp`, `tgtDn`, the `...price` and `...ce` rows, `dolTPrice`, `dolTCe`, `dolP1`, `protH`, `protL`. `tgtTopUp`, `tgtBotUp`, `tgtTopDn`, `tgtBotDn` and `ce` can hold 0.15 ATR, which moves them by at most 1e-11.
- K4: `reachUp`, `reachDn`, `reachUpProbe`, `reachDnProbe`. Their value is a stored probability, but K4 never has this path. If K4 opens on an FX pair, they can FAIL there.
- Counts and whole steps: `volPct` (100·k/500), `covHat`, `fqs`, `nEffH`, `calG`, `eta50Up`, `eta50Dn`, `r96.eta50Up`, `r96.eta50Dn`.
- Inputs, constants and weights without an ATR: `Ac`, `qReg`, `calWblk`, `mintick`, `r7k`.
- `band.q50` has no SUT-P title and is not compared.

**Places emulated** (`tools/pinets_store.py`, `stored_run`): the returns of `ta.tr`, `ta.atr(14)`, `ta.atr(200)` and `ta.rma(TR, 100)`, with the stored TR fed to `ta.rma`; the returns of `f_dt`, `f_etaLin`, `f_erfcLog`, `f_erfc`, `f_phi`, `f_p0`, `f_pPrior`, `f_logitDs`, `f_pDisp`, `f_calVar`, `f_calDeff`, `f_calU`, `f_hazen`, `f_hazen3`, `f_medAbs`; the writes into the cone rings, the Draw Score ring, the shift arrays and M21's block, window and variance sums.

**Places left out, and why each cannot matter.** A missing place can only make a row FAIL, since the re-run must give the script's value.

- `ta.highest`, `ta.lowest`, prices held in `var` or arrays, `f_kthAbs`, `f_kth3`, `f_shift`: they hand on a price on the tick or half-tick grid, or a number that is already stored. Storing it again changes nothing.
- `ta.percentrank`: 100·k/500 is a multiple of 0.2, and the tercile cuts are 33.33 and 66.67. The stored ATR that it ranks is emulated.
- `ta.rma` of the slot ratio (volatility percentile) and `ta.stdev` (constant volume): they feed no row of the list.
- `f_dt` before `f_bucket`: a move of at most 5e-11 changes the bucket only at an edge. The shift then jumps by a whole step, and the row fails.
- The slope fit `f_calSlope`: it feeds gate bit d only.
- Thresholds such as 0.10 ATR held with `:=`: they decide which level exists. A change shows in integer and price rows, which have no such path.

**Checks.**

- **Why it is not weaker:** no tolerance changes. On S33 the re-run agrees with the script to 1.4e-17.
- **Controls on the PineTS run of S33**, each of which must FAIL, on the 37 rows that differ there: a value off by 1e-6 (37 of 37), off by 1.5 times the tolerance (37), the same difference on a row off the list (37), another PineTS version (37), ATR 13 for 14 in SUT-R (37). `test_parity_r15.py` repeats them on synthetic bars, also for `oeShift1` / `oeShift7` and for `emH` and `atr14`, which were never seen to differ.
- **Independent check, S33 with prices and mintick times 10,000** (tick value kept; the script's asset class does not read the price): 310 PASS, 0 FAIL, 5 rows PASS with R-15. The condition allowed R-15 only on `calS` and the Draw Score. **To the letter it was not met:** besides `calS` (34 bars) the four eta* rows have it, Up on 5 bars and Dn on 2, at most 4.2e-9. This is accepted (ruling of 2026-12-22): eta*'s own test (DEV-88) was registered before S33 was seen, tests a different storage place, the probability before the logit, and is made bar by bar. The conclusion stays limited: the 32 distance, probability, `lvr`, quantile, `calV` and `calDeff` rows pass plainly at the larger scale, which supports the rounding of the ATR as their cause.
- **Known limit:** at FX scale the offline comparison proves equality only up to PineTS's storage of the ATR. TradingView's own number storage was not tested.
- **Time:** 2026-12-22, before the real run.
- **Results seen:** no Phase 6 result. Synthetic pairs only: S33, S33 times 10,000, S37, and the four pairs of DEV-92.

### DEV-98 · Both named engine differences in one re-run (§1.2 class (c), §4.2 X-PAR, VP-C3 and VP-C4; follow-up to DEV-51, DEV-93, DEV-95 and DEV-97; register R-15; ARCH R-72)

- **Old text (DEV-51):** class (c) is found by a re-run of SUT-R with raw comparisons only. A differing bar that this re-run no longer shows is "c:nine-digit comparison". DEV-97 adds, for 55 float rows, a re-run with PineTS's storage only.
- **New text:** class (c) is attributed by one whole-run re-run of SUT-R with both named engine differences on: PineTS's comparison (R-72) and PineTS 0.13.1's storage (R-15), M09's four places included. A differing bar is explained only if this re-run gives SUT-P's value at the normal tolerance, na against na. Rows explained this way read "PASS with R-72 and R-15", with bars and largest difference.
- **Reason:** in the synthetic series S02 and X5 the ATR decays towards 0. There both differences act on one number at the same time (volatility percentile, warm window, everything after it), and neither re-run alone gives the script's value.
- **Condition for all rows but the float rows of DEV-97's list** (targets, their prices, states, alerts, gate bits, K4 rows, counts, keys, sets, whole-step floats such as `volPct`, `fqs` and `calG`, drawings): the re-run applies only from the first bar of a run on which 0 <= ATR14 < 1e-7. The storage grid is then at least 0.1 % of the ATR. Before that bar such a row may be explained only by R-72 as before (DEV-51). If it would need the storage half, it stays FAIL and the report names it (`storage_half_needed`), for a ruling.
- **The float rows of DEV-97's list:** first the storage tests of DEV-88 to DEV-97, then this re-run, on any bar. The comparison-only re-run no longer explains a float row.
- **Listed, never folded into a count:** RESULTS.md gives every target, state, alert, gate bit and drawing explained this way with scenario, bars and both values. Rows that only count or measure are listed there with their number of bars, and the parity report holds each of their values.
- **What such a bar means:** on these bars the script under PineTS and the script on TradingView differ. SUT-R's value follows TradingView's documented comparison rule. TradingView's own storage of the ATR was not tested.
- **PineTS's comparison, read from its source (2026-12-23):** the operators do not compare raw doubles, as R-72 says. `<`, `<=`, `>`, `>=`, `==`, `!=` become `math.__lt` to `math.__neq`, which take two numbers less than 1e-10 apart as equal. Only loop headers keep the native operator. The re-run uses this rule in SUT-R's comparison functions. Comparisons that a SUT-R module writes out itself stay plain doubles; that can only make a row FAIL. DEV-51's own re-run is unchanged.
- **M09's four places** (`tools/pinets_store.py`, `m09_run`): the writes into the slot ring, the slot mean, `dsRatio`, and the value that `ta.rma` returns. DEV-97 left them out because they feed no row of its list.
- **Midpoints are not emulated:** PineTS does not store them (DEV-100).
- **Guards:** only for a SUT-P run of PineTS 0.13.1 whose bars and scenario are known, and with prices on every bar. Otherwise there is no re-run and the difference stays FAIL. VP-R7 has no such path.
- **Coded rows:** a re-run's code numbers are now turned into names like both sides (`parity.py`). Before, such a row could not be explained by any re-run.
- **Why it is not weaker:** no tolerance changes. The re-run must reach the script's value on that bar from the prices alone, and one wrong input shows. What is new is that a target or state may be explained by storage; this is limited to an ATR below 1e-7 and listed line by line.
- **Controls on the PineTS runs of S02, build `3d5718de`** (`parity/both_controls.py`), each must FAIL and does (rows that FAIL): the script without the test for an ATR of 0, build `c48b7274` (85); the comparison half alone (16); the storage half alone (141); ATR 13 for 14 in SUT-R (234); one integer off by 1 (1, that row); one value off by 1.5 times the tolerance (1, that row); another PineTS version (145). An eighth: with the ATR condition never met, 15 limited rows FAIL and all 15 are named. `test_parity_both.py` repeats the rules on small synthetic rows.
- **Unmodified pairs, build `3d5718de`, SUT-R 9ee72f6:** S02: 163 PASS, 4 with R-15, 141 with R-72 and R-15, 0 FAIL, 1 NOT RUN (`confirmed`, not exported by the hooked copy of this rehearsal). X5: 234, 31, 52, 0 FAIL, 1 NOT RUN (the same). X1 and X2 (old build): 311 PASS, 5 with R-15, 0 FAIL, and no re-run needed.
- **Time:** 2026-12-23, before the real run.
- **Results seen:** no Phase 6 result. The parity rows of the synthetic pairs named here.

### DEV-99 · Sealed parallel run: the Phase 5 gate and the Phase 6 shards at the same time (§3.0 VP-0a; ruling of 2026-12-23)

- **Old text:** the real run starts after the Phase 5 gate of the build has passed.
- **New text:** the shards may run while the gate of the same `.pine` bytes runs. Their results are sealed until the gate has passed:
  - A worker prints only DONE or FAILED, the shard and the ids of tasks that could not run. It prints no verdict, number or log line of a test.
  - Nobody opens a shard's results before the merge.
  - `merge.py` refuses, before it fetches or opens anything, unless `phase5/STEP_LOG.md` holds a gate record for exactly the plan's `.pine` sha256. A record is a "S20 gate" block with one line `GATE: PASS` and one snapshot line with that sha256; the last block for the sha counts.
- **If the gate fails or the script changes:** the run stops, its branches stay unread, and the new run uses a new branch prefix. Branches cannot be deleted from here.
- **Branches of another run:** `merge.py` takes only branches whose MANIFEST names the plan's `.pine` sha256 and plan sha256. It refuses the others by name and does not open them. A worker makes the same check before it resumes from a branch and again before it pushes. Only the exact branch names of the plan are read, so the gate's own branches are never touched.
- **`VP-0a/gated-build`** is made at the merge and now asks for the same record. Before, it was enough that STEP_LOG.md named the sha256.
- **Reason:** it saves about five hours. Both runs read the same bytes, and neither can change the other.
- **Why it is not weaker:** no test, threshold or order of judging changes. No result can be seen, so none can influence the gate, the script or the plan. The refusal is in code.
- **Controls, all refused** (`shard/tests/test_shard.py`, `merge_proof.py`): no gate record; a record of another sha256 (STEP_LOG.md itself, which holds one for `c48b7274`); a record that says FAIL; PASS followed by a later FAIL for the same sha; a branch made for another `.pine`; a branch made for another plan, in the merge and in the worker's resume check.
- **VP-C1/pine-parse runs:** `bootstrap.sh --for run` makes `dev-notes/venv` with pynescript 0.3.0, antlr4-python3-runtime 4.13.2 and click 8.5.1, pinned by sha256. The task has 30 minutes in the plan. Its rule is unchanged.
- **Time:** 2026-12-23, before the real run.
- **Results seen:** no Phase 6 result.

### DEV-100 · Correction to DEV-97: midpoints

- **DEV-97 says**, of prices held in `var` or arrays: "Storing it again changes nothing."
- **Correction:** this is inexact for a midpoint (a + b) / 2. It can differ from its value on the 1e-10 grid in the last binary digit (1.1400000000000001 for 1.14).
- **What PineTS does:** it does not store the midpoint of a gap at all. A plain declaration, an argument of `.new` and a field assignment are not rounded. A small PineTS script and the source map show it.
- **Where the digit could matter:** in a comparison such as `low <= ce`. PineTS takes two numbers less than 1e-10 apart as equal, and TradingView's documented rule rounds both to nine decimals. Both give the same answer here.
- **Consequence:** none for the list of DEV-97, its places or its results. No code changes.
- **Time:** 2026-12-23, before the real run. **Results seen:** no Phase 6 result.

### DEV-101 · The opt-in layers get their own strict comparison; V-MAXOBJ compares one way (§1.2 drawings, §4.1, X-PAR)

- **Found:** in a synthetic run of S46 with the inputs of V-MAXOBJ, every value row passed and all 8 SUT-R objects were in the script's set. The drawings row still read FAIL, for two reasons:
  - V-MAXOBJ turns on layers that are not in DEV-56's list (session and HTF levels, structure words, imbalance boxes, ghosts, the liquidity map). SUT-R does not draw them, so any correct script would FAIL.
  - V-MAXOBJ did not turn on the other-side target, the path and the cone in SUT-R, although they are in the list. No variant did, so these layers were never compared.
- **New text, §4.1:** two more variants, V-DRAW (APEX look) and V-DRAWC (Classic look): Display Clean with "Other-side target", "Forward path" and "80% range cone" ON, on S01, S05, S08, S09, S12, S20, S33, S35, S40, S43b and S49. Their drawings are compared strictly, both ways, like the default run's.
- **New text, V-MAXOBJ:** SUT-R gets the same three layers and the bias table. The drawings are compared one way (`parity.py --extra-layers`):
  - every SUT-R object must be in the script's set (a missing or moved one FAILS);
  - an object of the script alone FAILS when it is a polyline, or a label that names the DOL, the other side, the scenario or the range, because only layers of the list draw those;
  - any other line, box or label of the script alone may belong to an extra layer. It is counted in the report (`extra_layers_not_compared`) and not judged. The extra layers themselves are not verified by X-PAR. C5 and X-CAPS still count all objects.
- **Path (R-164 d):** an inner point of a polyline at the price of both neighbours is dropped on both sides before the comparison.
- **Why it is not weaker:** the default run and every other variant stay strict. The old rule could only FAIL on V-MAXOBJ, so it could not tell a right script from a wrong one. The three layers get a strict comparison that they never had.
- **Controls** (`parity/tests/test_parity.py`): with the flag, an extra polyline, a second DOL, other-side, scenario or range label, a missing line and a moved line each FAIL; an extra line and an extra level label PASS and are counted; without the flag they FAIL. A bent path, a shorter path and another price FAIL.
- **Time:** 2026-12-23, before the real run.
- **Results seen:** no Phase 6 result. The synthetic run of S46 named here.

### DEV-102 · Four gaps that the first full dry runs of C1-C7 showed (§1.3 contract, §4.1 stress runs, S4.2-X, AC-7; DEV-62, DEV-79)

- **(a) Lower timeframe for the hourly scenarios.**
  - **Old:** the 45 hourly stress scenarios shipped no lower timeframe. R7 asks for 30-minute intrabars there, so by DEV-62 every one of these runs, and every row that reads one, could only be NOT RUN.
  - **New:** `make_stress.py` 1.3.0 ships four 15-minute bars for each hourly bar (`split_15m`). They keep the hour's open, high, low, close and volume and use no other price: the extreme against the bar's direction is in the first half hour, the other one in the second. Both SUTs read the same files. Every older file is byte-identical (120 pinned hashes); only the manifest and the 45 new files differ.
  - **Limit:** these intrabars are made from the hourly bars, also for the scenarios cut from real data. They test how R7 is read, not real intrahour moves. Real finer data is in the dataset runs (NQ, GC, ES, BTC).
- **(b) Contract of SUT-P** (`contracts/apex.json`), two omissions against the plan's own text:
  - "Range q10 / q90 at H" are projection plots (§1.3 as amended by DEV-57), but the list was empty, so C5 did not test them on SUT-P. They are listed now, as in SUT-R's contract. This makes the check stricter.
  - The probe's `t5 r7From` is a time in ms (R-112) and was not in `time_fields`, so C2 b read it as a value above 1e12. It is listed now and gets DEV-79's stricter time test.
- **(c) S4.2-X without X-PAR.** `check_apex.py` repeats X-PAR without DEV-86's alert rule (R-14) and without DEV-98's re-run, so S4.2-X read FAIL on pairs that `parity.py` passes. X-PAR is judged by `parity.py` alone, in its own family; S4.2-X holds all other X- checks. A FAIL of any other check still decides it.
- **(d) Two causes of expected FAILs, named before the real run.** `check_stress.py` is not changed and every such FAIL stays a FAIL in the
  report. It counts for AC-7 as a documented limitation only if `tools/explain_c4c5.py` finds the cause named here; otherwise it is a finding.
  - **C4 d, "target beyond 50 ATR"** (seen on S02): the check uses a 14-bar mean, which is one tick after 14 bars without a range. On all 28
    flagged bars the target is within 6.6 of the script's ATR (at most 6.50), the band of R-142, and it is dropped when it leaves that band.
  - **C5, "projection out of bounds"** (seen on S05, S09, S10, S11, S14, S26, S43, S46, S49, S50): the check lets the 80% range leave the range
    of the last 500 bars by 10 ATR at most. These artificial series often move farther than that in 60 bars. The tool counts, from the
    candles and the script's ATR alone, the earlier H-bar moves of the same volatility third (MATH F-19, F-37, F-38): on every flagged
    bar of all ten scenarios 10% of them went at least as far, which is what an 80% range must show. A narrower range would pass the
    check and be wrong. The bound of the count is the quantile rule's own; no number was fitted.
  - A real-data scenario can meet the same C5 bound; the same tool decides there too.
- **Controls:** `runner/tests/test_runner.py` (another failing X- check beside X-PAR keeps the row FAIL; nothing left to judge is NOT RUN) and
  `tools/tests/test_explain_c4c5.py` (NOT EXPLAINED for each of: a target that is really far, a target kept outside the band, another failing
  clause, another count, a range 1.1 times too wide, a range moved by 2 ATR, one runaway value, a calm series).
- **Time:** 2026-12-23, before the real run.
- **Results seen:** no Phase 6 result; synthetic scenarios only (SUT-R on all 26, SUT-P on some).

### DEV-103 · What the settings sweep on the synthetic data showed (§1.2 classes (b) and (c), §4.1, X-PAR, VP-C4; ARCH R-165; follow-up to DEV-86, DEV-98, DEV-101, DEV-102)

The default settings and nine variants (all but V-EVENTS, which uses a real-data scenario) ran on the 25 synthetic scenarios, build `3d5718de`. No defect of the script was found that needs a new build. The points below were in the tools or in SUT-R, or were open in ARCH.

- **(a) SUT-R's higher-timeframe series ignored the variant's settings** (`parity.py`, `sutr_side`). They were built with the default inputs, so with Trading style = Custom (V-H5) the rows of the wrong timeframes were compared: 36 VP-R7 rows FAIL on S08 and S14. They now use the run's own inputs, and S08 has 0 FAIL.
- **(b) Alert lines with a price on bars that only the re-run explains.** DEV-86 lets PineTS's price format (R-14) differ; DEV-98 lets the re-run explain a line on flat bars. A line that needs both could not match, because the re-run's text was compared without the R-14 form (V-ALERTS, S02: 2 lines, "17357.0" against "17357.00"). The re-run's lines now take the R-14 form by the same mechanical rule. No tolerance changes, the line must still be equal character by character, and it is listed as before.
- **(c) K4 at FX scale stays FAIL.** On S33 and S37 with H = 5, `reachUp`, `reachDn` and their probes differ in the last digits, because PineTS stores the ATR with 10 decimals. DEV-97 said before the event that K4 has no such path. That stays. With the path the re-run gave SUT-P's value on every one of these bars (63, 62, 34, 20), which names the cause; the path was then taken out again, and the rows read FAIL in every report.
- **(d) Drawings, ruled by ARCH R-165.** SUT-R follows it: the print bar of a session level, the ranked list, the Classic label's lines, the no-target label, the Classic inversion boxes. `ifvgBox` joins the compared roles in `title_map_sutr.json`, which makes the comparison stricter: before, SUT-R had no such object. For R-165 (c) SUT-R draws what the script draws; the deviation from §13.3 is written in the ruling and in the guide.
- **(e) C5, a drawing out of bounds** (V-DRAW, V-DRAWC on S09, S10, S49, S50; V-MAXOBJ). `check_stress.py` is not changed and the FAIL stays. `tools/explain_c4c5.py` now names a cause in two exact cases: a point of the drawn 80% range whose ends are the last bar's two exported range values, when that range passes DEV-102's count; and a line, box or label exactly at a high or low that a candle of the file printed. Anything else stays NOT EXPLAINED.
- **(f) SUT-R's stress results now carry `mintick`,** so that `check_stress.py` uses the same floor for the ATR on both sides (S14: 307 against 1,174 values, one cause).
- **Controls:** `test_parity_r15.py` (own settings), `test_parity_both.py` (another price, a silent re-run, another bar, no recorded price, a recorded price that is not the printed one, another version, another tick, before the flat bars: each FAIL), `test_explain_c4c5.py` (one tick beside a printed price, another count, over the cap, a point beyond the range's end, a polyline that is not the range, a range 1.2 times too wide: each NOT EXPLAINED), SUT-R's own unit tests for (d).
- **Disclosure:** the script's code was read before R-165 was written. SUT-R's author did not read it.
- **Time:** 2026-12-23, before the real run.
- **Results seen:** no Phase 6 result; synthetic scenarios only.

### DEV-104 · A C5 verdict that only SUT-P fails, on drawings SUT-R does not have (§1.2, §4.1, VP-C4; follow-up to DEV-102, DEV-103)

- **What was seen.** With every layer on (V-MAXOBJ), `check_stress.py` gives C5 FAIL for SUT-P and PASS for SUT-R on S02, S12 and S43b, so VP-C4 ("identical check verdicts") FAILs for this variant. X-PAR on the same 25 scenarios has 0 FAIL, and the drawings that both SUTs hold are equal.
- **Cause.** The 4, 3 and 3 values out of bounds belong to lines and labels of the extra layers at old levels. SUT-R draws only the DOL target and what goes with it (the compared roles of `title_map_sutr.json`), so it has no such object. Each value is exactly a high or a low that a candle of the file printed (DEV-103 e). The bounds of C5 reach 10 ATR beyond the last 500 bars; an old level can lie farther away.
- **Ruling, before the real run.** `check_stress.py`, the VP-C4 rule and their FAILs stay as they are. A VP-C4 FAIL counts for AC-3 as a documented limitation only if all of these hold: every differing verdict is C5_bounds with SUT-P FAIL and SUT-R PASS; `tools/explain_c4c5.py` names a cause for every value of it; the drawings row of the same pair is PASS. Any other differing verdict (another check, SUT-R FAIL with SUT-P PASS, a value without a cause) is a finding.
- **Disclosure.** AC-3 allows only named PineTS divergences as residuals. This is a second named kind, written after it was seen on synthetic data. The final report lists it by name next to AC-3.
- **Also seen, no change:** VP-0a/missing-timeframes FAILs in the dry rehearsal only, on the two synthetic files of the dry VP-R3 pair, which have no 30-minute data.
- **Time:** 2026-12-23, before the real run.
- **Results seen:** no Phase 6 result; synthetic scenarios only.

### DEV-105 · What the real run needed, and what was read before the merge (DEV-62, DEV-83, DEV-84, DEV-99, DEV-102 to DEV-104)

The real run of build `3d5718de` was made by 19 machines (plan `876fde7e`, 1,422 tasks). It needed three rounds. Nothing below changes a threshold, a tolerance, a control or a rule of a verdict.

**(a) Harness and run**
- *Round 1* stopped on a reading bug of the runner (VP-0d read as not clean); fixed in ed0a2a5. *Round 2* was replaced after two more faults: the NQL data had no symbol for its session rules (da87db9), and `plugin/vpd` ran out of memory on the full-size dumps (b6abcc4, same numbers, less memory). *Round 3* is the run that counts: every machine on the same harness bytes. Work whose inputs had not changed was reused by its key, and every verdict was scored again.
- *S32 on machines 0-6* needed a larger node heap: `shard/ram_case.py` raises the declared memory of a named task; the need is in no command and no verdict. *Machine 11* needed 20 GB of swap for BTC_1h_last20000, because its commands run under a 13.35 GiB memory cap.
- *The merge* refused at first: `VP-0d` writes a shared summary that holds the machine's speed as `ms` (left out of the comparison) and as `bars_per_s` (not left out). In the 19 copies 8 values of 603 differed, all of them these two fields. `merge_dev105.py` leaves out the second as well; every other field must still be the same on all machines, and `test_shard.py` checks that a changed verdict, count or missing field is refused. The starter stood in `dev-notes/` during the merge, because the keys of finished results cover the code files of `shard/` and `phase6/`.

**(b) `explain_c4c5.py` has a gap.** Its count of earlier moves leaves out the HOLE rule of ARCH §9.2 (a move with missing candles inside is not counted). S29_overnight_CL_real C5_bounds therefore reads NOT EXPLAINED (61 values, H = 60). With the rule, `dev-notes/triage_c5_hole.py` gives the script's own sample sizes on every bar and all 61 values are the Hazen quantile: 0 without the cause. S45_long_real_1m_20k C5_bounds (V-H120, H = 120) is the same case: one HOLE at bar 8870 (the Good Friday closure), equal sample sizes on every bar, 2,554 of 2,554 values are the Hazen quantile, 0 without the cause. The script was run on SUT-P's file only (SUT-R does not export the sample sizes); the tool gives the same rows and counts for both sides. The rows stay FAIL. They are findings with a proven cause, not covered by DEV-102.

**(c) Disclosure.** DEV-99 sealed the results until the gate record was committed; that was kept. Between the gate record and the merge these were read: the rows, reasons and logs of the packages as they came in; the statistics of machine 9 (`plugin/vpd`, `plugin/rt`); and `explain_c4c5.py`, which ran on the helper machines. Machines 14, 13, 6, 9, 8, 2, 11, 0 and 3 were triaged before the merge. Repeated on the control machine: S29 for V-FAST; the twin on the first 1,400 bars of BTC_1h_last20000 at starts 0, 1000 and 1009; two real dumps through `vpd` (old against new) and a full-size memory test on copies of a real BTC dump; one BTC_1h_last20000 run as a memory test, its values not used. After the gate no byte of the script, of SUT-R, of the plan or of a check changed because of a result.

**(d) Triage of the merged run.** 47 rows and 29 red-team sides fail. `FAILURES.md` holds a cause for each. No cause is a wrong target, level or alert of SUT-P, so the build stays `3d5718de`.
- *Class field.* §4.9 names four root-cause classes. Limits of a check, of the harness or of the test data are in none of them. They are written as what they are, and `p6_reports.py` therefore shows those entries as open in the class field. The classes were not widened after the results were seen.
- *VP-0a* fails on the synthetic pairs SYN and SYN-NQ only: the plan shipped them without a series finer than 1h, so R7 had no 30-minute data (DEV-62). DEV-104 saw the same in the dry rehearsal and expected it there only; that expectation was wrong. Run again with 15-minute bars: no timeframe missing in any of the 4 runs; X-PAR PASS under R-14 on SYN-NQ (2,306 bars) and PASS on SYN (7,867 bars), 0 rows FAIL; rows never exercised keep the family INCOMPLETE.
- *X-PAR (parity.py, 34 of 471 pairs; DEV-102 c).* 24: the decision-overflow rows on S29, S32, S38 (the probe has 32 slots, SUT-R 16). 8: S19 (12 bars), where the script draws the grey no-target label and SUT-R draws nothing. 2: K4 at FX scale (DEV-103 c). On NQ_1h, ES_5m and BTC_1h_last20000 the same four overflow rows fail on 1, 2 and 2 bars; nothing else does.
- *X-DST.* The first day and week boundary of a file has no flag, by the script's rule; the check expects one.
- *X-HOLD and X-DOL on S39, S40.* The check replays the hold from at most 32 exported near levels. S39 and S40 have bars with 33 or more, so it cannot decide there. Five variants were run again on both: 117 flagged bars, all undecided, 0 decided against the script. The other hold clauses PASS.
- *X-VOLINV and VP-C5 on S17.* The ruled alert words are "no volume data" (R-122, R-130). The check's word list lacks them: 25 texts of 322, all with these words. On SUT-R the flagged plot is its alert mask, where bit 13 is the data-quality alert itself.
- *X-WARM.* The check wants a warm-up line on the Classic label; R-165 (d) rules that it has none.
- *X-SCALE.* The plan's trio S33 to S35 rounds prices to different ticks. The exact trio of DEV-32 had not been planned into the run. It was run afterwards on the same hooked file: 3 pairs of 2,000 bars, 0 differences in target, Draw Score and side.
- *VP-C4 for V-MAXOBJ* does not meet DEV-104: S19's drawings row fails for the reason above. It stays a finding.

**(e) A gap that no planned row shows.** On the weekly scenario S39 (472 bars) X-PAR compares nothing, because its first 513 bars are left out. Read without that limit, the shown target differs on 20 bars. On all 20 SUT-P shows a monthly level and SUT-R a weekly one: SUT-R cannot build months on a weekly chart (its notes, R-L1). Months rebuilt from the scenario's 60-minute bars give SUT-P's price every time: 3 are a month's high or low, 3 are monthly gaps cut back to the deepest weekly print since. SUT-P is right there, and SUT-R has a gap. Weekly charts therefore have no second build behind their monthly levels.

**(f) Wording.** §6.2 stays locked: AC-4, AC-5 and AC-7 did not pass, so neither the guide nor the script says "non-repainting". The guide reports what was tested, what came out, and what was not tested. AC-11, AC-12 and AC-15 pass in their own families and fail only through VP-0a; the guide states their measured numbers as results on past data, with the random-level comparison beside the Draw Score. AC-13: the observed shares are in the guide.

**(g) Supplementary runs** (exact trio, SYN pairs, S39, S40, S17) were made after the results were seen, with unchanged code. They explain rows. They change no verdict.

- **Time:** 2026-12-23, after the merge.
- **Results seen:** all rows of the real run.

### DEV-106 · The market data panel, the Neon look and PoT: what was tested and what was not (ARCH R-166 to R-168)

The user ordered these after the real run of build `3d5718de`. They are display parts, and the full plan was **not run again**. The results of the real run are results of that build.

- **(a) Same engine.** Old and new script ran on the same 9 windows (NQ and ES 5m, NQ, BTC and GC 1h, NQ daily; 1,500 to 1,700 bars each). Every plot and every alert event is equal; only drawings and the new table differ. With Look = APEX or Classic and the panel off, the drawings are equal too. This is a proof on these windows, not on all data.
- **(b) PoT.** The model, its table and its test rule were fixed before the 2012 to 2022 data was opened: use it only if log loss and mean hourly error are lower than the flat model's on NQ and on ES, and log loss is lower in at least 9 of the 12 market-years. Both held; it was lower in 12 of 12. That data is the index CFD of the Nasdaq 100 and the S&P 500, not the futures. An earlier hour table was rejected by its own rule on June to December 2026. The rule for other charts was fixed before those results: |said - seen| at most 0.03 pooled and 0.08 in every tenth with 300 bars or more, for the group and for each market. Index 15m and gold failed, so PoT is not shown there. The Pine numbers equal an independent Python calculation (1,601 bars of NQ 5m, largest relative difference 2e-11).
- **(c) What PoT is not.** It is a touch chance. With a stop as far away as the target, 44.9 of 100 won and 48.3 lost, before costs.
- **(d) No edge.** About 726 filter and rule variants with order flow, options and macro data, an opening-range breakout (2010 to 2022) and the DOL itself (six years of 2012 to 2022): nothing is proven. Numbers in `validation/market_data_edge/README.md`. The June to December 2026 data and the six years 2012 to 2022 are now used and can not serve as a fresh test again.
- **(e) S19 check changed.** `behavioural/S19.sh` allowed 4 table positions; R-166 adds the fifth. The other checks are as they were. Its comment check ("S20 removes no assert") was failing on build `3d5718de` already, because the comment was reworded in S20; the comment has its words again.
- **(f) Defect found and fixed before delivery.** On a 1-minute chart, PineTS returned an empty element for a request of the chart's own symbol and timeframe, and the panel stopped on it. The panel now reads the chart's own bar there and skips empty elements.
- **Not tested:** a compile on TradingView or in the user's chart app; the panel's live behaviour inside an open bar.
- **Time:** 2026-12-24, after the real run.
- **Results seen:** all of them.

### DEV-107 · Longer hold, PoT on 1h and 4h, tight stops and new outside data (ARCH R-169)

Ordered by the user after build `f68ff75c`. The full plan was **not run again**; its results are results of build `3d5718de`. DEV-106 (d) says "about 726" variants; the sum by helper is 710, so read it as "more than 700".

- **(a) Rules first.** Each script in `validation/market_data_edge/code/` holds its rule in its first lines, written before any result: `hold_len.py`, `pot_htf.py`, `positions.py`, `signals.py`, `flow_real.py`.
- **(b) Code corrected before any result.** Independent checkers found that the scripts rebuilt the shown target from each side's best level, that Monday-dated position reports were used a week early, and that single-week bootstrap units gave too small p-values. All 111 price runs were repeated with the price and id of the shown target read from the script (`shown.pine`).
- **(c) Hold length: no variant passed.** N 6, 12, 24 and "never" all lowered "touched within 60 bars" by more than the allowed 5 points on 5m (69.8 to 63.5, 60.5, 58.4 and 58.0) and on 4h. The default stays BALANCED. LOCK ("never") was added as an option at the user's wish for fewer changes: 5.3 instead of 13.6 changes per 100 bars on 5m.
- **(d) PoT on 1h passed, on 4h failed** (worst tenth 0.12 on the Nasdaq 100; limit 0.08). The rule named the tenths and the overall gap, not hours of the day. On 1h it is 2 to 3 points too low. The same rule was then run on LOCK targets (`pot_lock.py`): 5m passed, 1h failed on the S&P 500 (4 points too low). 5m YM and RTY, 1m NQ and ES, and Bitcoin 5m and 15m failed as groups. So in LOCK, PoT shows only on 5m charts of the Nasdaq 100 and S&P 500.
- **(e) Stops.** The rule S / (S + D) held within 1 point of 100. It is a documented result only (R-106 keeps stop maths out of the script).
- **(f) New outside data: 80 signals tried, 4 found, 0 confirmed.** Three collected series held values that were not public yet and were corrected, one was rejected, before any scoring. Series that could not be fully checked for later corrections: 6; none of them was found either.
- **(g) Earlier 4h numbers withdrawn.** Results for 4h given to the user before 31 December 2026 read each side's best level. README section 7 replaces them.
- **(h) Old against new script.** Build `f68ff75c` against the new one in BALANCED, offline: NQ 1m, 5m, 1h, 4h and 1D, ES 5m, BTC 1h, GC 1h (700 to 1,200 bars each). Every shared plot is equal and every alert fires on the same bar; the dates and the new-target text in the alerts changed as in R-169 (c) and (e); the only new plot is "DOL price [L1]".
- **(i) A sweep and gap setup** as a trade rule (8 tests) and as a filter for the DOL target (1 test), coded twice independently: none passed (README section 9). Nothing was added to the script.
- **Not tested:** a compile on TradingView or in the user's chart app; FAST on 1m and Bitcoin for PoT.
- **Time:** 2026-12-31, after the real run.
- **Results seen:** all of them.

### DEV-108 · Operating Mode STEADY as the default (ARCH R-170)

Ordered by the user after build `7507418a`. The full plan was **not run again**.

- **(a) What changed.** N_hold is 12 in the new default mode STEADY. BALANCED, FAST and LOCK are unchanged: BALANCED in the new build equals the build before on 1,200 bars of NQ 5m (all 15 plots).
- **(b) Not a test result.** 12 is the N 12 row of DEV-107, whose numbers were known. DEV-107's rule for a new default was not met ("touched within 60 bars"); the user chose fewer changes over it.
- **(c) Same targets.** The new script in STEADY gives the same side, price and id as DEV-107's N 12 runs on all 8 pieces of 5m (4,000 bars each).
- **(d) PoT on STEADY targets.** Rule of DEV-107 (d): 5m passed, 1h failed on the S&P 500 (4.1 points; limit 3). 5m YM and RTY, 1m and Bitcoin: NOT RUN, so hidden.
- **(e) Results seen:** (b) before the choice, (d) after its rule. **Time:** 2026-12-31.

### DEV-109 · Edge hunt: 23 published trading rules, one locked test (outside the script)

Ordered by the user. Not a test of the indicator; `APEX_ULTIMATE.pine` was not changed. Everything is in `apex/validation/edge_hunt/`.

- **(a) Rules first.** `PLAN.md` fixed the 23 rules, costs, gates and labels before any result. Six were dropped before the run and count as failed (p = 1).
- **(b) Locked data.** Prices from 2023-01-01 on were encrypted. Hashes of plan, code and open-data results were pushed in commit `93a4edcd` before the lock was opened, once, for the 14 tests that qualified.
- **(c) Result: 0 PROVEN, 0 REPLICATED, 10 CANDIDATE (not an edge), 13 failed, stopped or dropped.** Best for a day trader: NQ noise-area momentum, 7.7% a year after costs from 2023 on, p 0.16 on the days after its publication (limit 0.05).
- **(d) Checks.** Noise and planted-edge controls passed (planted: 82 of 100, 80 needed). Rules coded twice. A separate program gave the same returns and labels on the locked data.
- **(e) Used up.** The 2023 to 2026 prices are no longer a clean test for these rules or close relatives.
- **Time:** 2026-12-31. **Results seen:** the plan before any; now all of them.

### DEV-110 · A nearer first target, TP1 (ARCH R-171)

Ordered by the user on 2027-01-01. Everything under (a) to (d) was written before any TP1 number was seen. The full plan is **not run again**.

- **(a) The TP1 rule, one version, nothing tuned.** When a new target is shown, D is its distance from the close. If D is under 1 ATR there is no TP1. Otherwise TP1 is the live level on the same side between one third and two thirds of D that is closest to halfway (ties: the nearer one); with no such level, the halfway price. It stays fixed until the shown target changes. It is reached when price trades through it by one tick. It changes nothing in how the target is chosen.
- **(b) It ships only if** TP1 is reached before its target is dropped at least 10 points (of 100) more often than the target itself, on 5m pooled and on 4h pooled, counted on the same ended targets; and every old plot of the script is unchanged.
- **(c) PoT for TP1** is shown only where the PoT rule of DEV-107 (d) passes on TP1: within 3 points overall and 8 in every tenth with 300 bars or more, for the group and each market (5m Nasdaq 100 and S&P 500 only, as PoT is shown in STEADY).
- **(d) For information:** three ways to trade it with a stop as far away as the target (all out at the target; all out at TP1; half and half), and with a stop at half that distance, before costs, and why targets end without being reached. No rule is changed because of these numbers.
- **(e) Prices.** The 8 pieces of 5m and 7 of 4h of DEV-107, and 6 new pieces of 5m (October 2011, 2015, 2019 Nasdaq 100; October 2013, 2017, 2021 S&P 500; 4,000 bars each), reported apart. First 600 bars of each piece are warm-up.
- **(f) Result of (b), written after the runs: PASS.** On the same ended targets TP1 was reached 71.6 against 58.4 of 100 (5m, 1,280 targets), 71.5 against 59.2 (5m, new pieces, 936) and 68.7 against 54.6 (4h, 984). All old plots and alerts are equal on those 8 pieces of 5m and on NQ, BTC 1h, ES 5m and NQ 4h (1,500 bars each).
- **(g) Result of (c): FAIL on the Nasdaq 100** (said 68, seen 72; worst tenth 9 points; new pieces 68 and 74, worst tenth 14). TP1 shows no PoT.
- **(h) Result of (d).** The 18 ways to trade it gave -0.12 to +0.03 R a trade before costs; the one clear positive number (4h, all at the target, stop half as far) is within chance. Details: `apex/validation/market_data_edge/README.md` section 11.
- **(i) Clarified after the code was written:** a level that was already reached as a target is not picked. TP1 is the halfway price on 97 to 99 of 100 targets, because the shown target is normally the nearest level on its side.
