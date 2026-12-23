# Checks before the first real compile (offline, no TradingView compile)

Build: `apex/APEX_ULTIMATE.pine`, sha256 3d5718de30d63adc8c2f60c1c791d1a7a207db53ee0e8b45e25f5730293a0252. Both checks and the `wrap_control.pine` control were run on this file on 2026-12-23; the parser's own controls were run the same day, on pieces of the build before it (c48b7274…).

| Check | Result | Control |
|---|---|---|
| Syntax, pynescript 0.3.0 through `dev-notes/tools/pine_parse.sh` (every top-level statement on its own) | 1,217 of 1,217 parsed, 0 FAIL | an unclosed or extra bracket, an unclosed string, a doubled operator and a missing `if` body are all rejected |
| Line wrapping, `wrap_check.py` | 136 continuation lines, 0 with a wrong indentation | `wrap_control.pine`: 1 hit, as planted |

Why the second one: neither pynescript nor the validator (0.4.3) reports a continuation line indented by a multiple of 4 spaces,
and the validator does not report an unclosed bracket either.

Not covered: types, argument lists and TradingView's own limits as TradingView applies them. Only the compile in the chart shows those.
