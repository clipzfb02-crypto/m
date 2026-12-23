# Phase 7 draft texts (written 2026-12-23, before the merge; paste into the guide only after the merge confirms each result)

All numbers below come from shard 9's plugin/vpd report (past data; "design-in-sample", never "unseen data").

- **AC-15 (VP-D1 PASS), USER_GUIDE line 78, CHANGELOG 52.** "In our tests on past data, targets with a higher Draw Score were reached more often, on every market tested. Example, Bitcoin 1h, within 60 bars: lowest tenth of scores 42%, highest tenth 93%. The score did this about as well as distance alone would: it is mostly nearness." (The random control with the same distances reads 43% and 93%: say it.)
- **AC-12 (P6-F1 PASS) and AC-13 (VP-D4 FAIL in 2 cells), USER_GUIDE 174, CHANGELOG 36.** "In our tests on past data the range held about 77-80% of closes on most charts. On 5-minute ES and NQ with a 60-bar horizon, in volatile times, it held about 73%. On those charts it is marked provisional." Check the range over ALL passing cells in the merged report before writing it: the lowest passing cell with n_eff >= 25 is 0.744 (YM 5m H60), and pooled cells go down to 0.748 (ES 5m H120).
- **AC-4, AC-5, AC-7, AC-11, AC-16:** wait for the merge. AC-5: the side differs for a while after a later chart start (known, start-point rows FAIL): "load as much history as you can, and only compare charts that start on the same date". AC-16 stays "not checked on the real platform" until the user has done it.
- **The shown DOL itself (RT-21, report only, past data, default settings, horizon 60 bars), for the guide's "how often is it reached" and the final message.** Share of candles whose shown target was reached within the next 60 bars / share of shown targets that ended by being reached (not replaced or dropped) / changes per 100 bars:
  - Bitcoin 1h: 74% / 60% / 17. NQ 1h (3-year file): 79% / 62% / 18. ES 1h: 82% / 63% / 18.
  - NQ 5m (3-year file): 68% / 57% / 13. ES 5m: 69% / 58% / 13. Gold 5m: 70% / 56% / 14.
  - Lowest per-bar reach of all charts: Gold 1h 65% (small file, 487 bars). Highest: ES 1h 82%.
  - Say with it: past data, no promise, and near targets are reached often because they are near.
