# Changes to the library after the independent check (31 December 2026, before any rule was run)

PLAN.md, all rules, thresholds, gates and tolerances are unchanged. Function names and arguments are unchanged. Old version: `../lib_check/orig_lib/`, old control tables: `../lib_check/orig_results/`.

## Bugs fixed in edgelib.py
1. **Bootstrap crash.** A redraw without any day in a position has a standard error of 0; the code stopped with ZeroDivisionError. This could have hit a rule with few trades on a short L*, during the one run on the locked data. Such a draw is now left out, as the code already intended. (`_boot_stationary`, `_boot_months`)
2. **Crash with two regressors** when one is constant or both move together. The other one is now used alone. Normal cases give the same numbers. (`_fit`)
3. **Crash in the report** for a period of 1 to 9 days: missing keys. (`_alpha`)
4. **Look-ahead check was blind in cut mode to a wrong exit.** An exit at today's close that uses tomorrow's close gave 0 failures in 50 cuts; now 14 in 50. Exits on the cut day are now compared. (`lookahead_check`)
5. **Second-coder comparison was wrong for a rule on several markets** (test 3): two identical lists matched to 33%. It now pairs by an optional `market` column, or else by the order of the entry price. (`compare_trades`)

## CONTRACT.md
- Test 15: days held for financing, rolls and bill charge = exit date minus entry date (Sunday 18:00 to Monday = 1 day). It said `calendar_days(dates)`, which gives 3.
- t03 trades need a column `market`.
- A position closed on the last day of the data gets its real exit time, not NaT.

## test_lib.py
Five new tests, one for each bug above (36 in all).

## Not changed, only confirmed
Alpha, Newey-West, both bootstraps, Welch, Holm, cost table and extras, sessions, calendar, bill rate, gates, labels, report numbers and placebo helpers matched separate code (`../lib_check/*.py`).

# Change after the second-coder comparison of tests 18 to 20 (31 December 2026, before any p value of a rule was printed)

6. **False alarms of the look-ahead check for a rule that signals at a daily close and fills at the next open** (test 9; notes/LIB_BUGS_daily_a.md point 1, LIB_BUGS_daily_b.md points 1 and 2). Only the check changed, no return, cost, statistic, gate or rule. (a) Scramble mode: the `open` and `adj_open` of a daily row count as known from 09:30 of its date, not from 16:00 (`_scrambled`; crypto unchanged). (b) Cut mode: a trade signalled on the cut day but filled later is left out, because the cut run has no price for it; the scramble mode compares it (`lookahead_check`, `_signals` now also compares `entry_time`). Because of (b), a one-day leak in such a rule is caught by the scramble mode only, so always run both modes. Two new tests, one with a planted leak (38 in all). Old files: `../match/slow/lib_before/`.

# Change after the second-coder comparison of tests 1 to 4 and 15 (31 December 2026, before any p value of a rule was printed)

7. **Average price rounded to 1e-7 of a point** (`mean_price_at`). A price exactly equal to the average came out above or below it by the last bit of the sum, so the strict "P < VWAP" could be true at equality. One trade of test 3 changes (Hang Seng 2013-07-03, 17,783 to 17,782 trades), none of test 1. No other function changed; the 38 tests pass. Old file: `../match/intraday/edgelib_before.py`.
