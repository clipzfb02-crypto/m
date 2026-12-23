# APEX ∞ · Repaint audit

Build `3d5718de…`, Phase 6, 2026-12-23. All tests are offline (PineTS 0.13.1). **Nothing here was seen on TradingView or fbcharts.** Rules: VALIDATION_PLAN §3.2. Short table of all results: [RESULTS_SUMMARY.md](APEX_TESTS/phase6/RESULTS_SUMMARY.md).

**Verdict.** No finished candle changed in any test that compares the same chart at two moments. The audit as a whole did **not** pass: two parts could not be tested in full, and a chart that starts later can show another target for a while. So APEX makes no "non-repainting" claim.

## Tests

| Test | What it does | Result |
|---|---|---|
| VP-0c, VP-0d | planted repaint faults must be caught | PASS: 12 of 12 on each of 4 charts; one planted fault that the live test cannot see is recorded as its limit |
| VP-R1 | cut the chart at 6 points of the last 500 bars and compare the past: NQ 1h, ES 5m, GC 1h, BTC 1h | PASS: 0 differences, alerts included. Higher-timeframe reads checked with a planted leak |
| VP-R2 | the same with default settings | PASS on all 4 charts |
| VP-R4 | play 24 ES 1h candles in piece by piece, with made ticks and with real 5m pieces | PASS: 0 confirmed values differ |
| VP-R5 | static rules for repaint risks | PASS: 0 hits |
| Stress C6, C7 | cuts and live play on made-up and real stress charts | PASS: 51 and 2 cases per build |
| VP-R3 | the same chart from a later first bar | **FAIL**, see below |
| VP-R6 | events and alerts sit on the right bar | **NOT RUN in full**: some alert classes are not exported by the test build |
| VP-R7 | higher-timeframe values against an independent build | 17,474 checks PASS, 0 FAIL, but **incomplete**: some cases never came up on NQ, ES and GC |

## The start-point effect

APEX knows only the levels that formed on the loaded bars. A chart that starts later lacks some older levels, so its target can differ until those levels no longer matter.

- 16 pairs (BTC 1h, ES 5m, NQ 1h; both builds): the side is the same on 99.3-99.9% of bars, and on all of the last 1,000 bars. Most differences are early, but a few come late: on the long BTC chart one came about 57,700 bars after the later start.
- Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, or a full level list. Some single bars were not traced one by one (FAILURES.md).
- This is not a finished candle changing on one chart. But it does mean that a reload can differ when the platform moves the first bar.

## By design inside the open candle

The optional "Provisional Sweep Tag and Alert" (off at the start) works before the close and can turn out wrong. The target, its label and all other alerts are decided on closed candles.

## Still open

Bar replay and one live alert on the real platform (VALIDATION_PLAN §6.3). USER_GUIDE section 10 shows how.
