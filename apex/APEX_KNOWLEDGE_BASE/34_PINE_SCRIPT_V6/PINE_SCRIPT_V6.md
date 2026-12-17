# 34 · Pine Script v6: the engineering rules APEX is built under, the toolchain that checks them, and what only TradingView can prove

APEX ∞ knowledge base, folder 34. Role: knowledge-base writer, Phase 3b. Key: `KB34_pine_script_v6`.

| Header item | Value |
|---|---|
| Governing spec parts | `dev-notes/brief/APEX_INFINITY_SPEC.md` Part XVII §25 (Pine engineering), Part XVIII §26 and §26.1 (zero repaint; historical and live equivalence), Part XXI §29 tests 53-60 (Pine red-team tests), Part XXIX §37 (`APEX_ULTIMATE.pine`, `APEX_REPAINT_AUDIT.md`), Part XXX §38 ("Are pivots backdated?", "Are targets selected using information that was unavailable at the time?") |
| Governing engine docs | `apex/APEX_ARCHITECTURE.md` (ARCH) §5 file layout, §7.3 lints, §15 repaint, §16 budgets, §17.5 inputs, §20 errata A-1…A-45 and rulings R-1…R-106, §23.1 risks; `36_APEX_ARCHITECTURE/BUILD_PLAN.md` §1 (step gate G1-G6) and §2 (cards S0-S20); `33_VALIDATION/VALIDATION_PLAN.md` (VP) §3.2, §4.8, §6 |
| Companion docs | `apex/MARKET_KNOWLEDGE_BASE/18_pine_v6_implementation.md` (atlas 18, the primary reference: features F1-F24, ranked recommendations, checklists §7.2-§7.3); `apex/research/experiments/E14_pine_prototypes.md` (E14); `apex/research/OFFLINE_TOOLCHAIN.md` (OT); `dev-notes/study/pine_eng.final.md` (study `pine_eng`); KB 37 `EXPERIMENTS.md`, KB 38 `FAILURE_ANALYSIS.md`, KB 39 `FINAL_AUDIT.md` |
| Status of the file this doc is about | `apex/APEX_ULTIMATE.pine` is being built step by step (Phase 5). S0-S11 are gated and snapshotted; S11 was re-gated on 2026-12-16 (21:39 UTC) on the current 6,184-line file, and no later step has been gated. S0-S11 **compiled on TradingView** at checkpoint 1 (2026-12-17; COMPILE_FEEDBACK, sha `3f8d214d…`; 0 errors, 0 warnings, renders; commit `d310497`); later steps have not been compiled; no-repaint and runtime behaviour remain PineTS evidence until Phase 6 (§2.8) |

**Spec coverage.**

| Spec item | Where in this document |
|---|---|
| §25 Pine engineering (structure, budgets, performance, maintainability) | §2.1-§2.7, §3 |
| §26 zero repaint; §26.1 historical/live equivalence | §2.1, §2.2, §2.3, §2.5; checklist status in §3.2 |
| §29 tests 53-60 (drawing objects, historical window, warm-up, realtime, Bar Replay, symbol change, timeframe change, reload) | §2.4, §2.8; the plan for each is in KB 39 §3.3 |
| §37 deliverables `APEX_ULTIMATE.pine`, `APEX_REPAINT_AUDIT.md` | §2.8 (what is proven and what is not) |
| §38 "pivots backdated", "information unavailable at the time" | §2.2 (HTF reads), §2.3 (start point), §2.5 (offsets, live previews) |

**Tags used.**

| Tag | Meaning |
|---|---|
| [atlas 18 Fn] | Feature n of atlas 18 (each one already carries its own documentation line references, `[J] path:line`, to the docs mirror) |
| [E14 …] | E14 report section or prototype (P1-P6) |
| [OT §n], [OT §5 R-n], [OT §4.5 H-n], [OT T-n] | OFFLINE_TOOLCHAIN section; its PineTS parity register; its harness-defect list; its Phase 6 harness tests T1-T10 |
| [ARCH §20 A-n], [ARCH §20.2 R-n], [ARCH §23.1 risk R-n] | an erratum, a design ruling, a listed risk. **Three different lists reuse "R-n"** (§5 D-1); this document always names the list |
| [STEP_LOG S<k> …] | `apex/APEX_TESTS/phase5/STEP_LOG.md`, the entry for build step k |
| [VP …] | VALIDATION_PLAN test, acceptance criterion or deviation |
| [study pine_eng §n] | the Pine engineering lens report |
| [C34-1] | this folder's own check, §8 |

**What this document does not repeat.** Atlas 18 already documents every platform rule with its source lines, its validation experiment and an R10 red-team pass; this document indexes it (§3.1) and does not copy it. The module design is ARCH's; the step-by-step build record is STEP_LOG's; the test definitions are VP's and OT's. What is new here is the join: for each engineering risk, which rule now governs it, which tool enforces it, what has been measured offline, and what is still unproven because only TradingView can show it. The experiments are indexed in KB 37, the failures and the rules they produced in KB 38, and the final audit plan in KB 39.

---

## 0. Executive summary

| # | Finding | Evidence | Level / status |
|---|---|---|---|
| 1 | Every engine decision runs once per confirmed bar (`barstate.isconfirmed` and data OK); only `barstate.isconfirmed` reproduces between a historical run and a live run. | [atlas 18 F18]; [ARCH §20.2] notation "engine bar" | [DOC] documented; L3 rule |
| 2 | Higher-timeframe values are read as `expr[1]` inside the requested function with `lookahead_on`. A leaked read made a no-edge daily signal look like a 59.5% winner instead of 49.6%. | [atlas 18 F11]; [study pine_eng §2.2] | measured offline on ≈ 33k signals (L2) |
| 3 | APEX makes 8 request calls with 60 tuple elements (7 `request.security` + 1 `request.security_lower_tf`); the platform limits are 40 calls (64 with dynamic requests) and 127 tuple elements. | [ARCH §20 A-1, §16.1, §20.2 R-29]; raw count 7 + 1 at the time of the check [C34-1] | budget rule; counted |
| 4 | The no-expiry target pool makes targets depend on where the chart's history starts. The strict "converge within 2·H" rule failed on ES 5m (188 and 2,289 bars against 120); the ruling attributes pre-start causes instead of forcing a pool expiry. | [STEP_LOG S9 writer notes]; [ARCH §20.2 R-67, R-68, R-69] | measured in PineTS; ruled |
| 5 | TradingView rounds both float operands of a comparison to nine fractional digits; the reference implementation now reproduces that, and parity residuals it explains are named "nine-digit comparison". | [ARCH §20.2 R-72] | [DOC] per R-72; L2 in SUT-R |
| 6 | PineTS 0.13.1 is useful but not TradingView: 13 named runtime divergences, plus three found during the build (a function-parameter history read, 10-decimal rounding of function returns, a `for [i, x]` method-call failure). | [OT §5 R-1…R-13]; [STEP_LOG S4 H-S4-1, S5, S8] | measured (L2) |
| 7 | The static validator passes code that does not compile (undeclared identifiers, type errors), and PineTS accepts invalid code. Neither replaces a TradingView compile. | [E14]; [OT §5 R-8]; [ARCH §23.1 risk R-10] | measured |
| 8 | Phase 5 enforces the rules through a six-stage gate per step: static, syntax, lints plus Pine-reality checks, PineTS smoke, prefix no-repaint, a record; plus a start-point milestone at S9, S16 and S20 (R-106 item 3 moved S14's milestone to S16). The lint self-test passes today. | [BUILD_PLAN §1]; [C34-1] | tooling; run |
| 9 | S11 is the latest gated step (first gate 2026-12-12, re-gate 2026-12-16T21:39:34Z on the 6,184-line file): G1-G5 and B pass, 48 of 64 plot counts and 31 of 31 transient parity plots are used, 6 prefix cuts identical on 43 signal plots. | [STEP_LOG S11 gate, both entries] | PineTS (L2) |
| 10 | S0-S11 compiled on TradingView at checkpoint 1 (COMPILE_FEEDBACK.md, sha `3f8d214d…`; 0 errors, 0 warnings, renders; commit `d310497`); later steps have not been compiled; no-repaint and runtime behaviour remain PineTS evidence until Phase 6. Checkpoint 1 ran late, on the S11 file (synthesis EP-13), after "Not tested yet" on 2026-12-16. Checkpoint 2 (after S16, which took it from S14 under R-106 item 3) is the next planned real-compiler test; checkpoint 3 (S20) is required before any TradingView claim beyond the compile. (Updated 2026-12-17; synthesis §6.3) | `apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md`; [BUILD_PLAN §3] | checkpoint 1 RUN (S0-S11); checkpoints 2-3 NOT RUN |
| 11 | Bar Replay, live alert delivery, symbol and timeframe switches as UI actions, chart reload and the Profiler cannot run offline; each has an offline proxy at most. | [VP §4.8]; [OT §6] | NOT RUN |
| 12 | The 2026-12-16 user decision removes BUY/SELL markers and makes the chart show only the DOL target by default. ARCH §20.2 R-106 (landed 2026-12-16, commit `4f8e898` and an earlier workflow sync) and VP DEV-56 record it: M19, M22 and M23 are not built; M24 keeps 8 `alertcondition`s (classes 8-15) and one bundled `alert()` per confirmed bar; the release declares 14 plots + 8 `alertcondition`s = 22 of 64 plot counts, with a transient cap of 42; requests stay 8 calls / 60 elements. The Pine rules for markers, marker alerts and risk lines no longer apply after S11. | [ARCH §20.2 R-106 items 1, 6, 10]; [VP DEV-56]; [C38-1] | user decision; ruled |

---

## 1. Scope, notation, evidence levels and sources

**Scope.** The Pine v6 language and runtime as they bear on one overlay indicator of about 6,000 lines with 26 modules (M01-M26): execution model, requests, history, budgets, alerts, inputs, language traps, sessions and time, and the offline toolchain. Strategy-script behaviour (fills, `strategy.*`) is out of scope: APEX is an indicator, and the one strategy-related divergence (OT §5 R-9) does not apply.

**Evidence levels (spec §1.3).** L1 observed OHLCV and time; L2 a derived measurement; L3 an objectively defined event; L4 a model interpretation; L5 a discretionary hypothesis, never stated as fact. Most of this document is about the platform, not the market. A platform claim is graded by its verification status instead:
- **documented**: a TradingView documentation statement, read in the docs mirror and cited by atlas 18 as `[J] path:line` (source class [DOC]);
- **measured offline**: shown by a PineTS run, the validator, a lint or a Python reference (class [PROJ], L2);
- **measured in TradingView**: only the compile of S0-S11 at checkpoint 1 (0 errors, 0 warnings, renders; COMPILE_FEEDBACK, `d310497`); nothing else yet (§2.8);
- **unverified**: second-hand, or a hypothesis about TradingView behaviour (L5).

**Source classes.** [DOC] official platform documentation; [PROJ] this project's own runs (experiments, harness, gates) ([PROJ], not [PR]: elsewhere in the KB and in the spec's source classes, [PR] means peer-reviewed); [EDU] textbooks or courses; [PH] practitioner material; [PRE] preprints. This document adds no new external source: every [DOC] item is cited through atlas 18, which verified it against the mirror. Gaps that need TradingView itself are not closable by web reading, so none was attempted (§7).

---

## 2. Topics

### 2.1 The execution model: one decision per confirmed bar

- **A · Concept.** A Pine script runs once per historical bar and once per realtime tick; on a tick, every variable not declared `varip` rolls back before the next tick. An engine that decides on ticks produces values a reload cannot reproduce.
- **B · Foundation.** [atlas 18 F6, F18] (documented): `var` survives bars, `varip` survives ticks, `barstate.isconfirmed` is the only bar state whose value a reload reproduces. [atlas 18 F2]: a `bool` can never be `na` in v6, and `na` propagates through arithmetic.
- **C · Mechanism.** ARCH gates the whole engine on "engine bar" = `barstate.isconfirmed and dataOK` (ARCH §20.2 notation). Values that move inside a bar are display-only and carry a `…Live` name [atlas 18 §7.2 item 7].
- **D · Mathematics.** Comparisons follow TradingView's nine-digit rounding: `a < b` is evaluated on both operands rounded to 9 fractional digits [ARCH §20.2 R-72]. Equal-close retention uses the rule of [ARCH §20.2 R-16] (an exact equal close, d = 0, previously dropped the incumbent on 6 BTC bars).
- **E · Data.** The harness replays real CME and BTC bars with synthetic ticks (colour rule O→L→H→C or O→H→L→C) or real sub-bars [OT §4.2; OT §4.5 H-16].
- **F · Implementation.** No `varip` and no `last_bar_index` in the current file (both 0 in the raw count [C34-1]); `timenow` only in the delayed-feed display (BUILD_PLAN §4 item 3).
- **G · Reliability.** Measured in PineTS only: the S11 gate's prefix test is identical at 6 cuts on 43 signal plots [STEP_LOG S11 gate]. The live path (label setters on a live bar) is desk-checked, not executed [STEP_LOG S11 writer notes, NOT RUN].
- **H · Failure.** A live-preview label whose text changes within the bar looks like a signal: E14's P3 label changed text within the bar on 11 of 12 bars [E14, R10]. PineTS's parity register lists four bar-state divergences (OT §5 R-4 `isrealtime` on the last historical bar, R-6 stale secondary-context slots on 51 of 60 live bars, R-7 alerts on the last bar, R-12 no confirmed realtime HTF branch).
- **I · Validation.** VP-R4 (live approximation, 0 confirmed mismatches) and VP-R5 (static repaint lints) [VP §3.2]; atlas 18 §7.2 items 1, 5, 7.
- **J · APEX integration.** M01 (data quality, engine gate) owns the engine flag; every module M02-M26 reads it. INCLUDE-CORE.
- **K · Sources.** [DOC] via atlas 18 F2, F6, F18; [PROJ] E14, OT §4-§5, STEP_LOG S11.

### 2.2 Higher- and lower-timeframe requests

- **A · Concept.** A higher-timeframe (HTF) value read during the HTF bar shows the bar's final value on history and a moving value in realtime: the classic repaint. The other failure is the opposite: a value read one HTF bar late everywhere, stale for a whole closed session.
- **B · Foundation.** [atlas 18 F11]: `request.security(sym, tf, expr[1], lookahead = barmerge.lookahead_on)` returns the last *completed* HTF value on history and in realtime alike (documented). [atlas 18 F4]: with tuples, the `[1]` goes inside the requested function, on every element. [atlas 18 F12]: unique-call and tuple limits. [atlas 18 F13]: `request.security_lower_tf` arrays with intrabar caps (100K / 125K / 200K by plan) and an explicit `calc_bars_count`.
- **C · Mechanism.** All APEX HTF reads go through `f_tfSafe` (requested TF ≥ chart TF) except the one lower-timeframe request (R7), whose timeframe is not wrapped and whose arrays are read only in §13 (ARCH §7.3; enforced by L-REQ since the S0 review [STEP_LOG S0 review, defect 2]).
- **D · Mathematics.** Budget: 8 calls ≤ 40; 60 elements ≤ 127 [ARCH §16.1, §20 A-1]. R7 in the object form counts as 1 element in the lint's count (8 requests, 58 of 60) but 3 in the conservative ledger (60 of 60) [STEP_LOG S6 harness findings]; the scalar fallback costs 10 / 60 [BUILD_PLAN S20, ARCH §20.2 R-29].
- **E · Data.** E14 P6 checked HTF reads on NQ 1h (6,271 bars) against a `[1]`-shifted Python aggregation [E14]. VP-R7 repeats it on ≥ 275 daily checks per dataset [VP §3.2].
- **F · Implementation.** Raw text count today: 7 `request.security(` + 1 `request.security_lower_tf(`, 7 `lookahead_on`, 0 `lookahead_off` [C34-1]. L-REQ blocks from S4: ≤ 8 calls, ≤ 60 elements, `lookahead_on` with every element shifted, global scope only.
- **G · Reliability.** New-period detection is the weak point offline: `timeframe.change("240")` disagreed with the reference on 1,693 of 1,699 checks in PineTS, against 0 of 1,634 when the change is derived from `time[1]` [E14 P6]. Time functions on another timeframe diverge (`time(…)` with negative `bars_back` returns na; `time_close("D")` returns the session open) [OT §5 R-13 (a)(b)(c)]. ARCH therefore builds no logic on those constructs [ARCH §23.1 risk R-8].
- **H · Failure.** The leaked read of B: 49.6% → 59.5% win rate on a no-edge signal [atlas 18 F11]. The stale bias of v2 (P1 findings `rp-bias-done`, `struct-F2`: the last completed HTF bar ignored until the next bar opens) is the opposite failure (KB 38 §2.1). Without intrabar data, PineTS lists the R7 timeframe as missing and returns empty arrays, so every straddled instance is approximate [STEP_LOG S6 harness findings]. The R7 tuple form aborts PineTS 0.13.1 on bars without intrabars [ARCH §20.2 R-29].
- **I · Validation.** VP-R7 (0 mismatches outside named OT §5 R-1 cases); the leak control `leakHTF` in the harness self-test (12/12 assertions) [OT §4.3].
- **J · APEX integration.** M13 (HTF requests) and M14 (request part); M18 (directional HTF rows, display only). INCLUDE-CORE.
- **K · Sources.** [DOC] via atlas 18 F4, F11-F13; [PROJ] study `pine_eng` §2.2, E14 P6, OT §5, STEP_LOG S4-S6.

### 2.3 History buffers, the start point and reload dependence

- **A · Concept.** A script sees only the bars the chart loads. Anything that accumulates over all loaded bars (a learner, an unbounded pool, a `last_bar_index` window) gives a different past on a chart whose history starts elsewhere: reload dependence, not lookahead.
- **B · Foundation.** [atlas 18 F7]: series buffers are sized from references in the first 244 bars; a later overrun restarts the script with a larger buffer on history and raises RE10143 in realtime (documented). [atlas 18 F19]: a decayed learner with λ = 0.99 has an effective window of about 100 bars and needs 199 for its weight to settle; λ = 0.999 needs 1,999 and about 3,000 shared events; neither satisfies both start-point parity and the display minima of atlas 13 (atlas 18 open question 10).
- **C · Mechanism.** APEX bounds every learned quantity by a block ring (`W_cal`) instead of a cumulative learner (ARCH §10.4, A-7) and keeps no `last_bar_index` in state (L-LBI). It does **not** bound the liquidity pool in time: DOL §3.4 and §5.1 set no expiry, because E6 found no robust age effect (ARCH §20.1 A-25).
- **D · Mathematics.** OT T5: target identity and signal plots agree on ≥ 98% of the last 1,000 bars and every disagreement ends within 2·H bars of the later start. ARCH §20.2 R-67 keeps that rule for unattributed disagreements and attributes the rest to two causes: P (a selected target confirmed before the later run's first bar) and W (warm-up, including the ATR seed residue of R-68); the cap is ≤ 2% non-W attributed bars, read on whole-file pairs (R-103).
- **E · Data.** ES 5m (16,786 bars) and NQ 1h; later starts at skips 250 and 1,000; prime-offset 1,009 runs [BUILD_PLAN §1 milestone T5].
- **F · Implementation.** L-BIX (blocking from S9) forbids a bar count taken from the chart's first bar in decision logic; from S17 it also forbids reads of `firstBarTime` outside its own declaration [C34-1, lint header]. The probe exports the target's confirmation bar and the decision records (R-93).
- **G · Reliability.** v2 failed the rule: 99.7% / 96.4% target-price agreement, DOL Score 0% / 0%, disagreements lasting 5,611 / 5,013 bars; a `last_bar_index` window moved DOL Price on 186-779 past bars [atlas 18 F19; OT §4.4]. APEX S9: tail agreement 100% in every case, but `bars_to_converge` 188 (skip 250) and 2,289 (skip 1,000) on ES 5m, all traced to pre-start targets [STEP_LOG S9 writer notes].
- **H · Failure.** S9's milestone failed under the strict reading, and S10's Draw Score start point failed for the same cause (485-517 differing later bars on ES 5m, last at 2,796) [STEP_LOG S10 writer notes]. Both led to rulings (R-67…R-69, R-94); KB 38 §2.5 traces them.
- **I · Validation.** P6-S1 / VP-R3 / AC-5 (start-point parity) and VP-R2 (reload dependence at default inputs; v2: 186-779) [VP §3.2, §6.1]. The user disclosure: a target formed before the chart's first bar may change after a reload [ARCH §20.2 R-69; BUILD_PLAN S20 user checklist].
- **J · APEX integration.** M04 (liquidity database), M06 (lifecycle), M17 (ranking), M21 (calibration ring), M24-M25 (disclosure). INCLUDE-CORE for the bounded-ring rule and the attribution reading; RESEARCH-ONLY for the optional age cap ("reproducibility switch", off by default [BUILD_PLAN S20 Docs]).
- **K · Sources.** [DOC] via atlas 18 F7, F19; [PROJ] OT §4.4, STEP_LOG S9-S10, ARCH §20.2.

### 2.4 Budgets: plots, requests, drawings, collections, size and time

- **A · Concept.** Pine enforces hard per-script limits. Exceeding one either fails the compile, halts the script at run time, or (for drawings) silently deletes the oldest objects.
- **B · Foundation.** Documented limits [atlas 18 F12, F15, F20, F5]: 64 plot counts; 40 unique request calls (64 dynamic) and 127 tuple elements; 500 lines, boxes and labels and 100 polylines (the declared maximum), 9 tables; ≤ 100,000 collection elements and ≤ 50,000 map pairs; 100,256 compiled tokens; 1,000 variables per scope; a 2-minute compile limit. The total execution-time budget per plan is **undocumented** [atlas 18 F20; open question 1].
- **C · Mechanism.** Script-side caps at ≤ 80% of the declared maxima so garbage collection never removes an active object [atlas 18 F15; ARCH §23.1 risk R-9]. Setters instead of delete-and-create (setters cost about half of `new` [atlas 18 F16]).
- **D · Mathematics.** Array worst case: Custom H = 5 with `W_cal` = 20,000 on 4h and daily data needs ≤ 253 blocks × 144 = 36,432 floats under the ARCH §10.4 block floor; without the floor, 1,002 blocks = 144,288 floats would halt the script [VP §6.1 AC-8].
- **E · Data.** S45 (20,000 one-minute bars) and S46 in the stress suite; V-MAXOBJ [VP §4.8 tests 53-54].
- **F · Implementation.** Enforced by the Pine-reality checks in G3 [STEP_LOG S0 review decision 3]: RC-PLOT (≤ 64 plot counts, a series colour counted twice; transient `PARITY` plots ≤ 31 through S11, a cap R-106 item 10 raises to 42), RC-COLL (every collection states `// cap N`), RC-DRAW (past x through `f_x`, future x ≤ `bar_index` + 500). At S11: 48 of 64 plot counts, 31 of 31 transient; RC-COLL 11 inherited findings reported [STEP_LOG S11 gate]. S20 removes every transient plot and makes RC-HIST, RC-COLL and RC-DRAW blocking on the whole file [BUILD_PLAN S20].
- **G · Reliability.** The plot count is over-stated, never under-stated: any colour the tool cannot prove constant counts as a series colour [STEP_LOG S0 decision 3]. PineTS time per bar is relative only: S6 ran about 2.1× S5's ms/bar, S7 about 1.5-1.8× S6's; not a TradingView figure [STEP_LOG S6, S7 harness findings].
- **H · Failure.** v2 had 8 requests and 62 tuple elements, more than the ledger believed [ARCH §20 A-1]. The buffer restart demo in the docs ran 162,560 executions on 20,320 bars (8.00× restarts) [atlas 18 F7]. The compiled-token count cannot be read offline; only an overflow is reported [BUILD_PLAN S20].
- **I · Validation.** AC-8 budgets; X-CAPS (≤ 400 live objects per type, ≤ 8 polylines, live target objects exist at the end, every array < 100,000); OT T10 (objects within caps per bar); P6-R1 / test 54: the user's Profiler run on a 20k-bar 1m chart and a 40k-bar 5m chart [VP §4.8, §6.3].
- **J · APEX integration.** All modules; ledgers in the §00 header (requests, plots, drawings), re-counted at S20 [BUILD_PLAN S20]. INCLUDE-CORE.
- **K · Sources.** [DOC] via atlas 18 F5, F7, F12, F15, F16, F20; [PROJ] STEP_LOG S0, S6, S7, S11; VP §6.1.

### 2.5 Alerts and live previews

- **A · Concept.** An alert must fire once, on the bar the chart will show after a reload, with the values the chart will show.
- **B · Foundation.** [atlas 18 F17]: `alert()` with `alert.freq_once_per_bar_close` fires on the confirmed bar; alert messages can carry `{{plot_0}}`…`{{plot_19}}`. A platform throttle that stops a script alert after more than 15 triggers in 3 minutes is second-hand evidence (a support page quoted through study `competitors`, not opened; L5 until checked). A generic web search on 2026-12-17 returned the same help page (43000690939, "Alert was triggered too often and stopped") and figure, but only as a search summary; the page could not be opened from this session.
- **C · Mechanism.** One bundled `alert()` per bar, deduplicated per (class, side, key) within its scope [VP §4.2 X-ALERT]. Live alerts only on intrabar-monotone conditions against committed (previous-bar) levels [atlas 18 §7.2 item 6].
- **D · Mathematics.** E13's storm rule: a class on ≥ 4 of 5 consecutive bars is a storm; a re-announcement within 10 bars is noise (a-priori conventions) [E13 §7].
- **E · Data.** E13 stress scenarios S43b and S48b with planted repeated sweeps of one pre-existing level (generator 1.2.0; not yet run) [E13 R10.6; VP DEV-24].
- **F · Implementation.** `alertcondition()` is not gated by PineTS the way TradingView gates it: E14's ungated control fired 10 intrabar events on 3 duplicate bars [E14]. PineTS also fires alerts on the dataset's last bar [OT §5 R-7]. Offline alert evidence is therefore an upper bound [OT §4.5 H-5].
- **G · Reliability.** Live alert delivery is NOT RUN offline. The user checklist: one bundled alert fires live, the chart is reloaded, the event must sit on the same bar [VP §6.3 item 3].
- **H · Failure.** v2: a new target announced about every 8 bars and 2,487 "New iFVG formed" storms [E13 FM1, FM2]; a "Target swept" alert that is an intrabar touch [E13 FM3].
- **I · Validation.** X-ALERT, C3 (no duplicate, re-announced or storming alerts), VP-R4 (no confirmed-only event on an unconfirmed tick).
- **J · APEX integration.** M24 (alerts). Under R-106, marker alert classes 1-7 are not built. M24 keeps 8 `alertcondition`s (classes 8-15: "New DOL target" and "DOL target reached" ON; sweep, reclaim, accepted beyond, tier-A event ahead, data-quality warning and new iFVG OFF), one bundled `alert()` per confirmed bar, and the opt-in provisional sweep as `alert()` only [ARCH §20.2 R-106 item 6].
- **K · Sources.** [DOC] via atlas 18 F17; [PROJ] E13, E14, OT §5; [unverified] the throttle figure.

### 2.6 Inputs, displayed text and wording lints

- **A · Concept.** Settings hygiene is visible quality, and displayed text is a claim the product makes.
- **B · Foundation.** [atlas 18 F21]: a non-bool, non-colour input prints its value in the legend unless `display = display.none`. v2 had 104 inputs, 76 printing about 411 characters (lint-confirmed).
- **C · Mechanism.** Every number shown as a percentage goes through one formatter (`f_fmtProb`); only the cone band constant `BAND_TXT` may hold a "%" outside it (ARCH §7.3; the whitelist was missing until the S0 review [STEP_LOG S0 review, defect 1]). Every output carries an evidence tag `[L1]`…`[L5]`, `[K<n>]` or `[R]`.
- **D · Mathematics.** None (text rules).
- **E · Data.** Not applicable.
- **F · Implementation.** L-PCT (blocking from S3), L-WORDS (no L5 words or edge/win-rate wording; blocking from S16: R-106 item 3 removed S13-S15 and moved the S15 switch-on to S16, and R-52, which chose S15, now binds nothing [ARCH §20.2 R-52, R-106; BUILD_PLAN S16]), L-TAG (blocking from S17). Dropdowns use `input.enum` after the S0 probe showed PineTS runs it [STEP_LOG S0 decision 1]; a harness override works by input title, not by enum field name.
- **G · Reliability.** At S11 L-WORDS reports 2 and L-TAG 9 inherited findings, report-only until their switch-on steps [STEP_LOG S11 writer notes]. The lints are regex and indentation heuristics: review evidence, not proof [STEP_LOG S0 decision 3].
- **H · Failure.** The v2 legend (76 values) and a Clean label reading "PoT: 95.0%" after the target was swept (P1/P2 findings `VIS-*`, `TE1`, `TE6`; KB 38 §2.1).
- **I · Validation.** VP-H1-H5 honesty tests; AC-6 (0 violations).
- **J · APEX integration.** M24-M25 (text; M23 is removed by R-106), M25 (inputs ≈ 66 under R-106 item 10, ≈ 85 before it, in groups ①-⑪ with `display.none`, `minval`/`maxval`, an exact `active` map) [BUILD_PLAN S20]. INCLUDE-CORE.
- **K · Sources.** [DOC] via atlas 18 F21; [PROJ] STEP_LOG S0, S11; study `ux_design` §0.2 via atlas 18.

### 2.7 Language traps that pass offline and fail the compile

- **A · Concept.** Some Pine rules are enforced only by the TradingView compiler; the offline tools miss several of them.
- **B · Foundation.** [atlas 18 F9]: a function cannot reassign a global or one of its own parameters with `:=` (documented in both mirrors). [atlas 18 F3]: history-dependent calls in conditional positions give CW10003 and wrong values. [atlas 18 F10]: declaration order and the v6 breaking changes; shadowing is only a warning. [atlas 18 F8]: loops have a 500 ms per-loop-per-bar limit, and `for i = 0 to -1` counts down.
- **C · Mechanism.** RC-GLOB blocks reassignment of a non-local inside a function or method, including the function's own parameters (added after the S0 review found the check treated parameters as locals) [STEP_LOG S0 review, defect 3]. RC-HIST blocks `ta.*` and history-dependent calls inside global `if`/`for`/`while`/`switch` blocks.
- **D · Mathematics.** None.
- **E · Data.** Lint controls `bad.pine`, `good.pine`, `reality_bad.pine`, `reality_good.pine` with fixed expected counts (L-PCT 4, L-WORDS 1, L-LBI 2, L-TIME 2, L-REQ 6, L-TAG 2, L-BIX 5; RC-PLOT 2, RC-GLOB 3, RC-HIST 3, RC-COLL 3, RC-DRAW 2) [C34-1].
- **F · Implementation.** The validator missed undeclared identifiers and type errors in E14 [E14], and missed a stale `fvgMin` inside the arguments of a `request.security` call at S8, which PineTS caught as "Undeclared identifier" [STEP_LOG S8 harness findings]. PineTS cannot transpile `to` as a variable name [same entry]. A bare `// apex-ignore` silenced every APX check on the line until the S0 review counted it as an unreasoned suppression [STEP_LOG S0 review, defect 4]; the residual: `// apex-ignore: APX7 R7 lower-TF` reads the ids as "APX7 R7" and does not suppress (fails safe) [STEP_LOG S0 residual].
- **G · Reliability.** The lint self-test passes today [C34-1]. That proves the lints can fire on their controls, not that they catch every case (OT §4.5 H-14, H-15, H-18 list lint false negatives found by R10).
- **H · Failure.** The XAUUSD `f_killLines` compile blocker in the legacy work was this trap (a global reassigned in a function) [atlas 18 F9]. PineTS accepts it [OT §5 R-8].
- **I · Validation.** G1 (validator 0 errors), G2 (pynescript parse of changed chunks), G3 (lints and reality checks), and finally the TradingView compile (checkpoints 1-3).
- **J · APEX integration.** All modules. INCLUDE-CORE.
- **K · Sources.** [DOC] via atlas 18 F3, F8-F10; [PROJ] E14, STEP_LOG S0, S8; OT §4.5, §5.

### 2.8 The offline toolchain, the step gate, and what is still unproven

- **A · Concept.** There is no TradingView compiler in this environment [SPEC_RECONCILIATION §5]. Correctness is argued from four independent offline layers plus a small set of user steps.
- **B · Foundation.** OT §1: validator 0.4.3 with the APX1-APX7 lints; PineTS 0.13.1 (pinned, AGPL, "experimental" v6 support); pynescript (syntax); the repaint harness (`repaint_test.mjs`: self-test, prefix, start, live).
- **C · Mechanism.** The Phase 5 step gate [BUILD_PLAN §1; `apex/APEX_TESTS/phase5/step_gate.sh`]: G1 static; G2 syntax of changed chunks against the previous snapshot; G3 lint self-test, then the APEX lints, then the Pine-reality checks; G4 PineTS smoke on NQ 1h, ES 5m and BTC 1h; G5 prefix no-repaint (self-test 12/12, 6 cuts on NQ 1h and GC 1h); B, the step's behavioural script; G6 snapshot and log. Milestone T5 at S9, S16 and S20 (S16 replaces S14 under R-106 item 3).
- **D · Mathematics.** Parity tolerance for floats: relative error ≤ 1e-9 after warm-up (OT T8); PineTS rounds `ta.*` outputs and user-function returns to 10 decimals [OT §5; STEP_LOG S5 harness findings], which is why the tolerance is 1e-9 · max(1, |x|).
- **E · Data.** NQ 1h (6,271 bars), ES 5m, GC 1h, BTC 1h (8,000-bar windows in G4); the stress suite's 50 scenarios (127,045 bars) [E13].
- **F · Implementation.** 12 snapshots S0-S11. The live file and the re-recorded S11 snapshot are both 6,184 lines, SHA-256 `3f8d214…` [C34-1; STEP_LOG S11 gate 2026-12-16T21:39:34Z]; the first S11 snapshot (2026-12-12) was 6,179 lines [STEP_LOG S11 writer notes].
- **G · Reliability.** The harness was itself audited: 20 harness defects H-1…H-20 found and fixed during characterisation and R10 [OT §4.5]; 13 PineTS divergences registered [OT §5]. Every PineTS result that touches a registered divergence is triaged, not taken at face value.
- **H · Failure.** What the toolchain cannot prove [OT §6; VP §6.3]: the TradingView compile; Bar Replay; realtime alerts; symbol and timeframe switches as UI actions; chart reload as a UI action; the Profiler and total time per plan.
- **I · Validation.** Phase 6 harness tests T1-T10 [OT §7.1]; the user's in-platform checklist (compile, Bar Replay Forward over 200 bars against a fresh load, one live alert compared after a reload, the Profiler on 20k-bar 1m and 40k-bar 5m charts, a mobile tooltip) [VP §6.3]. A warning in VP §6.3 citing ARCH §23.1 risk R-10: three compile warnings in a row bring a 1-hour ban, so only the release candidate is compiled. The manual confirms it: a compile over two minutes issues a warning, and three consecutive warnings bring a one-hour compile ban [DOC limitations.md:21, opened by the verifier in the local mirror; agent 09 §11 B].
- **J · APEX integration.** The gate runs at every step S0-S20; M26 (debug) exposes the parity probe. INCLUDE-CORE as process.
- **K · Sources.** [PROJ] OT, BUILD_PLAN, STEP_LOG, COMPILE_FEEDBACK; [DOC] via atlas 18 F23 (the R1-R7 lint table).

### 2.9 Sessions, calendars and time arithmetic

- **A · Concept.** Session membership, scheduled breaks and holidays decide which bars belong to which session and which breaks lie inside a forecast horizon.
- **B · Foundation.** [atlas 18 F22]: the arithmetic membership test `time < E and time_close > S`; IANA zone inputs. E8: bar-open `time()` membership is exact only if the chart grid has a boundary at both session boundaries (0 errors in 148 on-boundary cells); otherwise it is wrong on 50-95% of instances, 80.2% for NY AM on 1H [E8 B.0].
- **C · Mechanism.** M12 builds sessions from home-zone templates with a runtime exactness test and an "approximate" flag [E8 B.2]; breaks are scheduled per exchange calendar (ARCH §11.2).
- **D · Mathematics.** A break belongs to the horizon by the boundary rules of [ARCH §20.2 R-26, R-27, R-66] (straddling bars; k_b in trading time); HOLE versus scheduled break by [R-25, R-60] (the CME holiday halt).
- **E · Data.** CME 1h and 5m; the DST weeks; US holiday sessions [E13 S27-S32].
- **F · Implementation.** `timeframe.change` and HTF `time_close` are avoided (§2.2 G).
- **G · Reliability.** The stress-suite DST check found 0 offset errors in PineTS [E13 §3]. The harness gives a CME holiday session its own D bar, while the exchange folds it into the next business day [ARCH §20.2 R-55, H-S4-2].
- **H · Failure.** E12 found a Pine defect class: the scheduled-break flag missed the last bar before the 17:00 ET halt (a bar whose `time_close` equals 17:00 took the next day's halt) [HANDOFF, E12 R10]. Atlas 18 open question 9 (whether `time_close(tf, session, tz)` treats a close equal to the session start as inside) is a one-line TradingView check not yet done.
- **I · Validation.** X-DST (0 offset errors; Tokyo windows do not move with US/EU DST); test 9 (halt at the decision bar's close, VP DEV-41); test 11 (exchange holiday).
- **J · APEX integration.** M12 (sessions), M14 (events), M22 (risk; removed from the build by the 2026-12-16 decision as far as it served markers). INCLUDE-CORE for M12.
- **K · Sources.** [DOC] via atlas 18 F22; [PROJ] E8, E12, E13, ARCH §20.2.

---

## 3. Indexes

### 3.1 Atlas 18 features F1-F24: where each is enforced in APEX

| F | Topic (atlas 18) | Enforced by | Offline status | TradingView-only part |
|---|---|---|---|---|
| F1 | qualifiers: `ta.*` lengths are `simple int` | G1 validator; compile | measured (validator) | compile |
| F2 | `na` rules; bool never na | RC-HIST, desk review, B scripts | PineTS runs | compile |
| F3 | lazy `and`/`or`, CW10003, history calls at global scope | RC-HIST; L-REQ global-scope check | lint | CW10003 at compile |
| F4 | tuples, `[1]` inside the requested function | L-REQ (APX3) | lint + VP-R7 | — |
| F5 | UDTs and collections, 100,000 / 50,000 caps | RC-COLL `// cap N` | lint; X-CAPS planned | — |
| F6 | `var` / `varip` / `once` | varip 0 [C34-1]; atlas 18 §7.2 item 5 | count | — |
| F7 | buffers, restarts, RE10143 | no global `max_bars_back` unless V-F7 shows restarts | — | Profiler (P6-R1) |
| F8 | loops, 500 ms per loop | §7.3 item 5 desk review | — | runtime limit |
| F9 | no `:=` on globals or parameters in functions | RC-GLOB (incl. parameters) | lint | compile |
| F10 | declaration order, v6 breaking changes | G1, G2 | validator, parser | compile |
| F11 | HTF read `[1]` + `lookahead_on` + `f_tfSafe` | L-REQ, APX3, APX7 | lint; VP-R7 planned | realtime HTF (OT §5 R-12) |
| F12 | request budget 40 / 127 | L-REQ ≤ 8 / ≤ 60 | lint | — |
| F13 | `request.security_lower_tf`, intrabar caps | L-REQ R7 exception | PineTS with `--lower` | plan-specific caps |
| F14 | feeds; `chart.is_standard` guard | atlas 18 §7.2 item 12 | desk | non-standard charts |
| F15 | drawing budgets, ≤ 80% caps | RC-DRAW; X-CAPS; T10 | PineTS object counts | on-screen rendering (test 53) |
| F16 | object lifecycle, setters, x-limits | RC-DRAW (±500 future, `f_x` past) | lint | — |
| F17 | alerts | X-ALERT; C3 | upper bound offline | live delivery |
| F18 | bar states | engine flag | PineTS (registered divergences) | Bar Replay, realtime |
| F19 | start-point parity, decayed learners | T5 milestone; R-67/R-94 attribution; L-BIX | measured (S9, S10) | reload in TradingView (test 60) |
| F20 | budgets: 64 plots, 100,256 tokens, 1,000 vars/scope | RC-PLOT; S20 size report | count | token count, total time |
| F21 | inputs, `display.none` | S20 input hygiene | — | legend look |
| F22 | units, sessions, arithmetic session test | M02 unit rule; M12; X-DST | PineTS + reference | atlas 18 Q9 |
| F23 | toolchain lint R1-R7 | APX1-APX7, L-*, RC-* (§5 D-3) | self-test PASS | — |
| F24 | logs (10,000 shown) | debug only | — | — |

### 3.2 Atlas 18 §7.2 repaint checklist: where each item stands today

The 15 items must each be answered "yes, with evidence" in `APEX_REPAINT_AUDIT.md`, which does not exist yet. The final answers belong to KB 39's audit; this is the build-time position.

| # | Item (short) | Built-in guard | Evidence so far | Open |
|---|---|---|---|---|
| 1 | decisions inside `isconfirmed` | engine flag (M01) | S0-S11 gates | whole-file check at S20 |
| 2 | `[1]` inside + `lookahead_on` | L-REQ, APX3 | 0 `lookahead_off` [C34-1] | VP-R7 |
| 3 | TF clamp; lower TF on confirmed bars only | `f_tfSafe`; L-REQ R7 rules | lint | — |
| 4 | pivots created at confirmation | M03 design | S5 behavioural | VP-R6 placement |
| 5 | no `varip`, `isnew`, `isrealtime`, `timenow` in decisions | L-TIME; count | varip 0 | — |
| 6 | confirmed alerts once per bar close | M24 design | none yet (M24 not built) | S16 / X-ALERT |
| 7 | `…Live` names for provisional outputs | naming rule | E14 P3 lesson | S17 |
| 8 | visibility from confirmed values with hysteresis | design | — | S17 |
| 9 | bounded learned state; EXP-P2 ≥ 98% | block ring; T5 | S9, S10 milestones under R-67 / R-94 | S16, S20 milestones |
| 10 | EXP-P1 truncated-plus-streamed equality | G5 prefix + live mode | G5 PASS S3-S11 | VP-R4 |
| 11 | EXP-P3 Bar Replay equality | — | **NOT RUN** | user checklist |
| 12 | non-standard charts guarded | design | — | — |
| 13 | forecast path from confirmed state only | M20 design | S11 G5 (cone plots identical at 6 cuts) | — |
| 14 | no `last_bar_index` / `calc_bars_count` in confirmed outputs | L-LBI | 0 mentions [C34-1] | — |
| 15 | no negative `offset` back-dating | APX6; harness H-3 | lint | — |

---

## 4. Conclusions

| Item | Verdict | Reason |
|---|---|---|
| Confirmed-bar engine; `…Live` naming for anything that moves within a bar | **INCLUDE-CORE** | the only reproducible bar state (F18); E14 P3 lesson |
| `[1]` + `lookahead_on` HTF reads through `f_tfSafe`; new periods from `time[1]`, not `timeframe.change` | **INCLUDE-CORE** | F11; E14 P6 (1,693 / 1,699 mismatches with `timeframe.change`) |
| 8 calls / 60 elements; R7 object form; scalar fallback recorded | **INCLUDE-CORE** | A-1, R-29 |
| Bounded learning windows; target attribution under R-67 / R-94 instead of a pool expiry | **INCLUDE-CORE** | F19; S9 / S10; E6 (no age effect) |
| Optional age cap as a reproducibility switch, off by default | **RESEARCH-ONLY** | contradicts DOL §3.4 if on by default; useful for users who compare two charts |
| Nine-digit comparison semantics in every parity reference | **INCLUDE-CORE** (test side) | R-72 |
| `timeframe.change`, negative `bars_back`, `time_close(htf)` in logic | **EXCLUDE** | OT §5 R-13; ARCH §23.1 risk R-8 |
| `varip`, `last_bar_index`, `timenow` in decisions; `alert.freq_all` | **EXCLUDE** | F6, F19, F17 |
| Treating a PineTS run or a validator pass as a compile | **EXCLUDE** | OT §5 R-8; E14; ARCH §23.1 risk R-10 |
| Any "compiles in TradingView" or "non-repainting" wording before checkpoint 3 and AC-4 / AC-7 | **EXCLUDE** until those pass | VP §6.2 |

---

## 5. Definition differences (which governs)

ARCH governs the engine. Where atlas 18 or an older plan says otherwise, the difference is stated, not silently merged.

| # | Topic | Atlas 18 / older text | ARCH / build (governs) |
|---|---|---|---|
| D-1 | "R-n" ids | OT §5 R-1…R-13 (PineTS divergences) | ARCH §20.2 R-1…R-106 (design rulings) and ARCH §23.1 risks R-1…R-15 are different lists. VP DEV-37 to DEV-39 renamed the cross-references; this KB always names the list |
| D-2 | request budget | atlas 18 §7.3 item 9: ≤ 5 default calls, ≤ 100 elements | 8 calls / 60 elements (A-1, R-29) |
| D-3 | lint names | atlas 18 F23: R1-R7; OT §2.2: APX1-APX7 | Phase 5 gate runs APX1-APX7 (G1) plus L-PCT, L-WORDS, L-LBI, L-TIME, L-REQ, L-TAG, L-BIX and RC-PLOT, RC-GLOB, RC-HIST, RC-COLL, RC-DRAW (G3) |
| D-4 | plot ledger | atlas 18 §7.3 item 10: ≤ 35 plot counts | 22 declared in the release (14 plots + 8 `alertcondition`s; 33 before R-106); ≤ 64 counts at every step, transient cap 42 (31 through S11); 0 transient at S20 (ARCH §20.2 R-106 item 10; AC-8 as amended by VP DEV-56; BUILD_PLAN S20) |
| D-5 | start-point rule | OT T5 / PENG-10 strict reading (every disagreement gone within 2·H) | strict for unattributed disagreements; pre-start (P) and warm-up (W) causes attributed, capped at 2% (R-67, R-68, R-103); Draw Score by ring class (R-94) |
| D-6 | learned state | atlas 18 F19: decayed learners with λ | block ring over `W_cal` (ARCH §10.4, A-7) |
| D-7 | L-WORDS switch-on | BUILD_PLAN S0 card: S17; the `lint_apex.sh` header: S15 | BUILD_PLAN S16 card under R-106 item 3 (R-52's S15 binds nothing now) |
| D-8 | "PoT" display | v2 printed PoT as a percentage | "Draw Score n (rank)" unless the calibration gate is ON for that chart (A-16, AC-11) |

---

## 6. Red-team notes

1. **The offline evidence is one emulator deep.** Every runtime result in this document comes from PineTS 0.13.1, which has 13 registered divergences and three more found during the build. A result that touches a registered construct is evidence about PineTS unless the reference implementation agrees.
2. **"G5 PASS" is not "no repaint".** The prefix test proves that confirmed values do not depend on later bars. It says nothing about commit-vs-reload divergence (C7 cannot see it [E13 §7]), about developing HTF values on a live bar (OT §5 R-12), or about Bar Replay.
3. **The lints are heuristics.** The R10 passes found lint false negatives three times (H-14, H-15, H-18). A clean lint run is a necessary condition only.
4. **The file is about 50% larger than planned.** BUILD_PLAN §3 expected 3,600-4,000 lines at S20; S11 is already 6,184. The 1,000-variables-per-scope and 100,256-token limits are therefore real risks, and only the compile can show the token count. The S20 size report estimates the variable count per scope.
5. **A dated user decision changes the build after S11.** Under R-106 and VP DEV-56, markers, marker alerts and trade-risk displays are not built, and their assertions (X-RARE, X-PERM, X-SCEN, X-CONF, X-REGIME, X-NEUTRAL; AC-9, AC-10, AC-14) are out of scope: never run and never counted as passed. A reader must take them neither as still required nor as passed.

---

## 7. Open questions

| # | Question | Why it matters | How to settle |
|---|---|---|---|
| Q1 | Does the S11-or-later file compile in TradingView, and with which warnings? | Partly settled 2026-12-17: S0-S11 compiled with 0 errors and 0 warnings at checkpoint 1 (COMPILE_FEEDBACK, `d310497`); S12 and later have not been compiled, and the validator misses type errors | User compile, checkpoint 2 (after S16 under R-106 item 3) or earlier; record in COMPILE_FEEDBACK |
| Q2 | Do the S12-S20 builds meet R-106's budgets (22 declared plot counts, transient ≤ 42, about 76 lines / 41 boxes / 54 labels / 2 polylines worst case)? | R-106 item 10 gives code counts, not measurements | the S16 and S20 gates (RC-PLOT, T10) and the user's Profiler run (P6-R1) |
| Q3 | Total execution time per plan on 20k-40k-bar charts | Undocumented (F20); ARCH §23.1 risk R-1 | User Profiler run (P6-R1, test 54) |
| Q4 | Does `time_close(tf, session, tz)` count a close equal to the session start as inside? | Session OR-test may add a pre-session bar (F22) | One-line TradingView check (atlas 18 Q9) |
| Q5 | TradingView's `ta.pivothigh` tie rule | PineTS uses "newest equal wins" (OT §5 R-5; 2 of 6,271 bars affected) | One-line TradingView check (atlas 18 Q5) |
| Q6 | Is the 15-alerts-in-3-minutes throttle real and current? | Alert design margin | Read the support page in TradingView's help centre (second-hand only so far) |
| Q7 | Does Bar Replay Forward reproduce a fresh load? | Spec §26.1, test 57 | User checklist item 2 (VP §6.3) |
| Q8 | Does the compiled size stay under 100,256 tokens and 1,000 variables per scope? | File size (§6 note 4) | S20 size report, then the compile |

---

## 8. Check written for this document

**C34-1 · `checks/toolchain_facts.sh`** (read-only; edits nothing under `apex/APEX_TESTS/phase5/` or the `.pine` files).

Command, from the repository root:

```
bash apex/APEX_KNOWLEDGE_BASE/34_PINE_SCRIPT_V6/checks/toolchain_facts.sh
```

Result of the run on 2026-12-16 at 22:17 UTC (the live file is being edited by the build workflow, so item 4 is a reading at that time):
- lint schedule as in §2.6 and §2.3: L-PCT, L-LBI, L-TIME from S3; L-REQ from S4; L-BIX from S9; L-WORDS from S15 (the header's `on=15` predates R-106; with S13-S15 removed, the first step that blocks it is S16); L-TAG from S17;
- expected counts on the bad controls as in §2.7 E;
- `lint_selftest.sh`: **LINT SELF-TEST: PASS**;
- snapshots S0-S11; `APEX_ULTIMATE.pine` 6,184 lines, SHA-256 `3f8d214db6c133ee…`, `//@version=6`;
- raw text counts (comments stripped): 7 `request.security(`, 1 `request.security_lower_tf(`, 7 `barmerge.lookahead_on`, 0 `barmerge.lookahead_off`, 0 `varip`, 0 `last_bar_index`, 31 `plot(` calls whose title starts with "PARITY", the same as the gate's statement-level count at S11 (31 of 31 transient). The live file then still had the S11 hash (`f31e003`). The first version of the script printed 27, because its pattern missed the 4 calls whose first argument contains ")"; the verifier fixed the pattern on 2026-12-17 and re-ran it (31).

**C34-2 · `checks/pine_docs_mirror_check.py`** with `checks/pine_docs_mirror_manifest.txt` (added by the CR-7 durability pass on 2026-12-17; synthesis X14). Atlas 18, agent 09 and several KB documents cite the Pine v6 manual by `path:line` in two third-party markdown mirrors that sat in the session scratchpad. The manifest records the snapshot that was read: `github.com/jabez4jc/pinescriptv6` at commit `9f3fc6065b737a90da7ecb63b0653af91aa15988` (2026-11-10, 134 files) and `github.com/mmmy/pine-script-doc-v6` at commit `57c7376cdf6dfcb691a7e233caf20acdf9fb2e23` (2025-10-16, 62 files), with the git blob SHA-1 of every file. The script checks any copy against it. The mirror text is TradingView's documentation and is not copied into the repository.

Command, from the folder: `python3 -I pine_docs_mirror_check.py J_DIR M_DIR`. Result (`checks/pine_docs_mirror_check.out.txt`, 2026-12-17):
- the scratchpad copies match all 134 + 62 files;
- the mmmy repository is unchanged at its public HEAD (62 of 62), so a clone at that commit regenerates the snapshot;
- the jabez repository was re-created on 2026-12-10 as one commit (`3998987`), so the cited commit can no longer be fetched; a fresh clone matches 118 of 134 files. Among the citations into the 16 changed files, four spots differ (manifest header): `writing_scripts/limitations.md:348` now reads "up to 1,200 variables in each scope" where the snapshot, agent 09 and Q8 above say 1,000 (not checked against TradingView's own page; 1,000 is the stricter figure); a wording edit at `concepts/repainting.md:15`; and insertions that move `release_notes.md:127-129` to 139-141 and `reference/core.md:248-313` to 258-323.

---

## 9. Sources

**[DOC] Official platform documentation** (all through atlas 18, which cites the docs mirror by path and line; not re-opened for this document; the mirror snapshot is identified in `checks/pine_docs_mirror_manifest.txt`, C34-2):
- Pine Script v6 User Manual and Reference Manual: execution model, bar states, `request.*`, limitations, alerts, inputs, drawings, profiling (atlas 18 F1-F24, §9).

**[PROJ] Project results:**
- `apex/MARKET_KNOWLEDGE_BASE/18_pine_v6_implementation.md` (atlas 18, with its R10 review).
- `apex/research/experiments/E14_pine_prototypes.md`; prototypes `apex/research/prototypes/P1…P6`.
- `apex/research/experiments/E13_stress_suite.md`; `apex/research/experiments/E8_session_time.md`; `apex/research/experiments/E12_tradeability.md`.
- `apex/research/OFFLINE_TOOLCHAIN.md` (§1-§8, register §5, defects §4.5, tests §7.1).
- `apex/APEX_TESTS/phase5/STEP_LOG.md` (S0 decisions and review; S4-S8 harness findings; S9 and S10 writer notes; S11 gate and notes), `COMPILE_FEEDBACK.md`, `lint_apex.sh`, `lint_selftest.sh`, `reality_apex.mjs`, `step_gate.sh`.
- `apex/APEX_ARCHITECTURE.md` §5, §7.3, §10.4, §16, §20, §23.1; `36_APEX_ARCHITECTURE/BUILD_PLAN.md`; `33_VALIDATION/VALIDATION_PLAN.md`.
- `dev-notes/study/pine_eng.final.md` (§1, §2.2, PENG-1…PENG-12).

**[EDU], [PH], [PRE]:** none used.

**Unverified:** the alert throttle figure (§2.5 B). The 1-hour ban after three compile-time warnings (§2.8 I) is now [DOC] (limitations.md:21).
