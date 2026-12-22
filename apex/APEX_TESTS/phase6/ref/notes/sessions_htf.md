# SUT-R sessions and HTF (M12 Session Engine, M13 Higher-Timeframe Engine, M14 Intermarket & Events): notes

Provider files:
- `sutr_htf.py` (M13);
- `sutr_sessions.py` (M12, M14).

Tests:
- `tests/test_sutr_htf.py` (27 tests, 2 of them the verifier's regression tests);
- `tests/test_sutr_sessions.py` (47 tests).

Smoke runs:
- `tests/smoke_sutr_htf.py` (E0-E7 on real bars, then E0-E1 on 8 stress scenarios);
- `tests/smoke_sutr_sessions.py` (E0-E10 with the real M17, then E0-E1 on 14 stress scenarios).

Sources, all read only: ARCH, MATH, DOL, REG, BUILD_PLAN S4/S6 and the EVIDENCE_LEDGER. None of the following were
opened: the .pine, its snapshots, `indicators/dol_engine.pine`, the Pine harness outputs and the Phase 5 STEP_LOG.

## What it implements

| Function | Output | Source |
|---|---|---|
| `series_m13(ctx)` | `m13_*` arrays (see below) | ARCH §16.1 R1-R6 as `run_pinets.mjs --agg session`, `[1]` + lookahead_on. Built from `ref_s4_htf_levels` (HtfProvider, find_sec_context_idx, security_shift1, new_period "docs", tf_relation) and `ref_s5_structure` (pivots_f08, structure_internal, structure_swing). |
| `init_m13(ctx)` | `M13State` | the rows in force after auto-fit (AI-H1) |
| `step_m13(...)` | `M13OutX(M13Out)` | ARCH §4.2 E1; R-1 arrival form; R-11 (pdT/pwT/pmT, PivotEvent.row) |
| `series_m12(ctx)` | `m12_*` arrays (see below) | MATH F-17, F-23, F-24; ARCH §11.2, §15 rule 6. Built from `ref_s6_sessions` (session_levels, session_bounds_for_bars, slot_index, thin_window, break_offsets, aggregate_ltf). |
| `init_m12(ctx)` | `M12State` | the template (ARCH §17.5 group 5; R-30 map), TD rule, RHO_TPL key |
| `step_m12(...)` | `M12OutX(M12Out)` | ARCH §3.1 row 12; R-14 tdIdx/tdTpl; R-26/R-27/R-66 breaks |
| `init_m14(ctx)` | `M14State` | `ref_s6_sessions.parse_events` (R-30: trim, collapse spaces, tab = malformed, cap 200 with over-cap lines rejected) |
| `step_m14(...)` | `M14OutX(M14Out)` | ARCH §11.3; MATH F-25, EX-26; R-47 |

**`m13_*` arrays.**
- D/W/M levels: `pdH/pdL/pdT/pdNew/pdRel` and the same for `pw` and `pm`.
- Rows: per row k ∈ H/S/E, `rel{k}`, `t1{k}`, `new{k}`, `q{k}`, `s{k}` and `qWhy{k}`.
- Pivots of the H and S rows: `ph/phT/phC/pl/plT/plC{H,S}`.
- HTF FVG: `fvDir/fvTop/fvBot/fvT/fvC/fvA`.
- `m13_rung`.

**`m12_*` arrays.**
- Session membership: `sessIn`.
- Session finalisations: `fin{H,L,S,E,X}[2]_<asia|london|nyam|nypm>`, where X is the method (0 APPROX, 1 R7, 2 GRID) and slot 2 holds a second instance of the same session.
- `slotIdx` and `thinWin`.
- Breaks: `brkN` and `brkK1-3` / `brkT1-3`.

All series names carry the module prefix, which keeps ARCH principle 9 (one owner per series). No REQUIRED_SERIES entry is needed.

**Interfaces filled (README, "Interfaces the integrator files must now fill").**

| Field | Value |
|---|---|
| `M12Out.tdIdx` | `trading_day_index(bar.time, tdTpl)` |
| `M12Out.tdTpl` | "CME" / "FX" / "EQUITY" / "CRYPTO" or None |
| `M13Out.pdT/pwT/pmT` | int, or None while the level is not valid |
| `PivotEvent.row` | set on every M13 pivot ("HTF" / "STF") |
| `M14Out` | `evPoor`, `evPoorEntry2`, `evMarginal` |

**Every other field that the module files and stand-ins read is filled.**
- M04 reads: `newD/W/M`, `pd*/pw*/pm*`, `pivots`, `htfFvg`, `levels`.
- M17 reads: `tdIdx`.
- M23 reads: `tierDecision`, `tierEntry1`, `tierARemainder`, `evInH`, `listState`.
- M24 reads: `aheadA30`.
- `M12Out` also carries `slotIdx`, `sessBucket`, `inSessMask`, `thinWin`, `brkK/brkType`, `template`, `rhoTpl`.

**Subclass extras.** `sutr_types.py` was not edited; the extra fields live in subclasses.

| Subclass | Extra fields |
|---|---|
| `M12OutX` | `brkN`, `sessTpl` |
| `M13OutX` | `htfTf/stfTf/exeTf`, `rung`, `qWhyH/S/E` |
| `M14OutX` | `evDecision/evEntry1/evEntry2` codes (0 none, 1 MARGINAL, 2 POOR, as ref_s6), `evParsed`, `evRejected` |

**Cross-checks on the first 2,000 bars of NQ 1h, ES 5m and BTC 1h.** Every compared value is bit-identical.

M13 against `ref_s4_htf_levels.htf_levels`:
- pd/pw/pm H, L, T and the new-period flags;
- the time[1] and flags of the 240 and 60 requests.

M12 against `ref_s6_sessions`:
- `sessIn`;
- the instance table (fin bar, H, L, exact, S, E, method);
- `slot_index`, `thin_window` and `break_offsets` (brkN, brkK1-3, brkT1-3).

M14 against `ref_s6_sessions.event_state`, using a synthetic weekly event list:
- the decision, t+1 and t+2 codes;
- `evInH`;
- `evList`.

**Superseded by R-154 (2026-12-22): the trackers now take every valid bar.** Effect of the earlier reading of AI-M1 (engine gating): the engine-gated session levels differ from ref_s6's all-bar levels only where an instance finalises inside the 13-bar dataOK warm-up:

| Dataset | Gated levels | All-bar levels | Differing instances |
|---|---|---|---|
| NQ 1h | 344 | 346 | 2 |
| ES 5m | 29 | 30 | 1 |
| BTC 1h | 331 | 333 | 2 |

## Readings chosen for ARCH ambiguities

Each reading is also an archIssue in the Phase 6 report.

| Id | Where ARCH is silent or ambiguous | Reading |
|---|---|---|
| AI-H1 | §17.2 "a row ≤ chart TF steps up the ladder (v2 L71-96)": the ladder is not written in ARCH | The ladder 5, 15, 60, 240, D, W, M. Rung r = (L[r+2], L[r+1], L[r]): 0 = 1H/15/5, 1 = 4H/1H/15, 2 = D/4H/1H, 3 = W/D/4H, 4 = M/W/D. With auto-fit, if HTF or STF ≤ the chart TF, take the lowest rung whose STF and HTF are above the chart; if none, the top rung. An EXE row ≤ chart TF is discarded, never stepped (§16.1 R3; R-54 D5). |
| AI-H2 | Row state s_k: REG HTF-01 "close-rule structure state (p = 3) ... internal state while the swing is undecided" | s_k = the C-16 swing machine S(3) on the HTF bars, or I(3) while S(3) = 0. Read with `[1]`. Both machines use p = 3 pivots (ARCH §17.4 "HTF bias p = 3", MATH F-08, ledger C-16; corrected by the verifier, see Verification V-1). The registry pivots use p = 3 (DOL T2, LIQ-03). |
| AI-H3 | q_k warm-up and staleness: BUILD_PLAN S4 "time[1] age check", R-54 HTF_AGE = 2.0, REG HTF-01 "first HTF pivot pair" | q_k = 1 iff all four hold: the row is strictly above the chart (§15 rule 2), t1 is not na, a p = 3 pivot high and low exist on HTF bars ≤ i − 1, and time − t1 ≤ 2.0 · in_seconds(row) · 1000. **The age is measured in calendar time.** Consequence: the D row of a CME chart is stale on the whole Monday. Smoke counts of stale bars out of 1,987 engine bars: NQ 1h D row 341 (17 %), 240 row 77; ES 5m 240 row 48 and 60 row 67 (the first hour after each daily halt). A trading-time age (template breaks excluded) would remove these. ARCH does not say which clock to use, so this needs a ruling. |
| AI-H4 | HTF FVG definition on HTF bars (DOL T10; REG IMB-01) | MATH F-11 on the HTF series, with A = ta.atr(14) of the HTF series and k_f = 0.15. Comparisons use nine-digit rounding, and na comparisons are false. The bounds are hi_{c−2}/lo_c, formT = the middle candle's open (DOL §3.2), confT = HTF bar c's close and confBar = the arrival bar (R-1). The zone is delivered on newHTF. F-11's void merge is not applied across HTF bars. |
| AI-H5 | HTF pivot event shape | PivotEvent(p = 3, price = the raw HTF high/low, formT = the pivot HTF bar's open, confT = the confirming HTF bar's close, pivotBar = −1, tfSec = in_seconds(row), row "HTF"/"STF"). It arrives on the first chart bar of HTF bar i + 4. The EXE row gives no pivots. |
| AI-H6 | Events of a new period on a non-engine bar | They are lost, because E1 runs inside the engine block (§4.2). |
| AI-H7 | "Last valid tuples" hold (§3.1 row 13) | With chart-aggregated data a `[1]` request is na only before its second HTF bar, so the hold is a no-op. The smoke counter `lvlHoldNa` is 0 on every run. |
| AI-H8 | A TF the chart cannot aggregate | The row or level is "missing" (q why 5; the level stays na). Example: M on a W chart, because run_pinets builds M from "D*". S39 (BTC W) shows HTF M missing on all 459 bars. **Interface gap: R-L1.** |
| AI-M1 | Session trackers inside or outside the engine block (§4.2 E1; §15 rule 1) | R-154: every confirmed bar with valid OHLC and time contributes, as in ref_s6, and the level finalises on the first such bar with time_close ≥ E; it is delivered only when that bar is an engine bar. |
| AI-M2 | Sessions on long intraday charts | Delivered up to 7 h (ref_s6's limit: a longer bar can overlap the previous local date's instance). M04 turns them OFF above 1h (R-11). Asking for sessions explicitly between 7 h and 1 D raises NotImplementedError. Charts ≥ 1 D have no instance. |
| AI-M3 | R7 ltfTf (§16.1 R7) | ltfTf = gcd(30, chart TF), because the NY boundaries fall on :30. R7 is unused when ltfTf equals the chart TF. The intrabars come from `ctx.lower(ltfTf)` or from a finer shipped TF aggregated with `ref_s6.aggregate_ltf`. Without them a straddled instance is APPROX (E8 B.2). On data-lab windows nothing is shipped, so NY AM and NY PM on 1h are APPROX (interface gap R-L2). |
| AI-M4 | Which breaks fill brkK when the horizon holds more than 3 (§11.2 "≤ 3 terms") | The first three in time order; `brkN` (M12OutX) counts all of them. k is trading time measured from the entry bar's open = the decision bar's time_close (R-27), with the ahead rule "end" (R-26) and k ≤ H − 1 (R-66). The BALANCED shift of t + 2 belongs to M22. time_close = time + tf, as ref_s6 computes it. |
| AI-M5 (= AI-K27) | A level confirmed exactly at a day roll: instant vs time_close − 1 ms | tdIdx = `trading_day_index(time, tdTpl)` of the bar's OPEN. A confT exactly at the roll (CME 18:00 ET, FX 17:00 New York) is read at the instant itself, so it belongs to the NEW trading day; there is no − 1 ms. With M17's `>= tdIdx − 1` test this keeps such a level fresh one day longer than the − 1 ms reading would, and it never makes a level stale earlier. Test: `TestTradingDay.test_instant_at_roll`. |
| AI-M6 | Session bucket when windows overlap (MATH F-45 clause e') | Asia / London / NY (NY AM and NY PM pooled) / other, by the bar's open. The four windows never overlap, so no precedence rule is needed. |
| AI-M7 | sessIn on charts ≥ 1 D | sessIn follows the bar's open, as intraday (F-23; ref_s6 parity). A BTC D bar at 00:00 UTC (09:00 Tokyo) therefore reads Asia, so the gate bucket is Asia on every BTC D bar. A ruling may prefer "other" on charts ≥ 1 D. |
| AI-E1 | POOR part: §11.3 / F-25 write the closed interval [e − pre, e + 15 min]; MATH EX-26 marks the 5m bar [14:15, 14:20) of a 14:00 FOMC MARGINAL | EX-26 governs: [a, b) is POOR iff a < e + 15 min and b > e − pre. |
| AI-E2 | Per-interval split (R-47) | tierX = the highest tier (A-FOMC > A > B) whose window [e − pre, e + post) overlaps the interval. evPoor covers the decision and t + 1 intervals; evPoorEntry2 covers t + 2. tierARemainder = the remainder [e + 15 min, e + post) on the decision or t + 1 interval. evMarginal = a tier-B window on the decision or t + 1 interval, or tierARemainder, or evInH. evInH = e ∈ (time_close, time_close + H·tf]. |
| AI-E3 | aheadA30: alert 13 "first confirmed bar within 30 min of a registered tier-A event" | A or A-FOMC event e is announced on the first engine bar with 0 ≤ e − time_close ≤ 30 min, once per event. On charts whose closes are more than 30 min apart an event can fall between two closes and is not announced (fixture: 1h, A at 14:45). |
| AI-E4 | Event state with an EMPTY or STALE list | Computed on every engine bar. An EMPTY or STALE list (STALE = every e < the bar's open, R-30) produces no window by construction. |

## Interface gaps

| Id | Gap |
|---|---|
| R-L1 | `ctx.lower` and the HTF provider see only the chart's own bars. A row the chart cannot aggregate (M on W) is missing, even when the scenario ships finer bars (S39 ships 60m bars). ARCH §16.1 assumes TradingView serves any HTF. |
| R-L2 | `ctx.lower` is fed only by stress scenarios that list `lower` JSON files. The data-lab windows (`rc.load`) ship no lower TF, so R7 never runs on the real 1h windows: NY AM and NY PM are APPROX there (87 + 83 levels on NQ 1h). |
| R-L3 | `M12Out` has no `brkN`, and `M14Out` has no parse counts, which the "events: n read, m rejected" text needs (§11.3). Both are carried in the subclasses `M12OutX` and `M14OutX`. |
| R-L4 | `SessionLevel` carries `exact` but not the method (R7 vs GRID). The method is available in the `m12_finX*` series. |
| R-L5 | `M13Out` has no field for the rows in force after auto-fit, nor for the reason a q_k is 0. Both are carried in `M13OutX`, for the status line and triage. |

## Engine and README change requests

These are change requests only. The files belong to other writers or to the integrator, and were not edited.

**`sutr_engine._lower_loader` (R-L2).** Accept data-lab lower-TF entries, for example `{"tf": "5", "data": ["NQ", "5m"]}` read through `refcommon.load`, so that R7 can run on real 1h windows.

**`sutr_engine.build_context`.** It raises `KeyError` on an unknown `Inputs.sessTemplate` (the RHO_TPL lookup). `sutr_sessions.template_of` raises `ValueError` with the allowed values. Suggestion: validate the input in `Inputs.with_overrides`.

**README.md.**
- Lines 148 and 150 still say "S6 sessions reference (E8; not yet written)"; `ref_s6_sessions.py` exists and is imported.
- Line 238: the description of `series_m12` is empty. Proposed text: "Phase A: sessIn, session H/L finalisations per instance (`m12_fin*`), slotIdx, thinWin, the break plan (brkN, brkK1-3, brkT1-3)".
- Line 897 ("R-66 ... not yet written"): `sutr_sessions` applies k ≤ H − 1. M22 still owns the BALANCED shift.
- Line 920 ("providers still missing"): drop `sutr_htf.py` and `sutr_sessions.py`.

**`sutr_types.M12Out` / `M14Out` (optional, R-L3).** Add `brkN: Optional[int]` and `evParsed`, `evRejected`. The subclasses already carry them, so this is not blocking.

**HTF_AGE clock (AI-H3).** This needs a ruling: calendar time (current) or trading time (template breaks excluded). If the ruling is trading time, the change is in `sutr_htf.series_m13`: compute the age with `ref_s6.break_calendar` / `trading_time`.

## Not implemented (raise NotImplementedError)

| Item | Where | Reason |
|---|---|---|
| R8 reference symbol (`Inputs.refSymbol = True`) | `series_m13`, `init_m14` | A SUT-R run carries no second symbol's data. The input is OFF by default (ARCH §16.1 R8, INT-03). |
| Custom session (`Inputs.customSession = True`) | `series_m12` | ARCH gives no window definition (SRC_CUSTOM, OFF). |
| Opening range OR15/OR30 (`Inputs.sources["or"] = True`) | `step_m12` | Inputs carries no OR length, and the source is OFF in every style (§17.2; DOL T5). |
| Session H/L on an intraday chart above 7 h with sessions switched on | `series_m12` | ref_s6 keys instances by the bar's open date. Sessions are OFF above 1h by default (R-11). |
| Seconds charts | `series_m12` | Templates, slots and break offsets are minute-based. SUT-R data are ≥ 1m. |

## Edge cases covered by the unit tests

**Warm-up.**
- Bar 0, and the first HTF transition, are never new periods (MATH F-26).
- q_k is "warming" until the first p = 3 pivot pair.
- ta.atr(14) na means no HTF FVG.
- The 13-bar dataOK warm-up gates the sessions.

**na inputs.**
- No template: slots and breaks na, tdIdx = UTC date.
- Rows below the chart TF are off.
- The M request on an M chart, below D/W.

**Session boundaries.**
- Straddle at S with APPROX and with R7 30m intrabars.
- R7 built from aggregated 5m bars.
- GRID on 5m.
- An empty instance is skipped (R-30).
- Two instances of one session final on one bar after a hole (R-30).
- An unconfirmed last bar.
- A non-engine bar.

**Breaks.**
- The 16:00 ET 1h bar and the 16:55 ET 5m bar have halt k = 0 (E12 defect class).
- Friday weekend.
- R-66 at k = H − 1 and k = H.
- More than three breaks.

**Gaps and holes.**
- An HTF row is stale across a 4h hole.

**Day rolls.**
- CME 18:00 ET, Friday to Sunday, FX 17:00, the crypto UTC date, the instant at the roll.

**DST.**
- sessIn in January and July.
- The halt at 21:00 vs 22:00 UTC.
- The CME daily open stays at 17:00 Chicago across 2025-11-02.
- London and NY AM starts across the US (2026-03-08) and UK (2026-03-29) changes on real ES 5m.

**Events.**
- Malformed lines, unknown tier, tab, impossible date or time, collapsed spaces, lower-case tier, over the cap.
- EMPTY and STALE lists.
- EX-26.
- The three-tier fixture, with the alert 13 timings.

## Verification

Independent verifier, 2026-12-10, of commit 192c8ba. The code was checked against ARCH, MATH, REG and BUILD_PLAN S4/S6,
not against the readings above. The writer imports ref_s4, ref_s5 and ref_s6, so the independent routes are the
verifier's own scripts (session scratchpad, not committed). They re-implement the rules from ARCH/MATH and from the
`run_pinets.mjs --agg session` semantics, and import none of ref_s4/ref_s5/ref_s6, except where the table says so.
Every comparison is exact (bit-identical floats and integers).

### Independent recomputations

| # | Case (edge cases in brackets) | Independent route | Result |
|---|---|---|---|
| V-c1 | pd/pw/pm H, L, T, valid and newD/W/M; NQ 1h full (6,271 bars), ES 5m (8,000), BTC 1h (6,000) [first period na, Friday to Sunday, DST] | own CME clock (America/Chicago, 17:00 roll; trading date, ISO week, month), own UTC grid for 24x7; `[1]` + lookahead_on = HTF bar i − 1 | identical |
| V-c2 | newHTF/STF/EXE and q_k with its reason (na, warming, stale at HTF_AGE = 2.0, row ≤ chart TF); Day Trading, Swing (W/D/240), and auto-fit on NQ 4h (EXE discarded) [warm-up, holes, equality] | as V-c1, plus own F-08 pivots | identical |
| V-c3 | HTF pivots: side, price, formT, confT; arrival on the first chart bar of HTF bar j + 4 (391 events on NQ 1h) [ties: strict left, non-strict right] | own F-08, raw comparisons | identical |
| V-c4 | HTF FVG: dir, top, bottom, formT, confT, formAtr (35 on NQ 1h, 27 on BTC 1h) [ATR na] | own F-11 and own Wilder ATR(14) (TR_0 = h − l, SMA seed of the first 14 TRs, then RMA), raw comparisons | identical |
| V-c5 | s_k of the D and 240 rows | composition S(3) or I(3) of ref_s5's machines on p = 3 HTF pivots (the machines are not re-derived; ref_s5 is PineTS-verified) | **defect V-1**; 0 differences after the fix |
| V-c6 | sessIn, gate bucket, slotIdx, thinWin; NQ 1h full (6,258 engine bars), ES 5m full (16,773) [US and UK DST] | zoneinfo windows in the home IANA zones (F-23), own slot rule | identical |
| V-c7 | tdIdx and tdTpl [CME 18:00 ET roll, Friday to Sunday, the roll instant] | `numpy.busday_count` from 1970-01-05 to the New York date of t + 6 h | identical |
| V-c8 | brkK, brkType, brkN [halt at k = 0, R-66 at k = H − 1 and H, weekend] | own CME break calendar; k counted in trading time from time_close (R-26 ahead "end", R-27, R-66) | identical |
| V-c9 | session levels: src, H, L, S, E, exact (1,085 on NQ 1h, 242 on ES 5m) [straddle without intrabars: open ≥ S; final on the first engine bar with time_close ≥ E] | own tracker on engine bars | identical |
| V-c10 | M14: parse counts; tierDecision, tierEntry1, tierEntry2, evPoor, evPoorEntry2, tierARemainder, evInH, evMarginal, listState, aheadA30; ES 5m (6,000 bars), NQ 1h (3,000) [tab, 2026-02-30, 24:00, unknown and lower-case tiers, collapsed spaces, cap 200; events at 14:02, 16:59, 09:31, 13:55; EX-26] | own parser and half-open window overlaps | identical |

### Semantic, interface and independence checks

- `[1]` + lookahead_on: every HTF value read is HTF bar i − 1. Pivots and FVGs carry confT ≤ the delivery bar's time
  (smoke counters pivCausal and fvgCausal are 0).
- na: an na ATR gives no FVG; a comparison with na is false; there is no new period while time[1][1] is na.
- E1 order is M13, then M12, then M14:
  - step_m12 reads `bo.m13` (the current bar of an earlier module, which is allowed);
  - step_m14 reads only its own state and ctx;
  - series_m12 reads `ctx.series["dataOK"]` (M02, which is earlier in Phase A).

  No module that runs later is called. Nothing depends on set order, randomness or the clock.
- Interface: every field the consumers read is filled, in ARCH units (ms times, tfSec in seconds, EventTier 0-3,
  EventListState 0-2, SB_* 0-3). The consumers are:
  - sutr_liquidity (M04, M05, M07);
  - sutr_structure (M18);
  - sutr_ranking (M17);
  - sutr_calibration (M21);
  - sutr_risk (M22);
  - sutr_signal;
  - sutr_volatility;
  - the engine's sessIn.
- Independence: the two providers, their tests and their smoke runs name APEX_ULTIMATE.pine, the snapshots and
  dol_engine.pine only in docstrings that say they were not opened. The smoke runs read `apex/validation/stress/out`,
  which holds synthetic stress bars from make_stress.py, not Pine output.

### Fix

**V-1 (sutr_htf.py, AI-H2): the row state s_k must use p = 3.** The first version ran the C-16 swing machine on p = 5
HTF pivots (`STATE_SWING_P = 5`). Every source fixes p = 3:
- ARCH §17.4: "HTF bias p = 3";
- MATH F-08: "HTF rows use p = 3 (v2 `biasLen`)";
- REG HTF-01: "close-rule structure state (p = 3)";
- ledger C-16;
- DOL_V2_MIGRATION M007: "universal p = 3 for HTF rows".

Chart bars whose s_k changed (Day Trading rows):

| Data | D row | 240 row | 60 row |
|---|---|---|---|
| NQ 1h | 161 | 567 | — |
| ES 5m | 0 | 3,180 | 4,644 |
| BTC 1h | 26,521 | 12,768 | — |

The fix sets `STATE_SWING_P = 3`, and the swing machine reuses the p = 3 pivots. q_k, the pivots, the FVGs and the
levels never used p = 5, so they do not change: V-c1 to V-c4 were re-run after the fix and are identical.

Regression tests (`TestRowStateP3`):
- a hand fixture on which S(5) INITs bearish on HTF bar 13 while S(3) stays bullish;
- NQ 1h, 2,000 bars, D and 240 rows compared with S(3) or I(3).

Both tests fail with p = 5.

### Runs after the fix

- test_sutr_htf: 27 tests OK. test_sutr_sessions: 47 tests OK.
- All 15 SUT-R unit-test files: 595 tests OK.
- smoke_sutr_htf, smoke_sutr_sessions and smoke_structure (M18 consumes s_k) exit 0, and every invariant counter is 0.

### Residuals (not changed: each needs a ruling or another owner)

| Id | Residual |
|---|---|
| R-V1 | HTF_AGE clock (AI-H3). Ages are calendar time, so the CME D row is stale on every Monday. This needs a ruling. |
| R-V2 | Comparison mode. M13 uses nine-digit (tv9) comparisons: `rc.cmp9` for the FVG, `s4.new_period`, and ref_s5's pivots and machines at their "tv9" default. The other SUT-R providers default to raw with a tv9 switch (README AI-L18), and PineTS 0.13.1 does not round comparisons. The raw-comparison pivots and FVGs of V-c3 and V-c4 matched on every run (0 differences on tick-grid data). A scenario switch would make the providers uniform. |
| R-V3 | AI-H8 and R-L1: an M row or level on a W chart is "missing". |
| R-V4 | AI-M1: closed by R-154; the trackers take every valid bar, as ref_s6 does. |
| R-V5 | AI-E3: aheadA30 is not announced for an event between two closes more than 30 min apart (1h and above). This needs a ruling. |
| R-V6 | AI-M7: BTC D bars read Asia; a ruling may prefer "other" on charts of 1 D and above. |
| R-V7 | AI-M5 / AI-K27: a level confirmed at the roll instant counts in the new trading day. |
| R-V8 | The engine and README change requests above are carried over unchanged: README lines, the `_lower_loader` data-lab lower TF, and the `build_context` KeyError on an unknown sessTemplate. |
