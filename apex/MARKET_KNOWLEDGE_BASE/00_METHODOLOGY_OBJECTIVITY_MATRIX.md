# 00 · Methodology Objectivity Matrix

Author role: R5b · systematic-methodology auditor (quantitative systematic trading). Spec coverage: APEX_ULTIMATE_SPEC §2.2 in full: for ICT, Smart Money Concepts, Wyckoff, Auction Market Theory, Market Profile, Volume Profile, price action, trend following, mean reversion, momentum, breakout, swing trading, scalping, statistical-arbitrage concepts, quantitative systematic trading, market microstructure, liquidity-based trading and volatility-based trading, it determines which concepts can be calculated objectively and which remain subjective. It also covers "Do not combine methodologies indiscriminately" (§2.2), the redundancy rules of §5 ("do not count multiple overlapping names for the same price region as independent confluence"), §8, §13.2 and §25, and APEX ∞ §1.3 (evidence hierarchy) and §35 items 14-15 ("never assume all trading methodologies are compatible"; "never count the same underlying information several times as independent confluence"). This is a Phase 3 research document. It changes no production code.

**What this document is for.** The other atlas documents define and test individual concepts. This one sits above them. For each methodology it records the core claims, what can be computed (and where the formal definition lives), what can only be proxied, what is irreducibly subjective, how strong the evidence is, where the method fails, what it conflicts with, and what APEX should take. It ends with a cross-methodology table, a pairwise incompatibility matrix, and a list of concepts that appear under different names in several schools. Those names are one piece of evidence each, not independent confluence.

**Provenance markers**

| Marker | Meaning |
|---|---|
| [study:key §x] | A number from a combined study report, `scratchpad/brief/study/<key>.final.md` (or `x1_<lens>.md` for the gap lenses). That report gives the dataset and sample, and says whether its researcher B re-checked the source. I opened every report cited this way in this session: skeptic (all of it except the Pine sketches inside its proposals SKEP-1 to SKEP-10), academic_sr (§0-§3) and competitors (§0-§2) in depth; ict_liq, ict_pd, ict_struct, ict_time, smc_impl, wyckoff_sd, amt_profile, orderflow_micro, quant_regime, quant_pot, calib_ml, price_action, classic_levels, bias_dol, session_stats, smt_inter, trade_mgmt, asset_specific, x1_behavioral, x1_implied_vol, x1_internals, x1_positioning and x1_tv_validation in their executive summaries plus the cited sections. |
| [atlas:NN §x] | A formal definition or result in an APEX atlas document, `apex/MARKET_KNOWLEDGE_BASE/NN_*.md`, opened in this session. Those documents carry their own provenance tags; I quote their grade and status. Atlas documents 01 (market mechanics), 02 (microstructure), 08 (volume and VWAP) and 16-18 were not present in that folder when I wrote this, so definitions in those areas point to the study reports instead. *R10 (2026-12-01): all eighteen atlas documents now exist and carry their own R10 reviews. Several numbers quoted below from atlas 04, 05, 06, 07 and 15 were corrected by those reviews; this document has been updated where R10 found the difference (see "Red-team review (R10)").* |
| [E1], [E3], [E4] | Results I read in this session from the team's pre-registered experiments in `apex/research/experiments/`. E3 and E4 each carry a written R10 red-team verdict, "confirmed with corrections". E1 has R10 scripts in `apex/validation/python/experiments/R10_E1_forecast_paths/`, but I found no written R10 verdict, so treat E1 as results whose red-team status is unconfirmed. *R10 correction: E1 now carries a written verdict, "Confirmed with corrections" (E1 §R.5), and a third R10 pass dated 2026-11-30 (§R.6). Its qualifiers apply here: limited power on CME 1h and at H = 120; near-random-walk methods are "slightly worse", not "indistinguishable"; the DSR is close to uninformative on CME 5m (7 holdout weeks).* E2, E6, E7, E9, E10, E12, E15 and E16 are pre-registrations without results, so I cite none of their outcomes. *R10 (2026-12-03): that is no longer true. E6, E7, E8, E9, E10, E12, E15, E16 and E17 now report results. E6, E7, E15 and E16 carry written R10 verdicts ("confirmed with corrections"); R10 found none for E8, E9, E10, E12 or E17. The author did not integrate them. R10 read the E6, E7, E8, E9 (vote section), E15 and E16 headlines: they agree with this document's conclusions, with two qualifications listed in §10 item 3.* |
| [inspect] | `apex/research/WORKSPACE_INSPECTION.md` §7 (lessons from the user's earlier projects). Its own tags are kept: [ran] = reproduced by the inspection; [claim] = stated in an earlier project and not reproduced. |
| [R5b-T1] | A **mechanics-only** test I ran in this session: how often the objective definitions of different schools pick the same bars, or the same numbers. It computes no outcome, so it pre-empts no Phase 6 experiment. Script: `scratchpad/r5b_tools/r5b_overlap.py`; raw output: `scratchpad/r5b_tools/out_r5b_overlap.txt`. Run it with `python3 -I`. Data: NQ 1-hour and 5-minute bars (back-adjusted continuous, 2022-12 to 2025-12; 5-minute = the last 60,000 bars) and BTC 1-hour bars (2016-2025), loaded with the unchanged E2 loader `apex/validation/python/experiments/E2_signals/e2data.py`. |
| [verified] / [study-verified] / unverified | I opened the primary source in this session / a study report says its researcher opened it / nobody in this project opened it. |

**Classes and grades (spec rule).** E = established market mechanics or exchange documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested, or unsupported when tested. Grades: strong, moderate, weak, none. A grade measures how strong the evidence is. Whether that evidence supports, is null on, or contradicts the practitioner claim is stated separately, so "C, moderate" means "we have moderate evidence that the claimed effect is absent or reversed".

**Objectivity codes used in every methodology table.** They map onto the APEX ∞ evidence hierarchy (§1.3):

| Code | Meaning | APEX ∞ level |
|---|---|---|
| **O** objective | An exact rule on observable data, with a stated bar at which it becomes knowable. Two programmers get the same answer. | Level 1-3 (observed data, derived measurement, objectively defined event) |
| **P** proxy | Computable, but only as a stand-in: either the named thing is unobservable on OHLCV (aggressor side, resting orders, intent), or the rule needs an arbitrary choice the school does not fix (which range, which window, which threshold). The proxy is objective once the choice is frozen; the *concept* it names is not. | Level 3 standing in for Level 4-5 |
| **S** subjective | No unique rule, or a claim about participants' intent or a hidden actor. It cannot be computed; at most it can be labelled as an interpretation. | Level 5 (never presented as fact) |

**Scores are not probabilities.** Nothing in this document is called a probability unless it is an empirically calibrated outcome frequency with a defined target, sample and horizon. Hit rates are quoted together with their geometric base rate, because a raw hit rate without a base rate means nothing here (§2, N1). Where this document says "PoT" or "touch probability", it means the DOL engine's model-based estimate of a touch within H bars. That number may carry a % label in the product only after the probability-label gate is met; until then the product shows a Draw Score. *R10 correction: the governing gate is atlas 13 §3.18, which supersedes [E4 §6.4]. Per chart, outcome definition, horizon and probability source it requires ≥ 100 effective events and ≥ 100 effective non-events (design-effect adjusted), ≥ 20 closed blocks, a resolved span of ≥ 1,000 bars, an anytime confidence sequence for calibration-in-the-large inside ±5 pp, and a calibration slope in [0.8, 1.25] [atlas:13 §3.18]. E4's own sparse-probing figures (≥ 150 resolved outcomes per bucket, ≥ 500 distinct bars, ECE ≤ 6 pp over ≥ 1,000 outcomes) were already flagged by E4's R10 as too lax for a fixed-level grid ledger, which needs n_b ≥ 400 spanning ≥ 200 bars per bucket.* Two model probabilities have demonstrated calibration in the study data: the driftless race b/(a+b) (65.3% observed vs 65.8% predicted, n = 12,148 races, pooled over 8 hourly markets; within a finite horizon H the horizon-conditioned race applies, which differs from b/(a+b) by up to 9 pp on the study's grid [study:quant_pot §0.3]; R10: the gap is not bounded at 9 pp and grows as the barriers widen relative to √H, e.g. +11.8 pp for barriers 3σ / 9σ at H = 30 in R10's simulation) and the distance-matched empirical touch surface (calibration slope 0.93-1.04 on 13 clean sets; calibration-in-the-large −4.25 pp on the roll-gapped GC 1H file) [study:ict_struct §0.5; study:calib_ml §0.1].

---

## 0. Read this first

1. **Objective is not the same as informative.** Most named concepts in every school can be computed exactly once a variant is frozen: FVGs, order blocks, swing pivots, BOS, range boxes, springs, POC, value area, RSI, Donchian breaks, opening ranges. The question that decides their use is different: do they carry information beyond a strong naive baseline? At APEX horizons (minutes to a few days) the answer is almost always no. Pools, FVGs, order blocks, POCs, naked POCs, classic pivots, Fibonacci projections and Wyckoff levels are reached at the rate of a random price at the same distance [study:ict_liq §0.1; study:ict_pd §0.1; study:amt_profile §0.1; study:classic_levels §0.1; study:price_action §0.6; study:wyckoff_sd §0.2]. The pre-registered E3 tested six DOL hypotheses; none met its pass rule [E3 B.0].
2. **Two things are strongly supported, and both are school-neutral.**
   - **Volatility structure:** clustering, persistence (correlation 0.49-0.80 between consecutive windows), the intraday clock (ES 5-minute variance at 09:30 is 4.7× the daily mean) and event variance [study:quant_regime §0.1; study:ict_time §0.1].
   - **First-passage geometry:** the touch probability 2Φ(−κd/√H) and the race probability b/(a+b), which is 65.3% observed vs 65.8% predicted on n = 12,148 races in 8 markets [study:ict_struct §0.5; study:skeptic §1.13-1.14].

   Direction at intraday horizons behaves like a random walk: 0 of 99 pre-registered path forecasts beat the zero-drift random walk out of sample [E1 §10]. (E1's R10 verdict: confirmed with corrections; power is limited on CME 1h and at H = 120.)
3. **Direction has support only at slow horizons or in narrow mechanisms.**
   - Time-series momentum at 1-12 months, decayed for fast signals since about 2009 [atlas:10 "Time-series momentum"].
   - Stop cascades for 15 minutes to 2 hours after round numbers are crossed [study:academic_sr S5-S6].
   - Short-horizon reversal where liquidity is scarce: the price-only selling climax at 5 minutes is +6.6 ± 2.5 pp over a shuffled null, and +9.2 ± 3.1 pp (n = 231) overnight [study:wyckoff_sd §0.5]. (R10: the overnight split was found after the pooled test, in one 4-month CME 5m sample, 2026-01 to 2026-04.)
   - The prior-session value centre: settlement +3.45 pp (z 3.7) [study:classic_levels §0.3].
   - Crypto funding crowding: buy-side liquidity first +5.2 ± 2.1 pp, n = 7,444 races [study:x1_positioning §0.5].

   Each of these is a small, conditional effect, not a methodology.
4. **The same evidence circulates under many names.** In the R3a mechanics test, about 64% of live zone and pool objects share a price region with an object of another family, and 64-71% of live order blocks overlap a liquidity-pool band [atlas:05 headline 4]. *(R10: atlas 05's own R10 re-run shows these are upper bounds from chained merging with no width cap; under the merge rule atlas 05 actually proposes, 51-53% of objects share a region and raw objects collapse 1.56-1.65 to 1, not 1.97-2.07 to 1. The 64-71% order-block figure is definition-dependent.)* Fifteen momentum indicators carry about three numbers (PCA: three components hold 88-92%) [atlas:10 §4.2]. My R5b-T1 adds cross-school overlaps:
   - **Sweep events.** 92-94% of Wyckoff-upthrust proxy events are also Brooks failed breakouts on the same bar. 63-64% of ICT same-bar sweep-and-reclaims are failed 20-bar breakouts (76-79% within ±2 bars). *(R10: the upthrust figure is largely definitional. The proxy's 40-bar box top is ≥ the 20-bar high, so every proxy upthrust already exceeds the 20-bar high; only the close condition can fail. It shows how close the two operational rules are, not an independent finding about the schools.)*
   - **Location.** ICT premium/discount correlates 0.86-0.89 with RSI(14) and 0.88-0.90 with (close − EMA20)/ATR (Spearman, NQ 1H/5m and BTC 1H).
   - **Impulse bars.** 77-87% of ICT displacement bars are also Brooks-style strong trend bars.

   Counting such names as separate votes inflates the apparent evidence, by a factor of about 1.6-2 for price regions (§6).
5. **The key incompatibility is not between schools but between directional readings of the same state.** Trend following and mean reversion, breakout and fade, "acceptance = continuation" (AMT) and "sweep = reversal" (ICT), and "premium = sell" (ICT) against "near the high = continuation" (52-week-high anchoring) all assign opposite directions to the same observable state. The classic fix is to switch logic on a trend/range regime label. **That fix is not available.**
   - The persistence of trend/range labels is produced entirely by the indicator's own window and smoothing: classifiers on real data are indistinguishable from direction-randomised data [E4 §5.5].
   - Conditioning momentum on the label is not supported (no cell passes Holm) [E4 §5.5]. Note that this is an absence of evidence for the switch, not proof that no switch could ever help: E4 R5 had 18 cells and BTC ER was a near-miss (Holm 0.06-0.11).

   So APEX must not combine opposing directional schools through a regime switch (§4).
6. **Costs and multiple testing decide the practical schools.** Scalping, ORB, intraday momentum and short-horizon reversal fail mainly on costs:
   - the 5-minute median cost is 0.027R per trade, and mean R moves from −0.002 gross to −0.050 net [study:trade_mgmt §0.7];
   - 0 of 14 OHLCV families pass after costs on MNQ [study:skeptic C21].

   Technical rules in general are mostly data-snooped [study:skeptic C22].
7. **What APEX takes.**
   - A school-neutral backbone: volatility unit and clock, first-passage geometry, empirical touch surfaces, honest uncertainty.
   - One deduplicated object model for levels and zones (each price region once, with all its school names as labels).
   - One direction model with zero prior weights. Features from every school enter as candidate bits in the shadow ledger and earn weight only per chart, behind a gate.
   - Explicit abstention (NEUTRAL) when schools disagree.
   - Names and displays from each school for the user's vocabulary, without score weight.

   §7 lists the ranked recommendations; §8 the pre-registered experiments.

---

## 1. Scope and method

### 1.1 Methodologies and atlas cross-references

| # | Methodology | Main atlas documents with the formal definitions | Main study reports |
|---|---|---|---|
| 3.1 | ICT (Inner Circle Trader) | 05_ict_smc; 03_liquidity_theory; 04_market_structure | ict_liq, ict_pd, ict_time, ict_struct, skeptic |
| 3.2 | Smart Money Concepts (SMC) | 05_ict_smc; 04_market_structure | smc_impl, ict_struct, skeptic (Tangirala) |
| 3.3 | Wyckoff (and the Seiden supply/demand school) | 06_wyckoff | wyckoff_sd |
| 3.4 | Auction Market Theory (AMT) | 07_auction_market_theory | amt_profile, x1_internals |
| 3.5 | Market Profile (TPO) | 07 "TPO profile", "Initial balance", "Single prints" | amt_profile |
| 3.6 | Volume Profile | 07 "Volume profile construction", "POC", "Value area", "HVN/LVN" | amt_profile, orderflow_micro |
| 3.7 | Price action (Brooks, Dow, S/R, Fibonacci, patterns, retail schools) | 04_market_structure; 03 F01-F08 | price_action, academic_sr, classic_levels |
| 3.8 | Trend following | 04 "Methodology: trend following"; 10 "Time-series momentum"; 09 "Trend, range and transition regimes" | quant_regime, E4 |
| 3.9 | Mean reversion | 04 "Methodology: mean reversion"; 10 "Mean-reversion conditions (stretch)" | price_action, wyckoff_sd, bias_dol |
| 3.10 | Momentum trading | 10 (all features, §4) | quant_regime, ict_time, E1 |
| 3.11 | Breakout trading | 04 "Methodology: breakout trading"; 09 "Breakout from compression vs extension" | quant_regime, session_stats, E4 |
| 3.12 | Swing trading | 04 "Methodology: swing trading on structure" | ict_struct, trade_mgmt |
| 3.13 | Scalping | 04 "Methodology: scalping on micro-structure" | trade_mgmt, skeptic, smc_impl |
| 3.14 | Statistical-arbitrage concepts | 15_intermarket I2-I8 | smt_inter |
| 3.15 | Quantitative systematic trading | 11_statistical_mathematics; 12_forecasting; 13_probability_calibration | skeptic, calib_ml, x1_tv_validation |
| 3.16 | Market microstructure | 02_market_microstructure (§3.8 estimated delta, §3.13 footprint, §3.16 delayed feeds; added by R10, the document now exists); 03 F08, F13, F20; 07 "Market internals" | orderflow_micro, academic_sr, x1_internals |
| 3.17 | Liquidity-based trading (DOL) | 03_liquidity_theory (all) | ict_liq, skeptic, calib_ml, competitors, E3 |
| 3.18 | Volatility-based trading | 09_volatility (all) | quant_regime, quant_pot, x1_implied_vol, x1_positioning, E4 |

### 1.2 How each methodology was audited

For each methodology I asked five questions, in this order:
1. **What does it claim?** Claims are numbered (C1, C2, …) and stated in testable form where the school allows it.
2. **What is computable?** Each concept gets an objectivity code (O, P, S) and a pointer to its formal definition in the atlas.
3. **What does the evidence say?** For and against, with sample sizes and datasets, against the shared nulls of §2. A study replication is preferred to a vendor claim. A vendor claim nobody re-opened is marked so.
4. **Where does it fail, and what does it conflict with?** Failure regimes, and incompatibilities with other methodologies.
5. **What should APEX take?** A decision per component (INCLUDE-CORE, INCLUDE-OPTIONAL, RESEARCH-ONLY, EXCLUDE) and the module that owns it. Module IDs follow atlas 11: M0 DATA, M1 NORM, M2 REGIME, M3 BIAS, M4 DOL, M5 SETUP, M6 FQ, M7 FCST, M8 CAL (ledger), M9 RISK, M10 INTER, M11 MTF, MV (offline harness). Sibling atlas documents also use STRUCT (market structure), ZONE (imbalance engine, APEX ∞ Module 07), VOL (volatility), UI and ALERT, and I keep those names.

A methodology is not graded as a whole. Each school mixes established mechanics (a gap is a gap), statistical regularities (volatility clusters) and discretionary claims (a candle reveals institutional intent). Grading the whole school by its best or worst part would mislead.

**Format note (R10).** This is the spec §2.2 matrix, not a per-feature atlas entry, so it does not repeat the Phase 3 per-feature fields (definition, mechanism, mathematics, data, Pine availability, proxy limits, useful/failing conditions, validation experiment, sources). Those live in the atlas entry that each "Formal definition" pointer names. Pine availability is stated here only where it is a constraint, and R10 checked those statements against the Pine v6 docs mirrors: `request.footprint()` needs a Premium or Ultimate plan and a script may make only one such request (verified); there is no event-time calendar in Pine (`request.economic()` returns economic data series, not release times); continuous futures can be requested back-adjusted through the `backadjustment` argument of `ticker.new()`/`ticker.modify()` (`backadjustment.on/off/inherit`, verified), but the chart default depends on the user's setting; order-book depth, queue and aggressor-side data are not exposed. The claim that TradingView serves CME data 10 minutes delayed without a real-time subscription comes from [study:x1_internals §0.2]; the docs mirror says only that real-time data "may be delayed, depending on your account type".

---

## 2. The shared nulls: what every methodology must beat

Every claim in §3 is judged against the same few baselines. They are stated once here and referred to as N1-N10.

| ID | Null / base rate | Key numbers | Source and grade |
|---|---|---|---|
| **N1** | **Distance-matched random level.** For driftless motion, P(touch within H) = 2Φ(−κd/√H) with d in ATR and κ ≈ 1.6 in theory (κ = √(8/π), the mean Brownian bar range in σ), 1.39-1.54 measured on clean CME data. The formula assumes constant per-bar variance; on intraday charts H must be measured in volatility time (the clock, §3.18), otherwise the hour bias is 7-8 pp. R10 recomputed it: κ = 1.39 / 1.54 / 1.60 gives 0.80 / 0.78 / 0.77 at 1 ATR, 0.61 / 0.57 / 0.56 at 2 ATR and 0.45 / 0.40 / 0.38 at 3 ATR for H = 30, matching the measured ranges. | A random level 1 / 2 / 3 ATR away is traded through within 30 bars 75-80% / 54-62% / 39-47% of the time (CME futures, EURUSD). An engine-like empirical surface has calibration slope 0.93-1.04 on 13 clean sets (76,181 candidate probes). | [study:skeptic §0.2, §1.13]; [study:calib_ml §0.1]. A strong (theory and measurement) |
| **N2** | **Race geometry (gambler's ruin).** For levels a above and b below, P(up first) = b/(a+b) for any continuous martingale; within a finite horizon, use the horizon-conditioned race. | 65.3% observed vs 65.8% predicted (8 markets, n = 12,148). The "nearer pool first" rule wins 64.5-70.6% of decided races. Conditioning on "decided within H" moves it by up to 9 pp on the study's grid (e.g. 2 / 6 ATR: 0.813 observed vs 0.750). R10: this is not a bound; the gap grows as the barriers widen relative to √H (+11.8 pp for 3σ / 9σ at H = 30, simulated). | [study:ict_struct §0.5]; [study:skeptic §1.14]; [study:quant_pot §0.3]. A strong |
| **N3** | **Martingale expectancy (optional stopping).** Any bounded target/stop/time-out bracket has E[R] = 0 without drift. | Every management rule (break-even, partials, trailing) moved mean R by < 0.01R on 61,804 paired records (6 CME futures, 5-minute, real 1-minute path) while cutting the SD of R by 8-26%. The win rate is fixed by geometry: at 1:1.5, the driftless win rate is 40.0%. | [study:trade_mgmt §0.3]; [study:skeptic §1.15, §2.2 Hall 2026]. A strong |
| **N4** | **Zero-drift random walk as a path forecast.** | 0 of 99 pre-registered tests beat it out of sample (NQ, ES, YM, RTY, CL, GC at 5m; CME at 1h; BTC 1h; H = 20/60/120). Regression extrapolation is 7-118% worse; the engine's momentum path 6-23% worse; the DOL target bridge 2-7% worse. Maximum deflated Sharpe ratio of the 99 economic checks: 0.555 (close to uninformative on CME 5m, which has only 7 holdout weeks). The near-random-walk methods are never better and are slightly but significantly worse in 11 of 36 cells (0.1-1.9%). | [E1 §4-§10, §R.5-R.6]. A strong (R10 verdict: confirmed with corrections; power limited on CME 1h and at H = 120) |
| **N5** | **Volatility is structured; direction is not.** | Volatility persists (0.49-0.80 window-to-window); ES 5-minute variance at 09:30 is 4.7× the daily mean and 0.20× at 23:30; across 61 instruments the direction sector of a multi-timescale measure never beats its random-walk null while the volatility sector beats every null (Le 2026, via the study). | [study:quant_regime §0.1, §0.11]; [study:ict_time §0.1]. A strong |
| **N6** | **Indicator noise floors.** What a regime label shows on a driftless random walk. | ER20 ≥ 0.40 on 15.7% of bars; ADX14 ≥ 25 on 38%; CHOP14 mean 46.9; rolling Hurst SD 0.069 on 96 bars. The dwell, switching rate and 20-bar persistence of ER, ADX and variance-ratio hysteresis classifiers on real data equal those on sign-flipped data. | [study:quant_regime §0.1]; [E4 §5.5]. A strong |
| **N7** | **Costs.** | 5-minute: median 0.027R per trade (p90 0.11R), 0.087R at a 0.5-ATR stop; mean R −0.002 gross → −0.050 net. Intraday OHLCV signal families on MNQ: gross 0.07-1.50 points against a 2-point round-trip friction. | [study:trade_mgmt §0.7]; [study:skeptic C21, Mesfin 2026, re-read by B]. E strong |
| **N8** | **Data snooping and multiple testing.** | Technical rules on 100 years of DJIA (Reality Check), 21,000 rules on MSCI (FDR), 7,000+ rules on Chinese indices (SPA): significance concentrated in less efficient periods and gone after costs or later. Exposure-matched tests of promoted retail families (trend, oscillator, candlestick, volume, calendar): 4 refuted, 2 inconclusive, 0 supported, as the study reports them (five families, six verdicts: the study's count is internally inconsistent and was not re-checked against the paper). Hurdle t > 3. About 45 configurations exhaust 5 years of data for a Sharpe-1 target (R10 recomputed Bailey et al.'s minimum backtest length: E[max of 45 null z] ≈ 2.24, so MinBTL ≈ 2.24² ≈ 5.0 years). A deliberately leaky oracle with Sharpe 35 survives deflated-Sharpe and PBO tests. | [study:skeptic C22, §1.25, §2.2]: Sullivan, Timmermann & White 1999; Darmanin 2026 (re-read by B); Bailey et al. 2014; Gençay 2026 (abstract, re-read by B). A strong |
| **N9** | **Recurrence and survivorship.** "It got there in the end" is not evidence. | Random levels at 2 / 3 / 5 ATR are touched within 300 bars 87% / 81% / 68% of the time. 92-95% of FVGs are fully filled within 500 bars. Raw "the more it held, the more it holds" rates rise by about 14 pp in a memoryless null. | [study:skeptic C25]; [atlas:05 table, R3a-T3]; [study:academic_sr §0.1]. A strong |
| **N10** | **Strict nulls: mirror, sign-flip, clock-matched.** These keep the volatility path and the clock but destroy direction. | Against a bar-mirroring null the 1-minute S/R memory excess shrinks from +6.5 pp (day-shuffle null) to +1.9 pp, and to ≈ 0 at 5 minutes and above. An unmatched clock manufactures −6 to −11 pp "edges"; an unmatched volatility state ±6-8 pp. A mirror control cuts false "edge" alarms from 13.5% to 0.3-0.7% of no-skill paths. | [study:academic_sr §2.2]; [study:amt_profile §0.8]; [study:skeptic §2.4 A]. A moderate-strong |

**Reading rule.** A methodology "has evidence" for a claim only if the claim survives the relevant null: N1 for "price goes to X", N2 for "price goes to X before Y", N3 for "this trade management creates edge", N4 for "this path is the forecast", N6 for "the market is in regime R", N7 for "this is tradeable", N8 for "this setting won the backtest", N9 for "this level eventually got hit", and N10 whenever the clock or volatility could explain the result.

---
## 3. The methodologies

Every entry uses the same template: core claims; an objectivity table (code O / P / S, with the formal definition source); evidence for and against; typical failure regimes; incompatibilities with other methodologies; what APEX takes. "Class·grade" refers to the claim as APEX would use it (a forecast at minutes-to-days horizons) unless stated otherwise.

### 3.1 ICT (Inner Circle Trader)

**Core claims.**
- C1 Price is "delivered" between liquidity pools (buy-side above highs, sell-side below lows) and imbalances. The current draw on liquidity is identifiable.
- C2 Stop runs (Judas swing, turtle soup) precede reversals; a market-structure shift (MSS) with displacement confirms them.
- C3 PD arrays (FVG, order block, breaker, mitigation, rejection and propulsion blocks) attract price and produce reactions; their ordering matters.
- C4 Buy in discount and sell in premium of the dealing range; the optimal trade entry is the 62-79% retracement.
- C5 Time governs delivery: killzones, macros, Silver Bullet, Power of 3 (AMD), midnight open, IPDA 20/40/60-day ranges, quarterly theory.
- C6 The daily bias follows from the previous candle (close through PDH → PDH+ next) and higher-timeframe alignment.
- C7 An "algorithm" or "smart money" engineers liquidity (inducement) before the real move.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| FVG, iFVG, CE/mean threshold, liquidity void, BPR, NDOG/NWOG, HTF FVG | O | atlas:05 §B | Knowable at the close of the third candle; iFVG at the close through the gap |
| Order block (last opposing candle before a structure-breaking displacement leg) | O once one variant is frozen | atlas:05 "Order block" | The candle is computable; "institutional" is S |
| Breaker block | O (variant) | atlas:05 "Breaker block" | DOL v2's gate reproduces only 11-24% of template breakers; without it 57-77% [study:ict_pd §0.3] |
| Mitigation, rejection, propulsion blocks | P | atlas:05 §C | Conventions disagree; no wick threshold |
| Buy-/sell-side pools, equal highs/lows | O | atlas:03 F04, F05, F14 | Which pool is "obvious" is S |
| Sweep, reclaim, acceptance (7 classes) | O | atlas:03 F19 | "Stop hunt" as intent is S |
| BOS, CHoCH, MSS | O | atlas:04 "Break of structure", "Change of character", "Market structure shift" | ICT and SMC define MSS/CHoCH differently |
| Displacement | O (thresholds) | atlas:05 "Displacement"; atlas:04 "Structural displacement" | Thresholds are a choice |
| Dealing range, premium/discount, OTE | P (range choice), then O | atlas:04 "Dealing range", "Premium, discount and equilibrium"; atlas:05 "OTE" | Once the range is fixed, the position is exact |
| Killzones, sessions, macros, Silver Bullet windows, midnight open | O | atlas:05 §E | On 1H charts, bar-open membership puts the NY AM range wrong on 76% of days [study:ict_time §0.7] (80.2% of 764 NQ days in [E8 B.0]; exact only when the bar grid has a boundary on both session edges) |
| IPDA 20/40/60-day extremes | O | atlas:05 "IPDA data ranges" | |
| Power of 3 / AMD / Judas swing | P | atlas:05 "Power of 3" | Needs an Asia window, a breach size and an outcome choice |
| Inducement | P | atlas:05 "Inducement"; atlas:03 F10 | Several incompatible definitions |
| PD-array ranking, "obvious" liquidity, daily and weekly profiles, quarterly theory | S | atlas:05 §1.3 | Close to unfalsifiable; profiles classifiable only after the fact |
| "Smart money" or "the algorithm" engineered the move | S | — | APEX ∞ Level 5; never displayed as fact |

**Evidence.**

| Claim | For | Against | Class·grade |
|---|---|---|---|
| C1 pools as destinations | Stops really cluster beyond round numbers and extremes: about 9,700 RBS orders, take-profits 9.3% exactly at "00" (uniform ≈ 1%), stop-buys 14.4% at 01-10 vs 7.4% at 90-99 (Osler 2003, re-fetched by the skeptic's researcher B) [study:skeptic C1] | Pools 0.25-4 ATR away are reached at the distance-matched rate: +0.1 ± 0.4 pp (1H, 7 datasets, n = 52,762), +0.8 ± 0.6 pp (5m, 5 CME futures, n = 30,887) [study:ict_liq §0.1]. Pre-registered H1 (prior-day extremes) failed on every arm [E3 B.0] | Mechanism E strong; "magnet" C moderate-strong (null) |
| C2 sweep → reversal, MSS | — | After a sweep the ±1 ATR race is 0.497-0.510 whether the raid holds or rejects [study:skeptic C4]. Rejects lean **continuation**, +1.5 ± 0.7 pp (1H; 12,550 sweeps, of which 5,899 rejects) [study:ict_liq §0.2; study:ict_struct §0.3]. Pre-registered H2: confirmed reclaim +1.2 pp on 1H OOS [+0.2, +2.3] but −1.0 pp on 5m; Holm p = 0.106; the raw reversal gap (30% vs 19%) is entirely geometry [E3 B.2]. ICT-faithful MSS: 49.4% in its direction (n = 4,032; random walk 50.3%) [study:ict_struct §0.4]. A G10 FX preprint finds swept levels predict continuation in 65 of 66 walk-forward fold selections (weak-moderate, single-author preprint; its best results fail the deflated Sharpe ratio at every defensible trial count) [study:skeptic C4] | C moderate (null to opposite) |
| C3 PD arrays as magnets and reaction zones | Reaction ≈ +5 pp above random at minutes; edge ratio +3.7% at 5 min, +2.5% at 15 min (about 40,000 FVGs, 4 futures) [study:skeptic C6]. One supported path claim: each untouched opposing FVG lowers reach by 2.8 ± 0.8 pp (1H, n = 4,757), negative in 11 of 12 datasets [study:ict_liq §0.4] | FVG returns 73.0% vs 72.9% for random levels (38,114 vs 380,599; vendor study re-fetched by B); OB 73.7% vs 73.7% (10,986) [study:skeptic C5, C8]. Engine-method replication: FVG near edge +0.4 pp (n = 1,756, CME 1H), −0.6 pp (n = 4,950, 5m) [study:ict_pd §0.1]. Pre-registered H4a failed [E3 B.0]. Breakers reached 4.9-8.3 pp **less** than random on CME 1H [study:ict_pd §0.3]. iFVG first retest holds 49.1-50.2% (n ≈ 25,000) [study:ict_pd §0.4]. The reaction edge is negative after costs and gone by 1 h [study:skeptic C6]. The opposing-FVG barrier comes entirely from BTC; CME-only 1H is +0.053 (p = 0.36) and it has no OOS skill [E3 R10.4] | C moderate (null on reach); small and short on reaction |
| C4 premium/discount, OTE | — | "Bullish bias + discount → up" scored 49.5% (n = 3,001) [study:ict_struct §0.6]. Rejected sweeps on ICT's reversal side continued **more**: +1.7 ± 1.4 pp (1H, n = 1,369), +5.1 ± 1.9 pp (5m, n = 770) [study:ict_liq §0.3]. In the IPDA 20-day range, premium shows momentum: the 20-day high comes first +5 to +15 pp more than geometry (CME 1H, z ≈ 3) [study:ict_pd §0.5]. No Fibonacci clustering (≈ 39,000 legs) [study:price_action §0.1] | C moderate (contradicted) |
| C5 time | The volatility clock is real (strong). Cash-open drive on equity-index futures: +10 to +15 pp beyond the clock for 20-minute windows starting 09:20-09:59 ET (one post-hoc 60-day sample of four co-moving indices; moderate per the study). *R10: E8 (results; no written R10 verdict found) replicates it in 2023, 2024 and 2025 (+10.6 to +14.3 pp) and on a 2026-04 holdout (+13.4 pp [+2.8, +24.0]), but finds variance timing, not a directional "drive" (20-minute variance ratios ≈ 1), and that 40-55% of the published size is a near-side-only specification artefact; +6 to +8 pp remains under an exact two-barrier Brownian null [E8 B.0 item 3].* Index Asia two-sided raid +4.2 pp, z 2.0 pooled (weak) [study:ict_time §0.1-0.2; study:session_stats §0.2] | Macros +0.6 ± 0.5 pp (61k windows); Silver Bullet +0.2 ± 0.6 pp; midnight open +0.3 ± 1.1 pp (1,412 instrument-days). AMD on NQ (N = 484): bullish calls 46.9% (a coin flip), bearish 39.9% (inverted); with the daily trend 62-71%, against it 25-30%; 57% of targets delivered before the 09:40 entry (Taylor 2026, re-read by B) [study:ict_time §0.5-0.8] | Clock A strong; ICT time rules C moderate |
| C6 daily bias, HTF alignment | — | "Closed above PDH → PDH next" right 69-76% vs a shuffle null 68-76% [study:ict_liq §0.7]. On the rule's own called cases geometry is better by +2.0 to +6.5 pp on 12 of 13 datasets [study:bias_dol §0.2]. Pre-registered H3 (proximity × HTF alignment) failed [E3 B.0] | C moderate-strong |
| C7 engineered liquidity | Intent exists in the record: UK FCA final notices (2014-15) document FX traders who tried to trigger clients' stops [study:orderflow_micro §0.11] | Frequency unknown; not detectable from candles. The SMC/ICT crowd has not changed how levels behave (reach, sweep depth, front-running unchanged pre-2019 vs post-2021) [study:x1_behavioral §0.1] | S (not testable on OHLCV) |
| Mechanised ICT models | — | 2022 model: profit factor 0.74-0.87 on ES/NQ 2014-2026 (open-source backtest read by B) [study:ict_struct §0.1]. Sweep → MSS → FVG limit entries: win rate within ±3 pp of the race geometry, mean R −0.06 to +0.05 (853 setups 5m, 1,124 setups 1h) [study:trade_mgmt §0.9]. Silver Bullet: 0 of 10 variants profitable after costs [atlas:05 table] | C moderate |

**Failure regimes.**
- Anywhere ICT is used as a direction or magnet engine.
- Strong trends, where "sell premium" fights continuation.
- Price discovery: no unswept pool on the trend side on 5.0% of 1H, 5.8% of 5m and 13.7% of daily bars [study:price_action §0.11].
- Unadjusted continuous futures (roll gaps).
- Coarse-tick feeds (ties).
- Charts above 1H (session membership).
- Hindsight evaluation: many PD arrays exist at any moment, so one of them always "worked" (N9).

**Incompatibilities.**
- Premium/discount reversal vs trend following and 52-week-high momentum (§4, K3).
- "Sweep = reversal" vs breakout and AMT acceptance: the same trade-through is a "liquidity grab" or a "breakout", decided after the fact by "displacement" (K2, K4).
- "Outermost pool is the draw" vs first-passage geometry: inner pools are taken first by construction [study:skeptic §0.10] (K6).
- FVG "fill" vs Volume Profile LVN "rejection" in the same thin region (K7).
- Killzone affinities vs the volatility clock: the same variance counted twice (K11).

**What APEX takes.**
- The zone engine, complete and non-repainting, as the candidate set and the user's vocabulary ("Target: BEFVG"), with zero intrinsic weight. Breakers get a prior below 1. **INCLUDE-CORE**, ZONE → M4.
- The opposing-FVG count as a reason code; a small weight only for crypto on ≥ 1H charts. **INCLUDE-CORE (reason code)**, M4.
- ICT time reduced to one learned time-of-day surface; killzone labels display-only. **INCLUDE-CORE** (surface), VOL/M4; labels **INCLUDE-OPTIONAL**, UI.
- Premium/discount as a geometry readout: in an ICT dealing range it equals the driftless probability that the weak extreme is taken before the protected one. Not a direction vote. **INCLUDE-CORE**, STRUCT/M5. *R10 limits: this holds only while the close is inside the range. Price is outside it on 31-36% of bars (R5b-T1 B); there one extreme is already taken, and the readout must be n/a, not a number below 0 or above 1. It is the unbounded-horizon race; within H bars the horizon-conditioned race applies (N2). It is a K3 model estimate and carries no % label until the atlas 13 §3.18 gate passes.*
- The daily-bias idea as a calibrated previous-candle race readout. **INCLUDE-OPTIONAL**, M11/UI.
- AMD, macros, Silver Bullet, quarterly theory, daily/weekly profiles and PD-array ordering: ledger bits only. **EXCLUDE** from scoring.
- "Smart money" and "algorithm" wording. **EXCLUDE**.

### 3.2 Smart Money Concepts (SMC)

SMC is the retail derivative of ICT, popularised through video courses and open-source Pine scripts. It keeps a simplified subset and adds inducement and a two-level structure model.

**Core claims.**
- C1 Swing structure (BOS for continuation, CHoCH for change) identifies the trend and its turning points; internal and external structure form a hierarchy.
- C2 Order blocks and FVGs are institutional footprints where price reacts ("mitigation").
- C3 Inducement (a minor liquidity grab) precedes the real move.
- C4 Strong and weak highs/lows tell which extreme is protected.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| BOS, CHoCH (close-based) | O | atlas:04 "Break rules and the BOS reference level", "Break of structure", "Change of character" | LuxAlgo and the `smartmoneyconcepts` library confirm on closes, as DOL v2 does [study:smc_impl §0.1] |
| Internal vs external structure | O (two pivot lengths) | atlas:04 "Internal versus external structure" | |
| Strong/weak (protected/weak) extremes | O | atlas:04 "Protected and weak extremes" | |
| Order block (SMC variant: extreme candle of the leg) | O (variant) | atlas:05 "Order block" | Differs from ICT's last-opposing-candle variant |
| Inducement (IDM) | P | atlas:05 "Inducement"; atlas:03 F10 | Retail SMC, not ICT; definitions conflict |
| "Institutional footprint" | S | — | Level 5 |

**Evidence.**
- **No detector edge.** 44 detectors from two popular open-source Pine scripts, 496 S&P 500 stocks, daily 2010-2026, 2.2 M events: none beats random entry at any horizon. Concepts selected on three years earn −31 bp out of sample, against −35 bp for the average unselected one (Tangirala, SSRN 7483658, abstract re-fetched by B) [study:skeptic C23]. C, moderate (null).
- **Structure does not pick the side.** The engine's structure-weighted vote D called the first-touched side 47.4-52.7% on 8 hourly markets; matched random walks gave 48.4-52.1% [study:ict_struct §0.1]. A multi-timeframe SMC rule set loses −0.33R out of sample [study:ict_struct §0.1]. Two weak hints, both selected after looking at the pooled table, are hypotheses only: a swing CHoCH continued 53.7% (n = 1,016; random walk 50.1%) and displacement *with* the HTF swing continued 54.0% (n = 965) [study:ict_struct §0.8].
- **Inducement carries nothing stable.** Lift −0.23 logit (t −2.9, 5m) vs +0.11 (t +0.9, 1H) [atlas:05 table]; the v2 inducement density sits at ≥ 2/3 on 86-98% of bars, so it is effectively a constant [study:wyckoff_sd §0.3].
- **Public SMC backtests are often leaky.** The Python `smartmoneyconcepts` library's `swing_highs_lows()` uses a centred window with future bars (`shift(-L)`) and `fvg()` uses `shift(-1)`; the fix was merged and reverted the same day [study:smc_impl §0.1].
- **Mechanics.** The engine's iFVG rule forms 130-158 iFVGs per 1,000 bars on 5m/1H, so an iFVG alert fires every 4-8 bars; a displacement filter cuts this 4-5× [study:smc_impl §0.4]. Pine's `ta.pivothigh` tie rule is "newest equal wins"; 12% of pivots on ES 5m and 41% on 6E 1m have an older equal print [study:smc_impl §0.5].

**Failure regimes.** Choppy ranges (CHoCH flips on noise); coarse-tick feeds (ties); object and alert floods; backtests with look-ahead; mismatched internal/external pivot lengths.

**Incompatibilities.** SMC's CHoCH, ICT's MSS (sweep first, then break) and Dow's trend change are three definitions of nearly the same break (§6, family F6); pick one. ICT and SMC share most of their objects, so their confluence must never be stacked (§6).

**What APEX takes.**
- The structure engine (confirmed pivots, knowable-at bars, BOS/CHoCH events, internal/external hierarchy, protected/weak extremes). **INCLUDE-CORE**, STRUCT → M4 (level hierarchy), ALERT.
- BOS/CHoCH as a direction vote only if the per-chart ledger gate passes. **RESEARCH-ONLY**, M3/M8.
- iFVG display and alerts only with the displacement filter and a per-side cap. **INCLUDE-OPTIONAL**, ZONE/UI.
- Inducement. **EXCLUDE** from scoring.

### 3.3 Wyckoff (with the Seiden supply/demand school)

**Core claims.**
- C1 Markets cycle through accumulation, markup, distribution and markdown, steered by a "composite operator".
- C2 Trading ranges pass through phases A-E with named events (PS, SC, AR, ST, spring, test, SOS, LPS, BU; mirrored for distribution).
- C3 A spring (or UTAD) leads to the opposite side of the range.
- C4 Effort vs result (volume against spread) reveals absorption.
- C5 Cause and effect: the point-and-figure count projects the move.
- C6 (Seiden / Online Trading Academy) fresh supply/demand zones with a strong departure and a short base are "odds-enhanced".

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Trading range box (frozen or climax-anchored), creek, ice | O (variant) | atlas:06 "Climax-anchored trading range" | Range edges are pools |
| Selling/buying climax (price-only), AR, ST | O | atlas:06 "Selling climax and buying climax", "Automatic rally", "Secondary test" | |
| Spring, shakeout, upthrust, UTAD | O (given the box) | atlas:06 "Spring and shakeout", "Upthrust" | |
| SOS / SOW (jump across the creek) | O | atlas:06 "Sign of strength" | The same object as a range-edge BOS with displacement |
| LPS / LPSY, backup | O | atlas:06 "LPS / LPSY" | |
| Test on low volume | P | atlas:06 "Test" | Volume is unsigned; threshold arbitrary |
| Effort vs result, VSA bars | P | atlas:06 "Effort versus result" | Unsigned volume |
| P&F horizontal count | P | atlas:06 "Cause and effect" | The count line is chosen by eye |
| Phases A-E | S | atlas:06 "Phases A-E" | Certain only after markup; labels repaint |
| Accumulation vs distribution | S | atlas:06 "Accumulation and distribution" | Only the anchor direction is computable |
| Composite operator | S | atlas:06 "Composite operator" | Unfalsifiable (Level 5) |
| Supply/demand zones (base + departure) | O (thresholds) | atlas:06 "Supply and demand zones" | |

**Evidence.**
- **Springs and UTADs carry no direction beyond race geometry.** Two independent implementations agree. Canonical climax-anchored range, 11 CME series plus BTC: spring excess +0.007 ± 0.032 (n = 209), +0.018 ± 0.027 (n = 301), +0.022 ± 0.040 (BTC, n = 137); UTAD −0.049 to +0.079 with sign flips [study:wyckoff_sd §0.1]. C, moderate (null).
- **Wyckoff levels are reached at random-level rates** (range edges, spring targets, the 50% AR level) [study:wyckoff_sd §0.2]. The range measured move comes first 0.571 vs 0.565 for geometry [atlas:06 table]. Bulkowski's 57-91% partial-rise/decline rates are mostly geometry (0.71-0.81) [atlas:06 table] (R10: atlas 06's review corrected the range from 74-91%, which omitted 57%).
- **The price-only climax is a real, timeframe-scoped partial reversal.** On CME 5m, the 50% retrace comes before the low is retaken +6.6 ± 2.5 pp more often than in shuffled nulls, and +6.8 ± 2.5 pp against a null that keeps the clock. It lives in thin hours: overnight +9.2 ± 3.1 pp (n = 231), regular hours −2 pp (n = 102). It is gone on 1H and turns into continuation on BTC 1H (−3.5 ± 2.2 / −6.5 ± 2.8 pp) [study:wyckoff_sd §0.5]. A, moderate for the pooled effect at ≤ 5m; weak-moderate for the thin-hours split, which was found after the pooled test in one 4-month CME 5m sample (2026-01 to 2026-04); none or opposite at 1H+.
- **Volume adds nothing measurable.** Splitting climaxes by relative volume changes nothing, and effort vs result shows no information at 5m, 1H or daily in two independent tests [study:wyckoff_sd §0.5]. C, moderate.
- **No published test of P&F count targets was found** [study:wyckoff_sd §0.6]. None.
- **Supply/demand zones.** 10,019 Seiden-style zones on 15 series: the proximal edge is revisited at random-level rates (−0.7 to +3.0 pp); first-touch reaction −0.6 to +2.2 pp over nulls; continuation zones (RBR/DBD) react better than reversal zones by +1.3 to +9.1 pp, the **opposite** of the school's claim and a with-trend effect, not a zone effect [study:wyckoff_sd §0.7]. C, moderate (null).
- **Rectangles change the shape of the conditional return distribution** (Lo, Mamaysky & Wang 2000), but are not stand-alone profitable [study:academic_sr S30]. A, moderate.

**Failure regimes.** Trends (a range is known only in hindsight); 1H and above for climaxes; BTC (continuation); tick volume on FX and CFDs; phase labels that change as the range develops.

**Incompatibilities.** A spring is a failed breakdown: Wyckoff buys it, breakout trading sells it (K5). "Low-volume test" (Wyckoff) vs "volume confirms the breakout" (classical) vs Bulkowski's own "failures triple after high-volume breakouts" [study:wyckoff_sd §0.10] (K8). Minute-scale climax reversal vs hour-scale trend persistence is a timescale conflict (K10).

**What APEX takes.**
- The range box, shared with STRUCT. **INCLUDE-CORE**, STRUCT.
- Spring/UTAD/SOS/SOW labels and alerts with zero forecast weight, each with its measured per-chart rate against geometry. **INCLUDE-OPTIONAL**, UI/ALERT, M8 ledger cells.
- The price-only climax as a learned, timeframe-scoped ledger feature (≤ 5m, thin hours). **RESEARCH-ONLY**, M8.
- Supply/demand zones folded into the deduplicated zone object (the same region as an order block; §6 F1). No separate weight.
- Phases, accumulation/distribution claims, the composite operator, P&F counts and effort-vs-result rules. **EXCLUDE**.

### 3.4 Auction Market Theory (AMT)

**Core claims.**
- C1 Markets are two-sided auctions searching for value; they alternate between balance (rotation inside value) and imbalance (directional search).
- C2 Acceptance beyond a reference (time or volume) means continuation; rejection means a return.
- C3 Initiative vs responsive activity shows who controls the auction.
- C4 A failed auction (look above and fail) sends price to the other side of value (the "80% rule").
- C5 Value migration (two-day value-area relationships) gives the bias.
- C6 The open type and the open location relative to prior value predict the day type.
- C7 Poor highs and lows (unfinished auctions) get repaired.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Two-way auction, opening and closing call auctions | E (mechanism) | atlas:07 table | Exchange-documented |
| Balance vs imbalance | P | atlas:07 "Balance and imbalance" | The measurable content is the volatility state |
| Acceptance vs rejection | O (N closes or time beyond) | atlas:07 "Acceptance and rejection" | |
| Initiative vs responsive | P | atlas:07 "Initiative and responsive activity" | Aggressor side unobservable on OHLCV; location only |
| Failed auction, 80% rule | O | atlas:07 "Failed auction" | |
| Value migration | O | atlas:07 "Value migration" | |
| Range extension beyond the IB, rotation factor | O | atlas:07 | |
| Day types | O ex post; P live | atlas:07 "Trend-day behaviour and day types" | Known at the close |
| Open types (OD, OTD, ORR, OA) | O (rules arbitrary) | atlas:07 "Open types" | |
| Poor highs/lows | P | atlas:07 "Poor highs and poor lows" | |

**Evidence.**
- **Bias rules carry no information beyond distance.** Value migration χ² = 1.05 (df 2); close vs POC χ² = 0.17 [study:amt_profile §0.4]. C, moderate.
- **80% rule.** 61.9% vs a 54.0% matched baseline (n = 42, n.s.); an independent hourly version 25.0% / 28.1% vs a 28.7% / 27.2% base rate [study:amt_profile §0.4]. Composite look-above-and-fail does not send price to the far value edge (CME −2.9 / +3.4 pp n.s.; BTC −4.0 / −11.1 pp) [study:amt_profile §0.4]. C, moderate.
- **Acceptance is not continuation.** After ≥ 3 hourly closes beyond the value area, targets farther from value are hit 4.3 pp less on CME (z −2.0) but 2.3 pp more on BTC (z +1.6): the sign flips by asset class [study:amt_profile §0.5]. C, moderate.
- **Poor extremes** are repaired at the rate of tailed ones: +1.0 pp [−2.8, +4.8] [study:amt_profile §0.6]. C, weak-moderate.
- **Open types.** The project's first statistic (none is published): open-drive +6.2 ± 2.2 pp (n = 134 decided sessions, NQ 2022-25), one dataset, unreplicated, and it failed on the small 2026 block [atlas:07 table, R3b-T2, and atlas 07's R10 review]. D, weak.
- **Trend days.** The measurable core is intraday session momentum: first-half-hour → last-half-hour R² 1.6% in sample, 1.2% out of sample (SPY 1993-2013, Gao et al.) [atlas:10 "Intraday momentum"]. A, moderate (existence); none for a usable OHLCV signal after costs.
- **Internals.** TICK, ADD, VOLD and TRIN add no forecasting value for which pool is taken first after correct time alignment (35-37 sessions, 1,571 race events); a balanced TICK tape shows +6.2 pp [+1.1, +12.5] more "both sides raided within 60 minutes" (weak) [study:x1_internals §0.1-0.3].

**Failure regimes.** Tick volume (FX, CFDs); 24-hour markets with arbitrary session cuts; charts above 30 minutes (no IB); acceptance rules that change sign by asset class.

**Incompatibilities.** "Acceptance = continuation" against ICT's sweep reading and Wyckoff's spring (K4, K5). AMT carries its own internal duality: rotate (mean-revert) inside balance, trend outside it. Choosing between the two needs a balance/imbalance classification, and the trend/range evidence (N6, [E4 §5.5]) says that classification does not persist beyond window mechanics. The 80% rule (fade to the far side of value) conflicts with breakout trading.

**What APEX takes.**
- Auction vocabulary as context labels. **INCLUDE-OPTIONAL**, UI.
- Balance/imbalance replaced by the deseasonalised volatility state. **INCLUDE-CORE**, VOL/M2.
- Initial balance and opening range as levels and as distance units. **INCLUDE-CORE**, M4 (atlas:03 F03).
- Failed auction, acceptance, value migration, open types: per-chart ledger bits. **RESEARCH-ONLY**, M8.
- Internals: optional, US index futures only, with a freshness guard, ledger use only. **INCLUDE-OPTIONAL**, M10.
- The 80% rule. **EXCLUDE**.

### 3.5 Market Profile (TPO)

**Core claims.** A distribution built from 30-minute time-price opportunities (TPOs) shows where the market accepted value: point of control, value area (about 70% of TPOs), initial balance (first hour), single prints and tails (excess), profile shapes (P, b, D, double distribution) and day types. Claims: C1 the profile shows accepted value; C2 single prints and tails mark excess and act as support/resistance or get filled; C3 the profile shape predicts the next session; C4 the IB width predicts range extension.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| TPO profile, TPO POC, TPO value area | O (from ≤ 30m bars) | atlas:07 "TPO profile (Market Profile)" | E as a definition (CBOT); a different statistic from the volume profile |
| Initial balance | O (≤ 30m charts) | atlas:07 "Initial balance (IB) as a level" | |
| Single prints, tails | O at TPO resolution; P from bars | atlas:07 "Single prints and tails" | |
| Profile shapes | P (classifier thresholds) | atlas:07 "Profile shapes" | |
| Day types | O ex post | atlas:07 "Trend-day behaviour and day types" | |

**Evidence.** The IB is broken on 96-98% of days, a descriptive fact; IB extremes are reached at random-level rates [atlas:07 table]. Single prints and tails: fill statistics exist only without a baseline (weak) [atlas:07 table]. Profile shapes: the "balanced target" is reached −2.4 / −1.9 pp vs random (none) [atlas:07 table]. Poor highs and lows null, as above. TPO and volume POCs are different statistics and can sit at different prices [atlas:07 table]. Overall: E (definition), C moderate as a forecast.

**Failure regimes.** 24-hour crypto (the session cut is arbitrary); futures with ETH vs RTH ambiguity; DST shifts; charts above 30 minutes.

**Incompatibilities.** TPO POC, volume POC, VWAP and prior settlement are four candidate "value centres"; they measure one effect (§6 F11). Single prints are the TPO view of the same thin region an FVG or liquidity void marks on bars (§6 F2).

**What APEX takes.** The IB as a level and unit (**INCLUDE-CORE**, M4). An optional profile display only if cheap (**INCLUDE-OPTIONAL**, UI). Shape-based forecasts and single-print targets (**EXCLUDE**).

### 3.6 Volume Profile

**Core claims.** Volume at price shows where business was done. C1 POC and value area are magnets and support/resistance. C2 High-volume nodes (HVN) are sticky; low-volume nodes (LVN) reject price or let it travel fast. C3 Naked (virgin) POCs get revisited. C4 Composite profiles define long-term support and resistance.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Volume profile (session, composite, fixed, visible range) | P | atlas:07 "Volume profile construction … and its fidelity" | Bar volume must be allocated across the bar's range; POC precision needs ≤ 5m intrabars (R3b-T1) |
| POC, developing POC, value area | O given the profile | atlas:07 "Point of control", "Value area" | |
| HVN / LVN | P (peak/trough thresholds) | atlas:07 "High-volume and low-volume nodes" | |
| Naked POC | O | atlas:07 "Naked (virgin) POC" | |
| True volume at price (footprint) | P/unavailable | — | `request.footprint()` is Premium/Ultimate only and limited to one call per script [study:orderflow_micro §0.9] |

**Evidence.**
- **POC, VAH, VAL and naked POCs are reached at the random-level rate.** CME: prior POC within 5 sessions 83.6% vs 84.7% random; naked POCs aged ≥ 2 sessions 38.7% vs 43.4%. BTC naked POCs −2.7 pp (z −5.8) at 24 h. An independent distance-matched replication (721 sessions, QQQ/SPY): naked POCs revisited 85% vs 84% (+1.9 pp, CI [−0.5, +4.3]); a public NQ study +3.8 pp [−1.0, +8.6] (n = 863). The "84-87% of naked POCs get revisited" folklore is true and is a distance artefact [study:amt_profile §0.1]. C, moderate.
- **The v2 path cost is wrong-signed.** Ranked within the same bar, targets behind a thin path are hit −5.5 pp (z −2.6, CME 120 h); the thick-wall penalty is unsupported (thick paths +2.3 to +5.4 pp pooled) [study:amt_profile §0.2]. C, moderate.
- **LVNs.** Rejection is weak: +2.5 pp (z 2.0) CME and +1.6 pp BTC; travel through LVNs is faster than through HVNs: +7.9 pp [+0.5, +15.8] (n = 794, a secondary write-up of an NQ practitioner study); A's own test found bars 7-9% more volatile at 15 minutes and equal at 1H. HVN "pull" is null (n = 10,908) [study:amt_profile §0.7; atlas:07 R10 items 4 and 10]. D, weak (bar-scale speed; R10: the A-class evidence covers only the order-book-gap mechanism, which the project never re-opened); C (rejection, pull).
- **The dominant bar-level effect is volatility state, not profile structure:** +2.9 / −1.7 / −5.3 pp across ATR terciles on CME (z 3.5 / −2.7 / −6.7) [study:amt_profile §0.3].

**Failure regimes.** Tick volume (FX, CFDs); fragmented spot-crypto volume; coarse bars (low profile fidelity); the v2 clamp of beyond-range targets onto thin tail rows.

**Incompatibilities.** The same LVN is read as "rejection" and as "fast travel" (K7). HVN as "magnet" vs HVN as "wall". An LVN often coincides with an FVG region (§6 F2). POC, VWAP and settlement compete as value centres (§6 F11).

**What APEX takes.** The profile display (**INCLUDE-OPTIONAL**, UI). POC/VA/naked POC as DOL level sources (**EXCLUDE**). Path cost: neutral thick path, mild thin-path factor, then learned per chart (**INCLUDE-CORE as a learned bit**, M4/M8). LVN travel speed as a ledger feature (**RESEARCH-ONLY**, M8). Volume-quality flags (tick volume, missing volume) (**INCLUDE-CORE**, M0).

### 3.7 Price action (Brooks, Dow, support/resistance, Fibonacci, patterns, retail schools)

**Core claims.**
- C1 Support and resistance levels interrupt trends; prior extremes matter.
- C2 Fibonacci ratios (retracements 38.2-78.6%, extensions 127.2-261.8%) are special.
- C3 Measured moves and AB=CD legs project targets.
- C4 Brooks's probabilities: about 60% for a measured move after a strong breakout; 80% of breakout attempts fail; H2/L2 entries; the Always-In direction.
- C5 Dow theory: the primary trend persists; higher highs and higher lows define it.
- C6 Chart patterns (double tops, rectangles, triangles) have reliable breakout statistics.
- C7 Candlestick patterns predict reversals.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Swing pivots (fractal, ATR zigzag, % zigzag); developing vs confirmed | O | atlas:04 "Fractal swing pivots", "ATR ZigZag pivots", "Developing versus confirmed pivots" | |
| HH / HL / LH / LL | O | atlas:04 "Swing classification" | |
| Support/resistance from extremes; ranges | O | atlas:03 F04, F06; atlas:04 "Consolidation and range formation" | |
| Prior-period extremes, 52-week and N-day extremes | O | atlas:03 F01, F07 | |
| Fibonacci levels, measured moves, AB=CD | P (which swing, which leg) | atlas:05 "OTE"; atlas:04 "Retracement" | Exact once the swing is chosen |
| Brooks bar types, "strong breakout", Always-In | P (thresholds) | atlas:04 "Structural displacement" | |
| Chart patterns | O after tolerances are frozen (kernel-smoothed extrema, Lo-Mamaysky-Wang); P otherwise | — (no atlas definition) | |
| Elliott wave counts | S | — | No unique count |
| Harmonic patterns | P (tolerance bands) | — | |
| Candlestick patterns | O (textbook definitions) | — (no atlas definition) | Not tested by the team |

**Evidence.**
- **Support/resistance: small, real, short.** Published FX levels interrupted intraday trends 60.8% of the time vs 56.2% for 10,000 sets of arbitrary levels (Osler 2000; DEM/JPY/GBP 1996-98); the firms' strength ratings had no value [study:academic_sr S1]. A, strong (one study of one FX sample, 1996-98; the effect is small). At bar resolution the memory is ≤ 3 pp and only on 1-minute charts: +1.9 pp against a bar-mirroring null, ≈ 0 at 5m and 15m; about 90% of the raw "more holds → more likely to hold" pattern is survivorship [study:academic_sr §2.2]. Stale chart-swing pools are reached 8-14 pp **less** often than random [study:academic_sr §0.3].
- **No Fibonacci ratio is special.** About 39,000 ATR-zigzag legs on 18 series: bump index 0.85-1.11 at Fibonacci ratios, 0.85-1.23 at placebo ratios, 0.88-1.13 in a shuffled null; this replicates Batchelor & Ramyar's DJIA test [study:price_action §0.1]. C, moderate-strong.
- **AB=CD is a coin flip.** P(CD ≥ AB) = 0.490 / 0.498 / 0.496 (1h / 5m / daily) vs 0.491 / 0.498 / 0.492 in the null [study:price_action §0.2]. C, moderate.
- **Brooks's headline numbers are geometry.** "60% measured move after a strong breakout" reproduces only with a follow-through bar (0.66), which geometry also predicts (0.66); Always-In +0.2 ± 0.5 pp (n = 10,169); "a failed breakout goes to the other side of the range" is at the geometry rate [study:price_action §0.7, §0.9]. Close-based breakouts come back inside within 5 bars 53-62% of the time vs 48-53% in the null [study:price_action §0.9]. C, moderate.
- **Leg lengths follow the directional-change overshoot law** (mean extension θ·δ with θ ≈ 1.05-1.10; Glattfelder, Dupuis & Olsen 2011), and real legs are 7-13% shorter than shuffled bars produce at the 2-ATR scale. The derived leg-reach readout is calibrated without tuning: 0.151 predicted vs 0.150 observed (1h random levels) [study:price_action §0.3-0.4]. A, moderate.
- **One magnet has support: the prior RTH close** (gap fill): +3.4 ± 1.3 pp over a clock-matched random level at 10:00 ET (n = 968) [study:price_action §0.10]. A, moderate.
- **Patterns.** Several patterns change the conditional return distribution but are not stand-alone profitable (Lo, Mamaysky & Wang 2000); horizontal S/R on daily stocks gives no excess return (Zapranis & Tsinaslanidis 2012) [study:academic_sr S29-S30]. Leg-end volume/volatility "signatures" appear identically in random walks once extremes are selected after the fact (Filimonov & Sornette 2011) [study:price_action §0.12]. A, moderate (no profit).
- **Dow theory** has long-horizon support only (Brown, Goetzmann & Kumar 1998) [study:price_action §0.12]. **Elliott** has no controlled test. **Harmonics:** small-n blog tests only [study:price_action §0.12].
- **Candlestick patterns** were one of the retail families in an exposure-matched test in which no family was supported (Darmanin 2026) [study:skeptic C22]; the team has not tested them itself.
- **Retail-school levels (raw, unreviewed).** The x1_retail_schools lens never produced a report. Its raw output (`study/x1rs_tools/out_t6_levels.txt`, opened in this session, not reviewed by any second researcher) shows Ichimoku, Murrey-math, Darvas and Square-of-9 levels touched within H at −2.7 to +2.5 pp of the side-split distance-matched surface, pooled over 2,251-72,751 level-bars per family on daily and 4H data. Unverified; consistent with N1.

**Failure regimes.** Price discovery (no level on the trend side); hindsight pattern selection; an arbitrary swing choice for Fibonacci; ties on coarse ticks.

**Incompatibilities.** S/R "bounce" vs breakout at the same level (K2). Dow continuation vs mean reversion at S/R (K1). Fibonacci retracement entries duplicate premium/discount and range position (§6 F7). A pattern's measured move and the DOL target are two target schemes; APEX keeps one.

**What APEX takes.**
- Pivots and structure. **INCLUDE-CORE**, STRUCT.
- S/R levels through the pool object, with staleness learned per chart. **INCLUDE-CORE**, M4.
- The calibrated leg-reach readout. **INCLUDE-OPTIONAL**, M5/UI.
- A price-discovery projection fallback, labelled as a projection with an honest PoT. **INCLUDE-CORE**, M4.
- The prior-session value target (settlement / prior RTH close), touch semantics, optional gap gate. **INCLUDE-OPTIONAL**, M4.
- Fibonacci, harmonic and Elliott ratios, measured-move "magic" ratios, candlestick-pattern votes. **EXCLUDE** from scoring (a retracement-depth display is fine).
- Brooks bar strength as a volatility event only (§6 F8).

### 3.8 Trend following

**Core claims.**
- C1 Trends persist; hold the trend's direction until it ends.
- C2 A trend can be identified by moving averages, Donchian / trading-range breaks, ADX, or swing structure.
- C3 The payoff is many small losses and few large wins (positive skew).
- C4 Trades should be filtered by a trend regime.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Time-series momentum signal sgn(r_{t−L,t}), volatility-scaled | O | atlas:10 "Time-series momentum" | |
| MA crossovers, EMA stack, Donchian / trading-range break | O | atlas:10 "EMA 20/50/100/200"; atlas:04 "Methodology: trend following as structure" | |
| Structural trend state (HH/HL, external BOS) | O | atlas:04 "Trend continuation (structural trend state)" | |
| Trend / range / transition label (ER, ADX, CHOP) | O as a computation, P as a "regime" | atlas:09 "Trend, range and transition regimes" | Its persistence equals window mechanics (N6) |
| "The trend has ended" | P/S | atlas:04 "Trend exhaustion" | Known with certainty only later |

**Evidence for.**
- Time-series momentum at 1-12 months across 58 futures (Moskowitz, Ooi & Pedersen 2012) [atlas:10, study-verified]. A, strong.
- About 100 futures, 1995-2025: Sharpe for τ = 5 days fell from 0.84 (1995-2009) to 0.12 (2009-2025); τ = 50 from 0.70 to 0.40. Small-tick contracts (equity indices, FX) "completely degraded", large-tick ones still 1.0-1.2 (Kurth et al. 2026) [atlas:10, study-verified]. A, strong (and strong evidence of decay for fast signals).
- Daily SPX/NDX 1999-2018: slow-trend ICs +0.049 to +0.068 (effectively one sample) [atlas:10 R6-T4]. A, weak-moderate.
- BTC 1H: TREND − RANGE momentum +0.35 ATR [+0.09, +0.60] at h = 20 (Holm 0.11), +0.82 at h = 60 (Holm 0.06), positive in 7 of 9 calendar years. A near-miss, not a pass [E4 §5.5].
- Weak trends persist from a few hours to a few years once tick-size reversion is removed (Safari & Schmidhuber 2025, full text study-verified) [study:academic_sr S21].

**Evidence against (at APEX's intraday horizons).**
- Adding signed ER, EMA distance, ±DI or a higher-timeframe trend to the race geometry never improves out-of-sample log loss by more than 0.25% (23 series) [study:quant_regime §0.2]. C, strong.
- "In a trend the draw continues" is geometry: in efficient trends the nearer pool is the with-trend pool 76-82% of the time, against 78-83% in the null [study:quant_regime §0.3].
- Trend labels do not persist: the window-to-window correlation of ER is −0.04 to +0.01 [study:quant_regime §0.1]; hysteresis classifiers on real data equal those on direction-randomised data [E4 §5.5].
- Conditioning momentum vs reversion on the trend label (pre-registered R5): not supported; on CME 1h at h = 60 the sign is **opposite** (−0.99 ATR for ER, −1.13 for ADX) [E4 §5.5].
- The engine's momentum-style path is 6-23% worse than the random walk; regression extrapolation 7-118% worse [E1 §10].
- The trading-range break rule (Brock, Lakonishok & LeBaron 1992) did not survive out of sample after 1986 (Sullivan, Timmermann & White 1999) [study:academic_sr S17-S18].

**Failure regimes.** Intraday horizons; small-tick contracts since about 2009; ranges and chop (whipsaw); turning points; high costs relative to the move.

**Incompatibilities.** Mean reversion reads the same extended state with the opposite sign (K1). ICT premium/discount says sell what trend following buys (K3). Fade schools (spring, failed auction, turtle soup) oppose it at every break (K2, K5). A regime switch between trend and reversion logic is not available (N6, §4).

**What APEX takes.**
- The trend level T (one factor) as a descriptive and candidate feature with zero prior weight. **INCLUDE-CORE**, M3 (candidate), M2/UI (display).
- The daily/weekly time-series-momentum arm of T in the learned bias model, on daily and higher charts only, shrunk and validated per chart. **INCLUDE-OPTIONAL**, M3.
- Trend/range labels for display and ledger stratification only. **INCLUDE-CORE (descriptive)**, M2/M8.
- No trend drift in forecasts: zero drift unless a chart-validated, shrunk drift beats zero. **INCLUDE-CORE**, M7.
- Intraday trend-following BUY/SELL signals without a ledger pass. **EXCLUDE**.

### 3.9 Mean reversion

**Core claims.**
- C1 Prices overshoot and return to a mean (moving average, VWAP, value, range middle).
- C2 Overbought/oversold oscillators (RSI, %b, stochastics) time the fade.
- C3 Fades work best in ranges.
- C4 Liquidity providers are paid for absorbing temporary imbalances.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Stretch measures: RSI, Bollinger %b, (C − EMA20)/u, z vs VWAP | O | atlas:10 "Mean-reversion conditions (stretch)" | |
| Residual stretch S⊥ (stretch with trend T and momentum M removed) | O | atlas:10 "Mean-reversion conditions", "Consolidated orthogonal factor set" | Raw stretch correlates 0.57-0.64 with T |
| Which mean, which window | P | — | A choice the school does not fix |
| "Range" state that licenses a fade | P | atlas:09 "Trend, range and transition regimes" | N6 |
| "Overextended" without a threshold | S | — | |

**Evidence for.**
- Short-horizon reversal is driven by temporary liquidity imbalances lasting under an hour (Heston, Korajczyk & Sadka 2010, abstract study-verified) [atlas:04, atlas:10]. A, moderate.
- Price-only selling climax on CME 5m: +6.6 ± 2.5 pp; overnight +9.2 ± 3.1 pp (n = 231); regular hours −2 pp (n = 102) [study:wyckoff_sd §0.5]. A, moderate, thin hours only.
- Real legs are 7-13% shorter than i.i.d. bars produce at the 2-ATR scale [study:price_action §0.3]. A, moderate.
- At a fresh 1H leg extreme the leg-side pool is taken first 2.8-4.3 pp **less** often than geometry predicts [study:price_action §0.8]. A, weak-moderate.
- BTC 1H residual stretch S⊥: IC −0.053 ± 0.007, reproduced causally (−0.054 ± 0.0075); one asset, 8 years [atlas:10 R6-T5/T7]. A, moderate (one asset). R10: atlas 10 also reports a runs z of +21 and a variance ratio below 1 on BTC, which point to a possible microstructure origin (bid-ask bounce in early years) that may not transfer to other venues or later periods.
- BTC 20-bar Donchian breaks fail (close back inside within 5 bars) more often than they extend, in every volatility state out of sample: +0.090 to +0.165, Holm ≤ 0.013 [E4 §5.3]. A, moderate (one asset).
- 15-minute crypto: directional reversal significant in 90% of 183 Binance pairs vs 2.7% of 187 US stocks and ETFs, with a gross edge of about 1.3 bp, below costs (arXiv 2608.21888, via bias_dol) [atlas:04]. A, moderate (existence); none after costs.
- Below about 15-30 minutes weak trends revert (Safari & Schmidhuber 2025) [study:academic_sr S21]. A, strong per the study (one paper, full text verified; not replicated by the team).

**Evidence against.**
- S⊥ on index futures: ICs −0.019 to +0.014 (5m), −0.043 to +0.033 (1H), not significant [atlas:10 R6-T7]. C, moderate (null).
- At daily horizons short-term reversal was confined to equity baskets and sovereign bonds; FX, commodities and crypto behaved like random walks (Portnaya 2026, study-verified) [atlas:10].
- The user's earlier RSI(2) mean-reversion variant: about 65% wins, profit factor 0.87-0.97 [inspect §7.2, claim, not reproduced].
- "ADR exhaustion" is false: a day that has used ≥ 1 ADR extends 4-10 pp **more** than an ADR-scaled null [study:session_stats §0.3]. C, moderate.
- The AMT 80% rule (fade to the far side of value) equals its base rate [study:amt_profile §0.4].
- Costs remove most short-horizon reversal edges (N7).

**Failure regimes.** Trending and news-driven periods; liquid hours (the climax effect reverses sign in RTH); index futures at 5m-1H; daily FX and commodities; after costs.

**Incompatibilities.** Trend following, momentum and breakout read the same state with the opposite sign (K1, K2). ICT continuation readings and AMT acceptance oppose it (K4). Reversion to value conflicts with ADR-exhaustion and trend-day readings of the same extended day (K15). On BTC 1H the data show momentum-change continuation (M⊥ IC +0.047 ± 0.009) **and** level reversion (S⊥ −0.053) at the same time [atlas:10 §4.4], so the two are not mutually exclusive descriptions; they are different features of one model.

**What APEX takes.**
- S⊥ as a candidate feature with zero prior weight, learned per chart. **INCLUDE-CORE (candidate)**, M3.
- An "EXTENDED" descriptor (|C − EMA20| ≥ 2 u_H), with no reversal claim. **INCLUDE-CORE**, M5/UI. *R10: u here must be the per-bar unit (√(ATR14·ATR100), or u_H/√H in the clock form; see §3.18). With the H-bar unit u_H the threshold is about √H times larger and never fired at H = 30 in R10's random-walk simulation. With the per-bar unit it fires on about 13% of bars of a driftless random walk, so it is a descriptor, not a signal.*
- The thin-hours climax reversal as a timeframe-scoped ledger cell (≤ 5m). **RESEARCH-ONLY**, M8.
- Fixed fade rules (RSI thresholds, band touches, 80% rule, ADR caps). **EXCLUDE**.

### 3.10 Momentum trading

**Core claims.**
- C1 An asset's own recent return predicts its next return (time-series momentum); recent winners beat losers (cross-sectional).
- C2 Oscillator momentum (MACD, RSI, ROC) times entries.
- C3 Acceleration, deceleration and divergence warn of turning points.
- C4 Intraday momentum: the first half-hour (or the rest of the day) predicts the last half-hour.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| All section-8 oscillators (EMA family, MACD, ROC, RSI, DMI, ADX, regression slope) | O | atlas:10 §3 | |
| Kernel identity: every signed trend indicator is a weighted sum of past price changes | O (mathematical) | atlas:10 §4.1 | |
| T (trend level), M (momentum change), S⊥ (residual stretch) | O | atlas:10 "Consolidated orthogonal factor set" | |
| Divergence (confirmed-pivot based) | O | atlas:10 "Divergence (formal, confirmed-pivot based)" | |
| "Momentum exhaustion" | P/S | — | |

**Evidence for.**
- Time-series momentum (above, 3.8). Nearness to the 52-week high predicts continuation in stocks: winner-minus-loser 0.45%/month (t 2.00) to 1.23%/month (t 7.06) (George & Hwang 2004) [study:academic_sr S11]. A, strong (equities, monthly).
- Intraday momentum exists: R² 1.6% in sample and 1.2% out of sample on SPY 1993-2013 (Gao et al.); more than 60 futures 1974-2020, tied to option dealers' short gamma (Baltussen et al. 2021); 12 of 16 developed markets (Li, Sakkas & Urquhart 2022) [atlas:10 "Intraday momentum", study-verified]. A, moderate (existence).
- BTC 1H momentum change M⊥: IC +0.047 ± 0.009 [atlas:10 §4.4]. A, moderate (one asset).

**Evidence against.**
- Intraday ICs on 5m futures are within ±0.03 at H = 12 [atlas:10 §4.4]. C, moderate.
- 0 of 14 intraday OHLCV signal families (ORB, gap, volume, Asia expansion, momentum) pass walk-forward after costs on MNQ 5m, 947 days (Mesfin 2026, re-read by B) [study:skeptic C21]. C, moderate.
- The engine's momentum path is 6-23% worse than the random walk; a fitted momentum-decay path is indistinguishable from it (0.997-1.006, n.s.) [E1 §4.1, §10].
- A 50-bar drift in the touch probability costs 3.66% log loss (CI +2.99 to +4.32%, all 6 symbols) [study:quant_pot §0.2].
- **Redundancy.** Fifteen rank-normalised signed indicators share three principal components holding 88-92% of the variance; the measured correlations match the kernel theory within 0.02-0.05 on futures, crypto and equity indices [atlas:10 §4.1-4.2]. The user's earlier "3 of 3 agree" vote (MA, MACD, RSI) fired 0 times in 3 years on NQ 1H and 4H [inspect §7.2, ran].
- Divergence-type claims ("failure to confirm") have failed wherever the team tested them: SMT 50.5% vs 50.8% reversal (n = 16,258 / 16,187) [study:smt_inter §0.1]; breadth-divergent sweeps continued **more** [study:x1_internals §0.3]. RSI/MACD divergence itself: I did not find a team test. *R10: E9 B8 has since tested confirmed-pivot RSI divergence (results; no written R10 verdict found): 0 of 12 tests pass; on CME the ±1 ATR reversal-first rate is 50.5% vs 50.2% without divergence (n 7,663 / 25,155); BTC is mixed in sign (the first wiggle reverses +4.6 pp more often while the H-bar drift goes the continuation way).*

**Failure regimes.** Intraday after costs; small-tick contracts; mixed or noisy timeframes; stacked indicators read as independent votes.

**Incompatibilities.** Mean reversion (K1). Within momentum itself: several indicators of one cluster counted as several confirmations (spec §8; §6 F9).

**What APEX takes.**
- T, M and S⊥ as the only momentum representation: candidate features with zero prior weight, learned per chart behind the gate. **INCLUDE-CORE**, M3.
- Intraday session momentum as a session feature for the learned model. **RESEARCH-ONLY**, M3/M8.
- Indicator stacks, "k of n agree" votes, and divergence votes. **EXCLUDE**.
- Forecast drift zero by default. **INCLUDE-CORE**, M7.

### 3.11 Breakout trading

**Core claims.**
- C1 A break of a range, a level, the opening range or an N-bar extreme continues (stop cascades, new information).
- C2 Compression precedes expansion (the squeeze).
- C3 Volume confirms a breakout.
- C4 A failed breakout reverses to the other side.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Break events (BOS, box break, Donchian, ORB) with FAILED/ACCEPTED tracking | O | atlas:04 "Break of structure", "Failed breakouts and failed breakdowns"; atlas:03 F03 | Acceptance needs a stated window |
| Compression (NR7, NR4, inside bar, Bollinger bandwidth, TTM squeeze) | O | atlas:09 "Compression" entries | |
| Breakout from compression vs extension in an expanded market | O (as a volatility-path label) | atlas:09 "Breakout from compression vs extension in an expanded market" | |
| "Valid" breakout confirmed by volume | P | — | Thresholds and volume quality |

**Evidence for.**
- Stop cascades after crossing round numbers: +0.27 to +2.35 hundredths of a percent extra move from 15 minutes to 2 hours (Osler 2005, FX) [study:academic_sr S6]. A, strong (FX); small.
- After any pool is traded through, volatility bursts in both directions: next-3-bar range +15-23% on six intraday series, after matching the fast volatility ratio [study:orderflow_micro §0.6]. A, moderate. This is magnitude, not direction.
- Opening-range breakout profitable on crude oil mainly in one decade (Holmberg et al. 2013) [study:academic_sr S19]. A, moderate.
- The user's earlier MNQ ORB: its direction beat 99.55% of 2,000 random-direction draws with the same geometry in sample (bootstrap t = 1.87), but the 2026 file has profit factor 0.74 (41 trades) [inspect §7.1, ran]. C, weak.

**Evidence against.**
- Trading-range breaks: significant 1897-1986, no out-of-sample advantage afterwards (Brock et al. 1992; Sullivan, Timmermann & White 1999) [study:academic_sr S17-S18]. C, strong.
- MNQ ORB long T = 0.88, year-unstable (Mesfin 2026) [study:academic_sr S20]. London ORB follow-through 50.3% of 92,947 breaks (a vendor figure, not re-fetched: unverified); EURUSD H1 20-bar breakout −0.094R, profit factor 0.86 (730 trades) after costs [atlas:04 "Methodology: breakout trading"]. C, moderate.
- NR7 first-break ±1 ATR race in the break direction: 0.482-0.515 vs nulls 0.479-0.517 [study:quant_regime §0.8]. C, moderate.
- Pre-registered R3: no out-of-sample difference between compression breakouts and expansion extensions in failure rate or follow-through (fail5 C − E +0.021, −0.008, −0.005; CIs include 0) [E4 §5.3]. C, moderate.
- Close-based breakouts return inside within 5 bars 53-62% of the time vs 48-53% in the null [study:price_action §0.9].
- Volume: effort vs result carries nothing [study:wyckoff_sd §0.5]; in Bulkowski's own tables, high-volume breakouts do not perform much better and their failures triple [study:wyckoff_sd §0.10].
- The win rate of a breakout system is set by its target/stop geometry: the user's ORB at a 0.2R target won 85.7% vs 83.3% for a driftless random walk and an 84.6% cost-adjusted break-even (729 trades) [inspect §7.1, ran].

**Failure regimes.** After costs; slippage at breakouts; BTC (breaks fail more often than they extend); ranges; event spikes.

**Incompatibilities.** Every fade school reads the same trade-through the other way: turtle soup, spring, failed auction, S/R bounce (K2, K5). Mean reversion (K1).

**What APEX takes.**
- Break events with FAILED/ACCEPTED tracking, as structure events and alerts, without direction weight. **INCLUDE-CORE**, STRUCT/ALERT.
- The compression-vs-extension label as a volatility reason code (the forward-variance model supplies the magnitude). **INCLUDE-CORE**, VOL.
- A breakout direction vote, a compression-breakout bonus or an expansion-extension penalty. **EXCLUDE**.
- An asset-specific BTC context note ("20-bar breaks fail more often than they extend"). **INCLUDE-OPTIONAL**, UI.
- Opening-range highs and lows as level sources. **INCLUDE-CORE**, M4.

### 3.12 Swing trading

**Core claims.** C1 Enter on a pullback in the direction of the swing (a higher low in an uptrend), stop beyond the protected extreme, target the next swing or pool. C2 Hold for days. C3 A favourable reward-to-risk ratio creates the edge.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Pivots, protected and weak extremes, pullback depth | O | atlas:04 "Protected and weak extremes", "Retracement"; atlas:05 "Retracement depth" | |
| Trade geometry: R:R, P(target before stop) = (E − S)/(T − S) under zero drift | O | atlas:04 "Methodology: swing trading on structure" | The horizon-conditioned race `f_raceH` |
| "Quality" pullback | P/S | — | |

**Evidence.**
- Race geometry is calibrated: 65.3% observed vs 65.8% predicted (n = 12,148) [study:ict_struct §0.5]. Reward-to-risk and win rate are tied by geometry, so R:R alone creates no expectancy (N3).
- Mechanised swing systems: the 2022 model has profit factor 0.74-0.87 on ES/NQ 2014-2026; a multi-timeframe SMC rule set loses −0.33R out of sample [study:ict_struct §0.1].
- Management rules change variance, not expectancy: every rule moved mean R by < 0.01R on 61,804 paired records [study:trade_mgmt §0.3]. After a stop-out the target is still reached about 1 time in 5, exactly as geometry predicts (22.8% vs 20.8% predicted, 5m) [study:trade_mgmt §0.5]. Limit entries follow geometry: P(fill before target) 0.735 predicted vs 0.696 observed (5m) [study:trade_mgmt §0.10].
- Pre-commitment to automatic stop and target orders causally reduces the disposition effect (Fischbacher, Hoffmann & Schudy 2017) [study:trade_mgmt §0.13]. A, moderate (behavioural mechanism); weak for a chart display.
- The only directional support at swing horizons is daily time-series momentum (3.8).

**Failure regimes.** When geometry is sold as an edge; daily gaps and overnight risk; costs on tight stops.

**Incompatibilities.** A counter-trend scalp on a lower timeframe against an open swing position is a multi-timeframe disagreement (K10). A swing target at the next pivot vs a DOL "outermost pool" target are two target schemes (K6).

**What APEX takes.**
- Setup geometry: protected stop, weak-side target, the unconditional race triple (target first / stop first / neither within H). **INCLUDE-CORE**, M5.
- The Swing timeframe template (weekly, daily, 4H). **INCLUDE-CORE**, M11.
- A model-free R-expectancy test of the setup in the ledger. **INCLUDE-CORE**, M8.
- Edge claims based on R:R or on structure alone. **EXCLUDE**.

### 3.13 Scalping

**Core claims.** C1 Many small trades exploit micro-structure, order flow and quick reversals or continuations. C2 Tight stops and a high win rate. C3 1-5 minute or tick charts.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Micro pivots (p = 1-2, ZigZag k = 1-1.5) | O | atlas:04 "Methodology: scalping on micro-structure" | About 74 pivots per day on NQ 5m (R1-T1, quoted in atlas:04) |
| Tick size, cost in R | O | `syminfo.mintick`; atlas:11 §3.28 "Transaction-cost sensitivity" | |
| Order flow at tick level | P (unavailable in standard Pine) | — | Footprint is plan-limited; bar proxies agree with true delta sign 60-66% [study:orderflow_micro §0.9] |
| "Reading the tape" | S | — | |

**Evidence.**
- **Costs dominate.** 5m: median 0.027R per trade (p90 0.11R), 0.087R at a 0.5-ATR stop; ES, CL, RTY, YM 0.037-0.043R; mean R −0.002 gross → −0.050 net ($4.50 per round turn plus 1 tick) [study:trade_mgmt §0.7]. E, strong.
- At the shortest horizons tick-size reversion dominates and weak trends revert up to about 15-30 minutes (Safari & Schmidhuber 2025) [study:academic_sr S21].
- 2022 model on 1-minute data after costs: −0.25R over 41,541 trades (open-source test; A only, unverified) [atlas:04].
- The user's earlier MNQ/MES 1-minute research: filters cut NQ from 20,031 trades (−1,655R) to 2,460 (−75R), still negative [inspect §7.1, claim].
- A high win rate with a small target is geometry (ORB example above).
- Ties distort micro pivots: 12% of pivots on ES 5m and 41% on 6E 1m have an older equal print [study:smc_impl §0.5].
- Data: TradingView serves CME data 10 minutes delayed without a real-time subscription; delayed snapshots produced a fake t = 14.3 internals "edge" [study:x1_internals §0.2]. The live touch-probability readout swings by a median 10.9 pp inside one 1H bar [study:x1_behavioral §0.5].

**Failure regimes.** Costs; delayed data; coarse ticks; news spikes; object and alert limits.

**Incompatibilities.** Any higher-timeframe method (K10). It needs tick or book data that APEX does not have (3.16).

**What APEX takes.**
- The Scalping timeframe template (1H, 15m, 5m, chart). **INCLUDE-CORE**, M11.
- The tradeability gate: expected movement in u_H units must exceed a stated multiple of costs, or the signal is shown as "not tradeable". **INCLUDE-CORE**, M9.
- Micro-structure events off by default. **INCLUDE-OPTIONAL**, UI.
- The delayed-feed detector. **INCLUDE-CORE**, M0.
- Order-flow claims from candles. **EXCLUDE**.

### 3.14 Statistical-arbitrage concepts

**Core claims.**
- C1 The spread between related instruments mean-reverts (pairs trading, cointegration).
- C2 Lead-lag: one instrument moves first and another follows.
- C3 Residual (beta-adjusted) relative strength predicts the next relative move.
- C4 SMT divergence, ICT's cross-asset variant: when one of two correlated instruments makes a new extreme and the other does not, the move reverses.
- C5 Basis and futures-spot relationships are held together by arbitrage (exchange mechanics).

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Aligned returns, rolling return correlation, stability gate | O | atlas:15 I2-I4 | Correlations of price levels are excluded (spurious for trending series) |
| Beta, residual relative strength, spread z-score | O | atlas:15 I5 | |
| Cointegration test | O offline; P in Pine (rolling-regression residual and approximate unit-root statistics) | APEX_KNOWLEDGE_BASE/17_TIME_SERIES ("RESEARCH-ONLY") | |
| Lead-lag ρ(L) | O | atlas:15 I6 | Asynchronous closes create spurious lagged correlation |
| SMT divergence, sister-swept state | O | atlas:15 I7, I8 | Pine's one-bar reference delay defers the classification one bar |
| "Fair value" of a spread | P | — | Depends on the estimation window |

**Evidence.**
- **Pairs convergence exists at daily horizons in equities:** up to about 11% annualised excess return on daily equity pairs, 1962-2002 (Gatev, Goetzmann & Rouwenhorst 2006; from the smt_inter report, researcher A only). Profitability kept falling to 2009, with up to 70% of the decline due to worsening arbitrage risks (Do & Faff 2010, checked by researcher B) [study:smt_inter §1.12]. A, strong for the daily equity phenomenon; n/a for intraday futures.
- **Lead-lag is real at tick scale and not tradable.** Predicting the lagger's next mid-quote move is right 60.3-63.6% vs 56.7-59% from its own autocorrelation, but every profit is lost to the spread (−2.73 to −3.44 bp per trade) (Huth & Abergel 2014) [atlas:15 I6, study-verified]. At bar scale (≥ 1 minute) it is null: 48 tests on 1H returns, none survives Holm; the best 15-minute value is ρ = 0.048 [atlas:15 I6, R7-T1/T1d]. C, moderate (bar scale).
- **Correlations are unstable:** the 100-bar correlations of the 8 one-hour pairs are 1.3-2.7× more dispersed than a time-shuffled or filtered-historical-simulation null that keeps the fat tails (all p < 0.002; index sisters least, 1.3-1.8×) [atlas:15 R10 item 1]. A, strong (existence). *R10 correction: the 3.2-4.0× quoted here before came from R7-T1b's Gaussian null, which was too narrow; about half of that excess was fat tails. On 15-minute samples GC-SI, 6E-6B and GC-6E show no measurable instability against the fat-tail nulls.*
- **Residual relative strength** adds +0.014 logit, not significant [atlas:15 I5]. C, weak.
- **SMT is not a reversal signal:** after a sweep, the 1-ATR race reverses 50.5% after an SMT event vs 50.8% after a joint sweep (n = 16,258 / 16,187; difference CI [−2.2, +1.5] pp) [study:smt_inter §0.1]. C, moderate.
- **The one surviving cross-asset effect runs the other way to the SMT claim:** while the sister has swept and the chart's pool is intact, that pool is hit slightly more often (Δlogit +0.078 [+0.023, +0.133], a lift of 1.035-1.042, about +1.5 to +1.9 pp; placebo +0.014) [study:smt_inter §0.3]. That is consistent with convergence (the laggard catches up), not with reversal. A, weak.
- **Market-wide order-imbalance predictability** lasted ≤ 30 minutes in 1996 and ≤ 5 minutes in 2002 (Chordia, Roll & Subrahmanyam 2005) [study:x1_internals §0.1].

**Failure regimes.** Correlation breakdowns; asynchronous sessions and closes; roll gaps; decay as arbitrage capital grows; a single-instrument chart cannot hold both legs of a spread.

**Incompatibilities.** SMT (the leader reverses) vs convergence (the laggard catches up): the same divergence, opposite readings; the data back convergence weakly and reject SMT (K13). Spread trading does not map onto a single-chart DOL target.

**What APEX takes.**
- Reference symbols with aligned returns, correlation and a stability gate, failing soft when data is missing. **INCLUDE-OPTIONAL**, M10.
- The sister-swept state as a small, ledger-calibrated touch-probability shift. **INCLUDE-OPTIONAL**, M4/M10.
- Lead-lag as a diagnostic ("no lead at this timeframe"). **RESEARCH-ONLY**, MV/UI.
- Pairs and cointegration spread signals. **RESEARCH-ONLY** (offline, MV).
- SMT as a reversal signal. **EXCLUDE**.

### 3.15 Quantitative systematic trading

This is a method, not a market theory: rules fixed in advance, tested out of sample against baselines after costs, with control of multiple testing, and sized by risk.

**Core claims.** C1 A trading idea can be specified completely as a rule. C2 A disciplined historical test estimates future performance. C3 Diversification and volatility scaling improve risk-adjusted returns. C4 Calibrated probabilities can be learned from outcomes.

**Objectivity.** Every rule is O by construction. The subjective residue moves into the researcher's degrees of freedom: which features, which data, which horizon, which variant, when to stop looking. Each degree of freedom widens the range of t-statistics by at least 30% (Coqueret 2023, abstract re-read by the skeptic's B) [study:skeptic §1.25]. Formal definitions: atlas:11 §3.18-3.29 (scoring rules, intervals, HAC/Diebold-Mariano, bootstrap, multiple testing, deflated Sharpe, PBO, walk-forward, purging, leakage, costs, mirror controls); atlas:12 (forecast baselines); atlas:13 (number-type contract, outcome registry, calibration gates).

**Evidence for the method.**
- A distance-matched empirical surface is a well-calibrated touch probability (slope 0.93-1.04 on 13 clean sets) [study:calib_ml §0.1]. A, strong.
- Pre-registration works as designed: E1, E3 and E4 produced clean nulls and narrow positive findings, with frozen pass rules [E1; E3; E4].
- Combinations of simple forecasters beat complex methods (M4 competition: 12 of the 17 most accurate methods were combinations; no pure ML method beat the combination benchmark) [study:competitors §2.1]. A, strong (principle).
- A strategy twin with a fixed decision grid on TradingView's Deep Backtesting can reach a minimum detectable effect of 2.2 pp at 10,000 pairs, against 5.5-9.5 pp for the on-chart ledger [study:x1_tv_validation §0.1, §0.5].

**Evidence against naive use.**
- Data snooping and forking paths (N8).
- Ungated online learners lose 3.6-5.5% log loss to the baseline on clean data; gated ones cost ≤ 0.3% and protect a broken baseline [study:calib_ml §0.2]. A widely copied Pine "logistic regression" never updates its weight, and a popular "Lorentzian kNN" labels with the past [study:calib_ml §0.11].
- Peeking: re-checking z ≥ 2 after every block gave a false "edge" on 13.5% of 288 real no-skill paths; an anytime-valid boundary still gave 4.5%, and a mirror control cut it to 0.3-0.7% [study:skeptic §0.5].
- A leaky oracle survives deflated-Sharpe and PBO tests; only construction catches look-ahead (Gençay 2026) [study:skeptic §1.20]. An order-block detector bug passed every statistical gate and was caught only by eye (Mahadzva) [study:skeptic §2.2].
- The user's own ORB lessons: a spent holdout is no longer evidence, and a cell chosen at the edge of a fragile grid is over-fitted (5 of its 8 neighbours had profit factor < 1 in at least one period) [inspect §7.3, ran].
- Fast trend signals decayed after 2009 (Kurth et al. 2026): stationarity cannot be assumed.

**Failure regimes.** Over-fitting; look-ahead (for example, the Python SMC library); survivorship; non-stationarity; ignored costs; peeking; too few effective samples (the four US equity-index futures count as about 1.9 effective symbols for a trend-side picker, an indicative figure from 149 grid points; R10 recomputed n/(1 + (n − 1)ρ̄) = 4/(1 + 3 × 0.37) = 1.90 [study:x1_tv_validation §0.5]).

**Incompatibilities.** The conflict with discretionary schools is epistemic, not directional (K12). A discretionary concept must be frozen into one variant before it is tested; any post-hoc reinterpretation ("that wasn't a real order block") breaks the test. Per-chart tuning of thresholds turns every on-chart statistic into an in-sample one.

**What APEX takes.** The whole validation stack. **INCLUDE-CORE**, MV/M8/M6: pre-registration with frozen pass rules; walk-forward with purge and embargo; distance-matched, mirror-controlled, anytime-valid three-way verdicts (supported / no material edge / inconclusive); deflated Sharpe and PBO; costs; Holm or BH across families; survivorship-free readouts; gated learners only. A generated strategy twin for Deep Backtesting and forward testing. **INCLUDE-OPTIONAL**, MV.

### 3.16 Market microstructure

**Core claims.**
- C1 Prices form through the arrival of orders; liquidity is provided by limit orders and taken by market orders; spread, depth and impact describe it.
- C2 Order-flow imbalance moves price.
- C3 Stops and limits cluster at round numbers and at extremes.
- C4 Informed flow causes adverse selection for liquidity providers.
- C5 Tick size and queue priority shape very-short-horizon dynamics.

**Objectivity.** On OHLCV bars none of the order-book quantities is observable.

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Bid, ask, depth, queue, aggressor side | unavailable | — | Never manufactured from OHLCV (spec §7) |
| Bar-level delta proxies (candle sign of lower-timeframe bars, bulk-volume classification) | P | atlas:02 §3.8; study:orderflow_micro §1 | Agree with the true delta sign 60-66% of the time (corr 0.22-0.33) on BTC 1h against true taker flow [study:orderflow_micro §0.9]; 52-74% against a 1-second tick-rule reference on other markets [atlas:02 §2] |
| `request.footprint()` | P (plan-limited) | atlas:02 §3.13; Pine v6 docs | Premium/Ultimate only; one unique call per script (R10 checked both in the docs mirror) |
| Round-number grid | O | atlas:03 F08 | Geometry role only |
| Sweep wick depth, post-sweep volatility burst, fresh wick extreme | O | atlas:03 F13, F19, F20 | |
| Tick size, intrabar order rule | O | `syminfo.mintick`; atlas:13 / study:trade_mgmt §0.8 | |

**Evidence.**
- **Where orders rest:** RBS order book, about 9,700 orders: take-profits 9.3% exactly at "00"; stop-buys 14.4% at 01-10 vs 7.4% at 90-99 (p = 0.029) (Osler 2003, re-fetched by B) [study:skeptic C1]. E/A, strong. Support/resistance coincides with peaks in book depth: 84% of level-depth series cointegrated at 5% (Kavajecz & Odders-White 2004) [study:academic_sr S4]. A, strong (mechanism). No study found measures stops clustering beyond **swing** extremes directly: moderate and indirect [study:orderflow_micro §0.1].
- **Order-flow imbalance** has a linear contemporaneous price impact with slope ∝ 1/depth (Cont, Kukanov & Stoikov) [study:orderflow_micro L11]. A, strong (contemporaneous, not predictive).
- **Classification from bars is weak:** bulk-volume classification loses to the tick rule and Lee-Ready (Chakrabarty, Pascual & Shkilko 2015) [study:orderflow_micro L27].
- **True aggressor data contradicts the "absorption → reversal" reading.** On Binance BTC 1H with taker-buy volume, absorption on rejected sweeps is the norm (68.6%), and clearly absorbed sweeps lean **continuation** (+4.7 ± 2.2 pp) [study:orderflow_micro §0.9]. C, moderate.
- **Sweep mechanics:** wicks penetrate a median 0.23-0.28 ATR (80th percentile 0.51-0.64) [study:ict_liq §0.6]; they stop short of a round number just beyond a pool (−4.2 pp, about 3σ) [study:orderflow_micro §0.8]; after any trade-through the next-3-bar range is +15-23% larger [study:orderflow_micro §0.6]. A, moderate.
- **Crypto liquidation levels:** real mechanics (88% of forced selling within 30 minutes in the Oct-2025 cascade), but a heatmap built from true taker flow is no magnet (+0.7 ± 0.8 pp, n = 10,792) [study:orderflow_micro §0.10].
- **Stop hunting** is documented in regulatory notices (UK FCA 2014-15), frequency unknown [study:orderflow_micro §0.11].
- **Intrabar order:** the bar-colour rule orders high and low correctly 88.1-88.7% of the time vs 80.6-80.7% for TradingView's broker-emulator rule; a driftless Brownian bar gives about 0.887 vs 0.806 [study:trade_mgmt §0.8]. A, strong. (R10: these are simulation values, not exact constants; an earlier R10 pass reproduced 0.887 / 0.806 on 100,000 simulated bars. The emulator rule, "open nearer the high → open-high-low-close", is confirmed in the Pine v6 docs mirror, strategies page.)

**Failure regimes.** Any claim that needs level-2 or aggressor data; delayed feeds; fragmented crypto volume; FX tick volume.

**Incompatibilities.** Microstructure is a mechanism, not a strategy, so it does not compete with other schools on direction. The conflict appears when a school claims order-flow insight from candles: ICT "institutional order flow", the Wyckoff composite operator, AMT initiative activity, "absorption" reads. Microstructure evidence says bar proxies cannot carry that information reliably (60-66% sign agreement) (K12).

**What APEX takes.**
- Mechanism-level rules: strict trade-through; zones capped at the round number beyond a pool; a learned stop-band depth in ATR; the post-sweep volatility state in both the model and the baseline; the bar-colour intrabar order; tick-size normalisation. **INCLUDE-CORE**, M0/M1/M4/M9.
- An opt-in delta context label, explicitly marked "proxy". **INCLUDE-OPTIONAL**, UI.
- `request.footprint()` in the core. **EXCLUDE** (plan-limited, one call).
- Any "institutional" or "absorption → reversal" claim. **EXCLUDE**.

### 3.17 Liquidity-based trading (draw on liquidity)

This is APEX's core methodology (atlas 03 owns it in full). It is audited here like the others.

**Core claims.**
- C1 Price seeks resting liquidity (stops) beyond obvious levels.
- C2 Which pool is taken next, and which destination is the draw, can be forecast.
- C3 After a sweep, reversal or continuation follows, depending on the reclaim.
- C4 Pool quality (equal highs, tests, age, tier, confluence) changes how attractive a pool is.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| Pools (prior-period, session, swing, equal, range, opening-range, historical) | O | atlas:03 F01-F07, F09 | |
| Normalised-tolerance clustering (the pool object) | O | atlas:03 F14 | |
| 10-state lifecycle with double-count prevention | O | atlas:03 F18 | |
| 7-class sweep taxonomy | O | atlas:03 F19 | |
| Reach backbone (distance, volatility unit, horizon, clock) | O | atlas:03 F21 | |
| Draw Score and best buy-/sell-side targets | O as a computation; a heuristic score, not a probability | atlas:03 F22; atlas:13 §3.1 (number-type contract) | |
| Amount of resting liquidity in a pool | P | atlas:03 F14-F16 | Resting orders unobservable; EQ count, age and tests are proxies |
| "The draw" as a forecast | P until calibrated | atlas:13 §3.18 (probability-label gate) | |
| Stop runs as intentional manipulation | S | — | Level 5 |

**Evidence.**
- **Mechanism:** strong (Osler; Kavajecz & Odders-White; 3.16).
- **Reach is distance and volatility.** Pools are reached at the random-level rate (+0.1 ± 0.4 pp, n = 52,762) [study:ict_liq §0.1]. None of the six pre-registered DOL hypotheses met its pass rule; distance in ATR (concave in ln d) plus the volatility ratio carries the information, and time of day helps the probability level on 5m (ΔBrier +55.7e-4, Holm p < 1e-4) [E3 B.0, R10.4]. A, strong (null on labels).
- **Pool attributes:** only equal highs/lows on 1H survive a Holm correction (+0.29 logit, Holm p = 0.007); tier, confluence, draw and tests do not [study:calib_ml §0.6]. Stale pools are reached 8-14 pp less often [study:academic_sr §0.3].
- **Selectors:** every published competitor rule realises its distance-matched baseline (−1.0 to +0.1 pp pooled over 14 sets), but the rules differ in ATR delivered per target: expected reach (max d·PoT) 1.20, an engine-like hand score 0.94, tier/distance 0.87, nearest 0.80 [study:competitors §2.2]. A, moderate.
- **Destination vs next:** the outermost pool is never "next" while inner pools exist; its right metric is "touched within H" [study:skeptic §1.27].
- **Post-sweep:** the race is 0.497-0.510 [study:skeptic C4]; the next-3-bar range expands 15-23% [study:orderflow_micro §0.6].
- **Conditional effects:** crypto funding (BSL first +5.2 ± 2.1 pp when funding is negative; n = 7,444 races) [study:x1_positioning §0.5]; sister-swept +1.5-1.9 pp [study:smt_inter §0.3]; the opposing-FVG barrier (BTC only after R10) [E3 R10.4].
- **Behavioural:** the SMC/ICT crowd has not changed how levels behave (pre-2019 vs post-2021) [study:x1_behavioral §0.1].

**Failure regimes.** Price discovery (no pool on the trend side); roll gaps (GC 1H baseline off by −4 pp) [study:skeptic §2.3 C]; claims without a horizon ("eventually swept", N9); survivorship in the visual record (replaced targets leave no ghost) [study:skeptic §0.11].

**Incompatibilities.** "The draw is a destination" vs "the draw is a reversal point" (spec §4.8 requires separate processes) (K2). "Outermost is the draw" vs nearest-first geometry (K6). ICT premium/discount (K3). Mean reversion fades what DOL targets beyond (K1).

**What APEX takes.** The core. A geometry-first Draw Score (distance concave in ln d, plus the volatility ratio), the lifecycle, the sweep taxonomy and the deduplicated pool object. **INCLUDE-CORE**, M4. A probability label only after the probability-label gate of atlas 13 §3.18 passes (R10 correction: this sentence quoted E4 §6.4's looser figures, which §3.18 supersedes; see "Scores are not probabilities" above). **INCLUDE-CORE**, M8/M6. Quality modifiers with zero prior weight, learned per chart. **INCLUDE-CORE (candidate)**, M8. A separate reaction process (DOL.REACT). **INCLUDE-CORE**, M4. Survivorship-free readouts and honest ghosts. **INCLUDE-CORE**, UI/M8.

### 3.18 Volatility-based trading

**Core claims.**
- C1 Volatility clusters and mean-reverts, so it can be forecast.
- C2 Compression precedes expansion (squeeze, breakout).
- C3 Position size and stops should scale with volatility.
- C4 Volatility regimes change what works.
- C5 Implied volatility differs from realised volatility (the variance risk premium).
- C6 Scheduled events concentrate variance.

**Objectivity.**

| Concept | Code | Formal definition | Note |
|---|---|---|---|
| True range, ATR, realised volatility, range estimators | O | atlas:09 "True range", "ATR", "Close-to-close", "Range-based estimators" | |
| Horizon-matched unit: the cheap per-bar form u = √(ATR14·ATR100), or the clock form u_H = C·√V(H) | O | atlas:09 "Horizon-matched volatility forecast" | R10: the two forms have different scales. The clock form is an H-bar unit whose per-bar equivalent is u_H/√H; the cheap form is already per bar. Distance thresholds in this document (EXTENDED, ±1 u races) mean the per-bar unit |
| Deseasonalised volatility state with hysteresis | O | atlas:09 "Volatility expansion and contraction state" | Raw ATR percentile on intraday charts measures the clock |
| Intraday volatility clock | O | atlas:09 "Intraday volatility clock" | |
| Compression (NR7, BBW, squeeze) | O | atlas:09 "Compression" entries | |
| Implied volatility (VIX family) for mapped symbols | O | atlas:09 "Implied volatility" | Needs a fresh-close latch |
| Scheduled-event variance | P (manual calendar) | atlas:09 "Scheduled-event variance" | Pine has no calendar |
| "Regime" beyond volatility | P | atlas:09 "Trend, range and transition regimes" | N6 |

**Evidence.**
- **Volatility is persistent and forecastable:** window-to-window correlation 0.49-0.80 [study:quant_regime §0.1]; the deseasonalised state has kappa +0.46 to +0.55 at lag 12 (5m) vs +0.09 on a random walk [atlas:09 §7]. A, strong.
- **The clock is the largest single improvement** to touch probabilities: hour bias 7.3 → 2.1 pp, Brier +3.9-5.5% [study:ict_time §0.3]. The horizon-matched unit cuts the expanded-tercile bias from −8.2 pp to −1.3 to −3.2 pp [study:quant_regime §0.6]. A, strong.
- **Intraday "regime" information is mostly time of day:** 0 of 8 pre-registered cells survive against a time-of-day baseline; the state predicts absolute range only weakly (R² ≤ 0.07 at H = 20, ≤ 0.03 at H = 60) [E4 R10.5, §6.1]. A, moderate.
- **Compression carries no direction:** NR7 breaks 0.482-0.515 [study:quant_regime §0.8]; compression vs expansion breakouts show no OOS difference [E4 §5.3]; part of the magnitude difference is estimator noise (a constant-volatility random walk gives a 1.13× ratio) [atlas:09 table]. C, moderate (direction).
- **Short-term range bursts help:** pools are hit at 1.13× the distance-matched rate when the 3-bar mean true range exceeds 1.25 × ATR14 [study:smt_inter §0.4]. A, moderate.
- **Implied volatility:** second-order intraday (+0.3 to +1.6% log loss over the clock), strong at daily horizons (VIX1D −5.4% log loss for 1-day touches); realised variance is 0.51-0.66 × VIX², so raw IV overstates touch probability [study:x1_implied_vol §0.1-0.4]. A, moderate.
- **Estimated dealer gamma** is a volatility variable: SPX daily range/ATR20 falls from 1.154 (low-gamma quintile) to 0.803 (high), t −10.8 beyond VIX-implied σ (n = 2,665 days, one index, 2011-2026) [study:x1_positioning §0.1]. The gamma series is a vendor estimate (GEX), not observed dealer positioning. A, moderate.
- **Events:** the CPI/NFP 08:30 bar carries 3.9× (median 6.7×) the variance of the same hour on other days; FOMC 14:00 4.8× [study:x1_implied_vol §0.6]. A, strong (mechanism).
- **ADR is a unit, not a cap:** Brownian motion with stochastic volatility reproduces the real ADR profile (P(≥ 1 ADR) 42.5% vs 38.5-45.8% on 8 markets) [study:session_stats §0.3].
- **Volatility-scaled position sizing** is part of the time-series-momentum construction (Moskowitz et al.) [atlas:10]; the team has not tested sizing rules (APEX is an indicator).

**Failure regimes.** A raw ATR percentile on intraday charts (it measures the clock); roll gaps inflate σ (κ = 0.86 on GC 1H vs 1.39-1.54 on clean data) [study:skeptic §2.4 C]; events without a calendar; Bollinger bandwidth mixes trend and volatility; GARCH maximum likelihood is not feasible in Pine.

**Incompatibilities.** Volatility is direction-free and compatible with every school as a unit. Conflicts appear only when a school converts a volatility event into a direction: squeeze → breakout direction, displacement → bias, climax → reversal (K14). Compression appears under many names (§6 F12).

**What APEX takes.** The forward-variance unit, the clock, the deseasonalised state with hysteresis, the shock flag and gap handling. **INCLUDE-CORE**, VOL/M1/M2/M4/M7/M9. Event variance and an implied-volatility blend. **INCLUDE-OPTIONAL**, VOL/M9. The compression-vs-extension label as a reason code without direction. **INCLUDE-CORE**, VOL. NR7, Bollinger bandwidth, ADX, CHOP and Hurst as switches. **EXCLUDE**.

---
## 4. Incompatibilities: why methodologies cannot be combined indiscriminately

### 4.1 Three kinds of conflict

1. **Directional conflict.** Two schools read the **same observable state** and predict opposite directions. Example: price has trended up and sits near the top of its range; trend following says buy, mean reversion and ICT premium say sell. Averaging their votes produces a number near zero that looks like "low conviction" while hiding that both readings were tested and neither carries information intraday.
2. **Double counting.** Two schools read the **same quantity** under different names and both vote the same way. Example: an order block, a demand zone and the last opposing candle are one price region; RSI, Bollinger %b and premium/discount are one location number (§6). Adding them inflates confidence without adding evidence (APEX ∞ §35.15).
3. **Epistemic conflict.** A discretionary school allows the reading to change after the outcome is known ("that was not a real order block"; "displacement decides whether it was a sweep or a breakout"). A systematic test needs a frozen rule. Mixing the two lets hindsight leak into the record.

### 4.2 Pairwise matrix

| ID | Conflict | The shared observable state | Opposite readings | What the evidence says | Resolution in APEX |
|---|---|---|---|---|---|
| **K1** | Trend following vs mean reversion | Price extended in the direction of the recent move | Continue / revert | Neither is supported intraday at APEX horizons. A trend/range switch cannot arbitrate: label persistence equals window mechanics, and conditioning momentum on the label is not supported (CME 1h even reverses) [E4 §5.5; N6]. The two coexist at different timescales: weak trends revert below about 15-30 minutes and persist from hours to years (Safari & Schmidhuber 2025) [study:academic_sr S21]. On BTC 1H both features are present at once (M⊥ +0.047, S⊥ −0.053) [atlas:10 §4.4] | **No regime switch.** One learned direction model holds T, M and S⊥ as features with zero prior weight; the data choose the sign per chart and horizon, behind the gate (MTH-2, MTH-3) |
| **K2** | Breakout vs fade (turtle soup, spring, failed auction, S/R bounce) | Price trades through a level | Continuation / reversal | Post-sweep race 0.497-0.510 [study:skeptic C4]; reclaim-and-reversal fails its pre-registered rule [E3 B.2]; NR7 breaks 0.482-0.515 [study:quant_regime §0.8]; close-based breakouts come back inside 53-62% vs a 48-53% null [study:price_action §0.9] | Destination and reaction are separate processes (spec §4.8). The trade-through is recorded; FAILED / ACCEPTED is assigned only when knowable. No direction vote from either reading (MTH-4) |
| **K3** | ICT premium/discount vs momentum and 52-week-high anchoring | Price near the top of a range | Sell (premium) / continue | Reversal-side sweeps continue more (+1.7 to +5.1 pp) [study:ict_liq §0.3]; in the IPDA 20-day range premium shows momentum (+5 to +15 pp) [study:ict_pd §0.5]; 52-week-high nearness predicts continuation in stocks (George & Hwang 2004) | Premium/discount becomes a geometry readout (the driftless race value that the weak extreme goes first; inside the range only, n/a outside it; see §3.1). No direction vote |
| **K4** | AMT acceptance vs ICT sweep-and-reverse | Closes beyond a reference level | Continuation / reversal after a reclaim | Acceptance: CME −4.3 pp, BTC +2.3 pp (sign flips by asset class) [study:amt_profile §0.5]; ICT rejects lean continuation (+1.5 ± 0.7 pp) [study:ict_liq §0.2] | Both are ledger bits measured per chart. No static mapping in either direction |
| **K5** | Wyckoff spring/upthrust vs breakout trading | A break of a range edge | Buy the spring / sell the breakdown | Spring excess +0.007 to +0.022 ± 0.03-0.04 [study:wyckoff_sd §0.1]; breakdowns do not continue (K2) | Both labels are allowed, each with zero weight and its measured per-chart rate against geometry |
| **K6** | "Outermost pool is the draw" (ICT, DOL v2) vs nearest-first geometry | Several unswept pools stacked on one side | Target the far pool / the near pool | Inner pools are always touched first by path continuity [study:skeptic §1.27]; path-crowding effects are small and change sign by market [study:academic_sr §0.4] | Rank by expected reach d·PoT (delivers the most ATR per target [study:competitors §2.2]); show a same-side ladder (TP1/TP2) instead of choosing a doctrine |
| **K7** | LVN rejection vs LVN fast travel vs FVG fill | A thin region (low volume at price, or a price gap) | Price rejects / passes quickly / returns to fill | LVN rejection +1.6 to +2.5 pp (weak); travel faster +7.9 pp [+0.5, +15.8] [study:amt_profile §0.7]; FVG reach equals distance [study:ict_pd §0.1] | One region object (§6 F2). Only the speed effect is a candidate feature; neither "reject" nor "fill" is assumed |
| **K8** | Volume confirmation (classical) vs low-volume test (Wyckoff) vs "high-volume breakouts fail more" (Bulkowski) | Volume on the break or test bar | High volume good / low volume good / high volume bad | Effort vs result and relative volume carry no measurable information at 5m, 1H or daily [study:wyckoff_sd §0.5] | Volume is a data-quality input and a context display, not a vote |
| **K9** | Divergence (RSI/MACD, SMT, breadth, delta) vs trend persistence | One series fails to confirm another's new extreme | Reversal / continuation | SMT 50.5% vs 50.8% [study:smt_inter §0.1]; breadth-divergent sweeps continued more [study:x1_internals §0.3]; the surviving cross-asset effect points to convergence of the laggard [study:smt_inter §0.3] | No divergence votes. The sister-swept PoT shift is the only cross-asset input, learned and small |
| **K10** | Micro reversal (scalping, 5m climax) vs higher-timeframe trend (swing, HTF bias) | A counter-move on a lower timeframe | Fade it / follow the HTF | Timescale dependence of trend and reversion [study:academic_sr S21]; the climax reversal exists at ≤ 5m in thin hours and turns into continuation on BTC 1H [study:wyckoff_sd §0.5]. Spec §11: if timeframes disagree, reduce confidence or stay neutral | Every directional feature carries a horizon class; disagreement across horizons lowers confidence, and the default is NEUTRAL (MTH-10) |
| **K11** | Killzone/session schools vs the volatility clock | Time of day | "Manipulation / raid windows" / variance | Session take rates within ±3 pp of a clock-matched null; macros and Silver Bullet null [study:session_stats §0.1; study:ict_time §0.6] | One time-of-day surface; session labels display-only. Never both a killzone multiplier and a clock |
| **K12** | Discretionary reading vs systematic validation (epistemic) | Any discretionary concept | Flexible, after-the-fact interpretation / frozen rule | A detector bug passed every statistical gate and was caught only by eye [study:skeptic §2.2]; the public SMC library uses future bars [study:smc_impl §0.1]; forking paths widen t-statistics by ≥ 30% per degree of freedom [study:skeptic §1.25] | One canonical variant per concept, documented alternatives, pre-registered tests; no reclassification after the outcome (MTH-12) |
| **K13** | Stat-arb convergence vs SMT reversal | A correlated pair where the laggard has not swept its twin | The laggard catches up / the leader reverses | Laggard pools are hit slightly more often (+1.5-1.9 pp; placebo ≈ 0); SMT reversal null [study:smt_inter §0.1, §0.3] | Only the measured convergence shift, ledger-calibrated; SMT reversal excluded |
| **K14** | Direction-free volatility vs "squeeze direction" | Low volatility (compression) | Volatility will rise / price will break in a direction | No directional difference between compression breakouts and expansion extensions out of sample [E4 §5.3]; NR7 breaks do not continue [study:quant_regime §0.8] | Compression feeds the volatility unit and the cone width only |
| **K15** | Reversion to value vs ADR exhaustion vs trend-day continuation | A day that has already moved far | Return to value / stop (range used up) / keep going | The prior-session value centre pulls slightly (settlement +3.45 pp) [study:classic_levels §0.3]; ADR exhaustion is false (extension +4-10 pp beyond the null) [study:session_stats §0.3]; intraday momentum exists but is narrow [atlas:10] | An optional value target with an honest PoT; no exhaustion cap; ADR is a unit |

### 4.3 Combination rules for APEX

These rules decide how methodology-derived features may be combined anywhere in APEX.

- **R1 · One direction model.** Directional evidence from every school enters one model (M3 BIAS), never parallel per-school votes. Every school-derived feature starts at zero weight and earns weight only through the per-chart prequential gate (calib_ml CAL-4 style): skill over geometry must pass a mirror-controlled, anytime-valid three-way verdict with a materiality margin (atlas 13 §3.16-§3.17), and only after ≥ 200 resolved events. *R10 correction: this rule previously copied atlas 10's "z ≥ 2 after ≥ 200 resolved events". Re-checked as data arrive, that test opens falsely: in R10's simulation (no skill, looks every 25 events from n = 200 to 5,000) it opened on 16.2% of paths, against 0.4% for a normal-mixture anytime boundary; the study measured 13.5% on 288 real null paths [study:skeptic §0.5]. Atlas 13 excludes the z ≥ 2 rule. The ≥ 200-event floor stays as a minimum sample, not as the test.*
- **R2 · No regime switching between opposing directional schools.** Trend/range labels may stratify the ledger and the display; they may not switch the sign or the logic of the direction model (K1; [E4 §6.5]).
- **R3 · Destination and reaction are separate processes.** No school's reversal or continuation reading of a sweep is hard-coded into target selection (K2, K4, K5; spec §4.8).
- **R4 · One price region counts once.** All school names that sit on one region (§6 F1-F4) collapse into one object with a list of labels. Confluence counts distinct **evidence types** (geometry, volatility, clock, a learned per-chart cell), not names.
- **R5 · One quantity counts once.** Indicators of one equivalence family (§6 F7-F12, F17) contribute through their representative only (for example T, M, S⊥; the volatility unit; the clock surface).
- **R6 · Conflicting readings produce NEUTRAL, not an average.** When two directional features of opposite sign both pass their gates on the same horizon, the setup score is capped and the output is NEUTRAL unless one of them has measured skill that the other lacks. *R10 clarification: features fitted jointly inside the one direction model of R1 (for example T, M and S⊥) are not "conflicting readings": their net forecast already weighs them (on BTC 1H, M⊥ continuation and S⊥ reversion coexist as features of one model, §3.9). For those, the output is NEUTRAL when the net forecast's interval includes zero. The cap-and-NEUTRAL rule applies to separately gated cells or readings that the model does not fit jointly. "Measured skill that the other lacks" means incremental skill in a nested comparison (one feature added to a model that already holds the other), since both have passed their own gates.*
- **R7 · Horizon tags.** Every directional feature carries its horizon class (≤ 30 minutes, hours, days, weeks). Features compete only within a horizon; disagreement across horizons lowers the Forecast Quality Score.
- **R8 · Volatility is shared, not voted.** Volatility events (displacement, climax, breakout, squeeze, abnormal move) change the unit, the cone and the tradeability gate. They never add directional weight on their own (K14; §6 F8, F12).
- **R9 · Frozen definitions.** Each discretionary concept has one canonical variant in the code, with its alternatives documented in the atlas. Changing the variant is a new pre-registered experiment, not a setting tweak (K12).
- **R10 · Level-5 interpretations are never shown as facts.** Intent words ("smart money", "manipulation", "composite operator", "institutional") do not appear in labels, alerts or tooltips except in a clearly marked "school terminology" note.

---

## 5. Cross-methodology table

"Predictive class·grade" is the class and grade of the school's main predictive claim at APEX horizons (minutes to a few days). Decision abbreviations: CORE = INCLUDE-CORE, OPT = INCLUDE-OPTIONAL, RES = RESEARCH-ONLY, EXCL = EXCLUDE.

| Methodology | Objective core (O) | Proxy only (P) | Subjective residue (S) | Strongest evidence for (with n) | Strongest evidence against (with n) | Predictive class·grade | Typical failure regime | APEX decision | Modules |
|---|---|---|---|---|---|---|---|---|---|
| ICT | FVG, OB/breaker variants, pools, sweeps, BOS/MSS, sessions, IPDA | Mitigation/rejection blocks, AMD, inducement, dealing-range choice | PD-array ranking, profiles, quarterly theory, "algorithm" | Stop clusters (Osler, ~9,700 orders); clock (ES 09:30 4.7×) | Pools +0.1 ± 0.4 pp (n 52,762); FVG 73.0 vs 72.9% (38,114); AMD 46.9% (N 484); E3 H1-H6 all fail | C, moderate-strong (null) | Trends, price discovery, hindsight array selection | Zones/pools CORE with zero weight; time → clock CORE; rest EXCL from scoring | ZONE, M4, STRUCT, VOL |
| SMC | BOS/CHoCH (close-based), internal/external, strong/weak extremes, OB variant | Inducement | "Institutional footprint" | CHoCH continuation 53.7% (n 1,016; post-hoc hypothesis) | 44 detectors, 2.2 M events, none beats random; D 47.4-52.7% on 8 markets | C, moderate (null) | Chop, ties, look-ahead backtests, object floods | Structure engine CORE as context; direction vote RES; IDM EXCL | STRUCT, M3, M8 |
| Wyckoff (+ Seiden S/D) | Range box, SC/BC, AR, ST, spring/UT, SOS/SOW, S/D zones | Test on low volume, effort/result, P&F count | Phases, accumulation/distribution, composite operator | 5m price-only climax +6.6 ± 2.5 pp; overnight +9.2 ± 3.1 (n 231) | Spring excess +0.007 ± 0.032 (n 209); S/D zones 10,019 at random-level reach | C, moderate (null); climax A moderate at ≤ 5m (thin-hours split post hoc, one 4-month sample) | Trends, 1H+, BTC continuation, tick volume | Box CORE; labels OPT; climax RES; phases/CO/P&F EXCL | STRUCT, UI, M8 |
| Auction Market Theory | Acceptance/rejection, failed auction, value migration, IB/range extension, open types | Balance/imbalance, initiative/responsive, poor highs | — (aggressor intent) | Open-drive +6.2 ± 2.2 pp (n 134, one dataset); intraday momentum R² 1.2% OOS | Value migration χ² 1.05; 80% rule 61.9 vs 54.0% (n 42); acceptance sign flips (CME −4.3, BTC +2.3) | C, moderate | Tick volume, 24h markets, > 30m charts | Vocabulary OPT; balance → vol state CORE; IB CORE; bits RES; 80% rule EXCL | VOL, M2, M4, M8 |
| Market Profile (TPO) | TPO POC/VA, IB, day types (ex post) | Single prints from bars, shapes | — | IB broken 96-98% of days (descriptive) | IB extremes at random rates; shapes −2.4/−1.9 pp | E (definition); C moderate (forecast) | Crypto sessions, ETH/RTH, DST | IB CORE; display OPT; shape forecasts EXCL | M4, UI |
| Volume Profile | POC, VA, naked POC (given a profile) | Profile construction on bars, HVN/LVN | — | Faster through LVN +7.9 pp [+0.5, +15.8] (n 794) | Naked POC 85 vs 84% (721 sessions); prior POC 83.6 vs 84.7%; thin-path −5.5 pp (z −2.6) | C, moderate; LVN speed D weak (R10: was A) | Tick/fragmented volume, coarse bars | Display OPT; levels EXCL; path cost learned CORE | UI, M4, M8, M0 |
| Price action | Pivots, HH/HL, S/R from extremes, prior-period extremes | Fibonacci/measured-move leg choice, Brooks strength, patterns | Elliott counts | Osler 2000: 60.8 vs 56.2% (10,000 placebo sets); prior RTH close +3.4 ± 1.3 pp (n 968); leg-reach readout calibrated | Fibonacci bump 0.85-1.11 vs placebo 0.85-1.23 (~39,000 legs); AB=CD 0.49-0.50; Always-In +0.2 ± 0.5 pp (n 10,169) | S/R A strong but small; ratios C moderate-strong | Price discovery, hindsight patterns | Pivots/S/R CORE; projection fallback CORE; value target OPT; ratios EXCL | STRUCT, M4, M5 |
| Trend following | TSMOM, MA/Donchian, structural trend state | "Trend regime" label | "Trend has ended" | TSMOM 58 futures (1-12 months); BTC ER near-miss +0.35 [+0.09, +0.60] | Trend features ≤ 0.25% OOS log-loss gain (23 series); label = window mechanics; fast-signal Sharpe 0.84 → 0.12 after 2009 | A strong (monthly); C strong (intraday) | Intraday, small-tick, chop | T candidate CORE; daily TSMOM OPT; intraday signals EXCL | M3, M2, M7 |
| Mean reversion | RSI, %b, EMA stretch, S⊥ | Choice of mean; "range" licence | "Overextended" | Climax overnight +9.2 ± 3.1 (n 231; post-hoc split); BTC S⊥ IC −0.053 ± 0.007; Heston et al. (< 1 h) | Index-futures S⊥ n.s.; ADR exhaustion false (+4-10 pp); RSI(2) PF 0.87-0.97 (claim) | A moderate (thin hours, crypto); C moderate (index futures) | Trends, news, liquid hours, costs | S⊥ candidate CORE; EXTENDED descriptor CORE; climax RES; fixed fades EXCL | M3, M5, M8 |
| Momentum | All oscillators, T/M/S⊥, divergence | "Exhaustion" | — | 52-week-high WML 0.45-1.23%/month; intraday momentum R² 1.2% OOS; BTC M⊥ +0.047 | 0 of 14 families pass after costs (947 days); E1 momentum path 6-23% worse; 15 indicators ≈ 3 factors | A strong (monthly); C moderate (intraday) | Intraday after costs, indicator stacking | T/M/S⊥ CORE; session momentum RES; stacks/votes EXCL | M3, M7 |
| Breakout | Breaks, Donchian, ORB, compression | Volume confirmation | — | Stop cascades +0.27 to +2.35 hundredths of a percent (15 min-2 h, FX); post-sweep range +15-23% | TRB not OOS after 1986; NR7 0.482-0.515; E4 R3 null; MNQ ORB T 0.88 | C, moderate-strong (direction); A moderate (magnitude) | Costs, slippage, BTC fails, ranges | Events CORE (no weight); compression label CORE; direction vote EXCL | STRUCT, VOL, ALERT, M4 |
| Swing trading | Pivots, protected/weak extremes, race geometry | "Quality" pullback | — | Race calibrated 65.3 vs 65.8% (n 12,148) | 2022 model PF 0.74-0.87; management < 0.01R (61,804 records) | D; edge claims C moderate | Sold as an edge; gaps | Setup geometry CORE; swing template CORE; edge claims EXCL | M5, M11, M8 |
| Scalping | Micro pivots, tick size, cost in R | Order flow from bars | Tape reading | Tick-size reversion ≤ 15-30 min (mechanism) | Median cost 0.027R (5m); −0.25R over 41,541 trades (unverified) | D; C moderate after costs | Costs, delayed feeds, ties | Scalping template CORE; tradeability gate CORE; micro events OPT | M11, M9, M0 |
| Statistical arbitrage | Return correlation, beta, residual, lead-lag, SMT | Cointegration in Pine | Spread "fair value" | Pairs ~11%/yr daily equities 1962-2002 (A only); sister-swept +1.5-1.9 pp | Bar-scale lead-lag null (48 tests); SMT 50.5 vs 50.8% (n 16,258) | A strong (daily equity pairs); C moderate (intraday SMT, lead-lag) | Correlation breaks, async closes, single-chart limit | Reference context OPT; sister shift OPT; pairs RES; SMT EXCL | M10, M4, MV |
| Quantitative systematic | Every rule (by construction) | — | Researcher degrees of freedom | Calibrated surfaces (slope 0.93-1.04); pre-registered nulls; combinations beat complexity (M4) | Snooping; ungated learners −3.6 to −5.5% log loss; peeking 13.5% false edge | A strong (as a method) | Over-fitting, look-ahead, non-stationarity | Validation stack CORE; strategy twin OPT | MV, M8, M6 |
| Market microstructure | Round-number grid, sweep mechanics, tick size, intrabar order | Delta proxies (60-66% sign agreement), footprint (plan-limited) | Intent | Osler 2003 order book; Kavajecz & Odders-White 84%; intrabar rule 0.887 vs 0.806 | Absorbed sweeps lean continuation (+4.7 ± 2.2 pp); liquidation heatmap +0.7 ± 0.8 pp (n 10,792) | E/A strong (mechanism); C moderate (candle-based order-flow claims) | No L2/aggressor data, delayed feeds | Mechanism rules CORE; delta label OPT; footprint and intent EXCL | M0, M1, M4, M9 |
| Liquidity-based (DOL) | Pools, clustering, lifecycle, sweep taxonomy, reach backbone | Amount of resting liquidity | Intentional stop runs | Mechanism strong; EQ 1H +0.29 logit (Holm p 0.007); d·PoT delivers 1.20 ATR vs 0.80 nearest | Pools at random-level rates; competitor rules = baseline (14 sets); E3 all fail | E strong (mechanism); A strong (geometry backbone); C (labels) | Price discovery, roll gaps, no horizon | Core of APEX: geometry-first Draw Score CORE; modifiers learned | M4, M8, M6, UI |
| Volatility-based | TR, ATR, u_H, deseasonalised state, clock, compression, IV | Event variance (manual) | "Regime" beyond volatility | Persistence 0.49-0.80; clock hour bias 7.3 → 2.1 pp; GEX t −10.8 (n 2,665) | Compression has no direction (E4 R3; NR7); intraday regime info ≈ time of day | A strong | Raw ATR percentile intraday, roll gaps, events w/o calendar | Unit/clock/state CORE; IV/events OPT; NR7/BBW/ADX switches EXCL | VOL, M1, M2, M7, M9 |

---
## 6. Same evidence under different names (not independent confluence)

Spec §5: "Do not count multiple overlapping names for the same price region as independent confluence." Spec §8: related measurements are "not … completely independent confirmations." APEX ∞ §35.15: "Never count the same underlying information several times as independent confluence." This section lists the equivalence families: concepts from different schools that measure the same price region, the same event or the same quantity. Inside a family the names are labels of **one** piece of evidence.

### 6.1 Measured overlaps (R5b-T1, mechanics only)

**Method.** I froze one objective definition per school (definitions in the script header, `scratchpad/r5b_tools/r5b_overlap.py`) and measured how often they mark the same bars. Highs are shown; lows are mirrored and pooled. Rates are per 1,000 side-bars. "P(B | A)" is the share of A-events that are also B-events on the same bar; "±2" allows B within two bars. No outcome is computed.

**A · Probe-and-reclaim ("sweep") family.** A1 = ICT/SMC sweep with a same-bar close back below an unswept confirmed p = 5 pivot. A2 = Brooks-style failed breakout of the 20-bar high. A3 = AMT "look above and fail" at the prior-session high. A4 = Wyckoff upthrust proxy (40-bar box no taller than 8 ATR).

| Dataset | Rates A1 / A2 / A3 / A4 | P(A2 \| A1) same bar / ±2 | P(A2 \| A4) same bar / ±2 | P(A1 \| A4) same bar / ±2 | P(A3 \| A1) same bar / ±2 |
|---|---|---|---|---|---|
| NQ 1H (17,428 bars) | 24.5 / 55.4 / 49.0 / 23.4 | 0.64 / 0.78 | **0.92 / 0.96** | 0.39 / 0.56 | 0.40 / 0.56 |
| NQ 5m (59,940 bars) | 24.9 / 58.5 / 13.5 / 31.8 | 0.63 / 0.79 | **0.94 / 0.97** | 0.32 / 0.49 | 0.05 / 0.08 |
| BTC 1H (78,997 bars) | 25.0 / 44.7 / 38.7 / 22.7 | 0.63 / 0.76 | **0.93 / 0.96** | 0.41 / 0.56 | 0.32 / 0.44 |

Reading: the Wyckoff upthrust proxy is almost a strict subset of the Brooks failed breakout. About two thirds of ICT sweeps are failed 20-bar breakouts on the same bar, and about four in five within two bars. The AMT prior-session version overlaps strongly on 1H and weakly on 5m, where the prior-session high is usually far away. The schools describe one mechanical event (a probe beyond a recent reference high, then a close back below it) with different reference levels.

**B · Location-in-range family** (Spearman correlation at every usable bar). B1 = ICT premium/discount in the dealing range between the last confirmed pivot high and low.

| Pair | NQ 1H (n 17,294) | NQ 5m (n 59,569) | BTC 1H (n 78,778) |
|---|---|---|---|
| Premium/discount vs Stochastic %K(14) | 0.79 | 0.81 | 0.80 |
| Premium/discount vs 50-bar Donchian position (IPDA-like) | 0.81 | 0.79 | 0.74 |
| Premium/discount vs RSI(14) | **0.88** | **0.89** | **0.86** |
| Premium/discount vs Bollinger %b(20, 2) | 0.84 | 0.88 | 0.88 |
| Premium/discount vs (close − EMA20)/ATR14 | **0.88** | **0.90** | **0.88** |
| RSI(14) vs (close − EMA20)/ATR14 | 0.98 | 0.98 | 0.98 |
| Stochastic %K vs Bollinger %b | 0.90 | 0.92 | 0.89 |
| Share of bars with price inside the dealing range | 0.65 | 0.64 | 0.69 |

Reading: ICT's structural "discount" and the mean-reversion trader's "oversold" are, statistically, the same variable. "Discount plus RSI oversold" is one piece of evidence. Williams %R (= %K − 1) and Fibonacci retracement depth (= 1 − premium/discount) are exact identities and need no measurement. Price sits outside the ICT dealing range on 31-36% of bars, where premium/discount is an extrapolation.

**C · Impulse-bar family.** C1 = ICT displacement (DOL v2 rule: body ≥ 1.2 ATR, body/range ≥ 0.6). C2 = Brooks-style strong trend bar (range ≥ 1.5 ATR, close in the top quarter). C3 = Wyckoff price-only climax (new 20-bar extreme, range ≥ 2 ATR, close back in the opposite half). C4 = abnormal move (TR ≥ 2 ATR). C5 = the middle candle of an FVG (≥ 0.15 ATR).

| Dataset | Rates C1 / C2 / C3 / C4 / C5 | P(C2 \| C1) | P(C4 \| C1) | P(C5 \| C1) | P(C1 within ±2 \| C3) |
|---|---|---|---|---|---|
| NQ 1H | 38.7 / 58.1 / 9.7 / 95.9 / 68.5 | **0.87** | 0.63 | 0.62 | 0.44 |
| NQ 5m | 30.9 / 41.2 / 4.1 / 48.1 / 71.2 | **0.81** | 0.45 | 0.68 | 0.44 |
| BTC 1H | 29.3 / 38.0 / 6.8 / 64.3 / 56.4 | **0.77** | 0.59 | 0.74 | 0.40 |

Reading: 77-87% of ICT displacement bars are Brooks-style strong trend bars, and 62-74% of them create an FVG. A Wyckoff climax never coincides with a same-direction displacement bar on the same bar (by construction: opposite close location), yet 40-44% of climaxes have a displacement bar within two bars. (R10: the script compares same-side events only. A climax bar that makes the new extreme and then closes far back can also be an opposite-direction displacement bar; that coincidence was not measured.) The same volatility burst is read as "displacement" (continuation) by one school and as "climax" (reversal) by another. Every climax is an abnormal-move bar by construction (its range condition implies TR ≥ 2 ATR).

**Limits of R5b-T1.** The A2, A4 and C2 rules are my operational proxies; other reasonable choices would change the numbers, not the conclusion that the families overlap heavily. Sides are pooled; windows overlap; three datasets only (NQ 2022-2025 and BTC 2016-2025). It measures definitions, not predictive value.

### 6.2 The equivalence families

| Family | Names across schools | Underlying quantity | Measured overlap or identity | How APEX counts it |
|---|---|---|---|---|
| **F1 · Displacement-origin zone** | ICT/SMC order block; "last opposing candle"; Seiden demand/supply zone (base before departure); propulsion and mitigation blocks; Wyckoff LPS/BUEC origin; breaker (the same zone after failure); "decision point" | The price range of the bar(s) before an impulse | 64-71% of live order blocks overlap a liquidity-pool band (definition-dependent); about 64% of all zone/pool objects share a region with another family; raw/merged region ratio 1.97-2.07 [atlas:05 headline 4, R3a-T2]. R10: those are upper bounds from chained merging; under atlas 05's proposed merge rule the ratio is 1.56-1.65 and 51-53% of objects share a region [atlas:05 R10 re-run]. S/D zones and OBs are both reached at random-level rates [study:wyckoff_sd §0.7; study:skeptic C8] | One zone object per region; names as labels; zero intrinsic weight |
| **F2 · Thin region** | FVG, BISI/SIBI, imbalance, inefficiency, liquidity void, volume imbalance, implied FVG, single prints (TPO), LVN (partly), "gap" (classical) | A price range traded briefly or not at all | 62-74% of displacement bars are FVG middle candles (R5b-T1 C); 15-22% of FVGs sit in runs (voids) [atlas:05 table] | One region object; only the opposing-region path count and LVN travel speed are candidate features |
| **F3 · Swing-extreme liquidity** | Buy-/sell-side liquidity pool, swing high/low, resistance/support, Dow pivot, Williams fractal, Darvas box top/bottom, Wyckoff range edge, AR/SC extreme, "old high", "stop cluster" | A confirmed local extreme | The same pivot computation; S/R memory and pool reach measured on the same objects [study:academic_sr; study:ict_liq] | One pool object (atlas:03 F14) |
| **F4 · Equal extremes** | Equal / relative-equal highs and lows, double top/bottom, "engineered liquidity", ICT "primed" pools, Kavajecz-Odders-White support ("lowest bid reached at least twice"), AMT poor high/low (partly) | Two or more extremes within a tolerance | Identical by definition up to the tolerance; Pine's tie rule makes 12-41% of pivots "equal prints" on coarse ticks [study:smc_impl §0.5] | EQ count on the one pool; the only pool attribute that survives Holm (1H) |
| **F5 · Probe-and-reclaim** | Liquidity sweep, stop run, turtle soup, Judas swing, Wyckoff spring/upthrust/shakeout, Brooks failed breakout, AMT look-above-and-fail, SMC "inducement taken", liquidity grab, "trap" | A trade-through of a reference level followed by a close back inside | R5b-T1 A: 92-94% of upthrust events are failed breakouts; 63-64% of sweeps are failed 20-bar breakouts (76-79% within ±2 bars) | One sweep event, classified once by the 7-class taxonomy (atlas:03 F19) |
| **F6 · Structural break** | BOS, CHoCH, MSS, Wyckoff SOS/SOW / jump across the creek, Dow trend confirmation, range breakout, Donchian / trading-range break, AMT range extension and acceptance, CISD | A close beyond a reference extreme | SOS/SOW is "the same object as a range-edge BOS with displacement" [atlas:06 table] | One break event per reference level and side |
| **F7 · Location in range** | ICT premium/discount/equilibrium, Fibonacci retracement depth, OTE band, consequent encroachment (zone level), Wyckoff 50% AR level, Stochastic %K, Williams %R, Donchian position, and (measured) RSI, Bollinger %b, EMA stretch | Where the close sits relative to a recent range or mean | R5b-T1 B: Spearman 0.74-0.90 between premium/discount and the oscillators; Williams %R and retracement depth are identities | One location feature (S⊥ for direction; range position as a geometry readout) |
| **F8 · Impulse bar** | ICT displacement, SMC impulse, Brooks strong trend / breakout bar, Wyckoff climax (opposite close), SOS bar, wide-range bar, abnormal move, momentum candle | A bar with a range or body large relative to recent volatility | R5b-T1 C: 77-87% of displacement bars are strong trend bars; climaxes cluster within two bars of displacement bars (40-44%) | One volatility-event family (VOL), direction-free |
| **F9 · Trend indicators** | EMA stack, EMA slope, EMA separation, MACD line, ROC, RSI, DMI, regression slope, signed efficiency ratio, VWAP as a vote | Weighted sums of past price changes (kernels) | 15 indicators ≈ 3 principal components (88-92%); kernel theory matches measured correlations [atlas:10 §4.1-4.2] | T, M, S⊥ only |
| **F10 · The clock** | ICT killzones, sessions, macros, Silver Bullet; AMT opening auction and open drive; ORB timing; "London raids Asia"; U-shaped intraday volatility | Time-of-day variance and flow | Session statistics within ±3 pp of a clock-matched null; macro windows show no volatility bump [study:session_stats §0.1; study:ict_time §0.6] | One time-of-day surface |
| **F11 · Prior value centre** | Volume POC, TPO POC, session VWAP, prior settlement, pivot point PP, CPR central pivot, prior-day mid (D-EQ), prior RTH close | The centre of the previous session's trading | Placebo levels near the PP show the same pull as the PP: "a prior value centre effect, not a formula effect" [study:classic_levels §0.3] | One optional value target |
| **F12 · Compression** | NR7/NR4, inside bar, Bollinger squeeze / bandwidth, TTM squeeze, DOL v2 "coil", Wyckoff cause building, AMT balance, triangles and flags, low ATR percentile | Low recent volatility relative to longer volatility | The TTM squeeze is equivalent to σ_close/ATR < 0.75 [atlas:09 table] | One volatility state (deseasonalised) |
| **F13 · Opening range** | Opening-range high/low, initial balance, ORB levels, the first session range (Asia in ICT), "opening print" | The extremes of the first N minutes of a session | Definitions differ only in N and the session anchor | One opening-range level pair per session |
| **F14 · Higher-timeframe bias** | HTF structure bias, HTF EMA trend, Dow primary trend, ICT daily bias, IPDA range position, slow TSMOM | The sign of the slow trend | Each is a slow-trend kernel or a slow structure state; the daily-bias close rule equals its shuffle null [study:ict_liq §0.7] | Slow T on daily+ charts; HTF structure as context |
| **F15 · Failure to confirm (divergence)** | RSI/MACD divergence, SMT divergence, breadth divergence, delta divergence, Wyckoff effort-vs-result divergence | One series does not confirm another's new extreme | Different data, so not literally the same evidence, but the same claim structure; every tested variant is null or reversed (K9) | No divergence votes |
| **F16 · Round numbers** | Psychological levels, "00/50" levels, ICT "institutional levels", quarter levels, Murrey-math grid (partly) | Price clustering at round values | Osler's order data; round numbers as geometry, not magnets [study:orderflow_micro §0.8] | One round-number grid (zone caps), no score |
| **F17 · Stretch** | RSI overbought/oversold, Bollinger %b extremes, distance to EMA or VWAP in σ, Keltner extremes, "EXTENDED", ADR used | Distance from a short-term mean in volatility units | RSI vs EMA stretch 0.98 (R5b-T1 B) | S⊥ only |
| **F18 · Projected destination** | DOL target, measured move, AB=CD, Fibonacci extension, ICT standard-deviation projections, P&F count, IPDA extreme | Where price "should" go | Projection levels are reached at random-level rates, flat across ratios [study:price_action §0.6] | One target per side, ranked by expected reach |

**Counting rule for APEX (R4, R5).** A setup's confluence counts **distinct evidence types**, not names: (1) geometry (distance, race, reach); (2) volatility (unit, state, events); (3) the clock; (4) a learned per-chart cell that passed its gate; (5) a conditional external input that passed its gate (funding, sister state, implied volatility). Two labels from the same family never count twice. A label without a passed gate never counts at all; it is shown as a reason code.

---

## 7. Recommendations for APEX (ranked)

| Rank | ID | Recommendation | Decision | Module | Evidence |
|---|---|---|---|---|---|
| 1 | MTH-1 | One deduplicated price-region object across all schools (pools, FVGs, OBs, S/D zones, value levels); school names stored as labels; each region counted once | INCLUDE-CORE | ZONE, M4 | Raw/merged region ratio 1.56-1.65 under atlas 05's merge rule (1.97-2.07 by chaining, an upper bound); 64-71% of OBs overlap pools (definition-dependent) [atlas:05, with its R10 re-run]; R5b-T1 |
| 2 | MTH-2 | One direction model; every school-derived directional feature (structure, P/D, trend, stretch, sweeps, sessions) starts at zero weight and is applied only after the per-chart gate | INCLUDE-CORE | M3, M8 | Ungated learners lose 3.6-5.5% log loss; gated ≤ 0.3% [study:calib_ml §0.2]; structure vote 47.4-52.7% [study:ict_struct] |
| 3 | MTH-3 | No regime switch between trend-following and mean-reversion logic on trend/range labels; labels are descriptive only | EXCLUDE (the switch); INCLUDE-CORE (descriptive label) | M2, M3 | Label persistence = window mechanics; R5 not supported [E4 §5.5]; N6 |
| 4 | MTH-4 | Destination (DOL) and reaction (DOL.REACT) as separate processes; no school's reversal or continuation reading hard-coded | INCLUDE-CORE | M4 | Post-sweep race 0.497-0.510; E3 H2 fails; spec §4.8 |
| 5 | MTH-5 | School-neutral backbone: forward-variance unit, intraday clock, first-passage geometry, empirical touch surface | INCLUDE-CORE | VOL, M1, M4 | N1, N2, N5; clock hour bias 7.3 → 2.1 pp |
| 6 | MTH-6 | An equivalence-family registry (the §6.2 table as code constants); confluence counts distinct evidence types only | INCLUDE-CORE | M4, M5 | §6; APEX ∞ §35.15 |
| 7 | MTH-7 | When opposing directional readings both pass their gates on one horizon, output NEUTRAL instead of averaging | INCLUDE-CORE | M3, M5 | K1-K5; spec §13.3 ("Neutral is a legitimate output") |
| 8 | MTH-8 | Volatility events (displacement, climax, breakout, squeeze, abnormal move) form one direction-free family that changes the unit, cone and tradeability gate | INCLUDE-CORE | VOL, M7, M9 | R5b-T1 C; E4 R3; NR7 null |
| 9 | MTH-9 | Momentum only through T, M and S⊥; no indicator stacks or "k of n agree" votes | INCLUDE-CORE (factors); EXCLUDE (stacks) | M3 | 15 indicators ≈ 3 factors; 3-of-3 vote fired 0 times in 3 years [atlas:10; inspect] |
| 10 | MTH-10 | Horizon tags on every directional feature; disagreement across horizons lowers the Forecast Quality Score | INCLUDE-CORE | M11, M3, M6 | Safari & Schmidhuber timescales; climax 5m vs 1H sign change |
| 11 | MTH-11 | The validation stack of quantitative systematic trading (pre-registration, walk-forward with purge, mirror-controlled anytime-valid three-way verdicts, DSR/PBO, costs, Holm/BH) applied to every methodology claim | INCLUDE-CORE | MV, M8, M6 | N8; mirror cuts false alarms to 0.3-0.7% [study:skeptic] |
| 12 | MTH-12 | Freeze one canonical variant per discretionary concept, with alternatives documented in the atlas; a change of variant is a new experiment | INCLUDE-CORE | all | K12; SMC library look-ahead; OB detector bug caught only by eye |
| 13 | MTH-13 | Tradeability gate for short-horizon modes: expected movement in u_H vs costs; scalping signals shown as "not tradeable" when costs dominate | INCLUDE-CORE | M9 | Median cost 0.027R (5m); 0 of 14 intraday families pass after costs |
| 14 | MTH-14 | School vocabulary as labels and alerts with zero weight (ICT, SMC, Wyckoff, AMT, Brooks names), each label able to show its measured per-chart rate vs geometry | INCLUDE-OPTIONAL | UI, ALERT, M8 | User vocabulary; honest display |
| 15 | MTH-15 | Small conditional effects as gated ledger cells: thin-hour climax reversal, prior-session value centre, crypto funding, sister-swept state, US cash-open drive, EQ on 1H | RESEARCH-ONLY (cells); INCLUDE-OPTIONAL once a cell passes | M8, M4 | Each 2-9 pp, conditional, single-sample or asset-specific |
| 16 | MTH-16 | Daily/weekly time-series-momentum arm on daily and higher charts only | INCLUDE-OPTIONAL | M3 | TSMOM 1-12 months; fast-signal decay after 2009 |
| 17 | MTH-17 | Pairs/cointegration and lead-lag as offline research and diagnostics only | RESEARCH-ONLY | MV, M10 | Bar-scale lead-lag null; single chart cannot trade a spread |
| 18 | MTH-18 | Exclude from scoring: Fibonacci/harmonic/Elliott ratios, AMD, macros, Silver Bullet, quarterly theory, P&F counts, profile shapes, the 80% rule, SMT reversal, candlestick votes, divergence votes, ADR caps, fixed killzone multipliers | EXCLUDE | — | §3 evidence for each |
| 19 | MTH-19 | Exclude Level-5 intent language (smart money, manipulation, composite operator, institutional) from labels, alerts and tooltips | EXCLUDE | UI | APEX ∞ §1.3; spec §4.6, §6, §25 |

---

## 8. Pre-registered experiments (proposed for Phase 6)

Each experiment is written so it can be frozen before any outcome is computed. All use the data lab loaders, the E3/E4 splits (in-sample / out-of-sample / untouched holdout where available), day-block or week-clustered uncertainty, and Holm correction within the experiment.

| ID | Hypothesis | Outcome | Horizon | Baseline | Metric | Pass criterion | Data |
|---|---|---|---|---|---|---|---|
| MTH-X1 | A trend/range-switched rule (momentum in TREND, reversion in RANGE; ER20 and ADX hysteresis labels) beats always-momentum, always-reversion and no trade after costs | Signed forward return in u_H units, sign(C_t − C_{t−20}) for momentum and its negative for reversion; net R of the matching bracket | H = 20 and 60 bars | Always-momentum, always-reversion, zero, sign-flip null | Mean signed return difference (switch − best fixed rule) with day-block bootstrap CI; Holm over 3 data families × 2 horizons × 2 labels; DSR | Difference > 0 with Holm-adjusted CI excluding 0 out of sample in ≥ 2 of 3 families, same sign in sample, and net expectancy > 0 after costs. Prior: fail ([E4 §5.5]) | NQ/ES/YM/RTY/CL/GC 5m and 1h; BTC 1h (E2/E4 loaders) |
| MTH-X2 | A price region carrying k ≥ 2 school names has no more reach or first-touch reaction than a one-name region, given its width and distance | Touch within H (reach); ±1 u race from the first touch (reaction) | H = 30 bars | Random region of the same width at the same distance, clock- and volatility-matched (N1, N10) | Excess (pp) by k = 1, 2, 3+; logistic slope on k with week-clustered SE | "Names add information" only if the slope on k > 0 with Holm p < 0.05 on both 1H and 5m and in ≥ 2 asset classes; otherwise names stay labels (MTH-1, MTH-6) | Same |
| MTH-X3 | Given an ICT same-bar sweep (A1), the extra school flags (A2 failed breakout, A3 prior-session look-above-and-fail, A4 Wyckoff upthrust) do not change the post-event race | Opposite pool first within 60 bars | 60 bars | Horizon-conditioned driftless race geometry; A1-only events (E3 H2 design) | Excess over geometry (pp) per flag combination; Holm over 7 combinations | "Independent information" only if a combination differs from A1-only by > 2 pp with Holm p < 0.05 both in and out of sample | Same |
| MTH-X4 | The conditional drift after an impulse (displacement / leg extension) reverses at short horizons and continues at longer ones, with an asset-specific crossover | Signed forward return in u_H after the event | 5, 15, 30, 60, 120, 240 minutes; 1 day | Sign-flip null; clock-matched random bars | Mean signed return per horizon with block-bootstrap CI; the horizon of the sign change | A sign change between ≤ 30 minutes and ≥ 2 hours that holds in both halves of the sample and in ≥ 2 asset classes; then M3 horizon tags use it. Otherwise horizon tags stay descriptive | NQ 1m 2022-2025 resampled; CME 1m Jan-Apr 2026; BTC 1h |
| MTH-X5 | Short-horizon reversal (price-only climax, residual stretch) is positive in thin hours and ≤ 0 in regular hours, net of costs | 50% retrace before the extreme is retaken; net R of a fade bracket | 30 bars (5m) | Clock-slot shuffle null; regular-hours events | Excess (pp); net R with the TM-8 cost model; Holm over 2 features × 2 windows | Overnight excess > 0 with CI excluding 0 on an untouched holdout and net R > 0 after costs; otherwise RESEARCH-ONLY | Holdout: NQ 1m 2022-2025 resampled to 5m, and any CME 1m data after 2026-04. *R10 correction: this cell named CME 1m Jan-Apr 2026 as the holdout, but that window is the discovery sample of the climax effect (wyckoff_sd's CME 5m set is resampled from 1-minute bars, 2026-01 to 2026-04), so it cannot be its holdout. NQ 1m 2022-2025 is also declared as holdout by other experiments (atlas 06/07); record each use in the shared E5 registry.* |
| MTH-X6 | Classical strategy families (daily TSMOM, 20-bar Donchian breakout, 15-minute ORB, RSI(2) reversal, 20/50 MA cross) have no positive net expectancy out of sample intraday; daily TSMOM is positive on daily charts | Net R per trade; annualised Sharpe | Family-specific | Zero; buy-and-hold; random entry with the same exposure (mirror) | Mean net R with block-bootstrap CI; DSR across families; PBO by CSCV over each family's parameter grid | DSR ≥ 0.95 and holdout CI lower bound > 0. Whatever the outcome, the families become rows of APEX's strong-baseline league table | CME 5m/1h, BTC 1h, SPX/NDX daily |
| MTH-X7 | The beta-adjusted log spread of same-source pairs (ES-NQ, GC-SI, YM-ES) mean-reverts intraday fast enough to beat the costs of both legs | Spread return over H; cointegration in each half | 4-24 bars (15m/1h) | Zero; shuffled-pair placebo; random entry | AR(1) half-life; net return per trade with two-leg costs; Engle-Granger p per half | Net return CI > 0 out of sample and cointegration in both halves. Even then RESEARCH-ONLY (a single chart cannot hold a spread) | CME same-source 15m/1h pairs (R7 data) |
| MTH-X8 | Prior settlement, prior-day mid, pivot point, prior-day VWAP and prior POC are one "value centre" effect | Touch within H | H = 8 and 24 bars (1H) | Blended-unit distance baseline; placebo levels near the prior close | Incremental logit of each level given the best single level; Holm | "Separate effects" only if a second level adds Holm p < 0.05 on both CME and BTC; otherwise one value target (MTH-15) | CME 1h, BTC 1h (classic_levels datasets) |
| MTH-X9 | ICT premium/discount adds nothing to which side is taken first beyond race geometry plus S⊥ | Weak-side-first race within H | H = 30 bars | Geometry + S⊥ logistic model | Out-of-sample log-loss change when premium/discount is added; Diebold-Mariano with HAC | Log-loss gain ≥ 0.25% with DM p < 0.05 (Holm) on both 1H and 5m; otherwise premium/discount stays a readout (K3, F7) | Same as MTH-X1 |

---
## 9. Data requirements

| Need | Why | Status |
|---|---|---|
| Back-adjusted continuous futures with roll flags | TradingView continuous futures are not back-adjusted by default; the GC 1H study file interleaves two contract months and corrupted several results (−4 pp baseline bias; invalid crowding numbers) [study:skeptic §2.4 D; study:academic_sr data note] | Data lab has guards (E2 loader); a clean multi-year CME 1m set is still missing |
| Multi-year intraday CME data beyond 2026Q1 | The 1-minute CME window is one quarter (Jan-Apr 2026); MTH-X4 and MTH-X5 need an untouched holdout | NQ 1m 2022-2025 exists; other CME 1m history does not |
| True aggressor-side and order-book data (offline) | To test any order-flow claim (absorption, initiative, delta); bar proxies agree with the true delta sign only 60-66% | Only Binance BTC taker volume was available to the study; none for CME |
| Exchange and session calendars, DST, stub days | Session-based schools (ICT, AMT, Market Profile) are wrong without exact windows (76% of 1H days wrong with bar-open membership) | Partly in the asset-specific study proposals |
| Event calendar (manual input in Pine) | Event variance (CPI/NFP 3.9×, FOMC 4.8× the same hour) | Pine has none; user-entered windows |
| Crypto funding and open-interest history | The crypto funding crowding cell (MTH-15) | Binance data used by the x1_positioning lens |
| Implied-volatility indices (VIX, VIX1D, VIX3M, VXN) | The volatility-based methodology's optional IV blend | Available as TradingView symbols for US indices |
| Same-source pair data | MTH-X7 (stat-arb) | R7's 15-minute same-source pairs |
| Long daily histories | Daily TSMOM arm (MTH-16, MTH-X6) | SPX/NDX daily 1999-2018 in the study; longer futures history not yet in the data lab |
| Forward (realtime) ledger records | The only true out-of-sample evidence for any per-chart claim | Requires the shipped indicator and server-side alerts (x1_tv_validation TVV design) |

## 10. Limitations and open issues

1. **The x1_retail_schools lens never produced a report.** Its raw outputs exist (`study/x1rs_tools/out_*.txt`: TheStrat, full-timeframe continuity, TD Sequential, Hurst cycles, Ichimoku/Murrey/Darvas/Square-of-9 levels) but no researcher reviewed them. I cite only the level-touch summary, marked unverified. TheStrat and TD Sequential are therefore not audited here beyond "price action, untested by a reviewed study".
2. **Atlas documents 01 (market mechanics), 02 (microstructure), 08 (volume and VWAP) and 16-18 were not in `MARKET_KNOWLEDGE_BASE/` when I wrote this.** Microstructure and volume definitions point to the study reports. When those documents land, the "formal definition" pointers in §3.16 and §3.6 should be updated. *R10: all six now exist. R10 updated the §3.16 pointers to atlas 02 (§3.8, §3.13, §3.16). The §3.6 pointers still go to atlas 07 and the study; atlas 08 (volume and VWAP) was not cross-checked.*
3. **E1's red-team verdict was not found.** E1 is cited as results with an unconfirmed R10 status. E2, E6, E7, E9, E10, E12, E15 and E16 had no results; their outcomes (structure rules, momentum factors, VWAP, setups, ML models) could move items between RESEARCH-ONLY and INCLUDE-OPTIONAL. *R10 update (2026-12-03): E1 now has a written verdict, "confirmed with corrections" (§R.5, §R.6). E6-E10, E12 and E15-E17 now report results that this document does not integrate. The headlines R10 read support its conclusions:*
   - *E7: BOS/CHoCH follow-through 0 of 10 tests pass out of sample [E7 B0 item 2];*
   - *E8: level type (weekly, daily, session) carries no reach information beyond distance, volatility and time of day (0 of 11 types), and the nearer level wins 66-70% of races, as gambler's-ruin geometry predicts [E8 B.0 item 1];*
   - *E9: 0 of 38 registered "useful" momentum verdicts at both horizons, and ten trend votes carry about 1.9-2.0 effective votes [E9 B7, B9];*
   - *E15: no ML model is justified; direction at 20/60 bars is 0 of 12 for every model; the structure, trend, momentum and volume feature groups contribute on 0-1 of 12 datasets [E15 headline];*
   - *E16: 0 of 59 setup cells qualify as BUY/SELL after costs [E16 headline].*

   *Two qualifications:*
   - *(i) E7 Q1: fractal swing levels are traded through 2.1-2.4 pp less often than a random level at the same distance within 10 bars. Against each market's own null this is established on BTC 1h, and directionally consistent but not significant on CME and NQ. It qualifies §3.7's "≈ 0 at 5m and above" for BTC 1h only.*
   - *(ii) E8: the US cash-open effect replicates but is variance timing, not a directional drive (see §3.1, C5).*

   *E8, E9, E10, E12 and E17 had no written R10 verdict when R10 read them.*
4. **Untested by the team:** candlestick patterns, RSI/MACD divergence (R10: RSI divergence has since been tested in E9 B8, null; MACD divergence has not), harmonic patterns, Elliott waves, P&F count targets, volatility-scaled position sizing. They are graded from external sources or left at "none".
5. **Source status.** Several literature numbers come through the study reports: Gatev, Goetzmann & Rouwenhorst (2006) was read by the smt_inter researcher A only; Mahadzva (SSRN 7430998) is a single-author preprint graded weak-moderate; the 2022-model 1-minute result (−0.25R over 41,541 trades) is unverified. Vendor studies that the skeptic's researcher B re-fetched (Nordman FVG/OB, Trader Markus) are marked so where cited.
6. **R5b-T1 is mechanics only, with my own proxies** for the Brooks failed breakout, the Wyckoff upthrust box and the strong trend bar. It shows that the definitions overlap; it says nothing about predictive value. MTH-X2 and MTH-X3 test whether overlapping names add information.
7. **Per-chart power is low.** The on-chart ledger's minimum detectable effect is 5.5-9.5 pp per 5,000 bars (anytime-valid), while the best-supported school effects are 2-5 pp [study:skeptic §0.7]. Most school features will therefore stay at zero weight on most charts. This is intended. Pooled evidence must come from the offline harness and the strategy twin [study:x1_tv_validation].
8. **Spec tension (owned elsewhere).** The spec asks for one green/red forward path; E1 found that no drift method beats the zero-drift random walk. How trend-following or momentum readings appear in the path is decided in the forecasting atlas (12) and Phase 4, not here.
9. **Horizon scope.** The verdicts here are for minutes-to-days horizons on liquid futures, FX and crypto. Some methodologies (time-series momentum, 52-week-high anchoring, pairs convergence) have strong support at daily-to-monthly horizons in other markets. That support does not transfer automatically to APEX's intraday use.

## 11. Sources

**Study reports opened in this session** (`/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study/`): `skeptic.final.md` (all but the Pine sketches of its proposals), `academic_sr.final.md` (§0-§3), `competitors.final.md` (§0-§2) (read in depth); `ict_liq.final.md`, `ict_pd.final.md`, `ict_struct.final.md`, `ict_time.final.md`, `smc_impl.final.md`, `wyckoff_sd.final.md`, `amt_profile.final.md`, `orderflow_micro.final.md`, `quant_regime.final.md`, `quant_pot.final.md`, `calib_ml.final.md`, `price_action.final.md`, `classic_levels.final.md`, `bias_dol.final.md`, `session_stats.final.md`, `smt_inter.final.md`, `trade_mgmt.final.md`, `asset_specific.final.md`, `x1_behavioral.md`, `x1_implied_vol.md`, `x1_internals.md`, `x1_positioning.md`, `x1_tv_validation.md` (executive summaries and cited sections). Raw, unreviewed: `x1rs_tools/out_t6_levels.txt`, `out_t1c_strat_robust.txt`, `out_t4_td.txt`.

**APEX documents opened in this session:**
- Governing specifications: `dev-notes/brief/APEX_ULTIMATE_SPEC.md` (§0-2, §20-25 and the domain sections), `dev-notes/brief/APEX_INFINITY_SPEC.md` (§1.1-1.3, §6, §35), `dev-notes/HANDOFF.md`, `apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md` (methodology-matrix references).
- Atlas: `apex/MARKET_KNOWLEDGE_BASE/03_liquidity_theory.md` (feature list), `04_market_structure.md` (methodology sections), `05_ict_smc.md` (headline, §1.3, §2), `06_wyckoff.md` (§2), `07_auction_market_theory.md` (§2), `09_volatility.md` (§2, §7), `10_momentum.md` (§3 stretch, TSMOM, intraday momentum, factor set; §4), `11_statistical_mathematics.md` (module map, section list), `12_forecasting.md` and `13_probability_calibration.md` (section lists), `15_intermarket.md` (§1, §2, I6), `apex/APEX_KNOWLEDGE_BASE/17_TIME_SERIES/TIME_SERIES.md` (cointegration status).
- Experiments: `apex/research/experiments/E1_forecast_paths.md` (§3-§10), `E3_dol_hypotheses.md` (B.0, B.2, R10.4), `E4_regime_calibration.md` (§5.3, §5.5, §6, R10.5); pre-registrations only when the author read them: E2, E6, E7, E9, E10, E12, E15, E16 (R10 later read the result headlines of E6, E7, E8, E9, E15 and E16; see §10 item 3).
- `apex/research/WORKSPACE_INSPECTION.md` §7; `apex/legacy/README.md`.

**This role's code and output:** `scratchpad/r5b_tools/r5b_overlap.py` → `scratchpad/r5b_tools/out_r5b_overlap.txt` (R5b-T1; uses `apex/validation/python/experiments/E2_signals/e2data.py` unchanged).

**Primary literature, as cited through the study reports and atlas documents** (verification status as those reports give it):
- Market mechanism and S/R: Osler (2000) FRBNY EPR 6(2) [re-fetched by the skeptic's B]; Osler (2003) J. Finance 58(5) / FRBNY SR125 [re-fetched by B]; Osler (2005) JIMF 24(2) [via ict_liq B]; Kavajecz & Odders-White (2004) RFS 17(4) [A read]; Garzarelli et al. (2014) Sci. Rep. 4:4487 and Chung & Bellotti (2021) arXiv 2101.07410 [re-read by B]; Jung & Lee (2026) arXiv 2610.34787 [abstract]; Cont, Kukanov & Stoikov (arXiv 1011.6402) [abstract]; Chakrabarty, Pascual & Shkilko (2015) JFM 25.
- Trend, momentum and reversion: Moskowitz, Ooi & Pedersen (2012); Kurth et al. (2026); Levine & Pedersen (2016); George & Hwang (2004) J. Finance 59(5); Li & Yu (2012) JFE; Safari & Schmidhuber (2025) arXiv 2501.16772 [full text, study-verified]; Heston, Korajczyk & Sadka (2010) [abstract, study-verified]; Portnaya (2026); Gao, Han, Li & Zhou (2018); Baltussen, Da, Lammers & Martens (2021) JFE; Li, Sakkas & Urquhart (2022); Le (2026) [via quant_regime B].
- Technical rules and evaluation: Brock, Lakonishok & LeBaron (1992); Sullivan, Timmermann & White (1999) J. Finance 54(5); Lo, Mamaysky & Wang (2000) J. Finance 55(4); Zapranis & Tsinaslanidis (2012); Bailey, Borwein, López de Prado & Zhu (2014); Harvey & Liu (2020); Chen & Zimmermann (2022); Coqueret (2023) [abstract, B]; Darmanin (2026) arXiv 2607.20093 [re-read by B]; Gençay (2026) arXiv 2608.27734 [abstract, B]; Johari, Pekelis & Walsh (2017) [re-read by B]; Howard et al. (2020, 2021); Makridakis, Spiliotis & Assimakopoulos (2018, 2020).
- ICT/SMC tests: Taylor (2026) arXiv 2610.35887 [re-read by B]; Mesfin (2026) arXiv 2605.04004 [re-read by B]; Tangirala (2026) SSRN 7483658 [abstract re-fetched by B]; Mahadzva (2026) SSRN 7430998 [abstract re-fetched by B]; Barot (2026) SSRN 7148099 [abstract re-fetched by B]; Nordman Algorithms FVG and OB studies [re-fetched by B]; Trader Markus S&P FVG test [re-fetched by B].
- Statistical arbitrage: Gatev, Goetzmann & Rouwenhorst (2006) RFS 19(3) [smt_inter A only]; Do & Faff (2010) FAJ 66(4) [smt_inter B]; Huth & Abergel (2014) arXiv 1111.7103 [study-verified]; Chordia, Roll & Subrahmanyam (2002, 2005) JFE.
- Price action: Glattfelder, Dupuis & Olsen (2011) [full text, price_action B]; Batchelor & Ramyar; Brown, Goetzmann & Kumar (1998) J. Finance 53(4); Filimonov & Sornette (2011).
- Volatility and implied volatility: Andersen & Bollerslev (1997); Driessen, Lin & Van Hemert (2013) RoF 17(1); Ni, Pearson, Poteshman & White (2021) RFS; Poon & Granger (review, via x1_implied_vol).
- Behaviour: Fischbacher, Hoffmann & Schudy (2017) RFS; Dietvorst, Simmons & Massey (2015).

No web search was run for this document: every external source above was opened by a study researcher or an atlas author, as marked, not by me in this session.

---

## Red-team review (R10)

Reviewer: R10 (independent red team and QA). I did not write this document. There were three passes: 2026-11-30, 2026-12-01 and 2026-12-03. The first two made the in-place corrections in §0-§2 but never appended this section; the third pass completed §3-§11 and wrote it. Every correction in the body is marked "R10".

**Verdict: PASS WITH FIXES.** The audit's structure and its main conclusions stand:
- objective is not the same as informative;
- volatility structure and first-passage geometry are the strong, school-neutral backbone;
- no regime switch between opposing directional schools;
- one deduplicated region object and one gated direction model.

No conclusion or recommendation changes rank or decision. The fixes are:
- stale numbers that sibling atlas reviews had already corrected;
- one gate rule that contradicted the document's own evidence;
- one holdout that was the discovery sample;
- a unit ambiguity in u_H;
- several grades or provenance notes that needed qualifying;
- the experiments that have reported results since the author wrote.

### What R10 checked

1. **Completeness against spec §2.2.**
   - All 18 required methodologies have an entry, each with claims, an O/P/S objectivity table, evidence for and against, failure regimes, incompatibilities and APEX decisions.
   - The spec items "do not combine indiscriminately" and "objective vs subjective per methodology" are covered by §4 and the objectivity tables.
   - This is the §2.2 matrix, not a per-feature atlas entry, so the Phase 3 per-feature fields live in the atlas entries it points to (format note in §1.2). No methodology or required element was missing. R10 added no new entries.
2. **Fact check.**
   - A script (`scratchpad/r10_mth3/numcheck.py` → `out_numcheck.txt`) confirmed that about 340 quoted numbers occur in the study report each one cites, across 25 reports. All were present. This is a presence check only, and weak for short tokens.
   - R10 then read the context of about 45 claims in the reports themselves, among them: Osler 2000/2003/2005, Safari & Schmidhuber, the AMD/Taylor figures, the clock gains, intrabar order, the delayed feed, session membership, breakers, the price-discovery shares, inducement saturation, the iFVG rate, the IPDA momentum, Tangirala, M4, the MDE, effective symbols, dealer gamma, ADR, IV/VIX², funding, settlement, prior RTH close, Mahadzva, the FCA notices and the climax data window.
   - 25 E1/E3/E4 numbers were located in the experiment files.
   - R10 cross-read the R10 sections of atlas 02, 04, 05, 06, 07, 09, 10, 13 and 15 for corrections to numbers quoted here. Five such corrections had not been carried over.
3. **Maths and real-time knowability.**
   - The touch and race formulas are dimensionally consistent: d is in ATR, κ = √(8/π) ≈ 1.596 is the mean Brownian bar range in σ, and P = 2Φ(−κd/√H).
   - The identities hold: Williams %R = %K − 1; retracement depth = 1 − premium/discount; TTM squeeze ⇔ σ/ATR < 0.75 when the band centres coincide; driftless win rates 1/(1 + 1.5) = 0.400 and 1/(1 + 0.2) = 0.833.
   - R5b-T1 is causal: pivots are used only after confirmation at j + p; pools are tested before newly confirmed pivots are added; the 20/40-bar extremes use bars up to t − 1; ATR14 uses t − 1.
   - Findings: the u_H unit ambiguity (changes, item 14) and the premium/discount race outside the range (item 6).
4. **Pine feasibility.** Checked against the docs mirrors:
   - `request.footprint()`: Premium/Ultimate only, and one unique call per script (`writing_scripts/limitations.md`);
   - the broker-emulator intrabar rule, "open nearer the high → O-H-L-C" (`concepts/strategies.md`);
   - `backadjustment` and the absence of an event-time calendar (earlier pass).

   The CME 10-minute delay comes from the study; the docs say only "may be delayed".
5. **Honesty.**
   - Intent wording appears only as quoted school vocabulary or in exclusion rules.
   - The document calls nothing a probability except model probabilities whose calibration the study measured, and the label gate is now consistent throughout.

### Numerical worked examples (recomputed by R10)

Script `scratchpad/r10_mth3/r10_mth3_checks.py` → `out_r10_mth3_checks.txt`, run with `python -I`. An earlier pass's script is `scratchpad/r10_mth2/r10_mth_checks.py` → `out_r10_mth_checks.txt`.

| # | Check | Result | Consequence |
|---|---|---|---|
| V1 | Horizon-conditioned race vs b/(a+b), Gaussian walk, H = 30 | (1σ, 3σ): −2.1 pp (discrete-monitoring overshoot); (2σ, 6σ): +1.7 pp; (3σ, 9σ): **+11.8 pp** (65% decided); symmetric barriers ≈ 0 | "Up to 9 pp" is the study's grid maximum, not a bound. N2 and the "Scores" paragraph were qualified |
| V2 | R1 gate "z ≥ 2 after ≥ 200 events", re-checked every 25 events to n = 5,000, no skill (8,000 paths) | Ever opens **16.2%** (2.3% at one fixed look); normal-mixture anytime boundary 0.4% | R1 rewritten to the atlas 13 §3.16-§3.17 mirror-controlled anytime verdict |
| V3 | EXTENDED (\|C − EMA20\| ≥ 2u) on a driftless walk | Per-bar unit (κσ): fires on 13.4% of bars; H-bar unit σ√H: 0.09% at H = 12, 0% at H = 30 | Unit stated as per bar; noise floor disclosed |
| V4 | Effective symbols n/(1 + (n − 1)ρ̄) | 4 at ρ̄ 0.37 → 1.90; 6 at ρ̄ 0.18 → 3.16 | Matches x1_tv_validation |
| W1 (earlier pass) | 2Φ(−κd/√H), H = 30, κ = 1.39 / 1.54 / 1.60 | 0.80 / 0.78 / 0.77 at 1 ATR; 0.61 / 0.57 / 0.56 at 2; 0.45 / 0.40 / 0.38 at 3 | Matches N1's measured ranges |
| W2 (earlier pass) | Bailey et al. MinBTL for 45 trials | E[max z] ≈ 2.24 → about 5.0 years | Matches N8 |
| W4-W6 (earlier pass) | d·PoT maximiser; premium/discount = race inside the range; intrabar order | x* = 0.752·σ√H (PoT 0.452); 0.208 / 0.501 / 0.792 at x = 0.2 / 0.5 / 0.8; 0.887 vs 0.806 | Consistent with §3.1, §3.16 |

**R5b-T1 reproduction.** R10 re-ran `scratchpad/r5b_tools/r5b_overlap.py` (`scratchpad/r10_mth3/rerun3.txt`). Its output is **identical** to the author's `out_r5b_overlap.txt`, and every value in the §6.1 tables matches it.

### Changes made

**Earlier R10 passes (2026-11-30 / 2026-12-01), in §0-§2:**
1. Provenance table:
   - all 18 atlas documents now exist;
   - E1 now has a written verdict ("confirmed with corrections", §R.5-§R.6) with power and DSR qualifiers.
2. "Scores are not probabilities":
   - the label gate now points to atlas 13 §3.18, which supersedes E4 §6.4;
   - the race and touch-surface calibration statements were qualified (pooled over 8 markets; the horizon-conditioned race; −4.25 pp on the roll-gapped GC file).
3. §0:
   - E1 qualifiers added;
   - the atlas 05 overlap figures are marked as chained-merge upper bounds (1.56-1.65 and 51-53% under the proposed rule);
   - the upthrust ⊂ failed-breakout figure is marked largely definitional;
   - "doubles" became "about 1.6-2×";
   - the E4 R5 null is marked as absence of evidence (18 cells; BTC ER near-miss).
4. §1.2 format note added, including the Pine availability statements checked against the docs mirrors.
5. N1:
   - the κ theory value was explained;
   - the constant-variance assumption and the clock requirement were stated;
   - the touch values were recomputed.
6. N4: DSR caveat on CME 5m, and "slightly but significantly worse in 11 of 36 cells".
7. N8:
   - the internally inconsistent family count was flagged;
   - MinBTL recomputed.

**This pass (2026-12-03):**
1. Provenance: E6-E10, E12 and E15-E17 now report results that this document does not integrate. The verdict status of each is listed.
2. "Scores" paragraph and N2: "up to 9 pp" is the study's grid maximum, not a bound (V1).
3. §0 item 3, §3.3 evidence and §5 rows: the thin-hours climax split is post hoc, from one 4-month CME 5m sample (2026-01 to 2026-04). The grade is split: A moderate for the pooled effect; weak-moderate for the split.
4. §3.1 sessions: added E8's 80.2% (764 NQ days) and the exactness condition.
5. §3.1 C5, cash-open drive: marked as one post-hoc sample. Added E8's replication, which finds variance timing, not a directional drive, and a 40-55% specification artefact.
6. §3.1 premium/discount readout, and K3: valid only inside the range (price is outside on 31-36% of bars); unbounded-horizon race; a K3 estimate, so no % label before the §3.18 gate.
7. §3.1 C2: Mahadzva's best results fail the deflated Sharpe ratio (skeptic C4).
8. §3.3: Bulkowski 74-91% → 57-91% (atlas 06 R10).
9. §3.4: open types are "the project's first statistic (none published)", n = 134 decided sessions, and failed on the 2026 block (atlas 07 R10).
10. §3.6 and §5: the LVN speed claim is regraded from A weak to **D weak**. The +7.9 pp is "faster than HVNs", from a secondary write-up; A's own test found 7-9% more volatility at 15 minutes and none at 1H (atlas 07 R10 items 4 and 10).
11. §3.7: Osler 2000 "A, strong" is qualified as one FX sample, 1996-98, with a small effect.
12. §3.9:
    - BTC S⊥ now carries atlas 10's microstructure-origin caveat (runs z +21, VR < 1);
    - Safari & Schmidhuber's "A, strong" is qualified as one paper, not replicated by the team;
    - the EXTENDED descriptor's unit and its 13% random-walk firing rate were added (V3).
13. §3.10: E9 B8's null RSI-divergence test was added. §10 item 4 was updated to match.
14. §3.18: the u_H row now separates the per-bar form √(ATR14·ATR100) from the H-bar clock form C·√V(H), whose per-bar equivalent is u_H/√H. Distance thresholds here mean the per-bar unit.
15. §3.11: the London ORB figure is marked unverified (vendor figure; atlas 04 R10).
16. §3.14: correlation instability corrected from 3.2-4.0× to **1.3-2.7×** against fat-tail nulls (atlas 15 R10 item 1).
17. §3.15: the 1.9 effective symbols are marked indicative, and the figure was recomputed (V4).
18. §3.16:
    - pointers now go to atlas 02 (§3.8, §3.13);
    - the 60-66% delta agreement is scoped to BTC against true taker flow (52-74% against a tick-rule reference elsewhere);
    - "exactly 0.887 vs 0.806" became "about" (simulation values);
    - the emulator rule was confirmed in the docs.
19. §3.17: the probability-label sentence still quoted E4 §6.4's looser figures. It now points to atlas 13 §3.18, consistent with the top of the document.
20. §3.18: dealer gamma is marked as a vendor estimate (GEX), one index, 2011-2026.
21. §4.3 R1: the "z ≥ 2 after ≥ 200 events" gate was replaced by the mirror-controlled anytime-valid verdict (atlas 13 §3.16-§3.17); ≥ 200 events stays as a floor (V2). This contradicted MTH-11 and the document's own peeking evidence.
22. §4.3 R6: clarified that jointly fitted features of one model (T, M, S⊥) are not "conflicting readings". NEUTRAL applies when the net forecast's interval includes zero, and cap-and-NEUTRAL applies to separately gated cells. "Skill the other lacks" means incremental skill in a nested comparison.
23. §6.1 C reading: the "never coincides" statement is limited to same-direction displacement; opposite-direction coincidence was not measured.
24. §6.2 F1 and §7 MTH-1: atlas 05's chained-merge figures are marked as upper bounds, with 1.56-1.65 under the proposed rule.
25. §8 MTH-X5: the named holdout (CME 1m, Jan-Apr 2026) is the climax effect's discovery sample. It was replaced by NQ 1m 2022-2025 and post-2026-04 CME data, with a shared-registry note.
26. §10 items 2-4 and the §11 experiment line were updated for the new atlas documents and experiment results.

### Residual concerns (not fixed here)

1. **New experiment results are summarised, not integrated.**
   - E6, E7, E8, E9, E10, E12, E15, E16 and E17 should be read in full by the integrator.
   - E7 Q1 (fractal levels hold 2.1-2.4 pp more than random within 10 bars, established on BTC 1h) and E8 (cash-open is variance timing) could refine §3.7 and MTH-15.
   - E8, E9, E10, E12 and E17 had no written R10 verdict when read.
2. **The u_H ambiguity originates in atlas 09 and 10**, which use "u_H" both for the per-bar cheap form and for the H-bar clock form, for example "S_t = δ(C_t − EMA20_t)/u_H". Phase 4 must fix one unit per formula in APEX_MATHEMATICS.md; otherwise the EXTENDED flag and S⊥ change scale by about √H depending on which VOL form wins the per-chart scorecard.
3. **Atlas 10 still specifies the z ≥ 2 prequential gate** (its items 2 and 7 and MOM-X6), and atlas 13 excludes it. This document now follows atlas 13. The conflict must be resolved in the feature registry.
4. **Grades inherited from the study** were kept where the study graded a single external paper "strong": Osler 2000, Safari & Schmidhuber 2025, Osler 2005. They are qualified, not downgraded. R10 did not re-open those papers; the study's B re-fetched Osler 2000.
5. **R5b-T1 is reproducible but proxy-dependent.** A2, A4 and C2 are the author's operational choices; sides are pooled and windows overlap. Its overlaps describe definitions only.
6. **Not re-checked by R10:** the classifications in each objectivity table, beyond spot checks; every "[atlas:NN]" pointer name; the literature list in §11 (no primary source was opened in this pass; every external source rests on the study researchers' verification as marked); atlas 08's volume/VWAP definitions for §3.6.
7. **N8's retail-family count** ("4 refuted, 2 inconclusive" for five families) stays flagged as internally inconsistent in the study. The paper was not re-opened.
8. **The R1 gate floor (≥ 200 resolved events)** combined with the per-chart MDE of 5.5-9.5 pp means most school features will never open on one chart. The document states this (§10 item 7), and it is intended, but users must be told that the direction model is expected to stay at zero weight intraday.
