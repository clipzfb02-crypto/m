# TradingView compile feedback (user checkpoints)

The user pastes `apex/APEX_ULTIMATE.pine` into the TradingView Pine Editor at the
milestone checkpoints (after S9, S16 and S20; S16 replaced S14 under ARCH §20.2 R-106, 2026-12-16) and reports what TradingView says.
The offline toolchain cannot run the real TradingView compiler, so this file is the
only record of real-compiler results. The carry-forward briefer of each step reads it;
the next step writer fixes every OPEN item first and marks it FIXED with the commit.

Format: `- [OPEN|FIXED <commit>] <date UTC> · checkpoint <n> · file sha256 <prefix> · <message exactly as reported> · <line if given>`

## Checkpoint 1 (after S9; file sha256 48f87939…, 4,952 lines)

- Requested from the user 2026-12-11 ~12:15 UTC. No report yet.
- 2026-12-16 ~21:40 UTC: the user said "Not tested yet". There are no compile results for checkpoint 1. The build continues. The user may test the current file at any time; otherwise checkpoint 2 (after S16, which replaced S14 under R-106) is the first real-compiler test and covers everything from S0 to S16.
- 2026-12-17 ~19:00 UTC: the user chose to test now (synthesis EP-13). Sent: the reviewed S11 file (apex/APEX_TESTS/phase5/snapshots/S11.pine, sha256 3f8d214d…, 6,184 lines) as APEX_ULTIMATE_S11.pine. This is checkpoint 1, late. Awaiting the user's report (red errors / yellow warnings, with line numbers).
- 2026-12-17 ~19:10 UTC: RESULT, checkpoint 1 (late, EP-13). On the reviewed S11 file (sha256 3f8d214d…, 6,184 lines), the user reported: "No errors at all". The TradingView compiler accepted S0-S11 with 0 errors. Warnings and visuals were not reported separately, so the follow-up question was asked. This is the first real-compiler result: the offline toolchain (PineTS + lints) agreed with TradingView on S0-S11. There are no open compile errors.

- **2026-12-17 (~19:20 UTC), follow-up to checkpoint 1 (S11 file):** the user answered "All good". That means no yellow warnings, and the indicator drew on the chart. Checkpoint 1 is closed: TradingView compiled it with 0 errors and 0 reported warnings, and it renders. Next: checkpoint 2 after S16.

## Checkpoint 2 (after S16a; file sha256 d60c143c…, 6,987 lines)

- Requested from the user 2026-12-18 (S16 step writer). The file is `apex/APEX_ULTIMATE.pine` at the S16 commit (identical to `apex/APEX_TESTS/phase5/snapshots/S16.pine`). Please paste it into the TradingView Pine Editor, add it to a chart and report: (a) every error, with its line; (b) every yellow warning; (c) whether the DOL target draws with the default settings.
- New since checkpoint 1 (S12 + S16a): M21 calibration (S12), the eight `alertcondition`s "APEX DOL new target" … "APEX new iFVG" (S16), one bundled `alert()` per bar close, the provisional sweep line, the eight toggles in the "Alerts" group (only "DOL target reached" ON by default), and the data-window plot "DOL side −1/0/+1 [K2·L4]". The S16 milestone (S16b: start-point parity runs) is still to come; it does not change the `.pine`.
- Also asked (brief item 44; STEP_LOG L5855-5860, the S5 review's EXE ladder): on a 1h chart with the Day Trading style, look at the bias table ("Bias Table" group, "Show Bias Table"; still ON in this build, R-106 turns it OFF by default with the 1-click "Classic DOL look" preset at a later step) and tell us what the EXE row shows (the build shows it N/A when EXE ≤ chart TF).
- No report yet.

## Compile checkpoint 2 (S16, commit 8f09bad)

- 2026-12-18 ~20:45 UTC: the user compiled the S16 file on fbcharts (Pine Script): **"No errors"**. Checkpoint 2 CLOSED.

## Checkpoint 3 (after S20, the release candidate; file sha256 3d5718de…, 7,542 lines; offline gate PASS 2026-12-23)

- **File updated 2026-12-23:** the file is `3d5718de30d63adc8c2f60c1c791d1a7a207db53ee0e8b45e25f5730293a0252`, 7,542 lines (`c48b7274…` plus R-162 a). Its offline gate passed. It replaces `1dc279c5…`, which the next line describes.
- **Timing (user, 2026-12-22, "only give final product"):** no file is sent for a trial compile. The user compiles the final file at delivery (Phase 7) and this checkpoint is done then. Until then TradingView's compiler has seen nothing after S16, and no document may call the compile passed.
- Requested from the user 2026-12-22 (S20b step writer; file and count updated by the S20b review the same day). The file is `apex/APEX_ULTIMATE.pine` at the commit "APEX Phase 5 S20b review fixes" (the same as `apex/APEX_TESTS/phase5/snapshots/S20.pine`; the S20b gate passed on it on 2026-12-22). Phase 6 claims nothing about TradingView until this checkpoint is done (BUILD_PLAN S20 "Acceptance").
- New since checkpoint 2 (S16): the hold on the shown target (S17), the Clean "DOL only" default with the Classic and Detailed views (S17, S18), the Debug view (S19), and the S20 hardening (the new header, every input hidden from the status line, the test hooks removed). 14 data-window plots and 8 `alertcondition`s; no test plot is left.
- **Checklist (do them in order; report what you see, with line numbers for any message):**
  1. **Compile.** Paste the file into the Pine Editor, save and add it to a chart. Report every red error and yellow warning, or "no errors". Watch for "too many local variables": the offline count is 943 top-level declarations against a limit of 1,000 variables per scope (the S16 file, 984, compiled; TradingView counts in its own way). Only this compile can tell. If it appears, report it; the fix is in the code.
  2. **Default chart.** 1h chart of NQ1! or ES1!, default settings: you should see only the DOL target (one line or box) and its label. Nothing else.
  3. **Phone width.** Shrink the window to phone width: the label's last line reads "not a trade signal".
  4. **Bar Replay.** Replay from about 200 bars back to the end. Compare the target and label with a fresh load. Report any bar where they differ.
  5. **One live alert.** Create the alert "APEX DOL new target". When it fires, compare its text with the chart after a reload.
  6. **Profiler.** 1m chart with about 20,000 bars: open the Pine Profiler and report the total time and the three slowest lines.
  7. **Reload.** Hover the target and note its "formed" time. Reload later (next day is best). A target that formed before the chart's first bar may change; that is expected (R-69). Report what changed.
  8. **Heikin-Ashi.** Switch to Heikin-Ashi: the target gives way to "● non-standard chart: DOL off; use standard candles or bars [L1]". Switch back: it returns.
  9. **Session history (R-112).** 1h chart, Display = Detailed: read the line about where session highs and lows start, with Opening Range Off and OR15, and again a day later.
  10. **Short ones (optional):** the EXE row of the Bias table on a 1h chart with Day Trading (expected "N/A"); whether any warning names `f_window` or `high[k]` / `low[k]` (none expected); on NQ1! whether the tooltip has the line "Continuous futures: use the chart's back-adjustment setting." (R-115); the value of `plot(array.median(array.from(1.0, na, 3.0)))` on any chart (PineTS gives 2; APEX does not depend on it).
  11. **Licence.** The file has no licence (STEP_LOG S0 D2). Tell us which one you want, if any.
- No report yet.

## Checkpoint after R-166 to R-168 (file sha256 f68ff75c…, 7795 lines)

- 2026-12-23: sent to the user as the finished file (market data panel, Neon look, PoT). Offline: validator 0 errors, lints PASS, 0 undeclared names, about 956 global names (an earlier file with 984 compiled). Not compiled on TradingView or in the chart app yet; the user was asked to report any red error.

## Checkpoint after R-169 (file sha256 7507418a…, 7,824 lines)

- The build before (`f68ff75c…`) loaded and ran in the user's chart app. This one has not been compiled on TradingView or in the chart app yet; the user is asked to report any red error.

## Checkpoint after R-170 (file sha256 69135d1d…)

- Not compiled on TradingView or in the chart app yet; the user is asked to report any red error.

## Checkpoint after R-171 (file sha256 c526d5f5…)

- Not compiled on TradingView or in the chart app yet; the user is asked to report any red error.
