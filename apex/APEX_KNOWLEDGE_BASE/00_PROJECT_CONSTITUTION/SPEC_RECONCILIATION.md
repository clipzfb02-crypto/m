# Spec reconciliation: APEX ULTIMATE → APEX ∞ (governing)

- Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md` (received 2026-11-28, verbatim).
- Earlier spec: `dev-notes/brief/APEX_ULTIMATE_SPEC.md` (2026-11-27). Its requirements remain in force wherever APEX ∞ does not override them.

This document maps every APEX ∞ requirement to the phase and file that satisfies it, and states which work was already under way when APEX ∞ arrived. It is the lead architect's control document. It records status honestly: nothing is marked done until the file exists and has been reviewed.

**Status 2027-01-01:** R-171 (DEV-110) added TP1, a nearer first target, as display and one alert: build `c526d5f5…`; the target did not change. **Status 2026-12-31:** Phases 1 to 5 are done. Phase 6 has run on the final build `3d5718de…`; the full plan did not pass, no failure was traced to a wrong target, level or alert, and every cause is written down (`apex/APEX_TESTS/phase6/RESULTS_SUMMARY.md`, VALIDATION_PLAN DEV-105). The Phase 7 documents are written. After that run the user ordered a market data panel, a new look and PoT (R-166 to R-168, DEV-106): build `f68ff75c…`. Its target, alerts and plots equal the tested build's on the 9 comparison runs; the full Phase 6 plan was not run again. R-169 (DEV-107) then added LOCK as an option, PoT on 1h and alert and overnight fixes: build `7507418a…`; in BALANCED its shared plots, alert bars and targets equal the build before on 8 comparison runs. R-170 (DEV-108) made the calmer STEADY mode the default at the user's wish: build `69135d1d…`. Open: the user's check on the real platform (AC-16).

## 1. What already existed or was running when APEX ∞ arrived

| Work | Status at 2026-11-28 06:30 UTC | Feeds APEX ∞ part |
|---|---|---|
| DOL Engine v2 research study: 23 lenses × 2 researchers + 6 gap lenses, with replications on CME and BTC data | 51 of 61 agent calls done; synthesis not run | II-XI research base |
| DOL v2 bug-fix overhaul: 15-lens audit, 49 findings, verified patches | plan done; integration running | XXIV (preserve and improve v2) |
| Phase 1 workspace inspection: v2 and 5 legacy projects archived in `apex/legacy/` | I1 and I2 reports written; merge running | XXVIII steps 1-2 |
| Knowledge atlas: 18 docs + methodology matrix + data lab + offline toolchain, each red-teamed | 3 docs drafted; the rest running | XXIII, step 5, step 7 |
| Empirical research E1-E14 (real data, pre-registered, red-team re-run) | E1-E4 running; E5-E14 queued | XIX-XXI |

## 2. Deltas APEX ∞ adds, and how each is handled

| APEX ∞ requirement | Handling | Where |
|---|---|---|
| 1.3 Evidence hierarchy, levels 1-5; every output states its evidence level | Every feature-registry row and every on-chart output gets an evidence-level tag. Level-5 items are never shown as facts. | `APEX_FEATURE_REGISTRY.md`, `APEX_ARCHITECTURE.md`, the Pine data window |
| 2.1-2.3 Instruments (options, fixed income, swaps, CFDs), participants, venues, data feeds | New KB research track K6, plus the atlas doc 01 | `01_MARKET_FOUNDATIONS/`, `02_EXCHANGE_MECHANICS/`, `04_PRICE_DISCOVERY/` |
| 3.3 Market-impact models (Kyle λ, square root, Almgren-Chriss, IS); 3.4 VPIN | Atlas doc 02 (R4b) and KB agent 2 synthesis | `03_MARKET_MICROSTRUCTURE/` |
| 8.7 Econometrics and time series (unit roots, ARIMA, GARCH, structural breaks) | New KB track K1, with tests on real data | `16_ECONOMETRICS/`, `17_TIME_SERIES/` |
| 8.8 Information theory | New KB track K2 + experiment E17 (MI of features vs future returns) | `18_INFORMATION_THEORY/` |
| 18 Machine learning: theory of every listed method; external training, Pine deploys only frozen lightweight inference | New KB track K3 + experiment E15 (walk-forward ML vs heuristics, ablation, frozen coefficients if justified) | `19_MACHINE_LEARNING/`, `37_EXPERIMENTS/` |
| 16.1 Multi-horizon study (5-120 bars); 16.2 six separate forecast targets; 16.4 visible invalidation | Experiment E17 (horizons × targets) + E1 (path methods) | `APEX_FORECASTING_SPECIFICATION.md` |
| 17 Four kinds of number (feature score, ranking, uncalibrated confidence, calibrated probability) | A typed number system in the architecture: every displayed number carries its kind | `APEX_ARCHITECTURE.md`, Pine labels |
| 19 Setup taxonomy (continuation / reversal / range / expansion / destination); 8-stage signal architecture; abstention as a first-class output | Experiment E16 (each setup's historical performance after costs) + KB track K8 | `31_SIGNAL_ENGINEERING/`, Signal Engine |
| 20 Risk engine (EV, VaR/CVaR, Kelly, risk of ruin, sizing), informational only | KB track K7 + experiment E12 (tradeability) | `21_RISK_MANAGEMENT/`, Risk Assessment Engine |
| 21 The 26-module architecture with defined interfaces and no circular dependencies | Phase 4 adopts the 26 modules as the canonical module list | `APEX_ARCHITECTURE.md` |
| 22 Feature registry (14 attributes per feature); group scoring; missing-data states; adaptive weights tested out of sample | Phase 4 | `APEX_FEATURE_REGISTRY.md` |
| 23.4 Display modes Clean / Detailed / Debug | Visual Engine inputs | Pine |
| 7.4 A 14-state liquidity machine (earlier spec: 10) | E6 calibrates the transitions; the DOL spec adopts the 14 states | `APEX_DOL_SPECIFICATION.md` |
| 29 60 red-team tests | E13 stress suite extended to all 60, plus the Phase 6 red-team loop | `APEX_TESTS/`, `39_FINAL_AUDIT/` |
| 30 Ten agent deliverables `01_…md` to `10_INDEPENDENT_AUDIT.md` | **Status 2026-12-17: done.** All ten files exist (144,866 words after the 2026-12-17 completeness pass), with their checks in `agents/checks/`. Each passed an independent verify pass of run `wf_6c8801d0-474` with the verdict `pass_with_fixes`; the verify commits are `01d81d2`, `5a4d79a`, `ff61d46`, `0aa9d8f`, `d5df0a2`, `18fd200`, `27eb255`, `0930d78` and `91619ea`. Agents 02, 03, 04 and 06 were written on 2026-12-11, before R-106; the 2026-12-17 completeness pass added an R-106 header note to each. §30's synthesis is `agents/00_LEAD_ARCHITECT_SYNTHESIS.md`. It records which of their rows R-106 turned into history, registers every disagreement (132 agent rows and 19 cross-document items) with the governing document, and routes proposals to BUILD_PLAN steps, the architect, the VP owner or the user. It changes no rule. The synthesis has not had a separate verify pass; the completeness pass added its §6.1 (what the pass changed, and eight residuals with owners) | `APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/` |
| 31 A 40-folder KB with the A-K documentation template | **Status 2026-12-17: done, with the exceptions stated here.** All 40 folders hold at least one document; none is empty. The KB has 57 Markdown documents and 727,258 words, plus the `checks/` code of the Phase 3b folders. The index is `APEX_KNOWLEDGE_BASE/README.md`: per folder, its documents, word counts, scope, the atlas documents it indexes, its experiments and its status. **The atlas was not moved.** It stays at `apex/MARKET_KNOWLEDGE_BASE/` (19 documents, 388,000 words) because frozen pre-registrations and hashes cite its paths. The KB indexes, synthesises and extends it, so §3's "merged in" means "indexed", not "moved". Exceptions: (1) topic documents use A-K blocks per major topic, but `33_VALIDATION/` and `36_APEX_ARCHITECTURE/` hold plans and specifications, not topic documents; (2) KB12 §11, KB13 §11 and KB28 §10-§11 are compact combined blocks; (3) KB documents written before 2026-12-16 that name M19, M22, M23 or BUY/SELL now carry an R-106 header note (added 2026-12-17; the README lists them); R-106 governs them; (4) `apex/research/team/` is empty; the specialist lenses are in `dev-notes/study/`; (5) the README has not had a separate verify pass; the 2026-12-17 completeness pass re-counted it, re-ran all 17 KB check scripts (each output identical to its saved file) and the four inventory scripts | `apex/APEX_KNOWLEDGE_BASE/` |
| 32 DOL v2 migration document (Keep / Improve / Replace / Remove / Research further for every feature) | Phase 4, from WORKSPACE_INSPECTION + overhaul findings + experiments | `36_APEX_ARCHITECTURE/DOL_V2_MIGRATION.md` |
| 14 "Never hardcode Dubai local time" | Sessions are defined in exchange time zones with configurable inputs; nothing keys off the chart's or user's local time | Session Engine |
| BUY/SELL output and its machinery: the BUY/SELL/NEUTRAL answer (spec L93); 19 setup classification (L1332-1406); Part XII §20 risk engine (L1408-1460); Modules 22 Risk Assessment and 23 Signal Engine (L1509-1512); 23 default visible BUY/SELL markers and 23.2 signal appearance (L1584-1593, L1612-1623); 26 signal non-repaint and placement (L1805, L1813, L1818, L1823-1824); 29 signal tests 34-43 (L2012-2022); 33 required outputs BUY, SELL, setup score, invalidation (L2219-2225, L2228-2240); 34 signal quality and readable BUY/SELL (L2287-2292, L2307) | **User-directed deviation, decided 2026-12-16** ("u dont neeed to show buy sell only the DOL needed to show"; answers: BUY/SELL "Remove completely", chart default "DOL only"). M19, M22 and M23 are not built: no markers, scenario, stop, costs, reward-to-risk maths or track record. The default chart shows the DOL target only; cone, path, sessions, structure, liquidity map, imbalances and the bias table stay in settings, OFF by default; Classic stays one click. FAST/BALANCED sets only the challenger. Alerts keep classes 8-15 ("New DOL target" and "DOL target reached" ON), with X-ALERT's 10-bar and 4-of-5 rules built into every class. The signal tests 34-43 are re-pointed to the DOL target, and the marker, trade and cost tests are out of scope by user decision, never counted as passed. The signal and risk research stays in the KB (E2, E12, E16, E17; K7, K8) as history. | `APEX_ARCHITECTURE.md` §20.2 R-106 items 1-12 (item 12: the data-quality subsystems); `36_APEX_ARCHITECTURE/BUILD_PLAN.md` S12-S20 (S13-S15 removed); `33_VALIDATION/VALIDATION_PLAN.md` DEV-56, DEV-57 (verifier fixes) and DEV-58 (alert scope rules) |

## 3. Deliverable names (APEX ∞ governs; earlier-spec names map here)

| APEX ∞ file | Absorbs the earlier-spec file |
|---|---|
| `APEX_ULTIMATE.pine` | `APEX_ULTIMATE.pine` |
| `APEX_ARCHITECTURE.md` | `ARCHITECTURE.md` |
| `APEX_MATHEMATICS.md` | `MATHEMATICAL_SPECIFICATION.md` |
| `APEX_FEATURE_REGISTRY.md` + `APEX_DATA_LIMITATIONS.md` | `FEATURE_DATA_MATRIX.md` |
| `APEX_DOL_SPECIFICATION.md` | (new) |
| `APEX_FORECASTING_SPECIFICATION.md` | (new) |
| `APEX_STATISTICAL_VALIDATION.md` + `APEX_PERFORMANCE_REPORT.md` | `VALIDATION_REPORT.md` + `BACKTEST_REPORT.md` |
| `APEX_REPAINT_AUDIT.md` | `REPAINT_AUDIT.md` |
| `APEX_USER_GUIDE.md` | `USER_GUIDE.md` |
| `APEX_CHANGELOG.md` | `CHANGELOG.md` |
| `APEX_KNOWLEDGE_BASE/` | `MARKET_KNOWLEDGE_BASE/` (merged in) |
| `APEX_TESTS/` | `validation/` (harnesses, fixtures and results are mirrored or linked) |

## 4. Phase plan (APEX ∞ steps 1-18)

Status column re-checked 2026-12-17 (Phase 3b completeness pass) against the files in the repository.

| Step | Description | Status |
|---|---|---|
| 1-2 | Workspace inventory and DOL v2 inspection | done (I1, I2); merged into `apex/research/WORKSPACE_INSPECTION.md` |
| 3 | Research library directory | done: 40 folders, none empty (row 31) |
| 4-5 | Research by specialist agents; primary documentation verified | done: atlas (19 documents), experiments E1-E17, KB tracks K1-K8, ten agent deliverables and the synthesis (row 30) |
| 6-7 | Mathematical reference; feature-to-data matrix | done: `APEX_MATHEMATICS.md`, `APEX_DATA_LIMITATIONS.md`, `APEX_FEATURE_REGISTRY.md` |
| 8-9 | Architecture; module interfaces and state models | done in Phase 4: `APEX_ARCHITECTURE.md` (rulings to R-106) |
| 10-11 | Isolated prototypes, tested independently | done: E14 prototypes (`apex/research/experiments/E14_pine_prototypes.md`) |
| 12-13 | Integration plan; production engine | Phase 5 running, single writer, module by module: S1-S11 logged in `APEX_TESTS/phase5/STEP_LOG.md`, S12 in progress; S13-S15 removed by R-106. 2026-12-18: the user's DOL accuracy complaint (NQ 5m, S11 file) is ruled in ARCH §20.2 R-142…R-149 (shown-target hold, one-tick zone reach shown once, no HTF weight, Draw Score "nearness, not a chance"), routed to S17-S20, with VALIDATION_PLAN DEV-73; revised the same day after two reviews (hold of N_CH bars instead of ⌈H/5⌉, per-bar gates, planted controls, plain texts; DEV-74). **Open user question (before S17):** fewer target changes and a higher chance that the target on screen is reached pull against each other (synthetic NQ 5m, H = 60, `36_APEX_ARCHITECTURE/checks/r142_dol_hold_sim.out.txt`): (A, default) another target must be clearly easier for 2 bars: 14.7 changes per 100 bars, shown target reached within H from the bar you look 0.699; (B) for 6 bars: 8.8 and 0.628; (C) for 12 bars (the first ruling): 6.6 and 0.583; today's file: 23.9 and 0.745. **Answered 2026-12-18: the user chose (A).** S17 builds (A). |
| 14-17 | Pine audits, red team, out-of-sample tests, fixes | Phase 6, loop until dry: not started (VP frozen by hash; VP-0b data-touch audit done) |
| 18 | Final source and documentation | Phase 7: not started |

## 5. Platform truths that limit what can be proven (stated up front)

- **No TradingView compiler is reachable** (tradingview.com is blocked by the network proxy). Compile safety rests on:
  - grounding in the docs mirror;
  - the independent `pinescript-v6-validator`;
  - the `pynescript` parser;
  - execution in PineTS, whose v6 support is experimental.
  The final TradingView compile is the user's step, and any error is fixed immediately.
- **Bar Replay and live tick behaviour cannot be reproduced exactly offline.** Prefix-truncation repaint tests in PineTS approximate the historical/live equivalence check. Tests that cannot be run are marked NOT RUN.
- **Data on hand:**
  - CME futures 1h/1m for NQ, ES, YM, RTY, GC and CL (13 months of 1h, about 3 months of 1m);
  - NQ 1m 2022-12-26 to 2025-12-11, on disk at `apex/validation/data/raw/nq-es-trader-5k-payout/data/Dataset_NQ_1min_2022_2025.csv` (git-ignored). It has exactly 1,048,576 lines, Excel's row limit, so it was probably truncated (`apex/research/inspection/I2_signal_lineage.md`);
  - BTC 1h;
  - FX and futures ticks for about 5 weeks.
  - There is no equities, ETF or options data and no open interest. Claims for those asset classes stay theoretical unless data is obtained.
