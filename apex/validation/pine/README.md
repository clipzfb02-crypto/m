# Offline Pine toolchain (APEX validation harness)

Three tools for checking Pine Script v6 files without TradingView. None of them is TradingView's compiler or runtime. What each one can and cannot prove is set out in [`../../research/OFFLINE_TOOLCHAIN.md`](../../research/OFFLINE_TOOLCHAIN.md); read it before you quote a result.

| File | What it does |
|---|---|
| `validate.cjs` | Runs the static checks: `pinescript-v6-validator` plus the APEX lints APX1-APX7. The exit code is non-zero on any error. |
| `run_pinets.mjs` | Runs a `.pine` file in PineTS on local OHLCV data and exports every plot series, alert event and drawing count to JSON. It works as a CLI and as a library. |
| `repaint_test.mjs` | Three tests: **prefix** (no-repaint), **start** (start-point parity) and **live** (realtime approximation with a simulated clock). |

## Install

Node 18 or later is the validator's declared requirement (`engines`); PineTS declares none, and only Node 22.23.5 has been tested. Versions are pinned because PineTS parity changes between releases.

```bash
cd apex/validation/pine
npm install --no-save pinets@0.13.1 pinescript-v6-validator@0.4.3
```

- `node_modules/` is git-ignored (`apex/.gitignore`). Do not commit it.
- `--no-save` avoids creating a `package.json` or lockfile here. Every result file records the PineTS version it ran with.
- PineTS is AGPL-3.0 and is used here only as a development tool. It is never shipped with the indicator.
- 0.13.1 is the newest PineTS on npm (checked 2026-11-29 and again by R10 on 2026-12-04; 0.4.3 is still the newest validator). The 0.14.0 changelog in the study's clone lists fixes for two divergences found here, `barstate.isrealtime` and `time_tradingday`. Upgrade only as a controlled change, and re-run the probe suite after you do (OFFLINE_TOOLCHAIN.md §3 and §9).

## Data format

- **Chart data, JSON:** an array of `{open, high, low, close, volume, openTime, closeTime}`.
  - Times are epoch milliseconds, UTC.
  - Each bar is labelled by its open time.
  - `closeTime` defaults to `openTime + timeframe`.
- **Chart data, CSV:** a `datetime,open,high,low,close,volume` header (the time column may also be called `time`, `timestamp` or `date`).
  - ISO times are read as UTC; `--csv-tz America/Chicago` changes that.
  - Epoch seconds or milliseconds in the time column also work.
  - Separate `date` and `time` columns are joined (before R10's third pass only the time-of-day column was read, so every row was dropped).
  - A row whose time or close does not parse is dropped with a warning on stderr; a file in which no row parses is an error. Both used to be silent, which could leave an intermarket symbol empty without any flag.
  - The CME files in `study/amt_data/cme/*.csv` are UTC and load directly.
- **Gzip:** `FILE.csv.gz` and `FILE.json.gz` are decompressed transparently. The data lab's files (`apex/validation/data/<SYM>_<TF>.csv.gz`, epoch-ms `time` column; see `apex/research/DATA_CATALOG.md`) load directly, e.g. `--data ../data/BTC_1h.csv.gz --tf 60 --symbol BTC`.
- **Symbol info:** `--symbol NQ|MNQ|ES|MES|YM|RTY|GC|CL|BTC|EURUSD` uses a preset (default NQ). `--symbol-info FILE.json` overrides any subset of PineTS's `syminfo` fields: on top of the preset when `--symbol` is also given, otherwise on top of a generic futures base.
  - Tick size and point value come from exchange contract specifications.
  - The session and timezone strings imitate what TradingView reports. They are **not verified** against TradingView.
- **Higher timeframes** requested by a script are aggregated from the finest native series that divides them. `--agg` controls how:
  - `session` (the default for exchange sessions) groups by trading date: a CME session that opens at 17:00 CT counts as the next day; W is the ISO week of the trading date and M its month; intraday buckets are anchored at the session open.
  - `grid` (the default for `24x7` symbols) uses PineTS's UTC calendar grid.
  - In every mode, the last higher-timeframe bar of a run that ends inside its period is closed at its last sub-bar, so the chart's last bar sees the forming HTF value, as a realtime bar does (OFFLINE_TOOLCHAIN.md H-9, R-12).
  - `pinets` uses PineTS's own count-and-gap rule. Weekly and monthly bars are wrong with it on CME data (probe P2).
- **Lower timeframes** for `request.security_lower_tf`: `--lower FILE@5`.
- **Intermarket data:** `--symbol-data ES=FILE@60` (repeatable). It serves `request.security("CME_MINI:ES1!", ...)`.
  - Supply it at the chart timeframe or lower. A native series coarser than the chart (e.g. `NQ=NQ_D.json@D` on a 1h chart) would keep its complete last bar in truncated and live runs, which hides a lookahead leak from the prefix test; the harness refuses it in those runs (OFFLINE_TOOLCHAIN.md H-10).
- **Missing data:** a symbol or timeframe that no file can build is served as empty data and reported under `unknown_tickers` / `missing_timeframes`. Treat any such run as invalid for the affected outputs.
- **Missing volume:** an absent volume column, an empty cell, `nan`, or a JSON `null` / `""` loads as NaN (na in Pine). Before 2026-12-03 an empty CSV cell loaded as 0 (H-12).

## Usage

```bash
# 1. static checks (exit 1 on errors; --strict also fails on warnings)
node validate.cjs ../../APEX_ULTIMATE.pine
node validate.cjs --json out/validate.json --quiet ../../APEX_ULTIMATE.pine ../../../indicators/dol_engine.pine

# 2. run in PineTS and export all plots
node run_pinets.mjs --script ../../APEX_ULTIMATE.pine --data NQ_60.json --tf 60 --symbol NQ --out out/nq60.json
node run_pinets.mjs --script S.pine --data ES_60.json --tf 60 --symbol ES --lower ES_5.json@5 --symbol-data NQ=NQ_60.json@60
node run_pinets.mjs --script S.pine --data NQ_60.json --tf 60 --inputs '{"Trading Mode":"Swing"}' --bars 3000 --skip 500
#   --inputs keys may be the input's variable name (calcBars) or its title ("Calculation Depth (bars)")
#   --append debug.pine  appends plot() lines (global variables only) to expose internal series without editing the source
#   --display-offsets    places plot values where the chart shows them (bar + offset); "offsets" in the JSON lists them

# 3. repaint / parity tests (run the built-in controls on the same dataset first)
node repaint_test.mjs --self-test --data NQ_60.json --tf 60 --symbol NQ [--with-live]
node repaint_test.mjs --script S.pine --data NQ_60.json --tf 60 --symbol NQ --mode prefix --alerts --out out/prefix.json   # 6 cuts over the last 500 bars
node repaint_test.mjs --script S.pine --data NQ_60.json --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13 --inputs '{"calcBars":20000}'
node repaint_test.mjs --script S.pine --data NQ_60.json --tf 60 --symbol NQ --mode start --skips 250,1000 --out out/start.json
#   PENG-10 rule (>= 98% over the last 1,000 bars, disagreements gone within 2*H bars; H = 30 here):
node repaint_test.mjs --script S.pine --data NQ_60.json --tf 60 --symbol NQ --mode start --skips 250,1000 --tail 1000 --min-agree 0.98 --converge-within 60
node repaint_test.mjs --script S.pine --data NQ_60.json --tf 60 --symbol NQ --mode live --live-bars 8 --ticks 3 --live-window 1200 --alerts --out out/live.json
node repaint_test.mjs --script S.pine --data ES_60.json --tf 60 --symbol ES --mode live --live-bars 12 --ticks-from ES_5.json@5   # real 5m ticks
node repaint_test.mjs ... --signals "DOL Price,DOL Score"   # restrict the comparison to named plots
```

Converting a CME CSV to JSON is optional, because CSV loads directly. If you do want JSON, this is the shape:

```bash
node -e "const fs=require('fs');const [i,o,m]=process.argv.slice(1);const L=fs.readFileSync(i,'utf8').trim().split('\n').slice(1);fs.writeFileSync(o,JSON.stringify(L.map(l=>{const v=l.split(',');const t=Date.parse(v[0]+'Z');return{open:+v[1],high:+v[2],low:+v[3],close:+v[4],volume:(v[5]||'').trim()===''?null:+v[5],openTime:t,closeTime:t+m*60000}})))" NQ_1h.csv NQ_60.json 60
```

## Reading the results

- **`validate.cjs`**
  - It prints validator findings (severity 0 = error) and APEX lints.
  - APX1 and APX3 errors are TradingView compile errors or future leaks; fix them. APX1 covers reassigning a global **or a parameter** inside a function (both are compile errors), including a single-line body such as `f(x) => x := x + 1` (missed before R10's third pass). APX3 checks every element of a requested tuple separately. An offset held in a variable (`high[n]`) is an APX3 **warning**: it is safe only if the offset is at least 1 on every bar.
  - APX3 warnings mean a `request.security(..., lookahead_on)` evaluates a user function whose returned value (its last top-level line) has no visible `[n>=1]` offset. Fix it or review it and suppress it with a reason. APX3 info (every returned element is offset) still needs a review: the lint does not see a mixed expression such as `close[1] + high`, nor a value returned from inside an `if` block (OFFLINE_TOOLCHAIN.md §2.2, limits).
  - APX2 warnings are lazy-evaluation hazards; review them. Since R10's third pass they also cover a user function or method in a lazy operand whose body uses `ta.*`/`request.*` or the `[]` history operator, directly or through another function (TradingView's CW10003 warning covers the same case).
  - APX6 warnings are plots shown with a negative `offset` (back-dating a pivot or signal); remove them from signal plots.
  - APX7 warnings are `request.security()` calls with `lookahead_off` on another timeframe: they return the forming higher-timeframe bar on realtime bars and repaint after a reload. Use `expr[1]` with `lookahead = barmerge.lookahead_on`. This is the guard that does not depend on the aggregation mode (see below). A `lookahead` argument that is not a literal (`lookahead = la`) is also reported here, as unresolved. The reference manual's alternative, an index switch on `barstate.isrealtime` with `lookahead_off`, is flagged too; review it, and note that PineTS gets `barstate.isrealtime` wrong on the last bar (R-4), so it cannot be tested offline.
  - APX4 and APX5 are inventories, not defects:
    - APX4 lists constructs whose realtime behaviour cannot be tested offline;
    - APX5 lists constructs on the PineTS parity register, whose PineTS results must be triaged. Its weekly/monthly entry reads string literals (`"W"`, `"1M"`, `"2D"`), also inside or after one nested call (`f_tfSafe("W")`, `ticker.new(...)`); a timeframe held in a variable or an input, or a literal two calls deep, is not detected.
    - Since R10, APX5 also flags `time_close(tf)`, a negative `bars_back`, and intraday `time()` / `timeframe.change()` calls. PineTS 0.13.1 gets these wrong (parity entry R-13): a negative `bars_back` gives na, `time_close("D")` gives the session open, and intraday `time("240")` uses a UTC grid that differs from its own `request.security("240")` buckets. Logic gated on them (e.g. "has the HTF bar just closed?") is not exercised correctly offline. `timeframe.change("D")` and `("W")` are correct.
  - The validator's own S1 warning suggests `lookahead=barmerge.lookahead_off` as a fix. Do not follow that: `lookahead_off` still repaints in realtime (APX7). Use `expr[1]` with `lookahead_on`.
  - Suppress a lint you have reviewed with `// apex-ignore: APX2` on that line.
- **`run_pinets.mjs` output JSON:**
  - `meta` records the script and data SHA-256, the versions, the provider requests, and the unknown or missing data;
  - `times` holds the bar open times;
  - `plots` maps each title to one value per bar, with null for na. A repeated title gets a suffix (`x`, `x#1`) and an untitled plot is keyed by position (`#2`), so give plots unique titles when you compare two versions of a script (probe P15, OFFLINE_TOOLCHAIN.md §11);
  - `alerts` holds alert events (`alertMode all` fires on every historical bar; `realtime` fires only on the last bar, which PineTS treats as realtime even on a closed dataset, unlike TradingView: parity entry R-7);
  - `warnings` holds PineTS runtime warnings;
  - `drawings` holds live object counts at the end.
- **`repaint_test.mjs`:**
  - exit 0 = PASS, 1 = a difference was found, 2 = harness error (including an exception inside the live replay, which exited 1 before R10's third pass);
  - each mismatch reports the bar, its time and both values;
  - `prefix` must be identical for every confirmed signal. Plots are compared where the chart displays them (bar + plot `offset`), because PineTS keeps a negative offset only as a display option; `--raw-offsets` compares the computing bar instead. A plot that has an offset is **also** compared at its computing bar (`computing_bar_mismatches`; both must be 0): with a positive offset the newest values before a cut are displayed beyond it, and a display-only comparison missed them (H-17, control C3). With `--alerts`, events are compared by (bar, type, title/id) as `differing_keys` and also with their message text as `differing_messages`; both must be 0. A prefix test only sees dependencies that cross a cut, so use several cuts;
  - for `start`, the report gives agreement % (all common bars and, with `--tail W`, the last W bars) and the number of bars until the runs converge, counted to the **last** disagreement (`bars_to_converge` = last mismatching bar + 1 − start). `--converge-within` gates on that strict reading: one isolated disagreement late in the sample fails it even if every run of disagreements is short. PENG-10's wording also admits a per-episode reading; state which one a test uses (OFFLINE_TOOLCHAIN §4.4 c, T5);
  - for `live`, the synthetic ticks (`--ticks N`) follow the colour rule: a bull bar goes O→L→H→C and a bear bar O→H→L→C, so the bar's low (bull) or high (bear) prints first whatever its distance from the open. It reports confirmed-value mismatches, provisional churn, and alert events on unconfirmed ticks or true on more than one tick of a bar. With the default `fresh` engine each tick is a separate run, so the once-per-bar dedup of `alert.freq_once_per_bar` is not emulated: the duplicate count is an upper bound, not the number of alerts TradingView would send. Other symbols (`--symbol-data`) are served with their complete current bar on unconfirmed ticks, so provisional intermarket values and unconfirmed-tick alerts can see that symbol's close.
  - A `prefix` run with the script's default calculation window also measures **reload dependence**: if a script limits its work to `bar_index >= last_bar_index - N`, its past values change when the chart is loaded later. Run once with the window covering all bars (true repaint) and once with defaults (reload effect), and report both.

## Controls (proof that the tests can fail)

`node repaint_test.mjs --self-test --data D --tf TF --symbol S` runs a built-in control script through the prefix and start tests and asserts the expected pattern:
- flagged: lookahead without an offset, `lookahead_off`, a `last_bar_index` window, a centred high displayed with `offset = -5` (back-dating), and (in start mode) cumulative state;
- passed: `[1]`+`lookahead_on` and a late-confirmed pivot.

`--with-live` adds the live approximation on the same controls: `[1]`+`lookahead_on` and the late pivot must give 0 confirmed mismatches; `lookahead_off` and lookahead without an offset must be flagged.

How `lookahead_off` is caught: in every truncated or live run, the last higher-timeframe bar is partial, and the provider closes it at the last available sub-bar. On the chart's last bar PineTS therefore returns the forming HTF value, which is what a realtime bar shows on TradingView. Historical bars keep the previous completed HTF value, so a `lookahead_off` read differs on the prefix's last bar and on each live bar's confirmed value. Until 2026-11-30 the `grid` mode (24×7 symbols) kept the calendar close instead, and both controls passed falsely on BTC (OFFLINE_TOOLCHAIN.md, H-9). `validate.cjs` APX7 flags the same pattern statically, whatever the mode.

Run it on every dataset you test. A test that has never failed on a known-bad input proves nothing. Use several prefix cuts (the default is 6): a lookahead leak is invisible at a cut where the forming higher-timeframe bar already shows its final value. With only two cuts on GC 1h, the leak passed because the day's high was already in at both cut points.

## Not reproducible offline (mark NOT RUN unless approximated and labelled)

None of these can be reproduced here:
- the TradingView compile itself;
- Bar Replay;
- true tick-by-tick realtime, including server-side alert execution, alert-dialog "repaint" warnings, the history limits of each plan, and the Profiler;
- strategy fills that match TradingView's broker exactly;
- logic that depends on `time_close(tf)`, `time(tf, bars_back = -k)` or intraday `time(tf)` grids (PineTS divergence R-13; TradingView's 240 alignment for CME is unverified).

The `live` mode is an approximation and must be reported as one.
