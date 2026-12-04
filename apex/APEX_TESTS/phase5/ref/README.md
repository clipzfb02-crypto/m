# Python parity references (BUILD_PLAN process rule 6)

A test-support agent, never touching `apex/APEX_ULTIMATE.pine`, prepares here the independent Python references
that a later step's behavioural acceptance compares against. The list below is the one in BUILD_PLAN §3
("Parallel work that never touches the `.pine`"), plus the two references named in the S3 and S4 cards; the step
card is authoritative for what each comparison checks.

| Step | Reference (as named in BUILD_PLAN) |
|---|---|
| S3 | Python RMA reference for `atr14`, `atr100`, `lvr` built on `apexdata.py` (S3 card) |
| S4 | Python session-aggregated D/W/M highs and lows, data-lab files, `--agg session` (S4 card) |
| S5 | E7 |
| S6 | E8 |
| S9 | E4 / E1 |
| S11 | E1 |
| S12 | probe brute force |
| S13 | E12 |
| S15 | O7 re-simulation |

Each reference records its inputs' SHA-256 and the exact command that produced it. Python runs use the venv named
in the Phase 5 task (`apexvenv` in the session scratchpad) with `python -I`.
