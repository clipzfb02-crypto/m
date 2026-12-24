# E11 · MTF alignment and intermarket · PRE-REGISTRATION (written before any outcome was computed)

Role R7. Written 2026-11-30 after reading data spans, catalog QC and prior work only (KB atlas 14/15 R7-T1..T3, R10 checks,
E3 H3, E7 Q6_HTF, study smt_inter). No outcome of the tests below had been computed when this file was hashed
(`out/prereg_sha256.txt`). Any later change is listed in the report as a deviation.

## 0. Common definitions
- Data: `apexdata.load(id, tf, clean=True)` (drops off-contract, excluded and stale bars). UTC bar-open times.
- Pivots: L = R = 3 on every timeframe. Pivot high at i if H[i] > max H[i-3..i-1] and H[i] >= max H[i+1..i+3];
  usable from the close of bar i+3 (its confirmation bar). Lows mirrored.
- Structure bias (close rule, as E3 A.3 / E7 F3): s_t = +1 if close_t > last confirmed swing high, -1 if close_t < last
  confirmed swing low, else s_{t-1}; 0 before the first break.
- ATR: Wilder 14 on the chart timeframe.
- HTF bars: aggregated from the chart bars with `apexdata.bin_start(time, tf, session)` (session anchor), so HTF bins
  nest exactly; HTF bar k completes at the last chart bar of bin k.
- HTF read variants:
  - CONF (primary): at chart bar t, the state of the latest HTF bar whose last chart bar is <= t (HTF-close fresh read;
    never uses data after t).
  - LEAK: at chart bar t inside bin k, the state of bin k as computed when bin k completes (= `lookahead_on` without
    `[1]`; uses future chart bars of bin k). Backtest artefact.
  - DEV (provisional / developing, causal): CONF state of bin k-1 updated with the developing close (close_t) against
    the swing levels confirmed through bin k-1 (what a realtime chart shows mid-bar; repaints intrabar, no future data).
  - Fast feature for the leak measurement: HTF candle direction sign(close - open): CONF = last completed HTF bar,
    LEAK = the current HTF bar's final direction, DEV = sign(close_t - open_k).

## 1. Hierarchies and datasets
- DAY: chart 1h; rows D, 4H, 1H (1H row = the chart signal). Datasets: NQL_1h (2022-12-26..2025-12-12), ES_1h, SI_1h
  (2025-03-21..2026-04-15), CL_1h (2025-06-01..2026-04-15), BTC_1h (2019-01-01..2026-11-29; D = UTC day, 4H = UTC
  blocks). Excluded: GC (vendor 1h corrupt: 12.9% off-contract; 1m-derived 1h only 2026-01-20..03-26), YM and RTY
  (vendor 1h excluded > 1% off-contract; 1m-derived 1h only 12 weeks, too few daily swings), NQ_1h (overlaps NQL).
- SCALP: chart 5m; rows 1H, 15m, 5m (5m row = the chart signal). Datasets: NQL_5m (2022-12-26..2025-12-12), ES, NQ,
  YM, RTY, CL, GC 5m (1m-derived, 2026-01-20..2026-04-15), BTC_5m (2023-01-01..2026-11-29).
- Chronological split per dataset: IS = bars before start + 0.6 x span, OOS = after. IS samples whose outcome window
  crosses the split are purged.

## 2. Samples, outcomes, agreement, baselines
- Sample: every chart bar with chart bias c != 0 and valid ATR.
- DIR: y = sign(close[t+12] - close[t]) in chart bars; ties dropped. Hit = (y == c).
- DOL: U = nearest intact confirmed chart-TF swing high above close_t, Dn = nearest intact swing low below (intact = not
  traded through since confirmation; age <= 300 bars; 0 < distance <= 5 ATR each). Race over bars t+1..t+24: first
  touch of U (high >= U) vs Dn (low <= Dn). Both in one bar = ambiguous (dropped); neither = undecided (dropped, share
  reported). Hit = the target on the side of c is touched first.
- Agreement of the two HTF rows (r1, r2 in {-1, 0, +1}) with c: ALIGNED r1 = r2 = c; OPPOSED r1 = r2 = -c;
  MIXED otherwise (incl. neutral rows).
- Baselines. DIR: drift-matched b = p_up (c = +1) or 1 - p_up (c = -1), p_up = up share of y among all samples of the
  same dataset and segment. DOL: logistic u = 1{U first} ~ log(d_dn / d_up) fitted on that dataset's IS decided races
  (all samples, bias ignored); b = predicted probability of the bias-side target. Excess = hit - b.

## 3. Primary family A (Holm over 4)
A1 DAY-DIR, A2 DAY-DOL, A3 SCALP-DIR, A4 SCALP-DOL. Statistic: Delta_OOS = mean excess | ALIGNED - mean excess | (MIXED or
OPPOSED), pooled over the hierarchy's datasets, OOS rows only. Block bootstrap: calendar weeks (DAY) / calendar days
(SCALP), one block drawn for all datasets covering it, 2,000 draws, seed 11; two-sided percentile p.
PASS = Delta_OOS > 0, 95% CI excludes 0, Holm p < 0.05, and Delta_IS > 0. Smallest effect of practical interest +2 pp.
Secondary (reported, BH where a family is listed): excess by level per dataset IS/OOS with Wilson CIs on raw hit rates;
ALIGNED - OPPOSED; chart call alone; each HTF row alone; OOS log-loss of y_up ~ c + r1 + r2 vs y_up ~ c (IS fit,
dataset intercepts); DIR horizon 6 and 24; pivots L = R = 2 and 5 on the primary statistic.

## 4. Leakage family L (measurement; expected sign stated in advance)
For DAY rows D and 4H and SCALP rows 1H and 15m, features structure bias and HTF candle direction (8 cells): the row's own
call scored on DIR (H = 12), CONF vs LEAK vs DEV on identical samples (all three non-zero). Leak artefact = excess(LEAK) -
excess(CONF); expected > 0 in every cell, larger for candle direction than for structure bias. Detectable if the block
bootstrap 95% CI excludes 0. DEV - CONF reported (realtime-achievable, repaints). The A1-A4 statistic is re-computed with
LEAK rows to show how a leak would change the alignment conclusion.

## 5. Intermarket family C
- C1 lead-lag predictive value (Holm over 10): follower <- leader: ES<-NQ, NQ<-ES at 1m and 5m; YM<-ES, RTY<-ES at 5m
  (2026-01-20..04-15, 1m files, identical bar-open times, consecutive bars only); NQ<-BTC, BTC<-NQ at 5m and 1h
  (NQL x BTC 2022-12-26..2025-12-12). Model r_F(t+1) = a + b r_F(t) + g r_L(t) (OLS on IS) vs own-lag model.
  Metric OOS R2_rel = 1 - MSE_model / MSE_base; Diebold-Mariano (HAC) one-sided p. PASS = R2_rel > 0 and Holm p < 0.05.
  Economic size reported as mean |prediction| in ticks.
- C2 sister-swept persistent state (extends smt_inter 2.3): the study's own panels (L3 H12 primary; L5 H30 secondary;
  placebo shifted 500), intraday rows. Split per timeframe at 60% of its date range, 1-day embargo. Model (B's own-path
  spec): hit ~ C(dbin)*C(tf) + C(ac) + ret3 + ret12 + vr + nmc + sF + sP + sO. PASS = sP coefficient fitted on OOS rows
  alone > 0 with symbol-day-cluster 95% CI excluding 0 (L3 H12), and the placebo's OOS sP CI includes 0. Also: OOS
  log-loss of the IS-fitted model with vs without sP. Sensitivity: drop 1h YM/RTY pairs (vendor file now excluded).
- C3 reference-symbol structure agreement (Holm over 2): chart NQ ref ES and chart ES ref NQ, 1h (2025-03-21..2026-04-15)
  and 5m (2026 1m-derived; plus YM and RTY charts with ES ref). Statistic as A on DIR: excess | ref bias = c minus
  excess | ref bias != c, OOS, block bootstrap. PASS as A.
- C4 correlation stability (measurement): BTC-NQ 1h (NQL x BTC, 3 years); index complex at 5m (clean 1m-derived 2026
  files) and ES-NQ 1h (13 months); ES-GC, ES-CL, GC-CL at 5m and 1h from 1m; ES-CL 1h vendor. Full-sample Pearson and
  Spearman, iid Fisher-z CI vs moving-block bootstrap CI, rolling W = 100 distribution, quarterly (or monthly) rho with
  block CIs and a heterogeneity test, CUSUM break test on EWMA-standardised cross-products vs a block-bootstrap null.
  Sensitivity: R7-T1's ES-YM / ES-RTY / NQ-YM on the excluded vendor files (clean=True) vs the clean 1m-derived files.
- C5 misalignment (measurement): for chart/ref pairs and 1m/5m/1h, share of chart bars with no reference bar at the same
  open time, and staleness of the carried-forward value (>= 1, >= 5 bars), by UTC hour, weekday and holiday.

## 6. Pre-declared design rules
- MTF alignment gets a positive weight in the Directional Bias Score only if its A test passes for that hierarchy.
  Otherwise agreement is display / consensus only, and the confidence reduction for disagreement is set from the OOS
  excess ratio of the MIXED and OPPOSED levels to the chart call's own excess (floor 0, cap 1), not from a prior.
- Intermarket context gets a non-zero weight only if a C1, C2 or C3 test passes; otherwise display-only.
- Default reference symbols: the most stable correlated sister (C4: rolling p10 >= 0.5, no sign flips) that is also
  available on >= 95% of chart bars (C5).
