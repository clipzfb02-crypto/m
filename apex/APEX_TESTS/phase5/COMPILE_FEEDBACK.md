# TradingView compile feedback (user checkpoints)

The user pastes `apex/APEX_ULTIMATE.pine` into the TradingView Pine Editor at the
milestone checkpoints (after S9, S14 and S20) and reports what TradingView says.
The offline toolchain cannot run the real TradingView compiler, so this file is the
only record of real-compiler results. The carry-forward briefer of each step reads it;
the next step writer fixes every OPEN item first and marks it FIXED with the commit.

Format: `- [OPEN|FIXED <commit>] <date UTC> · checkpoint <n> · file sha256 <prefix> · <message exactly as reported> · <line if given>`

## Checkpoint 1 (after S9; file sha256 48f87939…, 4,952 lines)

- Requested from the user 2026-12-11 ~12:15 UTC. No report yet.
