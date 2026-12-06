# ref_s6_sessions · usage card (BUILD_PLAN S6 parity reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s6_sessions.py` (library + CLI), tests `tests/test_ref_s6_sessions.py`, Pine twin `tests/fixtures/s6_probe.pine`, event fixture `tests/fixtures/s6_events3.txt` with its hand-derived expected bars `tests/fixtures/s6_events3.expected.json`.
- **For:** the S6 step writer (BUILD_PLAN S6 "M12 Sessions and M14 Events", split S6a sessions | S6b breaks + events), S9 (slot index for the M09/M10 slot tables), S13 (k_j for CRR′, THIN_WINDOW, events) and Phase 6 SUT-R (VALIDATION_PLAN §1.1; pure functions with ARCH names).
- **Written:** 2026-12-05 by the S6 test-support agent (BUILD_PLAN process rule 6). Resumed from a partial attempt that a sync commit (3e9e3dc) had swept in; this pass verified it against ARCH and completed it.
- **Verified:** 2026-12-06 by an independent verifier, who did not write it (section 8). A second implementation written from the S6 card, ARCH and MATH only (wall-clock membership, pandas bounds, R7 from the raw 5m bars, break offsets by bar stepping, events by a plain loop) equals the reference on all 15 compared columns of NQ 1h, NQ 1h + R7 + events, ES 5m + events and NQ 5m. Two defects were fixed:
  1. **Break boundary.** A break is in the plan iff it **starts** at or after the bar's `time_close` (ARCH §11.2, MATH F-24, this card, and E12's fixed sketch). The first version used the break's end, so a break already in progress counted too. On NQ 1h this changed one bar, 2026-03-18 17:00 ET (a print inside the halt): `brkK1` is now 23, not 0. That run's `brkN`, `brkK2`, `brkK3` and `brkT` change on the same bar.
  2. **CME template.** Futures get the CME template only on a CME, CBOT, COMEX or NYMEX prefix (ARCH §17.5, A-42). The first version gave a EUREX symbol the CME halts and the thin window.
  - Three acceptance bullets had no reference output, and now have one: the NQ 5m boundary fixture, the non-CME futures symbol (`--symbol-info`), and the rejected-lines fixture (`evParsed`, `evRejected`, `tests/fixtures/s6_events_bad.txt`).
- **Independence:** written from ARCH §3.1 rows 12 and 14, §11.2-§11.3, §15 rules 6, 7 and 9, §16.1 R7, §17.2-§17.3, §17.5 and the red-team sections; MATH F-17, F-23, F-24, F-25, F-58 and AI-13; E8 (B.2, B.4, D.2; `e8_p2_membership.py`), E12 C5 and its R10 sketch `m22_tradeability_sketch.pine`, E4 `tod_bucket`; `run_pinets.mjs` and the PineTS 0.13.1 sources it calls (`security_lower_tf.ts`, `Core.ts` timestamp, `inputProxy.ts`); the docs mirror (`concepts/time.md` lines 130 and 182: IANA zones carry DST; `Functions.md` `timestamp()` at line 16901). `apex/APEX_ULTIMATE.pine`, its snapshots and `indicators/dol_engine.pine` were **not** read.

## 1. What the S6 card compares, and what this reference supplies

| S6 acceptance bullet | Reference output | Check |
|---|---|---|
| "exact-flagged session highs and lows equal the E8 Python reference on ES 5m and NQ 1h" | `sessFinHx`, `sessFinLx` (value only when EXACT), `sessFinCode` (session and method) | `compare_pinets.py --exact`; the reference itself equals E8's 1-minute truth on every EXACT instance (section 6) |
| "DST weeks in March and November show correct home-zone boundaries" | `sessIn` (bar-open membership bits, every bar), plus `sessFin*` on the DST days | exact on every bar of NQ 1h (switches 2025-03-30 UK, 2025-10-26 UK, 2025-11-02 US, 2026-03-08 US, 2026-03-29 UK) and ES 5m (2026-03-08, 2026-03-29). ES 5m has no November data. |
| "predicted CME daily halts and weekends match the observed > 30-minute gaps in NQ 1h on ≥ 99% of days (unpredicted holidays listed)" | `brkK1` (and `brkN`, `brkK2`, `brkK3`, `brkT`) | `ref_s6_sessions.py --check-pinets OUT.json` runs the gap rule on the **Pine's** `brkK1` plot (rule in section 2.4); also exact parity with the reference |
| "boundary fixture: on NQ 5m every bar that closes at 17:00 ET (the 16:55 bar; on NQ 1h the 16:00 bar) has that day's halt in its plan with k = 0, and the Friday bar has the weekend" | `brkK1`, `brkT` (T1 = the hundreds digit: 1 halt, 2 weekend) on `NQ_5m` (all bars) and `NQ_1h` | exact parity on `ref_s6_sessions_NQ_5m`. In the reference, all 60 bars at 16:55 on NQ 5m (11 of them Fridays) and all 265 bars at 16:00 on NQ 1h (52 Fridays) have k1 = 0 with the right type (tested) |
| "a non-CME futures symbol (`--symbol-info … r10c_sym_eurex.json`) gets no CME template: no halt, thin multiplier off, gap risk INCOMPLETE" | `brkN`, `brkK1..3`, `brkT` all na; `thinWin` 0 | exact parity on `ref_s6_sessions_NQ_5m_b1500_eurex`, from the same `--symbol-info` file. `slotIdx` is na here too (DESIGN-SILENT: no template means no home zone). Leave it out of this comparison |
| "an event fixture with one malformed line and one unknown tier letter reports m = 2 rejected and applies no window for either" | `evParsed` = 1, `evRejected` = 2, `ev`, `evList` | `tests/fixtures/s6_events_bad.txt` (one valid A line; `CPI 2026-02-12 08:30 A`; `2026-02-13 10:00 F`, E12's old FOMC letter); exact parity on `ref_s6_sessions_ES_5m_evbad`. Only the valid line's windows appear, and `ev` is 0 on every bar from 2026-02-12 on (tested) |
| "a three-event fixture marks exactly the expected decision and entry bars" | `ev` (packed), `evList`; or the four event columns | a PineTS run with `--inputs` holding `s6_events3.txt`, exact parity with the `ev3` references; the reference equals the hand-derived `s6_events3.expected.json` |
| "G5 IDENTICAL on session-level plots" | — (harness gate) | every reference output is causal (prefix-invariant, tested), so a G5 difference is a Pine problem |
| Interfaces `slotIdx`, `thinWin`, `evState*`, `evList`, `evParsed`, `evRejected` | `slotIdx`, `thinWin`, `evList`, `evParsed`, `evRejected` | exact |
| Calendar levels R4-R6, OR15/30 (OFF), v2 removals, L-TIME lint | — | not covered here (S4's reference covers PD/PW/PM) |

## 2. What S6 must add to the Pine (the semantics the reference implements)

### 2.1 Sessions (ARCH §3.1 row 12, §15 rules 6-7, §16.1 R7; MATH F-23; E8 D.2)

- **Windows** in their home zones, per **local date of the bar's open in that zone**: Asia 09:00-13:00 `Asia/Tokyo` (id 1), London 07:00-10:00 `Europe/London` (id 2), NY AM 09:30-12:00 (id 3) and NY PM 13:30-16:00 (id 4) `America/New_York`. Bounds S, E = `timestamp(tz, year(time, tz), month(time, tz), dayofmonth(time, tz), hh, mm)`; each window is [S, E).
- **Membership `sessIn`** = Σ 2^(id−1) over the sessions with S ≤ `time` < E (E8 A1, bar-open). It is 0 or more on every bar and never na.
- **Straddle** (F-23): a bar straddles a boundary b iff `time` < b < `time_close`. A bar **overlaps** an instance iff `time` < E and `time_close` > S.
- **Value** of an instance = max/min over the overlapping bars:
  - a bar that straddles no boundary contributes its high and low;
  - a straddling bar **with** R7 intrabars contributes the max/min of its intrabars whose **open** is in [S, E) (§15 rule 7);
  - a straddling bar **without** intrabars contributes its high and low only if it is an A1 member (`time` ≥ S).
- **Method** (per instance): 2 = EXACT on the chart grid (no overlapping bar straddles S or E); 1 = EXACT via R7 (every straddling bar had intrabars); 0 = APPROX (at least one straddling bar had none).
- **Finalisation** (§15 rule 6): on the **first bar with `time_close` ≥ E**. That is the bar containing E (`time` < E ≤ `time_close`), or, after a data hole, the first bar after E. Recorded lags on NQ 1h: 0 min on every finalised instance except Asia of Tokyo date 2025-11-28 (4,080 min: the data has no bars from Thanksgiving 22:00 ET to Sunday 18:00 ET). Three more instances with a delayed end (NY PM 2025-07-03 and 2025-12-24, NY AM 2026-04-03; early closes) have no value and finalise nothing (`fin_lag_min` and `no_value` in the instance table).
- **No value** (no A1 member and no intrabar inside [S, E), e.g. an early close; NQ 1h: 1 NY AM and 2 NY PM instances): by default the instance **finalises nothing** (DESIGN-SILENT; `--params '{"empty_instances": "na"}'` emits na instead).
- **ltfTf:** ARCH §16.1 R7 sets 30 for the :30 boundaries, never above the chart TF. On 5m every boundary is on the grid, so R7 is never read (ES 5m: 243 instances, all method 2). On NQ 1h, NY AM and NY PM start at :30 and are straddled on every day: they are EXACT only through R7, from 2026-01-20 on, where `NQ_5m` exists. In a G4 run (no `--lower`) they are all APPROX.

### 2.2 Slot index and THIN_WINDOW (MATH F-17, F-24; E4 `tod_bucket`; E12 C3)

- `slotIdx` = floor((60·hour(`time`, z) + minute(`time`, z)) / m), with m = 30 on charts below 1h, 60 on 1h, and na above 1h. z = `America/New_York` for the CME, FX and equity templates and `Etc/UTC` for crypto. The values are 0-47 on 5m and 0-23 on 1h.
- `thinWin` = 1 iff the template is CME and 16:00 ≤ the bar's open time in ET < 18:00, else 0 (never na).
- **Template** from `syminfo.type` and `syminfo.prefix` (ARCH §17.5, A-42):
  - futures → CME only when the prefix starts with CME, CBOT, COMEX or NYMEX (`CME_MINI`, `CBOT_MINI` included); other futures → no template;
  - forex → FX; crypto → CRYPTO; stock/fund/dr/index → EQUITY (this type map is DESIGN-SILENT).
  - NQ, ES, YM, GC and CL under the harness presets are CME. The EUREX fixture has no template: all `brk*` na, `thinWin` 0, `slotIdx` na.

### 2.3 Break calendar and k_j (MATH F-24, F-58, AI-13; ARCH §11.2; E12 C5 + R10 pass 3)

- **Intervals [B_s, B_e)** in `America/New_York`:
  - CME: daily halt Mon-Thu 17:00-18:00 (type 1) and the weekend Fri 17:00 → Sun 18:00 (type 2);
  - FX: weekend Fri 17:00 → Sun 17:00 (type 2);
  - equity: overnight Mon-Thu 16:00 → 09:30 (type 3) and Fri 16:00 → Mon 09:30 (type 2);
  - crypto: no breaks (`brkN` = 0); unknown template: all `brk*` are na.
  - Holidays and early closes are not predicted.
- **Origin** T0 = `time_close` of the decision bar t (the FAST entry bar's nominal open, ARCH §11.3). A break is **ahead** iff B_s ≥ T0: it starts at or after the bar's close (ARCH §11.2, MATH F-24).
  - The rule is inclusive, so the bar that closes at 17:00 counts that day's halt with k = 0 (E12 R10 pass 3).
  - A break already in progress at T0 is not this plan's. Example: the NQ 1h print inside the halt on 2026-03-18, whose bar opens at 17:00 ET; its first break is the next day's halt, k1 = 23.
  - `--params '{"ahead_rule": "end"}'` reproduces the first version's B_e ≥ T0.
- **k_j** = ⌈max(0, TT(B_s) − TT(T0)) / Δ⌉, where TT is trading time: calendar time minus all template breaks before it. k_j is the number of bars held before break j: bar t + k_j is the last bar before the break.
- **In (t, t + H]** iff 0 ≤ k_j ≤ H − 1 (the reopen bar t + k_j + 1 is inside the horizon). H = 60 on 5m and 1h (ARCH §17.2 Day Trading, Horizon Auto); 20 on 15-30m.
- **Outputs:**
  - `brkN` = the number of breaks in (t, t + H] (not capped; ≤ 3 observed);
  - `brkK1..3` and `brkT1..3` = the first three, nearest first, na when absent;
  - `brkT` = 100·T1 + 10·T2 + T3 (absent = 0).
- **Worked case** (test, CME 1h, EST week):
  - Mon 16:00 bar: k1 = 0, halt;
  - Mon 15:00 bar: k1 = 1;
  - Mon 18:00 bar: k1 = 22 and k2 = 45, `brkN` = 2 (the Thu halt is at 68 > 59);
  - Thu 18:00 bar: weekend at 22, then the Mon halt at 45;
  - Fri 16:00 bar: k1 = 0, weekend.

### 2.4 The gap acceptance rule (`gap_check_bars`; applied to the Pine's `brkK1` by `--check-pinets`)

- Bar i **predicts** a break iff `brkK1[i]` == 0. It **observes** one iff `time[i+1]` − `time_close[i]` > 30 min. The last bar is not judged.
- **Trading day** = the ET date of (`time_close` − 1 ms + 6 h) (CME Globex day, E8 B.4).
- A day **matches** iff prediction equals observation on all its bars.
- **Listed (excused) days** are the days with an observed gap that the **reference** template does not predict: holidays, early closes and data holes. When the Pine is checked, the listed days always come from the reference. A series that predicts nothing therefore cannot excuse every gap day (tested).
- **PASS** iff matched / unlisted days ≥ 0.99.
- A predicted break with no observed gap is never excused (a print inside a halt).

### 2.5 Events (ARCH §11.3; MATH F-25; E12 C5)

- **Parse.** Parse `input.text_area` once (on `barstate.isfirst`). Split on "\n", trim each line, and skip empty lines.
  - A valid line is `YYYY-MM-DD HH:MM T`, America/New_York, with T ∈ {A-FOMC, A, B} (case-insensitive).
  - Invalid dates, HH > 23, MM > 59 and any other tier are rejected.
  - Keep the first 200 valid lines in text order.
  - `evParsed` = the number kept ("n read"); `evRejected` = the number rejected ("m rejected"). Both are constant on every bar. Valid lines beyond 200 count in neither (DESIGN-SILENT; the summary's `dropped_over_cap`).
- **Windows** [e − pre, e + post): A-FOMC 5/120 min, A 5/45, B 2/15.
  - The POOR part of A and A-FOMC is [e − pre, e + 15 min).
  - An interval [a, b) is in a window iff a < e + post and b > e − pre.
  - Code: 2 POOR, 1 MARGINAL (the rest of an A window, or any B window), 0 none. Take the maximum over events.
  - This reproduces MATH EX-26 exactly (test).
- **Intervals checked:**
  - `evDecision` = [`time`, `time_close`);
  - `evEntry1` = [`time_close`, `time_close` + Δ);
  - `evEntry2` = [`time_close` + Δ, `time_close` + 2Δ).
- `evInH` = 1 iff some e ∈ (`time_close`, `time_close` + H·Δ] (calendar time, F-25).
- `ev` = 1000·evDecision + 100·evEntry1 + 10·evEntry2 + evInH.
- `evList`: 0 OK, 1 EMPTY (no valid line), 2 STALE (every event < the bar's open `time`; E12 sketch rule).

### 2.6 Required transient parity plots (15 plot counts; ARCH §16.2 allows ≤ 31)

Give each plot the title shown, so `--auto-map` maps it to the reference column. Use constant colours, list the plots in `STEP_LOG.md`, and remove them at S20. Plot each value **on the bar the reference names**, without `offset`.

| Pine title (exact) | Reference column | Unit | na rule; warm-up (0-based bar of the run) |
|---|---|---|---|
| `sessIn` | `sessIn` | bit set (1 Asia, 2 London, 4 NY AM, 8 NY PM) | never na; warm-up 0 |
| `sessFinHx` | `sessFinHx` | price | the finalised instance's high on its finalisation bar if EXACT (method ≥ 1), else na; warm-up from the sidecar (bars up to the finalisation of an instance the run started inside: ES 5m runs 13, NQ 1h 0) |
| `sessFinLx` | `sessFinLx` | price | as `sessFinHx` |
| `sessFinCode` | `sessFinCode` | 10·id + method (2 grid, 1 R7, 0 APPROX) | na except on finalisation bars. If the Pine keeps only EXACT/APPROX, plot `sessFinEA` (10·id + 1 EXACT / 0 APPROX) instead |
| `slotIdx` | `slotIdx` | slot | na above 1h |
| `thinWin` | `thinWin` | 0/1 | never na |
| `brkN` | `brkN` | count | na only for an unknown template |
| `brkK1`, `brkK2`, `brkK3` | same | bars | na when absent |
| `brkT` | `brkT` | 100·T1 + 10·T2 + T3 | 0 when no break |
| `ev` | `ev` | packed codes | never na |
| `evList` | `evList` | 0 OK / 1 EMPTY / 2 STALE | never na |
| `evParsed` | `evParsed` | count (n read) | never na; constant |
| `evRejected` | `evRejected` | count (m rejected) | never na; constant |

- **Optional (triage):**
  - `sessFinH`, `sessFinL` (every method, A1 value when APPROX);
  - the held levels `sessH_<k>`, `sessL_<k>`, `sessX_<k>` (k = asia, london, nyam, nypm): latest finalised instance, from its finalisation bar on, na before;
  - `evDecision`, `evEntry1`, `evEntry2`, `evInH`, `brkT1..3`.
- **Diagnostics only (never compared):** `gapObs`, `gapPred`, `sessS_<k>`, `sessE_<k>`.
- **Two instances on one bar.** If two instances finalise on the same bar, the `sessFin*` columns hold the one with the later E. This did not happen in any recorded run (`multi_finalisation_bars` = 0).

### 2.7 Harness facts the writer must know (found by running the probe)

1. **PineTS 0.13.1 crashes on the tuple form of R7 when a chart bar has no intrabars.**
   - The call is `[h, l, t] = request.security_lower_tf(syminfo.tickerid, "30", [high, low, time], ...)`.
   - `security_lower_tf.ts` (the scalar branch at the end) returns one empty array instead of a tuple of three. The run aborts with "RUNTIME/TRANSPILE ERROR … `i.size is not a function`".
   - It happens on every NQ 1h bar before 2026-01-20 (no `NQ_5m` there), and in every G4 run (no `--lower`).
   - The probe uses three scalar calls, `array<float> ibH = request.security_lower_tf(syminfo.tickerid, "30", high, ignore_invalid_timeframe = true)` and the same for `low` and `time`, and runs clean.
   - ARCH §16.1 budgets R7 as **one** call with 3 elements. The writer must either use the scalar form, recorded as a deviation (+2 calls, still 3 elements), or get the harness patched. **Decide; do not guess.**
2. `--inputs` JSON keys are the Pine **variable name** of the input (PineTS resolves `inputs[__inputId]`, then `inputs[__varId]`). The probe's `string evText = input.text_area("", "events")` takes `{"evText": "…"}`.
3. `time_close` = `time` + the chart TF on every bar (run_pinets `loadCandles`), including the bar before a session break.
4. With `--lower NQ_5m.csv.gz@5` the provider builds the 30m intrabars from 5m, anchored at the CME session open. That open (17:00 America/Chicago) is a whole UTC hour on every date, so the buckets are the UTC 30-minute grid. Each bucket's time is its first 5m bar (tested). PineTS returns the intrabars whose **open** lies in [`time`, `time_close`) (`security_lower_tf.ts`, the selection loop).
5. `timestamp(tz, …)` in PineTS uses the offset at the naive instant (`Core.ts`). It agrees with zoneinfo at every session boundary, CME break time and 08:30/10:00/14:00 on every day of 2025-2026 (tested; `--params '{"tz_rule": "pinets"}'` reproduces PineTS exactly).

### 2.8 Static checks PineTS cannot make (grep or desk check)

- No `time_tradingday`, `session.isfirstbar` or `session.islastbar` (BUILD_PLAN S6; ARCH §15 rule 9; PineTS R-2/R-3). No `time(timeframe, session)` dependence is required: `timestamp` bounds reproduce `sessIn` exactly.
- The event arrays are declared in §08 and parsed once; at most 200 entries (RT_pine P-6).
- No fixed ET offsets anywhere: every bound is `timestamp(<IANA zone>, …)`.

## 3. Commands

```bash
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref; P5=apex/APEX_TESTS/phase5; D=apex/validation/data
EV=$R/tests/fixtures/s6_events3.txt; EB=$R/tests/fixtures/s6_events_bad.txt
EU=apex/validation/python/experiments/E12_tradeability/r10/r10c_sym_eurex.json

# 1. references (about 1 s each; each writes out/<name>.csv.gz + .meta.json + .summary.json + .instances.csv.gz)
$PY $R/ref_s6_sessions.py --data NQ_1h --truth NQ_1m                           # = G4 NQ run (no --lower, no events)
$PY $R/ref_s6_sessions.py --data ES_5m --bars 8000 --truth ES_1m               # = G4 ES run
$PY $R/ref_s6_sessions.py --data NQ_1h --ltf NQ_5m --truth NQ_1m --events $EV --tag ltf_ev3   # R7 + events
$PY $R/ref_s6_sessions.py --data ES_5m --truth ES_1m --events $EV --tag ev3     # full ES 5m (March DST) + events
$PY $R/ref_s6_sessions.py --data NQ_5m                                          # boundary fixture (16:55 bars)
$PY $R/ref_s6_sessions.py --data NQ_5m --bars 1500 --symbol-info $EU --tag eurex # non-CME futures: no template
$PY $R/ref_s6_sessions.py --data ES_5m --events $EB --tag evbad                  # 1 valid, 1 malformed, 1 unknown tier

# 2. PineTS runs: the G4 runs are reused ($P5/out/S6_NQ60.json, $P5/out/S6_ES5.json). Five extra runs:
$PY -c "import json;print(json.dumps({'evText':open('$EV').read()}))" > $P5/out/s6_events3.inputs.json   # key = YOUR variable name
$PY -c "import json;print(json.dumps({'evText':open('$EB').read()}))" > $P5/out/s6_events_bad.inputs.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/NQ_1h.csv.gz --tf 60 --symbol NQ \
     --agg session --lower $D/NQ_5m.csv.gz@5 --inputs $P5/out/s6_events3.inputs.json --out $P5/out/S6_NQ60_ltf_ev3.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/ES_5m.csv.gz --tf 5 --symbol ES \
     --agg session --inputs $P5/out/s6_events3.inputs.json --out $P5/out/S6_ES5_ev3.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/NQ_5m.csv.gz --tf 5 --symbol NQ \
     --agg session --out $P5/out/S6_NQ5.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/NQ_5m.csv.gz --tf 5 --symbol-info $EU \
     --agg session --bars 1500 --out $P5/out/S6_NQ5_eurex.json            # no --symbol: generic base + the file
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/ES_5m.csv.gz --tf 5 --symbol ES \
     --agg session --inputs $P5/out/s6_events_bad.inputs.json --out $P5/out/S6_ES5_evbad.json

# 3. parity (exact on every listed column; the warm-up comes from the sidecar). Exit 0 MATCH, 1 mismatch, 2 cannot compare.
EXACT=sessIn,sessFinHx,sessFinLx,sessFinCode,slotIdx,thinWin,brkN,brkK1,brkK2,brkK3,brkT,ev,evList,evParsed,evRejected
for pair in "S6_NQ60:NQ_1h" "S6_ES5:ES_5m_b8000" "S6_NQ60_ltf_ev3:NQ_1h_ltf_ev3" "S6_ES5_ev3:ES_5m_ev3" \
            "S6_NQ5:NQ_5m" "S6_ES5_evbad:ES_5m_evbad"; do
  $PY $R/compare_pinets.py --pinets $P5/out/${pair%%:*}.json --ref $R/out/ref_s6_sessions_${pair##*:}.csv.gz \
      --auto-map --exact $EXACT --report $P5/out/${pair%%:*}_parity.md
done
#    (if your titles differ: --map "Your Title=sessFinHx" ...; for a two-state flag map it to sessFinEA)
$PY $R/compare_pinets.py --pinets $P5/out/S6_NQ5_eurex.json --ref $R/out/ref_s6_sessions_NQ_5m_b1500_eurex.csv.gz \
    --auto-map --exact sessIn,thinWin,brkN,brkK1,brkK2,brkK3,brkT --report $P5/out/S6_NQ5_eurex_parity.md   # slotIdx: DESIGN-SILENT

# 4. gap acceptance on the Pine's own brkK1 (BUILD_PLAN: >= 99% of days, holidays listed). Exit 0 PASS, 1 FAIL, 2 cannot check.
$PY $R/ref_s6_sessions.py --data NQ_1h --out $SP/s6chk.csv.gz --quiet --check-pinets $P5/out/S6_NQ60.json   # --k1-title if renamed

# 5. self-tests (35 tests, ~50 s including two PineTS probe runs)
$PY $R/tests/test_ref_s6_sessions.py
```

- **`--params` switches** (each one names a non-ARCH reading, for triage only):
  - `k_rule` "calendar": MATH F-24 literal ⌈(B_s − T0)/Δ⌉;
  - `exact_rule` "grid": E8 B.2's grid test;
  - `empty_instances` "na";
  - `accept_f_alias` (E12's tier F);
  - `unknown_tier_as_a` (E12's fallback);
  - `cme_requires_prefix` false (E12's pre-R10 type-only rule; the default true is ARCH §17.5);
  - `ahead_rule` "end" (B_e ≥ T0: a break in progress still counts; the default "start" is ARCH §11.2);
  - `tz_rule` "pinets";
  - `template` (CME|FX|CRYPTO|EQUITY|null);
  - `H`.

## 4. Tolerances (from the card) and expected results

- **Gate.** Every compared column must match exactly (`--exact`), and na must equal na.
  - The session values are copies of data prices (max/min only), so there is no float tolerance to spend.
  - Every other column is an integer code.
  - The warm-up is per column from the sidecar: 0 for everything except the `sess*` value columns on runs that start inside a session (ES 5m: 13 bars).
- **Gap rule:** PASS (share of unlisted days ≥ 0.99). Event fixture: 0 mismatches.
- **Evidence for the expected results.** `tests/fixtures/s6_probe.pine` is an ARCH-written Pine twin covering `sessIn`, `slotIdx`, `thinWin`, the NY AM H/L/method with R7, and the event columns. These are its PineTS 0.13.1 runs against this reference, 2026-12-05, all exact:

| Run | Columns | Verdict |
|---|---|---|
| NQ 1h, all 6,271 bars, `--lower NQ_5m@5`, events via `--inputs` | `sessIn slotIdx thinWin evDecision evEntry1 evEntry2 evInH evList` | MATCH, 50,168 values |
| same run, NY AM `sessFinH/L/Code` (273 finalised instances: 61 R7, 212 APPROX, 1 empty skipped) | 3 | 0 mismatches |
| ES 5m `--bars 8000` (G4), events via `--inputs` | the 8 columns above | MATCH, 64,000 values; NY AM 29 instances 0 mismatches after the 13-bar warm-up |

- **What a mismatch means** (the usual causes):
  - `sessIn` differs only in DST weeks: a fixed offset, or the bounds taken from the chart's or the exchange's date instead of the session zone's local date.
  - `sessFin*` one bar late on NQ 1h: v2's lag (finalising on the first bar after E instead of the bar that contains it).
  - `sessFinCode` method 2 where the reference has 1 or 0: the straddle test is missing.
  - EXACT values differ on NY AM/PM: intrabars before S or after E were included.
  - `brkK1` off by one at the halt: `time_close >= halt` instead of `time_close <= halt` (B_s ≥ T0, E12 R10.4c), or T0 = `time` instead of `time_close`.
  - `brkK1` 0 on a bar inside a break (NQ 1h 2026-03-18 17:00 ET) where the reference has the next break: the Pine tests the break's end, not its start. Confirm with `ahead_rule` "end".
  - `brk*` not na, or `thinWin` 1, on the EUREX run: the template ignores `syminfo.prefix`. Confirm with `cme_requires_prefix` false.
  - `evRejected` 1 instead of 2 on the bad fixture: tier "F" read as FOMC (E12's alias; `accept_f_alias`), or the malformed line parsed by a lenient split.
  - `brkK2/3` too large by the halt length: F-24's literal calendar formula. Confirm with `k_rule` "calendar".
  - `evInH` on the event bar itself: E12's `[time_close, …)` instead of F-25's `(time_close, …]`.

## 5. Known differences (each one is named, so it can be triaged)

| Kind | Difference | How it is handled |
|---|---|---|
| Experiment code (ARCH wins) | E8's truth uses Panama-adjusted 1m bars and a ≥ 60% coverage filter; ARCH has neither, and Pine sees raw prices | Every overlapping bar counts. The truth cross-check uses the data lab's clean, unadjusted 1m file and applies the 60% filter only to choose which days to compare. E8 A1 = method 0, A5 = the R7 value; A2-A4 are not ARCH rules and are not implemented |
| Experiment code (ARCH wins) | E8 B.2 item 2 states exactness as a grid test; F-23 states it per bar ("no bar straddles") | F-23 is implemented. They differ only when a straddling bar is missing (`exact_rule` "grid") |
| MATH vs ARCH | F-24's literal k_b = ⌈(T_b − T_e)/Δ⌉ counts calendar time; ARCH §11.2 and F-24's own gloss say "bars held before the break" | Bars (trading time) are implemented. Both agree on k1; k2/k3 differ by the earlier breaks' length (`k_rule` "calendar") |
| E12 sketch vs ARCH | The sketch checks one combined window [`time`, `time_close` + Δ), handles the next halt only, tests e ∈ [`time_close`, …), maps "F" to FOMC and reads unknown tiers as A | ARCH's separate evDecision/evEntry1/evEntry2, up to 3 breaks, F-25's (`time_close`, …], tier "A-FOMC" only, unknown tiers rejected (each switchable in `--params`) |
| DESIGN-SILENT | the empty instance (finalise nothing vs na); two instances finalising on one bar; the parser's edge cases (extra spaces, lower case); the `syminfo.type` → template map; an event exactly at a bar open for STALE | Defaults named in section 2. The fixture uses canonical lines only |
| Harness | R7 tuple crash (2.7 item 1) | the writer decides; the probe shows the scalar form works |
| ARCH residual (verifier) | ARCH's break rule (B_s ≥ `time_close`) skips a break already in progress when a bar straddles the break start: a CME 4h bar 14:00-18:00 ET, or the 15:30 bar of a 1h RTH equity chart (harness `time_close` = `time` + tf). The reopen gap still acts on that plan. No S6 acceptance dataset has such bars | implemented as ARCH; `ahead_rule` "end" counts the break in progress with k = 0. Owner: lead architect (and S13, whose CRR′ uses k_j) |
| DESIGN-SILENT (verifier) | `slotIdx` for a symbol with no template (non-CME futures) | na (no home zone). A Pine that falls back to `syminfo.timezone` or ET differs only there; it is not part of any S6 bullet |
| Data lab | NQ 1h 2026-03-18 17:00 ET: a 1-volume bar inside the halt | the one failing unlisted day (gap share 0.9962, PASS) |
| Data lab | 11 NQ 1h trading days with unpredicted gaps (holidays and early closes) | listed (section 6). The template does not predict holidays (BUILD_PLAN S6) |


### Design rulings that fix the governing setting (ARCH §20.2, 2026-12-06)

The S6 Pine and its review follow these settings. The FOLLOW-UP for S6 in `apex/APEX_TESTS/phase5/STEP_LOG.md` lists them for the reviewer.

| Ruling | Governing setting | Was |
|---|---|---|
| **R-26** break membership | **`ahead_rule` "end"**: a break belongs iff B_e ≥ `time_close` and B_s < the horizon end; a break in progress at the close has k = 0, N = 1 (MATH F-24, F-58 and ARCH §11.2 corrected) | default "start" |
| **R-27** k_b | `k_rule` "trading" (unchanged default) | — |
| **R-25** HOLE | a gap net of the template's scheduled breaks > 4 h; no template → every > 4 h gap (MATH F-06) | — |
| **R-28** no template | `slotIdx` na (this reference's reading), π = pct_raw, no slot tables, RVOL and THIN na; REGISTRY SES-01 corrected | SES-01 said "slot from UTC" |
| **R-29** R7 | never the tuple form. Preferred: one call in the object form (`R7Bar.new(high, low, time)`, budget 8 / 60 unchanged); fallback: three scalar calls, as this card's probe uses (10 calls, recorded as a deviation). `ltfTf` = the largest TF dividing every session boundary in use and the chart TF (grid 30 / 15 / 60 reduced to its gcd with the chart TF); `timeframe.period` where no session is read | the tuple form |
| **R-30** design-silent | an empty instance finalises nothing; two instances finalising on one bar both finalise; the parser trims and collapses spaces, and tiers are case-insensitive; the type → template map of section 2; STALE iff every listed e < the bar's open time; F-23 per-bar exactness | — |
| **R-30** over-cap lines | **valid lines beyond 200 count as rejected** ("over the 200 cap") | counted in neither |

Code follow-ups: `ref_s6_sessions.py` default `ahead_rule` → "end"; `parse_events` counts the lines beyond 200 in `evRejected`. Then re-run the section 6 hashes, and the `ref_s13_risk` hashes that read `break_offsets`.

## 6. Recorded runs (re-run 2026-12-06 after the verifier fixes; ref_s6_sessions.py sha256 c13c26ec…, refcommon.py 6ffb6412…, probe 4700242b…)

### Inputs

| File | Rows used | sha256 |
|---|---|---|
| `apex/validation/data/NQ_1h.csv.gz` | 6,271 (2025-03-21T17:00Z … 2026-04-15T22:00Z) | d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74 |
| `apex/validation/data/ES_5m.csv.gz` | 16,786 (2026-01-20T15:55Z … 2026-04-15T23:25Z); `--bars 8000` ends 2026-03-02T19:30Z | f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c |
| `apex/validation/data/NQ_5m.csv.gz` (R7, from 2026-01-20; also the boundary and EUREX runs) | 16,787 (2026-01-20T15:55Z … 2026-04-15T23:25Z); `--bars 1500` ends 2026-01-28T02:50Z | 7f346d7125f659caf95f5b71ed669436c4ff3b6c73da55da795bdded2cdc72a5 |
| `apex/validation/data/NQ_1m.csv.gz`, `ES_1m.csv.gz` (E8 truth) | 83,919 / 83,924 | e07b7b0e3956f427… / 209a79b3cea38a26… |
| `tests/fixtures/s6_events3.txt` | 3 events | 0808fcb23b94e0ca26bcbad32a1b821b57c7fdf94374034a197fd5fc67908938 |
| `tests/fixtures/s6_events_bad.txt` | 1 valid, 2 rejected | 28f0e448c6419cd369d6cae017d18bf74651c73557f2b72cdb1a68aba48c988e |
| `apex/validation/python/experiments/E12_tradeability/r10/r10c_sym_eurex.json` | `--symbol-info` (type futures, prefix EUREX) | (repo file) |

### Outputs (git-ignored, in `out/`; 48 columns each)

Every hash changed from the 2026-12-05 runs because `evParsed` and `evRejected` were added. Apart from those two columns, the values changed only on NQ 1h 2026-03-18 17:00 ET (the break boundary fix).

| Reference | Rows | Output sha256 |
|---|---|---|
| `ref_s6_sessions_NQ_1h` | 6,271 | 19a145ef15b7ab219da581471ba53d39ded1bb007a6e6b286496298788b8bdeb |
| `ref_s6_sessions_ES_5m_b8000` | 8,000 | f544a4c6a30888e0614988a5b15b0df7b2b9dac950795c41ffa0b93f2ef855d1 |
| `ref_s6_sessions_NQ_1h_ltf_ev3` | 6,271 | a010b57a51f967474966acc168e81523666847fb1d2efa7c26153e5ba5054db4 |
| `ref_s6_sessions_ES_5m_ev3` | 16,786 | 9dfa749448c0012a794cdc7b995f5a3b55aad68dffe315c155b99d1e06d9a03e |
| `ref_s6_sessions_NQ_5m` (boundary fixture) | 16,787 | 743d81e4be180d13fa1e020f6950886422be0d06b783e774eaad2b8e3ab838b9 |
| `ref_s6_sessions_NQ_5m_b1500_eurex` | 1,500 | b6449bc71ecfb64d96b19465819d8c55488cb841c1d0f6eb4321c1e28ec244b6 |
| `ref_s6_sessions_ES_5m_evbad` | 16,786 | ad1a8646f8fd34f67e762e8c2c192b1bb9e8d9b1d6a7884ecdc2868a4d13b5f0 |

### Key statistics

**Session instances** (finalised; grid / R7 / APPROX / no value):

| Run | Asia | London | NY AM | NY PM |
|---|---|---|---|---|
| NQ 1h (G4, no R7) | 275: 275/0/0 | 274: 274/0/0 | 274: 0/0/274, 1 no value | 267: 0/0/267, 2 no value |
| NQ 1h + R7 | same | same | 0/61/213 | 0/60/207 |
| ES 5m b8000 | 29 grid | 29 grid | 30 grid (1 partial: the run starts 10:55 ET) | 28 grid (the run ends at 14:30 inside the last instance) |
| ES 5m full | 61 grid | 61 grid | 61 grid (1 partial) | 60 grid |

**E8 truth** (1m bars whose open is in [S, E); every EXACT instance on a ≥ 60%-coverage day inside the 1m span):
- NQ 1h + R7: Asia 61/61, London 61/61, NY AM 60/60, NY PM 60/60.
- ES 5m full: 61/61, 61/61, 60/60, 60/60.
- ES 5m b8000: 29/29, 29/29, 29/29, 28/28.
- APPROX (A1) on NQ 1h without R7 equals the truth on only 11/60 (NY AM) and 29/60 (NY PM) days. This is E8's "A1 wrong on 50-95% off the grid", and why the acceptance compares EXACT values only.

**Gap acceptance** (bar rule):
- NQ 1h: 276 trading days, 11 listed, 264 matched; 264/265 unlisted days = **0.9962 → PASS**. 265 bars predicted, 275 observed, 264 both. Before the break boundary fix, 266 were predicted: the 17:00 print also predicted the halt.
  - Listed days: 2025-05-26, 06-19, 07-03, 07-04, 09-01, 11-27, 11-28, 12-24; 2026-01-19, 02-16, 04-03.
  - Failing unlisted day: 2026-03-18. The data has a print inside the halt, so the 16:00 bar predicts the halt but sees no gap.
- ES 5m full: 63 days, 2 listed (2026-02-16, 04-03), 1.0000 PASS.
- ES 5m b8000: 30 days, 1 listed, 1.0000 PASS.
- NQ 5m (boundary run): 63 days, 3 listed (2026-02-16; 2026-03-18, whose 17:00 print is followed by a 55-minute gap; 2026-04-03), 1.0000 PASS.
- The interval-level diagnostic `gap_check` agrees: predicted 262/279, observed 262/275 on NQ 1h, with every unmatched predicted break inside a longer holiday gap except 2026-03-18.

**Breaks:**
- NQ 1h: `brkN` ∈ {2: 2,472 bars, 3: 3,799} (H = 60 bars ≈ 2.5 trading days). `brkK1` type: halt on 5,055 bars, weekend on 1,216.
- NQ 5m: 60 bars at 16:55 ET, all with k1 = 0: 49 halts and 11 weekends. NQ 1h: 265 bars at 16:00 ET, all with k1 = 0, 52 of them weekends.
- NQ 5m `--bars 1500` EUREX: template none. `brk*` are na and `thinWin` is 0 on all 1,500 bars, against 360 bars with a break in H and 72 thin bars under CME.
- ES 5m full: `brkN` ∈ {0: 13,174, 1: 3,612}; halt 2,952, weekend 660.

**Slots and THIN_WINDOW:**
- NQ 1h: 24 distinct slots (0-23); `thinWin` 266 bars.
- ES 5m full: 46 distinct slots (0-47; the 17:00-18:00 halt slots 34 and 35 are empty); `thinWin` 720 bars.

**Events** (fixture, `ev3` runs):
- ES 5m: evDecision POOR 8 bars, MARGINAL 31 (the same counts for evEntry1 and evEntry2); evInH 180 bars; STALE from 2026-03-11 10:05 ET on (6,908 bars).
- NQ 1h: POOR 3, MARGINAL 4 (each column); evInH 174; STALE 576.
- The G4 runs have no events: `evList` = 1 (EMPTY) on every bar, `ev` = 0, and `evParsed` = `evRejected` = 0.
- Bad fixture (ES 5m `evbad`): `evParsed` 1, `evRejected` 2. Only the 2026-02-11 08:30 A window appears: POOR 4 bars and MARGINAL 6 per column, evInH 60. `ev` = 0 from 2026-02-12 on. STALE from 2026-02-11 08:35 ET (12,398 bars).

**DST, home-zone starts in ET** (NQ 1h instance table, all grid-exact):

| Switch | London before → after | Asia before → after |
|---|---|---|
| UK 2025-03-30 | 03:00 EDT (mismatch) → 02:00 | 20:00 EDT → 20:00 |
| UK 2025-10-26 | 02:00 EDT → 03:00 EDT (mismatch) | 20:00 → 20:00 |
| US 2025-11-02 | 03:00 EDT → 02:00 EST | 20:00 EDT → 19:00 EST |
| US 2026-03-08 | 02:00 EST → 03:00 EDT (mismatch) | 19:00 EST → 20:00 EDT |
| UK 2026-03-29 | 03:00 EDT → 02:00 EDT | 20:00 → 20:00 |

## 7. Tests

`tests/test_ref_s6_sessions.py`: 35 tests, all pass (2026-12-06, about 50 s). The verifier added five: a break in progress is not ahead; the CME-prefix template; the rejected-lines fixture; the NQ 5m / NQ 1h boundary fixture; the EUREX symbol through `--symbol-info`. The dependent references' tests still pass after the fixes: S9 36, S11 41, S12 37, S13 47.

1. Hand-computed fixtures:
   - time zones across the US and UK switches, and the PineTS timestamp rule over 2025-2026;
   - the four session cases: grid exact; straddled start with and without R7; straddled end; a hole after the end, and an empty instance;
   - the slot index; THIN_WINDOW; the CME, FX and equity calendars; trading time; k_j and the H edge; F-24 literal vs bars;
   - the gap rule, including the loophole;
   - the parser, EX-26, and the evInH and STALE edges.
2. The three-event fixture against `s6_events3.expected.json` (hand-derived) on ES 5m and NQ 1h.
3. Data-lab checks:
   - EXACT = E8 truth on NQ 1h + R7 and on ES 5m;
   - gap acceptance on NQ 1h with the named holidays;
   - London and Asia ET hours in six DST weeks (NQ 1h) and NY AM/London on ES 5m;
   - prefix invariance on every compared column, and `--skip` equality after the warm-up;
   - the CME session open on the 30-minute grid.
4. CLI: the sidecar, and `--check-pinets` PASS, FAIL (a series that predicts nothing) and cannot check (data hash).
5. PineTS integration: `s6_probe.pine` on NQ 1h (R7 + events via `--inputs`) and ES 5m `--bars 8000`, exact.

## 8. Independent verification (2026-12-06)

1. **Second implementation.** `indep_s6.py` lives in the verifier's scratchpad and is not committed (its route is described here). It was written from the S6 card, ARCH §11.2-§11.3, §15 and §16.1, and MATH F-17 and F-23 to F-25, and does not import this module. It takes different routes on purpose:
   - membership by the local wall clock (pandas `tz_convert`), not by `timestamp` bounds;
   - bounds by `pandas.Timestamp.tz_localize`;
   - the R7 value straight from the raw 5m bars, not from 30m buckets;
   - k_j by stepping bars segment by segment, not by cumulative trading time;
   - F-25 as a plain loop.
2. **Result.** 0 mismatches on all 15 compared columns (`sessIn`, `sessFinH/L`, `sessFinCode`, `sessFinHx/Lx`, `slotIdx`, `thinWin`, `brkN`, `brkK1..3`, `brkT`, `ev`, `evList`) on four runs: NQ 1h; NQ 1h + R7 + three events; ES 5m + three events; NQ 5m. Before the break boundary fix, 5 columns differed on one NQ 1h bar.
3. **Hand checks** (NQ 1h unless named):
   - **US switch Sunday, 2025-11-02.** The first Asia bar is the 19:00 EST bar, against the 20:00 EDT bar on 2025-10-26. Tokyo 09:00 is 00:00Z on both days, so the DST state is taken at the bar's own instant.
   - **London across 2026-03-08 and 2026-03-29.** It starts at 02:00 EST, then 03:00 EDT (the mismatch weeks), then 02:00 EDT. It finalises on the bar that closes at 10:00 London time, code 22.
   - **Thu 2026-02-12 16:00 ET.** k = 0 (halt), 23 (Friday weekend), 46 (Monday halt); `brkT` 121; `thinWin` 1. The Friday 16:00 bar has k1 = 0 with the weekend, and the Sunday 18:00 bar has k1 = 22.
   - **Thanksgiving.** The Asia instance of Tokyo 2025-11-28 has bars 19:00-21:00 EST, then a hole. It finalises on the Sunday 18:00 bar with H/L = max/min of those three bars (25368.0 / 25324.75), code 12.
   - **NY AM and PM with R7 (2026-02-10, 03-10, 04-14).** The value is the max/min of the 5m bars in [09:30, 10:00) plus the 10:00 and 11:00 bars, and equals the 1m truth. APPROX (A1) would differ on 2 of the 3 NY AM days.
   - **The halt print, 2026-03-18 17:00 ET.** Under ARCH, k1 = 23 (the next day's halt); this was the defect.
   - **Events.** `s6_events3.expected.json` was re-derived for the 5m and 1h ranges of the FOMC, the A event and the B event, and equals the reference.
4. **Pine semantics checked in the docs mirror:**
   - `timestamp(timezone, …)` reads the calendar arguments in the given zone; IANA zones carry DST (concepts/time.md).
   - `request.security_lower_tf` returns an array of the intrabars in the chart bar, and returns na with `ignore_invalid_timeframe` when the chart TF is lower than the requested one (Functions.md).
   - `time` and `time_close` are the bar's open and close.

