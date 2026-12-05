# 07 · Auction Market Theory, Market Profile and Volume Profile

Author role: R3b, Wyckoff and auction-market specialist. Spec coverage:
- APEX_ULTIMATE_SPEC section 6: balance, imbalance, acceptance, rejection, initiative and responsive buying and selling, failed auctions, value migration, range extension, market rotation, trend-day behaviour, opening-auction behaviour.
- Section 2.2: Auction Market Theory, Market Profile, Volume Profile.
- The volume-at-price, POC and value-area items of section 7.

APEX ∞ (governing) adds Part II §4, §4.1 and §4.2 (excess, trend auctions, opening-range dynamics, single prints, poor highs and lows, developing value area and POC, the TPO vs volume-at-price distinction, and fixed-range, visible-range, session and composite profiles). It places the material in Module 11 (Auction Engine), with the profile computation in Module 10 (Volume Engine), and in the KB folder `05_AUCTION_THEORY/`. The Wyckoff half of spec section 6 is in `06_wyckoff.md`.

**How to read the evidence tags**
- **[R3b-Tn]** is a test the R3b role ran in this session, on the project's local data. Scripts and raw outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r3b_tools/`. Run each with `python3 -I <script>` in a venv that has numpy and pandas (`scratchpad/venv_E10_volume_vwap/bin/python3` works).
  - **T1** `r3b_profile_fidelity.py` → `out_r3b_profile_fidelity.txt`. Proxy fidelity of bar-built profiles; mechanics only, no outcome. It was written by an interrupted earlier R3b pass. In this pass I re-read the code (definitions, time zones, session keys, VA algorithm) and re-ran it: the output reproduced byte for byte (`out_r3b_profile_fidelity_rerun.txt`).
  - **T2 / T3** `r3b_open_types.py` → `out_r3b_open_types.txt`. Dalton open types and IB range extension against driftless geometry. Written this session, with the definitions fixed in the docstring before the first run.
  - **T2b** `r3b_open_types_dirsplit.py` → `out_r3b_open_types_dirsplit.txt`. A post-hoc direction split, declared after seeing T2 and labelled as such.
- **[study: key]** is a number from a combined study report (`brief/study/<key>.final.md`). That study's researcher B replicated it unless the tag says "A only". The main source is `amt_profile.final.md` (CME 1H 2025-26 and 1-minute 2026, BTC 1H 2017-25, week-clustered SEs).
- **[study-verified]** means a study report says it re-opened the source. **[unverified]** means nobody in the project did. **No web source was opened in this session.** Pine statements cite the local docs mirror (`scratchpad/docsrc/jabez4jc_pinescriptv6/`) and are marked **[docs]**.
- Line numbers refer to `brief/baseline_v2.pine` (frozen DOL Engine v2, 2,448 lines). I spot-checked lines 202-207, 978-984, 1384-1424 and 1943-1948 in this session.
- **R10 review:** 2026-11-30. An independent red-team pass applied corrections in place and kept this structure. **[R10]** marks a correction or a check by that pass. R10 re-ran R3b-T1, T2/T3 and T2b in the same venv, and all three outputs reproduced byte for byte. Each change and the residual concerns are listed in "Red-team review (R10)" at the end. R10's scripts and outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_wyk_amt_tools/`.

**Datasets used by R3b-T1..T3**

| ID | Data | Period | Sessions | Notes |
|---|---|---|---|---|
| NQ-P | NQ 1-minute, back-adjusted continuous (`i2/dl/.../Dataset_NQ_1min_2022_2025.csv`) | 2022-12-26 → 2025-12-11 | 735 RTH (T1); 719 with ≥ 14 prior sessions (T2/T3) | ET, close-labelled, shifted −1 min to bar-open time (as E10) |
| CME-R | ES, NQ, YM, RTY 1-minute (`study/amt_data/cme/`) | 2026-01-20 → 2026-04-15 | 45 days × 4 symbols = 180 rows | UTC, open-labelled (first bar after the halt is 23:00 UTC = 18:00 ET; checked) → ET |
| 1S | 6E, 6B, MBT 1-second OHLCV bars (`study/smt_data/cme/`) | 2026-03-08 → 04-15 (MBT → 03-27) | 17 / 23 / 9 CME days | Not a trade tape; most 1-second bars span 0-1 tick |

---

## 0. Notation and the knowable-at convention

- Bar t: O_t, H_t, L_t, C_t, V_t. τ = `syminfo.mintick`. A_t = Wilder ATR(14). **ADR14** = mean of the prior 14 RTH (or session) ranges, known at the session open.
- **Session** = the auction window being profiled. RTH 09:30-16:00 ET for US index futures and equities. The CME day 18:00-17:00 ET for a "full-session" profile. 00:00-24:00 UTC for crypto. A user-defined window for FX. Sessions are defined in the exchange time zone with IANA strings, never in the chart's local time (APEX ∞ §14).
- **Profile** p(r) = volume (VP) or TPO count (time-price opportunities, MP) in row r. Row height h, in ticks or price units.
- **POC** = argmax_r p(r). Ties go to the row nearest the profile midpoint (the CQG rule). **VA(70%)** = grown from the POC row by adding the larger adjacent row one row at a time until ≥ 70% of the total; ties go to the upper row. [R10] This is the one-row rule most platforms use. The CBOT/Sierra Chart original compares *pairs* of rows, and the two rules give different VAH/VAL on the same profile (R10 check C12; study: amt_profile §1.5). R3b-T1/T2 used the one-row rule with the CQG POC tie rule (checked in the code). **VAH** / **VAL** = the upper edge of the top VA row / the lower edge of the bottom VA row.
- **A period** = 09:30-10:00 ET; **IB** (initial balance) = 09:30-10:30 ET (A + B periods). Vendors differ: tradeify's "IB" is the first two hourly periods 09:00-11:00 [study: amt_profile §1.11].
- **K@t** = knowable at the close of bar t (`barstate.isconfirmed`). A completed-session statistic (POC, VA, single prints, poor high) is K@ the last bar of that session. A **developing** statistic is K@ each bar close as a *provisional* value and must be labelled "developing".
- **Geometry** G = (C − S)/(T − S): the probability of touching T before S for a driftless continuous-path model. [R10] It is a model value, not an empirical frequency. With strict trade-throughs on a tick grid, the effective levels move by one tick. For OD's close-to-extreme cases that lowers the true G by about 1-2 pp, which makes R3b-T2's excess slightly conservative (R10 check C10). **Fill − mirror**: P(touch level ℓ) − P(touch the level mirrored about the current price). Under a driftless walk both differences are 0.
- **Distance-matched baseline S(d)**: the empirical probability that the K-bar excursion exceeds d ATR in that direction, conditioned on clock time (and, after B7, on the volatility state). Unmatched baselines manufacture −6 to −11 pp edges (clock) and ±6-8 pp edges (volatility state) [study: amt_profile §0.8].

---

## 1. Scope and role in APEX

**The central finding.** Auction Market Theory (AMT) is the best *organising* language for intraday price behaviour that this project studied. Its *predictive* claims mostly fail against distance-matched baselines. In tradeify's words, quoted in the study, "market profile is a strong way to organise a session and a weak way to predict one" [study: amt_profile §1.1].
- **Profile levels are reached at random-level rates:** prior POC, VAH and VAL, naked POCs, IB and overnight extremes, poor highs and lows. Verified on CME, BTC and an independent QQQ/SPY replication [study: amt_profile §0.1, §0.6].
- **AMT bias rules carry no information beyond distance:** value migration, close vs POC or VA, the 80% rule, and composite "look above / below and fail" [study: amt_profile §0.4].
- **Acceptance outside value does not mean continuation.** The sign flips between CME (−4.3 pp) and BTC (+2.3 pp) [study: amt_profile §0.5].
- **The dominant bar-level effect is the volatility state, not profile structure:** a ±6-8 pp swing in hit rates by volatility tercile [study: amt_profile §0.3].
- **Two small, internally consistent effects survive:**
  - **LVNs are crossed faster than HVNs** (+7.9 pp [+0.5, +15.8], n 794, a public NQ practitioner study known only through a secondary write-up; A: LVN rows 7-9% more volatile at 15 minutes, equal at 1H) [study: amt_profile §0.7, X15, E-OWN-8].
  - **The POC is reached from inside the value area** slightly more often than a random level (+1.9 pp CME, +2.0 pp BTC; weak).
- **New this session [R3b-T2].**
  - On NQ 2022-25 (n 719 sessions), an objectively classified **open-drive** takes its A-period extreme before the opposite one more often than geometry: **+6.2 ± 2.2 pp (n 134)**, symmetric for up and down drives.
  - Directional opens **outside the prior day's range** show **+6.2 ± 2.0 pp (n 197)**.
  - Neither replicated on the short 2026 CME block (OD −5.4 ± 7.0 pp, n 28; underpowered). With about 13 primary cells tested, the grade is **weak**.
- **[R3b-T3]** A **failed IB extension** reaches the opposite IB extreme *less* often than geometry (−8.3 ± 3.6 pp, n 155). "Failed auction → other side" is not supported.
- **[R3b-T1]** Bar-built volume profiles are accurate enough for context only when built from ≤ 5-minute intrabars. Close-only allocation is poor, and a TPO profile is a different statistic from a volume profile. [R10] "Accurate enough" is a median statement. Even 5-minute intrabars leave a p90 POC error of 0.42 (6E) to 1.40 (6B) hourly-bar ranges against 1-second references. The NQ figures are measured against a 1-minute uniform profile, not a trade tape, so they understate the true error.

**So APEX treats AMT as follows:**
1. A **context and vocabulary layer**, all at evidence level L2/L3. It covers session or composite profile estimates (POC, VA, LVN), IB, open location, open type, value relationship, acceptance state, day-type-so-far and balance state. All are labelled as **estimates from OHLCV** and are OFF the chart by default.
2. **Zero fixed weight** in direction, draw or setup scores. Each AMT feature that the evidence leaves sign-unstable enters the calibration ledger as a zero-prior bit, learned per chart with the **cohort-demeaned (within-snapshot) estimator** (AMT-2). That estimator is the most valuable methodological contribution of this domain, and it applies to every ledger feature.
3. **Fixes to DOL v2:** the volume-profile path multiplier (AMT-1), the LVN display (AMT-4), and the silent failure when a symbol has no volume (AMT-5).

**Modules fed** (APEX ∞ numbers; short names as in the sibling documents):
- **VOLUME (M10).** Profile construction: source bars, rows, POC, VA, LVN/HVN, the time-at-price fallback, and data-quality flags.
- **AUCTION (M11).** Value relationship and migration, acceptance and rejection states, initiative or responsive location labels, IB and range extension, open location and open type, rotation factor, day-type-so-far, balance proxy.
- **SESSION (M12).** RTH and session windows, the A and IB periods, DST-safe clocks, half-days.
- **REG / VOL (M16 / M09).** The balance/imbalance proxy is the REG state (efficiency × volatility). AMT only names it.
- **DOL (M17).** AMT-1 path-cost fix; LVN_BAR, IN_VALUE and the other profile bits via CAL.
- **CAL (M21).** AMT-2 cohort-demeaned lifts; AMT ledger bits and rows.
- **VIS / ALERT / DIAG (M25 / M24 / M26).** Optional VA and POC lines, LVN zones, an AMT context row; acceptance and open-type alerts.

### 1.1 What DOL Engine v2 does today
- **Composite 1H volume profile** (978-1015, 1052-1057, 1384-1424, 1900-1909).
  - Data: the last `lvnHours` = 120 hourly bars, from `request.security("60")` with `[1]` and `lookahead_on` on charts ≤ 1H, or `request.security_lower_tf` on charts > 1H.
  - Allocation: 60% of each hour's volume flat over its range, 40% over its body.
  - Rows and smoothing: 48 rows, 1-2-1 smoothing.
  - Non-repainting [study: amt_profile G1].
- **Path cost** (1945-1947): ×1.10 if the mean profile volume between price and the target is < 0.6 of the mean, ×0.85 if > 1.4. It is **wrong**:
  - 63-86% of the "thin" class are targets beyond the profile, clamped onto tail rows by `f_row` (570-571);
  - in-range thin paths rank *worse* on CME;
  - thick is null or positive [study: amt_profile G7].
- **LVN zones** (2250-2287), off by default. Threshold runs < 0.30·peak. They have three defects: no distance limit; an LVN straddling the price is never drawn; and the README/tooltip says thin paths "accelerate to targets" [study: amt_profile G6].
- **No POC, VA, IB, open type, value state or TPO.** With zero or na volume every profile feature silently switches off (997, 1007) [study: amt_profile G1].

### 1.2 What OHLCV cannot know (applies throughout)
- **Volume at price.** A bar records only that V units traded somewhere between L and H. Any profile from bars is an allocation *assumption* (uniform, range/body split, close-only). Only tick data or exchange footprints show where volume traded. Pine's `request.footprint()` gives per-bar footprint rows, but only on Premium/Ultimate plans and with one call per script [docs: `reference/request.md`, `writing_scripts/limitations.md`].
- **Aggressor side.** Initiative and responsive buying are defined by *who initiated* trades and *where relative to value*. Bars show neither. APEX's initiative/responsive labels are **location labels** (where price traded and was accepted relative to prior value), not order-flow facts.
- **Other-timeframe participants** (Dalton's OTF). Their presence is inferred from range extension and acceptance. Their identity and intent are L5 interpretations.
- **TPO vs volume.** The two are different statistics. They agree on the broad shape but disagree on POC by a median 0.15 (NQ) to 1.00 (MBT, n 9) hourly-bar ranges [R3b-T1; R10: the range was given as 0.15-0.84, which omitted MBT]. Platforms also disagree with each other: changing VA 70% → 80% moved the ES VAH on 31 of 49 sessions, and changing the tie rule moved it on 10 of 49 [study: amt_profile §1.2].

---

## 2. Classification table

E = established market mechanics or exchange documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested or unsupported by tests. The letter grades the claim APEX would rely on.

| Concept | E/A/D/C | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Two-way auction, price discovery, opening/closing auctions | E | strong (exchange mechanics) | n/a (mechanism) | Exchange call auctions are documented; continuous trading is a double auction. [R10] No feature entry here by design: opening and closing auctions are owned by `01_market_mechanics.md` ("Opening and closing auctions"), order-book mechanics (APEX ∞ §4 "competitive auctions") by `02_market_microstructure.md` §3.3-3.5, and the APEX "price discovery" state (no pool within `maxATR`) by study price_action PA-1, through the shared leg engine of `04_market_structure.md` (FCST/DOL price-discovery projections) |
| Balance vs imbalance | D (as profile reading); A for the measurable proxy (volatility clustering) | moderate (proxy) | proxy (REG state) | The volatility state carries the measurable content |
| Acceptance vs rejection | D / C | moderate evidence of no continuation edge | yes (N closes / time beyond) | CME −4.3 pp vs BTC +2.3 pp after acceptance |
| Initiative vs responsive activity | D | none (as order flow); weak (location) | proxy (location only) | Aggressor side is unobservable in OHLCV |
| Failed auction (look above/below and fail, 80% rule) | C | moderate evidence against | yes | 80% rule ≈ base rate; failed IB extension −8.3 pp [R3b-T3] |
| Value migration (two-day VA relationship) | C (as bias); D (description) | moderate evidence of no information | yes | χ² 1.05; VA does not overlap 42% of days |
| Range extension beyond IB | A (descriptive statistics, large n; Brownian-range logic); D for Dalton's OTF reading; C as continuation [R10: was E/D; a break rate is a statistic, not exchange mechanics] | moderate (descriptive); C as continuation | yes | IB broken on 96-98% of days; accepted extension −3.8 pp [R3b-T3] |
| Rotation / rotation factor | D | none (untested) | yes | "Both sides raided" (C2) has weak price-only and TICK support |
| Trend day / day types (Dalton) | D (taxonomy); A for intraday momentum | intraday momentum exists (SPY 1993-2013, R² 1.6% in sample / 1.2% out of sample) but is not usable: 0 of 14 MNQ families pass after costs. Graded moderate (exists) / none (usable) in ict_time E10 [R10: was "strong but small"] | yes (ex post); proxy (live) | Day type is known at the close; the live version is a state |
| Opening auction: open location vs prior value | D | weak | yes | Directional opens outside the prior range +6.2 pp on NQ-P only [R3b-T2] |
| Open types (OD, OTD, ORR, OA) | D | weak (one dataset, unreplicated) | yes (rules are arbitrary) | First project statistic (none published): OD +6.2 ± 2.2 pp (n 134 decided) [R3b-T2] |
| Initial balance (IB) and extensions | E/D (descriptive) | moderate (descriptive) | yes (≤ 30m charts) | IB extremes reached at random-level rates |
| Opening range (OR) | D | moderate null as direction | yes | Owned by 03 F03; used as a unit |
| TPO profile (Market Profile) | E (definition, CBOT) | n/a (construction) | yes (from ≤ 30m bars) | Different statistic from VP |
| Volume profile (session, composite, fixed, visible range) | E (definition) | n/a; fidelity measured [R3b-T1] | proxy (allocation assumption) | Needs ≤ 5m intrabars for POC precision |
| POC / developing POC | C (as magnet or bias) | moderate evidence of no edge | proxy | Prior POC 83.6% vs 84.7% random; dPOC direction −0.5 pp |
| Value area / developing VA | C (as target); D (context) | moderate evidence of no edge | proxy | POC from inside the VA +1.9 / +2.0 pp (weak) |
| HVN / LVN | D for the bar-scale speed claim APEX would use; A only for the book-scale mechanism (Farmer et al. 2004, not re-opened in the project) [R10: was A]; C for "LVN rejects" | weak (speed +); none (rejection, HVN pull) | proxy | Faster through LVNs than HVNs +7.9 pp (secondary write-up); rejection +0 to +2.5 pp |
| Single prints / tails (excess) | D / C | weak | proxy (TPO, tick rows) | Fill statistics have no baseline |
| Poor highs / poor lows | C | weak (null) | proxy | +1.0 pp [−2.8, +4.8] vs tailed extremes |
| Naked (virgin) POC | C | moderate evidence of no edge | proxy | The "85% revisited" figure is a distance artifact |
| Profile shapes (P, b, D, double distribution) | D / C | none | proxy | "Balanced target" −2.4 / −1.9 pp |
| Overnight inventory / overnight high-low | D | moderate null (as target) | yes | Owned by 03 F02 |
| Market internals (TICK, ADD, VOLD) as auction participation | A (contemporaneous); C (predictive) | strong (contemporaneous), none (predictive) | proxy (US index only; data delay) | Balanced TICK tape → both sides raided +6.2 pp, weak |

---

## 3. Features

### Balance and imbalance
- **Classification:** D as a profile reading; A for the measurable proxy (volatility clustering and mean reversion of volatility; efficiency/trend states); evidence grade moderate for the proxy, none for profile-shape-based balance. APEX ∞ level: L4 (model-derived state).
- **Definition:** **Balance** is two-sided rotation around a fair price, with a bell-shaped ("D") profile. **Imbalance** is a one-sided, directional search for new value, with an elongated profile and thin areas (Steidlmayer, CBOT 1985; Dalton, *Mind Over Markets* 1990) [study: amt_profile §1.1].
- **Market mechanism:** In balance, responsive participants fade the edges of perceived value and inventory turns over. In imbalance, one side (Dalton's other-timeframe participants) has a new view of value and accepts trade away from the old value. The measurable signature is efficiency of movement and the volatility state, not the profile's shape.
- **Mathematical implementation:** APEX does **not** build a separate profile-based balance detector. It names the REG state of `09_volatility.md`:
  - **Efficiency axis:** ER_n = |C_t − C_{t−n}| / Σ|ΔC| over n bars, with adaptive thresholds and hysteresis (REG).
  - **Volatility axis:** v_t = ln(ATR_fast/ATR_slow) or the deseasonalised variance level (VOL).
  - **AMT naming (display only):**
    - "BALANCE" = REG RANGE with V-state compressed or normal;
    - "IMBALANCE ▲/▼" = REG TREND± (efficiency above the trend threshold, with dwell);
    - "TRANSITION" = REG MIXED.
  - K@ the REG state's confirmation bar (hysteresis included).
  - Optional profile descriptor for the tooltip: the session profile's kurtosis-like concentration κ = (VA width ÷ session range). Small κ (≤ 0.4) = concentrated ("D"), large = elongated. K@ session end (completed) or each bar (developing). [R10] For reference, a normal-shaped profile truncated at ±3σ gives κ ≈ 0.35 and a flat profile 0.70, so 0.4 is a plausible cut (R10 check C13). κ = na when the session range is 0 or the profile has fewer than 3 rows.
- **Required data:** OHLC (REG); volume or time for the optional κ.
- **Pine v6 availability:** Already computed by REG/VOL; a label mapping. Feasible.
- **Proxy limitations:** "Two-sided trade" is inferred from price paths. A quiet trend and a balance can share low volatility. The profile shape depends on the allocation assumption and the row size.
- **Useful when:** context; selecting which setup families are allowed (range vs trend setups) in SETUP, through REG.
- **Fails when:** a separate "balance" vote is added on top of REG (double counting). Profile width as a balance key: the composite range width in ATR looked predictive pooled, but it is fully absorbed by the volatility ratio (BTC +0.07 n.s.; CME −0.21 n.s.) [study: amt_profile B7].
- **Validation experiment:** owned by REG (`09_volatility.md`, E4). The AMT-specific question is AMT-X7: does adding κ to the REG state change the distance-matched P(both nearest pools raided within H)? Pass: LOO log-loss improvement ≥ 1% with a day-block bootstrap CI excluding 0 on ≥ 2 asset classes. Otherwise κ stays a tooltip value.
- **Existing evidence:**
  - Volatility tercile: hit vs base +2.9 / −1.7 / −5.3 pp (CME), +6.1 / −1.9 / −7.7 pp (BTC); z up to −12 [study: amt_profile B7].
  - Ranges (low ER, high CHOP) do not raise P(both sides raided); compression does at 15m/1H [study: quant_regime, via 04_market_structure].
  - Price-only trend state: the pool on the 60-minute trend side is taken first +5.9 pp [+0.4, +11.0] in the strongest efficiency tercile (n 1,805 bars, 37 days) [study: x1_internals T5].
- **APEX recommendation:** **INCLUDE-CORE** as a *name* for the REG state in the AUCTION context row (no new computation, no weight). Redundancy: REG (M16) owns the state. Profile κ and range width must not be a second balance input.
- **Sources:** study: amt_profile §1.1, §1.16, B7; study: x1_internals T5; `09_volatility.md` (REG, VOL); Steidlmayer (CBOT 1985) and Dalton (1990) [study: definitions].

### Acceptance and rejection
- **Classification:** D / C; evidence grade: moderate evidence that acceptance carries no continuation edge (the sign flips across asset classes). APEX ∞ level: L3 (event).
- **Definition:** **Acceptance** = time and volume build at new prices: ≥ 2 consecutive 30-minute TPO periods beyond a reference, or ≥ 1 hour of trade there, or the developing POC migrating there. **Rejection** = prices visited only briefly (tails, single prints, LVNs) [study: amt_profile §1.1].
- **Market mechanism:** Acceptance means participants are willing to transact at the new price, so value has moved. Rejection means the probe found no counterparties willing to continue, and responsive traders pushed price back.
- **Mathematical implementation:** For a reference R (VAH/VAL, prior high/low, IB extreme, range edge) and side s:
  - **Acceptance (close count):** n_acc = consecutive closes with s·(C − R) > 0, counted on the **acceptance clock**: 30-minute closes on intraday charts (`request.security(sym, "30", close[1], lookahead_on)` on charts < 30m, or every bar's close on ≥ 30m). ACCEPTED when n_acc ≥ N_acc (default 2, the TPO rule). **K@** the N_acc-th close.
  - **Acceptance (time share):** the share of the last M chart bars whose *close* lies beyond R ≥ 0.6 for M equivalent to 60 minutes. **K@t.**
  - **Developing-POC migration:** dPOC beyond R. **K@t** (provisional).
  - **Rejection** = a probe (H_t > R for s = +1) whose close returns inside (C_t ≤ R) and that is not followed by acceptance within N_acc periods. This is the **same event** as a sweep and reclaim in `03_liquidity_theory.md` F19; AMT only names it.
  - The study's composite form (B4): ≥ 3 hourly closes beyond the composite VA = "accepted"; 1-2 = "probe" [study: amt_profile B4].
- **Required data:** OHLC; a 30-minute clock (SESSION) for TPO-style counts.
- **Pine v6 availability:** One `request.security` at "30" (or reuse an existing one). A few `var` counters per reference. Feasible.
- **Proxy limitations:** Closes beyond a level do not show that "value" moved, i.e. that volume built there. The time-share form ignores volume. On volume-less symbols it is the only form.
- **Useful when:** lifecycle states "Accepted beyond" vs "Rejected" for pools and range edges (shared with 03 F18); the AUCTION context row ("VALUE ▲ accepted above (4h)").
- **Fails when:** read as "continuation is likely". On CME, targets further from value after acceptance are reached *less* often within the same bar (−4.3 pp at 120 h); on BTC *more* (+2.3 pp) [study: amt_profile B4].
- **Validation experiment:** AMT-X5 (ledger bit EXT_FROM_VALUE; cohort-demeaned lift, per chart). Global test on held-out NQ 1H 2022-12 → 2025-02 [R10: was "2022-25", but the study's CME 1H data starts 2025-03-21, so March-December 2025 is not held out]: within-snapshot lift of targets away from value after acceptance. Pass for a fixed rule: same sign and |lift − 1| ≥ 0.03 with CI excluding 1 on ≥ 2 asset classes. Expected: fails (sign-unstable), so the bit stays learned per chart.
- **Existing evidence:**
  - Within-bar, accepted (≥ 3 closes beyond the VA): CME 48 h −2.7 pp (z −1.4), 120 h −4.3 (z −2.0), 240 h −3.2 (z −1.5); BTC 120 h +2.3 (z +1.6). Probe (1-2 closes): CME −1.7 / +1.3 / +0.8; BTC +4.0 (z 1.95) [study: amt_profile B4].
  - Pooled vs within-snapshot lift for EXT_FROM_VALUE: 0.917 / 0.971 (CME 48 h) … 0.964 / 1.030 (BTC) [study: amt_profile B6].
  - [R3b-T3] Accepted IB extension at 11:00 → 2× IB level before the IB midpoint: −3.8 ± 3.7 pp (n 167, NQ-P); −7.8 ± 9.6 pp (n 34, CME-R).
  - Breakouts by close come back inside within 5 bars 53-62% of the time (null 48-53%) [study: price_action T4].
- **APEX recommendation:** **INCLUDE-CORE** as lifecycle states (shared with 03 F18), with zero direction weight. **INCLUDE-OPTIONAL** as the EXT_FROM_VALUE ledger bit under AMT-2. Redundancy: STRUCT ACCEPTED/FAILED (04), LIQ lifecycle (03 F18), sweep-and-reclaim (03 F19). One state per level.
- **Sources:** study: amt_profile §1.1, B4, B6; study: price_action T4; [R3b-T3]; `03_liquidity_theory.md` F18-F19; `04_market_structure.md` (failed breakouts with acceptance).

### Initiative and responsive activity
- **Classification:** D; evidence grade: none as order flow (unobservable); weak for the location-based proxy (one dataset, R3b-T2). APEX ∞ level: L3 as a location label; L5 if worded as "buyers took initiative".
- **Definition:** Buying above value is *initiative*; buying below value is *responsive*. The mirror holds for selling. Responsive activity at the value edges keeps balance; initiative activity beyond value starts an imbalance [study: amt_profile §1.1].
- **Market mechanism:** Initiative participants accept worse prices to transact because they believe value has changed (information or inventory need). Responsive participants provide liquidity at prices they consider cheap or rich relative to value.
- **Mathematical implementation:** Location-based only (the aggressor side is unavailable). With prior value [VAL₀, VAH₀] (completed prior session; K@ that session's end):
  - **INITIATIVE ▲** when price is ACCEPTED above VAH₀ (acceptance entry), or the session opens above VAH₀ and the A period does not trade back inside the VA.
  - **RESPONSIVE ▲** when price probes below VAL₀ and is then ACCEPTED back inside [VAL₀, VAH₀] (2 closes on the 30-minute clock).
  - Mirrors for ▼. **K@** the acceptance close.
  - The optional candle-direction "delta proxy" (signed volume by close location) belongs to VOLUME (E10 Q4). It is not used here, because it is not aggressor data.
- **Required data:** OHLC and the prior session's VA (VOLUME), or the prior range when there is no volume.
- **Pine v6 availability:** Feasible (reuses the VA and acceptance states).
- **Proxy limitations:** The label says where price was accepted, not who initiated the trades. It cannot separate a short squeeze (responsive buyers covering) from new initiative buying.
- **Useful when:** describing the session in AMT terms; as a stratum in the ledger.
- **Fails when:** treated as order-flow truth, or as a direction vote.
- **Validation experiment:** AMT-X1 (below) includes open location vs prior value. A dedicated test of "initiative acceptance → continuation" is the same as AMT-X5.
- **Existing evidence:**
  - [R3b-T2] NQ-P, directional opens (OD/OTD/ORR), A-extreme race vs geometry, by open location:
    - outside the prior range +6.2 ± 2.0 pp (n 197; up +6.1 ± 2.7, down +6.3 ± 3.0);
    - outside the VA but inside the range +4.3 ± 2.9 (n 113);
    - inside the prior VA −1.2 ± 2.8 (n 155).
  - CME-R: outside the range −5.1 ± 5.0 (n 74); inside the VA +4.5 ± 3.8 (n 34). Not replicated.
  - Composite failures and acceptance are null or sign-flipping [study: amt_profile B3, B4].
- **APEX recommendation:** **INCLUDE-OPTIONAL** as a location label in the AUCTION context row ("initiative ▲ (location)"), worded as location, never as order flow. Zero weight. Redundancy: the acceptance state and open location (same inputs). Do not count the label, acceptance and open location as three confirmations.
- **Sources:** study: amt_profile §1.1, B3, B4; [R3b-T2], [R3b-T2b]; `E10_volume_vwap.md` Q4 (delta proxies).

### Failed auction (look above / below and fail; the 80% rule; failed IB extension)
- **Classification:** C; evidence grade: moderate evidence **against** the claim (several independent tests, including a new one). APEX ∞ level: L3 event.
- **Definition:**
  - Dalton: a failed auction is an attempt to auction beyond a reference (VA edge, prior extreme, IB) that finds no acceptance and returns, after which the market is expected to auction toward the other side.
  - The **80% rule**: open outside the prior VA, then two consecutive 30-minute periods back inside → "80%" chance of reaching the opposite VA edge. Its attribution to Dalton Capital "Profile Reports" is unverified [study: amt_profile §1.13].
- **Market mechanism:** Trapped breakout traders exit, and responsive traders extend the move back through value. Equally plausible: the probe released the stops, and price continues to diffuse.
- **Mathematical implementation:**
  - *Composite look above/below and fail* (study B3): 1-3 hourly closes beyond the composite VA, then a close back inside. **K@** that close. Outcome: the far VA edge within 30 bars, vs a clock-hour baseline.
  - *80% rule* (E16 RG_VAROT form): a close below VAL_p earlier in the day, then two consecutive closes inside [VAL_p, VAH_p]. **K@** the second close. Target VAH_p.
  - *Failed IB extension* [R3b-T3]: by 11:00 ET a one-sided IB break (high > IBH, low ≥ IBL), with C_11 back inside the IB. Race from C_11: target = the opposite IB extreme; stop = the broken extreme + 0.25·IBR; to 16:00. Geometry baseline. **K@** the 11:00 close.
- **Required data:** OHLC, plus prior VA (VOLUME) or IB (SESSION).
- **Pine v6 availability:** Feasible (state flags per reference).
- **Proxy limitations:** "Failure" by closes is a definitional choice: 1-3 closes and 30-minute vs hourly periods give different event sets.
- **Useful when:** naming the event; lifecycle "Rejected"; ledger rows.
- **Fails when:** used as a rotation trade toward the other side.
- **Validation experiment:** AMT-X3. On held-out data (ES/YM/RTY 1-minute ≥ 2 years, if obtained; otherwise later NQ), test failed IB extension → opposite IB extreme vs geometry. H0: excess ≥ 0 (the claim). Pass for keeping "no rotation rule": excess ≤ 0 with CI upper bound < +2 pp.
- **Existing evidence:**
  - 80% rule: tradeify (hourly 2-period version) reached the far edge 9/36 (25.0%) ES and 9/32 (28.1%) NQ, against base rates of 28.7% / 27.2%. 30-minute version: ES 2/5, NQ 0/8 [study-verified: amt_profile X3].
  - A's own test: 61.9% vs 54.0% matched baseline (n 42, z 1.2) [study: amt_profile E-OWN-4].
  - Composite look above / below and fail → far VA edge: CME −2.9 / +3.4 pp (n.s.; n 214 / 220); BTC −4.0 (z −2.1; n 585) / −11.1 (z −5.6; n 526) [study: amt_profile B3].
  - [R3b-T3] Failed IB extension → opposite IB extreme: **−8.3 ± 3.6 pp (n 155, NQ-P; hit 0.361 vs geometry 0.445)**; CME-R −2.9 ± 8.3 (n 47).
  - Brooks's failed breakout → other side of the range at geometry: 1H +1.8 ± 0.8 pp (n 3,198), 5m −1.7 ± 0.8 (n 3,065) [study: price_action B3].
- **APEX recommendation:** **EXCLUDE** as a rule or rotation target. The *event* is kept as the lifecycle state "Rejected / failed break" (03, 04), with zero weight. Redundancy: failed breakout (04), sweep-reclaim (03 F19), Wyckoff spring/UT (06). It is one object.
- **Sources:** study: amt_profile §1.13, X3, X4, E-OWN-4, B3; study: price_action B3; [R3b-T3]; `E16_setups.md` RG_VAROT (definition only; results not quoted).

### Value migration (two-day value-area relationships)
- **Classification:** C as a bias; D as a description; evidence grade: moderate evidence of no information. APEX ∞ level: L3 (relationship), L4 if turned into bias.
- **Definition:** Dalton's six relationships between today's and yesterday's VA:
  - higher (VAL₁ > VAH₀): bullish;
  - overlapping-higher: moderately bullish;
  - inside: balance, breakout pending;
  - outside: balance;
  - overlapping-lower: moderately bearish;
  - lower: bearish [study: amt_profile §1.6].
- **Market mechanism:** Value moving up means participants accept higher prices. The question is whether that persists beyond what price momentum already encodes.
- **Mathematical implementation:** On completed sessions (**K@** the session's last bar), compute rel ∈ {higher, ovl-higher, inside, outside, ovl-lower, lower} from the two VAs. A **developing** relationship uses the developing VA at bar t (provisional; labelled). "Volume migration" (APEX ∞ §4.2) = the change of the developing POC over the session, in ADR units, K@t.
- **Required data:** Session VAs (VOLUME); time-at-price VAs when there is no volume.
- **Pine v6 availability:** Feasible (two VA triples in `var`).
- **Proxy limitations:** The VA depends on the platform rules (VA %, tie rule, rows, source bars). Estimated VAs move by several ticks under small rule changes [R3b-T1; study: amt_profile §1.2].
- **Useful when:** session-summary context; ledger stratum.
- **Fails when:** used as a bias. The prior-day extreme taken first is explained by the log distance ratio (logit z 16.5), and value migration adds χ² = 1.05 (df 2) [study: amt_profile E-OWN-10].
- **Validation experiment:** none new (moderate null). If it is wanted, add rel as a stratum of the day-level PDH/PDL race in SESS-1's calibration (session_stats).
- **Existing evidence:**
  - χ² = 1.05 (value migration), 0.17 (close vs POC), 5.58 (close vs VA, mean-reverting signs) on 1,273 sessions [study: amt_profile E-OWN-10].
  - The VA did not overlap the prior VA on 41.7% (ES) / 42.0% (NQ) of 588 sessions [study-verified: tradeify].
  - dPOC direction over the first two hours does not point to the close: −0.5 pp [−3.0, +2.1] (n 1,482, NQ practitioner study) [study-verified: ULTIMA M2.01].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (display: "VALUE: overlapping-higher" in the AUCTION row), zero weight. Redundancy: momentum and trend state (10, REG); PD bias rules (bias_dol). Never a separate bias vote.
- **Sources:** study: amt_profile §1.6, E-OWN-10, X1, X15.

### Range extension beyond the initial balance
- **Classification:** A/D (descriptive statistics and Brownian-range geometry; Dalton's OTF reading is D); C as a continuation signal; evidence grade: moderate (descriptive statistics, large n); moderate-null for continuation. APEX ∞ level: L3. [R10: was E/D.]
- **Definition:** Trade beyond the IB high or low. Extension levels sit at IB ± k·IBR, where IBR = IBH − IBL. Dalton reads extension as other-timeframe participation.
- **Market mechanism:** The IB is a short sample of the day's range. By the arcsine/Brownian range logic, a one-hour sample is almost always exceeded later in a 6.5-hour session. Extension *size* scales with the day's volatility.
- **Mathematical implementation:**
  - IBH/IBL/IBR from bars opening 09:30-10:29 ET. **K@** the close of the last IB bar.
  - Extension state at bar t: up_x = max(0, H_{since IB} − IBH)/IBR; dn_x mirrored.
  - Events: "IB break ▲" at the first strict trade-through of IBH (**K@** that bar); "accepted extension" when the acceptance entry's rule holds beyond IBH.
  - Measured outcome [R3b-T3]: at 11:00, if the break is one-sided and C_11 > IBH, race T = IBH + 1.0·IBR against S = IB midpoint, to 16:00; geometry baseline.
  - Requires a chart timeframe ≤ 30m (IB bars aligned to 09:30) or a lower-TF request. On 1H CME ETH charts the bars are 09:00-10:00 and 10:00-11:00, so the IB is not alignable from chart bars (tradeify's 2-hour IB is that artefact).
- **Required data:** OHLC; the SESSION clock.
- **Pine v6 availability:** Use `time(timeframe.period, "0930-1030", "America/New_York")` on charts ≤ 30m. Note that `time()` tests the bar *open*, while `time_close()` tests the bar close [docs: `reference/time.md` via study: price_action §1.7]. Feasible.
- **Proxy limitations:** RTH-specific. Undefined for 24-hour markets unless a session is user-defined. On ETH futures charts the IB must be defined explicitly, because "for futures, the 'Electronic trading hours' session *is* the regular session" [docs: `concepts/sessions.md`].
- **Useful when:** a session-context unit ("extension 1.4× IB"); day-type-so-far.
- **Fails when:** treated as a continuation or trend-day signal.
- **Validation experiment:** AMT-X9 (trend-day state at 11:00; below) and AMT-X3 (failed extension).
- **Existing evidence:**
  - ≥ 1 IB break 97.8% (ES) / 96.2% (NQ), 2015-25, 2,686 / 2,833 days. Median extension 63.6% / 55.6% of IB. First break failed 34.0%. 65% of first breaks in the C period, > 80% by 11:30 [study-verified: tradingstats, amt_profile X5].
  - IB double break 20% vs 36.8% under a clock random walk (YM, n ≈ 125; weak) [study: session_stats O4].
  - IB extremes as same-session targets: IBH −0.4, IBL +2.2 pp (n.s.) [study: amt_profile E-OWN-3].
  - [R3b-T3] Accepted extension → 2× IB before the IB midpoint −3.8 ± 3.7 pp (n 167; 75 sessions undecided by 16:00).
  - [R3b-T2] Day types at the close (NQ-P, n 719): normal variation (extension ≤ 1× IB) 54.5%; neutral (both sides extended) 22.3%; trend (day range > 2× IB, close within 20% of the extreme) 13.1%; large extension without an extreme close 7.8%; non-trend (no extension) 2.4%. CME-R: 52.8 / 21.1 / 15.0 / 7.8 / 3.3%.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (SESSION/AUCTION context: IB lines OFF by default, the extension multiple in the context row, "IB break" alert optional). Zero weight. Redundancy: opening range (03 F03); session extremes (03 F02); the volatility clock (09). IB levels are not a new pool family. A level that coincides with a pool is named, not counted twice.
- **Sources:** study: amt_profile §1.11, X5, X6, E-OWN-3; study: session_stats O3-O5; [R3b-T2], [R3b-T3].

### Rotation and the rotation factor
- **Classification:** D; evidence grade: none (the rotation factor itself is untested). Indirect weak evidence for "both sides raided" states. APEX ∞ level: L2 (measurement).
- **Definition:** Rotation is the alternation of upward and downward auctions within balance. Dalton's **rotation factor** (RF) scores each 30-minute period against the previous one: +1 for a higher high, +1 for a higher low, −1 for a lower high, −1 for a lower low, 0 for equal; summed over the session. A large |RF| means one-sided; near 0 means rotational [Dalton definition, unverified in the project's sources].
- **Market mechanism:** Rotational sessions are two-sided: responsive participants dominate and both sides of the range get tested.
- **Mathematical implementation:**
  - On the 30-minute clock (period k, high h_k, low l_k): rf_k = sgn(h_k − h_{k−1}) + sgn(l_k − l_{k−1}); RF_t = Σ_{k ≤ t} rf_k since the session start. **K@** each 30-minute close.
  - Normalised: RF* = RF / (2·(k_elapsed − 1)) ∈ [−1, 1], where k_elapsed − 1 is the number of period-to-period comparisons; na for k_elapsed < 2. [R10: was RF/(2·k_elapsed), which can never reach ±1 and is biased toward 0 early: at k = 4 its maximum is 0.75 (R10 check C8). The |RF*| thresholds below are arbitrary operationalisations either way.]
  - "Rotational" if |RF*| ≤ 0.25 after ≥ 4 periods.
  - Price-only analogue on any timeframe: the efficiency ratio (REG).
- **Required data:** OHLC; a 30-minute clock.
- **Pine v6 availability:** `request.security(sym, "30", [high[1], low[1]], lookahead = barmerge.lookahead_on)` on charts < 30m, or the chart's own bars on 30m. Feasible.
- **Proxy limitations:** RF ignores the size of moves. It is strongly correlated with ER (efficiency) by construction.
- **Useful when:** describing the session; a candidate C2 feature ("both sides raided") for the ledger.
- **Fails when:** added alongside ER as an independent input.
- **Validation experiment:** AMT-X7: does |RF*| (or a balanced TICK tape on US index futures) raise P(both nearest pools raided within 60 minutes) beyond distance, clock and volatility state? Logistic, leave-one-day-out, ≥ 300 sessions. Pass: LOO log-loss gain ≥ 1% with CI excluding 0, and the same sign in a second asset class.
- **Existing evidence:**
  - Balanced TICK tape (|30-min TICK mean| ≤ ~64, the sample's lower tercile): +6.2 pp [+1.1, +12.5] more "both nearest pools raided within 60 min" than geometry, clock and volatility predict (base rate 9%). The only internals effect that survived controls, at one-of-many-tests strength: weak [study: x1_internals T5].
  - Price efficiency terciles show no gradient for C2 [study: x1_internals T5].
  - Compression raises distance-matched P(both sides raided) at 15m/1H [study: quant_regime, via 04_market_structure].
- **APEX recommendation:** **RESEARCH-ONLY** (data-window value; candidate ledger bit). Redundancy: ER and REG efficiency (M16) and compression (09). RF must not be a second efficiency vote.
- **Sources:** study: x1_internals §2.7; study: quant_regime (via 04); Dalton (1990) [definition, unverified in project sources].

### Trend-day behaviour and day types
- **Classification:** D for the Dalton taxonomy (Normal, Normal variation, Trend, Neutral, Double distribution, Non-trend); A for intraday momentum. Evidence grade: moderate that "the first half-hour predicts the last half-hour" exists (SPY 1993-2013, R² 1.6% in sample, 1.2% out of sample); none as a usable rule (0 of 14 MNQ intraday-momentum families pass after costs) [study: ict_time E10; R10: was "strong"]. None for live day-type classification from internals; weak for live price-based states. APEX ∞ level: L3 at the close (descriptive), L4 live (state).
- **Definition:** A trend day opens near one extreme, closes near the other, extends the range well beyond the IB, and has shallow retracements; "price stays above/below VWAP all day" (Raschke, via practitioner summaries) [study: x1_internals §1.2]. Day types follow the TradingView documentation's table via tradeify [study: amt_profile §1.11].
- **Market mechanism:**
  - Other-timeframe participants with a one-sided view keep accepting new prices, and responsive liquidity is overwhelmed.
  - Measurable traces: intraday return persistence on high-volatility or news days. The first half-hour return predicts the last half-hour return (Gao, Han, Li & Zhou 2018, *JFE* 129(2)) [study-verified: B2 in ict_time E10; session_stats O8 cites it at A level].
  - That literature attributes it to late-day trading flows. The specific mechanism was not verified in project sources [R10: was "the documented mechanism"].
- **Mathematical implementation:**
  - **Day type at the close** (descriptive, **K@** the session's last bar). With e⁺ = max(0, H − IBH) and e⁻ = max(0, IBL − L):
    - non-trend if e⁺ = e⁻ = 0;
    - neutral if both > 0;
    - trend if max(e⁺, e⁻) > IBR and the close lies within 20% of the day's range of the extended extreme;
    - normal variation if 0 < max ≤ IBR;
    - otherwise "large extension, no extreme close".
    - (Double distribution needs two separated VA peaks: a profile test.)
  - **Live "trend-day state"** (K@ each 30-minute close after 11:00, provisional). One-sided IB extension, ACCEPTED (2 closes on the 30-minute clock beyond the IB extreme), price on one side of session VWAP for ≥ 80% of bars since 10:00, and |RF*| ≥ 0.5. All four inputs are correlated (§4). The state is a description, not a forecast.
- **Required data:** OHLC (+ volume for VWAP); SESSION clock.
- **Pine v6 availability:** `ta.vwap(hlc3, timeframe.change("1D"))`, or an RTH-anchored VWAP via a session-start bool [docs: `reference/ta.md` `ta.vwap(source, anchor)`]. Plus the IB and RF states. Feasible.
- **Proxy limitations:** The day type is only certain at the close. Live, the "trend day" label is mostly a restatement of the move so far.
- **Useful when:** session review; setting expectations (a trend-day state discourages counter-trend range setups in SETUP via REG, not via a separate vote).
- **Fails when:** used to forecast continuation beyond the move so far: [R3b-T3] accepted extension −3.8 ± 3.7 pp. Internals add nothing to the price move by the 10:00/10:30 cut (n 33) [study: x1_internals T1].
- **Validation experiment:** AMT-X9.
  - H1: the live trend-day state at 11:00 predicts that the session closes beyond the 11:00 price in the state's direction more often than a logistic on the move-so-far (r = (C_11 − O)/ADR14) predicts.
  - Data: NQ-P split 2022-23 (fit) / 2024-25 (test).
  - Metric: excess vs the logistic, session-clustered.
  - Pass: ≥ +5 pp with CI excluding 0 on the test half, and the same sign on CME-R.
- **Existing evidence:**
  - Gao et al. (2018): R² 1.6% in sample, 1.2% out of sample (SPY 1993-2013) [study-verified, ict_time E10 (B2)]. On MNQ 2021-25, 0 of 14 intraday-momentum families pass after costs (Mesfin 2026, preprint) [study: ict_time E10]. Exists: moderate; usable: none.
  - Trend-day share (score |C−O|/(H−L) ≥ 0.6) 26% in 33 sessions. |ES move since open| correlates with the trend score: +0.42 at 10:00, +0.51 at 10:30 (partly mechanical). |ADD|, |VOLD| and TICK are unrelated [study: x1_internals T1].
  - [R3b-T2] Continuation 10:00 → 16:00 is predicted by the A-period move (logistic slope +0.379 per ADR on NQ-P, +0.535 on CME-R). Open types add little beyond it (OD +1.4 ± 4.4 pp, OTD +3.6 ± 3.5, ORR −1.7 ± 4.4; NQ-P).
- **APEX recommendation:** **INCLUDE-OPTIONAL** (AUCTION context: the day type at the close in the session summary; the live state as a context label, OFF by default). Zero weight; any use goes through REG. Redundancy: REG trend state, VWAP side (VOLUME), IB extension, RF. These are one construct, so count once.
- **Sources:** study: session_stats O8; study: x1_internals §1.2, T1; study: amt_profile §1.11; [R3b-T2], [R3b-T3]; Gao, Han, Li & Zhou (2018), *JFE* [study-verified].

### Opening auction: open location relative to prior value and range
- **Classification:** D; evidence grade: weak (one positive dataset, unreplicated). APEX ∞ level: L3.
- **Definition:** Dalton's three locations: open **inside value**; **outside value but inside the prior range**; **outside the prior range**. Opening outside the range signals greater potential imbalance.
- **Market mechanism:** The opening auction (exchange call auctions for equities; the 09:30 transition into RTH for index futures, whose Globex market trades through) prices the overnight information. An open far from prior value means the market must find new value, which is the AMT reading.
- **Mathematical implementation:** At the first RTH bar (**K@** its close, or **K@** the session's first tick for the open price itself):
  - loc = inVA if VAL₀ ≤ O ≤ VAH₀; inRange if PDL ≤ O ≤ PDH; else outRange.
  - Signed distance from value in ADR: (O − POC₀)/ADR14.
  - Prior value: the completed prior RTH session's VA (VOLUME; 1-minute intrabars recommended, T1).
- **Required data:** O, the prior session's VA and range.
- **Pine v6 availability:** `session.isfirstbar_regular` is not usable on ETH futures charts (ETH *is* the regular session [docs: `concepts/sessions.md`]). Use a `time()` RTH window and detect its first bar. Feasible.
- **Proxy limitations:** The RTH open on a 23-hour futures market is a clock event, not a call auction. Equities' official opening prints are not in OHLCV bars of 1 minute or more as a separate field.
- **Useful when:** context; a stratum for the open-type ledger rows.
- **Fails when:** used as a bias.
- **Validation experiment:** part of AMT-X1.
- **Existing evidence:**
  - [R3b-T2] NQ-P location frequencies: outRange 285 (40%), inVA 253 (35%), inRange 181 (25%).
  - Directional opens by location (race excess): outRange **+6.2 ± 2.0 pp** (n 197), inRange +4.3 ± 2.9 (n 113), inVA −1.2 ± 2.8 (n 155) [R3b-T2; the location split is a reporting stratum declared in the docstring before the run]. Symmetric up and down for outRange (+6.1 / +6.3) [R3b-T2b, post-hoc]. [R10: the location cells were tagged T2b/post-hoc; only the up/down split is.]
  - [R10] Multiple testing: the outRange cell has z ≈ 3.1 (two-sided p ≈ 0.002), so it nominally survives Bonferroni at 15 tests (adjusted p ≈ 0.03), unlike OD. But it did not replicate on CME-R (−5.1 ± 5.0, n 74). It also overlaps OD: 60 of the 135 OD sessions opened outRange. The grade stays weak.
  - CME-R: outRange −5.1 ± 5.0 pp (n 74); inVA +4.5 ± 3.8 (n 34).
  - Opening reversals after large opening moves in S&P futures 1987-2002, weakened after costs (Grant, Wolf & Yu 2005; Fung, Mok & Lam 2000) [study-verified: session_stats §2.9].
  - Index RTH gap fill − mirror +6.9 pp (n 204, 2026) [study: session_stats §2.9, A only; R10 added the tag].
  - A gap-fill fade on MNQ 2021-25 has T = −0.3 to −0.6 (Mesfin 2026, preprint) [study-verified abstract].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (context label and ledger stratum). Zero weight until AMT-X1 passes. Redundancy: the opening-gap object of `05_ict_smc.md` (ORG/NDOG, study ICTPD-6) and 03's settlement / RTH-gap proposals (CL-4, PA-2); PDH/PDL pools (03 F01). Open location must not be a vote alongside a gap vote.
- **Sources:** [R3b-T2], [R3b-T2b]; study: session_stats §1.10, §2.9; study: amt_profile §1.12.

### Open types (open-drive, open-test-drive, open-rejection-reverse, open-auction)
- **Classification:** D; evidence grade: weak. This is the first statistic for open types in the project, from one dataset with ~13 primary cells tested, and it did not replicate on a small later block. APEX ∞ level: L3 (event); a "conviction" wording would be L5.
- **Definition:** Dalton's four types:
  - **OD:** the market opens and auctions aggressively in one direction, never returning to the open.
  - **OTD:** it first tests beyond a reference in one direction, then drives the other way.
  - **ORR:** it moves one way, meets responsive activity and reverses through the open.
  - **OA:** it rotates around the open.
  - A second search found **no published hold-rate statistic for any open type** [study: amt_profile §1.12].
- **Market mechanism:** OD shows strong other-timeframe conviction at the open. OTD shows that the test found no business and the market drives away from it. ORR shows that the first move was rejected. OA shows balance.
- **Mathematical implementation:** Pre-declared rules of R3b-T2, classified at the 10:00 ET close (**K@** the last A-period bar). With R_A = H_A − L_A, xlo = (O − L_A)/R_A, xhi = (H_A − O)/R_A, c = (C_A − L_A)/R_A, and t_lo / t_hi = the minute of the A low / high:
  - **OD ▲**: xlo ≤ 0.10 and c ≥ 0.70.
  - **OTD ▲**: 0.10 < xlo ≤ 0.40, t_lo < t_hi, c ≥ 0.70, C_A > O.
  - **ORR ▲**: xlo > 0.40, t_lo < t_hi, C_A > O, c ≥ 0.50.
  - Mirrors for ▼; everything else is **OA**.
  - Thresholds (0.10 / 0.40 / 0.70 / 0.50) were fixed before running and **not tuned**. They are arbitrary operationalisations; Dalton's definitions are verbal.
- **Required data:** 1-30-minute bars over 09:30-10:00 ET (on higher charts via `request.security_lower_tf`).
- **Pine v6 availability:** Running high, low, and the time of each, over the A window: a few `var` floats. Feasible on charts ≤ 30m.
- **Proxy limitations:** The rules cannot see "aggressive" (order flow) or "responsive activity". They see the path shape only. OTD and ORR overlap by nature.
- **Useful when:** session-context label; ledger rows per open type with their measured rates.
- **Fails when:** used as a directional signal. Continuation to the close adds nothing beyond the A-period move (below).
- **Validation experiment:** AMT-X1 (confirmatory, pre-registered).
  - H1: OD (and directional opens outside the prior range) take the A-period extreme in their direction before the opposite A extreme more often than geometry.
  - Data: held-out data not used in R3b-T2 (ES/YM/RTY 1-minute ≥ 2 years, or NQ after 2025-12, or a CME 1-minute block of ≥ 250 sessions).
  - Horizon: to 16:00 ET. Metric: excess over G, session-clustered SE.
  - Pass: ≥ +3 pp, 95% CI excluding 0, both directions, with T2's rules unchanged.
  - Secondary outcome: open retest fill − mirror ≤ −5 pp.
  - **[R10] Power.** T2's per-event SE implies about 0.255/√n_OD. OD is about 19% of sessions. Eighty per cent power (one-sided α 0.05) at the T2 point estimate (+6.2 pp) needs about 105 OD events, i.e. about 560 sessions. If the true effect is half that, the usual winner's-curse shrinkage, it needs about 420 OD events, i.e. about 2,200 sessions. A "≥ 250 sessions" NQ block is therefore underpowered. Pool ES/YM/RTY over ≥ 2 years each instead, with day-clustered SEs.
- **Existing evidence:** [R3b-T2], NQ-P, n 719:

  | Type | n | A-extreme race: hit / geometry / excess ± SE | Open retest: fill / mirror / diff ± SE | Close beyond C_A in the type's direction vs logistic on the A move |
  |---|---|---|---|---|
  | OD | 135 (134 decided) | 0.925 / 0.864 / **+0.062 ± 0.022** | 0.348 / 0.467 / −0.119 ± 0.068 | 0.556 vs 0.542 (+0.014 ± 0.044) |
  | OTD | 203 | 0.881 / 0.860 / +0.021 ± 0.022 | 0.557 / 0.680 / −0.123 ± 0.058 | 0.567 vs 0.530 (+0.036 ± 0.035) |
  | ORR | 129 | 0.829 / 0.809 / +0.021 ± 0.032 | 0.884 / 0.860 / +0.023 ± 0.044 | 0.504 vs 0.521 (−0.017 ± 0.044) |
  | OA | 252 | up-first 0.520 vs geometry 0.523 | — | — |

  - Frequencies: OA 35%, OTD 28%, OD 19%, ORR 18%.
  - Direction split (post-hoc, T2b): OD ▲ +6.0 ± 2.8 (n 67), OD ▼ +6.3 ± 3.4 (n 67). The NQ 2022-25 up-drift does not explain it.
  - All directional types pooled: +3.3 ± 1.5 pp (n 465).
  - **Replication, CME-R** (ES+NQ+YM+RTY, 45 days, day-clustered): OD −5.4 ± 7.0 pp (n 28); OTD −2.6 ± 5.1 (n 66); ORR +1.9 ± 4.3 (n 42); all directional −1.8 ± 3.6 (n 136). Underpowered, but the point estimates disagree.
  - Multiple testing: about 13 primary cells (3 types × 3 outcomes + 4 pooled/location cells) plus 2 T3 cells. The OD race (z ≈ 2.8, two-sided p ≈ 0.005) would not survive Bonferroni at 15 tests (adjusted p ≈ 0.07). [R10, recomputed: z = 2.82, p = 0.0048, ×15 = 0.072.] The directional-outRange cell (z ≈ 3.1) does survive nominally (adjusted p ≈ 0.03). See the opening-auction entry for why it stays weak.
- **APEX recommendation:** **RESEARCH-ONLY** (AMT-X1 must pass on held-out data first). Then **INCLUDE-OPTIONAL** as a context label with per-chart ledger rows, never a weight. Redundancy:
  - the open type is a function of the A-period path, which the opening range (03 F03) and the first-30-minute return (intraday momentum) also summarise;
  - the open-retest outcome is the gap/ORG object's question (`05_ict_smc.md` opening gaps; PA-2 / ICTPD-6);
  - `05_ict_smc.md` "US cash-open drive" (study ict_time §1.17) shows that 20-minute windows starting 09:20-09:59 ET take the prior 60-minute high or low far more often than a variance clock predicts. It is directionless and is learned by the time-of-day surface. OD's A-extreme race is a *directional* refinement of the same opening auction. AMT-X1 must report it with the time-of-day surface as context, and the two must not be counted as separate evidence.
- **Sources:** [R3b-T2], [R3b-T2b]; study: amt_profile §1.12; LuxAlgo open types and paracurve/trenddaytrading practitioner pages (definitions, via amt_profile; not re-opened).

### Initial balance (IB) as a level
- **Classification:** E/D (descriptive); C as a target or magnet; evidence grade: moderate evidence of no level effect. APEX ∞ level: L3.
- **Definition:** The first RTH hour (A + B periods). IBH and IBL are the reference extremes.
- **Market mechanism:** The early-session range sets the day timeframe's reference. Breakout traders place orders at its edges.
- **Mathematical implementation:** As in the range-extension entry. **K@** the close of the last IB bar. Optional extension lines at IB ± 0.5, 1.0, 1.5, 2.0 × IBR.
- **Required data:** OHLC on ≤ 30m bars over the IB.
- **Pine v6 availability:** Feasible. Two lines when displayed.
- **Proxy limitations:** Vendor IB definitions differ (1 hour vs 2 hours); the definition must be disclosed.
- **Useful when:** session context; the "IB break" alert; a unit for extension.
- **Fails when:** treated as a stronger target than a random level at the same distance.
- **Validation experiment:** none new (moderate null). If IB levels enter the pool set, they go through the ledger like any other level.
- **Existing evidence:** IBH −0.4, IBL +2.2 pp vs clock-matched random levels (n.s.). Any IB break 97.5%, both sides 22.8%, P(≥ 1.5× IB) 11% [study: amt_profile E-OWN-3]; descriptive statistics as in the range-extension entry.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (display, OFF by default). Not a pool family. Redundancy: OR high/low (03 F03), session extremes (03 F02).
- **Sources:** study: amt_profile §1.11, E-OWN-3, X5, X6.

### Opening range (OR) and the Crabel stretch (cross-reference)
- **Classification:** D; evidence grade: moderate null for direction; moderate as a unit. APEX ∞ level: L3.
- **Definition:** The high/low of the first N minutes after the open (APEX default 09:30-10:00 ET, i.e. the A period). The Crabel "stretch" = the 10-day average of the smaller of (H − O, O − L) [study: session_stats §1.9].
- **Market mechanism:** Opening-auction price discovery. Breakout traders' stops sit at the OR extremes.
- **Mathematical implementation:** Owned by `03_liquidity_theory.md` F03 (OR high/low as pools). AMT uses the OR as the A period for open types, and the stretch as a unit (median 0.17-0.22 ADR) [study: session_stats §2.10].
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible (03 F03).
- **Proxy limitations:** As for the IB.
- **Useful when:** as a unit and as the A-period definition.
- **Fails when:** used as a direction signal. London OR breakout follow-through 50.3% (n 92,947); MNQ ORB year-unstable [study: session_stats O1, O2].
- **Validation experiment:** owned by E16 (EX_ORB, pre-registered; results not quoted here).
- **Existing evidence:** as above. Legacy ORB filters in the user's earlier projects did not help [WORKSPACE_INSPECTION, claim, scripts not committed].
- **APEX recommendation:** No separate AUCTION feature. The A period is reused by open types. Redundancy: 03 F03.
- **Sources:** study: session_stats §1.9, O1-O2, §2.10; `03_liquidity_theory.md` F03.

### TPO profile (Market Profile)
- **Classification:** E (definition: CBOT Market Profile, Steidlmayer); evidence grade: n/a for construction. Its derived levels are graded in their own entries. APEX ∞ level: L2 (measurement).
- **Definition:** Each 30-minute period prints its letter on every price row its range touched. The TPO count per row is the number of periods that traded there. RTH index futures have 13 periods (A-M). Typical row sizes: ES 2.5 points, NQ 10 points (tradeify) [study: amt_profile §1.2].
- **Market mechanism:** Time at price as a measure of acceptance. It needs no volume.
- **Mathematical implementation:**
  - Rows of height h = k·τ. Default k = max(1, ceil(ADR14/(80·τ))), i.e. about 80 rows per ADR, close to TradingView's "Auto" (about 80 rows over the last 300 bars). Until 14 sessions exist, use the mean range of the sessions available, or the prior day's range. [R10: the formula was labelled "rows =", but it computes k, the ticks per row.]
  - For each completed period k with range [l_k, h_k]: add +1 to rows ⌊(l_k − base)/h⌋ … ⌊(h_k − base)/h⌋, with a difference array, O(1) per period, prefix sum at read time.
  - POC/VA as in §0, with TPO counts.
  - **K@** each period close (developing) and at the session end (completed).
  - Period data: `request.security(sym, "30", [high[1], low[1]], lookahead = barmerge.lookahead_on)` on charts < 30m, so each confirmed period is used once, or the chart's own bars on a 30m chart.
- **Required data:** OHLC on ≤ 30m bars. No volume needed.
- **Pine v6 availability:** `array<int>` of ≤ a few hundred rows per session; ≤ 100,000 elements per collection [docs]. Feasible.
- **Proxy limitations:** A 30-minute bar's range shows only that each row was touched, not for how long. This is exactly the TPO definition. But TPO ≠ VP: against the volume reference, the TPO-30 POC differs by a median 0.15 (NQ) to 0.84 (6B) hourly-bar ranges, and the VA Jaccard is 0.57-0.87 [R3b-T1].
- **Useful when:** symbols without volume (cash indices, CFDs, many FX feeds): AMT-5's fallback; AMT purists who expect TPO.
- **Fails when:** passed off as a volume profile, or compared with a platform's TPO profile that uses different rows or periods.
- **Validation experiment:** AMT-X4 (Pine vs Python parity): on a fixed fixture, the Pine TPO POC/VAH/VAL equal the Python reference row-for-row (100%).
- **Existing evidence:** [R3b-T1] (fidelity table in the next entry). The TPO-based tests in the study behaved like the volume-based ones [study: amt_profile AMT-5].
- **APEX recommendation:** **INCLUDE-OPTIONAL** as the profile source when volume is absent or the user chooses "Time" (AMT-5). Labelled "time-at-price (TPO), not volume". Redundancy: the volume profile (choose one source per profile; never both in the ledger).
- **Sources:** study: amt_profile §1.2, AMT-5; [R3b-T1]; tradeify (row sizes) [study-verified].

### Volume profile construction (session, composite, fixed-range, visible-range) and its fidelity
- **Classification:** E (definition); evidence grade: n/a for construction. Fidelity of OHLCV proxies is measured [R3b-T1]. APEX ∞ level: L2, labelled **estimate**.
- **Definition:** Traded volume per price row over a window:
  - **session** (one RTH or CME day);
  - **composite** (several sessions, or a rolling N-bar window as in v2's 120 × 1H);
  - **fixed-range** (user-anchored start and end);
  - **visible-range** (the bars currently on screen).
- **Market mechanism:** Volume concentrates where participants agree on value (HVN/POC) and is thin where price moved fast (LVN).
- **Mathematical implementation:**
  - **Source bars:** prefer **1-minute intrabars** via `request.security_lower_tf(syminfo.tickerid, "1", [high, low, volume])` on charts ≤ 15m, and 5-minute intrabars on charts up to 1H. Fall back to chart bars only if necessary.
  - **Allocation:** spread each source bar's volume **uniformly over the tick rows it spans**, with a difference array, O(1) per bar: +w at row(l), −w at row(h)+1, where w = V/(n_rows spanned).
  - **Do not** allocate at the close (C1): it is the worst proxy tested. v2's 60/40 range/body split is a heuristic with no measured advantage.
  - **Rows:** tick rows, or k ticks for display. Row count matters far less than source-bar size (U1r48 vs U1: VA Jaccard 0.94-0.96).
  - **Row cap [R10].** Tick rows are not instrument-agnostic. A BTCUSDT day (about $3,000 at a $0.01 tick) is about 300,000 tick rows, and a 120-hour composite about 800,000, beyond the 100,000-element collection limit. NQ (about 900 per RTH session) and 6E (about 800) are fine. Use h = τ·max(1, ceil(R_ref/(N_max·τ))), with R_ref = ADR14 (session) or the composite range, and N_max ≈ 1,000-2,000. Re-base the difference array when the developing range outgrows it (R10 check C9).
  - **POC/VA:** as §0. The one-row VA loop runs ≤ rows iterations once per update, not every bar.
  - **Timing:** a completed session profile is **K@** the session's last bar. A developing profile is **K@** each bar, provisional. A composite is rebuilt at each new hour (v2) or session.
  - **Visible-range profiles are display-only:** `chart.left_visible_bar_time` makes the script re-execute on scroll, and alerts "may lead to repainting" [docs: `reference/chart.md`].
  - **Fixed-range:** anchors via `input.time` are allowed for display. They are excluded from signals because the anchor choice is discretionary.
- **Required data:** OHLCV with real volume; 1-minute or 5-minute intrabars.
- **Pine v6 availability:**
  - `request.security_lower_tf` returns arrays of all intrabars per chart bar. Up to 100K intrabars on non-professional plans (Expert 125K, Ultimate 200K) [docs: `writing_scripts/limitations.md` §Intrabars].
  - At 1-minute intrabars, 100K covers about 72 CME ETH days (23 h × 60 min per day), or about 256 sessions on a chart set to RTH only (390 min per day). Older bars get empty arrays, so the profile is **not available over most of a long history**. A data-availability flag (Data Integrity, M01) must mark profile features as missing there, and the ledger must not count them.
  - The 500 ms per-bar loop limit [docs] is met by the difference array: O(intrabars) per bar plus O(rows) per profile read.
  - `request.footprint()` (exact per-bar volume rows with VA) is Premium/Ultimate-only with one call per script [docs], so it is unsuitable for a universal indicator. At most an optional "exact rows" mode with a fallback.
- **Proxy limitations:** An allocation assumption: uniform spreading cannot know whether a bar's volume traded at its high or its low. Back-adjusted continuous futures shift price levels at rolls. Fidelity [R3b-T1] (mechanics; reference built from the same trades; errors are aggregation loss only). [R10] The NQ reference is itself a 1-minute uniform profile, not a trade tape, so the NQ columns measure loss *relative to 1-minute bars* and understate the true error. The 6E/6B 1-second references are near-exact, because most 1-second bars span 0-1 tick:

  | Proxy | NQ RTH vs 1-min ref (n 735): POC error ticks median / p90 | … in hourly-bar-range units median / p90 | VA Jaccard | 6E vs 1-s ref (n 17): POC within 2 ticks | 6B vs 1-s ref (n 23): POC within 2 ticks |
  |---|---|---|---|---|---|
  | 1-min uniform (U1) | (reference) | — | — | 0.82 | 0.83 |
  | 5-min uniform (U5) | 12 / 99 | 0.04 / 0.28 | 0.97 | 0.59 | 0.52 |
  | 15-min uniform | 25 / 135 | 0.09 / 0.37 | 0.94 | 0.53 | 0.43 |
  | 30-min uniform | 40 / 174 | 0.14 / 0.49 | 0.91 | 0.47 | 0.39 |
  | 60-min uniform | 67 / 244 | 0.22 / 0.64 | 0.88 | 0.18 | 0.22 |
  | 1-min, all volume at the close (C1) | 125 / 582 | 0.41 / 1.64 | 0.55 | 0.41 | 0.52 |
  | v2-like: 1H bars, 60/40, 48 rows, 1-2-1 smoothing (E60r48) | 48 / 349 | 0.17 / 1.00 | 0.83 | 0.35 | 0.26 |
  | 1-min uniform rebinned to 48 rows (U1r48) | 6 / 29 | 0.02 / 0.07 | 0.96 | 0.41 | 0.57 |
  | TPO, 30-min, no volume (TPO30) | 45 / 229 | 0.15 / 0.75 | 0.87 | 0.18 | 0.22 |

  MBT (n 9, 1-s reference) is too small to read: U1 POC error 13 ticks median, p90 147.
- **Useful when:** context (where the session's value sits), LVN detection, VA/POC display, ledger bits.
- **Fails when:** a profile from 1H bars is used for tick-precise "naked POC" levels (p90 error ≈ 1 hourly-bar range); when the feed has no volume; when the window spans a roll on an unadjusted contract.
- **Validation experiment:** AMT-X4 (Pine vs Python parity on fixtures: POC/VA equal within 1 row) and AMT-X4b (production-proxy fidelity on more data: the chosen production proxy, 1-minute intrabars uniform at tick rows, has POC error ≤ 0.10 hourly-bar range at the median on ≥ 2 more instruments, including one with 1-second reference data).
- **Existing evidence:** [R3b-T1] as tabulated. TradingView's own volume profiles are built from lower-timeframe bars [study: amt_profile §1.3]. v2's composite is non-repainting [study: amt_profile G1].
- **APEX recommendation:** **INCLUDE-CORE** in VOLUME (M10) as the profile engine for display, LVN and ledger bits, built from ≤ 5-minute intrabars with uniform tick-row allocation, a coverage flag and an "estimate" label. **No** fixed score weight. Redundancy: VWAP (also a volume-weighted price summary; atlas item 8). The POC and VWAP are often close in balanced sessions, so they must not both count as confluence.
- **Sources:** [R3b-T1]; study: amt_profile §1.3, G1; docs: `writing_scripts/limitations.md` (intrabars, loops, collections), `reference/request.md` (`request.footprint`), `reference/chart.md` (visible-bar time).

### Point of control (POC) and developing POC
- **Classification:** C as a magnet, target or bias; evidence grade: moderate evidence of no edge (four independent tests). APEX ∞ level: L2 (estimate).
- **Definition:** The row with the most volume (VPOC) or TPOs (TPO-POC). The developing POC (dPOC) is the session-so-far POC.
- **Market mechanism:** The price of greatest agreement. The theory says price returns to it in balance and leaves it in imbalance.
- **Mathematical implementation:** POC = argmax p(r) with the CQG midpoint tie rule (§0). The dPOC is updated each bar (K@t, provisional). A completed POC is K@ the session end. Bit **POC_IN** (zero prior): target = the composite POC row, from inside the VA.
- **Required data:** a profile (VOLUME).
- **Pine v6 availability:** One argmax per profile read. Feasible.
- **Proxy limitations:** POC error from bar allocation [R3b-T1]; tie and row rules move it; TPO-POC ≠ VPOC.
- **Useful when:** display ("POC 5123.25 (est.)"); the inside-value rotation bit, learned.
- **Fails when:** added as a level source or a magnet bonus.
- **Validation experiment:** E10 H3.1 (pre-registered: naked RTH POCs vs a distance-matched survival baseline, NQ 1-minute) covers the magnet claim; cite it, do not re-run. AMT-X5 covers POC_IN as a ledger bit.
- **Existing evidence:**
  - Prior POC within 5 sessions 83.6% vs 84.7% random (CME, A). Naked POCs aged ≥ 2 sessions −2.3 pp (H = 30) and −4.7 pp (H = 115) [study: amt_profile E-OWN-1].
  - BTC: prior-day POC +2.2 pp (z 2.5) at 24 h, −0.3 at 120 h [study: amt_profile B5].
  - QQQ/SPY: the POC holds after a touch 19% = random (−0.3 pp [−3.0, +2.6], 794 touches). NQ practitioner: prior POC +3.8 [−1.0, +8.6] (n 863). dPOC direction −0.5 [−3.0, +2.1] (n 1,482) [study-verified: ULTIMA M2.01].
  - POC from inside the VA (every 6 bars): +1.9 pp (z 1.5, n 2,272) CME; +2.0 (z 2.4, n 6,043) BTC [study: amt_profile B3].
  - Rejection at the POC (Osler-style bounce): −0.9 pp (CME, X = 1.0), +1.1 (BTC) [study: amt_profile B8].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (display, OFF by default). POC_IN is a zero-prior ledger bit under AMT-2. Never a pool family. Redundancy: VWAP (atlas item 8); HVN (a POC is the largest HVN).
- **Sources:** study: amt_profile §1.4, E-OWN-1, B3, B5, B8, X1, X15; `E10_volume_vwap.md` H3.1.

### Value area (VAH / VAL) and developing value area
- **Classification:** C as targets; D as context; evidence grade: moderate evidence of no level edge. APEX ∞ level: L2 (estimate).
- **Definition:** The band around the POC holding about 70% of TPOs or volume ("about 68% to 70%" per Quantower; about ±1σ in CBOT framing) [study: amt_profile §1.5].
- **Market mechanism:** The range of accepted prices; edges are where responsive activity is expected.
- **Mathematical implementation:**
  - One-row expansion from the POC, adding the larger adjacent row; ties go to the **upper** row (a common tutorial rule). TradingView documents "closer to POC, then higher row" [study: amt_profile §1.5].
  - VA% input, default 70 (range 50-90).
  - Developing VA each bar (K@t, provisional); completed VA K@ the session end.
  - Bits: **IN_VALUE** (VAL ≤ target edge ≤ VAH), **NEAR_EDGE** (in range and ≤ 1·A from the composite edge), **EXT_FROM_VALUE** (acceptance entry).
- **Required data:** a profile.
- **Pine v6 availability:** A `while` loop of ≤ rows iterations, once per profile update [study: amt_profile AMT-3 code]. Feasible.
- **Proxy limitations:** Platform differences (70 vs 80%, tie rule) move the VAH on 20-65% of sessions [study: amt_profile §1.2]. Bar-built VA Jaccard vs 1-minute reference: 0.97 (5-min bars), 0.88 (1H), 0.83 (v2-like) [R3b-T1].
- **Useful when:** AUCTION context; value relationship; acceptance references; ledger bits.
- **Fails when:** VA edges are added as pools or magnets, or the 80% rule is applied.
- **Validation experiment:** AMT-X5 (cohort-demeaned lifts of IN_VALUE, NEAR_EDGE and EXT_FROM_VALUE, per chart and pooled on held-out data).
- **Existing evidence:**
  - Prior-session VAH 0.0, VAL −2.8 pp (CME H = 30) [study: amt_profile E-OWN-1]; fine 1-minute RTH profiles: VAH −3.0, VAL −1.8 pp (n 285, n.s.) [study: amt_profile E-OWN-2].
  - Within-snapshot lifts: IN_VALUE 1.01 / 1.03 / 1.02 (CME 48/120/240 h), 0.97 (BTC); NEAR_EDGE 1.00 / 0.94 / 0.92, 0.98 [study: amt_profile B6].
  - Rejection at VAL +1.9 pp (CME, X = 1.0) and +3.9 (z 2.3, X = 0.5); VAH −0.8 / −1.4 [study: amt_profile B8].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (display + zero-prior ledger bits under AMT-2). Not a pool family. Redundancy: VWAP bands (atlas item 8). The VA is one composite statistic: VAH, VAL and POC are not three confluence points.
- **Sources:** study: amt_profile §1.5, E-OWN-1/2, B6, B8, AMT-3; [R3b-T1].

### High-volume and low-volume nodes (HVN / LVN), and the v2 path cost
- **Classification:** A for the mechanism at book scale: large price changes occur at gaps in the order book (Farmer et al. 2004). That is strong in the literature, but the project never re-opened it, and a bar-scale LVN is only a proxy for a book gap. D for the claim APEX would actually use, "price moves faster through LVNs (than HVNs)": weak-positive evidence from a secondary write-up and A's 15-minute volatility test [R10: the letter was A]. C for "LVNs reject" (weak to null) and "HVNs stall or pull" (null). APEX ∞ level: L2 (estimate).
- **Definition:** HVN = a local maximum (peak) of the profile. LVN = a local minimum (trough), typically between two HVNs [study: amt_profile §1.8].
- **Market mechanism:** Thin historical volume suggests little resting interest, so price can traverse quickly. Thick volume suggests two-sided interest that slows price.
- **Mathematical implementation:**
  - **Trough detection (SMC-7 rule, default):** row r is an LVN if p(r) is the strict minimum over ±8% of the rows and depth = (min of the neighbouring peaks − p(r)) ≥ 0.15·peak.
  - **Alternative (A's rule):** p(r) ≤ min(p over ±2 rows) and p(r) < 0.3·peak.
  - **v2's threshold-run rule** (< 0.30·peak) finds broad shoulders, not troughs.
  - **LVN zone** = [trough − half-width, trough + half-width], with the half-width being the run below trough + 0.5·(neighbour peak − trough), at least 1 row.
  - **Path cost (AMT-1, replacing v2 1945-1947):**
    - vf = mean profile volume between price and the target edge ÷ the profile mean, **na if the target edge lies outside the profile** (no clamp);
    - multiplier = na → 1.00 (beyond), vf < 0.6 → 0.97 (thin), vf > 1.4 → 1.00 (thick), else 1.00;
    - once the ledger gates PATH_THIN / LVN_BAR, the learned lift replaces the input.
  - **K@** each profile rebuild (hourly in v2).
- **Required data:** a profile with real volume (or TPO via AMT-5).
- **Pine v6 availability:** At most 48 × 2N comparisons per rebuild; feasible [study: amt_profile AMT-2 notes].
- **Proxy limitations:** A bar-scale LVN is not a book gap. Uniform allocation smears thin areas, so LVNs from 1H bars are blurred (v2-like shape correlation 0.80-0.85 vs the reference [R3b-T1]).
- **Useful when:** display of LVN zones (with honest semantics), and the per-chart LVN_BAR ledger bit.
- **Fails when:**
  - v2's ×1.10 thin bonus: wrong-signed or null; 63-86% of the class are beyond-range targets clamped onto tail rows;
  - the ×0.85 thick penalty: unsupported;
  - LVN as an invalidation anchor: trough rejection does not replicate.
- **Validation experiment:** E10 H3.2 (pre-registered: LVN crossed within 15 minutes vs same-width control bands, NQ 1-minute); cite it. AMT-X5 for PATH_THIN and LVN_BAR lifts.
- **Existing evidence:**
  - Speed: price crosses LVNs faster than HVNs +7.9 pp [+0.5, +15.8] (n 794, NQ practitioner, study-verified). A: 15-minute LVN rows 7-9% more volatile; equal at 1H [study: amt_profile E-OWN-8, X15].
  - Rejection (B8, week-clustered, distance-matched): A's LVN +2.5 pp (z 2.0, n 7,212) CME, +1.6 (z 1.7, n 8,307) BTC; SMC-7 trough +1.7 (z 1.2, n 4,718) CME, +0.05 (z 0.0, n 5,197) BTC; HVN +0.2 / +0.9 / +0.6 [study: amt_profile B8]. External reject-or-run −0.3 pp [−5.0, +4.4] (n 863); HVN pull +0.8 [−0.1, +1.7] (n 10,908) [study-verified: ULTIMA M2.03].
  - Path cost, within-bar (the comparison that matters for ranking): thin −5.8 pp (z −2.6) at 120 h and −6.8 (z −3.0) at 240 h on CME; BTC +1.1. Thick +5.2 (z 3.1) / +0.9 / −2.8 / −0.5. Beyond-range lift 0.99-1.06 [study: amt_profile B2, B6].
  - Mechanism: Farmer, Gillemot, Lillo, Mike & Sen (2004) [via orderflow_micro; not re-opened by the study].
- **APEX recommendation:**
  - **INCLUDE-CORE: AMT-1**, the corrected path cost (if APEX keeps a profile multiplier at all; otherwise neutral);
  - **INCLUDE-OPTIONAL: AMT-4**, the honest LVN display: troughs, the in-price LVN drawn and labelled "LVN ·in", a distance limit of `maxATR`, and a tooltip stating that price moves about 8% faster through LVNs at 15 minutes and that they are not reliably rejected;
  - **RESEARCH-ONLY:** PATH_THIN and LVN_BAR bits under AMT-2.
  - Redundancy: FVGs and liquidity voids (05) describe the same fast-travel areas on the chart's own bars. An FVG inside an LVN is one void, not two.
- **Sources:** study: amt_profile §1.8, B1, B2, B6, B8, X15, X16, G6, G7, AMT-1, AMT-4; [R3b-T1]; `E10_volume_vwap.md` H3.2.

### Single prints and tails (excess)
- **Classification:** D / C; evidence grade: weak (fill statistics without a baseline; a small own test points the other way). APEX ∞ level: L2.
- **Definition:**
  - **Single print zone** (tradingstats): rows with exactly one TPO at **tick resolution**, forming a zone ≥ 2 ticks, excluding the day's extremes and sandwiched by multi-TPO areas, on 30-minute periods 09:30-16:00 ET. "Filled" = a later day's range covers the whole zone.
  - **Tail (excess):** ≥ 2 single-print rows at the session high or low. Dalton reads a tail as the auction ending properly, through aggressive opposite activity [study: amt_profile §1.9].
- **Market mechanism:** Fast one-way travel through a price range in one period (initiative). The range was not "accepted".
- **Mathematical implementation:**
  - From the TPO profile at tick rows: single rows = {r : TPO(r) = 1}, with runs ≥ 2 rows not touching the session extremes. **K@** the session end (provisional during the session, because later periods can fill it).
  - Tail_high = the run of single rows ending at the top row, length ≥ 2. **K@** the session end.
  - Row size dominates: at 80 rows per range almost every extreme has a 2-row tail [study: amt_profile §1.9].
- **Required data:** ≤ 30-minute bars; tick rows.
- **Pine v6 availability:** From the TPO array. Feasible.
- **Proxy limitations:** True single prints need the actual 30-minute ranges (exactly the bar ranges), so this is computable. But "aggressive opposite activity" (excess) is an order-flow claim that bars cannot verify.
- **Useful when:** session description; the bar-scale analogue of single prints is the FVG (05), which the DOL already handles.
- **Fails when:** single prints are treated as magnets ("they get filled").
- **Validation experiment:** none new. If the TPO engine ships, add single-print midpoints as a ledger level family evaluated against S(d), the same rule as every level.
- **Existing evidence:**
  - tradingstats (NQ/ES/YM/RTY 2014-26, 3,847 zones; no baseline): single prints form on 37-53% of days; full fill D+1 32-39%, D+5 63-67%, D+10 74-76%; never within 30 days 14-17%; small zones fill faster [study-verified: amt_profile X7].
  - A's own test of mid-profile single prints: full fill 53.1% vs a 63.9% baseline (−10.8 pp, n 98) [study: amt_profile E-OWN-6].
- **APEX recommendation:** **RESEARCH-ONLY** (only if the TPO engine is built; display in Detailed/Debug). Redundancy: FVG and liquidity voids (05); LVNs.
- **Sources:** study: amt_profile §1.9, X7, E-OWN-6.

### Poor highs and poor lows (unfinished auctions)
- **Classification:** C; evidence grade: weak (null in three tests). APEX ∞ level: L3.
- **Definition:** A TPO extreme row with ≥ 2 TPOs: a flat top or bottom with no tail. Variants include "weak" (≥ 2 TPOs within 1-2 ticks) and the "AB poor high". The bar proxy is ≥ 2 separated bars within tol·ATR of the session extreme, i.e. an equal high or low at the extreme [study: amt_profile §1.10].
- **Market mechanism:** The theory says the auction did not end with excess, so price should return to "repair" it. The same geometry is read by liquidity traders as equal highs with resting stops [study: amt_profile §1.10, LuxAlgo].
- **Mathematical implementation:** At the session end (**K@** the last bar): poor_high = TPO(top row) ≥ 2, or the bar proxy count of bars within max(0.10·A, 2τ) of the session high ≥ 2, at least 2 bars apart. A key-level tracker can count flat touches (A's AMT-6 change).
- **Required data:** OHLC (+ TPO).
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** Identical in geometry to equal highs/lows (03 F05).
- **Useful when:** naming an existing EQH/EQL pool at a session extreme ("poor high").
- **Fails when:** given a repair bonus.
- **Validation experiment:** none new (null in CME, BTC and external tests).
- **Existing evidence:**
  - CME hourly proxy +1.6 pp (z 1.1, n 851) [study: amt_profile E-OWN-5].
  - BTC: flat PDH/PDL −2.2 pp vs plain −1.8 pp; the touch count is not monotonic [study: amt_profile B5].
  - NQ practitioner: poor extremes revisited +1.0 pp [−2.8, +4.8] vs tailed; QQQ/SPY "no better than random prices at the same distance" [study-verified: ULTIMA M2.09].
  - EQ density null (ICT-10) [study: amt_profile §0.6].
- **APEX recommendation:** **INCLUDE-OPTIONAL** as a *name* on existing equal-high/low pools at session extremes. No score. Redundancy: 03 F05 (equal highs/lows). It is the same object.
- **Sources:** study: amt_profile §1.10, E-OWN-5, B5, X9.

### Naked (virgin) POC
- **Classification:** C; evidence grade: moderate evidence of no edge (the "84-87% revisited" folklore is a distance artifact). APEX ∞ level: L2.
- **Definition:** The POC of a *completed* session that no later bar's range has touched. It retires on the first touch (bar high ≥ POC ≥ bar low) [study: amt_profile §1.7].
- **Market mechanism:** Hypothesised: unfinished business at the prior session's fair price.
- **Mathematical implementation:** A ring buffer of completed-session POCs with a `touched` flag. **K@** the session end (creation); retired at the first bar whose range contains it. The proper estimator is a survival model with censoring and a distance-matched baseline.
- **Required data:** session profiles.
- **Pine v6 availability:** Feasible (bounded array).
- **Proxy limitations:** POC precision depends on the source bars: p90 error ≈ 1 hourly-bar range from 1H bars [R3b-T1]. Naked status flips on near-misses.
- **Useful when:** display only, if users ask for it.
- **Fails when:** added as a DOL level source.
- **Validation experiment:** E10 H3.1 (pre-registered; cite).
- **Existing evidence:**
  - CME naked POCs ≥ 2 sessions 38.7% vs 43.4% random [study: amt_profile §0.1].
  - BTC −2.7 pp (z −5.8) at 24 h, −6.1 pp (z −5.3) at 120 h (n 5,204) [study: amt_profile B5].
  - QQQ/SPY 85% vs 84% random (+1.9 pp [−0.5, +4.3], 721 sessions) [study-verified: ULTIMA M2.01].
  - The no-baseline folklore of 84-87% within 5 days, falling with distance (< 0.5 ADR 82%, 1-2 ADR 32%) [study: amt_profile X2; weak].
- **APEX recommendation:** **EXCLUDE** as a level source; at most a Debug display. Redundancy: POC (above).
- **Sources:** study: amt_profile §1.7, §0.1, B5, X2, X15; `E10_volume_vwap.md` H3.1.

### Profile shapes (P, b, D, double distribution)
- **Classification:** D / C; evidence grade: none (descriptive; the one testable target rule fails). APEX ∞ level: L2.
- **Definition:** P-shape = volume concentrated high (short covering or buying); b-shape = concentrated low; D = balanced; double distribution = two separated value areas.
- **Market mechanism:** A description of where the session found acceptance.
- **Mathematical implementation:** POC position in the session range, u = (POC − L)/(H − L): P if u ≥ 0.7, b if u ≤ 0.3, else D. Double distribution if the profile has two peaks each ≥ 0.6·max, separated by an LVN trough with depth ≥ 0.3·max. **K@** the session end.
- **Required data:** a session profile.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** Depends on rows and source bars.
- **Useful when:** session-summary text.
- **Fails when:** used for targets. The "balanced target" (POC mirrored by the longer side of the profile; `py-market-profile`) scored −2.4 pp (z −2.0) on CME and −1.9 (z −2.6) on BTC [study: amt_profile B3].
- **Validation experiment:** none.
- **Existing evidence:** as above.
- **APEX recommendation:** **EXCLUDE** (at most Debug text). Redundancy: the value relationship and balance state.
- **Sources:** study: amt_profile §1.15, B3.

### Overnight inventory and the overnight high/low (cross-reference)
- **Classification:** D; evidence grade: moderate null as targets.
- **Definition:** Overnight (Globex) high and low; "overnight inventory" = where the RTH open sits relative to the overnight range (long or short inventory needing correction).
- **Market mechanism:** Overnight participants' positions are said to be corrected early in RTH.
- **Mathematical implementation:** Owned by `03_liquidity_theory.md` F02 (session extremes, including the overnight session). AMT uses the overnight range only as the "inventory" descriptor: inv = (O_RTH − ON_mid)/(ONH − ONL), normally in [−0.5, 0.5]. **K@** the first RTH bar. [R10] It can fall slightly outside that interval if the 09:30 print trades outside the overnight range. It is na when ONH = ONL (a halted or illiquid overnight session).
- **Required data:** OHLC on a futures ETH chart.
- **Pine v6 availability:** Feasible (03 F02).
- **Proxy limitations:** "Inventory" is not observable; this is position in a range.
- **Useful when:** context text only.
- **Fails when:** treated as a correction signal.
- **Validation experiment:** none new.
- **Existing evidence:** ONH +0.9, ONL +1.9 pp vs clock-matched random levels (n.s.) [study: amt_profile E-OWN-3]. The overnight range's after-first-break residual is 0.0 pp (z 0.0) [study: session_stats §2.4].
- **APEX recommendation:** No separate AUCTION feature. The descriptor is INCLUDE-OPTIONAL in the context tooltip. Redundancy: 03 F02.
- **Sources:** study: amt_profile §1.14, E-OWN-3; study: session_stats §2.4.

### Market internals as auction participation (TICK, ADD, VOLD; US index futures only)
- **Classification:** A for the contemporaneous relation (strong); C for prediction (none). The one surviving cell (balanced TICK → both sides raided) is weak. APEX ∞ level: L1 (observed index series) for display; L4 if modelled.
- **Definition:** NYSE TICK (upticks − downticks across listed issues), ADD (advancers − decliners), VOLD (up − down volume). Practitioners use them to classify day type by 10:00-10:30 ET and to "confirm" auctions [study: x1_internals §1].
- **Market mechanism:** Breadth describes concurrent stock-level order flow. Index futures lead the cash market, so internals mostly lag ES at bar scale [study: x1_internals §0, L3].
- **Mathematical implementation:** Optional `request.security("USI:TICK", tf, close[1], lookahead_on)` with `ignore_invalid_symbol = true` and a bar-time freshness guard, because TradingView serves CME data 10 minutes delayed without a real-time subscription. Balanced tape = |30-minute TICK mean| ≤ the sample's lower tercile (≈ 64 in the x1 sample). Owned by INT-1/INT-2 in the x1_internals report.
- **Required data:** USI feeds; RTH only.
- **Pine v6 availability:** +3 requests (TICK, breadth, TRIN), within the 40-request cap [docs]. Feasible, with a delay guard.
- **Proxy limitations:** US-only; vendor scale differences; delayed-feed artefacts. Before alignment, ΔADD "predicted" the next 5-minute ES return with t = +14.3; after alignment −0.009 (t −0.4) [study: x1_internals §0.2].
- **Useful when:** the C2 ledger cell (both sides raided in a balanced tape) on US index futures.
- **Fails when:** fed into direction or draw. Day type from ADD/VOLD by 10:00-10:30 is unrelated to the trend-day score (Spearman −0.12 … +0.13, n 33) [study: x1_internals T1].
- **Validation experiment:** AMT-X6. Replicate the balanced-TICK C2 cell on ≥ 150 new sessions with aligned timestamps. Pass: excess ≥ +3 pp with a day-bootstrap CI excluding 0.
- **Existing evidence:** as above [study: x1_internals §0, T1, T5].
- **APEX recommendation:** **RESEARCH-ONLY** (owned by the intermarket/internals work, Module 14). AUCTION may show a "tape balanced/one-sided" word when the feed is fresh. Redundancy: REG efficiency, RF.
- **Sources:** study: x1_internals §0, §1.1-1.3, §2.3, §2.7.

---

## 4. Interactions and redundancy

**One construct, many names.** AMT renames objects that other modules define. The consolidation rules are:

| AMT construct | Same information as | Owner | Rule |
|---|---|---|---|
| Balance / imbalance | REG efficiency × volatility state | REG (M16) | AMT names the REG state; no second vote |
| Trend-day state, rotation factor, VWAP side | REG trend state, ER | REG | One trend construct; RF and VWAP side are display values |
| Acceptance / rejection | STRUCT ACCEPTED/FAILED; LIQ lifecycle; sweep-reclaim | 04, 03 F18-F19 | One lifecycle state per level |
| Failed auction, 80% rule | Failed breakout; spring/UT | 04, 06 | Event only; no rotation rule |
| Initiative / responsive (location) | Acceptance state + open location | AUCTION | One label, not three confirmations |
| IB, OR | OR pools; session extremes | 03 F02-F03 | Not a new pool family; coinciding levels are named once |
| POC, VA, HVN | VWAP and bands | VOLUME (atlas item 8) | One volume-weighted "value" reference counts at most once in any confluence count |
| LVN, single prints | FVG / liquidity voids | 05 | One void per price region |
| Poor high/low | Equal highs/lows | 03 F05 | Same pool; AMT adds the name |
| Value migration, close vs value | Momentum, PD bias | 10, bias rules | No bias vote |
| Open type, open location | First-30-minute return; gap / ORG object; US cash-open drive | intraday momentum; `05_ict_smc.md` (opening gaps, cash-open drive); 03 PA-2 | Ledger strata, not votes |

**AMT-2: cohort-demeaned (within-snapshot) lifts, the methodological fix every ledger feature needs.**
- **Problem.** A multiplier only *re-ranks candidates at a bar*: v2's `lv.mult` never touches PoT (657, 693-695, 1303-1311). The pooled lift estimator (hits ÷ expected over all probes with a feature) mixes "this feature ranks candidates" with "this feature appears in bars where *every* candidate over- or under-performs its baseline", i.e. clock and volatility regimes. Examples:
  - VP_OUT: pooled 0.85-0.92 vs within-snapshot 0.99-1.06;
  - LVN_BAR on BTC: pooled 0.60 vs 0.83;
  - IN_VALUE: pooled 1.04-1.12 vs 0.97-1.03 [study: amt_profile B6].
- **Estimator.** Every H bars, snapshot all candidates with 0.25 ≤ d/A ≤ maxATR (a cohort). At finalisation:
  - r̄ = mean(y − pBase) over the cohort;
  - per bit b: s_b = Σ_{i∈b}(y_i − pBase_i − r̄); add s_b to fR[b] and s_b² to fV[b] (the cohort is the cluster); add n_b to fN[b] and Σ pBase_i to fE[b].
  - lift_b = 1 + fR/fE; z_b = fR/√fV; gate |z| ≥ 2 and n ≥ 100; shrink w = n/(n + 60); bound ±15% [study: amt_profile AMT-2].
- **Why it matters.** Centring by the cohort mean also cancels, to first order, any bar-level bias in pBase (clock, volatility), so feature lifts are robust before REG and TIME fixes land. It applies equally to ICT, SMC, Wyckoff (CLXREV/CLXEXT) and classic-level bits. CAL (M21) should adopt it as the default feature-lift estimator.
- **[R10] Statistical caveats that CAL must handle.**
  1. *"Cancels to first order" applies only to bias that is common to the cohort.* Demeaning removes a bar-level shift in pBase (clock, volatility state). It does not remove pBase error that varies **within** the cohort, for example a misfit of S(d) at large distances. That error loads onto any bit correlated with distance, such as VP_OUT (beyond-range targets are farther) and NEAR_EDGE. Calibrate pBase in distance bands, or add distance-band indicators to the cohort design, before reading those lifts.
  2. *Repeated looks.* The gate (|z| ≥ 2, n ≥ 100) is re-evaluated on every bar as data accumulate. Under the null, about 5% of bits are gated at any moment, and over a long chart most null bits cross |z| = 2 at some point, so multipliers flicker on and off. Use hysteresis: on at |z| ≥ 2.5-3, off below 1.5-2. Better still, use an always-valid sequential bound.
  3. *Multiplicity.* With 16-25 bits per chart (ICT-1 plus AMT plus Wyckoff), |z| ≥ 2 leaves about one null bit active per chart at any time. A family-wise threshold, roughly |z| ≥ 3 for about 20 bits, together with the existing shrinkage w and the ±15% bound, keeps the damage small.
  4. *Cohorts in which every probe carries bit b* give s_b = 0, which is correct because they carry no ranking information. On sparse charts this makes the effective n much smaller than fN suggests, so the gate's "n ≥ 100" should count only probes in mixed cohorts.

**Correlated AMT features in the ledger.** IN_VALUE, NEAR_EDGE, POC_IN and PATH_THICK are correlated, because a target inside the VA is usually behind a thick path. In the cohort design each gets its own demeaned sum, but the *product* of gated multipliers must be capped (v2-style clamp 0.80-1.25) so that correlated bits cannot compound.

---

## 5. Data requirements and assumptions

**Per asset class**

| Asset class | Volume | Sessions for AMT | Notes |
|---|---|---|---|
| CME equity-index futures (ES, NQ, YM, RTY and micros) | Real exchange volume (unsigned) | RTH 09:30-16:00 ET for TPO, IB and open types; CME day 18:00-17:00 ET for full profiles | ETH is the "regular" session on TradingView, so RTH must be an explicit `time()` window. Roll weeks on continuous contracts. CME data is 10 minutes delayed without a subscription |
| Metals, energy (GC, SI, CL) | Real volume | Pit-hours analogues (e.g. CL 09:00-14:30 ET) are user inputs; default to the CME day | The study and E10 excluded the GC data on hand (contract months interleaved) |
| FX spot | Tick volume (quote updates) | No RTH. AMT sessions are user-defined (e.g. 08:00-17:00 ET, or 17:00-17:00 ET) | Tick-volume profiles are a different quantity from traded volume; TPO is the honest default. 1-second 6E/6B futures bars validate the profile proxies [R3b-T1] |
| Equities / ETFs | Exchange volume (consolidated vs primary: **unverified**) | RTH 09:30-16:00 ET; the official open and close are auction prints | No equity data on hand; claims are theoretical |
| Crypto spot / perps | Single-venue volume | UTC day (00:00-24:00) by default; open types are not meaningful without an open | Venue volume ≠ market volume |
| Cash indices, CFDs | None (zero or na) | As the underlying | AMT-5 time-at-price fallback with a readout |

**Pine data budget.**
- Profiles from 1-minute intrabars cover about 72 ETH days (100K intrabars); from 5-minute intrabars about 360. Crypto (24 h) at 1 minute covers about 69 days. Expert and Ultimate plans raise the cap to 125K / 200K [docs]. Beyond that, profile features are **missing** (M01 flag), never zero. [R10: arithmetic re-checked, check C5.]
- Requests: one `request.security_lower_tf` for intrabars, one `request.security("30")` for the TPO/acceptance clock, and optionally +3 for internals. Well under the 40 cap [docs].
- Drawings: VA/POC lines (≤ 3), LVN boxes (≤ 2 per side), IB lines (≤ 2); all OFF by default.

**Assumptions.** Confirmed-bar evaluation; strict trade-through for liquidity pools, touch for profile levels (POC, VA edges, AR50-like mid levels); clock-matched and volatility-matched baselines for every reach statistic; session-clustered SEs.

---

## 6. Limitations and failure modes

- **RTH-centric theory.** Market Profile was built for pit sessions with a defined open and close. On 23-hour futures, 24-hour FX and 24/7 crypto, the "session" is a choice, and IB, open types and single prints change with that choice. APEX must show the session definition in every AUCTION tooltip.
- **DST and time zones.**
  - US DST shifts RTH in UTC by an hour twice a year. Europe changes on different dates, so the London-NY overlap changes for about 3 weeks in March and about 1 week around the turn of October/November [R10: was "2-3 weeks"].
  - Use `time(tf, "0930-1600", "America/New_York")`. Never fixed UTC offsets or the chart time zone (APEX ∞ §14).
  - `time()` tests the bar *open*: on 1H charts "0930-1600" excludes the 09:00 bar that contains 09:30-10:00 [study: price_action §1.7]. IB and open types therefore require ≤ 30m charts or intrabars.
- **Half-days and holidays.** Sessions under 380 one-minute bars were excluded from T1-T3. In Pine, detect short sessions (the session end before 16:00) and suppress day-type and IB statistics.
- **Platform disagreement.** VA %, tie rules, rows, the session definition and the source bars all move POC/VA. APEX's numbers will not match another platform's profile tick for tick, and the tooltip must say "estimate".
- **Small or single-dataset evidence.** R3b-T2's positive cells come from one instrument (NQ) in one period. The 2026 replication block was 45 days. Calibration of open-type rows per chart will take hundreds of sessions to leave the grey state, which on a 5m chart is beyond the 100K-intrabar horizon. That is an honest limitation: the ledger shows "insufficient data".
- **Drift.** NQ 2022-25 rose strongly (P(up 10:00 → 16:00) = 0.575). Races against driftless geometry are biased toward up-type successes. T2b split by direction to rule this out for OD and outRange; future tests should do the same by default.
- **Volume artefacts.** Roll weeks double volume on continuous contracts. Opening and closing auction prints concentrate volume in the first and last minutes, creating a POC at the open or close price on some days. Crypto wash volume on some venues. FX tick volume.
- **Profiles from coarse bars.** A 1H-bar composite (v2) has a p90 POC error of about one hourly-bar range. Fine for "value is roughly here", wrong for "the naked POC at 5123.25".
- **Asset-class sign flips.** Acceptance (CME −4.3 vs BTC +2.3 pp), thin path (CME −5.8 vs BTC +1.1 pp) and the failed-auction direction (BTC −11.1 pp) differ by asset class. That is why every AMT feature is a per-chart learned bit, never a fixed weight.

---

## 7. Recommendations for APEX (ranked)

1. **AMT-2 · Cohort-demeaned (within-snapshot) lift estimator for every ledger feature** → CAL (M21). **INCLUDE-CORE.** It fixes regime confounding for all features, not only AMT ones [study: amt_profile B6]. [R10] Adopt it with the §4 caveats: within-cohort distance bias, a gate with hysteresis or a sequential bound, a family-wise z threshold, and n counted in mixed cohorts only.
2. **AMT-1 · Fix the profile path cost:** no clamp bonus for beyond-range targets (×1.00), neutral thick (×1.00), mild thin penalty (×0.97), learned replacement once gated → DOL (M17), VOLUME (M10). **INCLUDE-CORE** if a path multiplier is kept; otherwise remove it (neutral).
3. **AMT-5 · Volume-less fallback and data-quality flags:** detect zero/na volume, switch to time-at-price, show "Profile: time-at-price (no volume)", and flag the intrabar coverage limit → VOLUME (M10), Data Integrity (M01). **INCLUDE-CORE.**
4. **Profile engine from ≤ 5-minute intrabars, uniform tick-row allocation with a row cap (N_max ≈ 1,000-2,000 rows; tick rows overflow on fine-tick symbols such as BTCUSDT) [R10]; never close-only** → VOLUME (M10). **INCLUDE-CORE** (computation), display OFF by default. Supported by R3b-T1.
5. **AUCTION context row** (Detailed mode): balance name (from REG), value relationship, acceptance state, initiative/responsive location label, IB extension multiple, open location and type, day-type-so-far → AUCTION (M11), VIS (M25). **INCLUDE-OPTIONAL**, zero weight.
6. **AMT-4 · Honest LVN display** (troughs, in-price LVN, distance limit, truthful tooltip) → VIS (M25). **INCLUDE-OPTIONAL.**
7. **AMT-3 · Composite/session VA and POC lines** (labelled estimates) → VIS. **INCLUDE-OPTIONAL.**
8. **Ledger bits with zero prior:** VP_OUT, PATH_THIN, PATH_THICK, LVN_BAR, NEAR_EDGE, IN_VALUE, EXT_FROM_VALUE, POC_IN; open-type and open-location rows → CAL. **RESEARCH-ONLY → INCLUDE-OPTIONAL** once gated per chart.
9. **Alerts** (optional): acceptance above/below value; IB break; failed extension (named, not traded) → ALERT (M24), confirmed bars only.
10. **Do-not-add list** (feature registry reason codes): naked POCs or VA edges as pool sources, the 80% rule, value migration as bias, LVN as invalidation, the balanced target, profile-shape targets, ×0.85 thick penalty, internals in D, visible-range profiles in signals, `request.footprint()` in the core.

---

## 8. Open questions and Phase 6 experiments

All experiments use `apexstats.py` (E5) and are pre-registered (SHA-256 of section A before the first outcome run).

| ID | Hypothesis (pre-registered) | Outcome | Sample | Horizon | Baseline | Metric / test | Pass criterion |
|---|---|---|---|---|---|---|---|
| AMT-X1 | OD (and directional opens outside the prior range) take the A-period extreme in their direction first more often than geometry | A-extreme race (strict trade-through); secondary: open retest fill − mirror | Held-out RTH data not used in R3b-T2: ES/YM/RTY 1-minute ≥ 2 years, or NQ after 2025-12, ≥ 250 sessions. [R10] 250 sessions give about 47 OD events and SE ≈ 0.037: underpowered. Need ≈ 560 sessions for 80% power at +6.2 pp, ≈ 2,200 at +3.1 pp | 10:00 → 16:00 ET | Driftless geometry G; mirror level | Excess, session-clustered (day-clustered if pooled); one-sided z, plus the up/down split | ≥ +3 pp, 95% CI > 0, both directions, rules unchanged; secondary fill − mirror ≤ −5 pp |
| AMT-X2 | Open-type ledger rows are stable enough to show | Per-chart OD/OTD/ORR race excess | Per-chart rolling, CME and NQ | session | Geometry | Split-half sign agreement | Same sign in both halves for ≥ 70% of instruments; else rows stay grey |
| AMT-X3 | A failed IB extension does **not** rotate to the opposite IB extreme (expected excess ≤ 0) | Opposite IB extreme before the broken extreme + 0.25·IBR | As AMT-X1 | 11:00 → 16:00 | Geometry | Excess; CI | No-rotation rule kept if the CI upper bound is < +2 pp. [R10] With SE ≈ 0.036 at n 155, that needs an estimate ≤ about −5 pp. At a true 0 it needs n ≈ 2,100 events, so failing this bound is not evidence for rotation, and "no rotation rule" stays the default |
| AMT-X4 | The Pine profile engine reproduces the Python reference | POC/VAH/VAL row equality; TPO counts | Fixed fixtures (NQ, 6E, BTC) in PineTS | n/a | Python reference (T1 code) | Exact match / within 1 row | 100% within 1 row; ≥ 95% exact |
| AMT-X4b | 1-minute uniform intrabars give POC error ≤ 0.10 hourly-bar range (median) | POC/VA error vs a 1-second reference | 6E/6B plus ≥ 1 more 1-second instrument (more days) | n/a | 1-second reference | Median / p90 error; VA Jaccard | Median ≤ 0.10, VA Jaccard ≥ 0.95 |
| AMT-X5 | Profile bits have no fixed ranking value across asset classes | Within-snapshot lift of VP_OUT, PATH_THIN, PATH_THICK, LVN_BAR, NEAR_EDGE, IN_VALUE, EXT_FROM_VALUE, POC_IN | NQ 1H/15m 2022-12 → 2025-02 (held out from the study's CME 1H 2025-03 → 2026-04; R10 removed the overlapping 2025-03 → 12), BTC 1H 2023-25 (the study's BTC 1H covered 2017-25, so for BTC this is a re-test, not held out [R10]) | H = 30 bars | Cohort mean residual (AMT-2) | Lift, cohort-clustered z | A fixed default needs the same sign, \|lift − 1\| ≥ 0.03, CI excluding 1 in ≥ 2 asset classes; otherwise learned per chart only |
| AMT-X6 | Balanced TICK tape → both nearest pools raided within 60 min more than distance, clock and volatility predict | Both pools raided | ≥ 150 new aligned sessions (internals + ES) | 60 min | LOO logistic on distance, clock, volatility | Excess; day bootstrap | ≥ +3 pp, CI > 0 |
| AMT-X7 | Rotation factor or profile κ adds to REG for C2 | Both pools raided | NQ 5m/15m 2022-25; BTC 15m | 60 min / 12 bars | REG state + distance + clock | LOO log-loss | Gain ≥ 1%, CI > 0, in 2 asset classes |
| AMT-X8 | (Pre-registered elsewhere) naked RTH POC magnet; LVN speed | As E10 H3.1 / H3.2 | E10 data | E10 | E10 | E10 | E10's frozen criteria (cite, do not duplicate) |
| AMT-X9 | The live trend-day state at 11:00 predicts the close beyond the 11:00 price better than the move-so-far | sign(C_16 − C_11) = state direction | NQ-P split 2022-23 fit / 2024-25 test; CME-R. [R10] Both were already seen by R3b-T2/T3 (continuation logistic, day types, accepted extension), so the test half is not pristine; prefer ES/YM/RTY held-out data | 11:00 → 16:00 | Logistic on (C_11 − O)/ADR14 | Excess vs logistic; session clusters | ≥ +5 pp, CI > 0 on the test half, same sign on CME-R |

**Open questions.**
1. Does OD's A-extreme effect exist in ES, YM and RTY with a long history? The 2026 block was too short. **Data need:** ≥ 2 years of ES/YM/RTY 1-minute bars.
2. Are profiles built from FX *tick* volume closer to 6E futures volume profiles than TPO profiles are? This decides the FX default source (E10 Q5 touches it).
3. Can the profile coverage limit (100K intrabars) be lifted for the ledger by maintaining a coarser 5-minute profile beyond the 1-minute horizon, and does mixing resolutions bias the bits? Phase 4 design question.
4. Does exchange opening-auction data (equities' official open) change open-type classification for SPY/QQQ? There is no equity data on hand.
5. Is the POC-from-inside-VA rotation (+1.9 / +2.0 pp, the same sign on CME and BTC) stable enough on held-out data to become a fixed small multiplier? Covered by AMT-X5; the prior is weak.

---

## 9. Sources

**Tests run in this session** (`/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r3b_tools/`):
- R3b-T1: `r3b_profile_fidelity.py` → `out_r3b_profile_fidelity.txt` (verified re-run: `out_r3b_profile_fidelity_rerun.txt`, identical).
- R3b-T2 / T3: `r3b_open_types.py` → `out_r3b_open_types.txt`.
- R3b-T2b (post-hoc): `r3b_open_types_dirsplit.py` → `out_r3b_open_types_dirsplit.txt`.
- Data: `scratchpad/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv`; `brief/study/amt_data/cme/{ES,NQ,YM,RTY}/*_1min_20260120_20260415.csv`; `brief/study/smt_data/cme/{6E,6B,MBT}/*_tick_*.csv`.

**Study reports (local):** `amt_profile.final.md` (the primary source for all profile, value and AMT-bias numbers); `session_stats.final.md` (§1.9-1.10, §2.4, §2.9, §2.10, O1-O10); `price_action.final.md` (§1.5, §1.7, T4, B3); `x1_internals.md` (§0-2); `wyckoff_sd.final.md` (cross-references); `quant_regime` (via `04_market_structure.md`).

**External sources** (verification status from the study reports; none opened in this session):
- tradeify, "Market Profile Explained With a 589 Session TPO Test" [study-verified].
- tradingstats.net: IB breakout statistics; single prints; high of the day [study-verified].
- ULTIMA "Volume & Time" lessons M2.01, M2.03, M2.09 (independent distance-matched replications; secondary write-ups) [study-verified].
- Osler, C. (2000). FRBNY *Economic Policy Review* 6(2) [study-verified].
- Kavajecz & Odders-White (2004). *RFS* 17(4) [study-verified].
- Chung & Bellotti (2021). arXiv 2101.07410; Garzarelli et al. (2014). *Sci. Rep.* 4:4487 [study-verified].
- Farmer, Gillemot, Lillo, Mike & Sen (2004). *Quantitative Finance* 4(4) [not re-opened by the study; via orderflow_micro].
- Gao, Han, Li & Zhou (2018). Market intraday momentum. *JFE* 129(2):394-414 [study-verified: ict_time E10 (B2); R10 corrected the provenance from session_stats O8, which cites it at A level].
- Fung, Mok & Lam (2000). *J. Banking & Finance* 24(7); Grant, Wolf & Yu (2005). *J. Banking & Finance* 29(5) [study-verified: session_stats §2.9].
- Mesfin (2026). arXiv 2605.04004 (MNQ preprint) [study-verified abstract].
- Chordia, Roll & Subrahmanyam (2002, 2005). *JFE* [study-verified: x1_internals L1-L2].
- Moustafa, Neagu & Kalita (2026). ViperQ, arXiv 2609.13825 (no ablation of AMT features) [study-verified].
- Steidlmayer (CBOT 1985) and Dalton, *Mind Over Markets* (1990): definitions via the study and the practitioner pages it cites. The rotation-factor definition is **unverified** in project sources.
- Practitioner definitions: LuxAlgo concept library (naked POC, poor high/low, 80% rule, open types); axiafutures and marketcalls (poor highs); paracurve and trenddaytrading (open types; not re-opened); Elite Trader thread on the 80% rule.

**Pine v6 documentation** (local mirror, opened this session) [docs]:
- `writing_scripts/limitations.md`: intrabars (100K non-professional, 125K Expert, 200K Ultimate); 500 ms loop limit; 40 unique `request.*()` calls (64 Ultimate); drawing limits (500 lines/boxes/labels, 100 polylines); collections ≤ 100,000 elements; the `request.footprint()` note.
- `reference/request.md`: `request.footprint(ticks_per_row, va_percent, imbalance_percent)`, Premium/Ultimate only, one call per script.
- `concepts/other_timeframes_and_data.md`: `request.security_lower_tf()` returns arrays of all intrabars.
- `concepts/sessions.md`: "For futures, the 'Electronic trading hours' session *is* the regular session" (`session.isfirstbar_regular` row).
- `reference/chart.md`: `chart.left_visible_bar_time`, re-execution on scroll and the alert repainting remark.
- `reference/ta.md`: `ta.vwap(source, anchor)`; `reference/timeframe.md`: `timeframe.change()`.

**Internal cross-references:** `03_liquidity_theory.md` (F01-F05, F18-F19), `04_market_structure.md` (acceptance/failure, range box, quant_regime findings), `05_ict_smc.md` (FVG, liquidity voids, opening gaps, US cash-open drive), `06_wyckoff.md`, `09_volatility.md` (REG, VOL, intraday clock), `10_momentum.md`, the volume and VWAP atlas item 8 (R4b), `apex/research/experiments/E10_volume_vwap.md` (H3.1, H3.2, Q4, Q5), `E16_setups.md` (RG_VAROT, EX_ORB definitions; results not quoted).

---

## Red-team review (R10)

**Reviewer:** R10, independent red team and quality assurance (did not write this document). **Date:** 2026-11-30. **Verdict: PASS WITH FIXES.**
- The document is accurate and unusually careful about baselines. R10 found no fabricated number.
- The author's three new tests reproduce exactly, and every study statistic checked matches its source.
- The corrections fix:
  - two overstated grades or letters;
  - mis-tagged pre-declared and post-hoc cells;
  - held-out samples that overlap data already used;
  - underpowered pass rules;
  - one instrument-agnosticism defect (tick rows) and one normalisation error (rotation factor);
  - an incomplete multiple-testing statement;
  - missing statistical caveats on AMT-2, the one INCLUDE-CORE methodological recommendation.

**What R10 checked** (scripts and outputs in `scratchpad/r10_wyk_amt_tools/`)
- **Reproduction.** R10 re-ran `r3b_profile_fidelity.py`, `r3b_open_types.py` and `r3b_open_types_dirsplit.py` with `venv_E10_volume_vwap`. All three outputs are byte-identical to the author's (`out_rerun_*.txt`).
- **Test code read:**
  - the docstring of `r3b_open_types.py` fixes the definitions before the run, and declares the open-location split as a reporting stratum;
  - POC ties use the CQG midpoint rule; the VA is one-row with ties going up;
  - races use strict trade-throughs; NQ timestamps are shifted −1 minute to the bar open.
  - All match §0 and the entries.
- **Format.** `fields_check.py`: all 23 features carry all 13 fields in order, before and after the edits.
- **Spec coverage.**
  - Spec §6, auction half: all eleven items are present.
  - Spec §2.2 Market Profile and Volume Profile, and the §7 profile items: present.
  - APEX ∞ Part II §4, §4.1 and §4.2: present, except price discovery, competitive auctions and equilibrium. These have no feature entry; the §2 row now names their owners (01, 02, price_action PA-1 / 04 leg engine).
- **Fact-check, about 60 numeric claims**, against these sources (all matched except the items corrected below):
  - `amt_profile.final.md` §0-§5, read in full;
  - `session_stats.final.md`: O1, O4, O8, §1.9, §2.4, §2.9, §2.10;
  - `x1_internals.md`: §0, T1, T5, §2.8;
  - `price_action.final.md`: §0.9, T4, B3, §1.7;
  - `ict_time.final.md`: E10;
  - `WORKSPACE_INSPECTION.md`.
- **Pine docs** (local mirror). All verified:
  - `limitations.md`: intrabars 100K / 125K / 200K; 500 ms loop limit; 40/64 `request.*` calls; drawing limits; 100,000-element collections; the footprint note;
  - `reference/request.md`: `request.footprint(ticks_per_row, va_percent, imbalance_percent)`, one call per script;
  - `concepts/sessions.md`: the ETH-is-regular quote;
  - `reference/chart.md`: re-execution on scroll and the alert-repainting remark;
  - `ta.vwap(source, anchor)`;
  - `time(timeframe, session, timezone)` returns the bar's *opening* timestamp.
- **Maths recomputed** (`r10_math_checks.py` → `out_r10_math_checks.txt`):
  - **C4, Bonferroni.** OD z = 2.82, p = 0.0048, ×15 = 0.072, which confirms the document. The outRange cell has z = 3.10, p = 0.0019, ×15 = 0.029, which the document did not mention.
  - **C5, intrabar coverage.** 72.5 / 256 / 362 / 69 sessions, which confirms the document.
  - **C6, arcsine law.** P(the day's maximum is set in the first hour of 6.5) = 0.257, which supports "a one-hour sample is almost always exceeded".
  - **C8, rotation-factor bound.** See change 13.
  - **C9, tick-row counts.** See change 23.
  - **C10, tick-strict geometry.**
  - **C11, rounding of the T2/T3 cells.** All within 0.001.
  - **C12, VA rules.** The one-row and two-row (CBOT) rules give different VAs on the same toy profile.
  - **C13, κ reference values.**

**Changes made (all marked [R10] in place)**
1. **§0 VA.** Noted that one-row is the platform rule, while the CBOT/Sierra original compares pairs of rows, which gives different VAH/VAL. The T1/T2 code uses one-row with the CQG POC tie rule.
2. **§0 Geometry.** G is now a model probability. Tick-strict levels lower the true G by about 1-2 pp near the extreme, so T2's excess is slightly conservative.
3. **§1.2 TPO vs VP.** The POC gap was "0.15-0.84 hourly-bar ranges"; it is 0.15 (NQ) to 1.00 (MBT, n 9).
4. **§1 LVN finding.** The +7.9 pp is "faster than HVNs", from a secondary write-up. A's own result: 7-9% more volatile at 15 minutes, equal at 1H.
5. **§1 R3b-T1 summary.** "Accurate enough" is a median statement. At 5m the p90 POC error is still 0.42-1.40 hourly ranges on 6E/6B, and the NQ reference is a 1-minute proxy, so its errors are understated. The same caveat is added to the fidelity table.
6. **§2 table, two-way auction row.** Added the owners of the APEX ∞ §4 items that have no feature entry here (completeness).
7. **§2 table and entry, range extension.** E/D became A/D: a break rate is a statistic, not exchange mechanics.
8. **§2 table and trend-day entry.**
   - "Strong" for intraday momentum is now "moderate (exists), none (usable)": R² 1.6% in sample / 1.2% out of sample, and 0 of 14 MNQ families pass after costs [ict_time E10].
   - "Late-day flows … are the documented mechanism" is softened to "not verified in project sources".
   - The Gao provenance is corrected: B2-verified in ict_time E10, where session_stats O8 cites it at A level.
9. **§2 table, open types.** "First published statistic" became "first project statistic (none published)", with "n 134 decided" (the table's 135 includes one undecided session).
10. **§2 table and LVN entry.** The letter was "A". The claim APEX uses (bar-scale LVN speed) is D with weak support. The A applies only to the book-gap mechanism (Farmer et al. 2004), which the project never re-opened.
11. **Opening-auction entry.**
    - The location cells were tagged "[R3b-T2b, post-hoc]". They are pre-declared T2 strata; only the up/down split is post-hoc.
    - Added: the outRange cell nominally survives Bonferroni (adjusted p ≈ 0.03), but it failed on CME-R (−5.1 ± 5.0, n 74) and overlaps OD (60 of 135 OD sessions). Grade stays weak.
    - The +6.9 pp RTH-gap result is tagged "A only".
12. **Open-types entry.** Multiple-testing arithmetic recomputed, and the outRange cell cross-referenced.
13. **Rotation factor.** RF* = RF/(2·k) can never reach ±1 (maximum 0.75 at k = 4) because there are k − 1 comparisons. Corrected to RF/(2·(k − 1)), na for k < 2.
14. **Balanced-TICK threshold.** "~65" became "~64", as in x1_internals T5.
15. **AMT-X1 power.** 250 sessions give about 47 OD events (SE ≈ 0.037). Eighty per cent power needs about 560 sessions at +6.2 pp, or about 2,200 at +3.1 pp. Pool ES/YM/RTY instead.
16. **AMT-X3 power.** "CI upper bound < +2 pp" needs n ≈ 2,100 at a true 0, so failing it is not evidence for rotation.
17. **AMT-X5 samples** (acceptance entry and §8). NQ 2022-25 overlaps the study's CME 1H from 2025-03-21, so it is restricted to 2022-12 → 2025-02. BTC 2023-25 was in the study's 2017-25 set: a re-test, not a hold-out.
18. **AMT-X9.** The NQ-P 2022-23 / 2024-25 halves and CME-R were already seen by T2/T3, so they are not pristine.
19. **TPO rows.** The formula labelled "rows =" computes k (ticks per row). Fixed, with a warm-up fallback while ADR14 is na.
20. **Volume-profile rows.**
    - Tick rows are not instrument-agnostic: about 300,000 per BTCUSDT day and about 800,000 per 120-hour composite, over the 100,000-element cap.
    - Added h = τ·max(1, ceil(R_ref/(N_max·τ))) with N_max ≈ 1,000-2,000, plus re-basing of the difference array.
    - §7 recommendation 4 updated to match.
21. **κ.** Added reference values (normal profile ≈ 0.35, flat profile 0.70) and na guards.
22. **Overnight inventory.** It can fall outside [−0.5, 0.5]; na when ONH = ONL.
23. **Data budget.** Added crypto (69 days at 1 minute) and the 125K / 200K plan caps.
24. **AMT-2, §4.** Added four caveats that CAL must handle:
    - demeaning cancels only cohort-common pBase bias, not distance-varying bias, which loads onto VP_OUT and NEAR_EDGE;
    - repeated looks: the gate is re-tested every bar; use hysteresis or a sequential bound;
    - multiplicity: with 16-25 bits, about one null bit is active at any moment at |z| ≥ 2;
    - all-bit cohorts contribute s_b = 0, so n should be counted in mixed cohorts only.
    - §7 recommendation 1 references these caveats.
25. **§6 DST.** "2-3 weeks" is right for March only. Autumn is about 1 week.

**Classification and honesty check.**
- After these edits the E/A/D/C letters match the claims APEX would rely on.
- Initiative and responsive labels are explicitly location labels, not order flow.
- "Excess" and "OTF" intent are marked as order-flow claims that bars cannot verify.
- No score is called a probability. Empirical hit rates carry n, and G is labelled a model value.
- No web source was opened by R10.

**Residual concerns (not fixed; for Phase 4/6)**
1. **The only new positive result is weak.** The OD race (+6.2 pp) and the directional-outRange race are both from one instrument and one period (NQ 2022-25), and both failed on the small 2026 block. Expect shrinkage. AMT-X1 must use ES/YM/RTY with ≥ 560 sessions (better ≥ 2,000); NQ-P is no longer pristine.
2. **Hold-out bookkeeping.** NQ 1m 2022-25 is the declared hold-out for many experiments across 06 and 07 (WYK-X1-X4, AMT-X1, X5, X9). A shared registry in E5 must record which runs touched which data and date range.
3. **Profile fidelity rests on 49 FX/MBT sessions with a true 1-second reference.** NQ was measured against a 1-minute proxy. AMT-X4b (more 1-second data) should run before the "≤ 5-minute intrabars" rule is treated as settled, particularly for tails (p90).
4. **Coverage.** At 1-minute intrabars, profile features exist for only about 72 ETH days. Per-chart ledger bits for profile features will therefore stay grey on most charts, and Open question 3 (mixing 1-minute and 5-minute profiles) is a bias risk to test, not a free fix.
5. **AMT-1's ×0.97 thin-path penalty** has a fixed sign, but BTC's within-bar thin effect is +1.1 pp. The penalty is small and the learned lift replaces it once gated, so this is acceptable, but it is a fixed weight on an asset-class-dependent sign.
6. **Volume semantics by feed** (equities consolidated vs primary; FX tick volume; single-venue crypto) remain unverified. The VA and POC are labelled estimates, which is the right mitigation.
7. **AMT-2 is the right estimator but not yet a specification.** Phase 4 must fix the sequential gate, the multiplicity threshold, distance-band calibration of pBase and the single-ledger integration with CAL-3. That should happen before any bit is allowed to move rankings.
