# 09 Pine Script v6 engineering: execution model, higher- and lower-timeframe requests, repaint, drawing objects, budgets and the offline toolchain, agent synthesis

- **Role:** Agent 9, Pine Script Architect (spec ∞ Part XXII §30: "Research official Pine Script v6 documentation,
  execution model, MTF behavior, drawing objects, performance and language constraints").
- **Phase:** 3b. **Date:** 2026-12-16.
- **Status:** knowledge document. The architecture (`apex/APEX_ARCHITECTURE.md`, "ARCH") governs the engine, and its
  §20.2 rulings supersede its earlier text. This document changes no rule. Where it reads a source differently, the
  difference is stated in §17 "Disagreements", with the reading that governs.
- **User decision R-106 (2026-12-16).** The user removed BUY/SELL completely and made "DOL only" the chart default.
  That removes the signal state machine, the marker ledgers, the placebo, the verdict, trade risk (stop, CRR, costs)
  and the marker alerts. Extras stay available but are OFF by default.
  - This document was drafted against ARCH at `f31e003`, before the ruling existed, from the decision as recorded in
    `dev-notes/HANDOFF.md` and in the build workflow's scope note (`dev-notes/workflows/apex-p5-build.js`,
    `SCOPE_NOTE`, commit `cf88e70`). Its Pine consequences were marked as readings (L4).
  - The ARCH §20.2 R-106 ruling was committed during the writing (commit `470a17d`). Every reading was then checked
    against it, and the ruling governs. It confirms the plot reading (14 data-window plots + 8 `alertcondition`s =
    22 of 64; transient cap 42), the drawing reading (≈ 76 lines / 41 boxes / 54 labels / 2 polylines; this document's
    first count of 39 boxes and 55 labels missed the 2 target boxes and the status label) and the alert reading
    (classes 8-15). It also moves S14's T5 milestone to S16, cuts the inputs to ≈ 66 and the per-bar work to ≈ 5.7 k
    operations [ARCH §20.2 R-106 items 3, 6, 10; PE1 A2, A3, A5].
  - It keeps the DOL target on non-standard charts with a warning, so the guard question (D9, decision 10) stays a
    stated disagreement.
- **Scope:**
  - the Pine v6 execution model (bars, bar states, rollback, state persistence);
  - the type, qualifier, `na` and scope rules that decide whether a correct algorithm compiles;
  - history buffers and coordinates;
  - higher-timeframe (HTF) requests without repaint, the request budget, and lower-timeframe (LTF) data;
  - the repaint taxonomy, with reload and start-point parity;
  - drawing objects, plots, the data window and alerts;
  - compile, size, scope and execution-time budgets;
  - inputs; instrument, session and time-zone engineering; non-standard charts;
  - the offline toolchain and the Phase 5 gates that enforce all of the above, and what they cannot prove.

**How this relates to the other documents.** The detail lives elsewhere; this document cites it and does not repeat it:
- **Atlas 18** (`apex/MARKET_KNOWLEDGE_BASE/18_pine_v6_implementation.md`, features F1-F24 plus the R10 review) is the
  primary source. The atlas is frozen and is cited by feature, e.g. [atlas 18 F11].
- **KB 34** (`34_PINE_SCRIPT_V6/`) held only an empty `checks/` folder when this research started, so atlas 18 is
  cited directly. `PINE_SCRIPT_V6.md` was written in parallel and committed in `470a17d`. A spot check of its limits
  (40/64 calls, 127 elements, 244 bars, 64 plots, 100,256 tokens, 1,000 variables per scope) and of its APEX counts
  (8 calls, 60 elements, a 6,184-line file) found no difference from this document.
- **OFFLINE_TOOLCHAIN.md** (`apex/research/`, "OT") is the toolchain characterisation: validator, APX lints, PineTS
  probe matrix, the repaint harness and its controls, the parity register R-1…R-13, and harness defects H-1…H-20.
- **E14** (`apex/research/experiments/E14_pine_prototypes.md`) holds six Pine prototypes, P1-P6, with their R10
  review. **E11** gives the HTF leak sizes, **E13** the stress suite and the limits of tick replay, and **E8** session
  exactness.
- **ARCH** §2 (principles), §4 (engine order), §5 (file layout), §13.5-§13.6 (object lifecycle, data window), §14
  (alerts), §15 (repaint rules), §16 (budgets) and its RT_pine review.
- **VALIDATION_PLAN** (`33_VALIDATION/VALIDATION_PLAN.md`, "VP"): VP-C/VP-R tests, Pine tests 53-60, the in-platform
  checklist §6.3, and the deviations DEV-n.
- **The Phase 5 gate tooling**, read only and never edited here: `apex/APEX_TESTS/phase5/step_gate.sh` (G1-G6),
  `lint_apex.sh` (the L-* lints), `reality_apex.mjs` (the RC-* checks), `STEP_LOG.md` ("SL") and
  `COMPILE_FEEDBACK.md` ("CF").
- **The official Pine Script v6 manual**, through the local mirror at `$SP/docsrc/jabez4jc_pinescriptv6/` ("[J]").
  - The mirror is a clone of `github.com/jabez4jc/pinescriptv6` at commit `9f3fc6065b73` (2026-11-10).
    `34_PINE_SCRIPT_V6/checks/pine_docs_mirror_manifest.txt` records the hash of every file and what the public
    repository has changed since: it was re-created on 2026-12-10, and four cited spots moved or changed (CR-7,
    2026-12-17; KB34 C34-2).
  - The mirror is current to the October 2026 release notes [atlas 18 header].
  - The limits page, the request reference, the execution-model page and the HTF example were re-opened for this
    document. The lines are listed in §19.

**This document adds four things that only a cross-cutting role can give:**
1. **One enforcement map** (§14, table 14.3). It sends every Pine rule the engine depends on to the layer that enforces
   it: the static gate, an offline runtime test, an in-platform user check, or nothing. Most rules have a static check.
   Most of the platform limits have none offline.
2. **Check [PE1]** (§15). It recomputes the budget arithmetic the sources quote, and inventories the committed build
   file at `f31e003` (the S11 state). Every count matches the architecture's plan. The file is 6,184 lines against
   ARCH's estimate of 3,600-4,000, and that matters for the compiled-size risk.
3. **The Pine consequences of R-106** (now ARCH §20.2 R-106, which confirms this document's readings).
   - Plot counts are freed: 22 of 64 by design, with a transient cap of 42.
   - The drawing worst case falls to ≈ 76 lines / 41 boxes / 54 labels / 2 polylines.
   - Alert classes 1-7 are removed; 8 `alertcondition`s remain.
   - The non-standard-chart guard now hides only the path and cone; the DOL target still runs on synthetic OHLC. This
     document proposes hiding it too (§13, D9).
4. **One new gap.** By the platform's documented default, R7's intrabar coverage is anchored at the end of the
   dataset. Neither the `calc_bars_count` ban nor the offline harness covers that (§7, D8, U3).

---

## Conventions

| Item | Meaning here |
|---|---|
| Evidence level **L1-L5** | Spec ∞ §1.3 defines the levels for market information. For platform and engineering claims this document uses the analogue below; the mapping is this document's own convention (D1). **L1**: a platform rule stated in the official manual, or a value directly observed in a recorded run log or in source code. **L2**: a measured quantity derived from runs or data (rates, counts, timings). **L3**: an objectively defined rule, lint or test criterion (mechanical pass/fail). **L4**: an engineering interpretation, a design reading, or arithmetic under a stated model. **L5**: a hypothesis, such as undocumented TradingView behaviour or a help-page claim nobody in the project opened. L5 is never stated as fact |
| Basis markers | [doc] official manual; [ran] run recorded in a project file; [ran here] run for this document (§15); [src] read from source code; [desk] reasoning only; [2nd] second-hand (via a study report's search summary). **NOT RUN** marks what no one in the project has executed |
| Source class (§19) | [DOC] official documentation; [PR] peer-reviewed; [EDU] educational; [PH] practitioner hypothesis; plus internal project evidence (experiments, toolchain runs) |
| Tags | [atlas 18 F11] atlas feature; [atlas 18 §7.2 Q3] its checklist item; [J limitations.md:206] docs mirror line; [OT §4.4b] toolchain section; [OT R-12] parity-register entry; [OT H-17] harness defect; [OT T5] pre-registered harness test; [E14 P6] prototype; [E14 R10.3] its review; [E11 L] question row; [E13 R10.3]; [ARCH §15 r2] repaint rule 2; [ARCH R-29] ruling in ARCH §20.2; [ARCH RT_pine P-7]; [VP VP-R2]; [VP DEV-52]; [SL S11 #17] STEP_LOG S11 writer-notes item 17; [CF cp1] COMPILE_FEEDBACK checkpoint 1; **[PE1 A2]** this document's check, part and item |
| Names | R1-R8 are the eight request calls of ARCH §16.1. E0-E17 are the confirmed-bar engine steps and V1-V5 the last-bar views (ARCH §4). M01-M26 are the modules (ARCH §3.1). "PineTS" is the offline runtime `pinets` 0.13.1, and "the validator" is `pinescript-v6-validator` 0.4.3 |

---

## 0. Executive summary

| # | What is established | Evidence level | What the engine does with it |
|---|---|---|---|
| 1 | **Execution model.** A script runs once per historical bar and once per realtime update. After each unconfirmed update, `var` state rolls back to the last commit; `varip` does not. Only state computed under `barstate.isconfirmed` "will reproduce on historical bars" [atlas 18 F6, F18; J execution_model.md, bar_states.md]. | L1 [doc] | One engine block, `if barstate.isconfirmed and dataOK`, running E0-E17. Live values are suffixed `…Live`, never written to `var` and never alerted [ARCH §4, §15 r1, r8]. At `f31e003`: `varip` 0; `isrealtime`/`timenow` only in the display-only delayed-feed helper [PE1 B4] |
| 2 | **HTF reads without repaint.** `expr[1]` inside the request plus `barmerge.lookahead_on` is "the only recommended method" [J other_timeframes_and_data.md:426]. A leaked daily read inflates a no-edge win rate from 49.6% to 59.5% (6 CME futures 1H, about 33k signals) [atlas 18 F11]. In E11, leaked HTF candle direction inflates accuracy by +4.8 to +18.5 pp and flips two pre-registered conclusions [E11 L]. | L1 rule; L2 cost | R1-R6 and R8 are `[1]`-shifted with `lookahead_on` through `f_tfSafe`, with a validity flag per row [ARCH §15 r2, §16.1]. At `f31e003`, all 7 `request.security` sites use `lookahead_on` and none uses `lookahead_off` [PE1 B3, B4] |
| 3 | **HTF period boundaries.** In PineTS, `timeframe.change("240")` disagreed with the requested 240 bars on 1,693 of 1,699 checks. Detection from the request's own `time[1]` disagreed on 0 of 1,634. TradingView's 240 anchor for CME is unverified [E14 P6; OT R-13 (c)]. | L2 (PineTS) | New periods come from `time[1]` in the tuple, never from `timeframe.change(tf)` [ARCH §15 r3]. `timeframe.change(` at `f31e003`: 0 [PE1 B4] |
| 4 | **History buffers.** Each buffer is sized from references made during the first 244 bars and is never resized on realtime bars, where an overrun raises RE10143. The limits are 5,000 bars for most series and 10,000 for OHLC and `time` [J execution_model.md:714-718; J limitations.md:373]. | L1 [doc] | `max_bars_back = 500` globally, plus `max_bars_back(time, 5000)`. Every past x-coordinate goes through `f_x = max(x, bar_index − 4999)` [ARCH §5, §13.5; PE1 B2] |
| 5 | **Request budget.** 40 unique `request.*` calls (64 on the top plan) and 127 tuple elements in total [J limitations.md:206, 275]. | L1 [doc] | 8 calls, 60 elements. Headroom: 32 calls, 67 elements [ARCH §16.1; PE1 A1]. At `f31e003`: 8 sites (7 `security` + 1 `security_lower_tf`) [PE1 B3] |
| 6 | **LTF data.** `request.security_lower_tf` returns one array per chart bar, empty where no intrabars exist. Without `calc_bars_count`, the number of intrabars retrieved equals the number of chart bars available. The plan caps are 100K, 125K and 200K intrabars [J limitations.md:261-271; J request.md:300]. | L1 [doc] | R7 is used only for session exactness on bars that straddle a session boundary [ARCH §15 r7]. **New:** on a 1H chart R7 has 2 intrabars per bar (30m), so by the documented default only about the most recent half of the chart is covered, and that boundary moves with the end of the dataset (§7 H, D8) |
| 7 | **Drawings.** At most 500 lines, boxes and labels, 100 polylines (10,000 points each, no setters) and 9 tables; the default is about 50. The oldest object is garbage-collected beyond the limit. `xloc.bar_index` reaches ≤ 500 bars into the future and ≤ 10,000 into the past [atlas 18 F15, F16; J limitations.md:135, 200, 377]. | L1 [doc] | Declared 500/500/500/10. Script caps 400 (80%). Worst case ≈127 lines, ≈39 boxes, ≈156 labels [ARCH §16.3; PE1 A3]. Under R-106: ≈76 lines, 41 boxes, 54 labels, 2 polylines [ARCH §16.3 as amended; PE1 A3] |
| 8 | **Plots.** 64 plot counts. `alertcondition` counts 1. A series colour adds a count. A plot counts even when its display is off [J limitations.md:35-56; ARCH §16.2]. | L1 [doc] | Design: 18 data-window plots + 15 `alertcondition`s = 33, so ≤ 31 transient parity plots. **Measured at S11: 48 of 64, transient 31 of 31** [SL S11 #17; PE1 B5]. Under R-106 the design falls to 14 + 8 = 22 counts, with a transient cap of 42 [ARCH R-106 item 10; PE1 A2] |
| 9 | **Alerts.** `alert()` with `alert.freq_once_per_bar_close` fires on confirmed bars. `alertcondition()` is guarded only by the script's own gate: an ungated control fired 10 intrabar events and duplicated 3 bars in PineTS [E14 finding 2]. Alerts run on a server-side "mirror image" with the inputs fixed at creation [atlas 18 F17]. The "15 alerts in 3 minutes" throttle is second-hand [atlas 18 F17]. | L1; L2; throttle L5 | One bundled `alert()` per confirmed bar, flags from the confirmed block, a `var` dedupe key per class [ARCH §14]. R-106 removes classes 1-7 (BUY/SELL and the scenario classes) and keeps classes 8-15 as 8 `alertcondition`s [ARCH R-106 item 6] |
| 10 | **Reload and start-point parity.** A window anchored at `last_bar_index` made v2 repaint on reload: 186-779 past DOL Price bars changed [OT §4.4b]. Start-point parity (PENG-10) failed for v2 [OT §4.4c]. | L2 [ran] | No `last_bar_index`/`calc_bars_count` in state (principle 4, L-LBI). Bounded rings. τ-keyed strides. T5 at the milestones S9/S16/S20 (R-106 moved S14's to S16) with attribution rules R-67/R-68 [ARCH §2, §15 r4, r12-r13, R-106 item 3; VP DEV-50, DEV-52]. At `f31e003` both counts are 0 [PE1 B4] |
| 11 | **Compile and size.** ≤ 100,256 IL tokens; ≤ 1,000 variables per scope; a two-minute compile limit, where three consecutive warnings trigger a one-hour ban; ≤ 5 MB per compile request [J limitations.md:21, 314, 348, 354]. | L1 [doc] | One `var` state object per module, so locals stay out of the global scope [ARCH §5, §16.5]. **The file has 6,184 lines (4,440 with code) at S11, against the 3,600-4,000 estimate for the whole build** [PE1 B1]. Token count unknown; no TradingView compile yet [CF cp1] |
| 12 | **Execution time.** 500 ms per loop per bar [J limitations.md:29]. The total time budget "varies with account types" and has no documented number [J limitations.md:25; atlas 18 F20]. ARCH estimated ≈7k operations per average bar and 13-15k on the worst bar, so ≈3·10⁸ at 40k bars, its top engineering risk; after R-106, ≈5.7k and ≈10-12k, so ≈2.3·10⁸ [ARCH §16.4 as amended; PE1 A5]. | L1 loop; L4 estimate | Mitigation ladder (stride, cadence, slot width, anchors, gate cadence, fixed-date start), never `last_bar_index` gating [ARCH §16.6]. Profiler check P6-R1 is user-run, NOT RUN |
| 13 | **Language and scope.** History-dependent calls in a conditional position break their own history (lazy `and`/`or`, CW10003). Functions cannot reassign globals or parameters. There are no forward references. In v6, int ÷ int is fractional and bool is never `na` [atlas 18 F2, F3, F9, F10]. | L1 [doc] | Phase A computes every history-dependent call globally on every bar. RC-GLOB and RC-HIST and APX1/APX2 enforce this; all pass at S11 [ARCH §4.1; SL S11 G1/G3] |
| 14 | **The offline toolchain** can show that the script runs, that modules equal independent references, that there is no repaint at the tested cuts, start-point sensitivity, and a live approximation. It **cannot** prove the TradingView compile, Bar Replay, true realtime ticks, server-side alerts, plan limits or the visuals [OT §6]. The static layer is weak: the validator missed an undeclared identifier and a type error [E14 finding 5]. | L2/L3 | Every step runs G1-G6 [step_gate.sh]. Phase 6 runs T1-T10 [OT §7.1]. The user runs the in-platform checklist [VP §6.3]. Checkpoint 1 (after S9): the user has **not tested** it yet [CF cp1] |

**Cross-cutting reading** (an L4 synthesis of the rows above):
- **A. Determinism is the product.** Every rule in rows 1-4 and 10 says the same thing. The engine must be a fold over
  confirmed bars that depends on nothing but those bars and the inputs: not on the dataset end, the start point, the
  tick sequence or wall-clock time. The architecture's principles 3-6 already state this. What the Pine layer adds is
  a list of the specific platform constructs that silently break it (table 8.1). Most of them have only a static
  check, because the offline replay cannot see a commit-versus-reload difference [E13 R10.3].
- **B. The offline toolchain sees the history, not the platform.** PineTS runs Pine semantics on closed data
  faithfully enough to prove parity and prefix stability (OT §3: 109 of 136 probe checks MATCH). Four classes of fact
  sit beyond it: compile acceptance, realtime and replay, plan-dependent limits, and the platform's own data windows
  (R7's coverage). For those the evidence is the manual (L1 [doc]) plus a user check that has not been run (§14).
- **C. The count budgets are not the binding constraint. Compiled size and time are.**
  - Requests use 8 of 40 calls, plots 48 of 64 at S11, and drawings ≤ 156 of 500 per type.
  - Compiled size and total execution time have no offline measure at all. The file already exceeds the size estimate
    made for the whole build (row 11).
  - Both are first measured at the user's compile and Profiler run.
- **D. R-106 makes the Pine engineering simpler.** It removes the largest plot and alert consumers (marker events,
  stop/CRR plots, alert classes 1-7) and the largest label pools (markers and outcome tags, 100 labels; outcome traces,
  50 lines). It also removes the one consumer of same-bar race resolution (the ledgers). The ARCH ruling keeps the
  non-standard-chart guard as a warning that hides only the path and cone, so the DOL target still runs on synthetic
  OHLC. This document proposes hiding it too (D9, decision 10).

---

## 1. Module map: who carries which Pine obligation

| Module | Pine obligations | Topic |
|---|---|---|
| M01 Data Integrity | `dataOK` gate; `stdChart = chart.is_standard`; warm-up counters; the delayed-feed display, which is the only `timenow` use | T1, T12 |
| M02 Instrument Normalisation | `ta.atr`/`ta.rma` take a *simple* int length; `syminfo.mintick`/`pointvalue`; the ATR unit family (A, Ā, `atrE`, u = √(A·Ā)) | T2, T12 |
| M03 Market Structure | pivots stamped at the confirmation bar (i + p); no negative plot offsets (APX6) | T7 |
| M12 Session Engine | `timestamp(tz, …)` session bounds (IANA zones, DST); the per-bar exactness test; reads the R7 arrays only inside the engine | T6, T12 |
| M13 Higher-Timeframe Engine | R1-R6: `[1]` + `lookahead_on`, `f_tfSafe`, validity flags, new periods from `time[1]`; global, unconditional calls | T4, T5 |
| M14 Intermarket & Events | R8 is inert by default (it requests the chart's own symbol); the event list is an `input.text_area` | T5, T11 |
| M17, M20, M21 | bounded rings; history reads `close[k]`, `atr[k]`, `g[k]` with k ≤ H ≤ 120; last-bar sorts; start-point attribution (R-67/R-68) | T3, T7, T10 |
| M24 Alert Engine | one bundled `alert()` with `freq_once_per_bar_close`; `alertcondition` at global scope with const messages | T9 |
| M25 Visual Engine | persistent `var` objects moved with setters on `barstate.islast`; polylines rebuilt only when their signature changes; caps; `f_x` | T8 |
| M26 Debug & Diagnostics | data-window exports (typed titles); Pine Logs; Profiler protocol | T9, T10 |
| Process (build and validation) | G1-G6 per step; T1-T10 in Phase 6; the in-platform checklist | T13 |

---

## 2. T1 · Execution model, bar states, rollback and state persistence

### A. Concept
A Pine indicator is a function the runtime calls once per historical bar and once per update of the realtime bar.
Its state model decides what survives each call. Repaint, alert duplication and reload differences all come from
getting that model wrong.

### B. Foundation
All of the following are L1 [doc]:
- Default declarations re-initialise on every execution. `var` initialises once and persists, but rollback reverts it
  to the last committed state after every unconfirmed update. `varip` persists across every update and is not rolled
  back. Drawing IDs cannot be `varip` [atlas 18 F6; J variable_declarations.md:975ff, 1154ff].
- `barstate.isconfirmed` is true on all historical bars and on a realtime bar's closing update. It is the only state
  that "will reproduce on historical bars". It does not work inside `request.security` [atlas 18 F18; J bar_states.md:102;
  J repainting.md:228].
- `barstate.isnew` is true on the bar's *close* on history but on its *open* in realtime [J repainting.md:228 via
  atlas 18 F18].
- Rollback has exceptions: `varip`, Pine Logs, alert logs and runtime errors [J execution_model.md:411-418 via
  atlas 18 F18].
- The `once` structure runs its block the first time its condition is true on a closed bar [atlas 18 F6; J
  release_notes.md:127-129].

### C. Mechanism
A historical bar sees only final values. A realtime bar sees a sequence of provisional values and then the final one.
Two kinds of construct produce a **commit-versus-reload difference**, where the committed realtime history differs
from what a later reload computes:
- anything that writes a provisional value into persistent state (`varip`, or a `var` written outside the confirmed
  gate);
- anything whose value differs between a committed realtime bar and the same bar recomputed on history:
  `barstate.isnew`/`isrealtime`/`ishistory`, `timenow`, `time_tradingday`, `session.isfirstbar`/`islastbar`, and
  developing HTF values [ARCH §15 r9].

### D. Mathematics
Write the engine state as s_t = F(s_{t−1}, x_t), where x_t is bar t's final OHLCV and time.
- Reload identity holds if F reads only confirmed inputs, and only inputs and data that do not depend on the dataset
  end (L4 formalisation).
- A live view L_t = G(s_{t−1}, x_t^live) is safe if and only if it is never written back into s.
- An alert is safe if its trigger is a function of (s_{t−1}, s_t) evaluated only when `barstate.isconfirmed`.

### E. Data
- **[E14 R10.3]** [ran]: an unlabelled last-bar label (P3) changed its text within one bar on 11 of 12 bars. It
  switched between "P(touch)" and "Draw Score" on 4 bars and moved 48.4% → 72.7% within one bar. The object lifecycle
  was correct; the defect was an unlabelled live preview [ARCH §15 r8].
- **[E14 P5]** [ran]: in PineTS an ungated `alertcondition` fired on unconfirmed ticks: 10 intrabar events and 3
  duplicated bars. The confirmed-gated version fired 0.
- **[OT §4.4d]** [ran]: in the v2 live approximation, 0 of 8 confirmed values mismatched. Only "DOL PoT %" moved
  intrabar, because it reads the live close.
- **[E13 R10.3]** [ran]: a planted developing HTF value declared as a signal gave 0 C7 mismatches on S47. The tick
  replay cannot see a commit-versus-reload construct.

### F. Implementation
- Three phases [ARCH §4.1-4.3]:
  - **Phase A** globals on every bar, including every history-dependent call;
  - **the engine**, one `if barstate.isconfirmed and dataOK` block with steps E0-E17;
  - **V1-V5**, views on `barstate.islast` that read only the last confirmed state.
- Live values carry the `…Live` suffix. They are never stored and never alerted. Every shown live value carries a
  visible "live · provisional" tag [ARCH §15 r8].
- At `f31e003` [PE1 B4] [src]:
  - `varip`, `barstate.isnew` and `barstate.ishistory`: 0 each.
  - `barstate.isrealtime` and `timenow`: 1 each, both on line 1508 in `f_delayedLive()`. That helper is the
    display-only delayed-feed readout, named as the only owner L-TIME allows.
  - `barstate.isconfirmed`: 11 lines, including the engine gate.

### G. Reliability
- The rules are L1 [doc].
- The PineTS measurements are L2 under PineTS semantics, and PineTS deviates in two places:
  - it reads the last bar of a closed dataset as `isrealtime = true` and `ishistory = false` [OT R-4];
  - it has no "confirmed realtime" state for HTF requests [OT R-12].
- Streaming mode also has a rollback defect for `request.security` secondary contexts: 51 of 60 live bars were wrong
  [OT R-6]. Live-approximation results that involve requests are therefore triaged, not taken at face value.

### H. Failure
1. A live value reaches state or an alert. This is invisible to the tick replay [E13 R10.3]; only the static lints
   L-TIME and L-REQ catch it.
2. Logic uses `barstate.isnew`. A legacy cooldown did this [atlas 18 F18, I2 §2.10].
3. A `varip` "touched" latch survives a bar that closed back inside the level, and is lost on reload [atlas 18 F6].
4. A live metric decides visibility. v2's `dolShown` did; it was removed [ARCH §15 r8].

### I. Validation
- T4 prefix (VP-R1): 6 cuts over the last 500 bars, 0 mismatches.
- T7 live approximation (VP-R4): 0 confirmed mismatches; confirmed-only events never on unconfirmed ticks.
- Static lints (VP-R5): L-TIME, L-REQ, APX5, APX7.
- In the platform: Bar Replay Forward over 200 bars against a fresh load (VP §6.3 item 2; red-team test 57).
  **NOT RUN.**

### J. APEX integration
- **M01:** the `dataOK` gate and the delayed-feed display.
- **All engine modules:** they run only inside the confirmed block.
- **M25:** V1-V5.
- Keep as designed. Under R-106 there is no live scenario. The only remaining live displays are the provisional DOL
  sweep alert (opt-in) and the "live · provisional" target tag.

### K. Sources
[J execution_model.md:125-480, 714-718]; [J bar_states.md:13-110]; [J repainting.md:222-228];
[J variable_declarations.md:975ff, 1154ff]; [atlas 18 F6, F18]; [ARCH §4, §15 r1, r8, r9]; [E14 P3, P5, R10.3];
[E13 R10.3]; [OT §4.4d, R-4, R-6, R-12]; [PE1 B4].

---

## 3. T2 · Types, qualifiers, `na` and scope rules

### A. Concept
Language rules decide whether a correct algorithm compiles, and whether it keeps its internal history. In a build
assembled from many specialists' formulas, they are the most common silent failure.

### B. Foundation
All of the following are L1 [doc]:
- **Qualifiers** run const < input < simple < series. A parameter accepts a weaker qualifier, never a stronger one.
  `ta.atr`, `ta.ema` and `ta.rma` take a *simple* int length; `ta.sma`, `ta.highest`, `ta.stdev` and `ta.percentrank`
  take *series* int. `indicator()` arguments are const, and so is `max_bars_back(num)` [atlas 18 F1; J type_system.md:17-52;
  J ta.md:229, 650, 1333].
- **`na`.**
  - bool is never `na`.
  - Comparisons with `na` are false.
  - `na` propagates through arithmetic.
  - `math.max` cannot compare `na`.
  - v6 removed implicit int/float → bool casts [atlas 18 F2; J type_system.md:431, 907, 914, 931;
    J to_pine_version_6.md:15-16].
- **Lazy `and`/`or`** (v6). A history-dependent call on the right-hand side is skipped on some bars and corrupts its
  own history. CW10003 warns about any history-dependent call in a conditional structure, loop, ternary or
  `and`/`or` [atlas 18 F3; J to_pine_version_6.md:777-830; J CW10003.md].
- **Functions.**
  - A function body cannot reassign globals or its own parameters with `:=`.
  - Function definitions cannot be nested, and recursion is not allowed.
  - Some built-ins are global-only, for example `alertcondition` and `plot` [atlas 18 F9].
- **Declaration order.** There are no forward references. In v6, int ÷ int gives a fractional result
  [atlas 18 F10, F13; J to_pine_version_6.md:330-358].

### C. Mechanism
- A `ta.*` call keeps its own internal series. Skipping it on some bars, whether by laziness, a branch or a loop,
  breaks that series.
- A qualifier violation (a series length into a simple parameter) is a compile error. The offline layer does not
  catch it reliably (H).

### D. Mathematics
- The data-quality weight pattern: a feature contributes c = (q == 1 ? w·f(x) : 0), not q·w·f(x). With x = `na`, the
  product q·w·f(x) is `na`, and the `na` propagates into every sum [atlas 18 F2].
- Three-valued states (−1/0/+1) need an int plus a separate known-flag, because a bool cannot be `na`.

### E. Data
- **[E14 finding 5]** [ran]: the validator passed an undeclared identifier (`bar_indexx`) and a type error. PineTS
  reported a transpile error for the undeclared identifier [E14 B.2].
- **[OT R-8]** [ran]: PineTS accepts three kinds of invalid code: a global reassigned in a function, `plot()` in a local
  scope, and a one-argument `matrix.sum`.
- **[E14 E.4]** [desk]: the compile-risk review (docs-checked, not compiled) found no construct in P1-P6 documented to
  fail compilation. int/int division is fractional in v6. The possible CW10003 warning for `time()` inside a loop is low
  risk because the official docs use the same pattern [E14 E.4, R10.2 item 6]. Nothing was compiled.

### F. Implementation
- **Phase A** puts every history-dependent call at global scope, unconditionally [ARCH §4.1].
- **Module scalars** are fields of one `var` state object per module, mutated by field assignment, which is allowed
  in functions [ARCH §5; RT_pine P-7].
- **Enforcement:**
  - APX1 is global reassignment and APX2 a lazy-operand stateful call [OT §2.2];
  - RC-GLOB catches reassignment of non-local variables and parameters inside function bodies;
  - RC-HIST catches history calls in conditional positions [reality_apex.mjs header].
- **S11 gate** [SL S11 G1, G3]: validator 0 errors / 0 warnings; APX 0 errors / 0 warnings / 6 info; RC-GLOB 0;
  RC-HIST 0.

### G. Reliability
- The rules are L1.
- The lints are L3 heuristics on lexed source, with stated false negatives: no type or qualifier resolution
  [lint_apex.sh and reality_apex.mjs "Limits" lines].
- **No qualifier check exists offline beyond the validator's partial signature table** [atlas 18 F1 "Proxy
  limitations"].

### H. Failure
- An adaptive length is passed to `ta.atr`/`ta.ema`: a compile error.
- A v5 idiom `x ? 1 : na` is used as a bool: a compile error in v6.
- `nz()` turns a missing value into a normal score. Spec §13.2 forbids this.
- An unguarded `0 .. size − 1` loop on an empty array counts *down* through −1 and fails at runtime [atlas 18 F8].

### I. Validation
- G1 (validator plus APX) and G3 (RC-GLOB, RC-HIST) on every step.
- A TradingView compile for qualifier and type errors: **NOT RUN** [CF cp1].

### J. APEX integration
- Every module is affected.
- M02 fixes ATR lengths as simple ints, because adaptive ATR lengths are impossible without a hand-written recursion
  [atlas 18 F1].
- The Feature Registry (M15) carries the data-quality weight `dq` per feature [ARCH §3.1 row 15].

### K. Sources
[atlas 18 F1, F2, F3, F8, F9, F10]; [J type_system.md:17-60, 420-440, 873-970]; [J to_pine_version_6.md:15-16,
330-391, 777-830]; [J CW10003.md]; [E14 finding 5, E.4]; [OT §2.2, R-8]; [SL S11 G1, G3].

---

## 4. T3 · History buffers, `max_bars_back` and drawing coordinates

### A. Concept
Every series keeps a history buffer whose size the runtime fixes while loading the history. A reference beyond that
buffer fails on realtime bars, and may also restart the whole calculation on historical bars.

### B. Foundation
All of the following are L1 [doc]:
- The runtime sizes each buffer from the references made during the dataset's first **244 bars**.
- If a later historical bar exceeds a buffer, the runtime restarts the calculation with a larger one.
- On realtime bars the buffer is never resized, and an overrun raises RE10143 [J execution_model.md:712-718].
- The limits are 5,000 bars for most series and 10,000 for `open`, `high`, `low`, `close` and `time`
  [J limitations.md:373].
- `max_bars_back(var, num)` takes a const `num` ≤ 5000 [atlas 18 F7; J core.md:248-313].
- `xloc.bar_index` drawings reach at most 500 bars into the future and 10,000 into the past [J limitations.md:377;
  atlas 18 F16].

### C. Mechanism
- A reference first made late creates a restart risk on history and an RE10143 risk in realtime: an anchor deep in
  history, or a reference made only on the last bar. Rendering on the last bar does exactly that when it reaches back
  to an old anchor.

### D. Mathematics
- **Restart cost** [atlas 18 F7, R10 arithmetic]: the Profiler demo executed 162,560 times on 20,320 bars, 8.00×
  restarts [PE1 A5].
- **Coordinates** [ARCH §13.5; PE1 A4]:
  - future x ≤ x0 + H + 20 ≤ x0 + 140, or ≤ x0 + 150 with the collision shift, all below 500;
  - past x is clamped to bar_index − 4999 inside the 5,000-bar `time` buffer, and therefore also inside the
    10,000-bar `xloc` limit;
  - without the clamp, a 24/7 1m week (10,080 bars) or a CME 1m month (≈28,980 bars; ARCH: ≈30,000) would break both
    limits.

### E. Data
- No restart count has been measured on the APEX file. V-F7 (the Profiler execution count equals the bar count) is
  user-run and **NOT RUN** [atlas 18 F7].
- PineTS has no buffer limit: it is a proxy only [atlas 18 §2 "proxy"].

### F. Implementation
- `indicator(… max_bars_back = 500 …)` and `max_bars_back(time, 5000)` are at lines 150 and 156 of `f31e003`
  [PE1 B2, B4].
- History reads of engine series are bounded by H ≤ 120 (cone `close[k]`, `atr[k]`, `g[k]`) and by fixed windows (the
  500-bar percentile, the 100-bar ATR).
- Every past x goes through `f_x` [ARCH §13.5].

### G. Reliability
The limits are L1. That the current settings avoid restarts and RE10143 is L4, an unmeasured reading.

### H. Failure
- A late first reference beyond 500 bars on a series other than `time` gives a restart on history or RE10143 in
  realtime.
- An anchor older than the `time` buffer raises RE10143 in realtime [atlas 18 F16].
- The global `max_bars_back = 500` enlarges *every* buffer, which costs memory. The atlas would remove it unless
  restarts occur [atlas 18 F7; D6].

### I. Validation
- RC-DRAW (drawing x inside the documented limits) runs in G3 [reality_apex.mjs].
- Pine test 54 (maximum practical window) is PARTIAL: the PineTS time per bar is a relative proxy, and the plan depth
  and time limit are **NOT RUN** [VP §4.8].
- The Profiler execution count on four reference charts: **NOT RUN** (P6-R1).

### J. APEX integration
- **M25** owns the coordinates.
- **M20** owns the deepest engine history reads (k ≤ H).
- **M01** owns the integrity ring, which holds at most `INTEG_RING − 1` bars back.

### K. Sources
[J execution_model.md:634-777]; [J limitations.md:371-381]; [J core.md:248-313]; [J RE10143.md]; [atlas 18 F7,
F16]; [ARCH §5, §13.5]; [PE1 A4, A5, B2].

---

## 5. T4 · Higher-timeframe reads without repaint

### A. Concept
An HTF value is known only after its HTF bar closes. A request that exposes it earlier leaks the future on history,
or repaints in realtime.

### B. Foundation
All of the following are L1 [doc]:
- The documented non-repainting form uses an expression that "only references past bars (e.g., `close[1]`) while using
  `barmerge.lookahead_on`" [J other_timeframes_and_data.md:1398]. The library example offsets every tuple item by one
  bar with `lookahead_on` and says: "This is the only recommended method to avoid repainting"
  [J other_timeframes_and_data.md:419-426].
- The `[1]` offset and `lookahead_on` are interdependent: "*Neither* can be removed" [J repainting.md:189].
- `lookahead_on` without the offset returns future data on history. `lookahead_off` without the offset returns the
  forming HTF bar on realtime bars and repaints after a reload [atlas 18 F11].
- A request below the chart timeframe returns a single intrabar and repaints [J repainting.md:192-200].

### C. Mechanism
- With `[1]` + `lookahead_on`, a chart bar inside HTF bar j sees HTF bar j − 1's final values, from the first chart
  bar of j onward. History and realtime agree.
- The "freshness" alternative is also documented. It reads the unshifted value on the chart bar that closes the HTF
  bar [atlas 18 F11, "validated by logic, not yet by replay"]. It is not used (D4).

### D. Mathematics
- **Knowable at:** the first chart bar of HTF bar N + 1, for HTF bar N's final values.
- `f_tfSafe(tf) = timeframe.in_seconds() > timeframe.in_seconds(tf) ? timeframe.period : tf`.
- Each request carries a validity flag. A row is used only when its timeframe is strictly above the chart's; when
  equal, the value comes from the chart's own `high[1]`/`low[1]`; when below, the source is off [ARCH §16.1].

### E. Data
- **Cost of a leak** [study pine_eng §2.2 via atlas 18 F11] [ran]: an honest daily-direction read won 49.6% (range
  47.6-51.3%) on a 1-ATR/10-bar first-touch test. The leaked read won 59.5% (58.6-60.8%): a +10 pp illusory edge on a
  no-edge signal (6 CME futures, 1H, about 33k signals). L2.
- **[E11 L]** [ran]: leaked structure rows add +0.7 to +1.9 pp. Leaked HTF candle direction adds +4.8 to +18.5 pp,
  all CIs excluding 0. A leak flips A1 (DAY −1.0 → +3.1) and A3 (SCALP −1.3 → +2.0). L2.
- **[E14 P6]** [ran]: the safe pattern matched the `[1]`-shifted aggregation on 275 daily checks with 0 mismatches
  [ARCH §15 r2]. The 240 period boundary is covered in T4 row 3 above.
- **[E14 R10.3 c]**: a prefix cut that ends on an HTF bucket boundary cannot detect that HTF's leak. Cut 6,021 closed a
  240 bucket, so the 240 prefix test had only 2 effective cuts. Gates must place at least 2 cuts strictly inside a
  bucket of every requested HTF [ARCH §15 tests].

### F. Implementation
R1-R6 and R8, as `request.security(syminfo.tickerid, f_tfSafe(tf), <[1]-shifted pack>, lookahead = barmerge.lookahead_on)`
in §08, at global scope [ARCH §16.1].
- **At `f31e003`** [PE1 B3, B4]: 7 `request.security` sites, all `lookahead_on`; 0 `lookahead_off`; 0
  `timeframe.change(`.
- **Enforced by** APX3 (HTF read without offset), APX7 (`lookahead_off`), and L-REQ (every element `[n]`-shifted;
  user-function packs listed for review) [OT §2.2; lint_apex.sh].
- **Validator S1 advice.** Its S1 message suggests "pass `lookahead=barmerge.lookahead_off` explicitly". The project
  rejects this advice, because the docs say `lookahead_off` repaints in realtime [OT §2.1].

### G. Reliability
- The mechanism is L1.
- The leak cost is L2, from one simple signal (moderate) plus E11's set.
- Realtime behaviour can only be confirmed in Bar Replay or live. **NOT RUN.**

### H. Failure
- The HTF input is set below the chart timeframe. `f_tfSafe` substitutes the chart TF; without the validity flag, R4
  on a weekly chart would label the previous week's high as PDH [ARCH §16.1].
- A user-function pack hides an unshifted element. L-REQ only lists these for review.
- Feeds race on realtime bars [J other_timeframes_and_data.md:473-500]. That is harmless for shifted values, which
  are final.

### I. Validation
- VP-R7: R1-R6 values against SUT-R's `[1]`-shifted aggregation on ≥ 275 daily checks per dataset; new-period flags
  from `time[1]`.
- T4 prefix, with HTF-aware cuts and a planted per-HTF leak control that must FAIL.
- Bar Replay check V-F11b, user step: **NOT RUN.**

### J. APEX integration
- **M13** owns R1-R6. **M14** owns R8 (OFF).
- **M03** consumes HTF pivots, **M04** HTF FVG targets, and **M12** PD/PW/PM.
- Keep as designed.

### K. Sources
[J other_timeframes_and_data.md:192-250, 419-426, 473-500, 1378-1455]; [J repainting.md:136-220]; [atlas 18 F11];
[E11 L]; [E14 P6, R10.3 c]; [ARCH §15 r2-r3, §16.1]; [OT §2.1-2.2]; [PE1 B3, B4].

---

## 6. T5 · Request budget, tuple and object requests, dynamic requests

### A. Concept
Requests are the scarcest platform resource by count. Each one loads a dataset and adds runtime and compiled size.

### B. Foundation
All of the following are L1 [doc]:
- A script may make up to 40 *unique* `request.*` calls, or 64 on the Ultimate plan. Identical calls reuse their data;
  library calls always count [J limitations.md:206, 221].
- All requests together may return at most 127 tuple elements. A UDT object carries more values through one ID
  [J limitations.md:275-306].
- A tuple may not contain other tuples [atlas 18 F4].
- The docs recommend staying "far below" 40 and merging same-context requests into one tuple [atlas 18 F12].
- v6 enables dynamic requests by default: series-string contexts and calls inside loops are allowed. A dynamic request
  cannot add a new context in realtime [J limitations.md:257 (on by default); atlas 18 F12, citing
  other_timeframes_and_data.md].

### C. Mechanism
Each unique (symbol, timeframe, expression) context costs a dataset load. Merging requests reduces runtime, memory and
compiled size.

### D. Mathematics
- **Merge demo**: 9 calls → 1 took runtime from 340.8 ms to 228.3 ms, −33.0% [atlas 18 F12; PE1 A5].
- **APEX tuple elements** [ARCH §16.1; PE1 A1]: R1 18 + R2 13 + R3 13 + R4-R7 3 each + R8 4 = 60 of 127, so 67
  elements of headroom.
- **APEX calls**: 8 of 40, or 10 with R-29's scalar fallback for R7.

### E. Data
- v2 used 6 calls and 52 elements; the live v2 file used 8 calls and ≈62 elements [atlas 18 §7.5, R10 arithmetic].
- PineTS supports tuples, `gaps_on`, `lookahead_off` and `security_lower_tf`. The R7 *tuple* form aborts PineTS 0.13.1
  on bars without intrabars, so APEX uses the object form [ARCH §16.1, §20.2 R-29].

### F. Implementation
- Every call is in §08 at global scope and runs unconditionally. ARCH avoids conditional requests because "whether an
  unexecuted conditional request loads its dataset is undocumented" [ARCH §16.1; atlas 18 §8 Q6].
- L-REQ counts calls (≤ 8) and elements (≤ 60) [lint_apex.sh].
- At `f31e003`: 8 sites, 7 `security` and 1 `security_lower_tf` [PE1 B3].

### G. Reliability
L1 for the limits. The merge benefit is L2 (one demo). That unexecuted requests cost nothing is unknown (U8).

### H. Failure
- A conditional request whose context depends on an input raises a realtime error if it was never executed on
  history (the dynamic-request rule).
- Library imports count against the budget. APEX imports none (one file, principle 1).

### I. Validation
L-REQ counts at G3; the S4 card's request inventory.

### J. APEX integration
- **M13:** R1-R6.
- **M12:** reads R7.
- **M14:** R8, inert by default; the sister-swept term is RESEARCH and is not built [ARCH §16.1].

### K. Sources
[J limitations.md:206-306]; [atlas 18 F4, F12]; [ARCH §16.1, R-29]; [OT §3]; [PE1 A1, B3].

---

## 7. T6 · Lower-timeframe data (R7)

### A. Concept
`request.security_lower_tf` exposes a chart bar's intrabars. APEX uses it for one purpose: the exact session high and
low when a chart bar straddles a session boundary.

### B. Foundation
All of the following are L1 [doc]:
- The call returns an array of the expression over every available intrabar of each chart bar, and an empty array
  where there are none [atlas 18 F13; J other_timeframes_and_data.md:1024-1098].
- **Coverage.** "If a `request.*()` call does not include a `calc_bars_count` argument, the number of requested bars is
  the same as the number of chart bars available for the symbol and timeframe." With the argument, the request
  retrieves up to that number. The plan caps are 100K (non-professional plans), 125K (Expert) and 200K (Ultimate)
  intrabars [J limitations.md:261-271; J request.md:300].
- LTF requests are "not immune to repainting": the historical and realtime feeds differ, and providers can revise
  data [J other_timeframes_and_data.md:1455-1504].

### C. Mechanism
A straddling chart bar's own high and low may include prints outside the session. Its intrabars that open inside
`[S, E)` give the exact session contribution.
- R7's timeframe `ltfTf` is the largest timeframe that divides every session boundary in use and the chart timeframe
  (30 for the :30 New York boundaries) [ARCH R-29; pine `f31e003` lines 2690-2701].
- With no intrabars, or off-grid ones, the bar is handled by the APPROX rule: it adds its own high and low only when
  it opens inside the session [pine `stepSess`, line 3189ff].

### D. Mathematics
- **Intrabars per chart bar** k = chart TF / `ltfTf`. On a 1H chart with :30 boundaries, k = 2. On 5m and 15m charts,
  k = 1, and no bar straddles a :30 boundary.
- **Coverage without `calc_bars_count`** (L4, from the documented default): N_chart intrabars, so about N_chart / k
  chart bars. On a 1H chart that is the most recent ≈ half of the chart.
- **Coverage with `calc_bars_count = 100,000`**: min(all, 100,000 / k) chart bars, which is the whole chart for any
  chart-bar count ≤ 50,000 when k = 2.
- **Same-bar ambiguity** for race resolution [atlas 18 F13, R10] [ran]: the share of chart bars whose high and low
  print inside the same intrabar is 5m/1m 3.93%, 1H/1m 0.06%, 1H/5m 0.84%, 1H/6m 1.08% and 1H/10m 2.99%. The atlas's
  sizing rule is k = ⌊cap / 2 / window⌋: 6, 5 and 3 minutes for the three caps on a 5,000-bar 1H window [PE1 A7].

### E. Data
- **The candle-colour rule** orders the high and low correctly on 88.1% (5m, n = 97,230) to 88.6% (1H) of bars,
  against 80.5-81.8% for open-proximity. R10 extended this: BTC 5m 91.0% vs 82.2%, and 6E 5m 87.8% vs 82.9%
  [atlas 18 F13]. L2.
- **PineTS** serves every intrabar its data file holds. Row 10 of the probe matrix was identical on 1,399 ES 1h bars
  [OT §3]. G4 passes `--lower NQ_5m@5` / `BTC_15m@15` for the 1h runs [step_gate.sh G4]. **No parity-register entry
  models the documented chart-bar-count default** (R-1…R-13) [OT §5].

### F. Implementation
- R7 is one call in object form, `request.security_lower_tf(syminfo.tickerid, ltfTf, R7Bar.new(high, low, time),
  ignore_invalid_timeframe = true)`. It sets no `calc_bars_count`, and its arrays are read only inside the engine
  [ARCH §15 r7, §16.1; L-REQ; PE1 B3].
- Coverage is the platform default, because L-LBI forbids `calc_bars_count` anywhere in the code [lint_apex.sh L-LBI].

### G. Reliability
- The mechanism is L1 [doc].
- The coverage consequence for APEX is L4 [desk]: unmeasured, and unmeasurable offline.

### H. Failure (new; D8)
On a 1H chart, if the default coverage holds as documented:
- straddling bars in the older ≈ half of the chart lack intrabars and are APPROX;
- recent straddling bars are EXACT;
- the EXACT/APPROX boundary moves with the dataset end, because a reload with M new bars shifts the covered window.

So the session H/L on older days, and the targets and Draw Scores derived from them, can differ between reloads and
start points. This is the reload dependence that principle 4 exists to prevent, here entering through the platform
default rather than through code. ARCH §15 r7's claim, that "the realtime and historical values agree", holds bar by
bar where intrabars exist, but does not address coverage. The offline T5/T6 tests cannot see the effect, because the
harness supplies intrabars for every bar.

### I. Validation
- **Offline:** none possible.
- **In the platform** (proposed): on a 1H chart, count the bars with `array.size(ltfBars) > 0` against `bar_index` (a
  Debug export), then compare session H/L flags between a fresh load and a reload a day later. **NOT RUN.**

### J. APEX integration
- **M12** (the session engine) reads R7. **M13** declares it.
- Same-bar race resolution is **not used**: the ledgers that needed it are removed by R-106, and ARCH §18 had already
  replaced the colour rule in the ledgers with E17 T6's stop-first rule for comparability. The colour-rule evidence
  stays in the atlas.
- Proposed (L4; ARCH ruling needed, §16 decision 9): either
  - (a) allow a const `calc_bars_count` ≥ k·N_max on R7 only (for example 100,000, the smallest cap), with an L-LBI
    exception like L-REQ's R7 exception. A constant that exceeds the need is not a window; or
  - (b) declare that 1H session levels are EXACT only on the covered part, and exclude APPROX/EXACT switches from the
    T5 strict classes with a recorded cause.

### K. Sources
[J limitations.md:255-272]; [J request.md:289-300]; [J other_timeframes_and_data.md:1024-1098, 1455-1504]; [atlas 18
F13, §7.2 Q3]; [ARCH §15 r7, §16.1, §18, R-29]; [OT §3, §5]; [step_gate.sh G4]; [PE1 A7, B3].

---

## 8. T7 · Repaint taxonomy, reload and start-point parity

### A. Concept
"Repaint" covers four different failures, each with its own test:
1. **future leak**: history uses information unavailable at the time;
2. **commit-versus-reload**: realtime-committed values differ from the same bar after a reload;
3. **reload dependence**: values depend on where the loaded dataset ends;
4. **start-point dependence**: values depend on where it begins.

### B. Foundation
- The manual treats states that cannot be reproduced on history as repainting. It also classes "strategies that
  execute on non-standard charts" as unacceptable repainting [J repainting.md:5-27, 222-225 via atlas 18 F6, F14].
- TradingView's dataset start point is chosen by the platform and depends on the plan (5k-40k bars) [atlas 18 F19,
  §6]. L1 [doc].

### C. Mechanism

**Table 8.1: constructs, by repaint class, with the engine's rule and the layer that enforces it.**

| Class | Platform constructs that cause it | ARCH rule | Enforced by |
|---|---|---|---|
| 1 Future leak | `lookahead_on` without `[1]`; negative plot offsets (back-dating); pivots stamped at the pivot bar | §15 r2, r5 | APX3, APX6, L-REQ; T4 prefix |
| 2 Commit vs reload | `varip`; `barstate.isnew/isrealtime/ishistory`; `timenow`; `time_tradingday`; `session.isfirst/islastbar`; developing HTF values; unconfirmed alerts | §15 r1, r8, r9, r10 | L-TIME, L-REQ, APX5, APX7 (static only; the tick replay cannot see these) |
| 3 Reload dependence | `last_bar_index`/`last_bar_time` windows; `calc_bars_count` (the indicator parameter); **R7's default intrabar coverage (new, §7)** | §15 r4 | L-LBI; T6 (prefix, default inputs); the R7 case is not enforced (D8) |
| 4 Start-point dependence | path-dependent learned state; counts from the first bar (`bar_index` compared with a constant); unbounded memory | §15 r12, r13; R-67, R-68 | L-BIX; T5 at S9/S16/S20 with attribution |

### D. Mathematics
- **Decayed memory** [atlas 18 F19 R10; PE1 A6]:

  | λ | W | Kish n_K | n for 5% residual | n for 1% residual |
  |---|---|---|---|---|
  | 0.99 | 100 | 199 | 299 | 459 |
  | 0.995 | 200 | 399 | 598 | 919 |
  | 0.999 | 1,000 | 1,999 | 2,995 | 4,603 |

  W = 1/(1 − λ), n_K = (1 + λ)/(1 − λ), and the residual after n shared events is λⁿ. At the calibration documents'
  probe density, λ = 0.999 needs about 4,300-6,000 bars to converge, more than a 5,000-bar Basic chart.
- **ARCH uses bounded rings instead** (R-18 Draw Score ring; calibration blocks; cone rings). A bounded ring agrees
  exactly between two start points once both have filled it from the same bars. The remaining question is which plots
  are strict and which are tail-only [VP DEV-50, DEV-52].

### E. Data
- **[OT §4.4]** [ran] on v2:
  - (a) with the calculation window covering all bars, the prefix runs were IDENTICAL;
  - (b) with the default window, 186-779 past DOL Price bars differed, and alerts on 130-406 keys;
  - (c) PENG-10 FAILED: 99.7% / 96.4% agreement on the last 1,000 bars, but DOL Score at 0%. With calibration off,
    99.9% / 99.6%, and DOL Score 98.3% / 95.3%;
  - (d) the live approximation had 0 of 8 confirmed mismatches.
- **[E14 E.3]** [ran]:
  - P4 (the hysteresis state) agreed on 95.8% / 90.2% of bars and converged after 524 bars, once the 513-bar warm-up
    had passed;
  - P5 agreed on 99.98% / 99.85%;
  - P3 counts never converge (0%) without bounded memory.
- **[SL S9-S11 gates]** [ran]: the first S9 gate failed on the milestone only. After fix A the T5 milestone with R-67
  attribution and planted controls passed at S9 ("T5 MILESTONE (R-67/R-68/R-31): PASS"). S10 needed
  the R-94 ring class [ARCH R-94; VP DEV-53].

### F. Implementation
- Principle 4: no `last_bar_index`/`calc_bars_count` in state. The only history limiter is an optional fixed-date
  engine start [ARCH §2, §15 r4].
- Strides are keyed on τ = ⌊time / tf_ms⌋, not on `bar_index` [ARCH §15 r13].
- Reload identity keys are (kind, price in ticks, `formT`) [ARCH §15 r15].
- At `f31e003`, `last_bar_index` and `calc_bars_count` appear 0 times [PE1 B4].

### G. Reliability
- Classes 1, 3 and 4 have offline tests whose controls show they can fail: 12/12 self-test assertions [OT §4.3].
- Class 2 has static checks only (L3 heuristics).
- **Coverage lesson** [OT §4.3]: 2 cuts missed a leak that 6 cuts found, so the default is now 6.

### H. Failure
- A history-dependent display that cannot converge must be declared tail-only, or it fails T5.
- A gate that pre-reads `bar_index` against a constant (L-BIX) makes values depend on the start.
- PENG-10's convergence rule has two readings, strict and episode [VP DEV-3]; DEV-3 adopted the strict reading.

### I. Validation
- VP-R1: T4.
- VP-R2: T6.
- VP-R3 = P6-S1: T5.
- VP-R5: static lints.
- Pine test 60 (chart reload) is **NOT RUN** as a UI action; its proxy is RUN [VP §4.8].

### J. APEX integration
- **Every stateful module.** The heaviest users are M17 (DS ring), M20 (cone rings) and M21 (calibration blocks).
- **R-106 removes three class-4 risks**: the marker, mirror and placebo ledgers [ARCH R-106 item 1, §6.4 as amended].

### K. Sources
[J repainting.md:5-27, 136-237]; [atlas 18 F6, F14, F19]; [OT §4.3-4.4, T4-T6]; [E14 E.3]; [ARCH §2, §15, R-67,
R-68, R-94]; [VP VP-R1-R5, DEV-3, DEV-50, DEV-52, DEV-53]; [PE1 A6, B4].

---

## 9. T8 · Drawing objects: limits, lifecycle, rendering

### A. Concept
Lines, boxes, labels, polylines and tables are objects with IDs and per-type caps. They are drawn and updated by the
script, and they are not historical series.

### B. Foundation
All of the following are L1 [doc]:
- At most 500 `line`, `box` and `label` IDs and 100 `polyline` IDs per script. The default is the last 50 of each,
  changed through `max_*_count` [J limitations.md:135; atlas 18 F15].
- At most 9 tables, one per position [J limitations.md:200].
- A polyline joins up to 10,000 points and has no setters [atlas 18 F15].
- Drawings cannot be created inside `request.*` contexts [atlas 18 F15].
- Above the cap, the oldest object is garbage-collected [atlas 18 F15].
- Setters cost about half as much as `*.new` [atlas 18 F16].

### C. Mechanism
A live object can disappear silently when a pool of short-lived objects pushes a type past its cap. That includes the
live target's own box.

### D. Mathematics
**Worst case** [ARCH §16.3; PE1 A3]:
- lines 127 = outcome traces 50 + leading targets 2 + 4 + invalidation 1 + Classic 6 + iFVG 10 + session/HTF 14 +
  candidate pool 40;
- boxes 39;
- labels 156, which includes 50 marker and 50 outcome-tag labels.

The script caps each type at 400, 80% of the declared 500. Under R-106 [ARCH §16.3 as amended; PE1 A3]: lines 76,
boxes 41 (39 plus 2 target boxes), labels 54 (the status label goes too), polylines 2.

### E. Data
- v2's worst case was about 163 boxes, 150 lines and 108 labels [atlas 18 F15].
- E14 P1 [ran]: the polyline equals the path recomputed from the full run at bar n − 1, with relative error
  ≤ 2.03e-15 at the three prefix cuts.
- At `f31e003` [PE1 B5]: `*.new` sites are line 9, box 3, label 5, polyline 2 and table 1, with declared counts
  500/500/500/10 [PE1 B2]. These are source sites, not live objects.

### F. Implementation
- **Fixed-count visuals** are `var` objects created once, moved with setters on `barstate.islast`, and hidden by
  transparency, never deleted.
- **Variable-count visuals** are owned by domain records and deleted with them.
- **Polylines** are rebuilt only when their signature changes, on `barstate.islastconfirmedhistory or
  (barstate.islast and barstate.isconfirmed)`.
- **Coordinates** always use `xloc.bar_index` [ARCH §13.5].

### G. Reliability
L1 for the limits. Object state is RUN offline. **On-screen rendering is NOT RUN** (Pine test 53 PARTIAL)
[VP §4.8].

### H. Failure
- A pool overflows and garbage collection deletes the live target's object. Script caps below 80% prevent this.
- Delete-and-recreate on every tick, as v2 did, costs about twice as much as setters [atlas 18 F16].
- A future x beyond 500 bars is rejected; a past x beyond 10,000 is rejected [§4 D].

### I. Validation
- RC-DRAW in G3; X-CAPS and OT T10 alive-object counts per type, per bar [VP §4.2, §4.8 test 53].
- The visual check is a user step: **NOT RUN.**

### J. APEX integration
- **M25** owns the pools and handles.
- **M20** draws the path and cone (2 polylines).
- **M26** draws the debug pool lines.
- R-106 [ARCH §16.3 as amended]: the marker, outcome-tag, outcome-trace, status-line and invalidation rows go. The
  DOL-only default leaves the target objects (1 line or 1 box, plus 1 persistent label with setters), which are
  fixed-count.

### K. Sources
[J limitations.md:135-200, 377-381]; [J lines_and_boxes.md:819-1260]; [atlas 18 F15, F16]; [ARCH §13.5, §16.3]; [E14
P1]; [VP §4.8]; [PE1 A3, B2, B5].

---

## 10. T9 · Plots, data window and alerts

### A. Concept
Plots are series outputs that count against a 64-unit budget. They also feed the data window and alert placeholders.
Alerts are server-side evaluations of the script.

### B. Foundation
All of the following are L1 [doc]:
- **Plot counts.** `plot`, `plotshape`, `plotchar`, `plotarrow`, `plotbar`, `plotcandle`, `alertcondition`, `bgcolor`
  and `barcolor` generate plot counts, and so does `fill` with a series colour. `hline` and the drawing `*.new`
  functions do not. One call can generate up to seven counts [J limitations.md:35-56].
- A series colour adds a count [ARCH §16.2 citing limitations.md].
- A plot counts even when its display is off [ARCH §16.2 RT_pine].
- **`alertcondition`** takes const strings and is global-only. It costs one plot count. Dynamic values come only
  through `{{plot_0}}`…`{{plot_19}}` or `{{plot("title")}}` [atlas 18 F17].
- **Alerts** run on a server-side "mirror image" of the script, with the inputs fixed at creation, and their history
  only grows after creation [atlas 18 F17; OT §6].
- Pine Logs show 10,000 historical log lines [atlas 18 F24].

### C. Mechanism
- An `alertcondition` fires whenever its condition is true on the evaluated update. Only the script's own confirmed
  gate keeps it off unconfirmed ticks [E14 finding 2].
- `alert()` with `alert.freq_once_per_bar_close` fires on the bar's close.

### D. Mathematics
- **Design budget** [ARCH §16.2; PE1 A2]: 18 + 15 = 33 of 64, so ≤ 31 transient parity plots.
- **S11 measured** [SL S11 #17; PE1 B5]: 45 `plot` sites + 3 `alertcondition`s = 48, with 31 PARITY plots, against a
  transient cap of 31/31. The headroom is 16 counts, and 0 transient.
- **R-106** [ARCH §13.6, §16.2 as amended, R-106 item 10; PE1 A2]: data-window rows 1 (state), 2 (marker event),
  11 (stop price), 12 (CRR′) and 17 (reason code) go, and a new first row `DOL side −1/0/+1 [K2·L4]` comes in: 14
  rows. Alert classes 1-7 go: 8 `alertcondition`s. The design is 22 of 64 and the transient cap is 42. This
  document's earlier reading (21-22, L4) matched.

### E. Data
- **[E14 P5]** [ran]: confirmed-gated alerts fired 0 times intrabar; the ungated control fired 10 times.
- **[OT R-7]** [ran]: in mode `realtime`, PineTS fires `alert()` and `alertcondition()` on the last bar of a closed
  dataset. TradingView fires only on realtime bars.
- **The throttle** ("more than 15 times in 3 minutes", then the alert stops) is quoted second-hand from a help page
  [atlas 18 F17]. L5 until opened.

### F. Implementation
- **One bundled `alert()` per confirmed bar** in priority order, plus `alertcondition`s at global scope with const
  messages and `{{plot("…")}}` placeholders. A `var` dedupe key per class [ARCH §14].
- **Data-window plots** use typed titles and `display.data_window` [ARCH §13.6].
- **At `f31e003`** [src]: 3 `alertcondition`s ("New DOL Target Active", "New iFVG Formed", "DOL Target Swept") and 4
  `alert()` calls. Three use `freq_once_per_bar_close`; the fourth, the opt-in provisional sweep, uses
  `alert.freq_once_per_bar`, with the message starting "PROVISIONAL" [ARCH §14 last row]. None is a marker class, which
  is consistent with R-106.

### G. Reliability
- L1 for the budget and the placeholder rules.
- The 20-plot placeholder restriction is documented only for the indexed form. Keeping titled placeholders within the
  first 20 plots is a conservative choice [atlas 18 F17 R10 note].
- PineTS does not enforce the 64-count limit (unverified) [ARCH §16.2]. RC-PLOT enforces it statically.

### H. Failure
- Bundled and individual alerts both set: they fire twice on the same bar. The user guide must say "one or the other"
  [ARCH §14].
- An alert created before a settings change keeps the old inputs [atlas 18 F17].
- A non-ASCII plot title used in a placeholder (▲/▼) may not resolve. Untested [ARCH RT_pine residual 6]; U6.

### I. Validation
- RC-PLOT in G3: always blocking, and transient plots capped at 31.
- T4/T6 with `--alerts`: alert keys and messages.
- In the platform: one live alert compared with the chart after a reload [VP §6.3 item 3]. **NOT RUN.**

### J. APEX integration
- **M24** owns alerts. **M26** owns the data-window exports.
- R-106 [ARCH §14 as amended, R-106 item 6]: classes 8-15 remain as 8 `alertcondition`s: new DOL target (ON), DOL
  target reached (ON), sweep, reclaim and accepted beyond, tier-A event ahead, data-quality warning and new iFVG (all
  OFF). The opt-in provisional sweep is an `alert()` only. Messages say "not a trade signal".

### K. Sources
[J limitations.md:33-131]; [atlas 18 F17, F24]; [ARCH §13.6, §14, §16.2, RT_pine]; [E14 P5]; [OT R-7, §6]; [SL S11
#17]; [PE1 A2, B5].

---

## 11. T10 · Compile, size, scope and execution-time budgets; the Profiler

### A. Concept
These are the limits a script meets only on TradingView. They cover compile time, compiled size, variables per scope,
loop time and total execution time.

### B. Foundation
All of the following are L1 [doc]:
- **Compile time.** Two minutes. A compile that exceeds two minutes issues a warning; after three consecutive such
  warnings, compilation is banned for one hour [J limitations.md:21].
- **Compiled size.**
  - ≤ 100,256 IL tokens after optimisation, and unused code is discarded [J limitations.md:314-318];
  - ≤ 1,000 variables per scope, where ternary branches are not scopes [J limitations.md:348-350]. The mirror's
    later public text (2026-12-10) reads 1,200; that was not checked against TradingView's own page, and 1,000 is
    the stricter figure (KB34 C34-2);
  - ≤ 5 MB per compile request [J limitations.md:354].
- **Loops.** 500 ms per loop per bar, with the outer loop of nested loops counting as one [J limitations.md:29].
- **Total execution time** per plan: the docs say only that it "varies with account types" and give no number
  [J limitations.md:25; atlas 18 F20]. L5 for any specific number.
- **The Pine Profiler** reports per-line time and execution counts. Its own overhead can push a script that is near
  the limit over it, so profile on fewer bars [atlas 18 F20].

### C. Mechanism
Code behind an input toggle is still compiled; only code that cannot affect an output is discarded. OPTIONAL-OFF
layers therefore cost tokens until they are deleted [ARCH §16.5].

### D. Mathematics
- **Operations** [ARCH §16.4]: ≈7k per average bar and ≈13-15k on the worst bar, so 7,000 × 40,000 = 2.8·10⁸
  [PE1 A5]. After R-106 [ARCH §16.4 as amended]: ≈5.7k and ≈10-12k, so 5,700 × 40,000 = 2.28·10⁸. Both are
  code-count estimates, NOT measured.
- **Largest single loop**: ≈2,400 element visits, far below 500 ms.

### E. Data
- **[PE1 B1]** [ran here]: at `f31e003` the file has 6,184 lines, 4,440 with code after masking comments, 148 top-level
  function definitions, 112 `for` and 26 `while` loops. ARCH §16.5 estimated 3,600-4,000 lines for the whole build;
  S12-S20 are still to come.
- **[OT §4.1]** [ran]: PineTS took 8.1-8.7 ms per bar on 1h for v2. That is a relative proxy only.
- **[CF cp1]**: checkpoint 1 (after S9, 4,952 lines) has not been compiled by the user ("Not tested yet",
  2026-12-16).

### F. Implementation
- **Scope management**: one `var` state object per module, and one function or method per engine step [ARCH §16.5].
- **Long constant strings** are `const string`s.
- **The first layers to delete** if size fails: M11 profile, OB/breaker, R8 and the random-level baseline.
- **The mitigation ladder** if time fails [ARCH §16.6]:
  1. probe stride;
  2. registry cadence;
  3. 60-minute slots;
  4. cone anchors 8 → 6;
  5. gate cadence;
  6. a fixed-date start.

### G. Reliability
- L1 for the documented limits.
- L4 for the estimates.
- **The file's relation to the token limit is unknown.** The ratio of tokens to lines is unmeasured (U1).

### H. Failure
- The token limit is exceeded and the script does not compile.
- A scope holds more than 1,000 variables, which happens if engine locals sit in one block.
- A Profiler run times out although the plain script does not: the Profiler's overhead [atlas 18 F20].
- The total time limit is exceeded on long charts ("it doesn't run").
- Three consecutive compile-time warnings (compiles over two minutes) trigger the one-hour ban [J limitations.md:21].
  VP §6.3 item 1 says to compile only the release candidate.

### I. Validation
- **P6-R1**: the user's Profiler run on a 20k-bar 1m chart and a 40k-bar 5m chart [VP §6.3 item 4]. **NOT RUN.**
- **The compile**: **NOT RUN** [CF cp1].

### J. APEX integration
- **Every module** is affected.
- The size risk falls hardest on the OPTIONAL-OFF modules (M11, the OB part of M07, M14's R8), which are the first to
  drop.
- R-106 removes M19, M22 and M23 whole. ARCH's per-bar estimate falls to ≈ 5.7 k operations on average and
  ≈ 10-12 k on the worst bar, a code count that is NOT measured [ARCH §16.4 as amended; PE1 A5]. The size saving is
  not estimated anywhere.

### K. Sources
[J limitations.md:9-29, 314-354]; [J profiling_and_optimization.md:1060-1676 via atlas 18 F20]; [atlas 18 F8,
F20]; [ARCH §16.4-16.6]; [OT §4.1]; [CF cp1]; [PE1 A5, B1].

---

## 12. T11 · Inputs and settings hygiene

### A. Concept
Inputs make up the settings dialog and the chart legend. Each input that shows its value in the legend lengthens it.

### B. Foundation
All of the following are L1 [doc]:
- `input.*(display = …)` takes a *const* `plot_display`, while `plot(display = …)` takes an *input* one. So an input
  can switch a plot's display, but not another input's [atlas 18 F1, F21].
- `active =` greys out dependent inputs. `inline` and `group` lay them out [atlas 18 F21].

### C. Mechanism
Inputs without `display = display.none` print their values into the legend.

### D. Mathematics
None.

### E. Data
- v2 had 104 inputs, 76 without `display`, printing about 411 characters into the legend [atlas 18 F21, measured by
  lint].
- ARCH says "≈ 85; v2 had 105" [ARCH §17.5]; see D10. Under R-106 it is ≈ 66 (cost group ③ and the marker inputs
  go; group ② gains the DOL-only toggles) [ARCH §17.5 as amended].
- At `f31e003` [PE1 B6] [ran here]: 54 input call sites, 33 with a `display` argument and 16 with an `active`
  argument. By kind, 14 bool and 7 color. 54 − 14 − 7 = 33, which is consistent by count with ARCH's rule that every
  non-bool, non-colour input has `display = display.none`. It was not checked call by call.

### F. Implementation
ARCH §17.5 hygiene:
- `display.none` on every non-bool, non-colour input;
- `minval`/`maxval` on every number;
- an exact `active` map;
- `input.string(options = …)` dropdowns, unless PineTS supports `input.enum`.

### G. Reliability
L1 for the rules. The count consistency is L2.

### H. Failure
A legend cluttered with input values (v2). An input whose display is meant to depend on another input cannot be
expressed.

### I. Validation
The S0 and S17 cards; in the platform, a look at the legend (not run).

### J. APEX integration
- **All modules** declare inputs in §01.
- R-106 [ARCH R-106 items 4-5]: the default chart shows only the DOL target (one line or box and one persistent
  label). The Classic preset stays one click; every extra and the table stay available, OFF by default.

### K. Sources
[atlas 18 F1, F21]; [ARCH §17.5]; [PE1 B6].

---

## 13. T12 · Instrument, session and time-zone engineering; non-standard charts

### A. Concept
One script must run on futures, FX, crypto and equities, on any timeframe, across exchange time zones and DST
changes, and on chart types that change OHLC.

### B. Foundation
All of the following are L1 [doc]:
- `syminfo.timezone` is the exchange's IANA zone. Calendar functions default to it [atlas 18 F22;
  J time.md:5-245, 662-710].
- `time(tf, session)` tests the bar's *open* time [atlas 18 F22].
- `syminfo.tickerid` carries chart modifiers, so Heikin Ashi requests inherit synthetic candles.
- `chart.is_standard` is false on Renko, Kagi, Line break, Point & figure, Range and Heikin Ashi [atlas 18 F14;
  J syminfo.md:807-819; J chart.md:71-75].

### C. Mechanism
- **Sessions.** An overlap test built from `time()` and `time_close()` handles the bar that ends exactly at the
  session start incorrectly. The arithmetic test `time < E and time_close > S` does not [atlas 18 F22 R10].
- **Units.** A distance in ticks or points is not comparable across instruments. A distance in ATR units is.

### D. Mathematics
- **Overlap test**: bar [t, tc) overlaps session [S, E) if and only if t < E and tc > S.
- **The OR-test with an inclusive start** adds one wrong bar per session per day on 5m, 15m and 1H. The arithmetic test
  had 0 errors [atlas 18 F22 R10].
- **Units** [ARCH §3.1 row 02]: A = ATR14, Ā = ATR100, `atrE` (the ATR200 geometry floor), and u = √(A·Ā).
- **The κ = 0.5 floor** binds on 8.1% of 5m bars and 1.1% of 1H bars, against about 59-60% at κ = 1 [atlas 18 F22 R10].

### E. Data
- E8 [ran]: session exactness, with finalisation at the close of the containing bar.
- PineTS divergences [OT R-1, R-2, R-3]:
  - weekly and monthly aggregation groups CME Sunday with the previous week;
  - `time_tradingday` returns the open's date;
  - `session.isfirstbar`/`islastbar` split at midnight.

  APEX therefore avoids all three in logic [ARCH §15 r9].

### F. Implementation
- **Session bounds** come from `timestamp(tz, …)` per day [ARCH §5 §09].
- **Exactness** is per bar, by MATH F-23 [ARCH R-30].
- **The chart-type guard** at `f31e003` [src]:
  - `stdChart = chart.is_standard` (line 2616), and `dqChart = BLOCKED` on a non-standard chart (line 2631);
  - the forecast is off there (lines 5981-6017);
  - **`dataOK` (line 2622) does not include `stdChart`**, so the engine, and with it the DOL target, still runs on
    synthetic candles. R1-R8 request `syminfo.tickerid`, which inherits the chart type [PE1 B3; atlas 18 F14].

### G. Reliability
L1 for the platform facts. L2 for the overlap and κ measurements.

### H. Failure (D9)
- ARCH §15 r14 ("warning; no markers, no ledgers") protected markers and ledgers. R-106 removes both and amends r14
  to "warning; the path and cone stay hidden (`stdChart`)". On a Heikin Ashi or Renko chart, the remaining output, the
  DOL target, is then computed from synthetic OHLC and HA-context HTF levels. The only warning is the data-quality line
  in the target's label (Clean has no separate chip) [ARCH §15 r14, R-106 item 5].
- The manual calls strategies on non-standard charts unacceptable repainting. An indicator's target there is at least
  distorted [atlas 18 F14: BOS/CHoCH, reclaim and iFVG inversion are "distorted", not "fiction"].

### I. Validation
- VP test 58/59 proxies (fresh runs per symbol preset and timeframe) are RUN offline.
- V-F14 (the HA versus candles toggle) is a user step: **NOT RUN.**

### J. APEX integration
- **M01** owns the guard. **M02** owns the units. **M12** owns the sessions.
- Proposed (L4; differs from ARCH R-106, which governs and keeps the target with a warning): on a non-standard chart,
  hide the DOL target with a visible notice ("non-standard chart: DOL off"), as the path and cone already are.
- The alternative is `ticker.new(syminfo.prefix, syminfo.ticker, syminfo.session)` for the requests. But the chart's
  own OHLC and ATR would stay synthetic, and adjustment would follow the symbol default [atlas 18 F14].

### K. Sources
[J time.md]; [J syminfo.md:807-819]; [J chart.md:71-75]; [J repainting.md:5-27]; [atlas 18 F14, F22]; [ARCH §3.1,
§15 r6, r9, r14, R-30]; [OT R-1-R-3]; [E8]; [PE1 B3].

---

## 14. T13 · The offline toolchain and the Phase 5 gates: what each layer proves

### A. Concept
No TradingView compiler or runtime is available [SPEC_RECONCILIATION §5]. Correctness is therefore shown in layers:
- a static check of the source;
- an offline runtime on real data;
- independent references in Python;
- a short list of user steps on TradingView.

### B. Foundation
**14.1 The layers** (versions pinned: Node v22.23.5, `pinets@0.13.1`, `pinescript-v6-validator@0.4.3`) [OT §1]:

| Layer | Tool | Proves | Does not prove |
|---|---|---|---|
| L0 syntax | pynescript parser (`dev-notes/tools/pine_parse.sh`) | the changed chunks parse | types, qualifiers, semantics; a full L0 parse of the baseline was **NOT RUN** [OT §11 issue 3] |
| Static | validator 0.4.3 + APX1-APX7 (`validate.cjs`); L-PCT, L-WORDS, L-LBI, L-TIME, L-REQ, L-TAG, L-BIX (`lint_apex.sh`); RC-PLOT, RC-GLOB, RC-HIST, RC-COLL, RC-DRAW (`reality_apex.mjs`) | rule compliance by heuristic (L3) | compile acceptance: the validator missed an undeclared identifier and a type error [E14 finding 5] |
| Runtime | PineTS 0.13.1 (`run_pinets.mjs`) | the script runs; outputs exist after warm-up; per-bar parity with references | TradingView's values beyond the documented semantics; the 13 register divergences [OT §5] |
| Repaint harness | `repaint_test.mjs` modes `prefix`, `start`, `live`; `--self-test` | no repaint at the cuts (with controls); start-point sensitivity; a live approximation | Bar Replay; true ticks; commit-versus-reload constructs [E13 R10.3] |
| Reference | Python SUT-R (`apex/APEX_TESTS/phase6/ref/`) | an independent recomputation per module | nothing about the platform |
| User | compile; Bar Replay Forward over 200 bars; one live alert; Profiler | the platform facts | **NOT RUN** [VP §6.3; CF cp1] |

### C. Mechanism
**14.2 The step gate** [step_gate.sh header]:
- **G1 static**: validator errors 0; APX1/APX3 errors 0; APX6/APX7 0; APX2 unsuppressed 0; every suppression has a
  written reason.
- **G2 syntax**: a pynescript diff-parse against the previous snapshot.
- **G3 lints**: the self-tests of both tools, then the step's blocking L-* lints (on the switch-on schedule S3/S4/S9/
  S16/S17; L-WORDS moved from S15 to S16 under R-106 item 3) and the RC-* checks. RC-PLOT and RC-GLOB always block; the other three block on new or changed lines.
- **G4 smoke**: NQ 1h in full, ES 5m 8,000 bars and BTC 1h 8,000 bars, with R7 intrabars supplied.
- **G5 prefix**: 12/12 self-test controls, then 6 prefix cuts on NQ 1h and GC 1h, with IDENTICAL required.
- **Milestone T5** (S9, S16, S20; S16 took S14's milestone under R-106 item 3): start-point parity with skips of 250 and 1,000, attribution under R-67/R-68,
  planted controls that must FAIL, and twins that must PASS.
- **B**: the step's behavioural parity script.
- **G6**: record and snapshot.

### D. Mathematics
- **Probe matrix** [OT §3]: 136 checks = 109 MATCH, 12 RUNS, 9 MISMATCH, 5 INFO and 1 ACCEPTED. Over 38 feature rows:
  26 supported, 6 partial, 6 unsupported.
- **Harness self-test**: 12 assertions per dataset.

### E. Data
- **[OT §4.1]** [ran]: v2 ran on NQ 1h (6,271 bars, 54.6 s), GC 1h (6,067 bars, 49.1 s) and ES 5m (16,786 bars,
  107.6 s). The smoke matrix passed 10/10.
- **[OT §4.3]**: the controls give 12/12 on NQ, GC, ES and BTC after H-9.
- **[OT §4.5]**: harness defects H-1…H-20 were found and fixed during characterisation, H-17 among them (offset plots
  compared at the computing bar).
- **[SL S11 gate]** [ran]:
  - G1: validator 0/0/0; APX 0 errors / 0 warnings / 6 info.
  - G2: every changed chunk OK.
  - G3: RC-PLOT 0, RC-GLOB 0, RC-HIST 0, RC-COLL 11 reported on inherited lines (non-blocking), RC-DRAW 0.

**14.3 Enforcement map** (one row per platform rule the engine depends on; "none" means no offline enforcement):

| Rule | Static | Offline runtime | User step | Gap |
|---|---|---|---|---|
| Confirmed-only state and alerts | L-TIME, APX5 | T4, T7 (approximation) | Bar Replay, live alert | commit-vs-reload is static-only |
| HTF `[1]` + `lookahead_on` | APX3, APX7, L-REQ | T4 with HTF-aware cuts; VP-R7 | Bar Replay | none |
| No `last_bar_index` / `calc_bars_count` | L-LBI | T6 | reload | R7 coverage default (D8) |
| Start-point stability | L-BIX | T5 milestone | none | plan start point unknown |
| History-call placement | APX2, RC-HIST | parity | compile (CW10003) | — |
| No global reassignment in functions | APX1, RC-GLOB | — (PineTS accepts it, R-8) | compile | — |
| Qualifiers and types | validator (partial) | PineTS transpile (partial) | compile | **largest static gap** |
| 64 plot counts | RC-PLOT | — (PineTS does not enforce it) | compile/runtime | — |
| Request count and elements | L-REQ | G4 runs | compile | — |
| Drawing caps and x-limits | RC-DRAW, RC-COLL | T10 object counts | visual | rendering |
| Buffer sizes / RE10143 | — | — (PineTS has no limit) | Profiler, realtime | **none offline** |
| Compiled size, variables per scope | — | — | compile | **none offline** |
| Total execution time | — | relative ms per bar | Profiler | **none offline** |
| Non-standard chart behaviour | — | — | V-F14 | none (D9) |

### F. Implementation
- Every Phase 5 step runs `step_gate.sh <k>`. Its tool hashes are recorded in each gate log [SL S11 gate header].
- Phase 6 runs T1-T10 [OT §7.1] and the 60 red-team tests [VP §4].

### G. Reliability
- The toolchain was red-teamed three times (verdict: pass with fixes) [OT R10].
- **What it can and cannot prove is stated in OT §6, and this document adds no claim beyond it.**

### H. Failure
- Results from PineTS taken as TradingView facts. Every result that touches R-1…R-13 must be triaged [OT §5].
- Too few prefix cuts (2 missed a leak) [OT §4.3].
- A prefix cut on an HTF bucket boundary [E14 R10.3 c].
- A PineTS run taken as a compile [OT R-8].

### I. Validation
- The harness's own controls (C1/C2/C3, the 12 assertions).
- The lint self-tests (`lint_selftest.sh`) in G3.

### J. APEX integration
This topic is the process, not a module. It applies to every step S0-S20 and to Phase 6.

### K. Sources
[OT §0-§11, R10]; [E14 finding 5, R10.2, R10.3 c]; [E13 R10.3]; [step_gate.sh, lint_apex.sh, reality_apex.mjs headers];
[SL S11 gate]; [VP §3.1-3.2, §4.8, §6.3]; [SPEC_RECONCILIATION §5]; [CF cp1].

---

## 15. Check PE1 (run for this document)

- **Script:** `apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/pe1_pine_budget_check.py`.
- **Output:** `agents/checks/pe1_pine_budget_check.out.txt`.
- **Command, run from that folder:** `python3 pe1_pine_budget_check.py --rev f31e003 > pe1_pine_budget_check.out.txt`
  (exit 0).

**What it does:**
- **Part A** recomputes the arithmetic this document quotes, from the cited inputs:
  - A1 the request budget;
  - A2 the plot budget, the R-106 reading and the ARCH R-106 figures;
  - A3 the drawing worst case, before and after R-106;
  - A4 the coordinate bounds;
  - A5 the restart, merge and operations arithmetic;
  - A6 the decay/ESS table;
  - A7 LTF sizing.
- **Part B** reads `apex/APEX_ULTIMATE.pine` at commit `f31e003` through `git show` (sha256 `3f8d214d…7e931`), never
  the working tree, which a separate build workflow edits. After masking comments and string contents, it counts:
  - B1 lines;
  - B2 `indicator()` arguments;
  - B3 request sites and their `lookahead`;
  - B4 the constructs ARCH §15 governs;
  - B5 output and drawing sites;
  - B6 inputs.

**Results:**
- **A.** Every quoted figure reproduces, whether as given in the source or to the source's own stated rounding:
  - 60 elements; 8.00× restarts; −33.0%;
  - λ = 0.999 needs 2,995 events for a 5% residual (the atlas's "about 3,000");
  - k = 10/12/20, i.e. 6/5/3-minute intrabars on a 5,000-bar 1H window;
  - worst-case drawings 127/39/156;
  - after R-106: 14 + 8 = 22 plot counts with a transient cap of 42, and drawings 76/41/54/2, both equal to
    ARCH R-106. The first reading (21-22 counts; 76/39/55 drawings) missed the new `DOL side` row, the 2 target
    boxes and the status label;
  - 7,000 × 40,000 = 2.8·10⁸ (ARCH: ≈3·10⁸); after R-106, 5,700 × 40,000 = 2.28·10⁸.
- **B.**
  - 6,184 lines, 4,440 of them code;
  - `indicator()` with `max_bars_back = 500`, counts 500/500/500/10, `behind_chart = true`;
  - 8 request sites, all 7 `security` calls with `lookahead_on`;
  - `varip`, `last_bar_index`, `calc_bars_count`, `lookahead_off`, `timeframe.change(`, `barstate.isnew` and
    `barstate.ishistory`: 0 each;
  - `barstate.isrealtime` and `timenow`: only in the display-only line 1508;
  - 45 `plot` sites (31 PARITY) and 3 `alertcondition`s, which matches RC-PLOT's 48/64 and 31/31;
  - 54 inputs (33 with `display`).

**Limits.**
- These are regex counts of source *sites*, not runtime unique calls or plot counts.
- Part B duplicates parts of the G1/G3 lints on purpose, as an independent inventory. It is not a lint and gates
  nothing.
- Part A checks arithmetic only, not the measurements behind its inputs.

---

## 16. Decisions for APEX

Each decision names its module and the evidence. Decisions 1-8 confirm the architecture as built. Decisions 9-11
propose rulings (L4) for the architect.

| # | Decision | Module | Evidence | Level |
|---|---|---|---|---|
| 1 | Keep one confirmed engine block. Live values are labelled, never stored, never alerted. No `varip`, `isnew`, `isrealtime` or `timenow` in logic (the delayed-feed display is the single exception) | all; M01, M25 | atlas 18 F6, F18; E14 R10.3, P5; E13 R10.3; PE1 B4 | L1 rule, L2 cost |
| 2 | Keep `[1]` + `lookahead_on` for every `request.security`, `f_tfSafe`, the per-row validity flags and `time[1]` period detection. Do not adopt the freshness variant | M13 | J other_timeframes_and_data.md:426; atlas 18 F11; E11 L; E14 P6 | L1, L2 |
| 3 | Keep 8 calls and 60 elements in one global, unconditional §08. No conditional requests | M13, M14 | J limitations.md:206, 275; ARCH §16.1; atlas 18 §8 Q6 | L1 |
| 4 | Keep `max_bars_back(time, 5000)`, the `f_x` clamp and future x ≤ x0 + 150 | M25, M20 | J execution_model.md:714-718; J limitations.md:373, 377; PE1 A4 | L1, L4 |
| 5 | Keep the drawing declarations at 500 with script caps at 400. Under R-106 the worst case falls to ≈ 76 lines / 41 boxes / 54 labels / 2 polylines; the caps need not change | M25 | atlas 18 F15; ARCH §16.3 as amended by R-106; PE1 A3 | L1, L4 |
| 6 | Keep the bundled `alert()` with `freq_once_per_bar_close`, the `alertcondition`s from confirmed flags with const messages, and the dedupe keys. R-106 removes classes 1-7 and keeps classes 8-15 as 8 `alertcondition`s | M24 | E14 P5; atlas 18 F17; ARCH §14, R-106 item 6 | L1, L2 |
| 7 | Keep the reload rules: no `last_bar_index`/`calc_bars_count` in state; bounded rings; τ strides; T5 with R-67/R-68 at S9/S16/S20 | M17, M20, M21, all stateful | OT §4.4b-c; E14 E.3; VP DEV-50, DEV-52; ARCH R-106 item 3 | L2 |
| 8 | Release only after the user's compile, Bar Replay, live-alert and Profiler steps. Compile only release candidates (the one-hour ban). "No repaint" is claimed only after the Phase 6 audit, with its method | process | J limitations.md:21; ARCH §15 claims policy; VP §6.3; CF cp1 | L1, L3 |
| 9 | **R7 coverage (proposed):** either a const `calc_bars_count` (≥ k·N_max, e.g. 100,000) on R7 only, with a written L-LBI exception, or a recorded APPROX/EXACT cause class in T5. Add an in-platform coverage probe to the user checklist | M12, M13; process | J limitations.md:261-271; J request.md:300; §7 H | L1 mechanism, L4 consequence |
| 10 | **Non-standard charts after R-106 (proposed; differs from ARCH, D9):** hide the DOL target with a visible notice when `chart.is_standard` is false, as the path and cone already are. ARCH R-106 keeps the target with a warning | M01, M25 | J repainting.md:5-27; atlas 18 F14; pine `f31e003` lines 2616-2631, 5981-6017 | L1, L4 |
| 11 | **Budget re-plan after R-106 (adopted by ARCH):** use the R-106 budgets from S12 on: 14 data-window plots + 8 `alertcondition`s = 22 of 64, a transient cap of 42 (S11 used 31) and a probe budget ≤ 42; drawings ≈ 76 / 41 / 54 / 2 | M24, M25, M26 | ARCH §13.6, §16.2-§16.3, R-106 item 10; VP DEV-56; SL S11 #17; PE1 A2, A3 | L2, L4 |

---

## 17. Disagreements

Each item states both sides and which governs. The architecture governs the engine.

| # | Disagreement | Sides | Governs |
|---|---|---|---|
| D1 | **Evidence levels for platform claims.** Spec ∞ §1.3 defines L1-L5 for *market* information only. This document maps them onto platform and engineering claims (Conventions). Atlas 18 uses its own classes E/A/D/C with strong/moderate/weak grades, and OT uses [ran]/[doc]/[src]/[study] | spec vs atlas vs OT vs this document | No conflict of substance. Each document's tags are kept as written; this mapping applies only here |
| D2 | **BUY/SELL markers.** ARCH §0, §12, §13.6 (plots 1-2, 11-12, 17), §14 (classes 1-7) and §16.2-16.3 (marker label pools) still budget markers. The user's R-106 decision removes them | ARCH text vs the user decision | **The user decision (R-106)**, now ARCH §20.2 R-106 (commit `470a17d`). ARCH keeps the old text marked "REMOVED by R-106". Resolved; this document's readings were checked against the ruling |
| D3 | **Typed `plotshape` markers.** Atlas 18 R9-01/F18 proposes 4 `plotshape` and a plot plan ≤ 35. ARCH has "no `plotshape` layer: markers are labels" | atlas vs ARCH | ARCH; now moot under R-106 |
| D4 | **HTF freshness variant.** Atlas 18 F11 includes an unshifted value accepted on the HTF-closing bar (after V-F11b). ARCH drops the unshifted pair as a leak hazard and an offline-untestable read (OT R-13 (a), (b)) | atlas vs ARCH | ARCH |
| D5 | **Request count target.** Atlas 18 F12 targets ≤ 5 requests. ARCH uses 8 (R4-R6 calendar levels and R7 are separate contexts) | atlas vs ARCH | ARCH; both are far below 40 |
| D6 | **Global `max_bars_back`.** Atlas 18 F7 and §7.3 item 1 say not to set it unless V-F7 shows restarts. ARCH keeps `max_bars_back = 500` in `indicator()` | atlas vs ARCH | ARCH. The memory cost is unmeasured; the Profiler (P6-R1) decides |
| D7 | **`inCalc` window.** Atlas F19(b) first recommended `bar_index ≥ last_bar_index − calcBars`. R10 corrected it as a reload-repaint source (186-779 bars changed). ARCH principle 4 and L-LBI forbid it | atlas (pre-R10) vs atlas R10 and ARCH | ARCH (and atlas R10) |
| D8 | **R7 coverage.** ARCH §15 r7 says R7's realtime and historical values agree, and §16.1 says `calc_bars_count` is never set. The manual says that without `calc_bars_count` an intrabar request retrieves as many intrabars as there are chart bars. On a 1H chart (k = 2), that leaves the older ≈ half without intrabars, on a boundary that moves with the dataset end (§7 H) | ARCH vs the manual (new) | **The manual governs the platform fact. ARCH governs the response**, which is open (decision 9). Not measured on TradingView |
| D9 | **Non-standard-chart guard.** Before R-106, ARCH §15 r14 and M01 blocked "markers and ledgers". Under R-106, r14 reads "warning; the path and cone stay hidden (`stdChart`)", so `dataOK` lets the DOL target run on synthetic OHLC. This document would hide the target as well | ARCH R-106 vs this document | **ARCH governs.** Decision 10 is a proposal for a later ruling, not a change |
| D10 | **v2 input count.** The atlas measured 104 inputs, 76 without `display`, by lint (F21, F23). ARCH §17.5 says "v2 had 105" | atlas vs ARCH | The measured 104; immaterial to any decision |
| D11 | **Session overlap test.** Atlas F22 first used a `time()`/`time_close()` OR-test, which R10 corrected (one wrong bar per session per day). ARCH uses per-day `timestamp(tz, …)` bounds with the arithmetic test and per-bar exactness (R-30) | atlas (pre-R10) vs atlas R10 and ARCH | ARCH |
| D12 | **Size estimate.** ARCH §16.5 estimates 3,600-4,000 lines for the whole build. At S11 the file has 6,184 lines (4,440 of code) [PE1 B1] | estimate vs measurement | The measurement. The estimate understates the size risk; the token count is unknown (U1) |
| D13 | **Non-repainting technique.** The concepts page calls `[1]` + `lookahead_on` "the only recommended method". The reference manual also shows a `barstate.isrealtime` index switch (OT R10 residual concern 13) | manual vs manual | ARCH uses only `[1]` + `lookahead_on`. The switch would need `isrealtime`, which L-TIME forbids, and it cannot be validated offline (R-4) |
| D14 | **Loop bound.** `arrays.md:223` says `to` is evaluated once on entry. `loops.md:256` and the v6 migration guide say it is re-evaluated each iteration | manual vs manual | The newer pages. Code must be correct under both readings: never mutate the bound inside the loop [atlas 18 F8] |
| D15 | **Decayed learner vs bounded rings.** Atlas F19 R10 recommends λ set per quantity from the calibration documents' minimum n, and shows no single λ meets both start-point parity and the display minima. ARCH uses bounded rings with attributed T5 (R-18, R-67, R-68) | atlas vs ARCH | ARCH. Rings make start-point agreement exact once filled, which removes the λ trade-off for ring-based quantities |

---

## 18. What remains unknown

| # | Unknown | Why it matters | How it would be resolved |
|---|---|---|---|
| U1 | The compiled IL-token size of the file (6,184 lines at S11) relative to 100,256 | The second-largest engineering risk; no offline measure exists | A TradingView compile of a release candidate [VP §6.3 item 1] |
| U2 | Total execution-time limits per plan | ≈2.3·10⁸ operations at 40k bars after R-106 (≈3·10⁸ before) is the top risk [ARCH §16.4 as amended]. A generic web search (2026-12-17) returned a snippet that attributes "20 seconds for basic accounts, 40 for others" to the live limitations page; the October 2026 mirror has no such figure and the page could not be opened from this session: **unverified**, L5 | Profiler P6-R1 on 20k 1m and 40k 5m charts |
| U3 | Whether TradingView's R7 coverage follows the documented default on 1H charts, and how many session levels flip between EXACT and APPROX across reloads (D8) | Reload dependence of session targets on older days | An in-platform debug export of `array.size(ltfBars)` by bar, plus a reload comparison |
| U4 | TradingView's 240-minute anchor for CME, and `time_close(tf)` at session boundaries | The R-13 divergences; the HTF period flags rely on `time[1]` instead | Bar Replay or a data-window read on TradingView |
| U5 | The pivot tie rule (PineTS: the newest equal value wins) | 2 of 6,271 bars were sensitive [OT R-5] | A TradingView comparison |
| U6 | Whether non-ASCII plot titles (▲/▼) resolve in `{{plot("…")}}` placeholders | The alert message content [ARCH RT_pine residual 6] | One live alert |
| U7 | Data Window CSV export of hidden data-window plots | Phase 6 parity exports from TradingView [atlas 18 F24, weak] | A user export |
| U8 | Whether a never-executed conditional request loads its dataset | ARCH avoids conditional requests for this reason | Profiler comparison |
| U9 | The alert throttle (15 in 3 minutes) and other help-page limits (screener 5 requests / 500 bars) | Second-hand [atlas 18 F17, §5 item 2]; L5. A generic web search (2026-12-17) returned help page 43000690939 ("Alert was triggered too often and stopped") with the same figure, no more than 15 triggers in 3 minutes, but only as a search summary | Open the help pages |
| U10 | The platform's dataset start point per plan and chart | Start-point parity is tested at fixed skips only | Not resolvable offline; T5 bounds the sensitivity |
| U11 | Plot-count enforcement in PineTS (unverified that it does not enforce) | RC-PLOT is the only check | Moot while RC-PLOT blocks |
| U12 | The full L0 parse of the v2 baseline (OT §11 issue 3) | Completeness of the syntax layer | Run `pine_parse.sh` on the baseline |
| U13 | Whether TradingView compiles checkpoint 1 (after S9) | The first platform signal for the build | The user's compile [CF cp1] |

---

## 19. Sources

**Official documentation [DOC]**: the Pine Script v6 manual, via the local mirror `$SP/docsrc/jabez4jc_pinescriptv6/`
(snapshot identified in `34_PINE_SCRIPT_V6/checks/pine_docs_mirror_manifest.txt`),
copied from the official manual and current to the October 2026 release notes. Pages and lines cited:
- `writing_scripts/limitations.md`:
  - :21 compile time; :25 total execution time ("varies with account types"); :29 loops; :33-131 plot counts; :135 drawing defaults; :200 tables;
  - :206, :221 request calls; :255-272 dynamic requests and intrabars; :275-306 tuple elements;
  - :314-318 tokens; :348-354 variables and request size; :371-381 buffers and x-limits.
  - **Re-opened for this document.**
- `reference/request.md:289-300` (`security_lower_tf`, the `calc_bars_count` default). **Re-opened for this
  document.**
- `concepts/other_timeframes_and_data.md:415-426` (the "only recommended method" example). **Re-opened for this
  document.** Lines 192-250, 473-500, 1024-1098, 1378-1504 are cited via atlas 18.
- `language/execution_model.md:712-718` (244 bars, no realtime resizing). **Re-opened for this document.** Lines
  125-480 are cited via atlas 18.
- Via atlas 18, with the lines given there:
  - `concepts/bar_states.md`, `concepts/repainting.md`, `concepts/alerts.md`, `concepts/time.md`;
  - `language/type_system.md`, `language/variable_declarations.md`, `language/loops.md`, `language/arrays.md`,
    `language/user_defined_functions.md`;
  - `reference/ta.md`, `reference/core.md`, `reference/syminfo.md`, `reference/chart.md`, `reference/ticker.md`;
  - `visuals/lines_and_boxes.md`;
  - `errors/CW10003.md`, `errors/RE10143.md`;
  - `migration_guides/to_pine_version_6.md`;
  - `release_notes.md`;
  - `writing_scripts/profiling_and_optimization.md`.

**Peer-reviewed [PR]:** none. Pine engineering has no peer-reviewed literature that bears on these decisions, and
none is cited.

**Educational [EDU]:** none cited directly. The second docs mirror `[M]` (`mmmy_pine-script-doc-v6`) was used by
atlas 18 only for cross-checks of official pages. Its third-party `anti-patterns/` and `decision-trees/` folders are
not official and are not used [atlas 18 header].

**Practitioner hypotheses and second-hand platform claims [PH]:**
- TradingView help pages 43000690939 (alert throttle), 43000742437 (Pine Screener), 43000773984 (alert history) and
  43000537255 (chart data export). They are quoted only through study search summaries, not opened by anyone in the
  project, and are graded moderate by the atlas and L5 here [atlas 18 §9].
- Study reports `dev-notes/study/pine_eng.final.md` (§1.1-1.22, §2.1-2.3, PENG-1…12), `ux_design.final.md` and
  `competitors.final.md`. These are the project's own studies. Their replications, such as §2.2's leak cost, are
  internal measurements quoted with their samples via atlas 18.

**Internal project evidence** (runs and specifications; not external sources):
- `apex/MARKET_KNOWLEDGE_BASE/18_pine_v6_implementation.md` (F1-F24, §7, §8, R10).
- `apex/research/OFFLINE_TOOLCHAIN.md` (§0-§11, R10).
- `apex/research/experiments/E14_pine_prototypes.md`, `E11_mtf_intermarket.md`, `E13_stress_suite.md`,
  `E8_session_time.md`.
- `apex/APEX_ARCHITECTURE.md` (§2, §3.1, §4, §5, §13.5-13.6, §14-§16, §17.5, §18, §20.2, RT_pine), read at
  `f31e003` and again at `470a17d` for the R-106 ruling and its amendments (§13.6, §14, §15, §16.2-§16.4, §17.5).
- `apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md` (§3.1-3.2, §4.8, §6.3, DEV-3, DEV-50, DEV-52, DEV-53;
  DEV-56 via ARCH R-106).
- `apex/APEX_KNOWLEDGE_BASE/34_PINE_SCRIPT_V6/PINE_SCRIPT_V6.md` (commit `470a17d`; spot check of shared numbers only).
- `apex/APEX_TESTS/phase5/` (read only): `step_gate.sh`, `lint_apex.sh`, `reality_apex.mjs`, `STEP_LOG.md` (S11 gate
  and writer notes), `COMPILE_FEEDBACK.md`.
- `apex/APEX_ULTIMATE.pine` at commit `f31e003` (read only, via `git show`).
- `apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md` §5.
- `dev-notes/HANDOFF.md` (user decision 2026-12-16).
- `dev-notes/workflows/apex-p5-build.js` (SCOPE_NOTE).
- `dev-notes/brief/APEX_INFINITY_SPEC.md` (§1.3, Parts XVII, XVIII, XXI, XXII §30).

**Check run for this document:** [PE1]
`apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/pe1_pine_budget_check.py`, output
`pe1_pine_budget_check.out.txt` (§15).

No web search was run when this document was written. Every platform fact above comes from the local copy of the official manual
or from project files. The verifier (2026-12-17) ran generic web searches whose summaries agree with the mirror on the
compile ban, the 40/64 request calls, 100,256 tokens, 1,000 variables per scope and 64 plot counts; the two new
search-only items are in U2 and U9 and stay unverified. The help-page items remain second-hand and are marked so.
