# Edge hunt: 23 published trading ideas, tested once on prices nobody had opened (31 December 2026)

**Result: no edge. 0 of 23 ideas passed.** Nothing was added to the indicator.

The user asked for an edge. The rules, costs and limits were fixed in `PLAN.md` before any result. Prices from 2023 on were encrypted. The hashes of the plan, the code and the results on older data (`FROZEN.txt`) were pushed in commit `93a4edcd` before the prices were opened, once, for all tests.

| Step | Ideas left |
|---|---|
| Collected and fixed in the plan | 23 |
| Dropped before any run because no clear answer was possible (they count as failed) | 17 |
| Good enough on data to 2022 to go on | 14 |
| Above zero on 2023 to 2026 after costs, but not told apart from luck: CANDIDATE, **not an edge** | 10 |
| PROVEN or REPLICATED | **0** |

## Results on the locked prices

Net and alpha are per year on a constant 1.0x position, after costs. Alpha is what is left after the part that comes from simply holding the market. The p value covers only the days after the rule was published where that was needed (L\* in the plan) and is corrected for 12 tests; tests 1 and 2 are not corrected, because CANDIDATE is the best they could earn. It had to be below 0.05.

| Test | Rule | Trades from 2023 | Net per year | Alpha per year | p | Label |
|---|---|---|---|---|---|---|
| 1 | NQ noise-area momentum, average-price exit, flat by the close | 937 | 7.7% | 7.2% | 0.16 | CANDIDATE |
| 2 | The same without the average-price exit | 557 | 8.8% | 7.6% | 0.10 | CANDIDATE |
| 7 | Month-end rebalancing, stocks against bonds | 1,001 days | 1.5% | 1.3% | 1.00 | FAIL |
| 8 | Month-end rebalancing, ES only | 59 | 1.9% | 1.7% | 1.00 | FAIL |
| 9 | The same, ES, flat by the close | 188 | 2.1% | 1.9% | 1.00 | CANDIDATE |
| 10 | Bonds at the end of the month | 48 | 1.2% | 1.4% | 0.77 | CANDIDATE |
| 11 | RSI(2) dip buying, ES, overnight | 45 | 7.1% | 4.8% | 0.40 | CANDIDATE |
| 12 | RSI(2) dip buying, NQ, overnight | 42 | 8.3% | 4.8% | 0.62 | CANDIDATE |
| 13 | Weak-close buying, NQ, overnight | 145 | 11.1% | 4.9% | 1.00 | CANDIDATE |
| 14 | Weak-close buying, ES, overnight | 142 | 4.3% | 1.3% | 1.00 | CANDIDATE |
| 17 | Turnaround Tuesday, ES, overnight | 66 | 1.0% | 0.1% | 1.00 | CANDIDATE |
| 18 | Trend following, many markets | 998 days | -1.1% | -2.4% | 1.00 | FAIL |
| 19 | 12-month trend, many markets | 1,001 days | 3.4% | 0.8% | 1.00 | CANDIDATE |
| 20 | Crypto breakout | 651 days | 6.9% | 1.8% | 1.00 | FAIL |

Stopped on data to 2022: 3 (six foreign indices), 4 (following a 2% day into the close), 15 (weak close, NQ from 18:00). Dropped before the run: 5, 6, 16, 21, 22, 23.

## Tests 1 and 2 in plain numbers

These are the only NQ day-trading rules left. Prices are an NQ index CFD, not the future; cost 1 bp per round trip (about 2.8 points at 28,000). This table was made after the lock was opened and is information only (`review/trades_t01_t02.py`).

| | Test 1, 2023 to Nov 2026 | Test 2, 2023 to Nov 2026 |
|---|---|---|
| Trades | 937 | 557 |
| Winning trades | 42 of 100 | 56 of 100 |
| Average win / loss, points | 86 / 52 | 116 / 119 |
| Average per trade after costs, points | 5.5 | 11.5 |
| Longest fall from a high, points | 2,400 | 1,741 |
| Years above zero since 2010 | 15 of 17 | 11 of 17 |

Test 1 also passed every gate on 2010 to 2022 (p 0.0008). But its market was chosen after its later results had been published, its profit since February 2025 comes entirely from its best 5 trades, and that period alone is easily luck (p 0.16). A forward test on demo from January 2027 would be the first clean one.

## What was checked

- Planted edge found, pure noise rejected; 500 noise series gave 5.0% at the 5% level, and none was called PROVEN or REPLICATED. The planted control passed narrowly: 82 of 100, 80 needed. A real edge can therefore be missed, and a weak one (IR 1.0) is found only about 15 to 45 times in 100.
- Every rule was coded twice, separately. A third, separate program recomputed all 14 tests on the older data and again on the locked data (`results/locked_recheck.txt`): the same returns and the same 14 labels.
- Look-ahead checks: 0 failures.
- `results/open.csv` and `results/locked.csv` hold every number and every gate. `results/REVIEW.md` is the review before the lock was opened.

## Limits

- ETF and index CFD prices stand in for futures.
- Days with a long hole in the data or a trading halt are left out of tests 1 to 4 and 15 (37 of 3,014 full NQ days to 2022, among them four days of March 2020). A live trader would have been in the market.
- Published results for 2023 to 2026 were known for 22 of the 23 rules or a close relative, so even a pass would have needed a forward test.
- The 2023 to 2026 prices are now used up as a test set for these rules and close relatives.

Market data is not in the repository (licences). Paths in the code point to the work folder of the session.
