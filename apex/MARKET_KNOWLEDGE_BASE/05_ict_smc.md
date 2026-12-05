# 05 · ICT, SMC and Price Imbalance

Author role: R3a · ICT / SMC / price-imbalance specialist. Spec coverage: APEX_ULTIMATE_SPEC §5 in full (FVG, iFVG, order blocks, breaker blocks, mitigation blocks, BPR, liquidity voids, displacement, retracement, premium/discount, OTE, inducement, consequent encroachment, repricing, imbalance mitigation; for every zone: formation, boundaries, confirmation, invalidation, mitigation, age, size in ATR, freshness, reaction, expiry; no double counting of overlapping names). It also covers the ICT time concepts (killzones, macros, Silver Bullet, Power of 3 / AMD, IPDA, midnight open), the ICT/SMC parts of §2.2, and the matching parts of APEX ∞ §6 / §6.1-6.3 and Module 07 (Imbalance Engine). It applies the honesty and testing rules of §13, §15 and §20-§25 throughout. This is a Phase 3 research document. It changes no production code.

**Provenance markers**

| Marker | Meaning |
|---|---|
| [study:key §x] | A number from a combined study report (`scratchpad/brief/study/<key>.final.md`). That report gives the dataset, the sample and whether its researcher B re-checked the source. I opened every report cited this way in this session: ict_pd, ict_time, smc_impl, ict_liq and competitors in full or in the cited sections; ict_struct, skeptic, price_action and calib_ml in the cited sections. |
| [E3] | A number I read in this session from Part B of the team's pre-registered experiment `apex/research/experiments/E3_dol_hypotheses.md`. Part A was frozen before any outcome was computed (SHA-256 `5bec90bb…083b`). Part B applies the frozen pass rules mechanically. *R10 update (2026-11-30):* E3 now carries an R10 red-team verification dated 2026-11-28 (E3 §R10.4, verdict "Confirmed with corrections"). Its corrections that matter here: the H4b opposing-FVG coefficient comes from BTC only, and session and lvr shift the reach level but cannot reorder simultaneous targets. Both are applied below. |
| [R3a-Tn] | A **mechanics-only** test I ran in this session. It measures zone density, size, overlap, time-to-touch and same-bar depth. It makes no claim about forecasting, so it does not pre-empt any Phase 6 experiment. Script: `scratchpad/r3a_tools/r3a_zones.py`; raw output: `scratchpad/r3a_tools/out_r3a_zones_all.txt`. Run it with `python3 -I`. |
| [v2:Lnnn] | A line in the frozen DOL Engine v2 copy `scratchpad/brief/baseline_v2.pine` (2,448 lines), read in this session. |
| [docs] | The Pine v6 documentation mirror `scratchpad/docsrc/jabez4jc_pinescriptv6`, read in this session (file and line given). |
| [verified] | I opened the primary source (or its abstract) in this session. |
| [study-verified] | A study report says its researcher opened the source. |
| unverified | Nobody in this project opened the primary source. |

**Classes:** E = established market mechanics or exchange documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested, or unsupported when tested. **Grades:** strong, moderate, weak, none. A grade measures how strong the evidence is. Whether that evidence **supports**, is **null** on, or **contradicts** the practitioner claim is stated separately. A high grade on a null result means "we are confident the claimed effect is absent".

---

## Headline: what the evidence says

1. **ICT/SMC zones are objectively computable, but they are not better destinations than a random price at the same distance.**
   - FVG near-edge reach minus a distance-matched random level: +0.4 pp (z 0.3, n 1,756) on CME 1H; −0.6 pp (n 4,950) on CME 5m; −1.6 pp (z −1.8, n 3,337) on BTC 1H; −2.9 pp (z −1.5, n 935) on SPX/NDX daily [study:ict_pd §2.2].
   - Pre-registered E3 H4a, out of sample: FVGs reached at +1.15 pp [−0.79, +3.12] (1H, n 19,519) and −1.62 pp [−3.26, −0.11] (5m, n 19,462) relative to a random level at the same distance. **H4a not supported** [E3].
   - Order blocks: −1.8 to +2.4 pp [study:ict_pd §2.2]. Nordman's vendor study (re-fetched by the skeptic's researcher B): FVG returns 73.0% vs 72.9% for random levels (38,114 vs 380,599); OB 73.7% vs 73.7% (10,986) [study:skeptic C5, C8].
2. **Breakers are weak targets, and v2 defines them wrongly.** Once price has left a breaker, it is reached 5-9 pp less often than a random level on 1H (BTC −7.5 pp, z −4.4; CME −4.9 to −8.3 pp). v2's `tookL` gate reproduces only 11-24% of template breakers [study:ict_pd §0.3, §2.2].
3. **Reaction at a zone is small and short-lived.** The first touch of an FVG gives a ±1 ATR race in the gap's direction of 50.0% (CME 1H, n 4,283), 50.0% (5m, n 12,717), 52.0% (BTC) and 52.3% (daily). The first retest of an iFVG holds 49.1-50.2% (n ≈ 25,000) [study:ict_pd §2.2]. Published reaction edges are about +5 pp above random at minutes, with no tradeable edge after costs (Barot; Nordman edge ratio +3.7% at 5 min, −0.2% at 1 h) [study:skeptic C6].
4. **Overlapping names are the norm, not the exception.** [R3a-T2] At any bar, the live zones and pools within 10 ATR collapse into about **half as many distinct price regions** (raw/merged ratio 1.97-2.07 in four datasets). About **64%** of objects share a region with an object of another family. **64-71% of live order blocks overlap a liquidity-pool band**. The likely reason (not separately measured) is that the block sits at or near the leg low, which is often itself a confirmed swing pool. Counting names as independent confluence would roughly double the apparent evidence. §3.2 and §4 give the de-duplication rule. *R10 re-run:* those figures come from merging every live object within 10 ATR by chaining, with no side split and no width cap. Under the rule this document actually proposes (side split, in-zone objects excluded, W_max = max(1.5·A, widest member)), the raw/region ratio is **1.56-1.65**, and **51-53%** of objects share a region with another family (same four datasets; script `scratchpad/r10_05_tools/r10_t2_greedy.py`). The rule therefore cuts the candidate count by about 35-40%, not by half.
5. **The only ICT path claim with support is small.** Each untouched *opposing* FVG between price and a target lowers reach by about 2-3 pp: −2.8 ± 0.8 pp on 1H (n 4,757), negative in 11 of 12 datasets [study:ict_liq §0.4]. E3 finds a pooled 1H coefficient of −0.105 per FVG (p 0.0014, Holm 0.003) but no out-of-sample skill (ΔBrier +0.58e-4 [−3.42, +4.51]) [E3 H4b]. **R10 correction in E3:** the pooled 1H rows are 78% BTC and the coefficient comes from BTC alone. CME-only 1H is +0.053 (p 0.36), and 5m is −0.028 (p 0.32). Owned by `03_liquidity_theory.md` F23, which after its own R10 review applies a prior (−0.10 logit per zone) only on crypto charts of 1H and above, and zero elsewhere.
6. **ICT time effects are volatility-clock effects.**
   - Macro windows: +0.58 ± 0.48 pp sweep residual beyond the clock (61,244 windows). Silver Bullet hours: +0.19 ± 0.61 pp [study:ict_time §1.5].
   - Power of 3 / AMD on NQ, N = 484: no directional information beyond the daily trend (with trend 62-71% right, against it 25-30%); 57% of targets delivered before the 09:40 entry [verified: Taylor 2026, arXiv 2610.35887, abstract].
   - The midnight open is not special: +0.27 ± 1.14 pp over neighbouring hourly opens at equal distance (1,412 instrument-days) [study:ict_time §1.3].
   - What is real: the volatility clock (ES 5-minute variance at 09:30 is 4.7× the daily mean, 0.20× at 23:30) and, on equity-index futures only, a US cash-open drive (+10 to +15 pp beyond the clock for 20-minute windows starting 09:20-09:59 ET, one 60-day sample) [study:ict_time §0.1, §1.17]. In E3, time of day is the only factor beyond distance and volatility with a large out-of-sample gain in reach skill, and only on 5m (ΔBrier +55.7e-4, ΔAUC +0.018, Holm p < 1e-4; 1H +0.98e-4, Holm 0.63) [E3 H6]. It is the same for every candidate at a given bar, so it shifts the reach *level* but cannot reorder simultaneous targets [E3 B.6, R10.4].
7. **Premium/discount, OTE and inducement add nothing beyond geometry.** The ICT rule "bullish bias + discount → up" scored 49.5% (n 3,001) [study:ict_struct §1.9]. REJECT sweeps on ICT's reversal side *continued* more (+1.7 ± 1.4 pp on 1H; +5.1 ± 1.9 pp on 5m) [study:ict_liq B8]. Fibonacci retracement ratios show no clustering (bump index 0.85-1.11 at Fibonacci ratios vs 0.85-1.23 at placebo ratios, about 39,000 legs) [study:price_action §0.1].

**Design consequence.** APEX keeps a complete, correct, non-repainting zone engine (Module 07). It needs zones for three things: the user's vocabulary and look ("Target: BEFVG"), the candidate set the DOL ranker chooses from, and the one supported path feature. Every zone enters ranking with **zero intrinsic weight**, except breakers (prior < 1) and the opposing-FVG path cost (a small negative prior on crypto charts of 1H and above only; zero elsewhere, per 03 F23 after R10). Each price region is counted **once**. ICT time concepts become **one** quantity: a learned time-of-day volatility surface. Killzone labels are descriptive and optional. Macros, Silver Bullet and AMD are excluded from scoring and can only re-enter through the gated per-chart ledger.

---

## 0. Common notation and the knowable-at convention

The notation follows `04_market_structure.md` §0 and `03_liquidity_theory.md` §1.4, so the three documents compose.

| Symbol | Definition |
|---|---|
| O_t, H_t, L_t, C_t | Bar t open, high, low, close. τ = `syminfo.mintick`. Δ = chart bar length in seconds. |
| A_t | Wilder ATR(14) at the close of t (`ta.atr(14)`). |
| A\*_t | A_{t−1}. Used when the event bar's own range must not inflate its threshold. |
| A^f_t | max(A_t, ATR200_t): the slow-floored ATR (v2's `atrE` [v2:L877]). Used for width gates and ejection, so a quiet hour does not shrink every gate. On 5m CME data, ATR14/ATR200 runs from 0.53-0.71 in the quietest hour to 1.34-1.72 in the busiest [study:smc_impl E15]. |
| u_H | The horizon volatility unit from `09_volatility.md`. Used for any distance that feeds a reach estimate. |
| ε | max(0.10·A_t, 2τ): the equality / merge tolerance (v2 `eqTol`). |
| s | Side of a candidate relative to price: +1 above (buy-side target), −1 below (sell-side target). |
| d | Polarity of a zone: +1 bullish (support-type: a bullish FVG, a bullish OB), −1 bearish. A bullish zone below price is a sell-side *target* (s = −1) and a long *entry* location. |
| [b, u] | Zone bottom and top. CE = (b + u)/2. Near edge e: u for a zone below price, b for a zone above. Far edge f: the other one. |
| K@t | "Knowable at the close of bar t": the bar on which `barstate.isconfirmed` is true. A zone referenced to an earlier bar i but K@t may not influence any score, signal, alert or drawing before the close of t. |
| HTF idiom | `request.security(sym, tf, expr[1], lookahead = barmerge.lookahead_on)`. The docs: "The `[1]` offset to the series and the use of `lookahead = barmerge.lookahead_on` are interdependent. *Neither* can be removed without compromising the integrity of the function" [docs: concepts/repainting.md:189]. |
| S(δ; H, s, b) | The chart's empirical frequency that a level δ units away on side s is touched within H bars, keyed by time-of-day block b and partially pooled. This is v2's excursion surface [v2:L1058-1062, 1284-1300], re-keyed by time of day (see the volatility-clock entry). **It is the baseline every "zones attract price" claim must beat.** |

**Reach vs reaction.** "Reach" means price trades to the zone's near edge within H bars: a *destination* question. "Reaction" means what price does after the first touch: a *reversal/continuation* question. Spec §4.8 requires these to be modelled separately, and the evidence differs between them, so every entry below states which one it is about.

---

## 1. Scope and role in APEX

### 1.1 Modules fed

Module numbers follow the APEX ∞ 26-module list, which `SPEC_RECONCILIATION.md` adopts as canonical. Sibling documents' short names are given in brackets.

| APEX module | What this document supplies |
|---|---|
| **M07 Imbalance Engine** (IMB) | Primary owner. FVG, iFVG, void merge, BPR, HTF FVG, opening-gap objects; OB, breaker, mitigation/rejection blocks; the common zone lifecycle (formation → armed → touched → CE → filled / inverted / ejected / expired); size, age, freshness and reaction fields. |
| **M15 Feature Registry** | The **price-region object**, which de-duplicates overlapping zones and pools so that one region is one candidate with a list of member names (§3.2). Registry entries for every zone feature, with its knowable-at bar. |
| **M04-M06 Liquidity Database / Clustering / Lifecycle** (LIQ.MAP, LIQ.LIFE) | Zones as candidates next to pools. `03_liquidity_theory.md` F11, F12 and F23 consume the zone definitions given here. |
| **M17 DOL Ranking** (DOL.RANK) | Zone candidates with zero intrinsic weight; the breaker prior of 0.90; the region rule (one region = one reach estimate); the opposing-FVG list for the path cost (03 F23). |
| **M03 Market Structure** (STRUCT) | Displacement and the dealing range are defined in `04_market_structure.md`. This document uses them for zone qualification, and supplies OTE and the ICT use of premium/discount. |
| **M12 Session Engine** (SESS) | Exact session and killzone windows (overlap membership; lower-TF exact bounds), the London-DST correction, the midnight and session opens as display anchors, opening-gap detection. |
| **M09 Volatility Engine / M20 Forecast / M21 Calibration** | The time-of-day volatility surface that replaces every ICT time rule (owned by `09_volatility.md`; the evidence is gathered here). |
| **M19 Setup Engine** (SETUP) | Zones behind price as entry *locations*; retracement depth; the measured first-touch reaction per zone family (shown with its sample size, never as a probability). |
| **M21 Calibration Engine / ledger** (CAL, LEDGER) | Ledger family split (FVG / OB / BRK / GAP) and feature bits (DISP, OPP, IFVG-hold, P/D zone, KZ, AMD phase), so each ICT claim is measured on the user's own chart. |
| **M24 Alert / M25 Visual / M26 Debug** | iFVG and zone alerts (deduplicated, once per bar per side); OFF-by-default zone drawing with "show last N per side"; zone diagnostics. |

### 1.2 What DOL Engine v2 does today (preserve, rework, drop)

| Part | Lines | What v2 does | Verdict |
|---|---|---|---|
| FVG detection | [v2:L907-908] | `low > high[2]` and size ≥ `fvgMin`·ATR (0.15) | **Preserve.** This is the standard three-candle rule used by every open-source implementation reviewed [study:smc_impl §1.8]. |
| FVG quality gate | [v2:L910-912, 1868-1872, 1878-1882] | 0.40·body/(1.2·ATR) + 0.20·body ratio + 0.20·size + 0.20·BOS-within-3, halved on a wrong-colour middle candle; pool entry only if q ≥ 0.45 | **Rework to a clutter control only.** The FVGs the gate *rejects* beat the baseline by +7.0 pp (z 3.3) on CME 1H; those it accepts sit at −1.8 pp. Quality is never positive in any dataset [study:ict_pd §0.2]. |
| Array density from quality and HTF | [v2:L687] | `dens = min(1, 0.5·qual + 0.3·coil + 0.2·induce + 0.20·[src==2])` | **Drop the quality and HTF terms.** No dataset shows either improving reach [study:ict_pd §3 row 2]. |
| Origin lockout | [v2:L689-690] | ×0.25 until 3 bars have passed and price is 1 ATR away, **only for `src == 0`** | **Rework: apply to every zone**, HTF FVGs included. A 4H/D gap formed at price can otherwise be chosen and "hit" on the next tick [study:ict_pd §0.8]. |
| Partial-fill cropping and CE delivery | [v2:L1565-1577] | A non-active zone is delivered at CE by default; a partial touch crops the zone | **Preserve.** Same as the union of open-source conventions [study:smc_impl G15]. |
| iFVG tracker | [v2:L1598-1644] | Every FVG ≥ 0.15 ATR is watched for 500 bars; inversion on a close through the far edge; cleanup after > 2 body closes inside or a close back through; at most 8 kept | **Rework.** It forms 130-158 iFVGs per 1,000 bars on 5m/1H, so "New iFVG" fires every 4-8 bars. A displacement-gated source with a 150-bar watch window cuts this to 29-37 [study:smc_impl E14]. Keep it display/alert-only: the retest hold is about 50%. |
| Order block | [v2:L1663-1748] | On a body-close BOS: the first down-close candle at, or up to 5 bars before, the leg low; validated by a close above its high; quality 0.4·legFVG + 0.3·tookL + 0.3·leg size ≥ 0.40; skipped if its mean threshold was revisited | **Preserve the definition** (an ICT variant), as an optional candidate with zero weight. `tookL` is not a consistent quality signal (−4.9 to +4.8 pp across datasets) [study:ict_pd §2.2]. |
| Breaker | [v2:L1646-1661, 1691, 1706, 1734, 1747] | Only OBs whose own origin swept a 20-bar extreme can flip | **Rework (wrong).** ICT's sweep is made by the leg *leaving* the block; every BOS-OB already satisfies it. Add the wick-raid path, a target weight of 0.90 and an own ledger family (ICTPD-1/2) [study:ict_pd §1.10, §4]. The `useBRK` tooltip text [v2:L121-122] is also wrong. |
| HTF FVG | [v2:L785-796, 939-942, 1854-1865] | HTF gap via `[1]` + `lookahead_on`; anchored at the middle candle's HTF bar; +0.20 density bonus; slower decay | **Preserve the request; drop the bonus; add the lockout.** HTF FVGs used on the 1H chart: +1.6 pp (CME, n.s.) and −2.8 pp (BTC, z −2.3) [study:ict_pd §2.2]. |
| Killzones | [v2:L223-226, 587-602, 970-976] | Bar-open `time()` membership; `f_kzAff` affinity multipliers (×1.05-1.20); off-killzone hysteresis ×2 | **Rework.** Affinities are unsupported (session take rates are within ±3 pp of a clock-matched null) [study:ict_time G5]. On 2H/4H charts the label is arbitrary [study:ict_time G20]. Replace with the volatility clock (TIME-2/3/5). |
| Session ranges and opens | [v2:L106-109, 798-803, 835-863, 945-966] | Bar-open session membership | **Rework (wrong on 1H).** The NY AM range on a 1H futures chart is really 10:00-12:00, so at least one NY H/L is the wrong level on 76% of days [study:ict_time §1.2]. Use overlap membership plus exact 30-minute bounds (TIME-1). |
| Macros, Silver Bullet, AMD | none | Not implemented | **Keep absent from scoring** (tested null). |

### 1.3 Objectively calculable vs subjective

| Objectively calculable (exact rule, K@ a known bar) | Calculable only as a proxy | Subjective (no unique rule) |
|---|---|---|
| FVG, iFVG, void merge, BPR, CE, mean threshold, opening gaps, HTF FVG; OB (once a variant is chosen); breaker (once a variant is chosen); displacement (with thresholds); retracement depth; premium/discount (once the dealing range is fixed); OTE band; killzone and session membership; macro and Silver Bullet windows; midnight open; IPDA N-day extremes | "Institutional order block" (the candle is computable, the institutional intent is not); inducement (several incompatible definitions); mitigation block (conventions differ); rejection block (no wick threshold); AMD phases (needs a choice of Asia window, breach size and outcome); "imbalance" (a price gap on bars, not an observed order imbalance) | "Meaningful" dealing range; "obvious" liquidity; PD-array *ranking*; daily and weekly "profiles"; quarterly-theory AMDX vs XAMD phase choice (close to unfalsifiable); propulsion/vacuum/suspension blocks; the Unicorn as a strength claim |

### 1.4 The R3a mechanics test

**Purpose.** To supply the zone-mechanics numbers spec §5 asks for (size in ATR, age, freshness, expiry) and to measure how often the different names describe the same price region. It does **not** test forecasting.

**Data** (loaded with the E2 loader `apex/validation/python/experiments/E2_signals/e2data.py`, unchanged; roll bars marked by its guard are skipped):

| ID | Data | Period | Bars |
|---|---|---|---|
| NQ_1h | NQ 1-minute back-adjusted continuous, resampled | 2022-12-26 → 2025-12-11 | 17,488 |
| ES_1h | CME ES 1h | 2025-03-21 → 2026-04-15 | 6,270 |
| BTC_1h | BTCUSD spot | 2016-01-01 → 2025-01-07 | 79,057 |
| NQ_5m | NQ 1-minute resampled, last 60,000 bars | 2025-02-06 → 2025-12-11 | 60,000 |

**Definitions.** They are v2's: pivots with p = 5 under the Pine tie rule (newest equal wins) [study:smc_impl §1.15]; FVG ≥ 0.15·A_t; displacement as in v2 [v2:L896-904]; OB = v2's BOS-OB candidate **before** its quality gate and mitigation skip; breaker = a BOS-OB later closed through (the gate-free convention); BPR = a new FVG overlapping a live, unfilled opposite FVG; void run = an FVG on the bar after a same-direction FVG; pools = unswept pivots, removed on a strict trade-through. Every zone born more than 500 bars before the end of the data is followed until full fill (FVG), breaker flip (OB) or age 500, so there is no right-censoring. Zones born in the last 500 bars are counted in the FVG and OB densities but not followed. As a result, the BPR and breaker densities (which need a followed zone) are slightly understated: by at most the last-500-bar share of each sample (8% on ES_1h, 3% on NQ_1h, under 1% on BTC_1h and NQ_5m).

**T2 (overlap)** samples every 5th bar after warm-up and takes the live objects within 10 ATR of the close: FVGs not yet at CE, OBs not yet at CE or broken, breakers, and pool bands P ± 0.10·A. Intervals within 0.10·A of each other are merged into regions.

---

## 2. Classification table

Grades refer to the concept's predictive claim (reach or reaction) unless stated.

| Concept | Class | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Fair value gap (3-candle) | D (definition); C (as a magnet) | moderate (null on reach); moderate (small/short on reaction) | yes | Reached like a random level at the same distance; reaction ≈ +5 pp at minutes, gone by 1 h. |
| FVG quality / displacement filter | C | moderate (contradicts: quality never positive) | yes | A clutter control only; very large middle candles are reached *less* (BTC −5.5 pp, z −3.8). |
| Consequent encroachment (CE) | D | moderate (null) | yes | A geometric midpoint. P(CE \| touch) is 88-92% within 30 bars, and CE reach sits at the distance baseline (−0.2 to −2.1 pp). That is a depth ladder, not a level effect. |
| Mean threshold (OB 50%) | D | none | yes | Attribute of an OB. No audited statistics. |
| Repricing / imbalance mitigation (fill state) | D (terminology for E mechanics) | strong as description; none as prediction | yes | "Gaps get filled" is recurrence: 92-95% of FVGs are fully filled within 500 bars [R3a-T3]; random levels at 2-5 ATR are touched within 300 bars 68-87% of the time [study:skeptic C25]. |
| Inverse FVG (iFVG) | C | moderate (null) | yes | First retest holds 49.1-50.2% (n ≈ 25,000). |
| Liquidity void (FVG run) | D | moderate (null: runs behave like single FVGs) | yes | 15-22% of FVGs sit in runs [R3a-T1]. Merge them for clean candidates. |
| Balanced price range (BPR) | D | none | yes | 8.4-14.6 per 1,000 bars [R3a-T1]. A sub-region of two FVGs, never a separate candidate. |
| HTF FVG | D; C (as a stronger magnet) | moderate (null) | yes | −2.8 pp (BTC, z −2.3) / +1.6 pp (CME, n.s.) on the 1H chart. |
| Opening gaps (NDOG / NWOG) | D; A (large index gaps) | weak-moderate, mixed (R10: was moderate) | yes | Gaps ≥ 0.5 ATR on index/CL futures fill +7.4 pp beyond a clock-matched baseline (z 2.2, n 188; one subset among several splits). NDX cash gaps ≥ 0.5 daily ATR +7.9 pp (z 4.5). Small gaps are distance. BTC weekend gaps continue. |
| Volume imbalance, implied FVG, vacuum block | D | none | yes | No statistics; redundant with FVG and gaps. |
| First presented FVG (after 09:30) | C | weak (contradicts) | yes | Gap direction wins 41.2% of 244 races. |
| Order block (last opposing candle) | D; C (institutional intent) | moderate (null on reach); moderate (small/short on reaction) | yes (candle) / no (intent) | 73.7% vs 73.7% random; edge ratio +3.3% at 5 min, negative after costs on 3 of 4 markets (NQ ≈ +$0.82 per trade). |
| Breaker block | D | moderate (contradicts as a target) | yes (variant) | Reached 5-9 pp *less* than random on 1H. 77-85% of followed BOS-OB candidates end as breakers within 500 bars [R3a-T1, T3]. |
| Mitigation block | D | none | proxy | Conventions disagree (failure-swing OB vs first same-direction candle). |
| Rejection block | D | none | proxy | Wick zone at a swing; no wick threshold. |
| Propulsion block | D | none | proxy | Entry-only; no statistics. |
| Displacement | D; A (large moves partly revert) | none-weak (direction) | yes | A qualifier, not a vote (owned by 04). |
| Retracement depth | E (geometry) | strong (as race geometry) | yes | Depth r = 1 − pos is the driftless race to the protected extreme. |
| Premium / discount (as a zone filter) | D; C | moderate (contradicts) | yes (given a range) | Reversal-side sweeps continue more; IPDA20 premium shows momentum. |
| OTE (62-79%, 70.5%) | C | moderate (null: no Fibonacci clustering) | yes | Continuation falls smoothly with depth; no bump at the band. |
| Inducement (IDM) | D (retail SMC, not ICT) | weak (unstable lifts) | proxy | v2's inducement density lift: −0.23 (t −2.9, 5m), +0.11 (t +0.9, 1H). |
| PD-array matrix ordering, Unicorn | D | none | yes (ordering) / no (strength) | The order is spatial, not a strength ranking. |
| Volatility clock / time-of-day surface | A; E | strong (exists); moderate (PoT gain measured) | yes | The real content of ICT time. |
| US cash-open drive (index futures) | A (new, one sample) | moderate (study grade; one 60-day post-hoc sample, replication pending) | yes | +10 to +15 pp beyond the clock, 09:20-10:00 ET; absent in CL/GC. |
| Killzones (as reach modifiers) | D; C | moderate (null) | yes | Session take rates within ±3 pp of a clock-matched null. |
| Session windows (exact bounds) | E (definition) | strong (the bar-open bug is measured) | yes | 76% of days wrong on 1H with bar-open membership. |
| Algorithmic macros | C | moderate (null) | yes | +0.58 ± 0.48 pp; no volatility bump in the windows. |
| Silver Bullet | C | moderate (negative) | yes | +0.19 ± 0.61 pp window residual; 0/10 variants profitable after costs. |
| Power of 3 / AMD / Judas swing | C | moderate (null beyond trend) | proxy | Trend explains it; 57% of targets delivered before the 09:40 entry. |
| Index Asia two-sided raid | A (small) | weak-moderate | yes | +3.5 to +6.2 pp on ES/NQ/YM/RTY only. A learnable cell, not a rule. |
| IPDA 20/40/60-day ranges | D; C (as magnets) | moderate (null as magnets) | yes | 20/60-day extremes reached within ±0.8 pp of random. The volatility-barrier evidence concerns 52-week extremes, not 20-60-day ranges. |
| Midnight open | D; C (as a magnet) | moderate (null) | yes | +0.27 ± 1.14 pp over neighbouring opens. |
| Quarterly theory, CBDR/Asian/Flout SD, daily/weekly profiles | C | none (unfalsifiable) / strong-null (weekday = arcsine) | no / yes | Profiles are classifiable only after the fact. |

---
## 3. Features

The entries come in five groups:
- **A** the common zone object and the region de-duplication object;
- **B** imbalances;
- **C** blocks;
- **D** location and entry concepts;
- **E** ICT time.

For every zone the *Mathematical implementation* field gives, in this order: formation, boundaries, confirmation (knowable-at), invalidation, mitigation, age, size, freshness, reaction measurement and expiry.

### A. Common objects

### Zone object and common lifecycle
- **Classification:** E (definitional bookkeeping). Grade: strong as a description (measured below); none as a prediction.
- **Definition:** A zone is a price interval [b, u] with a polarity d, a family (FVG, iFVG, OB, BRK, GAP, HTF-FVG), a born bar i_b (the bar whose prices define it), a confirmation bar t_c (when it becomes knowable), a native timeframe, an impulse id (§3.2), and a state that moves through one shared lifecycle. Families differ only in formation and invalidation; everything else is common, so APEX has one code path and one ledger format.
- **Market mechanism:** A zone marks price that was crossed quickly and one-sidedly: a gap between the wicks of candles 1 and 3, or the start of a fast leg. ICT reads it as "inefficiency the algorithm must rebalance". SMC reads it as "unfilled institutional orders". Neither is observable on OHLCV. The neutral reading is that little two-sided trade happened there. When price returns, the other side is whoever provides liquidity at that price at that time: responsive traders and market makers, not necessarily the participants who created the gap. **Whether a zone matters is an empirical question that the reach and reaction tests below answer per family.**
- **Mathematical implementation:**
  - **Formation and confirmation:** per family (later entries). The zone is created at t_c with K@t_c. Its drawing may be anchored at i_b, because the anchor bar is history, but nothing uses it before t_c.
  - **Arming (origin lockout):** the zone becomes *eligible as a target* only when t − t_c ≥ n_lock **and** the maximum excursion away from its near edge since t_c is ≥ a_lock·A. Defaults n_lock = 3 and a_lock = 1.0 (v2's `originBars`/`awayATR` [v2:L135-136]). APEX applies it to **every** zone family (FVG, iFVG, OB, BRK, HTF-FVG), HTF included, and makes it a hard gate rather than v2's ×0.25. *R10 exception:* the **GAP** family is exempt. Its target is the pre-break close, which is at least the size gate away at birth, ICTPD-6 exempts it (`kind <= 7`), and its +7.4 pp evidence was measured from the reopen bar with no lockout. A zone that is fully filled or invalidated before it arms never becomes a target. Justification [R3a-T3]: the median FVG is touched **2 bars** after confirmation, and 73-78% within 10 bars. Without the lockout, "FVG reached" is nearly a tautology. Unarmed zones still count as path barriers (03 F23).
  - **State tracking starts at t_c + 1, before arming.** CE, mitigation, invalidation and partial-fill cropping below are tracked from the bar after confirmation (as R3a-T3 and v2 do). Arming only gates *target eligibility* and the reach event. A zone partly entered during the lockout is cropped to its unfilled part, and its reach event is the first touch of the cropped near edge after arming (R10 clarification).
  - **Touched (reach event):** the first bar after arming with L_t ≤ u (d = +1, zone below price) or H_t ≥ b (d = −1). Zones use **touch (≥)**; pools use strict trade-through (03 §1.4).
  - **First approach (APEX ∞ §6.1; R10 addition, a bookkeeping choice, untested):** the first bar after arming whose near-edge distance falls below a_lock·A. It is logged as a descriptor with zero weight.
  - **CE reached:** L_t ≤ CE (d = +1) or H_t ≥ CE (d = −1).
  - **Mitigated (filled):** the far edge is traded: L_t ≤ b (d = +1) or H_t ≥ u (d = −1). Terminal as a *target*.
  - **Invalidated:** a **body close** beyond the far edge: C_t < b (d = +1) or C_t > u (d = −1). It spawns the child object (FVG → iFVG; OB → breaker) under that family's gate. If both happen on one bar, invalidation wins (it implies mitigation).
  - **Partial fill:** fill fraction φ_t = clip((u − min L over (t_c, t])/(u − b), 0, 1) for d = +1 (mirror for d = −1). u − b > 0 is guaranteed by the width gates (FVG ≥ 0.15·A; an OB candle has H > L). A non-active zone is cropped to its unfilled part (u′ = min(u, min L)), as v2 does [v2:L1565-1577]. Delivery depth for non-active zones is Touch, CE (default) or Full (v2 `delivIn`).
  - **Age:** a = t − t_c chart bars; a_nat = a / r, where r = native TF seconds / chart TF seconds (r = 1 for chart zones).
  - **Size:** σ = (u − b)/A_{t_c} in ATR (also stored in A^f units and in ticks, (u − b)/τ). Measured [R3a-T1]: FVG median 0.41-0.43 ATR (q90 0.98-1.28); OB median 1.01-1.07 ATR (q90 1.74-2.26).
  - **Freshness:** untouched flag; touch count; f = 0.5^(a_nat/h) with h = 150 native bars (v2 `halfLife` [v2:L138]). **Descriptor only, zero weight**: in E3, age and freshness slightly *hurt* out-of-sample reach skill on 1H [E3 H6]. Freshness may matter for *reaction*: Nordman's vendor study reports that fresher OBs react more [study:skeptic C8]. That is a hypothesis for the RX protocol, not a weight.
  - **Reaction measurement (the RX protocol, used for every family):**
    - **RX1, direction race.** At the first touch bar t_f, set barriers at C_{t_f} ± k·A\*_{t_f}, with k = 1 and horizon H = 30 bars. Y = 1 if the barrier in direction d is hit first. A bar that hits both is undecided and excluded, with its count reported. Excess is measured against (i) the same chart's unconditional race rate in the same time-of-day block (drift and clock control), and (ii) **placebo zones** matched on family size bin, polarity, distance at arming, age at touch and time-of-day block, placed at bars without a real zone. This is the design of the open-source placebo scripts and of Nordman's study [study:competitors §1.3].
    - **RX2, depth ladder.** P(CE | touch), P(full | touch) and P(invalidated | touch) within H.
    - **RX3, edge ratio.** E[MFE_h]/E[MAE_h] for h ∈ {1, 3, 12} bars after the touch, in direction d, real vs placebo.
    - **RX4, net of costs.** RX1 and RX3 converted to R multiples with 1 tick of slippage plus commission per side.
    - Everything is reported with n and a calendar-block bootstrap CI. It is displayed as "held k of n (expected m)", **never** as a probability unless M21's gate passes.
  - **Expiry:** the first of mitigated (terminal), invalidated (the child object takes over), **ejected** (near-edge distance > E_max·A^f with E_max = 15, v2's `ejectD` = `maxATR` 10 × 1.5 [v2:L131, 1521]) or **expired** (a_nat > T_max with T_max = 500 native bars, v2's `trackAge` [v2:L199]). Justification [R3a-T3]: untouched FVGs are a median 5.7-9.6 ATR away at age 100, 11.8-15.0 ATR at age 300 and 20.9-28.6 ATR at age 500 (OBs similar). These are ATR14 units at the current bar. Ejection uses A^f ≥ A, so it is stricter than 15 ATR14. The untouched tail is small: 2-5% of FVGs (n 17-464 per dataset at age 300; ES_1h has only n 17 at age 300 and 16 at age 500). *R10 correction:* the original text said distance ejection "removes most stale zones by about age 300". With a median near or below 15 ATR14 at age 300, ejection removes roughly half of the untouched tail by age 300-500. The 500-bar age cap is a real exit, not only a backstop. **No zone stays active indefinitely**, as spec §5 requires.
- **Required data:** OHLC, ATR(14), ATR(200), the chart TF and the native TF of each zone.
- **Pine v6 availability:** A UDT `Zone` with these fields; one `array<Zone>` per family with hard caps (v2: FVG tracker 60, OB tracker 30 [v2:L1888-1889, 1749]). O(N) updates per confirmed bar inside `barstate.isconfirmed`. Boxes default to the last 50 and can be raised to 500 per script with `max_boxes_count` [docs: writing_scripts/limitations.md:135]. Anchors farther back than the bar-index window use `xloc.bar_time`. Feasible.
- **Proxy limitations:** The intrabar path is unknown. On a bar that touches the near edge and closes beyond the far edge, the order of events is not observable. The RX protocol drops ambiguous bars from RX1 and reports them. Continuous-futures roll gaps and session breaks create artificial zones (see the FVG entry).
- **Useful when:** as one consistent vocabulary; to generate candidates; as an inventory of entry locations; for diagnostics and the ledger.
- **Fails when:** the lockout is missing (tautological "hits"); zones are never expired (stale clutter); HTF zones are read without the `[1]` + `lookahead_on` idiom (repaint).
- **Validation experiment:** ICT-E11 (expiry and age). The RX protocol is shared by ICT-E2, E4, E5 and E6.
- **Existing evidence:** [R3a-T3], zones followed to fill or age 500:

  | Dataset | FVG n | FVG touched by age 10 / 30 / 100 / 300 / 500 | FVG full fill by 30 / 100 / 500 | OB n | OB touched by age 10 / 30 / 100 / 500 | OB median age at first touch |
  |---|---|---|---|---|---|---|
  | NQ_1h | 2,345 | 73 / 85 / 92 / 96 / 97% | 74 / 84 / 94% | 794 | 48 / 65 / 80 / 92% | 9 bars |
  | ES_1h | 857 | 78 / 90 / 95 / 98 / 98% | 78 / 89 / 95% | 283 | 48 / 68 / 83 / 93% | 10 bars |
  | BTC_1h | 8,842 | 77 / 86 / 92 / 95 / 96% | 73 / 84 / 92% | 3,606 | 43 / 62 / 77 / 88% | 11 bars |
  | NQ_5m | 8,475 | 76 / 86 / 92 / 96 / 97% | 74 / 85 / 94% | 2,838 | 42 / 62 / 78 / 91% | 12 bars |

  These are recurrence facts about a random-walk-like price. A random level at 2 / 3 / 5 ATR is touched within 300 bars 87 / 81 / 68% of the time on CME 1h and 5m [study:skeptic C25]. They are not evidence that zones attract price.
- **APEX recommendation:** **INCLUDE-CORE** (M07). One lifecycle for all families; the lockout for every family; expiry by fill, invalidation, distance or age. Redundancy: the states mirror 03 F18 (the pool lifecycle). Use the same state codes where they mean the same thing.
- **Sources:** [v2:L131-138, 199, 689-690, 1521, 1565-1577]; [R3a-T1, T3]; study: ict_pd §0.8, §2.2; skeptic C25; competitors §1.3; E3 H6; [docs: limitations.md:135].

### Price-region de-duplication (one region, one candidate)
- **Classification:** E (a counting rule) built on A (redundancy is measured). Grade: moderate (overlap measured; confluence lift measured as unsupported).
- **Definition:** A **price region** is a maximal set of same-side candidates (zones, pools, anchors) whose bands overlap or nearly touch. Spec §5: "Do not count multiple overlapping names for the same price region as independent confluence." A region is **one** destination with one reach estimate. Its member names become reason codes, not votes.
- **Market mechanism:** Different methodologies name the same price differently. The leg low that a BOS leaves behind is at once a swing low (sell-side liquidity), the bottom of the order block and often the edge of an FVG inside the leg. Whatever orders rest there rest there once. Adding the names multiplies labels, not liquidity.
- **Mathematical implementation:**
  1. **Lineage first (same impulse).** Each zone carries an impulse id: the displacement leg that created it. The FVGs inside the leg that confirms an OB share the OB's id (v2 already detects this `legFvg` [v2:L1683-1688]). A breaker *replaces* its OB (same id). An iFVG *replaces* its FVG (same id). A void run is one zone. A BPR is the intersection of two live FVGs and is stored as a tag on the region, never as a candidate.
  2. **Bands.** Zones: [b, u]. Pools and anchors: [P − ε, P + ε], with ε = max(0.10·A, 2τ).
  3. **Side split.** Candidates above the close (s = +1) and below (s = −1) are handled separately. A zone that contains the close is "in-zone": not a target, but a SETUP location.
  4. **Greedy merge.** Sort same-side candidates by near-edge distance from the close. Start a region with the nearest. Add the next candidate j if its band starts within ε_m = 0.10·A of the region's far side **and** the merged width stays ≤ W_max = max(1.5·A, the widest single member). Otherwise start a new region. The width cap stops a ladder of small zones chaining into one huge region.
  5. **Region fields.** Near edge e_R (the union's edge facing price), far edge, members, distinct families F_R, distinct impulse ids I_R, and the display name: the member with the highest *naming* precedence (PW > PD > session > EQ/swing pool > HTF FVG > FVG > OB > BRK > GAP). The precedence is for naming only and carries no strength claim.
  6. **Scoring.** One geometric reach estimate to e_R (S(δ) or the PoT model). Family-specific modifiers (for example the breaker prior 0.90) come from the member that **owns the near edge**, because reach is measured to that edge. No modifier is applied twice, and no member count is added.
  7. **Confluence count** k = |I_R| (distinct impulses), or |F_R| when lineage is unknown. **Zero weight by default.** It is logged as a ledger bit (CONF_k) for ICT-E7.
  8. **Self-confluence.** An anchor derived from the same data as a member (the PDH anchor and the PDH pool) is the same member (calib_ml CAL-5 [study:calib_ml §B]).
  9. **Path counts** (03 F23) count distinct opposing *regions* that contain an untouched FVG, so a void run counts once. The study counted raw FVGs; LIQ-E12 must test both counts.
  10. **Knowable-at:** regions are recomputed on each confirmed bar from members that are already knowable. A region inherits no earlier knowable-at than its newest member.
- **Required data:** The candidate lists from M04-M07 and ATR.
- **Pine v6 availability:** At most about 60 candidates per side. Sort with `array.sort_indices` on near-edge distances, then a single linear merge pass on confirmed bars. Region fields go into a small UDT array. Feasible and cheap.
- **Proxy limitations:** "Same region" is a tolerance choice (ε_m, W_max). Lineage across timeframes (an HTF FVG and the chart FVGs inside it) is approximate: the HTF gap usually contains several chart gaps, and the merge treats them as one region by overlap.
- **Useful when:** always, whenever more than one family is enabled. It also keeps the chart clean: one label per region.
- **Fails when:** the width cap is too large (distinct levels get merged) or too small (one structure split in two). ICT-E7 checks the sensitivity.
- **Validation experiment:** ICT-E7 (does the confluence count add reach information beyond distance? Expected: no). It also includes a mechanical check that de-duplication halves the candidate count without losing Brier skill.
- **Existing evidence:**
  - [R3a-T2], live objects within 10 ATR, sampled every 5 bars:

    | Dataset | Samples | Raw objects (mean) | Merged regions (mean) | Raw / merged | Objects sharing a region with another family | FVG ∩ pool band | FVG ∩ OB | OB ∩ FVG | OB ∩ pool band | Breaker ∩ any |
    |---|---|---|---|---|---|---|---|---|---|---|
    | NQ_1h | 3,291 | 15.3 | 7.6 | 2.01 | 63.8% | 17% | 30% | 43% | 64% | 85% |
    | ES_1h | 1,047 | 13.8 | 7.0 | 1.97 | 64.5% | 15% | 34% | 39% | 71% | 82% |
    | BTC_1h | 15,605 | 17.2 | 8.3 | 2.07 | 64.1% | 21% | 36% | 40% | 68% | 85% |
    | NQ_5m | 11,793 | 16.3 | 8.0 | 2.04 | 63.9% | 18% | 30% | 39% | 69% | 83% |

  - *R10 re-run with this document's own merge rule* (steps 3-4 above: side split, in-zone objects excluded, greedy outward merge with ε_m 0.10·A and W_max = max(1.5·A, widest member); `scratchpad/r10_05_tools/r10_t2_greedy.py`, a copy of the R3a script with only this block added): raw/regions **1.56** (ES_1h), **1.58** (NQ_1h), **1.65** (BTC_1h), **1.65** (NQ_5m). Objects sharing a region with another family: 51.6 / 51.3 / 52.8 / 53.0%. In-zone objects: 0.30-0.38 per sampled bar. The table above (ratio 1.97-2.07) chains overlaps with no width cap and across the close, so it is an upper bound for the proposed rule. Note too that the pool band (P ± 0.10·A) plus the 0.10·A overlap tolerance means "OB ∩ pool band" counts an OB edge within about 0.20·A of a pivot price.
  - At creation, 12.9-16.0% of OBs overlap a live, untouched same-direction FVG. **0.0%** of FVGs overlap an unswept pool at creation, in all four datasets. That is geometry: the middle candle trades through every price inside the gap, so any unswept pool there is consumed. FVG-pool overlaps (15-21% of live FVGs) appear later, as new pivots form at FVG edges [R3a-T2].
  - Overlap adds no reach. E3 H4a out of sample: FVGs overlapping a pool (≤ 0.25 ATR) +0.11 pp [−4.75, +4.51] (1H, n 3,236) vs isolated FVGs +1.36 pp [−0.59, +3.19] (n 16,283) [E3].
  - v2's confluence pillar lift: −0.249 (t −2.7, 5m), −0.178 (t −1.7, 1H), −0.043 (t −0.7) pooled over 14 datasets; Holm p 0.11 / 0.98. **Unsupported** [study:calib_ml §B(b)].
- **APEX recommendation:** **INCLUDE-CORE** (M15 Feature Registry, consumed by M17 and M25). It is the mechanism by which spec §5's no-double-counting rule is enforced. Redundancy: it replaces v2's confluence pillar (`conf`, [v2:L674-680]) and the self-confluence path.
- **Sources:** [R3a-T2]; E3 H4a; study: calib_ml §B(b), CAL-5; ict_pd §1.6 (consecutive gaps), §1.9 (BPR); smc_impl §1.10 (breaker conventions); [v2:L674-680, 1683-1688].

### B. Imbalances

### Fair value gap (FVG; BISI / SIBI)
- **Classification:** D (definition); C as a magnet. Grade: moderate, null on reach; moderate, small and short-lived on reaction.
- **Definition:** A three-candle pattern where the wicks of candles 1 and 3 do not overlap. Bullish (BISI, buy-side imbalance / sell-side inefficiency): L_t > H_{t−2}. Bearish (SIBI): H_t < L_{t−2}. This matches ICT's usage and every open-source implementation reviewed [study:ict_pd §1.6; smc_impl §1.8].
- **Market mechanism:** Claimed: one-sided order flow left prices "unoffered", and the algorithm returns to offer them. Observable fact: the middle candle moved far relative to its neighbours. The neutral mechanism for a return is ordinary recurrence (a diffusing price revisits nearby levels) plus a small short-lived reaction near recently traversed prices. That reaction is roughly 5 pp above random in reaction terms at minutes [study:skeptic C6].
- **Mathematical implementation:**
  - **Formation:** bullish at t if L_t > H_{t−2} and L_t − H_{t−2} ≥ g·A_t, with g = 0.15 (v2 `fvgMin`, the value the study replications used). Bearish mirrors this.
  - **Boundaries:** bullish [b, u] = [H_{t−2}, L_t]; bearish [b, u] = [H_t, L_{t−2}]. CE = (b + u)/2. Born bar i_b = t − 1 (the middle candle).
  - **Confirmation:** K@t, the close of candle 3 [v2:L907-908]. Never earlier: on the open bar, L_t can still fall.
  - **Attributes:** displacement g_mid = |C_{t−1} − O_{t−1}|/A\*_{t−1} and the 04 displacement flag DB_{t−1}; the LuxAlgo/PyIndicators "middle closes beyond candle 1" flag (C_{t−1} > H_{t−2} for bullish); colour agreement of the middle candle; BOS within 3 bars. **All are attributes, none is a weight** (see the displacement entry).
  - **Session-break guard:** if the pattern spans a time gap (time_{t−1} − time_{t−2} > 1.5Δ or time_t − time_{t−1} > 1.5Δ: a session break, weekend, RTH-only overnight gap or data hole), **no FVG is created**. The break itself is handled by the opening-gap rule (family GAP), which applies its own size gate, so a small break gap creates nothing. On continuous futures, a bar flagged as a roll voids the pattern. The roll flag is |ln(O_t/C_{t−1})| > 8 robust σ of ln(C/O) (the E2 loader's CL rule). *R10 knowability note:* the loader computes σ (1.4826 × the median absolute ln(C/O)) over the whole file, which is fine offline but is a full-sample statistic. In Pine it must be a trailing estimate (e.g. the median over the last 500 confirmed bars) so the flag is knowable at bar t: `ta.median(math.abs(math.log(close / open)), 500)[1]` [docs: reference/ta.md:989].
  - **Invalidation:** a body close beyond the far edge (C < b for bullish). It spawns an iFVG under that entry's gate.
  - **Mitigation:** touch → CE → full, with partial-fill cropping (common lifecycle).
  - **Age, size, freshness:** common lifecycle. Size [R3a-T1]: median 0.41-0.43 ATR; q75 0.65-0.76; q90 0.98-1.28.
  - **Reaction:** RX protocol.
  - **Expiry:** common rule (filled, invalidated, ejected beyond 15 A^f, or 500 bars).
  - **Density** [R3a-T1]: 112.7 (BTC 1h), 137.8 (NQ 1h), 148.4 (ES 1h) and 142.8 (NQ 5m) per 1,000 bars. That is far too many to draw. Display "last N per side" only.
- **Required data:** OHLC; ATR; bar timestamps for the session-break guard.
- **Pine v6 availability:** Arithmetic on `high[2]`, `low` and so on at global scope (v2 [v2:L907-912]). Cheap. Feasible.
- **Proxy limitations:** The "imbalance" is a price gap between bar wicks, **not** observed order imbalance (no bid/ask or aggressor data). The pattern depends on the bar-construction feed and timezone: two feeds of the same FX pair produce different FVGs (Babayans: two feeds gave different signals but the same returns [study:smc_impl E2, A only]). Bar boundaries shift FVGs across timeframes and session templates.
- **Useful when:** as a candidate destination with zero intrinsic weight (it keeps the user's reference look "Target: BEFVG"); as an entry location behind price; as the input to the opposing-FVG path cost (03 F23, the one supported ICT path feature).
- **Fails when:** given a quality or "displacement" bonus; treated as a magnet; created across session breaks or rolls; drawn in bulk.
- **Validation experiment:** ICT-E1 (reach vs a distance-matched baseline with a time-of-day-matched surface, more data than E3); ICT-E2 (RX reaction vs placebo).
- **Existing evidence:**
  - Reach minus baseline [study:ict_pd §2.2]: +0.4 pp (z 0.3, n 1,756) CME 1H; −0.6 (n 4,950) CME 5m; −1.6 (z −1.8, n 3,337) BTC 1H; −2.9 (z −1.5, n 935) SPX/NDX daily.
  - E3 H4a [E3]: OOS +1.15 pp [−0.79, +3.12] (1H, n 19,519), −1.62 pp [−3.26, −0.11] (5m, n 19,462); isolated FVGs +1.36 (1H) and −1.69 (5m). IS was −1.94 and −0.89. A logistic on swing-pool plus FVG rows gives is_FVG −0.084 (p 0.23, 1H) and +0.000 (p 1.00, 5m). **Not supported.**
  - Vendor and open-source controlled studies: Nordman, 73.0% vs 72.9% for random levels (38,114 vs 380,599; ES/NQ/6E/6A 5m/15m, Oct 2023-Sep 2026); Trader Markus, S&P daily bullish 69% vs 69% within 20 days, bearish 81% vs 72%; MarketTrace, BTC 1H 75.6% vs 72.4%; an open-source placebo-control script found no advantage in 14 measurements [study:skeptic C5 (Nordman and Trader Markus re-fetched by B); competitors §0]. I could not open nordman-algorithms.com from this session (host not allowed).
  - Reaction: about 5 pp above random, "no tradeable edge"; the PF 2.4 version was look-ahead and fell to PF ≈ 1.0 on 1-minute data (Barot, SSRN 7148099, about 40,000 FVGs). Nordman's edge ratio: +3.7% at 5 min, +2.5% at 15 min, −0.2% at 1 h, all markets negative after costs [study:skeptic C6, re-fetched by B]. First-touch race 50.0-52.3% [study:ict_pd §2.2].
- **APEX recommendation:** **INCLUDE-CORE** as a candidate object (M07 → M15 regions → M17), with **zero intrinsic weight**, the lockout, and region de-duplication. Drawing is **OFF by default** (spec §17); the active-target label may still name the FVG. Redundancy: overlaps pools (15-21% of live FVGs), OBs (30-36%), its own iFVG and BPR (region rule); the displacement attribute overlaps 04's displacement event and 10's momentum (count once).
- **Sources:** study: ict_pd §0.1-0.2, §1.6, §2.2; smc_impl §1.8, E2; skeptic C5, C6; competitors §0, §1.3; E3 H4a; [R3a-T1, T3]; [v2:L907-912, 1866-1889].

### Displacement (as a zone qualifier)
- **Classification:** D; A (large intraday moves partly revert). Grade: none-weak for direction; moderate (contradicts) as an FVG target-quality signal.
- **Definition:** A large-bodied, decisive candle or two-candle leg. The definition is owned by `04_market_structure.md` (Structural displacement): DB_t ⇔ |C_t − O_t| ≥ k_d·A_{t−1}, body/range ≥ 0.6, and close location ≥ 0.75, with k_d = 1.2 (v2 `dispMult`); or v2's two-bar leg [v2:L896-904]. Here it is used only as an attribute of FVGs and OBs.
- **Market mechanism:** The usual reading is that aggressive orders absorbed resting liquidity faster than it was replaced. On OHLCV that cannot be observed (no aggressor or depth data); what is observed is a large body relative to recent ranges. In the literature large intraday moves *partly revert* (Zawadowski et al.; Heston et al. [study-verified via 04]). Large negative pushes are followed by stronger positive responses than equally large positive pushes (SPY NBBO, about 1,500 days) [verified: Vlasiuk & Smirnov, arXiv 2511.06177, abstract].
- **Mathematical implementation:** Stored on the zone as g_mid = |C − O|/A\* of the FVG's middle candle (or of the OB's displacement leg), as the boolean DB, and as the tercile of g_mid within the chart's trailing 500 FVGs. K@ the zone's confirmation bar. Uses: (i) the iFVG source gate (iFVG entry); (ii) a ledger bit DISP_HI (top tercile); (iii) display filtering. A very-large-middle-candle multiplier of 0.95 (ICTPD-1 `dispPri`) is a **candidate prior for Phase 6 only** (ICT-E3), not a default.
- **Required data:** OHLC; ATR.
- **Pine v6 availability:** v2 globals `dispUp`/`dispDn` [v2:L903-904]. *R10 correction:* the original text named `ta.percentrank` for the terciles, but that ranks a series over the last N **bars**, not over the last 500 FVG events. Use a 500-element ring-buffer `array<float>` of g_mid, appended at each FVG confirmation, with `array.percentile_nearest_rank()` or `array.percentrank()` [docs: reference/array.md:1107, 1129; reference/ta.md:1155]. Feasible.
- **Proxy limitations:** A large body is not aggressor volume. The same body means different things in a busy and in a quiet hour (the clock), so terciles should be computed on clock-deflated bodies when the volatility clock is available.
- **Useful when:** as a filter that cuts iFVG noise 4-5× [study:smc_impl E14]; as a descriptor in tooltips.
- **Fails when:** used as target quality, or as a directional vote.
- **Validation experiment:** ICT-E3.
- **Existing evidence:**
  - FVG reach minus baseline by middle-candle body tercile, low / high [study:ict_pd §2.2]: CME 1H +5.4 (z 2.8) / −3.1; CME 5m −1.1 / −0.5; BTC 1H +0.7 / **−5.5 (z −3.8)**; daily −3.0 / −2.9. v2 quality score: rejected FVGs (q < 0.45) +7.0 pp (z 3.3) vs accepted −1.8 pp on CME 1H. Quality is never positive in any dataset.
  - Displacement in its own direction, ±1 ATR race: 0.500 (5m), 0.484 (15m), 0.548 ± 0.015 (1H; null 0.509), 0.516 (BTC; null 0.516) [study:quant_regime via 04].
  - FVG + displacement with the HTF swing 54.0% (n 965) vs against it 47.1% (n 946), selected after looking [study:ict_struct B6 via 04].
  - Share of FVGs with a displacement middle candle: 35-42% [R3a-T1]. That uses v2's rule [v2:L897-904], which has **no** close-location condition. 04's DB adds CL ≥ 0.75, so the share under 04's definition will be lower (not measured).
- **APEX recommendation:** **INCLUDE-CORE** as an attribute (computed once in M03, read by M07). **EXCLUDE** as a target-quality weight or a vote. The 0.95 prior is **RESEARCH-ONLY** (ICT-E3). Redundancy: the same bar is 04's displacement event, part of 10's momentum change and possibly 09's volatility shock. Never count it in more than one place.
- **Sources:** 04 (Structural displacement); study: ict_pd §0.2, §2.2; smc_impl E14; quant_regime §2.8 and ict_struct B6 (via 04); [verified] arXiv 2511.06177; [v2:L896-904, 910-912]; [R3a-T1].

### Consequent encroachment (CE) and mean threshold (MT)
- **Classification:** D. Grade: moderate (null) for CE; none for MT.
- **Definition:** CE is the 50% line of an FVG (ICT also uses it for wicks, opening gaps and voids). MT is the 50% line of an order block: of its range, or of its body (conventions differ) [study:ict_pd §1.5, §1.7].
- **Market mechanism:** Claimed: price "respects" CE, entering the gap only to its midpoint before continuing. Mechanically, the midpoint is just a deeper level. The depth ladder below is what a diffusing price produces.
- **Mathematical implementation:** CE = (b + u)/2 and MT = (b + u)/2 (range) or (min(O,C) + max(O,C))/2 (body variant), both fixed at formation (K@t_c). After partial-fill cropping CE moves only if the delivery mode is Full (v2 [v2:L1574-1575]); otherwise the *original* CE is kept for display and ledger. Uses: (i) the delivery depth of non-active zones; (ii) a "Touch x% · CE y% · Full z%" readout computed from the **distance model** at the CE and far-edge distances (ICTPD-3), because zones behave like random levels; (iii) the RX2 ladder. A body close beyond MT is an *attribute* ("MT lost"), not an invalidation.
- **Required data:** Zone boundaries.
- **Pine v6 availability:** Arithmetic. Feasible.
- **Proxy limitations:** At bar resolution, CE and the near edge are often reached on the same bar: 58-59% of FVG first touches also reach CE on that bar, and 38-40% reach the far edge [R3a-T4] (OB: 37-43% and 18-22%). The ordering inside the bar is unknown, so "CE held" cannot be verified from OHLC.
- **Useful when:** for partial-target planning (touch, CE, full) in the tooltip; as the delivery depth.
- **Fails when:** treated as a separate target or as a reaction level with edge.
- **Validation experiment:** ICT-E2 (RX2 and a CE-specific reaction vs placebo midpoints).
- **Existing evidence:** Within H = 30 bars of becoming a target, P(CE | touch) is 91.2 / 92.1 / 88.4 / 92.2% and P(full | touch) 83.1 / 85.3 / 78.7 / 81.6% (CME 1H / CME 5m / BTC 1H / daily). CE reach minus baseline −0.2 to −2.1 pp; full fill −0.4 to −2.5 pp [study:ict_pd §1.7, §2.2]. Opening gaps: no CE excess at any size [study:ict_pd §2.3].
- **APEX recommendation:** **INCLUDE-CORE** as a zone attribute and readout (M07, M25 tooltip). **EXCLUDE** as an independent level or score input. Redundancy: CE is the same region as its zone (region rule).
- **Sources:** study: ict_pd §1.5, §1.7, §2.2, §2.3, ICTPD-3; [R3a-T4]; [v2:L1565-1577].

### Repricing and imbalance mitigation (fill state)
- **Classification:** D terminology for E mechanics. Grade: strong as a description; none as a prediction.
- **Definition:** ICT/SMC say an imbalance is "repriced", "rebalanced" or "mitigated" when price returns into it. Here these words map onto the common lifecycle states: **repricing** = first touch (price trades back into the zone); **partial mitigation** = 0 < φ < 1; **CE mitigation** = φ ≥ 0.5; **full mitigation** = φ = 1 (filled); **disrespect** = a body close beyond the far edge (invalidated). "Respected" = touched, then the zone-direction barrier of RX1 is hit first.
- **Market mechanism:** Recurrence: a near level is revisited by a diffusing price whether or not it is a gap.
- **Mathematical implementation:** The fill fraction φ_t of the common lifecycle, the state codes, and the RX1 outcome for "respected". K@ each bar's close.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible (v2 `fill` field [v2:L1567-1568]).
- **Proxy limitations:** "Respected" needs the race outcome, so it is knowable only when a barrier is hit, after the touch. Never backdate it to the touch bar.
- **Useful when:** for consistent labels, lifecycle alerts and ledger statistics.
- **Fails when:** "FVGs always get filled" is offered as evidence: 92-95% are filled within 500 bars [R3a-T3], which is what recurrence predicts.
- **Validation experiment:** Covered by ICT-E1 and E2. No separate test is needed.
- **Existing evidence:** Disrespect (touch bar closes beyond the far edge), then race in the gap direction: 50.5-51.2% [study:ict_pd §2.2]. Respected/disrespected events carry no directional information.
- **APEX recommendation:** **INCLUDE-CORE** as lifecycle states (M07); **EXCLUDE** respect/disrespect as inputs to direction (M18). Redundancy: they are the same state machine as 03 F18 for pools.
- **Sources:** study: ict_pd §1.7, §2.2, §3 row 6; [R3a-T3]; [v2:L1565-1577].

### Inverse fair value gap (iFVG)
- **Classification:** C (as flipped support/resistance). Grade: moderate (null).
- **Definition:** An FVG whose far edge is closed through. The span then has opposite polarity until it is reclaimed [study:ict_pd §1.8]. Some tools invert on a close beyond CE; APEX uses the full-gap close (LuxAlgo and v2).
- **Market mechanism:** Claimed: the failed gap becomes a role-reversal level. Measured: retests hold at coin-flip rates.
- **Mathematical implementation:**
  - **Source gate:** a parent FVG is watched only if its middle candle passes the displacement test and closes beyond candle 1 (DB_{t−1} and C_{t−1} > H_{t−2} for a bullish parent), and if its width is ≥ 0.25·A^f (SMC-6) [study:smc_impl SMC-6]. The input "All gaps" restores v2 behaviour.
  - **Formation:** parent bullish [b, u] and C_t < b at a bar t ≤ t_c(parent) + W_watch, with W_watch = 150 bars.
  - **Boundaries:** the parent's [b, u] with d flipped. Same-bar inversions on one side merge into one zone (union; oldest born bar) [study:smc_impl SMC-6].
  - **Confirmation:** K@t (the close through).
  - **Invalidation:** a close back through the other side (C_t > u for a new bearish iFVG), or more than m = 2 body closes inside (v2 `ifvgMaxIn` [v2:L196]).
  - **Mitigation:** the retest. The first bar after formation with H_t ≥ b (bearish iFVG) is the first retest. RX1 is measured from there.
  - **Age, size, freshness:** common lifecycle.
  - **Expiry:** invalidation, 500 bars, or a display cap of the last N = 2 per side (SMC-6). A store cap of 8 (v2 `ifvgMax`) prevents unbounded growth.
- **Required data:** OHLC; the FVG tracker.
- **Pine v6 availability:** v2 [v2:L1598-1644] plus the SMC-6 changes. Uses the global `dispUp[1]`, which is valid inside `if` blocks. Feasible.
- **Proxy limitations:** As for the FVG. The close-through is unambiguous on bars.
- **Useful when:** as a display and alert object for users who trade it; the reference product markets "iFVG continuation".
- **Fails when:** used as a directional vote or a reversal signal; its alert fires every few bars (the v2 default).
- **Validation experiment:** ICT-E6 (first-retest hold vs placebo, per chart, as a ledger readout).
- **Existing evidence:** First retest holds 49.1% (CME 1H, n 3,857), 49.5% (5m, n 11,768), 50.2% (BTC, n 7,399), 49.7% (daily, n 2,220) [study:ict_pd §2.2]. Trader Markus, S&P daily: broken bullish gaps held as resistance 38% vs 38% random; bearish 47% vs 47% [study:skeptic C7, re-fetched by B]. Formation rate: v2 130-158 per 1,000 bars (5m/1H), 268 (6E 1m) → 29-37 (60) with the SMC-6 filters [study:smc_impl E14].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M07 display, M24 alert; off by default), displacement-gated, zero weight. Its "hold k/n vs expected" goes in the debug view (ICTPD-8). Note the user-preference tension: DOL v2's reference look shows dark-green iFVG boxes, while spec §17 says FVG drawings are off by default. Recommendation: off in APEX defaults, on in a "DOL v2 look" preset (an open issue for the architect, §8). Redundancy: replaces its parent FVG (same impulse id).
- **Sources:** study: ict_pd §1.8, §2.2, ICTPD-8; smc_impl §1.9, E14, SMC-6; skeptic C7; [v2:L196-199, 1598-1644].

### Liquidity void (merged FVG run)
- **Classification:** D. Grade: moderate (null: runs behave like single gaps).
- **Definition:** A one-directional run that leaves "porous" price action. Operationally: consecutive same-direction FVGs on adjacent bars [study:ict_pd §1.9].
- **Market mechanism:** As for the FVG, over a longer stretch.
- **Mathematical implementation:**
  - **Formation:** a bullish FVG confirmed at t when a bullish FVG of the same impulse was confirmed at t − 1 and is still unfilled. Merge: u ← max(u, L_t), b ← min(b, H_{t−2}); CE recomputed; g_mid ← max (ICTPD-10). Bearish mirrors this. *R10 note:* the original "b unchanged" fails when H_{t−2} < H_{t−3}. The union can also include a strip that both middle candles traded (when H_{t−2} > L_{t−1}), as in `smartmoneyconcepts`' `join_consecutive` (highest top to lowest bottom).
  - **Boundaries:** the union. **Confirmation:** K@ the bar of the last merged gap.
  - **Invalidation, mitigation, age, size, freshness, reaction, expiry:** common lifecycle, on the merged zone. The iFVG tracker stays per gap.
- **Required data:** OHLC.
- **Pine v6 availability:** `var int lastBuBar` / `lastBeBar` plus an id lookup. Feasible.
- **Proxy limitations:** A void on a bar chart may hide trading inside the bars. Merging makes the CE deeper, so CE delivery takes longer (intended).
- **Useful when:** for cleanliness. It removes duplicate candidates and target flicker between adjacent gaps.
- **Fails when:** runs are counted as several confirmations (spec APEX ∞ §6.1: "Avoid counting multiple adjacent FVGs as several independent confirmations").
- **Validation experiment:** No separate test. ICT-E1 reports merged and unmerged versions.
- **Existing evidence:** 15-22% of FVGs follow a same-direction FVG on the previous bar [R3a-T1] (study: 15-34% across datasets [study:ict_pd §1.6]). Consecutive vs not, reach minus baseline: −0.1 / +0.5 (CME 1H), +0.6 / −0.9 (5m), −3.6 / −1.2 (BTC), −3.7 / −2.6 (daily) [study:ict_pd §2.2]. No edge either way.
- **APEX recommendation:** **INCLUDE-CORE** as a merge rule inside M07 (it is part of de-duplication). Redundancy: it is the same impulse as its member gaps.
- **Sources:** study: ict_pd §1.6, §1.9, §2.2, ICTPD-10; [R3a-T1].

### Balanced price range (BPR)
- **Classification:** D. Grade: none (no audited statistics).
- **Definition:** The overlap of a bullish FVG and a later bearish FVG, or the reverse [study:ict_pd §1.9].
- **Market mechanism:** Claimed: price traded through the area efficiently in both directions, so it is "balanced". None demonstrated.
- **Mathematical implementation:** At the confirmation bar t of an FVG F2 with polarity −d, if a live, unfilled FVG F1 with polarity d satisfies b1 < u2 and u1 > b2, then BPR = [max(b1, b2), min(u1, u2)]. K@t. It is stored as a **tag on the price region** containing F1 and F2, never as a separate candidate. Invalidation, mitigation and expiry: when either parent leaves the live set. Size in ATR is recorded for display.
- **Required data:** The FVG lists.
- **Pine v6 availability:** O(N) scan at FVG creation. Feasible.
- **Proxy limitations:** As for the FVG.
- **Useful when:** as a label for ICT users in the debug view.
- **Fails when:** counted as additional confluence: it is two FVGs already in the region.
- **Validation experiment:** ICT-E7 covers it (region families include the BPR tag).
- **Existing evidence:** Density 8.4-14.6 per 1,000 bars [R3a-T1]. No outcome statistics anywhere [study:ict_pd §2.9; skeptic C9].
- **APEX recommendation:** **RESEARCH-ONLY** (a region tag and a ledger bit; no drawing by default). Redundancy: fully contained in its parent FVGs.
- **Sources:** study: ict_pd §1.9, §2.9; skeptic C9; [R3a-T1].

### Higher-timeframe FVG
- **Classification:** D; C as a stronger magnet. Grade: moderate (null).
- **Definition:** An FVG formed on a timeframe tf_H above the chart, drawn on the chart.
- **Market mechanism:** ICT says HTF gaps are "the draw" and LTF arrays refine entries [study:ict_pd §1.11]. Measured: HTF gaps are reached at the baseline rate.
- **Mathematical implementation:**
  - **Formation:** the FVG rule evaluated inside `request.security(sym, tf_H, f_htfFvg(...)[1], lookahead_on)`, returning [dir, top, bot, q, time of the middle candle] of the gap completed on the last **closed** HTF bar (v2 [v2:L785-796, 939-942]).
  - **Boundaries:** as returned. The anchor is the chart bar at the middle candle's open time.
  - **Confirmation:** K@ the first chart bar of the HTF period after the HTF bar closes (when the returned time changes).
  - **Invalidation, mitigation, freshness:** common lifecycle. The lockout applies (fixing v2's `src == 0`-only lockout).
  - **Age:** in native HTF bars (a_nat = a / r).
  - **Size:** stored in both HTF ATR and chart ATR. The HTF ATR must be added to the request tuple (v2's `f_htfFvg` returns dir, top, bot, q and time only [v2:L785-796]); it is the same call, so no extra request.
  - **Expiry:** common rule (ejection dominates).
  - **No +0.20 density bonus.**
- **Required data:** HTF OHLC via one `request.security` call.
- **Pine v6 availability:** One request (v2 already uses it). Feasible. Not valid when the chart TF ≥ tf_H (v2 `htfFvgOK` [v2:L941]).
- **Proxy limitations:** HTF bar boundaries depend on the session template. Daily FVGs differ between 23-hour ETH and RTH sessions, and between exchanges' daily close times.
- **Useful when:** for Swing-mode candidates and HTF context in the debug view.
- **Fails when:** given a magnet bonus; not locked out (picked while price sits in it).
- **Validation experiment:** ICT-E1 (HTF stratum).
- **Existing evidence:** 4H FVGs on the 1H chart: −2.8 pp (BTC, z −2.3) and +1.6 pp (CME, z 1.0, n.s.) [study:ict_pd §2.2].
- **APEX recommendation:** **INCLUDE-CORE** as a candidate source (preserved from v2's feature list; M07 + M13), with zero weight and the lockout. Drawing off by default. Redundancy: usually contains several chart FVGs (the region rule merges them).
- **Sources:** study: ict_pd §0.8, §1.11, §2.2, §3 rows 3 and 19; [v2:L785-796, 939-942, 1854-1865]; [docs: concepts/repainting.md:189].

### Opening gaps (NDOG, NWOG; vacuum block)
- **Classification:** D (ICT names); A for large index-futures gaps. Grade: weak-moderate, mixed and asset-dependent. *R10 downgrade from moderate:* the futures result is one z 2.2 subset among several splits. ict_time rates gaps "none" as magnets and "at most weak" for the index ORG.
- **Definition:** **NDOG:** futures 17:00 ET close → 18:00 reopen. **NWOG:** Friday 17:00 → Sunday 18:00. **ORG:** previous RTH close → 09:30 open (index futures; not visible as a time break on 23-hour ETH charts). A **vacuum block** is ICT's name for a true price gap from a volatility event or session break [study:ict_pd §1.9; ict_time §1.19].
- **Market mechanism:** The overnight or weekend auction reprices on news without continuous trading. In intraday SPY tick data, large negative pushes are followed by stronger positive responses than equally large positive pushes, at lags beyond about 5,000 ticks [verified: arXiv 2511.06177, abstract]. That is consistent with gap-down fills but was not measured on session gaps. Small gaps are filled by ordinary noise.
- **Mathematical implementation:** Follows study proposal ICTPD-6.
  - **Formation:** a session break on bar t: `time − time[1] > 1.5·Δ` (in ms), on intraday charts. Gap size G = |O_t − C_{t−1}| ≥ max(γ·(PDH − PDL), 2τ), with γ = 0.10 (≈ 0.5 × 1H ATR on index futures, which makes the gate timeframe-independent). Gap-through: L_t > C_{t−1} (up gap) or H_t < C_{t−1} (down gap).
  - **Boundaries:** box [min(O_t, C_{t−1}), max(...)] for display; the **target** is a thin band at the pre-break close C_{t−1} ± 0.05·A (the full fill, not CE).
  - **Confirmation:** K@t. NWOG if `timeframe.change("W")`, evaluated at global scope on every bar.
  - **Invalidation:** none beyond expiry (a gap is filled or not).
  - **Mitigation:** fill = trade through C_{t−1}.
  - **Age and expiry:** keep the last 3 NDOGs and 5 NWOGs; eject beyond 15 A^f.
  - **Size and freshness:** G in ATR and in prior-day-range units; untouched flag, as in the common lifecycle. **No origin lockout** (see the zone-object entry: the GAP family is exempt).
  - **Reaction:** RX protocol at the fill.
  - Gaps inside FVG patterns become family GAP (FVG entry guard).
- **Required data:** Timestamps; prior-day range.
- **Pine v6 availability:** `time`, `time[1]`, `timeframe.change("W")`, v2's PDH/PDL trackers. No new requests. Feasible.
- **Proxy limitations:** FX rollover and data holes create spurious breaks (the size gate filters them). Crypto has no breaks. The BTC "CME gap" is moot for new data: CME moved its crypto futures to 24/7 trading on 29 May 2026, so no new weekend gaps form [study:classic_levels §1.10, exchange press release re-found by B]. ORG is invisible on ETH futures charts. *R10 check of the gate:* on ES_1h and NQ_1h, 0.10 × the prior-day range is a median 0.53 / 0.54 × ATR14(1h) (IQR 0.41-0.69), so the claimed ≈ 0.5 ATR equivalence holds. 17% (ES) and 11% (NQ) of session breaks pass it (`scratchpad/r10_05_tools/r10_gapgate.py`).
- **Useful when:** for index and CL futures with large gaps.
- **Fails when:** applied to small gaps (pure distance); applied to crypto weekend gaps (they continue); CE is used as the target.
- **Validation experiment:** ICT-E12 (resolves the conflicting evidence below).
- **Existing evidence:** CME 17:00→18:00, ES/NQ/RTY/YM/CL, H = 24 1H bars: all NDOGs fill 96.2% vs 95.5% clock baseline (n 959); gaps ≥ 0.5 ATR **+7.4 pp (z 2.2, n 188)**; CE edge ≈ 0 at every size [study:ict_pd §2.3]. NDX cash gaps ≥ 0.5 daily ATR +7.9 pp (z 4.5, n 700), mostly gap-downs [study:classic_levels T3 via ict_pd]. **Conflicting or weaker:** BTC "CME gap" weekends fill 86.7% vs 89.4% for a mirrored level within 4 weeks (n 415), and gaps > 1 ADR fill 43.5% vs 78.3% (continuation) [study:session_stats §2.9, via ict_pd §2.3]. EURUSD weekend gaps +0.2 pp (n 641). Index-futures RTH gaps (ORG) +6.9 pp vs mirror (n 204, not significant) [study:ict_time §1.19]. CME RTH gaps vs a distance-matched level +4.5 ± 4.8 pp (n 218, inconclusive) [study:classic_levels T3]. Plastun et al. (2020, US indices 1928-2018) find gap-day continuation [study:classic_levels P13b, abstract read by B]. *R10 correction:* the original text cited "S&P 500 cash daily gaps, 1-day fill 63.7% vs 90.5% mirror (−26.8 pp, n 3,026)" as a barrier result. Its source report states that "the S&P 500 cash daily gap test is invalid: the cash index's 'open' prints before most components trade, which inflates continuation" [study:session_stats §2.9]. It is withdrawn. The same artefact may affect the NDX cash result above (classic_levels T3 uses cash-index opens); its direction there is unverified. What remains is consistent: a small fill excess for large index-futures gaps, continuation for large BTC weekend gaps, and FX at the mirror rate.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M07 + M12; off by default; asset gate: futures and equities, not crypto), size-gated, full-fill target, own ledger family GAP. Redundancy: one object with 03's settlement / RTH-gap proposals (CL-4, PA-2). Never implement twice.
- **Sources:** study: ict_pd §1.9, §2.3, ICTPD-6; ict_time §1.19; classic_levels T3 (via ict_pd); [verified] arXiv 2511.06177.

### Minor imbalance variants: volume imbalance, implied FVG, first presented FVG
- **Classification:** D (volume imbalance, implied FVG); C (first presented FVG). Grade: none / none / weak (contradicts).
- **Definition:**
  - **Volume imbalance:** consecutive candle bodies do not overlap while their wicks do. If the wicks do not overlap either, it is an opening gap.
  - **Implied FVG:** UWM = (H + max(O,C))/2 and LWM = (min(O,C) + L)/2. Bullish if LWM_t > UWM_{t−2} and L_t ≤ H_{t−2}; zone [UWM_{t−2}, LWM_t].
  - **First presented FVG:** the first FVG completed after 09:30 NY, which ICT ranks highest [study:ict_pd §1.6, §1.9, §2.7].
- **Market mechanism:** Same claims as the FVG, at a finer grain (bodies instead of wicks) or with a time-of-day priority.
- **Mathematical implementation:** All are computable at the bar shown (K@ that bar's close). Volume imbalance: min(O_t, C_t) > max(O_{t−1}, C_{t−1}) and L_t ≤ H_{t−1} (bullish). First presented FVG: the first FVG with t_c inside [09:30, 12:00) NY on a trading day, using overlap membership on charts ≤ 1H. They would share the common lifecycle.
- **Required data:** OHLC; NY time.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** "Volume" imbalance uses no volume. It is a body gap, highly dependent on the feed's open/close conventions (FX opens are usually the previous close, so it rarely appears).
- **Useful when:** not demonstrated.
- **Fails when:** first presented FVG: the gap direction wins only 41.2% of 244 races at the first touch (later FVGs 51.2%); reach −2.9 pp (n 139, n.s.) on CME 5m [study:ict_pd §2.7].
- **Validation experiment:** None proposed (no plausible mechanism beyond the FVG; the first presented FVG was already tested with a contrary sign).
- **Existing evidence:** As above; no audited statistics for volume imbalance or implied FVG [study:ict_pd §2.9].
- **APEX recommendation:** **EXCLUDE** (all three). Redundancy: volume imbalance and implied FVG overlap the FVG and opening-gap regions; first presented FVG is a time filter on FVG that the data contradicts.
- **Sources:** study: ict_pd §1.6, §1.9, §2.7, §2.9.

### C. Blocks

### Order block (OB) and mean threshold
- **Classification:** D (candle definition); C (institutional intent). Grade: moderate (null on reach); moderate (small and short on reaction, negative after costs).
- **Definition:** ICT's original: "the lowest candle or price bar with a down close that has the most range between open to close", near support. The common retail form, and v2's: the last down-close candle before the displacement that breaks structure (bearish mirrors this) [study:ict_pd §1.5]. Open-source variants: LuxAlgo SMC takes the **lowest-low** bar between the broken pivot and the break, excluding bars with range ≥ 2·ATR(200); `smartmoneyconcepts` takes the lowest-low candle regardless of colour, latest on ties [study:smc_impl §1.4].
- **Market mechanism:** Claimed: institutions accumulated there, and unfilled orders remain. On OHLCV that intent is unobservable. Measured: OBs are revisited like random levels. After a touch, the average-MFE/average-MAE edge ratio is 3-5% higher than at random levels at 1-5 minutes, and is negative after costs on 3 of 4 markets [study:skeptic C8]. Spec APEX ∞ §6.2: "Do not label any random candle before a breakout as an institutional order block". APEX labels the object "OB (last opposing candle before a BOS)", never "institutional".
- **Mathematical implementation:** The v2 variant, preserved.
  - **Formation:** a bullish BOS at bar t: a body close C_t above the reference swing high SH. The reference rule comes from 04 (Break rules). v2 uses the last 5-bar chart pivot `obSwingH` [v2:L1542-1547]. Let span = min(L_ob, t − bar(SH)), with L_ob = 20 (v2 `obLook`). Let j\* = argmin over k ∈ [1, span] of L_{t−k} (the leg low; j\* = 0 if no earlier bar is lower than L_t). The block bar is k_b = the first k ∈ [j\*, j\* + 5] with C_{t−k} < O_{t−k}. Valid if C_t > H_{t−k_b} [v2:L1666-1680].
  - **Boundaries:** [b, u] = [L_{t−k_b}, H_{t−k_b}] (full range, default); body variant [min(O,C), max(O,C)]. MT = (b + u)/2.
  - **Confirmation:** K@t (the BOS close), although the block bar is t − k_b. Never draw the OB as known at its own bar.
  - **Pre-confirmation mitigation:** skip if any L_{t−k} ≤ MT for k ∈ [1, j\* − 2] (v2 [v2:L1693-1700]).
  - **Attributes:** legFVG (an FVG inside the leg; it supplies the impulse id), tookL (the leg low took a 20-bar low), leg size (C_t − L_leg)/A, block height in ATR, displacement of the leg. v2's quality 0.4·legFVG + 0.3·tookL + 0.3·min(1, leg/3A) ≥ 0.40 becomes a **clutter control only**.
  - **Invalidation:** C_t < b (a body close through the far edge). It becomes a breaker candidate (polarity flips).
  - **Mitigation:** touch → MT → full (common lifecycle; "MT lost" is a body close beyond MT, an attribute).
  - **Age, size, freshness:** common lifecycle. Size [R3a-T1]: median 1.01-1.07 ATR; q90 1.74-2.26.
  - **Reaction:** RX protocol.
  - **Expiry:** common rule.
  - **Density** [R3a-T1, BOS-OB candidates before the quality gate]: 46.0-48.4 per 1,000 bars.
  - **Volume expansion and repeated tests (APEX ∞ §6.2; R10 addition):** no audited statistic exists in the study for either. Where volume is available, a volume-expansion variant (leg volume ≥ k × its trailing median) belongs in ICT-E4's variant family, and is skipped when volume is absent. Repeated tests of OBs are untested. For pools, E3 H5 found that touch counts add no out-of-sample skill.
- **Required data:** OHLC; confirmed pivots (04); volume only for the optional variant above.
- **Pine v6 availability:** History references inside the BOS `if` block [v2:L1666-1748]. *R10 arithmetic fix:* the original said "loops ≤ L_ob + 5 ≤ 65", but L_ob + 5 = 25. v2 runs four short loops (leg-low scan ≤ 20, block search ≤ 6, leg-FVG scan ≤ 23, mitigation scan ≤ 18), about 65-70 iterations per BOS in total. Feasible.
- **Proxy limitations:** The block is a price range, not an order record. The choice of variant (last opposing candle vs leg extreme; body vs range) changes the zone by about 1 ATR. No variant is privileged by evidence.
- **Useful when:** as an optional candidate and entry location for SMC users.
- **Fails when:** labelled institutional; given a quality bonus; drawn in bulk; counted next to the swing pool at its own low (64-71% of live OBs overlap a pool band [R3a-T2]).
- **Validation experiment:** ICT-E4 (reach and RX reaction by definition variant, vs placebo).
- **Existing evidence:** Reach minus baseline for v2's OB (q ≥ 0.40, unmitigated): −1.4 (BTC 1H), −1.8 (CME 1H), +1.2 (CME 5m), +2.4 (daily) pp; first-retest hold 43.7-51.7% [study:ict_pd §2.2]. OB with own-origin sweep (tookL): −4.9 (z −2.0) / −3.8 / +4.8 (z 2.5) / +4.1: inconsistent. Nordman: revisited 73.7% vs 73.7% random (10,986 touches); edge ratio +4.8% at 1 min, +3.3% at 5 min; after costs at 5 min −$24 (ES), −$17 (6E), −$15 (6A) per trade, NQ ≈ +$0.82 [study:skeptic C8, re-fetched by B]. Tall OBs are not systematically born nearer to price [study:smc_impl E16]. E3 did not test OB targets [E3 Part E].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M07; off by default), zero weight, lockout, region rule. MT is kept as an attribute. Redundancy: it shares a region with the leg-low swing pool most of the time and with its own leg FVG 39-43% of the time [R3a-T2]; it shares the impulse id of its leg FVG.
- **Sources:** study: ict_pd §1.5, §2.2; smc_impl §1.4, E16; skeptic C8; [R3a-T1, T2]; [v2:L1542-1547, 1663-1748]; E3 Part E.

### Breaker block
- **Classification:** D. Grade: moderate (contradicts as a target: reached *less* than random on 1H).
- **Definition:** ICT, bearish: "a bearish range or Down Close Candle in the most recent Swing Low prior to an Old High being violated". Sequence: old high H1, then swing low L1 whose down-close candle is the block, then a rally that violates H1 (by wick or close), then a close below the block. Bullish mirrors this. **The qualifying sweep is made by the leg leaving the block** [study:ict_pd §1.10].
- **Market mechanism:** Claimed: trapped longs from the failed block exit on the retest, so the block flips to resistance. Measured: the first retest holds about 50%, and breakers are revisited less than random levels.
- **Mathematical implementation:** Follows study proposal ICTPD-2.
  - **Formation, path 1 (BOS):** every BOS-OB (OB entry) that is later invalidated (C < b for a bullish OB) becomes a bearish breaker at that bar. v2's `tookL` gate is removed.
  - **Formation, path 2 (stop run):** the leg away from the last swing low raids the old high by wick only (H_t > SH with no body close above it). Then the first down-close candle at, or up to 5 bars before, the lowest low of that leg is the candidate block. It flips on a later close below it. Deduplicate by born bar and polarity (a block pushed by both paths is one object).
  - **Boundaries:** the block's [b, u], polarity flipped; CE line.
  - **Confirmation:** K@ the close-through bar.
  - **Invalidation:** a close back beyond the opposite side (C_t > u for a bearish breaker). This removes it (the `smartmoneyconcepts` reset; LuxAlgo "mitigated by a close through the far side").
  - **Mitigation:** touch → CE → full.
  - **Age, size, freshness:** common lifecycle; inherits the OB's size.
  - **Reaction:** RX protocol.
  - **Expiry:** common rule. The lockout applies (the breaker forms at price).
  - **Target prior:** w_BRK = 0.90 (`brkPrior`), with its own ledger family so per-chart outcomes refine it (ICTPD-1).
- **Required data:** OHLC; the OB tracker; old highs/lows (03 pools).
- **Pine v6 availability:** v2's `obTrk` loop [v2:L1646-1661] plus the stop-run path (O(65) loops) and a dedupe helper. Feasible.
- **Proxy limitations:** "Old high violated" depends on the pool registry. Three open-source conventions disagree (every broken OB / the MSS zigzag template / v2's own-sweep gate) [study:smc_impl §1.10]. Labels must state the rule used.
- **Useful when:** as a correctly defined label for ICT users; as an entry location; to keep breakers *out* of the target slot unless they are clearly the best candidate.
- **Fails when:** given a normal target weight; defined by v2's gate (only 11-24% of template breakers).
- **Validation experiment:** ICT-E5.
- **Existing evidence:** Once price has left them, breakers are reached −7.5 pp (z −4.4, BTC 1H, all BOS-OB breakers), −4.9 (z −1.8, CME 1H), +0.5 (CME 5m), −8.1 (daily) vs baseline; zigzag-template breakers −6.3 (z −2.8) / −8.3 (z −2.5) / −0.8 / −4.5; first-retest hold 46.1-55.9% [study:ict_pd §2.2]. v2's definition reproduces 11 / 24 / 19 / 21% of template breakers; removing the gate reproduces 57 / 64 / 65 / 77%; wick-only stop-run breakers are 20-39% of template breakers [study:ict_pd §2.2]. **Breakers are the common fate of OBs:** under the gate-free convention, 77-85% of the followed BOS-OB candidates are closed through within 500 bars (breakers / followed OBs: NQ_1h 663/794, ES_1h 241/283, BTC_1h 2,774/3,606, NQ_5m 2,357/2,838; breaker density 35.1-39.3 per 1,000 bars) [R3a-T1, T3].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M07; off by default) with the corrected definition, the 0.90 prior and an own ledger family (M21). The prior must ship with the definition, because the corrected rule yields 3-4× more breakers. Redundancy: a breaker replaces its OB (same id); 82-85% overlap another object [R3a-T2]. The ICT "Unicorn" (breaker + overlapping FVG) is just a region with two families.
- **Sources:** study: ict_pd §0.3, §1.10, §2.2, ICTPD-1/2; smc_impl §1.10; [R3a-T1, T2]; [v2:L121-122, 1646-1661, 1691, 1706, 1734, 1747].

### Mitigation block
- **Classification:** D. Grade: none.
- **Definition:** ICT: the same role flip as a breaker but **without** a sweep: a failure swing (a lower high in an uptrend), then a close below the last up-close candle of the swing low. PyIndicators uses the same name for the *first same-direction* candle of an impulse, a different object [study:smc_impl §1.10].
- **Market mechanism:** Claimed: participants who bought the failed swing "mitigate" losses on the retest. Untested.
- **Mathematical implementation:** Bearish: confirmed pivot high PH_k < PH_{k−1} (failure swing, 04 swing sequence); the candidate is the last up-close candle at, or up to 5 bars before, the swing low between them; formation = the first close below its bottom (K@ that bar); zone = full range; polarity −1. Invalidation, mitigation, age, size, freshness, reaction and expiry follow the common lifecycle. The label must read "MB (failure-swing ICT)".
- **Required data:** OHLC; confirmed pivots.
- **Pine v6 availability:** Feasible (same loops as the OB).
- **Proxy limitations:** Two incompatible conventions; "failure swing" depends on the pivot scale.
- **Useful when:** as a label only.
- **Fails when:** treated as evidence.
- **Validation experiment:** None proposed until a user requests it. It can be added as a ledger family at no risk.
- **Existing evidence:** No audited statistics [study:ict_pd §2.9; skeptic C9].
- **APEX recommendation:** **RESEARCH-ONLY** (a debug label and a ledger family; never a target by default). Redundancy: occupies the same regions as OBs and swing pools.
- **Sources:** study: ict_pd §1.10, ICTPD-2 item 5; smc_impl §1.10; skeptic C9.

### Rejection block and propulsion block
- **Classification:** D. Grade: none.
- **Definition:** **Rejection block:** at a swing high with conspicuous wicks, the zone from the body top max(O,C) to the high (bearish); mirror at lows. It is used to trim take-profits to the wick's near edge. **Propulsion block:** a candle that trades into a prior OB (usually to MT) without closing through it, then launches away. Entry-only [study:ict_pd §1.4, §1.10].
- **Market mechanism:** Claimed: stops above the body are run, then price drops. The relevant measurable fact concerns stops: sweep wicks penetrate a median 0.23-0.28 ATR beyond a level (q80 0.51-0.64 ATR) [study:ict_liq B10], so the wick zone of an old swing is where the nearest stops sat.
- **Mathematical implementation:** Rejection block: at a confirmed pivot high (K@ pivot + p), [b, u] = [max(O_i, C_i), H_i] of the pivot bar i; store it as `body` on the pool. Its use is the near-miss statistic of ICTPD-9: among expired target misses, the share whose maximum excursion entered the wick zone. Propulsion block: an OB touch bar with L ≤ MT and C > MT followed within 3 bars by DB in direction d. Both use the common lifecycle if instantiated.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** No wick threshold exists, so "conspicuous" is subjective.
- **Useful when:** the rejection-block near-miss statistic helps a trader set targets short of the old extreme.
- **Fails when:** used as a separate target or confluence.
- **Validation experiment:** ICTPD-9's near-miss readout is a descriptive ledger statistic, not a hypothesis test.
- **Existing evidence:** None [study:ict_pd §2.9].
- **APEX recommendation:** **RESEARCH-ONLY** for the rejection block (the ledger near-miss statistic, M21); **EXCLUDE** for the propulsion block. Redundancy: the rejection block is the same region as its swing pool.
- **Sources:** study: ict_pd §1.4, §1.10, §2.9, ICTPD-9; ict_liq B10.

### D. Location and entry concepts

### Retracement (depth within the current leg)
- **Classification:** E (geometry). Grade: strong as race geometry; none as a timing signal.
- **Definition:** How far price has pulled back into the current external leg. Bullish leg from the protected low P_L to the weak high W_H (04 Dealing range): r_t = (W_H − C_t)/(W_H − P_L) ∈ [0, 1]. Bearish mirrors this.
- **Market mechanism:** Depth is the first-passage geometry of the two leg extremes: r = P(protected extreme first) for a driftless walk. "Discount" means the leg is closer to failing than to completing [study:ict_struct §1.9].
- **Mathematical implementation:** r_t = 1 − pos_t, where pos is 04's premium/discount position. K@t on confirmed bars; a live value on the open bar is provisional. Valid only when W_H − P_L ≥ 0.5·A^f. Also stored in ATR: (W_H − C_t)/A.
- **Required data:** OHLC; 04's structure state.
- **Pine v6 availability:** Arithmetic. Feasible.
- **Proxy limitations:** It depends entirely on the dealing-range definition (04).
- **Useful when:** as a SETUP descriptor (depth, distance to the structural stop, R:R to W_H).
- **Fails when:** read as "cheap/expensive" or as a direction vote.
- **Validation experiment:** 04 STR-X5 (owned there).
- **Existing evidence:** W-before-P race calibrated: 65.3% observed vs 65.8% predicted (n 12,148) [study:ict_struct B2 via 04]. Continuation falls monotonically with depth (Tradeify, ES/NQ daily, 100 legs + 163 stock legs: 33.3% after 23.6%, ≈ 20% after 61.8%, 13.5% after 78.6%) [study:ict_struct §1.10, A only, not re-fetched].
- **APEX recommendation:** **INCLUDE-CORE** as a continuous SETUP descriptor (computed in M03, used by M19). Redundancy: identical to 04's pos and to the distance-to-target geometry in M17. Never count it separately from either.
- **Sources:** 04 (Dealing range; Premium, discount and equilibrium); study: ict_struct §1.9, §1.10, B2.

### Premium / discount as an ICT zone filter
- **Classification:** D; C. Grade: moderate (contradicts as a filter); strong as geometry.
- **Definition:** ICT: take longs only from discount arrays (below the dealing-range EQ) and shorts only from premium arrays; from discount, target EQ first, then premium liquidity [study:ict_pd §1.1]. The position itself is defined in 04. This entry covers its ICT use as a **filter on zones and sweeps**.
- **Market mechanism:** Claimed mean reversion toward EQ. Measured: at most a small reversion at the pivot-range scale, and momentum at the 20-day scale (consistent with George & Hwang's 52-week-high continuation [study:ict_pd §2.6, study-verified via academic_sr]).
- **Mathematical implementation:** Zone tag pz ∈ {deep discount < 0.25, discount < 0.475, EQ [0.475, 0.525], premium > 0.525, deep premium > 0.75} of the zone's near edge within the dealing range at the zone's confirmation, K@t_c. The ICT filter would drop bullish zones in premium and bearish zones in discount. APEX records pz only.
- **Required data:** 04's dealing range.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** The answer changes with the range choice (pivot range, ICT [protected, weak], daily, IPDA20).
- **Useful when:** as a display and ledger bit (ICTPD-8: "BUY-side from DISC k/n vs expected").
- **Fails when:** used to filter zones or sweeps. That removes candidates without any evidence of a gain, and on 5m the filtered-out side behaves *better*.
- **Validation experiment:** 04 STR-X5 (direction) and ICT-E8 (zone RX reaction by pz tag).
- **Existing evidence:** "Bull bias + discount → up" 49.5% (n 3,001) exec, 49.1% (n 2,878) HTF; random walks 49.0 / 50.2% [study:ict_struct B3]. REJECT sweeps on ICT's reversal side continued **more**: +1.7 ± 1.4 pp (1H, n 1,369), +5.1 ± 1.9 pp (5m, n 770) [study:ict_liq B8]. P(range high before range low) − p by zone: pivot range CME 1H discount +2.1 to +2.4, premium −2.9 pp; IPDA20 CME 1H premium **+15.2 pp (z 3.3)** (momentum, in a bull market); deep premium BTC +4.3 (z 3.0) and daily +2.3 (z 2.0) [study:ict_pd §2.6].
- **APEX recommendation:** **EXCLUDE** as a zone or sweep filter. The position is **INCLUDE-CORE** as a location descriptor (owned by 04), with a pz ledger bit (M21). Redundancy: identical to retracement depth and race geometry.
- **Sources:** study: ict_pd §1.1, §2.6, ICTPD-8; ict_struct §1.9, B3; ict_liq B8; 04.

### Optimal trade entry (OTE, 62-79%, "sweet spot" 70.5%)
- **Classification:** C. Grade: moderate (null: no Fibonacci clustering).
- **Definition:** The 62-79% retracement band of the displacement leg (70.5% the "sweet spot"), usually required to sit in discount and to overlap an FVG or OB [study:ict_struct §1.10].
- **Market mechanism:** Claimed: algorithmic re-entry at Fibonacci ratios. No mechanism is documented. The only documented mechanism for "where a leg stops" is round numbers and known S/R (Osler) [study:price_action §1.4].
- **Mathematical implementation:** OTE_t ⇔ 0.62 ≤ r_t ≤ 0.79, using retracement depth r on the displacement leg (04's leg after a BOS with displacement). K@t. Variants for testing: band centres at 0.5, 0.618, 0.705, 0.786 and placebo ratios (0.55, 0.66, 0.74).
- **Required data:** 04's leg; OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** The leg's anchors (which swing, wick or body) change the band by tens of percent of the leg.
- **Useful when:** as a label for ICT users.
- **Fails when:** treated as a level with intrinsic support, or as a target.
- **Validation experiment:** ICT-E9 (a bump test: is continuation or reaction at the OTE band above a smooth fit in depth, compared with placebo bands?).
- **Existing evidence:** Successive leg ratios on ATR-zigzag legs (18 series, 3 timeframes, about 39,000 legs): bump index 0.85-1.11 at Fibonacci ratios, 0.85-1.23 at placebo ratios, 0.88-1.13 in the bar-shuffled null [study:price_action §0.1]. Batchelor & Ramyar (DJIA 1914/15-2002/03, block bootstrap): "no more than would be expected by chance" [study:price_action L1, study-verified abstract]. Tradeify: continuation falls monotonically with depth, no bump at any Fibonacci level [study:ict_struct S10, A only].
- **APEX recommendation:** **RESEARCH-ONLY** (an optional label and a ledger bit, M19/M21). **EXCLUDE** as a target or score input. Redundancy: it is a binned retracement depth (count once).
- **Sources:** study: ict_struct §1.10, S10; price_action §0.1, §1.3, §1.4, L1; 04.

### Inducement hypotheses (IDM)
- **Classification:** D (a retail SMC term; not ICT's). Grade: weak (unstable, conflicting lifts).
- **Definition:** Definitions disagree. The common one: the first pullback low after a BOS, followed lower until a candle makes no new low; "inducement is taken" when that low is swept by a wick, after which the next zone beyond is expected to hold [study:ict_liq §1.11]. Variants place the IDM pullback before or after the break.
- **Market mechanism:** Claimed: early entrants' stops at the first pullback are harvested before the "real" move. Mechanically, IDM is the nearest internal pool on the retrace, ICT's "low-hanging fruit".
- **Mathematical implementation:** An objective proxy and three testable hypotheses.
  - IDM_t = the most recent confirmed internal pivot (p = 1 or 2, 04 internal structure) formed **after** the last swing BOS, against the BOS direction. K@ pivot + p.
  - "IDM taken" = a strict trade-through of IDM (03 sweep rule), K@ that bar.
  - **H-IDM1 (reach):** after IDM is taken, the next same-side zone (an OB or FVG beyond IDM) is reached at the baseline rate (expected: yes, no effect).
  - **H-IDM2 (reaction):** RX1 at that zone is higher when IDM was taken first than when it was not (ICT-E10).
  - **H-IDM3:** v2's density "inducement" term (`induceBar`: a wick through a 5-bar extreme that closes back inside [v2:L893-895]) adds reach. Already tested: no.
- **Required data:** OHLC; 04 internal pivots; 03 sweep rule.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** No canonical definition, so any test checks one operationalisation only.
- **Useful when:** as a label for SMC users, mapped to the existing internal pool.
- **Fails when:** given its own score term (v2's density term).
- **Validation experiment:** ICT-E10.
- **Existing evidence:** v2's inducement density lift: −0.231 (t −2.9, 5m), +0.112 (t +0.9, 1H), −0.149 (t −2.3) pooled; Holm p 0.071 / 1.00 [study:calib_ml §B(b)]. Unstable sign. No other statistics.
- **APEX recommendation:** **EXCLUDE** as a score term (drop v2's `induce` from density). The IDM level is **already** an internal pool (03 F09/F10), so no new object is needed. The reaction hypothesis is **RESEARCH-ONLY** (ICT-E10). Redundancy: it is the same price as 03's internal swing pool and 04's internal pivot.
- **Sources:** study: ict_liq §1.11, §1.6; calib_ml §B(b); [v2:L893-895, 683-687]; 03 F09-F10.

### PD-array matrix ordering, the Unicorn, and ICT's draw ranking doctrine
- **Classification:** D. Grade: none for strength; moderate (null) for the doctrine's testable parts.
- **Definition:** The 2016 matrix lists arrays from the range extreme toward EQ: old high/low → rejection block → order block → FVG → liquidity void → breaker → mitigation block → (EQ), mirrored for premium and discount [study:ict_pd §1.2]. The Unicorn is a breaker overlapping an FVG. ICT's draw doctrine: HTF over LTF pools, engineered EQ over single swings, untapped over probed, liquidity first and arrays as waypoints, IRL↔ERL alternation.
- **Market mechanism:** None claimed beyond "algorithmic delivery". The order is **spatial, not a strength ranking**.
- **Mathematical implementation:** As a naming precedence only (§3.2 step 5). The testable doctrine items map to existing tests: HTF vs LTF (E3 H3, H6 kind dummies); EQ (03 F05); IRL↔ERL (ict_pd E5; ict_liq B9).
- **Required data:** The candidate set.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** "Engineered" and "obvious" are subjective.
- **Useful when:** for naming a region consistently.
- **Fails when:** turned into a type prior.
- **Validation experiment:** Covered by E3 H6 (kind hierarchy) and ICT-E7.
- **Existing evidence:** Kind hierarchy in E3: −0.04% Brier skill; kind, age and freshness slightly hurt on 1H [E3 H6; via 03]. IRL→ERL phase effect −1.9 to +2.8 pp with inconsistent sign; after an FVG is respected, the nearest old high/low is reached at the control rate (+0.1 to +1.5 pp over control) [study:ict_pd §2.5]. A type prior is supported only for breakers (< 1) [study:ict_pd §3 row 20].
- **APEX recommendation:** **EXCLUDE** as a ranking or type prior (except the breaker prior). Ordering is used for naming only (M15). The Unicorn is not a separate object. Redundancy: the region rule.
- **Sources:** study: ict_pd §1.2, §1.12, §2.5, §3 row 20; E3 H6 (via 03); ict_liq B9.

### E. ICT time concepts

All clock times are New York local time (IANA `America/New_York`, DST-aware), as ICT teaches. The input `tz` is the session time zone (v2 [v2:L220]). Every learned time statistic must be keyed to `tz`, not UTC: a UTC-keyed clock gained +3.5% Brier vs +3.9% NY-keyed on a sample with only 5 post-DST weeks [study:ict_time §1.13].

### Intraday volatility clock and time-of-day reach surface (the measurable core of ICT time)
- **Classification:** A; E (scheduled events). Grade: strong (the periodicity exists); moderate (reach-model gains measured on real data).
- **Definition:** Returns are modelled as r_t = σ_day · s(τ_t) · z_t, where s(τ) is a deterministic periodic factor by NY time of day and weekday, and σ_day a slowly varying level (Andersen & Bollerslev 1997/98; Engle & Sokalska 2012; Dacorogna et al. 1993's business time) [study:ict_time §1.13, study-verified]. Killzones, sessions, macros and weekday "profiles" are coarse, unlearned approximations of s(τ).
- **Market mechanism:** Participation and information arrive on a schedule: exchange opens, data releases, fixes, option cuts, settlements. Ederington & Lee (1993) attribute most time-of-day and day-of-week volatility patterns to scheduled announcements [study:ict_time §0.1, study-verified]. The touch probability of a level depends on the **variance remaining in the horizon**, not on the bar count: z = d/√V with V = Σ_{k in window} σ²_day·s²(τ_k).
- **Mathematical implementation:** Owned by `09_volatility.md` and M12/M20. The two measured variants (study proposals TIME-2/TIME-3):
  - **Time-of-day empirical surface (TIME-2).** v2's excursion surface split into K = 8 three-hour NY blocks (q = ⌊hour(time, tz)/3⌋), partially pooled: p = (n_e·p_block + 60·p_pool)/(n_e + 60), with n_e = n_block/max(1, 0.6H). Updated on confirmed bars from closed H-bar windows only (the value at bar t uses outcomes that ended by t). Only on charts ≤ 1H. On larger charts, pooled rows (at H ≥ 30 the clock averages out).
  - **Robust NY-keyed clock (TIME-3).** Bucket factors (30-minute default) and weekday factors learned as an additive EWMA of a deseasonalised Garman-Klass-plus-gap variance ratio, with a cumulative-mean warm start, floors and a 40-day memory. Forward variance V(h) is walked over the coming buckets, and a z-unit empirical surface is applied on top [study:ict_time TIME-3]. **Gated per chart** by a prequential Brier scorecard (TIME-4), because it fails on GC 1H (−9.8%).
  - **Knowable-at:** the clock factors at bar t use bars ≤ t. Future bucket *times* are deterministic, so V(h) is a legitimate forecast input.
- **Required data:** OHLC; timestamps; `tz`.
- **Pine v6 availability:** `hour(time, tz)`, `minute(time, tz)`, `dayofweek(time, tz)`; integer arrays of a few thousand cells (limit 100,000 elements [docs: limitations.md:367]). O(NB) per bar. Feasible.
- **Proxy limitations:** It learns the average day. Day-specific events (FOMC, NFP, CPI) need a calendar that Pine does not have. The release-hour range is FOMC 5.2×, NFP 2.7× and CPI 2.1× a normal same-clock hour, i.e. roughly 27× / 7× / 4× in variance [study:ict_time §1.12, numbers as reported by A]. That needs a manual event input (spec §12; TIME-8). Holidays and early closes distort buckets.
- **Useful when:** on charts ≤ 1H with horizons shorter than about a session.
- **Fails when:** the horizon spans a day or more (the clock averages out: 1H H = 30 gains only +0.4%); on feeds with jumps or irregular coverage (GC 1H); in the first weeks of loaded history (warm-up).
- **Validation experiment:** Owned by 09 / the PoT experiments. Here: ICT-E13 (killzone affinity vs this surface as the baseline).
- **Existing evidence:**
  - ES 5-minute variance at the 09:30 bucket is 4.7× the daily mean, 0.20× at 23:30 [study:ict_time §0.1].
  - v2's default PoT on 5m with H = 30 (6 CME futures, about 1.2 M level-windows, causal) is biased by hour: 07:00 observed 68.3% vs predicted 52.4%; 08:00 69.1% vs 52.3%; 11:00 42.1% vs 52.3%; 21:00 42.0% vs 52.7%. Mean absolute hour bias 7.3 pp (5m H30) and 8.4 pp (1H H12) [study:ict_time §0.1, E17].
  - Brier gain over v2's PoT: tod8 +2.18% / clkB +3.86% (5m H30); clkB +5.45% (5m H60); tod8 +3.75% / clkB+tod8 +4.12% (1H H12); tod8 +0.38% (1H H30). tod8 improved all six symbols in every setting. Hour bias with clkB+tod8: 1.8-1.9 pp [study:ict_time §2.2].
  - Corroboration from E3: of 11 factors tested beyond distance and volatility, only session (time of day) is large, on 5m: ΔBrier +55.7e-4, ΔAUC +0.018, Holm p < 1e-4; on 1H +0.98e-4 (p 0.039, Holm 0.63) [E3 H6]. E3's R10 found it robust on each 5m data group alone (NQL +54.7, CME 5m +60.5) and at every block length tested. It is common to all candidates at a bar, so it calibrates the reach level rather than the ranking [E3 B.6, R10.4].
  - In the ledger, no-skill pickers timed in busy windows show +2-3 pp of fake EDGE (−2 to −3 pp in quiet windows); a mirror control cuts mean |z| from 0.69 to 0.24 [study:ict_time E30].
- **APEX recommendation:** **INCLUDE-CORE** (M09 / M12 / M20 / M21): the time-of-day surface by default; the robust clock behind its per-chart scorecard; the ledger baseline time-matched. This **replaces** every fixed ICT time rule in scoring. Redundancy: killzones, macros, Silver Bullet hours, weekday profiles and the cash-open drive are all absorbed by it. Never stack a killzone multiplier on top.
- **Sources:** study: ict_time §0.1-0.3, §1.12-1.13, §2.2, E17, E30, TIME-2/3/4; E3 H6; [docs: limitations.md:367]; [v2:L914-917, 1284-1322].

### US cash-open drive (equity-index futures)
- **Classification:** A (new; one sample). Grade: moderate.
- **Definition:** For ES/NQ/YM/RTY, 20-minute windows starting between 09:20 and 09:59 ET take out the prior 60-minute high or low far more often than a variance clock with the same-day level predicts [study:ict_time §1.17].
- **Market mechanism:** The cash open concentrates order flow from the equity market. Over 20-40 minutes it is directional, not only volatile, so pre-market ranges break more than a diffusion with that variance allows. This fits Gao et al.'s first-half-hour momentum (R² 1.6% in sample, 1.2% out of sample, SPY 1993-2013) [study:ict_time §1.14, study-verified].
- **Mathematical implementation:** Residual = observed take rate − logistic clock model (distance in clock σ, symbol effects), by 10-minute start bin, with a day-clustered SE. In APEX it is learned implicitly by the time-of-day surface's 09:00-12:00 block. A separate 09:30-10:00 cell gave no extra Brier gain on 5m (landmark blocks +2.20% vs +2.18%) [study:ict_time §2.2]. On 1-minute charts a finer cell might pay (untested).
- **Required data:** 1-minute OHLC around 09:30 ET; an index-futures symbol.
- **Pine v6 availability:** Through the time-of-day surface. Feasible.
- **Proxy limitations:** It says **which side is taken more often in total, not which side**. It is directionless as a signal.
- **Useful when:** as the reason the time-of-day surface beats a pure clock on index futures; it explains the "09:50-10:10 macro" excess.
- **Fails when:** on CL and GC (residual +1.3 and +5.7 pp, n.s.); at 08:30 (−2.8 ± 3.0 pp); after 10:00 (+1.0 ± 2.6).
- **Validation experiment:** ICT-E14 (replication on the independent NQ 1-minute 2022-2025 data).
- **Existing evidence:** Residual by start bin: 09:10 +3.6 ± 3.2; 09:20 +10.7 ± 2.5; 09:30 +14.3 ± 1.6; 09:40 +14.8 ± 2.5; 09:50 +10.5 ± 3.2; 10:00 +1.3 ± 3.4; 10:10 +1.0 ± 3.5 pp. Per symbol (09:20-09:40 starts): ES +14.7, NQ +13.9, YM +12.0, RTY +11.9 pp. One 60-day sample (20 Jan-15 Apr 2026, 1-minute ES/NQ/YM/RTY) [study:ict_time §1.17]. Mesfin (2026): none of 14 OHLCV intraday momentum families on MNQ 2021-25 (947 days) passes all five walk-forward criteria after costs; the Opening Range Breakout long has T = 0.88 and is year-unstable [verified: arXiv 2605.04004, abstract, re-checked by R10]. The 09:30-09:55 window is from ict_time §1.14, not the abstract. *R10 caveat:* the drive was found post hoc, while B2 was explaining the 09:50 macro excess, in one 60-day sample of four co-moving indices. Treat it as a strong hypothesis until ICT-E14 H2 replicates it.
- **APEX recommendation:** **INCLUDE-CORE** only as part of the time-of-day surface (no separate rule or label). An explicit 1-minute cell is **RESEARCH-ONLY**. Redundancy: it is the 09:50-10:10 "macro", part of the NY AM killzone and part of the Silver Bullet 10-11 hour. Count it once, through the surface.
- **Sources:** study: ict_time §1.5, §1.14, §1.17, §2.2; [verified] arXiv 2605.04004.

### Killzones
- **Classification:** D (windows); C as reach or raid modifiers. Grade: strong that volatility concentrates there; moderate (null) for extra raids beyond the clock.
- **Definition:** Asian 20:00-22:00 (ICT original; 20:00-00:00 is the Asian *session range*); London 02:00-05:00; NY AM 07:00-10:00 (FX; index variants 08:30-11:00 and 09:30-11:00); London close 10:00-12:00 (brackets the WM/R fix at 11:00 ET); NY lunch 12:00-13:00/13:30 ("no trade"); NY PM 13:30-16:00 [study:ict_time §1.1, B2-corrected windows].
- **Market mechanism:** They are where participation concentrates: the overlap of East Asian, European and American markets (Dacorogna et al.) [study:ict_time §1.1]. Real flow events sit inside some of them (WM/R fix, ECB fix, the NY option cut at 10:00, settlements) [study:ict_time §1.18]. The claim that levels are raided *more* inside them than the clock predicts is not supported.
- **Mathematical implementation:**
  - **Membership by overlap**, not bar open: the bar interval [b0, b0 + Δ) in NY minutes overlaps the window [s, e), with windows that wrap midnight split in two (TIME-1(a)). Pine's `time(timeframe.period, session, tz)` is a bar-*open* test: "The `time()` function returns a UNIX timestamp for the *opening time* of the current bar, or `na` if the bar is not in the specified session" [docs: concepts/sessions.md:47].
  - **Charts > 1H:** no killzone label (2H/4H bars straddle windows; the 10:00-14:00 4H bar would be "OFF-KZ") [study:ict_time G20].
  - **London DST:** when the US is on DST and the UK is not (about 3 weeks in March and 1 in late October/early November), shift the London windows by +60 minutes so they keep their London local time (TIME-1(e)). Detect with (hour(time, "Europe/London") − hour(time, tz) + 24) % 24 == 4.
  - **Killzone high/low:** the extremes of the bars inside the window, emitted as session liquidity at the window's end (owned by 03 F02), K@ the close of the last in-window bar.
  - **No affinity multipliers.** v2's `f_kzAff` (London ×1.20 on Asia pools, NY AM ×1.20 on London pools, and so on [v2:L596-602]) and the off-killzone hysteresis ×2 (`kzHx` [v2:L163, 976]) are removed. Hysteresis becomes a continuous function of forward variance (TIME-5).
- **Required data:** Timestamps; `tz`.
- **Pine v6 availability:** `hour`/`minute` with `tz`; string parsing of `input.session` once at global scope. Feasible.
- **Proxy limitations:** Window boundaries vary by 30-90 minutes between sources. For 24/7 crypto, periodicity is set by US/EU hours and funding times (00/08/16 UTC); volatility peaks near 16 UTC and troughs near 05 UTC (Hansen, Kim & Kimbrough 2021) [study:ict_time §1.1].
- **Useful when:** as a descriptive label in the HUD ("NY AM KZ") on charts ≤ 1H; for session range liquidity.
- **Fails when:** used as a multiplier on targets or as a trade filter. A forward window that *starts* at 10:00 has a **below**-average touch rate on 5m with H = 30 (46.4% vs 51.9%), because it runs into the lunch lull [study:ict_time §1.1]. A killzone label says nothing about the next H bars; the clock does.
- **Validation experiment:** ICT-E13.
- **Existing evidence:** Session and day pool take rates are within ±3 pp of a day-bootstrap clock-matched null on 7 markets [study:skeptic C11, session_stats]. The exception: after the first break of the **Asia range**, the opposite side is taken +3.5 to +6.2 pp more on ES/NQ/YM/RTY (≈ 3 SE pooled), not on CL (−1.2), EURUSD (+0.5) or BTC (−1.3) [study:ict_time §1.7]. Volatility concentration: strong [study:skeptic C10].
- **APEX recommendation:** **INCLUDE-OPTIONAL** as a display label and session-window definition (M12, M25; ≤ 1H charts; overlap membership; London DST). **EXCLUDE** killzone affinity multipliers and off-killzone hysteresis doubling from scoring (M17). Redundancy: the volatility clock.
- **Sources:** study: ict_time §1.1, §1.7, §1.18, G4, G5, G20, TIME-1, TIME-5; skeptic C10, C11; [docs: concepts/sessions.md:47]; [v2:L163, 223-226, 587-602, 970-976].

### Session windows and session ranges (exactness)
- **Classification:** E (definition and documentation). Grade: strong (the defect is measured and documented).
- **Definition:** Session ranges (Asia 20:00-00:00, London 02:00-05:00, NY AM 09:30-11:00/12:00, NY PM 13:30-16:00, overnight 18:00-09:30) are the extremes printed inside fixed clock windows. They become liquidity when the window closes (owned by 03 F02). This entry fixes how membership is computed.
- **Market mechanism:** Not a market claim: if the window is computed wrongly, the "NY AM high" is the wrong level.
- **Mathematical implementation:** Study proposal TIME-1: (a) overlap membership on all intraday charts ≤ 1H; (b) exact bounds on charts above 30 minutes with :30 boundaries, through one `request.security_lower_tf(syminfo.tickerid, "30", [time, open, high, low], ignore_invalid_timeframe = true)` call, consumed only on confirmed chart bars, with `exact = false` shown as "≈" when it falls back; (c) the exact 09:30 open from the first in-window 30-minute intrabar. K@ the close of the chart bar containing the last in-window intrabar.
- **Required data:** 30-minute intrabars on 1H charts.
- **Pine v6 availability:** One extra request. Intrabar limits: 100K intrabars on non-professional plans [docs: limitations.md:263-269], i.e. 50k 1H chart bars at 2 intrabars per bar. Feasible.
- **Proxy limitations:** Holidays and early closes; feeds with missing minutes; lower-timeframe arrays can differ between history and realtime (consume them only on confirmed bars).
- **Useful when:** always on 1H charts (the Day Trading default).
- **Fails when:** charts below 30 minutes (not needed there: overlap membership is exact).
- **Validation experiment:** A unit test, not a hypothesis: the Asia 2000-0000, overnight 1800-0930 and 23:00 1H-bar cases (the APEX_TESTS suite).
- **Existing evidence:** Bar-open membership on a 1H futures chart turns "09:30-12:00" into 10:00-12:00: the wrong high on 37.5% of days, the wrong low on 40.7%, **either on 76.2%**, off by 14-16% of the day's range when wrong. Overlap membership: 34.7% of days, 6-7% of the range. Exact: 0. The NY open anchor on 1H is the 10:00 open, a median 15.6% of the day's range from the true 09:30 open (1-minute CME, 349 instrument-days) [study:ict_time §1.2].
- **APEX recommendation:** **INCLUDE-CORE** (M12) correctness fix. Redundancy: none. It feeds 03 F02 session pools and the anchors below.
- **Sources:** study: ict_time §1.2, G3, TIME-1; [docs: concepts/sessions.md:47; limitations.md:263-269]; [v2:L798-803, 835-863, 945-966].

### Algorithmic macros
- **Classification:** C. Grade: moderate (null).
- **Definition:** ICT's 20-30-minute "macro" windows in which price supposedly sweeps nearby liquidity or rebalances an FVG: London 02:33-03:00 and 04:03-04:30; pre-market 08:50-09:10; AM 09:50-10:10 and 10:50-11:10; lunch 11:50-12:10; PM 13:10-13:40; last hour 15:15-15:45 [study:ict_time §1.5].
- **Market mechanism:** None documented. Several windows bracket real flows (the 10:00 option cut and LBMA gold; the 11:00 WM/R fix; COMEX settlement near 13:30), which change volatility, not raid probability beyond volatility [study:ict_time §1.18].
- **Mathematical implementation:** The test design used: 20-minute windows starting every 5 minutes from 01:00 to 16:00; the pool is the prior 60-minute high and low; distance in clock σ (per-minute clock × same-day level); outcome = the window trades through either side; a logistic fit on a distance spline with symbol effects; the residual is reported with clustered SE. Membership is deterministic (K@ bar open).
- **Required data:** 1-minute OHLC.
- **Pine v6 availability:** Feasible (time tests), but pointless for scoring.
- **Proxy limitations:** None specific; the windows are exact.
- **Useful when:** never for scoring. Optionally a time label on 1-minute charts.
- **Fails when:** used as a timing filter.
- **Validation experiment:** ICT-E14 (replication on NQ 1-minute 2022-2025 with a time-of-day surface baseline).
- **Existing evidence:** 61,244 windows (1-minute ES/NQ/YM/RTY/CL/GC, 20 Jan-15 Apr 2026; base sweep rate 61.1%): all macro windows +0.58 ± 0.48 pp; 02:33 +2.38 ± 1.47; 04:03 +3.45 ± 1.49; 08:50 −0.34 ± 1.59; **09:50 +6.11 ± 1.47**; 10:50 −1.07 ± 1.52; 11:50 −2.74 ± 1.64; 13:10 −1.26 ± 1.49; 15:15 −2.12 ± 1.45. Clock variance in the window relative to its ±30-minute neighbours: 08:50 0.39, 09:50 1.22, 10:50 0.85, 11:50 0.92, 13:10 0.97, 15:15 0.78, i.e. no volatility bump. The 09:50 excess is index-only (+10.4 ± 2.4 pp; CL + GC −3.5 ± 2.9) and is the tail of the cash-open drive [study:ict_time §1.5].
- **APEX recommendation:** **EXCLUDE** (no module). Redundancy: the 09:50 window is the cash-open drive, absorbed by the time-of-day surface.
- **Sources:** study: ict_time §1.5, §1.17, §1.18; skeptic (claims ledger).

### Silver Bullet
- **Classification:** C. Grade: moderate (negative).
- **Definition:** Windows 03:00-04:00, 10:00-11:00 and 14:00-15:00 NY. Inside a window, after a liquidity sweep, enter on the first displacement FVG toward the draw and target the next pool [study:ict_time §1.6].
- **Market mechanism:** None beyond the volatility of those hours.
- **Mathematical implementation:** Fully mechanisable: window membership (overlap), sweep (03 F19), displacement FVG (FVG entry with DB), target = the next same-side region. Every component has an exact K@ bar. This is why it can be backtested, and why its failure is informative.
- **Required data:** OHLC (1-5 minute).
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** None beyond those of its components.
- **Useful when:** not demonstrated.
- **Fails when:** traded mechanically. No public mechanical test found a robust edge after costs. The tests that report a profit factor give 0.66-0.94 (A only). GBB found every variant unprofitable. The 25,000-variant study kept 1.7% of configurations, "about what multiple testing alone would leave" [study:trade_mgmt]. (R10 softened "PF below 1 in every test".)
- **Validation experiment:** Covered by E16 (setup taxonomy; pre-registered, results not yet available) and ICT-E14's window test.
- **Existing evidence:** Window residual in Silver Bullet hours +0.19 ± 0.61 pp; 10:00-11:00 −0.83 ± 1.04 [study:ict_time §1.5]. Public mechanical tests: PF 0.66-0.94, 0 of 10 variants profitable at 2R; the GBB study (1-minute ES/NQ/YM/GC 2011-2026, 2 ticks + $4.50 per round turn) found "the Silver Bullet hours are not special" and every variant unprofitable after costs; a 25,000-variant study had 1.7% of configurations survive its test stack (GBB and 25k re-found by the trade_mgmt B researcher; PF and win-rate figures A only) [study:trade_mgmt P3]. tradestar: 108 trades, 38.9% win rate at 1:1, net loss (A only, not re-found) [study:ict_time §1.6].
- **APEX recommendation:** **EXCLUDE** from scoring and signals (M23). Redundancy: its parts (sweep, displacement FVG, next pool) exist separately in 03, 04 and here.
- **Sources:** study: ict_time §1.5, §1.6; trade_mgmt P3; skeptic C13.

### Power of 3 / AMD and the Judas swing
- **Classification:** C. Grade: moderate (null beyond trend; one preprint with public code, plus consistent sibling tests).
- **Definition:** Each candle (day, session) runs accumulation, then a manipulation leg against the eventual direction (the Judas swing, measured from the midnight or session open), then distribution toward the opposing liquidity. The Judas leg must fail: rejection, then displacement back through short-term structure; if price holds beyond the swept level, it is a trending open, not a Judas [study:ict_time §1.7].
- **Market mechanism:** Claimed: deliberate stop-running before the real move. Measured: the direction is explained by the daily trend, and delivery comes earlier than the model says.
- **Mathematical implementation:** Taylor's operationalisation: Asia range 19:00-00:00 ET = accumulation; a London (02:00-05:00) 15-minute candle breaches it by at least δ before 04:00 (δ = 10 NQ points; robust over 5-20); a candle closes back inside before 05:00; bilateral breaches are excluded; outcome = the 16:00 close vs the Asia midpoint. K@ the close-back-inside bar. The scale-free APEX version sets δ = 0.15·A of the 15-minute chart; a ledger bit tags the day's AMD phase.
- **Required data:** 15-minute OHLC; NY time.
- **Pine v6 availability:** Feasible (session tracking, as for killzones).
- **Proxy limitations:** "Manipulation" intent is unobservable. Several parameter choices (window, δ, outcome) create forking paths.
- **Useful when:** as an ICT-familiar daily *narrative label* with its measured, per-chart follow-through, at most.
- **Fails when:** used as a direction call or an entry timer.
- **Validation experiment:** ICT-E15 (replication on NQ and ES 2022-2025 with a trend-only baseline).
- **Existing evidence:** NQ 15-minute, January 2022-July 2026, N = 484 signal days. The signal fires on 44% of days. 57% of valid signals see full target delivery before the 09:40 entry window. "No directional information beyond the daily trend regime was observed": with the trend 62-71% correct, against it 25-30%. All four trending-regime cells survive Benjamini-Hochberg [verified: Taylor 2026, arXiv 2610.35887, abstract]. Per direction: low swept → bullish 46.9% (CI 40.5-53.4); high swept → bearish 39.9% (inverted, p 0.002) [study:ict_time §1.7, B read the tables]. Sibling tests: after the first break of the PD, NY AM and PW ranges, the opposite side is taken *less* often than the null (−1.9 / −3.1 pp); index-futures Asia range +3.5 to +6.2 pp (the one Judas-like residual) [study:ict_time §1.7]. FX Asian first-break fade 49.4% (n 9,598, n.s.) [study:ict_time §1.7, A only]. G10 FX sweeps favour continuation; Mahadzva's three sweep mechanisms agree in 65 of 66 walk-forward fold selections that a swept level predicts *continuation*, but fail the deflated Sharpe ratio [study:skeptic C4, abstract re-fetched by B].
- **APEX recommendation:** **EXCLUDE** as a directional rule (M18) or setup (M19). The index Asia two-sided-raid cell is **RESEARCH-ONLY** (a per-chart learnable session cell, study SESS-2). Redundancy: its directional content is the trend state (04 / 10); its timing content is the clock.
- **Sources:** [verified] arXiv 2610.35887; study: ict_time §1.7, E24, E31; skeptic C4, C12.

### IPDA data ranges (20/40/60-day) and quarterly shifts
- **Classification:** D; C (as magnets). Grade: moderate (null as magnets). *R10 correction:* the original also graded "strong (as volatility barriers, equities)", copied from ict_time E16. That evidence (Driessen, Lin & Van Hemert 2013; next-day variance figures from the working paper) concerns **52-week** extremes, not 20/40/60-day ranges. For IPDA ranges as volatility barriers the grade is **none (untested)**; for 52-week extremes it stays strong.
- **Definition:** The highest high and lowest low of the last 20, 40 and 60 trading days (some tools use 50), with their 50% levels; untaken extremes are said to be "cast forward" as draws for 20-60 days. A "quarterly shift" is a change in the dominant daily direction near a quarter turn, with varying definitions [study:ict_time §1.11].
- **Market mechanism:** As extremes, they carry stops (03 F07). Driessen, Lin & Van Hemert (2013): approaching a 52-week extreme, implied volatility and beta fall; after a breakthrough, realised variance rises about 19% (high) and 43% (low) the next day (working-paper figures; 52-week extremes, equities). Those extremes are **volatility barriers, not magnets** [study:ict_time §1.11, study-verified]. Whether 20-60-day extremes behave the same way is untested.
- **Mathematical implementation:** A ring buffer of the last 60 completed daily ranges from v2's daily tracker; f_nDay(n) = max/min over the last n entries; K@ the first bar of the new day (completed days only). One shared buffer with 03 F07 (52-week / ATH) and the time study's TIME-8 proposal (ICTPD-5).
- **Required data:** Daily ranges (already tracked in v2).
- **Pine v6 availability:** An array of 60 floats ×2. Feasible.
- **Proxy limitations:** "Trading days" differ by session template (ETH vs RTH, crypto calendar days).
- **Useful when:** for naming ("20D H") and Swing-mode objectives.
- **Fails when:** given a high tier or magnet weight.
- **Validation experiment:** Owned by 03 (F07 / LIQ experiments). No separate test here.
- **Existing evidence:** Distance-matched random-level edges: 20dH/20dL +0.21 / +0.72 pp at 5 days, −0.83 / +0.32 at 20 days; 60dH/60dL +0.43 / +0.30 and −0.56 / +0.80; 252-day at baseline. Monthly and quarterly **opens** are reached *less* than random (QOPEN −4.1 pp, z −3.2, at 20 days) [study:ict_time §1.11 (classic_levels T2)]. IPDA20 premium position shows momentum on CME 1H (+15.2 pp, z 3.3) [study:ict_pd §2.6].
- **APEX recommendation:** **INCLUDE-OPTIONAL** as named candidates with tier ≤ PW (owned by 03 F07; M04). Quarterly-shift rules: **EXCLUDE**. Redundancy: one N-day buffer shared with 03.
- **Sources:** study: ict_time §1.11, E16; ict_pd §2.6, ICTPD-5; 03 F07.

### Midnight open and other time anchors (08:30, 09:30, weekly open, session "true opens")
- **Classification:** D; C (as magnets). Grade: moderate (null).
- **Definition:** **Midnight open (MO / true day open):** the open of the 00:00 NY bar, extended through the day. ICT: on a bullish day the low forms below the MO early (manipulation) and price distributes above it later. Other anchors: the 08:30 open (US data release time), the 09:30 open (US cash open), the weekly open (Sunday 18:00), and the quarterly-theory session "true opens" (19:30, 01:30, 07:30, 13:30) [study:ict_time §1.3].
- **Market mechanism:** "The low is below the open on a bullish day" is close to a tautology (low ≤ open). The testable claim is that the NY session gravitates back to the MO. Measured: revisit rates rise smoothly with recency for every hourly open; the MO is not special.
- **Mathematical implementation:** MO = O of the first bar whose interval contains 00:00 NY (exact with overlap membership; on 4H futures charts no bar opens in 00:00-01:00, so v2's `midOpen` stays `na` forever [study:ict_time G3]; the lower-TF exact open fixes this). K@ that bar's open; confirmed logic uses it from that bar's close. Stored as a display anchor. Under the region rule an anchor coinciding with a candidate is a member, not a vote.
- **Required data:** Timestamps; 30-minute intrabars on charts > 30 minutes.
- **Pine v6 availability:** Feasible (v2 `f_sessOpen` [v2:L964-966] plus TIME-1).
- **Proxy limitations:** Timezone and DST handling; RTH-only charts have no 00:00 bar.
- **Useful when:** as an optional reference line for ICT users.
- **Fails when:** used as a target or a confluence vote.
- **Validation experiment:** ICT-E16 (anchor-neighbour test on 3 years of exact 1-minute NQ data).
- **Existing evidence:** Anchor-neighbour test (each hourly open 18:00-08:00 vs anchors pooled at the same ADR distance from the RTH open): 00:00 +0.27 ± 1.14 pp, 23:00 +0.04, 01:00 −0.25 (CME 1h, 6 futures, 1,412 instrument-days); 1-minute exact 09:30-16:00: +0.35 ± 2.6 pp (256 days). Raw revisit rates rise with recency: 18:00 46.7%, 00:00 52.4%, 08:00 61.1% [study:ict_time §1.3]. The commercial statistics (edgeful ES 58% / 69%, NQ 57% / 63%; LuxAlgo NQ 74% / 63%; tradingstats 65.6-68.0%) are raw rates with no distance control [study:ict_time §1.3; edgeful/LuxAlgo re-found by B2, tradingstats A only]. Pools near the engine's time anchors: +0.6 pp at CME (n.s.), −3.3 pp at BTC H8 (z −3.6) [study:ict_time §1.3 (classic_levels T5)]. **Correction note:** an early study summary (`dev-notes/HANDOFF.md`) said the MO was "the only time anchor with a measured excess revisit rate". That was researcher A's raw-rate reading, which researcher B's distance-matched test corrected.
- **APEX recommendation:** **INCLUDE-OPTIONAL** as display anchors (M12, M25; off by default; exact). Zero weight. **EXCLUDE** as targets. Redundancy: self-confluence and the region rule.
- **Sources:** study: ict_time §1.3, G3, G7, G8, E8; [v2:L220-222, 964-966, 1931].

### Quarterly theory, CBDR / Asian / Flout projections, daily and weekly profiles
- **Classification:** C. Grade: none (unfalsifiable or untested) for quarterly theory and the projections; strong-null for weekday profiles (arcsine).
- **Definition:**
  - **Quarterly theory:** the day in 6-hour quarters (18-00, 00-06, 06-12, 12-18 NY) and 90-minute sub-quarters, recursively for week, month and year, with AMDX or XAMD phase cycles.
  - **CBDR** (14:00-20:00): range-height "standard deviation" rungs U_k = H + k·R and D_k = L − k·R, k ∈ {1, 1.5, 2, 2.5, 3, 4}. **Asian range** 20:00-00:00 projected 2-4 SD. **Flout** ≈ 15:00-00:00.
  - **Profiles:** London/NY reversal or continuation days; Tuesday/Wednesday low of week; "Seek & Destroy Friday" [study:ict_time §1.4, §1.8-1.10].
- **Market mechanism:** None demonstrated. The size facts behind the projections are volatility ratios, which the clock already provides. Weekly extreme timing follows the arcsine law.
- **Mathematical implementation:** Computable (the rungs and windows are arithmetic), except the AMDX/XAMD choice, which can be fitted to any cycle afterwards. Arcsine null: P(max in [a, b]) = (2/π)[asin√(b/T) − asin√(a/T)], which gives Mon 29.5%, Tue 14.1%, Wed 12.8%, Thu 14.1%, Fri 29.5% of weekly extremes [study:ict_time §1.15]. "Red first hour → red day" (66.2%) is overlap arithmetic: 0.5 + asin(ρ)/π with ρ ≈ 0.45-0.49 gives 65-66% [study:ict_time E23].
- **Required data:** OHLC; NY time.
- **Pine v6 availability:** Feasible but not recommended.
- **Proxy limitations:** Profiles can only be classified after the fact. Quarterly theory's phase choice makes it close to unfalsifiable.
- **Useful when:** no demonstrated use.
- **Fails when:** used for targets or timing.
- **Validation experiment:** None (no falsifiable form; the weekday claims are already at the arcsine null).
- **Existing evidence:** The weekday U-shape equals a day-order shuffle (Mon/Fri 23-34%, Tue-Thu 12-18%); "weekly low by Tuesday in up weeks" 72-75% vs the null's 76-77% [study:ict_time §1.10]. The real weekday effect is volatility: day range/ADR14 Tue 0.90-0.98, Fri 1.08-1.11 (variance factor 0.80-1.23), mostly the release calendar [study:ict_time §1.10]. Quarterly theory has no published validation [study:ict_time §1.4].
- **APEX recommendation:** **EXCLUDE** (no module). The weekday *volatility* factor is part of the clock (TIME-3 weekday factors). Redundancy: the clock and the arcsine law.
- **Sources:** study: ict_time §1.4, §1.8-1.10, §1.15, E13, E23.

---

## 4. Interactions and redundancy

The rule throughout is that **one price region, one impulse and one underlying quantity count once**, whatever names they carry.

### 4.1 Impulse lineage (the same move under several names)

| Parent event | Objects it creates | Rule |
|---|---|---|
| A displacement leg (04) | One or more FVGs inside the leg; the OB at the leg origin (when the leg breaks structure) | All share one **impulse id**. Consecutive same-direction FVGs merge into one void zone. The OB and its leg FVGs are one impulse. |
| An OB invalidated (body close through) | A breaker (polarity flipped) | The breaker **replaces** the OB. Never both live. |
| An FVG invalidated | An iFVG (if the source gate passes) | The iFVG **replaces** the FVG. |
| Two opposite FVGs overlapping | A BPR | A **tag** on the region. Never a candidate. |
| An HTF FVG | Usually contains several chart FVGs | Merged by the region rule (overlap). |
| A session break gap | GAP object (NDOG/NWOG/ORG) | An FVG pattern spanning the break is reclassified as GAP, not double-counted. |

### 4.2 Cross-methodology overlap (measured) [R3a-T2]

| Pair | Share of live objects overlapping (tolerance 0.10 ATR) | Consolidation |
|---|---|---|
| OB ∩ liquidity-pool band | 64-71% | The OB usually sits at or near the leg-low swing pool (the likely reason; not separately measured). The region is named by the pool (naming precedence); the OB is a reason code. |
| Breaker ∩ any other object | 82-85% | Region member. The breaker prior applies only when the breaker owns the near edge. |
| OB ∩ FVG | 39-43% (of OBs); FVG ∩ OB 30-36% (of FVGs) | Same impulse in most cases. One member. |
| FVG ∩ pool band | 15-21% (0.0% at creation) | Region member. Pools near FVGs appear only after the gap forms. |
| Anchors (PDH/PWH, opens, EQs) ∩ their own pools | by construction | Self-confluence excluded (calib_ml CAL-5). |
| Raw objects / regions within 10 ATR | 1.97-2.07 by chaining; 1.56-1.65 under §3.2's rule (R10 re-run) | Ranking runs on regions. The candidate count falls by about 35-40% under the proposed rule. |

### 4.3 The same quantity measured several ways

| Underlying quantity | Names in this document and siblings | Count it once, in |
|---|---|---|
| Size of the creating move | FVG displacement attribute; 04 structural displacement; 10 momentum change; 09 volatility shock | 04 (event) → attribute here; never a vote |
| Position within the leg | Premium/discount; retracement depth; OTE band; W-before-P race; distance to target | 04 pos / M17 geometry |
| Time-of-day variance | Killzones; macros; Silver Bullet hours; weekday profiles; cash-open drive; session "true opens"; CBDR size rules | The time-of-day surface (09 / M20) |
| Recency of a price | Midnight-open "magnet"; session opens; "fresh" zones | Distance and the reach model (recency enters through distance) |
| N-day extremes | IPDA 20/40/60; 52-week; prior month/quarter | 03 F07 (one N-day buffer) |
| Stops beyond an extreme | Old high/low; rejection-block wick; inducement level; EQ pool | 03 pool (one object) |

### 4.4 Role separation (allowed reuse)

- **Target vs barrier.** An untouched FVG can be a target (its own region) and, for a *farther* target on the same side, an opposing barrier in 03 F23. These are different questions about different candidates, so both uses are allowed. A target's own edge is never a barrier for itself (strict inequality).
- **Target vs entry.** The side relative to price decides the role. Ahead of price a zone is a target candidate (M17); behind price it is an entry location (M19). A zone that contains price is neither: it is "in-zone" context.
- **Destination vs reaction.** Reach (M17) and first-touch reaction (M19, RX protocol) are separate processes (spec §4.8). A zone may be a reasonable destination with no reaction edge, which is exactly what the evidence shows for FVGs and OBs.

### 4.5 What reaches scoring from this document

After consolidation, only four things from this document touch any score:
1. **Region membership** → reason codes and the region's single geometric reach estimate (zero intrinsic weight).
2. **The breaker prior** (0.90), applied once, when a breaker owns the region's near edge.
3. **The opposing-region count** for 03 F23's path cost. Per F23 after R10, it is a −0.10 logit prior per zone (at most 2) only on crypto charts of 1H and above. Elsewhere it is a separate path-resistance readout with zero weight, because E3's pooled 1H coefficient is BTC-only (CME-only +0.053, p 0.36). It is ledger-guarded.
4. **The time-of-day surface** (09 / M20), which replaces all fixed time rules.

Everything else is a label, a display object or a ledger bit that must earn weight per chart through M21's gate.

---

## 5. Data requirements and assumptions

| Feature group | Inputs | `request.*` calls | Knowable at | Cost per confirmed bar |
|---|---|---|---|---|
| Chart FVG, iFVG, void, BPR, CE | OHLC, ATR(14), ATR(200), timestamps | 0 | close of candle 3 / of the close-through bar | O(N_FVG ≤ 60) |
| OB, breaker, mitigation block | OHLC, confirmed pivots (04) | 0 | BOS close / close-through | O(65) at a BOS; O(N_OB ≤ 30) |
| HTF FVG | HTF OHLC | 1 (v2 already has it) | first chart bar after the HTF close | O(1) |
| Opening gaps | Timestamps, prior-day range | 0 | the first bar after the break | O(1) |
| Region de-duplication | All candidate bands | 0 | each confirmed bar | O(N log N), N ≤ 120 |
| Killzones / sessions / anchors | Timestamps, `tz`; 30-minute intrabars on charts > 30m | 1 (`request.security_lower_tf`, "30") | bar open (membership); the window's last bar (ranges) | O(intrabars per bar ≤ 2 on 1H) |
| Time-of-day surface / clock | OHLC, timestamps | 0 | each confirmed bar (learned from closed windows) | O(NB) |

**Assumptions.**
- **Price data only.** No feature here needs volume. The ICT "volume imbalance" uses no volume. No bid/ask, depth or aggressor data is assumed or synthesised.
- **Clean bars.** Continuous-futures rolls are guarded (zones spanning a roll bar are void). Data holes start a new segment. GC 1h/1m in the study data interleaves two contract months and is excluded until repaired [E3 A.0; study:ict_pd §2.2].
- **One session template per chart.** Session windows, daily ranges and HTF bars all depend on the symbol's session (ETH vs RTH). Zones and statistics are not comparable across templates.
- **Platform limits.** 40 `request.*` calls per script (this document needs 2, one of which v2 already uses) [study:ict_time §4, limitations.md 206]; 500 boxes [docs: limitations.md:135]; 100,000 collection elements [docs: limitations.md:367]; 100K intrabars on non-professional plans [docs: limitations.md:263-269]; `max_bars_back` 5000 [study:smc_impl §1.14].
- **Non-repainting.** All zone state changes happen inside `barstate.isconfirmed`. HTF reads use the `[1]` + `lookahead_on` idiom. Lower-TF arrays are consumed only on confirmed chart bars. Live (open-bar) values may appear only in tooltips, labelled provisional, and never in alerts.

---

## 6. Limitations and failure modes

### 6.1 General
- **The geometry is real, the intent is not observable.** Every zone is a pattern in bar extremes. No feature here can tell who traded, why, or whether orders remain. Labels must not say "institutional".
- **Intrabar ordering.** On a bar that touches the near edge and closes beyond the far edge, the sequence is unknown. Same-bar CE reach occurs on 58-59% of FVG first touches [R3a-T4], so "CE held" is usually unverifiable on bars.
- **Definitional forking paths.** Each concept has 2-5 published variants (OB candle choice, body vs range, breaker convention, iFVG trigger, killzone bounds, AMD parameters). Testing many variants and keeping the best is data snooping. Phase 6 must declare variant families in advance and correct across them (Holm or BY) [study:skeptic §2.2].
- **Open-source look-ahead.** The `smartmoneyconcepts` swing and FVG flags still use future bars (`shift(-L)`, `shift(-1)`; PR #65 was reverted by #73 the same day); its liquidity grouping normalises on the whole dataset; its BOS/CHoCH pruning is hindsight; some public SMC scripts request HTF data with `lookahead_on` and no `[1]`; some backpaint labels [study:smc_impl §1.16]. Any external "SMC works" backtest must be checked against this list before it is cited.
- **Feed dependence.** Two feeds of one FX pair produce different FVGs (Babayans [study:smc_impl E2, A only]).
- **No crowding drift to model (R10 addition).** The x1_behavioral gap lens compared pre-2019 with post-2021 on BTC 1h, EURUSD 1h and SPX daily. ICT/SMC crowding has not measurably changed how pivot pools behave: reach beyond distance post minus pre is BTC +2.3 ± 1.6 and +1.3 ± 1.2 pp, EURUSD −0.1 ± 2.3, SPX −2.9 ± 4.0 against an SPX placebo of −2.1 ± 3.6; sweep depth is unchanged [study:x1_behavioral §0 item 1]. It tested pools, not zones; no era-aware zone prior is warranted.
- **Statistical caveats of the evidence.** CME 1H covers 13 months of a bull market and CME 5m only 3 months. GC is excluded. The cash-open drive rests on one 60-day sample. Several vendor studies were re-fetched only by the skeptic's researcher B; MarketTrace, tradestar, fxbacktest and tradingstats were never re-opened.

### 6.2 By asset class

| Asset class | Specific failure modes | Mitigation |
|---|---|---|
| **Index / commodity futures** | Continuous-contract rolls create artificial gaps, FVGs and sweeps. The 17:00-18:00 ET halt creates an NDOG daily. ETH (23-hour) vs RTH templates give different daily FVGs, sessions and ORG visibility. Coarse ticks on ES make exact ties and 1-tick FVGs common. | Roll guard; GAP family for session breaks; size gate ≥ 0.15·A and ≥ 2τ; document the session template. |
| **FX** | No central tape: feed-specific OHLC. Sunday-open gaps. 17:00 NY rollover widens spreads and prints spurious wicks. The WM/R fix moves from 11:00 to 12:00 ET in US/UK DST-mismatch weeks. Opens usually equal the previous close, so body-based patterns (volume imbalance) rarely exist. | GAP guard at the weekly open; London DST tracking; avoid body-gap concepts. |
| **Equities** | On RTH-only charts every 09:30 gap can create a three-candle "FVG" across the overnight break. Earnings gaps dominate. Split/dividend adjustment shifts historical zone prices. Stock 1H bars align at 09:30, not :00 (session membership differs from futures). | Session-break guard (time gap inside the pattern → GAP); use adjusted data consistently. |
| **ETFs** | As equities. Thin ETFs have wide spreads that create spurious gaps on low TFs. | A minimum-volume or minimum-tick sanity check before zones are created (a data-quality flag for M01). |
| **Crypto spot** | 24/7: killzones are only loosely meaningful; no NDOG; weekend volatility is lower. Exchange-specific prints and wicks. Large weekend "CME gaps" on BTC tend to **continue** (43.5% fill vs 78.3% mirror for gaps > 1 ADR, 2017-24). CME crypto futures trade 24/7 since 29 May 2026, so no new CME gaps form [study:classic_levels §1.10]. | Session features off by default for crypto; GAP family off for crypto; key the clock to UTC funding times as a learned cell, not a rule. |
| **Crypto perpetuals** | Liquidation cascades print long wicks that create FVGs and "sweeps" with no follow-through information. Mark vs last price differ; venues differ. Funding at 00/08/16 UTC adds periodic flow. | Treat liquidation-wick zones like any other (zero weight); prefer the venue the user trades. |

### 6.3 Sessions, DST and timeframe
- **Bar-open membership.** `time(timeframe.period, session, tz)` tests the bar's open only [docs: concepts/sessions.md:47]. On 1H futures charts a window starting at :30 begins at the next bar. The NY AM range is then wrong on 76% of days [study:ict_time §1.2].
- **US/UK DST mismatch.** For about 4 weeks a year London windows fixed in NY time cover the hour before the London open. The NY-keyed clock smears too [study:ict_time G21].
- **Chart timezone vs exchange timezone.** All time logic must use the `tz` input, never the chart's display timezone or UTC.
- **Holidays and early closes** distort clock buckets and session ranges for that day.
- **Very low timeframes (1m).** FVG counts were measured at 113-148 per 1,000 bars on 5m and 1H [R3a-T1] but not on 1m. iFVG floods reach 268 per 1,000 bars on 6E 1m [study:smc_impl E14]. Display caps and displacement gates are mandatory.
- **High timeframes (D/W).** Samples are small (hundreds of zones per decade). Killzones and sessions do not apply. HTF-of-HTF requests may be invalid (v2's `f_tfSafe`).
- **Charts > 1H** must not show killzone labels or apply killzone hysteresis [study:ict_time G20].

---

## 7. Recommendations for APEX (ranked, each mapped to a module)

| Rank | Recommendation | Module(s) | Decision | Evidence basis |
|---|---|---|---|---|
| 1 | Build the **price-region object**: lineage ids, greedy merge (ε_m 0.10·A, W_max 1.5·A), one reach estimate per region, near-edge owner decides family modifiers, confluence count logged at zero weight, self-confluence excluded | M15 → M17, M25 | INCLUDE-CORE | [R3a-T2] raw/merged ≈ 2.0 by chaining (1.56-1.65 under this rule, R10 re-run), 51-64% shared; E3 H4a overlap no gain; calib_ml confluence unsupported |
| 2 | One **zone lifecycle** for all families with the **universal origin lockout** (3 bars and 1 ATR away; HTF included) and the **expiry rule** (fill / invalidation / ejection > 15·A^f / 500 native bars) | M07 | INCLUDE-CORE | [R3a-T3] median first touch 2 bars; untouched zones 11.8-15.0 ATR away by age 300; ict_pd §0.8 lockout bug |
| 3 | Replace every fixed ICT time rule in scoring with the **time-of-day reach surface** (and the robust clock behind a per-chart scorecard); time-match the ledger baseline | M09, M12, M20, M21 | INCLUDE-CORE | ict_time §2.2 Brier +2.2 to +5.5%; E3 H6 time of day the only large factor (5m) |
| 4 | **Exact session windows**: overlap membership, 30-minute exact bounds on 1H, London DST tracking, killzones only on charts ≤ 1H, London close window | M12 | INCLUDE-CORE | 76% of days wrong on 1H with bar-open membership; docs quote |
| 5 | **FVG and HTF FVG as zero-weight candidates**; remove v2's quality and HTF density terms; quality kept as a clutter filter only; session-break and roll guards | M07, M17 | INCLUDE-CORE | ict_pd §2.2; E3 H4a not supported; quality never positive |
| 6 | **Void merge** of consecutive same-direction FVGs | M07 | INCLUDE-CORE | 15-22% of FVGs in runs; no edge either way |
| 7 | **CE / MT as attributes**, plus a Touch / CE / Full readout computed from the distance model | M07, M25 | INCLUDE-CORE | ict_pd §1.7 ladder at baseline |
| 8 | Remove **killzone affinity** (`f_kzAff`) and **off-killzone hysteresis ×2**; use variance-based hysteresis | M17, M23 | EXCLUDE (affinity) | session take rates ±3 pp of the null; SKEP-6 |
| 9 | **Breaker**: corrected ICT definition (BOS path + stop-run path, deduplicated), target prior 0.90, own ledger family | M07, M17, M21 | INCLUDE-OPTIONAL | −5 to −9 pp on 1H; v2 rule reproduces 11-24% of template breakers |
| 10 | **iFVG**: displacement-gated source, width ≥ 0.25·A^f, same-bar merge, 150-bar watch, show last 2 per side, one alert per bar; zero weight | M07, M24, M25 | INCLUDE-OPTIONAL | retest 49-50%; 130-158 → 29-37 per 1,000 bars |
| 11 | **Order block** (v2 variant, MT attribute), zero weight, labelled "last opposing candle before a BOS" | M07 | INCLUDE-OPTIONAL | reach −1.8 to +2.4 pp; Nordman 73.7% vs 73.7% |
| 12 | **Opening gaps** (NDOG/NWOG, size-gated ≥ 0.10·PDR, full-fill target), futures and equities only; one object with 03's settlement/ORG proposals | M07, M12 | INCLUDE-OPTIONAL | +7.4 pp (z 2.2, n 188) large index gaps; BTC weekend gaps continue (R10: the S&P cash "barrier" result was withdrawn by its source as invalid) |
| 13 | **Display anchors**: midnight open and session opens (exact), off by default, zero weight | M12, M25 | INCLUDE-OPTIONAL | MO +0.27 ± 1.14 pp vs neighbours |
| 14 | **Killzone label** in the HUD (≤ 1H) | M12, M25 | INCLUDE-OPTIONAL | descriptive only |
| 15 | **IPDA 20/40/60 names** (tier ≤ PW), one shared N-day buffer | M04 (03 F07) | INCLUDE-OPTIONAL | ±0.8 pp vs random |
| 16 | **Ledger bits and families**: FVG / OB / BRK / GAP families; DISP_HI, CONF_k, pz, IFVG-hold, IDM-taken, AMD phase, OTE; mitigation-block family; rejection-block near-miss; BPR tag | M21, M26 | RESEARCH-ONLY | each claim must earn weight per chart |
| 17 | **Excluded from scoring and signals**: macros, Silver Bullet, AMD/Judas as a direction rule, quarterly theory, CBDR/Asian/Flout projections, daily/weekly profiles, first presented FVG, volume imbalance, implied FVG, propulsion block, PD-array ranking, the P/D zone filter, the inducement density term, quality as a weight, OTE as a target | — | EXCLUDE | null or contradicting tests; unfalsifiable forms |

---

## 8. Open questions and Phase 6 experiments

### 8.1 Open questions for the architect
1. **iFVG default display.** DOL v2's reference look shows dark-green iFVG boxes; spec §17 says FVG/OB drawings are off by default. Proposed resolution: off in APEX defaults, on in a "DOL v2 look" preset. The user should confirm.
2. **OB variant.** Keep v2's ICT variant (last opposing candle at the leg low) unless ICT-E4 finds a variant with a reaction edge. Labels must state the variant.
3. **Region width cap.** W_max = 1.5·A is a judgement. ICT-E7 reports the sensitivity for 1.0 / 1.5 / 2.0.
4. **Lockout units.** Should a_lock be in A (v2) or in the horizon unit u_H (09)? The same question applies to ejection. Decide with 09.
5. **HTF zone age.** Native-bar age (proposed) vs chart-bar age. Ejection by distance dominates in practice ([R3a-T3]).
6. **Opening-gap asset dependence.** Size-gated futures gaps fill more than the clock baseline; large BTC weekend gaps continue. (R10: the S&P cash all-gap "barrier" result that this item originally cited was declared invalid by session_stats §2.9, because cash-index opens are stale.) ICT-E12 must still use both baselines on the same sample, and must use futures or ETF opens, not cash-index opens.
7. **Data.** GC needs a contract-calendar repair; CME history is short (13 months of 1H). The NQ 1-minute 2022-2025 file is the main independent sample for time tests.
8. **x1_retail_schools.** That gap-lens report did not exist when this was written, and still did not exist at the R10 review (2026-11-30; only its tool folders `x1rs_*` exist). Its tool outputs (Ichimoku, Murrey Math, Gann, Darvas, The Strat, TD Sequential) are outside this document's scope and are not cited.

### 8.2 Pre-registered experiments

Common design (unless stated):
- **Data:** the E3 datasets (CME ES/NQ/YM/RTY/CL 1h Mar 2025-Apr 2026; BTC 1h 2016-2025; CME 5m Jan-Apr 2026; NQ 5m 2022-2025 from NQ 1-minute), plus NQ 1h 2022-2025, SPX/NDX daily 1999-2018 for the daily stratum, and GC only after repair.
- **Split:** chronological 60/40 on trading days with embargo and purge (E3 A.0), plus a 3-fold expanding walk-forward as a robustness check.
- **Inference:** calendar-block bootstrap CIs; Holm correction within each experiment's declared variant family.
- **Baseline:** S(δ; H, s, b), the distance-matched, side-split, time-of-day-blocked random-level surface, fitted in-sample only.
- **Reporting:** n, IS and OOS separately, per dataset signs.
- Zones must be **armed** (lockout) before entering any reach test.

| ID | Hypothesis | Outcome | Horizon | Baseline | Metric | Pass criterion |
|---|---|---|---|---|---|---|
| ICT-E1 | Armed, untouched FVG near edges are touched more often than a random level at the same distance and time of day | Near-edge touch (also CE and full fill) | H = 30 and 60 bars | S(δ; H, s, b) | Edge (pp) with CI; ΔBrier of adding is_FVG to the baseline logistic | OOS edge > 0 with CI excluding 0 on both 1h and 5m, same sign in ≥ 4 of 6 datasets, **and** OOS ΔBrier > 0 with CI excluding 0. Otherwise the FVG weight stays 0 (expected) |
| ICT-E2 | At the first touch of an armed FVG (near edge, and separately CE), the zone-direction ±1·A\* race is won more often than at matched placebo zones | RX1 race; RX3 MFE/MAE at 1/3/12 bars; RX4 net R | 30 bars (race) | Placebo zones matched on size bin, polarity, arming distance, age at touch, time-of-day block; plus the unconditional race in the block | Race excess (pp); edge-ratio difference; net R per trade with 1 tick + commission per side | Race excess ≥ +2 pp with CI excluding 0 on both TFs OOS **and** net R > 0 after costs. Only then may M19 cite zone reaction as setup evidence |
| ICT-E3 | Very large middle-candle FVGs (top tercile of g_mid) are reached *less* than bottom-tercile FVGs at the same distance | Near-edge touch | H = 30, 60 | S(δ) + distance | Top-minus-bottom edge (pp) | Difference < 0 with CI excluding 0 OOS on both TFs and same sign in ≥ 4 of 6 datasets → adopt the 0.95 prior; otherwise neutral |
| ICT-E4 | Some OB definition variant (v2 last-opposite candle, range or body; leg-extreme candle with and without the 2·ATR200 exclusion; lowest-low candle of any colour) is reached or reacts better than baseline | Reach (as E1) and RX1 (as E2) | 30 / 60 bars | As E1 / E2 | Edge per variant; Holm across variants | Any variant with an OOS edge > 0 and CI excluding 0 on both TFs after Holm. Otherwise OB stays optional with zero weight |
| ICT-E5 | Corrected-definition breakers (both paths) are reached less often than a random level once armed | Near-edge touch; RX1 retest | 30 / 60 bars | S(δ); placebo for RX1 | Edge (pp); shrunk OOS log-odds ratio | OOS edge < 0 with CI excluding 0 on 1h and not > 0 on 5m → keep a prior < 1, set to the shrunk OOS estimate, bounded 0.80-1.00. Otherwise prior 1.0 |
| ICT-E6 | The first retest of a displacement-gated iFVG holds (race in the new polarity) more often than placebo | RX1 at the first retest | 30 bars | Placebo zones (as E2) | Hold-rate excess (pp) | Excess ≥ +2 pp with CI excluding 0 on both TFs OOS. Otherwise display/alert only (expected) |
| ICT-E7 | Among regions at the same distance, regions with k ≥ 2 distinct impulses or families are touched more often than single-member regions. Mechanical arm: ranking on regions is non-inferior to ranking on raw objects | Near-edge touch of the region | H = 30, 60 | S(δ) + region width | Logistic coefficient on k (and k ≥ 2); OOS ΔBrier; candidate-count reduction; sensitivity to W_max 1.0/1.5/2.0 | Confluence: coefficient > 0 with CI excluding 0 OOS on both TFs **and** ΔBrier > 0 → a small learned weight is allowed. De-dup: ΔBrier (regions vs raw) lower CI bound > −1e-4 |
| ICT-E8 | Bullish zones in discount (and bearish zones in premium) react more at first touch than the same polarity on the other side of EQ | RX1 by pz tag | 30 bars | Same-polarity zones in the opposite zone; placebo | Difference (pp) | Difference > 0 with CI excluding 0 OOS on both TFs for both polarities. Otherwise pz stays a label |
| ICT-E9 | Continuation or reaction rate in the OTE band (r ∈ [0.62, 0.79]) exceeds a smooth fit of rate vs depth by more than equally wide placebo bands | Continuation to the weak extreme before the protected extreme; RX1 at entry into the band | Until resolution or 60 bars | Spline fit of rate vs depth; sliding placebo bands 0.40-0.95 | Bump index (observed/fitted) | OTE bump index above the 97.5th percentile of placebo bands on both TFs. Otherwise OTE stays a label (expected) |
| ICT-E10 | RX1 at the first same-side zone beyond an inducement pivot is higher when the IDM was swept before the touch | RX1 | 30 bars | Same zones without a prior IDM sweep; placebo | Excess (pp) | Excess ≥ +2 pp with CI excluding 0 on both TFs OOS. Otherwise IDM stays a label of the internal pool |
| ICT-E11 | Conditional on distance and time of day, zone age (log native age), freshness and "touched before" add no reach information, and S(δ) is calibrated for old zones | Near-edge touch | H = 30, 60 | S(δ) | ΔBrier per feature; reliability of S(δ) for age > 300 | If no feature passes (CI excluding 0 OOS on both TFs), keep the expiry rule (fill / invalidation / 15·A^f / 500 bars) and zero freshness weight. If zones older than a\* are reached less than S(δ) with CI excluding 0, set T_max = a\* |
| ICT-E12 | Opening gaps ≥ 0.10·PDR fill to the pre-break close more often than (a) a clock-matched baseline and (b) a mirrored level at the same distance | Full fill | 24 1H bars; also 1 day | Clock baseline and mirror level | Edge (pp) vs each baseline, by gap direction | Index-futures edge > 0 with CI excluding 0 vs **both** baselines, IS and OOS. BTC weekend gaps reported as a separate stratum (expected negative). Otherwise the GAP family stays off |
| ICT-E13 | Session pools are taken inside killzones more often than the time-of-day surface predicts (London on Asia, NY AM on London and PD, NY PM on NY AM), with the index Asia two-sided raid as a pre-specified separate cell | Pool trade-through inside the window | The killzone window | Time-of-day surface (clock-matched) | Residual (pp) with day-clustered CI | Residual ≥ +3 pp with CI excluding 0 in ≥ 3 of 4 index symbols and in both halves of the sample. Otherwise no affinity (expected) |
| ICT-E14 | (H1) Macro windows and Silver Bullet hours show a sweep residual beyond the clock; (H2) the cash-open drive (09:20-09:59 starts) replicates on independent data | Prior 60-minute high/low traded in a 20-minute window | 20 minutes | Logistic clock model (distance in clock σ, symbol effects) | Residual (pp), day-clustered SE; Holm across 8 macro windows | H2: residual ≥ +5 pp with CI excluding 0 in each calendar year of NQ 1-minute 2022-2025. H1: pooled macro residual ≥ +3 pp with CI excluding 0 after Holm (expected fail) |
| ICT-E15 | The AMD (London sweep of Asia, close back inside) signal adds directional information beyond the 20-EMA daily trend regime | 16:00 close vs the Asia midpoint; share of targets delivered before 09:40 | One session | Logistic on the trend regime only | ΔAUC and ΔBrier of adding AMD; the AMD coefficient | AMD coefficient CI excluding 0 **and** OOS ΔBrier > 0. Otherwise AMD stays excluded (expected, per Taylor 2026) |
| ICT-E16 | The midnight open's RTH revisit rate exceeds that of neighbouring hourly opens at equal ADR distance | Revisit inside 09:30-16:00 | One RTH session | Anchors pooled by distance bin (anchor-neighbour design) | Excess (pp) | Excess ≥ +3 pp with CI excluding 0 on NQ 2022-2025 (exact 1-minute) and on ES. Otherwise MO stays a display anchor (expected) |

---

## 9. Sources

### 9.1 Opened in this session
- **Governing documents:** `dev-notes/brief/APEX_ULTIMATE_SPEC.md` (in full); `dev-notes/brief/APEX_INFINITY_SPEC.md` §6, §6.1-6.3, §21 module list, Agent 4 brief; `apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md` (module mapping); `dev-notes/HANDOFF.md`.
- **Engine:** `scratchpad/brief/baseline_v2.pine` (frozen DOL Engine v2): lines 86-130, 131-138, 163, 196-199, 220-226, 585-603, 661-700, 783-797, 874-915, 936-976, 1560-1712, 1850-1895.
- **Sibling atlas documents:** `apex/MARKET_KNOWLEDGE_BASE/03_liquidity_theory.md` (§1, F11, F12, F23); `04_market_structure.md` (§0-2, MSS, Structural displacement, Dealing range, Premium/discount).
- **Study reports** (`scratchpad/brief/study/`): `ict_pd.final.md` (in full); `ict_time.final.md` (§0-§4 TIME-3); `smc_impl.final.md` (§0-§4 SMC-6/SMC-2); `ict_liq.final.md` (§0, §1.1-1.15, §2.2-2.4, §3, ICT-5); `competitors.final.md` (sections cited); `ict_struct.final.md` (§1.9-1.10, S10); `skeptic.final.md` (§2.1 claims ledger C1-C25, §2.2); `price_action.final.md` (§0.1-0.2); `calib_ml.final.md` (§B(b) pooled lifts, CAL-5).
- **Team experiment:** `apex/research/experiments/E3_dol_hypotheses.md` (Part A design; Part B results B.0, B.4, B.5; Part E caveats). E6, E7 and E16 pre-registrations were checked: no results yet.
- **Pine v6 docs mirror** (`scratchpad/docsrc/jabez4jc_pinescriptv6`): `concepts/sessions.md:47` (`time()` is a bar-open test); `concepts/repainting.md:189` (the `[1]` + `lookahead_on` idiom); `writing_scripts/limitations.md:135` (500 boxes/lines/labels), `:263-271` (intrabar limits), `:367` (100,000 collection elements).
- **This document's mechanics test:** `scratchpad/r3a_tools/r3a_zones.py`; outputs `scratchpad/r3a_tools/out_NQ_1h.txt`, `out_ES_1h.txt`, `out_BTC_1h.txt`, `out_NQ_5m.txt` (combined in `out_r3a_zones_all.txt`). Data loader: `apex/validation/python/experiments/E2_signals/e2data.py`.
- **Primary sources verified this session (abstracts, via the research paper index):**
  - Taylor, V. (2026). *Evaluating the Predictive Validity of ICT's Accumulation-Manipulation-Distribution (AMD) Model on CME E-Mini NASDAQ-100 Futures.* arXiv 2610.35887.
  - Vlasiuk, D., Smirnov, M. (2025). *Push-response anomalies in high-frequency S&P 500 price series.* arXiv 2511.06177.
  - Mesfin, M. (2026). *Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures: A Systematic Falsification Study.* arXiv 2605.04004.
- **Attempted and blocked:** `www.nordman-algorithms.com` does not resolve from this session (outside the allowed network). It must be allowed in the session's network settings to re-verify directly. Its numbers are quoted as re-fetched by the skeptic study's researcher B.

### 9.2 Verified by a study researcher (as stated in the report cited)
- Nordman Algorithms (2026). *Do Fair Value Gaps Work?* and *Do Order Blocks Work?* (re-fetched by skeptic B) [study:skeptic C5, C8].
- Trader Markus (2026). *Fair value gap: a test on 26 years of S&P 500* (re-fetched by skeptic B) [study:skeptic C5, C7].
- Barot (2026). *Fair Value Gaps Work: Until You Try to Trade Them.* SSRN 7148099 (re-fetched by skeptic B) [study:skeptic C6].
- Tangirala (2026). SSRN 7483658 (44 open-source SMC detectors; abstract re-fetched by skeptic B) [study:skeptic C23].
- Mahadzva. SSRN 7430998 (sweep mechanisms predict continuation; abstract re-fetched by skeptic B) [study:skeptic C4].
- Osler, C. (2000). *Support for Resistance.* FRBNY EPR 6(2); Osler (2003) J. Finance 58(5); Osler (2005) JIMF 24(2) [study:skeptic C1, C17].
- George, T., Hwang, C.-Y. (2004). *The 52-Week High and Momentum Investing.* J. Finance 59(5) [study:ict_pd §2.6, via academic_sr].
- Andersen & Bollerslev (1997/1998); Engle & Sokalska (2012); Dacorogna et al. (1993, JIMF); Ederington & Lee (1993, J. Finance); Gao, Han, Li & Zhou (2018, JFE); Driessen, Lin & Van Hemert (2013, Review of Finance); Lucca & Moench (2015); Boyarchenko, Larsen & Whelan (NY Fed SR917) [study:ict_time §2.1].
- Batchelor & Ramyar (2006), Fibonacci ratios in DJIA trend lengths [study:price_action L1].
- Garzarelli et al. (2014), *Scientific Reports* 4:4487; Chung & Bellotti (2021), arXiv 2101.07410 [study:smc_impl E4, E11].
- Open-source code read by the smc_impl researcher: `smartmoneyconcepts` (joshyattridge, MIT; PR #65 reverted by #73); PyIndicators 0.22.0; PineTS and PyneCore pivot tie rules [study:smc_impl §1.15-1.16].
- Open-source placebo-control statistics scripts on TradingView: "FVG Statistics with Placebo Control" and "Order Block Statistics: Real Win Rate vs Random Levels" [study:competitors §0, §1.5].
- Silver Bullet GBB study and the 25,000-variant study (re-found by trade_mgmt B) [study:trade_mgmt P3].

### 9.3 Reported by a study researcher A only (unverified)
- MarketTrace (2026) BTC FVG statistics; tradestar Silver Bullet test; fxbacktest.app session and release statistics; tradingstats midnight-open and overnight-range statistics; Tradeify Fibonacci test; Babayans SSRN 7608245; ICT mentorship transcriptions and the LuxAlgo concept pages used for definitions (Quarter Sequence, innercircletrader.net). These are cited only with the "A only" or "unverified" tag above, and no recommendation rests on them alone.

---

## Red-team review (R10)

**Reviewer:** R10, independent red team and QA. **Date:** 2026-11-30. I did not write this document. **Verdict: PASS WITH FIXES.** The structure is complete and almost every number traces to its source. The fixes below correct one withdrawn result that was cited as evidence, two over-generalised E3 readings, an overstated de-duplication effect, an overstated grade, a lockout inconsistency, a Pine feasibility error, two lookahead/knowability gaps and several smaller wording problems. No recommendation changes class (CORE / OPTIONAL / RESEARCH / EXCLUDE), except that the evidence grade for opening gaps falls to weak-moderate.

### R10.1 What I checked, and how

- **Completeness.** A script checked all 31 feature entries in §3: each has all 13 fields (Classification, Definition, Market mechanism, Mathematical implementation, Required data, Pine v6 availability, Proxy limitations, Useful when, Fails when, Validation experiment, Existing evidence, APEX recommendation, Sources). Every spec §5 concept has an entry. Every zone states formation, boundaries, confirmation, invalidation, mitigation, age, size in ATR, freshness, reaction and expiry, directly or through the common lifecycle; BPR is a tag, so it carries no reaction field. Against APEX ∞ §6.1-6.2, "first approach" (§6.1) and the OB "volume expansion" and "repeated tests" items (§6.2) were missing. I added them as untested bookkeeping and variant entries.
- **Study numbers.** I opened `ict_pd.final.md` (§0-§4 in full), `ict_time.final.md` (§0-§3), `smc_impl.final.md` (§1.4, §1.14-1.16, E-table, SMC-6), `skeptic.final.md` (claims ledger C1-C25), `ict_liq.final.md` (§0, B5, B8, B10), `ict_struct.final.md` (B2, B3, B6, S10), `price_action.final.md` (§0.1, L1), `calib_ml.final.md` (§B(b) lift table), `competitors.final.md` (§0, §1.3), `trade_mgmt.final.md` (P3), `classic_levels.final.md` (§1.10, T3, P13b), `session_stats.final.md` (§2.9 gap table) and `x1_behavioral.md` (§0). About 120 numeric claims were compared with their sources. All matched except those corrected below.
- **E3.** I opened `apex/research/experiments/E3_dol_hypotheses.md`, Parts B.0, B.4, B.6 and E, and the R10 section (R10.1-R10.4). Every E3 number quoted here matches. E3 now has an R10 sign-off ("Confirmed with corrections", 2026-11-28), which the author could not see.
- **Primary sources.** Through the research paper index, I re-opened the abstracts of arXiv 2610.35887 (Taylor), 2511.06177 (Vlasiuk & Smirnov) and 2605.04004 (Mesfin). Every quoted number is in them: N 484, fires on 44% of days, 57% delivered before 09:40, 62-71% vs 25-30%, all four trending cells survive BH; about 1,500 days and the negative-push asymmetry; 14 families, 947 days, ORB long T 0.88. arxiv.org itself is not reachable from this session. I did not re-open any vendor page (Nordman, Trader Markus, Barot, MarketTrace, tradestar, Tradeify, GBB, the 25k study): those stay as the study tags say.
- **Engine lines.** I spot-checked about 25 cited ranges in the frozen `baseline_v2.pine`: L95, 114-125, 129-138, 163, 196-200, 220-226, 596-602, 674-690, 785-796, 874-917, 939-942, 964-966, 1058-1062, 1284-1287, 1519-1523, 1542-1547, 1565-1577, 1598, 1646-1700, 1747-1750, 1854-1889. All are correct. One extra observation: v2's displacement rule [v2:L897-904] has no close-location condition, which 04's DB adds (noted in the displacement entry).
- **Pine docs** (`scratchpad/docsrc/jabez4jc_pinescriptv6`). I confirmed `concepts/sessions.md:47` (bar-open `time()`), `concepts/repainting.md:189` (`[1]` + `lookahead_on` interdependence), `writing_scripts/limitations.md:135` (max 500 boxes; default 50), `:206` (40 unique `request.*` calls; 64 on Ultimate), `:263-269` (100K intrabars on non-professional plans) and `:367` (100,000 collection elements). I also confirmed in the reference that `array.sort_indices`, `array.percentrank`, `array.percentile_nearest_rank`, `ta.median` and `request.security_lower_tf(..., ignore_invalid_timeframe)` exist. One feasibility claim was wrong (`ta.percentrank`, fixed).
- **Re-runs.** `python3 -I scratchpad/r3a_tools/r3a_zones.py ES_1h` and `NQ_1h` reproduce `out_ES_1h.txt` and `out_NQ_1h.txt` byte for byte. `out_r3a_zones_all.txt` equals the four per-dataset files concatenated. Dataset spans and bar counts (17,488 / 6,270 / 79,057 / 60,000) match §1.4. Every R3a number quoted in the text (densities, sizes, T2 pairwise, T3 survival and distances, T4 same-bar depth, breaker/OB counts) matches the outputs.
- **New R10 tests** (scripts in `scratchpad/r10_05_tools/`; they edit no author file):
  - `r10_t2_greedy.py` is a copy of `r3a_zones.py` with one added block that applies §3.2's own merge rule (side split, in-zone excluded, greedy outward merge, ε_m 0.10·A, W_max = max(1.5·A, widest member)). Raw/regions 1.56 / 1.58 / 1.65 / 1.65 (ES_1h / NQ_1h / BTC_1h / NQ_5m); objects sharing a region with another family 51.3-53.0%. The R3a chaining figures (1.97-2.07; 64%) are an upper bound.
  - `r10_gapgate.py`: 0.10 × the prior-day range = a median 0.53 (ES_1h) / 0.54 (NQ_1h) × ATR14(1h), IQR 0.41-0.69. The ICTPD-6 equivalence holds.
- **Worked examples recomputed.**
  - Arcsine shares: (2/π)·asin√0.2 = 0.2952; next fifth 0.1407; middle 0.1282 (text: 29.5 / 14.1 / 12.8%). Correct.
  - Overlap arithmetic: 0.5 + asin(ρ)/π = 0.6486 at ρ 0.45 and 0.6630 at ρ 0.49 (text: 65-66%). Correct.
  - Range-to-variance: 5.2² = 27.0, 2.7² = 7.3, 2.1² = 4.4 (text: 27× / 7× / 4×). Correct.
  - Breaker share: 663/794 = 0.835, 241/283 = 0.852, 2,774/3,606 = 0.769, 2,357/2,838 = 0.831 (text: 77-85%). Correct.
  - Censoring share: 500/6,270 = 8.0%, 500/17,488 = 2.9%, 500/79,057 = 0.6%, 500/60,000 = 0.8%. Correct.
  - Partial pooling: n_block 900 at H 30 gives n_e = 50; with p_block 0.60 and p_pool 0.52, p = (50·0.60 + 60·0.52)/110 = 0.556. The formula is dimensionless and bounded in [min, max] of the two rates. Correct.
  - Retracement: P_L 100, W_H 110, C 103 gives r = 0.70, inside the OTE band. The driftless P(protected first) = (W_H − C)/(W_H − P_L) = 0.70 = r. Correct.
  - DST detector: London − NY = 5 h normally and 4 h in both mismatch windows, so `== 4` is right.
  - Intrabar budget: 100,000 / 2 = 50,000 1H bars. Correct.
- **Maths and knowability.** I checked units (every distance, width and gate is in ATR, A^f or ticks; ages are in native bars), na/zero-width cases (widths > 0 by construction; ATR warm-up), and real-time knowability (every K@ bar). I found two knowability gaps (R10-12, R10-13) and one internal inconsistency (R10-7). No score is called a probability. The only probabilities are empirical conditional frequencies with a stated target, sample and horizon (P(CE | touch) within 30 bars) or model first-passage quantities.

### R10.2 Changes made (in place)

| # | Where | Change | Reason |
|---|---|---|---|
| 1 | Provenance [E3] | "red-team status unconfirmed" → E3 R10 verdict "Confirmed with corrections" (2026-11-28), with the two corrections that matter here | E3 §R10.4 |
| 2 | Headline 5; design consequence; §4.5 item 3 | The opposing-FVG coefficient is BTC-only (CME-only +0.053, p 0.36). The prior applies only on crypto ≥ 1H, per 03 F23 after R10 | E3 B.0/B.4 R10; 03 F23 |
| 3 | Headline 6; volatility-clock evidence | "time of day is the only **ranking** factor" → the only factor with large OOS **reach-skill** gain, 5m only. It is common to all candidates at a bar, so it calibrates the level and cannot reorder targets | E3 B.6 ("Ranking vs probability"), R10.4 |
| 4 | Headline 4; de-dup evidence; §4.2; §7 rank 1 | Added the R10 re-run under the document's own rule: ratio 1.56-1.65 (not ≈ 2), 51-53% shared. Noted that "OB ∩ pool band" means within about 0.20·A | The R3a T2 used chaining with no cap and no side split |
| 5 | Opening gaps (evidence, classification row, §7 rank 12, §8.1 Q6) | **Withdrew** the "S&P 500 cash gaps −26.8 pp vs mirror (barrier)" result. Its source says the test is invalid (stale cash-index opens). Replaced it with the valid comparisons (BTC continuation, EURUSD null, index ORG +6.9 n.s., CME RTH +4.5 ± 4.8) and flagged that NDX cash T3 may share the artefact | session_stats §2.9: "The S&P 500 cash daily gap test is invalid" |
| 6 | Opening gaps grade | moderate → **weak-moderate** | One z 2.2 subset among several splits; ict_time rates gaps none/weak |
| 7 | Zone lifecycle (arming) | **GAP family exempt from the origin lockout.** A zone filled or invalidated before arming never becomes a target | Internal inconsistency: ICTPD-6 exempts gaps, and their evidence was measured without a lockout |
| 8 | Zone lifecycle (states) | State tracking (CE, fill, invalidation, cropping, φ) starts at t_c + 1. Arming gates only target eligibility. φ uses min L over (t_c, t] | The original "since arming" missed fills during the lockout, where the median FVG is first touched |
| 9 | Zone lifecycle (expiry justification) | "Ejection removes most stale zones by about age 300" → removes roughly half the untouched tail by age 300-500. Added the tail size (2-5%) and n (17-464; ES only 16-17). Noted that A^f ≥ A makes ejection stricter | Medians at age 300 are 11.8-15.0 ATR14, at or below the 15·A^f gate |
| 10 | Displacement (Pine) | `ta.percentrank` → a ring-buffer array with `array.percentile_nearest_rank` / `array.percentrank` | `ta.percentrank` ranks bars, not the last 500 FVG events |
| 11 | Displacement (evidence, mechanism) | The 35-42% share uses v2's rule without CL ≥ 0.75. The mechanism is marked as interpretation ("aggressive orders absorbed liquidity" is not observable on OHLCV) | v2 L897-904 vs 04's DB; honesty |
| 12 | FVG roll guard | The E2 loader's σ is full-sample. In Pine it must be trailing (`ta.median(...)[1]`) | Real-time knowability |
| 13 | FVG session-break guard | "the object is family GAP" → no FVG is created, and the break goes to the GAP rule with its own size gate | A small break gap would otherwise become an undefined GAP object |
| 14 | Void merge | b unchanged → b ← min(b, H_{t−2}); noted the possible traded strip inside the union | Edge case: H_{t−2} < H_{t−3} |
| 15 | OB (Pine) | "loops ≤ L_ob + 5 ≤ 65" fixed (L_ob + 5 = 25; about 65-70 iterations in total over four loops) | Arithmetic |
| 16 | OB (mechanism, classification row) | "reaction of a few percent" → edge ratio 3-5% higher, negative after costs on 3 of 4 markets (NQ ≈ +$0.82) | Precision; skeptic C8 |
| 17 | OB | Added the APEX ∞ §6.2 volume-expansion and repeated-tests items as untested ICT-E4 variants | Spec completeness |
| 18 | Zone lifecycle | Added "first approach" (APEX ∞ §6.1) as an untested descriptor with zero weight | Spec completeness |
| 19 | IPDA (classification row and entry) | Removed "strong (as volatility barriers)" for IPDA ranges: that evidence is about 52-week extremes (working-paper figures). IPDA as barriers = none (untested). Class D; C (as magnets) | Over-generalisation |
| 20 | Silver Bullet (Fails when) | "PF below 1 in every public test" → no robust edge after costs; the 25k study kept 1.7% (about what multiple testing leaves) | trade_mgmt P3; avoid overclaim |
| 21 | Cash-open drive | The Mesfin abstract wording was re-checked (the 09:30-09:55 window is from the study, not the abstract). Flagged post-hoc discovery, one sample; classification row annotated | Honesty |
| 22 | Opening gaps (mechanism) | arXiv 2511.06177 is intraday tick-lag evidence (beyond about 5,000 ticks), not about session gaps | Over-extension of a verified source |
| 23 | Opening gaps (limitations), §6.2 crypto | CME crypto futures 24/7 since 29 May 2026, so no new BTC CME gaps. Added the R10 gate check | classic_levels §1.10 |
| 24 | CE classification row | "is the random-walk ladder" → the ladder plus CE reach at the distance baseline | The study measured baseline reach, not a random-walk ladder |
| 25 | Premium/discount evidence | The BTC and daily cells are *deep* premium | ict_pd §2.6 table |
| 26 | HTF FVG (size) | Storing HTF ATR needs an extra tuple element in the same request | v2 `f_htfFvg` returns no ATR |
| 27 | §6.1 | Added the x1_behavioral crowding result (no era effect on pools; no era prior) | Gap lens now available |
| 28 | §6.3 | The 1m FVG counts were not measured; the 113-148 range is 5m/1H | Unsupported extrapolation |
| 29 | Zone Pine field | Boxes default 50, max 500 | Docs wording |
| 30 | §8.1 Q8 | x1_retail_schools still absent at review time | Status |

### R10.3 E/A/D/C classification check

The classes are consistent with the evidence: ICT names are D, tested claims that fail are C, measured mechanics are A or E. Two were adjusted: IPDA ranges D → "D; C (as magnets)" (tested as magnets, null), and the opening-gap grade (above). I considered and kept:
- "Retracement depth = E, strong": it is geometry, and the race calibration is measured on 8 markets (n 12,148).
- "Cash-open drive = A, moderate": the study's grade, now annotated as one post-hoc sample.
- "Breaker = D, moderate (contradicts as a target)": consistent in sign on 1H across three definitions, with z up to −4.4.

### R10.4 Residual concerns (not fixed; for the architect and Phase 6)

1. **Vendor studies remain second-hand.** The Nordman, Trader Markus and Barot numbers rest on the skeptic B re-fetch. MarketTrace, tradestar, Tradeify, Babayans and the Silver Bullet PF figures are A only. No recommendation rests on them alone, but they appear in several "Existing evidence" fields.
2. **The cash-open drive** is one 60-day, post-hoc sample of four co-moving indices. It is absorbed by the time-of-day surface and is not a separate rule, so the design risk is low. ICT-E14 H2 must run before any text calls it established.
3. **NDX cash gap result (+7.9 pp, z 4.5)** comes from cash-index opens, which session_stats calls unreliable for gap tests. Its direction of bias is unverified. ICT-E12 should use futures or ETF opens.
4. **The GAP lockout exemption** (R10-7) means a large NDOG target can be selected on its birth bar. That matches the evidence design, but a gap target and the DOL label will change at the reopen bar. Check the flicker in the ledger.
5. **The de-duplication width cap** (W_max) is a judgement. The R10 re-run shows the candidate reduction depends on the rule (1.6× vs 2.0×). ICT-E7 must report the sensitivity, as §8.1 Q3 already requires.
6. **All ICT-E experiments are pre-registered but not run.** Every "zero weight" default is the null-consistent choice, not a demonstrated optimum.
7. **R3a-T2 OB overlap** uses v2's OB before its quality gate and mitigation skip, and a pool band plus tolerance of about 0.20·A. The 64-71% figure is definition-dependent.
8. **Sample limits** stand as the author states: CME 1H is 13 months of a bull market; CME 5m is 3 months; GC is excluded; the E3 1H pool is BTC-dominated.
9. **`nordman-algorithms.com` and arxiv.org** are not reachable from this session (arXiv abstracts were read through the research index instead).
