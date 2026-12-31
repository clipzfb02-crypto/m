
## Library author (edgelib, controls). Written before any rule was run.

| Test | Question | Reading chosen |
|---|---|---|
| all, US sessions | "No gap over 5 minutes": difference of the bar starts, or minutes without a bar? | Minutes without a bar. 5 missing minutes pass, 6 fail. Then a price at most 5 minutes old exists at every moment of a valid session. The same for the 10 minutes of the other indices |
| 3 | A gap that touches the lunch break | The parts before and after lunch are judged separately |
| 3 | "Last bar within 5 minutes of the session limits" | The last bar must END at most 5 minutes before the close; the first must start at most 5 minutes after the open |
| all, US sessions | Days that opened at 09:31 to 09:33 (ceremony) or closed at 15:56 | Not a full 09:30-16:00 day in CAL, so invalid |
| all daily | Bill rate "already published" | The value dated d is used from the next business day on; interest = rate x calendar days / 365; rate known at the start of the holding time |
| 10, 11, 14, 17 | CAL starts in 2000 | NYSE holidays 1981 to 1999 by rule, checked equal to the SPY dates 1993 to 1999. Short sessions 1993 to 1999 come from general knowledge, no source file |
| all | Stress cost "2x": are the extras (0.5 bp thin fill, 0.30% financing, bill charge) doubled too? | No. The table cost doubles, also inside the 4 rolls a year. The extras stay |
| all | On which day is a cost booked? | Opening on the first day held, closing on the last day held, because y must be zero on days without a position |
| 20 | Cost is 10 bp a side "as in the paper", but the table has 7 and 11 | 10 bp a side, stress 20 (2x) |
| all type A | Tail of the Newey-West p value | Normal, since the plan equates p 0.00135 with t = 3.0. No small-sample correction |
| all | Standard error inside the bootstrap | The same Newey-West estimator in every draw; for the month version a standard error clustered by the drawn months. p = (1 + hits) / (1 + draws) |
| 8, 9, 10 | "Whole months": how are they drawn? Is method (a) also by month? | Calendar months drawn with replacement, as many as there are. Method (a) stays Newey-West, lag 10 |
| 4 | Welch test with mixed directions | Events are taken net of direction x control mean; the control part enters with the square of the mean direction |
| 7, 18, 19, 20 | "Average exposure times mean(x)" with two regressors | Exposure is given once: 7 = +W stock and -W note; 18, 19 = the always-long book only; 20 = the always-long sized book only |
| all | Gate 2 asks for the exposure-matched difference in D and C; gate 7 does not name it for L and L* | Gate 7 uses net mean and alpha only. The difference is reported for L and L* |
| all | Gate 4 "above 95% of 1,000" on which data? Which seed? | D and C together; at least 950 of 1,000 runs strictly below; seed 20261231 |
| all | Gate 5, next-open alpha and 15:55 check: per period or together? | D and C together (the 15:55 check on the days of the 1-minute file inside D and C) |
| 9, 15, 18, 19, 20, 1 to 4 | Is the next-open check asked for? | No, only F1 rules (fill at the signal close): 7, 8, 11 to 14, 17. Test 10 is exempt in the plan |
| all | Gate 6 for rules with a weights table | 250 days with a position in D and in C; the trade count is only used when there are trades |
| weight rules | Share of profit from the best 5 trades | No single trades exist; the best 5 days are reported instead and named so |
| X1, X2 | Fill rule of the synthetic series | It has no opening price, so gate 5's next-open check does not apply (n/a, not a pass) |
| X1, X2 | Do they pay overnight extras? | Yes, "cost ES" with the overnight extras of section 3, because the position is held from close to close |
| X1, X2, batches | Seeds | numpy default_rng. X1: 101 market, 102 signal. X2: 201 market, 202 signal. Batches: one generator per seed, market first, then signal |
| X1, X2, batches | Calendar and L* | Trading days 1994-01-03 to 2026-12-31. L* = L. Ceiling PROVEN, so that the label shows the gates and nothing else |
| batches | Label for the count "must pass all gates" | All sub-checks of gates 1 to 7 true with k = 1 |
| 1, 2, 4, 15 | Data rule 1 shifts a filled day by the median of that whole day | Done as written. The shift uses later minutes of the same day (locked data only) |
| 3 | The FTSE and Nikkei files have full sessions on local holidays (7 of 10 London holidays in 2022, all 8 checked Tokyo holidays). CAL covers US days only | Literal rule 2: a day with complete bars is valid, so these days stay in. No holiday list was added |

## Library checker (lib_check). Written before any rule was run.

| Test | Question | Reading chosen |
|---|---|---|
| 15 | "Spread over the days held" for a position bought at 18:00: calendar days between two sessions, or between entry and exit? | Exit date minus entry date: Sunday 18:00 to Monday 15:55 is 1 day, not 3. The same for the always-long benchmark. CONTRACT.md said `calendar_days(dates)` for test 15 and was corrected |
| all type A | A bootstrap draw that holds no day with a position has no standard error | The draw is left out of the p value (it was already meant that way, but the code stopped with an error) |
| 7, 18, 19, 20 | Two regressors, one constant or both equal in a period | The other regressor alone |
| 17 | Mondays with a late opening of 1 to 3 minutes in CAL (2001-09-17, 2001-10-08, 2004-06-07) | Not a "full session" (open 09:30 and close 16:00 in CAL), so no trade; same reading as the library author for data rule 2 |

## Coder b, tests 18, 19, 20 (rules_b). Written before any return of these rules was seen.

| Test | Question | Reading chosen |
|---|---|---|
| 18, 19 | What does "drop" a price change mean? | The change is left out of the volatility and set to 0 in the return and in the chained price; the day itself stays. The 5-day gap rule is used for ETFs too (SPY, 2001-09-17) |
| 18, 19 | "Close of t+1", "252 days", "500 days" when markets miss days | Each market counts its own rows. Daily rows = all dates on which at least one market has a bar; a market without a bar that day adds 0 |
| 18, 19 | "Start after 500 / 313 days" | First signal at the close of the 500th / 313th own row (313 = 253 closes + 60) |
| 18, 19 | "Split equally inside" while a market has no history yet | Equally among the markets of the sector that have reached their 500 / 313 rows by that day. A sector with none stays in cash |
| 18, 19 | Price series of an ETF for the signal | The chained futures-like return (adj_close return minus bill, data rule 4) |
| 18, 19 | First ETF day | The ETF rule runs on its own history from the start (band and slices included). Its weight of the signal of 2020-06-29 is filled at the close of 2020-06-30; first return 2020-07-01. All ETF openings are charged there |
| 18, 19 | Last futures day | All futures weights are 0 for signals from 2020-06-29 on. ZC and ZS have no row on 2020-06-30 and close at their price of 2020-06-29 |
| 18, 19, 20 | Does a weight drift with the price between trades? | No. The weight stays as decided until the next trade |
| 18, 19 | S&P 500 benchmark | ES to 2020-06-30, then SPY minus bill; 0 on rows before ES starts (1982, not in D or C) |
| 18, 19 | Daily rows before 1990 | Kept, from the first possible position (1972 / 1971). D starts in 1990 |
| 18, 19 | Year length for volatility, form of the EW statistics | 252 days. Average over all history so far with weights that sum to 1; standard deviation around the EW mean with the finite-sample correction (as pandas ewm defaults) |
| 18 | "Annual volatility" in the position | The span-32 standard deviation of price changes, divided by today's price, times sqrt(252) |
| 18 | "10% of the full position" | 10% of the position at a forecast of 10. Also used for the first trade from zero |
| 18, 19 | "The same book always long" | 18: combined forecast fixed at +10, same band. 19: sign fixed at +1, same slices. No costs |
| 19 | Do the slices exist before day 313? | No. The first 21 own days fill the book one slice a day. A slice keeps its weight, size included, until its next turn |
| 20 | Channel of highs and lows, or of closes? | Closes, today included, as for the entry. The stop at entry is the mid-point of the entry day |
| 20 | State of the nine models at the start | They run on the 360 days of history; the first trade takes over the models that are long at the 360th close |
| 20 | "Target differs from the holding by more than 20%" | abs(target / holding - 1) > 20%, for each coin. A change in the average of the nine models always trades to the full target |
| 20 | "ETH has 360 days" | 360 rows in the file (3 days are missing in May 2016): signal 2017-05-14, fill 2017-05-15 |
| 20 | Daily return with a fill at the open | Old weight from the close to the open, new weight from the open to the close. Costs dated by the contract (closing on the last day held) |
| 20 | Funding | UTC date of `time_utc`, sum of the rows that exist (2019-04-30: 14 hours, 2020-08-27: 22 hours), times the weight of that day. Funding received is put in `gross`, because the library stops on a negative cost. Net is the same |
| 20 | Funding on the two benchmarks | None (benchmarks carry no costs) |
| 18, 19, 20 | "Trades" of a rule with weights | match/b_<id>.parquet = one row per filled change of weight (market, fill time and price, size of the change, weight after); exit_time is NaT and exit_px repeats entry_px. match/b_<id>_weights.parquet = the weights table |

## Coder a, tests 18, 19, 20 (rules_a). Written before any return was looked at.

| Test | Question | Reading chosen |
|---|---|---|
| 18, 19 | "Trading days": which rows, when 14 futures have different holidays? | Each market counts its own rows (signal on row i, fill at the close of its row i+1, first change earned ends on row i+2). The book has one day for every date with a row of any market (131 dates from 1990 to 2020-06 are NYSE holidays with some futures open) |
| 18, 19 | Sector weight "split equally inside" while some markets do not exist yet | Split over the markets of the sector that have finished their own warm-up. A sector without such a market stays cash |
| 18, 19 | "Start after 500 (313) days" | Per market: first decision at the close of its 500th (313th) row. 313 = 252 + 60 + 1 |
| 18, 19 | Does the book start flat on 1990-01-02? | No. Each market runs from its own warm-up; the daily frame starts on 1990-01-01 (start of D) |
| 18, 19 | "Drop price changes" | The change counts nowhere: not in the profit, not in the standard deviation, 0 in the rebuilt price series behind averages and 252-day return, and 0 in both benchmarks. The gap is counted in calendar days between rows |
| 18, 19 | Switch on 2020-06-30 | Futures close at the 2020-06-30 close (corn and soybeans have no row that day: at their last close, 2020-06-29). ETFs are bought at the same close; decision of 2020-06-29; first ETF return 2020-07-01. "Starts from its own history" = averages, slices and band position run on the ETF's full history, so the book is full on the first day |
| 18, 19 | Weights table around the switch | Futures 0 and ETFs filled from the decision of 2020-06-29 on |
| 18 | "Price changes" and "annual volatility" | Differences of the rebuilt ratio-adjusted price (ETF: from adj_close, total return). One standard deviation (span 32) for both uses; annual volatility = it / price x sqrt(252) |
| 18 | Start values of the exponential averages | pandas default (adjust = True, bias corrected) |
| 18 | "Full position", band | Full = the position at a forecast of 10. Band = target +/- 10% of it. Held weight is a constant fraction of the fixed capital between trades, no drift with the price |
| 18 | "Each speed alone" | The factor 1.10 stays (it changes only the size) |
| 18, 19 | "The same book always long" | 18: forecast fixed at +10, no band. 19: all signs +1, same 21 slices. Same volatility, weights and two-row lag |
| 18, 19 | Regressor S&P 500 | The ES change to 2020-06-30, then SPY minus bills; 0 on days without a row or with a dropped change |
| 19 | 252-day excess return | Futures: change of the rebuilt price. ETF: chained adjusted return minus bills |
| 19 | EW volatility | Of daily excess returns, centre of mass 60, around the EW mean, x sqrt(252) (not 261) |
| 19 | 21 slices at the start of a market | They fill one a day during its first 21 days; before that empty |
| 19 | Start for other lookbacks | max(313, lookback + 61) closes |
| 19 | "One rebalance day a month" | All of it at the first close of the month |
| 18, 19 | Placebo shift over two universes | One random shift inside the futures years and one inside the ETF years (each at least 60 days, wrapping inside its part), because a futures position has no price in the ETF years. All markets of a part move together. A market without prices on the new date earns 0 |
| 20 | "Highest of the last n closes", "n-day channel" | Channel of closes, today included; ties count as highest |
| 20 | Exit and entry condition at the same close | The exit counts, new entry at a later close at the earliest (does not occur in the open data) |
| 20 | "360 days of history first" | Rows. All models start flat; first possible entry at the 360th close, fill at the next open |
| 20 | 20% rule: of what, for each model or for the coin? | For the coin: a change of the share of models that are long trades to the target; otherwise trade only if the target is more than 20% of the holding away. The always-long benchmark uses the same 20% rule. Another mix of models with the same count is no signal change (3 days for BTC, 0 for ETH) |
| 20 | 90-day volatility | Standard deviation (n-1) of the last 90 simple close-to-close returns x sqrt(365) |
| 20 | Return of a day with a trade at the open | The part kept earns close to close, the part traded earns open to close |
| 20 | Funding can be negative, but costs must be positive in the contract | Signed funding is taken out of `gross` (also shown as column `funding`). Costs hold only the 10 bp a side. Same funding in the stress run |
| 20 | Funding day | Sum of the hourly rows stamped on that UTC date, charged on the weight held from that day's open. 2019-04-30 has 14 rows, all "actual". Missing hours are not filled; a day without any row takes the last known day |
| 20 | Do the two benchmarks pay funding? | No (coins held; benchmarks carry no costs) |
| 20 | ETH half before 360 days | 0 in rule, benchmarks and placebo |
| 18, 19, 20 | Trades file for the second-coder check | These are weight rules: match/a_<id>.parquet holds the table of decided weights (index = decision date, one column per market), as CONTRACT.md allows |

## Coder b, daily rules (t07 to t14, t17). Written before any return was seen; no reading was chosen by a result.

| Test | Question | Reading chosen |
|---|---|---|
| 7 | "Skip the first 60 days" | Row 0 = first IEF day (2002-07-30), rows 0 to 59 have no position, first weight at the close of row 60 (2002-10-23). Both portfolio sets run from row 0 at 60% |
| 7 | The threshold reset looks at w(t-1), not at the drifted weight of day t | Literal: S(t) = drift(w(t-1)) - 60%; if abs(w(t-1) - 60%) >= d then w(t) = 60%, else w(t) = drift(w(t-1)) |
| 7 | Costs of the note leg | ZN cost on each change of weight; financing and rolls only on the stock leg (section 3 names equity index positions only) |
| 7, 8, 9, 10 | "Trading day of the month" | NYSE days that really took place (library calendar). In October 2012 this counts without 29 and 30 October (storm), which nobody knew on the 24th. Not corrected: literal reading |
| 8 | "Five trades": are five trades counted and paid when the direction stays the same? | Costs are charged on each change of position (section 3) and a position kept without a trade is one trade (CONTRACT), so equal neighbours are one trade |
| 8, 9 | First month | IEF starts 2002-07-30, so July 2002 has no last close of the previous month. First signals in August 2002 |
| 8, 9 | Rs, Rb total or above bills? | The same bill return comes off both, so the sign is the same; adjusted prices used directly |
| 9 | Early-close day inside the last four | Counts as one of the last four, but has no trade |
| 9 | Costs when two days in a row have the same direction | Flat every night, so a full round trip and one 09:30 fill every day |
| 10 | Which calendar for the ZN file: the file's own days or NYSE days? | NYSE days, known in advance. The file's own days would give other dates in 3 months: 1982-12, 1985-09, 2012-10 |
| 10 | The file has no row on the day of a fill (only 1982-12-31) | Fill at the next close in the file (1983-01-03) |
| 10 | August 1982 (file starts 1982-08-30, after the buying day) | No trade. First trade 1982-09-27 |
| 10 | Roll cost of ZN | None: the plan charges futures rolls only in the trend tests. Many ZN roll days in the file lie at the end of February, May, August and November, inside the holding window |
| 10 | Change from ZN to IEF | ZN rows to 2012-12-31, IEF rows from 2013-01-02 (first return from the IEF close of 2012-12-31). No position is open at the change |
| 11 to 14, 17 | "First trade after 250 days" | 250 days of data come first: the first possible signal is at the close of row 250 (the 251st day). Same in the 1-minute check, counted in valid sessions |
| 11, 12 | "No re-entry the same day" | At a close that sells, no buy signal is looked at. The next possible buy is the next close |
| 13, 14 | IBS on raw or adjusted columns when IBS is exactly 0.20? | adj_* columns (data rule 4), no rounding and no tolerance. Rounding in the 7th digit decides these ties: raw and adjusted columns differ on 9 SPY days and 3 QQQ days |
| 13, 14 | "09:30-16:00 day": early-close days in the daily files | Kept: the ETF bar of that day is its regular session. In the 1-minute check they are invalid by data rule 2 |
| 13, 14, 17 | Test 13 and 14 start, test 17 D from 1994 | Rules run from the first row of the file (1993, 1999); the period masks cut. Test 17 has trades in 1993 that belong to no period |
| 17 | Tuesday is an early close | Tuesday is "open", so the trade is taken and sold at that day's close (daily file) |
| 11 to 14, 17, 15:55 check | Invalid sessions between two valid ones | They are not in the lookback and have no fill: a position is kept to the 15:59 close of the next valid session. In test 17 four exits move from Tuesday to Wednesday (2013-04, 2013-08, 2014-06, 2017-10). "Previous close" is the 15:59 close of the previous valid session |
| 11 to 14, 17, 15:55 check | Close history of the 15:55 signal | Final 15:59 closes for the earlier days, the 15:55 price only for today; high and low from the bars that ended by 15:55 |
| 11 to 14, 17, 15:55 check | Return of the index file | Plain price change, no bill rate taken off and no CFD charge, in the rule and in the benchmark alike; cost as in the main test |
| 7, 8, 11 to 14, 17, next open | How is a day with a fill at the open marked? | At its close: the old position earns the night (above bills), the new one the day; benchmark stays close to close. +0.5 bp per unit traded (a flip counts two), also on the notes in test 7. Test 17 buys at Tuesday's open and sells at Wednesday's open |

## Coder a, tests 7 to 14 and 17. Written before any p value or return of these rules was computed.

| Test | Question | Reading chosen |
|---|---|---|
| 11 to 14, 17 | "First trade after 250 days" | 250 closes of the file come first; the first possible buy is the close of day 251. In section 3 the same for all five rules on the 1-minute files (250 valid sessions). The ETF files of 13, 14 and 17 need no warm-up ("from the start") |
| 7 | "Skip the first 60 days" | The first position is decided at the close of day 61 of the SPY/IEF file (2002-10-23). The portfolios run from day 1. Tests 8 and 9 have no skip; their first month is August 2002, the first with a last close of the month before |
| 13, 14 | IBS exactly 0.20: the adjusted prices carry noise of about 3e-7 in the ratio, so real ties (0.28 / 1.40) fall on both sides | IBS is rounded to 5 decimals, so a tie counts as <= 0.20. Compared with whole cents and 1/512: no day of SPY or QQQ differs at 0.20. Without this about 10 days of SPY and 9 of QQQ would be decided by noise |
| 17 | D starts in 1994, SPY in 1993 | The path starts with the file, as the contract says; 1993 lies outside D. The placebo draws from D and C only |
| 17 | The same on Friday (neighbour): the next calendar day is never open | Friday to Monday, if that Monday is open |
| 17 | 15:55 check: Tuesday is a short day or has holes in the 1-minute file | Short Tuesday (known in advance): no trade. Hole on Tuesday: sold at the next valid 15:59 close |
| 11 to 14, 17 | 15:55 check: a position over an invalid day | Invalid days are not in the series; the return runs from one valid 15:59 close to the next, financing for all calendar days between |
| 11, 12 | 15:55 check: which past closes go into RSI and averages? | Past days with their 15:59 close, today with the price at 15:55 |
| 13, 14 | 15:55 check: high and low | 09:30 up to 15:55 for the 15:55 signal, the whole session for the 15:59 signal |
| 11 to 14, 17 | Return of the 1-minute index files | Plain price change for the rule and for the benchmark, no bill rate; the CFD charge of section 3 names test 15 only |
| 7, 8, 11 to 14, 17 | Next-open fill: which daily return? | Old position from the close to the next open, new position from the open to the close; benchmark stays close to close. Each unit traded at the open pays 0.5 bp more, a reversal two units, the note leg of test 7 too |
| 8 | Rs and Rb: raw or above bills? | Adjusted price ratios as written; the order of the two is the same |
| 8 | "Five trades" | The signal is read on each of the five days; an unchanged side is kept without cost, a change of side is two trades |
| 9 | "Skip early-close days" | They still count as one of the last four trading days; no trade on them |
| 10 | Which trading days count for the note future? | The dates of its own file (exchange calendar, known in advance). It matters in October 2012 (exchange open while the NYSE was closed) and December 1982 |
| 10 | The future rolls on the last days of a quarter while held | `close_ratio_adj` as it is; section 3 charges roll days in the trend tests only, so no roll cost here |
| 10 | Neighbour TLT | TLT alone on its whole history (from 2002-07-30) |
| 7 | Report A and B alone | W = A / 2 and W = B / 2 |
| 7 | Neighbour "reversal day one day later" | The reversal position is taken at the close of the second trading day of the month, none on the first |
| 7 | Futures 1997 to 2002, reported only | SECONDARY `fut_1997_2002`; lies outside D and C, so only its own numbers can be shown |
| 7 | Gate 4: the plan lists test 7 under fixed dates, but the threshold signal A is there every day | A is shifted round the circle by at least 60 days, B (last five days plus reversal day) goes in whole month blocks to random other dates; costs anew |
| 8, 9, 10 | Gate 4: "random other dates, same holding time" | Whole month blocks (5, 4, 3 days) with their directions go to random other dates outside all real month-end days; costs anew. Test 9: never on an early close |
| 17 | Gate 4: "random other dates, same weekday" | Mondays with the same conditions that did not close lower (770 in the file, 629 signals) |
| 8, 9, 10, 17 | Weak point of gate 4, not a choice | "Other" dates leaves out the real ones. For test 17 few Mondays are left to draw from, so the placebo spread is narrow and gate 4 is easier to pass than 5% (roughly 30% by a rough calculation if there is no effect). Gate 3 is not touched by this |

## Coder b (rules_b: t01, t02, t03, t04, t15). Readings fixed from the text, no return was looked at.

| Test | Question | Reading chosen by coder b |
|---|---|---|
| 1, 3 | A long closes because P < average price while P is still above Upper (or the mirror case). Does it buy again at the same check? | Yes, literal: "first exits, then, if flat, P > Upper buys". Two trades, same fill price, full cost for both. Happens 506 times among 3,029 trades in test 1 and 3,172 times among 17,783 in test 3. **Matters for costs and for the trade match** |
| 1 to 4 | "Previous session's 15:59 close" after an early close, an invalid day or a hole in the data | Last bar of the previous VALID session, however long ago (data rule 2: invalid days are in no lookback) |
| 1 to 4 | "Open of the 09:30 bar" when only the 09:31 bar exists (still a valid day); same for the other indices, first bar up to 5 minutes late | Open of the first bar of the session |
| 1 to 4 | "15:59 close" when the last bar is 15:58 | Close of the last bar of the session; exit time is written as the session close (16:00) |
| 3 | Gaps of 6 to 10 minutes are allowed, so P(T) can be missing (about 100 day and time pairs, mostly Nikkei) | No check at that time on that day. In sigma that session keeps its place among the 14 and gives no value (mean of the others) |
| 1 to 3 | Neighbours: checks every 15 or 60 minutes | Counted from the first check (10:00 in New York), up to 30 minutes before the close. In Tokyo and Hong Kong no check from the first to the last minute of the lunch break, both included (so also none at 11:45) |
| 3 | Does a market still in its 14-session warm-up count in the equal weight? | No, from its first session after the warm-up. Nikkei and Hang Seng sessions before 2011-11-21 and 2012-03-05 are not used for the warm-up either |
| 3 | "2023-02-20 to 2023-07-28 is left out" | The days are not traded and not in any lookback |
| 1 to 3 | Exposure of a position held for a part of the session | Signed share of the session's trading minutes held (lunch not counted) |
| 4 | Is the first valid day (no previous close, so no R) a control day? | Yes, "all other valid days". It has no row in daily |
| 4 | Neighbour entry 14:30, 15:00, 15:30 | R is measured at the same time as the entry |
| 15 | "First bar at or after 18:00 that evening (Sunday for a Monday)" with a holiday between | First bar in the file from 18:00 of the signal day on: Sunday evening for a Tuesday after a Monday holiday, Wednesday evening before Thanksgiving. 5 of 528 entries are not between 18:00 and 18:59 (for example 06:00 after New Year) |
| 15 | "Sell at 15:55", "12:55 on an early close" | Open of the 15:55 (12:55) bar, or of the next bar |
| 15 | Is an early-close day valid as an exit day? | Yes when data rule 2 holds with 13:00 as the close. It gives no signal itself, since the signal needs a valid (full) session |
| 15 | The next trading day turns out invalid (hole in the bars) | Literal "invalid days are not traded": no trade and no row. 6 of 534 signals fall away this way (signals of 2013-06-20, 2013-08-30, 2015-08-20, 2015-09-17, 2015-12-17, 2017-04-19). **This uses knowledge of the next day**, and one of them would have been held into 21 August 2015 |
| 15 | Which days are in the always-long benchmark? | Every valid or valid early-close day with a price from 18:00 of the previous trading day, also when that previous day was invalid |
| 15 | Bill charge: in the cost columns or in the return? | In x and in gross (gross = e * x, as `placebo_shift` needs), not a second time in the cost. Net is the same. Bill rate known on the entry date |
| 15 | Neighbour "entry at 09:30" | Signal of the previous trading day, first bar from 09:30, exit 15:55; one 09:30 fill, no overnight extras; benchmark over the same window |
| 1, 2, 4, 15 | Fact, not a choice: data rule 2 drops 37 full NASDAQ days since 2010-12, among them 2015-08-24, 2020-03-09, 2020-03-12, 2020-03-16, 2020-03-18 and many quarterly expiry Fridays of 2012 to 2016 (first bar after 09:31) | Left out as written. Validity needs the whole day, so days with trading halts are never traded in the test but would be in real life |
| 1 | True-average-price report | `t01.true_vwap()`; None without NQFUT.parquet. It gives the rule with the volume weighted price and, for comparison, with the plain average on the same futures file. Percent moves there are distorted by the point back-adjustment |

## Matcher, tests 18, 19, 20 (match/RULINGS_slow.md). Settled before any return was looked at. These rows replace the readings of coder a and b above where they differ.

| Test | Question | Reading chosen |
|---|---|---|
| 18 | Price of an ETF for the averages | `adj_close` (data rule 4), not minus bills |
| 18, 19 | Dropped price change in the EW standard deviation | Taken out of the list; it does not age the older values |
| 18 | "The same book always long" | Forecast fixed at +10, with the same 10% band |
| 20 | State of the models at the 360th close | All flat; they enter only on a new signal |
| 20 | Where is funding booked? | Paid funding (both coins together, per day) in the cost columns, received funding in `gross`. net is the same |
| 20 | Is the day of a sale at the open a day with a position? | Yes, it has a return from the last close to the open |
| 18, 19 | Placebo: one shift for the whole path, or one for each universe? | One for each universe, as coder a chose: a futures position has no price in the ETF years |

## Coder a (tests 1, 2, 3, 4, 15). Written before any return was computed.

| Test | Question | Reading chosen |
|---|---|---|
| 1, 3 | A long closes because P < average price while P is still above Upper: is it bought again at the same check? | Yes, word by word: "first exits ... then, if flat: P > Upper buys". Two trades, one extra round trip. This is 506 of 3,029 trades in test 1 and 3,172 of 17,783 in test 3 |
| 1 to 4 | "Previous session's 15:59 close" when the day before was an early close or an invalid day | The close of the previous VALID session (data rule 2: invalid days are in no lookback). Also across the long holes of the data |
| 1 to 4 | Open when the 09:30 bar is missing (a valid day may start at 09:31) | Open of the first bar of the session |
| 1 to 3 | First day in the series | The first valid session with 14 (or the neighbour's number of) earlier valid sessions. Nikkei and Hang Seng count from their start dates in the plan |
| 1 to 3 | Neighbour "every 60 minutes" from 10:00 to 15:30 | 10:00, 11:00, ... 15:00; the grid starts 30 minutes after the open. Sigma always uses the same clock time |
| 1 to 3 | Exposure of a day with a position for part of the session (exposure-matched difference) | Signed share of the session's minutes in the position (lunch not counted) |
| 3 | Neighbours with 15 or 60 minute checks around lunch | No check from the start to the end of lunch, both included (the plan's list for 30 minutes follows from this) |
| 3 | A valid day with a gap of 6 to 10 minutes: no price at a check that is at most 5 minutes old | No decision at this check. In sigma that session is left out of the mean at this clock time |
| 3 | Equal weight over "the markets with a valid session that day" | Markets that also have their 14 earlier sessions. Rule and benchmark use the same markets and weights. `size` in the trade list is this weight, `net` includes it |
| 3 | Placebo: which other day does each market take? | One other date for all markets, so that common days stay together. A market without a session on that date takes a random other day of its own |
| 4 | Neighbour entry 14:30, 15:00, 15:30: is R measured at 14:45 or at the entry time? | At the entry time |
| 4 | First valid day of the file (no previous close) | Neither trade nor control |
| 15 | First bar "at or after 18:00 that evening (Sunday for a Monday)" when Monday is a holiday, or the evening has no bar | The first bar in the file from 18:00 of the signal day on whose clock time is 18:00 or later and that lies before the exit day (Friday to Tuesday: bought on Sunday). No such bar (Christmas and New Year reopen at 06:00, holes): no trade and no row that day |
| 15 | Exit day that is not a valid session | Not traded, no row (7 signals up to 2022 have no trade for this reason or the one above). Early closes are allowed by the plan if a 12:55 price at most 5 minutes old exists. Signals come only from valid full sessions |
| 15 | Which bill rate for the CFD charge? | The one already published on the entry date, times exit date minus entry date |
| 15 | Placebo costs | Every held day is one round trip, so the day's own cost (nights, bill rate) is charged where the shifted position lands |
| 15 | Neighbour "entry at 09:30" | Same signal, bought at the 09:30 open of the next trading day; one thin fill, no overnight extras; benchmark 09:30 to 15:55 (12:55) without bill charge |
| 1 | True average price on NQ futures | Function `true_vwap_report()` in t01.py, not in SECONDARY: it needs NQFUT.parquet, which exists only in the locked folder. All its prices come from the back-adjusted future, so percent moves are approximate |

## Matcher of tests 7 to 14 and 17. No return was looked at. Reasons in match/RULINGS_daily.md

| Test | Question | Reading chosen |
|---|---|---|
| 13, 14 | IBS exactly 0.20 | Counts as <= 0.20; rounded to 5 decimals against file noise (coder a) |
| 10 | Trading days of the month | Those of the traded market: the ZN file to 2012, NYSE days from 2013 (coder a) |
| 7, 10 | A change decided at the last close of the data | Its closing cost belongs to that day (coder a) |
| 8, 9, 10 | First day of the daily series | First day on which the signal or the return exists, flat days included (coder b) |
| 7, 8, 11 to 14, 17 | Exposure on a day with a fill at the open | Average of the old and the new position; not used by any gate (coder b) |
| 7, 8, 9, 10 | Placebo blocks next to each other | One free row between blocks, so holding time and cost stay as in the rule |
| 7, 8, 9 | October 2012: month end counted without the two storm days, unknown at the time | Left as it is (literal reading, both coders); open point for the coordinator |

## Matcher, tests 1, 2, 3, 4, 15 (match/RULINGS_intraday.md). Settled before any return was looked at. These rows replace the readings of coder a and b above where they differ.

| Test | Question | Reading chosen |
|---|---|---|
| 15 | "Sell at 15:55" (12:55): close of the bar before, or open of the 15:55 bar? | Open of the 15:55 (12:55) bar (section 3, F2) |
| 15 | "First bar at or after 18:00 that evening" when the first bar after 18:00 of the signal day has an earlier clock time (06:00, 16:30, 17:05) | First bar with a clock time of 18:00 or later before the exit day; none: no trade and no benchmark row |
| 15 | Bill charge of the rule | In the cost columns, and in the benchmark |
| 15 | Early close as exit day | Only if data rule 2 holds with 13:00 as the close |
| 4 | Is the first valid day of the file a control day? | Yes, "all other valid days" |
| 1, 3 | Price exactly equal to the average price | Equal is not below or above: no exit. Average rounded to 1e-7 of a point |
| 1 to 4, 15 | Validity of a day is known only at its close (data rule 2) | Kept as written. Must be stated next to the results |

## Runner (run_open.py, run_locked.py). Written after the open run and before the lock; none of these readings changes a gate or a label on open data.

| Test | Question | Reading chosen |
|---|---|---|
| 14 | 15:55 check "at least half of the alpha with signal and fill both at 15:59" when that 15:59 alpha is negative | Literal: a positive 15:55 alpha is above half of a negative number, so the gate is met. Stated in OPEN.md |
| all | Does k include tests that qualify but fail gate 3 (they can only become CANDIDATE)? | Yes, literal: section 5 excludes only tests 1, 2, 16, 21, 22 from k, by their best label |
| 1, 2 | Their p value on L* | Shown without Holm, because they are not among the k. It decides nothing, their best label is CANDIDATE |
| 1 | True average price report when test 1 is not in the list of qualified tests | Then it is not run: the lock is opened only for tests that qualify |
| 18, 19 | A weight change decided on the last open days whose closing cost is booked on the last day held | Seen only in the locked run, lies in no period (about 0.001 bp in the trial). Reported in locked.csv, column cost_on_last_open_days_bp |
| 1, 2, 4, 7 to 15, 17 | "Old periods at the tick size and price of their own year" | One tick a side and today's commission in points, at the level of the entry day: index file or SPY x 10, QQQ x 41, ZN contract price (after June 2020 the last one). Financing and rolls stay at today's cost. Report only |
| 7 | Second market lines (secondary) | Reported for D and C only, the futures version for 1997-09-10 to 2002-07-29 |
