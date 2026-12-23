# Checks before the first real compile (offline, no TradingView compile)

Build: `apex/APEX_ULTIMATE.pine`, sha256 c48b7274055e045cc8ddf9031f974bdcff992736ddac897b029e64bf617f63f4. Run on 2026-12-23.

| Check | Result | Control |
|---|---|---|
| Syntax, pynescript 0.3.0 through `dev-notes/tools/pine_parse.sh` (every top-level statement on its own) | 1,217 of 1,217 parsed, 0 FAIL | an unclosed or extra bracket, an unclosed string, a doubled operator and a missing `if` body are all rejected |
| Line wrapping, `wrap_check.py` | 136 continuation lines, 0 with a wrong indentation | `wrap_control.pine`: 1 hit, as planted |

Why the second one: neither pynescript nor the validator (0.4.3) reports a continuation line indented by a multiple of 4 spaces,
and the validator does not report an unclosed bracket either.

Not covered: types, argument lists and TradingView's own limits as TradingView applies them. Only the compile in the chart shows those.
