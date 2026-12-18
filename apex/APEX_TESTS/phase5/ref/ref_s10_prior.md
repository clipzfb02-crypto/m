# ref_s10_prior · usage card (BUILD_PLAN S10 behavioural reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s10_prior.py` (library + CLI: `compute` (default), `check`, `unit`, `export-csv`), tests `tests/test_ref_s10_prior.py`, Pine twin `tests/fixtures/s10_probe.pine`.
- **For:** the S10 step writer (BUILD_PLAN S10, M17 DOL Ranking: prior + horizon + ranking = S10a, DS + ETA + first-touch = S10b), and Phase 6 SUT-R (VALIDATION_PLAN §1.1).
- **Written:** 2026-12-05 by the S10 test-support agent (BUILD_PLAN process rule 6). **Updated 2026-12-06** for the ARCH §20.2 design rulings (section 5, "Rulings 2026-12-06").
- **Independence:** written only from these sources:
  - ARCH §8.1-§8.5, §6.2, §13.6, §16.2, §17.3, §4.2 E0/E10, the §20.2 rulings R-15…R-24, R-37 and R-50, and the red teams RT_pine P-4/P-5/P-19/P-20 and RT_math M-12/M-16/M-23;
  - MATH B10.1, F-05, F-28…F-35 (F-30b, the challenger), AI-4, AI-6, AI-7, EX-02…EX-06, EX-12, EX-17, EX-25;
  - the BUILD_PLAN S10 card as fixed on 2026-12-06;
  - DOL §8-§10; E3 B.7 and `transfer.py` / `out/transfer_results.json`; `apex_math_reference.py`;
  - the Pine docs mirror (`array.binary_search_*`, `math.round`, the operator rounding);
  - `refcommon.py`, `ref_s3_atr.py` and `compare_pinets.py`.

  It never reads `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`.
- **Rule when documents differ:** ARCH wins. Section 5 names every difference and its measured size.

## 1. What the S10 card compares, and what this reference supplies

The S10 candidate set (S7/S8 pools, FVGs, levels) is not available to a reference written before S10. The check is therefore **export-driven**. S10 exports, per bar, the distance of the best target on each side plus the values derived from it, and (ARCH §20.2 R-23) the keys and priors the challenger decided from. `check` then does three things:
- it recomputes every derived value from the exported distances and the data's lvr;
- it brute-forces the Draw Score over the **exported** logits;
- it replays the challenger (MATH F-30b, the pure function `challenger_step`) from the exported rank-1 keys and `pPrior` and the incumbent's exported d, and requires the exported T sequence.

The first two make the gate independent of which levels APEX picks; the third checks the rule that picks T among them.

| S10 acceptance bullet | What `check` compares | Gate | Status on the twin (10 PineTS runs, section 6) |
|---|---|---|---|
| "`pPrior` debug plots equal the Python formulas (E3 B.7 and p₀) to ≤ 1e-9 on exported candidates" | `pUp`, `pDn` = `f_pPrior(dUp/dDn, lvr)`; `logitUp`, `logitDn` = η\* | `compare_pinets`, 1e-9·max(1, \|p\|); logits with the propagated tolerance (section 4) | 0 mismatches; max \|Δp\| 1.5e-10; logit error at most 0.16 of its tolerance |
| unit asserts: RESEARCH crosses 0.5 at 3.40 ATR (lvr 0); p₀ crosses at 0.42156·√H (R-37); p₀(0.25, 60) = 0.959; Π(1, 2; 20) = 0.659 ± 0.002; the PineTS unit test of `array.binary_search_rightmost` with the equality fix (R-18) | exported `unit` (failed Pine asserts, U1-U5) must be 0 on every bar; Python recomputes the five | exact 0; Python asserts pass | 3.39719 / 0.421556·√H (every H) / 0.958816 / 0.659063 / U5: the 4 cases (absent, duplicates, below the first, above the last) hold in PineTS |
| "DS equals a brute-force count over the ring on every bar (0 mismatches, ties included)" | `dsUp`, `dsDn`, `ringN` vs `draw_score_bruteforce` over the exported `logitUp`/`logitDn` | exact | 0 mismatches; 120-1,677 exact-tie side-bars per run, all counted |
| "rank order = distance order on every bar (0 violations)" | exported cumulative `rankViol` | exact 0 | 0 |
| "DS ∈ [0, 100]" | every exported DS is an integer in [0, 100] | range gate | 0 outside |
| "challenger replay: the exported T sequence equals the MATH F-30b replay from the exported rank-1 keys and `pPrior` (0 mismatches, both modes)" (R-23); "retention rule set to include d = 0" (R-16) | `kTUp/kTDn` vs `challenger_replay` over `kC`, `pC`, `dInc` with the mode's n_ch (BALANCED 2, FAST 1), retention 0 ≤ d ≤ 6.6; the export contract (section 2.2); `whyUp/whyDn` (tgtChgWhy, R-21) when exported | exact: 0 mismatches, 0 contract violations; why equal | 0 mismatches in BALANCED and FAST; ES 5m keeps T at d = 0 on 9 bars (b8000) and BTC 2012 on 616; the memoryless and open-band twins fail |
| ETA50, leadSide, Approaching, cell (interfaces) | packed `eta50` and `flags` | exact | 0 mismatches |
| first-touch geometry on the last bar (optional) | `ftUp`, `ftNeither` | 1e-9·max(1, \|x\|) | match where both targets exist on the last bar |
| G5 IDENTICAL; milestone T5 (R-24, R-61: NONE after 513 + 500 bars; RESEARCH: ES skip ≥ 1,000 **and** from bar 1,349) | harness runs, not this reference | — | prediction in section 5, D9 (ES 5m differs for early start points; with the challenger the RESEARCH bound depends on the mode, so R-61 requires both conditions) |

The default command (`compute`) runs the same formulas on a **surrogate target stream**: rolling extremes of the previous bars, 10/30/90/270, eligible when 0.25 ≤ d ≤ 6. Each level is a surrogate object (key = its price), alive until a bar trades strictly through it, and the best target follows MATH F-30b (default BALANCED; `surrogate_challenger` "FAST", or "off" for the pre-R-23 stream T = c). It is used for the Pine twin and the real-data statistics. It says nothing about which levels APEX will pick.

## 2. What S10 must add to the Pine

### 2.1 The formulas (`tests/fixtures/s10_probe.pine` is a complete, running twin)

```pine
// cell and horizon (ARCH §8.2, §17.3; MATH B10.1)
H          = Auto: 60, or 20 on 15m-30m charts (Day Trading style); Custom adds 5 and 10: one constant options
             list of all eight values, and 5 / 10 take effect only with Style = Custom, else H = 20 (ARCH §17.3)
cellStatic = syminfo.type == "futures" and (root in ES MES NQ MNQ YM MYM RTY M2K or root in CL MCL)
             and timeframe.in_seconds() <= 900 and H == 60  // ARCH §8.2: root sets only for futures (R-22)
research   = cellStatic and not na(lvr)           // per bar (R-22): lvr na -> p0 on that bar, flip counted, ring kept;
                                                  // lvr = math.log(atr14 / atr100) from S3 (na until bar 99)

// p0 (MATH F-28): the v2 Numerical Recipes erfc, UNCAPPED. NOT v2 f_pot (caps at 0.95; per-bar sigma).
f_erfc(float x) =>
    float z = math.abs(x)
    float t = 1.0 / (1.0 + 0.5 * z)
    float r = t * math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806
              + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))))
    x >= 0 ? r : 2.0 - r
f_phi(float x) => 0.5 * f_erfc(-x / math.sqrt(2.0))
f_p0(float d, int h) => d <= 0 ? 1.0 : 2.0 * f_phi(-d / (0.625 * math.sqrt(h)))

// both cells read the clamped distance d~ (ARCH §8.2 as amended by RT_math M-12)
f_dt(float d) => math.min(math.max(d, 0.25), 6.0)
f_etaRes(float d, float lv) =>                              // MATH F-29 (E3 B.7 5m-like, side term 0)
    float x = math.log(f_dt(d))
    1.548 - 1.053 * x - 0.174 * x * x - 0.573 * lv
f_logit(float p) =>                                          // DOL §9 clamp
    float q = math.min(math.max(p, 1e-6), 1.0 - 1e-6)
    math.log(q / (1.0 - q))
f_pPrior(float d, float lv, bool res, int h) => res ? 1.0 / (1.0 + math.exp(-f_etaRes(d, lv))) : f_p0(f_dt(d), h)
f_eta(float d, float lv, bool res, int h)    => f_logit(f_pPrior(d, lv, res, h))   // eta* (F-33), both cells (R-18)

// ranking (F-30): within a side, eligible candidates (st in {4,5,6,11} and 0.25 <= d <= 6, R-15) by pPrior
// descending, ties by smaller d, then smaller key (R-17).
// rank-order assert: any pair i, j of eligible candidates with p_i > p_j and d_i > d_j is a violation;
// rankViol += (violation on this engine bar) ? 1 : 0      (cumulative, exported, must stay 0)

// Draw Score ring (ARCH §8.4; DOL §9; R-18). Two slot arrays of 500 (bar_index % 500) + one sorted mirror (<= 1000).
// Every confirmed bar with bar_index >= 513, after T+/T- and their logits are known (na when the engine did not
// run or the side has no T: a skipped engine bar leaves an EMPTY slot, R-18):
//   remove the two values of slot s = bar_index % 500 from the mirror (find with binary_search_leftmost, remove only
//   if array.get(m, i) == v), store the new logits in the slots, insert each (na skipped) at
//   array.binary_search_rightmost(m, v) (0 if empty)
// nR = array.size(mirror)                                     // the current bar is IN the ring (F-33 spec-fill)
// engine bar, bar_index >= 513, nR >= 100, not na(logitUp): dsUp := math.round(100.0 * f_count(mirror, logitUp) / nR)
f_count(float[] m, float v) =>                               // #{x <= v}: rightmost + the equality fix
    int n = array.size(m)
    int r = n == 0 ? 0 : array.binary_search_rightmost(m, v)
    int c = r
    if r < n
        if array.get(m, r) <= v
            c := r + 1
    c
// NOT array.binary_search_leftmost(m, v) + 1: that undercounts ties (DOL AI-6; the twin variant fails, section 6)

// display state (F-31, F-32, F-35), every bar; lead/appr are 0 when the engine did not run
leadSide = not na(pUp) and (na(pDn) or pUp > pDn + 1e-6) ? 1 : not na(pDn) and (na(pUp) or pDn > pUp + 1e-6) ? -1 : 0
apprUp   = not na(pUp) and pUp >= 0.5     // d <= d_app only as a guard where pPrior is na: never binds, counted (R-17)
ETA50(d) = first H' of 5, 10, 20, 40, 60, 80, 100, 120 with f_p0(f_dt(d), H') >= 0.5, else "> 120" (-1); na if no target

// first-touch race on the last bar only (F-34; v2 f_raceH with mu = 0): see f_raceH in the twin (term rule n_T)
ftUp = Pi(dUp, dDn; H); ftNeither = 1 - Pi(dUp, dDn; H) - Pi(dDn, dUp; H)        (both targets must exist)

// unit asserts, evaluated once (var), exported as the number that fail:
U1  pPrior_RESEARCH(3.395, lvr 0) > 0.5 and pPrior_RESEARCH(3.405, lvr 0) < 0.5
U2  for H in 5, 10, 20, 40, 60, 80, 100, 120: f_p0(0.42151*sqrt(H), H) > 0.5 and f_p0(0.42161*sqrt(H), H) < 0.5  (R-37)
U3  math.round(f_p0(0.25, 60), 3) == 0.959 and f_p0(0.25, 60) > 0.95
U4  math.abs(f_raceH(1, 2, 20) - 0.659) <= 0.002
U5  a = [1, 2, 2, 3]: binary_search_rightmost(a, v) and f_count(a, v) = (3, 3) for 2.5 (absent), (2, 3) for 2.0
    (duplicates), (0, 0) for 0.5 (below the first), (4, 4) for 4.0 (above the last)                       (R-18)

// the best target per side: the challenger update, MATH F-30b, a pure function (R-16, R-21, R-23). One engine bar,
// one side. inc = T of the previous engine bar; c = the rank-1 eligible candidate (na: none); chKey/ch the stored
// challenger key and counter; nCh = 2 (BALANCED) or 1 (FAST). dInc = inc's raw d on this bar while st(inc) is in
// {4, 5, 6, 11}; na when there was no incumbent or it left that set this bar (trade-through, delivery, segment
// break, ejection, trim).
kept = not na(inc) and not na(dInc) and dInc >= 0.0 and dInc <= 6.6        // R-16: d = 0 included; d na not kept
if not kept
    T := c, chKey := na, ch := 0
    tgtChgWhy := na(inc) ? (na(c) ? 0 : 1) : removed ? (2 lifecycle | 3 ejected | 4 trimmed) : 5 band
else if not na(c) and key(c) != key(inc) and pPrior(c) > pPrior(inc) + 1e-6   // pPrior(inc) at d~ of dInc
    ch := key(c) == chKey ? ch + 1 : 1, chKey := key(c)
    if ch >= nCh
        T := c, chKey := na, ch := 0, tgtChgWhy := 6
else
    chKey := na, ch := 0                                                   // tgtChgWhy 0: T unchanged; 7 never
// a retained incumbent outside 0.25-6 is ranked and priced at d~ (R-15); dUp is its raw d
```

The logit pushed into the ring and the exported `dUp` must belong to the **same target**, the side's best target after the challenger rule (`bestUp`). Otherwise the recomputed p and η do not match the ring. The twin's `f_chStep` is the challenger block above on surrogate objects (`f_memWhy` is the memoryless control). The classic-zone challenger (R-19, a display rule) is not referenced here.

### 2.2 The export contract (titles, units, na rules)

`check` looks each name up by the titles listed; the first title found wins. If the permanent data-window plots 5-8 (ARCH §13.6) exist at S10, they serve as `dUp/dDn/dsUp/dsDn`; otherwise add the `PARITY S10 …` titles. Transient plots: 9 + 8 replay plots with scalar keys = 17 (+2 with `whyUp/whyDn`; +4 without the data-window plots); with R-50 key triples the four key plots become twelve, 25 (27 with why, 29/31 without the data-window plots). ARCH §16.2 allows at most 31 transient parity plots at any step, so add these to the running count in `STEP_LOG.md`. Bar numbers are the run's 0-based `bar_index`.

| Name | Accepted titles | Unit / type | na rule and warm-up | Compare |
|---|---|---|---|---|
| `dUp`, `dDn` | `Dist ▲ ATR [L2]` / `Dist ▼ ATR [L2]`, or `PARITY S10 dUp` / `dDn` | ATR14 units, **unclamped** | na when the side has no best target | input of the check |
| `pUp`, `pDn` | `PARITY S10 pUp` / `pDn` | probability | na exactly where d is na; present from the first engine bar (13), also before warm-up | 1e-9·max(1, \|x\|) |
| `logitUp`, `logitDn` | `PARITY S10 logitUp` / `logitDn` | logit η\* (the ring value) | na exactly where d is na; present before warm-up too | 1e-9·max(1, \|η\|, 1/(p(1−p))) |
| `dsUp`, `dsDn` | `Draw Score ▲ [K2·L4]` / `Draw Score ▼ [K2·L4]`, or `PARITY S10 dsUp` / `dsDn` | integer 0-100 | na ("DS —") unless bar ≥ 513, engine bar, the side has a target and `ringN` ≥ 100 (first DS bar 562-607 on the lab; 629 on BTC 2012 for the memoryless stream) | exact |
| `ringN` | `PARITY S10 ringN` | count 0-1000 | 0 before bar 513; the mirror size after this bar's update | exact |
| `flags` | `PARITY S10 flags` | (leadSide+1) + 3·apprUp + 6·apprDn + 12·research + 24·(bar ≥ 513) | never na | exact |
| `eta50` | `PARITY S10 eta50` | 1000·code(up) + code(dn); code = 5…120 bars, 999 "> 120", 0 no target (ARCH §20.2 R-63: 999 is APEX's censored code; the packed 0 stands for APEX's na) | never na | exact |
| `rankViol` | `PARITY S10 rankViol` | cumulative count | never na; must stay 0 | exact |
| `unit` | `PARITY S10 unit` | failed unit asserts | never na; must be 0 | exact |
| `lvr` (optional) | `PARITY S10 lvr`, `lvr [L2]` | log ratio | na until ATR100 is valid (bar 99) | info (vs `ref_s3_atr`), or the lvr source with `lvr_source: export` |
| `ftUp`, `ftNeither` (optional) | `PARITY S10 ftUp` / `ftNeither` | probability | last bar only, when both targets exist | 1e-9·max(1, \|x\|) |
| `kTUp`, `kTDn` | `PARITY S10 kTUp` / `kTDn`, or the R-50 triple `PARITY S10 kTUp keyTk` / `… kind` / `… formT` | the creation key of T after this bar's update: one exact scalar id per object, or the triple (keyTk, kind, formT), no hash (R-50) | na exactly where d is na | replay gate (exact key equality) |
| `kCUp`, `kCDn` | `PARITY S10 kCUp` / `kCDn` (or the triple) | key of the side's rank-1 **eligible** candidate c | na when the side has no eligible candidate | replay input |
| `pCUp`, `pCDn` | `PARITY S10 pCUp` / `pCDn` | pPrior(c) on this bar | na exactly where kC is na | replay input; contract |
| `dIncUp`, `dIncDn` | `PARITY S10 dIncUp` / `dIncDn` | raw d (ATR14) on this bar of the incumbent (T of the previous engine bar) while its `st` ∈ {4, 5, 6, 11} | na when there was no incumbent, or it was removed this bar (lifecycle, ejection, trim) | replay input (its prior is recomputed at d̃); contract |
| `whyUp`, `whyDn` (optional) | `PARITY S10 whyUp` / `whyDn` | `tgtChgWhy` (R-21): 0 unchanged, 1 first, 2 lifecycle, 3 ejected, 4 trimmed, 5 band, 6 challenger, 7 unexplained | engine bars | why gate |

Non-engine bars (dataOK false: bars 0-12 on the lab, 0-14 on BTC 2012) are masked: their values are unspecified, and the replay skips them (the incumbent carries over). Only the Pine `flags`/`eta50` packing must be integer, using `int` arithmetic as in the twin.

**The replay contract** (each violation fails `replayUp/Dn`): T exists iff d does; on a bar with key(T) = key(c), |pPrior(T) − pC| ≤ 1e-9·max(1, |pC|); when the incumbent is kept, |d(T) − dInc| ≤ 1e-9·max(1, |dInc|); `dInc` is na without an incumbent; `kC` and `pC` are na together; a key triple is all na or all present. A JSON (or a CSV whose `bar` column starts at 0) is replayed from bar_index 0; a CSV that starts later is seeded with its first exported T, and the next n_ch engine bars are not gated (κ and ch before the export are unknown).

### 2.3 Harness facts found by running the twin

1. **PineTS stores every series value rounded to 10 decimals** (Context.precision; the S9 card, 2.3 item 4). p differs from the full-precision formula by at most 1.5e-10, which is inside 1e-9. The logit amplifies that rounding by 1/(p(1−p)), about 24 at p ≈ 0.96: the twin's logits are off by up to 3.7e-9 at |η| ≈ 3.1. A flat 1e-9·max(1, |η|) would fail a correct script, so the logit gate uses the card's p tolerance propagated through the logit (section 4). On TradingView, where there is no such rounding, the gate is far looser than needed.
2. **The DS gate is over the exported logits.** PineTS rounding turns near ties into exact ties. BTC 2012 (BALANCED) has 129 near-tie side-bars at full precision; the PineTS export has 1,677 exact-tie side-bars, against 1,426 at full precision (memoryless stream: 151; 579 against 284). The Draw Score from the *reference* logits can therefore differ (`[info] chain`: 1 bar on the memoryless stream, 0 now), while the DS from the exported logits matches on every bar. The chain line is information only.
3. **BTC 2012 ATR is tiny** (ATR14 as low as 0.0016). PineTS's rounding of ATR moves `d` by up to 2.8e-8 relative compared with a full-precision compute. `check` uses the exported `d`, so it is unaffected. A direct twin-vs-`compute` comparison needs `--params '{"lvr_source":"p10"}'`; that mode rounds ATR14 and lvr like PineTS, after which d matches to 5e-11. Even then, DS differs on 6 + 6 side-bars (21 on the memoryless stream; item 2).
4. **`--bars` is the END index** of the file (exclusive) and `--skip` drops the first rows. For the last 8,000 bars of ES, use `--skip 8786` alone; `--skip 8786 --bars 8000` is empty.
5. The race needs both targets on the last bar. In `NQ_1h` (all bars), `ES_5m --bars 8000` and `BTC_1h --bars 8000`, the last bar has only T−, so `ftUp`/`ftNeither` are na on both sides and the gate is trivially OK. The race was exercised with `NQ_1h --bars 6267`, `ES_5m --skip 8786` and `BTC_1h --skip 122206`.
6. **Ties are real.** On ES 5m the up and down levels are often equidistant on the 0.25 tick grid (both sides give the same logit on the same bar): 152 exact-tie side-bars in 8,000 bars (184 on the memoryless stream). With the challenger, a retained incumbent below 0.25 or above 6 ATR is priced at the clamp, so its logit ties with every other clamped one: NQ 1h now has 256 exact-tie side-bars (8 memoryless). Leftmost counting fails on 20 side-bars on ES 5m 8,000, 240 on NQ 1h and 1,203 on BTC 2012 (22 / 0 / — on the memoryless stream); the twin's leftmost control runs on ES.
7. Cost: the 28-plot twin runs in 5.6-6.3 s on NQ 1h (6,271 bars) and 7.3-8.2 s on 8,000 bars of ES 5m or BTC 1h. The 500-slot rings and the ≤ 1,000-value mirror are cheap; `check` (replay included) takes 2.6-4.3 s per run.
8. **The twin's modes:** `--inputs '{"Challenger bars (0 = off)": 1}'` runs it in FAST, `0` memoryless (T = c, the pre-R-23 stream); the default input 2 is BALANCED. PineTS's `array.binary_search_rightmost` returns what the docs say on the U5 cases (absent, duplicates, below the first, above the last), so `unit` stays 0.
9. **A surrogate artefact, not an S10 rule:** the rolling extremes exclude the current bar, so a level traded through on bar t can still be the rank-1 candidate on bar t. T is then removed (tgtChgWhy 2) and replaced by the same price, a new object. The replay treats it consistently (the incumbent's `dInc` is na), so it never shows as a mismatch.

### 2.4 Static checks PineTS cannot make (grep or desk check)

- `f_pot` does not appear in the prior path, and `f_p0` has no `math.min(0.95, …)`.
- `array.binary_search_leftmost` appears only in the mirror **removal** (where equality is checked), never in the DS count.
- The ring is updated before DS is read on the same bar, on every confirmed `bar_index >= 513` bar; a bar without an engine run stores na in its slot (R-18).
- The challenger reads only (incumbent, rank-1 candidate, stored key, counter, n_ch) (MATH F-30b), and its lead test is `pPrior(c) > pPrior(T) + 1e-6` with T's prior at d̃ of its current d.
- The slot arrays and the mirror are `var` (with the caps from the ARCH §16 budget).
- `ta.*` calls stay at global scope.
- The horizon `options` list is a single constant list of eight values (RT_pine P-19).
- Titles pass L-TAG/L-PCT (no `%`), and colours are constant.

## 3. Commands

Run from the repository root. `out/` directories are git-ignored.

```bash
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref; P5=apex/APEX_TESTS/phase5; D=apex/validation/data

# 1. PineTS runs of the S10 script (reuse the G4 runs if they exist). For the race gate, also run once with a
#    last bar that has both targets (NQ: --bars 6267 with the surrogate; pick yours from the dUp/dDn plots).
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/NQ_1h.csv.gz  --tf 60 --symbol NQ  --out $P5/out/S10_NQ60.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/ES_5m.csv.gz  --tf 5  --symbol ES  --bars 8000 --out $P5/out/S10_ES5.json
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/BTC_1h.csv.gz --tf 60 --symbol BTC --bars 8000 --out $P5/out/S10_BTC60.json

# 2. the behavioural acceptance: exit 0 PASS (every gate), 1 FAIL, 2 cannot check (a required plot is missing,
#    the replay plots included, or the data cannot be found or aligned). Data, skip, TF and symbol come from the
#    JSON meta. The replay assumes Operating mode BALANCED; run each mode the S10 script was run in (R-23: both).
for r in NQ60 ES5 BTC60; do
  $PY $R/ref_s10_prior.py check --pinets $P5/out/S10_$r.json --report $P5/out/S10_check_$r.md --json $P5/out/S10_check_$r.json
done
# a run with Operating mode = FAST (run_pinets.mjs --inputs '{"<the S10 mode input title>": "FAST"}'):
#                                                                   --params '{"mode": "FAST"}'
# If the S10 script's Horizon input is not Auto / Day Trading:      --params '{"H": 60}'   (or "style")
#   H = 5 or 10 count only with "style": "Custom" (else the reference, like the Pine, resolves them to 20):
#                                                                   --params '{"H": 5, "style": "Custom"}'
# If the export carries lvr and you want the prior to use it:      --params '{"lvr_source": "export"}'

# 3. the unit asserts as Python computes them, with the Pine forms, and the per-H constants
$PY $R/ref_s10_prior.py unit

# 4. CSV path (a TradingView "Export chart data" file on the same bars, or a converted PineTS run):
$PY $R/ref_s10_prior.py export-csv --pinets $P5/out/S10_NQ60.json --out $P5/out/S10_NQ60.csv.gz
$PY $R/ref_s10_prior.py check --pinets $P5/out/S10_NQ60.csv.gz --data $D/NQ_1h.csv.gz --symbol NQ --tf 60
#    CSV: a `time` column (epoch s or ms, or ISO) + one column per Pine title or canonical name; rows = consecutive
#    chart bars. Warm-up (bar_index >= 513) comes from a `bar` (or `bar_index`) column when present (export-csv
#    writes it); otherwise from the export's own flags bit (a TradingView export need not start at bar_index 0),
#    and then the 513 boundary itself is not gated: use the JSON, or add the bar column, for that check.

# 5. the reference on the surrogate stream (Phase 6 / triage; not an S10 gate)
$PY $R/ref_s10_prior.py --data NQ_1h                 # -> out/ref_s10_prior_NQ_1h.csv.gz (+ .meta.json, .summary.json)
$PY $R/ref_s10_prior.py --data ES_5m --bars 8000     # -> out/ref_s10_prior_ES_5m_b8000...
$PY $R/ref_s10_prior.py --data ES_5m --last 8000     # -> out/ref_s10_prior_ES_5m_s8786...
$PY $R/ref_s10_prior.py --data BTC_1h --bars 8000

# 6. the twin end to end (what section 6 records); FAST: add --inputs '{"Challenger bars (0 = off)": 1}' to the
#    node run, --params '{"mode": "FAST"}' to check and '{"surrogate_challenger": "FAST"}' to compute;
#    memoryless (the pre-R-23 control): input 0, check with '{"replay": "off"}', compute with "off"
node apex/validation/pine/run_pinets.mjs --script $R/tests/fixtures/s10_probe.pine --data $D/ES_5m.csv.gz --tf 5 --symbol ES \
     --bars 8000 --out $R/out/s10/probe_ES5_b8000.json
$PY $R/ref_s10_prior.py check --pinets $R/out/s10/probe_ES5_b8000.json
$PY $R/compare_pinets.py --pinets $R/out/s10/probe_ES5_b8000.json --ref $R/out/ref_s10_prior_ES_5m_b8000.csv.gz \
     --map "Dist ▲ ATR [L2]=dUp" --map "Dist ▼ ATR [L2]=dDn" --map "PARITY S10 pUp=pUp" --map "PARITY S10 pDn=pDn" \
     --map "Draw Score ▲ [K2·L4]=dsUp" --map "Draw Score ▼ [K2·L4]=dsDn" --map "PARITY S10 ringN=ringN" \
     --map "PARITY S10 flags=flags" --map "PARITY S10 eta50=eta50" --map "PARITY S10 rankViol=rankViol" \
     --map "PARITY S10 unit=unit" --map "PARITY S10 lvr=lvr" --map "PROBE S10 kUp=kUp" --map "PROBE S10 kDn=kDn" \
     --map "PARITY S10 ftUp=ftUp" --map "PARITY S10 ftNeither=ftNeither" \
     --map "PARITY S10 kTUp=kTUp" --map "PARITY S10 kTDn=kTDn" --map "PARITY S10 kCUp=kCUp" --map "PARITY S10 kCDn=kCDn" \
     --map "PARITY S10 pCUp=pCUp" --map "PARITY S10 pCDn=pCDn" --map "PARITY S10 dIncUp=dIncUp" \
     --map "PARITY S10 dIncDn=dIncDn" --map "PARITY S10 whyUp=whyUp" --map "PARITY S10 whyDn=whyDn" \
     --exact dsUp,dsDn,ringN,flags,eta50,rankViol,unit,kUp,kDn,kTUp,kTDn,kCUp,kCDn,whyUp,whyDn --warmup 0

# 7. self-tests (55 tests, about 4 min including seven PineTS twin runs)
$PY $R/tests/test_ref_s10_prior.py -v
```

Check parameters (`--params`, recorded in the sidecar): `{"mode": "FAST"}` (default "BALANCED") is the S10 run's Operating mode, not a triage choice.

Triage parameters (`--params`, recorded in the sidecar; the pre-ruling behaviour stays available under a name):
- `{"ds_count": "tv9_fix"}`: Pine's equality fix with a nine-digit `<=`.
- `{"ds_round": "half_even"}`: banker's rounding.
- `{"ring_includes_current": false}`: the ring as of bar t−1.
- `{"ring_window": "engine"}`: the last 500 engine bars.
- `{"compare": "raw"}`: PineTS comparisons.
- `{"phi": "exact"}`: MREF's Φ.
- `{"eta_form": "arch"}`: the pre-R-18 RESEARCH η directly (the default "dol" is the ruling).
- `{"retention": "open"}`: the pre-R-16 band 0 < d ≤ 6.6 (the default "closed" includes d = 0).
- `{"replay": "auto" | "off"}`: replay when the plots exist, else NOT RUN / never (the default "require" makes the replay plots required: exit 2 without them).
- `{"surrogate_challenger": "FAST" | "off"}` (`compute` only): the surrogate stream's mode; "off" is the pre-R-23 memoryless stream, which reproduces the 2026-12-05 statistics exactly.
- `{"lvr_source": "p10" | "export"}`.
- library only: `draw_score_mirror(skipped_slot="stale")`, the pre-R-18 slot ring that keeps a skipped bar's old slot.

## 4. Tolerances and gates

| Gate | Rule | Source |
|---|---|---|
| `pUp`, `pDn` | \|p_P − p_R\| ≤ 1e-9·max(1, \|p_R\|) | card ("≤ 1e-9"); VALIDATION_PLAN §1.2 |
| `logitUp`, `logitDn` | \|η_P − η_R\| ≤ 1e-9·max(1, \|η_R\|, 1/(p_R(1 − p_R))), the card's p tolerance carried through dη/dp = 1/(p(1−p)); na patterns must agree | section 2.3 item 1 |
| `dsUp`, `dsDn`, `ringN` | exact, against the brute force over the exported logits (ties count as ≤) | card ("0 mismatches, ties included") |
| `flags`, `eta50` | exact (leadSide with `> pDn + 1e-6`, Approaching `>= 0.5`, ETA50 `>= 0.5`; the reference uses TradingView's nine-digit operator rounding, and raw doubles give the same result on every recorded bar) | F-31, F-32, F-35 |
| `rankViol`, `unit` | exact 0 on every bar | card |
| DS range | every exported DS is an integer in [0, 100] | card |
| Python unit asserts | U1-U5 hold | card; R-18, R-37 |
| `replayUp`, `replayDn` | the exported `kT` sequence equals `challenger_replay` (MATH F-30b with n_ch of `mode`, retention 0 ≤ d ≤ 6.6) on every replayed engine bar, and the export contract of section 2.2 holds: 0 mismatches, 0 contract violations. The replay continues from the exported T, so one wrong decision is one mismatch, not a cascade | card (R-23); R-16 |
| `whyUp`, `whyDn` (if exported) | equal to the replay's `tgtChgWhy` on every replayed bar where T matched; a removal (dInc na) the replay cannot attribute must be 2, 3 or 4; 7 never | R-21 |
| `ftUp`, `ftNeither` (if exported) | 1e-9·max(1, \|x\|) on the last bar | F-34 |
| `lvr` (if exported) | information only (S3 owns it): max relative error 2.8e-12 on NQ, 6e-11 on ES, 2e-8 on BTC 2012 (PineTS precision) | — |

**Expected:** PASS on NQ 1h, ES 5m (8,000 and the last 8,000) and BTC 1h (2012 and the last 8,000), in BALANCED and in FAST (each checked with its own `mode`).

How to read a failure:
- **`pUp` fails and `unit` = 1:** usually the 0.95 cap (U3). If `unit` = 0, look for the double √H.
- **DS fails with `ringN` matching:** usually the count. Leftmost counting fails on ties only, and a uniform +1 or −1 points to the count rule. With banker's rounding, only half-tie bars fail (5 of 10,908 side-bars on NQ; 7 of 10,790 on the memoryless stream).
- **`ringN` fails:** the push gate (bar ≥ 513, na skipped; a bar without an engine run empties its slot, R-18), the ring including the current bar, or the slot index.
- **`flags` fails on the cell bit:** the static clause (`syminfo.type == "futures"`, TF ≤ 900 s, H = 60, root list) or the per-bar lvr na test.
- **`replay` fails:** first the `mode` (a FAST run checked as BALANCED fails on every challenger switch); then the `[info]` lines: "kept at d = 0" and "the open band would differ on N" (N > 0 and the mismatches sit there: the retention lower bound is `> 0` instead of `>= 0`, R-16), "lead test within 1e-9 of its threshold" (operator rounding of `> pPrior(T) + 1e-6`); a counter not reset when no challenger leads, or kept across another challenger (κ), shifts switches by one bar. Contract violations name the bar: usually `dInc` exported for a removed incumbent, or `pC`/`kC` of another candidate than the rank-1 one.

## 5. Known differences (each one named, so it can be triaged)

| # | Difference | Size | Resolution |
|---|---|---|---|
| D1 | **MATH F-33** says the per-bar count uses `array.binary_search_leftmost`. ARCH §8.4 (RT_pine P-5) and DOL §9 / AI-6 use `binary_search_rightmost` plus the equality fix. Per the docs (ARR line 84), leftmost returns the first equal index, so `leftmost + 1` undercounts ties | twin variant on ES 5m 8,000: 20 DS side-bars differ (the `draw_score_mirror` prediction, exactly); NQ 1h 240, BTC 2012 1,203 (the clamp ties of retained incumbents); memoryless stream 22 on ES, 0 on NQ | ARCH wins; `draw_score_mirror(search="leftmost")` reproduces the defect exactly (test) |
| D2 | **E3's full-precision fit** (1.54828, −1.05274, −0.17424, −0.57329, side −0.00719, on pool rows already inside 0.25-6 ATR) vs ARCH's rounded coefficients, side term 0, evaluated at d̃ | max \|Δp\| on the band, lvr ∈ [−0.5, 0.5]: 1.0e-4 (side 0), 1.9e-3 (side ±1) | ARCH's rounded constants are the contract; `research_full_curve` keeps E3's form for triage |
| D3 | **Φ:** `apex_math_reference.p0` uses the exact erfc; MATH F-28 says Pine's `f_phi` is the NR erfc (\|Φ_NR − Φ\| ≤ 4.2e-8) | p₀ differs by up to 8.3e-8 (> the 1e-9 gate) | default `phi: nr` (what the Pine computes); `phi: exact` equals MREF to the last bit (test) |
| D4 | **η\* in the RESEARCH cell:** MATH F-33 "η directly" vs DOL §9 logit(clamp(pPrior)) | ≤ 1e-12 (test) | ruled (R-18): default `eta_form: dol` since 2026-12-06; `arch` kept for triage; both pass |
| D5 | **v2 `f_pot`** caps at 0.95 and takes a per-bar σ (MATH AI-4). ARCH/RT_pine P-4 require the new uncapped `f_p0`. The cap binds for d < 0.3036 at H = 60 (EX-25) | NQ 1h: 205 bars with pUp > 0.95 (123 memoryless). A capped twin fails `check` (p mismatches, `unit` = 1); the sigma-twice fault also fails (test) | ARCH wins |
| D6 | **Naming:** the S10 card's interface list uses `etaUp`/`etaDn` for ETA50 per side. The logit exports are therefore `logitUp`/`logitDn`, and ETA50 is the packed `eta50` | — | naming only |
| D7 | **DOCS-SILENT choices** (defaults justified in the module docstring): | — | the defaults are ARCH's definitions |
| | • `ds_count: raw`, the count #{x ≤ v} on doubles. Whether `binary_search_*` rounds like the operators is DOCS-SILENT. Pine's equality fix with a nine-digit `<=` would differ on 0 bars of every run; near ties are 0 except BTC 2012 at full precision | | |
| | • `compare: tv9` (nine-digit operator rounding) vs raw: 0 differing bars for lead, Approaching, ETA50 and the band, on every run | | |
| | • `ring_window: bars` ("the last 500 confirmed bars" = bar_index in [t−499, t]) vs `engine` (the last 500 engine bars): identical while the engine runs on every bar after warm-up, which it does on the lab | | |
| | • `ds_round: half_up` (`math.round` ties up, MATHD 312; `100.0*c/n` is exact at .5): 9-30 half-tie side-bars per run; banker's rounding would change 5 of them on NQ, 9 on ES 5m 8,000, 8 on BTC 2012 (7 on NQ on the memoryless stream). Ruled by R-18 | | |
| | • the ring includes bar t (MATH F-33 "[spec-fill on the order]"; ruled by R-18); excluding it changes DS on 1,018 side-bars on ES 5m 8,000 (976 memoryless) | | |
| D8 | **Slot staleness.** If the engine skips a bar after warm-up, a slot ring updated only on engine bars keeps that slot's value from 500 bars earlier, while "the last 500 confirmed bars" drops it | none on the lab: dataOK fails only before bar 13 (15 on BTC 2012) | ruled (R-18): a skipped engine bar leaves an **empty** slot; the twin pushes on every confirmed bar ≥ 513 (na on non-engine bars); `draw_score_mirror(skipped_slot="empty")` (default) equals the brute force, `"stale"` reproduces the defect (test `test_skipped_engine_bar_empties_its_slot`) |
| D9 | **Milestone T5** ("DS identical after 513 + 500 bars"): exact on NONE charts, because the logits depend on ATR14, whose RMA seed has fully decayed. On RESEARCH charts, lvr's ATR100 RMA seed decays as 0.99ⁿ; at bar 1013 of a later start, the logit still differs by about 1e-5, and a tie-sensitive DS can differ. **With the challenger, T itself is path-dependent** (a later start begins with another incumbent; on NQ the T sequences converge within 265 bars of the later start in every mode), so the RESEARCH bound depends on the stream | DS bars differing after bar 1013 (last one), ES 5m: memoryless ("off", the stream of the R-24 measurement) skip 250 → 10 (1348), 500 → 1 (1098), 1000 → 0; **BALANCED** skip 250 → 8 (**1446**), 500 → 3 (1206), 1000 → 0; **FAST** skip 250 → 6 (1170), 500 → 1 (1066), **1000 → 2 (1021, 1044)**. NQ 1h (NONE): 0 in every mode for skip 250, 500, 1000; logits bit-identical | ruled (R-24): NONE from 513 + 500; RESEARCH from bar 1,349, ES skip ≥ 1,000. **Finding for the architect:** on the surrogate, "from bar 1,349" fails BALANCED at skip 250 and "skip ≥ 1,000" fails FAST; "skip ≥ 1,000 **and** compare from bar 1,349" holds in all three streams. VP W9 is unaffected (test `test_start_point_prediction`). **Ruled (R-61, 2026-12-10):** the conjunction governs; a DS difference before bar 1,349 is reported, not gated |
| D10 | **PineTS precision** (section 2.3 items 1-3) | p 1.5e-10; logits 3.7e-9 (0.16 of tolerance); BTC 2012 d 2.8e-8 vs full-precision compute | gates as in section 4 |
| D11 | **Which tgtChgWhy for an incumbent that leaves {4, 5, 6, 11}.** R-16 says "leaving that set is a 'band' death (5)", while R-21 names 2 lifecycle (trade-through, delivery, segment break), 3 ejected, 4 trimmed. Every exit from {4, 5, 6, 11} is one of those R-21 events (7b/8 trade-through, 12 delivery, 13 ejection or segment break, 14 trim; ARCH §6.2) | the replay sees a removal only as `dInc` na, so it accepts 2, 3 or 4 there; 5 only when the incumbent is live and d leaves [0, 6.6] | reading used: **5 = the d band only; a state exit is 2/3/4** (`challenger_step` returns the caller's cause, or `WHY_REMOVED` = "one of 2, 3, 4"). If the architect means 5 for state exits too, the why gate's removal branch changes to accept 5; the T replay is unaffected. **Ruled (R-62, 2026-12-10):** this reading governs: 5 = the d band only, a state exit is 2/3/4 by its transition, a state exit and a d exit on one bar take the state exit's code; no change here |
| D12 | **The memoryless stream's why** (control only): a level traded through on bar t and re-created at the same price (section 2.3 item 9) is "unchanged" (0) for the memoryless twin and `compute(off)`, but a removal (2) for the challenger, the replay and R-21 | NQ 1h: 99 / 143 bars | none needed: APEX keys carry formT (R-50), so a re-created object has a new key; the BALANCED/FAST streams export 2 there |


### Rulings 2026-12-06 (ARCH §20.2; applied to this reference on 2026-12-06)

| Ruling | Governing setting | What changed here |
|---|---|---|
| **R-15** eligible states | `st` ∈ {4, 5, 6, 11} and 0.25 ≤ d ≤ 6; a retained out-of-band incumbent is ranked at d̃ | `LIVE_STATES`; the surrogate's candidates stay in the 0.25-6 band; a retained incumbent outside it (149 / 128 bars on NQ BALANCED) is priced at d̃ (clamp), `dUp` stays its raw d |
| **R-16** retention | the incumbent stays T while `st` ∈ {4, 5, 6, 11} and **0 ≤ d ≤ 6.6**, d = 0 included, d na not retained | `retained()`, `RETAIN_LO/HI`; default `retention: "closed"`, the pre-ruling band as `"open"`; the twin's `f_chStep` (`dInc >= 0.0`); kept at d = 0: ES 5m b8000 3 / 6 bars, BTC 2012 b8000 392 / 224 (the open band differs exactly there); the open-band twin fails `check` (D11 for the why code) |
| **R-17** ties, leadSide, Approaching | rank: pPrior desc, then d, then key; leadSide per F-31; Approaching = pPrior ≥ 0.5, the d_app clause only as a guard for na pPrior, counted | `approaching(p, d=, d_app=)`, `approach_guard_bound()`; the guard count is 0 on every run (`[info]` line; summary `approach_guard_bound_bars`). Surrogate ties on equal p and d are the same price, hence the same key |
| **R-18** η\*, ring, count, rounding, PineTS unit test | η\* = logit(clamp(pPrior)) in both cells; one slot per `bar_index` in [t − 499, t], skipped bars and sides without T leave empty slots; rightmost + equality fix; `math.round` | default **`eta_form: "dol"`** (`"arch"` kept); `draw_score_mirror(skipped_slot="empty")` default (`"stale"` kept); unit assert **U5** (the four `binary_search_rightmost` cases, also in the twin's `unit`); the twin's ring now runs on every confirmed bar ≥ 513 |
| **R-19** ETA50, first touch, dTk, imPark, Classic zone | — | no change: ETA50 every engine bar and the race on the last bar only were already so; dTk, imPark and the Classic zone are not in the surrogate |
| **R-20** probe population | — | not this reference (M21 / S12 probes) |
| **R-21** tgtChgWhy | 1 first, 2 lifecycle, 3 ejected, 4 trimmed, 5 band (the d clause only, R-62), 6 challenger, 7 unexplained (0 required) | `WHY_*` constants; `challenger_step(...).why`; optional export `whyUp/whyDn` and the why gate; D11 |
| **R-22** prior cell, asset class | cell per bar (lvr na → p₀, flip counted, ring kept); root sets only for `syminfo.type == "futures"` | `prior_asset_class()` (CRYPTO / FX / … for non-futures roots), `cell_flips()` (0 on every run: lvr is never na after bar 99 on the lab); the twin's `cellStatic` has the futures clause |
| **R-23** challenger | MATH F-30b as a pure function; S10 exports the rank-1 key and pPrior per side; the replay is a gate (0 mismatches, both modes) | `Target`, `StepOut`, **`challenger_step(incumbent, cand, chKey, ch, nCh)`**, `challenger_replay`, `replay_side`; `REPLAY_SPEC` (required under `replay: "require"`), `check`'s `replayUp/Dn` gates, the export contract; `compute` follows F-30b on the surrogate objects (`surrogate_challenger`, default BALANCED; `"off"` = the pre-ruling stream) |
| **R-24** milestone T5 | NONE: 513 + 500; RESEARCH: ES skip ≥ 1,000 **and** from bar 1,349 (R-61); VP W9 unchanged | `test_start_point_prediction` records the three streams; finding in D9 |
| **R-37** constant | 0.42156·√H | U2 brackets the crossing at 0.42151 / 0.42161 (it is 0.421556·√H) in Python and the twin |
| **R-50** key | `key0` = the triple (keyTk, kind, formT), three plots, no hash | `check` accepts a scalar key plot or the triple `"<title> keyTk/kind/formT"`; keys compare exactly; a partly-na triple is a contract violation (test `test_key_triples_r50`) |

Not changed: the README of `phase5/ref`, `ref_s3_atr.asset_class` (S3's file: when this was recorded it had no futures clause, so root ES with type "index" was EQIDX there and OTHER here; the rulings verifier added the clause on 2026-12-06 under R-22, so the two now agree on every input; this module uses its own `prior_asset_class`), BUILD_PLAN, ARCH and the S10 Pine.

### Residual rulings 2026-12-10 (ARCH §20.2; card text only, no code change)

| Ruling | Governing setting | Effect here |
|---|---|---|
| **R-61** milestone T5 on RESEARCH charts | ES 5m: skip ≥ 1,000 **and** compare DS from bar 1,349 of the later run, every mode; differences before bar 1,349 reported, not gated; another RESEARCH chart states its own bound from a run of this reference first | answers D9's finding; `test_start_point_prediction` already records the three streams |
| **R-62** tgtChgWhy for a state exit | 2/3/4 by the transition; 5 only for the d band with `st` still in {4, 5, 6, 11}; a state exit wins over a d exit on the same bar; a removal with a replacement is coded by the removal | answers D11; `challenger_step` and the why gate already read it so |
| **R-63** ETA50 coding | grid int, 999 = "> 120 bars" (censored label), na = no target; d and d̃ give the same code | the packed `eta50` already uses 999; its 0 is the packing of na |

## 6. Recorded runs (re-run 2026-12-06 after the rulings; first recorded 2026-12-05; PineTS 0.13.1)

**Rulings 2026-12-06** (R-15, R-16, R-17, R-18, R-21, R-22, R-23, R-24, R-37, R-50; section 5): every number below was re-measured with the ruled defaults (`eta_form` "dol", retention 0 ≤ d ≤ 6.6, the surrogate best target by MATH F-30b in BALANCED, the twin with the challenger, U5 and the R-18 ring). The 2026-12-05 statistics belonged to the memoryless stream; `compute --params '{"surrogate_challenger": "off"}'` reproduces them exactly (checked on NQ 1h, ES 5m b8000 and BTC 2012 b8000: DS bars, ties, ring, lead and Approaching shares, ETA50 counts).

File hashes (first 12 hex characters of SHA-256): `refcommon.py` ef1ff6be55ef, `ref_s3_atr.py` d1f9d4949059, `compare_pinets.py` 827722ea2e67, `run_pinets.mjs` 1fda93bd9a77, twin `s10_probe.pine` 93b1e04b3878, `ref_s10_prior.py` 536253831e44, `tests/test_ref_s10_prior.py` 2955cd527c00 (the real-data runs below ran on `ref_s10_prior.py` 5fdfb05fbc87, which differs only in a docstring). (2026-12-05: `refcommon.py` 6ffb6412b558, `ref_s3_atr.py` e726e343cb63, twin 15ad1f33140c.)

### Inputs

| Dataset | Rows (file) | Runs | SHA-256 |
|---|---|---|---|
| `NQ_1h.csv.gz` | 6,271 (2025-03-21T17:00 to 2026-04-15T22:00 UTC) | all; `--bars 6267` | `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74` |
| `ES_5m.csv.gz` | 16,786 (2026-01-20T15:55 to 2026-04-15T23:25) | `--bars 8000` (to 2026-03-02T19:30); `--skip 8786` (from 2026-03-05T16:05); all | `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c` |
| `BTC_1h.csv.gz` | 130,206 | `--bars 8000` (2012-01-01T00:00 to 2012-11-29T07:00); `--skip 122206` (2025-12-15T08:00 to 2026-11-29T03:00) | `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f` |

### Key statistics (`compute`, surrogate stream, default parameters: BALANCED; warm = engine bars ≥ 513)

| | NQ 1h (all) | ES 5m b8000 | ES 5m last 8000 | ES 5m (all) | BTC 2012 b8000 | BTC last 8000 |
|---|---|---|---|---|---|---|
| class / H / cell | EQIDX / 60 / NONE | EQIDX / 60 / RESEARCH | EQIDX / 60 / RESEARCH | EQIDX / 60 / RESEARCH | CRYPTO / 60 / NONE | CRYPTO / 60 / NONE |
| RESEARCH bars (from bar 99); cell flips (R-22) | 0; 0 | 7,901; 0 | 7,901; 0 | 16,687; 0 | 0; 0 | 0; 0 |
| first engine bar / warm engine bars | 13 / 5,758 | 13 / 7,487 | 13 / 7,487 | 13 / 16,273 | 15 / 7,487 | 13 / 7,487 |
| share of warm bars with T+ / T− | .943 / .969 | .946 / .967 | .960 / .961 | .953 / .962 | .862 / .857 | .972 / .968 |
| median d (T+ / T−), ATR; range | 1.65 / 2.25; .036-6.59 | 1.72 / 1.97; 0-6.6 | 1.80 / 1.82; 0-6.59 | 1.77 / 1.89; 0-6.6 | 1.82 / 2.46; 0-6.6 | 1.78 / 1.82; .037-6.60 |
| median pPrior (T+ / T−) | .734 / .642 | .728 / .691 | .718 / .712 | .721 / .703 | .707 / .611 | .713 / .707 |
| DS bars up / down | 5,378 / 5,530 | 7,032 / 7,190 | 7,135 / 7,143 | 15,465 / 15,602 | 6,389 / 6,388 | 7,231 / 7,201 |
| mean DS up / down | 55.3 / 44.5 | 52.2 / 47.7 | 50.9 / 49.8 | 51.3 / 49.0 | 56.1 / 45.9 | 50.2 / 50.0 |
| first bar with ringN ≥ 100; max ringN | 568; 987 | 564; 979 | 562; 993 | 564; 993 | 607; 986 | 563; 987 |
| exact-tie / near-tie / half-tie side-bars | 256 / 0 / 9 | 152 / 0 / 14 | 120 / 0 / 17 | 288 / 0 / 30 | 1,426 / 129 / 18 | 211 / 0 / 18 |
| rank violations; unit fails; d_app guard bars (R-17) | 0; 0; 0 | 0; 0; 0 | 0; 0; 0 | 0; 0; 0 | 0; 0; 0 | 0; 0; 0 |
| leadSide share −1 / 0 / +1 | .429 / .006 / .564 | .464 / .015 / .521 | .487 / .011 / .502 | .479 / .013 / .509 | .380 / .088 / .531 | .491 / .003 / .506 |
| Approaching share up / down | .772 / .691 | .792 / .791 | .823 / .812 | .807 / .802 | .648 / .569 | .780 / .801 |
| ETA50 (up): 5 / 10 / 20 / 40 / 60 / >120 bars | 1398 / 758 / 919 / 922 / 447 / 320 | 1758 / 972 / 1126 / 1319 / 653 / 401 | 1605 / 984 / 1199 / 1446 / 735 / 347 | 3610 / 2128 / 2520 / 3023 / 1537 / 819 | 1861 / 633 / 834 / 1018 / 506 / 687 | 1636 / 1037 / 1165 / 1304 / 698 / 468 |
| raw-vs-nine-digit differing bars (lead, appr, ETA50, band) | 0 | 0 | 0 | 0 | 0 | 0 |
| last-bar race (Π↑ / Π↓ / N) | T+ missing | T+ missing | .7778 / .2222 / 1.8e-5 | .7778 / .2222 / 1.8e-5 | T+ missing | .2841 / .7159 / 2e-11 |

Exact ties rose with the challenger (NQ 8 → 256): a retained incumbent below 0.25 or above 6 ATR is priced at the clamp, so its logit equals every other clamped value. They are counted (≤) and the gate is exact.

### The challenger on the surrogate (`compute` diagnostics; up / down)

| | NQ 1h | ES 5m b8000 | ES 5m last 8000 | ES 5m (all) | BTC 2012 b8000 | BTC last 8000 |
|---|---|---|---|---|---|---|
| T changes by tgtChgWhy, up: 1 / 2 / 5 / 6 | 167 / 587 / 24 / 532 | 229 / 696 / 27 / 731 | 176 / 651 / 18 / 768 | 415 / 1394 / 45 / 1580 | 290 / 426 / 165 / 457 | 138 / 641 / 28 / 814 |
| T changes by tgtChgWhy, down: 1 / 2 / 5 / 6 | 120 / 526 / 59 / 600 | 158 / 632 / 21 / 788 | 192 / 648 / 29 / 765 | 377 / 1363 / 51 / 1620 | 258 / 359 / 209 / 520 | 143 / 634 / 27 / 820 |
| engine bars with T ≠ c | 2,320 / 2,617 | 2,757 / 2,963 | 2,833 / 3,093 | 5,923 / 6,331 | 1,922 / 2,039 | 2,989 / 3,011 |
| T retained outside 0.25-6 ATR (bars) | 149 / 128 | 177 / 161 | 113 / 148 | 308 / 320 | 724 / 518 | 136 / 99 |
| T kept at d = 0 (R-16) = bars the open band changes | 0 / 0 | 3 / 6 | 1 / 3 | 4 / 9 | 392 / 224 | 0 / 0 |
| self-replay mismatches / contract; lead within 1e-9 of its threshold | 0 / 0; 0 | 0 / 0; 0 | 0 / 0; 0 | 0 / 0; 0 | 0 / 0; 0 | 0 / 0; 0 |

The other streams (`surrogate_challenger`), NQ 1h / ES 5m b8000 / BTC 2012 b8000:
- **FAST:** DS bars 5,369 / 5,519, 7,027 / 7,180, 6,392 / 6,381; challenger switches (6) up 1,234, 1,624, 680 and down 1,481, 1,730, 766; kept at d = 0: 0 / 0, 6 / 9, 433 / 276; self-replay as FAST 0 mismatches.
- **off** (memoryless, pre-R-23): DS bars 5,327 / 5,463, 6,973 / 7,123, 5,958 / 5,898 (the 2026-12-05 numbers); changes without an F-30b rule (tgtChgWhy 7) up 1,644, 2,085, 1,298 and down 1,807, 2,168, 1,274; its replay as BALANCED fails on exactly those bars.

### The twin through `check` (`tests/fixtures/s10_probe.pine` in PineTS, 28 plots)

| Run | `check` | Parity values (9 columns) | max \|Δp\| | logits: max \|Δη\| (err/tol) | DS side-bars; exact ties | replay up / down: engine bars, mismatches, contract | why gate | race gate |
|---|---|---|---|---|---|---|---|---|
| NQ 1h, all 6,271 | **PASS** | 56,439, 0 mismatches | 1.5e-10 | 3.6e-9 (0.16) | 10,908; 256 | 6,258, 0, 0 / 0, 0 | OK (0 code 7) | na / na |
| NQ 1h `--bars 6267` | PASS | 56,403, 0 | 1.5e-10 | 3.6e-9 (0.16) | 10,904; 255 | 6,254, 0, 0 | OK | 0.8075757088 = ref |
| ES 5m `--bars 8000` | **PASS** (kept at d = 0: 3 / 6) | 72,000, 0 | 1.4e-10 | 2.1e-9 (0.14) | 14,222; 152 | 7,987, 0, 0 | OK | na / na |
| ES 5m `--skip 8786` | PASS (kept at d = 0: 1 / 3) | 72,000, 0 | 1.5e-10 | 2.5e-9 (0.15) | 14,278; 120 | 7,987, 0, 0 | OK | 0.7777685998 = ref |
| BTC 1h `--bars 8000` (2012) | **PASS** (kept at d = 0: 392 / 224) | 72,000, 0 | 1.5e-10 | 3.7e-9 (0.16) | 12,777; 1,677 | 7,985, 0, 0 | OK | na / na |
| BTC 1h `--skip 122206` | PASS | 72,000, 0 | 1.5e-10 | 3.3e-9 (0.16) | 14,432; 211 | 7,987, 0, 0 | OK | 0.2840776699 = ref |
| NQ 1h, FAST (`--params '{"mode":"FAST"}'`) | **PASS** | 56,439, 0 | 1.5e-10 | 3.6e-9 (0.16) | 10,888; 191 | 6,258, 0, 0 | OK | na / na |
| ES 5m `--bars 8000`, FAST | **PASS** (kept at d = 0: 6 / 9) | 72,000, 0 | 1.5e-10 | 2.1e-9 (0.15) | 14,207; 162 | 7,987, 0, 0 | OK | na / na |
| the same two FAST runs checked as BALANCED | FAIL (replay only) | 0 mismatches | | | | NQ 1,234 / 1,481; ES 1,624 / 1,730 = every challenger switch | | |
| memoryless twin (input 0), NQ 1h / ES 5m b8000, `replay: off` | PASS | 56,439 / 72,000, 0 | 1.5e-10 | 3.6e-9 / 2.1e-9 | 10,790; 8 / 14,096; 184 | NOT RUN | — | — |
| the memoryless twin checked as BALANCED | FAIL (replay, why) | 0 mismatches | | | | NQ 1,644 / 1,807; ES 2,085 / 2,168 | code 7 on those bars | |

The U5 cases hold in PineTS (`unit` = 0 on every run): PineTS's `array.binary_search_rightmost` returns what the docs say.

### The twin against `compute` (compare_pinets, 26 columns incl. kUp/kDn and the replay columns; floats 1e-9, keys, why and the rest exact)

MATCH with the same stream on NQ 1h (163,046 values), NQ `--bars 6267`, ES 5m `--bars 8000` (208,000), ES 5m `--skip 8786`, BTC `--skip 122206`, and in FAST (NQ 1h, ES b8000) and memoryless (NQ 1h, ES b8000). BTC 2012 `--bars 8000` MATCHes only with the named PineTS precision divergence: the default compute differs in d on about 1,440 bars per side (2.8e-8 relative), but every key, every challenger decision and every why code agree; with `lvr_source: p10`, d, p and lvr match (5e-11, 1.6e-10, 5e-11) and DS differs on 6 + 6 side-bars, all at full-precision near ties (section 2.3 items 2-3).

### Negative controls (tests; each one must and does fail)

| Fault | Where | Result |
|---|---|---|
| twin with `math.min(0.95, …)` in `f_p0` | PineTS, NQ 1h 1,500 bars | exit 1: p mismatches; `unit` = 1 (U3) |
| twin counting with `binary_search_leftmost + 1` | PineTS, ES 5m 8,000 | exit 1: DS mismatches = 22 side-bars, as predicted by `draw_score_mirror(search="leftmost")` |
| export with p capped at 0.95 (and its logits) | synthetic, NQ 1h | exit 1 (p parity, logit gate) |
| σ scaled by √H twice (p₀(d, H²)) | synthetic, NQ 1h | exit 1 |
| banker's rounding | synthetic, NQ 1h | exit 1, exactly the 5 half-tie side-bars that round differently (7 on the memoryless stream) |
| ring without the current bar | synthetic, NQ 1h | exit 1 |
| `rankViol` ≠ 0, DS = 101, `unit` = 1 | synthetic, NQ 1h | exit 1 (parity; range gate for 101) |
| logit off by 1.5× its tolerance (0.9× passes) | synthetic, NQ 1h | exit 1 / exit 0 |
| `dsDn` plot missing | synthetic | exit 2 (cannot check) |
| a replay plot (`kTUp`) missing | synthetic | exit 2; with `replay: auto` and no replay plots: exit 0, "replay NOT RUN"; without `whyUp/whyDn`: exit 0, no why gate |
| memoryless export (T = c every bar) | synthetic NQ 1h; PineTS NQ 1h and ES 5m | exit 1: `replayUp/Dn` (1,644 / 1,807 on NQ), why code 7; exit 0 with `replay: off` |
| FAST export checked as BALANCED, BALANCED export checked as FAST | synthetic NQ 1h; PineTS NQ 1h and ES 5m | exit 1 (replay); the FAST export passes with `mode: FAST` |
| a switch one bar late; pC ≠ pPrior(T) where T = c; dInc ≠ d(T) for a kept incumbent | synthetic NQ 1h | exit 1 (`replayUp`: mismatch / contract) |
| a challenger switch exported as why 5, or as 7 | synthetic NQ 1h | exit 1 (`whyUp`); a removal exported as 3 instead of 2 passes |
| R-50 triples: correct; one formT na; another kind on one bar | synthetic NQ 1h | exit 0; exit 1 (contract); exit 1 (mismatch) |
| twin with the open band `dInc > 0.0` (pre-R-16) | PineTS ES 5m 8,000 | exit 1 (replay); exit 0 with `retention: open` |
| export from `compute(retention="open")` | synthetic ES 5m 8,000 | exit 1 (replay: 3 / 6 mismatches, each at an incumbent with d = 0); exit 0 with `retention: open` |

## 7. Tests

`$PY $R/tests/test_ref_s10_prior.py -v` runs 55 tests in about 4 min (271 s on 2026-12-06 with the recorded hashes, seven PineTS runs), in six groups (numbered as in the test file):

1. **Formulas against the documents:**
   - the five unit asserts (with NR and exact Φ; U2 at 0.42156·√H, U5 the rightmost cases);
   - the MATH examples: EX-02 (p₀ table and crossings), EX-03 (RESEARCH table, band edges, turning point 0.0485), EX-04 (crossings at lvr ±0.3, d_app), EX-06 (race triple, (1.8, 2.1, 60), edges, the H → ∞ limit, survival), EX-12 (ETA50 incl. "> 120" at 4.618), EX-25 (the 0.3036 cap point; p₀ ≤ 0.971);
   - the clamp in both cells; strict monotonicity on the band (rank = distance order); the prior cell; Auto H and the per-H constants vs MREF;
   - leadSide and Approaching with nine-digit operators; the flags round trip;
   - bit agreement with `apex_math_reference.py` (p₀ exact, NR Φ, the RESEARCH curve, Π, N, ETA50); the NR-vs-exact gap; E3's full coefficients (equal to the E3 JSON; gap 1.0e-4 / 1.9e-3); the two logit forms (default "dol", R-18);
   - the asset class of ARCH §8.2 (root sets for futures only) and the cell flip counter (R-22); the d_app guard (R-17).
2. **Draw Score:**
   - the documented `binary_search_leftmost`/`_rightmost` returns, the count with the equality fix, the nine-digit fix, ties-up rounding, EX-17 (87 / 73 / 52 / 18);
   - a 7-bar ring worked by hand (with and without the current bar, `ds_min`);
   - brute force = sorted-mirror emulation on tie-heavy random streams, where leftmost differs, and matches only without ties;
   - warm-up 513, the first DS at 562, ring 1000 from bar 1012, the engine window, and a skipped engine bar's empty slot (R-18; `"stale"` reproduces the old defect).
2b. **The challenger** (R-16, R-21, R-23): `retained()` (d = 0 in, the open band out, nine-digit 6.6, the states); every rule of `challenger_step` (first, removed with and without a cause, band death, d = 0 kept, the BALANCED two-bar and FAST one-bar switch, κ restart, the strict `+ 1e-6`, R-50 triples); purity (400 random cases in any order); a 9-bar replay worked by hand (BALANCED vs FAST, a one-bar-early switch, contract bars, the seed, off-engine bars).
3. **Data lab:**
   - NQ 1h statistics (section 6), its SHA-256, and the memoryless stream's 2026-12-05 numbers;
   - the challenger streams: self-replay 0 in BALANCED and FAST, FAST replayed as BALANCED fails, the memoryless stream's code-7 changes, ES's d = 0 bars;
   - a 3,000-bar prefix equals the full run;
   - the T5 start points (D9, R-24) in the three streams;
   - the ES RESEARCH cell from bar 99;
   - surrogate tie rules, and the CLI with its sidecar (replay plot map).
4. **`check` on synthetic exports:** perfect JSON (replay and why gates included) and CSV round trip pass on NQ 1h and ES 5m; every fault in the negative-control table fails as stated, the replay faults included.
5. **PineTS:**
   - the twin passes `check` and equals `compute` on NQ 1h (1,500 bars, BALANCED, FAST and memoryless) and ES 5m (8,000, BALANCED);
   - the negative controls fail as predicted: the 0.95 cap, leftmost counting, FAST checked as BALANCED, the memoryless twin, the open band.

Groups 3-5 are skipped, with a reason, when a data file, node or the harness is missing.

## 8. Library API (for SUT-R)

- **Prior:** `erfc_nr`, `f_phi`, `f_p0`, `clamp_d`, `eta_research`, `sigmoid`, `logit_clamped`, `f_pPrior`, `f_eta`, `research_full_curve`, `prior_cell_static`, `prior_cell`.
- **Horizon:** `auto_horizon`, `resolve_horizon` (Auto, and 5/10 → 20 outside Custom), `derived_constants` (S_p, W_g, W_cal, d_app, the p₀ half distance), `d_half`.
- **Display:** `lead_side`, `approaching`, `eta50`, `eta50_code`, `pack_eta50`, `pack_flags`, `unpack_flags`; the race functions `race_pi`, `race_triple`, `survival`.
- **Draw Score:**
  - `bs_leftmost` and `bs_rightmost` (the docs' semantics); `count_le`, `ds_round`;
  - `draw_score_bruteforce`, the card's check, with tie diagnostics;
  - `draw_score_mirror`, the Pine algorithm, with `search="leftmost"` for the defect.
- **Best target (MATH F-30b; R-16, R-21, R-23):** `Target(key, p, d, st, why_gone)`, `StepOut(T, chKey, ch, why)`, `retained(d, st, retention, compare)`, **`challenger_step(incumbent, cand, chKey, ch, nCh)`** (pure), `challenger_replay(kT, kC, pC, dInc, pInc, engine, nCh, seed=)` and `replay_side(...)` (pInc computed at d̃); `prior_asset_class(root, sym_type)`, `cell_flips`, `approach_guard_bound`.
- **Surrogate:** `surrogate_pool`, `select_best`, `surrogate_challenger`.
- **Runs:** `unit_asserts`; `compute(df, tf_ms, symbol, params)`, `summarize`; `load_export`, `reference_from_export`, `check`, `export_csv`.
- **Constants:**
  - formula constants: `SIGMA1`, `RESEARCH`, `RESEARCH_E3_FULL`, `D_LO`/`D_HI`, `H_GRID`, `H_CUSTOM`, `ETA_GRID`, `TOL_REL`;
  - parameters: `PARAMS`;
  - export contract: `EXPORT_SPEC`, `PLOT_MAP`, `OPTIONAL_PLOT_MAP`, `REPLAY_SPEC`, `REPLAY_PLOT_MAP`, `KEY_PARTS`, `GATED`, `EXACT`;
  - the challenger: `LIVE_STATES`, `RETAIN_LO`/`RETAIN_HI`, `N_CH`, `WHY_FIRST` … `WHY_UNEXPLAINED`, `WHY_REMOVED`.

## 9. Independent verification (2026-12-06, BUILD_PLAN process rule 6)

A second agent, which did not write this reference, re-derived S10 from the card, ARCH §8 and §17.3 and MATH F-01…F-03 and F-28…F-35. It used a separate implementation (scratchpad only, not committed) that imports nothing from this module, `refcommon` or `ref_s3_atr`. That implementation uses:
- an explicit Wilder loop for the ATRs;
- the nearest eligible level as the best target (distance order) instead of a sort by pPrior;
- a Fenwick tree over value ranks for #{x ≤ v};
- integer round-half-up (200c + n) // (2n);
- a closed-form ETA50.

**Results:**
- **`compute` vs the independent implementation:** NQ 1h (all bars, NONE), ES 5m `--bars 8000` (RESEARCH from bar 99, 184 exact ties) and BTC 1h 2012 `--bars 8000` (CRYPTO, engine from bar 15, 151 near ties) all agree:
  - 0 exact mismatches in kUp/kDn, dsUp/dsDn, ringN, flags and eta50;
  - d, A and lvr are bit-identical;
  - p and η differ by at most 1e-15.
- **Hand cases:**
  - ringN is 0 at bars 511-512 and 2 at bar 513; DS is na there. The first DS is at bar 570 (ringN 99 → 101). Eviction counts at 1012-1014 and 3000 match a hand count.
  - Two ES tie bars (dUp = dDn, two equal ring values) and an NQ half tie (117/200 → 58.5 → 59) match.
  - A no-T+ bar has DS na, eta50 999 and lead −1.
  - The ES cell switches from NONE to RESEARCH at bar 99.
  - The clamp in both cells holds (d 0.1 → p₀(0.25)).
- **Constants and race:** U1 3.39719 (quadratic root), U2 0.4215561·√H, and U3 0.9588157 (exact Φ). A Crank-Nicolson PDE gives Π(1, 2; 20) = 0.65906, which equals the series within 2.3e-9, as do (2, 1; 20), (1.8, 2.1; 60) and (3.226, 5.034; 60). ETA50 is right at the grid edges, including 4.618 → "> 120".
- **T5 start points** (prediction D9) were recomputed independently on ES 5m: skip 250 gives 10 bars (last 1348), skip 500 gives 1 (1098), skip 1000 gives 0.
- **`check`:**
  - A fresh PineTS twin run (ES 5m `--bars 8000`) PASSes, as JSON and via `export-csv`.
  - An export built from the independent implementation, using the `PARITY S10 dUp/dDn/dsUp/dsDn` fallback titles, PASSes.
  - These faults FAIL: the ring without the current bar, a ring of 499 bars, warm-up at 512, the count `<` in place of `≤`, leadSide with `>=` (tie bars), E3's full-precision coefficients, and Approaching by d_app.
- **Fixes made by the verifier** (tests extended; the count stays at 43):
  1. `resolve_horizon`: H = 5 or 10 outside the Custom style now resolves to 20, as ARCH §17.3 and the S10 card require. Before, `--params '{"H": 5}'` used 5 and would have failed a correct Day Trading chart.
  2. A CSV with a `bar` column now gates the 513 warm-up boundary. Before, a CSV always took warm-up from the export's own flags bit.
- **Residual (not a defect of the gate):** the challenger rule (FAST 1 / BALANCED 2, Classic 2-bar) and the retention band choose *which* target is exported. The check accepts any target by design (section 1). SUT-R (Phase 6) still needs a pure-function challenger, which is not in this module. **Resolved 2026-12-06 by R-23:** `challenger_step` (MATH F-30b) and the replay gate (sections 2.2, 4, 5). The Classic zone challenger (R-19, a display rule) stays out of this reference.
