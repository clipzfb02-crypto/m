# 30 · Session research: templates and home zones, daylight-saving time, membership exactness, session levels, the time-of-day clock, the cash open, day statistics, opening ranges and opens, killzones, breaks and holidays, session costs, asset-class templates

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 30. Role: knowledge-base writer, sessions. Scope: how APEX defines trading sessions
and the trading day across exchanges and time zones; how session levels are computed exactly and when they become
final; what the evidence says about session behaviour (volatility, volume, range expansion, sweeps, breakouts,
reversals, trend persistence, distance); and which session-time claims are random-walk geometry. Key:
`KB30_session_research`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` §14 (sessions: Asia, London, New York, NY AM/PM, custom
sessions, opening ranges, session highs and lows, previous session; exchange and chart time zones, daylight-saving
time, overnight sessions, session gaps, holidays, futures breaks; "Never hardcode Dubai local time"), §14.1 (test
volatility, volume, range expansion, sweep, breakout, reversal, trend persistence and distance by session), with §1.3
(evidence levels) and Part XXIII §31 (the A-K template). Control document:
`00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

**Governing engine documents.** Where this document's reading differs, these govern the engine (§15 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH §n, A-n, R-n]**, `apex/APEX_MATHEMATICS.md` **[MATH F-n]**,
`apex/APEX_FEATURE_REGISTRY.md` **[REG id]**, `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n, C-nn]** and
`33_VALIDATION/VALIDATION_PLAN.md` **[VP]**.

**Companion documents (cross-referenced, not repeated):**
- `12_VOLATILITY/VOLATILITY.md` **[KB12]** §5: the volatility clock (slot table, deseasonalised percentile, clock
  factor C-02 vs A-8); §9: event, gap and break variance.
- `23_FUTURES/FUTURES.md` **[KB23]** §8: CME sessions, halts, weekends, holidays (the exchange facts).
- `08_ICT_AND_SMC/ICT_AND_SMC.md` **[KB08]** §8: ICT time (killzones, macros, Silver Bullet, Power of 3, opens,
  IPDA). This document gives only the session-engine consequences.
- `29_MACROECONOMICS/MACROECONOMICS.md` **[KB29]** §3, §5: scheduled releases and the manual event windows.
- `27_CRYPTO/CRYPTO.md` **[KB27]** §5: time on a 24/7 market; `24_FOREX/FOREX.md` **[KB24]**: the FX day.
- `07_LIQUIDITY_THEORY/LIQUIDITY_THEORY.md` **[KB07]**: session and day levels as liquidity pools.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| §14 Asia, London, NY, NY AM/PM, custom sessions; exchange and chart time zones; never hard-code one local clock | §2 |
| §14 daylight-saving time | §3 |
| §14 session highs and lows, previous session (exact computation and confirmation) | §4 |
| §14.1 sweep and distance by session; level hierarchy | §5 |
| §14.1 volatility and volume by session | §6 |
| §14.1 range expansion at the open | §7 |
| §14.1 reversal, trend persistence; day-level statistics | §8 |
| §14 opening ranges, overnight session, opens | §9 |
| killzones, macros, session "manipulation" claims | §10 |
| §14 session gaps, holidays, futures breaks; thin hours | §11 |
| §14.1 breakout and reversal by session (setups) | §12 |
| asset-class templates (CME, FX, crypto, equities) | §13 |

**Tags**

| Tag | Meaning |
|---|---|
| **[E8 …]**, **[E3 …]**, **[E12 …]**, **[E16 …]**, **[E9 …]**, **[E4 …]** | Pre-registered experiment reports in `apex/research/experiments/`, with their R10 sections. |
| **[study: x §n]** | `dev-notes/study/` reports: `session_stats`, `ict_time`, `asset_specific`, `quant_pot`. |
| **[atlas NN …]** | `apex/MARKET_KNOWLEDGE_BASE/` (frozen; cited by entry). |
| **[S1-chk]** | This document's own check, `checks/dst_calendar.py` (§3 G). |
| **L1-L5** | Evidence level, spec §1.3 (L5 = hypothesis, never stated as fact). |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint. |
| **[study-verified]**, **[unverified]** | Verification status as recorded by the citing document. |

**What this document does not repeat.** E8 (about 1,000 lines) holds the membership tables per dataset, the level-type
tests and the cash-open tests; session_stats and ict_time hold the day-bootstrap nulls and the ICT time tests. This
document adds: (i) one A-K treatment per session topic with the engine rule that governs; (ii) a map of spec §14.1's
eight "by session" questions to the evidence (§0); (iii) a forward daylight-saving calendar for 2026-2028 with the
CME-grid exactness of each home-zone session (**[S1-chk]**); (iv) the definition differences (§15) and the unknowns
(§17).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Where should sessions be defined? | In their home IANA zones (Tokyo, London, New York), re-evaluated daily. The market's activity follows the home clock: the London-open volume step moves with London time (+0.559 [+0.384, +0.738]) and the Tokyo step with Tokyo time (+0.379 [+0.288, +0.471]). | [E8 H2c, D.2]; [LEDGER row 122, C-24] |
| 2 | How wrong is a session high/low from bar-open membership? | Exact only when both session boundaries fall on the bar grid; otherwise wrong on 50-95% of days. On 1H, NY AM is wrong on 80.2% of 764 NQ days; on 4H, NY AM on 79-100% (by symbol). | [E8 H2a, H2b, B.2] |
| 3 | Is a session, day or week level a stronger magnet than its distance predicts? | No. Level type: 0 of 33 Holm tests; the PW > PD > session hierarchy fails both ways; session/day/week take rates sit within about ±3 pp of a day-bootstrap null on 7 markets and out of period. | [E8 P1a-c]; [study: session_stats §0] |
| 4 | Do sessions differ? | In volatility, yes, strongly: the clock is the main time effect (ES 5m variance at 09:30 is 4.7× the daily mean). In direction, sweeps, breakouts, reversals or trend persistence, no reliable session effect survives. | [study: ict_time §0, quant_pot]; [E9 D2]; [E16 B.10] |
| 5 | Is there a real time-of-day effect beyond the clock? | One: the US cash open on index futures (pre-open range broken +10.6 to +14.3 pp more often than a clock-only null in each year 2023-2025; holdout +13.4 [+2.8, +24.0]). It is variance timing, not a directional drive. | [E8 H3a-c]; [REG SES-05] |
| 6 | Is the ADR a cap? | No. A day that has used ≥ 1 ADR extends 4-10 pp more than an ADR-scaled null. ADR is a good unit (σ_day ≈ ADR/1.55). | [study: session_stats §0 item 3] |
| 7 | How many US/UK mismatch days per year? | 2026: 21 calendar days in March (15 weekdays) plus 7 in October; 2027 and 2028: 14 + 7. On a CME 4H chart a London-home session is empty on every one of those days. | **[S1-chk]**; [E8 B.2] |
| 8 | Where do session costs and breaks matter? | Asia costs 2.4-3.6× NY AM per unit of favourable movement on index futures 1m-15m (≈ 1.3× on 1h); a structural 1h stop was gapped through on 24-30% of weekends (per weekend, 2025-26). | [E12 B1 T1c, B4, R10] |

**Spec §14.1 "by session" map:**

| Question | Answer | Evidence |
|---|---|---|
| Volatility | strong, periodic; the clock | KB12 §5; ict_time §0 item 1 |
| Volume | home-clock steps (London, Tokyo, WM/R, LBMA) | E8 H2c |
| Range expansion | the cash open only (index futures); ADR not a cap | E8 H3a; session_stats |
| Sweep | take rates = geometry + clock (±3 pp) | session_stats §0; E8 P1 |
| Breakout | no session cell with a positive replicated edge | E16 B.10 |
| Reversal | after-break residuals weak (Asia +4.2 pp, z 2.0, one of five) | session_stats §0 item 2 |
| Trend persistence | no session gives a momentum factor a reliable sign | E9 D2 |
| Distance | ATR distance ≠ ADR distance; the conversion depends on chart TF | session_stats §0 item 4 |

**What APEX does** (ARCH governs; this document documents, it does not change):
- **INCLUDE-CORE:** home-zone templates (SES-01), the exactness test with intrabar fallback and EXACT/APPROX flag
  (SES-02, F-23), confirmation at the close of the bar containing the session end, the slot index for the clock
  (VOL-02), THIN_WINDOW 16:00-18:00 ET on CME (SES-03), the break calendar (SES-04, F-24), holiday and short-day
  handling (row 130). Session type weight 0.
- **CONTEXT-ONLY:** the "open volatility window" note 09:20-10:00 ET on index futures (SES-05); the session bucket in
  calibration clause (e′).
- **OPTIONAL-OFF:** OR15/OR30 (SES-06, ≤ 15m data only); midnight and session opens as display anchors (row 51);
  killzone HUD label ≤ 1H (row 124).
- **EXCLUDE:** level hierarchy and tier weights (row 128); killzone affinity and hysteresis (row 124); CL/GC open
  analogues (row 127); AMD, Judas, Silver Bullet, macros (row 88); any session or sibling multiplier; ADR caps; the
  clock factor in the probability level in v1 (A-8).

---

## 1. Scope, notation and conventions

**Modules fed** (ARCH §3.1):
- **M12 Session Engine:** session trackers, per-day exactness cache, calendar trackers (PD/PW/PM), break calendar,
  slot index, THIN_WINDOW → M04 (pool sources), M09 (slot table), M10 (RVOL), M22 (costs, gap risk).
- **M14 Events:** manual event windows (KB29).
- **M21 Calibration:** the session bucket of clause (e′).
- **M25 Visual:** session boxes, the open volatility window note, APPROX flags.
- ARCH §0 row: "SESSION | slot, THIN window, breaks, event windows (M12, M14) | 0 | gate clause (e′) only; clock term
  OFF | cost multiplier, break cost, events".

**Notation:**

| Symbol | Meaning |
|---|---|
| [S, E) | a session instance as UNIX times, from home-zone wall-clock times via `timestamp(tz, y, m, d, hh, mm)` |
| Δ | chart bar length; t0 a regular bar open of the same trading day |
| A1 | bar-open membership: bar [time, time_close) belongs iff `time` ∈ [S, E) |
| A5 | lower-TF exact: intrabars at a resolution dividing every boundary, filtered by intrabar open |
| US-DT/ST, UK-DT/ST | daylight / standard time regimes; "mismatch" = US-DT with UK-ST |
| ADR | average daily range; σ_day the daily return SD |

---

## 2. Session templates and home time zones

### A. Concept
A session template is data: the trading day, week and month anchors, the named sessions with their home time zones,
the key opens, the opening-range lengths, the overnight window and the membership rule. One engine serves CME
futures, FX, crypto and equities; only the template changes [E8 B.4]. [L1]

### B. Foundation
IANA time-zone rules give each zone's offset and daylight-saving changes; Pine's `time(timeframe, session, timezone)`
and `timestamp(tz, …)` accept an IANA zone and apply its rules [DOC: Pine v6 manual, Sessions and Time; study-verified
in E8 B.2]. The spec forbids keying off one local clock (spec §14).

### C. Mechanism
Activity is anchored to the clock of the market that drives it: the London open at 08:00 London, the Tokyo open at
09:00 Tokyo, the WM/R fix at 16:00 London, the LBMA gold auction at 15:00 London [E8 H2c]. A window fixed in New York
time drifts by an hour against those clocks whenever the US and the other zone are in different regimes. [L2]

### D. Mathematics
Default CME sessions [E8 D.2; MATH F-23; REG SES-01]:

| Session | Home zone | Local hours | In ET (aligned regimes) | In ET (US/UK mismatch) |
|---|---|---|---|---|
| Asia | Asia/Tokyo | 09:00-13:00 | 20:00-00:00 (US-DT); 19:00-23:00 (US-ST) | 20:00-00:00 |
| London | Europe/London | 07:00-10:00 | 02:00-05:00 | 03:00-06:00 |
| NY AM | America/New_York | 09:30-12:00 | 09:30-12:00 | 09:30-12:00 |
| NY PM | America/New_York | 13:30-16:00 | 13:30-16:00 | 13:30-16:00 |

Trading day (CME): the ET date of (bar open + 6 h), i.e. the Globex day 18:00-17:00 ET. Session bucket for clause
(e′): {Asia, London, NY, other} by the bar's open, NY AM and PM pooled [REG SES-01].

### E. Data
E8: NQ continuous 1m 2022-12 → 2025-12 (735-766 instances per session); CME 2026 1m (8 symbols, 47-63 instances);
6E/6B (28-29).

### F. Implementation
M12 recomputes boundaries per day with `timestamp(tz, …)`. An unknown template sets `slotIdx` to na: π falls back to
the raw percentile, no slot tables, RVOL and THIN na, sessions flagged "approximate" (ARCH R-28; REG SES-01).
User-configurable; nothing keys off the chart's or the user's local time.

### G. Reliability — results [E8 H2c, H2d]
- London-open volume step (04:00 − 03:00 ET), mismatch minus aligned: +0.559 (week-cluster CI [+0.384, +0.738]; 54
  vs 711 days); ES/NQ/YM/RTY replicate (+0.58 to +0.84). [L2]
- Tokyo-open step (20:00 − 19:00 ET), US daylight minus standard: +0.379 [+0.288, +0.471] (507 vs 259 days). [L2]
- FX fix and gold auction follow London: 6E +1.40, 6B +1.31; GC +0.85 (descriptive: 3 mismatch weeks). [L2]
- An ET-fixed London window [02, 05) has a different high or low from the London-home window on 83.3% of mismatch
  days; an ET-fixed Asia [20, 24) differs from Tokyo-home on 85.2% of US standard-time days. [L2]

### H. Failure
Fixed ET or UTC hours for London/Tokyo/Sydney; the v2 single zone input (Asia 20:00-00:00, London 02:00-05:00 ET).

### I. Validation
VP X-DST (`dst_check.py` D1-D3: 0 offset errors; Tokyo windows do not move with US/EU DST in their home zone); VP
red-team tests 9-10 (S27-S32).

### J. APEX integration
M12 (SES-01), INCLUDE-CORE [LEDGER row 122; C-24; DOL_V2_MIGRATION M019 REPLACE].

### K. Sources
Pine v6 manual [DOC]; [E8 H2c, H2d, B.4, D.2]; [MATH F-23]; [REG SES-01]; [LEDGER row 122, C-24]; [ARCH R-28].

---

## 3. Daylight-saving time

### A. Concept
Clock changes move one zone's sessions against another's and against the exchange's bar grid. [L1]

### B. Foundation
IANA rules [DOC]: US second Sunday of March to first Sunday of November (02:00 local); UK/EU last Sunday of March to
last Sunday of October (01:00 UTC); Japan none; Sydney first Sunday of October to first Sunday of April [E8 B.4].

### C. Mechanism
The US changes 2-3 weeks before the UK in March and one week after it in autumn, so for 3-4 weeks a year London is one
hour later in ET. Japan never changes, so Tokyo moves one hour in ET at each US change. [L1]

### D. Mathematics
A session boundary b is on the chart's grid iff (b − t0) mod Δ = 0. On CME bars anchored at 18:00 ET, an ET-fixed
boundary keeps its grid status all year; a home-zone London or Tokyo boundary changes status when its ET time moves.

### E. Data
**[S1-chk]**: IANA rules only (Python `zoneinfo`), no market data. E8 B.2 measured the consequences on NQ 2022-2025.

### F. Implementation
M12 re-runs the exactness test per day (F-23). A CME 4H chart in a mismatch week has no bar opening inside London
03:00-06:00 ET; the engine must flag rather than show an empty or shifted level [E8 D.4 items 2, 5].

### G. Reliability — results
**[S1-chk] Forward calendar.** Command (from the repository root):
`python3 -I apex/APEX_KNOWLEDGE_BASE/30_SESSION_RESEARCH/checks/dst_calendar.py`
(output: `checks/dst_calendar.out.txt`).

| Year | US changes | UK changes | Mismatch windows (US-DT/UK-ST) | Days US-DT/UK-DT · mismatch · US-ST/UK-ST |
|---|---|---|---|---|
| 2026 | 03-08, 11-01 | 03-29, 10-25 | 03-08..03-28 (21 days, 15 weekdays); 10-25..10-31 (7, 5) | 57.5% · 7.7% · 34.8% |
| 2027 | 03-14, 11-07 | 03-28, 10-31 | 03-14..03-27 (14, 10); 10-31..11-06 (7, 5) | 59.5% · 5.8% · 34.8% |
| 2028 | 03-12, 11-05 | 03-26, 10-29 | 03-12..03-25 (14, 10); 10-29..11-04 (7, 5) | 59.3% · 5.7% · 35.0% |

Sydney: off 2026-04-05, 2027-04-04, 2028-04-02; on 2026-10-04, 2027-10-03, 2028-10-01. The other mismatch kind (US
standard, UK daylight) never occurs. [L1]

Exactness of home-zone sessions on the CME grid (18:00 ET anchor):

| Session | Regime | ET window | 30m | 1h | 2h | 4h |
|---|---|---|---|---|---|---|
| London 07:00-10:00 | aligned | 02:00-05:00 | exact | exact | – | – |
| London | mismatch | 03:00-06:00 | exact | exact | – | **EMPTY** |
| Tokyo 09:00-13:00 | US-ST | 19:00-23:00 | exact | exact | – | – |
| Tokyo | US-DT | 20:00-00:00 | exact | exact | exact | – |
| NY AM 09:30-12:00 / NY PM 13:30-16:00 | all | unchanged | exact | – | – | – |

"–" = at least one boundary inside a bar (needs intrabars or is APPROX). [L1]

Reading: the check confirms E8's "2-3 weeks in March, 1 week around the turn of October/November" and "US standard
time is 34% of days", and shows that 2026 has the longest spring mismatch of the three years (3 weeks), because the US
changed on the earliest possible date (8 March) and the UK on the latest (29 March). E8's 54 mismatch trading days in
NQ's three years match about 15-20 per year. [L2]

Measured consequences [E8 B.2]: on crypto-style bars anchored at 00:00 UTC, 4H NY AM and NY PM are EMPTY on every US
daylight-time day and 4H "Asia [20, 24) ET" is wrong on all 257 US standard-time days; Tokyo [09, 13) JST = [00, 04)
UTC is exact all year. [L2]

### H. Failure
A level silently empty or one hour off in the mismatch weeks; DST computed from fixed offsets.

### I. Validation
VP X-DST (D1-D3), red-team test 10 (S30-S32: "home-zone sessions follow their own clocks across US and EU changes").

### J. APEX integration
M12 (F-23 per-day recomputation; APPROX flag) [LEDGER rows 122-123].

### K. Sources
IANA tz rules via Python `zoneinfo` [DOC]; [E8 B.2, B.4, D.4]; **[S1-chk]**; [VP X-DST, tests 9-10].

---

## 4. Session membership exactness and confirmation timing

### A. Concept
Which chart bars belong to a session, and when the session's high and low are final. [L1]

### B. Foundation
Pine's `time()` returns the bar's open time when the bar is in the session, else na (bar-open membership) [DOC; E8
B.2]. `request.security_lower_tf()` returns intrabar arrays, bounded by the plan's intrabar limit (100K
non-professional, 125K Expert, 200K Ultimate) [DOC, E8 B.2 item 3; not tested on the platform].

### C. Mechanism
A boundary inside a bar either omits the session's first minutes (start inside: on 1H, NY AM loses 09:30-09:59) or
contaminates the level with post-session prices and delays it (end inside). [L1]

### D. Mathematics
F-23: A1 is exact iff (S − t0) mod Δ = 0 and (E − t0) mod Δ = 0. Otherwise use A5 (the largest intrabar TF dividing
every boundary: 30 for :30 boundaries, 15 for OR15, 60 for whole-hour sessions) and flag EXACT; without intrabars flag
APPROX. The session H/L is final at the close of the chart bar containing E.

### E. Data
E8 B.2: NQ, ES, CL, 6E for H2a (268 cells, 57,113 instances); 9 datasets for the 1h/4h table.

### F. Implementation
M12 with R7 lower-TF arrays; per-day exactness cache [ARCH row 12; REG SES-02].

### G. Reliability — results [E8 H2a, H2b, B.2]
| Boundary class | Cells | Instances | A1 wrong (either extreme) |
|---|---|---|---|
| Both on the grid | 148 | 33,297 | 0.0% (by construction) |
| Start inside a bar | 52 | 9,925 | 81.1% |
| End inside a bar | 8 | 1,729 | 50.1% |
| Both inside | 60 | 12,162 | 94.6% |

- 1H NY AM wrong on 80.2% of 764 NQ days (wrong high 38.9%, low 43.2%); median error 130 ticks, 22.5% of the session
  range when wrong; 0.78-0.82 on the index futures, 0.46-0.71 on CL/GC/6E/6B. The study's 76% (60 days) replicates.
  [L2]
- Downstream: the "traded through within 24 h" verdict differs for 6.3% of 1h NY AM level sides and 14.0% of 4h NY AM;
  the 4h A1 level arrives a median 60-120 minutes late (max 180). [L2]
- Alternatives: "any overlap" cuts 1h NY AM error to 28.3% but makes OR15 wrong on 91.9%; "contained" and "midpoint"
  never beat A1; only A5 is exact everywhere. [L2]
- R10: the 0% cell confirms E8's code, not a market property; the transfer to TradingView rests on the bar-anchor
  assumption (E8 D.5), which the runtime test removes. [L2]

### H. Failure
Overlap, contained or midpoint rules; labelling a 4H session level "confirmed" before its bar closes; OR15/OR30 on
1H or higher without intrabars.

### I. Validation
VP red-team test 9 (S27-S29: "sessions final at the containing bar"); E8 D.4 cases 1, 4, 7.

### J. APEX integration
M12 (SES-02), INCLUDE-CORE [LEDGER rows 40, 123, 129].

### K. Sources
Pine v6 manual [DOC]; [E8 H2a, H2b, B.2, D.2-D.5, R10]; [study: ict_time §0 item 7]; [MATH F-23]; [REG SES-02];
[LEDGER rows 40, 123, 129].

---

## 5. Session, day and week levels as targets; the level hierarchy

### A. Concept
Whether Asia/London/NY highs and lows, PDH/PDL, PWH/PWL, opening ranges and overnight levels are reached more often
than their distance predicts, and whether "higher-timeframe" levels outrank session levels. [L5 as a hierarchy]

### B. Foundation
First-passage geometry: for two barriers at distances d_near and d_far, a driftless walk reaches the nearer first with
probability d_far/(d_near + d_far) (gambler's ruin) [EDU]. Mok, Lam & Li (2000, *Review of Quantitative Finance and
Accounting* 14(4), 381-397) cannot reject an intraday random walk for the time of the daily high/low in S&P 500
futures; Hang Seng (same paper) and FTSE-100/CAC-40 futures (Copeland, Lam & Jones 2004, *Journal of Futures Markets*
24(4), 337-357) show an excess of extremes at the open [PR, study-verified].

### C. Mechanism
A level is taken when price travels its distance in the time available; type adds nothing unless order flow treats
the level differently. [L4]

### D. Mathematics
E8 P1a: reach of each level type vs a distance/side/time/volatility-matched random level (H = 60, Holm over 33).
session_stats' day-bootstrap null: another day's whole path, rescaled by ADR, started at today's price at the same
clock time.

### E. Data
E8: NQ 5m/15m/1h 2022-12 → 2025-12 (412-102,503 events per cell), BTC; session_stats: 7 markets, replicated on EURUSD
2022-23 (238 days).

### F. Implementation
Session and calendar levels are pool sources (DOL T3-T5) with type weight 0; ranking uses distance, volatility and
time of day only.

### G. Reliability — results
- P1a: all 33 cells within −2.35 to +10.4 pp; 0 Holm-significant; 80% power needs about 6.5-8.7 pp per type on 5m/15m
  [E8 B.0]. [L2]
- P1b: PW − PD +5.2 / +9.0 [+1.3, +16.5] / +4.5 pp OOS but −6.1 / −6.4 / −1.0 IS; on CME 1h OOS the weekly level is
  reached 14 pp less often than the daily at equal distance [E8 B.0]. [L2]
- P1c: the nearer level wins 66-70% of races, within 2 pp of d_far/(d_near + d_far) at H = 60 [E8 B.0]. [L2]
- session_stats: PDH/PDL take rates, first-take session, HOD/LOD session, Asia/London raids, weekday of the weekly
  extreme and PWH/PWL take rates within about ±3 pp of the day-bootstrap null on 7 markets; EURUSD 2022-23 PDH 50.4%
  vs 52.5%, PDL 49.6% vs 50.7% [study: session_stats §0 item 1]. [L2]

### H. Failure
Tier weights (PW > PD > session); session affinity multipliers; stale labels (a registry entry keeping "PDH" after the
next day starts; session_stats §0 item 8).

### I. Validation
Done (E8 P1, session_stats). Per-type effects below about 5-8 pp are not excluded (E8 R10 power note).

### J. APEX integration
M12 → M04 as pool sources, weight 0 [LEDGER rows 40, 128; E8 D.1]. Distance units: KB12 §3.

### K. Sources
Mok, Lam & Li (2000); Copeland, Lam & Jones (2004) [PR, study-verified]; [E8 P1a-c, B.0, D.1]; [study: session_stats
§0, §2.1-§2.3]; [LEDGER rows 40, 128].

---

## 6. Session volatility and volume: the clock

### A. Concept
Volatility and volume follow a strong intraday and weekly pattern; most "session effects" are this pattern. [L2]

### B. Foundation
Andersen & Bollerslev (1997, *Journal of Empirical Finance*) on intraday periodicity; Ederington & Lee (1993,
*Journal of Finance*) on scheduled announcements driving time-of-day and day-of-week volatility in rates and FX
futures [PR, study-verified; details in KB12 §5].

### C. Mechanism
Opens, closes, releases, fixes and the overlap of regional trading hours concentrate order flow. [L4]

### D. Mathematics
The slot table (VOL-02): mean TR per 30-minute home-zone slot (60-minute on 1h) over the last 20 sessions, ≥ 5 required;
ratio TR/slotMean feeds the deseasonalised percentile (KB12 §5-§6). RVOL (VLM-02) uses the same slots for volume.

### E. Data
quant_pot (ES 5m variance by bucket); ict_time (6 CME futures, about 1.2 M level-windows, causal); E3 B.6; E4.

### F. Implementation
M09 slot table, M10 RVOL; the clock term is OFF in the probability level (A-8), and clause (e′) guards calibration by
session bucket instead.

### G. Reliability — results
- ES 5m variance at the 09:30 bucket is 4.7× the daily mean and 0.20× at 23:30 [study: ict_time §0 item 1, from
  quant_pot]. [L2]
- A clock-blind touch model is biased by hour: 07:00 −16 pp, 08:00 −17 pp, 11:00 +10, 16:00 +8, 21:00 +11; mean
  absolute bias 7.3 pp (5m, H = 30) and 8.4 pp (1H, H = 12); a robust clock cuts it to 2.1 pp but fails on GC 1H
  (−9.8%) [study: ict_time §0 items 1, 3]. [L2]
- E3 5m session ΔBrier +55.7×10⁻⁴ [+37.8, +71.4], Holm < 1e-4, the only E3 secondary effect that survives every R10
  correction (1h n.s.) [LEDGER row 125]. [L2]
- A clock must be at least hourly, half-hourly near 09:30 on index futures; a 3-hour clock leaves ±10 pp swings
  [E8 D.1 item 4]. [L2]
- Volume steps follow the home clocks (§2 G). [L2]

### H. Failure
Fixed session priors in place of a clock; a clock coarser than one hour.

### I. Validation
VP RT-7 (the clock in the level, on fresh windows only) decides whether the clock term enters the level (C-02).

### J. APEX integration
M09/M10 (VOL-02, VLM-02, VLM-04) as inputs; M21 clause (e′). Clock factor in the level: OFF [ARCH A-8] (§15 D3).

### K. Sources
Andersen & Bollerslev (1997); Ederington & Lee (1993) [PR, study-verified]; [study: ict_time §0, quant_pot]; [E3 B.6];
[E8 D.1]; [LEDGER rows 10, 125, C-02]; [ARCH A-8]; KB12 §5.

---

## 7. The US cash-open volatility window

### A. Concept
In the 20-minute windows starting 09:20-09:59 ET, index futures break the prior 60-minute range more often than a
clock-only null predicts. [L3 as a time-anchored variance effect]

### B. Foundation
Intraday reversals after large opening moves in S&P and Hang Seng futures (Fung, Mok & Lam 2000, *Journal of Banking &
Finance* 24(7), 1179-1201; Grant, Wolf & Yu 2005, *Journal of Banking & Finance* 29(5), 1311-1327) [PR,
study-verified]: the open is special, but neither paper gives a direction usable after costs.

### C. Mechanism
Unidentified. It is not variance arrival inside the window: a driftless Brownian exit probability depends only on the
integrated variance, which the null already uses [E8 D.3, R10]. [L4]

### D. Mathematics
Residual = observed break rate − rate predicted by an in-year (H3a) or causal prior-20-day (H3b) clock; day-clustered
SEs; Holm over 11 tests.

### E. Data
NQ 1m 2023-2025 (1,207-1,277 windows per year); holdout 2026-04; CL and GC 2026 (about 60 days).

### F. Implementation
SES-05: a Detailed-view note "open volatility window" 09:20-10:00 ET on index futures, no bias arrow.

### G. Reliability — results [E8 H3a-c, H3e]
- H3a: +13.8 [+11.9, +15.6], +10.6 [+8.4, +12.8], +14.3 [+12.5, +16.1] pp (2023, 2024, 2025); observed 0.876-0.924 vs
  0.770-0.781 expected. H3b (causal clock): +14.4, +10.7, +14.1 pp. [L2]
- Holdout 2026-04: +13.4 [+2.8, +24.0] (a replication; its clock and null are fitted on that data). [L2]
- 40-55% of the published size is a near-side-only specification artefact; +6 to +8 pp remains under an exact
  two-barrier null. [L2]
- H3c: 20-minute variance ratio at 09:30/09:40 vs rest of RTH ≈ 1 (+0.05, −0.04, +0.17; Holm 0.12): no directional
  "drive". [L2]
- CL 09:00: +7.7 [+1.1, +14.3] pp (Holm 0.11); GC 08:20: +7.2 [−0.9, +15.3] (Holm 0.25): inconclusive. [L2]
- ict_time's first pass attributed a 09:50-10:10 "macro" excess to 10:00 data; it is the tail of the cash open (ES
  +12.5, NQ +12.9 pp; GC −0.5, CL −5.9) [study: ict_time §0 items 2, 6]. [L2]

### H. Failure
Showing a bias arrow; transferring it to CL/GC or to non-index products.

### I. Validation
Done; mechanism open (§17 Q2).

### J. APEX integration
M12 → M25 (SES-05), CONTEXT-ONLY [LEDGER row 126]; CL/GC analogues EXCLUDE [row 127].

### K. Sources
Fung, Mok & Lam (2000); Grant, Wolf & Yu (2005) [PR, study-verified]; [E8 H3a-c, H3e, D.3, R10]; [study: ict_time
§0]; [REG SES-05]; [LEDGER rows 126-127].

---

## 8. Day-level statistics: ADR as a unit, day-end hazard, weekday extremes, after-break residuals

### A. Concept
Statistics practitioners attach to the trading day: "ADR exhaustion", the chance a level is taken "today", the
weekday of the weekly high/low, what happens after the first break of a session range. [L5 as practitioner rules]

### B. Foundation
For Brownian motion the expected daily range is √(8/π)·σ_day ≈ 1.596·σ_day [EDU]; the arcsine law makes extremes
cluster at the ends of an interval [EDU].

### C. Mechanism
Brownian motion plus stochastic volatility reproduces the ADR profile; time remaining sets the hazard of an untaken
level. [L4]

### D. Mathematics
σ_day ≈ ADR/1.55; P(taken by day end) falls with the time left; weekly extreme shares follow the arcsine distribution.

### E. Data
session_stats: 7-8 markets (index futures, CL, EURUSD, BTC), EURUSD 2022-23 out of period.

### F. Implementation
None in v1 beyond ADR as a possible unit (the engine's unit is ATR14; KB12 §3).

### G. Reliability — results [study: session_stats §0, ict_time §0 item 4]
- "ADR exhaustion" is false: a day that has used ≥ 1 ADR extends 4-10 pp more than an ADR-scaled null (logistic
  coefficient on log(range used) +0.22 indices, +0.23 BTC, +0.10 CL; EURUSD neutral). A constant-volatility Brownian
  day gives P(range ≥ 1 ADR) = 43.7%; with lognormal day volatility 42.5%, against 38.5-45.8% real. [L2]
- σ_day ≈ ADR/1.55 (1.53-1.57 measured; theory 1.596). [L2]
- Day-end hazard for an untaken PDH/PDL 0.2-0.35 ADR away, by the session in which the forecast is made (Asia,
  London, NY AM, NY PM): 64 / 57 / 47 / 19% (index futures); 62 / 57 / 47 / 7% (EURUSD). [L2]
- Distance units depend on the chart: `maxATR` = 10 ATR is 0.16-0.20 ADR on 1m, 0.41-0.50 on 5m, 0.79-0.90 on 15m,
  1.67-1.86 on 1h. [L2]
- Multiplying the trailing σ by a "today factor" worsens Brier everywhere (+2.2% to +4.9%; 5m index +4.6%). [L2]
- Weekly extremes by weekday: 29.5 / 14.1 / 12.8 / 14.1 / 29.5% (Mon-Fri), the arcsine baseline; "red first hour →
  red day" (66.2%) is overlap arithmetic. [L2]
- After the first break of a range, the other side: Asia +4.2 pp (z 2.0), London +1.7, NY AM −2.5, overnight 0.0, PD
  −0.5 (day-clustered); PD and London flip sign on EURUSD 2022-23. [L2]

### H. Failure
ADR caps; "today" probabilities from a fixed H-bar horizon; sibling or after-break multipliers.

### I. Validation
Done (two researchers, out-of-period replication).

### J. APEX integration
Not used in v1, because none of these statistics changes a reach probability beyond distance and the clock; a
day-end "Today %" readout (SESS-1) is not in ARCH v1 (§17 Q4).

### K. Sources
[study: session_stats §0, §1.6-§1.8, §2.4-§2.15; ict_time §0 item 4].

---

## 9. Opening ranges, the overnight session and opens

### A. Concept
OR15/OR30 (first 15/30 minutes of the cash session), the overnight high/low (ON: [18:00 ET previous day, key open)),
the midnight open and session opens as reference prices. [L1 as levels; L5 as magnets]

### B. Foundation
Crabel (1990) opening-range breakout and "stretch" [PH; book, definition verified by session_stats, no numbers
retrieved].

### C. Mechanism
An opening range is the first sample of the day's volatility; its edges are ordinary pool levels. [L4]

### D. Mathematics
OR15/OR30 high and low from ≤ 15m data only; key opens: index futures 09:30 ET, CL 09:00, GC 08:20 [E8 B.4]. Crabel
stretch ≈ the counter-move from the open, median 0.17-0.22 ADR [study: session_stats §2.10].

### E. Data
E8 (P1a types OR15/OR30/ON); E16 EX_ORB; ict_time (midnight open, 1,412 instrument-days).

### F. Implementation
SES-06 OR15/OR30 OFF, pool source when ≤ 15m data exist; on a 1H chart OR15/OR30 are empty with bar-open membership
(E8 B.2 table).

### G. Reliability — results
- OR and ON level types: inside P1a's 0/33 [E8]. [L2]
- EX_ORB: no edge after costs [LEDGER row 41]; ORB direction is a coin flip in recent index data; contraction does not
  predict expansion [study: session_stats §2.10]. [L2]
- Midnight open vs neighbouring hourly opens at equal distance: +0.3 ± 1.1 pp [study: ict_time §0 item 8]. [L2]

### H. Failure
OR levels on 1H+ without intrabars; "midnight open" as a target.

### I. Validation
Done.

### J. APEX integration
M12 (SES-06) OPTIONAL-OFF; midnight and session opens display-only OPTIONAL-OFF [LEDGER rows 41, 51] (§15 D4).

### K. Sources
Crabel (1990) [PH]; [E8 B.4, P1a]; [E16 EX_ORB]; [study: session_stats §1.9, §2.10; ict_time §0 item 8]; [LEDGER rows
41, 51].

---

## 10. Killzones, macros, Silver Bullet and Power of 3 (engine consequences)

KB08 §8 holds the ICT time definitions and tests. The session-engine consequences:

| Claim | Measured | Engine rule |
|---|---|---|
| Killzone affinity (levels in a killzone are stronger) | session take rates within ±3 pp of the null; macro windows +0.6 ± 0.5 pp (61k windows) | affinity and off-killzone hysteresis ×2: EXCLUDE (row 124) |
| Killzone label | on 2H/4H the label is arbitrary (the busiest 10:00-14:00 4H bar classed off-killzone) | HUD label only on ≤ 1H: OPTIONAL-OFF (row 124) |
| Silver Bullet hours | +0.2 ± 0.6 pp | EXCLUDE (row 88) |
| Power of 3 / AMD (Taylor 2026, arXiv:2610.35887, NQ 2022-2026, 484 days) | bullish call 46.9%, bearish 39.9%; the daily trend explains it | EXCLUDE (row 88) |
| WM/R window on CME futures | −1.1 ± 2.2 pp | none (a real FX flow event, KB24) |
| Pre-FOMC drift | weaker since 2016; flat 2021-25 overnight | none |

[L2 for the measurements; L5 for the claims] [study: ict_time §0 items 4-8; LEDGER rows 88, 124; ARCH §18 "Killzone
affinity and logic → descriptive open volatility window note (Detailed)"; ARCH §17 removed inputs: killzones]. Taylor (2026) is a preprint [PRE, study-verified].

---

## 11. Breaks, gaps, holidays, thin hours and session costs

### A. Concept
Scheduled closures (CME daily halt 17:00-18:00 ET, weekend Friday 17:00 → Sunday 18:00 ET, RTH-only overnights),
unscheduled closures (holidays, early closes), the thin hour around the halt, and how cost per unit of movement
varies by session. [L1]

### B. Foundation
Exchange calendars [DOC: CME, via KB23 §8]; cost-to-movement as the tradeability measure (E12).

### C. Mechanism
A position held across a break can open beyond its stop; thin sessions have smaller moves for the same spread. [L1]

### D. Mathematics
F-24: a break [B_s, B_e) belongs to a plan iff B_e ≥ the decision bar's `time_close` and B_s < the horizon end; bar
offset in trading time k_b = max(0, ⌈(T_b − T_e − D_b)/Δ⌉). Gap risk g_j = P_thr,j·E[excess_j]: daily halt 0.02 R,
weekend or holiday 0.225 R, RTH-only overnight 0.33 R [ARCH §11; E12 C5]. THIN_WINDOW: decision bar open in 16:00-18:00
ET on CME symbols → cost multiplier 1.5 [REG SES-03].

### E. Data
E12: NQ/ES/YM/RTY (and micros), CL, BTC; 1m-1h; 2023-2026; asset_specific (ES/NQ 1H gap-throughs).

### F. Implementation
M12 (SES-03, SES-04) → M22 (CRR′, L_real). Holidays and early closes are not predicted in v1; an unlisted closure
shows no gap risk in advance and is flagged afterwards (ARCH R-60; F-24). Short days are normal days with fewer bars
(coverage ≥ 60% rule; no partial-day PD shown as complete) [E8 B.4; LEDGER row 130].

### G. Reliability — results
- CMR_MFE by ET session (H = 12, constant spread): Asia / NY AM = 3.55 (NQ 5m), 2.63 (ES 5m), 3.17 (RTY 5m); 1h about
  1.2-1.3. Real thin-session spreads are wider, so Asia and THIN are understated [E12 B1 T1c]. [L2]
- Weekend: a structural 1h stop opened beyond the stop on 13-16% of positions (E-minis 2025-26; NQ 2023-25: 3.7%);
  per weekend, one side was gapped through on 24-30% in 2025-26 but on 1 of 101 NQ weekends in 2023-24, so the rate is
  regime-dependent. Daily halt 0-1.6%; ordinary bars ≈ 0 [E12 B0, B4, R10]. [L2]
- FOMC/NFP: a 5m structural stop hit within 30 minutes on 69% / 68% of those days (controls 28% / 45%), median breach
  overshoot 1.3-1.6R [E12 B4]. [L2]
- ES/NQ 1H: 10% of PD-level takes are gap-throughs at the session open; 38% on Sunday opens (weekday 18:00 opens about
  3%); CL 9% / 23% [study: asset_specific §0]. [L2]
- FOMC 14:00 bar: GC 4.9× normal, ES 2.7×, CL 1.3× (n = 8) [study: asset_specific §0]. [L2]
- F-24 boundary case: the exclusive rule left 60 of 720 NQ 5m bars unflagged (the halt after the 16:55 bar); the
  inclusive rule fixes it [MATH F-24; E12 R10.4c]. [L2]

### H. Failure
Unlisted holidays (Good Friday 2026: CL closed 3 days, KB28 §2); applying THIN to non-CME symbols (BTC 13.75 bp, E12
R10 pass 2).

### I. Validation
VP red-team tests 9 and 11 (S27-S29, S13); VP-D7 (break-crossing positions).

### J. APEX integration
M12 (SES-03, SES-04) → M22, INCLUDE-CORE; event windows via M14 (KB29 §5).

### K. Sources
[E12 B0, B1 T1c, B4, C5, R10]; [study: asset_specific §0]; [MATH F-24]; [ARCH §11, R-26, R-60, R-66]; [REG SES-03,
SES-04]; [LEDGER rows 130, 209]; [VP tests 9, 11]; KB23 §8; KB12 §9.

---

## 12. Session-conditioned setups and regime cells

E16 tested every setup (59 setup × TF cells) by session, volatility regime and trend regime: 605 cells with n ≥ 30 in
both splits. 7.9% were significant in development and 9.4% on test against 5% nominal (the cells overlap); 5 were
significant in both splits with the same sign, against about 0.8 expected, and all 5 are **negative** edges,
including TC_RETEST 1h in the Asia session (−0.150 / −0.363 R) [E16 B.10]. E9 B5 found no session in which a momentum
factor has a reliable sign [E9 D2]. Engine consequence: no session-specific setup or weight; session-conditioned
filters are not built (no setup qualifies, KB10). [L2]

---

## 13. Asset-class templates

| Field | CME futures | FX | Crypto (24/7) | Equities |
|---|---|---|---|---|
| Trading day | 18:00-17:00 ET (ET date of t + 6 h) | spot: 17:00 New York rollover; CME FX futures as CME | UTC date | exchange date, 09:30-16:00 exchange zone |
| Sessions | Asia (Tokyo), London (London), NY AM/PM (New York) | conventional Sydney/Tokyo/London/NY hours, not measured | optional overlays only | RTH |
| Key open | indices 09:30, CL 09:00, GC 08:20 ET | optional 08:00 London | optional 00:00 UTC | 09:30 |
| ON window | [18:00 ET previous day, key open) | [17:00 NY, 08:00 London) if wanted | not defined | gap only |
| Measured? | yes (E8) | 6E/6B 29 days only | BTC 1h | no data |

[E8 B.4, D.5] [L1 definitions; the FX and equity rows are conventional, not measured]. CME crypto futures (BTC, MBT,
ETH, …) trade 24/7 since Friday 2026-05-29 with a weekly maintenance window of at least 2 hours [study:
asset_specific §0, B-corrected date]; their template therefore moves from the CME 18:00-17:00 day to a 24/7 day, which
changes the break calendar for those symbols (§17 Q5). Weekday × hour clocks on 24/7 symbols need 7-day buckets
[study: asset_specific ASSET-9]. KB27 §5 covers crypto time; KB24 the FX day.

---

## 14. What the session evidence does not cover

- Spot FX and equities: no intraday data; the templates are conventional.
- One long sample for level types (NQ, 767 days); CME 2026 1m sets are 62-63 days per symbol.
- TradingView's CME 4H bar anchor (assumed 18:00 ET) is unverifiable offline; the runtime exactness test removes the
  dependence [E8 D.5].
- Intrabar limits come from the documentation mirror, not a platform test.

---

## 15. Definition differences (which governs)

| # | Topic | This folder's sources say | ARCH / MATH / REG / LEDGER say | Governs |
|---|---|---|---|---|
| D1 | Session definitions | v2: Asia 20:00-00:00, London 02:00-05:00, NY AM 09:30-12:00 ET. E3 analysis buckets: ASIA 18-02, LON 02-08, NY 08-18 ET. E12 cost buckets: ASIA [18, 02), LONDON [02, 08), NY_AM [08, 12), NY_PM [12, 16), THIN [16, 18) ET | Home-zone templates (E8 D.2): Asia 09:00-13:00 Tokyo, London 07:00-10:00 London, NY AM/PM New York; bucket for (e′) {Asia, London, NY, other}; THIN 16:00-18:00 ET (SES-03) | ARCH (C-24). E3 and E12 buckets remain the analysis definitions of those experiments; their numbers are not on the engine's sessions |
| D2 | "London open" | v2 and the ICT killzone convention: a window fixed at 02:00 ET | 08:00 London (E8 D.3), i.e. 03:00 ET in mismatch weeks | ARCH/E8 |
| D3 | Time-of-day clock in the probability level | LEDGER row 125 / C-02: CONTEXT-ONLY → CORE-provisional for the level; ict_time TIME-2/TIME-3 | A-8: OFF; clause (e′) guards calibration by session bucket; RT-7 decides on fresh data | ARCH (KB12 D2) |
| D4 | Session opens as anchors | ict_time §0 item 8: "Session Opens" stay on by default (feature-spec confluence anchor) | LEDGER row 51: OPTIONAL-OFF, display only, zero weight | ARCH/LEDGER |
| D5 | Killzones | atlas/ICT: killzone windows with affinity | removed; descriptive "open volatility window" note (ARCH §18); HUD label ≤ 1H OPTIONAL-OFF | ARCH |
| D6 | Day-end probabilities | session_stats SESS-1: "Today %" with a clock × day-state variance | not in v1 (fixed H-bar horizons, M17/M20) | ARCH |
| D7 | Exchange holidays | E8 B.4: the trading days in the data define "next day" (offline) | F-24 / R-60: not predicted in v1; flagged afterwards | ARCH for the live engine; E8's rule is for the offline harness |

---

## 16. Red-team notes

- [S1-chk] uses calendar weekdays and ignores exchange holidays; the per-year mismatch trading-day counts are upper
  bounds by at most one day (e.g. a holiday inside a mismatch window).
- E8's level-type nulls are powered for 5-8 pp effects; smaller type effects are not excluded.
- The weekend gap-through rate changed from 1 in 101 (2023-24) to 24-30% (2025-26): any fixed default for g_weekend
  is regime-dependent (E12 R10).
- The cash-open residual's +6 to +8 pp under the exact null has no identified mechanism; it is shown as a volatility
  note, which needs no mechanism.

---

## 17. Open questions

1. Does the clock in the probability level pass RT-7 on fresh windows (C-02 vs A-8)?
2. What produces the cash-open residual left under the exact two-barrier null?
3. Do the FX and equity templates hold when measured (no data yet)?
4. Should a day-end "Today %" readout (session_stats SESS-1) be added after v1? It is the one session proposal whose
   design was tested against Brier.
5. CME crypto futures went 24/7 on 2026-05-29: the template, break calendar and slot tables for MBT/MET need the new
   week structure; no data after 2026-04-15 are in the lab.
6. Is the 2025-26 weekend gap-through rate a regime or a trend?

---

## 18. Sources

**Peer-reviewed** (status as recorded by the citing document; the Phase 3b review search-verified the bibliographic
records of the first four items and of Taylor (2026) below):
- Mok, D. M. Y., Lam, K. & Li, W. (2000). Using daily high/low time to test for intraday random walk in two index
  futures markets. *Review of Quantitative Finance and Accounting* 14(4), 381-397. [PR, study-verified]
- Copeland, L., Lam, K. & Jones, S. (2004). The index futures markets: is screen trading more efficient? *Journal of
  Futures Markets* 24(4), 337-357. [PR, study-verified]
- Fung, A. K.-W., Mok, D. M. Y. & Lam, K. (2000). Intraday price reversals for index futures in the US and Hong Kong.
  *Journal of Banking & Finance* 24(7), 1179-1201. [PR, study-verified]
- Grant, J. L., Wolf, A. & Yu, S. (2005). Intraday price reversals in the US stock index futures market: a 15-year
  study. *Journal of Banking & Finance* 29(5), 1311-1327. [PR, study-verified]
- Andersen, T. G. & Bollerslev, T. (1997). Intraday periodicity and volatility persistence in financial markets.
  *Journal of Empirical Finance* 4. [PR, study-verified; see KB12 §15]
- Ederington, L. H. & Lee, J. H. (1993). How markets process information: news releases and volatility. *Journal of
  Finance* 48(4). [PR, study-verified; see KB12 §15]

**Preprints:** Taylor (2026), arXiv:2610.35887 (Power of 3 test on NQ) [PRE, study-verified via ict_time].

**Practitioner:** Crabel, T. (1990), *Day Trading with Short Term Price Patterns and Opening Range Breakout* [PH; no
numbers retrieved]; ICT killzones, macros, Silver Bullet, Power of 3 [PH].

**Official documentation:** IANA time-zone database rules (via Python `zoneinfo`, used by **[S1-chk]**); Pine Script
v6 manual (Sessions, Time, `time()`, `timestamp()`, `request.security_lower_tf()`, intrabar limits) [DOC, via E8's
docs-mirror reading]; CME trading hours (via KB23 §8 and asset_specific).

**Project sources:** E3 B.6; E4 (slot deseasonaliser); E8 (A-D, R10); E9 D2; E12 (B0, B1 T1c, B4, C5, R10); E16 B.10;
lenses session_stats, ict_time, asset_specific, quant_pot; ARCH (§0, §3.1 rows 12/14, §11, §17, §18, A-8, R-26, R-28, R-60,
R-66); MATH (F-23, F-24, F-25); REG (SES-01-06, VOL-02, VLM-02-04); LEDGER (rows 10, 40, 41, 51, 88, 122-130, 209,
C-02, C-24); VP (X-DST, RT-7, VP-D7, red-team tests 9-11); DOL_V2_MIGRATION M019.

**This document's check:** `checks/dst_calendar.py` → `checks/dst_calendar.out.txt` **[S1-chk]**.
