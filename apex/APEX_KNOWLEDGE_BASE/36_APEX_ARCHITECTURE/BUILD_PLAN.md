# APEX ∞ · Phase 5 build plan

- **Contract:** `apex/APEX_ARCHITECTURE.md` (cited as "ARCH §n"). Where this plan and the architecture disagree, the architecture wins and this plan is corrected.
- **Target file:** `apex/APEX_ULTIMATE.pine`, built by evolving a copy of `indicators/dol_engine.pine` (DOL v2 after the overhaul; 2,682 lines; validator 0 errors). `indicators/dol_engine.pine` itself is never edited (spec prohibition 20).
- **Written:** 2026-12-03 by the lead architect.
- **Process rules:**
  1. **One writer agent per step, one step at a time.** Nobody else edits the `.pine` while a step runs. A step starts only after the previous step's gate passed and its commit exists.
  2. **Steps are module groups of about 300-600 changed lines** (deletions count). A step that fails its gate twice is split at the **split point** named in its card and re-run as two steps.
  3. **"v2 Lnnn" anchors** refer to lines of `indicators/dol_engine.pine`. In the evolving copy, writers locate code by function and variable names, because line numbers drift.
  4. **Every step ends with one commit** on the session branch: `APEX Phase 5 S<k>: <title>`, with the attribution trailer. Nothing is pushed until the step's gate log is written.
  5. **The writer reads ARCH sections listed in its card before editing**, plus the v2 code it touches. It invents no Pine function. Signatures are checked against the docs mirror (`/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/docsrc/`).
  6. **A test-support agent** (optional, in parallel, never touching the `.pine`) may prepare the Python parity references a later step needs in `apex/APEX_TESTS/phase5/ref/`.
- **What Phase 5 cannot prove:** the TradingView compile, Bar Replay, realtime alerts and the Profiler are NOT RUN offline (OFFLINE_TOOLCHAIN §6). The user compile checkpoints in §3 reduce the risk that the validator passes code TradingView rejects (E14 B.2).

---

## 1. The common step gate (run at the end of every step)

`apex/APEX_TESTS/phase5/step_gate.sh <k>` (created in S0) runs G1-G6 and appends the results, with SHA-256 of the script and data, to `apex/APEX_TESTS/phase5/STEP_LOG.md`.

| Gate | Command (from the repo root) | Pass |
|---|---|---|
| G1 static | `node apex/validation/pine/validate.cjs apex/APEX_ULTIMATE.pine` | from S3 on (the S0-S2 gate logs are not reopened): 0 validator errors; 0 APX1/APX3 errors and 0 APX3 variable-offset warnings (`x[n]` inside a request was an error before H-18 and is a warning since; rewrite it with a literal offset ≥ 1); 0 APX6/APX7, where APX7 includes an unresolved, non-literal `lookahead` argument (H-18); every APX2 warning (since H-18 this also covers user functions or methods that use `ta.*`, `request.*` or `[]` in a lazy `and`/`or` operand; false positives are possible) and every other APX3 warning fixed or suppressed with a written reason; every APX3 info reviewed in the gate log (OFFLINE_TOOLCHAIN T1, §7 step 1). The lints are heuristics with known misses (OFFLINE_TOOLCHAIN §2.2 limits), so G5's prefix test remains the check for plotted values |
| G2 syntax | `dev-notes/tools/pine_parse.sh apex/APEX_ULTIMATE.pine apex/APEX_TESTS/phase5/snapshots/S<k-1>.pine` (diff mode: changed chunks only) | 0 parse errors |
| G3 APEX lints | `apex/APEX_TESTS/phase5/lint_apex.sh apex/APEX_ULTIMATE.pine` | every lint enabled so far passes (ARCH §7.3: L-PCT, L-WORDS, L-LBI, L-TIME, L-REQ, L-TAG; each step card says which lints it switches on) |
| G4 smoke | `node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --out apex/APEX_TESTS/phase5/out/S<k>_NQ60.json`; the same for `ES_5m.csv.gz --tf 5 --symbol ES --bars 8000` and `BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000` | 0 runtime errors or warnings; 0 `unknown_tickers` / `missing_timeframes`; core plots non-na on ≥ 95% of bars after warm-up; drawings alive at the end ≤ the ARCH §16.3 caps; PineTS ms/bar recorded |
| G5 prefix (steps that add or change a signal, target, state or forecast plot) | first `node apex/validation/pine/repaint_test.mjs --self-test --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ`; then `… --script apex/APEX_ULTIMATE.pine --mode prefix --alerts --out apex/APEX_TESTS/phase5/out/S<k>_prefix.json` (6 cuts over the last 500 bars) on NQ 1h and GC 1h | self-test 12/12 (OFFLINE_TOOLCHAIN T3); prefix IDENTICAL on every signal plot, 0 differing alert keys or messages |
| G6 record | copy the file to `apex/APEX_TESTS/phase5/snapshots/S<k>.pine`; write the gate log; commit | log written; the commit contains only the `.pine`, the snapshot and the `apex/APEX_TESTS/phase5/` files of this step |

**Pine-reality checks added to G1/G3 at every step (RT_pine; ARCH §5 scoping rules, §16.2):** the offline toolchain does not catch these, and each one is a TradingView compile or runtime failure.
- **Plot budget:** a grep count of `plot(`, `plotshape(`, `plotchar(`, `bgcolor(`, `fill(` and `alertcondition(` calls, with any non-constant colour argument counted twice, stays ≤ 64; transient parity plots ≤ 31 and listed by name in `STEP_LOG.md`; S20 removes them all. *R-106 (2026-12-16): the shipped script now has 22 plot counts (14 data-window plots + 8 `alertcondition`s), so from S12 on the transient cap is **42**, and the total stays ≤ 64 at every step (the v2 plots still in the file count until S17 removes them). The PineTS-only T5 probe appended at milestone runs is outside this count (VALIDATION_PLAN DEV-57).*
- **No global reassignment inside a function or method:** a desk check that no `:=` or compound assignment inside a function body targets a global of a fundamental type. Module scalars live as fields of a `var` state object (ARCH §5).
- **No history-dependent call inside the engine:** `ta.*` and `[]` on a function's own locals appear only at global scope (CW10003). History reads of global series inside §13 use offsets ≤ 500.
- **Collections:** every `array.new*` has a stated maximum ≤ 100,000 and every map ≤ 50,000 pairs (the ARCH §6.4 table is the reference).
- **Drawings:** every past x goes through `f_x`, and every future x is ≤ `bar_index` + 500.

**Milestone gate (after S9, S14 and S20; R-106: after S9, S16 and S20, because S14 is removed), added to G1-G6:** start-point parity, `repaint_test.mjs … --mode start --skips 250,1000,1009 --tail 1000 --min-agree 0.98 --converge-within <2H>` on NQ 1h and ES 5m, full files (OFFLINE_TOOLCHAIN T5; the prime skip 1,009 per ARCH §20.2 R-67). Signal and target plots must reach ≥ 98% agreement over the last 1,000 bars, and disagreements must vanish within 2·H bars, read strictly as OFFLINE_TOOLCHAIN T5 pre-registers: the harness's `bars_to_converge` (last disagreeing bar + 1 − the later start) must be ≤ 2·H. Episode lengths (runs of disagreeing bars) are logged beside it but do not decide whether a step passes. A change of reading is declared before the run (OFFLINE_TOOLCHAIN §11 issue 10). Declared history-dependent displays are reported, not gated. *(REMOVED by R-106: the marker-event, state, stop and CRR′ plots do not exist, so the next sentence binds nothing.)* For the marker-event, state, stop and CRR′ plots, the 2·H rule applies to disagreements not attributed to a history-dependent check (ARCH §20.2 R-65, VALIDATION_PLAN DEV-49); attributed ones are reported, and the ≥ 98% tail agreement still binds. For the target plots, the 2·H rule applies to the disagreements not attributed under ARCH §20.2 R-67 (VALIDATION_PLAN DEV-50, corrected by DEV-52). That rule has:
- typed causes W, P, U and S, read from a test-time probe and recomputed from OHLC, failing closed;
- attributed bars other than W capped at 2% of the compared bars;
- lint L-BIX;
- planted controls PC-1, PC-3, PC-5, PC-HD5, PC-HD7 and PC-HD8 (S9 card), which must each FAIL, with the unmodified copy PASSING, before the step's result is read. A control also FAILS when it leaves an unattributed disagreement on a bar where the unmodified copy has none (R-67).

ATR-unit float plots ("DOL Dist ATR [L2]" and later ones) follow the seed-law class (R-68). Neither is "reported, not gated".

**R-106 additions to the milestone gate (S16 and S20):**
- `DOL side −1/0/+1 [K2·L4]` (the Clean target's side) is in the target class: a disagreement is attributed only as carried hold state from an R-67-attributed target disagreement, with both runs' `leadSide` agreeing after that bar and R-19's replayed hold reproducing both runs (ARCH §20.2 R-106 item 9; VALIDATION_PLAN DEV-56). The probe adds `leadSide`, `czCh`, `czChSide` and `pUp`/`pDn`. PC-CZ1 must FAIL on the (full, skip 1,009) pair of both whole files: T5 pairs the whole-file run with each later start, and only the skip 1,009 changes `bar_index` parity, so the skips 250 and 1,000 are expected not to detect it (recorded, not a miss). A `leadSide` difference on a bar where both targets agree fails closed, and `t5_eval.py` lists each one (ARCH §20.2 R-106 item 9 as corrected 2026-12-17).
- The M20 ring displays (Range q10/q90 at H, Range coverage) and their count plots are tail-only (≥ 98% over the last 1,000 bars). The tail binds only on a pair whose later run, at the first bar of the tail window, has every tercile's k = H ring full (W_g = 33·H values) and has had it full for ≥ N_cov·S + H bars (N_cov = ⌈25·H/S⌉), read from the later run's T5 probe fields for M20 (the status code, q10H/q50H/q90H, M_Hg, EM_H, the three k = H ring sizes, the coverage counts and FQS), which S16b adds to the probe and S20 keeps. On the milestone files at H = 60, NQ 1h is NOT RUN and ES 5m binds. Otherwise the result is **NOT RUN**: the agreement is reported and never counted as passed (ARCH §20.2 R-106 item 8; VALIDATION_PLAN DEV-56). The M20 clause passes only if every binding pair passes it **and** at least one pair binds on each SUT; NOT RUN on every pair of a SUT is not a pass (DEV-56).

**Rollback (every step):**
1. `git revert` the step commit, or restore `snapshots/S<k-1>.pine`.
2. Record the failure and its cause in `STEP_LOG.md`.
3. Re-run the step, split at its split point if it failed twice.

No later step starts while a step is rolled back.

---

## 2. Steps

The order follows the dependency graph (ARCH §3.2): display and scoring removal first, so that the old code stops pulling on removed variables; then the foundations (M01/M02); context (M13, M03, M12, M14); the liquidity core (M04-M07); volatility (M09-M16); ranking (M17); forecast (M20); calibration (M21); risk (M22); signal (M23); alerts (M24); visuals (M25); debug (M26); hardening. *(R-106: risk and signal are removed.)*

**R-106 re-plan (user decision 2026-12-16; ARCH §20.2 R-106).** The user removed BUY/SELL completely (markers, stop and reward-to-risk maths, track record), and the default chart shows the DOL only. M19, M22 and M23 are not built.
- **Steps from S12 on, in order:** S12 (M21 calibration and the v2 ledger removal) → S16 (M24 DOL alerts, **new milestone**) → S17 (M25 Clean "DOL only") → S18 (Classic and Detailed) → S19 (M26 Debug) → S20 (hardening and release candidate, **final milestone**).
- **S13, S14 and S15 are REMOVED.** Their IDs are kept, and their cards are kept below for the record only.
- **Writers build each card exactly as rewritten.** A brief item, FOLLOW-UP or ruling that still asks for something R-106 removed is not built: the writer records it in `STEP_LOG.md` as "REMOVED by R-106".

**R-106 dead-code register.** These are built parts that lost their consumer or purpose. Line numbers are at the S11 commit (`0aa2517`; file sha256 `3f8d214db6c133ee…`); writers locate code by name.

| What | Where (S11 commit) | Removed at |
|---|---|---|
| The v2 accuracy ledger: `type Trial`; `openT`; `stN`, `stK`, `stBars`, `stMae`, `ttHit`, `maeHit`, `roll50`, `dHit`; `f_openTrial`, `f_step`, `f_book`; engine step "2 · grade open ledger records"; engine step "20 · ledger"; the `for t in openT` edge updates in M04 and M07 | L1311-1328; L3109-3118; L4455-4510; L4950-4957; L5756-5764; L3871-3873, L4006-4008 | S12 |
| The inputs `useLedger` and `warmup`; the group `G_ACC = "Accuracy Engine"` (it trips L-WORDS); `hitOut` and the plot "Ledger hit rate [R]" | L773-775, L662; L6092, L6096 | S12 |
| Helpers with no caller: `f_pot` (v2 PoT); `f_expPhi` (used only by `f_pot`); `f_wilson` on raw counts | L1541-1551; L1528; L1599-1611 | S12 |
| `f_logit`, `f_sigm` (no caller today) | L1591-1596 | S12 if its IRLS slope does not call them, else kept |
| The v2 alertconditions "New DOL Target Active", "New iFVG Formed", "DOL Target Swept" and the v2 `alert()` calls (mapped to classes 8, 15 and 9; `sweepAlert` also loses its `bestLv.id == lastAnnId` gate, L5068; ARCH R-106 item 6 erratum to DOL_V2_MIGRATION M154, M190 and RP4) | L5864-5866; L5853-5862 | S16 |
| `evEntry1`, `evEntry2`, `evPack` (their only reader was marker N4); `evInH` and its helper `f_evInH` (their only reader is `evPack`) | L2866-2871; L2141-2151 | S16 |
| The object-id announcement bookkeeping `annNow`, `annPend`, `lastAnnId` and `newDolEvent`: class 8 is announced by the shown target's (side, key) under X-ALERT's scope rules (ARCH R-106 item 6 as amended 2026-12-17, round 2). `dolId` and its update stay, because the "⊘ EJECTED" ghosts read it (L5379-5380, L5597-5600) | L3082-3083, L4900, L5593-5595, L5601-5602, L5843-5847 | S16 |
| The path-end tooltip clause "· colour = live qualified state, not a predicted direction" (the scenario colour is removed; ARCH R-106 item 5) | L6020 | S17 |
| The `lsEqIn` tooltip's "range edge", which L-WORDS blocks from S16: "A chart swing or range boundary within 0.10 ATR …" | L734 | S16 |
| The `hysIn` tooltip's last sentence "The state only blocks markers while EXPANDED; it is descriptive, not a forecast." → "The state is descriptive context, not a forecast; it does not change the DOL target." (an input tooltip, which no runtime scan sees) | L835 | S17 |
| L-TAG (blocking from S17) on kept code: `f_ghost`'s `label.new` (ghosts are kept) and the neon-zone label (kept for Classic until S18 moves it) | L4422; L5970 | S17 (S17 card: a tag inside the call, or a reasoned `apex-ignore`) |
| Comments that still name S13, S14 or S15 as a future owner ("S14 adds…", "S15 moves the alerts into engine step E17", "cost preset (S13)", "M22 (S13) and M23 (S14) read these") | L88, L291, L528, L673-674, L2580, L2834, L4435, L4683, L5796, L5808, L5818, L5838, L5843, L6133 | rewritten when the step touching the code edits it (L5838 and L5843 at S16); the rest by S20's grep |
| Comments that describe removed marker, ledger, scenario, M22 or M23 behaviour without naming S13-S15 ("markers and ledgers are off there", "the ledger", "Grey until S17's scenario colour", "marker confirmation") | L27, L137, L526-528, L645, L675, L862-865, L1071, L2615, L2618, L2629, L3078, L5975, L6014 | rewritten when the step touching the code edits it (L645, L2615, L5975 and L6014 at S17); the rest by S20's grep |
| The v2 Clean renderer, apart from the neon-zone code S18 moves into Classic; `f_invalidation` and its "⊗ INVALIDATION" line; the input `showInv` | L5868-5972; L4436-4453; L767 | S17 |
| The v2 plots "DOL Price", "DOL Dist ATR [L2]" and "Swept DOL Price", replaced by the 14 data-window plots | L6093-6097 | S17 |
| `n7Wait` (its reader was marker N7); `tickVal`, `dqTV` (cost-only); the N0-N19 constants (marker reasons, no reader) | L1434, L5719; L2581, L2627; L251-271 | S17 |
| Marker wording in comments and tooltips: the `modeIn` tooltip "fewer, later markers…"; the `stdChart` comment "markers and ledgers are off there" | L676-677; L2615 | S17 |
| The v2 input `secN` ("Secondary Targets"), replaced by Detailed's top-N per side | L766 | S18 |
| `f_Ac(side)` (its reader was the BALANCED N17 abstention; `s18.ac` stays a readout); any remaining unreferenced function, constant or input | L3577-3578 | S20 |

### S0 · Bootstrap and test scaffolding (≈ 80 lines in the `.pine` + test files)

- **Scope:** create `apex/APEX_ULTIMATE.pine` as a byte copy of `indicators/dol_engine.pine`. Then change only:
  - the header (title "APEX ULTIMATE · APEX ∞", provenance note "evolved from DOL Engine v2 (overhaul commit 48fb4d3)", a NOT RUN statement);
  - `indicator("APEX ULTIMATE", shorttitle = "APEX", …, max_polylines_count = 10)`.
- **Test scaffolding** in `apex/APEX_TESTS/phase5/`:
  - `step_gate.sh` (G1-G6 above);
  - `lint_apex.sh`: the six ARCH §7.3 lints as grep/awk rules, each switchable by flag; L-WORDS and L-TAG start as report-only and become blocking in S17;
  - `STEP_LOG.md`;
  - `snapshots/S0.pine`;
  - `out/` (git-ignored);
  - `ref/` (Python parity references).
- **PineTS probe** `probes/p_constructs.pine`. It exercises `input.enum`, `input.string(options = …)`, `input.text_area`, `str.split`, `str.tonumber`, `timestamp(tz, …)`, `polyline.new(array<chart.point>)`, `array.binary_search_leftmost`, `array.insert`/`array.remove` on a sorted array, `map<int,int>` and a UDT holding an `array<float>` field. Run it with `run_pinets.mjs`, then record which constructs run in `STEP_LOG.md`. **Decision recorded here:**
  - dropdowns use `input.enum` only if PineTS runs it; otherwise `input.string(options = …)` (ARCH §17.5);
  - any construct PineTS cannot run is marked "TradingView-only, review evidence" for the step that uses it.
- **Interfaces exported:** none (the file still behaves as v2).
- **Acceptance:**
  - G1-G4 and G6;
  - **behavioural:** every plot of S0 on NQ 1h equals the v2 run of `indicators/dol_engine.pine` bar for bar (OFFLINE_TOOLCHAIN §4.1 command), which proves the copy is faithful;
  - the validator result equals v2's (0 errors, 2 warnings).
- **Rollback:** delete the new files.

### S1 · Remove legacy displays (≈ 450 deleted, ≈ 50 changed; M25, M26)

- **Read:** ARCH §13.1, §18; D1 §14 (rendering rows).
- **Remove:**
  - the Terminal HUD (v2 L2455-2474) and the Terminal panel (L2541-2668), with their helpers `f_grpName`, `f_meter`, `f_signed`, `f_biasTxt`, `f_kzName` and the inputs `hudSize`, `accView` display parts, and the Terminal branch of `uiStyle`;
  - LVN zones (L2475-2512) and their inputs (L216-221);
  - the HTF objective (L2378-2388, `objId`, `activeCtr`, `showObj`);
  - the reach-band drawing (L2411-2419, `showReach`);
  - the ETA|hit and WIN≤H readouts (inside L2316-2349);
  - the Neon / Matrix / Ice / Mono themes (L243-316 → Classic + Custom, keeping the light-background ink at L316).
- **Keep:** the Clean neon-zone renderer, the bias table, iFVG drawing, and the 6 data-window plots (temporarily).
- **Interfaces:** no engine variable changes.
- **Acceptance:**
  - G1-G4 and G6;
  - **behavioural:** "DOL Price", "DOL Score" and "Swept DOL Price" equal S0's on every bar of NQ 1h and ES 5m (a display-only change must not move the engine);
  - objects alive at the end ≤ S0's.
- **Split point:** themes and LVN (S1a) | Terminal and HUD (S1b).
- **Rollback:** revert. The risk is low (display only).

### S2 · Remove the evidence-free scoring layer (≈ 500 changed, mostly deletions; M17, M21 legacy)

- **Read:** ARCH §2 principle 7, §8.3, §18.
- **Remove:**
  - the pillar fields and `evaluate` pillars (v2 L696-738), weights and `minScore` (L151-159), `f_tierW` as a weight (L523-533);
  - the order-flow inputs and D vector (L168-176, `drawD`, `lastDirSide`, step 14 L2085-2093), `ctrMult`, `kzHx`, `f_kzAff` (L627-633) and killzone logic (L1052-1062);
  - coil and inducement (L938-946);
  - `potSig`/`potMu` (L968-969), `f_potModel` (L1425-1434), the live PoT and `dolShown` (L2273-2281), the PoT model inputs (L194-200);
  - `f_calMult`, `f_raceAdj` (L1489-1504);
  - the volume-profile path cost (`usePathVP`, `f_pathVol`, the VP cache L1145-1149, step 15 L2094-2104) and the 1H profile feed (L1063-1098);
  - `liqEvt` (L1139-1141, L1663, L1704-1706);
  - the `minDistATR` taper (L147) and `maxATR` (L143);
  - the "Draw Direction Flip" alert (L2300-2302, 2307).
- **Change:**
  - the tier-decay registry eviction (L1975-1984) becomes **farthest in `atrE` first**;
  - selection becomes an **interim distance rank**: score = −dAtr inside the band 0.25-6 ATR, the nearest Active candidate overall is selected, and the 2-bar challenger is kept;
  - the Classic label line 2 shows the interim text "Draw Score —" (no PoT).
- **Interfaces:** `activeLv` now means "nearest in-band candidate" (replaced in S10).
- **Acceptance:**
  - G1-G4 and G6;
  - a grep shows none of the removed identifiers;
  - **behavioural:** a debug plot computing the nearest in-band Active candidate independently equals "DOL Price" on every bar of NQ 1h and BTC 1h (0 mismatches);
  - the plot count drops (the PoT plot is removed).
- **Split point:** order-flow + PoT (S2a) | VP + pillars + eviction (S2b).
- **Rollback:** revert. If the interim selection breaks the Classic zone, keep v2's selection with the weights set to the distance-only equivalent for one step.

### S3 · Foundations: constants, typed numbers, M02, M01, every-bar engine (≈ 450; M01, M02)

- **Read:** ARCH §2, §3.1 rows 01-02, §6.3 (data-quality states), §7.1-§7.3, §15 rules 1, 4, 13.
- **Add §01 constants:** `ST_*` (14 states), `KD_*`, `SRC_*`, `NK1…NK4`, `NKR`, `LV1…LV5`, `RC_*`, `N_*` (N0-N19), `DQ_*`.
- **Add §04 helpers:** `f_tag`, `f_fmtProb`, `f_fmtNum`, the τ helper `f_tau()` = floor(`time`/tf_ms), the asset class 𝒞 and TF group 𝒢 helpers (𝒞's root sets apply only when `syminfo.type == "futures"`, MATH F-05; a stock whose root is CL is OTHER, E12 R10 pass 2).
- **Add §07 M02:** TR, A = ATR14 fixed (the `atrLen` input is removed), Ā = RMA(TR, 100), ATR200 and `atrE` kept, lvr, u, TV.
- **Add §07 M01:** `stdChart`; GAP (abs(O − C[1]) > 4·A[1]); HOLE (> 4 h break inside a session); the 120-bar integrity ring and `integInH`; warm-up flag `warm` (bar count ≥ 513); `dataOK` (required inputs valid; it does **not** include `warm`, ARCH §4.2 E0, so the lifecycle, rings and slot tables run during warm-up); subsystem dq states; `delayedLive` as a display-only helper (the only `timenow` use).
- **Remove reload dependence:** `calcBars` and `inCalc` (L99, L1647, L2091, L2095, L2105, L2251) and the pre-calc trim branch (L2259-2268). The engine block becomes `if barstate.isconfirmed and dataOK`. `tailBar` is kept for drawing updates only.
- **Route every existing "%" string** through `f_fmtProb`, or remove it (e.g. the "Ledger Hit %" plot title becomes "Ledger hit rate [R]").
- **Lints switched on:** L-PCT, L-LBI, L-TIME (L-TIME includes `barstate.ishistory`, ARCH §7.3; update `lint_apex.sh` if it lacks it. E13 R10.3: the offline tick replay cannot see commit-vs-reload constructs, so this lint is their only offline check).
- **Interfaces exported:** `atr14`, `atr100`, `atrE`, `lvr`, `uBl`, `tickVal`, `assetClass`, `tfGroup`, `f_tau`, `dataOK`, `stdChart`, `gapBar`, `holeBar`, `integInH`, `warm`, the `dq*` states, `f_tag`, `f_fmtProb`, the whitelisted band constant `BAND_TXT` (ARCH §7.3 L-PCT).
- **State objects:** introduce the per-module `var` state UDTs here (ARCH §5 scoping rules), starting with M01's; later steps add theirs rather than new global scalars that helpers would need to reassign.
- **Acceptance:**
  - G1-G6 (G5 on "DOL Price");
  - **behavioural, reload dependence (OFFLINE_TOOLCHAIN T6):** prefix with **default inputs** gives 0 mismatches on "DOL Price" at 6 cuts on NQ 1h and GC 1h (v2: 186-779 changed bars);
  - **behavioural, parity:** `atr14`, `atr100` and `lvr` debug plots match a Python RMA reference built on `apexdata.py` (relative error ≤ 1e-9 after 100 bars);
  - GAP flags on the CME roll days listed by E5 R10.2 are reported;
  - **cost baseline:** PineTS ms/bar recorded (the every-bar engine; compare with S2).
- **Split point:** constants + typed numbers (S3a) | M01/M02 + every-bar engine (S3b).
- **Rollback:** revert. If PineTS time more than triples, keep the change and add the ARCH §16.6 rung-6 fixed-date start input (default none). `last_bar_index` is never reintroduced.

### S4 · M13 HTF requests and trading styles (≈ 400; M13, M14 request part)

- **Read:** ARCH §3.1 row 13, §15 rules 2-3, §16.1, §17.2.
- **Change `f_structure`:** it returns the **12 `[1]`-shifted outputs**. The unshifted trailing bias pair (`biasN`, `ibN`) is dropped, and protH/protL are now consumed.
- **Add** `f_ctxH` (structure + `f_htfFvg` + `time[1]` = 18 elements) and `f_ctxS` (structure + `time[1]` = 13).
- **Requests R1-R8 exactly as ARCH §16.1:**
  - R1 HTF `f_ctxH`; R2 STF `f_ctxS`; R3 EXE `f_ctxS`;
  - R4/R5/R6 = D/W/M `[high[1], low[1], time[1]]`, each with a validity flag (used only when its TF is above the chart TF; equal → the chart's own `high[1]`/`low[1]`; below → off). `f_tfSafe` substitutes the chart TF rather than discarding, so without the flag R4 on a weekly chart returns last week's high as "PDH" (ARCH §16.1);
  - R7 `request.security_lower_tf(…, ltfTf, [high, low, time], ignore_invalid_timeframe = true)`, with `ltfTf` **not** wrapped in `f_tfSafe` (it would become the chart TF);
  - R8 reference symbol (input OFF → the chart's own symbol), `ignore_invalid_symbol = true`.
- **Remove:** the separate HTF FVG request (L1004); the D/W fold (L1019-1028 logic); the fresh bias copies (L984-996); `f_tfClosed` (L592-595); the 1H OHLCV request leftovers.
- **Add:**
  - new-period flags from each tuple's `time[1]`;
  - q_k (0 while warming, when HTF ≤ chart TF, when na, or when older than one HTF bar);
  - row states s_k (the swing state, or the internal one while the swing is undecided);
  - the `Style` input (Scalping / Day Trading / Swing / Custom) driving the v2 ladder (L61-96) as style data (ARCH §17.2);
  - `f_tfSafe` discard of rows ≤ chart TF.
- **Comment ledger:** the request budget is written at the top of §08.
- **Lint switched on:** L-REQ (also counts calls ≤ 8 and tuple elements ≤ 60).
- **Interfaces:** `htf*`/`stf*`/`exe*` tuples; `qH`, `qS`, `qE`; `sH`, `sS`, `sE`; `pdH`, `pdL`, `pwH`, `pwL`, `pmH`, `pmL`; `newD`, `newW`, `newM`, `newHTF`; `ltfH`, `ltfL`, `ltfT` arrays; `refC`, `refH`, `refL`, `refT`.
- **Acceptance:**
  - G1-G6;
  - L-REQ shows 8 calls and 60 elements;
  - **behavioural:** PDH/PDL, PWH/PWL and PMH/PML match Python session-aggregated D/W/M highs and lows (data-lab files, `--agg session`) on every bar of NQ 1h and ES 5m (exact);
  - new-period flags show 0 mismatches against Python at 240 and D (the E14 P6 standard);
  - G5 IDENTICAL on the HTF row and level plots, with the cuts passed by `--cuts` so that at least 2 of the 6 fall strictly inside a 240, D and W bucket of the request's own `time[1]` (never on a bucket boundary), and a planted per-HTF leak control (the same request with `lookahead_on` and no `[1]`) FAILS at those cuts for 240, D and W (E14 R10: a cut ending exactly on a 240 bucket left E14's 240 leak control IDENTICAL, so its 240 read was tested at 2 of 3 cuts);
  - BTC 1h (24×7, grid aggregation) runs with 0 `missing_timeframes`.
- **Split point:** structure tuples R1-R3 (S4a) | levels R4-R8 + styles (S4b).
- **Rollback:** revert. If the merged `f_ctxH` tuple misbehaves in PineTS, split R1 into two calls (still ≤ 10 calls).

### S5 · M03 Market Structure, M08 Trend, M18 Directional (≈ 400)

- **Read:** ARCH §3.1 rows 03, 08, 18; §7.5; §17.4; E7 §E.
- **Add chart pivots** p = 3 (internal) and p = 5 (swing) with **hand-coded leftmost-wins** (E7 S2; C-23), knowable at i + p, and events stamped at the confirmation bar. Use MATH F-08's form at global scope (`high[p] > ta.highest(high, p)[p + 1] and high[p] >= ta.highest(high, p)`, mirrored for lows), not a post-filter on `ta.pivothigh`, which cannot restore a pivot its undocumented tie rule rejected (ARCH §4.1).
- **Add** close-rule BOS/CHoCH against protected references, protH/protL, the NR7 range box, EQH/EQL marks within 0.10·A, and the failed-break (re-close within 5 bars) and MSS (raid then close through within 8 bars) reason codes.
- **Fix in `f_structure`:** the CHoCH lag, `hValid` on equal pivots (L830-831), leftmost wins, protH/L used (WI R01, C-16).
- **M08:** ER20 hysteresis (enter > 70th percentile, exit < 60th, dwell 5), descriptive only; drift ≡ 0.
- **M18:** structure state s_str ("structure state, not a forecast"); A_c = s·Σ q_k s_k / Σ q_k (undefined when Σ q_k = 0); the n_eff readout with the style ρ priors (E11 §5.4, VC).
- **Interfaces:** pivot events (price, `formT`, `confT`, p); `protH`, `protL`; `sStr`; `trState`; `f_Ac(side)`; reason-code bits.
- **Acceptance:**
  - G1-G6;
  - **behavioural:** pivot events (bar, price) equal the E7 Python reference (`apex/validation/python/experiments/E7_structure_rules/`) on NQ 1h and ES 5m (0 mismatches; tie cases counted);
  - BOS/CHoCH events by close equal the reference;
  - G5 IDENTICAL on pivot and structure-state plots;
  - a static check shows no consumer of `sStr`, `trState` or `A_c` other than display, BALANCED abstention and the Classic table (zero weight).
- **Split point:** pivots + structure (S5a) | trend + directional (S5b).
- **Rollback:** revert.

### S6 · M12 Sessions and M14 Events (≈ 500)

- **Read:** ARCH §3.1 rows 12, 14; §11.3 (event windows); §15 rule 6; §16.1 R7; E8 D.2; E12 C5.
- **Sessions:**
  - home-zone templates (Asia 0900-1300 Asia/Tokyo; London 0700-1000 Europe/London; NY AM 0930-1200 and NY PM 1330-1600 America/New_York), with the template chosen from `syminfo.type` and `syminfo.prefix` (CME only for futures on a CME, CBOT, COMEX or NYMEX prefix; FX / crypto / equity by type; other futures get no template: thin multiplier off, gap risk INCOMPLETE, E12 C4 rule 7) and a custom session (OFF);
  - per-day session bounds via `timestamp(tz, …)`;
  - the **exactness test** per TF (a session boundary falls on a chart-bar boundary); otherwise the R7 LTF fallback, and finally the APPROX flag;
  - session H/L **final at the close of the chart bar containing the session end** (fixes v2's one-bar lag, L898-902).
- **Calendar levels** from R4-R6. OR15/30 OPTIONAL-OFF.
- **Slot index:** 30-minute home-zone slots (60 on 1h charts).
- **THIN_WINDOW:** 16:00-18:00 ET on the CME template only (E12 R10 pass 2: applied to every symbol, it raised BTC to 13.75 bp).
- **Scheduled-break calendar** per template: the CME daily halt, weekends, FX weekend, RTH-only equity overnight; crypto none. Holidays and CME early closes are not predicted (the calendar assumes a 17:00 ET halt every weekday) and are flagged afterwards (HOLE). Output: the bar offsets k_j = max(0, ⌈(T_b − T_e)/Δ⌉) of the breaks in the plan horizon, where a break belongs to the plan iff it starts at or after the decision bar's `time_close` (inclusive: the halt after the bar that closes at 17:00 ET is this plan's, never the next day's; MATH F-24, E12 R10.4c).
- **Avoid** `time_tradingday` and `session.isfirstbar/islastbar` (PineTS R-2/R-3).
- **Events:**
  - parse `input.text_area` once on `barstate.isfirst` into ≤ 200 (time, tier) pairs: "YYYY-MM-DD HH:MM T" in America/New_York, T ∈ {A-FOMC, A, B}; a line that does not parse, or has any other tier, is rejected and counted (`evParsed`, `evRejected`), never given a default tier, and "events: n read, m rejected" is shown (E12 R10.4);
  - windows A-FOMC 5/120 min, A 5/45, B 2/15;
  - `evDecision`, `evEntry1`, `evEntry2` (the next two bars' intervals), `evInH`;
  - list state OK / EMPTY / STALE (STALE = every listed event lies in the past).
- **Remove:** the v2 session inputs (L120-122, L234-241), the single `tz` input and the killzone remnants.
- **Interfaces:** `sessH/L` per session with EXACT/APPROX; `slotIdx`; `isCmeFut`; `thinWin`; `brkK[]`, `brkType[]`; `evState*`; `evList`; `evParsed`, `evRejected`.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - exact-flagged session highs and lows equal the E8 Python reference (`apex/validation/python/experiments/E8_session_time/`) on ES 5m and NQ 1h;
    - DST weeks in March and November show correct home-zone boundaries, including the US-switch Sunday evenings (Globex reopens 18:00 ET, before the Tokyo 09:00 JST open), where the DST state must be evaluated at the bar's own instant, not at 00:00 UTC (E8 R10.5 #1);
    - the E8 Python reference used above is the R10-fixed `e8data.py` (`_dst_fast` evaluates the DST state at the given instant; commit 232affe or later); its `p2_membership.csv` and `p2_definition.csv` are byte-identical to the pre-fix outputs, so session H/L references are unchanged;
    - predicted CME daily halts and weekends match the observed > 30-minute gaps in NQ 1h on ≥ 99% of days (unpredicted holidays and early closes listed);
    - boundary fixture: on NQ 5m every bar that closes at 17:00 ET (the 16:55 bar; on NQ 1h the 16:00 bar) has that day's halt in its plan with k = 0, and the Friday bar has the weekend (E12 R10.4c: the exclusive rule missed it on 60 of 720 bars);
    - a non-CME futures symbol (`--symbol-info apex/validation/python/experiments/E12_tradeability/r10/r10c_sym_eurex.json`) gets no CME template: no halt, thin multiplier off, gap risk INCOMPLETE (E12 R10 pass 2: 712 of 1,500 bars flagged before the fix);
    - an event fixture with one malformed line and one unknown tier letter reports m = 2 rejected and applies no window for either;
    - a three-event fixture marks exactly the expected decision and entry bars;
  - G5 IDENTICAL on session-level plots.
- **Split point:** sessions (S6a) | breaks + events (S6b).
- **Rollback:** revert. If the LTF fallback is unsupported in a dataset, ship the APPROX flag (E8 B.2 item 3).

### S7 · M04 Liquidity Database and M05 Clustering (≈ 550)

- **Read:** ARCH §3.1 rows 04-05, §6.1 (`Liq`, `Ext`, `Region`), §6.2 (invalidation and expiry rows), §8.1.
- **Replace `Level` with `Liq`** (every v2 reference), with `src`, `kind`, `formT`, `confT`, `confBar`, the key triple and the methods `key`/`sameAs`.
- **Add** `f_newLiq`. Keep v2 merge-at-creation (`f_findLiq`/`f_mergeAt`/`f_mergeLiq`, L1183-1230) within 0.10·A, with `eqCount` as an attribute and the tier upgrade demoted to an attribute.
- **Insert API:** one function per source (chart swings p = 5, internal p = 3 as attribute-only labels, HTF/STF pivots, PD/PW/PM, sessions, OR, range edges, EQ regions) behind the style source switches, called in the DOL §3.5 order (chart swings, range edges, chart FVG, HTF FVG, registry pushes, registry then park re-entry, promotion, ejection, trim, caps); registry sources reach `lqPool` **only** through re-entry (`countEq` false, oldest first, `RC_REENTRY`); a full pool admits a re-entry only if strictly nearer than the farthest non-incumbent; ties: trim the larger key, merge into the earliest member (ARCH §20.2 R-4).
- **Keep:** the origin lockout, **for zones only** (chart zones 3 bars and `maxAway` ≥ 1, HTF zones `maxAway` ≥ 1 from the arrival-bar term with A′; point levels go 3 → 4 on the first engine bar after insertion; ARCH §20.2 R-1); `f_anchorScan` (from the end of the formation window, HTF FVGs from `confT`, ≤ 300 bars), `tfOpenBar` (display anchoring only), `f_barAtTime`; `f_pushExt` (+ `formT`); registry re-entry within 10·`atrE` on τ mod 5 = 0 or on a new entry (not v2's `bar_index % 5`, ARCH principle 6); ejection beyond 15·`atrE`.
- **Keep the arrival guards** (ARCH §3.3 E-5): `f_pushExt` `high <= px` (v2 L1305), `f_anchorScan` validity (L1243-1246) and HTF FVG `hOk` (L2044). A level that arrives with a new period and is already traded through on its arrival bar is not inserted; its key goes to the dead-keys ring. A level whose formation window contains a HOLE bar is not inserted and pushes no key (ARCH §20.2 R-3).
- **Add:** budget trim farthest first; the dead-keys ring (64); the frozen creation key `keyTk` (and `oTop`, `oBot`, `lastTouch`), which merges and crops never change (ARCH §6.1); the v2 constants `zoneATR` 0.20 and `fvgQMin` 0.45 as fixed constants (ARCH §17.4), with the chart-FVG quality q of MATH F-11b (the M129 BOS tracker kept; HTF FVGs ungated; ARCH §20.2 R-10). The dead-keys ring has one write path `f_pushDead` (unique, FIFO 64), used by M04's arrival guards and M06 (ARCH §20.2 R-2).
- **M05:** bounded-span `Region`s per side (span ≤ 0.75·A, v2 `clusATR`), centre (lo + hi)/2, primary member = the nearest, nIndep, srcMask, source families for `RC_CONFLUENCE` (structure, calendar, session, range, imbalance; counted per member, a zone member in the imbalance family only, ARCH §20.2 R-57), ≤ 40 regions in total; M05 writes `RC_REGION_MULTI` and `RC_CONFLUENCE` (ARCH §20.2 R-13, R-14). Remove `f_stackSide`'s inner ×0.70 multiplier.
- **Sources** (ARCH §20.2 R-11): PD/PW/PM `formT` = R4-R6 `time[1]`; M13 pivots carry their row and `src` comes from it; "HTF swings" style = HTF row only; sessions OFF above 1h; Custom = the Day Trading column; EQ regions OFF keeps merge de-duplication; `countEq` true for chart swings and range edges only; same print within 0.5 tick on j's own candle or inside its window. OB, breakers and opening gaps stay OFF and outside Phase 6 parity scope. **Zone test** (ARCH §20.2 R-56): lifecycle zones and the origin lockout are KD 2-5 (FVG, OB) only; range edges (KD 8, 9) and `KD_GAP` (10) are point levels, `KD_GAP` merging as a zone; S2's `isArray()` (kind ≥ 2) is not reused as the zone test.
- **Interfaces:** `lqPool`, `lqReg`, `imPark` (types changed); `f_insertLiq(...)`; `lqRegions`; `deadKeys`.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - Debug assert plots show 0 duplicate keys in the pool on every bar, and on every **creation bar** 0 new point candidates within 0.10·A_t of a live candidate of their merge class, on NQ 1h, ES 5m and BTC 1h (later pairs from A growth or outward merges are reported, not counted; ARCH §20.2 R-8);
    - on the arrival bars of PD/PW/PM and HTF pivots, 0 levels are inserted that the arrival bar already traded through (X-ARRIVE preview);
    - pool and registry sizes never exceed 40 and 60;
    - the PD/PW/PM levels present in the pool on the last bar equal the S4 Python levels;
  - G5 IDENTICAL on "DOL Price" (interim).
- **Split point:** `Liq` retyping (S7a) | sources + regions (S7b).
- **Rollback:** revert. Retyping is the riskiest edit in Phase 5; the writer runs G1 after every function it converts.

### S8 · M06 Lifecycle and M07 Imbalance (≈ 500)

- **Read:** ARCH §6.2 (whole), §3.3 edge E-5, §3.1 row 07, E6 Part D.
- **M06:**
  - `stepLife` as a `Liq` method for all transitions in ARCH §6.2, with N = 3, K = 3, M = 11, WP/SR at 0.33·A and GAP = no sweep evidence;
  - the `Watch` type (≤ 32) for states 7b → 9/10/12;
  - one event per side per bar, selected per DOL §5.4 (destinations 7b-13, lowest rank at t−1, unranked last, ties by key; the `ev*` flags are the selected event's, `evAny` the any-object view; ARCH §20.2 R-5);
  - point trade-throughs from states 3/4/5/6 (a level inserted on the previous engine bar included; DOL L6-L7; ARCH §20.2 R-56); after skipped bars the max high / min low since the last engine bar replace high_t / low_t in every E3 price test (L4, L6-L7, Z2-Z4);
  - terminal removal; the dead-key push only at 7b, 8 and zone delivery 12 (never 9, 10, 12 AH, 13, 14, raid-drop or eviction; ARCH §20.2 R-2);
  - zones per DOL Z1-Z6 (CE δ = 0.5: → 12 when fill ≥ δ, else → 11 with the crop, v2 L1693-1704; repeated crops are 11 → 11 events; touch moves and updates only states 4-6; parked zones take Z2-Z4; an ejected HTF zone records 13 and parks with `st` 3; park eviction = 14; ARCH §20.2 R-6);
  - bookkeeping per ARCH §20.2 R-7: k and j count engine closes; a trade-through on non-engine bars is tested on the next engine bar against the max high / min low since the last engine bar; GAP = open beyond P; A′ na → pen na, label NONE; watch FIFO eviction counted, no event; `tradedBest` on L6, L7, Z3, Z4;
  - the lifecycle runs at engine step E3 **before** this bar's inserts (edge E-5), and E3 starts with the segment-break (HOLE) invalidation so a trade-through inside a data hole is never recorded as a sweep (ARCH §4.2; DOL AI-19): pool, park and watch objects → 13 with no dead key, `lqReg` dropped silently; E3 order segment break → `lqPool` → `imPark` → `lqWatch` (t−1) → new watches → `lqReg` raid-drop (ARCH §20.2 R-3, R-7);
  - state 7a as a `…Live` flag in §14;
  - the four invariants as Debug assert counters.
- **M07:** FVG void merge (`nMerged`; same kind, the earlier FVG extended at t−1, untouched and live, union of bounds, first key kept), CE, `formAtr`, mitigation 0-3, inversion = a strict close beyond the far edge (it wins), tracker age 500; OB and breaker default OFF (v2 L130, L134); iFVG kept for the Classic look (dropped on a close back through, > 2 closes inside or age 500); HTF FVGs are `Liq` only, never in `imFvg`; targets inserted through M04 (ARCH §20.2 R-12).
- **Interfaces:** `Liq.st`/`stBar`; lifecycle event flags per side (`evSweep`, `evReject`, `evReclaim`, `evAccept`, `evConsume`); `imFvg`, `imIfvg`.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - invariant counters 0 on NQ 1h, ES 5m, GC 1h and BTC 1h;
    - per TF, the shares of rejected / reclaimed / accepted / consumed among swept pools are compared with E6's per-TF values and with the cross-TF min-max of E6's values (GAP inside the denominator); every difference is explained, not hidden (ARCH §20.2 R-9);
    - unconfirmed live tags never appear in state plots;
  - G5 IDENTICAL on the lifecycle-event plots.
- **Split point:** lifecycle (S8a) | imbalance (S8b).
- **Rollback:** revert.

### S9 · M09 Volatility, M10 Volume, M16 Regime, M11 Auction, M15 Registry (≈ 550) · **milestone**

- **Read:** ARCH §3.1 rows 09-11, 15-16; §6.3 (Hys-B, data-quality states); §7.5; E4 §6.1; E10 G1; E14 P4.
- **M09:**
  - the TR slot table (48 slots × 20 sessions, flat array) on charts ≤ 1h, **declared in §10 before the ratio series that reads it** (ARCH §3.3 edge E-6: the global ratio reads the table as of t−1; written in the engine at E8);
  - the slot mean uses min(n_j, 20) previous sessions and needs ≥ 5 (else ratio 1.0); pct_ds stays WARMUP until every slot used in the last 500 bars has ≥ 5 sessions (ARCH §6.3, as corrected by RT_pine; it said 20). N0 prints the slot counter as well as the 513-bar counter;
  - deseasonalised RMA14 → `ta.percentrank(·, 500)`; above 1h, percentrank(A, 500);
  - the **Hys-B state machine**, ported from E14 P4 (Hys-A as an input);
  - tercile g from percentrank(A/C, 500) at 33.33 / 66.67;
  - the shock clock (TR ≥ 3·A[1]).
- **M10:** wV per E10 G1 with the R10 type-string fix (MATH F-22: no "cfd" test; "economic" and "fundamental" → 0), wV = 0 until bar 99 and on na-volume bars, windows on nz(volume) (ARCH §20.2 R-34); RVOL = volume / median of the slot's last 20 per-session mean volumes per bar (ARCH §20.2 R-33); THIN (readouts only). With no session template `slotIdx` is na: π = pct_raw, no slot tables, RVOL and THIN na (ARCH §20.2 R-28).
- **M16:** the descriptive regime label; Q_reg.
- **M11 (OPTIONAL-OFF):** v2 `f_profile` re-homed to compute from chart bars ≤ 1h over the session, VA/POC "estimate"; no targets, no path cost.
- **M15:** the `Feat` type and ≈ 30 registry rows built on bar 0, with the values updated per confirmed bar (directional weight 0).
- **Interfaces:** `pctDs`/`pctRaw`; `vState`; `terc`; `shockAge`; `wV`; `rvol`; `thinFlag`; `regimeLbl`; `fxReg`.
- **Acceptance:**
  - G1-G6 and the **milestone gate** on NQ 1h and ES 5m (full files), skips 250, 1,000 and 1,009 (ARCH §20.2 R-67, R-68; VALIDATION_PLAN DEV-50, DEV-52):
    - **targets** ("DOL Price", "Swept DOL Price"): tail agreement ≥ 98% on all disagreements. The 2·H rule applies to the disagreements not attributed by the typed causes W, P, U and S. Attributed bars other than W are ≤ 2% of the compared bars and are reported by cause;
    - **"DOL Dist ATR [L2]":** seed-law class (R-68), with n\* reported. It is gated, not "reported";
    - **`vState` and `Vol percentile`** are declared history-dependent: tail agreement ≥ 98% over the last 1,000 bars is gated, and `bars_to_converge` and episodes are reported (ARCH §20.2 R-31);
    - **probe:** appended at test time; the `.pine` ships no plot for it. Until S20's milestone, transient record hooks (arrays, no plots) are allowed, and every plot must be identical with and without them. It exports:
      - the selection inputs (key, wS, kind, state, price);
      - a near-set export per side (src, kind, state and price of each member; P's presence test matches on these, not on the key, ARCH §20.2 R-67);
      - records of the R-53 ejection and re-entry decisions (key, raw quantity, the engine's unit, ran flags);
      - ATR14, ATR200 and atrE.
      The evaluator recomputes the units from OHLC. An unrecorded decision or a near-set overflow is unattributed;
    - **lint L-BIX** (blocking): no `bar_index` modulus or absolute `bar_index` test in §13 except the named exception, the FX_WV DQ label `bar_index < WV_FROM` (line 4534 of the S9 file; the §07 labels at lines 2124-2125 are outside §13). From S17 it also flags any read of `firstBarTime` in §13 or in a `plot()` (ARCH §20.2 R-69);
    - **planted controls first.** They are scratch copies, never committed into the `.pine`. Each must FAIL the milestone evaluation (a failed verdict, or an unattributed disagreement on a bar where the unmodified copy has none, ARCH §20.2 R-67), and the unmodified copy must PASS, on the same files, before the S9 result is read. If a control passes, or never reaches a selection input, the step stops and goes to the architect:
      - PC-1: registry re-entry runs on `bar_index % 7 == 0` instead of τ mod 5;
      - PC-3: a phantom BSL at the high and an SSL at the low of the first engine bar with ATR14, inserted through the M04 insert API (`SRC_SWING`) and left to the normal lifecycle;
      - PC-5: re-entry runs on `bar_index % 5 == 0` (visible only at the prime skip 1,009, or to L-BIX);
      - PC-HD5: FVG_MIN's unit is the mean true range since the first bar, `ta.cum(ta.tr(true)) / (bar_index + 1)`;
      - PC-HD7: oldest-first eviction at the pool cap, run on NQ 1h. At the cap of 40 it is not exercised (the pool first fills at bar 3,893 and no selection input changes), so the cap is lowered in the control and in its unmodified twin alike (16 is exercised);
      - PC-HD8: point levels confirmed on bars < 50 skip the sweep transition (sticky levels);
  - **behavioural parity:**
    - Hys-B states equal `e4lib.classify` (E4 Python) with **0 mismatches after warm-up** on NQ 1h and ES 5m (the E14 P4 standard);
    - pct_ds matches `apex/APEX_TESTS/phase5/ref/ref_s9_vol.py` (error ≤ 1e-9·max(1, abs(x))); agreement with E4's `tod_deseason_atr` is reported where ARCH = E4 (1h) (ARCH §20.2 R-32: per-session slot means, table from bar 13, latched WARMUP, Hys-B fed π masked until warm);
    - the tercile series equals E1's tercile code;
    - wV per `syminfo.type` and `syminfo.volumetype` equals MATH F-22 (the E10 G1 table as corrected by E10 R10), including "economic"/"fundamental" → 0 and an unlisted type → 0.6.
  - **User compile checkpoint 1** (recommended): paste S9 into TradingView, compile, and report any error. Fix before S10.
- **Split point:** M09 + M16 (S9a) | M10 + M11 + M15 (S9b).
- **Rollback:** revert.

### S10 · M17 DOL Ranking, prior tables, horizon and mode (≈ 500)

- **Read:** ARCH §8 (whole), §17.3, §12.4 (challenger row), §3.3 edges E-1 (read API stub) and E-7.
- **Rulings 2026-12-11 (ARCH §20.2 R-70…R-92):** when `bestUp`/`bestDn` replace S2's interim selection, the built M04 trim (S7) reads them as M17 left them at the end of the previous engine bar (edge E-7, R-71); comparisons follow TradingView's nine-digit operator rule with no Pine change, and the DS equality fix is an operator (R-72).
- **Add inputs:**
  - Horizon (Auto | 20 | 40 | 60 | 80 | 100 | 120; Custom adds 5 and 10), with Auto = 60, or 20 on 15m-30m. One constant `options` list holds all eight values (Pine cannot change options by another input); 5 and 10 take effect only in the Custom style, else 20 with the amber note (ARCH §17.3);
  - Operating mode (BALANCED / FAST).
- **Derived constants:** S_p, W_g, W_cal, W_blk, the anchors, d_app.
- **The prior:**
  - cell selection (𝒞, 𝒢, H);
  - the RESEARCH 5m-like coefficients as constants (EQIDX/ENERGY, chart TF ≤ 15 min, H = 60);
  - p₀ via a new uncapped `f_p0(d, H) = 2·f_phi(−d / (0.625·math.sqrt(H)))` (ARCH §8.2). **Not** v2 `f_pot`: it caps at 0.95 (ties near targets in the rank, clips the DS logits, breaks gate clause (b)), and its `sig` argument is per bar, so σ = 0.625·√H would be scaled by √H twice (MATH AI-4);
  - `f_pPrior(d, lvr)`;
  - a `VALIDATED` table structure with zero rows (a future export slot).
- **Ranking on the frozen prior only:** per-candidate `dAtr`, `dTk`, `pPrior`; the within-side rank; the best target per side; the challenger (FAST 1 bar / BALANCED 2); the leading destination; the Approaching derived state (`pPrior ≥ 0.5` on every pool object in 4/5; the d_app clause only as a guard for na `pPrior`, counted; ARCH §20.2 R-17). Eligible states {4, 5, 6, 11}, retention while 0 ≤ d ≤ 6.6 (d = 0 included), ties by d then key, `leadSide` per MATH F-31 (ARCH §20.2 R-15, R-16, R-17). `tgtChgWhy` codes 1-7 (ARCH §20.2 R-21): a state exit is coded by its transition, 2 lifecycle (7b, 8, 12, or 13 by segment break), 3 ejected (13), 4 trimmed (14); 5 is the d band only (`st` still in {4, 5, 6, 11}, d outside [0, 6.6] or na); a state exit and a d exit on one bar take the state exit's code, and a removal with a replacement on one bar is coded by the removal (ARCH §20.2 R-62). The prior cell is evaluated per bar (lvr na → p₀ on that bar, flip counted, ring kept; ARCH §20.2 R-22). M17 writes `RC_APPROACH`, `RC_IMMINENT`, `RC_FRESH` (from M12 `tdIdx`; a level's day is tdIdx(confT − 1 ms), ARCH §20.2 R-84), `RC_PRIOR_SWEEP` and `RC_ROUTE_*` (ARCH §20.2 R-14).
- **Draw Score:** the ring of one slot per `bar_index` in [t − 499, t] × 2 sides after warm-up (skipped bars and sides without T leave empty slots; bar t included; η* = logit(clamp(pPrior)) in both cells; DS rounded half up; ARCH §20.2 R-18), a sorted mirror updated every bar, DS per side as #{x ≤ v} = i + 1 if the element at i = `array.binary_search_rightmost(sorted, v)` equals v, else i (ARCH §8.4), and "DS —" below 100 values. `array.binary_search_leftmost` alone returns "last element below v, or 0" and is off by one (DOL AI-6).
- **Classic zone challenger** (2 bars, any mode): its counter lives in the M17 state object and is updated here, in the engine (ARCH §13.2).
- **ETA50** from p₀ over the grid, on every engine bar, shown in Detailed/Debug only. Coded as the grid int, 999 for "> 120 bars" (a censored label: never averaged or plotted as bars, shown as "> 120 bars") and na with no target; parity compares the code exactly (ARCH §20.2 R-63). First-touch geometry (`f_raceH` with μ = 0) on the last confirmed engine bar only, on the raw d of both T. `dTk` = round(abs(P − C)/mintick); `imPark` is never ranked (ARCH §20.2 R-19).
- **Challenger** as the pure function MATH F-30b; export the rank-1 candidate's key and `pPrior` per side (ARCH §20.2 R-23).
- **M21 read API stub:** `f_shift(bucket)` returns 0 until S12, and `f_isK4()` returns false.
- **Replace** S2's interim selection: v2 `activeId`/`activeLv` become `bestUp`, `bestDn` and `leadSide`.
- **Interfaces:** `bestUp`, `bestDn` (`Liq`); `leadSide`; `dsUp`, `dsDn`; `pDispUp`, `pDispDn` (= prior until S12); `etaUp`, `etaDn`; `ftUp`, `ftNeither` (last bar); H constants.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - `pPrior` debug plots equal the Python formulas (E3 B.7 and p₀) to ≤ 1e-9 on exported candidates;
    - unit asserts: the RESEARCH curve crosses 0.5 at 3.40 ATR at lvr = 0; p₀ crosses at 0.42156·√H (ARCH §20.2 R-37); p₀(0.25, 60) = 0.959 (> 0.95, proving the prior is uncapped); Π(1, 2; 20) = 0.659 ± 0.002 (D2's series check);
    - DS equals a brute-force count over the ring on every bar (0 mismatches, ties included);
    - a PineTS unit test of `array.binary_search_rightmost` with the equality fix: value absent, duplicates, below the first element, above the last (ARCH §20.2 R-18);
    - **challenger replay:** the exported T sequence equals the MATH F-30b replay from the exported rank-1 keys and `pPrior` (0 mismatches, both modes) (ARCH §20.2 R-23);
    - parity with `apex/APEX_TESTS/phase5/ref/ref_s10_prior.py` on the exported plots, its retention rule set to include d = 0 (ARCH §20.2 R-16);
    - an assert that within-side rank order = distance order on every bar holds (0 violations);
    - DS ∈ [0, 100];
  - G5 IDENTICAL on target and DS plots;
  - the S9 start-point probe and evaluator (ARCH §20.2 R-67) are carried to the ranked targets, with per-side selection inputs (T₊ and T₋, each side's nearest in-band candidate and challenger) and per-side near-set exports; ATR-unit distances get the seed-law class (R-68);
  - a T5 start-point run shows DS identical after 513 + 500 bars on NONE charts; on RESEARCH charts the ES 5m run uses skip ≥ 1,000 **and** compares DS from bar 1,349 of the later run, in every mode; a DS difference before bar 1,349 is reported, one at or after it fails (lvr's ATR100 seed decays as 0.99ⁿ, and with the challenger T itself depends on the start: on the ref_s10 surrogate, "from bar 1,349" alone fails BALANCED at skip 250 and "skip ≥ 1,000" alone fails FAST; ARCH §20.2 R-24, R-61). Another RESEARCH chart states its bound from a ref_s10 run first. **As completed by ARCH §20.2 R-94 (VALIDATION_PLAN DEV-53):** a difference at or after the bound is attributed, not a failure, when the ring class attributes it: DS takes T's R-67 verdict through the ring, checked by clauses C1-C4 (ring parity, η* parity, the T verdict, and the exact counterfactual with the attributed T slots substituted). The ES 5m run adds the prime skip 1,009, both modes. The planted controls PC-DS1…PC-DS6 must each be detected first, with their twins passing (STEP_LOG "ARCHITECT RULING R-94 (2026-12-11)").
- **Split point:** prior + horizon + ranking (S10a) | DS + ETA + first-touch (S10b).
- **Rollback:** revert.

### S11 · M20 Forecast: cone, coverage, Expected Path (≈ 450)

- **Read:** ARCH §9 (whole), §13.5 (polylines), §16.4.
- **`QBuf` type** (an E14 P2 port) and the 24 rings (8 anchors × 3 terciles, capacity 33·H):
  - appends with the HOLE skip (GAP windows kept, ARCH §9.2; FORECAST FI-1, RT_math);
  - sorted mirrors at k = H only, with Hazen quantiles;
  - the other anchors sorted on the last bar;
  - √k interpolation.
- **Cone status machine:** NORMAL / PROVISIONAL / NONE / U0, with the 15m-30m cap beyond H = 20 and the CME cap (asset class EQIDX or ENERGY, chart TF 5m to 1h, H ≥ 40 → PROVISIONAL with "range provisional beyond 40 bars on CME 5m-1h (E17)" and no coverage claim; ARCH §6.3). Both caps are one constant block each so a VP-D4 lift per root and TF is a one-line change. U0 = the current tercile's ring has n_eff < 10 while the pooled count reaches 10 (ARCH §6.3; a tercile warm-up trigger never fires, because rings receive no appends while g is na).
- **Coverage ring:** τ-keyed origins every S, frozen (q10, q90), scored at t + H.
- **Also:** the Wilson interval with z = 1.959964 (ARCH §20.2 R-87); FQS; M_{H,g} and EM_H (with the 0.42156·√H fallback, ARCH §20.2 R-37); the Expected Path ≡ C_t; plots 13-14 in U0 = the pooled band (= the drawn polygon) from the three k = H mirrors (ARCH §20.2 R-36). The design-silent choices of `ref_s11_cone` §5 are adopted (ARCH §20.2 R-38).
- **Rendering:** path and cone polylines rebuilt only on a signature change at `islastconfirmedhistory or (islast and isconfirmed)`, plus the path-end label. Grey for now; the colour is wired in S17. *(R-106: grey for good; S17 puts the path, cone and path-end label behind ② toggles that default OFF.)*
- **Remove:** v2 `f_reachD`/`f_reachClass` (L1447-1462).
- **Interfaces:** `coneQ(k, tau)`; `coneStatus`; `nEffH`; `EM_H`; `M_Hg`; `covHat`; `fqs`.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - q10/q50/q90 at k = H equal E1's U3 Python band code (`apex/validation/python/experiments/E1_forecast_paths/e1_eval.py`, same ring contents) to ≤ 1e-9 ATR on NQ 1h and ES 5m;
    - **A-19 parity:** k = H quantiles from the incremental mirror equal a full re-sort on every bar of a 3,000-bar window;
    - the Pine's full-history coverage equals `ref_s11_cone` exactly; NQ 1h at **H = 20** (uncapped) is within 3 pp of 0.80 (reference 0.780), reported with Wilson on n_eff; NQ 1h at H = 60 (0.736, A-44-capped, no coverage claim) and NQL_1h at H = 60 (0.789) are reported, not gated (ARCH §20.2 R-35);
    - status changes occur at the bar counts predicted by ARCH §9.2 (± tercile variation; reported) where no cap applies (NQ 1h at H = 20; BTC 1h at H = 60);
    - **caps:** on ES 5m and NQ 1h at H = 60 the status stays PROVISIONAL with "range provisional beyond 40 bars on CME 5m-1h (E17)" at every n_eff ≥ 10, and with "Range needed for markers = Full" no marker appears there (*R-106: this clause binds nothing; markers and that input are removed*); on ES 5m at H = 20 and on BTC 1h at H = 60 NORMAL is reached at n_eff ≥ 25; on a 15m chart at H = 40 the 15m cap text shows;
    - the polyline rebuild count ≤ the number of signature changes;
  - G5 IDENTICAL on the q10/q90 plots.
- **Split point:** rings + quantiles (S11a) | coverage + FQS + rendering (S11b).
- **Rollback:** revert. If PineTS time exceeds 2× S10's, apply ladder rung 4 (6 anchors) and record it.

### S12 · M21 Calibration: probes, block ring, OE50, gate; v2 ledger removal (≈ 600)

- **Read:** ARCH §10 (whole), §3.3 edge E-1, §13.6 (the Reach note), §15 rule 12, §17.5 (group ⑪: the level learner and W_cal), §20.2 R-89, R-103…R-106; DOL §10.4-§10.5; BUILD_PLAN §2 "R-106 dead-code register".
- **R-106 (2026-12-16):** the scope is unchanged. Every item below was checked against the user decision, and none is marker-only. The step also takes the v2 accuracy-ledger removal from S15 (removed), together with the dead helpers of the register.
- **Rulings 2026-12-11:** one gate per H on the O5 window; clause (f) grades the role-1 subset; O1 reads the O5 shift (ARCH §20.2 R-89). The ref_s12 readings in R-89 are adopted: n_b and deff of the last gate evaluation; the probe window bar₀ + 1…bar₀ + H; clause (e) on M09's Phase A tercile of bar t.
- **Rulings 2026-12-12** (ARCH §20.2 R-103, R-104, R-105; VALIDATION_PLAN DEV-55): tools only, no `.pine` change. This lands before **S16's** milestone, which reads the ring class.
  - `t5/t5_eval.py` derives the ring bound b from the declared prior-cell static clause and the skip. A RESEARCH pair below skip 1,000, a file with no stated bound, or a mismatched `--ring-from` is an input error.
  - It gates η*-against-target presence inside C1.
  - It reads R-67's tail and cap only on pairs over the whole milestone file. Elsewhere the result is NOT APPLICABLE, never PASS, and the break-even lengths are printed.
  - It labels the window assert, the no-sigma count and "last attributed ≤ last Σ + 499" as checker sentinels or reported.
  - `t5/mk_controls.py` names C1 for PC-DS5, and `test_t5_eval.py` / `test_mk_controls.py` cover each case.
- **Tools work first (S12a, before the first debug plot; never the `.pine`; added 2026-12-17, round 2):**
  - `reality_apex.mjs` makes the transient cap step-dependent, as §1 sets it. Today `PARITY_LIMIT = 31` is a constant (L61) and RC-PLOT, which always blocks, fires above it (L316); the S11 file reports 31 of 31, so S12's first debug plot would fail G1. The limit becomes 31 for `--step` ≤ 11 and without `--step` (the lint self-test's `reality_bad.pine` has 32 "PARITY" plots and expects 2 RC-PLOT findings), 42 for `--step` 12-19 and 0 for `--step` ≥ 20 (S20 removes every transient). The RC-PLOT message and the plot-count line print the limit that applied and its step;
  - `lint_selftest.sh` adds a control with 43 "PARITY" plots and ≤ 64 plot counts in all, which must give exactly 1 RC-PLOT finding with `--step 12`, and a twin with 42, which must give 0 with `--step 12` and 1 with `--step 11`;
  - S12's debug plots are titled "PARITY S12 …", because `reality_apex.mjs` counts only titles that start with "PARITY". Each title ends with its type tag (ARCH §7.2; L-TAG, Acceptance below). The seven that the checks read are named exactly, so that G5, `ref_s12_calib.py` and L-TAG read the same titles: "PARITY S12 n [L1]", "PARITY S12 k [L1]", "PARITY S12 S [L2]", "PARITY S12 V [L2]", "PARITY S12 pDispUp [K3·L4]", "PARITY S12 pDispDn [K3·L4]" and "PARITY S12 k4On [L4]". Counts are L1 (as "PARITY S10 ringN [L1]"), window sums L2, `pDisp` K3·L4 (as "PARITY S10 pUp [K3·L4]"), and the gate state L4 (as "PARITY S10 flags [L4]"). Any of ref_s12's optional columns (G, nBlk, pend, disc, deff, gate) uses at most the 4 remaining slots, under the same pattern: "PARITY S12 <usage-card name> [tag]" (added 2026-12-17, S12 readiness finding S12-1);
  - `ref_s12_calib.py` reads the tagged titles. Today `_plot` (L1685-1690) matches a title only exactly, against the untagged `PLOT_SPEC` titles (L244-256) and `scan_percent`'s k4 titles (L1913), so "PARITY S12 n [L1]" would leave the four required columns MISSING. A title now matches when its text before " [" equals a listed title. `--hole-from` keeps taking a full title. The usage card §2.2 says this. A unit test in `test_ref_s12*` reads a run whose plots carry tags. The changed file's SHA-256 goes into `STEP_LOG.md` with the others (added 2026-12-17, S12-1);
  - `gate_steps.conf` gains an S12 line (appended: the file never edits an earlier step's line). G5 adds "PARITY S12 pDispUp [K3·L4]", "PARITY S12 pDispDn [K3·L4]" and "PARITY S12 k4On [L4]" (this card's "G5 IDENTICAL on `pDisp`/`k4On`"); every other field is S11's;
  - the SHA-256 of the changed tool, the self-test and the controls go into `STEP_LOG.md`.
- **Probes:**
  - the `Probe` type;
  - issue on τ mod S_p = 0 after warm-up: the nearest **eligible** candidate (states 4, 5, 6, 11) per side per bucket;
  - role 1 = T_σ while it is eligible. In T_σ's bucket the probe is T_σ, also during a challenger period and when a nearer candidate is in that bucket (ARCH §20.2 R-64). There is no role-1 probe while T_σ is none or outside [0.25, 6];
  - frozen `pDisp` (the O5 shift at b(d̃)) and `pPrior` (ARCH §20.2 R-20);
  - a FIFO pending queue ≤ 14·(⌈H/S_p⌉ + 1) (worst 210 at H = 40); each probe stores its issue `bar_index` bar₀;
  - **O(1) resolution** with global hiH = `ta.highest(high, H)` / loH = `ta.lowest(low, H)` when `bar_index` − bar₀ = H (bars, not τ). After a bar on which the engine did not run, the first engine bar reads hiH[j′ − H] (≤ 400, else discard). Windows holding a HOLE are discarded and counted; GAP windows are kept (engine step E2; ARCH §10.2; FORECAST FI-1, RT_math).
- **Block ring** (ARCH §6.1, §10.4):
  - a flat array with a stride of **144** (142 statistics + the first and last issue `bar_index`);
  - block index = floor(τ₀ / W_blkτ), with W_blkτ = ⌈W_blk / ρ_tpl⌉ and W_blk floored at ⌈W_cal / 250⌉;
  - B_max = ceil(W_cal / W_blk) + 3 ≤ 253. A full ring evicts its oldest block (counted), so the array never exceeds 36,432 floats;
  - window membership by bar stamps.
- **ref_s12 D1-D13 and the literal OFF slope bound 1.33 are adopted.** They cover:
  - block creation and closure, and window exit;
  - ē and V, updated on bars with ≥ 1 record;
  - the slope refresh on τ mod 50, the span, and late-before-HOLE;
  - the bin formulas and the (e)/(e′)/(f) edges;
  - comparisons by TradingView's nine-digit operator rule (ARCH §20.2 R-72 supersedes D11's raw gate comparisons; the Pine is unchanged);
  - ρ_tpl = 1.0 without a template, and B_d rounding.
  Ring saturation and `k4On` flicker are reported (ARCH §20.2 R-40).
- **Running sums:** one 142-value window accumulator, plus running Σ S_g², Σ S_g·N_g, Σ N_g² per variance group. Add on resolution, subtract on eviction, with an optional full recompute at block close (ARCH §10.4). There is no per-resolution pass over the ring.
- **OE50:** shifts with m = 50 and the weighted PAV (weights 50 + n_b) applied to the seven shifts (ARCH §10.3); `pDisp`.
- **Drift audit:** S₀ and V₀.
- **The gate** (one per H, on the O5 window; R-89):
  - clauses (a)-(f) and the off-hysteresis, which give `k4On`. Clause (g) is evaluated per bucket (`k4G`, Interfaces below): it grades the displayed target, so it enters only the Reach values, never `k4On` (ref_s12 `evaluate_gate` / `clause_g`; SUT-R `sutr_calibration` AC-5);
  - deff;
  - the normal-mixture CS u(v) (ρ = 10, α = 0.05);
  - the binned logistic slope (20 logit bins, IRLS every 50 bars);
  - the K4 interval max(5 pp, 1.96·√(deff·p(1 − p)/n_b));
  - the ECE readout with its noise floor (readout only).
- **Wire the read API:** `f_shift`, `f_isK4` (E-1).
- **Inputs: M21's two in group ⑪** (ARCH §17.5 ⑪, within R-106's "⑪ Advanced (8) unchanged"; added 2026-12-17, S12 readiness finding S12-2). Before this step the `.pine` has only the constant `H_WCAL` (L878), with no input, and no other card creates either input. Both go in `G_ADV` (L669) with `display = display.none`, a tooltip, and `minval`/`maxval` on the number:
  - **calibration window W_cal**, Auto (default) or 5,000-20,000 bars (ARCH §10.4: "The input range is 5,000-20,000"). The form is an Auto/Custom switch plus an `input.int` with `minval = 5000`, `maxval = 20000` and `active` = Custom. The effective W_cal is `H_WCAL` under Auto (max(10,000, 1,300·S_p)), else the input. It feeds every W_cal reader in §10.4: W_blk = max(2H, min(max(4H, barsPerDay), W_cal/25)), the floor ⌈W_cal/250⌉, B_max and window membership (bar_index − lastIssueBar ≤ W_cal);
  - **level learner**, Auto (default) / On / Off (ARCH §10.3). Auto follows §10.3: ON for every cell at launch, because every cell is NONE or RESEARCH, and for a future VALIDATED cell only once the drift audit fires. On is always ON. Off makes `f_shift` return 0, so `pDisp` = clamp(pPrior, 0.01, 0.99); probes, blocks, the gate and the drift audit still run on that `pDisp`. In this build, Auto and On give the same output;
  - with the defaults (W_cal Auto, learner Auto), every output equals that of a build without these two inputs, so the S11 bit-identity check below is unaffected. The stress run below sets W_cal, and VALIDATION_PLAN §4.1's variant V-LEARN ("level learner Off") sets the learner, by input title through run_pinets `--inputs`.
- **Remove:**
  - the v2 survival surface (`sUp`/`sDn`, `f_bump`, `f_surv`, `f_empPoT`, `f_potBase` are already gone at S11; confirm by grep);
  - **the v2 accuracy ledger** (from S15, R-106): `type Trial`; `openT` and its `for t in openT` edge updates in M04's re-anchor and M07's void merge; the arrays `stN`, `stK`, `stBars`, `stMae`, `ttHit`, `maeHit`, `roll50`, `dHit`; `f_openTrial`, `f_step`, `f_book`; engine steps "2 · grade open ledger records" and "20 · ledger"; the inputs `useLedger` and `warmup` and the group "Accuracy Engine"; `hitOut` and the plot "Ledger hit rate [R]";
  - the no-caller helpers `f_pot`, `f_expPhi` and `f_wilson`. Keep `f_wilsonZ` (M20) and `f_race` (called by `f_raceH`). `f_logit` and `f_sigm` stay only if this step's IRLS calls them.
  - `f_invalidation` stays until S17 (its last caller is the v2 renderer). The bounded random-level baseline returns in S19.
- **Interfaces** (the Reach values are named here so that S16b's probe, S17's data window and both labels read one value; added 2026-12-17, round 3, V2-M4):
  - `pDispUp`, `pDispDn`: built at S10 (L5778-5779, through `f_pDisp` at L4733-4734) as clamp(pPrior(T±) + `f_shift`(b(d̃±)), 0.01, 0.99), with b(d̃±) = `f_bucket(f_dt(m17.dUp))` / `f_bucket(f_dt(m17.dDn))` (ARCH §10.3; the O5 shift of bucket b(d̃), R-20, R-89). S12 changes only `f_shift`'s body (stub L4717-4718), so these lines become the OE50 values without an edit;
  - `k4On`: the one gate per H (R-89), clauses (a)-(f) with the off-hysteresis. `f_isK4()` returns it (stub L4720-4721). At S12 the transient "PARITY S12 k4On [L4]" exports it. The permanent data-window plot `K4 gate on [—]` (ARCH §13.6 table row 18; position 14 of R-106's 14-plot order; R-49) is created by S17, not here, so S12 spends no permanent plot count on it;
  - `k4G`: clause (g) per bucket b = 1…7, n_b/deff ≥ 150 with n_b and deff of the last gate evaluation (ARCH §10.5 (g); R-89);
  - **`reachUp`, `reachDn`, the Reach values** (read by S17's data-window plots `Reach ▲ H [K4·L4, na until calibrated]` / `Reach ▼ H …`: ARCH §13.6 table rows 9-10, positions 8-9 of R-106's 14-plot order; S12 creates no Reach plot): `reachUp` = `pDispUp` when T₊ exists, `k4On` holds and `k4G` holds for b(d̃₊); otherwise na. `reachDn` is the same with T₋, `pDispDn` and b(d̃₋). This is DOL §10.4's rule ("a K4 number is shown for candidate i only when the gate is ON and clause (g) holds for b(d̃_i)") and SUT-R's `sutr_engine._reach` (record fields `reachUp` / `reachDn`, ECR-1), so no formula is new here. They are computed at global scope beside `pDispUp` / `pDispDn` on every bar, from the state of the last engine bar (held on the unconfirmed bar, ARCH §4.3 V5). They are never K3: a K3 value is never exported as a number (ARCH §13.6);
  - `k4HalfUp`, `k4HalfDn`: the interval of MATH F-53, max(0.05, 1.96·√(deff·p(1 − p)/n_b)), with p the side's Reach value, n_b of its bucket and deff, both of the last gate evaluation (SUT-R AC-4); na where the Reach value is na;
  - gate clause states (bools); `oeShift[7]`; `driftFired`; `calN`, `calDeff`.
- **Acceptance:**
  - G1-G6. The plot count is ≤ 64 with ≤ 42 transient parity plots (R-106). Transient plots are listed by name.
  - **behavioural:**
    - **the ledger removal changes nothing else:** every plot that exists at S11 and that S12 keeps is bit-identical to the S11 snapshot's run on NQ 1h, ES 5m (8,000 bars) and BTC 1h (8,000 bars); only "Ledger hit rate [R]" is removed. S12 retires no S9-S11 transient plot: the 31 transients of S11 plus S12's own debug plots stay ≤ 42, so S12 has at most 11 debug plots. If one must be retired anyway, it is listed by name in `STEP_LOG.md` and left out of this check, and any milestone use of it is moved to the probe first. S12's debug plot titles carry a type tag, as the S9-S11 parity plots do ("PARITY S9 vState [L4]"), because L-TAG blocks from S17 while they exist; the titles are the ones S12a names, which `ref_s12_calib.py` reads after its S12a change. The ledger fed only `hitOut`;
    - `lint_apex.sh --report L-WORDS` shows no "Accuracy" finding;
    - probe outcomes y equal a Python brute force (max high or min low over (t₀, t₀ + H]) for every probe on NQ 1h (0 mismatches);
    - per-bar debug plots of n, k, S and V over the window ("PARITY S12 n [L1]", "… k [L1]", "… S [L2]", "… V [L2]") equal a Python recomputation from the exported probe stream (relative error ≤ 1e-9; `ref_s12_calib.py check`). This also checks the running sums against a full recompute;
    - memory and time stress: Custom H = 5 with W_cal = 20,000 (the ⑪ input above, set to Custom 20,000 through `--inputs`) on a 4h and a daily series runs without a collection-size error, and the block ring never exceeds 253 blocks;
    - **skipped resolution bars:** a run on a data copy in which selected resolution bars have open = NaN (`ref_s12_calib.py skipdata`, mode "open"; close is kept, so the row stays) makes `dataOK` false on those bars (L2627), and the engine block (L4939) skips them. Their probes resolve late on the first later engine bar, with the shifted read hiH[j′ − H] / loH[j′ − H] (a lag over 400 is discarded as late), and match the Python brute force (`resolve_probes`, 0 mismatches). Deleting CSV rows does not do this: the engine runs on every remaining confirmed bar with `dataOK`, so a deleted row only shifts `bar_index` or, past 4 h, opens a HOLE (added 2026-12-17, S12 readiness finding S12-5);
    - **HOLE windows:** a probe whose window (t₀, t₀ + H] holds a HOLE bar (L2597: a gap > 4 h that the template's breaks do not explain) is discarded and counted (the "disc" column, 1,000 × HOLE discards), never resolved late, as `resolve_probes` predicts (status 2). NQ 1h holds HOLE bars (5 under the reference's template rule: `ref_s12_calib.md`, "Key statistics"), so the 0-mismatch NQ 1h run above, which compares every probe's status, exercises this case;
    - an assert shows that no probe contributes before t₀ + H;
    - a runtime scan of every label text in the harness JSON shows "%" only where `k4On` is true or the number is R (the coverage readout);
    - **T5 start-point:**
      - `pDisp` is identical for skips 250 and 1,000 once both runs hold ≥ W_cal + H + 513 bars (+ at most one block of alignment).
      - `k4On`, S, V and the logit bins are declared history-dependent (they sum `pDisp` frozen at issue). They are reported, with identity required only where both runs hold ≥ 2·W_cal + H + 513 bars before the compared window (ARCH §20.2 R-39).
      - Use `NQL_1h.csv.gz` (17,488 bars) at H = 20. `NQ_1h.csv.gz` has only 6,271 bars, fewer than W_cal + H + 513 + the 1,000-bar skip = 11,533 even at H = 20 (W_cal = 10,000 for every H < 90), so on it the test could never run (RT_pine; VALIDATION_PLAN AI-V6).
      - If the pools differ between the two runs, report the pool difference first (ARCH §10.4 caveat);
    - gate clause states on NQ 1h and BTC 1h over time are reported (an availability preview for P6-P1; no pass threshold here);
  - G5 IDENTICAL on `pDisp`/`k4On` (the three titles named in S12a).
- **Split point:** the `reality_apex.mjs` change, its controls, the `ref_s12_calib.py` title match and the S12 gate line first, then probes + blocks + OE50 + the two ⑪ inputs + the ledger removal (S12a) | gate + intervals + readouts + the R-103…R-105 tools work (S12b).
- **Rollback:** revert. If the block ring breaks memory or time, halve B_max by doubling the W_blk floor and record the change.

### S13 · M22 Risk Assessment (≈ 400) · **REMOVED by R-106**

> **REMOVED by R-106 (user decision 2026-12-16).** Do not build this card. The user removed the stop and reward-to-risk maths with BUY/SELL, and every M22 output fed M23 or a marker display (ARCH §3.1 row 22, §11, §20.2 R-106).
> - **Re-homed:** none. M14's `evTierB` and the N4 name and minutes (R-85) are dropped. `tickVal` and `dqTV` go in S17.
> - **Kept:** M12's `thinWin` and break plan keep their registry rows FX_THINW and FX_BRK.
> - The card is kept below for the record only.

- **Read:** ARCH §11 (whole), §12.3 (order); ARCH §20.2 R-75, R-76, R-85, R-88. The survival term is computed on every engine bar where its inputs exist (ARCH §20.2 R-43 D7).
- **Inputs:** cost source (Auto preset / Manual), scenario (LOW / BASE / STRESS), spread, slippage, fees, percent fee (bp per side), thin multiplier; the four Manual inputs default to 0 (minval 0; ARCH §20.2 R-75), sizing basis (Risk-based / Fixed contracts).
- **Cost:** presets by `syminfo.root` only when `syminfo.type == "futures"` (ES 2.46, MES 3.46, NQ 3.65, MNQ 6.14, YM 3.15, RTY 3.40, GC 3.13, CL 2.60 ticks round trip BASE) and the crypto preset only when `syminfo.type == "crypto"` (12.5 bp), labelled ESTIMATED; other symbols INCOMPLETE. In Manual mode the cash fee is divided by the tick value only for futures; every other type uses the percent fee. The thin multiplier applies only on the CME template (S6 `isCmeFut`). (E12 R10 pass 2: NYSE:CL got CL futures costs; EURUSD Manual cost 5.76 price units; BTC 13.75 bp.)
- **Structural stop:** the nearest opposite-side candidate in {4, 5, 6, 11} of a point kind (not KD 2-5 or 10; parked zones are not in the pool) with b ∈ [0.5, 8], ties by key (ARCH §20.2 R-88); INCOMPLETE otherwise. The v2 1.5-ATR fallback in `f_invalidation` (L1465-1487) is removed.
- **Ratios:** CRR; survival N(k) via `f_raceH` with μ = 0 and σ1 = 0.625 for the breaks from S6 (a break belongs when B_e ≥ `time_close`_t and B_s < the horizon end; a break before the entry bar, or in progress at the decision close, has k = 0, N = 1; k_b in trading time; the horizon end is the open of the time-exit bar (the emission bar + H) in trading time, so a listed break has k_b ≤ H − 1 from the entry bar and a break that starts inside the time-exit bar or at its close is not listed, as the built S6 `brk*` already do with k ≤ `hPlan` − 1; ARCH §20.2 R-26, R-27, R-66), giving CRR′; CRR′_fix = (c + S·Σ N·g)/(1.9·A) for fixed-contract sizing with the CRR bands (ARCH §11.2, A-21; RT_math); CMR (readout only); CMR_H; RR gross/net; BE; drag = −CRR in the O7 unit and the separate gap-risk readout gap_R = CRR′ − CRR (ARCH §11.2; RT_math pass 2: the break term has zero expectation under O7's symmetric gap fills, so it is a tail, not a drag); L_real.
- **Events:** tier-A/B checks on the decision and entry bars. The POOR part is half-open [e − pre, e + 15 min); M14 exports per interval the highest tier, a tier-B flag `evTierB` and the N4 event's name and signed minutes, and S13 adds them to the built M14 export if S6 lacks them; the MARGINAL reason is the first item of §11.3 rung 5 that holds (ARCH §20.2 R-85). `time_close` is Pine's, the same in M01, M12, M14 and M22 (R-76).
- **`tradeState`** per side, using the ARCH §11.3 ladder with reasons; no session template → INCOMPLETE "gap risk unknown: no session template" (N2) with CRR′, CRR′_fix and gap_R na (ARCH §20.2 R-42).
- **Parameter readings** (ARCH §20.2 R-43): preset components per MATH F-56 (EX-08 = their 2-dp rounding); Manual costs as entered with the scenario input inactive; the Manual percent fee per side in bp (c adds 2·bp/10⁴·C); Manual with c = 0 on the symbol is INCOMPLETE "n/a: enter costs" (N2), the cash fee counting only on futures (ARCH §20.2 R-75); BALANCED k = max(0, k_FAST − 1); no target → INCOMPLETE (N9); RR_g and gap_R computed with cost INCOMPLETE.
- **Read API** `f_crrP(side, S, D)` (D: the target distance, added by ARCH §20.2 R-88) for the placebo permission (ARCH §20.2 R-48).
- **Interfaces:** `stopUp`, `stopDn`; `cPx`; `crr*`, `crrP*`; `cmr*`; `cmrH`; `rrG*`, `rrN*`; `be*`; `drag*`; `gapR*`; `tradeState*`; `tradeReason*`.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - CRR, RR and BE equal Python (E12 C1 formulas) on exported values (exact);
    - unit assert: a = b = 2, σ1 = 0.625, k = 24 gives N ≈ 0.07 ± 0.02 (continuous series);
    - on CME 1h at H = 60, the share of bars where the break term exceeds 0.05 R is reported (expected small; the blanket rule would block 100%);
    - the POOR share at the structural stop on ES 1m, 5m, 15m and 1h is reported beside E12 C2's ranges (51-80% / 22-49% / 10-27% / 2-14%), and differences due to the stop definition are explained;
    - an event fixture blocks the decision and entry bars exactly;
    - `--symbol EURUSD` (no preset) yields INCOMPLETE, and with Manual costs uses the percent fee (a small fraction of price, not E12's 5.76 price units);
    - a stock whose root is CL (`--symbol-info apex/validation/python/experiments/E12_tradeability/r10/r10c_sym_stock_cl.json`) yields INCOMPLETE and 𝒞 = OTHER, not CL futures costs;
    - BTC 1h with the Auto preset costs 12.5 bp BASE on every bar, including 16:00-18:00 ET;
    - on NQ 5m the 16:55 ET bar's CRR′ includes that day's halt with N = 1; a CME 4h bar whose close falls inside the halt counts that halt with N = 1 (ARCH §20.2 R-26);
    - a futures symbol with no session template (the EUREX fixture) yields INCOMPLETE "gap risk unknown" with CRR′ na (ARCH §20.2 R-42);
    - parity with `apex/APEX_TESTS/phase5/ref/ref_s13_risk.py` after its D5 and break-boundary follow-ups (hashes re-run).
- **Split point:** costs + stop + CRR (S13a) | breaks + events + ladder (S13b).
- **Rollback:** revert.

### S14 · M23 Signal state machine, scenario, reason codes, M19 tags (≈ 550) · **milestone** · **REMOVED by R-106**

> **REMOVED by R-106 (user decision 2026-12-16).** Do not build this card. M23 (checks, reason codes, persistence, BALANCED confirmation, scenario, markers, outcome tags) and M19 (setup tags) are removed (ARCH §12, §20.2 R-106).
> - **Re-homed:** the milestone gate (T5, the planted controls on the whole files, R-102…R-105, user compile checkpoint 2) goes to **S16**. The data-window plots 1, 2 and 17 are removed; S16 adds `DOL side` as the new plot 1.
> - **Dropped:** R-86's shock-validity flag (N6 only).
> - The card is kept below for the record only.

- **Read:** ARCH §12.1-§12.6, §6.3 (signal machine), §9.5.
- **Rulings 2026-12-11 (ARCH §20.2 R-74, R-85, R-86, R-92):** M23 reads M14 (row 23); N4 = any part of a tier-A window on the decision or entry bar; N6 fails while the shock test is not evaluable and passes with no shock on record, so M09's export must tell the two apart (if the built S9 does not, S14 adds the flag); the N0 text uses the bar counter while `bar_index` < 513, else M09's slot counter.
- **Rulings 2026-12-12 (ARCH §20.2 R-102…R-105; VALIDATION_PLAN DEV-55):** the milestone's planted controls (R-67's PC-1…PC-HD8 and, because DEV-53 gates DS at this milestone through the ring class, R-94's PC-DS1…PC-DS6, with PC-DS5 named for C1) re-run first on the whole `NQ_1h.csv.gz` and `ES_5m.csv.gz` files and on no other dataset, R-67's tail and cap are read only on pairs over those whole files (NOT APPLICABLE elsewhere, never a pass), and DS is read only through the ring class as S12 hardened it (b derived, the presence check in C1).
- **Q± checks** in the ARCH §12.3 order, with N0-N19 codes for the leading side.
- **Persistence:** the marked-level set (200 keys), the 6-bar cooldown per side, no new marker while that side's scenario is live.
- **Emission:** FAST emits at t. BALANCED: PENDING → the **E16 A.6 confirmation** at t + 1 (close beyond C_t in direction s; T and I untouched: BUY high < T and low > I; Q-Data and V still hold; tier-A check on t + 2; t + 1 must be an engine bar) → emit at t + 1; plus A_c ≠ −1 with A_c the raw consensus (na never abstains). Cooldown: `bar_index` t − last emission ≥ 6 at the qualifying bar. U0 fails N7 in both "Range needed" settings. `sm` is PENDING > LIVE > NEUTRAL; `checkBits` are evaluated completely; arming and confirmation may share a bar (ARCH §20.2 R-47).
- **Scenario:** the `Scen` record; display lifecycle TARGET (one-tick trade-through) / INVALIDATED (touch) / EXPIRED / REPLACED.
- **Pools:** the marker label pool (50) created in the engine block at the emission bar (basic "▲ BUY" / "▼ SELL" text; styling in S17); the outcome-tag pool (50) at resolution bars.
- **Input:** "Range needed for markers" (Provisional allowed / Full).
- **Data-window plots:** 1 (state), 2 (marker event), 17 (reason code: na on emission bars, N18 while pending, N19 while live; ARCH §20.2 R-47). M01Out exports `stdChart`; M14 exposes POOR vs MARGINAL per ARCH §11.3.
- **M19:** the setup-tag ring (reason codes only). Tag texts and tooltips carry no direction, edge or "higher probability" wording: E16 dropped 58 of 59 setup × TF cells, its one non-DROP cell (TC_RETEST 1h, INVERSE_CONTEXT) is significantly worse than matched random entries, and EX_STRUCT 15m's 2-4 pp hit-rate difference is a knife-edge DROP with no R edge (E16 R10.4-R10.6). Acceptance: a string scan of every M19 text finds no "BUY", "SELL", "edge" or "probability".
- **Interfaces:** `sgState`, `markEvt`, `scen`, `reasonCode`, `checkBits` (D/V/C/Q/M); the marker and outcome pools.
- **Acceptance:**
  - G1-G6 and the **milestone gate** (T5 on the marker-event and state plots, and on the stop and CRR′ plots 11-12 where they exist). The 2·H rule applies to unattributed disagreements only (ARCH §20.2 R-65, VALIDATION_PLAN DEV-49). The target plots follow R-67 and the ATR-unit float plots R-68 (DEV-50), with the planted controls re-run first and the prime skip 1,009. A marker disagreement is also attributed when its side's target disagreement on q or e is attributed by P, U or S (R-67). The attribution reads plot 17 and, through the probe or transient parity plots, the Hys-B state and the cone status of both runs; attributed disagreements are reported with their `bars_to_converge`;
  - **behavioural:**
    - **gate soundness:** an independent debug recomputation of every check shows 0 markers on bars where any check fails (NQ 1h, ES 5m, BTC 1h, FAST and BALANCED);
    - 0 repeated (side, key) markers over each run;
    - **BALANCED timing:** each marker sits exactly one bar after a qualifying bar where A.6 held, as a Python check on exported (bar, C, T, I) plots shows;
    - marker counts per 1,000 bars per dataset and mode are reported (a P6-M2 preview; no pass threshold here), with the reason-code histogram;
  - G5 IDENTICAL on the state and marker plots with `--alerts`.
  - **User compile checkpoint 2** (recommended).
- **Split point:** checks + reason codes (S14a) | persistence + BALANCED + scenario (S14b).
- **Rollback:** revert.

### S15 · M23 Ledgers, placebo, verdict, marker text (≈ 450) · **REMOVED by R-106**

> **REMOVED by R-106 (user decision 2026-12-16).** Do not build this card. The ledgers, placebo, verdict, O7 and the marker text and track record are removed with BUY/SELL (ARCH §12.7-§12.8, §20.2 R-106; VALIDATION_PLAN DEV-56).
> - **Re-homed:** the removal of v2 `Trial`, `f_openTrial`, `f_step` and `f_book` goes to **S12**, with the rest of the v2 ledger. Switching L-WORDS to blocking goes to **S16**.
> - **Dropped:** `f_fmtR`'s marker-record use. `f_fmtR` stays for the coverage readout (S17; R-41).
> - The card is kept below for the record only.

- **Read:** ARCH §12.7-§12.8, §7.1 (R formatting), §19.1 (provisional text).
- **Rulings 2026-12-11:** the placebo's cost permission calls `f_crrP(side, S = b·A, D = a·A)` with its own geometry (the F-65 medians, or 2.0 / 1.9 before 30 markers), so no slot is skipped for want of a target (ARCH §20.2 R-88); records closing on one bar enter the rings by (exit bar, open order), and plot 12 shows CRR′ under fixed sizing too (R-92).
- **The `Trade` type and the O7 engine:**
  - entry at the next open (FAST O_{t+1}, BALANCED O_{t+2});
  - an invalid fill (an entry open **at** or beyond I or T) is skipped and counted (ARCH §20.2 R-44);
  - stop by touch (gap at the open);
  - target by a one-tick trade-through (gap at the open: an open at or beyond T);
  - gap exits only on bars after the entry bar;
  - stop first when both trade on one bar;
  - time exit at the close of the emission bar + H;
  - cost charged once; R unit S = abs(C_decision − I);
  - no cut at holes; a trade open at the data end is PENDING; placebo levels not tick-rounded; an even median is the mean of the middle two; the mirror per MATH F-64 (ARCH §20.2 R-44).
- **Ledgers:** the marker ledger (ring of 300 closed), the mirror per marker, and the **placebo** every H bars (τ mod H = 0) in a hashed direction, with median geometry (2.0 / 1.9 ATR until 30 markers exist). The hash is MATH F-65's two-round quadratic hash modulo P_h = 67,108,859 (every intermediate < 2⁵³, exact in Pine's int and float); a linear congruential hash of τ is serially correlated on the arithmetic sequence τ₀ + j·H (MATH AI-9).
- **Statistics:** overlap-aware intervals; the **three-way verdict** (an anytime CS on block-aggregated marker − placebo **gross R** = net R + CRR_i (ARCH §12.8, MATH F-67; ARCH §20.2 R-45); the word gate n_eff,M ≥ 30 − 1e-9; ±0.02 R materiality; MDE; no words before 30 markers and 20 blocks).
- **Text:** the tooltip builder exactly per ARCH §12.7, with the tested-record sentences as constants: the E2 C3 sentence flagged `[provisional]` while [P-E2] is pending; the E17 T6 sentence unflagged (E17 VC) and in its corrected form (no positive net R in any of 32 cells, CI below 0 in 22; on 1h worse than matched random entries at H = 5, 20, 40, 120); the status-line text; the alert short form (used in S16; "no positive net R in 32 cells, CI below 0 in 22"). The E2 sentence reads "over 8 datasets (mostly NQ 5m and BTC 1h)" (ARCH §20.2 R-46). R values print through `f_fmtR` ("51% [40–62] · n 80"); `f_fmtProb` formats K4 only (ARCH §20.2 R-41).
- **Remove:** v2 `Trial`, `f_openTrial`, `f_step`, `f_book` (L392-412, 1548-1622).
- **Lint switched on:** L-WORDS (blocking for "edge", "win rate" and "accuracy" outside the verdict builder).
- **Interfaces:** `ledMark`, `ledMirror`, `ledPlacebo` (rings); `recordTxt`; `verdictTxt`; `markerTip(...)`.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - **O7 parity:** status, exit bar and net R of every marker and placebo trade equal an independent Python re-simulation of E17 T6's rules (port from `apex/validation/python/experiments/E17_horizons_targets/` or `R10_E16_setups/r10_resim.py` conventions) on NQ 1h and ES 5m: statuses, bars, counts and fills exact; net R and exit prices within 1e-9·max(1, abs(x)); per-bar Δ̂, h and n_eff,M within 1e-7 (PineTS stores 10 decimals; ARCH §20.2 R-45);
    - the placebo direction sequence is identical across start points;
    - every tooltip contains "not a trade signal" and "not an edge", the E17 T6 / E2 C3 / E16 sentences and no "%" outside R intervals;
    - the E17 T6 sentence contains "22" and "H = 5, 20, 40, 120", and no tooltip, alert or table text contains "32 of 32", "32/32" or "all 32";
    - no verdict words appear while n_eff < 30.
- **Split point:** O7 engine + ledgers (S15a) | verdict + text (S15b).
- **Rollback:** revert.

### S16 · M24 DOL alerts (≈ 350) · **milestone** (R-106: replaces S14's)

- **Read:**
  - ARCH §14 (with its R-106 note), §15 rules 8 and 10;
  - ARCH §20.2 R-5, R-7, R-19, R-51, R-61, R-67, R-68, R-69, R-73, R-74, R-85, R-90, R-92…R-95, R-102…R-106 (items 6, 8, 9 and 12);
  - DOL §5.4 (the lifecycle destinations; class 9 as amended by R-106 item 6);
  - BUILD_PLAN §1 (the milestone gate with the R-106 additions);
  - VALIDATION_PLAN DEV-47…DEV-58;
  - ARCH §20.2 R-122…R-141 (the S16 alert rulings, 2026-12-18: exact texts, keys, probe titles; this card carries each as exact text below);
  - the pre-built reference `apex/APEX_TESTS/phase5/ref/ref_s16_alerts.md` (usage card; §7 is how `behavioural/S16.sh` calls it).
- **Classes and triggers.** Eight classes, on confirmed engine bars only (R-106 item 6):

  | Class | Name | Trigger | Default |
  |---|---|---|---|
  | 8 | New DOL target | the shown target `dolLv` (T of `m17.czSide`, R-19), as (side, key) with key = (kind, keyTk, formT) (the T5 probe's "t5 T side" / "t5 T hid"; never the object id), differs from the last (side, key) class 8 announced. The last one resets to none on an engine bar with no shown target. The scope rules below apply: a change they hold back is announced on the first later engine bar on which it is still shown and the rules allow it (R-106 item 6 as amended 2026-12-17, round 2; VALIDATION_PLAN DEV-58) | OFF (user decision 2026-12-17, EP-5; ARCH top and R-106 amendment) |
  | 9 | DOL target reached | the shown target of the previous engine bar (T_σ(t−1), R-7) is traded through by one tick and leaves the live states {4, 5, 6, 11}: L6 (→ 8) or L7 (→ 7) for a point level, Z3 (→ 12, filled to its midpoint) for a zone. A Z4 crop (→ 11) is not reached. Built from the `tradedBest` path (`sweepAlert`, `bestToUp`/`bestToDn`) restricted to the destinations 7, 8 and 12; R-7's `tradedBest` flag is unchanged (R-106 item 6) | ON |
  | 10 | Liquidity sweep | M06's selected event of the side (R-5): `evReject` (→ 8) on an object ranked at t−1, `selRank` not na (R-51, R-92) | OFF |
  | 11 | Reclaim | M06's selected event of the side: `evReclaim` (→ 9; L8 or L10) (R-51, R-92) | OFF |
  | 12 | Accepted beyond | M06's selected event of the side: `evAccept` (→ 10; L9) (R-51, R-92) | OFF |
  | 13 | Tier-A event ahead | the first engine bar with 0 ≤ e − `time_close` ≤ max(30 min, chart TF), once per event; reads M14's `evT`/`evPtr` (R-85) | OFF |
  | 14 | Data quality warning | a subsystem of R-106 item 12 becomes DEGRADED or BLOCKED after being OK or WARMING on the previous engine bar; every subsystem counts as OK before the first engine bar; price and feed never raise it; once per transition, so a re-degrade alerts again | OFF |
  | 15 | New iFVG | v2 L2296, L2305 kept: an FVG closed through (not absorbed by `f_invert`). Side ▲ when the new iFVG lies above the close (an up FVG closed through downward, `close < z.bottom`), ▼ when below; one event per side per bar, the FVG with the latest `formT` (R-122) | OFF |

  Class 9 reads side σ(t−1), the `m17.czSide` of the previous engine bar: `s06.bestToUp` when σ(t−1) = +1, `s06.bestToDn` when −1 (R-125). Class 13 counts tiers A and A-FOMC, never B (R-141), and uses an event up on its first in-window engine bar, fired or held (R-128). Classes 10-12 name the object as shown at the previous engine bar (R-92) and do not depend on the shown DOL. DOL_V2_MIGRATION M154's, M190's and RP4's "v2 sweep alert → class 10" is superseded by R-106 item 6's erratum: the built `sweepAlert` path is class 9. Its S8 gate `bestLv.id == lastAnnId` (L5068) is dropped, so class 9 fires on the target shown at t−1 whether or not class 8 announced it, on the same bars as S17's "Reached ✓".

- **Bundled `alert()`:**
  - one per confirmed bar, in the order 8, 9, 10, 11, 12, 13, 14, 15, with `alert.freq_once_per_bar_close`;
  - every message follows R-106 item 6:
    - decisive words first;
    - "not a trade signal", never "edge" wording;
    - the type tag;
    - prices via `format.mintick` with no thousands separator, U+2212 for minus, ATR to 1 decimal, the New York clock;
    - a message that names a target carries its formation date (R-69), for example "APEX DOL ▼ new target · MNQ1! 5m · SSL 6853.50 · NY PM low formed 2026-01-21 · 1.8 ATR [L2] · not a trade signal";
    - a data-quality suffix when the worst subsystem of R-106 item 12 is not OK, in the chip's words (for example "· ◐ event risk unknown [L1]"; ARCH §14). The feed is excluded: `timenow` stays in the delayed-feed display (L-TIME), so no confirmed-bar message depends on it;
    - **exact lines (R-122…R-124, R-133, R-134; ARCH §20.2 has the reasons).** One line per class event, then ` · <worst words>` on every line when the worst subsystem is not OK (R-123); lines joined with "\n", none after the last; classes in the order above, inside a class ▲ before ▼, class 13 by event time, class 14 by j (R-124):
      - 8: `APEX DOL <g> new target · <sym> <tf> · <liq> <px> · <name> formed <date> · <d> ATR [L2] · not a trade signal` (A na: no ATR part, the level part ends `formed <date> [L1]`);
      - 9: `APEX DOL <g> target reached · <sym> <tf> · <liq> <px> · <name> formed <date> · traded through [L3] · not a trade signal` (destinations 7, 8); `filled to its midpoint [L3]` for 12; the level is T_σ(t−1) as shown at t−1;
      - 10: `APEX ▲ liquidity sweep · <sym> <tf> · BSL <px> · <name> formed <date> · traded above and closed back below [L3] · not a trade signal`; ▼: `APEX ▼ liquidity sweep`, `SSL`, `traded below and closed back above [L3]`;
      - 11: `APEX ▲ reclaim · <sym> <tf> · BSL <px> · <name> formed <date> · closed back below after closing above [L3] · not a trade signal`; ▼: `SSL`, `closed back above after closing below [L3]`;
      - 12: `APEX ▲ accepted beyond · <sym> <tf> · BSL <px> · <name> formed <date> · 3 closes above [L3] · not a trade signal`; ▼: `SSL`, `3 closes below [L3]`;
      - 13: `APEX tier-A event ahead · <sym> <tf> · tier <T> at <clock> NY [L1] · not a trade signal`, <T> = `A` or `A-FOMC`;
      - 14: `APEX data quality warning · <sym> <tf> · <what> [L1] · not a trade signal`, <what> = `non-standard chart type` (chart type → BLOCKED), `no current event list` (events → DEGRADED), `no volume data` (volume → DEGRADED); two subsystems moving on one bar give two lines (R-130);
      - 15: `APEX <g> new iFVG · <sym> <tf> · <bot>–<top> · gap formed <date> · closed through [L3] · not a trade signal`;
      - parts: <g> ▲ side +1, ▼ side −1; <liq> `BSL` for ▲, `SSL` for ▼, zones included (R-134); <sym> `syminfo.ticker`; <tf> from m = `timeframe.multiplier`: seconds `<m>s`, minutes `<m/60>h` when m % 60 = 0 else `<m>m`, then `<m>D`, `<m>W`, `<m>M`; <px> the level's P as "Target ▲/▼ price [L1]" shows it (classes 10-12: `s06.selPx`), and <bot>/<top> the gap's `oBot`/`oTop`, each `str.tostring(x, format.mintick)` with "-" replaced by "−" ("–" is U+2013, no spaces); <name> `f_levelName(kind, src, brk)` as S17's label shows it (classes 10-12: `s06.selSrc`, brk false); <date> `str.format_time(formT, "yyyy-MM-dd", "America/New_York")` (class 15: the FVG's `formT`); <clock> the event time as `"yyyy-MM-dd HH:mm"`, New York; <d> `str.tostring(math.abs(P − close) / A, "0.0")`, the "DOL Dist ATR [L2]" value, no sign;
      - the counters in the words print n = `bar_index`: "○ warming 0/513 [L1]" … "512/513", "○ volume warming 0/99 [L1]" … "98/99" (R-126); a string read, never a comparison (L-BIX);
    - the bundled `alert()` and the provisional-sweep `alert()` pass a message variable, which L-TAG (blocking from S17) cannot see into. Each call line carries `// apex-ignore: L-TAG message assembled from tagged texts; S16's string scan checks every message`. The v2 calls at L5853, L5856 and L5859 go (register); the provisional call at L5862 is rewritten under this rule.
- **Where:** the class flags and their bookkeeping (class 8's last announced (side, key); per class, the keys fired on the last 10 engine bars, the fires on the previous 4 and the held count) are set in the engine block at E16 (ARCH §4.2: E16 is M24, E17 is M26), from the last confirmed engine bar. Engine bars are counted with `m17.nEng` (L1192, advanced at L5511), never `bar_index` (L-BIX). The built object-id bookkeeping is replaced, not moved (R-106 item 6 as amended 2026-12-17, round 2): `annNow`, `annPend`, `lastAnnId` and `newDolEvent` (L3082-3083, L4900, L5593-5595, L5601-5602, L5843-5847) announce by object id, while class 8 is defined on (side, key) and its acceptance check reads the probe's key. They go to the dead-code register. `dolId` and its update (L5596, L5603) stay, because the "⊘ EJECTED" ghosts read it (L5379-5380, L5597-5600). The comment at L5838 ("S15 adds the chip and the alert suffix") is rewritten to say this; the one at L5843 goes with `annNow`.
- **Data-quality subsystem states (R-106 item 12),** built here because class 14 and the alert suffix read them:
  - six subsystems in R-73's slot order j = 0…5: price, volatility, chart type, events, volume, feed;
  - the built `dqData` (= max of OHLC, A and the bar-513 warm-up, L2630) is split into the price state and the volatility state (WARMING while the global `warm`, L2619, is false or `vState` = WARMUP; §13 reads `warm` and never compares `bar_index` with 513, so L-BIX stays clean); chart type reads `dqChart`; events read `evList` (DEGRADED when EMPTY or STALE; STALE = the last listed event time < the bar's `time`, the built S6 rule, R-131; with the default empty list the events subsystem is DEGRADED from the first engine bar and never WARMING, L2869, L5476); volume is new: DEGRADED when volume is unavailable (R-74: the feed weight `wFeed` is 0, `na(volume)`, or `noVol`, the 50-bar sum of nz(volume) = 0; L2993-2995), else WARMING while a new global `vWarm` = `bar_index >= WV_FROM` (99, L508) is false, else OK. `vWarm` is computed at global scope in §10 beside `wV` (L3000), as `warm` is in §07, so §13 reads only the flag and never compares `bar_index` with 99 (L-BIX). The FX_WV row's reasoned `apex-ignore: L-BIX` (L5487) covers only that registry row, never this state; the feed stays the realtime display flag `delayedLive`, OK in engine state;
  - `dqCode` = Σ_j c_j·4^j with `DQ_OK` → 0, `DQ_DEGRADED` → 1, `DQ_BLOCKED` → 2, `DQ_WARMING` → 3, feed slot 0;
  - the worst subsystem = the largest built constant (BLOCKED > WARMING > DEGRADED > OK). Ties go to the lowest j, except among DEGRADED subsystems, where the highest j wins (the feed on the live bar, then volume, then events): with the default empty event list the events subsystem is DEGRADED on every engine bar, and the lowest-j rule would hide a volume outage behind it for good (R-106 item 12 as corrected 2026-12-17, round 2). The feed joins on the live bar for the label and chip only (S17-S18). The worst index is decoded from `dqCode` by the same rule;
  - the built `dqWorst` (L5476) is rebuilt from these states;
  - the words of R-106 item 12 are composed once here, for the alert suffix now and for S17's label line and S18's chip later: the volatility words read "○ warming <n>/513 [L1]" while `warm` is false, then "○ volatility slots <k>/5 sessions [L1]" with k = `s09.slotMin` while k < 5, else "○ volatility warming [L1]". This takes over the composition R-74 gave M23's N0.
  - *R-111 (ARCH §20.2, 2026-12-17):* the chart-type words are "● non-standard chart: DOL off [L1]" (chip, label line and alert suffix), replacing R-106's "path and range hidden"; the flags of classes 8-12 and 15 are ANDed with `stdChart` at output, and classes 13 and 14 are unchanged. The scope rules' memory and class 8's announced (side, key) run on the flags before the AND; the `alertcondition`s, the bundle and "s16 alMask" read the gated flags, "s16 alHeld" the ungated (R-127). The engine and the probe are unchanged, because offline runs read `chart.is_standard` = true.
- **Display toggles:** no alert reads a ② toggle. The provisional sweep watches `dolLv` whether or not its drawing is on (settles the S8 residual "7a fires with Show Active DOL off": record it in `STEP_LOG.md` as settled by R-106 item 6).
- **Eight `alertcondition`s** (classes 8-15) at global scope:
  - computed from confirmed flags, with constant messages;
  - their `{{plot("…")}}` placeholders name surviving titles only: "DOL side −1/0/+1 [K2·L4]", "Target ▲ price [L1]", "Target ▼ price [L1]";
  - titles are final at S20;
  - **exact titles and messages (R-139; no formation date, no dq suffix):**
    - 8 "APEX DOL new target": `APEX DOL new target · {{ticker}} {{interval}} · DOL side {{plot("DOL side −1/0/+1 [K2·L4]")}} · target ▲ {{plot("Target ▲ price [L1]")}} · target ▼ {{plot("Target ▼ price [L1]")}} [L1] · not a trade signal`;
    - 9 "APEX DOL target reached": `APEX DOL target reached · {{ticker}} {{interval}} · the target shown on the previous bar was traded through [L3] · not a trade signal`;
    - 10 "APEX liquidity sweep": `APEX liquidity sweep · {{ticker}} {{interval}} · a nearby level was traded through and the bar closed back [L3] · not a trade signal`;
    - 11 "APEX reclaim": `APEX reclaim · {{ticker}} {{interval}} · price closed back across a level it had closed beyond [L3] · not a trade signal`;
    - 12 "APEX accepted beyond": `APEX accepted beyond · {{ticker}} {{interval}} · 3 closes beyond a level [L3] · not a trade signal`;
    - 13 "APEX tier-A event ahead": `APEX tier-A event ahead · {{ticker}} {{interval}} · a tier-A event from your list is due soon [L1] · not a trade signal`;
    - 14 "APEX data quality warning": `APEX data quality warning · {{ticker}} {{interval}} · a data source became unavailable [L1] · not a trade signal`;
    - 15 "APEX new iFVG": `APEX new iFVG · {{ticker}} {{interval}} · a gap was closed through and flipped [L3] · not a trade signal`.
- **New plot:** `DOL side −1/0/+1 [K2·L4]` = `m17.czSide`, constant colour, `display.data_window`. It moves forward from S17 because the alerts and the milestone read it. It becomes data-window plot 1.
- **Scope rules** (VALIDATION_PLAN X-ALERT, applied by construction to every class's flag; R-106 item 6 as amended 2026-12-17, round 2; DEV-58):
  - keys: (8, the shown target's side and key); (9, σ(t−1), the key of T_σ(t−1)); (class, side, `s06.selKind`, `s06.selTk`, `s06.selFt`) of that side for classes 10-12 (R-132); (15, side, the inverted FVG's `formT`), which R1 never holds because an FVG inverts once (R-132); (13, event time); (14, j, the engine bar time of the transition): one event per transition, so a re-degrade after a recovery alerts again;
  - a key that fired does not fire again on the next 10 engine bars (X-ALERT's 10-bar scope);
  - a class that fired on 3 of the previous 4 engine bars does not fire on this one, so no class fires on 4 of 5 consecutive bars (X-ALERT);
  - class 8 defers a held-back change (class table); its held bit is set on every engine bar on which (a) holds and R1 or R2 holds it back, never on the announcing bar (R-135). Classes 9-15 are events of their bar: a held-back event is not sent later (it would sit on the wrong bar, VP-R6), is counted per class and is flagged in the probe's held mask. "Reached ✓", the ghosts and every other display read the events, never the scope rules;
  - the flags carry the rules, so the bundled `alert()` and the `alertcondition`s agree; the ⑨ toggles only choose which flags enter the bundle.
- **Toggles:** group ⑨ holds exactly 8 toggles, one per class 8-15 (ARCH §17.5 R-106 note: "⑨ Alerts (8): classes 8-15"). They gate the bundled `alert()` only. The provisional sweep keeps its existing ⑪ input `provSweep` (L831, "Provisional Sweep Tag and Alert", group `G_ADV`): it gets no ⑨ toggle and does not move, so ⑪ stays at 8 ("⑪ Advanced (8) unchanged"; corrected 2026-12-17, round 3, V2-M5).
- **Opt-in provisional sweep:** `alert()` only, `alert.freq_once_per_bar`, monotone, the displayed target only, message prefix "PROVISIONAL". Its only input is the existing ⑪ `provSweep` (L831). Its exact text (R-138; parts as above, on `dolLv`; no dq suffix): `PROVISIONAL APEX DOL <g> target traded through · <sym> <tf> · <liq> <px> · <name> formed <date> · bar not closed · live · provisional [L1] · not a trade signal`.
- **Remove** (dead-code register):
  - the v2 alertconditions and v2 `alert()` calls. `newIfvgEvent` and `sweepAlert` become the class 15 and 9 flags; class 8 is rebuilt on the shown (side, key) (class table), and `annNow`, `annPend`, `lastAnnId` and `newDolEvent` go (register); `sweepAlert` is restricted to the destinations 7, 8 and 12 and loses its `bestLv.id == lastAnnId` gate (a Z4 crop no longer fires; this settles the S8 residual "DOL Target Swept fires on every partial crop");
  - `evEntry1`, `evEntry2`, `evPack`, `evInH` and `f_evInH` (L2141-2151; its only caller feeds `evPack`).
- **Residuals from earlier steps, disposed of here** (record each in `STEP_LOG.md`):
  - the S8 "event codes in the Debug panel" → S19; the S8 "sweep / reclaim markers" → dropped (no R-106 layer draws them; classes 10-12 and the ghosts carry these events);
  - the S8 "alerts' move into E17" → done here, at E16 (ARCH §4.2);
  - the S8 event-level codes RC_SHOCK and displacement (DOL §6.2, §15; R-7: shock = TR ≥ 3·A′) → S19, where the Debug event row is their first consumer. They are bar-level, so S19 derives them for the selected events; no alert message carries them. `SHOCK_TR` is already read by M09's shock clock (`shockBar`, L2985, read at L5461);
  - `sweptKeys` / `sweptQ` (inv1 memory) → S19 (Debug gate); `f_window` CW10003 and L-REQ's R7 count → S20.
- **Lint switched on:** L-WORDS (blocking). `lint_apex.sh --step 16` already blocks it. On the S11 file it finds exactly two lines: L662 (the "Accuracy Engine" group, gone since S12) and L734, the `lsEqIn` tooltip's "range edge", which this step rewords to "A chart swing or range boundary within 0.10 ATR of a live level on the same side merges into it. On counts the merge as an equal high / low (EQx); Off merges without counting.\nAuto: On in every style." (dead-code register). New S16 texts use no bare "edge".
- **Milestone gate** (BUILD_PLAN §1 with the R-106 additions; NQ 1h and ES 5m full files; skips 250, 1,000 and 1,009):
  - **controls first,** on the whole `NQ_1h.csv.gz` and `ES_5m.csv.gz` only (R-102). Each must FAIL with its named clause while the unmodified copy PASSES:
    - R-67's PC-1, PC-3, PC-5, PC-HD5, PC-HD7, PC-HD8;
    - R-94's PC-DS1…PC-DS6 (PC-DS5 named for C1, R-105);
    - the new PC-CZ1 (R-106 item 9);
  - **target plots** per R-67 and R-93: typed causes W/P/U/S, failing closed; non-W attributed bars ≤ 2%. The tail and cap are read only on whole-file pairs; elsewhere the result is NOT APPLICABLE, never a pass (R-103). ATR-unit float plots follow R-68;
  - **`DOL side`** per R-106 item 9;
  - **Draw Score** per R-61 and the ring class of R-94, in the hardened form (b derived and the presence check in C1, R-104; sentinels, R-105);
  - **Reach and K4 gate on** per DEV-48/DEV-54: NOT RUN on every SUT-P dataset (R-95), reported, never counted as passed. Both are read from the S16b probe fields, since the Reach data-window plots arrive only at S17;
  - **Vol percentile and `vState`** tail-only (R-31, DEV-47);
  - **M20 plots** per R-106 item 8: NOT RUN on NQ 1h at H = 60, binding on ES 5m. The length condition is read from the S16b probe's M20 fields, never from the transient S11 count plots;
  - S9's carried residual 4 (PC-1 detects only on ES 5m) is recorded in the gate log;
  - there is no marker, state, stop or CRR′ clause (removed).
- **Carried item from ARCH §20.2 R-113 (CR-4; code built at S12), exact text:**
  - `int CAL_W = wCalMode == "Custom" ? math.max(wCalIn, 100 * H) : H_WCAL`, replacing S12's `wCalMode == "Custom" ? wCalIn : H_WCAL`;
  - in the `wCalMode` tooltip, "Custom: 5,000 to 20,000 bars." becomes "Custom: 5,000 to 20,000 bars, raised to 100 × the horizon when smaller (6,000 at 60 bars, 12,000 at 120), so that calibration blocks span at least 4 horizons."; the `wCalIn` tooltip "Custom calibration window, 5,000 to 20,000 bars." becomes "Custom calibration window, 5,000 to 20,000 bars; raised to 100 × the horizon when smaller.";
  - Auto is unchanged (it already meets the floor at every grid H), so S12's identity checks stand.
- **Tools work (S16b, never the `.pine`):**
  - the probe adds `leadSide`, `czCh`, `czChSide` and M17's priors `pUp`/`pDn` (the values `leadSide` compares);
  - the probe adds the M20 fields of R-106 item 8: the status code, q10H/q50H/q90H, M_Hg, EM_H, the three k = H ring sizes, the coverage counts and FQS (packed as the S11 plots pack them, or unpacked), named in the tools README's probe export contract (S20 moves the titles into `contracts/apex.json`);
  - the probe adds M21's K4 gate state `k4On` (O1 at H) and the two Reach values `reachUp` / `reachDn` (S12 interfaces: `pDispUp` / `pDispDn` while `k4On` and clause (g) hold for the side's bucket, else na), so the milestone can report them;
  - the alert probe `apex/APEX_TESTS/phase5/probes/S16_alert_probe.pine` (appended with the T5 probe; one row per chart bar; `display.data_window`) exports exactly these 26 plots (R-132, R-125, R-129, R-140): "s16 engine" (1 on a bar where `barstate.isconfirmed and dataOK` held, else 0), "s16 nEng" (`m17.nEng`), "s16 bestToUp", "s16 bestToDn" (both sides, 0 when none), "s16 selTo up", "s16 selTo dn", "s16 selRanked up", "s16 selRanked dn" (1 when `selRank` is not na), "s16 selKind up", "s16 selTk up", "s16 selFt up", "s16 selKind dn", "s16 selTk dn", "s16 selFt dn", "s16 ifvg up", "s16 ifvg dn" (1 on the class 15 trigger of that side, before the scope rules), "s16 ifvgFt up", "s16 ifvgFt dn", "s16 dqCode" (R-106 item 12), "s16 slotMin" (M09's `slotMin`), "s16 alMask" and "s16 alHeld" (bit class − 8, 0 on a bar that is not an engine bar; alMask gated by `stdChart`, alHeld not), "s16 ann8 side", "s16 ann8 kind", "s16 ann8 keyTk", "s16 ann8 formT" (class 8's announced (side, key); na when none). `ref_s16_alerts.py --preset s16` maps these titles and the T5 probe's "t5 T …" titles;
  - `t5/mk_controls.py` builds PC-CZ1: the hold length reads `bar_index` parity, 2 or 3 bars. T5 pairs the whole-file run with each later start, and only the skip 1,009 changes `bar_index` parity, so PC-CZ1 must FAIL on the (full, skip 1,009) pair of both whole files; the (full, 250) and (full, 1,000) pairs are expected not to detect it, and the gate log records that;
  - `t5/t5_eval.py` adds the `DOL side` class (R-106 item 9) and the M20 length condition (item 8) read from the probe's ring-size fields. For `DOL side` it lists every bar where both targets agree and `leadSide` differs, with both runs' atr14, distances and `pUp`/`pDn`, before PC-CZ1 is read; such bars fail closed (R-106 item 9 as corrected 2026-12-17). Unit tests in `test_t5_eval.py` / `test_mk_controls.py` (a synthetic pair whose rings fill after the tail window starts is NOT RUN; one whose rings were full N_cov·S + H bars before it binds);
  - SUT-R's M24 (`phase6/ref/sutr_signal.py`) still implements the pre-R-106 triggers (class 8 per side from `newLead`; class 9 per side from `tradedBest`, Z4 included). It is brought to R-106 item 6 and item 12 (class 8 on the shown target's (side, key) under DEV-58's scope rules, with the held mask; class 9 on T_σ(t−1) with the destinations 7, 8 and 12; the data-quality suffix; class 14 per transition) before G5's alert comparison is read. Until then G5's alert part is reported, never counted as passed;
  - the probe adds `CAL_W` and `CAL_WBLK` (R-113);
  - *X18, ARCH §20.2 R-116:* in `lint_apex.sh`, the header comment "L-WORDS               blocking from S15 (S15 card; BUILD_PLAN S0 says S17, the later card is stricter)" becomes "L-WORDS               blocking from S16 (BUILD_PLAN S16, R-106; S15 removed)", and `L-WORDS) on=15 ;;` becomes `L-WORDS) on=16 ;;`. No step 15 runs, so behaviour does not change;
  - `gate_steps.conf` gains an S16 line (appended). Without it, `step_gate.sh 16` reads S11's line, whose field 5 is 0, and runs no milestone. Field 5 = 1 and field 6 = 120 (2H at Auto H = 60); core plots and warm-up unchanged; G5 adds `DOL side −1/0/+1 [K2·L4]` and runs with `--alerts`; fields 7-13 follow §1's R-106 additions: field 7 adds `DOL side` in the class `t5_eval.py` gains here, field 8 keeps the M20 plots tail-only under item 8's length condition, field 12 names the S16 probe, and field 13 adds R-94's PC-DS1…PC-DS6 and PC-CZ1 (or a `behavioural/S16.sh` stage runs them, as `behavioural/S10.sh` B6 did; the gate log says which). `step_gate.sh`'s usage text "S9, S14, S20" becomes "S9, S16, S20".
- **Interfaces:** the class flags `alC8`…`alC15`; `alKey[]`; M06's new per-side `selPx` (array<float>, cap 2) and `selSrc` (array<int>, cap 2), set beside `selKind` in `f_lifeEv` from two new arguments (the object's `price` before this E3, or `Watch.price`; its `src`) and reset with it (R-132); `dolSide`; the toggles; class 8's announced (side, key), the per-class 10-engine-bar key memory, the recent fires and the held mask (DEV-58); the data-quality outputs that S17's label line, S18's chip, S19's Debug row and the S20 probe read (R-106 item 12): the six subsystem states (price, volatility, chart type, events, volume, feed; the feed OK in engine state), `vWarm`, the worst index j and its state, `dqCode` and the composed words string.
- **Acceptance:**
  - G1-G6 (G5 with `--alerts`, messages compared, H-11) and the milestone gate above;
  - *VALIDATION_PLAN DEV-72 (2026-12-17):* a milestone pair labelled "PASS (floored tolerance only)" or "PASS (amended rule only)" counts as a pass of this gate and keeps its label, with the number of labelled pairs, in the STEP_LOG result line;
  - **behavioural:**
    - every alert event lies on a bar whose confirmed flag is set;
    - from the alert records, no (class, side, key) fires again on the next 10 engine bars, and no class fires on 4 of 5 consecutive engine bars (X-ALERT; DEV-58);
    - `DOL side` ≠ 0 on exactly the bars where "DOL Price" is non-na (both mean "a shown target exists"), on the three G4 runs, so that S17's gate line can take `DOL side` as the core plot once "DOL Price" is gone;
    - a Python check on the probe's shown-target fields ("t5 T hid", the key, and "t5 T side") and the exported OHLC series confirms that class 8 fires exactly on the engine bars where X-DOL's rules (a)-(c) hold (DEV-58: the shown (side, key) differs from the last announced one, which resets on an engine bar with no shown target; that (side, key) did not fire on the previous 10 engine bars; class 8 fired on at most 2 of the previous 4), including a key change at an unchanged price and a held-back change announced later, and class 9 exactly where the previous bar's shown target is traded through by one tick with the probe's trade-through destination 7, 8 or 12, less the bars its held mask lists. It never fires on a destination-11 bar (Z4 crop), and fires at most once per target;
    - the same check on the probe's `selTo` and rank flag confirms classes 10, 11 and 12 fire exactly on the sides whose selected destination is 8 (with a rank at t−1), 9 and 10, less the bars the held mask lists;
    - the data-quality suffix of every bundled line (R-123; the provisional line and the `alertcondition` messages carry none, R-138, R-139) equals the words of the worst subsystem decoded from the probe's `dqCode` on that bar (R-106 item 12), with its counter checked against the bar index or the probe's `slotMin`, and is absent when every subsystem is OK;
    - a 1h fixture with a tier-A event at 14:45 (events input line `2026-01-21 14:45 A`) alerts class 13 on the bar closing 14:00 (R-85), with the line `APEX tier-A event ahead · <sym> 1h · tier A at 2026-01-21 14:45 NY [L1] · not a trade signal` (plus the suffix when not OK);
    - class 14 fires exactly on the engine bars where the probe's `dqCode` shows a subsystem moving from OK or WARMING to DEGRADED or BLOCKED, less the bars the held mask lists: once on a run with the default EMPTY event list, never on a run with a current list (its last event after the run's last bar; otherwise the list turns STALE, L2869) and volume, and again after a recovery on a fixture whose volume drops out, returns and drops out again;
    - a string scan finds "not a trade signal" and a type tag in every message, and the formation date in every message that names a target. It finds no "edge", "win rate", "accuracy", "BUY" or "SELL", and no "," inside a printed price (R-51, R-69). Every bundle line matches its class template, the provisional line R-138's and every `alertcondition` message R-139's exactly (R-122); a printed number one step off on an exact rounding tie is reported, not failed (R-137);
    - the live approximation `repaint_test.mjs … --mode live --live-bars 24 --ticks 3 --alerts` shows 0 confirmed-class alerts on unconfirmed ticks, and the provisional class only with "PROVISIONAL" (OFFLINE_TOOLCHAIN T7, reported as an approximation);
    - **parity with the pre-built reference** (`apex/APEX_TESTS/phase5/ref/ref_s16_alerts.py`, written and verified independently of the `.pine`; usage card `ref_s16_alerts.md` §7). `behavioural/S16.sh` runs, on each S16 probe run (NQ 1h full file, ES 5m full file; default toggles and V-ALERTS), with `R=apex/APEX_TESTS/phase5/ref` and `PY="$SCR/apexvenv/bin/python -I"`:
      - `$PY $R/ref_s16_alerts.py probe --harness <run>.json --preset s16 --toggle all --tf-minutes <60 or 5> --require-pass --out <run>_ref_s16.json` (adds `--events "2026-01-21 14:45 A"` on the 1h fixture). Exit 0 requires: no missing probe title; `pass_exact` (every class, every engine bar: the Pine's "s16 alMask" bit equals the reference's flag) and `pass_literal`; 0 fires and 0 held bits on non-engine rows; 0 Pine windows with a class on 4 of 5 engine bars; 0 unknown keys for classes 9-12;
      - `$PY $R/ref_s16_alerts.py scan --harness <run>.json --dq-title "s16 dqCode" --slot-title "s16 slotMin"`: exit 0 (every line's template, suffix and wording; one bundled `alert()` per bar; the provisional line and the `alertcondition`s);
      - the reference's tests pass unchanged: `$PY -m unittest discover -s $R/tests -p 'test_ref_s16*'`. A mismatch is a Pine defect unless the architect rules the reference wrong;
    - **rate report** (reported, no threshold; DEV-58; episodes as R-136): per class on NQ 1h and ES 5m, fires per 1,000 engine bars, held events, deferred class 8 announcements, and the longest run of engine bars on which the shown (side, key) differs from the last announced one, beside DEV-58's simulation numbers;
    - *R-113:* a fixture with Custom 5,000 at H = 120 gives the probe's `CAL_W` 12,000 and `CAL_WBLK` 480; with Auto, `CAL_W` equals S12's value on every gate file;
    - *R-111:* PineTS reads `chart.is_standard` = true, so the non-standard path is checked by a static grep: the class 8-12 and 15 flags are ANDed with `stdChart`, and the chart-type words are R-111's (the in-platform check is on S20's user checklist);
    - the plot + `alertcondition` count is ≤ 64 with ≤ 42 transient plots (series colours counted twice);
  - **user compile checkpoint 2** (recommended).
- **Split point:** alerts, the `DOL side` plot and the removals (S16a) | tools work and the milestone runs (S16b).
- **Rollback:** revert. If the milestone fails, record the failing plot, pair and cause in `STEP_LOG.md`. No later step starts until it passes or the architect rules.

### S17 · M25 Clean view "DOL only", colours, data window (≈ 550)

- **Read:**
  - ARCH §13.1 (with the R-106 note), §13.3-§13.6, §9.1, §9.2, §15 rule 8;
  - ARCH §20.2 R-19, R-36, R-41, R-49, R-54, R-69, R-73, R-74, R-90, R-91, R-94, R-106 (items 4, 5, 6, 10 and 12);
  - ARCH §20.2 R-142…R-149 (2026-12-18; the DOL accuracy block below);
  - DOL §6.4 (the 7a tooltip);
  - the BUILD_PLAN §2 dead-code register.
- **Inputs:**
  - ① View (Clean / Detailed / Debug) and Look (APEX / Classic DOL look) skeletons;
  - ② Show:
    - **DOL target (ON)**;
    - other-side target, forward path, 80% range cone, bias table, session levels, HTF levels, structure labels, liquidity map (the candidate-pool lines), imbalance boxes (FVG / OB / iFVG) and ghosts, **all OFF**;
    - label position;
  - ⑩: side colours (**Green / Red** | Blue / Red), up-colour convention, text size, custom colours.
  - *R-117 (ARCH §20.2, 2026-12-17), carried on the built Horizon input:* its tooltip gains "H counts chart bars, not clock time: on a chart with missing bars (for example a thin 1m chart) H bars span more time [L1]".
  - Re-specified built defaults: `showIFVG` true → **false**, and it becomes ②'s single toggle "Imbalance boxes (FVG / OB / iFVG)" (ARCH §17.5 lists one toggle). Its title becomes exactly that text, in group ②; its tooltip keeps the built iFVG text (L781), which describes the only boxes drawn at S17. S17 draws the iFVG boxes under it, and S18 adds the FVG and OB boxes under the same toggle (corrected 2026-12-17, round 2); `showTable` true → **false**. `showPool` (the liquidity map) and `showGhost` stay false.
- **The DOL target** (R-106 item 5, exactly):
  - the shown target `dolLv` = the R-142 hold's target (ARCH §20.2 R-142, 2026-12-18; it supersedes R-19's "T of `m17.czSide`"; see the DOL accuracy block below);
  - **APEX look, point level:** 1 dashed line, width 2, from its anchor (`f_x`) to x0 + 20, in the side colour;
  - **APEX look, zone:** 1 box over [bottom, top] with a dashed border and fill at 92% transparency;
  - **one persistent label** at x0 + 20 (setters; built from the last confirmed engine bar, ARCH §4.3):
    - line 1: "DOL ▲ <name>" or "DOL ▼ <name>";
    - line 2: "<d> ATR [L2] · DS <n> (rank) [K2·L4]", or "DS — (rank warms up)";
    - line 3, only while `k4On` for O1 at H: "PoT(<H>) <p> ±<h> [K4·L4]" via `f_fmtProb`, with <p> the shown side's Reach value (`reachUp` or `reachDn`, S12 interfaces) and <h> its `k4HalfUp` / `k4HalfDn`. While that value is na (clause (g) fails for its bucket, DOL §10.4) there is no line 3;
    - ~~"Reached ✓ [L1]" for 3 engine bars after the shown target is reached by R-106 item 6's class-9 rule (R-90's "✓" rule: a point level's first one-tick trade-through, or a zone filled to its midpoint; a Z4 crop is not reached);~~ replaced by R-147's outcome line ("previous: <name> reached ✓ [L1]", …) for 3 engine bars after any change, with R-144's reach rule (first one-tick trade-through of the near price, zones included) (2026-12-18);
    - "live · provisional" only with the opt-in tag;
    - a data-quality line only when the worst subsystem of R-106 item 12 is not OK, in the chip's words ("○ warming 412/513 [L1]", "◐ event risk unknown [L1]");
    - "⚠ chart TF above the execution TF (auto-fit off) [L1]" while `tfWarn` holds (L3014). It is a settings warning: not in `dqCode`, class 14 or the alert suffix. This settles the S4 residual "`tfWarn` stays the v2 warning row [S16 visual layer]" (STEP_LOG), since the bias table that carries that row is OFF by default;
    - "⚠ Horizon <hIn> applies only with Trading Style = Custom, so this chart uses 20 bars [L1]" while `hFell` holds (L867; the text of the bias table's "⚠ HORIZON / 20 BARS" tooltip, L6063-6066, ARCH §17.3's amber note). A settings warning like `tfWarn`, for the same reason (the bias table is OFF by default): not in `dqCode`, class 14 or the alert suffix (R-106 item 5 as corrected 2026-12-17, round 2);
    - *R-108 (ARCH §20.2, 2026-12-17):* the last visible line "not a trade signal" (not on the no-target label or on R-111's notice);
  - **tooltip:**
    - price [L1];
    - the Draw Score explanation, verbatim (ARCH §20.2 R-109): "Draw Score <n>: this target's reach prior ranks at or above <n> of every 100 leading targets this chart showed over the last 500 bars. The prior is built from distance in ATR and the volatility regime, so this is mostly a distance rank, not a probability or a strength [K2·L4]" (omitted while DS warms up);
    - formation date and age, with the first-bar disclosure (R-69);
    - "The nearer liquidity, not a direction call: in a test on prior-day highs and lows, the day's close moved toward the nearer one about half the time (E3 H1b) [L4]" (ARCH §20.2 R-107, replacing R-106's wording);
    - the other side's best target and its distance;
    - the cause of the last change (`tgtChgWhy`);
    - R-94's sentence, verbatim: "Draw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another target (a level formed before this chart's first bar), both Draw Scores can differ for up to 500 bars [L1].";
    - for a zone only: "A zone counts as reached when price trades into it by one tick [L1]" (ARCH §20.2 R-144, 2026-12-18, replacing the midpoint sentence);
    - while the opt-in provisional tag shows, DOL §6.4's 7a sentence in words: "provisional: in testing, a live breach closed back inside about half the time, more often when the breach was under 0.1 ATR (E6 B.4) [L4]" (settles the S8 residual on the missing 7a text);
    - on a continuous futures chart (`not na(syminfo.current_contract)`), ARCH §20.2 R-115's line: "Continuous futures: use the chart's back-adjustment setting. Without it each contract roll shows as an untraded price jump, and levels formed before a roll are prices of the old contract [L1]";
    - "Not a trade signal.";
    - no "%" anywhere in it;
  - **no target:** the grey label "DOL: no target within 6 ATR [L2]" at the last close.
  - **non-standard chart (ARCH §20.2 R-111):** only a grey label at the last close, "● non-standard chart: DOL off; use standard candles or bars [L1]". There is no line, box, other-side target, path, cone or ghosts. `DOL side` reads 0, and every other data-window plot of the target or its Reach reads na.
- **Other-side target (toggle):** the same drawing in its side colour at 60% transparency.
- **Path and cone (toggles, OFF):**
  - S11's path polyline moves behind the path toggle and its cone polyline behind the cone toggle;
  - the path is always grey #8A8F98, dotted, width 2; R-90's style constant stays 0;
  - there is no scenario colour and no "✕ invalidated" style;
  - **one end label carries both layers** (a polyline takes no tooltip; R-106 item 5 as corrected 2026-12-17, round 2). S11's `pathLb` at (x0 + H, C) stays the only label of the two layers and is shown while the path **or** the cone toggle is on (the §16.3 label cap is unchanged):
    - its text has the line "no-drift scenario · not a forecast" only while the path is on, and the cone line (`BAND_TXT` and, when there are any, `f_coneText`'s status words, L1658, with the built type tag) only while the cone is on;
    - its tooltip has the path sentence "Scenario, not a forecast · drift: none detected (E1, 0 of 99 tests) [L4]" while the path is on (the clause "· colour = live qualified state, not a predicted direction", L6020, goes with the scenario colour; dead-code register), then §9.2's sentence while the cone is on: "past coverage on this chart, not a promise: out of sample, coverage ran lower on some markets in testing (CME 5m beyond 40 bars, CME 1h: as low as 0.69; E17)", then ARCH §20.2 R-110's sentence "The range is learned from this chart's own history, so charts that load different history can show different ranges [L1].", then, while `coneCap` ≠ `CAP_NONE`, the cap note that the bias table's "⚠ RANGE / PROVISIONAL" row carries today (L6072-6075; that table is OFF by default);
    - decimals only (no "%" beyond the whitelisted `BAND_TXT` "80% range");
  - the cone keeps its status styling;
  - on a non-standard chart nothing is drawn (`stdChart`);
  - rewrite S11's comment "the scenario colour is S17's" accordingly.
- **Data quality:**
  - Clean folds the worst subsystem into the DOL label. There is no chip in Clean; S18 places the chip at bottom right for Detailed and Debug.
  - The subsystems and their words follow R-106 item 12 (R-73's slot order: price, volatility, chart type, events, volume, feed); S16 built their states, and S17 only renders them. On the live bar the feed joins the label line as "◐ feed delayed or no recent trade · live · provisional [L1]" (ARCH §15 rule 8); a confirmed-bar text never reads it.
- **Layout:**
  - the collision rule: DOL label > other-side target > path-end label;
  - light-background ink;
  - the label-position input.
- **Data window, final: 14 typed plots** (ARCH §13.6 as amended by R-106):
  - `DOL side −1/0/+1 [K2·L4]` (added in S16);
  - Target ▲/▼ price; Dist ▲/▼ ATR; Draw Score ▲/▼;
  - Reach ▲/▼ H [K4·L4, na until calibrated]: the S12 interface values `reachUp` / `reachDn`, plotted as they are (ARCH §13.6 table rows 9-10, positions 8-9 of the 14; never K3);
  - Range q10/q90 at H (pooled in U0, R-36);
  - Range coverage [R];
  - Vol percentile (the engine value, held on the unconfirmed bar);
  - K4 gate on (O1 at the selected H, R-49).
  - `f_fmtR` sits beside `f_fmtProb` (R-41, the coverage readout). The `inLockout` display follows R-54.
- **History disclosure (R-69):**
  - the tooltip reads "formed Wed 21 Jan 13:45 NY [L1] · age 2,978 bars [L2]" (age = `bar_index` − `confBar`);
  - when the level formed before the first bar, it adds "Formed before this chart's first bar (…): trades before that bar are not checked [L1]";
  - `var int firstBarTime = time` is read only by display code, never in §13 or a `plot()` (L-BIX);
  - no "%", no L5 word, no "stale" or "fresh".
- **Remove** (dead-code register):
  - the v2 Clean renderer, except the neon-zone code S18 moves into Classic;
  - `f_invalidation`, `showInv` and the "⊗ INVALIDATION" line;
  - the plots "DOL Price", "DOL Dist ATR [L2]" and "Swept DOL Price";
  - `n7Wait`, `tickVal`, `dqTV` and the N0-N19 constants;
  - the `modeIn` tooltip, which becomes R-147's text: "FAST: a target gives way after 1 bar to a much nearer one; BALANCED: after 2 bars. In tests on generated data, FAST's target was more often reached from the bar you look at, and BALANCED's targets were more often reached before being dropped [L4]" (ARCH §20.2 R-147, 2026-12-18, revised after review the same day, replacing "FAST: a new best target replaces the old one after 1 bar; …");
  - the `stdChart` comment's marker wording;
  - the path-end tooltip clause "· colour = live qualified state, not a predicted direction" (L6020);
  - the `hysIn` tooltip's last sentence (L835) "The state only blocks markers while EXPANDED; it is descriptive, not a forecast.", which becomes "The state is descriptive context, not a forecast; it does not change the DOL target.";
  - the scenario-colour comments at L645 and L6014 ("Grey until S17's scenario colour"), which become "always grey (R-106)".
- **Lint switched on:** L-TAG (blocking). On the S11 file `lint_apex.sh --step 17` finds nine call sites. Each is cleared by its named step before this gate:
  - L5853, L5856, L5859 (the v2 `alert()` calls): removed at S16;
  - L5862 (the provisional `alert()`): rewritten at S16 with its reasoned `apex-ignore` (S16 message rules);
  - L5950 ("⊗ INVALIDATION"), L6093 ("DOL Price") and L6097 ("Swept DOL Price"): removed here;
  - L4422, `f_ghost`'s `label.new` (ghosts are kept): its text gains " [L1]" inside the call (`reason + " · " + f_levelName(…) + " [L1]"`), so a ghost reads "✕ SWEPT · <level> [L1]";
  - L5970, the neon-zone label (kept for Classic until S18 moves it): its text `tTx` carries `f_tag(2, LV4)` on its only number, which the lint cannot see through a variable, so the call carries `// apex-ignore: L-TAG text built above with f_tag on its Draw Score number`. S18 keeps this when it moves the code.
  New S17 calls follow the same rule: the tag inside the call, or a reasoned `apex-ignore` where the text is a variable that a string scan checks. The `plot()` of `K4 gate on [—]` (ARCH §13.6 row 18, an untyped 0/1 flag with no tag token) carries `// apex-ignore: L-TAG untyped 0/1 gate flag; ARCH §13.6 row 18 title`.
- **Interfaces:** `viewIn`, `lookIn`; the ② toggles (`showDol`, `showOther`, `showPath`, `showCone`, …); `colBuy`, `colSell`; `dolTxt`, `dolTip`; `f_render*` helpers.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - **the default chart is the DOL only.** With default inputs on NQ 1h, ES 5m (8,000 bars), BTC 1h (8,000 bars) and GC 1h, the objects alive at the end are exactly 1 line or 1 box for the shown target plus 1 label, or only the grey no-target label. There is no table and no polyline (`--drawings`);
    - the shown side equals `DOL side` on every bar, and `dol_hold_eval.py`'s replay (i) of R-142's hold reproduces the shown (side, key) (it recomputes step 1 from OHLC and `dolP1`, the candidates and every compared `pPrior` from the exported keys, d, H, `priorCell` and lvr, and never takes `hCh`, `dolWhy`, the flag events or the exported rival as inputs; R-106 item 9 as amended by R-142, 2026-12-18, revised after review);
    - the label's lines (side, name, d to 1 decimal, DS n, line 3 only while the shown side's Reach plot is not na, and the last line "not a trade signal" (R-108)) equal a Python rebuild from the exported plots on every bar of a 3,000-bar window (harness label dump);
    - switching each ② toggle that has a renderer at S17 (other-side target, forward path, cone, bias table, liquidity map, ghosts, and the imbalance toggle with iFVG boxes only) on adds only its own objects, within the ARCH §16.3 caps (R-106: ≈ 76 / 41 / 54 / 2). Path and cone objects exist only with their toggles on, and are always grey; the end label exists while either is on, with the path line exactly while the path is on and the cone line exactly while the cone is on. The session-level, HTF-level and structure-label toggles, and the imbalance toggle with its FVG and OB boxes, get the same test at S18, when Detailed's renderers land;
    - a string scan finds R-94's sentence in every target tooltip, the zone sentence exactly on zone targets, the 7a sentence exactly while the provisional tag shows, §9.2's sentence in the end label's tooltip exactly while the cone is drawn, the cap note exactly while the cone is drawn with `coneCap` ≠ `CAP_NONE` (a fixture on a capped timeframe and horizon), and no "colour = live qualified state" anywhere;
    - *R-107, R-109, R-110, R-115, R-117 (ARCH §20.2, 2026-12-17):* a string scan finds R-107's H1b sentence and R-109's Draw Score sentence verbatim in every target tooltip (the Draw Score sentence only once DS is warm), and no other wording of H1b anywhere. R-110's sentence is in the end label's tooltip exactly while the cone is drawn. R-115's line appears exactly where `syminfo.current_contract` is not na; if PineTS gives na for every symbol, a static grep of the literal and its condition is reported as such. A static grep finds R-117's sentence in the Horizon tooltip, and the `stdChart` guard on the DOL objects and R-111's notice;
    - on the alert records of the same runs, every class 9 bar is a bar where the label gains the outcome line "previous: … reached ✓ [L1]" (R-147), and the reverse, except the bars where the probe's held mask holds class 9 back (DEV-58);
    - a fixture with the chart TF above the execution TF and auto-fit off shows the `tfWarn` line, and a fixture with Horizon "5 (Custom style)" under another Trading Style shows the `hFell` line; the default fixtures show neither;
    - a runtime scan of every label, tooltip and table text shows "%" only with K4 or R, and no "BUY", "SELL", "stop", "R:R", "edge", "win rate", "accuracy", "marker", "qualified" or "scenario colour";
    - a static grep of every string literal in the `.pine` (input titles and tooltips included, which no runtime scan sees) finds no "marker", "qualified" or "ledger" in any case, and no "BUY", "SELL" or "R:R";
    - side colours are green/red by default and blue/red with the option;
    - with the default EMPTY event list and volume available, the label carries "◐ event risk unknown [L1]" once volatility is warm (WARMING outranks DEGRADED, R-106 item 12); on a fixture with volume unavailable (R-74's rule, for example an empty volume column) it carries "◐ volume unavailable [L1]" instead, because among DEGRADED subsystems the highest j wins (R-106 item 12 as corrected 2026-12-17, round 2); with a current list (its last event after the run's last bar) and volume, it has no data-quality line after warm-up; on every bar the line equals the words of the worst subsystem decoded from the probe's `dqCode`, with its counter checked against the bar index or the probe's `slotMin`;
    - on ES 5m, every bar from bar 513 until the volatility latch shows "○ volatility slots <k>/5 sessions [L1]" with k = the probe's `slotMin` ("○ volatility warming [L1]" when k is 5 or na), never "<n>/513" with n above 513; a 1m fixture shows the slot words through its slot warm-up (R-106 item 12; ARCH §6.3);
    - every data-window title carries a type tag except `K4 gate on [—]` (ARCH §13.6 row 18, an untyped 0/1 flag; its reasoned `apex-ignore` above), and the count is 14 + 8 `alertcondition`s = 22, plus ≤ 42 transient;
    - on a skip-1,000 run, the tooltip carries "formed" and "age" on every bar with a target, and "Formed before this chart's first bar" exactly when formT is before the run's first bar. `firstBarTime` appears in no §13 expression and no `plot()` (R-69);
    - on a live tick replay that records label, tooltip and table texts per tick, no text changes between the ticks of a bar unless it carries "live · provisional" (ARCH §15 rule 8; E14 R10 P3).
- **Tools work (never the `.pine`; added 2026-12-17, round 2):** `gate_steps.conf` gains an S17 line (appended). This step removes "DOL Price", "DOL Dist ATR [L2]" and "Swept DOL Price", which the earlier lines name as G4 core plots, G5 signals and fields 7 and 10, so `step_gate.sh 17` would fail on missing plots without it. The core plot becomes `DOL side −1/0/+1 [K2·L4]` (S16 showed it ≠ 0 exactly where "DOL Price" was non-na; a −1/0/+1 plot is never na, so the gate log also reports the share of bars after warm-up with `DOL side` ≠ 0). G5 and fields 7 and 10 drop the three titles: the shown target is attributed through `DOL side`'s class (R-106 item 9) and the per-side targets. The other fields are S16's. S18 and S19 add no signal or target plot and read this line.
- **DOL accuracy fix (ARCH §20.2 R-142…R-149, 2026-12-18; the user's NQ 5m complaint: targets "never reached" and "keep changing"). Carried items on built code, exact rules in the rulings; S17a builds them first, before the renderer:**
  - **Read also:** ARCH §20.2 R-142…R-149 and the intro bullet "R-142…R-149"; `36_APEX_ARCHITECTURE/checks/r142_dol_hold_sim.py` and its `.out.txt`; VALIDATION_PLAN DEV-73.
  - **M17 (S10 code), the shown-target hold (R-142):** E10 step (5) (the `czSide` / `czCh` / `czChSide` block that sets `dolLv`) is replaced by R-142's four steps (as revised after review, 2026-12-18): outcome (R-144's one-tick trade-through of `dolP1`, the near price stored at the end of the previous engine bar's E10, on the tick grid) → removal / band → rival among the candidates c₊/c₋ with Δ_hold = 0.20 and `hCh` counted in engine bars → start by F-31 on c₊/c₋. New state `dolP1`, `hCh`, `dolWhy` (1 first, 2 reached, 3 removed, 4 left the band, 5 replaced), the hold's start engine bar and the per-object flag `dolHit` (R-144: set on the reach bar; a flagged object is never a candidate, and where T_σ is flagged c_σ is the side's next eligible candidate in the §8.3 order); constants `HOLD_DELTA = 0.20`, `N_HOLD = N_CH` (1 in FAST, 2 in BALANCED). All d in steps 2-4 are raw d at t; every `pPrior` is the E10 cache. `dolLv` is held by id (`dolId`) and may differ from T of its side; its d and `pPrior` are the E10 caches every `lqPool` object already has. `CZ_BARS` and `czChSide` go (dead-code register). The hold reads no DS, K4, M03, M08, M13 or M18 value (R-142 "never read", R-145).
  - **M04 (S7 code):** the budget trim never removes `dolLv` (as for T₊/T₋; E6 of t reads `dolId` of t−1, edge E-7).
  - **M24 (S16 code), class 9 (R-144):** fires on the engine bar where the shown target of t−1 is traded through by one tick of `dolP1` (compared on the tick grid; equality is not a hit), for every kind (a zone's first entry, Z3 or Z4), at most once per object (`dolHit`); later crops or the delivery of the same zone fire nothing. Class 8 keeps its (side, key) rule and reads the new `dolLv`.
  - **Label and tooltip (R-146, R-147, R-143):** line 2 "<d> ATR away [L2] · Draw Score <n>/100 (nearness vs recent targets, not a chance) [K2·L4]", with DS of `dolLv` computed on the unchanged ring (R-146); line 3 shows the K4 value only while `dolLv` is T of its side, and on a bar where it would show for that T but `dolLv` is another object it reads "chance shown only for this side's nearest target [L1]"; the outcome line for 3 engine bars after a change, replacing "Reached ✓ [L1]": "previous: <old> reached ✓ [L1]", "previous: <old> dropped, this target is much nearer [L1]", "previous: <old> dropped (<reason>) [L1]" with <reason> "data gap" (segment break), "too many levels nearby" (trim or eject) or "no longer valid", and "previous: <old> dropped (now too far away) [L1]"; the tooltip's hold sentence "Shown since <time NY> (<k> bars) [L1]. Chances are counted over the next <H> bars from this bar (≈ <H × TF>) [L1]. This target stays until price reaches it, it disappears or it gets more than 6.6 ATR away, or until another target is much nearer for <N_hold> bars in a row (≈ <N_hold × TF>) [L1]." (texts revised after review, 2026-12-18); the zone sentence "A zone counts as reached when price trades into it by one tick [L1]"; the mode tooltip of R-147. The cause line of the tooltip reads `dolWhy`.
  - **Probe (S17b, R-148):** `dolId`'s key, `czSide`, `hCh`, `dolWhy`, `dolP1` as of t−1, `pPrior(dolLv)`, d(dolLv), the candidates c₊ and c₋ (key, d, `pPrior`), the rival's side, key and `pPrior`, the key flagged `dolHit` on this bar, `priorCell`, lvr, H, and the hold's start engine bar.
  - **Tools work (never the `.pine`):** `apex/APEX_TESTS/phase5/tools/dol_hold_eval.py` with unit tests: (i) the R-142 replay (revised after review, 2026-12-18): it recomputes step 1 from OHLC and the exported `dolP1` on the tick grid, keeps its own `dolHit` set, takes the candidates from the T₊/T₋ keys (where T_σ is in its flag set it checks c_σ against F-30b's c for that side: equal when that c is unflagged, else unflagged, in band and no more likely than it; corrected by ARCH §20.2 R-150, 2026-12-20, from the literal "no more likely than T_σ", which fails on a correct engine; and, since the S17b review, recomputes c_σ exactly from the side's exported eligible set, failing closed where the 10 slots cannot decide it), and recomputes every `pPrior` it compares from the exported d, H, `priorCell` and lvr (§8.2); it compares, and never takes as inputs, `hCh`, `dolWhy`, the flag events and the exported rival; (ii) the synthetic gate scores, with the definitions of `checks/r142_dol_hold_sim.py` `score()` (per-bar reach, the weak share and ping-pong by the R-148 key included); (iii) the fixture generator of FX-NQ5-1218; (iv) the planted controls PC-HOLD2-PC-HOLD8 in `mk_controls.py` (PC-HOLD8 added by the S17b review) (below). The synthetic walks come from `checks/r142_dol_hold_sim.py --write-csv DIR` and are run with the NQ preset and default inputs.
  - **Acceptance (added to the behavioural list; S17 does not pass without them):**
    - **replay:** on every engine bar of NQ 1h, ES 5m (8,000 bars), BTC 1h, GC 1h and the four synthetic walks, the shown (side, key) equals the R-142 replay. On the real files this is the only DOL-hold check: no rate is computed on them (DATA_TOUCH; DEV-73);
    - **causes and switch bound:** every change of the shown target has `dolWhy` in 1-5 and none is unexplained; every `dolWhy` 5 sits on the last of N_HOLD consecutive engine bars on which the rival's `pPrior` ≥ `pPrior(dolLv)` + 0.20; no N_HOLD consecutive engine bars hold two changes with `dolWhy` 5; `DOL side` changes only on a change of the shown target; no object starts a hold or counts as a rival after a hold on it ended as reached;
    - **synthetic gates** (revised after review, 2026-12-18; four walks, means; BALANCED, default inputs; SUT-R's R-19 hold, the S16 rule, in brackets; the S16 file's own values are reported beside them; FAST values reported, not gated): changes ≤ 18 per 100 engine bars [23.9]; per-bar reach within H (the target shown on an engine bar is traded through within the next H bars) ≥ 0.66 [0.745]; share of engine bars on which a candidate's `pPrior` ≥ the shown target's + 0.20 ≤ 0.15 [0.031]; abandoned then reached within H ≤ 0.24 [0.312]; ping-pong (the same R-148 key (kind, keyTk, formT) starting a hold within 10 engine bars of an earlier start) ≤ 0.08 [0.172]; zone targets traded into while shown but not counted reached = 0 [0.239 of zone targets]. Reported, not gated: reached while shown [0.443], the share of bars on which the shown target has the highest prior [0.837], the mean prior shortfall [0.019]. The report table lists every row for both files, with the SUT-R replay values of ARCH R-149;
    - **planted controls** (`mk_controls.py`, run before the gates; each must FAIL replay (i) on at least one synthetic walk, and S17 does not pass while any control passes): PC-HOLD2 N_HOLD + 1; PC-HOLD3 HOLD_DELTA 0.15; PC-HOLD4 `hCh` reset when the rival's key changes; PC-HOLD5 `pPrior(dolLv)` taken from T of its side; PC-HOLD6 a zone reached at its midpoint (Z3); PC-HOLD7 `dolHit` off (a reached object eligible again); PC-HOLD8 (S17b review) where F-30b's c is flagged, c_σ is the last unflagged object in §8.3 order instead of the first. The rate gates alone cannot catch a wrong constant (Δ 0.15 or 0.25 passes them);
    - **class 9 and the outcome line** fall on the same bars (except X-ALERT holds, flagged), and a one-tick zone entry followed by a reversal gives both on the entry bar and nothing on the later Z4/Z3 bars of that zone;
    - **fixture FX-NQ5-1218 (the user's screenshot, reconstructed on synthetic bars; 5m, NQ preset, H = 60, N_HOLD = 2).** Construction, in units of A = ATR14 at the segment start and C0 = its close: a 9,000-bar zero-drift warm-up walk (seed 1218, about 31 trading days) whose last 5,000 bars carry a drift of −0.04·A per bar, so the D, 4H and 1H bias rows read BEAR (asserted; if any of the three does not read BEAR, the warm-up is lengthened, never the drift alone, and the row states are recorded); S0, a buy-side p = 5 swing high X at C0 + 3.5·A; S1, a 14-bar rally from C0 to a high of C0 + 3.2·A (0.3·A short of X) with two p = 5 swing lows at about C0 + 1.0·A and C0 + 0.5·A; S2, a 12-bar consolidation between C0 + 2.4·A and C0 + 3.0·A ending in an NR7 bar (the range box, RANGE H at its top); S3, a 10-bar drop to a low of C0 − 0.3·A with one bearish candle of body ≥ 1.2·A that leaves a bearish FVG of height ≥ 0.15·A near C0 + 1.6·A to C0 + 1.9·A and trades through both swing lows; S4, a 4-bar bounce to C0 + 0.9·A. Assertions:
      - (a) on the S16 file the shown target leaves X before X is reached or removed, and the number of changes over S1-S4 is recorded (the defect, documented; not gated);
      - (b) on the S17 file X stays shown from the S1 top through S2, including the bars where price crosses back over the midpoint between X and the nearest sell-side T; it ends only with an R-142 cause;
      - (c) over S3 the shown target changes only by `dolWhy` 2-5 under the switch bound above, never on a nearer other side whose prior leads by less than 0.20;
      - (d) every target that starts a hold in S1-S4 is the candidate (c₊ or c₋) with the highest `pPrior` on its start bar (R-143); the BEAR bias rows change nothing (the static check below);
      - (e) the S3 bearish FVG is not shown before its Z1 clearance bar (3 bars and `maxAway` ≥ 1.0) and the S3 low not before its p = 5 confirmation bar; Debug's candidate lines show both waiting;
      - (f) variant 1218b: S1 trades X by one tick: class 9 and "previous: <X name> reached ✓ [L1]" on that bar;
      - (g) variant 1218c: S4 is extended (a slow 20-bar drift back down, then up) until the S3 FVG is the shown target, which is asserted from the probe before the entry; one bar then trades 1 tick into its near edge and reverses: class 9 and the reached outcome line on that bar, none on the later Z4/Z3 bars of that zone. If no extension of at most 60 bars makes the FVG the shown target, the step log records why and a stand-alone zone fixture with the same entry-and-reversal replaces it;
      - (h) string scans on the fixture: "not a chance" on every label line 2, "Shown since" in every target tooltip, the zone sentence of R-144 exactly on zone targets, and no "fills it to its midpoint" anywhere;
      - (i) what the trader sees (added after review, 2026-12-18): on the last S4 bar and on each of the next 12 engine bars, the step log lists the shown target and every candidate with d and `pPrior`; S17 fails if the shown target's `pPrior` is 0.20 or more below the best candidate's on more than N_HOLD − 1 consecutive engine bars. The step log states in plain words which target a trader sees on the screenshot bar and why;
    - **static check:** the hold block and its helpers read no identifier of M03, M08, M13 or M18 (bias, trend, structure, `Ac`) and no DS or K4 value (grep listed in the step log).
- **Split point:** the R-142/R-144 engine items, the M04 protection and the class 9 change + DOL target objects + inputs + colours + the v2 renderer removal (S17a) | data window + data-quality line + path/cone toggles + collisions + the R-148 probe fields and the synthetic and fixture acceptance (S17b).
- **Rollback:** revert.

### S18 · M25 Classic DOL look and Detailed layers (≈ 450)

- **Read:** ARCH §13.2 (with the R-106 notes), §13.1 (Detailed), §13.4, §8.5, §9.3; ARCH §20.2 R-19, R-54, R-63, R-69, R-73, R-74, R-90, R-94, R-106 items 5, 7 and 12.
- **Classic preset** (Look = Classic DOL look; a dominant switch, with the toggles it overrides greyed by `active`):
  - the "Timeframe | Bias" table at top right: style rows; BULLISH / BEARISH / NEUTRAL / N/A; "structure state, not a forecast" tooltips;
  - ONE neon zone on the shown DOL (`dolLv`, R-19; there is no scenario branch): the five-line glow (core transparency 10), the dashed tether, and the label "Target: <type>" / "Draw Score n (rank)", with "PoT(H): xx% ±yy" via `f_fmtProb` only while `k4On` and the shown side's Reach value (`reachUp` / `reachDn`, with `k4HalfUp` / `k4HalfDn`; S12 interfaces) is not na, and "Swept ✓" on R-106 item 6's class-9 rule (R-90's "✓" rule: the same bar as class 9 and Clean's "Reached ✓"; a Z4 crop is not swept); *ARCH §20.2 R-142…R-147 (2026-12-18):* the zone sits on the R-142 hold's `dolLv`; "Swept ✓" follows R-144 (first one-tick trade-through of the near price, a zone's first entry included) and becomes R-147's outcome line "previous: <name> swept ✓ [L1]" for 3 engine bars; the label reads "Draw Score <n>/100 (nearness, not a chance)" with DS of `dolLv` (R-146, revised after review 2026-12-18) and carries R-147's outcome lines and hold tooltip; while the bias table is on and ≥ 2 of its 3 rows name the side opposite the shown target, the tooltip adds R-145's sentence "The bias table shows structure, not a forecast. In testing, HTF alignment did not change which level price reached (E3; E11: weight 0) [L4]."
  - the iFVG #00B478 boxes (max 3), part of the old look;
  - calendar levels read R4/R5's `pdH`/`pdL`/`pwH`/`pwL` (R-54);
  - the APEX-look DOL line or box is hidden, because the zone replaces it;
  - *ARCH §20.2 R-108 and R-111 (2026-12-17):* the neon-zone label's last line is "not a trade signal". On a non-standard chart, R-111's notice replaces the zone and the table's DOL content.
- **Detailed** (each layer with its toggle):
  - the info table at top centre. It has no checks or tradeability rows:
    - volatility; events;
    - the range check with its Wilson interval inline (ARCH §9.3) and §9.3's detection-limit tooltip: at n_eff 25 only ĉ ≤ 0.643 or ≥ 0.957 is distinguishable from 0.80 (at 50: ≤ 0.689 / ≥ 0.911), so a reading near 0.80 does not confirm calibration, and the 0.69-0.75 out-of-sample coverage E17 found on CME 5m beyond 40 bars would usually go undetected. It is written in decimals, because L-PCT allows "%" only through the formatter and `BAND_TXT`;
    - the history start, with R-69's Detailed sentence ("History starts <date> NY [L1]. Levels that formed before it are not known; a chart with more history can show an older untraded level as the target [L1].") and R-94's sentence, verbatim ("Draw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another target (a level formed before this chart's first bar), both Draw Scores can differ for up to 500 bars [L1].");
    - the `tfWarn` row "⚠ chart TF above the execution TF (auto-fit off) [L1]" while it holds (moved from the bias table, which is OFF by default);
    - the `hFell` row "⚠ Horizon <hIn> applies only with Trading Style = Custom, so this chart uses 20 bars [L1]" while it holds (moved from the bias table likewise; R-106 items 5 and 7 as corrected 2026-12-17, round 2). The cone-cap note stays in the cone's end-label tooltip (S17);
  - top-N targets per side (default 3), replacing v2 `secN`;
  - session and HTF levels; structure labels; the FVG and OB boxes, drawn under ②'s single imbalance toggle beside S17's iFVG boxes (ARCH §17.5). The toggle's tooltip gains, before the built iFVG text, the sentence "Fair value gaps (FVG) and order blocks (OB, only while "Order Blocks" is on, L741) are drawn as boxes too [L1]."
  - ghosts of target outcomes (reached, swept, replaced, ejected; pool 12);
  - K3 tooltips, the first-touch tooltip (ARCH §8.5; computed on the last confirmed engine bar only), volume context (when wV > 0; its tooltip, verbatim per ARCH §20.2 R-114: "Volume relative to the median, over the last 20 sessions, of the mean volume per bar in this time-of-day slot (30 minutes; 60 minutes on a 1h chart). On charts below 30 minutes it reads higher early in a slot and lower late in it [L2].") and the open-volatility note;
  - ETA50 per side, labelled "model, unconditional", the grid value in bars or "> 120 bars" for 999, never averaged or plotted (ARCH §8.5, R-63). This settles the S10 residual "[S18] ETA50 and first-touch display (D2)";
  - *ARCH §20.2 R-142, R-143, R-147 (2026-12-18):* a hold row in the info table: "held <k> bars · rival <▲/▼ name> +<lead> for <hCh>/<N_hold> bars [L1, K2]" (lead to 2 decimals, prior units, no "%"), and ETA50 of the shown target beside H ("within <H> bars; ETA50 <n> bars, model, unconditional").
  - the data-quality chip at bottom right, in R-106 item 12's words for the worst subsystem; on the live bar the feed joins it as "◐ feed delayed or no recent trade · live · provisional [L1]".
- **Theme:** v2's Classic / Custom colours (G_COL) fold into ⑩.
- **Remove:** `secN`. Whatever of the v2 renderer S17 kept for Classic is moved here, not duplicated.
- **Interfaces:** none new for the engine.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - in Classic on GC 1h and NQ 1h, the objects alive at the end are exactly 1 table, 1 zone box, 6 lines (5 glow + tether), 1 zone label and ≤ 3 iFVG boxes, plus path and cone objects only if toggled on;
    - the Classic zone's side equals `DOL side` on every bar;
    - the Classic label never contains "%" unless `k4On` (runtime scan);
    - no two tables share a position (static check);
    - Detailed on all datasets stays within the ARCH §16.3 caps;
    - no view contains an invalidation line, outcome trace, checks row, tradeability text, "BUY" or "SELL" (object and string scan);
    - a string scan of Detailed finds §9.3's detection-limit tooltip on the range-check cell, R-69's and R-94's sentences on the history-start cell, "model, unconditional" beside every ETA50, "> 120 bars" wherever ETA50 is 999 and never the text "999"; L-PCT passes;
    - the chip equals the words of the worst subsystem decoded from the probe's `dqCode` on every bar, with its counter checked as in S17, and is absent when all are OK;
    - the `tfWarn` and `hFell` fixtures of S17 show their Detailed rows; the default fixtures do not;
    - S17's toggle test is re-run for the session-level, HTF-level and structure-label toggles and for the imbalance toggle, which now draws FVG and OB boxes besides the iFVG boxes: each adds only its own objects, within the ARCH §16.3 caps;
    - *R-108, R-114:* a string scan finds "not a trade signal" as the Classic label's last line on every bar with a target, and R-114's sentence in the volume-context tooltip;
    - *R-142…R-147 (2026-12-18):* the Classic zone's target equals the shown (side, key) of S17's R-142 replay on every bar; on S17's fixture FX-NQ5-1218 in Classic, R-145's sentence is in the zone tooltip exactly on the bars where the shown target is buy-side and ≥ 2 bias rows read BEAR, "not a chance" is on every label, and "swept ✓" sits on class 9's bars; the Detailed hold row equals the probe's `hCh`, N_HOLD and rival on every bar of a 3,000-bar window.
  - **NOT RUN offline:** the visual comparison with `dev-notes/brief/reference_look.png`. It goes on the user's checklist.
- **Split point:** Classic (S18a) | Detailed (S18b).
- **Rollback:** revert.

### S19 · M26 Debug, the random-level baseline, invariants (≈ 350)

- **Read:** ARCH §13.1 (Debug, with the R-106 note), §18 (random-level baseline row), §6.2 invariants, §6.4 (the swept-key row); DOL §6.2, §15 (event codes); ARCH §20.2 R-5, R-7, R-91, R-106 (item 12).
- **Rulings 2026-12-11:**
  - the aggregate-flag check is strict: a bar whose selected event is 13 has every flag false (ARCH §20.2 R-91);
  - the X-assertions are computed by `check_apex.py` from the exports, so M26's counters are Debug aids (R-91).
- **Debug dashboard** at middle right:
  - gate clauses with values, and the effective W_cal and W_blk (ARCH §20.2 R-113: Custom is raised to 100·H when smaller);
  - dq per subsystem: the six of R-106 item 12 with their states and `dqCode`;
  - an event row per side: M06's selected destination and its codes, including RC_SHOCK (TR ≥ 3·A′, R-7) and displacement (on A′), derived bar-level for the selected event (DOL §6.2, §15). This settles the S8 residuals "event codes in the Debug panel" and "event-level codes RC_SHOCK and displacement";
  - calibration: the seven clauses, OE50 shifts, drift audit, slope, n, deff, and the ECE readout beside its floor;
  - range: n_eff and coverage per tercile, FQS factors;
  - resources;
  - *ARCH §20.2 R-142, R-147 (2026-12-18):* a DOL hold row: counts per `dolWhy` (1 first, 2 reached, 3 removed, 4 left the band, 5 replaced), shown-target changes per 100 engine bars, the share of ended holds that were reached while shown [R], `hCh`/N_HOLD with the rival's name and prior lead, and the hold's start bar.
  - There is no ledgers row (R-106).
- **Also:**
  - the candidate-pool lines, always on in Debug (S17's ② "liquidity map" toggle draws the same layer);
  - the 64-entry log ring with gated `log.info`;
  - invariant counters; object and ring counters;
  - `sweptKeys` / `sweptQ` (invariant 1's memory, ≤ 20,001 entries each, ARCH §6.4) are written only while View = Debug, so they are empty in Clean and Detailed. Invariant 1 is counted from the bar Debug is on (settles the S8 residual "[S17 / S20] `sweptKeys` / `sweptQ`").
- **OPTIONAL-OFF bounded random-level survival baseline,** a Debug readout "displayed targets vs random levels at the same distance": a ring of 5,000 H-bar excursions per side + 61 bins in the blended unit u, incremented on insert and decremented on eviction.
- **Interfaces:** none.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - Debug on NQ 1h, ES 5m, GC 1h and BTC 1h: 0 runtime errors, ≤ 4 tables;
    - every invariant counter is 0. Invariant 2 is counted on creation bars only. Later same-side pairs within 0.10·A are reported separately, including a pair made by an outward merge on the creation bar (ARCH §20.2 R-8, R-70);
    - baseline memory ≤ 10,122 floats;
    - in Clean and Detailed runs `sweptKeys.size()` is 0 on the last bar; in Debug it is ≤ 20,001;
    - on a fixture bar with TR ≥ 3·A′, the event row carries RC_SHOCK for that bar's selected event, and not on the bar before;
    - a grep shows that Debug never shows EV, Kelly, "EDGE ✓", ETA|hit, a live PoT, or any marker, ledger or verdict text;
    - *R-142, R-147:* on the four synthetic walks of S17, the Debug hold row's counts equal those that `dol_hold_eval.py` derives from the probe (per `dolWhy`, changes per 100 engine bars, reached share), on the last bar; on NQ 1h and ES 5m only the equality of counts is checked, and no rate is reported (DATA_TOUCH; DEV-73).
- **Rollback:** revert.

### S20 · Hardening and release candidate (≈ 300) · **milestone**

- **Read:** ARCH §2, §15, §16 and §17.5 (with the R-106 notes), §20.2 R-73, R-74, R-94, R-106 (items 8 and 12); OFFLINE_TOOLCHAIN §7.1.
- **Rulings 2026-12-11 (ARCH §20.2 R-70…R-92):**
  - the probe exports `vState` −1…2, `dqCode`, `newMask`, `gateBits` and M03's reason bits as R-73 packs them (or unpacked), and fixes the titles in `contracts/apex.json`. `dqCode` follows R-106 item 12 (R-73's slots with chart type at j = 2, feed slot 0; exported since S16b). SUT-R's exporter writes the chart state at j = 2 (0 offline) and no costs state (a SUT-R follow-up, done before P6-S1 compares `dqCode`);
  - the M20 fields the S16b probe added (R-106 item 8) keep their titles in `contracts/apex.json`;
  - every parity residual that SUT-R's raw re-run explains is named "nine-digit comparison" (R-72, VALIDATION_PLAN DEV-51);
  - the dated STEP_LOG FOLLOW-UP (2026-12-11) lists the built-step checks (S3-S9) that this step's review closes. Items there that only served M22 or M23 are recorded "REMOVED by R-106";
  - `engineStart` gates Phase B only (R-78).
- **Rulings 2026-12-11 (ARCH §20.2 R-96, R-97, R-100):**
  - the T5 probe exports `etaStarUp`, `etaStarDn`, `engine`, `eta50Up` and `eta50Dn`, R-93's tuples flattened as the tools README "Probe export contract" names them, and ATR14, ATR200 and `atrE`, under exactly those titles in `contracts/apex.json` and with no `priorCell` (R-96, R-100);
  - `f_structure` returns the open of row bar i + 1 as the STF and HTF pivots' wT1, and the HTF FVG's wT1 becomes the third candle's open (R1's `time[1]` on the arrival bar);
  - the request element ledger is re-counted;
  - every bar whose `eqCount`, RC_EQ or "EQx" text changes is listed with its cause (R-97).
- **Rulings 2026-12-12 (ARCH §20.2 R-102…R-105; VALIDATION_PLAN DEV-55):**
  - the planted controls (R-67's, R-94's PC-DS1…PC-DS6 with PC-DS5 named for C1, and R-106's PC-CZ1) re-run first, on the whole `NQ_1h.csv.gz` and `ES_5m.csv.gz` files and on no other dataset;
  - R-67's tail and cap are read only on pairs over those whole files (NOT APPLICABLE elsewhere, never a pass);
  - the ring class runs only in its hardened form.
- **Rulings 2026-12-18 (ARCH §20.2 R-142…R-149, the DOL accuracy fix), carried here:**
  - `contracts/apex.json` gains the R-148 probe titles (`dolId` key, `czSide`, `hCh`, `dolWhy`, `pPrior(dolLv)`, d(dolLv), rival side, key and prior, hold start bar);
  - **T5 start:** `DOL side` and the shown key are compared under R-148: a disagreement is attributed to "hold phase (R-142)" only when both runs' shown targets are live in both pools, each run's R-142 replay from its own probe reproduces its target, and the disagreement ends on the first engine bar where both runs start a new hold; otherwise it is unattributed. The planted control PC-HOLD1 (`hCh` off by one on one bar of the later-start run) runs first with the other planted controls and must FAIL;
  - **SUT-R follow-up (Phase 6 tool builder, before any P6-S1 or VP-R6 comparison of the shown target):** R-142, R-144 and R-146's DS of `dolLv` are implemented in SUT-R from ARCH, and SUT-R's own hold agrees on every engine bar with `dol_hold_eval.py`'s replay (i) run on SUT-R's R-148 fields (revised after review, 2026-12-18: `checks/r142_dol_hold_sim.py` is evidence for the parameter choice only, not a parity oracle). Until then P6-S1 reports the shown target as NOT RUN with the cause "SUT-R hold pending";
  - `RC_RESULTS.md` repeats S17's synthetic gate table (five values, S16 file vs release candidate) and states that no rate was computed on a D1-D10 file;
  - the USER_GUIDE (Phase 7) explains the hold in R-147's words, the trade-off it sets (fewer changes against the chance that the target on screen is reached, ARCH R-142), and that "Draw Score" measures nearness against recent targets, not a chance (R-146).
- **Rulings 2026-12-17 (ARCH §20.2 R-107…R-120), carried here:**
  - **R-112, carried item on the S6 code, exact text:**
    - R7 becomes `request.security_lower_tf(syminfo.tickerid, ltfTf, R7Bar.new(high, low, time), ignore_invalid_timeframe = true, calc_bars_count = 100000)`;
    - `var int r7From = na` is set once, to `time`, on the first chart bar whose R7 array is non-empty. Only display code and the probe read it, never §13 (L-BIX);
    - while `r7From` is after the first bar and sessions are read, the Detailed history-start cell (S18) adds "Session highs and lows before <date> NY are approximate: the platform sent no lower-timeframe bars for them [L1].";
    - tools: `lint_apex.sh` L-LBI accepts exactly this named argument, with this literal, on the single `request.security_lower_tf` call in §08. A self-test control requires that any other `calc_bars_count` FAILS. The probe adds `r7From`. `t5_eval.py` compares a pair's session-derived fields only where both runs' `r7From` are at or before the later run's first bar; otherwise they are NOT RUN with the cause "R7 coverage". Unit tests cover both cases;
  - **R-119:** `t5_eval.py` reads every R-68 tolerance τ as max(τ, E), where E bounds the 10-decimal export error of the tested expression:
    - unit identity: max(1e-9·U, 1e-10);
    - seed law and n\*: max(1e-9·U_F,j, 2e-10);
    - X identity: max(1e-9·max(1, X), 1e-10 + 1e-10·(1 + X)/U).
    It reports, per file, the bars where the floor binds. Unit tests use a synthetic small-unit file;
  - **R-110:** R-69's three disclosures are release blockers: the formation date in every alert that names a target (S16), the first-bar sentence in the target tooltip (S17), and the Detailed history-start sentence (S18). Their string scans are re-run on the release-candidate file. A miss fails S20 and cannot be recorded as a Phase 6 item;
  - **R-116:** the size report compares against the S11 baseline: 6,184 lines, 4,440 of them code (ARCH §16.5).
  - **VALIDATION_PLAN DEV-62 (V-8, V-15; 2026-12-17), carried item on the S9-S12 tools, exact text:**
    - `t5_eval.py` labels a pair NOT RUN with the cause "missing timeframe", never a pass, when either run's meta lists a non-empty `missing_timeframes` or `unknown_tickers`, or when the chart has k > 1 (ARCH §16.1 R7 grid) and the run was made without a `--lower` file. Unit tests cover all three cases, and one such planted run joins the controls and must come out NOT RUN;
    - `RC_RESULTS.md`'s header records the SHA-256 of `APEX_ULTIMATE.pine`, of each harness file used (`run_pinets.mjs`, `t5_eval.py`, the T5 probe), the PineTS and node versions, the data SHA-256, and each run's `missing_timeframes` and `unknown_tickers`;
    - a result is written only for a build commit whose step gate passed before that commit (STEP_LOG).
- **Rulings-vp verifier fixes (2026-12-17), carried here:**
  - **VALIDATION_PLAN DEV-61 (EP-11), carried item on the header and the docs, exact rule:** "in release wording (the user guide, the release notes, the script header and any text outside the chart that states a K4 "%" or calls the displayed values calibrated probabilities): "| a K4 "%" figure, or the statement that the indicator shows calibrated probabilities | AC-11 **and** the held-out real-stream FLR of this entry reported for D1-D4 |". Until both hold, release text describes K4 without a "%" figure." The on-chart rule (K4 only when `k4On`, plot titles such as "na until calibrated") is unchanged;
  - **ARCH §20.2 R-121 (CR-1, Pine part), hardening item on the S9 code:**
    - `lint_apex.sh` gains L-MED: inside `method stepOcc(SlotTab this, …)` the `.ring.set(` line sits under `if not na(oldSlot) and this.n > 0` and the `this.sum :=` line under `if not na(x)`, and no other function or method that takes a `SlotTab` writes its `ring`. A self-test control with the `this.n > 0` guard removed must FAIL. Expected on the release-candidate file: PASS (0 paths by which na enters `slotStats`' `tmp`);
    - the comment above `slotStats` gains: "No na enters tmp: stepOcc writes only sum / n with n > 0 over non-na values, and only positions k < cnt are read (ARCH §20.2 R-121).";
    - report only: a PineTS fixture of `array.median` on [1, na, 3] records PineTS's value (its source drops na, so 2 is expected). The TradingView value may be read at user compile checkpoint 3; a difference changes nothing in APEX while L-MED passes;
  - **VALIDATION_PLAN DEV-72:** at this milestone, "PASS (floored tolerance only)" and "PASS (amended rule only)" count as a pass of the gate and keep their labels in `RC_RESULTS.md` and the STEP_LOG result line. AC-5 is Phase 6's and follows DEV-72's table.
- **Input hygiene:**
  - ≈ 66 inputs in groups ①-⑪ (ARCH §17.5 as amended by R-106);
  - `display = display.none`, `minval`/`maxval`, an exact `active` map, tooltips;
  - a check that the default inputs draw the DOL only.
- **Header:**
  - an honesty statement: the typed-number rule, evidence levels, the NOT RUN items, and "no BUY/SELL signals: this indicator shows the draw on liquidity only (user decision 2026-12-16)", and "no machine-learning model; one on-chart calibration estimator (OE50)" (ARCH §20.2 R-110);
  - comment ledgers, re-counted: requests (8 / 60 with R7 in the object form, 10 / 60 only with the recorded scalar fallback; ARCH §20.2 R-29), plots (22) and drawings (caps);
  - *DEV-61 (EP-11):* the header states no K4 "%" figure and does not say that the indicator shows calibrated probabilities, unless the AC-11 result and DEV-61's held-out real-stream FLR for D1-D4 are both reported and linked in the header (rule above).
- **Clean-up:**
  - remove every dead-code register item not yet removed (`f_Ac`, and any unreferenced function, constant or input found by grep);
  - remove every transient parity plot. The S11 M20 plots (`nHPack`, `covPack`, `coneCode` and the rest of "PARITY S11", L6170-6184) go only after the T5 probe carries their fields (S16b) and the milestone reads them there (R-106 item 8);
  - rewrite every comment that still names S13, S14 or S15 as a future owner (dead-code register; grep "S13\|S14\|S15" outside experiment references such as "E7 S15"), and every comment that describes removed marker, ledger, scenario, M22 or M23 behaviour without naming those steps (grep "marker\|ledger\|M22\|M23\|scenario colour" over comment lines; the register lists the S11-commit lines). The ARCH §5 section markers ("// §NN") are not marker wording;
  - `f_window` (L4130, called under a condition at L4968) reads `high[k]` / `low[k]`: move the reads out of the conditional call or record that TradingView's compile shows no CW10003-style warning (S8 residual);
  - `lint_apex.sh` L-REQ counts the R7 object as 1 tuple element: correct the count, or record the rule that the header ledger follows, so that the ledger and the lint agree (S6 residual);
  - run the full lint pass with every lint blocking.
- **Full harness dry run, OFFLINE_TOOLCHAIN T1-T10:**
  - T3 self-test on each dataset; T4 prefix;
  - **T5 start**, skips 250, 1,000 and 1,009, the planted controls re-run first:
    - history-dependent displays per VALIDATION_PLAN §1.3 as amended by DEV-47 and DEV-56;
    - K4 identity per DEV-48 and DEV-54: NOT RUN on every SUT-P dataset, reported, never counted as passed (ARCH §20.2 R-95);
    - targets per R-67 and ATR-unit float plots per R-68 (DEV-50);
    - `DOL side` per R-106 item 9;
    - the M20 plots per R-106 item 8, with the length condition read from the probe's M20 fields;
    - DS on ES 5m per ARCH §20.2 R-61, and DS on every dataset per R-94's ring class (DEV-53);
  - T6 reload (default inputs); T7 live approximation;
  - T9 perturbation: volume → NaN, deleted bars, a spliced roll gap, DST weeks, 1m and 1D charts, `--bars 300`;
  - T10 objects and ms/bar;
  - results go to `apex/APEX_TESTS/phase5/RC_RESULTS.md` with script and data SHA-256 and the exact commands.
- **Contract:** `contracts/apex.json` is mapped to the 14 data-window titles (VALIDATION_PLAN §1.3 as amended by DEV-56).
- **Gate configuration (added 2026-12-17, round 2):** `gate_steps.conf` gains an S20 line (appended): field 5 = 1 and field 6 = 120; G5 the 14 data-window plots (no transient plot is left to name); fields 7-13 as S16's, with the probe extended by this step's exports (R-96, R-100) and the M20 fields. `step_gate.sh 20` reads it.
- **Size report:**
  - lines, functions, and `var`s per scope: an estimate against the 1,000-per-scope limit, counted separately for the global scope and for the largest engine-step scope;
  - the number of transient parity plots left (must be 0; `reality_apex.mjs --step 20` applies the limit 0, S12's tools change);
  - the plot count of the Phase 6 probe `apex/validation/stress/probes/apex_probe.pine` once that file exists, against DEV-56's ≤ 42 only if it is to be compiled on TradingView. The PineTS-only T5 probe that milestone runs append is not counted (VALIDATION_PLAN DEV-57 as amended 2026-12-17, round 2).
  - The IL-token count cannot be read offline (only an overflow is reported, `limitations.md` "Compiled tokens"), so user compile checkpoint 3 is the only size test.
- **User checklist** (in-platform):
  - compile;
  - check that the default chart shows only the DOL target;
  - Bar Replay Forward over 200 bars against a fresh load;
  - one live alert compared with the chart after a reload;
  - the Profiler on a 20k-bar 1m chart;
  - note the first-bar time in the tooltip, reload, and expect that a target formed before the first bar may change (ARCH §20.2 R-69).
  - *R-108:* a phone-width screenshot of the default chart shows the label's last line "not a trade signal";
  - *R-111:* switch a chart to Heikin-Ashi and back. The target gives way to the notice "● non-standard chart: DOL off; use standard candles or bars [L1]" and then returns;
  - *R-112:* on a 1h chart, read `r7From` (Detailed) with OR15 off and on, and again after a reload a day later.
- **Docs (with Phase 7):**
  - the USER_GUIDE says plainly that APEX draws the draw on liquidity and gives no BUY/SELL signals;
  - the USER_GUIDE carries R-110's model wording, R-115's back-adjustment advice and R-117's sentence that H counts bars, not clock time (with synthesis EP-17);
  - its Limitations paragraph uses APEX_DATA_LIMITATIONS §6.1;
  - R-94's Draw Score disclosure ("Draw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another target (a level formed before this chart's first bar), both Draw Scores can differ for up to 500 bars.") is added to APEX_DATA_LIMITATIONS §6.1, which does not carry it yet, and to the USER_GUIDE;
  - the Advanced age-cap input (off) gets a tooltip that calls it a reproducibility switch, not an evidence-based setting (R-69);
  - *DEV-61 (EP-11):* the USER_GUIDE and the release notes describe K4 without a "%" figure and make no "calibrated probabilities" claim until the AC-11 result and DEV-61's held-out real-stream FLR for D1-D4 are both reported; the text then links both (rule above).
- **Acceptance:**
  - G1-G6 and the milestone gate;
  - T1-T10 pass per their pre-registered criteria, notably **T6: 0 mismatches on signal plots** (v2: 186-779) and T10 objects within caps;
  - the plot count is 22 with 0 transient;
  - any failure is fixed in this step or recorded as a blocking Phase 6 item, except R-110's release blockers, which must pass here;
  - **release-wording check (DEV-61, EP-11):** a scan of the header comment block, the USER_GUIDE and the release notes (those that exist; Phase 7 repeats it on the final texts) finds no K4 percentage (a number followed by "%" in a sentence about K4, PoT or the reach probability) and no "calibrated probabilit" claim, unless the same document links the AC-11 result and DEV-61's held-out FLR for D1-D4. Expected now: none found, because neither result exists. A hit fails this step;
  - **user compile checkpoint 3** (required before Phase 6 claims anything about TradingView).
- **Rollback:** revert to S19.

---

## 3. Checkpoints, order and effort

*R-106 (2026-12-16): S13, S14 and S15 are REMOVED. S16 is the milestone after S9, with user compile checkpoint 2. S20 stays the final hardening and release-candidate milestone.*

| Step | Modules | Changed lines (est.) | Milestone / checkpoint |
|---|---|---|---|
| S0 | — | 80 + tests | probe decision (enum vs string) |
| S1 | M25/M26 legacy | 500 | display-only identity check |
| S2 | M17/M21 legacy | 500 | interim selection |
| S3 | M01, M02 | 450 | reload dependence removed (T6 on DOL Price) |
| S4 | M13 (+M14 requests) | 400 | requests 8 / 60 |
| S5 | M03, M08, M18 | 400 | — |
| S6 | M12, M14 | 500 | — |
| S7 | M04, M05 | 550 | — |
| S8 | M06, M07 | 500 | — |
| S9 | M09, M10, M11, M15, M16 | 550 | **milestone T5**; user compile 1 |
| S10 | M17 (+M21 constants) | 500 | — |
| S11 | M20 | 450 | — |
| S12 | M21 (+ v2 ledger removal, R-106) | 600 | — |
| S13 | M22 | — | **REMOVED by R-106** |
| S14 | M23 (+M19) | — | **REMOVED by R-106** (milestone moved to S16) |
| S15 | M23 ledgers | — | **REMOVED by R-106** |
| S16 | M24 DOL alerts | 350 | **milestone T5**; user compile 2 (R-106) |
| S17 | M25 Clean "DOL only" | 550 | — |
| S18 | M25 Classic/Detailed | 450 | — |
| S19 | M26 | 350 | — |
| S20 | all | 300 | **milestone T5 + T1-T10**; user compile 3 |

- **Expected file size** at S20: ≈ 3,600-4,000 lines (*R-106: likely lower, since M19, M22 and M23 are not built; S20 reports the count*).
- **All 26 modules are covered:**
  - M01-M02 (S3), M03 (S5), M04-M05 (S7), M06-M07 (S8), M08 (S5);
  - M09-M11 (S9), M12 (S6), M13 (S4), M14 (S4/S6), M15-M16 (S9);
  - M17 (S10), M18 (S5), M19 (S14; **REMOVED by R-106**), M20 (S11), M21 (S10/S12);
  - M22 (S13; **REMOVED by R-106**), M23 (S14/S15; **REMOVED by R-106**), M24 (S16), M25 (S1/S17/S18), M26 (S1/S19).
- **Parallel work that never touches the `.pine`:**
  - Python parity references for S5 (E7), S6 (E8), S9 (E4/E1), S11 (E1), S12 (probe brute force), S13 (E12), S15 (O7 re-simulation) (*R-106: the S13 and S15 references are kept as research tools; no step uses them*), prepared by a test-support agent in `apex/APEX_TESTS/phase5/ref/` before the step that needs them;
    - ready: apex/APEX_TESTS/phase5/ref/ref_s3_atr.md (verified pass_with_fixes)
    - ready: apex/APEX_TESTS/phase5/ref/ref_s4_htf_levels.md (verified pass_with_fixes)
    - ready: apex/APEX_TESTS/phase5/ref/ref_s5_structure.md (verified pass_with_fixes)
    - ready: apex/APEX_TESTS/phase5/ref/ref_s6_sessions.md (verified pass_with_fixes)
    - ready: apex/APEX_TESTS/phase5/ref/ref_s9_vol.md (verified pass_with_fixes)
    - ready: apex/APEX_TESTS/phase5/ref/ref_s10_prior.md (verified pass_with_fixes)
    - ready: apex/APEX_TESTS/phase5/ref/ref_s11_cone.md (verified pass_with_fixes)
    - ready: apex/APEX_TESTS/phase5/ref/ref_s12_calib.md (verified pass_with_fixes)
    - ready: apex/APEX_TESTS/phase5/ref/ref_s13_risk.md (verified pass_with_fixes)
    - ready: apex/APEX_TESTS/phase5/ref/ref_s15_o7.md (verified pass_with_fixes)
  - the θ export protocol for new prior cells (ARCH §8.2), which is a Phase 6 data task.

## 4. Definition of done for Phase 5

1. `apex/APEX_ULTIMATE.pine` passes G1-G6 at S20, and the harness T1-T10 meet their pre-registered criteria, or the failures are listed as blocking Phase 6 items.
2. Every module of ARCH §3 exists with the interfaces named in its step card, except M19, M22 and M23, which the user's decision of 2026-12-16 removed (ARCH §20.2 R-106). No placeholder remains (spec prohibition 22).
3. The lints show: "%" only via `f_fmtProb`; no L5 words; no `last_bar_index` in state; `timenow` only in the delayed-feed display; 8 requests / 60 elements; every output tagged.
4. `STEP_LOG.md` holds every step's gate output with SHA-256 values; `snapshots/` holds every step's file.
5. The user has the in-platform checklist. Phase 6 then runs the pre-registrations of ARCH §19.2 (P6-P1 gate, P6-F1, P6-R1, P6-S1) and E13's 60 tests before any "non-repainting" or performance wording is written. P6-M1 (kill rule), P6-M2 (marker rate), P6-M3 and P6-B1 are OUT OF SCOPE by user decision: the release makes no claim about markers, trades or costs (ARCH §20.2 R-106; VALIDATION_PLAN DEV-56).
6. With default inputs, the chart shows only the DOL target: one line or box and one label (ARCH §20.2 R-106 item 5). Every other layer is one toggle away, and the Classic look is one click.
