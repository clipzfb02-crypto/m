# 13 · Probability and Calibration

**Author role:** R8, forecasting and probability calibration (mathematical forecasting engineer).
**Covers:** APEX ULTIMATE spec §15 (probability and calibration). Also linked to §4.7 ("call it a Draw Score until statistically calibrated"), §13.3 (no invented percentages for FAST/BALANCED), §20.2 (probability calibration as a statistical protection) and §25. It also answers the APEX ∞ additions: §8.4-8.5 (probability theory, Bayesian reasoning), §16.2 (six forecast target definitions), §17 (the probability engine: four number types, calibration, uncertainty, ensembles), §18.2 (training vs deployment), §19.3 (abstention on weak calibration) and §28.4 (forecast metrics).
**Status:** research knowledge base (Phase 3). No production code was edited.
**Revision:** 1, written in the resume pass on 2026-11-28. No partial draft existed at this path; the interrupted attempt had finished only doc 12. One new exploratory experiment was run in this pass ([R8-G], §0.3).
**Companions:**
- `12_forecasting.md` (R8): the forward path, the cone and the scenario ledger. It cites §3.1, §3.5, §3.17, §3.18 and §3.19 of this document.
- `11_statistical_mathematics.md` (R5): shared formulas (Wilson, design effect, confidence sequences, HAC, bootstrap, multiple testing). This document cites its sections instead of repeating derivations.
- `03_liquidity_theory.md` (R2): the Draw Score, the PoT backbone and the race, which this document types and gates.

---

## 0. Read this first

### 0.1 The decision in one paragraph

APEX shows five kinds of number and never lets one pass for another: **K1 heuristic scores**, **K2 relative ranks**, **K3 model estimates**, **K4 calibrated probabilities**, and **R realised rates** (descriptive records of past outcomes). Only K4 may be called a probability, and only for a registered outcome (§3.2), a stated horizon and this chart's own resolved outcomes.

The evidence supports one probability backbone: the distance-matched, driftless first-passage surface that DOL Engine v2 already learns. Its calibration slope is 0.93-1.04 and its calibration-in-the-large is −1.4 to +2.0 pp on 13 clean datasets (76,181 candidate probes) [study:calib_ml], and slope 0.99 with ECE 0.004 on about 1.2 M rows [study:quant_pot]. No learner improves it on clean data. A **gated** two-parameter online Platt map costs at most 0.04% log loss there and recovers +5.6% on the one roll-gapped chart. Isotonic and binned recalibration lose on 13 of 13 clean sets [R8-G], and E4 found the same in 48 of 48 comparisons [E4] (R10: point estimates on shared data; 3 of the 48 CIs include 0).

The **label gate** (§3.18) promotes a K3 model estimate to a K4 probability only when all of these hold:
- at least 100 effective events and 100 effective non-events have resolved;
- the anytime-valid confidence sequence for calibration-in-the-large lies inside ±5 pp;
- the calibration slope lies in [0.8, 1.25];
- at least 20 closed blocks and 1,000 bars of resolved span exist.

On real candidate probes this gate showed a probability label for materially miscalibrated forecasts on 0.3% of checks, and on 2 of 102 miscalibrated streams at any point. *(R10: the 0.3% is diluted by early checks at which no gate could fire yet. Among the checks at which the sample clauses held, it is 1.0% (69 of 7,031).)* The rule "n ≥ 200 and ECE ≤ 5 pp" did so on 7.8% of checks and 36% of streams. The cost is availability. A calibrated forecast earned the label on 100% of the last 1,000 bars of 1-hour charts, but on only 43% of the last 1,000 bars of 5,000-bar 5-minute charts [R8-G].

Direction never reaches K4, because no directional skill exists to calibrate [E1]. The scenario's track record is an R record (doc 12 §3.17).

### 0.2 Evidence conventions

- **[E1]**, **[E3]**, **[E4]**: `apex/research/experiments/E1_forecast_paths.md`, `E3_dol_hypotheses.md`, `E4_regime_calibration.md`. All three are pre-registered and were read in this session (E1 in full; E3 Part B and D in full; E4 §1, §5.2, §5.4, §6, §7 in full). **E15** (ML vs heuristics) has a frozen pre-registration but no results yet: **NOT RUN**.
- **[study:key]**: a combined study report `brief/study/<key>.final.md` (or `<key>.md` for the x1 lenses) in the session scratchpad. Numbers are quoted with the sample the study gives. "Verified by study B" means the study's second researcher re-opened the source.
- **[R8-G]**: a new exploratory experiment run in this pass.
  - Code: `scratchpad/r8_tools/r8_label_gate.py`. Outputs: `r8_tools/out/label_gate.csv`, `calibrators.csv`, `label_gate.log`.
  - The pre-registration is the script header. Its SHA-256 and a UTC timestamp were written to `r8_tools/out/label_gate_prereg.sha256` before the first run.
  - It reuses study calib_ml's stored candidate probes (`study/calib_ml_tools/res_*.pkl`; one probe per level per H bars, strict trade-through within H = 30, S&P daily H = 10, causal distance-matched baseline `pb`). Those probes were already analysed by that study and come from the same CME/EURUSD/S&P data as E3/E4, so R8-G is **exploratory**, not confirmatory.
  - Replication check: R8-G's ungated online Platt scaling reproduced calib_ml's published values to two decimals on all 14 sets (for example CL 1h −1.71%, GC 1h +5.60%).
- **[doc 11 §x]**, **[doc 12 §x]**, **[doc 03 Fxx]**: sibling knowledge-base sections.
- **[docs]**: the local Pine v6 mirror `scratchpad/docsrc/jabez4jc_pinescriptv6/`, opened this session: `writing_scripts/limitations.md` (collections ≤ 100,000 elements; any loop ≤ 500 ms per bar); `reference/math.md` (no `erf`/normal-CDF built-in, so Φ needs DOL v2's own `f_phi`, line 417); `reference/array.md` (`array.percentile_linear_interpolation`).
- **DOL v2 line numbers** refer to the frozen copy `brief/baseline_v2.pine` (2,448 lines). Every reference was re-grepped in this pass.
- Literature not opened in this session is cited through the study that verified it, or marked **(unverified)**.
- The scratchpad can be cleared. The lead should copy `r8_tools/` to `apex/validation/python/experiments/R8_kb/` to keep it; R8 was assigned only the two Markdown outputs.

### 0.3 New numbers produced in this pass ([R8-G])

**Part 1: operating characteristics of four label gates.**
- **Data:** 25 clean "charts": 18 × 5-minute streams of 5,000 bars (6 CME futures × 3), 6 × 1-hour full sets (CL, ES, NQ, RTY, YM, EURUSD; 4,100-5,850 bars of probes each), 1 × S&P daily; 2,104-5,176 probes per stream. Plus GC 1-hour, the known broken base.
- **Variants:** six forecast variants per stream:
  - the raw backbone;
  - logit shifts +0.25, +0.5 and −0.5;
  - over-confidence (logit/0.69, calibration slope ≈ 0.69, like v2's drift race);
  - under-confidence (logit/1.4).
- **Truth:** a variant is *materially miscalibrated* when its full-stream |CITL| > 5 pp or its slope is outside [0.8, 1.25]. That gives 102 materially miscalibrated stream-variants.
- **Checks:** each gate was evaluated every 25 bars on outcomes resolved by that bar.

| Gate | False label: share of checks (102 miscalibrated stream-variants) | False label: streams ever labelled | Availability, calibrated backbone: share of checks | … in the last 1,000 bars | … streams ever labelled |
|---|---|---|---|---|---|
| GA: n ≥ 200 and 10-bin ECE ≤ 5 pp (E3 §D.5-style) | 7.8% | 36.3% | 88.0% | 100% | 25/25 |
| GB: events and non-events ≥ 100, fixed-time 95% CI of CITL inside ±5 pp, slope in [0.8, 1.25] | 0.9% | 8.8% | 71.9% | 99.4% | 25/25 |
| **GC5: APEX gate (§3.18), anytime CS inside ±5 pp** | **0.3%** | **2.0%** (2 under-confident 1h streams, slope 1.34-1.35) | 24.5% | **58.8%** | 18/25 |
| GC3: as GC5 with ±3 pp | 0.0% | 0.0% | 4.0% | 9.7% | 5/25 |

- **GC5 availability by timeframe** (calibrated backbone):

  | Timeframe | Streams labelled | Share of the last 1,000 bars | First label |
  |---|---|---|---|
  | 1-hour | 6/6 | 100% | median 2,500 bars |
  | 5-minute | 11/18 | 43% (median 19%) | median 3,825 bars |
  | S&P daily | 1/1 | 100% | at 1,000 bars |

  Five of the seven 5-minute streams that never earned it had |CITL| ≈ 1.8-2.3 pp, and adding an anytime half-width of about 4 pp at about 2,500 probes exceeds 5 pp. *(R10 correction: the other two, GC 5m stream 2 (|CITL| 0.7 pp, 2,104 probes) and YM 5m stream 0 (1.1 pp, 2,515 probes), were well calibrated but did not meet the combined sample and interval clauses within 5,000 bars. The first version said all of them had |CITL| ≈ 1.8-2.3 pp. R10 recomputed a half-width of 4.1 pp at n = 2,500, mean p(1 − p) = 0.2 and deff 2.)*
- GC 1-hour raw (CITL −6.0 pp on all probes, −4.25 pp after the first 300 [study:calib_ml]): **no** gate ever labelled it.
- **Pre-registered hypotheses:**
  - H-G1 (GC5 false labels ≤ 5% of checks and ≤ 10% of streams): **pass** (0.3%, 2.0%).
  - H-G2 (GC5 availability ≥ 50% in the last 1,000 bars): **pass**, narrowly (58.8%).
  - H-G3 (GA's false-label rate exceeds GC5's): **pass** (7.8% vs 0.3%).

**Part 2: online calibrators, prequential.**
- **Protocol:** the forecast is made at the open bar with outcomes available strictly before it. "Cohort" means an outcome becomes available only at i + H (E4's cohort-delayed update). Scores exclude the first 300 probes.
- **Metric:** log-loss change vs the raw backbone, in %; + = better.

| Calibrator | 13 clean sets: range (sets worse than raw) | GC 1-hour (broken base) |
|---|---|---|
| Online Platt (ONS, γ 0.1, ρ 100), immediate updates (= calib_ml's OPS) | −0.62 … −1.79% (13/13) | **+5.60%** |
| Online Platt, cohort-delayed | −0.57 … −1.66% (13/13) | +5.59% |
| **Gated online Platt** (cohort; used after 200 updates while its cumulative LL beats raw by 1 nat) | **0.00 … −0.04%** (1/13 below 0; 12/13 exactly 0) | **+5.59%** |
| Observed-minus-expected shift OE50 (E4 design, 7 distance buckets) | −0.02 … −0.59% (13/13) | **−1.00%** |
| Gated OE50 | 0.00 … −0.07% | −1.09% |
| 10-bin tracking, shrunk to the forecast (m = 20) | −0.55 … −1.68% (13/13) | −0.72% |
| Isotonic (PAV) in a 1,000-probe buffer, refit every 25 | −1.63 … −2.95% (13/13) | +0.28% |

- Raw backbone on these probes: CITL −1.4 to +1.9 pp, MLE slope 0.93-1.03 on the 13 clean sets.
- **Pre-registered hypotheses:**
  - H-C1 (gated learners cost ≤ 0.3% on every clean set): **pass**.
  - H-C2 (PAV and binning worse than raw on ≥ 12/13 clean sets): **pass**, 13/13 each.
  - H-C3 (gated OPS gains > 2% on GC 1-hour): **pass**, +5.59%.
- **Unexpected:** OE50 did not rescue the broken base. E4 found that it repaired a wrong cross-asset prior on BTC (−0.93% / −1.39% log loss). This conflict is open (§8, P4).
- **R10 reproduction (2026-11-30).**
  - The script's SHA-256 still matches the stamped pre-registration hash.
  - Re-running `r8_label_gate.py` unchanged in a separate folder reproduced `label_gate.csv` and `calibrators.csv` exactly. Every Part 1 and Part 2 figure above was recomputed from the CSVs and matches.
  - One deviation from §3.18: the script counts blocks that have any resolved probe, not only *closed* blocks. A closed-blocks-only variant gave 0.29% false labels (ever 2.0%) and 57.9% availability (18/25), so the deviation is immaterial.

---

## 1. Scope and role in APEX

Spec §15 asks APEX to distinguish four kinds of number and to earn any probability through testing. This document maps each spec item to an output, a module and a number type.

| Spec item | APEX output | Module | Number type |
|---|---|---|---|
| Heuristic score | Draw Score (buy-side/sell-side), Setup Quality Score, Forecast Quality Score | M4 DOL, M5 SETUP, M6 FQ | K1 |
| Relative ranking | "top x% of today's candidates" or "of this chart's history" | M4, M5 | K2 |
| Model confidence | PoT from the backbone surface; race probability from `f_raceH`; any learner output not yet gated | M4, M8 CAL | K3 |
| Calibrated outcome probability | the same numbers after the §3.18 gate passes on this chart | M8 CAL (gate) → M4 display | K4 |
| Outcomes (target ≤ H; stop first; neither; direction at H; pool ≤ H) | the registry O1-O7 (§3.2) | M8 CAL | — |
| Brier, log loss, calibration, precision, recall, FPR, forecast error, baselines | scorecards per outcome and horizon (§3.6-§3.10; doc 12 §3.16-§3.18) | M8 CAL, M6 FQ, MV | R |
| "Do not display 95% confidence merely because a score is high" | the typed-label contract (§3.1) and the gate (§3.18) | every module | — |

**Module IDs** follow R5's proposal in `11_statistical_mathematics.md` §1: M1 NORM, M2 REGIME, M3 BIAS, M4 DOL, M5 SETUP/SIGNAL, M6 FQ, M7 FCST, M8 CAL and MV (the offline validation harness). The architect may rename them.

**What M8 CAL consumes and produces.**
- **Consumes:**
  - forecasts frozen at their open bar: the backbone PoT, the displayed PoT, the race probability, the cone quantiles and the scenario side;
  - outcomes resolved on confirmed bars;
  - the volatility tercile (M2);
  - integrity flags (M0 DATA).
- **Produces:**
  - per-outcome scorecards (Brier, LL, CITL, slope, reliability by state);
  - the gated Platt map;
  - edge verdicts with the mirror control;
  - the type (K3/K4) of every displayed probability;
  - survivorship-free readouts (ETA, heat, race triple);
  - the inputs of the Forecast Quality Score.

**Governing facts for calibration** (each is detailed in §3):
1. A raw hit rate means nothing without its base rate. A random level 1 / 2 / 3 ATR away is traded through within 30 bars 75-80% / 54-62% / 39-47% of the time on CME futures and EURUSD, which is Brownian first passage [study:skeptic].
2. Liquidity concepts are reached at the rate of a random level at the same distance (FVG 73.0% vs 72.9%; OB 73.7% vs 73.7%) [study:skeptic]. Distance plus volatility state carries the information [E3 B.0].
3. The distance-matched driftless surface is already calibrated on clean charts, and no learner beats it there [study:calib_ml; R8-G]. Drift makes it worse by 3.66% log loss [study:quant_pot].
4. Pooled calibration hides state bias. The pooled surface over-predicts by 5.6-8.3 pp in expansion and under-predicts by 3.8-6.4 pp in compression [E4 §5.2].
5. Overlapping outcomes and repeated looks inflate certainty:
   - a z ≥ 2 rule re-checked after every block gives a false "✓ EDGE" on 13.5% of real null paths;
   - the anytime-valid mirror test gives 0.7% [study:skeptic].
6. An on-chart calibration number needs far more data than a hit rate: a perfectly calibrated forecast shows a median ECE of 2.8-3.3 pp over 1,000 resolved outcomes [E4 §5.4].

---

## 2. Classification table

E = established mechanics, mathematics or exchange documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested or unsupported by tests.

| Concept | Class | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Number-type contract (K1-K4, R) | E (measurement standard) | strong | yes | Spec §15, APEX ∞ §17; prevents score/probability conflation |
| Outcome registry O1-O7 | E | strong | yes | APEX ∞ §16.2: different tasks, never cross-cited |
| Distance-matched random-level baseline p₀ | A | strong | yes | Slope 0.93-1.04 on 13 clean sets [study:calib_ml] |
| Climatology baseline | A | strong | yes | Too easy for touch outcomes (ignores distance) |
| Mirror-level baseline (paired) | A | moderate | yes | False "beats" 0.7% vs 4.5% one-sample [study:skeptic] |
| Driftless finite-horizon race baseline | E/A | strong | yes | Slope 1.00 on 479,485 decided races [study:quant_pot] |
| Drift baseline for direction outcomes | A | strong | yes | Always-up 0.502-0.537 is drift, not skill [E1] |
| Backbone: empirical surface + analytic prior, zero drift | A | strong | yes | DOL v2's `f_potBase`; drift removal +3.66% LL |
| Volatility-state rows / blended unit | A | moderate | yes | Removes 71-95% of state-conditional bias on CME [E4] |
| Shipped cross-market prior | A | moderate | yes | Ranking transfers; level misses 5-10 pp on 1h [E3 B.7] |
| Candidate (shadow) ledger | A | moderate | yes | 2,477-3,473 probes per 5,000 bars [study:calib_ml] |
| Brier score and generalised Murphy decomposition | A (E for the algebra) | strong | yes | Within-bin terms needed for continuous forecasts |
| Log loss and information gain | A | strong | yes | Most sensitive to over-confidence |
| Reliability diagram and ECE | A | strong (method); ECE noisy at chart sizes | yes | Noise floor 2.8-3.3 pp at 1,000 outcomes [E4] |
| Calibration intercept, slope, CITL; calibration hierarchy | A | strong | yes | Van Calster 2016; Collins 2016 (via study) |
| Spiegelhalter z | A | moderate | yes | Weak against an intercept shift [study:calib_ml] |
| Precision, recall, FPR, AUC | A | strong (method) | yes | Must be compared with a rate-matched placebo |
| Histogram binning / calibeating ("tracking") | C | strong (against, on-chart) | yes | Worse than raw on 13/13 clean sets [R8-G] |
| Isotonic regression (PAV), bounded buffer | C | strong (against, on-chart) | yes | Worse on 13/13 [R8-G]; 48/48 [E4] |
| Online Platt scaling (ONS), gated | A | moderate | yes | Costs ≤ 0.04% clean, +5.6% broken base [R8-G] (one broken base, exploratory; R10 downgraded from moderate-strong) |
| Beta-Binomial shrinkage of rates | A | strong | yes | Cure for small-n noise; replaces cliffs |
| Observed-minus-expected shift (OE50) | A | mixed | yes | Robust in E4; failed to rescue GC 1h [R8-G] |
| Beta / temperature calibration | A | weak (no gain here) | yes | Nothing beyond Platt-on-logit [study:calib_ml] |
| Prequential gate and exponential-weights mixture | A | strong (theory), moderate (here) | yes | Regret ≤ ln N/η; gate lock-in risk [R8-G] |
| Design effect, open-keyed centred block variance | A/E | strong | yes | deff 1.4-2.8 (probes), 3.4-4.8 (every-bar) |
| Anytime-valid confidence sequences; three-way verdict | A | strong | yes | Howard et al. 2021; Darmanin 2026 (via study) |
| v2 EDGE rule (z ≥ 2, re-checked every booking) | C | strong (against) | yes | False "✓" 10-20% within 100-1,000 trials |
| **Probability-label gate (§3.18)** | A | moderate (exploratory test) | yes | False label 0.3% of checks [R8-G] |
| "n ≥ 200 and ECE ≤ 5 pp" label rule | C | moderate (against) | yes | False label on 36% of miscalibrated streams [R8-G] |
| Survivorship-free time-to-touch, heat, race triple | E/A | strong | yes | v2's ETA\|hit shows 9 bars where the truth is 19-25 |
| v2 ETA\|hit, heat\|hit, EV from decided races | C | strong (against) | yes | EV −0.62R where the truth is 0 [study:skeptic] |
| Race probability (target before invalidation) | E/A | strong (conditional), moderate (unconditional) | yes | P(decided ≤ H) over-predicted 3-7 pp |
| Direction-after-H probability | C | strong (no skill) | yes | 0 of 99 tests beat RW; R record only [E1] |
| Uncertainty taxonomy (aleatoric, epistemic, model, regime, data) | E | n/a | proxy | Display rule (APEX ∞ §17.2) |
| Bayesian online probit / offset-logit feature lifts | A (method), C (benefit) | weak | yes | Only EQ on 1h survives Holm [study:calib_ml] |
| Live intrabar PoT readout | E (measurement) | strong | yes | Swings ±5 pp typical, 26 pp p90 [study:x1_behavioral] |
| Unregularised online SGD, naive-Bayes lifts, v2 `f_calMult` | C | strong (against) | yes | −3.6 … −5.5% / −0.6 … −2.1% LL; family tilt ±20% |

---

## 3. Features

Notation (extends `11_statistical_mathematics.md` §1 and doc 12 §3):
- t is a decision (open) bar; its confirmed close is the reference. H is the horizon in bars.
- y ∈ {0, 1} is the binary outcome of a registered event (§3.2). p ∈ (0, 1) is the forecast frozen at t.
- z = logit p = ln(p/(1 − p)), clamped to p ∈ [0.005, 0.995] as DOL v2's `f_logit` does (lines 484-486). σ(x) = 1/(1 + e^{−x}).
- d is the distance to the level in ATR14 units at t. p₀(d) is the distance-matched baseline.
- deff is the design effect from the open-keyed centred block variance (§3.17). n_eff = n/deff.
- "Resolution bar" is the bar at which y becomes known: the first hit, or t + H.

### 3.1 The number-type contract (K1 heuristic score, K2 relative rank, K3 model estimate, K4 calibrated probability, R realised rate)

- **Classification:** E (a measurement and labelling standard required by spec §15 and APEX ∞ §17); strong.
- **Definition:** every number APEX displays carries one of five types, and the type decides its wording, format and tooltip.
  - **K1 heuristic score:** a bounded, monotone combination of features designed to rank attractiveness, in [0, 100]. It has no frequency meaning. Examples: the Draw Score (doc 03 F22), the Setup Quality Score, the Forecast Quality Score (doc 12 §3.19).
  - **K2 relative rank:** the empirical CDF of a score within a stated reference set, r = F̂_S(s) = #{s_j ≤ s}/N. Example: "top 12% of this chart's last 500 Draw Scores". It is an order statistic, not an outcome frequency.
  - **K3 model estimate:** a number in [0, 1] produced by a probability model of a registered outcome (§3.2). It is not yet verified on this chart's own resolved outcomes. It may be validated in research for the asset class, or not.
  - **K4 calibrated probability:** a K3 number for which this chart's own ledger has passed the gate of §3.18, for the same outcome definition and the same H.
  - **R realised rate:** k/n of past outcomes of a defined class, with a design-effect-adjusted Wilson interval. It describes the past; it is not a forecast of the next case. Examples: the scenario track record (doc 12 §3.17), the cone's live coverage (doc 12 §3.18), the family hit rates.
- **Market mechanism:** none. The type protects the user from automation bias. Decision aids without reliability information lead users to follow wrong advice (Goddard et al. 2012, a review of 74 studies, via [study:x1_behavioral]), and continuously updated confidence information improves trust calibration (McGuirl & Sarter 2006, via the same study).
- **Mathematical implementation:**
  - A typed-label function `f_lbl(value, type, meta)` returns the display string. Formats:
    - K1 "Draw 74";
    - K2 "top 12%";
    - K3 "≈62% model" (validated asset class) or "Draw 74" with the % only in the tooltip (unvalidated asset class);
    - K4 "62% (±5 · n_eff 840 · H 60)";
    - R "51% [40-62] · n 80".
  - **Type transitions:**
    - K3 → K4 only through the gate of §3.18; K4 → K3 when the gate's hysteresis bound fails.
    - K1 and K2 can never become K4 directly. A score becomes K3 only through an explicit score-to-probability model, such as Platt on the score, which must then pass the same gate.
  - **Validated asset classes for K3 "≈x% model":** the classes and timeframe bands where research has shown the backbone calibrated. Currently these are CME index and energy futures at 5 minutes to 1 hour, gold (GC) at 5 minutes only, EURUSD 1 hour and S&P 500 daily [study:calib_ml; study:quant_pot; E4]. *(R10 correction: the first version said "metals at 5 minutes to 1 hour". GC 1-hour is the documented broken base (CITL −4.25 to −6.0 pp, deff 7.7), and no other metal was tested.)* The list lives in the MV validation registry and is updated only by MV.
  - **Knowable at:** the type is decided at the last confirmed bar. A realtime tick never changes a type.
- **Required data:** the gate state per outcome and H (§3.18); the asset-class registry.
- **Pine v6 availability:** feasible. String formatting via `str.tostring`; a `switch` on the type. O(1).
- **Proxy limitations:** the asset-class registry is coarse. A symbol inside a validated class can still be broken (roll gaps); the on-chart scorecard catches that (§3.13).
- **Useful when:** always. Every module routes its numbers through it.
- **Fails when:** a module bypasses it (a hard-coded "%" string), or a K2 rank is formatted like a percentage of success.
- **Validation experiment:** a static audit (R10 red team): grep the final script for every "%" format and check that each is produced by `f_lbl` with a declared type. Pass: 0 untyped percentages.
- **Existing evidence:** spec §15 and APEX ∞ §17 (requirement); [study:x1_behavioral] §0.6 (the reliability cue on the Clean label); the calibration hierarchy (Van Calster et al. 2016, verified by study calib_ml B).
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL helper; used by M4, M5, M6, M7). Redundancy: none. It is the single labelling path.
- **Sources:** spec §4.7, §13.3, §15; APEX ∞ §17; [study:x1_behavioral] §0.6, X1B-1; [study:calib_ml] §1.7b.

### 3.2 The outcome registry (O1-O7)

- **Classification:** E (definitions); strong.
- **Definition:** a probability is only meaningful for a precisely defined event. APEX registers these outcomes; each carries an ID, a forecast object, a baseline, a resolution rule and a proper score. APEX ∞ §16.2: "These are different prediction tasks. Never use the result of one as proof of another."

  | ID | Event (decision at the close of bar t) | Label | Resolution bar | Baseline (§3.3) | Proper score |
  |---|---|---|---|---|---|
  | O1 | **Target reached within H** (the active DOL) | y = 1{∃k ∈ 1..H: high_{t+k} > L} for a liquidity level (strict trade-through); ≥ for an array (FVG/OB); mirrored for sell-side | first hit, else t + H | p₀(d, side, state) | Brier, LL |
  | O2 | **Stop/invalidation before target** (race) | z ∈ {T, S, N}: target first, stop first, neither within H. O2a = P(T \| decided ≤ H); O2b = the unconditional triple | first barrier, else t + H | driftless race f_raceH(·, σ_eff, μ = 0) | LL on O2a; ranked probability score (RPS) on O2b |
  | O3 | **Neither event reached** | z = N | t + H | 1 − P(decided ≤ H) from the race model | part of O2b |
  | O4 | **Forecast direction correct after H** | y = 1{s·(C_{t+H} − C_t) > ε}, ε = max(1 tick, 0.01·ATR); ties excluded and counted | t + H | drift baseline b_t (doc 12 §3.17) | Brier vs b_t (R record only, §3.21) |
  | O5 | **Liquidity pool reached within H** (every candidate pool, not only the selected one) | as O1, for each candidate probe | as O1 | p₀ | Brier per probe; the sum over one side's ladder is a discretised CRPS of the maximum-excursion forecast [study:calib_ml §1.3] |
  | O6 | **Interval coverage** | y = 1{q10 ≤ z_{t,k} ≤ q90} (doc 12 §3.18) | t + k | nominal 0.80 | interval score |
  | O7 | **Trade outcome** | net R after costs: target R, stop −1R, or the mark-to-close at expiry | as O2 | the driftless expectancy 0 minus costs | not a probability; R record with a block CI (SKEP-4) |

- **Market mechanism:** none. Two geometric facts govern the labels:
  - On one side of price the nearest level is always touched before any farther one (continuous paths). "Which liquidity is taken next" is therefore non-trivial only *across* sides (O2), and within a side the question is *how far* (O5) [study:calib_ml §1.3].
  - Same-bar double touches of target and stop are rare. They occur on 0.6-1.7% of engine-like trials against 1-minute truth, and DOL v2's bar-path rule (a gap at the open decides; bull bar O-L-H-C, bear bar O-H-L-C; `f_step` 1434-1459) biases WIN% by ≤ 0.3 pp [study:skeptic §0.12]. On 15-minute bars: 1.03% of trials, 0.14% disagreement with the 1-minute truth [study:x1_tv_validation].
- **Mathematical implementation:**
  - Every record stores its forecast(s) **frozen at the open bar**: uncapped p, p₀, the displayed p, d, side, tercile and the bar of opening.
  - Records are followed for exactly H bars or until resolution, so there is no early censoring. The Kaplan-Meier curve then equals the empirical CDF of min(T, H + 1) [study:skeptic SKEP-1].
  - The hit rule for liquidity is strict (`>`), matching v2's `touched` (623-626) and its ledger (1436).
  - O2b's three classes are scored with the RPS for ordered outcomes, or with the multiclass Brier score. O2a is scored only on decided races.
  - **Knowable at:** the resolution bar. A record is booked inside the confirmed-bar block only.
- **Required data:** OHLC; the level registry; the invalidation level; the scenario side.
- **Pine v6 availability:** feasible. DOL v2 already implements O1/O2/O7 in `Trial`, `f_step` and `f_book` (375-395, 1434-1500).
- **Proxy limitations:** bar extremes stand in for the continuous path. The reflection ratio of 1.99-2.02 on real bars shows that highs and lows do capture the continuous maximum for touches [study:quant_pot §0.4]. Close-based events (break by close) need the BGK shift (+0.5826·σ_bar) or their own surface [study:quant_pot §1.4].
- **Useful when:** always. A displayed probability must name its O-ID and H in the tooltip.
- **Fails when:** outcomes are mixed. For example, a strategy bracket with a stop measures O2, not O1; scoring O2 trades against p₀ makes every picker look 15-25 pp worse than its baseline [study:x1_tv_validation §0.3].
- **Validation experiment:** P8 parity (§8). The Pine ledger's labels equal the Python reference labels on the same bars, with 0 mismatches.
- **Existing evidence:** [study:calib_ml] §1.3; [study:skeptic] §0.12; [study:x1_tv_validation] §1.1, §2.2; [study:quant_pot] §0.4.
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL; every ledger). Redundancy: O1 is O5 restricted to the selected target. Compute O5 once, and flag the selected probe (role 1, §3.5).
- **Sources:** APEX ∞ §16.2; spec §15; López de Prado 2018 ch. 3 (triple barrier; via [study:x1_tv_validation], unverified here).

### 3.3 Baselines: climatology, distance-matched random level, mirror, driftless race, drift, naive selectors

- **Classification:** A; strong (distance-matched, race, drift); moderate (mirror).
- **Definition:** the reference forecasts any APEX probability or verdict must be compared with. Skill means beating the right baseline, not 50% and not climatology.
- **Market mechanism:** most DOL "magnet" claims reduce to geometry: distance, volatility and the clock [study:skeptic §0.1; E3 B.0]. Whoever is on the other side of a naive "hit 75%" claim is a random level at the same distance, which is also hit 75% of the time.
- **Mathematical implementation:**
  - **Climatology:** p_clim = the rolling resolved outcome rate of the same outcome and H over the last N_c records, regardless of features. It is reported for completeness (spec §15 "baseline comparison"), but it is too easy for touch outcomes because it ignores distance.
  - **Distance-matched random level** (DOL v2 `f_potBase`, 1314-1322):
    - p₀(d, side, r) = (n_eff·p̂_E + m·p_A)/(n_eff + m), clamped to [0.01, 0.99], with n_eff = n/(0.6H) and m = `priorM` = 30;
    - p̂_E = S_r(d/bStep)/n is the empirical survival of maximum excursions in regime row r (`f_empPoT` 1284-1300; `nMin = max(150, 20H)`, else pooled rows);
    - p_A = the driftless first passage 2Φ(−d/(σ√H)) via `f_pot(d, σ, 0, H)` (434-444).
  - **Mirror level:**
    - the same ATR distance on the opposite side, the same bar and the same hit rule, with its own p₀ [study:skeptic SKEP-2];
    - paired residual D = (y − p₀) − (y_m − p₀,m). D cancels miscalibration common to both sides (clock, volatility state, roll gaps).
  - **Driftless race:** P(target first | decided ≤ H) = P_W/(P_W + P_L), with P_W = f_raceH(a, b, σ_eff, 0, H) and P_L = f_raceH(b, a, σ_eff, 0, H) (466-482). σ_eff = √(V_H/H) from the forward-variance clock (doc 12 §3.5).
  - **Drift baseline** for direction (doc 12 §3.17): b_t = u if s = +1 and 1 − u if s = −1, where u is the window's share of up-moves at H.
  - **Naive selectors** for target choice: the nearest pool, a random candidate, the runner-up by score, the "geometry" pick (max d·p₀), and v2's old score [study:calib_ml CAL-3; study:skeptic SKEP-5].
  - **Analytic sanity anchor:** p₀ ≈ 2Φ(−dκ/√H) with per-bar σ = ATR/κ and κ = √(8/π) ≈ 1.60. This gives 77% / 56% / 38% at 1 / 2 / 3 ATR, H = 30, against measured 75-80% / 54-62% / 39-47%; measured κ is 1.39-1.54 [study:skeptic §0.2, B]. *(R10 recomputed: 0.770 / 0.559 / 0.381.)*
  - **Knowable at:** t. Every baseline uses only windows completed before t (`f_bump` from completed windows, 1527-1532).
- **Required data:** OHLC, ATR, the empirical surface, the level registry.
- **Pine v6 availability:** feasible; already in v2 (p₀, race). The mirror costs one extra record per DOL record.
- **Proxy limitations:** the baseline is itself a model, and its errors shift every excess: ±2-3 pp by clock window, +3 to −8 pp by volatility state, −4 pp with roll gaps [study:skeptic]. The mirror removes the direction-free part.
- **Useful when:** always. Every rate on screen is shown as "hit / exp".
- **Fails when:**
  - the surface is corrupted (roll gaps: GC 1h CITL −4.25 pp after the first 300 probes [study:calib_ml]);
  - the regime key carries no information; v2's HTF-regime rows have no side skill but absorb trend beta [study:skeptic §0.3].
- **Validation experiment:** P6 (§8), the placebo test of the mirror-controlled verdict.
- **Existing evidence:**
  - distance-matched baseline: slope 0.93-1.04 and CITL −1.4 … +2.0 pp on 13 clean sets [study:calib_ml];
  - pure distance-only lookup within −0.004 … +0.008 Brier of each instrument's own fitted model [E3 B.7];
  - an "always long" picker beats its mirror by +8.3 ± 3.9 pp (EURUSD 1h) and +10.8 ± 6.2 pp (GC 1h) through drift alone, which the regime-split baseline absorbs [study:skeptic §0.3].
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL; M4 DOL). Brier skill and log-loss skill are reported against p₀ (primary) and climatology (secondary). Edge verdicts use the mirror (§3.17). Redundancy: p₀ is also the backbone (§3.4). That is intentional: "skill over p₀" and "calibration of p₀" are different claims (§4).
- **Sources:** [study:calib_ml] §1.1-1.4; [study:skeptic] §0.1-0.3, SKEP-2, SKEP-5; [study:quant_pot] §1.2-1.3; [E3] B.7; DOL v2 434-482, 1284-1322.

### 3.4 The probability backbone: driftless empirical surface with an analytic prior and state conditioning (the K3 producer)

- **Classification:** A; strong (surface, zero drift); moderate (state conditioning, shipped prior).
- **Definition:** the model that produces APEX's touch probability (PoT) for O1/O5. It is an empirical first-passage frequency of random levels at the same distance on this chart, blended with the analytic driftless prior, optionally split by volatility state with partial pooling.
- **Market mechanism:** first passage of a near-martingale whose variance is structured (volatility clustering and the intraday clock). Fat tails act through the terminal distribution: PoT(d) = 2·P(X_H > d) for whatever distribution X_H has (the reflection identity holds on real bars, ratio 1.99-2.02) [study:quant_pot §0.4].
- **Mathematical implementation:**
  - p(d, side, g) = (n_eff,g·p̂_E,g(d) + m·p_parent(d))/(n_eff,g + m), with m = 30. The parent is the pooled row, whose own parent is the analytic prior p_A (partial pooling, `11` §3.13).
  - **Drift = 0 everywhere** (QPOT-01). This replaces v2's `f_potModel(…, potMu·side)` (2067), which carries a 50-bar drift into the analytic prior.
  - **State g** (one of):
    - (a) a volatility tercile with partial pooling (+1.79% log loss, CI +1.45 … +2.13%, all 6 CME symbols [study:quant_pot]). *(R10: quant_pot's tercile is of the forward-variance ratio q = √V_H/(ATR·√H), not of the ATR14-percentile tercile g that the cone and the calibration audit use. For the ATR-percentile state the evidence is E4's regime rows, which cut the state-conditional reliability error by 71-95% on CME [E4 §5.2].)*
    - (b) the blended unit u = √(ATR14·ATR100) as the distance unit (E4 P3, the post hoc default). It cuts the expansion-state CITL from −5.6 / −6.3 / −8.3 pp to −2.0 / −3.2 / −3.5 pp (1h H20 / 1h H60 / 5m H60) [E4 §6.2]. *(R10, from E4's own R10 caveat: "removes most" holds at H = 20 only; at H = 60 it removes about half, and it loses to regime rows on 5m by 0.47-0.60% log loss.)*
    - The choice belongs to R2/R5 (doc 03 F21). This document requires only that the **calibration audit is per state** (§3.8).
  - **Grade the uncapped value.** v2 caps at 0.95 in `f_pot` (444) and `f_potModel` (1310). The cap moves to display only (QPOT-09); its impact on grading is ≤ 0.4 pp [study:quant_pot §1.18].
  - **Shipped prior (optional):** a research surface per asset class, or E3's compact curve logit p = a + b₁ ln d + b₂ (ln d)² + c·lvr (pooled IS coefficients: 1h a = +1.494, b₁ = −1.019, b₂ = −0.259, c = −1.341; 5m a = +1.548, b₁ = −1.053, b₂ = −0.174, c = −0.573) [E3 B.7].
    - Ranking transfers across instruments, but the level does not on 1-hour charts (5-10 pp off on held-out instruments; 1-5 pp off on the instrument's own later period).
    - A shipped prior is therefore K3 at best and needs the on-chart gate.
  - **Knowable at:** t. The surface is bumped only from completed windows (1527-1532) and learns on all loaded confirmed bars, so it is warm before the ledger starts [study:quant_pot §1.12].
- **Required data:** OHLC; ATR14 (and ATR100 for the blended unit); the volatility tercile.
- **Pine v6 availability:** feasible; it exists in v2 (`sUp`/`sDn` arrays, 3 rows × 61 bins). A tercile split triples the rows (3 × 3 × 61 ints per side).
- **Proxy limitations:**
  - It is the touch rate of a *random* level. It knows nothing about order books.
  - The surface is blind to the clock unless keyed by time of day (TIME-2). E4 found that adding the clock to regime rows was not consistently better. *(R10, from E4's red team: on intraday CME the clock-only surface matches or beats the regime rows (regime + clock vs clock only: 5m −0.04% / +0.07%, CIs include 0) [E4 R10.3 item 5]. On 5m the "state" information is largely session seasonality.)*
  - BTC keeps a +2.2 … +3.5 pp level error under every static model, because the 2021-2025 period travelled further in ATR units than 2016-2020 [E4 §5.2].
- **Useful when:** always, as the K3 PoT and as p₀.
- **Fails when:** the data are corrupted (roll gaps, interleaved contract months); after a regime shift in travel per ATR (BTC eras); beyond the grid (d > 15 ATR, rare).
- **Validation experiment:** P2 (§8): per-chart and per-state calibration on fresh data.
- **Existing evidence:**
  - slope 0.99 and ECE 0.004 on about 1.2 M 5-minute rows (6 CME symbols, H = 30) [study:quant_pot §2.2];
  - slope 0.93-1.04 and CITL −1.4 … +2.0 pp on 13 clean sets [study:calib_ml];
  - the engine's analytic model with drift has slope 0.66 [study:quant_pot];
  - drift removal: +3.66% log loss, CI +2.99 … +4.32%, positive on all 6 symbols and on 77% of 326 symbol-days [study:quant_pot].
- **APEX recommendation:** **INCLUDE-CORE** (M4 DOL). It produces K3, and K4 after the gate. Redundancy: the same distribution gives the reach bands (`f_reachD`, 1325-1338) and, through the reflection identity, the cone's tail at H (doc 12 §4). These must agree within sampling error (an MV consistency check).
- **Sources:** [study:quant_pot] §0, §1.12-1.18, §2.2, QPOT-01/03/09; [study:calib_ml] §0; [E3] B.7, D.5; [E4] §5.2, §6.2; DOL v2 434-444, 1284-1322, 2067.

### 3.5 The candidate (shadow) ledger: the data source for every calibration claim

- **Classification:** A; moderate.
- **Definition:** a full-information ledger that opens a probe for **every eligible candidate level** once per H bars, not only for the selected DOL. It also opens role probes for the selected target, the nearest pool, a random candidate, the runner-up and the mirror level. Doc 12 adds two sibling ledgers that follow the same rules: the scenario ledger (doc 12 §3.17) and the cone ledger (doc 12 §3.18).
- **Market mechanism:** none. Grading only the chosen targets conditions every statistic on the selection policy (bandit feedback): a down-weighted family is chosen less and stops updating [study:calib_ml §1.31]. Full information removes that bias and raises the sample size 2-3×.
- **Mathematical implementation** (study calib_ml CAL-3, with the SKEP-2 mirror):
  - **Probe** (a user-defined type) fields:
    - lvId, family, side, liq (hit rule), edge price;
    - bar0 (open bar), d0 (ATR), tercile g0;
    - p₀ at open (`f_potBase`); p_m, the uncapped model PoT at open; p_show, the displayed (possibly calibrated) PoT at open;
    - role ∈ {0 routine, 1 active DOL, 2 nearest, 3 random candidate, 4 runner-up, 5 mirror}.
  - **Opening:** on a confirmed bar inside the calculation window, for each pool level with 0.25 ≤ d ≤ maxATR and `bar_index − lastProbe ≥ H`. At most one open routine probe per level. Hard cap 256 open probes; drop the farthest routine probes first.
  - **Grading:** on each confirmed bar, before sweeps delete levels. Hit by the outcome's rule (O1/O5), or expiry at bar0 + H. Booking runs inside `if barstate.isconfirmed`.
  - **Learning:**
    - role-0 probes feed the calibrators (§3.13) and scorecards; role > 0 probes feed the league table and verdicts only;
    - learners use **cohort-delayed** availability: an outcome becomes available to a learner at bar0 + H even when it hit earlier. This removes the early-resolution bias and halved the probes needed on 1h/5m H = 20 in E4 (finding 5).
  - **Blocks** are keyed by the **open** bar, with width W = max(2H, min(max(4H, bars per day), calcBars/25)) (SKEP-3). They are centred, and a block counts only when closed.
  - **Knowable at:** a forecast is frozen at bar0's close; y at the resolution bar. Nothing uses outcomes before resolution.
- **Required data:** the level registry, p₀, the displayed PoT, the volatility tercile.
- **Pine v6 availability:** feasible. A `type Probe` with `var array<Probe>` and O(1) work per open probe per bar, plus O(pool) snapshots. UDT fields may hold collections; collections are limited to 100,000 elements [docs; study:calib_ml 4.0]. Effort about 90 lines [study:calib_ml CAL-3].
- **Proxy limitations:** probes on one bar share one price path (handled by blocks). The pool definition decides what "candidate" means.
- **Useful when:** always. It is the only route to the ≥ 100 events and ≥ 100 non-events that calibration assessment needs (§3.18). The active ledger takes about 250 trials to get there, which many charts never reach [study:calib_ml §0.9].
- **Fails when:** the pool is tiny (few probes), or H is so long that few blocks close (G < 20). In that case the gate says why.
- **Validation experiment:** P8 parity (§8).
- **Existing evidence:**
  - 2,477-3,473 probes per 5,000 bars, deff 1.4-2.8 on clean sets (7.7 on GC 1h), SE of the excess hit rate 0.87-1.38 pp [study:calib_ml §2.2f];
  - selected-only trials: SE 1.41-1.74 pp, and per-family SEs about 2× larger (3-5 pp) than typical lifts (2-7 pp) [study:calib_ml].
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL). Redundancy: it replaces v2's selected-only statistics as the learning source; v2's active ledger stays as role 1.
- **Sources:** [study:calib_ml] §0.9, §1.31, §2.2f, CAL-3; [study:skeptic] SKEP-2, SKEP-3; [E4] §5.4 finding 5; DOL v2 375-395, 1461-1500, 2037-2046.

### 3.6 Brier score and the (generalised) Murphy decomposition

- **Classification:** A for use; E for the algebra (derived below); strong.
- **Definition:** Brier score B = (1/n)Σ(p_i − y_i)². It is strictly proper. With forecasts grouped into K bins it decomposes into reliability (REL, calibration error), resolution (RES, discrimination beyond the base rate) and uncertainty (UNC, the outcome variance).
- **Market mechanism:** none (measurement).
- **Mathematical implementation:**
  - Per bin k: n_k, p̄_k = mean forecast, ȳ_k = observed rate; overall ȳ.
  - Classic decomposition (Murphy 1973, via [study:calib_ml]): REL = (1/n)Σ_k n_k(p̄_k − ȳ_k)²; RES = (1/n)Σ_k n_k(ȳ_k − ȳ)²; UNC = ȳ(1 − ȳ).
  - **Exact for continuous forecasts** (derived in this pass; known in the literature as the generalised decomposition, Stephenson, Coelho & Jolliffe 2008, **unverified**): B = REL − RES + UNC + WBV − 2·WBC, with:
    - WBV = (1/n)Σ_kΣ_{i∈k}(p_i − p̄_k)² (within-bin forecast variance);
    - WBC = (1/n)Σ_kΣ_{i∈k}(p_i − p̄_k)(y_i − ȳ_k) (within-bin covariance).
    - Derivation: within bin k, Σ(p_i − y_i)² = Σ(p_i − p̄_k)² − 2Σ(p_i − p̄_k)(y_i − ȳ_k) + n_k(p̄_k − ȳ_k)² + n_kȳ_k(1 − ȳ_k). Then use Σ_k n_kȳ_k(1 − ȳ_k) = nȳ(1 − ȳ) − Σ_k n_k(ȳ_k − ȳ)². *(R10 re-derived the identity and checked it numerically: on 5,000 simulated forecasts in 10 equal-mass bins, Brier and REL − RES + UNC + WBV − 2·WBC agree to 3e-17.)*
  - **Online sufficient statistics per bin:** [n_k, Σp, Σy, Σp², Σpy]. Every term above follows from them: WBV_k = Σp² − n_kp̄_k²; WBC_k = Σpy − n_kp̄_kȳ_k.
  - **Skill:**
    - BSS_ref = 1 − B/B_ref, with B_ref computed from the reference forecast frozen on the same records (p₀ primary, climatology secondary);
    - a paired difference ΔB = mean(b_ref,i − b_i) with an open-keyed block variance gives a CI (DM-style, `11` §3.20).
  - Multiclass O2b: B = (1/n)Σ_iΣ_c(p_ic − y_ic)². RPS = (1/(C − 1))Σ_iΣ_c(P_ic − Y_ic)² with cumulative P, Y over the ordered classes S < N < T.
  - **Knowable at:** after resolution.
- **Required data:** frozen forecasts and outcomes (§3.5).
- **Pine v6 availability:** feasible. 10 bins × 5 floats per outcome, H and state, in `var array<float>`. O(1) per booking.
- **Proxy limitations:** Brier differences between good models are tiny (1e-4 scale; E3's ΔBrier values) and need many independent blocks. REL from 10 bins under-states state-conditional miscalibration, because bins average over states [E4 §5.2].
- **Useful when:** scoring O1/O2/O5 and comparing the displayed PoT with p₀.
- **Fails when:** computed on capped or intrabar values (§3.24), or on selected targets only.
- **Validation experiment:** included in P2 and P8 (§8). The online decomposition equals the offline one exactly.
- **Existing evidence:**
  - E3 B.7: Brier of a distance-only lookup vs each instrument's own model, −0.0035 … +0.0076;
  - E4 §5.2: ΔREL_cond fell 52-95% with regime conditioning while marginal REL barely moved, so the gain showed up as resolution.
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL scorecards; M6 FQ inputs). Redundancy: log loss (§3.7) ranks models similarly. Show Brier and BSS to users and use log loss for gates.
- **Sources:** [study:calib_ml] §1.5-1.6; [E3] B.7; [E4] §5.2; Murphy 1973 and Brier 1950 (via study; unverified here); Stephenson et al. 2008 (unverified; the identity was derived here).

### 3.7 Log loss, information gain and relative skill

- **Classification:** A; strong.
- **Definition:** LL = −(1/n)Σ[y ln p + (1 − y) ln(1 − p)]. It is strictly proper, and it punishes confident misses without bound.
- **Market mechanism:** none.
- **Mathematical implementation:**
  - Grading clamp p ∈ [0.001, 0.999] (calib_ml's `f_ll`). In research, [1e-4, 1 − 1e-4].
  - Relative skill ΔLL% = 100·(LL_ref − LL)/LL_ref, with + = better. Information gain per outcome in bits: IG = (LL_ref − LL)/ln 2.
  - **Prequential gate statistic:** C_M − C_ref, the cumulative log-loss difference over role-0 probes, each scored with the forecasts frozen at open (§3.16).
  - **Knowable at:** after resolution.
- **Required data:** as §3.6.
- **Pine v6 availability:** feasible (`math.log`). O(1).
- **Proxy limitations:** heavily influenced by a few near-0/near-1 forecasts, so the clamp matters. Uncapped values must be graded (§3.4).
- **Useful when:** gating learners, and catching over-confidence. The drifted race (slope 0.69) cost 3.58% log loss [study:quant_pot].
- **Fails when:** forecasts are capped (improper near d = 0) or compared on different record sets.
- **Validation experiment:** P3 (§8): the gated calibrator's ΔLL on fresh data.
- **Existing evidence:** all learner comparisons in [study:calib_ml] §2.2-2.3, [study:quant_pot] §2.2-2.3 and [R8-G] Part 2 are in ΔLL%.
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL, gate and scorecard). Display as "ΔLL vs random level" in Debug only. Redundancy: Brier (§3.6).
- **Sources:** [study:calib_ml] §1.5; [study:quant_pot] §1.15; Gneiting & Raftery 2007 (via study; unverified here).

### 3.8 Reliability diagrams and expected calibration error (ECE), marginal and state-conditional

- **Classification:** A; strong as a method. The ECE number is noisy at chart sample sizes.
- **Definition:**
  - A reliability diagram plots ȳ_k against p̄_k per forecast bin, with consistency bands.
  - ECE = Σ_k (n_k/n)|ȳ_k − p̄_k|.
  - A **state-conditional** reliability table repeats the diagram (or the CITL) within each volatility tercile.
- **Market mechanism:** none. However, state bias is a real market effect. ATR14-normalised excursions are larger after quiet periods and smaller after loud ones, so a pooled surface over-predicts in expansion and under-predicts in compression [E4 §5.2; doc 12 §3.12].
- **Mathematical implementation:**
  - **Bins:** equal-mass (quantiles of past forecasts), not equal-width, because the plug-in ECE is biased upward at small n (Roelofs et al. 2020; Kumar et al. 2019; verified by study calib_ml B).
    - On chart, compute bin edges from the forecasts of the previous 500 resolved probes and freeze them for the next 500, so the bins are stable.
    - K = 5 in the Detailed view, 10 in Debug.
  - **Consistency band:** under perfect calibration ȳ_k lies in p̄_k ± 1.96·√(deff·p̄_k(1 − p̄_k)/n_k) (in the spirit of Bröcker & Smith 2007, via study). Show bin k only when n_k/deff ≥ 30.
  - **Bias-corrected squared error** (research readout): ECE²_bc = Σ_k (n_k/n)·max(0, (ȳ_k − p̄_k)² − deff·ȳ_k(1 − ȳ_k)/(n_k − 1)). This is an approximation in the spirit of Bröcker 2012 and Kumar et al. 2019; the exact estimators in those papers were **not verified** here.
  - **State-conditional:** the same statistics per volatility tercile g. The audit flag is any tercile whose CITL confidence sequence excludes ±5 pp (§3.18 clause e).
  - **Noise floor** (E4 §5.4, random design, H = 20): a perfectly calibrated forecast scored on N resolved outcomes shows a median ECE of:

    | Resolved outcomes | Median ECE of a perfect forecast | 90th percentile |
    |---|---|---|
    | 500 | 4.4-4.8 pp | 6.4-7.2 pp |
    | 1,000 | 2.8-3.3 pp | 3.7-4.8 pp |
    | 2,000 | 1.5-2.4 pp | 2.0-3.8 pp |
    | 4,000 | 0.8-1.5 pp | 1.1-2.4 pp |

    In the grid design (fixed levels every bar) the floor is roughly twice as high.
  - **Display rule:** an ECE number only with ≥ 2,000 resolved outcomes spanning ≥ 1,000 bars (E4 §6.4); otherwise "not enough history".
  - **Knowable at:** after resolution.
- **Required data:** as §3.6, plus the tercile at open.
- **Pine v6 availability:** feasible. 10 bins × 5 floats × 3 terciles; the edges from `array.percentile_linear_interpolation` on a 500-element buffer [docs], recomputed every 500 resolutions.
- **Proxy limitations:** ECE depends on binning; a single marginal diagram hides ±4-8 pp state biases.
- **Useful when:** the Debug calibration panel, and the per-state audit.
- **Fails when:** used as a label gate at small n. The rule "n ≥ 200 and ECE ≤ 5 pp" labelled 36% of materially miscalibrated streams at some point and 7.8% of checks [R8-G].
- **Validation experiment:** P10 (§8), the state-conditional clause.
- **Existing evidence:** [E4] §5.2 (CITL by state, pooled surface: +3.8 … +6.4 pp in compression, −5.6 … −8.3 pp in expansion on 1h/5m; regime rows cut the state-conditional reliability error by 71-95% on CME); [E4] §5.4 (noise floor); [R8-G] (the ECE gate's false labels).
- **APEX recommendation:** **INCLUDE-CORE** for the state-conditional audit (M8). **INCLUDE-OPTIONAL** (Debug, off by default) for the diagram and the ECE readout under the display rule. **EXCLUDE** ECE as a gate. Redundancy: CITL by state (§3.9) carries most of this information in one number per state.
- **Sources:** [E4] §5.2, §5.4, §6.2-6.4; [study:calib_ml] §1.6; [R8-G]; Roelofs et al. 2020, Kumar et al. 2019 (verified by study B, abstracts); Bröcker & Smith 2007, Bröcker 2012 (via study; unverified).

### 3.9 Calibration intercept, slope, calibration-in-the-large, the calibration hierarchy and Spiegelhalter's z

- **Classification:** A; strong (CITL, slope, hierarchy); moderate (Spiegelhalter z).
- **Definition:**
  - CITL = ȳ − p̄ (observed minus forecast).
  - **Calibration slope b and intercept a:** the logistic regression y ~ a + b·logit p (Cox 1958, via study). b < 1 means over-confident and b > 1 under-confident.
  - **Calibration intercept** (slope fixed at 1): the a that solves Σ(y_i − σ(a + z_i)) = 0.
  - **Calibration hierarchy** (Van Calster et al. 2016, verified by study calib_ml B): mean (CITL), weak (a = 0 and b = 1), moderate (the reliability curve), strong (correct for every covariate pattern; "unrealistic"). The authors argue that moderate calibration suffices for non-harmful risk-based decisions. *(R10: softened from "guarantees"; only the abstract was verified, via the study.)* Note that the §3.18 gate certifies only mean and weak calibration, not moderate.
  - **Spiegelhalter's z** = Σ(y − p)(1 − 2p)/√Σ(1 − 2p)²p(1 − p).
- **Market mechanism:** none.
- **Mathematical implementation:**
  - **Exact MLE slope** by iteratively reweighted least squares (IRLS/Newton) on a ring buffer of the last N_s = 4,000 resolved role-0 probes (z_i, y_i).
    - Each iteration: p_i = σ(a + b·z_i), w_i = p_i(1 − p_i), g = (Σ(y − p), Σ(y − p)z), H = [[Σw, Σwz], [Σwz, Σwz²]], (a, b) += H⁻¹g.
    - 10-15 iterations, evaluated on the last bar and every 50 confirmed bars for the gate. This is what [R8-G] used.
  - Cheap alternative: read b from the online Platt map (§3.13). On clean sets the OPS slope settled at 0.83-1.11 [study:calib_ml B1].
  - Its CI comes from the sandwich variance with block-summed scores. Show the slope only with ≥ 100 effective events and ≥ 100 effective non-events (Collins, Ogundimu & Altman 2016, verified by study calib_ml B).
  - **CITL test:** S = Σ(y − p), block variance V (§3.17). The CITL CI uses the anytime boundary (§3.17).
  - **Spiegelhalter z/√deff** is secondary. It is weak against a pure intercept shift: GC 1h has CITL −4.25 pp but z only 2.45, and about 0.9 after deff 7.7 [study:calib_ml B2].
  - **Display by hierarchy:** "mean" (CITL ± band) once n_eff ≥ 30; "weak" (slope) once the events/non-events rule holds; "moderate" (5-bin strip) once every shown bin has n_eff ≥ 30.
  - **Knowable at:** after resolution; evaluated on confirmed bars.
- **Required data:** as §3.6.
- **Pine v6 availability:** feasible. IRLS over 4,000 rows × 15 iterations is about 60,000 loop steps on a strided bar. The loop limit is 500 ms per loop per bar [docs]; the actual timing is **unverified** and is measured in P8. The O(1) alternative is the OPS slope.
- **Proxy limitations:** the slope from a small sample is noisy. In [R8-G] two under-confident streams (true slope 1.34-1.35) were briefly estimated inside [0.8, 1.25].
- **Useful when:** gating K4 (CITL and slope), and the Debug calibration panel.
- **Fails when:** few events or non-events exist (extreme base rates at very near or very far levels).
- **Validation experiment:** P1 (§8).
- **Existing evidence:** backbone slopes 0.93-1.04 [study:calib_ml], 0.99 [study:quant_pot], 0.93-1.03 [R8-G]; the v2 analytic with drift 0.66; the v2 race with drift 0.69 [study:quant_pot].
- **APEX recommendation:** **INCLUDE-CORE** (M8 gate clauses c and d; the Debug panel). Spiegelhalter: **INCLUDE-OPTIONAL** (Debug). Redundancy: the slope from IRLS and from OPS estimate the same thing; use IRLS for the gate and OPS for the correction.
- **Sources:** [study:calib_ml] §1.6-1.7b, B1, B2; [study:quant_pot] §2.2-2.3; [R8-G]; Van Calster et al. 2016 and Collins et al. 2016 (verified by study B, abstracts); Cox 1958 and Spiegelhalter 1986 (via study).

### 3.10 Precision, recall, false-positive rate and AUC (for signals and thresholded probabilities)

- **Classification:** A; strong as a method. No APEX signal has demonstrated skill yet.
- **Definition:** for a binary decision rule D (a BUY/SELL state, or "show the target only if PoT ≥ τ") against a registered outcome y (O4, O2a or O7 > 0):
  - TP = #{D = 1, y = 1}, FP = #{D = 1, y = 0}, FN = #{D = 0, y = 1}, TN = #{D = 0, y = 0};
  - precision = TP/(TP + FP), recall = TP/(TP + FN), FPR = FP/(FP + TN);
  - AUC = P(p_i > p_j | y_i = 1, y_j = 0), the Mann-Whitney statistic.
- **Market mechanism:** none. A rule can have high precision only because its outcome is common at its typical distance or in its drift window.
- **Mathematical implementation:**
  - **Rate-matched placebo:** the precision of D is compared with the precision of a placebo rule with the same firing rate, side mix, distance mix and time-of-day mix (randomised firing on the same bars).
    - Lift = precision/precision_placebo.
    - For thresholded PoT, the placebo's expected precision is the mean p₀ of the selected records.
  - **Overlap:** signals within H bars share outcomes. Use block variances for the CIs (Wilson on (k/deff, n/deff)).
  - **AUC online:** a 20-bin histogram of p for y = 1 and for y = 0. AUC ≈ Σ_j h1_j·(H0_{<j} + 0.5·h0_j)/(n1·n0).
  - **Multiplicity:** FAST and BALANCED, BUY and SELL, and several horizons are several tests. Use Holm in MV (`11` §3.22).
  - **Knowable at:** after resolution.
- **Required data:** signal records with frozen states; outcomes.
- **Pine v6 availability:** feasible; counts in `var` arrays.
- **Proxy limitations:** precision depends on the threshold and the base rate; recall depends on what counts as an "opportunity".
- **Useful when:** the Debug signal scorecard (R type) and the MV validation of signal modes. Spec §13.3 forbids invented probability percentages for modes; these are records, not probabilities.
- **Fails when:** shown without the placebo's precision, which makes a common outcome look like skill.
- **Validation experiment:** P9 (§8).
- **Existing evidence:**
  - E3 B.7: AUC 0.68-0.80 for the distance-based reach curve. That is discrimination by distance alone, not a liquidity edge.
  - E1 §5: no directional method beats always-up at H.
- **APEX recommendation:** **INCLUDE-CORE** in MV and in the Debug scorecard (R type). Never on the Clean chart. Redundancy: AUC overlaps with RES in the Brier decomposition.
- **Sources:** spec §15; [E3] B.7; [E1] §5; `11` §3.22.

### 3.11 Binned reliability recalibration (histogram binning, tracking/calibeating)

- **Classification:** C (on-chart use); strong (against).
- **Definition:** replace each forecast by the running outcome average of its forecast bin, optionally shrunk toward the forecast: p' = (k_b + m·p)/(n_b + m). Calibeating ("tracking") applies this to an expert's forecasts (Foster & Hart 2023, via study).
- **Market mechanism:** none.
- **Mathematical implementation:** 10 bins on p; [n_b, k_b] per bin, updated at resolution (cohort-delayed); m = 20. Knowable at t from outcomes resolved before t.
- **Required data:** the ledger.
- **Pine v6 availability:** feasible and cheap.
- **Proxy limitations:** a bin-constant map discards within-bin distance information. Histogram-type calibration needs O(B/ε²) samples, against O(1/ε²) for scaling methods (Kumar et al. 2019, via study).
- **Useful when:** never on chart. Offline, on pooled multi-symbol data with ≥ 10⁴ outcomes per bin, as a diagnostic.
- **Fails when:** applied to an already calibrated backbone at ledger sizes: it adds variance.
- **Validation experiment:** none further (settled at ledger scale).
- **Existing evidence:**
  - 10-bin tracking was worse than raw on 13/13 clean sets (−0.55 … −1.68%) and did not rescue GC 1h (−0.72%) [R8-G];
  - TOPS −1.4 … −3.1% [study:calib_ml B1];
  - 10-bin recalibration was worse than its prior in E4's 48/48 comparisons and never fell below about 3.6 pp error [E4 §5.4]. (R10: the 48/48 are point estimates on shared data; 3 CIs, all BTC random-design cells, include 0.)
- **APEX recommendation:** **EXCLUDE** (the bins remain a *display* in §3.8, never a re-map). Redundancy: isotonic (§3.12).
- **Sources:** [R8-G]; [study:calib_ml] §1.9, B1; [E4] §5.4, §6.3.

### 3.12 Isotonic regression by pool-adjacent-violators (PAV) in a bounded buffer

- **Classification:** C (on-chart); strong (against). A (method), for large offline samples.
- **Definition:** the monotone non-decreasing step function f minimising Σ(y_i − f(p_i))² over a buffer of the last N resolved (p, y) pairs. It is used as p' = f(p).
- **Market mechanism:** none.
- **Mathematical implementation:**
  - Sort the buffer by p. Scan with a stack of blocks (value v, weight w, right edge x). Push (y_i, 1, p_i); while the top two blocks violate v_{−2} > v_{−1}, merge them into ((v_{−2}w_{−2} + v_{−1}w_{−1})/(w_{−2} + w_{−1}), w_{−2} + w_{−1}).
  - Prediction: the block value at the first right edge ≥ p, clamped to [0.005, 0.995].
  - Buffer N = 1,000 resolved probes; refit every 25 resolutions; used once ≥ 200 are resolved. This is E4's and [R8-G]'s design.
  - Cost: O(N log N) per refit.
  - Knowable at t from outcomes resolved before t.
- **Required data:** the ledger.
- **Pine v6 availability:** feasible: `array.sort_indices`, a stack in arrays, N ≤ 1,000 ≪ 100,000 [docs]. O(N log N) on refit bars.
- **Proxy limitations:** step functions overfit small samples. A 1,000-*probe* buffer spans only about 70 bars in a grid design, so its effective sample is tiny [E4 §5.4].
- **Useful when:** offline in MV, on pooled data with thousands of independent outcomes. Niculescu-Mizil & Caruana 2005 put the crossover with Platt at about 1,000 points (figure not re-verified, per study calib_ml B).
- **Fails when:** used on a chart ledger.
- **Validation experiment:** none further for on-chart use.
- **Existing evidence:** PAV was worse than raw on 13/13 clean sets (−1.63 … −2.95%) and gained only +0.28% on GC 1h, where gated Platt gained +5.59% [R8-G]. In E4, isotonic was worse than its prior in 48/48 comparisons (R10: point estimates; 3 CIs include 0) and never reached < 5 pp error in the grid design [E4 §5.4].
- **APEX recommendation:** **EXCLUDE** from production. **RESEARCH-ONLY** in MV for pooled offline calibration of shipped priors. Redundancy: binning (§3.11).
- **Sources:** [R8-G]; [E4] §5.4, §6.3; [study:calib_ml] §1.8; Niculescu-Mizil & Caruana 2005 (via study; not re-verified).

### 3.13 Platt / logistic recalibration: online Platt scaling by Online Newton Step, behind a prequential gate

- **Classification:** A; moderate. The theory is strong; the on-chart benefit is protective, not an edge, and it rests on one broken base (GC 1h) in exploratory reruns of the same probes [study:calib_ml; R8-G]. *(R10: downgraded from moderate-strong; P3 on fresh unadjusted vs back-adjusted data is the real test.)*
- **Definition:** a two-parameter map p' = σ(a + b·logit p), learned online. On logit p it contains the identity (a = 0, b = 1), so it can leave a calibrated backbone untouched [study:calib_ml B-fix; Kull et al. 2017's objection applies to Platt on raw scores].
- **Market mechanism:** none. It protects against a broken base: TradingView continuous futures are not back-adjusted by default (TradingView help centre, via [study:calib_ml], verified by study B by search), so roll-gap-corrupted surfaces are a realistic user situation.
- **Mathematical implementation** (Gupta & Ramdas 2023, ICML, verified by study calib_ml B):
  - Feature x = (1, z), z = logit p. State θ = (a, b), starting at (0, 1). A₀ = ρI with ρ = 100. γ = 0.1, so the step is 1/γ = 10.
  - At each resolution (cohort-delayed): r = σ(θᵀx) − y; g = r·x; A ← A + ggᵀ; θ ← θ − (1/γ)A⁻¹g. The closed-form 2×2 inverse uses det = a₁₁a₂₂ − a₁₂².
  - Display-safety box a ∈ [−1, 1], b ∈ [0.5, 1.5]. It was never active in the tested range (final a ∈ [−0.24, 0.27], b ∈ [0.83, 1.11]) [study:calib_ml B1].
  - **Gate (§3.16):** use p' only when ≥ 200 updates exist and C_OPS < C_raw − 1 nat. Otherwise show the raw backbone.
  - **Selected-target stage** (study calib_ml CAL-4 step 4):
    - an intercept δ_sel = logit((K_sel + 100·P̄)/(N_sel + 100)) − logit(P̄) on the active ledger;
    - applied only when N_sel/deff ≥ 30 and |K_sel − ΣP| exceeds the anytime boundary (§3.17).
  - **Knowable at:** p' at t uses θ from outcomes available before t. Realtime ticks only read θ.
- **Required data:** the candidate ledger (role 0).
- **Pine v6 availability:** feasible: `var array<float>` of 2 + 3 + 7 floats; O(1) per booking. About 60 lines on top of the ledger [study:calib_ml CAL-4].
- **Proxy limitations:** it corrects the intercept and slope only. It cannot fix distance-curvature errors (the 12-feature probit rescued +8.8% on GC 1h against OPS's +5.6% [study:calib_ml]).
- **Useful when:** always on, as protection. In practice its output equals the raw backbone on clean charts (the gate stays closed).
- **Fails when:**
  - the gate opens on a lucky stretch and then loses. Gate lock-in is possible: gated OE50 did this on GC 1h, −1.09% [R8-G];
  - the base is broken in a non-logistic way.
- **Validation experiment:** P3 (§8).
- **Existing evidence:**
  - Gated OPS on 13 clean sets: 0.00 … −0.04% log loss (12/13 exactly 0, i.e. the gate never opened); GC 1h +5.59% [R8-G].
  - Gated OPS 0.00 … −0.23% (mean −0.02%), +5.6% [study:calib_ml B1].
  - Ungated OPS −0.6 … −1.8% on clean sets [both].
  - The vol-time analytic plus online Platt reached slope 1.01 and ECE 0.024 (5m H = 30) [study:quant_pot §2.2].
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL; applied to any K3 probability that is displayed: PoT, race). Redundancy: replaces v2's ungated `f_raceAdj` (1367-1371). Do not stack it with OE50 or a family multiplier: one calibrator per outcome (§4).
- **Sources:** [study:calib_ml] §1.7, §1.9, B1, CAL-4, CAL-11; [study:quant_pot] §1.15, §2.2; [R8-G]; Gupta & Ramdas 2023 (verified by study B); Platt 1999 (via study).

### 3.14 Beta-Binomial shrinkage of displayed rates, and observed-minus-expected shifts (OE50)

- **Classification:** A; strong (Beta-Binomial for rates); mixed (OE50 as a probability corrector).
- **Definition:**
  - **Beta-Binomial:** a rate with k successes in n trials and prior Beta(m·p_prior, m(1 − p_prior)) has posterior mean (k + m·p_prior)/(n + m) and posterior variance θ̄(1 − θ̄)/(n + m + 1).
  - **OE50** [E4]: p'(d) = p(d) + (K_b − E_b)/(m + n_b), per distance bucket b (edges 0.75, 1.25, 1.75, 2.5, 3.5, 5 ATR), with m = 50. K_b counts hits; E_b sums forecasts.
- **Market mechanism:** none. Shrinkage trades a little bias for a large cut in variance; it is the empirical-Bayes cure for the winner's curse (`11` §3.13).
- **Mathematical implementation:**
  - **Overlap:** use k/deff and n/deff before updating (Kish).
  - **Family readouts** ("FVG hit 71% · exp 69%"): the posterior lift (k_g/deff + α·gl)/(e_g/deff + α), α = 60 (prior sd ≈ 13%), applied only through the anytime gate (study calib_ml CAL-1). It replaces v2's `f_calMult` α = 2 with its n ≥ 10 cliff (1376-1382).
  - **OE50:** cohort-delayed updates; at most one probe per bucket per bar.
  - **Knowable at:** posteriors update at resolution; readers use the last confirmed state.
- **Required data:** the ledger.
- **Pine v6 availability:** feasible, O(1).
- **Proxy limitations:** shrinkage toward a miscalibrated parent inherits its bias. A bucket-constant shift ignores distance inside a bucket.
- **Useful when:**
  - Beta-Binomial: any rate shown with n below a few hundred.
  - OE50: only when the backbone or prior is known to be from another asset class and no validated surface exists (E4: XP_OE50 vs XP −0.93% / −1.39% on BTC with a CME prior).
- **Fails when:** OE50 is applied to a calibrated backbone (costs 0.3-1.3% on CME [E4]; −0.02 … −0.59% [R8-G]), or to a roll-gapped base (−1.00% on GC 1h [R8-G]).
- **Validation experiment:** P4 (§8): gated OE50 vs gated OPS on a cross-asset prior.
- **Existing evidence:**
  - v2's `f_calMult` under the null sits ≥ 10% off 1 in 66% / 47% / 33% of families at n = 10 / 40 / 80; the EB version with α = 60 and deff has lower RMSE everywhere [study:calib_ml §2.2d].
  - E4 §5.4: OE50 was never worse than its prior by more than 0.85%.
  - [R8-G]: OE50 failed to rescue GC 1h.
- **APEX recommendation:**
  - Beta-Binomial with deff for every displayed rate: **INCLUDE-CORE** (M8 CAL).
  - OE50: **INCLUDE-OPTIONAL** (off by default; switched on only for asset classes without a validated surface, behind the same gate as OPS).
  - Family multipliers in the score: **EXCLUDE** (E3 §D.2: level-type factors must be neutral). Measured family readouts remain.
  - Redundancy: OE50 and OPS both correct the level; never run both on one outcome.
- **Sources:** [study:calib_ml] §1.11-1.14, §2.2d, CAL-1; [E4] §5.4, §6.3; [E3] §D.2; [R8-G]; `11` §3.13.

### 3.15 Beta calibration and temperature scaling

- **Classification:** A (method); weak (no measured gain here).
- **Definition:**
  - Beta calibration: p' = σ(a·ln p − b·ln(1 − p) + c) (Kull, Silva Filho & Flach 2017).
  - Temperature scaling: p' = σ(z/T) (Guo et al. 2017), i.e. Platt with a = 0.
- **Market mechanism:** none.
- **Mathematical implementation:** 3 parameters and 1 parameter respectively, learned like §3.13. Knowable at t.
- **Required data:** the ledger.
- **Pine v6 availability:** feasible.
- **Proxy limitations:** none beyond Platt's.
- **Useful when:** never needed here. Platt-on-logit already contains the identity.
- **Fails when:** the extra parameter adds variance at ledger sizes.
- **Validation experiment:** none.
- **Existing evidence:** "add nothing over Platt-on-logit at ledger scale" [study:calib_ml §1.10].
- **APEX recommendation:** **EXCLUDE**. Redundancy: subsumed by §3.13.
- **Sources:** [study:calib_ml] §1.7, §1.10; Kull et al. 2017, Guo et al. 2017 (via study; unverified here).

### 3.16 Prequential gating and safe aggregation (gates, exponential-weights mixtures, ensembles)

- **Classification:** A; strong (theory); moderate (evidence here).
- **Definition:** rules that decide whether a learned model replaces the baseline, using only outcomes already resolved, scored with the forecasts that were frozen when each record opened (prequential evaluation, Dawid 1984, via study).
- **Market mechanism:** none. Variance dominates drift at chart sample sizes, so most learners lose on clean data and should stay switched off unless they prove themselves.
- **Mathematical implementation:**
  - **Hard gate** ("follow the leader" on two experts): use model M at t only if n_upd ≥ 200 and C_M(t) < C_ref(t) − 1 nat, where C is the cumulative log loss over role-0 probes resolved before t.
  - **Soft mixture** (exponential weights with fixed share): w_e ∝ w_e·exp(−η·ℓ_e), η = 0.25, then w ← 0.995·w + 0.005/N. The log-loss regret is ≤ (ln N)/η against the best expert (Cesa-Bianchi & Lugosi 2006; Herbster & Warmuth 1998, via study).
  - **Ensembles** (APEX ∞ §17.3): combine only models with independent information. Several scores built on RSI, EMA and structure are one family, entered once (spec §8 redundancy rule). A Bayesian model average over correlated members over-counts evidence.
  - **Knowable at:** gate states change only at resolution bars, in the confirmed-bar block.
- **Required data:** the frozen forecasts of each expert on each probe.
- **Pine v6 availability:** feasible (a few floats per expert).
- **Proxy limitations:** a 1-nat margin can still open on a lucky stretch.
- **Useful when:** any learned component (OPS, OE50, probit lifts, the forward-variance clock as PoT, TIME-4).
- **Fails when:** the gate opens early and the learner then degrades (lock-in). Mitigation: evaluate C_M − C_ref continuously, which closes the gate again, and require the CS on the paired LL difference to exclude 0 before the first opening (P3).
- **Validation experiment:** P3 (§8).
- **Existing evidence:**
  - gated probit 0.00 … −0.26% clean, +8.8% GC 1h; mixture base + probit −0.32 … +0.01% clean, +10.5% GC 1h [study:calib_ml];
  - gated OPS 0.00 … −0.04% clean, +5.59% GC 1h; gated OE50 −1.09% on GC 1h, the lock-in case [R8-G].
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL; every learned component). Redundancy: one gate per outcome per learner; no stacked learners.
- **Sources:** [study:calib_ml] §1.23, §1.27, §2.2; [R8-G]; APEX ∞ §17.3.

### 3.17 Overlap, design effect and anytime-valid inference: drift-adjusted and mirror residuals, three-way verdicts

- **Classification:** A; strong.
- **Definition:** the inference layer behind every interval and verdict APEX shows:
  - (a) the design effect of overlapping outcomes;
  - (b) confidence sequences that stay valid however often the user looks;
  - (c) residuals that remove baseline miscalibration (the mirror) or drift (the direction baseline);
  - (d) a three-way verdict that never says "no edge" when the test simply lacks power.
- **Market mechanism:** none. Overlapping H-bar outcomes share one price path, and re-checking a fixed-α test after every booking eventually produces a false positive.
- **Mathematical implementation** (derivations in `11` §3.19-3.20):
  - **Block variance:** blocks keyed by the record's **open** bar, width W = max(2H, min(max(4H, bars per day), calcBars/25)). Centred: V = G/(G − 1)·Σ_g(E_g − N_g·ē)², where E_g is a block's residual sum. Require G ≥ 20 closed blocks before any verdict [study:skeptic SKEP-3; study:calib_ml CAL-2].
  - deff = V/V_ind with V_ind = Σp(1 − p). The Wilson interval applies to (k/deff, n/deff) (v2 `f_wilson`, 492-503).
  - **Normal-mixture confidence sequence** (Howard et al. 2021 eq. 14, verified by study B): u(v) = √((v + ρ)·ln((v + ρ)/(ρα²))), with ρ = 10 and α = 0.05 two-sided. With an estimated cluster variance the guarantee is asymptotic (Waudby-Smith et al. 2021; dependent data: Ge & Liu 2026, via study).
  - **Touch edge (O1/O5):** S = Σ(y − p₀). Mirror-paired: D = (y − p₀) − (y_m − p₀,m), S_D = ΣD, V_D = its block variance.
  - **Direction (O4, doc 12 §3.17):** residual y − b_t with the drift baseline b_t. The direction mirror is degenerate: the opposite scenario's outcome is y_m = 1 − y with baseline 1 − b_t, so D = (y − b) − ((1 − y) − (1 − b)) = 2(y − b). The drift-adjusted residual *is* the mirror control for direction.
  - **Three-way verdict** (Darmanin 2026, via study skeptic) with materiality δ = 2 pp:
    - G < 20 or n_eff < 30 → "CALIBRATING" (with the reason);
    - S/n − u(V)/n > 0 → "✓ BEATS (baseline named)";
    - S/n + u(V)/n < 0 → "✕ WORSE";
    - S/n + u(V)/n < δ → "✕ NO MATERIAL EDGE (< δ)";
    - otherwise "~ INCONCLUSIVE (MDE x pp)".
    - Never "NO EDGE".
  - **MDE** (80% power, anytime) ≈ (u(V) + 0.84·√V)/n, printed with every INCONCLUSIVE.
  - **Rigorous variant:** the self-normalised mirror, V_sn = ΣD_g², is non-asymptotic under the sharp null of a symmetric D [study:skeptic §1.30].
  - **Knowable at:** after each closed block.
- **Required data:** the ledgers.
- **Pine v6 availability:** feasible. `f_csBound` is a one-liner; block arrays need O(G ≤ 200) work on the last bar [study:skeptic SKEP-2 sketch].
- **Proxy limitations:** side-asymmetric miscalibration (skew, crash asymmetry) is not cancelled by the mirror. With few blocks (long H) the cluster variance is biased down (Cameron, Gelbach & Miller 2008, via study).
- **Useful when:** every displayed rate and every verdict.
- **Fails when:** H is long relative to the loaded history (few blocks); the gate then says "H too long for the window".
- **Validation experiment:** P6 (§8), the placebo test.
- **Existing evidence:**
  - on 288 real null paths, false "✓" at some point: z ≥ 2 re-checked 13.5%; one-sample CS 4.5% (23% on busy-hour 5m paths); mirror CS 0.7%; self-normalised mirror 0.3%. Power on an informed picker rose from 19% / 44% to 23% / 71% (1h / 5m) with the mirror [study:skeptic §0.5];
  - simulated peeking: 10% / 15% / 20% false "✓ EDGE" within 100 / 300 / 1,000 trials vs ≤ 1.4% with the CS [study:calib_ml §2.2e];
  - deff on every-bar random levels: ES 5m H = 30, 4.2 (iid SE 0.38 pp vs 0.79 pp) [doc 11 §3.19, R5 measurement];
  - per-chart anytime MDE: 5.5-9.5 pp per 5,000 bars [study:skeptic §0.7].
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL). Redundancy: the same `f_csBound` and block machinery serve the edge verdict, the label gate (§3.18), the selected-target stage (§3.13), the scenario record and the Expected Path tilt (doc 12 §3.11).
- **Sources:** [study:skeptic] §0.5-0.8, §1.30, SKEP-2/3; [study:calib_ml] §1.28-1.30, §2.2e, CAL-2; `11` §3.19-3.20; Howard et al. 2021 (verified by study B).

### 3.18 The probability-label gate and the typed display (minimum sample rules)

- **Classification:** A; moderate. The clauses rest on strong literature; the combined operating characteristics come from one exploratory test.
- **Definition:** the rule that decides when a K3 model estimate may be displayed as a K4 calibrated probability. It is scoped to **one outcome definition (O-ID), one horizon H, one chart (symbol and timeframe) and one probability source** (the number actually displayed: raw backbone or gated-OPS output).
- **Market mechanism:** none. The gate operationalises spec §15: "Only use a true probability label if there is an appropriate defined outcome dataset and validated probability model."
- **Mathematical implementation.** On the candidate ledger (§3.5), over role-0 probes resolved by the last confirmed bar:
  - **(a) Sample.** k/deff ≥ 100 effective events **and** (n − k)/deff ≥ 100 effective non-events (Collins et al. 2016); G ≥ 20 closed blocks; resolved span ≥ 1,000 bars (the ECE noise floor is defined in bars, not outcomes [E4 §5.4]).
  - **(b) Frozen and graded.** The displayed number is the same function that is graded: the bar-close value, uncapped.
  - **(c) Calibration in the large.** The anytime confidence sequence lies inside ±δ: |S|/n + u(V)/n ≤ δ, with S = Σ(y − p), V the centred block variance, δ = 5 pp. This is an equivalence statement, "proven calibrated in the large to within 5 pp", not "not proven miscalibrated".
  - **(d) Weak calibration.** The MLE calibration slope b̂ ∈ [0.8, 1.25] (§3.9).
  - **(e) No proven state bias** (untested clause, P10). For the current volatility tercile g, not (|CITL_g| − u(V_g)/n_g > δ). Equivalently, the current state's sequence does not lie entirely outside ±5 pp.
  - **(f) Selected-target consistency.** On the active ledger, once N_sel/deff ≥ 30, the selected targets' CITL is not proven outside ±δ.
  - **Hysteresis.** K4 switches on when (a)-(f) hold. It switches off when (c) fails at δ_off = 6 pp, when b̂ ∉ [0.75, 1.33], or when (a) fails (for example after a reload with fewer bars). Hysteresis was **not tested** in [R8-G].
  - **Display by state:**

    | Condition | Display (Clean label) | Tooltip |
    |---|---|---|
    | K4 (gate passes) | "PoT: 62%" (the reference look) | "Calibrated on this chart: O1 touch within 60 bars; n_eff events 412 / non-events 538; calibration within ±5 pp (anytime 95%); slope 0.97." |
    | K3, validated asset class (§3.1) | "PoT ≈62%*" (dimmed; X1B-1 cue) | "Model estimate: random-level touch rate at this distance on this chart; verified on research data for this market (±8 pp); not yet verified on this chart: events 64/100, span 640/1,000 bars." |
    | K3, unvalidated asset class | "Draw 74" (K1) | "Model touch estimate ≈62% (unverified for this market)." |
    | Surface not warm (fewer than max(150, 20H) windows) | "Draw 74" | "Analytic estimate ≈62% (no history yet)." |

  - **Rules for the other number types:**

    | Number | Minimum before display |
    |---|---|
    | R rate with an interval (family rows, track record, coverage) | n_eff ≥ 30; verdict words also need G ≥ 20 |
    | Calibration slope readout | events and non-events ≥ 100 effective |
    | Reliability bins | n_k/deff ≥ 30 per shown bin |
    | ECE readout | ≥ 2,000 resolved outcomes spanning ≥ 1,000 bars |
    | Cone "80% range" | n_eff ≥ 25 (doc 12 §3.12) |
    | Directional "probability" | never (§3.21) |

  - **Interval next to a K4 number:** "±5", the gate's certified in-the-large tolerance. *(R10: "guaranteed" was softened. The certificate is asymptotic, because the CS uses an estimated block variance (Proxy limitations). It covers the average over all probes, not the displayed level's own bucket, and it holds on this chart's past, not its future.)* A per-level interval is not shown, because a ±1.96·√(deff·p(1 − p)/n_b) interval per bucket needs about 150-400 resolved outcomes per bucket to reach ±10 pp [E4 §5.4].
  - **Knowable at:** the gate is re-evaluated on confirmed bars (every bar for (a)-(c) and (e)-(f); every 50 bars for the IRLS slope). Realtime ticks read the last confirmed gate state.
- **Required data:** the candidate ledger; the active ledger; the volatility tercile; the asset-class registry.
- **Pine v6 availability:** feasible. O(1) per bar for (a), (c), (e) and (f) from `var` sums; the strided IRLS for (d) (§3.9); `f_csBound` from §3.17.
- **Proxy limitations:**
  - the gate certifies in-the-large and slope calibration, not calibration at every level ("moderate" calibration);
  - the probes come from one chart's history, which may not represent the future regime (BTC eras [E4]);
  - CS validity is asymptotic with an estimated variance;
  - *(R10 addition)* the gate is evaluated on role-0 probes (all candidates), while the displayed number belongs to the *selected* target. Clause (f) only requires the selected targets' CITL to be "not proven outside ±δ", a non-rejection with little power at N_sel/deff ≈ 30. A selection-correlated miscalibration can therefore pass. P1 should report clause (f)'s power;
  - *(R10 addition)* the slope clause (d) is a point estimate re-checked at every evaluation, not an anytime-valid interval. The two false labels in [R8-G] came through it (Q2).
- **Useful when:** always. It decides the type of every PoT and race probability.
- **Fails when:**
  - histories are short. On 5,000-bar 5-minute charts a calibrated backbone earned K4 on only 43% of the last 1,000 bars [R8-G]. The honest state is then K3, which the label shows;
  - the backbone is slightly but genuinely miscalibrated (|CITL| ≈ 2 pp). Then the gate needs more data; that is intended.
- **Validation experiment:** P1 (§8), the confirmatory replication on fresh data.
- **Existing evidence:** [R8-G] Part 1 (reproduced exactly by R10, §0.3):
  - GC5 false label on 0.3% of checks and on 2.0% of 102 materially miscalibrated stream-variants. *(R10: 1.0% (69 of 7,031) of the checks at which the gate's sample clauses held. The per-check rate is diluted by early checks where no gate can fire, so compare gates on the "ever" rate.)*
  - the E3-style rule "n ≥ 200 and ECE ≤ 5 pp": 7.8% and 36.3%; the fixed-time variant: 0.9% and 8.8%;
  - availability for the calibrated backbone in the last 1,000 bars: GC5 58.8%, fixed-time 99.4%, E3-style 100%;
  - on 1-hour streams GC5 reached 100% of the last 1,000 bars (median first label at 2,500 bars).

  Supporting evidence: Collins et al. 2016 (≥ 100 events, verified by study B); [E4] §5.4 (bar-based floors).
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL gate; M4/M7 display). Redundancy: supersedes the ad-hoc gates proposed elsewhere: E3 §D.5 ("~200 targets and rolling ECE ≤ 0.05"), doc 03 F21(b) ("n ≥ 200 probes, slope in [0.8, 1.2], BSS > 0") and E4 §6.4. On BSS > 0 vs p₀: skill over the baseline is an *edge* claim (§3.17), not a requirement for calibration. The backbone *is* p₀, so its BSS is 0 by construction.
- **Sources:** [R8-G]; [E4] §5.4, §6.4; [E3] §D.5; [study:calib_ml] §1.7b; [study:x1_behavioral] X1B-1; spec §4.7, §15; APEX ∞ §17.1.

### 3.19 Survivorship-free readouts: time-to-touch, heat, the race triple and the rolling excess

- **Classification:** E/A; strong.
- **Definition:** honest replacements for four v2 readouts that are biased by construction [study:skeptic §0.4]:
  - ETA|hit (the median bars-to-hit of hits only);
  - heat (the p80 adverse excursion of hits only);
  - EV (built from P(target first | decided));
  - L50 (a raw rolling hit rate that moves with distance).
- **Market mechanism:** conditioning on success selects the fast and clean cases, and under a martingale no target/stop choice has non-zero expectancy (optional stopping).
- **Mathematical implementation:**
  - **Time to touch** per distance bucket (0-1, 1-2, 2-3, 3+ ATR):
    - a histogram of min(T, H + 1) over **all** records followed for H bars, so KM = ECDF (no censoring);
    - display the unconditional median, or "> H" when P(T ≤ H) < 0.5, together with P(T ≤ H);
    - below 20 records in a bucket, use the Brownian fallback T₅₀ = (d/(0.6745·σ))², labelled "model";
    - the conditional q-quantile given a touch within H is the first τ with √V(τ) ≥ d/Φ⁻¹(1 − q·F(H)/2) [study:quant_pot §1.5]. Tooltip only.
  - **Heat:** the p80 of the adverse excursion over all records (last 300), via `array.percentile_linear_interpolation(80)` [docs].
  - **Race triple:** T = f_raceH(d, risk, σ, 0, H), S = f_raceH(risk, d, σ, 0, H), N = 1 − T − S. The ledger's observed triple sits beside it. No EV is shown, because the driftless expectancy is 0. The measured average R (O7, SKEP-4) replaces EV as an R record.
  - **Rolling excess:** L50 → Σ(y − p₀)/50 over the last 50 records.
  - **Hit rows:** "hit / exp".
  - **Knowable at:** after resolution; displayed from the last confirmed state.
- **Required data:** the active ledger (all records).
- **Pine v6 availability:** feasible: `var array<int>` of 4 × (H + 2) counts and a 300-element buffer. About 45 lines [study:skeptic SKEP-1].
- **Proxy limitations:** buckets are coarse. The Brownian fallback assumes σ = ATR/κ.
- **Useful when:** always. These are the numbers traders act on.
- **Fails when:** the old conditional versions are shown without "|hit". They read 2-3× too optimistic.
- **Validation experiment:** P7 (§8).
- **Existing evidence:**
  - ETA|hit shows 9 bars at 2 ATR where the true median time to touch is 19-25 bars (Brownian 8.7 vs 22.4), and 12-13 bars at 3 ATR where the truth is "> 30" (Brownian 13.4 vs 50); *(R10 recomputed the Brownian values with σ = ATR/1.6 and H = 30: conditional medians 8.8 and 13.4 bars, unconditional 22.5 and 50.6 bars.)*
  - heat|hit 1.6-2.3 ATR vs 3.2-5.1 ATR over all trials;
  - EV −0.62R (target 2R, σ√H = 1R) to −0.97R (3R) where the truth is 0 [study:skeptic §0.4, Monte Carlo and 7 datasets].
- **APEX recommendation:** **INCLUDE-CORE** (M8 CAL; the Terminal/Detailed HUD). Redundancy: the race triple uses the same `f_raceH` as §3.20.
- **Sources:** [study:skeptic] §0.4, SKEP-1, SKEP-4; [study:quant_pot] §1.5; DOL v2 2107-2126, 2240, 2246, 2359-2363, 2395-2396, 2404-2408.

### 3.20 The race probability (target before invalidation) as a K3/K4 number

- **Classification:** E/A. Strong for the conditional race (O2a); moderate for the unconditional triple (O2b).
- **Definition:** P(target first | decided within H) (O2a), and the unconditional triple (T, S, N) (O2b), for the active target at distance a and the structural invalidation at distance b (doc 12 §3.14).
- **Market mechanism:** first-passage geometry of a near-martingale. Conditioning on "decided within H" favours the nearer barrier, by an amount set by the forward variance [study:quant_pot §1.3].
- **Mathematical implementation:**
  - K3: P_W/(P_W + P_L) from `f_raceH` with μ = 0 and σ_eff = √(V_H/H) (doc 12 §3.15).
  - Its ledger: v2's `raceSt` (1079), extended with the uncapped forecast frozen at open.
  - The gate (§3.18) applies to O2a on decided races, with the same clauses.
  - O2b needs its own calibration before K4, because Brownian motion over-predicts P(decided ≤ H) by 3-7 pp (mean 0.84-0.87 vs 0.80 observed; 4/4 ATR: 0.529 observed vs 0.548-0.658) [study:quant_pot §1.3].
  - Calibration of either is by gated OPS (§3.13), replacing v2's ungated `f_raceAdj` (1367-1371).
  - **Knowable at:** t; outcomes at the first barrier or t + H.
- **Required data:** target, invalidation, σ_eff (or the trailing σ), the race ledger.
- **Pine v6 availability:** feasible; `f_raceH` exists (series truncated at e^{−40}, ≤ 400 terms).
- **Proxy limitations:** same-bar double touches (≤ 0.3 pp WIN% bias); the invalidation definition (doc 12 §3.14).
- **Useful when:** next to the target, as "target before invalidation ≈ x%" (K3) or "x%" (K4).
- **Fails when:** a drift is added (slope 0.69), or when the unconditional triple is shown as K4 without calibration.
- **Validation experiment:** P5 (§8).
- **Existing evidence:** 598,178 races, 479,485 decided within H = 30, 6 CME 5m futures. Slopes: b/(a+b) 1.20; σ₅₀ driftless 0.89; engine drift 0.69; σ_eff driftless **1.00** (best log loss; +4.29% over the engine, CI +3.38 … +5.11%) [study:quant_pot §2.3a].
- **APEX recommendation:** **INCLUDE-CORE** (M4/M7; typed by §3.1/§3.18). Redundancy: one race computation shared by the HUD, the triple (§3.19) and doc 12 §3.15.
- **Sources:** [study:quant_pot] §1.2-1.3, §2.3, QPOT-02; [study:calib_ml] CAL-11; DOL v2 447-482, 1343-1371.

### 3.21 Direction-after-H "probability"

- **Classification:** C; strong (no skill to calibrate).
- **Definition:** a probability that the scenario side is right at H (O4).
- **Market mechanism:** direction at chart horizons is close to a random walk [E1; study:quant_regime].
- **Mathematical implementation:** a calibrated O4 probability would be ≈ b_t (the drift baseline) everywhere, which is uninformative. What is honest is the R record (doc 12 §3.17): the share of resolved non-overlapping scenarios on the scenario side, the drift baseline beside it, and a Wilson interval on n_eff. The internal tilt π̃ of the Expected Path (doc 12 §3.11) is gated by the drift-adjusted CS of §3.17 and is never displayed as a probability. Knowable at t + H.
- **Required data:** the scenario ledger.
- **Pine v6 availability:** feasible.
- **Proxy limitations:** n.a.
- **Useful when:** never as a probability.
- **Fails when:** shown as "direction 64%", which spec §14/§15 and E1 §11.8 forbid.
- **Validation experiment:** doc 12 F4.
- **Existing evidence:** 0 of 99 pre-registered path tests beat the random walk. Directional accuracy at H = 60 was 0.41-0.55 against always-up 0.502 / 0.537 / 0.529 (CME 5m / CME 1h / BTC). No method beat always-up with a CI excluding 0, and 28 of the 99 holdout cells were significantly *worse* than always-up [E1 §4-5]. *(R10: the first version said 0.48-0.55; CME 1h ranged down to 0.411.)*
- **APEX recommendation:** **EXCLUDE** as a K3/K4 number; the R record only (doc 12 §3.17). Redundancy: none.
- **Sources:** [E1] §5, §11.8; doc 12 §3.11, §3.17.

### 3.22 Uncertainty taxonomy and how each kind is displayed

- **Classification:** E (definitions); n/a (display rule).
- **Definition** (APEX ∞ §17.2):
  - **Aleatoric:** outcome randomness given a perfect model: p itself; the cone width.
  - **Epistemic / parameter:** the uncertainty of the estimate from finite n: the interval, n_eff.
  - **Model:** which model is right: raw vs calibrated, the gate state.
  - **Regime:** the state may have shifted: tercile changes, state CITL.
  - **Data:** integrity: roll gaps, missing sessions, plan-limited history.
- **Market mechanism:** all five are present in market data. Volatility clustering makes aleatoric spread state-dependent; short histories make epistemic error large; roll gaps corrupt data.
- **Mathematical implementation (display mapping):**
  - aleatoric: the probability value, and the cone (doc 12 §3.12);
  - epistemic: "±" and "n_eff" in tooltips; the K3/K4 type;
  - model: "self-calibrated" or "raw" in the tooltip, from the OPS gate;
  - regime: "uncertainty re-estimated" after a tercile change (doc 12 §3.14), plus the state audit flag;
  - data: "⚠ DATA GAPS: use back-adjusted continuous data" when more than 1% of bars move more than 4 ATR close-to-close (clean CME 0.3-0.5%, roll-gapped GC 2.2%) [study:skeptic SKEP-2].
  - Knowable at t.
- **Required data:** as above; M0 integrity flags.
- **Pine v6 availability:** feasible.
- **Proxy limitations:** the integrity rule is a heuristic threshold.
- **Useful when:** always (tooltips; Detailed view).
- **Fails when:** uncertainty is collapsed into one "confidence %", which APEX ∞ §17.2 forbids.
- **Validation experiment:** the R10 UX audit (spec §21).
- **Existing evidence:** uncertainty displays improve decisions (Fernandes et al. 2018; Joslyn & LeClerc 2012; verified by study ux_design B, cited via doc 12 §3.20).
- **APEX recommendation:** **INCLUDE-CORE** (display rule for M4/M6/M7/M8). Redundancy: the FQS (doc 12 §3.19) summarises epistemic, data and regime uncertainty for the forecast.
- **Sources:** APEX ∞ §17.2; [study:skeptic] SKEP-2; doc 12 §3.12, §3.19, §3.20.

### 3.23 Bayesian online probit / offset-logistic feature lifts (learning "which ICT features matter here")

- **Classification:** A (method); C (benefit); weak.
- **Definition:** an offset model P = Φ(Φ⁻¹(p₀) + μᵀx) whose Gaussian weight posteriors update online (adPredictor, Graepel et al. 2010, via study). Every coefficient is a lift beyond distance.
- **Market mechanism:** the practitioner claim is that pool features (EQ, external, FVG, confluence, freshness) change reach beyond distance. Measured lifts are mostly null after multiplicity.
- **Mathematical implementation:**
  - the update equations follow study calib_ml §1.17;
  - prior N(0, 0.15²) on 12 standardised features; temper updates with ω = 1/deff;
  - measure only: never applied to the displayed PoT unless the mixture of §3.16 proves it on the chart;
  - Φ⁻¹ via the Acklam rational approximation (|rel err| < 1.2e-9 [study:calib_ml]);
  - knowable at resolution.
- **Required data:** the candidate ledger with feature vectors.
- **Pine v6 availability:** feasible (`matrix.*` or arrays). Heavier: 12 features per probe.
- **Proxy limitations:** the features are OHLCV proxies of ICT concepts.
- **Useful when:** as a Debug readout, "which pillars carry information on this chart", with Holm-controlled verdicts.
- **Fails when:** applied to the score or the PoT without the gate.
- **Validation experiment:** MV only (CAL-7/CAL-9 readouts); no promotion without a fresh-data log-loss win.
- **Existing evidence:**
  - pooled lifts: only EQ on 1h survives Holm (+0.291 logit, t +3.6, Holm p 0.007); age is sign-unstable [study:calib_ml §2.2b];
  - a cross-market prior fitted leave-one-dataset-out *hurt* held-out log loss by −1.17% (12 of 13 sets worse);
  - E3 H6: no ranking factor passes on both timeframes.
- **APEX recommendation:** **RESEARCH-ONLY** (MV and Debug readout). Unregularised online SGD and naive-Bayes multiplicative lifts: **EXCLUDE** (−3.6 … −5.5% and −0.6 … −2.1% log loss [study:calib_ml]). Redundancy: overlaps with doc 03's gated modifiers. Count each feature once.
- **Sources:** [study:calib_ml] §1.16-1.19, §2.2b, CAL-9; [E3] B.6.

### 3.24 Live (intrabar) probability readouts

- **Classification:** E (measurement); strong.
- **Definition:** the PoT recomputed on every realtime tick from the live close (v2: "deliberately live", README; 2063-2068).
- **Market mechanism:** none. Price moves within the bar move the distance and therefore the PoT.
- **Mathematical implementation:**
  - Grading uses only the bar-close value frozen on the record.
  - The live value is labelled "live", and in "Live + anchor" mode it is shown with the last bar-close value whenever they differ by ≥ 5 pp (X1B-2).
  - Alerts carry the bar-close value only.
  - The typical intrabar swing (the median of |PoT(dist at high) − PoT(dist at low)| over the last 300 confirmed bars) goes in the tooltip.
  - Knowable: live, not confirmed.
- **Required data:** OHLC; the backbone.
- **Pine v6 availability:** feasible; two extra O(1) backbone calls per confirmed bar.
- **Proxy limitations:** n.a.
- **Useful when:** traders watching a target approach.
- **Fails when:** a live value enters a ledger, an alert, or a K4 claim.
- **Validation experiment:** the PineTS realtime emulation in the repaint audit (spec §19.1); Bar Replay is NOT RUN offline.
- **Existing evidence:** NQ 1-minute paths inside 1-hour bars (16,481 bars): median intrabar range of the live PoT 10.9 pp, p90 26.4 pp; it crosses 70% inside 27.3% of bars. 15-minute bars: 10.2 pp, 25.0 pp, 22.4% [study:x1_behavioral T5].
- **APEX recommendation:** **INCLUDE-CORE** as a rule (M4 display; M8 grading). Redundancy: none.
- **Sources:** [study:x1_behavioral] T5, X1B-2; spec §19.1; `11` §3.18.

### 3.25 DOL Engine v2's PoT, ledger and EDGE under these rules (preserve / rework / drop)

- **Classification:** E (migration specification); evidence per row.
- **Definition:** what APEX keeps, changes or removes from DOL v2's probability machinery.
- **Market mechanism:** n.a.
- **Mathematical implementation (the map):**

  | v2 element (lines) | Verdict | APEX form | Evidence |
  |---|---|---|---|
  | Empirical excursion surface `sUp/sDn`, `f_bump`, `f_surv`, `f_empPoT` (1058-1062, 1265-1300, 1527-1532) | **PRESERVE** | The backbone (§3.4); add state rows or the blended unit; an overflow guard | Slope 0.99, ECE 0.004 [study:quant_pot] |
  | `f_potBase` (1314-1322) | **PRESERVE** | p₀ for every residual (§3.3) | Slope 0.93-1.04 [study:calib_ml] |
  | `f_potModel` with `potMu·side` (1303-1311, 2067) | **REWORK** | Drift 0; uncapped internally; the cap is display-only | +3.66% LL without drift [study:quant_pot] |
  | `f_pot` analytic (434-444) | **PRESERVE** as the prior only | m = 30 prior inside the backbone; the cap moves out | Analytic with drift: slope 0.66 |
  | `f_race`, `f_raceH` (447-482) | **PRESERVE** | Driftless, σ_eff (§3.20) | Slope 1.00 [study:quant_pot] |
  | `f_invalidation` (1343-1364) drift `m = potMu·side` | **REWORK** | μ = 0; level from the structure engine (doc 12 §3.14) | Slope 0.69 with drift |
  | `f_raceAdj` (1367-1371) | **REWORK** | Gated OPS on the race ledger (§3.13) | Ungated recalibration −0.36 … +0.28% [study:calib_ml] |
  | `f_calMult` (1376-1382) | **DROP** from the score | Neutral multiplier; a measured family readout with Beta-Binomial (α = 60, deff) and a CS gate (§3.14) | Null noise 66% / 47% / 33% off by ≥ 10% [study:calib_ml]; E3 §D.2 |
  | `Trial`, `f_openTrial`, `f_step`, `f_book` (375-395, 1426-1500) | **PRESERVE** | Add frozen p_show (uncapped), the role field (DOL/mirror) and the tercile; becomes role 1 of the candidate ledger (§3.5) | Leak-free [study:calib_ml §3.1] |
  | `cluSt` blocks (1077, 1463-1469) | **REWORK** | Open-keyed, centred, wide blocks with a G guard (§3.17) | z sd 0.76 under seasonality; G ≈ 5 at H = 450 |
  | `f_wilson` with deff (492-503, 2384-2387) | **PRESERVE** | Fixed-time R-record intervals | Exact coverage OK [doc 11 §3.19] |
  | EDGE `zEdge ≥ 2` verdict (2389-2391) | **REPLACE** | The mirror-controlled anytime three-way verdict; "NO EDGE" removed; MDE printed (§3.17) | False "✓" 13.5% → 0.7% |
  | DOL HIT % row (2393) | **REWORK** | "hit / exp" with the Wilson-deff interval | Base rate needed |
  | L50 (2395-2396) | **REWORK** | Rolling excess Σ(y − p₀)/50 | Tracks distance, not skill |
  | ETA\|hit (2107-2126, HUD 2240) | **REPLACE** | Unconditional time-to-touch, "> H", P(T ≤ H) (§3.19) | 9 vs 19-25 bars |
  | heat p80 of hits (2404-2408) | **REWORK** | p80 over all records | 1.6-2.3 vs 3.2-5.1 ATR |
  | WIN≤H · EV (HUD 2246, panel 2359-2363) | **REPLACE** | The race triple (T/S/N) and the measured average R (O7); no EV | EV −0.62R where the truth is 0 |
  | Per-family rows (2410-2418) | **REWORK** | hit / exp / shrunk lift; exploratory (Holm) | Near families look better by distance alone |
  | Clean label "PoT: 70.1%" (2225-2226) | **REWORK** | Typed: K4 "PoT: x%", K3 "PoT ≈x%*", else "Draw n" (§3.18) | Spec §4.7, §15; X1B-1 |
  | Live PoT (2063-2068) | **PRESERVE** with an anchor | §3.24 | Swing 10.9 pp median |
  | `minPoT` filter (2068) | **REWORK** | Filter on the uncapped K3 value; it never changes the type | QPOT-09 |

  - **Knowable at:** as in each referenced section.
- **Required data:** n.a.
- **Pine v6 availability:** feasible. Every item reuses existing v2 structures plus the ledger additions (§3.5, §3.17, §3.19).
- **Proxy limitations:** the map assumes the post-overhaul engine keeps v2's structures. The bug-fix pass may move line numbers in the live file; these refer to the frozen copy.
- **Useful when:** Phase 5 implementation.
- **Fails when:** items are ported without their gates (for example a calibrator without the prequential gate).
- **Validation experiment:** P8 parity and the R10 audit.
- **Existing evidence:** as listed per row.
- **APEX recommendation:** **INCLUDE-CORE** as the migration specification (M4, M8; `DOL_V2_MIGRATION.md` input). Redundancy: none.
- **Sources:** DOL v2 frozen copy (lines as listed); [study:calib_ml] §3.1-3.2; [study:quant_pot] §3.1; [study:skeptic] §3.1; [study:x1_behavioral] §3.

---

## 4. Interactions and redundancy

**One distribution, many views.** The backbone surface (§3.4), the reach bands (`f_reachD`), the cone tail at H (doc 12 §3.12) and the target's percentile in the cone (doc 12 §3.15b) all describe the same distribution of H-bar excursions. Through the reflection identity, PoT(d) ≈ 2·(1 − F̂_H(d)). MV checks agreement within 5 pp over d ∈ [0.5, 4] ATR. The UI shows one number per concept.

**Calibration ≠ edge.**
- A **K4 label** says "this number matches outcome frequencies on this chart". It needs calibration (§3.18), not skill.
- An **edge verdict** says "the selected target beats a random level at the same distance (and its mirror)". It needs skill (§3.17).
- The backbone is calibrated with zero skill over itself by construction. Doc 03 F21's proposed "BSS > 0 vs S(d)" clause conflates the two and is superseded by §3.18.

**One calibrator per outcome.**
- For each O-ID and H at most one learned correction is active: gated OPS by default, or gated OE50 for unvalidated asset classes.
- v2's `f_raceAdj` and `f_calMult`, and any family multiplier, must not stack on top of it.
- Stacked corrections each fit the same residual and double-count it.

**Direction enters once.** M3's scenario side is used for the path colour and the scenario record (doc 12). It never enters a touch probability, the race, or the Draw Score as a "bias bonus". E3 H3: aligned vs counter coefficient −0.009 (1h, p = 0.90).

**Volatility enters once per role.**
- The backbone's state rows (or blended unit) handle level bias.
- The forward-variance clock supplies σ_eff for the race.
- The calibration audit splits by the same tercile.
- None of these is also a "regime bonus" in a score.

**Scores feed ranking, not probabilities.** The Draw Score (K1) selects the target; the PoT (K3/K4) comes from the backbone at that target's distance. The score never enters the probability (v2 already separates them, lines 2063-2068 [study:calib_ml §3.1]). A score-to-probability map, if ever built, is a new K3 model behind the gate.

**FQS vs gate.** The Forecast Quality Score (doc 12 §3.19) is a K1 summary of the cone's reliability. The gate is a binary rule for probability labels. The FQS may show the gate's state as one factor but must not average it with Draw or Setup scores.

**Consolidation table.**

| Overlapping items | Keep | Drop or merge |
|---|---|---|
| v2 EDGE z-test, one-sample CS, mirror CS | mirror CS three-way verdict | z ≥ 2; "NO EDGE" wording |
| `f_raceAdj`, OPS, OE50, `f_calMult`, isotonic, binning | gated OPS (one per outcome); OE50 optional for unvalidated classes | `f_raceAdj` ungated; `f_calMult` in the score; isotonic and binning on chart |
| ECE gate, fixed-time CI gate, BSS gate, anytime gate | anytime gate (§3.18) | E3 §D.5 / doc 03 F21(b) / E4 §6.4 thresholds as gates |
| ETA\|hit, unconditional ETA, Brownian ETA | unconditional ledger ETA with a Brownian fallback | ETA\|hit on the HUD |
| WIN≤H, EV, race triple, measured R | race triple + measured R | EV |
| Climatology, p₀, mirror | p₀ (primary), mirror (verdicts), climatology (secondary report) | — |

---

## 5. Data requirements and assumptions

**Required data.**
- **Core:** OHLC, bar timestamps and `syminfo.mintick`. No volume is needed for any probability in this document.
- **Ledgers:** confirmed-bar history of at least 1,000 bars of resolved outcomes for any K4 label. In practice:
  - in [R8-G], the first label came at 2,300-3,425 bars on the six 1-hour charts at H = 30 (median 2,500);
  - on 5-minute charts it came at 3,825-4,250 bars where it came at all; 7 of 18 streams were not labelled within 5,000 bars, so a longer history (an extrapolated 5,000-10,000+ bars, **unverified**) is needed there. *(R10: the first version gave "2,500-6,000" and "4,000-10,000+" bars without marking the upper ends as extrapolations.)*
  - more at H = 60-120, because probes per bar fall as 1/H.
- **Optional:** the asset-class validation registry (shipped by MV); the forward-variance clock (doc 12 §3.5) for σ_eff.

**Assumptions** (each is a failure mode in §6):
1. **Approximate stationarity of calibration** over the ledger window. BTC eras violate it (+2.2 … +3.5 pp level drift [E4]).
2. **Frozen forecasts**: every graded number is exactly the bar-close number that was shown or would have been shown.
3. **Overlap structure captured by blocks** of width W, keyed by open bar.
4. **Bars are regular slots**; H counts bars. Weekends and halts are inside the H window, and the surface learns them.
5. **Clean data** or flagged data. TradingView continuous futures are not back-adjusted by default (via [study:calib_ml], verified by study B by search).
6. **The loaded history is fixed**. After a reload with more bars, the ledgers rebuild from a different start because `last_bar_index` changes (the Pine reference says this "can cause indicator repainting", via [study:calib_ml §1.33]). Gated learners minimise the visible effect, because their outputs stay neutral until proven.

**Engineering notes.**
- All state updates run inside the confirmed-bar block. Realtime ticks only read.
- Pine has no `erf`. Φ comes from v2's `f_phi` (417); Φ⁻¹, if needed, from Acklam's approximation [docs; study:calib_ml].
- Memory, per outcome and H:
  - scorecards about 10 × 5 × 3 floats;
  - IRLS buffer 2 × 4,000 floats;
  - blocks ≤ 200 × 6 floats;
  - probes ≤ 256.
  - All are far below the 100,000-element collection limit [docs].

---

## 6. Limitations and failure modes

**Statistical.**
- **Availability vs honesty.** With δ = 5 pp, a calibrated backbone earned K4 on 1-hour charts within about 2,500 bars, but on only 11 of 18 5,000-bar 5-minute streams [R8-G]. Users on short histories see K3 labels. That is correct, but it is a UX cost the architect must accept or address with longer loads.
- **Under-confidence slips through more easily than over-confidence.** The only false K4 labels in [R8-G] were under-confident forecasts (slope 1.34-1.35) briefly estimated inside [0.8, 1.25]. A slope CI clause would close this at an availability cost (open question Q2).
- **State bias.** A pooled check can pass while one volatility state is off by 4-8 pp [E4]. Clause (e) addresses this but is untested (P10).
- **Few blocks at long H.** G ≈ (calcBars − warm-up)/W. At H = 120 and W = 240, 5,000 bars give about 20 blocks, the floor. Long horizons on short charts stay "CALIBRATING".
- **Multiple charts.** Flipping through 10 symbols at one fixed look gives a 21% chance of at least one false "✓ EDGE"; with peeking, 80% [study:skeptic §0.8]. The anytime CS controls peeking on one chart, not selection across charts. The tooltip should say "per chart".
- **Selection effects.** The optimizer's curse on the selected PoT is weak (top-1 excess with mixed signs, ±2-4 SE), but the drift channel was real in v2 [study:calib_ml §0.7]. Clause (f) guards it.

**Asset-class differences.**
- **CME index futures (NQ, ES, YM, RTY):** the main evidence. A validated class for K3 "≈x% model".
- **Energy and metals (CL, GC):**
  - the vol-time analytic as a stand-alone PoT loses on CL (−1.8%) and GC (−1.2%) [study:quant_pot], so the empirical backbone is the default;
  - GC 1h in the local data interleaves contract months (CITL −4.25 … −6.0 pp; deff 7.7), the archetypal broken base; gated OPS rescues +5.6%;
  - on TradingView, users should enable back-adjustment, which the ⚠ DATA GAPS cue suggests.
- **FX:** EURUSD 1h is in the evidence (slope within 0.93-1.04; the hand-score pick −6 pp vs baseline, about 2 SE [study:calib_ml]). Other pairs are unvalidated (K3 shown as "Draw"). Volume is tick volume, but no probability here uses volume.
- **Equities and ETFs:** no APEX data. Overnight gaps settle many touches at the open, and earnings jumps make the touch distribution heavy-tailed. The surface learns these if history covers them, but the class is unvalidated (shown as "Draw" until K4).
- **Crypto spot and perpetuals:**
  - BTC 1h is in E3/E4 but not in the calib_ml probe set;
  - era drift of +2.2 … +3.5 pp persists under every static model, and a cross-asset (CME) prior is 4.4-5.7 pp off [E4 §5.4];
  - on-chart learning (OE50) repaired it in E4, conflicting with [R8-G]'s GC 1h result (P4);
  - funding times (00/08/16 UTC) are volatility spikes [study:quant_pot], which the surface absorbs in its distribution, not as a feature.
- **S&P 500 daily (H = 10):** calibrated (slope 0.97) and earned K4 by 1,000 bars in [R8-G]. Daily charts have long histories, so the gate is reachable.

**Session and DST.**
- Horizons and blocks are in bars, so DST does not change them.
- Time-of-day keys (if the surface or audit uses them) must use the exchange time zone. A UTC key straddling the 8 Mar 2026 US DST change lost accuracy [study:quant_pot].
- Holidays and early closes are inside H windows and are learned. Their probabilities are averaged with normal days, which slightly mis-states PoT on holiday sessions (unverified magnitude).

**Platform.**
- Plan-dependent bar limits change n and therefore the type (exact limits **unverified**; doc 12 §6).
- Deep Backtesting statistics cannot be shown in-script; the strategy twin exports CSV [study:x1_tv_validation §0.6]. On-chart K4 labels are therefore always per loaded chart.
- Pine Screener cannot run the engine (5-request cap vs 6 in v2) [study:x1_tv_validation §0.7].

---

## 7. Recommendations for APEX (ranked)

| Rank | Recommendation | Decision | Module |
|---|---|---|---|
| 1 | Typed-label contract K1/K2/K3/K4/R for every displayed number; "probability" only for K4 | INCLUDE-CORE | M8 CAL (helper), all modules |
| 2 | Outcome registry O1-O7 with frozen open-bar forecasts, strict trade-through for liquidity, no early censoring | INCLUDE-CORE | M8 CAL |
| 3 | Driftless distance-matched backbone (v2 surface + analytic prior, m = 30), uncapped grading, state rows or the blended unit, as the K3 PoT | INCLUDE-CORE | M4 DOL |
| 4 | Candidate (shadow) ledger with roles (DOL, nearest, random, runner-up, mirror), cohort-delayed learning, open-keyed blocks | INCLUDE-CORE | M8 CAL |
| 5 | Probability-label gate: events and non-events ≥ 100 effective, G ≥ 20, span ≥ 1,000 bars, anytime CITL inside ±5 pp, slope in [0.8, 1.25], state and selection clauses, hysteresis | INCLUDE-CORE | M8 CAL → M4/M7 display |
| 6 | Mirror-controlled anytime-valid three-way edge verdict with materiality δ = 2 pp and the MDE printed; replaces z ≥ 2 | INCLUDE-CORE | M8 CAL |
| 7 | Gated online Platt (ONS) as the single calibrator per outcome (PoT, race); replaces `f_raceAdj` | INCLUDE-CORE | M8 CAL |
| 8 | Survivorship-free readouts: unconditional ETA ("> H"), heat over all records, race triple, rolling excess, "hit / exp" | INCLUDE-CORE | M8 CAL, HUD |
| 9 | Scorecards: Brier with the generalised Murphy decomposition, log loss, CITL, slope, per-state CITL; BSS vs p₀ and climatology | INCLUDE-CORE (Debug display optional) | M8 CAL, M6 FQ |
| 10 | Beta-Binomial with deff for every displayed rate; family readouts measured (α = 60, CS-gated), never in the score | INCLUDE-CORE | M8 CAL |
| 11 | Live PoT anchored to the bar-close value; bar-close only in ledgers and alerts | INCLUDE-CORE | M4 display |
| 12 | Driftless σ_eff race as K3; O2b triple needs its own calibration before K4 | INCLUDE-CORE | M4/M7 |
| 13 | Precision/recall/FPR/AUC vs rate-matched placebos for signal modes (R records, Debug and MV) | INCLUDE-CORE (MV) / OPTIONAL (Debug) | M5, MV |
| 14 | Reliability diagram and ECE under the display rule (≥ 2,000 outcomes, ≥ 1,000 bars) | INCLUDE-OPTIONAL | M8 Debug |
| 15 | OE50 shift for asset classes without a validated surface, behind the gate | INCLUDE-OPTIONAL | M8 CAL |
| 16 | Bayesian probit lifts as a "which features carry information here" readout | RESEARCH-ONLY | MV, Debug |
| 17 | Isotonic PAV for offline pooled calibration of shipped priors | RESEARCH-ONLY | MV |
| 18 | On-chart isotonic or binned recalibration; Beta/temperature scaling; unregularised SGD; naive-Bayes lifts; `f_calMult` in the score; z ≥ 2 EDGE; ETA\|hit; EV from decided races; direction "probabilities"; ECE as a gate | EXCLUDE | — |

---

## 8. Open questions and Phase 6 experiments (pre-registered)

**Confirmatory data rule.** P1-P7 and P9-P10 must use data not used by calib_ml, quant_pot, E3, E4 or R8-G:
- the NQ 1-minute 2022-2025 set from the data lab (`apex/validation/data/`), resampled to 5m/15m/1h;
- a back-adjusted and an unadjusted continuous series of the same contract (for P3);
- any FX, equity, ETF or crypto data obtained in Phase 6.

The CME Jan-Apr 2026, EURUSD and S&P sets may be used only as a secondary replication. Each test uses chronological streams of 10,000 bars, with day- or week-clustered bootstrap CIs.

| ID | Hypothesis (pre-registered) | Outcome | Sample | Horizon | Baseline | Metric | Test | Pass criterion |
|---|---|---|---|---|---|---|---|---|
| P1 | The §3.18 gate rarely labels miscalibrated forecasts and usually labels the calibrated backbone on long charts | Gate state per check (every 25 bars) | Fresh streams; variants as R8-G plus v2's drift PoT (`f_potModel` with `potMu`) | H = 30, 60 | E3-style gate; fixed-time gate | False-label share and ever-rate (miscalibrated); availability in the last 1,000 bars (backbone) | Wilson CIs over streams | False-label share ≤ 1% and ever-rate ≤ 5%; availability ≥ 50% in the last 1,000 bars of 10,000-bar streams |
| P2 | The driftless backbone with state conditioning is calibrated pooled and per state | O1/O5 strict trade-through | Fresh candidate probes, ≥ 6 series | H = 30, 60 | v2 drifted PoT; pooled surface without state | CITL pooled and per tercile; slope; ΔLL | Day-block bootstrap | Pooled \|CITL\| ≤ 2 pp, every tercile ≤ 3 pp, slope ∈ [0.9, 1.1] on ≥ 5/6 series; ΔLL vs the drifted PoT > 0 with CI > 0 |
| P3 | Gated OPS is safe on clean data and rescues a roll-gapped base | O5 | Same contract, unadjusted vs back-adjusted; plus clean fresh series | H = 30 | Raw backbone | ΔLL% prequential | Paired day-block bootstrap | ≤ 0.3% loss on every clean series; ≥ 2% gain on the unadjusted series |
| P4 | On a cross-asset prior, gated OE50 and gated OPS both repair the level; which is better | O5 | BTC/ETH (or FX) with a CME-shipped prior | H = 30, 60 | Prior alone | ΔLL%; CITL | Paired bootstrap | Report; adopt the winner as the optional learner if its CI excludes 0 on ≥ 2/3 series |
| P5 | The driftless σ_eff race triple is calibrated | O2a and O2b | Fresh DOL targets with structural invalidations | H = 60 | b/(a+b) triple; σ₅₀ race | Slope (O2a); per-class CITL and RPS (O2b) | Block bootstrap | O2a slope ∈ [0.9, 1.1]; O2b per-class \|CITL\| ≤ 3 pp and RPS better than the b/(a+b) triple; else O2b stays K3 |
| P6 | The mirror-controlled anytime verdict keeps false "BEATS" low under placebo pickers and keeps power | Verdict path | Placebo pickers (random side and distance) and an informed picker (+3 pp) on fresh data, 8 seeds × series × clock windows | H = 30 | One-sample CS; z ≥ 2 | P(ever "BEATS") under the null; detection rate | Wilson | ≤ 2.5% overall and ≤ 5% in the worst cell; power ≥ the one-sample test's |
| P7 | The unconditional ETA and heat are unbiased | Realised T and adverse excursion | Fresh ledgers | H = 30, 60 | v2 ETA\|hit and heat\|hit | Bucket median error; P(T ≤ H) vs the hit fraction | Bootstrap | Median error ≤ 2 bars or matching "> H"; P(T ≤ H) inside its CI in every bucket |
| P8 | The Pine ledgers and scorecards equal the Python reference | Labels; Brier/LL/CITL/slope; OPS (a, b); CS bound; gate state | PineTS on 3 symbols × 2 timeframes | H = 30, 60 | Python | Absolute difference; label mismatches | Exact | 0 label mismatches; ≤ 1e-6 on statistics; identical gate decisions; IRLS timing < 200 ms on its strided bar |
| P9 | FAST/BALANCED BUY/SELL states have precision above a rate-matched placebo | O4 at H; O7 net R > 0 | Fresh data, all modes | H = 20, 60 | Placebo with the same firing rate, side and time-of-day mix | Precision lift; recall; FPR | Paired block bootstrap; Holm over modes × H | Report only; "skill" only if the lift CI excludes 1 after Holm on ≥ 2/3 series with the same sign in both halves (expected null) |
| P10 | The state clause (e) cuts false labels under state-dependent miscalibration at small availability cost | Gate state | Fresh streams; the pooled surface without state rows (E4-type ±4-8 pp state bias) vs the state-conditioned backbone | H = 30 | Gate without (e) | False-label share in the biased state; availability | Wilson | False labels in the biased state reduced by ≥ 50%; availability loss ≤ 10 pp |

**Open questions.**
- **Q1.** δ = 5 pp vs 3 pp. 3 pp is stricter (0 false labels) but labelled the calibrated backbone on only 9.7% of the last 1,000 bars [R8-G]. Is 5 pp acceptable for traders? A UX decision informed by P1.
- **Q2.** Add a slope CI clause (for example the 90% CI inside [0.75, 1.33])? It would remove the two under-confident false labels at an unmeasured availability cost. Add it as a P1 variant.
- **Q3.** Should the K3 label for validated classes show "≈x%" on the Clean chart (closest to the user's reference look) or only "Draw n"? Spec §4.7 permits a probability only where outcome testing supports it. Research testing supports the backbone for the validated classes, but not yet for this chart. This document proposes "PoT ≈x%*" with the reliability cue; the architect decides.
- **Q4.** The gate's scope across horizons. Calibration is per H (APEX ∞ §16.1), and changing H rebuilds everything. Could neighbouring horizons share evidence through a smooth model (logit p as a function of ln d and ln H)? Untested.
- **Q5.** Is the "≥ 1,000 bars span" clause binding or redundant once (a) and (c) hold? In R8-G the first labels came at 2,300-4,250 bars on intraday streams, well past 1,000; on S&P daily at 1,000. Keep it until P1 shows it is redundant.
- **Q6.** OE50 vs OPS on non-logistic miscalibration (the R8-G vs E4 conflict, P4).

---

## 9. Sources

**APEX experiments (read in this session)**
- E1 · Forecast paths: `apex/research/experiments/E1_forecast_paths.md` (§3-§5, §8, §11).
- E3 · DOL hypotheses H1-H6: `apex/research/experiments/E3_dol_hypotheses.md` (Part B, §B.7 transfer, Part D).
- E4 · Regime and calibration: `apex/research/experiments/E4_regime_calibration.md` (§1 R2/R4, §5.2, §5.4, §6, §7).
- E15 · ML vs heuristics: pre-registration only; results NOT RUN.

**New in this pass**
- [R8-G] `scratchpad/r8_tools/r8_label_gate.py` → `r8_tools/out/label_gate.csv`, `calibrators.csv`, `label_gate.log`; pre-registration hash `label_gate_prereg.sha256` (stamped before the first run). Exploratory: it reuses study calib_ml's stored probes (`brief/study/calib_ml_tools/res_*.pkl`).

**Study reports (combined A + B, read in this session; numbers re-located in the text)**
- `calib_ml.final.md`: the distance-matched baseline's calibration; learner comparisons; gated OPS; isotonic/binning; Beta-Binomial; the calibration hierarchy; the minimum sample for calibration; peeking; the candidate ledger; v2 gap audit.
- `quant_pot.final.md`: drift removal; the race (finite horizon, slope 1.00 with σ_eff); reflection identity; ETA quantiles; BGK; the 95% cap; the surface's calibration.
- `skeptic.final.md`: base rates; survivorship-biased readouts; the mirror-controlled anytime verdict on 288 real null paths; MDE; multiple charts.
- `x1_tv_validation.md`: same-bar rule; touch vs race events; grid design power; pooling; platform constraints.
- `x1_behavioral.md`: live PoT swing; the reliability cue; automation bias.
- `quant_regime.final.md`, `ict_time.final.md`, `academic_sr.final.md`: via doc 12 (direction ≈ random walk; the clock; barrier heterogeneity).

**Knowledge-base siblings**
- `11_statistical_mathematics.md` §3.12-3.14, §3.18-3.22 (R5).
- `12_forecasting.md` §3.5, §3.11-3.20 (R8).
- `03_liquidity_theory.md` F21, F22 (R2).

**Literature cited through the studies (not opened in this session)**
- Howard, Ramdas, McAuliffe & Sekhon (2021), Ann. Statist., arXiv 1810.08240: normal-mixture confidence sequence, eq. 14. Verified by study calib_ml B.
- Gupta & Ramdas (2023), Online Platt Scaling with Calibeating, ICML, arXiv 2305.00070. Verified by study B.
- Van Calster et al. (2016), J. Clin. Epidemiol. 74: the calibration hierarchy. Verified by study B (abstract).
- Collins, Ogundimu & Altman (2016), Stat. Med. 35: ≥ 100 events for assessing calibration. Verified by study B (abstract).
- Roelofs et al. (2020), arXiv 2012.08668; Kumar, Liang & Ma (2019), arXiv 1909.10155: ECE bias. Verified by study B (abstracts).
- Johari, Pekelis & Walsh, arXiv 1512.04922: peeking. Verified by study B.
- Waudby-Smith et al. (2021), arXiv 2103.06476; Ge & Liu (2026), arXiv 2610.29288: asymptotic confidence sequences. Abstracts verified by study B.
- Foster & Hart (2023), calibeating. Abstract verified by study B.
- Darmanin (2026): three-way verdicts. Verified by study skeptic B.
- Cameron, Gelbach & Miller (2008), REStat 90(3): few clusters. Via study (from knowledge).
- Niculescu-Mizil & Caruana (2005), ICML: the Platt vs isotonic crossover. Not re-verified (study calib_ml B).
- Kull, Silva Filho & Flach (2017); Guo et al. (2017); Platt (1999); Murphy (1973); Brier (1950); Spiegelhalter (1986); Cox (1958); Bröcker & Smith (2007); Bröcker (2012); Graepel et al. (2010); Cesa-Bianchi & Lugosi (2006); Herbster & Warmuth (1998); Dawid (1984); Gneiting & Raftery (2007). Via studies; **unverified** here.
- Stephenson, Coelho & Jolliffe (2008): the generalised Brier decomposition. **Unverified**; the identity in §3.6 was derived in this pass.
- Goddard et al. (2012); McGuirl & Sarter (2006). Via study x1_behavioral.
- Fernandes et al. (2018); Joslyn & LeClerc (2012). Verified by study ux_design B.
- TradingView help centre, continuous futures back-adjustment default. Via study calib_ml B (search summary).

**Pine Script v6 documentation (local mirror, opened in this session)**
- `writing_scripts/limitations.md`: collections ≤ 100,000 elements; any loop ≤ 500 ms per bar.
- `reference/math.md`: function list (no `erf`/normal CDF built-in).
- `reference/array.md`: `array.percentile_linear_interpolation(id, percentage)`.

**DOL Engine v2 (frozen copy `brief/baseline_v2.pine`)**
- `Trial` 375-395; `f_clamp` 400; `f_phi` 417; `f_pot` 434-444; `f_race` 447-462; `f_raceH` 466-482; `f_logit` 484-486; `f_sigm` 488-489; `f_wilson` 492-503.
- `f_bump`/`f_surv` 1265-1280; `f_empPoT` 1284-1300; `f_potModel` 1303-1311; `f_potBase` 1314-1322; `f_reachD` 1325-1338; `f_invalidation` 1343-1364; `f_raceAdj` 1367-1371; `f_calMult` 1376-1382; `f_openTrial` 1426-1431; `f_step` 1434-1459; `f_book` 1461-1500.
- Live PoT 2063-2068; ETA 2107-2126; Clean label 2225-2226; HUD 2240, 2246; EV 2359-2363; EDGE panel 2383-2400; family rows 2410-2418.

---

## Red-team review (R10)

**Reviewer:** R10, independent red team and quality assurance (2026-11-30). R10 did not write this document. The author's structure is kept; every edit in the body is marked *(R10 …)*.

**What R10 did.**
- **Completeness.** All 25 features carry the 12 required fields and Sources. Every spec §15 item is mapped:
  - the four number kinds;
  - the five named outcomes, plus coverage and trade R;
  - Brier, log loss, calibration, precision, recall, FPR, forecast error (via doc 12 §3.16) and baselines;
  - the "no 95% merely because a score is high" rule.
- **Reproduction of [R8-G].**
  - The script's SHA-256 matches the pre-registration stamp (`862a172e…`, stamped 2026-11-28 20:20:12Z; the script has not been modified since).
  - Re-run unchanged in `scratchpad/r10_r8/rerun/`: `label_gate.csv` and `calibrators.csv` are identical to the author's.
  - Every Part 1 and Part 2 number in §0.3, §3.11-§3.18 and §6 was recomputed from the CSVs.
  - A variant run (`r10_gate_variant.py`) measured the false-label rate conditional on the sample clauses, and the closed-blocks-only G clause.
- **Fact-check.**
  - The study numbers in this document were checked against `calib_ml.final.md`, `quant_pot.final.md`, `skeptic.final.md`, `x1_behavioral.md`, `x1_tv_validation.md` and `ict_time.final.md`, and against E1, E3 (B.3, B.7, H4b) and E4 (§5.2, §5.4, §6, R10).
  - Of 70+ numeric claims checked, all but those listed below matched their source.
- **Maths.**
  - Re-derived the generalised Murphy decomposition and checked it numerically.
  - Checked the two-sided normal-mixture boundary against the mixture-martingale derivation: Ville's inequality on √(ρ/(V+ρ))·exp(S²/(2(V+ρ))) gives u(V) = √((V+ρ)·ln((V+ρ)/(ρα²))) at two-sided level α. It matches calib_ml's verified form.
  - Also checked: the Beta-Binomial posterior variance, the IRLS step, the ONS update, the Brownian ETA formulas, the conditional ETA quantile inversion, the direction-mirror identity D = 2(y − b), and the AUC histogram formula.
  - Recomputed the analytic anchor (0.770 / 0.559 / 0.381) and the Brownian ETAs (8.8 / 13.4 / 22.5 / 50.6 bars).
- **Pine feasibility.** Every claim was checked against the docs mirror: collections ≤ 100,000 elements; loops ≤ 500 ms per bar; no `erf` or normal-CDF built-in in `reference/math.md`; `array.percentile_linear_interpolation` (na on an empty array); `array.sort_indices`. The DOL v2 line references were spot-checked in `baseline_v2.pine`: all correct (`f_potBase` uses n/(0.6H) and `priorM` = 30 as stated).

**Changes made (each is marked in the text).**
1. **§3.1, overclaim of validated classes.** "Metals at 5 minutes to 1 hour" became "gold at 5 minutes only". GC 1h is the documented broken base, so it cannot be a validated class for "≈x% model".
2. **§3.4, mis-attributed evidence.** The +1.79% log-loss gain of a "volatility tercile" belongs to quant_pot's forward-variance ratio q = √V_H/(ATR·√H), not to the ATR-percentile tercile used by the audit and the cone. The E4 evidence for the ATR-percentile state was added, together with E4's own caveats: the blended unit removes only about half the bias at H = 60, and on intraday CME the clock-only surface matches the regime rows.
3. **§0.3, wrong summary of [R8-G].** Not all of the never-labelled 5m streams had |CITL| 1.8-2.3 pp. Two were well calibrated (0.7 and 1.1 pp) and still failed the sample and interval clauses within 5,000 bars, so the availability cost is larger than the text implied.
4. **§0.1, §3.18, the false-label rate.** "0.3% of checks" is diluted by early checks at which no gate can fire. Conditional on the sample clauses holding it is 1.0%. The "ever" rate (2.0% vs 36.3% for the ECE gate) is the fair comparison. The conclusion stands.
5. **§3.21, wrong range.** Directional accuracy is 0.41-0.55, not 0.48-0.55 (CME 1h 0.411). Added that 28 of 99 cells are significantly worse than always-up.
6. **§3.13 and §2, grade.** Gated Platt went from moderate-strong to moderate: one broken base, in exploratory reruns of the same probes.
7. **§3.9, §3.18, wording.**
   - "Moderate calibration guarantees non-harmful decisions" is softened to the authors' argument, with a note that the gate certifies only mean and weak calibration.
   - "Guaranteed ±5" becomes "certified (asymptotically), in the large, on past data".
8. **§3.11, §3.12, §0.1, E4's 48/48.** Marked as point estimates on shared data, with 3 CIs including 0 (E4's own R10 note).
9. **§3.18 Proxy limitations, two gaps added.**
   - Clause (f) is a low-power non-rejection on the *selected* targets, while the gate runs on all candidates, so selection-correlated miscalibration can pass.
   - The slope clause is a point estimate re-checked repeatedly, not anytime-valid.
10. **§5, history requirements.** Replaced by the measured [R8-G] first-label bars. The upper ends ("6,000", "10,000+") are marked as extrapolations.

**Honesty and classification check.**
- No number is called a probability without the K4 gate. The FAST/BALANCED modes and the direction outcome are explicitly kept out of K3/K4. No "institutional" or intent language was found.
- The E/A/D/C classes are appropriate. The adjusted grades are listed above.

**Residual concerns (not fixed; for the architect and Phase 6).**
- **One exploratory test.** The label gate's operating characteristics come from a single exploratory test, by the same author, on probes already analysed by calib_ml (CME Jan-Apr 2026, EURUSD, S&P). The "materially miscalibrated" truth uses the gate's own thresholds, and five of the six variants are synthetic logit distortions. P1 on fresh data is required before the gate is called validated.
- **Availability.** On 5,000-bar 5-minute charts a calibrated backbone earns K4 on only about 43% of the last 1,000 bars, and 7 of 18 streams never earn it. Most intraday users will see K3 ("PoT ≈x%*"). Q3 (K3 on the Clean chart) is therefore a first-order product decision, not a detail.
- **Under-confidence.** It slips through the point-estimate slope clause (Q2). A slope-CI clause, or an anytime-valid slope test, should be tested in P1.
- **The state clause (e).** It is untested (P10). E4 shows pooled checks can hide ±4-8 pp state bias.
- **K3 in validated classes.** "≈x% model" rests on research calibration from one calendar period (Jan-Apr 2026 for CME). BTC shows that era drift of +2.2 … +3.5 pp survives every static model.
- **Scratchpad.** The tools in `scratchpad/r8_tools/` and R10's `scratchpad/r10_r8/` should be copied into `apex/validation/python/experiments/` before cleanup.
- **Platform.** IRLS timing in Pine, Bar Replay and realtime behaviour are NOT RUN.

**Verdict for this document: PASS WITH FIXES.**
- The core design is well supported and honestly scoped: typed labels; a driftless distance-matched backbone; a single gated Platt calibrator; mirror-controlled anytime verdicts that never say "NO EDGE"; survivorship-free readouts.
- R10 found one overclaimed validated asset class, one mis-attributed piece of evidence, one wrong summary of the author's own experiment, one wrong range, a diluted headline rate and several overstated grades or wordings. All are corrected in place.
- The [R8-G] experiment reproduces exactly.
