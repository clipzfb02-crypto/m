# 06 Volatility and regime: estimators, the volatility unit, clustering, regime states, trend/range classification and transitions, agent synthesis

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.
> `00_LEAD_ARCHITECT_SYNTHESIS.md` §3 lists the rows of this deliverable that R-106 turned into history.

- **Role:** Agent 6, Volatility and Regime Specialist (spec ∞ Part XXII §30).
- **Phase:** 3b. **Date:** 2026-12-11.
- **Status:** knowledge document. The architecture (`apex/APEX_ARCHITECTURE.md`, "ARCH") governs the engine, with
  `apex/APEX_MATHEMATICS.md` ("MATH") for formulas and `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` ("LEDGER") for the
  decision per concept; ARCH §20 supersedes the ledger where they differ. Where this document reads a source
  differently, the difference is stated in §13 "Disagreements", with the reading that governs.
- **Scope:** volatility estimators and the volatility unit; volatility clustering and the intraday clock; volatility
  regime states; shocks and abnormal moves; compression and expansion; trend/range classification; market-state
  transitions (spec ∞ §13.2); regime-conditional statistics; the engine's choices in M09 (Volatility Engine), M10
  (Volume Engine, only where it touches the regime) and M16 (Regime Engine), and where M02, M08, M20, M21 and M23 read
  their outputs.

**How this relates to the topic documents.** The detail lives elsewhere; this document cites it and does not repeat it:
- KB12 `12_VOLATILITY/VOLATILITY.md` was written in parallel and was in the working tree, not yet committed, when this
  document was finished. Its §0, §6, §8, §12 and §14 were read against §2-§12 below. It agrees with every decision
  here, and its check **[V1-chk]** (`12_VOLATILITY/checks/shock_rule_rates.py`) is cited for the shock rule.
- KB13 `13_MOMENTUM_AND_TREND/` owns the ER20 trend state. Its main document did not exist when this one was written,
  so trend/range claims cite atlas 10, E4 R5 and E9 directly.
- KB17 `17_TIME_SERIES/TIME_SERIES.md` **[K1-Tn]** owns the conditional-variance models (EWMA, GARCH, FIGARCH,
  Markov switching), the seasonality model and the break tests.
- The atlas in `apex/MARKET_KNOWLEDGE_BASE/`: `09_volatility.md` (estimators, VOL-X1…X11, R6/R10 tests) and
  `10_momentum.md` (ER, ADX, VR, Hurst, runs). The atlas is frozen and cited by entry.
- Experiments in `apex/research/experiments/`: E4 (regime calibration, R1-R5 and R10), E9 (momentum factors), and,
  through MATH and ARCH, E1, E3, E15 and E17. Study lens: `dev-notes/study/quant_regime.final.md`.

This document adds four things that only a cross-cutting role can give:
1. **The engine carries three volatility states, not one.** The deseasonalised percentile π_ds and its Hys-B label,
   the raw cone tercile g, and the log volatility ratio lvr feed different modules. One new check, **[VR1]** (§10),
   measures on seven datasets and two synthetic controls how much of each is time of day, how far they agree, how
   often each changes, and how many bars volatility alone removes from marker eligibility.
2. **One reading of the evidence across estimators, regimes and trend:** only the volatility *level* is persistent and
   forecastable. Intraday, a large part of that level is the session clock. Direction-related "regimes" have no
   persistence beyond their own window mechanics (§0 reading A-D).
3. **The spec's market-state and transition taxonomy (spec ∞ §9.1, §13, §13.2) mapped onto the engine's objects**,
   with the evidence for each mapping (§9).
4. A decision table tied to modules (§11), the definition conflicts (§13) and the open questions (§14).

---

## Conventions

| Item | Meaning here |
|---|---|
| Evidence level **L1-L5** | Spec ∞ §1.3: L1 observed market data; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact |
| Number types **K1-K4, R** | ARCH §7.1: K1 heuristic score; K2 rank; K3 uncalibrated or research-calibrated model estimate; K4 calibrated probability after the gate; R realised rate |
| Source class | [PR] peer-reviewed; [PRE] preprint or working paper; [DOC] official documentation; [EDU] educational or book; [PH] practitioner hypothesis |
| Verification | *atlas-verified*, *study-verified*, *search-verified* (checked by the citing document named); *as recorded* (cited by an internal document, not re-checked here); *unverified*. No web search was run when this document was written; the Phase 3b review later search-verified the §15 items marked so; *publisher-verified 2026-12-17* / *source-opened 2026-12-17* (CR-6 citation pass: the journal's own page, or the arXiv record and full text, was opened) |
| Tags | [E4 R2] experiment section; [E4 R10.2] its red-team section; [atlas 09 entry]; [atlas 09 R6-T7] an atlas test; [K1-T3c] KB17 test; [KB12 §8]; [LEDGER row 97]; [ARCH R-86] ruling in ARCH §20.2; [ARCH A-8] deviation in ARCH §20; [MATH F-18]; [VP RT-1] `33_VALIDATION/VALIDATION_PLAN.md`; [study: quant_regime §0]; **[V1-chk]** KB12's check; **[VR1]** this document's check |
| Symbols | TR true range; A = ATR14 and Ā = ATR100 (Wilder RMA); lvr = ln(A/Ā); u = √(A·Ā); π_ds the deseasonalised percentile (F-17); π_raw = percentrank(A, 500) (F-16); ψ = percentrank(A/C, 500) and g its tercile (F-19); vState ∈ {WARMUP −1, COMPRESSED 0, NORMAL 1, EXPANDED 2} [ARCH R-73]; H horizon in bars; η² the between-slot share of a variable's variance (§10) |

---

## 0. Executive summary

| # | What is established | Evidence level | What the engine does with it |
|---|---|---|---|
| 1 | Volatility clusters, and the clustering persists. The deseasonalised state agrees with itself 12 bars later at κ +0.46 to +0.55 on 5m (random walk +0.09) [atlas 09 R6-T7]. The \|r\| autocorrelation is 0.20-0.35 at lag 1 and 0.12-0.22 at lag 20 [KB17 §0 item 3, K1-T2], and GARCH(1,1) sits on the integrated boundary α + β = 1.000 on every intraday set [KB17 §0 item 5]. | L2 | ATR14 and ATR100 (M02) with lvr and the blended unit u; a 500-bar percentile state (M09) |
| 2 | The intraday clock is the largest single volatility fact. ES 5m variance at 09:30 is 4.67× the day mean [KB12 §0 item 4]. The hour-of-day volatility profile correlates 0.86-0.94 between halves of the sample on CME and 0.71 on BTC; hour-of-day mean returns are not significant [KB17 §0 item 11]. | L2 | π_ds divides TR by its 30-minute slot mean on charts ≤ 1h (F-17). No clock factor in the reach level [ARCH A-8] |
| 3 | True range and Wilder ATR are the robust bar estimators. Intrabar range estimators ignore gaps and fail on gappy data (Parkinson/GK +965% / +2,143% QLIKE on GC 5m). A 50-bar close-to-close σ is 2-26% worse than ATR14 [atlas 09 R6-T1; KB12 §0 item 1]. | L2 | TR and ATR14 (F-01, F-02). GK+gap OPTIONAL-OFF; GARCH EXCLUDE [LEDGER row 104] |
| 4 | The best forward-variance unit found is a fast/slow GK+gap level times a causal clock. It beats calibrated ATR14 in 34 of 36 OOS cells, 17 after Holm, but the comparison was post hoc [K1-T3c]. | L2 (post hoc) | ATR14 distances; u = √(A·Ā) as the prior's key; clock OFF (A-8). The confirmatory test is KB17 TS-V4 / VOL-X1 (D1, D2 in §13) |
| 5 | A volatility *regime label* is persistent but carries little information. Hys-B states last 1.4-3.1× longer than on shuffled data. Beyond time of day they add 0 to +0.043 R² on the next-H absolute range, the +0.043 only on 1h at H = 20 and not Holm-significant [E4 §5.1, R10.2]. | L2 data, L4 label | The label gates one thing: no marker in EXPANDED or WARMUP (V check, M23). Every quantitative consumer reads the continuous value [MATH F-18] |
| 6 | Trend/range labels have no persistence of their own. ER20, ADX and VR hysteresis labels match a direction-randomised null in dwell and switches. No label sets the sign of momentum versus reversion out of sample [E4 R5]. No regime gives any momentum factor a reliable sign (5 Holm-significant results in 240 tests, the chance level) [E9 summary]. | L2 | ER20 state (M08) descriptive, weight 0 [MATH F-21]; no regime-adaptive weights [LEDGER row 103] |
| 7 | Compression does not predict a breakout or its direction. Compression-to-expansion range ratios of 1.10-1.18 match the random-walk 1.13, and there is no OOS difference in failure or follow-through [atlas 09 R6-T7; E4 R3; KB12 §0 item 6]. | L2 | No compression bonus or breakout logic. BBW, NR7 and squeeze EXCLUDE [LEDGER rows 99-100] |
| 8 | A shock bar (TR ≥ 3·A[1]) predicts larger ranges ahead, which is clustering, but no stable direction: +0.16 ATR on 5m, −0.27 on 1H index futures [atlas 09 abnormal-move entry]. Cones under-cover after shocks [E17 B3 via MATH F-20]. Intraday the raw rule is partly a clock detector: 23-32% of index-futures 5m shocks fall in the 09:30 slot [V1-chk]. | L2, L3 rule | The V check fails while shockAge < ⌈H/4⌉; "abnormal" in the M16 label; never a direction [LEDGER row 101] |
| 9 | An ATR14-unit reach prior is biased by volatility state, because volatility mean-reverts. Observed minus predicted is +4.1 / +0.3 / −5.6 pp in C / N / E on 1h at H = 20 [E4 R2]. The blended unit u cuts the expansion bias to −2.0 / −3.2 / −3.5 pp (1h H20 / 1h H60 / 5m H60) [E4 §6.2]. | L2 | lvr term in the RESEARCH prior cell (ARCH §8.2); u keys the E4 surface; Phase 6 reports metrics by Hys-B regime [VP §3.7], as E4 §6.2 asks for calibration audits |
| 10 | **[VR1]** The engine's volatility states disagree on CME intraday charts. The cone tercile's input ψ is 24-74% time of day on CME 5m (η²) and π_ds under 3%. On ES and NQ 5m, 69-76% of g = 2 bars are in the US cash session against 28% of all bars, while EXPANDED bars are spread like all bars (28-30%). | L2 | As designed: g keys the cone rings, Q_reg and calibration clause (e); vState gates markers. Stated as D6 (§13) and U4-U5 (§14) |
| 11 | **[VR1]** Volatility alone keeps 32-35% of 5m bars and 45-51% of 1h bars from carrying a marker at H = 60: about a quarter EXPANDED, which a percentile rule sets by construction (24.7% on a constant-volatility walk), plus the 15-bar shock window. | L2 | As designed (V check). Phase 6 should report this budget next to marker rates (§11 item 14) |
| 12 | **[VR1]** g has no hysteresis. It changes 34-50 times per 1,000 bars on 5m and 68-93 on 1h, so Q_reg = 0.8 (FQS reduced by a fifth) on 24-32% of 5m bars and 41-60% of 1h bars at H = 60. | L2 | As designed (MATH F-43). Open question U6 |
| 13 | Model-based regimes add nothing. Markov-switching labels flip every 4-6 bars and never beat EWMA (DM t −0.02 to +1.50) [K1-T6]. Volatility "structural breaks" appear as often in no-break simulations (12-94% of paths) [K1-T5]. | L2 | HMM / Markov switching EXCLUDE [LEDGER row 106]; no break detector |

**Cross-cutting reading** (L4 synthesis of the rows above):
- **A. Only the volatility level is a state worth having.** Clustering makes it persistent (row 1). Every
  direction-bearing "regime" (trend, range, momentum, compression breakout) fails its null (rows 6, 7, 13). The spec
  ∞ §13 taxonomy therefore collapses, on this evidence, to one continuous volatility level, its ratio to a slower
  baseline (lvr), and a shock flag (§9).
- **B. Intraday, a raw volatility state is mostly a clock reading.** E4's red-team test T1 found 6 of its 8 intraday
  cells seasonal (every 5m cell, and 1h at H = 60) [E4 R10.2]. KB17 found the clock explains GARCH's large α
  (dividing it out cuts α 4.6-7.4×). [V1-chk] found the raw shock rule concentrates at the cash open. [VR1] finds ψ,
  π_raw and lvr are 43-77% time of day on ES, NQ and CL 5m. Any intraday volatility object that is not deseasonalised
  should be read as "time of day plus regime".
- **C. Persistence is not information.** A state can last long because its window is long (ADX keeps corr ≈ 0.22
  over 28 bars on a random walk, atlas 10), or because the clock cycles (5m raw ATR dwell 47.9 against a null of
  12.4, E4 R1), and still add nothing beyond time of day. Every state claim in this document names its null.
- **D. The engine uses volatility for units and permission, never for direction or weight.** The VOLATILITY feature
  group has directional weight 0. Its level role is β3·lvr in the RESEARCH prior cell only, and its permission role
  is the EXPANDED/shock block [ARCH §7.5]. lvr never re-ranks targets because it is common to every candidate at a
  bar [MATH F-30 via KB12 §1].

---

## 1. Module map: who computes what

| Object | Formula (MATH) | Computed in | Read by | Evidence level, type |
|---|---|---|---|---|
| TR, A, Ā, ATR200 | F-01, F-02 | M02 | everything in ATR units | L2 |
| lvr, u, d_u | F-03 | M02 | M17 prior (RESEARCH cell β3·lvr; u for the E4 surface key) | L2 |
| π_raw | F-16 (> 1h, or no template [ARCH R-28]) | M09 | Hys-B input | L2 |
| π_ds | F-17 (≤ 1h): TR / slot mean of ≤ 20 previous sessions (≥ 5 else ratio 1.0), RMA14, percentrank 500, WARMUP latch | M09 (slot table; `slotIdx` from M12; previous-bar edge E-6) | Hys-B input; plot 16 | L2 |
| vState | F-18 Hys-B: C ≤ 15 / > 35, E ≥ 85 / < 65, dwell 10 | M09 | M16 label; M23 V check | L4 label |
| ψ, g, gAge | F-19: percentrank(A/C, 500) cut at 33.33 / 66.67 | M09 | M20 ring key at the origin [ARCH R-87]; Q_reg in FQS [MATH F-43]; M21 clause (e) [ARCH R-89] | L2 |
| shock, shockAge | F-20: TR ≥ 3·A[1]; validity flag [ARCH R-86] | M09 | M16 "abnormal"; M23 V check (⌈H/4⌉); M26 chips | L3 |
| ER20, trState | F-21: percentile hysteresis 70/60 and 30/40, dwell 5 | M08 | M16 label; M26 | L4, weight 0 |
| wV, RVOL, THIN | F-22: slot median of the last 20 stored values; THIN = RVOL ≤ 0.3 | M10 | readouts and labels only; **not in the M16 label** [ARCH R-86] | L2, weight 0 |
| M16 label, change event | "<state> · <trend> · abnormal"; the change event ignores WARMUP [ARCH R-86] | M16 | M25 display, alerts | L4, descriptive |

Three volatility states therefore coexist: vState from π_ds (deseasonalised on charts ≤ 1h), g from ψ (raw ATR as a
share of price), and lvr (raw, continuous). §5 and §10 measure how they differ.

---

## 2. T1 · Volatility estimators

### A. Concept
How to measure how much price moves per bar from OHLC only (spec ∞ §9 list: historical, realised and implied volatility,
Parkinson, Garman-Klass, Rogers-Satchell, Yang-Zhang, ATR, true range, EWMA, GARCH, vol-of-vol). [L2]

### B. Foundation
Range-based estimators use the high and low and are statistically more efficient than close-to-close returns under a
driftless diffusion. Forecasts are compared with QLIKE, a loss that ranks forecasts consistently even when the
realised-variance proxy is noisy [Patton 2011, PR, atlas-verified]. Relative efficiencies: Parkinson ≈ 5.2, GK ≈ 7.4,
RS ≈ 6 [atlas 09 range-estimator entry; Parkinson 1980, Garman & Klass 1980, Rogers & Satchell 1991, Yang & Zhang
2000, all PR, study-verified]. True range
adds the overnight or halt gap to the bar range (Wilder 1978, EDU). EWMA (RiskMetrics 1996, DOC, study-verified),
GARCH (Engle 1982; Bollerslev 1986, PR, atlas-verified) and HAR (Corsi 2009, PR, study-verified) model the
conditional variance.

### C. Mechanism
Intrabar estimators assume continuous trading. Futures have daily halts, weekends and rolls, and the gap carries
variance the bar range never sees. That is why pure range estimators fail on gappy series and why TR (or GK plus a
gap term) survives. [L4, supported by row 3 of §0]

### D. Mathematics
- TR_t = max(H − L, |H − C_{t−1}|, |L − C_{t−1}|) [MATH F-01]; A = RMA(TR, 14) seeded with the SMA [MATH F-02].
- Yang-Zhang weight k = 0.34 / (1.34 + (n + 1)/(n − 1)) [atlas 09 range-estimator entry].
- Full formula set with Pine sketches: atlas 09 §3; KB12 §2 D. Not repeated.

### E. Data
Atlas R6-T1: 5m CME, 1H, BTC, EURUSD and daily, QLIKE and Mincer-Zarnowitz R², 2-fold OOS. KB17 T3/T3b/T3c: six 1h
and six 5m sets, rolling OOS, Diebold-Mariano with HAC.

### F. Implementation
Pine has `ta.tr(true)`, `ta.atr`, `ta.rma` [DOC, atlas-verified via the local mirror]. Wilder RMA, not SMA: SMA ATR
is 25.1% worse in QLIKE on 1H at H = 6 [atlas 09 R6-T1]. KB17 §5 J excludes GARCH maximum-likelihood fitting in
Pine and keeps GARCH-family estimation offline (RESEARCH-ONLY), as a benchmark and to calibrate decay rates.

### G. Reliability
| Estimator | Result | Tag |
|---|---|---|
| Parkinson, GK on gappy series | +965% / +2,143% QLIKE on GC 5m: collapse | [atlas 09 R6-T1] |
| Rolling-50 close-to-close σ (the legacy unit) | 2-26% worse than ATR14 | [atlas 09 R6-T1; KB12 §0] |
| GK+gap EWMA × clock vs ATR14 | −13.3% (5m H = 12) and −24.0% (1H H = 6) QLIKE, both upper bounds | [atlas 09 u_H entry] |
| Clock forms vs best non-clock form, H = 1 | ΔQLIKE −0.12 to −0.31 on all five CME 1h series; fades by 1h H = 30 | [KB17 §0 item 6] |
| Markov-switching variance vs EWMA | never better (DM t −0.02 to +1.50) | [K1-T6] |
| GARCH(1,1) | α + β = 1.000 on all intraday sets; Student-t ν ≈ 2.8-3.3 | [KB17 §0 item 5] |
| Implied volatility blend | +0.3 to +1.6% log loss intraday when blended with a clock-aware level; raw IV overstates touch probability | [KB12 §0 item 9] |

### H. Failure
Rolls and bad prints look like volatility (M01 GAP/HOLE must run first, MATH F-06). Pure range estimators collapse
on gaps. A close-to-close σ over 50 bars lags. GARCH on raw intraday data reads the clock as persistence.

### I. Validation
VOL-X1 (atlas 09 §8) and KB17 TS-V4 are the confirmatory forward-variance tests. Neither has run on APEX output.

### J. APEX integration
**M02** owns TR, A, Ā (CORE, LEDGER rows 7-8). GK+gap is OPTIONAL-OFF; GARCH, HAR and IV are EXCLUDE or
OPTIONAL-OFF [LEDGER rows 104, 107]. **M09** reads TR for its slot table.

### K. Sources
[atlas 09 §3, R6-T1]; [KB12 §2]; [KB17 §0, §5]; [MATH F-01, F-02]; [LEDGER rows 7, 8, 104, 107]; the PR and DOC
items in §15.

---

## 3. T2 · The volatility unit and horizon variance (spec ∞ §9.2, §9.3)

### A. Concept
Every distance in APEX is measured in a volatility unit. The unit must also say how much price is likely to move over
the next H bars. Spec ∞ §9.3: "Do not assume a constant ATR remains a valid forecast over long horizons." [L2]

### B. Foundation
Variance mean-reverts. Under GARCH the H-bar average variance weights the current level by
w_H = (1 − φ^H)/(H(1 − φ)), which is 0.73 at a 30-bar half-life and H = 30 [atlas 09 u_H entry]. Intraday the mean
it reverts to is not constant: it follows the clock (Andersen & Bollerslev 1997; Engle & Sokalska 2012, PR,
study-verified).

### C. Mechanism
A high ATR14 relative to ATR100 means recent volatility is above its baseline. It is expected to decay, so a level
d ATR14 away is *farther* in forward terms than it looks. The blended unit u = √(A·Ā) is a cheap forward-variance
proxy: d_u = d·exp(lvr/2) [MATH F-03]. [L4]

### D. Mathematics
- lvr = ln(A/Ā); u = √(A·Ā); d_u = d·exp(lvr/2) [MATH F-03].
- The prior (ARCH §8.2): in the RESEARCH cell (EQIDX/ENERGY, ≤ 15 min, H = 60),
  η = 1.548 − 1.053·ln d̃ − 0.174·(ln d̃)² − 0.573·lvr; elsewhere p₀ = 2Φ(−d̃/(0.625√H)).
- The atlas form: V(H) built from a fast and a slow GK+gap level and the slot clock factors over the next H slots
  [atlas 09 u_H entry; KB17 §5 form E]. Not shipped (D1, §13).
- The cone (ARCH §9.2): empirical residual quantiles per tercile ring g. They do not assume √H scaling.

### E. Data
E4 (P0-P3 surfaces, 1h CME, 5m CME, BTC); quant_regime lens (four TF families); KB17 T3c (36 OOS cells).

### F. Implementation
M02 computes lvr and u once ("one owner per feature", ARCH §2 item 9). The RESEARCH cell multiplies lvr by −0.573.
The cone ring key is g at the origin [ARCH R-87].

### G. Reliability
| Result | Tag | Level |
|---|---|---|
| ATR14-unit surface bias by state, compressed / normal / expanded: 15m +3.7 / +1.7 / −8.2 pp; 1H +3.3 / −0.2 / −5.5; BTC 1H +3.0 / −0.7 / −6.2; 5m +0.8 / +0.4 / −2.0 | [study: quant_regime §0] | L2 |
| The blended unit u gives OOS log loss −0.40% (5m), −2.79% (15m), −0.45% (1H), −1.21% (BTC) against ATR14 | [study: quant_regime §0] | L2 |
| E4 P3 (blended unit) cuts expansion CITL from −5.6 / −6.3 / −8.3 to −2.0 / −3.2 / −3.5 pp (1h H20 / 1h H60 / 5m H60). It is a post-hoc default, loses to regime rows on 5m by 0.47-0.60% log loss, and at H = 60 removes about half the bias | [E4 §6.2 with R10] | L2 |
| Fast/slow GK+gap × clock beats calibrated ATR14 in 34/36 OOS cells (19 with DM t < −2, 17 after Holm). ATR14·ATR100 wins 5m YM/RTY at H = 12-30; ATR14 wins CL 1h H = 30. Post hoc | [K1-T3c] | L2 |
| **[VR1]** lvr is 64% (ES 5m), 77% (NQ 5m), 46% (CL 5m) and 35% (GC 5m) time of day by η², 13-22% on ES/NQ 1h, 0.7% on BTC 1h | §10 | L2 |

### H. Failure
- ATR14 as a long-horizon forecast is biased exactly where volatility is extreme (row 1 of G).
- **Synthesis [L4]:** on 5m CME, 35-77% of lvr's variance is time of day (64% ES, 77% NQ [VR1]). The RESEARCH
  cell's −0.573·lvr term, fitted on short-TF data (E3 B.7, the "5m-like" curve [ARCH A-9]), therefore carries much
  of the intraday clock into the reach level, even though the separate clock factor is OFF [ARCH A-8]. This is
  consistent with E4's finding that on intraday CME "either a regime row or a clock captures the same intraday
  effect" [E4 §6.2 R10]. It is not a defect. It means
  "clock OFF" describes the absence of a separate factor, not the absence of clock information in the level.
  Whether an explicit clock adds anything on top of lvr is RT-7's question.

### I. Validation
[VP RT-7] (clock factor on fresh windows); [VP RT-8] (the CME 1h lvr weight; DEFERRED, no post-2026-04-15 1h data);
KB17 TS-V4; VP-D4 (live cone coverage by tercile).

### J. APEX integration
**M02** (lvr, u, CORE: LEDGER rows 7-9) → **M17** prior (β3·lvr in the RESEARCH cell only) and **M20** (ring
residuals in ATR14 units). The clock level term is OFF [ARCH A-8, superseding C-02's "CORE-provisional"].

### K. Sources
[atlas 09 u_H entry]; [E4 §6.2, R10]; [study: quant_regime §0]; [K1-T3c]; [ARCH §8.2, §9.2, A-8, A-9, R-87];
[MATH F-03]; [LEDGER rows 7-10, C-02, C-22]; Andersen & Bollerslev (1997), Engle & Sokalska (2012) [PR,
study-verified].

---

## 4. T3 · Volatility clustering, the intraday clock and long memory

### A. Concept
Large moves follow large moves (clustering), volatility has a strong deterministic time-of-day and day-of-week
pattern (the clock), and shocks decay slowly (long memory). Spec ∞ §10 lists clustering and long-memory hypotheses.
[L2]

### B. Foundation
ARCH/GARCH [Engle 1982; Bollerslev 1986]; long memory in absolute returns [Ding, Granger & Engle 1993, PR,
search-verified by KB17]; intraday periodicity [Andersen & Bollerslev 1997]. GARCH persistence is overstated when
level shifts are ignored [Lamoureux & Lastrapes 1990, PR, opened by KB17]. Long memory and regime switching are
hard to tell apart [Diebold & Inoue 2001, PR, search-verified by KB17].

### C. Mechanism
Information arrives in bursts; liquidity and participation follow the exchange day; scheduled releases add variance
at known times. The clock is deterministic, so it is forecastable without any "regime" model. [L4]

### D. Mathematics
- Deseasonalised ratio: TR_t / m_{j(t)}, with m the slot mean over previous sessions [MATH F-17].
- Clock factor s(τ) with the mean of s² over a day equal to 1 [KB12 §1 notation].
- FIGARCH fractional order d [KB17 §0, §5].

### E. Data
KB17 (six 1h and six 5m sets plus BTC); atlas 09 (5m CME one quarter, 1H, BTC, EURUSD, daily); E4.

### F. Implementation
The engine's clock is the slot table of M09 (TR) and M10 (volume): 30-minute home-zone slots, 60-minute on 1h,
20 sessions kept [MATH F-17; ARCH E-6]. M12 supplies `slotIdx`. With no session template there is no slot table and
π falls back to π_raw [ARCH R-28].

### G. Reliability
| Result | Tag | Level |
|---|---|---|
| ES 5m deseasonalised log-range ACF 0.63 at lag 1 and 0.27 at one day | [atlas 09 clustering entry] | L2 |
| Deseasonalised state κ at lag 12: +0.46..+0.55 (5m), +0.24..+0.33 (1H), BTC +0.32, EUR +0.21; random walk +0.09 | [atlas 09 R6-T7] | L2 |
| Volatility state correlation between consecutive windows 0.49-0.80 | [study: quant_regime §0] | L2 |
| Clock explains GARCH's large α: dividing it out cuts 1h CME α 4.6-7.4× but leaves α + β ≥ 0.996; FIGARCH d 0.31-0.54 | [KB17 §0 item 5, §5] | L2 |
| Hour profile half-to-half correlation 0.86-0.94 (CME), 0.71 (BTC); hour mean returns not significant, sign flips on 5/6 series | [KB17 §0 item 11] | L2 |
| On 5m a time-of-day table alone gives R²(Ya) 0.27; the volatility state adds −0.005 to +0.017 | [E4 R10.2] | L2 |
| **[VR1]** π_raw is 59% (ES 5m) and 74% (NQ 5m) time of day by η²; a pure-clock walk gives 94%, a constant-volatility walk 1.8%. π_ds is ≤ 2.4% time of day on every dataset | §10 | L2 |

### H. Failure
- Ljung-Box over-rejects under clustering: 90.7% of GARCH paths with zero linear autocorrelation "fail" at nominal 5%
  [KB17 §0 item 4]. Any autocorrelation claim on raw returns needs a robust test.
- Holidays, half-days and DST shifts enter the 20-session slot table like normal sessions. F-17 has no exclusion; one
  DST-repeated hour counts as one occurrence [ARCH R-86]. The size of the effect is unmeasured (U11, §14).
- Warm-up: π_ds needs ≈ 1,894 bars on CME 5m and ≈ 7,414 on 1m at 5 sessions [MATH AI-5]. [VR1] reproduces the
  first latch at bars 1,861-1,879 on the four 5m sets and 614-619 on the three 1h sets (AI-5: 629), counted without
  the 13-bar engine offset.

### I. Validation
KB17 TS-V6 (a monitoring rule: re-estimate the clock profile and surfaces when a variance-break test fires, kept
only if QLIKE improves) and TS-V7 (Markov switching enters M16 only with a ≥ 0.25% log-loss gain over the
continuous fast/slow state); [VP RT-7]; VP-D10 (warm-up lengths, AI-V2).

### J. APEX integration
**M09** (TR slot table, π_ds) and **M10** (volume slot table, RVOL). The clock is used to *deseasonalise the state*,
not as a forecasting factor [ARCH A-8]. KB17 §5 J recommends the clock unit INCLUDE-CORE, and KB17 §9 J has M12
compute the clock; ARCH adopted neither (D1, D9 in §13).

### K. Sources
[KB17 §0, §5, §9]; [atlas 09 clustering and intraday-clock entries, R6-T7]; [E4 R10.2]; [study: quant_regime §0];
[MATH F-17, AI-5]; [ARCH E-6, R-28, R-86]; the PR items in §15.

---

## 5. T4 · Volatility regime states (spec ∞ §9.1)

### A. Concept
A discrete label for how volatile the chart is now relative to its own recent history, stable enough to show and to
gate markers. Spec ∞ §9.1 asks for seven states (extremely low, low, normal, elevated, high, extreme, transitioning),
rolling percentile measures, tested windows, and hysteresis against flicker. [L4]

### B. Foundation
Percentile ranks are scale-free. Hysteresis plus a minimum dwell is the standard cure for flicker [atlas 09
hysteresis entry]. Regime-switching models exist [Hamilton 1989, PR] but on these data flip every 4-6 bars [K1-T6].
Online persistent-state classifiers on realised-volatility features are the closest published design [Nystrup, Kolm
& Lindström 2020, PR, study-verified].

### C. Mechanism
Clustering (§4) makes a smoothed volatility level persistent, and its percentile inherits the persistence. Intraday,
a raw percentile also inherits the clock's daily cycle, which looks like persistence but is time of day.

### D. Mathematics
- Hys-B [MATH F-18]: enter C at π ≤ 15, leave at π > 35; enter E at π ≥ 85, leave at π < 65; dwell 10, so the
  shortest completed run is 11 bars. Hys-A (20/30, 80/70, dwell 5) is an input.
- The cone tercile g [MATH F-19] has **no hysteresis**: g = 0, 1, 2 at ψ cuts 33.33 / 66.67.
- The atlas alternative (#4): z of ln(L_f/L_s) on the deseasonalised GK+gap level, enter ±0.43, leave ±0.30, dwell 3
  [atlas 09 V-axis entry; VP DEV-11].

### E. Data
E4 (1h CME 13 months, 5m CME one quarter, BTC 8 years; shuffle and direction-randomised nulls); [VR1] (§10).

### F. Implementation
M09 computes π (π_ds ≤ 1h, π_raw above), Hys-B and g. M16 builds the label. The V check reads vState. E14 P4
parity-tested Hys-B with 0 mismatches in PineTS; TradingView NOT RUN [LEDGER row 97; ARCH §6.3].

### G. Reliability
**Persistence and information** [E4 §5.1, R10.2; table in KB12 §6 G]:
- ATR states persist 1.6-3.9× longer than shuffled data (Hys-B on 1h 1.4×); the deseasonalised state 2.5-2.7×.
- Hys-B makes 17-22 switches per 1,000 bars on 5m/BTC, half the rate of raw 20/80 cuts. It keeps only 0.30-0.72 of
  the raw state's absolute-range R² on 5m and 0.41-0.55 on BTC: stability is bought with information (on 5m, per
  E4's test T1, that information is time of day).
- Information beyond time of day: ≈ 0 everywhere except 1h at H = 20 (+0.043 [0.000, 0.081] ATR, +0.035
  [0.008, 0.060] RV; Holm 0.27 and 0.06: not significant). The continuous percentile beats the 3-state label.

**The three engine states side by side [VR1, §10]** (L2):

| Dataset | η² π_ds | η² ψ | ρ(π_ds, ψ) | vState switches / 1,000 | g switches / 1,000 | P(g = 2 \| E) | P(g = 0 \| E) |
|---|---|---|---|---|---|---|---|
| ES 5m | 0.007 | 0.580 | 0.59 | 18.8 | 41.2 | 0.55 | 0.11 |
| NQ 5m (NQL) | 0.009 | 0.738 | 0.42 | 22.6 | 34.4 | 0.50 | 0.15 |
| CL 5m | 0.024 | 0.429 | 0.74 | 21.2 | 49.8 | 0.78 | 0.06 |
| GC 5m | 0.023 | 0.243 | 0.81 | 20.1 | 50.4 | 0.78 | 0.01 |
| ES 1h | 0.000 | 0.077 | 0.74 | 19.8 | 76.2 | 0.70 | 0.09 |
| NQ 1h (NQL) | 0.000 | 0.159 | 0.76 | 19.4 | 93.1 | 0.75 | 0.04 |
| BTC 1h | 0.000 | 0.006 | 0.82 | 21.5 | 67.7 | 0.77 | 0.04 |
| Constant-volatility walk | 0.005 | 0.018 | 0.97 | 53.9 | 213.7 | 0.84 | 0.03 |
| Clock-only walk | 0.009 | 0.944 | 0.17 | 53.7 | 40.4 | 0.38 | 0.30 |

Reading (L2 numbers, L4 interpretation):
1. The deseasonalisation works as designed: π_ds carries < 3% time of day even where the raw objects carry 24-74%.
   On the pure-clock control it removes 94% → 0.9%.
2. Real data switch vState 2.4-2.9× less often than a constant-volatility walk (19-23 against 54 per 1,000 bars).
   That gap is clustering; it matches E4's persistence ratios.
3. On CME 5m the two states are different objects. Index-futures EXPANDED bars sit in the lowest cone tercile 11-15%
   of the time. The pure-clock walk reproduces this pattern (30%), so the cause is the clock in ψ.
4. g churns 1.5-4.8× as often as vState because it has no hysteresis. Its churn is still well below the
   constant-volatility walk's 214, so it is not pure noise.

### H. Failure
- A raw percentile on intraday data is largely the clock: in E4's test T1, 6 of 8 intraday cells were seasonal
  (every 5m cell, and 1h at H = 60) [E4 R10.2].
- A 500-bar window is 1.7 days on 5m CME and about 5 weeks on 1h, so the same label means different things per TF
  [KB12 §6 H].
- Percentile thresholds fix the state shares by construction: EXPANDED holds 23-28% of post-warm-up bars on every
  dataset in [VR1], including both synthetic walks (24.7% and 24.3%). A quiet market still has an EXPANDED quarter;
  "EXPANDED" means "top of this chart's own 500-bar distribution", never "volatile in absolute terms". [L2]
- The seven spec states would cut the same continuous π more finely. E4 found the continuous value more informative
  than any discretisation, so finer labels add display detail, not information (D7, §13).

### I. Validation
[VP RT-1] / VOL-X11 (Hys-B against the z-axis on persistence and reach-level information, reporting each rule's state
shares; DEV-11 fixes the dwell-3 rule as documented); VP-D10 (warm-up); VP-D4 (cone coverage by tercile).

### J. APEX integration
**M09** → **M16** (label), **M23** (V check: EXPANDED and WARMUP block markers), **M20** (g keys the rings),
**M21** (clause (e) reads g [ARCH R-89]), **M20/FQS** (Q_reg from gAge [ARCH R-86]). CONTEXT-ONLY as a label; the
continuous π feeds audits [LEDGER row 97]. C-01 resolved in favour of E4 Hys-B.

### K. Sources
[E4 §5.1, §6.1, R10.2]; [MATH F-16 to F-19, F-43]; [ARCH §6.3, R-28, R-32, R-73, R-86, R-87, R-89]; [LEDGER rows 97,
98, 102, 106, C-01]; [atlas 09 #4, V-axis entry]; [VP RT-1, DEV-11]; [KB12 §6]; **[VR1]**; Hamilton (1989),
Nystrup, Kolm & Lindström (2020) [PR].

---

## 6. T5 · Shocks, abnormal moves and the shock → normalisation transition

### A. Concept
A bar whose range is extreme relative to recent bars: news, a liquidation cascade, a stop run, or a data error.
Spec ∞ §10 (jumps, heavy tails, tail risk) and §13.2 ("volatility shock to normalization"). [L3 event]

### B. Foundation
Fat tails and jumps are standard. After scheduled announcements variance stays far above normal for about 15 minutes
and elevated for hours [Ederington & Lee 1993, PR, study-verified via atlas 09].

### C. Mechanism
A shock raises the next bars' variance (clustering) and inflates ATR14 for about its mean age of 13 bars, so a cone
built from ATR-scaled residuals is too narrow right after it [KB12 §8 C]. Normalisation is the decay of that excess.
With long memory (FIGARCH d 0.31-0.54 [KB17 §5]) the decay has no single half-life. [L4]

### D. Mathematics
- Engine [MATH F-20]: shock_t = TR_t ≥ 3·A_{t−1}; the V check fails while shockAge < ⌈H/4⌉ (5 bars at H = 20, 15 at
  H = 60). A not-evaluable test (TR or A[1] na) fails; "no shock on record" passes [ARCH R-86].
- Atlas: deseasonalise first, then a robust log-TR z against an adaptive Z* (99.5th percentile over 2,000 bars,
  floored at 3) [atlas 09 abnormal-move entry]. Not shipped (D4).
- Normalisation as a quantity: KB17 §5 J proposes the ratio of the fast to the slow *deseasonalised* level, L_f/L_s,
  as the measurable state, with any expansion/normalisation thresholds in M16 to be calibrated and tested (TS-V7). The
  engine has no shock-to-normal label. Its closest object is lvr = ln(A/Ā), with u giving the expected average over
  the horizon (§3). lvr is raw, not deseasonalised: on CME 5m 35-77% of its variance is time of day [VR1], so as a
  transition variable it mixes the session's own decay after the open with the decay after a shock (D14, §13).

### E. Data
Atlas R6-T2/T7; E17 B3 (cone coverage after shocks by TF); [V1-chk] on eight datasets and two synthetic walks;
[VR1] (§10).

### F. Implementation
M09 exports shock, shockAge and a validity flag; M16 appends "abnormal"; M23 applies the window; markers already
shown are not withdrawn on a shock [KB12 §8 F].

### G. Reliability
| Result | Tag | Level |
|---|---|---|
| Deseasonalised log z ≥ 3 on 0.67-1.09% of 5m bars vs 0.10% on a Gaussian walk | [atlas 09 abnormal-move entry] | L2 |
| Forward 12-bar range after linear z ≥ 4: +15 to +36% (5m), +3 to +12% (1H), +15% (BTC). The shuffle null reproduces it: this is clustering | [atlas 09; KB12 §8 G] | L2 |
| Mean 12-bar move in the shock direction: 5m +0.16 ± 0.06, 1H −0.27 ± 0.07, BTC +0.21 ± 0.06 ATR. Opposite signs on 5m and 1H index futures in the same months | [atlas 09; KB12 §8 G] | L2 |
| Re-anchored cones under-cover after a shock: −11 pp (15m) and −3 pp (5m) at H = 60; −17 / −9 / −6 / −1 pp (15m / 5m / 1m / 1h) at H = 20. ⌈H/4⌉ is a suggested minimum, not a measured duration | [E17 B3, B4 via MATH F-20] | L2 |
| Raw-rule firing: 11.0 (ES 5m) to 28.7 (NQ 1h) per 1,000 bars; 0.06 on a constant-volatility walk; 4.2 on a clock-only walk, 71% of those at 09:30; 23-32% of index-futures 5m shocks in the 09:30 slot (2.1-2.2% of bars) | [V1-chk] | L2 |
| **[VR1]** Shock window share at H = 60: 13.6-15.5% of 5m bars, 27-33% of 1h bars; 18-36% of EXPANDED bars are also inside a shock window | §10 | L2 |

### H. Failure
- A roll, a spliced contract or a bad print looks like a shock; M01's GAP flag must run first.
- On CME the 09:30 cash open and the 18:00 reopen fire the raw rule on ordinary days [V1-chk].
- The 1h window rests on the weakest evidence: −1 pp under-coverage at 1h H = 20 and none at 1h H = 60 (+0.3 pp, the
  re-anchored cone covered slightly better after shocks [E17 B3]), yet the H = 60 window removes about a third of 1h
  bars [KB12 §8 G item 5; VR1].
- The direction of a shock is not stable: same months, opposite signs on 5m and 1h. No directional use is defensible.

### I. Validation
VOL-X5 (atlas 09 §8; direction and magnitude with the documented definition). KB12 §14 Q3 proposes the missing test:
which rule, raw or deseasonalised, better predicts cone under-coverage by TF and H on fresh data.

### J. APEX integration
**M09** (shock, shockAge, validity flag) → **M16** ("abnormal"), **M20** (cone status), **M23** (V check), **M26**
(chips). CONTEXT-ONLY [LEDGER row 101]: blocks new markers for ⌈H/4⌉ bars and never sets direction. It widens
nothing: the cone re-anchors and the shock is a reason code only [ARCH §12.2 V check, §9.5 withdrawal table]. LEDGER
row 101's note "widens the cone and feeds tradeability" is superseded on this point (D15, §13).

### K. Sources
[MATH F-20]; [ARCH §12.2, R-86]; [E17 B3, B4]; [atlas 09 abnormal-move entry, R6-T2, R6-T7]; [LEDGER row 101];
[KB12 §8]; [KB17 §5]; **[V1-chk]**; **[VR1]**; Ederington & Lee (1993) [PR].

---

## 7. T6 · Compression, expansion and breakouts (compression → expansion; expansion → exhaustion)

### A. Concept
"Volatility compresses before it expands." Squeeze, NR7, Bollinger bandwidth (BBW) and low ATR percentile are used to
anticipate a breakout and, in some schools, its direction. Spec ∞ §13.2 lists compression → expansion and
expansion → exhaustion. [L5 as a forecasting claim]

### B. Foundation
Practitioner sources: Crabel (1990) NR7 [PH, study-verified]; Bollinger bands and the TTM squeeze [PH; the squeeze's
original specification is unverified, atlas 09 §9]; Bulkowski NR7 statistics [PH, study-verified].

### C. Mechanism
Mean reversion of volatility guarantees that compressed periods are followed, on average, by larger ranges. That
follows from clustering plus mean reversion, and a random walk with the same unit shows it too. It says nothing about
direction. [L4]

### D. Mathematics
Squeeze ⇔ σ_close/ATR below a threshold; BBW carries a trend term in a trending window [atlas 09 NR7/BBW/TTM entry].
The test statistic: forward range in ATR14 units after compression vs after expansion, against the same ratio on a
random walk.

### E. Data
Atlas R6-T7 (documented states, three units); E4 R3 (fail-vs-extension mirror with a sign-flip null).

### F. Implementation
None in the engine. The TTM "squeeze-off" alert is OPTIONAL-OFF [KB12 §0].

### G. Reliability
- Compression → expansion range ratios 1.10-1.18 in ATR14 units equal the random-walk 1.13 [atlas 09 R6-T7; KB12
  §0 item 6]. [L2]
- No OOS difference in breakout failure or follow-through by prior compression or extension [E4 R3]. [L2]
- BBW-based states are barely more persistent than shuffled data (1h dwell 16.0 vs a null of 15.3) and carry the least
  information of the state definitions tested [E4 R1, §6.1]. [L2]
- BTC: 20-bar breakouts fail more often than they extend in every volatility state. One asset, so a context note at
  most [E4 §6.5]. [L2]
- Expansion → exhaustion: no test in the atlas, the experiments or KB17. [—]

### H. Failure
Reading a compressed state as "a breakout is due" mistakes mean reversion of volatility for a directional signal.
BBW confounds trend with volatility.

### I. Validation
None scheduled. The expansion → exhaustion transition is listed as untested (U12).

### J. APEX integration
**Not used**, because the effect is the random-walk ratio and E4 R3 found no OOS difference. No compression bonus or
extension penalty in M17; BBW, NR7 and squeeze EXCLUDE [LEDGER rows 99-100]. COMPRESSED is shown in the M16 label
only.

### K. Sources
[atlas 09 NR7/BBW/TTM and breakout entries, R6-T7]; [E4 R1, R3, §6.5]; [LEDGER rows 99, 100]; [KB12 §7]; Crabel
(1990), Bulkowski [PH].

---

## 8. T7 · Trend/range classification and trend ↔ range transitions (spec ∞ §13, §13.1, §13.2)

### A. Concept
Label the market as trending or ranging, usually to switch between momentum and mean-reversion logic. Measures named
by the spec: trend slope, price persistence, ADX, range efficiency (ER), autocorrelation, directional consistency.
[L4 label]

### B. Foundation
Kaufman efficiency ratio [PH, study-verified]; Wilder's ADX/DMI (1978) [EDU]; Dreiss Choppiness Index [PH,
study-verified]; variance ratio [Lo & MacKinlay 1988, PR, study-verified]. Trend-following literature: fast trend
signals lost most of their Sharpe after 2009 on small-tick contracts [Kurth, Eisler, Rej & Bouchaud 2026, PRE,
study-verified via atlas 10; source-opened 2026-12-17: Table 1 gives Sharpe 0.84 → 0.12 at τ = 5 days between
1995-2009 and 2009-2025]; on futures, weak trends persist and strong trends revert over hours to years, while
below about 15-30 minutes weak trends revert, with small coefficients [Safari & Schmidhuber 2025, *Physica A* 675, PR,
journal record publisher-verified 2026-12-17; finding study-verified via atlas 10 from the arXiv version]. The LeBaron
effect: serial correlation falls as predictable volatility rises
[LeBaron 1992; Campbell, Grossman & Wang 1993; PR, study-verified via atlas 10].

### C. Mechanism
A trend measure computed over n bars is persistent because consecutive windows share n − 1 bars, and smoothing adds
more persistence (ADX smooths twice). On a driftless walk such a label still dwells and still crosses thresholds.
Unless the market's future returns depend on the label, the label describes the past window only. [L4]

### D. Mathematics
- ER_n = |C_t − C_{t−n}| / Σ|ΔC| [spec ∞ §13.1; MATH F-21].
- Random-walk noise floor: θ_n(α) = z_{1−α/2}·√(π/(2n)); θ_20(10%) = 0.46 [atlas 09 ER entry]. That is the source of
  ledger row 93's absolute 0.46/0.36.
- Engine (F-21): 500-bar percentile of ER20; TREND enter > 70, exit < 60; RANGE enter < 30, exit > 40; else
  TRANSITION; dwell 5. ER = 0 when the denominator is 0; erPct is na until bar 520 [ARCH R-80].
- VR(q) and its robust z* [atlas 10 VR entry].

### E. Data
E4 R5 (1h CME, 5m CME, BTC; 20 sign-flip seeds; Holm over 18); E9 (15 datasets, 22 features, 240 regime tests);
atlas 10 R6-T4/T5; quant_regime lens.

### F. Implementation
M08 computes ER20 and trState. M16 shows it in the label. Directional weight 0 [ARCH §7.5].

### G. Reliability
**Noise floors on a random walk** [atlas 10; study: quant_regime §0] (L2):

| Measure | Random-walk behaviour |
|---|---|
| ER20 | ≥ 0.40 on 15.7% of bars; corr(ER20(t), ER20(t + 20)) −0.04 to +0.01 |
| ADX14 | ≥ 25 on 38% of bars, mean 24.1; corr ≈ 0.22 over 28 bars from double smoothing. As a gate on the draw vector, ADX ≥ 25 costs 2.5-3.5 pp |
| Rolling VR-Hurst | SD 0.069; > 0.55 on 12-16% of bars; next-window correlation ≈ 0 |

**Label persistence vs the sign-flip null** [E4 R5] (L2):

| Classifier | Dwell real (null) | Switches / 1,000 real (null) |
|---|---|---|
| ER20 hysteresis | 8.6-9.1 (8.7-9.2) | 110-116 (108-115) |
| ADX14 hysteresis | 19.1-20.3 (19.4-20.1) | 49-52 (50-51) |
| VR(4, 96) hysteresis | 24.7-27.5 (26.8-27.8) | 36-41 (36-37) |

**Conditioning** (L2):
- TREND − RANGE momentum outcome: no cell passes Holm with IS agreement [E4 R5].
- CME 1h at h = 60 goes the opposite way OOS: −0.99 (ER) and −1.13 (ADX) ATR, Holm 0.40 / 0.20 [E4 R5].
- BTC ER is a near-miss: +0.35 [+0.09, +0.60] at h20 and +0.82 [+0.27, +1.38] at h60, Holm 0.11 / 0.06. It is
  positive in 7 of 9 years and negative in 2018 and 2022 [E4 R5].
- E9: 22 trend/momentum features hold ≈ 2.6 effective dimensions; 0 of 38 signals useful at H = 20 and at H = 60;
  5 Holm-significant regime differences in 240 tests, the chance level; 10 classic votes are worth N_eff ≈ 1.9-2.0
  [E9 summary]. [L2]

**Persistence in returns, not labels** (L2):
- BTC 1H variance ratios 0.967 / 0.920 / 0.888 / 0.887 (z* −3.1 to −4.1): significant mean reversion at 1-16 hours;
  runs z +21.1 [atlas 10 VR and runs entries].
- Lag-1 return autocorrelation |ρ1| ≤ 0.042 on intraday CME [KB17 §0 item 2].
- Short-horizon reversion is real on BTC returns, yet no trend *label* exploits it out of sample.

### H. Failure
- Treating ADX ≥ 25 or ER ≥ 0.4 as "trending" labels a large share of random-walk bars as trends.
- Hysteresis lengthens dwell equally on real and randomised data, so a stable-looking label proves nothing [E4 R5].
- Trend ↔ range *transitions* inherit the problem: if the states are window mechanics, their transitions are too.
  Spec ∞ §13.2 asks to test transition identification separately; E4 R5 tested transition states with the same null
  and found the same result.

### I. Validation
None beyond E4/E9 in v1. The BTC ER lean is a candidate for a fresh-data replication (U8).

### J. APEX integration
**M08** (ER20, trState: descriptive, weight 0) → **M16** label. Not used to switch logic, weight anything, or gate
anything [LEDGER rows 93, 102, 103]. ADX, CHOP, Hurst/VR labels and HMM are **not used**, because they are
indistinguishable from their nulls [LEDGER rows 102, 106].

### K. Sources
[E4 R5, §6.5]; [E9 summary, R10]; [atlas 10 ADX, VR, runs, ER entries]; [atlas 09 ER entry]; [study: quant_regime §0];
[KB17 §0, §10]; [MATH F-21, AI-15]; [ARCH §7.5, R-80]; [LEDGER rows 93, 102, 103, 106]; Lo & MacKinlay (1988),
LeBaron (1992), Campbell, Grossman & Wang (1993), Safari & Schmidhuber (2025) [PR]; Kurth et al. (2026) [PRE];
Kaufman, Wilder, Dreiss [PH/EDU].

---

## 9. T8 · The M16 Regime Engine against spec ∞ §13; regime-conditional statistics (spec ∞ §10.1)

### A. Concept
Spec ∞ §13 asks for a standalone regime engine with ten categories, each with entry, persistence and exit conditions,
a confidence and an invalidation. §10.1 asks to track model performance by regime and not to describe all conditions
with one historical average. §9.3 asks to condition the forward distribution on regime, recent volatility, trend,
momentum, session and horizon.

### B. Foundation
Rows 5-7 and 13 of §0: only the volatility level survives its null. Regime-conditional *reporting* is cheap and
honest; regime-conditional *weighting* needs evidence the experiments did not find.

### C. Mechanism
Regime conditioning can help in two ways. It can correct a biased unit, as with the state bias of the ATR14 prior
(§3). Or it can switch the sign of a signal, which E4 R5 and E9 did not find. The first is available; the second is
not.

### D. Mathematics
**The spec's ten categories mapped onto engine objects** (L4 mapping; evidence in the right-hand column):

| Spec ∞ §13 category | Engine object | Entry / persistence / exit | Confidence, invalidation | Evidence for the mapping |
|---|---|---|---|---|
| 1-4 strong / weak bullish / bearish trend | none. trState is direction-free and weight 0 | — | — | A direction claim needs a directional edge: E9 0/38, E4 R5 not supported, ARCH §7.5 all directional weights 0 |
| 5 Balanced range | trState RANGE (ER20 percentile < 30, exit > 40, dwell 5) | F-21 | none; the exit threshold is the only invalidation | descriptive only [E4 R5] |
| 6 Volatility compression | vState COMPRESSED (π ≤ 15, exit > 35, dwell 10) | F-18 | none | persistence real, information ≈ 0 beyond the clock [E4] |
| 7 Volatility expansion | vState EXPANDED (π ≥ 85, exit < 65, dwell 10) | F-18 | none; blocks markers | reach prior worst-calibrated here [E4 §6.2] |
| 8 Transitional market | trState TRANSITION; continuously, lvr ≠ 0 | F-21; F-03 | none | lvr carries the expected decay (§3) |
| 9 Reversal candidate | none | — | — | RSI divergence 0/12 [E9]; momentum change has no OOS sign [E9]; no transition test passed [E4 R5] |
| 10 Unstable or abnormal | "abnormal" (shock within ⌈H/4⌉) | F-20 | none; blocks markers | under-coverage after shocks [E17 B3] |

No category carries a calibrated confidence. A confidence for a label that adds no forecasting information would be
a number without a referent, so its absence follows ARCH §7 (every displayed number is typed K1-K4 or R, with its
evidence level).

### E. Data
E4 R2 (state-conditional calibration); E9 (240 regime tests); E15 (feature-group ablation); quant_regime lens.

### F. Implementation
M16 composes the label "<state> · <trend> · abnormal" from M09 and M08, emits a regime-change event that ignores
WARMUP, and gives Q_reg to FQS. M10 is not in the label [ARCH R-86]. Phase 6 reports trading and forecast metrics by
Hys-B regime, session, instrument and year [VP §3.7], and E4 §6.2 asks for calibration audits split by state.

### G. Reliability
- State-conditional calibration bias exists and is ±4-8 pp with the ATR14 unit; a single marginal reliability
  diagram hides it [E4 §6.2]. (L2)
- Regime rows on top of the blended unit are worth ≤ 0.3% log loss; on 5m a clock-only surface matches or beats them
  (0.5390 vs 0.5430 at H = 20) [E4 §6.2 R10]. (L2)
- No regime gives a momentum factor a reliable sign [E9]. (L2)

### H. Failure
- A ten-state engine with confidence numbers would display L4 labels as if they forecast. The evidence says they do
  not.
- Splitting a calibration ledger by state multiplies the samples needed: E4's online regime split needs about 3× the
  samples per cell [E4 §5.4 item 6].

### I. Validation
VP §3.7 (metrics by regime); VP-D4 (cone coverage by tercile); E4 §6.2 (state-split calibration audit).

### J. APEX integration
**M16** is descriptive: label, change event, Q_reg. It has no confidence and no weights. Regime-adaptive weights are
EXCLUDE [LEDGER row 103]; trend/range labels are CONTEXT-ONLY [LEDGER row 102]. **M10** does not feed the regime:
volume has weight 0 [ARCH §7.5; E10], and the spec's "low-volume period" (§10.1) is covered only by M12's THIN window
and M10's THIN readout.

### K. Sources
[ARCH §7, §7.5, §3.1 row 16, R-86]; [E4 §5.4, §6.2, R5]; [E9 summary]; [VP §3.7, VP-D4]; [LEDGER rows 102, 103, 106].

---

## 10. Check VR1: the engine's three volatility-state objects

**Question.** The engine keeps three volatility states (§1). How much of each is time of day; how closely do they
agree; how often does each change; and how many bars does volatility alone remove from marker eligibility? No outcome
is used and nothing is fitted. All results are descriptive. [L2]

**What was run.** From the repository root:
```
python3 -I \
    apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/vr1_vol_state_objects.py \
    > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/vr1_vol_state_objects.out.txt
```
Code: `checks/vr1_vol_state_objects.py`; output: `checks/vr1_vol_state_objects.out.txt` (seed 20261211; about 3 s).
Data come from `apexdata.load(symbol, tf)` as stored (git-ignored; no clean, no roll repair), as in [V1-chk].

**Method.** Variables follow MATH exactly:
- TR (F-01), A and Ā as SMA-seeded RMA (F-02), lvr (F-03);
- π_raw (F-16) and ψ → g (F-19) with Pine `percentrank` semantics (share of the previous 500 values ≤ the current
  one; na if any is na);
- π_ds (F-17): per (home-zone date, 30-minute slot; 60-minute on 1h) occurrence the mean TR; the slot mean over the
  previous min(n, 20) occurrences; ratio 1.0 if n < 5 or m ≤ 0; RMA14; percentrank 500. The WARMUP latch: every one
  of the last 500 bars read a slot with ≥ 5 sessions [ARCH R-32];
- Hys-B (F-18) on π_ds masked until the latch; shock and shockAge (F-20); gAge with 0 on the change bar [ARCH R-86].

Home zone: New York for the CME series, UTC for BTC. Statistics use post-warm-up bars only.

Metrics:
- η² = 1 − within-slot SS / total SS over the slots;
- Spearman rank correlations;
- the vState × g cross-tab;
- switches per 1,000 bars;
- the share of bars with gAge < ⌈H/6⌉ (Q_reg = 0.8);
- the V-check volatility blocks at H = 60 (EXPANDED; shockAge < 15; their union);
- for CME, the share of bars in 09:30-16:00 New York on weekdays (the equity cash session, used for all four roots).

Controls on ES 5m timestamps, with OHLC from 12 Brownian sub-steps per bar: a constant-volatility walk, and the same
walk scaled by ES 5m's median-TR slot profile (clock only, no clustering).

**Self-tests (printed, all PASS).** Pine percentrank on a 4-value window; the RMA SMA seed; MATH EX-16 (a 4-bar burst
to π = 90 inside the first dwell is ignored; π = 10 enters C at bar 11); an 11-bar minimum run; shockAge and gAge
zero on the event bar.

**Simplifications against the built engine.** Slot tables are written from bar 0, not bar 13. Floats are compared raw,
without tv9 [ARCH R-72]. There is no dataOK or engine-bar gating. The latch bars (1,861-1,879 on 5m; 614-619 on 1h)
agree with MATH AI-5 (1,894 and 629, which count from bar 13) to within 33 bars, which suggests the slot logic matches
F-17.

**Results** (full tables in the output file):

| Dataset (bars after warm-up) | η² π_ds / π_raw / ψ / lvr | ρ(π_ds, ψ) / ρ(ψ, lvr) | Share C / N / E | Opposite share¹ | Q_reg = 0.8 at H = 20 / 60 | Blocked at H = 60: E / shock / union | Cash-session share: all / g = 2 / E |
|---|---|---|---|---|---|---|---|
| ES 5m (14,912) | 0.007 / 0.587 / 0.580 / 0.641 | 0.59 / 0.91 | 0.29 / 0.45 / 0.26 | 0.061 | 0.13 / 0.27 | 0.26 / 0.14 / 0.35 | 0.28 / 0.69 / 0.28 |
| NQ 5m (207,873) | 0.009 / 0.741 / 0.738 / 0.774 | 0.42 / 0.92 | 0.28 / 0.47 / 0.25 | 0.091 | 0.11 / 0.24 | 0.25 / 0.14 / 0.34 | 0.28 / 0.76 / 0.30 |
| CL 5m (14,730) | 0.024 / 0.426 / 0.429 / 0.457 | 0.74 / 0.89 | 0.30 / 0.47 / 0.23 | 0.030 | 0.16 / 0.32 | 0.23 / 0.16 / 0.32 | 0.29 / 0.53 / 0.35 |
| GC 5m (11,139) | 0.023 / 0.251 / 0.243 / 0.352 | 0.81 / 0.86 | 0.29 / 0.44 / 0.27 | 0.018 | 0.16 / 0.32 | 0.27 / 0.15 / 0.35 | 0.28 / 0.48 / 0.35 |
| ES 1h (5,656) | 0.000 / 0.083 / 0.077 / 0.125 | 0.74 / 0.89 | 0.26 / 0.46 / 0.28 | 0.029 | 0.26 / 0.50 | 0.28 / 0.33 / 0.51 | 0.26 / 0.33 / 0.26 |
| NQ 1h (16,874) | 0.000 / 0.168 / 0.159 / 0.218 | 0.76 / 0.89 | 0.27 / 0.46 / 0.28 | 0.022 | 0.32 / 0.60 | 0.28 / 0.33 / 0.51 | 0.26 / 0.38 / 0.26 |
| BTC 1h (129,587) | 0.000 / 0.006 / 0.006 / 0.007 | 0.82 / 0.83 | 0.27 / 0.45 / 0.28 | 0.016 | 0.22 / 0.41 | 0.28 / 0.27 / 0.46 | — |
| Constant-volatility walk | 0.005 / 0.018 / 0.018 / 0.021 | 0.97 / 0.95 | 0.24 / 0.51 / 0.25 | 0.016 | 0.54 / 0.78 | 0.25 / 0.00 / 0.25 | 0.28 / 0.28 / 0.28 |
| Clock-only walk | 0.009 / 0.944 / 0.944 / 0.949 | 0.17 / 0.95 | 0.23 / 0.52 / 0.24 | 0.150 | 0.12 / 0.24 | 0.24 / 0.05 / 0.28 | 0.28 / 0.79 / 0.28 |

¹ P(EXPANDED and g = 0) + P(COMPRESSED and g = 2).

**Reading** (L2 for the numbers, L4 where marked):
1. **Deseasonalisation works.** π_ds carries ≤ 2.4% time of day everywhere. π_raw, ψ and lvr carry 24-77% on CME
   5m, 8-22% on CME 1h and < 1% on BTC 1h. The two controls bracket this: 2% without a clock, 94-95% with a clock and
   nothing else.
2. **The cone tercile is largely a session indicator on ES and NQ 5m.** 69-76% of g = 2 bars fall in the cash session,
   against 28% of all bars and 28-30% of EXPANDED bars. vState EXPANDED is distributed over the day like the bars
   themselves. The cone's ring choice (M20), Q_reg (FQS) and calibration clause (e) (M21) are therefore keyed,
   intraday, mostly by time of day, while the marker gate (M23) and the label (M16) are not. [L4]
3. **lvr is largely clock on CME 5m** (η² 0.64 ES, 0.77 NQ, 0.46 CL, 0.35 GC). On CME, ψ and lvr rank-correlate
   0.86-0.92: both are raw fast-volatility readings. See §3 H for what this implies for the RESEARCH prior cell. [L4]
4. **Volatility-only marker budget.** At H = 60, EXPANDED and the shock window together keep 32-35% of 5m bars and
   45-51% of 1h bars from carrying a marker, before any other check. EXPANDED alone is about a quarter on every
   dataset, including both synthetic walks, because percentile thresholds fix the share. The shock window adds
   13.6-15.5 points on 5m and 27-33 on 1h. It agrees with [V1-chk]'s 13.5-16% (5m) and 27-33% (1h) on overlapping
   samples.
5. **g's churn makes Q_reg = 0.8 common.** g changes 34-50 times per 1,000 bars on 5m and 68-93 on 1h, so FQS carries
   the 0.8 factor on 24-32% of 5m bars and 41-60% of 1h bars at H = 60. On the constant-volatility walk it is 78%.
   Part of that factor marks a real change of regime; part marks ψ hovering at a cut. VR1 cannot separate the two.
6. **What VR1 does not show.** It measures no outcome. It cannot say whether the raw tercile or the deseasonalised
   state is the better cone key, whether the EXPANDED block improves anything with the shipped prior, or whether a
   hysteresis on g would help. Those are U4-U6 in §14.

**Limitations.**
- ES, CL and GC 5m cover one 2026 quarter; ES 1h one year; BTC 1h starts in 2012, an illiquid era.
- 15m was not run, so the RESEARCH cell's own TF (≤ 15m) is bracketed by 5m and 1h, not measured.
- Data are as stored: roll days and holes are included. That can add shocks, not a clock pattern.
- The cash-session window is the equity session for all four roots; CL and GC have different pit hours, so their
  shares are a rough guide.

---

## 11. Decisions for APEX

Every row restates a decision already taken in ARCH, MATH or the ledger, with the evidence that supports it. This
document changes no decision. Rows 14-16 are reporting recommendations for Phase 6 that change no engine output.

| # | Decision | Module | Status | Evidence |
|---|---|---|---|---|
| 1 | TR and Wilder ATR14 / ATR100 are the base estimators; every distance is in ATR14 units | M02 | CORE | atlas 09 R6-T1; LEDGER rows 7-8 |
| 2 | lvr and the blended unit u = √(A·Ā); u keys the E4 surface; β3·lvr only in the RESEARCH prior cell | M02 → M17 | CORE (lvr term RESEARCH) | E4 §6.2; quant_regime §0; ARCH §8.2, A-9; LEDGER row 9 |
| 3 | No separate clock factor in the reach level | M17 | OFF | ARCH A-8 (E15 D3.3 "not deployable"; no frozen κ) |
| 4 | Deseasonalised percentile π_ds on charts ≤ 1h; π_raw above 1h or without a template | M09 | CORE | E4 §6.1 + R10.2; MATH F-16, F-17; ARCH R-28 |
| 5 | Hys-B (15/35, 85/65, dwell 10); Hys-A as an input | M09 | CORE (label CONTEXT-ONLY) | E4 §5.1, §6.1; E14 P4; LEDGER row 97; C-01 |
| 6 | The label gates exactly one thing: no marker in EXPANDED or WARMUP; quantitative consumers read the continuous π | M23 | CORE | E4 §6.2; MATH F-18; ARCH §12.2 |
| 7 | The cone tercile g from the raw percentile of A/C, keyed at the origin; no hysteresis | M09 → M20, M21 | CORE | E1 §11.4; E17 A3; MATH F-19; ARCH R-87, R-89 |
| 8 | Shock TR ≥ 3·A[1]; V check fails while shockAge < ⌈H/4⌉ or the test is not evaluable | M09 → M23 | CONTEXT-ONLY | E17 B3, B4; MATH F-20; ARCH R-86; LEDGER row 101 |
| 9 | ER20 trend state, percentile hysteresis, weight 0, descriptive | M08 → M16 | CONTEXT-ONLY | E4 R5, §6.5; MATH F-21 (AI-15) |
| 10 | M16: descriptive label "<state> · <trend> · abnormal", change event, Q_reg; no confidence; M10 not in the label | M16 | CONTEXT-ONLY | ARCH R-86; LEDGER rows 102-103 |
| 11 | No GARCH, HMM, Markov switching, ADX/CHOP/Hurst regime, BBW/NR7 compression or breakout bonus | — | EXCLUDE | K1-T6; E4 R1, R3, R5; LEDGER rows 99, 100, 104, 106 |
| 12 | GK+gap level, IV blend, TTM squeeze-off alert, vol-of-vol | — | OPTIONAL-OFF / RESEARCH | LEDGER rows 99, 104, 107 |
| 13 | No regime-adaptive weights; every directional weight 0 | M15, M17, M18 | EXCLUDE | E9 (5/240 = chance); ARCH §7.5; LEDGER row 103 |
| 14 | *Reporting:* show the volatility-only block budget (EXPANDED, shock window, union) per TF and H next to marker rates | VP-D11 / P6-M2 report | recommendation | [VR1] Q4: 32-35% (5m), 45-51% (1h) at H = 60 |
| 15 | *Reporting:* split the calibration audit of the **shipped** prior by vState and by g, separately for the RESEARCH cell and p₀ | VP §3.7, VP-D4 | recommendation | E4 §6.2 (±4-8 pp state bias with ATR14); [VR1] (vState and g are different states intraday) |
| 16 | *Reporting:* report cone coverage by origin time-of-day slot on CME 5m-1h, beside the tercile split | VP-D4 | recommendation | ARCH A-44; [VR1] reading 2; KB12 §14 Q4 |

---

## 12. Cross-module consequences worth stating

- **The V check's two parts measure different things on CME intraday charts.** EXPANDED (deseasonalised) means
  "unusually volatile for this time of day". The raw shock rule fires partly *because of* the time of day (09:30,
  18:00 reopen) [V1-chk]. Neither choice is wrong. The E17 B3 under-coverage was measured with the raw rule against a
  cone without a clock, so the raw rule's clock content may be doing useful work [KB12 §8 G item 5]. But a reader of
  N5 ("volatility expanded") and N6 ("shock 7 bars ago") should know the first is clock-adjusted and the second is
  not. [L4]
- **The cone and the gate condition on different states.** A bar can be COMPRESSED for its slot and in the top raw
  tercile (a quiet cash session). It then passes the V check while its cone draws from the g = 2 ring. The reverse
  also happens: EXPANDED for its slot but in the lowest raw tercile (a busy overnight hour). Mismatched bars of
  either kind are 1.6-9.1% of post-warm-up bars on the real datasets ("opposite share", §10). [L2]
- **A quarter of bars are EXPANDED by construction.** Spec ∞ §9.1's "extreme" would be a narrower state. The engine's
  EXPANDED is the top of the chart's own 500-bar distribution, whatever its absolute level. [L2]

---

## 13. Disagreements

The architecture governs the engine; MATH governs formulas; ARCH §20 supersedes the ledger. A later ruling governs
an earlier text.

| # | Topic | Source A says | ARCH / MATH says | Governs | Note |
|---|---|---|---|---|---|
| D1 | The volatility unit | Atlas 09 #1-2: a per-chart forward unit u_H chosen among {ATR14, √(ATR14·ATR100), clock V(H)} with a GK+gap fast/slow level. KB17 §5 J: the clock unit INCLUDE-CORE (K1-T3c 34/36) | ATR14 distances; u for the prior key; GK+gap OPTIONAL-OFF; per-chart unit selection OPTIONAL-OFF [LEDGER row 104, C-22] | ARCH | K1-T3c is post hoc; TS-V4 and VOL-X1 are the confirmatory tests |
| D2 | The clock in the reach level | LEDGER C-02: one causal clock factor, CORE-provisional on charts ≤ 1h; LEDGER row 10 | OFF; gate clause (e′) guards the label [ARCH A-8] | ARCH (A-8 supersedes the ledger) | §3 H: on 5m, lvr already carries much of the clock into the RESEARCH cell |
| D3 | Volatility state rule (C-01) | Atlas 09 #4: z of ln(L_f/L_s), ±0.43 / ±0.30, dwell 3 | Hys-B on π_ds / π_raw [MATH F-18] | ARCH | RT-1 / VOL-X11 compares them; the z thresholds are terciles only under normality (VP DEV-11) |
| D4 | Shock definition | Atlas 09: deseasonalised robust log-TR z ≥ adaptive Z* (floor 3); "deseasonalise first, else every session open is abnormal" | Raw TR ≥ 3·A[1]; window ⌈H/4⌉ [MATH F-20] | ARCH | [V1-chk] and [VR1] quantify the difference; which rule predicts under-coverage better is untested (U3) |
| D5 | ER20 thresholds | LEDGER row 93: absolute 0.46 / 0.36 (the random-walk noise floor). E4 §6.5 specifies only the TREND side (enter > 70th percentile, exit < 60th, dwell 5) | Percentile 70/60 TREND, 30/40 RANGE, dwell 5 [MATH F-21] | MATH F-21 | The RANGE side is a symmetric spec-fill (AI-15); weight 0 either way |
| D6 | One volatility state or two | Spec ∞ §9.1 and §13 describe one volatility regime | The cone tercile g is raw (E1 §11.4, E17 A3); vState is deseasonalised ≤ 1h (E4) [MATH F-17, F-19] | ARCH | Not a source conflict but an internal split. [VR1]: intraday the two are different objects (ρ 0.42-0.81 on 5m) |
| D7 | Number of volatility states | Spec ∞ §9.1: seven states including "transitioning" | Four values (WARMUP, C, N, E); the continuous π, g and lvr carry the detail | ARCH | E4: the continuous value beats any discretisation; "transitioning" maps to lvr (§9 D) |
| D8 | The market-state engine | Spec ∞ §13: ten categories, each with entry, persistence, exit, confidence and invalidation | M16 descriptive label; no directional categories; no confidence | ARCH | E4 R5, E9, K1-T6; LEDGER rows 102, 103, 106 |
| D9 | Who owns the clock | KB17 §9 J: the intraday clock "INCLUDE-CORE (M12 computes, M09/M20 consume)" | Slot tables live in M09 (TR) and M10 (volume); M12 supplies `slotIdx` [ARCH §3.1, E-6] | ARCH | Naming only |
| D10 | M16 inputs | ARCH §3.1 row 16 lists M10 as an input | ARCH R-86: "M10 not in the label" | R-86 (later ruling) | Row 16 is stale on this point |
| D11 | Q_reg age rule | ARCH §9.3 text: "unchanged for ≥ H/6 bars" | MATH F-43 and ARCH R-86: gAge ≥ ⌈H/6⌉ | R-86 / F-43 | Bars are integers; same result |
| D12 | Conditioning of the forward distribution | Spec ∞ §9.3: on regime, recent volatility, trend, momentum, session, horizon | The cone conditions on g and H; the prior on lvr (RESEARCH cell) and d; no trend, momentum or explicit session term | ARCH | E9 (0/38), E4 R5, ARCH A-8; session enters calibration only through clause (e′) |
| D13 | The default state definition in E4 | E4 §6.1 "Definition": the raw ATR14 percentile; the deseasonalised variant "slightly better" intraday | π_ds on ≤ 1h [ARCH §6.3] | ARCH | Follows E4's own R10 note ("prefer the deseasonalised variant intraday"); not a real conflict |
| D14 | The shock → normalisation state (spec ∞ §13.2) | KB17 §5 J: the ratio of fast to slow *deseasonalised* levels, L_f/L_s, is the measurable state; M16 may threshold it once TS-V7-style calibration and tests support it | No normalisation label; lvr = ln(A/Ā) is raw (MATH F-03) and is not thresholded | ARCH | [VR1]: on CME 5m lvr is 35-77% time of day (64% ES, 77% NQ), so it mixes the session's decay after the open with decay after a shock (§6 D) |
| D15 | What a shock does to the cone | LEDGER row 101 note: the shock flag "widens the cone and feeds tradeability" | The cone re-anchors and is not widened; a shock is a reason code (no withdrawal) and blocks new markers for ⌈H/4⌉ bars [ARCH §12.2, §9.5 withdrawal table; MATH F-20] | ARCH (supersedes the ledger) | Same as KB12 D6. E17 B3's under-coverage is why markers wait, not a widening rule |

---

## 14. What remains unknown

| # | Question | Where it would be answered | Why it matters |
|---|---|---|---|
| U1 | Does the deseasonalised z-axis dominate Hys-B on persistence and reach-level information? | VP RT-1 / VOL-X11 | v1 changes only if Hys-B is dominated |
| U2 | Does an explicit clock factor (or the clock unit V(H)) improve fresh-data calibration over ATR14 + lvr? | VP RT-7; KB17 TS-V4; VOL-X1 | D1, D2; and whether lvr already captures it (§3 H) |
| U3 | Which shock rule (raw or slot-deseasonalised) better predicts cone under-coverage, by TF and H? Is a 15-bar window on 1h at H = 60, which removes 27-33% of 1h bars, supported by any 1h measurement? | KB12 §14 Q3 (proposed; not scheduled) | The 1h window rests on −1 pp at H = 20; at 1h H = 60 E17 B3 found no under-coverage (+0.3 pp) |
| U4 | Is the EXPANDED block still useful under the **shipped** prior? E4's ±4-8 pp state bias was measured with the ATR14 unit; the RESEARCH cell already contains lvr | §11 row 15 (state-split audit of the shipped prior) | About a quarter of bars are blocked by construction |
| U5 | Is the raw tercile, the deseasonalised state or the origin's time-of-day slot the better cone-ring key? Is the CME 5m-1h coverage failure at H ≥ 40 (ARCH A-44) partly a clock effect, given that a 60-bar 5m window spans several session phases while g is keyed at the origin? (hypothesis, L5) | VP-D4 split by origin slot (§11 row 16); KB12 §14 Q4 | The PROVISIONAL cap lifts only on VP-D4 evidence |
| U6 | Would hysteresis on g change cone coverage or FQS? g changes 34-93 times per 1,000 bars and Q_reg = 0.8 holds on 24-60% of bars at H = 60 | not scheduled | FQS is K1 display; the ring switch moves the band |
| U7 | Does the 1h H = 20 state information (+0.035 to +0.043 R², Holm 0.27 / 0.06) survive on fresh data? | E4-style fresh replication | The only intraday cell with information beyond the clock |
| U8 | Do the BTC ER trend lean (+0.35 / +0.82 ATR, Holm 0.11 / 0.06) and the BTC shock continuation (+0.21 ± 0.06) replicate on other coins or venues? | VOL-X5b; a BTC replication | The only directional regime hints in the record |
| U9 | Why do shock directions differ between 5m (+0.16) and 1H (−0.27) index futures in the same months? | VOL-X5 | No directional use until it is understood |
| U10 | Do Markov-switching states add ≥ 0.25% log loss over the continuous fast/slow state on fresh data? | KB17 TS-V7 | EXCLUDE unless they do |
| U11 | How much do holidays, half-days and DST transitions distort the 20-session slot means and so π_ds? | not scheduled | F-17 has no session exclusion |
| U12 | Expansion → exhaustion (spec ∞ §13.2): is any objective definition testable, and does it carry information? | not scheduled; no test exists | A spec item with no evidence either way |
| U13 | Vol-of-vol widening, HAR and implied volatility as engine inputs | LEDGER row 107 (OPTIONAL-OFF); x1_implied_vol | Untested in the engine |
| U14 | Do the Pine mechanics of the slot table, the latch and Hys-B match on TradingView? | E14 (PineTS only); TradingView NOT RUN | Parity is proven only in PineTS |
| U15 | How long is the warm-up on real chart loads (1m needs ≈ 7,400 bars at 5 sessions)? | VP-D10 (AI-V2) | 1m Scalping markers may never leave WARMUP |

---

## 15. Sources

**Peer-reviewed** (verification status as recorded by the citing document; not re-checked here):
- Parkinson, M. (1980). The extreme value method for estimating the variance of the rate of return. *Journal of
  Business* 53(1). [study-verified]
- Garman, M. B. & Klass, M. J. (1980). On the estimation of security price volatilities from historical data.
  *Journal of Business* 53(1). [study-verified]
- Rogers, L. C. G. & Satchell, S. E. (1991). Estimating variance from high, low and closing prices. *Annals of
  Applied Probability* 1(4). [study-verified]
- Yang, D. & Zhang, Q. (2000). Drift-independent volatility estimation based on high, low, open, and close prices.
  *Journal of Business* 73(3). [study-verified]
- Engle, R. F. (1982). *Econometrica* 50(4), 987-1007. [atlas-verified]
- Bollerslev, T. (1986). *Journal of Econometrics* 31(3), 307-327. [atlas-verified]
- Patton, A. J. (2011). Volatility forecast comparison using imperfect volatility proxies. *Journal of Econometrics*
  160(1), 246-256. [atlas-verified; search-verified in the Phase 3b review]
- Andersen, T. G. & Bollerslev, T. (1997). Intraday periodicity and volatility persistence in financial markets.
  *Journal of Empirical Finance* 4. [study-verified]
- Engle, R. F. & Sokalska, M. E. (2012). Forecasting intraday volatility in the US equity market. *Journal of
  Financial Econometrics* 10(1), 54-83. [study-verified; search-verified in the Phase 3b review]
- Ederington, L. H. & Lee, J. H. (1993). How markets process information: news releases and volatility. *Journal of
  Finance* 48(4), 1161-1191. [study-verified; search-verified in the Phase 3b review]
- Corsi, F. (2009). A simple approximate long-memory model of realized volatility. *Journal of Financial
  Econometrics* 7(2). [study-verified]
- Ding, Z., Granger, C. W. J. & Engle, R. F. (1993). A long memory property of stock market returns and a new model.
  *Journal of Empirical Finance* 1(1). [search-verified by KB17: bibliographic record only]
- Lamoureux, C. G. & Lastrapes, W. D. (1990). Persistence in variance, structural change, and the GARCH model.
  *Journal of Business & Economic Statistics* 8(2), 225-234. [opened by KB17: abstract; search-verified in the Phase 3b
  review]
- Diebold, F. X. & Inoue, A. (2001). Long memory and regime switching. *Journal of Econometrics* 105(1).
  [search-verified by KB17]
- Hamilton, J. D. (1989). *Econometrica* 57(2). [study-verified; opened by KB17: excerpt]
- Nystrup, P., Kolm, P. N. & Lindström, E. (2020). Greedy online classification of persistent market states using
  realized intraday volatility features. *Journal of Financial Data Science* 2(3), 25-39. [study-verified;
  search-verified in the Phase 3b review]
- Lo, A. W. & MacKinlay, A. C. (1988). *Review of Financial Studies* 1(1), 41-66. [study-verified; search-verified in
  the Phase 3b review]
- LeBaron, B. (1992). *Journal of Business* 65(2). [study-verified via atlas 10]
- Campbell, J. Y., Grossman, S. J. & Wang, J. (1993). *Quarterly Journal of Economics* 108(4). [study-verified via
  atlas 10]

- Safari, S. A. & Schmidhuber, C. (2025). Trends and reversion in financial markets on time scales from minutes to
  decades. *Physica A* 675, article 130796; doi:10.1016/j.physa.2025.130796; arXiv:2501.16772. [journal record
  publisher-verified 2026-12-17 (CR-6 pass, moved here from the preprint list); findings study-verified from the arXiv
  version; the published text was not read]

**Preprints and working papers:**
- Kurth, J. G., Eisler, Z., Rej, A. & Bouchaud, J.-P. (2026). Is Trend Still Your Friend?: A Microstructural Account of
  the Demise of Short-Term Trend-Following. arXiv:2607.01550 (v1, 2 July 2026). [study-verified; source-opened
  2026-12-17, full text: abstract "since approximately 2009", Table 1 sub-periods 1995-2009 and 2009-2025]

**Official documentation:**
- Pine Script v6 reference: `ta.tr`, `ta.atr`, `ta.rma`, `ta.percentrank`, `request.security`. [atlas-verified via
  the local mirror]
- RiskMetrics Technical Document (1996). [study-verified]

**Educational / practitioner:**
- Wilder, J. W. (1978). *New Concepts in Technical Trading Systems* (ATR, ADX/DMI). [EDU, study-verified]
- Kaufman, *Trading Systems and Methods* (efficiency ratio). [PH, study-verified]
- Dreiss (Choppiness Index). [PH, study-verified]
- Crabel, T. (1990). *Day Trading with Short Term Price Patterns and Opening Range Breakout* (NR7). [PH,
  study-verified]
- Bulkowski (NR7 statistics). [PH, study-verified]
- Bollinger bands and the TTM squeeze (Carter). [PH; the squeeze's original specification is unverified per atlas 09
  §9]

**Project sources (internal):**
- Spec: `dev-notes/brief/APEX_INFINITY_SPEC.md` §1.3, §9-§10.2, §13-§13.2, Part XXII §30 Agent 6, Part XXIII §31;
  `SPEC_RECONCILIATION.md`.
- Atlas: `09_volatility.md` (§2-§9, R6-T1/T2/T7, R10, VOL-X1…X11); `10_momentum.md` (ADX, VR, runs, ER entries,
  R6-T4/T5).
- Experiments: E4 (§1.0, §5.1-§5.5, §6.1-§6.5, R10.2); E9 (summary, R10); via ARCH and MATH: E1 §11.4, E3 B.7, E14 P4,
  E15 D3.3/D3.7, E17 A3/B3/B4/R10.5.
- Knowledge base: KB12 §0, §1, §6, §8, §12, §14 (uncommitted at the time of reading); KB17 §0, §5, §8-§11; the
  study lens `quant_regime.final.md` §0.
- Engine: ARCH §0, §2, §3.1 rows 02/08/09/10/16, §3.3 E-6, §6.3, §7.1, §7.5, §8.2, §9.2-§9.3, §12.1-§12.2, A-8, A-9,
  A-44, R-28, R-32, R-72, R-73, R-80, R-86, R-87, R-89; MATH F-01 to F-03, F-16 to F-22, F-30, F-43, AI-5, AI-15,
  Part C; LEDGER rows 7-10, 93, 97-107, C-01, C-02, C-22; VALIDATION_PLAN §3.5-§3.7 (VP-D4, VP-D10, RT-1, RT-7,
  RT-8), DEV-11, AI-V2.
- Checks: **[VR1]** `checks/vr1_vol_state_objects.py` → `checks/vr1_vol_state_objects.out.txt` (this document);
  **[V1-chk]** `12_VOLATILITY/checks/shock_rule_rates.py` (KB12).
