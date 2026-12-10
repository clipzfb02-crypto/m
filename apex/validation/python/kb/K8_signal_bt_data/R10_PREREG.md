# K8 red-team (R10) checks: pre-registration

Written 2026-12-10 by R10 (independent red team for K8), BEFORE any of the checks below was run. At this point the
author's T0-T4 had been re-run (bit-identical) and the three KB documents had been read; none of the quantities
below had been computed. SHA-256 of this file goes into `out/r10_prereg.sha256` before `r10_redteam.py` /
`r10_redteam_e16.py` run. Environments as in PREREG.md (apexvenv; venv_E16_setups for the E16 part).

## R1 Hand recomputation of the documents' formulas (identities; must hold exactly or to 3 significant digits)
- Zero-edge net expectancy: S = 10, D = 20, c = 1 -> E[R_net] = -c/S = -0.100; p* = (S + c)/(S + D) = 0.3667.
- BALANCED: S = 10, D = 20, delta = 4 -> P(hit) = 14/30, E[R] = 0.
- Up-crossing p_up(1, 0.95) = 0.030525; L(1) = 5.198; L(1.5) = 4.110 (SIGNAL §4.D).
- SPA_c threshold at T = 750: sqrt(2 ln ln 750) = 1.944; P(t > -1.944 | t ~ N(-0.1 sqrt 750, 1)) = 0.21 (BACKTESTING §6.E).
- MDE: n* (5m) = 2.20 (2.487 x 1.428 / 0.05)^2 = 11,088 +- 30; ATR decay bars for a 30.3% excess = 47 (DATA §5.E).
- Scaling factors (60/tf)^0.548: 5m 3.90, 15m 2.14, 4h 0.468 (DATA §5.D).

## R2 Why sd(z) is 0.62-0.75 (SIGNAL §4.E / T1b explanation)
Claim under test (the documents): "sd(z) is 0.62-0.75 because ATR14 exceeds sd(dC1) by a factor 1.05-1.26".
Arithmetic objection: 1/1.26-1/1.05 = 0.79-0.95, which does not reach 0.62-0.75.
Alternative (R10 hypothesis): ATR is a mean TRUE RANGE, which for a locally Brownian price exceeds the LOCAL sd of one-bar
close changes by about E[range]/sigma = 2 sqrt(2/pi) = 1.60 (continuous limit); the global ratio is pulled down by
volatility clustering. Measurements per T1 dataset: x_t = dC_t / ATR14_{t-1}; sd(x); VR20 = var(sum of 20 x)/(20 var x);
predicted sd(z) = sd(x) sqrt(VR20); the median local ratio ATR14_{t-1} / rolling-100 sd(dC) ending t-1.
Predictions: (a) sd(x) sqrt(VR20) within +-0.07 of sd(z) in >= 6 of 7 datasets; (b) median local ratio in [1.3, 1.8]
in >= 6 of 7; (c) Gaussian random walk with m sub-steps per bar: mean TR / sigma_bar in [1.3, 1.65] for m in {5, 60}.

## R3 Does the Gaussian run-length formula predict the real STATE/EDGE ratio? (SIGNAL §0 row 3)
For each T1 dataset at theta = 1: predicted ratio = [P(z >= theta) + P(z <= -theta)] / [p_up(u_b) + p_up(u_s)] with
standardised levels u_b = (theta - mean)/sd, u_s = (theta + mean)/sd, empirical rho; P(.) Gaussian at the same levels.
Prediction: predicted / empirical within [0.8, 1.25] in >= 5 of 7 datasets. Descriptive otherwise.

## R4 4-ATR GAP guard by timeframe at the 2026-03 switch (a subset of the KB's K8-X12, GAP-rule leg only)
Data: vendor ES, NQ, YM, RTY, MES, MNQ, MYM raw (unadjusted, clean=False) at 1m, 5m, 15m (1m-derived) and 1h (vendor),
switch 2026-03-15 22:00 UTC (confirmed tables). M2K (2026-03-08) is inside the post-hoc excluded window: reported, not
counted. Gap = O_i - C_{i-1} at the first bar at/after the switch; ATR = Wilder ATR14 at i-1 on the same timeframe.
Predictions (from DATA §5.D and K8-X12): GAP rule (|gap| > 4 ATR) fires on 5m for >= 75% of the 7 roots and on 1h for
<= 25%; observed 5m gap/ATR within a factor 2 of (1h gap/ATR) x 3.90 for >= 5 of 7 roots.

## R5 Design effect formula (BACKTESTING §6.D vs t2_rc_spa.py)
The documents and PREREG T2.5 write deff = n Var(cluster sums) / sum (x - xbar)^2; the code computes
sum_j S_j^2 / sum_i (x_i - xbar)^2. Prediction: the two differ by the factor n/J (trades per cluster day), so the written
form would be 15-160x larger than the code's 1.45-2.20; the code's form is the standard one.

## R6 Which variant attains White's RC maximum in each T2 cell (descriptive)
For each U1 cell (block 5): the variant with the largest raw daily mean (RC's argmax) and its t-ratio, next to the SPA
argmax (largest t). No prediction; used to check the documents' attribution of RC p-values to named variants.
