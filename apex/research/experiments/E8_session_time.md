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
