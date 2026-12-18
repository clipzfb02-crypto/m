# 04 · Price discovery: where, when and in which market the price is formed, and what a bar can say about it

APEX ∞ knowledge base, folder 04. Role: R1b, financial market scientist (exchange mechanics, price discovery, participants).
Key: `K6_exchange_discovery`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md`.
- Part II §4 opens with *price discovery*, *competitive auctions* and *market equilibrium*. Those are covered here.
- The auction-theory vocabulary later in §4 (value areas, acceptance and rejection, initiative and responsive activity,
  initial balance, single prints, poor highs and lows) is **not** covered here. It belongs to `05_AUCTION_THEORY/` and atlas
  07. §7 maps each item to where it lives.
- Assignment for this document: the theory of Hasbrouck information shares and Gonzalo-Granger component shares; the
  evidence on futures leading spot; discovery around the open; what OHLCV can reveal. **Required test:** does ES/NQ lead-lag
  exist at 1m in our data (cross-correlation of returns, with confidence intervals)? Answer: §3.
- Part XXVII prohibitions apply. Never fabricate order-book information, and never present a hypothesis as fact.

**Companion documents:**
- `02_EXCHANGE_MECHANICS/EXCHANGE_MECHANICS.md` **[doc 02]**: auctions, market states, halts and feeds.
- `01_MARKET_FOUNDATIONS/MARKET_PARTICIPANTS_AND_INSTRUMENTS.md` **[doc 01]**
- `26_EQUITIES/EQUITIES.md` **[doc 26]**, §5: cash indices and stale opens. My PD-T4 turns out to repeat its K4-T17 on the
  same data (see §4 E).
- `23_FUTURES/FUTURES.md` **[doc 23]**: basis and carry.
- `27_CRYPTO/CRYPTO.md` **[doc 27]**: perpetuals, the CME bitcoin contracts and the basis.
- atlas `apex/MARKET_KNOWLEDGE_BASE/15_intermarket.md` **[atlas 15]**: the I6 lead-lag section.
- Study lenses `dev-notes/study/x1_internals.md` and `smt_inter.final.md`.

**Evidence tags** (as in doc 02)

| Tag | Meaning |
|---|---|
| **[peer-reviewed, abstract]** | Journal article. I read its abstract (RePEc, SSRN or publisher page), not the full paper. |
| **[peer-reviewed, excerpt]** | Journal article. I read full-text passages through a scraper. |
| **[peer-reviewed, bibliographic]** | Only the bibliographic record was available. Cited for existence and topic, not for any number. |
| **[official, opened / excerpt]** | Exchange, index-provider or regulator page, read 2026-12-03/04. |
| **[study]** | Cited through a project study lens that opened the source. I did not open it myself. |
| **[K6-…]** | My tests in `apex/validation/python/kb/K6_exchange_discovery/`. Pre-registered in `PREREG.md` (sha256 `f0db2b04…`) and `PREREG_ADDENDUM_PD_T4_T5.md` (sha256 `88a9bf3c…`), written before the tests ran. Results and deviations are in `RESULTS.md`. |
| **[K4-…]** | Tests by the asset-class track, cited from docs 23-27. |
| **[unverified]** | Textbook knowledge not checked here. |

Evidence levels follow spec §1.3:
- **L1** observed: in the OHLCV.
- **L2** derived: a deterministic function of L1.
- **L3** objective event: an exchange or index-provider event with a published definition.
- **L4** model interpretation.
- **L5** discretionary hypothesis. Never presented as fact.

**Data used** (local only; there is no tick, quote, order-book or equities intraday data in the project):
- CME futures 1m from one vendor, 2026-01-20 → 04-15: ES, NQ, YM, RTY, MES, MNQ; plus MBT, 2026-02-22 → 03-27.
- NQ continuous 1m (NQL, back-adjusted), 2022-12 → 2025-12.
- MES_SK and MNQ_SK 1m: same source as the main files, but a different window (doc 02 §6).
- Bitstamp BTC/USD 1m.
- SPX daily (open and close).
- All returns are log returns of bar closes. Bar closes are last-trade prices.

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | **Does ES/NQ lead-lag exist at 1m in our data?** (required test) | **No, not in any usable sense.** ρ(0) = 0.949 [0.943, 0.954] on 83,841 synchronous minutes. The largest non-zero-lag correlation is ρ(−1) = −0.023 [−0.038, −0.007], and no lag survives Holm correction. The asymmetry A = −0.007 [−0.018, 0.003]. Out of sample, lagged NQ *worsens* the ES forecast (R² relative to own lags −0.00064); the median forecast is 0.19 tick. Every non-zero-lag correlation is consistent with own autocorrelation × ρ(0): all 20 lags lie within 0.74 HAC SE of that band (R10 check). | [K6-PD-T1] P1-P7 PASS; [R10-R3] |
| 2 | Is that consistent with the literature? | Yes. E-mini futures dominate S&P 500 and Nasdaq-100 discovery at **one-second** resolution (Hasbrouck 2003). By 2011 the ES-SPY arbitrage opportunity lasted a median **7 ms**, down from 97 ms in 2005 (Budish, Cramton and Shim 2015). Any lead lives far below one minute; a 1m bar averages it away. | [peer-reviewed, abstract / excerpt] |
| 3 | Can Hasbrouck IS or Gonzalo-Granger CS be estimated from 1m bars? | **Not identifiably.** ES vs MES: IS bounds [0.004, 0.999]; the CS of 0.682 flips between halves (0.45 → 0.84). The two prices differ by **0 ticks on 59%** of minutes, and the difference has AR(1) **0.016**. There is nothing for an error-correction model to identify. | [K6-PD-T2] P8 FAIL, P9 PASS; MATH-2 |
| 4 | Is ILS (Putniņš' "information leadership share") a fix? | Not when IS is only set-identified. In a synthetic pure-noise design where the true ILS is 0.5, the midpoint ILS was **0.194**, and across the IS bounds it spans 0.02-0.98. | [K6-MATH-2ii] FAIL (informative) |
| 5 | When in the day is the futures price discovered? | The **09:30-10:00 ET** half-hour carries the largest variance share of all 46 Globex half-hours in every sample: NQ 2023/24/25 12.0 / 12.4 / 11.4%, ES and NQ 2026 10.9 / 14.0%. A uniform share would be 2.2%. The **overnight** session (18:00-09:30) contributes a weighted price contribution of 0.26-0.34, with every CI excluding 0. | [K6-PD-T3] P10-P13 PASS |
| 6 | Does the cash index's "open" reflect the overnight futures move? | Only partly, and by construction. SPX daily open-gap regressed on ES 16:00→09:30: **slope 0.710 [0.626, 0.767]**, R² 0.954, 59 days, as pre-registered. One of the 59 days (2026-03-16) carries the vendor's ES March→June contract switch, about 75 bp, inside the ES move. **Without that day: slope 0.743 [0.701, 0.774], R² 0.973** (R10). Close-to-close: 0.982 [0.928, 1.015], or 1.005 [0.991, 1.019] without the roll day. Unopened components enter the first index values at the previous close (CME and S&P DJI method pages). | [K6-PD-T4] P23-P25 PASS (either way); [R10-R1]; replicates [K4-T17] |
| 7 | Do futures lead spot at 1m? | **Index:** no 1m cash-index data, so not tested here. Historical literature: 20-45 min in 1984-85, about 5 min by 1990, milliseconds today. **Crypto:** MBT ← Bitstamp BTC OOS R² over own lags +0.0166; the reverse is +0.0053. The thin micro future error-corrects toward spot more than spot toward it. This is staleness, not an exploitable lead. | [study]; [K6-PD-T1/T5] P26 PASS |
| 8 | What can OHLCV reveal about discovery? | **When** variance arrives (clock profile, L2). **Whether** a reference market's past bar adds anything (at ≥ 1m: no for the index futures). **How stale** a series is (Epps curve, L4). It cannot reveal **who** discovered the price, **which venue** led at sub-second scale, or **why**. | §6 table |
| 9 | What should APEX build from this? | INCLUDE-CORE: a clock-time variance profile (M09/M12); the cash-open window and the overnight session as part of the discovery day (M12/M13); a cash-index computed-open label (M01, shared with doc 26); a martingale baseline for every forecast (M20/M21); a registry rule against lagged-intermarket features at ≥ 1m (M15). EXCLUDE: lead-lag directional features (M14), IS/CS in Pine, last-half-hour momentum. | §8 register |

---

## 1. What "price discovery" means: the efficient price and the noise around it

### A. Concept
- **Price discovery** is the process by which new information becomes incorporated into a market price.
- When one asset trades in several places (a future and its micro, a future and the cash index, two crypto venues), each
  observed price is modelled as a common **efficient price** plus a venue-specific transitory deviation.
- The questions are:
  - **where** the permanent innovations first appear (which venue);
  - **when** they appear (which part of the day);
  - **how much** of each observed move is permanent rather than transitory.

### B. Foundation
- **The model behind both share measures.** Hasbrouck (1995) introduced the information share for one security trading
  in many markets. On the Dow 30 he found NYSE's median share was 92.7% [peer-reviewed, abstract via RePEc].
- **The component-share decomposition.** Gonzalo and Granger (1995) estimate the common long-memory component of a
  cointegrated system; applied to prices, its weights give the component share [peer-reviewed, abstract via RePEc].
- **Market efficiency** (a price that is a martingale with respect to public information) is textbook material
  [unverified here]. In this project it is the **null model** that every directional claim must beat (spec Part XXVII).

### C. Mechanism
- Informed or fast participants trade (or quote) on news first in the venue where it is cheapest and quickest to act.
  Arbitrageurs then bring the other venues into line. The first venue "leads".
- The transitory part has three sources:
  - bid-ask bounce: the last trade alternates between bid and ask;
  - price discreteness: the tick grid;
  - staleness: a thin market's last trade is old.
  These make observed returns differ from efficient-price increments even when no venue leads.

### D. Mathematics
- **Structural model:**
  - p_{i,t} = m_t + s_{i,t}, i = 1, 2.
  - m_t = m_{t−1} + u_t, with u_t white noise (the efficient price).
  - s_{i,t} is stationary and mean-reverting (the noise).
- **Cointegration.** Since p_1 − p_2 = s_1 − s_2 is stationary, the prices are cointegrated with vector β = (1, −1)'.
- **Martingale implication (testable on bars).**
  - Let R_d be the full-day return and r_d(t) the return from the day's start to time t.
  - If prices are martingales, E[R_d | r_d(t)] = r_d(t). So in R_d = a_t + β_t·r_d(t) + e, the slope β_t = 1 at every
    checkpoint t.
  - If the increments are uncorrelated, R²_t = var(r_d(t))/var(R_d): the cumulative share of daily variance reached by t.
  - Under-reaction (prices slowly catch up) gives β_t > 1. Over-reaction gives β_t < 1.
- **Dimension check:** both sides are log returns, so β_t and R²_t are dimensionless.

### E. Data — [K6-PD-T3], unbiasedness regressions (Globex day 18:00 → 17:00 ET; day-bootstrap 95% CIs)

| Checkpoint t (ET) | NQL 2023-25 (761 days): R² [CI] | β_t [CI] | ES 2026 (61 days): R², β_t [CI] | NQ 2026 (61 days): R², β_t |
|---|---|---|---|---|
| 09:30 | 0.233 [0.155, 0.323] | 0.889 [0.726, 1.074] | 0.418, 1.115 [0.75, 1.62] | 0.393, 1.089 |
| 10:00 | 0.376 [0.285, 0.476] | 0.985 [0.833, 1.137] | 0.546, 1.074 | 0.624, 1.122 |
| 12:00 | 0.628 [0.526, 0.721] | 0.994 [0.921, 1.069] | 0.761, 1.162 [0.98, 1.37] | 0.778, 1.094 |
| 15:00 | 0.880 [0.855, 0.903] | 1.025 [0.979, 1.074] | 0.893, 1.058 | 0.911, 1.022 |
| 16:00 | 0.963 [0.941, 0.977] | 1.012 [0.992, 1.028] | 0.972, 1.019 | 0.973, 0.999 |

- **29 of 30 β_t CIs contain 1.** The 30 are 5 checkpoints × 6 samples: NQL 2023, 2024, 2025 and pooled, ES 2026,
  NQ 2026. The exception is **NQL 2023 at 15:00: β = 1.052 [1.008, 1.096]** (R10, read from the author's
  `pd_t3_intraday` output). An earlier version said "every CI contains 1", which was false.
  - One exclusion in 30 is about what chance predicts at 95% (1.5 expected), and the pooled NQL 15:00 CI
    [0.979, 1.074] contains 1.
  - So the reading stands: on a daily horizon, the futures price up to any time of day is an unbiased predictor of
    the day's close (L2 estimate, consistent with the martingale null). It is not a proof of exact unbiasedness.
- P13 (R² non-decreasing over the checkpoints) PASS.
- Per-year detail is in `out/pd_t3_intraday.log`. NQL 2023: β at 09:30 = 0.877 [0.69, 1.05]; 2024: 0.963; 2025: 0.840
  [0.48, 1.15].

### F. Implementation
- Nothing to compute in Pine for the concept itself.
- Consequence for APEX: every forecast in M20 must be scored **against a martingale baseline** (zero expected return,
  clock-scaled variance). That is the baseline this regression could not reject.

### G. Reliability
- High for the futures studied (three years of NQ, one quarter of ES and NQ).
- The martingale null is not rejected on the daily scale. That does not exclude small intraday dependencies at
  bar-to-bar scale: §3 finds own-ACF(1) ≈ −0.02 at 1m, which is bounce.

### H. Failure
- **Back-adjusted NQL.** The adjustment is additive (Panama), so it preserves point differences but **not** percentage
  moves.
  - A log return on the adjusted series is approximately the raw return × P_raw/P_adj. For NQL, adjusted prices sit
    above raw ones, so % moves are understated.
  - R10 estimate: the factor is about 0.92-0.97 in 2024-25, on an offset bracket of 708-1,519 points. It is lower
    again in 2023, but that is not measured, because the project has no unadjusted NQ before 2025-03.
  - The factor is essentially constant within a day. It therefore cancels in within-day ratios: β_t, VS and, to first
    order, WPC. It does **not** cancel in levels or in % thresholds (doc 02 §4 E).
  - An earlier version said back-adjustment cannot bias log returns within a day. That was wrong for an additive
    adjustment, although the conclusions of this section are unaffected.
- 2026 has only 61 days, so its CIs are wide (ES 09:30: [0.75, 1.62]).

### I. Validation (Phase 6)
- **PD-X01.** Repeat the unbiasedness regression on TradingView-exported ES/NQ 1m (2019 → 2026). Prediction: the β_t CI
  contains 1 at every checkpoint in ≥ 90% of calendar years.

### J. APEX integration
- **M20 Forecast / M21 Calibration:** martingale baseline (zero drift, clock-scaled variance) is the reference every
  directional output must beat. **INCLUDE-CORE**, L4 model supported by L2 estimates.

### K. Sources
- Hasbrouck (1995); Gonzalo and Granger (1995): see §2 K.
- [K6-PD-T3].

---

## 2. Information shares (Hasbrouck), component shares (Gonzalo-Granger) and the information leadership share

### A. Concept
Two ways to attribute the permanent price innovation to venues:
- **Component share (CS).** How much each venue's price is weighted in the common efficient-price factor. Equivalently,
  how *little* each venue adjusts toward the other.
- **Information share (IS).** How much of the variance of efficient-price innovations is attributable to each venue's
  innovations.
- **Information leadership share (ILS).** Combines the two to cancel the effect of different noise levels.

### B. Foundation
- **Hasbrouck (1995)** defines IS and notes it is only set-identified when venue innovations are correlated. It is
  computed from a Cholesky factorisation, and the ordering matters [peer-reviewed, abstract].
- **Gonzalo and Granger (1995)** give the permanent-transitory decomposition behind CS [peer-reviewed, abstract].
- **Baillie, Booth, Tse and Zabotina (2002)**, "Price discovery and common factor models", J. Financial Markets 5(3),
  309-321, relate the two measures [peer-reviewed, bibliographic only; no abstract was available].
- **Harris, McInish, Shoesmith and Wood (1995)**, JFQA, is the early error-correction approach to price discovery
  [peer-reviewed, bibliographic via a reference list].
- **Yan and Zivot (2010)**, J. Financial Markets 13(1), 1-19 [peer-reviewed, abstract]:
  - IS and CS both capture the avoidance of noise (the relative transitory volatility);
  - only IS also captures informativeness;
  - at high sampling frequency, IS is distorted by transitory frictions.
- **Putniņš (2013)**, "What do price discovery metrics really measure?", J. Empirical Finance 23 [peer-reviewed, SSRN
  abstract]:
  - IS and CS can attribute leadership to the *less noisy* market even when it does not lead;
  - he proposes combining them into ILS, a measure of who impounds new information first.
- **Hasbrouck (2003)**, J. Finance 58(6), 2375-2400 [peer-reviewed, abstract]: in US equity-index markets the E-mini
  futures dominate price discovery for the S&P 500 and Nasdaq-100. Data at **one-second** resolution.

### C. Mechanism
- If the venue whose price moves first barely adjusts afterwards while the other venue closes the gap, the error-correction
  coefficients say so (CS). The innovation covariance says the same thing (IS).
- Two problems arise at coarse sampling.
- **Correlated innovations.** At 1m, both venues' innovations within the bar are nearly perfectly correlated.
  - With correlated innovations, the Cholesky ordering decides who gets the shared part.
  - The IS bounds then span almost [0, 1].
- **Nothing to correct.** If the price difference is pure bounce with no persistence, the adjustment coefficients are
  driven by noise variances rather than by leadership. In that case CS = s_2²/(s_1² + s_2²), derived in D.

### D. Mathematics (derivations checked numerically in `math_checks.py` and `math_checks_resume.py`)
- **VECM with a known cointegrating vector β = (1, −1)'**:
  - Δp_t = c + α·(p_1 − p_2)_{t−1} + Σ_{j=1..p} Γ_j Δp_{t−j} + e_t.
  - E[e e'] = Ω. Lag order p is chosen by BIC over 1..10.
- **Component share.**
  - α_⊥ is the vector orthogonal to α. From α_⊥'α = 0 we get α_⊥,1·α_1 + α_⊥,2·α_2 = 0, so α_⊥ ∝ (α_2, −α_1).
  - CS_1 = α_⊥,1/(α_⊥,1 + α_⊥,2) = **α_2/(α_2 − α_1)**.
  - With the correct signs (α_1 < 0: p_1 falls when it is above p_2; α_2 > 0), CS_1 ∈ (0, 1).
  - A wrong sign on α gives CS outside [0, 1]. The share is then **unidentified**, not "above 100%".
- **Information share.**
  - The Granger representation gives p_t = Ξ(1)·Σ_{s≤t} e_s + stationary terms, with
    Ξ(1) = β_⊥ (α_⊥' (I − Σ_j Γ_j) β_⊥)^{−1} α_⊥' and β_⊥ = (1, 1)'.
  - Both rows of Ξ(1) are equal to the same vector ψ. Efficient-price innovation variance is ψΩψ'.
  - With F the lower Cholesky factor of Ω, **IS_j = ([ψF]_j)² / (ψΩψ')**.
  - Reversing the ordering gives the other bound. When Ω is diagonal, IS_j = ψ_j² Ω_jj / Σ_k ψ_k² Ω_kk, and the bounds
    coincide.
- **ILS.** ILS_1 = |IS_1/IS_2 · CS_2/CS_1| / (|IS_1/IS_2 · CS_2/CS_1| + |IS_2/IS_1 · CS_1/CS_2|).
  - **ILS = 0.5 exactly when IS_1/IS_2 = CS_1/CS_2.** Checked: ILS = 0.5000 at IS = CS = 0.806.
  - When IS is a set [IS_lo, IS_hi], ILS is a set too.
- **CS under pure noise (derived here).**
  - Design: p_i = m + e_i with independent noise variances s_i² and no lead.
  - Then z = p_1 − p_2 = e_1 − e_2, and Δp_1,t = u_t + e_1,t − e_1,t−1, so E[Δp_1,t | z_{t−1}] = −E[e_1,t−1 | z_{t−1}].
  - That gives α_1 = −s_1²/(s_1² + s_2²) and α_2 = +s_2²/(s_1² + s_2²).
  - Hence **CS_1 = s_2²/(s_1² + s_2²)**: the *less noisy* price gets the larger share without leading.
  - With s_2² = 4 s_1²: theory 0.800. VECM estimate 0.806 (p = 2, main check). The post-hoc rerun gives
    0.789-0.801 for p = 1-30: p = 1 0.799, p = 2 0.799, p = 10 0.801, p = 30 0.789 (check (c)).
  - With equal noise (ratio 1), the post-hoc rerun gives CS_1 0.48-0.51 and midpoint ILS 0.49-0.53, as theory
    predicts.
- **Dimension check:** α is per bar; α_⊥ and the shares are dimensionless; ψΩψ' is in (log price)² per bar.

### E. Data

**Synthetic checks, run first [K6-MATH-2]** (200,000 steps):
- **(i) p_1 leads by one step.** CS 0.998, IS [1.000, 1.000], ILS 1.000. PASS: every measure finds the leader.
- **(ii) No lead, noise variance ratio 4.**
  - CS_1 0.806. That is the noise formula above, not leadership.
  - IS_1 ∈ [0.374, 0.967].
  - ILS_1 at the IS midpoint = **0.194**, where the registered prediction was ≈ 0.5. **FAIL.**
  - Post-hoc: ILS stays at 0.20-0.21 for every p in 1-30. Across the IS bounds ILS spans 0.02-0.98.
  - **Lesson:** ILS cancels noise only when IS is point-identified. That needs high-frequency data with low innovation
    correlation.
- **(iii) p_1 leads but is the noisier price.** This case was in `math_checks.json` but missing from the earlier text;
  R10 added it.
  - CS_1 0.544. IS_1 ∈ [0.545, 0.912]. ILS_1 0.835 at the IS midpoint, and 0.50-0.99 across the IS bounds.
  - CS barely credits the true leader because it penalises noise. ILS points the right way, but its range is wide.
  - This supports the reading that CS measures noise avoidance, not timing.

**Real pairs [K6-PD-T2]** (1m synchronous closes; full sample; day-bootstrap B = 500):

| Pair (1 vs 2) | p | n | α_1 | α_2 | CS_1 [95% CI] | IS_1 bounds | IS_1 midpoint [CI] | ILS_1 (midpoint) | corr(e_1, e_2) |
|---|---|---|---|---|---|---|---|---|---|
| ES vs MES | 1 | 83,790 | −0.306 | 0.657 | 0.682 [0.425, 0.937] | [0.004, 0.999] | 0.502 [0.499, 0.504] | 0.180 [0.005, 0.646] | 0.996 |
| NQ vs MNQ | 1 | 83,772 | −0.672 | 0.304 | 0.311 [0.061, 0.566] | [0.001, 0.997] | 0.499 [0.497, 0.500] | 0.829 [0.37, 0.996] | 0.997 |
| MBT vs BTC (Bitstamp) | 10 | 22,259 | **+0.0011** | 0.0056 | 1.254 [−0.745, 3.426] | [0.116, 0.996] | 0.556 [0.406, 0.636] | 0.060 | 0.960 |

**Split stability of CS_1:**
- ES vs MES: H1 0.452, H2 0.844, RTH 0.453, ETH 0.746.
- NQ vs MNQ: H1 0.058, H2 0.475, RTH −0.011, ETH 0.361.
- MBT vs BTC: H1 0.904, H2 0.406.

**Why nothing is identified (descriptive, `math_checks_resume.py` (h)):**
- The ES − MES 1m last-trade log difference is **0 ticks on 59%** of synchronous minutes and within 1 tick on 97.8%
  (n = 83,790).
- Its SD is 0.73 ticks and its AR(1) is **0.016**. The VECM-implied AR(1) is 1 + α_1 − α_2 = 0.037.
- So the difference is bounce noise that is gone by the next minute. Within one minute both contracts absorb the same
  information, and innovations correlate at 0.996.

**Verdicts:**
- **P8 FAIL.** The E-mini was predicted to show CS > 0.5 and IS midpoint > 0.5 against its micro. The NQ point estimate
  goes the other way, and every estimate flips across halves.
- **P9 PASS.** The IS bounds are wider than 0.2 for every pair.
- MBT vs BTC: α_1 has the wrong sign, and CS is unidentified.

### F. Implementation
- **Pine v6:** not implementable in a meaningful way.
  - Needs two synchronous series: `request.security` on a second symbol is possible.
  - Needs a VECM fit and a Cholesky step: possible in arrays.
  - But at chart resolutions ≥ 1m the result is unidentified (E). A number that the data cannot pin down must not reach a
    score.
- **Offline:** the code exists in `k6common.py` (`vecm_*`, `shares_from`). It is usable on tick or 1-second data if such
  data become available.

### G. Reliability
- The synthetic checks show the implementation is correct: case (i) recovers the leader exactly.
- On real 1m data the measures are **uninformative**: wide bounds and sign flips. This matches Yan and Zivot's warning and
  Hasbrouck's use of 1-second data.

### H. Failure
- Using 1m (or slower) bars.
- Reporting the IS midpoint as if it were a point estimate.
- Using ILS without point-identified IS.
- Reading CS as "leadership" when it measures noise avoidance (derivation in D).
- Pairs whose basis has a carry trend: the known vector (1, −1) then needs a constant or a carry term. MBT vs spot has a
  basis (doc 27 §3).
  - **R10 measurement.** Over the PD-T2 window, the daily median of ln(MBT/BTC) falls almost monotonically from about
    +45 bp (late February) to about −5 bp (2026-03-27, the March expiry). That is expiry convergence of one contract;
    no contract-switch jump is visible.
  - The VECM's constant cannot absorb a trend in z. This is a plausible contributor to the wrong-signed α_1 and the
    unidentified CS for this pair. It is not tested here.
  - The project's data catalogue has no roll table for MBT, so contract switches outside this window are unchecked.

### I. Validation (Phase 6)
- **PD-X02 (needs tick or 1s data).** ES vs MES and NQ vs MNQ at 1-second sampling.
  - Prediction: IS bound width < 0.2, and the E-mini's IS midpoint > 0.5.
  - **NOT RUN:** no such data in the project.

### J. APEX integration
- **IS/CS/ILS in Pine: EXCLUDE.** Unidentified at chart resolution (L4 model with no identification).
- **Offline with tick data: RESEARCH-ONLY.**

### K. Sources
- Hasbrouck, J. (1995). One security, many markets: determining the contributions to price discovery. *Journal of
  Finance* 50(4), 1175-1199. [peer-reviewed, abstract via RePEc]
- Gonzalo, J., and Granger, C. (1995). Estimation of common long-memory components in cointegrated systems. *Journal of
  Business & Economic Statistics* 13(1), 27-35. [peer-reviewed, abstract via RePEc]
- Hasbrouck, J. (2003). Intraday price formation in U.S. equity index markets. *Journal of Finance* 58(6), 2375-2400.
  [peer-reviewed, abstract]
- Yan, B., and Zivot, E. (2010). A structural analysis of price discovery measures. *Journal of Financial Markets* 13(1),
  1-19. [peer-reviewed, abstract]
- Putniņš, T. (2013). What do price discovery metrics really measure? *Journal of Empirical Finance* 23. [peer-reviewed,
  SSRN abstract]
- Baillie, R., Booth, G., Tse, Y., and Zabotina, T. (2002). Price discovery and common factor models. *Journal of
  Financial Markets* 5(3), 309-321. [peer-reviewed, bibliographic only]
- Harris, F., McInish, T., Shoesmith, G., and Wood, R. (1995). *JFQA*. [peer-reviewed, bibliographic via a reference list;
  title and pages not re-checked]
- [K6-MATH-2], [K6-PD-T2], `math_checks_resume.py` (c), (e), (h).

---

## 3. Lead-lag at bar resolution: the ES/NQ 1m test (required) and the Epps effect

### A. Concept
- **Lead-lag:** one market's past returns help predict another market's current return.
- Two questions matter. Is there a non-zero cross-correlation at a lag? If so, is it *usable*: does it survive out of
  sample, net of what the target's own past already says?
- The **Epps effect**: measured correlation between two assets falls as the sampling interval shrinks.

### B. Foundation
- **Hasbrouck (2003)** [peer-reviewed, abstract]: the E-minis lead the index markets at one-second resolution.
- **Budish, Cramton and Shim (2015)**, "The high-frequency trading arms race", *Quarterly Journal of Economics* 130(4)
  [peer-reviewed, full-text excerpt]. On ES vs SPY:
  - the median correlation of returns in 2011 was **0.1016 at 10 ms** and **0.0080 at 1 ms**;
  - the median duration of an ES-SPY arbitrage opportunity fell from **97 ms (2005) to 7 ms (2011)**;
  - the prize per opportunity was about 0.08 index points per unit, and the total about $75 million a year;
  - light takes about 4 ms between Chicago and New York.
  - The mechanical lead lives at the millisecond scale.
- **Epps (1979)**, "Comovements in stock prices in the very short run", *JASA* 74, 291-298 [peer-reviewed, bibliographic
  only]: the effect is named after this paper.
- Non-synchronous trading as a source of spurious cross-autocorrelation is classic (Lo and MacKinlay, 1990, *Journal of
  Econometrics*) [unverified here].
- **Priors from this project** (cited in `PREREG.md` before the test ran):
  - E11 C1: 1m and 5m out-of-sample lead-lag, no pair passes Holm, ES ← NQ 1m OOS R² relative −0.0009;
  - atlas 15 I6 / R7-T1: 15m and 1h nulls.

### C. Mechanism
- ES and NQ trade on the same matching platform (doc 02 §2). Index arbitrage and cross-product market makers re-align them
  in milliseconds.
- At 1m, both bars therefore contain the same information. What remains at non-zero lags is microstructure:
  - **bounce:** own ACF(1) < 0;
  - any own autocorrelation of each series, which leaks into the cross-correlation through the strong contemporaneous link:
    ρ_xy(k) ≈ ρ_xy(0) · ACF_y(k).
- **Epps.** A last-trade price is stale by the time since its last trade. Two series updated at different random instants
  share only the part of the efficient-price path in which both have updated, so correlation measured over short intervals
  falls.

### D. Mathematics
- **Cross-correlation.**
  - ρ(k) = corr(r_ES,t , r_NQ,t−k), k = −10..+10, on synchronous minutes inside contiguous runs.
  - **k > 0 means NQ leads.** k < 0 means ES leads.
  - The iid standard error is 1/√n ≈ 0.0035 for n ≈ 84,000.
  - Inference per lag uses three tools: an HAC (Newey-West, 10 lags) t-test of the standardised slope; a day-block
    bootstrap CI (B = 2000); and Holm correction across the 20 lags. With 20 tests at α = 0.05, the smallest p-value must
    be < 0.0025, i.e. |t| > 3.02.
- **Leadership summaries (K = 5):**
  - A = Σ_{k=1..5} ρ(k) − Σ_{k=1..5} ρ(−k);
  - LLR = Σ ρ(k)² / Σ ρ(−k)²;
  - both with day-bootstrap CIs.
- **Out-of-sample usefulness.**
  - Fit OLS of r_a,t on r_b,t−1..5 plus r_a,t−1..5 on H1 days. Evaluate on H2 days.
  - R²_OOS vs zero = 1 − SSE/Σy².
  - R² relative to own lags = 1 − SSE_full/SSE_own.
- **Leak through own autocorrelation (derived).**
  - Suppose r_y,t = φ r_y,t−k + v_t and r_x,t = c·r_y,t + w_t, with v_t and w_t white.
  - Then cov(r_x,t , r_y,t−k) = c·φ·var(r_y), so ρ_xy(k) = ρ_xy(0)·φ_y(k).
  - So a cross-lag correlation of about ρ(0) × own-ACF carries **no** leadership.
- **Epps from Poisson last-trade staleness (derived; check (a)).**
  - Let the backward waiting times to the last trades be τ_i ~ Exp(λ_i). The two observed increments over an interval Δ
    miss each other's moves for an expected time E|τ_1 − τ_2|.
  - E|τ_1 − τ_2| = E[max] − E[min] = (1/λ_1 + 1/λ_2 − 1/(λ_1+λ_2)) − 1/(λ_1+λ_2) = **1/λ_1 + 1/λ_2 − 2/(λ_1+λ_2) ≡ s**.
  - Variances are unaffected to first order, so **E[ρ̂(Δ)] ≈ ρ·(1 − s/Δ)**, valid for Δ ≫ s.
  - Simulation (mean gaps 20 s and 60 s, so s = 50 s): the formula matches at Δ = 5/15/30/60 min (0.750/0.850/0.875/0.888
    vs simulated 0.753/0.841/0.864/0.887). It fails at Δ ≤ 2 min (0.15 vs 0.41 at 1 min), where truncation matters.
- **Implied staleness of a real pair (L4).**
  - Treat ρ(60 min) as ρ and solve ρ(1)/ρ(60) = (1 − s/1)/(1 − s/60) for s.
  - The data give s ≈ **0.9 s** for ES/NQ, **0.5 s** for ES/MES and **4.3 s** for MBT/BTC.
  - These are model-based summaries. Bounce and discreteness also lower ρ at 1m, so the numbers are effective, not
    literal, staleness.

### E. Data — [K6-PD-T1], ES/NQ 1m (REQUIRED TEST)
- **Window:** 83,841 synchronous minutes, 2026-01-20 → 04-15. The H1/H2 split is at trading day 2026-03-04.
- **Outlier guard** dropped 3 ES and 1 NQ returns.

**Cross-correlation, full sample** (ρ(k) = corr(r_ES,t, r_NQ,t−k); k > 0 means NQ leads):

| k | ρ(k) | HAC t | 95% day-bootstrap CI | Holm |
|---|---|---|---|---|
| −9 | +0.0179 | 2.96 | [0.006, 0.030] | no |
| −5 | −0.0113 | −1.81 | [−0.024, 0.000] | no |
| −4 | +0.0017 | 0.23 | [−0.014, 0.018] | no |
| −3 | −0.0042 | −0.71 | [−0.015, 0.007] | no |
| −2 | +0.0020 | 0.30 | [−0.007, 0.012] | no |
| **−1** | **−0.0234** | −2.98 | [−0.038, −0.007] | no |
| **0** | **0.9486** | 220.6 | [0.943, 0.954] | — |
| +1 | −0.0155 | −2.10 | [−0.029, −0.001] | no |
| +2 | −0.0005 | −0.08 | [−0.011, 0.010] | no |
| +3 | −0.0132 | −1.88 | [−0.027, 0.001] | no |
| +4 | −0.0005 | −0.07 | [−0.014, 0.013] | no |
| +5 | −0.0128 | −1.91 | [−0.027, 0.000] | no |
| +9 | +0.0154 | 2.66 | [0.004, 0.027] | no |

**Summaries and verdicts:**

| Prediction | Result | Verdict |
|---|---|---|
| P1: RTH ρ(0) ≥ 0.80 | 0.954 (full 0.949; ETH 0.942) | PASS |
| P2: \|ρ(k ≠ 0)\| < 0.05 | max 0.023 (full, k = −1), 0.027 (RTH). No Holm rejection in full or RTH. H1 has one: k = −1, ρ = −0.031, which is ES "leading" with a *negative* sign | PASS |
| P3: \|A\| < 0.05, sign unstable or a CI covering 0 | A = −0.007 [−0.018, 0.003]; H1 +0.004 [−0.012, 0.019]; H2 −0.016 [−0.029, −0.003]; RTH −0.003; ETH −0.013. LLR 0.83 [0.50, 1.51] | PASS |
| P4: OOS R² ≤ 0.002 (vs zero), ≤ 0.001 (vs own lags), median forecast < 1 tick | ES ← NQ: −0.00175 / **−0.00064**, median 0.19 tick, sign-hit 0.507. NQ ← ES: −0.00082 / −0.00069, median 0.67 tick, sign-hit 0.503. Train/test 41,313 / 42,165 | PASS |
| P5: Epps, ρ(30 min) ≥ ρ(1 min) | 0.949 → 0.952 → 0.955 → 0.959 → 0.961 → 0.963 (Δ = 1, 2, 5, 15, 30, 60 min); 60-min CI [0.954, 0.971], n = 1,329 | PASS |

**Where the small non-zero correlations come from** (post-hoc, `pd_t1_posthoc.py`):
- Own ACF(1) is −0.022 for ES and −0.026 for NQ (t −3.5). ρ(±1) ≈ −0.02 is what bounce × ρ(0) predicts.
- Own ACF(9) is +0.018 for ES (t 2.9) and +0.014 for NQ (t 2.5). ρ(0) × ACF(9) = 0.014-0.017, matching ρ(±9) ≈ +0.015-0.018.
  The same symmetric k = ±9 bump appears in ES/YM, ES/RTY, NQ/RTY and ES/MES. Its cause is not identified here; it is
  symmetric and therefore not a lead.
  - **In those pairs it survives Holm correction.** This was disclosed by R10 from the author's `pd_t1_leadlag.json`;
    the earlier text did not mention it. The rejections are:
    - ES ← YM: full k = −9 and +9; RTH +9.
    - ES ← RTY: full +9.
    - NQ ← RTY: full +9.
    - ES ← MES: full −9 and +9; RTH +9.
  - No other lag is rejected in any robustness pair.
  - Where only +9 is rejected, the −9 value has the same sign and a similar size: ES ← RTY +0.022 (t 3.7) vs +0.017
    (t 2.7); NQ ← RTY +0.023 vs +0.015 (t 2.5).
  - A weaker bump also shows in MBT ← BTC at k = −9 (+0.028, t 3.0, not Holm-rejected).
  - The bump is therefore a common nine-minute feature of these series, possibly from the vendor or the clock, and
    not leadership. Its cause is not identified.
- **R10 check of the leak band at all 20 lags** (`r10_redteam.py`, R3):
  - For every k = ±1..±10, ρ(k) lies inside, or within 0.74 HAC SE of, the band [ρ(0)·ACF_ES(k), ρ(0)·ACF_NQ(k)].
    0 of 20 lags fall outside 2 SE.
  - The author had checked k = ±1 and ±9 only.
  - This shows consistency with the leak mechanism. It does not prove exact equality.
- **Large moves.** After the top 1% of NQ minutes (n = 838), ρ(1) = −0.12 (HAC t −3.2). With ES's own lag in the same
  regression, the NQ lag has t = 0.79. In those minutes the two lags correlate at 0.97. This is a **common one-minute
  reversal** after large moves, not NQ leading ES.

**Robustness pairs** (same method, full sample; a ← b means a is predicted from b's past):

| Pair | n sync | ρ(0) (RTH) | max \|ρ(k ≠ 0)\| full / RTH | A [95% CI] | OOS R² vs zero / rel. own | Median forecast (ticks) | Sign-hit |
|---|---|---|---|---|---|---|---|
| ES ← NQ | 83,841 | 0.949 (0.954) | 0.023 / 0.027 | −0.007 [−0.018, 0.003] | −0.0017 / −0.0006 | 0.19 | 0.507 |
| ES ← YM | 82,787 | 0.882 (0.881) | 0.023 / 0.032 | −0.014 [−0.035, 0.007] | −0.0019 / −0.0010 | 0.17 | 0.500 |
| ES ← RTY | 81,760 | 0.840 (0.842) | 0.022 / 0.026 | **−0.045 [−0.062, −0.027]** | −0.0019 / −0.0007 | 0.16 | 0.500 |
| NQ ← RTY | 81,745 | 0.772 (0.770) | 0.023 / 0.031 | **−0.033 [−0.054, −0.009]** | −0.0015 / −0.0014 | 0.82 | 0.501 |
| MES_SK ← MNQ_SK (later window) | 44,922 | 0.947 (0.945) | 0.025 / 0.035 | −0.034 [−0.052, −0.016] | +0.0013 / +0.0005 | 0.14 | 0.520 |
| ES ← MES (positive control) | 83,856 | 0.9916 (0.9965) | 0.021 / 0.028 | +0.003 [0.001, 0.005] | −0.0017 / −0.0006 | 0.26 | 0.515 |
| MBT ← BTC (futures ← spot) | 27,405 | 0.928 (0.948) | 0.032 / 0.027 | −0.010 [−0.021, 0.002] | **+0.0156 / +0.0166** | 1.29 | 0.559 |

- **P6 PASS** (ES/YM, ES/RTY, NQ/RTY all below 0.05). **P7 PASS** (ES/MES ρ(0) 0.9916).
- ES/RTY and NQ/RTY show a statistically clear asymmetry: the large-cap index slightly leads the small-cap index. It is
  worthless out of sample (negative R²).
- MES_SK/MNQ_SK is the same data source as the main files but a later window (2026-03-15 → 05-04). It is not an
  independent vendor (doc 02 §6).
- **Epps curves:**
  - ES/MES: 0.9916 → 0.9958 → 0.9975 → 0.9986 → 0.9995 → 0.9998.
  - MBT/BTC: 0.928 [0.918, 0.937] → 0.962 → 0.985 → 0.995 → 0.997 → 0.9986 (60-min n = 234).
  - The thin crypto future has by far the steepest curve, i.e. the stalest last trade.

**Answer to the required question.**
- ES and NQ 1m returns are almost perfectly contemporaneous (ρ(0) = 0.949).
- There is **no** lead in either direction that survives multiple-testing correction, has a stable sign across halves, or
  improves an out-of-sample forecast.
- The small statistically visible correlations at lags ±1 and ±9 are consistent with the product of each series' own
  autocorrelation and the contemporaneous link (derivation in D; R10 band check at all 20 lags). This is the same answer
  E11 C1 reached with a different design.

### F. Implementation
- **Pine v6:** a lagged second symbol could be requested with `request.security(sym, tf, close[1])`. The evidence says it
  carries no information at ≥ 1m for the index futures, so nothing is built.
- **Offline:** `pd_t1_leadlag.py` is a reusable cross-correlation harness: synchronous grid, runs, HAC, Holm, day
  bootstrap and OOS.

### G. Reliability
- High for ES/NQ:
  - n ≈ 84,000;
  - two halves;
  - RTH and ETH;
  - three robustness pairs;
  - a prior null in a different design (E11 C1).
- Limits: one vendor and one quarter (2026-01 → 04). The 2023-2025 history is not tested here at the cross-pair level
  (no synchronous ES history in the project).

### H. Failure
- **Reading a significant ρ(±1) as leadership.** It is bounce.
- **Testing many lags and pairs without Holm.** With 20 lags × 8 pairs, a few |t| > 2.5 are expected by chance.
  - Even with Holm, k = ±9 is rejected in 4 of 7 robustness pairs (§3 E).
  - A per-pair Holm rejection is therefore not, on its own, evidence of a lead. The test is whether the effect is
    asymmetric in k, stable in sign across halves, and useful out of sample.
- **Using H1-fitted coefficients on H1.** In-sample R² for ES ← NQ was +0.0021; out of sample it was −0.0017.
- **Non-synchronous grids.** Forward-filling a missing bar creates a fake lead. The harness uses only minutes where both
  series have real bars.
- **Thin contracts** (MBT): positive OOS R² comes from staleness, not discovery (§5).

### I. Validation (Phase 6)
- **PD-X03.** Re-run PD-T1 on TradingView-exported ES/NQ 1m for 2019-2025 (a second vendor and a longer period).
  Prediction: P2-P4 hold in each calendar year.
- **PD-X04 (needs 1-second data).** Prediction: max |ρ(k ≠ 0)| at 1 s exceeds the 1m value, and the sign of A is stable
  across halves. **NOT RUN.**

### J. APEX integration
- **M14 Intermarket: lagged-return lead features from a reference index future at ≥ 1m: EXCLUDE.** L2 evidence of no
  value (P2-P4).
- **M15 Feature Registry: a guardrail rule.** No feature may use lagged returns of a co-moving instrument unless it has a
  pre-registered OOS test that beats own lags. **INCLUDE-CORE** (rule).
- Contemporaneous divergence logic (SMT-style swing comparisons) is **not** evaluated by this test. It is a state
  comparison at swings, not a linear lead. See `dev-notes/study/smt_inter.final.md` and doc 28 when it exists.

### K. Sources
- Hasbrouck (2003): §2 K.
- Budish, E., Cramton, P., and Shim, J. (2015). The high-frequency trading arms race: frequent batch auctions as a market
  design response. *Quarterly Journal of Economics* 130(4). [peer-reviewed, full-text excerpt]
- Epps, T. (1979). Comovements in stock prices in the very short run. *Journal of the American Statistical Association*
  74, 291-298. [peer-reviewed, bibliographic]
- Lo, A., and MacKinlay, A. C. (1990), non-synchronous trading, *Journal of Econometrics*. [unverified]
- [K6-PD-T1], `pd_t1_posthoc.py`, `math_checks.py` (MATH-1, MATH-4), `math_checks_resume.py` (a), (b).
- Prior results: E11 C1; atlas 15 I6.

---

## 4. Discovery through the day and around the open

This section is the one doc 02 §3 cites as "[doc 04] §4".

### A. Concept
Two related questions:
- (a) **Through the day.** Which clock periods of the futures day carry most of the price variance and most of the daily
  move?
- (b) **Around the open.** How does an *opening* price, which comes from a call auction or from a computed index value,
  relate to the information already in the continuously traded future?

### B. Foundation
- **Barclay and Hendershott (2003)**, "Price discovery and trading after hours", *Review of Financial Studies* 16(4),
  1041-1073 [peer-reviewed, full-text excerpt]. 250 Nasdaq stocks, March-December 2000:
  - the weighted price contribution (WPC) method: the fraction of the close-to-open or close-to-close return that
    occurs in each period;
  - for the overall sample, **74% of close-to-open price discovery occurs in the pre-open, 15% in the post-close and 9%
    with the opening trade**. Almost none occurs overnight;
  - over half of close-to-open discovery occurs between 09:00 and 09:30;
  - in the highest-volume quintile, the final trade before 09:30 explains more than 99% of the close-to-open change. In
    the lowest-volume quintile, almost 20% of close-to-open discovery occurs with the opening trade;
  - combined after-hours discovery is 19% of close-to-close discovery for the highest-volume quintile, falling to 12% for
    the lowest.
  - Their setting (single stocks, thin after-hours trading in 2000) differs from 23-hour futures. The qualitative point
    carries over: discovery concentrates just before and at the moment the main session opens.
- **Barclay and Warner (1993)**, "Stealth trading and volatility", *Journal of Financial Economics* 34, 281-305, is the
  origin of the WPC measure [peer-reviewed, bibliographic].
- **Biais, Hillion and Spatt (1999)**, *Journal of Political Economy* 107(6) [peer-reviewed, abstract]. Paris Bourse
  pre-opening, where orders can be revised without commitment: early pre-open prices are noisy; closer to the open,
  indicative prices become informative ("learning").
- **Cao, Ghysels and Hatheway (2000)**, *Journal of Finance* 55(3) [peer-reviewed, abstract]. Nasdaq pre-opening: price
  discovery happens without trading, through non-binding quotes; crossed and locked quotes act as signals.
- **How the cash index opens** [official]:
  - CME's final-settlement page notes that the index's **opening value reflects the previous day's closing price for any
    component stock that has yet to open**, so the index value almost always begins at the previous close [official,
    excerpt].
  - CME's article on the Special Opening Quotation (SOQ) calls the "opening value" of the index "at best a misnomer". It
    notes the NDX SOQ is typically known only around 09:40 ET [official, opened].
  - S&P DJI's index-mathematics methodology defines the SOQ from each component's **official opening price**, whenever that
    occurs [official, excerpt]. Cboe's SOQ overview says the same for its settlement products [official, excerpt].
- **Auction mechanics** (NYSE opening imbalance publication, CME pre-open and indicative opening price): doc 02 §3
  [official, opened there].

### C. Mechanism
- **Futures through the day.**
  - The futures trade almost 23 hours.
  - Overnight, news is absorbed at low volume.
  - At **08:30 ET**, many scheduled US macro releases arrive (L3 by convention; the list of releases is [unverified] here).
  - At **09:30 ET** the cash equities' opening auctions resolve the overnight order imbalance in hundreds of stocks at once.
    Index arbitrage links that resolution to the future.
  - The close and settlement concentrate position-adjusting flow: the 16:00 ET closing auctions for the cash market, and
    the 14:59:30-15:00:00 CT VWAP for ES settlement (doc 02 §3).
    - "Position-adjusting" is an L4 description of a mechanism. The flow itself is not observed (doc 01 §14).
- **Cash index open.**
  - The index's first values at 09:30 mix opened components (current prices) with unopened ones (previous close).
  - A vendor's daily "open" for the index is therefore a *partially stale* number. How stale depends on how many seconds
    after 09:30 the vendor samples it and on how quickly the large-cap names open.
  - The future already shows the overnight move. The cash index "opens" with only part of it, then catches up.

### D. Mathematics
- **Slot measures** over 46 half-hour slots s of the Globex day d (18:00 → 17:00 ET):
  - r_{d,s} is the sum of valid 1m log returns in the slot, and R_d = Σ_s r_{d,s}.
  - Weighted price contribution: **WPC_s = Σ_d sign(R_d)·r_{d,s} / Σ_d |R_d|**, so that Σ_s WPC_s = 1.
  - **Identity (checked, (d)):** this equals the Barclay-Hendershott weighted form Σ_d (|R_d|/Σ|R|)·(r_{d,s}/R_d), since
    |R_d|·r_{d,s}/R_d = sign(R_d)·r_{d,s}. The maximum numerical difference was 3·10⁻¹⁷.
  - Variance share: **VS_s = Σ_d r_{d,s}² / Σ_d Σ_s r_{d,s}²**, so that Σ_s VS_s = 1.
  - WPC measures each slot's contribution to the day's **direction**. VS measures its share of **activity**. A slot can
    have a large VS and a small WPC (noise that reverses).
- **Cash-open staleness** (PD-T4):
  - g_SPX(d) = ln(O_SPX,d / C_SPX,d−1) and g_ES(d, τ) = ln(P_ES(d, τ) / P_ES(d−1, 16:00)).
  - Regression: g_SPX = a + b·g_ES(τ) + e.
  - If a fraction w of index weight is stale at the sampled instant, b ≈ 1 − w.
- **Attenuation check (derived).**
  - Could b < 1 come from errors in ES? With measurement-error variance σ_u² in x, OLS b = b_true·var(x*)/(var(x*) + σ_u²).
  - ES's last-trade noise is of order one tick, 0.25 points ≈ 0.4 bp at the 2026 price level, against a median overnight
    move of 36 bp. The attenuation factor is then ≥ 0.999.
  - So tick noise does not attenuate b.
  - **But one gross error in x did enter (R10).** On 2026-03-16 the vendor's continuous ES switches from the March to the
    June contract at the Sunday 18:00 ET open (roll step 49.56 points ≈ 74.5 bp).
    - g_ES(d, τ) is measured from the *previous* 16:00 close, on the old contract, so that day's x is 164 bp against a
      y of 63 bp.
    - That one point has leverage 0.11 and Cook's D 1.50 (the next largest is 0.80). It pulls b from 0.743 down to
      0.710.
    - The pre-registered estimate b = 0.710 is therefore partly an errors-in-variables artefact. The roll-free
      estimate is in E(b).

### E. Data

**(a) [K6-PD-T3]: variance and price contribution by half-hour slot** (day-block bootstrap CIs):

| Sample | Days | 09:30-10:00 VS (P[largest slot]) | 09:30 slot WPC | RTH VS | Overnight 18:00-09:30 WPC [CI] | Overnight VS | 08:30 slot VS / WPC | 16:00-17:00 WPC |
|---|---|---|---|---|---|---|---|---|
| NQL 2023 | 258 | **0.120** (0.98) | 0.141 | 0.690 | 0.262 [0.19, 0.34] | 0.281 | 0.065 / 0.077 | 0.024 |
| NQL 2024 | 259 | **0.124** (0.98) | 0.108 | 0.661 | 0.314 [0.23, 0.39] | 0.300 | 0.050 / 0.042 | 0.055 |
| NQL 2025 | 244 | **0.114** (1.00) | 0.161 | 0.629 | 0.269 [0.19, 0.36] | 0.337 | 0.024 / 0.035 | 0.061 |
| NQL 2023-25 | 761 | **0.118** (1.00) | 0.137 | 0.653 | 0.282 [0.232, 0.329] | 0.313 | 0.041 / 0.050 | 0.047 |
| ES 2026 | 61 | **0.109** (0.92) | 0.148 | 0.563 | 0.337 [0.18, 0.49] | 0.410 | 0.035 / 0.004 | 0.059 |
| NQ 2026 | 61 | **0.140** (0.99) | 0.193 | 0.581 | 0.320 [0.18, 0.46] | 0.394 | 0.032 / 0.027 | 0.049 |

- **P10 PASS:** the cash-open slot has the largest VS in every sample. A uniform share would be 1/46 = 2.2%.
- **P11 PASS:** RTH VS is above 50% in every NQL year.
- **P12 PASS:** overnight WPC > 0.15 with every CI excluding 0.
- **P13 PASS:** R² rises over the checkpoints (§1 E).
- **The VS ranking after the open slot:**
  - 10:00-10:30 is second in most samples: NQL 2023-25 0.080; ES 2026 0.075.
  - The 15:30 slot ranks high in NQL: 0.054.
  - The **08:30 slot** ranks 4th in 2023 (0.065) but falls to 0.024 in 2025.
  - The macro-release half-hour carries variance, but its share varies a lot by year, and it contributes little net
    direction in ES 2026 (WPC 0.004).
- **Overnight discovery is real.** About 26-34% of the day's net move (WPC) and 28-41% of its variance happen before the
  cash open. In 2026, overnight R² at 09:30 is 0.42 (ES) and 0.39 (NQ), against 0.23 in NQL 2023-25.

**(b) [K6-PD-T4]: SPX daily open vs ES at checkpoints τ** (59 days, 2026-01-21 → 04-15; iid day bootstrap B = 2000;
addendum pre-registered):

| ES checkpoint τ | b [95% CI] | R² [CI] | Residual RMSE (bp) | RMSE of g_SPX − g_ES (bp) |
|---|---|---|---|---|
| 09:25 | 0.685 [0.606, 0.740] | 0.949 [0.897, 0.979] | 11.8 | 26.2 |
| **09:30** | **0.710 [0.626, 0.767]** | **0.954 [0.905, 0.987]** | 11.2 | 23.6 |
| 09:31 | 0.705 [0.624, 0.760] | 0.949 | 11.8 | 24.3 |
| 09:32 | 0.700 [0.606, 0.771] | 0.939 | 12.9 | 25.1 |
| 09:35 | 0.688 [0.597, 0.761] | 0.915 | 15.2 | 27.3 |
| 09:40 | 0.651 [0.547, 0.735] | 0.879 | 18.1 | 31.9 |
| 09:45 | 0.634 [0.524, 0.733] | 0.846 | 20.4 | 34.3 |
| 10:00 | 0.573 [0.461, 0.689] | 0.767 [0.644, 0.852] | 25.1 | 42.2 |
| *Close: c_SPX on c_ES 16:00→16:00* | *0.982 [0.928, 1.015]* | *0.988; corr 0.994 [0.983, 0.999]* | *10.7* | *10.8* |

**R10 correction: the 2026-03-16 contract-switch day.** These figures are not pre-registered; they come from
`r10_redteam.py` R1, in the same folder. That day's ES move (x) includes the vendor's March→June roll step of about
74.5 bp (§4 D). Results without it:

| Specification | n | Open (09:30) b [95% CI] | R² | Resid. RMSE (bp) | Theil-Sen b | Close b [95% CI] | Close R² / RMSE |
|---|---|---|---|---|---|---|---|
| As pre-registered (all days) | 59 | 0.710 [0.630, 0.766]* | 0.954 | 11.2 | 0.742 | 0.982 [0.928, 1.015] | 0.988 / 10.7 bp |
| Roll day dropped | 58 | **0.743 [0.701, 0.774]** | **0.973** | 8.4 | 0.747 | **1.005 [0.991, 1.019]** | 0.997 / 4.8 bp |
| Roll step (74.5 bp) subtracted from x | 59 | 0.741 [0.702, 0.770] | 0.974 | 8.4 | 0.744 | 1.005 [0.992, 1.019] | 0.998 / 4.8 bp |

\* R10's own bootstrap; the author's draw gave [0.626, 0.767].

- Without the roll day, R² by τ is 0.964 / **0.973** / 0.966 / 0.957 / 0.931 / 0.892 / 0.862 / 0.781 for 09:25 /
  09:30 / 09:31 / 09:32 / 09:35 / 09:40 / 09:45 / 10:00. The slopes are 0.712 / 0.743 / 0.735 / 0.732 / 0.718 / 0.679 /
  0.667 / 0.605.
- The P25 peak at 09:30 survives. The margin over 09:25 and 09:31 (≤ 0.01) is within sampling noise.
- 2026-03-13 shows a large open difference (about −44 bp). It is unexplained, and it is not a roll day.

- **P23 PASS:** the close is synchronous. Without the roll day it is synchronous to within about 5 bp RMSE (b 1.005).
- **P24 PASS:** the open slope is 0.710 as registered, and 0.743 without the roll day. Both CIs exclude 1.
- **P25 PASS:** R² peaks at τ = 09:30, with or without the roll day.
- Intercepts are within about 0-2 bp. The median |SPX gap| is 27 bp; the median |ES 16:00 → 09:30| is 36 bp.
- **Reading (L4, consistent with the official method pages in B):**
  - the vendor's SPX daily open captures about **71-74%** of the overnight move ES has already priced, with 74% the
    roll-free estimate;
  - the R² peaks at ES's 09:30 price, so the "open" is sampled at or just after 09:30, when part of the index weight is
    still at the previous close;
  - **any gap statistic on the cash index understates the overnight move by about a quarter in this file:** about 26%
    roll-free, 29% as registered.
- **Vendor history (descriptive).** In the same vendor's SPX file, open = previous close on **97% of days in 2005**, 1.6%
  in 2015 and 0% in 2020-2026. The old history uses a different, fully stale convention. Doc 26 §5 [K4-T10] has the full
  year-by-year breakdown.
- **Replication disclosure.** Doc 26 §5 [K4-T17] had already run this regression on the same 59 days: slope 0.710, CI
  0.628-0.766. I found that only after running PD-T4. My result reproduces it from independent code. Because it is the
  same data and vendor, it is **not** independent evidence.
  - It also shares the 2026-03-16 roll-day observation. K4-T17's slope very likely needs the same correction, to about
    0.74.
  - That correction is not made here, because doc 26 is outside this review's scope.

**(c) Intraday momentum around the open and close** (doc 01 §B.4 has the participant framing):
- PA-T2 tested the Baltussen-form last-half-hour momentum: **P22 FAIL**. NQL in-sample b −0.0095 (t −0.93); out of sample
  b −0.0126; sign-hit 0.44.
- A post-hoc test in the Gao, Han, Li and Zhou (2018) form (first half hour, previous 16:00 → 10:00, predicting
  15:30 → 16:00) is also null: in-sample t −0.56, out-of-sample t −0.94.
- Gao et al. report the effect for SPY 1993-2013 [peer-reviewed, abstract]. It is not present in NQ 2023-2025 or ES/NQ
  2026 in our data.
- **R10 roll-day check (ES/NQ 2026 rows).** r_first is measured from the previous 16:00, so on 2026-03-16 it includes
  the contract switch (r_first 178-224 bp). Dropping that day leaves every row null:

  | Row | b (t) as published | b (t) without the roll day |
  |---|---|---|
  | ES, Baltussen form | +0.008 (0.37) | +0.012 (0.49) |
  | ES, Gao form | +0.004 (0.16) | +0.010 (0.35) |
  | NQ, Baltussen form | −0.007 (−0.34) | −0.004 (−0.19) |
  | NQ, Gao form | −0.008 (−0.31) | −0.003 (−0.10) |

### F. Implementation
- **Pine v6:**
  - The cash-open window is a clock window: `time(timeframe.period, "0930-1000", "America/New_York")`. The time zone is
    fixed, never the chart's (spec §14).
  - A time-of-day variance profile (M09) is a 46-slot (or bar-slot) array of rolling mean squared returns, updated only
    with confirmed bars.
  - On cash indices (`syminfo.type == "index"`), the daily open must be labelled "computed (partially stale)", and any
    gap-based feature must be disabled or replaced by a futures-referenced overnight move (doc 26 §5 J).
- **Offline:** `pd_t3_intraday.py` (slots, WPC, VS, checkpoints) and `pd_t4_t5.py` (open staleness).

### G. Reliability
- The variance peak at the cash open is the most stable result in this document: five samples, bootstrap probability of
  being the largest slot 0.92-1.00.
- The size of the overnight WPC is moderately stable: 0.26-0.34.
- The 08:30 slot is unstable by year.
- PD-T4 rests on one vendor and 59 days.

### H. Failure
- **Volume-weighted slot measures in place of returns:** they confuse activity with discovery.
- **Back-adjusted series across a roll inside a slot:** excluded by the per-day validity rule.
- **A contract switch between the reference close and the measurement.** This affects any gap or overnight-move
  statistic taken on an unadjusted continuous series: PD-T4, PA-T2, and EM-T3(c) in doc 02.
  - The per-day rule does **not** catch it, because the vendor's ES/NQ switch happens at the Sunday 18:00 ET open,
    between the previous 16:00 reference and the measured price.
  - On 2026-03-16 it added about 75 bp to ES's 16:00 → 09:30 move (R10).
  - Rule: exclude roll days, or subtract the roll step, in every cross-day statistic.
- **Applying cash-index gap logic to futures, or the reverse.**
- **Holiday sessions:** they distort slot shares. Days with < 600 valid returns are dropped.
- **DST:** the Globex day and the slots are defined in ET, from tz-aware timestamps.

### I. Validation (Phase 6)
- **PD-X05 (profile stability).**
  - The 46-slot VS profile estimated in year Y ranks the slots of year Y+1 with Spearman ≥ 0.8.
  - Run for NQL 2023 → 2024 and 2024 → 2025, and for ES/NQ when TradingView history is available.
- **PD-X06 (other markets).**
  - For CL and GC 1m where clean data exist: the largest-VS slot lies in 08:00-10:30 ET.
  - Prediction registered here. Not run: GC has vendor holes (doc 02 §4 E).
- **K4-EQ-X05 (doc 26).**
  - On TradingView SPX and ES 1m, β of SPX (prior close → minute k) on ES rises monotonically and exceeds 0.95 by
    k ≤ 10.
  - This is the direct test of the catch-up that PD-T4 implies. **NOT RUN** (no SPX intraday data).

### J. APEX integration
- **M09 Volatility / M12 Session: clock-time variance profile with the 09:30-10:00 ET peak.** **INCLUDE-CORE**, L2
  [PD-T3 P10].
- **M12 Session / M13 HTF: the overnight session is part of the discovery day.** Overnight highs and lows are formed by
  real discovery, not noise. **INCLUDE-CORE**, L2 [P12]. Whether they are better *targets* is a separate DOL question,
  not decided here.
- **M01 Data Integrity / M02: a "computed open" label for cash indices,** and no gap features on them. **INCLUDE-CORE**,
  shared with doc 26, L3 + L2 [PD-T4, K4-T17].
- **M11 Auction: an "auction open" tag on the first bar after a break.** **INCLUDE-OPTIONAL**, L3 (doc 02 §3).
- **M12: an 08:30 ET scheduled-release window flag.** **INCLUDE-OPTIONAL**, L3 by convention. Variance-only; no
  direction.
- **M18 Directional: last-half-hour or first-half-hour intraday momentum.** **EXCLUDE** [P22 FAIL; post-hoc Gao null].

### K. Sources
- Barclay, M., and Hendershott, T. (2003). Price discovery and trading after hours. *Review of Financial Studies* 16(4),
  1041-1073. [peer-reviewed, full-text excerpt]
- Barclay, M., and Warner, J. (1993). Stealth trading and volatility: which trades move prices? *Journal of Financial
  Economics* 34, 281-305. [peer-reviewed, bibliographic]
- Biais, B., Hillion, P., and Spatt, C. (1999). Price discovery and learning during the preopening period in the Paris
  Bourse. *Journal of Political Economy* 107(6). [peer-reviewed, abstract]
- Cao, C., Ghysels, E., and Hatheway, F. (2000). Price discovery without trading: evidence from the Nasdaq preopening.
  *Journal of Finance* 55(3). [peer-reviewed, abstract]
- Gao, L., Han, Y., Li, S. Z., and Zhou, G. (2018). Market intraday momentum. *Journal of Financial Economics*.
  [peer-reviewed, abstract]
- CME Group, final settlement procedures for equity index futures (SOQ). [official, excerpt]
- CME Group, article on the Special Opening Quotation ("at best a misnomer"). [official, opened]
- S&P Dow Jones Indices, Index Mathematics Methodology (SOQ definition). [official, excerpt]
- Cboe, SOQ overview. [official, excerpt]
- [K6-PD-T3], [K6-PD-T4], [K6-PA-T2], `pa_t2_posthoc_gao.py`; [K4-T17], [K4-T10] (doc 26 §5).

---

## 5. Do futures lead spot?

### A. Concept
- A future and its underlying (cash index, spot commodity, spot bitcoin) share an efficient price, up to carry (doc 23 §6).
- Which one moves first, and by how much time?

### B. Foundation
- **Equity index, historical:**
  - Kawaller, Koch and Koch (1987, *Journal of Finance*), minute data 1984-85: S&P 500 futures led the cash index by
    **20-45 minutes**; the index rarely led the futures by more than one minute [peer-reviewed; study x1_internals, via a
    secondary citation; not opened by me].
  - Stoll and Whaley (1990, *JFQA*): futures lead by about **5 minutes**, after accounting for infrequent trading of index
    components [peer-reviewed; study x1_internals; not opened by me].
- **Equity index, modern:**
  - Hasbrouck (2003): the E-minis dominate at one-second resolution.
  - Budish, Cramton and Shim (2015): the ES-SPY arbitrage window is a median 7 ms in 2011.
  - The study lens summarises that the lead has shrunk from minutes to sub-second [study x1_internals].
- **Why the old lead was partly mechanical.** The cash index is computed from last trades of hundreds of stocks, some of
  them thinly traded. Its staleness alone creates an apparent futures lead (the Stoll-Whaley adjustment). That is the same
  mechanism as PD-T4 at the open.
- **Crypto:** the literature on CME bitcoin futures vs spot discovery was **not reviewed here**. Doc 27 §3 covers the
  contract mechanics and the basis.

### C. Mechanism
- There are two different "leads", and they should not be confused:
  1. **Informational:** traders with news act first in the cheapest, most liquid, most levered venue. Usually that is the
     future.
  2. **Mechanical:** one series is staler (a computed index, a thin contract). The fresher series *appears* to lead at any
     sampling interval comparable to the staleness.
- At 1m on liquid futures vs a liquid spot venue, both kinds are smaller than the bar.
- At the cash open (PD-T4) and on a thin micro (MBT), the mechanical lead is visible in bars.

### D. Mathematics
- **Stale index.** With weight w_t of components stale at time t, the index return over [0, t] ≈ (1 − w_t)·r_true + w_t·0.
  So the regression slope on a fresh future ≈ 1 − w̄ (§4 D).
- **Error correction at 1m.** In the PD-T1 OOS regression of MBT on lagged BTC and lagged MBT, the cross-lag
  coefficients are 0.57, 0.47, 0.36, 0.22, 0.14 alongside the own lags. Large, decaying cross-coefficients are the reduced
  form of a stale series closing its gap to a fresh one.

### E. Data
- **Index (cash vs future), daily open:** PD-T4, §4 E. b = 0.710 at the open and 0.982 at the close as registered;
  0.743 and 1.005 without the 2026-03-16 contract-switch day (R10). The intraday catch-up is not measurable without SPX
  1m data.
- **Crypto, both directions at 1m** (27,405 synchronous minutes; Bitstamp BTC/USD vs CME Micro Bitcoin, 2026-02-22 →
  03-27; train/test 12,129 / 11,993):

| Direction (target ← predictor) | ρ(−1) | ρ(+1) | A [95% CI] | OOS R² vs zero | OOS R² rel. own lags | Sign-hit |
|---|---|---|---|---|---|---|
| MBT ← BTC (futures predicted from spot) | +0.032 | +0.027 | −0.010 [−0.021, 0.002] | +0.0156 | **+0.0166** | 0.559 |
| BTC ← MBT (spot predicted from futures) | +0.027 | +0.032 | +0.010 [−0.002, 0.021] | +0.0040 | **+0.0053** | 0.534 |

- **P26 PASS** (weak, exploratory prediction): the spot ← futures gain is smaller than the futures ← spot gain.
- Both directions have small positive correlations at ±1. Neither passes Holm.
- PD-T2 could not identify CS or IS for this pair: α_1 had the wrong sign; CS 1.25 [−0.75, 3.43].
- **Reading (L4).**
  - MBT is a thin contract with a coarse $5 tick, so its last trade is staler: the Epps-implied staleness is 4.3 s vs
    0.9 s for ES/NQ, and its ETH has 12.6% missing minutes (doc 02 §4).
  - It therefore error-corrects toward spot more than spot toward it.
  - Bitstamp is one spot venue among many, so nothing follows about "futures vs the spot market" as a whole.
  - Costs are not modelled. The median MBT forecast is 1.3 ticks, which is likely below the round-trip cost of trading it.

### F. Implementation
- **Pine v6:**
  - For a cash-index chart, an optional futures reference symbol (M14) can supply the overnight move that the index open
    understates.
  - No lead-based signal is built.
- **Offline:** `pd_t4_t5.py`.

### G. Reliability
- Index lead at bar scale: conclusion by literature (L3/peer-reviewed); no intraday cash data tested here.
- Crypto 1m: one quarter, one spot venue, one futures contract.

### H. Failure
- Calling a stale-series artefact "smart money in the futures".
- Ignoring the basis: futures and spot differ by carry (doc 23 §6; doc 27 §3).
- Using a 24/7 spot series against a futures series with a daily halt without restricting to synchronous minutes.

### I. Validation (Phase 6)
- **PD-X07.** Repeat PD-T5 with a second spot venue (Coinbase or Binance 1m from TradingView) and with BTC1! (the standard
  contract).
  - Prediction: futures ← spot OOS R² rel. own falls below 0.005 for the standard contract.
  - It stays above 0.005 for the micro only if the micro is staler (a steeper Epps curve).

### J. APEX integration
- **M14 Intermarket: futures reference for a cash-index chart** (overnight context only, no direction). **INCLUDE-OPTIONAL**,
  L2 [PD-T4].
- **M14: spot ← futures or futures ← spot lead features at ≥ 1m.** **EXCLUDE** for index futures (L2 null).
  **RESEARCH-ONLY** for thin crypto futures (staleness error-correction; costs unmodelled).

### K. Sources
- Kawaller, I., Koch, P., and Koch, T. (1987). *Journal of Finance*. [peer-reviewed; via study x1_internals and a
  secondary citation]
- Stoll, H., and Whaley, R. (1990). *Journal of Financial and Quantitative Analysis*. [peer-reviewed; via study
  x1_internals]
- Hasbrouck (2003); Budish, Cramton and Shim (2015): §2 K, §3 K.
- [K6-PD-T1] (MBT ← BTC), [K6-PD-T2], [K6-PD-T4], [K6-PD-T5].

---

## 6. What OHLCV can and cannot reveal about price discovery

| Question | From OHLCV? | Level | How, and what we found | Where |
|---|---|---|---|---|
| When in the day the variance arrives | **Yes** | L2 | Slot variance shares; the cash open is largest every year | §4, PD-T3 |
| When in the day the net move is made | **Yes** (daily aggregate) | L2 | WPC; overnight 0.26-0.34 | §4 |
| Whether the price up to t is an unbiased forecast of the close | **Yes** | L2 | β_t ≈ 1; 29 of 30 CIs contain 1 (exception: NQL 2023 15:00, 1.052 [1.008, 1.096]) | §1 |
| Whether a reference market's *past bar* predicts this one | **Yes, testable** | L2 | At ≥ 1m on index futures: no | §3 |
| Contemporaneous co-movement and its scale dependence | **Yes** | L2 / L4 | ρ(0) and the Epps curve; implied staleness | §3 |
| How stale a computed index open is | **Yes, with a reference future** | L2 / L4 | slope 0.71 (registered), 0.74 without the roll day | §4 |
| Which venue leads at sub-second scale | **No** | — | Needs timestamps finer than the lead (ms). 1m IS bounds ≈ [0, 1] | §2, §3 |
| Hasbrouck IS / Gonzalo-Granger CS | **No (not identifiable at ≥ 1m)** | L4 without identification | PD-T2 | §2 |
| Pre-open indicative prices and imbalances | **No** | — | Not in bars. Exchange imbalance feeds only (doc 02 §3) | §4 B |
| Who traded (informed, dealer, retail) | **No** | L5 if claimed | Participant identity is not in bars (doc 01) | doc 01 |
| Why the price moved (news, flow, hedging) | **No** | L5 if claimed | Bars carry outcomes, not reasons | — |
| Whether a quote-based (not trade-based) price discovery occurred | **No** | — | Quotes are not in OHLCV | §4 B (CGH 2000) |

---

## 7. Spec §4 terms: what this document covers and where the rest lives

| Spec §4 term | Covered here? | Where |
|---|---|---|
| Price discovery | **Yes** | §1-§5 |
| Competitive auctions | **Yes**, partly: opening and closing auctions as discovery events | §4; mechanics in doc 02 §3 |
| Market equilibrium | **Yes**, as the efficient-price / martingale concept | §1 (L4 model) |
| Value areas, volume distribution, acceptance, rejection, responsive and initiative buying/selling, failed auctions, value migration, balance and imbalance, range extension, excess, rotation, trend auctions | **No** | `05_AUCTION_THEORY/`, atlas 07 |
| Opening range dynamics, initial balance | Input only: the 09:30-10:00 slot carries 11-14% of daily variance and 0.11-0.19 of daily WPC | §4 E. Definitions in `05_AUCTION_THEORY/` and `30_SESSION_RESEARCH/` |
| Single prints, poor highs and lows | **No** | `05_AUCTION_THEORY/` |

---

## 8. APEX integration register (this document)

| Feature / rule | Decision | Module | Evidence level | Basis |
|---|---|---|---|---|
| Martingale baseline (zero drift, clock-scaled variance) for every forecast | INCLUDE-CORE | M20, M21 | L4 model; L2 support | β_t CI ∋ 1 in 29 of 30 sample-checkpoints, about chance for the one exception [PD-T3; R10-R6] |
| Clock-time variance profile with the 09:30-10:00 ET peak | INCLUDE-CORE | M09, M12 | L2 | P10 in 5/5 samples |
| Overnight session as part of the discovery day | INCLUDE-CORE | M12, M13 | L2 | Overnight WPC 0.26-0.34, CI > 0 [P12] |
| Cash-index "computed open" label; no gap features on cash indices | INCLUDE-CORE (with doc 26) | M01, M02 | L3 + L2 | slope 0.710 registered, 0.743 [0.701, 0.774] without the roll day [PD-T4, R10-R1; K4-T17 shares the roll day]; official SOQ pages |
| Registry rule: no lagged-intermarket features at ≥ 1m without a pre-registered OOS win over own lags | INCLUDE-CORE (rule) | M15 | L2 | PD-T1 P2-P4, P6 |
| Futures reference for cash-index overnight context | INCLUDE-OPTIONAL | M14 | L2 | PD-T4 |
| Auction-open tag on the first bar after a break | INCLUDE-OPTIONAL | M11 | L3 | doc 02 §3 |
| 08:30 ET scheduled-release window flag (variance only) | INCLUDE-OPTIONAL | M12 | L3 | 08:30 slot VS 2.4-6.5%, unstable by year |
| Lagged index-future returns as directional evidence | EXCLUDE | M14, M18 | L2 null | PD-T1; E11 C1 |
| IS / CS / ILS computed in Pine | EXCLUDE | — | L4, unidentified | PD-T2, MATH-2 |
| IS / CS / ILS offline with tick data | RESEARCH-ONLY | offline | L4 | PD-X02 |
| Futures ← spot error-correction on thin crypto futures | RESEARCH-ONLY | offline / M14 | L2 + L4 | OOS R² rel. own +0.0166, costs unmodelled |
| First- or last-half-hour intraday momentum | EXCLUDE | M18 | L2 null | P22 FAIL; post-hoc Gao null |
| Any claim of *who* discovered the price | EXCLUDE | all | L5 | Part XXVII; doc 01 |

---

## 9. Phase-6 validation list (pre-registered here; none run)

| ID | Test | Prediction | Needs |
|---|---|---|---|
| PD-X01 | Unbiasedness β_t on TradingView ES/NQ 1m, 2019-2026 | CI ∋ 1 at every checkpoint in ≥ 90% of years | TV export |
| PD-X02 | IS/CS at 1 s for ES/MES and NQ/MNQ | IS bound width < 0.2; E-mini IS midpoint > 0.5 | tick or 1 s data |
| PD-X03 | PD-T1 on TradingView ES/NQ 1m, 2019-2025 | P2-P4 hold in every calendar year | TV export |
| PD-X04 | PD-T1 at 1 s | max \|ρ(k ≠ 0)\| larger than at 1m; sign of A stable across halves | 1 s data |
| PD-X05 | Slot-VS profile stability, year Y → Y+1 | Spearman ≥ 0.8 | NQL (have); TV |
| PD-X06 | Largest-VS slot on CL and GC | within 08:00-10:30 ET | clean CL/GC 1m |
| PD-X07 | PD-T5 with a second spot venue and the standard BTC future | standard contract: futures ← spot OOS R² rel. own < 0.005 | TV export |
| K4-EQ-X05 | SPX catch-up after the open (doc 26) | β rises monotonically, > 0.95 by minute 10 | SPX 1m |

---

## 10. Consolidated sources

**Peer-reviewed**
- Hasbrouck (1995), *JF* 50(4), 1175-1199 [abstract].
- Gonzalo and Granger (1995), *JBES* 13(1), 27-35 [abstract].
- Hasbrouck (2003), *JF* 58(6), 2375-2400 [abstract].
- Yan and Zivot (2010), *JFM* 13(1), 1-19 [abstract].
- Putniņš (2013), *JEF* 23 [SSRN abstract].
- Baillie, Booth, Tse and Zabotina (2002), *JFM* 5(3), 309-321 [bibliographic].
- Harris, McInish, Shoesmith and Wood (1995), *JFQA* [bibliographic].
- Budish, Cramton and Shim (2015), *QJE* 130(4) [full-text excerpt].
- Epps (1979), *JASA* 74, 291-298 [bibliographic].
- Barclay and Hendershott (2003), *RFS* 16(4), 1041-1073 [full-text excerpt].
- Barclay and Warner (1993), *JFE* 34, 281-305 [bibliographic].
- Biais, Hillion and Spatt (1999), *JPE* 107(6) [abstract].
- Cao, Ghysels and Hatheway (2000), *JF* 55(3) [abstract].
- Gao, Han, Li and Zhou (2018), *JFE* [abstract].
- Kawaller, Koch and Koch (1987), *JF* [via study].
- Stoll and Whaley (1990), *JFQA* [via study].
- Lo and MacKinlay (1990) [unverified].

**Official**
- CME Group: final settlement procedures (SOQ) [excerpt]; SOQ article [opened].
- S&P Dow Jones Indices: Index Mathematics Methodology [excerpt].
- Cboe: SOQ overview [excerpt].

**Project tests** (`apex/validation/python/kb/K6_exchange_discovery/`):
- PD-T1 (`pd_t1_leadlag.py`, `pd_t1_posthoc.py`);
- PD-T2 (`pd_t2_infoshares.py`);
- PD-T3 (`pd_t3_intraday.py`);
- PD-T4 and PD-T5 (`pd_t4_t5.py`);
- PA-T2 (`pa_tests.py`, `pa_t2_posthoc_gao.py`);
- MATH-1..4 (`math_checks.py`, `math_checks_posthoc.py`);
- derivation checks (`math_checks_resume.py`);
- ledger `RESULTS.md`.

**Project documents:** doc 02, doc 23 §6, doc 26 §5 (K4-T10, K4-T17), doc 27 §3, atlas 15 (I6), study x1_internals,
E11 C1 (as cited in `PREREG.md`).

---

## Red-team review (R10)

R10 is the independent red team; this review is dated 2026-12-10. It covered:
- completeness against the A-K template and spec §4;
- the sources;
- the maths;
- a re-run of every K6 script;
- evidence and source labels;
- Pine claims against the v6 docs mirror.

The audit code is `apex/validation/python/kb/K6_exchange_discovery/r10_redteam.py`, with output in
`out/r10_redteam.json`. It is **not pre-registered**: it contains robustness, transcription and leakage audits only.

**Verdict: pass with fixes.** No fabricated number or source was found. Two claims were materially wrong: the PD-T4
headline, and "every β_t CI contains 1". Both are corrected above.

### What R10 reproduced
- **Every K6 script, re-run from unchanged code** in an isolated copy (13 scripts, fixed seeds).
  - 10 JSON outputs are byte-identical.
  - `pd_t1_leadlag.json` and `pd_t2_infoshares.json` differ only in the runtime field `secs`.
  - `math_checks.json` differs only by two fields the author added later (deviation 6 in `RESULTS.md`).
  - Every table in this document was traced to those JSON files: PD-T1, the robustness pairs, Epps, PD-T2, PD-T3,
    PD-T4 and PA-T2. They match.
  - One range was wrong: the 09:30 slot's WPC is 0.11-0.19, not 0.14-0.19 (§7 fixed).
- **Pre-registration.** The SHA-256 hashes of `PREREG.md` and `PREREG_ADDENDUM_PD_T4_T5.md` match `out/*.sha256`, and
  `PREREG.md` predates the outputs.
- **Leakage and lookahead.** None found.
  - OOS fits are H1 trading days → H2 trading days.
  - Predictors are lags ≤ t−1.
  - Returns are taken only between consecutive minutes of one Globex day.
  - One minor point: the day bootstrap assigns NaT minutes a dummy day code, which is negligible.
- **Maths re-derived by hand:**
  - CS = α_2/(α_2 − α_1);
  - pure-noise CS = s_2²/(s_1² + s_2²), with α_1 = −s_1²/(s_1² + s_2²);
  - the ILS = 0.5 condition;
  - E|τ_1 − τ_2| = 1/λ_1 + 1/λ_2 − 2/(λ_1 + λ_2), which gives s = 50 s for mean gaps of 20 s and 60 s, and
    1 − s/Δ = 0.750 / 0.850 / 0.875 / 0.888;
  - the leak ρ_xy(k) = ρ_xy(0)·φ_y(k);
  - the WPC identity;
  - the unbiasedness implications;
  - Holm |t| > 3.02 for 20 tests;
  - iid SE 1/√84,000 = 0.0035.
- **Numbers recomputed:**
  - ILS midpoint 0.1935 from the case-(ii) IS bounds and CS;
  - CS 0.682 (ES/MES) and 0.311 (NQ/MNQ) from the published α;
  - implied staleness 0.91 s (ES/NQ), 0.50 s (ES/MES) and 4.3 s (MBT/BTC). The code uses 3600(1 − k)/59 against the
    exact 3600(1 − k)/(60 − k), a negligible difference.
- **Sources.** R10 re-opened the Budish, Cramton and Shim abstract and working paper: median arbitrage duration 97 ms
  (2005) → 7 ms (2011), confirmed.

### Changes R10 made
1. **PD-T4 roll contamination** (§0, §4 D, §4 E(b), §4 H, §5 E, §6, §8).
   - The vendor's ES switches from the March to the June contract at the 2026-03-15 18:00 ET open (step 49.56 points,
     about 74.5 bp). PD-T4 measures ES from the previous 16:00 close, so the 2026-03-16 observation carries the step.
   - That observation has Cook's D 1.50 at the open and 1.68 at the close.
   - Roll-free results: open b 0.743 [0.701, 0.774], R² 0.973; close b 1.005 [0.991, 1.019], RMSE 4.8 bp.
   - P23-P25 still pass. "71%" became "71-74%", and "about 30%" became "about a quarter".
   - The attenuation check's claim that b = 0.71 is not an errors-in-variables artefact was corrected.
2. **β_t CIs** (§1 E, §6, §8). "Every CI contains 1" was false: NQL 2023 at 15:00 gives 1.052 [1.008, 1.096], so 29 of
   30 contain 1. That is consistent with chance, and the martingale reading is kept.
3. **Back-adjustment** (§1 H). The statement that back-adjustment cannot bias returns within a day was wrong for an
   additive adjustment, which scales % returns by P_raw/P_adj. It does cancel in within-day ratios.
4. **Lag leak** (§0, §3 E). "Equals" became "consistent with": all 20 lags lie within 0.74 HAC SE of the band
   ρ(0)·[ACF_ES(k), ACF_NQ(k)]. The author had checked only ±1 and ±9.
5. **Holm rejections at k = ±9 in robustness pairs** were disclosed (§3 E, §3 H): ES ← YM, ES ← RTY, NQ ← RTY and
   ES ← MES. They are symmetric, so they are not leadership. The earlier text said only that a few |t| > 2.5 occur by
   chance.
6. **Synthetic CS range** corrected from "0.799-0.789" to 0.789-0.801. The equal-noise result (CS ≈ 0.5, ILS 0.49-0.53)
   and synthetic case (iii), a noisy leader, were added (§2 D, §2 E).
7. **PA-T2 roll-day check** was added (§4 E(c)). The null is unchanged.
8. **MBT/BTC basis trend** was added to §2 H: 45 → −5 bp over the PD-T2 window, which is expiry convergence.

### Residual concerns
- **K4-T17 in doc 26** reports the same 0.710 on the same 59 days, roll day included. It needs the same correction,
  which R10 did not make, because doc 26 is outside this review.
- **PD-T4 remains one vendor and 58-59 days.**
  - 2026-03-13 shows an unexplained −44 bp open difference.
  - The roll-free figures are R10 audits, not pre-registered tests.
- **The k = ±9 bump has no identified cause.** It appears in every CME pair and, more weakly, in MBT ← BTC. A vendor
  aggregation artefact is possible and untested.
- **MBT has no roll table** in the data catalogue, and the PD-T2 VECM has no trend term for the converging basis. The
  wrong-signed α_1 may partly reflect this; that is not tested here.
- **The NQL back-adjustment factor for 2023 is unmeasured**, because there is no unadjusted NQ before 2025-03. Within-day
  ratios are unaffected to first order; anything in % levels is not.
- **Sources not re-opened by R10:** Hasbrouck (1995, 92.7%), Hasbrouck (2003), Putniņš (2013), Barclay and Hendershott
  (2003), Gao et al. (2018), and the CME and S&P DJI SOQ pages. R10 relies on the author's excerpts for these. The
  statements are consistent with R10's prior knowledge, but that is not verification.
- **Pine claims in this document** (`time()` with a fixed IANA zone; `request.security(..., close[1], lookahead_on)` as
  the non-repainting idiom) match the docs mirror. Nothing here was compiled.
