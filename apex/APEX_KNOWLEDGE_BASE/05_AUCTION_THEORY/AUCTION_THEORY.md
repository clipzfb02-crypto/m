# 05 · Auction theory: the auction process, value, acceptance, the opening auction and day structure

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 05. Role: knowledge-base writer, auction market theory (AMT) and Market Profile: the
auction process, balance and imbalance, value and its estimation, acceptance and rejection, initiative and responsive
activity, failed auctions, value migration, the opening auction, the initial balance, day types, rotation, excess and
unfinished auctions, and profile levels as targets. Key: `KB05_auction`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` Part II §4 (the 24 auction terms; "Build objective and
reproducible definitions"), §4.1 (Market Profile: TPO, POC, VAH/VAL, IB, developing value, single prints, excess,
value migration, profile distributions; "understand the difference between time-price opportunity and volume-at-price
distributions"), §4.2 (fixed-range, visible-range, session and composite volume profiles, HVN/LVN, volume migration;
"build a clearly named approximation rather than claiming exact exchange-level profile information"), §1.3 (evidence
levels) and Part XXIII §31 (the A-K template). Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§17 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH §n, R-n]**, `apex/APEX_MATHEMATICS.md` **[MATH F-n]** and
`36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]**.

**Companion documents (cross-referenced, not repeated):**
- `11_VOLUME_ANALYSIS/VOLUME_ANALYSIS.md` **[KB11]**: bar volume, the wV trust gate, RVOL, VWAP and bands (§7-§9), and
  volume at price (§10: profile construction, POC/VA fidelity, HVN/LVN tests, TPO). This document does not repeat the
  construction mathematics or the fidelity table; it treats the profile as an auction object.
- `04_PRICE_DISCOVERY/PRICE_DISCOVERY.md` **[KB04]**: the efficient price, information shares, discovery around the
  open (§4). AMT's "price discovery" vocabulary maps onto that document.
- `07_LIQUIDITY_THEORY/LIQUIDITY_THEORY.md` **[KB07]**: pools, sweeps, the lifecycle (accepted / rejected states), reach
  and the distance-matched baseline.
- `06_MARKET_STRUCTURE/MARKET_STRUCTURE.md` **[KB06]**: failed and accepted breaks, the range box, the structure FSM.
- `09_WYCKOFF/WYCKOFF.md` **[KB09]**: trading ranges, springs and upthrusts (the same failed-auction object).
- `10_PRICE_ACTION/PRICE_ACTION.md` **[KB10]**: prior close / settlement, gaps, classic pivots, the opening range.
- `16_ECONOMETRICS/ECONOMETRICS.md` **[KB16]**: clustered errors, multiple testing, overlap-aware intervals.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| ∞4 price discovery, competitive auctions, market equilibrium, balance, imbalance | §2 |
| ∞4.1 TPO vs volume at price; ∞4.2 session, composite, fixed-range, visible-range; POC, VA, developing POC/VA | §3 |
| ∞4 acceptance, rejection | §4 |
| ∞4 responsive / initiative buying and selling | §5 |
| ∞4 failed auctions | §6 |
| ∞4 value migration; ∞4.2 volume migration | §7 |
| ∞4 opening range dynamics (open location, open types, overnight inventory) | §8 |
| ∞4 initial balance, range extension, trend auctions; day types | §9 |
| ∞4 rotation | §10 |
| ∞4 excess, single prints, poor highs, poor lows | §11 |
| ∞4.2 HVN, LVN, volume distribution | §12 |
| profile levels and prior value as targets (naked POC, VA edges, settlement) | §13 |
| market internals as participation | §14 |
| the estimator every AMT ledger feature needs | §15 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 07 …]**, **[atlas 04 …]**, **[atlas 14 …]** | `apex/MARKET_KNOWLEDGE_BASE/` documents (frozen; cited by entry name, never edited). Atlas 07 is the feature-level AMT reference: every definition, Pine form, data budget and AMT-X experiment. |
| **[R3b-T1]**, **[R3b-T2]**, **[R3b-T3]** | Tests run for atlas 07 (profile fidelity; open types and open location; IB extension), as reported there with their R10 corrections. NQ-P = NQ 1-minute 2022-25; CME-R = ES/NQ/YM/RTY 1-minute 2026-01-20 to 04-15. |
| **[E10 …]**, **[E16 …]**, **[E7 …]** | Pre-registered experiment reports in `apex/research/experiments/`, with their R10 sections. |
| **[study: x §n]** | `dev-notes/study/x.final.md` (lens reports: `amt_profile`, `classic_levels`, `price_action`, `academic_sr`, `session_stats`, `x1_internals`). |
| **[A1-chk]** | This document's own check in `checks/` (§9 G). |
| **L1-L5** | Evidence level, spec §1.3: L1 observed OHLCV/time; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact. |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint. |
| **[study-verified]**, **[unverified]** | Verification status as recorded by the citing project document. Not re-opened here. |

**What this document does not repeat.** Atlas 07 (948 lines) holds every AMT object's definition, Pine form, data
budget, redundancy rule and the AMT-X1…X9 experiment designs. KB11 §10 holds profile construction and fidelity. This
document adds: (i) one A-K treatment per spec topic; (ii) what E10 and E16 found after atlas 07 was written (atlas 07
cites both as "definition only; results not quoted"); (iii) one check of my own that gives the day-type table its
first baseline (§9 G); (iv) the definition differences and which governs (§17); (v) what is still unknown (§19).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Is AMT a testable theory on OHLCV? | Its *definitions* are (POC, VA, IB, open types, day types, acceptance by close count); its *mechanism* claims (who initiated, "other-timeframe" participants, unfinished business) are L5 and not observable without aggressor data. | [atlas 07 §1.2]; spec §1.3 |
| 2 | Are profile levels (prior POC, naked POC, VA edges, IB and overnight extremes) magnets? | No. They are reached at the rate of a random price at the same ATR distance once clock and volatility are matched. E10's pre-registered naked-POC test: −0.6 pp [−4.5, +3.1] (n 330, OOS). | [E10 H3.1]; [study: amt_profile §0.1] |
| 3 | Do LVNs let price travel faster, and do thick nodes slow it? | Not at the band-crossing level: E10 H3.2 −0.9 pp [−9.1, +6.6]; its secondary statistic has the opposite sign (−4.6 [−8.1, −1.2]). The v2 path multipliers (×1.10 thin, ×0.85 thick) were wrong-signed or null; 63-86% of "thin" targets were clamp artefacts. | [E10 H3.2]; [LEDGER row 115, C-18] |
| 4 | Does acceptance outside value predict continuation? | No fixed sign: CME −4.3 pp (z −2.0), BTC +2.3 pp (z +1.6) within the same bar's candidates. | [study: amt_profile B4] |
| 5 | Does a failed auction rotate to the other side (the 80% rule)? | No. 80% rule 9/36 and 9/32 vs base rates 28.7 / 27.2%; failed IB extension → opposite IB extreme −8.3 ± 3.6 pp below geometry; E16's RG_VAROT setup hit its target 11.4% of the time and was dropped. | [atlas 07 "Failed auction"]; [R3b-T3]; [E16 T.1] |
| 6 | Does value migration or close-vs-value give a bias? | No: χ² 1.05 (migration), 0.17 (close vs POC), 5.58 (close vs VA, mean-reverting signs), n 1,273 sessions. | [study: amt_profile E-OWN-10] |
| 7 | Do open types carry information? | One weak positive cell (OD takes its A-period extreme first +6.2 ± 2.2 pp, n 134; Bonferroni-adjusted p 0.072), not replicated on CME-R (−5.4 ± 7.0, n 28). Underpowered: about 560 sessions are needed at +6.2 pp. | [R3b-T2]; [atlas 07 §8 AMT-X1] |
| 8 | Are day types (trend, normal, neutral …) more than geometry? | **No.** My sign-flip null, which keeps every minute's absolute move, gives trend days 12.9% vs 12.9% observed (NQ RTH 2022-25, n 735). IB is broken on 97.4% of days vs 96.5% in the null. Only "normal variation" sits above the null (+5.6 pp, p 0.015, not multiplicity-corrected). | **[A1-chk]** |
| 9 | Is there any value-level effect at all? | Yes, one small one: a pull toward *prior value centres* (settlement +3.45 pp, z 3.7; prior-day mid +3.96; prior-day VWAP +2.84) at distance-matched baselines. It is a prior-value effect, not a formula or profile effect. | [study: classic_levels §0 item 3] |
| 10 | What measurement traps does AMT testing expose? | An unmatched clock baseline manufactures −6 to −11 pp "edges"; an unmatched volatility state ±6-8 pp; pooled feature lifts confound regime with ranking. AMT-2 (cohort-demeaned lifts) fixes the last. | [study: amt_profile §0.8, B6, B7]; [atlas 07 §4] |

**What APEX should do.**
- **INCLUDE-CORE:** nothing new as a weight. The balance/imbalance *name* is the REG state (M16); the
  accepted/rejected lifecycle states are KB07's and KB06's; the cohort-demeaned estimator (AMT-2) belongs to M21 for
  every ledger feature.
- **OPTIONAL-OFF:** M11's session profile estimate (VA zone, POC drawn as a band) and the Detailed "AUCTION" context
  row (value relationship, acceptance, location label, IB extension multiple, open location/type, day type so far),
  all zero weight [ARCH §3.1 row 11; LEDGER rows 114, 116].
- **RESEARCH-ONLY:** open types (AMT-X1), rotation factor and profile κ (AMT-X7), balanced-TICK (AMT-X6), profile
  ledger bits (AMT-X5), prior-value targets (CL-4 / PA-2, owned by KB10).
- **EXCLUDE:** naked POCs and VA edges as targets, LVN/HVN path costs, the 80% rule, value migration as bias,
  profile-shape targets, visible-range profiles in any computed output, `request.footprint()` in the core, every
  order-flow wording of initiative/responsive (L5).

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1):
- **M11 Auction Engine (OPTIONAL-OFF):** "session profile rows from chart bars ≤ 1h"; output an "estimate" VA/POC
  context row; "no targets, no path cost" → M25.
- **M10 Volume Engine:** volume trust wV and the slot table (profile allocation needs trusted volume; KB11 §3).
- **M12 Session Engine:** RTH windows, the 09:30 open, IB/OR windows (OR15/30 OFF), session H/L.
- **M16 Regime Engine:** owns balance/imbalance (AMT only names its state).
- **M21 Calibration Engine:** the AMT-2 estimator for any ledger bit.
- **M25 Visual Engine**, **M26 Debug & Diagnostics:** display and data-window exports.
- **Not fed:** M17 (no profile level enters DOL ranking; no path cost), M18, M23 (no AMT direction or signal input).

**Notation** (atlas 07 §0; KB11 §1):

| Symbol | Meaning |
|---|---|
| τ, A, ADR14 | tick (`syminfo.mintick`); Wilder ATR(14); mean of the prior 14 RTH ranges (known at the open) |
| p(r), h | profile mass (volume or TPO count) in row r; row height |
| POC | argmax_r p(r); ties to the row nearest the profile midpoint (CQG rule) |
| VA(70%) | grown from the POC one row at a time, adding the larger neighbour, ties up, until ≥ 70% of the total |
| VAH, VAL | upper edge of the top VA row, lower edge of the bottom VA row |
| A period, IB | 09:30-10:00 ET; 09:30-10:30 ET (A + B) |
| IBH, IBL, IBR | IB high, low, range |
| G = (C − S)/(T − S) | driftless geometry: probability of T before S for a continuous martingale (a model value) |
| S(d) | distance-matched baseline: empirical probability that the K-bar excursion exceeds d ATR, clock- and volatility-matched |
| K@t | knowable at the close of bar t (`barstate.isconfirmed`) |

**Evidence levels in this domain.** L1: the session clock, OHLCV of the opening bars. L2: profile rows, POC, VA, IBR,
the rotation factor, κ (all **estimates** when built from bars). L3: "accepted above VAH" (by a close count), "IB
broken", "open type OD", "day type trend at the close". L4: "balance", "imbalance", "value moved up", the live
trend-day state. L5: "other-timeframe buyers took control", "initiative buying", "the auction is unfinished and must be
repaired", "responsive sellers defended value".

**How evidence is judged.** As KB07 §1: a level claim must beat S(d) with clock and volatility matched; a race claim
("T before S") must beat G; a day-structure claim must beat a null that keeps the day's volatility path (§9 G).

---

## 2. The auction process: price discovery, competitive auctions, equilibrium, balance and imbalance

### A. Concept
AMT (Steidlmayer; Dalton) describes a market as a continuous two-way auction whose purpose is to facilitate trade.
Price advertises; time and volume regulate. When participants agree on value, price rotates around it (**balance**,
a bell-shaped or "D" profile). When one side has a new view of value, price moves one way to find it (**imbalance**,
an elongated profile with thin areas). "Equilibrium" is the balance state; "competitive auction" is the
order-matching process that produces each print.

### B. Foundation
Steidlmayer (CBOT Market Profile, 1985) and Dalton, *Mind Over Markets* (1990), definitions as recorded by the
study [EDU/PH; study: amt_profile §1.1]. The market-microstructure foundation (continuous double auction, the efficient
price plus noise, information shares) is in KB04 §1-§2 and KB03 [PR]. Auction-theory proper (Vickrey, Milgrom) treats
single-item and call auctions; it gives no bar-level predictions and is not used.

### C. Mechanism
A trade needs a buyer and a seller who both accept the price. If quotes are moved until trade dries up, the market has
found an extreme where one side withdraws (excess); if trade continues at the new price, value has moved (acceptance).
The **measurable** signature of balance vs imbalance on OHLCV is efficiency of movement and the volatility state, not
the profile's shape [atlas 07 "Balance and imbalance"].

### D. Mathematics
APEX builds **no** separate balance detector [atlas 07]. It names M16's state:
- efficiency ER_n = |C_t − C_{t−n}| / Σ|ΔC| (MATH F-21; M08 hysteresis), volatility state from M09;
- "BALANCE" = REG range with compressed or normal volatility; "IMBALANCE ▲/▼" = REG trend±; "TRANSITION" = REG mixed;
- optional tooltip descriptor κ = VA width / session range. A normal profile truncated at ±3σ gives κ ≈ 0.35 (70% of a
  normal lies within ±1.036σ, so 2.07σ / 6σ), a flat profile 0.70; κ ≤ 0.4 reads "concentrated" [atlas 07 R10-C13].
Evidence level: the label is L4 (model state); κ is L2.

### E. Data
OHLC for REG; volume or time-at-price for κ. Equal on every asset class, except that the "session" is a choice on
23-hour futures, 24-hour FX and 24/7 crypto (§16).

### F. Implementation
M16 owns the state (ARCH §3.1 row 16, descriptive label "volatility · trend · abnormal"). M11/M25 may print the AMT
name. κ needs a profile (M11), so it exists only when M11 is ON and the intrabar coverage flag is valid.

### G. Reliability — results
- Volatility tercile is the dominant bar-level effect on level reach: +2.9 / −1.7 / −5.3 pp (CME), +6.1 / −1.9 /
  −7.7 pp (BTC), z up to −12 [study: amt_profile B7].
- The composite range width in ATR looked predictive pooled but is absorbed by the volatility ratio (BTC +0.07 n.s.;
  CME −0.21 n.s.) [study: amt_profile B7].
- Ranges (low ER) do not raise the distance-matched probability that both sides are raided; compression does at
  15m/1H [atlas 04 "Consolidation and range formation"; study: quant_regime].

### H. Failure
A second "balance" vote on top of REG (double counting); profile width as a balance key (absorbed by volatility);
reading a balance label as "mean reversion is now profitable" (E16's range setups all lost after costs, §6 G).

### I. Validation
Owned by REG (E4). The AMT-specific question is AMT-X7: does κ or the rotation factor add to the REG state for "both
nearest pools raided within H"? Pass: leave-one-out log-loss gain ≥ 1%, CI excluding 0, two asset classes
[atlas 07 §8]. Not run.

### J. APEX integration
**M16** (state), **M25** (AMT name in the Detailed row). Not used in M17/M18/M23, because REG already carries the
information and the profile-shape version adds nothing (G).

### K. Sources
[atlas 07 "Balance and imbalance", §4]; [study: amt_profile §1.1, §1.16, B7]; KB04 §1; Steidlmayer (1985), Dalton
(1990) [EDU/PH, definitions via the study].

---

## 3. Value: time-at-price vs volume-at-price, POC, value area, developing value

### A. Concept
"Value" is the price region where most business was done. Two estimators: **TPO** (time-price opportunities: each
30-minute period marks every row it traded; counts time, needs no volume) and the **volume profile** (traded volume
per row). The **POC** is the modal row; the **value area** the contiguous ~70% band around it; **developing** POC/VA
are the session-so-far versions. Profiles are built over a **session**, a **composite** (several sessions or a rolling
window), a **fixed range** (user anchors) or the **visible range** (bars on screen).

### B. Foundation
CBOT Market Profile and practitioner platforms [EDU/PH; study: amt_profile §1.2-§1.5]. Pine has no trade-by-price
data except `request.footprint()`, which is Premium/Ultimate-only with one call per script [DOC: Pine v6
`reference/request.md`, via atlas 07]. Every APEX profile is therefore an **estimate** built from bars, which spec ∞4.2
requires to be named as such.

### C. Mechanism
TPO measures how long price stayed at a row, volume how much traded there. They agree in balanced sessions and
diverge when a short burst carries large volume. A bar's volume must be spread over its range by assumption, so the
broad VA survives coarse inputs while the POC, an argmax over a flat-topped distribution, does not [KB11 §10 C].

### D. Mathematics
- Uniform allocation of each intrabar's volume over the tick rows it spans (difference array, O(1) per bar); row cap
  h = τ·max(1, ceil(R_ref/(N_max·τ))) with N_max ≈ 1,000-2,000 (tick rows overflow the 100,000-element collection limit
  on fine-tick symbols such as BTCUSDT) [atlas 07 "Volume profile construction", R10-C9].
- TPO rows: k = max(1, ceil(ADR14/(80τ))) ticks per row (about 80 rows per ADR) [atlas 07 "TPO profile"].
- POC and VA as in §1. The CBOT/Sierra original VA rule compares *pairs* of rows and gives a different VAH/VAL on the
  same profile; platforms differ on 20-65% of sessions [atlas 07 §0, R10-C12; study: amt_profile §1.2].
Evidence level: L2 (estimate).

### E. Data
≤ 5-minute intrabars via `request.security_lower_tf`. Coverage: 100K intrabars (125K Expert, 200K Ultimate) ≈ 72 CME
ETH days at 1 minute, ≈ 360 at 5 minutes; beyond that the profile is **missing**, never zero [atlas 07 §5; DOC
`writing_scripts/limitations.md`]. FX has tick volume (a different quantity); cash indices and CFDs have none (TPO
fallback, AMT-5).

### F. Implementation
M11 (OPTIONAL-OFF): session profile rows from chart bars ≤ 1h, labelled "estimate"; VA as a zone, POC as a band
(±1-3 rows from ≥ 15-minute intrabars) [ARCH §3.1 row 11; E10 §C item 3]. Visible-range profiles are display-only:
`chart.left_visible_bar_time` makes the script re-execute on scroll [DOC `reference/chart.md`, via atlas 07].
Fixed-range anchors are discretionary, so excluded from signals.

### G. Reliability — results
- Fidelity [R3b-T1; E10 X1; full table in KB11 §10 G]: POC within 1 row (20-tick rows, NQ RTH) 75.9% from 5-minute
  bars, 20.9% from 60-minute bars; VA Jaccard 0.97 → 0.88. Close-only allocation is the worst proxy (VA Jaccard 0.55 vs
  1-minute uniform). TPO-30 vs volume reference: POC error median 0.15 hourly-bar ranges (NQ), VA Jaccard 0.87.
- **The VA is robust to bar resolution; the POC is fragile** [E10 B6]. This governs the display rule (POC as a band).
- Developing POC direction over the first two hours does not point to the close: −0.5 pp [−3.0, +2.1] (n 1,482, NQ
  practitioner study) [study-verified: ULTIMA M2.01, via atlas 07].

### H. Failure
A POC from 1H bars used as a tick-precise level (p90 error ≈ one hourly-bar range); a TPO profile passed off as volume;
a profile on a feed with zero or na volume; a window spanning a roll on an unadjusted contract; comparing APEX's
numbers with another platform's profile tick for tick.

### I. Validation
Done for fidelity (R3b-T1, E10 X1). Open: AMT-X4 (Pine vs Python row parity on fixtures) and AMT-X4b (1-minute
production proxy within 0.10 hourly-bar range at the median on two more instruments with 1-second references)
[atlas 07 §8].

### J. APEX integration
**M11** (OPTIONAL-OFF display), **M10** (trust gate), **M01** (coverage flag), **M25**. Atlas 07 ranked the profile
engine INCLUDE-CORE for computation; ARCH governs and made it OPTIONAL-OFF with no target and no path cost (§17).

### K. Sources
[atlas 07 §0, "TPO profile", "Volume profile construction", "POC", "Value area"]; [R3b-T1]; [E10 B6, §C]; KB11 §10;
[study: amt_profile §1.2-§1.5]; Pine v6 docs `reference/request.md`, `reference/chart.md`,
`writing_scripts/limitations.md` [DOC, via atlas 07].

---

## 4. Acceptance and rejection

### A. Concept
**Acceptance**: time and volume build at new prices (Dalton: two 30-minute periods beyond a reference, or an hour of
trade there). **Rejection**: prices visited only briefly (tails, single prints) before a return.

### B. Foundation
Dalton (1990) [PH]; atlas 07 operationalisations. The same event appears as KB06's failed/accepted break and KB07's
sweep-and-reclaim.

### C. Mechanism
If participants keep trading at a new price, value moved; if the probe finds no counterparties, responsive trade
pushes price back. On OHLCV only the closes are seen, not whether volume built (atlas 07 "proxy limitations").

### D. Mathematics
For reference R and side s [atlas 07 "Acceptance and rejection"]:
- n_acc = consecutive closes with s·(C − R) > 0 on the acceptance clock (30-minute closes; every bar on ≥ 30m charts);
  ACCEPTED when n_acc ≥ 2. K@ the second close. L3.
- Time-share form: share of the last 60 minutes of closes beyond R ≥ 0.6. K@t. L3.
- Rejection: a probe beyond R whose close returns inside and is not followed by acceptance within 2 periods. L3.
- Engine form (KB06 §8): accepted = 3 closes beyond the level, terminal; failed = a strict re-close back through
  within 5 engine bars on internal breaks [ARCH R-80; MATH F-09]. AMT adds a name, not a second state.

### E. Data
OHLC; a 30-minute clock (`request.security(sym, "30", close[1], lookahead = barmerge.lookahead_on)` on charts < 30m).

### F. Implementation
One lifecycle state per level, owned by M06 (pools) and M03 (structure breaks). The AMT label "VALUE ▲ accepted above"
is a Detailed-row word in M25. Zero weight.

### G. Reliability — results
- Within the same bar's candidates, after ≥ 3 hourly closes beyond the composite VA, targets farther from value: CME
  48 h −2.7 pp (z −1.4), 120 h −4.3 (z −2.0), 240 h −3.2 (z −1.5); BTC 120 h +2.3 (z +1.6) [study: amt_profile B4].
  **The sign flips by asset class.**
- Accepted IB extension at 11:00 → 2× IB before the IB midpoint: −3.8 ± 3.7 pp (n 167, NQ-P); −7.8 ± 9.6 (n 34,
  CME-R) [R3b-T3].
- Close-based breakouts come back inside within 5 bars 53-62% of the time (null 48-53%) [study: price_action §0 item 9].
- E7: failed breaks are the modal outcome (49-58% of close breaks), +4.8 to +7.7 pp above the null, mostly BTC
  [E7; LEDGER row 27]. Detail in KB06 §8.

### H. Failure
Reading acceptance as "continuation is likely" (G); counting acceptance, initiative location and open location as
three confirmations (one input set, §5).

### I. Validation
AMT-X5: EXT_FROM_VALUE as a zero-prior ledger bit under AMT-2; a fixed default needs the same sign, |lift − 1| ≥ 0.03
and a CI excluding 1 on ≥ 2 asset classes. Expected to fail because the sign is unstable [atlas 07 §8]. Not run.

### J. APEX integration
**M06/M03** (states), **M25** (name). No weight in M17/M23, because the sign is asset-dependent (G).

### K. Sources
[atlas 07 "Acceptance and rejection"]; [study: amt_profile §1.1, B4, B6]; [R3b-T3]; [E7]; [LEDGER row 27]; [ARCH R-80];
Dalton (1990) [PH].

---

## 5. Initiative and responsive activity

### A. Concept
Buying above value is **initiative**, buying below value **responsive**; mirrors for selling. Responsive activity at
the value edges keeps balance; initiative activity beyond value starts imbalance.

### B. Foundation
Dalton (1990) [PH]. The order-flow reading (who was the aggressor) is not observable on OHLCV; candle "delta" proxies
add nothing beyond the bar's own return [E10 Q4; KB11 §11; LEDGER row 117].

### C. Mechanism
Initiative participants accept worse prices because they believe value changed; responsive participants supply
liquidity at prices they consider cheap or rich. The label can only say **where** price was accepted, not **who**
traded: it cannot separate a short squeeze (responsive covering) from new initiative buying.

### D. Mathematics
Location-based only, with prior value [VAL₀, VAH₀] [atlas 07 "Initiative and responsive"]:
- INITIATIVE ▲: ACCEPTED above VAH₀, or the session opens above VAH₀ and the A period stays outside the VA;
- RESPONSIVE ▲: a probe below VAL₀ then ACCEPTED back inside (2 closes on the 30-minute clock);
- mirrors for ▼. K@ the acceptance close. Evidence level **L3 as a location label; L5 if worded as order flow.**

### E. Data
OHLC and the prior session's VA (or the prior range when there is no volume).

### F. Implementation
At most a Detailed-row word "initiative ▲ (location)" in M25. Never a vote.

### G. Reliability — results
- [R3b-T2] Directional opens by location, A-extreme race excess over G (NQ-P): outside the prior range +6.2 ± 2.0 pp
  (n 197), outside the VA but inside the range +4.3 ± 2.9 (n 113), inside the VA −1.2 ± 2.8 (n 155). CME-R: outside the
  range −5.1 ± 5.0 (n 74). Not replicated.
- Composite failures and acceptance: null or sign-flipping [study: amt_profile B3, B4].

### H. Failure
Treating the label as aggressor data or as a direction vote; counting it with acceptance and open location.

### I. Validation
Included in AMT-X1 (open location) and AMT-X5 (EXT_FROM_VALUE). Not run.

### J. APEX integration
**M25** label only. Not used in M17/M18/M23, because it is a re-expression of acceptance plus location (§4, §8).

### K. Sources
[atlas 07 "Initiative and responsive"]; [R3b-T2]; [E10 Q4]; [LEDGER row 117]; Dalton (1990) [PH].

---

## 6. Failed auctions and the 80% rule

### A. Concept
A **failed auction** attempts to auction beyond a reference (VA edge, prior extreme, IB) and finds no acceptance;
Dalton expects it to auction toward the other side. The **80% rule**: open outside the prior VA, then two consecutive
30-minute periods back inside → "80%" chance of reaching the opposite VA edge.

### B. Foundation
Dalton [PH]; the 80% rule's attribution to Dalton Capital "Profile Reports" is **unverified** [study: amt_profile
§1.13]. A Brooks figure ("80% of breakout attempts fail") is a different object (KB10 §5).

### C. Mechanism
Claimed: trapped breakout traders exit and responsive traders extend the move through value. Equally plausible: the
probe released the stops and price keeps diffusing. Only the second is consistent with G below.

### D. Mathematics
Three operationalisations [atlas 07 "Failed auction"; E16 §A.3]:
- composite look above/below and fail: 1-3 hourly closes beyond the composite VA, then a close back inside; target the
  far VA edge within 30 bars;
- 80% rule (E16 **RG_VAROT**): some close of the day below VAL_p, then the first time C_{t−1} and C_t are both inside
  [VAL_p, VAH_p]; stop min(L_{t−5..t}) − buffer; target VAH_p;
- failed IB extension [R3b-T3]: by 11:00 a one-sided IB break with C_11 back inside; target the opposite IB extreme,
  stop the broken extreme + 0.25·IBR.
All L3 events; the rotation claim is L4.

### E. Data
OHLC, prior VA (volume) or IB (session clock).

### F. Implementation
The event survives as the lifecycle state "Rejected / failed break" (M06/M03), zero weight. No rotation target.

### G. Reliability — results
- 80% rule, hourly 2-period version: far edge 9/36 (25.0%) ES and 9/32 (28.1%) NQ vs base rates 28.7% / 27.2%
  [study-verified: tradeify, via amt_profile X3]. A's own test 61.9% vs a 54.0% matched baseline (n 42, z 1.2).
- **E16 RG_VAROT** (pre-registered, 5m development split, costs included): n 729, target hit 11.4% [9.3, 13.9], net
  +0.008 R [−0.088, +0.103], edge vs matched random entries +0.078 R [−0.027, +0.187] (p 0.068, not BH-significant);
  dropped as a setup [E16 T.1; LEDGER row 116]. The low hit rate is the geometry of a far target against a 5-bar stop
  (E16 B notes the matched hit-rate difference comes from D/S).
- Composite look above/below and fail → far VA edge: CME −2.9 / +3.4 pp (n.s.); BTC −4.0 (z −2.1) / −11.1 (z −5.6)
  [study: amt_profile B3].
- **Failed IB extension → opposite IB extreme: −8.3 ± 3.6 pp (n 155, NQ-P; hit 0.361 vs G 0.445)**; CME-R −2.9 ± 8.3
  (n 47) [R3b-T3]. The rotation claim is contradicted, not merely unsupported.

### H. Failure
Used as a rotation trade toward the other side; failure defined by a hand-picked close count (1-3 closes, 30 vs 60
minutes give different event sets).

### I. Validation
AMT-X3 (held-out ES/YM/RTY): keep the "no rotation rule" if the CI upper bound is < +2 pp. R10: at n 155 that needs an
estimate ≤ about −5 pp; at a true 0 it needs about 2,100 events, so failing the bound is not evidence for rotation
[atlas 07 §8]. Not run.

### J. APEX integration
**M06/M03** state, **M24** optional alert "failed extension (named, not traded)". EXCLUDE as a rule or target
[LEDGER row 116]. Redundant with KB06 failed breakout, KB07 sweep-reclaim, KB09 spring/upthrust: one object.

### K. Sources
[atlas 07 "Failed auction"]; [R3b-T3]; [E16 §A.3, T.1]; [LEDGER row 116]; [study: amt_profile §1.13, X3, E-OWN-4, B3];
tradeify, "Market Profile Explained With a 589 Session TPO Test" [PH, study-verified].

---

## 7. Value migration and volume migration

### A. Concept
Dalton's six two-day relationships between today's and yesterday's VA: higher, overlapping-higher, inside, outside,
overlapping-lower, lower. "Volume migration" (spec ∞4.2) is the movement of the developing POC through the session.

### B. Foundation
Dalton [PH]; atlas 07 [definition].

### C. Mechanism
Value moving up means participants accept higher prices. The question is whether that persists beyond what price
momentum already encodes.

### D. Mathematics
rel ∈ {higher, ovl-higher, inside, outside, ovl-lower, lower} from two completed VAs (K@ the session's last bar); a
developing version from the developing VA (provisional). Volume migration = Δ dPOC over the session in ADR units, K@t.
L3 (relationship), L4 if turned into a bias.

### E. Data
Two consecutive session profiles (volume or TPO).

### F. Implementation
Detailed-row word in M25 ("VALUE: overlapping-higher"), zero weight. Not computed when M11 is OFF.

### G. Reliability — results
- Which prior-day extreme is taken first is explained by the log distance ratio (logit z 16.5); value migration adds
  χ² 1.05 (df 2); close vs POC 0.17; close vs VA 5.58 with mean-reverting signs (n 1,273 sessions) [study: amt_profile
  E-OWN-10].
- The VA did not overlap the prior VA on 41.7% (ES) / 42.0% (NQ) of 588 sessions [study-verified: tradeify].
- dPOC direction over the first two hours vs the close: −0.5 pp [−3.0, +2.1] (n 1,482) [study-verified: ULTIMA].

### H. Failure
Used as a bias vote alongside momentum (the same information).

### I. Validation
None new (moderate null). If wanted, add rel as a stratum of the day-level PDH/PDL race [atlas 07].

### J. APEX integration
**M25** only. Not used in M17/M18, because it adds nothing beyond distance geometry (G).

### K. Sources
[atlas 07 "Value migration"]; [study: amt_profile §1.6, E-OWN-10, X1, X15].

---

## 8. The opening auction: open location, open types and overnight inventory

### A. Concept
Dalton reads the open against prior value: **inside value**, **outside value but inside the prior range**, **outside
the prior range** (greater potential imbalance). Four **open types** describe the first 30 minutes: **open-drive**
(OD, aggressive one-way auction that never returns to the open), **open-test-drive** (OTD, a test one way then a drive
the other), **open-rejection-reverse** (ORR, a move rejected back through the open), **open-auction** (OA, rotation
around the open). **Overnight inventory** is where the RTH open sits in the overnight range.

### B. Foundation
Dalton [PH]; exchange opening auctions for equities [DOC; KB02]; for index futures the 09:30 transition into RTH,
while Globex trades through [atlas 07]. KB04 §4 covers price discovery around the open. A second search found no
published hold-rate statistic for any open type [study: amt_profile §1.12].

### C. Mechanism
The open prices the overnight information; an open far from value means the market must find new value. OD is read as
other-timeframe conviction (L5 as wording).

### D. Mathematics
Pre-declared R3b-T2 rules at the 10:00 close (K@ the last A bar), R_A = H_A − L_A, xlo = (O − L_A)/R_A,
c = (C_A − L_A)/R_A, t_lo/t_hi = minutes of the A low/high [atlas 07 "Open types"]:
- OD ▲: xlo ≤ 0.10 and c ≥ 0.70;
- OTD ▲: 0.10 < xlo ≤ 0.40, t_lo < t_hi, c ≥ 0.70, C_A > O;
- ORR ▲: xlo > 0.40, t_lo < t_hi, C_A > O, c ≥ 0.50;
- mirrors ▼; everything else OA. Thresholds fixed before the run, not tuned; Dalton's definitions are verbal.
- Location: inVA if VAL₀ ≤ O ≤ VAH₀; inRange if PDL ≤ O ≤ PDH; else outRange.
- inv = (O_RTH − ON_mid)/(ONH − ONL), normally in [−0.5, 0.5]; na when ONH = ONL.
All L3 (events); "conviction" is L5.

### E. Data
≤ 30-minute bars aligned to 09:30 or 1-minute intrabars: `time()` tests the bar **open**, so on 1H CME charts the bar
containing 09:30-10:00 opens at 09:00 and the A period cannot be built [atlas 07 §6]. RTH must be an explicit
`time()` window because on futures TradingView's "regular" session is ETH [DOC `concepts/sessions.md`, via atlas 07].

### F. Implementation
M12 owns the 09:30 window and OR15/30 (OFF). Open type and location: RESEARCH-ONLY ledger strata (M21), a Detailed
label in M25 only after AMT-X1 passes.

### G. Reliability — results [R3b-T2, NQ-P, n 719]
| Type | share | A-extreme race: hit / G / excess ± SE | close beyond C_A vs logistic on the A move |
|---|---|---|---|
| OD | 19% (n 135) | 0.925 / 0.864 / **+0.062 ± 0.022** | +0.014 ± 0.044 |
| OTD | 28% (n 203) | 0.881 / 0.860 / +0.021 ± 0.022 | +0.036 ± 0.035 |
| ORR | 18% (n 129) | 0.829 / 0.809 / +0.021 ± 0.032 | −0.017 ± 0.044 |
| OA | 35% (n 252) | up-first 0.520 vs G 0.523 | — |

- Multiplicity: OD z 2.82, p 0.0048, ×15 = 0.072 (fails Bonferroni); directional outRange z ≈ 3.1, adjusted ≈ 0.03,
  but 60 of the 135 OD sessions opened outRange (overlapping cells) [atlas 07 R10].
- Replication CME-R (45 days): OD −5.4 ± 7.0 (n 28), all directional −1.8 ± 3.6 (n 136). Underpowered, point
  estimates disagree.
- Continuation 10:00 → 16:00 is predicted by the A-period move itself (logistic slope +0.379 per ADR, NQ-P); open types
  add little beyond it.
- Overnight extremes as targets: ONH +0.9, ONL +1.9 pp vs clock-matched random (n.s.) [study: amt_profile E-OWN-3].
- The directionless US cash-open window (20-minute windows starting 09:20-09:59 take the prior 60-minute extreme far
  more often than a variance clock predicts) is variance timing, owned by KB08 §8 and E8; OD's race is a directional
  refinement of the same window and must not be counted as separate evidence [atlas 07 "Open types"].

### H. Failure
Using any open type as a direction signal; drift bias (NQ 2022-25 P(up 10:00 → 16:00) = 0.575: races against
driftless G favour up types; R3b-T2b split by direction to rule this out for OD: ▲ +6.0 ± 2.8, ▼ +6.3 ± 3.4).

### I. Validation
AMT-X1 (pre-registered design in atlas 07 §8): OD and directional outRange opens take the A extreme first ≥ +3 pp,
CI > 0, both directions, rules unchanged, on held-out data. R10 power: SE ≈ 0.255/√n_OD; I recomputed the arithmetic:
80% power at one-sided α 0.05 needs n_OD ≥ ((1.645 + 0.842)·0.255/0.062)² ≈ 105 OD events ≈ 553 sessions at a 19% OD
rate (atlas: "about 560"), and ≈ 418 OD events ≈ 2,200 sessions if the true effect is half. No such held-out data is on
hand (SPEC_RECONCILIATION data inventory: CME 1-minute covers about 5 weeks in 2026).

### J. APEX integration
**M12** (windows), **M21** (ledger strata, RESEARCH-ONLY), **M25** (label only after AMT-X1). Not in M17/M18/M23,
because the one positive cell is unreplicated and the continuation outcome adds nothing beyond the A move.

### K. Sources
[atlas 07 "Opening auction", "Open types", "Overnight inventory"]; [R3b-T2], [R3b-T2b]; [study: amt_profile §1.12,
§1.14, E-OWN-3]; [study: session_stats §1.10, §2.9]; KB04 §4; KB08 §8; Dalton (1990) [PH]; open-type practitioner pages
(LuxAlgo, paracurve, trenddaytrading) [PH, via the study, not re-opened].

---

## 9. Initial balance, range extension, trend auctions and day types

### A. Concept
The **initial balance** (IB) is the first RTH hour (A + B periods); **range extension** is trade beyond it. Dalton's
**day types** classify the completed session by how far and on which sides the IB was extended: non-trend, normal,
normal variation, neutral, trend, double distribution. A **trend auction** opens near one extreme, closes near the
other and extends well beyond the IB with shallow retracements.

### B. Foundation
Dalton [PH]; day-type table via the TradingView documentation and tradeify [study: amt_profile §1.11]; intraday
momentum (first half-hour return predicts the last half-hour return; Gao, Han, Li & Zhou 2018, *J. Financial
Economics* 129(2):394-414) [PR, study-verified]; Brownian range geometry [EDU].

### C. Mechanism
The IB is a one-hour sample of a 6.5-hour session. A sample of a diffusion's first part is almost always exceeded
later, and extension size scales with the day's volatility, so most day-type frequencies are fixed by the volatility
path before any "other-timeframe participation" is invoked. The testable AMT claim is that trend days (one-sided
conviction) occur **more often than that geometry implies**.

### D. Mathematics
IBH/IBL/IBR from bars opening 09:30-10:29 ET (K@ the close of the last IB bar). With e⁺ = max(0, H − IBH),
e⁻ = max(0, IBL − L) at the close [atlas 07 "Trend-day behaviour and day types"]:
- non-trend: e⁺ = e⁻ = 0; neutral: both > 0;
- one-sided with x = max(e⁺, e⁻): normal variation if x ≤ IBR; trend if x > IBR and the close lies within 20% of the
  day's range of the extended extreme; otherwise "large extension, no extreme close".
L3 at the close. The live "trend-day state" (one-sided accepted extension, ≥ 80% of bars on one side of VWAP since
10:00, |RF*| ≥ 0.5) is L4 and its four inputs are correlated.

### E. Data
≤ 30m charts aligned to 09:30, or intrabars; short (holiday) sessions must be suppressed (R3b uses ≥ 380 one-minute
bars).

### F. Implementation
M12: IB lines OFF by default; the extension multiple and the day type so far are Detailed-row values (M25); an "IB
break" alert is optional (M24). Not a pool family: IB levels that coincide with pools are named, not counted twice.

### G. Reliability — results
**[A1-chk] Day types against a volatility-path null (new).** `checks/a1_daytype_signflip_null.py`, run 2026-12-11 on
NQ 1-minute RTH 2022-12-26 → 2025-12-11 (735 sessions with ≥ 380 bars and a 09:30 bar; R3b-T2's 719 additionally
needed a prior session). Null: each minute bar with its gap is mirrored about its open with probability 1/2 (200
replications), which keeps every minute's absolute move, the U-shaped clock and the day's volatility level, and
removes direction and sign dependence. Output `checks/a1_daytype_signflip_null.out.txt` (Phase 3b verifier: re-run
reproduces it byte for byte; the IB is the first 60 bars by order, and 1 of the 735 sessions has a missing minute
inside that window, an effect of at most 0.14 pp on any share):

| Day type at the close | observed | null mean | null 95% band | obs − null | p (two-sided, empirical) |
|---|---|---|---|---|---|
| normal variation | 0.548 | 0.492 | [0.461, 0.531] | +5.6 pp | 0.015 |
| neutral | 0.220 | 0.249 | [0.215, 0.279] | −2.9 pp | 0.100 |
| **trend** | **0.129** | **0.129** | [0.106, 0.154] | **0.0 pp** | 1.000 |
| large extension, no extreme close | 0.076 | 0.095 | [0.075, 0.116] | −1.9 pp | 0.095 |
| non-trend | 0.026 | 0.035 | [0.020, 0.050] | −0.9 pp | 0.189 |

Also: any IB break 0.974 vs null 0.965 [0.950, 0.980]; median extension 0.657 IBR vs 0.669; close in the top/bottom 20%
of the range 0.493 vs 0.467 [0.430, 0.501]. The observed frequencies reproduce R3b-T2 (54.5 / 22.3 / 13.1 / 7.8 / 2.4%)
within 0.4 pp. **Reading:** the trend-day share is exactly what the day's volatility path produces with random signs;
the IB break rate (the "96-98%" statistic) is geometry. The only cell outside its band is normal variation (+5.6 pp,
nominal p 0.015, Bonferroni ×5 = 0.075), with fewer neutral days: real sessions extend on two sides slightly less
often than sign-random paths. One instrument, one period; L2 measurement.

Earlier results:
- IB broken on 97.8% (ES) / 96.2% (NQ) of 2015-25 days; median extension 63.6% / 55.6% of IB; first break failed 34.0%
  [study-verified: tradingstats, via atlas 07].
- IB extremes as same-session targets: IBH −0.4, IBL +2.2 pp vs clock-matched random (n.s.) [study: amt_profile
  E-OWN-3].
- Accepted extension at 11:00 → 2× IB: −3.8 ± 3.7 pp (n 167) [R3b-T3].
- Intraday momentum: R² 1.6% in sample, 1.2% out of sample (SPY 1993-2013, Gao et al. 2018) [PR]; 0 of 14 MNQ
  intraday-momentum families pass after costs (Mesfin 2026, arXiv 2605.04004) [PRE, study-verified abstract].
- E16 **EX_ORB** (first close above the 09:30-10:00 range between 10:00 and 12:00, target ORH + OR width; 5m
  development): n 763, hit 0.280, net +0.005 R [−0.076, +0.087], edge vs matched random +0.007 R; dropped [E16 T.1].
- Internals add nothing to the price move by 10:00/10:30 for day-type classification (n 33) [study: x1_internals T1].

### H. Failure
Treating extension as continuation; a live day-type call as a forecast; the IB on 1H CME charts (not alignable;
tradeify's 2-hour "IB" is that artefact); comparing day-type frequencies across vendors with different IB windows.

### I. Validation
AMT-X9 (live trend-day state at 11:00 vs a logistic on the move so far; ≥ +5 pp on a test half) [atlas 07 §8]. The
A1 null should be the reference distribution for any future day-type claim, and should be re-run on ES/YM/RTY when
held-out data exist. Not run beyond A1.

### J. APEX integration
**M12** (IB window), **M25** (day type so far; IB lines OFF), **M24** (optional IB-break alert). Not used in
M16/M17/M23: the day-type distribution is volatility-path geometry ([A1-chk]) and REG already holds the volatility
state.

### K. Sources
[atlas 07 "Range extension", "Initial balance", "Trend-day behaviour", §6]; [R3b-T2], [R3b-T3]; **[A1-chk]**; [E16 T.1
EX_ORB]; [study: amt_profile §1.11, E-OWN-3, X5]; [study: x1_internals T1]; Gao, Han, Li & Zhou (2018), "Market
intraday momentum", *JFE* 129(2):394-414 [PR, study-verified]; Mesfin (2026), arXiv 2605.04004 [PRE]; tradingstats.net
IB statistics [PH, study-verified].

---

## 10. Rotation and the rotation factor

### A. Concept
Rotation is the alternation of up and down auctions within balance. Dalton's **rotation factor** scores each
30-minute period against the previous: +1 for a higher high, +1 for a higher low, −1 for a lower high, −1 for a lower
low, summed over the session.

### B. Foundation
Dalton [PH]. The definition is **unverified** in project sources [atlas 07 §9].

### C. Mechanism
Rotational sessions are two-sided: responsive participants dominate and both edges are tested.

### D. Mathematics
rf_k = sgn(h_k − h_{k−1}) + sgn(l_k − l_{k−1}); RF = Σ rf_k; normalised RF* = RF / (2·(k − 1)) ∈ [−1, 1], na for k < 2
(the R10 correction: RF/(2k) could never reach ±1). "Rotational" if |RF*| ≤ 0.25 after ≥ 4 periods (an arbitrary
operationalisation). L2. The price-only analogue on any timeframe is ER (M08).

### E. Data
A 30-minute clock.

### F. Implementation
Data-window value at most (M26). Not computed in the engine by default.

### G. Reliability — results
- RF itself: untested.
- Balanced TICK tape (|30-min TICK mean| ≤ ~64): +6.2 pp [+1.1, +12.5] more "both nearest pools raided within 60
  min" than distance, clock and volatility predict (base 9%); weak, one of many tests [study: x1_internals T5].
- Efficiency terciles show no gradient for the same outcome [study: x1_internals T5].

### H. Failure
Added beside ER as an independent input (one construct).

### I. Validation
AMT-X7 (with κ). Not run.

### J. APEX integration
RESEARCH-ONLY (M26 value). Not used: M08/M16 carry the efficiency information.

### K. Sources
[atlas 07 "Rotation"]; [study: x1_internals §2.7, T5]; Dalton (1990) [PH, definition unverified].

---

## 11. Excess, single prints, poor highs and poor lows

### A. Concept
**Excess** (a tail): ≥ 2 single-print rows at the session extreme, read as the auction ending properly with aggressive
opposite activity. **Single prints**: rows with exactly one TPO inside the profile (fast one-way travel). A **poor
high/low** (unfinished auction): a flat extreme with ≥ 2 TPOs and no tail, which theory expects price to "repair".

### B. Foundation
Dalton [PH]; tradingstats single-print statistics [PH, study-verified].

### C. Mechanism
Claimed: a flat extreme means the auction did not find the other side, so it will return. Liquidity traders read the
same geometry as equal highs with resting stops (KB07 §3).

### D. Mathematics
From a TPO profile at tick rows [atlas 07]: single rows {r : TPO(r) = 1} in runs ≥ 2 not touching the extremes; tail =
a run of single rows ending at the top (bottom) row, length ≥ 2; poor high = TPO(top row) ≥ 2, or the bar proxy "≥ 2
separated bars within max(0.10·A, 2τ) of the session high". K@ the session end. L2/L3. Row size dominates: at 80 rows
per range almost every extreme has a 2-row tail.

### E. Data
≤ 30-minute bars; tick rows.

### F. Implementation
Poor high/low = a **name** on the existing EQH/EQL pool at a session extreme (M04 source, weight 0 [LEDGER row 30;
C-19]). Single prints: only if a TPO engine is built (it is not; M11 is a volume estimate).

### G. Reliability — results
- Single prints (NQ/ES/YM/RTY 2014-26, 3,847 zones, **no baseline**): full fill D+1 32-39%, D+5 63-67%, D+10 74-76%
  [study-verified: tradingstats]. A's baseline test of mid-profile single prints: full fill 53.1% vs 63.9% baseline
  (−10.8 pp, n 98) [study: amt_profile E-OWN-6].
- Poor highs/lows: CME hourly proxy +1.6 pp (z 1.1, n 851); BTC flat PDH/PDL −2.2 pp vs plain −1.8; NQ practitioner
  +1.0 pp [−2.8, +4.8] vs tailed extremes [study: amt_profile E-OWN-5, B5; study-verified: ULTIMA M2.09].

### H. Failure
Single prints as magnets ("they get filled": fill statistics without a baseline are what random levels also do);
a repair bonus for poor extremes.

### I. Validation
None new (null in CME, BTC and external tests).

### J. APEX integration
**M04** (EQH/EQL pool, name only), **M25**. No weight, because three independent tests are null.

### K. Sources
[atlas 07 "Single prints", "Poor highs"]; [study: amt_profile §1.9, §1.10, E-OWN-5, E-OWN-6, B5, X7, X9]; [LEDGER row 30,
C-19]; KB07 §3.

---

## 12. High- and low-volume nodes and the path cost

### A. Concept
HVNs are local peaks of the volume distribution (agreement), LVNs troughs (fast travel). AMT practice says price
moves quickly through LVNs, stalls at HVNs and rejects at LVN edges.

### B. Foundation
At book scale, large price changes occur at gaps in the order book (Farmer, Gillemot, Lillo, Mike & Sen 2004,
"What really causes large price changes?", *Quantitative Finance* 4(4):383-397) [PR; reference web-verified in
Phase 3b, content as recorded]; a bar-scale LVN is only a proxy for a book gap.

### C. Mechanism
If little traded at a price, few resting orders may sit there, so price crosses it with less resistance. That is a
statement about the book at the time, not about a historical profile hours later.

### D. Mathematics
E10 H3.2 [E10 §A5]: rows smoothed 1-2-1; LVN band = maximal run of 1-6 interior rows with smoothed volume ≤ 0.30 × POC
volume; control bands = runs of the same width with volume in [0.5, 1.0] × POC; entry = first 1-minute bar meeting the
band with the previous close outside; outcome = far edge within 15 minutes. v2's path cost multiplied a target's
score by ×1.10 behind a thin path and ×0.85 behind a thick one [LEDGER row 115]. L2 (band), L4 (path claim).

### E. Data
1-minute profiles (E10 used NQ RTH, 735 sessions).

### F. Implementation
**No path cost** (neutral ×1.00) [LEDGER C-18; ARCH §3.1 row 11 "no path cost"]. LVN display OPTIONAL-OFF with an
honest tooltip (AMT-4).

### G. Reliability — results
- **E10 H3.2 (pre-registered):** OOS cross within 15 minutes LVN 0.492 (n 185) vs control 0.525 (n 486); stratified
  −0.9 pp [−9.1, +6.6]; IS +4.2 [−3.4, +12.5]. **FAIL.** Secondary (cross before retreating one row): −4.6 pp [−8.1,
  −1.2], **opposite** to the claim. Holm-adjusted p 1.000 [E10 B3, F1].
- Earlier, weaker designs: "+7-9% higher 15-minute volatility at LVN rows" (A) and a practitioner +7.9 pp [+0.5,
  +15.8] (n 794) [study: amt_profile §0 item 7]. E10 notes these are a different statistic and treats "price moves fast
  through LVNs" as unsupported at the band-crossing level.
- v2 path cost: the thin bonus was wrong-signed or null; 63-86% of "thin" targets lay beyond the composite range and
  were clamped onto tail rows; ranked within the same bar, truly thin paths were −5.5 pp (CME 120 h, z −2.6) [study:
  amt_profile §0 item 2].
- LVN rejection: +2.5 pp (CME, z 2.0), +1.6 (BTC); trough definition +1.7 / 0.0; HVN bounce +0.2 / +0.9 / +0.6
  (null) [study: amt_profile B8]. The independent HVN-pull test is also null: +0.8 pp [−0.1, +1.7] (n 10,908)
  [study: amt_profile X15].

### H. Failure
Any path multiplier keyed on a historical profile; LVN as invalidation anchor.

### I. Validation
Done (E10 Q3). The exploratory atlas proposal AMT-1 (×0.97 thin) is superseded by C-18's neutral ruling.

### J. APEX integration
**EXCLUDE** from M17 [LEDGER row 115, C-18]; LVN display **M25** OPTIONAL-OFF.

### K. Sources
[E10 §A5, B3, F1, §C item 3]; [atlas 07 "HVN/LVN"]; [study: amt_profile §0 items 2 and 7, B1-B2, B8]; [LEDGER row 115,
C-18]; KB11 §10; Farmer et al. (2004) [PR].

---

## 13. Profile levels and prior value as targets

### A. Concept
AMT practice treats the prior session's POC, the **naked** (untouched) POC, VA edges and IB/overnight extremes as
levels price is drawn back to ("unfinished business"). Separately, the prior session's settlement or value centre
may pull price back after a gap.

### B. Foundation
Practitioner folklore ("84-87% of naked POCs are revisited") [PH]. The prior-value pull is measured in the
`classic_levels` and `price_action` lenses; the gap literature is mixed: Grant, Wolf & Yu (2005, *J. Banking &
Finance* 29(5)) find opening reversals in index futures that weaken after costs [PR]; Plastun, Sibande, Gupta & Wohar
(2020, *N. Am. J. Econ. & Finance* 52:101177) find prices move in the gap's direction on US indices [PR,
study-verified].

### C. Mechanism
Any level at distance d is reached with the probability that the excursion exceeds d (S(d)), whatever its origin; a
level only matters if it beats S(d). The revisit folklore omits S(d).

### D. Mathematics
Naked POC: the POC of a completed session that no later bar's range has touched; retired on first touch. Outcome:
touched in the next RTH session; baseline S(d | side, volatility tercile) from the session's own maximum excursion
from the open [E10 §A5 H3.1]. Prior-value targets: settlement (`ticker.modify(..., settlement_as_close =
settlement_as_close.on)` [DOC, Pine v6 reference, via classic_levels]), prior-day mid, prior-day VWAP, with **touch** semantics, not a
strict trade-through [study: price_action §0 item 10]. L2 levels; "magnet" is L4.

### E. Data
Completed session profiles; daily settlement.

### F. Implementation
Profile levels: not a pool family (M04 does not insert them). Prior value: CL-4 / PA-2 / ICTPD-6 propose one
"prior-session value" object with touch semantics and a gap gate; KB10 §8 owns it.

### G. Reliability — results
- **E10 H3.1 (pre-registered):** naked RTH POC hit 0.179 vs baseline 0.185, excess −0.6 pp [−4.5, +3.1] (n 330, OOS);
  VAH −2.7 [−6.1, +0.7]; VAL +1.6 [−2.1, +5.5]. **FAIL** [E10 B3].
- CME prior POC within 5 sessions 83.6% vs 84.7% random; naked POCs aged ≥ 2 sessions 38.7% vs 43.4%; BTC naked POCs
  −2.7 pp (z −5.8) at 24 h; QQQ/SPY 85% vs 84% random (+1.9 pp [−0.5, +4.3]) [study: amt_profile §0 item 1].
- Prior-value pull (CME, H24, blended-unit baseline): settlement **+3.45 pp (z 3.7)**, prior-day mid / CPR BC +3.96
  (z 3.6), prior-day VWAP +2.84 (z 2.6), PP +2.27 (z 2.2); placebos near the prior close show about 0, so it is a
  value-centre effect [study: classic_levels §0 item 3]. Prior RTH close at 10:00 ET: +3.4 ± 1.3 pp (n 968), −5.3 ±
  3.1 pp under 0.5 ATR [study: price_action §0 item 10].
- Gaps ≥ 0.5 ATR fill +7.4 pp (CME futures, z 2.2) and +7.9 pp (NDX cash, z 4.5) [study: classic_levels §0 item 5].

### H. Failure
Naked POCs or VA edges as level sources; prior value inserted as a strict-trade-through pool (the measured effect is a
touch).

### I. Validation
H3.1 done. Prior-value target: not pre-registered anywhere in E-series; it is the one AMT-adjacent level effect worth
a pre-registered test (§19 Q2).

### J. APEX integration
Profile levels: **EXCLUDE** [LEDGER rows 114-116; ARCH §3.1 row 11]. Prior value: KB10 §8 (M12/M04 candidate,
RESEARCH-ONLY until tested).

### K. Sources
[E10 §A5, B3]; [atlas 07 "Naked POC", "Overnight inventory"]; [study: amt_profile §0, §1.7, B5, X2, X15]; [study:
classic_levels §0 items 3, 5, 8]; [study: price_action §0 item 10]; Grant, Wolf & Yu (2005) [PR]; Plastun, Sibande,
Gupta & Wohar (2020) [PR, study-verified]; ULTIMA "Volume & Time" lessons [PH, study-verified].

---

## 14. Market internals as auction participation

### A. Concept
NYSE TICK, ADD and VOLD describe breadth of participation; practitioners use them to classify the day and "confirm"
auctions.

### B. Foundation
Breadth and order-imbalance literature (Chordia, Roll & Subrahmanyam 2002, 2005, *JFE*) [PR, study-verified via
x1_internals].

### C. Mechanism
Breadth summarises concurrent stock-level order flow; index futures lead the cash market, so internals mostly lag ES
at bar scale [study: x1_internals §0].

### D. Mathematics
Balanced tape = |30-minute TICK mean| ≤ the sample's lower tercile (≈ 64). L1 series, L4 if modelled.

### E. Data
US index futures only; `request.security("USI:TICK", …)` with a freshness guard (CME data 10 minutes delayed without a
subscription) [atlas 07].

### F. Implementation
Owned by M14 (intermarket, optional reference readout OFF). AUCTION may show "tape balanced/one-sided" when fresh.

### G. Reliability — results
Day type from ADD/VOLD by 10:00-10:30 unrelated to the trend score (Spearman −0.12 … +0.13, n 33); balanced TICK
+6.2 pp [+1.1, +12.5] for "both pools raided" (weak) [study: x1_internals T1, T5].

### H. Failure
Fed into direction or draw.

### I. Validation
AMT-X6 (≥ 150 new aligned sessions; ≥ +3 pp). Not run.

### J. APEX integration
RESEARCH-ONLY (M14). Not in M17/M18/M23.

### K. Sources
[atlas 07 "Market internals"]; [study: x1_internals §0-§2]; Chordia, Roll & Subrahmanyam (2002, 2005) [PR,
study-verified].

---

## 15. The estimator every AMT ledger feature needs (AMT-2)

### A. Concept
A feature multiplier re-ranks candidates at a bar. A pooled lift (hits ÷ expected over all probes with the feature)
mixes "this feature ranks candidates" with "this feature appears in bars where every candidate over- or
under-performs", i.e. clock and volatility regimes.

### B. Foundation
Within-cluster demeaning (fixed effects) [EDU/PR; KB16]; the study's B6 demonstration.

### C. Mechanism
Centring each candidate's residual on its snapshot's mean residual removes any bar-level shift in the baseline to
first order.

### D. Mathematics
Every H bars snapshot all candidates with 0.25 ≤ d/A ≤ maxATR (a cohort). r̄ = mean(y − pBase); per bit b,
s_b = Σ_{i∈b}(y_i − pBase_i − r̄); accumulate fR += s_b, fV += s_b², fN += n_b, fE += Σ pBase_i; lift_b = 1 + fR/fE,
z_b = fR/√fV; gate |z| ≥ 2 and n ≥ 100; shrink w = n/(n + 60); bound ±15% [atlas 07 §4]. R10 caveats: within-cohort
distance bias (calibrate pBase in distance bands), repeated looks (hysteresis on at 2.5-3, off below 1.5-2),
multiplicity (|z| ≥ 3 for ~20 bits), n counted in mixed cohorts only. L2.

### E. Data
The candidate ledger (M21 probes).

### F. Implementation
M21. ARCH §10.6 learns no ICT feature lift, and LEDGER rows 114-116 give AMT features no weight, so AMT-2 is today a
**method** for Phase-6 research and any future gated bit, not a running engine component.

### G. Reliability — results
Pooled vs within-snapshot lifts: VP_OUT 0.85-0.92 vs 0.99-1.06; LVN_BAR (BTC) 0.60 vs 0.83; IN_VALUE 1.04-1.12 vs
0.97-1.03 [study: amt_profile B6].

### H. Failure
Pooled lifts reported as ranking power; a gate re-evaluated every bar without hysteresis.

### I. Validation
AMT-X5. Not run.

### J. APEX integration
**M21** (method). Applies equally to ICT, Wyckoff and classic-level bits.

### K. Sources
[atlas 07 §4, §7 item 1]; [study: amt_profile AMT-2, B6]; KB16.

---

## 16. Redundancy and data limits (summary)

AMT renames objects other modules own; count each once [atlas 07 §4]:

| AMT construct | Same information as | Owner |
|---|---|---|
| balance / imbalance, trend-day state, rotation | REG efficiency × volatility | M16 |
| acceptance / rejection, failed auction, 80% rule | failed/accepted break, sweep-reclaim, spring/upthrust | M03, M06 (KB06, KB07, KB09) |
| initiative / responsive | acceptance + open location | label only |
| IB, OR, overnight extremes | session extremes, OR pools | M12, M04 |
| POC, VA, HVN | VWAP and bands | M10 (KB11 §7-§9) |
| LVN, single prints | FVG, liquidity voids | M07 (KB08 §3) |
| poor high/low | equal highs/lows | M04 |
| value migration | momentum, PD bias | none (no bias vote) |

**Data limits** [atlas 07 §5-§6]: RTH-centric theory (the session is a choice on 23-hour futures, FX and crypto);
DST (use `time(tf, "0930-1600", "America/New_York")`); `time()` tests the bar open; half-days; roll weeks double
volume; FX tick volume is a different quantity; crypto volume is single-venue; no equity or options data on hand
(SPEC_RECONCILIATION).

---

## 17. Definition conflicts (this document's sources vs the engine)

| # | Topic | Readings | Which governs |
|---|---|---|---|
| D1 | Role of the profile engine | Atlas 07 §7 item 4: INCLUDE-CORE computation in VOLUME (M10) from ≤ 5-minute intrabars, display OFF. ARCH §3.1 row 11: M11 Auction Engine **OPTIONAL-OFF**, "session profile rows from chart bars ≤ 1h", "no targets, no path cost". | **ARCH.** This document follows it. |
| D2 | Path cost | Atlas 07 AMT-1: ×0.97 thin, ×1.00 thick and beyond-range. LEDGER C-18 after E10: neutral ×1.00 everywhere (EXCLUDE). | **LEDGER C-18 / ARCH.** |
| D3 | VA expansion rule | One-row expansion, ties up (atlas 07 §0; most platforms). CBOT/Sierra pair-row rule gives different VAH/VAL. | No engine ruling (M11 is OFF). Use one-row and say so in the tooltip. |
| D4 | IB window | Atlas 07: 09:30-10:30 ET. tradeify: the first two hourly periods 09:00-11:00 (an artefact of 1H CME bars). | Atlas 07 (09:30-10:30); M12 sessions are user-configurable [LEDGER C-24]. |
| D5 | Acceptance count | Atlas 07: 2 closes on the 30-minute clock (TPO rule). Study B4: ≥ 3 hourly closes. Engine: KB06's accepted break = 3 closes (N_a = 3), failed = re-close within 5 engine bars on I(3) breaks [ARCH R-80]. | **ARCH** for engine states; the AMT words are labels on them. |
| D6 | LVN speed | Atlas 07 / study: "faster through LVN" weak-positive (+7.9 pp practitioner; +7-9% 15-minute volatility). E10 H3.2: FAIL, secondary statistic opposite. | **E10** (pre-registered); treated as unsupported. |

---

## 18. Conclusions for APEX

1. AMT's value to the engine is mostly **negative knowledge**: profile levels are not magnets (E10 H3.1), LVNs are not
   fast lanes (E10 H3.2), failed auctions do not rotate (R3b-T3, E16 RG_VAROT), value migration is not a bias, and day
   types are volatility-path geometry ([A1-chk]).
2. Keep AMT as **vocabulary** over states other modules own (M16 regime, M03/M06 lifecycle, M12 sessions), shown in
   Detailed mode with zero weight.
3. The only level effect near AMT is the **prior-value pull** (settlement / prior-day mid, +3-4 pp, touch semantics),
   which belongs to KB10 §8 and needs a pre-registered test.
4. Every future AMT ledger bit must be estimated with cohort-demeaned lifts (AMT-2) against clock- and
   volatility-matched baselines.

---

## 19. Open questions

1. **Does OD's A-extreme effect exist on ES, YM and RTY with a long history?** AMT-X1 needs ≈ 553-2,200 sessions; the
   project has about 5 weeks of 2026 CME 1-minute data. Data need: ≥ 2 years of ES/YM/RTY 1-minute bars.
2. **Is the prior-value pull (settlement, prior-day mid) robust out of sample and across asset classes, with touch
   semantics?** Not pre-registered in any E-series experiment.
3. **Why does "normal variation" exceed the sign-flip null (+5.6 pp, [A1-chk]) while neutral days fall short?** A
   two-sided-extension deficit could reflect intraday mean reversion or the 2022-25 drift; it needs ES/YM/RTY and a
   null that keeps volatility clustering *and* a drift term.
4. **Do FX tick-volume profiles track 6E futures volume profiles better than TPO does?** It decides the FX default
   profile source (atlas 07 §8 Q2).
5. **Does the exchange opening auction (equities' official open) change open-type classification?** No equity data on
   hand.
6. **Can the 100K-intrabar coverage limit be bridged** by a coarser 5-minute profile beyond the 1-minute horizon without
   biasing ledger bits? Design question for any future M11 extension.
7. **Is the rotation factor (an unverified definition) or profile κ informative beyond ER and the volatility state?**
   AMT-X7, not run.

---

## 20. Sources

**Project experiments and tests (L2 measurements; tags as above).**
- `apex/research/experiments/E10_volume_vwap.md`: §A5 (H3.1, H3.2 definitions), B3 (results), B6 (X1 fidelity), F1
  (Holm), §C (conclusions); R10 "confirmed with corrections".
- `apex/research/experiments/E16_setups.md`: §A.3 (RG_VAROT, EX_ORB, RG_VWAP definitions), T.1 (development 5m table),
  headline and B.1; R10 sections.
- `apex/research/experiments/E7_structure_rules.md` (failed breaks; via KB06).
- Atlas 07 tests R3b-T1, R3b-T2, R3b-T2b, R3b-T3 as reported in `apex/MARKET_KNOWLEDGE_BASE/07_auction_market_theory.md`
  §3, §8 and its R10 review.
- **[A1-chk]** `05_AUCTION_THEORY/checks/a1_daytype_signflip_null.py` → `a1_daytype_signflip_null.out.txt` (run
  2026-12-11; command `python3 -I a1_daytype_signflip_null.py`; data
  `apex/validation/data/raw/nq-es-trader-5k-payout/data/Dataset_NQ_1min_2022_2025.csv`).

**Project documents (cited, not edited).** Atlas 07 (all entries named above), atlas 04 (range formation), atlas 14;
`dev-notes/study/amt_profile.final.md`, `classic_levels.final.md`, `price_action.final.md`, `x1_internals` (via atlas
07), `session_stats` (via atlas 07); `apex/APEX_ARCHITECTURE.md` §3.1 rows 10-12, 16, 21, R-80; `apex/APEX_MATHEMATICS.md`
F-09, F-21; EVIDENCE_LEDGER rows 27, 30, 114-117, C-18, C-19, C-24.

**Peer-reviewed [PR]** (verification status as recorded by the citing document):
- Gao, L., Han, Y., Li, S. Z., Zhou, G. (2018). Market intraday momentum. *Journal of Financial Economics* 129(2):
  394-414 [study-verified].
- Farmer, J. D., Gillemot, L., Lillo, F., Mike, S., Sen, A. (2004). What really causes large price changes?
  *Quantitative Finance* 4(4):383-397: large price changes occur at gaps in the order book [reference web-verified
  in Phase 3b; content not re-opened].
- Grant, Wolf & Yu (2005). *Journal of Banking & Finance* 29(5):1311-1327 (S&P 500 futures, Nov 1987-Sep 2002:
  reversals after large opening moves, sharply weaker after a bid-ask cost proxy) [study-verified].
- Fung, A. K.-W., Mok, D. M. Y., Lam, K. (2000). Intraday price reversals for index futures in the US and Hong
  Kong. *Journal of Banking & Finance* 24(7):1179-1201 (reversals after large opening moves) [study-verified].
- Plastun, A., Sibande, X., Gupta, R., Wohar, M. (2020). Price gap anomaly in the US stock market: the whole story.
  *North American Journal of Economics and Finance* 52:101177 [study-verified].
- Chordia, T., Roll, R., Subrahmanyam, A. (2002). Order imbalance, liquidity, and market returns. *Journal of
  Financial Economics* 65(1), 111-130 [search-verified by the Phase 3b verifier, below]; (2005). Evidence on the speed
  of convergence to market efficiency. *Journal of Financial Economics* 76(2), 271-292, doi:10.1016/j.jfineco.2004.06.004
  [publisher-verified 2026-12-17 by the CR-6 citation pass, which opened the ScienceDirect record]. Findings as
  recorded in x1_internals [study-verified].

**Preprints [PRE]:** Mesfin (2026), arXiv 2605.04004 (MNQ intraday momentum, gap fade) [study-verified abstract].

**Official documentation [DOC]:** TradingView Pine Script v6 manual (local mirror, as cited by atlas 07):
`writing_scripts/limitations.md` (intrabars, request calls, collections, loop time), `reference/request.md`
(`request.footprint`), `reference/chart.md` (visible-range re-execution), `concepts/sessions.md` (futures ETH is the
regular session); `ticker.modify(..., settlement_as_close = settlement_as_close.on)` (via classic_levels).

**Educational / practitioner [EDU/PH]:** Steidlmayer (CBOT Market Profile, 1985) and Dalton, *Mind Over Markets*
(1990), definitions via the study; tradeify, "Market Profile Explained With a 589 Session TPO Test"
[study-verified]; tradingstats.net IB and single-print statistics [study-verified]; ULTIMA "Volume & Time" lessons
M2.01, M2.03, M2.09 [study-verified]; LuxAlgo concept library, paracurve, trenddaytrading (open types, poor highs; not
re-opened). The rotation-factor definition and the 80% rule's attribution are **unverified**.

No web search was made for this document; every external citation is carried from a project document with the
verification status that document recorded.

**Phase 3b verifier note (2026-12-12).** The writer ran no web search. The verifier checked these references with
generic web searches (bibliographic details only; findings stay as recorded): Gao, Han, Li & Zhou (2018) JFE
129(2):394-414; Farmer et al. (2004) Quantitative Finance 4(4):383-397 (title added); Grant, Wolf & Yu (2005) JBF
29(5):1311-1327; Fung, Mok & Lam (2000) JBF 24(7):1179-1201 (title added); Plastun, Sibande, Gupta & Wohar (2020)
NAJEF 52:101177; Chordia, Roll & Subrahmanyam (2002) JFE 65(1):111-130; Mesfin (2026) arXiv 2605.04004 (14
OHLCV-based signal families on 5-minute MNQ, 2021-2025, no family survives). All resolve as cited.
