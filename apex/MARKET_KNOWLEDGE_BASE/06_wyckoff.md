# 06 · Wyckoff Method

Author role: R3b, Wyckoff and auction-market specialist. Spec coverage: APEX_ULTIMATE_SPEC section 6 (accumulation, distribution, reaccumulation, redistribution, spring, upthrust, sign of strength, sign of weakness, test, shakeout), the Wyckoff part of section 2.2, and the parts of sections 4.6, 13.2, 20 and 25 that touch these concepts. APEX ∞ (governing) places this material in Module 11 (Auction Engine) and in the KB folder `09_WYCKOFF/`. Its evidence hierarchy (levels 1-5) is used for every output named here. The auction-market half of spec section 6 is in `07_auction_market_theory.md`.

**How to read the evidence tags**
- **[study: key]** is a number from a combined study report (`brief/study/<key>.final.md`). That study's researcher B replicated it unless the tag says "A only". The main source is `wyckoff_sd.final.md`. Its researchers A and B used independent code and data (CME futures 1H and 5m with real volume, BTC 1H, daily S&P 500 / NASDAQ / GOOG, EURUSD 1H). Their scripts are in `brief/study/wyckoff_tools/`, `wyckoff_b_tools/` and `wyckoff_b2_tools/`.
- **[study-verified]** means a study report says it re-opened the source. **[A's reading]** means only researcher A read it, and the study marks it "not re-fetched". **[unverified]** means nobody in the project opened it.
- **No web source was opened in this session.** The web tools were not needed: every published number below comes through a study report and carries that report's verification status. Pine statements cite the local docs mirror (`scratchpad/docsrc/jabez4jc_pinescriptv6/`), opened in this session and marked **[docs]**.
- **[R3b-Tn]** is a test the R3b role ran in this session. Scripts and raw outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r3b_tools/`. The Wyckoff concepts were already tested by the study on 19+ series, so no new Wyckoff outcome test was run. The R3b tests (profile fidelity, open types) belong to `07_auction_market_theory.md`.
- Line numbers refer to the frozen DOL Engine v2 copy `brief/baseline_v2.pine` (2,448 lines). I spot-checked lines 888-895, 1384-1424, 1579-1582 and 1943-1948 in this session.
- **R10 review:** 2026-11-30. An independent red-team pass applied corrections in place and kept this structure. **[R10]** marks a correction or a check by that pass. Each change and the residual concerns are listed in "Red-team review (R10)" at the end. R10's scripts and outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_wyk_amt_tools/`.

---

## 0. Notation and the knowable-at convention

The notation follows `04_market_structure.md` §0, so that both documents can share one range-box object.
- Bar t has O_t, H_t, L_t, C_t, V_t. τ = `syminfo.mintick`. A_t = Wilder ATR(14). A^f_t = max(A_t, ATR200_t) is the slow-floored ATR, used for width gates (as v2's `atrE`).
- **vr_t** = relative volume. On intraday charts it is V_t ÷ the median volume of the same clock slot over the last 20 sessions. On daily and higher charts it is V_t ÷ SMA20(V)_{t−1}. The study found that raw V/SMA20 is dominated by the intraday volume cycle on ≤ 5m charts [study: wyckoff_sd §1.9]. **[R10] Edge cases:** vr_t = na (never 0 and never ∞) when V_t is na, when the denominator is 0 or na (thin overnight slots, the first 20 sessions, volume-less symbols), or when fewer than 10 of the 20 slot samples exist. Every volume gate then falls back to its price-only form.
- **clv_t** = (C_t − L_t)/(H_t − L_t), the close location value (0.5 when H = L).
- **K@t** means "knowable at the close of bar t", i.e. the bar on which `barstate.isconfirmed` is true. An event labelled at bar i but K@t must not drive a score, signal, alert or drawing before t.
- **Geometry** G = (C − S)/(T − S) is the probability that price touches target T before stop S for a driftless continuous-path model (gambler's ruin). **[R10]** It is a model value, not an empirically calibrated frequency, and it is exact only for a continuous martingale. With a strict trade-through on a tick grid, the effective levels are T + τ and S − τ. For a level within a few ticks, that moves G by up to 1-2 pp (R10 check C10). Every Wyckoff "next move" claim must beat it, and the study's race tests report **excess = (hit − G)_real − (hit − G)_null** against bar-shuffled surrogates.
- **Grades** (task convention): strong = peer-reviewed or large replicated quantitative study; moderate = reproducible statistics with a proper baseline; weak = statistics without a baseline, or small, mixed or non-replicating samples; none = folklore or unfalsifiable.

---

## 1. Scope and role in APEX

**The central finding.** The Wyckoff method is a useful, internally coherent *vocabulary* for describing trading ranges. As a *forecasting* method it has been tested more thoroughly in this project than almost any other school, and it fails:
- After a **spring**, the opposite range edge is taken before the spring low at the geometry rate.
  - Climax-anchored (canonical) ranges, 11 CME series: excess **+0.007 ± 0.032 (n 209)** strict and **+0.018 ± 0.027 (n 301)** loose. BTC 1H: **+0.022 ± 0.040 (n 137)** [study: wyckoff_sd §2.7a].
  - Rolling frozen boxes, 7 datasets and 4 settings: −0.075 to +0.016 [study: wyckoff_sd §2.2].
- **UTAD, SOS and SOW** behave the same way, with signs that flip between settings [study: wyckoff_sd §2.7a].
- **Range edges, spring and upthrust extremes and the 50% automatic-rally level** are reached at random-level rates. More touches do not make an edge a bigger magnet (2 / 3 / 4+ touches: +0.000 / −0.031 / −0.084) [study: wyckoff_sd §2.3].
- **Cause and effect.** Wider or longer ranges do not produce larger moves in ATR units [study: wyckoff_sd §2.5]. No published test of point-and-figure count targets exists [study: wyckoff_sd §1.8].
- **Effort versus result** (volume) adds no measurable information at 5m, 1H or daily [study: wyckoff_sd §2.6, §2.7c-d].

The **one positive finding** is not Wyckoff-specific. It is the minute-scale liquidity-provision reversal, which happens to look like a selling climax and automatic rally. On CME 5m, after a price-only climax bar, the 50% retracement of the leg comes before the extreme is retaken **+6.6 ± 2.5 pp** more often than in nulls. The result survives a time-of-day-stratified null (+6.8 ± 2.5 pp) and is concentrated in thin, off-session hours. It is gone on 1H and reverses into continuation on BTC 1H [study: wyckoff_sd §2.7b, §2.7f]. **[R10]** It is an in-sample result from one CME 5m block of about 3 months (2026-01 → 04). 5m is the only sub-hour timeframe tested, and the off-session split was added after the pooled result was seen. It has not been tested on held-out data (WYK-X2).

**So APEX treats Wyckoff as follows:**
1. **Objective event labels** (level-3 events in the APEX ∞ hierarchy): climax-anchored trading range, SC/BC, AR, ST, spring/UTAD, SOS/SOW. All carry **zero directional or draw weight**. Each shows its measured per-chart rate against geometry.
2. **One learned, timeframe-scoped feature**, the price-only climax bit. It is learned per chart through the calibration ledger, never fixed.
3. **Subtraction in DOL v2.** Neutralise the saturated inducement and sign-unstable coil terms, and fix their birth-value bug.
4. **Never** a claim of accumulation, distribution or composite-operator intent. These are level-5 interpretations.

**Modules fed** (APEX ∞ module numbers; short names as in the sibling documents):
- **AUCTION (M11, Auction Engine).** The Wyckoff range layer: the climax-anchored range state machine, its events, and the honesty ledger rows. It shares the range-box object with STRUCT.
- **STRUCT (M03).** The range box (RB-S, `04_market_structure.md`), the failed-break and acceptance states, and BOS for SOS/SOW.
- **VOL / REG (M09 / M16).** Climax gates use ATR. The thin-hours scoping of the climax feature uses the session clock (M12).
- **CAL (M21).** Ledger rows for each Wyckoff event, and the climax bits CLXREV / CLXEXT under the gated-lift rules.
- **DOL (M17).** Receives only names ("RANGE H / RANGE L") for existing pools, no score change, plus the WYK-1 neutralisation in the density pillar.
- **VIS / ALERT / DIAG (M25 / M24 / M26).** Optional labels and an optional range box, both OFF by default. Event alerts on confirmed bars. The per-chart rate table.

### 1.1 What DOL Engine v2 does today
- **No Wyckoff events.** Bar volume is used only by the 1H profile (978-1015, 1384-1424, 1945-1947, 2250-2287).
- **"Density" proxies inspired by a reference product** (888-895):
  - `coilScore` = (Σ range over `densLen` ÷ range of `densLen` − 2)/4, clamped to [0, 1]. This is an overlap or "coiling" measure.
  - `induceBar` = a wick through the prior 5-bar extreme that closes back inside, i.e. a mini spring or upthrust. `indScore` = min(1, count over `densLen` ÷ 3).
  - Both feed the density pillar at line 683 (`0.25·coil`, `0.15·induce`) and line 687 (`0.30·coil`, `0.20·induce`).
- **The "raid votes reversal" rule** (1579-1582): a pool raid that closes back inside votes for reversal in D (`liqEvt`). This is the Wyckoff/ICT spring reading, hard-coded.
- **Freshness ramp** (668-671): young pools are penalised (0.43 at 5 bars against 0.85 at 100 bars).

The study's verdict on each is in the features below (coil and inducement; spring). `03_liquidity_theory.md` §7.1 drops the `liqEvt` reversal vote: it is replaced by the F18/F19 sweep events and the F28 REACT process, with a zero static prior for every sweep class (study ICT-9). The freshness ramp is handled by 03 F16.

### 1.2 What candles cannot know (applies to every feature below)
- **Who traded.** OHLCV records prices and a total traded quantity. It does not record who bought or sold, whether a trade was initiated by a buyer or a seller, or whether a participant was "informed", "institutional" or "the composite operator".
- **Absorption.** "Heavy volume, small spread" is consistent with passive limit orders absorbing aggressive orders. It is equally consistent with two-sided aggressive trade, a large hedge rebalancing, an option-expiry pin, or a roll. A wick does not prove absorption (APEX ∞ §3: "A price wick does not prove absorption. A volume spike does not prove institutional buying").
- **Intent.** A spring is a price path: below support, then back inside. That path is what a stop cascade followed by liquidity provision looks like, and it is also what random noise around a level looks like. The study measured the path's consequence and found geometry.
- **Volume quality** differs by asset class (section 5). FX spot volume is broker tick volume. Crypto volume comes from one venue. Cash indices and many CFDs have no volume.
- **Outcome-defined labels.** "Accumulation" and "reaccumulation" are defined by what happens *after* the range (markup). Before the break they are unknowable. After it, they are hindsight.

---

## 2. Classification table

E = established market mechanics or exchange documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested or unsupported by tests. Where a concept has both a descriptive definition and a predictive claim, the letter grades the **predictive claim APEX would rely on**; the note gives the descriptive status.

| Concept | E/A/D/C | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Trading range (TR), creek/ice | D (definition); A for "rectangle-conditioned returns differ in shape" | moderate (descriptive); none (direction) | yes (frozen box or climax-anchored) | Range edges are pools at random-level reach; the box is shared with STRUCT |
| Phases A-E | D / C | none | no (provisional until markup) | Phase labels need the outcome to be certain; EXCLUDE |
| Preliminary support / supply (PS/PSY) | D | none | proxy | Folded into the climax run; no separate event |
| Selling / buying climax (SC/BC) | A for the mechanism (the minute-scale reversal literature, which studies larger shocks); D for this 2-ATR bar rule; C as a 1H+ reversal | moderate at 5m, in-sample only (one 3-month block, unreplicated) [R10]; none/opposite at 1H+ | yes (price-only) | +6.6 ± 2.5 pp at 5m (thin hours); continuation on BTC 1H |
| Automatic rally / reaction (AR) | D | weak | yes | Defines the range top. AR → retest through the climax extreme: +4.5 to +5.4 pp on CME 5m only (pooled CME 1H + 5m: +3.4 to +3.7) [R10] |
| Secondary test (ST) | D / C | weak (contradicted at 5m) | yes | "ST holds above SC" contradicted on CME 5m |
| Spring / shakeout | C | moderate evidence of **no** edge | yes | Excess +0.007 to +0.022 (canonical); never a reversal vote |
| Upthrust / UTAD | C | moderate evidence of no edge | yes | −0.049 to +0.079, sign flips |
| Test (low-volume retest) | C | none-weak | proxy | v2 `tests` count carries no reach information |
| Sign of strength / weakness (SOS/SOW, JAC) | C | weak (sign flips) | yes | Same object as a range-edge BOS with displacement |
| LPS / LPSY, BUEC (backup) | C | moderate evidence of no edge | yes | Throwback at random-level rate (0.870 vs 0.872) |
| Accumulation / distribution (schematic) | C (as a claim about participants); D (as a schematic) | none | no (only the anchor direction is calculable) | Never claim it; label "range after decline / advance" |
| Reaccumulation / redistribution | D / C | none | proxy (range in a prior trend) | Resolution side ≈ trend-break question (STRUCT STR-X4) |
| Composite operator | D (interpretive stance) | none (unfalsifiable) | no | Level-5 interpretation; never displayed as fact |
| Cause and effect (P&F horizontal count) | C | none (no published count test) | partial (count line subjective) | EXCLUDE |
| Range measured move | C | moderate evidence of geometry | yes | MM-first 0.571 vs geometry 0.565 |
| Effort vs result / VSA bars | A (volume-return literature, conflicting sign); C for bar rules | strong (stylised facts), none (bar rules) | proxy (volume unsigned) | No information at 5m/1H/daily in two independent tests |
| Weis waves / shortening of the thrust | D | none (descriptive) | yes (zigzag + volume) | Overlaps momentum deceleration |
| Partial rise / partial decline | C | weak (Bulkowski without baseline) | yes | Bulkowski's 57-91% rates are mostly geometry (0.71-0.81) [R10: range was 74-91%, which omitted 57%] |
| Coil / range-bound "density" before a pool (v2) | C | moderate evidence of no effect | yes | Sign-unstable, ≤ 1.6 pp |
| Inducement sweeps before a pool (v2) | C | moderate (saturated: a constant) | yes | ≥ 2/3 on 86-98% of bars |
| Supply/demand zones and odds enhancers (Seiden school) | C | moderate evidence of no reach effect | yes | Departure strength, base length and freshness do not change reach |

---

## 3. Features

### Climax-anchored trading range (with creek and ice)
- **Classification:** D (definition); A for Lo-Mamaysky-Wang's "rectangle-conditioned return distributions differ in shape" (strong for shape, not for direction); evidence grade for any directional use: none. APEX ∞ output level: L3 (objectively defined event).
- **Definition:** A trading range (TR) is where "the previous trend has been halted and there is relative equilibrium between supply and demand" (Wyckoff Analytics, Pruden/Fraser school [A's reading]). In accumulation it is bounded by the selling-climax low (plus ST lows) and the automatic-rally high. The top is the "creek". Distribution mirrors this, and its support is the "ice". The canonical construction anchors the box on a climax and the reaction that follows it, not on arbitrary rolling extremes.
- **Market mechanism:** In the liquidity-provision reading (Grossman-Miller), a climax is a burst of one-sided aggressive trade that exhausts the available liquidity on the other side. Stop-loss and forced orders plausibly contribute, but OHLCV cannot show them [R10: was "typically stop-loss and forced orders", stated as fact]. Liquidity providers then take the other side. Price rebounds (AR) until the flow balances, and two-sided trade continues inside the box. The likely counterparties are liquidity providers, short-horizon mean-reversion traders and hedgers. Who they actually are, and whether any of them is "smart money", is unknowable from bars (§1.2).
- **Mathematical implementation:** A state machine on confirmed bars, O(1) per bar. Defaults come from the climax-anchored detector the study reconstructed from the MIT-licensed `tianyaphoto/wyckoff` parameters; no code was copied [study: wyckoff_sd §1.1]. All thresholds are in ATR units.
  1. **IDLE → CLIMAX** at bar i, if:
     - prior downtrend: C_i < SMA50_i;
     - new 20-bar low: L_i < min(L_{i−20..i−1});
     - range H_i − L_i ≥ 2.0·A_{i−1};
     - when volume gating is on and the symbol has volume: vr_i ≥ 2.5.
     Set X = L_i. **K@i.** A buying climax (BC) mirrors this.
  2. **Climax extension.** Within 10 bars, before any rebound of ≥ 2.0·A, a lower low moves X. **K@** that bar.
  3. **AR.** A rebound with max(H) − X ≥ 2.0·A within 10 bars of the climax. Let Y be the rebound high. The AR is confirmed on the first close ≤ Y − 1.0·A, so it is **K@** that close. Abandon if there is no AR within 30 bars, or if a lower low prints after the rebound.
  4. **RANGE** = [X, Y]. It is valid only if 2.0·A^f ≤ Y − X ≤ 8.0·A^f; taller ranges are trends. The range is "confirmed" 15 bars after the AR confirmation.
  5. **Phase-A extension** (from published detectors [study: wyckoff_sd §1.1, B2]). Before the first ST, a swing beyond Y moves Y up ("AR+"); it is not an upthrust. Re-check the 8·A^f cap after each extension.
  6. **Failure.** Three consecutive closes more than 1.5·A outside the box; or 300 bars; or a run of 5·A^f beyond an edge. Then a 15-bar cooldown.
  - **Creek** = Y (accumulation) and **ice** = X (distribution). These are names only.
  - Parameters: rebound 2.0·A, reclaim 1.0·A, climax range 2.0·A, vr 2.5, width 2-8·A^f, confirmation 15 bars, lifetime 300 bars. Justification: they are the convergent values of four published detectors [study: wyckoff_sd §1.1-1.2]. **None was tuned on outcomes**, and the study ran a loose variant (vr 1.5, range 1.5·A) with the same null.
  - **Alternative (shared):** STRUCT's swing-bounded box RB-S (`04_market_structure.md`). It is the Lo-Mamaysky-Wang-style rectangle, used when no climax anchors the range. The two boxes must not both create pools: one range object per price region.
- **Required data:** OHLC. Volume is optional, for the classic volume gate.
- **Pine v6 availability:** About 15 `var` scalars. `ta.sma`, `ta.lowest` and `ta.highest` must be called at global scope. No `request.*` call and no loops. Feasible; cost negligible. A function cannot reassign global `var` scalars, so the state lives in globals updated at the call site or in a UDT [study: wyckoff_sd §5, Pine constraint].
- **Proxy limitations:** The box is a geometric object. It does not show that "equilibrium between supply and demand" was reached; it shows that price stopped trending for a while. Without volume the detector degrades to a price-only climax. The study ran both forms and found the same null.
- **Useful when:** labelling ranges for traders who think in Wyckoff terms; naming existing range-edge pools "RANGE H / RANGE L"; as the frame for the event honesty ledger.
- **Fails when:** in strong trends (no valid box; the 8·A^f cap rejects it); in gap-driven markets (the climax bar is often a gap); on coarse-tick symbols where 2·A is a few ticks; around contract rolls (a false climax). Range edges are not stronger magnets than random levels.
- **Validation experiment:** WYK-X0 (mechanics, no outcome). Detector event rates per 1,000 bars, median duration, the share of ranges abandoned, and the lag from climax to AR confirmation, per timeframe and asset class. Pass: rates are non-degenerate (≥ 1 confirmed range per 2,000 bars and ≤ 1 per 50 bars on each timeframe), and a Pine reimplementation matches the Python reference event-for-event on a fixed fixture (100% of event bars). Directional use: WYK-X1 below.
- **Existing evidence:**
  - Range edges at range birth are reached at random-level rates: high +0.001 ± 0.019, low −0.012 ± 0.020 (n 479, N = 30) [study: wyckoff_sd §2.3].
  - `quant_regime` independently finds that ranges do not raise P(both sides raided) [study: wyckoff_sd §2.3].
  - Lo, Mamaysky & Wang (2000): RTOP n 1,482 / RBOT 1,616 (NYSE/AMEX), with KS p-values 0.002 / 0.000 for conditional-vs-unconditional return distributions [A's reading of the table; the paper itself study-verified].
  - Bulkowski rectangles: upward breakout 59% (bottoms) / 63% (tops); throwback 64-66%; no random baseline [study-verified].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (off by default) as the frame of the Wyckoff layer (WYK-4), with zero score weight. Redundancy: the box is the same price region as STRUCT's range box and as 03 F06 range-edge pools. Implement one range object, owned by STRUCT, which the AUCTION layer annotates.
- **Sources:** study: wyckoff_sd §1.1, §2.3, §2.7a; Lo, Mamaysky & Wang (2000), *J. Finance* 55(4) [study-verified listing]; Bulkowski, thepatternsite.com rectangle pages [study-verified]; `tianyaphoto/wyckoff` (MIT; parameters only) [study-verified]; `04_market_structure.md` (RB-S).

### Phases A-E
- **Classification:** D / C; evidence grade: none. APEX ∞ level: L5 if displayed as a phase "now".
- **Definition:** A = stopping action (PS, SC, AR, ST). B = building the cause (repeated STs, upthrust-like actions). C = the test (spring, or a higher-low test). D = SOS/LPS ("during Phase D, the price will move at least to the top of the TR"). E = markup [A's reading of Wyckoff Analytics].
- **Market mechanism:** A narrative of how stronger hands are said to absorb supply. Nothing observable separates phase B from phase C until a spring prints. Nothing separates a phase-C spring from a failed range until phase D.
- **Mathematical implementation:** Event-sequence labelling is possible: phase A ends at AR confirmation, B is the time before the first spring, C runs from spring to SOS. But each label is provisional: a "phase C spring" becomes a "breakdown" if price continues lower. A correct phase is K@ the markup or markdown bar (the SOS/SOW close) at the earliest, which is after the fact. No default.
- **Required data:** OHLC (+ volume for the classic reading).
- **Pine v6 availability:** Feasible as a label string. Not recommended.
- **Proxy limitations:** A phase is defined by its outcome. Displaying "Phase C" live implies a forecast that the evidence does not support.
- **Useful when:** retrospective education only.
- **Fails when:** displayed live: it misleads, and it repaints semantically when the label changes.
- **Validation experiment:** none proposed. The components (spring, SOS) are tested in WYK-X1 and WYK-X5.
- **Existing evidence:** MQL5 article 22628: "full phase detection … requires subjective judgment that is difficult to codify reliably" [study: wyckoff_sd W14, A's reading via search summary]. The study rejected phase labelling [study: wyckoff_sd §4, rejected table].
- **APEX recommendation:** **EXCLUDE.** Show events, not phases. Redundancy: none.
- **Sources:** study: wyckoff_sd §1.1, W14, §4.

### Preliminary support and preliminary supply (PS / PSY)
- **Classification:** D; evidence grade: none.
- **Definition:** PS is "the first substantial buying after a prolonged decline", which precedes the selling climax. PSY mirrors it for distribution.
- **Market mechanism:** Early liquidity provision into a falling market.
- **Mathematical implementation:** There is no unique rule. The closest objective form is the first of several large-range bars in the climax *run*, as WillyAlgoTrader scores the whole run rather than one bar [study: wyckoff_sd §1.2]. Any PS would be K@ the climax bar at the earliest, because it is identified only once the climax prints.
- **Required data:** OHLC (+ volume).
- **Pine v6 availability:** Feasible; adds nothing.
- **Proxy limitations:** It can only be identified retrospectively, relative to a later climax.
- **Useful when:** never as a live event.
- **Fails when:** live.
- **Validation experiment:** none.
- **Existing evidence:** none published.
- **APEX recommendation:** **EXCLUDE.** It is folded into the climax run. Redundancy: SC/BC.
- **Sources:** study: wyckoff_sd §1.2.

### Selling climax and buying climax (price-only climax bar)
- **Classification:** A for the mechanism. The minute-scale reversal literature is strong, but it studies larger shocks: statistically extreme drift bursts, and hourly moves > 4% at 8× normal volatility. The project's bar rule (a 2-ATR bar at a new 20-bar extreme) is a much milder event, so the literature supports the mechanism and is *consistent with* the rule; it does not replicate the rule [R10: was "replicated in project data"]. D/A for the rule itself at 5m: moderate, but in-sample only (one CME block of about 3 months, n 359, null-controlled, not yet held out). 5m is the only sub-hour timeframe tested, so "≤ 5m" is an extrapolation [R10]. C as a reversal rule at 1H and above, with grade none (or the opposite sign). APEX ∞ level: L3 event; any directional use is L4 and learned.
- **Definition:** SC: "widening spread and selling pressure usually climaxes, as heavy or panicky selling by the public is being absorbed … Often price will close well off the low" [A's reading of Wyckoff Analytics]. BC mirrors it. APEX uses a **price-only** bar definition, because volume does not change the effect (below).
- **Market mechanism:**
  - A one-sided burst consumes resting liquidity. Prices overshoot. Liquidity providers then earn a premium for absorbing the imbalance (Grossman-Miller; Nagel 2012). The premium is largest when liquidity is scarce, so partial reversals should be strongest in thin hours.
  - The drift-burst literature documents the minute-scale form: about 71% of 5-minute bursts are reversals, partial and not full (ES: −37.39 bps in 5 minutes, then +8.01 bps over the next 55 minutes, a 21% retrace) (Christensen, Oomen & Renò) [study-verified, full text].
  - Extreme 60-minute moves revert partly within the next hour and not after it (Zawadowski, Andor & Kertész 2006) [study-verified, full text].
  - Above a few hours, markets trend (Safari & Schmidhuber 2025) [study-verified].
  - In this reading, liquidity providers take the other side and forced or stopped-out traders initiate. OHLCV shows neither side [R10: was stated as fact].
- **Mathematical implementation:**
  - `SC_t` = L_t < min(L_{t−20..t−1}) **and** H_t − L_t ≥ 2.0·A_{t−1} **and** clv_t ≥ 0.5. **K@t.**
  - `BC_t` = H_t > max(H_{t−20..t−1}) **and** H_t − L_t ≥ 2.0·A_{t−1} **and** clv_t ≤ 0.5. **K@t.**
  - Leg reference: legH = max(H_{t−20..t}) (SC) or legL = min(L_{t−20..t}) (BC).
  - Reversal objective: AR50 = L_t + 0.5·(legH − L_t) for an SC; the mirror for a BC.
  - Measured outcome: a race over K = 30 bars. AR50 traded through first counts as a reversal; a strict trade-through of L_t counts as continuation. The study code uses a strict trade-through (`h > ar50`) for AR50 too, not a touch. A bar that crosses both levels, or a race left undecided after K bars, is dropped. Events whose close is already at or beyond AR50 are skipped [R10, checked in `wyckoff_b2_tools/climax_tod.py`].
  - **Edge cases [R10]:** require A_{t−1} > 0 and H_t − L_t ≥ 2τ. On a flat history ATR is 0, so "range ≥ 2·A" would hold for any bar. The first 20 bars and the first 14 bars of ATR are na, so no event fires. The study ran on log prices; on a linear chart, ATR-scaled thresholds are equivalent to first order.
  - Ledger bits (from WYK-3), active for 10 bars after the climax:
    - `CLXREV` = a candidate pool on the reversal side whose near edge lies between C and AR50 + 0.5·A;
    - `CLXEXT` = a pool on the continuation side within 1·A beyond the climax extreme.
    - Each bit has a zero prior and is gated by the ledger rule (|z| ≥ 2, n ≥ 100, bound ±15%). [R10] That gate is re-tested on every bar across 16-25 bits; see the gate caveats in `07_auction_market_theory.md` §4 (hysteresis or a sequential bound, a family-wise threshold).
  - Optional session flag `cxOff` = the climax bar lies outside the instrument's main session (M12). It scopes the bit to thin hours, where the effect lives.
  - Defaults (20 bars, 2.0·A, clv 0.5) are the study's pre-declared values [study: wyckoff_sd §2.7b]; none was tuned.
- **Required data:** OHLC. Session times (exchange time zone) for the optional thin-hours split.
- **Pine v6 availability:** `ta.lowest`, `ta.highest` and `ta.atr` at global scope, plus four `var` state variables. Feasible; negligible cost.
- **Proxy limitations:** The bar does not show panic, absorption or who provided liquidity. The classic volume confirmation is not needed: low-effort climaxes revert at least as much as high-effort ones. A bar of ≥ 2 ATR on an intraday chart is often a news print, so the event-variance flag (`09_volatility.md`) should be shown with it.
- **Useful when:** 5m charts on liquid CME futures, especially overnight (n 231, +9.2 ± 3.1 pp), as a *learned* reversal-side bit in the ledger. The 08:30-09:30 ET bucket (+15.4 ± 9.2 pp) has n 26 and is not significant (1.7σ). It also contains the scheduled 08:30 ET US data releases, which "Fails when" below excludes, so it is not a usable scope [R10].
- **Fails when:**
  - 1H charts on CME futures (null);
  - BTC 1H (continuation);
  - daily (n too small: 38);
  - the RTH session, both the 09:30-10:00 open (−2.6 pp) and 10:00-16:00 (−1.8 pp) on 5m [study: wyckoff_sd §2.7f];
  - scheduled-event spikes (an information shock, not a liquidity shock).
- **Validation experiment:** WYK-X2.
  - H1: on ≤ 5m index-futures data **not used by the study** (NQ 1m 2022-12 → 2025-12, resampled to 5m; the study's 5m set was CME 2026-01 → 04), selling climaxes reach AR50 before retaking the low more often than geometry plus a time-of-day-stratified null.
  - Outcome: the race above, K = 30 bars.
  - Baseline: a bar-tuple permutation within the same New York clock slot (6 surrogates).
  - Metric: excess (pp); cluster SE by day.
  - Test: one-sided z, together with the predeclared sign test across years.
  - Pass: excess ≥ +3 pp with a 95% CI excluding 0, overall and in the off-session bucket. And on the same NQ data resampled to 1H, excess ≤ +1 pp (scope check). A positive 1H result would contradict the scoping and block promotion to a fixed rule.
  - **[R10] Notes.**
    - The 1H scope check is not fully held out: A's NQ 1H set covered 2024-26, and B's CME 1H covered 2025-03 → 2026-04, which overlaps NQ 2024-25.
    - Power: the study's CME 5m block gave 54 decided NQ selling climaxes in about 3 months (`out_climax_tod.txt`). Three years of NQ should give roughly 600, so SE ≈ √(0.22/600) ≈ 0.02, which is adequate for a +3 pp threshold. The off-session bucket will be about two thirds of that.
    - R10 deliberately did **not** run this test, to keep the hold-out unused for the pre-registered run.
- **Existing evidence:**
  - CME 5m, 6 instruments: SC +0.066 ± 0.025 (n 359; positive on all six: ES +0.06, NQ +0.09, GC +0.02, RTY +0.13, YM +0.08, CL +0.07 after the null). BC +0.041 ± 0.032 (n 221) [study: wyckoff_sd §2.7b].
  - Time-of-day-stratified null: SC +0.068 ± 0.025, BC +0.038 ± 0.032 [study: wyckoff_sd §2.7f].
  - SC by ET bucket (hit − geometry, no null): overnight +0.092 ± 0.031 (n 231); 08:30-09:30 +0.154 ± 0.092 (n 26); 09:30-10:00 −0.026 ± 0.068 (n 48); 10:00-16:00 −0.018 ± 0.064 (n 54) [study: wyckoff_sd §2.7f].
  - CME 1H: SC −0.026 ± 0.032 (n 219), BC +0.034 ± 0.041 (n 130). BTC 1H: SC −0.035 ± 0.022 (n 443), BC −0.065 ± 0.028 (n 287) [study: wyckoff_sd §2.7b].
  - Volume split on CME 5m SC: vr ≥ 2.5 +0.048 ± 0.026 (n 239); 1-2.5 +0.074 ± 0.042 (n 98); < 1 +0.197 ± 0.082 (n 22) [study: wyckoff_sd §2.7c].
  - The CME 5m set covers 3 months (2026-01 → 04). The pooled SE is the honest one; per-instrument stratified nulls vary from −0.04 to +0.03 [study: wyckoff_sd §2.7f caveat].
- **APEX recommendation:** **RESEARCH-ONLY** until WYK-X2 passes on held-out data. Then **INCLUDE-OPTIONAL** as two gated ledger bits (CLXREV, CLXEXT) with zero prior, never a fixed weight. An optional tiny `SC`/`BC` label stays OFF by default. Redundancy:
  - it overlaps the "abnormal move" flag (`09_volatility.md`) and the "post-sweep two-sided volatility burst" (03 F20);
  - it overlaps the STRUCT exhaustion entry (`04_market_structure.md`, which cites the same study number);
  - one climax detector should feed all of them, and the bit must not be added to a separate exhaustion vote.
- **Sources:** study: wyckoff_sd §1.2, §2.7b-c, §2.7f, W8, W9, W24, W29; Christensen, Oomen & Renò, "The drift burst hypothesis", *J. Econometrics*, arXiv 2601.08974 [study-verified]; Zawadowski, Andor & Kertész (2006), *Quantitative Finance*, arXiv cond-mat/0406696 [study-verified]; Nagel (2012), *RFS* 25(7) [study-verified]; Safari & Schmidhuber (2025), arXiv 2501.16772 [study-verified].

### Automatic rally / automatic reaction (AR)
- **Classification:** D; evidence grade: weak (one timeframe, one data block). APEX ∞ level: L3.
- **Definition:** The rebound after selling pressure dries up. Its high defines the top of the trading range (the mirror holds for distribution).
- **Market mechanism:** Short covering plus liquidity providers unwinding inventory into the rebound.
- **Mathematical implementation:** As in the range state machine, step 3: a rebound ≥ 2.0·A within 10 bars of the climax, confirmed by a close 1.0·A back from the rebound extreme. **K@** that close. The study's AR race runs from the AR confirmation close: the climax extreme traded through (target) versus the AR extreme traded through (stop), geometry baseline, K = 30.
- **Required data:** OHLC.
- **Pine v6 availability:** Part of the range state machine. Feasible.
- **Proxy limitations:** The rebound size is set in ATR, so the AR is partly a definition of the box rather than an event.
- **Useful when:** constructing the box; as a ledger row. On CME 5m, the AR is followed by a retest through the climax extreme slightly more often than geometry.
- **Fails when:** on 1H and BTC (null).
- **Validation experiment:** WYK-X3. Same race on NQ 5m 2022-25 (held out), with nulls as WYK-X2. Pass: excess ≥ +3 pp with CI excluding 0. Otherwise the row stays descriptive.
- **Existing evidence:**
  - AR race: +0.034 ± 0.016 (n 831) strict, +0.037 ± 0.014 (n 1,197) loose; BTC 1H −0.010 ± 0.017 (n 797).
  - By timeframe: 5m +0.054 ± 0.020 (n 555) strict and +0.045 ± 0.016 (n 853) loose; 1H −0.005 ± 0.028 strict [study: wyckoff_sd §2.7a].
- **APEX recommendation:** **INCLUDE-OPTIONAL** as a box-construction step and an honesty-ledger row, with zero weight. Redundancy: the AR → retest race is the same price process as the climax partial reversal followed by a retest; count it once, inside the climax bits.
- **Sources:** study: wyckoff_sd §1.2, §2.7a.

### Secondary test (ST)
- **Classification:** D / C; evidence grade: weak, and the classic reading is contradicted at 5m. APEX ∞ level: L3.
- **Definition:** Price revisits the SC area on "significantly diminished" volume and spread, "generally stopping at or above the same price level as the SC". "If the ST goes lower than that of the SC, one can anticipate either new lows or prolonged consolidation" [A's reading of Wyckoff Analytics].
- **Market mechanism:** A re-test of whether supply is exhausted. Stops below the SC low are an obvious pool (the ICT reading).
- **Mathematical implementation:** A confirmed swing low (pivot length p, the engine's `pl`) inside the 30% of the box nearest the climax edge: (L_pivot − X)/(Y − X) ≤ 0.30. **K@** the pivot confirmation bar (pivot bar + p). Up to 3 per range [study: wyckoff_sd §1.1, published-detector rules]. Volume class (optional): vr at the pivot bar in words ("light" ≤ 0.8, "heavy" ≥ 1.5).
- **Required data:** OHLC (+ volume).
- **Pine v6 availability:** Reuses the STRUCT pivots; no new `ta.*` call. Feasible.
- **Proxy limitations:** "Diminished volume" needs time-of-day normalisation intraday. Volume does not modulate outcomes anyway.
- **Useful when:** gating spring labels (a spring counts only after ≥ 1 ST, so phase-B shakeouts are not labelled springs).
- **Fails when:** read as "support will hold". On CME 5m the climax extreme is traded through before the AR extreme about 5 pp more often than geometry [study: wyckoff_sd §1.3].
- **Validation experiment:** covered by WYK-X3 (the same race measured from ST confirmation is a secondary outcome).
- **Existing evidence:** CME 5m: the classic "ST holds" reading is contradicted; the ICT reading "the stops under the SC are a draw" is mildly supported on 5m, not on 1H or BTC [study: wyckoff_sd §1.3, §2.7a].
- **APEX recommendation:** **INCLUDE-OPTIONAL** only as an internal gate for spring/UTAD labelling (input `wykNeedST`, default true). No label of its own by default. Redundancy: the ST low is a swing pool already in LIQ (03 F04).
- **Sources:** study: wyckoff_sd §1.1, §1.3.

### Spring and shakeout
- **Classification:** C; evidence grade: moderate evidence of **no** edge (two independent implementations, three detector families, 19 series, null-controlled). APEX ∞ level: L3 for the event; any "bear trap" or "accumulation" wording is L5 and is forbidden.
- **Definition:** "A price move below the support level of the TR … that quickly reverses and moves back into the TR … a bear trap" [A's reading of Wyckoff Analytics]. It is not required: schematic #2 has none. Evans' types (via Fraser):
  - #1 / terminal shakeout: a wholesale break on much larger volume;
  - #2: deeper, with some volume expansion;
  - #3: a modest penetration on light volume.
  **The type numbers are inverted between sources.** FibAlgo labels Type 1 as low volume and Type 3 as high volume. So APEX labels by words, never by number [study: wyckoff_sd §1.4].
- **Market mechanism:**
  - Stop-loss orders cluster just beyond levels and take-profits at them (Osler 2003, about 9,700 orders). Crossing a stop cluster produces a cascade of extra movement for 15 minutes to 2 hours (Osler 2005). S/R levels coincide with peaks in book depth (Kavajecz & Odders-White 2004) [study-verified via academic_sr].
  - A sweep therefore releases stops *in the sweep direction*: continuation and reversal are both mechanically plausible.
  - Who is on the other side of the stop orders is unknown: liquidity providers, breakout sellers, hedgers.
- **Mathematical implementation:** Range state RANGE (confirmed), and at least one ST if `wykNeedST`:
  - Penetration at bar t: L_t < X, with depth d = (X − L_t)/A^f ≤ 1.5.
  - Reclaim: the first close C_s > X with s ∈ [t, t + 3]. **K@s.** Draw the label at bar t, but emit the alert and ledger record at s.
  - Re-arm only after a close ≥ X + 1.0·A.
  - Volume words (optional; only if volume exists): vr_t ≤ 0.8 → "light vol"; vr_t ≥ 1.5 → "heavy vol"; vr_t ≥ 2.5 → tag "BREAK (heavy vol)" instead of SPRING, following the SRFX rule that a climax-volume break is a failed pattern [study: wyckoff_sd §1.1].
  - Close-based variant ("bust", Bulkowski): a *close* below X, then a close back inside within 3 bars. **K@** the reclaim close.
  - Honesty-ledger record at s: target = Y (strict trade-through), stop = min(L_{t..s}) (strict trade-through), p0 = (C_s − stop)/(Y − stop). Resolve on confirmed bars. A bar crossing both levels is dropped; after H = 30 bars the record is dropped. Store n, wins and Σp0, and display "opposite edge first r% vs g% geometry (n)", greyed below n = 20.
- **Required data:** OHLC. Volume is optional, for the words only.
- **Pine v6 availability:** Part of the range state machine. The ledger holds ≤ 20 open records in a `var array<UDT>`, and resolving them is a loop over ≤ 20 records per bar. It must be separate from the DOL ledger arrays: the study found that reusing v2's `f_book` with a new group index would index past its 5-element arrays (1470-1476) [study: wyckoff_sd §3]. Feasible.
- **Proxy limitations:** It cannot show that the participants who bought the spring were "strong hands". The path is identical to noise around a level.
- **Useful when:** as a labelled event with its measured per-chart rate: the honest version of what competitors paint as "SPRING ✓"; as the trigger for a confirmed-reclaim alert in the liquidity lifecycle (Swept → Reclaimed).
- **Fails when:** used as a reversal vote or a target bonus; in trends (no valid box); in Phase B (without the ST gate).
- **Validation experiment:** WYK-X1.
  - H0 (expected): on held-out data, spring → opposite edge first has zero excess over geometry plus bar-shuffled nulls.
  - Sample: NQ 1m 2022-12 → 2023-12 resampled to 5m/15m/1H (outside the study's NQ 1H 2024-26 window), plus BTC 1H 2023-25 split as a later block. [R10] The study's BTC 1H set covered 2017-25 (70,273 bars), so the BTC block is a re-test of seen data, not a hold-out. A held-out crypto sample needs post-2025 BTC data or a second coin. Pre-declared detectors: canonical strict, canonical loose, and RB-S box. Horizon K = 30 bars.
  - Metric: excess; cluster SE by range.
  - Pass (for any positive use): excess ≥ +3 pp, CI excluding 0, in ≥ 2 asset classes and ≥ 2 timeframes out of sample, with the same sign in the mirror event (UTAD). Equivalence check for the label-only design: |excess| < 3 pp (TOST at α = 0.05).
  - **[R10] Power of the equivalence check.** With SE ≈ √(0.22/n), and about 8% more for the null's variance, TOST at ±3 pp passes only when n ≥ about 660-770 decided events, even if the true excess is exactly 0. 80% power needs about 2,100-2,400 (R10 check C7). The study's pooled cells held 76-301 springs. The declared sample (one NQ year plus BTC 2023-25) will very likely give a non-significant TOST under a true null, so that outcome must **not** be read as evidence for an edge. The label-only, zero-weight design is the default whatever the TOST result; only the positive-use rule needs a pass.
- **Existing evidence:**
  - Canonical: strict +0.007 ± 0.032 (n 209; hit 0.292 vs geometry 0.286); loose +0.018 ± 0.027 (n 301); BTC 1H +0.022 ± 0.040 (n 137) [study: wyckoff_sd §2.7a].
  - Rolling frozen box, 7 datasets: +0.016 ± 0.039 (n 143), −0.044 ± 0.041 (n 132), −0.075 ± 0.054 (n 76), −0.013 ± 0.040 (n 138) [study: wyckoff_sd §2.2].
  - Close-based: −0.048 to +0.010 [study: wyckoff_sd §2.2].
  - Spring lows are retaken at random-level rates (+0.018 ± 0.033 / −0.026 ± 0.034) [study: wyckoff_sd §2.2].
  - After a spring, *both* sides are reached more often than an unconditional random level (+0.025 to +0.054), because volatility expands after the event. Only the race measures direction [study: wyckoff_sd §2.7a].
  - Related rules with their own tests:
    - Turtle Soup excess −0.129 to +0.082, never reliably positive [study: bias_dol §2.3];
    - failed range breakout → opposite edge at geometry: 1H +1.8 ± 0.8 pp (n 3,198), 5m −1.7 ± 0.8 pp (n 3,065) [study: price_action B3];
    - REJECT (close back inside) raids lean slightly toward continuation: +1.5 ± 0.7 pp (n 5,899) [study: ict_liq B7].
  - Practitioner "spring win rates" ("about 72%"; 22/32 = 68.8% on one EURUSD sample) have no method and no baseline: grade none [study: wyckoff_sd W26].
  - **[R10] What "no edge" means here.** Each canonical cell's 95% CI spans about ±5.5-8 pp, and the cells share data. So the evidence rules out the large edges that practitioners claim (a 20-40 pp "spring win rate" above geometry). It does not rule out a small edge of 2-4 pp in either direction. That is why the label carries zero weight and why WYK-X1 needs a large n.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (Wyckoff layer, off by default) as a labelled event with its honesty rate, and as an alert. **Never** a reversal vote, target bonus or setup trigger on its own. v2's `liqEvt` reversal vote is dropped (03 §7.1; F18/F19 events with a zero static prior, study ICT-9). Redundancy:
  - a spring is the same object as a sweep-and-reclaim of a range-low pool (03 F19, class "sweep and reclaim") and a failed breakdown of the range box (04);
  - use one lifecycle record; the Wyckoff layer only adds the name and the range context.
- **Sources:** study: wyckoff_sd §1.4, §2.2, §2.7a, W15, W22, W26, W30; study: bias_dol §2.3; study: price_action B3; study: ict_liq B7; Osler (2003) *J. Finance* 58(5), Osler (2005) *JIMF* 24(2), Kavajecz & Odders-White (2004) *RFS* 17(4) [study-verified]; Fraser/Evans spring types (financial-spread-betting.com) [A's reading].

### Upthrust and upthrust after distribution (UT / UTAD)
- **Classification:** C; evidence grade: moderate evidence of no edge (the sign flips). APEX ∞ level: L3 event.
- **Definition:** The mirror of the spring at the range top. A UTAD is an upthrust late in a distribution range, for example a UT that exceeds a previous UT high (FibAlgo) [study: wyckoff_sd §1.4].
- **Market mechanism:** As for the spring, mirrored: buy stops above the range top are released, then supply returns.
- **Mathematical implementation:** The spring rules mirrored on Y (range top), with depth (H_t − Y)/A^f ≤ 1.5 and a close back inside within 3 bars. **K@** the reclaim close. UTAD = a UT in a BC-anchored range whose high exceeds the highest earlier UT high of that range. Ledger: target X (range low), stop = the UT high.
- **Required data:** OHLC (+ volume words).
- **Pine v6 availability:** Feasible (shared state machine).
- **Proxy limitations:** As for the spring.
- **Useful when:** labelled event with its honesty rate.
- **Fails when:** used as a reversal vote.
- **Validation experiment:** WYK-X1 (mirror event; same pass rule).
- **Existing evidence:**
  - Canonical: −0.024 ± 0.038 (n 149), −0.049 ± 0.032 (n 210), BTC +0.079 ± 0.044 (n 115) [study: wyckoff_sd §2.7a].
  - Rolling box: +0.037 / −0.002 / −0.034 / +0.008 [study: wyckoff_sd §2.2].
  - The close-based upthrust (`upthr_cl`) is the only cell positive in all four settings: +0.090 to +0.163. But the settings share data, the per-dataset signs are mixed (S&P −0.14, n 7; NASDAQ +0.32, n 6; NQ +0.25, n 15) and the mirror `spring_cl` is negative. The study grades it a weak per-chart hypothesis [study: wyckoff_sd §2.2].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (Wyckoff layer, labels + honesty rate), zero weight. Redundancy: sweep-and-reclaim of a range-high pool (03 F19); failed breakout of the range box (04).
- **Sources:** study: wyckoff_sd §1.4, §2.2, §2.7a.

### Test (low-volume retest of a spring or of supply)
- **Classification:** C; evidence grade: none to weak. APEX ∞ level: L3.
- **Definition:** After a spring, a retest of the spring area on lower volume and spread that holds above the spring low. More generally, "testing" means a return to a level that does not break it.
- **Market mechanism:** A probe of remaining supply.
- **Mathematical implementation:** v2's `test` is a bar within `testATR`·A (0.30) of a pool that does not take it, at least 3 bars after the previous test (650-656), counted into the pool magnitude (`0.35·min(tests, 6)`, line 682). A Wyckoff-specific test is a confirmed swing low (pivot p) within 0.5·A above the spring low, after the spring reclaim and before the SOS, with vr at the pivot ≤ 0.8 if volume exists. **K@** pivot + p.
- **Required data:** OHLC (+ volume).
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** "Lower volume" is unsigned, and volume does not modulate outcomes.
- **Useful when:** descriptive annotation only.
- **Fails when:** used to raise a level's strength.
- **Validation experiment:** none new. The pool-level "tests" effect belongs to the liquidity ledger (03 F15).
- **Existing evidence:** tests 0/1/2/≥3 → −0.010 / −0.011 / +0.003 / +0.027 (A); siblings replicate ≈ 0 (`ict_liq.final.md` T1: tests == 1 +1.4 ± 0.8 pp) [study: wyckoff_sd §2.4].
- **APEX recommendation:** **EXCLUDE** as a separate Wyckoff event and as a strength term. The pool-level touch count stays a neutral, measured attribute in 03 F15. Redundancy: 03 F15 (repeated touches).
- **Sources:** study: wyckoff_sd §1.3, §2.4; study: ict_liq T1.

### Sign of strength and sign of weakness (SOS / SOW, jump across the creek)
- **Classification:** C; evidence grade: weak (the sign flips between settings). APEX ∞ level: L3 event.
- **Definition:** SOS: "a price advance on increasing spread and relatively higher volume", often after a spring. JAC is the SOS that breaks the creek. SOW / LPSY mirror these ("a decline below the midpoint of the TR after a UT or UTAD") [study: wyckoff_sd §1.5].
- **Market mechanism:** A breakout from balance; initiative activity in AMT terms (`07_auction_market_theory.md`).
- **Mathematical implementation:**
  - Canonical: C_t > Y + 0.5·A_t, plus vr_t ≥ 1.5 when volume gating is on. **K@t.** The range ends.
  - Study variant A: within 10 bars of a spring, a close above the box midpoint before the spring low breaks [study: wyckoff_sd §1.5].
  - In APEX this is the **same object** as STRUCT's range-box break (C_t > top + β·A, then ACCEPTED after N_a = 3 closes or FAILED within 5) together with the displacement flag of `04_market_structure.md`. The Wyckoff layer only names it "SOS (from range)".
  - Ledger: target = measured move Y + (Y − X); stop = X.
- **Required data:** OHLC (+ volume).
- **Pine v6 availability:** Feasible (STRUCT break event).
- **Proxy limitations:** "Strength" is a narrative. The event is a range breakout.
- **Useful when:** naming the breakout of a Wyckoff range; lifecycle "Accepted beyond" for the range-edge pool.
- **Fails when:** used to project the measured move (geometry) or to add direction weight.
- **Validation experiment:** WYK-X5. On held-out data, race the measured move against the opposite edge from the SOS/SOW close, against geometry plus nulls. Pass: excess ≥ +3 pp, CI excluding 0, same sign for SOS and SOW and across ≥ 2 asset classes. Otherwise label only.
- **Existing evidence:**
  - SOS: −0.067 ± 0.047 (n 100), −0.111 ± 0.041 (n 132), BTC +0.029 ± 0.042 (n 122).
  - SOW: +0.101 ± 0.055 (n 73), +0.037 ± 0.045 (n 108), BTC +0.023 ± 0.049 (n 91) [study: wyckoff_sd §2.7a].
  - Spring + SOS (rolling box): −0.006 to −0.145 [study: wyckoff_sd §2.2].
  - Range-break rules: significant on the DJIA 1897-1986, no out-of-sample advantage 1987-96 (Brock, Lakonishok & LeBaron 1992; Sullivan, Timmermann & White 1999). Chinese indices: profits "eliminated completely" after costs (Zhu et al. 2015) [study-verified].
- **APEX recommendation:** **INCLUDE-OPTIONAL** as a name and honesty row on top of STRUCT's break event, zero weight. Redundancy: STRUCT BOS/break of the range box + displacement (04); the 03 lifecycle state "Accepted beyond". Count once.
- **Sources:** study: wyckoff_sd §1.5, §2.2, §2.7a, W21; `04_market_structure.md` (break rules, displacement).

### Last point of support / supply and backup to the edge (LPS / LPSY, BUEC)
- **Classification:** C; evidence grade: moderate evidence of no edge. APEX ∞ level: L3.
- **Definition:** BUEC / LPS is the low-volume pullback to the broken creek after a JAC. LPSY mirrors it. Practitioners use it as an entry, not a target.
- **Market mechanism:** A breakout retest, where former resistance is expected to act as support.
- **Mathematical implementation:** After an ACCEPTED break of Y at bar b: the first bar t > b with L_t ≤ Y + 0.15·A and C_t > Y (as `E16_setups` TC_RETEST). **K@t.** A throwback is any later touch of Y within K bars.
- **Required data:** OHLC (+ volume).
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** The idea that "former resistance is now support" is not an observed order-book fact.
- **Useful when:** setup context in the SETUP module (a retest entry with a defined invalidation), evaluated by E16 after costs.
- **Fails when:** treated as a target, or as a probability boost.
- **Validation experiment:** part of E16 (TC_RETEST, pre-registered) [E16 status: running, results not quoted here].
- **Existing evidence:** throwback reached 0.870 vs a random level at the same distance 0.872. Bulkowski's 64-66% throwback rate is proximity [study: wyckoff_sd §2.5].
- **APEX recommendation:** **EXCLUDE** as a Wyckoff target or event. The retest *setup* belongs to SETUP (M19) and E16. Redundancy: E16 TC_RETEST; 04 break/retest.
- **Sources:** study: wyckoff_sd §1.5, §2.5; `apex/research/experiments/E16_setups.md` (definition only).

### Accumulation and distribution (schematic-level classification)
- **Classification:** C as a claim about participants (and forbidden as an output); D as a descriptive schematic; evidence grade: none. APEX ∞ level: L5. Spec §6 and APEX ∞ §1.3 both forbid presenting it as fact.
- **Definition:** Accumulation is a range in which "large interests" are said to acquire inventory before a markup. Distribution is a range in which they sell before a markdown.
- **Market mechanism:** The theory assumes informed or large participants build positions without moving price. Real large orders are executed through slicing algorithms over hours or days, and their footprints are not identifiable from bars. Even with trade-level data, attributing inventory to a participant class requires account-level information that the public tape does not carry.
- **Mathematical implementation:** Only the **anchor direction** of the range is calculable:
  - "Range after decline (SC-anchored)" ↔ the accumulation schematic;
  - "Range after advance (BC-anchored)" ↔ the distribution schematic.
  - Both are **K@** AR confirmation.
  - The ex-post label "resolved up / down" is **K@** the SOS/SOW close and is retrospective.
  - No live "accumulation probability" is computed.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible as a label. The forbidden claim cannot be computed.
- **Proxy limitations:** Total. Candles cannot show inventory transfer (§1.2).
- **Useful when:** never as a claim. The anchor-direction label can sit in the range tooltip.
- **Fails when:** always, as a claim.
- **Validation experiment:** none for the claim (unfalsifiable from OHLCV). The anchor-direction label has no forecast content to test beyond WYK-X1/X5.
- **Existing evidence:**
  - A vendor "Wyckoff accumulation engine" on 649 survivorship-corrected US stocks (2006-26; proprietary rules) reports a 20-day Carhart α of +0.51% per signal (t 3.7), but 5-day α +0.07% (t 1.1, n.s.). That is a multi-week cross-sectional drift with hidden rules and an unknown search size, not a which-pool-first forecast: grade weak [study: wyckoff_sd W20].
  - A Reddit claim of "13,000 accumulation signals, 65.1% at 40 days" could not be found and has no baseline: grade none [study: wyckoff_sd W13].
  - Deep-learning Wyckoff detection trained on synthetic points has no out-of-sample trading statistics (Pal 2024): grade none [study: wyckoff_sd W18].
- **APEX recommendation:** **EXCLUDE** as a claim. The range tooltip may show the neutral anchor-direction text ("range after decline"). The word "accumulation" may appear only in the user guide's description of the school, never as a live state. Redundancy: the ICT restatement "Power of 3 / AMD" (accumulation → manipulation → distribution) in `05_ict_smc.md`. Its one quantitative test (Taylor 2026, NQ 15m, n 484) used the 16:00 close vs the Asia midpoint as outcome. The author reads a regime split as "no directional information beyond the daily trend regime", without a trend-only baseline [study: wyckoff_sd W19, corrected per bias_dol]. Treat the two as one concept.
- **Sources:** study: wyckoff_sd W13, W18, W20; APEX ∞ spec §1.3 and §3 (evidence levels; "a volume spike does not prove institutional buying").

### Reaccumulation and redistribution (ranges inside a trend)
- **Classification:** D / C; evidence grade: none (no Wyckoff-specific test). The resolution-side question is a structure question with a moderate null elsewhere. APEX ∞ level: L5 as a name; L3 as "range in a prior uptrend/downtrend".
- **Definition:** A range that forms *within* an uptrend and resolves upward is reaccumulation; the mirror in a downtrend is redistribution. They are shorter and smaller than primary ranges [A's reading of Wyckoff Analytics].
- **Market mechanism:** A pause in a trend while positions are said to be re-established. In neutral terms: volatility contraction inside a trend.
- **Mathematical implementation:** At range confirmation (**K@** confirmation bar), compute the prior trend over the 50 bars before the climax anchor (or before box start for RB-S):
  - sign of the 50-bar regression slope, together with the efficiency ratio ER_50 ≥ the REG trend threshold;
  - "range in uptrend" if the slope is positive and ER passes; "range in downtrend" the mirror;
  - otherwise "range after reversal".
  - The names "reaccumulation / redistribution" are applied only after resolution with the trend (K@ the SOS/SOW close), and then only in the retrospective tooltip.
- **Required data:** OHLC.
- **Pine v6 availability:** `ta.linreg`, or the REG efficiency already computed. Feasible.
- **Proxy limitations:** The live label cannot know the resolution side.
- **Useful when:** context: the question "does a range in a trend break with the trend?" is the measurable version.
- **Fails when:** the live name implies that resolution with the trend is likely.
- **Validation experiment:** delegated to STR-X4 (= E7 Q4, `04_market_structure.md`): P(break with the prior 20-bar trend) − 0.5, plus follow-through. Add the Wyckoff range type as a stratum (climax-anchored vs RB-S) without changing E7's frozen primary outcome.
- **Existing evidence:** none Wyckoff-specific. Continuation S/D zones (RBR/DBD) react better than reversal zones at first touch in all four data groups (+1.3 to +9.1 pp; each ≤ 2σ): a with-trend effect at hours-to-years scales [study: wyckoff_sd §2.7g, W24].
- **APEX recommendation:** **RESEARCH-ONLY.** Live label "range in uptrend/downtrend" (L3) in the range tooltip; no score. Redundancy: REG trend state (M16), STRUCT range box and trend state (04). Do not count "range in uptrend" and REG trend as two votes.
- **Sources:** study: wyckoff_sd §1.1, §2.7g, W24; `04_market_structure.md` STR-X4.

### Composite operator
- **Classification:** D (interpretive stance); evidence grade: none (unfalsifiable). APEX ∞ level: L5.
- **Definition:** "All the fluctuations in the market … should be studied as if they were the result of one man's operations" [study: wyckoff_sd §1.7, A's reading].
- **Market mechanism:** A heuristic for reading markets as purposeful. Real markets aggregate many independent participants. Their collective footprint is the price process itself.
- **Mathematical implementation:** none. There is nothing to detect beyond the events above.
- **Required data:** n/a.
- **Pine v6 availability:** n/a.
- **Proxy limitations:** n/a.
- **Useful when:** never in the product.
- **Fails when:** any text implies a single intentional actor ("the operator is accumulating").
- **Validation experiment:** none (unfalsifiable).
- **Existing evidence:** none.
- **APEX recommendation:** **EXCLUDE.** It is forbidden in labels, alerts and tooltips (APEX ∞ level-5 rule).
- **Sources:** study: wyckoff_sd §1.7.

### Cause and effect: the point-and-figure horizontal count
- **Classification:** C; evidence grade: none. No published test of count *targets* exists. P&F *signal* rules have one mixed test.
- **Definition:** "The horizontal P&F count within a trading range represents the cause, while the subsequent price movement represents the effect." Count the columns across the TR from the LPS (or spring) leftward. Target = count × box × reversal (usually 3), added to the low or LPS. Some practitioners use two-thirds of the count for bearish objectives [study: wyckoff_sd §1.8].
- **Market mechanism:** The theory holds that longer accumulation stores more "energy". The measurable analogue is that wider or longer ranges might precede larger moves.
- **Mathematical implementation:** Box b = k·A (for example 0.5·A_D on daily); columns from closes with 3-box reversals in stateful arrays; count line from the LPS to the range's left edge. The **count line choice is subjective** (which LPS, which phase boundary), so the target is not unique. K@ the LPS confirmation at the earliest.
- **Required data:** OHLC.
- **Pine v6 availability:** Partial. P&F columns need stateful arrays, and the count line needs subjective boundaries.
- **Proxy limitations:** P&F from bar closes loses intrabar reversals, and the box size is arbitrary.
- **Useful when:** none supported.
- **Fails when:** treated as a target. In ATR units, range width and duration do not predict the size of the move.
- **Validation experiment:** none proposed. The measurable form (range size → extension) was already null (§2.5 of the study). Re-testing would spend multiple-testing budget for no prior.
- **Existing evidence:**
  - Measured move first 0.571 vs geometry 0.565; null-adjusted MM excess about +0.03 ± 0.02.
  - Short vs long cause (split at 38 bars): −0.003 / +0.015; narrow vs wide (split at 4.9 ATR): −0.009 / +0.024 [study: wyckoff_sd §2.5].
  - Anderson & Faff (2008), S&P 500 futures 1990-98, eight P&F rules with a bootstrap: "mixed statistical significance" [study-verified abstract].
  - Bulkowski's "tall patterns outperform" (89% / 100% of pattern types) are percentage moves without a volatility control [study-verified].
- **APEX recommendation:** **EXCLUDE.** Redundancy: the measured-move projection (next entry) and `price_action` projections (12_forecasting / 04).
- **Sources:** study: wyckoff_sd §1.8, §2.5, W6, W25; Anderson & Faff (2008), *IRFA* 17(1) [study-verified abstract]; StockCharts ChartSchool P&F objectives ("rough estimates") [study-verified].

### Range measured move (height projection)
- **Classification:** C; evidence grade: moderate evidence of geometry.
- **Definition:** Target = breakout edge ± range height (Bulkowski: rectangle targets met 79% up / 55% down for bottoms, 78% / 54% for tops, in bull markets, with no random baseline) [study-verified].
- **Market mechanism:** None beyond volatility scaling: a range height of h ATR implies typical subsequent swings of similar size.
- **Mathematical implementation:** MM = Y + (Y − X) after an SOS, or X − (Y − X) after an SOW. **K@** the break close.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** None in particular. The level has no liquidity behind it.
- **Useful when:** as a *price-discovery fallback objective* (PA-1 in the price-action study) when no pool exists on the trend side, displayed with an honest reach estimate.
- **Fails when:** displayed as a likely destination.
- **Validation experiment:** covered by WYK-X5 (SOS/SOW measured-move race) and by PA-5's shadow-role test in the ledger (12_forecasting / 04).
- **Existing evidence:** MM-first 0.571 vs geometry 0.565 (N 30, K 30) [study: wyckoff_sd §2.5]. Projection levels are generally reached at random-level rates, flat across ratios [study: price_action §0.6].
- **APEX recommendation:** **RESEARCH-ONLY** (a shadow role in CAL; the fallback objective lives in FCST/DOL per PA-1), never a target bonus. Redundancy: `price_action` measured-move rules (PA-5); Brooks measured moves (04).
- **Sources:** study: wyckoff_sd §1.8, §2.5, W2; study: price_action §0.6.

### Effort versus result (volume-spread analysis bars)
- **Classification:** A for the stylised facts. Volume rises with absolute price change (Karpoff 1987), and the volume conditioning of reversals has *conflicting* signs (Conrad, Hameed & Niden 1994 vs Cooper 1999). C for the bar-level VSA rules. Evidence grade: strong for the stylised facts; none (tested null) for bar rules at 5m, 1H and daily. APEX ∞ level: L2 measurement; any "absorption" wording is L5.
- **Definition:** Effort = volume; result = spread and close location.
  - "Heavy volume with little progress" = absorption (reversal risk).
  - "Big result on no volume" = suspect.
  - VSA bars: *no demand* (a narrow up-bar on volume below the previous two bars); *no supply* (the mirror); *stopping volume* (heavy volume on a down bar closing off the low) [study: wyckoff_sd §1.9].
- **Market mechanism:**
  - The baseline is that effort normally produces result (Karpoff 1987). The VSA claim is a deviation from it.
  - High-volume returns reverse more at the daily index level (Campbell, Grossman & Wang 1993). The sign depends on *why* volume is high: hedging-driven trades revert, informed trades continue (Llorente, Michaely, Saar & Wang 2002).
  - A bar cannot tell these apart.
- **Mathematical implementation:**
  - `e_t` = ln(vr_t) (time-of-day normalised intraday). `r_t` = (H_t − L_t)/A_{t−1}. `p_t` = |C_t − O_t|/A_{t−1}.
  - Absorption flag: percentile_W(e_t) ≥ 0.80 and percentile_W(r_t) ≤ 0.20, with W = 300 [R10: was percentile_500, which contradicts the ≤ 300 lookback in "Pine v6 availability" below and the study's B2 note on `max_bars_back` = 500]. The flag is na (not false) while fewer than W valid e_t values exist. **K@t.**
  - No demand: C_t > C_{t−1}, r_t ≤ 0.8, V_t < min(V_{t−1}, V_{t−2}). No supply mirrors it.
  - Guard symbols without volume: `ta.cum(nz(volume)) == 0` → feature state "NO VOLUME".
- **Required data:** OHLCV with meaningful volume.
- **Pine v6 availability:** `ta.percentrank` (series length allowed [study: wyckoff_sd §5]), with a lookback ≤ 300 to respect `max_bars_back`, plus a 20-session same-slot median via a ring buffer per clock slot (on intraday charts, 20 × slots-per-day floats; ≤ 100,000 elements [docs: `writing_scripts/limitations.md`, collections limit]). Feasible. **[R10]** On a 1-minute CME chart that is 1,380 × 20 = 27,600 floats. On sub-minute charts it exceeds the cap (15-second bars: 5,520 slots × 20 = 110,400), so use coarser slots (for example 5-minute slots) or disable the time-of-day normalisation there.
- **Proxy limitations:** Volume is unsigned. It does not say which side was aggressive. FX tick volume counts quote updates. Crypto volume is one venue. A wick with high volume does not show passive absorption (APEX ∞ §3).
- **Useful when:** as a descriptive data-window value; as a data-quality check (volume present or absent).
- **Fails when:** weighted in either direction. The published sign of volume conditioning conflicts, and the project's tests are null.
- **Validation experiment:** WYK-X4 (equivalence). On held-out NQ 5m/1H and BTC 1H, split climax, spring and sweep events by e_t tercile; the per-tercile excess over geometry must differ by < 3 pp (TOST, α = 0.05). **[R10]** A difference of two terciles has an SE about √2 times that of one cell, so TOST at ±3 pp needs about 1,300+ events per tercile. Only the pooled sweep events can reach that, so for climaxes and springs the equivalence will stay unresolved. As in WYK-X1, the default (no volume feature) does not depend on passing TOST. If equivalence fails with a consistent sign in ≥ 2 asset classes, consider a gated ledger bit. E10 Q1 (pre-registered; relative volume after breakouts and sweeps) covers the general question and should be cited instead of re-run.
- **Existing evidence:**
  - Swept pools (daily + EURUSD 1H with volume): REJECT by vr < 0.8 / 0.8-1.5 / > 1.5 → −0.010 / +0.047 / +0.033 continuation edge (n 60 / 520 / 222); HOLD −0.024 / +0.008 / +0.013 [study: wyckoff_sd §2.6].
  - CME 5m climaxes: low-effort ≥ high-effort reversal (above) [study: wyckoff_sd §2.7c].
  - Relative volume adds +0.003 to +0.029 OOS R² at 1H for the next-30-bar range, and nothing at 5m [study: wyckoff_sd §2.7d].
  - Bulkowski: "after a high volume breakout, performance doesn't improve much but failures triple"; rectangle *bottoms* do better on *light* breakout volume [study-verified].
  - Conflicting literature: Conrad, Hameed & Niden (1994) vs Cooper (1999) [study-verified abstracts].
- **APEX recommendation:** **EXCLUDE** as a score input; **RESEARCH-ONLY** as a ledger stratification (WYK-X4, E10 Q1). The relative-volume value itself belongs to VOLUME (M10) as a displayed L2 measurement. Redundancy: VOLUME's RVOL and volume percentile (atlas item 8), REG's volatility state (relative volume adds ≤ 3 pp beyond the ATR ratio).
- **Sources:** study: wyckoff_sd §1.9, §2.6, §2.7c-d, W5, W7, W23, W27, W28; Karpoff (1987) *JFQA* 22(1); Campbell, Grossman & Wang (1993) *QJE* 108(4); Llorente et al. (2002) *RFS* 15(4); Conrad, Hameed & Niden (1994) *J. Finance* 49(4); Cooper (1999) *RFS* 12(4) [all study-verified at abstract level]; `apex/research/experiments/E10_volume_vwap.md` (pre-registration).

### Weis waves and shortening of the thrust (SOT)
- **Classification:** D; evidence grade: none (descriptive; LuxAlgo itself calls Weis waves "descriptive"). APEX ∞ level: L2.
- **Definition:** Volume summed per zig-zag swing. SOT = successive pushes in one direction gain less and less distance, "after 3-4 up or down waves" [study: wyckoff_sd §1.9].
- **Market mechanism:** Diminishing progress per push is read as waning initiative. It is the same idea as momentum deceleration.
- **Mathematical implementation:** On the shared ATR zigzag (δ = k·A, confirmed legs; `price_action` building block):
  - wave volume W_j = Σ V over leg j;
  - thrust T_j = side·(extreme_j − extreme_{j−2}) for same-direction legs j, j−2, j−4;
  - SOT flag when T_j < T_{j−2} < T_{j−4} with all T > 0;
  - **K@** the confirmation bar of leg j's end (the δ reversal).
- **Required data:** OHLC (+ volume for W).
- **Pine v6 availability:** Feasible (zigzag state + a few floats).
- **Proxy limitations:** Leg ends are known only after a δ reversal, so the signal lags by δ. The leg-end "signatures" observed in hindsight are not predictive (Filimonov & Sornette 2011: the volume and volatility signatures at trend extremes appear in a random walk once extremes are selected after the fact) [study-verified via price_action].
- **Useful when:** descriptive context.
- **Fails when:** used as an exhaustion vote. The overshoot law is memoryless: the previous leg's size carries no information (correlation −0.03 to +0.03) [study: price_action §0.3].
- **Validation experiment:** none new. Momentum deceleration belongs to `10_momentum.md` / E9.
- **Existing evidence:** none for SOT specifically; memoryless leg extension [study: price_action §0.3].
- **APEX recommendation:** **RESEARCH-ONLY** (data-window value if the zigzag exists). Redundancy: momentum deceleration (10), the leg-reach readout (PA-3).
- **Sources:** study: wyckoff_sd §1.9; study: price_action §0.3, §0.12.

### Partial rise and partial decline
- **Classification:** C; evidence grade: weak (Bulkowski's rates have no geometry baseline).
- **Definition:** "Looping chart patterns that appear at the end of broadening patterns and rectangles". A partial decline "predict[s] an immediate upward breakout but [is] not always correct" [study-verified].
- **Market mechanism:** A failure to reach the opposite edge, read as one-sided pressure.
- **Mathematical implementation:** Study A: a 3-bar fractal low inside the box above lo + 0.33·(hi − lo), with the top touched in the previous N/3 bars; race top vs bottom. K@ the fractal confirmation.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** None in particular.
- **Useful when:** none.
- **Fails when:** treated as a side predictor: the rate is geometry.
- **Validation experiment:** none (geometry explains the folklore).
- **Existing evidence:**
  - Bulkowski (bull markets, 1989-2013, 5,959 patterns): partial decline → up-breakout 80% (rectangle bottoms) / 91% (tops); partial rise → down-breakout 74% / 57% [study-verified].
  - Study A: geometry already gives 0.71-0.81. Excess after nulls: part_dec +0.010 / −0.020 / −0.135 / −0.038; part_rise −0.051 / +0.011 / +0.080 / +0.008 [study: wyckoff_sd §2.2].
- **APEX recommendation:** **EXCLUDE.** Redundancy: none.
- **Sources:** study: wyckoff_sd §1.6, §2.2, W3.

### Pre-break coiling and inducement density (DOL v2 inputs; Wyckoff lens)
- **Classification:** C; evidence grade: moderate evidence of no effect (three implementations, 22+ series, null-controlled). APEX ∞ level: L2 (coil) and L3 (sweep count). The word "inducement" is L5 if it implies intent.
- **Definition:** v2's "density" claim (from a reference product) is that a pool formed after range-bound coiling, or after repeated small sweeps ("inducement"), is a bigger draw. Code at 888-895; weights at 683 and 687.
- **Market mechanism:** Hypothesised: stops accumulate during coiling, and inducement sweeps "build" liquidity. Measured: no effect on reach.
- **Mathematical implementation:**
  - v2 (as is): `coilScore` = clamp((Σ_{densLen}(H − L) / (max H − min L) − 2)/4, 0, 1), with overlap := 0 when max H = min L (v2 line 890; R10 added the guard to the formula); `induceBar` = (H > max(H_{t−5..t−1}) and C < that) or the mirror; `indScore` = min(1, count_{densLen}/3).
  - **WYK-1 neutralisation:** wherever the density formula reads coil or induce, use the population constants COIL0 = 0.55 and IND0 = 0.93 (medians of the per-series means over 15 series [study: wyckoff_sd §2.4]). This keeps each family's mean density, and so the liquidity-versus-array balance, while removing the variance. A "Classic" input keeps v2's live weights.
  - **Birth-value fix:** store coil and induce at the pool's birth bar, using `coilScore[off]` with off = bar_index − birthBar, guarded off ≤ 450 because `max_bars_back` = 500 (the `indicator()` declaration at line 31; R10 corrected "line 32"). v2 passes the *current* bar's values at 1848 (registry re-entry) and 1862 (HTF FVG) [study: wyckoff_sd §3, WYK-1].
  - **De-saturated display values:** `coilPct` = `ta.percentrank(overlap, 300)`/100; `sweepN` = Σ_{densLen} [a sweep of the prior 20-bar extreme by ≥ 0.10·A_{t−1} with a close back inside]. Both are K@t, shown in the tooltip ("shown, not weighted"), and available as zero-prior ledger bits COIL / SWEPT.
- **Required data:** OHLC.
- **Pine v6 availability:** Already computed in v2. The neutralisation is an S-sized edit. Feasible.
- **Proxy limitations:** As in v2, the inducement count fires on nearly every bar, so it is a constant.
- **Useful when:** display parity with the reference-product vocabulary, without fake weight.
- **Fails when:** weighted. `indScore` ≥ 2/3 on 86-98% of bars; coil sign-unstable.
- **Validation experiment:** WYK-X7 (A/B on the engine's own ledger): Neutral vs Classic on overall EDGE z, per-family hit-vs-expected and the target switch rate, on the replay harness. Pass for keeping Neutral: EDGE not worse (difference within the 95% CI) and the switch rate not higher.
- **Existing evidence:**
  - `indScore` ≥ 2/3 on 91-98% of bars on 12 new series (B), 86-97% on 7 (A). Daily values match A and B to three decimals [study: wyckoff_sd §0.3, §2.4].
  - Coil at pivot birth: B −0.022 / −0.011 / −0.006 (low / mid / high coil; n 24,544); A the opposite ordering; `quant_regime` −0.005 to −0.018 on 23 series. Sign-unstable and ≤ 1.6 pp [study: wyckoff_sd §2.4].
  - De-saturated sweep counts 0 / 1 / ≥ 2: −0.007 / −0.014 / −0.007 (B) [study: wyckoff_sd §2.4].
- **APEX recommendation:** **INCLUDE-CORE** as the *neutral constant* form (WYK-1), together with the birth-value fix, if APEX keeps v2's density pillar at all. The de-saturated values are display and zero-prior ledger bits only. If APEX's DOL rebuild (03) drops the density pillar, this entry reduces to "do not port coil or inducement weights". Redundancy:
  - coil overlaps the volatility compression state (09), which is the measurable balance proxy;
  - the sweep count overlaps the sweep log (03 F19);
  - the "inducement hypotheses (IDM)" entry of `05_ict_smc.md` covers the ICT reading of the same sweep pattern;
  - do not count compression twice.
- **Sources:** study: wyckoff_sd §0.3, §2.4, §3, §4 (WYK-1); study: quant_regime (via wyckoff_sd); v2 lines 683, 687, 888-895, 1848, 1862.

### Supply and demand zones and "odds enhancers" (Seiden / Online Trading Academy school)
- **Classification:** C; evidence grade: moderate evidence of **no** reach effect (the study's own null-controlled test); reaction effects ≤ 2σ.
- **Definition:**
  - Zone types: continuation RBR / DBD and reversal DBR (demand) / RBD (supply).
  - Base: 1-6 small candles. The zone runs from the base's bodies or wicks to its extreme.
  - Odds enhancers include strength of departure, time at level, freshness, the "profit zone", reward-to-risk and higher-timeframe location. OTA's scoring is proprietary, and no point scale is public [study: wyckoff_sd §1.10].
- **Market mechanism:** A strong departure from a base is read as unfilled orders left behind. The measured fact is that zones are revisited at random-level rates.
- **Mathematical implementation:** The study's exact rules (`sdzones.py`):
  - Base: the longest run of k ≤ 6 bars ending at i, each with |C − O| ≤ 0.5·A_{i−1}, and combined H − L ≤ 1.0·A.
  - Departure: the first m ≤ 3 following bars, all closing in the departure direction, with body sum ≥ 1.5·A. One zone per side per 4 bars.
  - Zone: demand = [base low, highest base body]; supply = [lowest base body, base high].
  - Type: reversal if the 5 bars before the base moved against the departure, else continuation.
  - **K@** the last departure bar.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible (bounded array of zones).
- **Proxy limitations:** "Unfilled institutional orders" cannot be seen in OHLCV.
- **Useful when:** as a display alias of the order-block / array family in `05_ict_smc.md`, if users want S/D vocabulary.
- **Fails when:** a "zone strength" bonus is applied (departure, base length, freshness, reversal type).
- **Validation experiment:** none new (moderate null already). If the array ledger of `05_ict_smc.md` lands, add zone type (continuation vs reversal) as a zero-prior reaction bit, not a reach bit.
- **Existing evidence:** Study B2, 15 series, 10,019 zones:
  - Reach of the proximal edge within 30 bars vs S(d): −0.7 to +3.0 pp. Departure strength and base length have no consistent sign.
  - First-touch reaction excess: −0.6 to +2.2 pp. First minus second touch: +2.5 / +3.1 / 0.0 / +0.6 pp (each ≤ 2σ).
  - Continuation zones react better than reversal zones in all four groups (+8.2, +1.3, +3.9, +9.1 pp; each ≤ 2σ), the opposite of the school's claim [study: wyckoff_sd §2.7g].
- **APEX recommendation:** **EXCLUDE** as a separate family. S/D is an alias of the imbalance/array family owned by `05_ict_smc.md` (zone object, order block, price-region de-duplication). No strength bonus. Redundancy: order blocks and FVG origins (05), displacement origins (03 F12).
- **Sources:** study: wyckoff_sd §1.10-1.11, §2.7g, W16; OTA instructor articles on FXStreet [study-verified].

---

## 4. Interactions and redundancy

The Wyckoff vocabulary renames objects that other APEX modules already define. The consolidation rule is **one object, one record, one vote (at most)**:

| Wyckoff name | Same object in APEX | Owner | Rule |
|---|---|---|---|
| Trading range, creek, ice | Range box RB-S / climax-anchored box; range-edge pools | STRUCT (04) + LIQ F06 (03) | One range object. AUCTION adds the name and the anchor direction |
| Spring / UT / UTAD | Sweep and reclaim of a range-edge pool; failed breakdown/breakout of the box | LIQ F18-F19 (03), STRUCT failed-break (04) | One lifecycle record. The spring label is an annotation; it adds no D vote and no target bonus |
| SOS / SOW / JAC | Box break, ACCEPTED, with displacement | STRUCT (04) | One break event. The measured move is a shadow role only |
| LPS / BUEC | Break-retest setup | SETUP (E16 TC_RETEST) | Evaluated after costs by E16; no target |
| SC / BC climax | Abnormal-move flag, exhaustion entry, post-sweep volatility burst | VOL (09), STRUCT (04), LIQ F20 (03) | One climax detector. Its ledger bits are the only directional channel, and they are learned |
| AR / ST | Swing pools | LIQ F04 | Names only |
| Coil / density | Compression state | REG/VOL (09) | Compression counted once (REG). Coil neutralised |
| Inducement | Sweep log | LIQ F19 | Saturated count neutralised; de-saturated count is a zero-prior bit |
| Effort vs result | RVOL, volume percentile | VOLUME (atlas item 8) | Display L2 value; no weight |
| Reaccumulation | Range in trend | REG trend state + STRUCT | No extra vote |
| S/D zones | Order blocks / arrays | `05_ict_smc.md` | Alias only (one region, one candidate) |

**Ledger hygiene.** Wyckoff honesty rows (AR, SPRING, UTAD, SOS/SOW) use their own resolver and arrays (WYK-4). They must not enter the DOL selection ledger, `roll50`, the race statistics or the calibration families. Otherwise one sweep would be graded twice, once as a pool raid and once as a spring.

**Feature correlations to respect in CAL.**
- CLXREV correlates with the post-sweep volatility burst, because a climax bar is usually a sweep of the 20-bar extreme. If both become ledger bits, the cohort-demeaned estimator (`07_auction_market_theory.md`, AMT-2) must see them in the same cohort, so that their lifts are not both credited for the same hits.
- The spring label and the "REJECT" lifecycle class are the same event. Only one may carry a learned bit.

---

## 5. Data requirements and assumptions

- **Minimum:** OHLC on confirmed bars. Every Wyckoff event above works without volume.
- **Volume (optional, words and gates only):**

  | Asset class | Volume on TradingView | Wyckoff use |
  |---|---|---|
  | CME futures (ES, NQ, YM, RTY, GC, SI, CL) | Exchange volume, unsigned. On a continuous contract it switches at the roll. TradingView serves CME data 10 minutes delayed without a real-time subscription [study: x1_internals §0.2] | Allowed (time-of-day normalised); roll days flagged |
  | FX spot | Broker or venue tick volume (counts of updates), not traded quantity | Words disabled by default; tick volume is a different quantity (E10 Q5) |
  | Equities / ETFs | Exchange volume; whether the feed is consolidated or primary-listing only is **unverified** in this project | Allowed; no equity data was on hand to test |
  | Crypto spot | Single-venue volume | Allowed, labelled "venue volume" |
  | Crypto perpetuals | Venue volume (contracts or base units) | Allowed, labelled; funding and OI are separate (03 F27) |
  | Cash indices, many CFDs | Zero or na | Detect with `ta.cum(nz(volume)) == 0`; state NO VOLUME |

- **Time:** exchange-time-zone session definitions (M12) for the thin-hours split of the climax bit. Never the chart's or the user's local time (APEX ∞ §14).
- **History:** the climax-anchored detector needs ≥ 200 bars of warm-up (SMA50, ATR200 for A^f, 20-bar extremes). The honesty ledger needs ≥ 20 decided events before a rate is shown in full colour. On low-timeframe charts with 5,000-20,000 bars, expect tens of events per type, so most per-chart rates stay grey. That is an honest outcome.
- **Assumptions:** confirmed-bar evaluation; strict trade-through for liquidity outcomes (`touched`, 622-624), touch for mid-range objectives (AR50); driftless geometry as the baseline. Drift matters on daily equities in bull samples (the study saw very old highs retaken *more* on daily equities), so the ledger shows the per-chart rate, not a universal one.

---

## 6. Limitations and failure modes

- **Small n per event.** Pooled cells hold 30-300 events. Settings share data, so they are robustness checks, not replications [study: wyckoff_sd §2.0]. The CME 5m set covers about 3 months and 1H about 13 months, in one volatility regime.
- **Parameter arbitrariness.** Four published detectors use reclaim deadlines of 3-8 bars, ST zones of 30%, and volume gates of 0.7-2.5×. APEX fixes the study's values and does not tune them. Tuning spring parameters on outcomes would be textbook overfitting with no prior.
- **Semantic repainting.** A label that changes meaning later (Phase C → breakdown; "accumulation" → "distribution") repaints semantically even if no plot changes. APEX shows only events that are final at their K@ bar, and retrospective names only in tooltips marked "retrospective".
- **Asset-class differences.**
  - *Index futures:* the 5m climax reversal is real but lives off-session. Overnight Globex liquidity is thin, and the 09:30 ET open is a separate auction (opening reversals; `07_auction_market_theory.md`). Roll weeks create false climaxes on continuous contracts.
  - *FX:* no central volume; the 17:00 ET rollover produces wide, illiquid bars that can pass the 2·A climax filter. Exclude 16:55-17:10 ET bars from climax detection on FX.
  - *Equities and ETFs:* overnight gaps make the first bar of the day a frequent "climax". The cash open prints before most components trade, which distorts the first bar of cash indices [study: session_stats §2.9]. Earnings gaps are information shocks, not liquidity shocks.
  - *Crypto spot and perps:* 24/7 trading with no session structure. Weekend liquidity is thinner. On BTC 1H climaxes **continue** (−3.5 to −6.5 pp), so a fixed reversal bit would be wrong-signed. Perp liquidation cascades look like climaxes. Their continuation versus reversal depends on positioning data (funding, OI) that OHLCV lacks (03 F27).
- **Session and DST.** The thin-hours scoping uses New York clock slots. DST transitions shift the Europe/US overlap for about 3 weeks in March (US: second Sunday; EU: last Sunday) and about 1 week around the turn of October/November (EU: last Sunday of October; US: first Sunday of November) [R10: was "2-3 weeks each spring and autumn"]. Use IANA time-zone strings in `time()` (`"America/New_York"`), never fixed UTC offsets. The study's time-of-day-stratified null used New York clock slots, so DST is respected there.
- **Timeframe dependence.** The climax effect reverses sign between 5m and 1H, which is consistent with the reversion-below-hours, trend-above-hours literature (W24). The bit must therefore be learned per chart *and* per timeframe. A ledger learned on 5m must not be reused on 1H.
- **Data delay.** On a delayed CME feed, realtime bars are 10 minutes old. Wyckoff events are price-only and unaffected in substance, but alerts fire late, and that must be disclosed.

---

## 7. Recommendations for APEX (ranked)

1. **WYK-1 · Neutralise coil and inducement; fix the birth-value bug** → DOL density pillar (M17) and the v2 migration. **INCLUDE-CORE** (neutral form). Highest value per line of code: it removes up to 5.5 points (pools) and 7-9 points (arrays) of noise, more than v2's hysteresis of 4 points [study: wyckoff_sd WYK-1].
2. **Remove the "rejected raid = reversal" vote and every spring/UTAD weight** → DIR (M18) and DOL (M17). Already decided in `03_liquidity_theory.md` §7.1 (DROP; replaced by F18/F19 events and F28 REACT, following study ICT-9). Listed here because it is the Wyckoff spring rule hard-coded in v2 (1579-1582).
3. **WYK-4 · Wyckoff range layer with honesty rates** → AUCTION (M11), with VIS (M25) and ALERT (M24). **INCLUDE-OPTIONAL**, off by default:
   - climax-anchored box on top of STRUCT's range object;
   - events AR / SPRING / UTAD / SOS / SOW in words;
   - per-chart "rate vs geometry (n)", greyed below n = 20;
   - one optional dashed box;
   - ≤ 10 labels, ≤ 20 open records, no `request.*`.
   The differentiator over published Wyckoff scripts is the geometry baseline next to every rate.
4. **WYK-3 · Price-only climax bits CLXREV / CLXEXT** → CAL (M21), consumed by DOL ranking only after gating. **RESEARCH-ONLY** until WYK-X2 passes on held-out NQ 5m; then INCLUDE-OPTIONAL with a zero prior. Session-scoped (off-session flag) and timeframe-scoped.
5. **Name range-edge pools "RANGE H / RANGE L"** → LIQ / DOL (M04 / M17), with no score change. Part of WYK-4.
6. **Effort-vs-result as a ledger stratification only** → CAL (M21) via E10 Q1 and WYK-X4. **RESEARCH-ONLY.**
7. **Exclusions recorded in the feature registry** (reason codes for the "do-not-add" list): phases A-E, PS/PSY, composite operator, accumulation/distribution claims, P&F counts, measured-move bonuses, partial rise/decline, S/D strength bonuses, VSA weights, separate "test" strength.

---

## 8. Open questions and Phase 6 experiments

All experiments use the APEX statistics library (`E5_statslib`, `apexstats.py`) and must be pre-registered (SHA-256 of section A before the first outcome run), as E1-E16 were.

| ID | Hypothesis (pre-registered) | Outcome | Sample | Horizon | Baseline | Metric / test | Pass criterion |
|---|---|---|---|---|---|---|---|
| WYK-X0 | Detector mechanics are non-degenerate and Pine = Python | Event rates, durations, lags; event-bar equality | NQ 1m 2022-25 → 5m/15m/1H; CME 1h; BTC 1H | n/a | Python reference | Rates; exact match on fixture | ≥ 1 confirmed range per 2,000 bars and ≤ 1 per 50; 100% event-bar match |
| WYK-X1 | Spring/UTAD → opposite edge first has **no** excess (equivalence) | Opposite edge traded through before the spring low (UT high) | NQ 2022-12 → 2023-12 (5m/15m/1H), BTC 1H 2023-25 (already in the study's 2017-25 BTC set: a re-test, not a hold-out [R10]); 3 detectors | 30 bars | Geometry + bar-shuffled nulls (6) | Excess, cluster SE by range; TOST ±3 pp | Any positive use needs ≥ +3 pp with CI > 0 in ≥ 2 asset classes and timeframes. TOST ±3 pp is reported, but it needs n ≳ 700 decided events to pass at a true 0 (≈ 2,100 for 80% power) [R10]; the label-only design is the default whatever the TOST result |
| WYK-X2 | Price-only SC at 5m reaches AR50 before retaking the low more than geometry + ToD null; ≤ 0 at 1H | AR50 traded through (strict, as in the study code) before L_t traded through [R10] | NQ 2022-25 resampled to 5m (held out) and to 1H (scope check) | 30 bars | ToD-stratified bar permutation (6 surrogates) | Excess, day-clustered SE; one-sided z | 5m: ≥ +3 pp, CI > 0, overall and off-session. 1H: ≤ +1 pp (the 1H scope check overlaps the study's 2024-26 1H windows, so it is not fully held out [R10]) |
| WYK-X3 | After AR confirmation, the climax extreme is retaken before the AR extreme more than geometry (5m) | Race climax extreme vs AR extreme | As WYK-X2 | 30 bars | Geometry + nulls | Excess, cluster SE | ≥ +3 pp, CI > 0 on 5m; else descriptive only |
| WYK-X4 | Volume tercile does not change the excess (equivalence) | Per-tercile excess for climax, spring and sweep events | NQ 5m/1H with real volume; BTC 1H with venue volume. [R10] Held out only for NQ 5m and NQ 1H before 2025-03; BTC 1H 2017-25 was used by the study | 30 bars | Same events, other terciles | Difference of excess; TOST ±3 pp | Equivalence holds → no volume feature. A consistent sign in ≥ 2 asset classes → gated ledger bit only. [R10] A tercile difference needs ≈ 1,300 events per tercile for TOST to pass; unresolved equivalence keeps the default (no volume feature) |
| WYK-X5 | SOS/SOW measured move is reached before the opposite edge at geometry | MM touched before the opposite edge | As WYK-X1 | 60 bars | Geometry + nulls | Excess | Any use needs ≥ +3 pp, CI > 0, same sign for SOS and SOW in ≥ 2 classes |
| WYK-X6 | A range in a prior trend breaks with the trend more than 50% | Break side vs prior-trend side | Stratum of STR-X4 (E7 Q4) | to break or expiry | 0.5 and volatility-matched random boxes | Difference, cluster SE | As E7 Q4 (frozen); the Wyckoff stratum is reported, not re-tested |
| WYK-X7 | Neutral coil/inducement does not worsen DOL selection | EDGE z, per-family hit vs expected, switch rate | Engine replay on CME 1h, NQ 5m, BTC 1h | potH | Classic weights | Paired difference, block bootstrap | EDGE difference within its 95% CI and switch rate not higher |

**Open questions.**
1. Does the climax reversal exist on FX at ≤ 5m in the thin Asian session? It would be a strong out-of-asset-class test of the liquidity-provision reading. Data needed: FX 1-minute bars for ≥ 1 year (only about 5 weeks of 1-second FX bars are on hand).
2. Do perp liquidation cascades (crypto) reverse or continue conditional on funding? This needs funding and OI history (03 F27, x1_positioning).
3. Is the per-chart honesty rate useful to users, or do users ignore grey rates? A UX question for Phase 6 user testing, not a statistical one.
4. Should WYK-4 detect ranges on a confirmation timeframe (for example 15m for a 1m chart) to reduce label noise? That needs a safe `request.security` with `[1]` and `lookahead_on` and adds a request. Decide in Phase 4 against the request budget.

---

## 9. Sources

**Study reports (local, read in full or in the cited sections this session):**
- `brief/study/wyckoff_sd.final.md`: the primary source for every Wyckoff number above (A + B, two B passes).
- `brief/study/amt_profile.final.md` (80% rule cross-reference), `price_action.final.md` (B3, T3, T4, §0.3, §0.6, §0.12), `session_stats.final.md` (§2.9 cash-open distortion), `x1_internals.md` (CME data delay), `bias_dol.final.md` §2.3 (Turtle Soup, via wyckoff_sd), `ict_liq.final.md` B7 / T1 (via wyckoff_sd).

**Published works** (verification status as stated by the study report; none opened in this session):
- Lo, A., Mamaysky, H., Wang, J. (2000). Foundations of Technical Analysis. *J. Finance* 55(4):1705-1765. NBER w7613 [study-verified listing; table A's reading].
- Bulkowski, T. thepatternsite.com: rectangle tops and bottoms, partial rises and declines, busted rectangles, breakout volume, Study of Studies [study-verified, B2].
- Christensen, K., Oomen, R., Renò, R. The drift burst hypothesis. *J. Econometrics*; arXiv 2601.08974 [study-verified, full text].
- Zawadowski, A., Andor, G., Kertész, J. (2006). Short-term market reaction after extreme price changes of liquid stocks. *Quantitative Finance*; arXiv cond-mat/0406696 [study-verified, full text].
- Safari, S. A., Schmidhuber, C. (2025). Trends and Reversion in Financial Markets on Time Scales from Minutes to Decades. arXiv 2501.16772 [study-verified].
- Nagel, S. (2012). Evaporating Liquidity. *RFS* 25(7):2005-2039 [study-verified].
- Karpoff, J. (1987). *JFQA* 22(1):109-126; Campbell, Grossman & Wang (1993). *QJE* 108(4); Llorente, Michaely, Saar & Wang (2002). *RFS* 15(4); Gervais, Kaniel & Mingelgrin (2001). *J. Finance* 56(3); Conrad, Hameed & Niden (1994). *J. Finance* 49(4); Cooper (1999). *RFS* 12(4) [study-verified at abstract level].
- Osler, C. (2003). *J. Finance* 58(5); Osler (2005). *JIMF* 24(2); Kavajecz, K., Odders-White, E. (2004). *RFS* 17(4) [study-verified].
- Brock, Lakonishok & LeBaron (1992). *J. Finance* 47(5); Sullivan, Timmermann & White (1999). *J. Finance* 54(5); Zhu, Jiang, Li & Zhou (2015). arXiv 1504.04254 [study-verified].
- Anderson, J. A., Faff, R. W. (2008). *IRFA* 17(1):198-217 [study-verified abstract].
- Filimonov, V., Sornette, D. (2011). arXiv 1112.3868 [study-verified via price_action].
- Srivastava & Bhattacharya (2018), arXiv 1812.02527; Pal (2024), arXiv 2403.18839 [study: A's reading].

**Practitioner definitions** (definitions only; no statistics used):
- Wyckoff Analytics method pages and spring-algorithm note; Villahermosa, tradingwyckoff.com (the host was blocked for the study; A's reading); StockCharts ChartSchool Wyckoff and P&F objectives; Fraser/Evans spring types; LuxAlgo concept library (Weis waves, VSA, P&F counting).
- Published detector rules (no code copied): `tianyaphoto/wyckoff` (MIT), FibAlgo, SRFX, WillyAlgoTrader, AlphaExtract, fis_wse, trendcraft, MQL5 article 22628, StockSharp [study-verified per wyckoff_sd §6].
- Online Trading Academy instructor articles (odds enhancers) [study-verified].

**Pine v6 documentation** (local mirror, opened this session) [docs]:
- `writing_scripts/limitations.md`: 500 ms loop limit per bar; 40 unique `request.*()` calls (64 on Ultimate); 500 line/box/label IDs and 100 polylines; collections ≤ 100,000 elements.
- `concepts/sessions.md`: `session.isfirstbar_regular` and "for futures, the 'Electronic trading hours' session *is* the regular session".

**Internal cross-references:** `04_market_structure.md` (range box RB-S, failed breakouts, STR-X4), `03_liquidity_theory.md` (F04, F06, F15, F16, F18-F20, F27, F28, §7.1), `05_ict_smc.md` (zone object, order blocks), `09_volatility.md` (abnormal moves, compression, intraday clock), `10_momentum.md`, `07_auction_market_theory.md` (AMT-2 cohort lifts), `apex/research/experiments/E7_structure_rules.md`, `E10_volume_vwap.md`, `E16_setups.md` (definitions only; results not quoted).

---

## Red-team review (R10)

**Reviewer:** R10, independent red team and quality assurance (did not write this document). **Date:** 2026-11-30. **Verdict: PASS WITH FIXES.** The document is accurate, well sourced and honest about the null results. R10 found no fabricated number. Every Wyckoff statistic checked matches `wyckoff_sd.final.md` or a sibling report to the digit. The corrections below fix overstated grades, scope extrapolations, held-out samples that are not held out, and three formula or edge-case defects.

**What R10 checked** (scripts and outputs in `scratchpad/r10_wyk_amt_tools/`)
- **Format.** `fields_check.py`: all 21 features carry all 13 fields in the required order, before and after the edits.
- **Spec coverage.** Spec §6, Wyckoff half: accumulation, distribution, reaccumulation, redistribution, spring, upthrust, sign of strength, sign of weakness, test and shakeout. All are present (shakeout inside the spring entry). The auction half is in `07_auction_market_theory.md`.
- **Fact-check, about 50 numeric claims** against the study files R10 opened in this session:
  - `wyckoff_sd.final.md` §0-§6, read in full;
  - `price_action.final.md` §0, §1.7 and B3;
  - `bias_dol.final.md` §2.3;
  - `ict_liq.final.md` B7;
  - `x1_internals.md` §0;
  - `session_stats.final.md` (cash-open note).
  - All of the following match: canonical spring, UTAD, SOS, SOW and AR cells; rolling-box cells; magnet table; climax bars and ToD null; volume splits; coil and inducement saturation; freshness; S/D zones; Bulkowski; W8, W9 and W19-W29 entries; Turtle Soup; REJECT +1.5 ± 0.7 (n 5,899); failed range breakout +1.8 / −1.7 pp; memoryless legs; Filimonov & Sornette; the 10-minute CME delay.
- **v2 line references** re-read in the frozen copy: 31-32, 202-207, 570-571, 622-624, 668-671, 681-688, 888-895, 997, 1007, 1579-1582, 1848, 1862, 1943-1948. They match, except `max_bars_back`, which is on line 31, not 32.
- **Pine docs** (local mirror):
  - `limitations.md`: 500 ms loop limit, 40/64 `request.*` calls, 500 line/box/label IDs and 100 polylines, 100,000-element collections, and 100K/125K/200K intrabars;
  - `user_defined_functions.md` line 29: a function "cannot modify … any global variables";
  - `ta.percentrank(source, length)` with a series int length;
  - `concepts/sessions.md`: "For futures, the 'Electronic trading hours' session *is* the regular session".
  - All verified.
- **Maths recomputed** (`r10_math_checks.py` → `out_r10_math_checks.txt`):
  - **C1, WYK-1 score impact.** v2 weights sum to 100 and score = 100·raw·mult, so the maximum deviation from the neutral constants is 5.54 points for pools and 7.02 / 8.88 points for arrays (v2 / ICTPD-1). That confirms "5.5" and "7-9". The deviation is asymmetric: the upward maximum is only 2.46.
  - **C2, freshness ramp.** 0.429 at age 5, 0.851 at 100, 0.561 at 500, 0.315 at 1,000. 10 × Δ = 4.22 points, which confirms "0.43 vs 0.85" and "about 4.2".
  - **C3, SE.** √(0.22/n) reproduces every quoted SE: 0.032 / 0.027 / 0.040 / 0.025 / 0.032. Adding the variance of a 6-surrogate null raises them by about 8%. Minor; not changed.
  - **C7, equivalence power** (used for the TOST notes).
  - **C10, tick-strict geometry** (used for the §0 note).

**Changes made (all marked [R10] in place)**
1. **§0 Geometry.** G is now described as a model probability (a driftless continuous path), not an empirical frequency, with the tick-strictness caveat (≤ 1-2 pp near a level).
2. **§0 vr.** Added edge cases: na, never 0 or ∞, when the denominator is 0 or na, in the first 20 sessions, or on volume-less symbols. Gates fall back to price-only.
3. **§1 positive finding.** It is now labelled in-sample: one 3-month CME 5m block; 5m is the only sub-hour timeframe tested; the off-session split was added after the pooled result was seen; not yet held out.
4. **§2 table, SC/BC row.** The letter was "A" for the bar rule; it is now A for the mechanism and D for the 2-ATR rule. The grade "moderate at ≤ 5m" is now "moderate at 5m, in-sample only".
5. **§2 table, AR row.** "+3.4 to +5.4 pp on CME 5m only" mixed the pooled 1H+5m value (+3.4) with 5m-only values. It now reads 5m +4.5 to +5.4, pooled +3.4 to +3.7.
6. **§2 table, partial rise/decline.** "74-91%" omitted Bulkowski's 57% (partial rise in tops). Corrected to 57-91%.
7. **Climax-anchored range, mechanism.** "Typically stop-loss and forced orders" was stated as fact. It is now framed as the liquidity-provision reading, which OHLCV cannot show.
8. **SC/BC, classification.**
   - The literature (drift bursts, > 4% hourly shocks) studies much larger events than a 2-ATR bar, so "replicated in project data" is replaced by "consistent with".
   - "≤ 5m" is flagged as an extrapolation, because only 5m was tested.
9. **SC/BC, mechanism.** "The stopped-out traders are the initiators" is now an interpretation, not a fact.
10. **SC/BC, implementation.**
    - The AR50 outcome is a strict trade-through in the study code (`h > ar50`), not a touch. Ambiguous and undecided races are dropped, and events whose close is already at or beyond AR50 are skipped. Checked in `climax_tod.py`.
    - Added edge cases: A_{t−1} > 0 and H − L ≥ 2τ. With a flat history, ATR = 0 would make every new low a "climax".
11. **SC/BC, "Useful when".** The 08:30-09:30 ET bucket was presented as a useful scope. It has n 26 and +15.4 ± 9.2 pp (1.7σ, not significant), and it contains the scheduled 08:30 releases that "Fails when" excludes. It is no longer offered as a scope.
12. **WYK-X2 notes.**
    - The 1H scope check overlaps the study's 1H windows (A: NQ 2024-26; B: CME 2025-03 → 2026-04).
    - Power is adequate: about 54 NQ events per quarter gives about 600 over 3 years.
    - R10 deliberately did not run the test, to keep the hold-out unused.
13. **Spring: "no edge" made precise.** Each cell's CI spans about ±5.5-8 pp. The data rule out large practitioner edges, not a 2-4 pp effect.
14. **WYK-X1 and WYK-X4 power** (§3 and §8). TOST at ±3 pp needs n ≳ 660-770 decided events to pass at a true 0, about 2,100-2,400 for 80% power, and about 1,300 per tercile for WYK-X4. The declared samples are far smaller. A non-significant TOST must therefore not be read as evidence for an edge, and the zero-weight design is the default regardless.
15. **WYK-X1 and WYK-X4 samples.** BTC 1H 2023-25 was inside the study's BTC 2017-25 set, so it is a re-test, not a hold-out.
16. **Effort vs result.**
    - `percentile_500` contradicted the entry's own "lookback ≤ 300" and the study's `max_bars_back` note. Changed to W = 300, na until warm.
    - Added the sub-minute-chart overflow of the same-slot buffer: 15-second bars need 110,400 floats, over the 100,000 cap.
17. **Coil formula.** Added v2's zero-range guard (overlap := 0 when max H = min L).
18. **`max_bars_back` line reference.** Corrected from line 32 to line 31.
19. **§6 DST.** "2-3 weeks each spring and autumn" is wrong for autumn. The US/EU offsets differ by about 3 weeks in March and about 1 week around late October / early November.
20. **WYK-X2 table row.** "≤ 5m" became "5m", and "AR50 touched" became "AR50 traded through (strict)".

**Classification and honesty check.**
- E/A/D/C letters are otherwise appropriate. Every participant claim (accumulation, composite operator, absorption, "strong hands") is already C or L5 and excluded from outputs.
- No score is called a probability. The only probabilities are G, now labelled a model value, and the study's empirical hit rates, which carry sample sizes.
- No web source was opened by R10. Literature statuses are inherited from the study reports, as the document states.

**Residual concerns (not fixed; for Phase 4/6)**
1. **The climax bit rests on one 3-month CME 5m block.** Until WYK-X2 runs on NQ 2022-25 5m, CLXREV and CLXEXT should not even be built as ledger bits. The doc already says RESEARCH-ONLY, which is correct. Its effect size will probably shrink on held-out data (winner's curse, and a post-hoc session split).
2. **The study's SEs** (√(0.22/n)) ignore the null's sampling variance (+8%) and the overlap of events within a range. They are slightly optimistic. Settings that share data are robustness checks, not replications, as the study itself says.
3. **Hold-out contamination risk.** NQ 1m 2022-25 is now the declared hold-out for WYK-X1, X2, X3 and X4, and for AMT-X1, X5 and X9. Each pre-registered run spends it once. A shared registry of which experiment has touched which data is needed (E5 statslib), or later experiments will lose their held-out status without anyone noticing.
4. **One range object.** "One range object, owned by STRUCT" is stated but not specified. Phase 4 must define how the climax-anchored box and RB-S coexist on the same price region (priority, merge, or "one per region"). Otherwise the honesty ledger could grade the same sweep under two names.
5. **Same-slot median volume** needs a robust minimum-sample rule (R10 suggested ≥ 10 of 20 slots). Holidays and half-days break slot alignment; that needs a test fixture in WYK-X0.
6. **The WYK-1 ±5.5 / ±9 point figures** are maxima under v2's weights. APEX's DOL rebuild (03) may drop the density pillar, in which case WYK-1 reduces to "do not port". That depends on the 03 decision, not on this document.
