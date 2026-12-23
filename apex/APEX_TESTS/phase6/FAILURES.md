# Phase 6 failures and explained notes

The runner writes only the region between its two markers. The text here is written by hand.

## Validator notes explained (DEV-5, VP-R5)

Script: `apex/APEX_ULTIMATE.pine`, sha256 `c48b7274055e045cc8ddf9031f974bdcff992736ddac897b029e64bf617f63f4`.

- **APX5, line 1714** (`barstate.isrealtime` in `f_delayedLive`). It drives only the display notice "delayed" on an unconfirmed
  live bar. It never gates the engine, is not written to state and is in no confirmed alert. PineTS marks the last closed bar as
  realtime, so the notice can appear there on a test run. It has no effect on any value.
- **APX5, lines 2893 and 2894** (weekly and monthly requests). They read `high[1]`, `low[1]` and `time[1]`
  with `lookahead_on`, so every value comes from a closed period and cannot repaint. The note is about PineTS, which puts the
  Sunday part of a futures session in the wrong period; the test runs use the session aggregation (`--agg session`) for that.

## Triage

Written by hand on 2026-12-23, after the merge of the real run (VALIDATION_PLAN DEV-105). Where none of the four root-cause classes of §4.9 fits, the text says so and the class field above stays open. That is on purpose. No failure was traced to a wrong target, level or alert of the script.

### VP-0a/missing-timeframes
- Root cause: Harness limitation (none of the four §4.9 classes fits; no defect of the script). The two synthetic pairs SYN and SYN-NQ were shipped as 1h files without a finer series, so the 30-minute request had no data (DEV-62). No real-data run and no stress run lacks a timeframe.
- Fix: none in the run. A supplementary run gave both pairs 15-minute bars made by the suite's own `split_15m`.
- Re-run: supplementary, 2026-12-23, same build: no timeframe missing in any of the 4 runs; X-PAR PASS under R-14 on SYN-NQ (2,306 bars) and PASS on SYN (7,867 bars), 0 rows FAIL; rows never exercised keep the family INCOMPLETE.
- Remaining limitation: VP-0a stays FAIL in the merged table, and so every acceptance row there reads NOT PASSED (§3.0). DEV-105 lists each criterion without this row.

### RT60/stress-C1-C5/P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### RT60/stress-C1-C5/R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-ALERTS/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-ALERTS/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-DRAW/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-DRAW/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-DRAWC/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-DRAWC/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-EVENTS/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-EVENTS/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-FAST/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-FAST/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-H120/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-H120/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-H20/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-H20/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-H5/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-H5/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-LEARN/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-LEARN/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-MAXOBJ/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/V-MAXOBJ/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/default/P/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### S4.1-RUNS/default/R/C1-C5
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### VP-C4/verdicts/V-MAXOBJ
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). Six C5 verdicts differ (S02, S12, S22, S24, S28, S43b): SUT-P draws every level at the maximum object setting, SUT-R keeps no object list for them, so only SUT-P is tested. The cause of each value is named.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Stays FAIL: DEV-104 also asks for a passing drawings row, and S19's no-target label fails it.

### VP-R3/P/check/BTC_1h_last20000/1000
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/P/check/BTC_1h_last20000/1009
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/P/check/BTC_1h_last20000/250
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/P/check/ES_5m/1000
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/P/check/ES_5m/1009
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/P/check/ES_5m/250
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/P/check/NQL_1h/1000
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/P/check/NQL_1h/1009
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/P/check/NQL_1h/250
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/R/check/BTC_1h_s20000
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/R/check/BTC_1h_s5000
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/R/check/BTC_1h_s5003
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/R/check/ES_5m_s5000
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/R/check/ES_5m_s5003
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/R/check/NQL_1h_s5000
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### VP-R3/R/check/NQL_1h_s5003
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.

### plugin/check_apex/apex
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). X-DST: the first boundary of the file has no flag, by design. X-SCALE: rounding of the test data. X-DOL and X-HOLD on S39 and S40: the hold replay reads at most 32 near levels and the bars have 33 or more, so it cannot decide; every flagged bar says so (re-run of 5 variants (default, FAST, H5, H20, H120) on both: 117 flagged bars, all 117 undecided, 0 decided against the script). X-WARM (V-MAXOBJ, V-DRAWC): the Classic label has no warm-up line, by ARCH R-165 (d). X-VOLINV and VP-C5 (V-ALERTS, S17): the ruled alert words are "no volume data" (R-122), which the check's word list lacks (re-run: 25 of 322 volume texts lack the listed words, all 25 read 'no volume data'). X-PAR rows here are not judged (DEV-102 c).
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: the exact tick trio of DEV-32 was not part of the run. It was run afterwards on the same build (scratch run, 2026-12-23): 3 pairs, 2,000 bars each, 0 differences in target, Draw Score and side.
- Remaining limitation: VP-R6, VP-H3 and AC-8-BUDGETS stay NOT RUN: some fields, tooltips and full label texts are not exported by the runner.

### plugin/check_apex/apex_py
- Root cause: SUT-R defect in the export only: its alert-mask plot carries bit 13 (class 14, data quality) on bar 17, which volume is meant to change; the check excludes the data-quality plots but not this one. Every other common plot is equal.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Most of SUT-R's rows are NOT RUN, because it does not export those fields.

### plugin/parity
- Root cause: SUT-R defect and probe limits, no difference in a target, level, alert or drawn price. (1) r67Dec, t5Dec, t5DecPx, r67DecOvf on S29, S32, S38: the probe has 32 slots and SUT-R 16, so the overflow flag differs. (2) S19 (12 bars): the script draws the grey no-target label, SUT-R draws nothing. (3) K4 at FX scale in V-H5 (S33, S37): PineTS keeps the ATR with 10 decimals (DEV-103 c).
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: X-PAR stays FAIL. Rows never exercised (dqCode.price, chart and feed, and others listed in the report) are not proven either.

### plugin/parity-datasets
- Root cause: SUT-R defect and probe limits, no difference in a target, level or alert. X-PAR: only r67Dec, t5Dec, t5DecPx and r67DecOvf differ, on 1 bar of NQ_1h, 2 of ES_5m and 2 of BTC_1h_last20000 (32 decision slots against 16). VP-C3: K4 at FX scale on S33 and S37 (DEV-103 c). VP-R7: 17,474 cells PASS, 0 FAIL. The two synthetic pairs are missing because of VP-0a.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: X-PAR stays FAIL. Rows never exercised (dqCode.price, chart and feed, and others listed in the report) are not proven either.

### plugin/vpd
- Root cause: Real result, no defect of the script (none of the four §4.9 classes fits). VP-D4: the 80% range held 72.8% of closes on ES 5m and 72.7% on NQ 5m at H = 60 in the highest volatility third; the line is 74%. All other judged cells pass.
- Fix: wording, as AC-13 allows: the guide gives the observed shares. The script already marks this range as provisional beyond 40 bars on CME 5m-1h.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: On ES and NQ 5m in volatile times the range is too narrow by about 7 points.

### redteam/2/SUT-R
- Root cause: SUT-R defect in the export only: its alert-mask plot carries bit 13 (class 14, data quality) on bar 17, which volume is meant to change; the check excludes the data-quality plots but not this one. Every other common plot is equal.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: none for the script: SUT-P passes the clause (1,000 plots checked).

### redteam/4/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/4/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/7/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/7/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/8/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). S33 to S35 round one price path to different ticks, so the candles themselves differ: identity 0.9835 to 0.992 against 0.99. The exact trio, with identical tick geometry, separates this from a scale defect: 0 differences.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: the exact tick trio of DEV-32 was not part of the run. It was run afterwards on the same build (scratch run, 2026-12-23): 3 pairs, 2,000 bars each, 0 differences in target, Draw Score and side.
- Remaining limitation: On instruments with a coarse tick the target can differ from a fine-tick version of the same market on about 1-2% of bars.

### redteam/9/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The check wants a new-day and new-week flag at the first boundary of the file. The script gives none there, because the first period in the data is not known to be complete (script comment at the new-period flags, ARCH R-73's newMask). Exactly one day and one week flag differ per scenario, always the first; SUT-R agrees on newMask.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The first day and week of a chart give no previous-day or previous-week event. D1 (session offsets) is NOT RUN: the field is not exported.

### redteam/10/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The check wants a new-day and new-week flag at the first boundary of the file. The script gives none there, because the first period in the data is not known to be complete (script comment at the new-period flags, ARCH R-73's newMask). Exactly one day and one week flag differ per scenario, always the first; SUT-R agrees on newMask.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The first day and week of a chart give no previous-day or previous-week event. D1 (session offsets) is NOT RUN: the field is not exported.

### redteam/12/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S28 and S37 PASS; S29 and S38 FAIL on the four decision-overflow rows only (SUT-R has 16 slots, the probe 32).
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, S29 and S38 keep the FAIL of the overflow rows.

### redteam/12/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S28 and S37 PASS; S29 and S38 FAIL on the four decision-overflow rows only (SUT-R has 16 slots, the probe 32).
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, S29 and S38 keep the FAIL of the overflow rows.

### redteam/22/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S12 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.

### redteam/22/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S12 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.

### redteam/34/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/34/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/36/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S11 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.

### redteam/36/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S11 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.

### redteam/38/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S12 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.

### redteam/38/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S12 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.

### redteam/39/SUT-R
- Root cause: SUT-R defect in the export only: its alert-mask plot carries bit 13 (class 14, data quality) on bar 17, which volume is meant to change; the check excludes the data-quality plots but not this one. Every other common plot is equal.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: none for the script: SUT-P passes the clause (1,000 plots checked).

### redteam/43/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S11, S44 and S48 are PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.

### redteam/43/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S11, S44 and S48 are PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.

### redteam/45/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/45/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/50/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/50/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/53/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/53/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.

### redteam/58/SUT-P
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S33 to S37 PASS (S34 under R-14); S38 FAILs on the four decision-overflow rows only.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, S38 keeps the FAIL of the overflow rows.

### redteam/58/SUT-R
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S33 to S37 PASS (S34 under R-14); S38 FAILs on the four decision-overflow rows only.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, S38 keeps the FAIL of the overflow rows.

<!-- p6_run: generated region, begin (rewritten by every full run) -->

Run `shards-3d5718de30d6-d667fd74-full`, build sha256 `3d5718de30d63adc8c2f60c1c791d1a7a207db53ee0e8b45e25f5730293a0252`.
76 failure(s); 71 with open triage. Errors and NOT RUN rows are not failures; they are listed at the end and are not passes.

**VP-0a/missing-timeframes** (VP-0a)

- Observed: 4 result(s) with missing timeframes, 0 with unknown tickers
- Scenario, bar and both SUTs' values: see the evidence files
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Harness limitation (none of the four §4.9 classes fits; no defect of the script). The two synthetic pairs SYN and SYN-NQ were shipped as 1h files without a finer series, so the 30-minute request had no data (DEV-62). No real-data run and no stress run lacks a timeframe.
- Fix: none in the run. A supplementary run gave both pairs 15-minute bars made by the suite's own `split_15m`.
- Re-run: supplementary, 2026-12-23, same build: no timeframe missing in any of the 4 runs; X-PAR PASS under R-14 on SYN-NQ (2,306 bars) and PASS on SYN (7,867 bars), 0 rows FAIL; rows never exercised keep the family INCOMPLETE.
- Remaining limitation: VP-0a stays FAIL in the merged table, and so every acceptance row there reads NOT PASSED (§3.0). DEV-105 lists each criterion without this row.
- Triage: open (Root cause class (§4.9))

**RT60/stress-C1-C5/P** (RT60)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**RT60/stress-C1-C5/R** (RT60)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-ALERTS/P/C1-C5** (S4.1-RUNS)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_alerts/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-ALERTS/R/C1-C5** (S4.1-RUNS)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_alerts/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-DRAW/P/C1-C5** (S4.1-RUNS)

- Observed: 4 FAIL: S05_gaps_synth C5_bounds, S09_trend_up_synth C5_bounds, S40_tf_daily_btc C5_bounds, S49_fvg_mitigation_synth C5_bounds
- Scenario, bar and both SUTs' values: S05_gaps_synth C5_bounds; S09_trend_up_synth C5_bounds; S40_tf_daily_btc C5_bounds; S49_fvg_mitigation_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_draw/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-DRAW/R/C1-C5** (S4.1-RUNS)

- Observed: 4 FAIL: S05_gaps_synth C5_bounds, S09_trend_up_synth C5_bounds, S40_tf_daily_btc C5_bounds, S49_fvg_mitigation_synth C5_bounds
- Scenario, bar and both SUTs' values: S05_gaps_synth C5_bounds; S09_trend_up_synth C5_bounds; S40_tf_daily_btc C5_bounds; S49_fvg_mitigation_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_draw/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-DRAWC/P/C1-C5** (S4.1-RUNS)

- Observed: 4 FAIL: S05_gaps_synth C5_bounds, S09_trend_up_synth C5_bounds, S40_tf_daily_btc C5_bounds, S49_fvg_mitigation_synth C5_bounds
- Scenario, bar and both SUTs' values: S05_gaps_synth C5_bounds; S09_trend_up_synth C5_bounds; S40_tf_daily_btc C5_bounds; S49_fvg_mitigation_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_drawc/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-DRAWC/R/C1-C5** (S4.1-RUNS)

- Observed: 4 FAIL: S05_gaps_synth C5_bounds, S09_trend_up_synth C5_bounds, S40_tf_daily_btc C5_bounds, S49_fvg_mitigation_synth C5_bounds
- Scenario, bar and both SUTs' values: S05_gaps_synth C5_bounds; S09_trend_up_synth C5_bounds; S40_tf_daily_btc C5_bounds; S49_fvg_mitigation_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_drawc/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-EVENTS/P/C1-C5** (S4.1-RUNS)

- Observed: 1 FAIL: S27_overnight_1m_real C5_bounds
- Scenario, bar and both SUTs' values: S27_overnight_1m_real C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_events/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-EVENTS/R/C1-C5** (S4.1-RUNS)

- Observed: 1 FAIL: S27_overnight_1m_real C5_bounds
- Scenario, bar and both SUTs' values: S27_overnight_1m_real C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_events/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-FAST/P/C1-C5** (S4.1-RUNS)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_fast/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-FAST/R/C1-C5** (S4.1-RUNS)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_fast/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-H120/P/C1-C5** (S4.1-RUNS)

- Observed: 14 FAIL: S02_flatline_synth C4_target_side, S07_spike_real_1m C5_bounds, S14_thin_synth_1m C5_bounds, S23_roll_NQ_real C5_bounds, S26_roll_synth C5_bounds, S27_overnight_1m_real C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S07_spike_real_1m C5_bounds; S14_thin_synth_1m C5_bounds; S23_roll_NQ_real C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43b_planted_sweep_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_h120/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-H120/R/C1-C5** (S4.1-RUNS)

- Observed: 14 FAIL: S02_flatline_synth C4_target_side, S07_spike_real_1m C5_bounds, S14_thin_synth_1m C5_bounds, S23_roll_NQ_real C5_bounds, S26_roll_synth C5_bounds, S27_overnight_1m_real C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S07_spike_real_1m C5_bounds; S14_thin_synth_1m C5_bounds; S23_roll_NQ_real C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43b_planted_sweep_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_h120/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-H20/P/C1-C5** (S4.1-RUNS)

- Observed: 11 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds, S31_dst_us_spring_1m_real C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S38_btc_1h_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_h20/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-H20/R/C1-C5** (S4.1-RUNS)

- Observed: 11 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds, S31_dst_us_spring_1m_real C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S38_btc_1h_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_h20/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-H5/P/C1-C5** (S4.1-RUNS)

- Observed: 2 FAIL: S02_flatline_synth C4_target_side, S49_fvg_mitigation_synth C5_bounds
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S49_fvg_mitigation_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_h5/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-H5/R/C1-C5** (S4.1-RUNS)

- Observed: 2 FAIL: S02_flatline_synth C4_target_side, S49_fvg_mitigation_synth C5_bounds
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S49_fvg_mitigation_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_h5/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-LEARN/P/C1-C5** (S4.1-RUNS)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_learn/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-LEARN/R/C1-C5** (S4.1-RUNS)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_learn/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-MAXOBJ/P/C1-C5** (S4.1-RUNS)

- Observed: 26 FAIL: S02_flatline_synth C4_target_side, S02_flatline_synth C5_bounds, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S02_flatline_synth C5_bounds; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S12_conflicting_htf_synth C5_bounds; S14_thin_synth_1m C5_bounds; S22_data_holes_real C5_bounds; S24_roll_ES_midweek_real C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S28_overnight_GC_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_maxobj/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/V-MAXOBJ/R/C1-C5** (S4.1-RUNS)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_maxobj/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/default/P/C1-C5** (S4.1-RUNS)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**S4.1-RUNS/default/R/C1-C5** (S4.1-RUNS)

- Observed: 20 FAIL: S02_flatline_synth C4_target_side, S05_gaps_synth C5_bounds, S07_spike_real_1m C5_bounds, S09_trend_up_synth C5_bounds, S10_trend_down_synth C5_bounds, S11_reversal_days_synth C5_bounds ...
- Scenario, bar and both SUTs' values: S02_flatline_synth C4_target_side; S05_gaps_synth C5_bounds; S07_spike_real_1m C5_bounds; S09_trend_up_synth C5_bounds; S10_trend_down_synth C5_bounds; S11_reversal_days_synth C5_bounds; S14_thin_synth_1m C5_bounds; S26_roll_synth C5_bounds; S27_overnight_1m_real C5_bounds; S29_overnight_CL_real C5_bounds; S31_dst_us_spring_1m_real C5_bounds; S32_dst_spring_5m_real C5_bounds; S38_btc_1h_real C5_bounds; S40_tf_daily_btc C5_bounds; S41_tf_1m_real C5_bounds; S43_sweep_repeat_synth C5_bounds; S45_long_real_1m_20k C5_bounds; S46_long_synth_20k_objects C5_bounds; S49_fvg_mitigation_synth C5_bounds; S50_trend_exhaustion_synth C5_bounds
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**VP-C4/verdicts/V-MAXOBJ** (VP-C4)

- Observed: 6 differing verdicts: S02_flatline_synth C5_bounds: P FAIL / R PASS; S12_conflicting_htf_synth C5_bounds: P FAIL / R PASS; S22_data_holes_real C5_bounds: P FAIL / R PASS; S24_roll_ES_midweek_real C5_bounds: P FAIL / R PASS; S28_overnight_GC_real C5_bounds: P FAIL / R PASS; S43b_planted_sweep_synth C5_bounds: P FAIL / R PASS
- Scenario, bar and both SUTs' values: S02_flatline_synth C5_bounds: P FAIL / R PASS; S12_conflicting_htf_synth C5_bounds: P FAIL / R PASS; S22_data_holes_real C5_bounds: P FAIL / R PASS; S24_roll_ES_midweek_real C5_bounds: P FAIL / R PASS; S28_overnight_GC_real C5_bounds: P FAIL / R PASS; S43b_planted_sweep_synth C5_bounds: P FAIL / R PASS
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_v_maxobj/summary.json`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results/apex_py_v_maxobj/summary.json`
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). Six C5 verdicts differ (S02, S12, S22, S24, S28, S43b): SUT-P draws every level at the maximum object setting, SUT-R keeps no object list for them, so only SUT-P is tested. The cause of each value is named.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Stays FAIL: DEV-104 also asks for a passing drawings row, and S19's no-target label fails it.
- Triage: open (Root cause class (§4.9))

**VP-R3/P/check/BTC_1h_last20000/1000** (VP-R3)

- Observed: failed: targets, dolSide, eta50, drawScore
- Scenario, bar and both SUTs' values: targets; dolSide; eta50; drawScore
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_P_check_BTC_1h_last20000_1000.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s1000.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s0.json /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s1000.json --offset 1000 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --ohlc /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/data/BTC_1h_last20000.csv.gz --file-rows 20000 --sut SUT-P --dataset BTC_1h_last20000 --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s1000.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/P/check/BTC_1h_last20000/1009** (VP-R3)

- Observed: failed: targets, dolSide, eta50, drawScore
- Scenario, bar and both SUTs' values: targets; dolSide; eta50; drawScore
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_P_check_BTC_1h_last20000_1009.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s1009.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s0.json /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s1009.json --offset 1009 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --ohlc /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/data/BTC_1h_last20000.csv.gz --file-rows 20000 --sut SUT-P --dataset BTC_1h_last20000 --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s1009.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/P/check/BTC_1h_last20000/250** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_P_check_BTC_1h_last20000_250.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s250.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s0.json /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s250.json --offset 250 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --ohlc /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/data/BTC_1h_last20000.csv.gz --file-rows 20000 --sut SUT-P --dataset BTC_1h_last20000 --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_BTC_1h_last20000_s250.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/P/check/ES_5m/1000** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_P_check_ES_5m_1000.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s1000.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s0.json /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s1000.json --offset 1000 --H 60 --mode BALANCED --w-cal 10000 --prior-static research --ohlc /home/user/m/apex/validation/data/ES_5m.csv.gz --file-rows 16786 --sut SUT-P --dataset ES_5m --tf 5 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s1000.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/P/check/ES_5m/1009** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_P_check_ES_5m_1009.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s1009.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s0.json /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s1009.json --offset 1009 --H 60 --mode BALANCED --w-cal 10000 --prior-static research --ohlc /home/user/m/apex/validation/data/ES_5m.csv.gz --file-rows 16786 --sut SUT-P --dataset ES_5m --tf 5 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s1009.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/P/check/ES_5m/250** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_P_check_ES_5m_250.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s250.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s0.json /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s250.json --offset 250 --H 60 --mode BALANCED --w-cal 10000 --prior-static research --ohlc /home/user/m/apex/validation/data/ES_5m.csv.gz --file-rows 16786 --sut SUT-P --dataset ES_5m --tf 5 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_ES_5m_s250.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/P/check/NQL_1h/1000** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_P_check_NQL_1h_1000.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s1000.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s0.json /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s1000.json --offset 1000 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --ohlc /home/user/m/apex/validation/data/NQL_1h.csv.gz --file-rows 17488 --sut SUT-P --dataset NQL_1h --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s1000.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/P/check/NQL_1h/1009** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_P_check_NQL_1h_1009.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s1009.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s0.json /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s1009.json --offset 1009 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --ohlc /home/user/m/apex/validation/data/NQL_1h.csv.gz --file-rows 17488 --sut SUT-P --dataset NQL_1h --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s1009.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/P/check/NQL_1h/250** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_P_check_NQL_1h_250.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s250.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s0.json /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s250.json --offset 250 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --ohlc /home/user/m/apex/validation/data/NQL_1h.csv.gz --file-rows 17488 --sut SUT-P --dataset NQL_1h --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/P_NQL_1h_s250.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/R/check/BTC_1h_s20000** (VP-R3)

- Observed: failed: targets, dolSide, eta50, drawScore
- Scenario, bar and both SUTs' values: targets; dolSide; eta50; drawScore
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_R_check_BTC_1h_s20000.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s20000.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s0.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s20000.json.gz --offset 20000 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --file-rows 86469 --sut SUT-R --dataset BTC_1h --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s20000.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/R/check/BTC_1h_s5000** (VP-R3)

- Observed: failed: targets, dolSide, eta50, drawScore
- Scenario, bar and both SUTs' values: targets; dolSide; eta50; drawScore
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_R_check_BTC_1h_s5000.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s5000.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s0.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s5000.json.gz --offset 5000 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --file-rows 86469 --sut SUT-R --dataset BTC_1h --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s5000.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/R/check/BTC_1h_s5003** (VP-R3)

- Observed: failed: targets, dolSide, eta50, drawScore
- Scenario, bar and both SUTs' values: targets; dolSide; eta50; drawScore
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_R_check_BTC_1h_s5003.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s5003.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s0.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s5003.json.gz --offset 5003 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --file-rows 86469 --sut SUT-R --dataset BTC_1h --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_BTC_1h_s5003.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/R/check/ES_5m_s5000** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_R_check_ES_5m_s5000.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_ES_5m_s5000.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_ES_5m_s0.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_ES_5m_s5000.json.gz --offset 5000 --H 60 --mode BALANCED --w-cal 10000 --prior-static research --file-rows 16786 --sut SUT-R --dataset ES_5m --tf 5 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_ES_5m_s5000.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/R/check/ES_5m_s5003** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_R_check_ES_5m_s5003.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_ES_5m_s5003.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_ES_5m_s0.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_ES_5m_s5003.json.gz --offset 5003 --H 60 --mode BALANCED --w-cal 10000 --prior-static research --file-rows 16786 --sut SUT-R --dataset ES_5m --tf 5 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_ES_5m_s5003.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/R/check/NQL_1h_s5000** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_R_check_NQL_1h_s5000.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_NQL_1h_s5000.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_NQL_1h_s0.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_NQL_1h_s5000.json.gz --offset 5000 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --file-rows 17488 --sut SUT-R --dataset NQL_1h --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_NQL_1h_s5000.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**VP-R3/R/check/NQL_1h_s5003** (VP-R3)

- Observed: failed: dolSide
- Scenario, bar and both SUTs' values: dolSide
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/VP-R3_R_check_NQL_1h_s5003.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_NQL_1h_s5003.report.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/tools/start_point_check.py /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_NQL_1h_s0.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_NQL_1h_s5003.json.gz --offset 5003 --H 60 --mode BALANCED --w-cal 10000 --prior-static none --file-rows 17488 --sut SUT-R --dataset NQL_1h --tf 60 --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/start/R_NQL_1h_s5003.report.json --quiet`
- Root cause: Known start-point effect (R-67, R-68; none of the four §4.9 classes fits; no repainting). A chart that starts later has not seen the same old levels, so for a while it can show another side or target. Causes named by the checker: warm-up, a level formed before the later start, a merge or unit decision, a capacity displacement. The two sides agree on 99.3-99.9% of bars, and the last 1,000 bars are identical in every pair.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The target on old bars depends on how much history the chart loads. USER_GUIDE section 11 says so. Not traced one by one: some BTC bars (13 and 5), 3 early down episodes, and ES 5m at start 250.
- Triage: open (Root cause class (§4.9))

**plugin/check_apex/apex** (VP-C5, VP-R6, VP-H2, VP-H3, S4.2-X, X-HOLD, RT60, AC-8-BUDGETS)

- Observed: VP-C5 FAIL (1 FAIL); VP-R6 NOT RUN (not passed: 8 NOT RUN, 463 PARTIAL); VP-H2 PASS (471 PASS); VP-H3 NOT RUN (not passed: 471 PARTIAL); S4.2-X FAIL (83 FAIL); RT60 FAIL (15 FAIL); AC-8-BUDGETS NOT RUN (not passed: 471 PARTIAL); X-HOLD FAIL (18 FAIL)
- Scenario, bar and both SUTs' values: see the evidence files
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/plugin_check_apex_apex.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/check_apex_apex.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/runner/p6_steps.py apex-merge --tool /home/user/m/apex/APEX_TESTS/phase6/check_apex.py --results /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/check_apex_apex.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_v_fast.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_v_h120.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_v_h20.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_v_h5.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_v_alerts.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_v_maxobj.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_v_draw.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd7...`
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). X-DST: the first boundary of the file has no flag, by design. X-SCALE: rounding of the test data. X-DOL and X-HOLD on S39 and S40: the hold replay reads at most 32 near levels and the bars have 33 or more, so it cannot decide; every flagged bar says so (re-run of 5 variants (default, FAST, H5, H20, H120) on both: 117 flagged bars, all 117 undecided, 0 decided against the script). X-WARM (V-MAXOBJ, V-DRAWC): the Classic label has no warm-up line, by ARCH R-165 (d). X-VOLINV and VP-C5 (V-ALERTS, S17): the ruled alert words are "no volume data" (R-122), which the check's word list lacks (re-run: 25 of 322 volume texts lack the listed words, all 25 read 'no volume data'). X-PAR rows here are not judged (DEV-102 c).
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: the exact tick trio of DEV-32 was not part of the run. It was run afterwards on the same build (scratch run, 2026-12-23): 3 pairs, 2,000 bars each, 0 differences in target, Draw Score and side.
- Remaining limitation: VP-R6, VP-H3 and AC-8-BUDGETS stay NOT RUN: some fields, tooltips and full label texts are not exported by the runner.
- Triage: open (Root cause class (§4.9))

**plugin/check_apex/apex_py** (VP-C5, VP-R6, VP-H2, VP-H3, S4.2-X, X-HOLD, RT60, AC-8-BUDGETS)

- Observed: VP-C5 FAIL (8 FAIL); VP-R6 NOT RUN (not passed: 471 NOT RUN); VP-H2 NOT RUN (not passed: 8 PARTIAL); VP-H3 NOT RUN (not passed: 471 NOT RUN); S4.2-X FAIL (8 FAIL); RT60 FAIL (14 FAIL); AC-8-BUDGETS NOT RUN (not passed: 471 PARTIAL); X-HOLD NOT RUN (not passed: 471 NOT RUN)
- Scenario, bar and both SUTs' values: see the evidence files
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/plugin_check_apex_apex_py.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/check_apex_apex_py.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/runner/p6_steps.py apex-merge --tool /home/user/m/apex/APEX_TESTS/phase6/check_apex.py --results /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/stress_results --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/check_apex_apex_py.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_py.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_py_v_fast.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_py_v_h120.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_py_v_h20.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_py_v_h5.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_py_v_alerts.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_py_v_maxobj.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/check_apex_apex_py_v_draw.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/...`
- Root cause: SUT-R defect in the export only: its alert-mask plot carries bit 13 (class 14, data quality) on bar 17, which volume is meant to change; the check excludes the data-quality plots but not this one. Every other common plot is equal.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Most of SUT-R's rows are NOT RUN, because it does not export those fields.
- Triage: complete

**plugin/parity** (VP-C4, X-PAR)

- Observed: plug-in rc 1
- Scenario, bar and both SUTs' values: see the evidence files
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/plugin_parity.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/runner/p6_steps.py parity-merge --tool /home/user/m/apex/APEX_TESTS/phase6/parity/parity.py --manifest /home/user/m/apex/validation/stress/out/manifest.json --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_apex.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_apex_v_fast.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_apex_v_h120.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_apex_v_h20.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_apex_v_h5.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_apex_v_alerts.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_apex_v_maxobj.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_apex_v_draw.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_apex_v_drawc.json --part /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-fu...`
- Root cause: SUT-R defect and probe limits, no difference in a target, level, alert or drawn price. (1) r67Dec, t5Dec, t5DecPx, r67DecOvf on S29, S32, S38: the probe has 32 slots and SUT-R 16, so the overflow flag differs. (2) S19 (12 bars): the script draws the grey no-target label, SUT-R draws nothing. (3) K4 at FX scale in V-H5 (S33, S37): PineTS keeps the ATR with 10 decimals (DEV-103 c).
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: X-PAR stays FAIL. Rows never exercised (dqCode.price, chart and feed, and others listed in the report) are not proven either.
- Triage: complete

**plugin/parity-datasets** (VP-C3, VP-R7, X-PAR)

- Observed: plug-in rc 1
- Scenario, bar and both SUTs' values: see the evidence files
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/plugin_parity-datasets.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_datasets.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/runner/p6_steps.py parity-datasets --tool /home/user/m/apex/APEX_TESTS/phase6/parity/parity.py --stress /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity.json --r7 NQ_1h --r7 BTC_1h --report /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/parity_data_NQ_1h.json --report /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/parity_data_ES_5m.json --report /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/parity_data_GC_1h.json --report /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/parity_data_BTC_1h.json --extra /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/parity_data_SYN_BTC_1h.json --extra /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/parity_data_SYN_NQ_1h.json --controls /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parts/counter_controls.json --script /home/user/m/apex/APEX_ULTIMATE.pine --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/parity_datasets.json`
- Root cause: SUT-R defect and probe limits, no difference in a target, level or alert. X-PAR: only r67Dec, t5Dec, t5DecPx and r67DecOvf differ, on 1 bar of NQ_1h, 2 of ES_5m and 2 of BTC_1h_last20000 (32 decision slots against 16). VP-C3: K4 at FX scale on S33 and S37 (DEV-103 c). VP-R7: 17,474 cells PASS, 0 FAIL. The two synthetic pairs are missing because of VP-0a.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: X-PAR stays FAIL. Rows never exercised (dqCode.price, chart and feed, and others listed in the report) are not proven either.
- Triage: complete

**plugin/vpd** (P6-F1, VP-D1, VP-D4, VP-D-other, S3.7-FORECAST, S5-PROTECT)

- Observed: plug-in rc 1
- Scenario, bar and both SUTs' values: see the evidence files
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/logs/plugin_vpd.log`, `apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/vpd.json`
- Command: `/home/user/m/.apexvenv/bin/python -I /home/user/m/apex/APEX_TESTS/phase6/vpd/vpd.py --out /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/plugins/vpd.json --dumps /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/ES_1h_H20.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/ES_1h_H60.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/ES_1h_H120.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/NQ_1h_H20.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/NQ_1h_H60.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/NQ_1h_H120.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/YM_1h_H20.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/YM_1h_H60.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/YM_1h_H120.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/RTY_1h_H20.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/RTY_1h_H60.json.gz /home/user/m/apex/APEX_TESTS/phase6/out/runner/shards-3d5718de30d6-d667fd74-full/dumps/RTY_1h_H120.json.gz /home/user/m/apex/APEX_TESTS/phase...`
- Root cause: Real result, no defect of the script (none of the four §4.9 classes fits). VP-D4: the 80% range held 72.8% of closes on ES 5m and 72.7% on NQ 5m at H = 60 in the highest volatility third; the line is 74%. All other judged cells pass.
- Fix: wording, as AC-13 allows: the guide gives the observed shares. The script already marks this range as provisional beyond 40 bars on CME 5m-1h.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: On ES and NQ 5m in volatile times the range is too narrow by about 7 points.
- Triage: open (Root cause class (§4.9))

**redteam/2/SUT-R** (RT60)

- Observed: test 2 Missing volume: X-VOLINV FAIL
- Scenario, bar and both SUTs' values: S15; S16; S17
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: SUT-R defect in the export only: its alert-mask plot carries bit 13 (class 14, data quality) on bar 17, which volume is meant to change; the check excludes the data-quality plots but not this one. Every other common plot is equal.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: none for the script: SUT-P passes the clause (1,000 plots checked).
- Triage: complete

**redteam/4/SUT-P** (RT60)

- Observed: test 4 Extremely low ATR: C4d FAIL; X-MERGE PARTIAL
- Scenario, bar and both SUTs' values: S01; S02; S14; S36
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/4/SUT-R** (RT60)

- Observed: test 4 Extremely low ATR: C4d FAIL; X-BAND NOT RUN; X-MERGE NOT RUN
- Scenario, bar and both SUTs' values: S01; S02; S14; S36
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/7/SUT-P** (RT60)

- Observed: test 7 Futures rollover: C5 FAIL; X-GAP NOT RUN; external: D1 roll days (dataset run)
- Scenario, bar and both SUTs' values: S23; S24; S25; S26
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/7/SUT-R** (RT60)

- Observed: test 7 Futures rollover: C5 FAIL; X-GAP NOT RUN; X-BAND NOT RUN; external: D1 roll days (dataset run)
- Scenario, bar and both SUTs' values: S23; S24; S25; S26
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/8/SUT-P** (RT60)

- Observed: test 8 Unusual tick size: X-SCALE FAIL; X-MERGE PARTIAL; external: D7 (0.00001 to 1.0 ticks; dataset run)
- Scenario, bar and both SUTs' values: S33; S34; S35; S36; S25
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). S33 to S35 round one price path to different ticks, so the candles themselves differ: identity 0.9835 to 0.992 against 0.99. The exact trio, with identical tick geometry, separates this from a scale defect: 0 differences.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: the exact tick trio of DEV-32 was not part of the run. It was run afterwards on the same build (scratch run, 2026-12-23): 3 pairs, 2,000 bars each, 0 differences in target, Draw Score and side.
- Remaining limitation: On instruments with a coarse tick the target can differ from a fine-tick version of the same market on about 1-2% of bars.
- Triage: open (Root cause class (§4.9))

**redteam/9/SUT-P** (RT60)

- Observed: test 9 Overnight session: X-DST FAIL; external: VP-D7
- Scenario, bar and both SUTs' values: S27; S28; S29
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The check wants a new-day and new-week flag at the first boundary of the file. The script gives none there, because the first period in the data is not known to be complete (script comment at the new-period flags, ARCH R-73's newMask). Exactly one day and one week flag differ per scenario, always the first; SUT-R agrees on newMask.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The first day and week of a chart give no previous-day or previous-week event. D1 (session offsets) is NOT RUN: the field is not exported.
- Triage: open (Root cause class (§4.9))

**redteam/10/SUT-P** (RT60)

- Observed: test 10 Daylight-saving transition: X-DST FAIL
- Scenario, bar and both SUTs' values: S30; S31; S32
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The check wants a new-day and new-week flag at the first boundary of the file. The script gives none there, because the first period in the data is not known to be complete (script comment at the new-period flags, ARCH R-73's newMask). Exactly one day and one week flag differ per scenario, always the first; SUT-R agrees on newMask.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: The first day and week of a chart give no previous-day or previous-week event. D1 (session offsets) is NOT RUN: the field is not exported.
- Triage: open (Root cause class (§4.9))

**redteam/12/SUT-P** (RT60)

- Observed: test 12 Different asset class: X-PAR FAIL; external: D4, D6, D7 (dataset runs), E12 symbol-info fixtures r10c_sym_stock_cl.json, r10c_sym_eurex.json
- Scenario, bar and both SUTs' values: S28; S29; S37; S38
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S28 and S37 PASS; S29 and S38 FAIL on the four decision-overflow rows only (SUT-R has 16 slots, the probe 32).
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, S29 and S38 keep the FAIL of the overflow rows.
- Triage: open (Root cause class (§4.9))

**redteam/12/SUT-R** (RT60)

- Observed: test 12 Different asset class: X-PAR FAIL; external: D4, D6, D7 (dataset runs), E12 symbol-info fixtures r10c_sym_stock_cl.json, r10c_sym_eurex.json
- Scenario, bar and both SUTs' values: S28; S29; S37; S38
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S28 and S37 PASS; S29 and S38 FAIL on the four decision-overflow rows only (SUT-R has 16 slots, the probe 32).
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, S29 and S38 keep the FAIL of the overflow rows.
- Triage: open (Root cause class (§4.9))

**redteam/22/SUT-P** (RT60)

- Observed: test 22 Contradictory HTF structure: X-PAR FAIL; X-HTFQ NOT RUN
- Scenario, bar and both SUTs' values: S12
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S12 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.
- Triage: open (Root cause class (§4.9))

**redteam/22/SUT-R** (RT60)

- Observed: test 22 Contradictory HTF structure: X-PAR FAIL; X-HTFQ NOT RUN
- Scenario, bar and both SUTs' values: S12
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S12 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.
- Triage: open (Root cause class (§4.9))

**redteam/34/SUT-P** (RT60)

- Observed: test 34 Strong trend: C5 FAIL; X-PATH PARTIAL
- Scenario, bar and both SUTs' values: S09; S10; S50
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/34/SUT-R** (RT60)

- Observed: test 34 Strong trend: C5 FAIL; X-PATH NOT RUN
- Scenario, bar and both SUTs' values: S09; S10; S50
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/36/SUT-P** (RT60)

- Observed: test 36 Reversal: X-DOL PARTIAL; X-HOLD PARTIAL; X-PAR FAIL
- Scenario, bar and both SUTs' values: S11
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S11 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.
- Triage: open (Root cause class (§4.9))

**redteam/36/SUT-R** (RT60)

- Observed: test 36 Reversal: X-WHY NOT RUN; X-DOL NOT RUN; X-HOLD NOT RUN; X-PAR FAIL
- Scenario, bar and both SUTs' values: S11
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S11 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.
- Triage: open (Root cause class (§4.9))

**redteam/38/SUT-P** (RT60)

- Observed: test 38 Conflicting features: X-PAR FAIL; VP-H3 PARTIAL
- Scenario, bar and both SUTs' values: S12
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S12 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.
- Triage: open (Root cause class (§4.9))

**redteam/38/SUT-R** (RT60)

- Observed: test 38 Conflicting features: X-PAR FAIL; VP-H3 NOT RUN
- Scenario, bar and both SUTs' values: S12
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S12 is PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.
- Triage: open (Root cause class (§4.9))

**redteam/39/SUT-R** (RT60)

- Observed: test 39 Missing feature: X-WARM NOT RUN; X-VOLINV FAIL; VP-H2 PARTIAL; external: empty event list run (V-EVENTS / default empty list): disclosure read by hand
- Scenario, bar and both SUTs' values: S17; S19; S20; S21
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: SUT-R defect in the export only: its alert-mask plot carries bit 13 (class 14, data quality) on bar 17, which volume is meant to change; the check excludes the data-quality plots but not this one. Every other common plot is equal.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: none for the script: SUT-P passes the clause (1,000 plots checked).
- Triage: complete

**redteam/43/SUT-P** (RT60)

- Observed: test 43 Challenger timing: X-PAR FAIL
- Scenario, bar and both SUTs' values: S48; S11; S44
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S11, S44 and S48 are PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.
- Triage: open (Root cause class (§4.9))

**redteam/43/SUT-R** (RT60)

- Observed: test 43 Challenger timing: X-CHAL NOT RUN; X-CHAL@V-FAST NOT RUN; X-PAR FAIL
- Scenario, bar and both SUTs' values: S48; S11; S44
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S11, S44 and S48 are PASS under R-14.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, every scenario of this test passes X-PAR.
- Triage: open (Root cause class (§4.9))

**redteam/45/SUT-P** (RT60)

- Observed: test 45 Strong trend: X-PATH PARTIAL; C5 FAIL; external: VP-D4 wording
- Scenario, bar and both SUTs' values: S09; S50
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/45/SUT-R** (RT60)

- Observed: test 45 Strong trend: X-PATH NOT RUN; C5 FAIL; external: VP-D4 wording
- Scenario, bar and both SUTs' values: S09; S50
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/50/SUT-P** (RT60)

- Observed: test 50 Long forecast horizon: X-PATH@V-H120 PARTIAL; X-CAPS@V-H120 PARTIAL; C5@V-H120 FAIL
- Scenario, bar and both SUTs' values: S02; S03; S09; S11; S50; S45
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/50/SUT-R** (RT60)

- Observed: test 50 Long forecast horizon: X-PATH@V-H120 NOT RUN; X-CAPS@V-H120 PARTIAL; C5@V-H120 FAIL
- Scenario, bar and both SUTs' values: S02; S03; S09; S11; S50; S45
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/53/SUT-P** (RT60)

- Observed: test 53 Maximum drawing objects: C5@V-MAXOBJ FAIL; X-CAPS@V-MAXOBJ PARTIAL; external: OT T10, on-screen rendering NOT RUN (no TradingView)
- Scenario, bar and both SUTs' values: S45; S46
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/53/SUT-R** (RT60)

- Observed: test 53 Maximum drawing objects: C5@V-MAXOBJ FAIL; X-CAPS@V-MAXOBJ PARTIAL; external: OT T10, on-screen rendering NOT RUN (no TradingView)
- Scenario, bar and both SUTs' values: S45; S46
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). C5 lets a drawn or exported range leave the last 500 bars' range by at most 10 ATR, and C4 d uses a 14-bar ATR that is near 0 after a flat stretch. `tools/explain_c4c5.py` names the cause of every flagged value (DEV-102 d, DEV-103 e, DEV-104), except S29 (H = 60) and S45 (V-H120), whose values it cannot name because it leaves out the HOLE rule of ARCH §9.2; with that rule every value is explained (DEV-105 b). SUT-P and SUT-R give the same rows and counts.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: C5 and C4 d can read FAIL on strong artificial trends, flat stretches and holes. AC-7 counts the rows as documented limitations; S29 and S45 as findings with a proven cause.
- Triage: open (Root cause class (§4.9))

**redteam/58/SUT-P** (RT60)

- Observed: test 58 Symbol change: X-PAR FAIL; external: D6, D7 presets (dataset runs)
- Scenario, bar and both SUTs' values: S33; S34; S35; S36; S37; S38
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S33 to S37 PASS (S34 under R-14); S38 FAILs on the four decision-overflow rows only.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, S38 keeps the FAIL of the overflow rows.
- Triage: open (Root cause class (§4.9))

**redteam/58/SUT-R** (RT60)

- Observed: test 58 Symbol change: X-PAR FAIL; external: D6, D7 presets (dataset runs)
- Scenario, bar and both SUTs' values: S33; S34; S35; S36; S37; S38
- Expected: the pass rule of the family in VALIDATION_PLAN.md
- Evidence: the check_apex JSON of the run
- Command: derived from other rows
- Root cause: Check limitation (none of the four §4.9 classes fits; no defect of the script). The only failing clause is X-PAR as check_apex.py reads it. That reading makes no whole-run re-run and has no R-14 rule, so DEV-102 (c) does not judge it; parity.py does. There S33 to S37 PASS (S34 under R-14); S38 FAILs on the four decision-overflow rows only.
- Fix: none; the script, the thresholds and the checks stay as they are.
- Re-run: not needed for a fix; nothing changed.
- Remaining limitation: Read from parity.py, S38 keeps the FAIL of the overflow rows.
- Triage: open (Root cause class (§4.9))

Rows without a verdict:

| Row | Status | Reason |
|---|---|---|
| VP-C4/verdicts/V-DRAW | NOT RUN | 0 scenario(s) without a summary, 2 check(s) NOT RUN: S33_tick_fx_scale C8_scale, S35_tick_btc_scale C8_scale |
| VP-C4/verdicts/V-DRAWC | NOT RUN | 0 scenario(s) without a summary, 2 check(s) NOT RUN: S33_tick_fx_scale C8_scale, S35_tick_btc_scale C8_scale |
| VP-C3/SYN-NQ/run | NOT RUN | missing timeframe ['30'], unknown ticker [] (DEV-62) |
| VP-C3/SYN-NQ/run-p2 | NOT RUN | missing timeframe ['30'], unknown ticker [] (DEV-62) |
| VP-C3/SYN/run | NOT RUN | missing timeframe ['30'], unknown ticker [] (DEV-62) |
| VP-C3/SYN/run-p2 | NOT RUN | missing timeframe ['30'], unknown ticker [] (DEV-62) |
| VP-R3/R-120-precondition | NOT RUN | 3 file(s) present; the runner has no evaluator for them yet (G11 (DEV-65: the EURUSD 1h later-start pairs replayed and ruled before any binding P6-S1 run; 3c V-7)): fail-closed |
| S7-OUTPUTS/REDTEAM_60-FAILURES | NOT RUN | written; 76 of 76 failure(s) have no complete triage entry in FAILURES.md (§4.9) |
| VP-C3/SYN-NQ/compare | NOT RUN | dependency VP-C3/SYN-NQ/run NOT RUN: missing timeframe ['30'], unknown ticker [] (DEV-62) |
| VP-C3/SYN/compare | NOT RUN | dependency VP-C3/SYN/run NOT RUN: missing timeframe ['30'], unknown ticker [] (DEV-62) |
| plugin/rt | NOT RUN | plug-in rc 3 |

<!-- p6_run: generated region, end -->
