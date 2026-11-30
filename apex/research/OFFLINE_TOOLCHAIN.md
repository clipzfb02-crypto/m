# Offline Pine toolchain: what it can and cannot prove

Role R9b (Pine engineering + QA), written 2026-11-29. The harness is in `apex/validation/pine/` (`validate.cjs`, `run_pinets.mjs`, `repaint_test.mjs`, `README.md`). Scratch evidence (probe scripts, raw outputs) is in the session scratchpad under `r9b/`; the commands in §9 regenerate every number quoted here.

Evidence tags used below:
- **[ran]**: produced in this session by the commands in §9.
- **[doc]**: read in the local Pine v6 docs mirror (`docsrc/jabez4jc_pinescriptv6`, `docsrc/mmmy_pine-script-doc-v6`).
- **[src]**: read in the PineTS 0.13.1 source, extracted from the npm package's source map.
- **[study]**: verified by a study report (`study/<key>.final.md`).
- **unverified**: could not be checked here, chiefly because tradingview.com is unreachable.

Claim classes: E = established mechanics / documentation; A = statistical evidence; D = practitioner theory; C = contested. Almost everything here is **E (tool behaviour)**.

---

## 0. Summary

1. **There is no TradingView compiler or runtime here.** The toolchain has three independent layers:
   - static checks: `pinescript-v6-validator` 0.4.3 plus five APEX lints written for this project;
   - an offline Pine runtime: PineTS 0.13.1, whose own README calls native v6 support "experimental" [study: pine_eng §1.17];
   - a syntax parser: pynescript, via `tools/pine_parse.sh`.

   A clean result in all three is necessary but **not sufficient**. The TradingView compile stays the user's step, and VALIDATION_REPORT must mark it NOT RUN offline. (E, strong.)
2. **PineTS accepts scripts that TradingView rejects, and the validator misses some of them** [ran]:
   - P9: PineTS executed a script with two TradingView compile errors, a global reassigned inside a function and `plot()` in a local scope. The validator caught the `plot()` error (S7) but not the global reassignment. The new lint APX1 caught that one.
   - P1: PineTS silently ran an invalid one-argument `matrix.sum()` and mangled the plot title.
   - On the legacy XAUUSD script, APX1 catches the global-reassignment compile error that both tools missed (lines 731-746, 5 hits). APX2 catches its lazy `and`-operand `ta.crossover/crossunder` calls at 297-298, 458-459 and 475-476, plus two more at 452 and 469.
3. **DOL Engine v2 (the frozen baseline) EXECUTES in PineTS on real CME data with no runtime error or warning** [ran]:
   - NQ 1h: 6,271 bars in 54.6 s;
   - GC 1h: 6,067 bars in 49.1 s;
   - ES 5m: 16,786 bars in 107.6 s.

   All 5 plots, all 4 alertconditions and the 4 `alert()` calls produce events. Drawings (labels, lines, boxes, table) are created and garbage-collected. Nothing in the baseline failed to run.
4. **Construct support matrix (§3): 33 construct groups probed against independent JavaScript references on real data.**
   - Exact match: UDTs, methods, arrays, maps, matrices; every `ta.*` function asked for (including warm-up seeds); `request.security` with `[1]`+`lookahead_on`, `lookahead_off`, tuples, `gaps_on`; `request.security_lower_tf`; intermarket requests; timezone-aware time functions; `var`; historical `barstate.isconfirmed`; drawing setters and getters with garbage collection; `alert()` and `alertcondition()` events; and the v6 semantics (lazy `and`/`or`, int division, dynamic `for` bounds).
   - **Divergences found** (the parity register, §5):
     - PineTS's own weekly/monthly aggregation misplaces the Sunday-evening CME session (3,579 of 6,071 bars wrong). Fixed in the harness by session-aware aggregation.
     - `time_tradingday` is wrong for overnight sessions.
     - `session.isfirstbar/islastbar` split at midnight.
     - `barstate.isrealtime/ishistory` are wrong on the last bar of a closed dataset.
     - The streaming engine reads `request.security` values from stale slots (a PineTS rollback defect: 51 of 60 live bars wrong; 3 of 60 with a harness patch).
5. **The no-repaint test works and has been shown to fail when it should** (controls, §4.3).
   - The prefix test flags a lookahead-without-offset read, a `lookahead_off` read, a `last_bar_index` window, and (in start mode) cumulative state.
   - It passes `[1]`+`lookahead_on` and a late-confirmed pivot.
   - The built-in `--self-test` passes on NQ 1h, GC 1h and ES 5m.
   - One lesson from the controls: with only two prefix cuts on GC 1h, the leak control PASSED, because the day's high had already printed at both cut points. The default is now 6 cuts.
6. **DOL v2 baseline repaint results (§4.4):**
   - **No repaint.** With the calculation window covering all bars (`calcBars = 20000`), every plot and every alert event is identical between the full run and prefixes ending at 5,771, 6,021 and 6,258 bars (NQ 1h).
   - **Reload dependence is real.** With the default 5,000-bar window, the window start moves with `last_bar_index`:
     - DOL Price differs on 186-779 past bars;
     - DOL Score and the ledger differ on almost every bar, the last included.
   - **Start-point parity FAILS PENG-10's ≥ 98% rule.** Target agreement is 97.4% (start 250) and 96.2% (start 1,000), and the learned state never converges.
   - This is the PENG-10 risk, measured for the first time. APEX must not let plotted signals depend on `last_bar_index` or on unbounded cumulative state.
7. **Not reproducible offline, so mark NOT RUN or "approximated":** the TradingView compile, Bar Replay, tick-level realtime, server-side alerts, plan-dependent history depth, execution-time and memory limits, the Profiler, chart rendering, non-standard chart types, and symbol changes.
   - `repaint_test.mjs --mode live` approximates realtime with a simulated clock (§4.2). It must be reported as an approximation.

---

## 1. Components, versions, provenance

| Layer | Tool | Version | Status |
|---|---|---|---|
| L1 static | `pinescript-v6-validator` (MIT) | 0.4.3, latest on npm (checked 2026-11-29) [ran] | Line-based checker, no AST or type inference (its README). 475 function signatures; semantic checks S1-S10 |
| L1 static | APEX lints APX1-APX5 in `validate.cjs` | written here | Regex heuristics (§2.2); validated on known legacy defects |
| L0 syntax | pynescript via `tools/pine_parse.sh` | venv in scratchpad | Syntax only. Earlier diff-mode runs on the overhaul passed (160 and 163 chunks, `parse_run1.txt`, `final_fix_parse.log`). A full parse of the baseline (415 chunks) was started here and stopped: the shared machine was overloaded (load average about 22 on 4 CPUs). Not re-run |
| L2 runtime | PineTS (AGPL-3.0; LuxAlgo) | **0.13.1**, the newest on npm (published 2026-10-27) [ran: `npm view`] | The study's GitHub clone is 0.14.0 (2026-11-13, not on npm) [study: pine_eng §1.17; its CHANGELOG lines 53, 55]. 0.14.0 lists fixes for two divergences found here (R-4 `isrealtime`, R-2 `time_tradingday`). It is unknown whether it fixes R-6 |
| Runtime host | Node | v22.23.5 | |

The legacy MNQ ORB harness pinned PineTS 0.10.0 [study via WORKSPACE_INSPECTION §4.9]. Its known blind spots carry over unless re-tested:
- it accepted a script TradingView rejects;
- it gave a VWAP equal to hlc3 on a `"0000-0000"` session;
- it does not model limit fills on a touch.

**Version policy:** pin exact versions (`npm install --no-save pinets@0.13.1 pinescript-v6-validator@0.4.3`). Every result file records `meta.pinets`. Upgrade only as a controlled change that re-runs the probe suite (§9) and updates §3 and §5.

---

## 2. Static layer results

### 2.1 Validator 0.4.3 on the baseline and the legacy scripts [ran]

| File | Lines | Validator errors / warnings | APEX lint errors / warnings / info |
|---|---|---|---|
| `baseline_v2.pine` (frozen DOL v2) | 2,449 | **0 / 2** | 0 / 0 / 8 |
| `indicators/dol_engine.pine` (live, post-overhaul) | 2,682 | 0 / 2 | 0 / 0 / 8 |
| `legacy/dol_engine_v2_00a405a.pine` (byte copy of the baseline) | 2,449 | 0 / 2 | 0 / 0 / 8 |
| `legacy/DOL_Engine_early.pine` | 2,549 | 0 / 1 | 0 / 0 / 7 |
| `legacy/XAUUSD_Fast_Balanced_Pro.pine` | 1,249 | 0 / 6 | **5 / 8** / 3 |
| `legacy/buy_sell_indicator.pine` (v5) | 118 | **1** / 5 | 0 / 0 / 1 |
| `legacy/liquidity-flow-pro.pine` | 1,616 | 0 / 0 | 0 / 0 / 5 |
| `legacy/mnq_orb/MNQ_5m_ORB_Signals.pine` | 307 | 0 / 0 | 0 / 0 / 2 |
| `legacy/mnq_orb/MNQ_5m_ORB_Strategy.pine` | 150 | 0 / 0 | 0 / 0 / 1 |

Details:
- **Baseline warnings:** two S3 warnings ("accumulator lifetime", `liqEvt` at line 1582 and `nextId` at line 1655). The overhaul classed them as intentional [HANDOFF: "2 intentional warnings"].
- **Baseline APX3 info:** the four `request.security(..., lookahead_on)` calls evaluate user functions (lines 923-925 `f_structure`, line 939 `f_htfFvg`). Their bodies contain `[n]` offsets, but every returned value being offset cannot be machine-verified. That is review evidence, not proof. The prefix test (§4.4) is the empirical check.
- **Buy/Sell error:** the validator error is `label.style_label_lower` at line 116, an unknown constant. The inspection also found it [WORKSPACE_INSPECTION §4.7].

### 2.2 The APEX lints (validate.cjs)

| ID | Severity | Detects | Validation evidence [ran] |
|---|---|---|---|
| APX1 | error | `:=` / `+=` … on a global variable inside a user function. TradingView rejects this [doc: mmmy language/user-defined-functions.md:32, "cannot modify … any global variables"] | Catches XAUUSD `f_killLines` at lines 734, 737, 740, 743 and 746 (all 5 reassignments), which the validator and PineTS missed. 0 hits on the baseline. 1 hit on the P9 negative control |
| APX2 | warning | `ta.*` / `request.*` in the right operand of `and`/`or`. v6 evaluates lazily, so the call is skipped on some bars [doc: migration_guides/to_pine_version_6.md:777-809; probe P8 confirms PineTS is lazy] | Catches XAUUSD 297, 298, 458, 459, 475 and 476 (the inspection's D2), plus 452 and 469 (same pattern, `iEngC and ta.crossover(...)`). 0 hits on the baseline |
| APX3 | error / warning / info | `request.security(..., lookahead_on)` without an `[n>=1]` offset | Baseline: 4 info, because the expressions are user functions whose bodies contain offsets |
| APX4 | info | Constructs whose realtime behaviour cannot be tested offline: `varip`, `barstate.isrealtime/isnew`, `timenow`, `alert()`, `alertcondition()`, `calc_on_every_tick`, viewport, `last_bar_index` | Baseline: `last_bar_index` (lines 1519, 1525, 2038), `alert()` (2080-2087), `alertcondition()` (2090-2093) |
| APX5 | info | Constructs on the PineTS parity register (§5) | Baseline: `barstate.ishistory` (line 1525). Its PineTS last-bar value differs from TradingView's (R-4) |
| APX6 | warning | A plot-family call (`plot`, `plotshape`, `plotchar`, `bgcolor`, `fill`, …) displayed with a negative `offset`: the value is shown before the bar that computed it, which back-dates a pivot or signal (APEX ∞ §26) | Flags both lines of probe P11 (`offset = -5`). 0 hits on the baseline, the live file and every legacy script (none uses `offset`). The validator does not flag it |

**Limits:** the lints are regex heuristics on comment- and string-blanked source.
- They do not resolve types or scopes beyond simple declarations.
- They miss reassignment through nested function calls.
- They can raise false positives; suppress a reviewed one with `// apex-ignore: APXn`.

---

## 3. Runtime layer: PineTS support matrix (probes)

Method: each probe is a small v6 script run through `run_pinets.mjs`'s library. Its plots are compared bar by bar with a JavaScript reference written independently in `r9b/probes/probes.mjs`:
- the documented TradingView formulas (RMA, EMA, RSI, DMI, linear regression, percentrank);
- the documented `request.security` semantics [doc: concepts/other_timeframes_and_data.md:245-247];
- CME trading-day grouping in `America/Chicago`.

The data is real: NQ 1h, 6,271 bars, 2025-03-21 → 2026-04-15; ES 5m, 16,786 bars, 2026-01-20 → 2026-04-15; ES 1h; GC 1h. The source is `study/amt_data/cme`, timestamps in UTC. Tolerance is 1e-6 relative.

| # | Construct | Verdict | Evidence [ran] |
|---|---|---|---|
| 1 | UDT with defaults; methods incl. one that mutates a field; `array<UDT>` push/shift; `for … in` | **Supported** | P1: 3 checks, 6,271/6,271 bars identical |
| 2 | `array.*` (from, avg, max, min, stdev biased, percentile_nearest_rank, copy, sort, size) | **Supported** | P1: 5 checks identical; stdev max error 9.6e-9 |
| 3 | `map<string,int>` (var, put, get, contains, size) | **Supported** | P1: 2 checks identical |
| 4 | `matrix<float>` (new, set, get, det, transpose, mult, avg, elements_count) | **Supported** (subset probed) | P1: 3 checks identical. PineTS accepted the invalid 1-argument `matrix.sum(m)`, see R-8 |
| 5 | `request.security(D)`: `lookahead_off`, `lookahead_on`, `high[1]`+`lookahead_on`, OHLC tuple `[1]`, `time` | **Supported** | P2 (`p2_check.mjs`, re-run 2026-11-30): 8 D series, 0 mismatches on 6,211 NQ bars (both aggregation modes) and 6,007 GC bars (session mode). `lookahead_off` changes value at the end of each period and `lookahead_on` at the start, exactly as documented |
| 6 | `request.security("240")`: `close[1]`, `time` | **Supported**; bucket alignment unverified | P2b: 6,241 bars identical, 4-hour buckets anchored at the 17:00 CT session open. TradingView's intraday HTF alignment for CME is **unverified** |
| 7 | `request.security(D, ta.atr(14)[1])` (`ta` inside the requested expression) | **Supported** | P2b: 5,871 bars, max error 1.9e-13 |
| 8 | `request.security(W / M, high[1], lookahead_on)` | **Supported only with `--agg session`** | With PineTS's own aggregation: W 3,579/6,071 wrong, M 1,142/5,671 wrong (R-1). With the harness's session aggregation: 0 wrong |
| 9 | `request.security(..., gaps_on)` | **Supported** | P2b: the na-pattern is identical on 6,241 bars |
| 10 | `request.security_lower_tf("5")` on a 1h chart (size, max, first, last) | **Supported** | P3: 4 checks on 1,399 ES 1h bars identical; the 5m and 1h source data agree on 1,399/1,399 bars |
| 11 | Intermarket `request.security("CME_MINI:NQ1!", tf / D[1])` from an ES chart | **Supported** (when the harness has the data) | P3: 2 checks on 1,399 bars identical. Unknown symbols return empty data and are listed under `unknown_tickers` |
| 12 | `ta.atr`, `ta.rma`, `ta.ema`, `ta.sma`, `ta.rsi`, including warm-up | **Supported** | P4: identical from bar 0 (SMA seeds as documented) |
| 13 | `ta.dmi(14,14)` (+DI, −DI, ADX) | **Supported** | P4: identical after 300 warm-up bars |
| 14 | `ta.linreg`, `ta.percentrank`, `ta.highest`, `ta.lowest`, `ta.stdev`, `ta.tr(true)`, `ta.change`, `ta.barssince`, `ta.valuewhen`, `ta.cum` | **Supported** | P4: 10 checks identical |
| 15 | `ta.pivothigh` / `ta.pivotlow` (5,5) and (src,3,1) | **Supported** under PineTS's stated tie rule; TradingView's tie rule unverified | P4: na-pattern and values identical to the rule "window extreme, the newest equal value wins" ([src] `pivotWindow.ts`, which claims TradingView parity since 2026-10-09). A strict rule differs on 2 of 6,271 bars (363 vs 361 pivot highs) |
| 16 | `time(tf, "0930-1600", tz)` and an overnight `"2000-0000"` session | **Supported** (bar-open rule) | P5: 16,786 ES 5m and 6,271 NQ 1h bars identical to "the bar's open time is inside the session". TradingView's rule for a 1h bar that straddles 09:30 is **unverified** |
| 17 | `hour/minute/dayofweek/dayofmonth(time, tz)`, `hour(time)` in `syminfo.timezone`, `timestamp(tz, …)`, `str.format_time`, `time_close`, `time("D")` | **Supported** | P5: 11 checks × 2 datasets identical. `time("D")` equals the 17:00 CT session open |
| 18 | `time_tradingday` | **Unsupported for overnight sessions** | P5: wrong on 5,081/16,786 ES 5m bars and 1,649/6,271 NQ bars (R-2) |
| 19 | `session.isfirstbar` / `session.islastbar` | **Unsupported for overnight sessions** | P5: 111 (ES 5m) and 492 (NQ 1h) mismatches; PineTS splits at midnight exchange time (R-3) |
| 20 | `session.ismarket` / `ispremarket` / `ispostmarket` | **Unsupported** (constants) | [src] `Session.ts` returns true/false/false |
| 21 | `var`; plain re-initialised variables | **Supported** | P6: 2,000 bars identical |
| 22 | `varip` | **Partial**: historical only (identical to `var`, as documented). Intrabar semantics only through the live approximation | P6 |
| 23 | `barstate.isconfirmed` in historical runs | **Supported** | P6: true on every bar, the last included. [src] it is `closeTime <= Date.now()`, so a simulated clock can make the last bar unconfirmed (used by `--mode live`) |
| 24 | `barstate.islast`, `isnew`, `isfirst`, `islastconfirmedhistory`, `last_bar_index` | **Supported** | P6: identical |
| 25 | `barstate.isrealtime` / `ishistory` | **Partial** | P6: the last bar of a closed dataset reads realtime=1, history=0. TradingView reads it as historical [doc: concepts/bar_states.md:63] (R-4) |
| 26 | `line/box/label` setters and getters (`set_xy1/2`, `get_price`, `get_y1`, `set_lefttop`, `get_top`, `get_bottom`, `set_xy`, `get_y`) | **Supported** | P7a: 5 checks identical on 1,500 bars. A getter on a deleted line returns na on 1,500/1,500 bars; TradingView's behaviour is unverified |
| 27 | Garbage collection at `max_lines_count` / `max_labels_count` / `max_boxes_count` | **Supported** | P7: exactly 10 / 7 / 5 alive at the end, as documented [doc: visuals/lines_and_boxes.md:22]. A `var` object counts toward the limit and is collected as the oldest, so a long-lived drawing must be recreated or kept under the limit |
| 28 | `polyline.new(array<chart.point>)`, `table.new`, `table.cell` | **Runs** (state only; rendering not checkable) | P7: 1 polyline and 1 table with cells recorded |
| 29 | `plotshape`, `plotchar`, `bgcolor`, `hline` | **Runs** (recorded as series; visuals not checkable) | P7: series present |
| 30 | `alertcondition()` | **Supported as events** | P7: in `alertMode = all`, 78 events on exactly the 78 condition bars. Creating and evaluating an alert on TradingView's servers is not reproducible |
| 31 | `alert(msg, freq)` | **Supported as events** | P7: 78 events on exactly the condition bars (mode `all`). In mode `realtime` PineTS fires on the last bar of a closed dataset (P10: a condition true on all 300 bars gives 1 `alert()` and 1 `alertcondition()` event, both on bar 299). TradingView fires only on realtime bars, so 0 on a closed dataset [doc: concepts/alerts.md:22] (R-7). `freq_once_per_bar` vs `_close` on intrabar ticks is only approximated by `--mode live`, which does not emulate the once-per-bar dedup |
| 32 | v6 semantics: lazy `and`/`or`, `5/2 = 2.5`, `int()`, dynamic `for` bound re-read each iteration, bool from na is false, `switch`, `while`, `nz`, `math.round_to_mintick`, `syminfo.mintick/pointvalue`, `timeframe.in_seconds/isintraday` | **Supported** | P8: 13 checks identical on 500 bars |
| 33 | Rejecting invalid scripts | **Unsupported** (PineTS is not a compiler) | P9: a script with 2 TradingView compile errors ran and plotted; the validator flagged 1 of the 2 (S7) and APX1 the other. The invalid `matrix.sum(m)` ran (R-8) |
| 34 | `plot(..., offset = -k)`, `plotshape(..., offset = -k)` | **Partial**: the offset is kept as a display option only, and the value stays on the computing bar (R-11) | P11 (2026-11-30): a pivot plotted with `offset = -5` has values on bars 11, 30, 57, 83, the same bars as the un-offset plot, with `options.offset = -5`. `run_pinets.mjs --display-offsets` and `repaint_test.mjs` (default) apply the offset, so back-dating becomes visible to the prefix test |

Totals:
- The consolidated run (`r9b/out/probes.json`) made **136 checks: 109 MATCH, 12 RUNS, 9 MISMATCH, 5 INFO, 1 ACCEPTED**.
  - All 9 mismatches are the divergences listed as R-1 to R-4 in §5.
  - The ACCEPTED check is the negative control: PineTS accepted invalid code.
- Outside that file: `p2_check.mjs` (3 runs × 9 D/W series: 26 MATCH, 1 MISMATCH, the W series under PineTS aggregation, R-1) and P10 (alert modes, 2 checks confirming R-7), both run 2026-11-30.
- By construct group (34 rows): 26 supported, 5 partial or conditional (W/M aggregation, `varip`, `isrealtime/ishistory`, pivot ties unverified, plot offsets), 3 unsupported (`time_tradingday`, `session.*` flags, compile checks). Rows 28-31 "run" or are "supported as events" and are counted as supported. Each verdict holds only for the constructs and datasets probed (E, tool behaviour; grade **strong for PineTS-vs-reference equality**, **none for PineTS-vs-TradingView equality** beyond what the docs state).

Not probed, so their status is **unknown**:
- `request.security` with a dynamic `series string` symbol or timeframe, and `calc_bars_count`;
- `request.economic/financial/dividends`;
- `ta.vwap` with anchors;
- `ticker.new/modify` and Heikin Ashi;
- `strategy.*` (the legacy harness found a fill-rule difference);
- `log.*`;
- `input.*` overrides beyond `calcBars` (used in §4.4);
- `chart.point` arithmetic;
- libraries (`import`).

Probe these before Phase 5 relies on them.

---

## 4. Running DOL Engine v2 and the repaint harness

### 4.1 Baseline execution on real data [ran]

`run_pinets.mjs --script baseline_v2.pine --data <set> --tf <tf> --symbol <sym>`, default inputs, `--agg session`. The output JSON files are in the scratchpad under `r9b/runs/`.

| Dataset | Bars | Wall time | Runtime errors / warnings | Plots (non-null) | Alert events (`alertMode all`) | Drawings alive at end | Provider |
|---|---|---|---|---|---|---|---|
| NQ 1h, 2025-03-21 → 2026-04-15 | 6,271 | 54.6 s | 0 / 0 | DOL Price 4,764; DOL Score 4,764; PoT % 4,764; Draw Direction D 6,271; Ledger Hit % 4,698 | 3,354: New iFVG 721+721, New DOL Target 628+628, Target Swept 300+300, Draw Flip 28+28 (alertcondition + alert) | 1 label, 6 lines, 8 boxes, 1 table | 60 native; D (277) and 240 (1,637) aggregated |
| GC 1h, 2025-03-21 → 2026-04-15 | 6,067 | 49.1 s | 0 / 0 | DOL Price 4,757; Draw D 6,067; Ledger 4,671 | 3,958 | 1 / 6 / 8 / 1 | D 275, 240 1,623 |
| ES 5m, 2026-01-20 → 2026-04-15 | 16,786 | 107.6 s | 0 / 0 | DOL Price 4,847; Draw D 16,786; Ledger 4,682 | 4,906 | 0 labels, 0 lines, 7 boxes, 1 table (no active target on the last bar) | D 63, 240 366, 60 1,401 |

Observations:
- **What runs:** everything. Not one construct in the 2,449-line baseline failed in PineTS 0.13.1.
- **What fails:** nothing at runtime. The two parity caveats that touch the baseline:
  - line 1525 `barstate.ishistory` is false on the last bar in PineTS (R-4). It only affects which bars count as `tailBar` (drawing refresh), not plots on confirmed bars.
  - The alert events in `all` mode are a backtest view. TradingView would fire them only in realtime.
- **The calculation window is visible in the output.** DOL Price is na before bar 1,271 on NQ (1,271 = last bar index − 5,000, the default `calcBars`), and the ledger starts at bar 1,573. Plotted values therefore depend on where the loaded history ends (§4.4).
- **Runtime cost:** about 8.7 ms per bar on 1h and 6.4 ms per bar on 5m, on a shared, heavily loaded machine. This is a PineTS cost, not a TradingView execution-time estimate. TradingView's limits cannot be measured offline (NOT RUN; the Profiler is an in-platform tool) [study: pine_eng §1.8].
- **The live (post-overhaul) `indicators/dol_engine.pine` also executes** on NQ 1h: 6,271 bars, 117.5 s, 6 plots (the 5 above plus "Swept DOL Price", 310 non-null), 3,434 alert events, 0 runtime warnings. It additionally requests W (57 aggregated bars). The run (`r9b/runs/live_NQ_60.json`) used a snapshot whose SHA-256 (`b542af8c…`) equals the current file at commit 48fb4d3, checked 2026-11-30.

### 4.2 What each repaint_test mode proves

| Mode | Procedure | Proves | Does not prove |
|---|---|---|---|
| `prefix` (no-repaint) | Runs on bars [0,n) for several n, and on all N. Every HTF ends with the partial bar aggregated from the prefix. Plots and (with `--alerts`) alert events are compared on the overlapping bars | A value plotted on bar i does not depend on bars after i (no lookahead, no historical repaint), under PineTS semantics. Also catches plotted values that depend on `last_bar_index` | Behaviour of intrabar ticks; TradingView-specific HTF alignment |
| `start` (start-point parity, PENG-10) | The chart starts at bar s (HTFs keep their earlier history). Compared with the run that starts at bar 0 | How much path-dependent state (ledgers, learned weights, windows, `var` warm-up) changes outputs, and after how many bars the runs converge | Which start TradingView uses: it depends on the plan and on alignment rules [doc: repainting.md "dataset variations", via pine_eng §1.16] |
| `live` (approximation) | The last K bars are replayed as intrabar ticks with a simulated clock (`Date.now`), so `barstate.isconfirmed` is false until the close. Ticks come from a lower-timeframe file or a synthetic O→extreme→extreme→C path. Engine `fresh` (default) re-runs everything per tick; engine `stream` uses PineTS `stream()` with `var` rollback | The final confirmed value of each bar equals the historical run's (realtime/history parity of confirmed outputs). It also reports provisional churn on unconfirmed ticks, alerts on unconfirmed ticks, and duplicate alerts per bar | Exact TradingView realtime: tick timing, rollback edge cases (`fresh` does not exercise rollback; `stream` has a known PineTS defect, R-6), and server-side alerts. Never equivalent to Bar Replay |

### 4.3 Controls: the tests can fail [ran]

Script `r9b/probes/C1_repaint_controls.pine`, run on NQ 1h (N = 6,271):

| Plot | Construct | prefix (cuts 5,771 / 6,021 / 6,258) | start (skip 250 / 1,000) | live, `fresh`, 30 bars × 4 ticks, window 1,500 | Expected |
|---|---|---|---|---|---|
| `safeHTF` | `request.security(D, high[1], lookahead_on)` | 0 / 0 / 0 mismatches | 100% / 100% | 0/30 confirmed mismatches, 0/120 churn | pass ✔ |
| `leakHTF` | `request.security(D, high, lookahead_on)` | 1 / 20 / 11 mismatches (the partial day) | 100% (identical future leak in both runs) | 25/30 mismatches | flagged ✔ |
| `offHTF` | `request.security(D, high)` (lookahead_off) | 1 / 1 / 1 (the prefix's last bar) | 100% | 27/30 mismatches | flagged (repaints in realtime) ✔ |
| `lastPH` | `ta.pivothigh(5,5)` held in a `var` | 0 / 0 / 0 | 99.75% / 99.32%; converges after 15 / 36 bars | 0/30, churn 0/120 | pass; start-mode warm-up ✔ |
| `winDep` | value gated on `bar_index >= last_bar_index - 300` | 301 / 250 / 13 mismatches | 100% | 0/30; churn 89/120 (intrabar close) | flagged in prefix ✔ |
| `cumUp` | cumulative `var` counter | 0 / 0 / 0 | **0% / 0%** (never converges) | 0/30; churn 32/120 | flagged in start ✔ |
| `backHi` (built-in self-test only) | centred 11-bar high shown with `offset = -5` (back-dated pivot/zigzag pattern) | 5 mismatches at each of 6 cuts (the 5 bars before each cut) | 99.92% / 99.91% (start 250 / 500), converges after 5 bars | 0/24 at the computing bar (by design: back-dating is a display property, R-11) | flagged in prefix ✔ |

The `stream` engine on the same controls gives 2/30 confirmed mismatches on `safeHTF` (should be 0) and 8/120 churn ticks. This is the residual of R-6, so `stream` results are diagnostic only.

Reading the `live` columns:
- **confirmed mismatches** = the bar's final live value differs from the historical value. This is the realtime/history parity test (APEX ∞ §26.1).
- **churn** = a provisional (unconfirmed-tick) value differs from that bar's final value: the user saw something that later changed. A plot with churn > 0 shows provisional values and must be labelled or gated (spec §19.1).
- **moved intrabar** = a provisional value already differs from the previous bar's confirmed value: the plot updates before the close. It is nonzero even for safe constructs (`safeHTF` 6/72 at new daily bars, `lastPH` 3/72 when a pivot is visible from the first tick with churn 0), so it describes behaviour and is not a defect signal by itself.

**Built-in self-test** (`repaint_test.mjs --self-test [--with-live]`, the same controls embedded in the harness, plus `backHi`): 8 assertions (12 with `--with-live`), using 6 prefix cuts over the last 500 bars, start offsets 250 and 500 and, with `--with-live`, 24 live bars × 3 synthetic ticks after a 600-bar window. Results with the final harness code [ran, 2026-11-30; `r9b/out/rt_selftest3_{NQ_60,GC_60,ES_5}.json`]:

| Dataset | Assertions | `leakHTF` mismatches at the 6 cuts | Live confirmed mismatches: safeHTF / lastPH / offHTF / leakHTF (of 24) | Live churn on `lastPH` | Wall time |
|---|---|---|---|---|---|
| NQ 1h (6,271 bars) | **12/12** | 1, 0, 0, 4, 0, 17 | 0 / 0 / 22 / 21 | 0/72 | 31 s |
| GC 1h (6,067) | **12/12** | 0, 0, 0, 5, 12, 0 | 0 / 0 / 20 / 7 | 0/72 | 28 s |
| ES 5m (16,786) | **12/12** | 70, 160, 237, 51, 127, 218 | 0 / 0 / 22 / 13 | **2/72** | 46 s |

- `backHi` is flagged with exactly 5 mismatches at every cut on all three datasets; `offHTF` with exactly 1 (the prefix's last bar).
- On GC the leak shows at only 2 of 6 cuts. This confirms the coverage lesson below: fewer cuts could have missed it.
- On ES 5m the late-confirmed pivot (`lastPH`) shows churn 2/72: a pivot was visible on unconfirmed ticks and vanished at the close. Its confirmed values still match history (0/24). This is the realtime pivot behaviour that spec §19.1 ("avoid unconfirmed pivot backdating", "distinguish provisional values") is about, and the harness measures it.

**Coverage lesson** [ran]:
- The first GC 1h self-test used two cuts (N−500, N−250). It **missed the lookahead leak**: at both cuts (2026-03-08 22:00Z and 2026-03-23 18:00Z) the forming day's high had already printed, so the leaked value equalled the value seen at the cut (day high 5,210.4 and 4,537.1, both reached by the cut).
- A prefix test only detects a leak at cuts where the forming HTF bar still changes. Use many cuts, spread across the session.
- The default is now 6 cuts, and Phase 6 should use at least 6 per dataset.

### 4.4 DOL v2 baseline repaint and parity results [ran]

The plots compared are DOL Price, DOL Score, DOL PoT %, Draw Direction D and Ledger Hit %, plus all alert events (`--alerts`, `alertMode all`). The data is NQ 1h, N = 6,271, unless stated otherwise.

**(a) Genuine repaint: `--inputs '{"calcBars":20000}'`.** The engine's calculation window then covers every bar in every run, so only lookahead or repainting could make the runs differ.

| Prefix n (last bar) | DOL Price | DOL Score | PoT % | Draw D | Ledger Hit % | Alert events (both runs) / differing keys |
|---|---|---|---|---|---|---|
| 5,771 (2026-03-16 22:00Z) | 0 / 5,771 | 0 | 0 | 0 | 0 | 3,540 / **0** |
| 6,021 (2026-03-31 17:00Z) | 0 / 6,021 | 0 | 0 | 0 | 0 | 3,708 / **0** |
| 6,258 (2026-04-15 08:00Z) | 0 / 6,258 | 0 | 0 | 0 | 0 | 3,848 / **0** |

**Result: IDENTICAL.** Under PineTS 0.13.1 semantics, no plotted value and no alert event of DOL v2 on any bar depends on later bars. This holds on 3 cuts, including bars inside the still-forming D and 240 bars.
- It is consistent with the study's code review [study: pine_eng §0.1: every MTF read is `[1]`-shifted with `lookahead_on`; the engine is gated on `barstate.isconfirmed`]. It is now confirmed by execution.
- GC 1h (N = 6,067), 6 cuts (5,567 / 5,657 / 5,734 / 5,824 / 5,900 / 5,991; 2026-03-08 22:00Z to 2026-04-02 16:00Z), `calcBars = 20000`, `--alerts`: **IDENTICAL** on all 6 cuts for all 5 plots, with 0 differing alert keys (`r9b/out/rt_base_prefix_cb20k_GC6.json`; full run 127.8 s).
- Classification: E (tool behaviour); grade **moderate**. That is strong as a PineTS result, but it does not cover TradingView-only behaviour (§6).

**(b) Calculation-window effect: default inputs (`calcBars = 5000`).** The window starts at `last_bar_index − 5000`, so it moves with the end of the loaded history.

| Prefix n | DOL Price | DOL Score | PoT % | Draw D | Ledger Hit % | Alert keys differing |
|---|---|---|---|---|---|---|
| 5,771 | 779 (first bar 770, last 5,770) | 4,618 | 768 | 44 (bars 872-915) | 4,698 (every bar from 1,073 on) | 406 |
| 6,021 | 471 (last 5,808) | 4,465 | 460 | 23 | 4,695 | 284 |
| 6,258 | 186 (last 5,808) | 4,165 (incl. bar 6,257: 61.99 vs 61.58) | 175 | 0 | 4,576 | 130 |

- These differences are **not lookahead**. Run (a) proves that. They mean the chart's own history changes when it is reloaded later:
  - a target choice made in mid-March 2026 (bar 5,808) differs depending on whether the chart was loaded 13 bars ago or now;
  - the displayed DOL Score and the ledger differ on every bar, the last bar included.
- This is the reload, alert and replay divergence that pine_eng PENG-10 predicted from code review ("magnitude none until Step 1 runs"). **It is now measured on the frozen baseline.**

**(c) Start-point parity: default inputs.** Each test run starts later; agreement is measured on the common bars.

Agreement is shown over all common bars and, as PENG-10 Step 1 specifies, over the last 1,000 bars (`--tail 1000`; run 2026-11-30, `r9b/out/rt_base_start_peng10.json`; the all-bars figures equal the previous attempt's run).

| Start | DOL Price: all / last 1,000 | DOL Score | PoT % | Draw D | Ledger Hit % |
|---|---|---|---|---|---|
| 250 (2025-04-07) | 97.44% / **99.7%** (last difference at bar 5,860) | 36.32% / 0% (differs to the end) | 87.39% / 99.7% | 95.93% / 100% (last difference at bar 4,780) | 38.43% / 0% (to the end) |
| 1,000 (2025-05-23) | 96.22% / **96.4%** (last difference at bar 6,261) | 21.00% / 0% | 40.41% / 93.0% | 96.36% / 98.0% (last difference at bar 5,998) | 41.04% / 0% |

With calibration off (`--inputs '{"useCal":false}'`, PENG-10 Step 1.4): NOCAL_RESULT

- PENG-10's acceptance rule is ≥ 98% agreement on target identity over the last 1,000 confirmed bars, with the first disagreement dying out within 2·H bars (H = `potH` = 30, so 60 bars). It compares targets by (kind, price, anchor time); the baseline plots expose only the price, so DOL Price is used as the proxy.
- **DOL v2 fails it.**
  - Start 250 meets the 98% level (99.7%), but its disagreements persist for 5,611 bars instead of dying out within 60.
  - Start 1,000 fails both parts: 96.4% over the last 1,000 bars, with a difference 10 bars before the end.
  - The learned state (`f_calMult`, ledger, race statistics) never converges: DOL Score and Ledger Hit % agree on 0% of the last 1,000 bars. This is what the study predicted from the unbounded cumulative sums.
- **Architectural requirement for APEX:**
  - plotted signal and target values must not depend on `last_bar_index` or on unbounded cumulative state;
  - ledger and calibration displays must either use bounded or decayed memory that converges (PENG-10 Step 2) or be labelled as history-dependent;
  - Phase 6 test T5 enforces this.

**(d) Live approximation: `fresh` engine, default inputs, the last 8 bars × 3 synthetic ticks, window of 1,200 closed bars.**

LIVE_RESULT

### 4.5 Harness defects found and fixed during characterisation [ran]

A harness that tests other code needs its own audit trail. These were found while characterising the toolchain, and each is fixed in the files in `apex/validation/pine/`:

| # | Defect | How it showed | Fix | Effect on earlier results |
|---|---|---|---|---|
| H-1 | `live` mode (fresh engine) built each tick's chart from `chart.slice(first, i)` without `skip`, so the live runs' higher timeframes lost all history before the live window, while the reference run kept it | The previous attempt's baseline live run (2026-11-29 08:06, harness state of commit 30ee4d6) reported 7-8 of 8 confirmed mismatches on every DOL plot. A controlled diagnostic (same bars; real clock vs a simulated clock at the bar close vs +400 days) gave identical values, so the clock was not the cause; the diff between commits 30ee4d6 and cbe81d2 shows the slice change | Live ticks keep the full HTF history (`skip: first`), as in the reference run | That FAIL is **withdrawn**: re-run with the fixed harness, the baseline passes (§4.4 d) |
| H-2 | Two prefix cuts can miss a lookahead leak | GC 1h control `leakHTF` passed with cuts N−500 and N−250 (§ "Coverage lesson" above) | Default 6 cuts spread over the last 500 bars | None on the baseline (its 3-cut and 6-cut runs agree) |
| H-3 | Plot offsets were not applied, so back-dating with `offset = -k` was invisible (R-11) | Probe P11 | Display positions are compared by default (`--raw-offsets` to disable); control `backHi`; lint APX6 | None: no project script uses `offset` |
| H-4 | After H-3, the `live` reference used display positions while live ticks were read at the computing bar | `backHi` showed 21/24 false live mismatches | The live reference reads the computing bar too | Only the control's live row |
| H-5 | `live` counted an alert true on several ticks as several alerts, although `freq_once_per_bar` fires once | Baseline sweep alert: 3 events on one bar | The log and README now call it an upper bound | Wording only |
| H-6 | `start` measured agreement over all common bars only, not PENG-10's last-1,000-bar window | Comparison with pine_eng PENG-10 Step 1 | `--tail W`; `--min-agree` applies to the tail | Adds the PENG-10 numbers in §4.4 c |

---

## 5. Runtime-parity register (PineTS 0.13.1 vs documented TradingView semantics)

Every PineTS result that touches one of these must be triaged, not taken at face value. APX5 in `validate.cjs` flags the source lines.

| ID | Divergence | Evidence | Handling |
|---|---|---|---|
| R-1 | Weekly, monthly (and multi-day) bars built by PineTS's own aggregation group the CME Sunday-evening session with the previous UTC week. Intraday and D bars are grouped by count and gaps, so one missing bar shifts the buckets | [ran] P2: 3,579/6,071 W and 1,142/5,671 M mismatches; [src] `aggregation.ts` (`_aggregateByRatio`, `timeframeBarStart` on UTC open times) | `run_pinets.mjs --agg session` (the default) groups by exchange trading date and anchors intraday buckets at the session open: 0 mismatches. TradingView's exact alignment for every exchange is **unverified** |
| R-2 | `time_tradingday` returns the calendar date of the bar's open, not 00:00 UTC of the day the session ends | [ran] P5; [doc] concepts/time.md:409; fixed in PineTS 0.14.0 per its changelog (line 55) [study clone] | Avoid in APEX, or derive it from `time("D")` + 1 day for overnight sessions. Tests that use it are invalid in 0.13.1 |
| R-3 | `session.isfirstbar/islastbar` split at midnight in `syminfo.timezone`; `session.ismarket` and the pre/post-market flags are constants | [ran] P5; [src] `Session.ts` | Use `time("D")` changes or `timeframe.change("D")` to detect a new session. APEX session logic must not rely on `session.*` flags in offline tests |
| R-4 | On a closed historical dataset, the last bar reads `barstate.isrealtime = true` and `ishistory = false` | [ran] P6; [doc] bar_states.md:63; fixed in 0.14.0 (changelog line 53) | Logic gated on `isrealtime/ishistory` behaves differently on the last bar offline. The confirmed-bar gate `barstate.isconfirmed` is correct |
| R-5 | The pivot tie rule is PineTS's stated rule (the newest equal value wins). TradingView's rule is unverified | [src] `pivotWindow.ts`; [ran] sensitivity 2/6,271 bars | Low impact. Note it in the Phase 6 structure tests |
| R-6 | **Streaming defect:** in `stream()`/`updateTail()`, a `request.security` secondary context rolls back its market data but not its plain-array `params`, so values are read from stale slots | [ran] probe `dbg_live2`: 51/60 live bars wrong for `D high[1]`. With the harness patch (truncate `params` in `_popLastBar`), 3/60, at each session's last bar | `--live-engine fresh` is the default. `stream` is labelled experimental and applies the patch. Report it upstream if the project chooses to; re-test after a PineTS upgrade |
| R-7 | `alert()` and `alertcondition()` in mode `realtime` fire on the dataset's last bar, even though TradingView fires only on realtime bars | [ran] P10 (1 + 1 events on bar 299 of 300; the P7 crossover probe showed 0 only because its condition was false on the last bar); [doc] alerts.md:22 | Alert counts come from mode `all` (backtest view) or from `--mode live`. Server-side behaviour is NOT RUN |
| R-8 | PineTS accepts invalid code: a global reassigned in a function, `plot()` in a local scope, and a 1-argument `matrix.sum` (with a mangled plot title) | [ran] P9, P1 | Never treat a PineTS run as a compile. Validator + APX lints + docs review, then the user's TradingView compile |
| R-9 | Strategy fills: PineTS needs a trade-through for limit orders, while TradingView fills on a touch | [study via WORKSPACE_INSPECTION §4.9 / I2 §5.4] | Does not apply to the indicator. Use a Python simulator for performance numbers |
| R-10 | `"0000-0000"` session VWAP: PineTS 0.10.0 gave hlc3, while the docs imply it never resets | [study: I2 T6, on 0.10.0]; not re-tested on 0.13.1 | APEX should not use a 24-hour session string for a VWAP reset. Re-probe if VWAP is used |
| R-11 | A plot's `offset` is stored only as a display option; the value is recorded on the computing bar. A naive per-bar comparison therefore cannot see back-dating | [ran] P11 | The harness applies offsets (display position) in `prefix`/`start` by default and reads the computing bar in `live`; APX6 flags negative offsets statically. Not a TradingView divergence: it concerns how outputs are read |

---

## 6. What this toolchain can and cannot prove

**Can prove (under PineTS 0.13.1 semantics, on the datasets used):**
- The script runs without runtime errors and produces non-na outputs after warm-up, across instruments, timeframes and input combinations (smoke).
- Exact per-bar equality between a Pine module's outputs and an independent Python/JS reference. This is the legacy ORB pattern: appended debug plots, asserted equality.
- No-repaint on confirmed bars (prefix), with controls showing the test can fail.
- Start-point sensitivity and convergence (start).
- Parity between historical and live-approximated confirmed values, plus provisional churn and duplicate-alert counts on synthetic or lower-timeframe ticks (live, approximation).
- Static red flags: validator errors, global reassignment, lazy-operand stateful calls, HTF reads without an offset.

**Cannot prove:**
- That TradingView compiles the script. PineTS and the validator both accepted invalid code (R-8). This is **NOT RUN** offline.
- That TradingView's values equal PineTS's on any construct beyond what the docs state, or on the divergences in §5. Equality to the docs-derived references is shown; equality to TradingView itself is not.
- Bar Replay behaviour (**NOT RUN**). The in-platform method is Bar Replay "Forward" over about 200 bars against a fresh load [study: pine_eng PENG-7, RE10143].
- Tick-level realtime behaviour, including rollback edge cases and `varip` intrabar semantics (**NOT RUN**; only approximated by `--mode live`, which must be labelled as such).
- Server-side alert behaviour: alerts run on a mirror image of the script, and their history only grows after creation [doc: alerts.md:23, via pine_eng §1.10]. **NOT RUN.**
- Plan-dependent history depth, the dataset start chosen by TradingView, the execution-time, memory and request limits, and Profiler timings. **NOT RUN** (the `start` mode measures the sensitivity, not TradingView's actual start).
- Visual output: label placement, colours, z-order, the user's "reference look". Drawings are checked only as object state.
- Non-standard charts (Heikin Ashi, Renko), symbol changes in the UI, and the yellow "may repaint" warning in the alert dialog.
- Anything about trading performance. That belongs to the Python statistics layer (`apex/validation/python`), not to PineTS.

---

## 7. How Phase 5 and Phase 6 should use it

**Phase 5 (development, single writer on `APEX_ULTIMATE.pine`), per module:**
1. `node validate.cjs APEX_ULTIMATE.pine`: 0 validator errors and 0 APX1/APX3 errors are required. Every APX2 warning is fixed or reviewed and suppressed with a reason. APX6 (negative plot offset) must be 0 on any signal, target or forecast plot.
2. `run_pinets.mjs` smoke on NQ 1h and ES 5m with default inputs: 0 runtime errors, 0 `unknown_tickers` and `missing_timeframes`, non-na core plots after warm-up.
3. **Reference parity for each new module.**
   - Append debug `plot()` lines with `--append`. They expose globals only, so keep module outputs as globals or export them through a debug plot block. Watch the 64-plot limit; split across runs.
   - Compare with the Python reference (`apex/validation/python`): exact equality for integers and booleans, a tolerance for floats.
   - This is the strongest offline evidence that the Pine code implements the specification.
4. `repaint_test.mjs --mode prefix` on every module that emits a signal, target or state. It must be IDENTICAL.
   - Run it with a calculation window that covers all bars, to separate true repaint from window effects.
   - Then run it again with the default window, to measure the window effect.
5. Avoid the constructs in §5 (R-2, R-3, R-4) in core logic, or make them testable some other way.
6. Keep `request.*` expressions free of `[0]` reads with `lookahead_on` (APX3). Keep `ta.*` out of lazy operands (APX2).
7. Before trusting any PASS on a new dataset, run `repaint_test.mjs --self-test --with-live` on it: all 12 control assertions must hold.
8. Keep every value that a confirmed alert or a BUY/SELL marker reads in a plot (or a `--append` debug plot), so `prefix` and `live` can see it. Drawings are compared only as end-of-run object state.

**Phase 6 (validation):**
- Run the experiments listed in the structured output (T1-T10), pre-registered with their pass criteria.
- Report every result with the dataset hash, the PineTS version and the exact command.
- Triage any difference against §5 before calling it a defect or a PineTS artefact.
- Mark the TradingView compile, Bar Replay, realtime ticks, server alerts, limits and the Profiler as **NOT RUN**, or "approximated (offline)" where `--mode live` was used. Give the user a short in-platform checklist: paste and compile; Bar Replay Forward over 200 bars against a fresh load; one live alert compared with the chart after a reload.

---

## 8. Mapping to the spec's required tests (§20.1 and §21)

| Spec test | Offline status with this toolchain |
|---|---|
| 1-9 Historical, out-of-sample, walk-forward, sensitivity, regimes, volatility, sessions, instruments, timeframes | PineTS can export the indicator's signals on any dataset (`run_pinets.mjs`, `--inputs`). The statistics belong to the Python layer. RUNNABLE |
| 10 Bar Replay | **NOT RUN** (in-platform only). `prefix` + `live` are offline approximations of what Bar Replay checks; report them as such |
| 11 Real-time behaviour | **APPROXIMATED** by `--mode live` (simulated clock, synthetic or 1m ticks). True realtime is NOT RUN |
| 12 Missing volume | RUNNABLE: `volume: NaN` / absent in the data. The loader keeps NaN, and a `volumetype` override is possible via `--symbol-info` |
| 13 Data gaps | RUNNABLE: delete bars from the JSON. Session aggregation is robust to missing bars (R-1) |
| 14 Symbol changes | **NOT RUN** as a UI action. Approximated by running the same script on different symbol presets (fresh state per run) |
| 15 Session boundaries | RUNNABLE with care: avoid R-2 and R-3 constructs. Session-aware HTF aggregation is in place |
| §21 red team: gaps, spikes, thin sessions, roll gaps, DST, tick sizes, asset classes, tiny/large timeframes, many objects | RUNNABLE on real or synthetic data (the sibling stress suite `apex/validation/stress/` uses this harness's library). DST is exercised by the real 2025-26 data (two US transitions). "Real-time candle updates" is APPROXIMATED (`live`) |

The APEX ∞ spec (`dev-notes/brief/APEX_INFINITY_SPEC.md`) adds two test lists that touch this toolchain:

| APEX ∞ requirement | Offline status |
|---|---|
| §26 zero-repaint audit: pivot and HTF confirmation, security requests, future references, lookahead, signal placement | RUNNABLE for plots: `prefix` (with the controls) plus `validate.cjs` APX3 and APX6. A pivot plotted at its confirmation bar passes `prefix` (control `lastPH`). A value shown with a negative `offset` fails it, because plots are compared at their display position (R-11; control `backHi`). **Not covered:** a drawing (label, box, line) placed at `bar_index - k` after confirmation, because drawings are compared only as end-of-run object state. Expose such markers as plots (e.g. `plotshape` at the confirmation bar) or review them by hand |
| §26 alert timing; "never allow an unconfirmed preview to trigger confirmed alerts" | APPROXIMATED: `live` reports alert events on unconfirmed ticks per alert. TradingView's server-side firing is NOT RUN |
| §26.1 historical/live equivalence: a live confirmed signal appears historically in the same place | APPROXIMATED: `live` compares each bar's confirmed live value with the historical run's |
| §26.1 targets not recalculated with future knowledge; lifecycle changes causally correct | RUNNABLE: `prefix` over every target and state plot, with `--alerts` |
| §26.1 forecast updates follow declared rules | RUNNABLE only for what is plotted or exported through debug plots; the rules themselves are checked by reference parity (§7, step 3) |
| Red-team 53 maximum drawing objects | RUNNABLE as object state: P7 shows PineTS enforces `max_*_count` with the documented garbage collection; count alive objects per bar via `--drawings`. Rendering is NOT RUN |
| Red-team 54 maximum practical historical window | PARTIAL: PineTS runs 20,000+ bars (§4.1 runs 16,786). TradingView's plan-dependent depth, execution-time and memory limits are NOT RUN |
| Red-team 55 insufficient warm-up data | RUNNABLE: `--bars` with a small N, or `--skip` close to the end |
| Red-team 56 realtime updates | APPROXIMATED (`live`) |
| Red-team 57 Bar Replay | NOT RUN (in-platform only) |
| Red-team 58 symbol change | NOT RUN as a UI action; approximated by fresh runs per symbol preset |
| Red-team 59 timeframe change | NOT RUN as a UI action; approximated by fresh runs per timeframe (1m to 1D data available) |
| Red-team 60 chart reload | RUNNABLE as a proxy: `prefix` with the default calculation window measures how much the visible history changes when the chart is reloaded later (§4.4 b), and `start` measures a different start bar (§4.4 c) |

---

## 9. Reproduction

```bash
SP=<scratchpad>; H=apex/validation/pine
cd $H && npm install --no-save pinets@0.13.1 pinescript-v6-validator@0.4.3
# static
node validate.cjs --json $SP/r9b/out/validate_all_v2.json --quiet $SP/brief/baseline_v2.pine ../../../indicators/dol_engine.pine ../../legacy/*.pine ../../legacy/mnq_orb/*.pine
# data (CME CSVs are UTC): see README for the CSV->JSON one-liner; files used: NQ_60, GC_60, ES_60, ES_5 (amt_data/cme)
# baseline execution
node run_pinets.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --out $SP/r9b/runs/base_NQ_60.json
node run_pinets.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/GC_60.json --tf 60 --symbol GC --out $SP/r9b/runs/base_GC_60.json
node run_pinets.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/ES_5.json  --tf 5  --symbol ES --out $SP/r9b/runs/base_ES_5.json
# probes (support matrix): P1-P9 with independent JS references; P10 alert modes; P11 plot offsets
node $SP/r9b/probes/probes.mjs            # writes $SP/r9b/out/probes.json
node $SP/r9b/probes/p2_check.mjs $SP/r9b/data/NQ_60.json 60 NQ $SP/r9b/probes/p2_htf.pine session|pinets   # $SP/r9b/out/p2_check_rerun.txt
node $SP/r9b/probes2/p10.mjs
# controls: built-in self-test on every dataset, then the C1 script for the stream engine
node repaint_test.mjs --self-test --with-live --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --out $SP/r9b/out/rt_selftest3_NQ_60.json   # also GC_60, ES_5
node repaint_test.mjs --script $SP/r9b/probes/C1_repaint_controls.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode live --live-bars 30 --ticks 4 --live-window 1500 --live-engine stream
# baseline repaint / reload / start-point / live
node repaint_test.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13 --alerts [--inputs '{"calcBars":20000}']
node repaint_test.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/GC_60.json --tf 60 --symbol GC --mode prefix --alerts --inputs '{"calcBars":20000}'
node repaint_test.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within 60 [--inputs '{"useCal":false}']
node repaint_test.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode live --live-bars 8 --ticks 3 --live-window 1200 [--alerts]
```

The probe scripts (`r9b/probes/`, `r9b/probes2/`) live in the session scratchpad, which a cleanup can erase. They are not among this role's assigned output files; copying them to `apex/validation/pine/probes/` is listed as an open issue.

## 10. Sources

**Opened in this session:**
- Docs mirror, `jabez4jc_pinescriptv6`:
  - concepts/other_timeframes_and_data.md:99, 192-247 (gaps, lookahead semantics);
  - concepts/bar_states.md:63-67;
  - migration_guides/to_pine_version_6.md:777-809 (lazy `and`/`or`);
  - concepts/alerts.md:22, 104, 165;
  - visuals/lines_and_boxes.md:22, 107, 1223;
  - reference/ta.md:1206-1218 (pivothigh signature; no tie rule stated).
- Docs mirror, `mmmy_pine-script-doc-v6`: concepts/time.md:262, 407-411 (`time_tradingday`); language/user-defined-functions.md:32 (no global modification).
- PineTS 0.13.1 source (npm source map): `marketData/aggregation.ts`, `timeframe.ts`, `namespaces/request/methods/security.ts`, `utils/findSecContextIdx.ts`, `namespaces/Barstate.ts`, `namespaces/Session.ts`, `namespaces/ta/utils/pivotWindow.ts`, `PineTS.class.ts` (stream, `_runPaginated`, `updateTail`, `_popLastBar`, `_snapshotVarState`), `Context.class.ts` (precision).
- PineTS 0.14.0 CHANGELOG in the study's clone (`study/pine_eng_tools/pinets/CHANGELOG.md`, lines 3, 53, 55, 60-86).
- npm registry metadata for `pinets` and `pinescript-v6-validator` (`npm view`, 2026-11-29).
- The study report `study/pine_eng.final.md` (re-opened 2026-11-30): §1.2, §1.10, §1.16, §1.17, PENG-7 and PENG-10.
- `dev-notes/brief/APEX_ULTIMATE_SPEC.md` §19-25 and `dev-notes/brief/APEX_INFINITY_SPEC.md` §25.2, §26-26.1 and red-team tests 53-60 (opened 2026-11-30).
- `pinescript-v6-validator` README and type definitions.
- Legacy harness: `apex/legacy/mnq_orb/{validate.cjs, run_pinets.mjs, verify.py}`.

**Verified by study and inspection reports (not re-opened at source):**
- pine_eng §0, §1.2, §1.10, §1.16, §1.17, PENG-6/7/10;
- WORKSPACE_INSPECTION §4.6-4.9;
- I2_signal_lineage §5.

TradingView's own pages (reference manual, support articles) are **unverified** here, because tradingview.com is blocked.
