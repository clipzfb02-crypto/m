# ref_s10_prior · usage card (BUILD_PLAN S10 behavioural reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s10_prior.py` (library + CLI: `compute` (default), `check`, `unit`, `export-csv`), tests `tests/test_ref_s10_prior.py`, Pine twin `tests/fixtures/s10_probe.pine`.
- **For:** the S10 step writer (BUILD_PLAN S10, M17 DOL Ranking: prior + horizon + ranking = S10a, DS + ETA + first-touch = S10b), and Phase 6 SUT-R (VALIDATION_PLAN §1.1).
- **Written:** 2026-12-05 by the S10 test-support agent (BUILD_PLAN process rule 6).
- **Independence:** written only from these sources:
  - ARCH §8.1-§8.5, §13.6, §16.2, §17.3, §4.2 E0/E10, and the red teams RT_pine P-4/P-5/P-19/P-20 and RT_math M-12/M-16/M-23;
  - MATH B10.1, F-05, F-28…F-35, AI-4, AI-6, AI-7, EX-02…EX-06, EX-12, EX-17, EX-25;
  - DOL §8-§10; E3 B.7 and `transfer.py` / `out/transfer_results.json`; `apex_math_reference.py`;
  - the Pine docs mirror (`array.binary_search_*`, `math.round`, the operator rounding);
  - `refcommon.py`, `ref_s3_atr.py` and `compare_pinets.py`.

  It never reads `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`.
- **Rule when documents differ:** ARCH wins. Section 5 names every difference and its measured size.

## 1. What the S10 card compares, and what this reference supplies

The S10 candidate set (S7/S8 pools, FVGs, levels) is not available to a reference written before S10. The check is therefore **export-driven**. S10 exports, per bar, the distance of the best target on each side plus the values derived from it. `check` then does two things:
- it recomputes every derived value from the exported distances and the data's lvr;
- it brute-forces the Draw Score over the **exported** logits.

This makes the gate independent of which levels APEX picks.

| S10 acceptance bullet | What `check` compares | Gate | Status on the twin (6 PineTS runs, section 6) |
|---|---|---|---|
| "`pPrior` debug plots equal the Python formulas (E3 B.7 and p₀) to ≤ 1e-9 on exported candidates" | `pUp`, `pDn` = `f_pPrior(dUp/dDn, lvr)`; `logitUp`, `logitDn` = η\* | `compare_pinets`, 1e-9·max(1, \|p\|); logits with the propagated tolerance (section 4) | 0 mismatches; max \|Δp\| 1.5e-10; logit error at most 0.16 of its tolerance |
| unit asserts: RESEARCH crosses 0.5 at 3.40 ATR (lvr 0); p₀ crosses at 0.4216·√H; p₀(0.25, 60) = 0.959; Π(1, 2; 20) = 0.659 ± 0.002 | exported `unit` (failed Pine asserts) must be 0 on every bar; Python recomputes the four | exact 0; Python asserts pass | 3.39719 / 0.421556·√H (every H) / 0.958816 / 0.659063 |
| "DS equals a brute-force count over the ring on every bar (0 mismatches, ties included)" | `dsUp`, `dsDn`, `ringN` vs `draw_score_bruteforce` over the exported `logitUp`/`logitDn` | exact | 0 mismatches; 4-579 exact-tie side-bars per run, all counted |
| "rank order = distance order on every bar (0 violations)" | exported cumulative `rankViol` | exact 0 | 0 |
| "DS ∈ [0, 100]" | every exported DS is an integer in [0, 100] | range gate | 0 outside |
| ETA50, leadSide, Approaching, cell (interfaces) | packed `eta50` and `flags` | exact | 0 mismatches |
| first-touch geometry on the last bar (optional) | `ftUp`, `ftNeither` | 1e-9·max(1, \|x\|) | match where both targets exist on the last bar |
| G5 IDENTICAL; milestone T5 (DS identical after 513 + 500 bars) | harness runs, not this reference | — | prediction in section 5, D9 (ES 5m differs for early start points) |

The default command (`compute`) runs the same formulas on a **surrogate target stream**: rolling extremes of the previous bars, 10/30/90/270, eligible when 0.25 ≤ d ≤ 6. It is used for the Pine twin and the real-data statistics. It says nothing about which levels APEX will pick.

## 2. What S10 must add to the Pine

### 2.1 The formulas (`tests/fixtures/s10_probe.pine` is a complete, running twin)

```pine
// cell and horizon (ARCH §8.2, §17.3; MATH B10.1)
H          = Auto: 60, or 20 on 15m-30m charts (Day Trading style); Custom adds 5 and 10: one constant options
             list of all eight values, and 5 / 10 take effect only with Style = Custom, else H = 20 (ARCH §17.3)
cellStatic = (root in ES MES NQ MNQ YM MYM RTY M2K or root in CL MCL) and timeframe.in_seconds() <= 900 and H == 60
research   = cellStatic and not na(lvr)           // per bar; lvr = math.log(atr14 / atr100) from S3 (na until bar 99)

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
f_eta(float d, float lv, bool res, int h)    => res ? f_etaRes(d, lv) : f_logit(f_p0(f_dt(d), h))   // eta* (F-33)

// ranking (F-30): within a side, eligible candidates by pPrior descending, ties by smaller d.
// rank-order assert: any pair i, j of eligible candidates with p_i > p_j and d_i > d_j is a violation;
// rankViol += (violation on this engine bar) ? 1 : 0      (cumulative, exported, must stay 0)

// Draw Score ring (ARCH §8.4; DOL §9). Two slot arrays of 500 (bar_index % 500) + one sorted mirror (<= 1000).
// Engine bar (barstate.isconfirmed and dataOK), after T+/T- and their logits are known:
//   if bar_index >= 513:  remove the two values of slot s = bar_index % 500 from the mirror (find with
//                         binary_search_leftmost, remove only if array.get(m, i) == v), store the new logits in
//                         the slots, insert each (na skipped) at array.binary_search_rightmost(m, v) (0 if empty)
//   nR = array.size(mirror)                                   // the current bar is IN the ring (F-33 spec-fill)
//   if bar_index >= 513 and nR >= 100 and not na(logitUp): dsUp := math.round(100.0 * f_count(mirror, logitUp) / nR)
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
apprUp   = not na(pUp) and pUp >= 0.5                       // the d_app fallback never binds (MATH AI-7)
ETA50(d) = first H' of 5, 10, 20, 40, 60, 80, 100, 120 with f_p0(f_dt(d), H') >= 0.5, else "> 120" (-1); na if no target

// first-touch race on the last bar only (F-34; v2 f_raceH with mu = 0): see f_raceH in the twin (term rule n_T)
ftUp = Pi(dUp, dDn; H); ftNeither = 1 - Pi(dUp, dDn; H) - Pi(dDn, dUp; H)        (both targets must exist)

// unit asserts, evaluated once (var), exported as the number that fail:
U1  pPrior_RESEARCH(3.395, lvr 0) > 0.5 and pPrior_RESEARCH(3.405, lvr 0) < 0.5
U2  for H in 5, 10, 20, 40, 60, 80, 100, 120: f_p0(0.4211*sqrt(H), H) > 0.5 and f_p0(0.4221*sqrt(H), H) < 0.5
U3  math.round(f_p0(0.25, 60), 3) == 0.959 and f_p0(0.25, 60) > 0.95
U4  math.abs(f_raceH(1, 2, 20) - 0.659) <= 0.002
```

The logit pushed into the ring and the exported `dUp` must belong to the **same target**, the side's best target after the challenger rule (`bestUp`). Otherwise the recomputed p and η do not match the ring. The challenger counters and the classic-zone challenger are not referenced here: they decide which target is exported, and the check accepts any target.

### 2.2 The export contract (titles, units, na rules)

`check` looks each name up by the titles listed; the first title found wins. If the permanent data-window plots 5-8 (ARCH §13.6) exist at S10, they serve as `dUp/dDn/dsUp/dsDn`; otherwise add the `PARITY S10 …` titles. Transient plots: 9 (13 without the data-window plots). ARCH §16.2 allows at most 31 transient parity plots at any step, so add these to the running count in `STEP_LOG.md`. Bar numbers are the run's 0-based `bar_index`.

| Name | Accepted titles | Unit / type | na rule and warm-up | Compare |
|---|---|---|---|---|
| `dUp`, `dDn` | `Dist ▲ ATR [L2]` / `Dist ▼ ATR [L2]`, or `PARITY S10 dUp` / `dDn` | ATR14 units, **unclamped** | na when the side has no best target | input of the check |
| `pUp`, `pDn` | `PARITY S10 pUp` / `pDn` | probability | na exactly where d is na; present from the first engine bar (13), also before warm-up | 1e-9·max(1, \|x\|) |
| `logitUp`, `logitDn` | `PARITY S10 logitUp` / `logitDn` | logit η\* (the ring value) | na exactly where d is na; present before warm-up too | 1e-9·max(1, \|η\|, 1/(p(1−p))) |
| `dsUp`, `dsDn` | `Draw Score ▲ [K2·L4]` / `Draw Score ▼ [K2·L4]`, or `PARITY S10 dsUp` / `dsDn` | integer 0-100 | na ("DS —") unless bar ≥ 513, engine bar, the side has a target and `ringN` ≥ 100 (first DS bar 562-629 on the lab) | exact |
| `ringN` | `PARITY S10 ringN` | count 0-1000 | 0 before bar 513; the mirror size after this bar's update | exact |
| `flags` | `PARITY S10 flags` | (leadSide+1) + 3·apprUp + 6·apprDn + 12·research + 24·(bar ≥ 513) | never na | exact |
| `eta50` | `PARITY S10 eta50` | 1000·code(up) + code(dn); code = 5…120 bars, 999 "> 120", 0 no target | never na | exact |
| `rankViol` | `PARITY S10 rankViol` | cumulative count | never na; must stay 0 | exact |
| `unit` | `PARITY S10 unit` | failed unit asserts | never na; must be 0 | exact |
| `lvr` (optional) | `PARITY S10 lvr`, `lvr [L2]` | log ratio | na until ATR100 is valid (bar 99) | info (vs `ref_s3_atr`), or the lvr source with `lvr_source: export` |
| `ftUp`, `ftNeither` (optional) | `PARITY S10 ftUp` / `ftNeither` | probability | last bar only, when both targets exist | 1e-9·max(1, \|x\|) |

Non-engine bars (dataOK false: bars 0-12 on the lab, 0-14 on BTC 2012) are masked: their values are unspecified. Only the Pine `flags`/`eta50` packing must be integer, using `int` arithmetic as in the twin.

### 2.3 Harness facts found by running the twin

1. **PineTS stores every series value rounded to 10 decimals** (Context.precision; the S9 card, 2.3 item 4). p differs from the full-precision formula by at most 1.5e-10, which is inside 1e-9. The logit amplifies that rounding by 1/(p(1−p)), about 24 at p ≈ 0.96: the twin's logits are off by up to 3.7e-9 at |η| ≈ 3.1. A flat 1e-9·max(1, |η|) would fail a correct script, so the logit gate uses the card's p tolerance propagated through the logit (section 4). On TradingView, where there is no such rounding, the gate is far looser than needed.
2. **The DS gate is over the exported logits.** PineTS rounding turns near ties into exact ties. BTC 2012 has 151 near-tie side-bars at full precision; the PineTS export has 579 exact-tie side-bars, against 284 at full precision. The Draw Score from the *reference* logits therefore differs on 1 bar (`[info] chain`), while the DS from the exported logits matches on every bar. The chain line is information only.
3. **BTC 2012 ATR is tiny** (ATR14 as low as 0.0016). PineTS's rounding of ATR moves `d` by up to 2.8e-8 relative compared with a full-precision compute. `check` uses the exported `d`, so it is unaffected. A direct twin-vs-`compute` comparison needs `--params '{"lvr_source":"p10"}'`; that mode rounds ATR14 and lvr like PineTS, after which d matches to 5e-11. Even then, DS differs on 21 side-bars (item 2).
4. **`--bars` is the END index** of the file (exclusive) and `--skip` drops the first rows. For the last 8,000 bars of ES, use `--skip 8786` alone; `--skip 8786 --bars 8000` is empty.
5. The race needs both targets on the last bar. In `NQ_1h` (all bars), `ES_5m --bars 8000` and `BTC_1h --bars 8000`, the last bar has only T−, so `ftUp`/`ftNeither` are na on both sides and the gate is trivially OK. The race was exercised with `NQ_1h --bars 6267`, `ES_5m --skip 8786` and `BTC_1h --skip 122206`.
6. **Ties are real.** On ES 5m the up and down levels are often equidistant on the 0.25 tick grid (both sides give the same logit on the same bar): 184 exact-tie side-bars in 8,000 bars. This is where leftmost counting fails (22 side-bars), so run the leftmost negative control on ES, not NQ. On NQ 1h the 8 ties never change a rounded DS.
7. Cost: the 18-plot twin runs in 4.2 s on NQ 1h (6,271 bars) and 5.8-6.0 s on 8,000 bars of ES 5m or BTC 1h. The 500-slot rings and the ≤ 1,000-value mirror are cheap; `check` takes about 2 s per run.

### 2.4 Static checks PineTS cannot make (grep or desk check)

- `f_pot` does not appear in the prior path, and `f_p0` has no `math.min(0.95, …)`.
- `array.binary_search_leftmost` appears only in the mirror **removal** (where equality is checked), never in the DS count.
- The ring is updated before DS is read on the same bar, and pushes happen only on `bar_index >= 513` engine bars.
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
#    the data cannot be found or aligned). Data, skip, TF and symbol come from the JSON meta.
for r in NQ60 ES5 BTC60; do
  $PY $R/ref_s10_prior.py check --pinets $P5/out/S10_$r.json --report $P5/out/S10_check_$r.md --json $P5/out/S10_check_$r.json
done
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

# 6. the twin end to end (what section 6 records)
node apex/validation/pine/run_pinets.mjs --script $R/tests/fixtures/s10_probe.pine --data $D/ES_5m.csv.gz --tf 5 --symbol ES \
     --bars 8000 --out $R/out/s10/probe_ES5_b8000.json
$PY $R/ref_s10_prior.py check --pinets $R/out/s10/probe_ES5_b8000.json
$PY $R/compare_pinets.py --pinets $R/out/s10/probe_ES5_b8000.json --ref $R/out/ref_s10_prior_ES_5m_b8000.csv.gz \
     --map "Dist ▲ ATR [L2]=dUp" --map "Dist ▼ ATR [L2]=dDn" --map "PARITY S10 pUp=pUp" --map "PARITY S10 pDn=pDn" \
     --map "Draw Score ▲ [K2·L4]=dsUp" --map "Draw Score ▼ [K2·L4]=dsDn" --map "PARITY S10 ringN=ringN" \
     --map "PARITY S10 flags=flags" --map "PARITY S10 eta50=eta50" --map "PARITY S10 rankViol=rankViol" \
     --map "PARITY S10 unit=unit" --map "PARITY S10 lvr=lvr" --map "PROBE S10 kUp=kUp" --map "PROBE S10 kDn=kDn" \
     --map "PARITY S10 ftUp=ftUp" --map "PARITY S10 ftNeither=ftNeither" \
     --exact dsUp,dsDn,ringN,flags,eta50,rankViol,unit,kUp,kDn --warmup 0

# 7. self-tests (43 tests, about 60 s including four PineTS twin runs)
$PY $R/tests/test_ref_s10_prior.py -v
```

Triage parameters (`--params`, recorded in the sidecar):
- `{"ds_count": "tv9_fix"}`: Pine's equality fix with a nine-digit `<=`.
- `{"ds_round": "half_even"}`: banker's rounding.
- `{"ring_includes_current": false}`: the ring as of bar t−1.
- `{"ring_window": "engine"}`: the last 500 engine bars.
- `{"compare": "raw"}`: PineTS comparisons.
- `{"phi": "exact"}`: MREF's Φ.
- `{"eta_form": "dol"}`: logit of the clamped pPrior in both cells.
- `{"lvr_source": "p10" | "export"}`.

## 4. Tolerances and gates

| Gate | Rule | Source |
|---|---|---|
| `pUp`, `pDn` | \|p_P − p_R\| ≤ 1e-9·max(1, \|p_R\|) | card ("≤ 1e-9"); VALIDATION_PLAN §1.2 |
| `logitUp`, `logitDn` | \|η_P − η_R\| ≤ 1e-9·max(1, \|η_R\|, 1/(p_R(1 − p_R))), the card's p tolerance carried through dη/dp = 1/(p(1−p)); na patterns must agree | section 2.3 item 1 |
| `dsUp`, `dsDn`, `ringN` | exact, against the brute force over the exported logits (ties count as ≤) | card ("0 mismatches, ties included") |
| `flags`, `eta50` | exact (leadSide with `> pDn + 1e-6`, Approaching `>= 0.5`, ETA50 `>= 0.5`; the reference uses TradingView's nine-digit operator rounding, and raw doubles give the same result on every recorded bar) | F-31, F-32, F-35 |
| `rankViol`, `unit` | exact 0 on every bar | card |
| DS range | every exported DS is an integer in [0, 100] | card |
| Python unit asserts | U1-U4 hold | card |
| `ftUp`, `ftNeither` (if exported) | 1e-9·max(1, \|x\|) on the last bar | F-34 |
| `lvr` (if exported) | information only (S3 owns it): max relative error 2.8e-12 on NQ, 6e-11 on ES, 2e-8 on BTC 2012 (PineTS precision) | — |

**Expected:** PASS on NQ 1h, ES 5m (8,000 and the last 8,000) and BTC 1h (2012 and the last 8,000).

How to read a failure:
- **`pUp` fails and `unit` = 1:** usually the 0.95 cap (U3). If `unit` = 0, look for the double √H.
- **DS fails with `ringN` matching:** usually the count. Leftmost counting fails on ties only, and a uniform +1 or −1 points to the count rule. With banker's rounding, only half-tie bars fail (7 of 10,790 on NQ).
- **`ringN` fails:** the push gate (513, engine, na skipped), the ring including the current bar, or the slot index.
- **`flags` fails on the cell bit:** the static clause (TF ≤ 900 s, H = 60, root list) or the lvr na test.

## 5. Known differences (each one named, so it can be triaged)

| # | Difference | Size | Resolution |
|---|---|---|---|
| D1 | **MATH F-33** says the per-bar count uses `array.binary_search_leftmost`. ARCH §8.4 (RT_pine P-5) and DOL §9 / AI-6 use `binary_search_rightmost` plus the equality fix. Per the docs (ARR line 84), leftmost returns the first equal index, so `leftmost + 1` undercounts ties | twin variant on ES 5m 8,000: 22 DS side-bars differ; 0 on NQ | ARCH wins; `draw_score_mirror(search="leftmost")` reproduces the defect exactly (test) |
| D2 | **E3's full-precision fit** (1.54828, −1.05274, −0.17424, −0.57329, side −0.00719, on pool rows already inside 0.25-6 ATR) vs ARCH's rounded coefficients, side term 0, evaluated at d̃ | max \|Δp\| on the band, lvr ∈ [−0.5, 0.5]: 1.0e-4 (side 0), 1.9e-3 (side ±1) | ARCH's rounded constants are the contract; `research_full_curve` keeps E3's form for triage |
| D3 | **Φ:** `apex_math_reference.p0` uses the exact erfc; MATH F-28 says Pine's `f_phi` is the NR erfc (\|Φ_NR − Φ\| ≤ 4.2e-8) | p₀ differs by up to 8.3e-8 (> the 1e-9 gate) | default `phi: nr` (what the Pine computes); `phi: exact` equals MREF to the last bit (test) |
| D4 | **η\* in the RESEARCH cell:** MATH F-33 "η directly" vs DOL §9 logit(clamp(pPrior)) | ≤ 1e-12 (test) | both pass; default `eta_form: arch` |
| D5 | **v2 `f_pot`** caps at 0.95 and takes a per-bar σ (MATH AI-4). ARCH/RT_pine P-4 require the new uncapped `f_p0`. The cap binds for d < 0.3036 at H = 60 (EX-25) | NQ 1h: 123 bars with pUp > 0.95. A capped twin fails `check` (p mismatches, `unit` = 1); the sigma-twice fault also fails (test) | ARCH wins |
| D6 | **Naming:** the S10 card's interface list uses `etaUp`/`etaDn` for ETA50 per side. The logit exports are therefore `logitUp`/`logitDn`, and ETA50 is the packed `eta50` | — | naming only |
| D7 | **DOCS-SILENT choices** (defaults justified in the module docstring): | — | the defaults are ARCH's definitions |
| | • `ds_count: raw`, the count #{x ≤ v} on doubles. Whether `binary_search_*` rounds like the operators is DOCS-SILENT. Pine's equality fix with a nine-digit `<=` would differ on 0 bars of every run; near ties are 0 except BTC 2012 at full precision | | |
| | • `compare: tv9` (nine-digit operator rounding) vs raw: 0 differing bars for lead, Approaching, ETA50 and the band, on every run | | |
| | • `ring_window: bars` ("the last 500 confirmed bars" = bar_index in [t−499, t]) vs `engine` (the last 500 engine bars): identical while the engine runs on every bar after warm-up, which it does on the lab | | |
| | • `ds_round: half_up` (`math.round` ties up, MATHD 312; `100.0*c/n` is exact at .5): 12-26 half-tie side-bars per run, 7 of which would round differently under banker's rounding on NQ | | |
| | • the ring includes bar t (MATH F-33 "[spec-fill on the order]"); excluding it changes DS on 976 side-bars on ES 5m 8,000 | | |
| D8 | **Slot staleness.** If the engine skips a bar after warm-up, the Pine slot ring keeps that slot's value from 500 bars earlier, while "the last 500 confirmed bars" drops it | none on the lab: dataOK fails only before bar 13 (15 on BTC 2012) | a `ringN` mismatch after an engine gap: triage with `ring_window: engine` (test `test_slot_staleness_after_an_engine_gap`) |
| D9 | **Milestone T5** ("DS identical after 513 + 500 bars"): exact on NONE charts, because the logits depend on ATR14, whose RMA seed has fully decayed. On RESEARCH charts, lvr's ATR100 RMA seed decays as 0.99ⁿ; at bar 1013 of a later start, the logit still differs by about 1e-5 | NQ 1h and BTC: 0 differing DS bars after bar 1013 for skip 250 and 1000; logits bit-identical. ES 5m: skip 250 → 10 bars (last 1348), skip 500 → 1 bar (1098), skip ≥ 1000 → 0 (logits still differ by 2e-6 to 8e-6 at bar 1013) | the T5 run on ES should use skip ≥ 1000, or compare from bar 1349. Same mechanism for any lvr consumer |
| D10 | **PineTS precision** (section 2.3 items 1-3) | p 1.5e-10; logits 3.7e-9 (0.16 of tolerance); BTC 2012 d 2.8e-8 vs full-precision compute | gates as in section 4 |


### Design rulings that fix the governing setting (ARCH §20.2, 2026-12-06)

| Ruling | Governing setting |
|---|---|
| **R-18** η\*, count, window, rounding | **`eta_form` "dol"** (logit of the clamped pPrior in both cells; within 1e-12 of "arch", D4); `ds_count` raw with `binary_search_rightmost` + the equality fix (D1: MATH F-33 corrected); `ring_window` "bars", a skipped engine bar's slot emptied (D8); `ds_round` half_up; the ring includes bar t |
| **R-24** milestone T5 (D9) | NONE charts: DS identical after 513 + 500 bars; RESEARCH charts: from bar 1,349 of the later run (ES 5m: skip ≥ 1,000) |
| **R-16** retention | the incumbent is retained while `st` ∈ {4, 5, 6, 11} and 0 ≤ d ≤ 6.6, **d = 0 included** |
| **R-23** challenger | MATH F-30b states it as a pure function, and S10 exports the rank-1 key and `pPrior` per side. This reference gains `challenger_step` and a replay check (the residual of section 9) |
| **R-37** constant | p₀ crosses 0.5 at 0.42156·√H |
| **R-22** prior cell | evaluated per bar (lvr na → p₀ on that bar, flip counted, ring kept) |

Code follow-ups: `ref_s10_prior.py` default `eta_form` → "dol"; add `challenger_step(incumbent, cand, chKey, ch, nCh)` and a replay check over the exported T sequence.

## 6. Recorded runs (2026-12-05; PineTS 0.13.1)

File hashes (first 12 hex characters of SHA-256): `refcommon.py` 6ffb6412b558, `ref_s3_atr.py` e726e343cb63, `compare_pinets.py` 827722ea2e67, `run_pinets.mjs` 1fda93bd9a77, twin `s10_probe.pine` 15ad1f33140c.

### Inputs

| Dataset | Rows (file) | Runs | SHA-256 |
|---|---|---|---|
| `NQ_1h.csv.gz` | 6,271 (2025-03-21T17:00 to 2026-04-15T22:00 UTC) | all; `--bars 6267` | `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74` |
| `ES_5m.csv.gz` | 16,786 (2026-01-20T15:55 to 2026-04-15T23:25) | `--bars 8000` (to 2026-03-02T19:30); `--skip 8786` (from 2026-03-05T16:05); all | `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c` |
| `BTC_1h.csv.gz` | 130,206 | `--bars 8000` (2012-01-01T00:00 to 2012-11-29T07:00); `--skip 122206` (2025-12-15T08:00 to 2026-11-29T03:00) | `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f` |

### Key statistics (`compute`, surrogate stream, default parameters; warm = engine bars ≥ 513)

| | NQ 1h (all) | ES 5m b8000 | ES 5m last 8000 | ES 5m (all) | BTC 2012 b8000 | BTC last 8000 |
|---|---|---|---|---|---|---|
| class / H / cell | EQIDX / 60 / NONE | EQIDX / 60 / RESEARCH | EQIDX / 60 / RESEARCH | EQIDX / 60 / RESEARCH | CRYPTO / 60 / NONE | CRYPTO / 60 / NONE |
| RESEARCH bars (from bar 99) | 0 | 7,901 | 7,901 | 16,687 | 0 | 0 |
| first engine bar / warm engine bars | 13 / 5,758 | 13 / 7,487 | 13 / 7,487 | 13 / 16,273 | 15 / 7,487 | 13 / 7,487 |
| share of warm bars with T+ / T− | .934 / .957 | .938 / .958 | .953 / .952 | .946 / .953 | .806 / .791 | .967 / .964 |
| median d (T+ / T−), ATR | 1.52 / 1.99 | 1.55 / 1.79 | 1.63 / 1.64 | 1.60 / 1.70 | 1.89 / 2.44 | 1.61 / 1.66 |
| median pPrior (T+ / T−) | .754 / .680 | .753 / .718 | .742 / .737 | .745 / .729 | .696 / .615 | .739 / .732 |
| DS bars up / down | 5,327 / 5,463 | 6,973 / 7,123 | 7,083 / 7,080 | 15,342 / 15,465 | 5,958 / 5,898 | 7,195 / 7,164 |
| mean DS up / down | 54.5 / 45.4 | 52.1 / 47.8 | 50.8 / 49.7 | 51.2 / 49.0 | 55.7 / 45.6 | 50.5 / 49.8 |
| first bar with ringN ≥ 100; max ringN | 570; 980 | 564; 974 | 562; 990 | 564; 990 | 629; 965 | 563; 985 |
| exact-tie / near-tie / half-tie side-bars | 8 / 0 / 13 | 184 / 0 / 12 | 160 / 0 / 20 | 354 / 0 / 26 | 284 / 151 / 25 | 4 / 0 / 20 |
| rank violations; unit fails | 0; 0 | 0; 0 | 0; 0 | 0; 0 | 0; 0 | 0; 0 |
| leadSide share −1 / 0 / +1 | .441 / .010 / .548 | .465 / .019 / .516 | .486 / .015 / .499 | .478 / .016 / .505 | .366 / .123 / .511 | .489 / .006 / .505 |
| Approaching share up / down | .799 / .752 | .824 / .833 | .848 / .843 | .835 / .838 | .615 / .539 | .826 / .839 |
| ETA50 (up): 5 / 10 / 20 / 40 / 60 / >120 bars | 1566 / 769 / 931 / 923 / 412 / 218 | 1937 / 1062 / 1198 / 1270 / 629 / 223 | 1833 / 1061 / 1261 / 1383 / 675 / 188 | 4056 / 2298 / 2683 / 2904 / 1440 / 456 | 1448 / 669 / 892 / 1058 / 541 / 522 | 1860 / 1132 / 1232 / 1283 / 678 / 257 |
| raw-vs-nine-digit differing bars (lead, appr, ETA50, band) | 0 | 0 | 0 | 0 | 0 | 0 |
| last-bar race (Π↑ / Π↓ / N) | T+ missing | T+ missing | .5333 / .4667 / 1e-15 | .5333 / .4667 / 1e-15 | T+ missing | .2841 / .7159 / 2e-11 |

### The twin through `check` (`tests/fixtures/s10_probe.pine` in PineTS)

| Run | `check` | Parity values (9 columns) | max \|Δp\| | logits: max \|Δη\| (err/tol) | DS side-bars; exact ties | race gate |
|---|---|---|---|---|---|---|
| NQ 1h, all 6,271 | **PASS** | 56,439, 0 mismatches | 1.5e-10 | 3.6e-9 (0.16) | 10,790; 8 | na / na |
| NQ 1h `--bars 6267` | PASS | 56,403, 0 | 1.5e-10 | 3.6e-9 (0.16) | 10,786; 8 | 0.8075757088 = ref |
| ES 5m `--bars 8000` | **PASS** | 72,000, 0 | 1.5e-10 | 2.1e-9 (0.15) | 14,096; 184 | na / na |
| ES 5m `--skip 8786` | PASS (also via `export-csv` → CSV check) | 72,000, 0 | 1.5e-10 | 2.5e-9 (0.15) | 14,163; 160 | 0.5333333333 = ref |
| BTC 1h `--bars 8000` (2012) | **PASS** (chain info: 1 DS bar, item 2.3-2) | 72,000, 0 | 1.5e-10 | 3.7e-9 (0.16) | 11,856; 579 | na / na |
| BTC 1h `--skip 122206` | PASS | 72,000, 0 | 1.5e-10 | 3.4e-9 (0.16) | 14,359; 4 | 0.2840776699 = ref |

### The twin against `compute` (compare_pinets, 16 columns incl. kUp/kDn, floats 1e-9, rest exact)

MATCH on NQ 1h (100,336 values), NQ `--bars 6267`, ES 5m `--bars 8000` (128,000), ES 5m `--skip 8786` and BTC `--skip 122206`. BTC 2012 `--bars 8000` MATCHes only with the named PineTS precision divergence. The default compute differs in d on 1,444 bars (2.8e-8 relative). With `lvr_source: p10`, d, p and lvr match (5e-11, 1.6e-10, 5e-11), and DS differs on 21 side-bars, all at full-precision near ties (section 2.3 items 2-3).

### Negative controls (tests; each one must and does fail)

| Fault | Where | Result |
|---|---|---|
| twin with `math.min(0.95, …)` in `f_p0` | PineTS, NQ 1h 1,500 bars | exit 1: p mismatches; `unit` = 1 (U3) |
| twin counting with `binary_search_leftmost + 1` | PineTS, ES 5m 8,000 | exit 1: DS mismatches = 22 side-bars, as predicted by `draw_score_mirror(search="leftmost")` |
| export with p capped at 0.95 (and its logits) | synthetic, NQ 1h | exit 1 (p parity, logit gate) |
| σ scaled by √H twice (p₀(d, H²)) | synthetic, NQ 1h | exit 1 |
| banker's rounding | synthetic, NQ 1h | exit 1, exactly the 7 half-tie side-bars |
| ring without the current bar | synthetic, NQ 1h | exit 1 |
| `rankViol` ≠ 0, DS = 101, `unit` = 1 | synthetic, NQ 1h | exit 1 (parity; range gate for 101) |
| logit off by 1.5× its tolerance (0.9× passes) | synthetic, NQ 1h | exit 1 / exit 0 |
| `dsDn` plot missing | synthetic | exit 2 (cannot check) |

## 7. Tests

`$PY $R/tests/test_ref_s10_prior.py -v` runs 43 tests in about 60 s, in five groups:

1. **Formulas against the documents:**
   - the four unit asserts (with NR and exact Φ);
   - the MATH examples: EX-02 (p₀ table and crossings), EX-03 (RESEARCH table, band edges, turning point 0.0485), EX-04 (crossings at lvr ±0.3, d_app), EX-06 (race triple, (1.8, 2.1, 60), edges, the H → ∞ limit, survival), EX-12 (ETA50 incl. "> 120" at 4.618), EX-25 (the 0.3036 cap point; p₀ ≤ 0.971);
   - the clamp in both cells; strict monotonicity on the band (rank = distance order); the prior cell; Auto H and the per-H constants vs MREF;
   - leadSide and Approaching with nine-digit operators; the flags round trip;
   - bit agreement with `apex_math_reference.py` (p₀ exact, NR Φ, the RESEARCH curve, Π, N, ETA50); the NR-vs-exact gap; E3's full coefficients (equal to the E3 JSON; gap 1.0e-4 / 1.9e-3); the two logit forms.
2. **Draw Score:**
   - the documented `binary_search_leftmost`/`_rightmost` returns, the count with the equality fix, the nine-digit fix, ties-up rounding, EX-17 (87 / 73 / 52 / 18);
   - a 7-bar ring worked by hand (with and without the current bar, `ds_min`);
   - brute force = sorted-mirror emulation on tie-heavy random streams, where leftmost differs, and matches only without ties;
   - warm-up 513, the first DS at 562, ring 1000 from bar 1012, the engine window, slot staleness.
3. **Data lab:**
   - NQ 1h statistics (section 6) and its SHA-256;
   - a 3,000-bar prefix equals the full run;
   - the T5 start-point prediction (D9);
   - the ES RESEARCH cell from bar 99;
   - surrogate tie rules, and the CLI with its sidecar.
4. **`check` on synthetic exports:** perfect JSON and CSV round trip pass on NQ 1h and ES 5m; every fault in the table above fails as stated.
5. **PineTS:**
   - the twin passes `check` and equals `compute` on NQ 1h (1,500 bars) and ES 5m (8,000);
   - the two twin negative controls fail as predicted.

Groups 3-5 are skipped, with a reason, when a data file, node or the harness is missing.

## 8. Library API (for SUT-R)

- **Prior:** `erfc_nr`, `f_phi`, `f_p0`, `clamp_d`, `eta_research`, `sigmoid`, `logit_clamped`, `f_pPrior`, `f_eta`, `research_full_curve`, `prior_cell_static`, `prior_cell`.
- **Horizon:** `auto_horizon`, `resolve_horizon` (Auto, and 5/10 → 20 outside Custom), `derived_constants` (S_p, W_g, W_cal, d_app, the p₀ half distance), `d_half`.
- **Display:** `lead_side`, `approaching`, `eta50`, `eta50_code`, `pack_eta50`, `pack_flags`, `unpack_flags`; the race functions `race_pi`, `race_triple`, `survival`.
- **Draw Score:**
  - `bs_leftmost` and `bs_rightmost` (the docs' semantics); `count_le`, `ds_round`;
  - `draw_score_bruteforce`, the card's check, with tie diagnostics;
  - `draw_score_mirror`, the Pine algorithm, with `search="leftmost"` for the defect.
- **Surrogate:** `surrogate_pool`, `select_best`.
- **Runs:** `unit_asserts`; `compute(df, tf_ms, symbol, params)`, `summarize`; `load_export`, `reference_from_export`, `check`, `export_csv`.
- **Constants:**
  - formula constants: `SIGMA1`, `RESEARCH`, `RESEARCH_E3_FULL`, `D_LO`/`D_HI`, `H_GRID`, `H_CUSTOM`, `ETA_GRID`, `TOL_REL`;
  - parameters: `PARAMS`;
  - export contract: `EXPORT_SPEC`, `PLOT_MAP`, `OPTIONAL_PLOT_MAP`, `GATED`, `EXACT`.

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
- **Residual (not a defect of the gate):** the challenger rule (FAST 1 / BALANCED 2, Classic 2-bar) and the retention band choose *which* target is exported. The check accepts any target by design (section 1). SUT-R (Phase 6) still needs a pure-function challenger, which is not in this module.
