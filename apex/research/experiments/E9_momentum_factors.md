# E9_momentum_factors: trend / momentum redundancy, consolidated factors, out-of-sample value, RSI divergence (R6)

Key: `E9_momentum_factors`. Code: `apex/validation/python/experiments/E9_momentum_factors/`. Outputs: `.../out/` (git-ignored).

Status: PRE-REGISTRATION written 2026-11-27 ~09:56 UTC, before any feature or outcome of this experiment was computed. Only data formats were inspected: columns, time zones, row counts, gaps and roll candidates. The SHA-256 of section A is stored in `out/prereg.sha256` with a UTC timestamp before the first run. Results are appended in section B. Any change from section A is listed in section C ("Deviations").

Status update 2026-11-30: COMPLETE. The first attempt was stopped by a usage limit after writing section A and a draft `e9lib.py`; no outcome had been computed. On resume, section A was checked unchanged against its stored hash (`ffcdd398…`, 2026-11-27T09:56:41Z). The draft library was audited and kept (primitives) or extended (data repair, divergence events). A data defect found in the CME 1h files was repaired before any outcome was computed (C1). The conventions the analysis needed were frozen in `out/deviations_preoutcome.md` (SHA `a5722f58…`, 2026-11-30T09:57:55Z) before the first outcome statistic. Then everything in A6-A9 was run. Results are in B, deviations in C, design implications in D, caveats in E, and reproduction steps in F.

Status update 2026-12-03: **red-team verified by R10** (last section). The pipeline reproduces exactly from the raw files and has no lookahead; every verdict and every design implication stands. Two corrections: (1) the 24 H = 60 P-ICs rest on a block bootstrap that is anti-conservative on the short OOS segments, and with calibrated sampling SDs 0 to 13 of them survive depending on the null model, all in the one CME 1h episode; (2) the T5 plain-Wilson counts are not valid because the outcomes overlap. Inline notes are marked **[R10]**.

**Executive summary (all numbers out of sample unless marked IS):**
1. **Redundancy (Q1).** The 22 directional trend/momentum features hold about 2.6 effective dimensions (eigen participation ratio 2.51-2.75 in all 15 datasets).
   - PC1 alone explains 55-59%; 3 components reach 80%.
   - 68 of 231 pairs are redundant (|ρ| ≥ 0.7, and ≥ 0.5 in every dataset), e.g. slope200~dist200 0.99, dist20~RSI 0.98, slope50~MACD 0.98, RSI~+DI−−DI 0.93.
   - At the 0.5 cut there are only two clusters: momentum *change* (acc20, accroc, dmacdh, macdh, roc10) and *everything else* (trend level and stretch).
2. **Consolidated factors (Q2).** TREND is near-orthogonal to the other two. The pre-registered A-set fails its own orthogonality rule: MOMCHG~STRETCH median |ρ| = 0.50 > 0.3. An exploratory Gram-Schmidt version (MOMCHG⊥) fixes this (IS |ρ| ≤ 0.14 everywhere). Exact formulas are in D1.
3. **Predictive value (Q3).** **No raw feature, factor, cluster factor or principal component is "useful"**: 0 of 38 signals at H = 20 and 0 of 38 at H = 60.
   - At H = 20 there is not a single P-IC in 570 OOS tests. 4.6% have |z| > 1.96, which is the null rate (IS: 20%).
   - The only P-ICs are 24 at H = 60. 23 are reversion-signed trend/momentum ICs of −0.10 to −0.39 in the CME 1h OOS window Dec 2025-Apr 2026: YM_1h 20, RTY_1h 3. That is one market episode, not independent confirmations. The 2026 5m CME series show the opposite sign over the same months, and NQ 2024-25 shows ≈ 0. The 24th is ADX on 6B_5m.
   - **[R10]** These 24 come from E9's block bootstrap, which rejects 7-18% of true-null tests on the short OOS segments (nominal 5%). With calibrated sampling SDs the H = 60 count is 0 (simulated null, NQ placebo, mean of both placebos) or 13 (BTC placebo alone; YM_1h 12, RTY_1h 1). The 6B ADX P-IC never survives. "One episode, not useful" is unchanged. Of the four 2026 5m series, three (not all) have the opposite sign, and none has a CI excluding 0.
   - No regime (volatility, trend/range, session) gives a factor a reliable sign. There are 5 Holm-significant regime differences in 240 tests, the chance level.
   - No feature adds OOS value over the TREND-only baseline: 0 of 24 models × 2 H pass. The 22-feature ridge loses 0.008-0.014 IC.
4. **Vote inflation (T5).** The 10 classic votes have mean pairwise ρ = 0.43-0.48, so **N_eff ≈ 1.9-2.0 of 10** in every dataset. All 10 agree on 24.5-29.6% of OOS bars, versus 0.19-0.35% if independent (76-144×).
   - The realised hit rate is flat in |S| (|S| = 10 is no better than |S| = 1).
   - The registered "naive-Bayes exceeds the Wilson upper bound in ≥ 2/3 of datasets" rule is **not met** (5/15 at H = 20, 8/15 at H = 60). The votes have no skill, so the naive model is often confidently wrong in the other direction. The exploratory sign-agnostic version finds overconfidence in 13/15 and 14/15 datasets (6/15 and 9/15 after the design-effect correction).
   - **[R10]** Only the design-effect counts are valid: the plain Wilson interval ignores the 20/60-bar outcome overlap (design effect 7-34). Neither 6/15 nor 9/15 reaches 2/3. The robust part of T5 needs no interval: N_eff ≈ 2, agreement 76-144× independence, and a flat hit rate.
5. **RSI divergence (Q4).** 0 of 12 pre-registered tests pass.
   - On CME, confirmed-pivot divergences reverse first 50.5% of the time vs 50.2% for the same price pattern without divergence (base rate 50.0%); the 20/60-bar mean difference is −0.01 to −0.08 ATR, CIs include 0.
   - BTC is mixed in sign: +4.3 to +4.6 pp reversal-first, but a mean move of −0.23 to −0.46 ATR in the *continuation* direction.
6. **Weights.** **TREND, MOMCHG and STRETCH are all NEUTRAL (weight 0)** for directional bias at 20 and 60 bars, in every regime. Trend/momentum may be displayed as one descriptive context state, never as votes (D2-D4).

Prior knowledge used to write this (not re-tested here, cited):
- `quant_regime.final.md` (study): trend/range labels are not persistent states at DOL horizons; ER20 ≥ 0.40 fires on ~16% and ADX ≥ 25 on ~38% of random-walk bars; ADX keeps corr ≈ 0.22 at 28 bars even on a random walk; signed ER, EMA distance and +DI−−DI never improve OOS log-loss by more than 0.25%; rolling VR/Hurst are noise at chartable windows (SE of VR(4) on 96 bars ≈ 0.19).
- `bias_dol.final.md`: the engine's hard-coded structure/momentum side vote has coin-flip skill and costs 3.8-8.3 pp of first-touch accuracy versus first-passage geometry.
- `price_action.final.md`: chasing a leg at its extreme is not supported; momentum-type side votes carry no information.
- Literature in the study: trend vs reversion depends on time scale, with small coefficients (Safari & Schmidhuber 2025); intraday momentum is a session-timing effect (Gao et al. 2018; Baltussen et al. 2021).
- E2 (`E2_signals.md`) pre-registers trading tests of a STRUCT+MOM composite with costs; E4 (`E4_regime_calibration.md`) pre-registers regime persistence (ER20, ADX, VR) and their trend/range outcome. **E9 does not repeat those**: it measures redundancy between the trend/momentum features themselves, the information coefficient of each feature and of consolidated factors, the incremental value over a trend-only baseline, the vote-inflation effect, and RSI divergence. E9 reuses E4's regime classifier definitions so the results line up.

Prior expectation, written down before testing: the features are highly redundant (2-3 effective dimensions); OOS ICs are small (|IC| < 0.03) and unstable in sign across instruments; counting redundant features as votes inflates apparent confidence without adding information; RSI divergence does not beat the same-type non-divergent pivot. A null result is an acceptable outcome.

---

## A. PRE-REGISTRATION (frozen)

### A1. Data (15 datasets, 3 asset groups)

| ID | Group | Source | Period | Notes |
|---|---|---|---|---|
| NQ_L5m, NQ_L15m, NQ_L1h | CME index | `i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv` resampled | 2022-12-26 → 2025-12-11 | ET wall-clock, bar-close-labelled, shifted −1 min to open time (as E2). Back-adjusted continuous; 1,048,575 rows (Excel cap), months complete through 2025-11. |
| NQ_5m26, ES_5m, YM_5m, RTY_5m | CME index | `amt_data/cme/<SYM>/<SYM>_1min_*.csv` → 5m | 2026-01-20 → 2026-04-15 | UTC. Panama-adjusted at the roll bar 2026-03-15 22:00 UTC (E2 A6 list). |
| ES_1h, YM_1h, RTY_1h | CME index | `amt_data/cme/<SYM>/<SYM>_1h_*.csv` | 2025-03-21 → 2026-04-15 | UTC. Panama-adjusted (full reopen gap subtracted from all earlier prices) at the 4 roll bars identified in E2 A6: 2025-06-08 22:00, 2025-09-01 00:00, 2025-12-14 23:00, 2026-03-15 22:00 UTC. NQ 1h CME file not used (NQ_L1h covers NQ 1h with a back-adjusted source). |
| 6E_5m, 6B_5m | FX futures | `smt_data/cme/<SYM>/<SYM>_5min_*.csv` | 2026-03-08 → 2026-04-15 | UTC. No roll jump visible (largest non-weekend gap < 5 ATR5m). Short sample: low power, flagged. |
| BTC_1h, BTC_4h, BTC_1d | Crypto | `classic_tools/btc_1h.csv` (4h, 1d resampled UTC) | 2016-01-01 → 2025-01-07 | UTC spot. |

Excluded: GC (1h and 1min interleave two contract months: E4 data_check 2.1% flagged bars, E3 qc 80-101 jump-and-back bars); CL (1h has 7-23-day holes; monthly rolls not identifiable in 1min). Resampling is left-labelled on the clock, in ET for the NQ_L family and in UTC for the others (1h buckets in UTC equal ET buckets except for DST-free offsets; immaterial for 5m).

Session day (VWAP anchor and RTH flag): CME and FX = the ET date of (bar open + 6 h) (Globex opens 18:00 ET); BTC = UTC date. For BTC_1d the VWAP anchor is the ISO week instead of the day. RTH = bar open in [09:30, 16:00) ET (CME index only).

Warm-up: the first 600 bars of every dataset are dropped from all statistics.

### A2. Features at the close of bar t, from bars ≤ t only

A_t = Wilder ATR(14) (RMA of true range). E_k = EMA(close, k), α = 2/(k+1). RMA = Wilder smoothing. All `/A` divisions use A_t of the same bar.

Directional (signed) features, 22:
| # | Name | Formula |
|---|---|---|
| 1 | stack | sign(C−E20) + sign(E20−E50) + sign(E50−E100) + sign(E100−E200) ∈ {−4..4} |
| 2-5 | slope20, slope50, slope100, slope200 | (E_k,t − E_k,t−5) / (5·A_t) |
| 6 | sep20_50 | (E20 − E50)/A |
| 7 | sep50_200 | (E50 − E200)/A |
| 8 | dist20 | (C − E20)/A |
| 9 | dist200 | (C − E200)/A |
| 10 | rsi | RSI(14, Wilder) − 50 |
| 11 | macd | (EMA12 − EMA26)/A |
| 12 | macdh | (MACD − EMA9(MACD))/A, with MACD = EMA12 − EMA26 in price units |
| 13 | roc10 | (C_t − C_t−10)/A |
| 14 | roc40 | (C_t − C_t−40)/A |
| 15 | didiff | +DI14 − −DI14 (Wilder DMI) |
| 16 | tstat20 | OLS t-statistic of the slope of C on bar index over the last 20 bars |
| 17 | tstat50 | the same over 50 bars |
| 18 | vwapdev | (C − VWAP)/A; VWAP = Σ hlc3·vol / Σ vol since the session anchor (equal weights if the anchor's volume sum is 0) |
| 19 | ser20 | (C_t − C_t−20) / Σ_{j=t−19..t} |C_j − C_j−1| (signed Kaufman efficiency) |
| 20 | acc20 | slope20_t − slope20_t−5 |
| 21 | accroc | roc10_t − roc10_t−10 |
| 22 | dmacdh | macdh_t − macdh_t−5 |

Unsigned (strength / persistence), 3: `adx` = ADX14 (Wilder); `er20` = |ser20|; `vr` = VR(q = 4, w = 96) as in E4 (`vr_hurst`).

Non-momentum comparator (for the vote-inflation demonstration): `dol` as in E2 A2, simplified to swing levels: confirmed pivots with p = 3 (bar i is a swing high if H_i > max(H_i−3..i−1) and H_i ≥ max(H_i+1..i+3), usable from bar i+3); buy-side candidates = the 5 most recent confirmed swing highs not yet traded through (H ≥ level removes it); d_up = (nearest candidate above − C)/A, capped at 10 (10 if none); d_dn mirrors with swing lows; dol = (d_dn − d_up)/(d_dn + d_up).

Normalisation for factors: n(x) = clip(x / sqrt(SMA(x², 500)), −3, 3) (causal rolling RMS scale, sign preserved, no centring).

### A3. Outcomes
- y_H = (C_t+H − C_t)/A_t, **H = 20 bars (primary)** and H = 60 (secondary).
- For unsigned features: y_cont,H = sign(C_t − C_t−20)·y_H (continuation of the 20-bar move).
- Robustness only: entry at O_t+1 instead of C_t (H = 20).

### A4. Splits
IS = bars [600, cut − H), OOS = [cut, n − H), cut = 600 + ⌊0.6·(n − 600)⌋ (purge of H bars at the boundary, as E4). Everything fitted (β, OLS weights, cluster definitions, PCA loadings) uses IS only. All headline predictive numbers are OOS; IS is reported beside them.

### A5. Regimes (causal, E4 definitions)
- Volatility: E4 Hys-A on the 500-bar percentile rank of ATR14 (enter C at ≤ 20, leave at > 30; enter E at ≥ 80, leave at < 70; dwell 5) → C / N / E.
- Trend: E4 R5 on the 500-bar percentile rank of ER20 (TREND enter > 70, exit < 60; RANGE enter < 30, exit > 40; dwell 5) → RANGE / TRANS / TREND.
- Session (CME index only): RTH vs ETH by the bar-open time.

### A6. Redundancy analysis (IS only) — question Q1
1. Spearman correlation matrix of the 22 directional features per dataset (IS), plus the 3 unsigned features against |·| of the directional ones. Report the median across datasets and the min-max range.
2. PCA of each dataset's Spearman matrix: explained-variance ratios, number of components for 80% and 90%, participation ratio N_eff = (Σλ)²/Σλ².
3. Average-linkage hierarchical clustering on distance 1 − |median ρ|; clusters at cut 0.3 (members correlate ≥ ~0.7) and 0.5.
- **"Redundant pair"**: median IS |ρ| ≥ 0.7 with |ρ| ≥ 0.5 in every dataset.
- Expected (not a pass/fail): the EMA stack, slopes and separations fall in one or two clusters.

### A7. Consolidated factors — question Q2
A-set (a priori, the recommendation candidates):
- **TREND** = mean(n(stack), n(sep50_200), n(slope50), n(tstat50), n(roc40)).
- **MOMCHG** = mean(n(acc20), n(accroc), n(dmacdh)).
- **STRETCH** = mean(n(dist20), n(rsi), n(vwapdev)) − β_S·TREND, with β_S = OLS slope of the bracket on TREND fitted on the pooled IS of all 15 datasets (equal weight per dataset), then frozen.
- "Orthogonal enough": median IS |Spearman ρ| between A-set factors ≤ 0.3.

B-set (data-driven, IS only, for comparison): (i) cluster-mean factors from the cut-0.3 clustering (mean of n(member), members sign-aligned to the cluster's first member); (ii) the first 3 principal components of the pooled IS correlation matrix of n(x), applied as fixed loadings.

### A8. Predictive value — question Q3 (OOS, per dataset)
- **T1**: Spearman IC of each of the 22 directional features, the trend-only baseline sign(E20 − E50) (= E2 B1) and dol vs y_H; of the 3 unsigned features vs y_cont,H.
- **T2**: IC of each A-set and B-set factor vs y_H.
- **T3**: IC of TREND, MOMCHG, STRETCH within each volatility regime, trend regime and session (descriptive; Holm within each factor × dataset over its regime cells).
- **T4 incremental value over a trend-only baseline**: in IS, fit OLS of y_H (winsorised at the IS 0.5%/99.5% quantiles, fitting only) on (a) TREND alone = baseline, (b) TREND + MOMCHG + STRETCH, (c) TREND + each single raw directional feature (22 models), (d) all 22 features (ridge, λ = 1 on standardised IS columns). OOS ΔIC = IC(model) − IC(baseline) with a paired bootstrap CI (same resamples).
- **T5 vote-inflation demonstration**: V10 = {stack, slope20, slope50, sep20_50, sep50_200, dist20, rsi, macdh, roc10, didiff}; vote_i = sign(feature_i); S = Σ vote_i ∈ [−10, 10].
  - (a) mean pairwise correlation ρ̄ of the votes and N_eff = 10/(1 + 9ρ̄); eigen participation ratio.
  - (b) naive independence: with per-vote OOS accuracy a_i = P(vote_i = sign y_H), the naive-Bayes "probability" for the observed agreement pattern, versus the realised OOS hit rate P(sign S = sign y_H) per |S| bucket (Wilson CIs).
  - (c) IC(S) vs IC(best single vote) vs IC(TREND).
  - (d) drowning: C_k = (n(dol) + Σ_{i≤k} vote_i)/(k + 1), k = 0..10 (V10 order as listed): report ρ(C_k, dol), ρ(C_k, TREND) and OOS IC(C_k).
- **Uncertainty (T1-T5)**: non-overlapping block bootstrap of the OOS segment, block length B = max(2H, bars per session day), 2,000 replicates, Pearson correlation of the segment's ranks resampled (Spearman approximation), 95% percentile CI. Wilson CIs for proportions.

**Pass criteria (Q3)**
- **P-IC** (a feature/factor × dataset at H): OOS CI excludes 0, same sign as IS IC, and survives Benjamini-Hochberg at q = 0.10 across all T1+T2 OOS tests at that H (signals × datasets; p from the bootstrap, two-sided).
- **"Useful"** signal: P-IC with the same sign in ≥ 3 datasets spanning ≥ 2 of the 3 groups, no dataset P-IC with the opposite sign, and median OOS |IC| ≥ 0.02.
- **Weights**: a useful A-set factor gets weight ∝ its median OOS IC (sign as found), normalised to Σ|w| = 1 across useful factors; a factor that is not useful is **neutral (weight 0)**. Regime-specific weights only where T3 shows a Holm-significant regime difference in ≥ 2 groups.
- **Incremental value**: OOS ΔIC > 0 with CI excluding 0 in ≥ 3 datasets in ≥ 2 groups.
- **Vote inflation is demonstrated** if N_eff ≤ 4 in the median dataset AND the naive-Bayes probability at |S| ≥ 8 exceeds the realised hit rate's Wilson upper bound in ≥ 2/3 of datasets.

### A9. RSI divergence — question Q4
- Confirmed pivots, p ∈ {3, 5} (definition as in A2), usable at t = i + p.
- **Bearish regular divergence** at t (confirmation of pivot high i2): previous confirmed pivot high i1 with 5 ≤ i2 − i1 ≤ 60, H_i2 > H_i1 and RSI14_i2 < RSI14_i1. **Bullish** mirrors with lows (L_i2 < L_i1, RSI_i2 > RSI_i1).
- Same-type baseline: confirmations with the same price pattern (higher high / lower low within 5-60 bars) and no RSI divergence. Secondary references: all pivot confirmations of that side; all bars.
- Outcomes from bar t: y_rev,H = (C_t − C_t+H)/A_t for bearish and (C_t+H − C_t)/A_t for bullish; first-passage reversal r = 1 if price reaches C_t ∓ 1·A_t (reversal side) before C_t ± 1·A_t within H (ties and undecided excluded from r).
- H ∈ {20, 60}. Nothing is fitted, so the **primary sample is the full sample** (after warm-up), with the chronological IS/OOS halves reported; the pass also requires the same sign in both halves.
- Pass (per group, sides pooled): mean y_rev(div) − mean y_rev(same-type, no div) > 0 with a 95% CI excluding 0 (block bootstrap over event-time blocks, B as in A8), AND P(r = 1 | div) − P(r = 1 | no div) > 0 with CI excluding 0; Holm over 3 groups × 2 p × 2 H = 12 tests.

### A10. Number of variants (declared)
- T1: (22 + 1 + 1 + 3) = 27 signals; T2: 3 A-set + ≤ 11 B-set; × 15 datasets × 2 H.
- T3: 3 factors × (3 + 3 + 2) regime cells × 15 × 2.
- T4: 25 models × 15 × 2. T5: 1 design × 15 × 2.
- Q4: 12 primary + sides separately + IS/OOS halves (descriptive).
- All variants are reported; none is dropped for its result.

---

## B. RESULTS (run 2026-11-30, 09:58-10:25 UTC)

### B0. Resume audit: what was inherited, what was checked

| Item | Found | Action |
|---|---|---|
| Section A + `out/prereg_frozen.md` + `out/prereg.sha256` | present | SHA-256 of `prereg_frozen.md` = `ffcdd398…` = stored value. Section A of this report is byte-identical to it. Unchanged. |
| `e9lib.py` (draft) | primitives present; no runner, no results | Re-read line by line against A2-A9. EMA/RMA seeding, RSI, DMI/ADX, OLS t-stat, signed ER, VR(4,96), Pine-style percent rank (previous W values), the E4 hysteresis classifier, confirmed pivots (strict left, non-strict right, usable at i + p), the DOL comparator and the block-bootstrap IC were all verified correct and kept. The draft was saved as `out/e9lib_draft_2026-11-27.py.bak`. Added: data repair (C1/C2), splice masks, first passage, divergence events, z-based p. |
| Outputs | none (no `res_*` file existed) | Everything was run fresh. |

Integrity:
- The no-lookahead prefix test (`test_e9_causal.py`) ran before any outcome: 0 mismatches. It covered 6 datasets (ES_1h, YM_5m, 6E_5m, BTC_1d, BTC_4h, NQ_L1h) × 8 random cut points × 60 arrays: the 22 + 3 features, all n(x), the regimes, VWAP, DOL and both divergence event lists.
- The conventions the analysis needed (C1-C13) were written to `out/deviations_preoutcome.md` and hashed (`a5722f58…`, 2026-11-30T09:57:55Z) before the first outcome statistic was computed.

### B1. Data actually used

| dataset | group | bars | start | end | bars_per_session | oos_from |
|---|---|---|---|---|---|---|
| NQ_L5m | cme | 209752 | 2022-12-26 | 2025-12-11 | 276 | 2024-10-06 |
| NQ_L15m | cme | 69920 | 2022-12-26 | 2025-12-11 | 92 | 2024-10-08 |
| NQ_L1h | cme | 17488 | 2022-12-26 | 2025-12-11 | 23 | 2024-10-18 |
| NQ_5m26 | cme | 16787 | 2026-01-20 | 2026-04-15 | 276 | 2026-03-13 |
| ES_5m | cme | 16786 | 2026-01-20 | 2026-04-15 | 276 | 2026-03-13 |
| YM_5m | cme | 16784 | 2026-01-20 | 2026-04-15 | 276 | 2026-03-13 |
| RTY_5m | cme | 16774 | 2026-01-20 | 2026-04-15 | 276 | 2026-03-13 |
| ES_1h | cme | 6218 | 2025-03-21 | 2026-04-15 | 23 | 2025-11-25 |
| YM_1h | cme | 6050 | 2025-03-21 | 2026-04-15 | 23 | 2025-12-01 |
| RTY_1h | cme | 6098 | 2025-03-21 | 2026-04-15 | 23 | 2025-11-27 |
| 6E_5m | fx | 7673 | 2026-03-08 | 2026-04-15 | 276 | 2026-04-01 |
| 6B_5m | fx | 7633 | 2026-03-08 | 2026-04-15 | 276 | 2026-04-01 |
| BTC_1h | crypto | 79057 | 2016-01-01 | 2025-01-07 | 24 | 2021-06-09 |
| BTC_4h | crypto | 19765 | 2016-01-01 | 2025-01-07 | 6 | 2021-07-09 |
| BTC_1d | crypto | 3295 | 2016-01-01 | 2025-01-07 | 1 | 2022-01-26 |

Repairs applied, and the reasons (details in C1/C2):

| Dataset | Bars removed | What |
|---|---|---|
| ES_1h | 52 | Sep-2025 roll window 09-01 00:00 .. 09-03 05:00 (48 bars of alternating contract months); two stale bars (2025-04-04, 2025-05-01). The unguarded ES roll at 2025-05-22 00:00 UTC (found by E2's NQ cross-check) is Panama-adjusted (+63.0). |
| YM_1h | 220 | Jun-2025 window (36 bars) and Sep-2025 window 09-01 .. 09-11 (182 bars), where volume-1-to-10 prints of the next contract (+≈330 points) alternate with front-month bars; one stale pair. |
| RTY_1h | 172 | Jun-2025 (25 bars) and Sep-2025 (144 bars) windows; stale bars. |
| YM_5m / RTY_5m | 14 / 24 one-minute bars | Data-lab off-contract or stale 1m prints dropped before resampling. NQ/ES: 0. |
| 6B_5m | 20 five-minute bars | Data-lab stale run on 2026-03-09/10, inside the warm-up. 6E: 0. |
| GC, CL | whole instruments | Excluded as registered (A1). |

After the repair the residual check finds 0 in-out bars and 0 intra-session jumps > 4 median ranges in all three 1h files.

### B2. Q1: redundancy (IS only)

**PCA of each dataset's 22 × 22 Spearman matrix.** The structure is the same in every dataset, every asset class and every timeframe:

| dataset | n IS | PC1 | PC2 | PC3 | PC4 | PC5 | k(80%) | k(90%) | participation ratio |
|---|---|---|---|---|---|---|---|---|---|
| NQ_L5m | 125471 | 0.573 | 0.201 | 0.102 | 0.045 | 0.023 | 3 | 4 | 2.62 |
| NQ_L15m | 41572 | 0.571 | 0.209 | 0.099 | 0.040 | 0.023 | 3 | 4 | 2.62 |
| NQ_L1h | 10112 | 0.574 | 0.216 | 0.091 | 0.036 | 0.027 | 3 | 4 | 2.59 |
| NQ_5m26 | 9692 | 0.580 | 0.201 | 0.100 | 0.043 | 0.023 | 3 | 4 | 2.57 |
| ES_5m | 9691 | 0.581 | 0.202 | 0.099 | 0.043 | 0.023 | 3 | 4 | 2.56 |
| YM_5m | 9690 | 0.575 | 0.200 | 0.101 | 0.045 | 0.023 | 3 | 4 | 2.61 |
| RTY_5m | 9684 | 0.576 | 0.200 | 0.101 | 0.044 | 0.024 | 3 | 4 | 2.60 |
| ES_1h | 3290 | 0.563 | 0.222 | 0.091 | 0.036 | 0.027 | 3 | 4 | 2.65 |
| YM_1h | 3190 | 0.557 | 0.226 | 0.095 | 0.038 | 0.026 | 3 | 4 | 2.68 |
| RTY_1h | 3218 | 0.546 | 0.230 | 0.098 | 0.042 | 0.027 | 3 | 4 | 2.75 |
| 6E_5m | 4223 | 0.576 | 0.199 | 0.101 | 0.048 | 0.022 | 3 | 4 | 2.60 |
| 6B_5m | 4199 | 0.573 | 0.202 | 0.100 | 0.047 | 0.022 | 3 | 4 | 2.61 |
| BTC_1h | 47054 | 0.572 | 0.207 | 0.093 | 0.041 | 0.025 | 3 | 4 | 2.62 |
| BTC_4h | 11479 | 0.584 | 0.195 | 0.089 | 0.042 | 0.036 | 3 | 4 | 2.56 |
| BTC_1d | 1597 | 0.590 | 0.197 | 0.091 | 0.040 | 0.032 | 3 | 4 | 2.51 |

- **68 of 231 pairs are redundant** by the registered rule (median |ρ| ≥ 0.7 and ≥ 0.5 in every dataset). The strongest:

  | Pair | Median ρ |
  |---|---|
  | slope200 ~ dist200 | 0.99 |
  | dist20 ~ RSI | 0.98 |
  | slope50 ~ MACD | 0.98 |
  | slope100 ~ sep20_50 | 0.96 |
  | RSI ~ +DI−−DI | 0.93 |
  | slope20 ~ RSI | 0.92 |
  | roc40 ~ tstat50 | 0.90 |
  | acc20 ~ dmacdh | 0.87 |

  Another 65 pairs have |median ρ| ≥ 0.5 without meeting the rule; 2 of them have a median ≥ 0.7 but fall below 0.5 in some dataset. Full list: `out/res_q1_pairs.csv`. Median matrix: `out/res_q1_median_rho.csv`.
- **Hierarchical clustering** (average linkage on 1 − |median ρ|):

  | Cut | Clusters |
  |---|---|
  | 0.3 (members ρ ≳ 0.7) | **slow trend** {stack, slope200, sep50_200, dist200} · **medium trend** {slope50, slope100, sep20_50, MACD, roc40, tstat50} · **fast momentum / stretch** {slope20, dist20, RSI, +DI−−DI, tstat20, ser20} · **momentum change** {macdh, roc10} and {acc20, dmacdh} · singletons accroc and vwapdev |
  | 0.5 | **two clusters**: momentum change {macdh, roc10, acc20, accroc, dmacdh} and *all other 17 features* |

- **Spec 8's example is confirmed with numbers.** EMA stack, EMA slope and EMA separation are one measurement:

  | Pair | Median ρ |
  |---|---|
  | stack ~ slope100 | 0.88 |
  | stack ~ slope200 | 0.87 |
  | stack ~ sep20_50 | 0.82 |
  | stack ~ sep50_200 | 0.75 |
  | slope50 ~ sep20_50 | 0.93 |

  RSI, the +DI−−DI spread and distance-to-EMA20 are another single measurement (0.91-0.98).
- **Unsigned features.**
  - ADX tracks |MACD| (0.68), |slope50| (0.64) and |+DI−−DI| (0.57).
  - ER20 tracks |RSI| (0.71), |slope20| (0.69) and |tstat20| (0.68). ADX~ER20 is 0.43.
  - VR(4, 96) correlates ≤ 0.15 with everything. It is distinct but, per the study (`quant_regime.final.md`), mostly sampling noise at this window.
  - Every unsigned feature has |ρ| ≤ 0.13 with every signed feature: strength carries no direction.

### B3. Q2: consolidated factors

**A-set, frozen definitions (A7).**
- β_S = **0.7128** (pooled IS WLS, intercept −0.0029, not applied). So STRETCH = mean(n(dist20), n(RSI − 50), n(vwapdev)) − 0.7128·TREND.
- Orthogonality, IS Spearman:

| dataset | TREND~MOMCHG | TREND~STRETCH | MOMCHG~STRETCH | TREND~STRETCH bracket (before residualising) | TREND~MOMCHG⊥ (X1) | STRETCH~MOMCHG⊥ (X1) |
|---|---|---|---|---|---|---|
| NQ_L5m | -0.055 | +0.131 | +0.481 | +0.751 | -0.057 | -0.002 |
| NQ_L15m | -0.066 | -0.019 | +0.482 | +0.654 | +0.032 | -0.118 |
| NQ_L1h | -0.107 | -0.146 | +0.586 | +0.593 | +0.054 | -0.011 |
| NQ_5m26 | -0.072 | +0.163 | +0.499 | +0.790 | -0.085 | +0.080 |
| ES_5m | -0.075 | +0.156 | +0.495 | +0.775 | -0.089 | +0.056 |
| YM_5m | -0.069 | +0.169 | +0.483 | +0.772 | -0.091 | +0.029 |
| RTY_5m | -0.066 | +0.173 | +0.478 | +0.776 | -0.095 | +0.029 |
| ES_1h | -0.070 | -0.101 | +0.618 | +0.551 | +0.072 | +0.033 |
| YM_1h | -0.116 | -0.149 | +0.602 | +0.547 | +0.066 | -0.035 |
| RTY_1h | -0.122 | -0.169 | +0.610 | +0.506 | +0.077 | -0.043 |
| 6E_5m | -0.068 | +0.163 | +0.481 | +0.759 | -0.088 | +0.016 |
| 6B_5m | -0.092 | +0.166 | +0.469 | +0.751 | -0.118 | +0.006 |
| BTC_1h | -0.074 | -0.125 | +0.553 | +0.587 | +0.091 | -0.055 |
| BTC_4h | -0.047 | -0.182 | +0.532 | +0.607 | +0.136 | -0.017 |
| BTC_1d | -0.057 | -0.120 | +0.541 | +0.613 | +0.088 | -0.016 |
| **median abs** | 0.070 | 0.156 | 0.499 | 0.654 | 0.088 | 0.029 |

- TREND is near-orthogonal to MOMCHG (median |ρ| 0.07) and to STRETCH (0.16; the residualisation brings the bracket's 0.65 down).
- **MOMCHG ~ STRETCH has median |ρ| = 0.50, so the A-set fails the registered "≤ 0.3" rule.** Both contain the fast-move component: accroc and dist20 both measure the last ~10 bars against older bars.
- The TREND~STRETCH sign flips by timeframe (+0.13 to +0.17 on 5m, −0.10 to −0.18 on 1h/BTC). β_S is one pooled number, so it over-corrects on 1h and under-corrects on 5m. Its magnitude stays within 0.3.

**Exploratory fix X1 (post hoc, not part of any pass rule).** Gram-Schmidt on the pooled IS rows:
- **MOMCHG⊥ = MOMCHG + 0.0693·TREND − 0.7244·STRETCH** (intercept 0.0099, not applied).
- MOMCHG⊥ has IS |ρ| ≤ 0.14 with TREND and ≤ 0.12 with STRETCH in all 15 datasets, and keeps ρ = 0.74-0.88 with the original MOMCHG.
- OOS IC ≈ 0: 1 of 30 dataset × H cells has a CI excluding 0 (NQ_5m26 H = 20, +0.057), the chance rate. See `out/x1_*.csv`.

**B-set (data-driven, IS).**
- Five multi-member clusters: CL1 {macdh, roc10}, CL2 {acc20, dmacdh}, CL4 slow trend, CL5 fast momentum / stretch, CL6 medium trend.
- The first 3 PCs of the pooled n(x) correlation explain 57.4%, 20.4% and 9.2%:
  - PC1 loads +0.20 to +0.27 on every level feature and ≈ 0 on the change features. It is the common "trend level".
  - PC2 is momentum change (macdh +0.39, acc20 +0.38, accroc +0.35, dmacdh +0.32, roc10 +0.29) minus slow trend (sep50_200 −0.24, sep20_50 −0.22, tstat50 −0.21, slope200 −0.21).
  - PC3 mixes slow trend (sep50_200 +0.43, dist200 +0.30) and change (dmacdh +0.42) against fast persistence (tstat20 −0.30, ser20 −0.26).
- Loadings: `out/res_factor_pc_loadings.csv`.

### B4. Q3 T1/T2: information coefficient, IS and OOS

Per signal, across the 15 datasets (OOS, y = (C_{t+H} − C_t)/ATR14; unsigned features against continuation):
- **CI>0 / CI<0**: datasets whose 95% block-bootstrap CI excludes 0.
- **P-IC**: CI excludes 0, same sign as IS, and BH q = 0.10 over the 570 tests at that H.
- **same sign IS**: datasets whose OOS and IS signs agree; 7.5 is expected by chance.

| signal | H=20 median IC | median abs IC | CI>0 / CI<0 (of 15) | P-IC +/− | same sign IS (of 15) | H=60 median IC | median abs IC | CI>0 / CI<0 | P-IC +/− | same sign IS | useful |
|---|---|---|---|---|---|---|---|---|---|---|---|
| stack | -0.021 | 0.036 | 0 / 0 | 0 / 0 | 10 | -0.022 | 0.063 | 0 / 1 | 0 / 0 | 9 | no |
| slope20 | -0.013 | 0.020 | 0 / 1 | 0 / 0 | 7 | +0.016 | 0.033 | 0 / 3 | 0 / 2 | 9 | no |
| slope50 | +0.009 | 0.027 | 0 / 1 | 0 / 0 | 8 | +0.019 | 0.042 | 0 / 3 | 0 / 1 | 8 | no |
| slope100 | +0.013 | 0.030 | 0 / 1 | 0 / 0 | 7 | -0.002 | 0.032 | 0 / 1 | 0 / 1 | 11 | no |
| slope200 | -0.015 | 0.034 | 0 / 0 | 0 / 0 | 11 | -0.048 | 0.062 | 0 / 1 | 0 / 0 | 11 | no |
| sep20_50 | +0.002 | 0.028 | 0 / 1 | 0 / 0 | 8 | +0.018 | 0.053 | 0 / 2 | 0 / 1 | 9 | no |
| sep50_200 | -0.021 | 0.039 | 0 / 0 | 0 / 0 | 11 | -0.020 | 0.052 | 0 / 1 | 0 / 0 | 9 | no |
| dist20 | -0.004 | 0.017 | 0 / 1 | 0 / 0 | 7 | +0.008 | 0.037 | 0 / 3 | 0 / 1 | 9 | no |
| dist200 | -0.014 | 0.036 | 0 / 0 | 0 / 0 | 11 | -0.046 | 0.058 | 0 / 1 | 0 / 0 | 11 | no |
| rsi | +0.002 | 0.015 | 0 / 1 | 0 / 0 | 9 | +0.013 | 0.036 | 0 / 3 | 0 / 1 | 8 | no |
| macd | +0.001 | 0.016 | 0 / 0 | 0 / 0 | 9 | +0.018 | 0.044 | 0 / 3 | 0 / 1 | 8 | no |
| macdh | -0.034 | 0.034 | 0 / 1 | 0 / 0 | 7 | -0.010 | 0.015 | 0 / 0 | 0 / 0 | 10 | no |
| roc10 | -0.005 | 0.011 | 0 / 1 | 0 / 0 | 8 | +0.008 | 0.034 | 0 / 3 | 0 / 2 | 13 | no |
| roc40 | +0.003 | 0.032 | 0 / 0 | 0 / 0 | 11 | +0.019 | 0.053 | 0 / 3 | 0 / 1 | 7 | no |
| didiff | +0.009 | 0.038 | 0 / 0 | 0 / 0 | 11 | +0.026 | 0.073 | 1 / 3 | 0 / 1 | 10 | no |
| tstat20 | -0.016 | 0.028 | 0 / 0 | 0 / 0 | 7 | +0.011 | 0.026 | 0 / 3 | 0 / 2 | 9 | no |
| tstat50 | +0.017 | 0.041 | 0 / 0 | 0 / 0 | 9 | +0.021 | 0.048 | 0 / 3 | 0 / 1 | 6 | no |
| vwapdev | +0.005 | 0.029 | 0 / 1 | 0 / 0 | 7 | +0.017 | 0.033 | 0 / 2 | 0 / 0 | 8 | no |
| ser20 | -0.020 | 0.029 | 0 / 0 | 0 / 0 | 8 | +0.014 | 0.021 | 0 / 3 | 0 / 1 | 9 | no |
| acc20 | +0.007 | 0.016 | 0 / 1 | 0 / 0 | 8 | -0.001 | 0.016 | 0 / 1 | 0 / 0 | 9 | no |
| accroc | +0.009 | 0.016 | 2 / 1 | 0 / 0 | 7 | +0.003 | 0.011 | 0 / 1 | 0 / 0 | 9 | no |
| dmacdh | +0.010 | 0.019 | 3 / 1 | 0 / 0 | 6 | +0.006 | 0.012 | 2 / 1 | 0 / 0 | 7 | no |
| b1 | +0.004 | 0.033 | 0 / 0 | 0 / 0 | 9 | +0.015 | 0.061 | 0 / 2 | 0 / 1 | 5 | no |
| dol | -0.011 | 0.023 | 0 / 0 | 0 / 0 | 11 | +0.002 | 0.018 | 0 / 2 | 0 / 0 | 8 | no |
| adx | +0.025 | 0.031 | 1 / 0 | 0 / 0 | 7 | +0.018 | 0.055 | 2 / 0 | 1 / 0 | 8 | no |
| er20 | +0.003 | 0.016 | 0 / 0 | 0 / 0 | 11 | +0.020 | 0.033 | 0 / 1 | 0 / 1 | 10 | no |
| vr | -0.006 | 0.023 | 0 / 0 | 0 / 0 | 3 | -0.011 | 0.018 | 1 / 0 | 0 / 0 | 11 | no |
| TREND | -0.012 | 0.025 | 0 / 0 | 0 / 0 | 11 | +0.008 | 0.040 | 0 / 2 | 0 / 1 | 10 | no |
| MOMCHG | +0.010 | 0.017 | 2 / 1 | 0 / 0 | 7 | +0.003 | 0.015 | 1 / 1 | 0 / 0 | 8 | no |
| STRETCH | +0.004 | 0.015 | 0 / 1 | 0 / 0 | 8 | +0.025 | 0.032 | 0 / 0 | 0 / 0 | 9 | no |
| CL1 | -0.017 | 0.024 | 0 / 0 | 0 / 0 | 8 | +0.009 | 0.024 | 0 / 3 | 0 / 1 | 10 | no |
| CL2 | +0.011 | 0.015 | 2 / 1 | 0 / 0 | 6 | +0.003 | 0.014 | 1 / 1 | 0 / 0 | 8 | no |
| CL4 | -0.016 | 0.022 | 0 / 0 | 0 / 0 | 11 | -0.034 | 0.043 | 0 / 0 | 0 / 0 | 11 | no |
| CL5 | -0.006 | 0.017 | 0 / 1 | 0 / 0 | 8 | +0.017 | 0.038 | 0 / 3 | 0 / 1 | 8 | no |
| CL6 | +0.001 | 0.024 | 0 / 0 | 0 / 0 | 9 | +0.019 | 0.040 | 0 / 3 | 0 / 1 | 8 | no |
| PC1 | +0.002 | 0.028 | 0 / 1 | 0 / 0 | 9 | +0.004 | 0.027 | 0 / 3 | 0 / 1 | 10 | no |
| PC2 | -0.002 | 0.019 | 0 / 1 | 0 / 0 | 5 | +0.006 | 0.014 | 0 / 0 | 0 / 0 | 11 | no |
| PC3 | -0.004 | 0.021 | 1 / 0 | 0 / 0 | 6 | -0.004 | 0.034 | 0 / 1 | 0 / 0 | 6 | no |

- **Useful signals: 0 of 38 at H = 20 and 0 of 38 at H = 60.** Every raw feature, the trend-only baseline (b1 = sign(EMA20 − EMA50)), the DOL comparator, the three A-set factors, the five cluster factors and the three PCs are **not useful**.
- **H = 20: no P-IC at all.** 4.6% of the 570 OOS tests have |z| > 1.96, the null rate. IS: 20.5%. The IS "significance" does not survive out of sample (`out/x4_zdist.csv`). OOS ICs are as often positive as negative (48.4%).
  - **[R10]** E9's own test rejects 7-18% of true-null tests on the short datasets (R10.2), so 4.6% is at or below its real null rate. The H = 60 OOS share, not quoted here, is 12.8% (IS 16.8%).
- **High-power datasets pin the effect near zero.**
  - NQ_L5m (83,641 OOS bars, Oct 2024-Dec 2025): TREND +0.016 [−0.011, +0.042], MOMCHG −0.016 [−0.028, −0.005], STRETCH −0.021 [−0.041, −0.001]. The two CI-excluding values fail BH and disagree in sign with other CME datasets: MOMCHG is +0.043 [+0.010, +0.077] on NQ_5m26 and +0.040 [+0.007, +0.073] on ES_5m.
  - BTC_1h (31,363 OOS bars, 2021-2025): every |IC| ≤ 0.032.
- **H = 60: 24 P-ICs; 23 come from one episode.**
  - **[R10]** Under calibrated sampling SDs 0-13 of the 24 survive, depending on the null model (R10.3). E9's |z| for the 23 CME ones is 2.9-6.6; calibrated it is 1.7-3.2 (simulated null) or 1.9-3.6 (BTC placebo).
  - They sit in YM_1h (20) and RTY_1h (3). Trend and momentum features there predict *reversion* over the next 60 hours. YM: TREND −0.283 [−0.453, −0.122], tstat50 −0.387, roc40 −0.355, MACD −0.345. ES_1h is similar but fails BH (TREND −0.207 [−0.439, −0.020]).
  - The OOS window is the same ~4.5 months for all three (late Nov 2025 → Apr 2026), and ES, YM and RTY are highly correlated. This is **one market episode, not three confirmations**.
  - Over the same months the 5m CME series give positive ICs at their own 60-bar (5 h) horizon (NQ_5m26 TREND +0.096, ES_5m +0.069, CIs include 0). NQ 2024-25 gives ≈ 0.
  - It agrees with E4 (CME 1h at h = 60 "goes the opposite way OOS") and E7 (CME OOS 2025-26 shows reversion at the pivot scale). It does not replicate outside that window, so it fails the "≥ 3 datasets in ≥ 2 groups" rule.
  - The 24th P-IC is ADX → continuation on 6B_5m (+0.160 [+0.049, +0.245]): one 5-week FX sample, not replicated on 6E.

A-set factors per dataset: OOS IC [95% CI] (IS IC in brackets). n = OOS rows.

H = 20:

| dataset | n | TREND | MOMCHG | STRETCH | b1 = sign(EMA20 − EMA50) |
|---|---|---|---|---|---|
| NQ_L5m | 83641 | +0.016 [-0.011, +0.042] (+0.009) | -0.016 [-0.028, -0.005] (+0.004) | -0.021 [-0.041, -0.001] (+0.003) | +0.018 [-0.009, +0.042] (-0.005) |
| NQ_L15m | 27708 | -0.014 [-0.061, +0.030] (+0.024) | +0.003 [-0.020, +0.027] (-0.005) | +0.015 [-0.021, +0.048] (+0.001) | -0.025 [-0.070, +0.019] (+0.025) |
| NQ_L1h | 6736 | -0.014 [-0.113, +0.077] (-0.005) | -0.013 [-0.061, +0.030] (+0.009) | -0.029 [-0.090, +0.028] (+0.003) | +0.004 [-0.090, +0.088] (+0.007) |
| NQ_5m26 | 6455 | +0.073 [-0.058, +0.181] (+0.001) | +0.043 [+0.010, +0.077] (+0.028) | -0.021 [-0.104, +0.060] (+0.047) | +0.062 [-0.044, +0.157] (+0.020) |
| ES_5m | 6455 | +0.044 [-0.077, +0.146] (-0.022) | +0.040 [+0.007, +0.073] (+0.027) | +0.005 [-0.094, +0.094] (+0.037) | +0.033 [-0.076, +0.129] (-0.027) |
| YM_5m | 6454 | -0.025 [-0.139, +0.075] (-0.017) | +0.017 [-0.027, +0.059] (+0.006) | +0.012 [-0.102, +0.114] (+0.061) | -0.023 [-0.118, +0.065] (-0.020) |
| RTY_5m | 6450 | +0.018 [-0.089, +0.110] (+0.007) | +0.037 [-0.002, +0.076] (-0.005) | -0.007 [-0.113, +0.087] (+0.048) | +0.036 [-0.061, +0.119] (+0.000) |
| ES_1h | 2228 | -0.057 [-0.229, +0.099] (-0.062) | -0.027 [-0.109, +0.045] (-0.042) | +0.004 [-0.115, +0.108] (-0.080) | -0.049 [-0.199, +0.102] (-0.042) |
| YM_1h | 2160 | -0.130 [-0.287, +0.026] (-0.071) | +0.010 [-0.074, +0.090] (-0.020) | +0.009 [-0.086, +0.096] (+0.024) | -0.149 [-0.299, +0.006] (-0.055) |
| RTY_1h | 2180 | -0.101 [-0.232, +0.031] (-0.200) | -0.043 [-0.126, +0.037] (+0.010) | -0.041 [-0.162, +0.061] (+0.067) | -0.073 [-0.206, +0.059] (-0.146) |
| 6E_5m | 2810 | -0.032 [-0.180, +0.092] (-0.067) | +0.016 [-0.027, +0.055] (+0.073) | +0.056 [-0.029, +0.118] (+0.025) | +0.040 [-0.096, +0.170] (-0.077) |
| 6B_5m | 2794 | +0.019 [-0.172, +0.159] (-0.100) | -0.015 [-0.072, +0.046] (+0.089) | +0.049 [-0.049, +0.128] (+0.004) | +0.064 [-0.096, +0.196] (-0.111) |
| BTC_1h | 31363 | -0.012 [-0.053, +0.028] (+0.045) | +0.011 [-0.011, +0.032] (+0.049) | +0.002 [-0.028, +0.031] (+0.023) | -0.015 [-0.055, +0.024] (+0.036) |
| BTC_4h | 7646 | +0.000 [-0.087, +0.085] (+0.095) | +0.017 [-0.030, +0.060] (+0.006) | +0.030 [-0.028, +0.088] (+0.014) | +0.003 [-0.077, +0.082] (+0.062) |
| BTC_1d | 1058 | +0.093 [-0.132, +0.283] (+0.121) | -0.074 [-0.209, +0.052] (+0.071) | -0.002 [-0.176, +0.163] (+0.134) | +0.026 [-0.208, +0.261] (+0.148) |

H = 60:

| dataset | n | TREND | MOMCHG | STRETCH | b1 |
|---|---|---|---|---|---|
| NQ_L5m | 83601 | +0.009 [-0.030, +0.045] (+0.018) | -0.012 [-0.021, -0.003] (+0.001) | -0.002 [-0.026, +0.019] (+0.001) | +0.015 [-0.019, +0.049] (+0.009) |
| NQ_L15m | 27668 | -0.042 [-0.113, +0.028] (+0.029) | +0.012 [-0.004, +0.027] (+0.003) | +0.025 [-0.018, +0.069] (+0.011) | -0.041 [-0.107, +0.025] (+0.033) |
| NQ_L1h | 6696 | -0.017 [-0.152, +0.114] (-0.011) | -0.015 [-0.053, +0.020] (+0.004) | +0.032 [-0.043, +0.104] (+0.002) | -0.029 [-0.146, +0.088] (+0.004) |
| NQ_5m26 | 6415 | +0.096 [-0.098, +0.257] (-0.081) | +0.034 [+0.001, +0.063] (+0.024) | +0.042 [-0.032, +0.116] (+0.034) | +0.103 [-0.071, +0.249] (-0.067) |
| ES_5m | 6415 | +0.069 [-0.114, +0.220] (-0.099) | +0.032 [-0.001, +0.062] (+0.029) | +0.054 [-0.029, +0.137] (+0.034) | +0.077 [-0.084, +0.218] (-0.092) |
| YM_5m | 6414 | -0.015 [-0.168, +0.115] (-0.040) | +0.016 [-0.021, +0.051] (+0.023) | +0.034 [-0.061, +0.127] (+0.080) | +0.029 [-0.103, +0.144] (-0.044) |
| RTY_5m | 6410 | +0.013 [-0.149, +0.158] (-0.057) | +0.033 [-0.004, +0.066] (+0.023) | +0.037 [-0.055, +0.128] (+0.033) | +0.055 [-0.101, +0.205] (-0.039) |
| ES_1h | 2188 | -0.207 [-0.439, -0.020] (-0.037) | -0.004 [-0.072, +0.054] (-0.028) | -0.012 [-0.154, +0.118] (-0.043) | -0.186 [-0.400, -0.008] (+0.005) |
| YM_1h | 2120 | **-0.283** [-0.453, -0.122] (-0.139) | +0.042 [-0.024, +0.112] (-0.005) | -0.019 [-0.129, +0.094] (+0.027) | **-0.281** [-0.456, -0.106] (-0.078) |
| RTY_1h | 2140 | -0.150 [-0.383, +0.043] (-0.235) | +0.008 [-0.042, +0.067] (-0.020) | -0.077 [-0.214, +0.066] (+0.015) | -0.154 [-0.378, +0.033] (-0.171) |
| 6E_5m | 2770 | -0.040 [-0.260, +0.127] (-0.119) | -0.013 [-0.053, +0.026] (+0.033) | +0.047 [-0.034, +0.130] (-0.048) | +0.064 [-0.147, +0.231] (-0.114) |
| 6B_5m | 2754 | +0.009 [-0.198, +0.179] (-0.128) | -0.016 [-0.056, +0.021] (+0.049) | +0.096 [-0.041, +0.210] (-0.017) | +0.061 [-0.106, +0.218] (-0.122) |
| BTC_1h | 31323 | +0.020 [-0.051, +0.083] (+0.067) | +0.003 [-0.011, +0.018] (+0.005) | +0.011 [-0.029, +0.046] (+0.005) | +0.000 [-0.058, +0.056] (+0.035) |
| BTC_4h | 7606 | +0.008 [-0.118, +0.126] (+0.125) | +0.003 [-0.023, +0.029] (+0.007) | -0.002 [-0.072, +0.066] (-0.022) | -0.025 [-0.141, +0.083] (+0.088) |
| BTC_1d | 1018 | +0.154 [-0.247, +0.411] (+0.180) | -0.020 [-0.127, +0.074] (+0.038) | -0.025 [-0.179, +0.112] (+0.076) | +0.118 [-0.278, +0.399] (+0.154) |

### B5. Q3 T3: sign and strength by regime (OOS)

Median OOS IC per regime cell, within asset group. The count column is cells whose CI excludes 0 and that survive Holm within factor × dataset × H. CME has 10 datasets (session cells); crypto 3; FX 2.

H = 20:

| factor | cell | CME median IC | crypto median IC | FX median IC | CI excl. 0 & Holm (+/−, of n) | median share of bars |
|---|---|---|---|---|---|---|
| MOMCHG | ses_ETH | +0.002 | n/a | n/a | 0 / 0 of 10 | 0.72 |
| MOMCHG | ses_RTH | +0.027 | n/a | n/a | 0 / 0 of 10 | 0.28 |
| MOMCHG | tr_RANGE | +0.017 | -0.015 | +0.018 | 1 / 0 of 15 | 0.32 |
| MOMCHG | tr_TRANS | -0.004 | +0.002 | -0.029 | 0 / 0 of 15 | 0.36 |
| MOMCHG | tr_TREND | +0.007 | +0.031 | +0.019 | 1 / 1 of 15 | 0.32 |
| MOMCHG | vol_C | -0.039 | +0.009 | -0.020 | 0 / 0 of 15 | 0.27 |
| MOMCHG | vol_E | +0.050 | -0.059 | +0.039 | 0 / 0 of 15 | 0.27 |
| MOMCHG | vol_N | +0.006 | +0.004 | -0.017 | 0 / 0 of 15 | 0.45 |
| STRETCH | ses_ETH | -0.006 | n/a | n/a | 0 / 0 of 10 | 0.72 |
| STRETCH | ses_RTH | +0.007 | n/a | n/a | 0 / 0 of 10 | 0.28 |
| STRETCH | tr_RANGE | +0.003 | -0.031 | +0.122 | 0 / 1 of 15 | 0.32 |
| STRETCH | tr_TRANS | -0.019 | -0.024 | +0.031 | 0 / 0 of 15 | 0.36 |
| STRETCH | tr_TREND | -0.006 | +0.060 | +0.002 | 0 / 0 of 15 | 0.32 |
| STRETCH | vol_C | -0.034 | +0.043 | +0.052 | 0 / 0 of 15 | 0.27 |
| STRETCH | vol_E | +0.012 | -0.026 | +0.011 | 0 / 0 of 15 | 0.27 |
| STRETCH | vol_N | -0.006 | -0.008 | +0.051 | 0 / 0 of 15 | 0.45 |
| TREND | ses_ETH | -0.011 | n/a | n/a | 0 / 0 of 10 | 0.72 |
| TREND | ses_RTH | -0.004 | n/a | n/a | 0 / 0 of 10 | 0.28 |
| TREND | tr_RANGE | -0.005 | -0.040 | +0.005 | 0 / 0 of 15 | 0.32 |
| TREND | tr_TRANS | -0.012 | -0.021 | +0.021 | 0 / 0 of 15 | 0.36 |
| TREND | tr_TREND | -0.015 | +0.036 | -0.028 | 0 / 0 of 15 | 0.32 |
| TREND | vol_C | +0.021 | -0.027 | -0.203 | 0 / 1 of 15 | 0.27 |
| TREND | vol_E | +0.012 | +0.011 | -0.089 | 0 / 0 of 15 | 0.27 |
| TREND | vol_N | -0.029 | -0.018 | +0.086 | 0 / 0 of 15 | 0.45 |

H = 60:

| factor | cell | CME median IC | crypto median IC | FX median IC | CI excl. 0 & Holm (+/−, of n) | median share of bars |
|---|---|---|---|---|---|---|
| MOMCHG | ses_ETH | +0.020 | n/a | n/a | 0 / 1 of 10 | 0.73 |
| MOMCHG | ses_RTH | -0.010 | n/a | n/a | 0 / 0 of 10 | 0.27 |
| MOMCHG | tr_RANGE | +0.034 | -0.034 | +0.011 | 0 / 0 of 15 | 0.32 |
| MOMCHG | tr_TRANS | +0.035 | -0.004 | -0.031 | 0 / 0 of 15 | 0.36 |
| MOMCHG | tr_TREND | -0.015 | +0.057 | -0.019 | 0 / 0 of 15 | 0.32 |
| MOMCHG | vol_C | +0.002 | -0.015 | -0.068 | 0 / 0 of 15 | 0.27 |
| MOMCHG | vol_E | +0.002 | -0.015 | +0.029 | 0 / 0 of 15 | 0.27 |
| MOMCHG | vol_N | +0.031 | +0.021 | -0.012 | 0 / 0 of 15 | 0.46 |
| STRETCH | ses_ETH | +0.019 | n/a | n/a | 0 / 0 of 10 | 0.73 |
| STRETCH | ses_RTH | +0.006 | n/a | n/a | 0 / 0 of 10 | 0.27 |
| STRETCH | tr_RANGE | +0.034 | -0.053 | +0.114 | 0 / 0 of 15 | 0.32 |
| STRETCH | tr_TRANS | -0.004 | -0.018 | -0.014 | 0 / 0 of 15 | 0.36 |
| STRETCH | tr_TREND | +0.031 | +0.056 | +0.118 | 0 / 0 of 15 | 0.32 |
| STRETCH | vol_C | -0.008 | +0.029 | -0.070 | 0 / 0 of 15 | 0.27 |
| STRETCH | vol_E | -0.003 | -0.018 | +0.045 | 0 / 0 of 15 | 0.27 |
| STRETCH | vol_N | +0.032 | -0.015 | +0.144 | 0 / 0 of 15 | 0.46 |
| TREND | ses_ETH | -0.047 | n/a | n/a | 0 / 1 of 10 | 0.73 |
| TREND | ses_RTH | -0.017 | n/a | n/a | 1 / 1 of 10 | 0.27 |
| TREND | tr_RANGE | +0.005 | -0.006 | -0.060 | 0 / 1 of 15 | 0.32 |
| TREND | tr_TRANS | -0.038 | +0.015 | -0.012 | 0 / 0 of 15 | 0.36 |
| TREND | tr_TREND | -0.009 | +0.047 | +0.026 | 0 / 2 of 15 | 0.32 |
| TREND | vol_C | +0.016 | -0.004 | -0.167 | 0 / 1 of 15 | 0.27 |
| TREND | vol_E | +0.018 | +0.106 | +0.055 | 1 / 2 of 15 | 0.27 |
| TREND | vol_N | -0.102 | -0.059 | +0.002 | 0 / 2 of 15 | 0.46 |

- **Regime differences.**
  - There are 5 Holm-significant extreme-cell differences in 240 OOS tests. Holm runs over ≤ 3 families each, so about 4 are expected by chance.
  - They are not consistent:

    | Dataset | H | Factor | Difference | OOS | IS |
    |---|---|---|---|---|---|
    | NQ_L15m | 20 | TREND | TREND−RANGE | +0.107 | +0.007 |
    | BTC_1d | 20 | TREND | TREND−RANGE | +0.360 | +0.182, CI includes 0 |
    | NQ_5m26 | 60 | TREND | RTH−ETH | +0.355 | — |
    | RTY_5m | 20 | MOMCHG | TREND−RANGE | −0.180 | — |
    | YM_1h | 60 | STRETCH | TREND−RANGE | −0.380 | — |

  - The first two meet the literal "Holm-significant in ≥ 2 groups" clause of A8. However, regime-specific weights apply only to a *useful* factor, and TREND is not one. Across all 15 datasets the median TREND−RANGE difference is −0.015, and IS does not show the effect. **No regime-specific weight is justified.**
- **Volatility regime.** The vol-E minus vol-C medians look large (+0.07 MOMCHG at H = 20, +0.10 TREND at H = 60), but no dataset has a Holm-significant difference.
- This matches E4: trend/range labels are window artefacts and do not set the sign of momentum vs reversion.

### B6. Q3 T4: incremental value over a trend-only baseline (OOS ΔIC, paired block bootstrap)

| model | H=20 median ΔIC | CI>0 datasets (groups) | CI<0 datasets | H=60 median ΔIC | CI>0 datasets (groups) | CI<0 datasets | passes |
|---|---|---|---|---|---|---|---|
| b_T+M+S | -0.0073 | 0 (0) | 1 | +0.0022 | 0 (0) | 1 | no |
| c_TREND+acc20 | -0.0019 | 0 (0) | 0 | +0.0003 | 0 (0) | 0 | no |
| c_TREND+accroc | +0.0025 | 0 (0) | 1 | -0.0001 | 0 (0) | 1 | no |
| c_TREND+didiff | -0.0075 | 0 (0) | 0 | +0.0026 | 2 (1) | 2 | no |
| c_TREND+dist20 | -0.0044 | 0 (0) | 0 | -0.0006 | 0 (0) | 1 | no |
| c_TREND+dist200 | +0.0063 | 1 (1) | 0 | +0.0024 | 1 (1) | 2 | no |
| c_TREND+dmacdh | +0.0041 | 1 (1) | 0 | -0.0017 | 1 (1) | 2 | no |
| c_TREND+macd | -0.0094 | 0 (0) | 1 | -0.0060 | 0 (0) | 2 | no |
| c_TREND+macdh | -0.0060 | 0 (0) | 0 | -0.0009 | 0 (0) | 0 | no |
| c_TREND+roc10 | -0.0023 | 0 (0) | 0 | -0.0001 | 0 (0) | 0 | no |
| c_TREND+roc40 | -0.0009 | 0 (0) | 0 | -0.0045 | 2 (1) | 2 | no |
| c_TREND+rsi | -0.0063 | 0 (0) | 1 | +0.0004 | 0 (0) | 1 | no |
| c_TREND+sep20_50 | +0.0011 | 0 (0) | 2 | -0.0080 | 0 (0) | 3 | no |
| c_TREND+sep50_200 | +0.0017 | 0 (0) | 0 | +0.0022 | 1 (1) | 2 | no |
| c_TREND+ser20 | -0.0155 | 0 (0) | 1 | -0.0018 | 0 (0) | 1 | no |
| c_TREND+slope100 | -0.0018 | 0 (0) | 2 | +0.0010 | 0 (0) | 1 | no |
| c_TREND+slope20 | -0.0106 | 0 (0) | 1 | -0.0021 | 0 (0) | 2 | no |
| c_TREND+slope200 | +0.0025 | 0 (0) | 0 | +0.0017 | 1 (1) | 2 | no |
| c_TREND+slope50 | -0.0103 | 0 (0) | 2 | -0.0018 | 0 (0) | 3 | no |
| c_TREND+stack | -0.0002 | 1 (1) | 0 | -0.0029 | 0 (0) | 4 | no |
| c_TREND+tstat20 | -0.0074 | 0 (0) | 1 | +0.0003 | 0 (0) | 1 | no |
| c_TREND+tstat50 | +0.0088 | 0 (0) | 0 | +0.0030 | 1 (1) | 1 | no |
| c_TREND+vwapdev | -0.0005 | 0 (0) | 0 | -0.0005 | 0 (0) | 0 | no |
| d_ridge22 | -0.0083 | 1 (1) | 2 | -0.0136 | 0 (0) | 2 | no |

- **No model passes** (ΔIC > 0 with CI excluding 0 in ≥ 3 datasets in ≥ 2 groups) at either H.
- The best count is 2 datasets in one group (TREND + didiff and TREND + roc40 at H = 60). Negative significant ΔICs are at least as common.
- **Adding MOMCHG + STRETCH to TREND changes the median IC by −0.007 (H = 20) and +0.002 (H = 60).**
- **The 22-feature ridge is worse than TREND alone**: median ΔIC −0.008 (H = 20) and −0.014 (H = 60), per-dataset range −0.25 to +0.12 over both H. Fitting more redundant features in-sample costs OOS accuracy.
- The baseline itself is ≈ 0: the median OOS IC of the TREND-only OLS prediction is +0.000 at H = 20 and +0.015 at H = 60.

### B7. Q3 T5: the vote-inflation demonstration

V10 = {stack, slope20, slope50, sep20_50, sep50_200, dist20, RSI, macdh, roc10, +DI−−DI}; vote = sign(feature); S = Σ votes.

| dataset | ρ̄ votes (IS) | N_eff = 10/(1+9ρ̄) | eigen PR | P(all 10 agree) obs / indep. | per-vote OOS accuracy (H=20) | H=20 \|S\|≥8: hit [Wilson] · naive p | H=60 \|S\|≥8: hit [Wilson] · naive p |
|---|---|---|---|---|---|---|---|
| NQ_L5m | 0.461 | 1.94 | 2.87 | 0.274 / 0.0022 | 0.489-0.512 | 0.505 [0.499, 0.510] · 0.539 (n 37253) | 0.502 [0.497, 0.507] · 0.545 (n 37300) |
| NQ_L15m | 0.456 | 1.96 | 2.89 | 0.262 / 0.0025 | 0.489-0.511 | 0.509 [0.500, 0.518] · 0.510 (n 12512) | 0.493 [0.485, 0.502] · 0.432 (n 12514) |
| NQ_L1h | 0.457 | 1.96 | 2.84 | 0.262 / 0.0035 | 0.475-0.515 | 0.500 [0.482, 0.518] · 0.454 (n 2978) | 0.524 [0.506, 0.542] · 0.633 (n 2971) |
| NQ_5m26 | 0.459 | 1.95 | 2.86 | 0.296 / 0.0021 | 0.460-0.544 | 0.526 [0.508, 0.543] · 0.613 (n 3054) | 0.569 [0.551, 0.587] · 0.806 (n 3019) |
| ES_5m | 0.467 | 1.92 | 2.81 | 0.285 / 0.0021 | 0.472-0.527 | 0.517 [0.499, 0.535] · 0.608 (n 2937) | 0.558 [0.540, 0.576] · 0.790 (n 2921) |
| YM_5m | 0.452 | 1.97 | 2.92 | 0.266 / 0.0019 | 0.474-0.511 | 0.479 [0.461, 0.497] · 0.427 (n 2846) | 0.511 [0.492, 0.529] · 0.591 (n 2850) |
| RTY_5m | 0.465 | 1.93 | 2.82 | 0.266 / 0.0020 | 0.478-0.511 | 0.486 [0.467, 0.504] · 0.458 (n 2873) | 0.516 [0.498, 0.535] · 0.588 (n 2855) |
| ES_1h | 0.440 | 2.02 | 2.99 | 0.254 / 0.0019 | 0.471-0.508 | 0.483 [0.451, 0.515] · 0.433 (n 934) | 0.377 [0.346, 0.409] · 0.129 (n 899) |
| YM_1h | 0.433 | 2.04 | 3.00 | 0.262 / 0.0019 | 0.434-0.500 | 0.426 [0.395, 0.459] · 0.253 (n 917) | 0.348 [0.317, 0.380] · 0.050 (n 888) |
| RTY_1h | 0.440 | 2.01 | 2.95 | 0.269 / 0.0020 | 0.446-0.485 | 0.412 [0.380, 0.445] · 0.199 (n 893) | 0.348 [0.317, 0.381] · 0.077 (n 859) |
| 6E_5m | 0.461 | 1.94 | 2.89 | 0.264 / 0.0027 | 0.475-0.526 | 0.504 [0.476, 0.532] · 0.577 (n 1214) | 0.465 [0.437, 0.493] · 0.448 (n 1209) |
| 6B_5m | 0.456 | 1.96 | 2.90 | 0.245 / 0.0030 | 0.475-0.528 | 0.547 [0.518, 0.576] · 0.625 (n 1146) | 0.510 [0.481, 0.539] · 0.568 (n 1151) |
| BTC_1h | 0.453 | 1.97 | 2.96 | 0.258 / 0.0019 | 0.469-0.498 | 0.456 [0.448, 0.464] · 0.297 (n 13664) | 0.486 [0.478, 0.495] · 0.446 (n 13644) |
| BTC_4h | 0.476 | 1.89 | 2.79 | 0.272 / 0.0019 | 0.488-0.517 | 0.492 [0.476, 0.509] · 0.488 (n 3481) | 0.490 [0.474, 0.507] · 0.468 (n 3462) |
| BTC_1d | 0.458 | 1.95 | 2.81 | 0.295 / 0.0023 | 0.463-0.561 | 0.526 [0.482, 0.569] · 0.375 (n 502) | 0.555 [0.509, 0.599] · 0.606 (n 467) |

(a) **Effective number of votes.**
- Mean pairwise vote correlation ρ̄ = 0.43-0.48 in every dataset, so **N_eff = 10/(1 + 9ρ̄) = 1.89-2.04**. The eigen participation ratio is 2.79-3.00. OOS N_eff is the same, 1.87-2.04.
- **Ten votes are worth about two.**
- All 10 agree (|S| = 10) on **24.5-29.6% of OOS bars, versus 0.19-0.35% if they were independent** with the same marginal rates: 76-144× more often. |S| ≥ 8 occurs on 41-47% of bars versus 2-3%.
- An engine that reads "8 of 10 indicators agree" as rare, strong confluence would fire on almost half the bars.
  - **[R10]** Wording: |S| ≥ 8 means *at least 9* of the 10 votes agree (S = 2k − 10). "8 of 10" (|S| ≥ 6) is more frequent still, so the point holds a fortiori.

(b) **Naive-Bayes confidence vs the realised hit rate.**
- Per-vote OOS accuracy is 0.39-0.62; the per-dataset means are 0.42-0.54.
- The realised hit rate is **flat in |S|**. Median over datasets at H = 20: 0.492 at |S| = 1, 0.490 at |S| = 4, 0.516 at |S| = 8, 0.477 at |S| = 10.
- **Registered rule:** naive p > realised Wilson upper bound in the |S| ≥ 8 bucket in ≥ 2/3 of datasets. It is met in **5/15 (H = 20) and 8/15 (H = 60)**, and in 3/15 and 4/15 with the design-effect-adjusted Wilson. **Vote inflation as registered is NOT demonstrated.**
- **Why it fails:** the votes have no skill. Where they are anti-predictive OOS (CME 1h, BTC_1h), the naive model is confidently wrong in the *other* direction (YM_1h H = 60: naive p = 0.05 against a realised 0.35). The registered one-sided rule does not count that.
- **Exploratory X3 (post hoc).** The sign-agnostic version asks whether |p_naive − 0.5| exceeds the far end of the realised CI. That holds in **13/15 (H = 20) and 14/15 (H = 60)** datasets with plain Wilson, and in 6/15 and 9/15 with the design-effect-adjusted interval (the deff of the bucket hit rate is 7-34 because 20/60-bar outcomes overlap).
- **[R10]** The bracketed Wilson intervals in the table above are i.i.d. intervals on overlapping outcomes. They are 2.6-5.8× too narrow (√deff, deff 6.9-33.6), so the plain-Wilson counts (registered rule 5/15 and 8/15, X3 13/15 and 14/15) overstate the evidence. Quote the design-effect versions (registered 3/15 and 4/15, X3 6/15 and 9/15; `out/x3_overconfidence.csv`). Because the deff comes from the same block bootstrap (R10.2), even these are upper bounds.

(c) **IC of the vote sum.**
- IC(S) is never better than one vote or TREND:

| dataset | H | IC(S) OOS [CI] | IC(S) IS | best single vote (by IS) · its OOS IC | IC(TREND) OOS |
|---|---|---|---|---|---|
| NQ_L5m | 20 | +0.002 [-0.022, +0.024] | +0.003 | sep50_200 · -0.003 | +0.016 |
| NQ_L5m | 60 | +0.004 [-0.029, +0.034] | +0.012 | sep50_200 · -0.025 | +0.009 |
| NQ_L15m | 20 | -0.005 [-0.045, +0.034] | +0.014 | sep20_50 · -0.025 | -0.014 |
| NQ_L15m | 60 | -0.020 [-0.075, +0.038] | +0.027 | slope50 · -0.025 | -0.042 |
| NQ_L1h | 20 | -0.054 [-0.136, +0.029] | -0.002 | sep50_200 · -0.030 | -0.014 |
| NQ_L1h | 60 | -0.020 [-0.125, +0.078] | -0.010 | sep50_200 · -0.062 | -0.017 |
| NQ_5m26 | 20 | +0.016 [-0.102, +0.122] | +0.042 | didiff · +0.030 | +0.073 |
| NQ_5m26 | 60 | +0.089 [-0.067, +0.226] | -0.033 | stack · +0.080 | +0.096 |
| ES_5m | 20 | +0.025 [-0.085, +0.128] | -0.002 | stack · +0.028 | +0.044 |
| ES_5m | 60 | +0.079 [-0.071, +0.209] | -0.055 | stack · +0.059 | +0.069 |
| YM_5m | 20 | -0.026 [-0.129, +0.074] | -0.010 | stack · -0.047 | -0.025 |
| YM_5m | 60 | -0.002 [-0.132, +0.114] | +0.000 | macdh · -0.021 | -0.015 |
| RTY_5m | 20 | +0.002 [-0.094, +0.085] | +0.026 | didiff · +0.029 | +0.018 |
| RTY_5m | 60 | +0.035 [-0.110, +0.168] | -0.012 | sep50_200 · -0.058 | +0.013 |
| ES_1h | 20 | -0.058 [-0.200, +0.074] | -0.093 | macdh · -0.027 | -0.057 |
| ES_1h | 60 | -0.188 [-0.378, -0.041] | -0.054 | sep50_200 · -0.174 | -0.207 |
| YM_1h | 20 | -0.104 [-0.245, +0.026] | -0.057 | stack · -0.077 | -0.130 |
| YM_1h | 60 | -0.234 [-0.370, -0.101] | -0.090 | sep50_200 · +0.044 | -0.283 |
| RTY_1h | 20 | -0.121 [-0.244, -0.002] | -0.135 | stack · -0.082 | -0.101 |
| RTY_1h | 60 | -0.184 [-0.364, -0.024] | -0.188 | stack · -0.093 | -0.150 |
| 6E_5m | 20 | +0.002 [-0.127, +0.114] | -0.022 | sep20_50 · +0.040 | -0.032 |
| 6E_5m | 60 | -0.059 [-0.231, +0.079] | -0.074 | sep20_50 · +0.064 | -0.040 |
| 6B_5m | 20 | +0.039 [-0.111, +0.169] | -0.060 | sep20_50 · +0.064 | +0.019 |
| 6B_5m | 60 | +0.024 [-0.149, +0.151] | -0.087 | sep20_50 · +0.061 | +0.009 |
| BTC_1h | 20 | -0.024 [-0.063, +0.012] | +0.040 | sep50_200 · -0.016 | -0.012 |
| BTC_1h | 60 | +0.013 [-0.043, +0.065] | +0.049 | sep50_200 · -0.004 | +0.020 |
| BTC_4h | 20 | +0.005 [-0.072, +0.082] | +0.085 | sep50_200 · +0.016 | +0.000 |
| BTC_4h | 60 | -0.023 [-0.133, +0.079] | +0.091 | stack · -0.003 | +0.008 |
| BTC_1d | 20 | +0.054 [-0.202, +0.267] | +0.148 | sep20_50 · +0.026 | +0.093 |
| BTC_1d | 60 | +0.127 [-0.218, +0.392] | +0.135 | sep20_50 · +0.118 | +0.154 |

- At H = 20 the median OOS IC(S) is +0.002, against +0.003 for the best single vote chosen by IS. At H = 60 it is +0.004.
- Summing ten votes adds nothing because they are one measurement.

(d) **Drowning a non-momentum signal.**
- C_k = (n(dol) + votes 1..k)/(k + 1). Medians over datasets, OOS, H = 20 (H = 60 is the same to ±0.01):

| k (momentum votes added) | 0 | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|---|
| ρ(C_k, dol) | 1.00 | 0.79 | 0.71 | 0.65 | 0.59 | 0.51 | 0.55 |
| ρ(C_k, TREND) | 0.25 | 0.71 | 0.75 | 0.80 | 0.85 | 0.89 | 0.78 |
| OOS IC(C_k) | −0.012 | −0.021 | +0.002 | −0.003 | −0.002 | −0.010 | −0.003 |

- **After 5 momentum votes the "composite" is 89% trend (rank correlation) and only half the original DOL signal.** It is a trend gauge with a DOL label.
- Here neither component predicts at this horizon, so the IC does not move. The harm is to interpretation and to any signal that does carry information.

### B8. Q4: confirmed-pivot RSI divergence

Events come from the pivot *confirmation* bar (i2 + p). The comparison is the same price pattern (higher high / lower low, 5-60 bars apart) without divergence. Sides are pooled. Calendar-block bootstrap: 7 days for CME/FX; 40 or 120 days for crypto.

| group | p | H | n div / no-div | mean y_rev div / no-div (ATR) | Δmean [95% CI] | P(reversal first) div / no-div | Δ [95% CI] | Holm | Δmean halves | Δrev halves | pass |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cme | 3 | 20 | 7663 / 25155 | -0.020 / -0.010 | -0.010 [-0.113, +0.090] | 0.505 / 0.502 | +0.003 [-0.010, +0.014] | no | -0.05 / +0.03 | -0.003 / +0.008 | no |
| cme | 3 | 60 | 7646 / 25101 | -0.061 / -0.026 | -0.035 [-0.269, +0.198] | 0.504 / 0.502 | +0.002 [-0.011, +0.014] | no | -0.11 / +0.04 | -0.004 / +0.008 | no |
| cme | 5 | 20 | 5968 / 16529 | -0.068 / +0.009 | -0.077 [-0.224, +0.069] | 0.498 / 0.501 | -0.003 [-0.020, +0.015] | no | -0.05 / -0.11 | +0.015 / -0.021 | no |
| cme | 5 | 60 | 5957 / 16500 | -0.013 / +0.017 | -0.030 [-0.276, +0.215] | 0.496 / 0.500 | -0.003 [-0.021, +0.015] | no | -0.02 / -0.04 | +0.014 / -0.021 | no |
| crypto | 3 | 20 | 1992 / 6662 | -0.313 / -0.079 | -0.234 [-0.449, -0.021] | 0.545 / 0.499 | +0.046 [+0.022, +0.072] | no | -0.20 / -0.27 | +0.048 / +0.044 | no |
| crypto | 3 | 60 | 1990 / 6656 | -0.664 / -0.302 | -0.362 [-0.677, -0.061] | 0.543 / 0.500 | +0.043 [+0.021, +0.066] | no | -0.47 / -0.27 | +0.044 / +0.042 | no |
| crypto | 5 | 20 | 1640 / 4564 | -0.201 / +0.018 | -0.220 [-0.482, +0.055] | 0.508 / 0.483 | +0.025 [-0.009, +0.057] | no | -0.23 / -0.21 | +0.015 / +0.034 | no |
| crypto | 5 | 60 | 1637 / 4559 | -0.690 / -0.229 | -0.461 [-0.850, -0.027] | 0.511 / 0.484 | +0.026 [+0.004, +0.051] | no | -0.67 / -0.27 | +0.017 / +0.034 | no |
| fx | 3 | 20 | 274 / 947 | -0.349 / +0.019 | -0.368 [-1.140, +0.337] | 0.456 / 0.496 | -0.040 [-0.122, +0.054] | no | +0.07 / -0.68 | +0.044 / -0.111 | no |
| fx | 3 | 60 | 273 / 941 | -1.262 / +0.176 | -1.438 [-2.107, -0.606] | 0.452 / 0.497 | -0.045 [-0.129, +0.055] | no | -1.19 / -1.57 | +0.043 / -0.119 | no |
| fx | 5 | 20 | 213 / 636 | +0.089 / +0.214 | -0.125 [-0.668, +0.415] | 0.462 / 0.533 | -0.071 [-0.126, -0.012] | no | -0.44 / +0.20 | -0.083 / -0.059 | no |
| fx | 5 | 60 | 212 / 631 | -0.024 / +0.323 | -0.347 [-1.770, +0.975] | 0.458 / 0.534 | -0.076 [-0.132, -0.021] | no | -1.76 / +1.01 | -0.081 / -0.071 | no |

- **0 of 12 tests pass.** No test is Holm-significant in the registered direction.
- **CME** (7,663 divergences against 25,155 controls at p = 3):
  - The mean reversal move differs by −0.010 ATR [−0.113, +0.090] at H = 20 and −0.035 [−0.269, +0.198] at H = 60.
  - The first-passage ±1 ATR reversal-first rate is **50.5% vs 50.2%** (+0.3 pp [−1.0, +1.4]), against a 50.0% all-bar base rate and 50.0% for all pivot confirmations.
  - p = 5 gives the same picture (−0.3 pp).
  - **RSI divergence does not predict reversal beyond the base rate on CME index futures.**
- **BTC** is mixed in sign and fails the pass rule, which needs both positive:
  - The reversal-first rate is higher: +4.6 pp [+2.2, +7.2] at p = 3, H = 20; +4.3 pp at H = 60.
  - The mean H-bar move goes the **continuation** way: −0.23 ATR [−0.45, −0.02] at H = 20 and −0.36 [−0.68, −0.06] at H = 60. Both sides agree in sign.
  - So the first 1-ATR wiggle reverses slightly more often, but the drift after a divergence follows the new extreme. These are uncorrected, opposite-direction findings on one asset; they are not actionable.
- **FX** has only 6 calendar blocks (5 weeks), so its CIs are unreliable. Its point estimates are negative.
- The study had already shown (`smt_inter.final.md` §1.1) that divergences fired on the swing bar instead of the confirmation bar inflate win rates from ~50% to 55-62% (a look-ahead artifact). With the confirmation-bar timing used here, RSI divergence on CME sits at 50%.

### B9. Robustness

- **Entry at O_{t+1} instead of C_t** (H = 20, all 570 OOS ICs): the largest |ΔIC| is 0.0056 (dist20). Nothing changes.
- **As-registered data** (no C1/C2 repair), for the 9 repaired datasets:
  - CME 1h: OOS ICs move by up to 0.049 (YM), 0.038 (RTY) and 0.022 (ES); IS ICs by up to 0.078 (RTY).
  - 5m: up to 0.048 on RTY_5m (median 0.002), 0.017 on YM_5m, 0 on NQ/ES.
  - The registered "useful" verdicts are **unchanged (0 of 38 at both H)**. P-ICs number 19 instead of 24, all in the same YM_1h/RTY_1h H = 60 episode (plus 6B ADX).
  - The repair matters for the size of the 1h effects, not for any conclusion.

### B10. Number of variants and multiple testing

| Family | Tests |
|---|---|
| T1 + T2 | 38 signals (22 directional + b1 + dol + 3 unsigned + 3 A-set + 5 cluster + 3 PC; A10 allowed ≤ 11 B-set, 8 were formed) × 15 datasets × 2 H = **1,140 OOS ICs** (+1,140 IS). BH q = 0.10 within each H (570). |
| Open-entry robustness | 570 |
| As-registered robustness | 38 × 9 × 2 H × 2 segments = 1,368 |
| T3 | 660 regime-cell ICs + 240 regime differences OOS (and as many IS). Holm within factor × dataset × H. |
| T4 | 24 non-baseline models × 15 × 2 = 720 ΔIC tests |
| T5 | 15 × 2 designs, 10 |S| buckets each |
| Q4 | 12 pooled tests (Holm) + 60 per-dataset cells + sides and halves (descriptive) |
| Exploratory (post hoc) | X1: 30 ICs; X2-X4: descriptive |

Nothing was dropped for its result. Every table is in `out/`.

---

## C. Deviations from the pre-registration

C1-C13 were fixed **before any outcome statistic was computed** (`out/deviations_preoutcome.md`, SHA `a5722f58…`, 2026-11-30T09:57:55Z). X1-X4 and C14 came after.

- **C1. CME 1h repair (ES/YM/RTY).**
  - **Problem.** A1 registered these files with Panama adjustment at 4 roll bars. The data-lab QC (`apexdata.qc_frame`) flags 71 (YM) and 68 (RTY) off-contract bars, which is > 1%, so the data lab's own pre-declared rule *excludes* these vendor files. E2's guard v2 finds the same in-out bars. E7 showed they manufacture negative autocorrelation, which would bias exactly the momentum/reversal question asked here.
  - **Repair.** bad = E2 guard v2 ∪ data-lab off-contract ∪ data-lab stale. Runs < 24 bars apart merge into windows, and the windows are deleted. Panama is applied at each splice whose window holds a registered roll bar or whose gap is > 4 median ranges (only ES 2025-05-22, the roll E2 found unguarded), and at each surviving registered roll bar. The registered roll at ES 2025-06-08 is kept as registered; its gap is +5.25 points, an ordinary weekend gap.
  - **Effect.** See B9: no verdict changes.
- **C2. One-minute and FX flags.** Data-lab off-contract/stale 1m bars are dropped before 5m resampling. The FX vendor 5m files get the same QC.
- **C3.** Rows whose outcome window crosses a splice are excluded.
- **C4.** One common row set per dataset × H × segment (all features, n(x), factors and outcome finite).
- **C5. p-values for BH/Holm** use a normal approximation with the bootstrap SE. The percentile p-value floors at 1/2000, which makes BH unable to reject at m = 570. CIs stay percentile.
- **C6.** Bootstrap blocks follow bar time.
- **C7.** B-set clusters have ≥ 2 members. The pooled correlation is the equal-weight average of the per-dataset matrices; PC signs are fixed as stated.
- **C8.** β_S is fitted with an intercept; only the slope is applied.
- **C9.** T3 "regime difference" = the extreme-cell difference per family, with Holm as stated.
- **C10.** T5 naive-Bayes form; plain Wilson plus a design-effect Wilson; the 2/3 rule counts datasets with n ≥ 30; best vote chosen by IS |IC|.
- **C11.** Q4 uses the immediately preceding pivot; group pooling uses shared calendar blocks; the test p is max of the two one-sided p (intersection-union); halves are a 50/50 split.
- **C12.** "Median OOS |IC|" = the median over datasets of |IC_d|.
- **C13.** T4 raw features enter unscaled.
- **C14 (bookkeeping, post-run).** The first full run crashed in its last stage, the as-registered robustness, on a dictionary lookup for the `@reg` dataset names. The lookup was fixed and only that stage was rerun (`e9analyze.py robust`). The earlier stages use fixed seeds and were not rerun; their files are unchanged.
- **Exploratory (post hoc, after the results; not part of any pass rule).**
  - X1: the orthogonalised MOMCHG⊥.
  - X2: vote agreement against independence.
  - X3: sign-agnostic overconfidence.
  - X4: z-distribution IS vs OOS.

---

## D. Design implications for APEX (spec 8, 13.2, 25)

### D1. Consolidated factor definitions (exact; Pine-implementable; bars ≤ t only)

```
A      = ta.atr(14)                                   // Wilder RMA of true range
n(x)   = math.max(-3, math.min(3, x / math.sqrt(ta.sma(x*x, 500))))
E_k    = ta.ema(close, k)
stack  = sign(close-E20) + sign(E20-E50) + sign(E50-E100) + sign(E100-E200)
tstat50 = OLS t-statistic of the slope of close on bar index over the last 50 bars
TREND   = avg( n(stack), n((E50-E200)/A), n((E50-E50[5])/(5*A)), n(tstat50), n((close-close[40])/A) )
STRETCH = avg( n((close-E20)/A), n(ta.rsi(close,14)-50), n((close-sessionVWAP)/A) ) - 0.7128*TREND
MOMCHG  = avg( n(acc20), n(accroc), n(dmacdh) )
          acc20  = slope20 - slope20[5],  slope20 = (E20-E20[5])/(5*A)
          accroc = (close-close[10])/A - (close[10]-close[20])/A[10]
          dmacdh = macdh - macdh[5],  macdh = (macd - ta.ema(macd,9))/A,  macd = E12 - E26
MOMCHG_perp (exploratory X1) = MOMCHG + 0.0693*TREND - 0.7244*STRETCH
```

- **Orthogonal set** (IS |ρ| ≤ 0.18 for every pair in every dataset): {TREND, STRETCH, MOMCHG⊥}.
- With the frozen MOMCHG the set is *not* orthogonal (ρ ≈ 0.5 with STRETCH). If MOMCHG is shown at all, show MOMCHG⊥.
- **Note:** the accroc line uses A[10] for the older leg, because roc10_{t−10} was divided by the ATR of bar t − 10. Pine must reproduce that exactly.

### D2. Sign and strength by regime

At H = 20 and 60 bars, in every volatility, trend/range and session cell (B5):
- Median OOS ICs per cell are within ±0.06 for CME and crypto, except CME TREND vol_N (−0.10) and crypto TREND vol_E (+0.11) at H = 60. FX cells (two 5-week datasets) reach ±0.20.
- None of these has a Holm-supported counterpart in another group or in IS. The CME vol_N value is the 1h Dec 2025-Apr 2026 episode again.
- No cell has a sign that is stable across datasets and supported by IS.
- **There is no regime in which TREND, MOMCHG or STRETCH has a reliable directional sign.**
- The one sizeable OOS pattern, 1h reversion of trend at 60 bars on CME, is confined to Dec 2025-Apr 2026. A model must not be fitted to it.

### D3. Recommended weights

| Factor | Directional weight (Bias Score, spec 13 B) | Regime-specific weight | Allowed use |
|---|---|---|---|
| TREND | **0 (neutral)** | none | One descriptive context state (up / flat / down from sign and \|TREND\| ≥ 1), shown as context with evidence level "tested: no predictive value (E9)" |
| STRETCH | **0 (neutral)** | none | Reason code ("extended vs EMA20/VWAP"); never a reversal trigger. This agrees with E10, where the VWAP stretch had no edge. |
| MOMCHG / MOMCHG⊥ | **0 (neutral)** | none | Reason code only |
| RSI divergence | **0** | none | Omit, or label "pattern only, no measured edge". Never a reversal or confidence booster. |
| ADX / ER20 / VR | **0** | none | Descriptive strength only. E4 found the trend/range labels are window artefacts. |

This follows spec 25: "When a feature does not improve out-of-sample performance, remove it. When several features measure the same thing, consolidate them."

### D4. Engine rules derived from the evidence

1. **Never count trend/momentum indicators as separate votes.** Ten classic votes carry N_eff ≈ 2. All ten agree on a quarter of all bars. Any confluence count or "x of N agree" display built from them overstates evidence by about 5×.
2. **At most one trend/momentum item** may enter any score, and in the Directional Bias Score its weight is 0 (D3). If a later experiment finds OOS value, it enters as a single factor (TREND), never as its components.
3. **Mixing momentum votes with DOL evidence turns the composite into a trend gauge** (B7 d). The DOL/liquidity evidence must be scored separately, as spec 13 already requires ("do not collapse everything into one score").
4. **Confidence must come from calibration, not from agreement counts.** Here the naive-Bayes "probability" ranges from 0.05 to 0.81 while realised hit rates stay within 0.35-0.57.
5. **Data.** Momentum and autocorrelation statistics on vendor continuous-futures files must be computed after contract-interleaving repair (C1). On TradingView, the continuous-contract back-adjustment setting changes MA levels at rolls but not ATR-normalised slopes; the APEX user guide should state this.

### D5. What this means for DOL v2's momentum side vote

The study (`bias_dol.final.md`) found the v2 structure/momentum side vote has coin-flip skill. E9 extends that to every classic trend/momentum feature and factor on 15 datasets, OOS. The recommended replacement is **no momentum vote**. Bias comes from the DOL geometry (E3: distance and volatility carry the information) and is displayed with TREND as context only.

---

## E. Caveats

- **The datasets are not independent.**
  - NQ_L5m/15m/1h share one price series.
  - The four 2026 5m CME series cover the same 3 months.
  - ES/YM/RTY 1h share the same 13 months.
  - The "≥ 3 datasets in ≥ 2 groups" rule needs crypto or FX to replicate, which guards against this, but any CME-only count overstates the evidence.
- **The OOS windows differ by dataset** (B1), from 2 weeks (FX) to 3 years (BTC_1d).
  - FX (2-week OOS, 11 bootstrap blocks; 6 calendar blocks in the pooled Q4) and BTC_1d (9 blocks OOS at H = 60) have very wide, possibly anti-conservative CIs.
  - With few blocks the percentile bootstrap undercovers.
  - **[R10]** Measured (R10.2): the registered 95% CI excludes 0 in 9.5-13% (CME 1h), 7-12% (CME 5m 2026), 13-15% (FX) and 12-18% (BTC_1d) of true-null tests. The problem is not limited to FX and BTC_1d: it covers the CME 1h datasets that carry 23 of the 24 P-ICs.
- **Spearman IC tests monotone association.** Non-monotone shapes are not tested beyond the regime cells: for example a cubic "weak trends persist, strong revert" (Safari & Schmidhuber 2025, cited in the study) or tail-only effects. If such an effect exists it is small: no regime cell or quintile-like split (the trend regime is a percentile split of ER) shows it reliably.
- **Only H = 20 and 60 bars are tested,** as registered. E17 covers other horizons.
- **No transaction costs.** Any IC this small would not survive costs at these horizons (E2, E16).
- **The repair deletes about 4% of the YM/RTY 1h bars and adds level splices.** The as-registered results are reported beside it (B9).
- **The "dol" comparator is a simplified swing-level DOL, not the engine's.** It serves only as a non-momentum signal in the drowning demonstration.
- **RSI divergence was tested with RSI(14), pivots p = 3/5 and a 5-60-bar spacing only.** Hidden divergence and other oscillators were not tested.

---

## F. Reproduction

```
cd apex/validation/python/experiments/E9_momentum_factors
PY=$SP/apexvenv/bin/python          # numpy 2.5.5, pandas 3.1.1, scipy 1.18.1
nice -n 10 $PY -I e9feat.py         # ~2 min: out/feat_<ds>[@reg].npz, out/data_log_*.json (repair logs)
$PY -I test_e9_causal.py            # prefix test: expect "TOTAL MISMATCHES 0"
nice -n 10 $PY -I e9analyze.py      # ~6 min: Q1, factors, T1-T5, Q4, robustness -> out/res_*.csv
$PY -I e9analyze.py robust          # the as-registered robustness stage alone
$PY -I e9explore.py                 # exploratory X1-X4 -> out/x*_*.csv
$PY -I e9report.py                  # every table rendered -> out/report_tables.md
```

Inputs:
- raw files under `$SP/brief/study/{amt_data,smt_data}/cme`, `$SP/brief/study/classic_tools/btc_1h.csv`, and `$SP/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv`;
- the data-lab flag sidecars `apex/validation/data/qc/*_1m.flags.csv.gz` and `apexdata.qc_frame`;
- E2's `e2data.guard_v2_extra`.

All seeds are fixed (bootstrap seed = H, +100 T3, +200 T4, +300/+400 T5, +500 + p + H Q4).

---

## Red-team verification (R10)

Verifier R10, 2026-12-03. A first R10 pass (2026-11-30) wrote `r10_verify.py` and the first null runs but stopped before checking anything else. This pass reran everything the verdict relies on. Code: `apex/validation/python/experiments/E9_momentum_factors/r10_verify.py` (subcommands `rerun`, `compare`, `indep`, `data`, `null`, `calib`, `placebo`; its docstring lists the exact runs). Outputs: `out/r10_*.csv` (git-ignored). Python: `$SP/apexvenv` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1).

### R10.1 What was reproduced

| Check | How | Result |
|---|---|---|
| Pre-registration integrity | SHA-256 of `out/prereg_frozen.md` and `out/deviations_preoutcome.md`; section A of this file against the frozen file | `ffcdd398…` and `a5722f58…` match the stored values. Section A is byte-identical to the frozen file, before and after the R10 edits. |
| Full pipeline from the raw files | `rerun`: `e9feat.build` for all 24 datasets (15 + 9 as-registered), then `e9analyze.main`, into a scratch folder with today's inputs (vendor files, data-lab QC sidecars, E2 guard). Then `compare`. | All 24 stored `res_*` tables are reproduced: max absolute difference 0 (8e-15 in the two JSON files), identical NaN patterns and labels. The C14 crash does not recur. |
| Independent re-implementation | `indep`: own pandas/scipy code for Wilder ATR/RSI/DMI/ADX, EMAs, rolling-OLS t-stat, VWAP, signed ER, the factors, row sets and Spearman ICs; own loop-based pivots and first passage; BTC and NQ_L loaders rebuilt from the raw files | 192 feature arrays (6 datasets): max relative difference 1.8e-11, 0 NaN-pattern mismatches. 168 ICs (7 signals × 6 datasets × 2 H × IS/OOS): max difference 2.1e-7, identical n. Q4 (16 cells): 1.8e-15. T5 \|S\| ≥ 8 bucket (12 cells): identical. Loaders: identical rows and prices. |
| No lookahead | `test_e9_causal.py` rerun on YM_1h, RTY_1h and 6B_5m (the P-IC datasets) and BTC_1d; code reading | 0 mismatches (8 random cuts × 60 arrays + both divergence event lists per dataset). By reading: pivots are used only from i + p; the percent rank uses the previous 500 values; n(x) is a trailing RMS (no full-sample normalisation); outcomes use t+1..t+H; IS ends H bars before the cut. Every outcome-fitted model (T4 OLS/ridge, winsorisation, standardisation) is fitted on its own dataset's IS. The pooled-IS fits (β_S, clusters, PCs, X1) use features only, so the calendar overlap between one dataset's IS and another's OOS leaks no outcome. |
| Timezones | Position of the daily CME halt in the raw files | CME 1h: the missing hour is 21:00 UTC in summer and 22:00 UTC in winter (= 17:00 ET), so the files are UTC open-labelled, as assumed. FX 5m: halt at 21:00 UTC after the US DST switch, so UTC. NQ 1-minute: labels 17:01-18:00 ET are missing, so the file is ET close-labelled and the −1 min shift is right. |
| Rolls and interleaving (C1) | `data`: the same symbol in two vendor files; cross-instrument residuals | The repaired ES/YM/RTY 1h closes match the 1-minute files bucketed to 1h over 2026-01-20..04-15 (1,334-1,335 hours): corr 1.000, max difference 0.06 robust SD. Cross-instrument (YM~ES, RTY~ES, ES~YM): 0-5 jump-and-back residual pairs > 6 SD per segment. Each one inspected is an RTH-open (09:00-10:00 ET) idiosyncratic move or a move of the reference instrument, not a stray contract print. The OOS window that carries the P-ICs is clean. NQ_L1h's 8 largest open gaps (1.9-4.2 ATR) are all Sunday 18:00 reopens, none at a quarterly roll, so the source is back-adjusted. Repair logs: 0 residual in-out bars; the Panama gaps at the Dec/Mar rolls (ES 56.5/34.5, YM 332/289) have the size of real calendar spreads. |
| GC | Code reading | GC and CL are never loaded (not in `DATASETS`), as registered. |
| Headline numbers | Stored `res_*`/`x*` tables against the text | Every number checked in the executive summary and B1-B9 matches: 0/38 useful at both H; P-IC 0 (H = 20) and 24 (H = 60: YM_1h 20, RTY_1h 3, 6B_5m 1); OOS \|z\| > 1.96 4.6% at H = 20; 68/231 redundant pairs; PC1 0.546-0.590, k80 = 3, PR 2.51-2.75; β_S = 0.7128; X1 coefficients (+0.0693, −0.7244), with max \|ρ\| 0.136/0.118; N_eff 1.89-2.04; the registered T5 rule 5/15 and 8/15 (deff 3/15, 4/15); Q4 all 12 rows; T3 5/240; T4 0 passes; open-entry max \|ΔIC\| 0.0056. |

### R10.2 Problem found: the registered block bootstrap is anti-conservative on short OOS segments

The P-IC rule uses a 95% percentile CI from a non-overlapping block bootstrap with B = max(2H, bars per session), plus BH on a normal p from the bootstrap SE (C5). The OOS segments are short: CME 1h holds 18 blocks at H = 60 (55 at H = 20), FX 10-11, BTC_1d 9-27, the 2026 CME 5m series 24. Caveat E suspected undercoverage for FX and BTC_1d only. R10 measured it for all four short shapes.

**Null simulation** (`null`, `calib`). GARCH(1,1)-t random walks (8 sub-steps per bar for OHLC) have no mean predictability, so every true IC = 0. Paths shaped like each dataset were pushed through E9's own code: features, n(x), the frozen factor definitions, `rows`, and the same bootstrap and seeds, for all 37 signals (dol replaced by noise).

| Shape (E9 datasets) | Reps | OOS blocks H = 20 / 60 | Null tests with CI excluding 0, H = 20 | H = 60 | Same with B = max(4H, bps), H = 20 / 60 | True SD of the IC / median bootstrap SE, H = 20 / 60 |
|---|---|---|---|---|---|---|
| cme1h (ES/YM/RTY_1h) | 380 | 55 / 18 | 9.5% | 13.0% | 10.3% / 16.0% | 1.12 / 1.14 |
| cme5m26 (NQ/ES/YM/RTY 5m, 2026) | 40 | 24 / 24 | 7.2% | 11.5% | 7.2% / 11.5% | 1.05 / 1.17 |
| fx5m (6E/6B) | 190 | 11 / 10 | 13.2% | 14.7% | 13.2% / 14.7% | 1.23 / 1.26 |
| btc1d (BTC_1d) | 150 | 27 / 9 | 12.2% | 18.3% | 14.7% / 24.3% | 1.10 / 1.16 |

- The nominal rate is 5%. Longer blocks make it worse because they leave fewer blocks.
- On average the true SD of the IC exceeds the median bootstrap SE by 5-26%, and with 9-55 blocks the SE is also noisy. The tests that reject are therefore preferentially the ones whose SE happened to come out low.
- **Real-data placebo** (`placebo`): the real YM/ES/RTY 1h OOS features (H = 60, all 38 signals) were paired with unrelated, equally long outcome stretches from NQ_L1h (1,469 windows, about 8 independent) and BTC_1h (7,626 windows, about 37 independent).
  - The IC's sampling SD is 0.66-1.20 × the simulated null SD (median 0.94-1.00), so the simulated null is realistic.
  - For the 23 CME P-ICs, the BTC-placebo SD is 1.03-2.06 × E9's bootstrap SE (median 1.54), e.g. dist20 0.078 vs 0.038 and roc10 0.055 vs 0.027.
  - In-sample HAC (Bartlett, lag 4H) does not fix this: median HAC SE / bootstrap SE = 1.04 (0.83-1.24). Both estimate a long-run variance from only about 10-30 effective observations.
- **Not simulated:** NQ_L 5m/15m/1h and BTC 1h/4h, which have hundreds of blocks. The cme1h H = 20 case (55 blocks, SD/SE ≈ 1.12) suggests their tests are mildly anti-conservative too (about 7% at nominal 5%), not badly.

### R10.3 Re-judged results

The P-IC rule was re-applied with the IC's sampling SD from a calibrated null (z = IC / SD_null; the same-sign and BH q = 0.10 rules over the 570 tests per H are unchanged). The four simulated shapes cover 10 datasets. The placebo variants replace the SD for the three CME 1h datasets at H = 60. E9's own p is kept for the 5 long datasets, which is the lenient direction. Files: `out/r10_rejudged_oos.csv`, `out/r10_rejudged_placebo.csv`, `out/r10_pic_sensitivity.csv`, `out/r10_rejudged_asregistered.csv`.

| Sampling SD used | P-IC H = 20 | P-IC H = 60 | Where | "Useful" signals |
|---|---|---|---|---|
| E9 block bootstrap (as reported in B4) | 0 | 24 | YM_1h 20, RTY_1h 3, 6B_5m 1 | 0 / 38 |
| Simulated GARCH null | 0 | **0** | — | 0 / 38 |
| Real-data placebo, NQ_L1h outcomes | 0 | **0** | — | 0 / 38 |
| Real-data placebo, BTC_1h outcomes | 0 | **13** | YM_1h 12, RTY_1h 1 | 0 / 38 |
| Real-data placebo, mean of the two sources | 0 | **0** | — | 0 / 38 |
| As-registered data (B9), simulated null | 0 | **0** (E9 rule: 19) | — | 0 / 38 |

- For the 23 CME 1h P-ICs, \|z\| is 2.88-6.56 with E9's bootstrap SE, 1.66-3.23 with the simulated null SD and 1.92-3.57 with the BTC placebo SD.
- BH is step-up: the BTC-placebo variant passes 13 because 13 p-values fall under k × 0.10/570, not because any single one is extreme (smallest p 0.00036).
- So the CME 1h H = 60 reversion sits **on the BH boundary**. It is not the strong result B4's 24 P-ICs (E9 p down to 1e-10) suggest.
- What remains true: 28% of the 111 CME 1h OOS tests at H = 60 have calibrated \|z\| > 1.96 (E9's z: 50%). The Dec 2025-Apr 2026 reversion is a real nominal deviation, but it is one episode on three co-moving index futures, carried by about 2 effective dimensions. That is E9's own reading ("one market episode"). On every other calibrated shape and horizon, the calibrated \|z\| > 1.96 rate is 0-5.4%.
- The 6B_5m ADX P-IC has calibrated z = 2.20 (p = 0.028) and does not survive any variant.
- No variant meets the "useful" rule (≥ 3 datasets in ≥ 2 groups), so **0 of 38 useful at both H is unchanged**.

### R10.4 Other corrections and notes

1. **T5 intervals (i.i.d. CIs on overlapping samples).** The B7 table's bracketed Wilson intervals, and the registered rule's comparison, treat bars whose 20/60-bar outcomes overlap as independent. The design effect is 6.9-33.6, so they are 2.6-5.8× too narrow.
   - The plain-Wilson counts (registered rule 5/15 and 8/15, X3 13/15 and 14/15) overstate the evidence.
   - The valid counts are the design-effect ones: 3/15 and 4/15 for the registered rule, 6/15 and 9/15 for X3. None reaches 2/3, and since the deff comes from the same bootstrap, they are upper bounds.
   - The parts of T5 that need no interval stand: N_eff ≈ 2 of 10, agreement 76-144× independence, and the flat hit rate in \|S\|.
2. **Wording.** \|S\| ≥ 8 means *at least 9* of the 10 votes agree. "8 of 10 agree" (\|S\| ≥ 6) is even more frequent than the 41-47% quoted, so the point holds a fortiori.
3. **Omitted figure.** B4 quotes the OOS \|z\| > 1.96 share at H = 20 (4.6%) but not at H = 60 (12.8%; IS 16.8%). Calling 4.6% "the null rate" is fair only in the sense that E9's own test rejects 7-18% of true-null tests on the short datasets.
4. **"The 2026 5m CME series show the opposite sign".** At H = 60 TREND is +0.096 (NQ), +0.069 (ES), +0.013 (RTY) and −0.015 (YM). Three of four have the opposite sign, not all, and none has a CI excluding 0.
5. **Other bootstrap-based results** (T3 regime cells and differences, T4 ΔIC, Q4 CIs, X1) use the same bootstrap and inherit its anti-conservative bias. Each is already null or fails its pass rule, so calibration can only remove the few nominally significant cells (the 5 Holm-significant regime differences, the 1-2-dataset T4 counts, X1's one NQ_5m26 cell). They were not recomputed.
6. **No other defect found.** Specifically: no undisclosed variant (every family in B10 matches the code); C1-C13 were hashed before outcomes, as stated; and the C14 partial rerun is harmless, since the full rerun reproduces every file.

### R10.5 Not checked
- The D1 formulas were checked against the code, not run in Pine. Pine's `ta.ema` seeds with an SMA and e9lib with the first value; after the 600-bar warm-up the seed's weight in EMA200 is 0.3%.
- BTC timestamps were taken as UTC, as registered; this only moves the daily cut of BTC_1d.
- The bootstrap size for the long datasets (NQ_L, BTC_1h/4h) was not simulated (R10.2).

### R10.6 Verdict: confirmed with corrections

E9 reproduces bit for bit from the raw files. An independent re-implementation agrees to machine precision. There is no lookahead, timezones and roll repairs are right, and GC is excluded. Its conclusions stand:
- the 22 trend/momentum features hold about 2.6 dimensions;
- 10 classic votes are worth about 2;
- no feature, factor or combination is useful out of sample at 20 or 60 bars;
- no regime gives a reliable sign;
- confirmed-pivot RSI divergence has no edge on CME;
- every directional weight is 0.

**Correction:** the 24 H = 60 P-ICs (19 as-registered) are inflated by an anti-conservative block bootstrap on short OOS segments. With calibrated sampling SDs, 0-13 survive depending on the null model, all in the single CME 1h Dec 2025-Apr 2026 episode, and none counts toward "useful". The T5 plain-Wilson counts must be replaced by the design-effect counts. The design implications in D need no change. The general lesson for the other tracks: an IC CI from a block bootstrap with fewer than about 30 blocks should be calibrated by simulation or placebo before it is called significant.
