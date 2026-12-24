# Offline Pine toolchain: what it can and cannot prove

Role R9b (Pine engineering + QA). Drafted 2026-11-29, completed 2026-11-30. Red-teamed by R10 in three passes (2026-12-03, and two on 2026-12-04); the changes and residual concerns are listed in the last section, "Red-team review (R10)". The harness is in `apex/validation/pine/` (`validate.cjs`, `run_pinets.mjs`, `repaint_test.mjs`, `README.md`). Scratch evidence (probe scripts, raw outputs) is in the session scratchpad under `r9b/`; the commands in §9 regenerate every number quoted here.

The 2026-11-30 session resumed an interrupted draft. It did not take the draft on trust; it re-ran these on the final harness code:
- the validator and lint table (§2.1);
- the whole probe suite (§3). All 136 verdicts and their details are identical to the first run; only wall times differ;
- the three CME self-tests and control C1 (§4.3). All numbers are identical;
- the baseline live approximation (§4.4 d). The earlier live result came from an older harness version.

It then added:
- a smoke matrix over the baseline's modes and styles (§4.1);
- gzip input for the data lab's files;
- a first 24×7 self-test (BTC 1h). It **failed 2 of 12 controls**, which exposed harness defect H-9: in `grid` mode, `lookahead_off` was invisible. The defect is fixed and BTC now passes 12/12 (§4.3, §4.5);
- lint APX7 and control C2 for `lookahead_off` requests;
- parity entry R-12;
- the pre-registered Phase 6 tests (§7.1).

Only the first self-tests ran on an idle machine. Everything after them shared 4 CPUs with other agents (load average about 40), so wall times here are not performance figures.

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
   - static checks: `pinescript-v6-validator` 0.4.3 plus seven APEX lints (APX1-APX7) written for this project;
   - an offline Pine runtime: PineTS 0.13.1, whose own README calls native v6 support "experimental" [study: pine_eng §1.17];
   - a syntax parser: pynescript, via `dev-notes/tools/pine_parse.sh` (a copy is in the session scratchpad's `tools/`).

   A clean result in all three is the project's offline gate, and it is **not sufficient**: TradingView can reject what they accept (R-8). It is a gate, not a logical necessity, because heuristic tools can also reject valid code [R10 third pass]. The TradingView compile stays the user's step, and VALIDATION_REPORT must mark it NOT RUN offline. (E, strong.)
2. **PineTS accepts scripts that TradingView rejects, and the validator misses some of them** [ran]:
   - P9: PineTS executed a script with two TradingView compile errors, a global reassigned inside a function and `plot()` in a local scope. The validator caught the `plot()` error (S7) but not the global reassignment. The new lint APX1 caught that one.
   - P1: PineTS silently ran an invalid one-argument `matrix.sum()` and mangled the plot title.
   - On the legacy XAUUSD script, APX1 catches the global-reassignment compile error that both tools missed (lines 731-746, 5 hits). APX2 catches its lazy `and`-operand `ta.crossover/crossunder` calls at 297-298, 458-459 and 475-476, plus two more at 452 and 469.
3. **DOL Engine v2 (the frozen baseline) EXECUTES in PineTS on real CME data with no runtime error or warning** [ran]:
   - NQ 1h: 6,271 bars in 54.6 s;
   - GC 1h: 6,067 bars in 49.1 s;
   - ES 5m: 16,786 bars in 107.6 s.

   All 5 plots, all 4 alertconditions and the 4 `alert()` calls produce events. Drawings (labels, lines, boxes, table) are created and garbage-collected. Nothing in the baseline failed to run.
   - A smoke matrix of 10 runs also passed (§4.1): every Trading Mode × both Display Styles with the full accuracy panel, PoT Analytic, and panel and calibration off. It gave 0 runtime errors or warnings and 0 missing data.
4. **Construct support matrix (§3): 34 construct groups (38 with R10's rows 35-38), most of them compared with independent JavaScript references on real data** (136 checks in `probes.json`; re-run on the final harness with identical verdicts). Not every row has a reference: row 20 rests on source reading only, rows 28-29 record state without one, row 33 is a negative control, and rows 31 (P10) and 34 (P11) come from separate probe scripts. The references were written by the same role as the harness, so a rule shared by both (the CME trading-day grouping) is a common-mode assumption, not an independent check [R10].
   - Exact match: UDTs, methods, arrays, maps, matrices; every `ta.*` function asked for (including warm-up seeds); `request.security` with `[1]`+`lookahead_on`, `lookahead_off`, tuples, `gaps_on`; `request.security_lower_tf`; intermarket requests; timezone-aware time functions; `var`; historical `barstate.isconfirmed`; drawing setters and getters with garbage collection; `alert()` and `alertcondition()` events; and the v6 semantics (lazy `and`/`or`, int division, dynamic `for` bounds).
   - **Divergences found** (the parity register, §5):
     - PineTS's own weekly/monthly aggregation misplaces the Sunday-evening CME session (3,579 of 6,071 bars wrong). Fixed in the harness by session-aware aggregation.
     - `time_tradingday` is wrong for overnight sessions.
     - `session.isfirstbar/islastbar` split at midnight.
     - `barstate.isrealtime/ishistory` are wrong on the last bar of a closed dataset.
     - The streaming engine reads `request.security` values from stale slots (a PineTS rollback defect: 51 of 60 live bars wrong; 3 of 60 with a harness patch).
     - PineTS has no "confirmed realtime" state for HTF requests (R-12). The harness's partial-bar convention restores TradingView's realtime value on the chart's last bar.
     - [R10] Time functions on another timeframe (R-13): `time(tf, bars_back = -1)` is na on every bar; `time_close("D")` returns the session open; intraday `time(tf)`, `time_close(tf)` and `timeframe.change(tf)` follow a UTC 4-hour grid that disagrees with PineTS's own session-anchored `request.security("240")` buckets on every bar. `timeframe.change("D")` and `("W")` are correct. The live engine's `f_tfClosed` gate uses these functions; offline it fires on 1 of 276 D closes, and every one of its 1,635 240 fires falls inside a forming session-anchored 240 bucket. So PineTS runs do not exercise its HTF-close path as TradingView would; it feeds only the last-bar table.
5. **The no-repaint test works and has been shown to fail when it should** (controls, §4.3).
   - The prefix test flags a lookahead-without-offset read, a `lookahead_off` read, a `last_bar_index` window, a value back-dated with a negative plot offset, and (in start mode) cumulative state.
   - It passes `[1]`+`lookahead_on` and a late-confirmed pivot.
   - The built-in `--self-test` (12 assertions with `--with-live`) passes on NQ 1h, GC 1h, ES 5m and BTC 1h.
   - On BTC it first failed 2 of 12. In `grid` aggregation the partial HTF bar kept its calendar close, so `lookahead_off` was invisible to prefix and live (H-9). The fix closes the partial bar at its last sub-bar in every mode. APX7 now flags `lookahead_off` statically. Control C2 shows that, in PineTS, `expr[1]` with `lookahead_off` (the legacy XAUUSD pattern) also differs between live and history.
   - One lesson from the controls: with only two prefix cuts on GC 1h, the leak control PASSED, because the day's high had already printed at both cut points. The default is now 6 cuts.
6. **DOL v2 baseline repaint results (§4.4):**
   - **No repaint at the tested cuts.** With the calculation window covering all bars (`calcBars = 20000`), every plot and every alert event is identical between the full run and prefixes ending at 5,771, 6,021 and 6,258 bars (NQ 1h), and at 6 cuts on GC 1h. A prefix test only sees dependencies that cross a cut (bar i reading a bar at or after the cut), so this is evidence at those cuts, not a proof for every bar pair. R10 re-ran the NQ case with alert messages compared too (§4.4 a), and ran the live (post-overhaul) engine at the 6 default cuts: IDENTICAL as well (§4.4 a).
   - **Reload dependence is real.** With the default 5,000-bar window, the window start moves with `last_bar_index`:
     - DOL Price differs on 186-779 past bars;
     - DOL Score and the ledger differ on almost every bar, the last included.
   - **Start-point parity FAILS PENG-10's rule** (≥ 98% over the last 1,000 bars and disagreements gone within 60 bars).
     - Target-price agreement over the last 1,000 bars is 99.7% (start 250) and 96.4% (start 1,000). The disagreements are sporadic and keep recurring: short episodes (at most 15 and 23 consecutive bars) until bar 5,860 and 6,261, thousands of bars after the start.
     - DOL Score and the ledger agree on 0% of those bars (exact comparison; the typical DOL Score gap is about 0.18 points, the largest 36): the learned state does not converge within the sample.
     - With calibration off, target agreement rises to 99.9% / 99.6% and DOL Score to 98.3% / 95.3%, but disagreements still recur thousands of bars after the start. A second path-dependent component remains (hypotheses in §4.4 c).
     - [R10] The rule's "dying out within 2·H bars" can be read strictly (the last disagreement within 60 bars of the start; the harness's reading) or per episode (every run of disagreements ends within 60 bars). The FAIL holds under both readings with default inputs (start 1,000 is below 98%; DOL Score has a 2,680-bar episode). With calibration off it also holds under both readings: DOL Price and DOL Score have only short runs, but PoT % and Draw Direction D have runs of up to 246 and 86 bars (start 250) and 276 and 70 bars (start 1,000), and at start 1,000 DOL Score and PoT % are below 98% (§4.4 c).
   - This is the PENG-10 risk, measured for the first time. APEX must not let plotted signals depend on `last_bar_index` or on unbounded cumulative state.
   - **Live approximation PASSES on confirmed values** (NQ 1h, the last 8 bars × 3 synthetic ticks): 0/8 confirmed mismatches on all 5 plots.
     - Only `DOL PoT %` moves intrabar.
     - The sweep alert fires on unconfirmed ticks by design. Its condition, a touch of a committed level, is monotone within the bar (§4.4 d).
7. **Not reproducible offline, so mark NOT RUN or "approximated":** the TradingView compile, Bar Replay, tick-level realtime, server-side alerts, plan-dependent history depth, execution-time and memory limits, the Profiler, chart rendering, non-standard chart types, and symbol changes.
   - `repaint_test.mjs --mode live` approximates realtime with a simulated clock (§4.2). It must be reported as an approximation.

---

## 1. Components, versions, provenance

| Layer | Tool | Version | Status |
|---|---|---|---|
| L1 static | `pinescript-v6-validator` (MIT) | 0.4.3, latest on npm (checked 2026-11-29) [ran] | Line-based checker, no AST or type inference (its README). 475 function signatures; semantic checks S1-S10 |
| L1 static | APEX lints APX1-APX7 in `validate.cjs` | written here | Regex heuristics (§2.2); validated on known legacy defects and controls |
| L0 syntax | pynescript via `dev-notes/tools/pine_parse.sh` | venv in scratchpad | Syntax only. Earlier diff-mode runs on the overhaul passed (160 and 163 chunks, `parse_run1.txt`, `final_fix_parse.log`). A full parse of the baseline (415 chunks) was started on 2026-11-29 and stopped because the shared machine was overloaded (load average about 22 on 4 CPUs). It was restarted on 2026-11-30 at low priority (load average about 40). When this document was finalised it had reached chunk 157 of 415 after 27 minutes, and it had no verdict yet, because the wrapper prints results only at the end (`r9b/out/parse_baseline_full2.txt` receives them if the run completes). **A full L0 parse of the baseline therefore remains NOT RUN.** For APEX, run it in diff mode (`pine_parse.sh NEW OLD`) on each Phase 5 change, which checks only the changed chunks |
| L2 runtime | PineTS (AGPL-3.0; LuxAlgo) | **0.13.1**, the newest on npm (published 2026-10-27) [ran: `npm view`; R10 re-checked 2026-12-04: still `latest`, and the validator is still 0.4.3] | The study's GitHub clone is 0.14.0 (2026-11-13, not on npm) [study: pine_eng §1.17; its CHANGELOG lines 53, 55]. 0.14.0 lists fixes for two divergences found here (R-4 `isrealtime`, R-2 `time_tradingday`). It is unknown whether it fixes R-6 |
| Runtime host | Node | v22.23.5 | |

The legacy MNQ ORB harness pinned PineTS 0.10.0 [study via WORKSPACE_INSPECTION §4.9]. Its known blind spots carry over unless re-tested:
- it accepted a script TradingView rejects;
- it gave a VWAP equal to hlc3 on a `"0000-0000"` session;
- it does not model limit fills on a touch.

**Version policy:** pin exact versions (`npm install --no-save pinets@0.13.1 pinescript-v6-validator@0.4.3`). Every result file records `meta.pinets`. Upgrade only as a controlled change that re-runs the probe suite (§9) and updates §3 and §5.

---

## 2. Static layer results

### 2.1 Validator 0.4.3 on the baseline and the legacy scripts [ran]

Re-run 2026-11-30 with identical results (`r9b/out/validate_all_v3.json`). "Lines" is the count `validate.cjs` prints, which is `wc -l` + 1 because every file ends with a newline.

| File | Lines | Validator errors / warnings | APEX lint errors / warnings / info |
|---|---|---|---|
| `baseline_v2.pine` (frozen DOL v2, SHA-256 `ed19e7b2…`) | 2,449 | **0 / 2** | 0 / 0 / 8 |
| `indicators/dol_engine.pine` (live, post-overhaul, SHA-256 `b542af8c…`, unchanged since commit 48fb4d3) | 2,683 | 0 / 2 | 0 / **3** / **8** after R10's second pass (0 / 0 / 9 after its first; 0 / 0 / 8 originally). The 3 warnings are APX3 at lines 975-977 (see below); the info adds APX5 at 593 (`time_close(tf)`), 594 (negative `bars_back`) and 1020 (weekly request) |
| `legacy/dol_engine_v2_00a405a.pine` (byte copy of the baseline) | 2,449 | 0 / 2 | 0 / 0 / 8 |
| `legacy/DOL_Engine_early.pine` | 2,549 | 0 / 1 | 0 / 0 / 7 |
| `legacy/XAUUSD_Fast_Balanced_Pro.pine` | 1,249 | 0 / 6 | **5 / 13** / 3 (8 before APX7 was added; the 5 new warnings are APX7 at lines 360-364) |
| `legacy/buy_sell_indicator.pine` (v5) | 118 | **1** / 5 | 0 / 0 / 1 |
| `legacy/liquidity-flow-pro.pine` | 1,616 | 0 / 0 | 0 / 0 / 5 |
| `legacy/mnq_orb/MNQ_5m_ORB_Signals.pine` | 307 | 0 / 0 | 0 / 0 / 2 |
| `legacy/mnq_orb/MNQ_5m_ORB_Strategy.pine` | 150 | 0 / 0 | 0 / 0 / 1 |

Details:
- **Baseline warnings:** two S3 warnings ("accumulator lifetime", `liqEvt` at line 1582 and `nextId` at line 1655). The overhaul classed them as intentional [HANDOFF: "2 intentional warnings"].
- **Baseline APX3 info:** the four `request.security(..., lookahead_on)` calls evaluate user functions (lines 923-925 `f_structure`, line 939 `f_htfFvg`). Since R10 the lint reads each function's return expression: every returned element carries a visible `[n>=1]` offset, so these stay info. Whether each offset covers the whole returned value is still review evidence, not proof. The prefix test (§4.4) is the empirical check.
- **Live-file APX3 warnings (R10):** lines 975-977 request `f_structure(biasLen)`, whose last two returned elements (`bias, ibias`) carry no offset. That is deliberate in the overhaul: the unshifted values (`htfBiasN`, `htfIBN`, …) are read only when `f_tfClosed(tf)` says the HTF bar has closed (lines 988-996), and they feed only the last-bar dashboard table (lines 2525, 2557). So the warning is correct as "review required", not a confirmed leak. The gate's correctness on TradingView rests on `time_close(tf)` and `time(tf, bars_back = -1)`, which PineTS does not reproduce (R-13); offline the gate fires mid-bucket on 240 (1,635 of 1,635 fires) and almost never on D. Before APEX reuses the pattern: suppress with a reason after review, or read `[1]` only.
- **Buy/Sell error:** the validator error is `label.style_label_lower` at line 116, an unknown constant. The inspection also found it [WORKSPACE_INSPECTION §4.7].
- **Do not follow the validator's S1 advice literally** [R10, ran on C2]. S1's message says "Use close[1] or pass lookahead=barmerge.lookahead_off explicitly". The docs say `lookahead_off` still returns the forming HTF bar on realtime bars and repaints after a reload [doc: other_timeframes_and_data.md:246]; the only recommended form is `expr[1]` with `lookahead_on` (:426). Following S1's second suggestion produces an APX7 finding.
- R10 re-ran this table on 2026-12-03 with the original code (identical) and after the R10 lint fixes (§2.2). After the first pass the only change was one new APX5 info on the live file. After the second pass (2026-12-04, `r10b/out/validate_all_after3.json`) the baseline and every legacy file are still unchanged; the live file changes as stated in its row. One intermediate version of the APX5 regex lost the line-1020 hit; the re-run caught it and the final regex restores it (§2.2).
- R10's third pass (2026-12-04, `r10d/out/validate_all.json` before and `validate_all_after2.json` after its lint changes) re-ran all nine files: every count in the table is unchanged, and the finding-level diff is empty. One intermediate version of the new APX2 rule raised 4 false positives on `liquidity-flow-pro.pine` (a tuple returned on its own line was read as a history reference); the diff caught it and the final rule has none. The in-progress `apex/APEX_ULTIMATE.pine` (snapshot SHA-256 `a7147c91…`) gives the same findings under the old and the new lints (0 errors, 3 warnings, 8 info).

### 2.2 The APEX lints (validate.cjs)

| ID | Severity | Detects | Validation evidence [ran] |
|---|---|---|---|
| APX1 | error | `:=` / `+=` … on a global variable or (since R10) on a **parameter** inside a user function. TradingView rejects both [doc: mmmy language/user-defined-functions.md:32, "cannot modify its declared parameters or any global variables"; jabez language/user_defined_functions.md:1042-1044] | Catches XAUUSD `f_killLines` at lines 734, 737, 740, 743 and 746 (all 5 reassignments), which the validator and PineTS missed. 0 hits on the baseline, the live file and the other legacy scripts. 1 hit on the P9 negative control. R10: a parameter reassignment in a multi-line body (`f(int n) =>⏎    n := n + 1`) was not flagged before; it is now (adversarial input `r10b/lint/adv.pine`). R10 third pass: a **single-line** body (`f() => counter := 0`, `f(x) => x := x + 1`) was still skipped, although this row cited the one-line form as caught; it is now checked (`r10d/lint/adv3.pine`, 2 errors). The validator 0.4.3 flags neither |
| APX2 | warning | `ta.*` / `request.*` in the right operand of `and`/`or`. v6 evaluates lazily, so the call is skipped on some bars [doc: migration_guides/to_pine_version_6.md:777-809; probe P8 confirms PineTS is lazy] | Catches XAUUSD 297, 298, 458, 459, 475 and 476 (the inspection's D2), plus 452 and 469 (same pattern, `iEngC and ta.crossover(...)`). 0 hits on the baseline. R10: it missed an operand on a Pine-wrapped line (`a and⏎     ta.crossover(...)`); fixed by joining lines indented by a non-multiple of four [doc: writing_scripts/style_guide.md:206-214]. Calls inside `if`/ternary/loop scopes are not linted; TradingView's compile warning CW10003 covers them and, per its text, and/or operands too [doc: errors/CW10003.md]. R10 third pass: a **user function or method** in the right operand whose body uses `ta.*`/`request.*` or the `[]` history operator, directly or through another user function, was missed (`c = a and f_cross()`); it is now flagged. Controls: `r10d/lint/adv3.pine` (1 hit), `adv4.pine` (CW10003's own `previousValue(source) => source[1]` example and a transitive caller flagged; a tuple-returning function without history not flagged). 0 new hits on the nine files of §2.1 |
| APX3 | error / warning / info | `request.security(..., lookahead_on)` without an `[n>=1]` offset. Error: a plain expression, or (since R10) **any element of a tuple** `[a[1], b]`, without an offset. User functions (since R10): warning when a returned element (the function's last top-level line) has no visible offset; info when every returned element has one. When the return line cannot be located, the old body rule applies (info if the body contains an offset) | Baseline: 4 info (every returned element offset). Live file: 3 warnings (`f_structure` returns unshifted `bias, ibias`, §2.1) and 1 info. R10 fixed two false negatives: a tuple with one unshifted element passed if another element was shifted, and a function returning an unshifted value passed if any line of its body had an offset. R10 third pass: an offset held in a variable (`high[n]`) was an **error** like a plain `high`, a false positive at error severity; it is now a warning (safe only if the offset is ≥ 1 on every bar). `high[0]` and an offset applied outside the call (`request.security(…, high, lookahead_on)[1]`) remain errors (`r10d/lint/adv3.pine`) |
| APX4 | info | Constructs whose realtime behaviour cannot be tested offline: `varip`, `barstate.isrealtime/isnew`, `timenow`, `alert()`, `alertcondition()`, `calc_on_every_tick`, viewport, `last_bar_index` | Baseline: `last_bar_index` (lines 1519, 1525, 2038), `alert()` (2080-2087), `alertcondition()` (2090-2093) |
| APX5 | info | Constructs on the PineTS parity register (§5) | Baseline: `barstate.ishistory` (line 1525). Its PineTS last-bar value differs from TradingView's (R-4). R10: the weekly/monthly entry matched `"W"` on source whose string literals had been blanked, so it could never fire. Fixed (it now reads the literals); it flags the live file's `f_tfSafe("W")` request at line 1020. R10's second pass: the regex now allows one level of nested call before the literal (`ticker.new(...)`, previously missed) or around it (`f_tfSafe("W")`); 10 test cases, 9 as intended (`r10b/py/apx5re.mjs`). It also added three R-13 entries: `time_close(tf)`, a negative `bars_back`, and intraday `time()` / `time_close()` / `timeframe.change()` (live file lines 593, 594). Not detected: a timeframe passed through a variable or `input.timeframe()`, a literal two calls deep, or a literal on a wrapped continuation line |
| APX6 | warning | A plot-family call (`plot`, `plotshape`, `plotchar`, `bgcolor`, `fill`, …) displayed with a negative `offset`: the value is shown before the bar that computed it, which back-dates a pivot or signal (APEX ∞ §26) | Flags both lines of probe P11 (`offset = -5`). 0 hits on the baseline, the live file and every legacy script (none uses `offset`). The validator does not flag it |
| APX7 | warning | `request.security(...)` with `lookahead_off` (explicit or default) on another timeframe. On realtime bars it returns the forming HTF bar's values, so values change after a reload; with `expr[1]` the realtime value is one HTF bar fresher than the historical one [doc: other_timeframes_and_data.md:246, 426 ("the only recommended method to avoid repainting" is `[1]` + `lookahead_on`); repainting.md:138-140]. Added 2026-11-30 because the dynamic detection of `lookahead_off` rests on the harness's partial-bar convention: it was missing in `grid` mode until H-9, and it is invisible at cuts that end an HTF period (§4.3, R-12) | Flags XAUUSD lines 360-364 (`close[1]` / `ta.ema(...)[1]` with `lookahead_off`) and both `lookahead_off` lines of control C2. Does not flag C2's `[1]`+`lookahead_on` or same-timeframe call. 0 hits on the baseline, the live file and the other legacy scripts. R10 third pass: (1) a `lookahead` argument that is not a literal (`lookahead = la`) was reported as "lookahead_off" and skipped by APX3; the message now names it as unresolved. (2) The "only recommended" wording is the concepts page's (other_timeframes_and_data.md:426). The reference manual shows a second technique, an index switch `request.security(…, close[barstate.isrealtime ? 1 : 0])[barstate.isrealtime ? 0 : 1]` with the default `lookahead_off` [doc: jabez reference/request.md:242-245; mmmy pine-script-reference/Functions.md:10045-10048]. APX7 flags it too; it is not testable offline because it depends on `barstate.isrealtime` (R-4). APEX should keep `[1]` + `lookahead_on` |

**Limits:** the lints are regex heuristics on comment- and string-blanked source.
- They do not resolve types or scopes beyond simple declarations.
- They miss reassignment through nested function calls, and function headers wrapped over several lines (APX1). Since R10, a header whose default arguments contain calls (`f(x = math.max(1, 2)) =>`) is recognised; before, it was skipped.
- APX3 judges each tuple element as a whole [R10, ran on `r10b/lint/apx3_limits.pine`]: an element that contains any `[n>=1]` passes, so `close[1] + high` is **not flagged**; an element that starts with a user-function call is judged by that function alone, so `f_ok() + close` gets only info. A function whose value is returned from inside an `if`/`switch` block, or a multi-line function wrapped in an unusual way, falls back to the body rule. The prefix test with its controls is the backstop for these misses.
- APX6 misses an offset passed through a variable (`plot(x, offset = k)` with `k = -5`); APX7 treats a timeframe variable that equals the chart timeframe as another timeframe (false positive; suppress after review).
- [R10 third pass] APX2 searches the whole rest of the logical line after `and`/`or`, so a stateful call in a later, unconditional argument of the same statement is also flagged (false positive). User functions are keyed by name, so for overloads or a method and a function that share a name only the last definition is examined (APX2 and APX3). APX3 cannot prove a variable offset is ≥ 1 (now a warning). APX7 also flags the reference manual's `barstate.isrealtime` index switch.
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
| 17 | `hour/minute/dayofweek/dayofmonth(time, tz)`, `hour(time)` in `syminfo.timezone`, `timestamp(tz, …)`, `str.format_time`, `time_close`, `time("D")` | **Supported** | P5: 11 checks × 2 datasets identical. `time("D")` equals the 17:00 CT session open. "`time_close`" here is the built-in **variable** (the chart bar's close); the **function** `time_close(tf)` is row 36 [R10] |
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
| 35 | `time(tf, bars_back = -k)`, `time_close(tf, bars_back = -k)` (future bars) [R10] | **Unsupported** | P12 (NQ 1h, 2026-12-04): `time(…, bars_back = -1)` is na on 6,271/6,271 bars for `timeframe.period`, `"D"` and `"240"`. P12b (600 bars): `time_close(…, bars_back = -1)` is na on 600/600 for `timeframe.period` and `"D"`, while a positive `bars_back = 1` equals `time[1]` on 599/599. The docs define a negative `bars_back` from -1 to -500 as "the expected time of a future bar" [doc: mmmy pine-script-reference/Functions.md:16689; jabez concepts/time.md:735] (R-13) |
| 36 | `time_close(tf)` on another timeframe [R10] | **Unsupported** | P12/P13: `time_close("D")` equals `time("D")`, the session **open**, on 6,270/6,271 NQ bars and differs from `request.security("D", time_close, lookahead_on)` on 6,270. `time_close("240")` returns the 4-hour bucket's open on 4,636 bars and its close only on the 1,635 bars that end a UTC-grid bucket. The docs define the function as the closing timestamp of the `tf` bar [doc: jabez reference/time.md:380; concepts/time.md:1278] (R-13) |
| 37 | `time(tf)`, `timeframe.change(tf)` on an intraday higher timeframe (`"240"`) [R10] | **Partial**: internally inconsistent | P13/P14: `time("240")` starts buckets at 00/04/08/12/16/20 UTC, while PineTS's own `request.security("240", time)` buckets are session-anchored; the two differ on 6,271/6,271 NQ bars in both `session` and `pinets` aggregation. `timeframe.change("240")` follows the UTC grid (0 mismatches against `time("240")` changes; 3,206 NQ, 717 ES 5m and 3,112 GC bars differ from the `request.security` bucket changes). Which grid TradingView uses for CME is **unverified** (row 6) (R-13) |
| 38 | `timeframe.change("D")`, `timeframe.change("W")` [R10] | **Supported** | P14: 0 mismatches against `time("D")` changes and against the session-aggregated W bucket changes on NQ 1h (6,271), ES 5m (16,786) and GC 1h (6,067) bars. These are the only R-13-family calls in the baseline (lines 945-946), so R-13 does not affect its documented results |

Totals:
- The consolidated run (`r9b/out/probes.json`) made **136 checks: 109 MATCH, 12 RUNS, 9 MISMATCH, 5 INFO, 1 ACCEPTED**.
  - All 9 mismatches are the divergences listed as R-1 to R-4 in §5: R-1 (1, the M series under PineTS aggregation), R-2 (2), R-3 (4), R-4 (2).
  - The ACCEPTED check is the negative control: PineTS accepted invalid code.
  - It was re-run on 2026-11-30 against the final harness library (`probes_rerun.log`; the first run is kept as `probes_2026-11-29.json`). All 136 verdicts and detail strings are identical; only the eight "executes" rows differ, in wall time.
- Outside that file: `p2_check.mjs` (3 runs × 9 D/W series: 26 MATCH, 1 MISMATCH, the W series under PineTS aggregation, R-1) and P10 (alert modes, 2 checks confirming R-7), both run 2026-11-30.
- R10's probes P12-P14 (`r10b/probes/`, outputs `r10b/out/P12*.json`, `P13*.json`, `P14*.json`, summarised by `r10b/py/r13.py`) add rows 35-38. They are compared with the probe's own consistency relations (`request.security` buckets, `time("D")` changes) and with the documented definitions, not with an independent JS reference.
- By construct group (34 rows): 25 supported, 5 partial or conditional (W/M aggregation, `varip`, `isrealtime/ishistory`, pivot ties unverified, plot offsets), 4 unsupported (`time_tradingday`; `session.isfirstbar/islastbar`; the constant `session.ismarket/ispremarket/ispostmarket`; compile checks). With R10's rows 35-38: 26 supported, 6 partial, 6 unsupported (38 rows). Rows 28-31 "run" or are "supported as events" and are counted as supported. (The previous version said 26 / 5 / 3, which counts rows 19 and 20 once and does not sum; R10 recounted the table.) Each verdict holds only for the constructs and datasets probed (E, tool behaviour; grade **strong for PineTS-vs-reference equality**, **none for PineTS-vs-TradingView equality** beyond what the docs state).

Not probed, so their status is **unknown**:
- `request.security` with a dynamic `series string` symbol or timeframe, and `calc_bars_count`;
- `request.economic/financial/dividends`;
- `ta.vwap` with anchors;
- `ticker.new/modify` and Heikin Ashi;
- `strategy.*` (the legacy harness found a fill-rule difference);
- `log.*`;
- `input.*` overrides by title, beyond one case. By variable name they are verified by effect for `calcBars`, `useCal`, `modeIn`, `uiStyle` and `accView` (§4.1, §4.4). The smoke matrix cannot show `potModel`, because it stores only non-null counts and the Analytic run equals the default on all of them. R10 ran an A/B on NQ 1h (`--bars 1800`): `{"potModel":"Analytic"}` and the title key `{"PoT Model":"Analytic"}` both change DOL PoT % on 1,039 of 1,800 bars and give identical outputs to each other. So the title path [src] `namespaces/input/utils.ts:78-89` works for this input;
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
- **The calculation window is visible in the output.** On NQ the window starts at bar 1,270 (last bar index 6,270 − 5,000, the default `calcBars`; baseline line 1519 `bar_index >= last_bar_index - calcBars`). DOL Price is na before bar 1,271, and the ledger starts at bar 1,573. Plotted values therefore depend on where the loaded history ends (§4.4).
- **Runtime cost:** about 8.1-8.7 ms per bar on 1h (GC 49,052 ms / 6,067 bars = 8.09; NQ 54,642 / 6,271 = 8.71) and 6.4 ms per bar on 5m (107,570 / 16,786 = 6.41), on a shared, heavily loaded machine [R10 recomputed from `r9b/runs/*.json` meta; the earlier text gave 8.7 for 1h in general]. This is a PineTS cost, not a TradingView execution-time estimate. TradingView's limits cannot be measured offline (NOT RUN; the Profiler is an in-platform tool) [study: pine_eng §1.8].
- **The live (post-overhaul) `indicators/dol_engine.pine` also executes** on NQ 1h: 6,271 bars, 117.5 s, 6 plots (the 5 above plus "Swept DOL Price", 310 non-null), 3,434 alert events, 0 runtime warnings. It additionally requests W (57 aggregated bars). The run (`r9b/runs/live_NQ_60.json`) used a snapshot whose SHA-256 (`b542af8c…`) equals the current file at commit 48fb4d3, checked 2026-11-30 and again by R10 on 2026-12-04. That run took 18.7 ms per bar, but it ran on a more heavily loaded machine than the baseline runs. **R10 third pass: under comparable load the two cost about the same.** Back-to-back pairs on NQ 1h: live 84.4 s vs baseline 95.3 s (load about 16-17), then live 65.1 s vs baseline 64.8 s (load about 11-14), ratios 0.89 and 1.00 (`r10d/out/cost_*.json`). The earlier "about twice the baseline's" was a load artefact and is withdrawn. The same script's wall time also varied 1.5× between runs (64.8 to 95.3 s), so single wall times are not comparable across sessions. Its `f_tfClosed` gate depends on functions PineTS does not reproduce (R-13); that path feeds only the last-bar table.

**Smoke matrix (PENG-7 test 1) [ran 2026-11-30].** The script ran over every Trading Mode × both Display Styles with `accView = Full`, plus PoT Model Analytic and plus `accView = Off` with `useCal = false`: 10 runs on NQ 1h (6,271 bars). Script `probes2/smoke_matrix.mjs`; results in `r9b/out/smoke_{A,B}.json`; script and data SHA-256 `ed19e7b2…` / `1b05cf3a…`.

| Inputs | Runtime errors / warnings | Non-null DOL Price (of 6,271) | Ledger Hit % | Alert events | Drawings alive at end (labels / lines / boxes / tables) |
|---|---|---|---|---|---|
| Swing × Clean / Terminal | 0 / 0 | 4,914 | 4,696 | 3,490 | 1 / 6 / 8 / 1 (Terminal: 11 lines) |
| Day Trading × Clean / Terminal | 0 / 0 | 4,764 | 4,698 | 3,354 | 1 / 6 / 8 / 1 (Terminal: 11 lines) |
| Scalping × Clean / Terminal | 0 / 0 | 4,775 | 4,696 | 3,438 | 1 / 6 / 8 / 1 (Terminal: 11 lines) |
| Custom × Clean / Terminal | 0 / 0 | 4,785 | 4,696 | 3,586 | 1 / 6 / 8 / 1 (Terminal: 11 lines) |
| PoT Model Analytic (other inputs default) | 0 / 0 | 4,764 | 4,698 | 3,354 | 1 / 6 / 8 / 1 |
| Accuracy Panel Off + calibration off | 0 / 0 | 4,747 | 0 (ledger off, as designed) | 3,440 | 1 / 6 / 8 / 1 |

Notes:
- Every run had 0 unknown tickers and 0 missing timeframes, and Draw Direction D was non-null on all 6,271 bars.
- Wall times were 181-312 s per run, on a machine with load average about 40 on 4 CPUs (other agents were running). They are not a performance figure.
- Not covered: the GC and ES datasets in this matrix (default inputs only, table above); `Theme`, `HUD` and table-position inputs (display only); and the full 20,000-bar window. Phase 6 T2 extends the matrix.

### 4.2 What each repaint_test mode proves

| Mode | Procedure | Proves | Does not prove |
|---|---|---|---|
| `prefix` (no-repaint) | Runs on bars [0,n) for several n, and on all N. Every HTF ends with the partial bar aggregated from the prefix, closed at the prefix's last bar, so that bar sees the forming HTF value as a realtime bar does (H-9). Plots and (with `--alerts`) alert events are compared on the overlapping bars | For each cut n, a value plotted on a bar before n does not depend on bars at or after n (no lookahead, no historical repaint), under PineTS semantics. Also catches plotted values that depend on `last_bar_index`, and (on the prefix's last bar) `lookahead_off` reads | Dependencies between two bars that lie between the same cuts; behaviour of intrabar ticks; TradingView-specific HTF alignment; leaks through another symbol served at a coarser native timeframe (refused since H-10). Values displayed beyond the last bar (a forward projection drawn with a positive `offset` or with drawings) are never compared at their display position; since H-17 an offset plot is also compared at its computing bar |
| `start` (start-point parity, PENG-10) | The chart starts at bar s (HTFs keep their earlier history). Compared with the run that starts at bar 0 | How much path-dependent state (ledgers, learned weights, windows, `var` warm-up) changes outputs, and after how many bars the runs converge | Which start TradingView uses: it depends on the plan and on alignment rules [doc: repainting.md "dataset variations", via pine_eng §1.16] |
| `live` (approximation) | The last K bars are replayed as intrabar ticks with a simulated clock (`Date.now`), so `barstate.isconfirmed` is false until the close. Ticks come from a lower-timeframe file or a synthetic colour-rule path (bull bar O→L→H→C, bear bar O→H→L→C; not 'nearer extreme first') [R10]. Engine `fresh` (default) re-runs everything per tick; engine `stream` uses PineTS `stream()` with `var` rollback | The final confirmed value of each bar equals the historical run's (realtime/history parity of confirmed outputs). It also reports provisional churn on unconfirmed ticks, alerts on unconfirmed ticks, and duplicate alerts per bar | Exact TradingView realtime: tick timing, rollback edge cases (`fresh` does not exercise rollback; `stream` has a known PineTS defect, R-6), and server-side alerts. Never equivalent to Bar Replay. Other symbols (`--symbol-data`) are served with their complete current bar on unconfirmed ticks, so provisional intermarket values can see that symbol's close [R10 third pass, from the code comment in `liveFresh`] |

### 4.3 Controls: the tests can fail [ran]

Script `r9b/probes/C1_repaint_controls.pine`, run on NQ 1h (N = 6,271). Re-run on 2026-11-30 with the final harness (`r9b/out/rt_C1_final.json`, `--mode all`): every prefix, start and `fresh`-live number below is identical. The overall verdict is FAIL, as it must be with known-bad controls in the script.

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

**Built-in self-test** (`repaint_test.mjs --self-test [--with-live]`, the same controls embedded in the harness, plus `backHi`): 8 assertions (12 with `--with-live`), using 6 prefix cuts over the last 500 bars, start offsets 250 and 500 and, with `--with-live`, 24 live bars × 3 synthetic ticks after a 600-bar window. Results with the final harness code [ran 2026-11-30 (`rt_selftest3_*`), then re-run on an idle machine after the session resumed (`rt_selftest4_*`, every number identical); `r9b/out/`]:

| Dataset | Assertions | `leakHTF` mismatches at the 6 cuts | Live confirmed mismatches: safeHTF / lastPH / offHTF / leakHTF (of 24) | Live churn on `lastPH` | Wall time (loaded / idle machine) |
|---|---|---|---|---|---|
| NQ 1h (6,271 bars) | **12/12** | 1, 0, 0, 4, 0, 17 | 0 / 0 / 22 / 21 | 0/72 | 31 s / 13.5 s |
| GC 1h (6,067) | **12/12** | 0, 0, 0, 5, 12, 0 | 0 / 0 / 20 / 7 | 0/72 | 28 s / 11.8 s |
| ES 5m (16,786) | **12/12** | 70, 160, 237, 51, 127, 218 | 0 / 0 / 22 / 13 | **2/72** | 46 s / 19.1 s |
| BTC 1h, data lab `BTC_1h.csv.gz` (130,206 bars, 24×7, `grid` mode) | **12/12** after H-9 (10/12 before: both `lookahead_off` controls passed falsely) | 8, 0, 7, 1, 5, 0 | 0 / 0 / 22 / 3 | 0/72 | 8.2 min (loaded) |

- `backHi` is flagged with exactly 5 mismatches at every cut on all four datasets. `offHTF` is flagged with exactly 1 (the prefix's last bar) at every cut on the three CME datasets.
- On GC the leak shows at only 2 of 6 cuts. This confirms the coverage lesson below: fewer cuts could have missed it.
- On ES 5m the late-confirmed pivot (`lastPH`) shows churn 2/72: a pivot was visible on unconfirmed ticks and vanished at the close. Its confirmed values still match history (0/24). This is the realtime pivot behaviour that spec §19.1 ("avoid unconfirmed pivot backdating", "distinguish provisional values") is about, and the harness measures it.
- On BTC (after H-9), `offHTF` is flagged at 5 of 6 cuts. The sixth cut ends at 23:00Z, the day's last hour, where the partial day equals the complete one.
- After the H-9 change the NQ self-test was re-run: its report is identical to the run before the change, ignoring timings (`rt_selftest5_NQ_60.json`).

**Control C2: `lookahead_off` variants** (`r9b/probes2/C2_lookahead_off.pine`; `--mode all`, 6 cuts, skip 250, live 24 bars × 3 ticks, window 600) [ran 2026-11-30]:

| Plot | Construct | prefix, NQ 1h / BTC 1h (mismatches per cut) | start 250 | live confirmed mismatches, NQ / BTC (of 24) | APX7 |
|---|---|---|---|---|---|
| `offRaw` | `request.security(D, high)` | 1 at every cut / 1 at 5 of 6 cuts (0 at the sixth, which ends at 23:00Z, where the partial day equals the complete one) | 100% | 22 / 22 | flagged |
| `off1` | `request.security(D, high[1])`, lookahead off (the legacy XAUUSD pattern) | 1 at every cut / 1 at 5 of 6 cuts (as `offRaw`) | 100% | 22 / 22 | flagged |
| `on1` | `request.security(D, high[1], lookahead_on)` | 0 / 0 | 100% | 0 / 0 | not flagged |
| `same` | `request.security(timeframe.period, high)` | 0 / 0 | 100% | 0 / 0 (churn only, the bar's own high) | not flagged |

How to read C2:
- `off1` shows the documented realtime/history difference of `expr[1]` with `lookahead_off`. On NQ's first live bar the live confirmed value is the previous day's high (26,003.25), while history shows the day before that (25,599.25).
- So the legacy XAUUSD calls at lines 360-364 repaint on reload, even though they carry `[1]`. APX7 reports them.
- The numbers are PineTS behaviour under the harness's partial-bar convention (R-12). TradingView itself is unverified here, but the direction agrees with the docs (other_timeframes_and_data.md:246).
- **Real sub-bar ticks** (`--ticks-from`), C2 on ES 1h with the ES 5m file as ticks (`rt_C2_ES60_ticks5.json`): 6 live bars, 12 five-minute ticks each plus the close, 78 executions. `on1` gave 0/6 confirmed mismatches; `offRaw` and `off1` gave 4/6. The real-tick path T7 needs works.

**Control C3: positive plot offsets** (R10 third pass, `r10d/probes/C3_posoffset.pine`, NQ 1h, default 6 cuts) [ran 2026-12-04]. A forward-displayed plot (`offset = +k`, the natural way to draw a projection) moves the values of the last k bars before each cut past the prefix's end, where the display comparison dropped them:

| Plot | Construct | Display-position mismatches per cut (before H-17) | Computing-bar mismatches per cut (`--raw-offsets`, and since H-17 also reported by default) |
|---|---|---|---|
| `offHTF_fwd3` | `request.security(D, high)` (lookahead_off), `offset = 3` | 0 at all 6 cuts (**missed**) | 1 at every cut |
| `winDep_fwd5` | `last_bar_index - 3` window, `offset = 5` | 0 at all 6 cuts (**missed**) | 4 at every cut |
| `leakHTF_fwd3` | `request.security(D, high, lookahead_on)`, `offset = 3` | 1, 0, 0, 1, 0, 14 | 1, 0, 0, 4, 0, 17 |
| `offHTF_raw` | the same lookahead_off read, no offset | 1 at every cut | 1 at every cut |

With the fix the prefix test fails C3 at every cut, as it must (`r10d/out/C3_prefix_fixed.json`). No project script uses a plot offset today (grep of the baseline, the live file, the legacy scripts and `APEX_ULTIMATE.pine`), so no documented result changes. The self-test still has 12 assertions; C3 is a separate control.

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

**Result: IDENTICAL.** Under PineTS 0.13.1 semantics, no plotted value and no alert event of DOL v2 before any of the tested cuts depends on bars at or after that cut. This holds on 3 cuts, including bars inside the still-forming D and 240 bars. A dependency between two bars that lie between the same pair of cuts is not tested, so more cuts (T4 asks for 6) strengthen the result.
- The original comparison keyed alert events on (bar time, type, title/id) only, so an `alert()` whose message (target, price, score) changed would have passed. R10 added the message to the comparison and re-ran the NQ case on 2026-12-04 (`r10b/out/rt_base_prefix_cb20k_msg.json`; full run 54.5 s): **IDENTICAL** at all 3 cuts, every plot 0 mismatches, and 0 differing alert keys, 0 of them with a differing message.
- It is consistent with the study's code review [study: pine_eng §0.1: every MTF read is `[1]`-shifted with `lookahead_on`; the engine is gated on `barstate.isconfirmed`]. It is now confirmed by execution.
- GC 1h (N = 6,067), 6 cuts (5,567 / 5,657 / 5,734 / 5,824 / 5,900 / 5,991; 2026-03-08 22:00Z to 2026-04-02 16:00Z), `calcBars = 20000`, `--alerts`: **IDENTICAL** on all 6 cuts for all 5 plots, with 0 differing alert keys (`r9b/out/rt_base_prefix_cb20k_GC6.json`; full run 127.8 s).
- [R10 third pass, 2026-12-04] The **live (post-overhaul) engine** (snapshot `b542af8c…`, equal to `indicators/dol_engine.pine` at commit 48fb4d3), NQ 1h, `calcBars = 20000`, `--alerts`, the 6 default cuts 5,771 / 5,861 / 5,938 / 6,028 / 6,104 / 6,195: **IDENTICAL** at every cut on all 6 plots (the 5 above plus Swept DOL Price), with 0 differing alert keys and 0 differing messages (`r10d/out/rt_live_prefix_cb20k.json`; full run 44.4 s). The same caveats apply; its HTF-close path is not exercised offline (R-13).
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

**(c) Start-point parity (PENG-10 Step 1).** Each test run starts later (skip 250 or 1,000 bars; higher timeframes keep their earlier history), and agreement with the run that starts at bar 0 is measured on the common bars.

The rule. PENG-10's acceptance rule is ≥ 98% agreement on target identity over the last 1,000 confirmed bars, with the first disagreement dying out within 2·H bars (H = `potH` = 30, so 60 bars) [study: pine_eng PENG-10 Step 1.3]. It compares targets by (kind, price, anchor time). The baseline plots expose only the price, so DOL Price is the proxy. Agreement is shown over all common bars and over the last 1,000 bars (`--tail 1000`).
- The harness reads "dying out" as: the last disagreement lies at most 2·H bars after the later start (`bars_to_converge` = last mismatching bar + 1 − start). That is the strict reading.
- [R10 third pass] The rule text ("the first disagreement after the common start dies out within 2·H bars") also admits an **episode reading**: every run of consecutive disagreeing bars ends within 2·H bars. The two readings differ when disagreements are sporadic, as here, so both are reported below (`r10d/out/peng10_episodes*.json`, relative tolerance 1e-9, the harness's). Phase 6 must state which reading T5 applies before it runs (§7.1).
- Equal prices are necessary but not sufficient for equal identity, so price agreement is an **upper bound** on identity agreement. Both runs being na (no target) counts as agreement. The FAIL verdict below cannot be reversed by the proxy; a PASS on the proxy would need the PENG-6 export to confirm [R10].

Default inputs (run 2026-11-30, `r9b/out/rt_base_start_peng10.json`; the all-bars figures equal the previous attempt's run):

| Start | DOL Price: all / last 1,000 | DOL Score | PoT % | Draw D | Ledger Hit % |
|---|---|---|---|---|---|
| 250 (2025-04-07) | 97.44% / **99.7%** (last difference at bar 5,860) | 36.32% / 0% (differs to the end) | 87.39% / 99.7% | 95.93% / 100% (last difference at bar 4,780) | 38.43% / 0% (to the end) |
| 1,000 (2025-05-23) | 96.22% / **96.4%** (last difference at bar 6,261) | 21.00% / 0% | 40.41% / 93.0% | 96.36% / 98.0% (last difference at bar 5,998) | 41.04% / 0% |

**DOL v2 fails the rule.**
- Start 250 meets the 98% level (99.7%), but its last disagreement is 5,611 bars after the start, against the 60 allowed (strict reading: FAIL). The disagreements are not one long run: 154 bars in 34 episodes, the longest 15 bars, median 3, the last a single bar at 5,860 (3 of the last 1,000 bars differ). Under the episode reading DOL Price passes at start 250. Where both runs have a target, the prices differ by a median of 134.75 NQ points (p90 468.75, max 1,097.9), so a differing bar is a different level, not a rounding difference.
- Start 1,000 fails both parts under either reading: 96.4% over the last 1,000 bars, with a difference 10 bars before the end (199 bars in 34 episodes, the longest 23).
- The learned state (`f_calMult`, ledger, race statistics) does not converge within the sample: DOL Score and Ledger Hit % agree on 0% of the last 1,000 bars. DOL Score has 6 (start 250) and 7 (start 1,000) episodes longer than 60 bars; the last runs from bar 3,591 to the end (2,680 bars) at both starts, so it fails under either reading. Agreement means equality within a relative 1e-9; the typical gap is small (median 0.18 points, p90 0.89-1.17, max 36.1), so the visible effect is mostly a slightly different score, occasionally a large one. The study predicted this from the unbounded cumulative sums.

With calibration off (`--inputs '{"useCal":false}'`, PENG-10 Step 1.4; `r9b/out/rt_base_start_peng10_nocal.json`, the same script and data hashes):

| Start | DOL Price: all / last 1,000 | DOL Score | PoT % | Draw D | Ledger Hit % |
|---|---|---|---|---|---|
| 250 | 99.60% / **99.9%** (last difference at bar 5,860) | 98.44% / 98.3% (last at 5,862) | 89.25% / 99.9% | 95.93% / 100% | 81.48% / 0% |
| 1,000 | 98.73% / **99.6%** (last at 6,012) | 95.47% / 95.3% (last at 6,012) | 40.96% / 95.0% | 97.63% / 98.0% | 64.86% / 0% |

What the two runs show together:
- **Calibration explains most of the score divergence.** DOL Score agreement over the last 1,000 bars rises from 0% to 98.3% (start 250) and 95.3% (start 1,000) when `useCal` is off.
- **Target-price agreement then clears the 98% level** (99.9% and 99.6%), **but disagreements still recur.** The last ones are 5,611 and 5,013 bars after the later start, so the strict reading fails. They are short and rare: DOL Price 24 bars in 5 episodes (start 250, the longest 9) and 67 bars in 14 episodes (start 1,000, the longest 23); DOL Score 94 bars in 7 episodes and 239 in 22, the longest 45 at both starts; no DOL Price or DOL Score episode exceeds 60 bars (`r10d/out/peng10_episodes_nocal.json`). The other signal plots do not converge as fast: DOL PoT % has 647 disagreeing bars in 12 episodes at start 250 (4 longer than 60 bars, the longest 246) and 3,112 in 92 at start 1,000 (15 longer than 60, the longest 276, the last ending at bar 6,269); Draw Direction D has runs of up to 86 bars (start 250) and 70 bars (start 1,000) (`r10d/out/peng10_episodes5_nocal.json`; its DOL Price and DOL Score counts equal the first run's exactly). So calibration off **fails under the episode reading too**, at both starts: on PoT % and Draw D at start 250, and also on the 98% level at start 1,000 (DOL Score 95.3%, PoT % 95.0%). Target price and DOL Score alone would pass the episode reading at start 250. Either way, a disagreement thousands of bars after the start means some internal state still depends on where the run began, so a second path-dependent component remains.
  - Candidates from the code review [study: pine_eng §1.16]: the race adjustment `f_raceAdj` (cumulative `raceSt`), the 2-bar challenger hysteresis, pool trimming before `inCalc`, and the Empirical PoT model, whose agreement also stays at 95% at start 1,000.
  - These are **hypotheses**: these runs do not isolate them. A follow-up toggles them one at a time.
- **Ledger Hit % agrees on 0% of the last 1,000 bars in both runs.** That is expected: the displayed accuracy statistics are cumulative by design (PENG-10 keeps them so). They must be labelled history-dependent, not "fixed".

**Architectural requirement for APEX:**
- plotted signal and target values must not depend on `last_bar_index` or on unbounded cumulative state;
- ledger and calibration displays must either use bounded or decayed memory that converges (PENG-10 Step 2) or be labelled as history-dependent;
- Phase 6 test T5 (§7.1) enforces this. Classification: E (tool measurement of the engine's own behaviour); grade moderate (one instrument, one timeframe, PineTS semantics).

**(d) Live approximation: `fresh` engine, default inputs, the last 8 bars × 3 synthetic ticks, window of 1,200 closed bars.** Run 2026-11-30 with the final harness (`r9b/out/rt_base_live4.json`; script `ed19e7b2…`, data `1b05cf3a…`; 23 min on the loaded machine). It replaces the previous attempt's runs: `rt_base_live.json` used the H-1 defect, and `rt_base_live2.json` used an older version of the harness, although its numbers agree.

| Plot | Confirmed mismatches (of 8) | Provisional churn (of 24 ticks) | Moved intrabar (of 24) | Reading |
|---|---|---|---|---|
| DOL Price | **0** | 3 | 0 | Updates only at the close |
| DOL Score | **0** | 18 | 0 | Updates only at the close |
| DOL PoT % | **0** | 18 | **18** | Moves intrabar: a provisional value (it uses the live close) |
| Draw Direction D | **0** | 24 | 0 | Changes at every close, never intrabar |
| Ledger Hit % | **0** | 3 | 0 | Updates only at the close |

How to read the columns:
- **Confirmed mismatches = 0 on every plot:** each live bar's final value equals the historical value. Realtime/history parity of confirmed outputs **PASSES** in this approximation.
- **Churn without intrabar movement** only means the value changed at the close; the user never saw an unconfirmed value.
- **Only `DOL PoT %` shows provisional values.** It is a data-window plot. Under APEX ∞ §26 such a value must be labelled provisional or computed from the confirmed close.

Alerts:
- 6 events on bar 6,268 (2026-04-15 19:00Z), 4 of them on unconfirmed ticks: `alert()` #2 and `alertcondition("DOL Target Swept")`, each true on 2 of the 3 ticks and at the close.
- This is the baseline's **intentional intrabar sweep alert**: `liveSweep = activeLv.touched(high, low)` (line 1504), fired with `alert.freq_once_per_bar` (line 2085). It tests a target committed on an earlier confirmed bar.
  - Within a bar the high only rises and the low only falls, so once the touch is seen it stays true at the close. The event is monotone, and the confirmed run agrees.
  - It is therefore not an "unconfirmed preview of a confirmed alert" in the sense of APEX ∞ §26, but it is an intrabar alert and must be documented as one.
  - TradingView would send it once per bar; the count of 3 is the documented upper bound (H-5).
- The other three alerts (`annNow`, `newIfvgEvent`, `drawFlip`) are gated on `barstate.isconfirmed` / `freq_once_per_bar_close` and fired on no unconfirmed tick.
- APEX rule (T7): an alert may fire on unconfirmed ticks only if it is declared intrabar and its condition is monotone within the bar.

Classification: E (tool behaviour), grade **weak to moderate**. It is one dataset and 8 bars, with synthetic ticks. `fresh` does not exercise `var` rollback (R-6), and PineTS cannot represent a confirmed realtime tick (R-12). It must be reported as "approximated (offline)", never as a realtime test.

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
| H-7 | `validate.cjs`: the header described APX3 on user functions as a warning, but the code gives info when the body contains offsets; `--help` cut the text off before the exit-code line | Review in the resumed session (2026-11-30) | Header corrected; `--help` prints the whole header comment | None (wording only; findings unchanged, re-run in §2.1) |
| H-8 | The loader could not read the data lab's gzipped files (`apex/validation/data/*.csv.gz`), so Phase 6 would have had to convert 362 files by hand | Review against DATA_CATALOG | `loadCandles` decompresses `.gz` transparently. The change is backward compatible with the stress suite, which imports the same function | None; the BTC 1h self-test in §4.3 uses it |
| H-9 | In `grid` aggregation (the default for 24×7 symbols), the last partial HTF bar kept PineTS's calendar `closeTime`. `session` and `pinets` aggregation close it at the last sub-bar. So on 24×7 data the chart's last bar never saw the forming HTF bar, and `lookahead_off` reads were invisible to both `prefix` and `live` | First self-test on a 24×7 dataset (BTC 1h, data lab, 130,206 bars; `rt_selftest4_BTC_60_before_H9.log`): **10/12**. `offHTF`: 0 mismatches at all 6 cuts; live 0/24 confirmed mismatches with churn 69/72. A partial C2 run on the old module: `offRaw` and `off1` IDENTICAL at the first cut | `LocalProvider._full` clamps the last aggregated bar's `closeTime` to its last sub-bar's close in every mode. This is a no-op for `session`/`pinets` and for complete periods. New lint APX7 is the static guard that does not depend on the mode | The CME results (all `session` mode) are unchanged; NQ regression re-run in §4.3. The sibling stress suite's BTC scenarios use `grid` mode and should be re-run (open issue). BTC after the fix: §4.3 |
| H-10 (R10) | `buildOthers` cut another symbol's native series by open time only. A `--symbol-data` series **coarser than the chart** (e.g. a native D file) therefore kept its complete last bar in truncated and live runs: a future leak that the prefix test cannot see, because the full run reads the same complete bar | R10 demo (`r10_r9b/leak_demo.mjs`, ES 1h chart, NQ data, 6 cuts): `request.security("CME_MINI:NQ1!", "D", high, lookahead_on)` gives 63 prefix mismatches when NQ is served as 60 and the provider aggregates it, and **0** when NQ is served as a native D file | `buildOthers(others, cut, chartTf)` refuses a coarser native series whenever a cut applies (same rule as `buildSeries` for the chart symbol); `run_pinets.mjs` now sets the cut only when `--bars` truncates | None on the documented results: P3 and every baseline run served other symbols at the chart timeframe or none |
| H-11 (R10) | `--alerts` compared alert events by (time, type, title/id) only; an `alert()` whose message changed (target, price, score) passed | Code review | `differing_messages` added; the prefix pass also requires it to be 0 | §4.4 a re-run with messages (R10 section) |
| H-12 (R10) | An **empty** CSV volume cell was read as 0 (`+''`), not NaN; an empty JSON string likewise | Unit test on a 3-row CSV | Empty cells give NaN; only an absent column or `nan` gave NaN before | None on the documented results (the CME and data-lab files have no empty volume cells); matters for T9 |
| H-13 (R10) | Self-test helpers counted a missing or errored control plot as 0 mismatches / 100% agreement, a silent pass of the "passes" assertions | Code review | A missing plot now fails both its assertions | None (the built-in controls always plot); NQ and ES 5m self-tests re-run identical |
| H-14 (R10) | Lint defects: APX5's weekly/monthly entry could never fire (string literals blanked); APX1 skipped function headers whose defaults contain calls; APX2 missed Pine-wrapped lines | Adversarial lint inputs | See §2.2 | Live file APX5 info 8 → 9; nothing else in §2.1 changed |
| H-15 (R10, second pass) | Lint false negatives: APX3 passed a tuple with one unshifted element and a user function that returns an unshifted value while another body line has an offset; APX1 ignored parameter reassignment; APX5 missed a literal after a nested call (`ticker.new(...)`). An intermediate fix of the last one lost the live file's `f_tfSafe("W")` hit | `r10b/lint/adv.pine`, `apx3_limits.pine`, `apx5re.mjs`; full re-lint diff against the previous run | Per-element tuple check; return-line check (`collectUserFuncs` returns `{body, ret}`); parameter set in APX1; nested-call-tolerant APX5 regex; three R-13 entries in APX5 | Live file 0/0/9 → 0/3/8 (§2.1); baseline and legacy files unchanged; controls P9, P11, C2 and `lint_test.pine` unchanged |
| H-16 (R10, second pass) | `repaint_test.mjs`'s header and the §4.2 table described the synthetic ticks as "O → near extreme → far extreme → C"; the code uses the colour rule (bull O→L→H→C, bear O→H→L→C) | Code reading of `ticksFor` | Wording corrected in both places | None (wording only) |
| H-17 (R10, third pass) | `prefix` compared plots only at their display position. With a **positive** offset the values of the last k bars before each cut are displayed beyond the cut and were dropped, so a `lookahead_off` read or a `last_bar_index` window shown with `offset = +k` passed | Control C3 (§4.3): 0 mismatches at 6 cuts in display mode vs 1 and 4 per cut at the computing bar | `runOnce` also extracts computing-bar values; `testPrefix` compares every offset plot at both positions (`computing_bar_mismatches`), and both must be 0 | None: no project script uses an offset. NQ 1h self-test re-run 12/12 with identical numbers (`r10d/out/rt_selftest_NQ_60.json`); `backHi` shows 5 display and 0 computing-bar mismatches per cut, as expected |
| H-18 (R10, third pass) | Lint false negatives and a false positive: APX1 skipped single-line function bodies; APX2 missed user functions and methods with history-dependent bodies in lazy operands; APX3 gave an **error** for a variable offset (`high[n]`); APX7 called a non-literal lookahead argument "lookahead_off" | `r10d/lint/adv3.pine`, `adv4.pine` | §2.2 rows APX1, APX2, APX3 and APX7; header of `validate.cjs` | None: the nine files of §2.1 give identical findings |
| H-19 (R10, third pass) | The CSV loader read only the `time` column of a split `date,time` header, so every row failed to parse; unparseable rows were dropped silently, so a broken `--symbol-data` file gave an empty series with no `unknown_tickers`/`missing_timeframes` flag | Unit files `r10d/csv/*.csv` | Split columns are joined; a file with no parseable row is an error; partial drops print a warning | None: NQ/GC/ES JSON, the CME CSV and the data lab's BTC file load the same row counts with no warning |
| H-20 (R10, third pass) | `repaint_test.mjs` promised exit code 2 for a harness error, but an exception inside the live replay was returned as a FAIL (exit 1) | Control `r10d/probes/C4_live_error.pine` (a runtime error on unconfirmed ticks) | Exit 2 and `RESULT: HARNESS ERROR` when a result carries an error | None |

---

## 5. Runtime-parity register (PineTS 0.13.1 vs documented TradingView semantics)

Every PineTS result that touches one of these must be triaged, not taken at face value. APX5 in `validate.cjs` flags the source lines.

| ID | Divergence | Evidence | Handling |
|---|---|---|---|
| R-1 | Weekly, monthly (and multi-day) bars built by PineTS's own aggregation group the CME Sunday-evening session with the previous UTC week. Intraday and D bars are grouped by count and gaps, so one missing bar shifts the buckets | [ran] P2: 3,579/6,071 W and 1,142/5,671 M mismatches; [src] `aggregation.ts` (`_aggregateByRatio`, `timeframeBarStart` on UTC open times) | `run_pinets.mjs --agg session` (the default) groups by exchange trading date and anchors intraday buckets at the session open: 0 mismatches. TradingView's exact alignment for every exchange is **unverified** |
| R-2 | `time_tradingday` returns the calendar date of the bar's open, not 00:00 UTC of the day the session ends | [ran] P5; [doc] mmmy concepts/time.md:407-411 (jabez concepts/time.md:372; R10 added the mirror name, the line numbers are the mmmy file's); fixed in PineTS 0.14.0 per its changelog (line 55) [study clone] | Avoid in APEX. If needed, derive it from its definition: 00:00 UTC of the exchange-timezone date on which the bar's session ends. For a CME-style overnight session that is the UTC-midnight floor of `time("D")` + 1 day (`time("D")` alone + 1 day is 17:00 CT the next day, not 00:00 UTC; R10 corrected the earlier wording). This derivation is **not probed**. Tests that use `time_tradingday` are invalid in 0.13.1 |
| R-3 | `session.isfirstbar/islastbar` split at midnight in `syminfo.timezone`; `session.ismarket` and the pre/post-market flags are constants | [ran] P5; [src] `Session.ts` | Use `time("D")` changes or `timeframe.change("D")` to detect a new session (R10, P14: the two agree on every bar of NQ 1h, ES 5m and GC 1h). APEX session logic must not rely on `session.*` flags in offline tests |
| R-4 | On a closed historical dataset, the last bar reads `barstate.isrealtime = true` and `ishistory = false` | [ran] P6; [doc] bar_states.md:63; fixed in 0.14.0 (changelog line 53) | Logic gated on `isrealtime/ishistory` behaves differently on the last bar offline. The confirmed-bar gate `barstate.isconfirmed` is correct |
| R-5 | The pivot tie rule is PineTS's stated rule (the newest equal value wins). TradingView's rule is unverified | [src] `pivotWindow.ts`; [ran] sensitivity 2/6,271 bars | Low impact. Note it in the Phase 6 structure tests |
| R-6 | **Streaming defect:** in `stream()`/`updateTail()`, a `request.security` secondary context rolls back its market data but not its plain-array `params`, so values are read from stale slots | [ran] probe `dbg_live2`: 51/60 live bars wrong for `D high[1]`. With the harness patch (truncate `params` in `_popLastBar`), 3/60, at each session's last bar | `--live-engine fresh` is the default. `stream` is labelled experimental and applies the patch. Report it upstream if the project chooses to; re-test after a PineTS upgrade |
| R-7 | `alert()` and `alertcondition()` in mode `realtime` fire on the dataset's last bar, even though TradingView fires only on realtime bars | [ran] P10 (1 + 1 events on bar 299 of 300; the P7 crossover probe showed 0 only because its condition was false on the last bar); [doc] alerts.md:22 | Alert counts come from mode `all` (backtest view) or from `--mode live`. Server-side behaviour is NOT RUN |
| R-8 | PineTS accepts invalid code: a global reassigned in a function, `plot()` in a local scope, and a 1-argument `matrix.sum` (with a mangled plot title) | [ran] P9, P1 | Never treat a PineTS run as a compile. Validator + APX lints + docs review, then the user's TradingView compile |
| R-9 | Strategy fills: PineTS needs a trade-through for limit orders, while TradingView fills on a touch | [study via WORKSPACE_INSPECTION §4.9 / I2 §5.4] | Does not apply to the indicator. Use a Python simulator for performance numbers |
| R-10 | `"0000-0000"` session VWAP: PineTS 0.10.0 gave hlc3, while the docs imply it never resets | [study: I2 T6, on 0.10.0]; not re-tested on 0.13.1 | APEX should not use a 24-hour session string for a VWAP reset. Re-probe if VWAP is used |
| R-11 | A plot's `offset` is stored only as a display option; the value is recorded on the computing bar. A naive per-bar comparison therefore cannot see back-dating | [ran] P11 | The harness applies offsets (display position) in `prefix`/`start` by default and reads the computing bar in `live`; since H-17 `prefix` also compares every offset plot at its computing bar, because a positive offset pushes the newest values past the cut (control C3). APX6 flags negative offsets statically. Not a TradingView divergence: it concerns how outputs are read |
| R-12 | PineTS has no "confirmed realtime" execution for HTF requests. `barstate.isconfirmed` is `closeTime <= Date.now()`, but the realtime branch of `request.security` (forming HTF value with `lookahead_off`) needs `closeTime > Date.now()`. At a live bar's confirming tick, HTF values are therefore selected with historical rules, whereas on TradingView that tick still runs as a realtime bar | [src] `Barstate.ts:34-39`, `security.ts:221`, `findSecContextIdx.ts:27`; [ran] control C2 (§4.3) | The harness closes the partial HTF bar at the last sub-bar (all aggregation modes since H-9), so the historical rule returns the forming bar on the chart's last bar, which is TradingView's realtime value. C2 shows the effect: `high[1]` with `lookahead_off` gives 22/24 confirmed live mismatches on NQ 1h. Behaviour that depends on both states at once is not reproducible; mark it NOT RUN |
| R-13 (R10) | Time functions on another timeframe: (a) `time(…)` and `time_close(…)` with a negative `bars_back` return na on every bar, where the docs define the expected future timestamp; (b) `time_close("D")` returns the session open, and `time_close("240")` the 4-hour bucket's open except on the chart bar that ends the bucket; (c) intraday `time(tf)`, `time_close(tf)` and `timeframe.change(tf)` use a UTC-epoch grid (buckets at 00/04/…/20 UTC), whereas PineTS's own `request.security(tf)` buckets are session-anchored. `timeframe.change("D")`/`("W")` are correct | [ran] P12, P12b, P13, P14 (§3 rows 35-38); [doc] mmmy pine-script-reference/Functions.md:16689; jabez concepts/time.md:735, reference/time.md:380 | Logic gated on these is not exercised offline, or is exercised on the wrong bars. Example: the live engine's `f_tfClosed(tf)` (lines 592-595, used at 988-990) fires on 1 of 276 D closes and on 1,635 of 1,700 UTC-grid 240 closes in PineTS. Measured against the buckets the engine actually requests (session-anchored `request.security("240")`), **all 1,635 fires fall inside a forming bucket and none on one of its 1,636 closes**, so offline the gate hands the forming 240 bar's unshifted values to the code as if the bar had closed. It feeds only the last-bar table, where this shows a provisional value labelled as closed; plots and alerts are unaffected. On TradingView the gate is correct only if `time("240")` and `request.security("240")` share one grid (**unverified**). APEX should detect an HTF close one chart bar late, from a change in `request.security(syminfo.tickerid, tf, time[1], lookahead = barmerge.lookahead_on)` (the recommended `[1]` + `lookahead_on` form; it changes on the first chart bar of each new HTF bar and uses the same buckets as the HTF data), or treat the HTF-close path as NOT RUN offline. This proposal is **not probed**. Which grid TradingView uses for intraday HTFs on CME is **unverified** (row 6). APX5 flags these calls |
| R-14 | `str.tostring(x, format.mintick)` prints max(0, −⌊log10(mintick)⌋) decimals, half up. At mintick 0.25 that is one decimal: 19968.75 prints "19968.8", a price that is not on the tick grid | [src] 0.13.1 `tostring(e, "mintick")`; [ran] alert texts of three synthetic 5m walks (Phase 6 parity). TradingView's output was not observed here | Compare prices in alert and label texts by the plotted value, not by the printed digits. A residual may be named R-14 only when the two texts differ in those digits alone (VALIDATION_PLAN DEV-83) |
| R-15 | Stored numbers are rounded to a grid of 1e-10 while abs(x)·1e10 < 2^53 (abs(x) < 900,719.93): at each `:=`, each `var`, every value a user function returns and `ta.*` outputs; not at a plain declaration, `math.*`, a field assignment or `plot()` | [src] 0.13.1 `Context.precision`, `set`, `initVar`; [ran] every η* value of two synthetic pairs is reproduced with the rule and 236-374 per run miss 1e-9 relative without it | A value that is later divided by a small number shows it. A residual may be named R-15 only when the formula evaluated with this rule reproduces the value (`phase6/tools/pinets_store.py`; DEV-80, DEV-83) |

---

## 6. What this toolchain can and cannot prove

**Can prove (under PineTS 0.13.1 semantics, on the datasets used):**
- The script runs without runtime errors and produces non-na outputs after warm-up, across instruments, timeframes and input combinations (smoke).
- Exact per-bar equality between a Pine module's outputs and an independent Python/JS reference. This is the legacy ORB pattern: appended debug plots, asserted equality.
- Absence of repaint at the tested cuts (prefix): no plotted value or alert event before a cut depends on bars at or after it. Offset plots are compared at their display position and at their computing bar (H-17). Controls show the test can fail. A dependency between two bars that lie between the same pair of cuts is not seen.
- Start-point sensitivity, and convergence within the sample under a stated reading of PENG-10's rule (start; §4.4 c).
- Parity between historical and live-approximated confirmed values, plus provisional churn and duplicate-alert counts on synthetic or lower-timeframe ticks (live, approximation).
- Static red flags: validator errors, global reassignment, lazy-operand stateful calls, HTF reads without an offset, `lookahead_off` HTF reads, and plots back-dated with a negative offset. These are line-based heuristics with known false negatives and false positives (§2.2 limits), not proofs.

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
1. `node validate.cjs APEX_ULTIMATE.pine`: 0 validator errors and 0 APX1/APX3 errors are required. Every APX2 and APX3 warning is fixed or reviewed and suppressed with a reason; every APX3 info is reviewed (the lint checks only the visible offsets, §2.2 limits). APX6 (negative plot offset) and APX7 (`lookahead_off` HTF request) must be 0 on any signal, target or forecast path.
2. `run_pinets.mjs` smoke on NQ 1h and ES 5m with default inputs: 0 runtime errors, 0 `unknown_tickers` and `missing_timeframes`, non-na core plots after warm-up.
3. **Reference parity for each new module.**
   - Append debug `plot()` lines with `--append`. They expose globals only, so keep module outputs as globals or export them through a debug plot block. Watch the 64-plot limit; split across runs.
   - Compare with the Python reference (`apex/validation/python`): exact equality for integers and booleans, a tolerance for floats.
   - This is the strongest offline evidence that the Pine code implements the specification.
4. `repaint_test.mjs --mode prefix` on every module that emits a signal, target or state. It must be IDENTICAL. A plot with an `offset` is compared at its display position and at its computing bar; both must be 0 (H-17).
   - Run it with a calculation window that covers all bars, to separate true repaint from window effects.
   - Then run it again with the default window, to measure the window effect.
5. Avoid the constructs in §5 (R-2, R-3, R-4, R-13) in core logic, or make them testable some other way. In particular, do not gate a signal, target or alert on `time_close(tf)` or `time(tf, bars_back = -1)` (R-13).
6. Request every higher timeframe as `expr[1]` with `lookahead = barmerge.lookahead_on`: no `[0]` read with `lookahead_on` (APX3) and no `lookahead_off` (APX7). Keep `ta.*` out of lazy operands (APX2).
7. Before trusting any PASS on a new dataset, run `repaint_test.mjs --self-test --with-live` on it: all 12 control assertions must hold.
8. Keep every value that a confirmed alert or a BUY/SELL marker reads in a plot (or a `--append` debug plot), so `prefix` and `live` can see it. Drawings are compared only as end-of-run object state.
9. Serve intermarket symbols (`--symbol-data`) at the chart timeframe or lower, so the provider builds their higher timeframes and the last one is partial. Since R10 the harness refuses a coarser native series in truncated and live runs (H-10).

**Phase 6 (validation):**
- Run the harness tests T1-T10 in §7.1. They are pre-registered with their pass criteria, and the DOL v2 baseline result is the reference.
- Report every result with the dataset hash, the PineTS version and the exact command.
- Triage any difference against §5 before calling it a defect or a PineTS artefact.
- Mark the TradingView compile, Bar Replay, realtime ticks, server alerts, limits and the Profiler as **NOT RUN**, or "approximated (offline)" where `--mode live` was used. Give the user a short in-platform checklist: paste and compile; Bar Replay Forward over 200 bars against a fresh load; one live alert compared with the chart after a reload.

### 7.1 Pre-registered harness tests for Phase 6

Rules:
- Every test runs on at least NQ 1h, ES 5m and GC 1h (`r9b/data`, or the data lab's `apex/validation/data/*.csv.gz`), plus one 24×7 dataset (BTC 1h) for asset-class coverage.
- A test result is quoted with the script SHA-256, the data SHA-256, the PineTS version and the exact command.
- "Signal plots" means every plot or debug plot that carries a BUY/SELL marker, a target identity or price, a lifecycle state or a forecast value. History-dependent displays (accuracy panels) are declared as such in advance and tested only by T5's convergence rule.

| ID | Test | Command (core) | Pass criterion | DOL v2 baseline (reference) |
|---|---|---|---|---|
| T1 | Static gate | `validate.cjs` | 0 validator errors; 0 APX1/APX3 errors; 0 APX6 and 0 APX7 on signal paths; every APX2 and APX3 warning fixed or suppressed with a reason; APX5 hits only in code paths whose offline tests are marked triaged | Baseline: 0 errors, 2 S3 warnings, 8 info. Live file (R10): 0 errors, 2 S3 + 3 APX3 warnings, 8 info |
| T2 | Smoke matrix (PENG-7 test 1) | `run_pinets.mjs` × every Trading Mode × display style × 4 datasets | 0 runtime errors or warnings; 0 `unknown_tickers` / `missing_timeframes`; core plots non-na on ≥ 95% of bars after warm-up; drawings alive at end ≤ the declared budget | §4.1: 0 errors on 3 datasets with default inputs, and 10/10 mode × style runs on NQ 1h |
| T3 | Controls | `repaint_test.mjs --self-test --with-live` on each dataset | 12/12 assertions. A failed control voids every T4-T7 result on that dataset | 12/12 on NQ 1h, GC 1h, ES 5m and (after H-9) BTC 1h (§4.3). After H-17 only NQ 1h was re-run (12/12, identical numbers); the other datasets need a re-run [R10 third pass] |
| T4 | No-repaint (prefix, window covering all bars) | `--mode prefix --alerts` (6 cuts over the last 500 bars), calculation window ≥ N | 0 mismatches on every signal plot at every cut, at the display position and, for offset plots, at the computing bar (H-17); 0 differing alert keys and messages | IDENTICAL on NQ 1h (3 cuts) and GC 1h (6 cuts); live engine IDENTICAL on NQ 1h (6 cuts) (§4.4 a) |
| T5 | Start-point parity (PENG-10) | `--mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within 2H` | Target identity and signal plots: ≥ 98% over the last 1,000 bars and disagreements gone within 2·H bars. The gate uses the harness's strict reading (the last disagreement at most 2·H bars after the later start); episode lengths are reported alongside, and a change of reading must be declared before the run [R10]. Declared history-dependent displays: reported, not gated | FAIL under both readings (§4.4 c) |
| T6 | Reload dependence (prefix, default inputs) | `--mode prefix --alerts`, default inputs | 0 mismatches on signal plots. Any difference is confined to declared history-dependent displays | DOL Price differs on 186-779 past bars; alerts on 130-406 keys (§4.4 b) |
| T7 | Live approximation | `--mode live --live-bars 24 --ticks 3`, plus one run with real sub-bars (`--ticks-from ES_5@5` on ES 1h) | 0 confirmed mismatches on every plot. Alert events on unconfirmed ticks only for alerts declared intrabar-monotone (e.g. a touch of a committed level). Provisional churn > 0 only on plots labelled provisional. Reported as "approximated (offline)" | §4.4 d |
| T8 | Reference parity per module | `--append` debug plots vs the Python reference (`apex/validation/python`) | Exact equality for int/bool series; float relative error ≤ 1e-9 after the declared warm-up, on ≥ 2 datasets | Pattern proven by the legacy ORB harness (WORKSPACE_INSPECTION §4.9) |
| T9 | Data perturbation (spec §20.1 tests 12-15, §21) | Edit the JSON: volume → NaN; delete bars; splice a roll gap; DST weeks; tick-size presets; 1m and 1D charts; `--bars 300` | 0 runtime errors; no NaN in signal plots; declared confidence reduction when volume is missing; drawings within budget | Not run on the baseline |
| T10 | Object budget and cost proxy | `run_pinets.mjs --drawings`, wall time per 10k bars | Alive objects per type ≤ the declared budget and ≤ `max_*_count` at the end of every run, and per bar through a debug plot of the pool sizes. PineTS ms/bar within 2× of the previous commit, measured back to back with that commit on the same machine (a regression proxy only, not TradingView's limit). Wall times from different sessions are not comparable: the same script varied 1.5× (R10) | 1 label, 6 lines, 8 boxes, 1 table alive; 8.1-8.7 ms/bar (1h, loaded machine) |

Not offline tests (NOT RUN; give the user an in-platform checklist): the TradingView compile, Bar Replay Forward over 200 bars against a fresh load, one live alert compared with the chart after a reload, and the Profiler.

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
| §21 "try to produce duplicate alerts … and repainting" | Repainting: RUNNABLE (`prefix`, with alert messages since H-11). Duplicate alerts: APPROXIMATED; `live` reports (bar, alert) keys true on several ticks, an upper bound because the `fresh` engine does not emulate `freq_once_per_bar` dedup (H-5). "False signals, invalid targets, unrealistic projections", conflicting HTF data, repeated pivots and sweeps, overlapping zones: the harness exports the outputs, but judging them needs the Python layer or review; there is no automatic pass rule here [R10] |

The APEX ∞ spec (`dev-notes/brief/APEX_INFINITY_SPEC.md`) adds two test lists that touch this toolchain:

| APEX ∞ requirement | Offline status |
|---|---|
| §26 zero-repaint audit: pivot and HTF confirmation, security requests, future references, lookahead, signal placement | RUNNABLE for plots: `prefix` (with the controls) plus `validate.cjs` APX3, APX6 and APX7. A pivot plotted at its confirmation bar passes `prefix` (control `lastPH`). A value shown with a negative `offset` fails it, because plots are compared at their display position (R-11; control `backHi`). A value shown with a positive `offset` is also compared at its computing bar (H-17; control C3). **Not covered:** a drawing (label, box, line) placed at `bar_index - k` after confirmation, because drawings are compared only as end-of-run object state. Expose such markers as plots (e.g. `plotshape` at the confirmation bar) or review them by hand |
| §26 alert timing; "never allow an unconfirmed preview to trigger confirmed alerts" | APPROXIMATED: `live` reports alert events on unconfirmed ticks per alert. TradingView's server-side firing is NOT RUN |
| §26.1 historical/live equivalence: a live confirmed signal appears historically in the same place | APPROXIMATED: `live` compares each bar's confirmed live value with the historical run's |
| §26.1 targets not recalculated with future knowledge; lifecycle changes causally correct | RUNNABLE: `prefix` over every target and state plot, with `--alerts` |
| §26.1 forecast updates follow declared rules | RUNNABLE only for what is plotted or exported through debug plots; the rules themselves are checked by reference parity (§7, step 3) |
| Red-team 53 maximum drawing objects | RUNNABLE as object state: P7 shows PineTS enforces `max_*_count` with the documented garbage collection. `--drawings` reports the objects alive at the end of a run; per-bar counts need a debug plot of the pool sizes. Rendering is NOT RUN |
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
node validate.cjs --json $SP/r9b/out/validate_all_v3.json --quiet $SP/brief/baseline_v2.pine ../../../indicators/dol_engine.pine ../../legacy/*.pine ../../legacy/mnq_orb/*.pine
# data: study/amt_data/cme/{NQ,GC,ES}/*_1h_20250321_20260415.csv and ES/ES_5min_20260120_20260415.csv (UTC times),
#   converted by r9b/csv2json.mjs (bar open time + TF = closeTime) to r9b/data/{NQ_60,GC_60,ES_60,ES_5}.json.
#   The CSVs (and the data lab's *.csv.gz) also load directly; JSON is only faster to re-read.
node $SP/r9b/csv2json.mjs $SP/brief/study/amt_data/cme/NQ/NQ_1h_20250321_20260415.csv $SP/r9b/data/NQ_60.json 60   # likewise GC, ES 1h and ES 5m
# baseline execution
node run_pinets.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --out $SP/r9b/runs/base_NQ_60.json
node run_pinets.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/GC_60.json --tf 60 --symbol GC --out $SP/r9b/runs/base_GC_60.json
node run_pinets.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/ES_5.json  --tf 5  --symbol ES --out $SP/r9b/runs/base_ES_5.json
# probes (support matrix): P1-P9 with independent JS references; P10 alert modes; P11 plot offsets
node $SP/r9b/probes/probes.mjs            # writes $SP/r9b/out/probes.json
node $SP/r9b/probes/p2_check.mjs $SP/r9b/data/NQ_60.json 60 NQ $SP/r9b/probes/p2_htf.pine session|pinets   # $SP/r9b/out/p2_check_rerun.txt
node $SP/r9b/probes2/p10.mjs
# smoke matrix (PENG-7 test 1): every Trading Mode x Display Style with accView Full, plus PoT Analytic and accView Off + useCal off
node $SP/r9b/probes2/smoke_matrix.mjs $SP/brief/baseline_v2.pine $SP/r9b/data/NQ_60.json 60 NQ $SP/r9b/out/smoke_A.json '[{"modeIn":"Swing","uiStyle":"Clean","accView":"Full"}, ...]'   # full lists in r9b/out/smoke_{A,B}.json meta
# controls: built-in self-test on every dataset, then the C1 script for the stream engine
node repaint_test.mjs --self-test --with-live --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --out $SP/r9b/out/rt_selftest4_NQ_60.json   # also GC_60, ES_5
node repaint_test.mjs --self-test --with-live --data ../data/BTC_1h.csv.gz --tf 60 --symbol BTC --out $SP/r9b/out/rt_selftest5_BTC_60.json   # data lab, 24x7 (after H-9)
node repaint_test.mjs --script $SP/r9b/probes/C1_repaint_controls.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode all --cuts -500,-250,-13 --skips 250,1000 --live-bars 30 --ticks 4 --live-window 1500 --out $SP/r9b/out/rt_C1_final.json
node repaint_test.mjs --script $SP/r9b/probes/C1_repaint_controls.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode live --live-bars 30 --ticks 4 --live-window 1500 --live-engine stream
node repaint_test.mjs --script $SP/r9b/probes2/C2_lookahead_off.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode all --skips 250 --live-bars 24 --ticks 3 --live-window 600   # and --data ../data/BTC_1h.csv.gz --symbol BTC
node validate.cjs $SP/r9b/probes/P9_neg.pine $SP/r9b/probes2/P11_offset.pine $SP/r9b/probes2/C2_lookahead_off.pine   # lint controls: APX1+S7, APX6 x2, APX7 x2
# baseline repaint / reload / start-point / live
node repaint_test.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13 --alerts [--inputs '{"calcBars":20000}']
node repaint_test.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/GC_60.json --tf 60 --symbol GC --mode prefix --alerts --inputs '{"calcBars":20000}'
node repaint_test.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within 60 [--inputs '{"useCal":false}']
node repaint_test.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode live --live-bars 8 --ticks 3 --live-window 1200 --out $SP/r9b/out/rt_base_live4.json
# R10 second pass (2026-12-04)
node validate.cjs --quiet --json $SP/r10b/out/validate_all_after3.json $SP/brief/baseline_v2.pine ../../../indicators/dol_engine.pine ../../legacy/*.pine ../../legacy/mnq_orb/*.pine
node validate.cjs $SP/r10b/lint/adv.pine $SP/r10b/lint/apx3_limits.pine; node $SP/r10b/py/apx5re.mjs   # lint adversarial inputs and the APX5 regex table
for P in P12_negbarsback P13_tf240 P14_tfchange; do node run_pinets.mjs --script $SP/r10b/probes/$P.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --out $SP/r10b/out/${P%%_*}_NQ_60.json; done   # P13 was saved as P13_NQ_60_{session,pinets}.json (--agg session|pinets); P14 also on ES_5 and GC_60
node run_pinets.mjs --script $SP/r10b/probes/P15_duptitle.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --bars 300 --out $SP/r10b/out/P15_NQ_60.json   # plot keys
node run_pinets.mjs --script $SP/r10b/probes/P12b_tcneg.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --bars 600 --out $SP/r10b/out/P12b_NQ_60.json
python3 -I $SP/r10b/py/r13.py $SP; python3 -I $SP/r10b/py/recompute2.py $SP   # R-13 summary; PENG-10, ms/bar and cut recomputation
node repaint_test.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13 --alerts --inputs '{"calcBars":20000}' --out $SP/r10b/out/rt_base_prefix_cb20k_msg.json
node repaint_test.mjs --script $SP/r10b/live_snapshot_b542.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode prefix --alerts --inputs '{"calcBars":20000}' --out $SP/r10d/out/rt_live_prefix_cb20k.json   # finished in the third pass
# R10 third pass (2026-12-04)
node validate.cjs --quiet --json $SP/r10d/out/validate_all_after2.json $SP/brief/baseline_v2.pine ../../../indicators/dol_engine.pine ../../legacy/*.pine ../../legacy/mnq_orb/*.pine   # compare with r10d/out/validate_all.json (before H-18)
node validate.cjs $SP/r10d/lint/adv3.pine $SP/r10d/lint/adv4.pine   # H-18 adversarial inputs
node validate.cjs --quiet --json $SP/r10d/out/apex_new.json $SP/r10d/apex_snapshot.pine   # and the HEAD linter ($SP/r10d/validate_HEAD.cjs) -> apex_old.json
node repaint_test.mjs --script $SP/r10d/probes/C3_posoffset.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode prefix --out $SP/r10d/out/C3_prefix_fixed.json   # H-17 control; C3_prefix{,_raw}.json came from the pre-fix harness without/with --raw-offsets
node repaint_test.mjs --self-test --with-live --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --out $SP/r10d/out/rt_selftest_NQ_60.json
node repaint_test.mjs --script $SP/r10d/probes/C4_live_error.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --mode live --live-bars 2 --ticks 2 --live-window 100 --quiet   # exit 2 (H-20); --mode prefix --cuts -5 exits 0
for n in baseline live; do node run_pinets.mjs --script <baseline_v2.pine | live_snapshot_b542.pine> --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --out $SP/r10d/out/cost_$n.json; done   # twice, back to back (cost_*2.json)
node $SP/r10d/py/episodes.mjs --script $SP/brief/baseline_v2.pine --data $SP/r9b/data/NQ_60.json --tf 60 --symbol NQ --out $SP/r10d/out/peng10_episodes.json   # and --inputs '{"useCal":false}' -> peng10_episodes_nocal.json; episodes5.mjs (all five plots) with useCal false -> peng10_episodes5_nocal.json
python3 -I $SP/r10d/py/wex.py $SP   # worked examples A and B
```

The probe scripts (`r9b/probes/`, `r9b/probes2/`) live in the session scratchpad, which a cleanup can erase. They are not among this role's assigned output files; copying them to `apex/validation/pine/probes/` is listed as an open issue.

## 10. Sources

**Opened in this session:**
- Docs mirror, `jabez4jc_pinescriptv6`:
  - concepts/other_timeframes_and_data.md:99, 192-247 (gaps, lookahead semantics), 419-426 (the only recommended non-repainting form), 583 (lower-timeframe lookahead);
  - concepts/repainting.md:15-16, 136-140, 184-190 (`request.security` realtime repainting);
  - concepts/bar_states.md:63-67;
  - migration_guides/to_pine_version_6.md:777-809 (lazy `and`/`or`);
  - concepts/alerts.md:22, 104, 165;
  - visuals/lines_and_boxes.md:22, 107, 1223;
  - reference/ta.md:1206-1218 (pivothigh signature; no tie rule stated).
- Docs mirror, `mmmy_pine-script-doc-v6`: concepts/time.md:262, 407-411 (`time_tradingday`); language/user-defined-functions.md:32 (no global or parameter modification); pine-script-reference/Functions.md:16689 (negative `bars_back`) [R10].
- Docs mirror, `jabez4jc_pinescriptv6`, opened by R10 (2026-12-04): language/user_defined_functions.md:1042-1044 ("Cannot modify global variables or parameters"); concepts/time.md:372 (`time_tradingday`), 735 (negative `bars_back`), 1278 (`time_close("1M")` as the expected close); reference/time.md:380 (`time_close()` returns the closing timestamp).
- PineTS 0.13.1 source (npm source map): `marketData/aggregation.ts` (line 126: grid `closeTime` = calendar end), `marketData/BaseProvider.ts:112-185`, `namespaces/input/utils.ts:78-89` (input keys: variable name, then title), `timeframe.ts`, `namespaces/request/methods/security.ts`, `utils/findSecContextIdx.ts`, `namespaces/Barstate.ts` (lines 22-39), `namespaces/Session.ts`, `namespaces/ta/utils/pivotWindow.ts`, `PineTS.class.ts` (stream, `_runPaginated`, `updateTail`, `_popLastBar`, `_snapshotVarState`), `Context.class.ts` (precision).
- PineTS 0.14.0 CHANGELOG in the study's clone (`study/pine_eng_tools/pinets/CHANGELOG.md`, lines 3, 53, 55, 60-86).
- npm registry metadata for `pinets` and `pinescript-v6-validator` (`npm view`, 2026-11-29).
- The study report `study/pine_eng.final.md` (re-opened 2026-11-30): §1.2, §1.10, §1.16, §1.17, PENG-7 and PENG-10.
- `dev-notes/brief/APEX_ULTIMATE_SPEC.md` §19-25 and `dev-notes/brief/APEX_INFINITY_SPEC.md` §25.2, §26-26.1 and red-team tests 53-60 (opened 2026-11-30).
- `pinescript-v6-validator` README and type definitions.
- Legacy harness: `apex/legacy/mnq_orb/{validate.cjs, run_pinets.mjs, verify.py}`.
- `dev-notes/HANDOFF.md` (line 59: "0 errors, 2 intentional warnings"), `apex/research/DATA_CATALOG.md` (data-lab files and formats), `apex/validation/stress/run_stress.mjs` and its README (how the stress suite uses this library).

**Verified by study and inspection reports (not re-opened at source):**
- pine_eng §0, §1.2, §1.10, §1.16, §1.17, PENG-6/7/10;
- WORKSPACE_INSPECTION §4.6-4.9;
- I2_signal_lineage §5.

TradingView's own pages (reference manual, support articles) are **unverified** here, because tradingview.com is blocked.

## 11. Open issues

1. **Probe scripts live only in the scratchpad.** `r9b/probes/` and `r9b/probes2/` hold P1-P11, C1, C2, the smoke matrix and the independent references, and a cleanup can erase them. They are not among this role's assigned files. The lead should decide whether to copy them to `apex/validation/pine/probes/` (small text files) so that §3 stays reproducible.
2. **The stress suite's BTC scenarios** (`apex/validation/stress/`, `grid` aggregation) ran before H-9. Any result there that reads a `lookahead_off` HTF value on the last bar of a truncated or live run should be re-run. **[2026-12-06, closed]** The stored `baseline_v2` results for S38-S40 were written on 2026-12-01 at 09:55 UTC, after H-9 (0217ef8, 09:35). A re-run under the current harness (tag `baseline_v2_btc_rerun_20261206`) is identical in the full and prefix runs and gets the same `check_stress.py` verdicts; the 2026-11-29 pre-H-9 results differ only by the later `full.offsets` field. Details: `apex/validation/stress/README.md`, changelog 2026-12-06.
3. **The full pynescript parse of the baseline** (415 chunks) was restarted on 2026-11-30 at low priority on the shared machine, but it had not finished when this document was finalised (§1). The validator and PineTS layers do not depend on it.
4. **The second path-dependent component in DOL v2** (§4.4 c, with calibration off) is not isolated. Candidates: `f_raceAdj`, the challenger hysteresis, pool trimming before `inCalc`, and the Empirical PoT. APEX's design should avoid all of them in plotted signals, whatever the outcome.
5. **PineTS 0.14.0** (not on npm) lists fixes for R-2 and R-4. When it is published, upgrade as a controlled change: re-run §3, §4.3 and §9, and re-check R-6 and R-12.
6. **The intraday HTF bucket alignment** (240 anchored at the CME session open), **the pivot tie rule** and **the bar-open session rule** are PineTS-vs-reference results. Their TradingView behaviour is unverified until an in-platform check. R-13 sharpens the first: PineTS itself uses two different 240 grids (`time("240")` vs `request.security("240")`), so at least one of them differs from TradingView.
7. **[R10] The live engine's `f_tfClosed` path is not exercised offline** (R-13). Its three APX3 warnings (lines 975-977) need a recorded review: the unshifted `bias, ibias` reach only the last-bar table, through a gate that PineTS evaluates on the wrong bars (240: all 1,635 fires inside a forming session bucket). An in-platform check (compare the table's Bias cells with the `[1]` values one bar after an HTF close) is the only test.
8. **[R10] Plot keys.** `run_pinets.mjs` keys plots by PineTS's plot key (`extractPlots`). Probe P15 (2026-12-04, `r10b/out/P15_NQ_60.json`) shows that duplicate titles do **not** collide: PineTS names them `x`, `x#1`, and untitled plots `#2`, `#3` (by position). Within one script, comparisons are therefore sound. Across script versions, a key such as `#2` or `x#1` moves when a plot is inserted, so give every plot and debug plot a unique title before comparing versions (e.g. T8 reference parity). The baseline and the live file have no duplicate literal titles (grep).
9. **[R10] Probe and lint inputs of the second R10 pass** (`r10b/probes/P12*.pine`-`P14*.pine`, `r10b/lint/*.pine`, `r10b/py/*`) live only in the scratchpad, like issue 1. The same holds for the third pass (`r10d/probes/C3_posoffset.pine`, `C4_live_error.pine`, `r10d/lint/adv3.pine`, `adv4.pine`, `r10d/py/episodes*.mjs`, `r10d/csv/*`). C3 at least should become a built-in self-test assertion, so that H-17 is guarded on every dataset.
10. **[R10 third pass] The PENG-10 convergence rule is ambiguous.** "The first disagreement after the common start dies out within 2·H bars" can be read as the last disagreement within 2·H bars of the start (the harness's strict reading) or as every run of disagreements ending within 2·H bars. With calibration off, DOL Price and DOL Score at start 250 fail under the first reading and pass under the second; the overall verdict does not change only because PoT % and Draw D have runs longer than 60 bars (§4.4 c). T5 pre-registers the strict reading; the study owner (pine_eng PENG-10) should confirm it before Phase 6 reports T5 for APEX.
11. **[R10 third pass] The self-tests on GC 1h, ES 5m and BTC 1h were not re-run after H-17.** H-17 only adds a comparison, and the NQ 1h run reproduced every number, so no change is expected; T3 still asks for all four datasets. **[2026-12-06, closed]** Re-run on the current harness: 12/12 on GC 1h, ES 5m and BTC 1h (and NQ 1h), with the §4.3 leak counts per cut, live mismatches and pivot churn, and 0 computing-bar mismatches for `backHi`.

---

## Red-team review (R10)

Reviewer: R10 (independent red team and QA). Scope: the five R9b files (this document, `validate.cjs`, `run_pinets.mjs`, `repaint_test.mjs`, `README.md`). Three passes: 2026-12-03, which was interrupted before this section was written; 2026-12-04, which finished the open re-run and reviewed everything again; and a third pass on 2026-12-04 that attacked the harness with new controls and adversarial inputs and re-ran its commands. Scratch evidence: `r10_r9b/` (first pass), `r10b/` (second pass) and `r10d/` (third pass) in the session scratchpad. Production code (`indicators/*`, `apex/APEX_ULTIMATE.pine`) was not edited; the live engine was read and run only as a snapshot (`r10b/live_snapshot_b542.pine`, SHA-256 `b542af8c…`).

### What was re-run or recomputed

| Item | How | Result |
|---|---|---|
| Static table (§2.1) | `validate.cjs` on all 9 files before and after every lint change; finding-level diff (`r10b/out/validate_all_after2.json` vs `_after3.json`) | Baseline and all legacy files unchanged. Live file 0/0/8 → 0/0/9 (first pass) → 0/3/8 (second pass). One intermediate regression (line 1020) caught by the diff and fixed |
| Lint controls | P9_neg, P11, C2, `lint_test.pine`, plus new adversarial inputs `r10b/lint/adv.pine` and `apx3_limits.pine` | Controls unchanged (APX1 + S7; APX6 × 2; APX7 × 2). Adversarial inputs behave as §2.2 now states, including the two documented misses |
| Probe suite (§3) | `probes.mjs` re-run (`r10b/out/probes.json`) | 136 checks: 109 MATCH, 12 RUNS, 9 MISMATCH, 5 INFO, 1 ACCEPTED; every row identical to R9b's after removing wall times |
| New probes | P12, P12b, P13 (session and pinets aggregation), P14 (NQ 1h, ES 5m, GC 1h), P15 | R-13 and §3 rows 35-38; plot keys (§11 issue 8) |
| Baseline prefix with alert messages (§4.4 a) | `--mode prefix --cuts -500,-250,-13 --alerts`, `calcBars = 20000` | IDENTICAL at 5,771 / 6,021 / 6,258; 0 differing keys, 0 differing messages |
| Live engine prefix | `--mode prefix --alerts`, `calcBars = 20000`, 6 default cuts (finished in the third pass) | IDENTICAL at 5,771 / 5,861 / 5,938 / 6,028 / 6,104 / 6,195; all 6 plots 0 mismatches; 0 differing alert keys, 0 differing messages; full run 44.4 s (`r10d/out/rt_live_prefix_cb20k.json`) |
| PENG-10 numbers (§4.4 c), worked example 1 | `r10b/py/recompute2.py`: from the raw counts in both start-mode JSONs, recompute compared = N − skip, agreement %, tail agreement %, `bars_to_converge` = last mismatch + 1 − skip, and the pass rule (tail ≥ 98% and convergence ≤ 2·30 bars) | All 20 signal results match the stored fields and both §4.4 c tables to the printed precision; every signal fails, so the FAIL verdict is reproduced (e.g. DOL Price at start 250: (6,021 − 154) / 6,021 = 97.44%, tail 997/1,000 = 99.7%, convergence 5,860 + 1 − 250 = 5,611 > 60) |
| Cost and window (§4.1), worked example 2 | Same script, from `r9b/runs/*.json` meta | NQ 54,642 ms / 6,271 = 8.71 ms/bar; GC 49,052 / 6,067 = 8.09; ES 107,570 / 16,786 = 6.41; live engine 117,472 / 6,271 = 18.73. Window start 6,270 − 5,000 = 1,270. Default cuts N − {500, 410, 333, 243, 167, 76}: GC gives 5,567 / 5,657 / 5,734 / 5,824 / 5,900 / 5,991, as in §4.4 a. The text's "8.7 ms per bar on 1h" holds for NQ only; corrected |
| Smoke matrix (§4.1) | Table vs `r9b/out/smoke_{A,B}.log` | All 10 runs match (non-null counts, alert events, drawings, 181-312 s) |
| Docs citations | Opened in both mirrors | `other_timeframes_and_data.md:246, 426`, `bar_states.md:63` (jabez), `user-defined-functions.md:32` (mmmy) and `user_defined_functions.md:1042-1044` (jabez) confirmed. The R-2 cite `concepts/time.md:409` is the mmmy file (jabez: 372); now named. Negative `bars_back` and `time_close()` definitions added (§10) |
| Static table, third pass | `validate.cjs` on the 9 files before and after the H-18 lint changes (`r10d/out/validate_all.json` vs `_after2.json`); the `APEX_ULTIMATE.pine` snapshot (`a7147c91…`) under the HEAD and the new linter | §2.1 reproduced exactly; the H-18 changes leave every finding on the 9 files unchanged. An intermediate APX2 regex matched across newlines and flagged 4 tuple-return lines in a legacy file; the diff caught it and the regex was fixed. APEX snapshot: 0 errors, 3 warnings, 8 info under both linters |
| Adversarial lint inputs, third pass | `r10d/lint/adv3.pine` (single-line reassignment, `high[n]`, `lookahead = la`, offset outside the call, `a and f_cross()`, positive plot offset, `high [1]` / `high[0]`), `adv4.pine` (a `[]`-history helper, a transitive user function, a tuple-returning function) | Four defects (H-18); after the fixes each case gives the severity §2.2 states |
| Positive plot offsets | Control C3 (§4.3), before and after the fix, and with `--raw-offsets` | H-17: missed at 6 cuts before, caught at every cut after; computing-bar counts equal the raw-offset counts exactly |
| Self-test after H-17 | NQ 1h `--self-test --with-live` (`r10d/out/rt_selftest_NQ_60.json`) | 12/12; leak 1, 0, 0, 4, 0, 17; live 0 / 0 / 22 / 21; `lastPH` churn 0/72; `backHi` 0 computing-bar mismatches. Identical to §4.3 |
| Loader and exit codes | `r10d/csv/*.csv` unit files; control C4 (`runtime.error` on unconfirmed ticks) | H-19 and H-20. Real files load unchanged: NQ_60.json 6,271 rows, ES_5.json 16,786, BTC_1h.csv.gz 130,206, the NQ CME CSV 6,271 |
| Worked example A: PENG-10, calibration off (§4.4 c, second table) | `r10d/py/wex.py` from the raw counts in `r9b/out/rt_base_start_peng10_nocal.json` | All 10 cells match the stored fields and the table, e.g. start 250 DOL Price (6,021 − 24) / 6,021 = 99.60%, last mismatch 5,860 + 1 − 250 = 5,611; start 1,000 DOL Score (5,271 − 239) / 5,271 = 95.47%, tail 95.3%. Every signal fails the strict rule |
| Worked example B: calculation window (§4.4 b) | Same script, from `r9b/runs/base_NQ_60.json` and the default-input prefix run `r9b/out/rt_base_prefix.json` | Window start 6,270 − 5,000 = 1,270; first DOL Price 1,271, first Ledger Hit % 1,573. For each cut n the first DOL Price mismatch sits at the prefix's own window start, n − 1 − 5,000: 770 (cut 5,771), 1,020 (6,021) and 1,260 against 1,257 (6,258); the last is 5,770, 5,808 and 5,808, as §4.4 b states |
| Worked example C: cost (§4.1) | Baseline and live engine run back to back twice on NQ 1h (`r10d/out/cost_*.json`) | Live 84.4 s vs baseline 95.3 s (ratio 0.89), then 65.1 s vs 64.8 s (1.00). Outputs equal §4.1 (baseline DOL Price 4,764 non-null, Ledger 4,698, 3,354 alert events; live 3,434 events, Swept 310). "About twice the baseline's" withdrawn |
| PENG-10 episodes (§4.4 c) | `r10d/py/episodes.mjs`: runs of consecutive disagreeing bars, default inputs and calibration off, relative tolerance 1e-9 | Default: DOL Price 154 bars in 34 episodes (start 250, the longest 15) and 199 in 34 (start 1,000, the longest 23); DOL Score's last episode runs 3,591-6,270 (2,680 bars) at both starts. Calibration off: no DOL Price or DOL Score episode exceeds 45 bars, but PoT % (longest 246 / 276 bars) and Draw D (86 / 70) do exceed 60 (`peng10_episodes5_nocal.json`, which also reproduces the first run's DOL Price and DOL Score counts exactly). The FAIL holds under both readings, with and without calibration |
| Alert events and docs, third pass | Alert `time` field vs chart bar open times; docs mirrors | All 3,354 baseline events carry a chart bar's open time and unique keys. Opened: `repainting.md:136-140, 184-190`, `bar_states.md:63`, `alerts.md:22-23`, `lines_and_boxes.md:22`, `style_guide.md:206-214`, `ta.md:1206-1218`, `other_timeframes_and_data.md:246, 426, 583`, `CW10003.md`, `to_pine_version_6.md:777-809`, reference `request.md:242-245` (jabez) and `Functions.md:10045-10048` (mmmy) |

### Changes, first pass (2026-12-03)

1. H-10: `run_pinets.mjs` refused nothing when another symbol was served as a native series coarser than the chart; a hidden future leak (demo: 63 prefix mismatches vs 0). Fixed (§4.5).
2. H-11: alert comparison ignored the message; `differing_messages` added and required to be 0.
3. H-12: an empty CSV volume cell loaded as 0; now NaN.
4. H-13: a missing or errored control plot counted as a pass in the self-test; now it fails both assertions.
5. H-14: APX5's weekly entry could never fire; APX1 skipped headers with call defaults; APX2 missed Pine-wrapped lines.
6. `repaint_test.mjs` live mode: the "moved intrabar" reference fell back to the historical value when the previous bar's confirmed live value was na; it now uses the na. Not in the H table before; no effect on §4.4 d, whose confirmed mismatches are 0 (live and historical values are equal on every live bar).
7. Document: the common-mode caveat on the probe references (§0 item 4); "evidence at the tested cuts, not a proof" (§0 item 6, §4.4 a); the warning against the validator's S1 advice (§2.1); the §3 totals recount (26/5/3 did not sum; now 25/5/4); the input-title A/B check (§3); the price proxy as an upper bound on identity agreement (§4.4 c); the R-2 derivation wording (§5); the §8 red-team rows.

### Changes, second pass (2026-12-04)

8. APX3 checked a tuple as one string, so `[high[1], low]` passed. Each element is now checked (error).
9. APX3 accepted a user function if any body line had an offset. The return line is now checked (warning if a returned element is unshifted). This turns three live-file findings (975-977) from info into warnings; they are correct as "review required" (§2.1).
10. APX1 ignored reassignment of a parameter, which the docs also forbid. Now an error.
11. APX5's weekly regex missed a literal after a nested call. Fixed; the first version of the fix lost the live file's `f_tfSafe("W")` hit, which the re-lint diff caught; the final regex handles both (9 of 10 cases; a literal two calls deep is a documented miss).
12. New parity entry **R-13** (PineTS time functions on another timeframe), with §3 rows 35-38, three APX5 entries, the README caveat, §7 step 5 and §11 issues 6-7.
13. `validate.cjs` header: APX1, APX3 and APX5 descriptions brought in line with the code (`--help` prints them).
14. `repaint_test.mjs` header and §4.2: the synthetic tick path is the colour rule, not "nearer extreme first" (H-16).
15. §2.1 live row and explanation; §2.2 rows APX1, APX3, APX5 and the limits list; H-15 and H-16 added to §4.5.
16. §4.1: cost per bar corrected (8.1-8.7 ms on 1h, not 8.7 throughout); live engine cost and R-13 note added.
17. §4.4 a: the message re-run result was promised "in the R10 section", which did not exist; the result is now in §4.4 a.
18. §5: R-2 mirror named; R-3 handling backed by P14.
19. §7 step 1 and T1: APX3 warnings must be fixed or suppressed with a reason, APX3 info reviewed; T1 now shows the live file's numbers too.
20. §3 row 17: the supported "`time_close`" is the variable, not the function.
21. §9, §10, §11 and README: reproduction commands, sources opened, open issues 7-9, plot keys (P15), synthetic tick rule.

### Changes, third pass (2026-12-04)

22. **H-17** (`repaint_test.mjs`): `prefix` compared plots only at their display position, so a plot shown with a **positive** `offset` hid a `lookahead_off` read or a `last_bar_index` window (control C3: 0 mismatches at 6 cuts). Offset plots are now also compared at their computing bar, and both counts must be 0 (§4.3, §4.5).
23. **H-18, APX1:** single-line function bodies were skipped, although §2.2 said `f(x) => x := x + 1` was caught. Now checked.
24. **H-18, APX2:** a user function or method whose body uses `ta.*`, `request.*` or the `[]` history operator, directly or through another user function, was not flagged in a lazy `and`/`or` operand. TradingView's CW10003 covers it. Now flagged.
25. **H-18, APX3:** a variable or expression offset (`high[n]`) was an **error** (a false positive). Now a warning: the lint cannot tell whether n ≥ 1.
26. **H-18, APX7:** a non-literal `lookahead` argument was reported as `lookahead_off`. The message now separates the default, an explicit `lookahead_off` and an unresolved argument, and names the docs' recommended `[1]` + `lookahead_on`. It also notes that the reference manual's alternative, a `barstate.isrealtime` index switch with `lookahead_off`, relies on `barstate.isrealtime`, which PineTS gets wrong on the last bar (R-4). So it cannot be validated offline.
27. **H-19** (`run_pinets.mjs`): a CSV with split `date` and `time` columns loaded 0 rows silently, and dropped rows were never reported. Now the columns are joined, a file with no parseable row is an error, and partial drops print a warning.
28. **H-20** (`repaint_test.mjs`): an exception inside the live replay exited 1 (FAIL) instead of the documented 2 (harness error). Fixed; control C4 exits 2 in live mode and 0 in prefix mode.
29. §4.1: the live engine's "18.7 ms per bar, about twice the baseline's" was a load artefact. Back-to-back runs give ratios 0.89 and 1.00; withdrawn.
30. §4.4 a and §0 item 6: the live-engine prefix result (IDENTICAL at 6 cuts) replaces the placeholder.
31. §4.4 c and §0 item 6: "disagreements persist for 5,611 bars" and "for thousands of bars" described sporadic disagreements as a persistent one; replaced with the episode counts. "Never converges" became "does not converge within the sample", and the DOL Score gap (median 0.18 points) is now given. Both readings of PENG-10's rule are stated, and the calibration-off paragraph is qualified.
32. §4.2: the prefix row names forward-displayed values; the live row notes that other symbols are served with their complete current bar on unconfirmed ticks.
33. §5 R-11 and the §8 §26 row: H-17 added. §6: "No-repaint on confirmed bars" became "absence of repaint at the tested cuts"; the lints are called heuristics; start-mode convergence is tied to a stated reading.
34. §7: step 4 (offset plots at both positions); T3 (only NQ 1h re-run after H-17); T4 (computing bar, messages, the live engine reference); T5 (the strict reading pre-registered); T10 (back-to-back timing; 8.1-8.7 ms per bar).
35. §0 item 1: the static checks are the project's gate, not a logical necessity (TradingView compiles code the validator rejects and vice versa, R-8). §1 and README: npm re-checked 2026-12-04; Node ≥ 18 is the validator's `engines` field only (PineTS declares none; only Node 22.23.5 was tested).
36. §2.1 third-pass bullet; §2.2 rows APX1, APX2, APX3, APX7 and the limits list; §9 third-pass commands; §11 issues 9-11; script headers; README sections on the CSV loader, the lints, H-17, exit code 2, the live-mode caveat and the strict convergence reading.

### Claim classes and grades

- The document's own classification stands: almost everything is **E (tool behaviour)**. No row claims statistical (A) evidence; no backtest, probability or order-flow claim was found. Agreement percentages are measured ratios between two runs, not probabilities.
- Grades kept after the re-runs: §3 strong for PineTS-vs-reference and none for PineTS-vs-TradingView; §4.4 a moderate; §4.4 c moderate; §4.4 d weak to moderate.
- R-13 is graded E, **moderate**: one probe per construct on CME data, with the TradingView side taken from the docs only. Which 240 grid TradingView uses for CME is **unverified**, and the HTF-close detection proposed in R-13 is **not probed**.
- [Third pass] The live-engine cost claim was E with no paired control; it is withdrawn and replaced with two back-to-back pairs (E, weak: wall time is load-dependent). §4.4 c stays E, moderate: the FAIL is robust to the rule reading with default inputs, and which reading PENG-10 intends is **unverified** (§11 issue 10). Control C3 is E, strong as a harness property (a construct with a known answer). No new A, D or C claim was found.
- Items still marked unverified or NOT RUN: the TradingView compile, Bar Replay, tick realtime, server-side alerts, plan limits and the Profiler; TradingView's intraday HTF alignment, pivot tie rule, bar-open session rule and getter-after-delete behaviour; the R-2 derivation.

### Residual concerns

1. Nothing here replaces the user's TradingView compile, a Bar Replay pass and one live alert check. They remain NOT RUN.
2. The lints are heuristics with known misses: APX3 mixed expressions (`close[1] + high`, `f() + close`) and returns from inside blocks; APX1 wrapped headers and nested calls; APX5/APX7 timeframes held in variables; APX6 offsets held in variables. Since the third pass: APX2 flags anything after `and`/`or` on the rest of the line (false positives possible); user functions are keyed by name, so only the last overload is examined; an APX3 warning on `x[n]` does not show that n ≥ 1. The prefix test with its controls is the backstop only for plotted values.
3. Live engine: three APX3 warnings (975-977) await a recorded review. Its `f_tfClosed` gate is not exercised offline (R-13): in PineTS all 1,635 of its 240 fires fall inside a forming session-anchored bucket. It feeds only the last-bar table, so plots and alerts are unaffected; the table may show a provisional 240 bias as closed if TradingView's `time("240")` grid differs from its `request.security("240")` buckets (unverified).
4. A prefix test is evidence at its cuts, not a proof for every bar pair, and drawings are compared only as end-of-run state. A value displayed beyond the last bar (positive offset) is compared only at its computing bar (H-17).
5. The second path-dependent component behind the PENG-10 FAIL (§4.4 c) is not isolated, and PENG-10's convergence rule admits two readings (§11 issue 10). The FAIL verdict holds under both readings; a future APEX PASS or FAIL near the boundary may not.
6. The stress suite's BTC scenarios ran before H-9 and still need a re-run.
7. The full L0 (pynescript) parse of the baseline is NOT RUN.
8. Probes, controls and lint inputs (r9b, r10b and r10d) exist only in the scratchpad. Control C3 is not yet part of the built-in self-test.
9. The self-tests were not re-run in the second pass (comment-only changes). The third pass changed `repaint_test.mjs` (H-17, H-20) and `run_pinets.mjs` (H-19) and re-ran the NQ 1h self-test (12/12, identical numbers) and the live-engine prefix; GC 1h, ES 5m and BTC 1h were not re-run after H-17 (§11 issue 11).
10. The probe references and the harness share the CME trading-day rule (common mode), so a shared error in that rule would not show.
11. PineTS wall time is load-dependent: the same script varied 1.5× between runs. The T10 cost proxy is meaningful only back to back on one machine, and no PineTS timing says anything about TradingView's limits.
12. Live mode serves other symbols with their complete current bar on unconfirmed ticks, so provisional intermarket values and unconfirmed-tick alerts are optimistic (§4.2).
13. The reference manual's `barstate.isrealtime` index-switch technique for non-repainting requests cannot be validated offline (R-4). APEX should use only `[1]` + `lookahead_on`, which the concepts page calls the only recommended method and which the prefix test and its controls do cover.

**Verdict: pass with fixes.** The toolchain does what the document says, within the limits it now states. The fixes above remove the overclaims and false negatives found. None of them changes a documented DOL v2 repaint, parity, smoke or probe result; the changed numbers are the live file's lint counts and the 1h cost per bar.

Third pass: still **pass with fixes**. Every documented number that was re-run or recomputed reproduced (the §2.1 table, the NQ 1h self-test, both §4.4 c tables, the §4.4 b window, the §4.1 outputs). The harness had one real false negative (H-17, positive offsets), four lint defects (H-18), a silent loader failure (H-19) and a wrong exit code (H-20); all are fixed with controls, and none touches a project script today. The document's wording overstated three results (the live engine's cost, "persist for 5,611 bars", "never converges"); they are corrected. The PENG-10 FAIL of DOL v2 stands under both readings of the rule.
