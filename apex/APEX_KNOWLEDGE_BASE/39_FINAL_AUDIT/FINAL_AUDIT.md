# 39 · Final audit: the plan, the index and where each result will land

APEX ∞ knowledge base, folder 39. Role: knowledge-base writer, Phase 3b. Key: `KB39_final_audit`.

| Header item | Value |
|---|---|
| **Outcome, 2026-12-23** | **Phase 6 has run on the final build `3d5718de…`. The audit did not pass in full: see §10.** Everything above §10 is the plan as written before the run, and its PENDING marks are historic. |
| **Audit status (historic)** | **PENDING.** Phase 6 (validation, red team, repaint audit) and Phase 7 (delivery documents) have **not run**. No APEX output has been scored against any acceptance criterion, red-team test or repaint check. This document is a plan and an index; it records no result. |
| Governing spec parts | `dev-notes/brief/APEX_INFINITY_SPEC.md` Part XXIX §37 (the 14 required deliverables), Part XXI §29 (the 60 red-team tests and the failure protocol), Part XVIII §26 and §26.1 (zero repaint, historical/live equivalence, "create a dedicated repaint audit document"), Part XXVI §34 (definition of done), Part XXX §38 (the hostile final review) |
| Governing engine docs | `apex/APEX_ARCHITECTURE.md` (ARCH) §15 (repaint design), §19.2 (Phase 6 pre-registrations), §20.2 R-106 (the user scope decision of 2026-12-16); `33_VALIDATION/VALIDATION_PLAN.md` (VP, frozen 2026-12-04, Deviations DEV-1…DEV-56); `36_APEX_ARCHITECTURE/BUILD_PLAN.md` S16 and S20 (milestones, release candidate); `apex/MARKET_KNOWLEDGE_BASE/18_pine_v6_implementation.md` §7.2 (the 15-item repaint checklist, atlas 18) |
| Companion docs | KB 33 `VALIDATION_PLAN.md` (the procedures and pass rules; this document does not restate them); KB 34 `PINE_SCRIPT_V6.md` (what only TradingView can prove); KB 37 `EXPERIMENTS.md` (the research evidence the audit leans on); KB 38 `FAILURE_ANALYSIS.md` (the failures the audit must re-test on APEX) |
| What exists today | 9 of the 14 Part XXIX deliverables; 2 of the 9 result files C39-1 checks (VP §7 plus BUILD_PLAN S20's `RC_RESULTS.md`); the frozen VP (hash MATCH); Phase 5 snapshots S0-S11 [C39-1, §8] |

**Spec coverage.**

| Spec item | Where in this document |
|---|---|
| §37 deliverables | §2.1 and §3.1 |
| §29 the 60 tests; failure protocol | §2.5 and §3.3; §2.5 H |
| §26 audit list, rules and §26.1 equivalence; "dedicated repaint audit document" | §2.4, §3.4 and §3.5 |
| §34 definition of done | §3.7 |
| §38 the 19 hostile questions | §2.10 and §3.8 |

**Status vocabulary used in every table.**

| Status | Meaning |
|---|---|
| PENDING | will run in Phase 6 or be written in Phase 7; nothing exists yet |
| PRECONDITION MET | an input the audit needs exists and was checked (named evidence) |
| NOT RUN (platform) | cannot run offline; needs the user in TradingView (VP §6.3); the release says so |
| PROXY | an offline stand-in is planned; the platform action itself stays NOT RUN |
| OUT OF SCOPE | removed by the user decision of 2026-12-16 (ARCH §20.2 R-106; VP DEV-56): never run, **never counted as passed**, never reported as "not applicable, so pass" |

**Tags.** [VP §n], [VP DEV-n], [ARCH §n], [ARCH §20.2 R-n], [atlas 18 §7.2 item n], [BUILD_PLAN Sn], [C39-1]. "R-n" here always means an ARCH §20.2 ruling unless the list is named (OT §5 parity register R-1…R-13; ARCH §23.1 risks R-1…R-15).

**What this document does not repeat.** VP holds every procedure, dataset, pass rule and failure action; ARCH §15 holds the repaint design; BUILD_PLAN S20 holds the release-candidate dry run. This document indexes them by audit question, says which result file each answer lands in, and states the current status of each item. It never paraphrases a pass rule into a looser one: where a rule is quoted it is quoted from VP as amended by its deviations.

---

## 0. Executive summary

| # | Finding | Evidence | Status |
|---|---|---|---|
| 1 | Phase 6 and Phase 7 have not started. No acceptance criterion, red-team test, pre-registered statistic or repaint check has been evaluated on APEX output. | [VP DEV-56 "Results seen"]; [C39-1] | PENDING |
| 2 | 9 of the 14 Part XXIX deliverables exist; 5 are missing: `APEX_STATISTICAL_VALIDATION.md`, `APEX_REPAINT_AUDIT.md`, `APEX_PERFORMANCE_REPORT.md`, `APEX_USER_GUIDE.md`, `APEX_CHANGELOG.md`. All five are Phase 7 outputs built from Phase 6 results. | [C39-1 §1] | PENDING |
| 3 | Of the nine result files C39-1 checks (VP §7 plus BUILD_PLAN S20's `RC_RESULTS.md`), `prereg.sha256` and `DATA_TOUCH.md` exist; `check_apex.py`, `RESULTS.md`, `REDTEAM_60.md`, `FAILURES.md`, `phase5/RC_RESULTS.md`, the stress contract `contracts/apex.json` and the probe `probes/apex_probe.pine` do not. | [C39-1 §2] | PENDING |
| 4 | The frozen plan is intact: VP lines 1-482 still hash to the stored `95f9b2da…a47f3`; every later change is an appended deviation (DEV-1…DEV-56). | [C39-1 §3] | PRECONDITION MET |
| 5 | The pine file is at S11 (6,184 lines); S12 and S16-S20 remain (S13-S15 removed by R-106), including the S16 and S20 milestones and the user's compile checkpoints 2 (S16) and 3 (S20). S0-S11 compiled on TradingView at checkpoint 1 (COMPILE_FEEDBACK.md, sha `3f8d214d…`; 0 errors, 0 warnings, renders; commit `d310497`); later steps have not been compiled; no-repaint and runtime behaviour remain PineTS evidence until Phase 6 (updated 2026-12-17). | [C39-1 §4]; [BUILD_PLAN §1 table]; `apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md` | PENDING |
| 6 | R-106 (2026-12-16) narrowed the audit. OUT OF SCOPE: P6-M1, P6-M2, P6-M3, P6-B1, VP-D8, VP-D11, AC-9, AC-10, AC-14, six X-assertions, the cost variants, all trade baselines and trading metrics, and the marker, scenario, stop, cost, reason-code and ledger clauses of 28 red-team tests. 15 of those 28 tests were re-pointed to the DOL view; X-DOL and X-CHAL were added. | [ARCH §20.2 R-106]; [VP DEV-56] | ruled; PENDING |
| 7 | The release gates after DEV-56 are AC-1…AC-8, AC-11, AC-12, AC-13, AC-15 and AC-16. No release gate reads an out-of-scope test. | [VP DEV-56 "Acceptance criteria, restated"] | PENDING |
| 8 | Four repaint items can only be settled in TradingView: Bar Replay (test 57, checklist item 11), symbol change (58), timeframe change (59) and chart reload (60) as UI actions, plus true realtime ticks (56). Offline proxies are planned for 56 and 58-60; the platform actions stay NOT RUN until the user's checklist. | [VP §4.8, §6.3] | NOT RUN (platform) / PROXY |
| 9 | The data-touch audit found no plan dataset window fresh for Phase 6. Phase 6 can establish conformance and harm properties; it cannot confirm a positive claim on fresh data. | `apex/APEX_TESTS/phase6/DATA_TOUCH.md` §1 | PRECONDITION MET (with a limit) |
| 10 | The VP-0c harness controls passed 12/12 on four datasets on 2026-12-04, but on the pre-H-17 harness; DEV-1 requires a re-run on the pinned post-H-17 commit before any repaint result is read. | `apex/APEX_TESTS/phase6/VP0_CONTROLS.md`; [VP DEV-1] | PENDING (re-run required) |

---

## 1. Scope, notation and evidence

**Scope.** Everything the final audit must check before release, the instrument that checks it, the file the result lands in, and the status today. "Final audit" here covers Phase 6 (VP: pre-flight, static and formula checks, parity, repaint, pre-registered statistics, conformance checks, the 60 tests), the Phase 5 release-candidate dry run that feeds it (BUILD_PLAN S20, OT T1-T10), the user's in-platform checklist, and the Phase 7 documents that report the results.

**Evidence levels (spec §1.3).** The audit itself produces L1-L3 evidence (observed values, measured statistics, defined events such as a test verdict) and must label any L4 interpretation. Nothing in this document is evidence about APEX's behaviour; it is a plan (L5 in the sense that every expected outcome is a hypothesis until run).

**Source classes.** [PROJ] project documents only ([PROJ], not [PR]: elsewhere in the KB and in the spec's source classes, [PR] means peer-reviewed). No external source was used.

**Rule of reporting.** A result is reported with its command, the pinned harness commit, script and data SHA-256 (VP §5 item 14; DEV-1). A FAIL follows the failure protocol (§2.5 H). A test is never re-scored by changing its pass rule (VP §4.9).

---

## 2. Topics

### 2.1 Deliverables audit (Part XXIX §37)

**A. Concept.** The spec defines done partly by files: 14 named deliverables. The audit checks that each exists, says what it must contain, and is consistent with the shipped code and the Phase 6 results.

**B. Foundation.** Spec §37; VP §7 names which Phase 6 outputs feed which deliverable; BUILD_PLAN S20 "Docs (with Phase 7)".

**C. Mechanism.** Existence is checked by C39-1; content is checked against VP §6.2 (each wording needs its named result) and against R-106 (no marker, trade or cost claim).

**D. Mathematics.** None.

**E. Data.** The repository at the time of the audit.

**F. Implementation.** Phase 7 writes the five missing documents from `RESULTS.md`, `REDTEAM_60.md`, `FAILURES.md` and `RC_RESULTS.md`; the six existing engine documents are reconciled with the release candidate.

**G. Reliability.** Existence is mechanical; content consistency needs review against the code and VP.

**H. Failure.** A deliverable that quotes a number without its test, or that describes removed features as present, fails the audit; the remedy is to rewrite the text, never to keep it with a caveat.

**I. Validation.** C39-1 for existence; VP §6.2 and VP-H1…VP-H3 for wording.

**J. APEX integration.** All modules; M25 and M26 texts must equal the documents' honesty statements.

**K. Sources.** Spec §37; [VP §6.2, §7]; [BUILD_PLAN S20]; [C39-1].

### 2.2 Pre-flight (VP §3.0, VP-0a…VP-0e)

**A-B.** Before any APEX output is read, the plan is frozen, the data touch is audited, the harness and the stress checker are proven able to fail, and the Python reference passes its unit tests [VP §3.0].

**C. Mechanism and status.**

| Item | What | Pass | Status |
|---|---|---|---|
| VP-0a | prereg hash; script, data and code SHA-256; PineTS version | file present | PRECONDITION MET (`prereg.sha256`, frozen 2026-12-04T09:18:53Z) |
| VP-0b | data-touch audit | `DATA_TOUCH.md` present | PRECONDITION MET; result: no plan window is fresh |
| VP-0c | harness controls on NQ 1h, GC 1h, ES 5m, BTC 1h | 12/12 on each; a failed control voids T4-T7 there | PENDING: the 2026-12-04 PASS was on the pre-H-17 harness and does not count (DEV-1) |
| VP-0d | stress self-test | 13/13 planted defects; the clean model passes C1, C2, C4-C8 | PASS on 2026-12-04; must be re-run at the pinned commit (DEV-1: "every VP-0, VP-C, VP-R, P6-S1 and §4 test") and for the generator 1.2.0 hash (DEV-23) |
| VP-0e | SUT-R unit tests against `apex_math_reference.py` | 0 failures | PENDING at the pinned commit |

**D-G.** Pass rules as stated. The controls test the harness, not APEX.

**H. Failure.** A failed VP-0c control voids T4-T7 (prefix, start point, reload, live) on that dataset.

**I-J.** Gates every repaint claim (AC-4).

**K. Sources.** [VP §3.0, DEV-1]; `apex/APEX_TESTS/phase6/VP0_CONTROLS.md`, `DATA_TOUCH.md`, `prereg.sha256`.

### 2.3 Static, formula and parity checks (AC-1, AC-2, AC-3)

**A. Concept.** The script must pass its static rules, compute the formulas ARCH and MATH define, and agree with the independent Python reference (SUT-R) on every dataset both can run.

**B. Foundation.** VP §3.1 (VP-C1…VP-C5 as amended by DEV-56: VP-C2 without the break-even example, VP-C3 without the M22/M23 outputs, VP-C5 without X-PERM).

**C. Mechanism.** Lints and Pine-reality checks (VP-C1); formula cases (VP-C2, VP-0e); per-bar parity SUT-P vs SUT-R (VP-C3, VP-C4, X-PAR); invariants (VP-C5: X-EVT, X-MERGE, X-ARRIVE, X-CAPS, X-LEARN, X-VOLINV).

**D. Mathematics.** Parity residuals are allowed only as named PineTS divergences (OT §5 R-1…R-13) or the nine-digit comparison class (R-72, DEV-51).

**E. Data.** NQ 1h, ES 5m, GC 1h, BTC 1h and the stress scenarios [VP §2].

**F. Implementation.** `check_apex.py` (missing), `ref/apex_ref.py` (exists), the probe and contract (missing; BUILD_PLAN S20 maps the contract to the 14 data-window titles).

**G. Reliability.** Two implementations written from the same specification can share a misreading; the formula cases and the planted controls are the guard.

**H. Failure.** A parity break is a SUT-P or SUT-R defect until named otherwise.

**I. Validation.** AC-1, AC-2, AC-3 [VP §6.1].

**J. APEX integration.** M01-M18, M20, M21, M24-M26 as amended by R-106.

**K. Sources.** [VP §3.1, §6.1, DEV-51, DEV-56]; [OT §5].

### 2.4 Repaint audit (Part XVIII §26, §26.1; atlas 18 §7.2) → `APEX_REPAINT_AUDIT.md`

**A. Concept.** "A claim of no repaint must be supported by the testing methodology" (spec §26.1). The audit answers each §26 item and each of the 15 checklist questions with evidence, or with NOT RUN and the reason.

**B. Foundation.** Spec §26 (nine audit items, four rules) and §26.1 (five equivalence checks); ARCH §15 (repaint rules 1-16 and 7b; rule 16, marker placement, removed by R-106); atlas 18 §7.2 (each item "must be answered 'yes', with evidence, in `APEX_REPAINT_AUDIT.md`"); VP §3.2 (VP-R1…VP-R7).

**C. Mechanism.** Static lints (VP-R5), prefix runs (VP-R1, OT T4), reload with default inputs (VP-R2, OT T6), start-point parity (VP-R3 = P6-S1, OT T5), live approximation (VP-R4, OT T7, E13 C7), event placement (VP-R6, re-pointed by DEV-56 to the DOL alerts: class 8 on the bar where the shown target's key or side changes, class 9 on the one-tick trade-through bar), HTF reads (VP-R7), and the user's Bar Replay, reload and live-alert checks.

**D. Mathematics.** Pass rules are 0 mismatches for VP-R1, VP-R2, VP-R4 (confirmed values), VP-R5, VP-R6 and VP-R7 (outside named OT R-1 cases); P6-S1 uses DEV-50's attributed-cause rules with ≥ 98% tail agreement and a 2·H limit on unattributed disagreements.

**E. Data.** The four VP-0c datasets; stress scenarios S01-S50 plus S43b/S48b (generator 1.2.0) and the volume controls S15c-S18c.

**F. Implementation.** Mapping tables §3.4 (spec §26) and §3.5 (15-item checklist).

**G. Reliability.** Offline tick replay cannot see a value that differs between a committed real-time bar and a reload (E13 R10.3); those constructs are excluded by static lints (ARCH §15 row 9). TradingView behaviour is unverified until the user's checklist.

**H. Failure.** Any repaint FAIL blocks the wording "Confirmed values do not change on later bars" (VP §6.2) and is recorded in `FAILURES.md` and `APEX_REPAINT_AUDIT.md`.

**I. Validation.** AC-4 (VP-R1, VP-R2, VP-R4, VP-R6 re-pointed, VP-R7 and the T3 controls), AC-5 (P6-S1 as amended), AC-7 tests 53-60.

**J. APEX integration.** Every module with state; M13 (HTF), M17 (targets, "DOL side"), M20 (path, cone; tail-only class with a length condition, R-106 item 8), M24 (alerts).

**K. Sources.** Spec §26-§26.1; [ARCH §15; §20.2 R-106 items 8-9]; [atlas 18 §7.2]; [VP §3.2, DEV-50, DEV-56]; [E13 R10.3].

### 2.5 The 60 red-team tests (Part XXI §29) → `REDTEAM_60.md`

**A. Concept.** Sixty adversarial situations (data 1-12, structure 13-22, liquidity 23-33, signal 34-43, forecast 44-52, Pine 53-60), each with scenarios, expectations, checks and a planned offline status [VP §4].

**B. Foundation.** Spec §29; VP §4.1-§4.8; DEV-56 strikes marker, cost and scenario clauses and re-points 15 tests to the DOL view.

**C. Mechanism.** Each test runs both SUTs on its scenarios and evaluates the E13 checks C1-C9 and the APEX X-assertions with `check_apex.py`.

**D. Mathematics.** Pass rules are in VP §4.2 (X-assertions) and E13 §2.2 (C1-C9).

**E. Data.** Stress scenarios (E13, generator 1.2.0), D1-D7 real windows, variants V-FAST, V-H120, V-H20, V-H5, V-MAXOBJ, V-LEARN, V-EVENTS, V-ALERTS (classes 8-15) [VP §4.1 as amended].

**F. Implementation.** §3.3 lists all 60 with their planned status and the R-106 effect.

**G. Reliability.** The "Status" column in VP §4 is **planned offline runnability**, not an execution record: "RUN" means "can run offline", and none has run on APEX.

**H. Failure protocol (VP §4.9).** Reproduce on the smallest scenario and bar range; document in `apex/APEX_TESTS/phase6/FAILURES.md` (test, scenario, bar, expected, observed, both SUTs' values); classify the root cause (SUT-P defect, SUT-R defect, named PineTS divergence, architecture ambiguity); fix under the Phase 5 rules; re-run; record what remains in `APEX_DATA_LIMITATIONS.md` or `APEX_REPAINT_AUDIT.md`.

**I. Validation.** AC-7 ("the 60 red-team tests as re-pointed"; an out-of-scope clause is never counted as a PASS).

**J. APEX integration.** All kept modules. KB 38 §2.2 and §3 list the DOL v2 failures the audit must show fixed and the check for each (for example tests 35, 41 and 43 with X-ALERT, X-CHAL and X-DOL for FM1; X-CAPS and E13 C5 for FM6; test 7 and X-GAP for FM8).

**K. Sources.** Spec §29; [VP §4, DEV-23, DEV-56]; [E13 §2.2, §8].

### 2.6 Pre-registered statistics and conformance checks → `RESULTS.md`, `APEX_STATISTICAL_VALIDATION.md`, `APEX_PERFORMANCE_REPORT.md`

**A. Concept.** The numbers the chart shows (a K4 probability, an 80% range, a Draw Score rank) are claims; each has a pre-registered test.

**B. Foundation.** ARCH §19.2; VP §3.4-§3.7 as amended by DEV-56.

**C. Mechanism and status.**

| Item | Question | Status |
|---|---|---|
| P6-P1 | availability and false-label rate (FLR ≤ 2%) of the K4 gate | PENDING (AC-11) |
| P6-P1b | debiased ECE veto | PENDING |
| P6-F1 | √k cone interpolation between anchors | PENDING (AC-12) |
| P6-R1 | every-bar engine within TradingView's time limit (Profiler, 20k-40k bars) | NOT RUN (platform; user) |
| P6-S1 | start-point parity: targets, "DOL side", Dist, Draw Score, K4/Reach, the M20 class, Vol percentile; planted controls including PC-CZ1 | PENDING (AC-5); K4 identity NOT RUN on SUT-P datasets (R-95, DEV-54); the M20 clause binds only on long-enough pairs (R-106 item 8) |
| P6-M1, P6-M2, P6-M3, P6-B1 | marker harm, rarity, range requirement, break cost | OUT OF SCOPE |
| VP-D1…VP-D7, VP-D9, VP-D10, VP-D12 | conformance of the claims (Draw Score ordering, frozen prior, OE50, cone coverage, regime persistence, lifecycle, sessions, K4 availability, warm-up, first-touch geometry) | PENDING; VP-D1 feeds AC-15, VP-D4 feeds AC-13 |
| VP-D8, VP-D11 | costs; why NEUTRAL | OUT OF SCOPE |
| RT-1…RT-10 | research tests carried by the ledger (non-blocking unless stated) | PENDING; results stay RESEARCH |
| §3.7 | forecast metrics per outcome; path vs random walk; ablation of the shipped prior terms and OE50 | PENDING; trade baselines and trading metrics OUT OF SCOPE |

**D. Mathematics.** Dependence-aware intervals (n_eff = n/H, block bootstrap or HAC, whichever is larger), chronology only, embargo H + 513 bars [VP §5].

**E. Data.** No fresh window exists (VP-0b), so positive results are replications on design data and are labelled so [VP §2.2; AI-V8 is void under DEV-56, the limit stands].

**F-G.** As VP §3.4-§3.7.

**H. Failure.** A failed conformance check withdraws or relabels the wording it would unlock (VP §6.1 "on failure" column), for example "≈ x% observed" for a cone that under-covers.

**I. Validation.** AC-11, AC-12, AC-13, AC-15.

**J. APEX integration.** M17 (Draw Score), M20 (cone), M21 (prior, OE50, K4 gate).

**K. Sources.** [ARCH §19.2]; [VP §3.4-§3.7, §5, DEV-48, DEV-54, DEV-56].

### 2.7 Budgets and runtime (AC-8, OT T10, P6-R1)

**A-B.** Platform limits: 64 plot counts, 40 request calls and 127 tuple elements, drawing and collection caps, an execution-time limit [KB 34 §2.4; ARCH §16].

**C. Mechanism.** RC-PLOT and the comment ledgers at S20; T10 object counts and ms/bar; the user's Profiler run.

**D. Budgets after R-106.** 22 declared plot counts (14 plots + 8 `alertcondition`s), probe ≤ 42; 8 request calls / 60 elements; worst-case drawings ≈ 76 lines / 41 boxes / 54 labels / 2 polylines; per-bar work ≈ 5.7k average, 10-12k worst (a code count, NOT measured) [ARCH §20.2 R-106 item 10].

**E-G.** PineTS ms/bar figures are relative proxies only (E13 C9; STEP_LOG). Compiled size (IL tokens) cannot be read offline; checkpoint 3 is the only size test [BUILD_PLAN S20].

**H. Failure.** Over budget → the §16.6 reduction ladder; never `last_bar_index` [ARCH §23.1 risk R-1].

**I. Validation.** AC-8; T10 in `RC_RESULTS.md`; P6-R1 (user).

**J-K.** M25, M26; [ARCH §16, §20.2 R-106]; [BUILD_PLAN S20]; [VP §3.4 P6-R1, DEV-56].

### 2.8 In-platform checks (the user) → AC-16, `COMPILE_FEEDBACK.md`, `APEX_REPAINT_AUDIT.md`

**A-B.** Five things only TradingView can show: compile, Bar Replay, a live alert across a reload, the Profiler, mobile tooltips [VP §6.3 as amended by DEV-56; BUILD_PLAN S20 user checklist].

**C. Mechanism.**
1. Paste and compile the release candidate; record errors and warnings (a one-hour ban follows three warnings in a row, so only the release candidate is compiled; VP §6.3, ARCH §23.1 risk R-10).
2. Check that the default chart shows only the DOL target.
3. Bar Replay Forward over 200 bars on NQ1! 5m and BTCUSD 1h; compare the shown DOL (line or zone and label), the other-side target when it is on, and the alerts with a fresh load at the end bar.
4. Create one bundled alert, let one confirmed event fire live, reload, and confirm the event sits on the same bar.
5. Profiler on a 20k-bar 1m chart and a 40k-bar 5m chart (P6-R1).
6. Note the first-bar time in the tooltip, reload, and expect that a target formed before the first bar may change (R-69).
7. Optional: open the DOL label tooltip on TradingView mobile.

**D-E.** None.

**F. Status.** Compile checkpoint 1 (after S9): "Not tested yet" (2026-12-16); checkpoint 2 moved to S16 by R-106; checkpoint 3 at S20. All NOT RUN.

**G-H.** Until these run, the wording "… and in TradingView Bar Replay" and "Compiles in TradingView" stays locked (VP §6.2).

**I. Validation.** AC-16 blocks TradingView claims, not delivery.

**J-K.** [VP §6.2, §6.3, DEV-56]; [BUILD_PLAN S16, S20]; `apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md`.

### 2.9 Wording and honesty (VP §3.3, §6.2)

**A-C.** Every sentence the product or the documents show must be unlocked by a named result. VP-H1 (L-WORDS: "edge" only in listed negations), VP-H2 (runtime typing: "%" only with "±" from K4 or "n " from an R record), VP-H3 (re-pointed by DEV-56: the DOL tooltip's tested sentence equals R-106 item 5, and the tooltip and every alert carry "not a trade signal").

**D. Unlock table (VP §6.2 after DEV-56).**

| Wording | Requires | Status |
|---|---|---|
| "Confirmed values do not change on later bars (tested offline …)" | AC-4, AC-5, AC-7 tests 55-60 proxies | locked |
| "… and in TradingView Bar Replay" | the above + the user's Bar Replay | locked |
| "Compiles in TradingView" | user compile checkpoint 3 | locked |
| "PoT(H): x% ± y (calibrated on this chart)" | AC-11 + that chart's gate ON | locked |
| "80% of closes H bars ahead fell inside this range" | AC-12 + AC-13 | locked |
| "Nearer liquidity in ATR is reached more often; the Draw Score ranks that" | AC-15 | locked |
| any edge, win-rate or accuracy claim | never in v1 | permanently locked |

**E-H.** A failed unlock leaves the fallback wording in place; a document that uses locked wording fails the audit.

**I-K.** AC-6; [VP §3.3, §6.2, DEV-56]; [ARCH §20.2 R-106 items 5, 6, 11].

### 2.10 The hostile final review (Part XXX §38)

**A-B.** Nineteen questions a hostile quantitative researcher would ask; "if the answer to any major question reveals a defect, address it" [spec §38].

**C. Mechanism.** Each question is answered in a named deliverable from named results (§3.8). Some answers are already fixed by the research (for example, E1 found no path that beats the zero-drift random walk and E2, still provisional, found no rule with a measured edge; APEX therefore makes no direction claim), and the audit's job is to confirm the product says so.

**D-G.** As the cited results.

**H. Failure.** A question whose answer is "yes, a defect" goes through the failure protocol, not into a caveat.

**I.** The answers are written in Phase 7 and cross-checked against `RESULTS.md`.

**J-K.** All modules; spec §38; KB 37 §4; KB 38 §3.

---

## 3. Index tables

### 3.1 Part XXIX deliverables [C39-1 §1]

| Deliverable | Exists | Produced by | Final audit checks |
|---|---|---|---|
| `APEX_ULTIMATE.pine` | yes (S11, 6,184 lines) | Phase 5 S12-S20 | AC-1…AC-8, AC-16; header ledgers (requests, 22 plot counts, drawing caps); "DOL only" defaults |
| `APEX_ARCHITECTURE.md` | yes | Phase 4 + rulings | consistent with the release candidate; R-106 removals marked |
| `APEX_MATHEMATICS.md` | yes | Phase 4 | VP-C2 formula cases |
| `APEX_FEATURE_REGISTRY.md` | yes | Phase 4 | every shipped feature listed with weight and reliability; removed ones marked |
| `APEX_DOL_SPECIFICATION.md` | yes | Phase 4 | X-DOL, X-CHAL, X-BAND, X-WHY behaviour matches the text |
| `APEX_FORECASTING_SPECIFICATION.md` | yes | Phase 4 | P6-F1, VP-D4 and the M20 class match the text |
| `APEX_STATISTICAL_VALIDATION.md` | **no** | Phase 7 from `RESULTS.md` | P6-P1, P1b, F1, S1, VP-D results with intervals and n |
| `APEX_REPAINT_AUDIT.md` | **no** | Phase 7 | §3.4, §3.5 answered with evidence or NOT RUN |
| `APEX_PERFORMANCE_REPORT.md` | **no** | Phase 7 | forecast metrics, random-walk baseline, ablation; "trading metrics out of scope by user decision" |
| `APEX_DATA_LIMITATIONS.md` | yes | Phase 4, extended in Phase 7 | every NOT RUN item, every named PineTS residual, the no-fresh-window limit |
| `APEX_USER_GUIDE.md` | **no** | Phase 7 | only unlocked wording (§2.9); the R-69 first-bar disclosure |
| `APEX_CHANGELOG.md` | **no** | Phase 7 | "all changes from the original DOL Engine v2": the DOL_V2_MIGRATION M-IDs and the KB 38 §3 register |
| `APEX_KNOWLEDGE_BASE/` | yes | Phase 3 | folder index complete; every number tagged |
| `APEX_TESTS/` | yes | Phases 5-6 | `phase5/` and `phase6/` hold scripts, fixtures and results with hashes |

### 3.2 Phase 6 result files (VP §7) [C39-1 §2]

| File | Content | Exists |
|---|---|---|
| `apex/APEX_TESTS/phase6/prereg.sha256` | plan hash + UTC | yes |
| `apex/APEX_TESTS/phase6/DATA_TOUCH.md` | VP-0b audit | yes |
| `apex/APEX_TESTS/phase6/ref/apex_ref.py` | SUT-R | yes (not checked by C39-1; seen with `ls`) |
| `apex/APEX_TESTS/phase6/sim/` | P6-P1/P1b simulator, truth table, seeds | no (not checked by C39-1; absent from `ls`) |
| `apex/APEX_TESTS/phase6/check_apex.py` | X-assertions | no |
| `apex/APEX_TESTS/phase6/RESULTS.md` | pre-registered statistics, conformance checks | no |
| `apex/APEX_TESTS/phase6/REDTEAM_60.md` | the 60 tests | no |
| `apex/APEX_TESTS/phase6/FAILURES.md` | every FAIL under the §4.9 protocol | no |
| `apex/APEX_TESTS/phase5/RC_RESULTS.md` | OT T1-T10 dry run at S20 | no |
| `apex/validation/stress/contracts/apex.json`, `probes/apex_probe.pine` | the APEX exposure for E13 | no |
| `apex/research/experiments/E13_stress_suite.md` | its placeholder replaced by APEX vs v2 results (§5 item 12; DEV-34) | placeholder only |

### 3.3 The 60 red-team tests (VP §4 as amended by DEV-56)

"Offline plan" is VP's planned runnability; **none has been executed on APEX.** Every result lands in `REDTEAM_60.md`; every FAIL also in `FAILURES.md`. "Struck" means DEV-56 removed the marker, cost or scenario clauses quoted in DEV-56 and the rest of the test stands; "re-pointed" means the expectation was rewritten for the DOL view.

| # | Test | Scenarios | Offline plan | R-106 / DEV-56 |
|---|---|---|---|---|
| 1 | Low-volume market | S13, S14, S18; D7 | RUN | struck (thin-window cost, X-NEUTRAL) |
| 2 | Missing volume | S15-S17 (+ controls) | RUN | unchanged |
| 3 | Sudden volume spike | S18 | RUN | unchanged |
| 4 | Extremely low ATR | S01, S02, S14, S36 | RUN | struck (no marker in the flat block, X-NEUTRAL) |
| 5 | Extremely high ATR | S03, S04 | RUN | re-pointed (Hys-B and shock as readouts) |
| 6 | Large gap | S05; D1 | RUN | struck (N3) |
| 7 | Futures rollover | S23-S26; D1 roll days | RUN | unchanged |
| 8 | Unusual tick size | S33-S36, S25; D7 | RUN | X-SCALE as amended (default-input trio) |
| 9 | Overnight session | S27-S29 | RUN | struck (halt as a break inside CRR′) |
| 10 | Daylight-saving transition | S30-S32 | RUN | unchanged |
| 11 | Exchange holiday | S13 | RUN | unchanged (post-holiday PDH/PDL parity NOT RUN; DEV-45, R-55) |
| 12 | Different asset class | S28, S29, S37, S38; D4, D6, D7 | RUN | struck (costs, N2) |
| 13 | No clear swing structure | S08 | RUN | struck (marker ceiling, X-NEUTRAL) |
| 14 | Repeated equal highs | S42 | RUN | struck (X-RARE) |
| 15 | Repeated equal lows | S42 | RUN | struck (X-RARE) |
| 16 | Repeated pivot changes | S42, S08 | RUN | unchanged |
| 17 | Fake breakout | S06 | RUN | struck (no marker from a sweep) |
| 18 | Genuine breakout | S06, S43 | RUN | unchanged |
| 19 | Wick-only penetration | S06 | RUN | unchanged |
| 20 | Close beyond structure | S06, S43 | RUN | unchanged |
| 21 | Multiple overlapping ranges | S44 | RUN | unchanged |
| 22 | Contradictory HTF structure | S12 | RUN | re-pointed (A_c a readout; changes no target or DOL side) |
| 23 | Pool formation | S42, S43, S49 | RUN | unchanged |
| 24 | Repeated pool interaction | S43b, S06, S11; S43 for parity only (DEV-23) | RUN (S43b not yet run) | unchanged |
| 25 | Sweep | S43b, S48b, S06, S11; S43/S48 for parity only (DEV-24) | RUN (S43b, S48b not yet run) | unchanged |
| 26 | Sweep and reclaim | S11 | RUN | struck (no marker effect) |
| 27 | Acceptance beyond pool | S43b, S06; S43 for parity only (DEV-25) | RUN | unchanged |
| 28 | Partial mitigation | S49 | RUN | unchanged |
| 29 | Full mitigation | S49 | RUN | unchanged |
| 30 | Expiration | S49 | RUN | unchanged |
| 31 | Multiple competing targets | S44 | RUN | re-pointed (no leading side; R-19 hold; X-DOL) |
| 32 | Cluster duplication | S42, S44 | RUN | unchanged |
| 33 | Target disappearing incorrectly | S49, S44, S05 | RUN | unchanged |
| 34 | Strong trend | S09, S10, S50 | RUN | struck (rarity, X-RARE) |
| 35 | Sideways market | S08 | RUN | re-pointed (DOL side changes only through the hold) |
| 36 | Reversal | S11 | RUN | re-pointed (terminal event with cause code; X-DOL) |
| 37 | Trend exhaustion | S50 | RUN | unchanged |
| 38 | Conflicting features | S12 | RUN | re-pointed (nothing changes the shown DOL; tooltips explain) |
| 39 | Missing feature | S17, S19-S21, empty event list | RUN | re-pointed (reason shown, never a 0 score) |
| 40 | Threshold boundary | S48b + constructed unit cases (DEV-26) | RUN | struck (the CRR′ and "b = 0.5 and 8" clauses) |
| 41 | Duplicate signal → duplicate alert | S43b, S42, S44, S06, S11 (S43 for parity only) | RUN | re-pointed (one event per class, side, key; one bundled alert per bar) |
| 42 | Signal invalidation → target lifecycle | S11, S50 | RUN | re-pointed (terminal bar with cause code) |
| 43 | Delayed confirmation → challenger timing | S48, S11, S44; V-FAST vs default | RUN | re-pointed (X-CHAL: 1 bar FAST, 2 BALANCED) |
| 44 | Flat market | S02 | RUN | unchanged |
| 45 | Strong trend (forecast) | S09, S50 | RUN | unchanged |
| 46 | Sudden reversal | S06, S11 | RUN | struck (shock blocks markers, X-REGIME) |
| 47 | Target reached early | S09, S10, S50 | RUN | re-pointed (class 9 and "Reached ✓" on the trade-through bar) |
| 48 | Target never reached | S02, S50 | RUN | re-pointed (no time expiry) |
| 49 | Volatility shock | S03 | RUN | re-pointed (readouts only) |
| 50 | Long forecast horizon | V-H120 on S02, S03, S09, S11, S50, S45 | RUN | unchanged |
| 51 | Short forecast horizon | V-H20, V-H5 + S41 | RUN | re-pointed (block ring size at H = 5) |
| 52 | Conflicting target ranking | S44 | RUN | unchanged |
| 53 | Maximum drawing objects | S45, S46, V-MAXOBJ | PARTIAL (rendering NOT RUN) | unchanged |
| 54 | Maximum practical historical window | S45; D3 | PARTIAL (plan depth and time limit → P6-R1) | unchanged |
| 55 | Insufficient warm-up data | S19-S21; `--bars 300` | RUN | re-pointed (DS warms up; warming line) |
| 56 | Realtime updates | S47, S48 (S48b once run); OT T7 (DEV-28) | APPROX (true realtime NOT RUN) | unchanged |
| 57 | Bar Replay | proxy: VP-R1 + S47 | NOT RUN (platform) | unchanged |
| 58 | Symbol change | proxy: fresh runs per preset | NOT RUN as a UI action; proxy | unchanged |
| 59 | Timeframe change | proxy: 1m, 5m, 1h, D, W runs | NOT RUN as a UI action; proxy | unchanged |
| 60 | Chart reload | proxy: VP-R2 + P6-S1 | NOT RUN as a UI action; proxy | unchanged |

Counts in this table: 28 tests lose clauses under DEV-56 (13 struck only, 15 struck and re-pointed); test 8 has the amended X-SCALE; 7 tests (53, 54, 56-60) depend at least partly on TradingView.

### 3.4 Spec §26 and §26.1 → planned evidence

| Spec item | Planned evidence | Lands in |
|---|---|---|
| Pivot confirmation | pools appear at their confirmation bar with `confT`, display anchor at the print candle (test 23); X-ARRIVE; VP-R1 | REPAINT_AUDIT |
| HTF confirmation | VP-R7 (≥ 275 D checks per dataset, new periods from `time[1]`); X-HTFQ; test 22 | REPAINT_AUDIT |
| Security requests | VP-R5 lints L-REQ (APX3, APX7); the request ledger (8 calls / 60 elements) | REPAINT_AUDIT |
| Realtime candle behaviour | VP-R4 (OT T7, real 5m sub-bars on ES 1h, E13 C7 on S47/S48); test 56; user checks 3-4 | REPAINT_AUDIT |
| Future references | VP-R1 prefix at 6 cuts; VP-R5 APX6 (no negative offset); L-LBI | REPAINT_AUDIT |
| Lookahead | VP-R1, VP-R7; harness control `leakHTF` in VP-0c | REPAINT_AUDIT |
| Signal placement | VP-R6 re-pointed: class 8 and class 9 placement, 0 misplacements | REPAINT_AUDIT |
| Alert timing | VP-R4 (no confirmed-only alert on an unconfirmed tick); X-ALERT; user check 4 | REPAINT_AUDIT |
| Forecast updates | X-PATH; the M20 tail-only class in P6-S1 (R-106 item 8); checklist item 13 | REPAINT_AUDIT, STATISTICAL_VALIDATION |
| "Use the actual confirmation time" | VP-R6; test 23 | REPAINT_AUDIT |
| "Separate provisional from confirmed" | VP-R4: churn only on `…Live` plots; checklist item 7 | REPAINT_AUDIT |
| "Keep provisional functionality optional" | the provisional tag and the provisional sweep alert are opt-in (R-106 items 5-6); input audit at S20 | REPAINT_AUDIT |
| "Never allow an unconfirmed preview to trigger confirmed alerts" | VP-R4; X-ALERT | REPAINT_AUDIT |
| §26.1 a live confirmed event appears historically in the same place | VP-R4 (approximation); test 56; user check 4 | REPAINT_AUDIT |
| §26.1 conditions identical | AC-3 parity (X-PAR); VP-R4 | STATISTICAL_VALIDATION |
| §26.1 targets not recalculated with future knowledge | VP-R1, VP-R2, P6-S1 | REPAINT_AUDIT |
| §26.1 lifecycle causally correct | X-LIFE, X-EVT, X-ARRIVE; tests 23-30; VP-D6 | REDTEAM_60, REPAINT_AUDIT |
| §26.1 forecast updates follow declared rules | X-PATH; P6-F1; the M20 class | STATISTICAL_VALIDATION |
| "Create a dedicated repaint audit document" | `APEX_REPAINT_AUDIT.md` | missing; Phase 7 |

### 3.5 Atlas 18 §7.2 repaint checklist (15 items) → planned evidence

Each item "must be answered 'yes', with evidence, in `APEX_REPAINT_AUDIT.md`". Offline counts from C34-1 are facts about the current S11 file, not answers.

| # | Question (short) | Planned evidence | Status |
|---|---|---|---|
| 1 | every decision inside `barstate.isconfirmed` | ARCH principle 3; static review at S20; VP-R1 | PENDING |
| 2 | every `request.security` `[1]`-shifted with `lookahead_on` | L-REQ (APX3, APX7) = 0 (VP-R5); VP-R7. C34-1: 7 `request.security(` calls, 7 `lookahead_on` mentions at S11 | PENDING |
| 3 | requested TF clamped (`f_tfSafe`); lower TF via `request.security_lower_tf` on confirmed bars | L-REQ R7 checks; X-HTFQ; test 59 proxy | PENDING |
| 4 | pivot objects created at the confirmation bar | test 23; X-ARRIVE; VP-R1 | PENDING |
| 5 | no `varip`, `barstate.isnew`, `isrealtime`, `timenow` in decisions | L-TIME (ARCH §15 row 9). C34-1: 0 `varip` at S11 | PENDING |
| 6 | confirmed alerts `freq_once_per_bar_close`; live alerts monotone | VP-R4; X-ALERT; user check 4 | PENDING |
| 7 | provisional outputs named `…Live`, distinct, off by default | VP-R4 churn rule; R-106 item 5 opt-in tag | PENDING |
| 8 | visibility from confirmed values with hysteresis | R-19 hold; X-DOL; X-CHAL; test 43 | PENDING |
| 9 | learned state bounded; start-point parity ≥ 98% | P6-S1 (AC-5); X-CAPS | PENDING |
| 10 | full run = truncated + streamed on confirmed bars | VP-R1, VP-R2 | PENDING |
| 11 | Bar Replay Forward = reloaded chart | user check 3; test 57 | NOT RUN (platform) |
| 12 | non-standard charts guarded | ARCH §15 row 14 (warning; path and cone hidden) | PENDING; **no VP test names it** (§7 Q2) |
| 13 | forecast path rebuilt only from confirmed state | X-PATH; the M20 class | PENDING |
| 14 | no `last_bar_index` or `calc_bars_count` in confirmed outputs | L-LBI (VP-R5). C34-1: 0 `last_bar_index` at S11 | PENDING |
| 15 | no negative `offset` | APX6 (VP-R5); harness controls for H-3/H-17 | PENDING |

### 3.6 Acceptance criteria after DEV-56

| AC | Reads | Status |
|---|---|---|
| AC-1 static | VP-C1, VP-R5 | PENDING |
| AC-2 formulas | VP-C2 (as amended), VP-0e | PENDING |
| AC-3 parity | VP-C3, VP-C4, X-PAR | PENDING |
| AC-4 no repaint, placement exact | VP-0c, VP-R1, VP-R2, VP-R4, VP-R6 (re-pointed), VP-R7 | PENDING |
| AC-5 start-point parity | P6-S1 as amended (K4 and M20 identities NOT RUN where they do not bind) | PENDING |
| AC-6 invariants and honesty | VP-C5 without X-PERM; VP-H1…VP-H5 (H1 and H3 as amended) | PENDING |
| AC-7 the 60 tests | §3.3 | PENDING |
| AC-8 budgets | 22 declared plot counts; probe ≤ 42 | PENDING |
| AC-9, AC-10, AC-14 | marker kill rule, marker rarity, break cost | OUT OF SCOPE |
| AC-11 K4 gate | P6-P1 | PENDING |
| AC-12 cone interpolation | P6-F1 | PENDING |
| AC-13 cone coverage ≥ 0.74 at n_eff ≥ 25 | VP-D4 | PENDING |
| AC-15 Draw Score orders reach | VP-D1 | PENDING |
| AC-16 user checklist | VP §6.3 | NOT RUN (platform) |

### 3.7 Spec §34 definition of done → where the audit answers it

| Group | Answered by | Status |
|---|---|---|
| Research quality | the knowledge base (KB folders, KB 37 index); `APEX_DATA_LIMITATIONS.md` | partly met (KB written); PENDING review |
| Mathematical quality (formulas, units, normalisation, lookbacks, missing data, redundancy, no leakage) | AC-2; VP-C2; E9 redundancy (participation ratio 2.51-2.75); VP-R1 | PENDING |
| Engineering quality (v6, types, HTF logic, objects, no compile errors) | AC-1, AC-8; compile checkpoints 2-3 | PENDING; checkpoint 1 compiled S0-S11 (0 errors, 0 warnings, renders; COMPILE_FEEDBACK.md, `d310497`); later steps not compiled |
| Signal quality (confirmed conditions, invalidation, neutral state, duplicate prevention, historical and realtime) | under R-106 there are no signals; the DOL alerts answer duplicate prevention and timing (X-ALERT, VP-R6, VP-R4) | marker parts OUT OF SCOPE; alert parts PENDING |
| Forecast quality (fixed outcomes, horizons, uncertainty, OOS, baselines) | P6-F1, VP-D4, tests 50-51, §3.7 forecast metrics | PENDING; no fresh window (VP-0b) |
| Trading quality (costs, slippage, market limits, no guarantees, no fabricated results) | R-106: no trade outputs; DATA_LIMITATIONS states market limits; VP-H1 and L-WORDS forbid claims | costs OUT OF SCOPE; honesty parts PENDING |
| Visual quality (clean display, readable BUY/SELL, one forward path, no clutter, settings) | R-106 "DOL only" default; path OFF by default and grey; S20 input hygiene | BUY/SELL OUT OF SCOPE by user decision; rest PENDING |

### 3.8 Part XXX: the 19 questions → where each will be answered

| # | Question | Answered in | From |
|---|---|---|---|
| 1 | Actual predictive value? | STATISTICAL_VALIDATION | VP-D1 (Draw Score ordering), AC-11, AC-12/13; E1 and E2 nulls for direction (KB 37 §2.2) |
| 2 | Only describes the past? | STATISTICAL_VALIDATION | the same; reach measured H bars ahead, never fitted on the shown bars |
| 3 | Signals late? | REPAINT_AUDIT | no signals under R-106; DOL alert placement VP-R6; tests 43, 47 |
| 4 | Pivots backdated? | REPAINT_AUDIT | checklist items 4, 15; test 23; APX6 |
| 5 | Targets use unavailable information? | REPAINT_AUDIT | VP-R1, VP-R7, P6-S1; checklist 2-3 |
| 6 | Probabilities calibrated? | STATISTICAL_VALIDATION | P6-P1, P6-P1b; VP-H2 (no "%" without "±") |
| 7 | Weights defensible? | FEATURE_REGISTRY, MATHEMATICS | the evidence ledger's zero-weight list; VP-D2 |
| 8 | Several features measuring the same thing? | STATISTICAL_VALIDATION | E9 (22 trend and momentum features hold about 2.6 effective dimensions in all 15 datasets); E15; the §3.7 ablation |
| 9 | Works across instruments? | PERFORMANCE_REPORT, DATA_LIMITATIONS | per-dataset results; A-44 cap; ARCH §23.1 risk R-15 (no FX, equity or options data) |
| 10 | Works across regimes? | PERFORMANCE_REPORT | per-tercile results; VP-D5 |
| 11 | Fails during volatility changes? | REDTEAM_60 | tests 4, 5, 46, 49 |
| 12 | Useful over longer horizons? | STATISTICAL_VALIDATION | tests 50-51; P6-F1; E17 |
| 13 | Outperforms simple baselines? | PERFORMANCE_REPORT | the random-walk path baseline; the M26 random-level baseline; trade baselines OUT OF SCOPE |
| 14 | Too complicated? | CHANGELOG, USER_GUIDE | the S20 size report; "DOL only" default |
| 15 | Would removing 30% of features help? | PERFORMANCE_REPORT | §3.7 ablation (prior terms, OE50); E15 feature-group evidence |
| 16 | Displayed projection informative? | STATISTICAL_VALIDATION | AC-12, AC-13; E1 (no drift beats the random walk), so the path is flat, grey and OFF by default |
| 17 | Every major feature explainable? | FEATURE_REGISTRY, USER_GUIDE | VP-H3 tooltip text |
| 18 | Can a user reproduce the claims? | RESULTS.md, USER_GUIDE | commands, pinned commit and hashes (VP §5 item 14); the user checklist |
| 19 | All failure conditions documented? | FAILURES.md, DATA_LIMITATIONS, REPAINT_AUDIT | VP §4.9; KB 38 register |

---

## 4. Conclusions

| Item | Decision | Evidence |
|---|---|---|
| Report the audit as PENDING until Phase 6 runs; state NOT RUN items as such in every deliverable | INCLUDE-CORE | §0; VP §6.1 AC-16 |
| Read out-of-scope tests as OUT OF SCOPE, never as passed or "not applicable, so pass" | INCLUDE-CORE | VP DEV-56 |
| Re-run VP-0c and VP-0d at the pinned post-H-17 harness commit before reading any repaint result | INCLUDE-CORE | VP DEV-1 |
| Answer every §26 item and every atlas 18 §7.2 question in `APEX_REPAINT_AUDIT.md` | INCLUDE-CORE | spec §26.1; atlas 18 §7.2 |
| A positive conformance result is a replication on design data, not an out-of-sample confirmation | INCLUDE-CORE (wording) | DATA_TOUCH §1 |
| Trading metrics and trade baselines in the performance report | EXCLUDE (out of scope by user decision) | R-106; DEV-56 |

---

## 5. Definition differences

| # | Term | Version A | Version B | Which governs |
|---|---|---|---|---|
| D-1 | "Status: RUN" in VP §4 | planned offline runnability | an executed result | VP's own meaning (planned); this document never reads it as executed |
| D-2 | out-of-scope test | "not applicable" (the usual audit convention, often counted as a pass) | "out of scope by user decision, never counted as passed" | VP DEV-56 |
| D-3 | plot budget | atlas 18 §7.3: ≤ 35 plot counts | ARCH: 22 declared (after R-106), ≤ 64 at every step, transient ≤ 42 | ARCH (R-106 item 10) |
| D-4 | request budget | atlas 18 §7.3: ≤ 5 calls, ≤ 100 elements | ARCH A-1: 8 calls, 60 elements | ARCH |
| D-5 | "repaint" | any change of a displayed value | a confirmed value that changes later; `…Live` values may change by design | ARCH §15 |
| D-6 | spec §34 "Readable BUY/SELL", §23 markers by default | required by the spec | removed by the user (R-106) | the user decision, recorded in SPEC_RECONCILIATION §2 |

---

## 6. Red-team notes

1. **This document is easy to over-read.** Every row says PENDING, NOT RUN or OUT OF SCOPE except four preconditions. Nothing here is evidence that APEX works.
2. **The proxies are weaker than the actions they stand in for.** Tests 58-60 run offline proxies; E13 R10.3 showed that tick replay cannot see commit-vs-reload divergence. Only static lints guard those constructs offline.
3. **No fresh data.** VP-0b found no fresh window, so every Phase 6 statistic is computed on data the design has touched. The documents must say "replication", not "out of sample".
4. **New assertions have no track record.** X-DOL, X-CHAL, the "DOL side" start-point class and PC-CZ1 were added on 2026-12-16 and have never run; their planted control must FAIL before any PASS is read.
5. **A gap in coverage.** Atlas 18 checklist item 12 (non-standard charts) has an ARCH rule but no VP test.
6. **The harness controls carry no alerts.** VP-0c runs the prefix self-test without alerts, so the alert-key comparison used by VP-R1/R2 and the unconfirmed-tick alert count used by VP-R4 have never been shown to flag a known-bad alert construct (`VP0_CONTROLS.md` §1.5 item 3). A planted alert control should FAIL before an alert verdict is read.

---

## 7. Open questions

| # | Question | Why it matters | How to close |
|---|---|---|---|
| Q1 | Which harness commit will Phase 6 pin? | DEV-1 requires one commit for every VP-0, VP-C, VP-R, P6-S1 and §4 run | recorded in `RESULTS.md` with the three harness SHA-256 |
| Q2 | Which test covers the non-standard chart guard (checklist item 12)? | no VP test names it | a VP deviation adding a check, or a NOT RUN entry in REPAINT_AUDIT with the reason |
| Q3 | Will the overhauled DOL v2 be run through E13 for the CHANGELOG's "before" column? | E13 ran the pre-overhaul baseline only | optional E13 §8 item 5 |
| Q4 | Will the user run compile checkpoint 2 at S16? | checkpoint 1 was "Not tested yet" | COMPILE_FEEDBACK |

---

## 8. Checks run for this document

**C39-1, deliverables and Phase 6 file status.** Read-only; lists the Part XXIX deliverables and VP §7 result files as EXISTS or MISSING, re-hashes the frozen VP prefix, and lists the Phase 5 snapshots and the latest gate.

```
bash apex/APEX_KNOWLEDGE_BASE/39_FINAL_AUDIT/checks/audit_status.sh
```

Result at 2026-12-16T22:54:38Z (unchanged from the 22:45:44Z run):
- deliverables: EXISTS `APEX_ULTIMATE.pine`, `APEX_ARCHITECTURE.md`, `APEX_MATHEMATICS.md`, `APEX_FEATURE_REGISTRY.md`, `APEX_DOL_SPECIFICATION.md`, `APEX_FORECASTING_SPECIFICATION.md`, `APEX_DATA_LIMITATIONS.md`, `APEX_KNOWLEDGE_BASE`, `APEX_TESTS`; MISSING `APEX_STATISTICAL_VALIDATION.md`, `APEX_REPAINT_AUDIT.md`, `APEX_PERFORMANCE_REPORT.md`, `APEX_USER_GUIDE.md`, `APEX_CHANGELOG.md`;
- Phase 6 files: EXISTS `prereg.sha256`, `DATA_TOUCH.md`; MISSING `check_apex.py`, `RESULTS.md`, `REDTEAM_60.md`, `FAILURES.md`, `phase5/RC_RESULTS.md`, `contracts/apex.json`, `probes/apex_probe.pine`;
- VP frozen prefix (lines 1-482): MATCH `95f9b2da…a47f3`;
- Phase 5: snapshots S0-S11; latest gate "S11 gate · 2026-12-16T21:39:34Z".

Supporting check: C34-1 (`bash apex/APEX_KNOWLEDGE_BASE/34_PINE_SCRIPT_V6/checks/toolchain_facts.sh`) at 2026-12-16T22:44:25Z: live file 6,184 lines, sha `3f8d214db6c133ee…`; 7 `request.security(`, 1 `request.security_lower_tf(`, 7 `lookahead_on`, 0 `varip`, 0 `last_bar_index`; lint self-test PASS.

---

## 9. Sources

**[PROJ] this project.**
- `dev-notes/brief/APEX_INFINITY_SPEC.md` Parts XVIII, XXI, XXVI, XXIX, XXX.
- `apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md` §3-§8 and DEV-1, DEV-23, DEV-48, DEV-50, DEV-51, DEV-54, DEV-56.
- `apex/APEX_ARCHITECTURE.md` §15, §16, §19.2, §20 A-1, §20.2 R-55, R-69, R-95, R-106, §23.1.
- `apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md` §1, S16, S20.
- `apex/MARKET_KNOWLEDGE_BASE/18_pine_v6_implementation.md` §7.2-§7.3.
- `apex/APEX_TESTS/phase6/prereg.sha256`, `DATA_TOUCH.md`, `VP0_CONTROLS.md`; `apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md`.
- `apex/research/experiments/E13_stress_suite.md` (§2.2, §8, R10.3).

**[DOC], [EDU], [PH], [PRE].** None.

---

## 10. Outcome (2026-12-23)

Results: `apex/APEX_TESTS/phase6/RESULTS_SUMMARY.md`. Causes and rulings: VALIDATION_PLAN DEV-105. Reports: `APEX_REPAINT_AUDIT.md`, `APEX_STATISTICAL_VALIDATION.md`, `APEX_PERFORMANCE_REPORT.md`. All 14 deliverables of Part XXIX exist (the guide and the changelog as `USER_GUIDE.md` and `CHANGELOG.md`). Nothing has been seen on TradingView or fbcharts.

The hostile questions of spec Part XXX:

| Question | Answer |
|---|---|
| Is there actual predictive value? | Nearness predicts reach. Beyond that, none was found: random levels at the same distance do as well |
| Does it only describe the past? | The levels are past levels. The target is a statement about where price may go, without an edge |
| Are signals late? | There are no trade signals. A target changes at a candle's close |
| Are pivots backdated? | A pivot counts only from the candle that confirms it. Prefix tests: 0 differences |
| Are targets selected with later information? | No sign of it: prefix, reload and piece-by-piece tests 0 differences, planted leaks caught |
| Are the probabilities calibrated? | Roughly: slope 0.87, mean 46.3% against 47.9%. The chance line has its own gate |
| Are the weights defensible? | The target is ranked by one distance model, not by a sum of weights |
| Do several features measure the same thing? | Proxies and extras carry weight 0 in the choice of the target |
| Does it work across instruments? | Score order holds on ES, NQ, YM, RTY, GC, CL and BTC. FX, stocks and ETFs were not tested |
| Across regimes? | Only NQ (3 years) and BTC (long) cover several regimes |
| Does it fail in big volatility changes? | The 80% range is too narrow on ES and NQ 5m in volatile times (about 73%) |
| Is the forecast useful over longer horizons? | The range was judged at 20, 60 and 120 bars. Beyond that, not tested |
| Does it beat simple baselines? | Not a random level at equal distance |
| Is it too complicated? | It is large (7,542 lines). By default only the target is shown |
| Would removing 30% of the features help? | Not tested: the ablation was NOT RUN. BUY/SELL and its parts were removed |
| Is the projection informative? | The range is. The forward path is a flat scenario, and the guide says so |
| Can every major feature be explained? | Yes: feature registry and guide |
| Can a user reproduce the claims? | The code and the plan are in the repository, the market data are not (licence) |
| Are all failure conditions documented? | All known ones: `FAILURES.md`, `APEX_DATA_LIMITATIONS.md`, guide section 11 |
