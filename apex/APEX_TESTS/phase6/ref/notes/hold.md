# SUT-R: the shown-target hold (ARCH §20.2 R-142 … R-150) and M22 / M23 off (G13)

Written from ARCH and VALIDATION_PLAN DEV-73 … DEV-76 only. Code: `sutr_ranking._hold` (rule), `sutr_hold.py` (export),
`sutr_signal.reached_now` (class 9), `sutr_visual._outcome_text` (R-147 line), `sutr_liquidity._incumbents` (protection).
Tests: `tests/test_hold.py`; proof: `tests/hold_proof.py`.

## Readings

- **H-1 Class 9 words.** R-144 makes one hit rule for points and zones, but no ruling restates the alert's detail words
  ("filled to its midpoint" belonged to the old zone rule). SUT-R writes "traded through [L3]" for both. The Phase 5
  reference `phase5/ref/ref_s16_alerts.py` may still hold the old zone words.
- **H-2 `dolHit` is a key set** (AI-K28): the flag is kept under the frozen key (kind, keyTk, formT), so an object that
  leaves the registry and comes back under the same key is still "never shown again". A flag stored in the object would
  forget it. The two differ only on such a re-entry.
- **H-3 Hit price.** Step 1 tests `dolP1`, the near price stored at the end of the previous engine bar's E10, on the
  tick grid. An edge M06 moves at E3 of t (a Z4 crop) is first tested on t + 1. Equality is not a hit.
- **H-4 Skipped bars.** The window of step 1 is every bar since the previous engine bar (R-7, R-56), at most 500 back.
- **H-5 An object that moves from lqPool to imPark** has left the pool: cause 3 (removed), whatever its distance.
- **H-6 The margin** is compared with M17's operators: tv9 `round9(p_rival) >= round9(p_shown + 0.20)` by default, plain
  floats under `m17_compare` = "raw" (R-72).
- **H-7 A start after none** (cause 1) has no text in R-147; it ends an older "previous: …" line.
- **H-8 Classic says "swept"** where Clean says "reached" (BUILD_PLAN S18; R-144 "Classic shows Swept ✓"). R-147's own
  line has "reached" only.
- **H-9 `hid`, `nq`, `nk`** use the packing that `phase6/tools/hold_replay.py` and the S20 probe's header state. ARCH does
  not define one (R-50: no hash), so the exact key fields are exported beside them.
- **H-10 `t5 Pv pPrior` / `t5 Pv dAtr`** are na on a bar where the shown target of t−1 is no longer live in lqPool, because
  it has no d on that bar. The S20 probe reads the old object's reference instead, so SUT-P plots the last stored d and
  prior there. A parity comparison of these two fields must skip the bars on which the target left the pool.

## Options

- `m17_hold`: `"r142"` (default) or `"r19"` (the superseded side hold; VP RT-21 compares the two). `r19Side`, `_p czCh` and
  `_p czChSide` replay R-19 beside R-142 on every run, on the same T₊ / T₋. RT-21's R-19 arm needs its own run with
  `"r19"`: M04 protects the shown target, so the pools of the two rules can differ slightly.
- `legacy_m22_m23`: `False` (default, G13) or `True`. Off, steps E13 and E14 do not run and their record-only fields hold
  their defaults. No module of the 14-plot output reads them.
- `tests/r120_replay.py` runs both sides under `"r19"` unless the scenario names `m17_hold`: DEV-65's bars and the
  carry-over reading were written on R-19.

## Consumers outside this directory

- `36_APEX_ARCHITECTURE/checks/r142_dol_hold_sim.py` takes its R-19 baseline from SUT-R's `dolSide`. To reproduce its
  out file it now needs scenario `m17_hold` = "r19".
