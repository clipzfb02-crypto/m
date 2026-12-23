# Phase 6: results in short

Real validation run of `apex/APEX_ULTIMATE.pine`, sha256 `3d5718de…`, 2026-12-23. 19 machines, 1,579 rows: 1,418 DONE (work steps without a verdict), 103 PASS, 47 FAIL, 11 NOT RUN.

**How to read this.** All tests are offline, on past or made-up data, with PineTS in place of TradingView. Nothing here was run on TradingView or fbcharts. The raw run files are not in the repository, because they hold licensed market data. Rulings and causes: VALIDATION_PLAN DEV-105. Every failure, one by one: [FAILURES.md](FAILURES.md). Red-team tests: [REDTEAM_60.md](REDTEAM_60.md).

**Bottom line.** No failure was traced to a wrong target, level or alert of the script. But the full plan did **not** pass: some checks failed for reasons outside the script, one is a real limit of the range cone, and some things could not be tested. The merged table is kept as it is.

## Acceptance criteria

The merged table reads NOT PASSED or FAIL on every criterion in scope, because the pre-flight row VP-0a failed: two made-up test files had no 30-minute data. The rule says that no other row is read then. The last column shows what stands behind each row without that one.

| Criterion | Merged table | Without VP-0a |
|---|---|---|
| AC-1 static checks | NOT PASSED | all parts PASS |
| AC-2 formulas | NOT PASSED | all parts PASS |
| AC-3 script against the independent Python build | FAIL | FAIL: 34 of 471 pairs, none in a target, level or alert (below) |
| AC-4 no repaint | NOT PASSED | VP-R1, R2, R4, R5, 0c PASS. VP-R6 and VP-R7 could not be tested in full |
| AC-5 same result from a later chart start | FAIL | FAIL: known start effect |
| AC-6 invariants and honesty | FAIL | FAIL: one alert text that the check's word list does not know. Tooltips NOT RUN |
| AC-7 60 red-team tests and stress checks | FAIL | FAIL: causes in FAILURES.md. No script defect found |
| AC-8 budgets | NOT PASSED | the counts PASS (22 plots, 8 requests); the rest is NOT RUN |
| AC-11 chance-line gate | NOT PASSED | PASS: worst false-show rate 1.0% (95% interval 0.5% to 1.8%), limit 2% |
| AC-12 range between anchors | NOT PASSED | PASS |
| AC-13 range holds at least 74% | FAIL (wording only) | FAIL: ES 5m 72.8% and NQ 5m 72.7%, 60 bars, volatile times |
| AC-15 Draw Score orders reach | NOT PASSED | PASS. Random levels at the same distances do about as well |
| AC-16 check on the real platform | NOT RUN | needs the user |
| AC-9, 10, 14 | out of scope | out of scope |

"Without VP-0a" is a reading aid. It is not a pass.

## What was found

| Finding | Kind | Effect for the user |
|---|---|---|
| Adding candles, loading again, playing candles in: 0 differences on finished candles (BTC, ES, GC, NQ; ES for live play) | good result | see USER_GUIDE section 10 |
| A chart that starts later can show another side or target for a while. Same side on 99.3-99.9% of bars; last 1,000 bars identical in every pair | known limit | compare only charts with the same start date |
| The 80% range held about 77-79% overall, but about 73% on ES and NQ 5m in volatile times | real limit | stated in the guide |
| Weekly chart: the Python build has no monthly data, so 20 of 472 bars differ. All 6 monthly targets of the script match months rebuilt from the 60-minute bars | gap of the Python build, not caught by the plan | none found |
| Same market with different tick rounding: target equal on 98.4-99.2% of bars. With identical tick geometry: 0 differences on 3 x 2,000 bars | test data | none |
| The first day and week in a file give no "new day" or "new week" flag | rule of the script, stricter check | none |

## Not tested

- TradingView and fbcharts: compiling, bar replay, live alerts, looks and speed.
- VP-R6 and VP-R7 in part: some alert classes, and higher-timeframe details that never came up in the data.
- Tooltips, tables and object styles; label texts beyond 80 characters.
- Unseen data: all statistics use data that was also there when APEX was designed.
