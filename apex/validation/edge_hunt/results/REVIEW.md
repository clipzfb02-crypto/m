# Independent review before the lock is opened (31 December 2026)

**Result: no bug found, no fix made, nothing rerun. The lock can be opened.** This says the numbers are computed as the plan asks. It does not say that any rule has an edge.

My code is in `review/`. It does not import `lib` or `rules_a`. I had read their code and the list of readings (notes/AMBIGUITIES.md) before writing mine, so a misreading of the plan that we share is possible. I checked every rule against the text of PLAN.md again for that reason.

## 1. Recomputed from the raw open files

Every qualified test, plus the two that stopped with the smallest p after them and could be compared (t15, p 0.076; t04, p 0.574). For the 15 type A tests the net return of every single day is equal (largest difference under 0.0001 bp), and so are benchmark, alpha, t and Newey-West p. The bootstrap uses my own random numbers, so it differs a little.

| Test | Alpha per year, mine / open.csv | t | p, mine / open.csv |
|---|---|---|---|
| t01 | 6.637% / 6.637% | 3.17 | 0.00075 / 0.00080 |
| t02 | 5.523% / 5.523% | 1.92 | 0.02730 / 0.02730 |
| t07 | 6.283% / 6.283% | 2.93 | 0.00169 / 0.00169 |
| t08 | 3.597% / 3.597% | 1.90 | 0.04435 / 0.04720 |
| t09 | 3.752% / 3.752% | 2.65 | 0.00397 / 0.00397 |
| t10 | 1.350% / 1.350% | 3.67 | 0.00020 / 0.00012 |
| t11 | 3.732% / 3.732% | 3.80 | 0.00007 / 0.00010 |
| t12 | 2.794% / 2.794% | 2.21 | 0.01355 / 0.01355 |
| t13 | 9.012% / 9.012% | 3.54 | 0.00020 / 0.00020 |
| t14 | 4.542% / 4.542% | 2.70 | 0.00347 / 0.00347 |
| t17 | 3.082% / 3.082% | 2.61 | 0.00455 / 0.00455 |
| t18 | 6.427% / 6.427% | 3.67 | 0.00015 / 0.00012 |
| t19 | 5.364% / 5.364% | 3.53 | 0.00021 / 0.00035 |
| t20 | 10.279% / 10.279% | 3.11 | 0.00093 / 0.00093 |
| t15 (stopped) | 3.101% / 3.101% | 1.43 | 0.07725 / 0.07613 |
| t04 (stopped) | -0.889 bp per trade / the same | -0.17 | t compared only, 276 trades both |

Also equal: net and alpha in D and C, net at stress cost, the next-open fill (7, 8, 11 to 14, 17) and both versions of the 15:55 check (11 to 14, 17).

Gate 4 with my own code and 10,000 draws (4,000 for t01, t02, t18, t19, t20): t08 95.9%, t12 96.0%, t19 97.0%, t18 97.5%, t02 99.2%, all others above 99.9%. The two close calls hold. For t07 I moved the whole path instead of the split version of the runner. For t17 I also drew from all Mondays, falling ones included: 99.98%, so the weak placebo of that test is not what lets it pass.

## 2. Too good to be true?

No data or timing error found:
- Clock: Nasdaq prices start to move at 09:30 New York in every year, also in the weeks when US and UK clocks are 4 hours apart. The S&P file shows the same jump at 09:30 in those weeks, in 2012 with an equally large one at 10:00. Close-to-close moves of the index files match QQQ and SPY of the same day (correlation 0.98 to 1.00 each year), not the day before or after.
- Duplicates: none in the ETF files and the two US index files (the loader stops on one in any file). Dividends: adjusted returns equal price plus dividend within 0.09% on every day of all 16 ETFs; no jump of the factor without a dividend, no split left in. QQQ has one doubtful (2010-06-25, 0.2%) and one missing dividend (2020-09-21), too small to matter.
- Futures: moves inside a contract equal the raw prices; t10 does not earn on roll days (0.5 bp against 6.1 bp on other held days), and IEF instead of ZN gives the same picture for 2002 to 2012.
- Look-ahead: the library check was run again with other random moments (40 per test, 12 for t01 and t02): 0 failures in 14 tests. 38 of 38 unit tests pass.

What the results hang on (alpha per year, t). Information only, no gate:

| Test | All | Without the best 10 days | Without 2008 and 2009 | 2015 to 2022 only |
|---|---|---|---|---|
| t01 | 6.6% (3.2) | 4.2% (2.0) | same | 7.7% (2.9) |
| t02 | 5.5% (1.9) | 3.0% (1.1) | same | 6.4% (1.7) |
| t07 | 6.3% (2.9) | 2.7% (1.7) | 3.2% (1.8) | 3.7% (1.2) |
| t08 | 3.6% (1.9) | 1.4% (0.8) | 2.5% (1.5) | 1.6% (0.6) |
| t09 | 3.8% (2.7) | 1.9% (1.6) | 3.0% (2.2) | 2.6% (1.1) |
| t10 | 1.4% (3.7) | 1.1% (3.0) | 1.4% (3.7) | 2.5% (3.5) |
| t11 | 3.7% (3.8) | 2.6% (2.4) | 3.3% (3.1) | 2.0% (1.1) |
| t12 | 2.8% (2.2) | 0.7% (0.5) | 2.6% (2.0) | 0.6% (0.3) |
| t13 | 9.0% (3.5) | 6.4% (2.7) | 7.7% (2.9) | 7.1% (1.7) |
| t14 | 4.5% (2.7) | 3.1% (2.0) | 3.4% (2.1) | 2.3% (0.6) |
| t17 | 3.1% (2.6) | 1.5% (1.6) | 2.1% (1.9) | 4.1% (1.7) |
| t18 | 6.4% (3.7) | 5.5% (3.2) | 6.3% (3.5) | 6.4% (1.6) |
| t19 | 5.4% (3.5) | 4.6% (3.1) | 5.1% (3.3) | 1.6% (0.5) |
| t20 | 10.3% (3.1) | 5.9% (2.3) | same | same |

Taking away only the best days always lowers a result; the point is how much is left. Weakest: t08 and t12. One day, 28 October 2008, is the best day of t07, t08, t09, t14 and t17, so these are not five separate proofs. t07 loses half without 2008 and 2009.

t14 stands on thin ground: on the same days from late 2011 on, SPY gives 1.5% (t 0.6), the index file -0.4% at 15:59 and 2.8% at 15:55. The gap comes from a few days (for example 2020-06-11), so its 15:55 gate is met by noise. The literal gate is still met.

Data rule 2 drops 37 of 3,014 full Nasdaq days, among them 2015-08-24 and 9, 12, 16 and 18 March 2020. A live trader would have been in the market on such days.

## 3. Gates and QUALIFIED.json

Rebuilt from the numbers in open.csv: all 17 rows give the same gates, the same 14 tests and k = 12. t08 is under 0.05 by a small margin with the plan's seed (0.0472) and with mine (0.0444).

## 4. run_locked.py

I made my own invented prices for 2023 to 2026 with four kinds of Nasdaq hole days, ran `run_locked.py --dry`, filled the holes with my own code and computed L, L*, p, Holm (statsmodels) and labels myself. All 14 tests agree in net mean, alpha, t, Holm p and label; bootstrap p within random error. Hole days with fewer than 30 shared minutes are skipped as the plan asks.
The label rule was also run on 20,000 made-up sets of gate results (all four labels occur): 0 wrong labels, 0 wrong k. L* dates and period limits are those of the plan. The run needs FROZEN.txt, refuses a changed file (tried with a wrong hash) and an existing locked.csv, and shows nothing before all tests are done.

k = 12 counts the qualified tests that already fail gate 3. That is the literal text of section 5 and makes the bar stricter, not looser.

## 5. Paths

Text search in lib, rules_a, run_open.py and run_locked.py, and a log of every file opened during the dry run: data are read only from EDGE_DATA and `split/open`. Besides that the code reads its own files, open.csv, QUALIFIED.json and FROZEN.txt. No path to the original folders, `../coord`, /home/user/m or the encrypted file, no network call.

## 6. Fixes

None. No rule, threshold, gate, tolerance, library or runner file was changed.

## 7. Not run

- t03 was not recomputed (p 0.993), nor the neighbours and secondary markets of any test.
- Placebo of t04 and t15 in my own code; t07 only in the simpler form named above.
- The 500 noise and 100 planted series on the final library.
- Nothing was checked on real rows after 2022. Whether the real locked files have an unexpected gap is not known; the run would stop before showing a result.

## 8. Freeze

`split/FROZEN.txt` holds the SHA-256 of PLAN.md, every file in lib and rules_a, run_open.py, run_locked.py, results/open.csv and results/QUALIFIED.json. Left out: `__pycache__` and `.pytest_cache`, which Python rewrites by itself. Do not run "run_open.py report" after this point.
