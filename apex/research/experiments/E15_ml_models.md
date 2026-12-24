# E15 · Machine learning vs simple heuristics, out of sample (spec Part X 18-18.2, 27.3, 28)

Role: R7 quantitative modeller (ML). Key: `E15_ml_models`.
Code: `apex/validation/python/experiments/E15_ml_models/` (outputs in `out/`, git-ignored).
Python: `$SP/venv_E15_ml_models` (numpy 2.5.5, pandas 3.1.1, scikit-learn 1.9.1, lightgbm 4.7.0, hmmlearn 0.3.3).

Status: PRE-REGISTRATION written 2026-11-28, before any label, outcome or model result of this experiment was computed.
Only data-structure QC had been run (`e15data.py` → `out/qc_data.json`: bar counts, segments, guard flags, GC interleave
counts). The SHA-256 of section A is stored with a UTC timestamp in `out/prereg.sha256` before the first outcome run.
Results go in section B. Any change from section A is listed in section C ("Deviations") with both versions.

**COMPLETED 2026-11-30.** All 12 datasets ran. Each Test set was scored once. Section A is unchanged (hash re-checked).
Run order: `e15run.py <ds>` → `e15analyze.py` → `e15report.py` → `e15supp.py` → `e15deploy.py`. Descriptive extras:
`e15hmmdesc.py`, `e15lr15diag.py`, `e15kind.py`. Conclusions are in section D.

**Headline (pre-registered verdicts, untouched Test, 12 datasets, 6 instruments, 1h/15m/5m):**
- **(a) Liquidity touch within 20 bars.**
  - Only the 15-feature logistic (LR15) beats the engine's recalibrated driftless PoT (HEUR1): 8/12 datasets,
    median ΔLL +4.85 %.
  - GBM, kNN, the depth-3 tree, the 50-feature logistic and the HMM regime model do not (0-4/12).
  - No model beats HEUR2, a 6-parameter heuristic (distance spline + ln(ATR14/ATR100) + side). HEUR2 itself beats HEUR1
    on 9/12 (median +3.76 %).
  - LR15's margin over HEUR2 is +1.26 % on Test (3/12 significant) and −0.32 % over the walk-forward folds.
- **(b) Direction at 20/60 bars.** 0/12 for every model against ZERO and TREND. Every ML model except the HMM (which
  stays at the base rate, +0.17 %) is worse than a coin flip (median ΔLL −1.4 % to −11.3 %).
- **(c) DOL-onset setup proxy after costs.** 0/12 for every ML filter. TAKE-ALL net R < 0 on 9/12 datasets. No DSR ≥ 0.95.
- **Ablation (27.3).** No feature group contributes on ≥ 7/12 datasets. STRUCTURE, TREND, MOMENTUM and VOLUME contribute
  on 0-1/12. Distance in ATR dominates the permutation importance.
- **Deployment.** **No ML model is justified; `deploy_candidate.json` is not written.**
  - LR15 for (a) fails the pre-registered coefficient sign-stability check: 7/12 datasets, 8 required.
  - Even if it had passed, it would add only about 1 % over a non-ML 6-parameter heuristic. *(R10.7: 6 slopes; with
    the intercept, 7 fitted coefficients plus 5 knots.)*
  - What the engine should use instead is in D3.
- **Red-team verification (R10; passes on 2026-11-30/12-01, 2026-12-03 and 2026-12-04): CONFIRMED WITH
  CORRECTIONS.** Details are in the section "Red-team verification (R10)" at the end; the third pass is R10.7.
  - **Reproduced:**
    - the pre-registration (hash, and git: section A is unchanged since its 2026-11-28 commit);
    - the labels and DOL onsets, by independent brute force: complete sets, nothing missing or extra, now on all 12
      datasets;
    - all 71,631 (c) costs, the splits, purge and embargo, DSR and sign stability;
    - every headline count and median of (a), (b) and (c), with the third pass's own code;
    - the no-deployment decision.
  - **Bit-exact re-runs:**
    - The frozen runner was re-run on RTY_1h, ES_5m and YM_1h.
    - The frozen analysis chain was re-executed: `tables.md` and `supp.md` are byte-identical, and all verdicts match.
  - **No leakage found.**
    - The prefix no-lookahead test passes on all 12 datasets, and also with cuts inside the Test period.
    - The Panama roll-adjustment look-ahead was measured and is negligible.
    - Time-clean pooled refits leave the LR15-UNI result unchanged (7/12).
  - **Correction 1:** the secondary H = 60 "LR15 7/12 vs HEUR1" pass is bootstrap Monte Carlo noise. It is 6/12 at
    20,000 draws, and 6/12 under a HAC t-test.
  - **Correction 2 (second pass, revised by the third pass):** the (a) "LR15 beats HEUR1, 8/12" verdict is a
    **marginal** pass. It is neither robust nor a failure.
    - Under a HAC t-test and under a day-level sign-flip randomisation test, LR15 passes on exactly 7/12 datasets
      (5 instruments). That is the threshold. The A8 bootstrap gives 8/12 at 1,000 draws and 9/12 at 20,000.
    - The A8 percentile day-block bootstrap is close to nominal on the long and 1h sets and liberal on the four
      16-day CME 5m windows. For LR15 vs HEUR1 under day-level sign flips, its size at nominal 5 % is 3-8 % and
      9-13 % respectively (300 null replicates, Monte Carlo SE about 1.3 points). Over the three (a) comparisons it
      is 3-10 % and 9-15 %.
    - The second pass reported "4-6/12, below the 7 required" (size-calibrated 4/12, 2-day sign flip 5/12) and an A8
      size of 7-18 %. Those numbers came from tests whose exchangeable unit is a fixed 2-day block. On a 16-day
      window that leaves 8 units, so no such test can give a two-sided p below 2/2^8 = 0.0078. Under Holm across 12
      datasets, such a p passes only if at least six other datasets have smaller p-values (6 × 0.0078 = 0.047), and
      none did. The 4-5/12 counts are that resolution floor, not evidence against the effect.
    - HEUR2 vs HEUR1: 9/12 under the A8 bootstrap and the HAC test, 8/12 under day-level sign flips (second pass:
      4/12).
    - Both LR15 and HEUR2 are better than HEUR1 by point estimate on 11/12 datasets.
  - **Not affected:** the null results (no model beats HEUR2: 3/12 under every test; (b); (c); ablation). Nor is the
    no-deployment decision affected. Under robust tests the target-rule leg and the LR15-UNI leg both pass at exactly
    7/12. The decision rests on the failed sign-stability leg (7/12 against 8; the third pass shows it does not depend
    on the solver) and on LR15's margin of about 1 % over HEUR2.
  - **Supports D3.1:** a frozen pooled HEUR2 surface matches per-dataset HEUR2 in median: +0.25 % in a full-period
    refit, −0.02 % time-clean.
  - **Scope (third pass):** HEUR0 is the analytic, driftless component of the engine's PoT. The PoT that DOL Engine
    v2 shows by default ("Empirical" blend, drift weight 0.5, horizon 30) was not tested.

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

All numbers below are produced by the frozen code. Each Test set was scored once. Nothing was tuned on WF or Test.
Tables B.1-B.10 are copied verbatim from `out/tables.md` (`e15report.py`). S-tables are from `out/supp.md` (`e15supp.py`,
descriptive). The HMM, LR15 and level-kind tables are from `out/hmm_desc.md`, `out/lr15_diag.md` and `out/kind_split.md`
(descriptive; C13, C15, C17).

### B.0 Run record

- **Runs.** Nine datasets ran on 2026-11-29 (07:30-08:15 UTC). ES_5m, YM_5m and YM_1h were interrupted by the usage
  limit and re-ran unchanged on 2026-11-30 (09:43-10:02 UTC, C12). The analysis chain ran once on all 12 datasets on
  2026-11-30 at 10:04 UTC.
- **Code SHA-256** (unchanged since the runs):
  - `e15data.py` ed8a8f25…; `e15feat.py` 546b0bef…; `e15models.py` aa0c85b5…; `e15run.py` 5c0a07f2…;
  - `e15analyze.py` 8881bfb5…; `e15report.py` d6ef53fe…; `e15supp.py` 00888dbf…; `e15deploy.py` 68d3b300…;
  - `apexstats.py` 07e46e4a…; `E2_signals/e2data.py` c2cf0256….
- **Pre-registration.** The SHA-256 of section A is `7f16dbe0…fde70ff`, equal to `out/prereg.sha256` (2026-11-28T06:21:32Z).
- **No-lookahead checks.** The prefix test gave 0 mismatches on ES_1h, NQ_5m, BTC_1h and CL_1h (C14).
- **GC excluded** on both timeframes (A1 evidence: 128 open gaps > 4 ATR on 1h, 67 of them jump-and-back, on bars with
  a median volume of 4 contracts against 257).
- **Scale.** 12 datasets, 6 instruments (NQ, ES, YM, RTY, CL, BTC) and 3 timeframe families (1h, 15m, 5m).
  - Target (a), H = 20: 472,290 decision rows, 120,145 of them in Test.
  - Target (b), H = 20: 209,221 rows, 53,629 of them in Test.
  - Target (c): 71,631 setup onsets, 18,058 of them Test trades.
- **Variants scored on Test, per dataset (S5).** (a) H=20: 37 predictors (3 heuristics, 6 ML, 28 ablation). (a) H=60: 9.
  (b) H=20: 38. (b) H=60: 10. (c): 34 probability models and 16 trading variants.
  - Over 12 datasets that is 1,536 scored predictors and 192 trading variants.
  - Also scored: 20 shuffled-label refits per dataset and 5 pooled LR15-UNI fits.
  - All of them are reported in `out/analysis.pkl`. The decision rules use only the pre-declared comparisons.

### Answer in one table (Test, primary horizons; details in B.2-B.10)

| Question | Pre-registered verdict | Key numbers |
|---|---|---|
| (a) touch within 20 bars: does ML beat the engine's PoT heuristic (HEUR1)? | **LR15 yes** (8/12 datasets, 5 instruments); LR, TREE, GBM, KNN, HMM **no** (0-4/12). **R10: a marginal pass: 7/12 (5 instruments) under HAC and day-level randomisation tests, exactly the threshold (R10.7)** | median ΔLL vs HEUR1: LR15 +4.85 %, LR +2.40 %, TREE +2.39 %, GBM +1.00 %, KNN +1.20 %, HMM +0.01 % |
| (a) does ML beat the stronger heuristic HEUR2 (distance spline + vol + side, 6 parameters)? | **No model** (best: LR15 3/12) | HEUR2 itself beats HEUR1 on 9/12 (median +3.76 %). LR15 vs HEUR2: median +1.26 % on Test, **−0.32 % over the 47 WF folds** (positive in 45 % of folds). |
| (a) H = 60 (secondary) | LR15 7/12 vs HEUR1 (4 instruments); vs HEUR2 1/12. **R10 correction: 6/12 (fails) with 20,000 bootstrap draws; the 7th pass (NQL_1h, Holm p 0.042) is Monte Carlo noise (R10-1)** | median ΔLL vs HEUR1: LR15 +4.28 %, HEUR2 +3.07 % |
| (b) direction at H = 20 / 60: beats ZERO **and** TREND? | **No model, 0/12** at both horizons | ML is often much **worse** than a coin flip: median ΔLL vs ZERO at H = 20 is GBM −11.3 %, LR −6.2 %, LR15 −2.9 %. Calibration slopes are about 0. |
| (c) DOL-onset setup proxy, net of costs: does an ML filter add value? | **No model, 0/12** (every model, both filters) | TAKE-ALL net R/trade < 0 on 9/12 datasets. Of 144 ML-filter variants, 0 have DSR ≥ 0.95. |
| Feature-group ablation (27.3) | **No group contributes** on ≥ 7/12 datasets for any target | (a): LIQUIDITY 4/12 and VOLATILITY 2-4/12; STRUCTURE, TREND, MOMENTUM and VOLUME 0-1/12 |
| Deployment (A9) | **No ML model is justified.** No `deploy_candidate.json` is written. | (a) LR15 passes the performance, calibration and UNI parts but **fails coefficient sign stability**: 7/12 datasets against the required 8/12 |

### B.1 Rows per dataset (decision rows; Test = untouched final 25 %)

| Dataset | (a) H20 rows | (a) Test rows / days | (b) H20 rows | (b) Test rows / days | (c) onsets | (c) Test trades / days |
|---|---|---|---|---|---|---|
| NQL_1h | 45257 | 11409 / 190 | 16854 | 4332 / 191 | 2321 | 583 / 184 |
| ES_1h | 14929 | 4196 / 67 | 5464 | 1504 / 68 | 781 | 215 / 67 |
| YM_1h | 14586 | 4171 / 68 | 5324 | 1506 / 68 | 744 | 202 / 65 |
| RTY_1h | 14763 | 4221 / 68 | 5361 | 1504 / 68 | 714 | 208 / 64 |
| CL_1h | 10542 | 2713 / 49 | 3698 | 984 / 49 | 534 | 159 / 46 |
| BTC_1h | 115411 | 28833 / 823 | 39196 | 9853 / 823 | 12517 | 3152 / 818 |
| NQL_15m | 74042 | 18381 / 192 | 34581 | 8704 / 192 | 10571 | 2664 / 192 |
| NQL_5m | 65866 | 16389 / 193 | 34734 | 8714 / 193 | 33355 | 8302 / 193 |
| NQ_5m | 29578 | 7332 / 16 | 16121 | 4151 / 16 | 2547 | 657 / 16 |
| ES_5m | 29655 | 7467 / 16 | 15980 | 4114 / 16 | 2544 | 635 / 17 |
| YM_5m | 28677 | 7482 / 16 | 16004 | 4138 / 16 | 2526 | 645 / 17 |
| RTY_5m | 28984 | 7551 / 16 | 15904 | 4125 / 16 | 2477 | 636 / 16 |

### B.2a Target (a) liquidity touch, H = 20 (primary): Test ΔLL vs HEUR1 in % (positive = model better), Holm-adjusted p across datasets

| Dataset | HEUR1 LL | HEUR1 AUC | HEUR0 | HEUR2 | LR | TREE | GBM | KNN | HMM | LR15 |
|---|---|---|---|---|---|---|---|---|---|---|
| NQL_1h | 0.6034 | 0.734 | -1.20 (p 0.018) | **+4.65** (p 0.000) | **+4.87** (p 0.000) | +2.39 (p 0.434) | +3.84 (p 0.464) | +0.94 (p 1.000) | +0.15 (p 1.000) | **+4.77** (p 0.000) |
| ES_1h | 0.6325 | 0.709 | -2.53 (p 0.154) | +1.28 (p 0.988) | -0.74 (p 1.000) | -1.65 (p 1.000) | -7.87 (p 0.464) | +3.01 (p 1.000) | +0.30 (p 1.000) | +4.12 (p 0.072) |
| YM_1h | 0.6064 | 0.726 | -1.02 (p 0.930) | **+5.05** (p 0.012) | +0.86 (p 1.000) | +1.62 (p 1.000) | -2.68 (p 1.000) | +2.03 (p 1.000) | +0.45 (p 1.000) | **+6.37** (p 0.012) |
| RTY_1h | 0.6100 | 0.731 | -1.06 (p 0.930) | **+4.09** (p 0.012) | -2.70 (p 1.000) | -0.78 (p 1.000) | -8.45 (p 0.464) | -0.44 (p 1.000) | -0.71 (p 1.000) | +3.58 (p 0.084) |
| CL_1h | 0.6151 | 0.718 | -0.91 (p 0.930) | -1.48 (p 0.988) | -7.39 (p 0.882) | -0.66 (p 1.000) | -16.12 (p 0.090) | -3.84 (p 1.000) | -0.01 (p 1.000) | -2.19 (p 0.546) |
| BTC_1h | 0.5895 | 0.733 | -1.92 (p 0.000) | **+3.84** (p 0.000) | **+3.30** (p 0.000) | **+2.04** (p 0.000) | **+3.07** (p 0.000) | +1.46 (p 0.120) | +0.20 (p 0.432) | **+3.87** (p 0.000) |
| NQL_15m | 0.6174 | 0.701 | -5.59 (p 0.000) | **+7.95** (p 0.000) | **+13.19** (p 0.000) | **+9.41** (p 0.000) | **+13.26** (p 0.000) | **+10.64** (p 0.000) | +0.02 (p 1.000) | **+10.99** (p 0.000) |
| NQL_5m | 0.5851 | 0.739 | -1.67 (p 0.000) | **+4.54** (p 0.000) | **+6.88** (p 0.000) | **+4.78** (p 0.000) | **+8.91** (p 0.000) | **+3.72** (p 0.000) | -0.07 (p 1.000) | **+5.65** (p 0.000) |
| NQ_5m | 0.5887 | 0.743 | -1.60 (p 0.390) | +3.49 (p 0.078) | -2.50 (p 1.000) | +2.38 (p 0.936) | -2.58 (p 1.000) | +0.83 (p 1.000) | -0.05 (p 1.000) | **+4.59** (p 0.040) |
| ES_5m | 0.5940 | 0.736 | -2.24 (p 0.018) | **+3.47** (p 0.000) | +1.50 (p 1.000) | +4.13 (p 0.054) | +0.02 (p 1.000) | +0.92 (p 1.000) | -0.07 (p 1.000) | **+4.97** (p 0.000) |
| YM_5m | 0.6094 | 0.723 | -3.24 (p 0.204) | **+3.50** (p 0.024) | +5.30 (p 1.000) | +3.85 (p 0.224) | +3.73 (p 1.000) | +1.73 (p 1.000) | -0.03 (p 1.000) | +4.94 (p 0.084) |
| RTY_5m | 0.5907 | 0.742 | -1.44 (p 0.616) | **+3.69** (p 0.000) | +4.82 (p 0.800) | +2.43 (p 0.936) | +1.98 (p 1.000) | +0.43 (p 1.000) | +0.02 (p 1.000) | **+5.00** (p 0.000) |

Pass counts vs HEUR1 (ΔLL > 0 and Holm p < 0.05; needs ≥ 7 of 12 datasets and ≥ 4 instruments): HEUR0 0/12 (median -1.64 %); HEUR2 9/12 (median +3.76 %); LR 4/12 (median +2.40 %); TREE 3/12 (median +2.39 %); GBM 3/12 (median +1.00 %); KNN 2/12 (median +1.20 %); HMM 0/12 (median +0.01 %); LR15 8/12 (median +4.85 %)

Pass counts vs HEUR2 (distance spline + vol + side): LR 2/12 (median -1.30 %); TREE 0/12 (median -1.22 %); GBM 2/12 (median -2.67 %); KNN 1/12 (median -2.55 %); HMM 0/12 (median -3.80 %); LR15 3/12 (median +1.26 %); HEUR1 0/12 (median -3.91 %)

### B.2b Target (a) liquidity touch, H = 60 (secondary): Test ΔLL vs HEUR1 in % (positive = model better), Holm-adjusted p across datasets

| Dataset | HEUR1 LL | HEUR1 AUC | HEUR0 | HEUR2 | LR | TREE | GBM | KNN | HMM | LR15 |
|---|---|---|---|---|---|---|---|---|---|---|
| NQL_1h | 0.6067 | 0.677 | -0.90 (p 0.120) | +3.68 (p 0.126) | +3.09 (p 0.516) | +2.42 (p 0.540) | +3.54 (p 0.440) | +0.53 (p 1.000) | -0.43 (p 1.000) | **+3.90** (p 0.042) |
| ES_1h | 0.5558 | 0.726 | -1.80 (p 1.000) | -8.47 (p 0.150) | -16.72 (p 0.080) | -6.49 (p 0.128) | -20.36 (p 0.000) | -9.09 (p 0.000) | +0.07 (p 1.000) | -6.93 (p 0.304) |
| YM_1h | 0.6161 | 0.655 | -0.79 (p 1.000) | +0.80 (p 1.000) | -17.93 (p 0.530) | -4.62 (p 0.540) | -15.47 (p 0.440) | -2.73 (p 1.000) | +0.16 (p 1.000) | +2.62 (p 1.000) |
| RTY_1h | 0.6204 | 0.658 | -0.93 (p 0.720) | -0.85 (p 1.000) | -5.33 (p 0.872) | -4.39 (p 0.182) | -14.53 (p 0.060) | -1.60 (p 1.000) | -0.22 (p 1.000) | -0.75 (p 1.000) |
| CL_1h | 0.5900 | 0.715 | +1.17 (p 1.000) | -1.86 (p 1.000) | -8.32 (p 0.978) | -5.67 (p 0.540) | -20.05 (p 0.440) | -4.59 (p 0.864) | +0.50 (p 1.000) | -2.08 (p 1.000) |
| BTC_1h | 0.6106 | 0.708 | -0.29 (p 1.000) | **+4.25** (p 0.000) | **+3.47** (p 0.000) | **+1.66** (p 0.022) | **+2.32** (p 0.032) | +1.21 (p 0.594) | +0.27 (p 0.154) | **+3.74** (p 0.000) |
| NQL_15m | 0.5880 | 0.725 | -0.52 (p 1.000) | **+7.03** (p 0.000) | **+8.02** (p 0.000) | **+3.40** (p 0.022) | **+8.28** (p 0.000) | **+4.94** (p 0.000) | +0.48 (p 1.000) | **+7.33** (p 0.000) |
| NQL_5m | 0.6177 | 0.693 | -0.80 (p 0.044) | **+3.32** (p 0.000) | **+7.19** (p 0.000) | **+4.12** (p 0.000) | **+7.64** (p 0.000) | **+4.99** (p 0.000) | +0.40 (p 0.072) | **+5.39** (p 0.000) |
| NQ_5m | 0.6042 | 0.709 | -0.52 (p 1.000) | **+3.96** (p 0.000) | -9.42 (p 0.182) | +1.31 (p 0.816) | -9.90 (p 0.056) | -1.17 (p 1.000) | +0.43 (p 1.000) | **+5.16** (p 0.000) |
| ES_5m | 0.6198 | 0.683 | -1.44 (p 0.000) | +2.95 (p 0.144) | -3.40 (p 0.978) | +3.52 (p 0.540) | -6.61 (p 0.000) | +0.59 (p 1.000) | +0.15 (p 1.000) | **+4.66** (p 0.048) |
| YM_5m | 0.6120 | 0.684 | -1.44 (p 1.000) | +2.72 (p 0.744) | +4.63 (p 0.978) | +3.58 (p 0.816) | +2.64 (p 0.784) | +5.38 (p 0.594) | +0.69 (p 1.000) | +6.15 (p 0.290) |
| RTY_5m | 0.6112 | 0.697 | -0.86 (p 1.000) | **+3.20** (p 0.048) | **+8.42** (p 0.000) | +4.64 (p 0.054) | +3.67 (p 0.528) | +2.74 (p 0.672) | +0.15 (p 1.000) | **+5.46** (p 0.016) |

Pass counts vs HEUR1 (ΔLL > 0 and Holm p < 0.05; needs ≥ 7 of 12 datasets and ≥ 4 instruments): HEUR0 0/12 (median -0.83 %); HEUR2 5/12 (median +3.07 %); LR 4/12 (median -0.15 %); TREE 3/12 (median +2.04 %); GBM 3/12 (median -2.15 %); KNN 2/12 (median +0.56 %); HMM 0/12 (median +0.22 %); LR15 7/12 (median +4.28 %)

Pass counts vs HEUR2 (distance spline + vol + side): LR 1/12 (median -2.63 %); TREE 0/12 (median -2.01 %); GBM 1/12 (median -5.93 %); KNN 1/12 (median -2.34 %); HMM 0/12 (median -2.95 %); LR15 1/12 (median +1.34 %); HEUR1 0/12 (median -3.17 %)

### B.2c Target (a) H = 20, Test calibration (slope / calibration-in-the-large / ECE, 10 equal-frequency bins)

| Dataset | HEUR0 | HEUR1 | HEUR2 | LR | TREE | GBM | KNN | HMM | LR15 |
|---|---|---|---|---|---|---|---|---|---|
| NQL_1h | 0.72 / +0.16 / 0.050 | 0.81 / +0.10 / 0.042 | 0.90 / +0.01 / 0.024 | 0.90 / +0.05 / 0.017 | 0.89 / +0.05 / 0.035 | 0.83 / +0.04 / 0.030 | 1.01 / -0.01 / 0.022 | 0.80 / +0.14 / 0.043 | 0.91 / +0.04 / 0.017 |
| ES_1h | 0.62 / +0.22 / 0.058 | 0.74 / +0.09 / 0.037 | 0.72 / +0.12 / 0.045 | 0.64 / +0.14 / 0.072 | 0.61 / +0.09 / 0.065 | 0.48 / +0.13 / 0.108 | 1.05 / +0.02 / 0.027 | 0.76 / +0.13 / 0.042 | 0.80 / +0.13 / 0.036 |
| YM_1h | 0.73 / +0.10 / 0.049 | 0.82 / -0.04 / 0.043 | 0.89 / -0.00 / 0.022 | 0.70 / -0.09 / 0.055 | 0.78 / -0.10 / 0.049 | 0.59 / -0.08 / 0.083 | 1.02 / -0.09 / 0.036 | 0.80 / +0.05 / 0.047 | 0.89 / -0.02 / 0.026 |
| RTY_1h | 0.72 / +0.14 / 0.041 | 0.89 / +0.19 / 0.043 | 0.96 / +0.24 / 0.050 | 0.68 / +0.19 / 0.068 | 0.74 / +0.14 / 0.043 | 0.51 / +0.18 / 0.105 | 0.98 / +0.08 / 0.054 | 0.83 / +0.24 / 0.048 | 0.91 / +0.18 / 0.042 |
| CL_1h | 0.71 / +0.07 / 0.055 | 0.88 / +0.17 / 0.043 | 0.72 / +0.09 / 0.047 | 0.54 / +0.04 / 0.078 | 0.75 / +0.08 / 0.060 | 0.41 / +0.24 / 0.124 | 0.84 / +0.06 / 0.058 | 0.84 / +0.26 / 0.061 | 0.67 / +0.07 / 0.054 |
| BTC_1h | 0.72 / -0.20 / 0.061 | 0.90 / +0.04 / 0.022 | 0.93 / +0.21 / 0.039 | 0.90 / +0.19 / 0.040 | 0.94 / +0.24 / 0.045 | 0.87 / +0.23 / 0.041 | 1.23 / -0.02 / 0.030 | 0.94 / +0.01 / 0.024 | 0.93 / +0.19 / 0.039 |
| NQL_15m | 0.51 / -0.07 / 0.091 | 1.27 / +0.09 / 0.044 | 1.06 / +0.13 / 0.026 | 0.84 / +0.15 / 0.036 | 0.85 / +0.12 / 0.035 | 0.83 / +0.14 / 0.030 | 1.06 / +0.08 / 0.017 | 1.18 / +0.06 / 0.046 | 0.88 / +0.17 / 0.041 |
| NQL_5m | 0.70 / -0.07 / 0.052 | 1.14 / +0.05 / 0.030 | 1.08 / +0.05 / 0.015 | 0.95 / +0.06 / 0.016 | 1.00 / +0.04 / 0.019 | 0.98 / +0.06 / 0.012 | 1.45 / +0.01 / 0.048 | 1.13 / +0.04 / 0.028 | 1.03 / +0.08 / 0.029 |
| NQ_5m | 0.71 / +0.01 / 0.051 | 0.96 / +0.09 / 0.040 | 0.94 / +0.04 / 0.013 | 0.67 / -0.05 / 0.064 | 0.87 / +0.04 / 0.047 | 0.65 / -0.04 / 0.071 | 1.18 / -0.02 / 0.036 | 0.95 / +0.08 / 0.040 | 0.94 / +0.03 / 0.012 |
| ES_5m | 0.67 / +0.00 / 0.050 | 1.00 / +0.07 / 0.029 | 1.00 / -0.00 / 0.017 | 0.80 / -0.04 / 0.029 | 0.99 / +0.01 / 0.020 | 0.72 / -0.01 / 0.047 | 1.30 / -0.01 / 0.038 | 1.00 / +0.07 / 0.026 | 1.04 / +0.00 / 0.017 |
| YM_5m | 0.61 / +0.01 / 0.062 | 1.04 / +0.11 / 0.029 | 0.99 / +0.07 / 0.019 | 0.85 / +0.08 / 0.028 | 0.95 / +0.08 / 0.028 | 0.78 / +0.09 / 0.030 | 1.23 / +0.04 / 0.044 | 1.03 / +0.11 / 0.025 | 0.98 / +0.09 / 0.023 |
| RTY_5m | 0.70 / +0.00 / 0.050 | 1.14 / +0.09 / 0.039 | 1.13 / +0.02 / 0.035 | 0.92 / -0.02 / 0.013 | 0.96 / +0.02 / 0.042 | 0.75 / -0.04 / 0.041 | 1.39 / -0.09 / 0.059 | 1.14 / +0.09 / 0.039 | 1.16 / +0.02 / 0.023 |

### B.3a Target (b) direction at H = 20: Test ΔLL in % vs ZERO / vs TREND (Holm p)

| Dataset | up share | CLIM | TREND | MOM | LR | TREE | GBM | KNN | HMM | LR15 |
|---|---|---|---|---|---|---|---|---|---|---|
| NQL_1h | 0.565 | +1.17 (p 1.00) / +0.07 (p 1.00) | +1.10 (p 1.00) | +1.18 (p 1.00) / +0.09 (p 1.00) | -0.19 (p 1.00) / -1.30 (p 0.36) | -2.77 (p 0.76) / -3.91 (p 0.06) | -7.15 (p 0.00) / -8.34 (p 0.00) | +0.07 (p 1.00) / -1.05 (p 0.44) | +1.19 (p 1.00) / +0.09 (p 1.00) | +0.89 (p 0.80) / -0.21 (p 1.00) |
| ES_1h | 0.475 | -3.05 (p 1.00) / -0.01 (p 1.00) | -3.04 (p 1.00) | -3.11 (p 1.00) / -0.06 (p 1.00) | -16.63 (p 0.05) / -13.18 (p 0.00) | -14.95 (p 0.18) / -11.56 (p 0.14) | -29.88 (p 0.00) / -26.05 (p 0.00) | -3.75 (p 1.00) / -0.68 (p 1.00) | -3.81 (p 0.94) / -0.75 (p 1.00) | -9.74 (p 0.10) / -6.50 (p 0.07) |
| YM_1h | 0.478 | -0.78 (p 1.00) / -1.09 (p 0.73) | +0.31 (p 1.00) | -0.44 (p 1.00) / -0.75 (p 1.00) | -14.83 (p 0.05) / -15.19 (p 0.00) | -17.54 (p 0.27) / -17.91 (p 0.14) | -16.78 (p 0.16) / -17.15 (p 0.05) | -1.43 (p 1.00) / -1.75 (p 0.66) | -0.88 (p 1.00) / -1.20 (p 0.59) | -6.92 (p 0.16) / -7.26 (p 0.03) |
| RTY_1h | 0.507 | -0.09 (p 1.00) / -0.96 (p 1.00) | +0.86 (p 1.00) | +0.65 (p 1.00) / -0.21 (p 1.00) | -1.92 (p 1.00) / -2.81 (p 1.00) | -4.97 (p 0.76) / -5.88 (p 0.24) | -10.68 (p 0.16) / -11.64 (p 0.06) | +0.52 (p 1.00) / -0.34 (p 1.00) | -1.38 (p 1.00) / -2.25 (p 0.48) | -0.98 (p 1.00) / -1.85 (p 1.00) |
| CL_1h | 0.575 | +0.90 (p 1.00) / -0.80 (p 1.00) | +1.69 (p 0.70) | +0.65 (p 1.00) / -1.05 (p 1.00) | -10.27 (p 0.20) / -12.16 (p 0.07) | -7.23 (p 0.76) / -9.07 (p 0.24) | -9.28 (p 0.16) / -11.16 (p 0.06) | -1.37 (p 1.00) / -3.10 (p 0.08) | +1.72 (p 1.00) / +0.04 (p 1.00) | -4.08 (p 0.17) / -5.87 (p 0.00) |
| BTC_1h | 0.520 | +0.05 (p 1.00) / -0.06 (p 0.82) | +0.11 (p 1.00) | +0.33 (p 1.00) / +0.22 (p 0.29) | -0.45 (p 0.83) / -0.56 (p 0.32) | -0.55 (p 0.76) / -0.66 (p 0.14) | -1.03 (p 0.16) / -1.14 (p 0.02) | -0.12 (p 1.00) / -0.23 (p 1.00) | +0.06 (p 1.00) / -0.04 (p 1.00) | -0.01 (p 1.00) / -0.12 (p 1.00) |
| NQL_15m | 0.546 | +0.60 (p 0.57) / +0.00 (p 1.00) | +0.59 (p 0.57) | +0.60 (p 0.57) / +0.00 (p 1.00) | +0.64 (p 0.29) / +0.04 (p 1.00) | -0.03 (p 1.00) / -0.63 (p 0.24) | -1.00 (p 0.16) / -1.60 (p 0.00) | -0.21 (p 1.00) / -0.81 (p 0.08) | +0.61 (p 0.84) / +0.01 (p 1.00) | +0.86 (p 0.08) / +0.27 (p 0.38) |
| NQL_5m | 0.544 | +0.51 (p 0.00) / +0.02 (p 1.00) | +0.49 (p 0.00) | +0.47 (p 0.00) / -0.02 (p 1.00) | +0.47 (p 0.10) / -0.02 (p 1.00) | +0.17 (p 1.00) / -0.32 (p 0.24) | -0.09 (p 0.69) / -0.58 (p 0.06) | -0.17 (p 1.00) / -0.66 (p 0.00) | +0.51 (p 0.00) / +0.02 (p 1.00) | +0.49 (p 0.02) / -0.00 (p 1.00) |
| NQ_5m | 0.550 | +0.31 (p 1.00) / -0.19 (p 0.50) | +0.50 (p 1.00) | +0.24 (p 1.00) / -0.26 (p 1.00) | -12.92 (p 0.00) / -13.48 (p 0.00) | -3.62 (p 0.20) / -4.13 (p 0.02) | -14.33 (p 0.00) / -14.90 (p 0.00) | -1.88 (p 0.12) / -2.39 (p 0.05) | +0.40 (p 1.00) / -0.09 (p 1.00) | -4.21 (p 0.00) / -4.73 (p 0.00) |
| ES_5m | 0.538 | +0.25 (p 1.00) / +0.20 (p 1.00) | +0.04 (p 1.00) | +0.27 (p 1.00) / +0.23 (p 1.00) | -10.99 (p 0.00) / -11.04 (p 0.00) | -2.73 (p 0.76) / -2.78 (p 0.24) | -13.66 (p 0.00) / -13.71 (p 0.00) | -1.77 (p 0.41) / -1.82 (p 0.13) | +0.23 (p 1.00) / +0.18 (p 1.00) | -3.73 (p 0.00) / -3.78 (p 0.00) |
| YM_5m | 0.511 | +0.01 (p 1.00) / -0.01 (p 1.00) | +0.02 (p 1.00) | -0.03 (p 1.00) / -0.05 (p 1.00) | -4.48 (p 0.04) / -4.49 (p 0.03) | -5.14 (p 0.02) / -5.16 (p 0.02) | -11.99 (p 0.00) / -12.01 (p 0.00) | -3.26 (p 0.02) / -3.28 (p 0.04) | -0.10 (p 1.00) / -0.11 (p 1.00) | -2.04 (p 0.10) / -2.06 (p 0.17) |
| RTY_5m | 0.526 | +0.13 (p 1.00) / -0.03 (p 1.00) | +0.15 (p 1.00) | -0.02 (p 1.00) / -0.17 (p 1.00) | -7.98 (p 0.00) / -8.15 (p 0.00) | -5.51 (p 0.07) / -5.67 (p 0.07) | -12.50 (p 0.00) / -12.67 (p 0.00) | -2.21 (p 0.04) / -2.37 (p 0.00) | +0.10 (p 1.00) / -0.05 (p 1.00) | -4.29 (p 0.04) / -4.45 (p 0.00) |

Pass counts (vs ZERO, vs TREND, both): LR 0/0/0 of 12; TREE 0/0/0 of 12; GBM 0/0/0 of 12; KNN 0/0/0 of 12; HMM 1/0/0 of 12; LR15 1/0/0 of 12; MOM 1/0/0 of 12; CLIM 1/0/0 of 12; TREND 1/None/1 of 12

MOM baseline: fitted logistic coefficient on sign(C_t − C_{t−20}) in the final Dev fit (positive = momentum, negative = mean reversion): NQL_1h -0.007, ES_1h 0.024, YM_1h -0.044, RTY_1h -0.133, CL_1h 0.034, BTC_1h -0.075, NQL_15m 0.000, NQL_5m -0.019, NQ_5m 0.056, ES_5m 0.015, YM_5m -0.031, RTY_5m 0.046

### B.3b Target (b) direction at H = 60: Test ΔLL in % vs ZERO / vs TREND (Holm p)

| Dataset | up share | CLIM | TREND | MOM | LR | TREE | GBM | KNN | HMM | LR15 |
|---|---|---|---|---|---|---|---|---|---|---|
| NQL_1h | 0.634 | +2.74 (p 0.14) / -0.00 (p 1.00) | +2.74 (p 0.12) | +2.71 (p 0.13) / -0.03 (p 1.00) | +0.85 (p 1.00) / -1.95 (p 1.00) | -0.76 (p 1.00) / -3.61 (p 0.34) | -6.15 (p 0.20) / -9.14 (p 0.00) | +0.08 (p 1.00) / -2.74 (p 0.02) | +2.67 (p 0.22) / -0.07 (p 1.00) | +1.38 (p 1.00) / -1.40 (p 0.85) |
| ES_1h | 0.510 | -6.29 (p 1.00) / -0.07 (p 1.00) | -6.21 (p 1.00) | -6.24 (p 1.00) / -0.03 (p 1.00) | -25.92 (p 0.20) / -18.56 (p 0.02) | -20.26 (p 0.74) / -13.23 (p 0.34) | -42.48 (p 0.11) / -34.14 (p 0.04) | -7.06 (p 1.00) / -0.80 (p 1.00) | -6.19 (p 1.00) / +0.02 (p 1.00) | -10.75 (p 1.00) / -4.27 (p 0.38) |
| YM_1h | 0.457 | -3.84 (p 1.00) / -1.25 (p 1.00) | -2.55 (p 1.00) | -3.14 (p 1.00) / -0.58 (p 1.00) | -33.45 (p 0.12) / -30.13 (p 0.05) | -57.63 (p 0.00) / -53.71 (p 0.00) | -46.28 (p 0.09) / -42.63 (p 0.04) | -9.61 (p 0.66) / -6.89 (p 0.16) | -3.67 (p 1.00) / -1.09 (p 1.00) | -17.94 (p 0.24) / -15.00 (p 0.02) |
| RTY_1h | 0.505 | -0.53 (p 1.00) / -4.23 (p 0.13) | +3.55 (p 0.92) | +2.57 (p 1.00) / -1.01 (p 1.00) | -1.64 (p 1.00) / -5.39 (p 1.00) | -4.04 (p 1.00) / -7.88 (p 0.34) | -9.41 (p 0.88) / -13.44 (p 0.18) | +1.15 (p 1.00) / -2.49 (p 1.00) | -0.04 (p 1.00) / -3.73 (p 0.36) | +0.81 (p 1.00) / -2.84 (p 1.00) |
| CL_1h | 0.592 | -1.78 (p 1.00) / -5.83 (p 0.77) | +3.83 (p 1.00) | -1.76 (p 1.00) / -5.80 (p 0.86) | -27.17 (p 0.43) / -32.22 (p 0.32) | +3.04 (p 1.00) / -0.82 (p 0.96) | -5.28 (p 1.00) / -9.47 (p 0.38) | +0.70 (p 1.00) / -3.25 (p 1.00) | -0.08 (p 1.00) / -4.06 (p 1.00) | -2.93 (p 1.00) / -7.02 (p 1.00) |
| BTC_1h | 0.542 | +0.49 (p 1.00) / +0.01 (p 1.00) | +0.49 (p 1.00) | +0.50 (p 1.00) / +0.01 (p 1.00) | +0.11 (p 1.00) / -0.38 (p 1.00) | -0.28 (p 1.00) / -0.77 (p 0.35) | -2.08 (p 0.35) / -2.58 (p 0.03) | +0.09 (p 1.00) / -0.40 (p 1.00) | +0.60 (p 1.00) / +0.11 (p 1.00) | +0.35 (p 1.00) / -0.14 (p 1.00) |
| NQL_15m | 0.558 | +0.96 (p 1.00) / +0.00 (p 1.00) | +0.96 (p 0.92) | +0.93 (p 1.00) / -0.03 (p 1.00) | -0.22 (p 1.00) / -1.18 (p 0.18) | -0.23 (p 1.00) / -1.20 (p 0.34) | -2.06 (p 0.22) / -3.05 (p 0.00) | +0.01 (p 1.00) / -0.96 (p 0.09) | +0.96 (p 1.00) / +0.00 (p 1.00) | +0.84 (p 1.00) / -0.12 (p 1.00) |
| NQL_5m | 0.551 | +0.69 (p 0.15) / +0.00 (p 1.00) | +0.69 (p 0.14) | +0.71 (p 0.12) / +0.02 (p 1.00) | +0.69 (p 0.30) / +0.01 (p 1.00) | +0.10 (p 1.00) / -0.59 (p 0.27) | -0.09 (p 1.00) / -0.78 (p 0.18) | +0.01 (p 1.00) / -0.68 (p 0.04) | +0.67 (p 0.29) / -0.01 (p 1.00) | +0.76 (p 0.02) / +0.07 (p 1.00) |
| NQ_5m | 0.568 | +0.03 (p 1.00) / +1.99 (p 0.00) | -2.00 (p 0.00) | -0.03 (p 1.00) / +1.93 (p 0.00) | -18.44 (p 0.00) / -16.12 (p 0.00) | -11.94 (p 0.00) / -9.75 (p 0.06) | -18.07 (p 0.00) / -15.76 (p 0.00) | -7.88 (p 0.00) / -5.76 (p 0.06) | +0.08 (p 1.00) / +2.04 (p 0.12) | -6.23 (p 0.00) / -4.15 (p 0.00) |
| ES_5m | 0.571 | -0.01 (p 1.00) / +1.86 (p 0.08) | -1.90 (p 0.09) | -0.07 (p 0.62) / +1.80 (p 0.08) | -17.48 (p 0.00) / -15.29 (p 0.00) | -15.47 (p 0.00) / -13.31 (p 0.00) | -26.03 (p 0.00) / -23.68 (p 0.00) | -7.65 (p 0.00) / -5.64 (p 0.17) | -0.09 (p 1.00) / +1.78 (p 0.35) | -6.84 (p 0.00) / -4.84 (p 0.02) |
| YM_5m | 0.529 | -0.41 (p 1.00) / +1.20 (p 0.00) | -1.63 (p 0.29) | -0.40 (p 1.00) / +1.21 (p 0.00) | -5.73 (p 0.48) / -4.03 (p 0.95) | -7.71 (p 0.14) / -5.98 (p 0.34) | -15.31 (p 0.04) / -13.46 (p 0.02) | -5.58 (p 0.12) / -3.89 (p 0.17) | -1.47 (p 1.00) / +0.16 (p 1.00) | -3.49 (p 0.38) / -1.83 (p 1.00) |
| RTY_5m | 0.545 | -0.07 (p 1.00) / +0.54 (p 0.48) | -0.61 (p 0.43) | -0.07 (p 1.00) / +0.53 (p 0.54) | -4.06 (p 0.59) / -3.43 (p 0.95) | -8.26 (p 0.19) / -7.61 (p 0.32) | -14.10 (p 0.20) / -13.41 (p 0.18) | -5.89 (p 0.13) / -5.25 (p 0.17) | -0.11 (p 1.00) / +0.49 (p 1.00) | -6.20 (p 0.00) / -5.56 (p 0.00) |

Pass counts (vs ZERO, vs TREND, both): LR 0/0/0 of 12; TREE 0/0/0 of 12; GBM 0/0/0 of 12; KNN 0/0/0 of 12; HMM 0/0/0 of 12; LR15 1/0/0 of 12; MOM 0/2/0 of 12; CLIM 0/2/0 of 12; TREND 0/None/0 of 12

MOM baseline: fitted logistic coefficient on sign(C_t − C_{t−20}) in the final Dev fit (positive = momentum, negative = mean reversion): NQL_1h 0.035, ES_1h -0.007, YM_1h -0.052, RTY_1h -0.163, CL_1h -0.005, BTC_1h -0.012, NQL_15m 0.017, NQL_5m 0.020, NQ_5m -0.015, ES_5m -0.011, YM_5m 0.007, RTY_5m -0.008

### B.4 Target (c) setup proxy (DOL onset, 12-bar hold), Test, net R per trade in ATR

| Dataset | TAKE-ALL n / gross / net [95 % CI] | HEUR-F n / net | MOM-F n / net | MR-F n / net | best ML filter (by Test net) n / net [CI] / DSR | PBO (WF) |
|---|---|---|---|---|---|---|
| NQL_1h | 583 / -0.265 / -0.278 [-0.577, -0.017] | 310 / -0.353 | 390 / -0.534 | 137 / -0.013 | HMM>=q: 224 / +0.068 [-0.305, 0.414] / 0.17 | 0.66 (444 days) |
| ES_1h | 215 / -0.020 / -0.054 [-0.460, 0.289] | 116 / -0.238 | 146 / -0.076 | 47 / +0.275 | LR>=q: 103 / +0.508 [-0.005, 0.956] / 0.73 | 0.26 (82 days) |
| YM_1h | 202 / -0.250 / -0.274 [-0.739, 0.148] | 110 / -0.561 | 149 / -0.431 | 32 / -0.349 | LR15>=q: 64 / +0.113 [-0.820, 0.853] / 0.25 | 0.00 (79 days) |
| RTY_1h | 208 / -0.026 / -0.056 [-0.347, 0.223] | 108 / -0.624 | 146 / -0.255 | 44 / +0.185 | LR15>=q: 60 / +0.639 [-0.148, 1.447] / 0.52 | 0.56 (78 days) |
| CL_1h | 159 / +0.333 / +0.297 [-0.099, 0.759] | 72 / +0.021 | 100 / +0.271 | 41 / +0.496 | LR>0.5: 79 / +0.788 [0.215, 1.491] / 0.81 | 0.17 (57 days) |
| BTC_1h | 3152 / +0.050 / -0.157 [-0.280, -0.057] | 1661 / +0.078 | 2089 / -0.197 | 724 / -0.205 | KNN>0.5: 348 / +0.160 [-0.148, 0.473] / 0.44 | 0.00 (1960 days) |
| NQL_15m | 2664 / +0.027 / -0.001 [-0.107, 0.112] | 1414 / -0.020 | 1715 / -0.015 | 692 / -0.125 | LR15>=q: 895 / +0.131 [-0.078, 0.351] / 0.60 | 0.20 (460 days) |
| NQL_5m | 8302 / +0.033 / -0.022 [-0.081, 0.035] | 4572 / +0.060 | 5563 / -0.028 | 1770 / +0.004 | HMM>0.5: 1633 / +0.105 [-0.044, 0.275] / 0.64 | 0.29 (460 days) |
| NQ_5m | 657 / +0.053 / +0.013 [-0.182, 0.235] | 351 / +0.087 | 417 / -0.062 | 171 / -0.097 | HMM>0.5: 657 / +0.013 [-0.182, 0.235] / 0.13 | 0.41 (38 days) |
| ES_5m | 635 / -0.069 / -0.215 [-0.461, 0.022] | 338 / -0.052 | 403 / -0.198 | 143 / -0.213 | LR15>=q: 200 / +0.035 [-0.318, 0.399] / 0.13 | 0.59 (38 days) |
| YM_5m | 645 / +0.164 / +0.046 [-0.154, 0.268] | 352 / -0.052 | 393 / -0.020 | 165 / +0.283 | KNN>=q: 214 / +0.173 [-0.084, 0.539] / 0.42 | 0.80 (38 days) |
| RTY_5m | 636 / +0.124 / -0.005 [-0.197, 0.218] | 349 / +0.083 | 409 / -0.050 | 146 / +0.061 | GBM>=q: 199 / +0.507 [0.289, 0.848] / 0.84 | 0.39 (38 days) |

Pass counts for the (c) rule (n ≥ 30, net > 0 with CI lo > 0, above TAKE-ALL and HEUR-F, CI of the difference vs TAKE-ALL > 0, DSR ≥ 0.95): LR p̂>0.5 0, p̂≥q 0, either 0 of 12; TREE p̂>0.5 0, p̂≥q 0, either 0 of 12; GBM p̂>0.5 0, p̂≥q 0, either 0 of 12; KNN p̂>0.5 0, p̂≥q 0, either 0 of 12; HMM p̂>0.5 0, p̂≥q 0, either 0 of 12; LR15 p̂>0.5 0, p̂≥q 0, either 0 of 12

TAKE-ALL non-overlapping version (skip onsets while a trade is open), Test: NQL_1h n 226 net -0.570; ES_1h n 82 net -0.359; YM_1h n 79 net -0.437; RTY_1h n 80 net -0.371; CL_1h n 59 net +0.326; BTC_1h n 1131 net -0.070; NQL_15m n 974 net -0.067; NQL_5m n 2995 net -0.025; NQ_5m n 238 net +0.087; ES_5m n 235 net -0.324; YM_5m n 233 net -0.004; RTY_5m n 238 net -0.069

Across all 144 (dataset × ML-filter) Test variants: net > 0 in 81, CI lower bound > 0 in 8, RANDOM-F p < 0.05 in 19, DSR ≥ 0.95 in 0.

### B.5 Feature-group ablation (spec 27.3), Test, primary horizons

Contribution of group X = LL(drop-X) − LL(combined) in nats (positive = the group adds value beyond the others). only-X = ΔLL vs the target's reference (a: HEUR1 with hz kept in every only-X set; b: ZERO; c: CLIM).

**Target (a), a20**

| Group | LR: datasets contributing (CI > 0) | LR median contrib | LR median only-X ΔLL | GBM: datasets contributing | GBM median contrib | GBM median only-X ΔLL |
|---|---|---|---|---|---|---|
| STRUCTURE | 0/12 | -0.0018 | +0.0005 | 1/12 | -0.0010 | -0.0053 |
| LIQUIDITY | 4/12 | +0.0028 | +0.0150 | 4/12 | +0.0045 | +0.0023 |
| TREND | 0/12 | -0.0029 | +0.0009 | 0/12 | -0.0009 | -0.0066 |
| MOMENTUM | 0/12 | -0.0005 | +0.0013 | 0/12 | -0.0004 | +0.0005 |
| VOLATILITY | 2/12 | +0.0038 | +0.0074 | 4/12 | +0.0019 | +0.0025 |
| VOLUME | 0/12 | -0.0016 | +0.0055 | 0/12 | -0.0004 | -0.0073 |
| CONTEXT | 3/12 | +0.0006 | +0.0064 | 2/12 | +0.0011 | +0.0057 |

WF-fold median contributions (all datasets × 4 folds): STRUCTURE LR -0.0024 GBM +0.0003; LIQUIDITY LR -0.0003 GBM +0.0071; TREND LR -0.0033 GBM -0.0018; MOMENTUM LR -0.0002 GBM -0.0002; VOLATILITY LR +0.0031 GBM +0.0020; VOLUME LR -0.0002 GBM -0.0002; CONTEXT LR +0.0014 GBM +0.0073

**Target (b), b20**

| Group | LR: datasets contributing (CI > 0) | LR median contrib | LR median only-X ΔLL | GBM: datasets contributing | GBM median contrib | GBM median only-X ΔLL |
|---|---|---|---|---|---|---|
| STRUCTURE | 0/12 | -0.0099 | -0.0051 | 0/12 | -0.0065 | -0.0308 |
| LIQUIDITY | 0/12 | -0.0183 | -0.0049 | 0/12 | -0.0052 | -0.0491 |
| TREND | 0/12 | -0.0023 | -0.0007 | 0/12 | -0.0034 | -0.0166 |
| MOMENTUM | 0/12 | -0.0002 | +0.0025 | 0/12 | -0.0009 | -0.0056 |
| VOLATILITY | 0/12 | -0.0009 | -0.0024 | 1/12 | +0.0003 | -0.0201 |
| VOLUME | 0/12 | -0.0016 | -0.0026 | 0/12 | -0.0001 | -0.0203 |
| CONTEXT | 0/12 | -0.0009 | +0.0000 | 1/12 | -0.0012 | -0.0038 |

WF-fold median contributions (all datasets × 4 folds): STRUCTURE LR -0.0033 GBM -0.0000; LIQUIDITY LR -0.0041 GBM -0.0021; TREND LR -0.0043 GBM -0.0009; MOMENTUM LR -0.0005 GBM +0.0001; VOLATILITY LR -0.0038 GBM -0.0008; VOLUME LR -0.0005 GBM +0.0013; CONTEXT LR -0.0009 GBM +0.0000

**Target (c), c12**

| Group | LR: datasets contributing (CI > 0) | LR median contrib | LR median only-X ΔLL | GBM: datasets contributing | GBM median contrib | GBM median only-X ΔLL |
|---|---|---|---|---|---|---|
| STRUCTURE | 0/12 | -0.0052 | -0.0019 | 1/12 | -0.0023 | -0.0074 |
| LIQUIDITY | 0/12 | -0.0099 | -0.0037 | 0/12 | -0.0004 | -0.0101 |
| TREND | 0/12 | -0.0022 | -0.0030 | 1/12 | +0.0004 | -0.0108 |
| MOMENTUM | 0/12 | -0.0015 | -0.0000 | 0/12 | +0.0004 | -0.0039 |
| VOLATILITY | 0/12 | -0.0018 | -0.0000 | 0/12 | +0.0011 | -0.0093 |
| VOLUME | 1/12 | -0.0006 | -0.0008 | 0/12 | -0.0003 | -0.0079 |
| CONTEXT | 0/12 | -0.0016 | -0.0009 | 0/12 | +0.0001 | -0.0060 |

WF-fold median contributions (all datasets × 4 folds): STRUCTURE LR -0.0018 GBM +0.0000; LIQUIDITY LR -0.0095 GBM +0.0000; TREND LR -0.0021 GBM +0.0000; MOMENTUM LR -0.0009 GBM +0.0000; VOLATILITY LR -0.0014 GBM +0.0000; VOLUME LR -0.0016 GBM +0.0000; CONTEXT LR -0.0020 GBM +0.0000

### B.6 Permutation importance (Δ log loss when the feature / group is permuted) and its stability

- (a) LR: group importance, median over datasets (nats × 1000): LIQUIDITY 224.45, CONTEXT 28.93, VOLATILITY 28.87, TREND 10.77, VOLUME 5.23, STRUCTURE 4.85, MOMENTUM 2.48. Top single features (median): log_d 197.62, hr_sin 14.11, atrz 11.47, lvr 6.48, hr_cos 5.79, dist200 3.90. Stability: mean pairwise Spearman of feature importances across the 4 WF folds = 0.39 (median over datasets 0.36); across datasets (Test) = 0.26.
- (a) GBM: group importance, median over datasets (nats × 1000): LIQUIDITY 226.93, CONTEXT 12.70, VOLATILITY 9.99, TREND 2.83, VOLUME 1.30, MOMENTUM 0.32, STRUCTURE -0.44. Top single features (median): log_d 187.61, hr_sin 8.17, atrz 3.73, hr_cos 1.50, dist200 1.39, lvr 0.88. Stability: mean pairwise Spearman of feature importances across the 4 WF folds = 0.21 (median over datasets 0.21); across datasets (Test) = 0.16.
- (b) LR: group importance, median over datasets (nats × 1000): STRUCTURE 12.03, TREND 6.06, CONTEXT 5.12, VOLATILITY 2.95, MOMENTUM 2.73, LIQUIDITY 1.48, VOLUME 1.18. Top single features (median): lvr 10.18, trend 8.31, atrz 7.80, stretch 3.21, dist200 2.95, swing_pos 2.85. Stability: mean pairwise Spearman of feature importances across the 4 WF folds = 0.31 (median over datasets 0.31); across datasets (Test) = 0.21.
- (b) GBM: group importance, median over datasets (nats × 1000): TREND 6.02, VOLATILITY 1.96, LIQUIDITY 0.62, STRUCTURE 0.58, MOMENTUM 0.52, CONTEXT 0.31, VOLUME -2.06. Top single features (median): pd_pos 2.64, trend 2.39, atrz 1.15, rvr 0.96, fvg_up_d 0.88, dist200 0.81. Stability: mean pairwise Spearman of feature importances across the 4 WF folds = 0.03 (median over datasets 0.02); across datasets (Test) = 0.07.
- (c) LR: group importance, median over datasets (nats × 1000): STRUCTURE 7.21, VOLUME 6.64, MOMENTUM 4.79, TREND 3.20, VOLATILITY 3.12, LIQUIDITY 2.64, CONTEXT 0.83. Top single features (median): lvr 7.25, stretch 5.36, rvol5 3.61, trend 3.51, absdol 3.01, hr_cos 2.64. Stability: mean pairwise Spearman of feature importances across the 4 WF folds = 0.33 (median over datasets 0.39); across datasets (Test) = 0.09.
- (c) GBM: group importance, median over datasets (nats × 1000): LIQUIDITY 1.10, TREND 1.06, VOLUME 0.77, CONTEXT 0.76, MOMENTUM 0.28, STRUCTURE -0.18, VOLATILITY -0.87. Top single features (median): ld_opp 0.95, vwap_dist 0.64, hr_cos 0.57, fvg_tow_d 0.50, atrz 0.26, struct 0.21. Stability: mean pairwise Spearman of feature importances across the 4 WF folds = 0.02 (median over datasets 0.04); across datasets (Test) = 0.00.

### B.7 Deployment candidate LR15: coefficient sign stability, calibration and the pooled LR15-UNI fit

- (a) sign-stable on 7/12 datasets; Test calibration slope in [0.8, 1.25] on 11/12. NQL_1h: 5 fits, 11 coefs ≥ 0.05, unstable ['hz'], slope 0.91 | ES_1h: 5 fits, 12 coefs ≥ 0.05, unstable ['rvr', 'sess_asia'], slope 0.80 | YM_1h: 5 fits, 9 coefs ≥ 0.05, unstable ['is_pd', 'side'], slope 0.89 | RTY_1h: 5 fits, 10 coefs ≥ 0.05, unstable none, slope 0.91 | CL_1h: 4 fits, 11 coefs ≥ 0.05, unstable ['hz', 'struct', 'rvol_tod'], slope 0.67 | BTC_1h: 5 fits, 8 coefs ≥ 0.05, unstable none, slope 0.93 | NQL_15m: 5 fits, 9 coefs ≥ 0.05, unstable none, slope 0.88 | NQL_5m: 5 fits, 7 coefs ≥ 0.05, unstable none, slope 1.03 | NQ_5m: 5 fits, 11 coefs ≥ 0.05, unstable none, slope 0.94 | ES_5m: 5 fits, 11 coefs ≥ 0.05, unstable none, slope 1.04 | YM_5m: 5 fits, 12 coefs ≥ 0.05, unstable none, slope 0.98 | RTY_5m: 5 fits, 10 coefs ≥ 0.05, unstable ['hz', 'path_stack'], slope 1.16
- (b) sign-stable on 4/12 datasets; Test calibration slope in [0.8, 1.25] on 1/12. NQL_1h: 5 fits, 12 coefs ≥ 0.05, unstable ['rvol_tod'], slope 0.05 | ES_1h: 5 fits, 10 coefs ≥ 0.05, unstable ['ser20', 'momchg', 'stretch', 'htf_ema'], slope -0.13 | YM_1h: 5 fits, 11 coefs ≥ 0.05, unstable ['ser20', 'roc10', 'swing_pos', 'htf_ema'], slope 0.02 | RTY_1h: 5 fits, 12 coefs ≥ 0.05, unstable ['lvr', 'dol', 'ld_up'], slope 0.43 | CL_1h: 4 fits, 12 coefs ≥ 0.05, unstable ['trend', 'stretch', 'lvr', 'swing_pos'], slope -0.39 | BTC_1h: 5 fits, 4 coefs ≥ 0.05, unstable none, slope 0.44 | NQL_15m: 5 fits, 7 coefs ≥ 0.05, unstable none, slope 1.09 | NQL_5m: 5 fits, 3 coefs ≥ 0.05, unstable none, slope 0.31 | NQ_5m: 5 fits, 6 coefs ≥ 0.05, unstable ['trend', 'ld_dn'], slope -1.24 | ES_5m: 5 fits, 9 coefs ≥ 0.05, unstable none, slope -0.97 | YM_5m: 5 fits, 10 coefs ≥ 0.05, unstable ['stretch', 'ld_dn'], slope -0.35 | RTY_5m: 5 fits, 10 coefs ≥ 0.05, unstable ['trend', 'vwap_dist'], slope -0.68
- (c) sign-stable on 5/12 datasets; Test calibration slope in [0.8, 1.25] on 0/12. NQL_1h: 5 fits, 11 coefs ≥ 0.05, unstable ['absdol', 'trend', 'vwap_dist'], slope 0.05 | ES_1h: 3 fits, 9 coefs ≥ 0.05, unstable ['ld_opp', 'htf_ema'], slope 0.45 | YM_1h: 3 fits, 11 coefs ≥ 0.05, unstable ['vwap_dist'], slope 0.13 | RTY_1h: 3 fits, 10 coefs ≥ 0.05, unstable ['lvr', 'sess_asia'], slope 0.69 | CL_1h: 3 fits, 11 coefs ≥ 0.05, unstable ['ser20'], slope -0.41 | BTC_1h: 5 fits, 7 coefs ≥ 0.05, unstable none, slope 0.16 | NQL_15m: 5 fits, 1 coefs ≥ 0.05, unstable none, slope 0.58 | NQL_5m: 5 fits, 1 coefs ≥ 0.05, unstable none, slope 0.14 | NQ_5m: 5 fits, 6 coefs ≥ 0.05, unstable none, slope -0.80 | ES_5m: 5 fits, 10 coefs ≥ 0.05, unstable ['ld_target', 'vwap_dist'], slope 0.14 | YM_5m: 5 fits, 10 coefs ≥ 0.05, unstable none, slope 0.01 | RTY_5m: 5 fits, 10 coefs ≥ 0.05, unstable ['ld_opp'], slope -0.30

- LR15-UNI a20 (n_dev 351079): vs HEUR1: 7/12 datasets (median +4.19 %; NQL_1h +2.93, ES_1h +1.31, YM_1h +1.77, RTY_1h +0.44, CL_1h +0.24, BTC_1h +4.15, NQL_15m +11.07, NQL_5m +5.18, NQ_5m +4.22, ES_5m +4.83, YM_5m +5.36, RTY_5m +6.07); vs HEUR2: 4/12 datasets (median +0.72 %; NQL_1h -1.81, ES_1h +0.03, YM_1h -3.46, RTY_1h -3.80, CL_1h +1.70, BTC_1h +0.33, NQL_15m +3.39, NQL_5m +0.67, NQ_5m +0.76, ES_5m +1.41, YM_5m +1.93, RTY_5m +2.47)
- LR15-UNI a60 (n_dev 347846): vs HEUR1: 7/12 datasets (median +4.38 %; NQL_1h +2.20, ES_1h -4.16, YM_1h +1.46, RTY_1h -1.61, CL_1h +0.84, BTC_1h +3.83, NQL_15m +5.35, NQL_5m +4.93, NQ_5m +6.16, ES_5m +6.07, YM_5m +7.39, RTY_5m +6.77); vs HEUR2: 5/12 datasets (median +1.98 %; NQL_1h -1.55, ES_1h +3.98, YM_1h +0.67, RTY_1h -0.75, CL_1h +2.65, BTC_1h -0.45, NQL_15m -1.81, NQL_5m +1.67, NQ_5m +2.29, ES_5m +3.22, YM_5m +4.80, RTY_5m +3.69)
- LR15-UNI b20 (n_dev 155185): vs ZERO: 1/12 datasets (median -0.18 %; NQL_1h +0.77, ES_1h -0.29, YM_1h -0.61, RTY_1h -0.27, CL_1h +0.97, BTC_1h +0.09, NQL_15m +0.51, NQL_5m +0.38, NQ_5m -0.10, ES_5m -0.27, YM_5m -0.59, RTY_5m -0.33); vs TREND: 0/12 datasets (median -0.41 %; NQL_1h -0.34, ES_1h +2.67, YM_1h -0.93, RTY_1h -1.13, CL_1h -0.73, BTC_1h -0.01, NQL_15m -0.09, NQL_5m -0.11, NQ_5m -0.60, ES_5m -0.31, YM_5m -0.60, RTY_5m -0.49)
- LR15-UNI b60 (n_dev 154057): vs ZERO: 0/12 datasets (median -0.83 %; NQL_1h +2.27, ES_1h -0.61, YM_1h -2.20, RTY_1h -1.56, CL_1h +2.24, BTC_1h +0.33, NQL_15m +0.79, NQL_5m +0.32, NQ_5m -1.88, ES_5m -1.38, YM_5m -2.23, RTY_5m -1.04); vs TREND: 0/12 datasets (median -0.26 %; NQL_1h -0.48, ES_1h +5.27, YM_1h +0.34, RTY_1h -5.30, CL_1h -1.65, BTC_1h -0.16, NQL_15m -0.17, NQL_5m -0.36, NQ_5m +0.12, ES_5m +0.51, YM_5m -0.59, RTY_5m -0.43)
- LR15-UNI c12 (n_dev 53523): vs CLIM: 0/12 datasets (median -0.05 %; NQL_1h -0.10, ES_1h +0.07, YM_1h -0.00, RTY_1h -0.35, CL_1h -0.81, BTC_1h -0.26, NQL_15m -0.17, NQL_5m -0.00, NQ_5m -0.15, ES_5m +0.23, YM_5m +0.29, RTY_5m +0.39); UNI>0.5 Test net R: NQL_1h n 37 0.148 [-0.743, 0.925], ES_1h n 15 0.276 [-1.172, 1.812], YM_1h n 8 -0.265 [-2.254, 1.073], RTY_1h n 12 0.111 [-1.155, 1.283], CL_1h n 18 0.587 [0.248, 1.050], BTC_1h n 193 -0.614 [-1.105, -0.144], NQL_15m n 126 -0.204 [-0.703, 0.311], NQL_5m n 341 0.256 [-0.051, 0.593], NQ_5m n 30 0.562 [-0.327, 1.441], ES_5m n 31 0.292 [-0.319, 0.811], YM_5m n 33 0.890 [0.089, 1.684], RTY_5m n 27 -0.109 [-1.422, 1.068]; UNI>=q Test net R: NQL_1h n 210 -0.311 [-0.813, 0.157], ES_1h n 87 0.310 [-0.292, 0.808], YM_1h n 62 -0.278 [-1.237, 0.448], RTY_1h n 68 -0.067 [-0.822, 0.773], CL_1h n 64 0.345 [-0.259, 0.892], BTC_1h n 946 -0.125 [-0.329, 0.064], NQL_15m n 1015 0.052 [-0.169, 0.273], NQL_5m n 2706 -0.004 [-0.105, 0.092], NQ_5m n 244 0.352 [0.034, 0.551], ES_5m n 212 0.030 [-0.222, 0.284], YM_5m n 198 0.368 [0.122, 0.645], RTY_5m n 200 0.217 [-0.089, 0.607]; (c) rule without DSR passed on 1/12 datasets

### B.8 Shuffled-label null (labels circularly shifted within Dev, 5 offsets), Test ΔLL vs the benchmark (nats)

- a20 GBM vs HEUR1: NQL_1h real +0.0231 null [-0.1003, -0.0807]; ES_1h real -0.0498 null [-0.0948, -0.0616]; YM_1h real -0.0163 null [-0.1486, -0.0950]; RTY_1h real -0.0515 null [-0.1166, -0.0685]; CL_1h real -0.0991 null [-0.1460, -0.0993]; BTC_1h real +0.0181 null [-0.0856, -0.0773]; NQL_15m real +0.0819 null [-0.0652, -0.0548]; NQL_5m real +0.0521 null [-0.0885, -0.0840]; NQ_5m real -0.0152 null [-0.1223, -0.0972]; ES_5m real +0.0001 null [-0.1150, -0.0895]; YM_5m real +0.0228 null [-0.1092, -0.0863]; RTY_5m real +0.0117 null [-0.1056, -0.0967]
- a20 LR vs HEUR1: NQL_1h real +0.0294 null [-0.0931, -0.0773]; ES_1h real -0.0047 null [-0.0748, -0.0547]; YM_1h real +0.0052 null [-0.1031, -0.0780]; RTY_1h real -0.0165 null [-0.0832, -0.0685]; CL_1h real -0.0455 null [-0.1269, -0.0831]; BTC_1h real +0.0194 null [-0.0814, -0.0774]; NQL_15m real +0.0814 null [-0.0642, -0.0518]; NQL_5m real +0.0402 null [-0.0883, -0.0825]; NQ_5m real -0.0147 null [-0.1148, -0.0895]; ES_5m real +0.0089 null [-0.0998, -0.0703]; YM_5m real +0.0323 null [-0.0903, -0.0730]; RTY_5m real +0.0285 null [-0.0943, -0.0759]
- b20 GBM vs ZERO: NQL_1h real -0.0496 null [-0.0321, -0.0118]; ES_1h real -0.2071 null [-0.1185, -0.0817]; YM_1h real -0.1163 null [-0.1831, -0.0715]; RTY_1h real -0.0741 null [-0.1401, -0.0714]; CL_1h real -0.0643 null [-0.1828, -0.0631]; BTC_1h real -0.0072 null [-0.0086, -0.0056]; NQL_15m real -0.0069 null [-0.0057, -0.0027]; NQL_5m real -0.0006 null [-0.0028, +0.0013]; NQ_5m real -0.0994 null [-0.0548, -0.0226]; ES_5m real -0.0947 null [-0.0673, -0.0400]; YM_5m real -0.0831 null [-0.0643, -0.0286]; RTY_5m real -0.0866 null [-0.0541, -0.0132]
- b20 LR vs ZERO: NQL_1h real -0.0013 null [-0.0104, +0.0105]; ES_1h real -0.1153 null [-0.0560, -0.0126]; YM_1h real -0.1028 null [-0.0767, +0.0113]; RTY_1h real -0.0133 null [-0.0394, -0.0150]; CL_1h real -0.0712 null [-0.0607, -0.0049]; BTC_1h real -0.0031 null [-0.0027, +0.0013]; NQL_15m real +0.0044 null [-0.0001, +0.0038]; NQL_5m real +0.0033 null [+0.0018, +0.0033]; NQ_5m real -0.0895 null [-0.0151, -0.0003]; ES_5m real -0.0762 null [-0.0209, +0.0117]; YM_5m real -0.0310 null [-0.0183, +0.0001]; RTY_5m real -0.0553 null [-0.0399, -0.0040]

### B.9 Walk-forward folds (validation blocks inside Dev): median ΔLL % vs the primary benchmark across datasets × folds, and share of folds with ΔLL > 0

- a20 vs HEUR1: GBM -1.50 % (49 % of 47); HEUR0 -0.81 % (30 % of 47); HEUR2 +3.63 % (87 % of 47); HMM -0.03 % (43 % of 47); KNN +0.29 % (51 % of 47); LR +1.36 % (51 % of 47); LR15 +3.21 % (70 % of 47); TREE +1.21 % (62 % of 47)
- a20 vs HEUR2: GBM -3.03 % (30 % of 47); HEUR0 -4.89 % (15 % of 47); HEUR1 -3.77 % (13 % of 47); HMM -3.59 % (11 % of 47); KNN -2.84 % (17 % of 47); LR -0.96 % (38 % of 47); LR15 -0.32 % (45 % of 47); TREE -2.16 % (32 % of 47)
- a60 vs HEUR1: GBM -3.27 % (40 % of 47); HEUR0 -0.43 % (40 % of 47); HEUR2 +2.51 % (72 % of 47); HMM +0.17 % (55 % of 47); KNN +0.50 % (55 % of 47); LR +0.29 % (51 % of 47); LR15 +2.05 % (68 % of 47); TREE -1.47 % (38 % of 47)
- b20 vs ZERO: CLIM +0.16 % (55 % of 47); GBM -9.15 % (4 % of 47); HMM +0.02 % (51 % of 47); KNN -0.81 % (26 % of 47); LR -3.28 % (15 % of 47); LR15 -1.56 % (17 % of 47); MOM -0.41 % (45 % of 47); TREE -5.21 % (6 % of 47); TREND -0.36 % (40 % of 47)
- b20 vs TREND: CLIM +0.06 % (60 % of 47); GBM -8.53 % (9 % of 47); HMM +0.06 % (64 % of 47); KNN -0.56 % (28 % of 47); LR -3.38 % (9 % of 47); LR15 -1.23 % (11 % of 47); MOM +0.04 % (53 % of 47); TREE -4.50 % (4 % of 47); ZERO +0.36 % (60 % of 47)
- b60 vs ZERO: CLIM -0.42 % (40 % of 47); GBM -14.42 % (0 % of 47); HMM -0.59 % (43 % of 47); KNN -1.24 % (26 % of 47); LR -7.85 % (6 % of 47); LR15 -2.63 % (19 % of 47); MOM -0.56 % (38 % of 47); TREE -7.51 % (9 % of 47); TREND -0.71 % (38 % of 47)
- c12 vs CLIM: GBM -2.18 % (2 % of 40); HMM +0.00 % (52 % of 40); KNN -0.15 % (30 % of 40); LR -3.71 % (5 % of 40); LR15 -1.24 % (12 % of 40); TREE -2.68 % (2 % of 40)

### B.10 Deployment rule (A9)

- (a) LR15 passes target rule: True; coefficients stable: False; calibration slope OK: True; LR15-UNI beats benchmark: True → **deploy: False**. HMM per-regime logistic passes target rule: False (stable True, slope OK True; HMM route False)
- (b) LR15 passes target rule: False; coefficients stable: False; calibration slope OK: False; LR15-UNI beats benchmark: False → **deploy: False**. HMM per-regime logistic passes target rule: False (stable True, slope OK False; HMM route False)
- (c) LR15 passes target rule: False; coefficients stable: False; calibration slope OK: False; LR15-UNI beats benchmark: False → **deploy: False**. HMM per-regime logistic passes target rule: False (stable True, slope OK False; HMM route False)

### Supplementary tables (descriptive, C9; `out/supp.md`)

### S1 Median over datasets of Test metrics (Brier, log loss, AUC, calibration slope, CITL, ECE)

**a20** (n datasets = 12)

| Model | Brier | Log loss | AUC | Cal. slope | CITL | ECE | datasets with slope in [0.8, 1.25] |
|---|---|---|---|---|---|---|---|
| HEUR0 | 0.2081 | 0.6116 | 0.732 | 0.71 | +0.009 | 0.051 | 0/12 |
| HEUR1 | 0.2071 | 0.6049 | 0.732 | 0.93 | +0.086 | 0.040 | 10/12 |
| HEUR2 | 0.1953 | 0.5743 | 0.760 | 0.95 | +0.057 | 0.025 | 10/12 |
| LR | 0.1975 | 0.5811 | 0.754 | 0.82 | +0.055 | 0.038 | 7/12 |
| TREE | 0.1986 | 0.5817 | 0.745 | 0.88 | +0.061 | 0.042 | 8/12 |
| GBM | 0.1995 | 0.5902 | 0.753 | 0.73 | +0.075 | 0.044 | 4/12 |
| KNN | 0.2025 | 0.5913 | 0.742 | 1.12 | +0.001 | 0.037 | 9/12 |
| HMM | 0.2060 | 0.6031 | 0.734 | 0.95 | +0.085 | 0.041 | 10/12 |
| LR15 | 0.1923 | 0.5672 | 0.764 | 0.92 | +0.073 | 0.028 | 11/12 |

**a60** (n datasets = 12)

| Model | Brier | Log loss | AUC | Cal. slope | CITL | ECE | datasets with slope in [0.8, 1.25] |
|---|---|---|---|---|---|---|---|
| HEUR0 | 0.2137 | 0.6144 | 0.695 | 0.74 | +0.115 | 0.044 | 4/12 |
| HEUR1 | 0.2115 | 0.6109 | 0.695 | 1.05 | +0.093 | 0.035 | 9/12 |
| HEUR2 | 0.2055 | 0.5962 | 0.709 | 0.94 | +0.111 | 0.032 | 9/12 |
| LR | 0.2111 | 0.6142 | 0.699 | 0.64 | +0.130 | 0.063 | 5/12 |
| TREE | 0.2054 | 0.5942 | 0.706 | 0.87 | +0.125 | 0.051 | 8/12 |
| GBM | 0.2162 | 0.6286 | 0.696 | 0.56 | +0.126 | 0.076 | 3/12 |
| KNN | 0.2084 | 0.6049 | 0.692 | 0.94 | +0.025 | 0.030 | 8/12 |
| HMM | 0.2109 | 0.6091 | 0.699 | 1.05 | +0.114 | 0.035 | 9/12 |
| LR15 | 0.2012 | 0.5861 | 0.736 | 0.91 | +0.138 | 0.031 | 8/12 |

**b20** (n datasets = 12)

| Model | Brier | Log loss | AUC | Cal. slope | CITL | ECE | datasets with slope in [0.8, 1.25] |
|---|---|---|---|---|---|---|---|
| ZERO | 0.2500 | 0.6931 | nan | nan | +0.130 | 0.032 | 0/12 |
| CLIM | 0.2493 | 0.6918 | nan | nan | +0.044 | 0.017 | 0/12 |
| TREND | 0.2486 | 0.6904 | 0.520 | 2.19 | +0.044 | 0.019 | 1/12 |
| MOM | 0.2490 | 0.6911 | 0.500 | 0.68 | +0.044 | 0.018 | 0/12 |
| LR | 0.2698 | 0.7363 | 0.491 | -0.05 | +0.052 | 0.122 | 0/12 |
| TREE | 0.2620 | 0.7229 | 0.509 | 0.04 | +0.044 | 0.073 | 0/12 |
| GBM | 0.2804 | 0.7717 | 0.505 | 0.06 | +0.055 | 0.148 | 0/12 |
| KNN | 0.2547 | 0.7028 | 0.504 | 0.06 | +0.066 | 0.080 | 1/12 |
| HMM | 0.2494 | 0.6920 | 0.506 | 0.60 | +0.043 | 0.033 | 2/12 |
| LR15 | 0.2598 | 0.7131 | 0.493 | -0.06 | +0.041 | 0.097 | 1/12 |

**b60** (n datasets = 12)

| Model | Brier | Log loss | AUC | Cal. slope | CITL | ECE | datasets with slope in [0.8, 1.25] |
|---|---|---|---|---|---|---|---|
| ZERO | 0.2500 | 0.6931 | nan | nan | +0.192 | 0.048 | 0/12 |
| CLIM | 0.2501 | 0.6934 | nan | nan | +0.124 | 0.057 | 0/12 |
| TREND | 0.2502 | 0.6936 | 0.492 | -1.73 | +0.127 | 0.060 | 0/12 |
| MOM | 0.2502 | 0.6935 | 0.506 | 1.47 | +0.124 | 0.058 | 1/12 |
| LR | 0.2648 | 0.7271 | 0.515 | 0.17 | +0.179 | 0.115 | 0/12 |
| TREE | 0.2647 | 0.7339 | 0.512 | 0.08 | +0.144 | 0.145 | 0/12 |
| GBM | 0.2736 | 0.7746 | 0.523 | 0.05 | +0.163 | 0.161 | 0/12 |
| KNN | 0.2587 | 0.7125 | 0.501 | 0.02 | +0.170 | 0.114 | 1/12 |
| HMM | 0.2502 | 0.6936 | 0.498 | 0.25 | +0.121 | 0.077 | 0/12 |
| LR15 | 0.2596 | 0.7154 | 0.511 | 0.13 | +0.159 | 0.124 | 3/12 |

**c12** (n datasets = 12)

| Model | Brier | Log loss | AUC | Cal. slope | CITL | ECE | datasets with slope in [0.8, 1.25] |
|---|---|---|---|---|---|---|---|
| CLIM | 0.2498 | 0.6928 | nan | nan | +0.021 | 0.013 | 0/12 |
| LR | 0.2606 | 0.7154 | 0.505 | 0.07 | +0.005 | 0.111 | 0/12 |
| TREE | 0.2588 | 0.7123 | 0.499 | 0.00 | +0.005 | 0.084 | 0/12 |
| GBM | 0.2560 | 0.7056 | 0.513 | 0.11 | -0.019 | 0.081 | 1/12 |
| KNN | 0.2507 | 0.6945 | 0.507 | 0.21 | +0.042 | 0.060 | 0/12 |
| HMM | 0.2495 | 0.6921 | 0.523 | 0.95 | +0.003 | 0.059 | 3/12 |
| LR15 | 0.2520 | 0.6974 | 0.504 | 0.13 | +0.024 | 0.074 | 0/12 |

### S2 Target (a) H = 20, Test ΔLL (nats × 1000, positive = model better) with 95 % day-block CI, raw p

| Dataset | LR15 vs HEUR1 | LR15 vs HEUR2 | LR vs HEUR1 | LR vs HEUR2 | GBM vs HEUR1 | HEUR2 vs HEUR1 |
|---|---|---|---|---|---|---|
| NQL_1h | +28.77 [+10.42, +48.13] p 0.000 | +0.71 [-4.89, +6.41] p 0.806 | +29.36 [+9.76, +49.97] p 0.000 | +1.30 [-6.86, +9.24] p 0.726 | +23.15 [-0.53, +48.08] p 0.064 | +28.06 [+7.71, +49.79] p 0.000 |
| ES_1h | +26.04 [+5.04, +45.09] p 0.018 | +17.96 [+1.02, +35.65] p 0.042 | -4.71 [-41.75, +29.03] p 0.628 | -12.79 [-42.20, +17.38] p 0.344 | -49.76 [-106.52, +1.89] p 0.060 | +8.08 [-14.11, +25.95] p 0.494 |
| YM_1h | +38.63 [+15.66, +61.78] p 0.002 | +8.02 [-8.31, +23.07] p 0.406 | +5.19 [-39.65, +46.29] p 0.886 | -25.42 [-66.56, +10.97] p 0.172 | -16.26 [-68.61, +27.60] p 0.476 | +30.61 [+11.97, +50.41] p 0.002 |
| RTY_1h | +21.83 [+1.48, +46.97] p 0.038 | -3.12 [-19.11, +16.70] p 0.832 | -16.49 [-48.33, +22.27] p 0.474 | -41.45 [-71.57, -8.95] p 0.016 | -51.53 [-107.31, +1.68] p 0.058 | +24.96 [+10.16, +43.31] p 0.002 |
| CL_1h | -13.48 [-60.07, +27.08] p 0.546 | -4.35 [-21.79, +12.24] p 0.606 | -45.48 [-107.31, +13.54] p 0.126 | -36.35 [-76.48, -0.76] p 0.050 | -99.13 [-182.58, -24.24] p 0.010 | -9.13 [-52.57, +26.30] p 0.712 |
| BTC_1h | +22.83 [+16.28, +29.18] p 0.000 | +0.21 [-1.83, +2.43] p 0.886 | +19.44 [+12.23, +26.36] p 0.000 | -3.17 [-6.89, +0.38] p 0.086 | +18.08 [+10.17, +25.65] p 0.000 | +22.62 [+15.81, +29.00] p 0.000 |
| NQL_15m | +67.86 [+53.81, +83.58] p 0.000 | +18.77 [+9.42, +29.39] p 0.000 | +81.42 [+67.27, +99.47] p 0.000 | +32.33 [+21.02, +45.14] p 0.000 | +81.89 [+66.65, +100.40] p 0.000 | +49.09 [+41.15, +57.50] p 0.000 |
| NQL_5m | +33.03 [+27.17, +38.46] p 0.000 | +6.49 [+3.10, +9.79] p 0.000 | +40.23 [+32.04, +47.55] p 0.000 | +13.69 [+8.00, +19.16] p 0.000 | +52.12 [+43.75, +59.90] p 0.000 | +26.54 [+23.14, +29.88] p 0.000 |
| NQ_5m | +27.01 [+7.53, +47.81] p 0.008 | +6.49 [-1.34, +16.10] p 0.106 | -14.74 [-41.31, +16.59] p 0.412 | -35.26 [-61.08, -5.80] p 0.016 | -15.18 [-50.51, +17.30] p 0.502 | +20.52 [+3.34, +36.95] p 0.026 |
| ES_5m | +29.49 [+17.81, +39.87] p 0.000 | +8.90 [+4.75, +12.89] p 0.000 | +8.89 [-18.39, +32.17] p 0.596 | -11.70 [-37.35, +13.01] p 0.310 | +0.12 [-24.02, +20.76] p 0.764 | +20.59 [+10.62, +29.53] p 0.000 |
| YM_5m | +30.08 [+3.10, +50.33] p 0.028 | +8.76 [-4.03, +17.62] p 0.184 | +32.31 [-15.02, +65.15] p 0.192 | +10.98 [-22.49, +34.06] p 0.618 | +22.76 [-18.01, +49.54] p 0.330 | +21.32 [+5.03, +34.60] p 0.006 |
| RTY_5m | +29.51 [+13.68, +50.86] p 0.000 | +7.70 [-0.04, +18.52] p 0.052 | +28.47 [-6.67, +61.99] p 0.100 | +6.66 [-24.23, +33.63] p 0.668 | +11.69 [-23.48, +44.75] p 0.580 | +21.81 [+12.09, +35.03] p 0.000 |

### S3 Test Brier skill score (1 − Brier/Brier_bench) vs the primary benchmark, per dataset

**a20 vs HEUR1**

| Dataset | HEUR0 | HEUR2 | LR | TREE | GBM | KNN | HMM | LR15 |
|---|---|---|---|---|---|---|---|---|
| NQL_1h | -0.0066 | +0.0488 | +0.0521 | +0.0204 | +0.0428 | +0.0039 | +0.0038 | +0.0506 |
| ES_1h | -0.0143 | +0.0093 | -0.0176 | -0.0101 | -0.0728 | +0.0244 | +0.0038 | +0.0429 |
| YM_1h | -0.0060 | +0.0649 | +0.0222 | +0.0251 | -0.0054 | +0.0248 | +0.0093 | +0.0810 |
| RTY_1h | -0.0035 | +0.0509 | -0.0307 | -0.0103 | -0.0750 | -0.0158 | -0.0016 | +0.0381 |
| CL_1h | -0.0050 | +0.0017 | -0.0602 | -0.0059 | -0.1490 | -0.0531 | -0.0015 | -0.0068 |
| BTC_1h | -0.0190 | +0.0392 | +0.0316 | +0.0186 | +0.0305 | +0.0097 | +0.0010 | +0.0389 |
| NQL_15m | -0.0274 | +0.0968 | +0.1583 | +0.1227 | +0.1622 | +0.1231 | +0.0009 | +0.1298 |
| NQL_5m | -0.0088 | +0.0535 | +0.0807 | +0.0561 | +0.1031 | +0.0451 | -0.0010 | +0.0651 |
| NQ_5m | -0.0081 | +0.0400 | -0.0291 | +0.0288 | -0.0264 | +0.0082 | -0.0004 | +0.0536 |
| ES_5m | -0.0122 | +0.0391 | +0.0202 | +0.0511 | +0.0075 | +0.0101 | -0.0006 | +0.0579 |
| YM_5m | -0.0172 | +0.0400 | +0.0666 | +0.0455 | +0.0596 | +0.0215 | -0.0005 | +0.0589 |
| RTY_5m | -0.0012 | +0.0457 | +0.0566 | +0.0237 | +0.0300 | +0.0042 | +0.0000 | +0.0615 |
| median | -0.0084 | +0.0429 | +0.0269 | +0.0244 | +0.0187 | +0.0099 | -0.0002 | +0.0557 |

**b20 vs ZERO**

| Dataset | CLIM | TREND | MOM | LR | TREE | GBM | KNN | HMM | LR15 |
|---|---|---|---|---|---|---|---|---|---|
| NQL_1h | +0.0161 | +0.0152 | +0.0164 | -0.0019 | -0.0283 | -0.0862 | +0.0012 | +0.0164 | +0.0124 |
| ES_1h | -0.0419 | -0.0417 | -0.0426 | -0.1995 | -0.1539 | -0.2846 | -0.0498 | -0.0518 | -0.1247 |
| YM_1h | -0.0108 | +0.0043 | -0.0060 | -0.1735 | -0.1600 | -0.1559 | -0.0192 | -0.0122 | -0.0887 |
| RTY_1h | -0.0012 | +0.0119 | +0.0090 | -0.0232 | -0.0497 | -0.1091 | +0.0068 | -0.0188 | -0.0123 |
| CL_1h | +0.0124 | +0.0233 | +0.0090 | -0.1225 | -0.0628 | -0.0914 | -0.0185 | +0.0238 | -0.0552 |
| BTC_1h | +0.0007 | +0.0015 | +0.0046 | -0.0060 | -0.0071 | -0.0133 | -0.0014 | +0.0009 | -0.0001 |
| NQL_15m | +0.0082 | +0.0082 | +0.0082 | +0.0088 | -0.0003 | -0.0131 | -0.0026 | +0.0084 | +0.0119 |
| NQL_5m | +0.0071 | +0.0068 | +0.0065 | +0.0065 | +0.0025 | -0.0011 | -0.0022 | +0.0070 | +0.0067 |
| NQ_5m | +0.0043 | +0.0069 | +0.0033 | -0.1636 | -0.0462 | -0.1744 | -0.0253 | +0.0056 | -0.0574 |
| ES_5m | +0.0034 | +0.0006 | +0.0037 | -0.1407 | -0.0297 | -0.1620 | -0.0234 | +0.0032 | -0.0508 |
| YM_5m | +0.0001 | +0.0003 | -0.0005 | -0.0590 | -0.0575 | -0.1343 | -0.0434 | -0.0013 | -0.0279 |
| RTY_5m | +0.0018 | +0.0021 | -0.0002 | -0.0992 | -0.0678 | -0.1406 | -0.0292 | +0.0014 | -0.0574 |
| median | +0.0026 | +0.0055 | +0.0042 | -0.0791 | -0.0479 | -0.1217 | -0.0189 | +0.0023 | -0.0393 |

**c12 vs CLIM**

| Dataset | LR | TREE | GBM | KNN | HMM | LR15 |
|---|---|---|---|---|---|---|
| NQL_1h | -0.0410 | -0.0348 | -0.0337 | -0.0069 | +0.0050 | -0.0143 |
| ES_1h | -0.0287 | -0.0718 | -0.0276 | +0.0011 | +0.0046 | -0.0026 |
| YM_1h | -0.0588 | -0.0436 | +0.0138 | -0.0021 | -0.0247 | -0.0197 |
| RTY_1h | -0.0234 | -0.0412 | -0.0181 | -0.0025 | -0.0152 | +0.0113 |
| CL_1h | -0.1394 | -0.0503 | +0.0000 | -0.0179 | +0.0042 | -0.0661 |
| BTC_1h | -0.0080 | -0.0001 | -0.0166 | +0.0037 | +0.0021 | -0.0043 |
| NQL_15m | -0.0033 | -0.0051 | -0.0202 | -0.0001 | +0.0023 | +0.0002 |
| NQL_5m | +0.0004 | -0.0045 | -0.0054 | -0.0036 | +0.0023 | -0.0009 |
| NQ_5m | -0.0706 | -0.0516 | -0.0855 | -0.0142 | +0.0002 | -0.0165 |
| ES_5m | -0.0540 | -0.0314 | -0.0590 | +0.0006 | +0.0090 | -0.0050 |
| YM_5m | -0.0605 | -0.0493 | -0.0585 | -0.0180 | +0.0018 | -0.0157 |
| RTY_5m | -0.0450 | -0.0225 | -0.0273 | -0.0017 | +0.0021 | -0.0222 |
| median | -0.0430 | -0.0380 | -0.0238 | -0.0023 | +0.0022 | -0.0097 |

### S4 Target (c), Test: gross vs net per trade (ATR units) and max drawdown of cumulative net R

| Dataset | Test trades | gross/trade | cost/trade | net/trade | win % | TAKE-ALL maxDD (R) | net-R sum | ML filters with net > 0 / 12 | best-ML maxDD (R) |
|---|---|---|---|---|---|---|---|---|---|
| NQL_1h | 583 | -0.265 | 0.012 | -0.278 | 47.9 | 169.1 | -161.8 | 3 | HMM>=q: 45.9 |
| ES_1h | 215 | -0.020 | 0.034 | -0.054 | 49.3 | 35.7 | -11.5 | 10 | LR>=q: 13.1 |
| YM_1h | 202 | -0.250 | 0.024 | -0.274 | 46.0 | 85.2 | -55.4 | 3 | LR15>=q: 29.4 |
| RTY_1h | 208 | -0.026 | 0.030 | -0.056 | 51.4 | 36.4 | -11.6 | 9 | LR15>=q: 15.0 |
| CL_1h | 159 | +0.333 | 0.036 | +0.297 | 56.0 | 20.8 | +47.2 | 12 | LR>0.5: 17.7 |
| BTC_1h | 3152 | +0.050 | 0.207 | -0.157 | 43.9 | 551.9 | -494.8 | 4 | KNN>0.5: 43.0 |
| NQL_15m | 2664 | +0.027 | 0.029 | -0.001 | 50.5 | 131.5 | -3.5 | 10 | LR15>=q: 58.9 |
| NQL_5m | 8302 | +0.033 | 0.055 | -0.022 | 49.3 | 492.1 | -181.5 | 7 | HMM>0.5: 72.9 |
| NQ_5m | 657 | +0.053 | 0.040 | +0.013 | 51.9 | 63.3 | +8.7 | 3 | HMM>0.5: 63.3 |
| ES_5m | 635 | -0.069 | 0.146 | -0.215 | 44.4 | 144.5 | -136.5 | 2 | LR15>=q: 36.7 |
| YM_5m | 645 | +0.164 | 0.118 | +0.046 | 49.6 | 53.3 | +29.7 | 9 | KNN>=q: 30.3 |
| RTY_5m | 636 | +0.124 | 0.129 | -0.005 | 48.6 | 83.3 | -3.3 | 9 | GBM>=q: 15.9 |

### S5 Variants evaluated on Test per dataset (bookkeeping for multiple testing)

Distinct (model or ablation-model) predictors scored on Test, by run: BTC_1h: a20 37, a60 9, b20 38, b60 10, c12 34; CL_1h: a20 37, a60 9, b20 38, b60 10, c12 34; ES_1h: a20 37, a60 9, b20 38, b60 10, c12 34; ES_5m: a20 37, a60 9, b20 38, b60 10, c12 34; NQL_15m: a20 37, a60 9, b20 38, b60 10, c12 34; NQL_1h: a20 37, a60 9, b20 38, b60 10, c12 34; NQL_5m: a20 37, a60 9, b20 38, b60 10, c12 34; NQ_5m: a20 37, a60 9, b20 38, b60 10, c12 34; RTY_1h: a20 37, a60 9, b20 38, b60 10, c12 34; RTY_5m: a20 37, a60 9, b20 38, b60 10, c12 34; YM_1h: a20 37, a60 9, b20 38, b60 10, c12 34; YM_5m: a20 37, a60 9, b20 38, b60 10, c12 34

(c) trading variants on Test per dataset (incl. TAKE-ALL and the 28.2 rule baselines): BTC_1h 16, CL_1h 16, ES_1h 16, ES_5m 16, NQL_15m 16, NQL_1h 16, NQL_5m 16, NQ_5m 16, RTY_1h 16, RTY_5m 16, YM_1h 16, YM_5m 16

### B.11 What the HMM learned (descriptive, C13; `out/hmm_desc.md`)

Final (Dev-fitted) 3-state Gaussian HMM on [log return, ln(range/close)], standardised. States are sorted by mean log range.

| Dataset | state (low→high range) | mean z(log ret) | mean z(log range) | p_ii | mean dwell (bars) | Test share (argmax) |
|---|---|---|---|---|---|---|
| NQL_1h | 0 | +0.023 | -0.804 | 0.857 | 7.0 | 0.43 |
| NQL_1h | 1 | +0.573 | +0.586 | 0.553 | 2.2 | 0.39 |
| NQL_1h | 2 | -1.040 | +1.012 | 0.420 | 1.7 | 0.18 |
| ES_1h | 0 | +0.015 | -0.610 | 0.902 | 10.2 | 0.44 |
| ES_1h | 1 | -0.624 | +0.904 | 0.493 | 2.0 | 0.38 |
| ES_1h | 2 | +0.771 | +0.942 | 0.384 | 1.6 | 0.19 |
| YM_1h | 0 | +0.004 | -0.575 | 0.885 | 8.7 | 0.44 |
| YM_1h | 1 | -0.593 | +0.734 | 0.456 | 1.8 | 0.25 |
| YM_1h | 2 | +0.573 | +0.783 | 0.413 | 1.7 | 0.31 |
| RTY_1h | 0 | +0.010 | -0.563 | 0.882 | 8.5 | 0.45 |
| RTY_1h | 1 | +0.528 | +0.740 | 0.471 | 1.9 | 0.39 |
| RTY_1h | 2 | -0.755 | +0.776 | 0.398 | 1.7 | 0.17 |
| CL_1h | 0 | +0.002 | -0.850 | 0.819 | 5.5 | 0.13 |
| CL_1h | 1 | +0.530 | +0.523 | 0.424 | 1.7 | 0.44 |
| CL_1h | 2 | -0.619 | +0.787 | 0.391 | 1.6 | 0.44 |
| BTC_1h | 0 | +0.002 | -0.685 | 0.915 | 11.7 | 0.78 |
| BTC_1h | 1 | +0.661 | +0.650 | 0.489 | 2.0 | 0.15 |
| BTC_1h | 2 | -0.848 | +0.867 | 0.412 | 1.7 | 0.07 |
| NQL_15m | 0 | +0.010 | -0.751 | 0.933 | 14.9 | 0.45 |
| NQL_15m | 1 | +0.651 | +0.671 | 0.542 | 2.2 | 0.36 |
| NQL_15m | 2 | -0.908 | +0.932 | 0.449 | 1.8 | 0.19 |
| NQL_5m | 0 | +0.008 | -0.735 | 0.956 | 22.5 | 0.47 |
| NQL_5m | 1 | +0.663 | +0.712 | 0.527 | 2.1 | 0.34 |
| NQL_5m | 2 | -0.860 | +0.909 | 0.439 | 1.8 | 0.19 |
| NQ_5m | 0 | +0.013 | -0.826 | 0.944 | 18.0 | 0.52 |
| NQ_5m | 1 | -0.700 | +0.639 | 0.496 | 2.0 | 0.27 |
| NQ_5m | 2 | +0.705 | +0.677 | 0.467 | 1.9 | 0.22 |
| ES_5m | 0 | +0.014 | -0.809 | 0.949 | 19.7 | 0.48 |
| ES_5m | 1 | +0.685 | +0.699 | 0.470 | 1.9 | 0.27 |
| ES_5m | 2 | -0.698 | +0.720 | 0.497 | 2.0 | 0.25 |
| YM_5m | 0 | +0.011 | -0.762 | 0.958 | 23.9 | 0.48 |
| YM_5m | 1 | +0.656 | +0.747 | 0.505 | 2.0 | 0.31 |
| YM_5m | 2 | -0.704 | +0.810 | 0.495 | 2.0 | 0.21 |
| RTY_5m | 0 | +0.007 | -0.715 | 0.962 | 26.6 | 0.53 |
| RTY_5m | 1 | +0.669 | +0.778 | 0.509 | 2.0 | 0.28 |
| RTY_5m | 2 | -0.730 | +0.831 | 0.485 | 1.9 | 0.19 |

### B.12 LR15 (a) sign-stability diagnostic (descriptive, C15; `out/lr15_diag.md`)

**(1) Coefficients that failed the sign rule, standardised, per fit (wf2, wf3, wf4, wf5, final)**

| Dataset | corr(hz, log_d) on Dev | feature | wf2 | wf3 | wf4 | wf5 | final |
|---|---|---|---|---|---|---|---|
| NQL_1h | -0.916 | hz | +0.434 | -0.033 | -0.058 | +0.010 | +0.145 |
| ES_1h | -0.887 | rvr | +1.188 | +0.131 | +0.037 | -0.107 | -0.102 |
| ES_1h | -0.887 | sess_asia | -0.265 | -0.066 | +0.015 | +0.099 | +0.114 |
| YM_1h | -0.890 | is_pd | -0.159 | -0.009 | +0.008 | +0.035 | +0.060 |
| YM_1h | -0.890 | side | +2.550 | +0.046 | +0.038 | -0.019 | -0.112 |
| RTY_1h | -0.899 | (none) | | | | | |
| CL_1h | -0.907 | hz | n/a | -0.036 | +0.386 | +0.315 | +0.234 |
| CL_1h | -0.907 | struct | n/a | +0.299 | +0.014 | -0.047 | -0.100 |
| CL_1h | -0.907 | rvol_tod | n/a | -0.341 | +0.109 | +0.146 | +0.098 |
| BTC_1h | -0.902 | (none) | | | | | |
| NQL_15m | -0.833 | (none) | | | | | |
| NQL_5m | -0.888 | (none) | | | | | |
| NQ_5m | -0.904 | (none) | | | | | |
| ES_5m | -0.907 | (none) | | | | | |
| YM_5m | -0.897 | (none) | | | | | |
| RTY_5m | -0.892 | hz | +0.257 | +0.050 | +0.020 | -0.047 | -0.107 |
| RTY_5m | -0.892 | path_stack | +0.420 | +0.147 | +0.051 | -0.140 | -0.087 |

**(2) Pooled LR15-UNI (a, H = 20) standardised coefficients (Dev rows of all 12 datasets)**

| feature | coef (standardised) |
|---|---|
| hz | -0.221 |
| log_d | -1.169 |
| is_pd | +0.038 |
| side | -0.066 |
| ld_opp | +0.028 |
| path_stack | -0.063 |
| path_fvg | -0.101 |
| lvr | -0.287 |
| rvr | +0.034 |
| trend | +0.042 |
| stretch | +0.036 |
| struct | -0.037 |
| rvol_tod | +0.022 |
| sess_asia | -0.135 |
| sess_lon | +0.090 |
| intercept | -0.504 |

### B.13 Target (a), H = 20, Test, split by level kind (descriptive, C17; `out/kind_split.md`)

PD = PDH/PDL rows: this is the spec 28.2 "previous-high/low target model" population. SW = rows for the nearest untaken confirmed swing. These are point estimates only, with no CIs. ΔLL % is positive when the first-named model is better.

| Dataset | rows | n | touch rate | LL HEUR0 | LL HEUR1 | LL HEUR2 | LL LR15 | HEUR2 vs HEUR1 % | LR15 vs HEUR2 % |
|---|---|---|---|---|---|---|---|---|---|
| NQL_1h | PD | 4592 | 0.416 | 0.6213 | 0.6120 | 0.5811 | 0.5809 | +5.06 | +0.04 |
| NQL_1h | SW | 6817 | 0.448 | 0.6034 | 0.5976 | 0.5715 | 0.5704 | +4.37 | +0.18 |
| ES_1h | PD | 1610 | 0.490 | 0.6538 | 0.6314 | 0.6326 | 0.6098 | -0.18 | +3.61 |
| ES_1h | SW | 2586 | 0.441 | 0.6453 | 0.6333 | 0.6194 | 0.6045 | +2.18 | +2.41 |
| YM_1h | PD | 1651 | 0.433 | 0.6018 | 0.5942 | 0.5656 | 0.5562 | +4.82 | +1.66 |
| YM_1h | SW | 2520 | 0.444 | 0.6197 | 0.6144 | 0.5825 | 0.5754 | +5.19 | +1.22 |
| RTY_1h | PD | 1658 | 0.429 | 0.6227 | 0.6142 | 0.5917 | 0.5985 | +3.66 | -1.14 |
| RTY_1h | SW | 2563 | 0.448 | 0.6123 | 0.6072 | 0.5806 | 0.5814 | +4.37 | -0.13 |
| CL_1h | PD | 1082 | 0.404 | 0.6111 | 0.6054 | 0.6384 | 0.6313 | -5.45 | +1.11 |
| CL_1h | SW | 1631 | 0.460 | 0.6270 | 0.6215 | 0.6148 | 0.6267 | +1.08 | -1.94 |
| BTC_1h | PD | 11767 | 0.342 | 0.5879 | 0.5756 | 0.5510 | 0.5526 | +4.27 | -0.29 |
| BTC_1h | SW | 17066 | 0.420 | 0.6098 | 0.5991 | 0.5778 | 0.5764 | +3.55 | +0.25 |
| NQL_15m | PD | 4232 | 0.268 | 0.6073 | 0.5609 | 0.5072 | 0.4825 | +9.57 | +4.87 |
| NQL_15m | SW | 14149 | 0.438 | 0.6653 | 0.6343 | 0.5866 | 0.5696 | +7.52 | +2.90 |
| NQL_5m | PD | 1627 | 0.227 | 0.4885 | 0.4793 | 0.4499 | 0.4458 | +6.15 | +0.90 |
| NQL_5m | SW | 14762 | 0.412 | 0.6066 | 0.5967 | 0.5705 | 0.5637 | +4.39 | +1.19 |
| NQ_5m | PD | 622 | 0.344 | 0.5761 | 0.5636 | 0.5312 | 0.5072 | +5.75 | +4.53 |
| NQ_5m | SW | 6710 | 0.420 | 0.6002 | 0.5910 | 0.5716 | 0.5668 | +3.29 | +0.85 |
| ES_5m | PD | 629 | 0.288 | 0.5819 | 0.5602 | 0.5223 | 0.5079 | +6.77 | +2.77 |
| ES_5m | SW | 6838 | 0.425 | 0.6096 | 0.5971 | 0.5781 | 0.5697 | +3.18 | +1.45 |
| YM_5m | PD | 690 | 0.200 | 0.5108 | 0.4926 | 0.4414 | 0.4447 | +10.39 | -0.74 |
| YM_5m | SW | 6792 | 0.450 | 0.6412 | 0.6213 | 0.6030 | 0.5930 | +2.94 | +1.66 |
| RTY_5m | PD | 837 | 0.208 | 0.5108 | 0.4939 | 0.4978 | 0.4901 | -0.79 | +1.54 |
| RTY_5m | SW | 6714 | 0.435 | 0.6102 | 0.6027 | 0.5777 | 0.5700 | +4.15 | +1.33 |

- PD rows: HEUR2 better than HEUR1 on 9/12 datasets (median +4.94 %); LR15 better than HEUR2 on 9/12 (median +1.33 %).
- SW rows: HEUR2 better than HEUR1 on 12/12 datasets (median +3.85 %); LR15 better than HEUR2 on 10/12 (median +1.20 %).

### B.14 Reading the results

**(a) Liquidity touch within H bars.**
1. **The engine's raw PoT is over-confident.** HEUR0 (`f_pot` with mu = 0) has a median Test calibration slope of 0.71,
   and the slope is in [0.8, 1.25] on 0 of 12 datasets. A two-parameter Platt recalibration (HEUR1) fixes most of this:
   slope 0.93, in range on 10 of 12. HEUR0 is 1.64 % worse in log loss than HEUR1 (median), and worse on all 12 datasets.
   *(R10.7 scope: HEUR0 is `f_pot` with mu = 0, i.e. the engine's "Analytic" PoT with Drift Weight 0, and the analytic
   prior inside `f_potBase`. The PoT that DOL Engine v2 shows by default is the "Empirical" model, which blends an
   on-chart empirical surface with `f_pot` at drift weight 0.5 and horizon 30 (`baseline_v2.pine` 181-185, 1303-1312;
   that file is the frozen copy `apex/legacy/dol_engine_v2_00a405a.pine`, identical SHA-256).
   That default was not tested here.)*
2. **Most of the gain is not machine learning.** HEUR2 is a 6-parameter logistic: a natural spline in ln(d/ATR), plus
   ln(ATR14/ATR100), plus side. *(R10.7: "6 parameters" counts the slopes. With the intercept it has 7 fitted
   coefficients, plus 5 spline knots set at Dev quantiles of ln(d/ATR); HEUR1's "2 numbers" include its intercept.)* It is the E3 BASE. It beats HEUR1 on 9 of 12 datasets covering 5 instruments (median
   +3.76 %), and on 87 % of the 47 WF folds. It has the best median ECE (0.025). Its gain comes from the shape of
   distance: in ATR units and concave, not the Brownian σ50·√H scaling. That is what E3 and E4 found.
3. **LR15 passes the target rule against HEUR1**, on 8 of 12 datasets covering 5 instruments (median +4.85 %).
   *(R10-1/R10-2, revised by R10.7: 9/12 with 20,000 bootstrap draws; 7/12 (5 instruments) under a HAC t-test and
   under day-level sign-flip randomisation. The A8 bootstrap is liberal on the four 16-day CME 5m Test windows (size
   9-13 % at nominal 5 %) and close to nominal elsewhere (3-8 %). The second pass's lower counts (4-6/12) came from
   2-day exchangeable units, whose smallest attainable p on a 16-day window (2/2^8) cannot pass Holm. Read it as a
   marginal pass of the rule, exactly at the 7/12 threshold under robust tests.)* Its margin over HEUR2 is small and does not hold up:
   - It is +1.26 % on Test (median) and significant after Holm on 3 of 12 datasets (NQL_15m, NQL_5m, ES_5m).
   - It is **−0.32 % over the WF folds** (median), and positive in 45 % of them.
   - The pooled LR15-UNI shows the same picture: 7/12 vs HEUR1, but only 4/12 vs HEUR2 (median +0.72 %).
4. **Flexible learners lose where data is short.**
   - On the CME 1h sets (about 10-15k rows, 1 year) GBM is worse than HEUR1: ES_1h −7.9 %, RTY_1h −8.5 %, CL_1h −16.1 %.
     GBM's median Test calibration slope is 0.73 (in range on 4 of 12).
   - They gain only on the 3-year NQ 1-min-derived sets. On NQL_15m and NQL_5m, LR and GBM also beat HEUR2. There the
     second most important feature after log_d is the hour of day (`hr_sin`, B.6). That is the E3/E4 time-of-day effect.
     E4 says this effect should modulate the probability level, not re-rank targets.
5. **HMM regimes add nothing:** median ΔLL vs HEUR1 is +0.01 %, with 0 of 12 passing. The HMM finds only one persistent
   state (`out/hmm_desc.md`). On every dataset it finds:
   - one persistent "quiet bar" state (self-transition 0.82-0.96, mean dwell 5-27 bars);
   - two "large up bar" / "large down bar" states that last about 2 bars.
   In effect it classifies the last bar. ATR and lvr already carry that information.
6. **Calibration drifts in level from Dev to Test.** Calibration-in-the-large is positive for almost every model on
   almost every dataset (HEUR1 11/12, LR15 11/12, HMM 12/12; median about +0.06 to +0.09 logit). Touches were slightly
   more frequent in Test than the Dev fit expected. That supports E4's shrunk online level shift; it does not support a
   richer model.
7. **Same picture by level kind (B.13).** On PDH/PDL rows (the 28.2 previous-high/low target model) HEUR2 improves on
   HEUR1 by a median 4.94 % (9/12 datasets). LR15 adds a median 1.33 % on top (point estimates, no CIs). On swing
   rows the figures are 3.85 % (12/12) and 1.20 %. Level kind changes the base rate (PD rows are touched less often on
   5m: 0.20-0.34 against 0.41-0.45 for swings). It does not change the ranking of the models.
8. **Sanity check.** The (a) LR and GBM beat their shuffled-label refits on every dataset (B.8), usually by a wide
   margin. CL_1h GBM only just clears it: −0.0991 against a null maximum of −0.0993. So the distance-touch link the
   models learn is real. It is also the link the heuristics already use.

**(b) Direction at H.** No model beats ZERO and TREND on any dataset, at H = 20 or H = 60.
- CLIM, TREND and MOM are within about ±0.5 % of ZERO in median (+0.19 / +0.40 / +0.30 %); per dataset they range
  −3.1 … +1.7 % (ES_1h about −3 % for all three: its Dev up-share was 0.58, its Test up-share 0.475). *(R10-3 wording
  correction; the earlier text said "all within about ±1 %".)*
- Every ML model except the HMM (+0.17 %, it stays at the base rate) is **worse than a coin flip** in median log
  loss: GBM −11.3 %, LR −6.2 %, TREE −4.3 %, LR15 −2.9 %, KNN −1.4 % (H = 20). The median Test calibration slopes of LR, TREE, GBM, KNN and LR15 are −0.06 to 0.06 (HMM 0.60),
  so their p̂ carries no directional information.
- On 10 of 12 datasets (all except RTY_1h and NQL_5m) the real LR and/or GBM score **below** their own shuffled-label
  null band (B.8). They fit Dev-period patterns that reversed in Test. *(R10-4: with 5 null draws, "below the band"
  happens by chance with probability 1/6 per learner and dataset; the 10/12 count is collectively far above chance, but
  the "reversed patterns" reading is an interpretation, not a test.)*
- The fitted MOM coefficient is about 0, with mixed signs (−0.16 … +0.06). Neither momentum nor mean reversion holds
  at these horizons.
- This confirms E1 (zero drift) and E9 (momentum features are redundant and non-predictive).

**(c) DOL-onset setup proxy after costs.**
- **TAKE-ALL.** Gross R per trade is positive on 7 of 12 datasets, but net R is negative on 9 of 12. Costs run from
  0.012 ATR (NQL_1h) to 0.207 ATR (BTC) per trade. Against NO-TRADE (net 0), the net CI lies wholly below 0 on
  NQL_1h (−0.278) and BTC_1h (−0.157). The three positive nets (CL_1h +0.297, YM_5m +0.046, NQ_5m +0.013) all have CIs that include 0.
  - The non-overlapping version agrees: it is negative on 10 of 12.
- **Rule baselines (28.2).** HEUR-F (trend agreement) beats TAKE-ALL on 5 of 12 datasets. MOM-F does so on 1 of 12 and
  MR-F (pullback) on 8 of 12. None has a CI lower bound above 0. The best rule-baseline DSR is 0.70 (YM_5m MR-F).
- **No ML filter passes the (c) rule on any dataset**, for any of the 6 models and either filter.
  - Of the 144 ML-filter variants, 81 have net > 0. That is expected when a filter trims a slightly negative base.
  - 8 have a net CI lower bound > 0: RTY_5m 4, CL_1h 3, RTY_1h 1.
  - 19 beat random same-size subsets at p < 0.05. Variants on one dataset share trades, so these counts are not
    independent.
  - The best DSR is 0.92 (CL_1h TREE≥q, 66 trades). *(R10-5: on 16-day windows the A8 bootstrap rejects a true null
    about 14-17 % of the time at nominal 5 %, and about 11 % on CL_1h, so these CI-lower-bound > 0 counts are
    inflated.)* The cluster on RTY_5m (TREE and GBM) comes from a 16-day Test
    month, and NQ_5m, ES_5m and YM_5m do not replicate it.
  - The WF PBO is 0.00-0.80. The IS→OOS rank slope is negative on every dataset. The DOL-onset proxy is not worth
    filtering. This matches E2 and E16.

**Ablation and importance (27.3).**
- No feature group passes the "contributes" rule (≥ 7 of 12) for any target.
- For (a), the groups that help on some datasets are:
  - LIQUIDITY: 4/12 for both LR and GBM. It holds the distance shape, the opposite-side distance and the path counts.
  - VOLATILITY: 2/12 (LR), 4/12 (GBM).
  - CONTEXT (session/hour): 3/12 (LR), 2/12 (GBM).
- STRUCTURE, TREND, MOMENTUM and VOLUME contribute on 0-1 of 12. Removing them makes the combined model no worse.
- In permutation importance, log_d dominates (median 198 milli-nats for LR, 188 for GBM). Every other single feature is
  below 15. *(R10-9 wording: the earlier text said "≈ 190-200".)*
  The ranking of the minor features is unstable: the mean Spearman across WF folds is 0.39 (LR) and 0.21 (GBM), and
  across datasets 0.26 / 0.16.
- For (b) and (c), no group's median drop-X contribution exceeds +0.0011 nats, and every LR median is negative (down to
  −0.0183 nats for LIQUIDITY in (b)): dropping the group helps LR. *(R10-8 correction: the earlier text said "within
  ±0.0011 nats", which holds only for the (c) GBM medians.)* The GBM
  importance rankings are noise (Spearman 0.00-0.07).

**Why the one near-candidate failed (descriptive, `out/lr15_diag.md`).**
- The (a) LR15 fails sign stability on 5 of 12 datasets: NQL_1h, ES_1h, YM_1h, CL_1h, RTY_5m.
- On NQL_1h, CL_1h and RTY_5m the unstable coefficient is `hz`. On Dev it correlates −0.83 … −0.92 with `log_d`, and
  the two trade weight between fits. In the pooled fit, `hz` even enters with a negative sign (−0.22 next to log_d
  −1.17). Given the ATR distance, the Brownian PoT adds nothing usable.
- The other flips are small terms (`rvr`, `sess_asia`, `is_pd`, `side`, `struct`, `rvol_tod`, `path_stack`). Their
  wf2 coefficient (the shortest training window) has a different sign or is several times larger.
- The pooled model's weight sits on log_d (−1.17), lvr (−0.29), hz (−0.22), sess_asia (−0.14), path_fvg (−0.10) and
  sess_lon (+0.09). Every other standardised coefficient is ≤ 0.07 in absolute value.
- In short, the deployable content of LR15 is HEUR2 plus a session term. This explains the failure; it does not
  overturn it. Section A's rule stands.


## C. Deviations from the pre-registration

Section A is unchanged: its SHA-256 still equals the value stored in `out/prereg.sha256` (`7f16dbe0…fde70ff`,
2026-11-28T06:21:32Z), re-checked on resume. The first attempt was interrupted after writing section A and the code,
before any outcome run. On resume (2026-11-28 ~20:20 UTC) the code was re-read against section A, the prefix
(no-lookahead) test was re-run (`test_causal.py ES_1h 3000`: 0 mismatches over 36 features and the 4 candidate-level
arrays), and the changes below were made. C1-C3 were made **before any outcome had been computed**; C4-C8 are
analysis conventions fixed while writing `e15analyze.py`/`e15report.py`, before the full results existed. *(Correction
made on the 2026-11-30 resume: the outcomes seen at that point were those of ES_1h **and RTY_1h**, not ES_1h alone.
The pipeline check of 2026-11-29 07:34 UTC wrote an `analysis.pkl` holding exactly those two datasets. `e15supp.py`
(07:34) and the final edit of `e15report.py` (07:45) are later than that check, so C9 and C10 were written with those
two datasets' outcomes visible. Neither touches a model, a feature, a split or a pass threshold.)*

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
  before a roll, because the price level moves by a constant. *(R10.2 measured it with exact as-of features and refits:
  only rvr and atrz change. LR15's Test ΔLL vs HEUR1 moves by less than 0.01 percentage points on ES_1h and CL_1h;
  LR on CL_1h, which has the largest roll gaps, moves from −7.39 % to −6.80 %. No verdict changes.)*
- **C9 (descriptive supplement): `e15supp.py`** writes `out/supp.md`: S1 median Test metrics per model, S2 per-dataset
  ΔLL with CIs for (a), S3 Brier skill scores, S4 gross / cost / net per trade and max drawdown for (c), S5 variant
  bookkeeping. No decision rule reads it.
- **C10 (rule detail): "LR15-UNI also beats the benchmark" for (c).** A9 does not define it for a trading target. The
  report uses the (c) value rule of A9 (n ≥ 30, net > 0 with CI lower bound > 0, above TAKE-ALL and HEUR-F, CI of the
  difference vs TAKE-ALL > 0) **without the DSR term**, because no DSR is computed for the pooled fit. That is lenient.
  Either filter counts (UNI p̂ > 0.5, or p̂ ≥ the pooled-Dev 2/3 quantile).
- **C11 (rule detail): the HMM route to deployment.** A9 allows the HMM per-regime logistic as a candidate. Its states
  are fitted per dataset, so it has no pooled (UNI) analogue. `e15report.py` reports the HMM route as "target rule AND
  sign-stable AND slope in range" and does not require a UNI fit for it. It would be flagged for review if it passed.
- **C12 (resume, 2026-11-30): interrupted runs.** The 2026-11-29 run was stopped by the usage limit while ES_5m, YM_5m
  and YM_1h were being processed (`out/log_q1_attempt1.txt`, `log_q2_attempt1.txt`, `log_q3_attempt1.txt`). On resume
  the code was re-read, the SHA-256 of section A was re-checked (unchanged), and the three datasets were re-run with the
  **unchanged** runner (`out/log_r1.txt`..`log_r3.txt`; code hashes in section B.0). The other nine `run_*.pkl` files
  are from 2026-11-29 and were not re-run. Their permutation-importance draws come from the original process order (C8).
  While the three runs were going, the frozen analysis chain (`e15analyze.py`, `e15report.py`, `e15supp.py`) was run
  once on the nine finished datasets as a pipeline check. Its output was kept in the scratchpad and is not reported.
  No analysis code was changed afterwards. The only additions are the descriptive scripts of C13, C15 and C17.
- **C13 (descriptive supplement): `e15hmmdesc.py`** describes the final-fit HMM states (`out/hmm_desc.md`). It refits
  the final HMM with the runner's own deterministic function and checks that the stored parameters are reproduced. No
  decision reads it.
- **C14 (extra check, not a change):** the prefix (no-lookahead) test was also run on NQ_5m (m = 4,000), BTC_1h
  (m = 5,000) and CL_1h (m = 3,000). There were 0 mismatches over the 36 features and the candidate-level arrays, as on
  ES_1h.
- **C15 (descriptive supplement): `e15lr15diag.py`** writes `out/lr15_diag.md`. For (a) H = 20 it lists the
  coefficients that failed the A9 sign rule, the Dev correlation of hz with log_d, and the pooled LR15-UNI coefficients.
  It was written after the verdict was known, to explain it. No decision reads it.
- **C16 (reproducibility note, not a change).** `e15analyze.py` gives each fold's bootstrap a sequential seed in
  dataset order. Adding the three resumed datasets therefore moved the seeds, and so the CIs and p-values, of every
  dataset after YM_1h in the list. The 9-dataset pipeline check (C12) and the final 12-dataset analysis differ only
  in this way and in the Holm family size (9 vs 12). The point estimates are identical.
- **C17 (descriptive supplement): `e15kind.py`** writes `out/kind_split.md`: the (a) Test log losses split into
  PDH/PDL rows and swing rows (B.13). It was added on 2026-11-30, after the verdicts. It fills the 28.2
  "previous-high/low target model" comparison that C1 assigned to the PDH/PDL rows of (a) but that no table showed.
  No decision reads it.

## D. Conclusions, deployment decision and design implications

### D1. Answer to the question

Does machine learning beat simple heuristics out of sample? **Only against a weak heuristic, and only for the touch
target. Never for direction or for the setup.**

- **(a) Touch within H bars.**
  - A 15-feature logistic (LR15) beats the engine's recalibrated driftless PoT (HEUR1) on 8 of 12 datasets. *(R10-2,
    revised by R10.7: the point estimates favour LR15 on 11/12. The significance count is 7/12 (5 instruments) under
    a HAC t-test and under day-level sign-flip randomisation, exactly the threshold, and 8-9/12 under the A8
    bootstrap, which is liberal on the four 16-day Test windows. It is a marginal pass. The second pass's 4-6/12 came
    from 2-day exchangeable units that cannot reach Holm significance on 16-day windows.)*
  - It does **not** beat HEUR2, a 6-parameter heuristic (distance spline + ln(ATR14/ATR100) + side): 3 of 12 on Test,
    and −0.32 % median over the walk-forward folds.
  - GBM, kNN, the depth-3 tree, the full 50-feature logistic and the HMM per-regime recalibration do worse than LR15,
    and worse than HEUR2.
- **(b) Direction at 20 / 60 bars.** Nothing beats a coin flip and a trend rule. Every ML model except the HMM is worse
  than a coin flip. On 10 of 12 datasets LR and/or GBM score below their own shuffled-label null.
- **(c) Setup proxy after costs.** No ML filter makes the DOL-onset proxy pay after costs on any dataset. The proxy
  loses after costs on 9 of 12 datasets.

This matches the prior stated in A0, except on one point. The touch-model gain over HEUR1 (median +4.85 %) is larger
than the < 1 % expected. The reason is that HEUR1 inherits the Brownian σ50·√H distance scaling. A better distance
shape, which is not ML, recovers almost all of that gain.

### D2. Deployment decision (A9)

**No ML model is justified for deployment in Pine. `deploy_candidate.json` was not written** (`out/deploy_decision.json`).
- **(a) LR15** passes three of the four conditions:
  - the target rule: 8/12 datasets, 5 instruments;
  - the calibration slope: in [0.8, 1.25] on 11/12;
  - the pooled LR15-UNI: beats HEUR1 on 7/12, 5 instruments.
- It **fails coefficient sign stability**: 7 of 12 datasets, against ≥ 8 required.
- This is a near miss on the rule, but the miss is not what decides the matter. Had LR15 passed, its value over the
  6-parameter HEUR2 would still have been +1.26 % on Test and −0.32 % in walk-forward. That is not worth 15 Pine
  features: the 500-bar normalisers, the per-clock-time volume history and the level-path scans.
- **(b) and (c)** fail every condition except the HMM sign-stability check. The HMM logistic on [π1, π2] is stable
  because its predictions stay near the base rate (median ΔLL vs ZERO at H = 20: HMM +0.17 %, CLIM +0.19 %).

Spec 18.2 wording for the product: APEX contains **no machine-learning model and no on-chart learner**. Its
probabilities come from fixed, offline-fitted heuristic formulas, labelled "Draw Score" until the E4 live-calibration
criteria are met.

### D3. Design implications (for APEX_FORECASTING_SPECIFICATION / APEX_DOL_SPECIFICATION / the feature registry)

1. **Do not show the raw driftless PoT as a probability.** HEUR0 (`f_pot`, mu = 0) is over-confident on every dataset:
   calibration slope 0.51-0.73, in range on 0 of 12. Use at least a frozen Platt map per asset class and timeframe
   (HEUR1: 2 numbers). Better still, use the E3/E4 surface: a spline in ln(d/ATR) plus the volatility state
   (HEUR2-type). Here it beat HEUR1 on 9 of 12 datasets and 5 instruments, with median ECE 0.025. This is a fitted
   heuristic, not ML, and it is what E4 already specifies (an empirical first-passage surface per asset class).
   *(R10.3/R10.7: the 9/12 holds under a HAC t-test (9/12) and under day-level sign-flip randomisation (8/12). The
   second pass's size-calibrated 4/12 was a resolution floor of 2-day units on the 16-day windows (R10.7). The
   recommendation also rests on consistency:*
   - *HEUR2 is better than HEUR1 by point estimate on 11/12 datasets and in 87 % of the 47 WF folds;*
   - *a single pooled HEUR2 surface is better than HEUR1 on 12/12 Test sets;*
   - *its calibration slope is in range on 12/12.*
   *Its functional form was chosen from E3 results whose OOS period contains this Test (R10.2), so the fresh-data
   test of item 3 is needed before its coefficients are frozen. Its coefficients also belong to a label horizon: E15
   fitted H = 20 and H = 60 bars only, while the engine's PoT horizon defaults to 30 bars. A frozen surface has to be
   fitted and checked at each horizon it is shown for (R10.7).)*
2. **Keep the probability level adaptive.** Test calibration-in-the-large is positive for nearly every model and
   dataset (≈ +0.06 to +0.09 logit). The E4 shrunk online level shift (m = 50, cohort-delayed) is the right tool. A
   richer model is not.
3. **Time of day is the only extra term with a recurring signal**, and only on long intraday histories (NQ 15m/5m). It
   belongs in the probability level, as in E3/E4, not in target ranking. A pre-registered follow-up could test it:
   HEUR2 + session, with hz dropped because it is collinear with log_d (r ≈ −0.9), frozen coefficients per asset class,
   and fresh data as Test (CME after 2026-04-15, BTC after 2025-01-07). It is **not** deployable on this evidence.
4. **Give zero predictive weight to STRUCTURE, TREND, MOMENTUM and VOLUME features** for touch probability, direction
   and setup filtering. Each contributes on 0-1 of 12 datasets, and their importance ranks do not repeat. Keep them as
   display labels and reason codes, consistent with E3, E7, E9 and E10.
5. **The bias table and any "direction" output are descriptive state, not forecasts.** No feature set predicts the
   sign of the 20- or 60-bar return, and ML fits make it worse (E1, E9). The path stays zero-drift with calibrated bands
   (E1, E17).
6. **No setup filter, ML or rule-based, is justified for the DOL-onset proxy** (E2, E16). The cost-to-risk gate of E12
   is the only trading-side gate supported by evidence.
7. **The HMM is not a regime engine.** On every dataset it splits bars into "quiet" and "single large bar" states. The
   E4 ATR-percentile regime with hysteresis stays the regime source.

### D4. Limits of this study

- The CME 1h/5m Test windows are short: about 68 session days for 1h and 16 for 5m. Most CME rejections are
  low-power. The decisive (a) comparisons rely on the long NQ 2022-25 and BTC 2016-25 sets. *(R10-5, revised by
  R10.7: on the 16-day windows the A8 day-block bootstrap rejects a true null in about 9-15 % of simulated nulls at
  nominal 5 % (day-level sign-flip null; the first pass's 14-17 % and the second pass's 9-21 % both used fixed 2-day
  pairs), so CME 5m passes are weak evidence. Three of LR15's eight (a) passes vs HEUR1 are on those windows; two
  of them, ES_5m and RTY_5m, also pass the HAC and day-level randomisation tests.)*
- Dataset periods overlap across instruments. The 12 datasets are therefore not 12 independent experiments, and the
  "≥ 7 of 12" counts overstate independent evidence. The CME 5m sets share one quarter.
- *(R10.3, revised by R10.7)* The A8 percentile day-block bootstrap is liberal on short windows. Under a day-level
  sign-flip null its size at nominal 5 % is 3-10 % on the long and CME 1h sets and 9-15 % on the 16-day sets, over
  the three (a) comparisons (300 replicates, Monte Carlo SE about 1.3 points). The first two passes (second pass:
  3.6-20.6 %) used a fixed 2-day-pair null, which inflates the rejection rate of a moving-block test. The positive
  per-dataset verdicts in B.2 are therefore somewhat optimistic, most of all on the 5m sets: LR15 vs HEUR1 drops
  from 8/12 to 7/12 under HAC or day-level randomisation tests. The null verdicts are not affected.
- *(R10.2)* The Test windows are not fresh with respect to the project's design choices. E3 used the same source files
  (CME 1h and 5m, BTC 1h, and the NQ 1-min file resampled to 5m) with OOS = the last 40 % of days. That OOS period
  covers the period of every E15 Test window. HEUR2's functional form and the LR15 feature lists
  were chosen after E3, E4 and E9 results had been seen. Coefficients are refitted on E15 Dev, so only the choice of
  form is affected. That choice favours HEUR2 and the LR15 inputs.
- *(R10.3)* Holm is applied across datasets within each model. Six ML models (and HEUR2) are each tested against
  HEUR1 with no correction across models. LR15 was pre-designated as the deployment candidate, so A9 is unaffected,
  but "some ML model beats HEUR1" carries extra multiplicity.
- The (c) setup is one proxy (the E2 C3 DOL_DIR onset, 12-bar hold). Other setups are E16's subject.
- Only fixed hyperparameters were used, by design (A2). A tuned GBM could do better in-sample. The WF evidence
  (GBM median −1.5 % vs HEUR1 for (a), −9 % vs ZERO for (b)) shows the problem is not under-fitting.
- Not tested: random forests, CatBoost/XGBoost, SVM, neural or sequence models (LSTM, TCN, transformers) and RL. The
  theory of the spec 18 list belongs to the K3 knowledge-base track (`APEX_KNOWLEDGE_BASE/19_MACHINE_LEARNING/`, in
  progress). With 2-3 effective signal dimensions (E9) and the losses of the flexible learners here, there is no
  evidence-based reason to expect them to pass where GBM and kNN fail. That is an inference, not a result.

## Red-team verification (R10)

**Verifier:** R10 red team. **Verdict: CONFIRMED WITH CORRECTIONS.**

**Passes.**
- **First pass (2026-11-30 / 12-01).**
  - Scripts `r10/r1_*.py` … `r10/r10_size.py`; outputs in `out/r10/` and `out/r10/v2/`.
  - It added the inline notes R10-1 … R10-9 but was cut off before writing this section.
- **Second pass (2026-12-03, this section).**
  - Scripts `r10/r10b_*.py`, `r10/rerun_to.py` and `r10/chain_rerun.py`; outputs in `out/r10/r10b/`.
  - It did not take the first pass on trust: it read the first pass's scripts, re-derived the key numbers with its
    own code, and added the checks marked *new*.
- **Third pass (2026-12-04, R10.7).**
  - Scripts `r10/r10c_*.py`; outputs in `out/r10/r10c/`.
  - It took neither the author nor the first two passes on trust. It recomputed the headline numbers with its own
    code, extended the brute-force label check to the six datasets not yet covered, tested the LR15 sign-stability
    verdict for solver sensitivity, and re-examined the second pass's size and size-correction method. It revised
    R10.3, R10.4 and R10.6 where that method was found wanting (marked "revised by R10.7").
- Nothing in the frozen chain (`e15data`/`e15feat`/`e15models`/`e15run`/`e15analyze`/`e15report`/`e15supp`/`e15deploy`)
  was changed. B.1-B.10 remain the pre-registered record. Corrections are made as marked notes in the text and here.

### R10.1 What was reproduced

| # | Check | How | Result |
|---|---|---|---|
| 1 | Pre-registration integrity | SHA-256 of section A; `out/prereg_frozen.md`; git history | Hash `7f16dbe0…fde70ff` reproduced. Section A is byte-identical to `prereg_frozen.md`. Commit `7ba2f32` (2026-11-28 20:13 UTC, before any run) already holds the same section A with an empty section B. *New:* between that commit and the run code, the only change to `e15data`/`e15feat`/`e15models`/`e15run` is the disclosed C1 MOM/MR baselines. No feature, model, hyperparameter or split changed. All 10 code hashes equal B.0. |
| 2 | Runner reproducibility | Frozen `e15run` re-run from scratch, compared with the stored `run_*.pkl` | RTY_1h (first pass), ES_5m (comparison re-done) and *new* YM_1h are bit-exact (max \|Δ\| = 0) for every prediction, coefficient, permutation importance, shuffled-label refit and HMM parameter. *New:* refits of HEUR1/HEUR2/LR15/LR on ES_1h and CL_1h reproduce the stored Test predictions exactly. The pooled LR15-UNI refit reproduces the stored per-dataset Test log loss exactly. |
| 3 | Analysis chain | *New:* `e15analyze` → `e15report` → `e15supp` re-executed unchanged on the stored run files (`r10/chain_rerun.py`) | `tables.md` and `supp.md` are byte-identical. `verdicts.json` has 0 differences in any count, boolean or label; the largest float difference is 6e-13 relative, in the pooled fit. Every B table is the frozen code's output. |
| 4 | Labels and events | *New:* brute force written from the A3-A4 text (`r10b_indep.py`; it does not import `e15feat`), on contiguous 300-bar Test stretches of ES_1h, RTY_5m, NQL_1h, BTC_1h, CL_1h and NQL_15m. It checks completeness, not only existing rows. | (a): 3,687 candidate rows. The (t, kind) sets are identical (0 missing, 0 extra), with 0 label mismatches, HEUR0 within 3e-14 and log_d within about 1e-15. (c): 262 DOL onsets, identical sets and identical sides. This covers the PDH/PWH/swing untaken logic, the 500-bar life and the 0.33 threshold. The first pass sampled 1,500 existing (a) rows on 4 other datasets: 0 mismatches. |
| 5 | Costs | *New:* every one of the 71,631 (c) rows of all 12 datasets, from raw opens, with the A4 cost table typed in by hand | 0 mismatches in gross, cost, net or y (max \|Δcost\| 3e-15). The Test cost per trade runs from 0.0124 (NQL_1h) to 0.2072 ATR (BTC_1h), as B.14 states. |
| 6 | Splits, purge, embargo | First pass: assertions on every dataset and fold; second pass: code read | Dev label windows end before T0. Test has t ≥ T0 + H. Each WF validation block k has B_k + H ≤ t and t + H < B_{k+1}. (c) uses Hlab = 13. Bars are never shuffled. |
| 7 | Headline medians and counts | First pass: own log loss; second pass: the chain re-execution (#3) | All medians and counts in the header, B.2-B.10 and D1-D2 are reproduced. |
| 8 | Sign stability (A9, C5) | *New:* own implementation (`r10b_stats.py` §1) | 7/12 datasets stable, with the same unstable coefficients as B.7. 8 are required, so the rule fails. |
| 9 | DSR | *New:* recomputed from Bailey & López de Prado (2014), N = 16 per dataset | Identical to B.4: best CL_1h TREE≥q 0.916, RTY_5m GBM≥q 0.836, ES_1h LR≥q 0.734. 0 of 144 ML-filter variants reach 0.95. |
| 10 | Pooled HEUR2 surface (D3.1) | *New:* own pooled fit (`r10b_misc.py`) | Median +0.25 % vs per-dataset HEUR2 (range −2.82 … +2.14). Better than HEUR1 on 12/12 Test sets (median +3.72 %). Test calibration slope median 1.02, in [0.8, 1.25] on 12/12. The first pass's time-clean version gives −0.02 %. |
| 11 | Inline notes R10-3, R10-4, R10-8, R10-9 | Recomputed from the B tables | They hold. CLIM/TREND/MOM medians are +0.19/+0.40/+0.30 % with range −3.11 … +1.69 %. 10/12 datasets have LR or GBM below the (b) shuffled band. Every (b) and (c) LR drop-X median is negative, and the largest GBM median is +0.0011. log_d is 197.6 / 187.6 milli-nats, with every other feature below 15. |

### R10.2 Leakage and overfitting hunt

- **Code read** (`e15feat`, `e15run`, `e15models`, `e15analyze`). Everything is causal:
  - pivots are used from i + 5; PDH/PDL from the first bar of the new session day;
  - HTF values come from the previous completed HTF bar (`gid − 1`);
  - `atrz` uses `shift(1)`; `n(x)` is a rolling RMS; `rvol_tod` is shifted per clock time;
  - label windows are t+1..t+H.

  Everything fitted comes from the training rows only: standardisation, median imputation, HEUR2 knots, the KNN
  window, the (c) 2/3-quantile, and the HMM's parameters and scaling. HMM probabilities are forward-filtered.
- **Prefix (no-lookahead) test.**
  - All 12 datasets pass with cuts at m ≈ 3,000-5,000 (the author and the first pass).
  - *New:* cuts inside the Test period (m = T0 + 300 and m = n − 50) on ES_1h, CL_1h, RTY_5m and NQL_15m.
  - Result: 0 mismatches over all 36 features and 16 aux arrays (including `cand_av` → `log_age`), every column of the
    (a) rows whose label window ends before m, and the HMM filtered probabilities.
- **Panama roll adjustment** (C "known approximation"). *New, measured* in `r10b_panama.py`.
  - Method: exact as-of features at each bar (prices − K_t, where K_t is the sum of the gaps of rolls after t); the
    (a) rows were rebuilt, and HEUR1/HEUR2/LR15/LR refitted.
  - Only rvr and atrz change.
  - ES_1h (4 rolls, gaps 0.7 % of price): LR15 ΔLL vs HEUR1 is +4.116 % both ways; LR goes from −0.744 % to −0.743 %.
  - CL_1h (5 rolls, gaps 3.7 %): LR15 goes from −2.192 % to −2.184 %; LR from −7.39 % to −6.80 %.
  - HEUR1 and HEUR2 are unaffected.
  - Not testable: NQL (vendor back-adjusted, gaps unknown) and BTC (spot, no rolls). The effect is negligible.
- **Pooled LR15-UNI with overlapping periods.** The first pass's time-clean refits (`v2/r9_timeclean_a20.txt`) give
  7/12 vs HEUR1 either way.
- **Overfitting.**
  - No hyperparameter search: A6's values are unchanged since the pre-registration commit (#1).
  - The Test set was not used for tuning. It was scored more than once only by the disclosed frozen-code pipeline
    checks (C3, C12), which changed no model, feature, split or threshold.
  - The LR15 feature lists are in the hashed section A.
- **Cross-experiment reuse** (*new*; not leakage inside E15, but a design-level selection effect).
  - E3 used the same source files with OOS = the last 40 % of days, which covers every E15 Test period.
  - HEUR2's form and the LR15 inputs were chosen after E3, E4 and E9 results were seen.
  - Coefficients are refitted on E15 Dev, so only the choice of form is affected. That choice favours HEUR2. Added
    to D4.

### R10.3 Statistics

- **Monte Carlo error of B = 1,000.** *New:* own non-circular moving-block bootstrap with B = 20,000 (`r10b_stats.py` §3).

  | Horizon | Comparison | Passes | Note |
  |---|---|---|---|
  | H = 20 | LR15 vs HEUR1 | 9/12 | ES_1h joins at Holm p 0.048 |
  | H = 20 | HEUR2 vs HEUR1 | 9/12 | |
  | H = 20 | LR15 vs HEUR2 | 3/12 | |
  | H = 60 | LR15 vs HEUR1 | 6/12 | NQL_1h Holm p 0.057 |

  This confirms R10-1: the secondary H = 60 pass is Monte Carlo noise. The first pass found the same, with 3 seeds.
- **Size of the A8 test.** *New numbers:* exchangeable null (random sign per day block of the per-day loss-difference
  sums), 500 replicates. *(Revised by R10.7: the "day block" here is a fixed, non-overlapping 2-day pair. That null
  inflates the rejection rate of a moving-block test. Under day-level sign flips the size is 3-10 % on the long and
  1h sets and 9-15 % on the 16-day sets.)*
  - Rejection rate at nominal 5 %, over the three (a) comparisons (Monte Carlo SE about 1 point; `stats.txt`):

    | Sets | Range | LR15 vs HEUR1 |
    |---|---|---|
    | Long sets (NQL_1h, BTC_1h, NQL_15m, NQL_5m) | 5.6-7.8 % | 7.2-7.8 % |
    | CME 1h sets | 3.6-12.0 % | 6.8-10.2 %, CL_1h the highest |
    | 16-day CME 5m sets | 9.0-20.6 % | 9.0-18.0 % |
  - The first pass found 14-17 % for the 5m sets (centred null) and 11 % for CL_1h. *(R10.7: it too flipped fixed
    2-day pairs, of the centred sums; `r10/r10_size.py`.)*
  - The percentile day-block bootstrap is therefore anti-conservative in nearly every case, most of all on short
    windows. The two exceptions are LR15 vs HEUR2 on YM_1h and RTY_1h, at 3.6 % and 4.4 %, within Monte Carlo error
    of 5 %. Its tails are too thin: on BTC_1h, 2 % of null replicates already give p = 0.
- **Size-correct pass counts, (a) H = 20, Holm across the 12 datasets.** *New:* calibrated on the bootstrap z against
  the same null. *(Revised by R10.7: with 2-day units a 16-day window has 8 units, so the smallest attainable
  two-sided p is 2/2^8 = 0.0078. With 500 replicates the floor is 1/501 elsewhere. A 5m dataset can then pass Holm
  across 12 only if at least six other datasets have smaller p-values (6 × 0.0078 = 0.047), and none did. Under a HAC t-test and day-level sign-flip randomisation the counts are LR15 vs HEUR1 7/12,
  HEUR2 vs HEUR1 8-9/12, LR15 vs HEUR2 3/12 and LR15-UNI vs HEUR1 7/12.)*

  | Comparison | Passes | Instruments | Datasets |
  |---|---|---|---|
  | LR15 vs HEUR1 | 4/12 | 3 | YM_1h, BTC_1h, NQL_15m, NQL_5m |
  | HEUR2 vs HEUR1 | 4/12 | 2 | NQL_1h, BTC_1h, NQL_15m, NQL_5m |
  | LR15 vs HEUR2 | 2/12 | 1 | NQL_15m, NQL_5m |
  | LR15-UNI vs HEUR1 | 3/12 | 2 | BTC_1h, NQL_15m, NQL_5m |

  The first pass, for LR15 vs HEUR1: block t-test 6/12, sign-flip randomisation 5/12.
- **Reading.**
  - The (a) "LR15 beats HEUR1" verdict (8/12) is a pass of the pre-registered procedure. Under size-correct tests it
    is 4-6/12, below the 7 required, so it is not robust. *(Revised by R10.7: 7/12 under HAC and day-level
    randomisation, a marginal pass.)*
  - The same is true of HEUR2's 9/12. *(Revised by R10.7: 8-9/12 under those tests.)*
  - The direction is not in doubt: LR15 and HEUR2 are each better than HEUR1 by point estimate on 11/12 datasets, in
    70 % / 87 % of WF folds respectively.
  - What fails is per-dataset significance on short, dependent Test windows.
- **Multiplicity across models** (*new*, D4). Holm is applied within each model across datasets. Six ML models and
  HEUR2 are each tested against HEUR1, with no correction across models. A9 is unaffected because LR15 was
  pre-designated.
- **HEUR0 clip check (R10-7, first pass).** Capping HEUR0 at 0.95 changes its Test log loss by at most 0.024 % of HEUR1's.
  The slope finding (0.51-0.73) is not an artefact of the 0.995 clip.

### R10.4 Deployment and Pine

- **No deployment candidate.** `deploy_candidate.json` does not exist. `out/deploy_decision.json` records that the A9
  rule failed for (a), (b) and (c). That is correct, and it is robust:
  - (a) LR15 fails sign stability (7/12, independently recomputed; R10.7: the same 7/12 with a fully converged
    Newton solver).
  - Under size-correct inference it would also fail the target-rule leg (4-6/12) and the LR15-UNI leg (3/12).
    *(Revised by R10.7: under HAC and day-level randomisation both legs pass at exactly 7/12. The deployment
    decision rests on sign stability and on LR15's margin of about 1 % over HEUR2, as the author wrote in D2.)*
  - (b) and (c) fail every leg.
- **The no-ML statement** in D2 (spec 18.2) is consistent with the evidence.
- **D3.1's HEUR2-type surface is feasible in Pine.**
  - Inputs: ATR14 and ATR100 via `ta.rma(ta.tr(true), n)`, ln(d/ATR), three restricted-cubic-spline terms with 5 fixed
    knots (plain `math.max(u, 0)^3` arithmetic), lvr and side.
  - That is 7 coefficients plus 5 knots per asset class and timeframe, with no history buffer beyond ATR100.
  - *(R10.7)* The coefficients also depend on the label horizon. E15 fitted H = 20 and H = 60 bars only; the
    engine's PoT horizon input defaults to 30 bars. So one coefficient set is needed per horizon offered, and each
    must be fitted and checked.
  - Its coefficients must come from a frozen pooled fit and pass the fresh-data test of D3.3 before use (see R10.2 on
    reuse). It is labelled "Draw Score" until the E4 calibration criteria are met.

### R10.5 Corrections made to this report

- **First pass, inline:**
  - R10-1: H = 60 LR15 is 6/12 (fails).
  - R10-2: the (a) LR15 pass is fragile.
  - R10-3: the CLIM/TREND/MOM wording.
  - R10-4: the meaning of the shuffled band.
  - R10-5: the bootstrap size on short windows.
  - R10-8: the drop-X wording.
  - R10-9: the log_d importance wording.
  - R10-6 (the bit-exact re-run) and R10-7 (the HEUR0 clip) needed no text change.
- **Second pass:**
  - **Header R10 bullet:** rewritten. It pointed to this section, which did not exist yet.
  - **Answer table, row (a):** R10 note added.
  - **B.14 item 3 and D1:** size-corrected counts (4-6/12) added.
  - **D3.1:** HEUR2's 9/12 is qualified. The recommendation now rests on 11/12 point estimates, 87 % of WF folds, and
    a pooled surface that is better on 12/12 with slope in range on 12/12. A fresh-data condition is added.
  - **Section C "known approximation":** measured.
  - **D4:** three limits added (test size, cross-experiment reuse, multiplicity across models).
- **Third pass (R10.7):**
  - **Header R10 bullet:** Correction 2 revised to a marginal pass (7/12 under robust tests). The HEUR2 counts are
    revised, the engine-PoT scope bullet is added, and the third pass is listed.
  - **Answer table, row (a):** the R10 note revised to "a marginal pass: 7/12 (5 instruments) under HAC and
    day-level randomisation".
  - **B.14 item 1:** scope note. HEUR0 is the analytic driftless PoT; the engine's default "Empirical" PoT (drift
    weight 0.5, horizon 30) was not tested.
  - **B.14 item 2:** HEUR2 has 7 fitted coefficients (6 slopes and an intercept) plus 5 Dev-quantile knots, not
    "6 parameters".
  - **B.14 item 3 and D1:** the second pass's size-corrected 4-6/12 is replaced by the robust counts.
  - **D3.1:** the HEUR2 counts are revised, and a horizon caveat is added (fitted at H = 20 and 60; the engine
    default is 30).
  - **D4:** the bootstrap size limits are revised to the day-level null.
  - **R10.3, R10.4 and R10.6:** revision notes added in place. Second-pass text that was superseded is kept and
    marked, not deleted.
- **Code:** no frozen file was changed. Added verification scripts:
  - `r10/r10b_indep.py`, `r10b_panama.py`, `r10b_prefix.py`, `r10b_stats.py`, `r10b_uni.py`, `r10b_misc.py`;
  - `r10/rerun_to.py` and `r10/chain_rerun.py`;
  - *third pass:* `r10/r10c_core.py`, `r10c_lr15solver.py`, `r10c_infer.py`, `r10c_uni.py` and `r10c_stretch.py`.

### R10.6 Verdict

**CONFIRMED WITH CORRECTIONS.**
- **No leakage** was found, by code reading, by in-Test prefix tests, by independent brute-force labels, events and
  costs, and by a measured Panama effect.
- **Every published table** is the frozen code's exact output.
- **The null results stand:** (b) direction, (c) setup filters after costs, the ablation, and "no model beats HEUR2".
- **The deployment decision stands** (no ML model; no `deploy_candidate.json`), and it no longer hangs on one dataset
  of sign stability. *(Revised by R10.7: under HAC and day-level randomisation the target-rule and LR15-UNI legs pass
  at exactly 7/12. The decision rests on sign stability, 7/12 against 8 and robust to the solver, and on LR15 adding
  only about 1 % over HEUR2.)*
- **Corrected:**
  - the only positive ML verdict, "(a) LR15 beats HEUR1 8/12", passes the pre-registered procedure but not
    size-correct inference (4-6/12); *(revised by R10.7: it is a marginal pass, 7/12 with 5 instruments under HAC and
    day-level randomisation)*
  - HEUR2's 9/12 likewise (4/12 size-calibrated); *(revised by R10.7: 8-9/12)*
  - the H = 60 LR15 pass is Monte Carlo noise (6/12; R10.7: 6/12 under HAC, 4/12 under day-level sign flips);
  - *(R10.7)* "the engine's raw PoT is over-confident" holds for the analytic driftless PoT (HEUR0). The engine's
    default "Empirical" PoT was not tested.
  - *(R10.7)* HEUR2 has 7 fitted coefficients plus 5 knots, not 6 parameters.
- **What the product may claim:**
  - a frozen, recalibrated distance-plus-volatility surface (HEUR2-type) is consistently better calibrated and sharper
    than the raw driftless PoT;
  - no machine-learning model adds dependable value.

### R10.7 Third pass (2026-12-04)

**Scripts and outputs.**
- Scripts in `r10/`; outputs in `out/r10/r10c/`. Each script states its method in its docstring.
- `r10c_core.py` and `r10c_infer.py` use only numpy and scipy on the stored per-row predictions. They import no
  frozen module, no `apexstats` and no earlier R10 script.
- `r10c_lr15solver.py` and `r10c_uni.py` import `e15models.Prep` (training-set imputation and standardisation), and
  `r10c_uni.py` also imports the LR15 column list from `e15feat`. Everything else, including the A2 splits, is
  re-implemented.
- `r10c_stretch.py` reuses the second pass's brute-force checker, `r10b_indep.check_stretch`, which does not import
  `e15feat`, on new Test stretches.

**1. Reproduced with own code** (`core.txt`; numbers as printed, no rounding up).
- **Row totals:** (a) 472,290 rows, Test 120,145; (b) 209,221, Test 53,629; (c) 71,631 onsets, Test 18,058.
- **(a) H = 20 against HEUR1:**
  - Median ΔLL: LR15 +4.85 %, HEUR2 +3.76 %, LR +2.40 %, TREE +2.39 %, KNN +1.20 %, GBM +1.00 %, HMM +0.01 %,
    HEUR0 −1.64 %. HEUR0 is worse on 12/12.
  - Point estimates favour LR15 and HEUR2 on 11/12 each (CL_1h is the exception), and LR15 over HEUR2 on 10/12.
  - Pass counts with an own bootstrap: LR15 8/12 (5 instruments) at B = 1,000 and 9/12 at B = 20,000.
  - HEUR2 vs HEUR1 is **8/12 at B = 1,000 with this seed** (B.2 has 9/12) and 9/12 at B = 20,000. At B = 1,000 a
    count can move by one with the seed; R10.3 already showed this for H = 60.
  - LR15 vs HEUR2: 3/12, median +1.26 %.
- **(a) H = 60:** LR15 vs HEUR1 is 7/12 (4 instruments) at B = 1,000 and 6/12 at B = 20,000. This confirms R10-1.
- **Calibration, (a) H = 20 Test** (own unpenalised Newton fit):

  | Model | Slope, median | Slope range | Slope in [0.8, 1.25] | ECE, median |
  |---|---|---|---|---|
  | HEUR0 | 0.706 | 0.508-0.727 | 0/12 | 0.0512 |
  | HEUR1 | 0.927 | 0.743-1.270 | 10/12 | 0.0396 |
  | HEUR2 | 0.950 | 0.718-1.127 | 10/12 | 0.0249 |
  | LR15 | 0.922 | 0.673-1.161 | 11/12 | 0.0277 |

  LR15's one out-of-range dataset is CL_1h, at 0.673.
- **(b) median ΔLL against ZERO:** GBM −11.34 %, LR −6.23 %, TREE −4.29 %, LR15 −2.88 %, KNN −1.40 %, HMM +0.17 %,
  CLIM +0.19 %, TREND +0.40 %, MOM +0.30 %.
- **(c) TAKE-ALL on Test:** gross > 0 on 7/12 and net < 0 on 9/12. The cost per trade runs from 0.0124 (NQL_1h) to
  0.2072 ATR (BTC_1h).
- **Deployment file:** there is no `deploy_candidate.json` anywhere in the tree. `out/deploy_decision.json` records the
  failure for (a), (b) and (c).

**2. Labels and events: the brute-force check now covers all 12 datasets** (`stretch.txt`).
- The second pass's independent checker was run on contiguous 300-bar Test stretches of the six datasets it had not
  covered: YM_1h and RTY_1h (bars 5,602-5,901), and NQ_5m, ES_5m, YM_5m and NQL_5m.
- **(a):** 3,328 rows in all. Each dataset has 0 missing, 0 extra and 0 label mismatches. HEUR0 agrees within
  2.2e-14, and log_d within 1.3e-15.
- **(c):** 263 onsets: identical sets and identical sides.
- With the second pass's six datasets (R10.1 #4), every dataset now has a brute-force completeness check.

**3. LR15 sign stability does not depend on the solver** (`lr15_solver.txt`).
- **Why test it:** the frozen fit is lbfgs at the default tolerance (1e-4), with UserWarning silenced. hz and log_d
  correlate at about −0.9, so a loosely converged fit could flip a small coefficient.
- **Method:** every LR15 fit (wf2-wf5 and the final fit, on all 12 datasets) was refitted three ways: as frozen;
  with lbfgs at tol 1e-10; and with newton-cholesky at tol 1e-12.
- **Result:**
  - The frozen refit reproduces the stored coefficients to 4.4e-16, after 11-20 iterations.
  - The largest frozen-vs-Newton coefficient difference is 6.0e-3, on BTC_1h.
  - The A9 sign rule gives **7/12 for all three solvers**, with the same unstable coefficients:
    - NQL_1h: hz;
    - ES_1h: rvr and sess_asia;
    - YM_1h: is_pd and side;
    - CL_1h: hz, struct and rvol_tod;
    - RTY_5m: hz and path_stack.
- **Reading:** the sign-stability failure, which decides A9, is a property of the data and not of the optimiser.

**4. Robust inference re-examined** (`infer.txt`, `uni.txt`).
- **The question:** the second pass replaced the pre-registered A8 counts with "size-correct" counts (4-6/12).
  Its null flipped the signs of fixed, non-overlapping 2-day pairs, and its calibrated p had a floor.
- **What is wrong with that method:**
  - The 16-day 5m windows have only 8 such units, so the smallest attainable two-sided p is 2/2^8 = 0.0078. Under
    Holm across 12 datasets, a 5m dataset can pass only if at least six other datasets have smaller p-values
    (6 × 0.0078 = 0.047). No more than five ever did. For ES_5m the exact 2-day sign-flip p is 0.0156 (floor
    0.0078); day-level randomisation gives 0.0003, and HAC gives below 0.0001.
  - A fixed-pair null imposes perfect dependence within each pair, which the data do not show (next bullet). It
    inflates the measured rejection rate of the moving-block test: up to 22 % under fixed pairs (N2), against at
    most 15 % under day-level flips (N1).
  - The lag-1 autocorrelation of the daily linearised contributions is small (−0.2 to +0.3). Lags 2-3 reach −0.5
    only on the 16-day sets, where they are estimated from 16 points. That does not justify pairing days.
- **The alternatives used here:**
  - a HAC (Newey-West Bartlett) t-test on the linearised daily ratio contributions, with Newey-West lags and also
    with L = 5, and a t(n−1) reference;
  - exact or Monte Carlo sign-flip randomisation with 1-day units (and, for comparison, 2-day units);
  - the A8 bootstrap at B = 20,000.

  Holm is applied across the 12 datasets, and a pass is ΔLL > 0 with Holm p < 0.05.

  | (a) Test comparison | A8, B = 20,000 | HAC t (NW lags and L = 5) | Sign flip, 1-day | Sign flip, 2-day |
  |---|---|---|---|---|
  | LR15 vs HEUR1, H = 20 | 9/12 | **7/12** (5 instruments) | **7/12** (5 instruments) | 5/12 (3) |
  | HEUR2 vs HEUR1, H = 20 | 9/12 | 9/12 (5) | 8/12 (5) | 3/12 (2) |
  | LR15 vs HEUR2, H = 20 | 3/12 | 3/12 (2) | 3/12 (2) | 2/12 (1) |
  | LR15-UNI vs HEUR1, H = 20 | 7/12 (B.7) | 7/12 (5) | 7/12 (5) | 3/12 (2) |
  | LR15 vs HEUR1, H = 60 | 6/12 (R10.3) | 6/12 (4) | 4/12 (3) | 3/12 (2) |
  | HEUR2 vs HEUR1, H = 60 | 5/12 (own, `core.txt`) | 5/12 (3) | 4/12 (2) | 3/12 (2) |

  - The LR15 vs HEUR1 HAC and day-flip passes are NQL_1h, YM_1h, BTC_1h, NQL_15m, NQL_5m, ES_5m and RTY_5m.
  - ES_1h (HAC p 0.029), RTY_1h (0.048), NQ_5m (0.013) and YM_5m (0.019) are significant alone but not after Holm.
  - The pooled LR15-UNI refit reproduces B.7 exactly. Its robust passes are BTC_1h, NQL_15m, NQL_5m and the four
    16-day CME 5m datasets.
- **Size of the frozen A8 test**, 300 null replicates per dataset (Monte Carlo SE about 1.3 points at 5 %):

  | Null | Long sets (NQL_1h, BTC_1h, NQL_15m, NQL_5m) | CME 1h sets | 16-day CME 5m sets |
  |---|---|---|---|
  | N1: day-level sign flips, LR15 vs HEUR1 | 4.0-8.3 % | 2.7-7.7 % | 9.3-13.3 % |
  | N1: over all three comparisons | 4.0-8.3 % | 2.7-10.3 % | 9.0-14.7 % |
  | N2: fixed 2-day pairs (the second pass's null), all three | 5.3-12.0 % | 3.0-11.3 % | 10.7-22.0 % |
  | N3: circular 5-day blocks of the centred contributions, all three | 3.7-11.3 % | 1.3-8.3 % | 0.0-14.0 % (erratic) |

  - On the long and 1h sets, A8 is near its nominal size to mildly liberal (2.7-10.3 % under N1).
  - On the 16-day sets it rejects about two to three times too often (9-15 %).
  - The size simulation of the N3 null has its own correction. A first draft re-centred every replicate, which
    forces a zero estimate and a size of 0. It was discarded, and its output is kept as `infer_draft_N3bug.txt`.
- **Reading:**
  - The pre-registered A8 verdict for LR15 vs HEUR1 (8/12 at B = 1,000; 9/12 at B = 20,000) overstates the margin.
  - With a size-appropriate test it is 7/12 with 5 instruments: **exactly at the A8 threshold, so a marginal pass**.
    The second pass's "fails (4-6/12)" is withdrawn. It came from the 2-day resolution floor, not from the data.
  - HEUR2 vs HEUR1 holds at 8-9/12. "No model beats HEUR2" holds under every test (3/12).
  - The H = 60 LR15 result fails under every test.

**5. Consequences for the deployment decision.**
- Under robust inference the A9 target-rule leg (7/12) and the LR15-UNI leg (7/12) both pass, exactly at the
  threshold.
- The calibration leg passes (11/12).
- The sign-stability leg fails: 7/12 against the 8 required, and the same for every solver.
- The decision "no deployment" therefore stands. It rests on one pre-registered leg, which is robust, and on the
  practical point in D2: LR15 adds only about +1.26 % (median) over a 7-coefficient surface (HEUR2) that needs no
  machine learning.

**6. Scope and feasibility notes.**
- **Engine PoT scope.**
  - HEUR0 is `f_pot` with mu = 0, the analytic, driftless PoT.
  - The engine's default PoT is "Empirical": it blends a per-symbol empirical surface into the analytic value, with
    drift weight 0.5 and horizon 30 (`baseline_v2.pine` 181-185, 1303-1312).
  - So E15 shows that the analytic driftless PoT is over-confident (slope 0.51-0.73). It does not show that the PoT
    users see by default is over-confident. B.14 item 1 now says so.
- **Pine feasibility of D3.1.**
  - The surface needs ATR14, ATR100, ln(d/ATR), three restricted-cubic-spline terms (5 knots), lvr and side: 7
    coefficients and 5 knots. All of it is O(1) per level per bar in Pine.
  - The coefficients are per label horizon, so a Pine input that changes the horizon needs one fitted and checked
    coefficient set per allowed value.

**7. Verdict of the third pass.** Still **CONFIRMED WITH CORRECTIONS**.
- **No leakage, cost error, hyperparameter search or use of the Test set for tuning was found.** The brute-force
  label check now covers all 12 datasets.
- **Corrected:**
  - the second pass's own over-correction of the (a) LR15 verdict;
  - the HEUR2 counts under robust tests;
  - the scope of the engine-PoT claim;
  - the HEUR2 parameter count;
  - the horizon dependence of the Pine surface;
  - the B = 1,000 seed sensitivity, which is now disclosed.
- **Unchanged:** the null results for (b) and (c), "no model beats HEUR2", and the decision not to deploy.
