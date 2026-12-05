# ref_s5_structure · usage card (BUILD_PLAN S5 parity reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s5_structure.py` (library + CLI), tests `tests/test_ref_s5_structure.py`, Pine twin `tests/fixtures/s5_probe.pine`.
- **For:**
  - the S5 step writer (BUILD_PLAN S5 "M03 Market Structure, M08 Trend, M18 Directional"; split S5a pivots + structure, S5b trend + directional);
  - the later steps whose modules consume pivots, protH/protL, s_str and the reason codes (ARCH §3.1 row 03: M04, M18, M19, M22, M25);
  - Phase 6 SUT-R (VALIDATION_PLAN §1.1).
- **Written:** 2026-12-05 by the S5 test-support agent (BUILD_PLAN process rule 6).
- **Independence:** written from these sources only:
  - ARCH §2 principle 3, §3.1 rows 03/08/18, §4.1, §4.2 (E0, E4, E8), §6.2, §7.5, §15 rule 5, §17.4;
  - MATH F-02, F-08 (AI-14 form), F-09, F-21, §0.3;
  - REGISTRY STR-01…STR-07 and TRD-01;
  - EVIDENCE_LEDGER C-16 and C-23;
  - atlas 04 (`MARKET_KNOWLEDGE_BASE/04_market_structure.md`, the corrected machine that C-16 adopts);
  - E7 §A3-A6 and §E (S2, S4-S10, S15), with `e7lib.py`; E4 `e4lib.py`;
  - `refcommon.py`, `compare_pinets.py`, `run_pinets.mjs`, and the docs mirror.

  It was never written from `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`.

## 1. What the S5 card compares, and what this reference supplies

| S5 acceptance bullet | Reference output | Check |
|---|---|---|
| "pivot events (bar, price) equal the E7 Python reference on NQ 1h and ES 5m (0 mismatches; tie cases counted)" | `pvH3 pvL3 pvH5 pvL5`: price at the confirmation bar t = i + p, na elsewhere; `pv*_formT` = time of the pivot bar i | Exact, every bar. The reference equals `e7lib.fractal_pivots` event for event (section 4, `e7check`: NQ 1,158 + 728, ES 3,205 + 2,024 events, 0 only-E7 and 0 only-ref). The tie counts are in section 6. |
| "BOS/CHoCH events by close equal the reference" | Internal machine I(3) (the E7 §E S5/S6 machine): `brkI3`, `lvlI3`, `sI3`. Swing machine S(5) (ARCH C-16 corrected machine): `brkS5`, `lvlS5`, `sStr`, `protH`, `protL` | Exact, every bar. I(3) equals `e7lib.structure` with 0 mismatches. S(5) is ARCH's machine; E7 has no exact counterpart (section 5). |
| "G5 IDENTICAL on pivot and structure-state plots" | — (harness gate) | The reference is causal: every column on a prefix equals the full run's (tests at 700 and 2,345 bars). A G5 difference on these plots is therefore a Pine problem. |
| M08 "ER20 hysteresis (enter > 70th percentile, exit < 60th, dwell 5)" | `trState` (+1 TREND / 0 TRANSITION / −1 RANGE), `trDwell`, `erPct`, `er20` | Exact from bar 0, given the `er[500]` mask of section 2 |
| Reason codes: failed break (re-close within 5), MSS (raid, then a close through within 8), EQH/EQL within 0.10·A, NR7 range box | `fb` (I(3)), `fbS5`, `mss`, `eq`, `labH5`/`labL5`, `boxTop`/`boxBot`/`boxEv` | Optional plots, exact |
| M18: A_c = s·Σ q_k s_k / Σ q_k; n_eff readout | — | **Not covered.** It needs the M13 R1-R3 structure tuples (q_k, s_k). M18's "structure state" is `sStr`. |
| "a static check shows no consumer of `sStr`, `trState` or `A_c` other than display, BALANCED abstention and the Classic table" | — | Not a parity item: a grep by the reviewer (section 2, "Static checks") |

## 2. What S5 must add to the Pine (the semantics the reference implements)

The full Pine form is `tests/fixtures/s5_probe.pine` (405 lines, 0 validator errors). It is an ARCH-written twin that matches this reference on every bar of every recorded run (section 4). The S5 writer can take its logic, but must put the engine scalars into the M03/M08 `var` state objects (ARCH §5).

### 2.1 Global scope, every bar, unconditional (ARCH §4.1, §15 rule 5)

```pine
float atr14  = ta.atr(14)
bool  dataOK = not na(open) and not na(high) and not na(low) and not na(close) and not na(time) and not na(atr14) and atr14 > 0
// MATH F-08 / AI-14: leftmost wins (strict left, non-strict right), knowable at t = i + p. NOT ta.pivothigh (section 5).
float hh3 = ta.highest(high, 3)
float ll3 = ta.lowest(low, 3)
float hh5 = ta.highest(high, 5)
float ll5 = ta.lowest(low, 5)
bool  pvH3b = high[3] > hh3[4] and high[3] >= hh3        // a swing high of order 3 at bar i = bar_index - 3
bool  pvL3b = low[3]  < ll3[4] and low[3]  <= ll3
bool  pvH5b = high[5] > hh5[6] and high[5] >= hh5
bool  pvL5b = low[5]  < ll5[6] and low[5]  <= ll5
float lo6 = ta.lowest(low, 6)                            // FIX-rule seeds of a new swing (5): pivot bar .. confirmation bar
float hi6 = ta.highest(high, 6)
// M08 ER20 (F-21). math.sum: "na values ... ignored", REF line 6722.
float erNum  = math.abs(close - close[20])
float erDen  = math.sum(math.abs(close - close[1]), 20)
float er     = na(erNum) or na(erDen) ? na : erDen > 0 ? erNum / erDen : 0.0
float erPctR = ta.percentrank(er, 500)                   // called every bar: never inside the ternary or an `if`
float erPct  = na(er[500]) ? na : erPctR                 // the docs na rule (na until bar 520); PineTS needs the mask
```

- **Pivot event.**
  - Interface fields: price `high[p]`, `formT = time[p]`, `confT = time`, and p.
  - The event is stamped at the confirmation bar. A window with na anywhere gives no pivot.
  - On the S5 datasets the twin's F-08 Pine form and the Python definition agree on every bar (`pine_form_mismatch_bars` 0).
- **The ER mask.** The docs say `ta.percentrank` is na while its window holds an na (REF line 14679). That covers bars 0-519, because ER is na on bars 0-19. PineTS 0.13.1 instead returns values from bar 500. `na(er[500])` makes both runtimes agree, and on TradingView it changes nothing.
- **Pine-reality rule.** `er[500]` is the deepest history read. It is exactly at the ≤ 500 offset limit (BUILD_PLAN "Pine reality").

### 2.2 The engine block (`if barstate.isconfirmed and dataOK`, ARCH §2 principle 3, §4.2)

The engine first runs on bar 13 (BTC: bar 15). Pivots confirmed before that are never registered. Every "within N bars" window is a `bar_index` difference. The order inside the block matters, and the twin uses this one:

1. **Machine I(3).** Test this bar's close against the references registered on *earlier* bars:
   - `up = close > refH` (strict), mirrored down; if both, skip the bar.
   - Label: first break 1; with the current state BOS 2; against it CHoCH 3. `brkI3 = dir × label`, `lvlI3` = the broken level.
   - A break consumes its reference, and a newer pivot replaces it.
2. **Machine S(5), the C-16 / atlas 04 corrected machine.** Its state is b ∈ {−1, 0, +1}.
   - **Before the test:** while b = +1, set `W_H := max(W_H, high)`; mirrored for W_L.
   - **Running extremes:** each registered R^H/R^L candidate keeps a running min low and max high since its pivot bar. Update them before the test.
   - **The break references:**
     - b = 0: R^H/R^L = the latest registered swing high/low.
     - b = +1: R^H = the **highest** registered swing high whose pivot bar is ≥ tb (the last bullish break bar); on equal prices the earliest wins. There is no R^L.
     - b = −1 is mirrored.
   - **The test:** `up = close > R^H or (b == -1 and close > P_H)`, `dn = close < R^L or (b == +1 and close < P_L)`; if both, skip the bar.
   - **Up via R^H (INIT from 0 = label 1, BOS from +1 = label 2):**
     - `P_L := min low over [bar(R^H), t]` (the FIX rule);
     - `W_H := max high over [bar(R^H), t]` (atlas 04 [R10]).
   - **Up via P_H (CHoCH from −1 = label 3):** `P_L := W_L`, `W_H := high`.
   - **Every up break:** b := +1, tb := t, and the R^H candidate list is cleared. Down breaks are mirrored.
   - **Outputs:**
     - `sStr = b`;
     - `protL = P_L` while b = +1, else na; `protH = P_H` while b = −1, else na;
     - `weakH = W_H` while b = +1; `weakL = W_L` while b = −1.
3. **Failed break (F-09).** Check this first for the pending breaks of I(3): a pending break fails at the first engine bar in (t_b, t_b + 5] with a strict re-close back through (an up break fails when `close < R`; a close exactly at R is not a failure). `fb` = 1 when an up break failed, 2 when a down break failed (bitmask, at the re-close bar). Then add this bar's break to the pending list.
4. **MSS (F-09).**
   - **Raid:** `high` > a registered, unswept swing (5) high. This removes that swing from the pool. Arm bearish with lvl = the latest registered internal (3) swing low.
   - **Fire:** at the first engine bar t in [s, s + 8] (s = the raid bar, included) with `close < lvl`, once. A new raid re-arms with the then-latest level.
   - Bullish is mirrored. `mss` = 1 bullish, 2 bearish.
5. **EQ marks (F-09, E7 S4).** At a swing (5) confirmation, compare `|x − x_prev| <= 0.10 * atr14` against the previous swing (5) of the same side. `eq` is 1 for EQH and 2 for EQL; otherwise the label is HH/LH or HL/LL (`labH5`/`labL5`: +1, 0 = EQ, −1).
6. **Register this bar's pivots (the "prev" visibility rule).** A pivot confirmed at t becomes a break reference from t + 1 (E7 §A4 / §E S5 "conf ≤ t − 1"; atlas 04 "confirmed at or before t − 1"). Seed a new swing (5) candidate's running extremes with `lo6`/`hi6`. Push it as an R^H candidate only if its pivot bar is ≥ tb.
7. **NR7 box (E7 S15).**
   - `nr7 = (high - low) <= ta.lowest(high - low, 6)[1]`, at global scope.
   - **Start:** on an NR7 bar when no box is active and bar ≥ 10, take [`ta.lowest(low, 10)`, `ta.highest(high, 10)`].
   - **Grow:** while the bar is within 7 bars of the latest NR7 bar (`bar_index - lastNR <= 7`), the box extends with each non-breaking bar; the first bar outside freezes it for good.
   - **Break:** `close > top` or `close < bot` (against the box before this bar).
   - **Expire:** at t0 + 100.
8. **M08 hysteresis (F-21; dwell as F-18).**
   - **First valid `erPct`:** set RANGE if < 30, TREND if > 70, else TRANSITION; dwell 0.
   - **While dwell < 5:** dwell += 1, and the state does not change.
   - **Otherwise:**
     - TRANSITION: > 70 → TREND, < 30 → RANGE;
     - TREND: < 30 → RANGE, < 60 → TRANSITION;
     - RANGE: > 70 → TREND, > 40 → TRANSITION.
   - A state change resets dwell to 0; otherwise dwell += 1. If `erPct` is na, hold the state.

**Why running extremes.** The FIX rule's look-back t − bar(R^H) reaches the following depths:

| Dataset | Maximum look-back (bars) | Events over 500 bars |
|---|---|---|
| NQ 1h | 232 | 0 |
| ES 5m | 401 | 0 |
| BTC 1h (full) | 4,239 | 7 |

A `low[k]` loop back to bar(R^H) breaks the ≤ 500 offset rule, so it is not allowed. The twin's per-candidate running min/max is exact. A loop also costs O(look-back) per bar.

### 2.3 Required transient parity plots (12 plot counts)

- Use constant colours and plot at global scope after the engine block, every bar. List the plots in `STEP_LOG.md`; S20 removes them (ARCH §16.2: at most 31 transient plots at any step, and every title starts with `PARITY`).
- Units: price columns are the data's own prices, with no arithmetic, so they compare exactly. Codes are integers.
- Row 0 = the run's bar 0. First-event bars are given as NQ 1h / ES 5m full.

| Pine title (exact) | Pine expression (twin) | Reference column | Unit | na rule; first non-na or non-zero bar | Compare |
|---|---|---|---|---|---|
| `PARITY S5 pvH3` | `pvH3b ? high[3] : na` | `pvH3` | price | non-na only on confirmation bars (NQ 570 of 6,271); first 9 / 6 | exact, warm-up 0 |
| `PARITY S5 pvL3` | `pvL3b ? low[3] : na` | `pvL3` | price | as pvH3; first 13 / 9 | exact |
| `PARITY S5 pvH5` | `pvH5b ? high[5] : na` | `pvH5` | price | first 11 / 14 | exact |
| `PARITY S5 pvL5` | `pvL5b ? low[5] : na` | `pvL5` | price | first 42 / 16 | exact |
| `PARITY S5 brkI3` | `brkI3` (0 when no break) | `brkI3` | int: dir × (1 first, 2 BOS, 3 CHoCH) | never na; first non-zero 37 / 17 | exact |
| `PARITY S5 lvlI3` | `lvlI3` (na when no break) | `lvlI3` | price | non-na only on break bars | exact |
| `PARITY S5 brkS5` | `brkS5` | `brkS5` | int: dir × (1 INIT, 2 BOS, 3 CHoCH) | never na; first non-zero 40 / 17 | exact |
| `PARITY S5 lvlS5` | `lvlS5` | `lvlS5` | price: R^H/R^L (INIT, BOS) or P_H/P_L (CHoCH) | non-na only on break bars | exact |
| `PARITY S5 sStr` | `b5` | `sStr` | −1 / 0 / +1 | never na; 0 until the first swing break (40 / 17) | exact |
| `PARITY S5 protH` | `b5 == -1 ? PH : na` | `protH` | price | na unless sStr = −1 | exact |
| `PARITY S5 protL` | `b5 == 1 ? PL : na` | `protL` | price | na unless sStr = +1 | exact |
| `PARITY S5 trState` | `trS` | `trState` | +1 TREND / 0 TRANSITION / −1 RANGE | na on bars 0-519 (the first valid `erPct` is bar 520) | exact, warm-up 0 (needs the `er[500]` mask) |

- S5a needs the first eleven plots and S5b needs `trState`.
- The sidecar's own `warmup` is erPct/trState/trDwell 520 and er20 20. With the mask the gate uses `--warmup 0`, so na must equal na on every bar.

### 2.4 Optional triage plots (1 plot count each; add them only while the transient total stays ≤ 31)

If S4's 11 `[L1]` plots are still present, 8 optional plots fit.

| Title | Expression (twin) | Column | Rule |
|---|---|---|---|
| `PARITY S5 sI3` | `sI3` | `sI3` | state of I(3), never na |
| `PARITY S5 fb` | `fbI3` | `fb` | failed-break bitmask of I(3) at the re-close bar |
| `PARITY S5 mss` | `mssC` | `mss` | MSS bitmask at the firing bar |
| `PARITY S5 eq` | `eqC` | `eq` | EQH 1 / EQL 2 at the swing (5) confirmation bar |
| `PARITY S5 erPct` | `erPct` | `erPct` | 0-100, multiples of 0.2; na on bars 0-519 |
| `PARITY S5 boxTop` / `boxBot` | `bxA ? bxTop : na` | `boxTop` / `boxBot` | price; na when no box is active (also on the break or expiry bar) |
| `PARITY S5 weakH` / `weakL` | `b5 == 1 ? WH : na` / `b5 == -1 ? WL : na` | `weakH` / `weakL` | price |
| `PARITY S5 trDwell` | `trDw` | `trDwell` | dwell counter; na on bars 0-519 |

Further columns are for triage and are not Pine outputs:

- `pv*_formT`: the pivot bar's time;
- `pv*_nw`: the newest-wins pivots, i.e. what `ta.pivothigh` would give;
- `refHI3`/`refLI3`/`refHS5`/`refLS5`: the references tested on the bar;
- `protH_raw`/`protL_raw`;
- the p = 5 internal and p = 3 swing variants (`brkI5`, `brkS3`, …);
- the E7 engine port (`sE3`, `sE5`, `protHE5`, `protLE5`);
- `fbS5`, `eq3`, `labH5`/`labL5`, `nr7`, `boxEv`, `er20`, `atr14`, `dataOK`;
- the alternative-tie columns `trState_e4ties` and `erPct_p10`.

`FORMULAS` in the module documents each one.

### 2.5 Static checks PineTS cannot make (grep or desk check)

1. **No `ta.pivothigh`/`ta.pivotlow`** feeds M03. A post-filter on them cannot restore a pivot their tie rule rejected (ARCH §4.1, C-23).
2. **No `low[k]`/`high[k]` loop** back to a pivot bar inside the engine. Every history read inside the block has an offset ≤ 500 (BUILD_PLAN "Pine reality").
3. **Registration order.** Pivots are registered after the break tests on their own confirmation bar. Registering first is the "same" visibility, and it fails the parity (negative control, section 4).
4. **Consumers.** No consumer of `sStr`, `trState` or `A_c` other than display, BALANCED abstention and the Classic table (S5 card). Grep every read of these names.

## 3. Commands

Run from the repository root. `out/` directories are git-ignored.

```bash
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref; P5=apex/APEX_TESTS/phase5; D=apex/validation/data
VP=apex/validation/pine

# 1. references (2-4 s each, BTC full 41 s; each writes out/<name>.csv.gz + .meta.json + .summary.json;
#    symbol and TF are inferred from the data id)
$PY $R/ref_s5_structure.py --data NQ_1h                # -> ref_s5_structure_NQ_1h           (= G4 NQ run, every bar)
$PY $R/ref_s5_structure.py --data ES_5m --bars 8000    # -> ref_s5_structure_ES_5m_b8000     (= G4 ES run, bars 0-7999)
$PY $R/ref_s5_structure.py --data ES_5m                # -> ref_s5_structure_ES_5m           (every ES bar, one run)
$PY $R/ref_s5_structure.py --data ES_5m --skip 8000    # -> ref_s5_structure_ES_5m_s8000     (optional: a restart at row 8000)
$PY $R/ref_s5_structure.py --data BTC_1h --bars 8000   # -> ref_s5_structure_BTC_1h_b8000    (= G4 BTC run)
$PY $R/ref_s5_structure.py --data BTC_1h               # -> ref_s5_structure_BTC_1h          (optional, 130,206 bars)

# 2. PineTS runs: G4 (step_gate.sh) already writes $P5/out/S5_NQ60.json (--agg session), S5_ES5.json (--bars 8000)
#    and S5_BTC60.json (--bars 8000). "Every ES bar" needs a full run as well:
node $VP/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/ES_5m.csv.gz --tf 5 --symbol ES --out $P5/out/S5_ES5_full.json

# 3. parity (the card's rule: exact on every bar). Exit 0 = MATCH, 1 = mismatch, 2 = cannot compare.
G=(pvH3 pvL3 pvH5 pvL5 brkI3 lvlI3 brkS5 lvlS5 sStr protH protL trState)   # S5a only: drop trState
O=()   # optional plots S5 added, e.g. O=(sI3 fb mss eq erPct boxTop boxBot weakH weakL trDwell)
MAP=(); for c in "${G[@]}" "${O[@]}"; do MAP+=(--map "PARITY S5 $c=$c"); done
MAP+=(--exact "$(echo ${G[*]} ${O[*]} | tr ' ' ,)" --warmup 0)
$PY $R/compare_pinets.py --pinets $P5/out/S5_NQ60.json     --ref $R/out/ref_s5_structure_NQ_1h.csv.gz        "${MAP[@]}" --report $P5/out/S5_parity_NQ60.md
$PY $R/compare_pinets.py --pinets $P5/out/S5_ES5.json      --ref $R/out/ref_s5_structure_ES_5m_b8000.csv.gz  "${MAP[@]}" --report $P5/out/S5_parity_ES5.md
$PY $R/compare_pinets.py --pinets $P5/out/S5_ES5_full.json --ref $R/out/ref_s5_structure_ES_5m.csv.gz        "${MAP[@]}" --report $P5/out/S5_parity_ES5_full.md
$PY $R/compare_pinets.py --pinets $P5/out/S5_BTC60.json    --ref $R/out/ref_s5_structure_BTC_1h_b8000.csv.gz "${MAP[@]}" --report $P5/out/S5_parity_BTC60.md

# 4. the reference against E7 (the card's "equal the E7 Python reference"): every "only_e7", "only_ref" and
#    "*mismatch*" count must be 0 (the other keys are event counts and the documented ARCH-vs-E7 differences)
$PY -c "import sys, json; sys.path.insert(0, '$R'); import refcommon as rc, ref_s5_structure as s5
for d in ('NQ_1h', 'ES_5m'): print(d, json.dumps(s5.e7check(rc.load(d))))"
```

- **S5a only** (no M08 yet): drop `trState` from `G`. Put every optional plot S5 adds into `O`; they are gated exactly like the others.
- **`--bars` vs `--skip`.**
  - `run_pinets.mjs --bars N` is an END index, so the G4 runs are the **first** 8,000 bars (ES 2026-01-20 → 03-02; BTC 2012-01-01 → 11-29).
  - With `--skip K` the chart starts at file row K, and every series and state machine restarts there. So `ES_5m_s8000` is not the tail of the full run: it is a separate restart check.
  - Use the same `--bars`/`--skip` for the reference and for PineTS. `compare_pinets.py` refuses (exit 2) a run whose data SHA-256 or skip differs from the sidecar.
- **`--agg`** does not matter for S5: no S5 plot uses a request.
- **`--params` (triage only; the card fixes the defaults, and every alternative reproduces a named rule):**
  - `'{"pivot_visibility": "same"}'`;
  - `'{"fb_tie": "e7"}'` (E7 `false_ext` ≤);
  - `'{"tr_ties": "e4"}'` (E4 ≥ 70 / ≤ 30);
  - `'{"engine": "all"}'` (E7: every bar from bar 0);
  - `'{"swing_wh_rule": "bar"}'`;
  - `'{"compare": "raw"}'`;
  - `'{"mss_raid_p": 3}'`, `'{"mss_level_p": 5}'`, `'{"eq_p": 3}'`, `'{"internal_p": 5}'`, `'{"swing_p": 3}'`.

  A params file path works as well. `--last N` selects the last N bars.

## 4. Tolerances (from the card) and expected results

- **Gate.** Every bar is compared from bar 0 (`--warmup 0`). All 12 gated columns must be **exactly** equal, and na must equal na: 0 mismatches.
  - Prices are copies of data prices, and codes are integers, so there is no float tolerance to spend.
  - The pivots, the BOS/CHoCH events (`brk*`, `lvl*`) and the state plots (`sStr`, `protH`, `protL`, `trState`) are all exact. The optional plots are exact too.
- **Tie cases** are counted, not tolerated. Each one is a defined rule; section 6 gives the counts per run.
- **Evidence.** These are the results of `tests/fixtures/s5_probe.pine` (sha256 `31d4188c293d774a…`) under PineTS 0.13.1 (`run_pinets.mjs` `1fda93bd…`) against the recorded outputs of section 6, on 2026-12-05. All comparisons used `compare_pinets.py` CLI with the section-3 map plus all optional plots, at `--warmup 0`. The probe is an ARCH-written twin, not the APEX file.

| Run (run_pinets selection) | Columns compared | Verdict |
|---|---|---|
| NQ 1h, all 6,271 bars | 22 (12 gated + 10 optional) | MATCH, 137,962 values, exit 0 |
| ES 5m, all 16,786 bars | 22 | MATCH, 369,292 values |
| ES 5m `--bars 8000` (G4) / `--skip 8000` | 22 / 22 | MATCH, 176,000 / 193,292 values |
| BTC 1h `--bars 8000` (G4) | 22 | MATCH, 176,000 values |
| BTC 1h, all 130,206 bars (FIX look-back up to 4,239 bars) | 22 | MATCH, 2,864,532 values |
| Unit-test runs: NQ 1h, ES `--bars 8000`, BTC `--bars 3000 --skip 500` | all 27 probe plots (22 + `labH5`, `labL5`, `boxEv`, `er20`, `dataOK`) | MATCH |
| **Negative control: `ta.pivothigh`/`ta.pivotlow`** in place of the F-08 form (ES `--bars 8000`) | pvH5 | exit 1: 133 na mismatches (= `newest_wins_differs_high`); the same plot equals `pvH5_nw` and `pvL5_nw` exactly |
| **Negative control: pivots registered before the break test** (visibility "same", NQ) | brkI3 | exit 1: 8 mismatches (= `events_differ_if_visibility_same`) |
| **Negative control: unmasked `ta.percentrank`** (NQ) | erPct | exit 1: 20 na mismatches (bars 500-519); MATCH with `--warmup 520`. `trState` would still differ on 7 bars ≥ 520 (27 in total), so the mask is required. |

**What a mismatch means.** Where the probe matched and the S5 file does not, the cause is in the S5 file. The usual causes:

| Symptom | Likely cause |
|---|---|
| pvH*/pvL* na mismatches at equal highs/lows | `ta.pivothigh`, i.e. newest wins: check against `pv*_nw` |
| a one-bar lead on brk* at fresh pivots | pivots registered before the test |
| brk*/lvl* differ from the first CHoCH | the latest pivot used instead of the leg extreme as R^H, or `P_L` taken at the bar instead of the min over [bar(R^H), t] |
| events before bar 13 | the engine is not gated by dataOK |
| na mismatches on bars 500-519 | the ER mask is missing |
| trState lagging by one bar | the dwell counted from 1 |
| fb on a re-close exactly at the level | `<=` instead of `<` |

## 5. Known differences (each one is named, so it can be triaged)

| Kind | Difference | Size (NQ 1h / ES 5m full) | How to handle it |
|---|---|---|---|
| Experiment code (ARCH wins; implemented as ARCH) | **Swing machine.** E7 `e7lib.swing_structure` ports the LIVE v2 `f_structure`: the latest-pivot BOS reference (atlas 04 defect B); protected low = the lowest low since the latest highest swing-high pivot bar; pivots visible on their confirmation bar. ARCH C-16 adopts atlas 04's FIX rule and the leg-extreme reference. | Swing-state agreement with the E7 port 88.3% / 77.0% of bars. protL differs on 20.7% / 41.1% of common bullish bars. Swing (5) events: ARCH 195 / 352 (dataOK engine), E7 port 252 / 659 (`e7check`, every bar). | None for the gate. The port is kept as `sE3/sE5/protHE5/protLE5` and equals `e7lib` with 0 event and 0 state mismatches. "BOS/CHoCH equal the reference" means `brkS5` = this machine. The E7-equal BOS/CHoCH is machine I (`brkI3`). |
| Experiment code | **Failed-break tie.** E7 `false_ext` counts a re-close exactly at the level (≤). Atlas 04 ("a close exactly at R counts as neither") and F-09 ("back through") are strict. | I(3) re-closes at the level: 1 / 79; `fb` bars that differ under the E7 tie: 2 / 113 | `--params '{"fb_tie": "e7"}'` reproduces E7 (`e7check`: 0 mismatches) |
| Experiment code | **ER thresholds.** E4 `classify` enters at ≥ 70 / ≤ 30; F-21 says > 70 / < 30. `erPct` is a multiple of 0.2, so 70.0 and 30.0 do occur. | erPct exactly at a threshold: 27 / 66 bars. trState bars that differ: 26 / 83. | `--params '{"tr_ties": "e4"}'` (`trState_e4ties`) equals E4 (`e7check`: 0) |
| Experiment code | **Engine bars.** E7 runs every bar from bar 0. ARCH runs dataOK bars, from bar 13, so pivots confirmed before bar 13 are never registered. | I(3) events that differ: 2 / 2 | `--params '{"engine": "all"}'` (`e7check` uses it) |
| ARCH-silent (E7 rule adopted) | **Pivot visibility "prev":** a pivot confirmed at t is a reference from t + 1 | Alternative "same": I(3) 8 / 30, S(5) 6 / 5 events; MSS 10 / 35 bars | Fixed by this card. Negative control in section 4. |
| ARCH-silent | **MSS orders:** the raided swing is a swing (5) pool and the pre-run swing an internal (3) one. Atlas 04's p = 1 "short-term low" is not an ARCH pivot. | — | `mss_raid_p` / `mss_level_p` |
| ARCH-silent | **W_H at a BOS:** the max high over [bar(R^H), t] (atlas 04 [R10]), against `high` of the break bar | 0 / 0 events differ on every run | `swing_wh_rule` |
| PineTS 0.13.1 | **`ta.pivothigh`/`ta.pivotlow` let the newest equal bar win** (C-23 measured). F-08 is leftmost-wins. | Events that differ (high/low): p = 3 0/2 / 362/362; p = 5 2/0 / 253/215; BTC 1h full p = 3 2,551/2,051 | Use the F-08 form (section 2.1). TradingView's own tie rule is STR-X12b (Phase 6). |
| PineTS 0.13.1 | **`ta.percentrank` na rule:** values from bar 500, where the docs give na while the window holds an na | erPct: 20 bars; trState: 27 / 20 bars | The `na(er[500])` mask (section 2.1) |
| TradingView only (DOCS-SILENT) | **Nine-digit comparison** (TYPE line 414) inside comparisons. Built-ins may or may not apply it, e.g. inside `ta.percentrank`. | Pivots and machines: 0 decisions differ on any run (tick-grid prices). `erPct` with a nine-digit compare inside percentrank: 0 / 0, but BTC 1h `--bars 8000` 1,722 bars (91 trState bars) and BTC full 2,103 (91), where 2012 prices near $5 give ER values that differ beyond nine digits. | PineTS matches the raw reference. A TradingView spot check of erPct on BTC 2012 is a Phase 6 item. |
| Out of scope | M18 A_c and n_eff; the M13 HTF structure tuples | — | A later reference, once S4's R1-R3 tuples exist |

## 6. Recorded runs (2026-12-05)

- **Provenance.** The commands are those of section 3. The runs used `ref_s5_structure.py` sha256 `fbcee17822d304eb…` and `refcommon.py` `6ffb6412b558337d…`, at git HEAD `37474d2`; the script was uncommitted when it ran, and the sidecar records this.
- **Determinism.** The outputs are deterministic (gzip mtime 0). Each output has 62 columns.

### Inputs

| Data file | SHA-256 | Rows |
|---|---|---|
| `apex/validation/data/NQ_1h.csv.gz` | `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74` | 6,271 (2025-03-21 17:00 → 2026-04-15 22:00 UTC) |
| `apex/validation/data/ES_5m.csv.gz` | `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c` | 16,786 (2026-01-20 15:55 → 2026-04-15 23:25 UTC) |
| `apex/validation/data/BTC_1h.csv.gz` | `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f` | 130,206 (2012-01-01 00:00 → 2026-11-29 03:00 UTC) |

### Outputs

| Output (`out/…csv.gz`) | Selection | Bars | Engine bars (first) | Output SHA-256 |
|---|---|---|---|---|
| `ref_s5_structure_NQ_1h` | all | 6,271 | 6,258 (13) | `0603cac532b3613968c57be1b51d6b619c26b0c116083b5c2e89c75117819a89` |
| `ref_s5_structure_ES_5m` | all | 16,786 | 16,773 (13) | `2ad3cad95ef2f6aa1c6ea2c978ce5b7eb7f0b30929687ec6c43eb48a45883b65` |
| `ref_s5_structure_ES_5m_b8000` | `--bars 8000` (→ 2026-03-02 19:30) | 8,000 | 7,987 (13) | `65c4005ee481900196e3bf0e0761db8ea08402eed61ac4d50da631ee5c63c233` |
| `ref_s5_structure_ES_5m_s8000` | `--skip 8000` (2026-03-02 19:35 →) | 8,786 | 8,773 (13) | `9ddc8c389ca6f84f2f7b06d632b71130bfdf947e319eba97af85dc6e014ad9cc` |
| `ref_s5_structure_BTC_1h_b8000` | `--bars 8000` (→ 2012-11-29 07:00) | 8,000 | 7,985 (15) | `8e95a69e388949fd4bff8718da8f077c4a1efe2a03457ca7190b59707951c82b` |
| `ref_s5_structure_BTC_1h` | all | 130,206 | 130,191 (15) | `c2855ea80ebc4c472daf2c090490098bdc3a0267b420ab1dd9730672ef2a198f` |

### Key statistics (from `<output>.summary.json`)

**Pivots.** H/L are event counts. "Right ties" are pivots with an equal high/low on the right side, which F-08 keeps on the left. "NW ≠" counts the events that a newest-wins rule would change. The Pine-form mismatches and the nine-digit-sensitive pivots are 0 on every run.

| Run | p = 3 H / L | right ties | NW ≠ | p = 5 H / L | right ties | NW ≠ | per 100 bars (p3 / p5) |
|---|---|---|---|---|---|---|---|
| NQ 1h | 570 / 588 | 0 / 1 | 0 / 2 | 361 / 367 | 0 / 0 | 2 / 0 | 18.5 / 11.6 |
| ES 5m | 1,624 / 1,581 | 185 / 178 | 362 / 362 | 1,022 / 1,002 | 132 / 100 | 253 / 215 | 19.1 / 12.1 |
| ES 5m b8000 | 761 / 750 | 105 / 95 | 199 / 197 | 488 / 467 | 73 / 55 | 133 / 122 | 18.9 / 11.9 |
| ES 5m s8000 | 862 / 831 | 80 / 83 | 163 / 165 | 533 / 535 | 59 / 45 | 120 / 93 | 19.3 / 12.2 |
| BTC 1h b8000 | 680 / 714 | 504 / 468 | 980 / 950 | 469 / 477 | 355 / 305 | 683 / 633 | 17.4 / 11.8 |
| BTC 1h | 12,939 / 13,115 | 1,312 / 1,026 | 2,551 / 2,051 | 8,387 / 8,382 | 853 / 641 | 1,683 / 1,315 | — |

**Structure.** "first / BOS / CHoCH" are up/down event counts. "C = level" is a close exactly at the tested reference, which is no break under the strict close rule. The ambiguous-bar skips are 0 on every run.

| Run | I(3) events | first / BOS / CHoCH (up/down) | C = level | S(5) events | INIT / BOS / CHoCH (up/down) | C = level | equal-R^H ties | FIX look-back max (p99) | sStr share +1 / 0 / −1 |
|---|---|---|---|---|---|---|---|---|---|
| NQ 1h | 456 | 0/1, 136/84, 118/117 | 4 | 195 | 1/0, 68/40, 43/43 | 1 | 0 | 232 (219) | 54.1% / 0.6% / 45.3% |
| ES 5m | 1,198 | 0/1, 337/317, 272/271 | 178 | 352 | 0/1, 116/102, 67/66 | 42 | 2 | 401 (281) | 50.2% / 0.1% / 49.7% |
| ES 5m b8000 | 579 | 0/1, 177/132, 135/134 | 113 | 152 | 0/1, 53/39, 30/29 | 26 | 1 | 401 (292) | 44.8% / 0.2% / 55.0% |
| ES 5m s8000 | 619 | 0/1, 160/185, 137/136 | 65 | 200 | 0/1, 63/63, 37/36 | 16 | 1 | 387 (200) | 54.8% / 0.4% / 44.8% |
| BTC 1h b8000 | 591 | 1/0, 194/132, 132/132 | 1,530 | 93 | 1/0, 43/16, 16/17 | 168 | 2 | 185 (160) | 18.4% / 0.3% / 81.3% |
| BTC 1h | 8,984 | — | 1,863 | 1,960 | — | 206 | 7 | **4,239** (305; 7 > 500) | 43.7% / 0.0% / 56.3% |

**Reason codes, EQ, box and trend.**

- "fb I(3)" gives the failed breaks out of all breaks, with the re-closes exactly at the level in brackets.
- "MSS" gives the fires, with the maximum unswept pool in brackets.
- "EQH / EQL" counts p = 5 EQ marks at 0.10·A. The near ties (within 1e-9 of the tolerance) are 0 on every run.
- trState shares are of bars ≥ 520.

| Run | fb I(3) | fb S(5) | MSS bull / bear (pool) | EQH / EQL | NR7 bars / boxes / up / down / expired | trState TREND / TRANS / RANGE | switches per 1,000 bars | erPct at a threshold |
|---|---|---|---|---|---|---|---|---|
| NQ 1h | 259 of 456 (1) | 105 of 195 | 42 / 42 (43) | 9 / 10 | 1,082 / 301 / 189 / 109 / 3 | 33.2% / 35.2% / 31.6% | 106.4 | 27 |
| ES 5m | 683 of 1,198 (79) | 192 of 352 | 73 / 77 (58) | 43 / 50 | 3,266 / 838 / 435 / 384 / 18 | 31.5% / 36.3% / 32.2% | 116.3 | 66 |
| ES 5m b8000 | 334 of 579 (42) | 80 of 152 | 36 / 37 (28) | 22 / 24 | 1,562 / 423 / 231 / 184 / 7 | 31.7% / 36.0% / 32.3% | 117.1 | 23 |
| ES 5m s8000 | 349 of 619 (37) | 112 of 200 | 37 / 40 (38) | 21 / 26 | 1,703 / 416 / 204 / 200 / 11 | 31.5% / 36.6% / 31.9% | 114.8 | 40 |
| BTC 1h b8000 | 356 of 591 (87) | 60 of 93 | 53 / 37 (68) | 40 / 45 | 3,943 / 394 / 227 / 154 / 12 | 30.1% / 36.1% / 33.9% | 124.7 | 24 |
| BTC 1h | 5,101 of 8,984 (163) | 965 of 1,960 | 559 / 546 (557) | 455 / 438 | 24,732 / 4,933 / 2,714 / 2,036 / 182 | 31.7% / 35.7% / 32.6% | 113.8 | 503 |

**Notes on the tables.**

- **Pool size.** The MSS pool reaches 557 unswept swing (5) levels on BTC full; on NQ and ES it is at most 58. An S5 implementation with a hard array cap must state that cap (`// cap N`, lint L1131). If the cap is below a run's maximum, list the resulting mismatches as a known difference.
- **BTC 2012.** On BTC 1h 2012 a tick is often the whole range, so a close equal to the level is common: 1,530 I(3) cases in the first 8,000 bars. Those ties are why the strict close rule is spelled out.

### E7 cross-check (`e7check`, section 3 step 4; engine "all", raw comparisons)

| Check | NQ 1h | ES 5m |
|---|---|---|
| Pivots p = 3 / p = 5: E7 events, only-E7, only-ref | 1,158 / 728, 0, 0 | 3,205 / 2,024, 0, 0 |
| Machine I(3) / I(5) vs `e7lib.structure` rule 0: break, level, state, E7 protL/protH mismatch bars | all 0 (E7 457 / 308 events) | all 0 (1,199 / 808) |
| Failed break with the E7 tie vs `false_ext`: event mismatches | 0 (259 of 259; strict also 259) | 0 (717 of 717; strict 684) |
| E7 engine port vs `e7lib.swing_structure` p = 3 / 5: event and state mismatches | 0 | 0 |
| ARCH machine vs E7 port (state bars that differ, p = 3 / 5) | 825 / 731 | 4,020 / 3,855 |
| NR7 box vs `e7lib.nr7` + `range_detector`: NR7, start, break, top/bottom mismatches; expiries | 0; 3 = 3 | 0; 18 = 18 |
| ER / percentrank vs E4/E7; E4-tie trState vs `e4lib.classify` | 0 / 0; 0 | 0 / 0; 0 |

## 7. Tests

```bash
$PY apex/APEX_TESTS/phase5/ref/tests/test_ref_s5_structure.py -v     # 36 tests, about 30 s (6 need node + PineTS)
```

What the tests cover:

- **Pivots:** leftmost wins and stamping at i + p; the strict left side; the first confirmation at 2p; na windows; the Pine form equal to F-08 on tie-heavy random data; the nine-digit rounding on near-equal highs.
- **The internal machine:** first/BOS/CHoCH labels and consumption; a pivot confirmed at t is no reference at t; a close equal to the level is no break; ambiguous bars are skipped; the engine mask gates registration.
- **The swing machine:**
  - a hand-built path (INIT, then a BOS against the highest swing 120 rather than the latest 118, then a CHoCH via P_L);
  - the W_H max rule; earliest wins on equal prices;
  - an independent brute force written from the atlas 04 text, on random data and NQ 1h.
- **Reason codes:** failed break (strict vs E7 tie, the 5-bar window); MSS (raid, arm, the 8-bar window, once); EQ (tolerance, labels).
- **The trend:** ER20 by hand; the hysteresis path with the dwell; the tie rules at 70; the na hold.
- **The NR7 box:** start, extension, freeze, break.
- **Engine and params:** dataOK starts at bar 13; rejection of bad params; the output columns.
- **Data lab:**
  - `e7check` with zero mismatches (research-code agreement);
  - causal prefixes at 700 and 2,345 bars;
  - `--skip` restarts the state;
  - the CLI sidecar and summary.
- **PineTS:**
  - the twin, exact on all 27 plots: NQ 1h; ES `--bars 8000`; BTC `--bars 3000 --skip 500`;
  - the three negative controls of section 4.
