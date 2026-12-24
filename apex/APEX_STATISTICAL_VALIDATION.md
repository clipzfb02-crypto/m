# APEX ∞ · Statistical validation

Build `3d5718de…`, Phase 6, 2026-12-23. The statistics come from the independent Python build (SUT-R) on 43 runs: ES, NQ, YM, RTY, GC, CL on 1h and 5m, a 3-year NQ file and BTC 1h. **The same data were available when APEX was designed, so nothing here is a test on unseen data.** Methods: VALIDATION_PLAN §3 and §5 (Wilson intervals on effective sample sizes, block bootstrap).

| Question | Test | Result |
|---|---|---|
| Is a higher Draw Score reached more often? | VP-D1 | PASS on every run judged (rank correlation 0.855 to 1.000). Pooled: lowest tenth 37%, highest tenth 91% |
| Is that more than nearness? | VP-D1, random levels at the same distances | **No.** Pooled difference -0.2 points (95% interval -0.6 to +0.1) |
| Are the raw reach estimates about right? | VP-D2, 1.08 million estimates | mean 46.3%, seen 47.9%; calibration slope 0.87 (1 is ideal): a little too extreme |
| Does the learning step help? | VP-D3 | yes, very little: log loss 0.5739 to 0.5717 |
| Does the chance line's own gate let bad estimates through? | P6-P1, simulation | PASS: at worst 1.0% (0.5% to 1.8%), limit 2% |
| Does the 80% range hold between its anchors? | P6-F1 | PASS: 79.3-79.4% at 20, 60 and 120 bars |
| Does the 80% range hold in every volatility third? | VP-D4 | **FAIL** in 2 cells: ES 5m 72.8%, NQ 5m 72.7% (60 bars, highest third). Pooled groups 77.2-79.2% |

**What this supports.** The Draw Score ranks nearness, and nearness does predict reach. The range is about right on average and too narrow on fast ES and NQ 5m charts.

**What it does not support.** Any edge over random levels at the same distance, any direction call, any win rate. APEX claims none.

**Not run.** The ablation of forecast parts (§3.7), and every trade statistic (out of scope since BUY/SELL was removed, DEV-56).

**Trust in the two builds.** The statistics count only as far as both builds agree. 34 of 471 comparison pairs fail, none in a target, level or alert, so AC-3 stays FAIL and is disclosed ([RESULTS_SUMMARY.md](APEX_TESTS/phase6/RESULTS_SUMMARY.md)).
