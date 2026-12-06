# ref_s15_o7 · usage card (BUILD_PLAN S15 behavioural reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s15_o7.py`. It is a library and a CLI:
  - `compute` (default) runs the O7 engine, the three ledgers, the placebo and the verdict on a data-lab file, with a surrogate marker stream or a marker CSV;
  - `check` is the S15 O7-parity acceptance on a PineTS run;
  - `extract` turns the alert stream into canonical CSVs;
  - `startpoint` compares placebo sides across start points;
  - `scan-text` applies the tooltip and alert text rules;
  - `hash` prints F-65 sides and the EX-27 statistics.
- **Tests:** `tests/test_ref_s15_o7.py` (35 tests, about 4 s).
- **For:**
  - the S15 step writer (BUILD_PLAN S15, M23 ledgers, placebo, verdict, marker text);
  - Phase 6 SUT-R (VALIDATION_PLAN §1.1).
- **Written:** 2026-12-06 by the S15 test-support agent (BUILD_PLAN process rule 6).
- **Independence:** written only from these sources:
  - ARCH §12 (whole; §12.7-§12.8 above all), §4.2 (E0, E14), §6.1, §6.4, §7.3 L-PCT, §10.4, §11.1, §17.3, and both red-team sections (RT_math M-5, M-6, M-8, M-25, M-26; RT_pine);
  - MATH F-63…F-67, AI-9, AI-10, §A8, EX-09, EX-19, EX-20, EX-27, EX-28, EX-30;
  - VALIDATION_PLAN §1 and P6-M1/P6-M2;
  - the E17 report (T6) and code (`e17core.trade`, `e17run.py`);
  - `E16_setups/r10/r10_resim.py` (the R10 independent engine);
  - `apex_math_reference.py` and its printed output;
  - the Pine docs mirror (`str.tostring` formats, `alert()`, `array.median`);
  - `refcommon.py`, `compare_pinets.py`, `ref_s12_calib.py` (shared block constants and u(v)) and `run_pinets.mjs`.

  It never reads `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`.
- **Rule when documents differ:** ARCH wins over the experiment code. Section 5 lists each difference (D1-D17).

## 1. What the S15 card compares, and what this reference supplies

S14 (M23 signal state machine, which emits the markers) does not exist when this is written, so the O7 parity is **export-driven**:
- the Pine exports every ledger open (marker, mirror, placebo), every skipped placebo slot and every close, with the Pine's own outcome (the **ledger stream**, §2.1);
- `check` re-simulates every exported open with this engine, **from the exported levels and cost**, and compares the outcome bar by bar.

| S15 behavioural bullet | Reference side | Pine side |
|---|---|---|
| O7 parity: status, exit bar and net R of every marker and placebo trade equal an independent re-simulation of E17 T6's rules, on NQ 1h and ES 5m | `o7_trade` replays every exported open; `check` section `o7` | the M/R/P open records and their Z close records |
| marker records are built at the decision bar | `check` section `markers`: C = close[decision bar], A = ATR14[decision bar], T beyond C beyond I | M records |
| mirror per marker (F-64) | `check` section `mirror`: side −s, T′ = I, I′ = T, same C and c | R records (optional; derived when absent) |
| placebo every H bars, hashed direction, median geometry | `check` section `placebo`: one P or K record on every slot bar (τ mod H = 0, bar ≥ 513), side = F-65 hash of τ, C = close[slot], A = ATR14[slot], geo flag, T/I = C ± a·A, b·A | P and K records |
| the placebo direction sequence is identical across start points | `startpoint` over two runs with different `--skip` | the same stream |
| overlap-aware intervals; three-way verdict; no words before 30 markers and 20 blocks | `ledger_timeline` replays the rings and the verdict per bar; `check` section `plots` | the `PARITY S15 …` plots (§2.2) |
| tooltip text rules ("not a trade signal", "not an edge", the E17 T6 / E2 C3 / E16 sentences, "22", "H = 5, 20, 40, 120", no "32 of 32" / "32/32" / "all 32", no "%" outside R intervals, no verdict words while n_eff < 30) | `scan-text` | labels captured with `--drawings`, non-S15O alert messages |

The reference also supplies the statistics on real data with a **surrogate marker stream** (`compute`; section 6). The surrogate exercises the engine and the rings; it says nothing about which markers APEX will emit.

## 2. What S15 must add to the Pine

### 2.1 The ledger stream (alert transport)

Add a Debug input that is **off by default**, for example:

```pine
bool exportS15 = input.bool(false, "Export S15 ledger stream", group = "Debug")
```

On each bar that has ledger events, emit exactly one `alert(msg, alert.freq_all)`, and only when `exportS15` is on. PineTS records alerts on historical bars; TradingView never fires `alert()` historically, so the input costs nothing in normal use. Enable it with `--inputs '{"exportS15": true}'` (the key is the Pine variable name).

```
msg = "S15O|v1|" + str.tostring(bar_index) + "|" + rec + ";" + rec + ";" ...
Z,<role>,<bar0>,<status>,<fill>,<exit>,<netR>     a record that closed on this bar (role M, R or P; bar0 = its open bar)
M,<side>,<C>,<T>,<I>,<c>,<A>,<mode>               a marker opened on this bar (this bar = its emission bar)
R,<side>,<C>,<T>,<I>,<c>                          its mirror (optional but recommended)
P,<side>,<C>,<T>,<I>,<c>,<A>,<geo>                a placebo opened on this slot bar
K,<code>                                          this slot bar's placebo was skipped (counted)
```

Field rules:

| Field | Rule |
|---|---|
| `side` | +1 BUY, −1 SELL |
| `C` | the decision close: FAST close[t] on the emission bar t; BALANCED close[t] where the emission bar is t+1. Placebo: close of the slot bar |
| `T`, `I` | the record's target and stop **as the ledger stores them** (see §2.5) |
| `c` | the round-trip cost in price units the record carries (M22, at the decision bar); placebo: the cost at the slot bar; mirror: the marker's c |
| `A` | ATR14 of the decision bar (M) or the slot bar (P), `ta.atr(14)`; may be printed `NaN` (then not compared) |
| `mode` | 0 FAST, 1 BALANCED |
| `geo` | 1 median geometry (≥ 30 markers emitted at bars ≤ the slot bar), 0 default 2.0 / 1.9 ATR |
| `code` | the skip reason, a free-form int that is reported only (suggested: 1 data or ATR na, 2 permission Q/V, 3 horizon, 4 cost; the reference's surrogate uses 4) |
| `status` | 1 TARGET, 2 STOP, 3 TIME, 4 INVALID (no record for a trade still open at the end of the run) |
| `fill` | the entry price = open of the emission bar + 1 (also for INVALID) |
| `exit` | the exit price (T, I, an open on a gap, or the close at emission + H); `NaN` for INVALID |
| `netR` | (s·(exit − fill) − c)/S with S = abs(C − I) (mirror: abs(C − T)); `NaN` for INVALID |
| floats | `str.tostring(x, "#.################")` (16 fractional digits; na prints `NaN`) |
| ints | `str.tostring(i)` |

- A record is keyed by (role, open bar): at most one marker per bar (ARCH §12.2), one mirror per marker, one placebo per slot.
- Order within a message: the Z records (closes, ARCH §4.2 E14 order), then M, R, then P or K. The order is not checked; `format_alert_stream()` generates it and `parse_alert_stream()` reads it.
- An INVALID fill closes on the entry bar (emission + 1) with a Z record; it is counted, never enters a ring, and has no exit.
- Every slot bar (bar_index ≥ 513 and τ mod H = 0, τ = floor(time / (timeframe.in_seconds()·1000))) carries exactly one P or K record.
- **Size:** about 356 messages on NQ 1h and 834 on ES 5m with the surrogate stream (section 6).

### 2.2 The per-bar plots (titles, units, na rules)

These are transient parity plots, counted against the ARCH §16.2 plot limit (add them to `STEP_LOG.md`). Values are at the end of the bar, after that bar's closes and opens (E14 order). Bars are the run's 0-based `bar_index`.

| Column | Title | Unit / type | na rule, warm-up | Compare |
|---|---|---|---|---|
| `open` | `PARITY S15 open` | records opened and not closed, all roles (M, R, P), count; an INVALID fill counts on its emission bar only | 0 at first | exact |
| `nM` | `PARITY S15 nM` | marker ring size: closed valid marker records, ≤ 300 | 0 until the first marker closes | exact |
| `nP` | `PARITY S15 nP` | median-geometry (geo = 1) records in the placebo ring (ring ≤ 300) | 0 at first | exact |
| `G` | `PARITY S15 G` | distinct blocks holding ≥ 1 verdict record (marker ring + nP records) | 0 at first | exact |
| `dHat` | `PARITY S15 dHat` | Δ̂ = r̄_M − r̄_P, R **before costs** | **na unless nM ≥ 2, nP ≥ 2 and G ≥ 2** | 1e-9·max(1, \|x\|), na must match |
| `h` | `PARITY S15 h` | CS half-width u(n_M²·V̂_Δ)/n_M, R | as dHat | as dHat |
| `verdict` | `PARITY S15 verdict` | −1 none, 1 BEATS, 2 WORSE, 3 NO MATERIAL EDGE, 4 INCONCLUSIVE | −1 while dHat is na, n_eff,M < 30 or G < 20 | exact |
| `neffM` | `PARITY S15 neffM` | n_M / deff_M | **na while nM = 0** | 1e-9 |
| `inv` | `PARITY S15 inv` | cumulative INVALID fills, all roles | 0 at first | exact |
| `skip` | `PARITY S15 skip` | cumulative skipped placebo slots | 0 at first | exact |

A missing title is skipped (reported in `sections.plots`), so the plots can be added one at a time. The reference also computes, but `check` does not compare: `nPall`, `VD`, `lo`, `hi`, `mde`, the Here line (`hereN`, `hereK`, `hereMean`, `hereLo`, `hereHi`, `hereWlo`, `hereWhi`), the placebo line (`plN`, `plK`, `plMean`), the mirror line (`mirN`, `mirMean`), `invM`, `invP`, `slot` and `plSide`. They are in the `compute` CSV, which is useful when a mismatch needs triage.

### 2.3 Canonical CSVs

- **Records CSV** (`extract` writes it; `check --records` reads it): `role,bar,time,tau,side,C,T,I,c,A,mode,geo,pStatus,pExitBar,pFill,pExit,pNetR`, one row per exported open in stream order. `pStatus` is 0 while still open at the end of the run; `pExitBar` is −1 then. The slots go beside it as `<stem>.slots.csv.gz` (`bar,time,tau,status,code`; status 1 opened, 2 skipped). `check --records` refuses (exit 2) a CSV without the outcome columns.
- **Marker CSV** (`compute --markers` reads it): at least `bar,side,C,T,I,mode`, one row per emitted marker, `bar` = the emission bar. Optional `c` and `A`; when they are missing, `c` comes from the ARCH §11.1 BASE preset (m = 1) and `A` = ATR14 at the decision bar. A `role` column keeps only the M rows. This is the path for a marker list from any other source (a later S14 export, a hand list).
- Every CSV is gzip-deterministic and has a `.meta.json` beside it with the input and output SHA-256.

### 2.4 Formulas the reference implements (what `check` expects)

- **O7 trade** (MATH F-63, E17 `trade()`, R10 `engine()`), for a record opened at emission bar t with side s:
  - entry e = t + 1, fill = open[e]; INVALID when s·(fill − I) ≤ 0 or s·(T − fill) ≤ 0 (D1);
  - bars b = e … t + H; for b > e only (D2): s·(open[b] − I) ≤ 0 → STOP at open[b]; s·(open[b] − T) ≥ 0 → TARGET at open[b];
  - then STOP if low[b] ≤ I (BUY) / high[b] ≥ I (SELL), filled at I; else TARGET if high[b] ≥ T + tick (BUY) / low[b] ≤ T − tick (SELL), filled at T; the stop is tested first (a bar that trades both is a STOP, tie flag 1);
  - else TIME at close[t + H] (D3);
  - net R = (s·(exit − fill) − c)/S, gross R = s·(exit − fill)/S, S = abs(C − I) with C the decision close.
- **Mirror** (F-64): side −s, T′ = I, I′ = T, the same C and c, S′ = abs(C − T).
- **Placebo** (F-65, RT_math M-6):
  - slots: τ = floor(time / tf_ms), τ mod H = 0, bar_index ≥ 513 (D8);
  - side: x = τ mod 67,108,859; h1 = (x² + 12,345) mod P_h; h2 = (h1² + 54,321) mod P_h; side = +1 if h2 > 33,554,429 else −1 (every intermediate < 2⁵³; the int and float forms agree, tested);
  - geometry: a = median of abs(T − C)/A, b = median of abs(C − I)/A over the last 30 markers emitted at bars ≤ the slot bar, with A the marker's ATR at its decision bar; the even-count median is the mean of the two middle values (D7); fewer than 30 markers → a = 2.0, b = 1.9, geo = 0;
  - T = C + s·a·A, I = C − s·b·A with C = close and A = ATR14 of the slot bar; levels not rounded (D6).
- **Rings** (D9): 300 closed valid records per role, pushed in closing order (exit bar, then open order; open order within a bar is M, R, P); the oldest record leaves first.
- **Blocks** (D11): block = floor(τ_emit / W_blkτ), W_blkτ = ceil(W_blk / ρ), W_blk = max(2H, min(max(4H, B_d), W_cal/25)) floored at ceil(W_cal/250), W_cal = max(10,000, 1,300·S_p), S_p = max(1, round(H/12)), ρ = 0.68 CME, 1.0 crypto (the same constants as `ref_s12_calib.horizon_constants`; tested). NQ 1h H 60: W_blk 240, W_blkτ 353. ES 5m: 288, 424. BTC 1h: 240, 240.
- **Verdict** (F-67 as amended by RT_math M-5, M-25, M-26), on gross R (D10):
  - r̄_M over the marker ring, r̄_P over the nP records;
  - V̂_Δ = G/(G − 1)·Σ_g [(S_Mg − n_Mg·r̄_M)/n_M − (S_Pg − n_Pg·r̄_P)/n_P]², over the blocks of either ledger;
  - u(v) = √((v + 10)·ln((v + 10)/(10·0.05²))); h = u(n_M²·V̂_Δ)/n_M; CS = Δ̂ ± h; MDE = 0.02 + h + 0.84·√V̂_Δ;
  - deff_M = max(1, V̂_M / Σ(r − r̄_M)²), V̂_M the cluster variance of the marker sums over their own blocks; n_eff,M = n_M / deff_M (D12);
  - words only when n_eff,M ≥ 30 and G ≥ 20: BEATS lo > +0.02; WORSE hi < −0.02; NO MATERIAL EDGE lo > −0.02 and hi < +0.02; else INCONCLUSIVE (strict comparisons, D13).
- **Here line** (F-66, D14): "collecting" below 20 closed markers; k = TARGET exits of the ring, Wilson on (k/deff, n/deff); mean net R ± u(V)/n.

### 2.5 Harness facts and how to avoid false mismatches

1. **Export what the ledger stores.** PineTS 0.13.1 rounds every float stored by `var` reassignment, `array.set`/`push` (and so the fields of a stored `Trade`) to 10 decimals (`ref_s12_calib.md` §2.4). Build each M/R/P record from the values read back from the stored `Trade`, not from the local series used to create it. Otherwise a level printed before storing differs from the stored level by up to 5e-11, and the exit price at T or I then fails the exact price comparison. Placebo levels are not on the tick grid (D6), so this matters most there.
2. **Use the exported levels for nothing else.** `check` replays from the exported C, T, I and c, so the Pine's own geometry or cost need not match this reference's surrogate. The placebo T/I are additionally compared with C ± a·A, b·A from the exported marker geometry (tolerance 1e-9).
3. **`--bars` is the END index; `--skip` drops leading rows**, as for every reference. `check` takes the data path, skip, TF and ticker from the JSON meta and refuses a run whose data SHA-256 differs (exit 2).
4. **Ticks** come from the run_pinets.mjs preset: NQ and ES 0.25, BTC 0.01 (D15). Pass `--symbol` when the run used a custom `--symbol-info`.
5. **Text capture.** `--drawings` stores only the labels alive at the last bar. Labels deleted earlier (the label cap or explicit deletes) are not scanned; run `scan-text` on a run short enough to keep every marker label alive, or raise the label cap for the run.
6. **Cost:** `check` takes 0.4 s on NQ 1h and 0.9 s on ES 5m (Python side; the PineTS run is extra).

### 2.6 Static checks PineTS cannot make (grep or desk check)

- The tooltip builder uses the tested-record sentences as constants (BUILD_PLAN S15 Text); the E2 C3 sentence carries `[provisional]` while [P-E2] is pending.
- The alert short form (S16) reads "no positive net R in 32 cells, CI below 0 in 22"; `scan-text` checks the forbidden forms in any alert it sees.
- L-WORDS ("edge", "win rate", "accuracy" outside the verdict builder) is the linter's job, not this reference's.

## 3. Commands

Run these from the repository root with the Phase 5 venv. `out/` and `*.csv.gz` are git-ignored.

```bash
PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref
# 1. PineTS runs of the S15 script with the export on (H Auto = 60 on 1h and 5m; add --drawings for the text scan)
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz \
     --tf 60 --symbol NQ --inputs '{"exportS15": true}' --drawings --out $R/out/s15/nq1h.json --quiet
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data apex/validation/data/ES_5m.csv.gz \
     --tf 5 --symbol ES --inputs '{"exportS15": true}' --drawings --out $R/out/s15/es5m.json --quiet

# 2. the O7 parity (exit 0 PASS, 1 FAIL, 2 CANNOT COMPARE); H must equal the script's H
$PY $R/ref_s15_o7.py check --pinets $R/out/s15/nq1h.json --params '{"H": 60}' --report $R/out/s15/nq1h.check.json
$PY $R/ref_s15_o7.py check --pinets $R/out/s15/es5m.json --params '{"H": 60}' --report $R/out/s15/es5m.check.json
#    --out FILE.csv.gz       the replayed records (reference outcomes beside the Pine's) for triage
#    --records FILE.csv.gz   read a canonical records CSV instead of the alerts (slots from <stem>.slots.csv.gz or --slots)
#    --tol 1e-8              long PineTS runs if dHat/h/neffM drift (section 2.5 item 1)
#    --params '{"invalid_rule": "strict", "target_gap": "trade_through"}'   triage of D1/D2 only

# 3. placebo sides across start points: a second run with --skip, then compare
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz \
     --tf 60 --symbol NQ --skip 1200 --inputs '{"exportS15": true}' --out $R/out/s15/nq1h_s1200.json --quiet
$PY $R/ref_s15_o7.py startpoint --pinets $R/out/s15/nq1h.json $R/out/s15/nq1h_s1200.json

# 4. the text rules (needs --drawings in step 1); verdict words are checked against the replayed n_eff and G
$PY $R/ref_s15_o7.py scan-text --pinets $R/out/s15/nq1h.json --params '{"H": 60}'

# 5. the stream -> canonical CSVs
$PY $R/ref_s15_o7.py extract --pinets $R/out/s15/nq1h.json --out $R/out/s15/nq1h.records.csv.gz

# 6. the reference on the surrogate stream or a marker CSV (writes .csv.gz, .records/.slots .csv.gz, .summary.json)
$PY $R/ref_s15_o7.py --data NQ_1h                                   # BALANCED, H 60
$PY $R/ref_s15_o7.py --data ES_5m --params '{"mode": "FAST"}'
$PY $R/ref_s15_o7.py --data BTC_1h --bars 8000
$PY $R/ref_s15_o7.py --data NQ_1h --markers markers.csv            # bar,side,C,T,I,mode (section 2.3)
$PY $R/ref_s15_o7.py hash --ex27 --tau 5600000 5600060

# 7. self-tests (35 tests, about 4 s)
$PY -m unittest discover -s $R/tests -p 'test_ref_s15*'
```

`--params` keys are listed in `PARAMS` (JSON object or a file). The main ones:

| Key | Values (default first) |
|---|---|
| `H` | 60; any grid value (5, 10, 20, 40, 60, 80, 100, 120) |
| `mode` | `BALANCED`, `FAST` (compute only; check reads the mode per record) |
| `invalid_rule` | `at_or_beyond`, `strict` (D1) |
| `target_gap` | `at_or_beyond`, `trade_through` (D2) |
| `warm_bar` | 513 (D8) |
| `ring`, `geo_n`, `default_a`, `default_b` | 300, 30, 2.0, 1.9 |
| `round_levels` | `false` (D6) |
| `W_cal`, `rho_tpl` | Auto (D11) |
| `placebo_perm` | `surrogate`, `all`, `export` (D8; compute only) |
| `sur_*` | the surrogate stream (pivot lengths `[21]`, Approaching k 0.42156, bands, eject 15 ATR) |

## 4. Tolerances and gates

- **Exact (max difference 0):** every status, exit bar, fill price and exit price; every count (open, nM, nP, G, verdict code, inv, skip); slot bars, placebo sides, geo flags; marker C = close[decision bar]; the mirror construction.
- **Floats:** \|x_P − x_R\| ≤ 1e-9·max(1, \|x_R\|) (VALIDATION_PLAN §1) for net R, marker and placebo A, placebo T/I, and the per-bar dHat, h, neffM. The stream prints 16 decimals, so a literal 0 is not reachable for a printed net R; the report gives `max_abs_netR_diff` (5.6e-17 on the reference's own streams, section 6).
- **na:** must match exactly (dHat, h, neffM; INVALID fill's exit and net R).
- **PASS requires all of:**
  - a well-formed stream with 0 parse errors (no duplicate opens, ≤ 1 close per open, no orphan closes, one slot record per slot bar);
  - 0 mismatches in the sections markers, mirror, placebo, o7 and plots;
  - the run's data SHA-256 equal to the loaded data (else exit 2).
- **Reported only (never blocking):** a marker cost that is not the BASE preset × {1, 1.5} (`marker c not preset x {1, 1.5} (report)`); in `scan-text`, the E2 C3 dataset shares (D17); the K skip codes.
- **startpoint PASS:** every placebo open at a bar time common to two runs has the same side, and every side equals the F-65 hash.
- **scan-text PASS:** no violation outside the "(report)" category; exit 2 when the run has no label list (rerun with `--drawings`); a run whose stream has markers but no marker tooltip fails.

## 5. Known differences (each one named, so it can be triaged)

Each is a parameter where a choice exists; the module docstring has the full text.

| Id | Topic | This reference | Other source | Why |
|---|---|---|---|---|
| D1 | invalid fill | open **at** or beyond I or T is invalid | ARCH/E17 text: "already beyond" | E17 `trade()` and `r10_resim` code use ≤ 0, and ARCH says the fills are "E17 T6's exactly"; `invalid_rule: strict` for triage |
| D2 | gap exits | only on bars after the entry bar; target gap = open at or beyond T (no tick) | — | E17 `k > 1`, r10 `b > e`; `target_gap: trade_through` for triage |
| D3 | time exit | close of emission + H; the trade covers emission + 1 … emission + H | E17 C_{t+H}, r10 `e + H − 1` | identical for FAST and BALANCED k = 1 (tested against both) |
| D4 | cost | the record's c (M22, at the decision bar) | E17 charged a percent of the entry price | ARCH wins; `compute` uses the §11.1 BASE presets with m = 1 |
| D5 | data holes, data end | no cut; open at the end of data = PENDING | E17 `validk` dropped windows over holes; r10 exits at the last close | APEX runs through holes; a pending trade has no outcome yet |
| D6 | placebo levels | decision = emission = slot bar; entry O_{slot+1}; levels not tick-rounded | — | ARCH silent on rounding |
| D7 | "last 30 markers" | emitted at bars ≤ the slot bar, any fill status; even median = mean of the middle two | — | E14 opens markers before the placebo; PineTS `array.median` does this (docs silent) |
| D8 | slots and permission | slots from bar 513; permission from the export in `check`; surrogate CRR < 0.05 in `compute` | — | ARCH §4.2 E0 `warm` gates the placebo |
| D9 | rings | 300 closed valid records per role; closing order (exit bar, open order) | — | invalid fills are skipped and counted |
| D10 | verdict R | gross R = net R + c/S | ARCH §12.8 text "net R" | RT_math M-25 amendment |
| D11 | blocks | W_blk per F-48 with the RT_pine amendment, as S12 | — | shared with `ref_s12_calib` |
| D12 | n_eff,M | n_M / max(1, V̂_M / Σ(r − r̄)²) | — | VALIDATION P6-M1 |
| D13 | number gates | Δ̂, h need n_M ≥ 2, n_P ≥ 2, G ≥ 2; strict comparisons | — | EX-28 |
| D14 | Here line | "collecting" below 20 | — | ARCH §12.7 |
| D15 | tick | run_pinets.mjs preset | — | `syminfo.mintick` |
| D16 | surrogate BALANCED confirmation | close beyond C and neither level traded (BUY: high < T, low > I) | r10 `engine` uses high < T + tick | ARCH wording; affects the surrogate only (`check` never re-derives markers) |
| D17 | "%" in the E2 C3 bullet | ARCH §12.7's own mock-up prints "(53% NQ 5m, 20% BTC 1h)"; reported, not blocking | L-PCT and the S15 card forbid "%" outside R intervals | an ARCH-internal tension; the S15 writer should drop the shares or ask the lead |
| B1 | "max difference 0" for net R | exact for statuses, bars and prices; 1e-9·max(1, \|x\|) for net R | BUILD_PLAN S15 | a float printed with 16 decimals and stored by PineTS at 10 decimals cannot be compared literally |

Notes:
- The S15 card names "an anytime CS on block-aggregated marker − placebo **net** R". ARCH as amended (RT_math M-25) uses R before costs, because the marker and placebo costs differ by construction; the reference follows the amendment (D10).
- The surrogate marker stream is not ARCH's marker logic. Its role is to give the engine and the rings realistic inputs at a realistic rate (P6-M2). It uses persistent pivot pools of length 21 (16 markers per 1,000 bars on NQ 1h BALANCED); with lengths [3, 8] the rate was 6-9 times higher (89-139 per 1,000 bars), and with rolling extremes re-keyed every bar about 10 times higher.

## 6. Recorded runs (2026-12-06)

### Inputs

| Data | Rows used | SHA-256 of the file |
|---|---|---|
| `NQ_1h.csv.gz` | 6,271 (all) | `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74` |
| `ES_5m.csv.gz` | 16,786 (all) | `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c` |
| `BTC_1h.csv.gz` | 8,000 (`--bars 8000` of 130,206) | `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f` |

### Key statistics (`compute`, surrogate stream, H = 60, default parameters)

M = marker ledger, R = mirror, P = placebo. T/S/Ti/Inv = TARGET / STOP / TIME / INVALID. Net R in R units, after costs. The final columns are the ledger state at the last bar.

| Run | M opened (per 1,000 bars) | M T/S/Ti/Inv | M mean net R | R mean net R | P slots opened / skipped | P geo default / median | P share +1 | P mean net R | final nM / nP / G | Δ̂ [CS] (gross R) | MDE | verdict at end | bars with verdict words |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ 1h BALANCED | 92 (16.0) | 63/22/6/1 | −0.002 | −0.044 | 101 / 0 | 36 / 65 | 0.455 | −0.105 | 91 / 65 / 23 | +0.044 [−0.296, +0.385] | 0.455 | INCONCLUSIVE | 875 |
| NQ 1h FAST | 106 (18.4) | 70/27/9/0 | +0.031 | −0.041 | 101 / 0 | 31 / 70 | 0.455 | −0.140 | 106 / 70 / 24 | +0.079 [−0.277, +0.435] | 0.474 | INCONCLUSIVE | 1,097 |
| ES 5m BALANCED | 215 (13.2) | 144/43/28/0 | +0.017 | −0.157 | 216 / 56 | 9 / 207 | 0.477 | −0.046 | 215 / 206 / 51 | +0.060 [−0.116, +0.237] | 0.245 | INCONCLUSIVE | 10,020 |
| ES 5m FAST | 252 (15.5) | 158/57/37/0 | +0.036 | −0.211 | 220 / 52 | 7 / 213 | 0.468 | −0.063 | 252 / 212 / 51 | +0.097 [−0.089, +0.284] | 0.257 | INCONCLUSIVE | 10,029 |
| BTC 1h BALANCED (8,000 bars) | 37 (4.9) | 22/5/10/0 | −0.102 | +0.023 | 28 / 97 | 19 / 9 | 0.536 | −0.023 | 37 / 8 / 17 | −0.245 [−0.860, +0.369] | 0.804 | none (G 17 < 20) | 0 |
| BTC 1h FAST (8,000 bars) | 57 (7.6) | 32/10/15/0 | −0.092 | +0.094 | 44 / 81 | 14 / 30 | 0.545 | −0.074 | 57 / 29 / 20 | −0.024 [−0.377, +0.330] | 0.470 | INCONCLUSIVE | 44 |

Readings:
- Mean CRR (c/S) of the markers: 0.003 on NQ 1h, 0.025 on ES 5m, 0.026 on BTC 1h. The BTC placebo is skipped in 65-78% of slots by the surrogate cost rule (12.5 bp against 1.9 ATR); the Pine's own permission decides in `check`.
- The surrogate's median geometry is a ≈ 2.1-2.6, b ≈ 4.6-6.1 ATR, so its markers hit the target first in 56-69% of closes; that says nothing about APEX.
- No run reaches a verdict other than INCONCLUSIVE; the MDE (0.25-0.80 R) is far above the ±0.02 R materiality, as ARCH §12.8 expects at these sample sizes.
- At the last bar n_eff,M = n_M in every run (deff_M = 1): with W_blk 240-288 bars and markers about 60 bars apart, the marker R values are close to uncorrelated within blocks. During the runs deff_M exceeds 1 on 18% of NQ 1h FAST bars (n_eff/n ≥ 0.83), 61% of BTC BALANCED bars and 2.5% of BTC FAST bars (≥ 0.50), and never on ES 5m or NQ 1h BALANCED.
- Each run takes 0.9-1.9 s.

### The reference's own stream through `check` (the transport round trip)

`format_alert_stream` writes the surrogate records as an S15O stream inside a harness-shaped JSON; `check` parses it and replays every open.

| Run | Messages | M / R / P records | Mismatches | max \|Δ net R\| | Time |
|---|---|---|---|---|---|
| NQ 1h BALANCED / FAST | 356 / 369 | 92/92/101 and 106/106/101 | 0 / 0 | 5.6e-17 | 0.4 s |
| ES 5m BALANCED / FAST | 834 / 874 | 215/215/216 and 252/252/220 | 0 / 0 | 5.6e-17 | 0.9 s |
| BTC 1h (8,000) BALANCED / FAST | 222 / 264 | 37/37/28 and 57/57/44 | 0 / 0 | 5.6e-17 | 1.0 s |

- `startpoint`: NQ 1h full run against `--skip 1200`: 80 common placebo opens, 0 side mismatches. ES 5m full run against `--skip 4000`: 160 common, 0 mismatches.
- The CLI path (`check`, `extract`, `check --records`, `startpoint`) gives the same result (tested).
- This is a round trip of the reference's own stream, not a Pine run. S14/S15 do not exist yet, so no PineTS run of APEX has been checked. The transport is the one the S12 and S13 twins exercised through PineTS (`alert()`, `str.tostring(x, "#.################")`, `NaN` for na).

### Engine cross-checks (tests, NQ 1h, H = 20, 3,000 random trades; half the levels on the tick grid so touches are exact)

| Against | Cases | Result |
|---|---|---|
| E17 `e17core.trade` (the T6 kernel, loaded from source with `ast`, decorators dropped) | 1,855 events, 1,138 time exits, 7 invalid, 7 ties | identical status, exit bar, fill, exit price, tie flag |
| R10 `r10_resim.engine`, k = 0 (FAST) | 997 trades, 5 invalid | identical exit bar, fill, exit price |
| R10 `r10_resim.engine`, k = 1 (BALANCED) | 475 confirmed trades (523 unconfirmed) | identical |

### Negative controls (tests; each must and does fail)

| Planted fault | Caught as |
|---|---|
| one placebo side flipped | `placebo side != F-65 hash` (and `startpoint` exit 1) |
| one marker net R + 1e-6 | `M net R` |
| one placebo TARGET reported as TIME | `P status` |
| one marker C + 1 tick | `marker C != close[decision bar]` |
| one P record dropped from its slot bar | `slot bar without P or K record` |
| one mirror with T and I swapped | `mirror != (−s, T = I, I = T, same C, c)` |
| one marker close moved one bar later | `M exit bar` |
| one `PARITY S15 nM` value + 1 | `plot PARITY S15 nM` |
| a duplicated message | stream error (duplicate open / two closes) |
| a marker-only CSV given to `check --records` | exit 2 (no outcomes) |
| a run without `--drawings` given to `scan-text` | exit 2 |

## 7. Tests

`tests/test_ref_s15_o7.py`, 35 tests in four groups. The NQ 1h groups skip with a reason when the data file is missing.

1. **Closed forms:**
   - F-65 hash: the EX-27 statistics (share 0.507 / 0.503 / 0.500, lag-1 −0.008 / −0.000 / +0.012, longest run 14 / 14 / 13 at H = 20, 60, 120), the first 12 sides against `apex_math_examples.out.txt`, the vector form on 20,106 τ and the int and float forms on 3,106 of them (including P_h ± 50, 2P_h and 0), and the linear alternative's serial correlation (MATH AI-9);
   - u(v) EX-19 and equality with `ref_s12_calib.u_cs`; Wilson EX-20 and the §12.7 mock-up; EX-28 (V̂_Δ 0.00131, CS [−0.246, +0.289], MDE 0.318 with the 0.02 margin); EX-30; the mock-up half-width 0.57;
   - the verdict codes and both word gates; the block constants equal `ref_s12_calib.horizon_constants` for 8 H × 6 TF × 3 templates; the even median.
2. **O7 engine:** one-tick trade-through, stop by touch, the tie, gaps at the open (and the D2 alternative), invalid fills (and the D1 alternative), FAST and BALANCED time exits, SELL, PENDING, EX-09 (+0.816 R, −1.041 R); the E17 and R10 cross-checks above.
3. **Ledgers:** the mirror; placebo slots, hash, default vs median geometry, export permission; ring order, eviction, invalid fills outside the ring, default-geometry exclusion, the verdict gate; the surrogate's persistence, cooldown, BALANCED confirmation, geometry bands and cost rule.
4. **Transport and acceptance:** the stream round trip; `check` PASS on the reference's stream; the negative controls; the CLI (`check`, `extract`, `check --records`, `compute --markers` reproducing the marker and mirror ledgers, `scan-text` without drawings); `startpoint` across two start points with a planted flip; `scan-text` on ARCH's mock-up (PASS with the D17 report) and on six mutated tooltips (each FAIL), and the verdict-words gate.

## 8. Library API (for SUT-R)

- **Engine:** `o7_trade(o, h, l, cl, bar, side, T, I, cost, S, H, tick, *, invalid_rule, target_gap) -> dict` (status, entryBar, fill, exitBar, exit, tie, gap, grossR, netR); `simulate(df, opens, H, tick, ...)` adds S, CRR and the outcome columns to a table of opens.
- **Ledgers:** `mirror_opens(markers)`, `marker_geometry(markers) -> (a, b)`, `placebo_slots(times, tf_ms, H, warm_bar)`, `placebo_opens(df, A, markers, H, tf_ms, symbol, *, perm_mode, perm, ...) -> (opens, slots)`, `run_ledgers(df, markers, *, H, tf_ms, symbol, p, perm, A) -> {records, slots, timeline, consts, A, placebo_ref}`, `summarize(res, df, H)`.
- **Statistics:** `placebo_side(tau)` (int or array), `placebo_side_float(tau)`, `u_cs(v)`, `wilson(k, n)`, `median_pine(x, rule)`, `verdict_constants(H, tf_ms, template, W_cal, rho)`, `cluster_var(r, blk)`, `verdict_stats(rM, bM, rP, bP)`, `here_stats(status, netR, blk)`, `ledger_timeline(n_bars, recs, consts, *, slots, ring)`, `hash_quality(tau0, H, n)`.
- **Surrogate:** `surrogate_markers(df, A, H, symbol, *, mode, p)`.
- **Transport and acceptance:** `format_alert_stream(records, slots)`, `parse_alert_stream(alerts, times, tf_ms) -> (opens, slots, info)`, `records_from_plots(run, tf_ms, titles)` (a marker-only fallback: outcomes are reported, not compared), `check(run, df, *, H, tf_ms, symbol, p, tol, show, opens, slots) -> report` (`report["exit"]` 0/1/2), `startpoint(runs, tf_ms)`, `scan_text(items, neff_by_bar, G_by_bar)`, `text_items_from_run(run)`, `write_table(df, path, meta, schema)`.
- **Constants:** `PARAMS`, `SYMBOLS` (ARCH §11.1 presets and ticks), `TICKERID_TO_SYMBOL`, `PLOT_MAP`, `TIMELINE_COLUMNS`, `RECORD_COLUMNS`, the status codes `PENDING 0, TARGET 1, STOP 2, TIME 3, INVALID 4` and the verdict codes `V_NONE −1, V_BEATS 1, V_WORSE 2, V_NOMAT 3, V_INCONC 4`.
