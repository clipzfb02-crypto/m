# A common sweep and gap setup as one fixed rule (written 31 Dec 2026, before any result)
Bars: 5 minutes, times in New York, known at bar close only. Markets: Nasdaq 100 and S&P 500, pooled; both must agree in sign.
ATR = simple mean of true range over the 14 bars before the bar in question. Trading day starts 18:00 New York.
1. Levels: high and low of the previous trading day; of Asia (18:00 to 00:00); of London (02:00 to 05:00). A session's level exists only after that session ended, and only until the trading day ends. A level is used up by the first bar that trades beyond it.
2. Window: the sweep bar opens in 02:00-05:00 or 08:30-11:00.
3. Sweep: the first bar that trades beyond a level closes back inside it. High swept -> look for a short; low swept -> look for a long. If one bar sweeps both sides, ignore it.
4. Displacement: one of the next 6 bars has a body of at least 1.5 ATR in the trade's direction, and it is the middle bar of a three-bar gap: for a short, low of the bar before > high of the bar after, gap at least 0.1 ATR (mirror for a long). Take the first such bar. If price trades beyond the sweep's extreme before the gap is complete, no trade.
5. Entry: from the bar after the gap is complete, a limit order at the gap's near edge (the edge price meets first on the way back), valid 12 bars. Filled only if price trades one tick (0.25) THROUGH it. No fill after 15:55; cancelled if the sweep's extreme trades first.
6. Stop: two ticks beyond the extreme from the sweep bar to the fill. Risk R = entry to stop. Skip if R < 4 ticks.
7. Exit: target 1R (test A) or 2R (test B), stop, or the close of the bar that ends at 16:00. Stop first when one bar holds both; in the fill bar only the stop can be hit. Cost per trade: 1.0 point Nasdaq, 0.5 point S&P. One trade at a time per market.
Filters, all four combinations: (none); PD = for a short the entry is above the middle of the last 288 bars' range, for a long below; BIAS = the last break of a confirmed 1-hour swing (3 bars each side) was in the trade's direction; both.
Tests: 4 filters x 2 targets = 8. Measure: average result in R after costs, bootstrap of whole weeks, 4,000 draws.
Find: Nov 2010 to Dec 2016, average > 0 with p < 0.05 (one-sided) and > 0 in both markets. Confirm: Jan 2017 to Dec 2022, average > 0, Holm p < 0.05 over the found ones, > 0 in both markets, at least 100 trades. Final: futures files (Dec 2022 on), average > 0.
Second question (S, 1 test): the engine's own targets of dol_long.py. A target is "with the setup" when steps 1-4 completed in its direction within the 24 bars before it became the target. Compare target-first minus mirror-first of those against all others: same find / confirm split by calendar years of that file set, p < 0.05 two-sided, at least 200 targets.
Report also: results before costs, share of 1R wins, trades per year, and the same numbers for a random entry in the same windows with the same stop distance.
