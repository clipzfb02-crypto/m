# E10_volume_vwap: honest volume, VWAP, volume-at-price and delta-proxy features (R4b)

Status: PRE-REGISTRATION written 2026-11-27 before any outcome was computed. Only data inspection was done first (columns, time zones, gaps, zero volume, rolls, contract interleaving: `out/qc_data.txt`). The SHA-256 of section A is stored with a UTC timestamp in `apex/validation/python/experiments/E10_volume_vwap/out/prereg.sha256` before the first outcome run. Results are appended in section B; deviations from this plan are listed in section D.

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
- **CME (reference = 1-second tick rule; agreement, not accuracy; sign 0 of a proxy counts as disagreement).** Chart-bar proxies (P1 bar sign, P2 close location, P3 BVC) agree with the reference sign 58-74% at 5m-1h (6E 5m: 66.5 / 65.2 / 67.3%; r 0.44-0.55). Summed over **1-minute intrabars**, BVC (P6) and the tick rule (P7) reach **72-80%** at 5m-1h on 6E/6B/M6E/MBT/MET (r 0.60-0.75), and 82-88% on M6B (thin, few ticks per minute). Partial correlation given the bar's own return: chart-bar proxies 0.06-0.26; 1-minute-intrabar BVC/tick rule 0.42-0.84 (they carry information beyond the candle colour *about the tick rule*). Caveat: P7 and the reference are the same algorithm at two resolutions, so part of that agreement is shared method, not shared truth.
- **BTC (truth = Binance taker-buy delta).** 1h: P1 66.0% (r 0.33), P2 62.4%, P3 65.8%; partial r given return 0.06-0.11. 4h with 1h intrabars: 60-64%; 1D with 24 × 1h intrabars: 57-62%. **Coarse intrabars add nothing against true aggressor flow** (replicates `orderflow_micro` D1). No true-aggressor dataset with ≤ 1-minute intrabars was available, so whether 1-minute intrabars approach the CME tick-rule agreement *against truth* is **untested**.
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
- **(c) Post-hoc H1.4 with clock strata.** OOS: range-stratified −6.3 pp [−11.2, −1.7] (as B1); clock-stratified −7.0 [−14.7, +1.0]; clock × range −7.2 [−15.7, +1.3]. IS: −2.1, −2.1, +1.1 (all n.s.). Inside the Asia bucket, OOS low-VPCT e = +4.8 pp (n 681) vs high-VPCT −2.5 (n 126). The direction survives within Asia, but the CI includes 0 once clock is controlled, and the clock-adjusted RVOL version (H1.2) failed. **H1.4 cannot be separated from a time-of-day effect with this sample.** Grade stays weak; the confirmatory test is VX-08-1 in atlas doc 08.

## C. CONCLUSIONS FOR APEX
1. RVOL / VPCT: no robust follow-through information at breakouts or sweeps; one weak cell (low-volume REJECT → re-taken), which X2 shows is concentrated in Asia hours (91% of low-VPCT rejections) and not separable from clock. Ledger cell only, clock-stratified.
2. Session VWAP stretch: no reversion or continuation edge at 5m or 1h; VWAP is context.
3. Naked POC / VA edges: reached at the distance-matched rate. LVN band crossing: no speed effect. Profile levels are context, never targets.
4. Delta proxies: 58-74% sign agreement from candles, ≈ 75-80% vs a 1-second tick rule only with 1-minute intrabars; 60-66% vs true aggressor flow on BTC with 1h intrabars; no predictive value. Label as "estimated buy/sell pressure (proxy)", opt-in.
5. Feed quality: tick volume is fine for clock-slot seasonality, marginal for bar-level RVOL classes at 5m; single-venue crypto volume is a different measurement from other venues' volume (38.5% class disagreement). Detect na / zero / constant volume and down-weight.
6. VP estimates from coarse intrabars: VA reliable, POC ± 1-3 rows; show POC as a band.

## D. DEVIATIONS AND ADDITIONS
- D1 (H2.2): the regression uses the unsigned forward return r on signed distances; the literal `y = sign(z)·r` on signed distances is degenerate (stated in the script header before running).
- D2 (Q1): range terciles were cut per class (HOLD, REJECT) on IS events; for C1 (single block) on the block itself; when fewer than 30 events, fixed cuts (0.8, 1.2) were used. No outcome was looked at to choose this.
- D3 (Q3): H3.1 baseline excursion uses the RTH open and RTH high/low of the observation session; H3.2 uses the first entry per band only, and "within 15 min" includes the entry bar.
- D4 (Q4): proxy sign 0 counts as disagreement (penalises bar-sign proxies at 1m where open = close is common); r and partial r are unaffected.
- D5 (Q5): the interleave statistic used a fixed 0.5% move threshold as pre-registered; its non-specificity is a result, not a tuning target.
- D6: X1 profile fidelity was added after the pre-registration and is exploratory only.
- D7: X2 (RVOL mean vs median, clock composition, post-hoc H1.4 by clock) was added on 2026-11-29 after all results were known; it is exploratory and cannot confirm or overturn H1.4.
- Not run: nothing from section A was skipped.
