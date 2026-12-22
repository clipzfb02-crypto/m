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
