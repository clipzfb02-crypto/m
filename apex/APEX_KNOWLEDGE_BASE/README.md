# APEX ∞ knowledge base · index

This is the index of `apex/APEX_KNOWLEDGE_BASE/`, the 40-folder research library of APEX ∞ Part XXIII §31. It lists,
for every folder:
- its documents, with word counts and a one-line scope;
- the atlas documents it indexes;
- the experiments and tests behind it;
- its status.

Last updated 2026-12-17 (Phase 3b; amended the same day by the completeness pass and by the Phase 3c citation and
durability pass, synthesis §6.2, and by the kb-index-synthesis verifier fixes, synthesis §6.3). Control document: `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`.

## Where the atlas is, and why it stays there

The knowledge atlas stays at **`apex/MARKET_KNOWLEDGE_BASE/`** (19 documents, 388,000 words). It was not moved,
renamed or edited when this knowledge base was built.
- **Why it stays.** Frozen pre-registrations, their SHA-256 hashes, the evidence ledger, the architecture and many
  other documents cite atlas paths and sections. Moving the files would break those citations and the hashed record.
- **How the KB relates to it.** The KB indexes, synthesises and extends the atlas; it does not copy it. Each KB document
  names the atlas documents it builds on, cites them as `[atlas NN §x]`, and adds what is new.
- **What "merged in" means.** `SPEC_RECONCILIATION.md` §3 maps `MARKET_KNOWLEDGE_BASE/` to `APEX_KNOWLEDGE_BASE/` as
  "merged in". That merge is by this index, not by a file move.

## Totals

| Item | Count | How it was counted |
|---|---|---|
| Folders | 40 of 40 (the names in spec §31) | `ls -d apex/APEX_KNOWLEDGE_BASE/[0-3][0-9]_*/ \| wc -l` |
| Empty folders | **none** | each folder holds at least one tracked `.md` file (see "Empty folders") |
| Markdown documents | 57 (this index included) | `git ls-files 'apex/APEX_KNOWLEDGE_BASE/*.md' \| wc -l`, after this index was committed |
| Words | 740,483 at `c41b1e1`; 741,366 at `c41b1e1` plus the kb-index-synthesis fixes (this index included) | `git ls-files -z 'apex/APEX_KNOWLEDGE_BASE/*.md' \| xargs -0 cat \| LC_ALL=C wc -w`. Live plans (VP, BUILD_PLAN) keep growing, so re-count before quoting |
| Agent deliverables (spec §30) | 10, plus the lead architect synthesis | `00_PROJECT_CONSTITUTION/agents/` |
| KB folder check scripts | 24: 18 Python checks, each with its saved output (`.out.txt`) beside it; 1 data helper (`08_ICT_AND_SMC/checks/i2_build_btc_1h.py`, which rebuilds I2's BTC input); 4 inventory or status scripts (KB34, KB37, KB38, KB39) that print to the terminal; 1 architect check (`36_APEX_ARCHITECTURE/checks/r113_wcal_floor.py`, R-113's numbers, no data, prints to the terminal). The completeness pass re-ran the 17 checks then present on 2026-12-17: every output identical to the saved file; the 4 inventory scripts also ran: KB37's, KB38's and KB39's agree with their documents, and KB34's reads the live build file, which moves (lint self-test PASS). The Phase 3c pass added `34_PINE_SCRIPT_V6/checks/pine_docs_mirror_check.py` and re-ran I2 from three data sources, each output identical; I2 no longer needs `--data-root` (synthesis §6.2) | `git ls-files 'apex/APEX_KNOWLEDGE_BASE/[0-3][0-9]_*/checks/*.py' 'apex/APEX_KNOWLEDGE_BASE/[0-3][0-9]_*/checks/*.sh'`, folder 00 left out |
| Agent check scripts | 21 Python checks, each with saved output; JSON run files for RA2, RA2b, RA3, RA3L, RA5, RA5L | `ls apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/` |
| Atlas | 19 documents, 388,000 words | `wc -w apex/MARKET_KNOWLEDGE_BASE/*.md` |
| Experiment reports E1-E17 | 17 documents, 269,861 words | `wc -w apex/research/experiments/*.md` |
| KB research tracks K1-K8 | 8 pre-registered tracks | `apex/validation/python/kb/K*/PREREG.md`, with code and `out/` beside each |

## How to read a KB document

- **What governs.** KB documents are research. The engine is governed by:
  - `apex/APEX_ARCHITECTURE.md` (ARCH; its §20.2 rulings supersede earlier text);
  - `apex/APEX_MATHEMATICS.md` (MATH, for formulas);
  - `apex/APEX_DOL_SPECIFICATION.md` (DOL, for M04-M07 and M17, below ARCH);
  - `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (the ledger, for wording; ARCH §20 supersedes it);
  - `33_VALIDATION/VALIDATION_PLAN.md` (VP, for Phase 6; frozen, changed only by dated deviations DEV-n).

  Every Phase 3b document lists where its reading differs from these, and which governs. The other engine
  specifications (`APEX_FORECASTING_SPECIFICATION.md`, `APEX_FEATURE_REGISTRY.md`, `APEX_DATA_LIMITATIONS.md`) are in
  `apex/` beside ARCH.
- **R-106.** The user decision of 2026-12-16 (ARCH §20.2 R-106) removed BUY/SELL, M19 Setup, M22 Risk and M23 Signal
  and made "DOL only" the default chart. It governs every KB text written before it. KB text about setups, signal
  machines, cost gates, fills and risk panels is research and history, not engine design. The "R-106 note" column
  below shows which documents say so in their own header; "added 2026-12-17" marks the header notes the completeness
  pass inserted.
- **Template.** For every major topic a document gives sections A Concept, B Foundation, C Mechanism, D Mathematics,
  E Data, F Implementation, G Reliability, H Failure, I Validation, J APEX integration, K Sources (spec §31.1).
- **Evidence levels.** L1 observed OHLCV, L2 derived measurement, L3 objectively defined event, L4 model
  interpretation, L5 discretionary hypothesis (never stated as fact).
- **Number types.** K1 score, K2 rank, K3 model estimate, K4 calibrated probability, R realised rate.
- **Source classes.** Peer-reviewed, official documentation, educational, practitioner hypothesis. Each document's
  conventions table defines its own tags, and the tag spellings differ between documents (see "Known gaps"). [PR]
  always means peer-reviewed; [PROJ] marks this project's own runs; [INST] (KB07, KB10, agents 03 and 04) marks an
  institution's own research series, such as a Federal Reserve Bank review.
- **Verification labels.** *search-verified* (a generic web search confirmed the record), *study-verified* or *as
  recorded* (taken from a project document), *publisher-verified 2026-12-17* (the publisher's own page was opened and
  volume, issue and pages read there), *source-opened 2026-12-17* (the arXiv or SSRN record itself was opened; the
  item stays a preprint), *unverified*. The Phase 3c pass added the two dated labels (synthesis §6.2).
- **Numbers.** Every number carries a tag to the experiment, track test, atlas section or check that produced it, for
  example `[E6]`, `[K1-T3]`, `[atlas 03 §F05]`, `[LD2]`.

## Folder index

How the columns were filled:
- **Words** are `LC_ALL=C wc -w` counts on 2026-12-17. All were re-checked at `c41b1e1` by the kb-index-synthesis
  verifier fixes (synthesis §6.3); rows 15, 33 and 36 were re-counted there, and the synthesis, KB34 and KB39 after
  the §6.3 edits.
- **Atlas** lists the atlas documents the folder's documents cite three or more times, most-cited first. Where a
  document only names its atlas base by path or once, the row says so.
- **Experiments and tests** lists the E-reports most cited in the folder's documents, the K-track behind it, and its
  own `checks/`.
- **Agent** lists the §30 deliverables that cite the folder three or more times.

| # | Folder | Documents (words) | Scope | Atlas | Experiments and tests | Status | R-106 note | Agent |
|---|---|---|---|---|---|---|---|---|
| 00 | `00_PROJECT_CONSTITUTION/` | `SPEC_RECONCILIATION.md` (1,822); `agents/00_LEAD_ARCHITECT_SYNTHESIS.md` (16,026, after its §6.3); ten agent deliverables (145,405; table below); `agents/checks/` | How APEX ∞ maps onto the work in progress; the ten §30 deliverables and their synthesis | all 19, through the agents (atlas map below) | all E1-E17 and K1-K8, through the agents; 21 agent checks | Control document current. Ten deliverables verified `pass_with_fixes`. Synthesis written 2026-12-17; the completeness pass added its §6.1, the Phase 3c pass its §6.2; the kb-index-synthesis verifier's six minor findings are fixed in its §6.3 | yes | — |
| 01 | `01_MARKET_FOUNDATIONS/` | `MARKET_PARTICIPANTS_AND_INSTRUMENTS.md` (11,486) | The instruments APEX may be applied to, the participants behind prices, the instrument descriptor; a hub for KB23-KB27 | 01, 02 (one citation each; KB23-KB27 index atlas 01 in detail) | K6 (`K6_exchange_discovery`), K4 | K6 track; red-team (R10) sections | yes (added 2026-12-17) | 01 |
| 02 | `02_EXCHANGE_MECHANICS/` | `EXCHANGE_MECHANICS.md` (11,199) | How venues match orders, open, close and halt, and what reaches an OHLCV bar | 01, 16 | K6 | K6 track; R10 sections | yes (added 2026-12-17) | 01, 02 |
| 03 | `03_MARKET_MICROSTRUCTURE/` | `MARKET_MICROSTRUCTURE.md` (9,500) | The order book, order flow and price impact, and what a bar-based indicator can see | 02, 16, 08 | E10, E11, E12 | Phase 3b; verified `pass_with_fixes` (`01d81d2`) | yes (added 2026-12-17) | 02 |
| 04 | `04_PRICE_DISCOVERY/` | `PRICE_DISCOVERY.md` (12,800) | Where, when and in which market price is formed; information shares; what a bar can say | 15 | K6; E11 | K6 track; R10 sections | not needed (names no removed module) | 01 |
| 05 | `05_AUCTION_THEORY/` | `AUCTION_THEORY.md` (10,582); `checks/a1_daytype_signflip_null` | The auction process, value, acceptance, the opening auction and day structure | 07, 04 | E10, E16, E7; check A1 | Phase 3b; verified `pass_with_fixes` (`ff61d46`; the verifier's edits landed in sync commits `2d0ab16`, `21c45c0`) | yes (added 2026-12-17) | 04 |
| 06 | `06_MARKET_STRUCTURE/` | `MARKET_STRUCTURE.md` (12,940); `checks/s1_pivot_density_ties`, `s1b_substep_density` | Pivots, swings, breaks, protected extremes, ranges and the structure state | 04, 14, 09 | E7, E16, E11, E3, E2; checks S1, S1b | Phase 3b; verified (`ff61d46`) | yes (added 2026-12-17) | 04 |
| 07 | `07_LIQUIDITY_THEORY/` | `LIQUIDITY_THEORY.md` (10,324); `checks/l1_reach_geometry` | Pools, clustering, the 14-state lifecycle, sweeps and the draw on liquidity | 03, 00, 05 | E3, E6, E8, E17, E7, E11; check L1 | Phase 3b; verified (`5a4d79a`) | yes (added 2026-12-17) | 03, 04 |
| 08 | `08_ICT_AND_SMC/` | `ICT_AND_SMC.md` (9,464); `checks/i1_pd_race_geometry`, `i2_pd_horizon_rebaseline` | Imbalances, blocks, structure vocabulary, premium/discount and time doctrines | 05, 00, 04, 06 | E7, E8, E3, E16; checks I1, I2 | Phase 3b; verified (`5a4d79a`) | yes (added 2026-12-17) | 03, 04 (agent 01 cites it twice) |
| 09 | `09_WYCKOFF/` | `WYCKOFF.md` (8,187); `checks/w1_tost_power` | Trading ranges, climaxes, springs and upthrusts, effort vs result, cause and effect | 06, 00 | E16, E10, E7, E6; check W1 | Phase 3b; verified (`5a4d79a`) | yes (added 2026-12-17) | 04 |
| 10 | `10_PRICE_ACTION/` | `PRICE_ACTION.md` (14,064); `checks/p1_leg_reach_geometry`, `p1b_substep_sensitivity` | Bars, legs, projections, Brooks concepts, support and resistance, prior value, setups | 14, 11, 04 | E16, E3, E7, E6, E1; checks P1, P1b | Phase 3b; verified (`ff61d46`) | yes (added 2026-12-17) | 04 |
| 11 | `11_VOLUME_ANALYSIS/` | `VOLUME_ANALYSIS.md` (9,473); `checks/v1_thin_vs_clock` | What bar volume measures, normalisation, VWAP and profiles, and why volume enters no score | 08, 07 | E10; check V1 | Phase 3b; verified (`01d81d2`) | yes (added 2026-12-17) | 02 |
| 12 | `12_VOLATILITY/` | `VOLATILITY.md` (9,572); `checks/shock_rule_rates` | Estimators, the volatility unit, clustering, the intraday clock, regimes, compression, shocks, event variance | 09, 15 | E4, E17, E15; shock-rule check | Phase 3b; verified (`d5df0a2`); §11 is a compact combined block | yes (added 2026-12-17) | 06 |
| 13 | `13_MOMENTUM_AND_TREND/` | `MOMENTUM_AND_TREND.md` (7,560); `checks/er20_state_definitions` | Moving averages, oscillators, vote inflation, divergence, trend strength and state | 10, 09 | E9, E4, E16; ER20 check | Phase 3b; verified (`d5df0a2`); §11 is a compact combined block | yes (added 2026-12-17) | none (fewer than three citations) |
| 14 | `14_STATISTICS/` | `STATISTICS.md` (8,436); `checks/dependence_and_intervals` | Units, robust description, dependence, intervals, testing, forecast comparison, overfitting control | 11, 12, 13 | E5, E1, E17, E15 | Phase 3b; verified (`0aa9d8f`) | yes | 05, 07 |
| 15 | `15_PROBABILITY/` | `PROBABILITY.md` (14,047); `checks/probability_identities` | Typed numbers, first passage, competing outcomes, priors and learners, proper scores, the K3 → K4 gate | 13, 12 | E17, E4, E15, E3 | Phase 3b; verified (`0aa9d8f`) | yes | 05, 07 |
| 16 | `16_ECONOMETRICS/` | `ECONOMETRICS.md` (11,756) | Regression, diagnostics and forecast evaluation | 11, 13 | K1 (PREREG SHA-256 `d298efd3…`); E3, E4, E15, E1 | K1 track; written 2026-11-28, completed 2026-11-30; R10 sections | yes (added 2026-12-17) | 05, 07 |
| 17 | `17_TIME_SERIES/` | `TIME_SERIES.md` (22,007) | Stationarity, ACF, ARMA, GARCH/EWMA, Kalman, breaks, Markov switching, seasonality | 11, 09 | K1; E1 | K1 track; written 2026-11-28, completed 2026-11-30; R10 sections | yes (added 2026-12-17) | 05, 06 |
| 18 | `18_INFORMATION_THEORY/` | `INFORMATION_THEORY.md` (21,279) | Entropy, mutual information, cross-entropy, surprise, complexity, signal-to-noise | 09, 11 (named by path as its base) | K2; E9 | K2 track; complete 2026-11-30; R10 sections | yes (added 2026-12-17) | 05, 07 |
| 19 | `19_MACHINE_LEARNING/` | `MACHINE_LEARNING.md` (22,462) | ML theory, evidence, and what Pine v6 can honestly run | 13, 18 (named by path) | K3; E15, E9 | K3 track; status complete 2026-11-30 (two T1 cells were then still running, as its header says); R10 sections | not needed (names no removed module) | 07 |
| 20 | `20_FORECASTING/` | `FORECASTING.md` (10,818); `checks/cone_coverage_mechanics` | Targets, the flat path, the empirical cone, coverage, horizons, invalidation, forecast evaluation | 12 | E17, E1, E5 | Phase 3b; verified (`0aa9d8f`) | yes | 07, 05 |
| 21 | `21_RISK_MANAGEMENT/` | `RISK_MATHEMATICS.md` (16,763) | EV, VaR/CVaR, Kelly, risk of ruin, sizing (informational) | 17 | K7; E12 | K7 track; written 2026-12-04; R10 sections. Its engine consumer (M22) was removed by R-106, so it is research only | yes (added 2026-12-17) | 08 |
| 22 | `22_EXECUTION/` | `EXECUTION.md` (9,725); `checks/x1_same_bar_rule` | From a confirmed bar to a realistic fill, and what it costs | 16, 17, 02 | E12, E17, E16; check X1 | Phase 3b; verified (`01d81d2`). Cost and fill parts have no engine consumer after R-106; its trade-through definitions still serve O1 | yes (added 2026-12-17) | 02, 08 |
| 23 | `23_FUTURES/` | `FUTURES.md` (10,827) | Contract mechanics, scales, carry, rolls, sessions | 01, 17 | K4 (PREREG `093d58d3…`); E4, E10 | K4 track; written 2026-11-30; R10 sections | yes (added 2026-12-17) | 01, 08 |
| 24 | `24_FOREX/` | `FOREX.md` (6,177) | Spot FX, FX futures and CFDs: quotes, pips, rollover, tick volume, sessions | 01, 17 | K4 | K4 track; R10 sections | yes (added 2026-12-17) | 01 |
| 25 | `25_COMMODITIES/` | `COMMODITIES.md` (10,306) | Energy, metals, grains, livestock, spot metals: delivery, term structure, reports, limits | 01, 17 | K4; E10, E4 | K4 track; written 2026-12-03; R10 sections | yes (added 2026-12-17) | 01 |
| 26 | `26_EQUITIES/` | `EQUITIES.md` (8,094) | Equities and ETFs (options out of scope): sessions, gaps, corporate actions, fragmented volume, cash indices | 01 | K4 | K4 track; R10 sections | yes (added 2026-12-17) | 01 |
| 27 | `27_CRYPTO/` | `CRYPTO.md` (7,207) | Spot, perpetual swaps and regulated futures: 24/7 clocks, venue fragmentation, funding, basis | 01, 17 | K4 | K4 track; R10 sections | yes (added 2026-12-17) | 01 |
| 28 | `28_INTERMARKET/` | `INTERMARKET.md` (6,797) | Reference symbols, alignment and staleness, HTF reads and leakage, timeframe agreement, correlation stability | 15, 14 | E11, E2, E14 | Phase 3b; verified (`d5df0a2`); §10-§11 are compact blocks | yes (added 2026-12-17) | none (agent 01 uses E11 directly, FM-D11) |
| 29 | `29_MACROECONOMICS/` | `MACROECONOMICS.md` (18,895) | Macroeconomics, intermarket context and scheduled-event risk | 15 | K5; E11, E5 | K5 track; R10 sections | yes (added 2026-12-17) | 01 |
| 30 | `30_SESSION_RESEARCH/` | `SESSION_RESEARCH.md` (7,483); `checks/dst_calendar` | Templates and home zones, DST, membership exactness, session levels, the time-of-day clock, the cash open, day statistics | none cited three times (it cites atlas entries one at a time) | E8, E12, E3, E16; DST check | Phase 3b; verified (`d5df0a2`) | yes (added 2026-12-17) | 01, 08 |
| 31 | `31_SIGNAL_ENGINEERING/` | `SIGNAL_ENGINEERING.md` (12,763) | Setup taxonomy, the 8-stage signal machine, persistence, abstention, FAST vs BALANCED | 18, 13, 17 | K8; E16 | K8 track; written 2026-12-10; R10 sections. M19 and M23 were removed by R-106, so it is research only | yes (added 2026-12-17) | 07 |
| 32 | `32_BACKTESTING/` | `BACKTESTING.md` (11,330) | Chronological design, baselines, metrics, overfitting controls, realistic fills | 16, 11, 17, 13 | K8; E16, E12 | K8 track; written 2026-12-10; R10 sections | yes (added 2026-12-17) | 07 |
| 33 | `33_VALIDATION/` | `VALIDATION_PLAN.md` (45,266 at `c41b1e1`) | The Phase 6 pre-registration: tests, pass rules, red-team tests, deviations | 11, 09 | E13, E17, E2, E12, E14 and others | Pre-registration written 2026-12-03; its hash is taken before any APEX output is read (§0 freeze rule, VP-0a); deviations DEV-1…DEV-71 (at `c41b1e1`). A plan, not an A-K topic document | yes | 10, 09 (both by name) |
| 34 | `34_PINE_SCRIPT_V6/` | `PINE_SCRIPT_V6.md` (8,015); `checks/toolchain_facts.sh` | The engineering rules APEX is built under, the toolchain that checks them, and what only TradingView can prove | 18 | E14, E13 | Phase 3b; verified (`27eb255`). S0-S11 compiled on TradingView at checkpoint 1 (`apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md`, sha `3f8d214d…`; 0 errors, 0 warnings, renders; commit `d310497`); later steps have not been compiled; no-repaint and runtime behaviour remain PineTS evidence until Phase 6 | yes | 09 |
| 35 | `35_DATA_ENGINEERING/` | `DATA_ENGINEERING.md` (8,847) | Sourcing, cleaning, session-aware resampling, rolls, time zones, survivorship, provenance | 18, 01 | K8; E16 | K8 track; written 2026-12-10; R10 sections | not needed (names no removed module) | 02 |
| 36 | `36_APEX_ARCHITECTURE/` | `BUILD_PLAN.md` (25,456 at `c41b1e1`); `EVIDENCE_LEDGER.md` (24,619); `DOL_V2_MIGRATION.md` (11,979); `drafts/D1_pine.md` (15,040), `D2_quant.md` (16,273), `D3_trader.md` (16,885); `checks/r113_wcal_floor.py` | The Phase 5 build plan (S0-S20), the Phase 4 evidence ledger, the v2 → APEX migration map, and the three Phase 4 architecture drafts | the ledger cites 15 of the 19 three or more times (all but 08, 11, 16, 17) | E1-E17 (the ledger) | Plans and specifications, not A-K topic documents. `apex/APEX_ARCHITECTURE.md` itself is outside the KB. BUILD_PLAN carries dated entries up to 2026-12-17; the ledger and the migration map carry R-106 notes; the three drafts (2026-12-03) were inputs to the Phase 4 judge panel and are kept for the record | yes (not the drafts) | 10 (09 and 10 also cite the ledger by name) |
| 37 | `37_EXPERIMENTS/` | `EXPERIMENTS.md` (9,117); `checks/prereg_inventory.py` | What E1-E17 and K1-K8 asked, how they were frozen, what they found, what entered the engine | none (it cites atlas 13 once) | E1-E17, K1-K8 (an index; nothing re-run) | Phase 3b; verified (`27eb255`) | yes | none by name (agent 10 cites the E-reports directly) |
| 38 | `38_FAILURE_ANALYSIS/` | `FAILURE_ANALYSIS.md` (9,760); `checks/rulings_inventory.py` | What failed, why, and which rule now prevents it | 18 (twice) | E13, E17, E12, E14 | Phase 3b; verified (`27eb255`). Phase 6 failures will land in `apex/APEX_TESTS/phase6/FAILURES.md` (VP §4.9), which does not exist yet | yes | 10 (twice) |
| 39 | `39_FINAL_AUDIT/` | `FINAL_AUDIT.md` (7,847); `checks/audit_status.sh` | The audit plan, the index, and where each Phase 6 result will land | 18 | E13 | Phase 3b; verified (`27eb255`). **Audit status: PENDING**: Phase 6 and Phase 7 have not run | yes | 10 (twice by path, once by the bare name `FINAL_AUDIT`) |

## The ten agent deliverables (spec §30)

All are in `00_PROJECT_CONSTITUTION/agents/`, each with its checks in `agents/checks/`. The synthesis
`00_LEAD_ARCHITECT_SYNTHESIS.md` holds:
- what the ten agree on;
- the disagreement register (132 agent rows, 19 cross-document items), each with the document that governs;
- the proposals routed to BUILD_PLAN steps and owners;
- the research questions that remain.

"KB folders cited" lists the folders a deliverable cites three or more times (folder 00 left out). It was counted by
matching `KBnn` and `nn_FOLDER_NAME` in the text.

| # | Deliverable | Words | Checks | KB folders cited | Atlas cited (≥ 3 times) | Verify |
|---|---|---:|---|---|---|---|
| 01 | `01_FINANCIAL_MARKET_FOUNDATIONS.md` | 14,031 | FM1 | 01, 02, 04, 23, 24, 25, 26, 27, 29, 30 (KB08 twice) | 01, 16 | `pass_with_fixes` (`0930d78`, `91619ea`) |
| 02 | `02_MARKET_MICROSTRUCTURE.md` | 9,648 | MS1, MS1b, MS2 | 02, 03, 11, 22, 35 | 02, 16, 08 | `pass_with_fixes` (`01d81d2`) |
| 03 | `03_LIQUIDITY_DOL_RESEARCH.md` | 9,905 | LD1, LD2, LD3 | 07, 08 | 03 | `pass_with_fixes` (`5a4d79a`) |
| 04 | `04_PRICE_ACTION_METHODOLOGIES.md` | 16,519 | PM1 | 05, 06, 07, 08, 09, 10 | 00, 07, 04 | `pass_with_fixes` (`ff61d46`) |
| 05 | `05_QUANTITATIVE_MATHEMATICS.md` | 16,745 | QM1, QM2, QM3, QM4 | 14, 15, 16, 17, 18, 20 | 13, 11 | `pass_with_fixes` (`0aa9d8f`) |
| 06 | `06_VOLATILITY_REGIME_RESEARCH.md` | 12,954 | VR1 | 12, 17 | 09, 10 | `pass_with_fixes` (`d5df0a2`) |
| 07 | `07_FORECASTING_AND_MODELLING.md` | 17,313 | MD1 | 14, 15, 16, 18, 19, 20, 31, 32 | 13, 12 | `pass_with_fixes` (`18fd200`) |
| 08 | `08_FUTURES_EXECUTION_AND_RISK.md` | 14,547 | FE1, FE2 | 21, 22, 23, 30 | 16, 17, 01 | `pass_with_fixes` (`18fd200`) |
| 09 | `09_PINE_SCRIPT_ENGINEERING.md` | 15,627 | PE1 | 34; the VP by name | 18 | `pass_with_fixes` (`27eb255`) |
| 10 | `10_INDEPENDENT_AUDIT.md` | 18,116 | RA1, RA2/RA2b, RA3/RA3L, RA4, RA5/RA5L | 36; the VP, BUILD_PLAN, ledger and KB39 by name; the build | 11, 18, 09, 14, 05, 03, 00 | `pass_with_fixes` (`0930d78`, `91619ea`) |

## Atlas map: where each atlas document is indexed

"KB folders" lists the KB documents that cite the atlas document three or more times, most-cited first.
"Agents" lists the deliverables that cite it three or more times.

| Atlas document (words) | KB folders | Agents |
|---|---|---|
| `00_METHODOLOGY_OBJECTIVITY_MATRIX.md` (28,002) | 08, 07, 09; the ledger | 04, 10 |
| `01_market_mechanics.md` (17,949) | 23, 25, 24, 26, 27, 35, 02; the ledger (KB01 cites it once, as its base) | 01, 08 |
| `02_market_microstructure.md` (15,120) | 03, 22; the ledger | 02 |
| `03_liquidity_theory.md` (27,757) | 07; the ledger | 03, 10 |
| `04_market_structure.md` (22,087) | 06, 08, 10, 05; the ledger | 04 |
| `05_ict_smc.md` (28,308) | 08, 07; the ledger | 10 (03 and 04 cite it twice each) |
| `06_wyckoff.md` (16,617) | 09, 08; the ledger | none (04 cites it once) |
| `07_auction_market_theory.md` (19,054) | 05, 11; the ledger | 04 |
| `08_volume_vwap.md` (22,709) | 11, 03 | 02 |
| `09_volatility.md` (21,109) | 12, 17, 13, 06, 33; the ledger; KB18 by path | 06, 10 |
| `10_momentum.md` (13,514) | 13; the ledger | 06 |
| `11_statistical_mathematics.md` (32,656) | 14, 16, 17, 32, 10, 33; KB18 by path | 05, 10 |
| `12_forecasting.md` (18,551) | 20, 14, 15; the ledger | 07 |
| `13_probability_calibration.md` (20,736) | 15, 32, 31, 14, 16; the ledger; KB19 by path | 05, 07 |
| `14_multi_timeframe.md` (17,190) | 10, 28, 06; the ledger | 10 |
| `15_intermarket.md` (18,505) | 28, 29, 04, 12; the ledger | none |
| `16_futures_execution.md` (10,924) | 22, 32, 03, 02 | 02, 08, 01 |
| `17_risk_transaction_costs.md` (14,412) | 32, 22, 21, 27, 24, 31, 23, 25 | 08 |
| `18_pine_v6_implementation.md` (22,800) | 34, 35, 39, 31; the ledger; KB19 by path; KB38 twice | 09, 10 |

## Experiments and research tracks

| Source | What it is | Main KB folders |
|---|---|---|
| E1 forecast paths | Path methods and the flat path | 20, 17, 14 |
| E2 signals | Pre-registered signal rules | 06, 28, 33 (history after R-106) |
| E3 DOL hypotheses | Reach, race and travel toward liquidity | 07, 08, 16 |
| E4 regime calibration | Volatility states, the prior and OE50 | 12, 13, 15, 16 |
| E5 statslib | Dependence, intervals and tests | 14 |
| E6 sweep lifecycle | Sweep outcomes and lifecycle transitions | 07 |
| E7 structure rules | BOS/CHoCH, ranges, structure state | 06, 08 |
| E8 session time | Session membership and time-of-day effects | 30, 07 |
| E9 momentum factors | Momentum and trend factors | 13, 19 |
| E10 volume and VWAP | Volume normalisation, profiles, nodes | 11, 05, 03 |
| E11 MTF and intermarket | HTF reads, reference symbols | 28, 04, 29 |
| E12 tradeability | Costs and fills (history after R-106) | 22, 21, 30 |
| E13 stress suite | Stress scenarios and checks C1-C9 | 33, 38, 39 |
| E14 Pine prototypes | Prototypes and platform behaviour | 34, 33 |
| E15 ML models | Walk-forward ML vs heuristics | 19, 15 |
| E16 setups | Setup taxonomy and performance (history after R-106) | 31, 32, 06, 10 |
| E17 horizons and targets | Horizons × targets, the cone | 20, 15, 14 |
| K1 `K1_econometrics_ts` | Econometrics and time series | 16, 17 |
| K2 `K2_information_theory` | Information theory | 18 |
| K3 `K3_machine_learning` | Machine learning | 19 |
| K4 `K4_asset_classes` | Asset classes | 23-27 |
| K5 `K5_macro_news` | Macro and scheduled news | 29 |
| K6 `K6_exchange_discovery` | Exchange mechanics and price discovery | 01, 02, 04 |
| K7 `K7_risk_math` | Risk mathematics | 21 |
| K8 `K8_signal_bt_data` | Signals, backtesting and data engineering | 31, 32, 35 |

The experiment reports are in `apex/research/experiments/` (file names `E1_forecast_paths.md` … `E17_horizons_targets.md`).
The K-track code, pre-registrations and outputs are in `apex/validation/python/kb/`. KB37 lists the frozen hashes.

## Empty folders

None. Every one of the 40 folders holds at least one tracked document. Check with:
`for d in apex/APEX_KNOWLEDGE_BASE/[0-3][0-9]_*/; do git ls-files "$d" | grep -q . || echo "$d"; done`
(it prints nothing).

## Known gaps

These are recorded here so that no reader takes the index as a claim that they are closed.

1. **Not every document is an A-K topic document.** `33_VALIDATION/` and `36_APEX_ARCHITECTURE/` hold plans and
   specifications. In KB12 (§11), KB13 (§11) and KB28 (§10-§11) the short topics are compact combined blocks, which their
   verifier accepted.
2. **R-106 notes.** Since the 2026-12-17 completeness pass, every KB document that names M19, M22, M23 or BUY/SELL
   carries an R-106 header note, except the three frozen Phase 4 drafts in `36_APEX_ARCHITECTURE/drafts/`. The notes
   label the old text; they do not rewrite it. KB21, KB22 and KB31 still describe cost, fill, risk and signal machinery
   the engine no longer has, and could be shortened (synthesis X17).
3. **Tag spellings still differ between documents.** The 2026-12-17 label audit (synthesis X13, §6.2) found [PR]
   used only for peer-reviewed work; KB34, KB37, KB38 and KB39 use [PROJ] for project runs. Osler (2000), *Economic
   Policy Review* 6(2), a Federal Reserve Bank publication, is now labelled [INST] in KB07, KB10 and agents 03 and 04.
   Each document's conventions table still defines its own spellings (for example [PRE] versus [WP]).
4. **The Pine docs mirror is not in the repository.** It is TradingView's text, so it is not copied here. Since
   2026-12-17, `34_PINE_SCRIPT_V6/checks/pine_docs_mirror_manifest.txt` pins the snapshot the KB cites (two GitHub
   repositories, their commits, a hash per file), and `pine_docs_mirror_check.py` tests any copy (KB34 C34-2). One of
   the two repositories was re-created on 2026-12-10: 118 of its 134 files are unchanged, two cited line ranges
   moved, and one cited limit now reads 1,200 variables per scope where the KB says 1,000 (synthesis X14, §6.2).
5. **Some official pages were seen only as search summaries.** KB25, KB35 and agent 08 mark each one, for example the
   exchange trading-hours page whose host was blocked. Agent 09 marks second-hand platform limits the same way.
6. **`apex/research/team/` is empty.** The specialist lenses the KB writers used are in `dev-notes/study/`.
7. **Nothing beyond the compile is TradingView-proven.** S0-S11 compiled on TradingView at checkpoint 1 (`apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md`, sha `3f8d214d…`; 0 errors, 0 warnings, renders; commit `d310497`); later steps have not been compiled; no-repaint and runtime behaviour remain PineTS evidence until Phase 6. The audit is
   `39_FINAL_AUDIT/` (status PENDING).
8. **No agent deliverable cites KB13, KB28 or KB37 three or more times.** Their results (E9, E11, the experiment
   index) reach the agents through the E-reports directly.
9. **This index and the lead architect synthesis have had one verify pass** (kb-index-synthesis, 2026-12-17). Its six
   minor findings, F1-F6, are fixed (synthesis §6.3). Before it, a completeness pass on
   2026-12-17 recounted the index and re-ran the KB checks (see "Totals"). Its changes and its eight residuals, each
   with an owner, are in synthesis §6.1; the Phase 3c pass (§6.2) closed two of them (CR-6 citations, CR-7 data).
10. **The checks' market data are not committed.** Every data-reading KB check reads the git-ignored
   `apex/validation/data`, which `apex/validation/fetch_data.sh` rebuilds from pinned commits
   (`apex/research/DATA_CATALOG.md`; the CME files carry no licence and must not be redistributed).
   `08_ICT_AND_SMC/checks/i2_pd_horizon_rebaseline.py` now pins its six inputs by SHA-256 and reads them there, and
   `i2_build_btc_1h.py` rebuilds its BTC file from the pinned Bitstamp source (synthesis §6.2 CR-7).
