# E10_volume_vwap: honest volume, VWAP, volume-at-price and delta-proxy features (R4b)

Status: PRE-REGISTRATION written 2026-11-27 before any outcome was computed. Only data inspection was done first (columns, time zones, gaps, zero volume, rolls, contract interleaving: `out/qc_data.txt`). The SHA-256 of section A is stored with a UTC timestamp in `apex/validation/python/experiments/E10_volume_vwap/out/prereg.sha256` before the first outcome run. Results are appended in section B; deviations from this plan are listed in section D. **Status 2026-11-30: COMPLETE.** On resume every script of sections A-B was re-run and reproduced its output byte for byte. Two wording errors in B4 were corrected. Extension E1-E6 was pre-registered in section E (hash in `out/prereg_sectionE.sha256`) and run; results are in section F. **The deliverable (which volume features APEX includes, how they are gated, and which are excluded) is section G.** Section C is the short summary. **R10 red-team verification 2026-12-04: final section. Verdict: confirmed with corrections. Corrections are marked "(R10)" in place; no verdict on a pre-registered test changes.**

---

## A. PRE-REGISTRATION (frozen)

### A0. Questions (spec section 7, 13.2, 20.1 item 12, 21 "missing volume")
1. Does relative volume (vs the same clock slot) or a volume percentile tell us anything, out of sample, about follow-through after a liquidity level is traded through, separately for breakouts that close beyond the level (acceptance) and sweeps that close back inside (reclaim)?
2. Does a stretch from session VWAP (in VWAP-sigma or ATR) mean-revert or continue over a fixed horizon, by volatility regime and time of day, and is VWAP any different from a price-only moving reference?
3. From 1-minute data: are naked RTH POCs revisited more than a distance-matched level? Do LVNs get crossed faster than same-width control bands of the same profile?
4. How well do Pine-buildable candle "delta" proxies match a tick-level reference (1-second tick rule) and, on BTC, the true aggressor delta?
5. How do volume features degrade on tick-count volume and single-venue crypto volume, and how should APEX detect a volume-less or corrupt feed?

Prior from the completed study (cited, not repeated): volume as pool size is null (`orderflow_micro.final.md` B6); effort-vs-result splits at swept pools and climaxes are null at daily, 1H and 5m (`wyckoff_sd.final.md` 2.6, 2.7c); relative volume adds at most ~3 pp OOS R² to next-30-bar range at 1H and nothing at 5m (2.7d); naked POCs are reached at the distance-matched random rate (`amt_profile.final.md` 0.1); LVNs are crossed faster (+7-9% at 15 min, A) but LVN rejection is weak (B8); a frozen session VWAP is a weak magnet (+1.5 pp CME) and VWAP bands are null as targets (`classic_levels.final.md` T4); on BTC 1H a lower-TF candle-sign or BVC proxy agrees with the true delta sign 60-66% of the time (`orderflow_micro.final.md` D1). **The prior is therefore null for questions 1 and 3a, positive for 3b, and unknown for 2.**

### A1. Data
| ID | Instrument / TF | Source | Period | Use | Notes |
|---|---|---|---|---|---|
| N1 | NQ 1min → 5m, 1h | `i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv` | 2022-12-26 → 2025-12-11 (767 sessions) | PRIMARY for Q1, Q2, Q3 | ET, close-labelled, shifted −1 min. Back-adjusted (E2). Real volume. Our session VWAP reproduces the file's ETH VWAP to 5e-6 pts (QC). |
| C1 | ES, NQ, YM, RTY, CL 1min → 5m | `amt_data/cme/<SYM>/*_1min_*` | 2026-01-20 → 2026-04-15 | Replication (Q1-Q3); after N1 in time, so NQ here is a true later hold-out | UTC → ET. Unadjusted: equity-index roll 2026-03-15 22:00 UTC is a guard; CL guarded by a >1% session-open gap rule. |
| C2 | ES, NQ, YM, RTY, CL 1h | `amt_data/cme/<SYM>/*_1h_*` | 2025-03-21 → 2026-04-15 (CL from 2025-06-01) | Replication (Q1, Q2) | Roll guard from E2 (ROLL_UTC); CL jump/hole guard. |
| B1 | BTC 1h | `classic_tools/btc_1h.csv` | 2016-01-01 → 2025-01-07 | Replication (Q1, Q2); Q5 cross-venue | UTC. |
| B2 | BTCUSDC 1h (Binance) | pinets fixture JSON | 2024-01-01 → 2025-11-20 | Q4 truth (taker-buy volume), Q5 (number of trades, cross-venue) | UTC. True aggressor delta = 2·takerBuy − V. |
| T1 | 6E, 6B, M6E, M6B, MBT, MET 1-second bars | `smt_data/cme/<SYM>/*_tick_*` | 6E/6B/M6x 2026-03-08 → 04-15; MBT/MET 2026-03-08 → 03-27 | Q4 reference, Q5 tick-count | **These are 1-second OHLCV bars, not trades, and carry no aggressor side.** No ES/NQ/GC/RTY tick files exist in the folder. |
| F1 | EURUSD spot 1h with broker tick volume | `bias_data/EURUSD.csv` | 2017-04 → 2018-02 | Q5 (seasonality shape only) | No overlap with 6E. |

**Excluded: GC (1h and 1min).** QC shows two contract months interleaved: 385 (1h) and 200 (1min) immediate full reversals of > 0.5% moves, vs 0 on ES/NQ 1min, with the off-month bars carrying 1-30 lots. A repair would need contract identifiers we do not have.

### A2. Common definitions (no lookahead)
- Session (futures): ETH 18:00 → 17:00 ET; session date = ET date of (ts + 6 h). RTH = 09:30-16:00 ET. BTC: UTC day.
- `A` = Wilder ATR(14) of the chart TF, taken at bar t−1 for event geometry, at t for normalising forward returns.
- **RVOL** = V_t / mean(V at the same clock slot over the previous 20 sessions), min 10 prior sessions. Slot = HH:MM ET (futures), UTC hour (BTC). Uses only completed prior sessions.
- **VPCT** = percentile rank of V_t within the last 100 bars (raw, not clock-adjusted).
- Pre-registered classes: RVOL high ≥ 1.5, low < 0.8; VPCT high ≥ 0.8, low ≤ 0.4. No threshold is tuned.
- Splits: N1 IS = sessions before 2024-07-01, OOS = from 2024-07-01. C2 IS < 2025-11-01 ≤ OOS. B1 IS < 2022-01-01 ≤ OOS. C1 is a single later replication block. Statistics are reported separately for IS and OOS; pass/fail is decided on OOS.
- CIs: 95% block bootstrap (2,000 resamples) with **session-day blocks** for intraday data and **ISO-week blocks** for 1h data, unless stated. Wilson CIs for single proportions.

### A3. Q1: volume at breakouts and sweeps of liquidity levels
- **Levels.** (i) PDH/PDL: prior session high/low. (ii) The most recent confirmed swing high/low with p = 5 (bar i is a swing high if H_i > max of the 5 bars before and ≥ max of the 5 bars after; usable from bar i+5), not yet traded through.
- **Event.** The first bar t (per level; per session for PDH/PDL) whose high strictly exceeds a buy-side level P (low below a sell-side level). Close class at t: **HOLD** (close beyond P: acceptance / breakout) or **REJECT** (close back at or inside P: sweep / reclaim).
- **Outcome (race from bar t+1, horizon H).** U = P + 1·A (continuation side), D = P − 1·A (reversal side), mirrored for sell-side. Events with close_t outside (D, U) are dropped. The outcome is which barrier is touched first within H bars; a bar touching both is a tie (excluded from resolved and reported); none = unresolved (reported).
- **Geometry baseline.** g = (C_t − D)/(U − D), the driftless-martingale probability of U first. **Continuation excess** e = 1[U first] − g on resolved races. Positive = continuation beyond the level.
- **H**: 5m → 24 bars (2 h); 1h → 24 bars.
- **Primary hypotheses (N1 5m OOS, Holm over these 4):**
  - H1.1 HOLD: e(RVOL ≥ 1.5) − e(RVOL < 0.8) ≥ +3 pp (high volume breakouts follow through more).
  - H1.2 REJECT: e(RVOL ≥ 1.5) − e(RVOL < 0.8) ≤ −3 pp (high volume rejections reverse more, "stopping volume").
  - H1.3, H1.4: the same with VPCT ≥ 0.8 vs ≤ 0.4.
- **Price-only control.** Volume is correlated with bar range, so the primary statistic is the **range-stratified** difference: the high-minus-low difference computed within terciles of range_t/A (tercile cut points from IS) and averaged with weights n_high·n_low/(n_high+n_low). The raw difference is also reported.
- **Pass:** OOS stratified difference in the stated direction with magnitude ≥ 3 pp, 95% CI excluding 0, Holm-adjusted p < 0.05, and the same sign in IS. Replications (C1 5m, C2 1h, N1 1h, B1 1h) are reported with BH correction; a feature is recommended only if the sign also holds in the majority of replications.
- **Base rates** reported: e for all HOLD and all REJECT events (no volume split).

### A4. Q2: session VWAP deviation
- VWAP_t = Σ(hlc3·V)/ΣV from the session anchor (ETH 18:00 ET; BTC 00:00 UTC). σ_t = sqrt(Σ V·hlc3²/ΣV − VWAP²) (the `ta.vwap(..., stdev_mult)` band width). Needs ≥ 6 bars since the anchor and σ > 0.
- z_t = (C_t − VWAP_t)/σ_t; a_t = (C_t − VWAP_t)/A_t.
- **Outcome:** y = sign(z_t)·(C_{t+H} − C_t)/A_t. Negative = reversion toward VWAP, positive = continuation. H = 12 bars on 5m (1 h; primary), 6 bars secondary; H = 6 on 1h. Forward windows that cross a roll/guard bar are dropped.
- **Price-only baselines.** TWAP (equal-weight session mean of hlc3) and EMA(20) of close: a_twap, a_ema in ATR units.
- **Primary hypotheses (N1 5m OOS, Holm over these 3):**
  - H2.1 mean y for |z| ≥ 2 ≠ 0 (two-sided; direction not pre-judged).
  - H2.2 VWAP adds beyond price-only references: in OLS y ~ a_vwap + a_twap + a_ema (each winsorised at ±10 ATR), the a_vwap coefficient has a CI excluding 0 OOS.
  - H2.3 regime dependence: mean y(|z| ≥ 2) differs between the low and high tercile of ATR14/ATR100 (IS cut points).
- **Pass:** CI excludes 0 OOS, same sign IS, and for H2.1 |mean y| ≥ 0.05 ATR (about one round-trip cost at 5m NQ). Time-of-day buckets (Asia 18-03, London 03-09:30, RTH open 09:30-11, RTH mid 11-14, RTH late 14-16, post 16-17) and |z| buckets [0,1), [1,2), [2,3), ≥ 3 are descriptive with BH correction. Replications: C1 5m, C2 1h, N1 1h, B1 1h.

### A5. Q3: volume at price from 1-minute data
- **Profiles.** For each RTH session, each 1-min bar's volume is spread uniformly over the rows its [low, high] covers. Row size: NQ 5.0, ES 1.0, YM 10, RTY 0.5, CL 0.05 points. POC = max row (ties: nearest the session mid); value area = 70%, grown from the POC by adding the larger adjacent row one row at a time.
- **H3.1 naked POC.** A session's POC is naked from 16:00 ET until a later 1-min bar's [low, high] contains it. At each later RTH open (09:30) every naked POC aged 1-10 sessions with |d| ≤ 2, d = (POC − open)/ATR_D (ATR_D = Wilder 14 of ETH session ranges, prior sessions only), is an observation. Outcome: touched during that RTH session (09:30-16:00). **Baseline S(d | side, vol tercile):** the empirical survival of the RTH session's maximum excursion from the open beyond |d| on that side, over all sessions of the same split, within terciles of ATR_D/ATR_D(60) (IS cut points). Excess = hit − S. Also reported for VAH/VAL. Pass: OOS excess ≥ +3 pp with session-cluster bootstrap CI excluding 0 and the same sign IS.
- **H3.2 LVN speed.** Rows smoothed 1-2-1. An LVN band = a maximal run of 1-6 rows strictly inside the session range (not touching the top or bottom 2 rows) with smoothed volume ≤ 0.30 × POC row volume. Control bands = runs of the same width with smoothed volume in [0.5, 1.0] × POC volume, non-overlapping any LVN, up to 3 per LVN chosen with a fixed seed. Over the next 5 sessions (all ETH minutes), an entry = the first 1-min bar whose range meets the band while the previous close is outside it. Outcomes: crossed (far edge touched) within 15 min of entry (primary), and crossed before retreating one row beyond the near edge (secondary). Primary statistic: LVN − control difference in cross-within-15 stratified by terciles of width/ATR_1m(14) at entry (IS cut points) and by hour bucket. Pass: OOS ≥ +3 pp, CI excluding 0, same sign IS.
- Replication: C1 1-min (ES, NQ, YM, RTY, CL), with roll guards.

### A6. Q4: delta proxies vs reference
- **Reference (CME, T1):** the tick rule on 1-second closes: s_i = sign(C_i − C_{i−1}), carried forward when zero; reference delta of a chart bar = Σ s_i·V_i. It is itself a proxy for true aggressor flow (unknown accuracy); results are labelled "agreement with the 1-second tick rule", not "accuracy".
- **Truth (BTC, B2):** Binance taker-buy delta.
- Chart TFs: 1m, 5m, 15m, 1h built from the 1-second bars (CME); 1h, 4h, 1d from 1h (BTC).
- **Proxies (all Pine-buildable):** P1 bar sign V·sign(C−O); P2 close location V·(2C−H−L)/(H−L); P3 BVC V·(2Φ(ΔC/σ)−1), σ = std of ΔC over the previous 100 bars; P4-P7 the same three plus the tick rule summed over 1-minute intrabars (CME) or 1h intrabars (BTC).
- **Metrics** on δ/V: Pearson r, sign agreement (reference ≠ 0), and the **partial correlation given the bar's own return** (C−O)/A. Descriptive thresholds stated in advance: "sign-usable" ≥ 75% agreement; "adds information beyond price" if partial r ≥ 0.2.
- **What delta can predict:** on 6E/6B 5m (reference) and BTC 1h (truth), OLS r_{t+1} ~ r_t + δ_t/V_t, first half fit, second half R²; reported, no pass criterion.

### A7. Q5: missing, tick and single-venue volume
- (a) Tick count vs real volume in the same instrument and period (T1, 5m and 1h): tick count = number of 1-second bars whose close differs from the previous one; also active seconds. BTC: Binance number of trades vs base volume. Metrics: correlation of logs, Spearman of RVOL, Cohen's κ of RVOL ≥ 1.5. **Decision rule (pre-stated):** tick count is accepted as a substitute for RVOL features if Spearman ≥ 0.8 and κ ≥ 0.6.
- (b) Cross-venue BTC (B1 vs B2 overlap): the same metrics, plus the share of Q1 events whose RVOL class differs between venues.
- (c) Intraday seasonality shape: correlation of the mean log-volume clock profile of EURUSD spot tick volume vs 6E real volume (different years).
- (d) Detection rules evaluated on all datasets and on synthetic degradations (20% zeros, constant volume, a no-volume feed): na(volume), rolling share of zero-volume bars, constant volume, and the interleave signature found in GC.

### A8. Multiple testing
Primary family: 4 (Q1) + 3 (Q2) + 2 (Q3) = 9 hypotheses on the primary OOS block, Holm within each question and also reported Holm over all 9. Every other cell is descriptive with BH. The total number of variants run is counted and reported.

---

## B. RESULTS (appended 2026-11-28; section A above is unchanged, `diff` against `out/prereg_sectionA.txt` is empty)

All scripts: `apex/validation/python/experiments/E10_volume_vwap/` (`common.py`, `q1_volume_events.py`, `q1_groupmeans.py`, `q2_vwap_deviation.py`, `q3_profiles.py`, `q4_delta_proxies.py`, `q5_volume_quality.py`, exploratory `x1_profile_fidelity.py`). Outputs: `out/q*.txt`, `out/x1_profile_fidelity.txt`. Run with `python3 -I <script>`; numpy 2.5 / pandas 3.0, no scipy. Variants run: Q1 1 design × 13 datasets; Q2 1 design × 13 datasets × (H 12, 6 on N1 5m); Q3 1 design × 6 datasets; Q4 1 design × 7 series; Q5 as listed. No threshold was tuned.

### B1. Q1 volume at breakouts (HOLD) and sweeps (REJECT); outcome e = continuation excess over driftless geometry
- **Base rates (N1 NQ 5m, 11,606 events; 95% swing, 5% PDH/PDL).** OOS HOLD n 2,869: P(continuation first) 0.674 vs geometry 0.673, e = +0.1 pp [−1.5, +1.7]; OOS REJECT n 2,829: 0.345 vs 0.340, e = +0.5 [−1.3, +2.3]. IS: +0.4 / −0.4. The close class carries no directional information beyond where the close sits between the barriers (replicates `orderflow_micro` B4).
- **Primary family (N1 5m OOS, range-stratified, Holm over 4):**

| H | Cell | OOS stratified diff (high − low volume) | Holm p | IS | Verdict |
|---|---|---|---|---|---|
| H1.1 | HOLD, RVOL ≥ 1.5 vs < 0.8 | +1.7 pp [−3.7, +7.3] (n 1,049 / 438) | 1.000 | −0.2 | FAIL |
| H1.2 | REJECT, RVOL | −1.3 [−6.6, +4.4] (727 / 732) | 1.000 | −2.4 | FAIL |
| H1.3 | HOLD, VPCT ≥ 0.8 vs ≤ 0.4 | +4.2 [−0.6, +8.8] (1,311 / 638) | 0.252 | −0.6 | FAIL |
| H1.4 | REJECT, VPCT | **−6.3 [−11.2, −1.7]** (1,136 / 748) | **0.020** | −2.1 [−6.6, +2.8] | **PASS** (pre-registered rule) |

- **Reading of H1.4 (`q1_groupmeans.txt`).** The difference comes from the *low*-volume side: OOS low-VPCT rejections e = **+4.2 [+0.8, +8.0]** (n 748; the poke is re-broken more often than geometry), high-VPCT rejections −1.9 [−4.5, +0.5] (n 1,136). IS low-VPCT +2.3 [−1.3, +5.6]. So the data say "a low-volume poke-and-close-back tends to be re-taken", not "high-volume rejections reverse" (stopping volume). Consistent with `orderflow_micro` T6/B8 (fresh wicks are re-taken quickly).
- **Volume is collinear with range:** corr(log RVOL, range/ATR) = 0.33; corr(VPCT, range/ATR) = 0.35. Raw (unstratified) differences are within ±1 pp of the stratified ones here.
- **Replications (BH over 48 cells).** Two cells pass BH (p_BH 0.024): C1 RTY 5m HOLD-RVOL +16.4 pp [+7.3, +25.2] (n 104 / 117) and C2 RTY 1h HOLD-VPCT +66.6 pp (n_lo = 10, an artefact of tiny strata). No REJECT cell passes. Sign agreement with the hypothesis direction: HOLD-RVOL 7/12, HOLD-VPCT 5/12, REJECT-RVOL 6/12, **REJECT-VPCT 8/12**. The C2 1h OOS cells have 8-43 events per group and are uninformative. C1 5m HOLD-RVOL: NQ +18.2 [+3.3, +31.1], RTY +16.4 [+7.3, +25.2], ES +8.4, CL +3.0, YM −11.5 (n 71-149 per group): mixed.
- **Verdict.** 1 of 4 primary hypotheses passes; it meets the formal replication-majority rule (8/12) but its IS estimate is not significant and no REJECT replication cell is. Grade: **weak**. Use: ledger cell / opt-in context label, never a score weight.

### B2. Q2 session VWAP deviation (y = sign(z)·forward return in ATR; negative = reversion)
- **Primary (N1 NQ 5m, H = 12, Holm over 3): all FAIL.**
  - H2.1 mean y(|z| ≥ 2): OOS **−0.106 ATR [−0.241, +0.023]** (n 8,193), IS **+0.119 [−0.007, +0.253]** (n 10,072). Sign flips between halves.
  - H2.2 b_vwap in r ~ a_vwap + a_twap + a_ema: OOS +0.017 [−0.047, +0.078], IS −0.004. VWAP adds nothing beyond price-only references at 5m.
  - H2.3 high- minus low-volatility tercile: OOS −0.005 [−0.333, +0.351].
- **Descriptive (BH).** Time-of-day buckets: none significant (OOS means −0.24 to +0.15 ATR, all CIs include 0). |z| in [1, 2): OOS +0.094 [+0.023, +0.169] (mild continuation), IS +0.029 n.s. H = 6: H2.1 −0.042 [−0.114, +0.032].
- **Replications.** H2.1: no replication cell significant except C2 NQ 1h IS −0.222 [−0.425, −0.026] (OOS −0.076 n.s.). H2.2 at 1h: b_vwap negative with CI excluding 0 in C2 OOS ES −0.57, NQ −0.47, YM −0.32, RTY −0.43 and B1 IS −0.25, always paired with an offsetting positive b_twap (+0.28 to +0.43): a collinearity signature (VWAP − TWAP is small), unstable (C2 IS cells ≈ 0; B1 OOS −0.11 n.s.; N1 1h ≈ 0; all C1 5m ≈ 0). Not interpreted.
- **Verdict.** No evidence that a session-VWAP stretch (in σ or ATR) predicts reversion or continuation at 5m or 1h. VWAP is a **descriptive reference**, not a signal.

### B3. Q3 volume at price from 1-minute RTH profiles
- **H3.1 naked POC (N1 NQ, 735 full RTH sessions).** POC: OOS hit 0.179 vs baseline 0.185, excess **−0.6 pp [−4.5, +3.1]** (n 330); IS −0.9 [−4.2, +2.5]. VAH OOS −2.7 [−6.1, +0.7]; VAL OOS +1.6 [−2.1, +5.5]. **FAIL** (replicates `amt_profile` E-OWN-1/B5 and ULTIMA X15). C1 replications: n 30-48, all CIs include 0.
- **H3.2 LVN crossing speed.** OOS cross within 15 min: LVN 0.492 (n 185) vs control 0.525 (n 486), stratified **−0.9 pp [−9.1, +6.6]**; IS +4.2 [−3.4, +12.5]. **FAIL.** Secondary (cross before retreating one row): OOS −4.6 [−8.1, −1.2] (opposite to the "fast through LVN" claim). C1: NQ −21.2 [−39.2, −5.9] (n 32), CL +15.9 (n 17), others ≈ 0. This design does not reproduce `amt_profile`'s "+7-9% higher 15-minute volatility at LVN rows" (a different statistic); treat "price moves fast through LVNs" as **unsupported** at the band-crossing level.

### B4. Q4 delta proxies vs reference
- **CME (reference = 1-second tick rule; agreement, not accuracy; sign 0 of a proxy counts as disagreement).** Chart-bar proxies (P1 bar sign, P2 close location, P3 BVC) agree with the reference sign **52-74%** at 5m-1h (6E 5m: 66.5 / 65.2 / 67.3%; on the liquid 6E, 6B, M6E and MBT 60-74%; on the thin M6B 52-73% and MET 57-69%), r 0.34-0.64. Summed over **1-minute intrabars**, BVC (P6) and the tick rule (P7) reach **72-80%** at 5m-1h on 6E/6B/M6E/MBT/MET (r 0.60-0.75), and 79-88% on M6B (thin, few ticks per minute). Linear partial correlation given the bar's own return: P1/P2 −0.07 to 0.22; chart-bar BVC −0.02 to 0.57 (highest on the thin M6B, MET and M6E at 5m); 1-minute-intrabar BVC/tick rule 0.42-0.84. Caveat: P7 and the reference are the same algorithm at two resolutions, so part of that agreement is shared method, not shared truth. *(Corrected 2026-11-30 during resume verification: the first draft said 58-74% and 0.06-0.26 for the chart-bar proxies, which held only for the liquid contracts. The linear partial r of a bounded transform such as BVC can also be inflated by non-linearity; section F2 replaces it with a test against any function of the bar's own return.)*
- **BTC (truth = Binance taker-buy delta).** 1h: P1 66.0% (r 0.33), P2 62.4%, P3 65.8%; partial r given return 0.06-0.11. 4h with 1h intrabars: 60-64%; 1D with 24 × 1h intrabars: 57-62%. **Coarse intrabars add nothing against true aggressor flow** (replicates `orderflow_micro` D1). No true-aggressor dataset with ≤ 1-minute intrabars was available, so whether 1-minute intrabars approach the CME tick-rule agreement *against truth* is **untested** here. *(Section F2 adds a cross-venue test: Bitstamp 1-minute intrabars do not beat the hourly candle against Binance truth.)*
- **Predictive value.** OOS R² of r[t+1] on r[t] plus delta/V: 6E 5m −0.030% (vs −0.029% without delta), 6B 5m −0.287% (−0.274%), BTC 1h −0.016% (+0.012%). Even true delta adds nothing for next-bar returns.

### B5. Q5 volume quality
- **(a) Tick count vs real volume (CME 1-second files; "tick" = a second whose close changed; an analogue of broker tick volume, not the same thing).** Pre-stated rule (Spearman(RVOL) ≥ 0.8 and κ(RVOL ≥ 1.5) ≥ 0.6): at **5m, tick count fails on 6/6 symbols** (Spearman 0.60-0.89, κ 0.38-0.59); active seconds pass on 2/6. At **1h, tick count passes on 3/6** (6B, M6E, M6B; 6E κ 0.593 just fails; MBT n 32 and MET n 96 fail). corr(log) is 0.76-0.97 throughout. BTC Binance number of trades vs volume (1h): Spearman 0.845, κ 0.665: passes.
- **(b) Cross-venue BTC (B1 file vs Binance BTCUSDC, 8,929 overlapping hours; close ratio 1.000007).** corr(log V) **0.593**, Spearman(RVOL) 0.666, κ 0.472: fails. At Q1 event bars the RVOL class (low/mid/high) differs between venues for **38.5%** of 684 events; high↔low flips 4.4%.
- **(c) Seasonality shape.** Mean log volume by hour, EURUSD spot broker tick volume (2017-18) vs 6E real volume (2026): Pearson **0.945** (UTC hour; 0.922 ET hour), same peak (14 UTC) and trough (04 UTC). Tick volume reproduces the *clock profile* well even across years and venues.
- **(d) Detection rules** (window 100 bars). `na` share, rolling zero share > 10%, zero-variance windows / identical runs ≥ 20 flag all three synthetic degradations (20% zeros → ZERO-HEAVY; constant → CONSTANT; na → NO-VOLUME) and no clean real series. The interleave signature (immediate full reversals of > 0.5% moves) separates GC 1h (57.4 per 1,000 bars) but also flags BTC 1h (10.8-17.6), CL 1h (11.5) and ES/NQ 1h (1.4-2.2): with a fixed % threshold it is **not specific**; it needs an ATR-normalised threshold (Phase 6).

### B6. EXPLORATORY X1 (not pre-registered): how well do coarse bars reproduce a session profile? (`out/x1_profile_fidelity.txt`)
- **NQ RTH, reference = 1-minute uniform spread, 733 sessions, row 5 pts (20 ticks).** POC |error| median / share within 1 row: 5m 1.0 row / 75.9%; 15m 1.0 / 52.3%; 30m 2.0 / 35.6%; 60m 3.0 / 20.9% (median 0.049 ATR_D, p90 0.160 ATR_D); 60m engine-style 60/40 range/body 3.0 / 37.5% (p90 0.254 ATR_D). VA Jaccard overlap median 0.97 (5m) → 0.88 (60m). At 4-tick rows the POC error grows to 3 (5m) - 15 (60m) rows while the VA overlap barely moves (0.97 → 0.88). Close-only and hlc3-point allocation of 1-minute volume are **worse** than uniform 5m bars at fine rows (VA Jaccard 0.74).
- **6E ETH, reference = 1-second bars (82% single-price seconds), 23 sessions, 4-tick rows.** 1m: POC within 1 row 95.7%, VA Jaccard 1.00; 5m 82.6% / 0.94; 15m 78.3% / 0.94; 60m 30.4% / 0.91.
- **Reading.** The *value area* is robust to bar resolution; the *POC* is fragile (it is an argmax over a flat-topped distribution). A Pine POC built from ≥ 15-minute intrabars should be displayed as a band, not a line.

### B7. EXPLORATORY X2 (not pre-registered; run 2026-11-29 after B1-B6 were known; `x2_rvol_variants.py` → `out/x2_rvol_variants.txt`)
- **(a) RVOL baseline, mean (as pre-registered) vs median of the same slot over the previous 20 sessions (N1 NQ 5m, 206,992 bars).** Spearman 0.964, but the median-based RVOL is about 15% higher (median ratio 1.146), because slot volume is right-skewed. With the same cut-offs the classes move: RVOL ≥ 1.5 on 14.8% (mean) vs 21.7% (median) of bars, RVOL < 0.8 on 44.0% vs 32.5%; 3-class agreement 81.0%, κ(≥ 1.5) 0.762, κ(< 0.8) 0.752. **Thresholds are not portable between the two baselines.** The median-baseline cut-offs that reproduce the mean-baseline class shares are high ≥ 1.76 and low < 0.93; with 1.75 / 0.93 the κ against the mean-baseline classes is 0.847 / 0.836.
- **(b) Clock composition of OOS REJECT events.** All REJECT: Asia (18:00-03:00 ET) 40.1%, London (03:00-09:30) 29.5%, RTH 28.4%. **Low VPCT (≤ 0.4): Asia 91.0%**, London 2.8%, RTH 1.5%. High VPCT (≥ 0.8): Asia 11.1%, London 52.8%. Low clock-adjusted RVOL (< 0.8) has almost the base composition (Asia 41.5%, London 35.0%). The raw percentile is mostly a clock variable.
- **(c) Post-hoc H1.4 with clock strata.** OOS: range-stratified −6.3 pp [−11.2, −1.7] (as B1); clock-stratified −7.0 [−14.7, +1.0]; clock × range −7.2 [−15.7, +1.3]. IS: −2.1, −2.1, +1.1 (all n.s.). Inside the Asia bucket, OOS low-VPCT e = +4.8 pp (n 681) vs high-VPCT −2.5 (n 126). The direction survives within Asia, but the CI includes 0 once clock is controlled, and the clock-adjusted RVOL version (H1.2) failed. **H1.4 cannot be separated from a time-of-day effect with this sample.** Grade stays weak; the confirmatory test is VX-08-1 in atlas doc 08. *(Run as E5 HF1/HF2 on 21 new instruments: FAIL; see F5.)*

## C. CONCLUSIONS FOR APEX (revised 2026-11-30 with sections E-F; the deliverable is section G)
1. **RVOL / VPCT carry no follow-through information at breakouts or sweeps.** 1 of 4 primary cells passed (H1.4, the low-volume rejection being re-taken; Holm within Q1 0.020, 0.033 with 50,000 resamples). *(R10: the "Holm over all 9 primaries 0.045" first reported here came from a lucky 2,000-resample p. With 50,000 resamples p = 0.008 and Holm over 9 = 0.075, so H1.4 does not survive the 9-test correction; see the R10 section.)* X2 showed it is mostly a clock effect: 91% of low-VPCT rejections fall in Asia hours. It **failed the instrument hold-out on 21 new CME instruments** (E5 HF2: −1.4 pp [−6.0, +3.2]). The clock-adjusted version also failed (HF1: +1.7 pp [−3.2, +6.6]). The cell is dropped. Breakout volume (HF3, +4.2 pp [−0.4, +8.6], sign in 16/21 instruments) leans the hypothesised way in most samples (not C1 YM, −11.5; not NQ IS, −0.2) but never passes: ledger curiosity only, waiting for a true time hold-out. *(R10: with a tick-consistent baseline and RVOL baselines cleaned of non-front-contract sessions it is +3.4 pp [−1.5, +8.0], 15/21, and the lean sits mostly in the 7 FX contracts; non-FX +1.4 pp [−4.0, +7.0].)*
2. **Session VWAP stretch has no reversion or continuation edge at 5m or 1h** (Q2; E16's RG_VWAP setup also loses after costs). VWAP is context. Its σ bands cover about 65% (±1σ) and 97% (±2σ) of traded volume, not 68/95. The moment-consistent σ_u keeps that coverage stable from 1m to 1h charts; the standard σ shrinks on 1h (E6 PASS).
3. **Naked POC and VA edges are reached at the distance-matched rate. LVN bands show no speed effect.** Profile levels are context, never targets. From coarse intrabars the VA is reliable but the POC is only good to ±1-3 rows, so it is shown as a band.
4. **Candle "delta" is a re-expression of the price path, not order flow.**
   - Chart-bar sign and close-location proxies add nothing beyond the bar's own return (Q4c ΔR² −0.020 to +0.018).
   - Against **true** aggressor flow (Binance BTC), 1-minute intrabars from a linked venue do not beat the hourly candle: sign agreement 55-64% vs 62-66%, ΔR² ≤ 0.009 (Q4b).
   - The 72-88% "agreement" with a CME 1-second tick rule is mostly two path-based estimates agreeing with each other.
   - Label it "estimated pressure (proxy)", opt-in, zero weight. Even true delta does not predict the next bar.
5. **Volume adds a statistically clear but small amount to the range forecast once volatility and the clock are in the model** (5m +0.007, 1h +0.0055 OOS R² at H = 12). That is below the pre-registered materiality bar (H9.1 FAIL). Most of volume's apparent value is the clock: without the clock term it appears to add +0.028 (5m) and +0.095 (1h).
6. **Feed quality.**
   - The zero, missing and constant-volume rules have 0% false flags on 9 clean feeds and flag ≥ 99.4% of natural zero runs (E4b PASS).
   - The ATR-scaled interleave detector misses its specificity bound narrowly: YM 1h 2.08 per 1,000 vs ≤ 2 (E4a FAIL). It stays a Debug warning.
   - Fixed RVOL cut-offs do not transfer between instruments (E4d FAIL); calibrate them per instrument.
   - A continuous-futures series can sit on a not-yet-liquid contract for 4-11 sessions after an early switch, with volume at roughly 0.3-3% of normal. A simple RVOL-collapse gate catches this (X3, exploratory).
   - Tick volume keeps the clock profile (r 0.95) but not bar-level RVOL classes at 5m. Single-venue crypto volume disagrees with another venue on 38.5% of RVOL classes.

## D. DEVIATIONS AND ADDITIONS
- D1 (H2.2): the regression uses the unsigned forward return r on signed distances; the literal `y = sign(z)·r` on signed distances is degenerate (stated in the script header before running).
- D2 (Q1): range terciles were cut per class (HOLD, REJECT) on IS events; for C1 (single block) on the block itself; when fewer than 30 events, fixed cuts (0.8, 1.2) were used. No outcome was looked at to choose this.
- D3 (Q3): H3.1 baseline excursion uses the RTH open and RTH high/low of the observation session; H3.2 uses the first entry per band only, and "within 15 min" includes the entry bar.
- D4 (Q4): proxy sign 0 counts as disagreement (penalises bar-sign proxies at 1m where open = close is common); r and partial r are unaffected.
- D5 (Q5): the interleave statistic used a fixed 0.5% move threshold as pre-registered; its non-specificity is a result, not a tuning target.
- D6: X1 profile fidelity was added after the pre-registration and is exploratory only.
- D7: X2 (RVOL mean vs median, clock composition, post-hoc H1.4 by clock) was added on 2026-11-29 after all results were known; it is exploratory and cannot confirm or overturn H1.4.
- Not run: nothing from section A was skipped.
- D8 (section E, data access): `apexdata.load()` needs `apex/validation/data_catalog.json`, which is absent in this checkout. So `ext_common.py` reads the standardised data-lab files directly with the conventions apexdata documents, including its `clean` rule. `apexstats.py` (it needs scipy, so it runs in the apex venv) was used only as a cross-check: Holm, BH, Wilson and Wilder ATR agree exactly with `e10lib` on the E1 inputs. E10 keeps its own module so that sections A-B stay byte-reproducible.
- D9 (E4c): section E did not say which RVOL baseline the doc-08 rule applies to. Both are reported. The rule is read on the median baseline, the production definition in doc 08. With the mean baseline, ordinary bars already have a median RVOL near 0.9, because a right-skewed slot distribution has mean > median, so the doc-08 thresholds would be biased.
- D10 (E4b): the 99 unflagged bars of the MNQ zero stretch are the warm-up of the 100-bar window: the run starts at the first bar of the file. They are not detection misses.
- D11 (E3): in the logs, TR is floored at 0.01·A because of zero-range bars. The RuntimeWarnings in `out/e3_run.log` come from bars whose slot baseline is not yet defined; those rows are dropped.
- D12 (E2): hours with no Bitstamp volume leave the volume-weighted I1-I3 undefined. Those rows are dropped for those proxies only (n 16,544 vs 16,547).
- D13: X3 (volume collapse) is exploratory. It was written after E4(c) showed RVOL of 0.003-0.008 after two vendor switches. One gate setting was run (window = one session, threshold 0.2). The script was re-run once to add a printout (multi-session runs only); no parameter changed.
- D14 (E5): all 21 instruments had ≥ 20 events in each group for every hypothesis, so all enter the sign count.

---

## E. EXTENSION PRE-REGISTRATION (written 2026-11-30, resume session, before any outcome below was computed)

Context. On resume, every script of sections A-B was re-run and reproduced its output byte for byte (`out/` diff empty for q1-q5, x1, x2). Three things were unfinished: the cross-question Holm promised in A8, the deliverable (which features to include, gate or exclude, including `syminfo.volumetype`), and the follow-ups atlas doc 08 lists that local data can now answer. Only data inspection was done before freezing this section: file spans, columns, sources and the data lab's QC flag counts (`apex/validation/data/qc/*.qc.json`). The SHA-256 of this section is stored with a UTC timestamp in `out/prereg_sectionE.sha256` before the first E-script runs.

Data added (all local; the proxy blocks Binance, Coinbase and Dukascopy, so no new download is possible):
- **D1** data lab 1-minute CME files `apex/validation/data/<SYM>_1m.csv.gz` (TopstepX via cme-futures-ohlc; UTC epoch ms, bar open) with QC flag sidecars. Bars flagged off_contract, excluded or stale are dropped before resampling (the data lab's `clean` rule). A bar flagged level_shift starts a new segment (roll or gap guard; conservative).
- **D2** Bitstamp BTC/USD 1-minute (`BTC_1m.csv.gz`, 2012-2026) and its 1h aggregate. No aggressor side. Bars flagged excluded are dropped.
- **D3** MNQ 1-minute 2026-01-02 → 05-01 (`MNQ_SK_1m`, nq-es-trader repo), whose first 16,422 bars carry volume 0 (data lab flag zero_vol): a natural volume-less segment.
- **D4** spot EURUSD broker files `EURUSD_15M_15m` (MT5, 2022-10 → 2023-10) and `EURUSD_1H_1h` (2017-18).
- Earlier sources N1, C1, C2, B1, B2, T1 as in A1.

### E1. Cross-question Holm (bookkeeping for A8)
Holm over the 9 primary OOS p-values (H1.1-H1.4, H2.1-H2.3, H3.1 POC, H3.2), taken from the existing outputs unchanged.

### E2. Q4b/Q4c: what candle "delta" can recover of true aggressor flow
- **Q4b truth:** Binance BTCUSDC 1h taker delta (B2), δ/V with δ = 2·takerBuy − V, 2024-01-01 → 2025-11-20. Charts: 1h and 4h.
- **Proxies from Bitstamp 1-minute intrabars (D2), the same UTC hour** (what `request.security_lower_tf` at 1m would give on a single-venue chart): I1 tick rule Σ V_i s_i / Σ V_i (s_i = sign of ΔC on 1-minute closes, zero carried forward); I2 BVC Σ V_i (2Φ(ΔC_i/σ_i) − 1) / Σ V_i, σ_i = std of 1-minute ΔC over the previous 100 minutes; I3 close location Σ V_i (2C − H − L)/(H − L) / Σ V_i; I4-I6 the same three with equal minute weights (price path only). Comparators: Binance hourly-candle proxies P1-P3 (as A6) and Bitstamp hourly-candle proxies P1-P3 (separates the venue effect from the resolution effect).
- **Q4c (all series of A6 plus Q4b):** incremental information beyond any function of the bar's own return. Own return x = (C − O)/A (chart venue). Model M0: δ/V on 20 quantile-bin dummies of x (bin edges from the first half). M1: M0 + proxy. Fit on the first half in time, ΔR² = R²(M1) − R²(M0) on the second half. This replaces the linear partial r, which a bounded transform of the return (BVC) can inflate without carrying new information.
- **Pre-stated reading.** "1-minute intrabars recover aggressor information" (BTC) if the best I-proxy beats the best Binance hourly-candle proxy by ≥ 5 pp in sign agreement AND has OOS ΔR² ≥ 0.05 over M0. Otherwise candle delta is "a re-expression of the price path". For CME (reference = 1-second tick rule) the same ΔR² is reported; no pass rule.
- Caveat stated in advance: Q4b is cross-venue (Bitstamp path and volume, Binance truth). It shows what a minute path carries about aggressor flow on a linked venue, not exactly what Binance 1-minute bars would give.

### E3. Does volume add to the range forecast beyond volatility and the clock (VX-08-9), and how does that degrade on substitute volume?
- **Primary data:** N1 NQ 5m and 1h, split as A2 (IS < 2024-07-01 ≤ OOS).
- **Outcome:** y_t = ln((max H_{t+1..t+H} − min L_{t+1..t+H}) / A_t), A = Wilder ATR14 at t. H = 12 (primary) and 60 (secondary), on both TFs.
- **Baseline B1 (doc 08):** 1, ln(ATR5_t/ATR14_t), ln(ATR14_t/ATR100_t), clock_t. clock_t = ln of the mean over k = 1..H of P_d(slot(t+k)), where P_d(s) is the mean of TR/A_{−1} at slot s over the 20 sessions before t's session d (min 10). Only past sessions enter P_d; the future slot identities come from the calendar.
- **Baseline B2 (price only, stricter):** B1 + ln(TR_t/A_t) + ln(TR_{t−1}/A_t).
- **Volume block V:** ln RVOL_t (E10 mean baseline, clipped to ±3); ln RVOL5_t = ln(Σ last 5 bars' V / Σ their slot baselines); ln CRVOL_t = ln(session-to-date V / mean session-to-date V at the same slot over the previous 20 sessions).
- **Estimation:** OLS on IS. OOS R² = 1 − SSE/Σ(y − ȳ_IS)². ΔR² = R²(B+V) − R²(B), with a block-bootstrap CI over OOS session days (5m) or ISO weeks (1h), coefficients frozen.
- **H9.1 (primary, Holm over the 2 TFs):** ΔR²(B1+V vs B1) ≥ 0.02 at H = 12 on 5m and 1h, CI lower bound > 0, same sign IS (in-sample ΔR²). Pass needs both TFs.
- **H9.2 (secondary):** ΔR²(B2+V vs B2) ≥ 0.01 at H = 12 on both TFs, CI excluding 0.
- **Degradation (descriptive, metric fixed in advance):** retention = ΔR²(substitute)/ΔR²(native volume), same model and split.
  - (i) 6E, 6B, M6E, M6B 5m built from the 1-second files (T1): native volume vs tick count (1-second bars whose close changed) vs active seconds. Split first half / second half in time.
  - (ii) BTC 1h: fit 2024, test 2025-01-01 → 2025-11-20. Native Binance base volume (B2) vs Binance trade count vs Bitstamp volume (D2). Slot = UTC hour.
  - Reading: a substitute "keeps" the feature if retention ≥ 0.7 where the native ΔR² CI excludes 0; otherwise it is down-weighted.

### E4. Gating rules on natural data
- **(a) ATR-scaled interleave detector (VX-08-8).** Event at bar t: |C_t − C_{t−1}| > 1.5·A_{t−1} and |C_{t+1} − C_{t−1}| ≤ 0.1·|C_t − C_{t−1}|. Rate per 1,000 bars. Positive control: raw GC 1h (amt_data). Clean series: amt_data ES, NQ, YM, RTY, CL 1h; N1 NQ 1h; B1 and B2 BTC 1h. **Pass (doc 08): ≥ 20 per 1,000 on raw GC 1h and ≤ 2 per 1,000 on every clean 1h series.** Descriptive: x = 1.0 and 2.0; raw GC 1-minute; the data lab's cleaned GC 1h and 1m (evidence on whether its repair removed the interleave); clean 1-minute C1 series.
- **(b) Missing and zero volume on natural feeds.** Rules over the last 100 bars as in Q5d: NO-VOLUME (all `na`, or Σ of the last 50 = 0), ZERO-HEAVY (zero share > 10%), CONSTANT (zero variance, or ≥ 20 identical consecutive values). Clean series (expected unflagged): C1 ES, NQ, YM, RTY, CL 1m; N1 NQ 5m; EURUSD 15m and 1h broker files; B2 Binance 1h. Known-bad: D3's zero stretch; Bitstamp 1m and 1h (zero-volume bars = no trade or outage). **Pass: false-positive flag rate ≤ 1% of bars on every clean series, and ≥ 95% of the bars inside zero runs of ≥ 100 bars flagged (NO-VOLUME or ZERO-HEAVY).** Detection lag (bars from a run's start to the first flag) reported. Bitstamp: flagged share by year (descriptive).
- **(c) Roll-window RVOL depression (VX-08-11).** C2 1h ES, NQ, YM, RTY, unadjusted, with the 4 vendor rolls in ROLL_UTC (16 roll events). Hourly RVOL (E10 mean baseline; median baseline reported too). Windows: PRE = the 2 sessions before the roll bar's session; POST = the roll session and the 2 after. Metric: median RVOL in the window, pooled and per symbol. Rule (doc 08): ≤ 0.8 → keep a roll-window exclusion for that window; 0.9-1.1 → no exclusion needed; in between → inconclusive. Caveat: the vendor's roll dates are not TradingView's; the result describes this feed.
- **(d) Median-baseline cut-off portability (VX-08-2, second part).** On C1 ES, NQ, YM, RTY, CL 5m, plus C2 1h and N1 1h: class shares with the mean baseline (≥ 1.5, < 0.8) vs the median baseline (≥ 1.75, < 0.93). Pass: every class share within ±3 pp per instrument; κ reported.

### E5. Instrument hold-out of the only Q1 cells that showed anything (VX-08-1, VX-08-5, H1.4)
- **Instruments, chosen by data-quality rules only (before any outcome):** data-lab 1-minute CME files with ≥ 30,000 bars and an off-contract share < 0.5%, excluding micro/mini duplicates of instruments already used, GC and the C1 five. Result: 6A, 6B, 6C, 6E, 6J, 6N, 6S, HG, HO, NG, SI, TN, UB, ZB, ZF, ZN, ZT, ZC, ZM, ZS, ZW (21). The same calendar period as C1 (2026-01 to 04-15), but instruments never used in Q1: an instrument hold-out, not a time hold-out.
- **Bars:** 1-minute → 5m in ET. Session = ET date of ts + 6 h. Events, barriers, horizon (24 bars) and outcome e exactly as A3.
- **Features:** VPCT (as A2); RVOLmed = V_t / median of V at the same HH:MM slot over the previous 20 sessions (min 10); classes high ≥ 1.75, low < 0.93 (doc 08 defaults).
- **Hypotheses (Holm over 3), pooled over instruments:**
  - HF1 (VX-08-1): REJECT, e(RVOLmed < 0.93) − e(RVOLmed ≥ 1.75) ≥ +3 pp. Strata: instrument × clock bucket (Asia 18-03, London 03-09:30, US 09:30-17 ET) × range tercile.
  - HF2 (H1.4 replication): REJECT, e(VPCT ≥ 0.8) − e(VPCT ≤ 0.4) ≤ −3 pp. Strata: instrument × range tercile.
  - HF3 (VX-08-5): HOLD, e(RVOLmed ≥ 1.75) − e(RVOLmed < 0.93) ≥ +3 pp. Strata: instrument × range tercile.
  - Range-tercile cuts per instrument and class, from that instrument's own resolved events (no IS block exists).
- **Statistic and CI:** the weighted stratified difference of `common.strat_boot`. Bootstrap clusters = session dates, shared across instruments so that cross-instrument correlation is respected.
- **Pass:** pooled difference in the stated direction with |·| ≥ 3 pp, 95% CI excluding 0, Holm p < 0.05, and the same sign in a majority of the instruments that have ≥ 20 events in each group. Fail action as doc 08: drop the cell.

### E6. VWAP band coverage of traded volume (VX-08-4b; descriptive plus one hypothesis)
- N1 NQ, full ETH sessions. Reference = the session's 1-minute volume, each bar spread uniformly over [L, H].
- Bands at the session close from chart TFs 1m, 5m and 1h, in two forms:
  - standard: hlc3 point mass, σ² = Σ V p²/ΣV − VWAP²;
  - moment-consistent: σ_u² = Σ V [(H − L)²/12 + (m − VWAP_u)²]/ΣV, with m = (H + L)/2.
- Coverage_k = the share of reference volume inside VWAP ± kσ, for k = 1, 2. Median and IQR over sessions; Gaussian reference 68.3% and 95.4%.
- **Hypothesis (doc 08):** at k = 1, the median 1h-chart coverage is within 5 pp of the 5m-chart coverage for σ_u, and not within 5 pp for the standard σ. Pass as stated.

### E7. Variants and multiplicity
The E-section adds 3 confirmatory families: H9 (2 tests, Holm), E4a (1 rule), E5 (3 tests, Holm). Everything else is descriptive with BH where several cells are compared. Variant count reported in F.

---

## F. EXTENSION RESULTS (2026-11-30; section E is unchanged: from its header to this one it equals `out/prereg_sectionE.txt`, SHA-256 96a520d1…)

Scripts: `e1_holm9.py`, `e2_delta_truth.py`, `e3_range_volume.py`, `e4_gating.py`, `e5_fresh_instruments.py`, `e6_vwap_bands.py`, exploratory `x3_volume_collapse.py`, helpers `ext_common.py`. Outputs: `out/e*.txt`, `out/x3_volume_collapse.txt`, run logs `out/e*_run.log`. System python3 (numpy 2.5, pandas 3.0) with `-I`, under `nice -n 10`.

### F0. Resume verification
- All 8 scripts of sections A-B (q1, q1_groupmeans, q2-q5, x1, x2) were re-run. Every output is byte-identical to the stored one (`diff` empty).
- The numbers spot-checked in B1-B3 and B5 (all primary cells, the replication extremes, the H2.2 coefficients, every Q5 rule result) match their outputs.
- B4 had two over-broad ranges. Chart-bar sign agreement is 52-74% (not 58-74%) once the thin M6B and MET are included. Chart-bar BVC's linear partial r reaches 0.57 on thin contracts (not ≤ 0.26). Both are corrected in place and marked.
- `apexstats.py` and `e10lib.py` give identical Holm, BH, Wilson and Wilder-ATR values.

### F1. Cross-question Holm (A8)
| H | raw p | Holm over 9 |
|---|---|---|
| H1.1 | 0.565 | 1.000 |
| H1.2 | 0.658 | 1.000 |
| H1.3 | 0.084 | 0.672 |
| **H1.4** | 0.005 | **0.045** |
| H2.1 | 0.108 | 0.756 |
| H2.2 | 0.618 | 1.000 |
| H2.3 | 0.965 | 1.000 |
| H3.1 | 0.665 | 1.000 |
| H3.2 | 0.799 | 1.000 |

H1.4 survives the 9-test Holm at 5%, just. F5 shows it does not replicate on new instruments.

*(R10 correction: the raw p values come from 2,000 bootstrap resamples at one seed. H1.4's 0.005 is at the lucky end of its Monte Carlo spread. With 50,000 resamples, two independent implementations give p = 0.0083 and 0.0080, so Holm over 9 = 0.075. Over 100 seeds of 2,000 resamples, 9p < 0.05 in only 17% of them. **H1.4 does not survive the 9-test Holm.** It still passes the pre-registered within-Q1 Holm, 4 × 0.0083 = 0.033, but with ISO-week instead of session-day blocks p = 0.019 and Holm(4) = 0.077. The other eight rows do not change in substance (`out/r10_bootp.txt`).)*

### F2. What candle "delta" can and cannot recover (Q4b, Q4c)
- **Q4c, CME, reference = 1-second tick rule (108 cells; n 249-7,633 bars per cell).** The 20 bins of the bar's own return x alone explain R² 0.02-0.36 of the reference δ/V. Added to those bins:
  - **P1 bar sign and P2 close location add ΔR² −0.020 to +0.018 (36 cells)**: nothing beyond the bar's own return.
  - **P3 BVC on the chart bar:** 5m: 6E +0.002, MBT +0.009, 6B +0.023; the thin M6E +0.075, MET +0.155, M6B +0.235. 15m-1h: −0.005 to +0.048. On thin contracts the open is often not the previous close, so close-to-close BVC carries the gap. It is not intrabar information.
  - **Summed over 1-minute intrabars:** P4 (sign) +0.019 to +0.274; **P6 BVC and P7 tick rule +0.12 to +0.54 (all 36 CIs exclude 0; lowest lower bound +0.034).** These are gains against a path-based reference.
- **Q4b, BTC, truth = Binance BTCUSDC taker delta, 2024-01-01 → 2025-11-20 (16,547 hours / 4,127 four-hour bars). Proxies from Bitstamp 1-minute bars** (cross-venue; 1h log-return correlation 0.9985).

  | Chart | Hourly-candle proxies (Binance or Bitstamp): sign agreement / ΔR² over own-return bins | 1-minute-intrabar proxies I1-I6: sign / ΔR² | R² of own-return bins |
  |---|---|---|---|
  | 1h | 62.4-66.0% / −0.0006 to +0.0032 | 55.2-64.3% / −0.0043 to +0.0086 | 0.186 |
  | 4h | 60.6-63.1% / −0.0012 to +0.0005 | 54.5-61.4% / −0.0040 to +0.0091 | 0.124 |

  - Best intrabar proxy vs best candle proxy: −1.7 pp at 1h, −1.6 pp at 4h. Its ΔR² is +0.0026 / +0.0051. **The pre-stated rule (≥ +5 pp and ΔR² ≥ 0.05) is not met: against true aggressor flow, candle delta, even from 1-minute intrabars, is a re-expression of the price path.**
  - The pure-path equal-weighted tick rule (I4) is the worst: 55.2% and 54.5% sign agreement.
- **Reading.**
  - The 72-88% CME "agreement" and its large ΔR² measure two path-based estimates agreeing at different resolutions. They say little about who initiated the trades. Against true aggressor flow, the path explains about 19% of δ/V at 1h through the bar's own return, and the 1-minute path adds under 1%.
  - Caveat: the 1-minute path and its volume weights came from Bitstamp, not Binance. Whether Binance's own 1-minute bars do better is untested; the proxy blocks Binance downloads.
  - What a candle "delta" can tell: the direction and size of the bar's own move, re-expressed (r 0.25-0.36 with true δ/V at 1h-4h). What it cannot tell: aggressor imbalance beyond that, absorption, iceberg or passive flow, or anything predictive (B4: even true delta adds nothing to next-bar returns).
  - `request.footprint()` (Premium/Ultimate plans only, one call per script) also classifies lower-timeframe volume as "buy"/"sell" from intrabar price action [docs: concepts/other_timeframes_and_data.md 2617-2642]. It is the same proxy class, not exchange aggressor data.

### F3. Volume in the range forecast (VX-08-9) and its degradation on substitute volume
| N1 NQ | H | OOS R² B1 (ATR ratios + clock) | + volume block | ΔR² [95% CI] | IS ΔR² | over B2 (+ recent TR) |
|---|---|---|---|---|---|---|
| 5m | 12 | 0.3081 | 0.3151 | **+0.0069 [+0.0032, +0.0102]** | +0.0070 | +0.0057 [+0.0020, +0.0090] |
| 5m | 60 | 0.4414 | 0.4628 | +0.0215 [+0.0104, +0.0313] | +0.0203 | +0.0208 [+0.0099, +0.0305] |
| 1h | 12 | 0.4209 | 0.4264 | **+0.0055 [+0.0026, +0.0085]** | +0.0020 | +0.0014 [−0.0001, +0.0029] |
| 1h | 60 | 0.1206 | 0.1226 | +0.0020 [−0.0015, +0.0056] | +0.0007 | +0.0007 [−0.0026, +0.0041] |

- **H9.1 FAIL:** significant on both TFs (Holm p 0.001), but far below the 0.02 materiality bar. **H9.2 FAIL:** 1h adds nothing beyond the recent true ranges.
- At the secondary horizon (5m, 60 bars = 5 h) the volume block reaches +0.02, stable IS/OOS.
- **The clock does most of the work.** Without the clock term, the volume block appears to add +0.028 (5m H = 12) and +0.095 (1h H = 12). Clock-free tests overstate volume's value; this explains the study's "≤ 3 pp at 1H" (`wyckoff_sd` 2.7d) and extends it to 2022-2025 with a clock baseline.
- IS coefficients (5m H = 12): ln RVOL +0.045, ln RVOL5 −0.094, ln CRVOL −0.068. A heavy bar slightly widens the next hour. A heavy session-to-date pace narrows it relative to an ATR that has already risen.
- **Degradation.** The native volume block is not detectable in either short sample, so the pre-stated retention ratio is undefined:
  - 6E, 6B, M6E, M6B 5m (5 weeks): ΔR² −0.042 to +0.002, all CIs include 0. Tick count and active seconds give the same ≈ 0 (−0.038 to +0.006).
  - BTC 1h (2025 OOS): Binance volume +0.0033 [−0.0005, +0.0070]; Binance trade count +0.0039; Bitstamp volume +0.0019.
  - Reading: on these feeds the feature has nothing measurable to lose. The degradation that matters is the class-level disagreement of Q5 (κ, 38.5% cross-venue flips).

### F4. Gating rules on natural data
- **(a) ATR-scaled interleave detector (x = 1.5·A): FAIL, narrowly.**
  - Raw GC 1h: 43.3 per 1,000 bars (262 events).
  - Clean 1h series: CL 0.44, BTC 0.48 / 0.48, ES 1.28, NQ 1.28, N1 NQ 1.37, RTY 1.60, **YM 2.08 (13 events) > 2**.
  - Clean 1-minute series: 0.32-1.45. Raw GC 1-minute: 3.52.
  - **Evidence on the GC repair:** the data lab's rebuilt GC 1h has 0.00 (1,072 bars), and its cleaned GC 1-minute has 0.96, inside the clean 1-minute range. The lab's off-contract removal eliminates the interleave signature.
  - The separation is about 20×, so a threshold near 10 per 1,000 would split every series here. That threshold is post hoc and stays unvalidated: Debug warning only.
- **(b) Missing and zero volume: PASS.**
  - False flags 0.000% on all 9 clean feeds: C1 ES/NQ/YM/RTY/CL 1m, N1 5m, EURUSD broker 15m and 1h, Binance 1h.
  - MNQ_SK zero stretch (16,422 bars): 99.40% flagged (the rest is window warm-up, D10).
  - Bitstamp 1m: 1,060 zero runs of ≥ 100 bars (256,700 bars), 99.94% flagged, median lag 0 bars. Outside those runs, 31% of Bitstamp minutes are still ZERO-HEAVY (a thin single-venue minute feed).
  - Bitstamp 1h: ZERO-HEAVY on 86.8% of 2012 hours, 4.0% of 2013, 0% from 2014.
- **(c) Roll window (16 vendor switches, median baseline).**
  - Pooled PRE (2 sessions before) 0.986 → no pre-roll exclusion needed. Pooled POST (switch session + 2) 0.698 → keep a post-switch exclusion. All-other-bars control: 1.02.
  - *(R10: 7 of the 16 POST windows are the collapsed early switches (0.003-0.008), and they set the pooled median. On the 8 normal Dec/Mar switches the POST median is 0.80 (0.67-1.06), which sits exactly on the ≤ 0.8 rule boundary. The "keep" decision is therefore not robust. Pine has no historical switch marker anyway (G1), so no exclusion can be built; what remains is a mild post-switch RVOL depression of about 20% that the COLLAPSE gate does not catch.)*
  - Two of the four switches (2025-06 and 2025-09) are early. The series sat on a contract that was not yet liquid until roll week:
    - POST RVOL 0.003-0.008 for all four indices in September, and for NQ, YM and RTY in June;
    - ES had already switched by 2025-05-22. Its June PRE window is the collapsed one (0.07), and its June POST value (2.98) is liquidity returning against a collapsed baseline;
    - ES session volume was 2.9k-30k contracts from 09-01 to 09-11, against 0.9-1.4M normally.
  - The Dec and Mar switches show POST 0.67-1.06.
  - This is a property of this vendor's roll rule. TradingView's roll rule was not tested, and `syminfo.current_contract` is a `simple string` (one value for the whole chart), so it cannot mark historical switches.
- **(d) Median-baseline cut-off portability: FAIL.** 6 of 11 series fall outside ±3 pp: YM 5m, RTY 5m, CL 5m (high share 24.0% vs 32.8%), NQ 1h, CL 1h, N1 1h. κ between the two class definitions is 0.75-0.86. Fixed cut-offs do not transfer.
- **X3 (exploratory): RVOL-collapse gate = median RVOLmed over the last session < 0.2.**
  - Truth: sessions whose volume is below 10% of the trailing-20 median, excluding short sessions.
  - Multi-session collapses: the June and September 2025 switches on each index (8 episodes, 4-11 sessions each) and one 2-session CL episode. The gate flags 87.1-94.2% of their bars (CL 100%) after a lag of 11-22 1h bars (about one session).
  - Single-session holiday lows (Thanksgiving, Good Friday, Presidents' Day, 4 July) are not flagged on N1 or C1, and only in their last few bars on the vendor 1h files.
  - Other bars flagged: 0.65-1.39% on the vendor 1h files, 0.000% on N1 (5m, 1h) and the C1 1-minute files.

### F5. Instrument hold-out of the Q1 cells (21 new CME instruments; 9,705 resolved events; 5m; 2026-01 to 04-15)
- **Base rates:**
  - HOLD (close beyond the level) e = **−4.8 pp [−6.2, −3.5]** (n 4,748). Pooled over these FX, rate, grain, energy and metal contracts, breakouts are reversed more often than geometry implies; on N1 NQ the figure was +0.1. Not split by asset class.
  - *(R10 correction: this base rate is a **tick-discreteness artefact**, not a market property. On these contracts the median 5m ATR is only 1.6-9.0 ticks for 18 of 21 (HG 15, SI 54, HO 137). A barrier at U is reached only at the first tick ≥ U, and D only at the first tick ≤ D, so both effective barriers sit farther out than the continuous g = (C − D)/(U − D) assumes. With the driftless baseline computed on the tick grid (g', barriers rounded outward), HOLD e = −0.95 pp [−2.34, +0.38] and REJECT +0.12 [−1.71, +1.84]. For events with ATR < 10 ticks the bias is −6.1 → −1.2 pp. N1 NQ (median 45 ticks) is unaffected: H1.1-H1.4 move by ≤ 0.06 pp (`out/r10_e5_checks.txt`, `out/r10_misc.txt`).)*
  - REJECT +1.4 [−0.5, +3.1] (n 4,957).
- **corr(ln RVOLmed, range/ATR) = 0.30** at events.
- **Primary family (Holm over 3), all FAIL:**

  | H | Pooled stratified difference [95% CI] | Holm p | Sign agrees |
  |---|---|---|---|
  | HF1 (VX-08-1), REJECT, low − high RVOLmed, clock × range strata | +1.7 pp [−3.2, +6.6] | 1.00 | 13/21 |
  | **HF2 (H1.4 replication)**, REJECT, high − low VPCT | **−1.4 pp [−6.0, +3.2]** | 1.00 | 14/21 |
  | HF3 (VX-08-5), HOLD, high − low RVOLmed | +4.2 pp [−0.4, +8.6] | 0.228 | 16/21 |

- Descriptive: HF2 with clock × range strata −1.9 [−7.8, +3.9]. 67.1% of low-VPCT rejections fall in Asia hours (N1: 91%).
- **Decision (pre-registered fail action): the sweep-volume cell is dropped.**
- Breakout volume has now leaned positive in Q1 OOS (+1.7 n.s.), C1 NQ/RTY (+18 / +16), C1 ES (+8) and E5 (+4.2, 16/21), but not in C1 YM (−11.5). It has never passed a confirmatory test, so it stays a ledger curiosity. A true time hold-out (data after 2026-04-15) is the only remaining test.
- *(R10, sensitivity, not pre-registered; verdicts unchanged.)*
  - Part of HF3 is the same tick artefact. High-RVOL breakouts have a larger ATR in ticks (median within-instrument ratio 1.21), so they suffer less of the bias. With g', HF3 is +3.3 pp [−1.2, +7.8], 15/21.
  - The vendor series also sits on a non-front contract in the first sessions of several files: FX 03-09 to 03-11, ZC and ZW in late January, rates 02-23 and 02-24, and NG in its expiry week. Session volume is 13-30% of normal, and those sessions enter later events' RVOL baselines. Rebuilding RVOLmed without them changes it by a median 0-8%. HF1/HF2/HF3 become +2.2 / −0.7 / +3.4 pp, all CIs include 0, Holm ≥ 0.57 (g', `out/r10_e5_cleanbase.txt`).
  - The HF3 lean sits in FX: +10.1 pp [+0.4, +19.3] on 6/7 FX contracts vs +1.4 pp [−4.0, +7.0] on the 14 others. That is a post-hoc slice and is not evidence for any rule.

### F6. VWAP band coverage of traded volume (N1 NQ, 734 full ETH sessions; median [IQR])
| Chart | standard ±1σ | standard ±2σ | moment-consistent ±1σ | moment-consistent ±2σ |
|---|---|---|---|---|
| 1m | 64.9% [60.7, 68.9] | 96.8% [94.9, 98.8] | 65.1% [60.8, 69.0] | 96.8% [94.9, 98.8] |
| 5m | 64.2% [60.4, 68.1] | 96.5% [94.4, 98.6] | 65.2% [60.9, 68.9] | 96.8% [95.0, 98.8] |
| 1h | 58.5% [54.5, 63.7] | 93.9% [90.3, 96.8] | 66.6% [61.6, 70.3] | 97.4% [95.7, 99.1] |

- **PASS:** at ±1σ the 1h-vs-5m gap is 1.4 pp for σ_u and 5.6 pp for the standard σ.
- On 1h charts the standard σ is 8% smaller than on 1m charts (median ratio 0.918); σ_u is 1.018.
- The bands are not Gaussian: ±1σ holds about 65% of volume and ±2σ about 97%. They are labelled with these measured coverages, never as probabilities.

### F7. Variants and multiplicity (section E)
- **Confirmatory families:**
  - H9: 2 tests (Holm); FAIL.
  - E4a: 1 rule; FAIL.
  - E4b: 2 rules; PASS.
  - E4d: 1 rule; FAIL.
  - E5: 3 tests (Holm); all FAIL.
  - E6: 1 hypothesis; PASS.
  - E4c: a decision rule; PRE no exclusion, POST keep.
- **Descriptive cells:** Q4c 108; Q4b 24; E3 8 + 4 clock-free + 15 degradation; E4a 57; E4b 12 series; E4c 32 windows × 2 baselines; E4d 11; E5 21 × 4 per-instrument cells; E6 12; X3 12 series × 1 gate setting.
- **Nothing was tuned.** Every threshold was fixed in section E or doc 08, and X3 ran one setting.
- **Whole-experiment count:**
  - Section A: 9 primary tests, 1 pass (H1.4, which then failed its hold-out).
  - Section E: 10 confirmatory tests or rules (H9 ×2, E4a, E4b ×2, E4d, E5 ×3, E6), 3 pass (E4b ×2, E6), plus the E4c decision rule.

## G. DELIVERABLE: volume features for APEX (include, gate, exclude)

Evidence keys refer to sections B and F of this report. "Weight" means weight in the Bias, Draw, Setup and Forecast scores (spec 13). A feature with zero weight can still be computed, displayed, used as a normaliser, or logged as a shadow-ledger cell.

### G1. The volume-trust gate (computed first; one weight wV per volume group, applied once at the group level)
The weights 1.0 / 0.6 / 0.4 / 0 are design values taken over from atlas doc 08 §3.1 and atlas-01. E10 supports their **ordering** (exchange volume > single venue ≈ tick proxy > none) but does not estimate the numbers.

| Rule (known at bar t) | Pine v6 detection | Action | Evidence |
|---|---|---|---|
| Feed type FULL | `syminfo.type == "futures"` | wV = 1.0 | Exchange-matched volume. Every positive result in this report comes from such feeds |
| Feed type PROXY | `syminfo.volumetype == "tick"`, or `syminfo.type` is `"forex"` or `"cfd"` | wV = 0.4. RVOL classes only on ≥ 1h charts. Clock profile OK | Q5a: tick count fails as an RVOL-class substitute at 5m on 6/6 symbols (κ 0.38-0.59) and passes at 1h on 3/6. Q5c: the hourly profile matches real volume, r 0.945. *(R10: the v6 reference list of `syminfo.type` values [docs: reference/syminfo.md] has no "cfd". It does have "spot", "commodity", "swap", "spread", "option", "economic" and "fundamental", and these fall to the 0.6 default in the sketch. Phase 5 must check what broker CFDs and spot metals actually return. "economic" and "fundamental" should map to NONE.)* |
| Feed type PARTIAL | `syminfo.type == "crypto"` (`volumetype` "base"/"quote" sets the unit label); `"stock"`, `"fund"`, `"dr"` | wV = 0.6. Label "single-venue volume" on crypto | Q5b: two BTC venues κ 0.47, RVOL class differs on 38.5% of event bars. Stocks: untested (no data) |
| Feed type NONE | `syminfo.type == "index"`, or the NO-VOLUME rule below | wV = 0. VWAP falls back to TWAP, labelled. Profile falls back to TPO | — |
| `volumetype` "n/a" | — | **Never** read as "no volume": the docs say it is set "on some symbols only, mostly in the crypto sector" | [docs: reference/syminfo.md 837-847] |
| NO-VOLUME | all `na(volume)` over 100 bars, or `math.sum(nz(volume), 50) == 0` | wV = 0; every volume readout "n/a" | E4b: 0% false flags on 9 clean feeds; 99.4-99.9% of natural zero runs flagged |
| ZERO-HEAVY | share of zero-volume bars in the last 100 > 10% | wV × 0.5; "VOL sparse" | E4b: Bitstamp 2012 (87% of hours), its thin 1-minute feed; never on clean feeds |
| CONSTANT | `ta.stdev(volume, 100) == 0`, or ≥ 20 identical consecutive values | wV = 0; "VOL constant: synthetic?" | Q5d synthetic tests; 0% false flags (E4b) |
| COLLAPSE (candidate) | `ta.median(rvol, one session of bars) < 0.2` | wV = 0 for RVOL and profile features; "VOL collapse: contract switch?" | X3, exploratory: 87-100% of contract-switch collapse bars after about one session; 0% on clean feeds; 0.65-1.4% on the vendor feed. **Validate in Phase 6 before shipping as more than a warning**. *(R10: the gate needs ≥ 10 prior sessions, so it cannot see a series that starts on a non-front contract. It also does not clean the RVOL baseline of the 20 sessions that follow. Recommendation, low cost and untested in Pine: leave COLLAPSE-flagged sessions out of the slot baselines. On the E5 files the effect is small, a median 0-8% on RVOL; see the R10 section.)* |
| Roll window | No historical switch marker exists: `syminfo.current_contract` is a `simple string` | Rely on COLLAPSE. Do not exclude the pre-roll sessions | E4c: PRE median RVOL 0.986 (no effect); POST 0.698. *(R10: 0.80 on the 8 normal switches, at the rule boundary; see F4c.)* |
| INTERLEAVED | immediate full reversals of moves > 1.5·ATR, counted per 1,000 bars | **Debug warning only** | E4a FAIL: YM 1h 2.08 vs bound 2; raw GC 1h 43.3; the data lab's repaired GC 0.00 / 0.96 |
| Warm-up | fewer than 10 prior sessions at the slot | RVOL "n/a" | A2 |

Sketch (not compiled; Phase 5 must compile and parity-test it):
```pine
// feed class from metadata (positive identification only)
string vType  = syminfo.volumetype                      // "base" | "quote" | "tick" | "n/a"
float  wFeed  = syminfo.type == "futures" ? 1.0 :
                 (vType == "tick" or syminfo.type == "forex" or syminfo.type == "cfd") ? 0.4 :
                 syminfo.type == "index" ? 0.0 : 0.6   // crypto, stock, fund, dr and unknown types: PARTIAL (unverified for non-crypto)
// empirical gates (E4b, Q5d); all use bars <= t
bool   noVol   = math.sum(nz(volume), 50) == 0
float  zeroShr = math.sum(nz(volume) == 0 ? 1.0 : 0.0, 100) / 100.0
var int same   = 0
same := volume == volume[1] ? same + 1 : 0
bool   constV  = ta.stdev(nz(volume), 100) == 0 or same >= 19   // 20 identical values
float  wV      = noVol or constV ? 0.0 : wFeed * (zeroShr > 0.10 ? 0.5 : 1.0)
// COLLAPSE (candidate): rvol = median-slot RVOL (atlas doc 08 §3.2); nSessBars = bars per session on this TF
// bool collapse = ta.median(rvol, nSessBars) < 0.2   -> wV := 0 for RVOL/profile features
```

### G2. INCLUDE
| Feature | Role and display | Weight | Gating | Evidence |
|---|---|---|---|---|
| **Volume-trust gate (G1)** | data-quality state for every volume module; status line ("VOL: futures / tick proxy / single venue / n/a / sparse / collapse?") | carries wV | — | E4b, Q5, X3 |
| **RVOL, median same-slot baseline** (N = 20 sessions, min 10) | normaliser for other volume features; readout "Vol 1.8× usual for 10:30"; thin-liquidity flag; input to COLLAPSE | **0** | wV ≥ 0.4; classes on PROXY feeds only at ≥ 1h | Q1, E5: no follow-through information. E4d: fixed cut-offs do not transfer, so class thresholds are per instrument (share-matched quantiles of its own RVOL history), or show the continuous value |
| **Session VWAP + distance in ATR** | context line and readout | **0** | wV > 0, else a TWAP fallback labelled "no volume" | Q2: H2.1-H2.3 FAIL; VWAP adds nothing beyond TWAP/EMA at 5m; E16 RG_VWAP negative after costs |
| **VWAP bands, moment-consistent σ_u** | optional display (Detailed mode), tooltip "±1σ ≈ 65%, ±2σ ≈ 97% of session volume (NQ 2022-25); not a probability" | **0** | as VWAP | E6 PASS: σ_u coverage stable from 1m to 1h; the standard σ shrinks 8% on 1h |
| **Session volume profile from ≤ 1-minute intrabars** (`request.security_lower_tf`) | VA (70%) as a zone; POC as a band ±1-3 rows when intrabars are ≥ 15m; levels are context | **0** (never targets) | wV ≥ 0.6; PROXY feeds: profile labelled "tick-weighted"; NONE: TPO fallback | Q3: naked POC and VA edges reached at the random rate; X1 fidelity: VA robust, POC fragile |
| **"Estimated buy/sell pressure (proxy)"** from 1-minute-intrabar BVC or tick rule | opt-in histogram, labelled "proxy, not order flow" | **0** | wV ≥ 0.6 and 1-minute intrabars available; off by default | B4, F2: it re-expresses the price path; vs true aggressor flow 55-64% sign agreement and ΔR² ≤ 0.009; no next-bar value even for true delta |

### G3. EXCLUDE (do not build, or never weight)
| Excluded use | Why |
|---|---|
| Volume as a breakout follow-through filter (high RVOL → continuation) | Q1 H1.1/H1.3 FAIL. E5 HF3 +4.2 pp [−0.4, +8.6] FAIL (R10: +3.4 [−1.5, +8.0] with tick-consistent geometry and clean baselines; lean concentrated in FX). Ledger curiosity only, pending a time hold-out |
| Volume at sweeps: "stopping volume", low-volume poke, effort vs result, climax weights | Q1 H1.2 FAIL. H1.4 passed on the NQ OOS block (Holm within Q1 0.033 with 50,000 resamples; R10: **not** significant over all 9 primaries, Holm 0.075) but is clock-confounded (X2) and **failed the 21-instrument hold-out** (E5 HF1/HF2). Study `wyckoff_sd` 2.6-2.7: null |
| Raw (not clock-adjusted) volume percentile as a feature | It measures the clock: 91% (NQ) and 67% (21 instruments) of low-VPCT rejections fall in Asia hours (X2, E5) |
| Fixed RVOL thresholds shared across instruments or TFs | E4d FAIL (6/11 series outside ±3 pp) |
| VWAP-stretch reversion or continuation signals; band fades; bands as targets | Q2 FAIL (all 3); E16 RG_VWAP negative after costs; study `classic_levels` T4 |
| VWAP bands described as 68% / 95% probability bands | E6: about 65% / 97%, and the standard σ depends on the chart TF |
| Naked POC or VA edges as magnets or targets; LVN "fast travel" and HVN "stall" path costs | Q3 H3.1 and H3.2 FAIL; the secondary LVN statistic has the opposite sign; study `amt_profile` |
| Candle delta, cumulative delta, delta divergence or absorption as order flow | F2/B4: proxy of the price path; no information beyond the own return against true flow; no predictive value |
| Volume as liquidity-pool size in the DOL ranking | study `orderflow_micro` B6 (null) |
| Volume block in the volatility/range forecast (M09), beyond the THIN flag | H9.1 FAIL: +0.0069 / +0.0055 OOS R² at H = 12, under the 0.02 bar; 1h adds nothing beyond recent true ranges (H9.2). The 5m/60-bar +0.02 is a Phase 6 candidate, not shipped |
| Tick count as a substitute for real-volume RVOL classes on ≤ 15m charts | Q5a FAIL at 5m on 6/6 symbols |
| Single-venue crypto volume presented as "market volume" | Q5b: 38.5% RVOL-class disagreement between venues |

### G4. What could not be tested here (open, with the reason)
- **True time hold-out** of the breakout-volume cell (VX-08-5) and the clock-adjusted sweep cell (VX-08-1). No local data after 2026-04-15 except 12 MNQ RTH sessions.
- **Same-venue 1-minute truth test** (Binance 1-minute klines with taker volume). The proxy blocks data.binance.vision and api.binance.com (403).
- **Broker tick volume vs futures volume in the same weeks** (VX-08-6) and a **3-venue crypto composite** (VX-08-7). No overlapping data; Dukascopy and Coinbase are also blocked.
- **Pine-Python parity** of RVOL, profile and `ta.vwap` bands (VX-08-2/3/4a): Phase 5, needs the compiled script.
- **The COLLAPSE gate and an ATR-scaled interleave threshold** need validation on a second vendor or on TradingView's own continuous contracts (Phase 6).

### G5. Note for the atlas owner (doc 08)
Doc 08 cites E10 and should absorb sections E-F: drop `SWP_VOL` (§3.16, E5); keep `BRK_VOL` a curiosity (§3.15, E5 HF3); move from fixed 1.75/0.93 cut-offs to per-instrument calibrated cut-offs (§3.2, E4d); add the measured band coverage and the σ_u preference (§3.8, E6); add the COLLAPSE candidate and the GC-repair evidence (§3.1, E4a, X3); delta = path re-expression against true flow (§3.x, F2); volume stays out of M09 (VX-08-9 = H9.1 FAIL). *(R10: also correct the citation "H1.4, Holm 0.045" to Holm(9) 0.075 / Holm(4) 0.033 wherever it was copied; EVIDENCE_LEDGER row 108 carries it. Any experiment that uses the continuous barrier geometry g on contracts whose ATR is under about 10 ticks should check the tick-consistent g' first.)*

---

## Red-team verification (R10)

Verifier R10, 2026-12-04. The work started in an earlier, interrupted R10 pass (2026-11-30 and 2026-12-03) and was finished here. Every result below was re-read from its output file today. Scripts are in `apex/validation/python/experiments/E10_volume_vwap/r10/` and outputs in `out/r10_*.txt`. Run them with `python3 -I`, system numpy 2.5 / pandas 3.0.

### R1. What was reproduced

**Byte-for-byte re-run.** All 15 scripts (q1, q1_groupmeans, q2-q5, x1-x3, e1-e6) were re-run on 2026-12-03 in an isolated copy where only the paths changed. All 15 outputs are byte-identical to the stored `out/` files; I compared them today.

**Pre-registration integrity.**
- The SHA-256 of sections A and E as they stand today equals the stored hashes: 94542a8f… frozen 2026-11-27T09:58:31Z, and 96a520d1… frozen 2026-11-30T09:52:57Z.
- Section A in the first commit of this report (0b8c3c9, 2026-11-28) equals the frozen text, and that commit contains no results.
- The first section-E output was written at 09:53:10Z, 13 s after section E was frozen.

**Independent re-implementation of the Q1 primary family** (`r10_q1_independent.py`). It shares no code with E10 and was built from the text of A2/A3 alone: own loader, Wilder ATR, RVOL, VPCT, swings, PDH/PDL, barrier race, range strata and session bootstrap.
- Resolved events are 11,350, identical to E10's 2,915 + 2,862 + 2,801 + 2,772.
- OOS stratified differences (E10 in brackets): H1.1 +1.30 (+1.7); H1.2 −1.54 (−1.3); H1.3 +4.16 (+4.2); H1.4 −6.31 [−11.02, −1.42] (−6.3 [−11.2, −1.7]).
- The IS values agree within 0.1 pp. Group sizes are identical for H1.3/H1.4 and within 3 for H1.1/H1.2.
- The small H1.1 gap comes from an ambiguity in A2. "Previous 20 sessions" (missing slot = no observation) and E10's "previous 20 occurrences of the slot" give different RVOL on 9.4% of events. It is immaterial.

**Numbers against outputs.** Every number in B1, F1-F6 and X3 that R10 checked matches its output file. That covers the B1 primary table, all Q4b/Q4c ranges in F2, the F3 table and degradation ranges, F4 (a)-(d), the F5 table and the F6 table. Q5 and X1 were checked only through the byte-identical re-run.

**Data conventions** (`r10_data_conventions.py`):
- N1 is close-labelled: bars at 17:00 are present and none at 18:00, so the −1 min shift is right. The recomputed ETH VWAP equals the file's (median |diff| 2.5e-6).
- N1 1h vs the vendor NQ 1h: log-return correlation 0.996 at lag 0 and about 0 at ±1 h. No hour offset; DST is handled.
- The vendor 1-minute files halt at 17:00-17:59 ET, so the UTC → ET conversion is right in both DST regimes.
- The data-lab NQ 1m equals the amt_data NQ 1min on all 83,919 bars.
- Binance vs Bitstamp 1h returns: correlation 0.9985 at lag 0 and about 0 at ±1, so the Q4b alignment is right.
- N1 prices are 100% on the 0.25 grid.
- The A1 statement that no ES/NQ/GC/RTY tick files exist is correct; the task brief was wrong about this.

### R2. Lookahead, leakage and design audit (code read line by line)
| Item | Finding |
|---|---|
| Pivots | Swing i needs bars i+1..i+5; it becomes the active level after bar i+5 has been tested, so the first possible trade-through is at i+6. OK |
| PDH/PDL | From the completed prior session. OK |
| Q1 outcome | Barriers use ATR[t−1], the race starts at t+1, RVOL/VPCT use V ≤ t, and the range terciles are cut on IS. OK |
| Q2 | VWAP, σ and TWAP are session-cumulative; EMA is causal; ATR is at t; the forward window stays inside a segment. OK |
| Q3 | ATR_D from prior sessions; "naked" is checked against touches before the observation open; the survival baseline is a baseline, not a feature. OK |
| Q4 / E2 | BVC σ from the prior 100 bars (`shift(1)`); M0 bin edges from the first half; ΔR² on the second half with frozen coefficients. OK |
| E3 | Clock factor from the previous 20 sessions only (`rolling().shift(1)`) plus calendar slot identities; target t+1..t+H; volume ≤ t. **No purge** at the IS/OOS boundary. R10 re-fitted with the last H IS rows dropped: ΔR² is unchanged (5m H=12 +0.00693 → +0.00693; 1h H=12 +0.00545 → +0.00544; `out/r10_misc.txt`) |
| E4a | The detector uses C_{t+1}. That is fine for a rate per 1,000 bars, but a Pine version fires one bar late. Not stated in G1; noted here |
| HTF | No HTF values are used anywhere |
| Normalisation | No full-sample statistic enters any feature. (R10's own collapse filter uses a full-sample median, but only as an analysis-side data filter) |
| CIs | All are block bootstraps: session days for intraday, ISO weeks for 1h, session dates shared across instruments in E5. No i.i.d. CI on overlapping windows. Wilson is used only for single proportions |
| Rolls | N1 back-adjusted; C1/C2 roll and gap guards; E5 data-lab level-shift segments. OK, but see R3.4 on volume regimes |
| GC | Excluded from Q1-Q3 and E5. Used only as the E4a positive control; the repaired data-lab GC is reported separately. OK |
| Variants | The code runs exactly what B (header), D and F7 list; no undisclosed variant was found |

### R3. Problems found and what was corrected (marked "(R10)" in the text)
1. **"H1.4 survives Holm over 9 (0.045)" is a Monte Carlo artefact** (F1, C1, G3; also copied to EVIDENCE_LEDGER row 108).

   With 50,000 resamples, E10's code gives p = 0.0083 and the independent code gives 0.0080. Three fresh seeds at 20,000 resamples give 0.0079-0.0095 (`out/r10_h14_seeds.txt`). Over 100 seeds of 2,000 resamples, the median is 0.0080 [0.0030, 0.0160] and 9p < 0.05 in 17% of them. The high-precision Holm values:

   | H | p (50,000) | Holm (9) |
   |---|---|---|
   | H1.1 | 0.567 | 1.000 |
   | H1.2 | 0.623 | 1.000 |
   | H1.3 | 0.083 | 0.665 |
   | **H1.4** | **0.0083** | **0.075** |
   | H2.1 | 0.122 | 0.851 |
   | H2.2 | 0.597 (20,000) | 1.000 |
   | H2.3 | 0.971 | 1.000 |
   | H3.1 | 0.732 | 1.000 |
   | H3.2 | 0.798 | 1.000 |

   The pre-registered rule is Holm within Q1, and H1.4 still passes it (0.033). That pass is fragile: with ISO-week blocks p = 0.019 and Holm(4) = 0.077. Purging the first OOS session changes nothing (−6.14 pp [−10.71, −1.61]). H1.4 has already failed its hold-out (E5), so no decision changes.
2. **The E5 HOLD base rate of −4.8 pp is a tick-discreteness artefact** (F5).
   - On 18 of the 21 hold-out contracts the median 5m ATR is 1.6-9.0 ticks. Barriers are reached only on the grid beyond them, so the continuous g overstates P(continuation first). Mean g is 0.741 vs 0.702 on the grid.
   - With g' (gambler's-ruin probability on the tick grid, barriers rounded outward), HOLD is −0.95 pp [−2.34, +0.38] and REJECT +0.12 pp [−1.71, +1.84].
   - By ATR bucket: < 10 ticks (n 3,626) goes from −6.1 to −1.2 pp; 10-30 ticks (n 570) stays at −4.7; ≥ 30 ticks (n 552) is +4.6. The last two are small cells without CIs, and they offset each other.
   - The primary N1 NQ data are unaffected: median ATR is 45 ticks, and H1.1-H1.4 move by ≤ 0.06 pp.
3. **HF3 (breakout volume) is weaker than reported** (C1, F5, G3).
   - High-RVOL breakouts have a 1.21× larger ATR in ticks within each instrument, so they carry less of the artefact.
   - With g', HF3 is +3.3 pp [−1.2, +7.8] (15/21). With a clean RVOL baseline as well (R3.4), it is +3.4 pp [−1.5, +8.0], Holm 0.573, 15/21.
   - The lean is in FX: +10.1 pp [+0.4, +19.3] on 6/7 FX contracts vs +1.4 pp [−4.0, +7.0] on the 14 others. That is a post-hoc slice. "Leans positive on 16/21 instruments" should not be read as support.
4. **Non-front-contract volume regimes in the E5 files** (new; extends X3).
   - The vendor series sits on a contract that is not yet front, or is expiring, for 1-9 sessions on 17 of 21 instruments. Session volume in those sessions is 13-30% of the median: FX 03-09 to 03-11 on M26; ZC/ZW late January on K26; the five rate contracts 02-23 and 02-24 on M26; HG 02-18 and 02-19; NG 03-25 and 03-26 in its J26 expiry week. HO, SI, ZM and ZS have none.
   - These sessions enter later events' 20-session RVOL baselines. Rebuilding RVOLmed without them (`r10_e5_cleanbase.py`) changes it by a median 0-8%. HF1/HF2/HF3 become +2.2 / −0.7 / +3.4 pp, all CIs include 0, and every verdict is unchanged.
   - The COLLAPSE gate (G1) cannot catch a series that starts on such a contract, because it needs 10 prior sessions. It also does not clean the baseline that follows; G1 now recommends leaving flagged sessions out of the baselines.
   - The interrupted R10 pass tried a cruder check, dropping every event within 20 sessions of a collapse (`r10_e5_checks.py` (b), HF3 +0.1 pp). That removes 75-82% of the FX events and confounds the question; it is superseded.
5. **E4(c): the pooled POST median of 0.698 is set by the 7 collapsed early-switch windows.** On the 8 normal Dec/Mar switches the POST median is 0.80 (0.67-1.06), exactly on the ≤ 0.8 boundary, so the "keep exclusion" decision is not robust. Pine cannot mark historical switches anyway.
6. **G1 sketch.**
   - The v6 reference list of `syminfo.type` values has no "cfd". "spot", "commodity", "swap", "spread", "option", "economic" and "fundamental" fall to the 0.6 default; "economic" and "fundamental" should map to NONE. Phase 5 must check what broker CFDs return.
   - The interleave warning fires one bar late (R2).
7. **Wording.** C4 and F2 correctly say "intrabars from a linked venue". Any summary that drops the qualifier overclaims; the experiment's own JSON summary does ("against true aggressor flow, 1-minute intrabars do not beat the hourly candle"). The test is cross-venue (Bitstamp path, Binance truth). A same-venue test is still open (G4).
8. **Minor.**
   - E6 passes on a thin margin: the standard σ gap is 5.6 pp against a "> 5" bar. The robust half is σ_u's 1.4 pp stability.
   - A1 dates the MBT 1-second file from 03-08, but it starts 03-09. Immaterial.
   - D8 was true when written: `data_catalog.json` was first committed on 2026-11-30 at 14:40, after the E runs.

Code changes: R10 scripts only (`r10_q1_independent.py`, `r10_bootp.py`, `r10_data_conventions.py`, `r10_e5_checks.py`, `r10_e5_cleanbase.py`, `r10_misc.py`, `r10_h14_seeds.py`). `e1_holm9.py` and `e5_fresh_instruments.py` got docstring pointers only. Their logic is unchanged and `out/e1_holm9.txt` re-runs byte-identical, so the record stays reproducible.

### R4. What R10 did not check
- No independent re-implementation of Q2-Q5, E2-E4 or E6. Those were checked by reading the code, the byte-identical re-run and comparing numbers to outputs.
- The Q1/Q2 replication cells were not re-derived. (The C2 OOS block, 2025-11 → 2026-04, contains no collapse episode, so the C2 replication RVOL is not contaminated by the June and September 2025 switches.)
- No time hold-out exists for anything (G4).

### R5. Verdict: CONFIRMED WITH CORRECTIONS
- **Every pre-registered verdict stands:**
  - H1.1-H1.3, H2.1-H2.3, H3.1 and H3.2 FAIL.
  - H1.4 PASSes within Q1 but is fragile, is **not** significant over all 9 primaries, and fails the hold-out.
  - H9.1 and H9.2 FAIL; E4a FAIL; E4b PASS; E4d FAIL.
  - E5 HF1-HF3 FAIL; E6 PASS.
- **No lookahead, leakage, timezone or roll error was found** that changes a result.
- **The deliverable (G) is supported:** volume as gated context with zero score weight. The corrections make the two residual "leans" weaker: H1.4 over 9 tests, and HF3 breakout volume. They do not strengthen anything.
- **Two claims were wrong and are corrected:** "H1.4 survives Holm over 9" and "breakouts on FX, rate and grain contracts reverse more than geometry implies".
- **Downstream:**
  - EVIDENCE_LEDGER row 108 cites "Holm 0.045"; it should read Holm(9) 0.075 / Holm(4) 0.033. Status CONTEXT-ONLY is unchanged.
  - Row 110 should add HF3's R10 value of +3.4 pp [−1.5, +8.0]. Status EXCLUDE is unchanged.
  - Experiments that apply the continuous barrier geometry to contracts with fewer than about 10 ticks of ATR should re-check with g'.
