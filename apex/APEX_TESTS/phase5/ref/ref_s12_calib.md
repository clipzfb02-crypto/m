# ref_s12_calib · usage card (BUILD_PLAN S12 behavioural reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s12_calib.py`. It is a library and a CLI:
  - `compute` (default) runs the whole chain on a surrogate stream;
  - `check` is the S12 acceptance on a PineTS run;
  - `extract` turns the alert stream into a CSV;
  - `skipdata` writes a data copy with skipped bars;
  - `stress`, `startpoint`, `consts` and `scan-pct` cover the remaining bullets.
- **Tests and twin:** `tests/test_ref_s12_calib.py` (39 tests) and the Pine twin `tests/fixtures/s12_probe.pine`.
- **For:**
  - the S12 step writer (BUILD_PLAN S12, M21 Calibration: S12a probes + blocks + OE50, S12b gate + intervals + readouts);
  - Phase 6 SUT-R (VALIDATION_PLAN §1.1).
- **Written:** 2026-12-06 by the S12 test-support agent (BUILD_PLAN process rule 6).
- **Independence:** written only from these sources:
  - ARCH §10 (whole), §2 principle 6, §3.3 E-1, §4.1, §4.2 E0/E2/E15, §6.1, §6.4, §7.1-§7.3, §13.6, §16.2, §17.3;
  - the red teams RT_pine P-1, P-2, P-3, P-10, P-17, P-18, P-20 and RT_math M-1, M-3, M-14, M-31;
  - MATH B12 (F-44…F-54), §A8, F-06, F-23, AI-2, AI-3, AI-8, AI-11, EX-18…EX-21;
  - FORECAST FI-1;
  - `apex_math_reference.py` and `rt_math_gate_sim.py` (used for cross-checks);
  - the E4 code `r4_online.py` and the E4 report §5.4, §6.3-§6.4;
  - the Pine docs mirror (`ta.highest`/`ta.lowest`, the operator rounding, `alert()`, int division in v6);
  - `refcommon.py`, `ref_s3_atr.py`, `ref_s6_sessions.py`, `ref_s9_vol.py` and `ref_s10_prior.py`.

  It never reads `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`.
- **Rule when documents differ:** ARCH wins. Section 5 lists each difference.

## 1. What the S12 card compares, and what this reference supplies

The candidate pool (S7/S8/S10) is not available to a reference written before S12, so the check is **export-driven**:
- the Pine exports every probe it issues and every outcome it records (the **probe stream**, §2.1);
- `check` then recomputes everything after the issue decision, from the bars and that stream:
  - the resolution bar, the outcome y, and the late and HOLE discards;
  - the block ring, the window and the running sums;
  - OE50 + PAV, and the pDisp frozen at issue;
  - the gate.

It recomputes the window in two independent ways:
- **path A** is the incremental ring with running sums, as ARCH §10.4 builds it;
- **path B** recomputes from the records directly. It derives per-block membership in closed form and sums each block from the records it holds, with no running sums.

The two must agree with each other and with the Pine plots.

| S12 acceptance bullet | What this reference does | Gate | Status (section 6) |
|---|---|---|---|
| y equals a Python brute force (max high / min low over (t0, t0+H]) for every probe on NQ 1h, 0 mismatches | `check` runs `resolve_probes` on the exported I records and compares the exported R/X records: resolution bar, status, y | exact, 0 mismatches | twin NQ 1h: 3,413 probes, 0 mismatches |
| per-bar n, k, S, V equal a recomputation from the exported probe stream (≤ 1e-9); this also checks the running sums against a full recompute | `PARITY S12 n/k/S/V` against path A (fed the exported outcomes) and path B | n, k exact; S, V 1e-9·max(1, \|x\|) | twin NQ 1h: S 4.3e-11, V 6.4e-11 |
| stress: Custom H = 5, W_cal = 20,000 on 4h and daily, no collection error, ring ≤ 253 | `stress`; `horizon_constants` over the whole input range | ring ≤ 253 blocks, ≤ 36,432 floats | BTC 4h reaches 253 of 253; BTC 1D 62; the range maximum is 253 |
| bars removed so the engine skips a resolution bar: late resolution with the shifted read matches the brute force | `skipdata` writes the data copy (open = NaN on chosen bars); `check` compares | as row 1 | twin: 21 late resolutions and 18 late (> 400) discards, 0 mismatches |
| no probe contributes before t0 + H | `contributes_before_t0_plus_H` over the exported records | exact 0 | 0 |
| "%" only where k4On is true or the number is R | `scan-pct` over `--drawings` labels and the alert messages | 0 violations | unit-tested (the twin draws no labels) |
| T5 start-point on NQL_1h, H = 20, skips 250/1,000 | `startpoint` gives the reference's own prediction; the harness run is the gate | pDisp identical from W_cal + H + 513 bars (+ ≤ one block); k4On, S, V, logit bins reported (R-39) | pDisp agrees from bar 10,565; k4On from bar 15,729, reported only: its identity needs 2·W_cal + H + 513 = 20,533 bars, more than the 16,488 of the later run (section 5, T5) |
| gate clause states over time on NQ 1h and BTC 1h (no threshold) | `compute` (surrogate) timeline; on the S12 script: optional `PARITY S12 gate` plot and Q records | report | section 6 |
| G5 IDENTICAL on pDisp/k4On | harness run, not this reference | — | — |

`compute` runs the same engine on a **surrogate probe stream**:
- the levels are rolling extremes of the previous bars (lookbacks 5…640);
- the prior is `ref_s10_prior.f_pPrior`;
- the tercile comes from `ref_s9_vol`, and sessions follow F-23.

It produces the real-data statistics. It says nothing about which levels APEX will probe.

## 2. What S12 must add to the Pine

### 2.1 The probe stream (alert transport)

Add a Debug input that is **off by default**, for example:

```pine
bool exportS12 = input.bool(false, "Export S12 probe stream", group = "Debug")
```

On each engine bar that has events, emit exactly one `alert(msg, alert.freq_all)`, and only when `exportS12` is on. Notes:
- PineTS records alerts on historical bars by default (`--alert-mode all`);
- TradingView never fires `alert()` historically, so the input costs nothing in normal use;
- enable it in runs with `--inputs '{"exportS12": true}'`, where the key is the Pine variable name.

```
msg = "S12P|v1|" + str.tostring(bar_index) + "|" + rec + ";" + rec + ";" ...
I,<side>,<b>,<P>,<d>,<pDisp>,<pPrior>,<g>,<s>,<role>   a probe issued on this bar (its bar0 = this bar)
R,<bar0>,<side>,<b>,<y>                               resolved and added to a block on this bar
X,<bar0>,<side>,<b>,<code>                            discarded on this bar: 1 = late (j' - H > 400), 2 = HOLE
O,<sh1>,<sh2>,...,<sh7>                               optional, recommended: the OE50 shifts after PAV, when updated
Q,<bits>,<k4On>,<deff>,<bhat>                         optional: the gate state, when updated (reported only)
```

Field rules:

| Field | Rule |
|---|---|
| `side` | +1 BSL (above), −1 SSL (below) |
| `b` | bucket 1-7 |
| `P` | level price |
| `d` | ATR distance used for the bucket |
| `pDisp` | the value frozen at issue (clamp(pPrior + shift_b, 0.01, 0.99)) |
| `pPrior` | the frozen prior |
| `g` | tercile at issue 0/1/2, or −1 if na |
| `s` | session bucket at issue: 0 Asia, 1 London, 2 NY, 3 other |
| `role` | 1 for the side's displayed target T_σ while it is eligible, else 0. In T_σ's bucket the probe is T_σ itself, also in a challenger period and when a nearer candidate is in that bucket; no role-1 probe while T_σ is none or outside [0.25, 6] (ARCH §20.2 R-20, R-64). The surrogate (`compute`) has no challenger, so there T_σ is the nearest probed level |
| `y` | 0 or 1 |
| `bits` | a + 2c + 4d + 8e + 16e′ + 32f, the ON thresholds |
| floats | `str.tostring(x, "#.################")` (16 fractional digits; exact for \|x\| ≥ 1, ±5e-17 below) |
| ints | `str.tostring(i)` |

A probe is identified by the key (bar0, side, b). This is unique because there is at most one probe per side and bucket per issue bar.

Order within a message: the R/X records (E2, in FIFO order), then O, then the I records (E15). This order is not checked, but it is what the twin emits. The format is generated by `format_alert_stream()` and parsed by `parse_alert_stream()`.

**Size:**
- at most 14 I records, ≤ 14 R/X records and one O, so about 2 KB per message;
- 2,060 messages on NQ 1h and 25,988 on BTC 1h (the twin);
- the harness JSON is 1 MB on NQ 1h and 22 MB on BTC 1h.

**Canonical probe CSV.** `extract` writes it and `check --probes` reads it. Columns:

`bar0,time0,tau0,side,b,key,P,d,pDisp,pPrior,g,s,role,resBar,status,y`

- one row per issued probe, in issue order;
- status: 0 kept, 1 late, 2 HOLE, −1 pending at the end of the run;
- y is −1 unless kept;
- `.meta.json` beside the CSV carries the input SHA-256 and the output SHA-256.

### 2.2 The per-bar plots (titles, units, na rules)

All of these are transient parity plots. The required four count against the ARCH §16.2 transient limit (31 through S11, 42 for S12-S19 under R-106; add them to `STEP_LOG.md`). Bars are the run's 0-based `bar_index`. Only engine bars (dataOK) are compared; on other bars the value is unspecified (the twin carries it).

**Tagged titles (S12-1, BUILD_PLAN S12 L435; 2026-12-17).** A listed title matches a plot whose title is either exactly the listed text or that text followed by a tag, i.e. the plot title's text before `" ["` equals the listed title. So the S12 script's tagged debug plots (ARCH §7.2 L-TAG: `PARITY S12 n [L1]`, `PARITY S12 k [L1]`, `PARITY S12 S [L2]`, `PARITY S12 V [L2]`, `PARITY S12 k4On [L4]`, `PARITY S12 <name> [tag]`) are read under the names below; an exact title wins over a tagged one, and two tagged titles with the same text are an error. The same rule serves `scan-pct`'s k4 titles. `--hole-from` and `--terc-from` still take the full title, tag included (exact match only).

| Name | Title (first found wins) | Unit / type | na rule, warm-up | Compare |
|---|---|---|---|---|
| `n` | `PARITY S12 n` **(required)** | window records, count | 0 until the first kept probe resolves (bar ≥ 513 + H) | exact |
| `k` | `PARITY S12 k` **(required)** | window hits, count | as n | exact |
| `S` | `PARITY S12 S` **(required)** | Σ(y − pDisp) over the window | as n | 1e-9·max(1, \|x\|) |
| `V` | `PARITY S12 V` **(required)** | G/(G−1)(ΣS_g² − 2ē ΣS_gN_g + ē² ΣN_g²), closed blocks, ē = S/n over the window | **na while G < 2 or n = 0** | 1e-9·max(1, \|x\|), na must match |
| `G` | `PARITY S12 G` | closed blocks in the window | 0 at first | exact |
| `nBlk` | `PARITY S12 nBlk` | blocks in the ring (open + closed) | 0 at first | exact |
| `pend` | `PARITY S12 pend` | pending FIFO size at the end of the bar | 0 at first | exact |
| `disc` | `PARITY S12 disc` | cumulative late + 1000 × cumulative HOLE discards | 0 at first | exact |
| `deff` | `PARITY S12 deff` | max(1, V/SV) | na with V | 1e-9 |
| `gateBits` | `PARITY S12 gate` | bits as in Q, value of the last update | 0 before the first update | exact (design-silent choices D5, D6 must match) |
| `k4On` | `K4 gate on [—]` (ARCH §13.6 #18) or `PARITY S12 k4On` | 0/1 | 0 at first | exact (same caveat) |
| HOLE flag (input) | any title, passed with `--hole-from` | 0/1 per bar | — | replaces the reference's HOLE flags; the own flags are compared and reported |

### 2.3 Formulas the reference implements (what `check` expects)

- **Issue (E15).** On an engine bar with bar_index ≥ 513 and τ mod S_p = 0:
  - τ = floor(time / tf_ms);
  - S_p = max(1, round(H/12)), with round half up;
  - at most one probe per side and bucket (the nearest Active candidate in it; in APEX, T_σ's bucket probes T_σ itself, challenger periods included: ARCH §20.2 R-20, R-64);
  - buckets: e_{b−1} ≤ d < e_b with edges {0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5, 6}; 6 belongs to bucket 7.
- **Resolve (E2, before issuing on the same bar).** On every engine bar, pop the FIFO head while bar_index − bar0 ≥ H, and set lag = bar_index − bar0 − H:
  1. lag > 400: discard with code 1 (checked first, D8);
  2. else, any HOLE flag on bars bar0+1 … bar0+H: discard with code 2. GAP is kept;
  3. else y = `hiH[lag] > P` (BSL) or `loH[lag] < P` (SSL). Strict: a touch is not a hit. hiH = `ta.highest(high, H)` and loH = `ta.lowest(low, H)` are computed at global scope. Set `max_bars_back` ≥ 401 for hiH, loH and the HOLE counter.

  The record goes to block floor(τ0 / W_blk_τ). The block is created on its first record; if the ring is full (B_max), the oldest block is evicted first.
- **Block stamps (D1, D7).** Only kept records touch a block: a late or HOLE discard never creates a block, moves its stamps or counts as an issue bar. firstIssueBar / lastIssueBar = the smallest / largest bar0 among the block's kept records; `distinct` (clause (a)) counts the different bar0 among them (every probe of one issue bar resolves on the same bar, so "bar0 differs from the previous record added to this block" is enough); span = max lastIssueBar − min firstIssueBar over the window's blocks.
- **Close.** A block is closed on the first engine bar with τ ≥ (idx+1)·W_blk_τ and no pending probe issued in it (the FIFO head's τ0 ≥ the block end). Then add [S_g², S_gN_g, N_g²] to the running sums.
- **Evict.** While the oldest block is closed and bar_index − lastIssueBar > W_cal, drop it: subtract its vector and terms.
- **Order on every engine bar** (ARCH §4.2 E2, then E15): resolve and add records → close → evict → slope refresh (τ mod 50 = 0) → OE50 + gate (if ≥ 1 record was added on this bar) → issue. So the gate on a τ mod 50 = 0 bar uses the slope refreshed on that bar, and the probes issued on a bar carry the shifts updated on it. The gate plots and Q records match only with this order.
- **OE50 (only on bars that added ≥ 1 record).**
  - shift_b = (K_b − E_b)/(50 + n_b);
  - then weighted PAV, non-increasing in b, with weights 50 + n_b; merge while the left pool is smaller;
  - pDisp at issue = clamp(pPrior + shift_b, 0.01, 0.99), with the shift after this bar's update.
- **Constants:**
  - W_cal = max(10,000, 1,300·S_p) or the input;
  - B_d = round(86,400/tf_s);
  - W_blk = max(2H, min(max(4H, B_d), W_cal/25)), floored at ceil(W_cal/250);
  - W_blk_τ = ceil(W_blk/ρ_tpl): ρ = 1.0 crypto, 0.68 CME, 0.71 FX, 0.19 RTH equities intraday, 0.71 daily 5-day markets, 1.0 weekly and above;
  - B_max = ceil(W_cal/W_blk) + 3;
  - pending bound 14·(ceil(H/S_p) + 1).
- **Gate (S12b):**
  - deff = max(1, V/SV);
  - u(v) = sqrt((v+10) ln((v+10)/(10·0.05²))), with v clipped at 0;
  - (a) k/deff ≥ 100 and (n−k)/deff ≥ 100, G ≥ 20, span ≥ 1,000 bars, ≥ 500 distinct issue bars;
  - (c), (e), (e′): |S_x|/n_x + u(V_x)/n_x ≤ 0.05, with V_x over the group's own block sums and ē_x = S_x/n_x over the window. (e) uses the tercile and (e′) the session bucket of the evaluation bar. (e′) applies only on charts ≤ 1h;
  - (d) b̂ ∈ [0.8, 1.25], refreshed on τ mod 50 = 0. b̂ comes from IRLS on 20 logit bins over [−4.595, 4.595], starting at (0, 1), stopping when |Δb| < 1e-6, and not passed after 25 iterations or with < 2 bins;
  - (f) holds unless N_sel/deff ≥ 30 and |S_sel|/N_sel − u(V_sel)/N_sel > 0.05;
  - OFF: (c), (e) or (e′) above 0.06, b̂ outside [0.75, 1.33], or (a) or (f) failing;
  - (g) per target: n_b/deff ≥ 150;
  - K4 interval: max(0.05, 1.96·sqrt(deff·p(1−p)/n_b));
  - ECE: Σ(n_k/n)|ȳ_k − p̄_k| over 10 bins, shown with ≥ 2,000 records over ≥ 1,000 bars;
  - drift audit: fires when |S0|/n − u(V0)/n > 0 and clears when |S0|/n < 0.01.

`tests/fixtures/s12_probe.pine` is a running twin of the S12a part (issue → resolve → blocks → OE50 + PAV → export) on a surrogate stream. It is not the APEX module: its prior is a stand-in line, its HOLE rule is the plain "dt" rule, and it uses g = −1, s = 3.

### 2.4 Harness facts found by running the twin

1. **PineTS 0.13.1 rounds every stored float to 10 decimals.** This applies to `var` reassignment and `array.set`/`push`; a plain series does not round. A probe measured it (`var x += 1/3` gives 0.3333333333); the code is PineTS `Context.precision()`: Math.round(x·1e10)/1e10 while |x|·1e10 < 2⁵³.
   - Running sums held in `var` or arrays therefore drift by about 1e-10 per update.
   - Measured drift on the twin:

     | Run | Records | Max rel S | Max rel V |
     |---|---|---|---|
     | NQ 1h (6,271 bars) | 3,413 | 4.3e-11 | 6.4e-11 |
     | BTC 1h (130,206 bars) | 85,970 | **6.6e-9** (1,713 bars over 1e-9) | 3.0e-11 |

   - Path A and path B agree with each other to 1.3e-12 on the same BTC stream, so this is PineTS, not the reference.
   - On long PineTS runs use `--tol 1e-8`. The triage option `--params '{"pinets_store_round": true}'` emulates the rounding in path A and brings BTC 1h to 1.0e-9 (10 bars at the line, from tie flips).
   - TradingView has no such rounding.
   - `d` read back from an array prints with 10 decimals for the same reason. pDisp shows a maximum \|Δ\| of 1.5e-10 against clamp(pPrior + shift).
2. **Skipped bars.**
   - `skipdata` blanks `open` (written as `NaN`), so dataOK is false. ATR and `ta.highest` are untouched, and the harness keeps the row.
   - An empty cell would parse as 0 in JS (`Number("")`), which is why `NaN` is written.
   - Mode `ohlc` also blanks high and low. It exercises `ta.highest`'s na rule: na highs are skipped and the window reaches further back, so the O(1) read can then differ from the brute force (reported as `y_bf_vs_o1`).
   - `--long-run 420` adds a run longer than 400 bars to produce late discards.
3. **`--bars` is the END index** and `--skip` drops leading rows (refcommon.load), as for every reference. `check` takes the data path, skip and TF from the JSON meta.
4. Cost:

   | Run | PineTS | `check` |
   |---|---|---|
   | twin NQ 1h | 1.7 s | 2.7 s |
   | twin BTC 1h | 36 s | 58 s |

   Path B is the slow part on long series.

### 2.5 Static checks PineTS cannot make (grep or desk check)

- `ta.highest(high, H)` / `ta.lowest(low, H)` sit at global scope. The resolution reads `hiH[lag]` with lag ≤ 400, and `max_bars_back` covers it.
- Periodic actions use τ (`tau % S_p`, `tau % 50`), never `bar_index` (principle 6).
- `for i = 0 to array.size(a) - 1` loops are guarded for size 0 (Pine counts down from 0 to −1).
- The block ring is one flat `float[]` with stride 144: 142 statistics plus the first and last issue bar (ARCH §6.1). B_max ≤ 253.
- No `%` in titles (L-PCT). K4 text `PoT 60b 64% ±6` appears only while `k4On`.
- `scan-pct` grammar (the runtime bullet): K4 `x% ±y` is allowed only on a bar where `k4On` = 1; R `x% [a-b]` is allowed, and its bracket may carry its own `%` (the range check `77% [58-89%]`, ARCH §9.3, §13.1); the band phrases `80% range`, `80% of closes` and `80% band` are allowed (BAND_TXT); any other `%` is a violation. An R number printed with `±` (the NKR branch of ARCH §7.3 `f_fmtProb`) reads as K4, so print R numbers in the §7.1 bracket grammar `51% [40-62] · n 80`.

## 3. Commands

Run these from the repository root with the Phase 5 venv. `out/` and `*.csv.gz` are git-ignored.

```bash
PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref
# 1. PineTS run of the S12 script with the export on (add --drawings for the % scan)
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data apex/validation/data/NQ_1h.csv.gz \
     --tf 60 --symbol NQ --inputs '{"exportS12": true}' --drawings --out $R/out/s12/nq1h.json --quiet

# 2. the behavioural acceptance (exit 0 MATCH, 1 MISMATCH); H must equal the script's (Auto: 60 on 1h, 20 on 15-30m)
$PY $R/ref_s12_calib.py check --pinets $R/out/s12/nq1h.json --params '{"H": 60}' --json $R/out/s12/nq1h.check.json
#    --hole-from "<title>"   use the script's own HOLE flag plot (the reference's own F-06 flags are reported beside it)
#    --probes FILE.csv.gz    read the stream from a canonical probe CSV instead of the alerts
#    --tol 1e-8              long PineTS runs (section 2.4 item 1)

# 3. the skipped-resolution run: write the data copy, run the script on it, check
$PY $R/ref_s12_calib.py skipdata --data NQ_1h --H 60 --out $R/out/s12/NQ_1h_skips.csv.gz \
     --n 10 --run-len 1,3,7 --long-run 420 --first 1500 --every 300
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $R/out/s12/NQ_1h_skips.csv.gz \
     --tf 60 --symbol NQ --inputs '{"exportS12": true}' --out $R/out/s12/nq1h_skips.json --quiet
$PY $R/ref_s12_calib.py check --pinets $R/out/s12/nq1h_skips.json --params '{"H": 60}'

# 4. the % scan (needs --drawings in step 1); the stream -> canonical CSV
$PY $R/ref_s12_calib.py scan-pct --pinets $R/out/s12/nq1h.json
$PY $R/ref_s12_calib.py extract --pinets $R/out/s12/nq1h.json --out $R/out/s12/nq1h.probes.csv.gz

# 5. the reference on the surrogate stream (statistics, gate timeline; writes .csv.gz, .probes.csv.gz, .summary.json)
$PY $R/ref_s12_calib.py --data NQ_1h                       # H Auto = 60
$PY $R/ref_s12_calib.py --data BTC_1h
$PY $R/ref_s12_calib.py --data NQL_1h --params '{"H": 20}'
# 6. stress, start-point prediction, the constants table
$PY $R/ref_s12_calib.py stress --data BTC_4h --params '{"H": 5, "W_cal": 20000}' --out $R/out/s12/stress_4h.json
$PY $R/ref_s12_calib.py stress --data BTC_1D --params '{"H": 5, "W_cal": 20000}' --out $R/out/s12/stress_1d.json
$PY $R/ref_s12_calib.py startpoint --data NQL_1h --params '{"H": 20}' --skips 250,1000 --out $R/out/s12/t5.json
$PY $R/ref_s12_calib.py consts [--W-cal 20000]

# 7. the twin end to end (what section 6 records)
node apex/validation/pine/run_pinets.mjs --script $R/tests/fixtures/s12_probe.pine --data apex/validation/data/NQ_1h.csv.gz \
     --tf 60 --symbol NQ --inputs '{"exportS12": true, "rhoIn": 0.68}' --out $R/out/s12/twin_nq1h.json --quiet
$PY $R/ref_s12_calib.py check --pinets $R/out/s12/twin_nq1h.json --params '{"H": 60, "hole_rule": "dt"}' \
     --hole-from "PARITY S12 hole"

# 8. self-tests (39 tests, about 50 s including two PineTS twin runs)
$PY -m unittest discover -s $R/tests -p 'test_ref_s12*'
```

`--params` keys are listed in `PARAMS`. Unknown keys are an error. The main ones:

| Key | Values (default first) |
|---|---|
| `H` | Auto |
| `W_cal` | 5,000-20,000 |
| `rho_tpl` | number |
| `compare` | `tv9` (docs operator rounding) or `raw` (PineTS) |
| `hole_rule` | `template`, `dt`, `none` |
| `late_first` | `true`/`false` |
| `update_on` | `resolution` or `every` |
| `slope_refresh` | `tau50`, `bar50`, `every` |
| `ebar_source` | `window` or `closed` |
| `pav` | `true`/`false` |
| `recompute_at_close` | `true`/`false` |
| `pinets_store_round` | `true`/`false` |

## 4. Tolerances and gates

- **Counts:** exact. This covers n, k, G, nBlk, pend, disc, the gate bits, k4On, statuses, resolution bars and y.
- **Floats:** \|x_P − x_R\| ≤ 1e-9·max(1, \|x_R\|) (VALIDATION_PLAN §1). This covers S, V, deff, the O-record shifts and pDisp against clamp(pPrior + shift_b) at issue. On long PineTS runs, use `--tol 1e-8` (section 2.4 item 1).
- **na:** must match exactly. V is na while G < 2.
- **Verdict (MATCH) requires all of the following:**
  - a well-formed stream with 0 parse errors;
  - every I record scheduled on an engine bar ≥ 513 with τ mod S_p = 0, with no duplicates, b = bucket(d), and pDisp within tolerance;
  - 0 status, resolution-bar and y mismatches against the brute force;
  - 0 records before t0 + H;
  - all required plots matching path A and path B;
  - path A = path B;
  - O records (if present) matching.
- **Reported only:** Q records, the optional gate plots, the clause shares, the ring and queue maxima.

## 5. Known differences (each one named, so it can be triaged)

**ARCH against the experiment code and the maths text (ARCH wins):**

| # | ARCH (implemented) | Other source |
|---|---|---|
| X1 | strict trade-through: high > P, low < P (O5/E3 A.0) | E4 `make_probes` used a touch (≥) |
| X2 | cohort-delayed resolution at bar0 + H, even after an early hit | E4 OE50 resolved at the touch bar |
| X3 | bounded block window over W_cal bars | E4 summed cumulatively |
| X4 | display clamp [0.01, 0.99] | E4 [1e-3, 1 − 1e-3] |
| X5 | first bucket edge 0.25 | E4 0.30 (A-20) |
| X6 | weighted PAV on the seven shifts (AI-2) | E4: none; first ARCH text: PAV on p_disp at the midpoints |
| X7 | GAP windows kept, HOLE windows discarded (FI-1, M-3) | MATH AI-8 first discarded both |
| X8 | B_max = ceil(W_cal/W_blk) **+ 3** with the floor W_blk ≥ ceil(W_cal/250) | **Closed 2026-12-06 (ARCH §20.2 R-40).** MATH F-48 and `apex_math_reference.B_max` used + 2 and no floor; both now carry + 3 and the floor, and the test compares B_max and W_blk exactly (the pre-R-40 print stays available as `M.B_max(..., floor=False, slack=2)`) |
| X9 | blocks keyed on τ0 // W_blk_τ | `rt_math_gate_sim.py` keys them on issue bar // W_blk. The test uses τ = bar, so the two agree |

The OFF upper slope bound is the literal 1.33 (ARCH table), not 1/0.75 = 1.333.

**Design-silent choices (each one is a PARAMS entry):**

| # | Choice (default) | Param |
|---|---|---|
| D1 | a block is created by its first resolved record; its bar stamps are the min/max issue bar of its records | — |
| D2 | closure on the first engine bar with τ ≥ end and no pending probe of the block, after the bar's resolutions | — |
| D3 | only closed blocks leave by the window rule; a full ring evicts its oldest block on creation | — |
| D4 | ē = S/n over the whole window; V over closed blocks; na while G < 2 | `ebar_source` |
| D5 | OE50 and the gate update on bars that added ≥ 1 record | `update_on` |
| D6 | slope refresh on τ mod 50 = 0, na until the first refresh | `slope_refresh` |
| D7 | span = max lastIssueBar − min firstIssueBar over the window blocks | — |
| D8 | late is tested before HOLE | `late_first` |
| D9 | logit bin = clamp(floor((x + 4.595)/0.4595), 0, 19) on the clamped p̂; probability bin = min(9, floor(10p̂)) | — |
| D10 | (e) fails while the tercile is na; (e′) only on charts ≤ 1h; (f) holds while N_sel/deff < 30 or V_sel is na; the drift audit is a latched readout | — |
| D11 | gate comparisons in raw doubles; hit rule and buckets follow `compare` | `compare` |
| D12 | an unknown template takes ρ_tpl = 1.0, and the hard guard (full-ring eviction) protects it | — |
| D13 | B_d = round(86,400/tf_s), the MATH spec-fill | — |

**T5 (BUILD_PLAN S12: "pDisp and k4On are identical for skips 250 and 1,000 once both runs hold ≥ W_cal + H + 513 bars").** The reference predicts pDisp agreement but not k4On agreement.
- **Prediction for pDisp: holds.** On NQL_1h at H = 20 (surrogate), the shifts and every pDisp (31,675 probes in the later run) agree from bar **10,565** of the later run. That is the ARCH figure of 10,533 plus 32 bars of block alignment.
- **Prediction for k4On: does not follow.** S, SV, V and the logit bins sum p̂ = pDisp as frozen at issue, so records issued before bar 10,565 carry the run's own earlier shifts. Those sums agree only after such records have left the window, about W_cal bars later.
- **Measured on this run:**
  - S, V and b̂ never agree within the 16,488-bar run;
  - k4On differs on 276 bars, the last at bar 15,728;
  - gate bits agree from 15,723.
- Report this to the S12 writer and the milestone gate: either read T5 for k4On as "after ≈ 2·W_cal + H + 513 bars", or declare k4On history-dependent.
- **Ruled 2026-12-06 (ARCH §20.2 R-39; BUILD_PLAN S12; VALIDATION_PLAN DEV-48).** How to read T5 now:
  - **gated:** `pDisp` (and the shifts) identical for skips 250 and 1,000 once both runs hold ≥ W_cal + H + 513 bars, plus at most one block of alignment. On NQL_1h at H = 20 that is bar 10,565 of the later run (`startpoint` → `probes.pDisp_agree_from_bar`; `arch_bars_needed` = 10,533 is the figure before alignment).
  - **reported, not gated:** `k4On`, S, SV, V, b̂ and the logit bins are history-dependent. Their identity is required only where both runs hold ≥ 2·W_cal + H + 513 bars before the compared window: 20,533 bars at H = 20 and 20,573 at H = 60 (W_cal = 10,000). Neither NQL_1h (16,488 bars in the later run) nor NQ_1h reaches that, so on the S12 data T5 reports these columns (`startpoint` → `columns`: k4On differs on 276 bars, the last at 15,728) and gates nothing on them.

**PineTS rounding.** See section 2.4 item 1.

**Path B assumption.** Path B assumes a block index is never re-created after a full-ring eviction of an **open** block. If one is, the path A = path B check flags it. This never occurred:
- every real run had 0 full-ring evictions;
- the forced test (ρ_tpl = 4) evicts closed blocks only.


### Design rulings that fix the governing setting (ARCH §20.2, 2026-12-06)

| Ruling | Governing setting |
|---|---|
| **R-39** milestone T5 | `pDisp` identical once both runs hold ≥ W_cal + H + 513 bars (+ ≤ one block; NQL_1h H = 20: from bar 10,565). `k4On`, S, V and the logit bins are declared history-dependent: reported, identity required only with ≥ 2·W_cal + H + 513 bars before the compared window (VALIDATION_PLAN DEV-48) |
| **R-40** constants and D-items | B_max = ⌈W_cal/W_blk⌉ + 3 with the ⌈W_cal/250⌉ floor (MATH F-48 corrected); the OFF slope bound is the literal 1.33; D1-D13 of section 5 are adopted as written; ring saturation (NQL H = 20: 128/128) and `k4On` flicker are reported |
| **R-20** probes | the nearest **eligible** candidate (states 4, 5, 6, 11) per side and bucket; role 1 = T_σ while eligible, challenger periods included (R-64, 2026-12-10: ARCH §10.2's "none during a challenger period" clause is deleted); `pDisp` with the O5 shift at b(d̃) |

## 6. Recorded runs (2026-12-06; PineTS 0.13.1, node v22.23.5)

**Rulings 2026-12-06 (R-39, R-40; re-run by the math-reference maintainer).**
- **What changed:** X8 is closed (R-40: `apex_math_reference` now has + 3 and the ⌈W_cal/250⌉ floor), the constants test compares exactly, and T5 is read as section 5 now states (R-39). In `ref_s12_calib.py` only two docstrings changed (X8, `startpoint`); its code is AST-identical to before, so every number below stands. R-37 does not touch this reference: it has no 0.42156 constant (the EM_H fallback is S11's).
- **Re-run** from the committed tree (base 9cd1e5f plus these edits): the four `compute` runs, both `stress` runs, `startpoint` and `consts` (default and `--W-cal 20000`) reproduce the earlier outputs bit for bit. NQ 1h H60 and NQL 1h H20 were run again on a6d2fec (after the ref_s10_prior rulings commit), with the same bytes.
  - Per-bar CSV SHA-256 at the default output names (gzip stores the file name): NQ 1h H60 `5ea5ce138542fd93…`, NQ 1h H20 `17ab77d5e1557016…`, NQL 1h H20 `0ec792906f4b7a07…`, BTC 1h H60 `221433dceb6da4f4…`.
  - The summary JSONs differ only in `input` and `timing` (the script hash); `t5.json` is equal.
  - The 38 tests pass, the two PineTS twin runs included (about 50 s).
- `consts` and `apex_math_reference.py` EX-21 now print the same B_max: 128 for H = 20 on 1h/4h, 253 for H ≤ 10 on 1h/4h (the floor binds at H = 5), and 253 at most over the whole input range.

### Inputs

| Data | Rows | SHA-256 | Span (UTC) |
|---|---|---|---|
| `NQ_1h.csv.gz` | 6,271 | `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74` | 2025-03-21 17:00 … 2026-04-15 22:00 |
| `NQL_1h.csv.gz` | 17,488 | `961545e399139a055e8b2156358500c5b0770bc6c51cf25f229b1ef18cf72557` | 2022-12-26 23:00 … 2025-12-12 01:00 |
| `BTC_1h.csv.gz` | 130,206 | `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f` | 2012-01-01 00:00 … 2026-11-29 03:00 |
| `BTC_4h.csv.gz` | 32,556 | `9757f9823f10cf1887110024e34fdc45c83986b5c16c97e94b31a060b526d1c1` | 2012-01-01 … 2026-11-29 |
| `BTC_1D.csv.gz` | 5,432 | `dbbd65f0a6ee9e713c7db30318a19d86447dd05d59850814d66b1221df13a2e3` | 2012-01-01 … 2026-11-29 |
| NQ_1h skip copy (`skipdata --n 10 --run-len 1,3,7 --long-run 420 --first 1500 --every 300`) | 6,271 | `9bf54b218093d546aec020f2bac037c65dce252ae8bc2501eec0e134e6776149` (454 bars blanked) | as NQ_1h |

### Key statistics (`compute`, surrogate stream, default parameters)

The constants per run:

| Run | S_p | W_blk / W_blk_τ | B_max | Engine bars | HOLE bars |
|---|---|---|---|---|---|
| NQ 1h H60 | 5 | 240 / 353 | 45 | 6,258 | 5 |
| NQ 1h H20 | 2 | 80 / 118 | 128 | 6,258 | 5 |
| NQL 1h H20 | 2 | 80 / 118 | 128 | 17,475 | 10 |
| BTC 1h H60 | 5 | 240 / 240 | 45 | 130,191 | 6 |
| BTC 4h H5 W20000 | 1 | 80 / 80 (floor binds) | 253 | 32,543 | 5 |
| BTC 1D H5 W20000 | 1 | 80 / 80 (floor binds) | 253 | 5,419 | 2 |

Probes and outcomes. No run had a late discard, so that column is left out. The pending bound is 182 at H = 60 and 154 at H = 20; at H = 5 it is 84.

| Run | Issued (per issue bar) | Kept / HOLE / pending | Hit rate vs mean pPrior / pDisp | Queue max |
|---|---|---|---|---|
| NQ 1h H60 | 4,522 (3.9) | 4,314 / 185 / 23 | 0.684 vs 0.605 / 0.676 | 75 |
| NQ 1h H20 | 11,494 (3.9) | 11,329 / 142 / 23 | 0.484 vs 0.416 / 0.487 | 70 |
| NQL 1h H20 | 33,681 (3.9) | 33,232 / 417 / 32 | 0.482 vs 0.424 / 0.479 | 75 |
| BTC 1h H60 | 116,152 (4.5) | 115,811 / 291 / 50 | 0.593 vs 0.616 / 0.593 | 88 |
| BTC 4h H5 W20000 | 143,331 (4.5) | 143,208 / 93 / 30 | 0.189 vs 0.207 / 0.188 | 44 |
| BTC 1D H5 W20000 | 21,619 (4.4) | 21,561 / 39 / 19 | 0.186 vs 0.201 / 0.185 | 43 |

The ring, and the window at the last bar:

| Run | Ring max / B_max (floats) | Evict window / full | n, k at end | S, V at end | deff at end | Path A = B, y BF = O(1) |
|---|---|---|---|---|---|---|
| NQ 1h H60 | 25 / 45 (3,600) | 0 / 0 | 4,314, 2,949 | 31.43, 4,636.0 | 6.13 | yes, 0 diff |
| NQ 1h H20 | 74 / 128 (10,656) | 0 / 0 | 11,329, 5,480 | −35.11, 11,614.8 | 5.70 | yes, 0 diff |
| NQL 1h H20 | 128 / 128 (18,432) | 88 / 0 | 19,788, 9,501 | 23.37, 18,560.0 | 5.23 | yes, 0 diff |
| BTC 1h H60 | 45 / 45 (6,480) | 499 / 0 | 8,412, 5,256 | 20.98, 9,507.9 | 5.90 | yes, 0 diff |
| BTC 4h H5 W20000 | **253 / 253 (36,432)** | 151 / 0 | 88,380, 17,922 | 921.73, 36,313.2 | 3.94 | yes, 0 diff |
| BTC 1D H5 W20000 | 62 / 253 (8,928) | 0 / 0 | 21,561, 4,002 | 5.77, 10,046.6 | 4.63 | yes, 0 diff |

The engine takes 1.4 s on NQ 1h H60, 37 s on BTC 1h and 43 s on BTC 4h H5; path B adds 0.7 s, 14 s and 4 s.

The PAV projection pools all seven buckets on every run: the raw shifts rise with b for the surrogate under p₀. Examples:
- NQ 1h H60: raw +0.027 … +0.134, PAV gives +0.072 everywhere;
- BTC 1h: raw −0.017 … +0.065, PAV gives +0.011.

### Gate clause states over time (surrogate stream; shares of gate updates; no pass threshold)

**NQ 1h, H = 60:**
- 1,092 updates;
- shares: (a) 0.19, (c) 0, (d) 0.07, (e) 0, (e′) 0, (f) 1.0, k4On 0;
- (a) is first true at bar 5,181, as n reaches about 3,700 with deff 6-10;
- b̂ is 0.70-0.77 (10th-90th percentile), so (d) fails after the first quarter;
- (e) never holds: the tercile is na or its group is too small;
- ECE at the end is 0.034 (floor 0.034).

**BTC 1h, H = 60:**
- 25,751 updates;
- shares: (a) 0.97, (c) 0.62, (d) 0.90, (e) 0.02, (e′) 0.40, (f) 1.0, k4On 0.016;
- first k4On at bar 25,761;
- deff is 3.0 / 4.6 / 6.5 (10th / 50th / 90th percentile); b̂ is 0.81 / 0.94 / 1.01;
- the drift audit fires on 47% of updates. That is the surrogate's p₀ miscalibration, read from S0;
- ECE at the end is 0.029 (floor 0.026).

Per eighth of the run:

| Bars | (a) | (c) | (d) | (e) | (e′) | k4On |
|---|---|---|---|---|---|---|
| 580-17,056 | 0.73 | 0 | 0.23 | 0 | 0 | 0 |
| 17,061-33,219 | 1 | 0.62 | 1 | 0.04 | 0.46 | 0.03 |
| 33,224-49,334 | 1 | 0.80 | 1 | 0 | 0.68 | 0 |
| 49,339-65,444 | 1 | 0.47 | 1 | 0.08 | 0.38 | 0.07 |
| 65,449-81,555 | 1 | 0.75 | 1 | 0.05 | 0.44 | 0.03 |
| 81,560-97,690 | 1 | 0.66 | 1 | 0.01 | 0.33 | 0.01 |
| 97,695-113,805 | 1 | 0.69 | 1 | 0.01 | 0.38 | 0.00 |
| 113,810-130,203 | 1 | 1 | 1 | 0.00 | 0.56 | 0.00 |

**NQL 1h, H = 20:**
- shares: (a) 0.91, (c) 0.78, (d) 0.96, (e) 0.21, (e′) 0.52, k4On 0.137;
- first k4On at bar 4,213.
- k4On switches 1,280 times (640 on, 640 off over 8,500 updates), and every switch coincides with a change of the evaluation bar's tercile or session bucket (verifier, 2026-12-06). (e)/(e′) are tested on the current cell, so K4 can come and go with the time of day. That is ARCH §10.5 as written, not a reference or Pine defect; it is reported for P6-P1 (availability and flicker).

(e) is the binding clause on the 1h runs. This is what RT_math M-1 anticipated for an equivalence clause on a cell with about 1/3 of the records. On the 4h and daily stress runs, (d) binds instead (b̂ 0.60-0.77), and (e′) does not apply.

### The twin through `check` (`tests/fixtures/s12_probe.pine` in PineTS)

| Run | Messages / probes | Kept / late / HOLE | Mismatches (status, resBar, y, pDisp, plots) | Max rel S / V | Verdict |
|---|---|---|---|---|---|
| NQ 1h, H 60, `rhoIn` 0.68 | 2,060 / 3,413 | 1,504 / 0 / 1,893 ("dt" rule: weekends) | 0, 0, 0, 0, 0 | 4.3e-11 / 6.4e-11 | MATCH; 501 O records match (1.5e-10); own HOLE = twin HOLE (64 bars) |
| NQ 1h skip copy | 1,888 / 3,143 | 1,371 / **18** / 1,738; **21 late resolutions** kept | 0, 0, 0, 0, 0 | 4.3e-11 / 6.4e-11 | MATCH |
| BTC 1h, H 60 | 25,988 / 85,970 | 85,729 / 0 / 204 | 0, 0, 0, 0, S on 1,713 bars | **6.6e-9** / 3.0e-11 | MISMATCH at 1e-9 (PineTS store rounding, 2.4 item 1); MATCH at `--tol 1e-8`; path A = B to 1.3e-12 |

### Negative controls (tests; each must and does fail)

- a flipped y;
- pDisp + 1e-6;
- a record resolved at bar0 + 59 (both "early" and resolution-bar mismatch);
- S + 1e-6 on one bar;
- duplicate, orphan and unknown records in the stream;
- a K4 "%" on a bar where k4On is 0, and a bare "55%".

### Independent verification (2026-12-06, verifier; not the writer)

A second implementation written from ARCH §10, MATH B12 and this card's D-choices, with its own code throughout: brute-force window loops for y, dict blocks, window sums taken directly over the blocks' records (no running sums), its own PAV (repeated pooling) and a Newton fit for b̂. It read the issue table of each probe CSV and the reference's bar inputs (engine, warm, τ, tercile, session, HOLE).

| Run | What it exercises | Mismatches against `compute` (every bar) |
|---|---|---|
| NQ 1h H60 | warm-up edge (first probe on bar 514, the first τ mod 5 = 0 bar ≥ 513), 3 exact touches (all y = 0), HOLE windows | 0 in status, resBar, y, pDisp, bucket, n, k, G, nBlk, pend, gate bits, k4On; S, SV, V, deff ≤ 1.5e-14 relative |
| NQL 1h H20 | 88 window evictions, ring 128 of 128, 1,280 k4On switches (hysteresis) | 0; S ≤ 7.0e-13 relative |
| NQ 1h H60, ρ_tpl 4, W_cal 5,000 | 134 full-ring evictions | 0 |
| NQ 1h skip copy | 88 late resolutions kept (lag up to 396), 23 late discards | 0 |
| BTC 4h H5, W_cal 20,000 | the stress case: ring 253 of 253, 151 window evictions | 0; S ≤ 5.9e-11 relative (path A's running-sum drift) |

Hand checks: EX-18 (+0.040), EX-19 u(v) at 10 / 100 / 1,000 / 10,000, EX-20 (±7.0 pp; ECE floor 7.08 pp), EX-21 constants, bucket edges, session buckets across the 2025 US and UK DST changes, V at the first G = 2 bar of NQ 1h (bar 935, 457.81) recomputed by hand from the records, the lag 400 / 401 boundary and the HOLE-on-the-last-window-bar and HOLE-on-the-issue-bar cases on a synthetic series, and every clause of the first k4On bar of NQL 1h (bar 4,213).

One defect was found and fixed: `scan-pct` reported the range-check readout that ARCH §9.3 / §13.1 require ("77% [58-89%] inside the 80% band") as an unclassified "%" (test `test_scan_percent_spec_texts`).

## 7. Tests

`tests/test_ref_s12_calib.py` has 39 tests and takes about 50 s. The groups:

1. **Constants and closed forms.** EX-19 u(v) equals `M.u_cs`. EX-18 OE50 (+0.040) and its PAV (0.0175 on buckets 1-4). PAV equals `M.pav_nonincreasing` on 300 random cases. `horizon_constants` equals `M.S_p`, `M.W_cal`, `M.W_blk` (floored; `floor=False` for the bare formula), `M.pending_bound` and `M.B_max` exactly, at the default W_cal and at the inputs 5,000 and 20,000 (R-40; until 2026-12-06 `M.B_max + 1` where the floor did not bind). The maximum B_max over H 5…120, W_cal 5,000…20,000 and seven TFs is 253. The ρ_tpl table. The running V equals the direct centred V.
2. **Readouts.** IRLS recovers b = 1.1 and solves the score equations; it fails on < 2 bins and on separation. EX-20 K4 ±7.0 pp. ECE and its floor. Bucket edges match `M.bucket`, including the tv9 edge case. Logit and probability bins. Session buckets across DST. HOLE flags under "dt" and under the CME template (a weekend is not a HOLE). The gate clauses with hysteresis. The drift latch.
3. **Resolution.** The window excludes the issue bar; a touch is not a hit; the shifted read after skipped bars; late > 400; HOLE in (t0, t0 + H]; pending. A cross-check against the formulas of `rt_math_gate_sim.py` covers y, V, deff and clause (c) on a zero-drift walk with probes at the bucket midpoints.
4. **Window.** Path A = path B on NQ 1h:
   - default, with window eviction (W_cal 5,000), with forced full-ring eviction (ρ_tpl 4), and under parameter variants;
   - pDisp equals clamp(pPrior + shift) at issue;
   - the issue schedule;
   - no contribution before t0 + H;
   - queue ≤ the pending bound;
   - `recompute_at_close` gives the same statistics.

   Plus the stress test on BTC 1D at H 5 and W_cal 20,000.
5. **Export.** The alert and CSV round trips. Parse errors. `check` on a synthetic harness JSON gives MATCH, also with tagged plot titles (`test_check_reads_tagged_titles`, S12-1), and the four planted faults each fail. The `%` scan. `skipdata` produces late resolutions and late discards.
6. **PineTS twin.** NQ 1h MATCH, also via `extract` → `--probes`. The skip copy MATCHes with late resolutions and late discards.

## 8. Library API (for SUT-R)

| Area | Functions |
|---|---|
| Constants | `horizon_constants(H, tf_s, template, W_cal=, rho=, bars_per_day=)`, `rho_tpl`, `bucket_of`, `session_bucket`, `hole_flags` |
| Statistics | `u_cs`, `pav_nonincreasing`, `oe50_shifts`, `p_disp`, `irls_slope`, `k4_interval`, `ece_readout`, `group_variance`, `deff_of`, `evaluate_gate`, `clause_g`, `drift_step`, `record_vector` (the 142-statistic layout `STAT_NAMES`) |
| Chain | `build_bars`, `surrogate_issuer`, `resolve_probes`, `run_engine` (path A; `issuer=` or `issues=` + `outcomes=`), `window_bruteforce` (path B), `compute`, `summarize`, `agreement` |
| Stream | `format_alert_stream`, `parse_alert_stream`, `write_probe_csv`, `read_probe_csv` |
| Acceptance | `check`, `check_text`, `scan_percent`, `make_skip_data`, `startpoint` |

### SUT-R integration rulings (2026-12-11; ARCH §20.2 R-72)

D11 ("gate comparisons in raw doubles") is superseded. APEX's comparison operators follow TradingView's nine-digit rule (MATH §0.3), so the gate clauses compare rounded operands like every other operator, and the reference default `compare = "tv9"` applies to them as well. The Pine code is unchanged. The raw mode stays as the PineTS diagnostic: a parity residual that the raw run explains is class (c), "nine-digit comparison" (VALIDATION_PLAN DEV-51). In practice the gate statistics are never within 5e-10 of their bounds on the recorded runs, so no recorded number of this card changes.
