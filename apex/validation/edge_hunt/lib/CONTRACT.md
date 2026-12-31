# Contract between the library, the rule modules and the runner

The rules, thresholds and gates are in `../PLAN.md`. This file only fixes how code talks to code. If the two disagree, the plan wins; write the question in `../notes/AMBIGUITIES.md`.

Run everything with `nice -n 15`, one process at a time, under 2 GB.

## 1. Rule module

One file per test: `t01.py` ... `t20.py` (t05, t06, t16 are dropped; crypto only t20).

```python
import edgelib as el
META = el.meta("t11")                 # periods, lags, block, ceiling, regressor names: never type them by hand
NEIGHBOURS = {"rsi5": {"thr": 5}, ...}
SECONDARY  = {"IWM": {"key": "etf_IWM"}, ...}

def run(P=None, end=None): ...        # -> el.Result
def placebo(rng, base): ...           # -> el.Result, one placebo run as gate 4 says for this test
```

- `P` overrides rule parameters. `P=None` is the rule of the plan.
- `end` is a cut date (last day included). Pass it to every loader call, `load(key, cols, end=end)`. Nothing after it may be read. The calendar is exempt: holidays are known in advance.
- `run()` returns the whole path up to the end of the data, also past 2022 when the locked files are used. No date limit in the rule code except the ones the plan names.
- `placebo(rng, base)` gets a numpy Generator and the Result of `run(end="2022-12-31")`. It must not call `run()` again: keep what it needs in `base.extras`.
- No printing, no files, no randomness in `run()`.

`META` keys: `id, name, type ('A' or 'E'), family, D, C, L` (each `(from, to)`, both days included; C of t10 is a list of two pairs), `Lstar_from, block` (days or `'month'`), `nw_lag, regressors` (list of names), `ceiling, needs` (extra checks of gate 5), `ppy` (days a year: 252, crypto 365), `market`.

## 2. Result

`el.Result(daily, trades=None, weights=None, events=None, controls=None, variants={}, extras={})`

**daily** (use `el.make_daily(index, gross, x, e, cost_base, cost_stress, **more)`)

| Column | Meaning |
|---|---|
| index | dates without time, unique, increasing. A return belongs to the date on which it ends (data rule 7) |
| `gross` | return of the rule before costs, as a fraction. 0 on days without a position |
| `x_<name>` | benchmark return of each regressor in `META['regressors']` |
| `e_<name>` | exposure to that benchmark on this day (signed, held during the return that ends today) |
| `cost_base`, `cost_stress` | all costs of the day, positive numbers. net = gross - cost |
| `held` (optional, bool) | day with a position. Default: any `e_` not 0. Type E and weight rules should give it |
| `suspect` (optional, bool) | day that uses a session with a suspect bar. Reported only (data rule 3) |

- One row for every trading day from the first day on which the rule could trade (after its warm-up), flat days included. Days that data rule 2 makes invalid are left out for the session rules (t01 to t04). No NaN anywhere.
- Regressor names: `mkt` (t01 to t03, t08 to t15, t17), `stock, note` (t07), `spx, book` (t18, t19), `hold, sized` (t20).
- Exposure for the exposure-matched difference is summed over the regressors: give the exposure once. t07: +W for `stock`, -W for `note`. t18, t19: `e_spx` = 0, `e_book` = net position of the book divided by the net size of the always-long book. t20: `e_hold` = 0, `e_sized` = the rule's weight divided by the always-long weight of the same sizing.

**trades** (needed unless `weights` is given): `signal_time, entry_time, exit_time` (Timestamps in the clock of the market), `direction` (+1, -1), `entry_px, exit_px` (the prices used for the return, so adjusted for ETFs), `size`, and `net` (net return of the trade at base cost; needed for the share of the best 5 trades). A trade belongs to the period of its entry_time. A reversal closes one trade and opens another. A position kept without a trade is one trade. A position still open at the end of the data is listed too, with `exit_time` = NaT, `exit_px` = the last price and `net` so far, **also when it was opened at the very last close** (the look-ahead check compares the signals of the cut day). A position that the rule closes on the last day of the data is closed: give its real `exit_time`, not NaT (the check compares the exits of the cut day too). Close of a US day = 16:00. A rule on several markets (t03) adds a column `market`; `compare_trades` needs it to pair trades with the same time.

**weights** (t07, t18, t19, t20): DataFrame, index = date on which the weight was decided, one column per market.

**events, controls** (t04): events `date, direction, gross, cost_base, cost_stress`, one row per trade; controls `date, ret`, one row per control day, long return of the same clock window. `daily` is still needed (0 on days without a trade; no x or e).

**variants**: daily frames in the same format at base cost.
- `next_open` (t07, t08, t11 to t14, t17): same signals, filled at the next day's open. The 09:30 fills pay `thin_fill_cost`.
- `c1555` and `c1559` (t11 to t14, t17): the check of section 3 on the 1-minute index file, signal up to 15:55 with the fill at the 15:59 close, and signal and fill both at the 15:59 close. Both start after 250 days of that file.
`META['needs']` says which are required. A missing one fails gate 5.

## 3. Costs: conventions both coders must share

- `trade_cost(position, market, stress)`: `position[t]` is held during the return that ends on day t. Half a round trip per unit traded. Opening is charged to the first day held, closing to the last day held, a flip to both. An open position on the last row is not closed.
- `index_carry(position, days, market, stress)`: every close-to-close or overnight equity index position (also when an ETF stands in for the future): t07 stock leg, t08, t11 to t15, t17. `days` = calendar days held: `el.calendar_days(dates)` for close-to-close positions. t15 is bought at 18:00 and sold at 15:55 of a later day: exit date minus entry date (Sunday evening to Monday = 1, not 3), in the rule and in its always-long benchmark.
- `cfd_long_charge(position, days, bill)`: t15 only, for the rule and for its benchmark, with the same `days`.
- `thin_fill_cost(n)`: each fill at the 09:30 open or 18:00 reopen. Not doubled in the stress run.
- `etf_short_borrow`: trend tests. Futures rolls there: `rt_cost(market, stress) * abs(position)` on each roll day.
- `rt_cost(market, stress)`: one round trip as a fraction. Markets: NQ, ES, DAX, CAC40, FTSE100, NIKKEI225, HSI, ASX200, ZN, ZB, GC, 6E, 6J, 6B, CL, SI, HG, NG, ZC, ZS, ZW, ETF_TREND, DONCH (10 bp a side), and SPY, QQQ, IEF, TLT mapped to their future.
- Benchmarks (`x_`) carry no costs, except the CFD charge of t15.
- `old_tick_rt_bp(market, price)`: report only.

## 4. Data and calendar

- `load(key, columns=None, end=None)`; the folder is `EDGE_DATA` (default `split/open`). The time column is always returned. It stops on a missing file and, in the open folder, on any row after 2022-12-31. In another folder a file that holds only rows from 2023 on is joined to its open rows, and the holes of NAS100 between 2023-02-20 and 2023-07-28 are filled from `NQFUT.parquet` (data rule 1).
- `etf_returns(key, end)`: `cc, co, oc, oo, bill, cc_x, co_x` from the adjusted columns.
- `bill_rate(dates)`, `bill_return(dates)`: data rule 5. The value dated d is usable from the next business day; actual days / 365.
- `session_matrix(key, end)`: `dates, valid, O, H, L, C` (day x minute, NaN = no bar), `open_min, close_min, lunch, suspect`. Only days with `valid` may be traded or used in a lookback.
- `price_at(S, "10:00")`: close of the last bar that ended at or before that time, at most 5 minutes old. `price_at(S, "16:00")` is the 15:59 close. `next_open(S, "14:45")`: (price, minute) of the first bar from that time on. `mean_price_at(S, T)`: the average price of test 1.
- `calendar()` (`full`, `early`; 1981 to 2026), `month_position(dates)` (`from_end`: 1 = last trading day), `next_trading_day`, `calendar_days`.
- `wilder_rsi(close, n)`, `sma(x, n)`.

## 5. Placebo helpers

- Timed rules on one market (t11 to t15): `placebo_shift(base, rng)`; it needs gross = sum(e * x). Rules with many markets shift their own weight table by `random_shift(n, rng)` rows, costs with it.
- Day rules (t01 to t04): `other_day(n, rng)` gives for every day the row of another day; apply that day's entry times, exits and directions to the prices of this day.
- Fixed-date rules (t07 to t10, t17): `random_other_dates(dates, n, rng, exclude, weekday)` or `random_blocks(n_days, n_blocks, length, rng, forbidden)`.
- 1,000 runs per test: aim for a few milliseconds each (arrays in `base.extras`, no file reading).

## 6. Runner

```python
ev  = el.evaluate(module)             # gates 1 to 6 on open data; gate 7 too if EDGE_DATA holds later rows
row = el.to_row(ev)                   # one flat row of results/open.csv
el.neighbour_share(module)            # "x of y neighbours have positive alpha", isolated peak yes or no
el.apply_lock(evs)                    # after the lock: Holm over the k opened tests with a ceiling above CANDIDATE
el.lookahead_check(module, 50)        # [] = passed. Shows no returns
el.compare_trades(a.trades, b.trades) # second coder, needs 99.5%
```

`ev["gates"]` holds every sub-check as True, False or None (does not apply). `ev["label"]`: on open data FAIL or TO LOCK, after the lock PROVEN, REPLICATED, CANDIDATE or FAIL. `ev["numbers"][period]` holds the report numbers for `open` (D and C together), D, C, L, Lstar. `evaluate` prints nothing, but it computes returns: rule authors must not call it on a real rule. To check a module use `check_result(run(end="2022-12-31"), META)`, `lookahead_check` and trade counts.

Statistics: (a) Newey-West with a normal tail, or Welch with a t tail; (b) studentised bootstrap, 20,000 draws, seed 20261231, stationary blocks for t01 to t07, t11 to t20, whole calendar months for t08 to t10 (standard error by month as well), events and controls by calendar month for t04. The larger p counts. Placebo: 1,000 runs, seed 20261231.

`X1` and `X2` in `controls.py` have the same interface and go through the same runner: `el.evaluate(controls.X1())`.
