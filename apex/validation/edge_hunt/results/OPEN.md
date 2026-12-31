# Open data run (periods D and C, data to 2022-12-31)

17 of 23 tests run, 6 dropped (p = 1), 0 NOT RUN. To the lock: t01, t02, t07, t08, t09, t10, t11, t12, t13, t14, t17, t18, t19, t20. k = 12.

Just before this run, on the final library: 38 of 38 unit tests passed, the planted edge X1 reached PROVEN (gates 1 to 7) and the pure noise X2 FAIL.

**Not an edge yet.** Nothing here is evidence for an edge before the locked data have been checked once.

Read next to every line: ETF and index CFD prices stand in for the ES, NQ and ZN futures. All returns are net of base cost, on a constant 1.0x size (tests 18 to 20: the size in their rule), without compounding.

| Test | Name | Trades | Net bp per trade | Net per year | Alpha per year | IR | t | p | Placebo beaten | Neighbours > 0 | To the lock |
|---|---|---|---|---|---|---|---|---|---|---|---|
| t01 | NA-NQ-VWAP | 3029 | 2.4 | 6.2% | 6.6% | 0.84 | 3.17 | 0.00080 | 100.0% | 10 of 10 | yes |
| t02 | NA-NQ-BASE | 1865 | 3.1 | 4.9% | 5.5% | 0.53 | 1.92 | 0.02730 | 99.2% | 10 of 10 | yes |
| t03 | NA-INTL | 17782 | -0.2 | -2.6% | -2.8% | -0.66 | -2.44 | 0.99265 | 99.7% | 2 of 16, isolated peak | no |
| t04 | LETF-NQ | 276 | -0.9 | -0.2% | -0.2% | -0.05 | -0.17 | 0.57417 | 54.0% | 4 of 6 | no |
| t05 | 3F-NQ-AM | DROPPED | | | | | | 1 | | | no |
| t06 | 3F-ES-2LEG | DROPPED | | | | | | 1 | | | no |
| t07 | REB-FULL | 5082* | 3.2 | 8.0% | 6.3% | 0.64 | 2.93 | 0.00169 | 100.0% | 8 of 8 | yes |
| t08 | REB-ES | 323 | 28.9 | 4.6% | 3.6% | 0.39 | 1.90 | 0.04720 | 95.5% | 4 of 5 | yes |
| t09 | REB-DAY | 963 | 8.6 | 4.0% | 3.8% | 0.58 | 2.65 | 0.00397 | 100.0% | 4 of 4 | yes |
| t10 | BOND-EOM | 484 | 15.4 | 1.9% | 1.4% | 0.59 | 3.67 | 0.00012 | 100.0% | 4 of 4 | yes |
| t11 | RSI2-ES | 220 | 62.1 | 4.7% | 3.7% | 0.61 | 3.80 | 0.00010 | 100.0% | 8 of 8 | yes |
| t12 | RSI2-NQ | 171 | 46.1 | 3.5% | 2.8% | 0.34 | 2.21 | 0.01355 | 95.4% | 8 of 8 | yes |
| t13 | IBS-NQ | 970 | 28.9 | 11.8% | 9.0% | 0.72 | 3.54 | 0.00020 | 100.0% | 4 of 4 | yes |
| t14 | IBS-ES | 1207 | 17.1 | 6.9% | 4.5% | 0.54 | 2.70 | 0.00347 | 100.0% | 4 of 4 | yes |
| t15 | IBS-NQ-1800 | 527 | 17.5 | 7.7% | 3.1% | 0.38 | 1.43 | 0.07613 | 97.3% | 4 of 4 | no |
| t16 | VIX-ES | DROPPED | | | | | | 1 | | | no |
| t17 | TT-ES | 615 | 19.3 | 4.1% | 3.1% | 0.50 | 2.61 | 0.00455 | 100.0% | 3 of 6 | yes |
| t18 | TREND-EWMA | 8418* | 3.0 | 7.6% | 6.4% | 0.60 | 3.67 | 0.00012 | 97.4% | 6 of 6 | yes |
| t19 | TSMOM-12 | 8445* | 2.5 | 6.4% | 5.4% | 0.60 | 3.53 | 0.00035 | 97.0% | 4 of 4 | yes |
| t20 | CRY-DONCH | 1041* | 15.0 | 19.5% | 10.3% | 1.30 | 3.11 | 0.00093 | 100.0% | 12 of 12 | yes |
| t21 | CRY-XS | DROPPED | | | | | | 1 | | | no |
| t22 | CRY-FUND | DROPPED | | | | | | 1 | | | no |
| t23 | CRY-CARRY | DROPPED | | | | | | 1 | | | no |

\* days with a change of weight; these rules have no single trades. p = the larger of the two methods of section 5, one-sided. t = Newey-West (test 4: Welch).

## Why each test goes on or stops

- **t01 NA-NQ-VWAP:** Goes to the lock with gates 1 to 6 met. Best label possible: CANDIDATE.
- **t02 NA-NQ-BASE:** Goes to the lock, but fails gate 3 (p 0.0273, needs below 0.00135), so CANDIDATE is the most it can still earn.
- **t03 NA-INTL:** Stops: net mean not above zero in D; net mean not above zero in C; alpha not above zero in D; exposure-matched difference not above zero in D; alpha not above zero in C; exposure-matched difference not above zero in C; net mean not above zero at stress cost; raw p 0.993, not below 0.05.
- **t04 LETF-NQ:** Stops: net mean not above zero in C; alpha not above zero in C; does not beat 95% of the placebo runs; net mean not above zero at stress cost; raw p 0.574, not below 0.05.
- **t05 3F-NQ-AM:** Dropped before the run (change log), p = 1.
- **t06 3F-ES-2LEG:** Dropped before the run (change log), p = 1.
- **t07 REB-FULL:** Goes to the lock, but fails gate 3 (p 0.0017, needs below 0.00135), so CANDIDATE is the most it can still earn.
- **t08 REB-ES:** Goes to the lock, but fails gate 3 (p 0.0472, needs below 0.00135), so CANDIDATE is the most it can still earn.
- **t09 REB-DAY:** Goes to the lock, but fails gate 3 (p 0.0040, needs below 0.00135), so CANDIDATE is the most it can still earn.
- **t10 BOND-EOM:** Goes to the lock with gates 1 to 6 met. Best label possible: REPLICATED.
- **t11 RSI2-ES:** Goes to the lock with gates 1 to 6 met. Best label possible: REPLICATED.
- **t12 RSI2-NQ:** Goes to the lock, but fails gate 3 (p 0.0136, needs below 0.00135), so CANDIDATE is the most it can still earn.
- **t13 IBS-NQ:** Goes to the lock with gates 1 to 6 met. Best label possible: REPLICATED.
- **t14 IBS-ES:** Goes to the lock, but fails gate 3 (p 0.0035, needs below 0.00135), so CANDIDATE is the most it can still earn.
- **t15 IBS-NQ-1800:** Stops: raw p 0.076, not below 0.05.
- **t16 VIX-ES:** Dropped before the run (change log), p = 1.
- **t17 TT-ES:** Goes to the lock, but fails gate 3 (p 0.0046, needs below 0.00135), so CANDIDATE is the most it can still earn.
- **t18 TREND-EWMA:** Goes to the lock with gates 1 to 6 met. Best label possible: REPLICATED.
- **t19 TSMOM-12:** Goes to the lock with gates 1 to 6 met. Best label possible: REPLICATED.
- **t20 CRY-DONCH:** Goes to the lock with gates 1 to 6 met. Best label possible: PROVEN.
- **t21 CRY-XS:** Dropped before the run (change log), p = 1.
- **t22 CRY-FUND:** Dropped before the run (change log), p = 1.
- **t23 CRY-CARRY:** Dropped before the run (change log), p = 1.

## More numbers

| Test | Net/yr D | Net/yr C | Alpha/yr D | Alpha/yr C | 95% interval of alpha/yr (wider ends of both methods) | Volatility | Worst drawdown | Worst day | Best 5 trades, share | Best year, share | Break-even (x base cost) | Net/yr at stress cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| t01 | 3.0% | 9.4% | 3.1% | 10.1% | 2.5% to 10.9% | 8.0% | -12.1% | -5.8% | 22% | 37% (2018) | 3.4 | 3.6% |
| t02 | 1.0% | 8.9% | 1.2% | 9.9% | -0.1% to 11.2% | 10.5% | -27.4% | -6.7% | 30% | 56% (2022) | 4.1 | 3.4% |
| t03 | -1.6% | -3.7% | -1.8% | -3.7% | -5.0% to -0.5% | 4.2% | -32.8% | -2.4% |  |  (2012) | 0.6 | -8.8% |
| t04 | 0.1% | -0.5% | 0.1% | -0.5% | -2.8% to 2.2% | 4.3% | -12.5% | -6.2% |  |  (2015) | 0.1 | -0.4% |
| t07 | 14.2% | 4.5% | 13.0% | 2.9% | 2.1% to 11.3% | 10.3% | -15.3% | -6.5% | 34% (days) | 40% (2008) | 11.8 | 7.3% |
| t08 | 7.9% | 2.7% | 7.2% | 1.9% | -0.6% to 8.1% | 9.5% | -19.0% | -8.9% | 45% | 32% (2008) | 20.9 | 4.4% |
| t09 | 5.9% | 3.0% | 5.7% | 2.7% | 1.0% to 6.7% | 6.6% | -12.5% | -6.5% | 32% | 25% (2008) | 6.0 | 3.5% |
| t10 | 1.9% | 1.8% | 1.4% | 1.3% | 0.6% to 2.1% | 2.4% | -11.0% | -1.9% | 15% | 10% (2001) | 8.7 | 1.6% |
| t11 | 6.3% | 3.3% | 5.2% | 2.3% | 1.8% to 5.7% | 6.5% | -15.6% | -6.5% | 15% | 20% (1997) | 38.0 | 4.6% |
| t12 | 3.6% | 3.4% | 4.1% | 1.6% | 0.3% to 5.3% | 8.6% | -16.0% | -8.7% | 21% | 19% (2003) | 31.6 | 3.4% |
| t13 | 13.2% | 9.7% | 11.6% | 5.4% | 4.0% to 14.3% | 14.8% | -38.4% | -9.0% | 18% | 18% (2020) | 25.7 | 11.4% |
| t14 | 7.9% | 4.9% | 5.9% | 1.6% | 1.2% to 8.1% | 10.0% | -22.9% | -7.4% | 18% | 13% (2020) | 13.5 | 6.4% |
| t15 | 6.5% | 8.9% | 2.2% | 4.0% | -1.2% to 7.3% | 9.3% | -24.8% | -3.7% | 30% | 40% (2020) | 11.3 | 7.3% |
| t17 | 4.4% | 3.7% | 3.7% | 2.4% | 0.8% to 5.6% | 6.5% | -17.9% | -4.5% | 31% | 23% (2008) | 15.9 | 3.8% |
| t18 | 7.9% | 7.0% | 5.9% | 6.5% | 3.0% to 9.9% | 11.0% | -16.5% | -6.7% | 8% (days) | 15% (1995) | 15.5 | 7.0% |
| t19 | 8.0% | 4.0% | 5.9% | 2.8% | 2.4% to 8.4% | 9.2% | -26.2% | -5.4% | 6% (days) | 8% (2022) | 23.6 | 6.1% |
| t20 | 21.7% | 17.3% | 12.7% | 7.8% | 3.8% to 18.5% | 11.9% | -14.8% | -4.2% | 15% (days) | 31% (2017) | 9.0 | 19.1% |

A share is empty when the total is a loss.

## Checks with another fill (alpha per year)

| Test | Next open | 15:55 signal | 15:59 signal, same files |
|---|---|---|---|
| t07 | 2.92% |  |  |
| t08 | 1.97% |  |  |
| t11 | 3.34% | 1.76% | 1.04% |
| t12 | 2.54% | 1.85% | 1.82% |
| t13 | 8.63% | 3.65% | 3.56% |
| t14 | 4.07% | 2.81% | -0.44% |
| t17 | 0.82% | 1.69% | 1.75% |

## Secondary markets and single parts (information only)

| Test | What | Trades | Net per year | Alpha per year | t | p |
|---|---|---|---|---|---|---|
| t01 | SPX500 | 2858 | 3.3% | 3.8% | 2.23 | 0.0128 |
| t02 | SPX500 | 1815 | 1.0% | 1.6% | 0.69 | 0.2441 |
| t04 | SPX500 | 148 | -0.8% | -0.8% | -0.71 | 0.8433 |
| t07 | A_alone | 5082 | 5.6% | 4.5% | 2.84 | 0.0023 |
| t07 | B_alone | 769 | 2.3% | 1.7% | 1.38 | 0.0835 |
| t07 | fut_1997_2002 | 1153 | 4.4% | 5.3% | 1.39 | 0.0836 |
| t11 | IWM | 158 | 3.1% | 2.2% | 1.58 | 0.0681 |
| t11 | EFA | 133 | 2.1% | 1.6% | 1.50 | 0.0682 |
| t11 | EEM | 122 | 2.7% | 2.0% | 1.38 | 0.0837 |
| t12 | IWM | 158 | 3.1% | 2.2% | 1.59 | 0.0665 |
| t12 | EFA | 133 | 2.1% | 1.6% | 1.51 | 0.0663 |
| t12 | EEM | 122 | 2.7% | 2.1% | 1.39 | 0.0824 |
| t13 | IWM | 955 | 9.9% | 7.6% | 3.33 | 0.0004 |
| t13 | EFA | 800 | 7.8% | 6.4% | 3.19 | 0.0007 |
| t13 | EEM | 841 | 14.8% | 12.1% | 4.46 | 0.0000 |
| t13 | EWJ | 1019 | 15.5% | 15.1% | 7.77 | 0.0000 |
| t13 | EWG | 1090 | 10.9% | 9.5% | 4.43 | 0.0000 |
| t14 | IWM | 955 | 9.8% | 7.5% | 3.30 | 0.0005 |
| t14 | EFA | 800 | 7.7% | 6.3% | 3.15 | 0.0008 |
| t14 | EEM | 841 | 14.7% | 12.0% | 4.43 | 0.0000 |
| t14 | EWJ | 1019 | 15.4% | 15.0% | 7.74 | 0.0000 |
| t14 | EWG | 1090 | 10.8% | 9.5% | 4.39 | 0.0000 |

## Cost at the tick size of its own time (information only)

| Test | Mean round trip, bp | Net per year |
|---|---|---|
| t01 | 2.9 | 1.3% |
| t02 | 2.9 | 2.0% |
| t04 | 2.5 | -0.6% |
| t07 | 4.9 | 6.9% |
| t08 | 4.9 | 4.0% |
| t09 | 4.9 | 2.3% |
| t10 | 3.3 | 1.7% |
| t11 | 6.3 | 4.3% |
| t12 | 5.1 | 3.1% |
| t13 | 5.8 | 9.8% |
| t14 | 6.9 | 4.6% |
| t15 | 2.8 | 6.9% |
| t17 | 6.3 | 3.0% |

Tests 3, 18, 19 and 20: not available, the tick table covers NQ, ES and ZN only.

## Limits to keep in mind

- Data rule 2 judges a day by its whole session. Days with a later hole or halt are never traded in tests 1 to 4 and 15; a live trader could not know that.
- Tests 1 and 3: a trade closed by the average price can be opened again at the same check and price (506 and 3,171 times). This is the literal rule and only adds cost.
- Test 17, gate 4: the placebo can only draw Mondays that did not fall, so a pass there is weak evidence.
- Tests 7 to 9: October 2012 is counted without the two storm days, which nobody knew in advance.
- Test 14, 15:55 check: the 15:59 version on the same index file has a negative alpha, so "at least half of it" is met without meaning much. On SPY daily data the alpha is positive. The edge of this rule on the index file is doubtful.
- Close calls: test 8 (p 0.047 against 0.05; placebo 95.5%) and test 12 (placebo 95.4%, limit 95%). With 1,000 random runs the placebo share is uncertain by about 0.7 points.
- 14 of 17 tests going on is not a surprise and no proof: the rules were chosen because they looked good in print on these years. The qualifying tests come from 5 families, which are 5 ideas, not 14.
- Tests 18 and 19: the placebo shift is drawn once for the futures years and once for the ETF years.
- For most tests D and C lie inside the sample of the published source. Passing here is expected and is not new evidence.
- Every number and every gate: open.csv.
