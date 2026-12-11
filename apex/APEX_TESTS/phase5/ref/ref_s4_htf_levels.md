# ref_s4_htf_levels · usage card (BUILD_PLAN S4 parity reference)

- **Reference:** `apex/APEX_TESTS/phase5/ref/ref_s4_htf_levels.py` (library + CLI), tests `tests/test_ref_s4_htf_levels.py`, Pine twin `tests/fixtures/s4_htf_probe.pine`.
- **For:** the S4 step writer (BUILD_PLAN S4 "M13 HTF requests and trading styles", split S4b "levels R4-R8"), S7 (pool PD/PW/PM levels must equal these), and Phase 6 SUT-R (VALIDATION_PLAN §1.1).
- **Written:** 2026-12-04 by the S4 test-support agent (BUILD_PLAN process rule 6).
- **Verified:** 2026-12-06 by an independent verifier (section 8): a second Python implementation, the verifier's own Pine twin under PineTS, and hand values. Verdict: correct; two small fixes and four tests added.
- **Independence:** written from ARCH §3.1 row 13, §15 rules 2-3, §16.1 (incl. RT_pine P-11), §17.2; MATH F-26; DOL spec T3 / AI-18; OFFLINE_TOOLCHAIN R-1, R-12, H-9; `run_pinets.mjs` (read in full) and the PineTS 0.13.1 sources it calls (`aggregation.ts`, `timeframe.ts`, `types.ts` localTimeToUTC, `security.ts`, `findSecContextIdx.ts`); the docs mirror; `refcommon.py`. Never from `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`.

## 1. What the S4 card compares, and what this reference supplies

| S4 acceptance bullet | Reference output | Check |
|---|---|---|
| "PDH/PDL, PWH/PWL and PMH/PML match Python session-aggregated D/W/M highs and lows (data-lab files, `--agg session`) on every bar of NQ 1h and ES 5m (exact)" | `pdH pdL pwH pwL pmH pmL` | `compare_pinets.py --exact`, warm-up 0 (na must equal na from bar 0) |
| "new-period flags show 0 mismatches against Python at 240 and D (the E14 P6 standard)" | `newD` (D), `new_240` (240); also `newW`, `newM`, `new_60` | exact, every bar |
| "G5 IDENTICAL on the HTF row and level plots" | — (harness gate) | The reference is prefix-invariant (section 5): any G5 difference on the level/flag plots is a Pine or harness problem, not a data-end effect |
| "BTC 1h (24×7, grid aggregation) runs with 0 `missing_timeframes`" | `BTC_1h_b8000` (grid) | The run's own `missing_timeframes`; the levels can also be compared (optional, exact) |
| L-REQ 8 calls / 60 elements; R1-R3 structure tuples; q_k; s_k; R7 LTF; R8 reference symbol; styles | — | Not covered here (out of scope: they need the structure engine, S5+) |

## 2. What S4 must add to the Pine (the semantics the reference implements)

ARCH §16.1 R4-R6, at global scope, unconditional:

```pine
[dH, dL, dT] = request.security(syminfo.tickerid, f_tfSafe("D"), [high[1], low[1], time[1]], lookahead = barmerge.lookahead_on)
[wH, wL, wT] = request.security(syminfo.tickerid, f_tfSafe("W"), [high[1], low[1], time[1]], lookahead = barmerge.lookahead_on)
[mH, mL, mT] = request.security(syminfo.tickerid, f_tfSafe("M"), [high[1], low[1], time[1]], lookahead = barmerge.lookahead_on)
```

- **What a chart bar sees** (PineTS `findSecContextIdx`, lookahead on; docs `other_timeframes_and_data.md` :245 and :426; MATH F-26): chart bar j maps to the HTF bar i whose period contains its open; the tuple is HTF bar i−1's high, low and open time. So the level of the previous period appears on the **first chart bar of the new period** (DOL AI-18), and is na while the chart is still in the data's first HTF period.
- **Validity rule** (ARCH §16.1, RT_pine P-11; `timeframe.in_seconds`, docs `M` = 2,628,003 s): a level is used only when its TF is strictly above the chart TF. The relation is decided in seconds, as the Pine flag is, so a chart TF spelled `1440` is EQUAL to `D`. If the TF equals the chart TF, use the chart's own `high[1]`/`low[1]`, which is what the same-TF request returns. If the TF is below the chart TF, the level is off: na, flag 0, no candidate. On the S4 datasets (5m and 1h charts) D/W/M are always above. The D-chart run in section 3 covers the "equal" branch. The "below" branch is checked by the unit test `TestValidityRule` only, because the data lab has no native W file.
- **New-period flag** (ARCH §15 rule 3): use a change of the request's own `time[1]`, never `timeframe.change`. Write `newD = not na(dT) and not na(dT[1]) and dT != dT[1]`. The docs rule (`type_system.md` :907: every comparison with na is false) makes `dT != dT[1]` and `ta.change(dT) != 0` give the same flags. PineTS 0.13.1 agrees: all three spellings matched on every probe run. Consequences:
  - chart bar 0 is never new;
  - the first bar of the data's **second** HTF period (where `dT` goes from na to a value) is **not** flagged, so the first flag is on the first bar of the third period. That is why `new_periods` = HTF bars − 2 in section 6.
- **Units:** levels are price (the data's own values, no arithmetic, so they compare exactly); `pdT`/`pwT`/`pmT`/`t1_240` are epoch ms UTC (Pine `time`); flags are 0/1.

### Required transient parity plots (11 plot counts)

Use constant colours, list them in `STEP_LOG.md`, and S20 removes them (ARCH §16.2: at most 31 transient plots at any step).

A title may carry a prefix as long as the `--map` pairs use the real titles. The S4 file uses `PARITY S4 PDH [L1]` … `PARITY S4 new STF [L1]` (STEP_LOG S4 Decision 8 and D4), and `apex/APEX_TESTS/phase5/behavioural/S4.sh` holds the matching `--map` lines. S7 and Phase 6 should reuse that script's map. Plot the **request outputs after the validity rule**, every bar. Do not plot a `var` copy that is refreshed only when `newD` fires: by the flag rule above, such a copy stays na through the whole second period and fails on those bars (NQ 1h: bars 4-26).

| Pine title (exact) | Reference column | Unit | na rule and warm-up (0-based `bar_index` of the run) | Compare |
|---|---|---|---|---|
| `PDH [L1]` | `pdH` | price | na during the data's first trading date (NQ 1h: bars 0-3; ES 5m: bars 0-72); never na afterwards | exact, warm-up 0 |
| `PDL [L1]` | `pdL` | price | as PDH | exact, warm-up 0 |
| `PWH [L1]` | `pwH` | price | na during the first ISO week of trading dates (NQ: bars 0-3; ES: 0-900) | exact, warm-up 0 |
| `PWL [L1]` | `pwL` | price | as PWH | exact, warm-up 0 |
| `PMH [L1]` | `pmH` | price | na during the first trading month (NQ: 0-141; ES: 0-2280) | exact, warm-up 0 |
| `PML [L1]` | `pmL` | price | as PMH | exact, warm-up 0 |
| `new D [L1]` (`newD ? 1 : 0`) | `newD` | 0/1 | 0 on bar 0 and on the first bar of the second D period | exact, every bar |
| `new W [L1]` | `newW` | 0/1 | as newD, for W | exact |
| `new M [L1]` | `newM` | 0/1 | as newD, for M | exact |
| `new HTF [L1]` (R1's `time[1]`) | `newD` | 0/1 | Style = Day Trading (default): HTF = D on NQ 1h, ES 5m and BTC 1h (ARCH §17.2) | exact |
| `new STF [L1]` (R2's `time[1]`) | `new_240` | 0/1 | Day Trading: STF = 4H. This is the card's "240" flag check | exact |

- **Other styles.** With another style the map changes:
  - Swing: HTF = W, so map `new HTF [L1]` to `newW`; STF = D, so map `new STF [L1]` to `newD`.
  - Scalping on ES 5m: HTF = 1H, so map `new HTF [L1]` to `new_60`.
- **R1/R2 must carry `time[1]` with `lookahead_on`** (ARCH §16.1: `f_ctxH`/`f_ctxS` end with `time[1]`). Then R1's `time[1]` on HTF = D is the same series as R4's `dT`, and R2's on 4H is the reference's `t1_240`.

### Optional triage plots (1 plot count each)

| Title | Column | Rule |
|---|---|---|
| `pdT [L1]`, `pwT [L1]`, `pmT [L1]` | `pdT`, `pwT`, `pmT` | the request's `time[1]` (open of the prior HTF bar, epoch ms); exact |
| `t STF [L1]` | `t1_240` | R2's `time[1]` on 4H; exact |
| `new EXE [L1]` | `new_60` | R3's `time[1]` flag on ES 5m (EXE = 1H); exact (the reference emits `*_60` on charts below 60) |

`pdOK`/`pwOK`/`pmOK`/`ok_*` (validity flag, 1 = above or equal) and `idx*` (HTF bar index, −1 none) are diagnostics. They are not Pine outputs.

### Static checks PineTS cannot make (grep or desk check)

1. **No validity flag.** `f_tfSafe` substitutes the chart TF, so without the flag R4 on a weekly chart returns last week's high as "PDH" (ARCH §16.1). No S4 dataset is a W chart. Check the code: `pdH` must be na when D is below the chart TF.
2. **Flags.** Flags must come from the tuples' `time[1]`. Grep: no `timeframe.change` and no `ta.change(time(...))` in M13. The `[1]` history reference must run every bar at global scope, never inside an `if`.
3. **Lookahead.** Every R4-R6 call must use `lookahead = barmerge.lookahead_on` together with `[1]` inside the expression. `lookahead_on` without `[1]` leaks the forming period. This would fail the parity on every bar, and G5 as well.
4. **Pool levels (S7).** The pool's PD/PW/PM candidates must read the same `pdH`… series. S7 compares them with this reference.

## 3. Commands

Run from the repository root. `out/` directories are git-ignored.

```bash
SP=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad
PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref; P5=apex/APEX_TESTS/phase5; D=apex/validation/data

# 1. references (1-3 s each; each writes out/<name>.csv.gz + .meta.json; symbol and TF are inferred from the data id)
$PY $R/ref_s4_htf_levels.py --data NQ_1h                # -> ref_s4_htf_levels_NQ_1h          (= G4 NQ run, every bar)
$PY $R/ref_s4_htf_levels.py --data ES_5m --bars 8000    # -> ref_s4_htf_levels_ES_5m_b8000    (= G4 ES run, bars 0-7999)
$PY $R/ref_s4_htf_levels.py --data ES_5m --skip 8000    # -> ref_s4_htf_levels_ES_5m_s8000    (bars 8000-16785; with b8000 = every ES bar)
$PY $R/ref_s4_htf_levels.py --data ES_5m                # -> ref_s4_htf_levels_ES_5m          (alternative: one full 16,786-bar run)
$PY $R/ref_s4_htf_levels.py --data BTC_1h --bars 8000   # -> ref_s4_htf_levels_BTC_1h_b8000   (= G4 BTC run, grid)
$PY $R/ref_s4_htf_levels.py --data NQ_1D                # -> ref_s4_htf_levels_NQ_1D          (optional: validity rule, EQUAL branch)
#    --dump-htf also writes the aggregated HTF bars (<stem>.htf_<TF>.csv.gz) for triage.

# 2. PineTS runs: the G4 runs are reused ($P5/out/S4_NQ60.json, S4_ES5.json, S4_BTC60.json).
#    "Every bar of ES 5m" needs the rest of the file (same flags as G4, --skip instead of --bars):
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/ES_5m.csv.gz --tf 5 --symbol ES \
     --skip 8000 --out $P5/out/S4_ES5_s8000.json
#    optional, the EQUAL branch on a D chart (240/60 rows are below the chart there: PineTS reports them missing):
node apex/validation/pine/run_pinets.mjs --script apex/APEX_ULTIMATE.pine --data $D/NQ_1D.csv.gz --tf D --symbol NQ \
     --out $P5/out/S4_NQD.json

# 3. parity (the card's rule: exact on every bar). Exit 0 = MATCH, 1 = mismatch, 2 = cannot compare.
MAP=(--map "PDH [L1]=pdH" --map "PDL [L1]=pdL" --map "PWH [L1]=pwH" --map "PWL [L1]=pwL" --map "PMH [L1]=pmH" --map "PML [L1]=pmL"
     --map "new D [L1]=newD" --map "new W [L1]=newW" --map "new M [L1]=newM" --map "new HTF [L1]=newD" --map "new STF [L1]=new_240"
     --exact pdH,pdL,pwH,pwL,pmH,pmL,newD,newW,newM,new_240 --warmup 0)
$PY $R/compare_pinets.py --pinets $P5/out/S4_NQ60.json      --ref $R/out/ref_s4_htf_levels_NQ_1h.csv.gz       "${MAP[@]}" --report $P5/out/S4_parity_NQ60.md
$PY $R/compare_pinets.py --pinets $P5/out/S4_ES5.json       --ref $R/out/ref_s4_htf_levels_ES_5m_b8000.csv.gz "${MAP[@]}" --report $P5/out/S4_parity_ES5.md
$PY $R/compare_pinets.py --pinets $P5/out/S4_ES5_s8000.json --ref $R/out/ref_s4_htf_levels_ES_5m_s8000.csv.gz "${MAP[@]}" --report $P5/out/S4_parity_ES5_s8000.md
$PY $R/compare_pinets.py --pinets $P5/out/S4_BTC60.json     --ref $R/out/ref_s4_htf_levels_BTC_1h_b8000.csv.gz "${MAP[@]}" --report $P5/out/S4_parity_BTC60.md
# optional D chart: levels and the D/W/M flags only (HTF = D equals the chart there; no STF flag at 240)
$PY $R/compare_pinets.py --pinets $P5/out/S4_NQD.json --ref $R/out/ref_s4_htf_levels_NQ_1D.csv.gz \
     --map "PDH [L1]=pdH" --map "PDL [L1]=pdL" --map "PWH [L1]=pwH" --map "PWL [L1]=pwL" --map "PMH [L1]=pmH" --map "PML [L1]=pmL" \
     --map "new D [L1]=newD" --map "new W [L1]=newW" --map "new M [L1]=newM" --exact pdH,pdL,pwH,pwL,pmH,pmL,newD,newW,newM --warmup 0
```

- **`--bars` vs `--skip`.**
  - `run_pinets.mjs --bars N` is an END index: the G4 runs are the **first** 8,000 bars (ES 2026-01-20 → 03-02; BTC 2012-01-01 → 11-29).
  - With `--skip K` the chart starts at file row K, but the HTF bars are still built from rows [0, end) (the harness's `history`). So the levels are defined from run bar 0 (ES s8000: `first_non_na_bar` 0), and the reference reproduces this.
  - Use the same `--bars`/`--skip` for the reference and for PineTS. `compare_pinets.py` refuses (exit 2) a run whose data SHA-256 or skip differs from the sidecar.
- **Aggregation.**
  - Leave `--agg` at its default: `session` for CME (`1700-1600` America/Chicago), and `grid` for 24×7 (BTC; `--agg session` on a 24×7 symbol falls back to grid in both the harness and the reference).
  - `--agg grid` or `--agg pinets` on NQ is for triage only (OFFLINE_TOOLCHAIN R-1). The reference accepts the same `--agg`, and both were checked against PineTS.
- **`--params` (triage only; the card fixes the defaults):**
  - `'{"new_rule": "first"}'`: an na → value step counts as new (the `nz`-style flag);
  - `'{"new_rule": "js"}'`: raw JavaScript `!=`;
  - `'{"extra_tfs": ["240","60","15"]}'`, `'{"level_tfs": ["D","W","M","2W"]}'`;
  - `'{"symbol_info": {"session": "...", "timezone": "..."}}'`.

## 4. Tolerances (from the card) and expected results

- **Gate.** Every bar is compared, from bar 0 (`--warmup 0`).
  - The six levels must be **exactly** equal (VALIDATION_PLAN §1.2 `--exact`), and na must equal na. The levels are copies of data prices, so there is no float tolerance to spend.
  - The four flags plus `new STF` must be exactly equal: 0 mismatches (E14 P6 standard).
- **Evidence for the expected results.** These are the results of `tests/fixtures/s4_htf_probe.pine` under PineTS 0.13.1 against this reference, 2026-12-04, all exact. The probe is an ARCH-written Pine twin with fixed "D"/"W"/"M"/"240"/"60" requests; it is not the APEX file.

| Run (run_pinets selection) | Columns compared | Verdict |
|---|---|---|
| NQ 1h, all 6,271 bars | 26 (levels, `time[1]`, flags; D/W/M/240/60) | MATCH, 163,046 values |
| NQ 1h, card titles and `MAP` above (renamed probe plots) | 11 | MATCH, 68,981 values |
| ES 5m, all 16,786 bars | 11 (card map) and all 26 | MATCH, 184,646 values (card map) |
| ES 5m `--bars 8000` (G4) / `--skip 8000` | 11 / 20 | MATCH, 88,000 / 175,720 values |
| ES 5m `--bars 12345 --skip 3000`; NQ `--bars 3000 --skip 500` | all | MATCH |
| NQ 1h `--agg grid`; NQ 1h `--agg pinets` (reference with the same `--agg`) | all | MATCH |
| GC 1h (1,087 bars; 1800-1700 America/New_York clock) | all | MATCH |
| BTC 1h `--bars 8000` (G4, grid) | 11 | MATCH, 88,000 values; 0 `missing_timeframes` |
| BTC 1h, all 130,206 bars; BTC `--skip 118000` | all 26 | MATCH, 3,385,356 values (full) |
| NQ D chart (`NQ_1D`, `--tf D`): D = EQUAL branch | 12 (levels, `time[1]`, D/W/M flags) | MATCH, 3,324 values. PineTS reports 240 and 60 as `missing_timeframes` on a D chart (below the chart) |
| Negative control: probe `pdH` shifted by one bar, one `newD` flipped | — | exit 1: 275 value + 1 na mismatches on pdH, 1 on newD |

- **What a mismatch means.** If the S4 file misses where the probe matched, the cause is in the S4 file. The usual causes:
  - `lookahead_off`, or `[1]` missing inside the request (a one-period lag, or a lead into the forming period);
  - a `var` level refreshed only on the flag (na on the second period);
  - a flag from `timeframe.change`, or from an `nz`'d `time[1]` (an extra flag on the second period's first bar);
  - the validity rule applied with `>=` instead of `>`;
  - a plot of the Style row instead of the fixed D/W/M request.

## 5. Known differences (each one is named, so it can be triaged)

| Kind | Difference | Where it shows | How to handle it |
|---|---|---|---|
| Experiment code (ARCH wins; implemented as ARCH) | E3 `e3lib.build_levels` makes a PD/PW level available at the close of the period's last bar (`avail` = b). ARCH §16.1 and DOL AI-18 put it **one bar later**, on the first chart bar of the next period. E3 also drops the first (partial) period, the last (incomplete) period and periods spanning a > 80 h hole; the request does not. E3 has no monthly level. | E3-derived numbers shift by one bar. The PDH after the data's first, partial day is that day's high here, but missing in E3. | None. The test suite checks the high/low values against an independent pandas groupby (E3's ET + 6 h day key = 17:00 CT; ISO week; UTC calendar for BTC) on every complete period, and the one-bar-later rule on every flag (`TestIndependentDataLab`). |
| Harness (OFFLINE_TOOLCHAIN R-1) | `--agg session` groups CME bars by trading date (17:00 CT open = next day). TradingView's own CME D/W/M alignment is **unverified** offline. PineTS's own aggregation (`--agg pinets`) mis-groups W/M. | Only on TradingView. | The S4 gate compares the harness. A TradingView spot check of PDH/PWH on a few dates is a Phase 6 item. |
| Data lab | TradingView serves a native D bar to a D request; the harness aggregates the chart's 1h bars. The data lab's native `NQ_1D` and its `NQ_1h` disagree on **1 of 275** daily highs: trading date 2025-05-01, D-file high 20,073.5 vs 1h maximum 20,086.0 (the 15:00 UTC bar). The lows agree on all 275. | PDH on 2025-05-02 bars, only if real D data replaced the aggregation. | Not a reference error. Report vendor bar inconsistencies against TradingView in Phase 6. |
| Grid (24×7) | In grid mode PineTS stamps each HTF bar with its calendar start (D 00:00 UTC; W Monday 00:00 UTC; M the 1st). So `pdT` is a grid time even when the first bar of the day is later. A day with no data has no D bar (the next day's PDH is the last day that has data). | BTC `pdT`/`pwT`/`pmT`. | Matches PineTS exactly. Only the flags and levels are gated. |
| Run end (H-9 / R-12) | The last HTF bar is partial when the data stops inside its period. Its `closeTime` is clamped to the last sub-bar's close in every mode (BTC: `last_bar_clamped` true for D/W/M). With `[1]` + lookahead_on its own values never reach a chart bar, but its `time[1]` does: the flag fires on the first chart bar of the partial period. | No bar: every value on bars < N equals the full run's (prefix invariance on NQ at 1000/2345/4000 bars and on BTC `--bars 125017 --skip 120000`, `TestProperties`). | G5 (prefix/live) on these plots must be IDENTICAL. A difference is a Pine-side `lookahead`/`[1]` error, or R-12 if a confirmed-realtime branch is involved. |
| Hold rule | `na_after_first` = 0 for every TF on every run: once a level exists, the request never returns na again on these datasets (no HTF period without data inside the runs). | — | A "hold last valid tuple" in Pine changes nothing here. Holes in other data would show as na in the reference. |
| Harness vs TradingView (history) | On TradingView an HTF context has its own history from before the chart's first bar, so PDH/PWH/PMH exist from (almost) chart bar 0 and the first flag fires one period earlier. The harness builds the HTF bars from the chart file (from row 0, or from the `--skip` history), so the levels are na during the data's first period. | The na prefix of a TradingView export, which is shorter. | Compare a TradingView export from the first bar where the reference is non-na, or run the reference and PineTS with `--skip` so that both have the history. |
| ARCH reading | For EQUAL TF the reference returns the chart's own `high[1]`, `low[1]` **and `time[1]`**. So on a D chart `newD` fires on every bar from bar 2 (275 of 277). This is what PineTS's same-TF request returns. | D chart only. | If S4 sets `newD` to something else on a D chart (e.g. constant 0), say so in STEP_LOG, and the D-chart flag check becomes informational. |

## 6. Recorded runs (2026-12-04)

Commands as in section 3. Run with `ref_s4_htf_levels.py` SHA-256 `44fdcbc57495bbcf…` and `refcommon.py` `6ffb6412b558337d…`, at git HEAD `ec37295`. The script was uncommitted when it ran, and the sidecar records this.

Re-run on 2026-12-06 by the verifier with `ref_s4_htf_levels.py` `761340af86e5c614…` (the two verifier fixes of section 8; `refcommon.py` unchanged), at HEAD `f815b8a`. All seven output SHA-256 values below are unchanged.

### Inputs

| Data file | SHA-256 | Rows |
|---|---|---|
| `apex/validation/data/NQ_1h.csv.gz` | `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74` | 6,271 (2025-03-21 17:00 → 2026-04-15 22:00 UTC) |
| `apex/validation/data/ES_5m.csv.gz` | `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c` | 16,786 (2026-01-20 15:55 → 2026-04-15 23:25 UTC) |
| `apex/validation/data/BTC_1h.csv.gz` | `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f` | 130,206 (2012-01-01 00:00 → 2026-11-29 03:00 UTC) |
| `apex/validation/data/NQ_1D.csv.gz` | `7864ae6ba6ace22cccab9c5eeb47a6a6507b15bdb16692f54e27bd1a694de082` | 277 (2025-03-20 22:00 → 2026-04-15 22:00 UTC) |

### Outputs

The outputs are deterministic (gzip mtime 0): the same script, data and numpy/pandas give the same bytes.

| Output (`out/…csv.gz`) | Selection | Bars | Agg | Output SHA-256 |
|---|---|---|---|---|
| `ref_s4_htf_levels_NQ_1h` | all | 6,271 | session | `23f77987be745893256e56f811ce5363e24a768ba8b813403023d0aa0ab74e45` |
| `ref_s4_htf_levels_ES_5m` | all | 16,786 | session | `8249e03757de59af81527b061470f22f930ac1dc13f62d047e07addedbd3f80a` |
| `ref_s4_htf_levels_ES_5m_b8000` | `--bars 8000` (→ 2026-03-02 19:30) | 8,000 | session | `1ea773f98a19b086dc6e7a818437eee9697b6e5c0d058e360462ffc8c39d22d2` |
| `ref_s4_htf_levels_ES_5m_s8000` | `--skip 8000` (2026-03-02 19:35 →) | 8,786 | session | `6d9d8026712cd2e8ef6b132d8b95b6df2b88389d41772cd8953fa9109651cfdf` |
| `ref_s4_htf_levels_BTC_1h_b8000` | `--bars 8000` (→ 2012-11-29 07:00) | 8,000 | grid | `e25ef4486fe16e379b72dc196d0b7b30b7bb489932eb9f84286b8088d0064612` |
| `ref_s4_htf_levels_BTC_1h` | all | 130,206 | grid | `e178d6a6a1354cbd13af7b7a8bee2aa9b93b063a0d83fecb1f56540f8706086c` |
| `ref_s4_htf_levels_NQ_1D` | all (D chart) | 277 | session | `f409c9d744b3d38cc8bfef83d4f8f37215e463f2885a46c2158481372b2cb20f` |

### Key statistics

- **Columns.** HTF bars = bars the harness builds for the TF. "First" = first run bar with a non-na level. "New" = bars with the flag set. H range / L range = min-max of the plotted level over the run.
- **Common to every run.** `na_after_first` = 0 and unmapped bars = 0 for every TF, and `missing_timeframes` is empty on all the intraday runs.

| Run | TF | Relation | HTF bars | Non-na | First | New | H range | L range |
|---|---|---|---|---|---|---|---|---|
| NQ 1h | D | above | 277 | 6,267 | 4 | 275 | 18,357.25 – 26,399.0 | 16,460.0 – 26,049.25 |
| | W | above | 57 | 6,267 | 4 | 55 | 19,256.0 – 26,399.0 | 16,460.0 – 25,700.0 |
| | M | above | 14 | 6,129 | 142 | 12 | 20,044.25 – 26,399.0 | 16,460.0 – 25,025.0 |
| | 240 | above | 1,637 | 6,270 | 1 | 1,635 | 16,960.0 – 26,399.0 | 16,460.0 – 26,252.5 |
| ES 5m (all) | D | above | 63 | 16,713 | 73 | 61 | 6,481.75 – 7,064.5 | 6,353.25 – 6,991.75 |
| | W | above | 13 | 15,885 | 901 | 11 | 6,653.75 – 7,043.0 | 6,353.25 – 6,879.0 |
| | M | above | 4 | 14,505 | 2,281 | 2 | 6,911.25 – 7,043.0 | 6,353.25 – 6,814.5 |
| | 240 | above | 366 | 16,749 | 37 | 364 | 6,395.0 – 7,064.5 | 6,353.25 – 7,033.75 |
| | 60 | above | 1,401 | 16,785 | 1 | 1,399 | 6,384.0 – 7,065.75 | 6,353.25 – 7,055.5 |
| ES 5m `--bars 8000` | D / W / M | above | 30 / 7 / 3 | 7,927 / 7,099 / 5,719 | 73 / 901 / 2,281 | 28 / 5 / 1 | D 6,883.75 – 7,043.0 | D 6,751.5 – 6,977.25 |
| | 240 / 60 | above | 175 / 668 | 7,963 / 7,999 | 37 / 1 | 173 / 666 | | |
| ES 5m `--skip 8000` | D / W / M | above | 63 / 13 / 4 | 8,786 each | 0 | 33 / 6 / 1 | D 6,481.75 – 7,064.5 | D 6,353.25 – 6,991.75 |
| | 240 / 60 | above | 366 / 1,401 | 8,786 each | 0 | 191 / 733 | | |
| BTC 1h `--bars 8000` (grid) | D / W / M | above | 334 / 49 / 11 | 7,976 / 7,976 / 7,256 | 24 / 24 / 744 | 332 / 47 / 9 | D 4.38 – 16.41 | D 3.8 – 12.75 |
| | 240 | above | 2,000 | 7,996 | 4 | 1,998 | 4.3 – 16.41 | 3.8 – 14.92 |
| BTC 1h (all, grid) | D / W / M | above | 5,432 / 778 / 179 | 130,182 / 130,182 / 129,462 | 24 / 24 / 744 | 5,430 / 776 / 177 | D 4.38 – 126,272.0 | D 3.8 – 123,148.0 |
| | 240 | above | 32,556 | 130,202 | 4 | 32,554 | 4.3 – 126,272.0 | 3.8 – 124,886.0 |
| NQ D chart | D | **equal** | — (chart) | 276 | 1 | 275 | 18,357.25 – 26,399.0 | 16,460.0 – 26,049.25 |
| | W / M | above | 57 / 14 | 276 / 270 | 1 / 7 | 55 / 12 | | |
| | 240 | **below** (off) | — | 0 | — | 0 | | |

Notes on the table:

- On the `--skip` runs the HTF bar counts include the history rows, which is the harness rule.
- The BTC D/W/M last bars are clamped (`last_bar_clamped` true; H-9). The CME last bars are not clamped, because the session aggregation already ends there.

## 7. Tests

```bash
$PY apex/APEX_TESTS/phase5/ref/tests/test_ref_s4_htf_levels.py -v     # 27 tests, about 13-25 s (needs node + PineTS for 5 of them)
```

What the tests cover:

- **Timeframes:** TF parsing and `timeframe.in_seconds`.
- **Session clock:** CME trading dates across DST, the session open, and the GC 1800-1700 New York clock.
- **Grid and civil dates:** the PineTS grid starts and ends (incl. 2W); the NaN-aware merge.
- **The request:** `findSecContextIdx` with lookahead on and off; the three flag rules; a hand-built two-session NQ chart.
- **The validity rule:** a D chart (EQUAL); a W chart (D below → off; `missing_timeframes` D and M).
- **An independent pandas groupby on four data-lab files** (NQ 1h, ES 5m, GC 1h, BTC 1h): levels, `time[1]`, flags at the first bar of each period, and AI-18's one-bar-later rule.
- **Properties:** prefix invariance (NQ, and BTC with history); `--skip` reading the history; the CLI sidecar and `--dump-htf`; rejection of bad `--params`.
- **PineTS integration:** the probe under `run_pinets.mjs` on NQ (session, with skip), ES 5m (with skip), BTC (grid, with skip) and NQ forced to grid, compared exactly on all 26 plots, with `missing_timeframes`/`unknown_tickers` empty.
- **Verifier additions (`TestVerifierAdditions`):**
  - an independent 240 (and ES 60) bucket route on NQ 1h, ES 5m and GC 1h, plus hand values on NQ bars 4 and 27;
  - EQUAL decided in seconds (`1440` chart);
  - `--dump-htf` recorded in the sidecar;
  - the verifier's own Pine twin `tests/fixtures/s4_verifier_probe.pine` on NQ 1h `--bars 1500`: exact match on the card titles, and its two planted defects (an `nz`'d flag, a `var` copy refreshed on `newD`) fail where section 4 says they do.

## 8. Independent verification (2026-12-06)

The verifier did not write this reference, and did not open `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`. It used the S4 card, ARCH §15, §16.1 and §17.2 (with RT_pine P-11), MATH F-26, DOL AI-18, `run_pinets.mjs`, the docs mirror and E3's `build_levels`.

| Check | Route | Result |
|---|---|---|
| Second Python implementation | Explicit period keys and a pandas group-by. The trading date is the local wall clock + (24 − session start) h. W is the Monday of the trading date and M its month. 240/60 buckets are anchored at the local session open. Grid mode uses UTC day, Monday week, month and 4 h. It covers D/W/M/240(/60): high, low, `time[1]` and flag. | Exact on every bar and every column of NQ 1h, ES 5m (all, `--bars 8000`, `--skip 8000`), BTC 1h (all, `--bars 8000`), GC 1h and NQ `--bars 3000 --skip 500` |
| The verifier's own Pine twin (`tests/fixtures/s4_verifier_probe.pine`, written from ARCH, validity rule in seconds) under PineTS 0.13.1 | `compare_pinets.py`, exact, warm-up 0, card titles + `pdT`, `t STF`, 240 high/low | MATCH on NQ 1h (87,794 values), ES 5m `--bars 8000` (112,000), ES 5m `--skip 8000` (123,004), BTC 1h `--bars 8000` (112,000), GC 1h (15,218), and the NQ D chart (EQUAL branch, 2,770). 0 `missing_timeframes` intraday |
| Planted defects (card section 4) | the same twin | An `nz`'d flag: 1 extra flag, at NQ bar 4. A `var` copy refreshed on `newD`: na on NQ bars 4-26 (23 bars). Both fail, as the card says |
| Hand values | raw data rows | NQ bar 4 (Sun 2025-03-23 17:00 CDT): PDH 19,977.5 and PDL 19,801.25, the partial Friday; `newD` 0. Bar 27: PDH 20,409.5 and PDL 20,050.5; first `newD`. Bar 142: first PMH 20,536.75 and PML 18,976.75, the March bars 0-141. ES DST week (2026-03-08): 240 buckets stay at 17/21/01/05/09/13 local across CST→CDT. PDH on Mon 03-09 = 6,854.0 = the Fri 03-06 trading date's high (276 bars). NQ Thanksgiving 2025: the PDH after the short Nov 28 trading date is 25,368.0. PWH is 25,376.0 (week of 11-24). PMH is 26,266.0 (Nov) |
| Pine semantics (docs mirror) | `type_system.md` :907 (every comparison with na is false), `other_timeframes_and_data.md` :245 and :426 (lookahead_on + `[1]`), `reference/timeframe.md` :183 (`timeframe.in_seconds`, M = 2,628,003 s) | as the reference uses them |
| Experiment-code claim | `e3lib.build_levels`: `avail` = b, the period's last bar. It skips the first period (`a == 0`), the last incomplete period and holes | as section 5 states |
| Recorded outputs | re-run with the current script | all seven SHA-256 values in section 6 unchanged |

**Fixes.** The first two were made by an earlier, interrupted verifier pass. An automated sync commit, `6d5fa6a`, captured them, and they are recorded here.

1. `htf_levels` decides EQUAL in seconds and returns the chart's own `high[1]`/`low[1]`/`time[1]`. Before, a chart TF spelled `1440` with a `D` request reached the provider, found no sub-series and gave na. The S4 datasets are unchanged.
2. `--dump-htf` is now recorded in the sidecar (`htf_dumps`). Before, it was written to a dict after the sidecar had been saved, so it was lost.
3. Tests: `TestVerifierAdditions` (4 tests), and the fixture `s4_verifier_probe.pine`.

**Residual (not fixed here).** `refcommon.git_info` strips the porcelain output before it slices each line. This cuts the first character off the first `dirty_ref_paths` entry (`pex/...`). It is a sidecar-only provenance defect in the shared layer, which is not this reference's file.
