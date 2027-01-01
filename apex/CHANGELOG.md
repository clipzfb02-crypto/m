# APEX changelog

What changed from **DOL Engine v2** to **APEX**, in plain words.

How to use it: see the [user guide](USER_GUIDE.md).

<!-- Editors: the notes "P6: AC-16" mark text that waits for a check on the real platform. Do not strengthen the sentence next to a note until that result is in. -->

---

## TP1, a nearer first target · 1 January 2027

- **New: TP1**, a dotted line on the way to the DOL target. It is nearly always the halfway price. It is set once and does not move until the target changes. When price trades through it, it turns grey with a ✓.
- **It is reached more often:** 72 of 100 against 58 for the same DOL targets on 5m, and 69 against 55 on 4h.
- **It does not win more money.** TP1 is hit more often because it is nearer, and for the same reason it pays less. In our tests no mix of TP1 and DOL made money beyond what luck explains, even before costs.
- **New alert: TP1 reached** (on). No target means no TP1, and there is none when the target is very near (under 1 ATR).
- **Your chart's own count** is in the target's tooltip: how many targets ended, how many were reached, and the same for TP1.
- The DOL target itself did not change.

## STEADY targets · 31 December 2026

- **New default: Operating Mode = STEADY.** The target changes only when another one stays much nearer for 12 candles in a row (before: 2). On 5m it changes about 7 times per 100 candles instead of 14, and 66 of 100 targets are reached before they are dropped instead of 56. The old way is still there as BALANCED.
- **What it costs:** a target that stays is often farther away, so price touches it a bit later. It does not win more trades: with a stop just as far away, 48 of 100 targets came first (before: 47).
- **PoT shows only on 5m** (Nasdaq 100 and S&P 500) with STEADY on: it said 59 of 100 and 60 were touched. On 1h it missed our limit on the S&P 500 (it said 62 and 66 were touched), so it is hidden there. BALANCED still shows it on 1h.

## Fixes, LOCK mode and PoT on 1h · 31 December 2026

- **New setting: Operating Mode = LOCK.** A nearer target never takes over, so the target changes far less during a trade: 5 times per 100 candles instead of 14 on 5m. Its targets are often farther away, so price touches them later or less often. It does not win more. No longer hold passed our test for a new default.
- With LOCK on, PoT shows only on 5m charts of the Nasdaq 100 and S&P 500. On 1h it missed our limit by a little (it said 57 of 100 and 60 were touched), so it is hidden there. On 5m it said 56 of 100 and 58 were touched.
- **PoT on 1h** for NQ, ES, NAS100 and US500. On 4h it failed our check, so it is not shown there.
- **Levels survive normal nights and weekends** on CFDs and on stocks outside New York. Before, each weekend cleared them. On a 4h NAS100 CFD test chart the target now shows on 1,169 of 1,200 candles, before on 893.
- **The "new target" alert sends the price of the target on your chart.** Before, it sent the best level of each side, which can be another level.
- **Clearer words:** "no new candle: market closed or data late" replaces "feed delayed"; the chart's own chance line is now "Est(60)", so it is not mixed up with PoT.
- **Smaller fixes:** dates carry the year, dates in alerts are trading dates (UTC days for crypto), the order-flow hour restarts after a break, the news countdown and some tooltips.
- **More data tested, nothing added.** 80 more signals: real buy and sell volume and order book of index perpetuals, futures positions, put/call volume and 28 other series. None of them told where price goes next.
- **NQ and ES futures targets are the same as before** in BALANCED and FAST.

---

## APEX with market data and the Neon look · 23 December 2026

The target itself is unchanged: on 9 comparison runs (NQ and ES 5m, NQ, Bitcoin and gold 1h, NQ daily) every plot and alert is the same as before.

- **New default look: Neon.** Made after the user's picture: a glowing target line in a dashed zone, a dashed line from price to the target, a short tag, the newest inversion gap box and shaded session boxes. APEX and Classic are still there under **Look**.
- **PoT on the tag, with its calculation.** The chance that price touches the target within 60 candles, from the distance, the time of day and the volatility. Checked on past data: on 5m prices of the Nasdaq 100 and S&P 500 index (CFD prices, not the futures) in 2012, 2014, 2016, 2018, 2020 and 2022, years that were not used to make it (811,981 candles), it said 70 of 100 on average and 69 were touched. It is not a win rate.
- **Market data panel.** Order flow (an estimate), VIX, dollar, US 10-year yield and the next big US news. It never changes the target.
- **No profit claim.** Order flow, options and macro data were tested as filters (more than 700 variants). Two passed on training data and both failed on new data. Results: `validation/market_data_edge/README.md`.
- **Removed:** the unused "reference symbol" inputs.
- **Known limit:** on fbcharts / dmcharts the dollar and yield rows do not load on a 5m chart.

---

## APEX (release candidate) · December 2026

### In short

- **One target, less clutter.** The chart shows the DOL target and its label. Every extra is off until you turn it on.
- **A calmer target.** It is held until it is reached, replaced by a much nearer one, too far away or gone.
- **You see why it changed.** The label tells you what happened to the last target.
- **DOL only.** No BUY/SELL and no order flow, as the user asked.
- **No numbers dressed up as chances.** The Draw Score says on the chart that it is not a chance.

### Removed on the user's request

- **BUY/SELL.** Signals and markers were planned for APEX. They were dropped before they were built, together with the stop, risk-to-reward and trade-record parts. The invalidation line and R:R of v2 are gone too.
- **Order flow.** No order-flow feature was added. The v2 setting group "Order Flow · Draw Direction" is gone as well. It was only an estimate made from candles.
- **Extras on the default chart.** The default is "DOL only". The bias table and the iFVG boxes were on in v2. Now they are off.
- **The new-target alert as a default.** It still exists, but it is off at the start.

### New

- **The hold rule.** v2 switched targets when another score got a few points ahead. APEX keeps the target on screen until something clear happens. See [When the target changes](USER_GUIDE.md#4-when-the-target-changes).
- **The "previous" line.** For 3 bars after a change, the label says if the last target was reached or why it was dropped.
- **Look → Classic DOL look.** One setting brings back the glowing zone, the "Target:" label, the bias table and the iFVG boxes.
- **BALANCED and FAST.** BALANCED holds the target longer. FAST follows price more closely.
- **More level types.** Previous month high and low (used only with the Swing style at the start), the New York afternoon session and tight-range edges. There is also an opening range, off at the start.
- **Detailed view.** The next targets on each side and an information table.
- **Forward path and 80% range cone.** Both off. The path is a flat scenario line, not a forecast. In our tests on past data the cone held about 77 to 79% of the time overall, and about 73% on 5-minute ES and NQ in volatile times.
- **More layers you can turn on:** the other-side target, session levels, higher-timeframe levels and structure labels.
- **Event list.** You can type in news times yourself. It never changes the target.
- **More alert types.** Sweep, reclaim, accepted beyond, event ahead and data warning. All off at the start.
- **Colour choices.** Blue / Red for people who mix up red and green, and swapped up/down colours for East Asian charts.
- **Clear notes on the label**, for example when the chart type does not fit, when data is missing or when there is no target.

### Changed

- **How the target is picked.** v2 added up a score from five parts. In our research those extra parts did not reliably help to tell which level price reaches. APEX uses distance and volatility only.
- **Trend and bias do not pick the target.** They are shown as information only.
- **Distance.** A new target must be between 0.25 and 6 ATR away. In v2 the default limit was 10 ATR.
- **"Reached" has one rule.** Price must trade past a line, or into a box, by at least one tick. In v2 an exact touch was enough for a box.
- **The reached alert waits for the candle to close.** In v2 it could fire in the middle of a candle.
- **Fewer repeated alerts.** The same alert is not repeated within 10 bars, and bursts are limited.
- **The percent.** v2 showed a touch percentage all the time, and it moved inside the open candle. APEX shows a chance line only after its own check on your chart passes. Some charts may never show it. In a simulation with estimates that were wrong on purpose, the check let the line appear in about 1% of the runs at worst.
- **Draw Score.** It now compares the target with recent targets, mostly by nearness. It is not a chance and not a quality grade. In our tests, higher scores were reached more often, about as often as nearness alone explains.
- **Sessions use their own local time.** Tokyo, London and New York each follow their own clock and clock changes.
- **Order blocks and breaker blocks** are now off at the start. In v2 they were on.
- **Old targets (ghosts)** now show every ending. v2 left out targets that were replaced by another one.
- **Fewer settings:** 68 instead of 105.

### Also removed

These v2 parts are gone because our research found no reliable help for picking the target, or because they made the chart crowded:

- the score weights and the "minimum score" filter;
- killzone boosts;
- the volume-profile zones and "path cost";
- the accuracy panel with its hit rates, and the self-adjusting score behind it;
- reach bands and the separate higher-timeframe objective;
- the Terminal display;
- the Neon, Matrix, Ice and Mono themes (custom side colours stay);
- the "draw direction flipped" alert.

### Fixed

- **Past targets that changed after a reload.** v2 worked only on a limited number of recent bars ("Calculation Depth"). When that window moved, old targets could change. APEX works through every loaded bar, and that setting is gone. In our offline tests, finished candles did not change when newer candles were added or the chart was loaded again. A chart that starts on a later date can still show another target for a while.
- **A percent that decided what you see.** In v2, if you set a minimum percentage, a number from the open candle decided if the target was shown. That filter is gone. APEX decides the target on closed candles only.

### Still the same

- The idea: find the liquidity price may be drawn to, and show one target.
- The main levels: swing highs and lows, equal highs and lows, previous day and week, sessions, and fair value gaps.
- Chart history still matters. A chart with more history can show another target. See [Honest limits](USER_GUIDE.md#11-honest-limits).
- The old v2 file is unchanged and still there: `indicators/dol_engine.pine`.

### Not checked yet

- This final version has not yet been confirmed to load on fbcharts. An earlier test build loaded there with no errors. <!-- P6: AC-16 -->
- Bar replay and live alerts on the real platform have not been checked. <!-- P6: AC-16 -->
- Some details of the alerts, the tooltips and the higher-timeframe data could not be tested offline. The full list is in [RESULTS_SUMMARY.md](APEX_TESTS/phase6/RESULTS_SUMMARY.md).

For developers: the line-by-line list of v2 parts is in [DOL_V2_MIGRATION.md](APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/DOL_V2_MIGRATION.md). It was written before BUY/SELL was dropped, so its trade parts were never shipped.

---

## DOL Engine v2 · October to November 2026

The starting point for APEX: one DOL target with a score, a bias table, iFVG boxes and a live touch percentage. The last version includes a large round of bug fixes.
