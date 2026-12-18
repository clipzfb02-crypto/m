# 38 · Failure analysis: what failed, why it failed, and which rule now prevents it

APEX ∞ knowledge base, folder 38. Role: knowledge-base writer, Phase 3b. Key: `KB38_failure_analysis`.

| Header item | Value |
|---|---|
| Governing spec parts | `dev-notes/brief/APEX_INFINITY_SPEC.md` Part XXI §29 (red-team tests and the failure protocol: reproduce, document, root cause, fix, re-test, record the limitation), Part XVIII §26 (repaint), Part XI §19.2 (repeated-signal suppression, duplicate prevention), Part XIX §27 and Part XX §28 (data and validation standard), Part XXIV §32 (audit every v2 feature for unreliable assumptions, repainting risks, visual and performance problems), Part XXX §38 ("Are all failure conditions documented?", "Do not defend an implementation simply because you spent time developing it") |
| Governing engine docs | `apex/APEX_ARCHITECTURE.md` (ARCH) §20 errata A-1…A-45 and §20.2 rulings R-1…R-106, §23.1 risks R-1…R-15; `33_VALIDATION/VALIDATION_PLAN.md` (VP) §4.2 X-assertions, §4.9 failure protocol, Deviations DEV-1…DEV-58 (DEV-57 and DEV-58, the R-106 follow-up deviations, were added after this document was written); `36_APEX_ARCHITECTURE/BUILD_PLAN.md` §1 step gate |
| Companion docs | `dev-notes/runs/overhaul-r1-findings.md` (the DOL v2 audit, 49 findings); `apex/research/experiments/E13_stress_suite.md` (E13, FM1-FM10); `apex/research/OFFLINE_TOOLCHAIN.md` (OT: harness defects H-1…H-20, parity register R-1…R-13); `apex/APEX_TESTS/phase5/STEP_LOG.md` (build failures and rulings); KB 34 `PINE_SCRIPT_V6.md`, KB 37 `EXPERIMENTS.md`, KB 39 `FINAL_AUDIT.md` |
| Status | Phase 5 has gated S0-S11; Phase 6 has not started, so `apex/APEX_TESTS/phase6/FAILURES.md` (VP §4.9) does not exist yet [C39-1]. This document records failures found **before** Phase 6 and the rules they produced; Phase 6 failures will land in FAILURES.md |

**Spec coverage.**

| Spec item | Where in this document |
|---|---|
| §29 failure protocol (reproduce, document, root cause, fix, re-test, limitation) | §1 (the classes), §3 (the register, one row per failure with cause, rule and status) |
| §26 repaint failures | §2.1 (v2 staleness and start-point findings), §2.2 (FM5), §2.5 (S9, S10 start-point gates) |
| §27-§28 data and validation standard | §2.3 (claims refuted by their own tests), §2.7 (process failures) |
| §32 audit of the existing v2 | §2.1 (the 15-lens audit and the overhaul) |
| §19.2 duplicate prevention, cooldown, hysteresis | §2.2 FM1, FM2 |
| §38 "all failure conditions documented"; "do not defend an implementation" | §3; §6 red-team notes |

**Tags used.**

| Tag | Meaning |
|---|---|
| [v2 audit <id>] | a finding in `dev-notes/runs/overhaul-r1-findings.md` (priority P1 or P2 and a lens-specific id such as `dol-A`, `TE3`, `LIQ1`, `PD-6`) |
| [E13 FMn] | DOL v2 failure mode n, E13 §5.1 |
| [ARCH §20 A-n], [ARCH §20.2 R-n], [ARCH §23.1 risk R-n] | erratum, ruling, risk (three different lists reuse "R-n"; this document always names the list) |
| [OT H-n], [OT §5 R-n] | harness defect; PineTS parity-register entry |
| [VP X-…], [VP AC-n], [VP DEV-n] | VP assertion, acceptance criterion, deviation |
| [STEP_LOG S<k> …] | the build log entry for step k |
| [C38-1] | this folder's check, §8 |
| (mapping) | a failure → rule link drawn by this document, not stated in the source; an L4 interpretation to be confirmed by the Phase 6 test it names |

**What this document does not repeat.** The individual reports hold the full evidence for each failure: the v2 audit holds line numbers and patches; E13 holds scenario-by-scenario results; OT holds each harness defect's control; STEP_LOG holds each gate run; ARCH holds each ruling's full text. This document is the cross-index: it groups every known failure by class, names its root cause in one line, names the rule or test that now prevents or detects it, and says whether that rule has been verified on APEX yet. Experiments are indexed in KB 37, Pine rules in KB 34, the audit plan in KB 39.

---

## 0. Executive summary

| # | Finding | Evidence | Level / status |
|---|---|---|---|
| 1 | Seven classes of failure were found before Phase 6: product defects in DOL v2, v2 behaviour under stress, research claims refuted by their own pre-registered tests, platform and emulator divergences, build-gate failures, harness defects and process failures; plus specification conflicts that had to be ruled. | §2.1-§2.8 | documented |
| 2 | The 15-lens audit of DOL v2 found 49 defects (18 P1, 31 P2). The overhaul then integrated a merged plan of 46 verified fixes and dropped 20 items with reasons (commit `48fb4d3`). The worst classes: the committed target evicted just before it is hit, out-of-range targets with PoT ≈ 0%, stale bias rows, 76 input values printed on the chart. | [C38-1]; `dev-notes/HANDOFF.md` 2026-11-28 | measured (code review, L2) |
| 3 | E13 ran 50 stress scenarios on the frozen pre-overhaul v2 (2,448 lines) and found 10 failure modes: target ping-pong (819 re-alerts within 10 bars, 434 A→B→A), 2,487 iFVG alert-storm windows, "swept" meaning "touched", unreachable targets (50-100 ATR, PoT 0%), start-point dependence beyond 5,000 bars, never-expiring iFVG drawings, and four more. | [E13 §5] | PineTS (L2); VC on v2 |
| 4 | Every v2 failure class now maps to an APEX rule and a Phase 6 assertion (X-WHY, X-ALERT, X-BAND, X-EVT, X-CAPS, X-GAP, X-VOLINV, X-HTFQ, X-WARM, P6-S1). **None of these assertions has run on APEX yet**: E13's APEX contract does not exist. | §3; [C39-1] | rules written; NOT RUN on APEX |
| 5 | Sixteen claims or rules failed their own tests or a source check and were replaced (§2.3 table), among them: the TQ tradeability metric (ranked outcomes backwards), every drifting forward path (0 of 99 pre-registered tests beat the zero-drift random walk), the pooled cone (fails per instrument in 49 of 136 cells), v2's analytic driftless PoT (median slope 0.71), online isotonic recalibration (worse in 48 of 48), a naive Wilson gate (open on 73.8% of bars instead of 2.1%), the ECE veto, the CME 1h curve, the blanket break rule, the "not proven" gate clauses, and others. | §2.3; [ARCH §20 A-3, A-6, A-9, A-11, A-21, A-22, A-44] | L2; VC |
| 6 | Platform failures: PineTS diverges from TradingView in 13 registered ways plus three found during the build; TradingView rounds comparison operands to nine digits (R-72); the validator passes code that does not compile; `alertcondition()` is guarded only by the script's own confirmed-bar gate. | [OT §5]; [STEP_LOG S4, S5, S8]; [ARCH §20.2 R-29, R-72] | measured offline; TradingView NOT RUN |
| 7 | Build-gate failures were treated as information, not obstacles: S9's start-point milestone failed (188 and 2,289 bars against 2·H = 120 on ES 5m) because the pool has no expiry; S10's Draw Score start point failed on ES 5m (485-517 later bars). Both produced rulings (R-67…R-69, R-94…R-105) and new checks (L-BIX, ring class, PC-DS1…PC-DS6), not a looser threshold. | [STEP_LOG S9, S10]; [ARCH §20.2] | PineTS (L2); ruled |
| 8 | The harness itself had 20 defects (H-1…H-20); 12 of them could have let a defect pass unseen (H-13: a missing control plot counted as 100% agreement; H-2: two prefix cuts missed a leak). Each now has a control. | [OT §4.5] | measured |
| 9 | Process failures were all disclosed in place: a TEST split evaluated twice (E17), a lucky seed (E10 Holm 0.045 → 0.075), a favourable placebo draw (E6), a holdout that is a replication (E8), intervals 2.6-5.8× too narrow (E9 T5), a dataset chosen after a result (R-102), two scenarios that plant no level (E13 S43/S48). | §2.7 | documented |
| 10 | The 2026-12-16 user decision removed BUY/SELL markers and made the chart "DOL only". It is now ruled: ARCH §20.2 R-106 (present at the last C38-1 run) and VP DEV-56 put the marker, trade and cost tests out of scope (never run, never counted as passed) and re-point VP-R6, VP-H3 and tests 36 and 41-48 to the DOL view, adding X-DOL and X-CHAL. The earlier conflict between the spec's markers, the VP marker tests and the user's decision (§2.8) is therefore closed by ruling, not by a test. | [ARCH §20.2 R-106]; [VP DEV-56]; [C38-1] | ruled |

---

## 1. Scope, notation, evidence levels and failure classes

**Scope.** Every failure recorded in the project between the start of the DOL v2 overhaul (2026-11-27) and the S11 re-gate (2026-12-16): defects in the legacy indicator, refuted research claims, platform divergences, build-gate failures, tool defects, process lapses and specification conflicts. Phase 6 failures are out of scope until they exist.

**What counts as a failure.** An observed outcome that contradicts a stated claim, a pre-registered pass rule, a specification requirement or a tool's own documentation. A null result is a failure only when a claim had been made (TQ was claimed to rank tradeability; it ranked it backwards). A pre-registered null that confirmed the prior (no directional edge) is not a failure; it is in KB 37 §2.2.

**Classes.**

| Class | Definition | Typical fix |
|---|---|---|
| F-PROD | a defect in a shipped indicator (DOL v2) | a rule in ARCH plus a Phase 6 assertion |
| F-STRESS | a v2 behaviour that fails a pre-registered stress check | the same |
| F-CLAIM | a research claim refuted by its own test | an erratum (A-n) replacing the claim |
| F-PLAT | TradingView or PineTS behaving differently from the documentation or from each other | a ruling (R-n), a lint, or a named NOT RUN |
| F-GATE | a Phase 5 step gate or milestone failing | a ruling and a new check; never a re-scored threshold |
| F-TOOL | a harness, lint or validator defect | a fix plus a control that would have caught it |
| F-PROC | a lapse in the research or build process | disclosure in place, plus a rule for next time |
| F-SPEC | two governing documents disagreeing | a ruling naming which governs |

**Evidence levels (spec §1.3).** Failures are L2 (measured) or L3 (an objectively defined event, such as a gate verdict). The mapping from a failure to the APEX rule that prevents it is this document's L4 interpretation where marked "(mapping)"; it becomes L2 only when the named Phase 6 assertion passes on APEX.

**Source classes.** [PROJ] project runs and documents (everything here) ([PROJ], not [PR]: elsewhere in the KB and in the spec's source classes, [PR] means peer-reviewed); [DOC] TradingView documentation, cited through ARCH, OT and atlas 18. No external source was added.

---

## 2. Topics

### 2.1 DOL v2 product defects found by the 15-lens audit

**A. Concept.** Before APEX was designed, DOL Engine v2 (`indicators/dol_engine.pine`) was audited by 15 independent lenses. Their findings are the first failure inventory, and the overhaul that followed is the first fix cycle.

**B. Foundation.** Spec §32 requires an audit of every v2 feature (unreliable assumptions, repainting risks, visual and performance problems); Part XXIX requires `APEX_CHANGELOG.md` "all changes from the original DOL Engine v2"; spec §38 requires that failure conditions be documented. The audit is the "before" picture for the code; E13 (§2.2) is the "before" picture for behaviour.

**C. Mechanism.** 49 findings, 18 P1 and 31 P2 [C38-1], grouped here into eight classes (the ids are the audit's):

| Class | Findings | What went wrong | Root cause |
|---|---|---|---|
| Target selection and eviction | P1 `dol-A`, `TE4`; P1 `dol-B`, `TE3`; P1 `dol-C`; P1 `dol-D`, `LIQ1`; P2 `dol-E`, `dol-G` | the committed target is swapped out just before it is taken; a level beyond Max ATR Distance (PoT ≈ 0%) can be chosen; trimming deletes every new zone during its lockout; a stacked weaker pool demotes a key level; HTF timeframe factor slows maturation; HTF FVGs skip the origin lockout | scoring heuristics (taper, stack penalty, hlMult) applied to the incumbent as well as to challengers; no hard distance band |
| Liquidity bookkeeping | P1 `LIQ2`; P2 `LIQ3`, `LIQ4`, `LIQ5`, `LIQ6`, `LIQ7`; P2 `cs-hvalid-equal-high`, `cs-mtf-anchor-print-bar` | relative equal highs/lows between key levels never counted or lose history; a tick-exact touch is neither sweep nor test; session extremes start "immature"; HTF pools anchored at the HTF bar's open, not the print candle; an MTF pivot "swept" on an equal high | inconsistent equality rules; anchors taken from the requested bar's open time |
| Zones (PD arrays) | P1 `PD-1`; P2 `PD-2`…`PD-6`; P2 `TE7`, `ux-ifvg-overlap-merge` | HTF FVGs dropped for good beyond 15 ATR; classic breaker never created; OB discarded instead of moved; OB quality gate almost always passes; HTF FVGs skip quality checks; iFVG boxes never cleaned up (up to 8 bands vs 2 in the reference) | ad hoc zone rules without a lifecycle or object budget |
| Staleness and history | P1 `rp-bias-done`, `struct-F2`; P1 `rp-partial-pwh`; P2 `rp-table-below-chart`, `struct-F3`, `rp-kz-above-1h`; P1 `struct-F1`; P1 `TE5` | bias one HTF candle stale when the last bar is confirmed (nights, weekends); PWH/PWL from a partial first period; rows below the chart TF show chart-TF structure under the wrong label; daily chart registers every candle as a PDH/PDL pool; swing CHoCH lags | HTF reads and labels not tied to the chart TF; no start-of-history guard |
| Display and UX | P1 `VIS-statusline-inputs`, `TE1`, `ux-statusline-inputs`; P1 `TE2`; P2 `VIS-light-theme-ink`, `VIS-swept-label`, `VIS-no-target-state`, `TE6`, `dol-F`, `ux-clean-swept-label`, `ux-ghost-default` | 76 input values printed in the chart legend; red warning on 4H/D charts; labels unreadable on light themes; "PoT: 95.0%" still shown after the target was swept live; nothing shown when there is no target | no input hygiene; live labels not separated from confirmed labels |
| Alerts | P2 `TE8`, `ux-alert-content` | "New iFVG" alert without direction or price; texts lack event names and target details; "@ {{close}}" looks like the target price; sweep alerts for targets never announced | no alert contract |
| Probability | P2 `pot-ledger-calibration`, `pot-bump-floor-guard` | PoT never checked against outcomes; an unbounded ratio floored before clamping can overflow int and crash | no calibration ledger; unguarded arithmetic |
| Performance | P2 `perf-1` | last-bar analytics run on every realtime tick even when nothing is displayed | work not gated by what is shown |

**D. Mathematics.** None beyond the definitions each finding cites (distance in ATR, score arithmetic, equality tolerances).

**E. Data.** Code review of v2 plus PineTS runs per lens; the raw results and patches are in `dev-notes/runs/overhaul-r1-journal.jsonl`.

**F. Implementation.** The overhaul workflow verified findings adversarially, merged them into a plan of 46 items (20 dropped with reasons) and integrated them in five regions; the validator reported 0 errors and the same 2 intentional warnings as the baseline (commit `48fb4d3`, 2026-11-28). The findings file is a snapshot taken when round 1 was killed during verification: it marks 3 findings VERIFIED and 46 "not yet verified" [C38-1 counts]; the final verification state is in the journal and the commit, not in that file.

**G. Reliability.** Code-review findings with line references; three were adversarially verified in the snapshot; the overhaul's own final review found 8 more runtime and visual issues and fixed them [commit `48fb4d3` message]. The overhauled v2 was never run through E13 (E13 used the frozen pre-overhaul baseline; §2.2).

**H. Failure.** The overhaul fixed v2; it did not make v2 the product. APEX is a re-architecture, so each class above needs its own APEX rule (§3), and those rules are unverified on APEX until Phase 6.

**I. Validation.** For APEX, each class maps to a VP assertion (mapping, §3): X-WHY (every target change has a cause code; unexplained = 0) and R-16 retention for eviction; X-BAND for out-of-range targets; R-1 lockout for zones; X-MERGE and strict trade-through for equality; X-HTFQ and the R-81 ladder for rows below the chart TF; X-ALERT and R-51 for alert content; X-CAPS for drawings; AC-11 (P6-P1) for the calibration ledger.

**J. APEX integration.** M04 Liquidity database (R-1, R-4 insert order, R-71 trim), M06 lifecycle (strict trade-through), M07 imbalance (zones weight 0; budget), M13 HTF (R-81), M17 DOL ranking (R-16, R-21 cause codes, band), M21 calibration (live ledger), M24 alerts (R-51), M25 visual (input hygiene at S20, `…Live` naming). Under R-106 the default chart shows only the DOL target, which removes most of the v2 display surface (bias table OFF, extras OFF).

**K. Sources.** `dev-notes/runs/overhaul-r1-findings.md`; `dev-notes/HANDOFF.md` (2026-11-28 entry); commit `48fb4d3`; [ARCH §20.2 R-1, R-4, R-16, R-21, R-51, R-71, R-81]; [VP §4.2].

### 2.2 DOL v2 under stress: E13 failure modes FM1-FM10

**A. Concept.** A pre-registered red-team suite run on v2 shows which failures are behavioural (visible only over thousands of bars) rather than visible in code review.

**B. Foundation.** Spec Part XXI (the 60 tests); E13 §2.2 (nine checks C1-C9, pre-registered in its CHECKS file, commit `30ee4d6`).

**C. Mechanism.** On the frozen v2 baseline (2,448 lines, default inputs) across 50 scenarios [E13 §5]:

| FM | Failure | Measure | Root cause | Class |
|---|---|---|---|---|
| FM1 | target ping-pong and re-announcement | C3b fails in 46 scenarios; 819 level re-alerts within 10 bars (645 new-target re-alerts after R10's correction; 434 A→B→A of the same object) | announcements de-duplicated only against the last announced id | genuine, high |
| FM2 | alert storms | C3c fails in 41; 2,487 "new iFVG" storm windows in 34 scenarios | every FVG inversion is an alert; no rate limit; 16 iFVGs per 100 bars | genuine, medium |
| FM3 | "target swept" means "target touched" | `liveSweep = touched(high, low)`; alert fires intrabar by default | touch rule, `freq_once_per_bar` | genuine, high |
| FM4 | unreachable targets kept, ranked first, announced | C4d fails on S03 (27 bars) and S32 (20 bars); targets 50-100 ATR away, PoT 0% | no hard distance band | genuine, medium |
| FM5 | history depends on where the chart starts | C6 fails on S32 and S41 (prefix cuts beyond 5,000 bars) | Calculation Depth window | by design in v2 (E13); conflicts with the §26 zero-repaint standard |
| FM6 | iFVG drawings never expire | C5 fails on S49 | no cleanup | genuine, low |
| FM7 | target side contradicts Draw Direction | exploratory: about 25% of bars (44-48% in trends) | two outputs from different logic | design, medium |
| FM8 | data artefacts become signals | back-month seeds 20 of 64 GC targets; roll-bar iFVG alerts | no roll or interleave guard | genuine, medium |
| FM9 | partial volume changes ranking | same 1,500 NQ bars with only volume differing re-rank 22-27% | volume in the score | design, low-medium |
| FM10 | PoT na while the target's Data Window plots stay defined (E13 R10: the chart zone is hidden then) | C2d fails on S02 bars 972-999 | ATR = 0 in a flat block | emulator-triggered, low |

What passed: C1 (50/50), C8 tick-size invariance (exact on identical tick geometry after R10's control), C3a (0 same-bar duplicates in 83,484 events) [E13 §5, §6].

**D. Mathematics.** Rates with scenario-cluster bootstrap intervals (for example new targets 12.22 per 100 bars [11.14, 13.28]); the suite is a construction, so intervals describe the suite, not markets [E13 §5].

**E. Data.** Synthetic, generated byte-identically (`make_stress.py`); 127,045 bars.

**F. Implementation.** `apex/validation/stress/` (generator, checker, self-test with 13 planted defects, Python reference, contracts).

**G. Reliability.** VC on v2 (ARCH A-43); R10 corrected FM1's S42 example (median gap 54-59 bars; 1 of 45 gaps ≤ 10 bars) and withdrew FM3's "1 of 12 constructed sweeps alerted", because S43 contains no 12 sweeps of one level [E13 R10].

**H. Failure.** What E13 cannot see: commit-vs-reload divergence (C7's tick replay cannot see it), TradingView-only behaviour, and the overhauled v2 (never run).

**I. Validation.** E13 §8 lists the APEX regression targets: C3 passes on all scenarios (0 re-announcements, 0 storms); C4d on S03 and S32; C5 on S49; C6 on S32 and S41 at default inputs; a confirmed-only sweep/reclaim event at S06 bars 200, 400, 800 and 801 and not at 600 or 1000; no target from S25's print bars; no roll-bar iFVG alerts.

**J. APEX integration (mapping).**

| FM | APEX rule | Phase 6 check |
|---|---|---|
| FM1 | one bundled `alert()` per confirmed bar; dedupe by (class, side, key) within its scope; a challenger replaces a live incumbent only after leading for N_CH bars (1 FAST, 2 BALANCED); the shown side changes only through R-19's 2-bar hold; every target change has a cause code | X-ALERT, X-CHAL, X-DOL, X-WHY, X-MERGE (S42), tests 35, 41 and 43 (DEV-56), E13 C3 |
| FM2 | no class on ≥ 4 of 5 consecutive bars; the new-iFVG class (15) is OFF by default and iFVG boxes are OFF by default (R-106 items 5-6) | X-ALERT, E13 C3c |
| FM3 | strict trade-through (`high > P` on the tick grid) and close-confirmed events; provisional tags live-only | X-EVT, X-LIFE, VP-R4, test 25 |
| FM4 | candidate band 0.25 ≤ d ≤ 6 ATR; "DOL: no target within 6 ATR" otherwise; a retained incumbent ends on leaving 0-6.6 ATR | X-BAND, X-DOL, test 48, E13 C4d |
| FM5 | bounded learned state; pre-start and warm-up causes attributed (R-67…R-69); L-BIX | P6-S1, VP-R2, E13 C6 |
| FM6 | object caps and declared lifecycles | X-CAPS, E13 C5 |
| FM7 | Clean shows one DOL (the leading destination's side, through R-19's hold); its tooltip says "The nearer liquidity, not a direction call" (E3 H1b); direction outputs are context with weight 0; the bias table and the other-side target are OFF by default (R-106 item 5, which supersedes A-17 for the default view) | test 38 as re-pointed by DEV-56 (structure and HTF disagree with the leading destination: nothing changes the shown DOL; tooltips explain), X-DOL, VP-H3 |
| FM8 | M01 GAP and HOLE flags; GC excluded from E10 for interleaved contract months (DATA_CATALOG); a roll-bar or interleave detector is **not built in v1** (A-34) | X-GAP (per roll step, AI-10), test 7 |
| FM9 | volume weight 0 in every score | X-VOLINV (S15-S18 vs controls) |
| FM10 | data-quality gate; warming values na, never 0 | X-WARM, test 4 |

**K. Sources.** [E13 §5, §6, §8, R10]; [VP §4.2, DEV-56]; [ARCH §20 A-17, A-34, A-43; §20.2 R-67…R-69, R-106].

### 2.3 Research claims that failed their own tests

**A. Concept.** A claim made in the design (or inherited from v2, the atlas or the spec) that a pre-registered test then refuted. These are the most valuable failures: each replaced an intuitive rule with a measured one.

**B. Foundation.** Spec §28 (chronological validation, an untouched final test period, baselines); spec §38 ("Are the probabilities calibrated?", "Does the forecast remain useful over longer horizons?").

**C. Mechanism.**

| Claim | Test that refuted it | Replacement rule |
|---|---|---|
| TQ = (min(D, EM) − c)/(S + c) ranks tradeability | E12: 0 of 25 random-entry cells support it, 14 of 25 significant the other way; TQ is dominated by 1/S | CRR = c/S as the gate (E12); now REMOVED with M22 under R-106 |
| a drifting forward path adds information | E1: 0 of 99 pre-registered tests beat the zero-drift random walk | flat Expected Path at C_t (A-11) |
| a sloped "scenario path" | E1 §8.1, §11.2 R10 | not built (A-11) |
| a pooled cone is calibrated per instrument | E17 R10b: U3 fails in 49 of 136 dataset × H cells | PROVISIONAL cap on EQIDX/ENERGY 5m-1h at H ≥ 40 (A-44) |
| the cone needs n_eff ≥ 25 to show | E1 §11.5: provisional coverage ≈ 0.74-0.80 at 10-25 | PROVISIONAL at n_eff ≥ 10 (A-4) |
| v2's analytic driftless PoT (HEUR0) is calibrated | E15: median TEST calibration slope 0.71 (range 0.51-0.73), in [0.8, 1.25] on 0 of 12 datasets; v2's default "Empirical" PoT was not tested (E15 R10.7) | never displayed; HEUR2-type prior and OE50 (M21) |
| online isotonic recalibration improves calibration | E4: worse than its prior in 48 of 48 | excluded |
| a naive Wilson interval gates the % display | E14 P3: open on 73.8% of bars vs 2.1% on n_eff = n/H | effective-sample gate, block ring (A-7) |
| an ECE ≤ 6 pp veto | E4 R10: a perfect forecast has median ECE 5.5-8.7 pp at 1,000 outcomes | dropped; debiased veto pre-registered (A-6, P6-P1b) |
| the "no proven bias" gate clauses | RT_math simulation: K4 ON with the current cell off by > 0.05 in 72-99% of one-cell ±0.10 streams | equivalence clauses (A-22) |
| the E3 1h-like curve fits CME 1h | BTC-dominated; under-predicts CME 1h by 6.6-10.5 pp | 5m-like curve as a RESEARCH prior for EQIDX/ENERGY ≤ 15m only; p₀ elsewhere (A-9) |
| a scheduled break inside the horizon → MARGINAL | blocks every CME 1h marker at H ≥ 23 and ≈ 65% of 15m bars | survival-weighted break cost in CRR′ (A-3); REMOVED with M22 under R-106 |
| fixed-contract CMR bands 0.07/0.135 | invalid after EM_H changed (A-18) | CRR′_fix (A-21); REMOVED under R-106 |
| a 5-bar reach surface serves 60 bars | E17 B2: under-predicts by 42-45 pp | one table per horizon; never rescale by √H |
| "the path stays inside the band" | E17 D.5: only 17-59% of paths stay inside | wording "80% of closes at H bars" |
| v2 "uses 5 requests" | source count: 8 | A-1 |

**D. Mathematics.** In each case the refuting statistic is in the cited report; the common pattern is a proxy that correlates with the wrong thing (TQ with 1/S; naive Wilson with probe count instead of independent outcomes; pooled coverage with the dominant instrument).

**E. Data.** As in KB 37 §2.1 E.

**F. Implementation.** Each replacement is an ARCH erratum or ruling; the old text is kept and marked, so the history of the failure stays readable.

**G. Reliability.** All refuting experiments are VC; the replacements inherit their limits (for example, A-44 is lifted per root and TF only on fresh-data evidence, VP-D4).

**H. Failure.** A replacement can fail too: CRR′ and its break-cost model were never validated (P6-B1 pre-registered) and are now removed; the √k interpolation between cone anchors is untested (P6-F1).

**I. Validation.** P6-F1, P6-P1, P6-P1b, VP-D4 (KB 39).

**J. APEX integration.** M20 (path, cone), M21 (gate, prior, learner), M17 (per-horizon tables); M22 removed.

**K. Sources.** [E1]; [E4]; [E12]; [E14 P3]; [E15 D3.1]; [E17 B2, D.5, R10b]; [ARCH §20 A-1, A-3, A-4, A-6, A-7, A-9, A-11, A-18, A-21, A-22, A-44].

### 2.4 Platform and emulator failures (TradingView, PineTS, validator)

**A. Concept.** Places where the runtime does not behave as documented, or where the offline emulator does not behave like TradingView. They matter because every offline "PASS" is a PineTS PASS.

**B. Foundation.** KB 34 §2.8 (what only TradingView can prove); OT §5 (the parity register).

**C. Mechanism.**

| Failure | Where found | Rule or handling |
|---|---|---|
| PineTS 0.13.1 diverges from TradingView in 13 registered ways: W/M aggregation (R-1), `time_tradingday` (R-2), session flags (R-3), `isrealtime` on the last historical bar (R-4), pivot ties (R-5), stale streaming slots (R-6, 51 of 60), alerts on the last bar (R-7), accepts invalid code (R-8), strategy fills (R-9), VWAP (R-10), offsets (R-11), no confirmed-realtime HTF branch (R-12), time-function details (R-13 a-c) | [OT §5] | forbidden constructs in logic (ARCH §15 row 9); residuals must be a named register entry (VP AC-3) |
| PineTS evaluates a user function that reads `t[1]` on its own parameter as true on every bar: the S0-S3 form matched the global-scope expression on 33 of 600 probe bars, the local-copy form on 600 of 600 | [STEP_LOG S4 H-S4-1] | copy the argument into a local first (TradingView semantics unchanged); S0-S3 offline evidence on those flags superseded by S4's |
| the harness gives a CME holiday its own D bar; the exchange folds it into the next trade date | [STEP_LOG S4 H-S4-2] | APEX follows the exchange; offline parity on that date is NOT RUN (R-55) |
| PineTS rounds function returns to 10 decimals | [STEP_LOG S5 harness findings] | parity tolerance; R-72 |
| the R7 tuple form of `request.security_lower_tf` aborts PineTS on bars without intrabars | [ARCH §20.2 R-29] | object form `R7Bar.new(...)`; 8 calls / 60 elements unchanged |
| `for [i, x]` with a method call fails in PineTS; `to` cannot be a variable name | [STEP_LOG S8] | coding rules |
| the static validator did not report a stale, undeclared identifier (`fvgMin` inside `request.security` arguments) that PineTS caught | [STEP_LOG S8]; [ARCH §23.1 risk R-10] | PineTS smoke (G4) in every gate; TradingView compile at checkpoints 1-3 (ARCH §23.1 risk R-10) |
| TradingView rounds both float operands of a comparison to nine fractional digits; PineTS compares raw doubles | [ARCH §20.2 R-72] | the reference reproduces TradingView; residuals named "nine-digit comparison" |
| `alertcondition()` fires on unconfirmed ticks in PineTS when the script's own gate is removed (10 events, 3 duplicated bars) | [E14 P5] | every alert inside the confirmed engine block; `alert()` with `freq_once_per_bar_close` |
| `timeframe.change("240")` disagrees with the request's own bar in PineTS (1,693 of 1,699) | [E14 P6]; [OT §5 R-13 (c)] | new HTF period from the request's own `time[1]`; TradingView anchor unverified |
| the last bar before the 17:00 ET halt was not flagged (60 of 720 expected bars on NQ 5m) | [E12 R10.4c] | fixed in the M22 sketch; M22 now REMOVED under R-106 |
| v2's PoT is na where ATR = 0 | [E13 FM10] | data-quality gate; X-WARM |

**D. Mathematics.** R-72: compare round(a, 9) with round(b, 9); the difference is visible only on near-ties.

**E. Data.** PineTS runs on NQ 1h, ES 5m, GC 1h, BTC 1h; synthetic controls.

**F. Implementation.** Lints L-TIME and L-LBI forbid the constructs PineTS cannot test; the Pine-reality checks RC-* in G3 (KB 34 §2.8).

**G. Reliability.** The register is complete for what has been observed offline; TradingView-side behaviour is unverified until the user's compile, Bar Replay and live-alert checks.

**H. Failure.** The residual risk: a TradingView behaviour that PineTS reproduces wrongly *and* that no lint forbids. Only the in-platform checklist can find it (VP §6.3).

**I. Validation.** COMPILE_FEEDBACK checkpoint 1 (after S9) is unreported ("Not tested yet", 2026-12-16); checkpoints 2 (S16, moved from S14 by ARCH R-106 item 3) and 3 (S20) are planned [KB 34 §2.8; BUILD_PLAN S16].

**J. APEX integration.** M13 (HTF reads), M24 (alerts), M01 (calendar), every module through R-72.

**K. Sources.** [OT §5]; [STEP_LOG S4, S5, S8]; [E12 R10.4c]; [E14 P5, P6]; [ARCH §20.2 R-29, R-55, R-72; §23.1 risk R-10].

### 2.5 Build-gate failures during Phase 5

**A. Concept.** The step gate (G1-G6 plus behavioural checks and the start-point milestone) is designed to fail loudly. Each failure below stopped the build until a ruling explained it.

**B. Foundation.** BUILD_PLAN §1; VP P6-S1 (start-point parity); ARCH §15 (repaint).

**C. Mechanism.**
- **S0 review:** four lint defects: L-PCT lacked the `BAND_TXT` whitelist; L-REQ lacked the R7 exception checks; RC-GLOB treated function parameters as locals; a bare `// apex-ignore` was not counted as a suppression without a reason. Residual: `validate.cjs`'s id list swallows a reason that starts with a capital or a digit [STEP_LOG S0 review].
- **S9 milestone (T5 start point):** on ES 5m, "DOL Price" took 188 bars (skip 250) and 2,289 bars (skip 1,000) to converge against 2·H = 120; tail agreement 100%, run agreement 99.86% and 99.61%; NQ 1h passed (converged after 52 bars at both start points). Root cause: the no-expiry pool keeps a pre-start level alive until it is traded (DOL §3.4, §5.1) [STEP_LOG S9 notes]. A strict rule cannot pass without a pool expiry, which the evidence does not support (E6: no evidence-based expiry).
- **S10 B5:** gate run 1 failed on a probe record overflow at M = 16; M = 32 record slots since, and B5 passes [STEP_LOG S10].
- **S10 B6 (Draw Score start point):** ES 5m at skip 1,000 failed in both modes: DS ▲/▼ differed on 485/510 (BALANCED) and 517/513 (FAST) later bars, the last at 2,796; NQ 1h passed. Cause: a pre-start T₋ (the NY PM session low 6,853.50, formed before the later run's start) [STEP_LOG S10; ARCH §20.2 R-94].
- **SUT-R round 2 and the S10 re-review:** R-67's offset could not run on ES 5m or NQL 1h (R-95); a dataset had been chosen after a result (R-102); a control's clause could fire only on pairs that already fail (R-105).

**D. Mathematics.** R-67/R-103: tail agreement ≥ 98% over the last 1,000 bars; attributed non-warm-up disagreements capped at 2% of compared bars; unattributed disagreements must vanish within 2·H.

**E. Data.** ES 5m, NQ 1h, NQL 1h, BTC 1h (data lab files with SHA-256 in each gate record).

**F. Implementation.** `apex/APEX_TESTS/phase5/t5/t5_eval.py` (R-67/R-68 evaluator, ring class), `mk_controls.py` (planted controls PC-DS1…PC-DS6), lint L-BIX (S9; its `firstBarTime` rule from S17).

**G. Reliability.** Each ruling came with planted controls that must FAIL (a control that passes would show the checker is blind). The S11 gate (first 2026-12-12, re-gate 2026-12-16T21:39:34Z) passes G1-G5 and B with these checks in place [STEP_LOG S11 gate].

**H. Failure.** The rulings explain the disagreements; they do not remove them. A TradingView chart whose history starts at a different bar will show a different pre-start target until that level is traded (ARCH §23.1 risk R-14; R-69 user disclosure). That is a disclosed property, not a fixed defect.

**I. Validation.** P6-S1 (AC-5) on ES 5m, NQL 1h and BTC 1h; VP DEV-50, DEV-52…DEV-55 define how it is read.

**J. APEX integration.** M04 (pool without expiry, trim never removes the incumbents, R-71), M17 (Draw Score ring class, R-94), M26 (R-93 exports that let the evaluator attribute each disagreement).

**K. Sources.** [STEP_LOG S0 review, S9 notes, S10 writer notes, R-94 entry, S11 gates]; [ARCH §20.2 R-67…R-69, R-93…R-105]; [VP DEV-50…DEV-55].

### 2.6 Tool and harness failures

**A. Concept.** The offline harness (`repaint_test.mjs`, `run_pinets.mjs`, lints, validator) had its own defects. A tool defect is the most dangerous failure because it produces silent passes.

**B. Foundation.** OT §4.5; the R10 red team ran three passes over the toolchain.

**C. Mechanism.**

| Id | Defect | Effect class (this document's reading of OT's "how it showed") |
|---|---|---|
| H-1 | live mode built each tick's chart without `skip`, so HTFs lost history before the live window | false fail (7-8 of 8 confirmed mismatches per DOL plot) |
| H-2 | two prefix cuts missed a lookahead leak on the GC 1h control `leakHTF` | false pass possible |
| H-3 | plot offsets were not applied, so `offset = -k` back-dating was invisible | false pass possible |
| H-4 | the live reference used display positions after H-3 (21 of 24 false mismatches on `backHi`) | false fail |
| H-5 | an alert true on several ticks was counted several times | over-count (now called an upper bound) |
| H-6 | start mode measured agreement over all common bars, not the last 1,000 | wrong window |
| H-7 | validator header and help text misdescribed APX3 and cut off the exit-code line | wording |
| H-8 | the loader could not read gzipped data-lab files | blocked |
| H-9 | 24×7 grid aggregation kept the calendar close of the last partial HTF bar, hiding `lookahead_off` reads | false pass possible |
| H-10 | a coarser `--symbol-data` series kept its complete last bar (a leak the prefix test cannot see) | false pass possible |
| H-11 | alert comparison ignored message changes | false pass possible |
| H-12 | an empty volume cell was read as 0, not NaN | false pass possible |
| H-13 | a missing or errored control plot counted as 0 mismatches / 100% agreement | false pass possible |
| H-14, H-15, H-18 | lint false negatives (APX1, APX2, APX3, APX5) and, in H-18, one false positive | false pass possible |
| H-16 | the synthetic-tick description did not match the colour rule the code uses | wording |
| H-17 | positive-offset plots compared only at display position, dropping values beyond the cut | false pass possible |
| H-19 | a split `date,time` CSV header made every row fail and be dropped silently | false pass possible |
| H-20 | a harness exception in live replay returned FAIL (exit 1) instead of exit 2 | wrong exit code |

**D. Mathematics.** None.

**E. Data.** Controls and probes under `apex/validation/pine/` (positive controls such as `leakHTF`, `backHi`).

**F. Implementation.** Each defect is fixed and has a control that would have caught it; VP-0c requires 12 of 12 harness controls before any repaint result is read.

**G. Reliability.** 12 of the 20 defect ids (10 table rows) could have let a defect pass unseen (this document's classification above, L4); two (H-1, H-4) caused false fails. The lesson in the rule set: **every checker ships with a planted failure that must fail** (lint self-test with BAD/RBAD controls and expected counts; stress self-test with 13 planted defects; PC-DS1…PC-DS6; VP-0c 12/12).

**H. Failure.** A defect with no control is still possible; the third R10 pass found four new ones (H-17…H-20) after two passes had found others.

**I. Validation.** VP-0c (harness controls), VP-0d (stress self-test), the lint self-test in every G3.

**J. APEX integration.** Not an engine module; it governs whether any Phase 6 repaint claim can be made (AC-4).

**K. Sources.** [OT §4.5, §5]; [STEP_LOG S0 decisions]; [VP §3.0].

### 2.7 Process failures

**A. Concept.** Departures from the research or build protocol that could bias results, all disclosed where they happened.

**B. Foundation.** Spec §27-§28; KB 37 §2.1.

**C. Mechanism.**

| Failure | Where | Disclosure / rule now |
|---|---|---|
| TEST split evaluated twice; "Swing H = 60 acceptable" decided after TEST | E17 C1/C2 | disclosed (A-45); the rule: one TEST evaluation, any later judgement labelled post-TEST |
| a lucky seed made a Holm pass (0.045 → 0.075 over all primaries) | E10 H1.4 | A-35; the rule: report the distribution over seeds |
| the reported nearest miss came from the most favourable of 11 placebo draws | E6 | A-27; same rule |
| a holdout fitted on its own data was read as OOS | E8 | A-30; "replication", not "out of sample" |
| Wilson intervals 2.6-5.8× too narrow under dependence | E9 T5 | ledger §0.5; block bootstrap or n_eff |
| scenarios S43/S48 plant no pre-existing level, so they cannot test repeated sweeps | E13 R10.2 | generator 1.2.0 (2026-12-06) adds S43b/S48b; not yet run through v2 or APEX |
| E13's check wording refined after the first smoke runs | E13 CHECKS commit `30ee4d6` | disclosed |
| hashes stored on resume rather than before writing (E6, E12); no hash file at all (E1, E4, E5, E13) | KB 37 §3.3 | disclosed in each report header |
| a dataset option chosen after seeing a result | S10 R-94 work list | R-102 |
| workflows killed mid-run (overhaul round 1 during verification; several experiments by usage limits) | HANDOFF; report headers | resume checks the stored hash first |

**D. Mathematics.** Multiplicity: choosing among k draws or seeds after the fact inflates the false-positive rate roughly k-fold for the best draw; the remedy is to report all k.

**E-F.** See each report.

**G. Reliability.** Every item was found and disclosed by the project's own red team; none was found by an outside reader. That is evidence the process works and also a reason to expect undiscovered items.

**H. Failure.** The strongest residual: the Phase 6 "fresh data" for CME is about 13 trading days of MES/MNQ 1m (VP AI-V8), so a CME "BEATS" verdict cannot be confirmed in Phase 6.

**I. Validation.** VP is frozen by hash (re-verified by C39-1), and every change after the freeze is a numbered deviation (DEV-1…DEV-58 as of 2026-12-17).

**J. APEX integration.** Governs M21 and M26 indirectly; mainly governs what the Phase 7 documents may claim.

**K. Sources.** [ARCH §20 A-27, A-30, A-35, A-45; §20.2 R-102]; [E13 R10]; KB 37 §2.1, §3.3.

### 2.8 Specification and decision conflicts

**A. Concept.** Two governing texts disagreeing is a failure of the specification, not of the code; left unruled, it makes any build "wrong" by one of them.

**B. Foundation.** CLAUDE.md: the APEX ∞ spec governs, SPEC_RECONCILIATION is the control document, and ARCH governs the engine; user decisions are binding.

**C. Mechanism.**

| Conflict | Versions | Ruling |
|---|---|---|
| BUY/SELL markers | spec ∞23 "clear BUY/SELL markers by default"; user decision 1 "rare + qualified" (ARCH §1.1); user decision of 2026-12-16 "only the DOL needed to show", answers "Remove completely" and "DOL only" | R-106 (the user owns the scope; SPEC_RECONCILIATION §2 records the user-directed deviation) |
| L-WORDS blocking step | S15 (S15 card) vs S17 (S0 card) | R-52: S15 for "edge", "win rate", "accuracy"; the rest at S17. Since R-106 item 3 (S13-S15 removed), the switch-on is S16 and R-52 binds nothing [BUILD_PLAN S16] |
| the p₀ crossing constant | 0.4216 (prose) vs 0.42156 (MATH F-41) | R-37: 0.42156 everywhere |
| S0 discrepancies D1-D4 | `behind_chart`, licence header, ledgers, L-WORDS timing | resolved at S0 [STEP_LOG S0 decisions] |
| request and plot budgets | atlas 18 §7.3: ≤ 5 calls, ≤ 100 elements, ≤ 35 plots | ARCH A-1, §16: 8 calls, 60 elements; ≤ 64 plot counts, 33 declared (VP AC-8), 22 declared after R-106 (14 plots + 8 `alertcondition`s; probe ≤ 42; VP DEV-56) |
| the T5 start-point rule | strict 2·H convergence for every disagreement (OT T5, DEV-3) | R-67…R-69, DEV-50…DEV-55: strict only for unattributed disagreements |
| Draw Score meaning | rank among candidates per side (ledger §3.2) | temporal percentile (ARCH §1.2 item 4, A-16) |
| VP marker tests after R-106 | AC-9, AC-10, AC-14, X-RARE, X-PERM, X-REGIME, X-SCEN, X-CONF, X-NEUTRAL, P6-M1…M3, P6-B1, VP-D8, VP-D11, marker clauses of the §4 tests | DEV-56: out of scope, never run, never counted as passed; VP-R6, VP-H3 and tests 36, 41-48 re-pointed to the DOL view |

**D-I.** Not applicable beyond the table; each ruling carries its own reasoning in ARCH.

**J. APEX integration.** R-106 removes M19 Setup Engine, M22 Risk Assessment and M23 Signal Engine from the build after S11, together with alert classes 1-7 (ARCH §20.2 R-106 item 1; KB 34 §0 #12).

**K. Sources.** [ARCH §1.1, §1.2, §20 A-1, A-16; §20.2 R-37, R-52, R-67…R-69]; [VP §4, §6.1]; `dev-notes/workflows/apex-p5-build.js` (commit `cf88e70`); [C38-1].

---

## 3. The failure register

One row per failure (or failure group). Status: **RULED** (a rule exists in ARCH/VP), **FIXED** (code changed and re-gated), **NR-APEX** (the preventing assertion has not run on APEX), **OPEN**.

| # | Failure | Class | Root cause | Preventing rule | Detecting test | Status |
|---|---|---|---|---|---|---|
| 1 | committed target evicted just before it is hit (v2 `dol-A`, `TE4`) | F-PROD | taper applied to the incumbent | R-16 retention while 0 ≤ d ≤ 6.6; R-21 cause codes | X-WHY (unexplained = 0) | RULED; NR-APEX |
| 2 | out-of-range target, PoT ≈ 0% (`dol-B`, `TE3`; FM4) | F-PROD/F-STRESS | no hard distance band | candidate band 0.25 ≤ d ≤ 6 ATR | X-BAND; E13 C4d | RULED; NR-APEX |
| 3 | trim deletes new zones and the counter side (`dol-C`) | F-PROD | trim by score during lockout | DOL §3.4 trim rule: T± never trimmed (R-4), read through edge E-7 (R-71) | X-WHY (code 4) | RULED; NR-APEX |
| 4 | stacked weaker pool demotes a key level (`dol-D`, `LIQ1`) | F-PROD | stack penalty | level type and stack weight 0 (E3, E8) | VP-D1 | RULED |
| 5 | HTF FVG skips origin lockout (`dol-G`) | F-PROD | lockout scope | R-1 (zones only; an HTF zone clears at maxAway ≥ 1) | X-ARRIVE | RULED; NR-APEX |
| 6 | tick-exact touch neither sweep nor test; MTF pivot swept on equal high (`LIQ4`, `cs-hvalid`) | F-PROD | inconsistent equality | strict trade-through on the tick grid; touch at P is state 6 | X-EVT; tests 19, 40 | RULED; NR-APEX |
| 7 | HTF pools anchored at the HTF bar's open (`LIQ7`, `cs-mtf-anchor`) | F-PROD | anchor from request time | display anchor at the print candle | test 23 | RULED; NR-APEX |
| 8 | relative equal highs/lows lost or never counted (`LIQ2`, `LIQ3`) | F-PROD | merge rule | merge within 0.10·A at creation; EQ strength is research (RT-2) | X-MERGE; RT-2 | RULED (partly RESEARCH) |
| 9 | iFVG drawings never expire; clutter (`PD-6`, `TE7`; FM6) | F-PROD/F-STRESS | no cleanup | object caps, declared lifecycles | X-CAPS; E13 C5 | RULED; NR-APEX |
| 10 | HTF FVGs dropped beyond 15 ATR (`PD-1`) | F-PROD | resource rule | kept as a declared resource rule: ejection beyond 15·`atrE` with an event | X-WHY (code 3); test 30 | DECLARED (by design) |
| 11 | breaker/OB rules incomplete (`PD-2`…`PD-5`) | F-PROD | ad hoc zone rules | zones carry weight 0; breaker definition is RESEARCH | — | RULED (scope) |
| 12 | bias stale one HTF bar when the last bar is confirmed (`rp-bias-done`, `struct-F2`) | F-PROD | `[1]` + `lookahead_on` by design | kept for no-repaint; a fresh read on the closing bar is RESEARCH (RT-9, V-F11b) | user Bar Replay | DISCLOSED LIMITATION |
| 13 | rows below the chart TF mislabelled; daily chart pools every candle (`rp-table-below-chart`, `struct-F3`, `TE2`, `TE5`) | F-PROD | TF not checked against chart TF | R-81 ladder: rows ≤ chart TF are N/A or step up | X-HTFQ | RULED; NR-APEX |
| 14 | PWH/PWL from a partial first period (`rp-partial-pwh`) | F-PROD | no start-of-history guard | no partial day shown as complete; pre-start attribution (R-67) | test 11; P6-S1 | RULED; NR-APEX |
| 15 | 76 input values in the legend (`VIS-statusline-inputs`, `TE1`, `ux-statusline-inputs`) | F-PROD | no input hygiene | S20 input hygiene (BUILD_PLAN S20) | S20 gate | PLANNED (S20) |
| 16 | swept target still labelled "PoT 95%" live (`VIS-swept-label`, `TE6`, `dol-F`, `ux-clean-swept-label`) | F-PROD | live and confirmed labels mixed | `…Live` naming; confirmed labels from confirmed state (repaint checklist items 7, 13) | VP-R4 | RULED; NR-APEX |
| 17 | alert content incomplete or misleading (`TE8`, `ux-alert-content`) | F-PROD | no alert contract | R-51 message format; bundled classes | X-ALERT | RULED; NR-APEX |
| 18 | PoT never checked against outcomes (`pot-ledger-calibration`) | F-PROD | no ledger | M21 live ledger and K4 gate | AC-11 (P6-P1) | RULED; NR-APEX |
| 19 | integer overflow in `f_bump` (`pot-bump-floor-guard`) | F-PROD | floor before clamp | function not carried into APEX; arrays < 100,000 elements | X-CAPS | NOT APPLICABLE to APEX |
| 20 | analytics on every realtime tick (`perf-1`) | F-PROD | work not gated | one confirmed engine block (ARCH principle 3) | P6-R1 Profiler (user) | RULED; NOT RUN |
| 21 | target ping-pong, re-announcement (FM1) | F-STRESS | dedupe only against last id | bundled alert dedupe by (class, side, key); challenger hysteresis | X-ALERT, X-WHY; E13 C3 | RULED; NR-APEX |
| 22 | alert storms (FM2) | F-STRESS | alert per FVG inversion | no class on ≥ 4 of 5 bars | X-ALERT; E13 C3c | RULED; NR-APEX |
| 23 | "swept" = touched; intrabar sweep alerts (FM3) | F-STRESS | touch rule | strict trade-through; close-confirmed events | X-EVT; test 25 | RULED; NR-APEX |
| 24 | start-point dependence (FM5; S9, S10 gates) | F-STRESS/F-GATE | no-expiry pool | R-67…R-69, R-94, R-103; L-BIX; disclosure | P6-S1 (AC-5) | RULED; PineTS gates pass |
| 25 | target side vs Draw Direction (FM7) | F-STRESS | two logics | one shown DOL with "not a direction call" in its tooltip; direction weight 0; bias table OFF by default (R-106 item 5) | test 38 (DEV-56), X-DOL, VP-H3 | RULED; NR-APEX |
| 26 | back-month seeds and roll-bar alerts (FM8) | F-STRESS | no roll guard | GAP/HOLE flags; roll detector not built (A-34) | X-GAP; test 7 | PARTLY OPEN |
| 27 | volume re-ranks targets (FM9) | F-STRESS | volume in score | volume weight 0 | X-VOLINV | RULED; NR-APEX |
| 28 | PoT na at ATR = 0 (FM10) | F-STRESS | division by zero ATR | data-quality gate; warming na | X-WARM; test 4 | RULED; NR-APEX |
| 29 | TQ ranks tradeability backwards | F-CLAIM | dominated by 1/S | CRR gate; then REMOVED (R-106) | — | CLOSED |
| 30 | drifting or sloped path | F-CLAIM | no drift exists | flat Expected Path (A-11) | X-PATH | RULED; NR-APEX |
| 31 | pooled cone per instrument | F-CLAIM | pooling hides failures | A-44 cap; VP-D4 per root | VP-D4 (AC-13) | RULED; NR-APEX |
| 32 | analytic PoT as probability | F-CLAIM | miscalibrated | never displayed | VP-H2 | RULED |
| 33 | online isotonic recalibration | F-CLAIM | overfits | excluded | — | CLOSED |
| 34 | naive Wilson gate | F-CLAIM | overlapping probes counted as independent | n_eff gate, block ring (A-7) | AC-11 | RULED; NR-APEX |
| 35 | ECE veto; "not proven" clauses | F-CLAIM | ECE floor; weak clause form | A-6, A-22; P6-P1b | AC-11 | RULED; NR-APEX |
| 36 | PineTS divergences R-1…R-13; H-S4-1; 10-decimal returns; `for [i, x]` | F-PLAT | emulator | forbidden constructs; named residuals | AC-3 | RULED |
| 37 | R7 tuple aborts PineTS | F-PLAT | emulator | object form (R-29) | G4 | FIXED |
| 38 | nine-digit comparison rounding | F-PLAT | TradingView type system | R-72 in the reference | AC-3 | RULED |
| 39 | validator passes non-compiling code | F-PLAT/F-TOOL | static tool limits | G4 PineTS smoke; compile checkpoints | checkpoint 3 (S20) | OPEN (compile NOT RUN) |
| 40 | `alertcondition()` on unconfirmed ticks | F-PLAT | guard only by script | alerts inside the confirmed block | VP-R4 | RULED; NR-APEX |
| 41 | `timeframe.change("240")` disagreement | F-PLAT | UTC grid in PineTS | period from `time[1]` | VP-R7 | RULED |
| 42 | halt-boundary bar unflagged | F-PLAT | `time_close` boundary | fixed in sketch; M22 REMOVED | — | CLOSED |
| 43 | S0 lint defects (4) and the id-list residual | F-TOOL | lint coverage | fixed; self-test BAD/RBAD counts | lint self-test (G3) | FIXED (residual OPEN) |
| 44 | harness defects H-1…H-20 | F-TOOL | harness | fixed; one control each | VP-0c 12/12 | FIXED |
| 45 | S10 B5 record overflow | F-GATE | probe size | M = 32 probe slots | B5 | FIXED |
| 46 | process lapses (§2.7) | F-PROC | protocol pressure | disclosure; rules in §2.7 | R10 passes | DISCLOSED |
| 47 | marker requirements after R-106 | F-SPEC | user decision vs spec ∞23, VP and ARCH text | R-106; VP DEV-56 (out of scope, never counted as passed) | — | RULED |

---

## 4. Conclusions

| Item | Decision | Module | Evidence |
|---|---|---|---|
| Every v2 failure class maps to an APEX rule and a pre-registered Phase 6 assertion | INCLUDE-CORE (the register, §3) | M04, M06, M13, M17, M21, M24, M25 | §2.1, §2.2 |
| Strict trade-through, candidate band, cause codes, bundled deduplicated alerts, object caps | INCLUDE-CORE | M06, M17, M24, M25 | E3, E13, v2 audit |
| Start-point dependence handled by attribution and disclosure, not by a pool expiry | INCLUDE-CORE (ruled) | M04, M17 | S9, S10; R-67…R-69, R-94 |
| Every checker ships with a planted failure that must fail | INCLUDE-CORE (process) | toolchain | H-1…H-20; lint self-test; PC-DS1…6 |
| Refuted research claims (TQ, drift, isotonic, naive gate, ECE veto, analytic PoT) | EXCLUDE | — | §2.3 |
| Fresh HTF read on the closing bar (fixes v2 staleness) | RESEARCH-ONLY (RT-9) | M13 | rp-bias-done; NOT RUN offline |
| Roll-bar detector | RESEARCH-ONLY (not built in v1, A-34) | M01 | FM8 |
| Breaker definition, EQ strength | RESEARCH-ONLY | M04, M07 | PD-2; LIQ2 |

---

## 5. Definition differences

| # | Term | Version A | Version B | Which governs |
|---|---|---|---|---|
| D-1 | "R-n" | ARCH §20.2 rulings | OT §5 parity register; ARCH §23.1 risks | name the list every time |
| D-2 | "swept" | v2: the target was touched (`touched(high, low)`) | APEX: strict trade-through on the tick grid, events at the close; a touch at P is state 6 | ARCH |
| D-3 | "repaint" | v2/atlas usage: any change of a displayed value | ARCH §15: a confirmed value changing later (prefix, reload, start point); `…Live` values may change by design | ARCH |
| D-4 | start-point "convergence" | strict: every disagreement gone within 2·H (OT T5, DEV-3) | attributed pre-start (P) and warm-up (W) causes excluded, capped at 2%; unattributed strict (R-67, R-103, DEV-50…DEV-55) | ARCH + VP deviations |
| D-5 | "failure" in E13 | a failed pre-registered check C1-C9 on a scenario | in this document, also a refuted claim, a tool defect or a spec conflict (§1) | both, scoped |
| D-6 | the v2 overhaul count | "49 findings" (round-1 snapshot) | "46 verified fixes, 20 dropped" (merged plan, commit `48fb4d3`) | different objects: findings vs plan items |
| D-7 | E13's subject | "DOL v2" in ARCH A-43 | the frozen pre-overhaul `baseline_v2.pine` (2,448 lines) per E13 §1 | E13 §1 (the precise one) |

---

## 6. Red-team notes

1. **Most preventing rules are unverified on APEX.** The register has 23 rows marked NR-APEX (rows 1-3, 5-7, 9, 13, 14, 16-18, 21-23, 25, 27, 28, 30, 31, 34, 35 and 40). Until E13's suite runs on APEX with `contracts/apex.json` (which does not exist [C39-1]), "fixed in APEX" means "a rule exists", not "the failure is gone".
2. **Some v2 failures are kept on purpose.** The one-HTF-bar staleness (row 12) and the 15-ATR ejection (row 10) are consequences of the no-repaint and resource rules. They must be disclosed in `APEX_DATA_LIMITATIONS.md`, not described as fixed.
3. **Start-point dependence is permanent.** R-67…R-69 make the disagreement explainable, not absent. A user comparing two charts with different history depth will see different pre-start targets.
4. **The overhaul's verification record is in the journal, not the findings file.** The snapshot marks 46 of 49 findings "not yet verified"; anyone citing the audit should cite the commit and journal for what was verified and fixed.
5. **The tool-defect history argues for one more pass.** The third R10 pass found four harness defects the first two missed. Phase 6 should run the controls again on the exact harness version it uses (VP-0c).
6. **R-106 narrowed the claims, and the record must say so.** DEV-56 marks the marker, trade and cost tests out of scope and forbids reading them as "not applicable, so pass". The Phase 7 documents must keep that wording: the release makes no claim about markers, trades or costs, and the spec's ∞23 marker requirement is unmet by user decision, not satisfied.

---

## 7. Open questions

| # | Question | Why it matters | How to close |
|---|---|---|---|
| Q1 | Do the re-pointed DEV-56 assertions (X-DOL, X-CHAL, the DOL side class with PC-CZ1, the M20 tail class) detect what they claim? | they are new and have never run | their planted controls must FAIL in Phase 6 before any PASS is read (VP-0c pattern) |
| Q2 | Did the overhaul fix FM1-FM10 in the overhauled v2? | the CHANGELOG "before" entries | optional E13 run on the overhauled v2 (E13 §8 item 5) |
| Q3 | Does the optional bias table (OFF by default) still contradict the shown DOL when a user turns it on? | FM7 is closed for the default view only (test 38) | test 38 run with the table ON, or a tooltip check that the table names itself as context |
| Q4 | Is a roll-bar detector needed in v1 for GC and other interleaving feeds? | FM8, A-34 | X-GAP per roll step results (test 7) |
| Q5 | Does the `validate.cjs` reason-parsing residual hide any suppression? | S0 residual | a lint control with a capitalised reason |
| Q6 | What does TradingView do where PineTS diverges (R-12, R-13)? | HTF reads, time functions | user Bar Replay and compile (VP §6.3) |

---

## 8. Checks run for this document

**C38-1, rulings, errata, risks and failure inventory.** Read-only; counts and gap-checks the ARCH lists, looks for the R-106 row, and counts the v2 audit findings and E13 failure modes.

```
python3 -I apex/APEX_KNOWLEDGE_BASE/38_FAILURE_ANALYSIS/checks/rulings_inventory.py
```

Result on 2026-12-16, last run after commit `4f8e898` (re-run before this document's commit):
- ARCH §20/§20.1 errata A-n: 45 distinct ids, 1..45, no gaps, no duplicates;
- ARCH §20.2 rulings R-n: 106 distinct ids, 1..106, no gaps, no duplicates;
- R-106 row in ARCH §20.2: **present**; R-106 mentioned anywhere in ARCH: yes. (Earlier runs the same day found the row absent: first with no mention, then with only another workflow's uncommitted working text. The row landed while this document was being written.)
- ARCH §23.1 risks: 15 distinct ids;
- v2 audit findings: 49 headings, P1 18, P2 31;
- E13 failure modes FM1-FM10: 10 distinct ids, gaps none; the script reports duplicates [4, 7, 8, 9, 10]. E13 lists each FM in more than one table; the pattern `^| FM(\d+) |` matches only rows whose first cell is the bare id, so FM1-FM3 and FM5-FM6 are counted once and the other five twice. The duplicates are repeated table rows, not repeated ids.

Supporting reads (no script): the verification markers in the round-1 findings file were counted with `grep -c "| VERIFIED" dev-notes/runs/overhaul-r1-findings.md` (3) and `grep -c "| not yet verified" dev-notes/runs/overhaul-r1-findings.md` (46).

---

## 9. Sources

**[PROJ] this project.**
- `dev-notes/runs/overhaul-r1-findings.md`, `dev-notes/runs/overhaul-r1-journal.jsonl`; commit `48fb4d3`; `dev-notes/HANDOFF.md`.
- `apex/research/experiments/E13_stress_suite.md` (§5, §6, §8, R10); E1, E4, E12, E14, E15, E17 reports.
- `apex/research/OFFLINE_TOOLCHAIN.md` §4.5, §5.
- `apex/APEX_TESTS/phase5/STEP_LOG.md` (S0 decisions and review; S4-S8 harness findings; S9 and S10 notes; R-94 entry; S11 gates).
- `apex/APEX_ARCHITECTURE.md` §1.1-§1.3, §15, §16, §20 errata, §20.2 rulings, §23.1 risks.
- `apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md` §3, §4, §6, Deviations.
- `apex/APEX_ARCHITECTURE.md` §20.2 R-106 and VP DEV-56 (commit `4f8e898` and an earlier workflow sync); `dev-notes/workflows/apex-p5-build.js` (the first R-106 note, commit `cf88e70`); `apex/research/DATA_CATALOG.md` (GC exclusion).

**[DOC], [EDU], [PH], [PRE].** None added by this document.
