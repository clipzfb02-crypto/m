# 10 · Price action: bars, legs, projections, Brooks concepts, support and resistance, prior value and setups

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 10. Role: knowledge-base writer, price action. Scope: bar anatomy and close location,
legs and the directional-change overshoot law, measured moves and every projection family (AB=CD, Fibonacci, ICT
"standard deviations", Elliott, harmonics), Brooks's bias and context concepts, Dow theory, horizontal support and
resistance and level memory, prior close / settlement / gaps / prior value, classic reference levels (floor pivots,
period opens, VWAP as dynamic S/R, multi-timeframe levels, confluence), trendlines and regression channels, the
previous-higher-timeframe-candle race, price discovery, and the setup families of spec §19 read as price-action rules.
Key: `KB10_price_action`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` Part III ("Price action and market structure"; the
structure half is KB06), §11.3 (support and resistance: "horizontal levels, swing-based levels, dynamic support and
resistance, trendlines, channels, regression channels, range levels, VWAP, volume-based references, multi-timeframe
levels. Create objective scoring rather than relying on subjective drawing"), §19 (setup classification: every setup
needs a definition, context, trigger, confirmation, invalidation, horizon, target, historical performance and failure
conditions), §19.1-§19.3 (signal stages, persistence, abstention), §1.3 (evidence levels) and Part XXIII §31 (the A-K
template). Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§14 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH §n, R-n]**, `apex/APEX_MATHEMATICS.md` **[MATH F-n]** and
`36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]**.

**Companion documents (cross-referenced, not repeated):**
- `06_MARKET_STRUCTURE/MARKET_STRUCTURE.md` **[KB06]**: pivots, the ATR ZigZag as a structure tool (§2), break rules
  (§6), displacement (§11), failed breaks (§12), range boxes and compression (§13), exhaustion (§15). This document
  owns the *leg* as a projection and reach object; KB06 owns it as a structure object.
- `07_LIQUIDITY_THEORY/LIQUIDITY_THEORY.md` **[KB07]**: pools, the lifecycle, reach and the distance-matched baseline
  S(d) (§7), path resistance (§8), ranking (§9).
- `05_AUCTION_THEORY/AUCTION_THEORY.md` **[KB05]**: value, the opening auction and the initial balance (§8-§9), profile
  levels (§13). KB05 §13 hands the prior-value target to §8 here.
- `08_ICT_AND_SMC/ICT_AND_SMC.md` **[KB08]**: OTE and retracements (§6), the draw and daily bias (§7), ICT time, opens
  and IPDA (§8). ICT standard-deviation projections are not covered there; §4 here owns them.
- `09_WYCKOFF/WYCKOFF.md` **[KB09]**: climaxes (§4), cause and effect and point-and-figure counts (§8).
- `11_VOLUME_ANALYSIS/VOLUME_ANALYSIS.md` **[KB11]**: session, anchored and rolling VWAP (§7-§9), volume at price (§10).
- `04_PRICE_DISCOVERY/PRICE_DISCOVERY.md` **[KB04]**: price discovery in the microstructure sense (efficient price,
  information shares). §12 here uses the practitioner sense (no liquidity on the trend side).
- `16_ECONOMETRICS/ECONOMETRICS.md` **[KB16]** and `17_TIME_SERIES/TIME_SERIES.md` **[KB17]**: block bootstraps,
  multiple testing, trend persistence.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| Part III price action: bars, close location, bar strength | §2 |
| legs, swing size, "how far will this leg go" | §3 |
| measured moves and projections (Fibonacci, AB=CD, ICT SD, Elliott, harmonics) | §4 |
| Brooks context concepts; breakout continuation and failure | §5 |
| trend definition by swings (Dow) | §6 |
| ∞11.3 horizontal and swing-based levels; level memory | §7 |
| prior close, settlement, gaps, prior value (range and value levels) | §8 |
| ∞11.3 dynamic S/R, VWAP, MTF levels, classic pivots, opens, confluence | §9 |
| ∞11.3 trendlines, channels, regression channels | §10 |
| previous-HTF-candle race; PDH/PDL; close-location base rates | §11 |
| price discovery (no draw-side level) | §12 |
| ∞19 setup families; trend following, mean reversion, breakout, swing, scalping as price-action rules; ∞19.1-19.3 | §13 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 14 …]**, **[atlas 11 …]**, **[atlas 04 …]** | `apex/MARKET_KNOWLEDGE_BASE/` documents (frozen; cited by entry name, never edited). |
| **[E16 …]**, **[E3 …]**, **[E1 …]**, **[E2 …]**, **[E7 …]** | Pre-registered experiment reports in `apex/research/experiments/`, with their R10 sections. E2's results live in its `out/summary.md` and are quoted through the ledger. |
| **[study: x §n]** | `dev-notes/study/x.final.md` lens reports. The primary lenses here are `price_action` (tests T1-T6 by researcher A, B1-B3 by researcher B), `classic_levels`, `academic_sr` and `bias_dol` (through atlas 14). |
| **[P1-chk]** | This document's own check in `checks/` (§3 G, §13 D). |
| **[P1b-chk]** | The Phase 3b verifier's sub-step sensitivity of P1 part (A), in `checks/` (§3 G). |
| **L1-L5** | Evidence level, spec §1.3: L1 observed OHLCV/time; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact. |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint or working paper. |
| **[INST]** | Source class: research published by an official institution in its own series (here the Federal Reserve Bank of New York's *Economic Policy Review*). Not an academic refereed journal, so not [PR]; how the institution reviews its articles was not checked. Added by the X13 label audit, 2026-12-17. |
| **[study-verified]**, **[via search summary]**, **[unverified]** | Verification status as recorded by the citing lens. Not re-opened here. |
| **[publisher-verified 2026-12-17]** | The publisher's own page and full text were opened in the 2026-12-17 citation pass (CR-6/X13); venue, volume, issue, pages and any quoted figure were read there. |

**What this document does not repeat.** The `price_action` lens (about 1,000 lines) holds every test table, the Pine
sketches of PA-1…PA-5 and the full rejected list. `classic_levels` and `academic_sr` hold the reference-level and S/R
tests. Atlas 14 F9-F11 hold the previous-candle race. This document adds: (i) one A-K treatment per spec topic, with the
engine rule that governs; (ii) what E16, E3 and the ledger decided after the lenses were written; (iii) one check of my
own showing that the overshoot law, the leg-reach readout and the "swing R:R" arithmetic are random-walk geometry, and
that the overshoot scale depends on how the zigzag reads bars (§3 G, §13 D); (iv) the definition differences and which
governs (§14); (v) what is still unknown (§16).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Does a bar's shape predict the next bar's direction? | No. A close near the high puts the high near the next open, so the prior high is exceeded 75-89% of the time, but the next close is higher only 43-57% (base 45-56%). Close-location "pressure" proxies add nothing beyond the bar's own return. | [atlas 14 F10]; [LEDGER row 117] |
| 2 | How far does a leg run? | About one threshold beyond its confirmation price on average, exponentially distributed and memoryless: θ = mean overshoot/δ = 1.05-1.10 on real data. Brownian bars read by highs and lows give about 0.96 (k = 2) and 1.00 (k = 3) once each bar is simulated finely (P1's 32-sub-step bars give 1.04-1.06, a discretisation artefact), and 1.24-1.39 when the zigzag reads closes only. Real 2-ATR legs therefore sit between the Gaussian-bar null and the shuffled-real-bar null (1.17-1.21). | [study: price_action T1, B1]; **[P1-chk]**; **[P1b-chk]** |
| 3 | Is "will the leg reach the target before a δ pullback" predictable? | Yes, as geometry: P = ((δ − u)/δ)·e^(−y/δ) is calibrated within 0.5 pp for random levels on real data and within −0.1 to +1.6 pp on Brownian bars. It adds no targeting skill; pools beyond the extreme are reached 1-2 pp *less* than random levels. | [study: price_action B1]; **[P1-chk]** |
| 4 | Do measured moves, Fibonacci or ICT SD levels attract price? | No. Every ratio is reached at the random-level rate (−0.5 to +2.7 pp on 1h and 5m, flat across ratios; daily −0.4 to +4.2, about 690 events), with no stall at the level; no Fibonacci clustering in leg ratios beyond placebo bins. | [study: price_action T1, T2, L1, L2] |
| 5 | Do Brooks's probabilities hold? | Yes, because they are geometry: the "60% measured move" after a breakout plus follow-through is won 0.66 vs geometry 0.66. H2/L2, 20-gap bars and Always In carry no information beyond distance. "80% of breakout attempts fail" mixes two events. | [study: price_action T3, T4, B3, L11, L12] |
| 6 | Do horizontal S/R levels have memory? | In tick and FX data, slightly (Osler 2000: 60.8% vs 56.2%). On bars, against a null that keeps the volatility path: +1.5 to +3.0 pp at 1 minute, about 0 at 5 and 15 minutes. "Held often, holds again" is survivorship. | [study: academic_sr §0 items 1, 5] |
| 7 | Is there a real level effect anywhere? | One: a small pull back to the prior session's value (settlement +3.45 pp, prior-day mid +3.96, prior RTH close at 10:00 ET +3.4 ± 1.3) and large-gap fill (+7.4 to +7.9 pp). It is **not** in the ledger or the architecture yet. | [study: classic_levels §0 items 3, 5; price_action T5] |
| 8 | Floor pivots, opens, VWAP, confluence? | Pivots and opens at or below the random-level rate; the apparent weekly-pivot "barrier" is a volatility-unit artefact; confluence never helps; a frozen VWAP is a weak +1.5 pp magnet. | [study: classic_levels §0 items 1, 2, 4, 6]; [LEDGER rows 60, 111-113] |
| 9 | Trendlines and regression channels? | On a driftless random walk, the price-on-time slope is "significant" (\|t\| > 2) in 72-92% of windows, median R² 0.43-0.45: channels detect noise. | [atlas 11 §3.10] |
| 10 | Any price-action setup with positive expectancy? | No. E16: 59 setup × timeframe cells, 229,587 trades, 0 qualify; before costs every setup equals a random entry with the same stop and target geometry; confirmation changes participation, not expectancy. | [E16 B.1-B.3, B.7]; [LEDGER rows 178, 182] |

**What APEX should do.**
- **INCLUDE-CORE (geometry, zero direction weight):** observed levels only (PDH/PDL, PWH/PWL, PMH/PML, session
  extremes, swing pools, FVG edges; KB07) through M04; the zero-drift Expected Path; first-passage geometry in M17.
- **CONTEXT-ONLY:** setup-family tags in M19; the previous-HTF-candle race as a tooltip; close location and bar
  strength as attributes.
- **OPTIONAL-OFF:** opening gaps, opening-range levels, opens as anchors, session VWAP and its σ_u bands, round-number
  names, the "estimated pressure (proxy)" readout.
- **RESEARCH-ONLY:** the leg-reach readout (PA-3) and the prior-session value target (PA-2 / CL-4 / ICTPD-6), each
  behind a pre-registered test; measured-move and ICT −1 SD rules as shadow benchmark roles (PA-5).
- **EXCLUDE:** projection levels (measured moves, Fibonacci, ICT SD, Elliott, harmonics) as targets or confluence;
  any projected path or zigzag; trendlines and regression channels as levels or filters; the confluence pillar;
  touch-count, age or "tested level" bonuses; Brooks bias states (Always In, H2/L2) as direction votes; every setup
  as BUY/SELL.

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1):
- **M04 Liquidity Database:** the observed-level families (rows 36-56). Price action contributes no new family to
  the CORE set; opening gaps (row 50), opening-range levels (row 41), opens (row 51) and round-number names (row 49) are
  OPTIONAL-OFF.
- **M12 Session Engine:** RTH boundaries, prior-session close and settlement capture (the prerequisite of §8).
- **M13 Higher-Timeframe Engine:** previous-period candles (§11).
- **M17 DOL Ranking:** the first-passage race and the touch probability that every "will price get there" question in
  this document reduces to.
- **M19 Setup Engine:** setup-family tags (continuation / reversal / range / expansion / destination) as reason codes,
  never BUY/SELL (§13).
- **M20 Forecast Engine:** the zero-drift Expected Path P^E = C_t and the cone; "no zigzags; no separate projections"
  [ARCH §9.1].
- **M21 Calibration Engine:** where a research readout (PA-3) would be graded if it is ever built.
- **M22 Risk Assessment:** stop and target distances; the R:R arithmetic of §13 D.
- **M25 Visual Engine**, **M26 Debug & Diagnostics:** tooltips and data-window exports.
- **Not fed:** M18 receives no price-action direction input; M23 emits no setup-driven signal [LEDGER rows 152, 177,
  178].

**Notation** (lens §1; MATH):

| Symbol | Meaning |
|---|---|
| A | ATR(14), Wilder (`ta.atr`) |
| δ = k·A | directional-change (zigzag) threshold; k = 2 ≈ a Brooks "leg", k = 3 ≈ a swing |
| M, u, y | running extreme of the current leg; pullback so far u = side·(M − p) < δ; target distance beyond the extreme y = side·(T − M) |
| OS, θ | overshoot: distance from the confirmation price p(i) ∓ δ to the next pivot; θ = mean OS/δ |
| E, R | same-direction leg ratio L(i+2)/L(i) (AB vs CD); retracement ratio L(i+1)/L(i) |
| G = b/(a+b) | driftless geometry: P(target at distance a before stop at distance b) |
| S(d) | distance-matched baseline: P(a random level at distance d is reached), KB07 §7 |
| "taken" / "touched" | strict trade-through (liquidity) / ≥ or ≤ (projections, gap fill, prior value) |
| K@t | knowable at the close of bar t |

**Convention on "edge".** Every level claim here is graded against a level at the same distance in the same
volatility unit and, for session-anchored levels, at the same clock time. A raw hit rate is never evidence: the
lens's T5 shows that an all-hours baseline overstates the prior-close effect about 3× (+12.7 pp naive vs +3.4 pp
clock-matched) [study: price_action T5, §6].

---

## 2. Bars: close location, bar strength, intrabar order and pressure proxies

### A. Concept
A bar is (O, H, L, C, V). Price-action reading attaches meaning to its shape: the close location value
CLV = (C − L)/(H − L), body size relative to ATR, body/range ratio, colour, and patterns of one to three bars
(pin bars, engulfing bars, inside bars, hikkake).

### B. Foundation
Practitioner reading (Brooks's trend bars and reversal bars; candlestick pattern books) [PH]. The academic anchor for
objective pattern definitions is Lo, Mamaysky & Wang (2000, *J. Finance* 55(4)): kernel-smoothed extrema and automated
pattern detection; several patterns change the conditional return distribution but are not stand-alone profitable
[PR, study-verified via academic_sr S30].

### C. Mechanism
Geometric, not behavioural: a close near the high places the high a short distance from the next open, so it is
taken more often by distance alone [atlas 14 F10, L2]. "Buyers in control" is L5.

### D. Mathematics
- CLV bucket q = min(4, ⌊5·CLV⌋); undefined when H = L (skip) [atlas 14 F10].
- Brooks-strength proxy: body ≥ m·A (m = 1, 1.5, 2), body/range ≥ 0.6, close in the outer quarter, close beyond the
  prior 20-bar extreme [study: price_action §1.2, PA-4] (L3).
- Intrabar order on OHLC: unknown. Two conventions: the **candle-colour rule** (bullish bar O-L-H-C, bearish O-H-L-C)
  and the **stop-first rule** (when stop and target trade on one bar, the stop is assumed first).

### E. Data
OHLC; the CLV table needs one completed HTF period per booking.

### F. Implementation
No module consumes bar shape as direction. CLV is atlas 14's tooltip base rate (F10); bar strength is an attribute
(displacement, KB06 §11). M21/M23 ledgers resolve same-bar ties stop-first (E17 T6) [ARCH §12.8: "when both trade on one bar, stop first"; ARCH §18: v2's `f_step` candle-colour order replaced "for
comparability with the quoted record"].

### G. Reliability — results
- **CLV base rates:** after CLV ≥ 0.8 the prior high is exceeded in the next candle 75.3-89.0% of the time (NQ 1H
  0.842, n 2,870; S&P 500 D 0.753, n 1,614); after CLV ≥ 0.9, 78.6-94.1%. The next **close** is higher only 43-57%
  (base 45-56%) [atlas 14 F10; study: bias_dol §2.10] (L2).
- **Pressure proxies:** bar-sign and close-location "delta" add nothing beyond the bar's own return (ΔR² −0.020 to
  +0.018); against true Binance aggressor flow, 1-minute intrabars agree 55-64% and the hourly candle 62-66%
  (ΔR² ≤ 0.009) [LEDGER row 117] (L2).
- **Strong bars as continuation (Brooks):** 1-bar body ≥ 2 ATR wins its measured-move race +2.5 pp (1h, n 1,608) and
  +3.4 pp (5m, n 740) above geometry; nulls −0.6 / +0.2 pp; but per series the sign flips (1h ES −5.0, NQ −8.4, YM
  +4.4, BTC +4.2; 5m ES +6.8, NQ +9.1, CL −4.0) and daily is −3.4 pp (n 61). Body ≥ 1 ATR: −0.3 / +1.5 pp
  [study: price_action T3] (L3; weak).
- **Intrabar order:** the colour rule orders high and low correctly 88.1% vs 80.6% for open-first ordering (about
  140,000 CME bars) [LEDGER row 170; ARCH §18, WI P08] (L2).
- **Candlestick reversal patterns** (engulfing, pin bar, doji, hammer): **not tested in any project source**. The
  hikkake is recorded only as vendor statistics (Bulkowski about 60% target hits in bull markets) [study: bias_dol
  §1.5, PH, weak].

### H. Failure
Reading CLV or bar colour as direction; quoting "prior high taken 84%" without the distance baseline; treating a
close-location proxy as order flow (the spec forbids fabricated order flow) [LEDGER row 117].

### I. Validation
CLV: an exact offline recount of the Pine counts (atlas 14 F10; no edge test needed). Candlestick patterns: if ever
proposed, the E16 design (pattern bar as trigger, matched random entries with the same stop and target geometry,
costs) is the minimum; none is pre-registered.

### J. APEX integration
**M25** tooltip (CLV base rate, atlas 14 F10: INCLUDE-OPTIONAL; it has no ledger row, see §14 D9). Bar strength:
**M03/M07** attribute (KB06 §11). Pressure proxy: **EXCLUDE**; "estimated pressure (proxy)" **OPTIONAL-OFF**, weight 0
[LEDGER row 117]. Candlestick patterns: **not used**, because no project test exists and the one stand-alone result in
the literature is "not profitable" (Lo, Mamaysky & Wang 2000).

### K. Sources
[atlas 14 F10]; [study: bias_dol §1.5, §1.13, §2.10]; [study: price_action T3, §1.2, PA-4]; [LEDGER rows 117, 170];
[ARCH §12.8, §18]; [study: academic_sr §1.6, S30]; Lo, Mamaysky & Wang (2000) [PR].

---

## 3. Legs, the overshoot law and the leg-reach readout

### A. Concept
A **leg** is the move between two alternating pivots of an ATR zigzag (directional change, DC): in an up-leg, track the
running maximum M; the leg ends on the first bar whose low ≤ M − δ, δ = k·A. Two questions follow: how far does a leg
run beyond the point where it was confirmed (the overshoot), and will an in-progress leg reach a target before it
pulls back by δ (the leg-reach readout, lens PA-3).

### B. Foundation
- For driftless Brownian motion, the maximum gain before a drawdown of δ from the running maximum is **exponential with
  mean δ** (Taylor 1975; Lehoczky 1977); it is exponential for every δ iff μ/σ² is constant (Mayerhofer 2019, arXiv
  1909.13050) [PR/PRE as recorded by the lens; Taylor and Lehoczky not re-opened, cited through Mayerhofer].
- Glattfelder, Dupuis & Olsen (2011, *Quantitative Finance* 11(4):599-614): in 13 FX pairs (ticks, 2002-2007) the mean
  overshoot ≈ the threshold (E ≈ 1.04, C ≈ 1.06) and the total move ≈ 2δ; the overshoot takes about twice the DC time
  [PR, study-verified full text].
- Golub, Chliamovitch, Dupuis & Chopard (2016, *Algorithmic Finance* 5(1-2):3-19) via Glattfelder & Golub (2022, arXiv
  2204.02682): ω(δ) ~ Exp(δ), Var = δ²; "longer overshoots correspond to more illiquid markets" [PR / PRE,
  study-verified].

### C. Mechanism
None beyond path continuity. A memoryless exponential means the remaining run of a leg does not depend on how far it
has already run or on the previous leg's size (L2 measurement; "exhaustion" readings are L5).

### D. Mathematics
- **Overshoot:** OS = distance from the DC price p(i) ∓ δ to the next pivot; θ = E[OS]/δ; for continuous Brownian
  motion θ = 1, median 0.693, P(OS ≥ δ) = e^(−1) = 0.368.
- **Leg-reach readout (PA-3),** up-leg (side = +1), running extreme M, price p, u = M − p < δ, target T:
  - T beyond M (y = T − M > 0): P(T before a δ pullback) = ((δ − u)/δ)·exp(−y/(θδ)), θ = 1. The first factor is the
    martingale race back to M; the second is the exponential law.
  - T between p and M: a plain race against M − δ: P = (δ − u)/((δ − u) + (T − p)).
- **Information content:** the readout is a function of (u/δ, y/δ) only. It is informationally equivalent to distance
  from the running extreme plus pullback depth [study: price_action §1.9] (L4).

### E. Data
OHLC on confirmed bars; the zigzag must read bar **highs and lows** (lens §1.1: "a bar that sets a new extreme never
confirms"); A at each bar.

### F. Implementation
An O(1) zigzag on confirmed bars (lens §4 preamble); PA-3's `f_legReach` (lens §4). In APEX: not built (J).

### G. Reliability — results
- **Real data, k = 2** [study: price_action T1]: θ = 1.055 (1h), 1.095 (5m), 1.078 (daily); P(OS ≥ 1δ) 0.356 / 0.380 /
  0.391; at k = 3, θ = 1.051 / 1.080 / 1.038. The correlation between the previous same-direction leg (log) and OS is
  −0.034 to +0.026 in every set: **no leg memory** (L2; strong).
- **Per instrument** (1h, k = 2, GC excluded as contaminated): θ from 1.04 (ES) to 1.17 (RTY); across all sets the
  lens reports 0.96-1.41. Half-vs-half correlation across series +0.77; an online per-chart θ does not improve the
  Brier score [study: price_action §1.9, T1, B1 (e)].
- **By session hour (CME 1h):** P(OS ≥ 1δ) 0.327 (00-06 UTC) and 0.335 (06-09) vs 0.452 (09-12) and 0.444 (12-16): the
  readout is miscalibrated by about −4 to +9 pp per session bucket until δ is on a volatility clock [study:
  price_action B1 (b)] (L2).
- **The lens's null:** shuffled real bars give θ = 1.205 (1h), 1.172 (5m), 1.167 (daily) at k = 2, so real legs are
  "7-13% shorter than i.i.d. bars": mild mean reversion at the 2-ATR scale, absent at k = 3 (both about 1.05) [study:
  price_action §1.9, T1] (L4).
- **Readout calibration on real data** (predicted → observed): random levels 0.150 → 0.151 (1h, GC-free, n 39,466),
  0.158 → 0.162 (5m); pools beyond the extreme 0.297 → 0.278 (1h) and 0.310 → 0.305 (5m), i.e. pools 0.5-2.8 pp
  optimistic; pool Brier 0.1566 (1h) vs 0.2006 for a constant [study: price_action B1 (c)] (L4; moderate).
- **Pools vs random levels at the same y, same leg state:** −1 to −2 pp, negative in 14 of 18 real cells, positive in
  4 of 6 null cells; legs that reach a pool end within 0.5δ beyond it 0.343 vs 0.361 for random levels (1h) and
  0.363 vs 0.384 (5m): **no stop-run-then-reverse signature** [study: price_action B1 (c2), (d)] (L3; weak-moderate).
- **Check P1 (this document)** [P1-chk]. Driftless Gaussian path, 32 sub-steps per bar, 120,000 bars, ATR = s1/0.625,
  seed 20261211; no market data. Command: `cd apex/APEX_KNOWLEDGE_BASE/10_PRICE_ACTION/checks && python3 -I
  p1_leg_reach_geometry.py | tee p1_leg_reach_geometry.out.txt`. Output, part (A), θ / median / P(OS ≥ 1δ):

  | Zigzag reads | k = 2: legs, θ, median, P | k = 3: legs, θ, median, P |
  |---|---|---|
  | the sub-step path (continuous reference) | 10,162 · 1.087 · 0.756 · 0.398 | 4,750 · 1.064 · 0.727 · 0.389 |
  | bar closes only | 6,224 · **1.392** · 0.956 · 0.484 | 3,352 · **1.267** · 0.880 · 0.450 |
  | bar highs/lows, high first | 10,544 · 1.051 · 0.725 · 0.385 | 4,752 · 1.064 · 0.727 · 0.389 |
  | bar highs/lows, low first | 10,507 · 1.054 · 0.726 · 0.386 | 4,751 · 1.064 · 0.727 · 0.389 |

  Part (B), the readout with θ = 1 on in-leg bar closes, predicted / observed / difference:

  | y/δ | k = 2 (n 119,988) | k = 3 (n 119,977) |
  |---|---|---|
  | 0.25 | 0.528 / 0.533 / +0.45 pp | 0.525 / 0.524 / −0.11 pp |
  | 0.50 | 0.412 / 0.424 / +1.27 pp | 0.409 / 0.413 / +0.42 pp |
  | 1.00 | 0.250 / 0.266 / +1.60 pp | 0.248 / 0.256 / +0.77 pp |
  | 2.00 | 0.092 / 0.107 / +1.56 pp | 0.091 / 0.102 / +1.10 pp |

  At y = 0.5δ the readout is monotone and calibrated by quintile (k = 2: 0.175 → 0.195 … 0.591 → 0.597; k = 3:
  0.176 → 0.182 … 0.586 → 0.587). (Verifier precision: in part (B) the leg state M, u and the outcome are taken from
  the zigzag on the 32-sub-step path, sampled at bar closes, not from a bar-high/low zigzag.)

- **Check P1b (Phase 3b verifier)** [P1b-chk]. P1's own "continuous" row gives θ 1.087 / 1.064 rather than the
  1.000 of continuous Brownian motion, so 32 sub-steps per bar are not the continuous limit. P1b repeats part (A) with
  P1's functions at 32-2,048 sub-steps (200,000 bars, seed 20261211). Command: `cd
  apex/APEX_KNOWLEDGE_BASE/10_PRICE_ACTION/checks && python3 -I p1b_substep_sensitivity.py | tee
  p1b_substep_sensitivity.out.txt`. θ (standard error):

  | Sub-steps per bar | mean TR / s₁ | highs/lows, k = 2 | highs/lows, k = 3 | closes, k = 2 | closes, k = 3 |
  |---|---|---|---|---|---|
  | 32 | 1.401 | 1.037 (0.008) | 1.051 (0.011) | 1.376 (0.010) | 1.241 (0.013) |
  | 128 | 1.496 | 1.001 (0.007) | 1.033 (0.011) | 1.384 (0.010) | 1.254 (0.013) |
  | 512 | 1.546 | 0.969 (0.007) | 0.998 (0.011) | 1.355 (0.010) | 1.245 (0.013) |
  | 2,048 | 1.569 | 0.958 (0.007) | 0.995 (0.011) | 1.362 (0.010) | 1.244 (0.013) |

  At 2,048 sub-steps the simulated bars' true range matches the nominal ATR = s₁/0.625 (δ = 2.04 measured ATR at
  k = 2), so the fine-path rows are the Gaussian-bar null at the lens's δ.

  **Reading** (corrected by the Phase 3b verifier with P1b). (1) Finely simulated Brownian *bars* read by highs and
  lows give θ ≈ 0.96 at k = 2 and ≈ 1.00 at k = 3; P1's 1.05-1.06 is a 32-sub-step discretisation artefact (its own
  continuous row is 1.06-1.09 instead of 1.00). Real data (1.055-1.095 at k = 2, 1.038-1.080 at k = 3) therefore sit
  0.10-0.14 above Gaussian bars at k = 2 and 0.04-0.09 above at k = 3, and 0.08-0.15 below the lens's shuffled-real-bar
  null (θ 1.17-1.21, k = 2): real legs lie *between* the two nulls, which differ by 0.21-0.25δ. A plausible cause of
  that gap is the heavier-tailed range distribution of shuffled real bars (large bars jump further past the
  threshold), but this was not tested (L4). Whether real 2-ATR legs carry mild mean reversion therefore depends on
  the null; neither reading changes anything in the engine. (2) A zigzag that reads closes only gives θ 1.24-1.39
  (about 25-40% above θ = 1 at every sub-step count): a PA-3 readout built on closes would be miscalibrated against
  θ = 1. (3) The readout is calibrated on Brownian bars to within −0.1 to +1.6 pp; the small under-prediction growing
  with y comes from discreteness (the 32-sub-step reference path overshoots: its θ of 1.06-1.09 predicts the observed
  excess at y = 2δ almost exactly). On real data, random levels behave like Brownian bars (+0.1 to +0.4 pp) and
  pools are the only targets read optimistically.

### H. Failure
- Reading the readout as skill: it changes no target choice and is equivalent to distance plus pullback depth.
- Session-hour miscalibration on intraday futures (−4 to +9 pp) without a volatility clock.
- A closes-only zigzag (θ off by about 30%), and GC 1h test files that mix contracts (lens §6 hygiene note).
- Any "the leg is extended, a reversal is due" logic: the law is memoryless (KB06 §15). Volume and volatility peaks
  "around switching points" (Preis, Schneider & Stanley 2011) reproduce exactly in a Gaussian random walk, i.e. they
  are a selection artefact (Filimonov & Sornette 2011) [study: price_action L19].

### I. Validation
Not pre-registered in the E-series. If PA-3 is built: book (p_leg, outcome) per active target in the M21 ledger; pass
= reliability within ±3 pp per decile and per session tercile, prequential, block bootstrap by week (KB16). The
session-hour fix (δ on a volatility clock) needs its own test.

### J. APEX integration
**Not used in v1**, because ARCH §9.1 draws one zero-drift Expected Path ("no zigzags; no separate projections") and
M17 already owns the first-passage geometry that the readout restates. The ATR ZigZag is a display option only
(**OPTIONAL-OFF**, k = 3) [LEDGER row 22; C-16]. PA-3 is **RESEARCH-ONLY**: a Debug readout graded by M21 if a
pre-registered test passes.

### K. Sources
[study: price_action §1.1, §1.9, §1.10, T1, B1, PA-3, §6]; **[P1-chk]**; **[P1b-chk]**; [ARCH §9.1]; [LEDGER row 22; C-16]; KB06 §2,
§15; Glattfelder, Dupuis & Olsen (2011) [PR]; Glattfelder & Golub (2022) [PRE]; Golub et al. (2016) [PR]; Mayerhofer
(2019) [PR]; Filimonov & Sornette (2012) [PR]; Preis, Schneider & Stanley (2011) [PR]; Taylor (1975), Lehoczky (1977) [PR, cited through Mayerhofer, not re-opened].

---

## 4. Projections: measured moves, AB=CD, Fibonacci, ICT standard deviations, Elliott and harmonics

### A. Concept
A projection is a price computed from earlier swings and treated as a target or a reversal zone.

### B. Foundation and definitions (lens §1.2-§1.4)
- **AB=CD / "leg 1 = leg 2"** (Brooks: "a swing that is equal in size to a prior swing in the same direction"): bull
  case A (low) → B (high) → C (A < C < B), D = C + (B − A); harmonic variants f = 0.618 / 1.272 / 1.618 [PH].
- **Bulkowski measured move up / down:** 60% (MMU, bull markets) / 43% (MMD) success; target = corrective low +
  **half** the first leg; the full-leg target "only works 45% to 56% of the time"; deeper corrective retraces make a
  full second leg more likely (about 31,000 MMU and 21,000 MMD samples). Identified only once complete, so the rates
  condition on a second leg having started [EDU, via search summary].
- **Range-height measured move** (Bulkowski "measure rule", Wyckoff cause and effect, KB09 §8): Bulkowski now scales
  the height by a per-pattern percentage because the plain rule "works poorly" [EDU].
- **Fibonacci extensions** A + r·(B − A), r = 1.272, 1.618, 2.0, 2.618 [PH].
- **ICT "standard deviations":** B + g·(B − A) for g = −0.27, −0.62, −1, −2, −2.5, −4 of an anchor range (CBDR, Asian
  range, opening range, Judas leg). "Nothing statistical is computed"; no published hit rates exist [PH; lens §1.3, L22].
- **Elliott:** wave 3 = 1.618 × wave 1, wave 5 = wave 1, C = A; counts are relabelled after the fact [PH].
- **Harmonics:** XABCD ratio windows (Gartley D = 0.786 XA; Bat 0.886; Butterfly 1.272-1.618; Crab 1.618) [PH].

### C. Mechanism
None is documented. The only documented mechanism for where moves stop is order clustering at round numbers and known
S/R (Osler 2003; §7), not at ratios of earlier legs (L5 for every ratio claim).

### D. Mathematics
Bump index for clustering = n(ratio within ±3% of f) / (½·n(flanking bins f·[0.91, 0.97) ∪ (1.03, 1.09])); about 1
with no clustering, Poisson SE 0.06-0.08 [study: price_action T1]. Level test: hit within K bars vs the random-level
probability at the same distance, clustered SE in 2K-bar blocks [T2].

### E. Data
OHLC; zigzag pivots (§3).

### F. Implementation
PA-1 (a projection ladder only in price discovery, §12) and PA-5 (shadow roles) are the lens's only proposals.

### G. Reliability — results
- **Leg-ratio clustering:** no Fibonacci bump; indices 0.83-1.13 at Fibonacci and round ratios vs placebo ranges
  0.85-1.23 (daily, small n: 0.61-1.28); P(E ≥ 1) real 0.490-0.503 vs null 0.491-0.503 [study: price_action T1] (L2;
  strong).
- **Projection levels as targets** (1h k = 2, K = 30, about 7,600 events): edge vs random level −0.015 (prior swing B)
  … +0.004 (MM 1.0) … +0.007 (MM 1.272) … +0.006 (EXT −2); 1h k = 3, 5m and daily −0.004 to +0.042. The edge is the
  same at every ratio, i.e. post-reversal volatility clustering, not a level effect; the reaction after a touch is
  0.47-0.53 against a martingale 0.5, so **no stall** at the level [study: price_action T2] (L3; strong).
- **Literature:** Batchelor & Ramyar (2006), DJIA 1914/15-2002/03 with a stationary block bootstrap: "a few significant
  ratios … no more than would be expected by chance" [working paper, via search summary]; MQL5 statistics blog (2026),
  26,795 mechanical double tops/bottoms on four indices: 1.618 reached 67% vs 71% geometry (t −13.5), 2.0 35.5% vs
  34.8% (n.s.) [PH, weak-moderate]; Tradeify (2026), 263 legs: 64% fully retraced first, no Fibonacci bump [PH, weak].
- **Elliott:** CXO Advisory's guru grades put Prechter at 17-22% vs a 47% average, with CXO's own warning that the
  sample is very small [EDU, via search summary]; Westland (2024, *Scientific Reports* 14) found no Elliott-wave
  behaviour in NFT markets [PR, abstract] (L5 throughout).
- **Harmonics:** rare, small n (7-29 trades per pattern in one blog), no peer-reviewed test found [PH; none-weak].
- **Time symmetry** (bars A→B vs C→D): Spearman +0.24 to +0.42 real vs +0.29 in the shuffled null: the null
  reproduces it [study: price_action T4 (4)].

### H. Failure
Confluence counting ("three Fibonacci levels agree"); quoting Bulkowski's 60% as unconditional (it conditions on a
completed pattern); ICT SD bands "owed a touch"; using AB=CD time symmetry as an ETA.

### I. Validation
Done (T1, T2, L1, L2). PA-5's shadow roles would answer the user question "does APEX beat aiming at the measured
move?" per chart: role 6 = MM 1.0, role 7 = ICT −1 SD, graded like the nearest-candidate and random-candidate roles.

### J. APEX integration
**EXCLUDE** as targets, confluence anchors, path shapes or scores: no level effect, and ARCH §9.1 forbids separate
projections [ARCH §9.1; LEDGER rows 84 (OTE), 191 (bent and extrapolated paths)]. PA-5 shadow roles: **RESEARCH-ONLY**
(an M21 benchmark, not a candidate).

### K. Sources
[study: price_action §1.2-§1.4, §2.1 L1-L4, L9-L10, L14-L15, L22, T1, T2, T4, PA-5, §5]; [ARCH §9.1]; [LEDGER rows 84,
191]; KB08 §6; KB09 §8; Batchelor & Ramyar (2006) [working paper]; MQL5 blog (2026) [PH]; Tradeify (2026) [PH];
Bulkowski, thepatternsite.com MMU/MMD/MMRetrace/measure-rule pages [EDU]; Westland (2024) [PR]; CXO Advisory [EDU];
Gurrib, Nourani & Bhaskaran (2022, *Financial Innovation* 8) [PR, weak: a Fibonacci system with no random-level control].

---

## 5. Brooks concepts: breakouts, follow-through, second entries, gap bars, Always In and the "80% rule"

### A. Concept
Al Brooks's price-action vocabulary [PH]: a **measured move after a breakout** ("after a significant breakout there is
a 60% chance of a measured move up of the size of the breakout"); the **follow-through bar**; **second entries**
H1/H2 and L1/L2; **20 gap bars** (≥ 20 consecutive bars entirely beyond the EMA20; the first touch retests the
extreme); **Always In** ("if you had to be in the market now, long or short?"); **magnets** (measured-move targets,
breakout points, prior-day high/low/close, gaps); the **traders' equation** (probability × reward > (1 − probability) ×
risk).

### B. Foundation
Brooks, *Trading Price Action: Trends* and *Trading Price Action: Trading Ranges* (Wiley 2012), Part II "Magnets:
Support and Resistance" [PH, chapters located via search summary]; Brooks forum and flashcards [PH]. Brooks calls his
own numbers rough estimates ("40-60 rule") [via search summary].

### C. Mechanism
Brooks's probabilities are stated for brackets (stop and target) placed at structure. For a driftless path the
bracket's win probability is G = b/(a+b) whatever the setup; a "60%" bracket is one whose stop is 1.5× as far as its
target (L4).

### D. Mathematics
Race = target touched before a trade-through of the stop within 4K bars; diff = win − G; shuffled-bar nulls
[study: price_action T3]. Failed breakout proxy: a close beyond the prior 20-bar extreme that closes back inside within
5 bars [T4, B3].

### E. Data
OHLC; EMA20 for H2/L2 and gap bars.

### F. Implementation
No Brooks state is built. KB06 owns the failed break (M03 FB codes) and displacement.

### G. Reliability — results [study: price_action T3, T4, B3]
- **Breakout measured move + follow-through bar:** win 0.664 vs G 0.663 (1h, n 1,481); 0.662 vs 0.679 (5m): Brooks's
  "60%" is the geometry of the bracket. A forum member's own backtest: "about 50-52%" for every good breakout [PH].
  Requiring follow-through raises the win rate only through geometry (L3; moderate).
- **H2 / L2:** −1.1 pp (1h, n 451), +3.8 (5m, n 231), with nulls of +4.3 / −4.3: noise (L3).
- **20-gap-bar first EMA touch** vs a random level: −1.4 pp (1h, n 1,028), +1.3 (5m), +6.5 ± 4.0 (daily, n 120);
  forum estimate 70-75% is a raw rate [PH] (L3).
- **Always In** side's nearest pool taken first, minus geometry: +0.2 ± 0.5 pp (1h, n 10,169), +0.1 ± 0.6 (5m), −1.3 ±
  2.0 (daily): **zero side information** (L4; moderate).
- **Measuring gap** target vs random: 0.0 ± 0.6 pp (1h); +3.4 (5m, most likely the time-of-day confound) [T4 (3)].
- **Leg direction and reversal speed** carry no side or reach information; at a fresh 1h extreme the pool on the leg's
  side goes first −2.8 ± 0.9 pp (k = 2) and −4.3 ± 1.1 (k = 3) *less* often: mild reversion on 1h only, absent on 5m
  and daily [study: price_action B2] (L3; weak).
- **"80% of breakout attempts fail"** [CORRECTED by the lens]: it counts *attempts*, including probes that never close
  beyond the range; a real breakout "fails about 50%" [Brooks forum, MoneyShow; PH]. Measured on close-confirmed 20-bar
  breakouts: back inside within 5 bars 53-64% (1h 0.531-0.624, 5m 0.552-0.580, daily 0.564-0.636 by range width) vs
  nulls 0.48-0.53 [T4 (1)]. E7's close-rule breaks: failure is the modal outcome (49-58%), and "fails more than it
  extends" holds out of sample on BTC only [KB06 §12; LEDGER row 27] (L3).
- **Failed breakout → the other side:** the opposite edge is reached first at the geometry rate: +1.8 ± 0.8 pp (1h,
  n 3,198), −1.7 ± 0.8 (5m, equal to its null −1.3), +0.7 ± 1.9 (daily) [B3] (L3; moderate null).
- **Magnets:** the moving average is **not** a standalone Brooks magnet in that chapter (A had listed it); prior-day
  high/low/close and the day's open are magnets in his daily commentary [lens §1.5]. Measured: §8, §9, §11.

### H. Failure
Treating a geometry-driven win rate as an edge; quoting "80% fail" for close-confirmed breakouts; Always In as a bias
row; any rule that requires follow-through "for accuracy" (E16 B.7 shows confirmation changes participation, not
expectancy; §13).

### I. Validation
Done (T3, T4, B2, B3; E16 TC_BREAKOUT and RV_FAILBO, §13). PA-4 (a Brooks-strength displacement in the legacy draw
vector) is moot: the draw vector D is excluded [LEDGER row 152].

### J. APEX integration
**EXCLUDE** every Brooks state as a direction or probability input (Always In, H2/L2, follow-through, 20 gap bars,
measured-move bonus) [LEDGER rows 34, 100, 152; lens §5]. The traders' equation is M22's arithmetic (§13 D).
**M19** may tag "breakout", "failed breakout" and "pullback" families as reason codes; **M03** labels failed breaks
(CONTEXT-ONLY, KB06 §12).

### K. Sources
[study: price_action §1.2, §1.5, §2.1 L11-L13, T3, T4, B2, B3, PA-4, §5]; [LEDGER rows 27, 34, 100, 152]; KB06 §11-§12;
Brooks (2012), *Trading Price Action: Trends* and *Trading Ranges* (Wiley) [PH]; Brooks forum pages [PH, via search
summary].

---

## 6. Dow theory and with-trend legs

### A. Concept
A primary uptrend is a sequence of higher highs and higher lows until a failure swing breaks the prior low; two related
averages must confirm each other.

### B. Foundation
Brown, Goetzmann & Kumar (1998), "The Dow Theory: William Peter Hamilton's Track Record Reconsidered", *J. Finance*
53:1311-1333: Hamilton's calls 1902-1929 show high Sharpe ratios and positive alphas, and a neural-network extraction
was tested out of sample [PR, abstract study-verified]. The "+4.4 pp a year 1930-97" figure is from a university news
page and was not re-verified [unverified].

### C. Mechanism
Long-horizon trend persistence (KB17 §10; Schmidhuber 2021 finds trends revert at a critical significance across asset
classes from days to years, with no effect at intraday horizons [PRE]).

### D. Mathematics
Leg-level form [lens §1.6]: a with-trend leg is an up-leg from a higher low (zigzag p(i) > p(i−2)) or a down-leg from a
lower high; otherwise counter-trend.

### E. Data
Zigzag pivots; a second symbol for confirmation (the modern analogue is SMT, KB08).

### F. Implementation
M03's structure state is the engine's swing-sequence trend (KB06 §14); M08's ER20 trend state is descriptive.

### G. Reliability — results
- With-trend legs overshoot more than counter-trend legs: mean OS/δ 1.107 vs 1.044 (1h k = 2, GC-free, n 13,823); the
  real-minus-null contrast is +0.086δ and +2.6 pp P(OS ≥ 1δ); 1h k = 3 0.349 vs 0.328, 5m 0.382 vs 0.377 [study:
  price_action B1 (b)] (L2; weak). A with-trend θ (1.08 / 0.95) gives no Brier gain (≤ 0.0001) [B1 (e)].
- The structure state as a 20-bar direction is 2.1-3.7 pp **below** drift [E7 Q6; KB06 §14] (L4).

### H. Failure
Reading intraday HH/HL as a forecast; importing a century-scale result to 5-minute bars.

### I. Validation
Done at the engine horizon (E7 Q6, B1). Long-horizon Dow timing is out of the engine's scope.

### J. APEX integration
**CONTEXT-ONLY** through M03/M18 ("structure, not a forecast") [LEDGER rows 25, 34]. The with-trend leg flag:
**RESEARCH-ONLY** (a zero-prior feature in PA-5's list), because its effect is +2.6 pp on overshoot length, not
direction.

### K. Sources
[study: price_action §1.6, §2.1 L8, L20, B1]; [E7 Q6]; [LEDGER rows 25, 34]; KB06 §14; KB17 §10; Brown, Goetzmann &
Kumar (1998) [PR]; Schmidhuber (2021), *Physica A*, arXiv 2006.07847 [PR].

---

## 7. Horizontal support and resistance: barriers, memory, touches, age and round numbers

### A. Concept
A horizontal level (a prior swing, a range edge, a round number) is said to **support** or **resist**: price bounces
more often than chance, and a level that held before holds again.

### B. Foundation
- Osler (2000), "Support for resistance: technical analysis and intraday exchange rates", FRBNY *Economic Policy
  Review* 6(2):53-68: firm-published FX levels interrupted intraday trends 60.8% of the time vs 56.2% for 10,000 sets of
  arbitrary levels [INST, publisher-verified 2026-12-17: both figures are in the article's text and Table 8; the
  data are six firms' published levels for three currencies, 1996-98].
- Kavajecz & Odders-White (2004), "Technical Analysis and Liquidity Provision", *Review of Financial Studies*
  17(4):1043-1071: support and resistance coincide with limit-order-book depth (cointegrated for 84% of stocks at 5%;
  significant for 49-73%) [PR; numbers as researcher A read them, academic_sr S4].
- Osler (2003), "Currency orders and exchange rate dynamics: an explanation for the predictive success of technical
  analysis", *J. Finance* 58(5):1791-1819: take-profit orders cluster at round numbers (reversals), stop-loss orders
  just beyond them (acceleration) [PR]. Osler (2005), *J. Int. Money & Finance* 24(2): +0.27 to +2.35 hundredths of a
  percent extra move for 15 minutes to 2 hours after crossing FX round numbers, gone after 1-2 days [PR].
- Garzarelli et al. (2014, *Scientific Reports* 4:4487) and Chung & Bellotti (2021, arXiv 2101.07410): bounce
  probability rises with prior bounces at 45-90 s and 1-minute sampling [PR / PRE, study-verified full text].
- Zapranis & Tsinaslanidis (2012, *Applied Financial Economics* 22(19)): rule-based horizontal S/R on daily US stocks;
  support interrupts trends better than resistance, no excess return [PR].
- Round numbers as barriers, not magnets: De Grauwe & Decupere (1992, CEPR DP621); Donaldson & Kim (1993), "Price
  Barriers in the Dow Jones Industrial Average", *JFQA* 28(3):313-330; Aggarwal & Lucey (2007), "Psychological barriers
  in gold prices?", *Review of Financial Economics* 16:217-230 [PR].
- 52-week and all-time extremes as anchors at daily-to-monthly horizons: George & Hwang (2004, *J. Finance* 59(5));
  Huddart, Lang & Yetman (2009, *Management Science* 55(1)); Driessen, Lin & Van Hemert (2013, *Review of Finance*
  17(1)) [PR].

### C. Mechanism
Resting orders (take-profits at the level, stops beyond it) give a documented barrier-then-acceleration mechanism in FX
order books (Osler 2003, 2005) (L4 at bar resolution: no order book is observed).

### D. Mathematics
Strict null [study: academic_sr §0 item 1]: keep the bar order (hence the volatility path, seasonality and clustering)
and mirror each bar about its open at random, which destroys direction and hence level memory. Survivorship: the raw
hold rate after b_prev prior holds rises even in the null.

### E. Data
Bars from 1 minute to 1 hour; level formation and touch times.

### F. Implementation
Levels enter M04 as observed families (swing pools, session and period extremes; KB07 §3). Touches and age are
attributes, never weights [LEDGER rows 71, 72].

### G. Reliability — results [study: academic_sr §0]
- **Memory on bars:** a day-shuffle null gave +4.9 to +7.5 pp at 1 minute; the strict null leaves +1.5 to +3.0 pp
  (+2.7 pp, z 10, when the last bounce was under 15 minutes ago); 5m about 0 (+0.1), 15m −0.6. About two thirds of the
  naive effect was volatility clustering (L2; moderate).
- **Survivorship:** "held more often → holds again" rises about 14 pp from b_prev 1 to 5+ in the memoryless null too
  (L2).
- **Touch bonus:** reach does not rise with tests (−2.0 / −1.9 / −2.1 / −7.3 ± 3.6 pp for 0 / 1 / 2 / ≥ 3 tests);
  E3: touch counts ΔBrier −0.16 / −0.27 OOS, signs flip IS/OOS [LEDGER row 71] (L4).
- **Stale levels:** levels revisited after a long absence break slightly more often (−2 pp 1m, −2.5 pp 5m vs the strict
  null). Stale **pools** were reached 8-14 pp less (not hour-matched); E6, hour-matched, finds no age effect, "the one
  hit was clock composition" [LEDGER row 72; C-20] (L4).
- **Path crowding** (pools in front of the target) is mostly a staleness proxy and differs by market (BTC 1H positive,
  CME 1H negative) [academic_sr §0 item 4].
- **Leg terms:** pools beyond a running extreme are reached 1-2 pp less than random levels (§3 G): a weak barrier
  signature, consistent with Osler (2000).
- **Round numbers** sweep wicks stop short of them (−4 pp, lens §1.8 via OF-4); IPDA names ±0.8 pp vs random [LEDGER
  row 49].

### H. Failure
Testing against a null that destroys volatility clustering (inflates memory about 3×); survivorship read as strength;
a touch-count bonus; an age penalty measured without hour matching.

### I. Validation
ACAD-3 (two-stage ARRIVE vs THROUGH-given-ARRIVE ledger with feature buckets) is the right estimator if any S/R
feature is ever graded per chart; not pre-registered.

### J. APEX integration
Swing and period levels are **CORE** candidates with type weight 0 (M04; KB07). Touches: attribute, **EXCLUDE** as
weight [row 71]. Age: **EXCLUDE** as weight; expiry is a resource rule [row 72; C-20, which overrides academic_sr's
stale-pool penalty]. Round numbers: **OPTIONAL-OFF** naming only [row 49]. 52-week / all-time anchors (ACAD-6):
**RESEARCH-ONLY**, because their documented effect is at daily-to-monthly horizons in stocks and their intraday reach
value is untested.

### K. Sources
[study: academic_sr §0, §1.1-§1.8, §1.14, §2.1 S1-S30, ACAD-1…6]; [study: price_action §1.10-§1.11, B1]; [LEDGER rows
49, 71, 72; C-20]; KB07 §3, §7-§8; Osler (2000, 2003, 2005); Kavajecz & Odders-White (2004); Garzarelli et al. (2014);
Chung & Bellotti (2021); Zapranis & Tsinaslanidis (2012); De Grauwe & Decupere (1992); Donaldson & Kim (1993);
Aggarwal & Lucey (2007); George & Hwang (2004); Huddart, Lang & Yetman (2009); Driessen, Lin & Van Hemert (2013).

---

## 8. Prior close, settlement, gaps and prior value

### A. Concept
The previous regular session's close (for US index futures the 16:00 ET close), the exchange **settlement** (CME:
VWAP of 14:59:30-15:00:00 CT since 2020) and more generally the prior session's **value centre** (prior-day mid, CPR
bottom-central, prior-day VWAP, floor PP) as targets for the next session. ICT calls the prior-close reference the
"opening range gap" (ORG) [lens §1.7]. The gap is the distance from that reference to the next open.

### B. Foundation
- Practitioner gap statistics: fills are size-dependent and front-loaded into the first 30-60 minutes; SPY 0.10-0.25%
  gaps fill 77-85%, 0.5-1% gaps 33-42%; ES prior close touched on 58.1% of days (no baseline) [PH, via sibling lenses].
- Grant, Wolf & Yu (2005), "Intraday price reversals in the US stock index futures market: A 15-year study", *J.
  Banking & Finance* 29(5):1311-1327: opening reversals in index futures, stronger after large up opens and sharply
  weaker after bid-ask costs [PR, study-verified via search summary].
- Plastun, Sibande, Gupta & Wohar (2020), "Price gap anomaly in the US stock market: the whole story", *North American
  J. of Economics and Finance* 52:101177: on US indices 1928-2018 prices move in the gap's direction on gap days,
  "contrary to the myth that price gaps tend to get filled" [PR, study-verified via search summary].
- CME Group, Daily Settlement Price Determination Time Change FAQ (2020) [DOC].

### C. Mechanism
Unknown. Candidates: overnight inventory correction (KB05 §8), and the next session re-pricing around the prior
session's accepted value (KB05 §3). Placebo levels near the prior close show about 0 while placebos near the PP show
the same pull, so the object is the **prior value centre**, not the close as such [study: classic_levels §0 item 3]
(L4).

### D. Mathematics
- Outcome = **touch** (≥ / ≤), not a strict trade-through (`t5_pdc.py` line 56) [lens T5].
- Baseline = a random level at the same distance **and the same clock time** (baseH); an all-hours baseline overstates
  the effect about 3×.
- Gap gate (ICTPD-6, CL-4): a gap ≥ 0.5 ATR (or ≥ 0.10·PDR for the ledger's NDOG/NWOG row).

### E. Data
- Session-bounded bars; RTH boundaries.
- On 23-hour CME charts the RTH gap is not a chart gap. The Pine docs: "For futures, the 'Electronic trading hours'
  session *is* the regular session" [DOC, `concepts/sessions.md`, via lens §1.7].
- `time(tf, sess, tz)` tests the bar's **open** time and `time_close(tf, sess, tz)` its **close** time. On 1H with
  "0930-1600", the 09:00 bar is inside RTH by `time_close()` only [DOC, `reference/time.md`].
- Settlement as the daily close: `ticker.modify(tickerid, ..., settlement_as_close = settlement_as_close.on)` [DOC,
  Pine v6 reference, via classic_levels §0 item 8].

### F. Implementation
PA-2 / CL-4 / ICTPD-6 propose one object: kinds 8/9 (gap-fill above/below), src 13 = ORG/settlement. It is captured by
session time, has touch semantics and an optional gap gate, and uses no new `request.*` call for the close
[lens PA-2, §6].

### G. Reliability — results
- **Prior RTH close, 10:00 ET, one per day** (six CME instruments): hit 0.381 vs clock-matched 0.347, **+3.4 ± 1.3 pp**
  (K = 6, n 968); +3.5 ± 1.4 (K = 30); by distance +4.2 (0.5-1 ATR) and +4.8 (1-2 ATR) but **−5.3 ± 3.1** under 0.5
  ATR [study: price_action T5] (L3; moderate).
- **Prior value, CME, H24, blended-unit baseline:** settlement **+3.45 pp (z 3.7)**, prior-day mid / CPR BC **+3.96
  (z 3.6)**, prior-day VWAP +2.84 (z 2.6), PP +2.27 (z 2.2); BTC CPR TC +2.13 (z 3.6), PP +1.73 (z 2.4). Pools at
  matched distance sit at −2.5 pp, so value levels beat pools by about 5-6 pp [study: classic_levels §0 item 3] (L3;
  moderate).
- **Gaps ≥ 0.5 ATR:** CME futures +7.4 pp (z 2.2, n 188); NDX cash +7.9 (z 4.5), gap-downs +12.0, gap-ups about 0;
  small gaps no excess [classic_levels §0 item 5; LEDGER row 50] (L3).
- Three implementations on partly independent data agree; the lens raised the grade from weak-moderate to moderate
  [price_action T5 convergence note].
- **BTC "CME gap"** folklore is moot for new gaps since CME moved crypto futures to 24/7 trading on 29 May 2026
  [classic_levels §0 item 5; CME Group press release, DOC].

### H. Failure
Inserting the prior close as a liquidity pool with trade-through semantics (every test measured a touch); a naive
baseline; gaps under 0.5 ATR, where the effect reverses (−5.3 pp); treating it as direction (a 3-5 pp reach lift on a
target is not a side forecast).

### I. Validation
**Not pre-registered anywhere in the E-series** (KB05 §13 I). Proposed design: the PA-2 object on CME index futures
and BTC; outcome = touch within the session; baseline = S(d) at the same clock time and volatility tercile; gap and
no-gap strata; Holm across instruments; pass = a positive clock-matched lift with CI excluding 0 on ≥ 3 of 5
instruments out of sample.

### J. APEX integration
**RESEARCH-ONLY**: an M12-captured, M04-inserted candidate, behind the test in I. It has no ledger row and no ARCH
module entry today; this is the one price-action level effect worth a pre-registered test (§16 Q1). Opening gaps
(NDOG/NWOG ≥ 0.10·PDR, full fill): **OPTIONAL-OFF**, futures/equities only, pending ICT-E12 [LEDGER row 50].

### K. Sources
[study: price_action §1.7, T5, PA-2, §6]; [study: classic_levels §0 items 3, 5, 8, §1.10, CL-4]; [LEDGER row 50]; KB05
§8, §13; Grant, Wolf & Yu (2005) [PR]; Plastun, Sibande, Gupta & Wohar (2020) [PR]; Caporale & Plastun (2017,
*Investment Analysts Journal* 46(4)) [PR]; CME Group settlement FAQ (2020) and 24/7 crypto press release (2026) [DOC];
TradingView Pine v6 docs `concepts/sessions.md`, `reference/time.md`, `reference/ticker.md` [DOC].

---

## 9. Reference levels: floor pivots, period opens, the opening range, VWAP as dynamic S/R, MTF levels and confluence

### A. Concept
Formula levels drawn on every chart: floor pivots (Standard PP = (H + L + C)/3 with R1/S1…), Camarilla, Fibonacci,
Woodie and DeMark pivots, the central pivot range (CPR); period opens (day, week, month, quarter); the opening range
(OR15/OR30); session VWAP and its bands as **dynamic** S/R; and higher-timeframe extremes. **Confluence** counts how
many agree near a level.

### B. Foundation
Practitioner sources (Nick Scott's Camarilla 1989; Ochoa, *Secrets of a Pivot Boss*; vendor hit-rate pages) [PH, as
recorded by classic_levels §1]. Zarattini & Aziz (2023), "VWAP: The Holy Grail for Day Trading Systems", SSRN 4631351:
a VWAP trend filter on QQQ, +671% and Sharpe 2.1 (2018-Sep 2023); third parties report decay. That is a bias filter,
not a target claim [working paper, study-verified].

### C. Mechanism
None for formula levels beyond their distance from price. VWAP is a benchmark for execution, so it is touched for
mechanical reasons (L4).

### D. Mathematics
Distance-matched edges with a blended volatility unit (REG-1) and placebo levels at the same scale; weekly-scale
placebos (random prices inside the prior week's range; pivots shifted by 0.12-0.25 of the weekly range; pivots of
three weeks earlier) [study: classic_levels B1-B4].

### E. Data
D/W/M OHLC; session volume for VWAP (TWAP fallback labelled "no volume").

### F. Implementation
`ta.pivot_point_levels(type, anchor, developing)` returns 11 levels for six pivot families in one call [DOC, via
classic_levels §0 item 8]; `ta.vwap()`. No candidate family in M04.

### G. Reliability — results [study: classic_levels §0]
- **Floor-pivot families:** −3.0 to +1.2 pp vs the random-level rate (about 1,500 CME and 3,300 BTC days), the same as
  range-scaled placebos; within ±0.5 pp under the REG-1 unit (L3; moderate).
- **Opens on daily bars:** quarterly open −1.9 pp (z −3.8, 5 days), monthly open −3.2 pp (z −3.0, 20 days): reached
  *less* often. Prior month/quarter/year and 52-week extremes at baseline.
- **Weekly "barrier":** pools beyond weekly levels swept 2-6 pp less (z −5 to −7), but random prices inside the prior
  week's range give −6.70 pp (z −6.1) on CME. With volatility-unit and prior-week-range controls, real weekly levels
  add −0.006 logit (t −0.1) on CME; only BTC's weekly PP keeps −0.19 logit (t −2.9). A **volatility-unit artefact**,
  not a level effect (L4).
- **Confluence:** never positive. A weekly or monthly open within 0.35 ATR of a pool lowers it: CME −6.25 (z −3.2) and
  −4.22 (z −4.6), BTC −3.39 and −1.61. Every PDH/PDL/PWH/PWL pool was "self-confluent" in v2 (+5 score points)
  [classic_levels §0 item 4; LEDGER row 60] (L4).
- **Session VWAP:** frozen session VWAP +1.5 pp (CME, z 2.9), +0.3 (BTC); σ-bands and weekly/monthly AVWAP null or
  negative (BTC −2.6 to −2.9 pp). E10: no reversion or continuation edge at 5m or 1h; E16 RG_VWAP negative after costs
  [LEDGER row 111]. σ_u bands cover about 65% and 97% of traded volume, not 68/95 [row 112].
- **Folklore:** "narrow CPR → trend day" reversed or inconsistent (n 8,699 days); "above pivot / VWAP / weekly open =
  bullish" adds nothing to which of PDH/PDL is taken first beyond geometry [classic_levels §0 item 7].
- **Opening range:** OR levels as pools need ≤ 15m data; E16 EX_ORB (5m dev n 763, hit 0.280, net +0.005 R) dropped,
  no edge after costs [LEDGER row 41; KB05 §9].
- **MTF levels:** the "session < day < week" hierarchy adds nothing out of sample beyond a random level at the same
  distance (E3 H6: 1h ΔBrier −0.83×10⁻⁴ [−1.38, −0.23], worse) [atlas 14 F11] (L4).

### H. Failure
Confluence scoring; weekly-pivot barrier multipliers; "price above VWAP = bullish"; a static VWAP target; a tier bonus
for HTF levels counted twice (tier weight plus slower decay, atlas 14 F11).

### I. Validation
Done (classic_levels T1-T5, B1-B6; E3 H6; E10; E16). CL-3 (reference-context bits graded against a phantom-level
control) is the per-chart design if any is ever revisited.

### J. APEX integration
Floor pivots, Camarilla, CPR: **not used**, because they are reached at the random-level rate and would only add
clutter; a display-only overlay (CL-6) is not in the ledger. Opens as anchors: **OPTIONAL-OFF** [row 51]. OR levels:
**OPTIONAL-OFF** [row 41]. Session VWAP and distance: **OPTIONAL-OFF** context; σ_u bands OPTIONAL-OFF (Detailed);
AVWAP display OPTIONAL-OFF; VWAP features **EXCLUDE** [rows 111-113; KB11 §7-§9]. Confluence pillar: **EXCLUDE**; the
count survives as a logged reason code [row 60]. PWH/PWL and PMH/PML: **CORE** candidates, type weight 0 [rows 37-38].

### K. Sources
[study: classic_levels §0, §1.1-§1.10, B1-B6, CL-2…CL-7, §5]; [atlas 14 F11]; [E3 H6]; [E10 Q2]; [E16 RG_VWAP,
EX_ORB]; [LEDGER rows 37, 38, 41, 51, 60, 111-113]; KB05 §9; KB11 §7-§9; Zarattini & Aziz (2023) [working paper];
TradingView Pine v6 reference `ta.pivot_point_levels`, `ta.vwap` [DOC].

---

## 10. Trendlines, channels and regression channels

### A. Concept
A **trendline** joins two or more swing lows (highs); a **channel** adds a parallel line; a **regression channel** fits
y_t = a + b·t over n bars and draws ±k standard errors around it.

### B. Foundation
Practitioner drawing conventions [PH]. Statistical: ordinary least squares on a time index (atlas 11 §3.10, method
strong).

### C. Mechanism
None beyond describing recent drift. Trendline "liquidity" (stops under a trendline) has "no evidence; not unique"
[study: ict_liq §1.10] (L5).

### D. Mathematics [atlas 11 §3.10]
- The OLS slope is a parabolic-weighted mean return: b = Σ w_j·Δy_j with w_j = 6j(n − j)/(n(n² − 1)), Σ w_j = 1.
  Under i.i.d. returns corr(b, ROC_n) = √(5n(n + 1)/(6(n² + 1))): 0.953 (n 10), 0.934 (20), 0.922 (50). So
  regression slope, ROC and EMA slope are one measurement, not three confirmations.
- Pine `ta.linreg(src, n, offset)` returns a + b·(n − 1 − offset); b = `ta.linreg(src, n, 0) − ta.linreg(src, n, 1)`
  [DOC].
- A two-point trendline is a regression on two pivots: it has no error estimate at all.

### E. Data
Closes or pivots.

### F. Implementation
None in APEX.

### G. Reliability — results
On a driftless Gaussian random walk, the i.i.d.-SE t-statistic of the price-on-time slope exceeds 2 in absolute value
in 71.7% (n 20), 82.8% (50), 87.4% (100) and 91.5% (200) of windows; median trend R² 0.43-0.45 (20,000 windows each)
[atlas 11 §3.10, R5 synthetic] (L2; strong). The correct drift test is the t-statistic of the mean *return* with a HAC
SE (atlas 11 §3.20; KB16). Regression-line extension as a forecast path is 7-118% worse than the random walk [LEDGER
row 191; E1 §10].

### H. Failure
Regression channels and "trend R²" as trend filters (they detect noise); prediction intervals from the OLS formula
(residuals are autocorrelated, the band is far too narrow beyond the window); hand-drawn trendlines (not objective,
spec §11.3 asks for objective scoring).

### I. Validation
Done in synthetic form (atlas 11 R5) and as a path (E1). No pre-registered test of a trendline-break signal exists; the
E16 design would apply.

### J. APEX integration
**EXCLUDE** as levels, filters or paths [LEDGER rows 96, 191; ARCH §9.1]. The descriptive trend state lives in M08
(ER20, weight 0) and one slope family at most (row 89: MAs EXCLUDE as votes).

### K. Sources
[atlas 11 §3.10, §3.20]; [E1 §10]; [LEDGER rows 89, 96, 191]; [study: ict_liq §1.10]; [ARCH §9.1]; TradingView Pine v6
reference `ta.linreg` [DOC, via atlas 11].

---

## 11. The previous-higher-timeframe candle: which extreme first, PDH/PDL and close location

### A. Concept
"Is today a PDH day or a PDL day?" At any bar of the current HTF period: P(the previous candle's high is taken first),
P(its low first), P(neither by period end).

### B. Foundation
ICT daily bias and Brooks's prior-day magnets [PH]; Taylor's "close near the high → high retested next session" is the
same geometry [study: bias_dol §1.13].

### C. Mechanism
Path continuity: with no drift, the nearer extreme is taken first with probability equal to the relative distance
(gambler's ruin) (L2).

### D. Mathematics [atlas 14 F9]
p_W = f_raceH(H_1 − C, C − L_1, σ, 0, h_rem), p_L symmetric; P(decided) = p_W + p_L; P(high first | decided) =
p_W/(p_W + p_L); h_rem in chart bars. P(decided) needs a per-TF, per-third calibration; which-first does not.

### E. Data
Chart OHLC; the day anchor (exchange day 17:00 CT, NY midnight or RTH) must be named.

### F. Implementation
M13 previous-period tuples; M17's race is the same number when the active target is the previous HTF extreme (show it
once) [atlas 14 §4.2].

### G. Reliability — results
- Which-first by the parameter-free race: 70-81% across 17 dataset/reference combinations; engine-like pool races
  67-75%; weekly from daily 76-77% (Brier skill vs base rates +0.18 to +0.31) [atlas 14 F9; study: bias_dol §0.1, §2.9]
  (L2; strong).
- Raw P(decided) 0.86-0.89 vs observed 0.79-0.83 on 4-bar blocks; a two-parameter calibration cuts Brier by 2.5-6.1%.
- ICT daily-bias rule on its own called cases 68.8-76.3% vs geometry 71.6-80.3% on the same cases (+2.0 to +6.5 pp for
  geometry on 12 of 13 datasets) [study: bias_dol §2.2].
- PDH/PDL nearer-first 72-74% OOS vs a random pair at the same distances 69-76% (all edge CIs include 0, min Holm
  0.70); 5m PD levels are reached 5-9 pp **less** than the curve OOS (NQL 40.9% vs 46.3%, n 1,369; CME 39.6% vs 48.5%, n
  472) [LEDGER row 36; E3 H1a] (L3).
- E16 B_PDHL (trade to the nearer PDH/PDL at the RTH open, 1:1): test net −0.230 / −0.224 / −0.213 R (5m / 15m / 1h)
  [E16 B.3].

### H. Failure
Presenting which-first as directional skill (it raises raw hit rates but cannot raise distance-matched edge); late in a
short period without calibration (predicted P(neither) 0.03 vs 0.16-0.24 observed).

### I. Validation
MTF-E6 (per-TF, per-third calibration of P(decided); pass = Brier improvement CI excludes 0 on 4-hour periods). Not
run.

### J. APEX integration
**OPTIONAL-OFF** tooltip readout [LEDGER row 135] (atlas 14 recommended INCLUDE-CORE; the ledger governs, §14 D8).
PDH/PDL: **CORE** candidates, type weight 0 [row 36]. CLV table: §2 J.

### K. Sources
[atlas 14 F9, F10, F11, §4.2, MTF-E6]; [study: bias_dol §0.1, §1.13, §2.2, §2.9, §2.10]; [E3 H1a]; [E16 B.3]; [LEDGER
rows 36, 135]; KB08 §7.

---

## 12. Price discovery: no level on the draw side

### A. Concept
At new highs or lows there is no unswept liquidity on the trend side within the engine's distance band. Practitioners
then aim at measured moves, Fibonacci extensions, round numbers or ATR/ADR projections.

### B. Foundation
Practitioner [PH]. (KB04 treats price discovery in the microstructure sense; this is a different object.)

### C. Mechanism
None for any projection (§4). Round numbers act as barriers (§7).

### D. Mathematics
Frequency: share of bars with no unswept 5-bar pivot pool on the EMA50-trend side within 10 ATR. Reach toward the blind
side: the K-bar excursion distribution (a distance-based reach probability is honest there).

### E. Data
OHLC; the pool set.

### F. Implementation
PA-1 (lens): a ladder MM 1.0 / EXT −1 / MM 1.618, or a fallback rung "LEG +1δ" (the mean overshoot), only while the
draw side is blind; kinds 10/11, touch semantics, at most one per side.

### G. Reliability — results
- Blind on the trend side 5.0% (1h), 5.8% (5m), 13.7% (daily) of bars; no pool above at all 5.0% / 4.4% / 11.5%
  [study: price_action T6] (L2; moderate).
- Toward the blind side the 30-bar excursion has median 2.46 ATR (1h), P(≥ 2 ATR) 0.578, a few pp above the
  unconditional rate [T6].
- Projection levels are reached at random-level rates (§4 G), so a projection ladder would be honest but uninformative.
- ADR / ATR caps: sign reversed [study: session_stats §2.7, via lens §1.8].

### H. Failure
Showing a counter-trend target because nothing exists on the trend side (the v2 "⚠ COUNTER-DRAW" state, lens PA-1
problem statement); presenting a projection as a level.

### I. Validation
T6 done. PA-1 was proposed as a UX fix, not an edge; no test is needed beyond showing it is reached at the random-level
rate (T2).

### J. APEX integration
**Not used**, because ARCH §9.1 allows no separate projections and M04 holds observed levels only (rows 36-56). When
the draw side is blind, the honest outputs are the zero-drift path, the cone and "no candidate within the band" on
that side. PA-1: **RESEARCH-ONLY** (a UX question for Phase 7, §16 Q5).

### K. Sources
[study: price_action §1.8, T6, PA-1]; [ARCH §9.1]; [LEDGER rows 36-56]; KB04 §1.

---

## 13. Setups and methodologies as price-action rules

### A. Concept
Spec §19 classifies setups into trend continuation (pullback, breakout, structural retest, momentum), reversal (sweep
and reclaim, failed breakout/breakdown, exhaustion, structural reversal, divergence), range (rejection, mean reversion,
value-area rotation, failed extension), expansion (compression breakout, volatility expansion, opening-range breakout,
structural expansion) and liquidity destination (approach, competing targets, target reached, post-target continuation
or reversal). The classic methodologies (trend following, mean reversion, breakout trading, swing trading, scalping)
are the same rules at different horizons.

### B. Foundation
- Trading-range breaks were significant on the DJIA 1897-1986 (Brock, Lakonishok & LeBaron 1992, *J. Finance* 47(5))
  but show no out-of-sample advantage after correction for data snooping (Sullivan, Timmermann & White 1999, *J.
  Finance* 54(5)) [PR, as recorded by academic_sr S17-S18].
- Spec §19 requires, for each setup: definition, context, trigger, confirmation, invalidation, horizon, target,
  historical performance and failure conditions. E16 supplies all nine [E16 A.3].

### C. Mechanism
For a driftless path, any bracket wins with probability G = b/(a+b) and has gross expectancy 0. A setup has an edge
only if it beats a random entry **with the same stop and target geometry**, after costs (L4 for any claimed edge).

### D. Mathematics: the R:R identity
- E[R] = G·(a/b) − (1 − G) = 0 for every a, b when G = b/(a+b). A larger R:R only buys a smaller hit rate.
- Atlas 04's worked swing example: entry 5,000, stop 4,978 (b = 22), target 5,040 (a = 40): R:R 1.818, G 0.355,
  E[R] = 0; with 0.1 R of costs, −0.100 R [atlas 04, R10-C6 D1].
- **Check P1 (C)** [P1-chk]: G = 0.3548, R:R 1.818, E[R] = 0.000000 exactly. Simulated with 2-point Gaussian steps
  (20,000 trades): hit 0.3594, E[R] +0.0130 R. The +0.013 R is discreteness: the walk overshoots both barriers, which
  favours the farther one; it is not an edge, and slippage at stops reverses it.
- Matched random baseline: M = 10 random bars per event, same dataset, split, direction, session bucket and volatility
  state, stop and target copied in ATR units; edge = net R − mean net R of the matches [E16 A.5].

### E. Data [E16 A.1]
NQ (back-adjusted 2022-2025), ES, YM, RTY, CL (CME 2025-2026) and BTC 1h (2016-2025) on 5m / 15m / 1h; GC excluded
(contaminated files); BASE and STRESS round-trip costs (e.g. ES 0.615 and 1.365
points; BTC 12.5 and 17 bp) [E16 A.4].

### F. Implementation
M19 setup-family tags (reason codes only); M23 emits no setup-driven BUY/SELL; FAST and BALANCED are participation
presets [ARCH §3.1; C-21].

### G. Reliability — results [E16 B.1-B.9]
- **Decisions:** 59 setup × timeframe cells (EX_ORB not on 1h), 229,587 primary-variant trades: **0 BUY/SELL, 0
  positive context, 1 inverse context (TC_RETEST 1h, worse than random), 58 dropped**; 0/59 pass BH or Holm; max
  development DSR 0.0007 (test 0.0015) [E16 headline, B.4] (L4; VC).
- **Aggregate** (dev / test): mean gross R −0.010 / −0.029; net R −0.091 / −0.105; edge vs matched random +0.000 /
  −0.018; cells with net CI entirely below 0: 38 / 32, above 0: 0 / 0 [B.2].
- **Geometry signature:** median 24-bar MFE and MAE about 2.0 ATR each; hit rates range from 0.11 (RG_VAROT 5m) to 0.60
  (LQ_APPROACH) but match random entries with the same target/stop ratio within ±0.03 in 52 of 59 test cells. Costs
  take 0.01-0.29 R per trade; 66% of trades exit within 6 bars [B.2].
- **Methodology baselines** (test net R, 5m / 15m / 1h): trend following B_TREND (EMA20/50 cross, 1.5 ATR stop, 2R)
  −0.040 / −0.101 / −0.182; momentum B_MOM (48-bar flip) −0.071 / −0.030 / −0.154; mean reversion B_MR (Bollinger
  re-entry → SMA20) −0.128 / −0.098 / −0.192; B_PDHL −0.230 / −0.224 / −0.213. Every edge CI vs matched random
  includes 0; **no trade (0) dominates** [B.3].
- **Breakout and retest:** TC_RETEST 1h gross edge −0.132 R [−0.192, −0.070] dev, −0.116 [−0.220, −0.010] test; R10:
  BTC 1h with the nearest-pool target (67% of trades), without BTC −0.067 [−0.248, +0.137] [LEDGER row 179].
- **Confirmation (FAST vs BALANCED):** one confirming bar raises the hit rate 0.348 → 0.415 (5m test) mechanically,
  because the entry is nearer the fixed target; per-trade net R changes by at most 0.05 R per family; waiting costs
  0.38-0.41 R per confirmed trade (mechanical). "Confirmation does not improve the trade. It only reduces how many
  trades are taken." [B.7; LEDGER row 182] (L4).
- **Persistence:** a 6-bar same-direction cooldown removes 13-48% of raw triggers of state-type setups (TC_PULLBACK
  48%, RV_FAILBO 13%) but 0.1-2.4% of transition-type setups (RV_CHOCH, EX_STRUCT): define a signal as a state
  *transition* [B.8].
- **Target reached → continuation vs reversal:** the hit-rate split by the raid bar's close is geometry; neither held
  nor rejected raids have an edge; fading a held raid is negative in 5 of 6 cells [B.9; LEDGER row 160].
- **Abstention filters:** none adopted; AB_POOR_RR is inverse (a units artefact); AB_TRACK passes on 1h only, driven by
  BTC [LEDGER row 184].
- **Exhaustion and climax:** a narrow CME 5m selling-climax cell only; the mechanised RV_EXHAUST regressed (KB09 §4;
  KB06 §15).
- **Scalping horizons:** below the style ranges (e.g. 1m H = 5) a round trip costs 23-31% of the median move [LEDGER
  row 202].

### H. Failure
Hit rate as evidence (it is set by D/S); confirmation sold as accuracy; per-setup cooldowns hiding state-type
duplicates; costs omitted; a 2R target "improving" a setup by moving it to a different geometry.

### I. Validation
Done (E16, pre-registered 2026-11-28, test split read once, R10 red-teamed). Per chart, the M23 marker ledger and its
placebo ledger state the tested record [ARCH §12.8].

### J. APEX integration
Every setup: **EXCLUDE** as BUY/SELL; recognition **CONTEXT-ONLY** in **M19** with the per-chart ledger [LEDGER row
178]. TC_RETEST 1h: CONTEXT-ONLY with a "BTC 1h" caution code [row 179]. FAST/BALANCED: **CORE** participation presets
("same expectancy per trade; BALANCED shows fewer, later markers") [row 182; C-21]. **No-trade is the default** because
nothing has positive expectancy [row 184].

### K. Sources
[E16 A.1-A.6, B.1-B.9, R10]; [LEDGER rows 160, 178, 179, 182, 184, 202; C-21]; [atlas 04 R10-C6 D1]; **[P1-chk]**;
[study: academic_sr §1.6, S17-S18]; KB05 §6, §9; KB06 §12, §15, §17; KB09 §4; Brock, Lakonishok & LeBaron (1992) [PR];
Sullivan, Timmermann & White (1999) [PR].

---

## 14. Definition conflicts (this document's sources vs the engine)

| # | Topic | Readings | Governs |
|---|---|---|---|
| D1 | Overshoot null | Lens: real legs 7-13% shorter than shuffled real bars (θ 1.05-1.10 vs 1.17-1.21) → mild mean reversion at 2 ATR. P1b (verifier): finely simulated Brownian bars read by highs/lows give θ ≈ 0.96 (k = 2) / 1.00 (k = 3); P1's 1.05-1.06 was a 32-sub-step artefact. Real legs lie between the two nulls (0.10-0.14 above Gaussian bars, 0.08-0.15 below shuffled real bars at k = 2). | Neither changes the engine (θ is fixed at 1 in PA-3, which is RESEARCH-ONLY). State the null whenever θ is quoted. |
| D2 | Zigzag input | Lens: DC confirmed on bar highs/lows; a bar that sets a new extreme never confirms. Many indicator zigzags use closes. P1/P1b: closes-only gives θ 1.24-1.39, about 25-40% above θ = 1. | Highs/lows (lens §1.1); the engine's k = 3 ZigZag is display-only [row 22]. |
| D3 | Prior close as a level | PA-2 (A's first draft) and v2's registry would make it a kind 0/1 pool with trade-through semantics; every test measured a **touch**. | Touch semantics, gap-fill kinds 8/9 (lens PA-2, CL-4, ICTPD-6 agree). Not in the engine (RESEARCH-ONLY, §8 J). |
| D4 | Stale levels | academic_sr: stale pools reached 8-14 pp less (not hour-matched); ACAD-2 proposes a learned stale-pool ratio. E6: no age effect when hour-matched. | **C-20 / E6**: no stale penalty; expiry is a resource rule. |
| D5 | Bulkowski measured-move target | Lens draft: "60% of leg 1"; Bulkowski: corrective low + half of leg 1; full leg works 45-56%. Brooks: leg 1 = leg 2. | Neither (projections EXCLUDE, §4 J). Quote the definition with any rate. |
| D6 | "80% of breakouts fail" | Brooks: attempts, including probes that never close beyond the range. Close-confirmed: 53-64% back inside within 5 bars (nulls 48-53%); E7 close-rule failure 49-58%. | Report close-confirmed rates with their null (KB06 §12). |
| D7 | Leg-reach readout vs the architecture | Lens PA-3: a Terminal HUD line "LEG 41% before a 2.0-ATR pullback". ARCH §9.1: one zero-drift path, "no zigzags; no separate projections". | **ARCH**: not in v1; RESEARCH-ONLY Debug candidate. |
| D8 | Previous-HTF-candle race | Atlas 14 F9: INCLUDE-CORE (M4 readout, Clean tooltip). Ledger row 135: OPTIONAL-OFF tooltip. | **Ledger** (OPTIONAL-OFF). |
| D9 | CLV base-rate table | Atlas 14 F10: INCLUDE-OPTIONAL tooltip. No ledger row. | Atlas reading stands as OPTIONAL-OFF display until the ledger lists it (gap, §16 Q6). |
| D10 | Intrabar order | Ledger row 170: candle-colour rule (88.1% vs 80.6%) in the accuracy ledger, CORE. ARCH §18 and §12.8: v2's colour-rule `f_step` replaced by E17 T6's stop-first rule "for comparability with the quoted record". | **ARCH** (stop-first). |
| D11 | E16 decision count | Ledger row 178: "1 inverse context, 57 dropped". E16 R10: 59 cells = 1 inverse + **58** DROP (the "57" was a typo, corrected in E16). | **E16** (58). The ledger row text is stale. |
| D12 | Prior value vs close | Lens T5: "prior RTH close". classic_levels: placebos near the close show about 0; settlement, prior-day mid and VWAP pull equally: a value-centre effect. | Treat the object as "prior-session value" (CL-4 wording); the close is one estimate of it. |

---

## 15. Conclusions for APEX

1. Price action, measured against a random level or a random entry with the same geometry, is geometry. The overshoot
   law, Brooks's probabilities, the previous-candle race, CLV base rates and every setup's hit rate are what a driftless
   path produces (§2, §3, §5, §11, §13). This is consistent with the zero-drift Expected Path (E1: 0 of 99 tests beat
   it).
2. Projections (measured moves, Fibonacci, ICT SD, Elliott, harmonics) have no level effect and are excluded (§4).
3. Level "memory" survives only at 1-minute resolution and is small (+1.5 to +3.0 pp); touches, age and confluence are
   not weights (§7, §9).
4. The one positive level effect is a 3-5 pp pull to the prior session's value and a 7-8 pp fill excess for large
   gaps. It is consistent across three implementations but absent from the ledger and the architecture; it needs a
   pre-registered test before any module uses it (§8).
5. Trendlines and regression channels detect noise (§10).
6. No price-action setup has positive expectancy after costs; confirmation changes participation, not expectancy;
   no-trade is the default (§13).
7. My check P1 adds two engineering facts: a zigzag must read highs and lows (closes inflate θ by about 25-40%), and
   the leg-reach readout is already calibrated on Brownian bars, so a real-data calibration within a few pp is not
   evidence of market structure (§3 G). The verifier's P1b adds a third: real 2-ATR legs run about 0.1δ longer than
   Gaussian bars and about 0.1δ shorter than shuffled real bars, so "mean reversion" or "trend" in leg length is a
   statement about the chosen null, not a property to build on (§3 G, D1).

---

## 16. Open questions

1. **Prior-session value target.** Does the PA-2 / CL-4 object (settlement or prior-day mid, touch, clock-matched
   baseline, gap and no-gap strata) pass a pre-registered out-of-sample test on CME index futures and BTC? (§8 I)
2. **Overshoot null.** Is the 0.21-0.25δ gap between the shuffled-real-bar null and the Gaussian-bar null (P1b) explained by
   the bar-range distribution? A null that resamples real bar *shapes* in volatility units would settle whether real
   2-ATR legs mean-revert (§3 G, D1).
3. **Session-hour θ.** Does δ on a volatility clock (expected next-hours volatility ÷ ATR) remove the −4 to +9 pp
   session bias of the leg-reach readout? (§3 H)
4. **Candlestick patterns.** No project source tests engulfing, pin-bar, doji or hikkake triggers with matched random
   entries; the E16 design would answer it in one run (§2 I).
5. **Blind draw side.** In the 5-14% of bars with no trend-side candidate, what should the product show: nothing, the
   cone only, or a labelled distance readout? A UX decision, not an edge question (§12).
6. **Ledger gaps.** The CLV table (atlas 14 F10) and the prior-value target have no ledger rows; row 178's count is
   stale (D9, D11).
7. **1-minute S/R memory.** The +2.7 pp (z 10) bounce excess at 1 minute is the only bar-level memory found. Does it
   survive on CME futures with a pre-registered design, and is it large enough to matter at the engine's horizons?
   (§7 G)
8. **52-week anchors intraday.** ACAD-6's anchors are documented at daily-to-monthly horizons in stocks; their intraday
   reach value on futures is untested (§7 J).

---

## 17. Sources

No web search was made for this document. Every external citation below is taken from the project document named,
with the verification status that document recorded.

*Phase 3b verifier note (2026-12-12):* the verifier checked these references with generic web searches (bibliographic
details only; findings stay as recorded): Westland (2024) Sci. Rep. 14:4480; Mayerhofer (2019), published in *Risks*
7(4):105 (the "exponential for every δ iff μ/σ² is constant" result is as cited); Golub et al. (2016) *Algorithmic
Finance* 5(1-2):3-19; Chung & Bellotti (2021) arXiv 2101.07410; Kavajecz & Odders-White (2004) RFS 17(4):1043-1071;
Grant, Wolf & Yu (2005); Plastun et al. (2020); Brown, Goetzmann & Kumar (1998); Filimonov & Sornette, published in
*European Physical Journal B* 85:155 (2012); Schmidhuber (2021), published in *Physica A*; Batchelor & Ramyar (2006),
a Cass Business School working paper (no journal version found). Filimonov & Sornette, Mayerhofer and Schmidhuber
were listed as preprints and are now under [PR].

**Institutional research [INST]**
- Osler, C. L. (2000). Support for resistance: technical analysis and intraday exchange rates. *Economic Policy
  Review* (Federal Reserve Bank of New York) 6(2), July 2000, 53-68. [publisher-verified 2026-12-17: the New York
  Fed's article page and full text, and its Fed in Print record; bounce frequencies 60.8% at published levels vs
  56.2% at arbitrary levels (text and Table 8), 10,000 arbitrary level sets, six firms, 1996-98]

**Peer-reviewed [PR]**
- Glattfelder, J. B., Dupuis, A., Olsen, R. B. (2011). Patterns in high-frequency FX data: discovery of 12 empirical
  scaling laws. *Quantitative Finance* 11(4):599-614. arXiv:0809.1040 [study-verified, full text; price_action §7].
- Golub, A., Chliamovitch, G., Dupuis, A., Chopard, B. (2016). Multi-scale representation of high frequency market
  liquidity. *Algorithmic Finance* 5(1-2):3-19. arXiv:1402.2198 [price_action §7].
- Taylor (1975); Lehoczky (1977): the maximum-before-drawdown law, cited through Mayerhofer (2019) [not re-opened;
  full references not recorded in project sources].
- Brown, S., Goetzmann, W., Kumar, A. (1998). The Dow Theory: William Peter Hamilton's Track Record Reconsidered. *J.
  Finance* 53:1311-1333 [abstract study-verified; price_action §7].
- Osler, C. L. (2003). Currency orders and exchange rate dynamics: an explanation for the predictive success of
  technical analysis. *J. Finance* 58(5):1791-1819 [price_action §7].
- Osler, C. L. (2005). Stop-loss orders and price cascades in currency markets. *J. Int. Money and Finance* 24(2)
  [academic_sr §5, from researcher A].
- Kavajecz, K., Odders-White, E. (2004). Technical Analysis and Liquidity Provision. *Review of Financial Studies*
  17(4):1043-1071 [classic_levels §8].
- Lo, A., Mamaysky, H., Wang, J. (2000). Foundations of Technical Analysis. *J. Finance* 55(4):1705-1765 [academic_sr §5].
- Zapranis, A., Tsinaslanidis, P. (2012). Identifying and evaluating horizontal support and resistance levels: an
  empirical study on US stock markets. *Applied Financial Economics* 22(19):1571-1585 [academic_sr §5].
- Garzarelli, F., Cristelli, M., Pompa, G., Zaccaria, A., Pietronero, L. (2014). Memory effects in stock price dynamics:
  evidences of technical trading. *Scientific Reports* 4:4487 [academic_sr §5, full text].
- De Grauwe, P., Decupere, D. (1992). CEPR Discussion Paper 621 (round-number barriers in FX) [academic_sr §5; title
  not recorded].
- Donaldson, R. G., Kim, H. Y. (1993). Price Barriers in the Dow Jones Industrial Average. *JFQA* 28(3):313-330
  [classic_levels §8].
- Aggarwal, R., Lucey, B. (2007). Psychological barriers in gold prices? *Review of Financial Economics* 16:217-230
  [classic_levels §8].
- George, T., Hwang, C.-Y. (2004). *J. Finance* 59(5) (52-week high) [academic_sr §5; title not recorded].
- Huddart, S., Lang, M., Yetman, M. (2009). *Management Science* 55(1) [academic_sr §5; title not recorded].
- Driessen, J., Lin, T.-C., Van Hemert, O. (2013). How the 52-week high and low affect option-implied volatilities and
  stock return moments. *Review of Finance* 17(1):369-401 [classic_levels §8].
- Grant, J., Wolf, A., Yu, S. (2005). Intraday price reversals in the US stock index futures market: A 15-year study.
  *J. Banking & Finance* 29(5):1311-1327 [via search summary; classic_levels §8].
- Plastun, A., Sibande, X., Gupta, R., Wohar, M. (2020). Price gap anomaly in the US stock market: the whole story.
  *North American J. of Economics and Finance* 52:101177 [via search summary; classic_levels §8].
- Caporale, G. M., Plastun, A. (2017). Price gaps: another market anomaly? *Investment Analysts Journal*
  46(4):279-293 [classic_levels §8].
- Brock, W., Lakonishok, J., LeBaron, B. (1992). *J. Finance* 47(5) (trading-range-break rules) [academic_sr §5; title
  not recorded].
- Sullivan, R., Timmermann, A., White, H. (1999). *J. Finance* 54(5) (data snooping) [academic_sr §5; title not
  recorded].
- Preis, T., Schneider, J. J., Stanley, H. E. (2011). Switching processes in financial markets. *PNAS*
  108(19):7674-7678 [price_action §7].
- Westland, J. C. (2024). Periodicity, Elliott waves, and fractals in the NFT market. *Scientific Reports* 14
  [abstract; price_action §7].
- Gurrib, I., Nourani, M., Bhaskaran, R. K. (2022). Energy crypto currencies and leading U.S. energy stock prices: are
  Fibonacci retracements profitable? *Financial Innovation* 8 [price_action §7].
- Filimonov, V., Sornette, D. (2012). Spurious trend switching phenomena in financial markets. *European Physical
  Journal B* 85:155; arXiv:1112.3868 (2011) [full text; price_action §7; journal reference web-verified in Phase 3b].
- Mayerhofer, E. (2019). Three essays on stopping. *Risks* 7(4):105; arXiv:1909.13050 [price_action §7; journal
  reference web-verified in Phase 3b].
- Schmidhuber, C. (2021). Trends, reversion, and critical phenomena in financial markets. *Physica A*, doi
  10.1016/j.physa.2020.125642; arXiv:2006.07847 [price_action §7; journal reference web-verified in Phase 3b].

**Preprints and working papers [PRE]**
- Glattfelder, J. B., Golub, A. (2022). Bridging the Gap: Decoding the Intrinsic Nature of Time in Market Data.
  arXiv:2204.02682 [full text; price_action §7].
- Chung, K., Bellotti, A. (2021). Evidence and Behaviour of Support and Resistance Levels in Financial Time Series.
  arXiv:2101.07410 [full text; academic_sr §5].
- Batchelor, R., Ramyar, R. (2006). Magic numbers in the Dow. Cass Business School, City University London [working
  paper, via search summary; price_action §7].
- Zarattini, C., Aziz, A. (2023). VWAP: The Holy Grail for Day Trading Systems. SSRN 4631351 [classic_levels §8].

**Official documentation [DOC]**
- TradingView Pine Script v6 reference and user manual (local mirror): `concepts/sessions.md`
  (`session.isfirstbar_regular`), `reference/time.md` (`time`, `time_close`), `reference/ticker.md` (`ticker.modify`,
  `settlement_as_close`), `reference/ta.md` (`ta.pivot_point_levels`, `ta.vwap`, `ta.linreg`) [as read by the
  price_action and classic_levels lenses and atlas 11].
- CME Group (2020). Daily Settlement Price Determination Time Change FAQ; CME Group (2026), 24/7 cryptocurrency futures
  and options press release [classic_levels §8].

**Educational [EDU]**
- Bulkowski, T., thepatternsite.com: measured move up (mmu.html), measured move down (mmd.html), MMRetrace, measure
  rule, Pattern Review 5 [via search summary; price_action §7].
- CXO Advisory, Guru Grades (Robert Prechter); Kiplinger summary [via search summary; price_action §7].
- HKUST independent study, Trading harmonic patterns [price_action §7].

**Practitioner hypotheses [PH]**
- Brooks, A. (2012). *Trading Price Action: Trends*; *Trading Price Action: Trading Ranges* (Wiley), Part II "Magnets:
  Support and Resistance"; Brooks forum pages and MoneyShow material [chapters located via search summary;
  price_action §7].
- MQL5 statistics blog (2026). Fibonacci extensions on 26,795 double tops/bottoms [via search summary].
- Tradeify (2026). Fibonacci retracements and extensions put to the test [price_action §7].
- Floor-pivot, Camarilla (Nick Scott) and CPR (Ochoa, *Secrets of a Pivot Boss*) practice; vendor hit-rate pages
  [classic_levels §1, §8].
- ICT standard-deviation projections (LuxAlgo concept page and notes) [via search summary; price_action L22].
- Gap-fill statistics (Linnsoft, Market Chameleon, TradingView ES/NQ pages) [via sibling lenses].

**Project sources (internal)**
- Lenses: `dev-notes/study/price_action.final.md` (§0-§7, T1-T6, B1-B3, PA-1…PA-5), `classic_levels.final.md` (§0-§8,
  CL-2…CL-7), `academic_sr.final.md` (§0-§5, ACAD-1…6), `bias_dol.final.md` (through atlas 14), `amt_profile.final.md`
  (through KB05).
- Atlas: `apex/MARKET_KNOWLEDGE_BASE/14_multi_timeframe.md` (F9-F11, §4.2, MTF-E6), `11_statistical_mathematics.md`
  (§3.10, §3.20), `04_market_structure.md` (R10-C6 D1 worked example).
- Experiments: `apex/research/experiments/E16_setups.md` (A.1-A.6, B.1-B.9, R10), `E3_dol_hypotheses.md` (H1a, H6),
  `E1_forecast_paths.md` (§10), `E7_structure_rules.md` (Q6), `E10_volume_vwap.md` (Q2), `E2_signals.md` (through the
  ledger).
- Engine: `apex/APEX_ARCHITECTURE.md` (§3.1, §9.1, §12.8, §18 removed-features table), `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md`
  (rows 22, 25, 27, 34, 36-56, 60, 71, 72, 84, 89, 96, 100, 111-113, 117, 135, 152, 160, 170, 177-179, 182, 184, 189,
  191, 202; C-16, C-20, C-21).
- Check: `10_PRICE_ACTION/checks/p1_leg_reach_geometry.py` and `.out.txt` **[P1-chk]**; verifier check
  `10_PRICE_ACTION/checks/p1b_substep_sensitivity.py` and `.out.txt` **[P1b-chk]** (Phase 3b).
