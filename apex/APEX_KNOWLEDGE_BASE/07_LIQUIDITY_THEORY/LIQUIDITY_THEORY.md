# 07 · Liquidity theory: pools, clustering, lifecycle, sweeps and the draw on liquidity

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 07. Role: knowledge-base writer, liquidity theory (pools, the candidate database,
clustering, the lifecycle, sweeps, reach, path resistance and target selection). Key: `KB07_liquidity`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` Part IV §7-§7.7 (candidate database, data model,
clustering, 14-state lifecycle, attraction hypotheses, path resistance, target selection), extending
`APEX_ULTIMATE_SPEC.md` §4.1-§4.8. Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md` (row "7.4 A
14-state liquidity machine"). Spec §7.5 sets the tone of this document: liquidity is a set of hypotheses about where
price *may* travel, and the engine must not say that liquidity "pulls" price.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§11 lists every
difference): `apex/APEX_DOL_SPECIFICATION.md` **[DOL §n]** for every liquidity definition, `apex/APEX_ARCHITECTURE.md`
**[ARCH §n]**, `apex/APEX_MATHEMATICS.md` **[MATH F-n]**, and `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md`
**[LEDGER row n, C-nn]** (ARCH §20 supersedes the ledger where they differ; the DOL spec is subordinate to ARCH).

**Companion documents (cross-referenced, not repeated):**
- `03_MARKET_MICROSTRUCTURE/MARKET_MICROSTRUCTURE.md` **[KB03]** §11: stop orders as liquidity, cascades and the
  post-sweep volatility burst (the order-level mechanism behind this document).
- `08_ICT_AND_SMC/ICT_AND_SMC.md` **[KB08]**: the ICT/SMC vocabulary for the same objects (BSL/SSL, FVGs, IRL/ERL,
  inducement, daily bias).
- `09_WYCKOFF/WYCKOFF.md` **[KB09]**: range edges, springs and upthrusts (the same probe-and-reclaim event).
- `16_ECONOMETRICS/ECONOMETRICS.md` **[KB16]**: estimation, dependence and multiple-testing practice used by the
  experiments quoted here.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| ∞7.1 candidate types (structural, equal, range, session, daily/weekly/monthly, imbalance, developing) | §3 |
| ∞7.2 candidate data model | §3 F, §4 |
| ∞7.3 clustering, tolerance options, duplicate evidence | §4 |
| ∞7.4 the 14-state lifecycle; U4.5 | §5 |
| U4.6 sweep intelligence; U4.8 destination vs reversal | §6 |
| ∞7.5 attraction hypotheses | §7, §10 |
| ∞7.6 path resistance | §8 |
| ∞7.7 target selection, Draw Score, "do not manufacture exact probability percentages" | §9 |
| the mechanism (why resting orders sit beyond levels) | §2 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 03 Fnn]**, **[atlas 00 §x]**, **[atlas 05 …]** | `apex/MARKET_KNOWLEDGE_BASE/` documents (frozen; cited, never edited). Atlas 03 holds the feature-level detail (definition, mechanism, Pine availability, proxy limits, validation experiment) for F01-F28. |
| **[E3 H1a]**, **[E6 B.2]**, **[E6 D.2]**, **[E7 Q1]**, **[E8 …]**, **[E17 …]** | Experiment reports in `apex/research/experiments/`, including their R10 red-team sections. |
| **[study: x §n]** | `dev-notes/study/x.final.md` (the team lens reports: `ict_liq`, `bias_dol`, `orderflow_micro`, `skeptic`, …). |
| **[L1-chk]** | This document's own check: `checks/l1_reach_geometry.py`, output `checks/l1_reach_geometry.out.txt` (§7 D). |
| **L1-L5** | Evidence level, spec §1.3: L1 observed OHLCV/time; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact. |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint. |
| **[INST]** | Source class: research published by an official institution in its own series (here the Federal Reserve Bank of New York's *Economic Policy Review*). Not an academic refereed journal, so not [PR]; how the institution reviews its articles was not checked. Added by the X13 label audit, 2026-12-17. |
| **[search-verified]** | Bibliographic details confirmed by a web search on 2026-12-11 for this document; content not re-read. |
| **[study-verified]**, **[paper-index]**, **[unverified]** | Verification status as recorded by the citing project document (atlas or study). Not re-opened here. |
| **[publisher-verified 2026-12-17]** | The publisher's own page and full text were opened in the 2026-12-17 citation pass (CR-6/X13); venue, volume, issue, pages and any quoted figure were read there. |

**What this document does not repeat.** Atlas 03 is the feature-level reference for liquidity (F01-F28, the 10-state
machine F18, the 7-class taxonomy F19, the reach backbone F21, the Draw Score F22, the experiments LIQ-E1…E19). The DOL
spec is the engine contract (types, record fields, merge rules, transitions L1-L13 and Z1-Z6, ranking, Draw Score,
reason-code bits). This document adds: (i) one A-K treatment per spec topic; (ii) what E3, E6, E7, E8, E15, E16 and
E17 found after or beside the atlas; (iii) where the atlas and the engine disagree, and which governs (§11); (iv) what
is still unknown (§13).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Is there a real mechanism behind "liquidity pools"? | Yes, as order placement: stop-buys cluster just above round numbers (14.4% of one bank's stop-buys in the 01-10 band above a "00" vs 7.4% in 90-99 below) and crossing a round number accelerates price for 15 minutes to 2 hours; support/resistance levels coincide with limit-order depth. Stops beyond *swing* extremes were not measured directly by any source found. L1 for the order data; L5 for "smart money targets the stops". | Osler 2003, 2005; Kavajecz & Odders-White 2004 [PR, study-verified]; [study: orderflow_micro §0 item 1] |
| 2 | Are pools reached more often than a random price at the same distance? | No. Engine-faithful pools 0.25-4 ATR away: +0.1 ± 0.4 pp (1H, 7 datasets, n 52,762), +0.8 ± 0.6 pp (5m, n 30,887). E17's GENERIC benchmark: the selected pool is touched no more often than an arbitrary level at the same ATR distance (effects of 2-3 pp not excluded). | [study: ict_liq §0.1]; [E17 R10.4]; [DOL §0 item 1] |
| 3 | What does carry information about *which* level is reached within H bars? | Distance in ATR14, concave in ln d. The volatility ratio lvr = ln(ATR14/ATR100) and the time of day move every candidate's level together; they never reorder candidates. | [E3 B.0, B.6, R10.4]; [E8 D.1]; [E15 HEUR2] |
| 4 | Do pool labels (type, hierarchy, EQ, touches, age, stack, confluence, HTF, FVG) add anything? | Nothing detected out of sample: E3 H1/H4a/H5/H6 fail; E8 0 of 33 Holm for level type (per-type effects up to about 5 pp not excluded: 80% power needs 6.5-13.2 pp). EQ is the one open conflict (C-19). | [E3 B.0]; [E8 R10.5 #4]; [LEDGER rows 36-60, C-19] |
| 5 | Do sweep subtypes (wick probe, sweep-and-reclaim, failed breakout, acceptance) predict direction? | No. 0 of 42 subtype × TF × split real-minus-placebo tests pass; every subtype's continuation rate tracks the driftless race geometry of its classification close within about ±5 pp. Rejected sweeps lean slightly to *continuation* on 1H (+1.5 ± 0.7 pp), not reversal. | [E6 B.2, R10.3]; [E3 H2]; [study: ict_liq §0.2]; [E16 B.9] |
| 6 | Which lifecycle parameters does the data support? | Reclaim window N = 3 closes, acceptance K = 3, failed-breakout window M = 11 bars, wick-probe boundary 0.33 ATR (label only), Approaching when the reach prior ≥ 0.5 (fallback d ≤ 0.33·H^0.57 ATR), **no evidence-based expiry**. All bookkeeping; none is a signal. | [E6 D.1, Part E]; [DOL §5.1] |
| 7 | Does a level "go stale"? | Not when the baseline is matched on hour of day: no age from 0 to ≥ 10 trading days (0-2,000 bars) is reached differently from a random level. The only age effect is a +2-3 pp same-bar rejection for levels ≤ 1 day old (5m IS; OOS +1.7 pp, a placebo-draw knife edge), with no directional consequence. Expiry is a resource rule. | [E6 B.6, R10.3]; [C-20] |
| 8 | Does anything in the route between price and a target slow price down? | Only one candidate: untouched opposing FVGs, about −0.1 logit per FVG on BTC 1h; CME 1h +0.053 (p 0.36), 5m −0.028 (p 0.32), no OOS skill. Path resistance is a zero-weight readout. | [E3 H4b + R10]; [C-17]; [DOL §7.3] |
| 9 | Is a Draw Score a probability? | No. In APEX it is a temporal percentile rank of the best target's logit-prior over the last 500 bars, printed "DS n (rank)", never with "%". A "%" appears only as a K4 number after the chart's compound calibration gate passes. | [DOL §9, §10]; [ARCH §8.4, §10.5] |
| 10 | Does the leading destination tell direction? | No. Toward-nearest travel is 49.4-53.0%; the nearer level wins the first-touch race 66-70% of the time, within 2 pp of driftless geometry. Destination ≠ direction ≠ entry. | [E3 H1a, H1b]; [E8 P1c]; [LEDGER row 159] |

**What APEX should do.**
- **INCLUDE-CORE:** the candidate database (12 source families, one immutable key, merge at creation within 0.10·A),
  bounded-span regions as display de-duplication, the 14-state lifecycle with E6's universal parameters, one sweep
  definition (strict trade-through), one event per side per bar, a reach prior that ranks by distance, a Draw Score
  that is a rank, and "%" only behind the K4 gate (M04, M05, M06, M17, M21).
- **RESEARCH-ONLY:** EQ strength (LIQ-E3), crypto opposing-FVG weight (LIQ-E12), post-sweep burst σ_eff (LIQ-E11),
  crypto funding tilt (LIQ-E17), expected-reach objective γ (LIQ-E13), clustering stability across volatility regimes
  (DOL-P1).
- **EXCLUDE:** any reversal or continuation credit from a sweep subtype, touch/age/stack/confluence/hierarchy weights,
  "stale level" penalties, the v2 `liqEvt` direction mapping, and every wording that attributes intent ("hunted",
  "engineered", "smart money"), which is L5.

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1): M04 Liquidity Database, M05 Liquidity Clustering, M06 Liquidity Lifecycle, M07 Imbalance
Engine (only as a target source), M17 DOL Ranking, the DOL-facing parts of M21 Calibration (prior, OE50 level learner,
K4 gate), M24 Alert (DOL classes #8-#12) and M25 Visual (target lines, ghosts). M22's structural stop and M23's
qualified state read the best target but are specified elsewhere.

**Notation** (DOL §2; MATH §A):

| Symbol | Meaning |
|---|---|
| A, Ā | ATR14 and ATR100 (Wilder RMA of TR) of the chart TF; lvr = ln(A/Ā) |
| A′ | A at the previous close (known at the bar open); lifecycle and sweep depths use it |
| P, σ | level price (point level) or near edge (zone), on the tick grid; side +1 above price (buy-side, BSL), −1 below (sell-side, SSL), fixed at confirmation |
| d | abs(P − C_t)/A_t, the distance in ATR (L2); d̃ = clamp(d, 0.25, 6) inside the prior |
| H | horizon in chart bars |
| trade-through | side +1: `high > P`; side −1: `low < P`; equality is a touch, not a hit (DOL §2). The one sweep definition engine-wide |
| touch | `high ≥ P − tick and high ≤ P` (side +1, mirrored) |
| K1-K4, R | typed numbers: score, rank, model estimate, calibrated probability, realised rate (ARCH §7) |

**Evidence levels for this domain.** L1: the printed high, low and time of a level. L2: its distance, age in bars,
penetration in ATR. L3: "confirmed swing high", "trade-through", "closed back inside within 3 closes". L4: the reach
prior, the rank, the Draw Score, the leading destination. L5: "stop hunt", "inducement", "engineered liquidity",
"institutions accumulated", "liquidity attracts price". Level-5 words never appear as facts in the engine's text
(DOL §7.1 wording rule).

**How evidence is judged.** A liquidity claim counts only if it beats the right null (atlas 00 §2): N1, a
distance-matched random level, for "price goes to X"; N2, race geometry, for "price goes to X before Y"; N9 for
"it was eventually hit" (random levels 2/3/5 ATR away are touched within 300 bars 87/81/68% of the time); N10,
clock- and volatility-matched nulls, whenever time of day could explain the result.

---

## 2. Liquidity: what a pool is and why orders rest beyond levels

### A. Concept
A liquidity pool is a price band beyond an obvious reference (a prior high or low, a session extreme, a cluster of
equal highs, a round number) where resting orders are believed to sit: protective stops of traders on the wrong side,
breakout entry stops, and take-profit limits. Buy-side liquidity (BSL) sits above highs; sell-side liquidity (SSL)
below lows. A trade-through "takes" the pool by triggering whatever rests there.

### B. Foundation
- Order-level data (FX, one bank): stop-buys sit just above round numbers and take-profits at them; 9.3% of
  take-profits at exactly "00" against about 1% if uniform; stop-buys 14.4% in the 01-10 band vs 7.4% in 90-99
  (Osler 2003) [PR, study-verified]; L1 in that sample.
- Stop cascades: crossing a round number brings extra movement over 15 minutes to 2 hours (Osler 2005) [PR,
  study-verified].
- Support/resistance named by analysts locates limit-order depth (Kavajecz & Odders-White 2004) [PR, study-verified];
  published S/R levels interrupt intraday trends more often than random levels (60.8% vs 56.2%, Osler 2000, Table 8)
  [INST, publisher-verified 2026-12-17]. Both are evidence of *reaction* and order placement, not of *reach* [study:
  ict_pd §0 item 7].
- Intentional stop triggering exists in regulatory records (UK FCA final notices 2014-15 on FX dealers) [DOC,
  study-verified]. Its frequency is unknown and it cannot be seen on bars: **L5** whenever applied to a chart.
- Practitioner framing: ICT's "draw on liquidity" and SMC's "liquidity grab" [PH]; see KB08.

### C. Mechanism
Triggered stops become market orders into one-sided flow; they fill beyond the trigger and can trigger more (KB03
§11 C). Afterwards liquidity providers return and price can retrace or continue. At bar level this predicts a
short-lived increase in two-sided range, not a direction. Whether price *goes* to the pool is a separate question:
an order sitting at a price does not make that price more likely to be visited (§7).

### D. Mathematics
- Stop band beyond a pool, from rejected sweeps: penetration pen = (high_sweep − P)/A; median 0.23-0.28 ATR, 80th
  percentile 0.51-0.64 ATR on hourly CME/FX/BTC [study: ict_liq §0 item 6], replicating orderflow_micro T1. In % of
  price the median varies ×20 across assets, in ATR ×2.2: normalise by ATR (KB03 §11 G).
- Post-sweep burst ratio (KB03 §11 D): 3-bar two-sided range after a sweep bar / the same on all bars, within
  ATR5/ATR50 deciles: 1.15-1.23 on intraday series, 0.96-0.99 on daily equities.

### E. Data
Order-level stop data are not available to the project or to Pine (DATA_CATALOG; KB03 §1). Everything else in this
document uses OHLCV bars: CME 1h/1m (ES, NQ, YM, RTY, CL; GC 1h excluded as corrupt, GC 1m repaired), NQ 1m
2022-2025, BTC 1h 2016-2025, FX 1m for about 5 weeks (SPEC_RECONCILIATION §data).

### F. Implementation
No order data are modelled. A pool is represented by its price, side, source and lifecycle (§3-§5). Wording: "resting
stops, if any, would have been triggered; this does not identify who traded" [atlas 03 F19].

### G. Reliability — results
- The mechanism (stop clustering near round numbers and S/R) is grade strong at the order level [atlas 00 §3.17].
- Wicks stop **short** of a coarse round number just beyond a pool (−4.2 pp; BTC −4.1 to −7.4 pp by grid) [study:
  ict_liq §0 item 6; orderflow_micro T2d]: round numbers shape the geometry of sweeps, not where price goes.
- The SMC/ICT crowd has not changed how levels behave: reach, sweep depth and front-running are unchanged between
  pre-2019 and post-2021 samples [study: x1_behavioral §0.1, via atlas 00 §3.1].
- **Still unknown:** whether stops cluster beyond *swing* extremes (as opposed to round numbers); no direct
  measurement was found [KB03 §15 item 7].

### H. Failure
Treating "orders rest there" as "price will go there"; inferring intent from a candle; price discovery, where no
unswept pool exists on the trend side (5.0% of 1H bars, 5.8% of 5m, 13.7% of daily bars) [atlas 00 §3.1 failure
regimes].

### I. Validation
Not testable on bars beyond §7's reach tests and §6's reaction tests. A direct test needs exchange order data
(not held).

### J. APEX integration
Conceptual foundation only: no module computes stop density. The wording rule (DOL §7.1) is enforced by the
forbidden-wording lint (M26; atlas 02 §5.1).

### K. Sources
Osler (2000, 2003, 2005); Kavajecz & Odders-White (2004); UK FCA final notices (2014, 2015); [KB03 §11];
[study: ict_liq §0, orderflow_micro §0]; [atlas 00 §3.17]; [atlas 03 §1, F19].

---

## 3. The candidate database: where liquidity candidates come from (spec ∞7.1)

### A. Concept
The candidate set is every price that could be a destination: structural extremes, equal highs/lows, range edges,
session and calendar extremes, imbalance boundaries and (provisionally) developing extremes. Spec ∞7.1 lists the
families; ∞7.2 lists the fields each candidate carries.

### B. Foundation
Practitioner lists (ICT, SMC, classical S/R) [PH]; atlas 03 F01-F13 gives one formal definition per family;
DOL §3.1 fixes the 12 engine types T1-T12 with their knowable bar.

### C. Mechanism
Each family is a reference traders can see, so stops plausibly cluster beyond it (§2). The families differ in
*when* they become knowable (pivot lag, window close, HTF bar close), which is the main source of repaint risk.

### D. Mathematics
- Fractal pivot (T1), leftmost wins: H_i > max(H_{i−p..i−1}) and H_i ≥ max(H_{i+1..i+p}); p = 5 for chart swings,
  knowable at i + p; p = 3 on the context TF for STF/HTF swings (T2) [DOL §3.1; E7 S2].
- Calendar and session extremes (T3-T5): prior completed period's high/low read with `[1]` and `lookahead_on`;
  session extremes final at the close of the chart bar containing the session end, flagged EXACT or APPROX [DOL §3.1;
  E8 D.2].
- Range edge (T6): the E7 S15 NR7-seeded box, inserted at its freeze bar [E7 S15].
- FVG (T9/T10): bullish `low_t > high_{t−2}`, gap ≥ 0.15·A_t, near edge as the price [DOL §3.1; KB08 §3].
- Opening gap (T12): NDOG/NWOG ≥ 0.10·PDR, target the pre-gap close (OFF) [DOL §3.1].
- Equal highs/lows (T7) and clusters (T8) are **not kinds**: an EQ pool is a point pool whose merge count ≥ 1; a
  cluster is an M05 region (§4).

### E. Data
OHLC, `time`, `syminfo.mintick`, the session calendar (M12) and up to seven `request.security` tuples for HTF/STF
levels and session exactness (ARCH §16.1). Session levels need ≤ 15m data or intrabars for exactness (E8 D.2.3).

### F. Implementation
DOL §3.1 table T1-T12 (inserted through M04's merge path, fixed insert order, DOL §3.5); the `Liq` record
(DOL §3.2) carries every ∞7.2 field: key (kind, keyTk, formT), source bits, side, price, top/bottom, original range,
formation and confirmation time, age, touches, region id, ATR and tick distance, source TF, state. Prior sweep count
is per side (a live pool has never been swept: its first trade-through ends it). Developing extremes (state 1) and
provisional pivots (state 2) are shown only in Detailed and are **never candidates** [DOL §3.1; LEDGER row 39].

### G. Reliability — results
Every type has **weight 0**; type is a name and a reason code.

| Family | Result beyond a distance-matched random level | Source |
|---|---|---|
| Prior-day extremes (PDH/PDL) | nearer PD extreme first 72-74% OOS vs a random pair at the same distances 69-76% (min Holm 0.70); on 5m PD levels are reached **less** than the curve (NQL 40.9% vs 46.3%, n 1,369; CME 39.6% vs 48.5%, n 472) | [E3 H1a]; [E8]; [LEDGER row 36] |
| Hierarchy PW > PD > session | fails in both directions; CME 1h OOS: weekly reached 14 pp less than daily at equal distance | [E8 P1b]; [LEDGER rows 37, 128] |
| Level type in general | 0 of 33 Holm (E8); kind, age and freshness slightly **hurt** on 1h (E3 H6) | [E8 D.1]; [E3 H6] |
| Chart swings (fractal) | traded through 2.1-2.4 pp **less** than random within 10 bars (0.9-1.7 pp beyond the sign-flip null); significant on BTC 1h only, CME inside its null band | [E7 Q1 + R10] |
| FVG near edges | +1.4 pp (1h OOS, CI −0.6/+3.2), −1.7 pp (5m OOS, CI −3.4/−0.1) | [E3 H4a] |
| Order blocks | −1.8 to +2.4 pp (study) | [study: ict_pd §0.1]; [LEDGER row 47] |
| Breakers | 4.9-8.3 pp **less** on CME 1H, BTC −7.5 pp | [study: ict_pd §0.3] |
| Large opening gaps (≥ 0.5 ATR, index futures) | fill +7.4 pp (z 2.2, n 188); small gaps are pure distance | [study: ict_pd §0 item 6]; [LEDGER row 50] |
| IPDA 20/40/60-day extremes | ±0.8 pp | [study: classic_levels]; [LEDGER row 49] |

L3 for the definitions; L4 for "type does not matter" (a model statement with power limits: E8 cannot exclude
per-type effects below about 5 pp).

### H. Failure
- Bar-open session membership: on 1H charts the NY AM range is wrong on 80.2% of 764 NQ days [E8 B.0; LEDGER row 40].
- HTF levels read without `[1]` repaint (ARCH §18).
- Roll gaps in unadjusted continuous futures create false levels (GC 1h interleaves two contract months) [E8 A.1].
- Coarse tick grids create exact ties: under a strict pivot rule equal highs produce no pivot at all (3-11% of 1H
  windows, 22-40% on ES/6E 5m) [study: ict_struct §0 item 7].

### I. Validation
Per-type reach against N1 within the engine's band (E3, E8 designs); Phase 6 re-runs per instrument through the
OE50 level learner, which corrects the level, never the order [DOL §10.2].

### J. APEX integration
**M04** (DOL §3; ARCH §8.1). Day-trading defaults: swings, STF/HTF swings, PD, PW, sessions (≤ 1h), range edges, chart
and HTF FVGs ON; PM in Swing style; OR15/30, order blocks, breakers and opening gaps OFF. IRL/ERL, round numbers, IPDA
names and session opens as anchors are not built in v1 [DOL §3.1; LEDGER rows 48-51].

### K. Sources
[DOL §3]; [atlas 03 F01-F13]; [E3 B.0, H1, H4a, H6]; [E7 Q1, S2, S15]; [E8 B.0, D.1-D.2, R10.5]; [study: ict_pd,
ict_struct, classic_levels]; [LEDGER rows 36-56].

---

## 4. Identity, de-duplication and clustering (spec ∞7.2-∞7.3)

### A. Concept
Several sources often name one price (a swing high that is also the prior-day high and an equal high). Spec ∞7.3 asks
for clustering with identifiable members and forbids counting "correlated or duplicate levels as independent
evidence".

### B. Foundation
Atlas 03 F14 (normalised-tolerance clustering) [atlas]; atlas 00 §6 equivalence families F3 (swing-extreme liquidity)
and F4 (equal extremes); v2's `f_findLiq`/`f_mergeAt` and `f_stackSide`; E6 D.1 (merge rate).

### C. Mechanism
Two prints within a small fraction of volatility are the same reference to anyone watching the chart; treating them
as two pools double-counts one stop cluster. Chained (single-linkage) grouping drifts without bound in a trend.

### D. Mathematics
- **Merge at creation:** a new point candidate at x merges into the live candidate j of the same class with the
  smallest gap g = abs(P_j − x) ≤ 0.10·A_t; equal prints raise `eqCount`, outer prints shift the price outward, the key
  (kind, keyTk, formT) never changes [DOL §3.3].
- **Regions (each bar):** per side, sort live candidates by distance; open a region at the nearest; a candidate joins
  while it lies within 0.75·A_t of the region's **first** member (bounded span, no chaining) [DOL §4.2].
- Region attributes: centre, width, members, `nIndep` = distinct formT, source-family diversity (structure / calendar
  / session / range / imbalance), age and touch distribution [DOL §4.3].

### E. Data
Prices on the tick grid, A at creation (merges are permanent) and A_t (regions are rebuilt each bar).

### F. Implementation
M04 merge path (v2 L1183-1230 retained with the immutable key); M05 regions, ≤ 40, O(P log P) per side per bar.
Regions drive reason codes (`RC_REGION_MULTI` when nIndep ≥ 2, `RC_CONFLUENCE` when ≥ 2 families) and the Detailed
list (one line per region). **No number reads region membership** [DOL §4.3].

### G. Reliability — results
- 40.2 / 39.0 / 22.9% of candidates merge at creation (1h / 15m / 5m) [E6 D.1]. The 0.10 tolerance is not calibrated
  [LEDGER row 53]; it equals E7's EQH/EQL tolerance.
- Stack strength ("outermost is the draw", inner × 0.70) as a weight: 1h −1.90 [−4.59, +0.86], 5m +2.11 (Holm 0.088);
  the 1h IS sign is BTC [LEDGER row 58]. Clean-data crowding at 1H is heterogeneous by market (NQ −3.0 to −8.6 pp, BTC
  +2.2 to +8.0 pp); the earlier −6/−10/−29 pp penalty came from a GC file with interleaved contract months [study:
  ict_liq §0 item 5].
- Across ICT/SMC zones and pools, the raw/region ratio is 1.56-1.65 under a bounded merge rule (1.97-2.07 under
  chaining) [atlas 05 R10 re-run]: naive confluence roughly doubles apparent evidence.
- **Still unknown:** stability of the tolerance and span across volatility regimes (spec ∞7.3 "investigate"): NOT RUN,
  pre-registered as DOL-P1 [DOL §4.1, §14].

### H. Failure
Chained grouping in trends; counting a chart FVG and an HTF FVG from one impulse as two formations (a known display
limit, DOL §4.3); tolerances in % of price (depend on price level, not volatility); merges keyed on a mutable `id`
(alerts re-fire after a merge).

### I. Validation
DOL-P1: region count, member churn and merge rate per volatility tercile; the invariant "no two live point
candidates of one class within 0.10·A_conf at creation" is a Debug assert [DOL §5.5 #2].

### J. APEX integration
**M04** (identity, merge), **M05** (regions). Tolerance options of ∞7.3: ATR-scaled adopted; fixed ticks as a floor
only; percentage rejected; hierarchical rejected; single linkage rejected [DOL §4.1].

### K. Sources
[DOL §3.3, §4]; [atlas 03 F14, F17]; [atlas 00 §6]; [atlas 05 R10]; [E6 D.1]; [study: ict_liq §0 item 5];
[LEDGER rows 52-53, 57-60].

---

## 5. The lifecycle: 14 states (spec ∞7.4; U4.5)

### A. Concept
Every candidate moves through a state machine from discovery to removal. Spec ∞7.4 names 14 states: Discovered,
Provisional, Confirmed, Active, Approaching, Touched, Swept, Reclaimed, Rejected, Accepted beyond, Partially consumed,
Consumed, Invalidated, Expired.

### B. Foundation
ULTIMATE §4.5 and atlas 03 F18 used 10 states; E6 Part D mapped them onto the 14 and calibrated every parameter on
21 dataset × TF series (84,580 first trade-throughs, 126,853 matched placebos) [E6 Summary]. Conflict C-15 resolved
to the 14 states, with the 10 names as aliases [LEDGER C-15].

### C. Mechanism
The machine is bookkeeping: it records what price did at a level so that the level is counted once, removed when
spent, and described honestly. E6 tested whether any transition carries behaviour beyond a random price at the same
distance; none does (§6), so every transition is a label.

### D. Mathematics
Parameters (universal on 5m-1h) [E6 D.1; DOL §5.1]:

| Parameter | Value | Measured (1h / 15m / 5m, IS [CI] {OOS}) | Status |
|---|---|---|---|
| Reclaim window N | 3 closes incl. the sweep bar | 3 [3,3] {3} / 3 [3,4] {3} / 3 [3,4] {3}; 83 / 80 / 80% of reclaims within 20 bars happen by the 3rd close | stable; per instrument 3-4 |
| Acceptance K | 3 consecutive closes beyond (= N) | pre-registered Youden-J estimand not identified (rises to the grid edge); exploratory plateau from k = 2-5 | convention |
| Failed-breakout window M | 11 bars after acceptance | 11 [11,12] {12} / 11 [10,13] {11} / 11 [11,12] {11} | bookkeeping |
| Wick-probe boundary p | 0.33·A_w | 0.319 / 0.333 / 0.343 | label only |
| Approaching | reach prior ≥ 0.5; fallback d ≤ 0.33·H^0.57 | d50 = c·H^β, c 0.31-0.36, β 0.55-0.59; √H rejected | derived state |
| Imminent | d ≤ 0.18 | d80(H = 3) | reason code |
| Expiry | none (budget and ejection only) | no robust age effect | resource rule |

Transitions L1-L13 (point levels) and Z1-Z6 (zones, delivery at CE δ = 0.5) are DOL §5.3. Zones enter Active only
after an origin lockout (3 bars and 1·A′ away; HTF zones only the distance clause) [DOL §5.3 Z1].

### E. Data
OHLC on confirmed bars, A′, the M01 GAP and HOLE flags (a data hole invalidates every level confirmed before it
without a dead key, because missing bars may hold a trade-through) [DOL §3.4].

### F. Implementation
M06 on the pool as of t−1 (edge E-5), at E3 of the per-bar order; states 3-6 and 11 live in `lqPool`, 7b and 10 in
`lqWatch` (≤ 32), terminal states remove the object and append one event; first trade-throughs and zone delivery push
the key to a 64-entry dead-keys ring, so a spent level never re-enters [DOL §5.2-§5.5]. "Approaching" is derived by
M17, not stored by M06. No transition writes a score, rank, direction or probability (invariant 4).

### G. Reliability — results [E6 D.2, R10]

| State | Observed share or timing (pooled 1h / 15m / 5m) |
|---|---|
| Rejected (same-bar close back inside) | 50.9 / 48.9 / 48.5% of first trade-throughs; real − placebo +0.5 / +2.2 / +3.1 pp IS, +1.7 / +1.1 / +1.2 OOS |
| Swept, closed beyond | 47.9 / 49.8 / 50.4% |
| Reclaimed at k = 1 / k = 2 | 13.9 / 14.6 / 14.7% and 5.7 / 5.9 / 6.3% |
| Accepted beyond | 28.3 / 29.4 / 29.4%; failure hazard 11.0-13.4% at the first bar after acceptance, 2.9-4.5% by bar 10, equal to the matched placebo (bar-1 excess +0.0 to +1.1 pp, every CI includes 0) |
| Failed breakout (Reclaimed, FB) | 12.9 / 14.8 / 15.1% |
| Consumed (accepted and held) | 15.4 / 14.6 / 14.3% |
| Invalidated by ejection | 0.2-0.5% (1h), 1.8-3.0% (15m), 6.8-7.8% (5m) of candidates |
| Approaching | reach equals the random-level rate within ±2 pp beyond 1 ATR; −2 to −6 pp under 1 ATR at H ≤ 5 |

- N = 3 is pooled; NQL 5m and 6B 5m prefer 4 (68% of the 5m pool is NQL); 3 vs 4 moves reclaim coverage about 3 pp.
- d50/d80 are universal across TFs in 6 of 8 (H, quantile) cells (not d50 at H = 5, which misses by 0.013 ATR, and
  not d80 at H = 20) [E6 Summary item 4, R10.3].
- **Expiry knife edges** [E6 B.6, R10]: 1h age 5-9 days is returned by the pre-registered rule with the side-specific
  baseline (IS −2.7 [−5.2, −0.00] pp; 20 of 30 bootstrap seeds) but not with the pooled baseline, fails the side × hour
  control and is not monotone in age. 15m age 1 day passes every seed and vanishes hour-matched (+0.4 / +1.6 pp). Not
  robust evidence of ageing.
- Zones (state 11, partial consumption) were **not calibrated** by E6 (point levels only) [LEDGER row 73].

### H. Failure
- Evaluating transitions intrabar (repaints); counting k and j in wall-clock bars rather than engine closes; a
  trade-through on a non-engine bar must be tested against the max high since the last engine bar [DOL §5.3; ARCH
  §20.2 R-56].
- Using the lifecycle as evidence (v2 `liqEvt` added ±tier per hit and flipped sign on about 25% of raid bars) [E6
  B.7].
- Levels older than about 2,000 bars (5m ≈ 7 trading days) were not tested; with no age cap the target depends on the
  loaded history [DOL §3.4; ARCH §20.2 R-67].

### I. Validation
Debug invariants (DOL §5.5): one sweep event per pool; no duplicate keys; one event per side per bar; no transition
writes a number; dead keys never re-enter; every live level in states 4-6 untraded since confirmation. Phase 6 BUILD_PLAN
S8 hooks (DOL §15).

### J. APEX integration
**M06** (transitions), **M04** (ejection, trim, segment break), **M17** (Approaching), **M24** alert classes #9-#12
(OFF by default, confirmed flags only), **M25** ghosts and outcome tags. ARCH §6.2 maps the states to the engine.

### K. Sources
[E6 Summary, B.1-B.7, C9-C14, D.1-D.3, Part E, R10.5]; [DOL §5]; [ARCH §6.2]; [atlas 03 F18]; [LEDGER rows 61-76,
C-15, C-20].

---

## 6. Sweeps and the reaction question: destination vs reversal (U4.6, U4.8)

### A. Concept
A sweep is the first trade-through of a pool. The practitioner claim is that the *way* price trades through
(a wick that closes back inside, a reclaim within a few bars, or acceptance beyond) tells whether it will reverse
(a "liquidity grab") or continue (a breakout). ULTIMATE §4.8 requires destination and reversal to be modelled as
separate processes.

### B. Foundation
ICT "turtle soup"/"Judas swing", SMC "liquidity grab", Wyckoff spring/upthrust, Brooks failed breakout, AMT
"look above and fail" [PH]; atlas 00 §6 family F5 shows these are one mechanical event: 92-94% of Wyckoff upthrust
proxies are failed 20-bar breakouts on the same bar, and 63-64% of ICT sweeps are (76-79% within ±2 bars).
Taxonomy: atlas 03 F19 (7 classes); E6 calibrated it.

### C. Mechanism
After a trade-through, triggered stops and new initiative meet returning liquidity. Either can win; the bar's close
records which did on that bar, which moves the starting point of the next race, i.e. its geometry.

### D. Mathematics
- Subtypes [DOL §6.1]: GAP (`open[ts] > P`); WP (closed back within N = 3 closes, max penetration < 0.33·A_w); SR (the
  same with penetration ≥ 0.33·A_w); Accepted (K = 3 closes beyond); FB (accepted, then a close back inside within
  M = 11 bars); AH (accepted and held for 11 bars).
- Outcome geometry at the classification close c [DOL §6.3; E6 A.3]: U = P + 1·A_w (continuation barrier), O = the
  nearest opposite candidate ≥ 0.25·A_w beyond C_c (or P − 3·A_w); driftless geometry
  g = clamp((C_c − O)/(U − O), 0, 1). The race result is an **outcome label**, known only after the fact.
- Intrabar coin flip: P(close back inside | live breach) = 49-51% whenever in the bar the breach came; penetration in
  the breach minute shifts it (< 0.1·A: 54 / 60 / 70%; ≥ 1·A: 36 / 33 / 26% on 1h / 15m / 5m) [E6 B.4].

### E. Data
OHLC on confirmed bars, A_w frozen at ts − 1, the candidate set for O; 1-minute bars for the intrabar timing study
(E6 B.4 used them).

### F. Implementation
M06 labels each first trade-through once (DOL §6.1); aggregates take one event per side per bar (the lowest-ranked
object at t−1 wins; ties by key) [DOL §5.4]. Post-event outcome labels are Detailed-only trackers for ghosts of swept
leading targets, printed next to the geometry, with the tooltip "sweep types carried no information beyond geometry in
testing" [DOL §6.3]. The unconfirmed sweep is an opt-in "…Live" display flag, never in confirmed alerts [DOL §6.4].

### G. Reliability — results
- **E6 (placebo design, pre-registered):** 0 of 42 subtype × TF × split tests pass |Δ| ≥ 2 pp with Holm p < 0.05 OOS
  and the same sign IS. Nearest miss 15m WP OOS +4.6 pp (family Holm 0.084) on the most favourable of 11 placebo
  draws; over the 10 alternative draws +2.3 to +4.0 pp, best Holm 0.193. WP = SR behaviourally [E6 B.2, R10.3]. L4.
- **E3 H2:** confirmed reclaim reversal edge +1.2 pp on 1h OOS [+0.2, +2.3] but −1.0 pp on 5m [−1.9, −0.2]; the raw
  gap (30% vs 19%) is entirely geometry; reclaim + MSS 66.9% "reversal" vs 68.7% geometry [E3 B.0, H2; atlas 03 F19].
- **Direction of the lean:** rejected sweeps continue slightly *more* (1H +1.5 ± 0.7 pp, n 5,899; 5m +0.6 ± 0.9);
  holds against the HTF trend reverse slightly more (−2.3 ± 1.6 pp, n 381) [study: ict_liq §0.2, §1.8;
  ict_struct §0 item 3]. Signs differ by market (NQ +4.9, GC +6.1, ES −4.6 pp).
- **E16 B.9:** against geometry-matched random entries neither a held raid nor a rejected raid has an edge; fading a
  held raid is negative in 5 of 6 cells (one CI excludes 0) [E16 B.9].
- **Mechanised sweep setups:** E16 RV_SWEEP (sweep below live SSL, close back above, stop beyond the sweep) is DROP on
  every TF; net R per trade negative in most instrument cells [E16 B.1, T.1, T.2].
- Absorbed sweeps with true taker flow (BTC 1h, |Δ| > 0.1·V) lean continuation (+4.7 ± 2.2 pp) [KB03 §0 item 4].
- **Still unknown:** the 15m WP and 5m age-0 reaction cells are placebo-draw knife edges; whether either replicates on
  new data.

### H. Failure
Mapping a subtype to a direction (v2 `liqEvt` REJECT = −1); treating a 1-tick poke as a full sweep; using a HOLD
threshold that depends on a display input (v2 `lv.top`) [atlas 03 F19]; counting several pools swept on one bar as
several events (23.9 / 19.5 / 16.6% of raid bars sweep ≥ 2 pools) [E6 B.7].

### I. Validation
Phase 6 replications of the two knife-edge cells on held-out data; LIQ-E10 = E3 H2; per-chart REACT cells only
behind an anytime-valid gate (atlas 03 F28; LEDGER row 160 OPTIONAL-OFF).

### J. APEX integration
**M06** labels and events, **M24** alerts (#10 confirmed sweep, #11 reclaim, #12 accepted; OFF), **M25** outcome
tags. Weight 0 everywhere; `wL` = 0; destination and reversal are separate (DOL §11) and APEX gives **no** reversal
or continuation credit beyond geometry. M23's qualified state never uses a sweep as evidence.

### K. Sources
[E6 B.2, B.4, B.7, R10.3, Part E]; [E3 H2]; [E16 B.1, B.9]; [DOL §6, §11]; [atlas 03 F19, F28]; [atlas 00 §6
F5]; [study: ict_liq, ict_struct, orderflow_micro]; [LEDGER rows 62-69, 160].

---

## 7. Reach: what decides whether a level is reached within H bars (spec ∞7.5)

### A. Concept
Spec ∞7.5 lists attraction hypotheses to test: distance, relative distance, structural significance, independent
formations, age, freshness, session, volatility, momentum, range location, HTF context, barriers, persistence. The
question is which of them changes P(level reached within H) beyond a random price at the same distance.

### B. Foundation
First-passage theory for a driftless diffusion (reflection principle): P(max over H bars ≥ d) = 2Φ(−d/(σ₁√H))
[standard; MATH F-28]. The engine-like empirical surface S(d) [study: ict_liq, calib_ml]. E3 (six pre-registered
hypotheses), E6 (placebo levels), E8 (session levels), E15 (model comparison), E17 (GENERIC benchmark).

### C. Mechanism
Price reaches a level when its range over H bars covers the distance; that depends on volatility (ATR, the
volatility regime, the time-of-day clock) and on distance, not on what the level is called. A label could matter only
if resting orders changed the path near the level, which would show as a barrier or a magnet against N1.

### D. Mathematics
- Fallback prior p₀(d, H) = 2Φ(−d/(0.625·√H)), p₀ = 0.5 at d = 0.42156·√H [MATH F-28].
- RESEARCH prior (E3 B.7 5m-like, H = 60): η = 1.548 − 1.053·ln d̃ − 0.174·(ln d̃)² − 0.573·lvr, p = 1/(1 + e^{−η})
  [MATH F-29]. The 1h-like fit (1.494, −1.019, −0.259, −1.341) is not used at launch: about 78% of its rows are BTC and
  it under-predicts CME 1h by 6.6-10.5 pp [MATH F-29; ARCH A-9].
- **[L1-chk] recomputation** (`python3 checks/l1_reach_geometry.py`, standard library, no data read; output saved):
  - RESEARCH prior at lvr = 0: 0.935 / 0.900 / 0.825 / 0.676 / 0.439 / 0.290 at d = 0.25 / 0.5 / 1 / 2 / 4 / 6;
    d½ = 3.81 / 3.40 / 3.02 ATR at lvr = −0.3 / 0 / +0.3. This reproduces MATH EX-03 and DOL §8.5 exactly.
  - Turning points d* = 0.0485 ATR (RESEARCH) and 0.140 ATR (1h-like): both below 0.25, so on the eligible band
    [0.25, 6] the rank is the distance order for any lvr.
  - E6's empirical d50 = 0.33·H^0.57 against the Brownian 0.42156·√H: ratio 0.85 / 0.88 / 0.92 / 0.97 at
    H = 3 / 5 / 10 / 20, and 1.01-1.09 at H = 40-120 (extrapolated beyond E6's fitted range). Read as an effective
    κ = 0.6745·√H/d50: 1.83 / 1.74 / 1.66 at H = 5 / 10 / 20 against the Brownian 1.6. At short horizons real levels
    need to be nearer than Brownian theory says for an even chance, consistent with MATH F-28's note that the analytic
    touch formula over-predicts by 4-6 pp at H ≤ 20 [E17 T2 L1]. L2 (arithmetic on published fits).

### E. Data
OHLC, ATR14, ATR100, the horizon; per-chart calibration needs the M21 probe ring. Coefficients are valid in ATR14 units
only [LEDGER row 7].

### F. Implementation
M17 computes `pPrior(d̃, lvr, H)` from the M21 read API (RESEARCH cell on EQIDX/ENERGY ≤ 15m at H = 60; p₀ elsewhere)
and the OE50 shift; M21's level learner corrects the level per bucket, never the order [DOL §10; ARCH §8.2, §10.3].

### G. Reliability — results

| Hypothesis (∞7.5) | Result | Decision | Source |
|---|---|---|---|
| Distance | the information: BASE vs climatology Brier skill +17.3% (1h), +14.5% (5m); E17 per-H BSS 0.08-0.26, ECE ≤ 0.027 pooled (per dataset 29 of 136 TEST cells fail ECE ≤ 0.05 or abs(CITL) ≤ 0.03, mostly CME/CL 1h) | backbone | [E3 B.6]; [E17 T2, R10.5] |
| Relative distance | nearer level first 66-70%, within 2 pp of geometry at H = 60; "neither within H" 18-41% at H = 12 | first-touch geometry (K3, Detailed) | [E8 P1c]; [E3 H1a]; [LEDGER row 155] |
| Type, hierarchy | no detected effect (E3 H6, E8 0/33); PD/PW reached less on 5m | weight 0 | [E3]; [E8] |
| Independent formations (EQ) | conflict: calib_ml +0.29 logit (Holm 0.007, 1H) vs ict_liq +0.3 ± 1.8 pp (1H), −0.1 ± 2.1 (5m); not in E3 | weight 0 pending LIQ-E3 | [C-19] |
| Touches | ΔBrier −0.16 / −0.27 OOS; break-after-touch flat in k (73-88%); signs flip IS/OOS | weight 0; attribute | [E3 H5]; [LEDGER row 71] |
| Age, staleness | log age −1.19 [−2.14, −0.22] on 1h; no effect hour-matched; the "stale pools 8-14 pp less" study result was not hour-matched | weight 0; no stale penalty | [E3 H6]; [E6 B.6]; [C-20] |
| Freshness | same-bar rejection +2-3 pp IS at age ≤ 1 day; OOS +1.7 pp (p < 0.05 in 6 of 10 placebo draws); non-directional | `RC_FRESH` only | [E6 B.6, R10.3] |
| Time of day | the only secondary effect surviving every R10 correction: 5m ΔBrier +55.7e-4 [+37.8, +71.4], ΔAUC +0.018; 1h +0.98e-4 (Holm 0.63); level only | not in the prior; K4 clause (e′) guards it | [E3 B.6, R10.4]; [E15 D3.3]; [LEDGER row 125] |
| Volatility regime | lvr −0.573 (5m), −1.341 (1h, BTC-heavy); level only | RESEARCH cell | [E3 B.6, R10.2] |
| Momentum toward the target | −0.15 / −0.17; E9 0/38 | weight 0 | [E3 H6]; [E9] |
| Range location | premium/discount 0/5 OOS, sign depends on the period | weight 0 | [E7 Q5] |
| HTF context | +0.26 / −1.87 ΔBrier, CIs include 0 | weight 0 | [E3 H3]; [E11] |
| Barriers | §8 | readout | [E3 H4b] |
| Prior sweeps (24 bars) | +1.53 / +0.10, signs flip by TF | `RC_PRIOR_SWEEP` | [E3 H6] |
| Pools as a class | selected pool touched no more than an arbitrary level at the same distance; 15m at H ≥ 40 pools touched 1.4-2.7 pp **less** on TEST (one dataset; a small barrier tendency that cannot be excluded) | geometry | [E17 R10.4] |
| Fractal swing hold | −2.1 to −2.4 pp traded through within 10 bars (BTC 1h only significant) | OPTIONAL-OFF −2 pp offset, only after Phase 6 calibration | [E7 Q1]; [LEDGER row 21] |

### H. Failure
- An unmatched clock manufactures −6 to −11 pp "edges"; an unmatched volatility state ±6-8 pp [atlas 00 N10]. The
  engine's old PoT was biased by hour by 7.3 pp (5m, H = 30) and 8.4 pp (1H, H = 12) [study: ict_time §0 item 1].
- A drift term makes the side race 0.4-6.9% worse (Brier) on all 7 tested datasets [study: bias_dol §0 item 5].
- Per-dataset calibration fails on CME/CL 1h in E17 TEST cells: the prior must be learned per chart (OE50).
- "It got there eventually" (N9).

### I. Validation
The K3 → K4 gate (ARCH §10.5: sample sizes in blocks, calibration-in-the-large as an equivalence within 0.05, slope
in [0.8, 1.25], per volatility tercile and per session bucket); LIQ-E3 (EQ); Phase 6 per-instrument fits (E17 R10.5).

### J. APEX integration
**M17** (prior, rank), **M21** (prior tables, OE50, K4 gate). Wording: "reach estimate by distance and volatility
regime" (DOL §7.1); never "pull", "magnet", "attracts".

### K. Sources
[MATH F-28, F-29]; [E3 B.0, B.6, B.7, R10]; [E6 B.5-B.6]; [E7 Q1, Q5]; [E8 D.1, P1c, R10.5]; [E15 D3.3]; [E17 T2,
R10.4-R10.5]; [study: ict_liq, ict_time, bias_dol]; [atlas 03 F15, F16, F21]; [L1-chk].

---

## 8. Path resistance (spec ∞7.6)

### A. Concept
Obstacles between price and a target (opposing imbalances, nearer pools, range edges, protected structure,
session breaks, VWAP or volume nodes, volatility exhaustion) might slow price or stop it before the target. Spec ∞7.6
asks for path resistance as a quantity separate from attractiveness.

### B. Foundation
ICT "high- vs low-resistance liquidity run" [PH]; atlas 03 F17 (stacked pools) and F23 (opposing imbalances); E3 H4b
(pre-registered barrier test) and H6 (stack).

### C. Mechanism
A thin region traded quickly once may be re-traded at a different speed; a nearer pool on the same side is by
construction reached first (path continuity), so "outermost is the draw" conflicts with first-passage geometry
[atlas 00 K6].

### D. Mathematics
DOL §7.3 counts for a displayed target on side σ, route = (C_t, P_i): `nOppFvg` (live opposing zones whose near edge
lies in the route), `nNearPool`, `nRange`, `crossProt`, `breakBefore` (a scheduled break within ETA50 bars).
Atlas 03 F23's form: −0.10 logit per untouched opposing FVG, at most 2.

### E. Data
Live zone and pool sets (M04/M07), protected references (M03), the M12 break calendar. VWAP and volume nodes are
unavailable in v1 (M11 OPTIONAL-OFF).

### F. Implementation
M17 computes the counts for T₊, T₋ and the Detailed top-N only; reason bits `RC_ROUTE_*`; never combined with
attractiveness; weight 0 [DOL §7.3]. The honest ∞7.7 sentence names the obstacles and then says that, in testing,
targets with obstacles were reached as often as clear targets at the same distance.

### G. Reliability — results
- Study (pre-E3): each untouched opposing FVG lowers 30-bar reach by 2.8 ± 0.8 pp (1H, n 4,757), negative in 11 of 12
  datasets; −2.1 ± 1.0 pp on 5m [study: ict_liq §0 item 4].
- E3 H4b (pre-registered): pooled 1h −0.105 logit per FVG (p 0.0014, Holm 0.003), but **from BTC alone** (78% of 1h
  rows); CME 1h +0.053 (p 0.36); 5m −0.028 (p 0.32); OOS ΔBrier +0.58e-4 [−3.42, +4.51] [E3 H4b + R10.2].
- Intermediate pools (stack): n.s. [E3 H6]; LVN "thin" path cost: no speed effect, the v2 multipliers wrong-signed or
  null [E10 Q3; LEDGER row 115].
- **Still unknown:** whether the BTC effect is crypto-wide (LIQ-E12) or a BTC 2016-2025 feature.

### H. Failure
Adding route content to the score; printing "confidence reduced" because of route content (DOL §7.3 allows it only for
evidence-backed reliability downgrades).

### I. Validation
LIQ-E12: the opposing-FVG coefficient on other crypto and new BTC data, OOS skill required.

### J. APEX integration
**M17** readout only; crypto ≥ 1h weight (−0.1 logit per FVG, cap 2) OPTIONAL-OFF and not built in v1 (ARCH §21
RESEARCH LIQ-E12) [C-17].

### K. Sources
[DOL §7.3]; [E3 H4b, H6, R10.2]; [E10 Q3]; [atlas 03 F17, F23]; [atlas 00 §4 K6]; [study: ict_liq §0];
[LEDGER rows 85, 115, 156, C-17].

---

## 9. Target selection, ranking and the Draw Score (spec ∞7.7)

### A. Concept
From the live candidates the engine names a best target on each side, a leading destination, and a score that a
trader can compare across bars, without manufacturing probability percentages (∞7.7).

### B. Foundation
Atlas 03 F22 (Draw Score as normalised expected reach), the competitors study (published selector rules), ARCH §8,
DOL §8-§10, the user's decision that the Classic DOL look stays.

### C. Mechanism
Because labels add nothing measurable, the defensible ranking is the reach prior, which is monotone in distance:
within a side the nearest eligible candidate ranks first. Which side leads is the side whose best target is nearer in
reach terms.

### D. Mathematics
- Eligibility: state ∈ {4, 5, 6, 11} and 0.25 ≤ d ≤ 6 [DOL §8.1].
- Rank: order by `pPrior` descending; ties by d, then key; asserted equal to the distance order [DOL §8.2].
- Best target T_σ with selection memory: retention band 0 ≤ d ≤ 6.6 and live; a challenger must lead for n_ch closes
  (BALANCED 2, FAST 1) [DOL §8.3; MATH F-30b].
- Leading destination: the side with the larger `pPrior` of its best target (+10⁻⁶); "no leading side" on ties [DOL
  §8.4; MATH F-31].
- Draw Score: η = logit(clamp(pPrior, 10⁻⁶, 1 − 10⁻⁶)); DS = round(100·#{x ∈ ring : x ≤ η}/#ring) over a ring of the
  last 500 bars' (η_{T₊}, η_{T₋}); "DS —, ranking warms up" while #ring < 100 [DOL §9; MATH F-33].
- Expected-reach alternative (atlas 03 F22): ER = d^γ·p̃, DS = 100·min(1, ER/ER*). Expected reach d·PoT(d) peaks at
  z = d/(σ√H) ≈ 0.75 where PoT ≈ 45% [study: quant_pot §1.17]. Not built in v1.

### E. Data
The prior per candidate, 500 bars of ring history after a 513-bar warm-up.

### F. Implementation
M17 per confirmed bar: distances, prior, ranks, best targets, leading side, Approaching, DS ring (sorted mirror,
`array.binary_search_rightmost`; BUILD_PLAN S10's leftmost variant is corrected in DOL §16 AI-6), path counts, ETA50.
Display "DS 74 (rank)"; never "%"; "Draw #r of N" rejected (always #1 for the leader) [DOL §9].

### G. Reliability — results
- Every published selector realises its distance-matched baseline (−1.0 to +0.1 pp pooled over 14 sets); rules differ
  in ATR delivered per target (expected reach 1.20, an engine-like hand score 0.94, tier/distance 0.87, nearest 0.80)
  [study: competitors §2.2; atlas 00 §3.17]. Delivered ATR is a UX trade-off, not evidence of skill.
- The v2 five-pillar score and the order-flow side vote D: D called the first-touched side 47.4-52.7% on 8 markets
  (random walks 48.4-52.1%); choosing the side by D lost 3.8-8.3 pp of first-touch accuracy against geometry on all 7
  datasets [study: ict_struct §0; bias_dol §0 item 4; ARCH §18].
- A DOL target as a trade: E2 C3 pooled OOS net R FAST −0.086 [−0.146, −0.029]; E15 (c) 0 of 12; E16 LQ_APPROACH DROP
  [LEDGER row 159].
- Ledger gates on many feature bits need multiplicity control: 16 bits at |z| ≥ 2 give at least one false "earned" bit
  on 52% of null charts at a single look [atlas 03 F22 R10].

### H. Failure
Reading DS as a probability; ranking by a label weight; choosing the side by structure or order flow; letting the
target swap just before it is hit (the v2 `minDistATR` taper; fixed by the retention band below 0.25 ATR).

### I. Validation
BUILD_PLAN S10 asserts rank = distance order on every bar; R-94 ring tests (PC-DS1…6); Phase 6 P6-P1 measures K4
availability and false-label rates.

### J. APEX integration
**M17** (ranking, selection, DS), **M21** (K4 gate), **M25** (Classic label line 2 "Draw Score 74 (rank)"), **M23**
reads T_σ only as a destination check (0.25 ≤ a ≤ 6), never as direction.

### K. Sources
[DOL §8-§10]; [ARCH §8, §10.5, §18]; [MATH F-30-F-33]; [atlas 03 F22]; [study: competitors, quant_pot, ict_struct,
bias_dol]; [LEDGER rows 147-160, C-07].

---

## 10. Conditional and secondary effects: post-sweep burst, funding, sister markets

### A. Concept
Effects that do not say *which* level is reached but may change *how likely any* level is reached, or apply only to
one asset class.

### B. Foundation
KB03 §11 (post-sweep burst); atlas 03 F20 (burst variance term), F27 (crypto funding), atlas 00 §3.17 (conditional
effects).

### C. Mechanism
After a cascade both sides become reachable for a few bars (volatility, not direction). Crowded perpetual-futures
positioning places liquidation stops on one side.

### D. Mathematics
- Burst term (atlas 03 F20): σ² multiplier (1 + b·e^{−(j+Δ)/τ_b}), prior b = 0.60, τ_b = 5 bars after a sweep.
- Funding tilt (atlas 03 F27, as tested): estimated 8-hour funding < 0 → buy-side-first indicator; 180-day rank for
  SSL-sweep cells.

### E. Data
OHLC for the burst; a funding or premium-index symbol for crypto perps (one venue).

### F. Implementation
Not built in v1. The M09 shock flag (TR ≥ 3·A′) is a permission, not a variance term.

### G. Reliability — results
- Burst ratio 1.15-1.23 (3 bars) on intraday series; a random level 1-3 ATR away is reached +3.4 ± 0.8 pp (BTC 1h)
  more often right after a sweep bar [KB03 §11 G]. L2.
- Negative funding: buy-side first +5.2 ± 2.1 pp above calibrated geometry (BTC 1H 2019-09 to 2025-01, 7,444 decided
  races; sign holds in both halves); one asset and one venue [atlas 03 F27; study: x1_positioning §0.5].
- Sister market already swept: +1.5-1.9 pp [study: smt_inter §0.3]; SMT divergence not supported in E11 [DOL §6.2].
- **Still unknown:** whether the burst is sweep-specific or any large-range bar (KB03 §15 item 2).

### H. Failure
Reading the burst as direction; applying funding to spot or non-crypto charts; using one venue's premium index as
the funding rate (atlas 03 F27 R10).

### I. Validation
LIQ-E11 (burst), LIQ-E17 (funding, OOS on 2025-26 BTC/ETH perps).

### J. APEX integration
**Not used in v1**, because neither has an out-of-sample test that passed: burst OPTIONAL-OFF pending LIQ-E11
[LEDGER row 75]; funding and sister state are not in ARCH.

### K. Sources
[KB03 §11]; [atlas 03 F20, F27]; [atlas 00 §3.17]; [study: x1_positioning, smt_inter, orderflow_micro]; [E11];
[LEDGER row 75].

---

## 11. Definition conflicts (this document's sources vs the engine)

The architecture and the DOL spec govern the engine. Each row states both readings.

| # | Topic | Atlas / study reading | Engine reading (governs) | Note |
|---|---|---|---|---|
| 1 | Lifecycle states | atlas 03 F18, ULTIMATE §4.5: 10 states | DOL §5: the 14 states of ∞7.4 (E6 Part D); the 10 names are aliases | C-15 resolved |
| 2 | Merge tolerance | atlas 03 F14: tol = max(2τ, min(0.10·Ã, 0.5%·abs(C))), Ã = √(ATR14·medTR20), span 2·tol | DOL §3.3, §4: merge 0.10·A at creation; region span 0.75·A from the first member | neither calibrated; Ã untested; every experiment used ATR14 |
| 3 | Draw Score | atlas 03 F22: DS = 100·min(1, ER/ER*), ER = d^γ·p̃, γ = 1 default | DOL §9: temporal percentile of the logit-prior over 500 bars, "(rank)" | γ objective OPTIONAL-OFF (row 158, C-07, LIQ-E13) |
| 4 | Modifier bits | atlas 03 F22: learned bits, w = 0 until |z| ≥ 2, n ≥ 100, bound 0.30 | ARCH §10.6: M21 never learns a feature lift; only the OE50 level shift | the atlas's own R10 flags 52% false-bit risk |
| 5 | Opposing-FVG weight | atlas 03 F23: −0.10 logit/zone, cap 2, crypto ≥ 1H by default | DOL §7.3: reason code; crypto weight not built in v1 | C-17 |
| 6 | Wick-probe boundary | atlas 03 F19: learned p̂ = (n·med + 30·p₀)/(n + 30), p₀ = 0.33 | DOL §6.1: fixed 0.33·A_w | label only either way (WP = SR) |
| 7 | Static reaction prior | atlas 03 F19/F28: optional λ = −0.10 logit on P(CONT) for HOLD/BA against the HTF trend | DOL §11: no reversal or continuation credit beyond geometry | E6 found no level-specific effect |
| 8 | Burst term | atlas 03 F20: σ² multiplier with b = 0.60 | not in ARCH v1; row 75 OPTIONAL-OFF | LIQ-E11 |
| 9 | Approaching threshold | atlas 03 F21: analytic d50 from the Brownian surface | DOL §8.5: prior ≥ 0.5; guard d ≤ 0.33·H^0.57 (E6 fit, H ≤ 20) | [L1-chk]: E6 d50 is 8-15% below Brownian at H ≤ 10 |
| 10 | Staleness | study academic_sr: stale pools reached 8-14 pp less | no stale penalty; expiry is a resource rule | C-20 (not hour-matched) |
| 11 | Equal highs/lows | calib_ml: +0.29 logit (Holm 0.007, 1H) | attribute `eqCount`, weight 0 pending LIQ-E3 | C-19 |
| 12 | Internal p = 3 pivots | atlas 03 F09: internal points as pool sources | not a candidate in v1 (DOL §16 AI-15) | no reach test exists for p = 3 levels |

---

## 12. Conclusions for APEX

| Item | Decision | Module | Why |
|---|---|---|---|
| Candidate types T1-T12, key, merge-at-creation, registry, budget, ejection | INCLUDE-CORE | M04 | needed to count each level once (§3-§4) |
| Bounded-span regions | INCLUDE-CORE (display, reason codes) | M05 | ∞7.3 de-duplication without evidence weight |
| 14-state lifecycle, N = K = 3, M = 11, one event per side per bar | INCLUDE-CORE (bookkeeping) | M06 | E6 Part D-E |
| Reach prior (RESEARCH cell / p₀) + OE50 + K4 gate | INCLUDE-CORE | M17, M21 | distance and volatility carry the information |
| Draw Score as a rank | INCLUDE-CORE | M17, M25 | ∞7.7, no manufactured % |
| Path-resistance counts | INCLUDE-CORE (readout, weight 0) | M17 | ∞7.6; no OOS effect outside BTC |
| Sweep subtypes, outcome tags, unconfirmed sweep | INCLUDE (labels; unconfirmed OPTIONAL-OFF) | M06, M24, M25 | honest description; 0/42 |
| EQ strength, crypto OPP weight, burst, funding, γ objective, fractal hold offset | RESEARCH-ONLY | — | LIQ-E3, E12, E11, E17, E13; E7 Q1 |
| Type/tier/touch/age/stack/confluence weights, stale penalty, `liqEvt` direction | EXCLUDE | — | E3, E6, E8 nulls |
| "Hunted", "engineered", "magnet", "pull" wording | EXCLUDE | M26 lint | L5 |

---

## 13. Open questions

1. **EQ strength (LIQ-E3, C-19).** Do equal highs/lows change reach on 1H once tested pre-registered against a
   distance- and hour-matched baseline? The two study results disagree.
2. **Clustering stability (DOL-P1).** Do the 0.10·A merge and 0.75·A span behave the same in compressed and expanded
   regimes (region count, churn)?
3. **Opposing FVGs beyond BTC (LIQ-E12).** Is the −0.1 logit barrier crypto-wide, or specific to BTC 2016-2025?
4. **Short-horizon barrier tendency.** E17 shows pools touched 1.4-2.7 pp less than arbitrary levels on 15m at
   H ≥ 40 (one dataset); E6 shows −2 to −6 pp under 1 ATR at H ≤ 5; E7 shows fractal levels traded through 2 pp less.
   Are these one small "levels hold slightly" effect, and does it survive per-instrument calibration?
5. **Knife-edge cells.** 15m WP continuation (+2.3 to +4.6 pp across placebo draws) and the 5m age-0 reaction excess
   (+1.7 to +1.8 pp OOS): do they replicate on new data?
6. **Zones in the lifecycle.** E6 calibrated point levels only; partial consumption and CE delivery of zones are
   uncalibrated.
7. **Levels older than about 2,000 bars** (5m ≈ 7 trading days) were not tested for ageing; with no age cap the target
   depends on loaded history.
8. **Stops beyond swing extremes.** No direct order-level evidence was found; only round-number clustering is
   documented.
9. **Burst specificity (LIQ-E11).** Is the post-sweep burst a sweep effect or a large-bar effect?
10. **Per-type power.** E8 cannot exclude per-type effects below about 6.5-8.7 pp on 5m/15m and 8.1-13.2 pp on 60m
    (80% power at the Holm level; E8 R10.5 #4).

---

## 14. Sources

*Completeness note (2026-12-17).* Six entries below are not cited in §0-§13: Broadie, Glasserman & Kou (1997), George
& Hwang (2004), Driessen, Lin & Van Hemert (2013), Bhattacharya, Holden & Jacobsen (2012), Garzarelli et al. (2014)
and Chung & Bellotti (2021). They are background reading carried from the study and atlas 03 §9 (barrier-crossing
correction, anchoring at 52-week extremes and round numbers, support/resistance detection); no claim in this document
rests on them.

**Institutional research [INST]**
- Osler, C. L. (2000). Support for resistance: technical analysis and intraday exchange rates. *Economic Policy
  Review* (Federal Reserve Bank of New York) 6(2), July 2000, 53-68. [publisher-verified 2026-12-17: the New York
  Fed's article page and full text, and its Fed in Print record; bounce frequencies 60.8% at published levels vs
  56.2% at arbitrary levels (text and Table 8), 10,000 arbitrary level sets, six firms, 1996-98]

**Peer-reviewed [PR]**
- Osler, C. L. (2003). Currency orders and exchange rate dynamics: an explanation for the predictive success of
  technical analysis. *Journal of Finance* 58(5), 1791-1819. [study-verified]
- Osler, C. L. (2005). Stop-loss orders and price cascades in currency markets. *Journal of International Money and
  Finance* 24(2). [study-verified]
- Kavajecz, K. A. & Odders-White, E. R. (2004). Technical analysis and liquidity provision. *Review of Financial
  Studies* 17(4). [study-verified]
- Broadie, M., Glasserman, P. & Kou, S. (1997). A continuity correction for discrete barrier options. *Mathematical
  Finance* 7(4). [atlas 03 §9, as recorded there]
- George, T. J. & Hwang, C.-Y. (2004). The 52-week high and momentum investing. *Journal of Finance* 59(5).
  [study-verified]
- Driessen, J., Lin, T.-C. & Van Hemert, O. (2013). How the 52-week high and low affect option-implied volatilities and
  stock return moments. *Review of Finance* 17(1), 369-401. [search-verified]
- Bhattacharya, U., Holden, C. W. & Jacobsen, S. (2012). Penny wise, dollar foolish: buy-sell imbalances on and around
  round numbers. *Management Science* 58(2). [atlas 03 §9, as recorded there]
- Garzarelli, F. et al. (2014). Memory effects in stock price dynamics: evidences of technical trading. *Scientific
  Reports* 4, 4487. [study-verified]

**Preprints [PRE]**
- Chung, D. & Bellotti, A. (2021). arXiv 2101.07410 (support/resistance level detection). [study-verified]

**Official documentation [DOC]**
- UK Financial Conduct Authority, final notices on FX benchmark and client-order misconduct (November 2014; May 2015).
  [study-verified]
- TradingView Pine Script v6 reference (local mirror): `request.security` with `[1]` and `lookahead_on`,
  `array.binary_search_rightmost`, session functions, limitations pages. [as cited by DOL and ARCH]

**Educational [EDU]**
- López de Prado, M. (2018). *Advances in Financial Machine Learning*, ch. 3 (triple-barrier labelling). Wiley.
  [atlas 03 §9, as recorded there]

**Practitioner hypotheses [PH]** (definitions only; no statistic is taken from them)
- ICT "draw on liquidity", buy-side/sell-side liquidity, turtle soup and Judas swing; SMC "liquidity grab" and
  "inducement" (as summarised in atlas 03 §2 and atlas 05; primary materials not opened here). [unverified]
- Connors, L. & Raschke, L. B. (1995). *Street Smarts* (turtle soup). M. Gordon Publishing. [atlas 03 §9, as recorded
  there]

**Project sources (primary for every number above)**
- Experiments: `apex/research/experiments/E3_dol_hypotheses.md` (B.0-B.7, R10), `E6_sweep_lifecycle.md` (Summary,
  B.1-B.8, C9-C14, Part D, Part E, R10.5), `E7_structure_rules.md` (Q1, Q5, §E), `E8_session_time.md` (B.0, D.1-D.2,
  R10.5), `E15_ml_models.md` (D3.3, HEUR2), `E16_setups.md` (B.1, B.9), `E17_horizons_targets.md` (T2, R10.4-R10.5).
- Engine: `apex/APEX_DOL_SPECIFICATION.md`; `apex/APEX_ARCHITECTURE.md` (§3, §6.2, §8, §10, §18, §20); 
  `apex/APEX_MATHEMATICS.md` (F-28-F-35); `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (rows 36-76, 85, 115, 125, 128,
  147-160; C-15, C-17, C-19, C-20).
- Atlas: `apex/MARKET_KNOWLEDGE_BASE/03_liquidity_theory.md` (F01-F28, R10), `00_METHODOLOGY_OBJECTIVITY_MATRIX.md`
  (§2, §3.1, §3.17, §6), `05_ict_smc.md` (headline, R10).
- Study: `dev-notes/study/ict_liq.final.md` §0, §1.8; `bias_dol.final.md` §0; `ict_struct.final.md` §0;
  `ict_pd.final.md` §0; `ict_time.final.md` §0; `orderflow_micro`, `competitors`, `quant_pot`, `x1_positioning`,
  `smt_inter`, `classic_levels`, `academic_sr` (as cited through the atlas).
- This document's check: `checks/l1_reach_geometry.py` → `checks/l1_reach_geometry.out.txt`.
