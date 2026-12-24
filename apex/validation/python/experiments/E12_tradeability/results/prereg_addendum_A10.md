## A10. PRE-REGISTRATION ADDENDUM (written 2026-11-29 after the Part 3 result on the Part 3 datasets, before any trade outcome on the confirmation data)

Why: H3a failed with the opposite sign. TQ = (Rw - c)/(S + c) rises as the stop distance S shrinks, while the zero-edge cost drag -c/(S + c) gets worse as S shrinks. The cost channel that A0 expected is carried by CRR = c/S, not by TQ. This addendum pre-registers a confirmation test of the cost-to-risk gate on data that Part 3 never used.

Confirmation data (no Part 2 or Part 3 outcome was computed on it; Part 1 used it only as a CMR cross-check):
- Primary: NQ C1M 1m, 5m and 15m (CME 1m file, 2026-01-20 -> 2026-04-15; resampled; roll guard A6 and in-out guard D1). This is a different period from NQL (2022-12 -> 2025-12). Instruments NQ (primary) and MNQ (reported).
- Secondary (same period as the Part 3 C1M 5m/15m cells, different TF, so not independent): ES, YM, RTY, CL and GC C1M 1m.

Procedure (unchanged from A7 unless stated):
- Proxy P0 (random direction, seed 12, a grid every H = 12 bars from the first eligible bar), over the whole sample. No IS/OOS split is needed because the bands are fixed in advance.
- Engine A7 with the primary intrabar rule; BASE costs; primary swing stop (p = 3, buf = max(2 ticks, 0.10 ATR)); DOL target as in A5.
- CRR = c/S, with S = |C_t - stop| at the decision bar. Fixed bands (doc 17 defaults): OK CRR < 0.05; MARGINAL 0.05-0.10; POOR >= 0.10.

Hypotheses:
- **H3e (primary).** mean R_net(POOR) - mean R_net(OK) < 0, with the moving-block bootstrap 95% CI (blocks of 10 consecutive trades, 5,000 reps) excluding 0, in a cell with >= 30 trades in each of the two bands. **Supported** if it holds in >= 2 of the 3 NQ cells (1m, 5m, 15m).
- **H3f (calibration of the zero-edge cost drag, descriptive).** Within each band, the mean of the residual u = R_net + c/(S_e + c) (= R_gross * S_e/(S_e + c)) has a CI that includes 0. "Calibrated" if this holds in every band of every evaluable NQ cell. Otherwise the size and sign of the residual are reported.
- For the record: TQ terciles (cut points from the first 60% of the trades) on the same data. The expected sign is the Part 3 sign.
