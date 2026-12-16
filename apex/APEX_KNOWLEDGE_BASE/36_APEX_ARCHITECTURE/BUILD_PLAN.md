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
- **Plot budget:** a grep count of `plot(`, `plotshape(`, `plotchar(`, `bgcolor(`, `fill(` and `alertcondition(` calls, with any non-constant colour argument counted twice, stays ≤ 64; transient parity plots ≤ 31 and listed by name in `STEP_LOG.md`; S20 removes them all. *R-106 (2026-12-16): the shipped script now has 22 plot counts (14 data-window plots + 8 `alertcondition`s), so from S12 on the transient cap is **42**, and the total stays ≤ 64 at every step (the v2 plots still in the file count until S17 removes them).*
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
- `DOL side −1/0/+1 [K2·L4]` (the Clean target's side) is in the target class: a disagreement is attributed only as carried hold state from an R-67-attributed target disagreement (ARCH §20.2 R-106 item 9). The probe adds `leadSide` and the hold counter.
- The M20 ring displays (Range q10/q90 at H, Range coverage) and their count plots are tail-only (≥ 98% over the last 1,000 bars). The tail binds only on a pair whose later run has every tercile's k = H ring full (W_g = 33·H values) and the coverage ring full (N_cov origins) at the first bar of the tail window, read from the exported counts. Otherwise the result is **NOT RUN**: the agreement is reported and never counted as passed (ARCH §20.2 R-106 item 8; VALIDATION_PLAN DEV-56).

**Rollback (every step):**
1. `git revert` the step commit, or restore `snapshots/S<k-1>.pine`.
2. Record the failure and its cause in `STEP_LOG.md`.
3. Re-run the step, split at its split point if it failed twice.

No later step starts while a step is rolled back.

---

## 2. Steps

The order follows the dependency graph (ARCH §3.2): display and scoring removal first, so that the old code stops pulling on removed variables; then the foundations (M01/M02); context (M13, M03, M12, M14); the liquidity core (M04-M07); volatility (M09-M16); ranking (M17); forecast (M20); calibration (M21); risk (M22); signal (M23); alerts (M24); visuals (M25); debug (M26); hardening.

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
- **Rendering:** path and cone polylines rebuilt only on a signature change at `islastconfirmedhistory or (islast and isconfirmed)`, plus the path-end label. Grey for now; the colour is wired in S17.
- **Remove:** v2 `f_reachD`/`f_reachClass` (L1447-1462).
- **Interfaces:** `coneQ(k, tau)`; `coneStatus`; `nEffH`; `EM_H`; `M_Hg`; `covHat`; `fqs`.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - q10/q50/q90 at k = H equal E1's U3 Python band code (`apex/validation/python/experiments/E1_forecast_paths/e1_eval.py`, same ring contents) to ≤ 1e-9 ATR on NQ 1h and ES 5m;
    - **A-19 parity:** k = H quantiles from the incremental mirror equal a full re-sort on every bar of a 3,000-bar window;
    - the Pine's full-history coverage equals `ref_s11_cone` exactly; NQ 1h at **H = 20** (uncapped) is within 3 pp of 0.80 (reference 0.780), reported with Wilson on n_eff; NQ 1h at H = 60 (0.736, A-44-capped, no coverage claim) and NQL_1h at H = 60 (0.789) are reported, not gated (ARCH §20.2 R-35);
    - status changes occur at the bar counts predicted by ARCH §9.2 (± tercile variation; reported) where no cap applies (NQ 1h at H = 20; BTC 1h at H = 60);
    - **caps:** on ES 5m and NQ 1h at H = 60 the status stays PROVISIONAL with "range provisional beyond 40 bars on CME 5m-1h (E17)" at every n_eff ≥ 10, and with "Range needed for markers = Full" no marker appears there; on ES 5m at H = 20 and on BTC 1h at H = 60 NORMAL is reached at n_eff ≥ 25; on a 15m chart at H = 40 the 15m cap text shows;
    - the polyline rebuild count ≤ the number of signature changes;
  - G5 IDENTICAL on the q10/q90 plots.
- **Split point:** rings + quantiles (S11a) | coverage + FQS + rendering (S11b).
- **Rollback:** revert. If PineTS time exceeds 2× S10's, apply ladder rung 4 (6 anchors) and record it.

### S12 · M21 Calibration: probes, block ring, OE50, gate (≈ 550)

- **Read:** ARCH §10 (whole), §3.3 edge E-1, §15 rule 12.
- **Rulings 2026-12-11:** one gate per H on the O5 window; clause (f) grades the role-1 subset; O1 reads the O5 shift (ARCH §20.2 R-89). The ref_s12 readings in R-89 are adopted (n_b and deff of the last gate evaluation; the probe window bar₀ + 1…bar₀ + H; clause (e) on M09's Phase A tercile of bar t).
- **Rulings 2026-12-12 (S10 re-review; ARCH §20.2 R-103, R-104, R-105; VALIDATION_PLAN DEV-55; tools only, no `.pine` change):** before S14's milestone reads the ring class, `t5/t5_eval.py` derives the ring bound b from the declared prior-cell static clause and the skip (a RESEARCH pair below skip 1,000, a file with no stated bound or a mismatched `--ring-from` is an input error), gates η*-against-target presence inside C1, reads R-67's tail and cap only on pairs over the whole milestone file (NOT APPLICABLE otherwise, never PASS, with the break-even lengths printed), and labels the window assert, the no-sigma count and "last attributed ≤ last Σ + 499" as checker sentinels or reported, while `t5/mk_controls.py` names C1 for PC-DS5 and `test_t5_eval.py` / `test_mk_controls.py` cover each case.
- **Probes:**
  - the `Probe` type;
  - issue on τ mod S_p = 0 after warm-up: the nearest **eligible** candidate (states 4, 5, 6, 11) per side per bucket; role 1 = T_σ while eligible: in T_σ's bucket the probe is T_σ, also during a challenger period and when a nearer candidate is in that bucket (ARCH §20.2 R-64); no role-1 probe while T_σ is none or outside [0.25, 6]; frozen `pDisp` (O5 shift at b(d̃)) and `pPrior` (ARCH §20.2 R-20);
  - a FIFO pending queue ≤ 14·(⌈H/S_p⌉ + 1) (worst 210 at H = 40), each probe storing its issue `bar_index` bar₀;
  - **O(1) resolution** with global hiH = `ta.highest(high, H)` / loH = `ta.lowest(low, H)` when `bar_index` − bar₀ = H (bars, not τ); after a bar on which the engine did not run, the first engine bar reads hiH[j′ − H] (≤ 400, else discard); windows holding a HOLE are discarded and counted; GAP windows are kept (engine step E2; ARCH §10.2; FORECAST FI-1, RT_math).
- **Block ring:** a flat array with a stride of **144** (142 statistics + first/last issue `bar_index`; ARCH §6.1, §10.4); block index = floor(τ₀ / W_blkτ) with W_blkτ = ⌈W_blk / ρ_tpl⌉; W_blk floored at ⌈W_cal / 250⌉; B_max = ceil(W_cal / W_blk) + 3 ≤ 253; a full ring evicts its oldest block (counted), so the array never exceeds 36,432 floats; window membership by bar stamps.
- **ref_s12 D1-D13** (block creation and closure, window exit, ē and V, update on bars with ≥ 1 record, slope refresh on τ mod 50, span, late-before-HOLE, bin formulas, the (e)/(e′)/(f) edges, comparisons by TradingView's nine-digit operator rule (ARCH §20.2 R-72 supersedes D11's raw gate comparisons; the Pine is unchanged), ρ_tpl = 1.0 without a template, B_d rounding) and the literal OFF slope bound 1.33 are adopted; ring saturation and `k4On` flicker are reported (ARCH §20.2 R-40).
- **Running sums:** one 142-value window accumulator plus running Σ S_g², Σ S_g·N_g, Σ N_g² per variance group; add on resolution, subtract on eviction; optional full recompute at block close (ARCH §10.4). No per-resolution pass over the ring.
- **OE50:** shifts with m = 50 and the weighted PAV (weights 50 + n_b) applied to the seven shifts (ARCH §10.3); `pDisp`.
- **Drift audit:** S₀ and V₀.
- **The gate** (one per H, on the O5 window; R-89): clauses (a)-(g); the off-hysteresis; deff; the normal-mixture CS u(v) (ρ = 10, α = 0.05); the binned logistic slope (20 logit bins, IRLS every 50 bars); the K4 interval max(5 pp, 1.96·√(deff·p(1 − p)/n_b)); the ECE readout with its noise floor (readout only).
- **Wire the read API:** `f_shift`, `f_isK4` (E-1).
- **Remove:** the v2 survival surface and accuracy ledger (`sUp`/`sDn`, `f_bump`, `f_surv`, `f_empPoT`, `f_potBase`, `stN`… arrays, `f_wilson` on raw counts; L1152-1172, 1387-1423, 509-521). The bounded random-level baseline returns in S19.
- **Interfaces:** `pDisp*`; `k4On`; `k4Half` (the interval); gate clause states (bools); `oeShift[7]`; `driftFired`; `calN`, `calDeff`.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - probe outcomes y equal a Python brute force (max high or min low over (t₀, t₀ + H]) for every probe on NQ 1h (0 mismatches);
    - per-bar debug plots of n, k, S and V over the window equal a Python recomputation from the exported probe stream (relative error ≤ 1e-9), which also checks the running sums against a full recompute;
    - memory and time stress: Custom H = 5 with W_cal = 20,000 on a 4h and a daily series runs without a collection-size error, and the block ring never exceeds 253 blocks;
    - a run with bars removed so that the engine skips a resolution bar resolves those probes late with the shifted read and matches the Python brute force;
    - an assert shows no probe contributes before t₀ + H;
    - a runtime scan of every label text in the harness JSON shows "%" only where `k4On` is true or the number is R;
    - **T5 start-point:** `pDisp` is identical for skips 250 and 1,000 once both runs hold ≥ W_cal + H + 513 bars (+ ≤ one block of alignment). `k4On`, S, V and the logit bins are declared history-dependent (they sum `pDisp` frozen at issue): reported, with identity required only where both runs hold ≥ 2·W_cal + H + 513 bars before the compared window (ARCH §20.2 R-39). Use `NQL_1h.csv.gz` (17,488 bars), H = 20: `NQ_1h.csv.gz` has only 6,271 bars, fewer than W_cal + H + 513 + the 1,000-bar skip = 11,533 even at H = 20 (W_cal = 10,000 for every H < 90), so on it the test could never run (RT_pine; VALIDATION_PLAN AI-V6). If the pools differ between the two runs, report the pool difference first (ARCH §10.4 caveat);
    - gate clause states on NQ 1h and BTC 1h over time are reported (availability preview for P6-P1; no pass threshold here);
  - G5 IDENTICAL on `pDisp`/`k4On`.
- **Split point:** probes + blocks + OE50 (S12a) | gate + intervals + readouts (S12b).
- **Rollback:** revert. If the block ring breaks memory or time, halve B_max by doubling the W_blk floor and record the change.

### S13 · M22 Risk Assessment (≈ 400)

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

### S14 · M23 Signal state machine, scenario, reason codes, M19 tags (≈ 550) · **milestone**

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

### S15 · M23 Ledgers, placebo, verdict, marker text (≈ 450)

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

### S16 · M24 Alerts (≈ 300)

- **Read:** ARCH §14, §15 rule 10.
- **Rulings 2026-12-11:** class 13 fires on the first engine bar with 0 ≤ e − `time_close` ≤ max(30 min, chart TF), once per tier-A event (ARCH §20.2 R-85); class 14 fires on an engine bar where a subsystem is BLOCKED and was not on the previous engine bar, every subsystem counting as OK before the first engine bar (R-74). Acceptance adds a 1h fixture with a tier-A event at 14:45 that alerts on the bar closing 14:00.
- **Bundled `alert()`:** one per confirmed bar in priority order (class 9 directly after class 8), with `alert.freq_once_per_bar_close` and the message templates of ARCH §14 (decisive words first; prices via `format.mintick` with no thousands separator; U+2212 minus; the dq suffix); every message of classes 1-12 carries "(not an edge)" and its type tag; under fixed sizing the label reads "CRR′fix"; dedupe keys, class triggers (class 10 needs a rank at t−1), toggles (bundled `alert()` only) and the provisional sweep per SUT-R; titles provisional until S20 (ARCH §20.2 R-51).
- **Fifteen `alertcondition`s** at global scope from confirmed flags, with constant messages and `{{plot("…")}}` placeholders.
- **Dedupe:** a `var` key per class.
- **Opt-in provisional sweep** in §14: `alert()` only, `freq_once_per_bar`, monotone, displayed target only, message prefix "PROVISIONAL".
- **Formation date** (ARCH §20.2 R-69): a message that names a target carries the date the level formed, for example "DOL SSL 6853.50 · NY PM low formed 2026-01-21 · 1.8 ATR [L2]". The target can depend on the loaded history (R-67), and the date lets the user compare two charts.
- **Remove:** the v2 alertconditions (L2304-2307), mapped to the new classes.
- **Interfaces:** the alert toggles (group ⑨).
- **Acceptance:**
  - G1-G6 (G5 with `--alerts`, messages compared, H-11);
  - **behavioural:**
    - every alert event lies on a bar whose confirmed flag is set;
    - 0 duplicate (class, key) events per run;
    - a string scan finds "not an edge" and a type tag in every class 1-12 message, and no "," inside any printed price (ARCH §20.2 R-51);
    - every message that names a target carries its formation date (R-69);
    - the live approximation `repaint_test.mjs … --mode live --live-bars 24 --ticks 3 --alerts` shows 0 confirmed-class alerts on unconfirmed ticks, and the provisional class appears only with "PROVISIONAL" (OFFLINE_TOOLCHAIN T7, reported as an approximation);
    - the plot + `alertcondition` count is ≤ 64 (lint), counting transient parity plots and series-colour plots twice (ARCH §16.2).
- **Rollback:** revert.

### S17 · M25 Clean view, colours, data window (≈ 550)

- **Read:** ARCH §13.1 (Clean), §13.3-§13.6, §12.5, §9.1, §9.5.
- **Rulings 2026-12-11:** the chip's subsystems and states follow ARCH §20.2 R-74 (an EMPTY or STALE event list is DEGRADED, "event risk unknown"); the path anchors at the last engine bar (R-91); the N4 and N11 status texts read M14's event name and minutes and M17's d and live approach distance (R-90); the SUT-R visual readings of R-90 are adopted.
- **Inputs:** View (Clean / Detailed / Debug) and Look (APEX / Classic) skeletons; marker palette (Green / Red | Blue / Red); text size; up-colour convention; label position.
- **Persistent objects with setters:** both leading-target lines and labels (DS or the K4 text via `f_fmtProb`); the status label (two lines; first failing check); the path-end label; the plan lines and invalidation line while live.
- **Colours:** markers and outcome tags restyled; path and cone coloured by the scenario state (the colour enters the polyline signature); the "✕ invalidated" dashed grey for ⌈H/6⌉ bars.
- **DQ chip** at bottom right, only when a subsystem is not OK.
- **Layout:** the collision rule; light-background ink.
- **Remove:** the v2 Clean delete/recreate renderer (L2351-2363, L2389-2410, L2420-2454), except the neon-zone drawing code, which S18 moves into the Classic preset.
- **Data window:** finalise the **18 typed data-window plots** (ARCH §13.6): plots 11-12 per ARCH §20.2 R-49 (the LIVE scenario's frozen I and decision-bar CRR′, else the leading side's plan, else na); 13-14 pooled in U0 (R-36); 16 the engine value held on the unconfirmed bar; 18 the O1 gate at the selected H (R-49). The `inLockout` live-bar display reads the last confirmed engine state (R-54). `f_fmtR` added beside `f_fmtProb` (K4 only; R-41).
- **History disclosure** (ARCH §20.2 R-69):
  - the target tooltip reads, for example, "formed Wed 21 Jan 13:45 NY [L1] · age 2,978 bars [L2]" (age = `bar_index` − `confBar`);
  - when formT is before the chart's first bar, the tooltip adds "Formed before this chart's first bar (Tue 20 Jan 10:55 NY): trades before that bar are not checked [L1]";
  - the Detailed panel shows once "History starts Tue 20 Jan 10:55 NY [L1]. Levels that formed before it are not known; a chart with more history can show an older untraded level as the target [L1].";
  - `var int firstBarTime = time` is read only by this display code, never in §13 and never in a `plot()`; L-BIX flags any read of it in §13 or in a `plot()`;
  - no "%", no L5 word, and no "stale" or "fresh" wording (C-20).
- **Lint switched on:** L-TAG (blocking).
- **Interfaces:** `viewIn`, `lookIn`; `colBuy`, `colSell`; `f_render*` helpers.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - objects alive at the end and the per-bar pool-size debug plot stay ≤ 400 per type and ≤ 2 polylines on all four datasets (`--drawings`);
    - a runtime scan of every label, tooltip and table text in the harness JSON shows "%" only with K4 or R;
    - the cone tooltip contains "not a promise" and its out-of-sample caveat (E17) with decimals only; the Detailed range check shows its Wilson interval inline and its tooltip the detection limit (ARCH §9.3);
    - the DQ chip is absent on ES 5m with Manual costs entered and a current event list (with the default EMPTY list it shows "event risk unknown"; ARCH §20.2 R-74), and present with "costs unknown: enter costs" on EURUSD;
    - data-window titles all carry a type tag;
    - on a skip-1,000 run, the target tooltip carries "formed" and "age" on every bar with a target, and "Formed before this chart's first bar" exactly when formT is before the run's first bar; `firstBarTime` appears in no §13 expression and no `plot()` (L-BIX) (R-69);
    - on a live tick replay that records label, tooltip and table texts per tick (as E14 R10 did for P3), no text changes between the ticks of a bar unless it carries the visible "live · provisional" tag (ARCH §15 rule 8; E14 R10: P3's unlabelled last-bar label changed its text within the bar on 11 of 12 bars).
- **Split point:** objects + colours (S17a) | DQ chip + data window + collisions (S17b).
- **Rollback:** revert.

### S18 · M25 Classic DOL look and Detailed layers (≈ 500)

- **Read:** ARCH §13.2, §13.1 (Detailed), §13.4.
- **Classic preset** (dominant switch, overridden toggles greyed):
  - the "Timeframe | Bias" table at top right (style rows, BULLISH / BEARISH / NEUTRAL / N/A, "structure state, not a forecast" tooltips);
  - ONE neon zone with the five-line glow (core transparency 10), dashed tether and label ("Target: <type>" / "Draw Score n (rank)" → "PoT(H): xx% ±yy" only when `k4On` / "Swept ✓");
  - iFVG #00B478 (max 3);
  - the zone target is the live scenario's target, else the leading destination (2-bar challenger: another leading side takes over after 2 consecutive engine bars, at once when nothing is shown or the shown side has no T; with no leading side the shown side is kept while its T exists; ARCH §20.2 R-19);
  - calendar levels read R4/R5's `pdH`/`pdL`/`pwH`/`pwL` (S4 D6; ARCH §20.2 R-54);
  - the Clean target lines are hidden.
- **Detailed:**
  - the info table at top centre (checks, volatility, tradeability, events, range check with its Wilson interval inline, ARCH §9.3);
  - top-3 targets per side; the invalidation line in NEUTRAL; session and HTF levels; structure labels (OFF); FVG/OB/iFVG toggles;
  - ghosts of every outcome (pool 12) and outcome traces;
  - K3 tooltips; the first-touch tooltip; volume context (when wV > 0); the open-volatility note.
- **Theme:** Classic / Custom.
- **Interfaces:** none new for the engine.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - in Classic on GC 1h and NQ 1h, the objects alive at the end are exactly 1 table, 1 zone box, 6 lines (5 glow + tether), 1 zone label and ≤ 3 iFVG boxes, plus the marker, tag, path, cone and status objects;
    - the Classic label never contains "%" unless `k4On` (runtime scan);
    - no two tables share a position (static check);
    - Detailed on all datasets stays within the ARCH §16.3 caps.
  - **NOT RUN offline:** the visual comparison with `dev-notes/brief/reference_look.png`. It goes on the user's checklist.
- **Split point:** Classic (S18a) | Detailed (S18b).
- **Rollback:** revert.

### S19 · M26 Debug, the random-level baseline, invariants (≈ 400)

- **Read:** ARCH §13.1 (Debug), §18 (random-level baseline row), §6.2 invariants.
- **Rulings 2026-12-11:** the aggregate-flag check is strict: a bar whose selected event is 13 has every flag false (ARCH §20.2 R-91); the X-assertions are computed by `check_apex.py` from the exports, so M26's counters are Debug aids (R-91).
- **Debug dashboard** at middle right: gate clauses with values; dq per subsystem; calibration (the seven clauses, OE50 shifts, drift audit, slope, n, deff, ECE readout beside its floor); range (n_eff and coverage per tercile, FQS factors); ledgers (marker, mirror, placebo, verdict/MDE); resources.
- **Also:** candidate-pool lines; the 64-entry log ring with gated `log.info`; invariant counters; object and ring counters.
- **OPTIONAL-OFF bounded random-level survival baseline** (a ring of 5,000 H-bar excursions per side + 61 bins in the blended unit u; increment on insert, decrement on eviction) as a Debug readout: "displayed targets vs random levels at the same distance".
- **Interfaces:** none.
- **Acceptance:**
  - G1-G6;
  - **behavioural:**
    - Debug on NQ 1h, ES 5m, GC 1h and BTC 1h: 0 runtime errors, ≤ 4 tables;
    - every invariant counter is 0 (invariant 2 counted on creation bars only; later same-side pairs within 0.10·A reported separately, including a pair made by an outward merge on the creation bar; ARCH §20.2 R-8, R-70);
    - baseline memory ≤ 10,122 floats;
    - Debug never shows EV, Kelly, "EDGE ✓", ETA|hit or a live PoT (grep).
- **Rollback:** revert.

### S20 · Hardening and release candidate (≈ 300) · **milestone**

- **Read:** ARCH §2, §15, §16, §17.5; OFFLINE_TOOLCHAIN §7.1.
- **Rulings 2026-12-11 (ARCH §20.2 R-70…R-92):** the probe exports `vState` −1…2, `dqCode`, `newMask`, `gateBits` and M03's reason bits as R-73 packs them (or unpacked), and fixes the titles in `contracts/apex.json`; every parity residual that SUT-R's raw re-run explains is named "nine-digit comparison" (R-72, VALIDATION_PLAN DEV-51); the dated STEP_LOG FOLLOW-UP (2026-12-11) lists the built-step checks (S3-S9) that this step's review closes; `engineStart` gates Phase B only (R-78).
- **Rulings 2026-12-11 (ARCH §20.2 R-96, R-97, R-100):** the T5 probe exports `etaStarUp`, `etaStarDn`, `engine`, `eta50Up` and `eta50Dn`, R-93's tuples flattened as the tools README "Probe export contract" names them, and ATR14, ATR200 and `atrE`, under exactly those titles in `contracts/apex.json` and with no `priorCell` (R-96, R-100); `f_structure` returns the open of row bar i + 1 as the STF and HTF pivots' wT1, the HTF FVG's wT1 becomes the third candle's open (R1's `time[1]` on the arrival bar), the request element ledger is re-counted, and every bar whose `eqCount`, RC_EQ or "EQx" text changes is listed with its cause (R-97).
- **Rulings 2026-12-12 (ARCH §20.2 R-102…R-105; VALIDATION_PLAN DEV-55):** the planted controls (R-67's and R-94's PC-DS1…PC-DS6, with PC-DS5 named for C1) re-run first on the whole `NQ_1h.csv.gz` and `ES_5m.csv.gz` files and on no other dataset, R-67's tail and cap are read only on pairs over those whole files (NOT APPLICABLE elsewhere, never a pass), and the ring class runs only in the form S12 hardened (b derived, the presence check in C1, the window assert as a checker sentinel), which S20 lands itself before any DS reading if S12 did not.
- **Input hygiene:** ≈ 85 inputs in groups ①-⑪; `display = display.none`, `minval`/`maxval`; an exact `active` map; tooltips.
- **Header:**
  - an honesty statement listing the typed-number rule, evidence levels and the NOT RUN items;
  - comment ledgers of requests (8 / 60 with R7 in the object form, 10 / 60 only with the recorded scalar fallback; ARCH §20.2 R-29), plots (33) and drawings (caps), re-counted.
- **Clean-up:** remove dead code; run the full lint pass with every lint blocking.
- **Full harness dry run, OFFLINE_TOOLCHAIN T1-T10:**
  - T3 self-test on each dataset; T4 prefix; T5 start (history-dependent displays per VALIDATION_PLAN §1.3 and DEV-47; K4 identity per DEV-48 and DEV-54 (NOT RUN on every SUT-P dataset: reported, never counted as passed; ARCH §20.2 R-95); the 2·H rule on unattributed marker, state, stop and CRR′ disagreements per DEV-49 and ARCH §20.2 R-65; targets per R-67 and ATR-unit float plots per R-68 (DEV-50), skips 250, 1,000 and 1,009, the planted controls re-run first; DS on ES 5m per ARCH §20.2 R-61, and DS on every dataset per the ring class of R-94 (DEV-53), with PC-DS1…PC-DS6 re-run first); T6 reload (default inputs); T7 live approximation; T9 perturbation (volume → NaN, deleted bars, a spliced roll gap, DST weeks, 1m and 1D charts, `--bars 300`); T10 objects and ms/bar;
  - results go to `apex/APEX_TESTS/phase5/RC_RESULTS.md` with script and data SHA-256 and the exact commands.
- **Size report:** lines, functions, `var`s per scope (an estimate against the 1,000 per scope limit, counted separately for the global scope and for the largest engine-step scope), and the number of transient parity plots left (must be 0). The IL-token count cannot be read offline (only an overflow is reported, `limitations.md` "Compiled tokens"), so user compile checkpoint 3 is the only size test.
- **User checklist:** the in-platform steps (compile; Bar Replay Forward over 200 bars against a fresh load; one live alert compared with the chart after a reload; the Profiler on a 20k-bar 1m chart). Add one step: note the first-bar time in the tooltip, reload, and expect that a target formed before the first bar may change (ARCH §20.2 R-69).
- **Docs (with Phase 7):** the USER_GUIDE Limitations paragraph uses APEX_DATA_LIMITATIONS §6.1 (where history starts, plan bar limits, start alignment, what that does to the target). The Advanced age-cap input (off) gets a tooltip that calls it a reproducibility switch making two charts more alike at the cost of older levels, not an evidence-based setting (R-69).
- **Acceptance:**
  - G1-G6 and the milestone gate;
  - T1-T10 pass per their pre-registered criteria, notably **T6: 0 mismatches on signal plots** (v2: 186-779) and T10 objects within caps;
  - any failure is fixed in this step or recorded as a blocking Phase 6 item.
  - **User compile checkpoint 3** (required before Phase 6 claims anything about TradingView).
- **Rollback:** revert to S19.

---

## 3. Checkpoints, order and effort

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
| S12 | M21 | 550 | — |
| S13 | M22 | 400 | — |
| S14 | M23 (+M19) | 550 | **milestone T5**; user compile 2 |
| S15 | M23 ledgers | 450 | — |
| S16 | M24 | 300 | — |
| S17 | M25 Clean | 550 | — |
| S18 | M25 Classic/Detailed | 500 | — |
| S19 | M26 | 400 | — |
| S20 | all | 300 | **milestone T5 + T1-T10**; user compile 3 |

- **Expected file size** at S20: ≈ 3,600-4,000 lines.
- **All 26 modules are covered:**
  - M01-M02 (S3), M03 (S5), M04-M05 (S7), M06-M07 (S8), M08 (S5);
  - M09-M11 (S9), M12 (S6), M13 (S4), M14 (S4/S6), M15-M16 (S9);
  - M17 (S10), M18 (S5), M19 (S14), M20 (S11), M21 (S10/S12);
  - M22 (S13), M23 (S14/S15), M24 (S16), M25 (S1/S17/S18), M26 (S1/S19).
- **Parallel work that never touches the `.pine`:**
  - Python parity references for S5 (E7), S6 (E8), S9 (E4/E1), S11 (E1), S12 (probe brute force), S13 (E12), S15 (O7 re-simulation), prepared by a test-support agent in `apex/APEX_TESTS/phase5/ref/` before the step that needs them;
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
2. Every module of ARCH §3 exists with the interfaces named in its step card. No placeholder remains (spec prohibition 22).
3. The lints show: "%" only via `f_fmtProb`; no L5 words; no `last_bar_index` in state; `timenow` only in the delayed-feed display; 8 requests / 60 elements; every output tagged.
4. `STEP_LOG.md` holds every step's gate output with SHA-256 values; `snapshots/` holds every step's file.
5. The user has the in-platform checklist. Phase 6 then runs the pre-registrations of ARCH §19.2 (P6-M1 kill rule, P6-M2 marker rate, P6-P1 gate, P6-F1, P6-B1, P6-R1, P6-S1) and E13's 60 tests before any "non-repainting" or performance wording is written.
