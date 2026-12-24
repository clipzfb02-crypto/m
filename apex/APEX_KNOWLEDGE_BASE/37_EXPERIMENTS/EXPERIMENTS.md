# 37 · Experiments: what E1-E17 and K1-K8 asked, how they were frozen, what they found and what entered the engine

APEX ∞ knowledge base, folder 37. Role: knowledge-base writer, Phase 3b. Key: `KB37_experiments`.

| Header item | Value |
|---|---|
| Governing spec parts | `dev-notes/brief/APEX_INFINITY_SPEC.md` §1.3 (evidence levels), Part XII §20 (research standard: pre-registration, out-of-sample tests, baselines, multiple testing), Part XIX §27 (validation), Part XX §28 (backtesting rules), Part XXIX §37 (`APEX_STATISTICAL_VALIDATION.md`, `TESTS/`), Part XXX §38 (the hostile questions every claim must survive) |
| Governing engine docs | `apex/APEX_ARCHITECTURE.md` (ARCH) §1.3 (the verification register: R10 status per experiment, reconciled 2026-12-05), §20 errata A-1…A-45 (the corrections experiments forced), §20.2 rulings; `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (the ledger: §0.4 status codes, §0.5 register, §1 rows, §3 the minimal-sufficient model) |
| Companion docs | The 17 reports `apex/research/experiments/E<n>_*.md`; the K-track KB documents (table in §3.2); KB 14 `STATISTICS.md` (the statistical methods), KB 20 `FORECASTING.md`, KB 32 `BACKTESTING.md`, KB 33 `VALIDATION_PLAN.md` (VP, the Phase 6 plan that inherits this protocol), KB 34 `PINE_SCRIPT_V6.md` (E13/E14 in Pine terms), KB 38 `FAILURE_ANALYSIS.md` (what failed and the rules it produced), KB 39 `FINAL_AUDIT.md` |
| Status | Every experiment listed here is complete. **Nothing was re-run for this document**; the only computation is the read-only hash inventory C37-1 (§8). Phase 6 (validation of the built indicator) has not started; its pre-registrations are listed in KB 39 |

**Spec coverage.**

| Spec item | Where in this document |
|---|---|
| §1.3 evidence levels on every claim | §1; tags in every table |
| §20 research standard (pre-registration, OOS, baselines, multiple testing, deviations) | §2.1; hash inventory §3.3 |
| §27-§28 validation and backtesting evidence behind each engine decision | §2.2-§2.7; master index §3.1 |
| §37 `APEX_STATISTICAL_VALIDATION.md` inputs | §3 (the index the Phase 7 document will cite); KB 39 §2 |
| §38 "predictive value", "only describes the past", "calibration", "weights", "redundant features", "multiple instruments", "regimes", "long horizons", "beating baselines" | §2.2 (direction), §2.3 (calibration), §2.4 (horizons), §2.6 (instruments, regimes); KB 39 §6 maps each question to its final answer |

**Tags used.**

| Tag | Meaning |
|---|---|
| [E<n> §x] | experiment report section; `apex/research/experiments/E<n>_*.md` |
| [K<n>] | KB research track n; its document is named in §3.2 |
| [ARCH §1.3], [ARCH §20 A-n], [ARCH §20.2 R-n] | verification register, erratum, design ruling (the "R-n" here is always the §20.2 rulings list; KB 34 §5 D-1 lists the three lists that reuse "R-n") |
| [ledger §x / row n] | EVIDENCE_LEDGER section or row |
| VC / V / P / NR | R10 status codes of ledger §0.4: verified with corrections (every correction narrows a claim, none reverses a headline) / verified / pending / not run |
| [C37-1] | this folder's check, §8 |

**What this document does not repeat.** Each report holds its own pre-registration, results, deviations and R10 section; the ledger holds the row-by-row decision trail and the formulas that survived (ledger §3); the KB topic documents (KB 03-33) discuss each result in its domain. This document is the index across all of them: for each experiment, the question, the data, the freeze evidence, the verdict, what it changed in the engine, and where the code and outputs are. It adds one measurement of its own, the pre-registration hash inventory (§3.3), and one synthesis, the cross-experiment pattern (§2.2-§2.7) that no single report states.

---

## 0. Executive summary

| # | Finding | Evidence | Level / status |
|---|---|---|---|
| 1 | 17 experiments (E1-E17) and 8 KB research tracks (K1-K8) were run under a pre-registration protocol: question, data, splits, metrics and pass rules written and hashed before any outcome was computed; deviations listed with both versions; then an adversarial R10 re-run. | Each report's status header; [ARCH §1.3] | process (documented) |
| 2 | 16 of 17 experiments are R10 VC; E2 is P (its adversarial scripts pass, but no written R10 verdict exists). E13 is VC on the old DOL v2 only, and E14 is VC in PineTS only. | [ARCH §1.3]; [ARCH §20 A-38, A-41, A-43, A-45] | VC / P |
| 3 | No tested feature, setup, model or rule predicts **direction** after costs out of sample: E2 0 of 64 candidate × dataset tests; E16 0 of 59 setup cells; E15 no model beats a 6-parameter heuristic; E3, E6, E7, E9, E10, E11 all null for direction; K1, K2, K3 and K8 confirm with other methods. | §2.2 | L2, many independent tests; a null is "no detected effect", not "proven zero" |
| 4 | Four things carry measurable OOS information, and none of them is direction: distance to a level in ATR, the volatility regime (for the level of reach probability), time of day on intraday charts, and the horizon-specific spread of future moves. | [ledger §3] | L2 |
| 5 | The engine's target probability, Draw Score, Approaching band, volatility label, cone and calibration gate all come from E3, E4, E6, E8, E15 and E17; every other feature carries weight 0. | §2.3, §2.4; [ledger §3.11] | L2 → L4 model |
| 6 | Forecast paths: 0 of 99 pre-registered tests beat a random walk (E1), so the Expected Path is flat at the last confirmed close; the pooled cone hides per-instrument failures (49 of 136 dataset × H cells on TEST, E17 R10b), so CME index and energy cones are capped at PROVISIONAL (A-44). | [E1 §5]; [E17 R10b]; [ARCH §20 A-11, A-44] | L2; VC |
| 7 | Costs decide tradeability; the pre-registered tradeability metric TQ ranked outcomes backwards (E12). With the 2026-12-16 user decision (R-106) the trade-risk outputs (stop, CRR, costs) are removed from APEX, so E12, E16 and K7 now inform documentation and research only. | [E12 §B]; [ARCH §20.2 R-106 item 1] | L2; ruled (R-106) |
| 8 | Implementation experiments: E13 (50 synthetic scenarios, 127,045 bars, run on DOL v2) found 10 failure modes in the old indicator; E14 (6 Pine prototypes, PineTS) fixed the Pine mechanics of HTF reads, alerts, calibration display and regime hysteresis. Neither has been run in TradingView. | KB 34 §2; KB 38 §2.2 | PineTS / Python (L2); TradingView NOT RUN |
| 9 | The hash inventory C37-1 finds 23 stored hashes whose frozen copy still matches, 2 DIFF (E2's frozen file is the whole report while the hash covers section A, which matches; E8's `prereg_partA.md` copy differs), 7 hashes with no frozen copy to check, and 4 experiments with no hash file at all (E1, E4, E5, E13). | [C37-1] | measured here |
| 10 | Phase 6 reuses this protocol for the built indicator: VP is frozen (hash `95f9b2da…a47f3` over lines 1-482, re-verified by C39-1) and holds seven Phase 6 pre-registrations. None has run. | KB 39 §2 | pending |

---

## 1. Scope, notation, evidence levels and sources

**Scope.** E1-E17 (the R1-R10 research roles of Phases 1-3) and K1-K8 (the KB research tracks that fed the APEX ∞ knowledge base), plus the R10 re-run folders `R10_E1_forecast_paths` and `R10_E16_setups`. Phase 5 build gates and the SUT-R reference implementation are not experiments in this sense (they test code against a specification, not a market hypothesis); they are covered in KB 34 and KB 38. Phase 6 runs are planned in KB 39.

**Evidence levels (spec §1.3).** L1 observed OHLCV and time; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 hypothesis. Experiment outputs are L2 measurements about L3 events (a level is traded through, a bar closes beyond a pivot); the engine's displayed probabilities are L4 models fitted from them. Nothing in this document is L5 except the open questions in §7.

**Source classes.** [PROJ] this project's own runs (the experiments and K tracks: everything in this document is [PROJ] unless marked) ([PROJ], not [PR]: elsewhere in the KB and in the spec's source classes, [PR] means peer-reviewed); [DOC] platform documentation; [EDU] textbooks and courses; [PH] practitioner material; [PRE] preprints. The reports cite their own method sources, which are peer-reviewed [PR] (for example E2's deflated Sharpe ratio, Bailey & López de Prado 2014, *J. Portfolio Management* 40(5); K8's Reality Check, White 2000, *Econometrica* 68(5); Hansen's SPA, 2005, *J. Business & Economic Statistics* 23(4); Holm 1979; Benjamini & Hochberg 1995; the verifier confirmed these five by generic web search on 2026-12-17); this document cites them only through the reports and adds no external source.

**Verification status.** The R10 status of each experiment is ARCH §1.3's (reconciled 2026-12-05). The ledger's §0.5 register (read 2026-12-03) is older and still lists E8, E10, E11, E13, E14 and E17 as P or NR; ARCH §1.3 and errata A-15, A-38, A-41, A-43 and A-45 supersede it (§5 D-2).

---

## 2. Topics

### 2.1 The research protocol: pre-registration, freeze, deviations and the R10 red team

**A. Concept.** An experiment fixes its question, data, splits, outcome definitions, baselines, metrics and pass rules in a written section before any outcome is computed, stores a SHA-256 of that section with a UTC timestamp, and only then runs. Results are appended; any later change is listed as a deviation with both versions. A separate red-team role (R10) then reproduces the outputs, re-implements the core independently where it can, attacks the design, and records corrections that narrow claims in place, marked `[R10: …]`, keeping the original wording.

**B. Foundation.** Spec §20 (the research standard) and §27-§28 (validation and backtesting rules: OOS, baselines, costs, multiple testing). The protocol exists because a project that tests dozens of variants on the same data will find "significant" results by chance; the prior expectation in every directional experiment (for example E2 A0) was stated before testing so that a null would be recognised as the expected outcome rather than a failure to try hard enough.

**C. Mechanism.** The common sequence, read from the report headers:
1. Data QC only (columns, time zones, gaps, roll jumps, interleaving), written to `out/qc_data.*`.
2. Part A (pre-registration) written; its hash stored in `out/prereg.sha256` (or `prereg_stamp.txt`, `prereg_sha256.txt`).
3. Outcome runs; Part B results.
4. Deviations (Part C or D) with both versions; addenda hashed separately when a new question is added after a result (E7 addendum, E9 pre-outcome deviations, E10 section E, E11 addendum C6, E12 A10, K4 PREREG2/3, K6 addendum, K8 R10).
5. R10: byte-for-byte re-run, independent re-implementation, adversarial and placebo tests, corrections. Two experiments got whole R10 folders (`R10_E1_forecast_paths`, `R10_E16_setups`).
6. Status reconciled into ARCH §1.3 and §20 errata.

**D. Mathematics.** The shared statistics live in E5's library `apex/validation/python/apexstats.py` (Wilson intervals, moving-block bootstrap, Holm, Benjamini-Hochberg; 54 of 54 unit tests pass [E5 §2]). Experiments add their own: deflated Sharpe ratio with N = every variant tried (E2: 8 candidates + 2 baselines × 3 horizons × 2 engines = 60) [E2 A9]; matched placebos and sign-flip nulls (E6, E7); Reality Check and SPA over whole variant families (K8). The methods are discussed in KB 14 `STATISTICS.md`; this document only records which experiment used which.

**E. Data.** Four families recur, all [PROJ] local files:
- CME 1-minute bars, NQ, ES, YM, RTY, CL, GC, 2026-01-20 → 2026-04-15 (5m and 15m are resampled from them) [E1 §1.1; E12 A1];
- CME 1h bars, ES, NQ, YM, RTY 2025-03-21 → 2026-04-15, CL from 2025-06-01; GC 1h is excluded because it interleaves two contract months (747 jumps over 1.5%, 290 jump-and-back) [E1 §1.1];
- NQ 1-minute back-adjusted 2022-12-26 → 2025-12-11 (the longest intraday series) [E2 A1; E8 A.1];
- BTC spot 1h 2016-01-01 → 2025-01-07, 79,057 bars, no gaps [E1 §1.1].
K4 adds 36 futures roots across asset classes; E10 adds FX and 1-second tick references for the delta-proxy test. The data engineering (rolls, guards, Panama adjustment) is KB 35's subject.

**F. Implementation.** Reports in `apex/research/experiments/`; code in `apex/validation/python/experiments/<E>/` and `apex/validation/python/kb/<K>/`; outputs in each folder's `out/` (E12: `results/`), which is git-ignored and regenerated by the commands in each report. E13's code is `apex/validation/stress/`; E14's prototypes are `apex/research/prototypes/P1…P6_*.pine`. Because `out/` is not in git, the hash inventory (§3.3) depends on the local working tree.

**G. Reliability.** The freeze evidence is uneven (§3.3):
- 23 stored hashes still match a frozen copy beside them;
- E2's frozen copy is the whole report, so it differs, but section A of the report matches the stored hash;
- E8's `prereg_partA.md` copy does not match the stored hash; E8's own R10.1 reports a recompute match against the report's Part A, which this document did not re-derive (§7 Q2);
- 7 stored hashes have no frozen copy to re-hash (the hash covers a report section, and the inventory does not cut sections except E2's);
- E1, E4, E5 and E13 have no hash file: E1's report quotes its own hash and commit, E4 and E5 rely on the report's dated sections, E13 on the commit of its CHECKS file (`30ee4d6`, wording refined after the first smoke runs, disclosed);
- E6 and E12 stored their hashes on resume, before any computation (disclosed in their headers); E14 stored three successive hashes of PREREG.md (the last, `2f4b6532…`, matches); K7 stored several, and its KB document does not quote the last stored prefix `3c8b34b8…`.

**H. Failure.** The protocol bent in disclosed ways, each recorded in the report and in ARCH §20:
- E17's TEST split was evaluated twice (C1/C2), and "Swing H = 60 acceptable" is a post-TEST judgement [ARCH §20 A-45];
- E10's one pass (H1.4, Holm 0.045) was a lucky seed; over all nine primaries Holm is 0.075 [A-35];
- E6's reported nearest miss came from the most favourable of 11 placebo draws [A-27];
- E8's holdout +13.4 [+2.8, +24.0] is a replication on fresh data whose clock and null were fitted on that data, not an OOS forecast test [A-30];
- E9's T5 Wilson intervals were 2.6-5.8× too narrow under dependence [ledger §0.5 E9 row];
- E4 and E9 were stopped by usage limits and E6 by an earlier interrupted attempt; E9 resumed by checking section A against its stored hash, E6 froze its hash on resume before any outcome run, and E4 listed its unregistered changes as deviations and re-ran everything [report status headers].
The lessons are rules in KB 38 §2.6.

**I. Validation.** R10 status per experiment is in §3.1. The R10 passes reproduced every headline number; no correction reversed a verdict [ledger §0.4 VC definition; ARCH §1.3].

**J. APEX integration.** The protocol is not an engine module; it governs how every engine constant was chosen. In the engine it survives as: M21 Calibration Engine's gate thresholds and live ledgers (the same Wilson / effective-sample logic, E4 §6.3-6.4); M26 Debug and Diagnostics (the R-93 export that lets Phase 6 re-derive engine decisions offline). Phase 6 itself uses the same protocol: VP is frozen by hash and its Deviations appendix plays the role of each report's Part C (KB 39 §2).

**K. Sources.** [PROJ] reports E1-E17, status headers and R10 sections; [ARCH §1.3, §20]; [ledger §0.4-§0.5]; [C37-1].

### 2.2 The directional-evidence null family

**A. Concept.** The single most consistent result of the research phase: nothing tested predicts the direction of the next move, at any horizon tested, after costs, out of sample, on these instruments.

**B. Foundation.** Liquid futures and BTC are close to random walks at the bar horizons APEX shows; any directional edge large enough to survive costs would be arbitraged. Each experiment stated this prior before testing (for example E2 A0), so the nulls confirm the prior rather than overturn a hypothesis the project believed.

**C. Mechanism.** The family, by experiment (all OOS, after the costs each report defines):

| Exp | What was tested for direction | Result | Narrowing by R10 / errata |
|---|---|---|---|
| E2 | 8 BUY/SELL candidate logics (FAST/BALANCED, confirmation, persistence) vs 2 baselines, 3 horizons, 2 engines | 0 of 64 candidate × dataset tests pass (raw p < 0.05: 0 of 64, about 3.2 expected by chance); the nearer-liquidity rule C3 is significantly negative in FAST, −0.086 R per trade [−0.146, −0.029], n 9,932 | P: no written R10 verdict [ARCH §1.3] |
| E3 | DOL hypotheses H1-H6 (does the draw on liquidity tell direction?) | no pre-registered pass rule met; distance and the volatility regime carry reach information, not direction | VC |
| E6 | sweep subtypes and lifecycle transitions | no transition carries directional weight; the failure hazard after acceptance equals the matched placebo | VC; [A-23, A-26, A-27] |
| E7 | pivots, BOS/CHoCH, displacement, ranges, premium/discount | no direction; the one structural effect is BTC 1h only, CME inside its null | VC; [A-28, A-29] |
| E9 | 22 trend/momentum features, RSI divergence | about 2.6 effective dimensions (participation ratio 2.51-2.75 in 15 datasets); 0 of 38 useful at both horizons | VC; [A-32] |
| E10 | volume, VWAP, volume at price, delta proxies | null; H1.4 not significant over all nine primaries | VC; [A-35, A-36, A-37] |
| E11 | MTF agreement, intermarket lead-lag, SMT at sweeps | MTF weight λ = 0; SMT weight 0; C6 null | VC; [A-39, A-40, A-41] |
| E15 | ML models vs heuristics (12 datasets, 6 instruments) | direction (b): 0 of 12 vs ZERO and TREND; no model beats HEUR2 for reach | VC |
| E16 | 20 setup types × 3 TF families (59 cells), 229,587 primary-variant trades | 0 qualify as BUY/SELL, 0 as positive context, 1 as inverse context (TC_RETEST on 1h, worse than random), 58 dropped | VC |
| E17 | direction skill per horizon and target | direction Brier skill −0.020 to +0.004 in every cell, 0 of 160 tests [ledger row 177] | VC |
| K1 | 14 econometric features; logistic sign model | lasso and elastic net keep 0 of 14 features on five CME series; logistic log loss worse than the base rate on 6 of 6 series | KB 16 |
| K2 | entropy and information measures | every one of 528 OOS comparisons fails for direction (D1) and big moves (M1) | KB 18 |
| K3 | online and offline learners | no ML deploy; online re-learning on a frozen fit hurts (worse on 9 of 12) | KB 19 |
| K8 | family-wide data snooping over 228-240 variants per family | no variant beats "no trade" on net R in any of the 6 family × split cells: Hansen SPA_c p 0.505-0.9995, White's Reality Check p ≥ 0.96 [KB 32 §0 Q1, K8-T2]; E16's null is not an artefact of testing cells one by one | KB 31, KB 32 |

**D. Mathematics.** Multiple testing is controlled within each pre-registered family (Holm for the primaries, BH for exploratory sets, DSR with N = all variants tried, RC/SPA over whole families). Power is the binding limitation: E8's level-type null (0 of 33 at Holm) does not exclude per-type effects up to about 5 pp, because 80% power at the Holm level needs 6.5-8.7 pp [A-31]. A null therefore bounds the effect size; it does not prove zero.

**E. Data.** As §2.1 E. The CME 1h sets span about 13 months, so regime coverage is limited (one tariff shock, one rate cycle); BTC 1h spans nine years and carries most pooled pivot samples (about 78% of 1h rows in E3's pooled fit) [ledger §3.2].

**F. Implementation.** The engine's zero-weight list [ledger §3.11]: structure state, BOS/CHoCH, MSS, displacement, premium/discount, range breaks; every sweep subtype; level type, hierarchy, age, freshness, touches, stack, confluence, prior sweeps, FVG type; momentum, trend, stretch, divergence, MA stacks; volume, RVOL, VWAP, profile levels, delta; HTF agreement, lead-lag, correlation; all 20 setups and all abstention filters; ML models; direction at any horizon. These may be computed and displayed as context; none enters a score, rank, probability or direction.

**G. Reliability.** Strong as a family (fourteen independent lines of evidence, different methods, different authors-of-record), weak per item (each null has a power limit). The two places a directional reading survived anywhere are both narrowed to one market or one post-hoc slice: E7's structural effect (BTC 1h only) and E10's FX lean in HF3 (+10.1 pp on 6 of 7 FX contracts, a post-hoc slice) [A-29, A-36].

**H. Failure.** What would break the conclusion: a regime not in the 13 CME months; instruments not tested (single stocks, most FX at intraday frequency); a directional effect smaller than the power floor but still worth trading at scale. None of these is a reason to show a direction on the chart: the spec forbids claiming an unmeasured edge (Part XXX).

**I. Validation.** R10 re-ran every line except E2's written verdict; K8 re-tested E16 family-wide. The marker placebo pre-registration P6-M1 would have been the live test of any marker; R-106 removes the markers, and VP DEV-56 puts P6-M1 out of scope: never run and never counted as passed (KB 39).

**J. APEX integration.** The null family is why the engine's direction outputs are context only (ledger §3.11) and why the old marker rule was a qualified state, not a signal (ledger §3.12, ARCH principle 8). The user decision of 2026-12-16 (R-106) removed BUY/SELL markers altogether; the evidence is consistent with that decision (no marker had a positive tested record to lose), though the decision was the user's, not a research verdict. Modules affected: M18 Directional Engine (context), M19 Setup Engine, M22 Risk Assessment and M23 Signal Engine (all not built under ARCH §20.2 R-106 item 1).

**K. Sources.** [E2 out/summary.md]; [E3 §C]; [E6]; [E7]; [E9 §B]; [E10]; [E11]; [E15]; [E16 headline]; [E17]; KB 16, 18, 19, 31, 32; [ledger §3.11, §3.12, row 177]; [ARCH §20 A-23…A-41].

### 2.3 Target reach and probability calibration

**A. Concept.** The question that does have an answer: given a liquidity level at distance d (in ATR) from the last confirmed close, how likely is price to trade through it within H bars? APEX's target probability (PoT), its Draw Score (a temporal percentile of that probability) and its calibration display all rest on this.

**B. Foundation.** For a driftless random walk the probability of touching a barrier at distance d within H steps is 2·Φ(−d/(σ√H)); the empirical surface departs from it through volatility clustering and the intraday clock. Distance in ATR makes the surface comparable across instruments (K4: an ATR multiple travels; ATR scales with bar length as minutes^b, b = 0.548 median, IQR 0.533-0.559, 35 of 36 roots in [0.40, 0.60]) [KB 23].

**C. Mechanism.** By experiment:
- **E3 (compact curve):** logit p = a + b1·ln d + b2·(ln d)² + c·lvr + e·side at H = 60, fitted per TF group, side weight set to 0; illustrative 1h values 0.89 / 0.82 / 0.66 / 0.40 at d = 0.5 / 1 / 2 / 4 ATR [E3 B.7; ledger §3.2]. Outcome = strict trade-through; an exact touch is not a hit [E3 D.5].
- **E4 (regime, prior, calibration):** fallback prior p₀(d) = 2·Φ(−d/(0.625·√H)) within 1-6 pp before learning; Hys-B volatility labels (enter COMPRESSED ≤ 15th percentile, leave > 35; EXPANDED ≥ 85, leave < 65; dwell 10); online isotonic or 10-bin recalibration is worse than its own prior in 48 of 48 comparisons, so it is excluded [E4 §6; ledger §3.3-§3.4].
- **E6 (Approaching):** d50(H) = 0.33·H^0.57 ATR, kept as a pooled fit [A-24].
- **E8 (which side first):** at long horizons P(upper first | resolved) ≈ d_dn/(d_up + d_dn); at short horizons an empirical race surface; "neither within H" 18-41% at H = 12 [ledger §3.2].
- **E15 (models):** no model beats HEUR2 (distance spline + ln(ATR14/ATR100) + side); the old engine's analytic PoT is never displayed (calibration slope 0.51-0.73, in range on 0 of 12 datasets) [E15 D3.1].
- **E17 B2:** a surface fitted at 5 bars under-predicts by 42-45 pp at 60 bars, so each horizon needs its own table; never rescale by √H [ledger §3.2].
- **E14 P3 (display gate in Pine):** a naive Wilson half-width on the raw probe count opens the gate on 73.8% of bars; computed on n_eff = n/H (overlapping probes counted once per horizon) it opens on 2.1% [E14 §0 item 1]; the gate's clauses are ARCH C-04 (≥ 100 effective events and non-events, slope in [0.8, 1.25], ≥ 20 blocks, …) [ledger §3.4].
- **K3:** pure online learning from zero (SGD-0) reaches +3.84% median log-loss gain over HEUR1 (8 of 12 with CI > 0), but re-learning on a frozen fit hurts [KB 19].

**D. Mathematics.** Formulas in ledger §3.2-§3.4 and MATH; the level learner OE50 (p = p_prior + (K_b − E_b)/(m + n_b), m = 50, seven distance buckets) is cohort-delayed: each outcome is applied only at t + H. Effective sample size is counted in bars, not probes (deff about 2 for sparse probing, 8-12 for a fixed-level ledger).

**E. Data.** E3: 1h NQ, ES, YM, RTY, CL and BTC; 5m-like sets [E3 A.0]. E15: 12 datasets, 6 instruments, 1h/15m/5m [E15 headline]. E17: DEV first 70% / TEST last 30% after a 600-bar warm-up [E17 A1].

**F. Implementation.** M17 DOL ranking: the leading target per side is the candidate with the highest reach probability, which within a side is the distance order because lvr and the clock move all candidates together (E3 B.6); its Draw Score is a temporal percentile of that probability against its own history ring, an integer 0-100 labelled "rank", never "%" (ARCH §1.2 item 4, A-16); M21 Calibration Engine (prior tables, OE50, gate, interval floor ±5 pp); M16 Regime (Hys-B label; the continuous percentile feeds anything quantitative). Pine mechanics: KB 34 §2.5.

**G. Reliability.** The 1h level misses unseen instruments by 5-10 pp, so the chart's own level correction is mandatory [E3 B.7]; on 5m-type charts the universal curve stayed within ±4 pp on six held-out instruments [E3 line 644]. The gate opens on 100% of the last 1,000 bars on 1h charts but on 43% of 5,000-bar 5m charts (atlas 13, exploratory) [ledger §3.4].

**H. Failure.** The old v2 indicator showed PoT 0% for targets 50-100 ATR away and na when ATR = 0 (E13 FM4, FM10); the APEX candidate band 0.25 ≤ d ≤ 6 ATR (E3; ledger §3.2; VP X-BAND) and the data-quality gate are the rules that prevent both (KB 38 §2.2).

**I. Validation.** E3, E4, E15 VC; E17 VC (TEST twice, disclosed). Phase 6 P6-P1 (K4 availability and false-label rate) is pre-registered and NOT RUN (KB 39 §2).

**J. APEX integration.** M17 (ranking, Approaching), M21 (calibration), M16 (regime label), M25 (the % and its interval on the chart). Under R-106 these are the core of what the chart shows by default: the DOL target.

**K. Sources.** [E3 B.6, B.7, D.5]; [E4 §6]; [E6 Part D; A-24]; [E8 D.1.3]; [E14 P3]; [E15 D3.1]; [E17 B2]; KB 15 `PROBABILITY.md`, KB 19, KB 23; [ledger §3.2-§3.4].

### 2.4 Forecast uncertainty and horizons

**A. Concept.** If direction is unpredictable, the honest forward display is a no-drift path with a range that is calibrated for the horizon shown.

**B. Foundation.** A random walk's best point forecast is the last price; its range widens with horizon, but empirically not as √H (the width exponent is 0.39-0.77, E17 B4) and with volatility clustering (K1: GARCH-type persistence; quantile regression on volatility state lowers OOS pinball loss at τ = 0.9 by 5.6-15.3%, 6 of 6 series) [KB 16].

**C. Mechanism.**
- **E1:** 11 path variants × 3 horizons × 3 pools = 99 pre-registered tests; 0 pass against the random walk [E1 §5 verdict]. The band that survived is U3: empirical quantiles of z_j = (C_{s+j} − C_s)/ATR14_s per volatility tercile, re-anchored every bar [ledger §3.7].
- **E17:** horizons × targets; the horizon grid and Auto H [A-12]; invalidation = boundary only; only 17-59% of paths stay entirely inside the band, so the wording is "80% of closes at H bars", never "the path stays inside" [E17 D.5]; the pooled pass hides per-instrument failures: U3 fails the ±5/±8 pp rule in 49 of 136 dataset × H cells on TEST, L2 in 29, F3 in 24 [E17 R10b].
- **K4:** b = 0.548 lets a band fitted on one TF inform another as a prior.

**D. Mathematics.** Band: C_t + ATR14_t × quantile_{10,50,90}(z_k | tercile) at six anchors, interpolated in √k (not yet tested, P6 pre-registration); window W_g = 33·H realised origins per tercile; display normal at n_eff = W_g/H ≥ 25, PROVISIONAL at 10-25 (A-4), none below 10 [ledger §3.7; ARCH §20 A-4].

**E. Data.** E1: CME 5m (2026-01-20 → 04-15), CME 1h, BTC 1h [E1 §1.1]. E17: the E15 families with DEV/TEST splits [E17 A1].

**F. Implementation.** M20 Forecast Engine (rings of z per tercile, status, coverage self-check, Forecast Quality score); the flat Expected Path (A-11). Under R-106 the path and cone are OFF by default, and the path is always grey [ARCH §20.2 R-106 items 2 and 5].

**G. Reliability.** Coverage is good pooled and fails per instrument on CME 5m at H ≥ 40-60 (0.69-0.75 at H = 120) and on several CME 1h sets; hence the PROVISIONAL cap on EQIDX and ENERGY charts from 5m to 1h at H ≥ 40 even at n_eff ≥ 25 [A-44].

**H. Failure.** A drifting path (the old v2 behaviour) and a frozen fan both mislead; see KB 38 §2.3.

**I. Validation.** E1 VC (three passes and the `R10_E1_forecast_paths` folder); E17 VC (R10 + R10b). The live self-check ("last 200 cones: x% inside the 80% band") is the engine's own continuing test.

**J. APEX integration.** M20, M25 (rendering), M21 (coverage readout). The Phase 6 √k interpolation test and the cone coverage acceptance criterion are in KB 39.

**K. Sources.** [E1 §5, §11]; [E17 B2, B4, D.5, R10b]; [ARCH §20 A-4, A-11, A-12, A-44]; KB 20 `FORECASTING.md`; KB 16; [ledger §3.7].

### 2.5 Costs, tradeability and setups

**A. Concept.** Whether a move is worth trading depends on the cost of the round trip relative to the risk taken; costs carry no directional information.

**B. Foundation.** With risk-based sizing, a round-trip cost c against a stop distance S costs CRR = c/S of the risk unit on every trade; a zero-edge strategy loses −CRR/(1 + CRR) per trade. High win rates coexist with negative expectancy: K7's random brackets win 61.7-76.1% gross in all 36 cells while their net expectancy is negative [KB 21].

**C. Mechanism.**
- **E12:** the pre-registered TQ = (min(D, EM) − c)/(S + c) failed OOS and ranks outcomes backwards: 0 of 25 random-entry cells support H3a, 14 of 25 are significant the other way, because TQ is dominated by 1/S (Spearman ρ(TQ, CRR) +0.56 to +0.82). CRR is the gate that works [E12 §B]. Gap risk: a weekend hold with a 1h structural stop opened beyond the stop 13-16% of the time on E-minis in 2025-26 [E12 §B item 5].
- **E16:** setups (above, §2.2) and FAST vs BALANCED; abstention filters do not create an edge.
- **E2:** the marker candidates after costs (above).
- **K7:** break-even and drag arithmetic, independent support for showing BE_net beside every target [KB 21].

**D. Mathematics.** CRR = c/S; drag = −CRR/(1 + CRR); RR_net = (D − c)/(S + c); BE_net = (1 + CRR)/(1 + RR); L_real = 1R + CRR + P_thr·E[excess] [ledger §3.8].

**E. Data.** E12: NQ 1m back-adjusted, CME 1m and 1h, BTC 1h [E12 A1]; cost presets per root (BASE round-trip ticks ES 2.46 … CL 2.60; crypto 12.5 bp) [ledger §3.8].

**F. Implementation.** M22 Risk Assessment computed these; under R-106 M22 is not built (every output fed a marker or its display) [ARCH §20.2 R-106 item 1]. The Pine sketch `m22_tradeability_sketch.pine` and its R10 fixes (including the halt-boundary flag, 60 of 720 expected bars unflagged on NQ 5m before the fix) remain as research artefacts [E12 R10.4c].

**G. Reliability.** E12 VC with three R10 passes; the qualifiers (rates are per position; overshoots are upper bounds on slippage; CRR assumes risk-based sizing) are in ARCH §1.3.

**H. Failure.** TQ is the clearest case in the project of a plausible metric failing its own pre-registered test (KB 38 §2.3).

**I. Validation.** Under VP DEV-56 the trade-risk tests (P6-B1, VP-D8, the variants V-COST, V-COST0 and V-STRESS, and §3.7's trade baselines and trading metrics) are out of scope: never run and never counted as passed. KB 39 lists them.

**J. APEX integration.** After R-106: none in the default chart. Research only (RESEARCH-ONLY in §4). The cost presets may still serve documentation (DATA_LIMITATIONS, USER_GUIDE) when explaining why APEX shows no trade plan.

**K. Sources.** [E12 §B, §C, R10.4c]; [E16]; [E2]; KB 21 `RISK_MATHEMATICS.md`, KB 22; [ledger §3.8]; `dev-notes/workflows/apex-p5-build.js` (R-106 note, commit `cf88e70`).

### 2.6 Time, sessions, data integrity and asset classes

**A. Concept.** The intraday clock, session boundaries and data defects change the *level* of reach and volatility, not their direction; and data defects can create false results if not guarded.

**B. Foundation.** Volatility follows a strong intraday seasonal (open, close, data releases); futures roll, halt daily and interleave contract months in some feeds.

**C. Mechanism.**
- **E8:** session engine; level type has no detected effect (0 of 33 at Holm, power limit above); cash-open variance timing replicates (+13.4 [+2.8, +24.0], a replication per A-30); session high/low membership is exact only on the bar grid [A-31].
- **E10 G1:** volume trust: wFeed by `syminfo.type`/`volumetype` (0.4 tick or forex; 0 index; 0.6 other non-futures; 1.0 futures) [A-33]; volume carries weight 0 everywhere and only controls whether volume readouts are shown.
- **K5:** macro events are an event class (INCLUDE-CORE) and never a direction (the pre-FOMC drift is not supported) [KB 29].
- **K6:** no ES/NQ lead-lag at 1m; information shares not identified [KB 04].
- **K4:** ATR multiples travel across 36 roots [KB 23].
- **K8:** Panama adjustment and roll gaps for backtests [KB 31, KB 35].
- **Data guards** used across experiments: GC 1h excluded (interleave), CL holes up to 23 days (hole guard), roll guards on unadjusted CME series [E1 §1.1; E12 A1].

**D. Mathematics.** Deseasonalised TR on charts ≤ 1h (TR divided by the mean TR of the same time-of-day slot over the last 20 sessions) [ledger §3.3]; clock factor on the reach level (optional, C-02).

**E. Data.** E8: NQ 1m back-adjusted (767 trading days), CME 1m (62-63 days), GC 1m repaired [E8 A.1].

**F. Implementation.** M12 Sessions, M14 Events, M01 Data Integrity (GAP, HOLE guards), M10 Volume trust, M02 Instrument Normalisation.

**G. Reliability.** E8 VC (A-15, A-30, A-31); E10 VC (A-33 … A-38).

**H. Failure.** The v2 indicator re-ranked targets on partial volume (E13 FM9) and seeded back-month targets on GC (FM8); see KB 38 §2.2.

**I. Validation.** VP data tests 1-12 and the X-GAP, X-DST, X-HTFQ, X-VOLINV assertions (KB 39 §3).

**J. APEX integration.** M01, M02, M10, M12, M14.

**K. Sources.** [E8]; [E10 G1]; KB 04, 23, 29, 30, 35; [ARCH §20 A-15, A-30, A-31, A-33].

### 2.7 Implementation experiments: the stress suite (E13) and the Pine prototypes (E14)

**A. Concept.** Two experiments tested software rather than markets: E13 built a 60-test red-team stress suite and ran it on the old DOL v2 indicator to get a "before" picture; E14 built six isolated Pine prototypes to settle Pine mechanics before Phase 5.

**B. Foundation.** Spec Part XXI (60 red-team tests) and Part XVIII (repaint). KB 34 covers the Pine side in depth.

**C. Mechanism.**
- **E13:** 50 synthetic scenarios, 127,045 bars, covering 56 of the 60 tests; nine checks C1-C9; 13 planted defects all caught; 10 failure modes FM1-FM10 in v2 (ping-pong targets, alert storms, "swept" = touch, targets 50-100 ATR away with PoT 0%, start-point dependence beyond 5,000 bars, iFVG zones that never expire, target side opposite the Draw Direction, back-month seeds, volume re-ranking, PoT na at ATR = 0). Scenarios S43 and S48 plant no level at 20,000.00 and so do not exercise repeated sweeps of one level; replacements S43b/S48b are specified but not yet run [ARCH §1.3 E13 row].
- **E14:** P1 forward path; P2 residual quantiles; P3 online calibration display (a naive Wilson half-width on the raw probe count opens the gate on 4,628 of 6,271 bars, 73.8%; the same rule on n_eff = n/H opens it on 130 bars, 2.1%); P4 regime hysteresis (Hys-B 187 label switches on 5,758 valid bars vs 391 for a raw 20/80 rule); P5 signal alerts (with the confirmed-bar gate removed, `alertcondition` fired 10 times on unconfirmed ticks and duplicated 3 bars, while `alert()` with `freq_once_per_bar_close` fired 0 times; persistence K = 3 removes 68% of published flips on a demo score, a display-stability tool, not evidence of edge); P6 safe HTF (in PineTS, `timeframe.change("240")` disagreed with the request's own bar in 1,693 of 1,699 consistency checks because it uses a UTC 4-hour grid; detecting the new period from the request's own `time[1]` gave 0 of 1,634; TradingView's anchor is unverified, OT §5 R-13 (c)). Data NQ 1h, 6,271 bars [E14 §0, §B].

**D. Mathematics.** None beyond counting; the checks are invariants (C1-C9) and prefix identity.

**E. Data.** E13: synthetic, generated byte-identically by `make_stress.py`. E14: NQ 1h (data sha `324da92b…`).

**F. Implementation.** `apex/validation/stress/` (generator, checker, self-test, Python reference, contracts, probes); `apex/research/prototypes/`; `apex/validation/python/experiments/E14_pine_prototypes/`.

**G. Reliability.** Both VC; E13 on DOL v2 only, E14 in PineTS only [A-43].

**H. Failure.** What these could not test: TradingView compile, Bar Replay, live alerts, the Profiler, symbol and TF switches as UI actions, reload (KB 34 §2.8). E14 also found that the static validator misses undeclared identifiers and type errors.

**I. Validation.** E13 will be re-run on APEX in Phase 6; its APEX contract `apex/validation/stress/contracts/apex.json` does not exist yet [C39-1] (KB 39 §3).

**J. APEX integration.** E13 FM1-FM10 became Phase 6 regression targets and rules in ARCH (KB 38 §2.2); E14 fixed the Pine patterns of M13 HTF (`[1]` + `lookahead_on`), M16 (Hys-B), M21 (gate display), M24 alerts (one bundled alert per confirmed bar).

**K. Sources.** [E13 §0, §2.2, §7, §8, R10]; [E14]; KB 34; [ARCH §1.3, §20 A-43].

---

## 3. The index

### 3.1 Master index: E1-E17

Report path: `apex/research/experiments/<key>.md`. Code path: `apex/validation/python/experiments/<key>/` unless noted; outputs in `out/` (git-ignored). Hash: the stored pre-registration hash prefix and its C37-1 status (MATCH = a frozen copy beside it still hashes to it; DIFF = the frozen copy differs; none = no frozen copy to check; — = no hash file). R10: ARCH §1.3.

| Exp | Key | Question | Data | Pre-registration hash [C37-1] | Verdict (headline) | R10 | What entered the engine | Code / outputs |
|---|---|---|---|---|---|---|---|---|
| E1 | `E1_forecast_paths` | Which forward-path method beats a random walk; how should uncertainty be shown? | CME 5m, CME 1h, BTC 1h | — (report quotes its own hash and commit) | 0 of 99 pre-registered tests pass | VC (3 passes) | zero-drift flat Expected Path (A-11); U3 tercile cone; W_g = 33·H | `E1_forecast_paths/` (`e1_eval.py`, `e1_r10_*.py`); `R10_E1_forecast_paths/` |
| E2 | `E2_signals` | Which BUY/SELL logic adds value after costs vs baselines? | NQ 5m/15m/1h (2022-25), ES/YM/RTY 1h, others | `0aebbe0d…` DIFF (frozen file = whole report); section A MATCH | 0 of 64 candidate × dataset tests pass; C3 −0.086 R [−0.146, −0.029] | **P** (adversarial scripts pass; no written verdict) | the marker track-record sentence (now REMOVED by R-106) | `E2_signals/`; results in `out/summary.md`, `out/report_tables.txt` (the report file holds the pre-registration only) |
| E3 | `E3_dol_hypotheses` | Do DOL hypotheses H1-H6 hold? What carries reach information? | 1h NQ, ES, YM, RTY, CL, BTC; 5m-like sets | `5bec90bb…` MATCH | no H1-H6 pass rule met; distance and lvr carry reach information | VC | compact reach curve; leading target = highest reach probability; candidate band 0.25-6 ATR; exact touch ≠ hit | `E3_dol_hypotheses/` |
| E4 | `E4_regime_calibration` | Volatility and trend regimes; probability calibration | CME 1h and 5m, BTC 1h | — | Hys-B; online isotonic worse than prior 48/48 | VC (2 passes) | Hys-B label; p₀(d) prior; OE50 learner; isotonic excluded | `E4_regime_calibration/` |
| E5 | `E5_statslib` | A tested statistics library for all experiments | unit tests + real-data smoke | — | 54 of 54 tests pass | VC (R10.6) | none directly; `apexstats.py` underlies every later experiment | `apex/validation/python/apexstats.py`, `test_apexstats.py`, `E5_statslib/` |
| E6 | `E6_sweep_lifecycle` | Liquidity lifecycle and sweep taxonomy from data | 21 dataset × TF series | `54bfc85b…` MATCH (stored on resume) | taxonomy has no direction; N = 3, K = 3, M = 11; no evidence-based expiry | VC | lifecycle states; Approaching d50 = 0.33·H^0.57; transitions weight 0 | `E6_sweep_lifecycle/` |
| E7 | `E7_structure_rules` | Pivots, BOS/CHoCH, displacement, ranges, premium/discount | 8 datasets + 4 repaired | `06cdcf26…` none; addendum `91cc182f…` MATCH | no direction; structural effect BTC-only | VC | pivot definition (p = 3/5); close-based BOS/CHoCH; weight 0 | `E7_structure_rules/` |
| E8 | `E8_session_time` | Session and time liquidity; level types | NQ 1m back-adjusted, CME 1m, GC 1m repaired | `d50effa2…` DIFF (`prereg_partA.md`) | level type no detected effect; cash-open variance timing replicates | VC (R10.6) | session engine; side-first ratio; level type weight 0 | `E8_session_time/` |
| E9 | `E9_momentum_factors` | Momentum redundancy, factors, OOS value, RSI divergence | 15 datasets, 3 asset groups | `ffcdd398…` none; deviations `a5722f58…` none | ≈ 2.6 effective dimensions; 0 of 38 useful at both H | VC | momentum weight 0 | `E9_momentum_factors/` |
| E10 | `E10_volume_vwap` | Volume, VWAP, volume at price, delta proxies | CME futures incl. FX, 1-second tick reference | A `94542a8f…` none; E `96a520d1…` none | volume null | VC (2026-12-04, A-38) | volume-trust gate for readouts only; weight 0 | `E10_volume_vwap/` |
| E11 | `E11_mtf_intermarket` | MTF alignment and intermarket context | CME hierarchies (60% IS / 40% OOS) | `aa8b5dc8…` MATCH; C6 `d558865f…` MATCH | λ = 0; SMT weight 0; C6 null | VC (2026-12-04, A-41) | `[1]` + `lookahead_on`; λ = 0; BALANCED abstention (product choice) | `E11_mtf_intermarket/` |
| E12 | `E12_tradeability` | When is a move worth trading? | NQ 1m, CME 1m/1h, BTC 1h | `15bb79ed…` MATCH (stored on resume) | TQ ranks backwards; CRR is the gate | VC (3 passes) | CRR gate and tradeState (M22, now REMOVED by R-106) | `E12_tradeability/` (outputs in `results/`) |
| E13 | `E13_stress_suite` | 60-test red-team suite; DOL v2 "before" picture | 50 synthetic scenarios, 127,045 bars | — (CHECKS commit `30ee4d6`) | FM1-FM10 in v2; 13 planted defects caught | VC on v2 (A-43) | Phase 6 regression targets; rules in KB 38 | `apex/validation/stress/` |
| E14 | `E14_pine_prototypes` | Six Pine prototypes P1-P6 for Phase 5 | NQ 1h, 6,271 bars | `2f4b6532…` MATCH (last of 3) | Pine patterns settled; validator misses compile errors | VC in PineTS (A-43) | HTF, alert, gate and hysteresis patterns | `E14_pine_prototypes/`; `apex/research/prototypes/` |
| E15 | `E15_ml_models` | ML vs simple heuristics OOS | 12 datasets, 6 instruments, 1h/15m/5m | `7f16dbe0…` none | no ML; HEUR2 best; analytic PoT never displayed | VC (3 passes) | HEUR2-type reach model; no ML | `E15_ml_models/` |
| E16 | `E16_setups` | Every setup type; abstention; FAST vs BALANCED | 20 setups × 3 TF families, 59 cells, 229,587 trades | `5006b682…` none; dev decisions `0f5829af…` MATCH | 0 setups qualify | VC (R10.5) | signals OFF; M19 setups (now REMOVED by R-106) | `E16_setups/`; `R10_E16_setups/` |
| E17 | `E17_horizons_targets` | Forecast behaviour across horizons and targets; invalidation | E15 families, DEV 70% / TEST 30% | `0daeb889…` MATCH; dev choices `4c2c8ed9…` MATCH | U3 fails 49 of 136 cells per instrument; T6 net R negative 32 of 32 (CI < 0 in 22) | VC (R10 + R10b, A-45) | horizon grid and Auto H (A-12); invalidation = boundary only; CME cone cap (A-44) | `E17_horizons_targets/` |

### 3.2 Index: K1-K8

Code path: `apex/validation/python/kb/<key>/`; pre-registration `PREREG.md` beside it; outputs in `out/`. The KB document is the track's report.

| Track | Key | KB document(s) | Headline | Hash [C37-1] | Engine impact |
|---|---|---|---|---|---|
| K1 | `K1_econometrics_ts` | 16 `ECONOMETRICS.md`, 17 `TIME_SERIES.md` | 14 features fail OOS (lasso keeps 0 of 14); logistic sign model worse than the base rate 6/6; quantile gains at τ = 0.9 (5.6-15.3%) | `d298efd3…` MATCH | volatility-state conditioning of the cone (M20); no directional model |
| K2 | `K2_information_theory` | 18 `INFORMATION_THEORY.md` | 528 OOS tests null for direction and big moves; SampEn only a volatility-level increment | `5f788880…` MATCH | log loss as the primary skill score (M21, M26) |
| K3 | `K3_machine_learning` | 19 `MACHINE_LEARNING.md` | no ML deploy; SGD-0 +3.84% median vs HEUR1; SGD-W worse than frozen on 9/12 | `b295ff35…` MATCH | on-chart prequential monitor (measures, does not learn) |
| K4 | `K4_asset_classes` | 23 `FUTURES.md` (24-27 per class) | ATR multiples travel; b = 0.548 (IQR 0.533-0.559, 35/36 roots in [0.40, 0.60]) | `093d58d3…`, `3b083845…`, `21e5d904…` MATCH | unit system (ticks + ATR + granularity regime, M02); b as a constant input (M09/M13/M20) |
| K5 | `K5_macro_news` | 29 `MACROECONOMICS.md` | macro events matter as an event class; no directional input; pre-FOMC drift not supported | `60b4ee44…` MATCH | M14 event class |
| K6 | `K6_exchange_discovery` | 04 `PRICE_DISCOVERY.md` (01, 02) | no ES/NQ lead-lag at 1m; information shares not identified; cash-open window part of discovery | `f0db2b04…` MATCH; addendum `88a9bf3c…` MATCH | clock-time variance profile (M09/M12) |
| K7 | `K7_risk_math` | 21 `RISK_MATHEMATICS.md` (22) | random brackets: gross win 0.617-0.761 in 36/36 cells, net EV negative | `3c8b34b8…` MATCH, **not quoted** in the KB doc | M22 RR_net/BE/drag (now REMOVED by R-106) |
| K8 | `K8_signal_bt_data` | 31 `SIGNAL_ENGINEERING.md`, 32 `BACKTESTING.md`, 35 `DATA_ENGINEERING.md` | net-R SPA_c p 0.505-0.9995 (RC p ≥ 0.96) over 228-240 variants; Panama adjustment; roll gaps | `fd62ecd1…` MATCH; R10 `738bed4a…` MATCH | provenance cards and hashed inputs (Phase 6); offline data flags |

### 3.3 Pre-registration hash inventory (C37-1)

Command and full output in §8. Summary of the 36 rows (25 experiment rows, 11 K rows):

| Status | Count | Rows |
|---|---|---|
| MATCH | 23 | E2 section A, E3, E6, E7 addendum, E11, E11 C6, E12, E14, E16 dev decisions, E17, E17 dev choices, K1, K2, K3, K4 ×3, K5, K6, K6 addendum, K7, K8, K8 R10 |
| MATCH-NL | 0 | — |
| DIFF | 2 | E2 (frozen file is the whole report; the hash covers section A, which matches); E8 (`prereg_partA.md` differs from `d50effa2…`) |
| none (no frozen copy to re-hash) | 7 | E7, E9, E9 deviations, E10 A, E10 E, E15, E16 prereg |
| no hash file | 4 | E1, E4, E5, E13 |

Every stored hash is quoted in its report except K7's last stored prefix. A MATCH shows only that the frozen copy on disk is the text that was hashed; whether it was hashed before the outcomes is the report's dated statement plus git history, which this check does not re-derive.

### 3.4 What the 2026-12-16 scope decision (R-106) changes in this index

R-106 (user decision of 2026-12-16; ARCH §20.2 row present at the last run of check C38-1, with VP deviation DEV-56; first recorded in `dev-notes/workflows/apex-p5-build.js`, commit `cf88e70`) removes BUY/SELL markers, the signal state machine, marker ledgers, placebo, verdict, trade risk (stop, CRR, costs) and marker alerts. Consequences here:
- E2, E12, E16 and K7 inform documentation only; nothing they produced is displayed.
- The E2 "[P-E2]" flag had one dependant, the E2 C3 sentence in the marker record (ARCH §19.1 row, now "REMOVED by R-106"); with it gone, E2's missing written verdict no longer blocks any displayed claim.
- E3, E4, E6, E8, E15 and E17 become the whole evidential base of the default chart (the DOL target, its probability and its Draw Score).

---

## 4. Conclusions

| Item | Decision | Module | Evidence |
|---|---|---|---|
| Pre-registration + hash + deviations + R10 as the protocol for every engine constant | INCLUDE-CORE (process; reused by Phase 6) | M21, M26; VP | §2.1 |
| Distance in ATR and the volatility regime as the reach model's inputs | INCLUDE-CORE | M17, M21 | E3, E4, E15 (VC) |
| Leading target per side = highest reach probability (in practice the nearest); Draw Score = its temporal percentile | INCLUDE-CORE | M17 | E3 B.6; ARCH A-16 |
| Hys-B volatility label (display); continuous percentile for quantities | INCLUDE-CORE | M16 | E4, E14 P4 |
| Zero-drift Expected Path and U3 cone with per-root PROVISIONAL cap | INCLUDE-CORE (OFF by default under R-106) | M20 | E1, E17, A-44 |
| Lifecycle states N = 3, K = 3, M = 11; Approaching d50(H) | INCLUDE-CORE | M06, M17 | E6 |
| Session engine and side-first race | INCLUDE-CORE | M12, M17 | E8 |
| Volume-trust gate for readouts | INCLUDE-CORE (display only) | M10 | E10 G1 |
| Any directional input (structure, momentum, volume, MTF, setups, ML) | EXCLUDE from scores; context only | M18 | §2.2 |
| Online isotonic recalibration; unregularised SGD; analytic PoT display | EXCLUDE | M21 | E4, E15, K3 |
| TQ tradeability metric | EXCLUDE | — | E12 |
| CRR gate, tradeState, cost presets, setups, marker rule | RESEARCH-ONLY (REMOVED by R-106) | M19, M22, M23 | E12, E16, E2, K7 |
| E13 suite re-run on APEX | INCLUDE-CORE (Phase 6, NOT RUN) | M26 | E13; KB 39 |

---

## 5. Definition differences

| # | Term | Version A | Version B | Which governs |
|---|---|---|---|---|
| D-1 | "R-n" | ARCH §20.2 rulings R-1…R-106 | OT §5 parity register R-1…R-13; ARCH §23.1 risks R-1…R-15 | Name the list each time; here "R-n" is always §20.2 |
| D-2 | Experiment status | ledger §0.5 (2026-12-03): E8, E10, E11, E14, E17 P; E13 NR | ARCH §1.3 (reconciled 2026-12-05): all VC except E2 P | ARCH §1.3 |
| D-3 | "Hit" / "reach" | strict trade-through (`high > P`, tick grid) [E3 D.5] | touch (`high ≥ P`), used by the old v2 ("swept" = touch, E13 FM3) | strict trade-through (ARCH) |
| D-4 | Draw Score | the rank of the reach probability among candidates, separately per side (ledger §3.2) | a temporal percentile of the leading target's reach probability against its own ring, an integer 0-100 shown as "Draw Score n (rank)", because a within-side rank always reads #1 (ARCH §1.2 item 4, A-16; ARCH §23.1 risk R-7 "DS 74" read as a percentage) | ARCH (temporal percentile) |
| D-5 | Cone gate | n_eff ≥ 25 normal (original §3.12) | n_eff ≥ 10 PROVISIONAL (A-4); capped at PROVISIONAL on EQIDX/ENERGY 5m-1h at H ≥ 40 (A-44) | A-4 + A-44 |
| D-6 | "Approaching" | P_reach(H) ≥ 0.5 from the reach model | constant d ≤ 0.33·H^0.57 ATR (E6 fit) | either per ledger §3.5; the band 0.25-6 ATR bounds candidates (ledger §3.2). ARCH A-13 adds "Approaching (frozen prior ≥ 0.5)" to the old marker gate, now REMOVED by R-106 |
| D-7 | E2 pass count | "0 of 8 variants pass" (E16's summary of E2) | "0 of 64 candidate × dataset tests" (E2 `out/summary.md`; ledger row 177) | E2's own output; both say nothing passed |

---

## 6. Red-team notes

1. **A null is not a zero.** The direction family is strong in aggregate, but per-item power is limited (A-31). The engine's weight 0 is a decision under evidence, not a proof; the docs must say "no detected effect", never "proven useless".
2. **The CME sample is short.** About 13 months of CME 1h and under three months of CME 1m. Pooled results lean on BTC (about 78% of 1h rows in E3's pooled fit). Per-instrument failure (E17 R10b) shows how pooling hides problems; any new claim must be checked per root.
3. **Freeze evidence varies.** Four experiments have no hash file; two stored hashes on resume; one evaluated TEST twice. All disclosed, none hidden; but the strongest evidence is from experiments with a MATCH and a single TEST evaluation (E3, E11, E16 dev decisions, E17 dev choices partly).
4. **E2 has no written R10 verdict.** Its headline is consistent with E16 and K8, so the risk is low, but it is the one P in the register.
5. **The out/ folders are not in git.** Reproducibility depends on regenerating them with each report's commands; the hash inventory found everything present locally on 2026-12-16, which may not hold on a fresh clone.
6. **Experiments tested the research engine, not APEX.** The Python reference (SUT-R) and the Pine build reproduce the selected rules, but whether the built indicator behaves as the experiments assumed is Phase 6's question (KB 39).

---

## 7. Open questions

| # | Question | Why it matters | How to close |
|---|---|---|---|
| Q1 | Will E2 get a written R10 verdict? | the one P in the register | write the verdict from `out/r10/adversarial.log` and `stats.txt`; with R-106 no displayed claim depends on it |
| Q2 | Why does E8's `prereg_partA.md` differ from the stored hash? | freeze evidence | diff the copy against the report's Part A at the freeze commit; E8 R10.1 reports a match on recompute |
| Q3 | Does the reach model hold on instruments outside the tested set (single stocks, intraday FX)? | universality (ARCH §23.1 risk R-15) | VP-D4 fresh-data evidence per root (Phase 6) |
| Q4 | Does √k interpolation between cone anchors keep coverage? | M20 band between anchors | Phase 6 pre-registration (KB 39) |
| Q5 | Do S43b/S48b (repeated sweeps of one level) pass on APEX? | E13 gap | Phase 6 E13 re-run with `contracts/apex.json` |
| Q6 | Should K7's KB document quote its last stored prefix `3c8b34b8…`? | traceability | a one-line edit by the K7 owner |

---

## 8. Checks run for this document

**C37-1, pre-registration hash inventory.** Read-only; re-hashes every stored pre-registration hash file's frozen copy and checks that the report quotes the prefix.

```
python3 -I apex/APEX_KNOWLEDGE_BASE/37_EXPERIMENTS/checks/prereg_inventory.py
```

Result on 2026-12-16 (local working tree; `out/` folders present): `summary: MATCH 23, MATCH-NL 0, DIFF 2, none 7, no-hash-file 4`. The per-row table is printed by the script; §3.3 summarises it.

No experiment was re-run. Numbers in §2-§3 are quoted from the reports, the ledger and ARCH, each with its tag.

---

## 9. Sources

**[PROJ] this project.**
- `apex/research/experiments/E1_forecast_paths.md` … `E17_horizons_targets.md` (17 reports; status headers, verdicts, R10 sections).
- `apex/validation/python/experiments/` (code and `out/`), `apex/validation/python/kb/` (K1-K8 code, PREREG files), `apex/validation/stress/`, `apex/research/prototypes/`.
- `apex/APEX_ARCHITECTURE.md` §1.3, §20 errata A-1…A-45, §20.2 rulings.
- `apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` §0.4, §0.5, §3, rows 177, 448, 642.
- KB documents 04, 16, 17, 18, 19, 21, 23, 29, 31, 32, 35 (K-track reports).
- `apex/APEX_ARCHITECTURE.md` §20.2 R-106 and `33_VALIDATION/VALIDATION_PLAN.md` DEV-56 (the user scope decision, commit `4f8e898` and an earlier workflow sync); `dev-notes/workflows/apex-p5-build.js` (the first R-106 note, commit `cf88e70`).

**[PR], [DOC], [EDU], [PH], [PRE].** None added by this document. The method sources (deflated Sharpe ratio, Reality Check, SPA, block bootstrap; peer-reviewed, see the source-class note above) are cited in the reports that used them and in KB 14.
