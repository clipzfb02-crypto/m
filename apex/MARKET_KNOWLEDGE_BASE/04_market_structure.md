# 04 · Market Structure and Price Action

Author role: R1, market structure and price action (professional futures trader and structure analyst). Spec coverage: APEX_ULTIMATE_SPEC section 3 (every listed item), the price-action, trend-following, mean-reversion, breakout, swing and scalping parts of section 2.2, and the structure-related parts of sections 11, 13, 19.1, 20 and 25.

**How to read the evidence tags**
- **[R1-Tn]** is a test I ran in this session. Scripts and raw outputs: `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r1_tools/` (`r1_struct.py` → `out_r1_struct.txt` for T1 and T2; `r1_bosref.py` → `out_r1_bosref.txt` for T3). Run with `python3 -I <script>`. They measure **mechanics only** (lag, density, survival of provisional pivots, event rates, convention differences). They make no forecasting claim, so they do not pre-empt the pre-registered E7 tests.
- **[study: key]** is a number from a combined study report (`brief/study/<key>.final.md`), replicated by that study's researcher B unless the tag says "A only".
- **[verified]** means I opened the source in this session. **[study-verified]** means a study report says it re-opened the source. **[unverified]** means neither.
- **E7** is the pre-registered structure experiment, `apex/research/experiments/E7_structure_rules.md`. Its section A was frozen on 2026-11-27, with SHA-256 `06cdcf26…` in `apex/validation/python/experiments/E7_structure_rules/out/prereg.sha256`. When this document was drafted (2026-11-28) E7 had no results, and the original text quoted no E7 outcome.
  - **[R10 update, 2026-11-29]** E7 has since been run and is marked COMPLETE (39 pre-registered tests, 6 pass the registered rule; E7 §B). It has **not yet been red-teamed**. R10 added its outcomes below, tagged **[E7 §x]**, wherever they bear on a claim. They replace the "NOT RUN" statements, and they change no "zero directional weight" recommendation.
- **[R10-Cn]** is a check run by the red-team reviewer: `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_struct04_tools/r10_checks.py` → `out_r10_checks.txt`, same loader and datasets. **[R10-C6]** is the second R10 pass in the same folder: `r10b_w1st.py`, `r10b_rwsub.py` and `r10b_rwseeds.py` → `out_r10b_*.txt`. It includes an independent re-implementation of the document's machine and of the v2 engine machine. All R10 checks are descriptive and exploratory, not pre-registered tests. The full change list is in "Red-team review (R10)" at the end.

**Datasets used by R1-T1..T3** (loaded with the E2 loader `apex/validation/python/experiments/E2_signals/e2data.py`, unchanged):

| ID | Data | Period | Bars |
|---|---|---|---|
| NQ_1h | NQ 1-minute back-adjusted continuous, resampled | 2022-12-26 → 2025-12-11 | 17,488 |
| ES_1h | CME ES 1h | 2025-03-21 → 2026-04-15 | 6,270 (4 roll bars, not excluded in this mechanics test) |
| BTC_1h | BTCUSD spot | 2016-01-01 → 2025-01-07 | 79,057 |
| NQ_5m | NQ 1-minute resampled, last 60,000 bars | 2025-02-06 → 2025-12-11 | 60,000 |

Every series is paired with a **sign-flip null**. Each bar is rebuilt in log price from the previous synthetic close, keeping its own gap, range and body, and mirrored with probability ½. This keeps volatility clustering and bar shapes and destroys direction. A quantity that is the same on real data and on the null is geometry, not market information.

Line numbers refer to the frozen DOL Engine v2 copy `brief/baseline_v2.pine` (2,448 lines).

---

## 0. Common notation and the knowable-at convention

All rules below use this notation.

- Bar t has O_t, H_t, L_t, C_t. τ = `syminfo.mintick`.
- **A_t** = Wilder ATR(14) at the close of t (`ta.atr(14)`). **A_{t−1}** is used wherever the current bar's own range would contaminate the threshold.
- **A^f_t** = max(A_t, ATR200_t) is the slow-floored ATR. It is used for width gates, as the engine's `atrE` (line 878) does, so a quiet hour does not shrink every gate.
- **Edge cases (all formulas below).** Every ratio has a positive denominator before it is used: A_t > 0 (and not na; until 14 bars exist, structure is UNDEFINED), DR_hi − DR_lo ≥ 0.5·A^f, and δ_t > 0. A failed guard gives na and "warming up", never 0. Levels that are na (no pivot yet) make the event impossible; they are not treated as 0.
- **u_H** is the horizon volatility unit from `09_volatility.md` (VOL module). It is used for any distance that feeds a forecast or a touch probability.
- **ε_eq** = max(0.10·A_t, 2τ) is the equality tolerance. 0.10 ATR is the engine's `eqTol`.
- **K@t** means "knowable at the close of bar t". In Pine this is the bar on which `barstate.isconfirmed` is true. An object "referenced to bar i, K@t" has its price on bar i, but nothing (score, signal, alert, drawing anchored as if known earlier) may use it before the close of bar t. Alerts use `alert.freq_once_per_bar_close` or are raised inside a `barstate.isconfirmed` block.
- **HTF events** are read with the documented non-repainting idiom `request.security(sym, tf, expr[1], lookahead = barmerge.lookahead_on)`. The Pine docs say: "The `[1]` offset to the series and the use of `lookahead = barmerge.lookahead_on` are interdependent. *Neither* can be removed without compromising the integrity of the function" (`concepts/repainting.md`, local mirror) [verified]. An HTF event confirmed at the HTF bar's close becomes K@ the close of the first chart bar of the next HTF period (see the BOS entry, timing).
- **Race geometry.** G(a, b) = b/(a + b) is the probability that price moves +a before −b **under a driftless continuous martingale model**. It is a model value, not an empirical probability, until a ledger has calibrated it on a defined target, sample and horizon. [R10-C2]: a Gaussian random walk with small steps gives 0.649 ± 0.003 for G(3.5, 6.5) = 0.650 and 0.747 ± 0.003 for G(1, 3) = 0.750. The horizon-limited version is `f_raceH` (engine line 466). It is the baseline every "which side first" claim must beat (study: bias_dol §0.1, ict_struct B2).

---

## 1. Scope and role in APEX

**The central finding.** Market structure is the best-defined objective vocabulary in discretionary trading, and it carries **no measurable information about direction or about which side's liquidity is taken first** at intraday horizons:
- The engine's draw vector `D` (50% structure weight, plus displacement and liquidity events) scored 47.4-52.7% on 8 markets, against 48.4-52.1% on matched random walks (study: ict_struct §0.1, 1H, first touch of ±1.5 ATR within 30 bars). The 8 markets include 4 correlated index futures, so fewer than 8 are independent (ict_struct §2.3).
- The HTF swing bias scored 48.3-52.4% (random walks 47.8-51.8%) (study: ict_struct §1.15).
- MSS scored 49.4% (n 4,032; random walks 50.3%) (study: ict_struct B1).
- Internal CHoCH scored 50.1% (n 2,467) (study: ict_struct B6).
- **[E7 §B0, §B6]** The pre-registered replication agrees.
  - The F3 state called the first-touched side −0.8 pp vs drift [−2.1, +0.5] (n 43,833 heavily overlapping bars, pooled 1h OOS).
  - 0 of 4 state-direction tests pass.
  - The states' 20-bar hit rate is 2.1-3.7 pp **below** the drift baseline, which is outside the sign-flip null.
  - BTC supplies about 70% of the OOS events.

What structure *does* give is **geometry, state and invalidation**:
- where the protected and weak extremes are;
- the dealing range, and so the race between them. It was calibrated in the study: 65.3% observed vs 65.8% predicted, n 12,148 (study: ict_struct B2). That measurement used the **v2 rule (defect A present)**. For the corrected rule recommended here, only exploratory R10 checks exist ([R10-C5], [R10-C6] in "Protected and weak extremes"). They are consistent with calibration within random-walk sampling spread, but they are not a test; STR-X8 decides;
- clear event timestamps;
- a structural stop location;
- range boundaries that act as liquidity levels.

APEX should therefore build a complete, correct, non-repainting structure engine and give it **zero fixed directional weight**. Any directional use must be earned per chart through the gated ledger (CAL).

**Modules fed** (names follow spec section 13 and the sibling documents):
- **STRUCT** (new, spec §3): pivots, swing sequence, internal/external state, events with knowable-at bars, dealing range, range boxes, transition state. This document defines it.
- **LIQ / DOL** (spec §4): confirmed swing pivots as BSL/SSL pools; range highs and lows; the weak extreme as a candidate objective; the protected extreme as the opposing barrier; sweep and failed-break classification (owned by `03_liquidity_theory.md`; this document supplies the break rules).
- **REG** (Market Regime Score A): structural trend/range/transition labels as descriptive context next to the volatility axis of `09_volatility.md`.
- **BIAS** (Directional Bias Score B): structure state as a *candidate* feature with zero prior weight (gated learning; study: ICTS-1, BIAS-1).
- **SETUP** (Setup Quality Score E): location (premium/discount, distance to the protected level), the structural stop, R:R geometry.
- **FCST**: invalidation level of the forward path; range edges and the protected level as barriers; leg state for the overshoot readout.
- **ALERT / UI**: BOS, CHoCH, MSS, failed-break and acceptance events. Structure labels, the dealing range and the bias table are optional and OFF by default (spec §17).
- **CAL**: ledger bits for structure claims (study: ICTS-8), so each chart measures them.

### 1.1 What DOL Engine v2 does today (`f_structure`, lines 708-782)

`f_structure(len)` runs on each of three timeframes (HTF/STF/EXE, `biasLen` = 3; lines 923-925) through the `[1]` + `lookahead_on` idiom.

| Part | Lines | What it does | Verdict |
|---|---|---|---|
| Pivots | 709-710 | `ta.pivothigh/pivotlow(len, len)`, i.e. fractal p = 3, K@ pivot bar + 3 | **Keep.** Add the tie count and first-print anchor (see Fractal swing pivots). |
| Running leg extremes | 729-730 | `legH/legL` = running max/min since the last break | **Keep** as the weak extreme W. It must not be reset by an internal break (defect B below). |
| Internal state `ibias` | 747-754 | Flips on a close through the *latest* confirmed pivot (LuxAlgo-like) | **Keep** as internal structure (see Internal versus external structure, and CHoCH). |
| Swing state `bias` | 755-774 | BOS re-arms the protected extreme; CHoCH needs a close through `protH/protL` | **Keep the design, fix two defects:** |
| Defect A (struct-F1) | 755-774 | `protL := legL`, and `legL` includes the previous break bar's own low. The protected low is therefore often the low of the *previous BOS candle*, not the higher low that launched the break | **Fix** (see Protected and weak extremes). [R1-T2] isolates defect A: its FIX arm still uses the latest-pivot BOS reference. The protected low differs on 42-51% of bullish bars and is a median 1.4-2.3 ATR deeper. In 33-42% of FIX flips the engine had not flipped yet; it caught up a median 4-8 bars later or never within that episode (33-50%). **[R10-C4]** Combined with the defect-B fix, the corrected machine flips 15.2 / 17.4 / 7.7 times per 1,000 bars (NQ1h / ES1h / BTC1h), against 14.6 / 18.7 / 12.5 for the engine. The two fixes pull flip frequency in opposite directions, so "the FIX rule flips earlier" holds only for defect A alone. |
| Defect B (BOS reference) | 731-759 | `swH` = the latest confirmed pivot high, so a close above a lower high *inside a pullback* counts as a swing BOS and resets `legH`, losing the weak high | **Fix** (see Break rules and BOS). It is a defect for the weak-extreme bookkeeping (the higher, unswept leg high is dropped). As a BOS *label* it matches the common latest-swing (LuxAlgo-like) convention. [R1-T3]: 41-46% of bullish engine BOS events close below the prior leg high (bearish 41-52%). The broken pivot sits a median 1.1-1.6 ATR below that leg high. (The 1.1-1.6 ATR gap is pivot to leg high, not close to leg high; R10 checked `r1_bosref.py`.) |
| Live-file note [R10] | — | A separate bug-fix pass has since edited the live `indicators/dol_engine.pine`. It adds `loPH` (lowest low since the latest highest swing-high pivot), so defect A is partly fixed there. The live file also applies the `hValid` fix (`hiS <= pivH`). `f_structure` now returns 14 elements: the last two are unshifted `bias, ibias`, read only on a confirmed chart bar that closes together with the requested bar (the struct-F2 approach of open question 3). Defect B is unchanged in the live file: `upBrk` still uses the latest pivot `swH` and resets `legH`. E7's "faithful port" (`e7lib.swing_structure`) ports this **live** version, not the frozen v2 rule. | Line numbers in this document stay on the frozen copy. Verified by R10 in the live file (lines ~750-834). |
| Dealing range | 727-779 | `rngH/rngL` = last pivot high / low, extended while broken | **Replace** with [protected, weak] (see Dealing range; study: ICTS-4). |
| `hValid/lValid` | 780-781 | Unswept if `hiS < pivH`; an exactly equal later high marks the pivot swept | **Fix** to `hiS <= pivH` (trade-through rule). Verified defect cs-hvalid-equal-high (`apex/research/WORKSPACE_INSPECTION.md` §4.1, row 14). |
| Output timing | 782 | Everything `[1]`-shifted | **Keep** (non-repainting). The one-chart-bar lag at an HTF close, and the stale reading over weekends (struct-F2), is lag, not repaint: document it and show the "as of" time. |
| Use in scoring | 1892-1895 | `sV = 0.5·htfBias + 0.3·stfBias + 0.2·exeIB` makes up 50% of `D` | **Remove the fixed weights** (no skill; study: ICTS-1, BIAS-1/2). |
| Bias table | 2294-2305 | Swing bias, falling back to the internal bias when the swing bias is 0 | Keep the look; label the fallback; tooltip "structure state, not a forecast". |
| Chart BOS for OBs | 1542-1547 | `close > obSwingH` (5-bar chart pivot) | Keep. Route through the same event stream (see BOS). |

---

## 2. Classification table

E = established mechanics or documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested or unsupported by tests. Grades refer to the concept's *predictive* claim unless stated.

| Concept | Class | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Fractal swing pivot (N-bar) | D (detector; "stops rest beyond swing extremes" is practitioner belief); A only for stop clustering just beyond FX **round numbers** (Osler) | strong (lag/density geometry); moderate-small for "holds more than a random level" (E7 Q1, not yet red-teamed); none (direction) | yes | K@ pivot + p. Density and lag are identical on the sign-flip null [R1-T1]. [E7 §B1]: traded through within 10 bars 2.1-2.4 pp less often than distance-matched random levels (F3 48.1% vs 50.3%, n 9,038 OOS; 6/6 markets). |
| ATR ZigZag pivot (directional change) | A (DC scaling laws) | strong (law); none (edge) | yes | Alternates by construction. Variable lag: median 1-2 bars (k 1.5) or 5-7 bars (k 3). |
| Percentage ZigZag pivot | D | none | yes | Not volatility-adaptive; redundant with the ATR ZigZag. |
| Developing (provisional) pivot | E (a definition of what is not yet known) | strong (it often vanishes) | yes | Only 20-39% of new local highs become confirmed p-pivots [R1-T1]. |
| Internal vs external structure | D | none (direction) | yes | Two knobs: pivot scale and break convention. |
| HH / HL / LH / LL | D (Dow) | weak (with-trend legs overshoot +2.6 pp vs null) | yes | Needs an alternating swing sequence and an equality band. |
| BOS (close through the leg-extreme swing) | D; A (daily TRB rule) | none intraday (E7 Q2: 0/10 follow-through tests pass OOS); null after data-snooping correction (daily; study grade "strong", classics not re-fetched) | yes | The reference level must be the leg extreme, not the latest pivot [R1-T3]. |
| CHoCH, latest-swing convention (internal) | D | none (50.1%, n 2,467) | yes | Flips about 2× as often as the protected convention [R1-T2]. |
| CHoCH, protected convention (swing) | D | none-weak: the post-hoc 53.7% (n 1,016) was **not confirmed** by E7 A_SCHOCH (52.0%, +2.0 pp vs drift [−1.6, +5.3], n 834 OOS, overlapping data) | yes | A ledger hypothesis at most, not a weight. |
| MSS (raid, then close through the STL formed before it) | D | none (49.4%, n 4,032) | yes | Event and alert only, with measured follow-through. |
| Protected / weak extremes | D (definition); A (race calibration) | strong as geometry for the v2 rule (65.3% vs 65.8%, n 12,148); moderate for the corrected rule. It is a martingale identity, and on 30 driftless random walks it is calibrated (mean −0.0 pp, sd 1.9 pp) [R10-C6]. On real 1h data the point estimates are −3.4 / −4.3 / −0.4 pp (NQ/ES/BTC) [R10-C5], within or at the edge of that spread; not yet tested (STR-X8) | yes | CAL grades it per chart. |
| Structural displacement | D | none-weak (51.3%, n 4,347); E7 Q3: only body ≥ 2 ATR passes (+0.47 ATR at 20 bars), and that is BTC-only | yes (ATR-normalised) | A qualifier, not a vote. Large intraday moves partly revert in the literature. |
| Failed breakout / breakdown | D | moderate-null (opposite edge at geometry) | yes | Close-based breakouts come back inside within 5 bars 53-62% of the time (null 48-53%). |
| Acceptance beyond a level | D (AMT) | none | yes | Time/close persistence rule; an event, not a forecast. |
| Trend continuation (structural trend state) | D; A (TSMOM at 1-12 months) | none intraday; strong monthly | yes | State, not signal, at chart horizons. |
| Trend exhaustion | C | none-weak | proxy | The overshoot law is memoryless; a 5m thin-hours climax effect is the only measured exception. The "extension percentile" closed form is not calibrated for the extension defined here [R10-C3]. |
| Consolidation / range formation | D; A (rectangles change distribution shape) | moderate (descriptive) | yes (frozen box) | Ranges do not raise P(both sides raided); compression does. |
| Compression / expansion | A (volatility clustering) | strong (volatility clustering); weak for "expansion after compression" (in ATR(14) units it is largely a unit artefact: E7 §B4); none (direction) | yes | Owned by VOL/REG (`09_volatility.md`). NR7 breaks do not continue. |
| Structural transition | D | none | yes (FSM) | A context label with hysteresis. |
| Dealing range [protected, weak] | D (ICT) | strong as race geometry for the v2 rule; moderate for the corrected rule (see protected extremes); none as direction (E7 Q5) | yes | Replace the engine's last-pivot range (ICTS-4). |
| Premium / discount / equilibrium | D (ICT) | none as direction (49.5% / 49.1%; E7 Q5: 0/5 OOS, sign changes with the period) | yes | In bullish structure, pos equals the driftless model value G for "weak high before protected low". That is a model value, calibrated only in the pooled study sample on the v2 rule; it is not a per-chart probability. |
| OTE / Fibonacci levels | C | none (no level effect) | yes | Owned by `05_ict_smc.md`; excluded as a target. |
| Trend following (structure-defined) | A (monthly); C (intraday) | strong monthly; none intraday | yes | Short-term trend has decayed since about 2009 on small-tick futures. |
| Mean reversion (structure-defined) | A (asset- and timescale-specific) | weak-moderate | yes | Equities and crypto at minutes; thin hours; not tradable after costs in the cited tests. |
| Breakout trading | C | moderate-null | yes | ORB 50.3% of 92,947 breaks [unverified, A only]; 20-bar breakout PF 0.86 after costs. |
| Swing trading on structure | D | none (geometry); open backtests negative | yes | Use for stop/target geometry, not edge. |
| Scalping on micro-structure | D | none; costs dominate | yes | Ties and costs on coarse-tick contracts. |

---

## 3. Features

### Fractal swing pivots (N-bar)
- **Classification:** D as a detector. The A evidence covers only part of the mechanism: Osler (2003, about 9,700 RBS orders) found stop-buys clustered just **above round numbers** (14.4% in 01-10 vs 7.4% in 90-99) and take-profits at them. Osler (2005) found cascades after crossing FX round numbers (academic_sr §1.4; price_action L18 "via search summary"; Osler's own papers could not be re-opened by B). That stops also cluster beyond **swing extremes** is practitioner belief (D) and was not measured by Osler. Grade: strong as geometry; moderate-small that confirmed fractal levels "hold" slightly more than random levels (E7 Q1, below); none as a directional signal.
- **Definition:** A swing high of strength (p_L, p_R) is a bar whose high dominates p_L older and p_R newer bars. Williams uses p = 2; ICT's "3-candle swing" is p = 1 (study: ict_struct §1.1).
- **Market mechanism:** Practitioners hold that resting stop and breakout orders accumulate beyond visible extremes, so a confirmed swing is a candidate liquidity pool. The measured analogue is round-number clustering (Osler, above); OHLC data cannot show the orders. The other side: whoever is stopped out, and whoever provides liquidity to their market orders. The pivot itself carries no information about which side wins next.
- **Mathematical implementation:**
  - **Pine native rule** (newest equal wins): SH_i ⇔ H_i ≥ max(H_{i−p_L..i−1}) **and** H_i > max(H_{i+1..i+p_R}). SL mirrors with lows.
    - TradingView does not document the tie rule. The `ta.pivothigh` reference says only "returns price of the pivot high point. It returns 'NaN', if there was no pivot high point" (`reference/ta.md`) [verified].
    - The asymmetric rule comes from two independent Pine runtimes, PineTS and PyneCore (study: smc_impl §1.15; unverified against TradingView itself).
  - **Leftmost-wins alternative** (used in E7 and in study ICTS-9): H_i > max(left) and H_i ≥ max(right).
  - **Tie count** k_tie(i) = #{j ∈ [i−p_L, i−1] : |H_j − H_i| ≤ 0.5τ}. It feeds the EQ count. The zone is anchored at the **first** equal print (study: SMC-8).
  - **K@ i + p_R.** The price belongs to bar i. Draw it at bar i only after confirmation; plotting with `offset = −p_R` by default is forbidden. The Pine docs call pivot-offset plots misleading repainting and recommend "plot **without** an offset by default" (`concepts/repainting.md`, pivot section) [verified].
  - **Defaults:**
    - p = 3 for structure on each requested timeframe (engine `biasLen`);
    - p = 5 for chart liquidity pools (engine `pivLen`);
    - p = 1 only for the MSS short-term level.
    - Justification: p = 3 gives about 19 pivots per 100 bars, p = 5 about 12 [R1-T1]. The choice is about lag and density. No p is predictively better (study: ict_struct).
- **Required data:** OHLC only.
- **Pine v6 availability:** `ta.pivothigh/pivotlow` built in, O(p) per bar. A hand-coded tie-aware variant uses `ta.highest/lowest` plus a p-bar loop (study: ICTS-9/SMC-8 code). Inside `request.security` it costs tuple elements: at most 127 across all `request.*` calls (`writing_scripts/limitations.md`, via study: ict_struct §4). Feasible.
- **Proxy limitations:** The pivot is an OHLC extreme. It cannot say whether stops actually rest there or how many. Equal highs on coarse-tick feeds are partly a tick-grid artefact. Ties at the window maximum occur in 22% of 5-bar windows on ES 5m and 40% on 6E 5m (study: ict_struct §1.1), and 3-11% on 1H futures. [R10] The EURUSD 1H figure (36-38%) is not in the report text; it comes from the study's raw output `ict_struct_b_tools/out_ties.txt` (0.357 and 0.375 on its two samples).
- **Useful when:** defining liquidity pools, structure references and invalidation levels, on any asset and timeframe.
- **Fails when:**
  - Fast trends with no p-bar pullback produce no pivot, so no BOS reference exists.
  - On coarse-tick or low-volatility feeds, ties suppress or move pivots.
  - Session gaps: the bars on either side of a gap belong to different auctions.
  - 71-75% of raided 3-candle swings were never 5-bar pivot pools, the same share as on random walks (74-76%) (study: ict_struct B5). This is a lag artefact, not lost information.
- **Validation experiment:** STR-X1 (= E7 Q1): stability (share superseded within 10 bars) vs a distance-matched random level. Also a 10-line TradingView check of `ta.pivothigh` vs the hand-coded rule on ES 5m (STR-X12b).
- **Existing evidence:**
  - [R1-T1], fractal pivots, real data (sign-flip null in brackets):

    | p | Lag (bars) | Pivots per 100 bars, NQ1h / ES1h / BTC1h / NQ5m | Median swing | Same-type repeats |
    |---|---|---|---|---|
    | 2 | 2 | 26.3 / 26.3 / 28.6 / 26.8 (null 26.3 / 26.6 / 27.4 / 26.5) | 1.8-1.9 ATR | 18-23% |
    | 3 | 3 | 19.0 / 18.7 / 20.3 / 19.2 (null 19.1 / 18.8 / 19.5 / 19.0) | 2.2-2.3 ATR | 18-23% |
    | 5 | 5 | 11.8 / 11.9 / 13.2 / 12.2 (null 11.9 / 12.2 / 12.2 / 12.0) | 2.8-3.1 ATR | 17-22% |

    That is about 4.3-4.9 F3 pivots per session day on 1H and about 53 on NQ 5m. "Same-type repeats" is the share of pivots whose predecessor is the same type, i.e. alternation violations.
  - Pine-rule tie effect: 12.0% of pivots on ES 5m and 40.6% on 6E 1m have an exact older tie in the left window (0.6-5.5% on 1H) (study: smc_impl §1.15).
  - **[E7 §B0, §B1]** (pre-registered; not yet red-teamed). Within 10 bars of confirmation, F2/F3/F5 levels are traded through 2.1-2.4 pp less often than distance-matched random levels: F3 48.1% vs 50.3%, n 9,038 OOS. That is 0.9-1.7 pp beyond the sign-flip null, with the same sign in 6/6 markets, and it passes the registered rule. The effect decays from N = 5 to N = 20, is about 4% of the base rate, and is 0.7-1.4 pp on NQ 5m. ATR-ZigZag levels show no such effect. E7 itself proposes it only as an optional, calibration-gated first-passage offset.
- **APEX recommendation:** **INCLUDE-CORE** (STRUCT, LIQ). Keep the native rule, add the tie count and first-print anchor, and never plot with an offset by default. **[R10] Conflict to reconcile:** E7 §E (same author, written later) recommends instead a **hand-coded leftmost-wins** pivot, with internal p = 3 and swing p = 5. smc_impl SMC-8 argues for keeping the native rule. The lead architect must pick one rule and record it in `SPEC_RECONCILIATION.md`. Redundancy: the same pivots feed the liquidity pool registry (03) and the structure engine. Count them once as levels; they are not evidence of direction.
- **Sources:** Pine v6 reference `ta.pivothigh` and `concepts/repainting.md` (local mirror) [verified]; study: ict_struct §1.1, B5; study: smc_impl §1.1, §1.15; Osler (2003) *J. Finance* 58(5) [study-verified via search summary in price_action L18]; [R1-T1].

### ATR ZigZag pivots (directional change)
- **Classification:** A (directional-change scaling laws: Glattfelder, Dupuis & Olsen 2011 [study-verified, full text]). Grade: strong as a law, none as an edge.
- **Definition:** A swing extreme is confirmed when price retraces δ_t = k·A_t from the running extreme of the current leg. Highs and lows alternate by construction.
- **Market mechanism:** It filters noise by size rather than by time. The overshoot after confirmation is approximately exponential with mean ≈ δ, which is also true for a driftless random walk (study: price_action §1.9). The detector is therefore a measuring device, not an informational edge.
- **Mathematical implementation:**
  - **Up mode.** Track the running max M, its bar b_M, and the running min m of lows **after** b_M.
    - If H_t > M: set M ← H_t, b_M ← t, m ← na (reset). A bar that sets a new extreme never confirms, because intrabar order is unknown.
    - Else: m ← min(m, L_t) (m ← L_t if na). If L_t ≤ M − k·A_t, confirm a swing high at b_M. **K@t.** Switch mode with M_down ← m, b ← bar(m): the lowest low after b_M, including bar t.
    - [R10] The reset of m on a new extreme was missing from the draft. Without it, m can hold a low from before b_M. `r1_struct.py` (`opp = nan` on a new extreme) and E7 §E S3 implement the reset.
  - Mirror for down mode.
  - Defaults:
    - k = 2 for "legs" (about a Brooks leg) in the shared leg engine (FCST overshoot readout, price-discovery projections);
    - k = 3 for "swings" (about 5 pivots per 100 bars, median swing about 5 ATR).
    - These follow study price_action §1.1 and the shared block (PA, section 4).
  - Option: δ_t = k·√(A14_t·A100_t), the horizon-matched blended unit of study quant_regime §1.6. It corrects ATR14's volatility-state (mean-reversion) bias and is robust intraday at a = 0.5, but it hurts on daily bars. **[R10]** The draft said it "dampens the session-hour effect". That is unverified, and a slower unit carries New York's ranges into Asia even more. The session-hour effect itself is real: P(overshoot ≥ 1δ) is 0.33 for legs confirmed in Asia vs 0.44-0.45 in the London/NY morning on CME 1H (study: price_action B1). Its documented remedy is a time-of-day volatility clock or a deseasonalised ATR (QPOT-03 / TIME-2; E7 §E S3 via E4). To be validated (STR-X1, STR-X8).
- **Required data:** OHLC and ATR.
- **Pine v6 availability:** O(1) state machine on confirmed bars (`var` floats and ints, a 3-element pivot ring); the code block is in study price_action §4, "Shared building block". Feasible, cheap, no `request.*` needed on the chart timeframe.
- **Proxy limitations:** δ is in ATR units, so it inherits ATR's lag after volatility regime changes. A gap bar can confirm a pivot with no tradable price in between. The intraday volatility clock changes pivot density by hour: on NQ 1h, ZA1.5 gives 7.9 pivots per 100 bars in Asia vs 29.9 in New York, while fractal F3 density is flat across sessions [E7 §B1].
- **Useful when:** an alternating swing sequence is needed (HH/HL typing, legs, overshoot readout), and pivots must scale with volatility across assets.
- **Fails when:** volatility shifts abruptly (pivot drought after a spike, flood in quiet hours); the lag is long and variable for k = 3 (p90 14-18 bars).
- **Validation experiment:** STR-X1 (= E7 Q1: ZA1.5, ZA3) for stability and lag; STR-X8 for the overshoot readout calibration by session clock.
- **Existing evidence:**
  - [R1-T1]:

    | k | Lag mean / median / p90 (bars) | Pivots per 100 bars, NQ1h / ES1h / BTC1h / NQ5m | Median swing | Provisional-extreme survival |
    |---|---|---|---|---|
    | 1.5 | 2.1-2.4 / 1-2 / 4-5 | 16.9 / 17.6 / 17.7 / 17.8 | 2.7-2.9 ATR | 0.30-0.35 |
    | 3 | 6.5-8.9 / 5-7 / 14-18 | 5.7 / 5.6 / 4.9 / 5.0 | 5.0-5.3 ATR | 0.17-0.22 |

    Nulls agree within a few percent, except BTC survival (real 0.35 / 0.22 vs null 0.31 / 0.18).
  - Overshoot law: pooled mean overshoot/δ ≈ 1.05-1.10; P(≥ 1δ) 0.34-0.39 vs e⁻¹ = 0.368; the previous leg's size carries no information (corr −0.03 to +0.03); real legs are 7-13% shorter than in a bar-shuffled null at k = 2 (study: price_action T1, about 39,000 legs).
- **APEX recommendation:** **INCLUDE-CORE** (STRUCT leg engine, k = 2; optional swing scale k = 3). Redundancy: it overlaps with fractal pivots. Use the ZigZag for the alternating sequence and legs, and fractal pivots for liquidity pools.
- **Sources:** Glattfelder, Dupuis & Olsen (2011), *Quant. Finance* 11(4), arXiv 0809.1040 [study-verified, full text]; Glattfelder & Golub (2022), arXiv 2204.02682 [study-verified]; study: price_action §1.1, §1.9, T1, B1, §4; [R1-T1].

### Percentage ZigZag pivots
- **Classification:** D. Grade: none.
- **Definition:** The same as the ATR ZigZag, with a constant threshold δ_t = π·M (a fixed percentage of the running extreme).
- **Market mechanism:** None beyond the ATR version. A constant percentage ignores volatility regimes.
- **Mathematical implementation:** As above with δ_t = π·M_t. In R1-T1 and E7, π = the in-sample median of k·A_t/C_t, so the comparison with the ATR version is fair. **K@** the confirming bar.
- **Required data:** OHLC.
- **Pine v6 availability:** As above. Feasible.
- **Proxy limitations:** In high-volatility regimes it floods with pivots; in quiet regimes it starves. Spec §13.1 forbids thresholds that only suit one instrument or regime.
- **Useful when:** daily and weekly equity charts, where traders think in percent; long histories with large price-level changes.
- **Fails when:** intraday (session clock), and across volatility regimes.
- **Validation experiment:** STR-X1 (E7 ZP1.5, ZP3) as a comparison arm only.
- **Existing evidence:** [R1-T1]: with matched median thresholds it gives similar density at 1.5 (18-21 per 100 bars). At 3 it gives shorter, more uneven lags (median 1-2, p90 8-14) and smaller median swings (3.0-4.0 ATR) than the ATR version. [R10] Part of that comes from density: at 3 the percentage version prints 7.0-8.9 pivots per 100 bars vs 4.9-5.7 for ZA3 (same output file), so it is not density-matched at that scale. [E7 §B0.1]: ZP1.5 levels passed the Q1 "hold" test (−2.4 pp vs random levels); ZP3 failed its null band.
- **APEX recommendation:** **RESEARCH-ONLY** (an E7 comparison arm). Redundant with the ATR ZigZag.
- **Sources:** [R1-T1]; E7 §A3.

### Developing versus confirmed pivots
- **Classification:** E (definition of information availability). Grade: strong (the measured vanish rates).
- **Definition:**
  - A **developing (provisional) pivot** is a bar that currently satisfies the left-side and the right-side-so-far conditions: stage j = j right bars seen, all lower.
  - A **confirmed** pivot satisfies the full rule.
  - The **running extreme** W_t (the max high since the leg started) is a different object. It is monotone and always known, but it is not a pivot.
- **Market mechanism:** None. This is about what can be known at bar t.
- **Mathematical implementation:**
  - Developing SH at bar i, stage j < p_R: H_i ≥ max(H_{i−p_L..i−1}) and H_i > max(H_{i+1..i+j}). K@ i + j as *provisional* only.
  - Confirmed at stage p_R: **K@ i + p_R.**
  - ZigZag provisional extreme: the current M. It is confirmed only by a δ retrace.
  - **Rules:**
    1. Provisional pivots never enter scores, signals, alerts, ledgers or the dealing range.
    2. They may be drawn only with an explicit option, in a distinct dotted style labelled "provisional".
    3. The running extreme W may be used as a level (weak extreme) because its value at bar t is fully determined by bars ≤ t. It is labelled "running high", not "swing high".
- **Required data:** OHLC.
- **Pine v6 availability:** Trivial (`ta.highest` comparisons). Drawing provisional objects needs object deletion and recreation on the last bar only. Feasible.
- **Proxy limitations:** N/A.
- **Useful when:** traders want to see a forming swing; an optional live preview.
- **Fails when:** shown without a label, it is the classic misleading repaint.
- **Validation experiment:** STR-X12 (prefix-invariance repaint test: no confirmed structure object or event may change when future bars are appended).
- **Existing evidence:** [R1-T1], P(confirmed | provisional at stage j), real data:
  - F3: stage 0 / 1 / 2 = 0.26-0.34 / 0.63-0.68 / 0.83-0.86.
  - F5: stage 0 = 0.20-0.29; stage 4 = 0.88-0.91.
  - F2: stage 0 / 1 = 0.31-0.39 / 0.75-0.79.
  - ZigZag provisional extremes become the pivot 30-35% of the time (k 1.5) and 17-22% (k 3).
  - So even one bar before confirmation, 9-25% of provisional pivots vanish (F5 9-12%, F3 14-17%, F2 21-25%).
- **APEX recommendation:** Confirmed pivots: **INCLUDE-CORE**. Provisional display: **INCLUDE-OPTIONAL** (off; labelled; excluded from alerts). Redundancy: none.
- **Sources:** Pine `concepts/repainting.md` (pivot section; `barstate.isconfirmed` in `concepts/bar_states.md`, which notes it "will not work when used in a `request.security()` call") [verified]; [R1-T1].

### Internal versus external structure
- **Classification:** D. Grade: none for direction.
- **Definition:** Structure has two independent knobs:
  1. **Scale**: which swings count (fractal p, ZigZag k, or timeframe).
  2. **Convention**: which level flips the state.
     - **Internal (minor)** structure flips on a close through the *latest* confirmed opposite swing.
     - **External (major / swing)** structure flips only on a close through the *protected* extreme.
  - Separately, "internal liquidity" means pools inside the current dealing range, and "external liquidity" means pools beyond its extremes. That is a location concept, not a state.
- **Market mechanism:** Different participants act at different scales. A pullback that breaks minor structure can be a continuation at the major scale. The same move can be an internal CHoCH and an external BOS at once (study: ict_struct §1.4).
- **Mathematical implementation:**
  - **Internal state** i_b ∈ {−1, +1}:
    - i_b ← +1 on C_t > SH_latest (the latest confirmed swing high not yet broken under the internal rule); i_b ← −1 on C_t < SL_latest.
    - The broken level is consumed until the next pivot confirms.
    - K@t. This is the engine's `ibias`.
  - **External state** b: the protected-convention machine of the BOS, CHoCH and protected-extremes entries below.
  - **Nested order (ICT STH/ITH/LTH):** an ITH is an STH with a lower STH on each side, i.e. the middle of three consecutive same-type swing prices. It is K@ the confirmation of the right neighbour (study: ict_struct §1.2).
  - **APEX default:** internal and external on the same pivot scale (F3) on each requested timeframe. "External" context comes from the HTF external state (spec §11).
- **Required data:** OHLC; HTF requests.
- **Pine v6 availability:** Two state machines per timeframe inside the `f_structure` pattern; the tuple grows by a few elements per call (budget 127). Feasible.
- **Proxy limitations:** Scale labels ("internal", "intermediate") have no canonical numeric definition. LuxAlgo uses sizes 5 and 50; ICT uses nesting (study: smc_impl §1.2).
- **Useful when:** describing pullback vs trend; choosing the invalidation scale.
- **Fails when:** in ranges, internal structure flips on every pullback.
- **Validation experiment:** STR-X6 (= E7 Q6): state as a direction call vs drift and geometry, for F3, F5, ZA3 and HTF-F3.
- **Existing evidence:**
  - Internal CHoCH 50.1% (n 2,467) vs random walk 50.4%; swing CHoCH 53.7% (n 1,016) vs 50.1% (study: ict_struct B6, post hoc).
  - [R1-T2], per 1,000 bars, latest-swing vs protected (FIX) flips: NQ1h 39.9 vs 22.4; ES1h 38.1 vs 23.8; BTC1h 33.7 vs 18.1; NQ5m 35.6 vs 19.8. Mean state run length 25-30 vs 42-55 bars. Nulls are similar.
  - **[E7 §B6, §B7]** As every-bar direction calls (pooled 1h OOS, n 45,480 bars), the F3, F5, ZA3 and HTF states show no mean edge (excess y20 −0.03 to −0.09 ATR, every CI includes 0). Their 20-bar hit rates are 2.1-3.7 pp **below** drift, outside the null. The engine swing bias shows the same −2.8 pp. This is a mild contrarian sign with no mean edge, and it is not a probability.
- **APEX recommendation:** External: **INCLUDE-CORE** (STRUCT state, zero direction weight). Internal: **INCLUDE-OPTIONAL** (display and event stream; off by default). Redundancy: internal and external at the same scale share pivots. Never sum them (the engine's `sV` did).
- **Sources:** study: ict_struct §1.2, §1.4, B6; study: smc_impl §1.2; [R1-T2].

### Swing classification: HH, HL, LH, LL
- **Classification:** D (Dow theory). Grade: weak (with-trend legs overshoot slightly more).
- **Definition:** Compare each alternating swing high with the previous swing high, and each swing low with the previous swing low.
- **Market mechanism:** A sequence of higher highs and higher lows is the definition of an uptrend in Dow theory. Long-horizon Dow timing has support (Brown, Goetzmann & Kumar 1998 [study-verified, abstract]).
- **Mathematical implementation:**
  - Take the alternating sequence from the ZigZag (natively alternating) or from fractal pivots with the **leg-closing rule**: the swing high of a leg is the max of all same-type fractal pivots since the last opposite pivot, final when the next opposite pivot confirms.
  - For a swing high S_k: HH if S_k > S_{k−1} + ε_eq; LH if S_k < S_{k−1} − ε_eq; EH (equal high) otherwise. Lows mirror (HL, LL, EL).
  - **K@** the confirmation bar of S_k (ZigZag), or of the opposite pivot that closes the leg (fractal leg-closing rule).
  - This avoids revising earlier labels: a later higher same-type pivot never rewrites a past label.
- **Required data:** OHLC.
- **Pine v6 availability:** A small ring of the last 4 swings; label objects optional. Feasible.
- **Proxy limitations:** Without the equality band, tick noise flips HH/LH. Without alternation, 17-23% of fractal pivots follow a same-type pivot [R1-T1].
- **Useful when:** the descriptive trend label; the user display; the REG descriptor.
- **Fails when:** in ranges (alternating HH/LH noise); after gaps.
- **Validation experiment:** STR-X6 (as a state); the HH+HL "with-trend leg" flag is a ledger feature (STR-X11).
- **Existing evidence:** With-trend legs (up-leg from a higher low) overshoot +0.06 to +0.14 δ more than counter-trend legs; P(OS ≥ 1δ) is +2.6 pp vs the null contrast on 1H, n 13,823 (study: price_action B1(b)). Weak.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (labels off by default; the sequence is used inside STRUCT). Redundancy: it equals the external trend state at the same scale. Do not count both.
- **Sources:** study: price_action §1.6, B1; Brown, Goetzmann & Kumar (1998) *J. Finance* 53 [study-verified, abstract]; legacy Liquidity Flow Pro typing (`apex/legacy/liquidity-flow-pro.pine` lines 694-695, 723, 733: raw sign without an equality band).

### Break rules and the BOS reference level
- **Classification:** D (convention). Grade: none. No published comparison of body vs wick confirmation exists (study: smc_impl §1.2).
- **Definition:** A rule that decides when price has "broken" a reference level R, plus the rule that decides **which** level is the reference.
- **Market mechanism:** A close beyond a level means the bar's final auction price was accepted there. A wick beyond it means price traded there and was rejected by the close (a sweep or probe; this belongs to the liquidity module).
- **Mathematical implementation:** Bullish case; bearish mirrors.
  - **Close rule (default):** C_t > R + β·A_t, with β = 0 by default (consensus: LuxAlgo, `smartmoneyconcepts` `close_break=True`, DOL v2). β = 0.1 is offered as "buffered", like the legacy LFP `penReq`.
  - **Full-body rule (strict option):** min(O_t, C_t) > R.
  - **Wick rule:** H_t > R. It is **not used for structure.** A wick-only bar (H_t > R ≥ C_t) is classified as a probe or sweep by the liquidity module.
  - **Ambiguous bar:** a bar that breaks both an up and a down reference under the same rule is skipped and flagged.
  - **Reference for the external BOS (extreme convention):** R^H_t = max{SH_k : SH_k confirmed at or before t−1, pivot bar of SH_k **at or after** the last bullish break bar}, i.e. the highest confirmed swing high of the current leg. It is na until a swing high confirms after the break. In state b = 0 (no break yet), R^H = the latest confirmed, unbroken swing high.
    - [R10-C4] The draft said "after". The break bar itself is often the leg's top pivot, and excluding it re-creates defect B. Under the strict reading the reference differs on 13.6% / 13.5% / 17.3% of BOS events (NQ1h / ES1h / BTC1h), and the state differs on 1.5-6.9% of bars.
  - **Reference for the internal BOS (latest convention):** the latest confirmed swing high not yet broken (DOL v2 `swH`).
  - **K@t.**
- **Required data:** OHLC.
- **Pine v6 availability:** Comparisons on confirmed bars; `var` references. Feasible.
- **Proxy limitations:** The close is the last trade of the bar. On thin bars and on bars that span session boundaries it may not represent acceptance.
- **Useful when:** any structure event; a consistent definition across modules.
- **Fails when:**
  - Gap opens jump the level with no trade at it (equities and futures after a halt). Flag "gap break".
  - Continuous-futures roll gaps (back-adjusted vs unadjusted series differ).
- **Validation experiment:** STR-X2 (= E7 Q2): false-break rate within 5 bars and follow-through for close vs wick, paired by pivot method; STR-X7 for the extreme vs latest reference.
- **Existing evidence:**
  - [R1-T2], structure flips per 1,000 bars on F3 pivots, close / wick / buffered 0.1 ATR / full body:

    | Data | Close | Wick | Buffered | Full body |
    |---|---|---|---|---|
    | NQ1h | 22.4 | 41.6 | 20.7 | 14.6 |
    | ES1h | 23.8 | 41.0 | 22.5 | 19.3 |
    | BTC1h | 18.1 | 34.1 | 16.1 | 12.0 |
    | NQ5m | 19.8 | 34.3 | 17.9 | 13.6 |

    Nulls are close (e.g. NQ1h 21.6 / 39.2 / 20.2 / 14.6). The wick rule multiplies state flips by 1.7-1.9; full-body cuts them by 19-35% [R10-C1 recomputed: 34.8 / 18.9 / 33.7 / 31.3%]. This is geometry.
  - [R1-T3]: with the latest-pivot reference, 41.8% (NQ1h, n 371), 41.1% (ES1h, n 146), 46.4% (BTC1h, n 1,618) and 44.0% (NQ5m, n 1,209) of bullish "BOS" events close below the leg's prior high. The broken pivot sits a median 1.1-1.6 ATR below that leg high. Nulls 44-46%. (R10 re-ran `r1_bosref.py`: real-data lines identical.)
  - [R10-C4] With the leg-extreme reference and the FIX protected rule together, swing BOS events fall to 21.8 / 22.5 / 14.4 per 1,000 bars (NQ1h / ES1h / BTC1h), from 35-38 with the latest-pivot reference.
  - **[E7 §B2]** (pooled 1h OOS; F2-F5 and ZA pivots).
    - Close and wick confirmation have the same follow-through: paired Δ ex20 within ±0.04 ATR, all n.s. No break definition shows follow-through OOS (0/10).
    - The close rule has 21-23 pp fewer 5-bar false breaks (by construction, partly) and fewer opposite breaks within 10 bars (F3: 21.2% vs 34.9%).
    - After a close break, a re-close through the level within 5 bars is 4.5-7.7 pp more frequent than an equal-size extension, outside the null. This comes mostly from BTC.
- **APEX recommendation:** **INCLUDE-CORE**: close rule (β = 0) as default, body as the strict option, extreme reference for external structure, latest reference for internal. Wick rule: **EXCLUDE** for structure (use it only for sweeps). Redundancy: the break rule is shared with the sweep/acceptance lifecycle (03). Use one definition.
- **Sources:** study: smc_impl §1.2; study: ict_struct §1.3; `apex/legacy/liquidity-flow-pro.pine` lines 850-868; [R1-T2], [R1-T3].

### Break of structure (BOS)
- **Classification:** D. A for the daily analogue (trading-range-break rule). Grade: none intraday; the daily TRB result is null after data-snooping correction.
- **Definition:** A close through the current leg's highest confirmed swing high while the external state is already bullish (continuation). Bearish mirrors.
- **Market mechanism:** The practitioner account: a new high accepted on a close forces shorts above the old high to cover and triggers breakout entries. The documented analogue is measured at **FX round numbers, not at swing highs**: crossing them adds +0.27 to +2.35 hundredths of a percent over 15 minutes to 2 hours, gone at 1-2 days (Osler 2005, as read by researcher A in academic_sr; B could not re-open it). The other side: responsive sellers and profit-takers.
- **Mathematical implementation:** Bullish case, from state b = +1 or 0.
  1. **Trigger:** C_t > R^H_t (+β·A_t), K@t.
  2. **Protected low:** P_L ← min{L_s : s ∈ [bar(R^H_t), t]} (the FIX rule; see protected extremes).
  3. **Weak high and leg:** W_H ← max{H_s : s ∈ [bar(R^H_t), t]}; leg start ← t; R^H ← na; b ← +1.
     - [R10] The draft (and v2) used W_H ← H_t. That drops a higher wick probe printed between the pivot and the break bar (H > R^H with C ≤ R^H). The max over [bar(R^H), t] equals H_t when there was no probe.
  4. **BOS counter:** n_BOS ← n_BOS + 1 if b was already +1 (the first break from b = 0 is an "initial break").
  5. **Each later bar:** W_H ← max(W_H, H_t).
  6. **Attributes stored with the event:** break distance (C_t − R)/A_t; displacement flag; gap flag; HTF state at t; bars since the last BOS.
  - **HTF timing:** for an HTF BOS read through `[1]` + `lookahead_on`, the event is K@ the close of the first chart bar of the next HTF period. Over weekends and holidays the next HTF bar can be days away (struct-F2). The UI shows "as of <HTF bar time>".
- **Required data:** OHLC.
- **Pine v6 availability:** Confirmed-bar state machine. P_L needs the min low since bar(R^H): keep a running min that is reset when R^H changes; the reset costs one loop of at most p bars at confirmation. Feasible, O(1) amortised.
- **Proxy limitations:** "Acceptance" is proxied by one close.
- **Useful when:** describing trend continuation; anchoring the dealing range; the OB/FVG "took liquidity and broke structure" gate (05).
- **Fails when:** in ranges (BOS then immediate failure); after gaps; on roll bars.
- **Validation experiment:** STR-X2, STR-X6, STR-X7.
- **Existing evidence:**
  - Intraday technical rules on US index futures do not survive data-snooping tests (Marshall, Cahan & Cahan 2008 [study, not re-fetched]).
  - TRB on the DJIA 1897-1986 was significant against bootstrap nulls (Brock, Lakonishok & LeBaron 1992) but not out of sample after correction (Sullivan, Timmermann & White 1999) [study: classics, not re-fetched]. Profits were eliminated by costs on Chinese indexes (Zhu et al. 2015, arXiv 1504.04254 [study-verified, abstract]).
  - Tangirala (SSRN 7483658): 44 open-source SMC detectors, 2.2 M events, none beat random entry [study-verified abstract via skeptic §0.1].
  - BOS events: 35-38 per 1,000 bars on F3, close rule, **latest-pivot reference** [R1-T2]. With the recommended leg-extreme reference: 14.4-22.5 per 1,000 [R10-C4].
  - [E7 §B2] 0/10 BOS/CHoCH follow-through tests pass OOS. IS +0.14 to +0.40 ATR at 20 bars; OOS −0.07 to +0.08 ATR, every CI includes 0. Per market, CME is negative and BTC positive.
- **APEX recommendation:** **INCLUDE-CORE** as an event and a state update with zero direction weight. Redundancy: a BOS overlaps with the "close beyond N-bar high" breakout (Donchian) and with sweep-hold events (03). Dedupe to one structural event per bar per side.
- **Sources:** study: ict_struct §1.3, §2.1 S1, S11; study: academic_sr §0.6; [R1-T2].

### Change of character (CHoCH)
- **Classification:** D. Grade: none (internal convention); none-weak (protected convention). The post-hoc study hint was not confirmed by E7 (see evidence).
- **Definition:** The first close through the level that defends the current external state. Two conventions exist (study: ict_struct §1.4):
  - **Latest-swing (LuxAlgo / most TradingView SMC scripts):** a close through the latest confirmed higher low.
  - **Protected (DOL v2 swing bias, closer to ICT's "ITL is protected"):** a close through P_L, the low of the pullback that launched the last BOS.
- **Market mechanism:** Failure to defend the low that produced the last advance means the buyers who drove the leg are no longer supporting it. That is a change of state, not a forecast of the next move.
- **Mathematical implementation:** Bearish CHoCH from b = +1.
  - Trigger: C_t < P_L (−β·A_t). **K@t.**
  - Then: P_H ← W_H (the top of the failed leg becomes the protected high); W_L ← L_t; b ← −1; record the event with its attributes.
  - Internal CHoCH: i_b flips against its prior value on a close through the latest swing.
  - Note: a CHoCH can occur with no swing low confirmed since the BOS. P_L exists from the break bar, so the state machine never waits for a pivot to flip.
- **Required data:** OHLC.
- **Pine v6 availability:** As for BOS. Feasible.
- **Proxy limitations:** As for BOS.
- **Useful when:** marking state transitions; invalidating setups; alerts.
- **Fails when:** after a deep protected level (DOL v2 defect A), the CHoCH comes late or not at all; in ranges the latest-swing convention whipsaws.
- **Validation experiment:**
  - STR-X6 (state as direction).
  - STR-X7: does the FIX protected rule raise the 10-bar flip-back (whipsaw) rate compared with the engine rule, and by how much does it advance flips?
  - STR-X11: confirmatory test of the swing-CHoCH hint on fresh data.
- **Existing evidence:**
  - Swing CHoCH 53.7% (n 1,016; random walk 50.1%); with the HTF swing 55.3% (n 485); ≥ 52% in 6 of 8 markets. Selected after looking (study: ict_struct B6).
  - Internal CHoCH 50.1% (n 2,467).
  - Mahadzva (SSRN 7430998) reports "fade the CHoCH+FVG reversal" on G10 FX; graded weak and never opened by the project (study: ict_struct S2).
  - [R1-T2]: CHoCH per 1,000 bars, ENG / FIX / latest: 14.5 / 22.3 / 39.9 (NQ1h), 18.5 / 23.6 / 38.0 (ES1h), 12.5 / 18.1 / 33.7 (BTC1h), 14.6 / 19.8 / 35.6 (NQ5m).
  - **[E7 §B7]** (pre-registered A11.3; not yet red-teamed). Swing CHoCH continued 52.0%, +2.0 pp vs drift [−1.6, +5.3], n 834 OOS (IS +1.6 pp), so the study hint is **not confirmed**. Swing BOS: −2.6 pp [−5.3, +0.2]. E7 ported the **live** engine machine (the `loPH` partial fix of defect A, with the latest-pivot BOS reference). The corrected machine recommended here has no CHoCH follow-through test yet (STR-X11).
- **APEX recommendation:** Protected CHoCH: **INCLUDE-CORE** (event and state, zero weight; ledger bit `CHOCH` per study ICTS-8, which is RESEARCH-ONLY until STR-X11 passes). Internal CHoCH: **INCLUDE-OPTIONAL** (display/alerts off). Redundancy: a CHoCH often coincides with an MSS and with a failed BOS of the prior leg. Dedupe events; do not count both.
- **Sources:** study: ict_struct §1.4, B6, S2; study: smc_impl §1.2; [R1-T2].

### Protected and weak extremes
- **Classification:** D (definition); A for the race calibration. Grade: strong as geometry for the v2 rule (study B2). Moderate for the corrected FIX rule: it holds as a martingale identity and passed an exploratory random-walk check [R10-C6], but there is no out-of-sample test yet (STR-X8).
- **Definition:**
  - In a bullish external state, the **protected low** P_L is the low of the pullback that launched the last break: the structural invalidation.
  - The **weak high** W_H is the running high of the current leg: the textbook objective.
  - Bearish mirrors.
- **Market mechanism:** Practitioners hold that traders who bought the pullback place stops below P_L, and that breakout and short-covering orders sit above W_H. OHLC data cannot confirm either. What is measurable is the race between the two levels, which is first-passage geometry.
- **Mathematical implementation:**
  - **FIX rule:** P_L ← min{L_s : s ∈ [bar(R^H), t_break]}. **K@** t_break.
  - **DOL v2 (ENG) rule:** P_L ← min{L_s : s ∈ [t_prevbreak, t_break]}. This includes the previous break bar's low (lines 755-759), which produces defect A (struct-F1).
  - On a CHoCH, P_H ← W_H.
  - W_H ← max(W_H, H_t) on each bar, **K@t**. Internal breaks must not reset W_H (defect B).
  - **Weak-first readout:** WF_t = G(W_H − C_t, C_t − P_L) = (C_t − P_L)/(W_H − P_L) = pos_t. Horizon version: `f_raceH`.
  - Display it as "W1st (geometric)". In the study's pooled sample, **for the v2 rule**, it is a calibrated outcome frequency (target: weak extreme traded through before the protected extreme; 8 markets, 1H, races run to resolution). Per chart, and for the corrected rule, it must be graded by CAL before the word "probability" is used.
  - Guards: WF is defined only when P_L < C_t < W_H and W_H − P_L ≥ 0.5·A^f. With a buffered CHoCH (β > 0), or after a skipped ambiguous bar, C_t can sit below P_L without a flip. WF is then clamped to [0, 1] and flagged "at invalidation"; it is not extrapolated.
- **Required data:** OHLC.
- **Pine v6 availability:** Already computed in v2 (`protH/protL`, `legH/legL`). The fixes change a few lines. Feasible.
- **Proxy limitations:** "Protected" is a convention. No order-book evidence shows stops actually rest there.
- **Useful when:** structural stop placement (SETUP, FCST invalidation); weak extreme as a DOL candidate; dealing range.
- **Fails when:** gap or roll bars create artificial extremes; with very deep protected levels (old ENG rule) the stop becomes uninformative.
- **Validation experiment:** STR-X7 (FIX vs ENG); STR-X5 (dealing range); the CAL ledger grades W1st per chart.
- **Existing evidence:**
  - Weak-before-protected race: 0.653 observed vs 0.658 geometry, n 12,148 (8 markets 1H); random walks 0.673 / 0.675. Per market −3.4 pp (CL) to +3.0 pp (BTC) (study: ict_struct B2).
  - [R1-T2], FIX vs ENG: the protected low differs on 42.5% / 44.1% / 50.9% / 44.0% of bullish bars (NQ1h / ES1h / BTC1h / NQ5m), with ENG deeper by a median 2.31 / 1.89 / 1.53 / 1.41 ATR. Of FIX flips, 35 / 33 / 42 / 37% happen while ENG has not flipped; ENG catches up a median 5 / 4 / 8 / 6 bars later (p75 14-22) or never within the episode in 50 / 33 / 38 / 36% of those cases. Nulls are similar, so this is a mechanical property of the rule.
  - The inspection audit estimated about 8 HTF bars of median lag (struct-F1, "not yet verified"); [R1-T2] confirms the direction of the effect with a smaller median.
  - **[R10-C5]** W1st under the corrected machine (FIX protected low + leg-extreme BOS reference). Probes every 6 bars from bar 250; races to resolution (≤ 500 bars); same-bar double touches and unresolved races dropped. Results, weak-first observed vs geometry:
    - NQ1h 0.608 vs 0.642 (−3.4 pp, n 2,868);
    - ES1h 0.588 vs 0.631 (−4.3 pp, n 1,000);
    - BTC1h 0.600 vs 0.604 (−0.4 pp, n 12,292);
    - sign-flip nulls −2.7 / −3.7 / +0.9 pp.
  - **[R10-C6]** Is that shortfall a property of the corrected rule? R10 re-implemented both machines independently. The re-implementation reproduces R10-C4/C5 exactly and R1-T2's engine flip rates (14.6 / 18.7 / 12.5 per 1,000 bars). The same protocol was then run on more data:
    - Engine (v2 port), real data: +0.6 / −0.6 / +0.7 pp (NQ / ES / BTC 1h). This agrees with study B2.
    - 30 driftless Gaussian OHLC random walks of NQ_1h length (17,500 bars, 20 sub-steps per bar, no gaps):
      - corrected rule: mean −0.0 pp, sd 1.9 pp, 2.5-97.5% range [−3.7, +2.8];
      - engine rule: mean −0.6 pp, sd 1.4 pp.
    - Reading:
      - The corrected rule is not biased by construction.
      - The NQ −3.4 pp sits at the edge of the random-walk spread. ES (6,270 bars, so a wider spread) and BTC lie inside it.
      - The "n/3 overlap" standard errors printed by R10-C5 (1.6-2.7 pp) understate the real sampling spread.
      - Whether real CME data are slightly optimistic for the corrected rule is open: STR-X8.
    - Changing W_H at the break from H_t to max H over [bar(R^H), t] changes W1st by at most 0.3 pp.
- **APEX recommendation:** **INCLUDE-CORE** (STRUCT, DOL, SETUP, FCST). Implement the FIX rule. Keep W as the running extreme, and register it as a labelled DOL candidate before pivot confirmation (study: ICTS-7). Redundancy: W1st equals the dealing-range position and the race geometry the DOL engine already uses. Display one number, not three.
- **Sources:** study: ict_struct §1.8, B2, ICTS-4/5/7; `dev-notes/runs/overhaul-r1-findings.md` (struct-F1); [R1-T2]; [R10-C5], [R10-C6].

### Market structure shift (MSS, ICT)
- **Classification:** D. Grade: none.
- **Definition:** ICT, bearish case (study: ict_struct §1.5): a run above an old high (a wick suffices), then a close below the short-term low that formed before the run, ideally with displacement.
- **Market mechanism:** Claimed: stops above the old high are taken, then sellers take control. The data do not support a directional consequence.
- **Mathematical implementation:** Bearish case, using the study's B1 definition.
  1. STL = the most recent confirmed p = 1 swing low (`ta.pivotlow(low, 1, 1)`, K@ its pivot bar + 1).
  2. **Arm** at bar s when H_s > X for any unswept old high X (a confirmed swing high or a key level). Store lvl ← STL with pivot bar < s; the window is W = 8 bars.
  3. **Fire** at the first t ∈ [s, s + W] with C_t < lvl. **K@t.**
  4. Optional displacement gate on bar t or t−1. The event fires once; a new raid re-arms it.
- **Required data:** OHLC; the liquidity level set (03).
- **Pine v6 availability:** O(1) state (study: ICTS-6 code). Feasible.
- **Proxy limitations:** "Old high" depends on the pool registry. "Raid" is a trade-through on OHLC, so the number of filled stops is unknown.
- **Useful when:** as an ICT-familiar event and alert, with its measured per-chart follow-through displayed.
- **Fails when:** treated as a reversal signal.
- **Validation experiment:** STR-X9: per-chart MSS follow-through ledger vs geometry (ICTS-6), reported with n.
- **Existing evidence:**
  - All MSS 49.4% (n 4,032; random walk 50.3%); with the HTF bias 50.0% (n 2,031); against it 48.7% (n 1,979); with displacement 50.2% (n 1,685); leaving an FVG 47.7% (n 1,291) (study: ict_struct B1).
  - 2022-model target race: 55.7% vs 56.8% geometry (−1.2 ± 0.8 pp, n 3,784) (B1b).
  - Open backtests of the 2022 model: profit factor 0.87 (ES, 337 trades) and 0.74 (NQ, 322) [study-verified README, truongxxxx/ict-backtest]. A multi-timeframe SMC rule set: walk-forward −0.329R, 0 of 42 configurations survive BH-FDR [study-verified README].
  - Nordman, 15,817 MSS: edge ratio 0.97-1.13 [unverified, A only].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (an event/alert labelled with its measured follow-through and n; off by default; zero weight). Redundancy: it overlaps with a CHoCH and with sweep-reject events (03). Dedupe.
- **Sources:** study: ict_struct §1.5, §1.12, B1, B1b, S3, S4b, S4c, ICTS-6.

### Structural displacement
- **Classification:** D. Grade: none-weak.
- **Definition:** An unusually large, decisive move. Three variants:
  1. **Bar displacement:** one large-bodied bar closing near its extreme.
  2. **Leg displacement:** a fast multi-bar leg.
  3. **Structural displacement:** a displacement that also breaks structure, or closes beyond the 20-bar extreme.
- **Market mechanism:** The usual account is that aggressive market orders consume resting liquidity faster than it is replenished. OHLC bars cannot show aggressor flow; body size is only a proxy. The literature finds that **large intraday moves partly revert** in equities (Zawadowski, Andor & Kertész 2006; Heston, Korajczyk & Sadka 2010 [study-verified, abstracts]), not that they continue by default.
- **Mathematical implementation:**
  - **Bar:** DB_t ⇔ |C_t − O_t| ≥ k_d·A_{t−1} and |C−O|/(H−L) ≥ 0.6 and CL_t ≥ 0.75. Here CL_t = (C−L)/(H−L) for up bars and (H−C)/(H−L) for down bars.
    - Defaults: k_d = 1.2 (engine `dispMult`); the close-location gate is added from study PA-4.
    - Graded magnitude g_t = |C−O|/A_{t−1} is stored rather than only the boolean.
    - Two-bar variant (engine line 902): both body ratios ≥ 0.5 and the summed body ≥ 1.5·k_d·A_{t−1}.
    - **K@t.**
  - **Range-unit variant (scale-free):** the percentile rank of (H−L) over the previous 100 bars ≥ 90 and CL ≥ 0.75. Intraday it needs the deseasonalised range from `09_volatility.md`, because raw range percentiles mostly measure the clock.
  - **Leg speed (research):** V_t = κ·(C_t − X_o)/(A_t·√n), with X_o = the origin swing, n = bars since the origin, κ = 1.5 (per-bar σ ≈ A/κ; measured κ 1.39-1.54 on CME, Brownian √(8/π) = 1.60; study: skeptic §0.2). The origin is a selected extreme, so V is biased upward and must be compared with the null.
    - [R10 worked example, R10-C6 D1] Origin 4,980, close 5,021, A = 10, n = 9, κ = 1.5 gives V = 1.5·41/(10·3) = 2.05. That equals 41/((A/κ)·√9). Read naively it would be a two-sided N(0,1) tail of 0.04, but the origin-selection bias makes that tail too small. Show V as a percentile of the sign-flip null, not as a p-value. It is dimensionless: price units cancel through A.
  - **Structural:** DB_t and (C_t > R^H or C_t > max(H_{t−20..t−1})).
- **Required data:** OHLC.
- **Pine v6 availability:** Arithmetic and `ta.percentrank`. Feasible.
- **Proxy limitations:** Body size is not aggressor volume. A large bar in a thin hour and one in a busy hour mean different things (the volatility clock).
- **Useful when:** as a quality qualifier for FVG/OB formation (05); an event attribute; a candidate ledger feature.
- **Fails when:** news spikes, gaps and rolls; used as a continuation vote.
- **Validation experiment:** STR-X3 (= E7 Q3): excess follow-through vs the random-time baseline and vs a matched bar-size baseline for DB1.0/1.5/2.0, DR90/95, DCL and the engine rule.
- **Existing evidence:**
  - All displacement bars 51.3% (n 4,347; random walk 50.6%). Leaving an FVG 50.6% (n 1,918). FVG + with the HTF swing 54.0% (n 965) vs against 47.1% (n 946), with > against in 7 of 8 markets, selected after looking (study: ict_struct B6).
  - Displacement in its direction, ±1 ATR race: 0.500 (5m), 0.484 (15m), 0.548 ± 0.015 (1H; null 0.509), 0.516 (BTC; null 0.516), 0.506 (D) (study: quant_regime §2.8).
  - Brooks-style breakout bars with body ≥ 2 ATR: +2.5 to +3.4 pp over geometry, with inconsistent per-series signs (study: price_action T3).
  - A 5m price-only selling climax retraces 50% before the low is retaken +6.6 ± 2.5 pp more than the null (concentrated in thin hours; gone on 1H; continuation on BTC 1H) (study: wyckoff_sd §0.5).
  - Fast vs slow reversals do not predict leg length; the sign flips between timeframes (study: price_action B1).
  - MNQ: 14 OHLCV intraday momentum families, none passes out-of-sample gates (Mesfin 2026, arXiv 2605.04004 [study-verified, abstract]).
  - **[E7 §B3, §C2]** (pre-registered; not yet red-teamed; pooled 1h OOS, ATR units, no costs). Of 7 displacement rules only DB2.0 passes: body ≥ 2·ATR[1] and body/range ≥ 0.6 gives +0.47 ATR at 20 bars [+0.19, +0.78], n 1,043 OOS. This is **BTC's effect**: BTC +0.62 in every year; without BTC +0.15 [−0.23, +0.55]; against a finer size-matched baseline +0.21 [−0.27, +0.68]. The engine rule (k = 1.2) gives +0.13 [−0.01, +0.28] and fails. E7 §E keeps it at weight 0 for CME and offers it only as a provisional crypto term.
- **APEX recommendation:** **INCLUDE-CORE** as a graded descriptor and qualifier (STRUCT event attribute; FVG/OB quality in 05). **EXCLUDE** as a fixed directional vote (remove `wM` from `D`). The displacement × HTF hint is RESEARCH-ONLY (STR-X11). Redundancy: displacement overlaps with the FVG creation bar, with the momentum-change factor M (`10_momentum.md`) and with the volatility shock flag (09). Never count all three.
- **Sources:** study: ict_struct §1.6, B6; study: quant_regime §2.8; study: price_action T3, PA-4; study: wyckoff_sd §0.5; Zawadowski et al. (2006), Heston et al. (2010) [study-verified, abstracts]; Mesfin (2026) [study-verified, abstract].

### Failed breakouts and failed breakdowns (with acceptance)
- **Classification:** D. Grade: moderate-null (the failure does not predict the opposite side beyond geometry).
- **Definition:**
  - A **failed breakout** is a close-confirmed break of a reference level R (swing high, range top, key level) that closes back inside within N_f bars. A failed breakdown mirrors it.
  - **Acceptance** is a break that holds N_a consecutive closes beyond R.
  - Both differ from a **wick probe** (same-bar H > R ≥ C), which the liquidity module classifies as a sweep.
- **Market mechanism:** The practitioner account is that breakout buyers above R are trapped if price returns inside. OHLC data cannot show whether such traders exist. Brooks: "a failed breakout tends to test the other side of the range" (quoted via study: price_action, not re-opened). The tests below find that this is close to geometry.
- **Mathematical implementation:** For a break event at t₀ (C_{t₀} > R + β·A):
  - **FAILED** at the first t ∈ (t₀, t₀ + N_f] with C_t < R − β_f·A_t. **K@t.** Defaults N_f = 5 (Brooks/PA proxy), β_f = 0.
  - **ACCEPTED** if C_s > R for all s ∈ (t₀, t₀ + N_a]. **K@** t₀ + N_a. Default N_a = 3.
  - Otherwise **PENDING**, until one of the two or until t₀ + N_f.
  - [R10] Precedence: with N_a = 3 < N_f = 5, a break can be ACCEPTED at t₀ + 3 and then close back inside at t₀ + 4. The first label to become knowable is final for that break record. ACCEPTED is terminal, and a later close back inside is logged as a new event in the level lifecycle (03), not as FAILED. A close exactly at R counts as neither.
  - On a range box, FAILED within 3 bars with penetration ≤ 1.5·A^f is the Wyckoff spring/upthrust variant (study: wyckoff_sd §1.1).
  - Store the failure depth (H_max − R)/A and the bars to failure.
- **Required data:** OHLC.
- **Pine v6 availability:** A small array of pending break records (cap ~16), confirmed bars. Feasible.
- **Proxy limitations:** A close inside does not prove trapped traders exist. Gap-driven closes inside are a different event.
- **Useful when:** the level lifecycle (Swept / Reclaimed / Accepted beyond, spec §4.5); setup context; honest labelling of "failed break" vs "breakout holding".
- **Fails when:** used as a reversal signal.
- **Validation experiment:** STR-X10: failed break → opposite edge or the next opposite pool before the failed extreme, vs geometry, on held-out data by asset class. The E7 secondary outcomes false5 / ext5 / flip10 are part of STR-X2.
- **Existing evidence:**
  - Close-based 20-bar breakouts come back inside within 5 bars 53-62% of the time (null 48-53%) (study: price_action T4).
  - After a failure (2-8 ATR, 20-bar range), the opposite edge is reached before the failed extreme at close to the geometry rate (study: price_action B3, graded moderate-null by the study):
    - 1H +1.8 ± 0.8 pp (n 3,198; null +0.2). [R10] This is about 2 SE above geometry and comes from the narrow 2-4 ATR ranges (+3.2 pp, n 1,738; 4-8 ATR +0.0). It is small, one timeframe and not replicated, but it is not exactly zero.
    - 5m −1.7 ± 0.8 pp (n 3,065), equal to its null (−1.3).
    - Daily +0.7 ± 1.9 pp (n 480).
  - **[E7 §B2, §E S8]** (pre-registered; not yet red-teamed). The base rate of failure is 49-58% of close-rule breaks; failure is the modal outcome. Close breaks re-close through the level within 5 bars 4.5-7.7 pp more often than they extend by an equal size, outside the null, mostly from BTC. E7 gives it weight 0 and keeps it as a BTC asset note only.
  - Raids that close back inside lean toward **continuation**: 52.6% (n 1,402); +1.5 ± 0.7 pp (n 5,899) (study: ict_struct §0.3, ict_liq B7).
  - Pre-declared EURUSD H1 test: failed-breakout fade −0.085R, PF 0.87 (835 trades) after costs (study: bias_dol §1.10, GitHub study, moderate-weak).
  - Wyckoff spring excess over geometry +0.007 ± 0.032 (n 209) (study: wyckoff_sd §0.1).
- **APEX recommendation:** **INCLUDE-CORE** as lifecycle states and events (feeds DOL lifecycle, SETUP, ALERT), with zero direction weight. Redundancy: a failed break of a swing level is the same object as a sweep-reclaim of that pool (03). Use one lifecycle record per level.
- **Sources:** study: price_action §1.5, T4, B3; study: ict_liq B7; study: bias_dol §1.10; study: wyckoff_sd §0.1, §1.1.

### Trend continuation (structural trend state)
- **Classification:** D at chart horizons; A for time-series momentum at 1-12 months. Grade: none intraday; strong monthly.
- **Definition:** The external state b = +1 with at least one BOS since the last flip ("confirmed trend"), and an HH + HL sequence. Bearish mirrors.
- **Market mechanism:** At monthly horizons, slow diffusion of information and hedging pressure produce time-series momentum (Moskowitz, Ooi & Pedersen 2012). At intraday horizons direction is close to a random walk (study: quant_regime §0.11, Le 2026: the direction sector never beats its null in 61 instruments).
- **Mathematical implementation:**
  - TREND_UP_t ⇔ b_t = +1 and n_BOS ≥ 1 since the last CHoCH. **K@** the bar of the confirming BOS.
  - Structure age = bars since the CHoCH; leg count = n_BOS.
  - Extension e_t = (W_H − R_last)/δ_b, the overshoot beyond the last broken reference in leg units. [R10] δ_b = k·A at the BOS bar, frozen for the leg, so that the unit does not drift with later ATR. This is the convention R10-C3b measured.
- **Required data:** OHLC; HTF.
- **Pine v6 availability:** From the state machine. Feasible.
- **Proxy limitations:** A label of the past window, not a forecast.
- **Useful when:** as context (REG label, UI); swing/position modes on daily and weekly charts (a candidate feature, to validate).
- **Fails when:** used as an intraday direction vote.
- **Validation experiment:** STR-X6, including a daily-horizon arm (D and W charts, H = 5-20 days).
- **Existing evidence:**
  - HTF swing bias 48.3-52.4% on 8 markets at 30 1H bars (random walks 47.8-51.8%) (study: ict_struct §1.15).
  - Always-In direction +0.2 ± 0.5 pp (n 10,169) (study: price_action T4).
  - Leg-side pool first at geometry: 1H −0.3 ± 0.4 pp; at a fresh 1H extreme −2.8 ± 0.9 pp (k 2) and −4.3 ± 1.1 pp (k 3) (study: price_action B2).
  - **[E7 §B6]** (pre-registered; not yet red-teamed). As every-bar direction calls, the F3, F5, ZA3 and HTF states have 20-bar hit rates 2.1-3.7 pp **below** the drift baseline (outside the null) and no mean edge.
  - TSMOM: strong at 1-12 months; short-term trend Sharpe fell from about 0.8 to 0.1-0.4 after about 2009 on daily signals of 5-50 days, near zero on small-tick contracts (Kurth, Eisler, Rej & Bouchaud 2026 [study-verified]).
- **APEX recommendation:** **INCLUDE-CORE** as a STRUCT/REG context state with zero intraday weight; a candidate BIAS feature on D/W charts behind the gate. Redundancy: it is highly correlated with the trend-level factor T of `10_momentum.md` at matched horizons. Use one.
- **Sources:** study: ict_struct §1.15, S6, S7, S7b, S7c; study: price_action T4, B2; study: quant_regime §0.11; Moskowitz, Ooi & Pedersen (2012) *JFE* 104(2) [study, classic].

### Trend exhaustion
- **Classification:** C. Grade: none-weak.
- **Definition:** A claim that a trend is near its end (shrinking swings, divergence, climax, failed BOS).
- **Market mechanism:** Claimed: fewer new participants, profit-taking, climactic liquidation. Measured leg lengths follow a memoryless law, which is incompatible with a general rising reversal hazard.
- **Mathematical implementation:** Research features only; each is K@ its confirmation bar.
  - **Extension percentile** x_t = F̂(e_t), the share of past structural legs on this chart whose final extension ended below e_t. F̂ is the empirical CDF kept by CAL. It is a description, not a hazard.
    - [R10-C3] The draft used the closed form 1 − exp(−e_t). That form fits the ZigZag **overshoot measured from the directional-change confirmation price**. R10-C3a, k = 2 on real 1h data: mean 1.04-1.14 δ, P(≥ 1δ) 0.35-0.40, vs Exp(1) 1.00 / 0.368.
    - It does **not** fit e as defined here, which is measured from the broken reference with δ = 2·ATR at the BOS. R10-C3b, final extension of BOS legs on real 1h data:
      - median 0.94 / 0.77 / 0.96 (NQ / ES / BTC), against 0.69 for Exp(1);
      - P(e ≥ 1) 0.47 / 0.40 / 0.48, against 0.37;
      - n 382 / 141 / 1,136; sign-flip nulls are similar.
    - The closed form therefore overstates the share at e = 1 (0.632 vs measured 0.53-0.60). It also puts the median leg at the 54th-62nd "percentile".
  - **Swing contraction** s_k = |impulse_k|/|impulse_{k−1}| for consecutive same-direction external legs; flag if s_k < 1 twice. Defined only when |impulse_{k−1}| ≥ 0.5·A^f, else na. On ZigZag legs this holds by construction, since every leg is ≥ δ. A ratio of two leg sizes is scale-free, but its noise is large. With i.i.d. leg sizes (the memoryless overshoot law), "s_k < 1 twice", i.e. three strictly decreasing legs, happens by chance with probability 1/6 ≈ 17% at every leg.
  - **Climax bar:** a new 20-bar extreme, range ≥ 2·A_{t−1}, close in the opposite half (study: wyckoff_sd).
  - **Failed BOS** (failed-breakout entry).
  - **Momentum divergence** (owned by `10_momentum.md`; there: no edge).
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** All are visible clearly only after the fact. Filimonov & Sornette (2011) show that the volume and volatility "signatures" at trend switching points reproduce in a Gaussian random walk once extremes are selected afterwards [study-verified, full text].
- **Useful when:** a 5m thin-hours climax partial-retrace (research); display of "extended" (with `10_momentum.md` stretch S).
- **Fails when:** treated as a reversal trigger.
- **Validation experiment:** STR-X11 (ledger features, zero prior); climax replication on fresh data per asset and timeframe.
- **Existing evidence:**
  - The overshoot law is exponential and memoryless; the previous leg's size has no information (study: price_action T1).
  - [R10-C3] The extension measured from the broken reference is not Exp(1)-distributed (see the implementation above). The real and null distributions are similar, so it is geometry either way.
  - Climax: 5m +6.6 ± 2.5 pp (overnight +9.2 ± 3.1, n 231); 1H none; BTC 1H continuation (study: wyckoff_sd §0.5).
  - Divergence: no edge (`10_momentum.md`).
  - Schmidhuber: strong trends revert at critical significance, with small coefficients (study: ict_struct S6).
- **APEX recommendation:** **RESEARCH-ONLY** (ledger features). Display "extended" only via `10_momentum.md`. Redundancy: it overlaps with momentum stretch, divergence and the volatility shock flag.
- **Sources:** study: price_action T1, L19; study: wyckoff_sd §0.5; study: ict_struct S6; Filimonov & Sornette (2011), arXiv 1112.3868 [study-verified].

### Consolidation and range formation (range box)
- **Classification:** D; A for the distributional finding (Lo, Mamaysky & Wang 2000). Grade: moderate (descriptive), none (direction).
- **Definition:** A bounded region where alternating swings fail to make progress: a trading range whose box is frozen once qualified.
- **Market mechanism:** Two-sided trade around perceived value (AMT balance). Edges accumulate stops and breakout orders, so they are liquidity levels. Ranges do not make both sides more likely to be raided at matched distance (study: quant_regime §0.7).
- **Mathematical implementation:**
  - **RB-S (swing-bounded):** at each external swing confirmation, take the last 4 alternating swings (2 highs, 2 lows).
    - Qualify if |H_a − H_b| ≤ ε_r·A^f and |L_a − L_b| ≤ ε_r·A^f (ε_r = 0.5; to validate), and the width W = max H − min L ∈ [1.5, 8]·A^f (above 8 ATR is a trend; study: wyckoff_sd §1.1).
    - Box = [min(L_a, L_b), max(H_a, H_b)]. **K@** the confirmation bar of the 4th swing.
    - This is a causal adaptation of the Lo-Mamaysky-Wang rectangle: 5 alternating extrema, tops and bottoms within 0.75% of their means (definition via study: wyckoff_sd §1.1). LMW smooth prices inside a rolling window and add a lag d so that conditional returns are measured "completely out-of-sample and without any look-ahead bias" [verified: paper excerpt].
  - **RB-C (compression-seeded; E7 Q4):** on a compression trigger (BB-width percentile ≤ 20 vs the previous 500, or NR7, or the compressed V-state of `09_volatility.md`), box = [min L, max H] of t₀−9..t₀. It extends to include non-breaking bars while the detector holds (hysteresis), then freezes. **K@t₀.**
    - [R10, from E7 §E S15] After the results, E7 recommends the **NR7 seed** (10-bar box, extended while within 7 bars of the latest NR7, then frozen, 100-bar life). It does **not** recommend the BB-width seed: those boxes break within a median 4 bars, and E4 rejects BBW as a regime. Treat the BBW trigger as an E7 comparison arm, not a default.
  - **Break:** C_t > top + β·A_t; then FAILED / ACCEPTED as in the failed-breakout entry.
  - **Expiry:** after 100-400 bars without a break, or when price runs 5·A^f beyond an edge.
  - **Never use a rolling Donchian box:** it swallows springs.
- **Required data:** OHLC.
- **Pine v6 availability:** One active box per timeframe and a small history; `box.new` only if displayed. Feasible.
- **Proxy limitations:** Box parameters are arbitrary. Swing-bounded detection lags by the pivot lag.
- **Useful when:** "range high / range low" liquidity (spec §4.1-4.2); RANGE state; failed-break context.
- **Fails when:** in trending volatile markets (no boxes); in narrow boxes on coarse-tick charts.
- **Validation experiment:** STR-X4 (= E7 Q4): P(break with the prior 20-bar trend) − 0.5; excess follow-through after the break; false5 − ext5; post-break realised range vs random bars.
- **Existing evidence:**
  - Ranges (low ER, high CHOP) do not raise distance-matched P(both sides raided); compression does (15m/1H) (study: quant_regime §0.7).
  - Wyckoff box events at geometry; range edges reached at random-level rates (study: wyckoff_sd §0.1-0.2).
  - Bulkowski rectangle statistics: no random baseline; percentage moves without a volatility control (study: wyckoff_sd §0.10).
  - Lo-Mamaysky-Wang: an algorithmic pattern method applied to US stocks 1962-1996 [verified by R1: NBER abstract; R10 could not re-open it because the host is not reachable from this session]. The finding that rectangle-conditioned return distributions differ in shape is graded strong by study: wyckoff_sd §0.9 (not re-read in the paper this session).
  - **[E7 §B4, §E S15]** (pre-registered; not yet red-teamed; pooled 1h OOS).
    - NR7 boxes: 0.92 per day, median 11 bars to the break.
    - 63.1% of NR7 range breaks go with the prior 20-bar trend. The sign-flip null gives 66-70%, so that is 4.7 pp **below** geometry. It "passes" the two-sided rule but is not trend continuation.
    - Follow-through after the break is n.s. Breaks fail more often than they extend (+5.6 pp).
    - Post-break range expansion is the ATR14-unit artefact: decile-matched +0.20 ATR vs the null's +0.16.
- **APEX recommendation:** **INCLUDE-CORE** as a level generator (range high/low pools, merged by 03's clustering) and as the RANGE state. Box display: INCLUDE-OPTIONAL (off). Zero direction weight. Redundancy: range edges usually coincide with swing pools (merge them) and with REG's low-efficiency state.
- **Sources:** study: quant_regime §0.7, §2.8; study: wyckoff_sd §0.1-0.2, §0.10, §1.1; Lo, Mamaysky & Wang (2000), *J. Finance* 55(4), NBER w7613 [verified]; E7 §A6.

### Compression and expansion (structural view)
- **Classification:** A (volatility clustering and mean reversion). Grade: strong for volatility clustering; weak for "expansion after compression" once units are matched (E7 §B4); none for direction.
- **Definition:**
  - **Structural compression:** shrinking alternating swing amplitudes (a triangle or wedge) or a compression-seeded box.
  - **Expansion:** a break out of compression with a range expansion.
  - The volatility state itself is defined in `09_volatility.md` (VOL/REG V-axis).
- **Market mechanism:** Volatility clusters and mean-reverts (HAR, Corsi 2009, per 09). [R10] The draft said that after compression the next H bars move more ATR(14) units than average, in both directions. That is mostly a unit effect: ATR(14) is depressed after compression, so any later move looks large in ATR(14) units. E7 §B4 measured post-break expansion of +0.63 ATR raw (BW boxes) but only +0.20 after ATR-decile matching, equal to the null's +0.16 (E4 found the same). After NR7 the next range exceeds its 20-bar median only 26-45% of the time (below). Direction is not forecast either way.
- **Mathematical implementation:**
  - Swing-amplitude contraction: with a_k = |S_k − S_{k−1}| on the external ZigZag, flag CONTRACTING if a_k < a_{k−1} < a_{k−2}. **K@** the confirmation of S_k. [R10] With i.i.d. swing sizes this flag fires by chance at 1/6 of swings, so it needs its null rate displayed next to it.
  - Expansion event: a box break (C beyond the edge) with (H−L)_t ≥ 1.5·A_{t−1}, or the 09 V-state switching to expanded (with 09's hysteresis).
  - The direction of a compression break is **not** forecast.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** Intraday "compression" is mostly the clock (NR7 bars cluster in quiet hours; `09_volatility.md`, NR7 entry).
- **Useful when:** widening the forecast cone and the touch probabilities for both sides after a break, in 09's deseasonalised units (09); labelling "compression break: direction not forecast". [R10] The draft label also said "range expansion likely". That claim is not supported once ATR units are matched (E7 §B4), so it was removed.
- **Fails when:** used for direction.
- **Validation experiment:** STR-X4; 09's VOL-X4.
- **Existing evidence:**
  - NR7 break continuation (±1 ATR race in the break direction): 0.482 ± 0.006 (5m; null 0.495), 0.502 (15m; null 0.479), 0.485 ± 0.011 (1H; null 0.509), 0.486 ± 0.008 (BTC; null 0.496), 0.515 ± 0.018 (D; null 0.517); n 6,953 / 2,135 / 2,328 / 4,400 / 681 (study: quant_regime §2.8).
  - After NR7 the next range exceeds its 20-bar median only 26-45% of the time (base 48-50%) (study: bias_dol §2.11).
  - Bulkowski NR7: a 46-47% failure rate in both directions (study: quant_regime R16).
- **APEX recommendation:** Volatility state: owned by 09 (INCLUDE-CORE there). Structural swing contraction: **RESEARCH-ONLY**. Squeeze/NR7 direction: **EXCLUDE**. Redundancy: compression = 09 V-state. Never add a separate structure compression vote.
- **Sources:** study: quant_regime §1.5, §2.8, R16; study: bias_dol §2.11; `09_volatility.md` (V-state, NR7, BBW, squeeze entries).

### Structural transitions (finite-state machine)
- **Classification:** D. Grade: none (direction).
- **Definition:** A finite-state description of where the market is in the structure cycle: UNDEFINED, TREND_UP, TREND_DOWN, TRANSITION (with direction), RANGE.
- **Market mechanism:** Descriptive only. It organises events so the UI and REG speak one language.
- **Mathematical implementation:**
  - **States and transitions** (each K@ its triggering event's bar):
    - UNDEFINED → TRANSITION(d) on the first external break in direction d (from b = 0).
    - TREND(d) → TRANSITION(−d) on a protected CHoCH.
    - TRANSITION(d) → TREND(d) on the first BOS in direction d.
    - TRANSITION(d) → TRANSITION(−d) on a CHoCH back.
    - Any state → RANGE when RB-S or RB-C qualifies and C is inside the box.
    - RANGE → TRANSITION(d) on a box break that is ACCEPTED; a FAILED break stays in RANGE.
    - RANGE expires → the state of the external machine.
  - **Hysteresis:** non-structural reclassifications need a minimum dwell D_min = 3 bars. Structural events (BOS/CHoCH) always apply.
  - **Output:** the state, bars in state, the last event, and the event bar.
- **Required data:** OHLC.
- **Pine v6 availability:** An int state variable; confirmed bars. Feasible.
- **Proxy limitations:** A label; no forecasting content.
- **Useful when:** the REG context line; the UI "structure" row; stratifying the CAL ledger (grading by structure state is legitimate, using it as a vote is not).
- **Fails when:** it is allowed to drive signals directly.
- **Validation experiment:** STR-X6 (state as direction), plus a ledger stratification report.
- **Existing evidence:** All component events test at geometry (above). Trend labels are noisy: ER20 ≥ 0.40 on 15.7% of random-walk bars (`apex/research/WORKSPACE_INSPECTION.md`, row 9, citing study: quant_regime).
- **APEX recommendation:** **INCLUDE-CORE** (STRUCT → REG context, CAL strata, UI optional), zero direction weight. Redundancy: it complements, and must not duplicate, 09's efficiency × volatility regime. REG displays both axes without double counting.
- **Sources:** study: quant_regime; study: wyckoff_sd §1.1; this document.

### Dealing range
- **Classification:** D (ICT); A for its race interpretation. Grade: strong as race geometry for the v2 rule, moderate for the corrected rule (see protected extremes); none as direction.
- **Definition:** The range of the current external leg:
  - bullish [P_L, W_H];
  - bearish [W_L, P_H];
  - neutral fallback: [last confirmed swing low, last confirmed swing high].
  - HTF dealing range = the same on the HTF external state.
- **Market mechanism:** It is the leg between the invalidation and the objective. Location within it is the first-passage geometry of the two liquidity pools.
- **Mathematical implementation:**
  - DR_lo, DR_hi as above, **K@t** (P_L is fixed at the last break; W_H updates each bar).
  - Valid only if DR_hi − DR_lo ≥ 0.5·A^f.
  - On the bar of a CHoCH the range switches to the new state's range.
  - Code (study: ICTS-4, inside `f_structure`): `drH = bias == 1 ? legH : bias == -1 ? protH : rngH`; `drL = bias == 1 ? protL : bias == -1 ? legL : rngL`; return `drH[1], drL[1]`. With the FIX and extreme-reference fixes applied, `legH` is the true weak extreme.
- **Required data:** OHLC; HTF.
- **Pine v6 availability:** No new requests; the tuple shape is unchanged. Feasible.
- **Proxy limitations:** "Meaningful leg" (ICT) is subjective. This definition chooses the external state.
- **Useful when:** premium/discount; W1st readout; `htfEQ` anchor; invalidation fallback.
- **Fails when:** the range is degenerate right after a break (narrow), or very wide after a news spike.
- **Validation experiment:** STR-X5 (= E7 Q5): slope of the 20-bar forward return on (pos − 0.5) for PD_F3, PD_F5, PD_ICT, PD_ZA3, PD_N20.
- **Existing evidence:**
  - The ICT rule "bull bias + discount → up" scored 49.5% (n 3,001) exec and 49.1% (n 2,878) HTF; the engine's old range 49.3% / 50.4%; random walks 49.0% / 50.2% (study: ict_struct B3).
  - Pivot range on CME 1H: discount +2.1 to +2.4 pp, premium −2.9 pp (small reversion; z 1.9 and −1.6, so not individually significant); IPDA20 on CME 1H: premium +15.2 pp (z 3.3), momentum in a bull market (study: ict_pd §2.6).
  - **[E7 §B5, §C3]** (pre-registered; not yet red-teamed). The slope of the 20-bar return on (pos − 0.5) fails 0/5 OOS.
    - IS slopes are positive (momentum, +0.26 to +0.93 ATR per unit of position). OOS they are −0.35 to +0.35, and every CI includes 0.
    - CME OOS reverts (−0.85 to −1.4 per dataset). BTC OOS is about 0, and its yearly slope fell from +0.7 (2016-17) to about 0.
    - The sign depends on the regime, so location gets no directional weight.
    - Price is inside the ICT range on 99% of bars, vs 69% for the last-pivot range (E7 §E S13).
- **APEX recommendation:** **INCLUDE-CORE** (replace `rngH/rngL`). Redundancy: identical to the protected/weak race.
- **Sources:** study: ict_struct §1.9, B3, ICTS-4; study: ict_pd §2.6.

### Premium, discount and equilibrium
- **Classification:** D (ICT). Grade: none as a directional rule; strong as a geometric location.
- **Definition:** Position inside the dealing range: premium above 50%, discount below, equilibrium near 50%.
- **Market mechanism:** ICT claims "buy in discount". The measurable content is geometry: in bullish structure, discount means the protected low is nearer than the weak high (study: ict_struct §1.9).
- **Mathematical implementation:**
  - pos_t = (C_t − DR_lo)/(DR_hi − DR_lo), defined only when DR_hi − DR_lo ≥ 0.5·A^f (else na). With the close rule at β = 0 it lies in [0, 1] in a defined state: C ≤ W_H always, and C ≥ P_L until a CHoCH. [R10] With a buffered CHoCH (β > 0), or after a skipped ambiguous bar, C can close below P_L without a flip, and pos is then negative. Example: P_L 4,980, W_H 5,040, A 10, β 0.1, C 4,979.5 gives pos −0.008 [R10-C6 D1]. Clamp to [0, 1] and label "at invalidation".
  - Zones: discount pos < 0.475; equilibrium 0.475 ≤ pos ≤ 0.525 (the LuxAlgo equilibrium band; study: smc_impl §1.3); premium pos > 0.525. Deep zones (< 0.05 or > 0.95) are optional labels. [R10] LuxAlgo itself draws its "premium" and "discount" zones only as the outer 5% bands (smc_impl §1.3), i.e. this document's deep zones. The wide premium/discount halves used here are the ICT reading.
  - W1st = pos (bull) or 1 − pos (bear).
  - **K@t** on confirmed bars. A live value on the open bar is labelled provisional.
- **Required data:** OHLC.
- **Pine v6 availability:** Arithmetic. Feasible.
- **Proxy limitations:** It depends entirely on the dealing-range definition.
- **Useful when:** SETUP location (e.g. "long setups in deep premium have poor R:R to W_H"); UI.
- **Fails when:** used as a direction vote.
- **Validation experiment:** STR-X5.
- **Existing evidence:** As for the dealing range, including E7 Q5 (0/5 OOS; the sign changes with the period). The learned weight on HTF position ranged from −0.32 to +0.20 across datasets (study: bias_dol §1.9).
- **APEX recommendation:** **INCLUDE-CORE** as a location descriptor and the W1st readout (SETUP, UI optional). Zero direction weight. OTE / Fibonacci bands: **EXCLUDE** as targets (owned by 05). Redundancy: identical to race geometry and to distance-to-target in DOL.
- **Sources:** study: ict_struct §1.9, §1.10; study: smc_impl §1.3; study: bias_dol §1.9.

### Methodology: trend following as structure
- **Classification:** A at 1-12 months; C intraday. Grade: strong (monthly), none (intraday).
- **Definition:** Hold the direction of the structural trend (external state, HH/HL, or an N-bar trading-range break) and exit on a CHoCH or a protected break.
- **Market mechanism:** Time-series momentum at monthly horizons, from slow information diffusion and hedging demand. The other side: mean-reverting and hedging flows.
- **Mathematical implementation:**
  - Structural trend position s_t = b_t^{ext} on the HTF (K@ the HTF event), or TRB: s_t = +1 when C_t > max(H_{t−N..t−1}).
  - Risk: stop at P_L; size by u_H.
  - Evaluation baseline: TSMOM sign(r_{t−L,t}) with volatility scaling.
- **Required data:** OHLC; HTF.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** Indicator-only (no positions); costs and slippage need RISK.
- **Useful when:** daily and weekly charts; large-tick contracts.
- **Fails when:** intraday on small-tick index futures (decayed since about 2009); in ranges.
- **Validation experiment:** STR-X6 (daily arm), after costs, against TSMOM and buy-and-hold baselines.
- **Existing evidence:**
  - Moskowitz et al. (58 futures); Lempérière et al. (t ≈ 5 since 1960; "shorter trends have significantly withered") [study-verified, abstract]; Kurth et al. 2026 (short-term decay since about 2009) [study-verified].
  - TRB: in-sample significance did not survive (Brock et al.; Sullivan et al.).
  - Intraday: Marshall et al.; Mesfin (none).
- **APEX recommendation:** **INCLUDE-CORE** only as context (REG/UI). The daily/weekly directional use is **RESEARCH-ONLY** behind the gate (BIAS candidate). Redundancy: the T factor (10).
- **Sources:** study: ict_struct §1.15, S7-S7c, S11; study: quant_regime R1-R3.

### Methodology: mean reversion as structure
- **Classification:** A (asset- and timescale-specific). Grade: weak-moderate.
- **Definition:** Fade moves away from equilibrium or the range middle; fade failed breaks; buy discount in a range.
- **Market mechanism:** Liquidity provision: temporary order imbalances are absorbed by liquidity providers, who are paid by reversal (Heston et al. 2010: reversal "driven by temporary liquidity imbalances lasting less than an hour"). Strongest when liquidity is scarce (thin hours).
- **Mathematical implementation:** Candidate features, all K@t:
  - pos_t − 0.5 in the range state;
  - the leg-extreme flag (u < 0.15δ);
  - the climax flag;
  - the 10_momentum stretch S⊥.
  - Outcome: the H-bar return in u_H units vs the sign-flip null.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** The size of the reversal is often below costs.
- **Useful when:** crypto at 15 minutes, US equities intraday, thin overnight futures hours (research).
- **Fails when:** in trending regimes; after costs.
- **Validation experiment:** STR-X11 (zero-prior ledger features); STR-X5.
- **Existing evidence:**
  - Crypto 15m: directional reversal significant in 90% of 183 Binance pairs vs 2.7% of 187 US stocks and ETFs; gross edge about 1.3 bp, below costs (arXiv 2608.21888, via study: bias_dol §1.10; moderate).
  - At a fresh 1H leg extreme, the leg-side pool is taken first 2.8-4.3 pp below geometry (study: price_action B2).
  - Real legs are 7-13% shorter than a shuffled null at 2 ATR (study: price_action T1).
  - Climax 5m: +6.6 pp (study: wyckoff_sd).
  - CME 1H pivot range: a small reversion (study: ict_pd §2.6).
- **APEX recommendation:** **RESEARCH-ONLY** (gated per-chart features). Redundancy: the stretch factor S⊥ (10) and premium/discount.
- **Sources:** study: bias_dol §1.10; study: price_action T1, B2; study: wyckoff_sd §0.5; study: ict_pd §2.6; Heston, Korajczyk & Sadka (2010) [study-verified, abstract].

### Methodology: breakout trading
- **Classification:** C. Grade: moderate-null.
- **Definition:** Enter when price closes beyond a range, swing, opening range or N-bar extreme.
- **Market mechanism:** Stop cascades and breakout orders beyond the level, plus volatility expansion. The documented cascade effect is small and short-lived (Osler 2005).
- **Mathematical implementation:** Break event (BOS/box break) with FAILED/ACCEPTED tracking; expected movement from 09's forward variance; direction not forecast.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** Execution slippage at breakouts is worse than average.
- **Useful when:** expecting range expansion (volatility), not direction.
- **Fails when:** as a directional strategy after costs.
- **Validation experiment:** STR-X2, STR-X4, STR-X10.
- **Existing evidence:**
  - London opening-range breakout follow-through 50.3% of 92,947 breaks (fxbacktest via study: session_stats O1; a vendor figure, not re-fetched [unverified]).
  - MNQ ORB is year-unstable, T ≤ 1.50 (Mesfin 2026).
  - EURUSD H1 20-bar breakout −0.094R, PF 0.86 (730 trades) after costs (study: bias_dol §1.10).
  - NR7 breaks: no continuation (above).
  - Close-based breakouts return inside within 5 bars 53-62% of the time.
- **APEX recommendation:** **EXCLUDE** as a directional vote. The break event is kept (INCLUDE-CORE via BOS/box break). Redundancy: BOS, box break, Donchian.
- **Sources:** study: session_stats §2.10; study: bias_dol §1.10; study: quant_regime §2.8; study: price_action T4.

### Methodology: swing trading on structure
- **Classification:** D. Grade: none (geometry); the open mechanised backtests are negative.
- **Definition:** After a BOS, enter on a pullback (HL, discount, OTE, FVG) with the stop beyond P_L and the target at W_H or the next external pool.
- **Market mechanism:** The trader buys near invalidation and aims at the objective. The odds are first-passage geometry.
- **Mathematical implementation:**
  - With entry E, stop S = P_L − b·A and target T: R:R = (T − E)/(E − S). The driftless model value for "T before S" is G(T − E, E − S) = (E − S)/(T − S). It is a model value, not a calibrated probability.
  - Expected R under a martingale = 0 minus costs: G·R:R − (1 − G) = (T − E)/(T − S) − (T − E)/(T − S) = 0 exactly. Any edge must come from measured skill (CAL).
  - [R10 worked example, R10-C6 D1] E 5,000, S 4,978, T 5,040 gives R:R 1.818 and G 0.355, so E[R] = 0.000; with 0.1 R of costs, −0.100 R. A larger R:R only buys a smaller hit rate.
  - All quantities are K@ the setup bar.
- **Required data:** OHLC; costs (RISK).
- **Pine v6 availability:** Feasible (`f_raceH`).
- **Proxy limitations:** Fill assumptions.
- **Useful when:** SETUP geometry and honest odds display.
- **Fails when:** sold as an edge.
- **Validation experiment:** STR-X9 and the SKEP-4 R-expectancy test (study: skeptic) after costs.
- **Existing evidence:**
  - 2022 model PF 0.74-0.87 (study: ict_struct S4b).
  - SMC MTF walk-forward −0.329R (S4c).
  - Retracement depth: continuation odds fall monotonically with depth, no Fibonacci bump (Tradeify, 263 legs; [unverified, A only]).
  - Race geometry calibrated (B2, B1b).
- **APEX recommendation:** Geometry: **INCLUDE-CORE** in SETUP (protected stop, weak target, race odds). Edge claims: **EXCLUDE**. Redundancy: DOL target ranking and RISK.
- **Sources:** study: ict_struct §1.10, §1.12, S4b, S4c, B1b, B2; study: skeptic SKEP-4.

### Methodology: scalping on micro-structure
- **Classification:** D. Grade: none; costs dominate.
- **Definition:** Structure from p = 1-2 pivots on 1-5 minute charts.
- **Market mechanism:** Up to about 15 minutes, weak trends revert. From about 30 minutes to a few hours, the linear trend term turns positive. From hours to days, small trends persist and strong ones revert. All coefficients are small (Schmidhuber 2021; Safari & Schmidhuber 2025 [study-verified, full text: ict_struct S6]). [R10] The draft said strong trends "persist" below 15-30 minutes. The study does not report that, so it was removed. Tick-size effects dominate on large-tick contracts.
- **Mathematical implementation:** As above with p = 1-2 or ZigZag k = 1-1.5. Costs: expected move in u_H must exceed c·(spread + fees + slippage) (RISK).
- **Required data:** OHLC; tick size; cost model.
- **Pine v6 availability:** Feasible. Object limits matter: many events per day (F2 gives about 74 pivots per day on NQ 5m [R1-T1]).
- **Proxy limitations:** OHLC hides intrabar order; ties are frequent on coarse-tick feeds.
- **Useful when:** as an execution-timeframe display under the RISK gate.
- **Fails when:** after costs. On coarse ticks, ties distort pivots.
- **Validation experiment:** STR-X2 on the 1m/5m arms, with a cost sweep.
- **Existing evidence:**
  - 2022 model on 1m after costs −0.25R (41,541 trades; IvanSetuper [unverified, A only]).
  - Ties: 12% of pivots on ES 5m and 41% on 6E 1m have an older equal print (study: smc_impl).
- **APEX recommendation:** Display: **INCLUDE-OPTIONAL**. Signals: governed by RISK tradeability. Micro events: off by default.
- **Sources:** study: ict_struct S4, S6; study: smc_impl §1.15; [R1-T1].

---

## 4. Interactions and redundancy

The same piece of evidence must never be counted twice. Structure produces many names for a few underlying facts.

| Underlying fact | Names that measure it | Consolidation rule |
|---|---|---|
| Direction of the last accepted break at a scale | external state, swing bias, BOS sequence, HH/HL sequence, trend continuation, "Always In", Dow trend | **One** external state per timeframe. HTF context is a separate timeframe, but HTF, STF and EXE states are **not summed** into a vote (the old `sV`). If ever used for BIAS, use one learned, gated feature. |
| Position between invalidation and objective | premium/discount, W1st, dealing-range %, distance to target vs distance to stop, race odds | One geometric number (the race). DOL already uses distance, so P/D adds nothing on top of it. |
| A break that did not hold | failed breakout, sweep-reclaim, spring/upthrust, MSS arming raid, turtle soup | One lifecycle record per level (03), with event attributes; one event per bar per side. |
| Large decisive bar | displacement, FVG creation bar, momentum acceleration (M), volatility shock flag, climax | Displacement is stored as an attribute of structural events and zones. The momentum factor (10) and the shock flag (09) are not added again. |
| Low volatility / tight range | compression, NR7, squeeze, coil, range box, low ER | 09's V-state is the single compression measure. The range box is used only as a level generator and a RANGE label. |
| Swing extremes | fractal pivots, ZigZag pivots, range edges, protected/weak extremes, liquidity pools | One price level object per location (03 clustering with ε_eq). Structure references point to pool objects, not copies. |
| Trend strength | HH/HL count, n_BOS, ER, ADX, R² | Direction-free efficiency (09/10) is the single measure. n_BOS is display only. |
| State change | CHoCH, MSS, CHoCH-on-HTF, failed BOS | The event stream dedupes: at most one external state change per timeframe per bar, with all applicable tags. |

**Interactions that are legitimate.** Using structure state to **stratify** grading (CAL), to choose the **invalidation** level (SETUP/FCST), and to choose the **objective set** (weak extreme, range edges) is legitimate because it does not claim directional information. Structure × HTF interaction cells (swing CHoCH with HTF 55.3%; displacement + FVG with HTF 54.0%) were selected after looking. They may enter only as pre-registered ledger hypotheses (STR-X11).

**Internal correlation measured** [R1-T2]: internal (latest-swing) and external (protected, ENG rule) states at the same scale agree on 70-74% of bars on real data (nulls 68-72%), and the ENG and FIX protected rules agree on 84-89% (nulls 82-88%). They are highly dependent, not independent confirmations.

---

## 5. Data requirements and assumptions

- **Data:** OHLC only for every feature in this document. Volume is optional (the climax variant) and must never be required: the price-only versions are the defaults (study: wyckoff_sd found relative volume adds nothing).
- **Bars:** confirmed bars only. Every state update happens inside `if barstate.isconfirmed` (the v2 ENGINE block, line 1518). `barstate.isconfirmed` does not work inside `request.security()` (`concepts/bar_states.md`) [verified], so HTF structure is computed by plain series code inside the requested context and read with `[1]` + `lookahead_on`.
- **Warm-up:** structure is UNDEFINED until the first external break, which needs at least p_L + p_R + 1 bars plus one break. ATR needs 14 bars (200 for A^f; until then A^f = A). The UI shows "warming up" rather than a state.
- **Units:** all thresholds are in ATR (or u_H for forecasting distances) and ticks for equality. No instrument-specific constants (spec §2.1, §13.1).
- **Assumptions:**
  1. OHLC intrabar order is unknown, so a bar that sets a new extreme cannot also confirm a retrace (ZigZag rule).
  2. A close is treated as the bar's accepted price.
  3. Driftless geometry is the baseline for all side and race questions (BIAS-8: drift hurts calibration).
  4. Back-adjusted continuous futures are used for structure (a roll gap in unadjusted series creates false breaks). TradingView `!1` continuous symbols are unadjusted unless back-adjustment is enabled in chart settings [unverified for every data plan]. Roll bars must be flagged.
- **Pine budget:**
  - `f_structure` currently returns 12 elements × 3 requests = 36 of the 127-element `request.*` tuple budget (frozen copy). The live file returns 14 elements (42); see the live-file note in §1.1. The 127 limit is verified in `writing_scripts/limitations.md` (local mirror) [R10].
  - The recommended additions (event code, W print time, internal state, range box top/bottom) add about 5 per call (≈ 51 total).
  - Object budget: structure labels and boxes only when enabled; cap at the last N events per type.

---

## 6. Limitations and failure modes

**General.**
- Direction is not forecastable from structure at chart horizons on the tested data. A strong-looking structure display can mislead users into reading direction. Every structure readout needs the "state, not forecast" wording (study: SKEP-8).
- Pivot lag is unavoidable: p bars for fractals, a median 1-7 bars (p90 up to 18) for ZigZags [R1-T1]. A structure engine that seems to "see" swings at their exact bar is backdating.
- Selection artefacts: features seen at trend ends in hindsight reproduce in random walks (Filimonov & Sornette 2011).
- The defaults (p = 3, k = 2/3, N_f = 5, N_a = 3, ε_r = 0.5) are conventions chosen for lag and density, not optimised for profit. E7 and STR-X experiments test sensitivity.

**Asset classes.**
- **Index and commodity futures:**
  - Sessions: CME Globex's daily bar boundary is the 17:00 ET / 16:00 CT session start. The RTH 09:30-16:00 ET auction is not a separate chart session on ETH charts: "For futures, the 'Electronic trading hours' session *is* the regular session" (`concepts/sessions.md`, via study: price_action §1.7).
  - Roll gaps: back-adjust, or flag roll bars (E2/E7 use a roll guard).
  - Halts and limit moves create gap breaks.
  - The CL 1h test file is low quality; the GC 1h file splices two contract months and must not be used (study: price_action, E7 §A1).
- **FX:**
  - No central volume; feeds differ by broker, so pivots and ties differ.
  - On 4-5 decimal feeds, exact ties occur in 36-38% (EURUSD 1H; study raw output `out_ties.txt`) to 40% (6E 5m; ict_struct §1.1) of 5-bar windows.
  - The weekend gap creates a gap break on Monday's first bar.
- **Equities and ETFs:**
  - Overnight gaps jump levels with no trade between, so close-rule breaks at the open are gap breaks (flag them).
  - Split and dividend adjustment changes historical prices, so historical pivots shift when the adjustment setting changes. That is a data-revision "repaint" outside the script's control; document it.
  - Survivorship bias in any multi-stock validation.
- **Crypto spot and perpetuals:**
  - 24/7, no sessions; the daily boundary is usually 00:00 UTC (exchange-dependent).
  - Liquidation wicks on perps are exchange-specific (last price vs mark price), so wick-based events differ across venues. This is another reason for the close rule.
  - BTC showed slightly higher ZigZag provisional-extreme survival than its null [R1-T1]. The cause is unexplained and not interpreted.
  - Long histories with 100× price changes: use log or ATR units (all rules here are ATR-based).

**Session and DST.**
- The intraday volatility clock changes pivot density and ZigZag confirmation by hour (overshoot P(≥ 1δ) 0.33 in Asia vs 0.45 in the London/NY morning; study: price_action B1). Use 09's clock-adjusted (deseasonalised) unit; test it in STR-X8. [R10] The blended unit √(A14·A100) is slower, so it does not remove the clock. In quant_regime it helped mainly when combined with time-of-day rows (M8).
- DST: session windows must use exchange time zones (`time(tf, sess, tz)`), never fixed UTC offsets.
- HTF daily bars on futures follow the exchange session, not the calendar day. Holiday half-sessions produce small HTF bars and spurious HTF pivots.
- **HTF staleness (struct-F2):** with `[1]` + `lookahead_on`, the HTF state is one chart bar late at each HTF close and stays on the previous HTF bar over weekends and holidays until the next HTF bar opens. This is correct non-repainting behaviour, but the UI must show the "as of" HTF bar time.
- `time()` tests a bar's **open** and `time_close()` its **close** inside a session (`reference/time.md`, `concepts/sessions.md`, via study: price_action §1.7). Range and box logic tied to sessions must use the right one.

**Pine-specific failure modes.**
- Tie semantics of `ta.pivothigh` are undocumented. A runtime change would silently change pivots; the STR-X12b check guards against it.
- Pivot `offset` plotting backdates (forbidden by default).
- History-referencing `[p]` on series inside `request.security` needs adequate `max_bars_back`.
- Unshifted `lookahead_on` leaks the future (`concepts/repainting.md`) [verified].
- Hindsight pruning (deleting unbroken patterns), as in the Python `smartmoneyconcepts` `bos_choch`, is unusable live (study: smc_impl §1.16).

---

## 7. Recommendations for APEX (ranked, each mapped to a module)

1. **STRUCT core state machine** (INCLUDE-CORE; STRUCT):
   - fractal p = 3 per requested timeframe;
   - close rule;
   - external protected convention with the **FIX protected rule** (defect A) and the **leg-extreme BOS reference** (defect B);
   - internal latest-swing state alongside;
   - zero directional weight.
   - Evidence: study ict_struct (no side skill, strong); [R1-T2], [R1-T3] (defects, mechanics).
2. **Knowable-at event stream** (INCLUDE-CORE; STRUCT, ALERT, UI, CAL):
   - events BOS, CHoCH (external and internal), MSS (optional), FAILED, ACCEPTED, RANGE start/end;
   - each event carries its confirmation bar, the reference bar and price, attributes (break distance in ATR, displacement g, gap flag, HTF state) and a dedupe key;
   - no offset plotting by default; alerts once per bar close.
   - Evidence: spec §3, §19.1; Pine repainting docs [verified].
3. **Dealing range [protected, weak], premium/discount and the W1st geometric readout** (INCLUDE-CORE; STRUCT, DOL, SETUP, UI optional). Replaces `rngH/rngL`. Evidence: ict_struct B2 (65.3% vs 65.8%, n 12,148; v2 rule), B3 (no direction); E7 Q5 (0/5 OOS). For the corrected rule, the evidence is exploratory only [R10-C5/C6], so CAL must calibrate W1st before it is called a probability.
4. **Protected extreme as the structural invalidation option, and the weak extreme as a labelled DOL candidate before pivot confirmation** (INCLUDE-CORE; DOL, SETUP, FCST). Evidence: ICTS-5/7.
5. **Pivot robustness** (INCLUDE-CORE; STRUCT, LIQ): native `ta.pivothigh` plus the tie count and first-print anchor; the `hValid` fix (`hiS <= pivH`). Evidence: smc_impl §1.15; verified defect cs-hvalid-equal-high.
6. **Shared ATR ZigZag leg engine** (k = 2; optional k = 3 swing scale) (INCLUDE-CORE; STRUCT, FCST, DOL price discovery). Evidence: price_action §4, T1, B1.
7. **Failed-break / acceptance lifecycle shared with 03** (INCLUDE-CORE; STRUCT, DOL lifecycle, SETUP), zero direction weight. Evidence: price_action T4, B3; ict_liq B7.
8. **Range box (frozen; swing-bounded and compression-seeded) as a level generator and RANGE state** (INCLUDE-CORE levels; display optional; LIQ, REG). Evidence: quant_regime §0.7; wyckoff_sd.
9. **Structural transition FSM with dwell** (INCLUDE-CORE; REG context, CAL strata, UI optional).
10. **Displacement as a graded qualifier** (INCLUDE-CORE as an attribute; remove from `D`; 05 uses it for FVG/OB quality). Evidence: ict_struct B6, quant_regime §2.8.
11. **Remove fixed structure weights from any directional score** (EXCLUDE: `sV` in `D`, the counter-draw ×0.5 driven by structure; BIAS, DOL). Directional use only through the gated ledger (ICTS-1 / BIAS-1). Evidence: strong null.
12. **Internal structure display, HH/HL labels, provisional pivots, MSS labels** (INCLUDE-OPTIONAL, off by default; UI, ALERT).
13. **Structure ledger bits** (CHOCH, WEAKX, HTFSIDE, MSSDIR, DISPHTF, with-trend leg) as pre-registered hypotheses (RESEARCH-ONLY; CAL). Evidence: post-hoc hints only.
14. **Exhaustion features, structural swing contraction, mean-reversion features, daily/weekly trend state as direction** (RESEARCH-ONLY; CAL, BIAS candidates).
15. **Percentage ZigZag** (RESEARCH-ONLY, an E7 arm). **Wick-rule structure, squeeze/NR7 direction, breakout direction votes, Fibonacci/OTE/measured-move targets outside price discovery** (EXCLUDE).

**Bias-table wording (UI).** Keep the reference "Timeframe | Bias" look (optional per the workspace inspection C1), show the internal fallback explicitly (e.g. "BULLISH (internal)"), add the "as of" HTF time, and use the tooltip "Confirmed structure state, not a forecast. Direction from structure tested at coin-flip level (n > 4,000 events)".

---

## 8. Open questions and Phase 6 experiments

Pre-registration rules for all STR-X experiments follow E7 §A2:
- decision at the close of bar t;
- ATR(14) units;
- chronological 60/40 IS/OOS split with purge;
- roll and data-hole guard;
- circular block bootstrap by session day (2,000 replicates);
- sign-flip null (20 copies);
- Holm within each family and Benjamini-Hochberg across APEX;
- **common pass rule:** the pooled OOS CI excludes 0, the IS sign agrees, Holm p < 0.05, and the estimate lies outside the null band.

Primary data:
- the 1h family: NQ, ES, YM, RTY, CL (flagged), BTC;
- secondary: NQ 5m and 15m;
- GC excluded until a clean file exists.

| ID | Hypothesis (H1) | Outcome | Horizon | Baseline | Metric / test | Pass criterion |
|---|---|---|---|---|---|---|
| STR-X1 (= E7 Q1) | Confirmed pivots "hold" more than geometry | share traded through within N bars after confirmation | N = 10 (also 5, 20) | distance-matched random level | S₁₀ − baseline; bootstrap | common rule; else pivots are geometric (choose by lag/density) |
| STR-X2 (= E7 Q2) | Close-rule breaks have fewer false breaks and better follow-through than wick-rule breaks | y₂₀ excess; false5; flip10 | 20 bars (5, 60) | random-time drift; paired close − wick | paired difference CI | the paired OOS CI excludes 0 |
| STR-X3 (= E7 Q3) | Displacement bars continue beyond their own bar size | y₂₀ excess vs a matched bar-size decile | 20 | random-time; matched decile | excess_matched; bootstrap | common rule |
| STR-X4 (= E7 Q4) | Range breaks follow the prior trend and continue | P(break with the 20-bar trend) − 0.5; y₂₀ after the break | 20 | 0.5; random-time | proportion and mean tests | common rule |
| STR-X5 (= E7 Q5) | Dealing-range position predicts reversion (ICT) | slope of R₂₀ on (pos − 0.5) | 20 (60) | 0 slope; the z20-controlled slope | OLS slope, block bootstrap | common rule (a negative slope = reversion) |
| STR-X6 (= E7 Q6, + daily arm) | External state predicts direction beyond drift | hit rate of sign(R₂₀) = state; first touch of ±1.5 ATR in 30 bars | 20 bars; D/W arm 5-20 days | drift baseline; geometry | excess; Holm over 4 | common rule; the daily arm is a separate family |
| STR-X7 | The FIX protected rule flips earlier without more whipsaw than ENG | bars of earlier flip; flip-back within 10 bars | 10 | ENG rule on the same bars | paired difference; bootstrap | earlier flip median > 0 and whipsaw increase ≤ 2 pp (upper CI) |
| STR-X8 | W1st and the leg-reach readouts stay calibrated after the fixes, and the clock-adjusted δ improves calibration by session | weak-before-protected; target before a δ pullback | to resolution | the driftless formula | Brier, calibration slope, ECE by session bucket | Brier not worse than ENG; clock δ improves ECE in ≥ 4 of 6 families |
| STR-X9 | MSS follow-through on each chart equals geometry (null expected) | ±1.5 ATR first touch in the MSS direction; race to the opposite pool | 30 | geometry; random-time | per-chart rate with n, Wilson CI | report only; no promotion unless the OOS CI excludes geometry |
| STR-X10 | A failed break reaches the opposite edge / pool before the failed extreme more often than geometry | race outcome | to resolution (≤ 200 bars) | G(a, b) | diff vs geometry; bootstrap | common rule per asset class |
| STR-X11 | Post-hoc hints replicate on fresh data: swing CHoCH continuation; displacement + FVG with vs against HTF; with-trend leg overshoot | first touch of ±1.5 ATR / 30 bars; P(OS ≥ 1δ) | 30 | random walk / sign-flip null; geometry | one-sided test, pre-registered direction | p < 0.05 Holm over 3 on data not used by the study (post-2026-04 or new symbols) |
| STR-X12 | No confirmed structure object or event changes when bars are appended (non-repaint) | event list on prefixes of length n vs the full series | — | identity | exact equality (PineTS prefix harness) | 0 differences |
| STR-X12b | `ta.pivothigh` follows "newest equal wins" | pivot bars on ES 5m, 6E 1m | — | the hand-coded rule | count mismatches | 0 mismatches (else adopt the observed rule) |

**[R10] E7 status of STR-X1..X6** (E7 §B0; pre-registered, run 2026-11-29, not yet red-teamed):
- **STR-X1 / Q1.** PASS for F2, F3, F5 and ZP1.5: levels are traded through 2.1-2.4 pp less often than random levels at 10 bars. ZA1.5, ZA3 and ZP3 fail.
- **STR-X2 / Q2.** 0/10 follow-through tests pass. The close rule has fewer false breaks and flips.
- **STR-X3 / Q3.** 1/7 passes (DB2.0, BTC-only).
- **STR-X4 / Q4.** NR7 "passes" below geometry, so it is not continuation. BW fails.
- **STR-X5 / Q5.** 0/5.
- **STR-X6 / Q6.** 0/4 direction tests. Hit rates are below drift.
- The E7 swing machine is the live engine port, not the corrected machine of this document. STR-X7, STR-X8 and STR-X11 therefore still apply to the corrected machine.

**Open questions.**
1. Which scale should define "external" by default: F3 on each timeframe (engine heritage), F5, or ZigZag k = 3? The answer should come from lag, density and stability (STR-X1), not from direction (no skill).
2. Does the FIX protected rule raise whipsaw enough to matter (STR-X7)?
3. Can the one-chart-bar HTF staleness at HTF closes be removed without repaint (struct-F2)? One option is to read the HTF value with `lookahead_off` only on the chart bar whose `time_close` equals the HTF bar's close and `barstate.isconfirmed` is true. R9 must verify this in Bar Replay and in realtime.
4. Is the Pine tie rule stable across TradingView versions (STR-X12b)?
5. Should the bias table's internal fallback be shown at all? It mixes conventions.
6. [R10 update] E7 has been run: 6 of 39 primary tests pass. Two of the passes are real effects that bear on this document:
   - Q1 fractal levels hold about 2 pp more than geometry;
   - Q3 DB2.0, BTC only.

   Per the rule stated in the draft, they may enter only through the gated ledger or calibration (E7 itself proposes an optional, calibration-gated first-passage offset and a provisional crypto term), never as hand-set weights. E7 has not yet been red-teamed. The pivot tie rule (native vs leftmost-wins) and the swing pivot scale (p = 3 vs p = 5) still conflict between this document and E7 §E. Phase 4 must decide them (see the Fractal pivots entry).

---

## 9. Sources

**Opened in this session [verified]:**
- TradingView Pine Script v6 docs, local mirror `docsrc/jabez4jc_pinescriptv6`:
  - `reference/ta.md` (`ta.pivothigh`, `ta.pivotlow`: ties undocumented);
  - `concepts/repainting.md` (the `[1]` + `lookahead_on` idiom; the warning on unshifted `lookahead_on`; pivot-offset plotting is misleading; plot without offset by default);
  - `concepts/bar_states.md` (`barstate.isconfirmed`, not usable inside `request.security`).
- Lo, A. W., Mamaysky, H. & Wang, J. (2000). Foundations of Technical Analysis: Computational Algorithms, Statistical Inference, and Empirical Implementation. *Journal of Finance* 55(4). NBER Working Paper 7613, https://www.nber.org/papers/w7613 (abstract) and https://www.cis.upenn.edu/~mkearns/teaching/cis700/lo.pdf (excerpt: kernel regression within windows, a lag d to avoid look-ahead, 10 patterns defined on extrema, US stocks 1962-1996).
- DOL Engine v2 frozen copy `brief/baseline_v2.pine` (lines 60-100, 699-790, 870-975, 1515-1560, 1748-1790, 2290-2335 read; other line numbers confirmed by grep).
- `apex/research/WORKSPACE_INSPECTION.md` (§4.1 defect table; R01), `dev-notes/runs/overhaul-r1-findings.md` (struct-F1/F2/F3), `apex/legacy/liquidity-flow-pro.pine` (lines 690-735, 850-868), `apex/research/experiments/E7_structure_rules.md` (pre-registration).

**Study reports (numbers quoted with their n and datasets; verification status as each report states):**
- `ict_struct.final.md`: §0-§5, B1-B6, S1-S15, ICTS-1..9.
- `price_action.final.md`: T1-T6, B1-B3, L1-L22, PA-1..5.
- `bias_dol.final.md`: §0, §1.8-§1.12, §2.11.
- `smc_impl.final.md`: §0, §1.1-§1.3, §1.15-§1.16.
- `skeptic.final.md`: §0.
- `quant_regime.final.md`: §0, §1.5, §2.8, R1-R23.
- `wyckoff_sd.final.md`: §0, §1.1.
- `academic_sr.final.md`: §0.
- `ict_pd.final.md`: §2.6-§2.8.
- `session_stats.final.md`: §2.10.

**Literature as verified by the study reports [study-verified], or cited without re-opening [unverified/classic]:**
- Glattfelder, J. B., Dupuis, A. & Olsen, R. B. (2011). *Quantitative Finance* 11(4): 599-614; arXiv 0809.1040 [study-verified, full text].
- Glattfelder, J. B. & Golub, A. (2022). arXiv 2204.02682 [study-verified].
- Safari, S. A. & Schmidhuber, C. (2025). arXiv 2501.16772 [study-verified, full text]. Schmidhuber, C. (2021). arXiv 2006.07847.
- Kurth, J. G., Eisler, Z., Rej, A. & Bouchaud, J.-P. (2026). arXiv 2607.01550 [study-verified].
- Lempérière, Y. et al. (2014). arXiv 1404.3274 [study-verified, abstract].
- Moskowitz, T., Ooi, Y. H. & Pedersen, L. H. (2012). *JFE* 104(2) [classic, unverified this session].
- Brock, W., Lakonishok, J. & LeBaron, B. (1992). *J. Finance* 47(5) [classic]. Sullivan, R., Timmermann, A. & White, H. (1999). *J. Finance* 54(5) [classic]. Marshall, B. R., Cahan, R. H. & Cahan, J. M. (2008). *J. Empirical Finance* 15(2) [unverified].
- Zhu, H. et al. (2015). arXiv 1504.04254 [study-verified, abstract].
- Zawadowski, A. G., Andor, G. & Kertész, J. (2006). arXiv cond-mat/0406696 [study-verified, abstract]. Heston, S. L., Korajczyk, R. A. & Sadka, R. (2010). arXiv 1005.3535 [study-verified, abstract].
- Mesfin, M. (2026). arXiv 2605.04004 [study-verified, abstract].
- Taylor, V. (2026). arXiv 2610.35887 [study-verified, full text].
- Tangirala, K. H. (2026). SSRN 7483658 [study-verified abstract via skeptic]. Mahadzva, S. (2026). SSRN 7430998 [unverified; graded weak].
- Filimonov, V. & Sornette, D. (2011). arXiv 1112.3868 [study-verified].
- Osler, C. L. (2000, 2003, 2005): *FRBNY Economic Policy Review*; *J. Finance* 58(5); *J. International Money and Finance* 24(2) [study-verified via academic_sr / price_action].
- Brown, S., Goetzmann, W. & Kumar, A. (1998). *J. Finance* 53 [study-verified, abstract].
- Corsi, F. (2009). HAR model, via `09_volatility.md`.
- Open-source code read by the study (algorithms only, no code copied): the LuxAlgo SMC public mirror; the `smartmoneyconcepts` Python library; truongxxxx/ict-backtest; AaroNLaU0307/quant-backtest-framework [study-verified READMEs].
- Practitioner sources quoted from the study without re-opening [unverified]: Nordman Algorithms (MSS edge ratios); IvanSetuper (2022-model backtest); Tradeify (retracement depth); Bulkowski (thepatternsite NR7, rectangles, measured moves); Brooks (forum and books).

**This session's tests:** [R1-T1], [R1-T2], [R1-T3]. Scripts and outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r1_tools/`.

**Red-team checks:** [R10-C1..C6]. Scripts and outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_struct04_tools/`. E7 results were read in `apex/research/experiments/E7_structure_rules.md` (§B0-§B7, §E), which has not yet been red-teamed.

---

## Red-team review (R10)

Reviewer: R10, independent red team and QA. I did not write this document. Dates: 2026-11-29 (first pass, already committed) and 2026-11-30 (second pass, which completes the review and adds this section).

**Verdict: pass with fixes.**

The central conclusions stand and are well supported:
- structure carries no measurable intraday direction or first-side skill;
- it supplies geometry, state and invalidation;
- it should get zero fixed directional weight.

R10 checked every quoted R1-T1..T3 number against the raw outputs, and they are accurate. The two v2 defects (A: protected low; B: latest-pivot BOS reference) are real. R10 confirmed them in the frozen copy, lines 728-774.

What needed fixing:
- one closed-form formula that is not calibrated for the quantity it was applied to (the extension "percentile");
- one misquoted literature finding (Safari & Schmidhuber);
- one unsupported label ("range expansion likely");
- a false [0, 1] bound on the range position under a buffered CHoCH;
- missing guards and an ACCEPTED/FAILED precedence rule;
- several source attributions;
- stale "E7 NOT RUN" statements;
- a dangling [R10-C5] reference. The first pass had cited R10-C5 but never added it to the entry.

R10's scripts and outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_struct04_tools/`:
- `r10_checks.py` → `out_r10_checks.txt` (C1-C5);
- `out_rerun_r1_*.txt` (re-runs of R1's scripts);
- `r10b_w1st.py`, `r10b_rwsub.py`, `r10b_rwseeds.py` → `out_r10b_*.txt` (C6).

### What was checked
1. **Completeness.**
   - All 25 feature entries carry all 13 fields in the same order (script check). The spec's 10 Phase-3 fields are a subset of these.
   - Every spec §3 item is covered: swing highs and lows, internal and external structure, HH/HL/LH/LL, BOS, CHoCH, MSS, displacement, failed breakouts and breakdowns, continuation, exhaustion, consolidation, compression, expansion, range formation, transitions, premium, discount, equilibrium, dealing ranges, developing vs confirmed pivots, and knowable-at.
   - The §2.2 methodologies that belong here are also covered: price action, trend following, mean reversion, breakout, swing trading and scalping.
2. **R1 test numbers against the raw outputs** (`out_r1_struct.txt`, `out_r1_bosref.txt`):
   - densities, lags, swing sizes and same-type repeats;
   - provisional survival and vanish rates;
   - the ZigZag and percentage-ZigZag tables;
   - flip rates under the close / wick / buffered / body rules;
   - ENG / FIX / latest CHoCH rates and run lengths;
   - defect-A statistics, agreement rates and the R1-T3 lower-high shares and gaps.

   All match within rounding. Re-running `r1_bosref.py` reproduces the real-data lines exactly. R10 also wrote an independent port of v2 `f_structure`, which reproduces R1-T2's engine flip rates exactly (14.6 / 18.7 / 12.5 per 1,000 bars).
3. **Study citations, opened and grepped this session:**
   - ict_struct: §0.1, §1.1, §1.8-1.9, §1.15, B1-B6, S2, S6, S7b/c, raw `out_ties.txt`;
   - price_action: T1, T3, T4, B1(b), B2, B3, L3;
   - quant_regime: §0.7, §0.11, §1.6, §2.8, R2, R16;
   - wyckoff_sd: §0.1, §0.5, §1.1;
   - bias_dol: §1.9, §1.10, NR7 table, B2;
   - ict_liq: B7;
   - ict_pd: §2.6;
   - smc_impl: §1.2, §1.3, §1.15;
   - skeptic: §0 items 1-2, C23;
   - academic_sr: §0.6, §1.4;
   - session_stats: O1.

   All checked figures match, except the items corrected below.
4. **E7 citations** (E7 §B0-§B7, §C, §E; read this session). All the E7 numbers inserted by the first pass match E7's tables. E7 has a small internal inconsistency: A_SCHOCH has n OOS 812 in the B0.1 table and 834 in B7. The document uses 834.
5. **Engine line references** (frozen copy), checked:
   - 466 (`f_raceH`), 709-782 (`f_structure`), 902, 923-925, 1518, 1542-1547, 1892-1895, 2294-2300, and the inputs `biasLen`, `pivLen`, `eqTol`, `dispMult`, `wS`/`wM`/`wL` (0.50 / 0.20 / 0.30, so `sV` is 50% of `D`).
   - One reference was off: `atrE` is on line 878, not 877.
   - The live-file note was spot-checked: `loPH` at live line 769, `protL := nz(loPH, legL)` at 806, `hValid` with `<=` at 830, and `upBrk` still on `swH` at 797.
6. **Pine claims against the local v6 mirror (`jabez4jc_pinescriptv6`).** All are confirmed:
   - the `ta.pivothigh` reference text, with ties undocumented;
   - the `[1]` + `lookahead_on` "interdependent" quote and the warning on unshifted lookahead (`concepts/repainting.md`);
   - "Plotting in the past": pivot scripts are "misleading", and the docs advise plotting **without** an offset by default;
   - `barstate.isconfirmed` "will not work when used in a `request.security()` call" (`concepts/bar_states.md`);
   - the 127 tuple-element limit (`writing_scripts/limitations.md`);
   - "For futures, the 'Electronic trading hours' session *is* the regular session" (`concepts/sessions.md`);
   - `alert.freq_once_per_bar_close` exists;
   - the `ta.percentrank` definition.
7. **Maths, recomputed independently** (C1, C2, C6 D1):
   - Race: G(19, 41) = 0.6833 = pos. A Monte Carlo of G(3.5, 6.5) gives 0.649 ± 0.003 vs 0.650, and of G(1, 3) gives 0.747 vs 0.750.
   - Swing: E 5,000 / S 4,978 / T 5,040 gives R:R 1.818 and G 0.355. E[R] = 0 exactly, which follows algebraically, and −0.10 R with 0.1 R of costs.
   - Leg speed: V = 2.05, which equals d/((A/κ)√n). V is dimensionless.
   - Position: P_L 4,980, W_H 5,040, β 0.1·A, C 4,979.5 gives pos −0.008. This counterexample shows the claimed [0, 1] bound fails.
   - Flips/1,000 → mean run length (1,000/f), and pivots per 100 bars → pivots per day: consistent with the quoted figures.
   - Swing-contraction null rate: three strictly decreasing i.i.d. legs occur with probability 1/3! = 1/6.
   - Units: every threshold is in ATR or ticks, and every ratio is dimensionless.
   - Knowability: every event is stamped at its confirmation bar, and no formula uses a future bar.

### Changes made (in place)
**First pass (2026-11-29, committed earlier):**
1. Integrated the E7 results (header, §1, classification table, fractal, percentage-ZigZag, break-rule, BOS and internal-structure entries). Each is tagged [E7 §x] and marked "not yet red-teamed".
2. Race geometry G is relabelled as a driftless model value, not an empirical probability [R10-C2 Monte Carlo]. Premium/discount "pos = P(...)" is relabelled the same way.
3. Osler's evidence is narrowed to FX **round numbers**. "Stops cluster beyond swing extremes" is reclassified as practitioner belief (D) in the fractal entry, its mechanism and the BOS mechanism.
4. Defect A: R1-T2 isolates defect A, and the combined fixed machine flips at 15.2 / 17.4 / 7.7 per 1,000 bars, against 14.6 / 18.7 / 12.5 for the engine [R10-C4]. So "the FIX rule flips earlier" holds for defect A alone. Defect B: separated as a label convention vs a bookkeeping defect. The 1.1-1.6 ATR gap is pivot-to-leg-high.
5. Added the live-file note (`loPH`, the `hValid` fix, 14 elements, defect B unchanged). E7 ports the live machine.
6. ATR ZigZag up-mode: added the missing reset of the running opposite extreme on a new high.
7. Blended unit: "dampens the session-hour effect" is marked unverified. The documented remedy is a time-of-day clock or a deseasonalised ATR.
8. Percentage ZigZag at k = 3 is not density-matched (7.0-8.9 vs 4.9-5.7 pivots per 100 bars).
9. BOS reference: "pivot bar **after** the last break" was corrected to "**at or after**". The strict reading differs on 13.6 / 13.5 / 17.3% of BOS events and re-creates defect B [R10-C4].
10. W_H at a BOS: H_t was replaced by max H over [bar(R^H), t], so a wick probe is not lost.
11. Full-body flip cut: "20-35%" was corrected to 19-35% [R10-C1]. Added the BOS rate under the leg-extreme reference: 14.4-22.5 per 1,000 bars.
12. Pivot tie-rule and scale conflict with E7 §E (leftmost-wins, swing p = 5) flagged for Phase 4.
13. Classification-table grades:
    - BOS daily: "strong-null" → null;
    - protected CHoCH: post-hoc 53.7% not confirmed by E7;
    - protected extremes and dealing range: grade made rule-dependent;
    - displacement: E7 DB2.0 is BTC-only;
    - compression: expansion after compression is a unit artefact;
    - London ORB: marked unverified.

**Second pass (2026-11-30, this run):**
14. **[R10-C5] / [R10-C6] added to "Protected and weak extremes".** The first pass referred to them but never added them. R10 re-implemented the corrected machine and the engine machine independently, and both reproduce the earlier numbers exactly. Under the same protocol:
    - the engine is calibrated on real data (+0.6 / −0.6 / +0.7 pp);
    - on 30 driftless OHLC random walks of NQ_1h length, the corrected rule is calibrated on average (−0.0 pp, sd 1.9, 2.5-97.5% [−3.7, +2.8]).

    So the real −3.4 / −4.3 / −0.4 pp are within or at the edge of sampling spread, and the "n/3" standard errors understate it. The first pass's downgrade to "moderate" is kept, but the reason is now "untested out of sample", not "rule-dependent miscalibration". Updated to match: the classification, the table row, §1 and recommendation 3. Added the WF guards (clamp, minimum width).
15. **Extension percentile corrected** (Trend exhaustion, Trend continuation, table). 1 − exp(−e) fits the ZigZag overshoot measured from the confirmation price [R10-C3a]. It does not fit e measured from the broken reference [R10-C3b: median 0.77-0.96 vs 0.69; P(e ≥ 1) 0.40-0.48 vs 0.37; nulls similar].
    - It is replaced by the per-chart empirical CDF F̂(e) (CAL).
    - δ is frozen at the BOS bar.
16. **Compression/expansion.**
    - The mechanism "after compression the next bars move more ATR(14) units" is now marked as mostly a unit artefact (E7 §B4: decile-matched +0.20 vs null +0.16; NR7 26-45%).
    - The "range expansion likely" label was removed and the grade aligned with the table.
    - Swing-contraction flags now carry their 1/6 chance rate and a zero-denominator guard.
17. **Scalping mechanism.** "Below 15-30 minutes weak trends revert while strong ones persist" misquoted the study. It now reads: up to about 15 minutes weak trends revert; from about 30 minutes to a few hours the linear term turns positive; from hours to days small trends persist and strong ones revert (ict_struct S6).
18. **Failed breakouts.**
    - "At the geometry rate" was softened. 1H is +1.8 ± 0.8 pp (about 2 SE), driven by 2-4 ATR ranges (+3.2 pp).
    - Added E7 §E S8 (failure is the modal outcome; BTC re-close asymmetry).
    - Added an ACCEPTED/FAILED precedence rule, because N_a < N_f made the two labels able to collide.
19. **Premium/discount.**
    - The [0, 1] bound now holds only with β = 0 and no skipped bar, with a counterexample and a clamp.
    - LuxAlgo's own premium/discount zones are the outer 5% bands. Only the 0.475-0.525 equilibrium band is LuxAlgo's.
    - The ict_pd pivot-range cells are noted as individually n.s. (z 1.9 and −1.6).
    - Added E7 Q5 (0/5 OOS; regime-dependent sign).
20. **E7 evidence added to the entries that lacked it:**
    - CHoCH: A_SCHOCH +2.0 pp [−1.6, +5.3], n 834. It tests the live engine port, not the corrected machine.
    - Displacement: DB2.0 is BTC's effect.
    - Range box: NR7 with-trend breaks are 4.7 pp below geometry; follow-through n.s.; expansion is a unit artefact.
    - Trend continuation: hit rates below drift.
    - RB-C: E7 §E prefers the NR7 seed to the BB-width seed.
21. **Stale statements.** Open question 6 ("E7 results are NOT RUN") was replaced, and E7's status was added to STR-X1..X6. The corrected machine still needs STR-X7, X8 and X11.
22. **Swing trading.** "P(T before S)" was relabelled as a model value, with the E[R] = 0 derivation and a worked example. Leg speed: added a worked example and the warning that V is not a p-value.
23. **Overclaims softened in mechanisms:**
    - "traders place stops below P_L" (protected extremes);
    - "aggressive market orders absorb liquidity" (displacement);
    - "breakout buyers are trapped" (failed breakouts).

    Each is now practitioner belief that OHLC cannot confirm.
24. **Sources and attributions.**
    - EURUSD 1H 36% ties: from the study's raw output (0.357 / 0.375), not the report text (two places).
    - `atrE` is on line 878.
    - London ORB marked unverified in the entry.
    - Lo-Mamaysky-Wang: R10 could not re-open it (host unreachable).
    - Kurth et al. figures confirmed in quant_regime R2.
    - §5: live file 14 elements; the 127 limit is verified.
    - §6: the blended unit does not remove the clock.
25. **Global edge-case note** added to §0: positive denominators, na handling and warm-up.

### Residual concerns
1. **E7 has not been red-teamed.** Its numbers are quoted as reported. BTC supplies about 70% of its OOS events, and the four CME files overlap and are correlated.
2. **The pivot rule is unresolved.** The candidates are native `ta.pivothigh` (newest equal wins; this document and smc_impl SMC-8) or hand-coded leftmost-wins (E7 §E, ICTS-9), and swing p = 3 (here) or p = 5 (E7). Phase 4 must decide and record the choice in `SPEC_RECONCILIATION.md`. The undocumented TradingView tie rule (STR-X12b) is still unchecked on TradingView itself.
3. **W1st calibration of the corrected machine is exploratory only.** R10-C5/C6 use a probe-every-6-bars protocol that differs from study B2, and NQ −3.4 pp sits at the edge of the random-walk spread. STR-X8 must test it on held-out data before the UI calls W1st a calibrated frequency.
4. **The defect-A fix differs between documents.** The document's FIX rule (min low over [bar(R^H), t]) and the live file's `loPH` (lowest low since the latest highest swing-high pivot) are close but not proven identical, and E7's machine keeps defect B. Phase 4 should test their equivalence with the prefix harness.
5. **R1-T1..T3 used one sign-flip copy per dataset** (no null band), and ES 1h kept 4 roll bars. The quantities are mechanical, so this is unlikely to matter, but the "nulls are similar" statements are qualitative.
6. **The structural FSM has unspecified tie-breaks.** Examples: a CHoCH inside a qualified RANGE box, and a box qualifying on the same bar as a BOS. D_min applies only to non-structural moves. These need an explicit priority table in Phase 4.
7. **HTF timing** (open question 3, struct-F2) remains unverified in Bar Replay and real time.
8. **Literature not re-opened by R10:** the Osler originals (study B could not either), Brock-Lakonishok-LeBaron, Sullivan-Timmermann-White, Moskowitz-Ooi-Pedersen, Marshall et al., Lo-Mamaysky-Wang (re-checked only via the study), and the vendor/practitioner figures (Nordman, IvanSetuper, Tradeify, Bulkowski, Brooks, fxbacktest). They are marked as such.
9. **The failed-breakout 1H +1.8 pp cell** (narrow ranges) is a single unreplicated cell. It should be included in STR-X10 rather than ignored.
10. **The extension-percentile CDF needs per-chart samples.** ES 1h produced only 141 BOS legs in 13 months, so F̂ will be noisy on short histories. CAL must show n.
