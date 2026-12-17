# 31 · Signal Engineering: Setup Taxonomy, the 8-Stage Signal Machine, Persistence, Abstention, FAST vs BALANCED

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 31. Role: R10b signal / backtest / data engineer. Key: `K8_signal_bt_data`.
Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md` Part XI §19 (setup classification), §19.1 (signal architecture),
§19.2 (signal persistence), §19.3 (abstention); Part XXVII (prohibitions 2, 10, 11, 23, 24). Companion documents in this key:
`32_BACKTESTING/BACKTESTING.md` (how every number below was measured and how future setups must be tested) and
`35_DATA_ENGINEERING/DATA_ENGINEERING.md` (the bars underneath).

Written 2026-12-10. This document **builds on and does not repeat**:
- `apex/research/experiments/E16_setups.md` (**[E16 x.y]**): the pre-registered historical test of all 20 setup types,
  7 abstention filters and FAST/BALANCED/SLOW confirmation, with its R10 red-team passes. It is the evidence base for §2, §5
  and §6. Its numbers are cited, not re-derived; where this document adds a test, it says so.
- `apex/APEX_ARCHITECTURE.md` (**[ARCH §n]**): §12 already implements the 8 stages, the reason codes N0-N19 and the
  FAST/BALANCED table for module M23. This document supplies the formal state machine, the mathematics behind the
  persistence rules and the evidence for each design choice, and flags where the architecture and the evidence disagree.
- `apex/MARKET_KNOWLEDGE_BASE/` (**[atlas NN]**): 11 (statistics), 13 (calibration, number types K1-K4/R),
  16 (fills), 17 (costs, CRR), 18 (Pine v6: F6 `var`, F17 alerts, F18 bar states, F19 replay parity).
- `33_VALIDATION/VALIDATION_PLAN.md` (**[VP]**): the Phase 6 red-team tests 34-43 for signals.

**Evidence tags.**
- **[K8-Tn]**: a test run for this key. Code: `apex/validation/python/kb/K8_signal_bt_data/` (`t0_synthetic.py`,
  `t1_persistence.py`, `t1b_posthoc_crossing.py`, `t2_rc_spa.py`, `t3_rolls.py`, `t4_dayhl.py`, shared library
  `k8lib.py`); outputs in `out/`. Predictions were pre-registered in `PREREG.md` (SHA-256
  `fd62ecd11fbc36c9d4c6307b7dbdc355f5022b544527ce2e5e61d3263187d023`, hash written 2026-12-04T20:16:59Z, before any
  result in that folder existed). Deviations are listed in §8 with both texts.
- **[E16 …]**, **[E12 …]**, **[E11 via ARCH]**, **[E2]**: earlier project experiments (`apex/research/experiments/`).
  "via ARCH" means the result is quoted from the architecture's evidence column; the experiment report itself was not re-read
  in this pass.
- **[verified-web]**: a primary page opened in this session. **[search-summary]**: a search-result title or abstract; the
  primary text was **not** opened. **[general knowledge]**: a standard result stated without a source opened here; marked
  "unverified" where it matters.
- **Source types:** peer-reviewed, official documentation, educational, practitioner hypothesis.
- **Evidence levels (spec §1.3):** L1 observed, L2 derived measurement, L3 objectively defined event, L4 model
  interpretation, L5 discretionary hypothesis (never presented as fact).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Does any of the 25 setup types of spec §19 carry a tradeable edge on the available data? | **No.** 20 operational definitions × 3 timeframe families = 59 cells: 0 EMIT, 0 positive CONTEXT (EX_STRUCT 15m is a knife edge), 1 INVERSE CONTEXT (TC_RETEST 1h, carried by BTC 1h with a nearest-pool target), 58 DROP. Mean net R per trade −0.091 (development) / −0.105 (test); gross −0.010 / −0.029; edge vs geometry-matched random entries +0.000 / −0.018. Largest DSR 0.0015. | [E16 B.1, B.2, B.4] L2 |
| 2 | Does a family-wide data-snooping test change that? | **No.** White's Reality Check and Hansen's SPA on the full 228-240-variant universes: net R, SPA_c p 0.505-0.9995 in all 6 family × split cells. Gross R (before costs): one development cell rejects under RC (1h, RC p 0.026; SPA_l 0.041) but not under the pre-registered SPA_c (0.054), and does not replicate on test (RC 0.86, SPA_c 0.152) [R10 review]. Edge vs random: one development rejection (1h, SPA_c 0.029, LQ_POST_CONT) that does not replicate (test SPA_c 0.087, a different setup). | [K8-T2] L2, post-test |
| 3 | How many signals does a "state" rule produce compared with a "transition" rule? | Emitting on every bar of a condition gives **3.97-5.67×** as many markers as emitting on the false→true edge (7 datasets). The Gaussian run-length formula reproduces synthetic AR(1) runs within 1% (5.2 at ρ = 0.95, u = 1). On real data it must be evaluated at the standardised level (sd(z) < 1, row 8): it then predicts 3.65-4.48, i.e. 0.79-0.98 of the observed ratio (within ×0.8-1.25 in 6 of 7; NQL 1h 0.79). The raw u = 1 values (4.80-5.17) land close only by coincidence. | [K8-T0.1, T1 H1.1; R10-R3] L2 |
| 4 | Is an edge rule enough? | **No.** 34-43% of edge emissions are repeats inside one episode of the condition (episode = runs merged across ≤ 6 false bars). | [K8-T1 H1.2] L2 |
| 5 | Which duplicate guard works? | **Hysteresis** (enter at θ, leave below θ − 0.5) removes 92-96% of the duplicates; a **refractory** rule counted from the END of the condition removes 90-96%. A **6-bar cooldown counted from the last emission** (E16's and ARCH's rule) removes only **36-43%**, failing the pre-registered 50% bar in 7 of 7 datasets. Debounce (wait for the 2nd bar) adds exactly 1 bar of lag and misses 24-31% of episodes. | [K8-T1 H1.3, H1.4] L2 |
| 6 | Does confirmation (BALANCED) improve signals? | **No.** It confirms 35-40% of signals, raises the hit rate (0.348 → 0.415 on 5m) and leaves net R per trade unchanged on average. Both facts are mechanical consequences of freezing the target and stop at the trigger bar (proof in §6.D). | [E16 B.7] L2; derivation L2 |
| 7 | Does any pre-registered abstention filter improve net expectancy? | **No** filter is adopted. "Poor R:R" in R units is a units artefact that removes the less-bad trades. A per-chart outcome-track filter passes on 1h only, driven by BTC 1h. The supported abstention is the trivial one: with no positive-expectancy setup, NEUTRAL is the correct default output. | [E16 B.6, X1, X2] L2 |
| 8 | Is a threshold like "z ≥ 1" in ATR-normalised units a 1-sigma event? | **No.** z20 = ΔC₂₀/(ATR·√20) has sd 0.62-0.75, not 1. The cause is mainly that the local ATR14 is 1.34-1.52× the local sd of one-bar changes (median, rolling 100 bars) [R10-R2]. The global ratio of 1.05-1.26 is too small to explain it. "θ = 1" is effectively 1.3-1.6 sd; at the standardised level the Gaussian crossing formula fits within ×0.84-1.21. | [K8-T1 H1.5, T1b post hoc; R10-R2] L2 (cause L3: partly unexplained) |

**Decisions for APEX** (full table §7):
- **INCLUDE-CORE:** the 8-stage machine of §3 as a confirmed-bar state machine with frozen levels, exhaustive reason codes and
  one terminal outcome per emission; transition-defined signals keyed by (side, level); NEUTRAL with a reason as the default
  output; honest FAST/BALANCED wording.
- **INCLUDE-OPTIONAL:** setup recognition as descriptive context labels (weight 0) with a per-chart ledger; the TC_RETEST
  caution scoped to BTC 1h; hysteresis or end-counted refractory guards for scalar threshold conditions; the 6-bar
  emission cooldown as a rate limiter (not as the duplicate guard).
- **RESEARCH-ONLY:** AB_TRACK (per-chart outcome-track abstention), EX_STRUCT 15m hit-rate difference, post-target
  held/rejected split.
- **EXCLUDE:** every setup as a BUY/SELL trigger; "poor R:R" in R units as a gate; debounce as a duplicate guard; any claim
  that BALANCED is "more accurate"; the v2 raid → reversal mapping as directional evidence.

---

## 1. Scope, vocabulary and the number-type contract

APEX is an indicator, not a strategy. Its markers are "rare, qualified states" [ARCH §0 item 1, item 8], not trade signals.
This document therefore uses the following words with fixed meanings (L3, definitions):

| Term | Meaning in APEX |
|---|---|
| **condition** B_t | a Boolean computed at the close of bar t from bars ≤ t (e.g. "z20 ≥ 1", "target approaching") |
| **state** | the value of a condition, or of a small automaton, held across bars (`var` in Pine) |
| **transition / edge** | the bar at which a state changes (false → true) |
| **episode** | a maximal run of a condition, with short interruptions merged (offline bookkeeping; §4) |
| **setup** | a tuple (context, trigger, confirmation, invalidation I, target T, horizon H, failure conditions); §2 |
| **trigger** | the bar t at which a setup's rule first holds |
| **confirmation** | an optional later bar test (BALANCED: the next close beyond C_t without touching T or I) |
| **emission** | the bar at which a marker, a ledger record and an alert are produced |
| **invalidation** | the price or time rule that ends a live scenario without reaching T |
| **outcome** | TARGET, INVALIDATED, EXPIRED (or REPLACED for display) with net R; recorded, never fed back into scores |
| **abstention** | an explicit NEUTRAL output with a reason code; §5 |

Number types follow atlas 13 §3.1: K1 heuristic score, K2 relative rank, K3 model estimate, K4 calibrated probability,
R realised rate. A marker is categorical; the "checks passed a/6" readout is K1 [ARCH table row "Setup score"]. Nothing in
this document produces a K4 number, and the per-chart ledger produces R numbers only.

---

## 2. The setup taxonomy (spec §19)

### A. Concept
Spec §19 asks APEX not to treat every move as one generic setup, and lists 25 named setups in five families. Each needs a
definition, required context, trigger, confirmation, invalidation, expected holding horizon, relevant target, historical
performance and failure conditions. E16 turned 20 of them into exact causal rules and tested all of them on the same trade
engine; the other 5 are mirrors or events that E16 and E3 cover in other ways (table in E).

### B. Foundation
- A setup is only testable if every element is an objective function of bars ≤ t (spec Part XXVII; atlas 00 objectivity
  matrix). Discretionary descriptions ("strong rejection", "clean break") are L5 until operationalised.
- The test that matters is not "does the setup win more than half the time" but "does it beat a random entry with the same
  bracket geometry, after costs" [E16 A.5, atlas 13 §3.3]. Hit rates are dominated by the target-to-stop ratio D/S.
- Operationalisation is not unique. E16 tested one definition per setup with 12 variants each (3 confirmation depths × 2
  targets × 2 horizons). "Not supported" applies to those definitions; a different definition is untested [E16 Part E].

### C. Mechanism
Every setup produces, at the close of the trigger bar t:
- a direction s ∈ {+1, −1};
- a risk unit S = |C_t − I| with a floor S ≥ 0.25·A (A = ATR14 Wilder) and a cap S ≤ 4·A (wider is skipped);
- a target distance D = |T − C_t| ≥ 0.25·A (otherwise skipped, or a 2R fallback T = C_t + s·2S where the rule names one);
- a horizon H (24 bars primary, 12 variant) after which the scenario expires;
- a common fill and exit contract (next-open market entry, stop first on ties, 1-tick trade-through for the target;
  BACKTESTING §7).

The setup's *timing* (when it fires) is the only thing it can add beyond its bracket *geometry* (S, D). The matched random
baseline holds geometry fixed and randomises timing within the same dataset, split, direction, session bucket and
volatility regime [E16 A.5], so "edge vs random" isolates timing.

### D. Mathematics
- **Formal setup.** A setup σ is a map from the information set F_t (bars ≤ t plus `var` state) to
  {∅} ∪ {(s, I, T, H)}, with ∅ meaning "no trigger". Context and trigger are predicates; I and T are F_t-measurable prices.
- **Geometry-implied hit rate (driftless benchmark).** If price after entry is a continuous martingale (no drift, no gaps),
  the probability of reaching T before I from entry price E is the gambler's-ruin ratio
  `P(T first) = (E − I)/(T − I) = S/(S + D)` for a long [general knowledge; the discrete, gap-aware version is
  measured empirically by `apexstats.first_passage` and atlas 13 §3.19]. The setups' hit rates (0.11-0.60 across cells)
  track this ratio: matched random entries with the same D/S have the same hit rate within ±0.03 in 52-53 of 59 cells
  [E16 B.2].
- **Zero-edge expectancy after costs.** With round-trip cost c in price units and R measured in units of S:
  win = (D − c)/S, loss = −(S + c)/S, and under the driftless benchmark
  `E[R_net] = [S(D − c) − D(S + c)]/(S(S + D)) = −c/S`. Expressed in atlas 17's unit (S + c) this is
  `−c/(S + c) = −CRR/(1 + CRR)` with CRR = c/S [atlas 17]. A setup must beat this drag through timing alone.
- **Break-even hit rate.** p* = (S + c)/(S + D). It must be shown beside any displayed hit rate [VP §3.7].

### E. Data — the 25 spec items, their operational definitions and the measured result

All setups: direction mirrored for shorts; at most once per 6 bars per direction (E16 cooldown; §4 shows why that guard is
weak); primary horizon H = 24 bars (12 as a variant); BASE costs (E12 A3); trigger evaluated at the close of t; FAST entry at
O_{t+1}; BALANCED confirmation as in §6. A = ATR14, b = 0.10·A stop buffer, `struct` = direction of the last close-based
break of a confirmed pivot(3) level, T_up = nearest live buy-side pool ≥ C_t + 0.25·A [E16 A.2-A.3]. "Verdict" = E16's
pre-registered decision per timeframe family (5m / 15m / 1h).

| Spec §19 item | E16 ID | Context (all at t from bars ≤ t) | Trigger at close t | Invalidation I | Target T | Failure conditions and notable measurements | Verdict |
|---|---|---|---|---|---|---|---|
| Pullback continuation | TC_PULLBACK | `trend_up` (EMA20 > EMA50, EMA50 rising over 5 bars), `struct` = +1, a low ≤ EMA20 in t−5..t−1, pullback low > EMA50 | C_t > H_{t−1} and C_t > EMA20 | pullback low − b | T_up, else 2R | condition persists for many bars: the 6-bar cooldown removes 48% of raw triggers; test 5m edge +0.057 (p < 0.05) after a negative development edge (−0.016) | DROP / DROP / DROP |
| Breakout continuation | TC_BREAKOUT | EMA20 > EMA50, C_{t−1} ≤ DH20_{t−1} | C_t > DH20_t (20-bar Donchian high, bar t excluded) | L_t − b | T_up, else 2R | cooldown removes 29%; in the first 500 bars after a roll or hole (regime U) the 5m edge is −0.193 / −0.204 R in both splits (counted twice among E16's 5 replicated regime cells, because vol U and trend U are the same events; all 5 are negative) | DROP ×3 |
| Structural retest | TC_RETEST | a bullish break of level Lv in the last 12 bars, `struct` still +1, no close < Lv − 0.25·A since | first bar with L_t ≤ Lv + 0.15·A, C_t > Lv, C_t > O_t | min(L_t, Lv) − b | T_up, else 2R | **1h: gross edge −0.132 R [−0.192, −0.070] dev, −0.116 [−0.220, −0.010] test** (n 2,559 / 1,052); 65-67% of trades from BTC 1h; without BTC CIs include 0; with a 2R target the effect disappears; stop 0.81 ATR (tight → high cost/R) | DROP / DROP / **INVERSE CONTEXT** |
| Momentum continuation | TC_MOMENTUM | EMA20 > EMA50 | z20 crosses up through +1.5 | min(L_{t−4..t}) − b | T_up, else 2R | best test cell overall (15m +0.120 R [−0.056, +0.344], n 130) after a negative development edge; selection on development would have missed it | DROP ×3 |
| Sweep and reclaim | RV_SWEEP | live sell-side pools at t−1 | low trades below pool(s) by ≥ 1 tick and C_t back above the deepest swept pool (or one-bar-late reclaim); depth ≤ 1.5·A | sweep low − b | T_up, else 2R | stop 0.80 ATR → large cost per R; the study and E16 find no reversal edge after sweeps | DROP ×3 |
| Failed breakout / failed breakdown | RV_FAILBO (both directions) | a close beyond DL20 within the last 3 bars | first close back inside | extreme since the break − b | T_up, else 2R | — (no distinguishing result) | DROP ×3 |
| Exhaustion reversal | RV_EXHAUST | (EMA20 − C)/A ≥ 2.5 and a climax bar (TR ≥ 2A, volume ≥ 2×SMA20) in the last 3 bars | C_t > H_{t−1} | low of t−3..t − b | EMA20 (mean) | development winner on 15m (+0.156 R) that regressed on test (−0.051 [−0.311, +0.212]); needs volume (fails on volume-less feeds) | DROP ×3 |
| Structural reversal | RV_CHOCH | `struct`_{t−1} = −1 | close above the unbroken swing high (CHoCH) | last confirmed swing low − b | T_up, else 2R | one-shot transition (cooldown removes 0.1%); RTY_1h test cell +0.248 R [+0.050, +0.471] (n 39) is the only one of 258 test instrument cells with a net-R CI above 0 (development +0.016 [−0.136, +0.178], n 105). E16 B.10 puts the zero-mean null at about 6.5 such cells per split, so 1 is fewer than chance gives, not "about" it | DROP ×3 |
| Divergence-supported reversal | RV_DIVERG | confirmed lower swing low with RSI14 higher by > 2 (previous swing low within 60 bars) | first close above the pivot bar's high within 3-10 bars of the pivot | pivot low − b | T_up, else 2R | pivot confirmation delay (p = 3) is built in; no lookahead | DROP ×3 |
| Range rejection | RG_REJECT | trend regime RANGE (ER20 percentile hysteresis) | L_t within 0.25·A of DL50, C_t > DL50, close in the upper half of the bar | L_t − b | range mid | development winner on 1h (+0.178 R) → test +0.010 [−0.160, +0.185] | DROP ×3 |
| Mean reversion | RG_VWAP | session VWAP usable (≥ 6 bars of the day) | close re-enters the VWAP − 2σ band from below | low of t−5..t − b | VWAP | cooldown removes 23%; needs volume | DROP ×3 |
| Value-area rotation | RG_VAROT | prior-day value area (50-bin approximation from the dataset's own bars); a close below VAL earlier today | first day-time two consecutive closes inside [VAL, VAH] | low of t−5..t − b | VAH | hit rate 0.11 on 5m (distant target, geometry); value area is an approximation, not exchange profile data | DROP ×3 |
| Failed range extension | RG_FAILEXT | RANGE regime; close below DL50 within 3 bars | first close back above DL50_j | extreme since j − b | range mid | development winner on 5m (+0.122 R) → test −0.062 [−0.198, +0.077]; rarest setup (0.05 trades per instrument-day on 1h) | DROP ×3 |
| Compression breakout | EX_COMPRESS | BBW percentile ≤ 20 at t−1 (500-bar window) | C_t > DH20_t after C_{t−1} ≤ DH20_{t−1} | box mid | measured move | largest gross-R t-statistic (SPA argmax) of the 1h development universe (k1_R2_24, t 3.33) and of the 1h test universe (k1_R2_12, t 3.02). On development the family-wide test is split: RC p 0.026 and SPA_l 0.041 reject at 5%, while the pre-registered SPA_c 0.054 does not. RC's own argmax (largest mean) there is LQ_APPROACH k0_R2_24, not EX_COMPRESS. On test nothing rejects (RC 0.86, SPA_c 0.152). Gross only, before costs; net R SPA_c 0.642 [K8-T2; R10-R6] | DROP ×3 |
| Volatility expansion | EX_VOLEXP | none | TR_t ≥ 2·A_{t−1}, bullish bar closing in its top quarter | bar mid | T_up, else 2R | cooldown removes 20% | DROP ×3 |
| Opening-range breakout | EX_ORB | complete 09:30-10:00 ET range (futures 5m/15m) | first close above ORH with bar open in 10:00-12:00 ET | OR mid | ORH + OR height; flat before 16:00 ET | not applicable on 1h (bars not aligned to 09:30) or BTC; best 15m development variant (k1_R2_12) does not survive SPA [K8-T2] | DROP / DROP / n.a. |
| Structural expansion | EX_STRUCT | none | BOS or CHoCH at t with a displacement bar (body ≥ 1.2·A_{t−1}, body/range ≥ 0.6) | L_t − b | T_up, else 2R | **15m knife edge:** hit rate +2.5 pp vs random (dev CI [−0.0008, +0.0495]; test p 0.040), passes under 3 of 4 implementations, but no R edge (gross +0.039 / +0.003) | DROP ×3 (15m knife edge) |
| Buy-side / sell-side target approach | LQ_APPROACH (both sides) | nearest live pool at 0.5-1.5 ATR for the first time and C_t − C_{t−3} ≥ 0.5·A | (approach onset) | low of t−3..t − b | the pool | highest hit rate (0.60) from the short target distance; most frequent (16.5 trades per instrument-day on 5m test); 1h in expansion: −0.048 / −0.082 R in both splits (negative regime cell) | DROP ×3 |
| Competing targets | — | not a trade setup | — | — | — | E3 H1 tests which of two pools is reached first: geometry (relative distance in ATR) explains it [E16 A.3 note; E3 via ARCH] | (E3) |
| Target reached | (event of LQ_POST) | a live pool available ≥ 10 bars is traded through by ≥ 1 tick at t with O_t ≤ P | — | — | — | the event is a state change of the liquidity map, not a direction | (event) |
| Post-target continuation | LQ_POST_CONT | same event → long | (event) | P − 1·A | P + 1·A | "held" raids hit 0.62-0.65 vs "rejected" 0.28-0.33: geometry of the next-open entry inside the ±1 ATR bracket; no edge vs geometry-matched entries [E16 B.9]; 1h development edge universe best (SPA_c 0.029) not replicated on test [K8-T2] | DROP ×3 |
| Post-target reversal | LQ_POST_REV | same event → short | (event) | P + 1·A | P − 1·A | fading a held raid: negative point estimate in 5 of 6 cells, one CI below 0 (15m test −0.143 [−0.277, −0.011]); confirms that v2's raid → reversal mapping has no edge | DROP ×3 |

Aggregates [E16 B.2]: before costs every setup is close to a random entry with the same geometry (median 24-bar MFE and MAE
each about 2.0 ATR, the random-walk signature); BASE costs take 0.01-0.29 R per trade; 66% of trades exit within 6 bars.
Rule baselines (trend, momentum, mean reversion, PDH/PDL target) are equally indistinguishable from random before costs and
negative after costs; "no trade" (0 R) dominates all of them [E16 B.3; BACKTESTING §3].

### F. Implementation
- **Pine v6 feasibility.** Every E16 definition is a function of OHLCV and `var` state on the chart timeframe; none needs
  `request.*` except the HTF proxy (E16 uses EMA80 slope precisely to avoid HTF requests). Volume-dependent setups
  (RV_EXHAUST, RG_VWAP, RG_VAROT) degrade on feeds without volume (M01 volume trust). EX_ORB needs exchange-time session
  arithmetic (`time(timeframe.period, "0930-1000", "America/New_York")`) and is meaningless on 1h bars or 24/7 symbols
  [E16 A.2]. Pivot-based setups use the confirmation bar i + p, never the pivot bar (atlas 18 F18; no repaint).
- **Offline form.** `apex/validation/python/experiments/E16_setups/e16setups.py` (definitions), `e16feat.py` (causal
  features), `e16sim.py` (trade engine), `e16analysis.py` / `e16test.py` (statistics, decisions). These are the reference
  implementations for any Pine port (parity test: same events on the same bars).
- **APEX module.** M19 Setup Engine produces **tags** (weight 0 in every score) [ARCH table "SETUP | tags (M19) | 0"]; only
  the liquidity-approach setup feeds M23's stage 3, and only as a qualified state with no edge claim [ARCH §12.1].

### G. Reliability
High for the negative conclusion: 708 variants, two splits, a test split evaluated once, DSR, PBO, walk-forward, regime and
instrument breakdowns, a red team with four implementations of the CONTEXT rule [E16 R10], and now a family-wide RC/SPA
[K8-T2]. Limits: CME 5m/15m covers only 3 months (test split about 4 weeks); 1h is dominated by BTC; per-instrument CIs are
wide; an edge |δ| < 0.05 R on one CME instrument cannot be excluded [E16 Part E]. The minimum detectable edge for one setup
at one trade per day is about 17-20 years of one chart for δ = 0.05 R (BACKTESTING §6.E, [K8-T2.5]).

### H. Failure
- **Geometry mistaken for skill.** A hit-rate difference between setups (0.11 vs 0.60) is the D/S ratio, not information.
  Any setup statistic shown without its geometry-matched baseline will mislead (spec Part XXVII 2).
- **Selection on development.** The three development winners regressed to zero; the three test cells with p < 0.05 all had
  negative development edges [E16 B.1]. Walk-forward selection of "setups that worked so far" is no better than random
  [E16 B.5].
- **Inverse effects are more stable than positive ones.** Of the development-significant regime cells, 29 of 34 negative ones
  kept their sign on test, but only 7 of 14 positive ones; all 5 replicated regime/session cells are negative [E16 B.10].
- **Definition drift.** A Pine port that changes a detail (pivot length, inclusive vs exclusive Donchian, body ratio) is a new
  setup and is untested.

### I. Validation (pre-registered for any future setup)
**K8-X1 · Admission gate for a new or re-defined setup.** Not run here (needs fresh data).
- *Hypothesis:* setup σ has positive net expectancy beyond geometry: edge vs matched random entries > 0 after BASE costs.
- *Population:* every trigger of σ on data **not** used by E16 or K8 (fresh window rule [VP §2.2]): e.g. CME 1m/5m after
  2026-04-15 once available, or new instruments.
- *Outcome / horizon / benchmark / costs:* net R at H = 24 with the E16 fill contract; matched random entries (M ≥ 50 per
  event, R10 design); BASE and STRESS costs.
- *Decision (all required):* the E16 A.10 EMIT rule (BH q = 0.10 across all setups tested together; test one-sided p < 0.05;
  DSR ≥ 0.95 with N = all variants tried; PBO < 0.5; positive in ≥ half of datasets; positive at STRESS) **plus** SPA_c
  p < 0.05 on the universe of every variant tried [BACKTESTING §6].
- *Power:* report n* for δ = 0.05 R before the run (BACKTESTING §6.D); a result below n* is "inconclusive", never "no edge".

### J. APEX integration
- **M19 Setup Engine** — setup *recognition* as descriptive tags ("CHoCH up", "sweep and reclaim of PDL", "approaching BSL
  0.8 ATR"), weight 0, never an entry: **INCLUDE-OPTIONAL** (Detailed/Debug). With a per-chart ledger only if the label
  makes no claim against random entries unless a causal placebo ledger exists [E16 D.2 R10 note].
- **Every setup as a BUY/SELL trigger: EXCLUDE** [E16 D.1].
- **TC_RETEST caution:** a reason-code caution "retest entries were worse than random entries on BTC 1h (nearest-pool
  target)": **INCLUDE-OPTIONAL**, scoped to BTC 1h; never scored as continuation confluence on any chart [E16 D.2 R10].
- **EX_STRUCT 15m hit-rate difference: RESEARCH-ONLY** (fresh-data test K8-X1, hit-rate route).
- **M17/M23 "liquidity destination approach" qualified state: INCLUDE-CORE** as the architecture's stage 3 *state*
  (descriptive, no edge claim) [ARCH §12.1]. Its existence as a marker rests on user decision 1 (markers when the draw, the
  volatility and the costs line up), not on an edge.

### K. Sources
[E16 A.2-A.11, B.1-B.11, D, E, R10.3, R10.5] (project experiment; peer review: internal red team R10). [K8-T2]
(`t2_rc_spa.py`, `out/t2_rc_spa.csv`). [ARCH §0, §12]. Atlas 13 §3.1, §3.3, §3.19; atlas 17 (CRR). Gambler's-ruin hit
probability: general knowledge (educational; textbook result, not opened here).

---

## 3. The 8-stage signal architecture as a formal state machine (spec §19.1)

### A. Concept
Spec §19.1 requires eight stages so that a BUY marker is never "a single unfiltered indicator crossover": context
eligibility → directional hypothesis → setup identification → trigger → confirmation → emission → invalidation → outcome
tracking. The architecture assigns them to modules [ARCH §12.1]. This section states them as one deterministic automaton
per side, with explicit guards, actions, timeouts and invariants, so that the Pine engine (M23), the Python reference
(SUT-R) and the validation harness can be checked against the same object.

### B. Foundation
- A confirmed-bar automaton whose state lives in `var` variables and changes only under `barstate.isconfirmed` reproduces
  identically on history and in realtime, because Pine rolls `var` state back after every unconfirmed realtime execution
  and the confirmed execution is the one that persists [atlas 18 F6, F18; Pine docs via atlas 18 (official documentation)].
  `varip` state is not rolled back and must not drive any transition [atlas 18 F6].
- Abstention must be an output, not an exception (spec §19.3): every bar, every side is in exactly one state, and a NEUTRAL
  state carries the first failing check.
- Levels used to judge an outcome must be fixed when the decision is made, or the outcome statistic is circular (spec Part
  XXVII "never confuse a target with an entry"; [E16 A.6] "I, T and the R unit stay those fixed at t").

### C. Mechanism
Per side s ∈ {+1, −1} the engine evaluates, at each confirmed bar t:
1. **Context eligibility** E_t: data checks (Q), volatility not EXPANDED/WARMUP and no shock within ⌈H/4⌉ bars (V),
   horizon cost CMR_H ≤ 0.10 (C) [ARCH §12.2].
2. **Directional hypothesis** h_{s,t}: s is the side of the leading destination (nearer liquidity in ATR). It is a
   description, never a forecast [ARCH §12.1 row 2].
3. **Setup identification** σ_{s,t}: the target T_s is active at 0.25-6 ATR, outside origin lockout, Approaching
   (pPrior ≥ 0.5); a structural stop I_s exists at 0.5-8 ATR (D checks).
4. **Trigger**: Q_{s,t} = E_t ∧ h_{s,t} ∧ σ_{s,t} ∧ cost_{s,t} (tradeability OK, both modes) and every persistence rule
   passes (§4).
5. **Confirmation**: FAST none; BALANCED the E16 A.6 test at t + 1 (§6).
6. **Emission**: marker, ledger records (trade, mirror, placebo), bundled alert.
7. **Invalidation**: stop touch → INVALIDATED; 1-tick trade-through of T → TARGET; t ≥ t_e + H − 1 → EXPIRED; opposite
   marker → REPLACED (display only).
8. **Outcome tracking**: the record is closed with net R and appended to the ledgers; the outcome never enters a score
   [ARCH §12.1 row 8; atlas 13 R type].

### D. Mathematics — the automaton

**State space** per side s: `M_s ∈ {NEUTRAL(r), PENDING(κ), LIVE(κ)}`, where r ∈ {N0 … N19} is a reason code
[ARCH §12.3] and κ = (key, T, I, C_trig, S, t_trig, mode) is the frozen plan. Shared memory: the marked-key set 𝒦 (FIFO,
capacity 200), `lastEmit[s]`, the ledgers (bounded rings). Every quantity is a function of bars ≤ t.

**Predicates** (evaluated in this order; the first false one is the reason r):
`Q_{s,t} = Data_t ∧ Vol_t ∧ Hor_t ∧ Draw_{s,t} ∧ Cost_{s,t}`;
`Pers_{s,t} = key(T_{s,t}) ∉ 𝒦 ∧ (t − lastEmit[s] ≥ 6) ∧ M_s ≠ LIVE`;
`A6_{s,t+1} = s·(C_{t+1} − C_t) > 0 ∧ [BUY: H_{t+1} < T ∧ L_{t+1} > I] ∧ Vol_{t+1} ∧ Data_{t+1} ∧ ¬tierA(t+2) ∧ A_c ≠ −1`.

**Transitions** (one per confirmed bar per side; ties resolved top to bottom):

| From | Guard at confirmed bar t | To | Action |
|---|---|---|---|
| NEUTRAL | ¬Q_{s,t} ∨ ¬Pers_{s,t} | NEUTRAL(r) | r = first failing check |
| NEUTRAL | Q_{s,t} ∧ Pers_{s,t} ∧ mode = FAST | LIVE(κ_t) | freeze κ_t; emit marker at t; open records; 𝒦 ← 𝒦 ∪ {key}; lastEmit[s] ← t; entry reference O_{t+1} |
| NEUTRAL | Q_{s,t} ∧ Pers_{s,t} ∧ mode = BALANCED | PENDING(κ_t) | freeze κ_t; reason N18 "confirming"; no marker |
| PENDING(κ) | t = t_trig + 1 ∧ A6 | LIVE(κ) | emit marker at t; open records; 𝒦 ← 𝒦 ∪ {key}; lastEmit[s] ← t; entry reference O_{t+1} |
| PENDING(κ) | t = t_trig + 1 ∧ ¬A6 | NEUTRAL(N18 "confirmation failed") | key NOT added to 𝒦 (the level may qualify again) |
| LIVE(κ) | gap: O_t beyond I | NEUTRAL(r) | outcome INVALIDATED at O_t (gap fill) |
| LIVE(κ) | gap: O_t beyond T | NEUTRAL(r) | outcome TARGET at O_t |
| LIVE(κ) | L_t ≤ I (long; stop touch) | NEUTRAL(r) | outcome INVALIDATED at I + slippage; if T also traded through on t, stop first (tie counted) |
| LIVE(κ) | H_t ≥ T + tick (long) | NEUTRAL(r) | outcome TARGET at T |
| LIVE(κ) | t ≥ t_e + H − 1 | NEUTRAL(r) | outcome EXPIRED at C_t |
| LIVE(κ) | opposite side emits | LIVE(κ) | display REPLACED; the record keeps running to its own outcome (ledger) |

*Index convention (clarified by R10):* t_e is the entry bar, i.e. the bar after the emission bar (t_e = t_emit + 1, entry at
O_{t_e}). The LIVE outcome guards (gap, stop, target, expiry) are evaluated from bar t_e on, never on the emission bar
itself. The record therefore spans the H bars t_e … t_e + H − 1, and EXPIRED closes it at C_{t_e+H−1}. This matches the E16
simulator [E16 A.4: "time exit at the close of bar e + H − 1"; target needs H ≥ T + 1 tick]. The generic
`apexstats.backtest` uses different rules: a touch target (H ≥ T) and a horizon exit at O_{e+H}. A parity test against it
must fix these conventions first.

Whether the 6-bar emission cooldown, the per-(side, key) rule and the LIVE lock are all needed is the subject of §4: the key
rule and the LIVE lock carry the duplicate prevention; the cooldown is a rate limiter.

**Timeouts and expiry (spec §19.2 "signal expiration").**
- PENDING lives exactly 1 bar (BALANCED k = 1).
- LIVE lives at most H bars from entry (EXPIRED).
- Keys leave 𝒦 only by FIFO eviction after 200 newer keys. Consequence (L3, by construction): a level can be marked again
  after 200 newer marked keys. On realistic charts this is far beyond the lifetime of a pool; it is stated so that the
  behaviour is defined.
- Challenger counters (leading-target stability, 1 bar FAST / 2 BALANCED) are M17 state, read by M23 [ARCH §10].

**Invariants** (each is a testable property, L3):
- **INV-1 Confirmed-bar only.** All transitions and all `var` writes happen under `barstate.isconfirmed`; realtime
  intrabar executions may draw provisional readouts but change no state.
- **INV-2 Frozen plan.** T, I, S and C_trig in κ never change after the trigger bar; outcome R uses them.
- **INV-3 Uniqueness.** At most one LIVE per side; at most one emission per (side, key) while key ∈ 𝒦.
- **INV-4 Totality.** Every emission reaches exactly one of {TARGET, INVALIDATED, EXPIRED} within H + k + 1 bars; no
  record is orphaned by a reload, a session break or a data hole (a flatten rule closes it).
- **INV-5 Exhaustive abstention.** At every confirmed bar each side is in exactly one of NEUTRAL(r), PENDING, LIVE, and
  NEUTRAL always has a reason.
- **INV-6 No lookahead.** Every guard reads bars ≤ t; HTF inputs use `[1]` with `lookahead_on` [ARCH §6; atlas 18].
- **INV-7 Bounded memory.** 𝒦 ≤ 200 keys, ledgers ≤ 64 open + 3 × 300 closed [ARCH table "ledgers | M23"].
- **INV-8 Determinism.** Given the same bar history, the same state sequence results (reload stability). Caveat (L4,
  untested): TradingView loads a plan-dependent number of historical bars; a different first bar changes warm-up and, through
  𝒦 and `lastEmit`, can change the earliest markers. The VP F19 replay-parity tests compare runs with identical history only.

### E. Data
The automaton is a design, not a measurement. What is measured: its persistence components (§4, [K8-T1]), its confirmation
rule (§6, [E16 B.7]) and its outcome conventions (O7 fills, [E17 T6 via ARCH]). The Phase 6 red-team tests 34-43 [VP §4.6]
exercise it on synthetic scenarios (strong trend, sideways, reversal, exhaustion, conflict, missing feature, threshold
boundary, duplicate signal, invalidation, delayed confirmation). Not tested here.

### F. Implementation
- **Pine v6.** One `var` UDT per side (`M23Side`: mode, key, T, I, S, tTrig, tEntry, reason) inside one module state object,
  because functions cannot reassign global scalars [ARCH §5 rule on helpers]. All updates in an
  `if barstate.isconfirmed` block. Markers are labels created at the emission bar (x = that bar). One bundled `alert()` per
  confirmed bar with `alert.freq_once_per_bar_close`; static `alertcondition`s for users who prefer them [atlas 18 F17;
  ARCH M24]. Feasible; no extra requests.
- **Offline form.** A pure function `step(state, bar_t, features_t) → (state', events)` in Python (SUT-R), driven bar by bar.
  The same function, fed the same bars, must emit the same events as the Pine engine (VP parity contract).

### G. Reliability
The automaton itself is deterministic and its invariants are checkable. Its value depends entirely on the predicates it
gates, and the evidence for those is descriptive, not predictive (§2.G).

### H. Failure
- Writing state on unconfirmed bars (or with `varip`) makes markers appear and vanish intrabar and differ after reload
  [atlas 18 F6 "fails when"].
- Recomputing T or I after emission ("trailing" the plan) makes TARGET/INVALIDATED statistics circular.
- Letting a reason code depend on `timenow` (delayed-feed gate) makes live markers differ from historical ones; the
  architecture keeps the delayed feed as a chip warning only [ARCH §12.2 Q row].
- A failed confirmation that added the key to 𝒦 would silently suppress a later, valid qualification of the same level.

### I. Validation (pre-registered; not run here)
**K8-X2 · Property-based replay test of the M23 automaton.**
- *Data:* 200 synthetic OHLCV streams (seeded; random walk with session gaps, rolls of 1-5 ATR and holes) of 5,000 bars
  each, plus the VP scenario bank S08-S50.
- *Procedure:* run the Python reference twice: (a) bar by bar on confirmed bars; (b) with each bar split into 5 random
  intrabar ticks executed with rollback semantics (state restored after each unconfirmed tick). Check INV-1 to INV-7 on
  every bar.
- *Pass:* zero differences between (a) and (b) in the event sequence; zero invariant violations; every emission closed.
- *Pine leg:* the same streams through PineTS (offline toolchain), event sequences equal to SUT-R.

### J. APEX integration
**M23 Signal Engine: INCLUDE-CORE** (the automaton, invariants INV-1 to INV-7). **M24 Alert Engine: INCLUDE-CORE** (one
bundled alert per confirmed bar). **M26 Debug:** the per-check chip and the state trace: INCLUDE-OPTIONAL.

### K. Sources
Spec §19.1, §19.2, §19.3 (project specification). [ARCH §5, §10, §12] (project architecture). Atlas 18 F6, F17, F18, F19
(which cite the Pine v6 manual: official documentation, opened by the atlas pass, not in this session). [VP §4.6].

---

## 4. Persistence, cooldown, hysteresis and duplicate prevention (spec §19.2)

### A. Concept
"Do not generate repeated identical BUY labels on every bar during one uninterrupted bullish condition" (spec §19.2). Four
families of rules exist: emit on state transitions instead of states; suppress for a fixed time after an emission
(cooldown); require the condition to leave a wider band before it may re-enter (hysteresis, a Schmitt trigger); and require
the condition to persist (debounce, minimum dwell). They differ in how many duplicates they remove, how many genuine
episodes they miss and how much lag they add. K8-T1 measured all of them on the same condition on 7 datasets.

### B. Foundation
- For a stationary sequence, the expected number of bars in state "above u" per up-crossing is the mean run length, so the
  ratio of state emissions to edge emissions is the mean run length (L2, renewal argument).
- For a stationary Gaussian sequence X_t with unit variance and lag-1 correlation ρ, the per-bar up-crossing probability of
  level u is `p_up(u) = P(X_{t−1} < u ≤ X_t) = Φ(u) − Φ₂(u, u; ρ)`, where Φ₂ is the bivariate normal CDF; the mean run
  above u is `L(u) = (1 − Φ(u)) / p_up(u)` [general knowledge; verified numerically in K8-T0.1].
- Overlapping-window statistics are strongly autocorrelated: z20 built from 20-bar returns on a random walk has lag-1
  correlation 19/20 = 0.95, so threshold conditions on it come in long runs with short interruptions ("chatter").

### C. Mechanism
- **STATE** emits on every true bar: duplicates by construction.
- **EDGE** emits once per run, but chatter splits one economic episode into several runs.
- **COOLDOWN(g)** blocks an edge within g bars of the last *emission*. If an episode lasts longer than g bars and chatters
  after that, its later edges pass: the clock started at the wrong time.
- **REFRACTORY(g)** allows an edge only if the condition was false on each of the previous g bars, i.e. it counts from the
  *end* of the previous run, which is how episodes are delimited.
- **HYSTERESIS(θ_in, θ_out)** holds the state until the statistic falls below θ_out < θ_in, so chatter around θ_in does not
  re-arm it.
- **MIN DWELL(m)** adds to hysteresis that the state cannot exit before m bars.
- **DEBOUNCE(k)** emits on the k-th consecutive true bar: it removes one-bar flickers at the price of k − 1 bars of lag and
  of missing every run shorter than k.

### D. Mathematics
Let B_t be the condition and e_t ∈ {0, 1} the emission.
- STATE: `e_t = B_t`. EDGE: `e_t = B_t ∧ ¬B_{t−1}`.
- COOLDOWN(g): `e_t = EDGE_t ∧ (t − τ_e ≥ g)`, τ_e = bar of the last emission on that side (suppressed edges do not restart
  the clock). E16's code uses `t − τ_e > 6` (7 bars): tested as P2b.
- REFRACTORY(g): `e_t = EDGE_t ∧ (B_{t−1} = … = B_{t−g} = 0)`.
- HYSTERESIS: `h_t = 1` if z_t ≥ θ_in; `h_t = 0` if z_t < θ_out; else `h_t = h_{t−1}`; `e_t = h_t ∧ ¬h_{t−1}`.
- DEBOUNCE(k): `e_t = 1` when the current run length of B reaches exactly k.
- **Gaussian rates** (§4.B): expected STATE/EDGE ratio = L(u). At ρ = 0.95: L(1.0) = 5.20, L(1.5) = 4.11.
- **Units.** For z = ΔC₂₀/(A·√20) the variance is not 1: `sd(z) ≈ sd(ΔC₁)/A`. If A > sd(ΔC₁), a threshold θ corresponds
  to the standardised level u = (θ − mean(z))/sd(z) > θ.

**Metrics** (offline only; nothing reads bar t + 1 at decision time). Reference episodes = runs of B merged across gaps of
≤ 6 false bars. Duplicate share = share of emissions that are the 2nd or later inside one episode. Miss share = share of
episodes with no emission. Lag = bars from episode start to first emission. Whipsaw = share of emissions followed by an
opposite-side emission within 6 bars.

### E. Data — results [K8-T0, K8-T1]

**T0.1 (synthetic, n = 2,000,000, ρ_emp = 0.94996): the formula is exact enough.** PASS.

| u | p_up simulated | p_up formula | rel. error | mean run simulated | formula | rel. error | runs |
|---|---|---|---|---|---|---|---|
| 1.0 | 0.030701 | 0.030525 | +0.58% | 5.202 | 5.198 | +0.09% | 61,402 |
| 1.5 | 0.016406 | 0.016253 | +0.94% | 4.094 | 4.110 | −0.39% | 32,812 |

**T0.2 (synthetic): hysteresis width.** Entries per 1,000 bars relative to plain up-crossings, θ_in = 1.0:
width 0 → 1.000, 0.25 → 0.722, **0.5 → 0.573** (17.57 vs 30.70 per 1,000; prediction ≤ 0.6, PASS), 0.75 → 0.497,
1.0 → 0.450.

**T1 (real data, θ = 1.0, condition |z20| ≥ θ, bull + bear).** Datasets: NQL 5m and 1h (2022-12-26 → 2025-12-11),
ES/NQ 5m (2026-01-20 → 2026-04-15, clean), ES/NQ 1h (2025-03-21 → 2026-04-15, back-adjusted), BTC 1h (2017-01-01 →
2025-01-07). Emissions per 1,000 bars and EDGE duplicate share:

| Dataset | bars | ρ₁(z) | STATE | EDGE | EDGE dup | COOLDOWN6 dup (cut) | HYST dup (cut) | REFRACT6 dup (cut) | DEBOUNCE2 miss |
|---|---|---|---|---|---|---|---|---|---|
| NQL 5m | 209,679 | 0.943 | 104.9 | 26.3 | 0.389 | 0.231 (41%) | 0.018 (95%) | 0.032 (92%) | 0.291 |
| NQL 1h | 17,436 | 0.949 | 194.5 | 34.3 | 0.339 | 0.210 (38%) | 0.026 (92%) | 0.012 (96%) | 0.235 |
| ES 5m | 16,736 | 0.947 | 118.4 | 29.8 | 0.417 | 0.265 (36%) | 0.035 (92%) | 0.040 (91%) | 0.309 |
| NQ 5m | 16,737 | 0.946 | 117.2 | 29.3 | 0.433 | 0.278 (36%) | 0.018 (96%) | 0.038 (91%) | 0.299 |
| ES 1h | 6,220 | 0.944 | 160.5 | 35.2 | 0.365 | 0.210 (43%) | 0.022 (94%) | 0.021 (94%) | 0.237 |
| NQ 1h | 6,221 | 0.945 | 170.9 | 34.4 | 0.346 | 0.205 (41%) | 0.022 (94%) | 0.014 (96%) | 0.279 |
| BTC 1h | 70,242 | 0.941 | 115.1 | 26.7 | 0.421 | 0.255 (39%) | 0.018 (96%) | 0.026 (94%) | 0.277 |

Pre-registered checks:
- **H1.1 PASS** (STATE/EDGE ≥ 3 in all 7): 3.99, 5.67, 3.97, 4.00, 4.56, 4.97, 4.31.
- **H1.2 PASS** (EDGE duplicate share ≥ 0.20 in all 7): 0.339-0.433.
- **H1.3 FAIL for COOLDOWN6** (≥ 50% cut in ≥ 6 of 7): 0 of 7 (cuts 36-43%). PASS for HYSTERESIS (7/7, 92-96%) and
  REFRACTORY (7/7, 90-96%). The E16 code convention (7-bar cooldown, P2b) leaves 0.176-0.236 duplicates: still about half.
- **H1.4 PASS:** DEBOUNCE2 median lag exactly 1 bar in all 7 with miss share 0.235-0.309; COOLDOWN, HYSTERESIS and
  REFRACTORY median lag 0. HYSTERESIS misses 4.2-6.5% of reference episodes (the state is held through a gap and the
  episode that follows is merged into it, by design); REFRACTORY misses 0-0.3%. Whipsaw ≤ 1.4% for every policy.
- MIN DWELL 3 on top of hysteresis changes almost nothing on this condition (identical counts in 4 of 7 datasets; BTC 1h, ES 1h and NQL 5m differ slightly) [R10 recount of t1_persistence.csv].
- At θ = 1.5 (secondary) STATE/EDGE is 2.74-4.25 (ES 1h below 3); reported for reference only.

**Caveat on REFRACTORY (L4, stated honestly).** The reference episodes merge gaps of ≤ 6 bars and REFRACTORY(6) requires a
gap of > 6 bars, so REFRACTORY(6) is nearly the causal twin of the episode definition; its near-zero miss and duplicate
shares are partly definitional. HYSTERESIS is a different rule and still removes 92-96% of duplicates, and COOLDOWN6 is
also matched to the 6-bar episode scale and still fails. The comparison COOLDOWN vs HYSTERESIS is therefore the informative
one.

**H1.5 (descriptive) and the post-hoc explanation [K8-T1b, EXPLORATORY].** The empirical up-crossing rate at θ = 1 was
0.45-0.68 of the Gaussian formula with u = θ (0.17-0.49 at θ = 1.5). The post-hoc check found the proximate cause: sd(z)
is 0.62-0.75, not 1; kurtosis of z is 2.78-3.19 (near Gaussian). At the standardised level u = (θ − mean)/sd the ratio
empirical/formula is **0.84-0.95 at θ = 1** and 0.88-1.21 at θ = 1.5.

*Why sd(z) < 1 (corrected by R10).* The original text said "because ATR14 exceeds sd(ΔC₁) by a factor 1.05-1.26". That
factor is the ratio of whole-sample quantities and cannot carry the effect: 1/1.26-1/1.05 = 0.79-0.95, above the observed
0.62-0.75. R10-R2 (pre-registered in `R10_PREREG.md`, script `r10_redteam.py`) measured the local version, ATR14_t divided by
the rolling 100-bar sd of ΔC₁ at the same bar. Its median is **1.34-1.52** in all 7 datasets (prediction [1.3, 1.8]: PASS), so
1/ratio = 0.66-0.75, close to sd(z). Two other pre-registered parts of R2 failed:
- (a) sd(x)·√VR20, with x = ΔC₁/ATR14_{t−1}, gives 0.73-0.80, within ±0.07 of sd(z) in only 3 of 7 datasets (needed 6).
- (c) Under Brownian motion sampled m times per bar, mean TR/σ is 1.15 at m = 5, 1.29 at m = 12, 1.45 at m = 60 and 1.54 at
  m = 400 (continuum 2√(2/π) = 1.596). The prediction [1.3, 1.65] fails at m = 5.

The direction is supported: the ATR range estimator is larger than the close-to-close sd in local windows, as real bars
include intrabar extremes. The magnitude is not fully explained. A plausible extra term is that ATR_t includes the bar's own
move and so partly self-normalises z; this is not tested here. Evidence level: L2 for the measured ratios, L3 for the cause.

### F. Implementation
- **Pine v6.** All policies need one `var int` per side (last emission bar, last true bar, or hysteresis state) and are
  evaluated under `barstate.isconfirmed`. Feasible, no requests.
- **Offline form.** `t1_persistence.py` implements P0-P6 as causal loops; reusable as the reference for SUT-R.
- **Design rules derived from the data (L2):**
  1. Define a signal as a transition of an **object** (here: the first qualification of a (side, level key)), not of a
     scalar. The per-key rule makes chatter of a scalar irrelevant because the same key can emit only once. E16 shows the
     same effect: setups defined as one-shot transitions lose 0-6% of triggers to a cooldown, state-like setups 20-48%
     [E16 B.8].
  2. Where a scalar threshold must produce events (volatility state, approach state, alerts on z-type readouts), use
     hysteresis with a width of about 0.5 sd of the statistic, or a refractory period counted from the end of the condition.
  3. A cooldown counted from the last emission is a **rate limiter**, not a duplicate guard.
  4. Do not debounce to remove duplicates: it adds a bar of lag and drops a quarter of real episodes.
  5. Express thresholds as percentiles or standardise empirically when a Gaussian reading ("1 sd") is implied.

### G. Reliability
Strong for the ordering of policies (same in 7 of 7 datasets, three asset types, 5m and 1h, three different eras). The
absolute duplicate shares depend on the episode merge gap (6) and on the condition's autocorrelation; for conditions with
ρ₁ far from 0.95 the numbers change, the ordering is expected to hold (L4, not tested on other conditions).

### H. Failure
- Hysteresis can hold a state through a data hole or a roll gap and merge two episodes (4-7% here). In APEX, GAP/HOLE flags
  reset scenario state [ARCH M01], which bounds this.
- Refractory periods suppress a genuine new episode that begins soon after the previous one ended.
- Per-key uniqueness relies on stable keys: if a level's key changes when it is merged, re-anchored or retyped (M04), the
  "same" level can be marked twice. Key stability is an M04 property and must be tested there.
- The FIFO set evicts old keys (§3.D).

### I. Validation (pre-registered for Phase 6)
**K8-X3 · Duplicate prevention of the shipped M23 rules on the real qualified state Q.** Not run here (Q needs the full
engine).
- *Data:* NQL 5m, BTC 1h, ES/NQ 1h (the K8-T1 datasets), SUT-R engine, BASE costs.
- *Metrics:* for Q_{s,t} (before persistence rules), episodes per (side, key) and per side with merge gap 6; emissions under
  (a) per-key + LIVE lock only, (b) (a) + 6-bar emission cooldown, (c) (a) + refractory 6.
- *Predictions:* duplicate share per (side, key) = 0 under (a) by construction; (b) and (c) reduce emissions per side by
  < 10% relative to (a); median lag 0 in all three.
- *Decision:* if (b) changes emissions by < 10%, keep the cooldown only as a rate limiter (documented as such); if > 10%,
  report which markers it suppresses (they are distinct levels, so the suppression is a product choice, not dedup).

### J. APEX integration
- **Transition-defined, per-(side, key) emission + LIVE lock (M23): INCLUDE-CORE.**
- **6-bar emission cooldown (M23, N16): INCLUDE-OPTIONAL** as a rate limiter; its documentation must not call it the
  duplicate guard [K8-T1 H1.3].
- **Hysteresis (width ≈ 0.5 sd) or end-counted refractory for scalar-threshold events (M08 trend state, M09 volatility
  states, M24 alerts on readouts): INCLUDE-CORE** where such events exist; M09's Hys-B already uses percentile hysteresis
  with dwell [ARCH §8].
- **Debounce as a duplicate guard: EXCLUDE.** **Min-dwell on top of hysteresis:** only where a module's own test supports it
  (no effect here).
- **Threshold units:** any "k sd" wording for an ATR-normalised statistic: EXCLUDE; use percentiles or standardised z.

### K. Sources
[K8-T0] `t0_synthetic.py` → `out/t0_synthetic.json`; [K8-T1] `t1_persistence.py` → `out/t1_persistence.{csv,json,log}`;
[K8-T1b] `t1b_posthoc_crossing.py` → `out/t1b_posthoc_crossing.json` (post hoc, exploratory). [E16 B.8]. Up-crossing
formula: general knowledge (stationary Gaussian sequences; textbook level-crossing results not opened here), verified by
simulation (T0.1). Schmitt-trigger hysteresis: general engineering knowledge (educational).

---

## 5. Abstention as a first-class output (spec §19.3)

### A. Concept
At most bars APEX should say "nothing qualifies here, because …". Spec §19.3 lists nine no-trade conditions. Abstention has
two different jobs that must not be confused: (1) **honesty gates**, which stop a number from being shown when it cannot be
computed or trusted (data, warm-up, missing costs); (2) **quality filters**, which claim that skipping some setups improves
the remaining ones. Job 1 needs no evidence beyond correctness. Job 2 is an empirical claim and needs the same test as a
setup.

### B. Foundation
- Under the null of no timing edge, every emitted plan has expected net R −c/S < 0 (§2.D). The expected-value-maximising
  action for every plan is then not to emit, so NEUTRAL is the Bayes action and the correct default (L2 under the measured
  null [E16 B.6 "the supported abstention is the trivial one"]).
- Any filter that skips a share q of plans changes n, drawdown and variance mechanically. Its value must be judged against
  **random skipping at the same rate**, not against "no filter" [E16 A.7].
- Selective-prediction framing (general knowledge, unverified here): a reject option trades coverage (share of bars with an
  output) against risk (loss on the bars kept). APEX reports coverage (share of bars with a marker) and the ledger's risk.

### C. Mechanism
The NEUTRAL reason is the first failing check in a fixed evaluation order [ARCH §12.3]: data (N0-N3) → events (N4) →
volatility (N5-N7) → horizon cost (N8) → draw (N9-N12) → trade cost (N13-N14) → persistence (N15-N16, N19) → mode (N17-N18).
Every check is still computed and kept for the Detailed chip and the Debug panel, so the user sees all failing checks, not
only the first.

### D. Mathematics
- Output space per side and bar: `Y_{s,t} ∈ {EMIT, PENDING, LIVE, NEUTRAL(r)}`, r = min{j : check_j fails} in the fixed order.
- **Filter evaluation (E16 design):** for a filter F with skip rate q, `Δ_F = mean(R_net | kept) − mean(R_net | all)`,
  with a day-block bootstrap CI; `p_rand = P(Δ_rand ≥ Δ_F)` over 1,000 random skips at rate q; and the kept-sequence max
  drawdown vs the median random-skip drawdown at rate q.
- **Coverage / risk:** coverage = (bars with an emission or a live scenario) / (eligible bars); selective risk = mean net R
  of emitted plans. The no-trade baseline has coverage 0 and risk 0.

### E. Data — spec §19.3 conditions, their tests and APEX's codes

| Spec §19.3 condition | E16 filter (test, all setups pooled) | Result (test Δ net R per trade, 5m / 15m / 1h) | APEX code | Job | Decision |
|---|---|---|---|---|---|
| Conflicting directional evidence | AB_CONFLICT (struct, sign z20, HTF slope not unanimous; skip 30-35%) | +0.009 [−0.000, +0.017] / +0.002 / +0.005: not adopted | N17 (BALANCED, HTF fully opposed, A_c = −1) | product choice: removes 21-22% of chart-signal bars with unchanged accuracy [E11 via ARCH] | INCLUDE-OPTIONAL (BALANCED only, labelled accuracy-neutral) |
| Low-quality liquidity map | — (not an E16 filter) | — | N9 no target in band, N10 no leading side, N12 no structural stop | honesty (no plan can be formed) | INCLUDE-CORE |
| Excessive target distance | — | — | N9 (target outside 0.25-6 ATR), N11 not yet approaching | honesty / definition of stage 3 | INCLUDE-CORE |
| Volatility anomaly | AB_VOLANOM (ATR pct ≥ 95 or ≤ 5, TR > 3A, gap > 1.5A; skip 21-26%) | −0.003 / −0.007 / −0.003, all CIs include 0 | N5 expanded, N6 shock | honesty: the reach level and the cone are worst-calibrated there [E4, E17 via ARCH] | INCLUDE-CORE as an honesty gate; no quality claim |
| Unstable regime | AB_UNSTABLE (regime change ≤ 10 bars or TRANSITION; skip 85-91%) | **−0.049 [−0.092, −0.013]** / −0.095 / +0.067: harmful on 5m | — | — | EXCLUDE as a filter |
| Poor reward-to-risk | AB_POOR_RR (planned net RR < 1; skip 38-48%) | **−0.027 / −0.029 / −0.027, all CIs < 0**: inverse | (CRR′ in N13/N14 instead) | units artefact: kept plans have tighter stops (median 1.0 vs 1.7 ATR) and so pay more cost per R [E16 X1] | EXCLUDE (R-unit R:R gate); cost per risk (CRR) INCLUDE-CORE as an honesty gate [atlas 17] |
| Weak forecast calibration | AB_TRACK (last 30 resolved trades of this setup on this chart have mean net R ≤ 0; skip 62-78%) | +0.001 / −0.008 / **+0.093 [+0.048, +0.133]**: passes 1h only; driven by BTC 1h (+0.079 test); no CME dataset significant in both splits [E16 X2] | N7 (cone n_eff); K4 gate for probabilities | candidate | RESEARCH-ONLY (K8-X4) |
| Insufficient historical data | AB_HISTORY (< 500 warm bars or < 30 past events; skip 1-8%) | −0.000 / −0.001 / −0.010 [−0.020, −0.002] | N0 warming, N7 history | honesty | INCLUDE-CORE as an honesty gate |
| Missing essential inputs | — | — | N1 non-standard chart, N2 costs unknown, N3 data gap in horizon | honesty | INCLUDE-CORE |
| (any of the five) | AB_ANY (skip 96-98%) | −0.068 / −0.209 / +0.006 (CIs ±0.1-0.3) | — | — | EXCLUDE |

No pre-registered filter met the adoption rule (Δ > 0 with CI > 0 in ≥ 2 of 3 families, same sign in development, smaller
drawdown than random skips) [E16 B.6]. Walk-forward selection of filters that looked good in the past made 5m significantly
worse than random (−0.127 R edge) [E16 B.5].

### F. Implementation
- **Pine v6.** The checks are already per-bar predicates (M01, M09, M14, M17, M22, M23). The reason code is a `var int` per
  side, set in evaluation order; a lookup table maps it to text with numbers and units [ARCH §12.3 wording rules]. Feasible.
- **Offline form.** E16 `e16analysis.py` (abstention evaluation with random-skip baseline); SUT-R reason-code trace for
  parity.

### G. Reliability
Strong for the negative findings on quality filters (two splits, three families, random-skip control). The honesty gates do
not need predictive evidence; their correctness is tested by unit cases [VP tests 39, 40].

### H. Failure
- A reason that blames the market ("bad setup") rather than stating the failing check violates the wording rules and implies
  an edge that was never measured.
- A quality filter evaluated against "no filter" instead of random skips at the same rate will look good whenever expectancy
  is negative and the filter skips the more expensive trades.
- An R-unit R:R gate rewards wide stops (fewer R of cost) and so removes the less-bad tight-stop trades only by accident of
  units [E16 X1].

### I. Validation (pre-registered)
**K8-X4 · AB_TRACK on fresh data (the spec's outcome-tracking stage as an abstention input).** Not run here.
- *Hypothesis:* on a chart, a setup whose last 30 resolved net outcomes average ≤ 0 has lower next-trade net R than when they
  average > 0.
- *Data:* BTC 1h after 2025-01-07 (not in E16's span) and CME 1h after 2026-04-15 when available; E16 definitions frozen.
- *Metric:* Δ net R kept vs all, against random skips at the same rate, day-block bootstrap.
- *Pass:* Δ > 0 with CI > 0 on BTC and the same sign on CME; drawdown ratio < 1. Failing either: stays RESEARCH-ONLY.

### J. APEX integration
NEUTRAL with reason codes (M23, M25 status line, M26 chip): **INCLUDE-CORE**. Honesty gates (data, warm-up, costs unknown,
volatility state, horizon cost, no plan): **INCLUDE-CORE**. Quality filters AB_CONFLICT, AB_UNSTABLE, AB_VOLANOM-as-quality,
AB_ANY, AB_POOR_RR: **EXCLUDE**. AB_TRACK: **RESEARCH-ONLY**. HTF full-opposition abstention in BALANCED (N17):
**INCLUDE-OPTIONAL**, declared as a product choice that does not change accuracy.

### K. Sources
Spec §19.3. [E16 A.7, B.5, B.6, X1, X2]. [ARCH §12.2-12.3]. Atlas 17 (CRR). Selective prediction / reject option: general
knowledge (no source opened; unverified).

---

## 6. FAST vs BALANCED

### A. Concept
FAST emits at the trigger bar t and enters at O_{t+1}. BALANCED waits one bar: it emits at t + 1 only if the next close moves
beyond C_t in the trade direction without touching T or I, and enters at O_{t+2}. T, I and the R unit stay frozen at t
[E16 A.6; ARCH §12.4].

### B. Foundation
Confirmation feels like quality. Under a martingale price it cannot change the expected outcome of the *remaining* trade,
because conditioning on the past does not change the expected future increment. What it does change is where the entry sits
inside a fixed bracket, and therefore the hit rate, mechanically.

### C. Mechanism
A confirmed event has already moved a distance δ > 0 toward the target. The BALANCED entry sits δ closer to T and δ further
from I than the FAST entry. The bracket is the same, so a larger share of BALANCED trades reach T, but each win is smaller
and each loss larger, both measured in the frozen unit S.

### D. Mathematics (L2, derived; driftless continuous price, no costs, no gaps)
Long plan frozen at t: I = C_t − S, T = C_t + D. BALANCED entry E = C_t + δ.
- Hit probability: `P(T before I | E) = (E − I)/(T − I) = (S + δ)/(S + D)`, increasing in δ.
- Outcomes in units of S: win `(D − δ)/S`, loss `−(S + δ)/S`.
- Expected R: `[(S + δ)(D − δ) − (D − δ)(S + δ)] / (S(S + D)) = 0` for every δ.
So BALANCED raises the hit rate by `δ/(S + D)` at zero change in expected gross R per trade. With costs, the per-trade cost
in R is c/S for both, so the net expectancy per trade is also unchanged. Per *signal* (unconfirmed = 0), BALANCED trades only
the confirmed share π, so its per-signal net R is `π × (per-trade net R)`, smaller in magnitude when per-trade net R is
negative: a participation effect, not quality.

Paired on the same confirmed events, the FAST position already carries the favourable move δ at the moment BALANCED enters,
and from then on both have zero expected increment, so `E[R_FAST − R_BAL | confirmed] = E[δ]/S > 0` by construction. E16's
paired "cost of waiting" (−0.38 to −0.41 R) is this term, as E16 R10 notes; it is not evidence about either mode.

### E. Data [E16 B.7] (test, development in brackets)

| | 5m k = 0 / 1 / 2 | 15m k = 0 / 1 / 2 | 1h k = 0 / 1 / 2 |
|---|---|---|---|
| share confirmed | 1 / 0.40 / 0.26 [1 / 0.40 / 0.26] | 1 / 0.40 / 0.25 [1 / 0.39 / 0.24] | 1 / 0.35 / 0.22 [1 / 0.36 / 0.22] |
| hit rate k = 0 / 1 | 0.348 / 0.415 [0.346 / 0.420] | 0.359 / 0.435 [0.364 / 0.435] | 0.379 / 0.450 [0.373 / 0.455] |
| net R per trade | −0.087 / −0.103 / −0.093 | −0.058 / −0.048 / −0.010 | −0.173 / −0.170 / −0.181 |
| net R per signal | −0.087 / −0.040 / −0.022 | −0.058 / −0.019 / −0.002 | −0.173 / −0.056 / −0.037 |
| edge vs matched random (same k), per trade | −0.016 / −0.033 / −0.020 | −0.020 / +0.004 / +0.045 | −0.018 / −0.029 / −0.005 |

- Per-trade net R changes by at most 0.05 R between k = 0 and k = 1 on family averages, with no consistent sign — as §6.D
  predicts. Single cells move up to 0.32 R (development) and 0.23 R (test) [E16 R10].
- The hit-rate rise of 0.07-0.08 is *consistent with* the δ/(S + D) term. Its magnitude has not been checked against the
  measured δ (K8-X5, not run here): L4 for the size, L2 for the sign. On the same confirmed event, FAST and BALANCED share
  the bracket, and the confirmation bar touched neither T nor I. Their hit/miss outcomes therefore differ only at the
  horizon boundary. The rise is selection of events that already moved δ toward T, which under a martingale is the same
  quantity as the positional term. It is not a better entry. [R10 review]
- Events BALANCED confirms had FAST outcomes of +0.24 to +0.38 R; rejected ones −0.32 to −0.40 R. The later entry gives back
  what the confirmation selects.
- In the K8-T2 universes (BACKTESTING §6.E), the best variant of the 18 statistic × family × split cells is a confirmed one
  (k = 1 in 14, k = 2 in 2, FAST in 2): confirmed variants trade 60-78% less and so lose less to costs (the stable part of
  the E16 PBO ranking is this participation effect [E16 B.4]); none survives the family-wide test on net R.

### F. Implementation
- **Pine v6.** PENDING state for one bar (§3.D). The tier-A event test is applied to the entry bar t + 2. Challenger
  stability 2 bars in BALANCED vs 1 in FAST [ARCH §12.4]. Feasible.
- **Offline form.** E16 `e16sim.py` (k = 0, 1, 2); SUT-R.

### G. Reliability
Strong: 59 cells, two splits, a derivation that explains both observed facts, and the red team's reading of the paired test.

### H. Failure
- Describing BALANCED as "more accurate" or "higher probability" (spec Part XXVII 2): the hit-rate rise is mechanical.
- Quoting the paired −0.4 R "cost of waiting" as a loss per BALANCED trade: it contradicts "the same expected result"
  [ARCH §12.4 RT_math note].
- Recomputing T or I at t + 1 would turn the mechanical effect into a different setup.

### I. Validation (pre-registered for Phase 6)
**K8-X5 · Mechanical hit-rate law.** On the SUT-R marker ledger (fresh window), regress the BALANCED − FAST hit-rate
difference per event on δ/(S + D) (δ = C_{t+1} − C_t in the trade direction). *Prediction:* slope within [0.7, 1.3] and
per-trade net R difference CI including 0. *Data:* NQL 5m, BTC 1h, ES/NQ 1h. Not run here.

### J. APEX integration
FAST and BALANCED as **display modes: INCLUDE-CORE**, identical in every check except confirmation, challenger length and N17
[ARCH §12.4]. Tooltip wording "fewer, later markers; about the same result per trade on average; neither mode is more
accurate": **INCLUDE-CORE**. Any accuracy or probability claim for BALANCED: **EXCLUDE**.

### K. Sources
[E16 A.6, B.7, R10 notes]. [ARCH §12.4]. Gambler's-ruin probability: general knowledge (educational).

---

## 7. Ranked recommendations for APEX

| # | Feature | Decision | Module | Evidence | Rationale |
|---|---|---|---|---|---|
| 1 | 8-stage confirmed-bar automaton with frozen plan, invariants INV-1..7 | INCLUDE-CORE | M23 | L3 design; atlas 18 F6/F18 | reproducible markers; outcome statistics not circular |
| 2 | NEUTRAL with first-failing-check reason codes (default output) | INCLUDE-CORE | M23, M25, M26 | L2 [E16 B.6] | no positive-expectancy setup exists; abstention is the Bayes action under the null |
| 3 | Per-(side, level key) emission + LIVE lock | INCLUDE-CORE | M23 | L2 [E16 B.8, K8-T1] | transitions of objects remove duplicates by construction |
| 4 | Hysteresis (≈ 0.5 sd width) / end-counted refractory for scalar-threshold events | INCLUDE-CORE | M08, M09, M24 | L2 [K8-T0.2, T1 H1.3] | removes 90-96% of duplicates at zero median lag |
| 5 | 6-bar emission cooldown | INCLUDE-OPTIONAL | M23 | L2 [K8-T1 H1.3 FAIL] | removes only 36-43% of duplicates; keep as a rate limiter, not as the guard |
| 6 | Debounce as duplicate guard | EXCLUDE | — | L2 [K8-T1 H1.4] | +1 bar lag, misses 24-31% of episodes |
| 7 | FAST/BALANCED modes with honest wording | INCLUDE-CORE | M23 | L2 [E16 B.7] + derivation | hit-rate rise is mechanical; same expectancy per trade |
| 8 | Setup recognition as context tags (weight 0) | INCLUDE-OPTIONAL | M19 | L2 [E16 D.2] | descriptive value; no edge claim; placebo ledger needed before any "vs random" wording |
| 9 | Any of the 20 setups as BUY/SELL | EXCLUDE | — | L2 [E16 B.1, K8-T2] | 0/59 pass; no family-wide rejection on net R |
| 10 | TC_RETEST caution code scoped to BTC 1h | INCLUDE-OPTIONAL | M19, M23 | L2 [E16 B.1 R10] | only cell-route surviving correction; scope limited to BTC 1h nearest-pool target |
| 11 | AB_POOR_RR (R-unit R:R gate) | EXCLUDE | — | L2 [E16 B.6, X1] | inverse; units artefact |
| 12 | AB_TRACK per-chart outcome filter | RESEARCH-ONLY | M23/M21 | L2 [E16 X2] | passes on BTC 1h only |
| 13 | EX_STRUCT 15m hit-rate difference | RESEARCH-ONLY | M19 | L2, knife edge [E16 B.1 R10] | no R edge; candidate for fresh-data test |
| 14 | Post-target held/rejected as direction | EXCLUDE | — | L2 [E16 B.9] | geometry, no edge vs matched entries |
| 15 | "k sd" wording for ATR-normalised statistics | EXCLUDE | — | L2 [K8-T1b] | sd(z) is 0.62-0.75; use percentiles |

---

## 8. Deviations from the pre-registration (relevant to this document)

1. **T0.3 seeds** (implementation, before any run): `abs(hash(name))` seeds are salted per Python process and so not
   reproducible; replaced by fixed seeds {S1 101, S2 202, S3 303, S4 404}, replication seed 10000 + r.
2. **T1 added P2b_COOLDOWN7** (E16's code convention, `t − last > 6`) beside the pre-registered P2; labelled as added.
3. **T1b is post hoc** (after seeing H1.5): the Gaussian formula evaluated at the empirically standardised level. Labelled
   EXPLORATORY everywhere.
4. **REFRACTORY vs episode definition:** not a deviation, but a design limitation recognised after the run (§4.E caveat).
5. **T2** is a post-test re-analysis of splits E16 already spent (declared in the PREREG, T2.6).
6. **T2.5 formula wording (found by R10):** PREREG T2.5 writes the design effect as `n·var(cluster sums)/Σ(x − x̄)²`. The
   code (`t2_rc_spa.py` line 68) computes the standard `Σ_j S_j²/Σ(x − x̄)²`, which is smaller by exactly n/J. The code is
   right and the published numbers stand; the PREREG text is wrong and, being hashed, is left as is (BACKTESTING §6.D).

---

## 9. Open questions

1. Does the per-key rule leave any duplicates on the real Q state (key stability across M04 merges)? K8-X3.
2. Does AB_TRACK replicate on fresh BTC and CME data? K8-X4.
3. Is the M23 automaton reload-stable under different TradingView history depths (INV-8)? Not testable without the platform;
   K8-X2 covers identical histories only.
4. EX_STRUCT 15m hit-rate difference on fresh data (K8-X1, hit-rate route).
5. (R10) Why is sd(z) 0.62-0.75? The local ATR/sd ratio explains most of it (R10-R2). Two pre-registered parts failed:
   the variance-ratio route (3 of 7) and the Brownian TR/σ band at m = 5. Self-normalisation by the current bar's TR is
   not tested.

---

## 10. Sources (all opened or produced in this project unless stated)

| Source | Type | How verified |
|---|---|---|
| `dev-notes/brief/APEX_INFINITY_SPEC.md` Part XI §19-19.3, Part XXVII | project specification | read in this session |
| `apex/research/experiments/E16_setups.md` (A, B, C, D, E, R10) | project experiment (internal red-teamed) | read in this session |
| `apex/APEX_ARCHITECTURE.md` §0, §5, §10, §12 | project architecture | read in this session |
| `apex/MARKET_KNOWLEDGE_BASE/13_probability_calibration.md`, `17_risk_transaction_costs.md`, `18_pine_v6_implementation.md` | project atlas (educational synthesis; Pine statements cite the official manual) | headings and cited sections read in this session; the Pine manual itself not opened in this session |
| `33_VALIDATION/VALIDATION_PLAN.md` §3.7, §4.6, §5 | project validation plan | read in this session |
| [K8-T0, T1, T1b, T2] | tests run for this document | code and outputs in `apex/validation/python/kb/K8_signal_bt_data/` |
| [R10-R1 … R6] | red-team tests (pre-registered `R10_PREREG.md`, sha256 738bed4a…, hashed before the run) | `r10_redteam.py`, `r10_redteam_e16.py`; outputs `out/r10_redteam*.{json,log}` |
| Pine v6 reference manual (`barstate.isconfirmed`) and User Manual "Execution model" (rollback, `varip`) | official documentation | opened by R10 in the local docs mirror; supports INV-1 and the `var`-under-`isconfirmed` design |
| Level-crossing formula for Gaussian sequences; gambler's-ruin hit probability; Schmitt trigger; reject-option framing | general knowledge (educational) | not opened; formula numerically verified (T0.1); the others unverified |

---

## Red-team review (R10)

Reviewer: R10 independent red team, 2026-12-10. Verdict for this document: **pass with fixes**. Every number the author
computed reproduces. Several wordings overclaimed, and one causal explanation was arithmetically insufficient. None of the
decisions in §7 changes. New red-team tests were pre-registered in
`apex/validation/python/kb/K8_signal_bt_data/R10_PREREG.md` and hashed before running (sha256 `738bed4a…`,
2026-12-10T18:49:47Z, `out/r10_prereg.sha256`). Code is in `r10_redteam.py` (apexvenv: Python 3.13.18, numpy 2.5.5,
pandas 3.1.1, scipy 1.18.1) and `r10_redteam_e16.py` (E16 venv), with outputs in `out/r10_redteam*.{json,log}`.

### Changes made
1. **§0 row 2, §2 EX_COMPRESS row:** "borderline" and "not significant after the family-wide test" are corrected. On the 1h
   development gross-R cell, RC (p 0.026) and SPA_l (0.041) reject at 5%; only the pre-registered SPA_c (0.054) does not.
   RC's argmax there is LQ_APPROACH k0_R2_24 (mean 0.083, t 3.01), not EX_COMPRESS (the SPA argmax, t 3.33) [R10-R6]. The
   result is gross only and does not replicate on test (RC 0.86, SPA_c 0.152).
2. **§0 row 3:** the Gaussian run-length prediction is now stated at the standardised level. It gives 3.65-4.48, 0.79-0.98
   of the observed STATE/EDGE ratio, inside ×[0.8, 1.25] in 6 of 7 datasets (pre-registered R10-R3: PASS). The quoted
   "5.2 at u = 1" matched the data only by coincidence: the raw-level formula is the wrong level, because sd(z) < 1.
3. **§0 row 8 and §4.E (H1.5):** the explanation "ATR14 exceeds sd(ΔC₁) by 1.05-1.26" was insufficient (1/1.26-1/1.05 =
   0.79-0.95 > the observed 0.62-0.75). It is replaced by the R10-R2 result: the local ATR/sd median is 1.34-1.52 (7 of 7 in
   the pre-registered [1.3, 1.8]). Two failed parts of R2 are reported, and the cause is downgraded to L3.
4. **§4.E table:** NQL 1h ρ₁ is 0.949, not 0.950 (0.94946). **§4.E:** MIN DWELL 3 leaves counts identical in 4 of 7
   datasets, not 5 (NQL 5m 3,286 → 3,282, ES 1h 134 → 133, BTC 1h 1,034 → 1,032). The θ = 1.5 range of the
   standardised ratio is 0.88-1.21, not 0.89-1.21 (NQL 1h 0.879).
5. **§2 RV_CHOCH row:** "1 of 258 … about what chance gives" is wrong in direction. E16 B.10 puts the zero-mean null at
   about 6.5 such test cells, so 1 is fewer than chance. The development value is added. **TC_BREAKOUT row:** E16 counts
   this U-regime cell twice among its 5 replicated cells.
6. **§6.E:** "the hit-rate rise … is the δ/(S + D) term" is softened to "consistent with": its size has not been measured
   (K8-X5 not run). On a confirmed event both modes share hit/miss outcomes except at the horizon boundary, so the rise is
   selection.
7. **§3.D:** added the index convention (t_e = entry bar = emission + 1) and the difference from `apexstats.backtest`
   (touch target, horizon exit at O_{e+H}). The automaton matches the E16 simulator [E16 A.4].
8. **§8:** added deviation 6 (PREREG T2.5 design-effect wording). **§9:** added open question 5. **§10:** added the R10
   tests and the official Pine documentation R10 opened.

### Reproduced
- **K8 scripts re-run** (`t0_synthetic`, `t1_persistence`, `t1b_posthoc_crossing`, `t2_rc_spa`) in a scratch copy with
  outputs redirected:
  - T1 and T1b outputs are byte-identical.
  - T0 and T2 are identical in every field except run time (`secs`).
  - Every T0, T1, T1b and T2 number quoted in this document matches the outputs, except the items fixed above.
- **Lookahead audit:**
  - T1 policies are causal loops over bars ≤ t. The reference episodes are offline only and used only for scoring.
  - z20 uses ATR at t.
  - T2 is post-test and labelled as such.
  - No leakage found.
- **E16 citations checked against `E16_setups.md`:** B.1 and B.2 (52/53 of 59 negative; −0.091/−0.105 net; −0.010/−0.029
  gross), the B.3 and B.5 tables, B.4 (DSR 0.0007/0.0015; PBO), the B.6 abstention table with X1/X2, B.7 (the §6.E table),
  B.8, B.9, B.10 (605 cells; 5 vs 0.8; 29/34 and 7/14; 258; BTC_1h TC_RETEST). All match.
- **Maths re-derived (R10-R1, all PASS):**
  - With S = 10, D = 20, c = 1 and δ = 4: zero-edge net E = −c/S = −0.100.
  - Break-even p* = (S + c)/(S + D) = 0.3667.
  - BALANCED E[R] = 0, with hit rate (S + δ)/(S + D) = 0.467.
  - p_up(1; ρ = 0.95) = 0.03053, mean run L = 5.20 (u = 1) and 4.11 (u = 1.5).
  - The derivation in §6.D (algebra of (S + δ)(D − δ) − (D − δ)(S + δ) = 0) and the up-crossing formula
    Φ(u) − Φ₂(u, u; ρ) were checked by hand.
- **Pine claims:** `barstate.isconfirmed` ("the last (closing) update of the current bar") and rollback of non-`varip`
  variables on realtime ticks were confirmed in the official docs mirror. The `var`-under-`isconfirmed` design (INV-1) is
  supported.

### New tests (R10-R2, R10-R3, R10-R6), results as run
- **R2 (sd(z) cause):**
  - (a) sd(x)·√VR20 within ±0.07 of sd(z): 3 of 7 datasets. **FAIL** (needed 6). Predicted 0.73-0.80 vs observed
    0.62-0.75.
  - (b) Local ATR14_t / rolling-100 sd(ΔC₁) median in [1.3, 1.8]: 7 of 7. **PASS** (1.34-1.52).
  - (c) Brownian TR/σ in [1.3, 1.65] at m = 5 and m = 60 sub-steps: **FAIL** at m = 5 (1.15). m = 12 gives 1.29, m = 60
    gives 1.45, m = 400 gives 1.54; the continuum value is 1.596.
- **R3 (run-length formula at the standardised level):** pred/emp 0.79-0.98, within [0.8, 1.25] in 6 of 7. **PASS**
  (NQL 1h 0.79).
- **R6 (descriptive):** for each of the 18 T2 cells, R10 recorded the RC argmax (largest mean) beside the SPA argmax
  (largest t). They differ in 16 of 18 cells (the same only in 5m test edge and 1h dev net R). The doc's "best variant" is the SPA argmax throughout.

### Residual concerns
- The sd(z) magnitude is only partly explained. ATR_t includes bar t's own range, which may self-normalise z. This is
  untested, so "k sd" wording stays EXCLUDED; percentiles are the safe unit.
- The 1h gross-R RC rejection is a seen result on a spent split. Any later work on the E16 1h development window must
  count it.
- K8-X1 … X5 (fresh-data replications, the hit-rate law, per-key duplicate checks) are not run. INV-8 reload stability
  cannot be tested without the platform.
- The level-crossing and gambler's-ruin results rest on general knowledge plus the T0.1 numerical check; their primary
  texts were not opened.
