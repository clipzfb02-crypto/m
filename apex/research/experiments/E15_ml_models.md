# E15 · Machine learning vs simple heuristics, out of sample (spec Part X 18-18.2, 27.3, 28)

Role: R7 quantitative modeller (ML). Key: `E15_ml_models`.
Code: `apex/validation/python/experiments/E15_ml_models/` (outputs in `out/`, git-ignored).
Python: `$SP/venv_E15_ml_models` (numpy 2.5.5, pandas 3.1.1, scikit-learn 1.9.1, lightgbm 4.7.0, hmmlearn 0.3.3).

Status: PRE-REGISTRATION written 2026-11-28, before any label, outcome or model result of this experiment was computed.
Only data-structure QC had been run (`e15data.py` → `out/qc_data.json`: bar counts, segments, guard flags, GC interleave
counts). The SHA-256 of section A is stored with a UTC timestamp in `out/prereg.sha256` before the first outcome run.
Results go in section B. Any change from section A is listed in section C ("Deviations") with both versions.

---

## A. PRE-REGISTRATION (frozen)

### A0. Question and prior

Does machine learning beat simple heuristics **out of sample**, and can anything be deployed honestly in Pine? Three
separate targets: (a) a liquidity level touched within H bars (first passage), (b) direction at H, (c) the net outcome
of a simple setup proxy after costs.

Prior evidence (cited, not re-tested):
- `calib_ml.final.md` §0.1-0.2: the distance-matched touch baseline is already calibrated (slope 0.93-1.04 on 13 clean
  sets); no online learner beat it on clean data (best: −0.06 … +0.15% log loss).
- E3 (`out/primary_tests.txt`): none of 11 DOL ranking factors added to a distance-spline + vol BASE passes OOS on both TFs.
- E4: conditioning the touch surface on the volatility state lowers log loss by 0.4-1.5%.
- E1: no forecast method beats always-up in direction at H = 60. E2: no signal candidate passes after costs.
- E9: the trend/momentum features are redundant (2-3 effective dimensions).

**Prior expectation:** (a) the combined models match the fitted distance+vol heuristic, with at most small gains
(< 1% log loss) from volatility/session conditioning; (b) no model beats zero or trend; (c) no filter turns the setup
positive after costs. **No ML model is expected to be deployable.** A null result is an acceptable outcome.

### A1. Data

| ID | TF | Source | Span | Notes |
|---|---|---|---|---|
| NQL_1h, NQL_15m, NQL_5m | 1h, 15m, 5m | `i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv` resampled (E2 A1) | 2022-12-26 → 2025-12-11 | back-adjusted; ET bar-close stamps shifted −1 min |
| ES_1h, YM_1h, RTY_1h | 1h | `amt_data/cme/<SYM>/<SYM>_1h_*.csv` | 2025-03-21 → 2026-04-15 | Panama-adjusted at the 4 E2 roll bars; E2 guard v2 marks interleaved / stale bars as bad (ES 55, YM 222, RTY 173 bars) |
| CL_1h | 1h | `amt_data/cme/CL` | 2025-06-01 → 2026-04-15 | LOW QUALITY: holes > 50 h and open jumps > 8 robust σ are bad bars / segment breaks (12 bad, 10 segments); jumps Panama-adjusted |
| BTC_1h | 1h | `classic_tools/btc_1h.csv` | 2016-01-01 → 2025-01-07 | UTC spot; sessions by the ET clock, session day = UTC date |
| NQ_5m, ES_5m, YM_5m, RTY_5m | 5m | `amt_data/cme/<SYM>/<SYM>_1min_*.csv` resampled | 2026-01-20 → 2026-04-15 | roll 2026-03-15 22:00 UTC Panama-adjusted and bad; open jumps > 8 robust σ (not at a reopen) bad |

- **GC is excluded on both timeframes.** Evidence (`out/qc_data.json`): GC 1h has 128 open gaps > 4 ATR, 67 of them
  jump-and-back; the median volume of the jump-and-back bars is 4 contracts against a 257 median (63% below 5% of the
  median), i.e. thin prints of another contract month interleaved into the series. GC 1min has 104 jump-and-back bars.
  A volume-based repair would remove only ~63% of them and leave unidentified roll shifts, so no repair is attempted.
- **CL 5m is not used** (monthly rolls are not identifiable in the 1-min file, E9 A1).
- **Instruments** for "most instruments": NQ (NQL_1h, NQL_15m, NQL_5m, NQ_5m), ES, YM, RTY, CL, BTC = 6.
- Segments: a new segment starts after a hole (> 80 h CME, > 3 h BTC) and at every roll bar. **No label window may
  cross a segment boundary or contain a bad bar; no decision is taken on a bad bar.** Features are computed on the
  continuous (adjusted) series.
- Session day: CME = ET date of (bar open + 6 h); BTC = UTC date. Sessions (ET clock, bar open): ASIA [18:00, 02:00),
  LON [02:00, 08:00), NY [08:00, 18:00).

### A2. Decision rows and splits

- **Event time:** the close of bar t. Every feature uses bars ≤ t only. Warm-up: t ≥ 600 (bar index from the dataset start).
- **Stride** (to limit redundancy and compute): NQL_5m every 6th bar, NQL_15m and BTC_1h every 2nd bar, all others every bar.
- **Split per dataset, by bar index:** `T0 = floor(0.75·n)`.
  - **Dev** = rows with t + Hlab < T0 (purged), where Hlab is the label horizon of the target (13 for (c)).
  - **Test (UNTOUCHED)** = rows with t ≥ T0 + Hlab (embargo of Hlab bars).
  - **Walk-forward inside Dev:** the bars [0, T0) are cut into 5 equal blocks with starts B1..B5. For k = 2..5:
    train = Dev rows with t + Hlab < Bk (expanding, purged); validation = rows with Bk + Hlab ≤ t and t + Hlab < B(k+1)
    (B6 = T0). Four WF folds.
  - **Final fit:** all Dev rows; evaluated once on Test.
- **No hyperparameter is tuned** on WF or Test (all fixed below). WF results are reported for stability and ablation.
  The Test numbers are produced by the same frozen code. If a bug is found after Test results are seen, the fix and both
  versions are reported in section C.

### A3. Liquidity map (all causal)

- ATR `A_t` = Wilder RMA(14) of true range. σ50 = standard deviation of the close-to-close change over 50 bars (the
  engine's `potSig`, `baseline_v2.pine` 914-916).
- **Swings:** confirmed pivots L = R = 5 (engine `pivLen`): bar i is a swing high if `H_i > max(H_{i−5..i−1})` and
  `H_i ≥ max(H_{i+1..i+5})`; usable from bar i + 5; life 500 bars. Lows mirror.
- **PDH/PDL:** high / low of the previous complete session day, usable from the first bar of the new day, active for that
  day. **PWH/PWL:** previous session-week (CME: week starts Sunday 18:00 ET; BTC: Monday 00:00 UTC), active for that week.
- **Untaken:** a level is removed at the first bar after it became usable whose high ≥ level + tick (highs) or low ≤
  level − tick (lows): strict trade-through by at least one tick, as in E3.
- **FVG** (engine rule, `fvgMin` = 0.15): bullish at t if `L_t > H_{t−2}` and `L_t − H_{t−2} ≥ 0.15·A_t`; zone
  [H_{t−2}, L_t]; near edge (for price above) = L_t; untouched until a later low ≤ near edge; life 500 bars. Bearish mirrors.

### A4. Targets and labels

**(a) Liquidity touch (first passage).** Rows: at each decision bar, up to 4 candidate levels: PDH (if untaken and above
C_t), PDL (untaken, below), the nearest untaken confirmed swing high above C_t, the nearest untaken swing low below.
Keep levels at distance `d/A_t ∈ [0.25, 6]` (E3 band). Label `y = 1` if within bars t+1..t+H the high reaches
level + tick (or the low reaches level − tick). **H = 20 (primary), H = 60 (secondary).**

**(b) Direction at H.** `y = 1{C_{t+H} > C_t}`; ties dropped. **H = 20 (primary), 60 (secondary).**

**(c) Setup proxy net outcome.** The E2 C3 DOL_DIR idea in FAST mode, with this experiment's level set:
- `d_up` = (nearest untaken level above C_t among PDH, PWH and swing highs − C_t)/A_t, capped at 10 (10 if none);
  `d_dn` mirrors; `dol = (d_dn − d_up)/(d_dn + d_up)`.
- Raw state r_t = +1 if dol ≥ 0.33, −1 if dol ≤ −0.33, else 0. **Event** = onset: r_t ≠ 0 and r_t ≠ r_{t−1}.
- Trade in direction r_t: entry at O_{t+1}, exit at O_{t+13} (fixed horizon 12 bars, E2 primary engine).
- Gross R = r·(exit − entry)/A_t; net R = gross R − 2·cost_side/A_t (BTC: 2·0.0005·entry/A_t). Costs per side (E2 A6):
  NQ 0.375 pt, ES 0.30, YM 1.5, RTY 0.15, CL 0.0125, BTC 0.05% of price.
- Label `y = 1{net R > 0}`. Every onset is labelled (overlaps allowed); stride does not apply to (c).

### A5. Features (computed at the close of t from bars ≤ t)

`n(x) = clip(x / sqrt(SMA(x², 500)), −3, 3)` (causal RMS scale, E9 A2). E_k = EMA(close, k). HTF = session day for 1h
charts and the clock hour for 15m / 5m charts; HTF values come from the **last completed HTF bar before the current one**
(Pine `[1]` + `lookahead_on`).

| Group | Feature | Definition |
|---|---|---|
| TREND | trend | E9 TREND: mean(n(stack), n(sep50_200), n(slope50), n(tstat50), n(roc40)) |
| | ser20 | (C_t − C_{t−20}) / Σ_{j=t−19..t}\|C_j − C_{j−1}\| |
| | dist200 | n((C − E200)/A) |
| | htf_ema | sign(HTF close − HTF EMA20) |
| MOMENTUM | momchg | E9 MOMCHG: mean(n(acc20), n(accroc), n(dmacdh)) |
| | stretch | mean(n(dist20), n(RSI14 − 50)) (E9 STRETCH without vwapdev, which sits in VOLUME) |
| | roc10 | n((C_t − C_{t−10})/A) |
| VOLATILITY | lvr | ln(ATR14/ATR100) |
| | rvr | ln(rv20/rv100), rv = sqrt(mean squared log return) |
| | rng | (H_t − L_t)/A_t |
| | atrz | z-score of ln(A_t/C_t) against bars t−500..t−1 |
| VOLUME | rvol_tod | ln((V_t + 1)/(mean V at the same clock time over the previous 20 session days + 1)) |
| | rvol5 | ln((ΣV_{t−4..t} + 1)/(5·SMA(V,100) + 1)) |
| | vwap_dist | (C − VWAP)/A, VWAP = Σhlc3·V/ΣV from the session-day start |
| LIQUIDITY | ld_up, ld_dn | ln(d_up), ln(d_dn) as in A4(c) (capped at 10) |
| | dol | as in A4(c) |
| | pd_pos | (C − PDL)/(PDH − PDL), clipped to [−1, 2] |
| | fvg_up_d, fvg_dn_d | ln(min(10, distance to the nearest untouched bearish FVG near edge above / bullish below, in ATR)) |
| | fvg_net20 | #bullish − #bearish FVGs formed in the last 20 bars |
| | fvg_last | signed size (ATR) of the most recent FVG formed in the last 20 bars (+bull, −bear), else 0 |
| | sweep | over bars t−2..t: largest penetration (ATR) of an active untaken sell-side level by a low, with C_t back above it (+), or of a buy-side level by a high with C_t back below (−) |
| | nlev_up3, nlev_dn3 | number of untaken levels within 3 ATR above / below |
| STRUCTURE | struct | E2 A2 structure state ∈ {−1, 0, +1} with L = R = 5 pivots |
| | struct_age | ln(1 + bars since the last break) |
| | choch | 1 if the last break was against the prior state (CHoCH), else 0 |
| | swing_pos | (C − last confirmed swing low)/(last swing high − last swing low), clipped to [−0.5, 1.5] |
| | htf_struct | HTF structure bias (HTF pivots L = R = 2, E3 A.3) |
| | day_pos | (C − session low so far)/(session high so far − session low so far) |
| CONTEXT | sess_asia, sess_lon, sess_ny, hr_sin, hr_cos | session dummies; sin/cos of the ET clock hour |

**Target-specific rows.**
- **(a)** adds BASE `hz = logit(clip(2Φ(−d/(σ50·√H)), 0.005, 0.995))` (the heuristic's own input) and the LIQUIDITY
  row features: `log_d` = ln(d/A), `is_pd`, `side` (+1 above / −1 below), `log_age` = ln(1 + bars since usable),
  `ld_opp` = ln(min(10, distance to the nearest untaken level on the other side)), `path_fvg` = untouched opposing FVGs
  whose near edge lies between C and the level, `path_stack` = other untaken levels strictly between C and the level,
  `mom_toward` = side·(C_t − C_{t−12})/A. Directional features are **oriented**: trend, ser20, dist200, htf_ema, momchg,
  stretch, roc10, vwap_dist, fvg_net20, fvg_last, sweep, struct, htf_struct are multiplied by side; pd_pos, swing_pos and
  day_pos become side·(pos − 0.5); ld_up/ld_dn are replaced by log_d / ld_opp, fvg_up_d/fvg_dn_d and nlev_up3/nlev_dn3 by
  toward/away versions; dol becomes side·dol.
- **(b)** uses the raw signed features.
- **(c)** orients by the trade direction r exactly as (a) orients by side; `ld_target` = ln(distance to the nearer level)
  and `ld_opp` replace ld_up/ld_dn; |dol| is added.

### A6. Models

All probabilities are clipped to [0.005, 0.995] for scoring. Features are standardised with training-fold means/SDs.

**Heuristic baselines**
- (a) **HEUR0** = 2Φ(−d/(σ50√H)), the engine's driftless first-passage PoT (`f_pot` with mu = 0). **HEUR1** = Platt
  recalibration of HEUR0 fitted on the training fold: logistic on hz. **HEUR1 is the primary benchmark.**
  **HEUR2** = E3 BASE: logistic on a natural cubic spline of log_d (4 df, knots at training quantiles) + lvr + side
  (a stronger, distance-matched heuristic; secondary benchmark).
- (b) **ZERO** = 0.5; **CLIM** = the training base rate; **TREND** = logistic on sign(E20 − E50) fitted on the training fold.
  ZERO and TREND are both primary benchmarks.
- (c) **TAKE-ALL** (every onset), **NO-TRADE** (0), **HEUR-F** = take the onset only if sign(E20 − E50) = r (trend
  agreement), **RANDOM-F** = random subsets with the same take rate (1,000 draws).

**ML models** (fixed hyperparameters; nothing tuned)
- **LR** (the baseline ML): logistic, L2, C = 1.0, all features of the target (combined set).
- **TREE**: decision tree, max_depth 3, min_samples_leaf = max(100, 1% of training rows).
- **GBM**: sklearn HistGradientBoosting, max_iter 200, learning_rate 0.05, max_leaf_nodes 15, min_samples_leaf 200,
  l2_regularization 1.0, no early stopping.
- **KNN**: k = 200, uniform weights, standardised features; training set = the most recent 40,000 training rows if larger.
- **HMM**: 3-state Gaussian HMM (full covariance, hmmlearn) on per-bar [log return, ln(range/close)] standardised with
  training-period statistics, fitted on all bars before the fold's training end; **forward-filtered** state
  probabilities π_t (no smoothing) used as regime features: (a) logistic on [hz, π1, π2, hz·π1, hz·π2] (per-regime
  recalibration of the heuristic); (b), (c) logistic on [π1, π2].
- **LR15** (the deployment candidate): logistic L2 on ≤ 15 pre-specified features:
  - (a): hz, log_d, is_pd, side, ld_opp, path_stack, path_fvg, lvr, rvr, trend, stretch, struct, rvol_tod, sess_asia, sess_lon (oriented);
  - (b): trend, ser20, momchg, stretch, roc10, lvr, dol, ld_up, ld_dn, struct, swing_pos, vwap_dist, htf_ema, rvol_tod, day_pos;
  - (c): ld_target, ld_opp, absdol, lvr, rvr, trend, ser20, momchg, stretch, struct, vwap_dist, htf_ema, rvol_tod, sess_asia, sess_lon (oriented).
- **LR15-UNI** (secondary): LR15 fitted once on the pooled Dev rows of all 12 datasets (per target and H), evaluated on
  each dataset's Test. Caveat stated now: dataset periods overlap (e.g. BTC Test 2022-25 vs NQL Dev), so cross-asset
  information can leak; this is a universality check, not a clean OOS claim.

### A7. Feature-group ablation (spec 27.3)

Groups: STRUCTURE, LIQUIDITY, TREND, MOMENTUM, VOLATILITY, VOLUME (+ CONTEXT). For LR and GBM:
- **only-X**: group X alone ((a): BASE hz + group X, because the question is value beyond the heuristic);
- **drop-X**: the combined set without group X (also drop-CONTEXT);
- **combined**: all groups.
Run at the primary horizon on every WF fold and on Test.

### A8. Metrics and inference

- Brier, log loss (nats), AUC; calibration slope b and intercept from `logit P(y) = a + b·logit p̂`, plus
  calibration-in-the-large (intercept with slope fixed at 1); ECE over 10 equal-frequency bins.
- Skill vs a benchmark: ΔLL = LL_bench − LL_model (positive = model better), also in % of LL_bench; BSS = 1 − Brier/Brier_bench.
- CIs: paired moving-block bootstrap over session days (per-day sums of loss differences), 1,000 reps, block =
  ceil(H / bars-per-day) + 1 days; two-sided p = 2·min(P(Δ* ≤ 0), P(Δ* ≥ 0)).
- (c): trades, win rate (Wilson), mean gross and net R per trade with day-block bootstrap CIs, profit factor, per-trade
  Sharpe; a non-overlapping version (skip onsets while a trade is open). DSR (Bailey & López de Prado 2014) of the best
  Test variant with N = all (c) variants on the dataset. PBO by CSCV (S = 8 blocks) over the matrix of per-day net R of
  every (c) variant on the concatenated WF validation folds.
- **Permutation importance** (GBM and LR, combined): on each WF validation fold and on Test, permute each single feature
  and each group (3 repeats), Δlog loss. Stability = mean pairwise Spearman correlation of single-feature importances
  across the 4 WF folds, and across datasets; sign stability of LR15 coefficients across the 5 fits (4 WF + final).
- **Shuffled-label benchmark** (spec 28.2): GBM and LR (combined) refitted on the final Dev rows with labels circularly
  shifted by a random offset in [10%, 90%] of the training length (keeps label autocorrelation, breaks the
  feature-label link), 5 offsets, (a) and (b) at the primary H; their Test ΔLL vs the benchmark is the null band.

### A9. Decision rules

- **(a) "M beats the heuristic on dataset D"**: Test ΔLL vs HEUR1 > 0 with bootstrap p < 0.05 after Holm across the 12
  datasets (within model M, primary H). **"M beats the heuristic out of sample"** = that holds on ≥ 7 of 12 datasets
  covering ≥ 4 of 6 instruments. Reported for HEUR2 too.
- **(b)**: the same rule, against ZERO and against TREND separately; "beats" requires both.
- **(c) "M adds value on D"** (filter F ∈ {p̂ > 0.5, p̂ ≥ the training 2/3-quantile of p̂}): Test n ≥ 30 filtered trades,
  mean net R > 0 with 95% CI lower bound > 0, mean net R above TAKE-ALL and above HEUR-F (bootstrap CI of the
  difference vs TAKE-ALL excludes 0), and DSR ≥ 0.95. **"ML adds value for (c)"** = ≥ 7 of 12 datasets covering ≥ 4 instruments.
- **Ablation**: a group "contributes" if Test ΔLL(combined) − ΔLL(drop-X) > 0 with CI excluding 0 on ≥ 7 of 12
  datasets. Otherwise descriptive.
- **DEPLOYMENT** (task rule): only if **LR15** (or the HMM per-regime logistic, which is a ≤ 15-feature logistic per
  regime) passes the rule of its target, AND its coefficients are stable (every coefficient with |standardised coef| ≥
  0.05 in the final fit has the same sign in ≥ 4 of the 5 fits, on ≥ 2/3 of datasets), AND its Test calibration slope
  is within [0.8, 1.25] on ≥ 2/3 of datasets, AND LR15-UNI also beats the benchmark on ≥ 7 of 12 datasets: export the
  frozen LR15-UNI coefficients and feature definitions to `deploy_candidate.json` and document the Pine computation.
  **Otherwise this report states that no ML model is justified.**

### A10. Variants (declared up front)

Per dataset: (a) at 2 H × [3 heuristics + 6 ML models]; (b) at 2 H × [3 baselines + 6 ML]; (c) 6 ML × 2 filters +
TAKE-ALL + HEUR-F (14 trading variants). Ablation at the primary H: 2 learners × (7 only-X + 7 drop-X) per target.
Shuffled labels: 2 learners × 5 offsets × 2 targets. LR15-UNI: 5 fits (3 targets, 2 H for (a), (b)). Everything is
reported; nothing is dropped for its result.

---

## B. Results

(appended after the runs)

## C. Deviations from the pre-registration

Section A is unchanged: its SHA-256 still equals the value stored in `out/prereg.sha256` (`7f16dbe0…fde70ff`,
2026-11-28T06:21:32Z), re-checked on resume. The first attempt was interrupted after writing section A and the code,
before any outcome run. On resume (2026-11-28 ~20:20 UTC) the code was re-read against section A, the prefix
(no-lookahead) test was re-run (`test_causal.py ES_1h 3000`: 0 mismatches over 36 features and the 4 candidate-level
arrays), and the changes below were made. C1-C3 were made **before any outcome had been computed**; C4-C8 are
analysis conventions fixed while writing `e15analyze.py`/`e15report.py`, before the full results existed (the only
outcomes seen at that point were ES_1h's, used to check that the pipeline ran).

- **C1 (addition, pre-outcome): spec 28.2 baselines.** Section A lacked the "simple momentum" and "simple
  mean-reversion" baselines of spec 28.2. Added as descriptive benchmarks, not part of any decision rule:
  (b) **MOM** = logistic on sign(C_t − C_{t−20}) fitted on the training fold (the fitted sign shows momentum, > 0, or
  mean reversion, < 0; it is reported); (c) **MOM-F** = take the onset only if sign(C_t − C_{t−20}) = r, and
  **MR-F** = take the onset only if sign(C_t − E20) = −r (a pullback entry). Buy-and-hold for (b) is CLIM (always the
  training up-share). The previous-high/low target model of 28.2 is HEUR0-HEUR2 on the PDH/PDL rows of (a).
- **C2 (consequence of C1): DSR trials.** The (c) DSR uses N = 16 variants (6 ML × 2 filters + TAKE-ALL + HEUR-F +
  MOM-F + MR-F) instead of 14. That makes the DSR threshold slightly stricter.
- **C3 (bookkeeping): the (c) CLIM benchmark** (training base rate of y) was not stored by the runner. `e15analyze.py`
  rebuilds it from the stored rows using the runner's own `splits()` and asserts that the evaluation rows match.
- **C4 (rule detail): (c) "M adds value on D"** counts a dataset if **either** filter passes. That is the lenient reading.
  Pass counts are also reported per filter.
- **C5 (rule detail): LR15 sign stability when fewer than 5 fits exist.** On the small (c) datasets the early WF folds
  have < 200 training rows and are skipped. The rule becomes "same sign in ≥ ceil(0.8 × fits)" (4 of 5, 3 of 3, 2 of 2).
- **C6 (convention): DSR sample length** T = the number of Test trades of the variant. The trades overlap (onsets can
  be closer than the 12-bar hold), so T overstates the independent count and the DSR is biased upward (lenient). The
  non-overlapping version is reported next to it.
- **C7 (convention): PBO** uses CSCV with S = 8 blocks, the Sharpe of per-day net-R sums, a purge of 1 day, over the
  session days of the concatenated WF validation folds (wf2-wf5 where they exist).
- **C8 (reproducibility fix): bootstrap seeds.** The first draft of `e15analyze.py` seeded the (c) bootstraps with
  Python's per-process salted `hash()`. It was replaced by a fixed fold → seed map before the full analysis ran.
  Permutation-importance draws use one RNG per runner process. They are reproducible for the same queue order
  (`out/log_q1.txt`, `out/log_q2.txt` record it), not across a different order.
- **Known approximation (not a change):** CME 1h prices are Panama-adjusted with the full-sample roll gaps (as in E2).
  Distance, ATR and range features do not change. Log-return features (rvr, atrz, HMM inputs) shift very slightly
  before a roll, because the price level moves by a constant.
