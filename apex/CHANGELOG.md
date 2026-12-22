# APEX changelog

What changed from **DOL Engine v2** to **APEX**, in plain words.

How to use it: see the [user guide](USER_GUIDE.md).

<!-- Editors: the notes "P6: AC-x" mark text that waits for a Phase 6 test result. Do not strengthen the sentence next to a note until that result is in. -->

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
- **Forward path and 80% range cone.** Both off. The path is a flat scenario line, not a forecast. The cone's test results are not reported yet. <!-- P6: AC-12 --><!-- P6: AC-13 -->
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
- **The percent.** v2 showed a touch percentage all the time, and it moved inside the open candle. APEX shows a chance line only after its own check on your chart passes. Some charts may never show it. Results of the full test are not reported yet. <!-- P6: AC-11 -->
- **Draw Score.** It now compares the target with recent targets, mostly by nearness. It is not a chance and not a quality grade. <!-- P6: AC-15 -->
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

- **Past targets that changed after a reload.** v2 worked only on a limited number of recent bars ("Calculation Depth"). When that window moved, old targets could change. APEX works through every loaded bar, and that setting is gone. The full test is still to come. <!-- P6: AC-4 --><!-- P6: AC-5 --><!-- P6: AC-7 -->
- **A percent that decided what you see.** In v2, if you set a minimum percentage, a number from the open candle decided if the target was shown. That filter is gone. APEX is built to decide the target on closed candles only. <!-- P6: AC-4 -->

### Still the same

- The idea: find the liquidity price may be drawn to, and show one target.
- The main levels: swing highs and lows, equal highs and lows, previous day and week, sessions, and fair value gaps.
- Chart history still matters. A chart with more history can show another target. See [Honest limits](USER_GUIDE.md#11-honest-limits).
- The old v2 file is unchanged and still there: `indicators/dol_engine.pine`.

### Not checked yet

- This final version has not yet been confirmed to load on fbcharts. An earlier test build loaded there with no errors. <!-- P6: AC-16 -->
- Bar replay and live alerts on the real platform have not been checked. <!-- P6: AC-16 -->
- The final validation (Phase 6) is not finished. Until then this file makes no claims about results.

For developers: the line-by-line list of v2 parts is in [DOL_V2_MIGRATION.md](APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/DOL_V2_MIGRATION.md). It was written before BUY/SELL was dropped, so its trade parts were never shipped.

---

## DOL Engine v2 · October to November 2026

The starting point for APEX: one DOL target with a score, a bias table, iFVG boxes and a live touch percentage. The last version includes a large round of bug fixes.
