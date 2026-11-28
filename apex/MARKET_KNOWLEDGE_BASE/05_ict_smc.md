# 05 · ICT, SMC and Price Imbalance

Author role: R3a · ICT / SMC / price-imbalance specialist. Spec coverage: APEX_ULTIMATE_SPEC §5 in full (FVG, iFVG, order blocks, breaker blocks, mitigation blocks, BPR, liquidity voids, displacement, retracement, premium/discount, OTE, inducement, consequent encroachment, repricing, imbalance mitigation; for every zone: formation, boundaries, confirmation, invalidation, mitigation, age, size in ATR, freshness, reaction, expiry; no double counting of overlapping names). It also covers the ICT time concepts (killzones, macros, Silver Bullet, Power of 3 / AMD, IPDA, midnight open), the ICT/SMC parts of §2.2, and the matching parts of APEX ∞ §6 / §6.1-6.3 and Module 07 (Imbalance Engine). It applies the honesty and testing rules of §13, §15 and §20-§25 throughout. This is a Phase 3 research document. It changes no production code.

**Provenance markers**

| Marker | Meaning |
|---|---|
| [study:key §x] | A number from a combined study report (`scratchpad/brief/study/<key>.final.md`). That report gives the dataset, the sample and whether its researcher B re-checked the source. I opened every report cited this way in this session: ict_pd, ict_time, smc_impl, ict_liq and competitors in full or in the cited sections; ict_struct, skeptic, price_action and calib_ml in the cited sections. |
| [E3] | A number I read in this session from Part B of the team's pre-registered experiment `apex/research/experiments/E3_dol_hypotheses.md`. Part A was frozen before any outcome was computed (SHA-256 `5bec90bb…083b`). Part B applies the frozen pass rules mechanically. I could not confirm whether the R10 red-team re-run has signed it off, so treat E3 as **results, red-team status unconfirmed**. |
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
4. **Overlapping names are the norm, not the exception.** [R3a-T2] At any bar, the live zones and pools within 10 ATR collapse into about **half as many distinct price regions** (raw/merged ratio 1.97-2.07 in four datasets). About **64%** of objects share a region with an object of another family. **64-71% of live order blocks overlap a liquidity-pool band**: the block sits at the leg low, which is itself a swing pool. Counting names as independent confluence would roughly double the apparent evidence. §3.2 and §4 give the de-duplication rule.
5. **The only ICT path claim with support is small.** Each untouched *opposing* FVG between price and a target lowers reach by about 2-3 pp: −2.8 ± 0.8 pp on 1H (n 4,757), negative in 11 of 12 datasets [study:ict_liq §0.4]. E3 replicates the 1H coefficient (−0.105 per FVG, p 0.0014, Holm 0.003) but finds no out-of-sample skill (ΔBrier +0.58e-4 [−3.42, +4.51]) [E3 H4b]. Owned by `03_liquidity_theory.md` F23.
6. **ICT time effects are volatility-clock effects.**
   - Macro windows: +0.58 ± 0.48 pp sweep residual beyond the clock (61,244 windows). Silver Bullet hours: +0.19 ± 0.61 pp [study:ict_time §1.5].
   - Power of 3 / AMD on NQ, N = 484: no directional information beyond the daily trend (with trend 62-71% right, against it 25-30%); 57% of targets delivered before the 09:40 entry [verified: Taylor 2026, arXiv 2610.35887, abstract].
   - The midnight open is not special: +0.27 ± 1.14 pp over neighbouring hourly opens at equal distance (1,412 instrument-days) [study:ict_time §1.3].
   - What is real: the volatility clock (ES 5-minute variance at 09:30 is 4.7× the daily mean, 0.20× at 23:30) and, on equity-index futures only, a US cash-open drive (+10 to +15 pp beyond the clock for 20-minute windows starting 09:20-09:59 ET, one 60-day sample) [study:ict_time §0.1, §1.17]. In E3, time of day is the only ranking factor with large out-of-sample value (5m ΔBrier +55.7e-4, ΔAUC +0.018, Holm p < 1e-4) [E3 H6].
7. **Premium/discount, OTE and inducement add nothing beyond geometry.** The ICT rule "bullish bias + discount → up" scored 49.5% (n 3,001) [study:ict_struct §1.9]. REJECT sweeps on ICT's reversal side *continued* more (+1.7 ± 1.4 pp on 1H; +5.1 ± 1.9 pp on 5m) [study:ict_liq B8]. Fibonacci retracement ratios show no clustering (bump index 0.85-1.11 at Fibonacci ratios vs 0.85-1.23 at placebo ratios, about 39,000 legs) [study:price_action §0.1].

**Design consequence.** APEX keeps a complete, correct, non-repainting zone engine (Module 07). It needs zones for three things: the user's vocabulary and look ("Target: BEFVG"), the candidate set the DOL ranker chooses from, and the one supported path feature. Every zone enters ranking with **zero intrinsic weight**, except breakers (prior < 1) and the opposing-FVG path cost (small negative prior). Each price region is counted **once**. ICT time concepts become **one** quantity: a learned time-of-day volatility surface. Killzone labels are descriptive and optional. Macros, Silver Bullet and AMD are excluded from scoring and can only re-enter through the gated per-chart ledger.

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

**Definitions.** They are v2's: pivots with p = 5 under the Pine tie rule (newest equal wins) [study:smc_impl §1.15]; FVG ≥ 0.15·A_t; displacement as in v2 [v2:L896-904]; OB = v2's BOS-OB candidate **before** its quality gate and mitigation skip; breaker = a BOS-OB later closed through (the gate-free convention); BPR = a new FVG overlapping a live, unfilled opposite FVG; void run = an FVG on the bar after a same-direction FVG; pools = unswept pivots, removed on a strict trade-through. Every zone born more than 500 bars before the end of the data is followed until full fill (FVG), breaker flip (OB) or age 500, so there is no right-censoring.

**T2 (overlap)** samples every 5th bar after warm-up and takes the live objects within 10 ATR of the close: FVGs not yet at CE, OBs not yet at CE or broken, breakers, and pool bands P ± 0.10·A. Intervals within 0.10·A of each other are merged into regions.

---

## 2. Classification table

Grades refer to the concept's predictive claim (reach or reaction) unless stated.

| Concept | Class | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Fair value gap (3-candle) | D (definition); C (as a magnet) | moderate (null on reach); moderate (small/short on reaction) | yes | Reached like a random level at the same distance; reaction ≈ +5 pp at minutes, gone by 1 h. |
| FVG quality / displacement filter | C | moderate (contradicts: quality never positive) | yes | A clutter control only; very large middle candles are reached *less* (BTC −5.5 pp, z −3.8). |
| Consequent encroachment (CE) | D | moderate (null) | yes | A geometric midpoint. P(CE \| touch) 88-92% within 30 bars is the random-walk ladder, not a level effect. |
| Mean threshold (OB 50%) | D | none | yes | Attribute of an OB. No audited statistics. |
| Repricing / imbalance mitigation (fill state) | D (terminology for E mechanics) | strong as description; none as prediction | yes | "Gaps get filled" is recurrence: 92-95% of FVGs are fully filled within 500 bars [R3a-T3]; random levels at 2-5 ATR are touched within 300 bars 68-87% of the time [study:skeptic C25]. |
| Inverse FVG (iFVG) | C | moderate (null) | yes | First retest holds 49.1-50.2% (n ≈ 25,000). |
| Liquidity void (FVG run) | D | moderate (null: runs behave like single FVGs) | yes | 15-22% of FVGs sit in runs [R3a-T1]. Merge them for clean candidates. |
| Balanced price range (BPR) | D | none | yes | 8.4-14.6 per 1,000 bars [R3a-T1]. A sub-region of two FVGs, never a separate candidate. |
| HTF FVG | D; C (as a stronger magnet) | moderate (null) | yes | −2.8 pp (BTC, z −2.3) / +1.6 pp (CME, n.s.) on the 1H chart. |
| Opening gaps (NDOG / NWOG) | D; A (large index gaps) | moderate, mixed | yes | Gaps ≥ 0.5 ATR on index/CL futures fill +7.4 pp beyond a clock-matched baseline (z 2.2, n 188). Small gaps are distance. BTC weekend gaps continue. |
| Volume imbalance, implied FVG, vacuum block | D | none | yes | No statistics; redundant with FVG and gaps. |
| First presented FVG (after 09:30) | C | weak (contradicts) | yes | Gap direction wins 41.2% of 244 races. |
| Order block (last opposing candle) | D; C (institutional intent) | moderate (null on reach); moderate (small/short on reaction) | yes (candle) / no (intent) | 73.7% vs 73.7% random; edge ratio +3.3% at 5 min, negative after costs. |
| Breaker block | D | moderate (contradicts as a target) | yes (variant) | Reached 5-9 pp *less* than random on 1H. 76-82% of BOS-OBs end as breakers within 500 bars [R3a-T1]. |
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
| US cash-open drive (index futures) | A (new, one sample) | moderate | yes | +10 to +15 pp beyond the clock, 09:20-10:00 ET; absent in CL/GC. |
| Killzones (as reach modifiers) | D; C | moderate (null) | yes | Session take rates within ±3 pp of a clock-matched null. |
| Session windows (exact bounds) | E (definition) | strong (the bar-open bug is measured) | yes | 76% of days wrong on 1H with bar-open membership. |
| Algorithmic macros | C | moderate (null) | yes | +0.58 ± 0.48 pp; no volatility bump in the windows. |
| Silver Bullet | C | moderate (negative) | yes | +0.19 ± 0.61 pp window residual; 0/10 variants profitable after costs. |
| Power of 3 / AMD / Judas swing | C | moderate (null beyond trend) | proxy | Trend explains it; 57% of targets delivered before the 09:40 entry. |
| Index Asia two-sided raid | A (small) | weak-moderate | yes | +3.5 to +6.2 pp on ES/NQ/YM/RTY only. A learnable cell, not a rule. |
| IPDA 20/40/60-day ranges | D | moderate (null as magnets) | yes | 20/60-day extremes reached within ±0.8 pp of random. |
| Midnight open | D; C (as a magnet) | moderate (null) | yes | +0.27 ± 1.14 pp over neighbouring opens. |
| Quarterly theory, CBDR/Asian/Flout SD, daily/weekly profiles | C | none (unfalsifiable) / strong-null (weekday = arcsine) | no / yes | Profiles are classifiable only after the fact. |

---
