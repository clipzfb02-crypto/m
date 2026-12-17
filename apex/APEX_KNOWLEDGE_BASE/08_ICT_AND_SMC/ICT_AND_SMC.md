# 08 · ICT and Smart Money Concepts: imbalances, blocks, structure vocabulary, premium/discount and time

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 08. Role: knowledge-base writer, ICT and SMC (the imbalance and block family, the
structure vocabulary of both schools, dealing ranges and premium/discount, the draw-on-liquidity doctrine, and ICT
time). Key: `KB08_ict_smc`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` Part III §6 (the ICT concept list and the seven-step rule
per concept), §6.1 (FVG fields), §6.2 (order blocks: "Do not label any random candle before a breakout as an
institutional order block"), §6.3 (premium/discount is "a reference to a selected range, not a universal
mathematical law"), §5 (structure) and §14 (sessions), extending `APEX_ULTIMATE_SPEC.md` §5. Control document:
`00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`. Spec §1.3 sets the rule this document applies throughout: "smart
money", "institutional", "manipulation", "inducement" and "stop hunt" are Level-5 hypotheses and are never stated as
facts.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§9 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH §n, R-n, A-n]**, `apex/APEX_DOL_SPECIFICATION.md` **[DOL §n]**,
`apex/APEX_MATHEMATICS.md` **[MATH F-n]**, and `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]**
(ARCH §20 supersedes the ledger where they differ).

**Companion documents (cross-referenced, not repeated):**
- `07_LIQUIDITY_THEORY/LIQUIDITY_THEORY.md` **[KB07]**: pools (BSL/SSL), equal highs/lows, sweeps and their subtypes,
  reach, path resistance, the Draw Score. ICT's "liquidity" side lives there; this document gives only the ICT
  vocabulary for it (§7).
- `09_WYCKOFF/WYCKOFF.md` **[KB09]**: springs, upthrusts, ranges and supply/demand zones (the Wyckoff and Seiden
  names for several objects below).
- `16_ECONOMETRICS/ECONOMETRICS.md` **[KB16]**: estimation, overlap-aware intervals and multiple-testing practice.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| ∞6 FVG, iFVG, CE, voids, BPR, opening gaps; ∞6.1 the FVG record | §3 |
| ∞6 order block, breaker, mitigation and rejection blocks; ∞6.2 | §4 |
| ∞5 structure (BOS, CHoCH, MSS, displacement, protected/weak, internal/external) in ICT/SMC terms | §5 |
| ∞6.3 premium/discount/equilibrium, dealing ranges, OTE | §6 |
| ∞6 BSL/SSL, EQH/EQL, pools, IRL/ERL, inducement, sweeps, stop runs, Judas (vocabulary); daily bias; PD-array ordering | §7 |
| ∞6 Power of 3, session manipulation; ∞14 killzones, sessions, macros | §8 |
| the provenance and objectivity of the two schools | §2 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 05 …]**, **[atlas 00 §x]**, **[atlas 04 …]** | `apex/MARKET_KNOWLEDGE_BASE/` documents (frozen; cited, never edited). Atlas 05 is the feature-level reference for every ICT/SMC object (definition, mechanism, Pine form, failure modes, ICT-E1…E16). |
| **[E3 H4a]**, **[E7 S13]**, **[E8 B.0]**, **[E11 …]**, **[E16 …]** | Experiment reports in `apex/research/experiments/`, including their R10 red-team sections. |
| **[study: x §n]** | `dev-notes/study/x.final.md` (team lens reports: `ict_pd`, `ict_struct`, `ict_time`, `bias_dol`, `ict_liq`, `smc_impl`, `skeptic`, …). Lenses not present in `dev-notes/study/` are cited as recorded by the atlas. |
| **[I1-chk]**, **[I2-chk]** | This document's own checks in `checks/` (§6 D, §6 G). |
| **L1-L5** | Evidence level, spec §1.3: L1 observed OHLCV/time; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact. |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint. |
| **[search-verified]** | Bibliographic details confirmed by a web search on 2026-12-11 for this document; content not re-read. |
| **[study-verified]**, **[paper-index]**, **[unverified]** | Verification status as recorded by the citing project document (atlas or study). Not re-opened here. |
| **[source-opened 2026-12-17]** | Added by the CR-6 citation pass: the arXiv record or the SSRN abstract page was opened and the title, authors, dates and the abstract's headline numbers read from it. Earlier these items were confirmed through search-engine results only. A preprint stays [PRE]. |

**What this document does not repeat.** Atlas 05 (1,100 lines) holds every object's definition, Pine form,
parameter table and pre-registered experiment; atlas 00 §3.1-§3.2 holds the claim ledgers C1-C7 (ICT) and C1-C4
(SMC). The DOL spec holds the engine's FVG and OB record and lifecycle. This document adds: (i) one A-K treatment per
spec topic; (ii) what E3, E6, E7, E8, E11, E15 and E16 found after or beside the atlas (atlas 05 was written when only
E3 had results); (iii) two checks of my own on the premium/discount readout, one of which halves a headline number
the atlas carries (§6 G); (iv) where the atlas and the engine disagree, and which governs (§9); (v) what is still
unknown (§11).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Is ICT/SMC a testable theory? | Partly. About half of its objects are exact candle rules once one variant is frozen (FVG, iFVG, CE, OB, BOS/CHoCH, sessions, IPDA ranges); the ranking doctrines, "obvious" liquidity, profiles and quarterly theory are close to unfalsifiable; intent claims ("smart money engineered it") are L5 and untestable on OHLCV. | [atlas 00 §3.1-§3.2 objectivity codes O/P/S] |
| 2 | Are FVGs magnets? | No. An FVG near edge is reached like a random price at the same ATR distance: +1.15 pp [−0.79, +3.12] (1h OOS, n 19,519), −1.62 pp [−3.26, −0.11] (5m OOS). Gap "quality" never helps; on CME 1H the gaps the v2 filter *rejects* beat the baseline by +7.0 pp. | [E3 H4a, R10]; [study: ict_pd §0.1-§0.2] |
| 3 | Do FVGs, OBs and iFVGs produce reactions? | Not at the 1-ATR scale: first touch of an FVG wins the gap-direction ±1 ATR race 50.0-52.3%; iFVG retests hold 49.1-50.2% (n ≈ 25,000); order blocks reach −1.8 to +2.4 pp vs random. A +5 pp minute-scale reaction exists in one external study and is not tradeable after costs. | [study: ict_pd §0.3-§0.4]; [atlas 00 §3.1 C3] |
| 4 | Are breakers special? | Yes, in the wrong direction: once left, a breaker is reached 5-9 pp *less* than a random level on 1H (BTC −7.5 pp, z −4.4). The v2 rule reproduces only 11-24% of template breakers. | [study: ict_pd §0.3]; [LEDGER row 83] |
| 5 | Does SMC/ICT structure (BOS, CHoCH, MSS, displacement) give direction? | No. BOS/CHoCH 0/10 follow-through tests; MSS 49.4% (n 4,032); the structure state's hit rate is 2.1-3.7 pp *below* drift; the close rule is better than the wick rule only for stability (21-23 pp fewer false breaks). | [E7 Q2, Q6, S10]; [LEDGER rows 23-29] |
| 6 | Does premium/discount give direction? | No. E7: 0/5 OOS, sign flips with the period. The "IPDA 20-day premium momentum" (+15.2 pp, z 3.3) that atlases 00 and 05 carry is **half a measurement artefact**: re-baselined with the horizon-conditioned race null it is +8.4 pp (z 2.1), between +4.4 and +11.5 under ±25% volatility, and the discount cells turn positive (drift, not momentum). | [E7 Q5]; **[I2-chk]** |
| 7 | What does a premium/discount percentage mean? | With zero drift and no horizon, pos = P(weak extreme first) exactly (gambler's ruin), and it is calibrated on 8 markets (65.3% vs 65.8%, n 12,148). Within H bars it is not: for an 8-ATR range at H = 20, the decided race differs from pos by up to ±18.8 pp and 49-70% of races are undecided. | **[I1-chk]**; [study: ict_struct §0 item 5]; [MATH F-34] |
| 8 | Does the ICT daily bias or the "draw" pick the side? | No better than geometry: the previous-candle rule is right 68.8-76.3% but the nearer-extreme geometry is better by +2.0 to +6.5 pp; where they disagree the rule is right only 31-43%. Destination ≠ direction. | [study: bias_dol §0]; [LEDGER row 159] |
| 9 | Does ICT time (killzones, macros, Silver Bullet, AMD, midnight open) add anything beyond the volatility clock? | Only one effect survives: the US cash-open volatility window (+10.6 to +14.3 pp each year 2023-25, holdout +13.4 [+2.8, +24.0]); it is variance timing (variance ratio ≈ 1), not a directional drive, and 40-55% of its published size was a specification artefact. Macros +0.58 ± 0.48 pp; Silver Bullet +0.19 ± 0.61; midnight open +0.27 ± 1.14; AMD no information beyond the trend regime. | [E8 B.0]; [atlas 05 §E]; Taylor 2026 [PRE, paper-index] |
| 10 | What does the time of day really do? | It moves every level's reach probability together (hour bias of v2's PoT 7.3-8.4 pp); it never re-ranks levels. Bar-open session membership is wrong on 80.2% of 1H NY AM days. | [study: ict_time §0]; [E8 H2b]; [LEDGER rows 123, 125] |

**What APEX should do.**
- **INCLUDE-CORE:** the FVG record of ∞6.1 as a zero-weight candidate and tracker (M07 → M04), void merge, CE as an
  attribute and the delivery point, the protected/weak dealing range as geometry, exact sessions with home time
  zones (M12), close-confirmed BOS/CHoCH as labels (M03).
- **OPTIONAL-OFF:** iFVG (ON in the Classic preset), order blocks, breakers (definition RESEARCH), opening gaps,
  midnight/session opens, IPDA names, killzone HUD label ≤ 1H, MSS reason code, premium/discount display.
- **RESEARCH-ONLY:** breaker definition and prior (ICT-E5), opening-gap fill (ICT-E12), IPDA position under a
  horizon-correct null (§11 Q3), the cash-open window as a model term (E15 D3.3; ARCH A-8 OFF).
- **EXCLUDE:** every PD-array weight, quality as a weight, killzone affinity, macros, Silver Bullet, AMD/Judas as a
  direction rule, PD-array ranking, the P/D side filter, inducement as a term, OTE as a target, and all intent
  wording (L5).

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1): M03 Market Structure (BOS/CHoCH/MSS labels, protected/weak, dealing range), M07 Imbalance
Engine (FVG ≤ 60, OB ≤ 30, iFVG ≤ 10 trackers [ARCH §6.4]), M04 (imbalance targets enter only through M04's insert
API), M12 Session, M13 HTF (HTF FVGs, PD/PW/PM), M17 (zone candidates ranked like any other), M18 (structure state as
context), M19 (setup-family reason codes), M24/M25 (iFVG alerts and boxes in the Classic preset), M26 (lint of L5
words). M21 learns no ICT feature lift (ARCH §10.6).

**Notation** (DOL §2; MATH §A; atlas 05 §0):

| Symbol | Meaning |
|---|---|
| A, A′, A^f | ATR14 of the chart TF; A at the previous close; A^f = max(A, ATR200) (atlas 05 floor) |
| FVG (bullish) | `low_t > high_{t−2}`, zone [high_{t−2}, low_t], knowable at the close of bar t (K@t) |
| CE | consequent encroachment, the zone midpoint (also "mean threshold" for an OB) |
| pos | (C − L)/(H − L) in a dealing range [L, H]; retracement r = 1 − pos (bullish leg) |
| W | range width in ATR; H horizon in bars; σ₁ = 0.625 A per bar (MATH F-28) |
| τ | σ₁²·H/W², the horizon in units of the range's diffusion time (used in §6) |
| pz | zone tag: deep discount < 0.25, discount < 0.475, EQ 0.475-0.525, premium > 0.525, deep premium > 0.75 (atlas 05 §D) |

**Evidence levels for this domain.** L1: the three candles of a gap, the session clock. L2: gap width in ATR, the
range position pos, distance to CE. L3: "FVG formed", "closed through the far edge" (inversion), "BOS by close",
"first touch". L4: "FVG is a target", the daily bias call, the leading draw. L5: "institutional order block", "the
algorithm seeks liquidity", "smart money induced retail", "Judas swing" as intent. Spec ∞6 requires each concept to be
defined, measured, validated, compared with a random level, compared with a trend/volatility baseline, assigned a
weight only if it adds value, and labelled as hypothesis when not validated.

**How evidence is judged.** The shared nulls (atlas 00 §2): N1 distance-matched random level for "price goes to the
zone"; N2 race geometry for "price goes to X before Y" (within H, the three-outcome race of MATH F-34); N9 recurrence
("92-95% of FVGs fill within 500 bars" is what random levels do too); N10 clock-matched and mirror nulls for every
time claim. A claim that only beats "nothing" is not evidence.

---

## 2. Provenance, objectivity and the test problem

### A. Concept
ICT (the "Inner Circle Trader" teaching of M. J. Huddleston) and SMC (its retail derivative, spread mainly through
video courses and open-source chart scripts) describe price as "delivered" by an algorithm between liquidity pools
and imbalances, on a schedule. SMC keeps a subset (BOS/CHoCH, order blocks, FVGs, inducement, strong/weak extremes)
and adds a two-level structure model.

### B. Foundation
- Primary ICT material is unpublished mentorship video and social-media posts; no written canonical text exists, so
  definitions drift between years and transcriptions [PH, unverified]. Atlas 05 froze one definition per object from
  the transcriptions and open-source implementations it read [atlas 05 §9.3].
- The seven ICT claims C1-C7 and four SMC claims C1-C4 are listed, with objectivity codes O (exact once frozen),
  P (parameter choice needed) and S (subjective), in [atlas 00 §3.1-§3.2].
- Independent tests are almost all null: 44 open-source SMC detectors on 496 S&P 500 stocks (2.2 M events) — none
  beats random entry; concepts selected on three years earn −31 bp out of sample against −35 bp for unselected ones
  (Tangirala, SSRN 7483658) [PRE, study-verified via skeptic C23]. A mechanised ICT "2022 model" gives profit factor
  0.74-0.87 on ES/NQ 2014-2026 [study: ict_struct §0 item 1].

### C. Mechanism
What is real underneath: stops and limit orders do cluster at obvious prices (KB07 §2); volatility has a strong
intraday clock (§8); gaps and thin bars exist. What is asserted on top — that an algorithm *seeks* those orders, that a
block marks an institution's position, that a time window is "when the algorithm runs" — has no observable trace in
OHLCV (C7 code S) [atlas 00 §3.1].

### D. Mathematics
Not a mathematical theory. Each object becomes testable only after (i) freezing a candle rule, (ii) fixing what
"works" means (reach within H, a race, a reaction), and (iii) choosing the null. Most published ICT/SMC claims skip
(iii); the resulting raw rates (e.g. "FVGs fill 92-95%") are recurrence, not effect (N9).

### E. Data
OHLCV of the chart TF, an exchange clock with a home time zone, HTF series through `request.security` with `[1]` and
`lookahead_on`. Volume is not needed by any core ICT object.

### F. Implementation
The vocabulary is kept as **zero-weight labels with a per-chart rate** (atlas 00 MTH-14), one frozen variant each
(MTH-12), and every intent word goes through the M26 lint (ARCH L5 banned list: "smart money", "institutional",
"manipulation", "stop hunt", "inducement" as intent, "absorption", "accumulation/distribution") [LEDGER row 223].

### G. Reliability — results
- Crowding: levels behave the same before 2019 and after 2021 (reach, sweep depth, front-running), i.e. the spread
  of ICT/SMC has not changed how levels trade [atlas 00 §3.1 C7, via study x1_behavioral].
- Public SMC code is often leaky: the Python `smartmoneyconcepts` swing function uses future bars (`shift(-L)`); the
  fix (PR #65) was reverted (#73) [study: smc_impl §0.1, as recorded by atlas 00 §3.2].
- Overlap: the same impulse is an FVG, an OB, a pool and a breaker at once; raw objects per price region 1.97-2.07 by
  chaining (1.56-1.65 under the proposed merge rule), 51-53% shared, OB ∩ pool 64-71% [atlas 05 §4.2, R10].

### H. Failure
Stacking ICT and SMC confluence (the same object counted twice); evaluating in hindsight (at any moment many PD arrays
exist, so one always "worked"); public backtests with look-ahead; continuous futures with roll gaps.

### I. Validation
Every concept needs its own ledger family and a pre-registered test (atlas 05 §8.2 ICT-E1…E16; status in §11).

### J. APEX integration
Governs the whole document: labels yes, weights no, L5 wording never. **M26** runs the forbidden-wording grep.

### K. Sources
[atlas 00 §3.1-§3.2, MTH-12, MTH-14]; [atlas 05 §1.3, §4.2, §9]; Tangirala SSRN 7483658 [PRE, study-verified];
[study: skeptic, smc_impl, ict_struct]; [LEDGER row 223].

---

## 3. Fair value gaps and the imbalance family (spec ∞6, ∞6.1)

### A. Concept
A fair value gap (FVG; ICT "BISI"/"SIBI") is the price range a fast middle candle leaves untraded between candle 1
and candle 3. ICT treats it as an "inefficiency" price must "rebalance". Relatives: consequent encroachment (CE, the
midpoint), the liquidity void (a run of same-direction FVGs), the balanced price range (BPR, overlap of opposite
FVGs), the HTF FVG, opening gaps (NDOG/NWOG: the new-day and new-week opening gaps), and the inversion FVG (iFVG: an
FVG closed through, now treated as the opposite side).

### B. Foundation
[PH] for the concept. The academic analogue is gap-fill and price-path memory: no peer-reviewed work found supports
an FVG-specific attraction. Vendor and preprint tests (all [unverified] or second-hand): FVGs return 73.0% vs 72.9%
for random levels (38,114 vs 380,599 events) [study: skeptic C5, re-fetched by its researcher B]; a minute-scale
reaction of about +5 pp with no tradeable edge (Barot, SSRN 7148099) [PRE, study-verified].

### C. Mechanism
A thin bar range is a region where little volume traded; on return, fewer resting orders sit inside it than in a
congested region, so price may cross it quickly — a *path* property, not attraction. The opposite case (an untouched
opposing gap slowing price) is the path-resistance question of KB07 §8.

### D. Mathematics
- Bullish FVG at t: `low_t > high_{t−2}`; gap g = low_t − high_{t−2} ≥ 0.15·A_t; zone [high_{t−2}, low_t]; CE =
  midpoint [DOL §3.1 T9].
- Clutter filter: v2 quality q ≥ 0.45 (MATH F-11b; ARCH R-10) — a display gate only.
- Void merge: same kind; the earlier FVG extended at t−1, untouched and live; union of bounds; first key kept;
  `nMerged` += 1 [ARCH R-12].
- Inversion: a strict close beyond the far edge; it wins over mitigation; iFVG dropped on a close back through, on
  more than 2 closes inside, or at age 500 [ARCH R-12].
- Delivery: a zone is consumed when fill ≥ δ = 0.5 (CE), else partially consumed with a crop [ARCH R-6; DOL Z1-Z6].
- Opening gap: NDOG/NWOG ≥ 0.10·PDR, target = full fill [LEDGER row 50].

### E. Data
Confirmed OHLC; HTF bars for HTF FVGs (with `[1]`); session break and roll guards — a gap across a session break or a
contract roll is not an FVG [atlas 05 #5].

### F. Implementation
M07 detects and tracks; FVG near edges are inserted into M04 as type T9 candidates with weight 0; CE is an attribute
and the delivery point; HTF FVGs are `Liq` only, never in `imFvg` [ARCH R-12]. The ∞6.1 record (formation time and
ATR, bounds, midpoint, first approach, partial/full mitigation, invalidation, age) is kept; reaction, width-quality,
displacement and trend fields are research fields, never weights.

### G. Reliability — results
- **Reach (E3 H4a, pre-registered):** all FVGs +1.15 pp [−0.79, +3.12] (1h OOS, n 19,519), isolated +1.36 [−0.59,
  +3.19]; 5m −1.62 [−3.26, −0.11], isolated −1.69 [−3.38, −0.11]; in-sample −1.94 / −0.89. "Not supported" [E3 B.0,
  table at H4a]. L4.
- **Engine-method replication:** near edge +0.4 pp (CME 1H, n 1,756), −0.6 (5m, n 4,950), −1.6 (BTC 1H, n 3,337),
  −2.9 (daily, n 935); 4H FVGs on the 1H chart +1.6 (CME, n.s.) and −2.8 pp (BTC, z −2.3) [study: ict_pd §0.1].
- **Quality is not a target signal:** CME 1H rejected FVGs (q < 0.45) +7.0 pp (z 3.3), accepted −1.8 pp; BTC top
  displacement tercile −5.5 pp (z −3.8); quality never positive [study: ict_pd §0.2]. Raw "large gaps fill less" is
  distance.
- **Reaction:** first touch, gap-direction ±1 ATR race 50.0% (CME 1H, n 4,283), 50.0% (5m, n 12,717), 52.0% (BTC),
  52.3% (daily); disrespect bars 50.5-51.2%; first FVG after 09:30 wins 41% of 244 races [study: ict_pd §0.4].
- **iFVG:** first retest holds 49.1-50.2% (n ≈ 25,000) [study: ict_pd §0.4]; the v2 rule forms 130-158 iFVGs per
  1,000 bars, so an alert every 4-8 bars; a displacement filter cuts this 4-5× [study: smc_impl §0.4, via atlas 00
  §3.2].
- **Voids:** 15-22% of FVGs occur in runs; no edge either way [atlas 05 #6].
- **Opening gaps:** median NDOG 0.12 ATR fills 96.2% within 24 bars vs 95.5% clock baseline (pure distance); large
  index-futures gaps fill more, +7.4 pp (z 2.2, n 188); BTC weekend gaps fill 43.5% vs 78.3% for the mirror level
  (they continue); the S&P cash "barrier" result was withdrawn by its source [study: ict_pd §0.6; atlas 05 #12, R10].
- **Opposing FVGs as path barrier:** −0.105 logit per FVG pooled 1h, carried by BTC; CME +0.053 (p 0.36) [E3 H4b; KB07
  §8].
- **Still unknown:** whether the large-opening-gap effect replicates (ICT-E12, one sample, z 2.2); CE vs full-fill
  delivery is uncalibrated for zones (KB07 §13 Q6).

### H. Failure
Counting each FVG of a void as a separate target; FVGs across session breaks or roll days; using quality as a weight
(it is anti-correlated on CME 1H); alert floods from undisplaced iFVGs; hindsight "it filled eventually" (N9).

### I. Validation
ICT-E1 (reach) is answered by E3 H4a; ICT-E2 (reaction vs placebo zones), ICT-E3 (size tercile), ICT-E6 (iFVG with
displacement gate), ICT-E12 (gaps vs both baselines) are not run. Pass criteria in atlas 05 §8.2.

### J. APEX integration
**M07** (detect, track, merge, invert), **M04** (T9 candidates, weight 0), **M17** (ranked by distance like any level),
**M25** (Classic preset: dark-green iFVG boxes), **M24** (iFVG alert OPTIONAL-OFF). Rows 45-46, 77-81 [LEDGER]. No
FVG term enters any score.

### K. Sources
[DOL §3.1 T9]; [ARCH R-6, R-10, R-12]; [E3 H4a, H4b, R10]; [study: ict_pd §0.1-§0.6]; [atlas 05 §B, #5-#12, R10];
Barot SSRN 7148099 [PRE, study-verified]; Nordman Algorithms FVG/OB studies [PH, vendor, re-fetched by study B].

---

## 4. Order blocks, breakers, mitigation, rejection and propulsion blocks (spec ∞6.2)

### A. Concept
An order block (OB) is the last opposing candle before a displacement leg that breaks structure; ICT says
institutions left orders there and price returns to "mitigate" them. A breaker is a failed OB: the leg away from it
took an old extreme, then price closed back through it, so it "flips". Mitigation, rejection and propulsion blocks are
further named candles (P-coded: conventions disagree). Seiden's supply/demand zones are the same object under another
school's name [KB09 §9].

### B. Foundation
[PH] only. Spec ∞6.2 forbids calling a candle "institutional"; the variant must be stated (ICT last-opposing candle vs
SMC leg-extreme candle) [atlas 00 §3.2].

### C. Mechanism
None observable beyond the fact that the OB sits at the origin of a displacement leg — so it co-locates with a swing
extreme (a pool) 64-71% of the time [atlas 05 §4.2]. Any reach or reaction it shows is the pool's or the distance's.

### D. Mathematics
- OB (v2 variant): last opposite-colour candle at the leg extreme before a close-confirmed BOS; zone = its range or
  body; MT = midpoint [atlas 05 "Order block"].
- Breaker (ICT template): zig-zag C-D-E, the leg leaving the block takes the old extreme, then a close through D. The
  v2 gate tests the OB's *own origin* sweep instead [study: ict_pd §0.3].

### E. Data
OHLC; structure events from M03 (BOS by close).

### F. Implementation
OB and breaker as `KD_OB_*` T11 candidates, OFF by default, weight 0; `RC_BREAKER` reason code; breaker definition
RESEARCH [DOL §3.1 T11]. Mitigation/rejection/BPR/OTE/CE as signals: EXCLUDE; CE survives as an attribute [LEDGER row
84].

### G. Reliability — results
- OB reach −1.8 to +2.4 pp vs random; vendor test 73.7% vs 73.7% (n 10,986) [study: ict_pd §0.1; skeptic C8].
- Breakers once left: −7.5 pp (BTC 1H, z −4.4), −4.9 to −8.3 pp (CME 1H), about 0 on 5m; first retest holds about
  50% [study: ict_pd §0.3]. Definition: v2 reproduces 11-24% of template breakers, 57-77% without the gate; 20-39% of
  template breakers are wick-only stop runs the v2 rule cannot see; 77-85% of BOS-OBs become breakers [study: ict_pd
  §0.3; atlas 05 #9].
- Supply/demand zones (10,019 zones, the same object): reach −0.7 to +3.0 pp; continuation zones react better than
  reversal zones (+1.3 to +9.1 pp) — see KB09 §9 [atlas 06 "Supply and demand zones"].
- **Still unknown:** whether any OB variant beats random (ICT-E4 not run); whether the breaker deficit survives a
  corrected definition and a hold-out (ICT-E5 not run).

### H. Failure
Labelling every pre-breakout candle an OB (spec ∞6.2); double counting OB + FVG + pool for one impulse; the v2 breaker
gate (wrong event).

### I. Validation
ICT-E4 (OB variants, Holm), ICT-E5 (breaker prior bounded 0.80-1.00 if the deficit holds OOS).

### J. APEX integration
**M07** (OB ≤ 30 tracker, OFF), **M04** T11 OFF, **M24/M25** optional. Weight 0 everywhere [LEDGER rows 82-84].
A breaker "prior < 1" is **not** in the engine: ARCH §10.6 lets M21 learn no feature lift.

### K. Sources
[DOL §3.1 T11]; [LEDGER rows 47, 82-84]; [study: ict_pd §0.1, §0.3, §1.5, §1.10]; [atlas 05 §C, #9, #11]; [atlas 06
S/D zones]; Nordman Algorithms OB study [PH, vendor, re-fetched by study B].

---

## 5. Structure in ICT/SMC vocabulary: BOS, CHoCH, MSS, displacement, protected and weak (spec ∞5)

### A. Concept
SMC: a break of structure (BOS) continues the trend, a change of character (CHoCH) is the first break against it;
internal (short pivots) and external (swing) structure form a hierarchy; the extreme that defended the last BOS is
"protected" (strong), the other "weak". ICT: a market-structure shift (MSS) is a raid of a swing followed by a close
through the pre-raid swing, with displacement (a large, full-bodied leg, usually leaving an FVG).

### B. Foundation
Dow-theory swing structure [EDU]; the SMC/ICT variants [PH]. The engine's structure rules are specified and tested in
E7 (rule set S1-S17) [E7 §E]. Atlas 04 is the structure reference [atlas 04].

### C. Mechanism
A close beyond a swing extreme is a fact (L3); that it carries information about the next move is the claim. A swing
level is also a pool, so a BOS is a sweep with a close — the reaction question of KB07 §6.

### D. Mathematics
- Pivots: fractal, leftmost-wins tie rule, p = 3 internal, p = 5 swing [LEDGER row 20].
- BOS/CHoCH by **close** beyond the protected reference [LEDGER row 23].
- MSS: raid of a swing, then a close through the pre-run swing within 8 bars [LEDGER row 26; E7 S10].
- Displacement: body ≥ k·A′, body/range ≥ 0.6, two-candle leg [LEDGER row 28].
- Dealing range (ICT): bull [protected low, leg high], bear [leg low, protected high] [E7 S13].

### E. Data
OHLC; HTF structure via `[1]`; no volume.

### F. Implementation
M03 computes and labels; M18 shows the state as context; reason codes only. The structural quality composite of
∞5.4 is EXCLUDED as a score (each component null; a composite would count one null several times) [LEDGER row 29].

### G. Reliability — results [E7]
- 6 of 39 structure tests pass; BOS/CHoCH follow-through 0/10 (OOS −0.07 to +0.08 ATR, every CI includes 0) [E7 Q2].
- Close vs wick: same follow-through; close rule has 21-23 pp fewer 5-bar false breaks and 36-59% fewer flips →
  close rule kept, wick rule EXCLUDED [E7 Q2; LEDGER rows 23-24].
- Structure state: 20-bar hit rate 2.1-3.7 pp **below** the drift baseline (negative in 6/6 markets, IS and OOS);
  swing CHoCH +2.0 pp [−1.6, +5.3] (n 834); swing BOS −2.6 pp [E7 Q6].
- MSS: 49.4% follow-through (n 4,032; random walk 50.3%) [E7 S10; study: ict_struct §0 item 4].
- Displacement: engine rule DENG +0.13 ATR [−0.01, +0.28] (fail); DB2.0 +0.47 ATR (pass, BTC only); R10 size-matched
  +0.17 [−0.11, +0.47] [E7 Q3, R10].
- Failed breaks are the modal outcome (49-58% of close breaks) and exceed the null by +4.8 to +7.7 pp, mostly BTC
  [E7 S8].
- Fractal levels are traded through 2.1-2.4 pp *less* than a random level within 10 bars (F3 48.1% vs 50.3%,
  n 9,038 OOS); R10: carried by BTC [E7 Q1; LEDGER rows 20-21].
- HTF alignment adds nothing: D/4H agreement on the 1H call −1.0 pp [−3.5, +1.6] [E11; LEDGER row 35].
- Direction vote D (structure 0.5) 47.4-52.7% first-side accuracy on 8 markets; picking targets by D loses 3.8-8.3 pp
  [LEDGER row 34; study: bias_dol §0].

### H. Failure
Wick-confirmed breaks (flip-flop in ranges); mismatched internal/external pivot lengths; Pine `ta.pivothigh`'s
"newest equal wins" tie rule (12% of ES 5m pivots, 41% of 6E 1m pivots have an older equal print) [atlas 00 §3.2];
using the structure state as a direction vote (row 34 EXCLUDE).

### I. Validation
E7's pre-registered design (prefix no-lookahead test, sign-flip nulls, chronological split) is the reference. Open:
the BTC-only displacement and failed-break effects need a crypto hold-out.

### J. APEX integration
**M03** (pivots, BOS/CHoCH by close, protected/weak, MSS reason code OPTIONAL-OFF), **M18** (state as CONTEXT-ONLY
"structure"), **M19** (setup-family tags), **M25** (HH/HL/EQH labels). No structure term in any direction or rank.

### K. Sources
[E7 Q1-Q6, S2-S17, R10]; [LEDGER rows 20-35]; [study: ict_struct §0; bias_dol §0]; [atlas 04]; [atlas 00 §3.2].

---

## 6. Dealing range, premium/discount, OTE and retracement (spec ∞6.3)

### A. Concept
ICT splits the current dealing range at equilibrium (EQ, 50%): buy only in discount (below EQ), sell only in premium
(above); the optimal trade entry (OTE) is the 62-79% retracement (sweet spot 70.5%); IPDA "data ranges" are the
20/40/60-trading-day high-low ranges. Spec ∞6.3 requires comparing several range choices and calls the result "a
reference to a selected range, not a universal mathematical law".

### B. Foundation
[PH] for the direction rule and OTE. The relevant academic results point the other way at long scales: nearness to the
52-week high predicts continuation (George & Hwang 2004) [PR, study-verified]; 52-week extremes act as volatility
barriers (Driessen, Lin & Van Hemert 2013) [PR, search-verified in KB07]. No Fibonacci clustering of retracement
depths exists in about 39,000 legs (bump index 0.85-1.11 vs placebo 0.85-1.23) [study: price_action, via atlas 00
§3.1 C4].

### C. Mechanism
Under zero drift, where price sits in a range fixes the odds of which end is hit first: that is geometry, not a
tendency to revert. An ICT range is also defined *after* a leg, so price is inside it by construction.

### D. Mathematics
- pos = (C − L)/(H − L); r = 1 − pos for a bullish leg; OTE: 0.62 ≤ r ≤ 0.79.
- Unbounded horizon, zero drift: P(H first) = pos exactly (optional stopping for a continuous martingale; N2).
- Within H bars (MATH F-34): three outcomes. For a Brownian motion between absorbing barriers at 0 and W, start x,
  per-bar sd σ₁:
  P_top(H) = x/W − Σ_{n≥1} 2(−1)^{n+1}/(nπ) · sin(nπx/W) · exp(−n²π²σ₁²H/(2W²)),
  P_bot by symmetry, P(neither) = 1 − P_top − P_bot. The decided-race probability P_top/(P_top + P_bot) depends on
  τ = σ₁²H/W².
- **[I1-chk]** (`checks/i1_pd_race_geometry.py`, no market data; analytic series plus a Monte Carlo cross-check). Run:
  `cd 08_ICT_AND_SMC/checks && python3 i1_pd_race_geometry.py`. Output (`i1_pd_race_geometry.out.txt`):

  | W (ATR) | pos | H | P(top) | P(bot) | P(neither) | P(top \| decided) − pos |
  |---|---|---|---|---|---|---|
  | 2 | 0.25-0.75 | 20, 60 | = pos | = 1 − pos | 0.000 | 0.000 |
  | 4 | 0.25 | 20 | 0.210 | 0.710 | 0.081 | −0.022 |
  | 8 | 0.25 | 20 | 0.031 | 0.474 | 0.494 | −0.188 (mirror at 0.75: +0.188) |
  | 8 | 0.50 | 20 | 0.152 | 0.152 | 0.695 | 0.000 |
  | 8 | 0.25 | 60 | 0.176 | 0.676 | 0.148 (0.209 at pos 0.5) | −0.043 |

  Rule of thumb from these cells: pos is a usable race probability when τ ≳ 0.4 (bias ≤ 2-4 pp); at τ ≈ 0.12 the
  decided race is biased toward the nearer end by up to 19 pp and half the races do not resolve.
- The same check re-derives atlas 00's N2 example (barriers 3σ up, 9σ down, H = 30): P(up | decided) 0.861 analytic
  (+11.1 pp over the unbounded 0.75); Monte Carlo with checks only at bar ends gives +11.7 pp, with 200 sub-steps
  +11.1 pp — so the atlas's "+11.8 pp simulated" is the bar-end discretisation of the same quantity.

### E. Data
OHLC; HTF daily bars for IPDA ranges (trading day from 18:00 ET on CME); ATR14 for τ.

### F. Implementation
The dealing range [protected, weak] is CORE geometry; the weak extreme is a labelled DOL candidate; the weak-first
readout is geometric [LEDGER row 31]. Premium/discount is display only, weight 0, never direction [LEDGER row 32; DOL
§7.1]. OTE as a target or signal: EXCLUDE [LEDGER row 84]. Any percentage shown next to "premium"/"discount" must be
the F-34 decided-race value with P(neither) beside it whenever τ < 0.4, never pos itself (§9 row 6).

### G. Reliability — results
- **Direction (E7 Q5, return slope on pos − 0.5):** 0/5 OOS; CME OOS reverts (−0.85 to −1.4 per dataset), BTC ≈ 0,
  in-sample momentum; the sign depends on the period [E7 Q5; LEDGER row 32]. The ICT rule scored 49.5% / 49.1%
  [E7 headline].
- **"Bullish bias + discount → up":** 49.5% (n 3,001) [study: ict_struct §0 item 6]. Rejected sweeps on ICT's
  reversal side continued more: +1.7 ± 1.4 pp (1H), +5.1 ± 1.9 (5m) [study: ict_liq §0.3].
- **Weak extreme first (race):** 65.3% observed vs 65.8% predicted (n 12,148, 8 markets) — geometry is calibrated for
  leg-sized ranges [study: ict_struct §0 item 5]. For comparison, the pivot ranges in I2 have median W 5.2 ATR (CME
  1H) and 4.4 ATR (BTC 1H), τ ≫ 0.4.
- **IPDA 20-day position — re-baselined here. [I2-chk]** The study's test (P(20-day high before low) minus pos, CME
  1H and BTC 1H, every 3rd bar, races capped at 400 / 1,500 bars, undecided races dropped) is what atlases 00 and 05
  quote as "premium momentum +15.2 pp (z 3.3)". Because undecided races are dropped and the IPDA range is wide
  (median W = 24.5 ATR on CME 1H, τ ≈ 0.25), pos is the wrong null (see D). `checks/i2_pd_horizon_rebaseline.py`
  rebuilds the study's sample with the study's rules (reproducing its hit rates and edges to 0.1 pp) and adds the
  zero-drift F-34 null per bar. Run: `cd 08_ICT_AND_SMC/checks && python3 -I i2_pd_horizon_rebaseline.py`. Its six
  inputs (the study's CME and BTC 1h files) are pinned by SHA-256 in the script and read from the repository's
  git-ignored `apex/validation/data/raw`, which `apex/validation/fetch_data.sh` rebuilds from pinned commits, or from
  the session scratchpad `$SP/brief/study`, where the first run read them; `checks/i2_build_btc_1h.py` rebuilds the
  BTC file from the pinned Bitstamp source. On 2026-12-17 (CR-7) the check gave byte-identical output from all three
  sources. Output (`i2_pd_horizon_rebaseline.out.txt`), CME 1H
  IPDA20, decided n = 7,950, 5.2% undecided dropped:

  | Zone | n | Hit | Edge vs pos (study null) | Edge vs F-34 null | F-34 edge with σ₁ ×0.8 / ×1.25 |
  |---|---|---|---|---|---|
  | deep discount | 728 | 13.5% | −1.0 pp (z −0.3) | +3.7 pp (z +1.0) | +5.9 / +1.9 |
  | discount | 1,326 | 36.6% | −1.6 (z −0.3) | +2.4 (z +0.4) | +5.3 / +0.5 |
  | premium | 2,240 | 78.6% | **+15.2 (z +3.7)** | **+8.4 (z +2.1)** | +4.4 / +11.5 |
  | deep premium | 3,656 | 93.5% | +5.3 (z +3.2) | −1.5 (z −0.9) | −3.4 / +0.7 |

  Reading: about half of the premium cell is the horizon artefact; deep premium vanishes; discount cells turn
  positive. What is left is an upward shift in a 2025-26 bull sample concentrated in one zone, not a symmetric
  momentum pattern (momentum would make discount negative). The pivot range is unaffected (τ ≈ 5.5, 0.1% undecided;
  edges identical to the study's). BTC IPDA20 (τ ≈ 0.8): every zone positive (+3.1 to +6.9 pp) under either null —
  drift. My z values differ slightly from the study's (+3.7 vs +3.3) because the cluster SE was re-implemented; the
  edges match. Level: L4 for the re-baselined edges; the residual +8.4 pp is a single-period, single-zone result.
- **OTE:** no bump at 62-79% (Fibonacci null above); "W-before-P" race 65.3% vs 65.8% (n 12,148) [study: ict_struct].
- **Still unknown:** whether the residual CME IPDA premium excess survives a drift-matched null and another period
  (§11 Q3).

### H. Failure
Using P/D as a direction filter in trends (price stays in "premium" through a bull trend); quoting pos as a
probability for a wide range and a short horizon (I1); comparing decided-only outcomes with pos (I2); a v2-style
last-pivot range, which contains price on only 69% of bars vs 99% for the ICT leg range [E7 S13].

### I. Validation
ICT-E8 (reaction by pz tag) and ICT-E9 (OTE bump vs placebo bands) are not run. A correct IPDA test must use the F-34
null with the realised σ and a drift-matched (sign-flip or block-shuffled) control (§11 Q3).

### J. APEX integration
**M03** (dealing range [protected, weak], CORE geometry), **M25** (P/D label, display only), **M17** (the weak extreme
as a candidate). Not used for direction anywhere, because E7 Q5 is 0/5 OOS and the IPDA "momentum" is half artefact.

### K. Sources
[E7 Q5, S13]; [LEDGER rows 31-32, 84]; [MATH F-28, F-34]; [study: ict_pd §1.1, §2.6; ict_struct §0; ict_liq §0.3;
price_action]; [atlas 00 §2 N2, §3.1 C4]; [atlas 05 §D]; George & Hwang 2004 [PR, study-verified]; this document's
I1 and I2 checks.

---

## 7. The liquidity vocabulary and the draw: BSL/SSL, inducement, IRL/ERL, daily bias, PD-array ranking

### A. Concept
ICT names the pools above highs and below lows buy-side and sell-side liquidity (BSL/SSL); equal highs/lows are
"relative equal" liquidity; a stop run that fails is a turtle soup or, at the session open, a Judas swing; SMC adds
inducement (IDM: a minor pullback pivot whose sweep "induces" traders before the real move). ICT's draw-on-liquidity
doctrine says price alternates between internal-range liquidity (IRL: FVGs inside the range) and external-range
liquidity (ERL: the range's extremes); the daily bias comes from the previous candle (close through the prior day's
high → that high is taken again); and PD arrays have a ranking (the "PD-array matrix").

### B. Foundation
[PH]. The objects are KB07's (pools, sweeps, subtypes, Draw Score); only the names differ. The daily-bias rule and the
IRL/ERL alternation were tested by the bias_dol and ict_pd lenses.

### C. Mechanism
The real part is order placement beyond obvious prices (KB07 §2). The "draw" is a selection rule; the nearer of two
levels is reached first more often by geometry alone.

### D. Mathematics
- Nearest-pair race: P(near first) = d_far/(d_near + d_far) under zero drift (N2); within H use F-34.
- Daily bias (ICT): close_{D−1} > PDH_{D−2} → PDH_{D−1} next (mirror for lows); CRT ("candle range theory") variants
  [study: bias_dol §0].
- Inducement: the internal pivot inside the leg toward the zone [atlas 05 "Inducement"; KB07 §3 internal pivots].

### E. Data
OHLC, prior-day/week extremes via HTF `[1]`.

### F. Implementation
Pools, equal-high attributes and sweep labels: KB07 §3-§6 (M04-M06). IRL/ERL: research-only label [LEDGER row 48].
Inducement as a density term: EXCLUDE; only the L3 geometry ("internal pool swept") survives [LEDGER row 86]. Daily
bias table: OFF by default, ON in the Classic preset, no direction feed [ARCH §13.1]. PD-array ranking and the
confluence pillar: EXCLUDE, the count survives as a reason code [LEDGER row 60].

### G. Reliability — results
- **Daily bias:** right 68.8-76.3%, but the nearer-extreme geometry is better by +2.0 to +6.5 pp on 12 of 13
  datasets; where rule and geometry disagree, the rule is right 31-43%; CRT 39-48% = null; "closed above PDH → PDH
  next" 69-76% vs a shuffle null 68-76% [study: bias_dol §0; atlas 00 §3.1 C6].
- **Draw = destination, not direction:** toward-nearest travel 49.4-53.0%; nearer wins 66-70% (within 2 pp of
  geometry); E2 C3 DOL_DIR 0 PASS [E3 H1b; E8 P1c; LEDGER row 159].
- **IRL→ERL alternation:** after a rejecting raid, the nearest internal FVG is reached −2.0 to +3.2 pp vs baseline
  (ordinary bars −1.1 to +0.4); after an FVG is respected, the nearest old high/low −1.4 to +1.2 (ordinary −1.7 to
  +0.6) [study: ict_pd §0.5].
- **Inducement:** lift −0.231 logit (t −2.9, 5m) vs +0.112 (1H); the v2 inducement density is ≥ 2/3 on 86-98% of bars
  (a constant) [atlas 05 "Inducement"; atlas 06 WYK-1].
- **Sweep → reversal (turtle soup/Judas):** 0 of 42 subtype tests; rejects lean continuation [KB07 §6].
- **Confluence:** type and hierarchy add nothing OOS [E3 H6; LEDGER row 60]; level type 0/33 Holm [E8 P1a].
- **Still unknown:** EQ strength (KB07 §13 Q1, C-19).

### H. Failure
"The outermost pool is the draw" against first-passage geometry (inner pools are taken first by construction)
[atlas 00 §3.1 K6]; reading a sweep as a reversal; stacking ICT and SMC labels for one level.

### I. Validation
ICT-E7 (region confluence), ICT-E10 (IDM-swept reaction) not run. The bias test design is bias_dol's (geometry as the
competitor, not a coin).

### J. APEX integration
**M04-M06, M17** via KB07; **M25** names (BSL/SSL, "EQH") as labels; bias table OFF (Classic ON). Not used for
direction, because the geometry beats the rule on its own called cases.

### K. Sources
[study: bias_dol §0; ict_pd §0.5; ict_liq]; [E3 H1b, H6]; [E8 P1a, P1c]; [LEDGER rows 48, 60, 86, 159]; [atlas 00
§3.1 C1, C6, K6]; [atlas 05 §D]; [KB07 §2-§9].

---

## 8. ICT time: killzones, sessions, macros, Silver Bullet, Power of 3, opens, IPDA (spec ∞6, ∞14)

### A. Concept
ICT says the algorithm delivers price on a schedule: killzones (Asian 20:00-22:00 in the original, London 02:00-05:00,
NY AM 07:00-10:00 ET with index variants 08:30-11:00 and 09:30-11:00, London close 10:00-12:00 [atlas 05
"Killzones"]), 20-30-minute "macros", the Silver Bullet hours (03:00-04:00, 10:00-11:00, 14:00-15:00 ET),
the Power of 3 / AMD cycle (accumulation, a manipulation leg against the move — the Judas swing — then distribution),
the midnight open as the day's "true open", IPDA 20/40/60-day ranges, quarterly theory and weekday profiles.

### B. Foundation
The measurable core is the intraday volatility clock: returns r_t = σ_day·s(τ_t)·z_t with a deterministic periodic
factor (Andersen & Bollerslev 1997/98; Engle & Sokalska 2012; Dacorogna et al. 1993) [PR, study-verified]. First
half-hour momentum in SPY (Gao, Han, Li & Zhou 2018) [PR, study-verified]. AMD was tested directly on NQ (Taylor
2026, arXiv 2610.35887) [PRE, paper-index]. Arcsine law for the timing of extremes [EDU].

### C. Mechanism
Participation concentrates at exchange opens, fixes and releases; volatility, not direction, follows. Killzones are
coarse, unlearned approximations of s(τ). A window "raids liquidity" more often only because more variance falls in
it (N10).

### D. Mathematics
- Arcsine null for the weekday of the weekly extreme: P(max in [a, b]) = (2/π)[asin√(b/T) − asin√(a/T)] → Mon 29.5%,
  Tue 14.1%, Wed 12.8%, Thu 14.1%, Fri 29.5% [study: ict_time §1.15].
- "Red first hour → red day" 66.2% = 0.5 + asin(ρ)/π with ρ ≈ 0.45-0.49 (overlap arithmetic) [study: ict_time E23].
- Session membership is exact iff both session boundaries are bar boundaries [E8 H2a].

### E. Data
Bar timestamps with the exchange's home IANA zone, daily DST re-evaluation; 1-minute data for any window claim.

### F. Implementation
M12 session templates in home zones, an exactness test with an intrabar fallback and an "approximate" flag (rows 122-
123 CORE); killzone affinity and off-killzone hysteresis removed (row 124 EXCLUDE); killzone HUD label ≤ 1H
OPTIONAL-OFF; an "open volatility window" note on index futures 09:20-10:00 ET, descriptive, no bias arrow [ARCH §13.1
Detailed view; LEDGER row 126]; midnight/session opens as display anchors OPTIONAL-OFF (row 51); the clock term in the
reach level is CORE-provisional in the ledger but OFF in ARCH (A-8), with the K4 gate's session clause (e′) guarding
the label.

### G. Reliability — results
- **Clock:** v2's PoT is biased by hour (07:00 observed 68.3% vs predicted 52.4%; 11:00 42.1% vs 52.3%); mean
  absolute hour bias 7.3 pp (5m H30) and 8.4 pp (1H H12); a time-of-day surface improves Brier by +2.2% to +3.75%
  (1H H12 +3.75%) and helps all six symbols [study: ict_time §0, §2.2]. E3: 5m session ΔBrier +55.7e-4, the only
  secondary result to survive every R10 correction [LEDGER row 125]. It shifts all levels together; it never
  re-ranks [KB07 §7].
- **Sessions:** bar-open membership wrong on 80.2% of 764 1H NY AM days; London/Tokyo steps follow home clocks; an
  ET-fixed London window differs on 83% of mismatch-week days [E8 H2b-H2d].
- **Killzone pool take rates:** within ±3 pp of a clock-matched null on 7 markets; exception: after the first break
  of the Asia range, the other side is taken +3.5 to +6.2 pp more on ES/NQ/YM/RTY, not CL/EURUSD/BTC [study:
  ict_time §1.7, via atlas 05].
- **Cash-open window:** +13.8, +10.6, +14.3 pp in 2023/24/25 (NQ 1m), causal clock +14.4/+10.7/+14.1, holdout
  2026-04 +13.4 [+2.8, +24.0]; variance ratio ≈ 1 (no drive); 40-55% of the published size was a near-side-only
  artefact, +6 to +8 pp under an exact two-barrier null; CL +7.7 (Holm 0.11), GC +7.2 (Holm 0.25) inconclusive
  [E8 H3a-H3e]. The 09:50 macro's +6.1 pp is this same window [atlas 05 "Macros"]. As a trade it does not survive:
  none of 14 OHLCV intraday-momentum families on MNQ 2021-25 passes walk-forward criteria after costs (Mesfin 2026)
  [PRE, paper-index, as recorded by atlas 05].
- **Macros** +0.58 ± 0.48 pp (61,244 windows); **Silver Bullet** +0.19 ± 0.61; public mechanical tests PF 0.66-0.94,
  0 of 10 variants profitable [study: ict_time §1.5; trade_mgmt, via atlas 05]. Across 605 setup × session/regime
  cells, no positive session effect replicates from development to test [E16 B.10].
- **AMD/Power of 3:** NQ 15m 2022-2026, N = 484 signal days: with the daily trend 62-71% correct, against it 25-30%;
  "no directional information beyond the daily trend regime"; 57% of targets delivered before the 09:40 entry
  window [Taylor 2026, PRE, paper-index].
- **Midnight open:** +0.27 ± 1.14 pp vs neighbouring hourly opens (1,412 instrument-days); 1-minute exact +0.35 ± 2.6
  (256 days); raw revisit rates rise with recency [study: ict_time §1.3].
- **IPDA ranges:** 20/60-day extremes reached at baseline (+0.21 / +0.72 and +0.43 / +0.30 pp at 5 days); quarterly
  opens reached *less* (−4.1 pp, z −3.2) [study: ict_time §1.11]. IPDA position: §6 G (I2).
- **Weekday profiles:** the U-shape equals a day-order shuffle; "weekly low by Tuesday in up weeks" 72-75% vs null
  76-77%; the real weekday effect is volatility (range/ADR Tue 0.90-0.98, Fri 1.08-1.11) [study: ict_time §1.10].
  Quarterly theory has no published validation.
- **Still unknown:** whether the Asia two-sided raid survives a pre-registered test (ICT-E13); finer clock cells on
  1-minute charts.

### H. Failure
Bar-open membership on 1H (the NY AM range wrong most days); fixed-ET London windows across DST mismatch weeks; using a
killzone as a multiplier (double counts the clock, atlas 00 K11); windows starting at 10:00 run into the lunch lull
(46.4% vs 51.9% touch rate on 5m H30) [study: ict_time §1.1].

### I. Validation
ICT-E13 (killzone residual) and ICT-E14 H1 (macros) are not run as pre-registered; ICT-E14 H2 (cash open) is answered
by E8 H3; ICT-E15 (AMD) is answered externally by Taylor 2026 (abstract level); ICT-E16 (midnight open) is answered
descriptively by ict_time.

### J. APEX integration
**M12** (sessions CORE; killzone label OPTIONAL-OFF), **M09/M20** (clock: OFF per ARCH A-8 pending E15 D3.3), **M25**
("open volatility window" note), **M21** clause (e′). Macros, Silver Bullet, AMD, quarterly theory, profiles: not
used, because none beats the clock-matched null [LEDGER rows 88, 124, 127].

### K. Sources
[E8 B.0, H2a-H3e, R10]; [study: ict_time §0-§2]; [atlas 05 §E]; [LEDGER rows 51, 88, 122-128]; [ARCH A-8, W10];
Andersen & Bollerslev 1997/98, Engle & Sokalska 2012, Dacorogna et al. 1993, Gao et al. 2018 [PR, study-verified];
Taylor 2026 arXiv 2610.35887 [PRE, paper-index]; Mesfin 2026 arXiv 2605.04004 [PRE, paper-index].

---

## 9. Definition conflicts (this document's sources vs the engine)

The architecture and the DOL spec govern the engine. Each row states both readings.

| # | Topic | Atlas / study reading | Engine reading (governs) | Note |
|---|---|---|---|---|
| 1 | Breaker | atlas 05 #9: corrected ICT definition (BOS path + stop-run path, de-duplicated), target prior 0.90, own ledger family | DOL §3.1 T11: v2 rule, OFF, weight 0, definition RESEARCH; ARCH §10.6: no learned feature lift | the v2 rule reproduces 11-24% of template breakers |
| 2 | FVG quality | atlas 05 #5 / ict_pd: not a target signal (rejected FVGs +7.0 pp on CME 1H); remove it as a weight | DOL T9 / ARCH R-10: q ≥ 0.45 kept as a clutter filter (display) | agree on "no weight"; the filter hides the better-reached half on CME 1H |
| 3 | Opposing FVG on crypto | atlas 03 F23 / 05: −0.10 logit per zone (cap 2) | DOL §7.3: reason code; crypto weight not built (C-17) | KB07 §11 row 5 |
| 4 | iFVG | atlas 05 #10: displacement-gated, width ≥ 0.25·A^f, 150-bar watch, last 2 per side | ARCH R-12: inversion on a strict close beyond the far edge; dropped on close back, > 2 closes inside, age 500; OPTIONAL-OFF, ON in Classic | no displacement gate in the engine; alert-flood risk (130-158 per 1,000 bars) |
| 5 | Killzones | atlas 05 #4, #14: killzones on charts ≤ 1H, HUD label INCLUDE-OPTIONAL | LEDGER row 124: affinity and hysteresis EXCLUDE, HUD label OPTIONAL-OFF; ARCH: "open volatility window" note | same direction; the engine is stricter |
| 6 | P/D percentage | study ict_struct ICTS-4: show "W1st %" = pos | DOL §7.1: P/D weight 0, display; MATH F-34: within H the race has three outcomes | **[I1-chk]**: pos is exact only for τ ≳ 0.4 or unbounded H; show the F-34 value with P(neither) otherwise |
| 7 | Dealing range | E7 S13 default: ICT leg range [protected, weak] (price inside 99% of bars) | v2 (and LEDGER row 31 "partial"): last pivot high/low (69%) | LEDGER row 31 makes [protected, weak] CORE; the v2 range is superseded |
| 8 | Region width | atlas 05 #1: greedy merge ε 0.10·A, W_max 1.5·A | DOL §3.3, §4: merge 0.10·A at creation, region span 0.75·A from the first member | neither calibrated (ICT-E7) |
| 9 | Clock term | atlas 05 #3: time-of-day surface INCLUDE-CORE in M09/M12/M20/M21 | LEDGER row 125: CORE-provisional for the level; ARCH A-8: OFF, gate clause (e′) guards the label | ARCH governs |
| 10 | Cash-open drive | atlas 05: "one sample", directional drive | E8: replicated 3 years + holdout, variance timing; LEDGER row 126 label "open volatility window", no arrow | the atlas text predates E8 |
| 11 | IPDA position | atlas 00 §3.1 C4, atlas 05 IPDA: "premium momentum +15.2 pp (z 3.3)" | not used by the engine | **[I2-chk]**: +8.4 pp (z 2.1) under the horizon-correct null; deep premium −1.5; not momentum |
| 12 | Zone delivery | ICT: CE is partial, "full fill" delivers; atlas 05 #7 Touch/CE/Full readout | ARCH R-6, DOL Z1-Z6: delivered at fill ≥ 0.5 (CE), δ fixed | label wording must say "delivered to CE" |

---

## 10. Conclusions for APEX

| Item | Decision | Module | Why |
|---|---|---|---|
| FVG record, void merge, CE attribute, inversion tracking | INCLUDE-CORE (bookkeeping, weight 0) | M07, M04 | ∞6.1 record; reach = random level |
| Dealing range [protected, weak], weak extreme as candidate | INCLUDE-CORE (geometry) | M03, M17 | calibrated race geometry |
| BOS/CHoCH by close, HH/HL/EQH labels | INCLUDE (labels, CONTEXT-ONLY) | M03, M25 | stability, not direction |
| Exact sessions, home zones, exactness flag | INCLUDE-CORE | M12 | 80.2% bar-open error on 1H |
| iFVG, OB, breaker, opening gaps, opens, IPDA names, killzone label, MSS code, P/D display, bias table | OPTIONAL-OFF (Classic preset turns some ON) | M07, M12, M25 | user's look; no evidence weight |
| Breaker definition/prior, opening-gap fill, IPDA under F-34, clock term | RESEARCH-ONLY | — | ICT-E5, ICT-E12, §11 Q3, E15 D3.3 |
| PD-array weights, quality weight, ranking, confluence pillar, P/D filter, OTE target, inducement term, killzone affinity, macros, Silver Bullet, AMD/Judas rule, profiles | EXCLUDE | — | nulls above |
| "Institutional", "smart money", "manipulation", "induced", "algorithm seeks" | EXCLUDE (wording) | M26 lint | L5 |

---

## 11. Open questions

1. **Breaker deficit (ICT-E5).** Does the −5 to −9 pp 1H reach deficit survive the corrected definition and a
   hold-out, and is it more than the "level holds slightly" effect of KB07 §13 Q4?
2. **Large opening gaps (ICT-E12).** +7.4 pp (z 2.2, n 188) on one sample of index futures: replicate against both
   the clock baseline and a mirror level.
3. **IPDA position after I2.** Is the residual +8.4 pp in the CME 1H premium cell more than period drift? A proper
   test: F-34 null with realised (not ATR-implied) σ, plus a sign-flip or block-shuffled drift control, on NQ
   2022-2025 1H.
4. **Readout policy for P/D.** Which τ threshold should switch the display from pos to the F-34 three-outcome value?
   I1 suggests 0.4; the choice is a UI ruling.
5. **iFVG displacement gate.** The engine has none; does a gate change anything besides alert count (ICT-E6)?
6. **Asia two-sided raid** (+3.5 to +6.2 pp, index futures only): a pre-registered ICT-E13 cell.
7. **BTC-only structure effects** (DB2.0 displacement, failed-break excess, fractal hold): crypto hold-out needed.
8. **Zone delivery point.** CE vs full fill for FVG zones is uncalibrated (KB07 §13 Q6).

**Status of the atlas 05 pre-registered experiments.**

| ID | Status |
|---|---|
| ICT-E1 (FVG reach) | answered by E3 H4a: not supported |
| ICT-E2, E3, E4, E5, E6, E7, E8, E9, E10, E11, E12 | not run |
| ICT-E13 (killzone residual) | not run as pre-registered; study ict_time descriptive |
| ICT-E14 H1 (macros) / H2 (cash open) | H1 descriptive only; H2 answered by E8 H3 (variance timing) |
| ICT-E15 (AMD) | answered externally at abstract level (Taylor 2026) |
| ICT-E16 (midnight open) | descriptive only (ict_time §1.3) |

---

## 12. Sources

**Peer-reviewed [PR]**
- George, T. J. & Hwang, C.-Y. (2004). The 52-week high and momentum investing. *Journal of Finance* 59(5).
  [study-verified]
- Driessen, J., Lin, T.-C. & Van Hemert, O. (2013). How the 52-week high and low affect option-implied volatilities
  and stock return moments. *Review of Finance* 17(1), 369-401. [search-verified, KB07]
- Andersen, T. G. & Bollerslev, T. (1997, 1998), intraday periodicity of volatility; Engle, R. F. & Sokalska, M. E.
  (2012), intraday volatility forecasting; Dacorogna, M. M. et al. (1993), *JIMF*, business time; Gao, L., Han, Y.,
  Li, S. & Zhou, G. (2018), market intraday momentum, *JFE*. [study-verified, as listed in atlas 05 §9.2]
- Osler, C. L. (2003, 2005) and Kavajecz & Odders-White (2004): stop and limit clustering (see KB07 §14).
  [study-verified]

**Preprints [PRE]**
- Taylor, V. (2026). Evaluating the predictive validity of ICT's accumulation-manipulation-distribution (AMD) model on
  CME E-mini NASDAQ-100 futures. arXiv 2610.35887 (7 September 2026). [paper-index, abstract; source-opened
  2026-12-17: 484 signal days, 15-minute data January 2022 to July 2026]
- Mesfin, M. (2026). Structural limits of OHLCV-based intraday momentum signals in MNQ futures: a systematic
  falsification study. arXiv 2605.04004 (v3, 15 September 2026). [paper-index, abstract; source-opened 2026-12-17: 14
  signal families, 947 days of 5-minute data 2021-2025, none passes all five criteria]
- Tangirala, K. H. (2026). Do Smart Money Concepts predict returns? Evidence from 44 formalised detectors on S&P 500
  daily bars, 2010-2026. SSRN 7483658 (posted 19 September 2026). [study-verified, abstract; source-opened 2026-12-17:
  496 constituents, about 2.2 million events, no detector beats random entry after Benjamini-Hochberg control]
- Barot, D. (2026). Fair value gaps work: until you try to trade them. SSRN 7148099 (posted 3 August 2026).
  [study-verified; source-opened 2026-12-17: about 40,000 gaps on four futures, reaction about 5 pp above random,
  no tradeable edge]

**Official documentation [DOC]**
- TradingView Pine Script v6 reference (local mirror): `time()` is a bar-open test (`concepts/sessions.md`);
  `request.security` with `[1]` and `lookahead_on` (`concepts/repainting.md`); drawing and collection limits.
  [as cited by atlas 05 §9.1 and ARCH]

**Educational [EDU]**
- Arcsine law for the timing of the maximum of a random walk (standard probability; applied in study ict_time §1.15).

**Practitioner hypotheses [PH]** (definitions only; no statistic is taken from them)
- Huddleston, M. J. ("The Inner Circle Trader"): mentorship videos and posts defining FVG, OB, breaker, MSS, OTE,
  premium/discount, killzones, macros, Silver Bullet, Power of 3, IPDA, the PD-array matrix. Primary material not
  opened here; definitions as frozen by atlas 05. [unverified]
- Retail SMC course material and open-source chart scripts (BOS/CHoCH, internal/external structure, inducement,
  strong/weak extremes), as read by study smc_impl. [unverified here]
- Vendor statistics re-fetched by the skeptic study (Nordman Algorithms FVG and OB tests; Trader Markus S&P FVG test).
  [study-verified per atlas 05 §9.2]

**Project sources (primary for every number above)**
- Experiments: `apex/research/experiments/E3_dol_hypotheses.md` (B.0, H1b, H4a-H4b, H6, R10), `E7_structure_rules.md`
  (headline, Q1-Q6, S2-S17, §E, R10), `E8_session_time.md` (B.0, H2a-H3e, R10), `E11_mtf_intermarket.md` (A1-A4 via
  LEDGER row 35), `E16_setups.md` (B.10; B.1 and B.9 via KB07 §6), `E2_signals.md` (C3 via LEDGER row 159).
- Engine: `apex/APEX_ARCHITECTURE.md` (§3.1, §6.4, §10.6, §13.1, A-8, R-6, R-10, R-12, W10);
  `apex/APEX_DOL_SPECIFICATION.md` (§3.1 T9, T11; §7.1; §7.3); `apex/APEX_MATHEMATICS.md` (F-11b, F-28, F-34);
  `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (rows 20-35, 45-51, 60, 77-88, 122-128, 159, 223; C-02, C-17).
- Atlas: `apex/MARKET_KNOWLEDGE_BASE/05_ict_smc.md` (headline, §1-§9, R10), `00_METHODOLOGY_OBJECTIVITY_MATRIX.md`
  (§2, §3.1-§3.2, MTH-12, MTH-14), `04_market_structure.md`, `06_wyckoff.md` (WYK-1, S/D zones).
- Study: `dev-notes/study/ict_pd.final.md` (§0, §1.1, §2.6), `ict_struct.final.md` (§0), `ict_time.final.md` (§0,
  as cited through atlas 05 §E for §1.x items), `bias_dol.final.md` (§0); `ict_liq`, `smc_impl`, `skeptic`,
  `price_action`, `trade_mgmt` as cited through atlas 00/05. The ict_pd E4 script (`e3_gaps_pd.py`, study tools
  folder) was read to reproduce its sample in I2.
- This document's checks: `checks/i1_pd_race_geometry.py` → `checks/i1_pd_race_geometry.out.txt`;
  `checks/i2_pd_horizon_rebaseline.py` → `checks/i2_pd_horizon_rebaseline.out.txt`; `checks/i2_build_btc_1h.py`
  (rebuilds I2's BTC input; data provenance in the I2 docstring).
