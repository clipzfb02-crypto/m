# Red-team tests 1 to 60

Run `shards-3d5718de30d6-d667fd74-full`, build sha256 `3d5718de30d63adc8c2f60c1c791d1a7a207db53ee0e8b45e25f5730293a0252`, started 2026-12-23T18:20:37Z.
SUT-P is the shipped Pine file under PineTS. SUT-R is the Python twin. Only PASS is a pass; INCOMPLETE and NOT RUN are not.

| SUT | PASS | FAIL | INCOMPLETE | NOT RUN |
|---|---|---|---|---|
| SUT-P | 6 | 15 | 33 | 6 |
| SUT-R | 1 | 14 | 32 | 13 |

| # | Test | Scenarios | SUT-P | SUT-R | What is not passed |
|---|---|---|---|---|---|
| 1 | Low-volume market | S13, S14, S18 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-VOLINV PARTIAL; external: D7 thin roots (dataset run, not a stress scenario); SUT-R: X-VOLINV PARTIAL; external: D7 thin roots (dataset run, not a stress scenario) |
| 2 | Missing volume | S15, S16, S17 | **PASS** | **FAIL** | SUT-R: X-VOLINV FAIL |
| 3 | Sudden volume spike | S18 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-VOLINV PARTIAL; SUT-R: X-VOLINV PARTIAL |
| 4 | Extremely low ATR | S01, S02, S14, S36 | **FAIL** | **FAIL** | SUT-P: C4d FAIL; X-MERGE PARTIAL; SUT-R: C4d FAIL; X-BAND NOT RUN; X-MERGE NOT RUN |
| 5 | Extremely high ATR | S03, S04 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-PATH PARTIAL; SUT-R: X-PATH NOT RUN |
| 6 | Large gap | S05 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-GAP NOT RUN; X-EVT NOT RUN; external: D1 weekend gaps (dataset run); SUT-R: X-GAP NOT RUN; X-EVT NOT RUN; external: D1 weekend gaps (dataset run) |
| 7 | Futures rollover | S23, S24, S25, S26 | **FAIL** | **FAIL** | SUT-P: C5 FAIL; X-GAP NOT RUN; external: D1 roll days (dataset run); SUT-R: C5 FAIL; X-GAP NOT RUN; X-BAND NOT RUN; external: D1 roll days (dataset run) |
| 8 | Unusual tick size | S33, S34, S35, S36, S25 | **FAIL** | **INCOMPLETE** | SUT-P: X-SCALE FAIL; X-MERGE PARTIAL; external: D7 (0.00001 to 1.0 ticks; dataset run); SUT-R: X-SCALE NOT RUN; X-MERGE NOT RUN; external: D7 (0.00001 to 1.0 ticks; dataset run) |
| 9 | Overnight session | S27, S28, S29 | **FAIL** | **INCOMPLETE** | SUT-P: X-DST FAIL; external: VP-D7; SUT-R: X-DST NOT RUN; external: VP-D7 |
| 10 | Daylight-saving transition | S30, S31, S32 | **FAIL** | **INCOMPLETE** | SUT-P: X-DST FAIL; SUT-R: X-DST NOT RUN |
| 11 | Exchange holiday | S13 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-GAP NOT RUN; external: post-holiday PDH/PDL offline parity: NOT RUN (H-S4-2; ARCH R-55), never counted as passed; SUT-R: X-GAP NOT RUN; external: post-holiday PDH/PDL offline parity: NOT RUN (H-S4-2; ARCH R-55), never counted as passed |
| 12 | Different asset class | S28, S29, S37, S38 | **FAIL** | **FAIL** | SUT-P: X-PAR FAIL; external: D4, D6, D7 (dataset runs), E12 symbol-info fixtures r10c_sym_stock_cl.json, r10c_sym_eurex.json; SUT-R: X-PAR FAIL; external: D4, D6, D7 (dataset runs), E12 symbol-info fixtures r10c_sym_stock_cl.json, r10c_sym_eurex.json |
| 13 | No clear swing structure | S08 | **PASS** | **INCOMPLETE** | SUT-R: X-WHY NOT RUN |
| 14 | Repeated equal highs | S42 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-MERGE PARTIAL; SUT-R: X-MERGE NOT RUN |
| 15 | Repeated equal lows | S42 | **INCOMPLETE** | **NOT RUN** | SUT-P: X-MERGE PARTIAL; SUT-R: X-MERGE NOT RUN |
| 16 | Repeated pivot changes | S42, S08 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-EVT NOT RUN; external: VP-R5 (APX6); SUT-R: X-EVT NOT RUN; external: VP-R5 (APX6) |
| 17 | Fake breakout | S06 | **NOT RUN** | **NOT RUN** | SUT-P: X-LIFE NOT RUN; X-EVT NOT RUN; SUT-R: X-LIFE NOT RUN; X-EVT NOT RUN |
| 18 | Genuine breakout | S06, S43 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-LIFE NOT RUN; SUT-R: X-LIFE NOT RUN |
| 19 | Wick-only penetration | S06 | **NOT RUN** | **NOT RUN** | SUT-P: X-LIFE NOT RUN; SUT-R: X-LIFE NOT RUN |
| 20 | Close beyond structure | S06, S43 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-LIFE NOT RUN; SUT-R: X-LIFE NOT RUN |
| 21 | Multiple overlapping ranges | S44 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-CAPS PARTIAL; X-MERGE PARTIAL; SUT-R: X-CAPS PARTIAL; X-MERGE NOT RUN |
| 22 | Contradictory HTF structure | S12 | **FAIL** | **FAIL** | SUT-P: X-PAR FAIL; X-HTFQ NOT RUN; SUT-R: X-PAR FAIL; X-HTFQ NOT RUN |
| 23 | Pool formation | S42, S43, S49 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-LIFE NOT RUN; X-ARRIVE NOT RUN; SUT-R: X-LIFE NOT RUN; X-ARRIVE NOT RUN |
| 24 | Repeated pool interaction | S43b, S06, S11 | **NOT RUN** | **NOT RUN** | SUT-P: X-EVT NOT RUN; X-LIFE NOT RUN; SUT-R: X-EVT NOT RUN; X-LIFE NOT RUN |
| 25 | Sweep | S43b, S48b, S06, S11 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-EVT NOT RUN; C7b PARTIAL; X-ALERT@V-ALERTS PARTIAL; SUT-R: X-EVT NOT RUN; C7b PARTIAL; X-ALERT@V-ALERTS NOT RUN |
| 26 | Sweep and reclaim | S11 | **NOT RUN** | **NOT RUN** | SUT-P: X-LIFE NOT RUN; SUT-R: X-LIFE NOT RUN |
| 27 | Acceptance beyond pool | S43b, S06 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-LIFE NOT RUN; SUT-R: X-LIFE NOT RUN |
| 28 | Partial mitigation | S49 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-LIFE NOT RUN; SUT-R: X-LIFE NOT RUN |
| 29 | Full mitigation | S49 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-LIFE NOT RUN; SUT-R: X-LIFE NOT RUN |
| 30 | Expiration | S49 | **INCOMPLETE** | **NOT RUN** | SUT-P: X-EVT NOT RUN; SUT-R: X-WHY NOT RUN; X-EVT NOT RUN |
| 31 | Multiple competing targets | S44 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-DOL PARTIAL; X-HOLD PARTIAL; SUT-R: X-WHY NOT RUN; X-DOL NOT RUN; X-HOLD NOT RUN |
| 32 | Cluster duplication | S42, S44 | **INCOMPLETE** | **NOT RUN** | SUT-P: X-MERGE PARTIAL; SUT-R: X-MERGE NOT RUN |
| 33 | Target disappearing incorrectly | S49, S44, S05 | **PASS** | **INCOMPLETE** | SUT-R: X-WHY NOT RUN |
| 34 | Strong trend | S09, S10, S50 | **FAIL** | **FAIL** | SUT-P: C5 FAIL; X-PATH PARTIAL; SUT-R: C5 FAIL; X-PATH NOT RUN |
| 35 | Sideways market | S08 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-DOL PARTIAL; X-ALERT PARTIAL; SUT-R: X-DOL NOT RUN; X-HOLD NOT RUN; X-ALERT NOT RUN |
| 36 | Reversal | S11 | **FAIL** | **FAIL** | SUT-P: X-DOL PARTIAL; X-HOLD PARTIAL; X-PAR FAIL; SUT-R: X-WHY NOT RUN; X-DOL NOT RUN; X-HOLD NOT RUN; X-PAR FAIL |
| 37 | Trend exhaustion | S50 | **PASS** | **INCOMPLETE** | SUT-R: X-WHY NOT RUN |
| 38 | Conflicting features | S12 | **FAIL** | **FAIL** | SUT-P: X-PAR FAIL; VP-H3 PARTIAL; SUT-R: X-PAR FAIL; VP-H3 NOT RUN |
| 39 | Missing feature | S17, S19, S20, S21 | **INCOMPLETE** | **FAIL** | SUT-P: X-WARM PARTIAL; external: empty event list run (V-EVENTS / default empty list): disclosure read by hand; SUT-R: X-WARM NOT RUN; X-VOLINV FAIL; VP-H2 PARTIAL; external: empty event list run (V-EVENTS / default empty list): disclosure read by hand |
| 40 | Threshold boundary | S48b | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-LIFE NOT RUN; external: constructed SUT-R/SUT-P unit cases; SUT-R: X-LIFE NOT RUN; external: constructed SUT-R/SUT-P unit cases |
| 41 | Duplicate alert | S43b, S42, S44, S06, S11 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-ALERT@V-ALERTS PARTIAL; X-ALERT PARTIAL; X-DOL@V-ALERTS PARTIAL; SUT-R: X-ALERT@V-ALERTS NOT RUN; X-ALERT NOT RUN; X-DOL@V-ALERTS NOT RUN |
| 42 | Target lifecycle | S11, S50 | **INCOMPLETE** | **NOT RUN** | SUT-P: X-LIFE NOT RUN; X-DOL PARTIAL; SUT-R: X-WHY NOT RUN; X-LIFE NOT RUN; X-DOL NOT RUN |
| 43 | Challenger timing | S48, S11, S44 | **FAIL** | **FAIL** | SUT-P: X-PAR FAIL; SUT-R: X-CHAL NOT RUN; X-CHAL@V-FAST NOT RUN; X-PAR FAIL |
| 44 | Flat market | S02 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-PATH PARTIAL; SUT-R: X-PATH NOT RUN |
| 45 | Strong trend | S09, S50 | **FAIL** | **FAIL** | SUT-P: X-PATH PARTIAL; C5 FAIL; external: VP-D4 wording; SUT-R: X-PATH NOT RUN; C5 FAIL; external: VP-D4 wording |
| 46 | Sudden reversal | S06, S11 | **INCOMPLETE** | **NOT RUN** | SUT-P: X-PATH PARTIAL; SUT-R: X-PATH NOT RUN |
| 47 | Target reached early | S09, S10, S50 | **INCOMPLETE** | **NOT RUN** | SUT-P: X-DOL PARTIAL; X-HOLD PARTIAL; X-ALERT PARTIAL; SUT-R: X-DOL NOT RUN; X-HOLD NOT RUN; X-ALERT NOT RUN |
| 48 | Target never reached | S02, S50 | **INCOMPLETE** | **NOT RUN** | SUT-P: X-DOL PARTIAL; X-HOLD PARTIAL; SUT-R: X-DOL NOT RUN; X-HOLD NOT RUN; X-WHY NOT RUN |
| 49 | Volatility shock | S03 | **PASS** | **PASS** |  |
| 50 | Long forecast horizon | S02, S03, S09, S11, S50, S45 | **FAIL** | **FAIL** | SUT-P: X-PATH@V-H120 PARTIAL; X-CAPS@V-H120 PARTIAL; C5@V-H120 FAIL; SUT-R: X-PATH@V-H120 NOT RUN; X-CAPS@V-H120 PARTIAL; C5@V-H120 FAIL |
| 51 | Short forecast horizon | S02, S03, S09, S11, S50, S45, S41 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-CAPS@V-H20 PARTIAL; X-CAPS@V-H5 PARTIAL; SUT-R: X-CAPS@V-H20 PARTIAL; X-CAPS@V-H5 PARTIAL |
| 52 | Conflicting target ranking | S44 | **PASS** | **INCOMPLETE** | SUT-R: X-WHY NOT RUN |
| 53 | Maximum drawing objects | S45, S46 | **FAIL** | **FAIL** | SUT-P: C5@V-MAXOBJ FAIL; X-CAPS@V-MAXOBJ PARTIAL; external: OT T10, on-screen rendering NOT RUN (no TradingView); SUT-R: C5@V-MAXOBJ FAIL; X-CAPS@V-MAXOBJ PARTIAL; external: OT T10, on-screen rendering NOT RUN (no TradingView) |
| 54 | Maximum practical historical window | S45 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-CAPS PARTIAL; external: D3 in SUT-R, P6-R1 user Profiler (TradingView plan depth and time limit NOT RUN); SUT-R: X-CAPS PARTIAL; external: D3 in SUT-R, P6-R1 user Profiler (TradingView plan depth and time limit NOT RUN) |
| 55 | Insufficient warm-up data | S19, S20, S21 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-WARM PARTIAL; external: VP-D10, --bars 300 run; SUT-R: X-WARM NOT RUN; external: VP-D10, --bars 300 run |
| 56 | Realtime updates | S47, S48 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: external: VP-R4, VP-R5 (commit-vs-reload constructs), OT T7, S48b once generator 1.2.0 exists; SUT-R: external: VP-R4, VP-R5 (commit-vs-reload constructs), OT T7, S48b once generator 1.2.0 exists |
| 57 | Bar Replay | - | **NOT RUN** | **NOT RUN** | SUT-P: NOT RUN by design: Bar Replay exists only inside TradingView. User checklist: Bar Replay Forward over 200 bars vs a fresh load. The offline proxy (VP-R1 prefix + S47 replay) is reported by its own tools, never as this test's PASS; SUT-R: NOT RUN by design: Bar Replay exists only inside TradingView. User checklist: Bar Replay Forward over 200 bars vs a fresh load. The offline proxy (VP-R1... |
| 58 | Symbol change | S33, S34, S35, S36, S37, S38 | **FAIL** | **FAIL** | SUT-P: X-PAR FAIL; external: D6, D7 presets (dataset runs); SUT-R: X-PAR FAIL; external: D6, D7 presets (dataset runs) |
| 59 | Timeframe change | S41, S40, S39 | **INCOMPLETE** | **INCOMPLETE** | SUT-P: X-HTFQ NOT RUN; external: 5m and 1h fresh runs (datasets); SUT-R: X-HTFQ NOT RUN; external: 5m and 1h fresh runs (datasets) |
| 60 | Chart reload | - | **NOT RUN** | **NOT RUN** | SUT-P: NOT RUN by design as a UI action (no TradingView). Its proxies, VP-R2 (T6 prefix) and P6-S1 (T5 start-point), are judged by their own tools, not by check_apex; SUT-R: NOT RUN by design as a UI action (no TradingView). Its proxies, VP-R2 (T6 prefix) and P6-S1 (T5 start-point), are judged by their own tools, not by check_apex |
