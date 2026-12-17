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
