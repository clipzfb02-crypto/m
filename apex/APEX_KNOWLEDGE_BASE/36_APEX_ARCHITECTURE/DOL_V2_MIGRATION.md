# APEX ∞ · DOL Engine v2 → APEX migration (APEX ∞ Part XXIV)

- **Status:** Phase 4 specification (migration). Written 2026-12-03 by the specification writer, after `apex/APEX_ARCHITECTURE.md` (cited "ARCH §n") and `BUILD_PLAN.md` (cited "S0…S20").
- **REMOVED by R-106 (user decision 2026-12-16; ARCH §20.2 R-106):** M19, M22 and M23 are not built, and BUILD_PLAN S13-S15 are removed. Targets that pointed there are void: M064 (`Trial` → `Trade`), M133's O7 ledgers, M144's placebo half (the Debug random-level baseline stays, S19), M185's marker ledgers (the probe issue stays, S12), M211's state, marker, stop, CRR′ and reason-code plots (14 data-window plots remain, ARCH §13.6), the EDGE-verdict row, C4-C6's marker clauses, AI-3's marked-level set and the marker "Tested" text. v2's accuracy ledger (`Trial`, `openT`, `f_openTrial`, `f_step`, `f_book`, the ledger statistics and steps 2 and 20) is removed at S12 (BUILD_PLAN §2 dead-code register).
- **Contract:** this document implements ARCH §21 ("DOL v2 → APEX", the line-by-line map that ARCH says "becomes `DOL_V2_MIGRATION.md`") and is bound by `EVIDENCE_LEDGER.md` (cited "row N", "C-NN"). Where this document found the architecture inconsistent, it records the point in §13 (**Architecture issues**) instead of diverging.
- **Governing specs:** APEX ∞ Part XXIV (§32: audit every feature; classify Keep / Improve / Replace / Remove / Research further; list useful maths, duplicates, unreliable assumptions, repaint risks, visual and performance problems; keep a copy of the original). APEX ULTIMATE where not overridden.
- **Base file inspected:** `indicators/dol_engine.pine`, DOL Engine v2 after the 46-fix overhaul (commit `48fb4d3`), **2,682 lines, 105 `input.*` calls, SHA-256 `b542af8c8f5507e495cd319166c159fe256b6b643a2a9826da2d531fc9a4c649`**. It was read in full for this document (all 2,682 lines). Every "Lnnn" below is a line of that file.
- **Evidence:** experiments `apex/research/experiments/E1…E17` ("E3 B.7"); `apex/research/WORKSPACE_INSPECTION.md` ("WI P07", "WI §4.1 #5"; WI cites the *pre-overhaul* baseline's line numbers, which differ from the ones below); `apex/research/OFFLINE_TOOLCHAIN.md` ("OT §4.4b"); the E13 stress outputs `apex/validation/stress/out/results/baseline_v2/summary.md` (exploratory, see §10); `apex/APEX_TESTS/math/apex_math_reference.py` ("EX-nn").
- **Verification flags used (ARCH §1.3):** [P-E2] = R10 verification pending, so the decision is provisional (E10 and E11 were verified with corrections on 2026-12-04; [P-E17] was resolved on 2026-12-05: E17 is VC after R10 + R10b, ARCH §1.3); E13 (R10 VC on DOL v2, 2026-12-04) has not been run on APEX. E14 is VC in PineTS only (R10 2026-12-04), so [P-E14] is cleared and Pine mechanics below read "PineTS only, TradingView NOT RUN". Everything else cited is R10-verified (VC) or atlas/KB evidence (A).

---

## 0. Summary

DOL v2 contributes the **engineering spine** of APEX: the non-repainting HTF pattern, the confirmed-bar engine, exact anchoring, merge-at-creation, the external registry with re-entry, the strict trade-through sweep rule, the zero-drift first-passage maths, the iFVG tracker and the Classic look. It also carries an **evidence-free scoring layer**: five pillars, an order-flow draw vector, killzone affinity, a drifting PoT, adaptive multipliers and a peeking EDGE verdict. Every part of that layer is null or wrong-signed in the experiments (rows 34, 58, 60, 68, 71, 72, 86, 87, 96, 115, 124, 128, 151, 152, 161, 167, 168, 171, 224). APEX keeps the spine, removes the scoring layer, and adds what v2 lacks: ATR100/lvr, the volatility regime, the zero-drift cone, the cost/CRR′ gate, event windows, exact sessions, the K3 → K4 gate, typed numbers and the rare qualified marker (ledger §1 tally note).

| Class | Rows in §3 | Meaning |
|---|---|---|
| **KEEP** | 70 | carried with the logic essentially unchanged (re-homed into an ARCH module, renamed, made a fixed constant) |
| **IMPROVE** | 27 | the idea and most code stay; defects fixed or evidence-required changes made |
| **REPLACE** | 52 | the function stays, the implementation is replaced by the evidence-based one |
| **REMOVE** | 58 | deleted from v1 (ARCH §18), with the evidence or prohibition that removes it |
| **RESEARCH** | 4 | OPTIONAL-OFF or not built in v1, each tied to a pre-registered test (ARCH §21) |

(211 inventory rows, M001-M211, counted by script from §3. A row can cover several adjacent lines that share one fate. M082 and M084 are split rows, one helper removed and its sibling kept; they are counted under their first class, REMOVE.)

The original is preserved (§12). Ten architecture issues were found (§13); two of them change what Phase 5 must keep from v2 (AI-1 the insert-time trade-through guards, AI-3 level identity under outward merge), and one changes a stated data check (AI-10 the "roll flag" does not exist; 6 of 8 documented ES/NQ 1h roll steps would not trip the GAP rule).

---

## 1. Classification rules

| Class | Ledger decision it implements | Test applied here |
|---|---|---|
| **KEEP** | CORE bookkeeping / platform safety / user-binding display | ARCH §21 KEEP list, or the logic carries no evidence-bearing claim and no defect |
| **IMPROVE** | CORE with corrections | ARCH §21 IMPROVE list, a WI REWORK item, or an overhaul/E-experiment defect that the fix addresses |
| **REPLACE** | CORE, new implementation | ARCH §21 REPLACE list, or the v2 implementation is a different (evidence-free) computation of a required output |
| **REMOVE** | EXCLUDE (or not built in v1) | ARCH §18; a failed or untested-and-unjustified feature; a duplicate; an L5 claim |
| **RESEARCH** | OPTIONAL-OFF behind a pre-registered test | ARCH §21 RESEARCH list |

- Directional weight is **structural zero** (ARCH §2 principle 7): a REMOVE of a lever means the code is deleted, not kept with weight 0.
- "Attribute" means a stored value used only for labels, reason codes and Debug (weight 0 in every score, rank, direction, marker and probability; ledger §0.3 CONTEXT-ONLY).
- The **migration action** names the APEX module (M01-M26, ARCH §3.1) and the BUILD_PLAN step that performs it. Writers locate code by name, not line (BUILD_PLAN rule 3).

---

## 2. The concepts APEX ∞ §32 names, audited

| Concept (spec §32) | v2 implementation | Class | Evidence | APEX form |
|---|---|---|---|---|
| HTF buy-side liquidity | HTF/STF pivots via `f_structure` requests (L975-977), `hValid` (L830), registry pushes (L1944-1951) | **IMPROVE** | row 43 (registry CORE, tier weight 0); E3 H6 (hierarchy adds nothing OOS) | M13 R1/R2 → M04 registry with `formT`; weight 0; distance-only rank |
| HTF sell-side liquidity | same (L1946-1951) | **IMPROVE** | same | same |
| Daily references (PDH/PDL) | chart tracker L1013 + D fold L1019, L1025-1026, push L1952-1956 | **REPLACE** | rows 36, 4; E3 H1/B.6; E8 P1a | M13 R4 `[high[1], low[1], time[1]]`; type weight 0 |
| Weekly references (PWH/PWL) | L1014, L1020, L1027-1028, push L1957-1961 | **REPLACE** | row 37 [E8 VC] | M13 R5; plus **PMH/PML** via R6 (row 38) |
| Session highs/lows | `f_sessTrack` L887-915 (bar-open membership, one NY zone), push L1962-1971 | **IMPROVE** | rows 40, 122-123, 129 (E8 VC: 1H NY AM wrong on 80.2% of 764 days) | M12 home-zone templates, exactness test, R7 fallback, final at the containing bar |
| FVG | L958-964, step 13 L2061-2083 | **IMPROVE** | rows 45, 77-80 (E3 H4a: like a random level at the same distance) | M07 record (CE, formAtr, mitigation 0-3, void merge); weight 0 |
| HTF FVG | `f_htfFvg` L837-848, request L1004, step 12 L2016-2059 | **KEEP** | row 46 | merged into R1; parking kept |
| Order blocks | step 8 L1825-1912 | **KEEP** (default OFF) | row 82 (reach −1.8 to +2.4 pp, study) | M07 OPTIONAL-OFF, "last opposing candle before a BOS"; no "institutional" wording |
| Breakers | step 7 L1808-1823 | **RESEARCH** | row 83 (v2 rule reproduces 11-24% of template breakers) | OFF; ICT-E9-type definition test |
| Proximity | `evaluate` L697-702 (linear + drift reach, taper) | **REPLACE** | row 147 (the one pillar with information: E3 B.6 Brier skill +14.5-17.3%) | frozen-prior reach `pPrior(d, H)` (ARCH §8.2) |
| Freshness | L703-710, `halfLife` L151 | **REMOVE** | row 72 (no age effect when hour-matched, E6 B.6); C-20 | age is an attribute; expiry = resource rule |
| Confluence | L711-717, anchors L1046-1050, `confATR` L152 | **REMOVE** | row 60 (type and hierarchy add nothing OOS); WI §4.2 #4 self-confluence | Regions (M05) count members; count is a reason code |
| Density | L718-724 (EQ, stack, tests, prominence, tier, coil, inducement) | **REMOVE** | rows 58, 71, 86, 87, 128 | EQ count, touches, stack membership as attributes |
| Draw ranking | step 19 L2170-2248, D vector L2085-2092 | **REPLACE** | rows 150-153; C-07; E2 C3 [P-E2] | per-side rank by `pPrior` (K2), both sides shown, leading destination, Draw Score (temporal percentile) |
| No-repaint objectives | L26-31, gate L1646, `[1]` + `lookahead_on` | **IMPROVE** | rows 2-5; OT §4.4b (v2 reload dependence) | every-bar engine, `dataOK`, no `last_bar_index` in state; claim only after Phase 6 (ARCH §15) |
| Scalping mode | L75, L80, L85 (1H/15m/5m) | **IMPROVE** | row 131; E17 B4 (VC) | style template (sources, Auto H 60, thin-window costs) |
| Day Trading mode | default D/4H/1H | **IMPROVE** | row 131; C-11; E17 B4 (VC) | template; Auto H 60, 20 on 15m-30m |
| Swing mode | L74, L79, L84 (W/D/4H) | **IMPROVE** | row 131 | template; weekend break cost through CRR′ |
| Custom timeframe mode | L64-66 | **KEEP** | row 131 | ⑦ custom TFs, `active` only in Custom |
| Clean and detailed display | `uiStyle` Clean/Terminal L179-180 | **REPLACE** | rows 215-220; user decision 2 | View Clean/Detailed/Debug + Look APEX/"Classic DOL look" |

---

## 3. Feature inventory, line by line

Columns: **ID** · **v2 lines** · **feature** · **class** · **evidence** · **migration action** (APEX target · step).

### 3.1 Header, declaration and input groups (L1-59)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M001 | L2-31 | header: five-pillar description; "Non-repainting" statement; live PoT and intrabar sweep declared live | **REPLACE** | ARCH §15 claims policy; ledger 4.2 #17; row 223 | honesty statement: typed-number rule, evidence levels, NOT RUN list, no "non-repainting" wording before the Phase 6 audit · §00 · S0, S20 |
| M002 | L33-34 | `indicator(...)` with 500/500/500 caps | **IMPROVE** | ARCH §5 §00, §13.5 (script caps ≤ 80%) | `indicator("APEX ULTIMATE", shorttitle = "APEX", …, max_polylines_count = 10)`; pools capped at 400 per type · S0 |
| M003 | L39 | `max_bars_back(time, 5000)` | **KEEP** | ARCH §21 KEEP; §13.5 | unchanged · §00 |
| M004 | L44-59 | 16 input groups | **REPLACE** | ARCH §17.5 | 11 groups ①-⑪ (≈ 85 inputs; v2 has 105) · S20 |

### 3.2 Inputs (L61-326)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M005 | L62-63 | `modeIn` Swing / Day Trading / Scalping / Custom | **IMPROVE** | row 131; spec §33 "not cosmetic"; ARCH §17.2 | "Trading style": a data template (context rows, sources, Auto H, cost context) · M13 · S4 |
| M006 | L64-66 | custom HTF/STF/EXE | **KEEP** | row 131 | group ⑦, `active` only in Custom · S4 |
| M007 | L67-68 | `biasLen` 3 (MTF pivot strength) | **REPLACE** | E7 §E; C-16 | input removed; universal p = 3 for HTF rows (ARCH §17.4) · S4 |
| M008 | L70-71, L73-95 | `autoFit` and the TF ladder (`fitK`) | **KEEP** | ARCH §21 KEEP; WI P23, C9 | ladder kept; rows renamed HTF structure / context / confirmation (C-30 C9) · M13 · S4 |
| M009 | L98-99 | `calcBars` calculation depth (feeds `inCalc`) | **REMOVE** | OT §4.4b (v2: 186-779 past DOL Price bars change on reload; alerts on 130-406 keys); ARCH §2 principle 4 | every-bar engine; the only limiter is the optional fixed-date start (§16.6 rung 6) · S3 |
| M010 | L100 | `atrLen` | **REMOVE** | row 7 (coefficients valid only in ATR14) | A = ATR14 fixed · M02 · S3 |
| M011 | L103 | `pivLen` 5 | **REPLACE** | E7 §E; C-16, C-23 | universal p = 5 swing and p = 3 internal (labels only), leftmost-wins · M03 · S5 |
| M012 | L104-105 | `useLiq`, `useMTFLiq` | **KEEP** | row 42-43 | source switches in ⑥ (weight 0) · S7 |
| M013 | L106-107 | `zoneATR` 0.20 (pool zone depth beyond the swing) | **KEEP** | display geometry; ARCH silent (AI-5) | fixed display constant for the pool zone (Classic zone height); distance always uses P · S7 |
| M014 | L108 | `eqTol` 0.10 ATR | **KEEP** | row 53; E6 D.1 | merge tolerance 0.10·A, fixed · M04 · S7 |
| M015 | L109-110 | `clusATR` 0.75 (stack window) | **IMPROVE** | rows 57-58; WI P14 | Region span ≤ 0.75·A with identifiable members; "outermost is the draw" removed · M05 · S7 |
| M016 | L111-112 | `testATR` 0.30 (test proximity) | **REPLACE** | row 71; ARCH §18 | lifecycle state 6 Touched (`high ≥ P − tick and high ≤ P`); touches are attributes · M06 · S8 |
| M017 | L113-114 | `anchorMax` 300 | **KEEP** | WI P10 | fixed constant (anchor scan ≤ 300) · M04 · S7 |
| M018 | L117-119 | `useKeyD`, `useKeyW`, `useSess` | **KEEP** | rows 36-40 | ⑥ switches; PM added (row 38) · S4, S7 |
| M019 | L120-122 | Asia 20:00-00:00, London 02:00-05:00, NY AM 09:30-12:00, all in one zone | **REPLACE** | C-24; E8 D.2 (VC: London-open step follows London time; ET-fixed London differs on 83.3% of mismatch days) | Asia 0900-1300 Asia/Tokyo, London 0700-1000 Europe/London, NY AM 0930-1200 and NY PM 1330-1600 America/New_York (⑤) · M12 · S6 |
| M020 | L125-126 | `useFVG`, `useHTFFVG` | **KEEP** | rows 45-46 | ⑥ switches, weight 0 · S8 |
| M021 | L127 | `fvgMin` 0.15 ATR | **KEEP** | row 77 (E3 candidates used ≥ 0.10 ATR) | fixed constant · M07 · S8 |
| M022 | L128-129 | `fvgQMin` 0.45 quality gate | **KEEP** | row 78 (CONTEXT-ONLY: quality never improves reach; clutter filter); ARCH silent (AI-5) | fixed clutter filter for which FVGs become candidates; quality never enters rank · S8 |
| M023 | L130-133 | `useOB`, `obLook`, `obQMin` | **KEEP** | row 82; BUILD_PLAN S8 | default **OFF**; constants kept · M07 · S8 |
| M024 | L134-135 | `useBRK` | **RESEARCH** | row 83; ARCH §21 | default OFF; definition test (ICT-E9 type) before any change · S8 |
| M025 | L136-137 | `delivIn` Touch / CE 50% / Full Fill | **KEEP** | rows 73, 80 | zone delivery setting for state 11 Partially consumed (ARCH §6.2) · M06/M07 · S8 |
| M026 | L138 | `dispMult` 1.2 | **KEEP** | row 28 (CONTEXT-ONLY) | fixed constant for the displacement attribute · M03/M07 |
| M027 | L141 | `poolMax` 40 | **KEEP** | row 56 | cap 40; budget trim farthest first · M04 · S7 |
| M028 | L142-143 | `maxATR` 10 | **REMOVE** | ARCH §8.1, §18 | ranking band 0.25 ≤ d ≤ 6 ATR (E3 candidate domain); its second job, the registry and parking re-entry distance (L1996, L2038), becomes a fixed 10·`atrE` constant (AI-5) · S2 |
| M029 | L144-145 | `ejectMult` 1.5 (× maxATR, slow-ATR yardstick) | **KEEP** | row 56 | fixed ejection beyond 15·`atrE` (= v2 default 10 × 1.5) · M04 · S7 |
| M030 | L146-147 | `minDistATR` near-distance taper | **REMOVE** | overhaul P1 dol-A/TE4 (the taper swapped the target just before the hit); ARCH §18 | lower band edge 0.25 ATR · S2 |
| M031 | L148-150 | `originBars` 3, `awayATR` 1.0 (origin lockout) | **KEEP** | row 55; WI P22 | transition 3 → 4 Active only outside the lockout (ARCH §6.2) · M04 · S7 |
| M032 | L151-153 | `halfLife`, `confATR`, `densLen` | **REMOVE** | rows 60, 72, 87 | — · S2 |
| M033 | L154-159 | pillar weights `wProx`…`wDraw`, `minScore` | **REMOVE** | rows 150-151; E3 H5/H6; E15 ablation (no group helps on ≥ 7 of 12 datasets) | — · S2 |
| M034 | L160-161 | `hyst` 4 points (×2 to flip sides) | **REPLACE** | row 154 | challenger bars: 2 BALANCED / 1 FAST, 2 for the Classic zone (ARCH §8.3, §13.2) · M17 · S10 |
| M035 | L162-163 | `useCal` adaptive calibration | **REMOVE** | row 167 (≥ 10% off 1 for 66/47/33% of families at n = 10/40/80 under a true null) | — · S2 |
| M036 | L164-165 | `usePathVP` path cost | **REMOVE** | row 115; C-18; E10 (VC) | — · S2 |
| M037 | L168-176 | order-flow inputs `wS wM wL dispHL liqHL dGate ctrMult kzHx` | **REMOVE** | rows 34, 68, 124, 152 (D right 47.4-52.7%; D-first loses 3.8-8.3 pp) | — · S2 |
| M038 | L179-180 | `uiStyle` Clean / Terminal | **REPLACE** | ARCH §13.1-13.2, §21 | Display Clean/Detailed/Debug + Look APEX/Classic (①) · M25 · S17-S18 |
| M039 | L181 | `showDOL` | **REPLACE** | row 153; A-17 | ② "buy- and sell-side targets" (both sides, equal weight) · S17 |
| M040 | L182 | `secN` secondary targets | **REPLACE** | row 222 | Detailed top-N per side (3) with DS · S18 |
| M041 | L183-184 | `showObj` HTF objective | **REMOVE** | row 222 (ranked without proximity, untested) | — · S1 |
| M042 | L185 | `showInv` invalidation + R:R | **REPLACE** | rows 207-208 | M22 invalidation line (live scenario; Detailed always) · S17-S18 |
| M043 | L186-187 | `showReach` reach bands | **REMOVE** | row 192 | U3 cone · S1 |
| M044 | L188 | `showPool` candidate pool | **KEEP** | ARCH §13.1 Debug | Debug candidate-pool lines · S19 |
| M045 | L189-190 | `extBars` 20 | **KEEP** | ARCH §13.2 | Classic zone to x0 + 20; label position input (+15 / path end) · S18 |
| M046 | L191 | `hudSize` | **REMOVE** | Terminal removed | — · S1 |
| M047 | L194-201 | `minPoT`, `potModel`, `potH`, `potLen`, `driftW`, `priorM` | **REMOVE** | rows 96, 161, 224; C-22; E15 HEUR0 slope 0.51-0.73 (the analytic driftless core only; this default "Empirical" blend, `driftW` 0.5, `potH` 30, was not tested, E15 R10.7) | `potH` → Horizon grid Auto/20/40/60/80/100/120 (+5, 10 in Custom) (E17 VC); `minPoT`'s live gate on visibility removed · S2, S10 |
| M048 | L204-206 | `accView`, `warmup` 300 | **REPLACE** | rows 171-173 | Debug ledgers and three-way verdict; warm-up = bar ≥ 513 (ARCH §6.3) · S15, S19 |
| M049 | L209 | `showIFVG` (default ON) | **KEEP** | row 81 | default OFF in the APEX look, ON in "Classic DOL look" (user decision 2) · S18 |
| M050 | L210-214 | `ifvgMaxIn` 2, `ifvgMax` 3, `trackAge` 500 | **KEEP** | WI P19 | fixed constants · M07 |
| M051 | L217-221 | LVN and profile inputs | **REMOVE** | rows 114-115; C-18; E10 (VC) | LVN not in v1; the profile is M11 OPTIONAL-OFF (M149) · S1 |
| M052 | L224-226 | `showGhost`, `ghostMax` 12 | **IMPROVE** | row 221 (v2 ghosts hits only: survivorship) | Detailed ghosts of every outcome, pool 12 · S18 |
| M053 | L229-231 | `showTable`, `tablePosIn` | **REPLACE** | ARCH §13.4 (one table per position) | Classic preset or Detailed toggle; fixed positions · S18 |
| M054 | L234 | `tz` single session zone | **REPLACE** | row 122 | per-session home IANA zones · S6 |
| M055 | L235-237 | midnight / London / NY open sessions | **REMOVE** | row 51 (midnight open +0.3 ± 1.1 pp); anchors only fed Confluence | not built in v1 (AI-6) · S2 |
| M056 | L238-241 | killzone windows | **REMOVE** | row 124 (+0.6 ± 0.5 pp over 61k windows) | Detailed "open volatility window" note on index futures 09:20-10:00 ET (row 126) · S2, S18 |
| M057 | L244-306 | themes Classic / Neon / Matrix / Ice / Mono / Custom | **REPLACE** | WI R34 | Classic + Custom kept; Neon/Matrix/Ice/Mono removed · S1 |
| M058 | L307-314 | Classic label/table colours (#25272C, #1B1F24, #3A3C43, #303136) | **KEEP** | WI P24 | Classic preset (ARCH §13.2) · S18 |
| M059 | L316 | `lightBg` detection | **KEEP** | WI P24 | light-background ink · S18 |
| M060 | L319-326 | derived constants `NB`, `NB1`, `wSum`, `H`, `delivAt`, `bStep`, `chartS`, `clean` | **REPLACE** | ARCH §17.3 | H and its derived constants (S_p, W_g, W_cal, W_blk, anchors, d_app, ⌈H/4⌉, ⌈H/6⌉); `delivAt`, `chartS` kept; `wSum`, `bStep`, `clean` removed · §02 · S2-S4 |

### 3.3 Types (L334-412)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M061 | L334-365 | `Level` (with pillar fields `prox fresh conf dens draw mult score coil induce inner hlMult`) | **REPLACE** | ARCH §6.1; rows 52, 150-151 | `Liq` with every spec §7.2 field, key triple (kind, price in ticks, `formT`), `confT`, `st`; pillar fields deleted · M04 · S7 |
| M062 | L368-378 | `Zone` | **IMPROVE** | ARCH §6.1; rows 77-80 | + `ce`, `formAtr`, `mitig` 0-3, `nMerged`, owned box handle · M07 · S8 |
| M063 | L382-389 | `Ext` | **IMPROVE** | ARCH §6.1; row 128 | + `formT`; eviction farthest in `atrE`; `prom`, `hlMult` dropped · M04 · S7 |
| M064 | L392-412 | `Trial` ledger record | **IMPROVE** | ARCH §21 ("`Trial` → `Trade`"); row 170 | `Trade` (O7: role, entry at the next open, T, I, c, S, status, netR) · M23 · S15 |

### 3.4 Pure helpers (L417-639)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M065 | L417-418 | `f_clamp` | **KEEP** | — | §04 |
| M066 | L421-422 | `f_x` past-x clamp | **KEEP** | ARCH §13.5 | §04 |
| M067 | L425-446 | `f_erfcLog`, `f_erfc`, `f_phi`, `f_expPhi` | **KEEP** | WI P04; EX-01 (max abs(Φ_NR − Φ) = 4.15e-08) | §04 |
| M068 | L451-461 | `f_pot` reflection-principle touch probability (drift μ, σ per bar, capped 0.95) | **IMPROVE** | row 164; ARCH §8.2; E1 0/99 drift tests | always μ = 0, σ = 0.625·A per bar → p₀(d, H) = 2Φ(−d/(0.625·√H)); **the 0.95 cap (L461) is dropped** for prior use (AI-8); also feeds ETA50 · M17 · S10 |
| M069 | L464-499 | `f_race`, `f_raceH` two-barrier finite-horizon race | **KEEP** | rows 155, 209; WI P05 (65.3% vs 65.8% predicted, n 12,148) | μ = 0; first-touch geometry (K3, Detailed only) and the survival N(k) inside CRR′ (ARCH §8.5, §11.2) · S10, S13 |
| M070 | L501-506 | `f_logit`, `f_sigm` | **KEEP** | — | DS ring logits, RESEARCH curve · §04 |
| M071 | L509-520 | `f_wilson` | **IMPROVE** | row 174 (deff 4-28 on overlapping outcomes) | overlap-aware interval with deff; ± floored at 5 pp for K4 (ARCH §10.5) · M21 · S12 |
| M072 | L523-533 | `f_tierW` source tier weight | **REMOVE** | row 128 (hierarchy fails both ways; type 0/33 Holm, E8) | tier upgrade on merge becomes an attribute only · S2 |
| M073 | L535-558 | `f_levelName`, `f_shortName` | **KEEP** | WI §4.3 (overlapping duplicates) | one name function with a short/long argument · §04 · S17 |
| M074 | L560-573 | `f_grpName`, `f_meter`, `f_signed` | **REMOVE** | Terminal panel removed | — · S1 |
| M075 | L575-577 | `f_tfLabel` | **KEEP** | — | §04 |
| M076 | L581-582 | `f_tfSafe` (never request below the chart) | **KEEP** | row 3; WI P01 | every request; a row with HTF ≤ chart TF gets q_k = 0 · M13 · S4 |
| M077 | L585-586 | `f_tgtName` ("4H BSL", "D BEFVG") | **KEEP** | WI R30 | Classic label line 1 "Target: <type>" and alerts · S18 |
| M078 | L592-595 | `f_tfClosed` (`time(tf, bars_back = -1)`) | **REMOVE** | row 5; OT §5 R-13 (a)/(b) (untestable offline; E14's proposed R-11/R-12 are other register entries) | fresh read not built in v1 (AI-2) · S4 |
| M079 | L597-598 | `f_tfRatio` | **KEEP** | — | anchor walk inside `f_pushExt` · S7 |
| M080 | L600-601 | `f_row` | **RESEARCH** | rows 114-116; E10 (VC) | M11 profile only (OPTIONAL-OFF) · S9 |
| M081 | L603-609 | `f_pos` | **REMOVE** | ARCH §13.4 | fixed positions · S18 |
| M082 | L611-615 | `f_biasTxt` / `f_biasCol` | **REMOVE** / **KEEP** | Terminal removed / Classic table | `f_biasCol` kept for the Classic table (BULLISH #00C864, BEARISH #E63C3C, NEUTRAL grey) · S1, S18 |
| M083 | L617-632 | `f_kzName`, `f_kzAff` (London raids Asia ×1.20 …) | **REMOVE** | row 124; WI X05 | — · S1, S2 |
| M084 | L634-639 | `f_cell` / `f_cellC` | **REMOVE** / **KEEP** | Terminal / Classic | `f_cellC` kept (centred, small, bold) · S18 |

### 3.5 Level methods (L645-736)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M085 | L645-649 | `nearEdge`, `distance` | **KEEP** | — | `Liq` methods; d = abs(P − C_t)/A · §05 |
| M086 | L653-654 | `touched`: strict trade-through for pools, touch for arrays | **IMPROVE** | rows 15, 62; WI P12 (LIQ4) | strict `high > P` = trade-through; equality = state 6 Touched; a gap-through (`open > P`) is flagged GAP, no sweep evidence (ARCH §6.2) · M06 · S8 |
| M087 | L656-660 | `isLiquidity`, `isArray` | **KEEP** | — | §05 |
| M088 | L662-666 | `tier`, `grp` (ledger families) | **REMOVE** | rows 128, 167 | ledger roles replace families · S2 |
| M089 | L668-676 | `tag` (EQx, STK, T counts) | **IMPROVE** | row 220 | reason-code text with evidence tag, TF in the code · S17 |
| M090 | L680-690 | `track`: `maxAway`, test counting, `mult` reset | **IMPROVE** | rows 55, 71 | `maxAway` (origin lockout) kept; test counting → state 6; `mult` removed · M06 · S8 |
| M091 | L696-736 | `evaluate`: five pillars, taper, drift reach, counter-draw ×0.5, origin ×0.25 | **REPLACE** | rows 147-152; C-07 | `pPrior(d, H)` from the frozen prior; per-side rank (K2); origin lockout as state 3 → 4 · M17 · S2, S10 |

### 3.6 Series functions (L750-921)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M092 | L750-834 | `f_structure` (swing/internal bias, protected levels, dealing range, pivots with times, `hValid`) | **IMPROVE** | rows 20, 23, 25, 31; E7 §E; ARCH §21 | keep the overhaul's protected-level and `hValid` (L830, strict) fixes; add leftmost-wins ties, close-rule events stamped at the knowable bar; **drop the unshifted trailing pair** (L834 `bias, ibias`); weight 0 · M03/M13 · S4-S5 |
| M093 | L837-848 | `f_htfFvg` | **KEEP** | row 46 | merged with `f_structure` into R1 (ARCH §16.1) · S4 |
| M094 | L850-855 | `f_sessOpen` | **REMOVE** | row 51 (AI-6) | — · S2 |
| M095 | L859-884 | `f_rangeTrack` calendar tracker (extremes and print bars) | **IMPROVE** | rows 4, 39 | print-bar anchors and developing H/L (states 1-2, display only); period boundaries from R4-R6 `time[1]` · M12 · S6 |
| M096 | L887-915 | `f_sessTrack` (bar-open membership; emits on the first bar after the session) | **IMPROVE** | rows 40, 123, 129 (lag up to 180 min on 4h) | home zones; exactness test with R7 fallback; final at the close of the bar containing the session end · M12 · S6 |
| M097 | L917-918 | `f_changed` | **REMOVE** | WI X01 (dead code) | — · S2 |
| M098 | L920-921 | `f_changedT` | **KEEP** | row 4 | new pivots and new periods from a time change · M13 |

### 3.7 Global series (L926-972)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M099 | L926 | `atr = ta.atr(atrLen)` | **KEEP** | row 7 | A = `ta.atr(14)` · M02 · S3 |
| M100 | L927-930 | ATR200 and `atrE = max(atr, atrSlow)` | **KEEP** | row 8 | ejection floor; **add** Ā = RMA(TR, 100), lvr = ln(A/Ā), u = √(A·Ā) (rows 8-9) · M02 · S3 |
| M101 | L931-934 | `ph`, `pl` (p = 5), `hhR`, `llR` (prominence) | **IMPROVE** | row 20; C-23 | p = 5 swing + p = 3 internal, leftmost-wins; prominence removed (density input) · M03 · S5 |
| M102 | L935-936 | `ll20`, `hh20` | **KEEP** | row 82 | used only by the OB `tookL/tookH` test (OB OFF) · M07 |
| M103 | L938-947 | coil and inducement scores | **REMOVE** | rows 86-87 (inducement ≥ 2/3 on 91-98% of bars; birth-value bug, WI §4.2 #13); "inducement" as intent is L5 | — · S2 |
| M104 | L949-956 | displacement (`dispUp/dispDn`, two-candle leg) | **KEEP** | row 28 (DENG +0.13 ATR [−0.01, +0.28], fail) | attribute and reason code; its D-vector use removed · M03 |
| M105 | L958-964 | chart FVG booleans and `fvgQBase` | **KEEP** | rows 77-78 | M07 detection; quality = clutter filter only · S8 |
| M106 | L966-969 | `chg`, `potSig` σ50, `potMu` drift | **REMOVE** | rows 96, 104; C-22 (σ50 below the median of 8-10 forecasts; zero drift improves log loss +3.66%) | — · S2 |
| M107 | L971-972 | `fwdHi = ta.highest(high, H)`, `fwdLo = ta.lowest(low, H)` | **REPLACE** | ARCH §10.2 | the same built-ins, now the O(1) probe resolution of M21 (y = 1{`ta.highest(high, H)` > P}) · S12 |

### 3.8 Requests and context (L974-1107)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M108 | L975-977 | three `f_structure` requests (14-tuples, `[1]` + `lookahead_on`) | **IMPROVE** | rows 3, 137; ARCH §16.1; WI §4.3 (9 unused values) | R1 = 12 shifted outputs + 5 FVG + `time[1]` (18); R2, R3 = 12 + `time[1]` (13 each) · M13 · S4 |
| M109 | L978-983 | `nz` row copies | **KEEP** | row 131 | row states s_k with quality q_k · S4 |
| M110 | L984-996 | "fresh" bias read on the HTF-closing chart bar (`htfBiasT` …) | **REMOVE** | row 5 (NOT RUN offline); ARCH §16.1 "dropped" | table reads `[1]` only; regression of overhaul fix rp-bias-done (AI-2) · S4 |
| M111 | L998-1001 | new-pivot flags (`f_changedT` on pivot times) | **KEEP** | — | M13 · S4 |
| M112 | L1004-1007 | HTF FVG request and `htfFvgOK`, `hfNew` | **IMPROVE** | ARCH §16.1 | merged into R1 (one call fewer) · S4 |
| M113 | L1013-1014 | calendar trackers keyed on `timeframe.change("D"/"W")` | **IMPROVE** | row 4; E14 P6 (at 240: 1,693 of 1,699 disagreements vs 0 of 1,634 with `time[1]`; E14 VC in PineTS) | period boundaries from the R4-R6 `time[1]` change · M12/M13 · S4, S6 |
| M114 | L1019-1028 | D/W `[high[1], low[1]]` requests + first-partial fold (`pdFirst`, `pwFirst`) | **REPLACE** | ARCH §16.1, §21 corrections | R4, R5, R6 `[high[1], low[1], time[1]]`; fold logic dropped; PMH/PML added; on charts ≥ D the prior day comes from `high[1]/low[1]` · S4 |
| M115 | L1029 | `intraOK` (sessions only ≤ 1h) | **KEEP** | ARCH §17.2 | sessions hidden above 1h in Swing · S6 |
| M116 | L1030-1032 | session trackers | **IMPROVE** | M096 | — · S6 |
| M117 | L1034-1043 | `aPDH aPDL aPWH aPWL` | **KEEP** | rows 36-37 | PD/PW (and PM) levels for Detailed "HTF levels"; their confluence use removed · S18 |
| M118 | L1046-1050 | confluence anchors (`midOpen ldnOpen nyOpen dayEQ htfEQ`) | **REMOVE** | row 60; WI §4.2 #4 (self-confluence ≈ +5 points); row 32 | — (premium/discount display not built, AI-6) · S2 |
| M119 | L1053-1061 | killzone flags, `kz`, `hystEff` | **REMOVE** | row 124 | — · S2 |
| M120 | L1064-1100 | 1H OHLCV feed (`request.security`) + `request.security_lower_tf` volume arrays and the `lv*` cache | **REMOVE** | row 115; C-27 | R7 `request.security_lower_tf(…, [high, low, time])` for session exactness only (ARCH §16.1) · S2, S6 |
| M121 | L1102-1107 | `tfWarn`, `tfNaH`, `tfNaS` | **KEEP** | ARCH §21 KEEP | N/A row logic; warning only when auto-fit is off · S4 |

### 3.9 State (L1112-1172)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M122 | L1112 | `pool` (`array<Level>`) | **REPLACE** | ARCH §6.4 | `lqPool` (`Liq`, ≤ 40) · S7 |
| M123 | L1113 | `extReg` | **KEEP** | row 43 | `lqReg` (≤ 60) · S7 |
| M124 | L1114-1116 | `fvgTrk`, `obTrk`, `ifvgs` | **KEEP** | rows 77, 81-82 | `imFvg` (60), `imOb` (30, OFF), `imIfvg` (≤ 10) · S8 |
| M125 | L1119 | `hfReg` parked HTF FVGs | **KEEP** | ARCH §6.2 (13 → parked) | `imPark` (30) · S8 |
| M126 | L1120-1121 | ghost arrays | **IMPROVE** | row 221 | pool of 12, every outcome · S18 |
| M127 | L1123-1129, L1132 | selection memory (`nextId activeId lastAnnId annPend challId challN activeSince activeLv`) | **REPLACE** | row 154; ARCH §8.3 | per-side best target, challenger counters, leading destination; `annPend` (PoT-filter wait) removed; `nextId` kept as run-local id · M17 · S10 |
| M128 | L1130-1131 | `objId`, `activeCtr` | **REMOVE** | rows 222, 152 | — · S1-S2 |
| M129 | L1133-1138 | `obSwing*`, `bosUpBar`, `bosDnBar` | **KEEP** | row 82 | OB (OFF) and the FVG "BOS nearby" clutter quality · S8 |
| M130 | L1139-1143 | `dispDir`, `dispBar`, `liqEvt`, `drawD`, `lastDirSide` | **REMOVE** | rows 68, 152 | — · S2 |
| M131 | L1146-1150 | volume-profile cache | **REMOVE** | row 115 | — · S2 |
| M132 | L1154-1155 | `sUp`, `sDn` cumulative survival surface (by HTF bias) | **REMOVE** | ARCH §18, A-10; D2 D-4; start-point divergence (OT §4.4c) | not a K3 source; re-homed as the OPTIONAL-OFF bounded Debug baseline (ring of 5,000 excursions per side + 61 bins, unit u, overflow-guarded) · M26 · S19 |
| M133 | L1158-1172 | ledger statistics (`stN…stMae`, `ttHit`, `maeHit`, `roll50`, `dHit`, `cluSt`, `raceSt`) | **REPLACE** | rows 157, 170-172, 210 | O7 marker, mirror and placebo ledgers (open ≤ 64, closed rings of 300 per role); `cluSt`'s block residual becomes the block statistics of M21/M23; `ttHit`, `maeHit`, `dHit`, `roll50` (ETA\|hit, heat, L50) and `raceSt` removed · M23 · S15 |

### 3.10 State helpers (L1177-1621)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M134 | L1177-1180 | `f_newLevel` | **REPLACE** | ARCH §6.1 | `f_newLiq` (key triple, `formT`, `confT`, `confBar`) · S7 |
| M135 | L1183-1230 | `f_findLiq`, `f_mergeAt`, `f_mergeLiq`: merge at creation, outer price, EQ count, same-print rule (L1205-1207), tier upgrade, **open-ledger edge carry (L1217-1219)** | **KEEP** | row 53 (40.2/39.0/22.9% of candidates merge at 1h/15m/5m); E6 D.1 | kept within 0.10·A; tier upgrade → attribute; the edge carry is **dropped** (O7 freezes T, AI-4); key handling on an outward merge needs AI-3 · M04 · S7 |
| M136 | L1234-1254 | `f_anchorScan` (exact print candle; `valid = false` when a later candle traded through) | **KEEP** | WI P10; row 54 | the validity result must still block insertion (AI-1) · S7 |
| M137 | L1258-1280 | `tfOpenBar` map, `f_recOpen`, `hOpenB`, `sOpenB` | **KEEP** | WI P10 | ≤ 4,000 pairs (ARCH §6.4) · S7 |
| M138 | L1284-1302 | `f_barAtTime` (map, binary search, clock estimate) | **KEEP** | WI P10 | — · S7 |
| M139 | L1304-1332 | `f_pushExt`: insert guard `high <= px` (L1305), dedupe, anchor walk through the HTF candle | **KEEP** | row 43; WI P11 | + `formT`; `prom`, `hlMult` dropped; **the L1305 guard is kept** (AI-1) · S7 |
| M140 | L1337-1371 | `f_stackSide`: outermost = draw, inner = inducement, tier exception | **REPLACE** | rows 57-59 (stack 1h −1.90 [−4.59, +0.86]) | bounded-span `Region`s with members, `nIndep`, source mask (reason codes) · M05 · S7 |
| M141 | L1373-1385 | `f_ghost` | **IMPROVE** | row 221 | every outcome (swept, rejected, replaced, ejected, invalidated) · S18 |
| M142 | L1387-1422 | `f_bump`, `f_surv`, `f_empPoT` | **REMOVE** | M132; WI §4.1 #29 (`int` overflow) | Debug baseline only, overflow guard · S2, S19 |
| M143 | L1425-1433 | `f_potModel` (analytic with drift + empirical blend, cap 0.95) | **REMOVE** | rows 96, 161; E15 D3.1 (in range on 0 of 12 datasets; the analytic driftless core only: this blend itself was not tested, E15 R10.7) | — · S2 |
| M144 | L1436-1444 | `f_potBase` distance-matched random-level baseline | **REPLACE** | WI P08; ARCH §12.8 | the baseline idea becomes the causal placebo ledger and the Debug random-level baseline · S15, S19 |
| M145 | L1447-1461 | `f_reachD`, `f_reachClass` (CORE / EXTENDED / STRETCH) | **REMOVE** | row 192 | U3 cone · S1 |
| M146 | L1465-1486 | `f_invalidation`: nearest opposing pool + 0.10·ATR buffer, else EXE swing, else 1.5 ATR; min risk 0.25 ATR; drift race | **REPLACE** | row 208; ARCH §11.1; prohibition 17 | structural stop I = nearest opposite Active **pool** with 0.5 ≤ b ≤ 8 ATR (next pool if nearer than 0.5); no EXE-swing or 1.5-ATR fallback (INCOMPLETE "no structural stop"); I at the pool price (the v2 0.10·ATR buffer is not in ARCH §11.1) (E17 A3 geometry, VC) · M22 · S13 |
| M147 | L1489-1493 | `f_raceAdj` | **REMOVE** | row 168 | — · S2 |
| M148 | L1498-1504 | `f_calMult` | **REMOVE** | row 167 | — · S2 |
| M149 | L1506-1536 | `f_profile` (difference-array volume profile) | **RESEARCH** | rows 114, 116; E10 (VC); ARCH §21 | M11 Auction Engine OPTIONAL-OFF, chart bars ≤ 1h, labelled "estimate" · S9 |
| M150 | L1539-1546 | `f_pathVol` | **REMOVE** | row 115 | — · S2 |
| M151 | L1548-1553 | `f_openTrial` (entry = close, `f_invalidation`, `f_potBase`) | **REPLACE** | ARCH §12.8 | O7 `Trade` open: entry at the next open (FAST O_{t+1}, BALANCED O_{t+2}), R unit S = abs(C_decision − I), cost charged once · S15 |
| M152 | L1556-1581 | `f_step` (candle-colour intrabar order; gap settles at the open) | **REPLACE** | WI P08 (88.1% vs 80.6%); E17 T6 conventions (VC); ARCH §18 | O7: stop by touch first, target by one-tick trade-through, stop first when both on one bar, gaps at the open, time exit at emission + H · S15 |
| M153 | L1583-1621 | `f_book` (family stats, 2H-bar residual blocks, race stats) | **REPLACE** | rows 171-173 | closed rings per role; block sums for the three-way verdict · S15 |

### 3.11 Live sweep (L1626-1641)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M154 | L1626-1636 | `liveSweep` on the committed target; `sweepAlert` (`alert.freq_once_per_bar`) | **REPLACE** | rows 69, 76 (a live breach closes back inside 49-51% of the time) | `…Live` provisional tag (opt-in, never written to state) and an opt-in "PROVISIONAL" alert; confirmed sweep = alert class 10 at the close · §14 · S16 |
| M155 | L1638-1641 | event flags `newDolEvent`, `newIfvgEvent`, `ifvgMsg`, `drawFlip` | **REPLACE** | ARCH §14 | per-class flags with dedupe keys; `drawFlip` removed · S16 |

### 3.12 Engine (L1646-2270)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M156 | L1646 | confirmed-bar gate | **IMPROVE** | row 2; WI P02 | `if barstate.isconfirmed and dataOK` · M01 · S3 |
| M157 | L1647, L2105, L2251, L2259-2270 | `inCalc` window, ledger start `last_bar_index − calcBars`, pre-calculation trim | **REMOVE** | OT §4.4b; ARCH §2 principle 4; §18 | every-bar engine; lint L-LBI · S3 |
| M158 | L1653 | `tailBar` | **KEEP** | ARCH §2 principle 4 (display scope allowed) | drawing updates only · S3 |
| M159 | L1655-1660 | step 0: survival-surface update keyed on `htfBias[H]` | **REMOVE** | M132 | Debug baseline only · S2 |
| M160 | L1662-1675 | step 1: `liqEvt` decay, displacement direction, BOS bars | **REMOVE** | rows 68, 152 | `bosUp/bosDn` bookkeeping kept for OB/FVG quality (M129) · S2 |
| M161 | L1677-1684 | step 2: grade open ledger records before sweeps | **REPLACE** | ARCH §4.2 E2, E14 | M21 resolve at the top of the bar (E2); O7 ledgers at E14 · S12, S15 |
| M162 | L1686-1692 | step 3: per-level `track` and strict touch | **REPLACE** | ARCH §6.2; C-15 | M06 `stepLife` on the pool **as it stood at t−1** (edge E-5), 14 states, one event per side per bar · S8 |
| M163 | L1693-1705 | partial-mitigation crop of non-active arrays (delivery Touch/CE/Full) | **KEEP** | row 73 | state 11 Partially consumed · S8 |
| M164 | L1706 | ejection beyond `ejectD` in `atrE` | **KEEP** | row 56 | state 13 Invalidated (ejected) · S8 |
| M165 | L1707-1710 | raid → `liqEvt` mapping (hold = continuation, reject = reversal) | **REMOVE** | row 68 (sum over-counts 1.10-1.15×; flips sign on ≈ 25% of raid bars); WI §4.2 #1 (wrong-signed) | lifecycle events as reason codes only · S2 |
| M166 | L1711-1720 | ghost on sweep/eject; HTF array parking (`hfReg.push`) | **KEEP** | ARCH §6.2 | ghosts → M141; parking kept (`imPark`) · S8 |
| M167 | L1722-1727 | step 4: drop raided registry entries | **KEEP** | WI P11 | + dead-keys ring (64) so a raided level cannot re-enter · M06 · S7-S8 |
| M168 | L1729-1787 | step 5: FVG → iFVG on a close through; same-direction overlap merge; Classic teal-green #00B478 (L1739) | **KEEP** | row 81; WI P19 (first retest holds 49.1-50.2%, n 25,244) | iFVG kept for the Classic look; alert class 15 (OFF) · M07 · S8 |
| M169 | L1789-1806 | step 6: iFVG upkeep (body closes inside, failure, fade beyond ejection) | **KEEP** | — | right-edge update consolidated with L2364-2368 (duplicate) · S8 |
| M170 | L1808-1823 | step 7: OB → breaker flip (`tookLiq` only) | **RESEARCH** | row 83 | OFF · S8 |
| M171 | L1825-1912 | step 8: order blocks on a body close through the last swing (quality 0.40 FVG + 0.30 liquidity + 0.30 leg) | **KEEP** | row 82; WI §4.1 #22-23 (retest candle, near-always-passing quality gate) | default OFF; the definition defects stay unfixed because OB carries weight 0 and is off · S8 |
| M172 | L1914-1938 | step 9: BSL/SSL from chart swings (merge, anchor scan, `coilScore`/`indScore` at birth) | **IMPROVE** | rows 20, 42 | p = 5 pools, p = 3 internal labels; coil/induce arguments removed; `confT` = confirming bar · M04 · S7 |
| M173 | L1940-1971 | step 10: registry pushes (HTF/STF pivots with `hValid`, PD, PW, sessions) with prominence and `hlMult` | **IMPROVE** | rows 36-43 | PD/PW/PM from R4-R6, sessions in home zones; prominence and `hlMult` dropped; `formT` stored · S7 |
| M174 | L1972-1984 | registry eviction by tier decayed on a freshness clock | **REPLACE** | row 128; ARCH §6.1 | evict the farthest in `atrE` first · S2, S7 |
| M175 | L1986-2014 | step 11: registry → pool re-entry when within `maxATR`, on `regNew or bar_index % 5 == 0` | **IMPROVE** | WI P11; ARCH §2 principle 6 | stride keyed on τ = floor(`time`/tf_ms) (τ mod 5 = 0), not `bar_index` (AI-9); re-entry within 10·`atrE` (fixed, below the 15·`atrE` ejection so the hysteresis stays; AI-5) · S7 |
| M176 | L2016-2059 | step 12: HTF FVG parking (mitigation while parked), insert with guard `hOk` (L2044), `maxAway` on arrival (L2053) | **KEEP** | row 46; WI §4.1 #25 (lockout) | guard kept (AI-1); parked HTF FVGs return within 10·`atrE` (L2038, fixed; AI-5); quality/direction check PD-5 not added (weight 0) · S8 |
| M177 | L2061-2083 | step 13: chart FVG targets (quality ≥ `fvgQMin`) + inversion tracker | **IMPROVE** | rows 77-80 | void merge, CE, `formAtr`, mitigation 0-3; inserted through the M04 API · S8 |
| M178 | L2085-2092 | step 14: draw vector D (`0.5·htf + 0.3·stf + 0.2·exeIB`, displacement, `liqEvt`), `dGate`, `drawFlip` gated by `inCalc` | **REMOVE** | row 152 | — · S2 |
| M179 | L2094-2103 | step 15: volume-profile cache | **REMOVE** | row 115 | — · S2 |
| M180 | L2106-2121 | step 16: stacks | **REPLACE** | rows 57-58 | M05 regions · S7 |
| M181 | L2123-2142 | step 17: killzone affinity, `f_calMult`, VP multiplier, `evaluate` | **REMOVE** | rows 115, 124, 151, 167 | replaced by the M17 rank · S2, S10 |
| M182 | L2144-2150 | out-of-range score zeroing (1.1× band for the active DOL) | **REPLACE** | ARCH §8.1 | band 0.25 ≤ d ≤ 6 and the challenger rule · S10 |
| M183 | L2152-2168 | step 18: pool trim by score or neutral pillars (+10 for external) | **REPLACE** | row 56; ARCH §6.2 state 14 | budget trim farthest first (resource rule, "Expired") · S7 |
| M184 | L2170-2248 | step 19: two-stage draw-aligned selection, counter-draw fallback, side-flip ×2 hysteresis, ghost on ejection | **REPLACE** | rows 152-154, 159 | both sides' best targets, leading destination (geometry only), Approaching on the frozen prior, 2/1-bar challenger · M17 · S10 |
| M185 | L2250-2258 | step 20: open a ledger record for the active DOL | **REPLACE** | ARCH §10.2, §12.8 | probe issue at E15 (τ mod S_p = 0); marker ledgers at E14 · S12, S15 |

### 3.13 Live readouts and alerts (L2275-2307)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M186 | L2275-2280 | live `activePoT` (drift, unclosed bar, 0.95 cap; 0.95 after a live sweep) | **REMOVE** | rows 161, 224; WI C2, C13 | — · S2 |
| M187 | L2281-2287 | `dolShown` (live PoT ≥ `minPoT` decides visibility) and `annNow` | **REPLACE** | row 224 (no live value decides visibility); ARCH §15 rule 8 | alert class 8 "new leading target" from confirmed flags with key (class, side, level key) · S16 |
| M188 | L2292-2295 | `alert()` "New DOL Target Active" with "PoT xx%" and score | **REPLACE** | row 214; ARCH §14 | class 8 (OFF by default), no PoT, no score · S16 |
| M189 | L2296-2297 | `alert()` "New iFVG Formed" | **KEEP** | ARCH §14 class 15 | OFF by default · S16 |
| M190 | L2298-2299 | `alert(sweepMsg, alert.freq_once_per_bar)` | **REPLACE** | rows 69, 76; WI C13 | confirmed class 10 + opt-in PROVISIONAL alert (message starts "PROVISIONAL") · S16 |
| M191 | L2300-2302, L2307 | "Draw Direction Flip" `alert()` and `alertcondition` | **REMOVE** | row 152 | — · S2 |
| M192 | L2304-2306 | three `alertcondition`s (PoT placeholder in L2304) | **REPLACE** | ARCH §14 | 15 `alertcondition`s at global scope, constant messages, typed `{{plot("…")}}` placeholders · S16 |

### 3.14 Rendering (L2312-2511)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M193 | L2312-2314, L2351-2360 | delete and recreate every drawing on every tick | **REPLACE** | ARCH §13.5; atlas 18 F16 (setters ≈ half the cost of `*.new`) | persistent `var` objects moved by setters; owner-held handles for variable counts · S17 |
| M194 | L2316-2334 | reach-band and median-bars computations on the last bar | **REMOVE** | rows 157, 192 | — · S1 |
| M195 | L2335-2344 | ETA\|hit (bars-to-hit of past hits at a similar distance) | **REMOVE** | row 157 (shows 9 bars where the truth is 19-25) | ETA50 unconditional, "model", Detailed (ARCH §8.5) · S1, S10 |
| M196 | L2345-2349 | invalidation and `f_raceAdj` WIN≤H | **REPLACE** | rows 168, 207-208 | M22 stop, R:R, break-even; no WIN, no EV · S13 |
| M197 | L2364-2368 | iFVG right edge kept flush on the live bar | **KEEP** | WI §4.3 (duplicate of L1803-1806) | one owner of the right edge · S8, S17 |
| M198 | L2370-2376 | candidate-pool lines | **KEEP** | ARCH §13.1 Debug | Debug only · S19 |
| M199 | L2378-2387 | HTF objective line and label | **REMOVE** | row 222 | — · S1 |
| M200 | L2389-2409 | secondary targets with score and an uncalibrated "%" | **REPLACE** | rows 161, 219; lint L-PCT | Detailed top-3 per side with "DS n" (K2), no "%" · S18 |
| M201 | L2411-2418 | reach-band boxes and lines | **REMOVE** | row 192 | — · S1 |
| M202 | L2425-2428 | tooltip listing the five pillar values | **REPLACE** | rows 150-151, 220 | reason codes with evidence tags · S17 |
| M203 | L2429-2432 | invalidation line "⊗ INVALIDATION" | **REPLACE** | ARCH §13.1 | "INVALIDATION price · b ATR" while a scenario is live, always in Detailed · S17-S18 |
| M204 | L2433-2451 | Clean DOL render: dashed zone (border 75, fill 92), five-layer glow (widths 10/7/4/2, transparency 90/80/60/30, white core 15), dashed tether at 30, label "Target: …" / "PoT: xx%" or "Swept ✓", light-background ink | **KEEP** | WI P24 (reference within ±1 RGB except the core); C-26; user decision 2 | the **"Classic DOL look"** (ARCH §13.2): core transparency 15 → **10** (ΔE 6.7 → ≈ 0.9); line 2 "Draw Score n (rank)", or "PoT(60): 71% ±6" only after the chart's K4 gate for O1 at H; zone = the live scenario's target, else the leading destination with a 2-bar challenger · S18 |
| M205 | L2452-2473 | Terminal HUD (score meter, PoT, ETA\|hit, DRAW, killzone, AGE, R:R, WIN≤H, EV) | **REMOVE** | rows 157, 171, 210; C-30 C3 | Detailed info table and Debug dashboard · S1 |
| M206 | L2475-2511 | LVN zones | **REMOVE** | row 115 | not in v1 · S1 |

### 3.15 Tables (L2516-2666)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M207 | L2516-2517 | one `dash` table (4 × 22) at a user position | **REPLACE** | ARCH §13.4 | Classic table `top_right`; Detailed info `top_center`; DQ chip `bottom_right`; Debug `middle_right` · S17-S19 |
| M208 | L2520-2531 | Clean "Timeframe \| Bias" table (swing bias, internal bias while the swing is undecided, N/A rows) | **KEEP** | row 132; user decision 2 | Classic preset: values from the `[1]` reads only (AI-2); tooltip "Structure state, not a forecast. Structure states showed no directional skill in testing (E7) [L4]" · S18 |
| M209 | L2532-2539 | "⚠ CHART TF > EXEC TF" and "Target NONE / FILTERED" rows | **REPLACE** | WI C9; row 224 | auto-fit avoids the warning; the PoT-filter row disappears; "no target within 6 ATR" is shown on the target label · S18 |
| M210 | L2542-2666 | Terminal panel (PREM/DISC, DRAW meter, TARGET, PoT, R:R/WIN/EV, POOL, ACCURACY, EDGE verdict at z ≥ 2, BARS→HIT, heat, family rates, RACE, PF) | **REMOVE** | rows 32, 152, 157, 171 (false "✓" on 13.5% of 288 no-skill paths), 210 | Debug dashboard (ARCH §13.1) and the three-way verdict (ARCH §12.8) · S1, S19 |

### 3.16 Data window (L2671-2682)

| ID | v2 lines | Feature | Class | Evidence | Migration action |
|---|---|---|---|---|---|
| M211 | L2671-2682 | six plots: DOL Price, DOL Score, DOL PoT %, Draw Direction D, Ledger Hit %, Swept DOL Price | **REPLACE** | row 230; ARCH §13.6 | 18 typed data-window plots (state, marker event, targets, distances, DS, K4 reach, stop, CRR′, range, coverage, volatility percentile, reason code, K4 gate) · S17 |

---

## 4. Useful mathematical ideas carried into APEX

| v2 idea (lines) | Why it is sound | Where it goes |
|---|---|---|
| Reflection-principle touch probability with a log-space overflow guard (L438-461) | P(touch within H) = 2 × P(finish beyond) holds on CME 5m/1H bars (WI P04); EX-01 accuracy 4e-8 | p₀ prior and ETA50, μ = 0 (M17) |
| Finite-horizon two-barrier race by eigen-expansion with an adaptive term count (L483-499) | geometry predicts which side is taken first within 2 pp at H = 60 (row 155) | first-touch geometry (K3) and the survival N(k) of CRR′ (M17, M22) |
| Distance-matched random-level baseline (`f_potBase`, L1436-1444) | the right comparison for "is this level special" (WI P08) | placebo ledger and the Debug random-level baseline (M23, M26) |
| Overlap correction of window counts (L1431: n/(0.6·H)) and 2H-bar residual blocks (L1586-1591) | overlapping outcomes are not independent (row 174) | n_eff = n/H, deff from block variance, block ring of M21 (ARCH §10.4-10.5) |
| Exact anchoring: HTF-open map + binary search + clock estimate (L1258-1302) | a zone sits on the candle that printed it (WI P10) | M04 display anchors (`anchorBar`), `formT` identity |
| Merge at creation with the outer-price rule and the same-print exception (L1204-1224) | removes duplicates at the source (E6 D.1) | M04 (with AI-3, AI-4) |
| Origin lockout `maxAway` (L681, L729) | a fresh array is the origin, not the destination (row 55) | state 3 → 4 (M04/M06) |
| Slow-ATR floor for ejection (`atrE`, L930) | a quiet session does not eject valid levels | M04 ejection beyond 15·`atrE` |
| Difference-array volume profile, O(1) per bar of input (L1512-1528) | cheap, exact construction | M11 (OPTIONAL-OFF) |
| `ta.highest/lowest(H)` forward windows (L971-972) | O(1) evaluation of "traded through within H" | M21 probe resolution |
| Candle-colour intrabar order (L1562-1564) | orders high/low correctly 88.1% vs 80.6% (WI P08) | documented; **not** used by O7, which follows E17 T6's stop-first rule so the live record is comparable with the tested one (ARCH §18) |

## 5. Duplicated calculations consolidated

| Duplicate in v2 | Lines | Consolidation |
|---|---|---|
| Two PoT engines (analytic and empirical blend) and two blends (`f_potModel`, `f_potBase`) | L1425-1444 | one frozen prior per cell (ARCH §8.2), one K3 producer per outcome |
| Reach bands and PoT (both from the survival surface) | L1447-1461, L1406-1422 | U3 cone (range) and the prior (reach) |
| `liqEvt` raid lean and lifecycle tracking | L1707-1710, L1686-1720 | one lifecycle (M06) |
| HTF FVG request separate from the HTF structure request | L975, L1004 | R1 tuple |
| D/W fold requests plus chart calendar trackers for the same levels | L1013-1028 | R4-R6 levels + `f_rangeTrack` anchors |
| iFVG right edge updated twice | L1803-1806 and L2364-2368 | one owner (M25 setters) |
| `f_levelName` and `f_shortName` | L535-558 | one name function |
| `f_invalidation` called at ledger open and again on the last bar (each with up to 2 × 400 race terms) | L1550, L2346 | M22 computes the stop once per confirmed bar; the race is evaluated only when every earlier check passed (ARCH §16.4) |
| Terminal and Clean renderers | L2433-2473 | one Visual Engine with three views (ARCH §13.1) |
| Three 14-tuple structure requests with 9 unused values | L975-977 | 12 shifted outputs + `time[1]` (ARCH §16.1) |

## 6. Unreliable assumptions removed

| v2 assumption | Lines | Evidence against | APEX replacement |
|---|---|---|---|
| Drift toward the level (`potMu`, `driftW` 0.5) | L967-969, L700, L1426 | E1 0/99; regression 7-118% and momentum 6-23% worse than the random walk; zero drift +3.66% log loss (row 96) | μ ≡ 0 everywhere |
| σ50 of close changes scaled by √H; PoT capped at 95% | L968, L451-461 | E15 HEUR0 slope 0.51-0.73 (over-confident; the analytic driftless form, μ = 0; the default Empirical blend was not tested, E15 R10.7); E17 B2 (a 5-bar surface used unrescaled at 60 bars under-predicts by 42-45 pp; √H-rescaled 5-bar bands still fail the tercile rule, coverage 0.71-0.78, E17 R10) | per-H prior cells; never rescale by √H |
| Five pillars with hand weights | L154-159, L696-736 | rows 150-151; E15 ablation | distance through the frozen prior |
| Source tier / level hierarchy (PW > PD > session) | L523-533 | row 128; E8 P1b (CME 1h weekly reached 14 pp *less* than daily at equal distance) | type = reason code |
| Freshness decay and maturation | L703-710 | row 72; E6 B.6 | none (resource-rule expiry) |
| "Outermost pool of a stack is the draw" | L1337-1371 | row 58 | regions with members |
| Raid that holds = continuation, rejects = reversal | L1707-1710 | E6 B.2 0/42; WI §4.2 #1 (wrong-signed) | lifecycle events, no direction |
| Order-flow draw vector and counter-draw penalty | L2085-2092, L731-733 | row 152 (47.4-52.7% first-side accuracy; 3.8-8.3 pp accuracy cost) | leading destination by geometry, described, not forecast |
| Killzone affinity and off-killzone hysteresis | L627-632, L1060-1061 | row 124 | none |
| Volume-profile path cost | L1539-1546, L2139-2141 | row 115 (63-86% of "thin" are clamp artefacts) | none |
| Per-family calibration multiplier; ledger-corrected race | L1489-1504 | rows 167-168 | OE50 (level only) + the K3 → K4 gate |
| EDGE verdict at z ≥ 2 on a cumulative sample | L2621-2623 | row 171 (false "✓" on 13.5% of no-skill paths) | anytime-valid three-way verdict with ≥ 30 effective markers and ≥ 20 blocks |
| ETA given hit, heat, EV, L50 | L2335-2344, L2465-2471, L2592-2596, L2628-2641 | row 157; WI X02 (EV −0.62R to −0.97R where the truth is 0) | ETA50 unconditional; no EV |
| 1.5-ATR fallback stop | L1478 | prohibition 17 | INCOMPLETE |
| Sessions in one New York zone, membership by bar open | L120-122, L851, L888 | E8 (VC): 1H NY AM range wrong on 80.2% of days | home zones + exactness test |
| `timeframe.change` marks the requested period | L1013-1014 | E14 P6 (1,693 of 1,699 disagreements at 240; VC in PineTS) | `time[1]` of the request |
| Coil and inducement as density | L938-947 | rows 86-87 | none |

## 7. Repainting and reload risks in v2, and their fix

| # | Risk | v2 lines | Evidence | APEX fix | Phase 6 test |
|---|---|---|---|---|---|
| RP1 | Calculation window `last_bar_index − calcBars`: selection, ledger and alerts depend on where history ends | L1647, L2091, L2095, L2105, L2251, L2259-2270 | OT §4.4b: DOL Price differs on 186-779 past bars, alerts on 130-406 keys; stress C6 FAIL on S32 (4,321 bars) and S41 (4,443 bars), both PASS with a 20k window (`baseline_v2_calc20k`) | every-bar engine; lint L-LBI | VP-R2 (T6), C6 |
| RP2 | Cumulative learned state (`f_calMult`, `f_raceAdj`, surface, ledger) depends on the history start | L1152-1172, L1489-1504 | OT §4.4c: start-point test FAIL; WI §4.3 PENG-10 | bounded rings and blocks keyed on τ | P6-S1 (T5) |
| RP3 | Live PoT includes the unclosed bar and decides visibility and the alert timing (`dolShown`, `annPend`) | L2276-2287, L2421 | row 224 | no live value in state or visibility; `…Live` only | VP-R4 (T7), C7 |
| RP4 | Sweep alert fires intrabar (`freq_once_per_bar`) | L2299 | E6 B.4 (closes back inside 49-51%) | confirmed class 10; provisional opt-in labelled | C7(b) |
| RP5 | Bias table reads the requested bar's own bias on the HTF-closing chart bar (`time(tf, bars_back = -1)`) | L988-996, L592-595 | not testable offline (OT §5 R-13 (a), (b)) | removed (AI-2) | — |
| RP6 | Registry re-entry stride on `bar_index % 5` | L1987 | ARCH §2 principle 6 | τ-keyed stride (AI-9) | P6-S1 |
| RP7 | Calendar periods from `timeframe.change` | L1013-1014 | E14 P6 | `time[1]` of R4-R6 | VP-R7 |
| RP8 | Session levels emitted one bar after the session; membership by bar open | L887-915 | E8 D.2.3 (up to 180 min late on 4h) | final at the containing bar; exactness test | X-DST, VP-D7 |
| RP9 | `drawFlip` alert gated by `inCalc` | L2091 | RP1 | removed | — |
| RP10 | Drawings deleted and recreated on every tick (visual flicker; not a state repaint) | L2351-2360 | WI §4.3 | setters; polylines rebuilt only on a signature change | T10, C5 |

## 8. Visual problems found in v2

| Problem | Lines | Fix |
|---|---|---|
| "%" printed for uncalibrated numbers (target label, secondary targets, HUD, panel, data window) | L2449, L2407, L2465, L2587, L2679, L2681 | `f_fmtProb` is the only "%" path (K4/R); L-PCT lint |
| White core at transparency 15 (reference needs 10) | L2437 | 10 (WI P24) |
| Terminal HUD and panel clutter (score meters, DRAW, killzone, EV) | L2452-2473, L2542-2666 | removed; Detailed/Debug |
| One table position for every content; possible clash with a second table | L2516 | fixed positions (ARCH §13.4) |
| Ghosts only for hits (survivorship-biased trail) | L1373-1385 | ghosts of every outcome; outcome tags at resolution bars |
| LVN boxes and reach bands crowd the price area | L2411-2418, L2475-2511 | removed |
| Bias table can read "FILTERED" or a warning row | L2532-2539 | removed (auto-fit; no PoT filter) |
| Nearest-target colour implied a direction (D-aligned selection) | L2170-2248 | both sides' targets with equal weight (A-17) |
| Four extra themes | L244-306 | Classic + Custom |

## 9. Performance problems found in v2

| Problem | Lines | APEX handling |
|---|---|---|
| 8 request calls (7 `security` + 1 `security_lower_tf`), three 14-tuples with 9 unused values, an always-on 1H feed | L975-977, L1004, L1019-1020, L1066-1067 | 8 calls, 60 elements, every element used (ARCH §16.1) |
| `f_raceH` up to 400 terms per call, called at ledger open and on every last-bar tick | L483-499, L1484-1485, L2346 | race only on the last bar (Detailed) and inside CRR′ when every earlier check passed |
| Every drawing rebuilt on every tick | L2351-2360 | setters (ARCH §13.5) |
| Confluence loop over 9 anchors for every pool level each bar | L714-716, L2124-2127 | removed |
| Pool trim `while` loop with a full scan per removal | L2153-2168, L2261-2270 | farthest-first trim, O(P) per removal (pool ≤ 40) |
| `ttHit`/`maeHit`/`dHit` shifts and the last-bar similarity scan | L1607-1610, L2338-2344 | removed |
| Hourly profile rebuild | L2095-2103 | removed (M11 OFF) |
| **New cost:** APEX runs the engine on every bar (v2 limited it with `inCalc`) | — | ARCH §16.4 estimate ≈ 6.5 k ops average; risk R-1, Profiler P6-R1, mitigation ladder §16.6 |

## 10. The v2 "before" picture on the E13 stress suite (exploratory)

- **Source:** `apex/validation/stress/out/results/baseline_v2/summary.md` (written 2026-12-03 10:19 UTC by the E13 builder). The E13 report now has its results and an R10 verdict, confirmed with corrections (2026-12-04): all 50 scenarios re-ran bit for bit and the checker totals below reproduce exactly. The numbers describe v2, not APEX. Two R10 limits apply: S43 and S48 plant no level, so they do not exercise repeated sweeps of one level, and C7 cannot see commit-vs-reload divergence.
- **Totals over 50 scenarios:** C1 run PASS 50; C2 defined FAIL 1 (S02 flat line: target plots partly defined on 28 bars); **C3 alerts FAIL 47** (level re-announcements within 10 bars, e.g. S01: 12 "new target" and 4 "target swept"; iFVG alert storms in 17 windows); C4 target side FAIL 3 (S02, S03, S32: targets beyond 50 ATR on 8, 27 and 20 bars); C5 bounds FAIL 2 (S07 lines at y = 24,763; S49 one box); **C6 repaint FAIL 2** (S32, S41: the `calcBars` window, RP1); C7 PASS 2 of 2 (weak evidence: the replay cannot see commit-vs-reload divergence, and v2's intrabar sweep alert never fired in either replay; E13 R10.3, R10.6); C8 scale PASS (alert Jaccard 0.935-0.965, side agreement 97.8-99.4%; the shortfall from 1.0 is tick-grid rounding of the trio members, and an exact integer-tick trio gives 1.0 on both, E13 R10.4).
- **What APEX must change to pass:** C3 through per-class dedupe keys, classes OFF by default and the challenger rule; C4 through the 0.25-6 ATR band; C5 through `xloc.bar_index` geometry inside the 500-bar range; C6 through the every-bar engine. VALIDATION_PLAN §4 pre-registers these as acceptance checks.

## 11. User-preference conflicts that touch v2 features (WI §6 / C-30)

| WI conflict | v2 feature | Resolution |
|---|---|---|
| C1 default look | Clean style with table and iFVG ON (L179, L209, L229) | Clean default with the table OFF; "Classic DOL look" restores it (user decision 2) |
| C2 PoT label | "PoT: 70.1%" (L2449) | "Draw Score n (rank)" until K4 (C-26) |
| C3 HUD readouts | Terminal HUD/panel | Debug dashboard OFF; biased readouts removed |
| C4 "always a DOL" | selection always picks one | both sides computed; markers and path may be NEUTRAL |
| C5 blue/red | — | user decision 3 |
| C6 marker vs target colour | zone colour by side | zone = target side; marker/path = live scenario; tooltip explains |
| C9 "Execution" row | row naming | renamed rows; auto-fit kept |
| C13 live PoT and intrabar sweep alert | L2280, L2299 | confirmed alerts; provisional opt-in |
| C14 "no lagging Neutral" | table never NEUTRAL on undecided swing (internal fallback) | the table may read NEUTRAL |
| C15 "0 errors on TradingView" | validator 0 errors | TradingView compile NOT RUN; the user runs it (BUILD_PLAN checkpoints) |
| C7, C8, C10, C11, C12 | not v2 features (early engines / spec) | as C-30 |

## 12. Preservation of the original (spec prohibition 20)

- `indicators/dol_engine.pine` is **never edited** (BUILD_PLAN header). APEX is built in `apex/APEX_ULTIMATE.pine`, created in S0 as a byte copy (SHA-256 above), and every step keeps a snapshot `apex/APEX_TESTS/phase5/snapshots/S<k>.pine`.
- The overhauled v2 is also in git history (commit `48fb4d3`); the pre-overhaul file is `apex/legacy/dol_engine_v2_00a405a.pine`; the earlier projects (early DOL Engine, Liquidity Flow Pro, XAUUSD Fast/Balanced Pro, Buy/Sell indicator) are in `apex/legacy/`.
- `APEX_CHANGELOG.md` lists every change from v2 by these M-IDs.

## 13. Architecture issues (recorded, not silently resolved)

| ID | Where | Issue | Evidence | Recommended resolution |
|---|---|---|---|---|
| **AI-1** | ARCH §3.3 edge E-5 | E-5 argues that a level confirmed at bar t "cannot be traded through by bar t itself: the confirming bar lies inside the level's own window". That holds for chart pivots and sessions, **not** for levels that arrive with a new period: R4-R6 PD/PW/PM and R1/R2 HTF/STF pivots become known on the **first chart bar of the new period**, which lies outside the level's window and can trade through it. v2 prevents this with explicit insert-time guards: `f_pushExt` `high <= px` (L1305), `f_anchorScan` validity (L1243-1246), HTF FVG `hOk` (L2044). | v2 code | Phase 5 keeps the three guards (or marks such a level terminal on insertion); ARCH E-5's justification is amended to "guarded at insertion". VALIDATION_PLAN X-ARRIVE tests C4(c) on arrival bars. |
| **AI-2** | ARCH §16.1 (fresh pair dropped), §13.2 (Classic table) | Dropping the fresh read re-opens the overhaul's P1 fix rp-bias-done/struct-F2: after the market closes (evenings, all weekend) the D and 4H rows show the state as of the **previous** completed HTF bar. ARCH does not state this regression; ledger row 5 allows the fresh read as OPTIONAL-OFF after a TradingView check. | WI §4.1 #2; row 5 | Disclose in the table tooltip ("as of the last completed <TF> bar before the current one") and the user guide; keep row 5's OPTIONAL-OFF path for after the user's Bar Replay check. |
| **AI-3** | ARCH §6.1 key triple; §12.2 "one marker per (side, level key)" | `f_mergeAt` moves a pool outward when an equal print is slightly beyond it (L1209-1216). The key (kind, price in ticks, `formT`) then changes, so the marked-level set, the dead-keys ring and the alert dedupe can treat the merged pool as a **new** level: a second marker on the same liquidity becomes possible. | v2 L1209-1216; ARCH §6.1 | Freeze a creation key `key0` and keep it through merges (or add the new key to the marked set on every outward merge). VALIDATION_PLAN test 41 / X-RARE on S42. |
| **AI-4** | ARCH §12.6-12.8 (T frozen) | v2 carries open ledger records' target edge outward on a merge (L1217-1219). Under O7 the target T of a live trade is frozen at emission; the carry must go. ARCH implies it but does not say it. | v2 L1217-1219 | Drop the carry (M135). |
| **AI-5** | ARCH §6.1, §8.1, §17.4 | Three v2 constants are not specified once their inputs go: the pool zone depth `zoneATR` 0.20 (L106-107, used L1924, L1936, L2010), which sets the Classic zone height for pools; the FVG quality gate `fvgQMin` 0.45 (L128, L2066, L2076), which ledger row 78 calls a clutter filter; and the registry/parking **re-entry distance**, which v2 takes from `maxATR` = 10 in `atrE` (L1996, L2038) while ARCH removes `maxATR` and states only the 15·`atrE` ejection. | v2 code; row 78 | Keep all three as fixed constants listed in ARCH §17.4 (zone depth and quality: display/clutter only, never in d or rank; re-entry 10·`atrE`, below the 15·`atrE` ejection so levels do not oscillate in and out). |
| **AI-6** | ARCH §20 errata list | Narrowings of ledger rows that ARCH makes without listing them in §20: row 5 (fresh HTF read OPTIONAL-OFF → not built); row 32 (premium/discount display CONTEXT-ONLY → not shown); row 51 (session opens / midnight open OPTIONAL-OFF → not built); row 85 (crypto ≥ 1h opposing-FVG −0.1 logit per FVG OPTIONAL-OFF → not built; LIQ-E12 research only); row 170 (ledger intrabar order: colour rule → O7 stop-first, listed in §18 only); row 201 (target percentile inside the cone tooltip, OPTIONAL-OFF → not built). None changes a CORE behaviour. | ledger rows; ARCH §17.5, §18, §20 | Add them to ARCH §20 so ledger and architecture agree. |
| **AI-7** | ARCH §3.1, §18; BUILD_PLAN S2 | Line-reference errata (writers locate by name, so the risk is low): `liqEvt` raid mapping is **L1707-1710** (ARCH §18 and S2 cite L1704-1706); `objId` is **L1130** and the objective is computed at **L2190-2198** (ARCH §18 cites L1127-1128 = `challId/challN`); `tfWarn` is **L1102-1107** (ARCH M01: L1100-1105); `atrLen` is **L100** (ARCH §18: L101); `maxATR` is **L142-143**; session inputs are **L120-122** (ledger row 40: L117-121). | this inventory | Correct on the next ARCH revision. |
| **AI-8** | ARCH §8.2 (p₀ uncapped) | v2 `f_pot` caps at 0.95 (L461). Reused as-is, every candidate with p₀ ≥ 0.95 (d ≤ 0.303 ATR at H = 60) ties in the rank and in the Draw Score logit ring. | v2 L461; EX-02 | Drop the cap for the prior (M068); the 0.01-0.99 clamp belongs to OE50's display value only. |
| **AI-9** | ARCH §4.2 E6 "every 5th bar"; §2 principle 6 | v2 re-entry uses `bar_index % 5` (L1987). Principle 6 requires τ-keyed strides; E6 does not say so. | v2 L1987 | Key on τ mod 5 (M175). |
| **AI-10** | ARCH §12.2 Q·Data ("no GAP/HOLE/**roll** flag"), N3 | No module defines a roll flag: M01 defines GAP (abs(O − C[1]) > 4·A[1]) and HOLE only, and ledger row 14's roll detector is OPTIONAL-OFF Debug. Computed here on the data lab's 1h files (ATR14 Wilder): of the 8 DATA_CATALOG roll steps for ES and NQ, **only 2 exceed 4·A[1]** (ES 2025-09-01 5.43×, NQ 2025-09-01 4.43×); the other 6 are 1.37-3.24 × A[1] (ES 2025-05-22 57.25 pts = 3.03×; NQ 2025-06-08 236 pts = 3.24×; ES/NQ 2025-12-14 3.10× / 2.71×; 2026-03-15 1.37× / 1.50×). Those steps would enter the cone rings and the pools unflagged. | data lab `ES_1h`, `NQ_1h`; DATA_CATALOG roll table | Either define "roll" as GAP only and say so in N3, or add a calendar roll list per root (vendor switch dates) as a data-quality input. VALIDATION_PLAN X-GAP reports per roll step which flag fires. |

## 14. Provisional dependencies of this migration

| Item | Depends on | If the pending verdict reverses |
|---|---|---|
| O7 fill rules replacing `f_step` (M152); structural stop geometry (M146); I1-I4 as reason codes; Auto H | E17 VC (resolved 2026-12-05) | all stand; I1-I4 withdrawal only after a pre-registered test on fresh data; each still lives in one text block / constant (ARCH §19.1) |
| Marker "Tested" text that cites E2 C3 | [P-E2] | text changes |
| Every Pine mechanic carried from v2 (requests, alerts, drawings) | E14 VC in PineTS (R10 2026-12-04); TradingView compile, Bar Replay NOT RUN | fixed after the user's compile and Bar Replay |
| Any "non-repainting" wording (M001) | VALIDATION_PLAN AC-4 and AC-7 on APEX (E13 is VC on DOL v2 only) | not stated until the Phase 6 audit passes |

*End of DOL_V2_MIGRATION.md. Line numbers were read from the 2,682-line file with the SHA-256 above. The roll-step ratios in AI-10 are a descriptive computation on the data lab files done for this document; no experiment was re-run.*
