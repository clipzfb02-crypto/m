# Fixed test plan: is there a real trading edge?

Written 31 December 2026, before any rule in this plan was run here. Attacked and corrected the same day, also before any run (see the change log). While writing it I looked only at file structure, dates, holes, roll counts and the last price level (for costs). No return of any rule was computed.

**In short**
- 23 primary tests, 2 control series, one common lock date (1 January 2023).
- A rule counts as an edge only if it makes money after costs in all periods, beats simply holding the market, survives a correction for all 23 tests, and then passes once more on locked data. Since the attack review of 31 December 2026 it also needs t of about 3.0 or more on the open data.
- Expected number of false passes: **0.05 or fewer** on the strict bar, if the locked data were unknown to everyone. They are not: for 22 of the 23 rules, or a close relative, results from after 2022 are already public. So 17 rules can earn "replicated" at best, 5 only "candidate", and one (test 20) "proven".
- Six tests are recommended for dropping before the run (end of section 4). The bar is hard. A true but modest edge will often be missed (section 6). Zero passes is a likely result and would be an honest one.

Changes after this point go only in the log at the end, with date and reason, and never after the affected result was seen.

---

## 1. Paths and data

`E` = `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/edge`

| Key | File | Used for |
|---|---|---|
| NQ-old, ES-old | `E/collect_intraday/pqold/nsxusd.parquet`, `spxusd.parquet` | 1-minute Nasdaq 100 / S&P 500 index CFD, 2010-11-14 to 2022-12-30. **Clock is raw site time:** New York local to the end of 2018, London minus 5 hours from 2019. Convert before use, then drop the repeated rows of the autumn clock change (240 in the Nasdaq file, 235 in the S&P file; keep the first row of each minute) |
| NQ-new, ES-new | `E/data/intraday-other-markets/NAS100_1m.csv.gz`, `SPX500_1m.csv.gz` | the same feed, 2023-01-02 to 2026-11-13, clock already converted |
| NQ-fut | `/home/user/m/apex/validation/data/NQL_1m.csv.gz` | NQ futures with volume, 2022-12-26 to 2025-12-11 (read only) |
| INTL | `E/data/intraday-other-markets/{DAX,CAC40,FTSE100,NIKKEI225,HSI,ASX200}_1m.csv.gz` | non-US indices |
| ETF | `E/data/daily-long/etf/*.csv` | SPY, QQQ, IEF and others, daily |
| FUT | `E/data/daily-long/futures_by_contract/*.csv`, column `close_ratio_adj` | futures closes by contract, to 2020-06 |
| VIX, BILL | `E/data/daily-long/index/VIX.csv` (close only), `rates/tbill_3m_daily.csv` (`dtb3_bond_equiv_pct`, one business day late) | |
| CAL | `E/data/crypto-and-events/events/` | exchange calendar, early closes, option expiry dates |
| CRY | `E/data/crypto-and-events/btc_eth/`, `perps/` | crypto prices and funding |

Data rules, the same for every test:
1. **NQ-fut is back-adjusted by adding points** (its 2022 level is about 25% above the real index). Percent moves from it are wrong. It is used only to fill the NQ-new holes from 2023-02-20 to 2023-07-28, after shifting each day by the median NQ-new minus NQ-fut of the minutes both have that day (if fewer than 30 shared minutes, skip the day), and for the volume check in test 1.
2. A US intraday session is valid if it is a full 09:30-16:00 day in CAL, has bars at 09:30 or 09:31 and at 15:58 or 15:59, and no gap over 5 minutes between them. INTL: first and last bar within 5 minutes of the session limits, no gap over 10 minutes outside the lunch break. Invalid days are not traded and are not in any lookback. A price "at T" is the close of the last bar ending at or before T, at most 5 minutes old.
3. `suspect` marks use later bars. Never filter with them. After a result, report it once without days that hold a suspect bar.
4. Daily signals use `adj_*` columns, compared only as ratios over time. Futures-like return of an ETF = adjusted return minus the bill rate for the calendar days held.
5. Bill rate: use the last value already published; if blank, carry the last one forward (at most 5 business days).
6. SPY goes ex-dividend on expiry Fridays (80 of its 81 dividend days in 2003 to 2022). Every SPY, QQQ or IEF return that crosses a night must use `adj_open` / `adj_close`, or test 6 books the dividend as a loss.
7. A daily return belongs to the date on which it ends: New York date for US markets, local date for INTL, UTC date for crypto. The split uses the same clocks. A position open at the end of 2022 is marked at the last open-data price and not closed; the locked run continues the same position path.
8. ETF and index CFD prices stand in for ES, NQ and ZN futures. This is a limit of the study and must be repeated next to every result.

## 2. Periods and the lock

- **Lock date for everything: 2023-01-01.** Nobody opens a row dated 2023-01-01 or later before the final step.
- **D** = discovery (often the years of the source), **C** = confirmation, **L** = locked. **L\*** = the part of L after the end of the source's sample or its publication, whichever is later. The locked p value uses L\* only; L as a whole must also be positive. If the rule, or the choice of its market, was made after its results up to 2026 had been seen, no part of L is fully clean evidence and the best label is CANDIDATE.
- D and C are both "open" data. C is chosen, where possible, outside the source's sample (before it or after it).
- The lock is always later than all open data of every related market. A locked market over the same dates as open data would not be independent, so it is not used that way.

How the lock is enforced:
1. One script (`E/split/split.py`) writes `E/split/open/` (rows up to 2022-12-31) and one encrypted archive of the rest. The coordinator keeps the key. The script prints only row counts and hashes.
2. Testers get only `E/split/open/` and this plan. They must not open the original data folders. Their loader stops with an error on any date after 2022-12-31.
3. Before unlocking: all rule code frozen, SHA-256 written to `E/split/FROZEN.txt`, a second reader checks that no code reads the original folders.
4. The lock is opened **once**, for all tests that qualify, in one run. No repair and rerun afterwards. If the code crashes before printing a result, only the crash may be fixed, and this is logged. Data from before 2023 may be used as warm-up.

**Not blind.** Published results for 2023 to 2026 were read by the people who proposed the rules, and by me. The column "Known" in section 4 marks this. The dates are locked for our testers, not for the world. In particular:
- *Tests 1 and 2:* the Nasdaq was made the main market after public tests to 2026 had shown it holding up and the S&P 500 failing. The rule is older than that, the choice of market is not.
- *Tests 16, 21, 22:* the exact rule was fixed by its author after seeing data to autumn 2026.
- *This project:* NQ and ES data of 2023 to 2026 were looked at many times here (more than 700 variants of other ideas), and calendar, momentum and volatility series of 2010 to 2025 were tried as direction filters. None of these runs was a rule of this plan, but the people choosing the rules knew how these markets behaved.

## 3. Costs, fills, size and benchmark

**Costs per round trip, in basis points (0.01%) of the position.** Basis points at today's prices, so an old period is judged at what the trade would cost today. 1 bp is about 2.8 NQ points or 0.7 ES points now. The commission figures are my assumptions for a small retail or prop account; the owner's real fee sheet should replace them later.

| Market | Commission + exchange fees | Spread + slippage | **Base** | Stress (2x) |
|---|---|---|---|---|
| NQ / MNQ | 0.3 | 0.7 | **1.0** | 2.0 |
| ES / MES | 0.4 | 0.8 | **1.2** | 2.4 |
| DAX, CAC 40, FTSE 100 | 0.5 | 1.5 | **2.0** | 4.0 |
| Nikkei, Hang Seng / ASX 200 | 0.5 | 2.0 / 2.5 | **2.5 / 3.0** | 5.0 / 6.0 |
| ZN (10-year note) | 0.4 | 1.6 | **2.0** | 4.0 |
| ZB / GC / 6E, 6J, 6B | | | **3.0 / 2.0 / 2.0** | 2x |
| CL, SI, HG / NG, ZC, ZS, ZW | | | **4.0 / 8.0** | 2x |
| Trend tests, ETF years (each ETF) | | | **3.0** | 6.0 |
| BTC, ETH perpetual, per side | 5 fee | 2 | **7** | 12 |
| Other perpetuals, per side | 5 fee | 2 (size rank 1-10), 5 (rank 11-50) | **7 / 10** | 9 / 15 |
| BTC, ETH spot, per side | 10 fee | 1 | **11** | 15 |

Added on top:
- +0.5 bp for each fill at the 09:30 open or the 18:00 reopen (thin book).
- Equity index positions held overnight: 0.30% a year financing above the bill rate on longs, plus 4 round trips a year for rolls, both spread over the days held. Shorts: the same roll cost, no financing credit.
- Index CFD longs held overnight (test 15): also the bill rate minus a 0.8% dividend yield, never below zero, for the days held.
- ETF shorts in the trend tests: 0.30% a year borrow cost. Futures in the trend tests: one round trip per roll day in the file.
- Perpetuals: the actual funding of each settlement.
- A change from long to short is two trades. Costs are charged on each change of position.
- Reported, not used for the verdict: the old periods at the tick size and price of their own year.

**Fills**
- *F1 (daily rules):* signal from the daily close, fill at the same close. This is allowed because the futures keep trading after 16:00, but it is slightly kind. So the same rule filled at the **next day's open** must also have alpha above zero on the open data (gate 5). Tests 11 to 14 and 17 need the final close for the signal, which nobody has before the close. For them there is a second check on the 1-minute index files (Nasdaq for 12 and 13, S&P for 11, 14 and 17; 2010-11 to 2022, first trade after 250 days): signal from prices up to 15:55, fill at the 15:59 close. Its alpha must be above zero and at least half of the alpha with signal and fill both at the 15:59 close on the same files.
- *F2 (intraday rules):* fill at the open of the next 1-minute bar after the signal.
- A price that is not known at the moment of the order is a bug, not a result.

**Size.** For the test: constant 1.0x of a fixed amount, fractional size, no compounding, no stop unless the rule has one. Tests 18 to 22 use the sizing in their rule. Contract numbers for a real account come only after a pass (section 8).

**Benchmark.** `y` = net daily return of the rule, zero on days without a position. `x` = benchmark return.
- *Type A:* regression `y = alpha + beta*x` on all trading days of the period. `x` is the always-long return of the same market: close to close for overnight rules, session open to close for day rules. Also required to be positive: mean(y) minus average exposure times mean(x).
- *Type E (rare events):* alpha = mean net event return minus direction times the mean return of the same clock window on the control days named in the test.

## 4. The 23 primary tests

Reading guide. *Flat* = flat by the 16:00 New York close. *Known* = published results for this rule (or almost this rule) after 2022 were seen before writing. *Neighbours* are run and reported only. Source links are in section 9.

### Family N: intraday momentum (one bet, three tests)

**1. NA-NQ-VWAP. Noise-area momentum with band and VWAP exit, Nasdaq 100.**
- Rule: Open = open of the 09:30 bar. PC = previous session's 15:59 close. P(T) = price at T. sigma(T) = mean over the previous 14 valid sessions of |P(T)/Open - 1|. Upper = max(Open, PC) x (1 + sigma(T)). Lower = min(Open, PC) x (1 - sigma(T)). Checks every 30 minutes from 10:00 to 15:30. At each check, first exits: a long closes if P < max(Upper, VWAP), a short closes if P > min(Lower, VWAP). Then, if flat: P > Upper buys, P < Lower sells short. Reversal at the same check is allowed. Everything closes at the 15:59 close.
- Forced deviation: the index feed has no volume. In all periods "VWAP" is the plain average of (H+L+C)/3 of the 1-minute bars since 09:30. The true VWAP version is reported once, after the lock, on NQ-fut.
- Data: NQ-old, then NQ-new. D 2010-11-15 to 2016-12-31. C 2017 to 2022. L 2023-01 to 2026-11-13. L\* from 2025-02-04: the paper came out on 10 May 2024, but its version of 3 February 2025 shows these rules on 33 futures, the Nasdaq among them, to September 2024.
- Cost NQ. Type A, session return. Flat: yes. Fits: NQ. Known: yes. Best possible label: CANDIDATE (market chosen after its 2024 to 2026 results were seen, section 2).
- Neighbours: lookback 7, 10, 20, 30, 90 days; band 0.75, 1.25, 1.5; checks every 15 or 60 minutes.
- Secondary: the same on the S&P 500. It has failed in public since 2024, so it should look weak there.

**2. NA-NQ-BASE. Noise area, hold to the opposite band.**
- Rule: as test 1 without VWAP. Flat and P > Upper buys, P < Lower sells short. A long is closed and reversed only when P < Lower, a short only when P > Upper. Close at the 15:59 close.
- Data, periods, L\*, cost, benchmark, neighbours, Known and best label as test 1. Flat: yes. Fits: NQ.

**3. NA-INTL. The rule of test 1 on six non-US indices.**
- Rule: test 1 with local cash sessions: DAX and CAC 40 09:00-17:30, FTSE 100 08:00-16:30, Nikkei 09:00-15:00 (15:30 from 2024-11-05), Hang Seng 09:30-16:00, ASX 200 10:00-16:00. Checks each 30 minutes from 30 minutes after the open to 30 minutes before the close. No check at 11:30, 12:00 and 12:30 in Tokyo and none at 12:00, 12:30 and 13:00 in Hong Kong (no fill, or an old price, because of lunch). Bars inside the lunch break are ignored, also in the average price. Close at the last bar of the session.
- One series: equal weight over the markets with a valid session that day. This is one test, not six.
- Data: INTL. Nikkei from 2011-11-21 and Hang Seng from 2012-03-05, because their session hours were different before. The DAX has no data from 2020-06-15 to 2023-12-01. For all six, 2023-02-20 to 2023-07-28 is left out. Periods and L\* as test 1.
- Type A on the equal-weight session return. Flat: yes at the local close. Fits: neither (it tests whether the cause is general). Known: partly. The paper's 2025 version shows the rule on eight more equity indices to September 2024 without naming them, so the best label is REPLICATED.
- Neighbours: as test 1, plus each market alone.

### Family F: large-move days

**4. LETF-NQ. Follow a 2% day from 14:45.**
- Rule: R = P(14:45) / previous 15:59 close - 1. R >= +2.00% buys at the 14:45 bar's open, R <= -2.00% sells short. Exit at the 15:59 close.
- Different from the failed breakouts: no price level, few days, and the size of the day's move stands for the rebalancing that leveraged funds must do.
- Data: NQ-old, NQ-new. D 2010-11-15 to 2016. C 2017 to 2022. L = L\* 2023-01 to 2026-11-13 (the source ends in 2011).
- The source traded the S&P 500 through 2x funds, long and short, to the closing auction. The Nasdaq is our change.
- Cost NQ. Type E: controls are all other valid days, 14:45 to 15:59; for each trade the control mean is multiplied by that trade's direction. Flat: yes. Fits: NQ. Known: yes.
- Neighbours: 1.5%, 2.5%, 3.0%; entry 14:30, 15:00, 15:30. Secondary: S&P 500.

### Family T: third Friday

**5. 3F-NQ-AM. Short the Nasdaq from the open to noon on expiry Friday.**
- Rule: on `monthly_expiry_date` in CAL (12 a year), sell at the open of the 09:30 bar, buy back at the open of the 12:00 bar.
- Data: NQ-old, NQ-new. D 2010-11 to 2018-12. C 2019-01 to 2022-12 (2022 is after the source's sample). L 2023-01 to 2026-11-13. L\* from 2024-01-01 (first published in 2023; the month could not be confirmed).
- Cost NQ, plus one 09:30 fill. Type E: controls are all other Fridays, 09:30 to 12:00. Flat: yes. Fits: NQ. Known: yes.
- Neighbours: exit 11:00, 13:00, 15:59; entry 09:35, 09:45. Secondary: S&P 500; quarterly against other months.

**6. 3F-ES-2LEG. The published two-leg trade on the S&P 500.**
- Rule: buy at the close of the trading day before expiry day, sell at the expiry-day open, sell short at that open, buy back at the expiry-day close.
- Data: SPY `adj_open` and `adj_close`. D 2003 to 2012, C 2013 to 2022. The source's sample is 2003 to 2021, so D and C are not independent of it. 1993 to 2002 is reported only: the source itself finds no effect before 2003, so as C it would have failed the test by design. L 2023 to 2026-12-30. L\* from 2024-01-01.
- Cost ES: two round trips and two 09:30 fills, overnight financing on the first leg. Type E: controls are the same two legs around all other Fridays that are trading days (when expiry falls on a Thursday, it is compared with the same controls). Flat: no (first leg overnight). Fits: S&P. Known: yes.
- Fill note: both fills are fixed-time orders with no signal, so gate 5's delayed fill does not apply.
- Neighbours: each leg alone; QQQ. Quarterly months alone.

### Family R: month-end rebalancing (one cause, four tests)

**7. REB-FULL. Stock against bond, threshold and calendar signals.**
- Rule: drift(w) = w(1+Rs) / [w(1+Rs) + (1-w)(1+Rb)], Rs and Rb the day's excess returns of stocks and 10-year notes.
  - Threshold: 26 portfolios, d = 0.0%, 0.1%, ..., 2.5%, each starting at 60%. S_d(t) = drift(w(t-1)) - 60%. If |w(t-1) - 60%| >= d the weight carried forward from t is 60%, otherwise it drifts. A(t) = -(mean of the 26 S_d(t)) / 1.5%.
  - Calendar: one portfolio reset after the last trading day of each month, Cal(t) = its weight - 60% before the reset. B(t) = -sign(Cal(t)) on the last five trading days of the month. On the first trading day B(t) = +sign(Cal) of the first of those five days. Otherwise 0.
  - Position from the close of t to the close of t+1: W = (A + B) / 2 long stocks, the same amount short notes. Skip the first 60 days. No cap.
- Choices fixed here: the absolute value in the threshold (the paper's text and formula differ), and B as printed in the paper.
- Data: SPY and IEF throughout. D 2002-07-30 to 2009-12-31. C 2010 to 2022. L 2023 to 2026-12-30. L\* from 2025-02-04 (the source's sample ends 2023-03-17, but the paper appeared on 3 February 2025). All of D and C is inside the source's sample.
- FUT ES and ZN, 1997-09-10 to 2002-07-29, is reported only. Notes settle at 15:00 and stocks close at 16:00 or later, so a signal that uses both closes would trade the note at a price from before the signal.
- Cost ES and ZN on each change of position. Type A with two regressors, stocks and notes. Flat: no. Fits: ES with ZN, too large for a small account. Known: yes.
- Neighbours: 50/50 and 70/30 weights; last 3, 4, 7 days; divisor 1.0% or 2.0%; the reversal day one day later. Report A and B alone.

**8. REB-ES. Month-end fade with the S&P 500 alone.**
- Rule: on each of the last five trading days of the month, at the close: Rs > Rb since the last close of the previous month sells short, Rs < Rb buys. Hold to the next close. Five trades, so the last one covers the first day of the new month. Rs and Rb are measured close to close on SPY and IEF adjusted prices. If Rs = Rb, no trade. 1.0x size.
- Signal data and periods as test 7; traded: stocks only.
- Cost ES. Type A. Standard errors use blocks of whole months. Flat: no, but one contract is enough. Fits: S&P. Known: yes for close relatives (test 7 itself, and public write-ups of 2025 and 2026 on simple stock/bond month-end trades; one note says such a pair lost in 2026).
- Neighbours: last 3, 4, 7 days; QQQ as the traded market; only months in which bonds led (long only).

**9. REB-DAY. The same signal, cash session only.**
- Rule: on each of the last four trading days of the month, use the sign known at the previous close (as test 8). Rs > Rb sells short at the open, Rs < Rb buys at the open, exit at the close. Skip early-close days.
- An adaptation by the researchers for accounts that must be flat, not a published rule.
- Data: SPY open and close, signal and periods as test 7. Cost ES plus one 09:30 fill. Type A on the open-to-close return. Flat: yes. Fits: S&P. Known: yes for close relatives, as test 8.
- Neighbours: last 2, 3, 5 days; QQQ.

**10. BOND-EOM. Long 10-year notes for the last three trading days of the month.**
- Rule: buy at the close of the 4th-last trading day of the month (day T-3), sell at the close of the last. Every month.
- Data: D FUT ZN 1990 to 2012, then IEF 2013 to 2018 (source's sample). C FUT ZN 1982-09 to 1989-12 and IEF 2019 to 2022 (outside it). L IEF 2023 to 2026-12-30. L\* the same.
- Cost ZN. Type A. The dates are fixed, so gate 5's delayed fill does not apply. Flat: no. Fits: neither (ZN trades at the same exchange). Known: yes.
- Neighbours: last 1, 2, 5 days; TLT.

### Family W: buying weakness (one bet, seven tests)

**11. RSI2-ES** and **12. RSI2-NQ. Two-day RSI dip above the 200-day average.**
- Rule: Wilder RSI of length 2 on closes. SMA200 and SMA5 include today. Flat and close > SMA200 and RSI2 < 10: buy at the close. Sell at the first later close with close > SMA5. No re-entry the same day. Long only, no stop.
- Data: SPY for 11, QQQ for 12, first trade after 250 days. D to 2007-12 (before the 2008 book that spread the rule; the book was not opened, the rule is taken from a public frozen specification). C 2008 to 2022. L = L\* 2023 to 2026-12-30.
- Cost ES / NQ. Type A. Flat: no. Fits: S&P / Nasdaq. Known: yes. On the public site the S&P version passed its gates, the Nasdaq version 3 of 6.
- Neighbours: RSI 5 or 15; length 3; SMA 100, 150, 250; exit SMA 3 or 10. Secondary: IWM, EFA, EEM.

**13. IBS-NQ** and **14. IBS-ES. Buy a close near the day's low.**
- Rule: IBS = (close - low) / (high - low) of the 09:30-16:00 day; no signal if high = low. IBS <= 0.20: be long from this close to the next. If the next day also qualifies, keep the position without a trade. Long only.
- The 0.20 of the original paper is used, not the 0.10 that looked better in a later test.
- Data: QQQ for 13, SPY for 14. D from the start to 2013-05-10 (source's sample). C 2013-05-13 to 2022. L = L\* 2023 to 2026-12-30.
- Cost NQ / ES. Type A. Flat: no. Fits: Nasdaq / S&P. Known: yes.
- Neighbours: 0.10, 0.15, 0.25, 0.30. Secondary: IWM, EFA, EEM, EWJ, EWG.

**15. IBS-NQ-1800. The same for accounts that must be flat before the daily break.**
- Rule: IBS from 1-minute bars 09:30 to 15:55 of a valid session, last price before 15:55 as the close. IBS <= 0.20: buy at the first bar at or after 18:00 that evening (Sunday for a Monday), sell at 15:55 on the next trading day (12:55 on an early close).
- An adaptation by the researchers.
- Data: NQ-old, NQ-new. D 2010-11-15 to 2016. C 2017 to 2022. L = L\* 2023-01 to 2026-11-13.
- Cost NQ, one 18:00 fill, overnight extras. Type A on the 18:00-to-15:55 return of every day. The bill-rate charge applies to the always-long benchmark too. Flat: yes at the daily break, but held through the night. Fits: NQ. Known: yes for the same signal (close-to-close IBS on NQ futures, 2020 to 2026, is public and failed: 3 of 6 gates).
- Neighbours: 0.10, 0.15, 0.25; entry at 09:30 instead (day session only).

**16. VIX-ES. Buy a one-day VIX jump in an uptrend.**
- Rule: VIX close >= 1.10 x its 10-day average (today included, SPY trading days only) and SPY close > SMA200: buy at the next open. After the first close with RSI2 > 65, sell at the open after it. One position at a time.
- Data: SPY and VIX. D 1994 to 2008. C 2009 to 2022. L 2023 to 2026-12-30. L\* is empty: this mix of an older one-day 10% trigger, a 200-day filter and an RSI2 exit was put together by the public site and tested there to October 2026. VIX values before 22 September 2003 were calculated afterwards by the exchange, so nobody could trade them then; report D also from that date.
- Cost ES, two 09:30 fills. Type A. Already filled at the next open, so gate 5's delayed fill is one more day. Flat: no. Fits: S&P. Known: yes. Best possible label: CANDIDATE.
- Neighbours: 1.05, 1.15, 1.20; average 5 or 20 days; exit RSI2 50 or 80.

**17. TT-ES. Turnaround Tuesday.**
- Rule: a Monday that is a full session with the next calendar day open, and close below the previous close: buy at the close, sell at Tuesday's close.
- Data: SPY. D 1994 to 2009. C 2010 to 2022. L = L\* 2023 to 2026-12-30. Cost ES. Type A. Flat: no. Fits: S&P. Known: yes (public test to October 2026: 5 of 6 gates, rejected). A popular rule of unclear origin.
- Neighbours: the same on each other weekday; a Monday fall of at least 0.5% or 1%.

### Family S: slow trend (one bet, two tests)

Shared: futures years use 14 markets, FUT `close_ratio_adj`: ES; ZN, ZB; CL, NG; GC, SI, HG; 6E, 6J, 6B; ZC, ZS, ZW (6 sectors). From 2020-07-01, because no clean roll-adjusted futures exist after that, 10 ETFs: SPY; IEF, TLT; USO; GLD, SLV; FXE, FXY, UUP; DBC (6 sectors). All futures positions close on 2020-06-30 and the ETF book starts from its own history. Sector weight 1/6, split equally inside. Risk target 12% a year, fixed multiplier 2.0. Drop price changes flagged `roll_without_overlap` or across a gap over 5 days. Signal at the close of t, fill at the close of **t+1**. D 1990 to 2009. C 2010 to 2022. L = L\* 2023 to 2026-12-30 (ETFs only). Type A with two regressors: S&P 500, and the same book always long. Flat: no. Fits: neither; needs several hundred thousand dollars.

**18. TREND-EWMA. Four-speed moving-average trend.**
- Rule: pairs (8,32), (16,64), (32,128), (64,256) with scalars 5.30, 3.75, 2.65, 1.87. Forecast = scalar x (fast EMA - slow EMA) / EW standard deviation of price changes (span 32), capped at +/-20. Combined = 1.10 x the mean (our figure; public copies of the rule use about 1.15, which only changes the size), capped at +/-20. Position = combined/10 x weight x 2.0 x 12% / annual volatility. Trade only when outside a band of 10% of the full position, to the edge of the band. Start after 500 days.
- Neighbours: each speed alone; buffer 0% or 20%. Known: yes.

**19. TSMOM-12. Twelve-month time-series momentum.**
- Rule: sign of the 252-day excess return, size weight x 2.0 x 12% / EW volatility (centre of mass 60 days), 21 equal slices, each updated every 21 trading days. Start after 313 days.
- Neighbours: 126, 189, 378 days; one rebalance day a month. Known: yes.

### Family K: crypto (not for the prop account)

Tests 21 to 23 use the Binance archive. Its licence allows private research and trading one's own money. It does not allow trading someone else's capital, and it does not allow selling signals or indicators built from it. **So tests 21 to 23 can never support the prop account or the indicator**, whatever they show. Test 20 uses other exchanges, whose terms were not reviewed. All four count in the correction.

**20. CRY-DONCH. Long or flat breakout ensemble on BTC and ETH.**
- Rule: for n in 5, 10, 20, 30, 60, 90, 150, 250, 360: enter when the close is the highest of the last n closes, exit when the close is at or below the trailing stop (the highest mid-point of the n-day channel since entry, as set the day before). Weight = min(25% / 90-day annual volatility, 2.0). Average the nine. Half of capital each. Fill at the next daily open. Volatility trades only when the target differs from the holding by more than 20%.
- Data: CRY, BTC Bitstamp daily, ETH Coinbase daily, 360 days of history first. ETH data starts in May 2016, so until ETH has 360 days its half is cash, in the rule and in both benchmarks. Volatility is annualised with 365 days. D 2015 to 2018. C 2019 to 2022. L 2023 to 2026-12-30. L\* from 2025-04-05 (sample ends 19 March 2025, paper dated 4 April 2025).
- BTC and ETH are today's survivors, chosen with hindsight. Net profit therefore proves nothing here; only alpha against holding the same two coins counts.
- Cost 10 bp per side as in the paper. Funding on longs: 0.03% a day before 2019-04-30 (an assumption), then the actual Deribit hourly rate (`interest_1h`, summed per day).
- Type A with two regressors: 50/50 BTC and ETH held, and the same sizing always long. Flat: no. Fits: neither. Known: only to March 2025.
- Neighbours: each n alone; target 15% or 40%; no trade threshold.

**21. CRY-XS. Market-neutral book on funding and momentum.**
- Rule: at the close of day D (UTC), the 50 largest coin perpetuals by median 30-day USDT volume with 60+ bars (`is_tradfi_or_index` = 0, chained by `series_id`); nothing if fewer than 25. Seven signals: minus mean daily funding over 7, 14, 30 days; return to D-1 over 7, 14, 30 days; the average rank of the two 14-day signals. Long the top fifth, short the bottom fifth, 0.5 each side, average the seven. Seven weekday slices, each traded at the next open and held 7 days. At each open, cut any position above 1.5 times its target back to target. A dead contract closes at its last price with full cost; the stress run closes it 10% worse. The funding settled at 00:00 UTC of D+1 is not in the signal, and a position opened at that open neither pays nor receives it. A missing settlement (one hole on 2026-06-24, 405 contracts) uses that coin's last rate.
- Data: CRY perps. D 2020-08 to 2021-06. C 2021-07 to 2022-12. L 2023-01 to 2026-11-30. L\* is empty: the source has used all data to 2026-11-30, and the 1.5x trim was added after a loss in September 2025.
- Type A on BTC. Flat: no. Fits: neither. Known: yes, for every year. Best possible label: CANDIDATE.
- Neighbours: each signal alone; top 30 or 40 coins; quarters instead of fifths; no trim.

**22. CRY-FUND. Buy BTC after extreme negative funding.**
- Rule: percentile of the settled 8-hour rate among the settlements of the previous 180 days (at least 500, ties count half). At or below 10%: buy the BTC perpetual, hold 24 hours after the latest signal. The file has hourly bars, so the fill is the open of the hour that starts one hour after settlement (the paper: 5 minutes).
- Data: CRY BTC funding and perpetual 1h. D 2020-07 to 2021-06. C 2021-07 to 2022-12. L 2023-01 to 2026-11-30. The paper covers data to August 2026, so L\* is empty. The paper measures spot returns without funding; here the perpetual is traded and pays or receives every settlement while held. Best possible label: CANDIDATE.
- Type A on the BTC perpetual. Flat: no. Fits: neither. Known: yes.
- Neighbours: 5%, 15%, 20%; hold 12, 48 hours; lookback 90, 365 days. Secondary: ETH.

**23. CRY-CARRY. Spot long, perpetual short, only when funding beats bills by 5 points.**
- Rule: BTC and ETH, half each. S = funding of the last 30 days x 365/30. Enter when S > bill rate + 5 points: spot for 2/3 of the sleeve, short the same coins, 1/3 as margin. Exit when S < bill rate. Margin below 25% of the short: restore to 50% by selling both legs. Decide at 00:00 UTC, fill at the 01:00 bar.
- Data: CRY Binance spot and perpetual 1h, funding. D 2020-02 to 2021-06. C 2021-07 to 2022-12. L 2023-01 to 2026-11-30. L\* from 2023-05-01 (the paper is from April 2023, its sample ends in January 2022).
- Return above bills. Type A on BTC and ETH. Flat: no. Fits: neither. Known: yes.
- Neighbours: margin over bills 3 or 8 points; window 14 or 60 days.

### Overview

| # | Test | Market | Flat by 16:00 | Fits NQ/ES | Known | Best label possible |
|---|---|---|---|---|---|---|
| 1 | NA-NQ-VWAP | Nasdaq 100 | yes | NQ | yes | CANDIDATE |
| 2 | NA-NQ-BASE | Nasdaq 100 | yes | NQ | yes | CANDIDATE |
| 3 | NA-INTL | 6 non-US indices | yes, local | no | partly | REPLICATED |
| 4 | LETF-NQ | Nasdaq 100 | yes | NQ | yes | REPLICATED |
| 5 | 3F-NQ-AM | Nasdaq 100 | yes | NQ | yes | REPLICATED |
| 6 | 3F-ES-2LEG | S&P 500 | no | ES | yes | REPLICATED |
| 7 | REB-FULL | S&P 500 / 10-year | no | ES + ZN | yes | REPLICATED |
| 8 | REB-ES | S&P 500 | no | ES | relatives | REPLICATED |
| 9 | REB-DAY | S&P 500 | yes | ES | relatives | REPLICATED |
| 10 | BOND-EOM | 10-year | no | no (ZN) | yes | REPLICATED |
| 11 | RSI2-ES | S&P 500 | no | ES | yes | REPLICATED |
| 12 | RSI2-NQ | Nasdaq 100 | no | NQ | yes | REPLICATED |
| 13 | IBS-NQ | Nasdaq 100 | no | NQ | yes | REPLICATED |
| 14 | IBS-ES | S&P 500 | no | ES | yes | REPLICATED |
| 15 | IBS-NQ-1800 | Nasdaq 100 | flat 15:55-18:00, holds the night | NQ | same signal | REPLICATED |
| 16 | VIX-ES | S&P 500 | no | ES | yes | CANDIDATE |
| 17 | TT-ES | S&P 500 | no | ES | yes | REPLICATED |
| 18 | TREND-EWMA | 14 futures, 10 ETFs | no | no | yes | REPLICATED |
| 19 | TSMOM-12 | 14 futures, 10 ETFs | no | no | yes | REPLICATED |
| 20 | CRY-DONCH | BTC, ETH | no | no | no (L\*) | PROVEN |
| 21 | CRY-XS | 50 perpetuals | no | no | yes | CANDIDATE |
| 22 | CRY-FUND | BTC | no | no | yes | CANDIDATE |
| 23 | CRY-CARRY | BTC, ETH | no | no | yes | REPLICATED |

Only 1, 2, 4, 5 and 9 suit an account that must be flat at the close on NQ or ES. Test 15 suits one that allows 18:00 to 15:55.

**Recommended to drop before the run** (the owner of the plan decides; the count stays 23 either way, a dropped test enters as p = 1):
- **21, 22:** no clean locked data, best label CANDIDATE, and the data licence rules out the prop account and the indicator.
- **16:** no clean locked data. Forward test only, if at all.
- **23:** same licence limit; a yield trade, no help for NQ or ES.
- **5, 6:** about 12 trades a year, so about 35 clean locked events; no realistic chance of a decision.

Tests 1 and 2 stay although their best label is CANDIDATE: they fit the owner's market and a flat-by-close account, and a forward test from January 2027 is clean. Tests 18 and 19 stay as a yardstick only; they need several hundred thousand dollars.

## 5. The pass bar

**p value.** One-sided, alpha > 0. Two methods: (a) Newey-West, lag 10 days (21 for families S and K); for type E a Welch t test. (b) Studentised stationary block bootstrap of the (y, x) pairs, 20,000 draws, mean block 10 days (21 for S and K, whole months for tests 8 to 10; for type E, events and controls redrawn by calendar month), seed 20261231. The **larger** of the two counts.

**Gates on open data (D and C)**
1. Net mean return above zero in D and in C, at base cost.
2. Alpha above zero in D and in C (type A: also the exposure-matched difference).
3. Alpha p value on D and C together below **0.00135** (a t of about 3.0) for every test. A correction over the 23 tests alone would ask p < 0.00217 of the best one; the bar is higher because the 23 were picked from a longer list of ideas that already looked good in print. 0.00135 equals a full correction for 37 tests, so Holm over 23 is met automatically. Tests that could not be run count as p = 1; the 23 never shrinks.
4. Placebo: alpha above 95% of 1,000 placebo runs with the same cost. Timed rules: the whole position path is shifted by a random number of trading days (at least 60, wrapping round), which keeps holding times and clusters. Day rules (1 to 4): each day gets the entry times, exits and directions of a random other day. Fixed-date rules (5 to 10, 17): random other dates, same weekday where the rule has one, same holding time. Test 21: the coin weights are shuffled among the coins of that day.
5. At stress cost the net mean of D and C together is above zero. For F1 rules, alpha with the next-open fill is above zero, and tests 11 to 14 and 17 also pass the 15:55 check of section 3. For test 21 the stress run includes the 10% worse exit of dead contracts.
6. At least 30 trades in D and 30 in C, or at least 250 days with a position in each. Otherwise "not testable", which counts as a fail.

**Who goes to the lock:** tests that meet gates 1, 2, 4, 5, 6 and have a raw p below 0.05. k = the number of them that can earn more than CANDIDATE (not 1, 2, 16, 21, 22). The list and k are written down before the lock is opened.

**Gate on locked data**

7. Net mean and alpha above zero in L and in L\*, and the alpha p value on L\* below 0.05 after Holm over the k tests opened.

**Labels**

| Label | Needs | Meaning |
|---|---|---|
| PROVEN | gates 1 to 7, no result over L\* seen for this rule or a close relative | an edge by the standard of this plan |
| REPLICATED | gates 1 to 7, such results were seen, but rule and market were fixed before them | holds in our data; needs a forward test before any real money |
| CANDIDATE | gates 1, 2, 4, 5, 6, raw p < 0.05, and net mean and alpha above zero in L and L\* (tests 16, 21, 22: in L); also the ceiling for tests 1, 2, 16, 21, 22 whatever their p value | **not an edge**; may be luck; demo account only |
| FAIL | anything else | dropped |

- Passes inside one family count as **one** edge. Two dip-buying passes are not two proofs.
- Neighbours are reported as "x of y neighbours have positive alpha". A better neighbour is never adopted. If fewer than half are positive, the report must say "isolated peak" next to the label.
- Secondary markets, single years, single legs and real-VWAP results are information only. None can turn a FAIL into a pass.
- Report every test, also the bad ones, with: trades, net mean per trade in bp, annual return, volatility, information ratio of alpha, 95% interval, worst drawdown, worst day, share of profit from the best 5 trades and from the best year, cost break-even.

## 6. Expected false passes and power

**False passes if no rule has any edge**

| Stage | Expected number |
|---|---|
| Raw p < 0.05 on open data, no correction | 23 x 0.05 = 1.15 |
| Gate 3 (p < 0.00135 each) | 23 x 0.00135 = 0.03 |
| PROVEN + REPLICATED, open data untouched by the sources | 0.03 x 0.05 = about 0.002 |
| PROVEN + REPLICATED, open data worthless because the sources picked their rules on it | at most about 0.05 (the lock alone holds this limit) |
| CANDIDATE, open data untouched | at most about 23 x 0.05 x 0.5 = 0.6 |
| CANDIDATE, open data worthless | up to about 23 x 0.5 x 0.5 = 6 |

The limits hold only for blind locked data. For "Known = yes" the rule may have been proposed *because* 2023 to 2026 looked good. I cannot put an honest number on that; it is why REPLICATED still needs a forward test. A CANDIDATE by itself proves nothing.

**Chance of finding a true edge** (normal approximation; IR = yearly alpha divided by its volatility)

| True IR | Test 3 (12 years open, 1.8 years L\*) | Tests 4, 15 (12 and 3.9 years) | Tests 7 to 9 (20 and 1.9 years) | Tests 11 to 14, 17 (about 29 and 4 years) |
|---|---|---|---|---|
| 0.5 | 1% | 1% | 2% | 5% |
| 0.75 | 5% | 9% | 9% | 22% |
| 1.0 | 15% | 30% | 21% | 45% |
| 1.5 | 45% | 79% | 48% | 81% |
| 2.0 | 71% | 97% | 74% | 97% |

All with k = 3 and t of 3.0 on the open data. QQQ (tests 12, 13) starts in 1999, so its chance is a little lower.

A true IR above 1 is rare for a public rule. So a FAIL means "not shown", not "shown to be useless". Tests 5 and 6 have about 12 trades a year and will almost surely stay undecided.

## 7. Controls for the test code

These run through exactly the same code and report as X1 and X2. The tester is not told which is which. They are not among the 23.
- **Planted edge.** Market: SPY daily excess returns of open data, redrawn with a stationary bootstrap (mean block 10, seed 101) over the calendar 1994 to 2026. Signal: each day with chance 20% (seed 102). Add 0.30% to the market's return on the day after a signal. Rule: long 1.0x on the day after a signal. Cost ES. D 1994 to 2009, C 2010 to 2022, L 2023 to 2026. It **must** pass gates 1 to 7. True gross alpha is about 15% a year, true IR about 1.8 before costs.
- **Pure noise.** The same market with seeds 201 and 202 and nothing added. It must not reach PROVEN or REPLICATED.
- One planted series can miss the lock by bad luck (about 4 in 100) and one noise series says little. So also: 500 noise series (seeds 1000 to 1499) **at zero cost**, where the share with raw p < 0.05 must not be above 7% (below 3% is only reported: the test is then too strict, not too loose); and 100 planted series (seeds 2000 to 2099), of which at least 80 must pass all gates with k = 1.
- **Look-ahead check for every rule:** cut the data at 50 random moments; signals before the cut must be identical to those from the full file.
- **Second coder:** a second person writes each rule from this plan alone. At least 99.5% of trades must match in date, direction and price. Differences are settled by the text here, before p values are printed.
- If a control fails, no result counts until the code is repaired and everything is rerun on open data.

## 8. Order of work, and what follows a pass

1. `split.py`, hashes. 2. Shared library (costs, statistics, placebo) and controls. 3. Rules coded twice. 4. Open data run once, all 23 tests, one table `E/results/open.csv`. 5. Freeze. 6. Lock opened once, `E/results/locked.csv`. 7. Independent review, then the report.

One heavy process at a time, under 2 GB, `nice -n 15`. No market data leaves `E`; nothing is written to the repository.

After PROVEN or REPLICATED, and before real money:
- **Forward test** from 4 January 2027 on a demo account with the frozen code. One look, after 250 trading days or 100 trades, whichever comes later: net mean above zero and real cost per trade not above the stress cost. Stop early only if the drawdown passes 1.5 times the worst one in all tested data.
- **Prop account check** (information, never a reason to pass): whole micro contracts, n = floor(0.4 x the owner's daily loss limit / worst 1% daily loss of one micro). If n = 0, the rule does not fit the account. Then a block bootstrap of the chance to reach the profit target before the trailing loss limit. The owner must supply the real limits, fees and the rule on overnight holds.

## 9. Sources, merges and what was left out

Sources: 1-3 Zarattini, Aziz, Barbon, SFI paper 24-97 (May 2024, version of February 2025). 4 Shum, Hejazi, Haryanto, Rodier, "Intraday Share Price Volatility and Leveraged ETF Rebalancing", Review of Finance 20(6), 2016, 2379-2409 (first draft 2012); background only: Baltussen, Da, Lammers, Martens 2021. 5-6 Baltussen, Terstegge, Whelan, "The Derivative Payoff Bias" (2023; since August 2026 "Third Friday Price Spike"). 7 Harvey, Mazzoleni, Melone, "The Unintended Consequences of Rebalancing", NBER w33554 (first posted 3 February 2025); 8-9 our simplifications of it. 10 Hartley, Schwarz 2019. 11-12 Connors and Alvarez 2008, read only through the specification on ripbacktest.com. 13-14 Pagonidis 2013; 15 our adaptation. 16 ripbacktest.com's own mix, frozen 26 November 2026, not a published book rule. 17 popular rule, tested on ripbacktest.com, frozen 15 December 2026. 18 Carver, "Systematic Trading" (2015); speeds and scalars checked against public copies, not against the book. 19 Moskowitz, Ooi, Pedersen 2012. 20 Zarattini, Pagani, Barbon 2025. 21 github.com/hamkhadafi/crypto-perp-factor-research. 22 Memon, Anklesaria-Dalal, Mishra 2026. 23 Schmeling, Schrimpf, Todorov, BIS 1087 (thresholds by the researchers).

Rule for keeping an idea, set from the researchers' notes and not from any result here: prior belief of at least 0.25, usable data, and at least three years after 2022 or a clear reason to accept less.

Merged: the two noise-area versions with VWAP into 1; five third-Friday entries into 5 and 6; seven rebalancing entries into 7 to 9; three weak-close entries into 13 to 15.

| Left out | Reason |
|---|---|
| Noise area only with the gap, fixed stop and target | picked from about 1,300 variants on the same market, including 2023-2026, so no clean period is left |
| Last half hour with measured same-day dealer gamma | signed option trades not available |
| Third-Friday run-up alone | first leg of test 6 |
| Month-end long only when bonds led; month-end pair without the threshold | parts of tests 7 and 8 |
| Trend with a 10-ATR stop | no usable highs and lows for the futures |
| Currency and commodity carry; half trend half carry; commodity factors | no per-contract prices after June 2020, only 3 currencies |
| Fed press-conference fade | prior 0.22; the source shows the opposite sign before 2020; about 8 events a year |
| Night before payrolls, ISM, GDP | prior 0.18; ISM and GDP dates not verified |
| Dash for cash, pre-holiday, stock/bond momentum, night spread of four indices, weekend bitcoin | priors 0.12 to 0.15 |

Everything on the researchers' "dead" lists and everything that already failed in this project stays out. How the kept rules differ from those failures: the noise area has a band that depends on the minute of the day and on 14 days of history, starts from the previous close as well as the open, checks only each half hour and has no fixed target; test 4 has no price level; test 16 is a stand-alone multi-day trade, not a filter for targets; tests 18 and 19 use months, not 5-minute to 1-hour bars, across many markets.

Known weak points: the Nasdaq and S&P index files of 2010 to 2022, and NQ and ES data of 2023 to 2026, were used in this project many times for other ideas (breakouts, sweeps, targets, filters), not for these rules. For most tests D and C lie largely inside the sample of the source, so passing on open data is expected and only L\* is new evidence. Dip buying (family W) is long when volatility is high; alpha there can be pay for that risk, not skill. ETFs, indices and futures were chosen because they still exist. Many tests move together, so Holm is somewhat strict.

## Change log

**31 December 2026, attack review. No return of any rule had been computed when these changes were made.** Hash of the plan before the review: `753c69dd2c8972dd00a9c00a7a877c8354ae246c51979f0b37e64038ef98c7ec`.

1. **L\* corrected where it broke the plan's own definition** (sample end or publication, whichever is later): tests 1 to 3 to 2025-02-04; 5 and 6 to 2024-01-01; 7 to 9 to 2025-02-04; 20 to 2025-04-05; 23 to 2023-05-01; 16 and 21 empty.
2. **Best labels lowered:** 1, 2 and 16 to CANDIDATE; 3, 8, 9 and 15 from PROVEN to REPLICATED. Only test 20 can still be PROVEN. CANDIDATE now says "not an edge".
3. **Look-ahead and timing:** tests 7 to 9 use SPY and IEF only, because the note future settles an hour before the stock close; new 15:55 check for tests 11 to 14 and 17; funding at 00:00 excluded in test 21; no signal at lunch without a fill in test 3; backfilled VIX noted in test 16.
4. **Test 6:** dividend-adjusted opens and closes, because SPY goes ex-dividend on expiry Fridays. C was 1993 to 2002, where the source itself finds no effect; now D 2003 to 2012 and C 2013 to 2022.
5. **Test 3:** Nikkei from 2011-11-21, Hang Seng from 2012-03-05 (session hours changed; the dates are from general knowledge, the bar counts fit them for Hong Kong).
6. **Multiple testing:** open-data bar raised from p < 0.00217 for the best test to p < 0.00135 (t about 3.0) for every test. k counts only tests that can earn more than CANDIDATE. False-pass and power tables recomputed.
7. **Vague rules fixed:** controls of tests 4 and 6, ties in test 8, the ETH half before 2017, 365-day year, position across the lock date, date clocks, blank bill rate, repeated rows in the old index files, missing funding, exit of dead contracts.
8. **Citations corrected** for tests 4, 5, 6, 7 to 9, 11, 12 and 15 to 18. Test 22 notes that the paper used spot returns.
9. **Project reuse of data** stated in sections 2 and 9; hindsight in the choice of BTC and ETH stated in test 20.
10. **Recommended to drop:** 5, 6, 16, 21, 22, 23 (end of section 4). Not removed; the count stays 23.

Not checked against the original source: the books behind tests 11, 12 and 18, and the paper behind test 19.

**31 December 2026, coordinator, before any run.**
1. **Tests 5, 6, 16, 21, 22 and 23 are dropped** as recommended in section 4. They enter as p = 1; the 23 stays. 17 tests are run: 1 to 4, 7 to 15, 17 to 20.
2. **Files.** `E/split/split.py` was run. Testers read only `E/split/open/*.parquet` (rows up to 2022-12-31; one file per key, clock already converted, repeated rows dropped) and the two calendar files there, which hold dates and no prices. Keys: NAS100, SPX500, DAX, CAC40, FTSE100, NIKKEI225, HSI, ASX200 (1-minute, `time_utc`, `time_local` = bar start), `etf_*`, `fut_*`, VIX, BILL, BTC_bitstamp_1d, ETH_coinbase_1d, BTC_funding_1h, ETH_funding_1h. The original folders were moved away and are out of bounds. The rest is `E/split/locked.tar.enc`; it has the same file names, so the frozen code runs on it unchanged.
