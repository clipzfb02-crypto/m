# E8 · Session and time liquidity (R4a market mechanics / sessions)

Key: `E8_session_time`. Code: `apex/validation/python/experiments/E8_session_time/` (outputs in `out/`, git-ignored).
Python: `$SP/apexvenv` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1), where `$SP` is the session scratchpad.
Statistics: `apex/validation/python/apexstats.py` (Wilson, moving-block bootstrap, Holm, BH). `apexdata.py` does not
exist, so `e8data.py` reuses the E2/E15 loaders (roll list, guard v2, Panama) and adds 1-minute loaders.

Status: Part A (pre-registration) was written on 2026-11-29 BEFORE any outcome of this experiment was computed. Only
data QC (timezones, gaps, defects) had been run. The SHA-256 of Part A and a UTC timestamp are stored in
`out/prereg.sha256` before the first outcome run. Results go in Part B, deviations in Part C.

Resume note: the interrupted earlier attempt left no files at the E8 output paths (checked: no report, no code
folder, no journal output). This is therefore a fresh run.

Completion (2026-11-30): two further resumed sessions ran and verified Parts 1-3 after usage-limit interruptions (C.1).
They wrote Part B (results), Part C (deviations and post-hoc checks) and Part D (recommendations, limitations,
reproduction). The headline and verdict table are in B.0.

R10 red-team verification (2026-12-03): CONFIRMED WITH CORRECTIONS. No verdict changes. The corrections are marked
"R10" in Parts B-D, and the evidence is in the last section.

---

## Part A · Pre-registration (frozen before outcomes)

### A.0 What the study and earlier experiments already found (this experiment extends, it does not repeat)

- **E3 (H1, H6).** Level kind (SES/PD/PW/FVG vs swing), age, freshness and touches add nothing out of sample beyond a
  distance-matched random level. The hierarchy session < day < week is not supported. On 5m, PD/PW are reached LESS
  than distance implies, session levels slightly more. The only robust intraday factor is the time-of-day clock.
  E3 used coarse sessions (ASIA [18,02), LON [02,08), NY [08,18) ET), bar-open membership, and an unstratified
  random-level surface.
- **Study ict_time §1.17 / B2 `macro_attr2.py`.** US cash-open drive: 20-minute windows starting 09:20-09:59 ET break
  the prior 60-minute range +10.7 to +14.8 pp more often than an in-sample "known variance" clock predicts
  (ES/NQ/YM/RTY, 1-min, 2026-01-20 .. 04-15, 60 days). CL +1.3, GC +5.7 pp (n.s.). One sample only.
- **Study `sess_bug.py`.** On a 1H chart with bar-open membership, the NY AM 09:30-12:00 range misses the true high or
  low on 76% of days (60 days, 6 symbols).
- **Not yet tested anywhere:** PMH/PML; Asia vs London vs NY separately; opening range 15/30; overnight high/low; a
  typed "nearest pair reached first" race; session membership error across TFs, sessions, anchors and DST regimes;
  the drive on more than one 3-month sample; key-open analogues for CL/GC with a repaired GC series.

### A.1 Data (QC only before freezing: `out/qc_data.txt`)

| Id | Source | Clock (verified) | Span | Use |
|---|---|---|---|---|
| NQL | `i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv` (back-adjusted NQ 1m) | ET bar-close, shifted -1 min | 2022-12-26 .. 2025-12-11, 767 trading days | Parts 1-3 (primary) |
| CME1m | `amt_data/cme/{ES,NQ,YM,RTY,CL}/*_1min_*.csv` | UTC bar-open | 2026-01-20 .. 04-15, 62-63 days | Parts 1-3 (replication) |
| GC1m-R | `amt_data/cme/GC/GC_1min_*.csv`, repaired (A.1.1) | UTC bar-open | same | Parts 2-3 |
| FX1m | `smt_data/cme/{6E,6B}/*_1min_*.csv` | UTC bar-open | 2026-03-08 .. 04-15, 29 days | Parts 2-4 (DST) |
| CME1h | `amt_data/cme/{ES,NQ,YM,RTY,CL}/*_1h_*.csv` via the E15 loader | UTC bar-open | 2025-03 (CL 2025-06) .. 2026-04 | Part 1 (1h native) |
| BTC1h | `classic_tools/btc_1h.csv` | UTC bar-open | 2016-01 .. 2025-01 | Part 1 (1h native) |
| EXT | `github s-k-28/nq-es-trader-5k-payout` data: MES 1m, MGC 1m; `i2/.../mnq_2026_1min.csv` | UTC bar-open | to 2026-05-01/04 | Part 3 fresh holdout (days >= 2026-04-16) and a GC cross-check |

- **GC 1h is EXCLUDED** (128 open gaps > 4 ATR, 67 jump-and-back: two contract months interleaved).
- **A.1.1 GC 1m repair (evidence-based).** Paired-gap rule (`e8data.gc_repair`): an open gap > 4 x the causal local
  median bar range is paired with the next opposite gap of matching size (within 35%) inside 180 bars; the bars in
  between are the other contract month and are dropped. The 196 paired gaps are a constant contract spread (median
  35.3, IQR 34.8-36.0 points). 1,201 bars (1.78%) are dropped (median volume 10 vs 66 kept). Jump-and-back defects fall
  from 104 to 2 and gaps > 4 ATR from 220 to 28 (ES: 15/0, CL: 16/1, RTY: 36/13). GC results are still labelled
  "repaired data" and cross-checked against MGC 1m where the periods overlap.
- CME 1m index roll (2026-03-15 22:00 UTC) is Panama-adjusted, marked bad and starts a new segment. Jump guard: open
  gap > 8 robust sigma at a continuous step marks the bar bad. CME 1h: E15 guard v2 + Panama (indices), jump guard (CL).
- Trading day (CME, FX): Globex day starting 18:00 ET (`tday` = ET date of ts + 6 h). BTC: UTC date. Week: Monday-
  keyed ISO week of the trading day (BTC: Monday 00:00 UTC). Month: calendar month of the trading day.

### A.2 Part 1 · Level reach and the level-type hierarchy

**Level types** (each side: highs = buy-side above price, lows = sell-side below). ET clock unless stated. From 1m
data the membership is exact (minute open in [start, end)); on native 1h data it is bar-open membership, exactly as a
1H chart computes it. `avail` = window end (the time at which the level is known).

| Type | Window | Eligible (life) |
|---|---|---|
| PD | prior trading day | during the next trading day |
| PW | prior trading week | during the next week |
| PM | prior calendar month | during the next month |
| ASIA | [20:00, 24:00) | from avail to the end of the next trading day |
| LON | [02:00, 05:00) | same |
| NYAM | [09:30, 12:00) | same |
| NYPM | [13:30, 16:00) | same |
| OR15 / OR30 | [RTH open, +15 / +30 min); RTH open = 09:30 indices, 09:00 CL (1m data only) | same |
| ON | [18:00 previous day, RTH open) (CME only) | same |
| SW | confirmed pivot, 5 bars each side (strict), on the decision TF; avail = pivot + 5 bars | 500 decision bars |

BTC 1h uses PD/PW/PM on UTC days/weeks/months, ASIA/LON/NYAM/NYPM on the ET clock, and SW (no ON/OR).
An instance needs >= 60% minute coverage of its window (1m data). A level is **live** at decision bar t if
avail <= close time of t, it is within its life, and it has not been traded through (strict: high > level for highs,
low < level for lows) on any base bar (1m, or 1h for native data) after avail up to the close of t.

**Decision bars and outcome.** Decision TFs 5m, 15m, 1h built from 1m (bars aligned to 18:00 ET), plus native 1h.
Sampling: every 3rd bar on 5m, every bar on 15m and 1h. A live level with distance d = |level - close_t| / ATR14_t in
[0.25, 6.0] (Wilder ATR of the decision TF) is an event. Outcome y = strict trade-through on decision-TF bars
t+1..t+H. **H = 60 bars (primary), H = 12 (secondary).** Windows may not cross a segment boundary or contain a bad bar.

**Baseline (pre-registered): a distance-, side-, time-of-day- and volatility-matched random level.** For each dataset
x TF x H, from IS bars only: the forward maximum up-excursion u_s = (max high_{s+1..s+H} - close_s) / ATR_s and the
down-excursion likewise. Strata: 8 three-hour ET blocks of the decision bar's open time x terciles of
lvr = ln(ATR14/ATR100) (IS cut points). p0(event) = share of IS bars in the event's stratum whose same-side
excursion exceeds the event's d (strict). Edge = y - p0.

**Race ("reached first among the nearest pair").** At each decision bar with a live level on both sides (d in
[0.25, 6]), take the nearest live level above (any type) and the nearest below. Outcome: which is traded through first
within H (ties on one bar and unresolved cases are reported, then excluded). Baseline: a race surface from IS bars,
P(up first | resolved; d_up, d_dn) on a log-distance grid (0.25..6 ATR, 11 nodes per side, bilinear interpolation),
stratified by the 8 ET blocks. Statistics: (i) "nearer first" rate vs the surface; (ii) the typed first-reach edge
of type T = mean of (y_up - p_up) over races where T is the upper level, pooled with the mirror (y_dn - p_dn) where T
is the lower level.

**Split.** Chronological per dataset: IS = first 60% of trading days, OOS = rest. Purge: IS events whose outcome
window reaches the OOS start are dropped. Embargo: the first ceil(H in days) + 1 OOS days are dropped. Baselines are
fitted on IS only. IS and OOS are reported separately.

**CIs and tests.** Moving-block bootstrap over trading days (2,000 reps, seed 0; block = ceil(H in days) + 1
days), resampling per-day sums (pooled CME datasets share days and are resampled jointly). p-values: two-sided normal
approximation with the bootstrap SE. Wilson CIs for raw rates.

**Pre-registered hypotheses and pass rules.**
- **P1a (type information).** For type T, the OOS edge on NQL is non-zero: Holm-adjusted p < 0.05 within the primary
  family (11 types x 3 TFs x H = 60 = 33 tests), with the IS edge of the same sign, and the same sign with CI excluding
  0 on at least 2 of 3 TFs. Replication requirement: the same sign in the pooled CME1m OOS edge (5m).
- **P1b (hierarchy at equal distance).** PW - PD > 0 AND PD - SES > 0 (SES = pooled ASIA/LON/NYAM/NYPM), each with the
  OOS paired-bootstrap CI excluding 0 on NQL at >= 2 of 3 TFs. PM - PW is secondary (few months).
- **P1c (race).** "Nearer first" edge vs the race surface with OOS CI excluding 0 on NQL at >= 2 of 3 TFs; typed
  first-reach edges: Holm within 11 types x 3 TFs.
- Expectation from E3 (stated in advance): P1a/P1b mostly null.

### A.3 Part 2 · Session membership correctness and DST

**Truth** = 1-minute bars whose open lies in [start, end) in the session's defining time zone (exact to the minute).
**Sessions:** ASIA_ET [20:00, 24:00) ET; LON_ET [02:00, 05:00) ET; NYAM [09:30, 12:00) ET; NYPM [13:30, 16:00) ET;
RTH [09:30, 16:00) ET; OR15 [09:30, 09:45); OR30 [09:30, 10:00); home-anchored variants LON_UK [07:00, 10:00)
Europe/London (= LON_ET when US/UK clocks are aligned) and TOKYO [09:00, 13:00) Asia/Tokyo (= ASIA_ET under US
daylight time).
**TFs:** 1m, 5m, 15m, 1h, 4h. Bar alignment 'et18' (CME: bars anchored at 18:00 ET; 4h = 18/22/02/06/10/14 ET) and,
for 1h/4h, 'utc0' (crypto-style, anchored at 00:00 UTC).
**Algorithms:** A1 bar-open (Pine `time()` default: bar in session iff its open is in [start, end)); A2 overlap (any
part of the bar in the session); A3 contained (the whole bar in the session); A4 midpoint; A5 lower-TF exact (intrabars
at the largest resolution dividing the boundaries, filtered by intrabar open; Pine `request.security_lower_tf`).
**Metrics** per dataset x session x TF x alignment x algorithm: share of instances with a wrong high, wrong low, either;
median |error| in ticks and mean |error| / true session range when wrong; contamination (extreme from outside the
session) vs omission (true extreme missed); empty sessions; availability lag = close of the last included bar minus
the true end (minutes); downstream disagreement = share of instances where "traded through within 24 h after the
session end" differs between the approximate and the true level.
**DST classes** (per instance date): aligned (US and UK both standard or both summer) vs mismatch (US daylight, UK
standard: 2nd Sun Mar .. last Sun Mar; last Sun Oct .. 1st Sun Nov).
**Pre-registered hypotheses.**
- **H2a (mechanics).** A1 is exact (0 errors) whenever the TF and alignment put a bar boundary on both session
  boundaries; otherwise errors > 0.
- **H2b (replication of the study at scale).** NYAM on 1h with A1: either extreme wrong on > 50% of NQL instances.
- **H2c (where the market's clock is).** London-open activity is anchored to London time: the normalised-volume step
  at 04:00 ET minus the step at 03:00 ET is larger in mismatch weeks than in aligned weeks (NQL; CI excluding 0 by
  day-block bootstrap). Tokyo-open activity is anchored to Tokyo time: the step at 20:00 ET minus the step at 19:00 ET
  is larger under US daylight time than under US standard time. Step(T) = mean normalised volume in [T, T+15 min)
  divided by that in [T-15, T). Normalised volume = 1-min volume / the trading day's mean. Secondary check: 6E/6B
  WM/R 4pm London fix at 11:00 ET (aligned) vs 12:00 ET (mismatch).
- **H2d (definition error).** Share of mismatch-week instances where LON_ET and LON_UK have a different high or low,
  and of US-standard-time instances where ASIA_ET and TOKYO differ (quantified; no threshold).

### A.4 Part 3 · The US cash-open drive and key-open analogues

**Unit (identical to the study's `macro_attr.py`).** 20-minute windows starting every 5 minutes from 01:00 to 15:55
ET; pool = high and low of the preceding 60 minutes; window open strictly inside the pool; >= 50 1m bars in the
pre-window, >= 16 in the window, >= 900 bars that ET date. y = the window trades through the pool high or low.
z = distance to the nearer side / sqrt(V), V = same-day Parkinson level x in-sample minute clock (as in the study).
Logistic of y on (1, z, z^2, sqrt z, ln(z + 0.05)) + symbol dummies, fitted on all windows. Residual = y - p.
Day-cluster SE.
- **H3a (direct replication on fresh data).** Mean residual of 09:20-09:40 starts > 0 with the 95% CI excluding 0, in
  EACH NQL calendar year 2023, 2024, 2025 (clock and logistic fitted within the year). Also reported: the original
  2026 CME sample with my loader, and the fresh EXT holdout (MNQ, MES, days >= 2026-04-16).
- **H3b (stricter, causal null).** Clock = mean normalised Parkinson variance by minute over the PRIOR 20 trading days;
  level = realised Parkinson variance over the 120 minutes before the window divided by the clock over those minutes;
  logistic fitted on windows starting outside 08:50-10:30. Pass: residual of 09:20-09:40 starts > 0 with CI excluding 0
  in each NQL year.
- **H3c (mechanism, model-free).** Variance ratio VR = sum over days of (20-min close-to-close log return)^2 / sum of
  the 20 one-minute squared log returns. Pass: VR(starts 09:30, 09:40) - VR(rest of RTH: starts 10:30-15:30 every 10
  min) > 0 with a 5-day-block bootstrap CI excluding 0 in each NQL year. Placebo: the 08:30 data window.
- **H3e (CL/GC key opens).** CL windows starting 08:50-09:10 (09:00 NYMEX open); GC windows starting 08:10-08:30
  (08:20 COMEX open); H3a method on CME 1m 2026 (GC repaired). Pass: residual > 0 with CI excluding 0. Reported
  alongside: CL/GC at 09:20-09:40, and MGC 1m.
- **Not run, by design:** an hourly analogue on CME 1h. The hour's own Parkinson range already contains any 20-40
  minute drive, so an hourly clock absorbs the effect; the test would be biased toward null.
- Holm within the Part 3 primary family: H3a x 3 years + H3b x 3 + H3c x 3 + H3e x 2 = 11 tests.

### A.5 Part 4 · Session-template design
Design output (no hypothesis), built on Parts 2-3: template structure, time zones and DST rules for CME futures, FX
(Sydney/Tokyo/London/NY), crypto (24/7, UTC days) and equities (RTH only), and the membership algorithm by chart TF.

### A.6 Variants counted
Part 1: 11 types x 2 sides x {5m, 15m, 1h, 1h-native} x {H60, H12} x {reach, race} x datasets (NQL; ES, NQ, YM, RTY,
CL 1m; ES, NQ, YM, RTY, CL, BTC 1h). Part 2: 9 sessions x 5 TFs x 2 alignments x 5 algorithms x 9 datasets
(descriptive). Part 3: 11 primary tests plus the listed reported-alongside cells. Every cell computed is in `out/`.

---

## Part B · Results (computed 2026-11-29/30; every number is read from a file in `out/`)

### B.0 Headline and verdicts

1. **Level type carries no reach information beyond distance, volatility and time of day.**
   - P1a: 0 of 11 types pass (0 of 33 Holm, 0 BH).
   - P1b: the hierarchy PW > PD > session fails: 1/3 and 0/3 TFs, and the NQL PW - PD sign flips between IS and OOS.
     On CME 1h OOS the weekly level is reached 14 pp less often than the daily level at equal distance.
   - P1c: the "nearer first" edge against the IS race surface fails (0/3), and the typed race is 0/33 Holm. The nearer
     level wins 66-70% of races, as the gambler's-ruin geometry d_far/(d_near+d_far) predicts (within 2 pp at H = 60).
   - All of these nulls survive a post-hoc re-score with an hourly clock (0/33 Holm; P1b still fails).
   - **Does PWH beat PDH beat a session high at equal distance? No.**
2. **Session membership.**
   - Bar-open `time()` membership is exact if and only if the chart's bar grid has a boundary on both session
     boundaries: H2a holds exactly, with 0 errors in the 148 on-boundary cells (33,297 instances) and no violation in
     either direction.
   - Otherwise it is wrong on 50-95% of instances (per boundary class). On 1H, NY AM is wrong on 80.2% of 764 NQL days (H2b).
   - Activity is anchored to the home clock (H2c, robust to week-cluster resampling). The London-open volume step
     follows London time, the Tokyo step follows Tokyo time, and WM/R and LBMA spikes follow London.
   - An ET-fixed London window differs from the London-home window on 83% of US/UK mismatch-week days. On a CME 4h
     chart a London-home window is empty on all of those days.
   - The exact algorithm: home IANA zones, a runtime exactness test, intrabar fallback and an "approximate" flag (B.2).
3. **The US cash-open effect.**
   - It replicates in each year 2023, 2024 and 2025 (+10.6 to +14.3 pp) and under a causal null; the fresh 2026-04
     holdout gives +13.4 [+2.8, +24.0].
   - It is a variance-timing effect, not a "drive": 20-minute variance ratios are about 1 (H3c fails).
   - About 40-55% of the published size is a near-side-only specification artefact. A +6 to +8 pp excess remains
     under an exact two-barrier Brownian null.
   - CL (09:00) and GC (08:20) analogues are not confirmed (Holm 0.11, 0.25; about 60 days).
4. **Session templates are data** with home time zones and DST from IANA rules, one engine for CME, FX, crypto and
   equities (B.4). The equity and spot-FX rows are not measured (no data).

| ID | Hypothesis (pre-registered) | n | Effect [95% CI] | Verdict |
|---|---|---|---|---|
| P1a | A level type is reached more or less often than a distance/side/time/volatility-matched random level (NQL OOS, H 60, Holm 33) | 412-102,503 events per cell | all 33 cells within -2.3..+10.4 pp (R10: was "-2.4"; the minimum is ASIA 60m -2.35); 0 Holm-significant; largest PW 15m +7.2 [-0.9, +14.9] (IS -4.5). 80% power under the Holm rule needs about 6.5-8.7 pp per session/OR/ON type on 5m/15m (R10, out/r10/p1a_mde.txt) | not supported |
| P1b | PW - PD > 0 and PD - SES > 0 at equal distance (NQL OOS, >= 2/3 TFs) | 936-57,129 events | PW - PD +5.2 / **+9.0 [+1.3, +16.5]** / +4.5 (IS -6.1 / -6.4 / -1.0); PD - SES +0.1 / -1.6 / -0.0 | not supported |
| P1c | The nearer of the nearest pair is reached first more than the IS race surface predicts (NQL OOS, >= 2/3 TFs) | 5,910-20,442 races | +0.79 [-0.11, +1.68] / +0.51 [-0.77, +1.88] / +0.58 [-1.02, +2.36] | not supported |
| P1c-typed | A type wins its race more or less often than the surface predicts (Holm 33) | 60-36,453 races | 0/33 Holm; NY AM 15m -4.1 [-6.9, -1.2] (Holm 0.19) | not supported |
| H2a | A1 bar-open membership is exact iff both boundaries are bar boundaries | 57,113 instances, 268 cells | 0 errors in 148 on-boundary cells (33,297 instances); 50-95% per off-boundary class (31-100% per cell); 0 violations | supported |
| H2b | 1H NY AM, A1: either extreme wrong on > 50% of NQL days | 764 days | 80.2% = 613/764 (Wilson [77.3, 82.9]) | supported |
| H2c-London | London-open volume step follows London time (mismatch minus aligned > 0) | 54 vs 711 days | +0.559 [+0.384, +0.738] (week-cluster) | supported |
| H2c-Tokyo | Tokyo-open step follows Tokyo time (US daylight minus standard > 0) | 507 vs 259 days | +0.379 [+0.288, +0.471] (week-cluster; R10 DST-class fix, was +0.384 [+0.297, +0.475]) | supported |
| H2d | Definition error of NY-anchored London/Asia windows (quantified) | 54 / 257 days | 83.3% / 85.2% of days with a different high or low | quantified (no threshold) |
| H3a | Cash-open residual > 0 in each NQL year | 1,207-1,277 windows / year | +13.8 [+11.9, +15.6]; +10.6 [+8.4, +12.8]; +14.3 [+12.5, +16.1] pp | supported (3/3) |
| H3b | Same under a causal prior-20-day clock | 1,207-1,277 | +14.4; +10.7; +14.1 pp (all CIs > +8) | supported (3/3) |
| H3c | 20-min variance ratio at 09:30/09:40 > rest of RTH, each year | 488-517 | +0.05 [-0.10, +0.19]; -0.04 [-0.19, +0.12]; +0.17 [+0.01, +0.31] (Holm 0.12) | not supported |
| H3e-CL | Residual > 0 at CL's 09:00 open | 296 / 60 days | +7.7 [+1.1, +14.3] pp, Holm 0.11 | inconclusive |
| H3e-GC | Residual > 0 at GC's 08:20 open (repaired data) | 233 / 47 days | +7.2 [-0.9, +15.3] pp, Holm 0.25 | inconclusive |

### B.1 Part 1 · Level reach and the level-type hierarchy (`e8_p1_levels.py`, `e8_p1_analyze.py`)

Files: `out/p1_results.txt` (all tables), `out/p1_reach_stats.csv` (every type x side x group x TF x H x split),
`out/p1_reach_by_instrument.csv`, `out/p1_hierarchy.csv`, `out/p1_race_stats.csv`, `out/p1_race_typed.csv`,
`out/p1_meta.csv`, per-dataset event and race files `out/p1_events_*.parquet`, `out/p1_races_*.parquet`.

**Samples (H = 60).**

| Dataset | Trading days (IS / all) | OOS starts | Level instances | Events 5m / 15m / 60m | Races 5m / 15m / 60m |
|---|---|---|---|---|---|
| NQL (NQ 1m, back-adjusted) | 460 / 767 | 2024-10-07 | 13,220-36,671 | 384,013 / 491,683 / 168,388 | 52,447 / 54,933 / 15,261 |
| CME 1m, each of ES, NQ, YM, RTY, CL | 37-38 / 62-63 | 2026-03-12/13 | 993-2,972 | 25,034-28,456 / 31,108-37,003 / 10,415-11,784 | 3,506-3,977 / 3,804-4,207 / 916-977 |
| CME 1h native, ES/NQ/YM/RTY (CL) | 166 / 277 (121 / 201) | 2025-11-11 (2025-12-22) | 2,894-4,023 | 1h only: 34,440-49,885 | 3,230-5,091 |
| BTC 1h native | 1,977 / 3,295 | 2021-05-31 | 43,591 | 1h only: 715,593 | 73,553 |

Five-minute events are taken on every third bar (pre-registered); one decision bar contributes one event per live
level, so events are clustered within days, which the day-block bootstrap accounts for.

**P1a (type information beyond a distance-, side-, time- and volatility-matched random level): FAIL for all 11
types.** 0 of 33 cells are Holm-significant (BH q < 0.05: 0). NQL, H = 60, edge = observed reach rate minus the
matched baseline, in pp:

| Type | 5m OOS edge [95% CI] (n) | 15m | 60m | IS edge 5m / 15m / 60m |
|---|---|---|---|---|
| PD | -0.1 [-4.1, +3.8] (5,224) | -1.8 [-5.5, +1.8] (13,938) | +0.3 [-3.8, +4.0] (7,302) | +1.4 / +1.9 / -0.2 |
| PW | +5.1 [-2.3, +13.5] (936) | +7.2 [-0.9, +14.9] (2,982) | +4.8 [-3.8, +13.1] (2,398) | -4.7 / -4.5 / -1.2 |
| PM | +2.1 [-11.7, +19.1] (412) | -0.3 [-13.4, +14.6] (1,064) | +10.4 [-6.5, +24.2] (754) | -4.0 / -6.7 / +2.1 |
| ASIA | -1.4 [-4.6, +1.8] (7,293) | -1.0 [-5.0, +3.0] (13,994) | -2.3 [-7.8, +2.6] (4,906) | +1.2 / +0.8 / +0.5 |
| LON | +0.1 [-3.3, +3.7] (7,145) | +0.8 [-3.2, +4.8] (11,632) | +0.6 [-4.8, +6.0] (4,406) | +0.9 / +0.3 / +2.0 |
| NYAM | -1.0 [-4.5, +2.7] (6,969) | -1.5 [-4.8, +2.0] (15,707) | +1.0 [-3.8, +5.5] (7,155) | +0.2 / -0.4 / -2.6 |
| NYPM | +1.2 [-2.4, +4.8] (7,463) | +0.8 [-2.6, +4.5] (15,796) | +1.3 [-2.7, +5.3] (5,823) | -2.6 / -0.1 / +2.6 |
| OR15 | -2.0 [-6.0, +2.3] (4,285) | +1.5 [-2.6, +5.9] (8,623) | -0.9 [-7.5, +5.2] (3,666) | -1.5 / -0.1 / -5.9 |
| OR30 | -2.0 [-6.0, +2.0] (5,087) | +2.2 [-1.9, +6.5] (10,331) | +0.9 [-5.0, +6.6] (4,674) | -3.8 / -2.0 / -5.0 |
| ON | +1.7 [-2.5, +5.9] (5,094) | +1.2 [-2.7, +5.5] (10,354) | +0.4 [-5.3, +5.8] (5,146) | -0.6 / +0.2 / -2.3 |
| SW | -0.1 [-1.4, +1.1] (102,503) | +0.4 [-1.4, +2.2] (95,067) | -0.1 [-3.6, +3.3] (21,770) | -0.4 / -1.0 / +0.1 |
| SES (pooled sessions) | -0.3 [-2.0, +1.6] (28,870) | -0.3 [-2.3, +1.8] (57,129) | +0.3 [-2.9, +3.2] (22,290) | -0.2 / +0.1 / +0.5 |

The OOS reach rates themselves range from 0.37 (NY AM, 5m) to 0.73 (NY PM, 60m), and the baseline tracks each one to
within 2.4 pp for every session, opening-range and overnight type. Power: on NQL the 95% CI half-widths are 1.3-3.5
pp for swings, 1.8-3.0 pp for pooled sessions, 3.2-6.4 pp for each session, opening-range and overnight type, and
8-15 pp for PW/PM. ~~An intraday-type effect of about 4-5 pp (5m/15m) or 6 pp (60m) would have been detected~~
(R10 correction: that overstates the power. From the bootstrap SEs, 80% power at the pre-registered Holm level
(first step, alpha 0.05/33) needs |edge| of about 6.5-8.7 pp for one session, opening-range or overnight type on
5m/15m, 8-13 pp on 60m, 7.6-8.3 pp for PD and 2.7-7.2 pp for swings; at an unadjusted 5% level, 4.6-6.1 pp on
5m/15m. Per-type effects of up to about 5 pp are therefore not excluded one by one; the pooled-session cell
(half-width 1.8-3.0 pp) bounds an effect shared by all sessions more tightly. `out/r10/p1a_mde.txt`.) PW/PM are
underpowered (Holm-level MDE 16-31 pp). Their largest OOS point estimates
(PW +7.2 on 15m, p = 0.081; PM +10.4 on 60m) have the opposite sign in-sample. The pooled CME 1m 5m replication edges
go both ways (PD -3.1, PW +5.9, OR15 -5.5, ON +6.5; none with CI excluding 0).

**Other datasets (H = 60; edge in pp; * = 95% CI excludes 0).**

| Group, TF | PD | PW | PM | ASIA | LON | NYAM | NYPM | OR15 | OR30 | ON | SW | SES |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CME1m 5m IS | -0.2 | -9.2* | -7.9 | +2.1 | +2.5 | -2.6 | +2.8 | -3.7 | -5.0 | -3.2 | +1.1 | +1.2 |
| CME1m 5m OOS | -3.1 | +5.9 | -4.1 | +1.3 | +1.0 | +0.0 | +1.4 | -5.5 | -4.5 | +6.5 | +0.3 | +0.9 |
| CME1m 15m IS | +2.2 | -5.1 | -16.3 | +1.2 | +0.3 | -1.1 | +3.3 | -0.4 | -0.6 | -1.2 | +0.3 | +0.9 |
| CME1m 15m OOS | +0.3 | +11.2 | -20.7 | +2.0 | +3.9 | +1.0 | +0.2 | +2.3 | +3.8 | +6.5 | +2.6 | +1.6 |
| CME1m 60m IS | +6.2* | -14.0* | +8.2 | +5.6 | +4.7 | +0.9 | +5.7 | +1.4 | +2.6 | +8.7* | -0.1 | +3.8* |
| CME1m 60m OOS | +7.2 | +6.5 | +24.6 | +8.4 | +9.6* | +8.8 | +13.5 | +17.8 | +13.9 | +4.9 | +5.2 | +10.0* |
| CME1h 60m IS | +0.2 | -1.5 | +13.7 | +0.4 | +2.6 | +0.2 | +1.8 | n/a | n/a | +2.8 | +1.9 | +1.1 |
| CME1h 60m OOS | +5.4* | -8.9* | -7.4 | +5.9 | +0.8 | +2.9 | +7.1* | n/a | n/a | +2.0 | -2.6 | +4.2 |
| BTC1h 60m IS | -1.9* | +0.4 | +3.5 | -3.1* | -1.6 | -1.6 | +0.0 | n/a | n/a | n/a | -0.2 | -1.8* |
| BTC1h 60m OOS | +4.5* | +7.6* | +6.6 | +4.2* | +3.6* | +2.0 | +4.3* | n/a | n/a | n/a | +4.4* | +3.5* |

Per-instrument cells (each CME symbol alone, IS and OOS, 5m/15m/60m/1h) are in `out/p1_results.txt` and
`out/p1_reach_by_instrument.csv`. On NQL no OOS cell has a CI excluding 0. On the 2026 CME 1m symbols the starred
cells are scattered (e.g. CL 15m/60m ASIA, RTY 5m NYPM and ON, YM 60m ON -12.6), each from a few hundred to a few
thousand OOS events on 22-25 days.

Two features of this table matter more than any single cell:
1. **Common-mode shifts.** On BTC 1h every type, swing pivots included, moves from about -2 pp IS to about +4 pp OOS
   (SW +4.4 [+2.7, +6.0]). On CME 1m 60m every type is positive OOS (19 OOS days). A shift shared by all level types,
   including a pivot that carries no session meaning, is drift in the excursion-per-ATR distribution between the
   fitting period and the test period, not information in the level type. Any fixed reach surface needs the
   observed-minus-expected recalibration that E4 recommended. The type question is answered by within-period
   contrasts (P1b below) and on NQL, the only dataset with a long OOS window.
2. **No type is consistently above or below its peers.** The pattern of signs changes between IS and OOS and between
   datasets for every type (PW: -9.2* IS and +5.9 OOS on CME1m 5m; -1.5 IS and -8.9* OOS on CME 1h; +0.4 IS and
   +7.6* OOS on BTC).

**P1b (hierarchy at equal distance, PW > PD > session): FAIL.** Paired day-block bootstrap of edge differences, pp:

| Contrast | NQL OOS 5m / 15m / 60m | NQL IS 5m / 15m / 60m | CME 1h OOS (IS) | BTC 1h OOS (IS) |
|---|---|---|---|---|
| PW - PD | +5.2 [-2.9, +13.9] / **+9.0 [+1.3, +16.5]** / +4.5 [-4.9, +13.8] | -6.1 [-12.1, +0.5] / -6.4 [-12.5, +0.5] / -1.0 | **-14.3 [-24.2, -5.8]** (-1.8) | +3.1 [-2.7, +8.7] (+2.3) |
| PD - SES | +0.1 [-3.4, +3.7] / -1.6 [-5.0, +1.8] / -0.0 [-2.8, +3.0] | +1.6 / +1.8 / -0.7 | +1.3 [-2.8, +4.7] (-0.9) | +0.9 [-0.7, +2.4] (-0.1) |
| PM - PW | -3.0 / -7.5 / +5.6 (all CIs span 0) | +0.6 / -2.3 / +3.4 | +1.5 [-12.1, +11.9] (+15.2, p 0.045) | -1.0 [-13.1, +11.4] (+3.0) |
| PD - SW | +0.0 / -2.2 / +0.4 | +1.7 / **+2.9 [+0.2, +5.5]** / -0.4 | **+8.1 [+3.8, +11.7]** (-1.6) | +0.1 [-1.4, +1.6] (**-1.7 [-2.9, -0.3]**) |
| SES - SW | -0.1 / -0.6 / +0.4 | +0.2 / +1.1 / +0.3 | **+6.8 [+2.3, +11.4]** (-0.7) | -0.9 [-2.7, +1.0] (**-1.6 [-3.2, -0.0]**) |

PW - PD > 0 with the CI excluding 0 on 1 of 3 NQL TFs (rule: >= 2), and the same contrast is negative in-sample on all
three TFs. PD - SES > 0 on 0 of 3. The reversed hierarchy is not supported either (0 of 3 each). Every contrast with a
CI excluding 0 has the opposite sign or a null in the other split. On CME 1h, OOS, the weekly level is reached
14 pp LESS often than the daily level at the same distance. **Answer to the question "does PWH beat PDH beat a session
high at equal distance?": no, on no dataset in a way that survives the change from in-sample to out-of-sample.**
This replicates E3 H6 with finer session types, opening ranges, the overnight range and the prior month. Caveat:
PW/PM events cluster within weeks and months, and the 2-4-day bootstrap blocks do not span a week, so their CIs are if
anything too narrow. That makes false positives more likely, not less, so it does not weaken the null.

**P1c (race: which of the nearest live level above and below is traded through first): FAIL.**

| Group, TF (OOS, H = 60) | Resolved races | Nearer first | IS race surface | Edge [95% CI] (pp) | Pure geometry d_far/(d_up+d_dn) | Edge vs geometry |
|---|---|---|---|---|---|---|
| NQL 5m | 19,194 | 0.696 | 0.688 | +0.79 [-0.11, +1.68] | 0.678 | +1.79 [+0.88, +2.69] |
| NQL 15m | 20,442 | 0.702 | 0.697 | +0.51 [-0.77, +1.88] | 0.687 | +1.50 [+0.23, +2.85] |
| NQL 60m | 5,910 | 0.680 | 0.674 | +0.58 [-1.02, +2.36] | 0.673 | +0.77 [-0.86, +2.58] |
| CME1m 5m | 6,416 | 0.690 | 0.683 | +0.65 [-0.67, +2.06] | 0.679 | +1.08 [-0.33, +2.54] |
| CME 1h | 9,251 | 0.683 | 0.669 | +1.42 [-0.33, +3.26] | 0.671 | +1.24 [-0.51, +3.06] |
| BTC 1h | 28,641 | 0.663 | 0.667 | -0.45 [-1.26, +0.35] | 0.663 | -0.07 [-0.88, +0.74] |

The nearer level is traded through first in 66-70% of resolved races, which is what the distance geometry alone
predicts. The zero-drift gambler's-ruin ratio d_far / (d_near + d_far) is within 2 pp at H = 60. The CI excludes 0 on
0 of 3 NQL TFs (rule: >= 2). Unresolved races (neither level reached within H) are 0.6-7.7% at H = 60 (NQL 5m 7.7%)
and 18-41% at H = 12. At H = 12 the geometry ratio under-predicts by 3-7 pp (NQL 5m: 0.763 observed vs 0.697), because "resolved
within 12 bars" selects races where the nearer level is very close. The empirical surface, which conditions on
resolution, removes this (NQL OOS H = 12: +0.98 [+0.13, +1.84] on 5m, +1.67 [+0.57, +2.75] on 15m, +0.65 [-0.80, +2.32]
on 60m; secondary horizon, small).
**Typed first-reach edges: 0 of 33 Holm-significant** (NQL OOS H = 60). The largest are NY AM levels losing races more
often than the surface predicts: 15m -4.1 [-6.9, -1.2] (p 0.006, Holm 0.19) and 5m -4.3 [-8.2, -0.6] (p 0.027,
Holm 0.88). NY AM is negative but not significant on CME 1m 5m (-3.5) and 60m (-1.9), CME 1h (-2.2) and BTC (-1.1),
and +1.6 on CME 1m 15m. No other NQL cell has p < 0.05; the next smallest is PM 15m (-23.9 [-43.1, +8.0], n = 123,
p 0.064).

**Secondary horizon H = 12** (`out/p1_results.txt`, second table block). On NQL 5m the pooled session levels and the
opening ranges have small negative edges in both splits: SES IS -1.31 [-1.85, -0.75], OOS -1.25 [-1.97, -0.48]; OR30
IS -3.15 [-4.35, -1.85], OOS -3.29 [-4.72, -1.86]; CME 1m 5m OR30 OOS -4.20 [-6.64, -1.32]. The post-hoc time-of-day
diagnostic (C.8) attributes most of this to the coarse pre-registered clock. It isolates one pattern that is not
the clock: opening-range levels, most clearly in the hour after they form.

**Robustness to a finer clock (post-hoc, C.8).** The same events were re-scored against a 24-hour ET clock instead
of the pre-registered 3-hour blocks (`out/p1_robust_hourly.txt`). No verdict changes:
- P1a: 0 of 33 Holm-significant at H = 60 and 0 of 33 at H = 12. The largest NQL OOS cell is still PW 15m, +7.3
  [-0.6, +14.9] (IS -4.6).
- NQL OOS edges move by at most 1.9 pp (LON 5m +0.1 -> -1.8).
- P1b: PW - PD > 0 on 1 of 3 TFs and PD - SES > 0 on 0 of 3, so it still fails.
- The BTC common-mode shift (+2.0 to +7.6 pp for every type) and the CME 1h reversal (PW - PD OOS -15.1
  [-24.7, -6.7], IS -2.8) are unchanged, so neither is a clock artefact.
- The H = 12 session deficits mostly disappear: SES 5m -1.25 -> -0.47 [-1.19, +0.32], OR30 5m -3.29 -> -0.74
  [-2.23, +0.79]. OR15 5m keeps -2.17 [-3.64, -0.63] (Holm 0.18).

### B.2 Part 2 · Session membership correctness and DST (`e8_p2_membership.py`, `e8_p2_h2a.py`)

Truth is the set of 1-minute bars whose open lies in [start, end) in the session's own time zone. Instances: NQL
735-766 per session (2022-12 .. 2025-12); CME 2026 1m 47-63 per session; 6E/6B 28-29. Files: `out/p2_membership.csv`
(every dataset x session x TF x alignment x algorithm x DST class), `out/p2_membership.txt`, `out/p2_h2a.txt`,
`out/p2_definition.csv`, `out/p2_anchoring.csv`.

**H2a (mechanics): PASS, exactly.** Checked per instance on 4 datasets (NQL, ES, CL, 6E), 5 TFs and both alignments:

| Boundary class of the instance (for its TF and alignment) | Cells | Instances | A1 wrong (either extreme) | Range over cells |
|---|---|---|---|---|
| Both boundaries on bar boundaries | 148 | 33,297 | **0.0000** | 0 - 0 |
| Start inside a bar (end on a boundary) | 52 | 9,925 | 81.1% | 37% - 100% |
| End inside a bar (start on a boundary) | 8 | 1,729 | 50.1% | 31% - 60% |
| Both inside a bar | 60 | 12,162 | 94.6% | 56% - 100% |

No cell violates the rule in either direction. (R10 note: the "exact when both boundaries are bar boundaries" half
holds by construction here, because the chart bars are aggregates of the same 1-minute bars that define the truth; the
0 errors in 33,297 instances confirm the code, not a market property. The empirical content of H2a and H2b is the error
rate when a boundary falls inside a bar, and its transfer to TradingView rests on the bar-anchor assumption in D.5.)
Every session boundary here is a multiple of 15 minutes, so A1 (Pine
`time()`, which returns the bar's opening time or `na` if the bar is not in the session; Pine v6 docs, Sessions) is
exact on 1m, 5m and 15m for all nine sessions and all datasets. It fails exactly where a boundary falls inside a bar.
An inside start OMITS the session's first minutes (on 1H, NY AM loses 09:30-09:59). An inside end CONTAMINATES the
level with post-session prices and makes it available late.

**H2b (the study's 1H NY AM defect at scale): PASS.** On NQL, A1, 1h, NY AM has a wrong high or low on **80.2%** of 764
days (wrong high 38.9%, wrong low 43.2%; all omission, since 12:00 is a bar boundary). The median error is 130 ticks
(32.5 NQ points), 22.5% of the true session range when wrong. Across datasets (A1, CME-aligned bars):

| P(either extreme wrong), A1 | NQL | NQ | ES | YM | RTY | CL | GC* | 6E | 6B |
|---|---|---|---|---|---|---|---|---|---|
| 1h NY AM 09:30-12:00 | 0.80 | 0.82 | 0.78 | 0.82 | 0.82 | 0.62 | 0.71 | 0.54 | 0.46 |
| 1h NY PM 13:30-16:00 | 0.59 | 0.52 | 0.53 | 0.62 | 0.72 | 0.62 | 0.57 | 0.63 | 0.67 |
| 1h RTH 09:30-16:00 | 0.61 | 0.72 | 0.68 | 0.72 | 0.65 | 0.43 | 0.57 | 0.37 | 0.33 |
| 1h OR15 / OR30 | empty | empty | empty | empty | empty | empty | empty | empty | empty |
| 4h Asia [20,24) ET | 0.99 | 0.98 | 0.98 | 1.00 | 0.98 | 1.00 | 1.00 | 1.00 | 0.96 |
| 4h London [02,05) ET | 0.50 | 0.52 | 0.52 | 0.59 | 0.62 | 0.58 | 0.47 | 0.50 | 0.50 |
| 4h NY AM | 0.94 | 0.98 | 0.98 | 0.98 | 0.95 | 1.00 | 0.84 | 0.93 | 0.79 |
| 4h NY PM | 0.78 | 0.73 | 0.73 | 0.83 | 0.85 | 0.72 | 0.79 | 0.78 | 0.78 |
| 1h Asia / London / Tokyo (whole-hour boundaries) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

\*GC = repaired 1m data. The study's 76% (60 days, 6 symbols) replicates: 78-82% on the index futures.

The downstream consequence is the share of level sides whose "traded through within 24 h after the session end"
verdict differs between the A1 level and the true level. On NQL it is 6.3% for 1h NY AM, 1.9% for NY PM and 3.8% for
RTH; on 4h it is 14.0% for NY AM, 5.6% for Asia and 5.7% for Tokyo. The A1 level on 4h becomes available a median 60-120
minutes after the true session end (max 180).

**The alternatives do not fix it.** A2 (any overlap) cuts 1h NY AM to 28.3% on NQL, but makes OR15 wrong on 91.9% and
4h NY PM on 97.3% (contamination). A3 (fully contained) and A4 (bar midpoint) are never better than the best of A1/A2.
Only A5 (lower-TF exact: intrabars at a resolution that divides the boundaries, filtered by intrabar open) is exact
everywhere (0 errors in every cell, by construction).

**Alignment and DST.** On CME-aligned bars (anchored at 18:00 ET), ET-defined sessions do not change with DST. On
crypto-style bars anchored at 00:00 UTC they do:
- 4h "Asia [20,24) ET" is exact on all 508 US-daylight-time days ([00,04) UTC) and wrong on all 257 US-standard-time
  days (33.6% of all days).
- 4h NY AM and NY PM are EMPTY on every US-daylight-time day: no 4h UTC bar opens inside [13:30, 16:00) or
  [17:30, 20:00) UTC. They are wrong on 98-100% of the remaining days.
- 4h London [02,05) ET is wrong on 96% of days.
- Tokyo [09,13) JST = [00,04) UTC is exact all year (Japan has no DST).

**Red-team finding (spec 21, DST).** A London-home session [07:00, 10:00) Europe/London on a CME-aligned 4h chart is
EMPTY on 100% of US/UK mismatch-week days (NQL 54/54, and 15/15 in each of the 8 CME 2026 datasets). In those weeks it
maps to [03:00, 06:00) ET, which contains no 4h bar open (bars open at 02:00 and 06:00).

**H2d (definition error of NY-anchored windows).** Same ET date, 1-minute exact levels:

| Pair | Class | NQL n | Different high or low | Mean abs. difference (share of range) | CME 2026 (8 datasets) |
|---|---|---|---|---|---|
| London [02,05) ET vs London [07,10) Europe/London | US/UK aligned | 711 | 0.0% | 0 | 0% |
| same | mismatch weeks | 54 | **83.3%** | 10.0% | 87-100% (15 days each) |
| Asia [20,24) ET vs Tokyo [09,13) Asia/Tokyo | US daylight | 508 | 0.0% | 0 | 0% |
| same | US standard time | 257 | **85.2%** | 10.9% | 64-94% (32-33 days; 6E/6B have none) |

**H2c (where the market's clock is): PASS on NQL for both tests.**

| Test (per-day log volume step; contrast of DST classes) | NQL contrast [95% CI] | p | CME 2026 replication |
|---|---|---|---|
| London open: step(04:00) - step(03:00) ET, mismatch minus aligned | **+0.559 [+0.397, +0.728]** i.i.d.; week-cluster [+0.384, +0.738] (54 vs 711 days) | 0.0005 | ES +0.79*, NQ +0.58*, YM +0.67*, RTY +0.84*; GC +0.49 (p 0.07), CL +0.26 (n.s.); 6E/6B +0.01/+0.05 (n.s.) |
| Tokyo open: step(20:00) - step(19:00) ET, US daylight minus US standard | **+0.379 [+0.280, +0.478]** i.i.d.; week-cluster [+0.288, +0.471] (507 vs 259) (R10 DST-class fix; was +0.384 [+0.288, +0.482]) | 0.0005 | ES/NQ/YM/RTY +0.12 to +0.28, all CIs include 0 (R10 fix; was "ES +0.30*"), CL -0.39 (n.s.) |
| WM/R 4 pm London fix: spike(12:00) - spike(11:00) ET, mismatch minus aligned (secondary) | NQL -0.05 (n.s.) | 0.25 | **6E +1.40 [+0.99, +1.83], 6B +1.31 [+0.79, +1.90]**; equity indices n.s. |
| LBMA gold PM (15:00 London): spike(11:00) - spike(10:00) ET, mismatch minus aligned (added, see C.4) | NQL +0.03 (n.s.) | 0.46 | **GC +0.85 [+0.51, +1.18]** |

\* = CI excludes 0. R10 correction: these CIs (and p) come from an i.i.d. day bootstrap within each DST class
(`anchoring()`), not the pre-registered day-block bootstrap (deviation C.4); p printed as 0.0005 is the floor 1/2000.
Only the two NQL week-cluster CIs (C.4) are dependence-robust. The CME 2026, 6E/6B and GC contrasts rest on 3 mismatch
weeks (15 days) and are descriptive.

In US/UK mismatch weeks the London-open volume step moves from 03:00 to 04:00 ET, so it stays at 08:00 London. The
Tokyo-open step stays at 09:00 Tokyo. The FX fix and gold-auction spikes stay on London time. The mirror contrasts
agree. On 6E/6B the LBMA-window contrast is strongly negative (-0.87 [-1.26, -0.46], -1.00 [-1.44, -0.58]) because
in aligned weeks 11:00 ET IS the WM/R fix. On GC the WM/R-window contrast is negative (-0.52 [-0.79, -0.22]) because in
mismatch weeks 11:00 ET is the LBMA PM auction. The activity that session levels are supposed to summarise is anchored
to the home clock, not to New York time.

**Recommendation (exact algorithm).**
1. **Define every session in its home IANA time zone, never as fixed ET or UTC hours:** London `Europe/London`, Tokyo
   `Asia/Tokyo`, Sydney `Australia/Sydney`, New York `America/New_York`. Pine's `time(timeframe, session, timezone)`
   accepts the zone and applies its DST rules.
2. **Decide exactness at run time, per trading day and per session, with the H2a rule.** Do not assume a chart
   anchor. Compute the session's start and end as UNIX times with `timestamp(tz, y, m, d, hh, mm)` for that day. A1 is
   exact iff both (start - t0) and (end - t0) are multiples of the chart bar length, where t0 is the open time of any
   regular bar of the same trading day (e.g. the day's first bar). Re-evaluate daily, because DST moves the session in
   exchange time. When the test passes, use bar-open membership (`not na(time(timeframe.period, sess, tz))`): it is
   exact.
3. **Otherwise compute the level from intrabars (A5).** Call `request.security_lower_tf()` at the largest TF that
   divides every boundary used: 30 for :30 boundaries, 15 for OR15 at 09:30/09:45, 60 for whole-hour sessions. Take the
   max/min of the intrabars whose OPEN time is in the session. This was exact in every cell. Pine's intrabar history is
   bounded by the plan's intrabar limit: 100K intrabars on non-professional plans, 125K on Expert, 200K on Ultimate
   (Pine v6 User Manual, Limitations > Intrabars). `calc_bars_count` defaults to the chart bars available and cannot
   exceed that limit (R10 wording fix: the draft said "by default calc_bars_count = 100,000"). For example, 15m intrabars
   on a 4h chart cover about 6,250 chart bars. Beyond that history, fall back to A1 and flag the level "approximate",
   or do not draw it.
4. **Never use overlap, contained or midpoint rules.** None is exact, and none dominates A1.
5. **A level is final only at the close of the chart bar that contains the session end.** On 4h that is up to 2-3
   hours after the true end. Do not label a session level "confirmed" before that bar closes.
6. **Sessions shorter than the chart TF need intrabars or are hidden.** That covers OR15/OR30 on 1h and above, and
   any session on D/W.

### B.3 Part 3 · The US cash-open drive and key-open analogues (`e8_p3_drive.py`, `e8_p3_explore.py`, `e8_p3_rw_benchmark.py`)

The vectorised window builder reproduces the study's `macro_attr.py` loop exactly on ES 1m (10,620 of 10,620 rows,
y identical; `out/p3_check.log`). NQL: 134,867 windows on 760 ET dates. Day-cluster SEs. Output: `out/p3_drive.txt`,
`out/p3_primary.csv`, `out/p3_explore.txt`, `out/p3_rw_benchmark.txt`.

**Primary family (11 tests, Holm):**

| Test | Effect [95% CI] | p | Holm | n windows / days | Verdict |
|---|---|---|---|---|---|
| H3a NQL 2023 (09:20-09:40 starts, residual vs in-year clock) | **+13.76 pp [+11.90, +15.62]** | < 1e-10 | < 1e-9 | 1,274 / 256 | pass |
| H3a NQL 2024 | **+10.61 pp [+8.39, +12.83]** | < 1e-10 | < 1e-9 | 1,277 / 257 | pass |
| H3a NQL 2025 | **+14.31 pp [+12.49, +16.14]** | < 1e-10 | < 1e-9 | 1,207 / 242 | pass |
| H3b NQL 2023 (causal prior-20-day clock, null fitted outside 08:50-10:30) | **+14.44 pp [+12.36, +16.52]** | < 1e-10 | < 1e-9 | 1,229 / 247 | pass |
| H3b NQL 2024 | **+10.70 pp [+8.23, +13.17]** | < 1e-10 | < 1e-9 | 1,277 / 257 | pass |
| H3b NQL 2025 | **+14.14 pp [+12.09, +16.18]** | < 1e-10 | < 1e-9 | 1,207 / 242 | pass |
| H3c NQL 2023 (variance ratio VR(09:30, 09:40) - VR(rest of RTH)) | +0.051 [-0.104, +0.187] | 0.57 | 1 | 514 / 258 | fail |
| H3c NQL 2024 | -0.040 [-0.191, +0.119] | 0.57 | 1 | 517 / 259 | fail |
| H3c NQL 2025 | +0.166 [+0.014, +0.312] | 0.030 | 0.12 | 488 / 245 | fail (Holm) |
| H3e CL, starts 08:50-09:10 (09:00 NYMEX open), CME 2026 | +7.69 pp [+1.10, +14.28] | 0.022 | 0.11 | 296 / 60 | fail (Holm) |
| H3e GC, starts 08:10-08:30 (08:20 COMEX open), repaired | +7.19 pp [-0.95, +15.33] | 0.083 | 0.25 | 233 / 47 | fail |

**H3a/H3b: the drive replicates in every year and survives a causal null.** The observed break rate is 0.876-0.924 vs
0.770-0.781 expected. The 10-minute profile is the same each year:
- the excess starts with the 09:10 bin (+3.3 to +6.7 pp);
- it peaks in the 09:20-09:40 bins (+8.7 to +15.6 pp);
- it is still +6.4 to +10.1 at 09:50 and is gone by 10:10 (2024 also has +6.7 at 10:00).
The placebo 08:20-08:40 is +1.7 / +1.9 / -4.1 pp, and the rest of RTH is -1.1 to -2.1 pp (the null slightly
over-predicts there).

The original 2026 CME sample with this loader gives +13.09 pp [+9.83, +16.36] on ES/NQ/YM/RTY (study: +13.11, SE 1.66):
ES +14.70, NQ +13.93, YM +11.90, RTY +11.85. The fresh holdout (days >= 2026-04-16, never used by the study or this
experiment) gives MNQ +10.74 [-0.29, +21.77] (60 windows, 12 days), MES +16.38 [+4.17, +28.58] (53 / 11), and pooled
**+13.38 [+2.79, +23.98]** (113 / 12).

**H3c: there is no directional "drive" in the endpoint sense.** The 20-minute variance ratio at 09:30/09:40 is about 1
(1.03, 0.96, 1.11) and no different from the rest of RTH in 2023 and 2024. Only 2025 is nominally positive, and it
fails Holm. It is also n.s. on every CME 2026 symbol (ES +0.12, NQ +0.07, YM +0.06, RTY +0.06, all CIs spanning 0).
So the cash open breaks the prior hour's range more often than the clock predicts, but the 20-minute moves are not
more trending than a random walk with the same minute variance.

**Exploratory (not pre-registered; Part C.5): what the residual is made of.**
- *Two-sided geometry.* The study's null uses only the distance to the NEARER side of the prior-60-minute pool. At
  09:20-09:40 the pool is narrow on both sides (median far-side z 0.89-1.02 vs 1.91-2.00 for the rest of RTH), so a
  near-side-only model under-predicts breaks. Adding the far side cuts the residual to +9.33 / +8.34 / +10.85 pp. An
  exact zero-drift two-barrier Brownian exit probability (calibrated by logistic) leaves **+7.30 [+5.36, +9.24] /
  +6.31 [+4.09, +8.54] / +8.22 [+6.44, +10.01] pp** (2023/24/25), and +5.96 [+2.64, +9.28] on CME 2026. About 40-55%
  of the published effect is specification error; a real +6 to +8 pp excess remains every year. Under this null the
  08:20-08:40 placebo turns negative (-4.1, -1.9, -8.4 pp: the 08:30 data release window breaks less often than a
  two-sided random walk predicts), so the two-sided null is not uniformly better calibrated. The cash-open residual is
  positive under all three nulls.
- *Front-loaded extremes.* The share of 20-minute windows whose earlier extreme (argmax of highs or argmin of lows)
  falls in the first 5 minutes is 0.757 at 09:30 and 0.713 at 09:40, vs 0.675 at 11:40 and 0.676 at 13:20. A
  simulated zero-drift random walk with the same bar construction gives 0.659 (20,000 paths, 30 sub-steps per minute;
  0.657 with 60; MC SE 0.003; `out/p3_rw_benchmark.txt`). With about 760 days per start time, the binomial SE of each
  observed share is about 0.016. ~~The open concentrates the window's excursion in its first minutes beyond what the
  minute-variance clock and the mid-day pattern imply.~~ R10 correction: the 0.659 benchmark has CONSTANT variance, so
  it cannot test "beyond the minute-variance clock". A random walk that follows the NQL minute-of-day variance clock
  gives 0.750 at 09:30 (0.766 with 0.25-tick rounding), and one that follows each window's realised 1-minute Parkinson
  variance gives 0.763 (0.775), against 0.757 observed; at 09:40, 0.691-0.711 against 0.713 (`out/r10/rw_hetero.txt`).
  The front-loading at the open is what the variance clock itself predicts. It is consistent with the timing reading
  below, and it is not separate evidence of an excess.
- *Range ratio.* E[ln(H/L)^2] over 20 minutes divided by the sum of the 1-minute Parkinson terms is about 1 at the open
  in every year (n.s. vs the rest of RTH). So the excess is not a larger 20-minute range per unit of minute variance.
- Interpretation: the residual is a timing/clock effect. Variance arrives in a burst right at 09:30, and the pool built
  in the quiet pre-open hour is narrow on BOTH sides. It carries no information about direction.

**H3e: no confirmed analogue for CL or GC.**
- CL at its 09:00 open: +7.69 pp (p 0.022, Holm 0.11). Suggestive, but only 60 days. The CL 10-minute profile peaks at
  08:50 (+12.4, SE 3.9) and is negative by 10:00 (-10.8, SE 5.0). Under the exact two-sided null it is +6.56
  [-0.25, +13.37]. CL's variance and range ratios at its own open are below its rest of day (VR 0.78 vs 1.20; RR
  diff -0.16 [-0.29, -0.02]), i.e. if anything more mean-reverting.
- GC at 08:20: +7.19 (p 0.083). The micro-gold holdout (MGC, a different contract month: level offset -32.4 points,
  5-minute return correlation 0.956 with repaired GC) gives +5.38 [-3.58, +14.34] (28 days).
- CL and GC at the equity cash open (09:20-09:40): +1.23 (SE 3.45) and +7.49 (SE 3.76).

With the current data (about 60 days), the engine should treat the CL/GC opens as "not shown". They need a longer
1-minute history before any clock adjustment is fitted for them.

### B.4 Part 4 · Session-template design (design output, built on B.1-B.3)

A template is data, not code paths: `{tz, day_anchor, week_anchor, sessions[], rth, key_opens[], or_minutes[],
on_window, membership_rule}`. Every time in an entry is local to that entry's `tz`, and DST comes from the IANA zone.
All four asset classes share the same engine; only the template changes.

| Field | CME futures | FX (spot / FX futures) | Crypto (24/7) | Equities (RTH only) |
|---|---|---|---|---|
| Trading day | Globex day 18:00-17:00 `America/New_York` (= 17:00-16:00 CT); day = ET date of t + 6 h | spot: 17:00 New York rollover, day = NY date of t + 7 h; CME FX futures: as CME | UTC date (00:00 UTC) | exchange date, 09:30-16:00 `America/New_York` (or the listing exchange's zone) |
| Week / month | Monday-keyed week of the trading day (Sun 18:00 ET open); calendar month of the trading day | same with the 17:00 NY day | Monday 00:00 UTC; calendar month UTC | exchange week / month |
| PD / PW / PM | from full trading days | full trading days | UTC days | RTH bars only (extended hours excluded unless enabled) |
| Home-anchored sessions | Asia = Tokyo 09:00-13:00 `Asia/Tokyo` (measured; equals [20,24) ET only in US summer); London = 07:00-10:00 `Europe/London` (= 02:00-05:00 ET when US/UK clocks are aligned, 03:00-06:00 ET in mismatch weeks); NY AM 09:30-12:00 and NY PM 13:30-16:00 `America/New_York` | conventional hours, not measured here: Sydney 07:00-16:00 `Australia/Sydney` (southern DST), Tokyo 09:00-18:00 `Asia/Tokyo`, London 08:00-17:00 `Europe/London`, New York 08:00-17:00 `America/New_York`; fixes: WM/R 16:00 London (measured: follows London time) | optional overlays only, same zones as FX; never redefine the UTC day | none (RTH is the only session) |
| RTH / key open for OR, ON | indices 09:30 ET; CL 09:00 ET; GC 08:20 ET; others per product | none for spot; optional 08:00 London / 08:20 NY | none (optional 00:00 UTC open) | 09:30 exchange time |
| ON window | [18:00 ET previous day, key open) | [17:00 NY, 08:00 London) if wanted | not defined | previous close to open: gap only, no ON high/low without extended data |
| Holidays, early closes | the trading days present in the data define "next day"; short days (e.g. the day after Thanksgiving) are normal days with fewer bars (coverage >= 60% rule) | same | none | exchange calendar via the data |

**DST rules the template must carry** (via IANA zones, never hard-coded offsets):
- US: 2nd Sunday of March to the 1st Sunday of November, at 02:00 local.
- UK/EU: last Sunday of March to the last Sunday of October, at 01:00 UTC.
- Japan: no DST.
- Australia (Sydney): 1st Sunday of October to the 1st Sunday of April (southern summer).

Consequences measured here:
- The US/UK mismatch weeks (2-3 weeks in March, 1 week around the turn of October/November; 54 trading days in NQL's
  3 years) shift London by one hour in ET.
- The US switch alone shifts Tokyo by one hour in ET (US standard time is 34% of days).
- An ET-fixed London window disagrees with the London-home window on 83% of mismatch-week days.
- A London-home window is empty on CME 4h bars on all of those days.

**Membership rule by chart TF (from B.2).** If the TF divides every boundary of the session in the session's current
offset, relative to that day's bar grid, use `time()` bar-open membership (exact). Otherwise use intrabars via
`request.security_lower_tf()` at the largest dividing TF. If intrabars are unavailable, use A1 flagged "approximate",
or hide the level. OR15/OR30 need 15m or lower data. On D/W charts session levels need intrabars or are hidden. The
template carries no level-type weights: B.1 found none that survive out of sample.

---

## Part C · Deviations, implementation notes and post-hoc analyses

**C.1 Timeline and resume audit.**
- **Pre-registration.** Part A was committed at 2026-11-29 08:09:52 UTC (git `03a64fa`), the same instant as
  `out/prereg.sha256`. The SHA-256 of the text from "## Part A" through the end of A.6 (up to and including the
  newline after "...is in `out/`.") is `d50effa2855e...9d482e512bb294b747fc7fe`. It was recomputed after Parts B-D were
  appended and still matches. No Part A text changed.
- **Attempt 1 (2026-11-29).** Ran Part 3 (`p3_run.log` 08:12) and Part 2 (08:15), then stopped at a usage limit.
  No Part 1 code was written.
- **Attempt 2 (2026-11-30, about 09:45-10:20 UTC).** Checked the Part 3 builder against the study's loop
  (`out/p3_check.log`), added the pre-registered per-instance H2a check (`e8_p2_h2a.py`), and wrote and ran Part 1
  (`e8_p1_levels.py`, `e8_p1_analyze.py`; analysis finished 10:18). It drafted B.2-B.4 and Part C in the scratchpad,
  then stopped at a usage limit before Part 1 was written up.
- **Attempt 3 (this one).** Re-verified everything instead of trusting the drafts:
  - re-ran the independent Part 1 spot-check (`e8_p1_spotcheck.py` -> `out/p1_spotcheck.txt`): 87 randomly sampled
    level instances on NQ 15m, CL 5m, RTY 1h and BTC 1h, with the level price and the first trade-through bar
    recomputed from the raw frames; 174 comparisons, 0 mismatches;
  - re-read the Part 1 code for lookahead (level availability, live check from base bars after availability,
    IS-only baselines, purge and embargo); none found;
  - cross-checked every number in B.2-B.3 against the files in `out/`;
  - corrected the draft's errors (C.9);
  - wrote B.0, B.1 and Part D;
  - ran the post-hoc checks C.4 (H2c bootstrap), C.5 (random-walk benchmark, now in code) and C.8 (clock resolution).

**C.2 Data layer.** `apexdata.py` appeared in the repo on 2026-11-29 at 08:15 UTC, after Part A was frozen. As declared
in A.1, this experiment keeps its own `e8data.py` (E15/E2 loaders plus the 1-minute loaders). The GC 1m repair
(paired-gap rule, A.1.1) plays the role of apexdata's off-contract flag; the two were not cross-validated here.

**C.3 Part 1 choices that A.2 left open** (also in `e8_p1_levels.IMPL_NOTES`):
- The reach baseline and the race surface use all valid IS decision bars (not only the sampled 5m bars).
- Coverage for PD/PW/PM = base bars present / (bars per day x weekdays in the period; BTC: calendar days); bars per
  day 1380 (CME 1m), 23 (CME 1h), 24 (BTC 1h). Sessions: bars present / bars expected in the window.
- "Next day / week / month" = the next one present in the data.
- Pivots whose 11-bar window contains a bad bar or a segment change are dropped.
- Race: all types at the nearest price are credited. A typed race edge therefore cancels exactly when the same type is
  on both sides (its up and down contributions are mirror images), so it measures a type against OTHER types only.
- Decision-bar validity: t >= 150, t + H inside the data, one segment, no bad bar in t..t+H.
- 82 of 986,197 NQL 15m events (41 per H, all OOS, 0.008%) fall in a baseline stratum with no IS bars, so they have
  no p0 and are excluded from the edge statistics. No other dataset has any.
- The A.2 sentence for the P1a pass rule admits two readings. It was read as: at least one TF with Holm-adjusted OOS
  p < 0.05, the same sign with the raw OOS CI excluding 0 on >= 2 of 3 TFs, the IS edge of the same sign there, and
  the pooled CME 1m 5m OOS edge of the same sign. The stricter reading (Holm on >= 2 TFs) can only pass fewer types;
  with 0 Holm-significant cells both readings give the same verdict.
- The CME 1m datasets span 62-63 trading days, so their OOS block is 22-25 days and PW/PM have 2-12 OOS days. Their
  PW/PM cells are reported but carry almost no information.

**C.4 Part 2 additions and one deviation.**
- **Added contrast.** The LBMA gold PM contrast (spike at 11:00 vs 10:00 ET) was not pre-registered. It was added
  because GC is in the Part 2 dataset list and the gold auction is the GC analogue of the WM/R fix; it is reported as
  exploratory. The H2c contrasts were computed on every dataset; only NQL is the pre-registered pass test.
- **Deviation: the bootstrap.** A.3 says the H2c CI is a day-block bootstrap, but `e8_p2_membership.anchoring()`
  resamples days i.i.d. within each DST class. DST classes are runs of consecutive days, so this could understate
  the SE. `e8_p2_h2c_cluster.py` recomputes the two pre-registered NQL contrasts (`out/p2_h2c_cluster.txt`). The
  estimates are unchanged and the verdicts hold:

  | Contrast | Estimate | Week-cluster CI (5,000 reps) | 5-day moving-block CI |
  |---|---|---|---|
  | London | +0.559 | [+0.384, +0.738] (11 vs 144 weeks), p = 0.0002 | [+0.369, +0.738] |
  | Tokyo | +0.379 (R10 fix; was +0.384) | [+0.288, +0.471] (105 vs 56 weeks; was [+0.297, +0.475], 102 vs 53) | [+0.292, +0.466] |

  The CME 2026 replications (3 mismatch weeks) keep the i.i.d. CIs and are descriptive only.
  R10: the Tokyo row was recomputed after a DST-classification fix in `e8data._dst_fast` (it evaluated each date at
  00:00 UTC, so the six US-switch Sunday evenings were put in the wrong class); see the R10 section.

**C.5 Part 3 exploratory work** (`e8_p3_explore.py`, written after H3c failed, so not pre-registered): the range
ratio, the two-sided specification check, the timing of window extremes and the GC-vs-MGC cross-check. The label
"uniform-ish BM ~0.33" printed in `out/p3_explore.txt` is wrong: 1/3 is the arcsine-law value for the argmax alone.
For the EARLIER of argmax/argmin over 20 one-minute bars, the earlier draft cited a simulated value with no code behind
it. `e8_p3_rw_benchmark.py` now computes it: 0.659 (30 sub-steps per minute) and 0.657 (60), MC SE 0.003; argmax alone
0.335 / 0.330. This report uses 0.659. (R10: 0.659 is the constant-variance value; with the minute-of-day variance
clock the benchmark is 0.750-0.766 at 09:30, which matches the observed 0.757. See B.3 and the R10 section.)

**C.6 Reporting conventions.**
- p-values printed as 0 are below 1e-10 (normal approximation with the bootstrap or cluster SE).
- Bootstrap p-values printed as 0.0005 (Part 2) are the floor 1/2000.
- Percentile bootstrap CIs on cells with very few days can end exactly at the point estimate (e.g. CME 1m PM). Such
  cells are uninformative and are not used for any verdict.

**C.7 Variants counted.**
- **Part 1.** 11 types x 2 sides (+ pooled, + SES) x {5m, 15m, 1h from 1m; native 1h} x {H 60, H 12} x {IS, OOS} x
  {reach, race}, over the NQL, 5 CME 1m, 5 CME 1h and BTC 1h datasets, plus groups (pooled CME 1m, pooled CME 1h)
  and 6 hierarchy contrasts: about 4,400 cells, all in `out/p1_*.csv`.
  - Confirmatory tests: P1a 33 (Holm), P1b 2 contrasts x 3 TFs, P1c 3 + 33 (Holm).
  - Post-hoc (C.8): 7 types x 5 ET buckets x 2 H x 2 groups x 2 splits, plus 9 type-SW contrasts per group/H/split
    (diagnostic), and the hourly-clock re-score of every Part 1 reach cell.
- **Part 2.** 9 sessions x 5 TFs x up to 2 alignments x 5 algorithms x 3 DST classes x 9 datasets (descriptive);
  1 H2a rule, 1 H2b threshold, 2 H2c tests, 2 secondary, and 2 deviation re-checks (C.4).
- **Part 3.** 11 primary tests (Holm), about 60 reported-alongside cells, 3 exploratory nulls and 1 simulation
  benchmark.

**C.8 Post-hoc: clock resolution in the Part 1 baseline** (`e8_p1_diag_tod.py` -> `out/p1_diag_tod.txt`;
`e8_p1_robust_hourly.py` -> `out/p1_robust_hourly.txt`, `.csv`). Both were written after reading `out/p1_results.txt`,
so they are diagnostics, not verdicts.
- **The 3-hour clock is too coarse.** Splitting the 5m events by ET time shows swings of about +/-10 pp INSIDE the
  09:00-12:00 block. These are shared by every level type, swing pivots included:
  - NQL, H = 60, 10:30-12:00 ET: every type -6.9 to -13.7 pp, IS and OOS (SW -7.6 IS, -8.0 OOS);
  - the same at H = 12: every type -9.1 to -12.2 pp;
  - 09:30-10:30 is positive for SW (+3.8 IS, +3.1 OOS at H = 60);
  - CME 1m shows the same pattern.
  The block averages the post-open burst with the late-morning lull.
- **Type contrasts in the same hour remove the clock.** Type minus SW in the same ET bucket (paired day-block
  bootstrap) is about 0 for pooled sessions in every bucket (NQL OOS H = 60: +0.8, -0.5, -1.6 pp for 09:30-10:30,
  10:30-12:00, 12:00-16:00).
- **One exception: opening-range extremes.** OR levels are reached less often than swing levels at the same ATR
  distance and ET hour in 40 of the 48 OR - SW cells (2 OR types x 3 buckets x 2 H x 2 groups x 2 splits). The 9 cells
  whose CI excludes 0 are all negative. The cells overlap heavily: OR15/OR30 often coincide, and H = 12/60 share
  events. The effect is clearest, and replicated IS and OOS, on NQL in 09:30-10:30 ET, i.e. right after the range forms:

  | Contrast (09:30-10:30 ET, 5m) | H = 60 | H = 12 |
  |---|---|---|
  | NQL OR30 - SW, IS | -7.9 [-11.2, -4.7] | -3.3 [-5.7, -0.8] |
  | NQL OR30 - SW, OOS | -8.4 [-12.5, -4.6] | -6.6 [-9.7, -3.6] |
  | NQL OR15 - SW, OOS (IS) | -7.8 [-12.2, -3.9] (-3.5 [-7.1, +0.2]) | -4.1 [-7.5, -0.8] (+1.9, n.s.) |
  | CME 1m OR30 - SW, IS / OOS | -7.2 [-16.1, -0.2] / -4.6 [-15.1, +5.5] | -5.1 [-12.1, +0.8] / -7.1 [-15.2, +0.9] |

  After 10:30 the NQL contrasts shrink (-3.9 to +1.6, all CIs spanning 0). CME 1m is negative and noisy later in the
  day as well (12:00-16:00, H = 12 OOS: OR15 -5.6 [-9.8, -1.4], OR30 -4.2 [-6.9, -0.4]; H = 60 OOS about -13 with CIs
  spanning 0). The pre-registered P1a test for OR15/OR30 (whole day, random-level baseline) failed. This finding is
  post hoc, so it is a hypothesis for a future pre-registered test (for example on the fresh 2026-04-16+ data): "an
  opening-range extreme, especially in the hour after it forms, is reached less often than a swing level at the same
  ATR distance and time of day". The mechanism is unknown. It is not an engine weight.
- **Hourly-clock re-score of P1a/P1b.** `e8_p1_robust_hourly.py` keeps the events, outcomes, split, bootstrap and Holm
  family, and replaces only the baseline strata.
  - Strata: 24 ET hours x lvr terciles if every cell has >= 100 IS bars, else 24 hours, else the pre-registered
    blocks. The choice is made from IS sample sizes, never from outcomes.
  - Clocks used: hourly on every 5m/15m set, NQL 60m and CME 1h; hour x lvr on BTC; the pre-registered blocks on the
    CME 1m 60m sets (too few IS bars) and on CL 1h at H = 60.
  - Results (B.1): P1a 0/33 Holm at both H, and P1b fails. NQL OOS edges change by <= 1.9 pp. The common-mode BTC
    shift and the CME 1h PW < PD reversal are unchanged. Most of the H = 12 session/OR deficit disappears.
  - So the Part 1 nulls do not depend on the clock resolution, while the clock itself must be finer than 3 hours for
    calibrated levels (D.1).

**C.9 Corrections made to the interrupted draft (attempt 2) before publication.**
- **4h UTC-anchored Asia.** The draft said "wrong on 36% of US-standard-time days". The CSV shows it is wrong on 257
  of 257 US-standard-time days (100%) and exact on all US-daylight days; 33.6% is the share over all days.
- **4h UTC-anchored NY AM/PM.** The draft said these are "wrong on 96-100%". They are EMPTY on every US-daylight day
  and wrong on 98-100% of the rest.
- **Cash-open bins.** The 09:20-09:40 bin range is +8.7 to +15.6 pp (the draft said +9 to +16), and the 09:10 bin is
  +3.3 to +6.7.
- **Random-walk benchmark.** It is now produced by code (C.5).
- **Mismatch weeks.** They are 2-3 weeks in March and 1 week in late October/early November, not "about 3 weeks in
  March".
- **H2c bootstrap.** The bootstrap deviation is now disclosed and checked (C.4).

---

## Part D · What this means for APEX, limitations, reproduction

**D.1 DOL ranking and probability (Modules 17, 20; `APEX_DOL_SPECIFICATION.md`).**
1. **Level type gets zero weight in reach probability and in target ranking.** This covers PD/PW/PM, Asia/London/NY
   AM/NY PM, OR15/OR30, ON and swing. It holds on 0 of 33 Holm tests, fails the hierarchy test in both directions,
   and is robust to an hourly clock (C.8). The type is a label and a reason code only. This confirms E3 (H1, H6) and
   E15 (HEUR2: distance spline + ln(ATR14/ATR100) + side) with more level types and more data. (R10: read "zero
   weight" as "no type effect was detected; per-type effects below about 5-8 pp are not excluded", see B.1 power.)
2. **Do not rank PW above PD above a session level at equal distance.** Rank by the first-passage surface (distance,
   volatility, time of day).
3. **Nearest pair, "which first".** At long horizons P(upper first | resolved) ~ d_dn / (d_up + d_dn); the gambler's-
   ruin ratio is within 2 pp of observed at H = 60. At short horizons use the empirical surface conditioned on
   resolution, because the ratio understates the nearer level by 3-7 pp at H = 12. Report "neither within H" as its
   own outcome: 18-41% at H = 12.
4. **The time-of-day clock must be at least hourly, and half-hourly around 09:30 ET for index futures.** A 3-hour
   clock leaves +/-10 pp swings (C.8). Any fixed surface drifts: there is a common-mode +4 pp shift on BTC OOS for all
   level types. So use E4's shrunk observed-minus-expected recalibration and show "Draw Score" until the E4
   calibration minimums are met.

**D.2 Session Engine (Module 12).**
1. **Templates are data (B.4).** Sessions are defined in their home IANA zones. London, Tokyo and Sydney are never
   fixed ET/UTC hours, and nothing keys off the chart's or the user's local time (APEX ∞ §14: "Never hardcode Dubai
   local time"). Default sessions for CME futures:
   - Asia = Tokyo 09:00-13:00 `Asia/Tokyo`;
   - London = 07:00-10:00 `Europe/London`;
   - NY AM 09:30-12:00 and NY PM 13:30-16:00 `America/New_York`.
   All are user-configurable.
2. **Membership.** Use the runtime exactness test and `time()` when it passes. Otherwise use
   `request.security_lower_tf()` intrabars at the largest dividing TF; beyond the intrabar history, show A1 flagged
   "approximate" or hide the level (B.2 items 1-6). Never use overlap, contained or midpoint rules.
3. **Confirmation timing.** A session level is final at the close of the chart bar containing the session end.
   Opening ranges are drawn only from 15m-or-lower data (chart or intrabars).
4. **DST.** Re-evaluate session boundaries every trading day. In US/UK mismatch weeks an ET-fixed London window is
   wrong on 83% of days, and a London-home window has no 4h bar on a CME-aligned chart. The engine must not silently
   show an empty or shifted level.

**D.3 Time intelligence.**
- **Equity-index cash open, 09:20-10:00 ET.** This is a variance-timing feature for the volatility clock: the pre-open
  hour's range breaks +10.6 to +14.3 pp more often than a clock-only null, and +6 to +8 pp more under an exact
  two-sided null. It is NOT a directional signal (H3c fails). Label it as an "open volatility window", with no bias
  arrow. (R10: the +6 to +8 pp left under the two-sided null is not explained by when the variance arrives inside the
  window, because a driftless Brownian path's exit probability depends only on the integrated variance, which the null
  already uses. Its mechanism is unidentified; the "no direction" result and this engine use are unaffected.)
- **CL 09:00 and GC 08:20 opens.** Not shown: Holm 0.11 and 0.25 on about 60 days.
- **"London open" means 08:00 London.** The volume-anchoring evidence (H2c) supports this.

**D.4 Red-team cases for `APEX_TESTS/`** (spec 21 DST, 20.1 #15 session boundaries):
1. NQ 1H, NY AM: the level equals the 1m truth or is flagged; bare `time()` is wrong on 80% of days.
2. CME 4h in a US/UK mismatch week with a London-home session: never silently empty.
3. A UTC-anchored 4h chart with ET-defined NY sessions: empty on every US-daylight day; it must use the crypto
   template or flag.
4. OR15/OR30 on a 1h chart: hidden or computed from intrabars.
5. Both DST switch Sundays: boundaries move in exchange time, and the exactness test is re-run per day.
6. Holiday or short day: the coverage rule applies, with no partial-day PD presented as complete.
7. 4h chart: a session level is not shown as confirmed before the containing bar closes (lag up to 180 min).

**D.5 Limitations.**
- **Thin long-sample evidence.** The long-sample evidence for Part 1 is one instrument (NQ, 767 days). The 2026 CME
  1m sets are 62-63 days per symbol (22-25 OOS days) and carry little information alone. CME 1h is 13 months; BTC is 9
  years but 1h only.
- **Untested asset classes.** There is no equity or spot-FX data. The equities template and the FX
  Sydney/London/NY hours are conventional, not measured. The FX futures (6E/6B) cover 29 days, all after the March
  2026 US DST switch.
- **GC data.** GC 1m is repaired by an evidence-based rule (A.1.1); GC 1h is excluded.
- **Platform assumptions.** Part 2 assumes TradingView anchors CME 4h bars at the 18:00 ET session open. This is not
  verifiable here (tradingview.com is blocked). The runtime exactness test (B.2 item 2) removes the dependence on that
  assumption. The Pine intrabar limits come from the docs mirror and were not tested on the platform.
- **Charted membership in Part 1.** On native 1h data Part 1 uses bar-open session membership, as a 1H chart computes
  it (pre-registered). Its NY AM/PM levels are therefore the A1 levels of B.2, not the true ones.
- **Post-hoc analyses.** C.5 and C.8 generate hypotheses; they are not confirmatory.

**D.6 Reproduction** (Python: the session's `apexvenv`; data paths are resolved by `e8data.py` through the E15/E2
loaders):

```
PY=$SP/apexvenv/bin/python; cd apex/validation/python/experiments/E8_session_time
nice -n 10 $PY e8_p1_levels.py all     # about 15 min (NQL 5m about 7 min, BTC about 5 min)
nice -n 10 $PY e8_p1_analyze.py        # out/p1_results.txt, p1_*.csv
nice -n 10 $PY e8_p1_spotcheck.py > out/p1_spotcheck.txt   # C.1 independent recomputation
nice -n 10 $PY e8_p1_diag_tod.py       # C.8 diagnostic
nice -n 10 $PY e8_p1_robust_hourly.py  # C.8 hourly re-score
nice -n 10 $PY e8_p2_membership.py && $PY e8_p2_h2a.py && $PY e8_p2_h2c_cluster.py
nice -n 10 $PY e8_p3_drive.py && $PY e8_p3_explore.py && $PY e8_p3_rw_benchmark.py
```

---

## Red-team verification (R10)

Verifier: R10 red team, 2026-12-03. I did not trust the report. I re-read Part A and all 12 scripts line by line, re-ran
Parts 2 and 3 unchanged, and wrote independent re-implementations that import no E8 code: one Part 1 cell family, H2b,
H2c, H2d and H3a. I then ran targeted checks for leakage, dependence and benchmarks. R10 code is in
`apex/validation/python/experiments/E8_session_time/r10/`; `run_r10.sh` runs all of it. Outputs are in `out/r10/`
(git-ignored), and the pre-fix Part 2 outputs are kept in `out/r10/pre_r10/`. Python: `$SP/apexvenv`.

### R10.1 Pre-registration and provenance
- The Part A SHA-256 recomputes to `d50effa2…747fc7fe` (= `out/prereg.sha256`) from both the current file and commit
  `03a64fa`. R10 changed only Parts B-D and added this section.
- Commit `03a64fa` (2026-11-29 08:09:52 UTC) contains only Part A and `e8data.py`. The first outcome file is
  `p3_run.log` at 08:12:44, so the order is verified.
- I found no undisclosed variant. The one earlier Part 1 run in the scratchpad (`e8_p1_test`, an ES/CL subset) gave
  byte-identical event and race files with the final code. The C.7 variant count is complete as far as I can see.

### R10.2 Data and clocks (checked independently)
- **NQL.** The header is `timestamp ET`. Monday-Thursday labels run from 18:01 to 17:00, and 17:01-18:00 never appears.
  The volume spike is at the 09:31 label in both summer and winter (median 4,855 and 5,002, against 770 and 922 at
  09:30), with smaller spikes at 08:31 and 16:00. So the labels are ET bar closes with DST, and the -1 minute shift is
  right (`out/r10/nql_clock.txt`).
  - The file has exactly 1,048,575 rows, the Excel row limit. It is an export truncated at 2025-12-11 20:52 ET, so its
    last trading day is partial. The coverage rule handles that, but the series end is an artefact, not a market date.
- **EXT (MNQ, MES, MGC).** The timestamps are UTC: the cash-open spike is at 13:30 UTC in April.
  - The MNQ file is RTH-only (14:30-21:00 UTC) in January-February 2026 and full Globex from March. E8's in-sample
    MNQ clock mixes the two.
  - Rebuilding that clock from full days only changes the fresh-holdout cell from +13.38 [+2.79, +23.98] to +13.59
    [+3.05, +24.14] (`out/r10/ext_clock.txt`). No correction is needed.
- **GC.** GC 1h is excluded. GC 1m enters only H3e and descriptive Part 2 cells, and all of them are labelled as
  repaired data. I did not re-derive the repair.
- **Rolls.** The CME 1m index roll is Panama-adjusted, marked bad and starts a new segment, and no outcome window can
  cross it. NQL is back-adjusted and has one segment. The native 1h files use the E15 guard. Checked in the code.
- **Pine `time()`.** The v6 User Manual (Inputs) says that if the bar's time "(the time at the bar's open) is not in
  the session, time() returns na". A1 is therefore the Pine behaviour, as the report assumes.

### R10.3 Lookahead and leakage audit
- **Part 1: none found.**
  - A level becomes available at the later of its last member bar's close and the nominal window end. It enters at
    the first decision bar whose close is at or after that time.
  - Liveness is checked on base bars from availability to the close of t. The outcome uses bars t+1..t+H, and the
    first trade-through comes strictly after t by construction.
  - Swing pivots become available at the close of bar p+5, the confirmation bar.
  - ATR14 and ATR100 are causal Wilder. The lvr cut points, the reach baseline and the race surface come from IS bars
    only. IS events whose window reaches OOS are purged, and the first ceil(H days)+1 OOS days are embargoed.
  - There is no full-sample normalisation and no centred window.
- **Part 2.** The truth comes from 1-minute data and there is no fitted model, so there is no leakage question.
- **Part 3: one look-ahead, pre-registered and harmless.**
  - The H3a null uses the same-day Parkinson level (the whole ET date) and an in-year clock. That is look-ahead inside
    the null, pre-registered to replicate the study. H3b is fully causal (prior-20-day clock, prior-120-minute level)
    and gives the same answer.
  - Every logistic null is fitted on a whole year of outcomes. That is legitimate for testing a null, but not usable
    as a live predictor.
  - The "fresh holdout" is fresh DATA, never used by the study or by E8. Its clock and logistic are fitted on that same
    data, so it replicates the H3a design on new data; it is not an out-of-sample forecast test.

### R10.4 What was reproduced

| Claim | Original | R10 | How | Match |
|---|---|---|---|---|
| P1 NQL 15m H60, OOS edge (n) | PD -1.85 (13,938); NYAM -1.48 (15,707); LON +0.77 (11,632); SW +0.37 (95,067) | PD -1.85 (13,938); NYAM -1.48; LON +0.77 (11,632); SW +0.37 | independent code (raw CSV, own 15m bars, ATR, levels, liveness, baseline) | exact; n differs only by the 1 NYAM and 15 SW events with no IS stratum (C.3) |
| same, IS edge | +1.88 / -0.40 / +0.32 / -1.02 | +1.88 / -0.40 / +0.32 / -1.02 | same | exact (n identical) |
| P1a family | 33 cells, 0 Holm, 0 BH, range -2.4..+10.4 | 33 cells, min p 0.081, 0 Holm, 0 BH, range -2.35..+10.4 | statsmodels Holm/BH on `p1_reach_stats.csv` | yes (rounding fixed) |
| P1c nearer-first, NQL OOS 5/15/60m | 0.696/0.702/0.680 vs surface 0.688/0.697/0.674, geometry 0.678/0.687/0.673 | 0.696/0.702/0.680; 0.688/0.696/0.674; 0.678/0.687/0.672 | recomputed from the race files | yes |
| P1c typed | 0/33 Holm, smallest Holm 0.19 | 0/33, smallest 0.185 | statsmodels Holm | yes |
| P1b PW - PD | NQL 15m OOS +9.0 [+1.3, +16.5]; CME 1h OOS -14.3 [-24.2, -5.8] | +9.0, week-cluster [+1.9, +17.1]; -14.3, week-cluster [-24.4, -4.4] | week-cluster bootstrap (R10.5 #5) | estimates exact; verdict unchanged |
| H2b | 613/764 = 80.2% [77.3, 82.9]; high 38.9%, low 43.2%; 130 ticks; 22.5% | identical | independent code | exact |
| H2d London | aligned 0.0% (711); mismatch 83.3% (54) | identical | independent code | exact |
| H2c London | +0.559, week-cluster [+0.384, +0.738] | +0.559 [+0.382, +0.739]; step(03:00) -0.107 [-0.204, -0.009], step(04:00) +0.452 [+0.339, +0.571] | independent code | yes |
| H2c Tokyo | +0.384 [+0.297, +0.475] | +0.379 [+0.287, +0.466] | independent code | corrected (R10.5 #1) |
| H2a, H2b, H2d, all membership cells | `p2_membership.csv`, `p2_definition.csv` | byte-identical after re-run | unchanged re-run (with the R10 DST fix) | yes |
| H3a 2023/24/25 | +13.76 [+11.90, +15.62] / +10.61 [+8.39, +12.83] / +14.31 [+12.49, +16.14] | +13.76 [+11.90, +15.62] / +10.61 [+8.40, +12.83] / +14.31 [+12.48, +16.13]; 5-day block bootstrap [+11.84, +15.53] / [+8.27, +12.73] / [+12.56, +16.04] | independent code (statsmodels Logit) | exact |
| C.5 near+far null | +9.33 / +8.34 / +10.85 | +9.33 / +8.34 / +10.86 | same | yes |
| H3b, H3c, H3e, CME 2026 replication (+13.09), EXT holdout (+13.38) | `p3_drive.txt` | byte-identical | unchanged re-run | yes |

The E8 spot-check (C.1, 87 levels) shares E8's loaders and instance logic, so it is not independent; the R10 Part 1
re-implementation is.

### R10.5 Issues hunted and what was done

1. **DST-class bug: corrected in code and report.**
   - `e8data._dst_fast` normalised every instant to 00:00 UTC. As a result `dst_regime()` and the H2c day classes
     were evaluated at 00:00 UTC (19:00 or 20:00 ET of the previous evening), not at 12:00 UTC as documented.
   - The six US-switch Sunday evenings (Globex reopens at 18:00 ET) were put in the pre-switch class. That affects
     only the Tokyo contrast, which uses 19:00-20:15 ET data.
   - Fixed: the state is now evaluated at the given instant.
   - Re-run: `p2_membership.csv` and `p2_definition.csv` are byte-identical, so every session-instance class was
     already right. The London, WM/R and LBMA contrasts are unchanged. NQL Tokyo moves from +0.384 to +0.379,
     week-cluster [+0.288, +0.471] (`out/r10/h2c_sunday.txt`), and still passes.
   - The CME 2026 Tokyo replication "ES +0.30*" becomes ES +0.27 [-0.01, +0.54]: no CME symbol now has a CI excluding
     0 (i.i.d.). B.0, B.2 and C.4 are updated.
2. **H2c CIs mislabelled: corrected.** The B.2 footnote called the H2c CIs "day-block bootstrap". They are i.i.d.
   day resamples within each DST class (the deviation disclosed in C.4). The footnote now says so, the NQL rows show
   both CIs, and the CME/FX/GC replications (3 mismatch weeks) are labelled descriptive.
3. **"Front-loaded extremes beyond the clock": an overclaim, corrected (B.3, C.5).**
   - E8's benchmark of 0.659 is a constant-variance random walk.
   - A random walk that follows the NQL minute-of-day variance clock gives 0.750 at 09:30 (0.766 tick-rounded), and
     one that follows each window's realised minute variance gives 0.763 (0.775). Observed: 0.757.
   - At 09:40 the benchmarks give 0.688-0.711 against 0.713 observed (`out/r10/rw_hetero.txt`).
   - The front-loading is what the clock predicts, so it is not evidence of an excess.
4. **P1a power overstated: corrected (B.1, B.0, D.1).**
   - The report said 4-5 pp per session type "would have been detected".
   - From the bootstrap SEs, 80% power at the Holm level needs 6.5-8.7 pp per session/OR/ON type on 5m/15m and
     8.1-13.2 pp on 60m (`out/r10/p1a_mde.txt`).
   - The null is real but bounded: per-type effects up to about 5 pp are not excluded.
5. **Week-level dependence of PW/PM: checked, holds.**
   - A week-cluster bootstrap of PW - PD (`out/r10/p1b_weekclust.txt`) widens the CIs only a little: NQL 15m OOS
     [+1.9, +17.1], CME 1h OOS [-24.4, -4.4] (22 weeks with PW events), and IS spans 0 everywhere. P1b still fails.
   - The CME 1h reversal stays nominally significant. It is one of many contrasts, the IS estimate is -1.8, and the
     report rightly does not act on it.
6. **Overlapping samples.**
   - Part 1 resamples per-day sums in day blocks of ceil(H in days)+1, so windows that span blocks are a residual risk
     only for PW/PM (#5).
   - Part 3 uses day-cluster SEs, and a 5-day block bootstrap gives the same CIs (R10.4).
   - H2c now has week-cluster CIs. No i.i.d. CI drives a verdict.
7. **H2a is partly tautological: note added (B.2).** Chart bars are built from the same 1-minute bars as the truth,
   so "exact when both boundaries are bar boundaries" holds by construction. The 0 errors in 33,297 instances check
   the code. The empirical content is the off-boundary error rate, and its transfer to TradingView depends on the bar
   anchor (D.5).
8. **Pine intrabar limit: wording corrected (B.2 item 3).** Per the Limitations page, the plan's intrabar limit is
   100K on non-professional plans, 125K on Expert and 200K on Ultimate. `calc_bars_count` defaults to the available
   chart bars and does not default to 100,000.
9. **What "Tokyo time" means.** Japan has no DST, so Tokyo anchoring equals UTC anchoring (and Seoul anchoring). H2c
   separates it from New York time, not from UTC. I checked two confounds:
   - Sydney co-opening (ASX opens together with Tokyo under Australian standard time): +0.375 [+0.278, +0.473] with
     AU standard time vs +0.390 [+0.265, +0.523] with AU DST.
   - Season: using only February-April and October-December dates gives +0.357 [+0.238, +0.476].
   Neither confound explains the effect (`out/r10/indep_p2.txt`).
10. **Cash-open mechanism: note added to D.3.** For a driftless Brownian path, the exit probability depends only on
    the integrated variance, which the two-sided null already contains. The +6 to +8 pp it leaves therefore cannot be
    "variance timing inside the window". What is established is the size of the excess and that it has no direction
    (H3c). Its cause is open.
11. **Minor fixes.** The P1a range minimum is -2.35, so B.0 now says -2.3, not -2.4. Rounding elsewhere checks out.

**Not re-checked by R10:**
- the C.8 post-hoc analyses (the hourly re-score and the OR - SW pattern);
- the per-instrument CME 1m, CME 1h and BTC Part 1 cells beyond reading the CSVs;
- the GC repair rule itself;
- the Part 4 template text, which makes no data claim beyond B.2-B.3.

### R10.6 Verdict

**CONFIRMED WITH CORRECTIONS.**
- Every headline number reproduces. Part 1 (one cell family), H2b, H2c, H2d and H3a reproduce exactly with
  independent code, and Parts 2-3 reproduce byte-for-byte on an unchanged re-run.
- Part 1 has no look-ahead or leakage. Part 3's only look-ahead lies inside the pre-registered H3a null, and the causal
  H3b neutralises it.
- The corrections are: the DST-class bug (Tokyo +0.384 -> +0.379; the CME ES Tokyo replication is no longer
  significant), the mislabelled H2c CIs, the "front-loaded beyond the clock" overclaim, the overstated P1a power,
  Pine-limit wording, and one rounding.
- No B.0 verdict changes: P1a, P1b and P1c are not supported; H2a, H2b and H2c are supported (H2a partly by
  construction); H3a and H3b are supported; H3c is not supported; H3e is inconclusive.
- The engine guidance in D.1-D.4 stands, with two qualifications:
  - "Zero level-type weight" means no detected effect, with per-type effects below about 5-8 pp not excluded.
  - The cash-open window is a no-direction volatility flag whose residual cause is unidentified.
