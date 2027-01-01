# APEX user guide

APEX is one chart indicator. Its main drawing is the **draw on liquidity (DOL)**, the price level it ranks as the likely next target.

It does **not** give BUY or SELL signals. It cannot trade for you.

<!-- Editors: the notes "P6: AC-16" mark text that waits for a check on the real platform. Do not strengthen the sentence next to a note until that result is in. The other Phase 6 results are in: see APEX_TESTS/phase6/RESULTS_SUMMARY.md. -->

**On this page**

1. [Put it on your chart](#1-put-it-on-your-chart)
2. [What you see](#2-what-you-see)
3. [The label, line by line](#3-the-label-line-by-line)
4. [When the target changes](#4-when-the-target-changes)
5. [What "reached" means](#5-what-reached-means)
6. [The three looks](#6-the-three-looks)
7. [Extras](#7-extras)
8. [Alerts](#8-alerts)
9. [First settings](#9-first-settings)
10. [Check it yourself with replay](#10-check-it-yourself-with-replay)
11. [Honest limits](#11-honest-limits)
12. [Messages you may see](#12-messages-you-may-see)
13. [Short names](#13-short-names)

---

## 1. Put it on your chart

These steps are for fbcharts, which runs Pine Script. Button names may differ a little in your app.

1. Open the file `APEX_ULTIMATE.pine` and copy **all** of it.
2. Open a chart, then open the Pine script editor.
3. Delete what is in the editor. Paste the APEX code.
4. Save it and add it to the chart.
5. Use normal candles or bars. On Heikin-Ashi, Renko and similar charts APEX switches the target off and tells you why.

Pasting a long script is easier on a computer. After that you can look at the chart on your phone.

If you see a red error, copy the exact message and the line number and report it.

> **Status:** an earlier test build loaded on fbcharts with no errors. This final version still needs the same check. <!-- P6: AC-16 -->

## 2. What you see

With the default settings (the **Neon** look) you see:

- **One target.** A glowing line inside a dashed zone, with a thin dashed line from price to it.
- **One tag** at the end of the target: its name and its **PoT**.
- **TP1:** a dotted line on the way to the target, nearly always halfway. It is set once and stays until the target changes. It turns grey with a ✓ when price trades through it. There is none when the target was very near (under 1 ATR).
- **One gap box:** the newest inversion fair value gap, if there is one.
- **Session boxes** (charts up to 1h): Asia, London, NY AM and NY PM, shaded, with their names. The newest 16 stay.
- **The market data panel** at the bottom left (1m to 4h charts).

Colours:

- **Green:** the target is above price.
- **Red:** the target is below price.

Green does not mean buy. Red does not mean sell. The colour only tells you which side of price the target is on.

If there is no fitting target, a grey label says **"DOL: no target within 6 ATR"**. That is normal.

### TP1: what it can and cannot do

| Of 100 targets that had a TP1 | 5m | 4h |
|---|---|---|
| TP1 reached before the target changed | 72 | 69 |
| DOL target reached before it changed | 58 | 55 |

It is reached more often because it is nearer. It also pays less, for the same reason. In our tests, taking profit at TP1, at the target, or half and half made no money beyond what luck explains, even before costs, with a stop as far away as the target or half as far. So use it to manage a trade, not as a reason to enter.

Turn it off under **Show → TP1 (nearer first target)**. Touch the target's tag to see how many targets and TP1s were reached on your chart.

### PoT and how it is worked out

**PoT** is the chance that price **touches** the target within the next 60 candles (5 hours on a 5m chart, 60 hours on a 1h chart). It changes with every closed candle.

- **It is not a win rate.** Price can hit your stop first. In our tests, with a stop as far away as the target, 45 of 100 won, 48 lost and 7 did neither, before costs.
- **The calculation is in the panel**, for example `2.05 / 4.84 ATR = 0.42, so 67%`. First number: how far the target is. Second: how far price usually moves in the next 60 candles. On 5m index charts it changes with the time of day (most from 5 to 9 am New York) and with how wild the market is; on 1h charts it changes with how wild the market is only; on 1m index and Bitcoin charts it is always 4.84 ATR. The chance is twice the normal-curve tail beyond their ratio.
- **It depends on distance, and on 5m index charts also on time of day and how wild the market is (on 1h charts only how wild it is).** Near targets get a high PoT, far targets a low one. It says nothing about direction: a level equally far on the other side gets the same number.
- **It was checked on past data:** on 5m prices of the Nasdaq 100 and S&P 500 index (CFD prices, not the futures) in 2012, 2014, 2016, 2018, 2020 and 2022, years that were not used to make it (811,981 candles), it said 70 of 100 on average and 69 were touched. By hour of the day it was off by about 3 points on average, in single hours of single years by up to 20. Numbers below 20 were a little too low.
- **On 1h** it was checked on the same two markets, 2011 to 2022 (31,781 candles from 16 stretches): it said 74 of 100 on average and 77 were touched. So it is a little too low there. **On 4h it failed our check**, so 4h shows no PoT.
- With the default mode STEADY it shows only on 5m charts of NQ and ES (also NAS100, US500 and similar). The other charts in the next line need Operating Mode = BALANCED or FAST.
- It shows only where it passed our check: NQ, ES, YM and RTY (also NAS100, US500 and similar) on 5m and 1m, and Bitcoin on 5m and 15m; on 1h only NQ and ES (also NAS100, US500 and similar). The 1m check used NQ and ES only. The chart must also have overnight candles (5 pm to 8 am New York); with regular hours only, PoT is not shown. On other charts the tag shows "Nearness rank" (the Draw Score) instead, which is not a chance.

### The market data panel

It is there to inform you. **It never changes the target and it is not a signal.** We tested order flow, options and macro data as filters for the target; nothing held up on new data.

| Row | What it tells you |
|---|---|
| Flow est. 1 hour / today | Of every 100 traded, how much more was traded in minutes that closed up (more buying +) or down (more selling −). It is an **estimate**, not a real record of buyers and sellers. NAS100 charts use the QQQ perpetual and SPX500 charts the SPY perpetual; futures charts use their own volume. "Today" starts at 18:00 New York |
| Fear (VIX) | How big a move S&P 500 options price in for the next 30 days. On fbcharts / dmcharts it is a price that follows VIX futures, so it can differ a little. Below 15 calm, 15 to 20 normal, 20 to 30 high |
| Dollar, US 10Y yield | Their level, and whether they rose or fell since 18:00 New York |
| Next big news | The next jobs report, CPI or Fed rate decision of 2027, New York time. Other news is not listed. Dates can move, so check the day before |

- A row without data on your chart is left out. **On fbcharts / dmcharts a 5m chart has room for order flow and VIX, but not for the dollar and the yield** (the app loads only 8 data series per script). On TradingView all rows can load.
- It is not level 3 data, and there is no dark-pool or options-flow feed. No chart script can read the full order book, and the chart app has no feed for the other two.
- Turn it off under **Market Data → Market data panel**. If rows are missing, pick your platform under **Data source**.

**What is ATR?** The average size of a recent candle (the last 14). "2.0 ATR away" means about two average candles away.

## 3. The label, line by line

The Neon tag has two lines: the target's name and its PoT. For 3 candles after a change it also says what happened to the last target. The **APEX** look has a longer label.

A typical APEX label looks like this (example numbers):

```
DOL ▲ PDH
1.8 ATR away [L2] · Draw Score 64/100 (nearness vs recent targets, not a chance) [K2·L4]
◐ event risk unknown [L1]
not a trade signal
```

**Line 1: what the target is.** ▲ is above price, ▼ is below. "PDH" is the previous day's high. All short names are in [section 13](#13-short-names).

**Line 2: how far, and the Draw Score.**

- The distance is measured from the last closed candle.
- The **Draw Score** goes from 0 to 100. It compares this target with the targets of the last 500 bars. A high number mostly means "nearer than most recent targets".
- The Draw Score is **not a chance**. 64 does not mean 64 out of 100 times. It is also not a strength rating.
- In our tests on past data, the best level on each side was reached more often when its score was higher, on every chart tested. Example: Bitcoin 1h, within 60 bars. The lowest tenth of scores was reached 42% of the time, the highest tenth 93%. Random price levels at the same distances did just as well (43% and 93%). So the score tells you how near a target is, and nothing more.

**The chance line (often missing).** Sometimes you see a line that starts with "Est(60)". It is this chart's own estimate of the chance that price touches the target. The number in brackets is how many bars ahead it looks.

- It appears only after APEX has checked its own past estimates on this chart and they passed its test.
- Some charts may never show it. That is on purpose: no number is better than a bad number.
- It is an estimate, not a promise. The number after "±" shows how unsure it is.
- We tested the check itself with computer-made price data where the estimates were wrong on purpose. It let the line appear by mistake in about 1% of those runs at worst. That is a test of the check, not proof that the line is right on your chart.
- "chance shown only for this side's nearest target" means the target on screen is being held, but another one on that side now ranks first.

**The "previous" line.** For 3 bars after a change, the label says what happened to the last target. For example: "previous: PDH reached ✓".

**The small tags** in square brackets tell you what kind of fact it is:

- **[L1]** seen directly on the chart
- **[L2]** calculated from the chart
- **[L3]** an event with a fixed rule
- **[L4]** the model's reading, so treat it with the most care
- **[K2]** a rank, not a chance
- **[K3]** a model estimate from distance, not checked on this chart
- **[K4]** the chance line, an estimate
- **[R]** a count of what happened on this chart

**Want more?** Hold your finger or mouse on the label. If your app shows tooltips, you get the exact price, when the level formed, why it was picked and how long it has been shown.

## 4. When the target changes

APEX does not jump to a new target on every small move. It **holds** the target. The target on screen stays until one of these happens:

| What happened | What the label says next |
|---|---|
| Price traded through it | "reached ✓" |
| Another target became much nearer and stayed much nearer | "dropped, this target is much nearer" |
| It got more than 6.6 ATR away | "dropped (now too far away)" |
| The level disappeared or no longer counts | "dropped (…)" with the reason |

- **Changes happen when a candle closes.** APEX does not change the target inside an open candle. In our offline tests the target did not move on any of them, including 24 ES candles that we built up piece by piece.
- **Which one comes next?** The target that APEX's distance model ranks as easiest to reach. That is mostly the nearest one, between 0.25 and 6 ATR away. It can be on the other side of price.
- **There is no time limit.** An old target can stay as long as none of the four things above happen.

**STEADY, BALANCED, FAST or LOCK?** This is the "Operating Mode" setting.

- **STEADY** (default): another target must be much nearer for 12 bars in a row. The target stays through short moves and changes only when the other one stays much nearer.
- **BALANCED:** 2 bars in a row are enough. The target changes about twice as often.
- **FAST:** 1 bar is enough. The target follows price more closely, but changes more often.
- **LOCK:** a nearer target never takes over. The target stays until price reaches it, it no longer counts, or it is more than 6.6 ATR away. **Use this if a nearer target must never take over during a trade.**

It is a trade-off. A calmer target can sit farther away than the best one of the moment. So price may be less likely to reach it soon. No mode wins more trades. We tested BALANCED, STEADY and LOCK on real prices of the Nasdaq 100 and S&P 500:

| | BALANCED 5m | STEADY 5m | LOCK 5m | BALANCED 4h | STEADY 4h | LOCK 4h |
|---|---|---|---|---|---|---|
| Target changes per 100 candles | 14 | 7 | 5 | 18 | 9 | 7 |
| Targets reached before they were dropped, of 100 | 56 | 66 | 70 | 58 | 68 | 69 |
| Price touched the target within 60 candles, of 100 candles | 70 | 60 | 58 | 75 | 63 | 58 |
| Target first, with a stop just as far away, of 100 | 47 | 48 | 49 | 47 | 47 | 48 |

The third row is the price of a calmer target: it is often farther away. FAST was compared only on computer-made prices.

With STEADY on, PoT also shows only on those 5m charts: it said 59 of 100 and 60 were touched. On 1h it missed our limit on the S&P 500 (it said 62 and 66 were touched). BALANCED shows it on 1h, 1m and Bitcoin too.

With LOCK on, PoT shows only on 5m charts of the Nasdaq 100 and S&P 500. On 1h it missed our limit by a little (it said 57 of 100 and 60 were touched), so it is hidden there. On 5m it said 56 of 100 and 58 were touched.

**The bias table and trend do not change the target.** They are not used to pick it. The target can point up while the bias table says BEARISH. That is not an error.

## 5. What "reached" means

- **A line** is reached when price trades past it by at least one tick (the smallest price step). Touching it exactly is not enough.
- **A box** is reached when price trades into its near edge by one tick. Price does not have to fill the box.
- It counts even if price jumps over the level in a gap.
- APEX confirms it **when the candle closes**. So price can already be past the line while the label still shows the old target.
- The same level is not shown again after it was reached. A new level can still form near the same price.

"Reached" only means price got there. It does not mean that a trade would have made money. Price may have moved far the other way first.

## 6. The three looks

**Settings → Quick Setup → Look.** Only the look changes. The target is the same.

- **Neon** (default): the glowing line, the tag with PoT, the newest gap box and the session boxes.
- **APEX:** one thin line or box and one longer label. Nothing else, apart from the data panel while it is on.
- **Classic DOL look:** the older DOL style, described here.

To get the Classic look:

**Settings → Quick Setup → Look → "Classic DOL look"**

You then get:

- the glowing target zone in lime or red;
- a dashed line from price to the "Target:" label;
- the Timeframe / Bias table at the top right;
- the inverse fair value gap boxes (iFVG).

Only the look changes. The target is the same.

Good to know in this look:

- The label is shorter. It leaves out the distance and the notes about missing data, such as "event risk unknown".
- The colours are always lime and red. The **Side colours** setting does nothing here.
- The **Other-side target** extra is not drawn.
- With **Forward path** or **80% range cone** on, their small text can overlap the target label when both end near the same price. The levels are not affected.

The bias table shows **past structure** on three timeframes. It is not a forecast.

To go back, set **Look** to **Neon**.

## 7. Extras

Every extra below is off at the start, except the session boxes of the Neon look. Turn on only what you need. Most are in the **Show** group.

- **Other-side target:** the best target on the other side of price, drawn fainter. APEX look only.
- **Ghosts:** a faint outline where old targets ended: reached, replaced, too far away or removed. Good for checking (newest 12).
- **Session boxes** (on, Neon look only): turn them off here if the chart gets busy.
- **Session levels:** highs and lows of the last Asia, London and New York sessions. Charts up to 1 hour.
- **HTF levels:** previous day, week and month highs and lows.
- **Structure labels:** BOS and CHoCH marks.
- **Imbalance boxes** (APEX look only): fair value gaps, inverse gaps, and order blocks if you also turn them on under Liquidity Sources.
- **Bias table:** the three-row table, without the Classic look.
- **Liquidity map:** every level APEX is watching. It gets busy fast.
- **Forward path:** a flat grey line. It is a "no drift" scenario, not a forecast.
- **80% range cone:** a range built from this chart's own past moves. The name is its goal, not a promise. In our tests on past data it held about 77 to 79% of the time overall.
  - On 5-minute ES and NQ with 60 bars ahead, in volatile times, it held only about 73%.
  - On charts with short history it was sometimes only about 70%. The range has a dashed outline when APEX itself is less sure of it.

Two bigger views are under **Quick Setup → Display**:

- **Detailed:** adds the next targets on each side and an information table. The table also shows the date your chart history starts. ETA50 in that table is the number of bars at which the model gives even odds of a touch; it is not an arrival time.
- **Debug:** for checking the engine. Not for reading the market.

## 8. Alerts

APEX has 9 alert types. In the **Alerts** group of the settings:

| Alert | At the start |
|---|---|
| DOL target reached | **ON** |
| TP1 reached | **ON** |
| New DOL target | off |
| Liquidity sweep | off |
| Reclaim | off |
| Accepted beyond | off |
| Tier-A event ahead | off |
| Data quality warning | off |
| New iFVG | off |

"New DOL target" is off because it can fire often.

**You still have to create the alert in your charting app.** The switches alone send nothing. There are two ways:

- **One alert for everything that is ON.** Create an alert on APEX and choose the option for alert() calls (often named "Any alert() function call").
- **One alert for one type.** Create an alert on APEX and choose it by name, for example "APEX DOL target reached". This way ignores the ON/off switches.

What some of the names mean:

- **Liquidity sweep:** price traded past a level, then the candle closed back.
- **Reclaim:** price had closed past a level and has now closed back.
- **Accepted beyond:** three closes past a level.
- **Tier-A event ahead:** a big event from your own Event List is near. With an empty list it never fires.

Good to know:

- These alerts are checked when a candle closes, not in the middle of it.
- To avoid spam, APEX skips a repeat of the same alert within 10 bars and limits bursts. So now and then an event has no alert.
- If you change settings, delete the alert and make it again. Alerts usually keep the old settings.
- Every message says "not a trade signal". It means it.
- There is one special option under Advanced: **Provisional Sweep Tag and Alert** (off). It fires **before** the candle closes, so it can turn out wrong.

> **Status:** live alerts on fbcharts have not been tested with this version yet. <!-- P6: AC-16 -->

## 9. First settings

**Start with the defaults.** Change one thing at a time.

If you want to adjust, this is a simple starting point. It is a suggestion, not a tested "best setup".

| Your chart | Trading Style |
|---|---|
| 1m to 3m | Scalping |
| 5m to 30m | Day Trading (default) |
| 1h to 4h | Swing |

The style decides which levels APEX looks at. So a new style can show a different target.

Leave these alone at first:

- **Operating Mode:** STEADY
- **Horizon:** Auto
- **Liquidity Sources:** Auto
- Everything in **Advanced / Research**

Handy on a phone:

- **Theme → Text size:** Small, if the label covers too much.
- **Theme → Side colours:** Blue / Red, if green and red look alike to you. APEX look only.

**Trading futures?** On a continuous contract, use your app's back-adjustment setting if it has one. Without it, each contract change looks like a price jump, and old levels are prices of the old contract.

**About the Horizon:** it is how many bars ahead APEX looks. Auto means 60 bars, or 20 bars on 15m to 30m charts with Day Trading. It counts bars, not clock time. 60 bars on a 5m chart is about 5 hours of trading. If bars are missing, it takes longer.

## 10. Check it yourself with replay

Do not just trust it. If your app has bar replay, test it yourself:

1. Turn on **Show → Ghosts**.
2. Start replay about 60 bars back.
3. Step forward one candle at a time, up to the newest candle.
4. When the label shows "reached ✓", check the candle that just closed. Did price really trade past the line, or into the box?
5. Write down a few targets: the name, the price and the candle where each one ended.
6. Leave replay and reload the chart. Compare your notes with the ghosts. Only the newest 12 ghosts stay, so older notes cannot be compared.

What should happen: a target that ended on a closed candle still ends on the same candle after the reload.

If something differs, first check that the chart history starts on the same date in replay and after the reload. **Display → Detailed** shows that date. Chart history can change the target (see [section 11](#11-honest-limits)). If they do, take a screenshot and report it.

> **Status of our own tests (offline, on past data):**
>
> - **These tests ran on the build before the market data panel, the Neon look and PoT.** The full test plan did not pass in every point; see [RESULTS_SUMMARY.md](APEX_TESTS/phase6/RESULTS_SUMMARY.md).
> - **Finished candles did not change.** We ran the script on Bitcoin, NQ, ES and Gold charts and loaded each chart again later with newer candles. On ES 1h we also played 24 candles in piece by piece. The past stayed the same in every one of these tests.
> - **A chart that starts later can show another target for a while.** This is the chart history limit from section 11. The side was the same on more than 99% of the bars, and the last 1,000 bars were identical in every pair we compared.
> - **Not everything could be tested.** Some details of the alerts, the tooltips and the higher-timeframe data were not covered. Nothing here was tested in replay on fbcharts or TradingView. <!-- P6: AC-16 --> That is why the replay check above is worth doing.

## 11. Honest limits

**No indicator is always right.** This one is not either.

**A target is a likely draw.** It is not a promise. Price can turn around before it, or never get there.

**It is not a trade signal.** APEX gives no entry, no stop and no position size. Those are your decisions. Only risk money you can afford to lose.

**It is not a direction call.** The target is mostly the *nearer* level. In one of our tests on previous-day highs and lows, the day's close moved toward the nearer one only about half the time.

**Chart history can change the target.**

- APEX only knows levels that formed on the bars your chart has loaded. Previous-period and higher-timeframe levels can come from further back.
- How many bars you get depends on your app and your plan. The first bar can also move as time passes.
- So two people, or the same chart on another day, can see different targets.
- Only compare charts that start on the same date. **Display → Detailed** shows it.
- The Draw Score can also differ for up to 500 bars when one chart knows an older level.
- The 80% range is learned from this chart's own history too, so it can differ as well.

**Missing data clears old levels.** Sometimes a chart misses more than 4 hours that it should have, for example after a data problem or a full-day holiday. APEX cannot know if price took a level in that time. So it drops the old levels and starts with fresh ones. The target can change or be missing for a while. On CFDs, commodities, forex, stocks outside New York and futures outside CME, CBOT, COMEX and NYMEX, normal nights and weekends do not count as missing. Leave **Session Template** on Auto for that.

**It needs some bars first.** On a new symbol with little history, the Draw Score and other numbers are missing at first.

**The target comes from price levels only.** The order flow, VIX, dollar, yield and news rows are for you to read; they never pick the target. APEX sees no order book, no real buyer/seller record of the futures exchange and no open interest.

**It knows only the 2027 dates of the jobs report, CPI and the Fed** (in the panel). You can also type events into the **Event List** setting, one per line, in New York time. Example: `2027-01-27 14:00 A-FOMC`. **Results of the biggest tech companies are not in the script,** and they can move Nasdaq hard after the close. Look up the date and add it yourself, for example `2027-01-28 16:00 A` (the date is only an example). With the "tier-A event ahead" alert on, you get a warning before it. On a daily chart, an event on the first morning after a market holiday can come without a warning. If the list is empty, the APEX look and the Detailed view say "event risk unknown". An event never blocks or changes the target.

**It is not AI.** No machine-learning model; one on-chart calibration estimator (named OE50 in the code). In plain words: it compares its own past estimates on your chart with what happened, and corrects them. That affects only the chance line, not which target you see.

The full technical list is in [APEX_DATA_LIMITATIONS.md](APEX_DATA_LIMITATIONS.md).

## 12. Messages you may see

| Message | What it means |
|---|---|
| DOL: no target within 6 ATR | Nothing fits right now. Wait. |
| non-standard chart: DOL off | Switch to normal candles or bars. |
| warming … | Not enough bars yet for all numbers. |
| volatility slots … sessions | APEX needs more trading days on this chart. The target still works. |
| DS — (rank warms up) | The Draw Score is not ready yet. |
| event risk unknown | Your Event List is empty or old. The target still works. |
| volume unavailable | This symbol has no usable volume. The target still works. |
| no new candle: market closed or data late | The market is closed, or no fresh price came in. If the market is open, check your data feed. |
| ⚠ chart TF above the execution TF | Turn "Auto-Fit to Chart Timeframe" back on. |
| ⚠ Horizon … applies only with … Custom | This chart uses 20 bars instead. Set Horizon to Auto to clear it. |

## 13. Short names

| Name | Meaning |
|---|---|
| BSL / SSL | A swing high / swing low where stops may sit. In alerts: BSL = the level is above price, SSL = below, for every kind of level, gaps too |
| HTF BSL, STF SSL … | The same, from a higher timeframe |
| PDH / PDL | Previous day high / low |
| PWH / PWL | Previous week high / low |
| PMH / PML | Previous month high / low (used only with the Swing style at the start) |
| ASIA, LDN, NY AM, NY PM + H / L | High / low of that session |
| RANGE H / L | Top / bottom of a tight range |
| SESS H / L | High / low of your own custom session (off at the start) |
| BULL FVG / BEAR FVG | Fair value gap (a three-candle price gap). "HTF" in front: from a higher timeframe |
| BULL OB / BEAR OB | Order block (off at the start) |
| BULL BRK / BEAR BRK | Breaker block (off at the start) |
| OR15 / OR30 + H / L | Opening range high / low (off at the start) |

What changed since DOL Engine v2? See the [changelog](CHANGELOG.md).
