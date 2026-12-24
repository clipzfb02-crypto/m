# ref_s9_vol · usage card (BUILD_PLAN S9 parity reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s9_vol.py` (library + CLI), tests `tests/test_ref_s9_vol.py`, Pine twin `tests/fixtures/s9_probe.pine`.
- **For:** the S9 step writer (BUILD_PLAN S9, M09 Volatility + M16 Regime = S9a, M10 Volume = S9b), and Phase 6 SUT-R (VALIDATION_PLAN §1.1).
- **Written:** 2026-12-05 by the S9 test-support agent (BUILD_PLAN process rule 6).
- **Verified:** 2026-12-06 by an independent verifier (a second implementation written from ARCH/MATH agrees on every column and bar of NQ 1h, ES 5m, BTC 1h 2012 and GC 1h; hand checks of the slot table, warm bar, Hys-B ties, tercile cuts, DST and percentiles; the T5 prediction re-run through `repaint_test.mjs` on the probe). Fixes: (1) `wFeed` follows the current MATH F-22 (E10 R10 correction landed 2026-12-05 07:58, after this reference was written): no `"cfd"` test, `"economic"`/`"fundamental"` → 0; (2) `shock` is na where A[1] ≤ 0 (MATH §0.3), which moves BTC 2012's first shock from bar 14 to 22; (3) `start_point_report` now predicts the gate's convergence clause, which fails for `vState` by design (section 1.1).
- **Independence:** written from ARCH §3.1 rows 09/10/16, §3.3 E-6, §4.1, §4.2 E0/E8, §6.3, §6.4, §7.5, RT_pine P-8/P-20; MATH F-01, F-02, F-16…F-20, F-22, F-43, §0.3, B2, EX-24; FEATURE_REGISTRY VOL-01…07, VLM-01…04; FORECASTING §3.1; the docs mirror; `refcommon.py`, `ref_s6_sessions.py`. Never from `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`. Research code (E4 `e4lib.py`, E1 `e1_run.py`, the E10 G1 table) is used only for the agreement report.
- **Rule when documents differ:** ARCH wins. Every place where ARCH and the experiment code differ is named in section 5, with the measured size of the difference.
- **Rulings 2026-12-06** (ARCH §20.2; applied by the S9 reference maintainer, 2026-12-06): **R-34** wV = 0 (INSUFFICIENT) on bars 0-98 and on an na-volume bar (`wv_rule` "r34"; the old reading is `"windows"`); **R-32** the WARMUP window counts the last 500 **engine** bars (`warm_bars` "engine"; the old chart-bar `ta.lowest` reading is `"chart"`, identical on every data-lab file), and the S9 pct_ds bullet is parity with this reference; **R-31** `vState` and `Vol percentile` are history-dependent and gated on tail agreement only (`start_point_report` now predicts both, with `pass_gate`); **R-28** no template → `slotIdx` na, π = `pctRaw`, RVOL/THIN na (already this reference's reading; unit test added); **R-33** the per-session mean volume per bar (already this reference's reading). Every other output is unchanged (section 6).

## 1. What the S9 card compares, and what this reference supplies

| S9 acceptance bullet | Reference output | Check | Status on the recorded data |
|---|---|---|---|
| "Hys-B states equal `e4lib.classify` (E4 Python) with **0 mismatches after warm-up** on NQ 1h and ES 5m" | `vState` (also `hysState`, `hysRaw`) | (a) `compare_pinets.py` exact on `vState` from bar 0; (b) `ref_s9_vol.py classify-check` on the Pine's own π and `vState` | reference vs `e4lib.classify` on the same π: **0 / 5,644** (NQ 1h), **0 / 14,894** (ES 5m); probe: 0 on both |
| "pct_ds matches `ref_s9_vol.py` (error ≤ 1e-9·max(1, abs(x))); agreement with E4's `tod_deseason_atr` is reported where ARCH = E4 (1h)" (ARCH §20.2 R-32 replaced "pct_ds matches E4's `tod_deseason_atr`") | `dsX` (RMA14 of the ratio), `pctDs` | `compare_pinets.py`, tolerance 1e-9·max(1,\|x\|), `pctDs` from bar 513: **this is the gate** | Pine vs this reference must match exactly. The E4 agreement is **reported, not gated**: it holds only where ARCH = E4, on NQ 1h from bar 966 (and on every bar if the table is filled from bar 0); on 5m never, by definition (section 5, D1/D2) |
| "the tercile series equals E1's tercile code" | `psi`, `terc` | exact on `terc` from bar 513 | E1 agreement 99.913% (NQ), 99.748% (ES); every mismatch is the rank rule at a cut (D3) |
| "wV per `syminfo.type` and `syminfo.volumetype` equals MATH F-22 (the E10 G1 table as corrected by E10 R10), including "economic"/"fundamental" → 0 and an unlisted type → 0.6" (with ARCH §20.2 R-34: wV = 0 until bar 99 and on na-volume bars) | `wFeed`, `wV` | exact from bar 0 on the runs; the type strings the harness cannot vary (only `futures`, `crypto`, `forex`/`tick` presets exist) by desk check of the one-line `wFeed` expression in 2.1 against `w_feed` (unit table `test_feed_table`, 21 type/volumetype pairs) | 0 on bars 0-98 (R-34), then futures 1.0; BTC 2012 shows 0.6 / 0.3 / 0 (zero-heavy feed) |
| milestone T5 (start-point parity) on `vState` and `Vol percentile` (π) | `start_point_report` (`vState` fields and `pi`) | harness run (Pine vs Pine); the reference predicts it. ARCH §20.2 R-31: both are **declared history-dependent** and **gated on tail agreement ≥ 98% over the last 1,000 bars only**; `bars_to_converge` and episodes are reported. The target plots keep the 2·H rule on their unattributed disagreements (ARCH §20.2 R-67; "DOL Dist ATR [L2]" per R-68; VALIDATION_PLAN DEV-50) | tail agreement **1.0** on every run (**gate PASS**). Reported: `vState` `bars_to_converge` **840 / 696** (NQ 1h, skip 250 / 1000) and **5,501 / 5,989** (ES 5m); π **1,051 / 1,009** and **6,020 / 6,131**, all above 2·H = 120 by design (section 1.1) |
| interfaces `pctDs`/`pctRaw`, `vState`, `terc`, `shockAge`, `wV`, `rvol`, `thinFlag` | same-named columns | section 2.2 | — |

### 1.1 Milestone T5 on `vState` and `Vol percentile`: history-dependent, gated on the tail (ARCH §20.2 R-31)

The BUILD_PLAN milestone gate's strict reading passes a plot only if the tail agreement is ≥ 98% **and** the harness's `bars_to_converge` (last disagreeing bar + 1 − the later start) is ≤ 2·H = 120. For `vState` and π (`Vol percentile`) the second clause fails on every start point, for reasons fixed by ARCH, not by any coding choice:

- a later start is in WARMUP for its own 627-646 bars (1h) or 1,888 bars (5m) while the full run is already warm (ARCH §6.3 latch, 5 sessions + 500 engine bars), and its π is na for its first 513 bars;
- after both are warm, the later run's slot rings hold fewer sessions until 20 sessions of every slot have passed (≈ 5,500 bars on 5m), so its π differs until then, and the Hys-B path dependence keeps a few short `vState` episodes alive.

**Ruling R-31 (2026-12-06):** `vState` and `Vol percentile` are declared history-dependent (the warm-up latch, the 20-session slot rings and the Hys-B memory). They are **gated on tail agreement only** (≥ 98% over the last 1,000 bars); `bars_to_converge` and the episodes are **reported**; the target plots stay strict. BUILD_PLAN S9 and VALIDATION_PLAN DEV-47 carry the same declaration, so the S9 writer records these numbers in `STEP_LOG.md` and gates on the tail; no escalation is needed.

| Run (`repaint_test.mjs --mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within 120 --signals "vState [L2],Vol percentile [L2]"`) | skip 250 | skip 1000 |
|---|---|---|
| NQ 1h `vState`: tail agreement (gate); all-bar agreement; `bars_to_converge`; episodes, longest (later run's WARMUP bars) | **100% (PASS)**; 95.4991%; 840; 4, 250 (250) | **100% (PASS)**; 87.2889%; 696; 3, 646 (646) |
| NQ 1h π (`Vol percentile`) | **100% (PASS)**; 91.1643%; 1,051; 14, 394 | **100% (PASS)**; 83.0013%; 1,009; 25, 768 |
| ES 5m `vState` (all 16,786 bars) | **100% (PASS)**; 97.8774%; 5,501; 19, 262 (246) | **100% (PASS)**; 92.1893%; 5,989; 40, 996 (996) |
| ES 5m π | **100% (PASS)**; 74.0989%; 6,020; 325, 250 | **100% (PASS)**; 65.4567%; 6,131; 211, 542 |

The probe (`tests/fixtures/s9_probe.pine`) run through the harness with `--signals "vState,pi"` gives exactly these agreement and convergence numbers (2026-12-06, after the rulings). So a Pine that reproduces them is **correct**; under the strict reading (and the episode reading) every row would FAIL, which R-31 makes a reported number, not a gate. `start_point_report` prints the same fields per signal (`agreement_last_tail`, `pass_gate`, `bars_to_converge`, `pass_strict`, `episodes`, `longest_episode`, `pass_episode_reading`, `agreement_all_pct`; `disagreements_in_run_warmup` for `vState`), the π fields under `pi` (numbers equal within 1e-9·max(1, |a|, |b|), the harness's default `--tol`).

What the gate means in practice: the Pine is compared with **this reference** (ARCH semantics). The research-code agreement numbers are recorded below for `STEP_LOG.md`; do not try to make the Pine reproduce E4's per-bar table (that would break ARCH F-17).

Not referenced (no numeric output to compare): M11 (OPTIONAL-OFF), M15 `fxReg` (registry plumbing), and the text of `regimeLbl` (its trend part is M08's ER20 state, S5; plots cannot carry text). `qReg` (F-43) is referenced.

## 2. What S9 must add to the Pine (the semantics the reference implements)

### 2.1 The formulas, in script order (`tests/fixtures/s9_probe.pine` is a complete working twin)

```pine
// M02 inputs (S3): tr = ta.tr(true); A = atr14 = ta.atr(14); dataOK = OHLC/time valid and A > 0 (ARCH E0)
// slot index (S6): home zone America/New_York (CME/FX/equity) or Etc/UTC (crypto); 30-minute slots below 1h,
// 60-minute on 1h, none above 1h. One OCCURRENCE = the run of chart bars with the same (home-zone date, slot).
// No session template (hasTemplate false: the S6 template map, ARCH §20.2 R-28/R-30): slotIdx = na, so pi = pctRaw, no TR or volume slot
// tables, RVOL and THIN na (readouts hidden). Crypto keeps its UTC template.
int slotIdx = tfSec <= 3600 and hasTemplate ? math.floor((hour(time, HZ) * 60 + minute(time, HZ)) / (tfSec == 3600 ? 60 : 30)) : na
int occKey  = (year(time, HZ) * 10000 + month(time, HZ) * 100 + dayofmonth(time, HZ)) * 100 + slotIdx

// §10: the slot tables, DECLARED BEFORE the ratio series (ARCH E-6). Flat rings, 48 slots x 20 sessions.
var array<float> trRing = array.new<float>(48 * 20, na)      // + head and count per slot; same for volume
// global reads = the table as of t-1 (nothing has been written on this bar yet)
slotN      = count of slot slotIdx (0..20)
slotM      = array.avg of its slotN stored means (na if 0)
volSlotN   = count of the volume ring; volSlotMed = array.median of it
dsRatio    = slotN >= 5 and slotM > 0 ? tr / slotM : 1.0      // F-17; the one tested imputation (ARCH §7.5)
dsX        = ta.rma(dsRatio, 14)
pctDs      = ta.percentrank(dsX, 500)                          // plus the na gate of 2.3 item 2
pctRaw     = ta.percentrank(A, 500)                            // on every TF
pi         = not na(slotIdx) ? pctDs : pctRaw                   // pctDs on <= 1h with a template (R-28)
volSlotMin = min of min(slotN, 5) over the last 500 ENGINE bars  // the N0 counter "volatility slots k/5 sessions"
             // (ARCH §6.3, §20.2 R-32). One cheap form: in the engine block, lastSeen[int(min(slotN, 5))] := ++engN
             // (var int array of 6); globally, volSlotMin = the smallest v with lastSeen[v] > 0 and
             // engN - lastSeen[v] < 500 (held on a non-engine bar, na before the first one). The probe uses it.
             // The pre-R-32 form ta.lowest(math.min(slotN, 5), 500) counts chart bars; it equals this from bar 499
             // on every data-lab file (the only non-engine bars after bar 12 are at the start of the BTC files)
volWarm    = latched: true from the first bar with pi not na and volSlotMin >= 5 (no template or > 1h: pi not na)
psi        = ta.percentrank(close > 0 and A > 0 ? A / close : na, 500)   // F-19, NOT deseasonalised
terc       = psi < 33.33 ? 0 : psi < 66.67 ? 1 : 2             // na while psi is na
gAge       = bars since terc last changed (0 on its first valid bar and on a change bar; na while terc is na)
qReg       = gAge >= ceil(H / 6) ? 1.0 : 0.8                   // F-43; H = 60 on 5m/1h, 20 on 15-30m (Auto)
shock      = A[1] > 0 ? tr >= 3 * A[1] : na                     // F-20; na while A[1] is na (bars 0..13) or <= 0 (MATH §0.3;
                                                               // a flat feed, BTC 2012 bars 14-15, would flag TR >= 0)
wFeed      = syminfo.type == "futures" ? 1.0 : syminfo.volumetype == "tick" or syminfo.type == "forex" ? 0.4 :
             syminfo.type == "index" or syminfo.type == "economic" or syminfo.type == "fundamental" ? 0.0 : 0.6
             // MATH F-22 (E10 R10): no "cfd" test (not a v6 syminfo.type value); every other type 0.6
wV         = bar_index < 99 or na(volume) ? 0 :                 // ARCH §20.2 R-34: INSUFFICIENT until both windows
             noVol or constV ? 0 : wFeed * (zeroShare100 > 0.10 ? 0.5 : 1)   // are full, and on an na-volume bar
                                                               // F-22 / E10 G1 sketch
             noVol = math.sum(nz(volume), 50) == 0; constV = ta.stdev(nz(volume), 100) == 0 or 20 identical
             consecutive volumes (same := volume == volume[1] ? same + 1 : 0; same >= 19);
             zeroShare100 = math.sum(nz(volume) == 0 ? 1 : 0, 100) / 100
rvol       = volSlotN >= 10 and volSlotMed > 0 ? volume / volSlotMed : na;  thinFlag = rvol <= 0.3 (na while rvol na)
             // the volume ring stores each session's MEAN VOLUME PER BAR in the slot (ARCH §20.2 R-33)

// §13 engine, `if barstate.isconfirmed and dataOK` (E0); the reads above are NOT inside it:
//  Hys-B step (F-18) on piIn = volWarm ? pi : na; pi na -> state and dwell hold:
//    undefined: C if pi <= 15, E if pi >= 85, else N; dwell = 0
//    dwell < 10: dwell += 1 (no transition evaluated)          -> minimum completed run 11 bars
//    N: pi <= 15 -> C; pi >= 85 -> E.  C: pi >= 85 -> E; pi > 35 -> N.  E: pi <= 15 -> C; pi < 65 -> N
//    a change sets dwell = 0, else dwell += 1.  Hys-A (20/30, 80/70, dwell 5) is an input.
//  lastShock := bar_index on a shock bar; shockAge = bar_index - lastShock (na before the first engine shock)
//  E8 table write (eager commit): if na(runKey) or occKey != runKey, push the open occurrence's mean TR (sum/count
//    over its engine bars) onto its slot's ring (oldest dropped at 20) and the mean volume per bar onto the volume
//    ring, then open the new occurrence; add tr and volume of this bar to the open sums.
vState = volWarm ? hysState : -1          // codes -1 WARMUP, 0 COMPRESSED, 1 NORMAL, 2 EXPANDED (e4lib 0/1/2)
```

### 2.2 Required transient parity plots (11 plot counts; ARCH §16.2 allows ≤ 31 transient; S20 removes them)

Use constant colours and list them in `STEP_LOG.md`. Titles carry `[L2]` for the L-TAG lint (ARCH §7.3 item 6); none contains `%`. If your titles differ, change only the left side of each `--map`. Bar numbers are 0-based `bar_index` of the run.

| Pine title (exact) | Column | Unit / type | na rule and warm-up | Compare |
|---|---|---|---|---|
| `pctDs [L2]` | `pctDs` | percent 0-100 | na on bars 0-512 (and while any of the last 501 dsX values is na); na above 1h and with no template (R-28) | tol, from bar 513 |
| `pctRaw [L2]` | `pctRaw` | percent 0-100 | na on bars 0-512 | tol, from bar 513 |
| `dsX [L2]` | `dsX` | ratio (≈ 1) | na on bars 0-12; na above 1h | tol, from bar 0 |
| `slotN [L2]` | `slotN` | count 0-20 (as of t−1) | na above 1h (no slots) | exact |
| `vState [L2]` | `vState` | −1 / 0 / 1 / 2 | never na; −1 until the warm bar | exact |
| `terc [L2]` | `terc` | 0 / 1 / 2 | na on bars 0-512 (BTC 2012: 0-514, A = 0 on bars 13-14) | exact, from bar 513 |
| `qReg [L2]` | `qReg` | 0.8 / 1.0 | never na (0.8 while terc is na) | exact |
| `shockAge [L2]` | `shockAge` | bars | na before the first engine shock bar (no shock while A[1] ≤ 0); 0 on a shock bar | exact |
| `wV [L2]` | `wV` | weight 0 / 0.3 / 0.4 / 0.5 / 0.6 / 1.0 | never na; 0 on bars 0-98 and on an na-volume bar (R-34) | exact |
| `rvol [L2]` | `rvol` | ratio | na while the slot's volume ring has < 10 sessions or median ≤ 0; na above 1h and with no template (R-28) | tol |
| `thinFlag [L2]` | `thinFlag` | 1 / 0 | na exactly where `rvol` is na | exact |

If the permanent data-window plot `Vol percentile [L2]` (ARCH §13.6 row 16) exists at S9, also map `--map "Vol percentile [L2]=pi"` (tol, from bar 513): parity with this reference is strict; only its milestone T5 start-point test is gated on the tail (R-31, section 1.1).

Optional triage plots (add one while chasing a mismatch, then remove it): `hysState`, `hysDwell`, `hysRaw`, `volWarm`, `volWarmNow`, `volSlotMin` (from bar 499; the engine-bar form matches from bar 0), `slotM`, `dsRatio`, `psi` (from 513), `gAge`, `shock`, `shockWin`, `wFeed`, `volSlotN`, `volSlotMed`, `regimeChg`, `slotIdx`, `dataOK`. The reference has every one of them under that column name.

### 2.3 Harness facts the writer must know (found by running the probe)

1. **`occKey != runKey` is false while `runKey` is na.** The docs (TYPE "`na` values": every comparison, `!=` included, is false when an operand is na) and PineTS agree. The first probe wrote `if occKey != runKey` and the table never filled (`slotM` na on every bar, π = 100 everywhere). Write `if na(runKey) or occKey != runKey`.
2. **The percentile na rule.** The docs (and MATH F-16 "valid from bar 513") give na whenever the current value or any of the 500 previous values is na; TradingView's `ta.percentrank` does this itself. PineTS 0.13.1 returns numbers from bar 500 and counts an na as "not ≤". Gate each of the three percentiles on a run of > 500 non-na values. On TradingView the gate does nothing:
   `var int runAc = 0`, `runAc := na(ac) ? 0 : runAc + 1`, `psi = runAc > 500 ? ta.percentrank(ac, 500) : na` (the `ta.percentrank` call stays unconditional; compute it first, then gate). A plain `bar_index >= 513` gate is not enough: on BTC 2012, A = 0 on bars 13-14, so A/C is na there and psi starts at bar 515 (the probe with `bar_index >= 513` had 2 na mismatches in `psi`, `terc` and `gAge`).
3. **`ta.lowest(x, 500)` is na before bar 499** (PineTS `lowest.ts`, "as on TradingView"). The reference's R-32 counter is the minimum over the engine bars so far (na on bars 0-12, before the first engine bar), and the probe's `lastSeen` form gives the same from bar 0. The sidecar still compares `volSlotMin` from bar 499, so the pre-R-32 `ta.lowest` form also passes where it equals the engine form (every data-lab file). The WARMUP decision does not depend on bars 0-498, because π is na until bar 513.
4. **PineTS stores floats rounded to 10 decimals** (Context.precision, including `ta.*` and `array.avg` results). On BTC 2012 (slot means near 0.01), `dsRatio` and `dsX` differ by up to 1.0e-8 relative on 124 of 8,000 bars. Every other column, `pctDs` and `vState` included, matches exactly. A hand-summed mean gives the same result. This is a named divergence, not a writer defect (section 4).
5. PineTS ta.* results carry the same 10-decimal rounding on NQ/ES (`atr14` max relative 1.3e-12, `dsX` 6e-11). This is far inside the tolerance.
6. Presets: `syminfo.type` is `futures` for NQ/ES/GC/…, `crypto` for BTC and `forex` for EURUSD. `syminfo.volumetype` is `base` everywhere except EURUSD (`tick`). The test `test_harness_presets` checks this against `run_pinets.mjs`.
7. Cost: the 32-plot probe runs in 4.8 s on NQ 1h (6,271 bars) and 12.2 s on ES 5m (16,786 bars), about 0.7 ms per bar, with 0 runtime warnings (5.0 s and 11.5 s after the 2026-12-06 rulings, with the 6-read `lastSeen` counter).

### 2.4 Static checks PineTS cannot make (grep or desk check)

- The slot-table `var` arrays are declared in §10 **above** the line that computes `dsRatio` (ARCH E-6). The table is written only inside the engine block (`barstate.isconfirmed and dataOK`), and the reads (`slotN`, `slotM`, `volSlotN`, `volSlotMed`) are at global scope above the write.
- Every `ta.*` / `math.sum` call is at global scope: `ta.rma` ×1, `ta.percentrank` ×3, `ta.stdev` ×1, `math.sum` ×2 (`ta.lowest` ×1 only in the pre-R-32 counter form). None sits inside the engine `if`.
- `volWarm` is latched (a `var bool`, set to true and never reset). Section 5 D7 explains why an unlatched rule fails on NQ. Its window counts engine bars (R-32): the counter's state is updated only inside the engine block.
- `wV` is 0 while `bar_index < 99` and on a bar whose `volume` is na; the windows read `nz(volume)` (R-34).
- Hys-B 15/35/85/65/10 is the default and Hys-A is an input. The dwell test is `dwell < 10` before any transition.
- The plot titles pass L-TAG and L-PCT. The plot count stays within the 31 transient limit, and every colour is constant.

## 3. Commands

Run from the repository root. `out/` directories are git-ignored.

```bash
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref; P5=apex/APEX_TESTS/phase5; D=apex/validation/data

# 1. references (0.2-0.4 s per compute; --agreement / --start-points add a few seconds)
$PY $R/ref_s9_vol.py --data NQ_1h  --tf 60 --symbol NQ  --agreement --start-points 250,1000   # -> ref_s9_vol_NQ_1h        (= G4 NQ run)
$PY $R/ref_s9_vol.py --data ES_5m  --tf 5  --symbol ES  --bars 8000 --agreement               # -> ref_s9_vol_ES_5m_b8000  (= G4 ES run)
$PY $R/ref_s9_vol.py --data ES_5m  --tf 5  --symbol ES  --agreement --start-points 250,1000   # -> ref_s9_vol_ES_5m        (all 16,786 bars)
$PY $R/ref_s9_vol.py --data BTC_1h --tf 60 --symbol BTC --bars 8000 --agreement               # -> ref_s9_vol_BTC_1h_b8000 (= G4 BTC run, 2012)

# 2. PineTS runs. The G4 runs are reused ($P5/out/S9_NQ60.json, S9_ES5.json, S9_BTC60.json). One extra run covers
#    all of ES 5m (the warm bar is 1892, so the 8,000-bar G4 run has 6,108 warm bars):
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/ES_5m.csv.gz --tf 5 --symbol ES \
     --out $P5/out/S9_ES5_full.json

# 3. parity. Without --warmup, compare_pinets reads the sidecar's per-column map:
#    513 for pctDs/pctRaw/pi/psi/terc, 499 for volSlotMin, 0 otherwise. Exit 0 MATCH, 1 mismatch, 2 cannot compare.
MAP=(--map "pctDs [L2]=pctDs" --map "pctRaw [L2]=pctRaw" --map "dsX [L2]=dsX" --map "slotN [L2]=slotN"
     --map "vState [L2]=vState" --map "terc [L2]=terc" --map "qReg [L2]=qReg" --map "shockAge [L2]=shockAge"
     --map "wV [L2]=wV" --map "rvol [L2]=rvol" --map "thinFlag [L2]=thinFlag"
     --exact slotN,vState,terc,qReg,shockAge,wV,thinFlag)
$PY $R/compare_pinets.py --pinets $P5/out/S9_NQ60.json     --ref $R/out/ref_s9_vol_NQ_1h.csv.gz       "${MAP[@]}" --report $P5/out/S9_parity_NQ60.md
$PY $R/compare_pinets.py --pinets $P5/out/S9_ES5.json      --ref $R/out/ref_s9_vol_ES_5m_b8000.csv.gz "${MAP[@]}" --report $P5/out/S9_parity_ES5.md
$PY $R/compare_pinets.py --pinets $P5/out/S9_ES5_full.json --ref $R/out/ref_s9_vol_ES_5m.csv.gz       "${MAP[@]}" --report $P5/out/S9_parity_ES5_full.md
# BTC 2012 (the G4 run): every column except dsX at 1e-9; dsX at 2e-8 (the named Context.precision divergence, 2.3 item 4)
$PY $R/compare_pinets.py --pinets $P5/out/S9_BTC60.json --ref $R/out/ref_s9_vol_BTC_1h_b8000.csv.gz \
     --map "pctDs [L2]=pctDs" --map "pctRaw [L2]=pctRaw" --map "slotN [L2]=slotN" --map "vState [L2]=vState" \
     --map "terc [L2]=terc" --map "qReg [L2]=qReg" --map "shockAge [L2]=shockAge" --map "wV [L2]=wV" \
     --map "rvol [L2]=rvol" --map "thinFlag [L2]=thinFlag" --exact slotN,vState,terc,qReg,shockAge,wV,thinFlag \
     --report $P5/out/S9_parity_BTC60.md
$PY $R/compare_pinets.py --pinets $P5/out/S9_BTC60.json --ref $R/out/ref_s9_vol_BTC_1h_b8000.csv.gz \
     --map "dsX [L2]=dsX" --tol-rel 2e-8 --report $P5/out/S9_parity_BTC60_dsX.md

# 4. milestone T5 (R-31: vState and Vol percentile gated on the tail agreement only; numbers in section 1.1)
node apex/validation/pine/repaint_test.mjs --script apex/APEX_ULTIMATE.pine --data $D/NQ_1h.csv.gz --tf 60 --symbol NQ \
     --mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within 120 \
     --signals "vState [L2],Vol percentile [L2]" --out $P5/out/S9_T5_NQ60.json     # same for ES_5m --tf 5 --symbol ES

# 5. the Hys-B bullet in its direct form: e4lib.classify on the Pine's own pi equals its vState after warm-up
#    (exit 0 = 0 mismatches, 1 = mismatches, 2 = cannot check). On > 1h charts pass --pi-title "pctRaw [L2]".
$PY $R/ref_s9_vol.py classify-check --pinets $P5/out/S9_NQ60.json     --report $P5/out/S9_classify_NQ60.md
$PY $R/ref_s9_vol.py classify-check --pinets $P5/out/S9_ES5_full.json --report $P5/out/S9_classify_ES5_full.md

# 6. self-tests (39 tests, about 17 s including three PineTS probe runs)
$PY $R/tests/test_ref_s9_vol.py -v
```

Triage: `--params '{"table_from": "all"}'` (E4's fill from bar 0), `'{"deseason": "bars"}'` (E4's per-bar table; triage only), `'{"warm_window": 514}'` (MATH B2, withdrawn by R-32), `'{"warm_rule": "current"}'`, `'{"warm_bars": "chart"}'` (the pre-R-32 chart-bar window), `'{"wv_rule": "windows"}'` (the pre-R-34 wV: no bar-99 or na-volume rule), `'{"hys": "A"}'`, `'{"hys_input": "raw"}'`, `'{"compare": "tv9"}'` (nine-digit operator rounding), `'{"occurrence": "index"}'`. The sidecar records the parameters, so a triage output cannot be confused with the default.

## 4. Tolerances (from the card) and expected results

- **Float columns** (`tr`, `atr14`, `slotM`, `dsRatio`, `dsX`, `pctDs`, `pctRaw`, `pi`, `psi`, `volSlotMed`, `rvol`): |x_P − x_R| ≤ 1e-9·max(1, |x_R|) (the card's "relative error ≤ 1e-9"; VALIDATION_PLAN §1.2). The floor of 1 absorbs PineTS's 10-decimal rounding.
- **Exact columns** (states, counters, flags, weights): `dataOK`, `slotIdx`, `slotN`, `volSlotMin`, `volWarmNow`, `volWarm`, `hysState`, `hysDwell`, `hysRaw`, `vState`, `regimeChg`, `terc`, `gAge`, `qReg`, `shock`, `shockAge`, `shockWin`, `wFeed`, `wV`, `volSlotN`, `thinFlag`.
- **Warm-up** (sidecar `warmup` map): `pctDs`, `pctRaw`, `pi`, `psi`, `terc` from bar 513; `volSlotMin` from bar 499; every other column from bar 0, so the na pattern is compared too.
- **Expected:** MATCH on NQ 1h, ES 5m (8,000 bars and all bars) and on later start points. BTC 2012 should MATCH with every column except `dsRatio`/`dsX`, which match at 2e-8. `classify-check` should report 0 mismatches. The probe meets every one of these (section 6). Milestone T5 on `vState` and `Vol percentile`: tail agreement 100% (the R-31 gate, PASS) and the `bars_to_converge` values of section 1.1, which are reported (the strict reading would FAIL by design).
- A value mismatch in `slotN` points to the table: the read/write order (E-6), the occurrence key, the `na(runKey)` trap, or the dataOK gate. A mismatch in `vState` with matching `pctDs` points to the machine or the latch. A mismatch in `pctDs` with matching `slotN` points to the percentile na gate.

## 5. Known differences (each one is named, so it can be triaged)

| # | Difference | Where | Size on the recorded data | Resolution |
|---|---|---|---|---|
| D1 | **E4 `tod_deseason_atr` stores one entry per BAR** (the last 20 same-slot bars, ≥ 5 bars, earlier bars of the current session included). F-17/ARCH store **one mean per SESSION** (last 20 sessions, ≥ 5, current session excluded) | 5m (6 bars per 30-minute slot); identical on 1h | ES 5m: `dsX` differs on every bar, `pctDs` on 15,798 / 16,273, so `vState` vs `classify`(E4's own pct) differs on 3,406 / 14,894 warm bars (22.9%). With `--params '{"table_from":"all","deseason":"bars"}'` the reference reproduces E4 exactly (0 / 16,773 and 0 / 16,273), which shows the slot, time zone and ring mechanics are right | ARCH wins; the S9 bullet "pct_ds matches tod_deseason_atr" cannot hold on 5m and is replaced by parity with this reference |
| D2 | **E4 fills its table from bar 0**; ARCH writes it in E8, which runs only on dataOK bars (bar ≥ 13). The first session's slots of bars 0-12 are missing or shorter | all TFs, start of the run only | NQ 1h: `dsX` differs on 583 bars (last 697), `pctDs` on 290 / 5,758 (last 965); `vState` vs `classify`(E4 pct) 4 / 5,644 (last bar 795). GC 1h 25 / 460 (last 846). BTC 2012 1 / 7,366. With `table_from: all`: 0 mismatches on NQ, GC and BTC | ARCH wins (RT_pine P-20: dataOK holds no warm-up, so the table starts at bar 13) |
| D3 | **E1's tercile** = pandas `rolling(500).rank(pct=True)` (current bar included, average ties) on an ewm ATR seeded at bar 0, cut at 1/3 and 2/3. F-19 = `ta.percentrank(A/C, 500)` (previous 500, `<=`), Pine ATR, cut at 33.33/66.67 | at the cuts only | NQ 5 / 5,758 (99.913%), ES 41 / 16,273 (99.748%), ES 8,000 18 / 7,487, BTC 2012 18 / 7,485, GC 1 / 574. Every mismatch remains when E1's rank is applied to Pine's ATR (`mismatches_rank_rule_only` = all). E1's ATR equals Pine's from bar 513 (max rel 0) | ARCH/FORECAST §3.1 win |
| D4 | **E10's RVOL baseline** is the exact HH:MM slot; ARCH uses the 30/60-minute slot of the TR table (§6.4) and stores each session's **mean volume per bar** in that slot (a sum per slot would make RVOL ≈ 1/6 on 5m and flag almost every bar THIN) | M10 | NQ median RVOL 0.998, THIN 6.55%; ES 0.958, THIN 3.12% | adopted by ARCH §20.2 **R-33** (MATH F-22, REGISTRY VLM-02/04); no code change |
| D5 | E10 G1's original table tested `"cfd"` → 0.4 and sent `economic`/`fundamental` to 0.6; MATH F-22 (E10 R10 correction, 2026-12-05) has no `"cfd"` test (a CFD with tick volume is caught by `volumetype`) and sends `economic`/`fundamental` to 0 | M10 | not on the data-lab symbols (futures, crypto, forex presets) | F-22 implemented (fixed by the verifier, 2026-12-06) |
| D6 | **Three readings of the WARMUP rule.** ARCH §6.3 (default here; fixed by **R-32**): every one of the last 500 **engine** bars read a slot with ≥ 5 sessions, latched. MATH B2/EX-24 "slots warm + 514" (withdrawn by R-32): `warm_window 514`. "Current counts": every slot used in the window has ≥ 5 now (`warm_rule current`). The pre-R-32 chart-bar window (`warm_bars chart`) gives the same warm bars on every data-lab file | WARMUP only | warm bar NQ **627** / 641 / 513; ES 5m **1892** / 1906 / 1393; BTC 2012 634 / 648 / 513; GC 627 / 641 / 513 | R-32 reading is the default; the others are `--params` triage |
| D7 | **The latch.** ARCH "stays WARMUP until …" and "WARMUP → {C, N, E}" give a latched flag (`volWarm`); `volWarmNow` is the per-bar condition | rarely traded slots | NQ: one bar at 2026-03-18 17:00 ET (bar 5816, slot 17, inside the CME daily halt, the slot's first-ever bar) imputes a ratio, so an **unlatched** rule would show WARMUP on 455 bars (5816-6270) under every reading. ES 5m: 0 | latch is required (2.4) |
| D8 | **Machine input.** ARCH/REGISTRY VOL-01/03: π is INSUFFICIENT until warm, so the machine starts at the warm bar (`hysState`). E4/E14 P4 feed it from bar 513 (`hysRaw` = `e4lib.classify(pi)`) | the first ~25 bars after warm | `hysState` vs `hysRaw` after warm: NQ 3 bars (last 637), GC 6 (last 637), ES 0, BTC 0 | ARCH wins; both columns are exported |
| D9 | PineTS divergences: percentile na rule (2.3 item 2), `ta.lowest` na before bar 499 (item 3), Context.precision (item 4) | harness | see section 6 | gates as in sections 2.3 and 3 |
| D10 | Choices made here: `slotM ≤ 0` → ratio 1.0 (BTC 2012: 86 bars, zero-range slots); the occurrence key is (home-zone date, slot), and the alternative "new run when `slotIdx` changes" (`occurrence: index`) is identical on every recorded dataset (0 back-to-back occurrences of one slot); `gAge` restarts at 0 after an na; `shockWin` = 0 before the first shock; `thinFlag` na while `rvol` is na; H = ARCH §17.3 Auto | — | — | the first four are ruled by **R-32** as implemented here; the rest stated in the module docstring |
| D11 | (verifier, 2026-12-06; **ruled 2026-12-06**: (a) by R-28, (b) and (c) by R-34) **Edges not on any data-lab preset:** (a) a ≤ 1h chart with no session template (e.g. a non-CME future once S6 applies ARCH §17.5's prefix rule, or a `spot`/`commodity` type): `ref_s6_sessions.slot_index` is na, so this reference falls back to π = `pctRaw` with no slot tables, while REGISTRY SES-01 says "unknown template → slot from UTC" and ARCH §6.3 says π = pct_ds on every ≤ 1h chart; the probe uses America/New_York for every non-crypto type. Follow whatever S6 shipped for the slot index and record it. Since the S6 verifier set `template_for(cme_requires_prefix=True)` (working tree 2026-12-06), this reference given neither `--symbol` nor a preset data id lands here (generic futures, empty prefix), and so does a PineTS run with `--symbol-info` but no `--symbol`; a PineTS run with neither uses the NQ preset (`run_pinets.mjs` `loadSymbolInfo`), which has a template (corrected 2026-12-06): always pass `--symbol`. (b) wV before its windows fill: `math.sum(·, 50)` / `ta.stdev(·, 100)` are na before bars 49 / 99, so the pre-R-34 reading gave wV = wFeed there (REGISTRY VLM-01 listed warm-up "bar 100" but no value). (c) a bar with `volume` na kept wV under the pre-R-34 reading (REGISTRY VLM-01 "volume na → wV 0" was read as an all-na feed, which gives wV 0 from bar 49 through `nz`) | M09/M10 | (a) 0 bars on NQ, ES, GC, BTC (every preset has a template); (b) 99 bars per run (bars 0-98); (c) 0 bars (no na volume on the runs) | (a) R-28: this reference's fallback governs (no code change; `test_no_template_at_or_below_one_hour`); (b), (c) R-34: wV = 0 on bars 0-98 and on an na-volume bar (default `wv_rule` "r34"; the old reading is `"windows"`) |


### Design rulings that fix the governing setting (ARCH §20.2, 2026-12-06)

| Ruling | Governing setting |
|---|---|
| **R-31** milestone T5 | `vState` and `Vol percentile` are declared history-dependent. They are gated on tail agreement ≥ 98% over the last 1,000 bars, with `bars_to_converge` and episodes reported (section 1.1's strict FAIL is by design and is no longer a gate). The target plots keep the 2·H rule on their unattributed disagreements (ARCH §20.2 R-67, R-68; VALIDATION_PLAN DEV-50) |
| **R-32** pct_ds bullet | parity with this reference (1e-9·max(1, abs(x))) governs. The E4 `tod_deseason_atr` agreement is reported (D1, D2). The defaults stand: the ARCH warm rule (`warm_rule` "used", over the last 500 engine bars: `warm_bars` "engine") with the latch (D6, D7), `table_from` 13, machine input masked (D8), and the D10 choices. The B2 "+ 514" reading is withdrawn from MATH |
| **R-33** RVOL storage | the per-session mean volume per bar (D4) is adopted into MATH F-22 and REGISTRY VLM-02/04 |
| **R-34** wV | wV = 0 until bar 99 and on an na-volume bar; the windows use nz(volume) |
| **R-28** no template (D11) | `slotIdx` na → π = `pctRaw`, no slot tables, RVOL and THIN na (this reference's fallback governs) |

Code follow-up (**applied 2026-12-06**, the S9 reference maintainer): `ref_s9_vol.py` wV = 0 before bar 99 and on an na-volume bar (`volume_trust(rule="r34")`, the default; `"windows"` keeps the old reading), and the WARMUP window over the last 500 **engine** bars (`used_slot_min(engine=...)`, `warm_bars` "engine"; `"chart"` keeps the old reading). R-28 and R-33 needed no code change (a unit test now covers R-28). `start_point_report` reports `vState` and π with the R-31 `pass_gate`. The probe `tests/fixtures/s9_probe.pine` follows R-32 and R-34. Every output column except `wV` (bars 0-98) and `volSlotMin` (na before the first engine bar: bars 0-12, BTC 2012 bars 0-14) is unchanged on every recorded run (checked column by column against `{"warm_bars": "chart", "wv_rule": "windows"}` on all five runs; section 6).

## 6. Recorded runs (2026-12-05; PineTS 0.13.1; refcommon.py 6ffb6412…, ref_s6_sessions.py b61adf31…, compare_pinets.py 827722ea…, probe b5555dbb… (a8241404… after the verifier's 2026-12-06 F-22 and shock fix; re-run: tests 36/36, BTC probe still differs only in dsRatio/dsX), e4lib.py 32c6f153…, e1_run.py 749c3cbd…)

**Rulings 2026-12-06 re-run** (R-28, R-31, R-32, R-33, R-34; git HEAD a9f695a + this change): `ref_s9_vol.py` eaed7f72…, `tests/test_ref_s9_vol.py` 7b88425b…, probe fd7f9431…, `refcommon.py` 6ffb6412…, `ref_s6_sessions.py` 81b5dad8… (the S6 rulings follow-ups; `slot_index`, `template_for` and `local_fields` unchanged), `compare_pinets.py` 827722ea…, e4lib.py 32c6f153…, e1_run.py 749c3cbd…; PineTS 0.13.1. Tests 39/39 (about 17 s). Every number in this section was re-run: only the `wV` row of the key statistics changed (R-34), the start-point table gained the π rows (R-31), and every other statistic, agreement count and probe verdict is identical to the 2026-12-05 record.

### Inputs

| Dataset | Rows | First bar (UTC) | Last bar (UTC) | SHA-256 |
|---|---|---|---|---|
| `NQ_1h.csv.gz` | 6,271 | 2025-03-21T17:00 | 2026-04-15T22:00 | `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74` |
| `ES_5m.csv.gz` | 16,786 (8,000 for `_b8000`) | 2026-01-20T15:55 | 2026-04-15T23:25 (b8000: 2026-03-02T19:30) | `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c` |
| `BTC_1h.csv.gz` `--bars 8000` | 8,000 | 2012-01-01T00:00 | 2012-11-29T07:00 | `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f` |
| `GC_1h.csv.gz` | 1,087 | 2026-01-20T14:00 | 2026-03-26T20:00 | `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce` |

### Outputs (git-ignored, in `out/`; 34 columns each + `.meta.json` + `.summary.json`)

`ref_s9_vol_NQ_1h`, `ref_s9_vol_ES_5m`, `ref_s9_vol_ES_5m_b8000`, `ref_s9_vol_BTC_1h_b8000`, `ref_s9_vol_GC_1h`.

Output SHA-256 after the 2026-12-06 rulings (`.meta.json` `output.sha256`): NQ 1h `01305e6fd1436a94c6e428de10bfee548b57e4a63858938fa1d904ed121a4138`; ES 5m (all) `5e6c62fdbb068493fb2cf1883397160ed446e7b74cdb309177d46841deebaaf3`; ES 5m (8,000) `637f32d9038f28c40c9e9c86d0a337cb1d8e396116bcbb9f8537c251b6c3c49a`; BTC 1h 2012 (8,000) `6fe1edc83dc2f3698c4279136afe6fb64c4db69ccc2050930822fc75bc29e143`; GC 1h `6b1582cacaf131bcf02f139d82002c904ae68fa4798425552f887bae3967d9bd`.

### Key statistics (reference, default parameters)

| | NQ 1h | ES 5m (all) | ES 5m (8,000) | BTC 1h 2012 (8,000) | GC 1h |
|---|---|---|---|---|---|
| template / slots / H | CME / 60 m / 60 | CME / 30 m / 60 | CME / 30 m / 60 | CRYPTO (UTC) / 60 m / 60 | CME / 60 m / 60 |
| distinct slots used | 24 | 46 (halt slots 34-35 empty) | 46 | 24 | 23 |
| first dataOK / pctDs / psi / rvol bar | 13 / 513 / 513 / 243 | 13 / 513 / 513 / 2773 | 13 / 513 / 513 / 2773 | 15 (A = 0 on 13-14) / 513 / 515 / 255 | 13 / 513 / 513 / 243 |
| warm bar (ARCH / B2 514 / current) | **627** / 641 / 513 | **1892** / 1906 / 1393 | 1892 / 1906 / 1393 | 634 / 648 / 513 | 627 / 641 / 513 |
| ratio imputed (cold slot) bars; last | 129; 5816 | 1,393; 1392 | 1,393; 1392 | 135 (+86 zero-mean); 134 | 128; 127 |
| vState after warm: switches / 1000 bars | 20.73 | 18.87 | 13.26 | 29.87 | 17.39 |
| share C / N / E | .256 / .474 / .271 | .292 / .445 / .263 | .271 / .434 / .295 | .260 / .483 / .256 | .026 / .307 / .667 |
| completed runs: min / median / mean | 11 / 29 / 47.6 | 11 / 31 / 53.1 | 11 / 57 / 75.2 | 11 / 23 / 33.4 | 12 / 36 / 61.6 |
| dsX median (p05-p95) | 0.968 (0.58-1.83) | 1.000 (0.52-1.95) | 1.000 (0.59-1.98) | 1.000 (0.36-3.70) | 0.971 (0.47-2.44) |
| terc share 0 / 1 / 2 | .380 / .320 / .300 | .358 / .306 / .336 | .353 / .312 / .335 | .367 / .330 / .304 | .401 / .233 / .366 |
| qReg = 1 share (from 513) | .487 | .726 | .740 | .468 | .634 |
| shocks (per 1000 bars); first | 177 (28.2); 65 | 184 (11.0); 253 | 83 (10.4); 253 | 732 (91.5); 22 (A[1] = 0 on bars 14-15: no shock, MATH §0.3) | 19 (17.5); 121 |
| wV values (bars); R-34: 0 on bars 0-98 | 0: 99; 1.0: 6,172 | 0: 99; 1.0: 16,687 | 0: 99; 1.0: 7,901 | 0: 136; 0.3: 6,859; 0.6: 1,005 (3,149 zero-volume bars; before R-34: 0.6: 1,102; 0.3: 6,859; 0: 39) | 0: 99; 1.0: 988 |
| RVOL median; THIN share | 0.998; 6.55% | 0.958; 3.12% | 0.912; 2.79% | 0.990; 35.0% | 0.996; 2.13% |
| table commits (TR = volume); same-slot back-to-back | 6,257; 0 | 2,795; 0 | 1,331; 0 | 7,984; 0 | 1,073; 0 |

### Agreement with the research code (same bars)

| Check | NQ 1h | ES 5m (all) | ES 5m (8,000) | BTC 2012 | GC 1h |
|---|---|---|---|---|---|
| `hysState` = `e4lib.classify`(same masked π), all bars | **0** / 6,271 | **0** / 16,786 | 0 / 8,000 | 0 / 8,000 | 0 / 1,087 |
| `hysRaw` = `e4lib.classify`(π from bar 513) | 0 / 6,271 | 0 / 16,786 | 0 / 8,000 | 0 / 8,000 | 0 / 1,087 |
| `vState` = `classify`(same π), after warm | **0** / 5,644 | **0** / 14,894 | 0 / 6,108 | 0 / 7,366 | 0 / 460 |
| `vState` = `classify`(E4's own pct_ds), after warm (D1/D2) | 4 / 5,644 (last 795) | 3,406 / 14,894 | 1,171 / 6,108 | 1 / 7,366 | 25 / 460 |
| `dsX` vs `tod_deseason_atr` (from 13) | 583 (last 697) | 16,773 (all) | 7,987 (all) | 618 (last 738) | 569 (last 683) |
| `pctDs` vs E4 `pct_rank` (from 513) | 290 / 5,758 (last 965) | 15,798 / 16,273 | 7,229 / 7,487 | 369 / 7,487 (last 1026) | 259 / 574 (last 933) |
| same, `table_from: all` | 0 / 0 | 16,773 / 15,797 (D1) | 7,987 / 7,228 | 0 / 0 | 0 / 0 |
| same, E4 form (`deseason: bars`, from bar 0) | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| `terc` vs E1 | 99.913% (5 / 5,758) | 99.748% (41 / 16,273) | 99.760% (18 / 7,487) | 99.760% (18 / 7,485) | 99.826% (1 / 574) |
| `wFeed` vs MATH F-22 (E10 G1 as corrected by R10) | futures 1.0 | 1.0 | 1.0 | crypto 0.6 | 1.0 |

### Start-point prediction (milestone T5 on `vState` and π; the same file loaded from a later bar)

| Run | skip 250 | skip 1000 |
|---|---|---|
| NQ 1h `vState` | agreement over the last 1,000 bars 1.0 (R-31 gate PASS); last disagreement 5,181 bars before the end; warm bar in run 627; `bars_to_converge` 840 (> 120: strict reading FAIL, reported) | 1.0 (PASS); 4,575 bars before the end; warm 646; `bars_to_converge` 696 (reported) |
| NQ 1h π | 1.0 (PASS); 4,970 bars before the end; `bars_to_converge` 1,051 (reported) | 1.0 (PASS); 4,262 bars before the end; 1,009 (reported) |
| ES 5m `vState` | 1.0 (PASS); 11,035 bars before the end; warm 1888; `bars_to_converge` 5,501 (reported) | 1.0 (PASS); 9,797 bars before the end; warm 1888; 5,989 (reported) |
| ES 5m π | 1.0 (PASS); 10,516 bars before the end; 6,020 (reported) | 1.0 (PASS); 9,655 bars before the end; 6,131 (reported) |

Section 1.1 explains why and what is gated (R-31). The probe through `repaint_test.mjs --signals "vState,pi"` gives identical agreement and convergence numbers (re-run 2026-12-06 after the rulings).

### Probe parity (`tests/fixtures/s9_probe.pine` in PineTS vs the reference; all 32 columns; tolerances of section 4)

| Run | Verdict |
|---|---|
| NQ 1h, all 6,271 bars | **MATCH** (197,608 values) |
| NQ 1h `--skip 1000` | MATCH (165,608 values) |
| ES 5m, all 16,786 bars | **MATCH** (534,088 values) |
| ES 5m `--bars 8000` | MATCH (252,936 values) |
| BTC 1h 2012 `--bars 8000` | every column MATCH except `dsRatio` (11 values) and `dsX` (113 values), max rel 1.0e-8 (2.3 item 4); both MATCH at `--tol-rel 2e-8` |
| `classify-check` (π, vState) on NQ / ES all / ES 8,000 / BTC | 0 / 5,644; 0 / 14,894; 0 / 6,108; 0 / 7,366 |
| Rulings 2026-12-06 re-run (probe fd7f9431…, R-32 engine-bar counter and R-34 wV) | the same verdicts and value counts on all five runs (NQ `--skip 1000`: `classify-check` 0 / 4,625); `volSlotMin` now also matches from bar 0 (0 value and 0 na mismatches on every run) |

## 7. Tests

`$PY $R/tests/test_ref_s9_vol.py -v`: 39 tests, about 17 s. They fall into three groups.

1. **Hand-computed fixtures:**
   - the slot table: eager commit, the read as of t−1, the dataOK gate, the ring cap, mean and median, na slots and values, current counts, E4's per-bar form;
   - the F-17 imputation, the N0 counter over chart bars and over engine bars (R-32), and slot lengths;
   - the F-18 machine: a hand sequence, engine holds, first state and every transition at its boundary, minimum run 11, and equality with `e4lib.classify` for Hys-B and Hys-A on 6,000 random values with na;
   - the F-19 cuts, the tercile age, Q_reg and the F-20 shock clock (engine-only age);
   - the F-22 feed table, zero, constant and na volume, the zero-heavy halving, wV = 0 until bar 99 and on an na-volume bar (R-34, with the old `"windows"` reading kept) and RVOL/THIN;
   - column order and first valid bars, the > 1h path, the ≤ 1h no-template path (R-28), params validation, symbol metadata, `classify_check` (match, mismatch and cannot-check) and the harness presets.
2. **Data lab:** a 2,000-bar prefix run equals the full run's prefix; the NQ 1h and ES 5m research parity listed above; the warm bars and the latch (455 bars, bar 5816), and the R-32 engine-bar window equal to the chart-bar one on NQ; the warm-rule variants; regime statistics (wV 0 on bars 0-98); the start-point prediction with the R-31 gate on `vState` and π; and the CLI outputs and sidecar.
3. **PineTS:** the probe equals the reference on every column (NQ 1h full, ES 5m 8,000). `volSlotMin` (the R-32 engine-bar counter) matches from bar 0. BTC 2012 shows only the named `dsRatio`/`dsX` divergence. `classify-check` gives 0 mismatches on the probe.

## 8. Library API (for SUT-R)

`compute(df, tf_min, symbol, params)` returns every column in `COLUMNS`, one row per bar of a `refcommon.load` frame. `df.attrs["s9"]` holds the run constants and table diagnostics.

The building blocks are pure functions on arrays:
- `slot_minutes`, `slot_keys`, `data_ok`;
- `slot_table` (E-6 tables, mean or median) and `slot_table_bars` (E4 form, triage only);
- `ds_ratio`, `used_slot_min`, `hys_classify` (F-18 with engine mask);
- `tercile`, `tercile_age`, `q_reg`, `shock_clock`;
- `w_feed`, `volume_trust`, `rvol_from_table`, `symbol_meta`.

The reports are `summarize`, `run_stats`, `warm_variants`, `research_agreement` (imports E4/E1 only here), `start_point_report` (`vState` at the top level of each run, π under `pi`; `pass_gate` is the R-31 gate) and `classify_check` (the direct Hys-B check on a PineTS run). `used_slot_min(..., engine=mask)` is the R-32 counter (`engine=None`: the chart-bar form) and `volume_trust(..., rule="r34")` the R-34 wV (`"windows"`: the old form).

Constants: `PARAMS`, `HYS_SETS`, `WARMUP`/`COMPRESSED`/`NORMAL`/`EXPANDED` (−1/0/1/2), `EXACT_COLUMNS`, `TOL_COLUMNS` and `WARMUP_BARS`.
