# 10 Independent audit: red-team review of assumptions, mathematics, signals, forecast logic, repainting and validation integrity

- **Role:** Agent 10, red-team quant reviewer (spec ∞ Part XXII §30: "Independently challenge assumptions,
  mathematics, signals, forecast logic, repainting and backtest integrity").
- **Phase:** 3b. **Date:** 2026-12-16.
- **What was audited:** `apex/APEX_ULTIMATE.pine` at the reviewed S11 build (6,184 lines, SHA-256 `3f8d214d…`, last
  changed in `abcbb79`); the architecture (`apex/APEX_ARCHITECTURE.md`, "ARCH") through ruling R-106; the evidence ledger
  (`36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md`, "ledger"); the validation plan (`33_VALIDATION/VALIDATION_PLAN.md`, "VP")
  as frozen plus its deviations DEV-1…DEV-56; the experiment reports E1-E17 (`apex/research/experiments/`); the Phase 5
  step log; and deliverables 01-09. Repository state: git HEAD `ef1f5ad` on `claude/determined-lovelace-erktyz`.
- **Status:** audit document. ARCH governs the engine and its §20.2 rulings supersede its earlier text; VP governs
  Phase 6; the ledger governs wording. This document changes no rule, no file of the build, no Phase 5 test and no
  atlas file. Its checks ran on copies (§1). Where it disagrees with a governing document it says so in §5 and names
  the reading that governs.
- **User decision R-106 (2026-12-16).** BUY/SELL is removed completely (M19, M22 and M23 are not built), the chart
  default is "DOL only", and the extras (cone, path, sessions, structure, liquidity map, imbalances, table) stay
  available but OFF by default. The marker, trade and cost tests (P6-M1, P6-M2, P6-M3, P6-B1) are out of scope
  (VP DEV-56). This audit is written against that scope. One consequence runs through it: **the DOL target is now the
  product's only default output, so its integrity carries the whole product.**

**Scope.** The audit asks six questions of the project, each in the spec's words:
1. **Assumptions.** Which load-bearing assumptions were tested, and which were adopted without a test?
2. **Mathematics.** Are the formulas right, and do they mean what the documents say they mean?
3. **Signals.** After R-106 the only "signal" is the DOL target and its alerts. Does the DOL measure what its name says?
4. **Forecast logic.** Are the priors, the calibration gate and the cone supported at the strength claimed?
5. **Repainting.** Do confirmed values stay fixed, and does the user see the same target after a reload?
6. **Validation integrity.** Can Phase 6, as frozen and amended, find a failure if there is one: leakage, look-ahead,
   multiple testing, post-hoc choices, criteria changed after results?

**How this relates to the other documents.**
- Deliverables 01-09 research the topics; this document checks them. It repeats a result only to test it.
- `39_FINAL_AUDIT/FINAL_AUDIT.md` answers spec §26 item by item and tracks each acceptance criterion's status
  (mostly PENDING before Phase 6). This document is the independent red-team review that spec Part XXII §30 asks for. It
  ranks problems by severity and names the test that would settle each. The two agree on status; where this document
  adds a finding, FINAL_AUDIT has no row for it.
- `38_FAILURE_ANALYSIS/FAILURE_ANALYSIS.md` catalogues known failure modes (E13 FM1-FM10 and others). This document
  cites them and adds measured failures from its own checks.

**This document adds:**
- thirteen findings ranked by severity, each with its evidence, its evidence level and the Phase 6 test that would settle
  it (§2);
- six checks run for this audit, with the exact commands (§1): a lint of the build, a read of every request call, a
  pre-registration integrity check (RA1), two start-point runs and a prefix run on a file no gate uses (RA2, RA2b, RA3),
  and a geometry null for the DOL (RA4);
- two new measurements:
  - **a user-visible reload effect.** On CL 1h, two charts whose histories start 1,000 bars apart showed DOL targets on
    **opposite sides of price** on the same bar. The difference lasted until 425 bars after the later start, which is
    3.5 times the 2·H = 120 bound (RA2b).
  - **a no-liquidity baseline.** With no levels at all, a price 1 ATR away is reached within 60 bars 84% of the time,
    and the engine's no-data prior reproduces that within 1 pp (RA4). In the NONE prior cell the Draw Score is exactly
    a distance rank.

**Conventions.**

| Mark | Meaning |
|---|---|
| **L1** | directly observed (a price, a file's bytes, a harness output) |
| **L2** | derived by a stated computation (ATR, a hash, a distance, a share of bars) |
| **L3** | an objectively defined event or a pre-registered test result (a touch, a sweep, a PASS under a frozen rule) |
| **L4** | a model or rule interpretation (a ranking, a calibration verdict, a severity rating, the reading of a ruling) |
| **L5** | a hypothesis, never stated as fact; marked "hypothesis" |
| **K1 / K2 / K3 / K4 / R** | the project's number types: score, rank, model estimate, calibrated probability, realised rate (ARCH §7) |
| **Critical** | blocks delivery or makes a planned release claim impossible now |
| **High** | can make the default output wrong or misleading for a user, or can void a Phase 6 conclusion |
| **Medium** | weakens evidence or wording; mitigated, but the mitigation is untested or partial |
| **Low** | hygiene, already tracked; recorded so that it is not lost |
| **[RA…]** | a check run for this audit (§1); the scripts and outputs are in `agents/checks/ra*` |
| **[E3 l.528]**, **[ARCH R-69]**, **[VP DEV-50]**, **[atlas 11 §3.22]** | a source and its anchor (line, section, ruling or entry) |

Every severity rating is an L4 judgement. Every claim about a file, a hash or a harness output is L1 or L2 and carries
its check. Claims about market behaviour carry the level of the evidence behind them.

---

## 0. Executive summary

### 0.1 What is established, at which level, and what the engine does with it

| # | Statement | Level | Evidence | What the engine does with it |
|---|---|---|---|---|
| 1 | A level nearer in ATR is reached within H bars more often than a farther one. | L2/L3, strong | E3 B.6 (Brier skill +14-17% vs climatology); E17 touch BSS 0.083-0.256 [ledger 4.1 #1] | M17 ranks targets by the prior, which is the distance order [ARCH §8.3] |
| 2 | Liquidity levels are reached **like a random price at the same distance**: within about ±2 pp beyond 1 ATR, and 2-6 pp *less* inside 1 ATR over H ≤ 5. | L3 (a replicated null) | E3 l.528 (RAND vs BASEown −0.0035…+0.0076 Brier); E6 summary 4; E6 0 of 42 real-minus-placebo tests pass | The DOL spec calls the DOL "geometry plus bookkeeping" [DOL §0 item 1] and forbids "pull/attract" [DOL §7.1]. The engine adds nothing beyond geometry. |
| 3 | When short-term volatility is high relative to its longer average, a target a fixed number of ATR away is reached less often (lvr). | L2 | E3 (−1.34 on 1h, −0.57 on 5m; OOS gain on 5m and BTC 1h; CME 1h not established) [ledger 4.1 #2] | used only in the RESEARCH cell (EQIDX/ENERGY futures, TF ≤ 15m, H = 60) [ARCH §8.2] |
| 4 | No drift forecast is detectable. | L3 (null) | E1 0/99; E17 0/160 [ledger 4.1 #5] | drift ≡ 0 everywhere; the v2 drifted PoT is dead code slated for S12 [RA-Q] |
| 5 | An 80% range of closes H bars ahead covers about 80% where tested, but under-covers on CME 5m-1h at H ≥ 40 (0.69-0.75). | R/K3, L2 | E1 U3; E17 R10.5; NQ 1h 0.736 at H = 60 [ARCH A-44, R-35] | the cone is capped PROVISIONAL there, and after R-106 it is OFF by default |
| 6 | A probability may be called calibrated only on a chart whose own gate has opened. | L4 (design) | the gate is validated on simulated streams only so far [ARCH §10.5; P6-P1 pending] | K4 "%" appears only behind the per-chart gate |
| 7 | No edge, win rate or accuracy claim is supported. | L3 (null) | E2, E15, E16 [ledger 4.2] | BUY/SELL removed (R-106); a legacy "Ledger hit rate [R]" plot is still in the S11 file and goes at S12 [RA3; BUILD_PLAN S12] |

The quantitative content that ships is small and strong. It comes down to four quantities [ledger Part 3]: distance in
ATR, lvr (RESEARCH cell only), time of day (calibration level only) and the horizon spread of the cone. Each is the
dominant effect in its experiment, and each survives any reasonable multiple-testing correction (T3). The risk in this
project is therefore not a false discovery that ships. It lies in four places:
- what was never observed: the platform;
- what could not be tested fresh: all data is used;
- what the user sees on a reload: start-point dependence;
- what the words imply: "liquidity".

### 0.2 Verdict

The project states its quantitative claims no more strongly than the evidence, with two exceptions (F5, F9). Its
controls are better than is usual for indicator work:
- a hash-frozen plan whose frozen text is still intact [RA1];
- typed numbers;
- fail-closed gates in which NOT APPLICABLE never passes [ARCH R-103];
- planted controls that must fail;
- explicit NOT RUN labels.

The audit found **no look-ahead** in the build. Every higher-timeframe value is read with `[1]` and `lookahead_on`
[RA-Q]. The audit also found **no repaint of confirmed values** at six new prefix cuts on CL 1h [RA3]. It found four
problems that matter more than any formula:

1. **The file has never been compiled on TradingView** (F1, Critical). Every "it runs" statement is a PineTS 0.13.1
   statement. The static layer is known to miss type and undeclared-identifier errors [E14 finding 5].
2. **No fresh data window exists** (F2, High). Every plan dataset was FITTED during research [DATA_TOUCH §1], so
   Phase 6 can establish conformance and harm, not generalisation [VP §0 item 6].
3. **The DOL target depends on where the chart's history starts** (F3, High). This is by design [ARCH R-67, R-69], and
   it is now the product's only output. On CL 1h the shown DOL pointed the other way between two loads on the same bar
   [RA2b].
4. **The word "liquidity" claims more than the evidence** (F5, Medium). The project's own tests show the reach effect
   is distance, not liquidity. Yet the release wording that AC-15 unlocks is "Nearer *liquidity* in ATR is reached more
   often" [VP §6.2], and AC-15 cannot fail for lack of a liquidity effect [RA4 §5].

### 0.3 Ranked findings at a glance

| # | Severity | One line | Settled by |
|---|---|---|---|
| F1 | Critical | never compiled on TradingView | VP §6.3 item 1 (user compile), AC-16; tests 53-60 |
| F2 | High | no fresh data: Phase 6 is in-sample by construction | a forward holdout (D9); VP §0 item 6 already limits wording |
| F3 | High | DOL target depends on history start; opposite-side DOL seen on CL 1h | P6-S1/AC-5 on R-95 pairs; R-69 disclosure; §6.3 reload step |
| F4 | Medium-High | P6-S1 criteria amended four times after results were seen | report P6-S1 under the pre-results rule beside the amended one (D8) |
| F5 | Medium | DOL and Draw Score measure distance; "liquidity" wording and AC-15 overclaim | VP-D1 with a matched random-level arm (D1) |
| F6 | Medium | K4 gate false-label rate decisive on simulation only | P6-P1 plus a held-out real-stream FLR (D5) |
| F7 | Medium-Low | p₀ exact for Gaussian bars, biased under fat-tailed bar scales | VP-D2 by distance bucket; VP-D3 (D6) |
| F8 | Medium-Low | cone under-covers on CME at H ≥ 40; never converges on reload in short histories | VP-D4/AC-13, P6-F1 (cone OFF by default) |
| F9 | High (wording) / Medium (product) | "no repaint" evidence is PineTS-only; commit-vs-reload is invisible offline | AC-4 + §6.3 items 2-3 (Bar Replay, alert reload) |
| F10 | Medium-Low | shipped defaults chosen after test data were seen (H = 60 on 1h, W_g = 33·H, RESEARCH boundary) | VP-D2/VP-D4 per cell; forward data (D9) |
| F11 | Medium | alerts are now the only notifications; the interim v2 alert layer is noisy and unmeasured on APEX | E13 C3 on APEX at S16 (AC-7) (D3) |
| F12 | Low-Medium | process: an ungated commit of the build; harness drift; QC flags with look-ahead | VP-0a pinned hashes (DEV-35); DEV-7 dual reporting |
| F13 | Low | v2 accuracy residue still in the S11 file ("Ledger hit rate [R]", "Accuracy Engine", `f_pot` with drift) | S12 removal; L-WORDS blocking at S16/S17 |

---

## 1. Checks run for this audit (exact commands)

All runs used a byte-identical copy of the build in a private scratch directory: `apex_copy.pine`, SHA-256
`3f8d214db6c133ee60486bc2220faf2b06830b8e3e183adcbde16910d827e931`, equal to the repository file at HEAD `ef1f5ad`. No
file of the build, the Phase 5 tests, the frozen plan or the atlas was edited. Scripts and outputs are committed under
`apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/` with the prefix `ra`.

| ID | What | Command (from the repo root unless stated) | Result | What it does not show |
|---|---|---|---|---|
| **RA-L** | Phase 5 lints on the copy, under the release schedule and under the S11 schedule | `bash apex/APEX_TESTS/phase5/lint_apex.sh --max-show 40 <copy>` and `bash apex/APEX_TESTS/phase5/lint_apex.sh --step 11 --max-show 40 <copy>` | Release schedule: L-PCT 0, L-LBI 0, L-TIME 0, L-REQ 0 (3 review items), L-BIX 0; **L-WORDS 2 FAIL** (L662 `G_ACC = "Accuracy Engine"`; L734, a tooltip containing "edge"); **L-TAG 9 FAIL** (L4422 label; alerts L5853, 5856, 5859, 5862; labels L5950, 5970; plots L6093 "DOL Price", L6097 "Swept DOL Price"); exit 1. S11 schedule: PASS, exit 0 (L-WORDS and L-TAG report-only until S15→S16/S17). This reproduces the S11 gate. | lints are heuristics [VP DEV-4]; they cannot see type errors or platform behaviour |
| **RA-Q** | A manual read of every request call and of the functions that produce their values; grep counts of realtime constructs | read `apex_copy.pine` L2443-2522 and L2666-2705; `grep -cE '<pattern>'` for `varip`, `calc_on_every_tick`, `timenow`, `barstate.isrealtime`, `barstate.islast`, `last_bar_index`, `lookahead_on` | 8 request calls. R1-R3 call `f_ctxH`/`f_ctxS`, whose producers `f_structure` (all 12 outputs `[1]`-shifted) and `f_htfFvg` (`[dir[1], top[1], bot[1], q[1], time[2]]`) shift every element; `f_ctxH`/`f_ctxS` append `time[1]`. R4-R6 and R8 read `[x[1]]` with `lookahead_on`. R7 is `request.security_lower_tf` (object form). `varip` 0; `calc_on_every_tick` 0; `timenow` and `barstate.isrealtime` only in one display-only function (L1506-1508); `barstate.islast` only in drawing and table code; `last_bar_index` only in comments. **No look-ahead found.** | a read is not a proof; the TradingView behaviour of `lookahead_on` with `[1]` is documented, not observed here |
| **RA1** | Pre-registration integrity | `python3 -I …/checks/ra1_prereg_integrity.py` | The text at `a711092` hashes to the recorded `95f9b2da…a47f3`. **The frozen text is an exact byte prefix of the current plan**, so nothing above the appendix changed. 56 deviations: 52 "Results seen: no", **4 "yes"** (DEV-50, DEV-52, DEV-53, DEV-55). 9 deviations amend P6-S1; **4 of the 9** were written after results were seen. | whether a "no" is true; it counts only what each entry states |
| **RA2** | Start-point test on CL 1h (not a gate file), strict rule | from `apex/validation/pine/`: `node repaint_test.mjs --script <copy> --data ../data/CL_1h.csv.gz --tf 60 --symbol CL --mode start --skips 1000 --tail 1000 --signals "DOL Price,Swept DOL Price,DOL Dist ATR [L2]"` | Later start at bar 1,000: "DOL Price" differs on 39 of 3,520 bars (1.11%), the last 112 bars after the later start; tail (last 1,000 bars) 100% equal. "DOL Dist ATR" converges after 265 bars at the default 1e-9 tolerance: ATR's RMA seed residue [ARCH R-68]. | a TradingView reload; R-67's typed attribution (not run here); under R-103 this pair is NOT APPLICABLE, so descriptive only |
| **RA2b** | Same, PENG-10 rule (≥ 98% over the last 1,000 bars, converge within 2·H = 120), tolerance 1e-6, nine plots, two later starts | as RA2 with `--skips 1000,2000 --min-agree 0.98 --converge-within 120 --tol 1e-6` and the signals DOL Price, Swept DOL Price, DOL Dist ATR, Target ▲/▼ price, Draw Score ▲/▼, Range q10/q90 at H | At skip 2,000, "DOL Price" differs on 62 of 2,520 bars, **the last 425 bars after the later start** (> 120). On bar 2,424 the full-history chart's DOL is 56.33, **3.53 ATR below** the close of 57.62. The later-start chart's DOL is 58.90, **3.50 ATR above** it. Draw Score converges after 1,004-1,011 bars, the warm-up-plus-ring bound of 1,013 [ARCH R-94]. **Cone q10/q90 never converge on this file:** 0-6.6% agreement, 0% in the tail; at the last bar the bounds differ by 0.27-1.51 ATR. | the cause of each disagreement (R-67 attribution not run); how often this occurs across symbols |
| **RA3** | Prefix (no-repaint) test on CL 1h, six cuts over the last 500 bars, alerts compared | from `apex/validation/pine/`: `node repaint_test.mjs --script <copy> --data ../data/CL_1h.csv.gz --tf 60 --symbol CL --mode prefix --bars 2500 --ncuts 6 --cut-span 500 --alerts` | ⟦RA3⟧ | Bar Replay; realtime ticks; commit-vs-reload (C7's blind spot [VP DEV-29]) |
| **RA4** | Geometry null: reach of a price with no liquidity at all; p₀ vs simulation; the RESEARCH curve vs p₀; monotonicity of the NONE-cell Draw Score | `python3 -I …/checks/ra4_geometry_baseline.py` (numpy, fixed seeds; exact Brownian-bridge bar extrema) | σ/ATR = 0.6271 simulated vs 0.6267 theory (the engine uses 0.625). On driftless Gaussian bars p₀ matches the simulated hit rate within +1.0 pp (d ≤ 4 ATR, H = 20, 60), and within ±1.0 pp under switching volatility. **Under fat-tailed bar scales p₀ under-predicts by up to 15.1 pp** at d = 3-4 ATR. The RESEARCH curve at lvr = 0 is within ±2.3 pp of p₀ for d ≤ 3.4 ATR. logit p₀ is strictly decreasing in d̃ for every H tested, so **the NONE-cell Draw Score is a pure distance rank.** | real-data calibration (E4 R4 reports 4.2-5.9 pp on CME 1h before learning) |

RA2/RA2b/RA3 meta: PineTS 0.13.1, node v22.23.5, CL 1h file SHA-256 `eee0ca87…`, 4,520 bars. The summary script
`ra23_repaint_cl1h.py` re-reads the harness JSON outputs, recomputes ATR14 from the data file, and prints every number
quoted above.

---

## 2. Ranked findings

Each finding states its claim, the evidence and its level, why it matters, what already mitigates it, and the Phase 6
test (or user step) that would settle it. Module names follow ARCH §1 (M01-M26).

| # | Severity | Finding | Evidence (level) | Already mitigated by | Settled by | Module |
|---|---|---|---|---|---|---|
| **F1** | **Critical** | The 6,184-line build has never been compiled on TradingView. Compile checkpoint 1 has been "still unreported" since S10; the file to paste is now the S11 file `3f8d214d…`. | STEP_LOG L16324, L17139, L18614 (L1); E14 finding 5: the validator missed an undeclared identifier and a type error (L3) | the static layer (G1-G6); PineTS runs; "NOT RUN" wording [VP §0 item 5] | **VP §6.3 item 1** (user compile, warnings recorded), AC-16; Part XXI tests 53-60 | all |
| **F2** | **High** | No plan dataset window is fresh. D1-D7 and D4b were FITTED; only D8s (synthetic) and X-SIL are descriptive. Every constant that ships was chosen on, or checked against, the data Phase 6 will use. | DATA_TOUCH §1 (L2) | VP §0 item 6 (no "new edge" claim); §2.2 replication rule; R-106 removed the marker verdicts that most needed fresh data | none inside Phase 6. A forward holdout (D9): VP-D2 and VP-D4 replicated on bars after a fixed cut date before any wording upgrade | M17, M20, M21 |
| **F3** | **High** | The shown DOL depends on where the chart's history starts. Two users with different plans (5k-40k bars), or one user on different days (the first bar moves), can see different targets [ARCH R-69]. On CL 1h: a 1,000-bar later start left DOL differences up to 112 bars after it; a 2,000-bar later start up to **425 bars**, including a bar where the two charts' DOLs sat **on opposite sides of price** (56.33 below vs 58.90 above, 3.53 vs 3.50 ATR). | RA2, RA2b (L1/L2); ARCH R-67, R-69, R-94; E13 FM5 (v2 had the same class) | by design: R-67 types the causes (W, P, U, S); disclosure owned by S17 (first-bar tooltip, Detailed note) and S16 (formation date in alert text) [R-69]; P6-S1 gates unattributed disagreements | **P6-S1 / AC-5** on R-95's binding pairs (attribution run); the R-69 disclosure as a release item; **VP §6.3 reload step** ("note the first-bar time; reload"). See D4. | M04, M06, M17, M25 |
| **F4** | **Medium-High** | P6-S1's pass rule was amended after results of the same test family had been seen. Of the 9 deviations that amend P6-S1, 4 state "Results seen: yes" (DEV-50, DEV-52, DEV-53, DEV-55). Rulings R-31 (`vState` declared history-dependent after it failed the strict clause), R-61, R-94 and R-103 changed what the S9/S10 gates read after failures on the gate files. | RA1 (L1/L2); ARCH R-31, R-61, R-94, R-102, R-103 (L1) | every change is disclosed and justified; planted controls PC-1…PC-HD8 and PC-DS1-6 must FAIL; fail-closed; R-102 struck a dataset chosen after a result | report **P6-S1 under the pre-results rule** (§3.4 + DEV-3 + DEV-48 + DEV-49 as written) **beside** the amended rule; a result that passes only under the amended rule is labelled so (D8) | M17 (tests) |
| **F5** | **Medium** | Construct validity. Liquidity levels behave like random prices at the same distance, and in the NONE cell the Draw Score is exactly a distance rank. Yet the AC-15 release wording reads "Nearer **liquidity** in ATR is reached more often; the Draw Score ranks that", and AC-15 (VP-D1, Spearman ρ > 0 by DS decile) passes for any distance-monotone ranking, random levels included. | E3 l.528, E6 summary 4 (L3); RA4 §4-§5 (L2); VP §3.5 VP-D1, §6.1 AC-15, §6.2 (L1) | DOL §0 "geometry plus bookkeeping"; DOL §7.1 bans "pull/attract"; ARCH §8.4 defines DS as an order statistic | **VP-D1 with a matched random-level arm** (report-only DEV), plus a wording check in VP-H (D1) | M17, M25, ledger |
| **F6** | **Medium** | The K4 gate's false-label rate is decisive only on simulated Gaussian/Markov-volatility streams. The real-data series are descriptive, scored against an in-sample isotonic oracle. | ARCH §19.2 P6-P1, §10.5 (L1); RT_math simulation in ARCH §10.5 (L2) | equivalence clauses (e)/(e′) replaced a fail-open form that false-labelled 72-99% of streams [ARCH §10.5]; K4 per chart only | **P6-P1** (AC-11), plus a real-stream FLR on held-out segments, scored against an oracle fitted on other segments (D5) | M21 |
| **F7** | **Medium-Low** | p₀ = 2Φ(−d̃/(0.625√H)) is the exact first-passage law for driftless Gaussian bars, and σ = ATR/1.596 is a derived constant. But ATR is a mean-range measure: when bar scales are fat-tailed, it understates the RMS scale that drives H-bar reach, and p₀ under-predicts far targets. | RA4 §1-§3 (L2, simulation); E4 R4: 4.2-5.9 pp on CME 1h, 0.9-2.5 pp on BTC before learning (L3); E15: HEUR0 (σ50 form) slope 0.71, 0/12 in range (L3) | OE50 corrects per bucket [ARCH §10.3]; "within 1-6 pp before learning" is disclosed [E4 §6.3] | **VP-D2** reported by distance bucket (≥ 3 ATR separately) and **VP-D3** (D6) | M17, M21 |
| **F8** | **Medium-Low** | The cone under-covers on CME 5m-1h at H ≥ 40 (0.69-0.75), and NQ 1h at H = 60 is 0.736. On reload it never converges while its rings are not full: on CL 1h, 0-6.6% agreement and 0% in the tail, with bounds 0.27-1.51 ATR apart at the last bar. | ARCH A-44, R-35 (L1); RA2b (L1/L2) | capped PROVISIONAL with no coverage claim; declared learned state [ARCH §15 row 12]; OFF by default after R-106 | **VP-D4 / AC-13** (W5), **P6-F1** (AC-12) | M20 |
| **F9** | **High** (wording) / **Medium** (product) | All "no repaint" evidence is PineTS evidence. C7 cannot see commit-vs-reload divergence [VP DEV-29]. Comparisons use a 1e-9 tolerance, or R-72's nine-digit forms, on a simulator whose `ta` rounding differs from TradingView. | VP DEV-29; ARCH R-72; RA2 vs RA2b ("DOL Dist ATR" converges after 265 vs 157 bars at 1e-9 vs 1e-6) (L2) | the wording rule: "no repaint" only after the Phase 6 audit with its method [ARCH §15 claims policy; APEX_DATA_LIMITATIONS N2] | **AC-4** (T3, T4, C6, T6, T7/C7) and **VP §6.3 items 2-3** (Bar Replay; alert reload) | M01, M13, M24 |
| **F10** | **Medium-Low** | Shipped defaults chosen after test data were seen: Auto H = 60 on 1h (a post-TEST override of the frozen WF-dev exclusion [E17 l.822, l.913]); the cone window W_g = 33·H (from a post-hoc analysis of a seen holdout [E1 l.395, l.425]); the RESEARCH cell boundary (chosen after the 1h-like curve under-predicted CME 1h by 6.6-10.5 pp [ARCH A-9]); the M2K window [VP DEV-9]. | MATH Part C marks "Auto H" VC with the post-TEST note and W_g "VC (post-hoc rule)" (L1) | each one is disclosed; none is a claim of skill; the cone is OFF by default | **VP-D2** per cell and **VP-D4** per H; forward data (D9) | M17, M20 |
| **F11** | **Medium** | After R-106, alerts are the only notifications. The S11 build still carries the v2 interim layer ("New DOL Target Active", "New iFVG Formed", "DOL Target Swept"), the layer behind v2's FM1 (a new target about every 8 bars; 819 repeats within 10 bars) and FM2 (iFVG storms, 2,487 runs). The S11 review recorded 1,420 alert events in 2,500 BTC 1h bars. APEX's alert classes 8-15 are not built yet (S16). | E13 FM1, FM2 (L3); STEP_LOG L18572 (L1); pine L5853-5866 (L1) | S16 rebuilds alerts as classes 8-15; AC-7 requires E13 C3 to pass | **E13 C1-C5/C8 on APEX** (AC-7) at S16, with events per 100 bars reported (D3) | M24 |
| **F12** | **Low-Medium** | Process risks: (a) a workflow sync commit (`abcbb79`) put un-gated review edits of the build into git, and the gate was re-run only afterwards (PASS); (b) concurrent sessions edited the harness [E13 R10.6 "harness drift"]; (c) the data lab's QC flags use look-ahead (whole-file filters) [VP DEV-7]. | STEP_LOG S11 review (L1); E13 R10.6 (L1); DEV-7 (L1) | DEV-35 records harness hashes; DEV-7 reports with and without the flags | **VP-0a** with pinned script and harness SHA-256 in every result (DEV-35; VP §5 item 14); DEV-7 dual runs (D10) | process |
| **F13** | **Low** | v2 accuracy residue in the S11 file: the plot "Ledger hit rate [R]" (still emitted, RA3), `G_ACC = "Accuracy Engine"` (L-WORDS), the no-caller `f_pot` with drift and cap 0.95, `f_expPhi`, `f_wilson`. | RA-L, RA-Q, RA3 (L1) | BUILD_PLAN S12 removes them; L-WORDS blocks from S16/S17 | the S12 step gate; **AC-1/AC-6** at release (D11) | M21, M25, M26 |

**Positive results (no finding):**
- The request pattern is correct [RA-Q].
- Five of seven lints are clean on the release schedule [RA-L].
- Confirmed values did not change at six new prefix cuts on CL 1h [RA3].
- The frozen plan text is intact [RA1].
- The shipped quantitative content has low multiple-testing exposure (T3).
- The K4 gate is causal per chart (it learns only from resolved outcomes on that chart) [ARCH §10.3-10.5].
- No document claims "non-repainting" without the method attached.

---

## 3. Topics

### T1 Assumptions and the evidence base

**A. Concept.** An assumption is load-bearing if the default output would change were it false. The audit listed each
assumption the shipped DOL rests on, and whether a test exists.

**B. Foundation.** Spec §1.3 orders evidence from observed prices (L1) to hypotheses (L5) and forbids presenting L5 as
fact. The ledger's minimal model (Part 3) says only four quantities carry information. Everything else has weight 0.

**C. Mechanism.** For each assumption: is there a test, was it pre-registered, did it replicate, and was it run on data
not used to choose it?

**D. Mathematics.** Not applicable beyond the per-topic formulas in T4-T6.

**E. Data.** E1-E17 on the data lab's CME futures (5m, 15m, 1h), BTC 1h and 5m, and micro contracts. The data lab's
files end in 2026 (CL 1h: 2025-06-01 to 2026-04; ATR at the last bar 1.195) [RA2b meta].

**F. Implementation.** The audit table:

| Assumption | Tested? | Pre-registered? | Replicated / OOS? | Status |
|---|---|---|---|---|
| Nearer levels in ATR are reached more often | yes (E3, E6, E17) | yes | yes, across instruments (E3 l.523: LOO AUC ≥ own in 9/12) | established, L2/L3 |
| Liquidity levels add reach beyond distance | yes (E3 RAND, E6 placebo) | yes | replicated as a **null** (E6: 0/42) | **rejected**, L3 |
| Drift is forecastable | yes (E1, E17) | yes | null 0/99, 0/160 | rejected, L3 |
| ATR14 is the right unit | yes (row 7; E3, E4, E12, E15, E17) | partly | yes | VC [MATH Part C] |
| σ₁ = 0.625 ATR per √bar | derived (Brownian range) and tested (E4 R4) | the prior was named in E4's design | 4.2-5.9 pp off on CME 1h before learning | adequate with OE50 (F7) |
| The RESEARCH curve transfers to unseen CME index/energy 5m | yes (E3 B.7 LOO ±4.3 pp) | exploratory transfer | no fresh period (F2) | K3 "research-calibrated", never K4 by itself [ARCH §8.2] |
| Auto H = 60 on 1h is acceptable | yes (E17) | **no**: a post-TEST override | no | F10 |
| The K4 gate false-labels ≤ 2% | simulation only | yes (P6-P1) | not on real streams | F6 |
| A user sees the same target after a reload | partly (T5 on two gate files) | yes (P6-S1, amended) | not on other files until RA2 | F3 |
| The script compiles on TradingView | **no** | — | — | F1 |
| Alerts are not noisy | v2 measured (E13); APEX **not** | yes (E13 C3) | — | F11 |

**G. Reliability.** The tested assumptions are well tested. The untested ones concern the platform and the user's
experience, not the statistics.

**H. Failure.** Each "no" or "partly" in the table above is a route to a user-visible failure that no statistic in
Phase 6 would catch: a compile error (F1), a different target after a reload (F3), alert floods (F11).

**I. Validation.** See §2 for the test that settles each.

**J. APEX integration.** M17 (ranking), M20 (cone), M21 (calibration), M24 (alerts), M25 (display). The audit adds no
module.

**K. Sources.** ledger Part 3, 4.1, 4.2; E1, E3, E4, E6, E15, E17; ARCH §8.2, §19.2; MATH Part C; DATA_TOUCH §1.

### T2 Data, look-ahead and leakage

**A. Concept.**
- **Look-ahead:** a bar's value uses information from a later bar.
- **Leakage:** an evaluation uses information the decision could not have had. In this project that means a
  filter, fit or choice made on the evaluation data.

**B. Foundation.** Atlas 11 §3.27 lists the protections: timestamps at decision time, causal features, purged splits.
Atlas 18 and deliverable 09 document the non-repainting HTF form: `request.security(…, expr[1], lookahead =
barmerge.lookahead_on)`.

**C. Mechanism.** Look-ahead in the indicator would come from an unshifted `lookahead_on` request, a realtime-only
construct, or a `last_bar_index` window deciding state. Leakage in validation would come from data-lab filters,
from parameter choices made on the test data, or from oracles fitted on the series they score.

**D. Mathematics.** A request `request.security(s, tf, f(x)[1], lookahead_on)` returns the value of the HTF bar that
closed before the current HTF bar opened. With `lookahead_on` and no `[1]`, it would return the current HTF bar's final
value on every chart bar inside it: future information on historical bars.

**E. Data.**
- The build reads chart OHLCV, 8 request calls (60 tuple elements) and one lower-TF array [ARCH §16.1].
- Offline evaluation reads the data lab's files. The QC flags `clean` and `drop_thin` are computed over whole files,
  so they use look-ahead [VP DEV-7; DATA_CATALOG §6 item 10].

**F. Implementation.**
- **The indicator** [RA-Q]:
  - Every element of R1-R8 is shifted: the producers return `[1]`-shifted outputs and `time[1]` or `time[2]`.
  - R7 is the lower-TF object form.
  - The only `timenow` and `barstate.isrealtime` use is a display-only staleness test (L1506-1508), as L-TIME requires.
  - `last_bar_index` appears only in comments.
  - The engine runs on confirmed bars; `barstate.islast` is used only for drawings and the table.
  - Lints L-LBI, L-TIME, L-REQ and L-BIX are clean [RA-L].
- **The evaluation:**
  - DEV-7 reports the pass-rule checks (VP-D1, VP-D4) with and without the QC filters.
  - Oracles fitted in-sample are confined to descriptive outputs. P6-P1's real-stream part is the exception that
    matters (F6).

**G. Reliability.**
- High for the indicator's causality: a read of every request, five clean lints, and RA3's identical prefixes.
- The weak point is not look-ahead but data reuse (F2).

**H. Failure.**
- A future edit that drops a `[1]` would pass the lints only if L-REQ missed it. L-REQ raised 3 review items on
  `f_ctxH`/`f_ctxS`, which needed a manual read here: the lint cannot see inside a function's return tuple.
- The QC-flag look-ahead could flatter VP-D4 coverage if the flags remove large moves. DEV-7's dual run brackets it.

**I. Validation.** AC-4 (T3 prefix, T4 reload, T6, T7/C7); AC-1 (VP-C1 lints); DEV-7 dual reporting.

**J. APEX integration.** M13 (HTF engine) and M01 (data integrity) own the request layer. No change is needed.

**K. Sources.** pine L1506-1508, L2443-2522, L2666-2705; ARCH §16.1; VP DEV-7; atlas 11 §3.27; atlas 18; deliverable
09 §T-requests [09 row 14].

### T3 Multiple testing and post-hoc selection

**A. Concept.**
- **Multiple testing:** with many tests, some pass by chance.
- **Post-hoc selection** (the "garden of forking paths"): a choice made after seeing results makes the reported
  test look stronger than it is.

**B. Foundation.** Holm (1979) controls the family-wise error; Benjamini-Hochberg (1995) controls the false discovery
rate. Both are applied in E1, E3, E6, E15 and E17 [atlas 11 §3.22]. Data snooping across thousands of technical rules is
documented in the literature the methodology matrix cites [atlas 00 matrix N8].

**C. Mechanism.** The research phase ran hundreds of tests: E1 99 drift tests, E6 42 subtype tests, E15 8 models × 12
datasets × 2 horizons, E17 136 dataset × H cells, and more. The question is whether anything that ships owes its place
to a lucky pass, or to a choice made after seeing a result.

**D. Mathematics.**
- At α = 0.05 with m independent tests, Holm's first threshold is 0.05/m.
- The shipped effects are far past any threshold. Distance alone gives AUC 0.73 (HEUR0) and the distance spline 0.76
  (HEUR2) over 12 datasets [E15 table l.584]; E3's Brier skill is +14-17%.
- Effects that did not survive (drift, level type, sweep type, expiry, MTF weights) ship with weight 0.

**E. Data.** The same files were used for exploration, choice and confirmation (F2). E8's "fresh holdout" is a
replication, not an out-of-sample test [ARCH A-30]. E11's C2 is not an independent confirmation [ARCH A-40].

**F. Implementation.** MATH Part C lists every constant with a status: 24 "VC", 6 "design", 3 "A", 3 "resource rule"
and about 20 mixed. The post-hoc ones that touch the default output are:
- Auto H = 60 on 1h, a post-TEST judgement [E17 l.822];
- W_g = 33·H, "VC (post-hoc rule)" [E1 l.425];
- the RESEARCH cell boundary [A-9];
- the d̃ clamp [0.25, 6], from E3 A.0/B.7.

None of them is a claim of skill. Each sets a level or a scale, so its risk is miscalibration, not a false discovery.

**G. Reliability.** The multiple-testing exposure of the shipped content is **low** (L4). The post-hoc exposure is
**medium-low** (F10): it moves calibration and coverage, which VP-D2 and VP-D4 measure, but on the same data (F2).

**H. Failure.** A post-hoc H = 60 on 1h could under-cover or mis-calibrate on 1h charts. The evidence: CME 1h fails
the per-dataset band rule at H ≥ 40 [A-44]; YM_1h fails at every H; CL_1h fails at H ≥ 40.

**I. Validation.** VP §5 statistical protections (Holm/BH, block bootstrap); VP-D2 and VP-D4 per cell. The decisive
fix is fresh data (D9).

**J. APEX integration.** M17 (H, prior cell), M20 (W_g). No change is proposed before fresh data exists.

**K. Sources.** atlas 11 §3.22, §3.24 (PBO), §3.25 (walk-forward); atlas 00 matrix N8; E1 l.395, l.425; E17 l.822,
l.913; ARCH A-9, A-30, A-40, A-44; MATH Part C; Holm 1979 and Benjamini-Hochberg 1995 as cited by atlas 11 §9.

### T4 The DOL construct and the Draw Score (the only remaining "signal")

**A. Concept.** "Draw on liquidity" is a practitioner hypothesis (L5): price is drawn toward resting orders. APEX's
DOL is defined operationally instead. It is the nearer eligible level in ATR, ranked by a prior reach probability.
The Draw Score (DS) is the temporal percentile of that prior's logit over the chart's last 500 bars [ARCH §8.3-8.4].

**B. Foundation.** E3 and E6 tested the hypothesis directly against random prices at the same distance, and found
**no difference** beyond ±2 pp (beyond 1 ATR), and slightly *less* reach inside 1 ATR over very short horizons
[E3 l.528; E6 summary 4]. The project accepts this: the DOL is "geometry plus bookkeeping" [DOL §0 item 1].

**C. Mechanism.** Within a side, ranking is by pPrior, which is monotone in distance, so the order is nearest first
[ARCH §8.3]. The leading side is the one with the higher pPrior, which means the nearer target. DS ranks the leading
target's logit pPrior against the ring.

**D. Mathematics.**
- **NONE cell:** pPrior = p₀(d̃, H) = 2Φ(−d̃/(0.625√H)). For fixed H, logit p₀ is strictly decreasing in d̃ on
  [0.25, 6] for H ∈ {10, 20, 30, 60, 120} [RA4 §5]. So DS_σ = percentile of −d̃ among the ring's best-target distances.
  It is **a pure distance rank** (L2), and any distance-monotone construction, random levels included, gives the same
  DS.
- **RESEARCH cell:** η adds −0.573·lvr. lvr is common to both sides on a bar, so the ranking is still by distance,
  while DS across bars also ranks the volatility ratio.
- **RA4 §4:** the RESEARCH curve at lvr = 0 is within ±2.3 pp of p₀ for d ≤ 3.4 ATR, and 3.0-7.4 pp above it for
  d = 4-6 ATR. The fitted curve is Brownian geometry plus a fat-tail lift at large distance (L2).
- **Check of ARCH's numbers:**
  - p₀(3.27, 60) = 0.499 and RES(3.40, lvr 0) = 0.500, matching the "Approaching" crossings in ARCH §8.3.
  - max p₀ = 0.9709 at H = 120, matching ARCH §8.2's 0.971.

**E. Data.** E3 (pool targets, strict trade-through within 60 bars, 12 instrument × TF cells); E6 (84,580 real first
trade-throughs vs 126,853 matched placebo events).

**F. Implementation.**
- M17 implements the rank, the leading side and the DS ring with a sorted mirror [ARCH §8.4].
- M04-M07 build the candidate set: pools, regions, lifecycle and imbalances, the "bookkeeping".
- Which levels are candidates matters for *which* price is shown, but not for how likely it is to be reached.

**G. Reliability.**
- The ranking is reliable as a **distance** ranking (L2).
- As a **liquidity** ranking it has no support beyond distance (L3 null).
- DS is a K2 rank relative to the chart's own recent history. "DS 95" means "nearer than 95% of recent leading targets",
  not "95% likely" [ARCH §8.4 meaning].

**H. Failure.**
- **Wording failure (F5).** Ledger claim 1 and the AC-15 unlock say "Nearer liquidity levels … are reached more
  often". The comparative is true of any price. The noun implies a property of liquidity that the project's own nulls
  reject. A user reading "liquidity draw" will infer an attraction.
- **Test failure (F5).** VP-D1 passes if realised reach rises with the DS decile. Random levels pass it too, so the
  test cannot detect the absence of a liquidity effect. It is a valid conformance test of "DS orders reach"; it is not
  evidence for "liquidity".
- **Misreading DS as a probability.** Mitigated by K2 typing and the "never %" rule (L-PCT clean, RA-L).

**I. Validation.** VP-D1 (AC-15) as frozen, plus a report-only matched random-level arm. Draw random prices at the
same d̃ and side on the same bars, compute their realised O1 rate by the same DS decile, and report the real-minus-random
difference with a week-block CI. Expected result (hypothesis, L5, from E3/E6): a difference within ±2 pp.

**J. APEX integration.**
- M17: no change to the engine. It already ranks by distance.
- M25 and the ledger: a wording change (D1), via the architect, since the ledger governs wording.

**K. Sources.** E3 l.503-528 (RAND), B.6, B.7; E6 l.76-131 (placebo), summary 4; DOL spec §0, §7.1; ARCH §8.2-8.4;
VP §3.5 VP-D1, §6.1 AC-15, §6.2; ledger 4.1 #1; RA4 §4-§5; atlas 03 (liquidity theory) and atlas 05 (ICT/SMC) for the
practitioner concept (L5).

### T5 Priors, calibration and the K4 gate (forecast logic, part 1)

**A. Concept.** pPrior is a K3 model estimate. OE50 learns a per-bucket level correction on the chart. K4 ("x%
calibrated on this chart") is shown only after the chart's own gate passes equivalence tests [ARCH §10.3-10.5].

**B. Foundation.**
- The reflection principle: P(max over [0, H] of a driftless Brownian path ≥ d) = 2Φ(−d/(σ√H)).
- The mean range of a Brownian bar is √(8/π)·σ ≈ 1.596σ [L2; Parkinson 1980 via atlas 09 §range estimators]. So
  σ ≈ 0.627·ATR when ATR measures the mean range, which is E4's "σ_bar = ATR/1.6" [E4 l.134].
- Discrete monitoring biases barrier crossings [Broadie, Glasserman & Kou 1997 via atlas 11 §9]. Bar highs and lows are
  built from ticks, so they are close to continuous monitoring.

**C. Mechanism.** p₀ is the NONE-cell prior. The RESEARCH cell uses E3 B.7's logit. OE50 (m = 50, 7 buckets) shifts
the displayed level. The block-window gate opens K4 only when per-cell equivalence holds.

**D. Mathematics.** [RA4 §1-§3], on 120,000 synthetic bars with exact bridge extrema:

| Bars | H | d = 0.5 | d = 1 | d = 2 | d = 3 | d = 4 (ATR) |
|---|---|---|---|---|---|---|
| Gaussian, constant σ | 60 | +0.1 pp | +0.3 | +0.8 | +1.0 | +0.8 |
| Gaussian, switching σ (0.5 ↔ 1.5 every 300 bars) | 60 | −0.4 | −0.8 | −0.9 | −0.4 | +0.4 |
| fat-tailed bar scale (abs t₃, unit mean variance) | 60 | +2.4 | +4.8 | +9.0 | +12.6 | +15.1 |
| fat-tailed bar scale | 20 | +3.2 | +6.1 | +10.9 | +14.1 | +14.7 |

(simulated hit rate minus p₀). Reading:
- p₀ is exact where its assumptions hold.
- It adapts to volatility regimes, because ATR tracks them.
- It under-predicts far targets when bar scales are fat-tailed, because ATR averages ranges while H-bar reach
  depends on the RMS scale.

Real data lie between: E4 finds 4.2-5.9 pp on CME 1h and 0.9-2.5 pp on BTC before learning. The fat-tailed case is an
illustration of direction, not a real-data estimate (L2 for the simulation, L5 for its transfer to any market).

**E. Data.**
- E4 R4 streams: 8 × CME 1h, 29 × CME 5m, 15 × BTC.
- E15 HEUR0 (the σ50 form) scored slope 0.71 and ECE 0.051 over 12 datasets; Platt recalibration (HEUR1) brought
  10/12 into range.
- P6-P1 streams are simulated.

**F. Implementation.** `f_p0` is a dedicated uncapped function (ARCH §8.2). `f_pot` (capped at 0.95, with drift) must
not be used for the prior, and has no caller in the S11 file [RA-Q]. OE50 is ON for every cell at launch.

**G. Reliability.**
- p₀: adequate as a prior, never as a displayed probability.
- OE50: reduces level error where the prior is p₀ (E4: small gain without a validated surface).
- K4: its reliability on real charts is **unknown** until P6-P1's real-stream part is decisive (F6).

**H. Failure.**
- Far targets (≥ 3 ATR) on fat-tailed instruments are under-predicted before learning (F7).
- The gate could open on a chart whose calibration is off in a thin cell. The equivalence form was introduced because
  the earlier form false-labelled 72-99% of one-tercile/one-session ±0.10 streams in simulation [ARCH §10.5].
- The simulation's Gaussian/Markov-volatility streams cannot reproduce a real chart's dependence structure (L5,
  hypothesis).

**I. Validation.**
- P6-P1 (AC-11), FLR ≤ 2% on miscalibrated simulated streams.
- Add: a real-stream FLR on held-out segments, against an oracle fitted on other segments (D5).
- VP-D2 reported by distance bucket, with ≥ 3 ATR on its own (D6); VP-D3; VP-D9 (K4 availability).

**J. APEX integration.** M17 (prior), M21 (OE50, gate). K4 stays per chart. Proposal D5: no K4 "%" in the release
wording until a real-stream FLR is reported.

**K. Sources.** ARCH §8.2, §10.3-10.5, §19.2 P6-P1, W4; E4 l.125-140, l.380-395, l.524; E15 l.223, l.584; RA4; atlas 09
(Parkinson 1980); atlas 11 §3.18 (scoring and calibration), §9 (Broadie, Glasserman & Kou 1997).

### T6 Horizon and cone logic (forecast logic, part 2)

**A. Concept.** The cone is the 10th-90th percentile of realised ATR-normalised H-bar moves, conditioned on the
volatility tercile (E1 U3). It is a range, not a direction.

**B. Foundation.** Empirical conditional quantiles cover at their nominal rate when the window holds enough
independent horizons (E1 §8.3: about 25, a post-hoc rule).

**C. Mechanism.** Per-tercile rings of W_g = 33·H realised origins; a live coverage self-check; a status of WARMUP,
PROVISIONAL or NORMAL; a cap at PROVISIONAL on CME 5m-1h at H ≥ 40 [ARCH §9; A-44].

**D. Mathematics.**
- Coverage needs n_eff ≥ 25 to report a Wilson interval.
- At H = 60, a full ring per tercile holds 1,980 origins, so about 5,940 origins plus warm-up before all three rings
  are full (L2).

**E. Data.** E1 (CME 5m/1h, BTC); E17 TEST coverage 0.77-0.85 pooled. Per dataset: 0.69-0.75 on CME 5m at H ≥ 40,
and YM_1h at every H [A-44]. NQ 1h at H = 60: 0.736, Wilson [0.616, 0.830] [R-35].

**F. Implementation.** M20 builds the rings and the status. R-106 turned the cone OFF by default.

**G. Reliability.** As a range it is honest where its coverage is shown. On reload it is **history-dependent**
(declared learned state [ARCH §15 row 12]). On CL 1h, 2,520-3,520 bars after a later start, its bounds still differed
by 0.27-1.51 ATR at the last bar, with 0% tail agreement [RA2b].

**H. Failure.**
- Under-coverage in capped cells.
- On charts with fewer than about 6,000 bars past warm-up, two users see different cones (L2 from the ring size;
  measured on CL 1h only).

**I. Validation.** VP-D4 / AC-13 (W5); P6-F1 / AC-12; P6-S1 reports the cone as history-dependent.

**J. APEX integration.** M20. No change; OFF by default is the right default (D7).

**K. Sources.** E1 l.395, l.425, l.458-460; E17 R10.5; ARCH §9, §15 row 12, A-44, R-35; RA2b.

### T7 Repainting, reload and start-point integrity

**A. Concept.** Three properties, often confused:
1. **No repaint:** a confirmed bar's value never changes when later bars arrive.
2. **Reload parity:** a fresh load shows the same values as the live chart showed.
3. **Start-point parity:** a chart whose history starts later converges to the same values.

**B. Foundation.** Pine executes once per historical bar and rolls back intrabar state in realtime. TradingView loads a
plan-dependent 5k-40k bars and moves the first bar as time passes [ARCH R-69, citing Pine docs and atlas 14 FM9].

**C. Mechanism.** APEX confirms on bar close. It reads HTF values with `[1]`. It holds state in bounded rings. Some
of that state is learned from history: the DS ring, the cone rings, the vState latch, and OE50/gate blocks.

**D. Mathematics.**
- ATR14's RMA forgets its seed as (13/14)^n. Agreement to 1e-9 needs about 280 bars, which explains RA2's 265 bars at
  1e-9 vs 157 at 1e-6 [ARCH R-68].
- The DS ring needs 513 + 500 = 1,013 bars to forget its start [ARCH R-94]; RA2b measured 1,004-1,011.
- A target that formed before the later start lives until it is traded [DOL §3.4, §5.1]. Its effect has no fixed
  bound (R-103).

**E. Data.** The S9-S11 gates used NQ 1h and ES 5m (start) and NQ 1h and GC 1h (prefix). RA2/RA2b/RA3 used CL 1h.

**F. Implementation.** [RA2b], on the default output:

| Plot | Later start +1,000 bars | Later start +2,000 bars |
|---|---|---|
| DOL Price | 39 bars differ; last 112 after the start | 62 bars differ; **last 425 after the start**; on bar 2,424 the DOLs are on opposite sides (−3.53 vs +3.50 ATR) |
| Target ▼ price | 29; last 112 | 79; last 426 |
| Target ▲ price | 37; last 44 | 21; last 35 |
| Draw Score ▲ / ▼ | 836 / 797; last 1,010 / 1,009 | 898 / 852; last 1,004 / 1,011 |
| Range q10 / q90 | never converge (tail 0%) | never converge (tail 0%) |
| Tail (last 1,000 bars), all but the cone | 100% | 100% |

[RA3]: ⟦RA3short⟧.

**G. Reliability.**
- **No repaint:** supported offline on four files (NQ 1h, GC 1h [S11 G5]; CL 1h [RA3]) (L3 under PineTS semantics).
- **Start-point parity:** holds in the tail (the latest 1,000 bars). Near a later start it fails by design for
  targets (P class) and for learned rings.
- **Reload parity in TradingView:** unobserved (F9).

**H. Failure.**
- **F3.** The default output can differ between users and between days.
  - The opposite-side case means the "nearer liquidity is above/below" statement itself flips.
  - The tail result offers limited comfort. On a 1h chart with 20,000 bars, any level formed before the first bar is
    invisible (R-69).
  - Whether a level formed before the first bar matters depends on whether it is still untraded. Some levels persist
    for weeks (R-94's NY PM low example persisted from 2026-01-21).
- **F9.** Under PineTS, "IDENTICAL" means equal at 1e-9. TradingView rounds `ta` outputs differently, and commit-vs-
  reload is invisible to C7.

**I. Validation.**
- P6-S1 (AC-5) on R-95's binding pairs (N − d ≥ 10,573), with R-67 attribution: every disagreement typed W/P/U/S,
  and unattributed disagreements within 2·H.
- AC-4 (T3 prefix 12/12, T4 reload, T6, T7/C7).
- §6.3 items 2-3 (Bar Replay; alert reload).
- R-69's disclosure as a release item (D4).

**J. APEX integration.** M04 (registry), M06 (lifecycle), M17 (ranking, DS ring), M20 (cone rings), M25 (the R-69
tooltip and Detailed note), M24 (formation date in alert text).

**K. Sources.** ARCH R-31, R-67, R-68, R-69, R-94, R-95, R-103; VP §3.2, §3.4 P6-S1, DEV-29; E13 FM5; STEP_LOG S11
review (G5); RA2, RA2b, RA3; atlas 14 FM9; atlas 18.

### T8 Validation-plan integrity

**A. Concept.** A pre-registration protects a test only if (1) its text is fixed before results, (2) changes are
logged with whether results were seen, and (3) changes made after results are reported beside the original rule.

**B. Foundation.** Atlas 11 §3.22 (α budgets) and §3.25 (walk-forward and prequential evaluation). The project's own
VP §5 protections and §4.9 failure protocol.

**C. Mechanism.**
- VP was frozen at 2026-12-04T09:18:53Z (SHA-256 `95f9b2da…a47f3`, commit_before_freeze `a711092`).
- Changes are appended as DEV entries, each with Old, New, Reason, Time and "Results seen".

**D. Mathematics.** [RA1]:
- The frozen text reproduces the hash.
- It is an exact byte prefix of today's file (66,831 of 203,181 bytes).
- 56 deviations: 4 written after results (all on P6-S1).

**E. Data.** The results seen were the S9 and S10 milestone runs on ES 5m and NQ 1h: the same files P6-S1 names.

**F. Implementation.**
- **Strong:**
  - fail-closed reading (NOT APPLICABLE never passes, R-103);
  - planted controls that must FAIL (PC-1…PC-HD8, PC-DS1-6);
  - R-102 struck a dataset chosen after a result.
- **Weak:**
  - the gate P6-S1 that Phase 6 will run is not the frozen P6-S1 (DEV-3 onward);
  - the amendments that loosened it for target attribution (DEV-50, DEV-52) and the ring class (DEV-53) were written
    after failures on the same files.
- The amendments are principled: they type causes rather than widen tolerances. But they were not blind.

**G. Reliability.** Medium-high integrity (L4). Tampering is ruled out [RA1]. Post-hoc loosening is disclosed and
bounded by controls.

**H. Failure.** If the attribution classes (W, P, U, S, ring) absorb a real defect, P6-S1 passes a broken engine. The
planted controls guard against the defect types someone thought of. They do not guard against an unanticipated one
(L5, hypothesis).

**I. Validation.** D8:
- report P6-S1 under the pre-results rule as well;
- add blind adversarial controls, written by someone who has not read the attribution rule (VP AI-V items);
- keep R-103's fail-closed reading.

**J. APEX integration.** Not an engine module: VP, `t5_eval.py`, `mk_controls.py`.

**K. Sources.** `apex/APEX_TESTS/phase6/prereg.sha256`; VP §5, §4.9, DEV-3, DEV-48…DEV-56; ARCH R-31, R-61, R-94,
R-102, R-103; RA1.

### T9 Platform: compile, budgets and the offline toolchain

**A. Concept.** Offline runs prove that the logic does what the reference does under PineTS semantics. They do not
prove that TradingView compiles and runs it within budget.

**B. Foundation.** OT §6 lists what is NOT RUN offline: compile, Bar Replay, realtime ticks, server-side alerts, plan
limits, the Profiler and visuals [VP §0 item 5]. E14 finding 5: the static validator missed an undeclared identifier
and a type error.

**C. Mechanism.** Phase 5 gates G1-G6: lints, PineTS runs, parity with Python reference twins, behavioural fixtures,
prefix and start-point tests.

**D. Mathematics.**
- Budgets [ARCH §16; VP AC-8]: 8 requests / 60 tuple elements; ≤ 64 plot counts; arrays < 100,000 elements.
- The S11 file emits 45 plots under PineTS, including PARITY exports that S20 must remove [RA3; ARCH §16 transient
  parity plots].

**E. Data.** None (platform).

**F. Implementation.** The file is 6,184 lines. The TradingView compile is the user's step [VP §6.3 item 1]. The
compile has a ban risk: 3 warnings in a row trigger a 1-hour ban [ARCH R-10].

**G. Reliability.** Unknown until compiled (F1).

**H. Failure.** A compile error late in the build would force changes after Phase 6 evidence was gathered on a file
that does not compile. That would void parity claims for the changed lines.

**I. Validation.** §6.3 item 1 now on the S11 file; AC-16; Part XXI tests 53-60; P6-R1 (Profiler).

**J. APEX integration.** All modules. D12: compile now, not at S20.

**K. Sources.** VP §0 item 5, §6.3; E14; ARCH §16, R-10; STEP_LOG L16324, L17139, L18614; deliverable 09.

### T10 Alerts and the residual signal layer after R-106

**A. Concept.** With markers removed, alerts are the only push channel. An alert stream that re-announces targets or
fires in storms trains users to ignore it.

**B. Foundation.** E13 C3:
- (a) no (type, id) fires twice on one bar;
- (b) no level alert repeats within 10 bars;
- (c) no (type, id) fires on 4 or more of 5 consecutive bars.

**C. Mechanism.** S11 still carries the v2 interim layer. "New DOL Target Active" fires on each new announced target,
"New iFVG Formed" on each inversion, and "DOL Target Swept" on each trade-through, all once per bar close. An opt-in
provisional sweep alert fires intrabar (OFF by default) [pine L5853-5866]. S16 replaces the layer with classes 8-15
[ARCH R-106].

**D. Mathematics.** v2 announced a new target about every 8 bars (12.2 per 100 bars) [E13 FM1]. The S11 review counted
1,420 alert events in 2,500 BTC 1h bars on this interim layer (57 per 100 bars, all types together) [STEP_LOG L18572].

**E. Data.** E13's 50 synthetic scenarios (VC on v2 only); the S11 BTC 1h run.

**F. Implementation.** `alert.freq_once_per_bar_close` on confirmed events; `alertcondition` mirrors for three classes.

**G. Reliability.** Confirmed-bar alerts do not repaint. Their volume is unmeasured on APEX's final classes.

**H. Failure.** FM1 (target ping-pong) is structurally possible whenever the leading side flips between two near-equal
distances. RA2b's opposite-side case (3.53 vs 3.50 ATR) shows how close such ties can be (L2). Hysteresis (2 confirmed
bars in BALANCED) damps it [ARCH §8.3].

**I. Validation.** AC-7: E13 C1-C5 and C8 pass on every applicable scenario, on APEX. Report events per 100 bars by
class on D1-D4 (D3).

**J. APEX integration.** M24 (alerts), M17 (display stability).

**K. Sources.** E13 l.61-65, l.175, l.399-453; pine L5845-5866; STEP_LOG L18572; ARCH §8.3, R-85, R-106.

### T11 Process and reproducibility

**A. Concept.** A result is reproducible if the script, the harness and the data that produced it are pinned.

**B. Foundation.** VP §5 item 14 and DEV-35: VP-0a records harness hashes. R-72: comparisons at nine digits. DEV-7:
QC-flag dual runs.

**C. Mechanism.** Many concurrent sessions edit documents, harness and tools. Step gates run per build step.

**D. Mathematics.** None.

**E. Data.** The STEP_LOG S11 review records that a workflow sync commit (`abcbb79`) put un-gated review edits of the
build into git. The gate was re-run afterwards and passed. E13 R10.6 lists "harness drift" among its open items.

**F. Implementation.** Every RA run in this audit records the script and data SHA-256 and the PineTS and node versions
(RA2/RA3 meta).

**G. Reliability.** Adequate, provided Phase 6 pins hashes in every result.

**H. Failure.** A harness edit between two Phase 6 runs could change a verdict without any change to the build.

**I. Validation.** VP-0a/DEV-35 in every result header (D10).

**J. APEX integration.** Process only.

**K. Sources.** VP §5, DEV-7, DEV-35; ARCH R-72; E13 R10.6; STEP_LOG S11 review.

---

## 4. Decisions for APEX

Each item is a recommendation to the owner of the named document. None is applied here.

| # | Decision | Module / owner | Evidence |
|---|---|---|---|
| **D1** | Change ledger claim 1 and the VP §6.2 unlock to wording that names distance, not liquidity. For example: "Levels nearer in ATR are reached more often within H bars, as any price at that distance would be; the Draw Score ranks targets by that distance." Add a report-only **matched random-level arm** to VP-D1 as a deviation. | ledger, VP (architect); M25 tooltips | E3 l.528; E6 summary 4; RA4 §5; F5 |
| **D2** | Keep DS typed K2 and explained as "nearer than DS of every 100 leading targets on this chart over the last 500 bars". Never call it a probability, a strength or a draw. | M17, M25 | ARCH §8.4; RA4 §5 |
| **D3** | Before release, run E13 C1-C5/C8 on APEX's S16 alert classes. Report alert events per 100 bars by class on D1-D4 and on one non-gate file. | M24; S16 gate; AC-7 | E13 FM1, FM2; STEP_LOG L18572; F11 |
| **D4** | Make R-69's disclosure (first-bar time in the target tooltip; the Detailed note; the formation date in alert text) a **release blocker**, because the DOL is the only default output. Add to the user guide the measured convergence figures per TF (as RA2b, on each D-file). | M25, M24; S16, S17, S20 | ARCH R-69; RA2b; F3 |
| **D5** | No K4 "%" in release wording until P6-P1 passes on simulation **and** a real-stream false-label rate is reported on held-out segments, against an oracle fitted elsewhere. | M21; VP P6-P1 | ARCH §19.2 P6-P1, W4; F6 |
| **D6** | Keep p₀ as the NONE prior, since it is exact under its assumptions [RA4]. Report VP-D2 by distance bucket, with d ≥ 3 ATR on its own, and VP-D3 per bucket. Keep OE50 ON. | M17, M21 | RA4 §3; E4 R4; F7 |
| **D7** | Keep the cone OFF by default and capped where A-44 caps it. State in its tooltip that it is learned from this chart's history and differs between charts with different history lengths. | M20, M25 | A-44; RA2b; F8 |
| **D8** | Phase 6 reports P6-S1 under the **pre-results rule** (§3.4 with DEV-3, DEV-48, DEV-49 as written) beside the amended rule. A pass only under the amended rule is labelled as such. Add blind adversarial controls written without reading the attribution code. | VP (Phase 6) | RA1; F4 |
| **D9** | Open a forward holdout now: declare 2026-12-16 the cut date. Bars after it, from any source the user can export, are fresh. Run VP-D2 (prior level) and VP-D4 (coverage) on it before any wording upgrade. | VP §2.2; M17, M20 | DATA_TOUCH §1; F2, F10 |
| **D10** | Every Phase 6 result header carries the build SHA-256, the harness file hashes (VP-0a, DEV-35), PineTS and node versions, and the data SHA-256. No un-gated commit of the build is allowed. | process | F12 |
| **D11** | Remove the v2 accuracy residue at S12 as planned ("Ledger hit rate [R]", `G_ACC`, `f_pot`, `f_expPhi`, `f_wilson`). Make L-WORDS blocking no later than S16. | M21, M25, M26; BUILD_PLAN S12 | RA-L; RA3; F13 |
| **D12** | Ask the user to run compile checkpoint 1 on the S11 file (`3f8d214d…`) now and record warnings, rather than waiting for S20. | user; all modules | STEP_LOG L18614; F1 |

---

## 5. Disagreements

| # | With | This audit's reading | Which governs |
|---|---|---|---|
| **G1** | Ledger 4.1 claim 1 and VP §6.2: "Nearer **liquidity** levels … are reached more often … the Draw Score ranks targets by that." | True as a statement about distance. The noun implies a liquidity effect that E3 and E6 reject. In the NONE cell the DS is a pure distance rank [RA4 §5]. | The **ledger governs wording** until the architect rules. This audit recommends D1 and does not edit the ledger. |
| **G2** | VP §6.1 AC-15 ("Draw Score orders reach", blocking for claim 1) | A valid conformance test of ordering. It cannot fail for lack of a liquidity effect, so it does not support the word "liquidity". | **VP governs Phase 6.** The frozen text stands; D1 proposes a report-only arm by deviation. |
| **G3** | ARCH R-31 and VP DEV-50/52/53/55 (criteria amended after results) | Disclosed and principled, but post hoc. The original reading should be reported too. | **ARCH and VP govern.** D8 asks only for an additional report, not a change. |
| **G4** | VP §0 item 4, §3.2 VP-R6 and §6.3 item 2 (markers, stop lines and the "Here / Placebo" lines in the user checklist) | Stale after R-106. | **DEV-56 governs** (the frozen text cannot change). The user checklist should compare targets, DS, cone (if on) and status only. |
| **G5** | The S11 file offered for compile checkpoint 1 still contains "Accuracy Engine" and "Ledger hit rate [R]" | Acceptable for a compile check, not for any screenshot or user-facing use, since ledger 4.2 forbids accuracy claims. | **BUILD_PLAN governs** (S12 removes them). No disagreement with the plan; a caution for the user. |
| **G6** | E4 §6.3's summary "within 1-6 pp of the truth before any learning" for p₀ | Correct for the tested CME/BTC streams. RA4 shows the error grows with distance under fat-tailed bar scales, so a single pp range hides a distance dependence. | **E4 and ARCH govern the numbers.** D6 asks for a by-distance report. |

No disagreement was found with ARCH's mathematics. Every ARCH number this audit recomputed matched: p₀ at 3.27 ATR,
the RESEARCH 0.5 crossing at 3.40 ATR, max p₀ 0.971, the DS ring bound of 1,013 bars and the ATR seed residue
(RA4, RA2b).

---

## 6. What remains unknown

| # | Unknown | Why it matters | What would resolve it |
|---|---|---|---|
| U1 | Whether the file compiles on TradingView, and with which warnings | F1; every platform claim | VP §6.3 item 1 |
| U2 | TradingView's reload, Bar Replay and commit-vs-reload behaviour for this script | F9; the "no repaint" wording | AC-4 plus §6.3 items 2-3 |
| U3 | How often two users on the same symbol see different DOLs, by TF and plan depth (5k/10k/20k/40k bars) | F3; the default output | P6-S1 attribution on R-95 pairs; a per-TF sweep of later starts like RA2b on D1-D4 |
| U4 | Whether p₀ + OE50 calibrate on assets never in the lab (equities, FX, other crypto) | F7; NONE is the cell for most charts | VP-D2/D3 on new data (D9) |
| U5 | The K4 gate's false-label rate on real streams | F6 | P6-P1 with a held-out real-stream arm (D5) |
| U6 | Whether any liquidity-specific effect exists outside the tested ranges (d > 6 ATR; level ages beyond about 2,000 bars on 5m [R-69 errata]; other assets) | F5; hypothesis only (L5) | a matched-placebo replication on fresh data |
| U7 | Alert volume of the S16 classes | F11 | D3 |
| U8 | Whether H = 60 on 1h and W_g = 33·H generalise | F10 | VP-D2/VP-D4 on the forward holdout (D9) |
| U9 | Execution time and memory on large charts | P6-R1 | §6.3 item 4 (Profiler) |
| U10 | Whether any K3 number replicates on fresh data | F2 | D9 |

---

## 7. Sources

**Project documents (internal; not peer-reviewed; the primary evidence for this audit):**
- `apex/APEX_ARCHITECTURE.md`: §1 module table; §2; §8.2-8.5; §9; §10.3-10.5; §15 row 12 and claims policy; §16;
  §19.2 (P6-P1, P6-S1, W4); §20 errata A-9, A-30, A-40, A-44; §20.2 rulings R-10, R-31, R-35, R-61, R-67, R-68,
  R-69, R-72, R-85, R-94, R-95, R-102, R-103, R-106.
- `apex/APEX_MATHEMATICS.md` Part C (parameter register); `apex/APEX_DOL_SPECIFICATION.md` §0, §3.4, §5.1, §7.1;
  `apex/APEX_DATA_LIMITATIONS.md` (N2).
- `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` Parts 3, 4.1, 4.2; `36_APEX_ARCHITECTURE/BUILD_PLAN.md` (S12, S16, S17,
  S20; transient parity plots).
- `33_VALIDATION/VALIDATION_PLAN.md` §0, §2.2, §3.2, §3.4, §3.5, §5, §6.1-6.3, DEV-3, DEV-7, DEV-9, DEV-29, DEV-35,
  DEV-48…DEV-56; `apex/APEX_TESTS/phase6/prereg.sha256`; `apex/APEX_TESTS/phase6/DATA_TOUCH.md` §1.
- `apex/APEX_TESTS/phase5/STEP_LOG.md` (L16324, L17139, L17176, L18572, L18614; the S11 independent review);
  `apex/APEX_TESTS/phase5/lint_apex.sh`; `apex/validation/pine/repaint_test.mjs` and its README.
- `apex/APEX_ULTIMATE.pine` (S11, `3f8d214d…`): L1506-1508, L2443-2522, L2666-2705, L5845-5866.
- `SPEC_RECONCILIATION.md` (the R-106 row); `dev-notes/brief/APEX_INFINITY_SPEC.md` §1.3, Part XXI, Part XXII §30,
  Part XXIII §31.1.
- Deliverables 01-09 in this folder; `38_FAILURE_ANALYSIS/FAILURE_ANALYSIS.md`; `39_FINAL_AUDIT/FINAL_AUDIT.md`.

**Experiment reports (internal, pre-registered with R10 reviews; not peer-reviewed):**
- E1 (`E1_forecast_paths.md` l.395, l.425, l.458-460);
- E3 (`E3_dol_hypotheses.md` l.500-528, B.6, B.7);
- E4 (`E4_regime_calibration.md` l.125-140, l.380-395, l.524);
- E6 (`E6_sweep_lifecycle.md` l.54, l.76-131);
- E8 and E11 (via ARCH A-30, A-40);
- E13 (`E13_stress_suite.md` l.61-65, l.175, l.399-453, R10.6);
- E14 (finding 5);
- E15 (`E15_ml_models.md` l.223, l.584);
- E17 (`E17_horizons_targets.md` l.822, l.913, R10.5).

**Atlas (internal knowledge base; frozen; cited by section):**
- atlas 00 methodology matrix N8 (data snooping);
- atlas 03 (liquidity theory) and atlas 05 (ICT/SMC): the practitioner concept, L5;
- atlas 09 (volatility: range estimators);
- atlas 11 §3.18, §3.22, §3.24, §3.25, §3.27, §9;
- atlas 14 FM9 (first-bar alignment);
- atlas 18 (Pine v6 implementation).

**Checks run for this audit (L1/L2; committed in `agents/checks/`):**
- `ra1_prereg_integrity.py` + `.out.txt`;
- `ra23_repaint_cl1h.py` + `ra2_start_CL1h.json`, `ra2b_start_CL1h.json`, `ra3_prefix_CL1h.json` + `.out.txt`;
- `ra4_geometry_baseline.py` + `.out.txt`.

The lint and request-review results (RA-L, RA-Q) are stated in §1 with their commands. Their raw outputs stayed in
scratch.

**Official documentation:** TradingView Pine Script v6 documentation, cited through ARCH R-69 (history depth and
first-bar alignment), atlas 18 and deliverable 09 (`request.security` with `[1]` and `lookahead_on`; execution model).
Not re-read online for this audit.

**Peer-reviewed** (cited through the atlas, which records them as study-verified; not re-read for this audit):
- Holm (1979), *Scandinavian Journal of Statistics*: step-down multiple testing [atlas 11 §9].
- Benjamini & Hochberg (1995), *Journal of the Royal Statistical Society B*: false discovery rate [atlas 11 §9].
- Parkinson (1980), *Journal of Business*: range-based variance; the mean Brownian range [atlas 09].
- Broadie, Glasserman & Kou (1997), *Mathematical Finance*: discrete monitoring of barriers [atlas 11 §9].

The reflection principle and the mean range √(8/π)·σ are standard results. RA4 re-derives the second by simulation
(0.6271 vs 0.6267).

**Educational:** none used.

**Practitioner hypothesis:** "draw on liquidity" as an attraction of price toward resting orders (atlas 03, atlas 05).
It is L5 and tested as a null by E3 and E6.

**Web research:** none. No gap required it. Every external claim above is cited through an internal document that
records its verification status.
