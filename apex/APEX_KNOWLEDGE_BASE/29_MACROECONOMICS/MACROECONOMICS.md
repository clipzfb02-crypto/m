# 29 · Macroeconomics, intermarket context and event risk

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

**Role:** R7b, the macro, intermarket and event-risk researcher. **Key:** `K5_macro_news`.
**Spec coverage:** APEX ∞ Part VII §15 (macroeconomic and intermarket analysis) and §15.1 (news and event risk). Also used: Part I §1.3 (evidence levels), Part XXIII §31.1 (the A-K template) and Part XXVII (prohibitions).
**Modules touched (Part XIII):** 01 Data Integrity, 02 Instrument Normalization (§2.8), 09 Volatility, 12 Session, 14 Intermarket, 16 Regime, 20 Forecast, 21 Calibration, 22 Risk Assessment, 23 Signal, 24 Alert, 25 Visual, 26 Debug.

**History of this document**
- 2026-12-01: the pre-registration and the event calendar were written. The session was then interrupted.
- 2026-12-03 (resumed session):
  - the pre-registration hash was checked (unchanged);
  - the calendar was re-verified against official pages, saved verbatim this time;
  - every test was run, followed by the post-hoc checks;
  - this document was written.

---

## How to read this document

**Evidence level** (spec §1.3) is tagged on every concept:
- **[L1]** observed;
- **[L2]** derived measurement;
- **[L3]** objectively defined event;
- **[L4]** model interpretation;
- **[L5]** discretionary hypothesis. L5 is never stated as fact.

**Source type**
- **[PR]** peer-reviewed.
- **[WP]** working paper or staff report: an official institution, but not refereed.
- **[OD]** official documentation (Fed, BLS, EIA, the Pine v6 manual).
- **[ED]** educational.
- **[PH]** practitioner hypothesis or practitioner research.

**Verification**
- **(opened)**: I opened the page, PDF excerpt or abstract in this session (2026-12-03). I claim only what that text says.
- **(study-verified: key)**: verified by a project study or atlas report named by its key.
- **(unverified)**: neither of the above.

**Test tags**
- **[K5-T1…T5]**: pre-registered tests in `apex/validation/python/kb/K5_macro_news/`.
  - `PREREG.md` has SHA-256 `60b4ee44…ce7ba`, stored in `out/prereg.sha256` on 2026-12-01 09:46 UTC, before any outcome statistic was computed.
- **[K5-P1…P5]**: post-hoc checks written after outcomes were seen. They are labelled and are not confirmatory.
- **"not tested here"**: the claim has no test in this folder.

**What already exists, and how this document builds on it rather than repeating it**

| Prior work | What it covers | What this document adds |
|---|---|---|
| Atlas 15 intermarket (`apex/MARKET_KNOWLEDGE_BASE/15_intermarket.md`, R7) | Reference-symbol registry, alignment, rolling correlation, I1-I23. Includes manual event windows (I18), the abnormal-move detector (I19), the VIX1D cross-check (I20), yield curve (I22) and basis (I23). | Instrument mechanics are **not** repeated; this document cites them as "atlas 15 Ix". It adds the macro mechanisms, the first validation of I19, data-backed window widths and multipliers for I18, and correlation **by regime** with a heteroskedasticity correction. |
| E11 (MTF + intermarket, pre-registered) | Intermarket gets zero directional weight. Correlations are unstable. Lead-lag has no out-of-sample skill. | A regime decomposition and a forecastability test of correlation (T4). |
| Study x1_implied_vol | Event detector from VIX1D/VIX. Event-hour multipliers on ES 1h. Its dates were typed from public calendars, not fetched (x1 §2.7). | The same multipliers replicated with **fetched** dates [K5-T2 M6]. Minute-level resolution over 3 years. |
| Study asset_specific ASSET-5 | Event-window design. GC reacts more than CL at FOMC (n = 8). | Release-minute ratios for 15 CME roots and BTC. |
| E8 (session/time), E4 (volatility regime) | Time-of-day clock and volatility regime. | The unconditional 08:30/10:00/14:00 signature, with a weekend placebo [K5-T1]. |

---

## 0. Executive summary

### 0.1 What was tested (all on real data, chronologically clean, no lookahead)

**Data**
- **S1:** NQ continuous 1-minute, 2022-12-27 → 2025-12-11 (771 weekdays). The primary sample.
- **S2:** 15 CME roots, 1-minute, 2026-01-20 → 2026-04-15. A second, later quarter.
- **S3:** BTC/USD 1-minute, 2023-2025.
- **S4:** CME 1-hour, 2025-03-21 → 2026-04-15, with Cboe VIX daily.

**Calendar**
- Built only from official pages: Fed FOMC calendar, BLS CPI and Employment Situation archives, EIA WPSR schedule.
- Fetched and re-verified on 2026-12-03 (§3.E).

| Pre-registered hypothesis | Result | n | Verdict |
|---|---|---|---|
| **H1-0830**: unconditional 08:30 ET volatility bump on NQ 1m | J = 4.44 [4.04, 4.84], **rank 1 of 1,020** minutes. Median-based J 2.24, so the bump occurs on ordinary days too ("everyday"). Replicated in 2026: ES 2.77 [2.08, 3.56], NQ 2.79 [2.12, 3.52]. J is the jump relative to the previous 10 minutes, not absolute volatility: in mean 1m range 08:30 ties the cash open (14.1 vs 14.0 bp), and in median range it ranks only 95th (5.7 vs 12.8 bp) [R10] | 771 days; 62 days | **PASS** |
| H1-1000 | J 1.61 [1.54, 1.68], rank 12 (rule: ≤ 10). ES 2026: 1.47 [1.29, 1.65] | same | **FAIL** |
| H1-1400 | J 1.56 [1.46, 1.70], rank 15. ES 2026: 1.24 [1.11, 1.39] | same | **FAIL**. The pre-registered T1 class is "mixed" (J_med 1.36). T2 shows the 14:00 excess comes from FOMC days |
| Placebo: BTC weekends (no US releases) | 08:30 J 1.09 [0.99, 1.21], rank 227. BTC weekdays: 3.27 [2.94, 3.63], rank 1 | 307 / 769 days | placebo behaves as expected |
| **H2-CPI**: release-minute variance ratio, CI lower bound > 2 | VR(1) **35.0 [19.8, 58.8]**. Release-bar range R0 7.2 [6.1, 8.5] | 34 releases / 680 control days | **PASS** (Holm p 0.002 for CPI, NFP and FOMC alike; that is the resolution floor of a B = 2000 bootstrap) |
| **H2-NFP** | VR(1) **18.5 [10.1, 31.4]**; R0 6.2 [5.1, 7.4] | 34 / 680 | **PASS** |
| **H2-FOMC** | VR(1) **39.8 [19.6, 73.0]**; R0 6.1 [5.0, 7.6] | 24 / 723 | **PASS** |
| H2-EIA: CL release-bar range ratio, CI lower bound > 1.5 | R0 1.75 [1.46, 2.04] as run. That CI is too narrow: t2 repeats the 48 control days once per event and resamples the 624 copies as independent. Resampling control days instead gives **[1.34, 2.24]**, one-sided p(R0 ≤ 1.5) 0.12 [R10, r10_checks2 §1] | 13 / 48 | **FAIL** (one quarter; not "narrowly" once the bootstrap is corrected) |
| H3: abnormal-move detector usable (recall ≥ 0.6 and ≤ 1 false flag per control day) at the primary k = 4 | Recall 0.93, but **2.41 false flags per day** | 90 events / 641 days | **NOT MET** at k = 4. Met at the sensitivity value k = 6 (recall 0.78, 0.40 per day), and met in each year [K5-P3]. Not "stable", though: 2025 runs at 0.95 false flags per day (one day had 71), against 0.12-0.15 in 2023-24. **98% of all 24-hour weekday flags are not at a listed release** |
| H4a: the rise in equity-index correlation in high VIX is purely volatility-induced (Forbes-Rigobon) | Raw rise in all 3 pairs (Holm p 0.003, the resolution floor 3/1001 of a B = 1000 bootstrap with 3 tests). After the FR adjustment: ES-MYM −0.002 [−0.12, 0.12]; ES-NQ −0.105 and ES-M2K −0.084 (over-corrected) | 5,971-5,989 hours | Strictly supported for 1 of 3. **No pair shows a correlation rise beyond the volatility effect** |
| H4b: a cross-asset correlation keeps its sign in all 3 VIX regimes | Only **ES-BTC** (+0.37 / +0.46 / +0.60). **ES-CL +0.08 / −0.01 / −0.50**; SI-CL and CL-BTC flip sign | 4,276-5,973 hours | 1 of 6 stable |
| H4c: last block's correlation forecasts the next better than the long-run mean | 0 of 9 pairs after Holm (best: ES-CL, raw p 0.007, Holm 0.06). The three oil pairs' iid-bootstrap CIs exclude 0 before Holm. That edge comes entirely from the March-April 2026 break (98-118% of the summed loss gap is in the last 8 blocks), and with a moving-block bootstrap p is 0.09-0.39 [R10] | 35-49 blocks of 120 h | prediction confirmed after Holm. No robust persistence edge; for oil pairs the recent value tracked one regime break better |
| H5a: pre-FOMC drift (Lucca & Moench 2015) on NQ | +14.3 bp [−17.3, +47.1], p 0.18. 2025: +2.2 bp. ES 1h: −16.1 bp. Without 2024-06-12, whose 24-hour window also holds a CPI release (+168 bp that day): +8.0 bp [−23.6, +39.2] [R10, post hoc] | 24 / 8 meetings | **NOT SUPPORTED** |
| H5b: the first 5 minutes after a release predict the next hour's direction | Spearman: CPI −0.24 [−0.52, 0.07], NFP −0.18, FOMC +0.16; pooled −0.16 [−0.35, 0.07] | 91 releases | **NOT SUPPORTED** (Holm ≥ 0.54) |

### 0.2 What it means for APEX

1. **Scheduled releases are the largest predictable volatility events in the data. No directional regularity was found in them.**
   - The NQ release minute carries 18-40× the variance of the same minute on control days, and the 1-hour bar 3.4-4.0×.
   - Neither the pre-FOMC drift nor the first-move continuation survived [L2, K5-T2/T5].
   - "No directional regularity found" is all T5 supports. T5a's minimum detectable effect is about 46 bp, and T5b has n = 24-34 per class, so a small directional effect cannot be ruled out.
   - So event information enters APEX only as **variance and abstention**, never as direction.
2. **Pine has no event calendar** [OD, Pine manual].
   - `request.economic()` returns values, not a release schedule.
   - APEX therefore ships an **empty, user-entered event list**. Its state is "event risk: unknown (no calendar entered)" until the user enters dates.
   - It never invents timestamps and never pre-fills dates.
   - A recurring "possible release" preset is justified **only for 08:30 ET** on US-macro-sensitive symbols (T1 PASS). The 10:00 and 14:00 presets are not justified unconditionally.
3. **Default window widths, from the pre-registered design rule [K5-T2]:**
   - pre-release window: 5 minutes for every class. No class met the pre-registered 15-minute condition (a [t0−5, t0) CI lower bound > 1.5). NFP's last-5-minute ratio of 2.41 [1.07, 4.93] is significant but small, and FOMC's pre-release variance is *lower* (×0.63);
   - post-release window: CPI 30 minutes; FOMC 120 minutes; NFP 120 minutes (the rule's ceiling: NFP days stay elevated beyond 2 hours).
   - These widths are **fragile** [R10]. The rule picks the first grid value with C(k) ≥ 0.8, and C is a ratio of noisy sums:
     - CPI gives 30 on 29 of 34 leave-one-out runs, but only 76 of 500 day-bootstrap resamples (5: 143, 90: 139, 15: 90). The k80 bootstrap CI is 21 [1, 82] minutes.
     - NFP gives ">120" on 67% of resamples (k80 141 [18, 152]). Mapping ">120" to 120 is an author choice the pre-registered rule does not define (§7).
     - FOMC gives 120 on 81% and 90 on 19% (k80 102 [81, 116]).
     - Treat the widths as order-of-magnitude defaults the user can change, not as measured constants.
4. **Macro and intermarket context is display-only for direction.**
   - Cross-asset correlations change sign with regime (ES-CL, SI-CL, CL-BTC).
   - The last correlation does not forecast the next better than the long-run mean after Holm. For the oil pairs the recent value did better in one episode (March-April 2026), which is not a robust edge (§4.I).
   - The equity-block correlation rise in stress is what volatility alone produces.
   - Hence no hard-coded macro relationship, consistent with spec §15.
5. **Final classification of macro context in APEX:**
   - **Event windows:** a **confidence reducer** (abstain from new markers, widen the cone, flag costs).
   - **Macro and intermarket readings:** **display-only**.
   - **Any directional macro prior** (pre-FOMC drift, "dollar up ⇒ gold down", "yields up ⇒ NQ down"): **excluded**.
   - The decision table is in §6.

---

## 1. What a Pine indicator can and cannot know about macro events

| Information | Available in Pine v6? | How | Knowable at | APEX use |
|---|---|---|---|---|
| Release **calendar** (date and time of CPI, NFP, FOMC, …) | **No feed** | Only what the user types into an `input.text_area` list (manual reference/input.md:450) | Before the event (user-entered) | Event windows (§5). Empty by default |
| Release **values** (CPI level, GDP growth, …) | Yes, as a series | `request.economic(country_code, field, gaps, ignore_invalid_symbol)` "Requests economic data … GDP, inflation rate, etc." (manual reference/request.md:92-120) [OD (opened)] | **Unverified**. The manual says that with `barmerge.gaps_on` "a value only appears on the current chart bar when it first becomes available from the function's context". It does not say whether that is the release instant or the reference period. | **EXCLUDE** for event timing. RESEARCH-ONLY for display: there is no consensus forecast, so no surprise can be formed |
| Consensus expectations, surprises | **No** | Not in Pine; proprietary surveys | n/a | Not possible |
| Next earnings date (stocks) | Yes | `earnings.future_time`: "expected time of the next earnings report, or na … only fetched once during the script's initial calculation" (manual reference/earnings.md:45-57) [OD (opened)] | Live only (next report) | INCLUDE-OPTIONAL for stock charts (§5.7) |
| Unscheduled news | **No** | none | n/a | Never claimed |
| Options-implied event pricing | Indirect | `request.security` on VIX1D and VIX (US index charts) [study-verified: x1_implied_vol §0.7] | Prior close | Cross-check only (atlas 15 I20) |
| Price reaction | Yes, after the fact | Chart OHLCV: abnormal-move detector (§3.I T3) | Bar close (after the move) | "Abnormal move" flag. **Never "news"** |
| Clock and DST | Yes | `timestamp(timezone, year, month, day, hour, minute, second)` (manual reference/time.md:417-428) [OD (opened)]; IANA zone names handle DST | Always | Window arithmetic |

**Three rules follow** (spec §15.1, Part XXVII items 7, 10, 22):
- "event risk: unknown" is a distinct state from "no event";
- every event label says "user-entered";
- a recurring preset says "possible release time", never "scheduled release".

---

## 2. Macro drivers (A-K each)

These are the variables that §15 lists. For each one, the questions are:
- what it is;
- how it reaches futures prices;
- what can be measured at the horizons APEX works on (minutes to days);
- what APEX should do with it.

**The governing fact.** Almost all macro information reaches intraday prices through **scheduled releases**.
- A release concentrates price discovery into minutes.
- It does so with an unpredictable sign: no consensus is available in Pine, and T5 found no directional regularity.
- So the measurable intraday macro effect is a **variance** effect. Each A-K entry therefore points to §3 for its event numbers.

### 2.1 Central-bank policy and interest rates

**A. Concept**
- The Federal Open Market Committee sets the federal funds target range at eight scheduled meetings a year.
- The statement is released at **2:00 p.m. ET** [OD (opened): "For release at 2:00 p.m. EDT", monetary20240918a.htm].
- Four meetings a year carry a Summary of Economic Projections, marked "*" on the calendar [OD (opened), Fed calendar].
- Minutes follow, "generally published three weeks after the day of the policy decision", also at 2:00 p.m. ET [OD (opened), monetary20241009a.htm].
- Event classes: [L1] the statement time and the price; [L3] the event window.

**B. Foundation**
- Bernanke & Kuttner: "a typical unanticipated rate cut of 25 basis points is associated with an increase of roughly 1 percent in the level of stock prices" (CRSP value-weighted, June 1989-December 2002). "Most of the effect … can be traced to its implications for forecasted equity risk premiums" [WP (opened): NY Fed Staff Report 174 / FEDS 2004-16; the published *J. Finance* 2005 version was not re-opened].
- Lucca & Moench: +49 bp in the S&P 500 in the 24 hours before scheduled FOMC announcements since 1994. The return "from right before the announcement until the market close is essentially zero". "Realized volatility and trading volume are lower in the hours before FOMC announcements" [PR, *J. Finance* 2015; NY Fed SR 512 (opened)].
- A later study finds the drift "essentially disappeared after 2015" [PR, Kurov, Wolfe & Gilbert, *Finance Research Letters* 2021, DOI 10.1016/j.frl.2020.101781 (abstract opened; authors and quote re-verified by R10)].

**C. Mechanism**
- The policy rate and its expected path enter discount rates, risk premia, the dollar and the opportunity cost of gold.
- At the announcement the *unexpected* component moves prices; the expected part is already priced.
- The press conference (2:30 p.m. ET by convention, unverified here) adds a second information burst.

**D. Mathematics**
- Response regression: r_t = α + β·s_t + ε_t, where s is the policy surprise in percentage points.
- Bernanke-Kuttner's "1% per −25 bp" implies β ≈ −4 (% per pp) [derived; t8_math_checks].
- The surprise s needs fed funds futures. Kuttner's construction from the change in the implied rate, scaled by days remaining, is cited in Lucca & Moench (opened) but not opened itself (unverified formula).
- For APEX the usable quantity is the **unsigned** variance ratio (§3.D).

**E. Data**
- The FOMC calendar: fetched, verbatim copy in `events/`.
- Fed funds futures (ZQ) are not in the local data. A TradingView ticker such as `CBOT:ZQ1!` is unverified.

**F. Implementation**
- Pine: user-entered FOMC lines in the event list (§5); optionally a ZQ reference, display only.
- Offline: event study T2 and drift test T5.

**G. Reliability** [K5-T2, S1 NQ 2023-2025]
- Release minute VR(1) ×39.8 [19.6, 73.0]; release-bar range R0 ×6.1 [5.0, 7.6].
- **SEP meetings ×65.9 [29.8, 126.3] vs non-SEP ×13.7 [6.8, 21.2]** at the release minute (12 vs 12 meetings; descriptive).
- Pre-release 30 minutes **×0.62 [0.42, 0.89]**: quieter before the decision, matching Lucca & Moench's finding of lower pre-announcement volatility.
- Only 9% of the 3-hour excess variance falls in the release minute. **51% falls in 14:30-15:30** [K5-P2], the press-conference hour.
- By year: R0 6.7 (2023), 7.3 (2024), 4.6 (2025).

**H. Failure**
- Unscheduled (inter-meeting) actions are not on the calendar.
- The calendar is revised: the study recorded a 2027 revision (atlas 15 I18), and the page is "tentative until confirmed".
- A notation vote with no statement (2025-08-22 on the fetched page) must not create a window.
- The direction of the reaction is unforecastable without a surprise measure (T5b: FOMC ρ +0.16 [−0.30, 0.61]).

**I. Validation**
- T2 and T5 done (§3.I).
- Open: an event-aware σ improving out-of-sample touch log-loss inside FOMC windows (atlas 15 IM-E6). Not tested here.

**J. APEX integration**
- Module 12 (event list), Module 22 (risk), Module 20 (cone variance), Module 23 (abstention).
- **INCLUDE-CORE** as an event class. **EXCLUDE** as a directional input, including the pre-FOMC drift (T5a NOT SUPPORTED).

**K. Sources:** Fed calendar and press releases [OD (opened)]; Bernanke & Kuttner [WP (opened)]; Lucca & Moench [PR/WP (opened)]; Kurov, Wolfe & Gilbert 2021, "The disappearing pre-FOMC announcement drift" [PR (opened)].

### 2.2 Inflation (CPI; also PPI and PCE)

**A. Concept**
- The Consumer Price Index is released monthly by BLS. It is embargoed until **8:30 a.m. ET** [OD (opened): cpi_02132026.htm "embargoed until 8:30 a.m. (ET) Friday, February 13, 2026"].
- PPI (BLS) and PCE (BEA) are other inflation releases. Their usual 08:30 ET time was **not verified in this session**.

**B. Foundation**
- Ederington & Lee: "these announcements are responsible for most of the observed time-of-day and day-of-the-week volatility patterns" in interest-rate and FX futures.
  - "While the bulk of the price adjustment to a major announcement occurs within the first minute, volatility remains substantially higher than normal for roughly fifteen minutes and slightly elevated for several hours."
  - "These subsequent price adjustments are basically independent of the first minute's return."
  - [PR, *J. Finance* 48(4) 1993 (abstract opened)]
- Andersen, Bollerslev, Diebold & Vega: "announcement surprises produce conditional mean jumps … bad news has greater impact than good news" (5-minute FX, 1992-1998) [PR, *AER* 93(1) 2003 (abstract opened)].
- **Inflation regime and the stock-bond correlation.**
  - Practitioner-academic research documents a positive stock-bond correlation in the 1970s-90s and a negative one in roughly 2000-2020, driven by inflation [PH/ED, AQR, "A Changing Stock-Bond Correlation", *J. Portfolio Mgmt.* (excerpt opened)].
  - Molenaar et al. find that "volatility of real interest rate changes and inflation changes should have a positive effect on the stock-bond correlation" [PR, *Financial Analysts Journal* 2024 (excerpt opened)].
  - This upgrades atlas 15 I10's "[unverified]" note on sign changes.

**C. Mechanism**
- Inflation news moves expected policy rates and therefore discount rates.
- When inflation uncertainty dominates, stocks and bonds fall together on hot prints (a positive stock-bond correlation). When growth uncertainty dominates, they diverge.

**D. Mathematics**
- The standard surprise is S = (A − E)/σ_(A−E), the actual minus the consensus, standardised.
- The consensus E is unavailable in Pine and in our data. So **only unsigned effects are measurable** here: R0 and VR(k) (§3.D).

**E. Data:** the BLS CPI archive (fetched); release date = archive file name, verified on 3 files.

**F. Implementation:** the `CPI` class in the event list (§5); default window pre 5 / post 30 minutes.

**G. Reliability** [K5-T2]
- NQ (S1): R0 ×7.2 [6.1, 8.5]; median ratio ×13.5. VR(1) ×35.0; VR(5) ×24.8; VR(15) ×16.6; VR(60) ×8.5.
- **56% of the 3-hour excess variance is in the release minute** (C(1) = 0.56). k80 = 21 minutes.
- Whole-day 07:00-16:00 variance ×1.77 [1.05, 2.86].
- Stable by year: R0 7.2 / 6.4 / 8.2.
- Cross-asset, S2 2026 (n = 2-3, descriptive; ZN, ZB, 6J and GC have n = 2): VR(5) ES 8.9, NQ 8.1, YM 7.4, RTY 10.5; ZN 3.2, ZB 4.2; 6J 5.1; GC 5.1. **CL 0.8, i.e. no detectable reaction** in this quarter.
- BTC (S3): VR(1) ×21.0 [11.7, 36.4].

**H. Failure**
- Shifted or cancelled releases. The fetched archive jumps from 2025-10-24 to 2025-12-18 (shutdown period), and the 2025-10-24 release came on a Friday outside the usual pattern. A weekday rule would have been wrong.
- The sign of the reaction is regime-dependent (C) and unforecastable here (T5b: CPI ρ −0.24 [−0.52, 0.07]).

**I. Validation:** T1, T2 and T5 done.

**J. APEX integration**
- Modules 12, 20, 22, 23.
- **INCLUDE-CORE** (event class).
- **EXCLUDE** as direction.
- Showing the stock-bond correlation regime is **RESEARCH-ONLY**: there is no yields feed in the local data beyond one quarter of ZN.

**K. Sources:** BLS [OD (opened)]; Ederington & Lee 1993 [PR (opened)]; ABDV 2003 [PR (opened)]; AQR JPM [PH (opened)]; Molenaar et al. 2024 [PR (opened)].

### 2.3 Employment (Employment Situation / NFP; weekly claims)

**A. Concept**
- The monthly Employment Situation report (payrolls, unemployment) is embargoed until **8:30 a.m. ET** [OD (opened): empsit_02112026.htm "embargoed until 8:30 a.m. (ET) Wednesday, February 11, 2026"].
- It is usually on a Friday, but **not always**: the fetched archive has Wednesday and Thursday releases in 2025-26.
- Weekly jobless claims are on Thursdays. Their 08:30 time was not verified here.

**B. Foundation**
- Ederington & Lee 1993 "identify those announcements with the greatest impact" [PR (abstract opened)]. The opened abstract does not name them. Study ict_time attributes the employment-Friday weekday pattern to that paper [study-verified: ict_time §0.1].
- Lee (2012, *RFS* 25(2)): jumps follow FOMC, NFP and claims [study-verified: asset_specific E5].

**C. Mechanism:** labour data shift growth and policy expectations. Rates futures react most directly.

**D. Mathematics:** as §2.2 (unsigned VR).

**E. Data:** the BLS Employment Situation archive (fetched).

**F. Implementation:** the `NFP` class; default pre 5 / post 120 minutes.

**G. Reliability** [K5-T2, P1]
- NQ: R0 ×6.2 [5.1, 7.4]; VR(1) ×18.5 [10.1, 31.4].
- **Slow decay: C(60) = 0.52, k80 = 141 minutes.** NFP days stay elevated through the cash open: the 09:30-10:30 ratio is ×1.47 [1.00, 2.03].
- This is **not** a Friday effect. Against Friday-only control days the VR and decay are unchanged [K5-P1: VR(60) 5.76 vs 6.09; C(60) 0.51 vs 0.52].
- Cross-asset, S2 (n = 2-3, descriptive): **rates react most** (VR(5) ZN 47.7, ZT 37.2, ZB 33.8); then SI 29.9, GC 27.0, RTY 21.5, YM 19.1, ES 17.3; CL 1.5.
- BTC: VR(1) ×11.4.

**H. Failure:** the release date moves (shutdown 2025: 2025-11-20 Thursday; 2026-02-11 Wednesday; a Friday rule fails).

**I. Validation:** done (T2). Weekly claims are not tested separately; they are part of the unconditional 08:30 bump (T1).

**J. APEX integration:** **INCLUDE-CORE** (event class); EXCLUDE as direction.

**K. Sources:** BLS [OD (opened)]; Ederington & Lee [PR (opened)]; Lee 2012 [PR (study-verified)].

### 2.4 Treasury yields and the yield curve

**A. Concept**
- Treasury yields at each maturity.
- The **term spread**, e.g. 10-year minus 3-month. Estrella & Mishkin use "the spread between the interest rates on the ten-year Treasury note and the three-month Treasury bill" [WP/ED, NY Fed *Current Issues* 2(7) 1996 (opened)].

**B. Foundation**
- Estrella & Mishkin's probit maps the spread to the probability of recession **four quarters ahead**. Their table: 5% at a spread of 1.21 pp, 10% at 0.76, 15% at 0.46, 20% at 0.22, 25% at 0.02 (rows as seen in the opened excerpt). The five rows fit a single probit Φ(−0.66 − 0.82·s) to within 0.08 pp, so they are internally consistent [R10, r10_checks2 §4]. That checks the transcription only. The fitted values are not Estrella & Mishkin's published coefficients.
- Lucca & Moench: the pre-FOMC drift was larger when the curve slope was low [opened].

**C. Mechanism**
- Yields are discount rates and policy expectations.
- An inverted curve signals expected cuts, historically ahead of recessions.
- The relevant horizon is **quarters**, not the minutes-to-days of DOL targets.

**D. Mathematics**
- Price-yield: ΔP/P ≈ −D_mod·Δy + ½·C·Δy².
- Returns of a yield series must be **differences in basis points**, not log returns (atlas 15 I10).
- Spread: s = y_10 − y_3m (pp).
- Recession probability: P = Φ(a + b·s) (probit; Estrella & Mishkin's coefficients were not in the excerpt and are not used).

**E. Data:** local ZN, ZT and ZB 1m only from 2026-02-22 (one quarter). No cash-yield series.

**F. Implementation:** atlas 15 I10 (ZN or US10Y reference) and I22 (term spread), display only.

**G. Reliability** [K5-T4, descriptive SHORT family]
- ES vs ZN 1h, 2026-02-22 → 04-15: ρ **+0.50** (n 827). In VIX-HIGH hours +0.58 [0.48, 0.67]; in MID −0.08 [−0.38, 0.22].
- A positive ES-ZN return correlation means stocks and bond prices moved **together** in this quarter. The sign matches the inflation-dominated regime of §2.2, not the "bonds hedge stocks" regime. Calling the quarter "inflation-dominated" is an interpretation [L4]: one quarter of returns cannot identify the driver.
- One quarter, so no stability claim.
- Unconditional TOD [K5-T1]: ZN, ZT and ZB 08:30 J 2.8-3.4, **rank 1**; 10:00 ranks 5-9 (n 38 days).

**H. Failure**
- Recession-horizon signals are useless at DOL horizons.
- The stock-bond sign flips across regimes (B).
- Yield data on TradingView may be delayed or derived (atlas 15 I10, unverified).

**I. Validation:** a stock-bond regime-switch test needs years of 1h yields. **Not tested here** (data).

**J. APEX integration:** Module 14 display. INCLUDE-OPTIONAL (atlas 15 I10/I22). **EXCLUDE** as direction or as a regime switch.

**K. Sources:** Estrella & Mishkin 1996 [WP/ED (opened)]; Lucca & Moench [opened]; AQR / Molenaar [opened].

### 2.5 The dollar and currency strength

**A. Concept**
- The trade-weighted value of the USD.
- The ICE Dollar Index is a fixed geometric basket, 57.6% EUR (atlas 15 I9, from the ICE methodology via study smt_inter; not opened here).

**B. Foundation:** ABDV 2003: US macro surprises cause conditional mean jumps in USD exchange rates within minutes [PR (opened)].

**C. Mechanism**
- Rate differentials and risk appetite move the dollar.
- Dollar-priced commodities and US multinational earnings respond.
- The sign of the gold-dollar and stocks-dollar links is not constant (spec §15).

**D. Mathematics:** log returns of the index or of 6E (a rising 6E is a falling dollar); rolling correlation and Fisher-z intervals (§4.D).

**E. Data:** local 6E and 6J 1m from 2026-03-08 (5 weeks). No DXY.

**F. Implementation:** atlas 15 I9 (DXY or 6E reference; one request).

**G. Reliability**
- [K5-T4, SHORT family, 5 weeks] ES-6E ρ +0.65 (n 607); GC-6E +0.53 (n 306). Over those weeks the euro moved with stocks and with gold. Reading that as "risk-on, dollar-down" is an interpretation [L4], not something five weeks of returns can establish.
- [K5-T1] FX reacts to 08:30 releases: 6J 08:30 J 3.36, rank 1; 6E 2.60, rank 2.
- [K5-T2, S2] CPI VR(5): 6E 3.1, 6J 5.1 (n = 2).

**H. Failure**
- Relationships hard-coded from one period.
- EURUSD vs DXY is nearly self-correlation (atlas 15 I9).
- **Non-US central-bank decisions** (ECB, BoJ, BoE and others) are scheduled events for 6E and 6J that this document does not cover. Spec §15.1 lists "interest-rate decisions" generally. No official schedule or release time was fetched, so they have no class default and no measured window; the user can enter them as `OTHER` [R10 gap note; not tested here].

**I. Validation:** stability of DXY links needs a DXY series. Not tested here.

**J. APEX integration:** INCLUDE-OPTIONAL display (Module 14). EXCLUDE as direction.

**K. Sources:** ABDV 2003 [PR (opened)]; atlas 15 I9.

### 2.6 Commodity supply and demand (oil, metals)

**A. Concept**
- Commodity prices clear physical supply and demand, plus inventories and risk premia.
- For crude, the weekly inventory report is the scheduled information event: the EIA Weekly Petroleum Status Report. "The standard release time … will be at 10:30 a.m. eastern time on Wednesday", with listed holiday exceptions on Thursday at 12:00 p.m. [OD (opened), eia.gov WPSR schedule, saved verbatim].

**B. Foundation**
- Kilian: "Shocks to the real price of oil may reflect oil supply shocks, shocks to the global demand for all industrial commodities, or demand shocks that are specific to the crude oil market. Each shock has different effects … Changes in the composition of shocks help explain why regressions of macroeconomic aggregates on oil prices tend to be unstable" [PR, *AER* 99(3) 2009 (abstract opened)].
- Inventory reports, intraday: "API and EIA shocks affect immediate returns inversely and volatility positively" (highlights, opened by the author; not re-opened by R10). The abstract (opened by R10 on RePEc) says "unexpected inventory changes in both API and EIA reports exert an immediate inverse impact on returns and a positive impact on volatility; but the duration and magnitude of EIA inventory shocks are longer and larger", and that "the return and volatility responses to **cross-commodity** inventory shocks in EIA reports exhibit asymmetry". Their EIA surprise is measured **relative to the API report**, which Pine cannot see [PR, Ye & Karali, *Energy Economics* 59 (2016) 349-364, DOI 10.1016/j.eneco.2016.08.011].
- Xu: EIA announcements at 10:30 ET ("the beginning of the third half-hour interval") "contribute to intraday momentum" [WP, Xu, SSRN 3822093 (abstract opened; re-read by R10)]. The abstract does not say which half-hour return predicts which. "The 10:30-11:00 return predicts the last half-hour" is the usual intraday-momentum reading, not checked in the paper's text [R10].
- Jumps on inventory days are "not systematically associated with surprises" (Bjursell et al. 2015, as summarised in a conference deck [ED (opened), HAL hal-02089758; the primary paper was not opened]).

**C. Mechanism** [L4: Kilian's abstract supports the composition argument; the specific demand/supply sign mapping below is the standard reading, not tested here]
- **Demand-driven** oil moves co-move positively with equities: global growth lifts both.
- **Supply-driven** oil moves co-move negatively: an oil-price rise taxes growth.
- The ES-CL correlation therefore has **no fixed sign** (Kilian's composition argument).
- Gold responds to real rates, the dollar and risk demand. Silver and copper add industrial demand.

**D. Mathematics:** the same unsigned event ratios (§3.D). For the sign problem, a regime-conditional correlation ρ(regime) with FR adjustment (§4.D).

**E. Data:** CL, HO, RB, GC, SI and HG 1m for one quarter (S2); CL 1h from 2025-06; SI 1h from 2025-03.

**F. Implementation:** the `EIA` class in the event list; a reference symbol per atlas 15 I11/I12.

**G. Reliability**
- **EIA** [K5-T2]:
  - CL release-bar range R0 ×1.75 [1.46, 2.04] as run (n 13; **H2-EIA FAIL**);
  - HO ×1.78 [1.45, 2.10]; RB ×2.70 [1.76, 4.21];
  - CL VR(5) ×1.26 [0.61, 2.08].
  - **Corrected CIs [R10, r10_checks2 §1].** t2 builds the control vector by repeating all control days once per event (13 × 48 = 624 values for CL) and then resamples it as if the copies were independent. That understates the control-side noise. Resampling control days gives:
    - CL R0 [1.34, 2.24], one-sided p(R0 ≤ 1.5) 0.12, VR(5) [0.60, 2.42];
    - HO R0 [1.36, 2.31], VR(5) [1.32, 2.93];
    - RB R0 [1.65, 4.43], VR(5) [0.83, 11.59].
    - The point estimates are unchanged and the verdict stays FAIL. It is no longer a narrow miss. RB is the only energy root whose R0 lower bound is clearly above 1.5 (n 10).
  - The EIA dates are generated from the schedule rule (Wednesday 10:30) plus the six 2026 exceptions on the fetched page, not from a log of actual releases. An unlisted shift would put a release on a "control" day.
  - In this quarter the inventory report was a **much smaller** volatility event for CL than macro releases are for equity indices.
- **CL shows no detectable reaction to 08:30 macro releases** in this one quarter [K5-T1, 61 days; T2 S2 n = 2-3]: J 1.14, rank 122; HO 1.00; RB 0.97. A small reaction, or one in another regime, is not excluded.
  - CL's own top minutes are 09:00 (J 2.1), 00:30, 03:00 and 14:28 (J 1.7). 14:28 is plausibly the settlement window; that timing was not verified here.
- **Metals react to 08:30:** GC J 2.16, rank 1; SI 1.90, rank 9. NFP VR(5) GC 27.0, SI 29.9 (n = 2).
- **Oil-equity sign** [K5-T4, P5]:
  - ES-CL ρ by VIX regime: +0.08 [−0.08, 0.22] / −0.01 [−0.10, 0.09] / **−0.50 [−0.62, −0.36]**.
  - By month, ES-CL ranged from −0.29 to +0.32 in June 2025-February 2026, then fell to **−0.64 in March and April 2026**.
  - The negative "high-VIX" value is **one episode**, not a stable regime law. The price data cannot say whether it was supply-driven; asserting a cause would be L5.

**H. Failure**
- A fixed ES-CL sign.
- EIA holiday shifts (12:00 Thursday).
- Large unscheduled supply news, which has no calendar.

**I. Validation**
- T2-EIA done (fail). A longer EIA sample (≥ 1 year of CL 1m) is needed. **Open.**
- Kilian-type decomposition: not tested here (needs global activity and production data).

**J. APEX integration**
- EIA class: INCLUDE-OPTIONAL for energy charts, with default window pre 5 / post 15 minutes labelled "default, not measured" (the K5 estimate was not significant).
- Commodity references: atlas 15 I11/I12 decisions stand: display only.

**K. Sources:** EIA [OD (opened)]; Kilian 2009 [PR (opened)]; Ye & Karali 2016 [PR (highlights opened by the author; abstract opened by R10)]; Xu [WP (opened)]; Bjursell et al. via HAL deck [ED (opened), secondary].

### 2.7 Equity breadth and risk-on / risk-off

**A. Concept**
- Breadth: advancers vs decliners, NYSE TICK, up/down volume.
- Risk-on/off: a composite of moves across risk assets (equities, high beta, crypto) vs havens (Treasuries, gold, yen, the dollar).

**B. Foundation**
- Atlas 15 I14/I17 covers definitions and TradingView feeds (study-verified there).
- Forbes & Rigobon: cross-market correlations "are conditional on market volatility"; adjusted for this, "there was virtually no increase in unconditional correlation coefficients" in the 1987, 1994 and 1997 crises [PR, *J. Finance* 57(5) 2002 (abstract and working paper opened)].

**C. Mechanism**
- In stress, a common risk factor dominates.
- Measured correlations rise. Much of that rise is the **arithmetic of higher volatility** in the common factor (FR), not a change in the linkage.

**D. Mathematics:** a composite = sign-weighted average of z-scored returns. **[L4]**, a model interpretation: it inherits every weight choice.

**E. Data:** no breadth data locally. BTC and equity indices are available.

**F. Implementation:** atlas 15 I14/I17.

**G. Reliability**
- [K5-T4] ES-BTC is the only cross-asset pair with a stable sign across VIX regimes (+0.37 / +0.46 / +0.60; Holm p 2×10⁻⁵).
- Its FR-adjusted HIGH-LOW difference is **−0.18 [−0.29, −0.04]**: the high-VIX rise in ES-BTC correlation is volatility arithmetic.
- Monthly ES-BTC ρ ranged 0.30-0.68 [K5-P5].

**H. Failure:**
- A composite treated as a direction vote.
- Breadth on index **futures** charts has no clean feed (atlas 15 I14).

**I. Validation:** breadth: **not tested here** (no data).

**J. APEX integration:** Module 16 may display a risk-on/off reading. **Zero weight** in direction (E11 C3/C4; T4). INCLUDE-OPTIONAL (display), off by default.

**K. Sources:** Forbes & Rigobon 2002 [PR (opened)]; atlas 15 I14/I17.

### 2.8 Futures basis

**A. Concept:** basis = F − S, the futures price minus the spot or cash index.

**B. Foundation:** cost-of-carry no-arbitrage [ED, standard derivatives texts; not opened here]. Atlas 15 I23 and K4 FUTURES.md cover roll and adjustment.

**C. Mechanism**
- For an equity index: F = S·e^{(r−q)T}, with r the financing rate, q the dividend yield and T the time to expiry.
- The basis carries interest-rate information, so it shrinks as rates fall. It converges to zero at expiry.

**D. Mathematics, numeric check** [t8_math_checks]
- S = 6000, r = 4.3%, q = 1.3%, T = 0.25 gives F = 6045.17, a basis of 45.17 points.
- The linear approximation S(r−q)T gives 45.00.
- Units: index points. Edge cases: T → 0 gives a basis → 0; q > r gives backwardation.

**E. Data:** we have no spot index aligned with CME 1m at minute resolution (SPX is daily).

**F. Implementation:** atlas 15 I23 (two requests: futures and cash).

**G. Reliability:** a basis deviation from carry is an arbitrage quantity: tiny and fast. Not a directional signal at DOL horizons [L2; not tested here].

**H. Failure:** around rolls; dividend uncertainty; cash-index staleness outside cash hours.

**I. Validation:** not tested here (no aligned cash data).

**J. APEX integration:** Module 02 (instrument normalisation: roll and back-adjustment awareness); **RESEARCH-ONLY** as context; EXCLUDE as a signal.

**K. Sources:** atlas 15 I23; K4 FUTURES.md; cost of carry [ED, unverified here].

### 2.9 Volatility indices

**A. Concept**
- VIX: 30-day implied volatility of the S&P 500 from index options (Cboe methodology; the white paper was not opened here).
- VIX1D (1-day), VIX9D and VIX3M give a term structure.

**B. Foundation**
- Implied volatility is a strong volatility forecast, and the 1-day index is event-aware [study-verified: x1_implied_vol §2.1 table].
- VIX1D/VIX predicts FOMC/CPI/NFP eves with AUC 0.87 (2022-25), but its recall fell to 0.45 in 2025-26 [study-verified: x1_implied_vol §0.7, §2.7].

**C. Mechanism:** option prices embed expected event variance before the event, which "crushes" after it.

**D. Mathematics**
- Regime terciles computed here from VIX closes 1990-01-02 → 2025-03-20: **15.06 and 20.87** [K5-T4].
- The regime is assigned from the **prior** day's close, so it is causal.

**E. Data:** Cboe VIX daily 1990-2026 (local); VIX1D from 2022-05 (local `VOL_INDICES`).

**F. Implementation:** atlas 15 I15/I20; x1 proposals X1-1/X1-4.

**G. Reliability**
- In the 2025-03 → 2026-04 sample, only 596 of 5,989 ES hours (10%) were in the long-run LOW tercile and 1,549 (26%) in HIGH.
- HIGH hours are concentrated in April 2025 (462 hours, ES 1h σ 58.9 bp) and March 2026 (462 hours) [K5-P5].
- A "regime" sample is therefore a few **episodes**.

**H. Failure**
- Index charts only.
- Delayed feeds.
- The detector's recall dropped out of sample (x1).

**I. Validation:** x1 has the event tests. T4 uses VIX for regimes.

**J. APEX integration:** Module 16 (context) and Module 20 (variance level, x1 X1-1). Event cross-check INCLUDE-OPTIONAL (atlas 15 I20). Never a direction.

**K. Sources:** x1_implied_vol [study-verified]; local Cboe data; Cboe methodology (unverified here).

---

## 3. Scheduled releases and intraday futures volatility (the core event-risk topic)

### 3.A Concept

- A **scheduled release** is public information published at a known instant t0 [L1].
- Price discovery compresses into the minutes after t0. Variance is highly concentrated, and its **sign is unknown in advance** without a consensus forecast.
- The objectively defined event is the window [t0 − pre, t0 + post) [L3].
- The variance multiplier inside it is a derived measurement [L2].
- "The market will move up after CPI" would be L5. The data give it no support (T5b found no directional regularity; T5 is underpowered, so "no support" is not "disproved").

### 3.B Foundation: literature effect sizes

| Study | Market / data | Finding (as stated in the opened source) | Source type |
|---|---|---|---|
| Ederington & Lee 1993, *J. Finance* 48(4):1161-91 | Interest-rate and FX futures | Announcements cause "most of the observed time-of-day and day-of-the-week volatility patterns". The "bulk of the price adjustment … within the first minute". Volatility "substantially higher than normal for roughly fifteen minutes and slightly elevated for several hours". Later adjustments "basically independent of the first minute's return" | [PR] (abstract opened) |
| Andersen & Bollerslev 1998, *J. Finance* 53(1):219-265 | DM/$ 5-minute returns, Oct 1992-Sep 1993 | "Strong but short-lived announcement effects are prevalent at the highest frequencies" (wording of the NBER WP 5783 abstract as the author recorded it. R10 could not re-open the NBER page, which was down. The JF text R10 read says the announcement effects "appear short-lived"). In their Table V (values re-checked by R10 in the JF PDF), announcement dummies alone explain R² 0.049 of 5-minute absolute returns and 0.114 of daily cumulative absolute returns | [PR] (PDF excerpt and NBER abstract opened) |
| Andersen, Bollerslev, Diebold & Vega 2003, *AER* 93(1):38-62 | 5-minute FX, 1992-1998 | "Announcement surprises produce conditional mean jumps". "Bad news has greater impact than good news" | [PR] (abstract opened) |
| Lucca & Moench 2015, *J. Finance* | S&P 500 1994-2011 | +49 bp in the 24 h before FOMC (pre-FOMC mean 0.488%, sd 1.215, n 131). Realised volatility and volume lower before the announcement. About zero from just before the announcement to the close | [PR] (NY Fed SR 512 opened) |
| Kurov, Wolfe & Gilbert 2021, *Finance Research Letters* (DOI 10.1016/j.frl.2020.101781) | S&P 500 to Dec 2019 | The pre-FOMC drift "essentially disappeared after 2015" | [PR] (abstract opened; re-verified by R10) |
| Bernanke & Kuttner (NY Fed SR 174) | Equities 1989-2002 | About +1% per −25 bp policy surprise | [WP] (opened) |
| Fleming & Remolona 1999; Lee 2012 (*RFS* 25(2)); Scholtus et al. 2014 (*JBF* 38) | Treasuries; jumps; depth | Release-minute adjustment; jumps after FOMC/NFP/claims; total depth falls in the release minute | [PR] (study-verified: asset_specific E5) |
| Ye & Karali 2016, *Energy Economics* 59:349-364; Xu (SSRN 3822093) | Crude futures, EIA/API | Inventory surprises raise volatility; EIA shocks last longer and are larger than API shocks (EIA surprise measured against the API report). EIA announcements "contribute to intraday momentum" (abstract; which half-hours, not checked) | [PR] (highlights opened; abstract opened by R10); [WP] (opened) |
| Study x1_implied_vol | ES 1h 2025-03 → 2026-04 (dates typed) | 08:30 CPI/NFP hour ×3.87 (median ×6.7, n 12). FOMC 14:00 hour ×4.75 (median ×8.0, n 8) | project study (study-verified) |

### 3.C Mechanism

1. **Before the release**, liquidity providers withdraw: depth falls in the release minute (Scholtus et al., study-verified). Informed positioning is presumably limited by embargo and blackout rules [L4, unverified: no source on pre-release informed trading was opened].
2. **At t0** the surprise component is priced in a jump: ABDV conditional mean jumps; Ederington & Lee's "first minute".
3. **Afterwards**, heterogeneous interpretation and repositioning keep volatility elevated. FOMC adds a scheduled second burst (the press conference).
4. **Before FOMC**, markets go quiet (Lucca & Moench). Our NQ data show this too: pre-30-minute variance ×0.62 [0.42, 0.89].

### 3.D Mathematics

**Notation (all log units, dimensionless)**
- 1-minute range g = ln(H/L).
- Return r_t = ln(C_t / C_{t−1}), only when the previous bar opened exactly 60 s earlier.
- Clock minute m (New York, DST-aware through the IANA zone).
- Release minute t0.
- E = event days, C = control days.

| Quantity | Definition | Reads as |
|---|---|---|
| Unconditional bump J(m) | A(m) / mean(A(m−10…m−1)), with A(m) = mean over weekdays of g at minute m. J_med uses medians | How much minute m stands out from the 10 minutes before it, with no calendar |
| Release-bar range ratio R0 | mean_E g(t0) / mean_C g(t0) (also median/median) | The event-day range at t0 vs the same minute on ordinary days |
| Window variance ratio VR(k) | mean_E Σ_{j<k} r²_{t0+j} / mean_C Σ_{j<k} r²_{t0+j}. A day needs ≥ 90% of the k returns | The variance multiplier for a k-minute window starting at t0 |
| Excess decay C(k) | e(j) = mean_E r²_{t0+j} − mean_C r²_{t0+j}; C(k) = Σ_{j<k} e(j) / Σ_{j<180} e(j); k_x = min{k : C(k) ≥ x} | How fast the event's extra variance is used up |
| Parkinson variance | σ²_P = g²/(4 ln 2) | Unbiased for continuous driftless Brownian motion. **Discrete monitoring biases it low**: 0.83 / 0.95 / 0.99 of σ² with 60 / 600 / 6,000 steps per bar [t8_math_checks]. In ratios over the same bar size the bias largely cancels |

**Variance model and why a ratio is not just a busy day**
- Multiplicative model: σ²(d, t) = σ²_d · s²(t) · m(t − t0), with day level σ²_d, clock shape s²(t) and event multiplier m(·).
- Then VR(k) = (E[σ²_d | E] / E[σ²_d | C]) · Σ_{j<k} s²(t0+j)·m(j) / Σ_{j<k} s²(t0+j).
- The first factor is approximately the whole-day ratio, which T2 measured at 1.34-1.89. It is only an approximate bound [R10]: the whole-day ratio also contains the event's own excess, so it bounds the day factor from above only if m ≥ 1 across the day. For FOMC the pre-release multiplier is 0.62, so the day factor could be slightly larger than 1.34.
- The release-minute ratios are 18-40, an order of magnitude above any plausible day factor, so **the bump cannot be a day-level artefact**. The crude day-netted bump is about ×10-30 [t8].

**Touch probability with an event in the horizon** (driftless reflection principle):
- P(touch within H) = 2Φ(−d/σ_H), with σ²_H = Σ_{t in H} σ²(t).
- Monte Carlo confirms the formula: 0.132 vs 0.134 at d = 1.5σ [t8].
- An event multiplies part of σ²_H. A target at 1.5σ_H(no event) has P = 0.134. With the 1-hour CPI/NFP multiplier ×3.6 on the whole horizon, P = 0.43; with ×7.3 (the S1 pooled CPI+NFP VR(60), 7.29), P = 0.58 [t8; both recomputed by R10: 2Φ(−1.5/√3.6) = 0.429, 2Φ(−1.5/√7.3) = 0.579].
- The reflection formula assumes a continuous path, while the release minute is closer to a jump. R10 simulated the P4 CPI+NFP profile over one hour (total multiplier 4.58): formula 0.483, continuous Monte Carlo 0.475, release minute as a single jump 0.474 [r10_checks §3C]. The formula is robust to the jump at this horizon.
- **This is why APEX must know about event windows even though they carry no direction.** An event-blind Draw Score is badly miscalibrated for distant targets on event days.

**Edge cases**
- Missing minutes: the 90% rule.
- Flat minutes with g = 0: median ratios are reported too.
- Holidays: no event bar exists. The 2026-04-03 NFP fell on Good Friday. The ES/NQ data stop after the 09:10 ET bar that day; the 08:30 bar exists.
- DST: all clock work is in America/New_York.
- Partial days: the NQ file ends 2025-12-11 20:52 ET.

### 3.E Data and calendar provenance

| Class | t0 (ET) | Source (fetched; verbatim copy in `events/`) | Verification | Events: S1 NQ / S2 2026 |
|---|---|---|---|---|
| CPI | 08:30 | BLS "Consumer Price Index Archived News Releases"; date = archive file name | Embargo line read on cpi_10242025 (2026-12-01) and cpi_02132026 (2026-12-03) [OD] | 34 / 3 |
| NFP | 08:30 | BLS Employment Situation archive | empsit_11202025 (2026-12-01) and empsit_02112026 (2026-12-03) [OD] | 34 / 3 |
| FOMC statement | 14:00 | federalreserve.gov FOMC calendar, **saved verbatim 2026-12-03** (footer "Last Update: November 18, 2026") | A programmatic parse gives 48/48 decision dates 2021-2026 and 24/24 SEP flags equal to `k5_events.py`. 2:00 p.m. read on monetary20240918a [OD] | 24 / 2 |
| FOMC minutes | 14:00 | same page ("Released …" dates) | 40/40 dates equal. 2:00 p.m. read on one minutes release (monetary20241009a); assumed for the rest | 24 (23 with full windows) / — |
| EIA WPSR | Wed 10:30; listed holiday weeks Thu 12:00 | eia.gov WPSR schedule, saved verbatim 2026-12-03 | The six 2026 exceptions equal the code. The page lists no 2025 exceptions, so EIA uses 2026 only | — / 13 (CL) |

- `events/events.csv` (280 rows) was rebuilt from `k5_events.py` in a scratch copy on 2026-12-03. It is byte-identical: SHA-256 `4337678b…1f9f`, the hash stored before any outcome.
- **No date was typed from memory.** Log: `events/VERIFICATION_2026-12-03.txt`.

**Datasets** (loader `apex/validation/python/apexdata.py`, `clean=True`; provenance in `apex/research/DATA_CATALOG.md`)
- **S1:** NQL (NQ continuous, back-adjusted, 1m), 2022-12-27 → 2025-12-11: 771 weekdays. Vendor undocumented; research use.
  - The back-adjustment method is undocumented (DATA_CATALOG). If it is additive, old price levels are shifted, so percentage moves on old segments are scaled by a small factor (DATA_CATALOG: "about 1% per quarter of carry for the index roots", cumulative going back). Within-day ratios (J, R0, VR, C) compare minutes of nearby days and are essentially unaffected. T5a's basis-point levels may be slightly distorted; not quantified [R10].
- **S2:** CME 1m 2026-01-20 → 2026-04-15 (ES, NQ, YM, RTY, CL, GC to 03-26, SI, HG, ZN, ZT, ZB, 6E, 6J, HO, RB).
  - TopstepX-derived, research use only.
  - GC 1h vendor file excluded by the data lab; GC 1m is cleaned and cut at 2026-03-26.
- **S3:** Bitstamp BTC/USD 1m, 2023-2025.
- **S4:** 1h 2025-03-21 → 2026-04-15 (ES, NQ, MYM, M2K, SI, CL from 06-01, BTC; GC/ZN/6E short) and Cboe VIX daily.

### 3.F Implementation

- **Offline research form:** the folder `apex/validation/python/kb/K5_macro_news/` (§8). Calendar → day sets → minute matrices (day × minute) → ratios with day-level bootstrap (event and control days resampled independently).
- **Pine form:** §5. A user-entered list, window state, a multiplier table and the event-risk label.

### 3.G Reliability: results

#### 3.G.1 T1 unconditional time-of-day signature (no calendar used)

| Series | 08:30 J [95% CI] (J_med, rank/1020) | 10:00 J (rank) | 14:00 J (rank) | 09:30 J (rank) |
|---|---|---|---|---|
| NQ S1 2023-25 (771 d) | **4.44 [4.04, 4.84]** (2.24, 1) | 1.61 [1.54, 1.68] (12) | 1.56 [1.46, 1.70] (15) | 3.55 (2) |
| NQ 2023 / 2024 / 2025 | 4.73 / 5.25 / 3.57 (ranks 1 / 1 / 2) | 1.60 / 1.61 / 1.62 | 1.64 / 1.64 / 1.44 | 3.66 / 3.39 / 3.57 |
| ES 2026 (62 d) | 2.77 [2.08, 3.56] (2.15, 2) | 1.47 (17) | 1.24 (41) | 3.65 (1) |
| NQ 2026 | 2.79 [2.12, 3.52] (2) | 1.43 (20) | 1.22 (51) | 4.60 (1) |
| YM / RTY 2026 | 2.81 (3) / 3.15 (2) | 1.48 / 1.43 | 1.27 / 1.21 | 5.29 / 4.66 (1) |
| ZN / ZT / ZB 2026 (38 d) | 2.76 / 3.39 / 2.99 (all rank 1) | 1.80 (5) / 1.97 (8) / 1.85 (9) | 1.39 / 1.41 / 1.21 | 1.46-1.70 |
| 6E / 6J 2026 (28 d) | 2.60 (2) / 3.36 (1) | 1.43 / 2.33 (6) | 1.60 / 1.78 ("event-driven") | 1.42 / 1.78 |
| GC / SI / HG 2026 | 2.16 (1) / 1.90 (9) / 1.72 (19) | 1.63 (11) / 1.38 / 1.52 | 1.36 / 1.32 / 1.28 | 2.09 / 2.08 / 1.86 |
| CL / HO / RB 2026 | **1.14 (122) / 1.00 (426) / 0.97 (495)** | 1.46 / 1.50 / 1.53 | 1.38 / 1.32 / 1.40 | 1.78 / 1.68 / 1.67 |
| BTC weekdays 2023-25 | 3.27 [2.94, 3.63] (1.78, 1) | 1.38 (10) | 1.43 (8) | 1.87 (3) |
| **BTC weekends (placebo)** | **1.09 [0.99, 1.21] (rank 227)** | 1.17 | 1.23 | 1.35 |

**Reading**
- 08:30 ET is the minute that stands out most from the minutes before it (J rank 1). J is a **relative** jump, not absolute volatility. In absolute terms (S1 NQ, R10 check §1):
  - mean 1m range: 08:30 14.07 bp (rank 1) vs 09:30 14.03 bp (rank 2), a tie;
  - median 1m range: 08:30 5.68 bp (rank 95) vs 09:30 12.82 bp (rank 1).
  - So on a typical day the cash open is far more volatile than 08:30. 08:30's high mean comes from release days.
- It bumps even on ordinary days (J_med 2.24). One explanation is that many smaller releases share 08:30 (claims, PPI, retail sales and others; see §3.H item 2). The individual release times were not verified here, so that explanation is L4.
- Rates, FX, metals and BTC share the bump. **Energy does not**, in this quarter.
- BTC, which trades 24/7, shows the bump on weekdays only (weekend J 1.09 [0.99, 1.21]). That is **consistent with** a release-driven bump rather than a clock artefact. It is not direct proof: weekdays also differ from weekends in desk activity and in US-hours participation.
- 10:00 and 14:00 are only mid-sized unconditional bumps (rank 12 and 15 on NQ).

**Other top minutes (not pre-registered targets):** 03:00 and 02:00 (European opens), 15:50 (pre-close), 07:00. Many S2 series show a **07:05** spike with J_med ≈ 1.0, i.e. driven by a few days; its cause is unknown.

#### 3.G.2 T2 event study, NQ 2023-2025 (S1)

| Class (n) | R0 mean (median) | VR(1) | VR(5) | VR(15) | VR(30) | VR(60) | VR(120) | C(1) | k50 / k80 / k90 (min) | Pre [t0−30, t0) | Pre [t0−5, t0) | Day 07-16 ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CPI (34) | 7.21 [6.13, 8.45] (13.5) | **35.0** [19.8, 58.8] | 24.8 | 16.6 | 12.7 | 8.5 | 2.5 | **0.56** | 1 / 21 / 63 | 2.62 [0.63, 6.64] | 11.1 [0.89, 40.9] | 1.77 [1.05, 2.86] |
| NFP (34) | 6.16 [5.10, 7.41] (9.3) | **18.5** [10.1, 31.4] | 13.6 | 9.8 | 8.3 | 6.1 | 2.3 | 0.26 | 49 / 141 / 156 | 1.50 [0.72, 2.93] | 2.41 [1.07, 4.93] | 1.89 [1.24, 2.85] |
| FOMC (24) | 6.08 [4.95, 7.58] (6.7) | **39.8** [19.6, 73.0] | 16.0 | 9.3 | 6.1 | 7.0 | 5.4 | 0.09 | 54 / 102 / 120 | **0.62 [0.42, 0.89]** | 0.63 [0.41, 0.92] | 1.34 [1.04, 1.67] |
| FOMC minutes (24) | 2.72 [1.86, 3.74] | 4.8 [1.5, 9.3] | 5.1 | 4.5 | 4.4 | 3.6 | 2.5 | 0.02 | 46 / 141 / 142 | 5.9 [0.5, 18.6] | 4.4 [0.5, 12.1] | 2.40 [0.68, 5.72] |
| FOMC with SEP (12) / without (12) | 7.22 / 4.95 | 65.9 / 13.7 | 23.2 / 8.9 | | | | | | | | | |

- The share of 07:00-16:00 variance in the first post-release hour is CPI 0.34, NFP 0.23 and FOMC 0.40, against 0.07-0.08 on control days.
- **By year** (R0 / VR(1)):
  - CPI 7.2/33.5, 6.4/25.9, 8.2/52.8;
  - NFP 6.4/29.1, 6.0/12.8, 6.0/15.7;
  - FOMC 6.7/47.3, 7.3/64.1, **4.6/17.5 (2025)**.
- Every year's R0 CI excludes 1.
- The k80 values have wide day-bootstrap CIs, which the author's t2 output reports [K5-T2, reproduced by R10]: CPI 21 [1, 82], NFP 141 [18, 152], FOMC 102 [81, 116] minutes. The decay profile is well determined only for FOMC.

#### 3.G.3 Window multipliers for the variance model [K5-P4, post hoc on S1]

| Window | CPI+NFP pooled (68), 08:30 = t0 | FOMC (24), 14:00 = t0 |
|---|---|---|
| [t0, t0+1m) | ×26.7 [16.5, 42.2] | ×39.8 [19.7, 75.0] |
| [t0, t0+5m) | ×19.2 [13.2, 26.8] | ×16.0 [9.6, 24.7] |
| [t0+5, t0+15) | ×5.1 [3.2, 7.7] | n/a |
| [t0+15, t0+30) | ×4.1 [2.9, 5.9] | n/a |
| [t0, t0+30) | ×10.5 [7.7, 14.2] | ×6.1 [4.1, 8.4] |
| [t0+30, t0+60) | ×2.2 [1.6, 2.9] | ×8.0 [6.0, 10.4] (press conference) |
| [t0+60, t0+120) | ×1.3 [0.9, 1.8] | ×4.1 [2.9, 5.5] |
| [t0+120, t0+180) | n/a | ×2.7 [1.4, 4.5] |
| The 1-hour bar containing t0 (ES / NQ 1h, S4) [K5-T2 M6] | ES ×3.63 [2.33, 5.58] (median ×6.8); NQ ×3.38 | ES ×3.97 [2.40, 6.17] (median ×10.4); NQ ×3.50 |

- The S4 1h figures replicate x1_implied_vol (×3.87 and ×4.75) with **fetched** dates and twice the CPI/NFP sample (24 vs 12).
- Every CI overlaps x1's point estimates.
- x1_implied_vol §2.7 also fitted the multiplier by touch log-loss and found m = 7 best in its grid (log-loss 0.6009 vs 0.6138 at m = 4 and 0.6504 with no event term) [study-verified]. That is above the mean ratios here and closer to the median ratios (×6.8 and ×10.4).

**Out-of-sample check, 2026 quarter (S2) [R10, r10_checks §3A; n = 6 CPI+NFP, n = 2 FOMC]**

| Window | S1 (table above) | ES 2026 | NQ 2026 |
|---|---|---|---|
| CPI+NFP [t0, t0+1m) | ×26.7 | ×24.3 [4.2, 57.0] | ×17.1 [3.6, 40.3] |
| CPI+NFP [t0, t0+5m) | ×19.2 | ×13.1 [3.8, 27.3] | ×10.2 [3.3, 20.5] |
| CPI+NFP [t0+5, t0+15) | ×5.1 | ×1.4 [0.7, 2.7] | ×1.4 [0.7, 2.8] |
| CPI+NFP [t0+15, t0+30) | ×4.1 | ×1.7 [0.5, 3.9] | ×1.5 [0.5, 3.2] |
| CPI+NFP [t0, t0+30) | ×10.5 | ×4.0 [1.4, 8.2] | ×3.4 [1.3, 6.8] |
| CPI+NFP [t0+30, t0+60) | ×2.2 | ×1.0 [0.5, 1.6] | ×1.0 [0.6, 1.6] |
| FOMC [t0, t0+1m) | ×39.8 | ×5.1 [2.3, 9.5] | ×4.5 [1.1, 9.8] |
| FOMC [t0+60, t0+120) | ×4.1 | ×0.6 [0.5, 0.9] | ×0.6 [0.5, 0.8] |

- The release-minute multiplier replicated for CPI+NFP. The **post-release** multipliers did not: in 2026 they were 2-3 times smaller, and the [t0, t0+30) CIs exclude the S1 value of 10.5.
- The two 2026 FOMC meetings were much quieter than S1's average, continuing the 2025 decline (§3.H item 4).
- With n = 6 and n = 2 this is weak evidence, but it points the same way as §3.H item 4: **treat the post-release multipliers as provisional upper-side estimates**, not constants.

#### 3.G.4 Cross-asset reaction, 2026 quarter [K5-T2 S2, descriptive: n = 2-3 per class]

| Root | CPI VR(5) | NFP VR(5) | FOMC VR(5) |
|---|---|---|---|
| ES / NQ / YM / RTY | 8.9 / 8.1 / 7.4 / 10.5 | 17.3 / 12.4 / 19.1 / 21.5 | 4.0 / 3.8 / 2.5 / 2.8 |
| ZN / ZT / ZB | 3.2 / 1.4 / 4.2 | **47.7 / 37.2 / 33.8** | n = 1 |
| GC / SI / HG | 5.1 / 8.6 / 1.9 | 27.0 / 29.9 / n=1 | 4.5 / 3.5 / n=1 |
| 6E / 6J | 3.1 / 5.1 | n = 1 | n = 1 |
| CL / HO / RB | **0.8 / 1.2 / 1.0** | 1.5 / n=1 / 0.7 | 2.7 / n=1 / n=1 |
| BTC 2023-25 (S3; 34 / 34 / 24 events) | VR(1) 21.0, VR(5) 13.8 | VR(1) 11.4, VR(5) 7.7 | VR(1) 25.7, VR(5) 11.9 |

- **Energy is not a US-macro-release instrument.** Its scheduled event is the EIA report (§2.6).
- BTC reacts clearly to US releases. Its release-bar range ratio is close to NQ's (R0 CPI / NFP / FOMC 6.97 / 5.87 / 7.18 vs NQ 7.21 / 6.16 / 6.08), but its release-minute variance ratio is about 0.6 of NQ's (VR(1) 21.0 / 11.4 / 25.7 vs 35.0 / 18.5 / 39.8) [R10 wording fix; numbers from out/t2_events.txt].
- BTC's last-5-minute pre-release ratio is above 1 for CPI, ×2.36 [1.39, 3.72], and for FOMC, ×1.63 [1.05, 2.40]. NQ's is not significant for CPI and is *below* 1 for FOMC (×0.63). Descriptive, not tested for a difference.

#### 3.G.5 Default window widths (pre-registered design rule)

**The rule (fixed in PREREG):**
- post window = the smallest k ∈ {5, 15, 30, 60, 90, 120} with C(k) ≥ 0.8 on S1;
- pre window = 5 minutes, unless the [t0−5, t0) VR CI lower bound exceeds 1.5 (then 15).

| Class | C(5) / C(15) / C(30) / C(60) / C(90) / C(120) | Post window | Pre window |
|---|---|---|---|
| CPI | 0.68 / 0.78 / **0.83** / 0.88 / 0.99 / 0.97 | **30 min** | 5 min |
| NFP | 0.32 / 0.39 / 0.46 / 0.52 / 0.67 / 0.74 | **> 120: capped at 120 (author's choice; the rule defines no answer when no grid value qualifies, see §7)** | 5 min |
| FOMC | 0.13 / 0.20 / 0.24 / 0.55 / 0.75 / **0.90** | **120 min** | 5 min |

No class met the 15-minute pre-window condition:
- CPI's pre-5 CI is [0.89, 40.9], too wide;
- NFP's [1.07, 4.93] is significant but its lower bound is below 1.5;
- FOMC's is below 1: [0.41, 0.92].

**Stability of the rule's answer [R10, r10_checks §3B, 500 day-bootstrap resamples and leave-one-out]**

| Class | Full sample | Leave-one-out | Bootstrap answers (of 500) |
|---|---|---|---|
| CPI | 30 | 30 on 29 of 34; 15 on 4; 5 on 1 | 5: 143; 90: 139; 15: 90; **30: 76**; 60: 49; 120: 3 |
| NFP | > 120 | > 120 on 33 of 34; 120 on 1 | **> 120: 335**; 120: 95; 90: 44; others 26 |
| FOMC | 120 | 120 on 24 of 24 | **120: 403**; 90: 97 |

- The FOMC answer is stable; NFP's "longer than two hours" is stable; **CPI's 30 minutes is not**. Under resampling, the CPI answer is spread from 5 to 90 minutes, because C(k) climbs slowly past the 0.8 threshold (0.68 at k = 5, 0.78 at 15, 0.83 at 30, 0.88 at 60).
- The widths are reasonable defaults, not measured constants. The user must be able to change them (§5.1).

### 3.H Failure modes

1. **Calendar errors.**
   - Shutdown-shifted releases (2025: NFP on Thu 2025-11-20; 2026: NFP on Wed 2026-02-11).
   - Cancelled releases: the CPI archive has no release between 2025-10-24 and 2025-12-18.
   - FOMC calendar revisions.
   - A fixed weekday rule would have mislabelled several 2025-26 releases. **Only an explicit dated list is safe.**
2. **Unlisted releases.** Control days still contain claims, PPI, retail sales, ISM and others. Every ratio here is therefore **conservative** (biased toward 1), and the unconditional 08:30 bump is an "everyday" bump.
3. **Instrument mismatch.** Energy showed no detectable reaction to 08:30 macro in the one quarter available; equity multipliers must not be applied to CL charts.
4. **Regime drift.** FOMC 2025 reacted about half as strongly as 2023-24 (VR(1) 17.5 vs 47-64). Multipliers are estimates with wide CIs, not constants.
5. **The release bar happens before any bar-close rule can act** (C(1) = 0.56 for CPI). Only a **pre-entered** window can protect a signal. A detector cannot (T3).
6. **Direction.**
   - No continuation or reversal regularity after the first 5 minutes was found (T5b; underpowered for small effects).
   - That agrees with Ederington & Lee's "basically independent of the first minute's return".
   - It also qualifies study asset_specific's "overreaction is corrected within minutes 2-3", which **was not tested here** at that resolution.

### 3.I Validation: the detector and the drift tests

#### T3 Abnormal-move detector vs the verified calendar (the first validation of atlas 15 I19) [S1 NQ 1m]

The statistic is z = g / median(g at the same NY minute over the previous 20 weekdays), strictly causal.

| k | Recall, release bar CPI/NFP (66) | Recall, FOMC (24) | Pooled | False flags per control day, 09:30-16:00 (mean / median / p90) | Control-day flag rate at 08:30 | Share of all flags inside [t0, t0+5) of a listed event | Usability rule |
|---|---|---|---|---|---|---|---|
| 3 | 1.00 | 0.96 | 0.99 | 7.74 / 1 / 22 | 0.175 | 0.008 | not met |
| **4 (primary)** | 0.97 | 0.83 | 0.93 | **2.41** / 0 / 4 | 0.114 | 0.013 | **not met** |
| 6 | 0.82 | 0.67 | 0.78 | 0.40 / 0 / 0 | 0.044 | 0.020 | met |

- Post hoc [K5-P3], k = 6 by year: recall 0.73 / 0.84 / 0.75; false flags 0.12 / 0.15 / 0.95 per day. 2025 has one day with 71 flags (the April 2025 shock).
- **Conclusions**
  - The detector reliably fires on big releases, but **98-99% of its flags are elsewhere**: the post-16:00 thin minutes, the 08:30 minute on unlisted-release days, shock days.
  - It fires at the **close** of the release bar, after 56% (CPI) of the 3-hour excess variance has already happened.
  - It is a valid "abnormal move" flag at k = 6. That value was chosen after seeing results, so it needs confirmation on new data.
  - It is **never** a news detector [L3 as a flag; any "news" reading is L5].
  - Pine feasibility is limited by history: on 1m CME charts the first flag needs 15 sessions (20,700 bars) and the full 20-weekday baseline 27,600 bars. Only the 25,000- and 40,000-bar plans load that many historical bars (§5.6) [R10].

#### T5 Pre-FOMC drift and post-release direction

| Test | Result | Verdict |
|---|---|---|
| T5a NQ (24 meetings): ln(C 13:59 on decision day / C 13:59 on previous weekday) | FOMC +22.3 bp (median +17.7, 62% > 0) vs control +8.0 bp (n 706). Excess **+14.3 bp [−17.3, +47.1]**, one-sided p 0.18. By year: +24.0 / +40.8 / **+2.2** bp. Effect size 0.13 control sd | NOT SUPPORTED |
| T5a ES 1h (8 meetings, 2025-26) | FOMC −7.7 bp vs control +8.4; excess −16.1 bp [−42.5, +6.4] | NOT SUPPORTED. **No directional prior admissible** |
| T5b: a = ln(C[t0+4]/C[t0−1]) vs b = ln(C[t0+64]/C[t0+4]) | CPI ρ −0.24 [−0.52, 0.07] (n 34); NFP −0.18 [−0.54, 0.22] (n 33); FOMC +0.16 [−0.30, 0.61] (n 24); pooled −0.16 [−0.35, 0.07] (n 91). Sign continuation 47% / 52% / 62% / 53% | NOT SUPPORTED (Holm p 0.54-0.77) |

- The NQ point estimate (+14 bp) lies inside the range of Lucca & Moench's decayed post-2011 values, but the CI is 64 bp wide.
- With 24 meetings the test can only detect drifts of about 46-50 bp (80% power; R10 recomputed about 46 bp from the CI width): **it is underpowered**. A null result is "no admissible evidence", not "proof of zero".
- The same applies to T5b. At 80% power and a two-sided 5% level, the smallest detectable |ρ| is 0.46 (CPI, n 34), 0.55 (FOMC, n 24) and 0.29 (pooled, n 91), by the Fisher-z approximation [R10, r10_checks2 §5].
- **One meeting carries almost half of the NQ point estimate (6.3 of 14.3 bp)** [R10, post hoc, r10_checks2 §10]. On 2024-06-12 CPI was released at 08:30 on the FOMC decision day, so that day's 24-hour "pre-FOMC" return (+168 bp) contains the CPI reaction. Without it the excess is +8.0 bp [−23.6, +39.2], one-sided p 0.33. The pre-registered test did not exclude same-day releases. Control days also include CPI days, so this adds noise rather than a one-sided bias, but it is one more reason not to read the +14 bp.
- The ES 1h version uses the **open** of the 14:00 bar as "just before 14:00". On S1 NQ 1m, the 14:00 open differs from the 13:59 close by 1.07 bp on average on FOMC days (maximum 6.2 bp), against a 21.6 bp average release-minute move. So the open carries only a small part of the reaction (median share 0.04, the same as on control days) [R10, r10_checks2 §2].

### 3.J APEX integration (event risk)

| Module | Uses | Never |
|---|---|---|
| 12 Session | Parses the user's event list; holds the window state (OUT / PRE / IN / POST-DECAY) | infers dates |
| 09 Volatility, 20 Forecast | Multiplies the clock variance in the forecast horizon by the §3.G.3 table (index charts only); cone widens by √m | changes the cone's centre |
| 21 Calibration | Ledger trials opened inside windows are tagged and reported separately | pools event and non-event outcomes silently |
| 22 Risk Assessment | Cost/stop-risk grade becomes POOR inside [t0−pre, t0+post) | — |
| 23 Signal | **No new BUY/SELL markers** inside the window (default). Existing markers keep their state, with an "event window" note | flips or creates direction |
| 25 Visual / 26 Debug | Shaded window, label "Event: CPI 08:30 ET (user-entered)", status "event risk: unknown" when the list is empty | prints unentered events |

**Decisions**
- Event windows: **INCLUDE-CORE** (infrastructure, empty by default).
- Variance multipliers: **INCLUDE-OPTIONAL** (index charts; default on when the user entered events). Post-release values are provisional: they did not replicate in the 2026 quarter (§3.G.3).
- Recurring 08:30 preset: **INCLUDE-OPTIONAL**, off by default, labelled "possible".
- 10:00 and 14:00 presets: **EXCLUDE** (T1 fail).
- Abnormal-move flag: **INCLUDE-OPTIONAL**, k = 6, provisional.
- Pre-FOMC drift and any post-release directional rule: **EXCLUDE**.

### 3.K Sources (this section)
- Ederington & Lee 1993 [PR (opened)].
- Andersen & Bollerslev 1998 [PR (opened)].
- ABDV 2003 [PR (opened)].
- Lucca & Moench 2015 [PR, SR 512 (opened)].
- Kurov, Wolfe & Gilbert 2021, FRL "disappearing drift" [PR (opened)].
- Bernanke & Kuttner [WP (opened)].
- asset_specific E5 citations [study-verified].
- Ye & Karali 2016; Xu [opened].
- x1_implied_vol [study-verified].
- Fed, BLS and EIA pages [OD (opened)].

---

## 4. Cross-asset correlation stability by regime

### 4.A Concept

- The correlation of **returns** between two instruments over a window, ρ [L2].
- "Regimes" are defined causally from information known at the prior close:
  - **R-VIX:** prior-day VIX tercile, with cut points from 1990-2025;
  - **R-RV:** ES 20-day realised variance vs its trailing 60-day median.
- The question for APEX is whether ρ is stable enough to inform anything, and whether a "stress raises correlation" rule is real.

### 4.B Foundation

- **Forbes & Rigobon:**
  - "Correlation coefficients are conditional on market volatility". "Under certain assumptions, it is possible to adjust for this bias" (RePEc abstract, re-opened by R10; an earlier draft said "straightforward to adjust", which is not the abstract's wording).
  - With the adjustment, "virtually no increase in unconditional correlation coefficients (i.e., no contagion)" in three crises.
  - [PR, *J. Finance* 57(5):2223-2261, 2002 (RePEc abstract and NBER WP 7267 text opened)]
- **Kilian 2009** (§2.6): oil-equity links depend on the shock mix [PR (opened)].
- **Stock-bond sign changes** (§2.2) [opened].
- **Atlas 15 I3/I4 and E11 C4:** index-complex correlations keep their sign but have 2.6-3.9× iid window dispersion. BTC-NQ has a CUSUM break. ES-CL and GC-CL have 31-65% of windows with the opposite sign [project, pre-registered E11].

### 4.C Mechanism

- In a one-factor model y = βx + ε, raising the variance of the common factor x raises ρ even with β and σ_ε unchanged. That is "interdependence", not "contagion" (FR).
- A genuinely new linkage would raise ρ beyond that arithmetic.
- For commodity pairs the **sign** itself depends on which shock dominates (Kilian).

### 4.D Mathematics

**Forbes-Rigobon.** Let δ = σ²_x,high/σ²_x,low − 1.
- The conditional correlation is ρ_h = ρ·√((1+δ)/(1+δρ²)).
- The adjusted correlation is ρ* = ρ_h/√(1 + δ(1 − ρ_h²)).

Derivation, from the opened WP §3.1: with y = βx + ε and β constant,
- ρ² = β²σ²_x / (β²σ²_x + σ²_ε);
- scaling σ²_x by (1+δ) gives ρ²_h = ρ²(1+δ)/(1+δρ²).

Checks [t8_math_checks]:
- The inversion is exact (maximum error 3.6×10⁻¹⁵ over 10,000 random (ρ, δ)).
- In simulation with β = 0.9 and σ_ε = 0.5 (true ρ 0.874), δ = 13.7 raises the raw ρ to 0.990. The FR-adjusted value is 0.875.
- **The adjustment removes exactly a volatility-induced rise.**
- Assumptions: no endogeneity, no omitted common shocks, x is the "source" market. The authors note that the correction is biased if these fail. This document applies it to **ES as source** for every equity pair.

**Fisher z.**
- z = atanh(ρ̂), with var(z) ≈ 1/(n−3) under iid normal returns. Simulated with n = 120: 0.00854 and 0.00875 vs 0.00855 [t8].
- Noise share N = (1/(W−3))/var(z_b) across blocks: the fraction of block-to-block dispersion that pure sampling noise explains.

**Forecastability.** For non-overlapping blocks of W = 120 aligned hourly returns, compare:
- persistence ẑ_b = z_{b−1};
- the expanding mean ẑ_b = mean(z_1..z_{b−1});
- zero.

Loss is squared error in z. The comparison uses a paired bootstrap of the mean loss difference.

### 4.E Data

- S4 1h, 2025-03-21 → 2026-04-15. Hourly log returns only between bars exactly 1 h apart in both series.
- Aligned n per pair:
  - equity 5,971-5,989;
  - ES-SI 5,973;
  - CL pairs 4,276-4,316 (CL from 2025-06-01);
  - ES-BTC 5,949;
  - short pairs (GC, ZN, 6E) 306-1,037.
- VIX terciles (1990-01-02 → 2025-03-20): **15.06 / 20.87**.
- In-sample hours by regime for ES: LOW 596, MID 3,844, HIGH 1,549.

### 4.F Implementation

- **Offline:** `t4_corr.py`.
- **Pine:** atlas 15 I3/I4 already specifies rolling ρ on aligned returns, Fisher-z intervals and a use gate.
  - The FR adjustment is cheap in Pine (two rolling variances and the formula) but is **display-only**.
  - Its role is a diagnostic label: "correlation rise explained by volatility: yes/no".

### 4.G Reliability: results [K5-T4]

| Pair | ρ all | VIX-LOW | VIX-MID | VIX-HIGH | RV-LOW / RV-HIGH | HIGH−LOW raw | HIGH−LOW FR-adjusted (δ) | Block ρ range (W = 120) | Noise share N | Persistence − expanding-mean MSE |
|---|---|---|---|---|---|---|---|---|---|---|
| ES-NQ | 0.97 | 0.91 [0.87, 0.94] | 0.94 | 0.98 [0.97, 0.99] | 0.93 / 0.96 | +0.070 [0.040, 0.110] | −0.105 [−0.151, −0.065] (13.7) | 0.78-0.99 | 0.07 | +0.033 [−0.032, 0.104] |
| ES-MYM | 0.92 | 0.69 [0.60, 0.78] | 0.83 | 0.96 | 0.82 / 0.88 | +0.276 [0.184, 0.364] | **−0.002 [−0.120, 0.119]** | 0.60-0.99 | 0.05 | +0.043 [−0.038, 0.136] |
| ES-M2K | 0.87 | 0.63 [0.55, 0.70] | 0.79 | 0.93 | 0.75 / 0.86 | +0.297 [0.220, 0.373] | −0.084 [−0.163, −0.004] | 0.43-0.97 | 0.07 | +0.013 [−0.056, 0.079] |
| ES-SI | 0.25 | 0.18 [0.02, 0.35] | 0.22 | 0.33 | 0.12 / 0.39 | +0.155 [−0.008, 0.338] | −0.087 [−0.234, 0.070] | −0.24-0.81 | 0.12 | −0.016 [−0.061, 0.024] |
| **ES-CL** | −0.27 | **+0.08 [−0.08, 0.22]** | −0.01 | **−0.50 [−0.62, −0.36]** | 0.06 / −0.32 | −0.584 | −0.289 [−0.460, −0.092] (6.5) | −0.75-0.51 | 0.05 | **−0.139 [−0.276, −0.031]** |
| ES-BTC | 0.49 | 0.37 [0.23, 0.50] | 0.46 | 0.60 | 0.39 / 0.52 | +0.228 [0.087, 0.388] | −0.179 [−0.293, −0.036] | 0.03-0.78 | 0.20 | +0.012 [−0.015, 0.043] |
| SI-CL | −0.07 | 0.06 [−0.01, 0.13] | 0.15 | −0.37 | 0.12 / −0.11 | −0.432 | −0.344 (δ_SI 0.84) | −0.70-0.40 | 0.10 | −0.086 [−0.187, −0.011] |
| SI-BTC | 0.23 | 0.15 [0.03, 0.30] | 0.18 | 0.36 | 0.12 / 0.28 | +0.210 | +0.175 [−0.011, 0.327] | −0.12-0.60 | 0.23 | +0.018 [−0.009, 0.047] |
| CL-BTC | −0.12 | 0.14 [0.05, 0.21] | 0.01 | −0.32 | 0.07 / −0.14 | −0.455 | −0.222 (δ_CL 14.4) | −0.59-0.41 | 0.11 | −0.053 [−0.120, −0.002] |

**Pre-registered verdicts**
- **H4a** (equity block: raw rise CI > 0 AND FR-adjusted CI contains 0):
  - raw rise significant in all three (Holm p 0.003);
  - the FR CI contains 0 only for ES-MYM, which formally "supports volatility-induced";
  - for ES-NQ and ES-M2K the adjusted difference is **negative**: the correction over-explains the rise.
  - **No equity pair shows a correlation increase beyond what volatility arithmetic produces.**
  - δ = 13.7 is dominated by April 2025: 462 hours with an ES 1h σ of 58.9 bp vs 11-27 bp in other months [K5-P5].
- **H4b** (stable cross-asset sign): **ES-BTC only** (Holm p 2×10⁻⁵).
  - ES-SI and SI-BTC are positive in all regimes, but the LOW-regime CIs are marginal and they fail after Holm.
  - ES-CL, SI-CL and CL-BTC change sign.
- **H4c** (persistence beats the expanding mean): **0 of 9**.
  - For the CL pairs persistence is nominally better: ES-CL raw p 0.007, SI-CL 0.009, CL-BTC 0.02. Holm makes them 0.06-0.14.
  - That suggests episodic correlation regimes in oil that **persist for weeks**. It is not significant after correction, and it rests on one episode.
  - For equity and BTC pairs the long-run mean is the better forecast. The noise share N is 5-23%: most block-to-block dispersion exceeds **iid** sampling noise. Fat tails and volatility clustering inflate it even at a constant true ρ (atlas 15 R10 fat-tail nulls), so this is not proof of real correlation changes. Either way the dispersion is not forecastable.

**Short pairs (descriptive, one quarter, mostly HIGH-VIX hours)**
- ES-GC +0.40 (MID 0.26, HIGH 0.57);
- ES-ZN +0.50 (MID −0.08, HIGH 0.58);
- GC-ZN +0.47;
- ES-6E +0.65;
- GC-6E +0.53.

**Which episodes drive the regimes** [K5-P5, post hoc]
- ES-CL by month: −0.29 (Jun 2025), +0.07, +0.10, +0.09, +0.25, +0.32, +0.23, −0.10, +0.09, then **−0.64 (Mar 2026), −0.64 (Apr 2026)**.
- The "HIGH-VIX ES-CL = −0.50" result **is** the March-April 2026 episode.

### 4.H Failure

- **Regime samples are a few episodes.** One year of 1h data gives at most 2-3 independent stress episodes.
- **FR assumptions.** The source market is assumed; endogeneity and common shocks bias the adjustment.
- **A simpler cause of the over-correction** [R10, r10_checks2 §3, descriptive]. FR assumes the idiosyncratic variance σ²_ε stays the same while the source variance rises. Solving the one-factor model for the σ²_ε growth that the observed ρ_LOW, ρ_HIGH and δ imply gives:
  - ES-MYM ×1.01, so FR's assumption holds and the adjusted difference is about 0;
  - ES-M2K ×1.55 and ES-NQ ×2.65, against an ES variance rise of ×14.7. The pair-specific noise grew too, just less than the common factor, and FR, which assumes ×1, over-corrects;
  - ES-SI ×3.9 and ES-BTC ×4.2 (δ 13.9).
  - So a negative adjusted difference means "the idiosyncratic part also grew in stress", not that the linkage weakened.
- **One-year window.** Nothing here establishes long-run behaviour (E11 C4 has the 3-year BTC-NQ break).

### 4.I Validation

- T4 done.
- **Follow-up (open, pre-registrable):** repeat H4a-c on a second, non-overlapping year when CME 1h history is extended. A pass requires the same verdict in both years.

### 4.J APEX integration

- Module 14 reports ρ, its Fisher-z interval, the stability gate (atlas 15 I4) and optionally the FR-adjusted ρ, as **display**.
- Module 16 may show "cross-asset correlation regime: normal / stressed (volatility-explained)".
- **No module may**:
  - use a correlation sign as a directional input;
  - switch logic on a correlation regime;
  - treat "correlation rose" as evidence of contagion or institutional flow (L5).
- **Decisions:**
  - correlation display: INCLUDE-OPTIONAL;
  - FR-adjusted label: RESEARCH-ONLY (new; needs Pine budget review);
  - correlation-regime switching: EXCLUDE.

### 4.K Sources
- Forbes & Rigobon 2002 [PR (opened)].
- Kilian 2009 [PR (opened)].
- AQR / Molenaar [opened].
- E11 and atlas 15 [project].
- Local Cboe VIX.

---

## 5. Pine v6 design: manual event windows and the event-risk label

Everything below uses only functions found in the official manual mirror (`docsrc/jabez4jc_pinescriptv6/`). Line references are given.

**Status of the sketch:** it has **not been compiled** in this session. Production code is a Phase 5 task under the single-writer rule; this section is the specification it must meet.

### 5.1 Inputs (Module 12)

| Input | Type (manual ref) | Default | Notes |
|---|---|---|---|
| Event list | `input.text_area` (reference/input.md:450) | **empty** | One event per line: `YYYY-MM-DD HH:MM CLASS [pre_min] [post_min]`, e.g. `2026-12-09 14:00 FOMC`. Lines starting with `#` are comments |
| Event time zone | `input.string`, IANA name | `America/New_York` | Passed to `timestamp(timezone, …)` (reference/time.md:417-428), so DST is handled by the zone, never by fixed offsets |
| Inside a window | `input.string`, options | `Tag + abstain` | `Tag only` / `Tag + abstain` / `Tag + abstain + widen cone` |
| Variance multipliers | `input.string`, options | `Index table` on equity-index, rates, FX and metal futures; `None` otherwise | `Index table` = §3.G.3. `None` = tag only |
| 08:30 ET "possible release" preset | `input.bool` | **off** | Labelled "possible release time (preset, not a calendar)" |
| Abnormal-move flag | `input.bool` + `input.float` k | off, k = 6 | §5.6 |
| Earnings window (stocks) | `input.bool` | on for stock charts | §5.7 |

**Class defaults** (from §3.G.5; pre 5 minutes for all):

| Class | Post default | Basis |
|---|---|---|
| CPI | 30 min | measured |
| NFP | 120 min | measured, ceiling |
| FOMC | 120 min | measured |
| MIN (minutes) | 120 min | measured, ceiling, n 23 |
| EIA | 15 min | "default, not measured": the K5 estimate was not significant |
| PPI, PCE, GDP, ISM, RETAIL, CLAIMS, OTHER | 30 min | "default, not measured": the release times and effects of these classes were not verified here |

### 5.2 Parsing (once, on the first bar)

```pine
//@version=6
// ILLUSTRATIVE SKETCH (Module 12). Not compiled in this session; Phase 5 owns production code.
string evText = input.text_area("", "Event list: YYYY-MM-DD HH:MM CLASS [pre] [post]", group = "Event risk")
string evTz   = input.string("America/New_York", "Event time zone (IANA)", group = "Event risk")

defaultPost(string c) =>
    switch c
        "CPI"  => 30
        "NFP"  => 120
        "FOMC" => 120
        "MIN"  => 120
        "EIA"  => 15
        => 30

var array<int>    evA   = array.new_int()     // window start (ms)
var array<int>    evB   = array.new_int()     // window end (ms)
var array<int>    evT0  = array.new_int()
var array<string> evCls = array.new_string()
var int           evBad = 0

if barstate.isfirst
    for ln in str.split(evText, "\n")                     // reference/str.md:400
        string s = str.trim(ln)                            // reference/str.md:516
        if str.length(s) == 0 or str.substring(s, 0, 1) == "#"
            continue
        array<string> f = str.split(s, " ")
        if array.size(f) < 3
            evBad += 1
            continue
        string d  = array.get(f, 0)
        string hm = array.get(f, 1)
        float y  = str.tonumber(str.substring(d, 0, 4))    // reference/str.md:468, 434
        float mo = str.tonumber(str.substring(d, 5, 7))
        float dd = str.tonumber(str.substring(d, 8, 10))
        float hh = str.tonumber(str.substring(hm, 0, 2))
        float mi = str.tonumber(str.substring(hm, 3, 5))
        if na(y) or na(mo) or na(dd) or na(hh) or na(mi)
            evBad += 1
            continue
        string c  = str.upper(array.get(f, 2))
        int pre   = array.size(f) > 3 ? int(nz(str.tonumber(array.get(f, 3)), 5)) : 5
        int post  = array.size(f) > 4 ? int(nz(str.tonumber(array.get(f, 4)), defaultPost(c))) : defaultPost(c)
        int t0    = timestamp(evTz, int(y), int(mo), int(dd), int(hh), int(mi), 0)   // reference/time.md:426-427
        array.push(evT0, t0)
        array.push(evA, t0 - pre * 60000)
        array.push(evB, t0 + post * 60000)
        array.push(evCls, c)
```

**Engineering notes**
1. **Iterate with `for … in`, never `for i = 0 to array.size(a) - 1`.** The manual states that a `for` loop counts **down** when `from_num` > `to_num` (reference/keywords.md:224-231), so an empty list would iterate i = 0, −1.
2. Production parsing must:
   - collapse repeated spaces and tabs;
   - validate ranges (month 1-12, hour 0-23);
   - reject impossible dates;
   - show `evBad` ("n lines ignored") in the debug table (Module 26).
   A malformed line must never silently become a wrong timestamp.
3. Sort by `t0` and keep a pointer to the next event. The per-bar cost is then O(1) amortised instead of O(n_events).

### 5.3 Window state per bar

- A bar is **in** a window if its interval [time, time_close) overlaps [t0 − pre, t0 + post) (reference/time.md:69, 81).
- States, in priority order:
  - IN (t0 ≤ bar < t0 + post);
  - PRE (t0 − pre ≤ bar < t0);
  - UPCOMING (t0 within the next N bars: display only);
  - OUT.
- Knowability: the state depends only on user input and the bar's own clock, so it is **known before the bar opens**. Historical and realtime bars get identical states. **No repaint.**
- Exception: on tick charts and price-based charts (Renko, line break, Kagi, point & figure, range), `time_close` "holds an `na` timestamp for the latest realtime bar" (reference/time.md:81). There the overlap test must fall back to the bar's open `time` (a point test) or show the state as unknown. Otherwise a realtime bar inside a window could read as OUT [R10].
- With an empty list the state is **UNKNOWN**, shown as "event risk: unknown (no calendar entered)", never "no events" (spec §15.1).
- **Stale-list warning:** on realtime bars, if the list has no event in the next 35 days, show "event list may be stale". Calendars are revised (the FOMC page says each date is "tentative until confirmed"), so an old list must announce itself.

### 5.4 Effects (what an event window may change)

| Module | Effect inside the window | Evidence |
|---|---|---|
| 23 Signal | No **new** BUY/SELL markers (in "Tag + abstain" modes). Open states are annotated, not flipped | §3.G (variance ×4-40), §3.I T5 (no direction); spec §19.3 abstention |
| 20 Forecast | Cone variance: σ²_H += Σ_{bars in H ∩ window} (m(t) − 1)·σ²_clock(t) with the §3.G.3 multipliers. The cone **centre is unchanged** | §3.D touch-probability arithmetic; x1 study's "add" rule improved log-loss inside windows (study-verified, x1 §2.7) |
| 22 Risk | Cost-to-risk grade forced to POOR; stop-risk note "release spike" | E12 event-stop quantification (project) |
| 21 Calibration | Ledger rows tagged `event`, reported separately | Ratios 18-40× would contaminate pooled calibration |
| 25 Visual | Shaded band and a label such as "CPI 08:30 ET (user-entered)" | — |
| **Never** | Change the bias, the target ranking or a marker's direction; show a probability that conditions on an unentered event | T5a/T5b NOT SUPPORTED; Part XXVII 1, 6, 7 |

**Multipliers by chart timeframe** (index-type charts):
- 1m-15m: the window table of §3.G.3 (sum the per-minute multipliers over the bar).
- 1h: the bar containing t0 is ×3.6 (CPI/NFP) or ×4.0 (FOMC) [S4].
- Daily: the event-day ratio is ×1.3-1.9 [T2 day ratio].
- For CL and other energy charts: **no** 08:30 multiplier (T1/T2: CL does not react). An EIA multiplier is not established.

### 5.5 Recurring "possible release" preset

- 08:30 ET on weekdays, pre 5 / post 30 minutes. **Off by default.**
- Labelled "possible release time (preset, not a calendar)". Effect "tag only", unless the user opts in to abstention.
- Justified by T1: 08:30 is the top-ranked minute on NQ, ES, rates, FX, metals and BTC weekdays, and the bump appears even on ordinary days (J_med 2.2).
- J ranks a **jump relative to the previous 10 minutes**. In median absolute 1m range, 08:30 ranks only 95th on NQ (5.7 bp vs 12.8 bp at 09:30). The preset marks a minute that is unusual for its time of day, not the most volatile minute of an ordinary day [R10]. Its label must not suggest more.
- **Not** offered for energy (J 1.0-1.1).
- **No 10:00 or 14:00 preset** (T1 FAIL). The 14:00 effect is FOMC-specific and belongs in the dated list.

### 5.6 Abnormal-move flag (optional, Module 09/26)

- z = range / median(range at the same clock slot over the previous 20 sessions). Flag if z ≥ 6 (1m charts; the threshold for higher timeframes is **not tested here**).
- Label "abnormal move", never "news". Optional pause of new markers for N bars after a flag.
- **Knowable at** the flagged bar's close. It cannot protect against the release bar itself (C(1) = 0.56 for CPI).
- **Reuse atlas 09's time-of-day clock** for the median, so it is one statistic, not a second clock.
- In Pine, a per-slot 20-session history is a matrix of slots × 20, e.g. 1,380 × 20 = 27,600 floats on a 1m CME chart. That is within the collection limit: "the total number of elements in a matrix cannot exceed 100,000" (language/matrices.md:11). It competes for budget with the clock.
- **History is the binding limit on 1m, not memory** [R10, r10_checks2 §7]. The manual lists the historical bars a chart loads by plan: 40,000 (Ultimate), 25,000 (Expert), 20,000 (Premium), 10,000 (Essential, Plus) and 5,000 (others) (concepts/repainting.md:282-286). A 1m CME session has 1,380 bars, and T3 needs at least 15 prior sessions before its first flag (20,700 bars).

| Plan (bars) | 1m sessions loaded | 1m sessions that can flag | 5m sessions that can flag |
|---|---|---|---|
| 5,000 | 3.6 | 0 | 3 |
| 10,000 | 7.2 | 0 | 21 |
| 20,000 | 14.5 | 0 | 57 |
| 25,000 | 18.1 | 3 | 75 |
| 40,000 | 29.0 | 14 | 129 |

- On a 1m chart the flag is therefore **inactive on history for plans of 20,000 bars or fewer**. It starts only once enough sessions have run in realtime: about 1 more session on a 20,000-bar plan, about 11 on a 5,000-bar plan. Nobody can check its historical flags on the chart. A 5m baseline (276 bars per session) fits every plan, but k = 6 was chosen on 1m and is **not tested here** on 5m.
- Production options: compute the flag on a 5m baseline via `request.security` (not checked against the budget here), or say on the chart "abnormal-move flag: warming up (n of 15 sessions)".
- The flag stays optional, for this reason and for its cost.

### 5.7 Earnings (stock charts)

- `earnings.future_time` gives the next expected report time only. It is "fetched once during the script's initial calculation" (reference/earnings.md:45-57).
- APEX may open a whole-session window labelled "earnings (data-vendor estimate)" on that date.
- Before-open vs after-close precision is not established. History needs `request.earnings`, whose timing semantics were not examined here.
- **Not tested here**: no single-stock data.
- INCLUDE-OPTIONAL, stock charts only.

### 5.8 Optional cross-checks (display only)

- **VIX1D/VIX eve flag** (atlas 15 I20; x1 X1-4): "the options market prices an event today; is it in your list?" A reminder, never a window by itself. Its recall fell to 0.45 in 2025-26 (x1).
- **`request.economic`:** may display the latest value of a series. Its release-time semantics are unverified, so it is **never** used to infer an event time.

---

## 6. APEX integration: decision table

| Feature | Decision | Module(s) | Evidence level | Rationale |
|---|---|---|---|---|
| User-entered event list, window state, "event risk: unknown" label | **INCLUDE-CORE** | 12, 23, 25, 26 | L1 (user input) + L3 (window) | Releases are the largest predictable variance events (VR(1) 18-40, T2 PASS). Pine has no calendar. Spec §15.1 requires manual windows and never-invented timestamps |
| Abstention inside windows (no new markers) | **INCLUDE-CORE** (default "Tag + abstain") | 23 | L2 | Variance ×4-40 with no predictable direction (T5) |
| Event variance multipliers in the cone and in touch probabilities | **INCLUDE-OPTIONAL** (index-type charts) | 09, 20, 21 | L2 | §3.G.3 tables with CIs; the touch probability of a 1.5σ target triples. Not valid for energy |
| Default window widths (pre 5; post CPI 30, NFP 120, FOMC 120) | **INCLUDE-CORE** (defaults, user-editable) | 12 | L2 | Pre-registered design rule on S1 |
| EIA window for energy charts | **INCLUDE-OPTIONAL** (default 15 min, "not measured") | 12 | L2 (weak) | H2-EIA failed on one quarter (corrected CI [1.34, 2.24], §2.6 G); literature reports volatility responses |
| 08:30 ET "possible release" preset | **INCLUDE-OPTIONAL**, off | 12 | L2 | T1 PASS, with the weekend placebo. Not for energy |
| 10:00 / 14:00 recurring presets | **EXCLUDE** | — | L2 | T1 FAIL. 14:00 is FOMC-specific |
| Abnormal-move flag (k = 6) | **INCLUDE-OPTIONAL** (provisional) | 09, 26 | L3 (flag) | Usable at k = 6 only (chosen post hoc); 98% of flags are not releases; cannot pre-empt the release bar. On 1m charts it needs 20,700+ bars of history, more than most plans load (§5.6) |
| "News detection" from price | **EXCLUDE** | — | L5 if claimed | No calendar or news feed; T3 shows flags are mostly non-news |
| Pre-FOMC drift as a directional prior | **EXCLUDE** | — | L5 here | T5a NOT SUPPORTED (NQ +14 bp [−17, +47]; ES 1h −16 bp); literature reports decay after 2015 |
| Post-release continuation or reversal rule | **EXCLUDE** | — | L5 | T5b NOT SUPPORTED (pooled ρ −0.16 [−0.35, 0.07]) |
| Macro values via `request.economic` | **RESEARCH-ONLY** (display) | 14 | L1 value, timing unverified | No consensus, so no surprise; release-time semantics undocumented |
| Hard-coded macro relationships (gold vs dollar, yields vs NQ, oil vs stocks) | **EXCLUDE** | — | L4/L5 | T4: ES-CL, SI-CL and CL-BTC change sign; spec §15 |
| Cross-asset correlation display with stability gate | **INCLUDE-OPTIONAL** | 14 | L2 | Atlas 15 I3/I4; T4 confirms instability and no persistence edge |
| FR-adjusted correlation label ("rise explained by volatility") | **RESEARCH-ONLY** | 14, 16 | L2 | Correct maths (t8); one year of data; source-market assumption |
| Correlation-regime switching of logic | **EXCLUDE** | — | L4 | H4c: 0/9 persistence edge; regimes are episodes |
| Risk-on/off composite | **INCLUDE-OPTIONAL** (display, off) | 16 | L4 | Atlas 15 I17; E11 zero directional weight |
| Yield curve / term spread | **INCLUDE-OPTIONAL** (display) | 14 | L2 | Quarterly recession horizon ≠ DOL horizons (Estrella & Mishkin) |
| Futures basis | **RESEARCH-ONLY** | 02, 14 | L2 | An arbitrage-tight carry quantity; no DOL-horizon signal |
| VIX regime (prior close) as context; VIX1D event cross-check | **INCLUDE-OPTIONAL** | 16, 20 | L2 | x1 study; T4 regime construction |
| Earnings window (stocks) | **INCLUDE-OPTIONAL** | 12 | L1 (vendor) | `earnings.future_time` documented; untested here |

**Conclusion: how APEX treats macro context**
1. **Event risk is a confidence reducer**: abstention, a wider cone, a POOR cost grade, and separate calibration bookkeeping.
2. **Macro and intermarket state is display-only.**
3. **Every directional use of macro information is excluded.**
4. The **Draw Score and DOL ranking are unchanged** by macro context. Only their **uncertainty and the permission to emit** are affected.

---

## 7. Deviations and implementation notes (disclosed)

1. **Resumed run.**
   - `PREREG.md`, `k5_events.py`, `events.csv`, `k5lib.py` and `t1_tod.py` date from 2026-12-01; their hashes are unchanged.
   - `t2_events.py`, `t3_detector.py`, `t4_corr.py` and `t5_drift.py` were written on 2026-12-03 from the frozen PREREG, **before** each script's outcomes were computed.
   - T1 was run first and its output read before T2-T5 were written. The T2-T5 definitions were already fixed in PREREG, so T1 results could not shape them.
2. **Implementation choices not spelled out in PREREG** (fixed in each script's header before its run):
   - T2 window sums: the mean of the available r² × k (≥ 90% present).
   - T2 H2 p-values: one-sided bootstrap share at the threshold, then Holm.
   - T3 trailing median: ≥ 15 of 20 values; a zero median gives no flag; "the chosen k" = the primary k = 4.
   - T4 bootstrap: NY-date blocks. H4b p = the maximum of the three regime p-values (intersection-union), using a bootstrap SE in z. FR source = ES, or the first-named leg. H4c bootstrap: iid over blocks.
   - T5: previous weekday with data (gap ≤ 4 days); B = 5000; Spearman CIs from the bootstrap.
3. **EIA exception days** use their own release minute (12:00) against control days at 12:00, pooled with the 10:30 events. The EIA dates come from the schedule rule plus the exceptions listed on the fetched page, not from a log of actual releases [R10 note].
4. **Sample notes**
   - T5b has n = 33 for NFP: one release lacked a required bar.
   - FOMC minutes VR uses 23 days.
   - S2 roots start on different dates (ZN/ZT/ZB 02-22; 6E/6J 03-08; HG/HO/RB 02-09 to 02-16), so their event counts are 1-3.
5. **Calendar upgrade.**
   - The FOMC calendar is now saved verbatim, replacing the 2026-12-01 transcription.
   - The minutes time is now verified on one release.
   - No date changed: events.csv is byte-identical.
6. **Post-hoc material, labelled:**
   - P1 (NFP vs Friday controls), P2 (FOMC sub-windows), P3 (detector by year), P4 (window multipliers), P5 (`t7`: monthly composition);
   - `t8` maths checks.
   - None of them changes a pre-registered verdict. P4's multipliers are descriptive estimates for the variance table, not hypothesis tests.
7. **Prior-study replication.** M6 reproduces x1_implied_vol's ES 1h multipliers with fetched rather than typed dates and twice the CPI/NFP sample.

## 8. Reproduction

**Environment**
- Python: `$SP/apexvenv` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1), where `$SP` is the session scratchpad.
- Run with `nice -n 10`.
- Data: `apex/validation/data/` via `apexdata.py`.

```bash
cd apex/validation/python/kb/K5_macro_news
python -I k5_events.py              # rebuilds events/events.csv (sha256 4337678b...1f9f)
python    t1_tod.py      > out/t1_tod.txt        # ~3 min (not -I: -I drops this folder from sys.path, so `import k5lib` fails [R10])
python    t2_events.py   > out/t2_events.txt     # ~4 min (imports apexstats via path insert)
python    t3_detector.py > out/t3_detector.txt   # ~1 min
python    t4_corr.py     > out/t4_corr.txt       # ~25 min (day-block bootstrap)
python    t5_drift.py    > out/t5_drift.txt      # ~2 min
python    t6_posthoc.py  > out/t6_posthoc.txt    # post hoc P1-P4
python    t7_posthoc_months.py > out/t7_posthoc_months.txt   # post hoc P5
python -I t8_math_checks.py > out/t8_math_checks.txt         # formula checks, no data
python    r10_checks.py  > out/r10_checks.txt    # R10 post-hoc checks, part 1 (absolute volatility, Fed page parse, S2 multipliers, design-rule stability, jump MC, block bootstrap)
python    r10_checks2.py > out/r10_checks2.txt   # R10 post-hoc checks, part 2 (EIA day-level bootstrap, 14:00 open gap, FR implied idiosyncratic growth, power, overlaps, Pine history)
```

**Outputs** (`out/` is git-ignored by `apex/.gitignore`, like the other experiments; the numbers in this document are the record, and the scripts regenerate them). **Machine-readable outputs:** `out/t1_tod.csv`, `t2_events.csv`, `t2_decay_C.csv`, `t2_decay_e.csv`, `t3_detector.csv`, `t4_corr.csv`, `t5_drift.csv`.

**Raw official sources:** `events/raw_*` and `events/VERIFICATION_2026-12-03.txt`.

**Script hashes as run:** `out/scripts_sha256_2026-12-03.txt`. `t3_detector.py` and `t4_corr.py` had one-line fixes before their first run: a print typo, and deterministic bootstrap seeds via `zlib.crc32` instead of Python's salted `hash()`.

## 9. Open issues

1. **Event-aware σ out of sample.** Does the §3.G.3 multiplier table improve touch log-loss inside windows on data not used to estimate it (e.g. NQ 2026 or ES 2026)? Atlas 15 IM-E6 with the verified calendar. **Highest priority**; not run here.
2. **EIA on a longer sample.** At least a year of CL 1m with the fetched schedule. 2025 exceptions are not on the current EIA page, so an archived schedule is needed.
3. **Other releases** (PPI, retail sales, GDP, PCE, ISM 10:00, claims, JOLTS). No official schedule was fetched, so their times and effects are unverified and their class defaults are placeholders.
4. **Abnormal-move threshold k = 6** was selected after seeing results. Confirm it on 2026 S2 1m data and on higher timeframes.
5. **Correlation regimes:** one year, a few episodes. Repeat T4 on a second year. The FR source-market assumption is untested.
6. **`request.economic` timing** and the **TradingView tickers** for ZQ, yields and DXY remain unverified on a live chart; tradingview.com is blocked from this sandbox.
7. **Earnings windows:** untested (no single-stock intraday data).
8. **The FOMC 2025 weakening** (VR(1) 17.5 vs 47-64) may be a regime change or noise (n = 8). Monitor it via the ledger.
9. **Non-US central banks and the API report** [R10 gap]. Spec §15.1 lists interest-rate decisions and inventory reports generally. ECB, BoJ and BoE decisions (for 6E and 6J) and the API weekly report (for CL, HO and RB) were not fetched or tested. They have no class default and no window width.
10. **The t2 EIA bootstrap** should resample control days, not the per-event copies (§2.6 G). The fix is in `r10_checks2.py` §1. `t2_events.py` is left as run so that its hash still matches the record.
11. **Same-day releases in T5a.** A pre-registered re-run of the drift test should exclude FOMC days with an 08:30 release inside the 24-hour window, or report both versions (§3.I).
12. **Abnormal-move flag on 5m.** The 1m flag cannot warm up on history for most plans (§5.6). Its threshold needs a test on a 5m baseline before a 5m production version.

## 10. Sources

**Official documentation** [OD], opened 2026-12-03 unless noted:
- Board of Governors of the Federal Reserve System, "Meeting calendars, statements, and minutes (2021-2027)", federalreserve.gov/monetarypolicy/fomccalendars.htm. Verbatim copy: `events/raw_fed_fomc_calendar_2026-12-03.md`.
- Fed press releases monetary20240918a.htm (FOMC statement, "For release at 2:00 p.m. EDT") and monetary20241009a.htm (minutes, "For release at 2:00 p.m. EDT"; "generally published three weeks after the day of the policy decision").
- U.S. Bureau of Labor Statistics:
  - CPI and Employment Situation archived news releases (archive pages fetched 2026-12-01; raw copies in `events/`);
  - release pages cpi_02132026.htm and empsit_02112026.htm (2026-12-03);
  - cpi_10242025.htm and empsit_11202025.htm (2026-12-01).
- U.S. Energy Information Administration, "Weekly Petroleum Status Report Schedule", eia.gov/petroleum/supply/weekly/schedule.php. Verbatim copy in `events/`.
- TradingView Pine Script v6 manual (offline mirror `docsrc/jabez4jc_pinescriptv6/`):
  - reference/request.md:92-120 (`request.economic`);
  - reference/earnings.md:45-57;
  - reference/time.md:69, 81, 417-428;
  - reference/input.md:450 (`input.text_area`; the earlier citation of line 483 is `input.time`, which this document does not use);
  - reference/str.md:227, 400, 434, 468, 516, 542;
  - reference/keywords.md:212-238 (loop semantics);
  - concepts/other_timeframes_and_data.md:2033-2080;
  - concepts/repainting.md:282-286 (historical bars by plan), language/arrays.md:15 and language/matrices.md:11 (100,000-element limit) [opened by R10].

**Peer-reviewed** [PR] (opened = abstract or excerpt read in this session):
- Andersen, T. G., & Bollerslev, T. (1998). Deutsche Mark-Dollar Volatility: Intraday Activity Patterns, Macroeconomic Announcements, and Longer Run Dependencies. *Journal of Finance*, 53(1), 219-265. (opened: Duke PDF excerpt and NBER WP 5783 abstract by the author. R10 re-checked the Table V values in the JF PDF; the NBER page was down, so the abstract sentence quoted in §3.B was not re-verified)
- Andersen, T. G., Bollerslev, T., Diebold, F. X., & Vega, C. (2003). Micro Effects of Macro Announcements: Real-Time Price Discovery in Foreign Exchange. *American Economic Review*, 93(1), 38-62. (opened)
- Ederington, L. H., & Lee, J. H. (1993). How Markets Process Information: News Releases and Volatility. *Journal of Finance*, 48(4), 1161-1191. (opened: EconPapers abstract)
- Forbes, K. J., & Rigobon, R. (2002). No Contagion, Only Interdependence: Measuring Stock Market Comovements. *Journal of Finance*, 57(5), 2223-2261. (opened: RePEc abstract, re-opened by R10; NBER WP 7267 §3.1)
- Kilian, L. (2009). Not All Oil Price Shocks Are Alike: Disentangling Demand and Supply Shocks in the Crude Oil Market. *American Economic Review*, 99(3), 1053-1069. (opened)
- Lucca, D. O., & Moench, E. (2015). The Pre-FOMC Announcement Drift. *Journal of Finance*. (opened: NY Fed Staff Report 512 and SSRN abstract)
- Kurov, A., Halova Wolfe, M., & Gilbert, T. (2021) (cited in the text as "Kurov, Wolfe & Gilbert"). The disappearing pre-FOMC announcement drift. *Finance Research Letters*, 40, 101781. DOI 10.1016/j.frl.2020.101781 (ScienceDirect S1544612320315956). (opened: abstract and highlights by the author; authors, volume and the "essentially disappeared after 2015" quote re-verified by R10 on the PMC copy, PMC7525326)
- Ye, S., & Karali, B. (2016). The informational content of inventory announcements: Intraday evidence from crude oil futures market. *Energy Economics*, 59, 349-364. DOI 10.1016/j.eneco.2016.08.011 (ScienceDirect S0140988316302110). (opened: highlights by the author; RePEc abstract and authors by R10)
- Molenaar, R., et al. (2024). Empirical Evidence on the Stock-Bond Correlation. *Financial Analysts Journal*. (opened: excerpt)
- Fleming & Remolona (1999, *J. Finance*); Lee (2012, *Review of Financial Studies* 25(2)); Scholtus et al. (2014, *Journal of Banking & Finance* 38). (study-verified: asset_specific E5; not opened here)

**Working papers, staff reports, practitioner research** [WP/PH/ED]:
- Bernanke, B. S., & Kuttner, K. N. What Explains the Stock Market's Reaction to Federal Reserve Policy? NY Fed Staff Report 174 / FEDS 2004-16. (opened; published *J. Finance* 2005, not re-opened)
- Estrella, A., & Mishkin, F. S. (1996). The Yield Curve as a Predictor of U.S. Recessions. FRBNY *Current Issues in Economics and Finance* 2(7). (opened)
- Xu, Y. Intraday Return Predictability in the Crude Oil Market: The Role of EIA Inventory Announcements. SSRN 3822093. (opened: abstract)
- AQR Capital Management. A Changing Stock-Bond Correlation: Drivers and Implications. *Journal of Portfolio Management*. (opened: excerpt) [PH]
- "Informed trading in oil futures market" (AFFI 2017 slides, HAL hal-02089758; file named after Rousse), which summarises Bjursell et al. (2015). (opened; secondary; primary not opened) [ED]

**Project sources** (internal, verified by their own pipelines):
- atlas `apex/MARKET_KNOWLEDGE_BASE/15_intermarket.md` (I3, I4, I9-I23), 09_volatility;
- experiments E4, E8, E11, E12 (`apex/research/experiments/`);
- studies x1_implied_vol, asset_specific, ict_time, smt_inter (`dev-notes/study/`);
- `apex/research/DATA_CATALOG.md`.

**Unverified items** (explicitly flagged in the text):
- the release times of PPI, PCE, GDP, ISM, claims and JOLTS;
- the 14:30 press-conference time;
- the CL settlement-window time;
- Kuttner's surprise formula;
- the Cboe VIX methodology;
- the ICE DXY weights (atlas 15, via study);
- all TradingView tickers;
- `request.economic` timing;
- the NBER WP 5783 abstract sentence quoted for Andersen & Bollerslev (§3.B; not re-opened by R10);
- Ye & Karali's highlights wording (the abstract was re-opened; the highlights were not);
- non-US central-bank decision times (ECB, BoJ, BoE) and the API inventory-report time (neither was fetched);
- the EIA release dates actually used in 2026 (generated from the schedule rule and the listed exceptions, not from a release log).

---

## Red-team review (R10)

**Reviewer:** R10, independent red team. **Date:** 2026-12-10. **Scope:** the six checks of the R10 brief: completeness, fact-check, maths, re-run, evidence labels, Pine feasibility. An earlier R10 attempt the same day made inline `[R10]` edits, which a sync captured in commit 5160125, but it stopped before writing this section. This pass verified those edits, kept them, and finished the review. The author's original is commit 232affe. New R10 code: `r10_checks.py` (first attempt, re-read and judged sound) and `r10_checks2.py` (this pass). Both are post hoc and descriptive, and neither changes a pre-registered verdict.

**Verdict: pass with fixes.** No number in the document is fabricated, and every test reproduces byte-for-byte. The fixes are:
- one bootstrap defect (EIA), whose verdict is unchanged;
- one Pine-feasibility overclaim (the 1m abnormal-move flag);
- several quotes and source labels;
- some overclaimed wording.

### R10.1 Changes made

*First R10 attempt (inline, tagged [R10], verified in this pass):*
1. H1-0830: J is a relative jump. In absolute terms, 08:30 ties 09:30 in mean 1m range (14.07 vs 14.03 bp) and ranks 95th in median range (§0.1, §3.G.1). The H1-1400 T1 class is "mixed". Holm 0.002 is labelled as the bootstrap resolution floor.
2. H3: "stable" became "met in each year". The 2025 false-flag rate (0.95 per day; one day had 71) and the "24-hour weekday flags" scope are stated.
3. H4c: 0/9 after Holm. The oil-pair edge comes from the March-April 2026 break; a moving-block bootstrap gives p 0.09-0.39.
4. §0.2: "no directional regularity found", with the about 46 bp minimum detectable effect.
5. Window widths: leave-one-out and day-bootstrap stability tables (§3.G.5), and k80 CIs (§3.G.2). NFP ">120 → 120" is marked as an author choice.
6. Out-of-sample 2026 multiplier table (§3.G.3). Post-release multipliers are marked provisional in §3.J.
7. Sources: Kurov, Wolfe & Gilbert and Ye & Karali identified, with DOIs, in §2.1 B, §2.6 B and §3.B.
8. L4 tags added to: ES-ZN "inflation-dominated", ES-6E "risk-on", the oil sign mapping, pre-release informed trading, and the 08:30 smaller-releases explanation.
9. Wording: CL "no detectable reaction … in this one quarter"; the BTC placebo is "consistent with" a release-driven bump.
10. Other notes: the day-factor bound is approximate; back-adjustment; the x1 m = 7 log-loss result; the T3 history note.
11. Touch probabilities recomputed and a jump Monte Carlo added (§3.D).

*This pass:*
12. **H2-EIA CIs corrected** (§0.1, §2.6 G, §6). `t2_events.py` concatenates the control days once per event and resamples the copies as independent. With day-level resampling, CL R0 is 1.75 [1.34, 2.24] (as run: [1.46, 2.04]), HO [1.36, 2.31] and RB [1.65, 4.43]. The FAIL verdict stands; "narrowly" is removed. `t2_events.py` itself was not edited, so that its recorded hash stays valid (§9 item 10).
13. **Pine history overclaim** (§5.6, §3.I, §6). The manual's bar limits by plan (concepts/repainting.md:282-286) mean that the 1m flag (20,700 bars to its first flag) cannot warm up on history on plans with 20,000 bars or fewer. The 27,600-element matrix fits the 100,000-element limit (language/matrices.md:11). A plan-by-plan table and a 5m option were added; the 5m threshold is "not tested here".
14. **`time_close` is `na`** for the latest realtime bar on tick and price-based charts (reference/time.md:81). A fallback was added to the §5.3 window test.
15. **T5a** (§0.1, §3.I):
    - 2024-06-12 was both a CPI day and an FOMC day. Its +168 bp "pre-FOMC" return contains the CPI reaction. Without it the excess is +8.0 bp [−23.6, +39.2].
    - The ES 1h open-of-14:00 proxy carries little of the reaction: the open-to-prior-close gap is 1.07 bp against a 21.6 bp release-minute move.
    - Added the T5b minimum detectable |ρ| (0.29-0.55).
16. **Forbes-Rigobon** (§4.B, §4.H):
    - "straightforward to adjust" is not the abstract's wording and was replaced with "Under certain assumptions, it is possible to adjust for this bias".
    - The over-correction is explained by the idiosyncratic variance growth the data imply: ES-MYM ×1.01, ES-M2K ×1.55, ES-NQ ×2.65, against a source variance of ×14.7.
17. **Quotes and labels:**
    - Ye & Karali: the abstract's "cross-commodity" qualifier is restored, and their EIA surprise is noted as measured against the API report.
    - Andersen & Bollerslev's sentence is labelled as WP-abstract wording that R10 did not re-verify.
    - Xu is limited to the abstract's "contribute to intraday momentum".
    - §3.G.4 BTC: "about as strongly as NQ" holds for R0 but not for VR(1), which is about 0.6× NQ's. The BTC FOMC pre-5 ratio is added.
18. **Completeness:**
    - non-US central-bank decisions and the API report were added as gaps (§2.5 H, §9 item 9, unverified list);
    - the EIA dates are now stated to be schedule-derived (§2.6 G, §7 item 3);
    - Module 02 was added to the header.
19. **Bookkeeping:**
    - §10: full Kurov, Halova Wolfe & Gilbert and Ye & Karali citations, and new manual line references (input.md:483 is `input.time`, which is not used);
    - Holm floor 3/1001 stated for H4a;
    - the Estrella-Mishkin rows checked for internal consistency;
    - the 08:30 preset label caveat (§5.5);
    - §8: `python -I t1_tod.py` fails (`import k5lib`), so it now runs without `-I`, and the R10 scripts were added;
    - §9 items 9-12 added.

### R10.2 What was reproduced

- **Re-run.** All nine author scripts were run in a scratch copy with symlinked data, using the project venv under `nice -n 10`. Every script exited with rc 0, and all 15 outputs are byte-identical to `out/`: t1-t8 txt, t1_tod.csv, t2_events.csv, t2_decay_C/e.csv, t3_detector.csv, t4_corr.csv and t5_drift.csv.
- **Hashes.** events.csv was rebuilt with SHA-256 `4337678b…1f9f`. The PREREG hash `60b4ee44…ce7ba` and every script hash match `out/prereg.sha256` and `out/scripts_sha256_2026-12-03.txt`.
- **Transcription.** Every figure in §0.1 and in the T1-T5 and P1-P5 tables matches the outputs.
- **Lookahead and leakage.** None found.
  - T3's trailing median is `rolling(20, min_periods=15).median().shift(1)`.
  - T4's VIX regime uses the prior close, with terciles from data before the sample. RV uses shift(1). H4c uses past blocks only.
  - T5 uses the 13:59 close. The ES 1h open check is in item 15.
  - One script-text defect: `t4_corr.py` prints "rise survives FR adjustment" for ES-NQ and ES-M2K although their adjusted differences are negative. The document's "over-corrected" is right.
- **Maths, recomputed independently:**
  - touch probabilities 0.429, 0.579 and 0.483 (×4.575 profile);
  - carry 6045.17;
  - Bernanke-Kuttner slope −4;
  - Holm floors 4/2001 and 3/1001;
  - T5a minimum detectable effect 46.0 bp;
  - FR ES-MYM −0.0022;
  - Parkinson at 60 steps 0.840 (author 0.834; Monte Carlo noise);
  - Estrella-Mishkin rows on one probit to within 0.08 pp;
  - the Fed calendar parse: 48 statements, SEP flags, 40/40 minutes (r10_checks §2).
- **Sources opened by R10** (generic queries only):
  - Kurov et al. (PMC7525326);
  - Ye & Karali (RePEc abstract);
  - Forbes & Rigobon (RePEc abstract);
  - Ederington & Lee, ABDV, Kilian and Bernanke & Kuttner SR 174 (abstracts);
  - Lucca & Moench: JF/SSRN text for "essentially zero" and the lower pre-announcement volatility. The +49 bp is in the paper text, not the SR 512 abstract;
  - Andersen & Bollerslev JF PDF (Table V);
  - Xu (SSRN abstract);
  - the EIA schedule page (six 2026 exceptions equal the code).
- **Pine manual lines checked** in the mirror:
  - input.md:450;
  - request.md:92-120;
  - earnings.md:45-57;
  - time.md:69, 81, 417-427;
  - str.md:227, 400, 434, 468, 516, 542;
  - keywords.md:230 (`for` counts down);
  - other_timeframes_and_data.md (request.economic);
  - repainting.md:282-286;
  - arrays.md:15 and matrices.md:11.
  - No function in §5 is invented. The sketch was **not compiled**.

### R10.3 Residual concerns (not fixable by editing)

1. **The post-release multipliers may be too high.** S1's [t0, t0+30) CPI+NFP ×10.5 came out ×3.4-4.0 in the 2026 quarter, and FOMC's release minute ×4.5-5.1 against ×39.8. With n = 6 and n = 2 this is weak but consistent evidence, and it sits on top of the 2025 FOMC decline. Open issue 1 (an out-of-sample log-loss test) is the decisive test and has not been run.
2. **The CPI 30-minute width is not stable** (30 on 76 of 500 resamples). NFP's ">120 → 120" mapping is not defined by the pre-registration.
3. **The detector's k = 6 was chosen post hoc.** It has 0.95 false flags per day in 2025 and is untested on 5m. On 1m it is impractical on most plans.
4. **The correlation results rest on one year and two stress episodes** (April 2025, March-April 2026). Over-correction under FR is explained, not resolved.
5. **The calendar.** EIA dates are rule-derived. Same-day releases are not excluded in T5a. PPI, PCE, ISM, claims, non-US central banks and API have no verified times.
6. **Underpowered nulls** (T5a about 46 bp; T5b |ρ| 0.29-0.55): "not supported" must not become "disproved".
7. **Verification limits.** Two quotes were not re-verified by R10 (the A&B WP-abstract sentence; the Ye & Karali highlights). `request.economic` timing and all TradingView tickers remain unverified, and tradingview.com is blocked here.
8. **Size.** The document is about 115 KB, above the 30-80 KB guideline. R10 added caveats rather than padding but did not trim. A later edit could move the §3.G and §4.G tables to an appendix.
