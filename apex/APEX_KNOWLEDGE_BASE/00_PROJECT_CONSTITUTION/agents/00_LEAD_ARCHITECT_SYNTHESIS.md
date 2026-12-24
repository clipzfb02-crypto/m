# 00 · Lead architect synthesis of the ten agent deliverables

APEX ∞ §30 ("The lead architect must synthesize all results"). Phase 3b, workflow run `wf_6c8801d0-474`.

| Field | Value |
|---|---|
| Written | 2026-12-17 |
| Role | Lead architect (synthesis). This document reads the ten deliverables in this folder and states where they agree, every place they disagree with each other or with the architecture and the atlas, how each disagreement is resolved and which document governs, and what the results change for the engine. |
| What it may do | Record, resolve by the governing order below, and route proposals to the owner of the named document or BUILD_PLAN step. |
| What it may not do | Change any rule of `apex/APEX_ARCHITECTURE.md` (ARCH), `apex/APEX_MATHEMATICS.md` (MATH), `apex/APEX_DOL_SPECIFICATION.md` (DOL), the frozen `33_VALIDATION/VALIDATION_PLAN.md` (VP), `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` (ledger) or the atlas `apex/MARKET_KNOWLEDGE_BASE/`. Every "change" below is a proposal with evidence, not a ruling. |
| Inputs | The ten deliverables `01_…md` to `10_…md` (144,347 words at `c1671a4`, when this document was written; 145,405 at `b79a583` and `c41b1e1`, after the header notes and fixes of §6.1-§6.2; `LC_ALL=C wc -w`; table in §1), their checks in `checks/`, the verify results of run `wf_6c8801d0-474`, ARCH §20.2 (rulings to R-106), BUILD_PLAN S12 and S16-S20 as of 2026-12-17, VP DEV-56…DEV-58, E3 §A.1. |
| Not used | No market data was read and no market test was run for this document. Every market number below is quoted from an agent deliverable or a document it cites, with that tag. §8 lists the checks this document ran itself (file counts, greps, reads). |

**Governing order** (as every deliverable applies it): a user decision recorded as a ruling (R-106, 2026-12-16) >
ARCH §20.2 rulings > the rest of ARCH for the engine > MATH for formulas > DOL for M04-M07 and M17 below ARCH > the
ledger for wording (ARCH §20 supersedes ledger rows) > VP for Phase 6 (frozen; changed only by dated deviations
DEV-n) > atlas, KB documents and these deliverables (research). A later ruling governs an earlier text.

**Conventions.**
- Evidence levels follow spec ∞ §1.3: L1 observed OHLCV, L2 derived measurement, L3 objectively defined event, L4
  model interpretation, L5 discretionary hypothesis (never stated as fact).
- Number types follow ARCH §7.1: K1 score, K2 rank, K3 model estimate, K4 calibrated probability (only after the
  gate), R realised rate.
- Tags are those of the deliverables: `[FM1]`, `[MS1]`, `[LD2]`, `[PM1]`, `[QM1]`, `[VR1]`, `[MD1]`, `[FE1]`, `[PE1]`,
  `[RA4]` are agent checks in `checks/`; `[E3 B.7]` is an experiment section in `apex/research/experiments/`;
  `[atlas 13 R8-G]` is an atlas section; `[K1-T3c]` is a KB track test. "agent 05 D1" means row D1 of agent 05's
  Disagreements table.
- This document is a register, like `SPEC_RECONCILIATION.md`. The A-K blocks of spec §31.1 live in the ten
  deliverables and the 40 folders; this document does not repeat them.

---

## 0. Executive summary

1. **All ten deliverables exist and were verified.** Each was checked by an independent verify pass of run
   `wf_6c8801d0-474`, and each verdict was `pass_with_fixes` (§1). Four of them (agents 02, 03, 04, 06) were written on
   2026-12-11, before the user's R-106 decision of 2026-12-16, and carry no R-106 note. §3 lists which of their rows are
   now history.
2. **The ten agree on the engine's core.**
   - No directional number or weight anywhere, zero drift.
   - A strict trade-through outcome (O1).
   - ATR14 as the unit, with σ₁ = 0.625 as the fallback scale.
   - Time of day only as a calibration bucket and a slot index.
   - A frozen prior (p₀ or the RESEARCH logit) corrected by OE50, with K4 only through the gate.
   - The Draw Score is a K2 rank.
   - School labels carry weight 0, and L5 vocabulary is banned.
   - Microstructure flow features are excluded.
   - The build is confirmed-bar only, with `[1]` + `lookahead_on`.
   - Nothing beyond the compile is TradingView-proven: S0-S11 compiled on TradingView at checkpoint 1 (COMPILE_FEEDBACK.md, sha `3f8d214d…`; 0 errors, 0 warnings, renders; commit `d310497`); later steps have not been compiled; no-repaint and runtime behaviour remain PineTS evidence until Phase 6 (§2 A12; updated 2026-12-17, §6.3).
3. **No agent found an error in ARCH's mathematics.** Agent 10 recomputed p₀ at 3.27 ATR, the RESEARCH 0.5 crossing at
   3.40 ATR, max p₀ 0.971, the DS ring bound of 1,013 bars and the ATR seed residue, and all matched [agent 10 §5;
   RA4, RA2b].
4. **The register in §4 holds 132 agent-level rows** (agent 01 D1-D11, 02 D1-D11, 03 D1-D13, 04 C1-C15, 05 D1-D12,
   06 D1-D15, 07 D1-D15, 08 D1-D15, 09 D1-D15, 10 G1-G10). It adds 19 cross-document items (§4.11), found by reading
   the deliverables against each other and against verifier residuals.
   - 73 rows are resolved by the governing text, with the agent agreeing. Four of them keep an open part (03-D1,
     05-D11 as proposals; 02-D4, 07-D5 as research).
   - 15 are moot because R-106 removed the module they concern.
   - 44 stay open: 15 as proposals (§5), 17 as research questions (§6), 12 as documentation fixes.
   - The counts come from the status column of §4.1-§4.10 (§8 check 8).
5. **Thirteen definitions are stated both ways in §4.12, and none is silently changed.** They are: what a
   session-window bar is, what a data break is, the unit of the horizon, what a hit is, what "liquidity" means, what
   equal highs/lows are, whether a draw is a bias, the Draw Score's type, the number of lifecycle states, what a sweep
   is, what "calibrated" means, the volatility unit and whether the flat path is a forecast. The architecture governs
   the engine in every case.
6. **The largest open issue is construct validity, raised by four agents (02, 03, 05, 10) that converge.**
   - In the NONE cell the Draw Score is a pure distance rank [RA4 §5].
   - Liquidity levels behave like random prices at the same distance [E3 l.528; E6 summary 4].
   - VP-D1 / AC-15 therefore tests geometry and cannot fail for lack of a liquidity effect.
   - The ledger's claim 1 and the R-106 tooltip still use the word "liquidity" or widen a prior-day result (E3 H1b)
     to every target type.
   - The fix is wording plus a matched random-level arm. It needs the architect (ledger, R-106 item 5 text) and the
     VP owner (a report-only deviation). It is not a rule change by this document (§5, EP-1, EP-3, EP-4, V-1).
7. **Three proposals need a ruling before their build step.**
   - Visible honesty text in the Clean DOL label versus correcting ARCH §23.1's notes (EP-2, before S17).
   - Hiding the DOL target on non-standard charts (EP-8, before S17; ARCH R-106 currently keeps it with a warning).
   - R7 intrabar coverage without `calc_bars_count` (EP-9, before S20 and the binding T5 runs).
8. **One open user decision.** Should class 8 "New DOL target" stay ON by default? VP DEV-58 measured it on the
   simulator: 0.280 fires per bar on NQ 1h and 0.197 on ES 5m [VP DEV-58]. The question waits for compile
   checkpoint 2 at S16 (EP-5). This document does not change the default.
   - **Update 2026-12-17 (§6.3).** ARCH §20.2 has ruled the three proposals of item 7: EP-2 by R-108 (the DOL label's
     last visible line is "not a trade signal", in both looks), EP-8 by R-111 (adopted: on a non-standard chart the
     DOL is hidden at the output layer) and EP-9 by R-112 (`calc_bars_count = 100000` on R7). R-107…R-120 rule the
     other items routed to the architect; §4 and §5 mark each "→ R-1xx". Item 8 is decided by the user: class 8
     defaults OFF (commit `c68a897`; ARCH R-106 item 6 as amended; VP DEV-71). This document changes no default.
9. **Phase 6 needs 15 additions, all by dated pre-results deviation, never by editing frozen text** (§5.4). The most
   important are:
   - P6-S1 reported under its pre-results rule beside the amended rule (V-4);
   - a forward holdout cut at 2026-12-16 (V-5);
   - a unit tolerance for small-unit files under PineTS's 10-decimal storage (V-6);
   - the DOL-P2 estimand restated before it runs (V-2).
10. **25 research questions remain** (§6). The largest:
    - whether pools are reached more often than arbitrary levels at equal distance;
    - the cause of p₀'s 5-6 pp under-prediction on CME 1h [QM1];
    - whether OE50 repairs a broken base [atlas 13 R8-G vs E4 R4];
    - the gate's false-label rate on real streams;
    - every fact that only TradingView can establish.

---

## 1. The ten deliverables and their state

| # | File | Words | Written (R-106 note) | Own checks | Verify verdict (commit) | Central result in one line |
|---|---|---:|---|---|---|---|
| 01 | `01_FINANCIAL_MARKET_FOUNDATIONS.md` | 14,031 | 2026-12-16 (yes) | FM1 | pass_with_fixes (`0930d78`, `91619ea`) | On the median of 57 1m series, 22.0% of 60-bar windows last more than 1.10× 60 minutes; 10 series exceed 50% [FM1]. H counted in bars is a trade clock on thin charts. |
| 02 | `02_MARKET_MICROSTRUCTURE.md` | 9,648 | 2026-12-11 (no; header note added 2026-12-17) | MS1, MS1b, MS2 | pass_with_fixes (`01d81d2`) | The post-sweep burst is carried by the bar's own range (68-100%) [MS1]; one-lot formula impact is 0.25-1.57× the half-spread [MS2, L4]. |
| 03 | `03_LIQUIDITY_DOL_RESEARCH.md` | 9,905 | 2026-12-11 (no; header note added 2026-12-17) | LD1, LD2, LD3 | pass_with_fixes (`5a4d79a`) | The engine's equal-high merge differs from the ICT reading on 39.4% of pairs [LD2]; the DOL-P2 estimand picks the larger threshold by construction [LD3]. |
| 04 | `04_PRICE_ACTION_METHODOLOGIES.md` | 16,519 | 2026-12-11 (no; header note added 2026-12-17) | PM1 | pass_with_fixes (`ff61d46`) | Pivot dealing ranges contain the close on 62-70% of bars [PM1]; schools add no directional information (E2 0/64, E16 0/59). |
| 05 | `05_QUANTITATIVE_MATHEMATICS.md` | 16,745 | 2026-12-12 (yes, added at verify) | QM1-QM4 | pass_with_fixes (`0aa9d8f`) | p₀ is within 1.8 pp on average on 1m, 5m and BTC 1h at every grid H and 5-6 pp low on CME 1h [QM1]; F-53's interval covers ≥ 0.933 in its domain [QM3]. |
| 06 | `06_VOLATILITY_REGIME_RESEARCH.md` | 12,954 | 2026-12-11 (no; header note added 2026-12-17) | VR1 | pass_with_fixes (`d5df0a2`) | Intraday, vState and the cone tercile g are different objects (ρ 0.42-0.81 on 5m); lvr is 35-77% time of day on CME 5m [VR1]. |
| 07 | `07_FORECASTING_AND_MODELLING.md` | 17,313 | 2026-12-16 (yes) | MD1 | pass_with_fixes (`18fd200`) | OE50's prior weight is worth 50/deff independent outcomes; a deff-scaled arm costs 0.08-0.37% vs 1.7-3.2% at deff 10 [MD1 Part 3]. |
| 08 | `08_FUTURES_EXECUTION_AND_RISK.md` | 14,547 | 2026-12-16 (yes) | FE1, FE2 | pass_with_fixes (`18fd200`) | Without a roll detector, a roll shows only as a GAP above 4·A [FE1]; most of the cost and risk engine content is history under R-106. |
| 09 | `09_PINE_SCRIPT_ENGINEERING.md` | 15,627 | 2026-12-16 (yes) | PE1 | pass_with_fixes (`27eb255`) | At S11 the file has 6,184 lines (4,440 of code), against ARCH §16.5's whole-build estimate of 3,600-4,000 [PE1 B1]; R7's intrabar coverage depends on `calc_bars_count` [manual, agent 09 §7 H]. |
| 10 | `10_INDEPENDENT_AUDIT.md` | 18,116 | 2026-12-16 (yes) | RA1, RA2/2b, RA3/3L, RA4, RA5/5L | pass_with_fixes (`0930d78`, `91619ea`) | No look-ahead found. No repaint of confirmed values at six prefix cuts on CL 1h. The shown DOL depends on where history starts: opposite sides of price after a 2,000-bar later start [RA2b, RA5]. |

Where the verdicts come from:
- Agents 02-09: the `result` entries of `dev-notes/runs/wf_6c8801d0-474-journal.jsonl`.
- Agents 01 and 10: their verify pass's structured result in the run's agent transcript; the journal has no line for
  that pair yet. Their commits are `0930d78` and `91619ea`.

The verifiers' residuals that bear on this synthesis are carried into §4.11, §5 and §6, and those found missing by the
2026-12-17 completeness pass into §6.1. Word counts in this table are `LC_ALL=C wc -w` at `c41b1e1` (the same at `b79a583`); they sum to 145,405, the KB
index's figure. At `c1671a4`, when this document was written, the ten totalled 144,347 (§8 check 1); the completeness
and Phase 3c passes added header notes and fixes (§6.1, §6.2). Re-synced 2026-12-17 (§6.3).

---

## 2. What the ten agents agree on

Each row is a point that at least three deliverables state independently, with evidence they cite. None of them
contradicts ARCH.

| # | Agreement | Agents | Evidence (tag) | Level | Governing text |
|---|---|---|---|---|---|
| A1 | No directional number, no direction model and no directional weight anywhere; the forward path is flat at the last close (zero drift) | 01 FM-D10, 04 D1, 05 D10, 06 dec. 13, 07 dec. 1 | E1 0/99; E17 T1 0/160; E15 0/12; KB19 T2 0/36; E2 0/64; E16 0/59; E9 5/240 (chance) | L2 (nulls with stated power) | ARCH §0, §7.5, §9.1 |
| A2 | The reach outcome is a strict trade-through on the tick grid (high > T); equality is not a hit; a touch is a lifecycle state | 01 FM-D4, 02 D9, 03 (decisions), 05 D1 note | E3 A.0; atlas 16 R4a-T5 (an exact touch is a queue-dependent non-event on about 2.1/G of first returns) | L3 definition | ARCH §10.1 O1 |
| A3 | Every distance is in ATR14 units with a tick floor; σ₁ = 0.625 stays the fallback scale; no per-chart unit selection in v1 | 01 FM-D1, 05 D1/D9, 06 dec. 1-2 | K4-T1/T2/T18; QM1 (σ₁* 0.61-0.66 on 1m/5m/BTC, 0.71-0.83 on CME 1h); E4 R4 | L2 | MATH F-28; ARCH A-8 |
| A4 | Time of day enters only as a calibration bucket (clause (e′)) and a slot index, never as direction and not in the reach level | 01 FM-D9, 04 C10, 05 D4, 06 D2/dec. 3, 07 D11 | E15 D3.3 ("not deployable"); K6-PD-T3; E8 B.0 | L2 | ARCH A-8, §10.5 |
| A5 | "Liquidity" and "pool" name a level where resting orders are hypothesised (L4). They never imply measured depth, attraction or pull. In the NONE cell the Draw Score is a distance rank | 02 D1, 03 D6/D13, 04 D13, 10 G1/F5/D2 | RA4 §5; E3 l.528; E6 summary 4; atlas 08 §3.22 (volume as pool size null) | L2 | DOL §0, §7.1 (bans "pull/attract"); ARCH §8.4 |
| A6 | p₀ stays the NONE-cell prior; it is K3 and never printed with "%"; OE50 corrects its level per bucket; gated online Platt is only the Phase 6 challenger | 03 (decisions), 05 D2/D11, 07 dec. 8/D5, 10 D6 | QM1; E4 R4 (OE50 repaired BTC −0.93% / −1.39%); RA4 (p₀ is exact under its assumptions) | L2 | ARCH §8.2, §10.3; LEDGER C-06 |
| A7 | K4 only through the gate, per outcome and per H; "%" only through `f_fmtProb` / `f_fmtR`; DS is K2 with "(rank)" visible | 03, 05 D6/D8, 07 D1-D3 and dec. 9/12, 10 D2/D5 | QM3; ARCH §7.1-§7.3, A-16 | L1 rule | ARCH §7, §10.5 |
| A8 | School names are labels on one object with weight 0; one price region counts once; L5 vocabulary ("smart money", "institutional", "hunted", "magnet", "pull") is excluded from labels, alerts and tooltips | 01 FM-D13, 03 (decisions), 04 D3/D13 | E2; E16; atlas 00 R10/MTH-19 | L5 items stay hypotheses | ARCH §7.5; ledger rows 86-88, 120; VP-H1 lint |
| A9 | No roll detector in v1; a roll counts only as a GAP above 4·A; the user guide recommends a back-adjusted continuous chart | 01 D1/FM-D7, 08 D1 | FE1; K4-T5 | L1 | ARCH A-34; MATH F-06 |
| A10 | Order-book, queue, delta, OFI, VPIN, footprint and iceberg features are not observable from OHLCV and are excluded | 01 FM-D17, 02 (decisions) | E10 F2, B4, Q4c; ledger row 117 | not observable | spec ∞ Part XXVII; ARCH §3.1 |
| A11 | One confirmed engine block; `[1]` + `lookahead_on` on every request; no `varip`, `isrealtime`, `timenow` in logic (the delayed-feed display is the single exception) | 09 dec. 1-3, 10 (verdict) | atlas 18 F6, F11, F18; E14 P5-P6; RA2/RA3 | L1 rule, L2 cost | ARCH §15 |
| A12 | Nothing beyond the compile is TradingView-proven. S0-S11 compiled on TradingView at checkpoint 1 (COMPILE_FEEDBACK.md, sha `3f8d214d…`; 0 errors, 0 warnings, renders; commit `d310497`); later steps have not been compiled; no-repaint and runtime behaviour remain PineTS evidence until Phase 6. The release follows the user's compile, Bar Replay, live-alert and Profiler steps. (Updated 2026-12-17, §6.3: when the agents wrote, the build had never been compiled) | 09 dec. 8, 10 F1/F9, KB34 | STEP_LOG L18614; VP DEV-29; `apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md` (`d310497`) | L1 | ARCH §15 claims policy; VP §6.3 |
| A13 | The cone is an empirical tercile-conditional quantile band, OFF by default and grey. Its coverage on one chart cannot certify small deviations. Its nominal 80% is honest to within 2-3 pp of the finite-sample value | 05 D5/D11, 06 dec. 7, 07 dec. 16, 10 D7 | E1 §11.4; E17 A3; F-chk 0.8c/(c+1) = 0.77-0.78 at c = 25-33 | L2 + mathematics | MATH §A5; ARCH §9, R-106 item 8 |
| A14 | Sessions are exchange-clock templates in IANA home zones; membership by the runtime exactness test (EXACT/APPROX); never overlap, contained or midpoint rules | 01 FM-D5/D2, 09 D11, KB30 | E8 B.2 rule 4 | L3 + L2 | ARCH §3.1 row 12, R-30 |
| A15 | No machine-learning model on chart; one on-chart calibration estimator (OE50); any future frozen model follows the export, parity and prequential path | 05 D11, 07 dec. 3/10/11 | E15 D2 (A9 not passed); KB19 T2 | L2 | ARCH §8.2, §10.3 |

---

## 3. What R-106 turned into history

ARCH §20.2 R-106 records the user decision of 2026-12-16: BUY/SELL removed completely, M19 Setup, M22 Risk and M23
Signal not built, the default chart is "DOL only", path and cone OFF and grey, alerts are classes 8-15. BUILD_PLAN
steps S13-S15 are removed. R-106 governs every row below; the agents' text is kept as research and history.

| Agent | Written | Rows now history (R-106 governs) | Rows that keep their content |
|---|---|---|---|
| 01 | after R-106 | D6 (limit abstention: consumers removed), D8 (same-bar rule) | all others |
| 02 | before | Decisions: round-trip cost, CRR/CRR′ gate, CMR, THIN multiplier, O7 fills, "Shock flag CORE (permission) M09 → M23". Disagreements: D5 (cost gate), D6 (session multiplier, as an engine rule) | D1-D4, D7-D11; the Asian-hour cost fact of D6 [E12 B1] stays as a user-guide fact |
| 03 | before | The phrase "M23" in "sweep subtypes as direction: never" (the rule stands; the module is gone) | every decision and D1-D13 |
| 04 | before | D7 (M19 tags), D12 (setups as tags, marker/mirror/placebo ledgers), C6 (per-chart school rates through M23's ledgers) | all others; C6's conclusion (no per-label rate) still holds and now has no ledger carrier at all |
| 05 | R-106 note added at verify | D10 and decision D6 (O7 bias size: kept as mathematics) | all others |
| 06 | before | Decisions 6 and 8 (V check gating markers), 14 (block budget "next to marker rates"); the "blocks new markers" part of D15 | all others |
| 07 | after | Decision 2's M23 entry | all others |
| 08 | after | D2-D5, D8, D10, D11, D13 (by its own note), most of T4-T10 (costs, gate, fills, verdict, risk panel) | D1, D6, D7, D9 (as a cost fact), D12, D14, D15 |
| 09 | after | D2, D3 (resolved by R-106 itself) | all others |
| 10 | after | — | all |

Text that the build workflow owns, and that this document may not edit, still carries pre-R-106 wording, as the
verifier of KB34/37/38/39 reported:
- `apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md` places checkpoint 2 after S14;
- the `lint_apex.sh` header gives L-WORDS "on = 15".

BUILD_PLAN S16 (checkpoint 2; L-WORDS blocking at `--step 16`) governs both.

---

## 4. Disagreement register

Status codes:
- **R**: resolved by the governing text, with the agent agreeing.
- **M**: moot under R-106.
- **O-P**: open, routed to a proposal in §5.
- **O-Q**: open research question in §6.
- **O-D**: open documentation fix for the named owner.

"Governs" names the document that decides today.

### 4.1 Agent 01 · Financial market foundations

| ID | Topic | Readings | Governs | Status and resolution |
|---|---|---|---|---|
| 01-D1 | Roll handling | atlas 01 §7 and KB23 §5 J: roll handler INCLUDE-CORE / ARCH: no detector, a roll is a GAP > 4·A | ARCH A-34, MATH F-06 | R. Agent 08 D1 agrees. The residual is a disclosure (EP-17) and a precision point on ARCH's wording (EP-15) |
| 01-D2 | Session membership (definition) | atlas 01: overlap membership / E8: runtime exactness test, never overlap | ARCH §3.1 row 12 | R. E8 measured that no rule is exact off-grid and that overlap does not dominate. Agent 09 D11 agrees (atlas F22 corrected by its R10) |
| 01-D3 | Data break (definition) | atlas 01: gap ≥ max(2·tf, 30 min); KB02: ≥ 2 min in active hours / HOLE > 4 h net of scheduled breaks | ARCH R-25, R-60 | R. Short gaps are common on thin 1m series and stretch the horizon [FM1]; they do not invalidate levels. Disclosure FM-D15 (EP-17) |
| 01-D4 | Instrument descriptor | KB01: nine fields incl. quote-type inversion flag / M02 exports seven quantities | ARCH §3.1 row 02 | R. No consumer in v1 (E11 zero intermarket weight; R-106 no direction label). Revisit only if a cross-symbol feature is added |
| 01-D5 | Cash-index computed open | KB04, KB26: computed-open label INCLUDE-CORE / not built | ARCH §8.1, §17.5 ⑥ | O-Q and EP-17. RESEARCH-ONLY with a user-guide sentence (FM-D16); FM-X02 (V-13) tests it |
| 01-D6 | Limit-proximity abstention | KB02 §8, KB01 §16 / not built | R-106 | M. `ADMIN_LIMIT` stays RESEARCH-ONLY; no limit day 2023-2026 [K6-EM-T3(c)]; FM-X03 |
| 01-D7 | SPX open slope | KB26 (K4-T17) 0.71 / KB04 R10 0.743 [0.701, 0.774] without the 2026-03-16 roll day | KB04 for the number | O-D. No module depends on it; KB26's owner can cite KB04's roll-free value |
| 01-D8 | Same-bar order | atlas 16: shortest path / ARCH §12.8: stop first | R-106 | M (no ledgers) |
| 01-D9 | COT and gamma display | KB01 §17 / not built | ARCH | R |
| 01-D10 | Auction-open tag | KB02, KB04: INCLUDE-OPTIONAL in M11 / M11 is an estimate only | ARCH | R. No consumer after R-106 |
| 01-D11 | Horizon and window unit (definition) | KB02 §7-§8: clock time, not bar count, INCLUDE-CORE / H, ETA50 and windows in bars; session windows are clock windows | ARCH §8.2, §8.5 | O-Q and EP-17. FM1: on the median 1m series 22.0% of 60-bar windows run over 1.10× the clock [FM1]. The verifier calls it a design question for the architect. FM-X01 (V-13) tests whether bars are the right unit → R-117 |

### 4.2 Agent 02 · Market microstructure

| ID | Topic | Readings | Governs | Status and resolution |
|---|---|---|---|---|
| 02-D1 | Meaning of "liquidity" (definition) | DOL / spec ∞ §7: resting stops beyond a level, a "pool" (L4) / Kyle (1985): tightness, depth, resiliency | ARCH (the DOL sense for M04-M06) | O-P. Both are legitimate and name different objects. The UI must never let "pool" imply depth. Converges with 03-D6 and 10-G1 (§4.11 X4; EP-3, EP-4) → R-109 |
| 02-D2 | Intrabar delta display | atlas 02 §3.8: optional, labelled / ledger row 117 OFF; REG: not computed | ARCH/REG | R. E10 F2 weakens the atlas case further |
| 02-D3 | Post-sweep σ_eff | atlas 02 §3.15: CORE / ledger row 75: OFF pending LIQ-E11; not built | ARCH | O-Q. The bar's own range carries 68-100% of the burst [MS1]. LIQ-E11 should be range-keyed (V-14) |
| 02-D4 | Delayed-feed rule | atlas 02: `timenow > time_close + 90 s`, latched / REG DQ-07: `timenow − time ≥ Δ + 60 s` / ARCH A-2: display only | ARCH A-2; R-106 item 12 (feed subsystem, live bar only) | R for the role; O-Q for the formula. Neither threshold is measured; a gate would break history/live equivalence |
| 02-D5 | Cost gate formula | atlas 02 §3.7 / ARCH §11 CRR′ | R-106 | M |
| 02-D6 | Session cost multiplier | atlas 02: m = 2; atlas 16/17: m = 1.5 / ARCH §11.1: 1.5, CME 16:00-18:00 ET | R-106 | M for the engine. The measured 2.4-3.6× Asian-hour cost per unit of move [E12 B1] is a user-guide fact (EP-17). Agent 08 D9 agrees |
| 02-D7 | Retail impact | atlas 16, KB21 §4: "assumed negligible" / ARCH: no term | ARCH (no term) | O-D. MS2 gives 0.25-1.57× the half-spread for one lot by formula (L4). The text should say "not modelled". Atlas 16 is frozen and stays; KB21 §4 is for its owner. Agent 08 D12 agrees (X6) |
| 02-D8 | THIN role | atlas 08 and ledger row 109: CORE input to costs and alert suppression / REG: readout only | ARCH/REG | R (cost use M). P(THIN) is 0.126 in 16-18 ET against 0.024 outside on 5m [KB11 V1]. The slot-definition question is separate (X19) |
| 02-D9 | Hit definition (definition) | spec ∞: "touch the pool" / O1 strict trade-through | ARCH O1 | R (A2) |
| 02-D10 | Sweep definition (definition) | research (B10, MS1): any first trade-through of a pivot-5 pool / M06: 7b swept vs 8 rejected over the 40-candidate pool | ARCH (engine) | R. Research results on "sweeps" pool both; the residual burst, where present, is on closed-through bars [MS1b] |
| 02-D11 | The word "level" | spec evidence level / "Level 1/2" data / atlas 02 "levels 0-6" | wording | R in agent 02 ("rung"). The KB-wide label audit is still open (X13) |

### 4.3 Agent 03 · Liquidity and DOL research

| ID | Topic | Readings | Governs | Status and resolution |
|---|---|---|---|---|
| 03-D1 | Equal highs/lows (definition) | ICT, atlas 03 F05: a pair within tolerance is one cluster whichever print is higher / engine: only an inside or exact later print merges; a print beyond sweeps first | DOL §3.3 | R for the engine; O-P for the test. The two definitions differ on 39.4% of pairs [LD2]. LIQ-E3 must state the engine's definition (V-3) |
| 03-D2 | DOL-P2 estimand | DOL §14: compare the flagged set's realised rate / agent 03: that picks the larger threshold by construction; compare the realised rate at each threshold | DOL §14 until the architect rules | O-P (V-2). LD3 holds on 6 of 6 series [LD3] → R-118 (VP owner: V-2) |
| 03-D3 | Approaching law | E6: d50 = 0.33·H^0.57 / ARCH: pPrior ≥ 0.5, i.e. 0.42156·√H under p₀ | ARCH R-17 | O-Q. E6's law is better at H ≤ 20; beyond 20 it is mixed; at H = 60 both are about even odds [LD1] |
| 03-D4 | The H = 60 evidence | ARCH RT_math residual concern 5: E3 B.7 5m sides with E6 / LD1: no series' d50 interval separates the forms | ARCH (no rule depends on it) | R. LD1's point estimates split three to three; the difference is within noise on every series |
| 03-D5 | Role of the analytic prior | atlas 03 R10.5 item 7: fallback only / p₀ is the prior on every chart outside the RESEARCH cell | ARCH §8.2 | O-Q. At the p₀ 0.5 boundary the realised rate at H = 5 is 0.449-0.492 [LD1]; OE50 corrects displayed levels, not Approaching. See X3 and EP-16 |
| 03-D6 | What VP-D1 shows | VP claim 1: "the Draw Score ranks targets by how easily they are reached" / on NONE charts DS is a distance percentile, so VP-D1 tests geometry | VP (the test stays) | O-P (V-1; X4) |
| 03-D7 | Draw Score definition | atlas 03 F22: DS = 100·min(1, ER/ER*) / DOL §9: temporal percentile of the logit prior | DOL §9 | R. Agent 07 D1 agrees on the type (K2). γ is RT-4 |
| 03-D8 | Staleness | study academic_sr: stale pools reached 8-14 pp less / no stale penalty; expiry is a resource rule | ARCH C-20 | O-Q. The study figure is not hour-matched |
| 03-D9 | Lifecycle states | atlas 03 F18: 10 / DOL §5: 14 (the 10 names are aliases) | DOL §5 | R |
| 03-D10 | Merge tolerance | atlas 03 F14: Ã-based / 0.10·A at creation; region span 0.75·A | DOL §3.3, §4 | O-Q. Neither is calibrated; DOL-P1 has no VP row (V-2) |
| 03-D11 | Opposing-FVG weight | atlas 03 F23: −0.10 logit per zone, crypto ≥ 1H / readout, weight 0 | DOL §7.3 | R. E3 H4b is BTC-only; RT-3 |
| 03-D12 | Internal pivots as candidates | atlas 03 F09; spec ∞ 7.1 / not in v1 | ARCH §8.1, DOL AI-15 | R |
| 03-D13 | "Draw on liquidity" as bias (definition) | ICT: a directional expectation (daily bias, IRL → ERL) / engine: "the nearer liquidity is above/below", categorical, never a forecast | DOL §8.4 | R. The cited E3 H1b figure (49.4-53.0%) has a narrower scope than the row implies; see X1 |

### 4.4 Agent 04 · Price-action methodologies

| ID | Topic | Readings | Governs | Status and resolution |
|---|---|---|---|---|
| 04-C1 | LVN speed | E10 H3.2 FAIL (−0.9 pp [−9.1, +6.6]) / atlas 00 §3.6: +7.9 pp [+0.5, +15.8] | E10 (pre-registered) and ledger 115 | R. The atlas figure is a secondary write-up its own R10 graded weak |
| 04-C2 | IPDA premium momentum | +8.4 pp (z 2.1) under the F-34 null [I2-chk] / atlas 00 K3, atlas 05: +5 to +15 pp | KB08 I2 for the number; ARCH (names only, ledger 49) | R. Half of the +15.2 pp is a baseline artefact |
| 04-C3 | Premium/discount as a probability | location only; pos calibrated only at τ ≳ 0.4 [I1-chk; PM1] / atlas 00, atlas 04 rec. 3: geometric readout INCLUDE-CORE | ARCH (ledger 31, 32; R-80) | R. ARCH builds no premium/discount readout (no match for "premium" or "discount" in ARCH, §8 check 6), so the question is dormant |
| 04-C4 | Dealing-range choice | pivot ranges contain the close on 62-70% of bars [PM1]; ICT leg range 99% vs last pivot 69% [E7 S13] / spec ∞ §6.3 lists five | ARCH (ledger 31, protected/weak) | O-P (dormant). Any future P/D readout needs an explicit "outside the range" state (EP-20) |
| 04-C5 | Breakers | reached 5-9 pp less than random; OFF / atlas 00: a learned penalty | ARCH §10.6 | R |
| 04-C6 | Per-chart school rates beside labels | through M23's ledgers / atlas 00 MTH-14: each label shows its rate | ARCH; R-106 | M for the carrier; R for the conclusion: labels have weight 0 and show no rate |
| 04-C7 | ATR ZigZag leg engine | OPTIONAL-OFF display / atlas 04: INCLUDE-CORE | ARCH (ledger 22, C-16) | R |
| 04-C8 | Profile engine, path cost, per-chart AMT lifts | M11 estimate only; LVN speed failed / atlas 07: INCLUDE-CORE | ARCH | R |
| 04-C9 | Wyckoff layer | not built / atlas 06, atlas 00: labels and range box | ARCH (ledger 33, 120) | R |
| 04-C10 | Clock in the reach level | OFF / atlas 00 MTH-5; ledger 125 | ARCH A-8 | R (A4); RT-7 decides on fresh data (Q-08) |
| 04-C11 | Structural quality score | EXCLUDE as a score / spec ∞ §5.4 asks for one | ARCH (ledger 29) | R. Met as a set of attributes, not a composite |
| 04-C12 | Sweep-and-reclaim reversal | one descriptive positive: E2 C2 BALANCED gross +0.349 R [0.060, 0.644], n 325 / E2's own pre-registered rule fails | E2's rule; ARCH (ledger 159) | O-Q (replication, Q-17) |
| 04-C13 | Bulkowski partial rise/decline range | atlas 00 (corrected by its R10): 57-91% / KB09 §0 row 6: 74-91% | atlas 00 | O-D for KB09's owner. No decision changes. Found already done (§6.1) |
| 04-C14 | Prior value centre target | RESEARCH / atlas 00 §3.7, study CL-4: INCLUDE-OPTIONAL | ARCH (not built) | O-Q (Q-18) |
| 04-C15 | Projection fallback, leg-reach readout | not in ARCH or DOL / atlas 00 §3.7 | ARCH (not built) | O-Q (Q-18) |

### 4.5 Agent 05 · Quantitative mathematics

| ID | Topic | Readings | Governs | Status and resolution |
|---|---|---|---|---|
| 05-D1 | Bias of the analytic touch formula | E17 T2: over-predicts by +4 to +6 pp at H ≤ 20; KB15 lists the cause as open / MATH F-28 quotes E17 | MATH F-28 | O-D. These are different estimands: E17 used the training SD of one-bar changes and a non-strict touch. As shipped (σ₁ = 0.625, strict) the error at H ≤ 20 is −0.3 to −5.5 pp, and the SD scale turns it into +2.1 to +10.3 pp [QM1, QM4]. MATH F-28 "Known biases" and KB15 should carry both figures (EP-16) |
| 05-D2 | Why the race over-predicts decisions at short H | MATH F-34/EX-06: discrete observation is an untested candidate / KB15: at most a small part | MATH (formula); QM2 (explanation) | O-D. Tested: discrete monitoring moves the race by about 1 pp or less [QM2]. The shipped F-34 still leaves "neither" low by up to 6.2 pp at H = 5-20. MATH EX-06's "untested" can be updated |
| 05-D3 | Overlap accounting | VP §5: n_eff = n/H / MATH §A3, ledger 174: "deff 4-28" / MATH §A8: measured block deff | ARCH/MATH on chart; VP offline | R. Three scopes, not a contradiction. "4-28" is one-sided NQ/ES 1h at H = 20/60 [E5 S3]; two-sided pooled residuals give 1.0-20.4 [QM1]. Quote the scope with the number |
| 05-D4 | Volatility unit | KB17: GK+gap fast/slow × intraday clock INCLUDE-CORE / ATR14, no clock in the level | ARCH A-8 | R (A3, A4). Agent 05 adds that the missing clock is the L4 cause of p₀'s CME 1h bias, handled by OE50 and clause (e′) |
| 05-D5 | Conditional quantiles | KB16: quantile regression for the cone / U3 tercile empirical quantiles | MATH §A5 | R |
| 05-D6 | Interval next to a K4 number | atlas 13 §3.18: print the gate's "±5" / F-53 max(0.05, 1.96·√(deff·p(1−p)/n_b)) | ARCH §10.5 | R. F-53 equals ±5 whenever n_b/deff ≥ 385 and covers ≥ 0.933 above 150 [QM3] |
| 05-D7 | Robust standardisation | atlas 11 M1 NORM: robust z / MATH §A2: documented, not used | MATH | R |
| 05-D8 | Learner after the prior | atlas 11 rank 7, atlas 13 R8-G: gated online Platt / OE50 only; Platt is the Phase 6 challenger | ARCH §10.3, LEDGER C-06 | O-Q (Q-04; V-11). E4 R4 and R8-G disagree on whether OE50 repairs a broken base; agent 07 D12 agrees it is open (X9) |
| 05-D9 | Effective Brownian scale | atlas 11: κ 1.39-1.54 (σ₁ 0.65-0.72) / σ₁ = 0.625 (κ 1.60) | MATH F-28 | R. QM1's σ₁* is 0.61-0.66 on 1m/5m/BTC and 0.71-0.83 on CME 1h; the atlas range spans both groups |
| 05-D10 | Size of the O7 bias | MATH §A3: "small", unquantified / QM2: −tie·(1 + a/b)/2 | R-106 | M (kept as mathematics) |
| 05-D11 | Nominal cone coverage | display text "80%" / a correct Hazen band from c windows covers 0.8c/(c+1) | ARCH | R for the display (honest to within 2-3 pp). O-P for offline pooled tests, which must use the finite-c target (V-10) |
| 05-D12 | Log-loss sign | atlas 13 R8-G prints "worse" as negative / E4 R4, MATH F-50 print an improvement as negative | — | O-D. A reading hazard: "OE50 −1.00% on GC 1h" (atlas: worse) and "−0.93% on BTC" (MATH: better) mean opposite things. KB-wide rule: state changes in words, not by sign → R-116 |

### 4.6 Agent 06 · Volatility and regime research

| ID | Topic | Readings | Governs | Status and resolution |
|---|---|---|---|---|
| 06-D1 | The volatility unit (definition) | atlas 09, KB17: per-chart unit selection, clock unit INCLUDE-CORE (K1-T3c 34/36) / ATR14 distances; GK+gap OFF | ARCH (ledger 104, C-22) | O-Q. K1-T3c is post hoc; TS-V4 and VOL-X1 are the confirmatory tests (Q-09) |
| 06-D2 | The clock in the reach level | ledger C-02: CORE-provisional ≤ 1h / OFF; clause (e′) guards | ARCH A-8 (supersedes the ledger) | R (A4) |
| 06-D3 | Volatility state rule | atlas 09: z of ln(L_f/L_s) / Hys-B on π_ds / π_raw | ARCH; MATH F-18 | O-Q. RT-1 / VOL-X11 compares them |
| 06-D4 | Shock definition | atlas 09: deseasonalised robust log-TR z / raw TR ≥ 3·A[1] | ARCH; MATH F-20 | O-Q (Q-10). Which rule predicts cone under-coverage better is untested. After R-106 the shock is a reason code (RC_SHOCK in S19's Debug row) |
| 06-D5 | ER20 thresholds | ledger 93: absolute 0.46/0.36 / percentile 70/60, 30/40, dwell 5 | MATH F-21 | R (weight 0 either way) |
| 06-D6 | One volatility state or two | spec ∞ §9.1: one / cone tercile g raw, vState deseasonalised | ARCH | R, with disclosure. ρ is 0.42-0.81 on 5m; mismatched bars are 1.6-9.1% of post-warm-up bars [VR1] |
| 06-D7 | Number of states | spec ∞ §9.1: seven / four values plus continuous π, g, lvr | ARCH | R |
| 06-D8 | Market-state engine | spec ∞ §13: ten categories with confidence / M16 descriptive, no confidence | ARCH | R |
| 06-D9 | Who owns the clock | KB17: M12 computes / slot tables in M09, M10; M12 supplies `slotIdx` | ARCH §3.1, E-6 | R (naming) |
| 06-D10 | M16 inputs | ARCH §3.1 row 16 lists M10 / ARCH R-86: "M10 not in the label" | R-86 (later ruling) | O-D (EP-14): row 16 is stale → R-116 |
| 06-D11 | Q_reg age rule | ARCH §9.3: ≥ H/6 bars / MATH F-43, R-86: ⌈H/6⌉ | R-86, F-43 | R (same result on integers) |
| 06-D12 | Conditioning of the forward distribution | spec ∞ §9.3: regime, volatility, trend, momentum, session, horizon / g and H; lvr in the RESEARCH prior | ARCH | R (E9 0/38; E4 R5; A-8) |
| 06-D13 | E4's default state definition | E4 §6.1: raw percentile / π_ds on ≤ 1h | ARCH §6.3 | R (follows E4's own R10 note) |
| 06-D14 | Shock → normalisation state | KB17: L_f/L_s of deseasonalised levels / no label; lvr raw, not thresholded | ARCH | O-Q (Q-11). On CME 5m lvr is 35-77% time of day [VR1] |
| 06-D15 | What a shock does to the cone | ledger row 101: widens the cone / re-anchors, not widened | ARCH (supersedes the ledger) | R. Its "blocks new markers" clause is M |

### 4.7 Agent 07 · Forecasting and modelling

| ID | Topic | Readings | Governs | Status and resolution |
|---|---|---|---|---|
| 07-D1 | Type of the Draw Score | atlas 13 §3.1: K1 score, K2 with "%", K3 "≈62% model" / ARCH: DS is K2, no "%" on K2/K3 | ARCH §7.1, §8.4, A-16 | R (A7; agrees with 03-D7) |
| 07-D2 | What "calibrated" requires (definition) | spec §17: "calibrated empirical probability"; atlas 13: validated classes / K4 only when this chart's outcomes pass the gate | ARCH | R (stricter; consistent with the spec's "adequate independent validation data") |
| 07-D3 | Number of types | spec §17: at least four / ARCH: five (adds R) | ARCH | R |
| 07-D4 | Where research calibration holds | atlas 13: CME index and energy 5m-1h, GC 5m, EURUSD 1h, S&P daily / RESEARCH cell only EQIDX/ENERGY ≤ 15m, H = 60 | ARCH §8.2 (E3 R10.2 #2) | R |
| 07-D5 | The shipped probability map | E15 D3.1, KB19: frozen Platt per class and TF / p₀ or RESEARCH logit, OE50 ON, Platt as challenger | ARCH §8.2, §10.3 | R; O-Q for p₀'s slope of 0.58-0.80 at H = 5 [QM1] (Q-03) |
| 07-D6 | Is there an on-chart learner? | E15 D2: "no on-chart learner" / MATH F-50: OE50 is one | ARCH/MATH | O-P (EP-10): the honest product wording is "no machine-learning model; one on-chart calibration estimator" → R-110 |
| 07-D7 | Prequential monitor | KB19: ΔLL monitor INCLUDE-CORE / drift audit F-51 and the gate | ARCH | R. A ΔLL monitor becomes required only when a fitted model ships |
| 07-D8 | Retirement threshold | KB19 (proposed) / ARCH §10.5 | ARCH | R |
| 07-D9 | Path and cone colour | atlas 12, E1 §11.2: coloured by bias state / ARCH §9.1: live qualified state (C-31) | ARCH; R-106 | R. R-106 goes further: path always grey #8A8F98, no scenario colour (BUILD_PLAN S17) |
| 07-D10 | Is the flat line a forecast? (definition) | ARCH §9.1: "the zero-drift forecast and the only path that is scored" / its label: "no-drift scenario · not a forecast" | ARCH's label governs the chart | O-D. The two ARCH texts read differently. Modelling reading: it is the random-walk point forecast, whose content is "no direction". FI-8 stays open → R-116 |
| 07-D11 | Time of day in the probability level | E15 D3.3: belongs in the level, not deployable / OFF | ARCH §10.5 (e′), §7.5 | R (A4); RT-7 (Q-08) |
| 07-D12 | Does OE50 repair a broken base? | E4 R4: yes, on BTC / R8-G: OE50 cost 1.00% on roll-gapped GC 1h where gated Platt gained 5.59% | neither governs a rule (OE50 is ON) | O-Q (Q-04; V-11). MD1 Part 4 (L4): GC 1h's Platt gain exceeds what a uniform level error explains by ≥ 4.5 points |
| 07-D13 | Group scores before the decision | spec §22.2 / every directional weight 0 | ARCH §7.5, REG §10 | R (E15 ablation; E9) |
| 07-D14 | Regime-adaptive weights | spec §22.4: research them / none | ARCH | R (researched and rejected: E4 §6.2, R5) |
| 07-D15 | m = 50 in independent outcomes | MATH §A4: "worth 50 resolved outcomes" / in independent outcomes 50/deff, deff 1.3-12.5 [KB15 §7 G; MD1 Part 3] | MATH (the constant) | O-D and V-11. A clarification for MATH §A4; the deff-scaled arm is a Phase 6 test |

### 4.8 Agent 08 · Futures, execution and risk

| ID | Topic | Readings | Governs | Status and resolution |
|---|---|---|---|---|
| 08-D1 | Roll handling | KB23: roll handler INCLUDE-CORE; atlas 01: back-adjusted twin request; E12 C4 rule 8 / no detector; "Pine exposes no historical roll marker" | ARCH A-34, MATH F-06 | R for the engine (A9). The quoted ARCH sentence is true of `syminfo` but not of a back-adjusted twin request (EP-15) → R-115 |
| 08-D2 | Same-bar rule | atlas 16: shortest path / stop first | R-106 | M |
| 08-D3 | Zero-edge drag unit | E12: −CRR/(1+CRR) / −CRR | R-106 | M |
| 08-D4 | FAST and POOR | ledger C-21 / markers require OK | R-106 | M |
| 08-D5 | Structural stop | E12: last confirmed swing / nearest opposite Active pool | R-106 | M |
| 08-D6 | Event-list staleness | atlas 17: last entry older than 45 days / STALE iff every listed event is earlier than the bar's open | ARCH R-30 | R. Atlas 17 open question 8 is closed. EMPTY/STALE reads "event risk unknown" (R-106 item 12) |
| 08-D7 | Malformed event lines | E12 sketch: unknown tier read as A, bad lines skipped silently / rejected and counted | ARCH §11.3 | R (content kept after R-106) |
| 08-D8 | Break prior | atlas 16 R10 / fixed g_j per class | R-106 | M |
| 08-D9 | Thin-session multiplier | atlas 16: 1.5 incl. FX rollover; atlas 02: 2 / 1.5, CME 16:00-18:00 ET only | R-106 | M for the engine. Cost fact for the user guide (EP-17; X7) |
| 08-D10 | Breaks inside the horizon | ledger: blanket MARGINAL / survival-weighted CRR′ | R-106 | M |
| 08-D11 | CMR bands | E12 C2 / readout | R-106 | M |
| 08-D12 | Impact at retail size | atlas 16, KB21 §4: "assumed negligible" / not modelled | ARCH | O-D (= 02-D7; X6) |
| 08-D13 | Win rate and PF in the debug panel | atlas 17: INCLUDE-OPTIONAL / L-WORDS lint | ARCH §7.3, R-52 | R (EXCLUDE by lint). BUILD_PLAN S19 also requires that Debug never shows EV, Kelly, "EDGE ✓" or ledger text |
| 08-D14 | Session definitions | v2, E3, E12: fixed ET buckets / home-zone templates | ARCH (KB30 §15 D1) | R. E12's per-session costs are on its own ET buckets; quote them as such |
| 08-D15 | CL roll size | KB23 headline: −1.50 (−228 bp) / not used | — | R. A raw reopen jump that mixes the roll with a 50 h weekend move; sign only (KB23 R10) |

### 4.9 Agent 09 · Pine Script engineering

| ID | Topic | Readings | Governs | Status and resolution |
|---|---|---|---|---|
| 09-D1 | Evidence levels for platform claims | spec L1-L5 (market only) / atlas 18 E/A/D/C / OT [ran]/[doc] / agent 09's mapping | each document's own tags | R (no conflict of substance). The KB-wide label audit is open (X13) |
| 09-D2 | BUY/SELL markers in ARCH text | ARCH §0, §12-§16 budgets / the user decision | R-106 | R (resolved by R-106 itself) |
| 09-D3 | Typed `plotshape` markers | atlas 18 R9-01 / ARCH: markers are labels | ARCH | M |
| 09-D4 | HTF freshness variant | atlas 18 F11 / ARCH drops the unshifted pair | ARCH (OT R-13) | R |
| 09-D5 | Request count target | atlas 18: ≤ 5 / ARCH: 8 | ARCH | R (both far below 40) |
| 09-D6 | Global `max_bars_back` | atlas 18 F7: do not set / ARCH: 500 in `indicator()` | ARCH | O-Q (Q-21). The memory cost is unmeasured; the Profiler (P6-R1) decides |
| 09-D7 | `inCalc` window | atlas F19(b) pre-R10 / atlas R10 and ARCH: forbidden (L-LBI) | ARCH | R |
| 09-D8 | R7 coverage | ARCH §15 r7: realtime and historical agree; §16.1: `calc_bars_count` never set / the manual: without it an intrabar request gets as many intrabars as chart bars, leaving the older ≈ half of a 1H chart without intrabars | the manual governs the platform fact; ARCH governs the response | O-P (EP-9) → R-112 |
| 09-D9 | Non-standard chart guard | ARCH R-106: warning; path and cone hidden; target shown / agent 09: hide the target too | ARCH | O-P (EP-8). Not adopted here → R-111 (adopted: the DOL is hidden at output) |
| 09-D10 | v2 input count | atlas: 104 measured / ARCH §17.5: 105 | the measurement | O-D (immaterial) → R-116 |
| 09-D11 | Session overlap test | atlas F22 pre-R10 / atlas R10 and ARCH R-30 | ARCH | R (A14) |
| 09-D12 | Size estimate | ARCH §16.5: 3,600-4,000 lines / 6,184 lines at S11 [PE1 B1] | the measurement | O-D (EP-12). The token count is unknown (Q-21) → R-116 |
| 09-D13 | Non-repainting technique | concepts page: `[1]` + `lookahead_on` the only recommended method / reference manual also shows an `isrealtime` switch | ARCH (only `[1]` + `lookahead_on`; L-TIME forbids `isrealtime`) | R |
| 09-D14 | Loop bound evaluation | `arrays.md`: evaluated once / `loops.md`, v6 migration guide: each iteration | the newer pages | R. Coding rule: never mutate the bound inside the loop |
| 09-D15 | Decayed learner vs bounded rings | atlas F19 R10: λ per quantity / bounded rings with attributed T5 | ARCH (R-18, R-67, R-68) | R |

### 4.10 Agent 10 · Independent audit

| ID | Topic | Readings | Governs | Status and resolution |
|---|---|---|---|---|
| 10-G1 | Ledger claim 1 and VP §6.2 wording | "Nearer liquidity levels … are reached more often" / true as a statement about distance; the noun implies an effect E3 and E6 reject | the ledger governs wording until the architect rules | O-P (EP-4; X4) → R-109 (VP owner: the §6.2 claim row, by DEV) |
| 10-G2 | VP §6.1 AC-15 | a valid conformance test of ordering / it cannot fail for lack of a liquidity effect | VP governs Phase 6 (frozen) | O-P (V-1, a report-only arm by deviation) |
| 10-G3 | Criteria amended after results (ARCH R-31; VP DEV-50, 52, 53, 55) | disclosed and principled / post hoc | ARCH and VP | O-P (V-4: an additional report, not a change) |
| 10-G4 | VP's user checklist after R-106 | markers, stop lines and "Here / Placebo" lines in VP §0, §3.2, §6.3 / stale | VP DEV-56 | R. DEV-56 already governs; the checklist compares targets, DS, cone (if on) and status only |
| 10-G5 | "Accuracy Engine" and "Ledger hit rate [R]" in the S11 file | acceptable for a compile check / not for screenshots | BUILD_PLAN | R. S12 removes them (BUILD_PLAN S12 "Remove", §8 check 4) |
| 10-G6 | E4 §6.3's "within 1-6 pp of the truth" for p₀ | correct on the tested streams / the error grows with distance under fat-tailed bar scales [RA4] | E4 and ARCH for the numbers | O-P (V-9: report by distance bucket; X3) |
| 10-G7 | When to compile | VP §6.3 item 1: only the release candidate / one compile of the S11 file now | VP for the release; BUILD_PLAN for interim checkpoints | O-P (EP-13, a request to the user) → user (the user compiled the S11 file at checkpoint 1: 0 errors, 0 warnings, renders; COMPILE_FEEDBACK.md, `d310497`; recorded in ARCH §20.2's R-107…R-120 note) |
| 10-G8 | ARCH §23.1 R-6 and R-13 notes | "the DOL label and alerts carry the honesty words" / R-106 item 5 puts "Not a trade signal." in the tooltip only | ARCH §20.2 R-106 (the ruling) | O-P (EP-2) → R-108 |
| 10-G9 | R-68's 1e-9 relative unit identity | sound on gate files / cannot pass on small-unit files under PineTS's 10-decimal storage [RA5] | ARCH and VP | O-P (V-6) → R-119 (VP owner: V-6) |
| 10-G10 | R-106 item 5's tooltip sentence on E3 H1b | "price moved toward the nearer level about half the time (E3 H1b)" / H1b tested only prior-day extremes and the day's close | ARCH for the text; ledger for wording | O-P (EP-1; X1) → R-107 |

### 4.11 Cross-document items found by this synthesis

These are places where two deliverables, or a deliverable and a verifier residual, read the same thing differently,
or where only reading them side by side shows a gap.

| ID | Item | Documents | Resolution | Governs | Status |
|---|---|---|---|---|---|
| X1 | **Scope of E3 H1b.** Agent 03 (03-D13) cites H1b's 49.4-53.0% toward-nearest travel against a draw-as-bias reading. Agent 10 (10-G10) notes that H1b tested only prior-day extremes and the sign of the day's close. | 03, 10; E3 §A.1 | Both are right. This document read E3 §A.1 (lines 60-80): H1b's decision points are the first bar of the trading day and the 09:30 ET bar, its targets are PDH/PDL, its outcome is the sign of the day's last close minus the decision close. The general claim "no draw-as-bias for every target type" rests on E6 (0/42 sweep subtypes as direction), E2 and E16, not on H1b alone. Cite H1b with its scope everywhere. | ARCH (text), ledger (wording) | O-P (EP-1) → R-107 |
| X2 | **Real-stream evidence for the K4 gate.** Agent 07 (§G) reports that on real probes a predecessor gate form (GC5, "APEX-style") false-labelled 0.3% of checks and 2.0% of streams, and was available on 58.8% of the last 1,000 bars [atlas 13 R8-G]. Agent 10 (F6) says the false-label rate is decisive on simulation only. | 07, 10 | Reconciled: agent 07 grades R8-G exploratory, for a predecessor gate form, and calls the block-window guarantee and the hysteresis untested; agent 10's real-data series are scored against an in-sample isotonic oracle. Neither shows ARCH's equivalence-clause gate on held-out real streams. | ARCH §10.5; VP P6-P1 | O-P (EP-11, V-11) |
| X3 | **p₀'s error depends on how it is conditioned.** Agent 05: within 1.8 pp on average on 1m, 5m and BTC 1h; 5-6 pp low on CME 1h [QM1]. Agent 03: at the 0.5 boundary, realised 0.449-0.492 at H = 5 [LD1]. Agent 10: the error grows with distance under fat-tailed scales [RA4]. E4's summary: "within 1-6 pp". | 03, 05, 10; E4 | Not contradictory: an average over every-bar fixed distances, a value at one boundary and a curve by distance are different summaries of one error surface. The VP reports should split by distance and, on CME 1h, by UTC hour. | MATH F-28 (formula); E4/ARCH (numbers) | O-P (V-9, EP-16); O-Q (Q-02) |
| X4 | **Draw Score wording.** Agents 02 (D1), 03 (D6), 04 (D13) and 10 (G1, G2, F5, D1, D2) converge: DS is a distance rank in the NONE cell, and "liquidity" must not imply depth or attraction. ARCH §8.4 already defines DS as an order statistic and DOL §7.1 bans "pull/attract". What is still open is the wording of ledger claim 1, VP §6.2 and the S17 DS explanation. | 02, 03, 04, 10 | Agreement in substance (A5); wording proposals routed. | ledger (wording); ARCH §8.4 | O-P (EP-3, EP-4, V-1) → R-109 |
| X5 | **Roll.** Agents 01 (D1) and 08 (D1) agree that ARCH governs. Agent 08 adds that ARCH's sentence "Pine exposes no historical roll marker" is true of `syminfo` but not of a back-adjusted twin request. Agent 08's verifier adds that whether a data-quality text should carry "use a back-adjusted chart" is an ARCH decision. | 01, 08 | Agreement; one wording precision and one open architect question. | ARCH A-34 | O-P (EP-15) → R-115 |
| X6 | **Impact wording.** Agents 02 (D7) and 08 (D12) agree: replace "assumed negligible" with "not modelled". Atlas 16 is frozen; KB21 §4 still says "assumed negligible" (changed 2026-12-17; §6.1). | 02, 08; KB21 | The atlas stays as written; KB21's owner changes §4; the user guide says "unknown". | ARCH (no term) | O-D (EP-17) |
| X7 | **Thin-session multiplier.** Agents 02 (D6) and 08 (D9) agree on the facts. | 02, 08 | Moot for the engine; user-guide cost fact. | R-106 | M |
| X8 | **Two decision tables name a removed module as the owner of a kept rule.** Agent 02 says "Shock flag TR ≥ 3·A CORE (permission) M09 → M23"; agent 03 says "sweep subtypes as direction: never (M23)". | 02, 03; R-106 | The rules stand (the shock is a reason code; no direction from sweeps); the module is gone. | R-106 | R |
| X9 | **OE50 on a broken base.** Agents 05 (D8) and 07 (D12) both call the E4-vs-R8-G conflict open. Agent 07 adds MD1's L4 reading and a deff-scaled arm. | 05, 07 | Consistent; one Phase 6 test settles it. | ARCH (OE50 ON) | O-Q (Q-04; V-11) |
| X10 | **Equal-high definition in Phase 6.** Agent 03's LD2 shows the engine merge and the ICT lineage differ on 39.4% of pairs; VP's LIQ-E3 text does not say which one it tests. | 03; VP | LIQ-E3 must state the engine's definition, with a lineage arm if wanted. | DOL §3.3; VP | O-P (V-3) |
| X11 | **DOL-P rows missing in VP.** Agent 03 (U, and its verifier) finds that DOL-P1, P2, P4 and P5 have no VALIDATION_PLAN row. | 03; VP; DOL §14 | Add rows by deviation before results. | VP | O-P (V-2) → R-118 (VP owner: DEV-67 adds the DOL-P1, P2, P4 and P5 rows) |
| X12 | **Sweep definitions across research and engine.** Agent 02 (D10: research pools 7b and 8) and agent 03/KB07 (engine 7b/8) are consistent once the scope is stated. | 02, 03 | Quote the scope with every "sweep" result. | ARCH (engine) | R |
| X13 | **Label vocabulary.** Agent 09 maps L1-L5 onto platform claims; agent 02 renames the ladder "rung"; the verifier of KB34/37/38/39 finds that "[PR]" means "project" in some documents and "peer-reviewed" in others; the verifiers of KB07 and agent 03 note that Osler (2000) in FRBNY EPR is labelled [PR] although it is a Federal Reserve policy publication. | 02, 03, 09; KB07, KB34-39 | Each document's conventions table governs its own tags; a KB-wide label audit is still to do. Done 2026-12-17 (§6.2). | each document | O-D |
| X14 | **Pine documentation mirror.** Agent 09 and KB34 cite line numbers in a Pine v6 docs mirror held in a session scratchpad, not in the repository. | 09; KB34 | Line citations resolve today but are not durable. Either commit a pointer to a public source with the retrieval date, or cite page titles and headings. A pointer with file hashes was committed 2026-12-17 (KB34 C34-2; §6.2). | — | O-D |
| X15 | **Class 8's default after R-106.** Agent 10 (D3, F11) measured the S11 interim layer announcing a new target on 31.3-31.5 of every 100 bars. VP DEV-58 measured R-106's class 8 with rules R1 + R2 on the simulator: 0.280 fires per bar on NQ 1h and 0.197 on ES 5m, with 233 and 258 shown targets never announced. ARCH R-106 sets class 8 ON by the user's choice. | 10; ARCH R-106; VP DEV-58 | Not a disagreement between agents; the user decides at checkpoint 2. | the user (R-106) | O-P (EP-5) → user (decided `c68a897`: class 8 OFF; VP DEV-71) |
| X16 | **Volatility-only block budget.** Agent 06 decision 14 asks for the EXPANDED/shock block budget (32-35% on 5m, 45-51% on 1h at H = 60 [VR1]) to be reported next to marker rates. | 06; R-106 | No markers remain, so the report has no subject. | R-106 | M |
| X17 | **KB text with no engine consumer after R-106.** KB15 §5 and KB20 §8 (verifier residual); agent 05 §4 (break-even and tie bias); the cost, fill, risk and signal-machine parts of KB21, KB22 and KB31. These three were written before R-106 and carry no R-106 note (§8 check 3 applied to the KB; a header note was added 2026-12-17, §6.1). KB22's trade-through and hit definitions still serve O1. | KB15, KB20, KB21, KB22, KB31; agent 05 | Kept as research. A later editorial pass may shorten them or add an R-106 header note. None of them governs the engine. | R-106 | O-D |
| X18 | **Pre-R-106 wording in build-workflow files.** `COMPILE_FEEDBACK.md` says checkpoint 2 is after S14; the `lint_apex.sh` header says L-WORDS "on = 15". | KB34-39 verifier; BUILD_PLAN S16 | BUILD_PLAN S16 governs (checkpoint 2 at S16; L-WORDS blocking at `--step 16`). This workflow may not edit those files; the build workflow owns them. | BUILD_PLAN | O-D (build workflow) → R-116 (S16 tools item) |
| X19 | **RVOL slot definition.** The verifier of KB03/KB22/KB11 found that ARCH R-33 uses 30-minute home-zone slots while atlas 08 and E10 use per-bar slots, and asked that the architecture owner decide. | KB11; ARCH R-33; atlas 08; E10 | ARCH governs the engine (R-33). The research numbers in KB11 and E10 are on per-bar slots and must be quoted as such. | ARCH R-33 | O-D (architect) → R-114 (research THIN/RVOL rates are quoted as per-bar slots) |

### 4.12 Fundamental definitions stated both ways

Spec ∞ requires that a disagreement on a fundamental definition is never silent. These are the ones the ten agents
raised; every row is also in §4.1-§4.11. The architecture governs the engine in every row.

| Definition | Reading A (research or spec) | Reading B (engine) | Governs | Register rows |
|---|---|---|---|---|
| Which bars belong to a session window | overlap of `[time, time_close)` with the window (atlas 01) | runtime exactness test, EXACT/APPROX; never overlap, contained or midpoint | ARCH §3.1 row 12 | 01-D2, 09-D11 |
| What a data break is | a bar gap ≥ max(2·tf, 30 min) (atlas 01), ≥ 2 min in active hours (KB02) | HOLE = > 4 h net of scheduled breaks; GAP = open gap > 4·A | ARCH R-25, R-60 | 01-D3 |
| The unit of the horizon | clock time (KB02 §7-§8) | bars (H, ETA50, forecast windows); session windows in clock time | ARCH §8.2, §8.5 | 01-D11 |
| What a hit is | a touch (spec ∞ question) | strict trade-through by one tick (O1) | ARCH §10.1 | 02-D9 |
| What "liquidity" is | book depth, tightness, resiliency (Kyle) | a level where resting stops are hypothesised (L4) | ARCH (DOL sense) | 02-D1, X4 |
| What equal highs/lows are | a within-tolerance pair, one cluster with lineage (ICT, atlas 03 F05) | only an inside or exact later print merges | DOL §3.3 | 03-D1, X10 |
| Whether a draw is a bias | a directional expectation (ICT) | "the nearer liquidity is above/below", categorical | DOL §8.4 | 03-D13, X1 |
| The Draw Score's type | K1 score; ER-based (atlas 13, atlas 03 F22) | K2 temporal percentile of the frozen prior's logit | ARCH §7.1, §8.4; DOL §9 | 03-D7, 07-D1 |
| Number of lifecycle states | 10 (atlas 03 F18) | 14 (the 10 names are aliases) | DOL §5 | 03-D9 |
| What a sweep is | any first trade-through of a pool, whatever the close (research) | 7b swept (close beyond) vs 8 rejected (close back inside), over the 40-candidate pool | ARCH; M06 | 02-D10, X12 |
| What "calibrated" means | research-calibrated per asset class (atlas 13) | K4 only when this chart's outcomes pass the gate | ARCH §10.5 | 07-D2 |
| The volatility unit | a per-chart forward unit with an intraday clock (atlas 09, KB17) | ATR14; u = √(A·Ā) keys the prior | ARCH (ledger 104) | 05-D4, 06-D1 |
| Whether the flat path is a forecast | "the zero-drift forecast" (ARCH §9.1) | "no-drift scenario · not a forecast" (its label) | ARCH's label on the chart | 07-D10 |

---

## 5. What changes for the engine: proposals with evidence

Nothing here changes a rule. Each row names its evidence and level, the owner who can adopt it, and where it lands:
the BUILD_PLAN step, the architect (ARCH §20.2), the VP owner (a dated deviation before results), the user, or the
Phase 7 user guide. Status:
- **planned**: already in the plan; confirmed here;
- **in-scope**: fits ARCH as written and needs only card text;
- **ruling**: needs the architect;
- **user**: needs the user;
- **doc**: documentation only.

### 5.1 Already in the plan (confirmed; no change)

| ID | What | Source | Evidence | Where it lands |
|---|---|---|---|---|
| EP-18 | Remove the v2 accuracy residue ("Ledger hit rate [R]", `G_ACC`, `f_pot`, `f_expPhi`, `f_wilson`) and make L-WORDS blocking by S16 | 10 D11, G5 | RA-L, RA3; F13 | BUILD_PLAN S12 "Remove" (the v2 accuracy ledger moved there from S15) and S16 "Lint switched on: L-WORDS (blocking)". **planned** |
| EP-19 | Report alert rates per class and the shown targets never or late announced at the S16 milestone; put class 8's rate to the user | 10 D3 | VP DEV-58 | BUILD_PLAN S16 and DEV-58 ("S16 reports the measured rates"). **planned** |
| EP-21 | Keep the cone OFF by default, grey, capped where A-44 caps it | 10 D7, 07 D9 | A-44; E1 R10 (bias colour pointed the wrong way on CME 1h, MZ slope −0.90) | R-106 item 8; BUILD_PLAN S17. **planned** |

### 5.2 Proposals for the Clean view, labels and tooltips (S17, S18)

| ID | Proposal | Source | Evidence and level | Owner and route | Status |
|---|---|---|---|---|---|
| EP-1 | Narrow the R-106 tooltip sentence to what H1b tested, for example: "in a test on prior-day highs and lows, the day's close moved toward the nearer one about half the time (E3 H1b) [L4]" | 10 D1, G10; X1 | E3 §A.1 defines H1b on PDH/PDL at two decision points with the day's close as outcome (read for this document) [L1 fact about the test] | Architect: amend R-106 item 5's verbatim tooltip list, which BUILD_PLAN S17 copies, before S17 is built | ruling → R-107 (VP owner: VP-H3's quoted sentence) |
| EP-2 | Either add a short visible honesty line to the Clean DOL label (for example "not a signal"), or correct ARCH §23.1's R-6/R-13 notes to "the tooltip and alerts". Check whichever is chosen in VP-H's wording test on a phone-width screenshot | 10 D15, G8, F16 | BUILD_PLAN S17: label lines 1-3 carry no honesty words; "Not a trade signal." is in the tooltip list (read for this document) [L1]; E2 C3 | Architect (ARCH §23.1 or R-106 item 5), then S17; the screenshot goes on the user checklist | ruling → R-108 (both looks; VP owner: VP-H3 adds the label line) |
| EP-3 | Word the Draw Score explanation as a distance rank, for example "nearer than DS of every 100 leading targets on this chart over the last 500 bars". Never call it a probability, a strength or a draw | 10 D2; 02 D1; 03 decisions | ARCH §8.4 (DS is an order statistic) [L1]; RA4 §5 (pure distance rank in the NONE cell) [L2] | S17 tooltip ("the Draw Score explanation", whose text the card does not fix) | in-scope → R-109 |
| EP-6 | Treat R-69's history disclosure as a release blocker (first-bar time in the target tooltip; the Detailed history-start sentence; the formation date in alert text) and report a side-flip rate beside P6-S1 | 10 D4, F3 | On CL 1h a 2,000-bar later start left DOL differences up to 425 bars after it, including one bar with the two DOLs on opposite sides of price. On EURUSD 1h, 22 opposite-side bars, all attributed class P, with a PASS verdict. Across four pairs, 126 opposite-side bars, 119 attributed [RA2b, RA5] [L1/L2] | S17 already builds the tooltip disclosure and S18 the Detailed sentence. Release-blocker status: BUILD_PLAN §4 (definition of done) or S20. Side-flip rate: VP owner, report-only deviation | ruling (release status); V-4 for the report → R-110 (S20 release blocker; the side-flip report stays with the VP owner, V-4) |
| EP-7 | State in the cone's end-label tooltip that the cone is learned from this chart's history and differs between charts with different history lengths | 10 D7 | A-44; RA2b [L2] | S17 (the path/cone end label's tooltip) | in-scope → R-110 |
| EP-8 | Hide the DOL target with a visible notice when `chart.is_standard` is false, as the path and cone already are | 09 dec. 10, D9 | Pine manual, repainting page (agent 09 §17 D9) [L1 mechanism]; consequence on synthetic OHLC [L4] | Architect: ARCH R-106 keeps the target with a warning today. S17 (`stdChart`) if adopted | ruling (not adopted here) → R-111 (adopted) |
| EP-20 | If any premium/discount readout is ever built, give it an explicit "outside the range" state | 04 C4, D5 | PM1: pivot ranges contain the close on 62-70% of bars [L2] | ARCH builds none; dormant (ledger rows 31-32) | dormant |

### 5.3 Proposals for alerts, requests, header and hardening (S16, S20)

| ID | Proposal | Source | Evidence and level | Owner and route | Status |
|---|---|---|---|---|---|
| EP-5 | Decide class 8 "New DOL target" default ON or OFF at checkpoint 2 | 10 D3, F11; X15 | VP DEV-58: 0.280 fires per bar on NQ 1h and 0.197 on ES 5m (R1 + R2, simulator); 233 / 258 shown targets never announced [L2] | The user, at S16 (`dev-notes/HANDOFF.md` records the question). This document does not change the default | user → user: OFF (commit c68a897), recorded in ARCH §20.2's R-107…R-120 note |
| EP-9 | R7 intrabar coverage: either a const `calc_bars_count` (≥ k·N_max) on R7 only, with a written L-LBI exception, or a recorded APPROX/EXACT cause class in T5; plus an in-platform coverage probe on the user checklist | 09 dec. 9, D8 | Pine manual limitations and `request` pages (agent 09 §7 H) [L1 mechanism]; the moving boundary on a 1H chart [L4] | Architect (ARCH §15 r7, §16.1), then S20 (request ledger) and the S16b/S20 T5 tools | ruling → R-112 (VP owner: P6-S1 / V-8 `r7From` clause) |
| EP-10 | Product wording: "no machine-learning model; one on-chart calibration estimator (OE50)" | 07 D6, dec. 3 | MATH F-50 (OE50 is a Beta-Binomial posterior mean per bucket); E15 D2 [L1] | S20 header honesty statement; Phase 7 user guide | in-scope → R-110 |
| EP-11 | No K4 "%" in release wording until P6-P1 passes on simulation and a real-stream false-label rate is reported on held-out segments against an oracle fitted elsewhere. The on-chart rule (K4 only when `k4On`) is unchanged | 10 D5, F6; 07 D2; X2 | ARCH §19.2 P6-P1; atlas 13 R8-G (exploratory) [L2] | VP owner and Phase 7 (release text) | in-scope (no engine change) |
| EP-12 | Replace ARCH §16.5's size estimate with the measured size and re-count the header ledgers | 09 D12 | 6,184 lines (4,440 code) at S11 [PE1 B1] [L1] | Architect (documentation); S20 "Header" re-count | doc → R-116 |
| EP-13 | Run compile checkpoint 1 on the S11 file now and record warnings, rather than waiting for S20 | 10 D12, F1, G7 | STEP_LOG L18614; one compile is one attempt, and the ban needs three consecutive warnings [atlas 18 l.658] [L1] | The user (VP governs the release compile; BUILD_PLAN the interim checkpoints) | user → user: checkpoint 1 compiled with no errors and no warnings (COMPILE_FEEDBACK.md), recorded in ARCH §20.2's R-107…R-120 note |

### 5.4 Phase 6 additions (VP owner; dated deviations written before results)

| ID | Addition | Source | Evidence and level |
|---|---|---|---|
| V-1 | A report-only matched random-level arm in VP-D1 (DS deciles against random levels at the same ATR distance). BUILD_PLAN S19's optional Debug readout ("displayed targets vs random levels at the same distance") is a display analogue, not this test | 10 D1, G2, F5; 03 D6, U1 | RA4 §4-§5 [L2]; E3 l.528; E6 summary 4 [L3] |
| V-2 | Restate the DOL-P2 estimand as the realised rate at each threshold before the test runs; add VALIDATION_PLAN rows for DOL-P1, P2, P4 and P5 | 03 D2, U; X11 | LD3 (6 of 6) [L2] → R-118 |
| V-3 | LIQ-E3 (RT-2) states the engine's merge definition; an optional lineage arm | 03 decisions, D1; X10 | LD2 (39.4% of pairs; BEYOND 0.34-0.45) [L2] |
| V-4 | Report P6-S1 under the pre-results rule (§3.4 with DEV-3, DEV-48, DEV-49 as written) beside the amended rule, and label a pass that holds only under the amended rule. Add blind adversarial controls written without reading the attribution code. Report the side-flip rate of EP-6 | 10 D8, D4, F4, G3 | RA1: four of the nine deviations that amend P6-S1 state "Results seen: yes" [L1] → R-110 (the side-flip report) |
| V-5 | Declare 2026-12-16 the forward-holdout cut date; run VP-D2 and VP-D4 on bars after it before any wording upgrade | 10 D9 | DATA_TOUCH §1; F2, F10 [L1] |
| V-6 | Before any start-point reading on a file whose ATR14 is below about 0.05 price units, declare a unit tolerance floored at the simulator's quantum (for example \|ΔU\| ≤ max(1e-9·U, 1e-10)), or read R-68 on the SUT-R twin; leave binding pairs under the frozen form; list each plan file's median ATR14 | 10 D13, G9 | RA5; PineTS `Context.precision` (10 decimals) [L1] → R-119 |
| V-7 | Replay the EURUSD 1h later-start pairs on SUT-R with M04/M05 decision records. Before any binding P6-S1 run, the architect rules between a defect fix and an "indirect P" cause, and on a carry-over cause for DOL Price. Both cases become planted controls | 10 D14 | RA5, RA5L [L1/L2] → R-120 |
| V-8 | Every result header records `missing_timeframes`, which must be empty; `t5_eval.py` and `repaint_test.mjs` refuse, or label NOT RUN, a run with a missing timeframe or no `--lower` file where R7 needs one; plant one such run as a control | 10 D16, F17 | RA3L, RA5L [L1] |
| V-9 | Reporting splits: VP-D2 by distance bucket with d ≥ 3 ATR on its own, VP-D3 per bucket; NONE-cell probes on CME 1h by UTC hour of origin, with whether clause (e′) keeps K4 off; the shipped prior's calibration by vState and by g, RESEARCH cell and p₀ apart; cone coverage by time-of-day slot on CME 5m-1h | 10 D6; 05 D3; 06 dec. 15-16; X3 | QM1 Q8; RA4; E4 §6.2 (±4-8 pp state bias); VR1 [L2] |
| V-10 | Offline pooled cone-coverage tests use the finite-sample target 0.8c/(c+1), not 0.80 | 05 D7, D11 | F-chk: 0.769-0.776 at c = 25-33 (`20_FORECASTING/checks/cone_coverage_mechanics.out.txt`: 0.7692, 0.7765) [mathematics + L2] |
| V-11 | RT-5 gains two arms: gated online Platt (as registered) and OE50 with prior weight 50·deff. P6-P1 reports each probe stream's minimum log-loss of its CITL beside each calibrator's gain | 07 dec. 14-15; 05 D8; X2, X9 | MD1 Parts 3-4; atlas 13 R8-G [L2/L4] |
| V-12 | CRPS, Kupiec and Christoffersen tests in the offline cone evaluation (no engine change) | 07 dec. 16 | Kupiec (1995), Christoffersen (1998) as cited by KB20 [peer-reviewed] |
| V-13 | FM-X01 (O1 reach on thin 1m roots in bars and in clock-matched horizons); FM-X02 (first-bar FVG share on cash-index charts vs futures); FM-X03 (pools at the limit price on a historical limit day) | 01 §16 | FM1 [L2]; K6-PD-T4; K6-EM-T3(c) |
| V-14 | Respecify LIQ-E11 / VX-02-4 as range-keyed | 02 D3 | MS1, MS1b [L2] |
| V-15 | Every Phase 6 result header carries the build SHA-256, the harness file hashes, the PineTS and node versions and the data SHA-256; no un-gated build commit | 10 D10 | F12 [L1] |

### 5.5 Documentation-only changes (owner named)

| ID | Change | Owner | Source |
|---|---|---|---|
| EP-14 | ARCH §3.1 row 16: drop M10 from M16's inputs, as R-86 ruled | Architect | 06 D10 → R-116 |
| EP-15 | ARCH's "Pine exposes no historical roll marker": true of `syminfo`, not of a back-adjusted twin request. Decide whether a data-quality text carries "use a back-adjusted continuous chart" | Architect | 08 D1, its verifier; 01 D1 → R-115 |
| EP-16 | MATH F-28 "Known biases" and KB15 carry QM1/QM4's figures (shipped strict-touch error vs E17's SD-scale error). MATH F-32/F-35 and KB15 note that on CME 1h Approaching is about 13% stricter in distance than intended and ETA50 overstates the median time by about 1.3-1.5×. MATH EX-06's "untested" is updated with QM2 | MATH and KB15 owners | 05 D1, D2, D4; X3 |
| EP-17 | User guide (Phase 7), with nothing in the engine. The sentences: back-adjusted continuous chart (FM-D7, FE1); on thin 1m charts H counts traded bars, not minutes (FM-D15, FM1); cash-index opening gaps and FVGs are partly synthetic (FM-D16); inverted-quote and adjustment conventions (FM-D3); impact "not modelled; by formula the same order as the half-spread" (02 D7, 08 D12, MS2); Asian-hour costs 2.4-3.6× per unit of move [E12 B1] (02 D6, 08 D9) | Phase 7 writer | 01, 02, 08 |
| — | KB09 §0 row 6 cites atlas 00's corrected Bulkowski range (57-91%); KB26 cites KB04's roll-free SPX open slope | KB09, KB26 owners | 04 C13; 01 D7 |
| — | MATH §A4: "worth 50 resolved outcomes" reads "50/deff independent outcomes" | MATH owner | 07 D15 |
| — | KB-wide label audit ([PR] meaning; Osler 2000 class); a durable reference for the Pine docs mirror. Done 2026-12-17 (§6.2) | KB owners | X13, X14 |

---

## 6. What stays a research question

None of these blocks the build. Each names what would settle it. Level-5 items remain hypotheses.

| ID | Question | Why it matters | What would settle it | Source |
|---|---|---|---|---|
| Q-01 | Are hypothesised pools reached more often than arbitrary levels at the same ATR distance? | The only route to the word "liquidity" in release text (A5) | A pre-registered pools-vs-random-levels benchmark (V-1, LIQ-E3) | 03 U1, U4; 10 F5 |
| Q-02 | What causes p₀'s 5-6 pp under-prediction on CME 1h, and does it vary by hour? | Approaching and ETA50 inherit the scale | V-9's UTC-hour split; a clock-adjusted unit test (TS-V4) | 05 U1, D4; QM1 |
| Q-03 | p₀'s slope of 0.58-0.80 at H = 5 | Short-horizon K3 numbers are steep or flat in the wrong place | P6-P1 calibration slopes by H | 07 D5; QM1 |
| Q-04 | Does OE50 repair a broken base, or does a gated Platt map do better? | The choice of the one on-chart learner | RT-5 with V-11's arms | 05 D8; 07 D12; E4 R4; atlas 13 R8-G |
| Q-05 | The gate's real-stream false-label rate and its hysteresis | Whether K4 can be trusted on real charts | P6-P1 plus V-11's held-out real streams | 10 F6; 07 §G; ARCH §10.5 (A13) |
| Q-06 | Approaching law beyond H = 20 (E6 power law vs √H) | Approaching's distance threshold | A pooled test with more power than LD1 | 03 D3, D4 |
| Q-07 | Merge tolerance and equal-high weight (DOL-P1, LIQ-E3) | Pool counts and `eqCount` | V-2, V-3 | 03 D1, D10 |
| Q-08 | Does a time-of-day clock term belong in the probability level? | Session bias on CME intraday | RT-7 on fresh data (never in ranking) | 04 C10; 06 D2; 07 D11 |
| Q-09 | Clock-adjusted volatility unit vs ATR14 | Unit choice; CME 1h bias | TS-V4, VOL-X1 (K1-T3c was post hoc) | 06 D1 |
| Q-10 | Raw vs deseasonalised shock rule as a predictor of cone under-coverage | Which state should withhold or flag | KB12 U3 test | 06 D4 |
| Q-11 | A shock → normalisation state; expansion → exhaustion | Spec ∞ §13.2 states; neither has a test anywhere in the record | A TS-V7-style calibration, then a test | 06 D14, U12 |
| Q-12 | Raw tercile vs deseasonalised state as the cone key; hysteresis on g | Cone conditioning | Phase 6 outcome test (U4-U6) | 06 verifier |
| Q-13 | Staleness: are old pools reached less, hour-matched? | Expiry is a resource rule today | A hour-matched replication of academic_sr's 8-14 pp | 03 D8 |
| Q-14 | Post-sweep σ_eff, range-keyed | Cone width after sweeps | V-14 | 02 D3 |
| Q-15 | Impact at user sizes; realised slippage; BALANCED delay cost; event effects beyond FOMC/NFP; crypto spot fee tiers | User-guide cost statements | Data the project does not have (quotes, fills) | 02 U3; 08 §20 |
| Q-16 | Spread, OFI, VPIN, absorption and icebergs | Not observable from OHLCV | Quote, depth and aggressor data; VX-02-1 (same-venue klines vs taker flow) not run | 02; KB03 verifier |
| Q-17 | Sweep-and-reclaim reversal (E2 C2 +0.349 R) replication | The only descriptive positive in the setup record | A pre-registered replication | 04 C12 |
| Q-18 | Prior value centre target (CL-4); projection fallback; leg-reach readout | Candidate target types not in v1 | Pre-registered tests before any build | 04 C14, C15 |
| Q-19 | Bars vs clock on thin 1m roots; cash-index artefacts; limit days; CME crypto futures template after 24/7 trading began (2026-05-29) | Templates and units on charts the data barely covers | V-13; a post-change MBT export | 01 U2, U3, U5, U9 |
| Q-20 | Cross-provider bar and volume disagreement; whether TradingView fills quiet minutes | Within-feed normalisation is assumed, not shown | An independent feed on matched minutes; a TradingView export of a thin 1m symbol | 01 U1, U8 |
| Q-21 | TradingView-only facts: compile and IL token count, per-plan execution-time limit, `max_bars_back` memory, R7 coverage on the platform, the alert throttle | Only the platform can answer | Compile checkpoints, Profiler runs (P6-R1), the coverage probe of EP-9 | 09 U1-U2, D6; KB34 |
| Q-22 | GC 5m / BTC 15m residual in the burst analysis | MS1's residual | A re-run on the engine's pool | 02 U4 |
| Q-23 | The cause of the 0.21-0.25 delta gap between the Gaussian-bar and shuffled-bar nulls in KB10's overshoot test | A null-model choice | A shape-resampling null | KB10 §16 Q2 |
| Q-24 | Directional delayed-feed thresholds (90 s vs Δ + 60 s) | The feed subsystem's wording only | A live measurement | 02 D4 |
| Q-25 | Whether descriptor metadata (`syminfo`) matches exchange specifications; COT timing on TradingView | 𝒞, presets and wFeed | KB01 IN-X01, PT-X01 | 01 U4, U7 |

### 6.1 Completeness pass, 2026-12-17: what it changed and what stays open

A completeness critic re-read the knowledge base and the ten deliverables after this document was written. It counted
the A-K slots of every topic, searched every document for E1-E17 and K1-K8 citations, re-ran all 17 KB check scripts
(each output identical to the saved `.out.txt`; `08_ICT_AND_SMC/checks/i2_pd_horizon_rebaseline.py` needs
`--data-root` pointing at the session copy of the study data) and the four inventory scripts, and verified the flagged
external citations by generic web searches. The §4 status codes and the §8 counts are left as measured before the pass;
the tables below say what changed.

**Changed by the pass (documentation only; no number and no engine rule changed):**

| Item | Change | Where |
|---|---|---|
| X6 (02-D7, 08-D12) | Impact is "not modelled", with MS2's 0.25-1.57 × half-spread (L4); "assumed negligible" withdrawn. Atlas 16 stays frozen | KB21 §4 |
| X17, §3, §8 check 3 | An R-106 header note in the 31 documents that named M19, M22, M23 or BUY/SELL without mentioning R-106: agents 02, 03, 04, 06 and KB01-KB03, KB05-KB13, KB16-KB18, KB21-KB32. The frozen Phase 4 drafts were not edited | each header |
| 04-C13 | Already done before this document: KB09 §0 row 6 has read 57-91% since `5a4d79a` (2026-12-12). Nothing to change | KB09 |
| 01-D7 | KB04's roll-free slope 0.743 [0.701, 0.774] (n 58) now sits next to the pre-registered 0.710 | KB26 §0 row 3; §5 E |
| X13 (part) | Osler (2000) annotated: FRBNY Economic Policy Review is a Federal Reserve research publication, not an academic refereed journal. The KB-wide audit of the [PR] tag stays open | KB07 §14; agent 03 |
| Citations | 18 classics search-verified (venue, volume, pages): Wilson, Kish, Newey-West, Hansen-Hodrick, Harvey-Leybourne-Newbold, Clark-West, Efron, Künsch, Politis-Romano, Holm, Benjamini-Hochberg, Benjamini-Yekutieli, Hampel, Rousseeuw-Croux, Hosking (secondary records only), Hill, Cont, López de Prado. Andersen & Bondarenko (2014) DOI confirmed; Bouchaud, Farmer & Lillo's venue is a chapter of *Handbook of Financial Markets: Dynamics and Evolution* | KB14 §16; agent 05; agent 02; KB03 |
| KB07 §14 | Six references never cited in the body are marked as background | KB07 |
| A-K gaps | KB01 §7 (commodities) and §8 (crypto) lacked an I slot; added as pointers to KB25 §14 and KB27 §13. KB13 §9 J now says ARCH carries no "EXTENDED" descriptor | KB01; KB13 |
| KB38 | The deviation range reads DEV-1…DEV-58 | KB38 |

**Verifier residuals not carried in §4-§6 (owner in the last column):**

| # | Residual | Source | Owner |
|---|---|---|---|
| CR-1 | Volume: no time hold-out for breakout volume; ES VWAP band coverage not measured; `ta.vwap` parity and `array.median`'s na behaviour not checked in Pine | KB11 verifier | VP owner (Phase 6); Pine engineer |
| CR-2 | F-34's per-chart σ scale: PM1 needs 0.77-1.23 by chart, fitted in sample; a prequential per-chart scale is untested | agent 04 §16 item 6; its verifier | VP owner (Phase 6) |
| CR-3 | VR1 did not run 15m, so the RESEARCH cell's own timeframe is bracketed by 5m and 1h, not measured | agent 06 verifier | VP owner |
| CR-4 | Agent 05 §7 C ("blocks ≥ 4H") holds at the default W_cal; a user-set W_cal below the default was not checked because ARCH's input semantics are ambiguous | agent 05 verifier | Architect → R-113 (VP owner: P6-P1 W4's W_cal grid) |
| CR-5 | The LD checks' scan roots lie outside DATA_TOUCH's audit scope | agent 03 verifier | DATA_TOUCH (VP-0b) owner |
| CR-6 | Citations still resting on earlier verification or search summaries: Lee & Ready wording (withdrawn); Huth & Abergel's venue (citing lists only); Chordia et al. (2005) table not read; Kupiec's issue number; Diebold-Mariano's last page (253-263 vs 253-265); Kurth et al. (2026) break year and Sharpe figures; Marshall, Cahan & Cahan (2008) [unverified]; Ge & Liu (2026) authors; the arXiv and SSRN items confirmed through search results only; the Gu, Kelly & Xiu figure; Bouchaud, Farmer & Lillo's pages; Kish's 1965 publisher from library records | KB verifiers; this pass | Closed 2026-12-17 (§6.2) |
| CR-7 | `i2_pd_horizon_rebaseline.py` and other study-data checks read files kept in the session scratchpad, not in the repository; like the Pine docs mirror (X14) they reproduce only where that copy exists | this pass | Closed 2026-12-17 (§6.2) |
| CR-8 | X1 was never run at marker geometries | agent 02 verifier | None: moot under R-106 |

### 6.2 Citation and durability pass (Phase 3c), 2026-12-17

This pass closed CR-6, CR-7 and the documentation parts of X13 and X14. Sources were opened on the publisher's site
where the proxy allowed it, otherwise on arXiv, SSRN, NBER or library records; every search was generic. The §4 status
codes and the §8 counts are left as measured before §6.1.

| Item | Outcome | Where |
|---|---|---|
| CR-6 Lee & Ready (1991) | Confirmed: *J. Finance* 46(2), 733-746, doi 10.1111/j.1540-6261.1991.tb02683.x. "Remarkably accurate" is in their §IV summary, not the abstract; the quote is restored with its location, with Table I's tick-test figures (92.1% / 90.2%, 150 NYSE firms, 1988) | KB03; agent 02 |
| CR-6 Chordia, Roll & Subrahmanyam (2005) | Confirmed: *JFE* 76(2), 271-292. **Corrected**: the predictor is each stock's own lagged order imbalance (150 large NYSE stocks), not a market-wide imbalance. The 2002 market-wide paper (*JFE* 65(1), 111-130) is listed separately | KB03; KB28; KB05 |
| CR-6 Huth & Abergel (2014) | Confirmed: *J. Empirical Finance* 26, 41-58 (abstract: about 60% accuracy, no profit after the bid/ask spread) | KB28 |
| CR-6 Kupiec (1995); Diebold & Mariano (1995) | Kupiec: *J. Derivatives* 3(2), 73-84. Diebold-Mariano: *JBES* 13(3), 253-263 (the publisher's page governs; an NBER copy shows 253-265) | KB14, KB16, KB20, KB21; agents 05, 07, 08 |
| CR-6 Kurth et al. (2026) | Table 1 figures confirmed on arXiv; the break is "since approximately 2009" in the abstract and "after 2008" in the body | KB06, KB13; agent 06 |
| CR-6 Marshall, Cahan & Cahan (2008) | Confirmed: *J. Empirical Finance* 15(2), 199-210. **Corrected**: 5-minute SPDR (S&P 500 ETF) data 2002-2003, not index futures | KB06 |
| CR-6 Ge & Liu (2026) | Authors confirmed (Mingxuan Ge, Yanlong Liu), arXiv 2610.29288 | KB14; agent 05 |
| CR-6 arXiv and SSRN items | Records opened for Taylor, Mesfin, Tangirala, Barot, Mahadzva, Glattfelder & Golub. Safari & Schmidhuber is now published (*Physica A* 675, 130796) and moved to [PR]; Zhu et al. (2015) is *Physica A* 439, 75-84 | KB06, KB08, KB09, KB13; agents 04, 06 |
| CR-6 Gu, Kelly & Xiu (2020) | *RFS* 33(5), 2223-2273; the monthly out-of-sample R² range 0.33-0.40% (Table 1, NBER revision) confirmed. The S&P 500 portfolio figures were not re-read | KB19; agent 07 |
| CR-6 Bouchaud, Farmer & Lillo (2009) | Chapter 2, pp. 57-160, of the Elsevier handbook (publisher's table of contents) | KB03; agent 02 |
| CR-6 Hosking (1990); Kish (1965) | Hosking: *JRSS B* 52(1), 105-124 (publisher's page; no longer secondary records only). Kish: New York, John Wiley & Sons, from library records only | KB14; agent 05 |
| X13 | The [PR] tag means peer-reviewed in every document that uses it; KB34, KB37, KB38 and KB39 already used [PROJ] for project runs; KB11 and KB22 take KB03's definitions. Osler (2000), *Economic Policy Review* 6(2), July 2000, 53-68 (Federal Reserve Bank of New York), is relabelled with a new class **[INST]** (institutional research, not an academic refereed journal), and its 60.8% vs 56.2% (Table 8) confirmed in the full text | KB07, KB10; agents 03, 04 |
| CR-7 | `i2_pd_horizon_rebaseline.py` pins its six inputs by SHA-256 and reads them from the repository's git-ignored `apex/validation/data/raw` (rebuilt from pinned commits by `apex/validation/fetch_data.sh`) before the scratchpad. The new `i2_build_btc_1h.py` rebuilds the BTC file from the pinned Bitstamp source (same datetime and OHLC; volume differs in the last digits and is unused). Output byte-identical from all three sources; `.out.txt` unchanged. Data stay uncommitted (the CME files carry no licence). Every other KB data check reads the repository's `apex/validation/data`, most through `apexdata.py`; the `$SP/apexvenv` interpreter that some run lines name is listed package by package in DATA_CATALOG §2 | KB08 §6 G, `08_ICT_AND_SMC/checks/` |
| X14 | `34_PINE_SCRIPT_V6/checks/pine_docs_mirror_manifest.txt` and `pine_docs_mirror_check.py` record the mirror snapshot (two repositories, commits, a git blob hash per file). The mmmy mirror is still its public HEAD. The jabez repository was re-created on 2026-12-10 and its cited commit is gone; 118 of 134 files are unchanged. One cited limit changed: the later text allows 1,200 variables per scope where the KB says 1,000 (not checked on TradingView; 1,000 is stricter). Two cited ranges moved by 10-12 lines | KB34 C34-2; agent 09 |

Still open after this pass: Gurrib et al. (2022), Driessen et al. (2013) and Caporale & Plastun (2017) were not in
the CR-6 list and keep their earlier labels; Kish's publisher rests on library records; the Gu, Kelly & Xiu S&P 500
figures were not re-read. The newer mirror also documents an `aggressor_side` variable on the 1T timeframe (release
notes, November 2026); no KB document has assessed it.

### 6.3 Verifier fixes (kb-index-synthesis), 2026-12-17

A verify pass of this document and the KB index (`README.md`) found six minor findings, F1-F6. All six were real and
are fixed here. Documentation only: no test result and no engine rule changed, and no default was touched.

| Finding | Fix | Where |
|---|---|---|
| F1 | Three index word counts had moved after `b79a583` (KB15 14,047; VP 45,266; BUILD_PLAN 25,456, `LC_ALL=C wc -w` at `c41b1e1`), and the VP now runs to DEV-71 | KB index rows 15, 33, 36 and the total |
| F2 | "Never compiled" was stale: checkpoint 1 compiled S0-S11 with 0 errors and 0 warnings, and it renders (`apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md`, `d310497`, committed before `b79a583`) | §0 item 2, A12; KB index row 34 and gap 7; KB34 header, §0 row 10, Q1; KB39 §0 row 5 and the quality table |
| F3 | Rows 07-D6 (→ R-110), 09-D12 (→ R-116), 02-D1 (→ R-109) and X11 (→ R-118) carry their rulings; X15 and 10-G7 record the user's own actions (`c68a897`; COMPILE_FEEDBACK.md); §0 items 7-8 carry a dated note | §0, §4 |
| F4 | 0.8·33/34 = 0.7765, so the range is 0.769-0.776, as `20_FORECASTING/checks/cone_coverage_mechanics.out.txt` prints | V-10; agent 05 §D and D7 |
| F5 | The three word totals now carry their commits (144,347 at `c1671a4`; 145,405 at `b79a583` and `c41b1e1`); the §1 table is re-synced | Inputs, §1, §8 check 1 |
| F6 | Agent 01 cites KB08 twice, and agent 10 cites KB39 twice by path and once by its bare file name; the index's agent columns now say so | KB index |

Agents 09 ([CF cp1]) and 10 (F1) still say, in their own dated text, that the build had not been compiled. That was
true when they wrote, and it is left as their record; A12 and the KB index carry the current state.

---

## 7. What stays the same

Every agent's decisions table, read after R-106, confirms the architecture's engine as specified. No deliverable asks
for a new input to any K3/K4 number, a new directional term, a learned feature lift, an ensemble, a regime-dependent
weight, or a change to the 14-state lifecycle, the candidate set, the ranking memory (R-15 to R-23, R-62), the bounded
rings with attributed T5 (R-18, R-67, R-68), the request plan (8 calls, `[1]` + `lookahead_on`), or the R-106 budgets
(14 data-window plots + 8 `alertcondition`s = 22 of 64; transient cap 42) [agent 09 dec. 11].

---

## 8. Checks this document ran

All were run from the repository root on 2026-12-17. None reads market data.

1. **Word counts.** `wc -w apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/[01]*.md`. The ten total 144,347 at `c1671a4`, when this document was written (145,405 at `b79a583`
   and `c41b1e1`; §1).
2. **Verify verdicts.** A parse of `dev-notes/runs/wf_6c8801d0-474-journal.jsonl` for `result` entries with `items`. It
   found 14 verify items, all `pass_with_fixes`, covering agents 02-09 and the six KB writer groups. Agents 01 and 10
   came from their verify pass's structured result, with commits `0930d78` and `91619ea`.
3. **R-106 awareness.** `grep -c "R-106"` per deliverable: agents 02, 03, 04 and 06 return 0; the others return 14-43.
   (Measured before the 2026-12-17 completeness pass, which added an R-106 header note to those four; §6.1.)
4. **BUILD_PLAN.** Cards S12 and S16-S20 were read as of 2026-12-17.
   - S12's "Remove" holds the v2 accuracy ledger.
   - S16 switches L-WORDS on as blocking.
   - In S17 the label lines carry no honesty words, and the tooltip list holds "Not a trade signal." and the H1b
     sentence.
   - S19 has an optional random-level Debug readout.
5. **E3 §A.1, lines 60-80.** H1b's decision points, targets and outcome, as stated in X1.
6. **ARCH.**
   - `grep -n -i "premium\|discount\|equilibrium" apex/APEX_ARCHITECTURE.md` returns nothing, so no premium/discount
     readout is specified (04-C3, EP-20).
   - `grep -n "R-10[7-9]\|R-11[0-9]"` returns nothing, so R-106 is the latest ruling.
7. **VP DEV-58.** Read for the class 8 rates quoted in X15 and EP-5.
8. **Register counts.** A short Python parse of this file's §4.1-§4.10 rows reads the leading status code of the last
   column. It found 132 rows: R 69, R with an open part 4, M 15, O-P 15, O-Q 17, O-D 12.

---

## 9. Sources

Internal documents only. This synthesis adds no external source, and every external reference it mentions (Kyle
1985; Kupiec 1995; Christoffersen 1998; Osler 2000) is cited, and its source class labelled, in the deliverable or KB
document named next to it.
- The ten deliverables in this folder and their `checks/`.
- `apex/APEX_ARCHITECTURE.md` (§0-§23, §20.2 R-1…R-106).
- `apex/APEX_MATHEMATICS.md`, `apex/APEX_DOL_SPECIFICATION.md`.
- `36_APEX_ARCHITECTURE/BUILD_PLAN.md` and `EVIDENCE_LEDGER.md`.
- `33_VALIDATION/VALIDATION_PLAN.md` (DEV-1…DEV-58).
- `apex/research/experiments/E3_dol_hypotheses.md` §A.1.
- `dev-notes/runs/wf_6c8801d0-474-journal.jsonl`.
- `dev-notes/HANDOFF.md`.
