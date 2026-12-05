# K6 pre-registration addendum: PD-T4 (cash-index open vs futures) and PD-T5 (spot ← futures direction)

Written 2026-12-04 ~20:00 UTC by R1b on the resumed attempt, **before** either test below was computed. Hash stored in
`out/prereg_addendum.sha256` right after writing.

What I had seen before writing this:
- every result in `RESULTS.md` (PD-T1..T3, EM, PA, MATH), including the MBT ← BTC row of PD-T1 (OOS R² rel own +0.0166)
  and the cross-correlations ρ(±1) of MBT/BTC (both positive);
- for SPX 1D: the date range (2026-01-15 → 2026-11-25 in the 2026 part), and one descriptive check per year of
  `open == previous close` (2005: 97% of days; 2015: 1.6%; 2020-2026: 0%) and of the median |open/prev close − 1|
  (2026: 29 bp). I have **not** compared SPX with ES at all.

Why these tests were added: the spec asks for "futures-leads-spot evidence" and "discovery around the open". The original
pre-registration had only futures/futures pairs plus MBT ← BTC. SPX daily (cash index) overlaps ES 1m for about 60 days.

## PD-T4 Does the cash index's daily OPEN reflect the overnight discovery that the futures already show?

- **Data:** SPX 1D (fields open, close; timestamps are the 09:30 ET session open), ES 1m `clean=True` 2026-01-20 → 2026-04-15.
- **Prices:** P_ES(d, hh:mm) = close of the ES 1m bar opening at hh:mm − 1 minute (the price "at" hh:mm). If that bar is
  missing the day is dropped for that checkpoint.
- **Days:** SPX trading day d with a previous SPX trading day d−1 (consecutive rows), both inside the ES window, and
  P_ES(d−1, 16:00) present.
- **Variables (log, in basis points):**
  - g_SPX(d) = ln(O_SPX,d / C_SPX,d−1): the cash index "gap";
  - g_ES(d, τ) = ln(P_ES(d, τ) / P_ES(d−1, 16:00)) for τ ∈ {09:25, 09:30, 09:31, 09:32, 09:35, 09:40, 09:45, 10:00};
  - c_SPX(d) = ln(C_SPX,d / C_SPX,d−1) and c_ES(d) = ln(P_ES(d, 16:00) / P_ES(d−1, 16:00)).
- **Statistics, for each τ:** OLS g_SPX = a + b·g_ES(τ); report b, R², the residual RMSE (bp) and the RMSE of the raw
  difference g_SPX − g_ES(τ) (bp). Day bootstrap (iid days, B = 2000, seed 20261204), 95% percentile CIs. Same for the
  close regression c_SPX on c_ES.
- **Predictions:**
  - **P23 (close is synchronous):** corr(c_SPX, c_ES) ≥ 0.98 and the slope's 95% CI lies inside [0.90, 1.10].
  - **P24 (stale cash open):** b at τ = 09:30 is < 1 and its 95% CI excludes 1. That is, this vendor's SPX daily open
    reflects only part of the overnight move the futures already show (component stocks that have not yet traded enter the
    first index value at their previous close).
  - **P25 (timing of the open print):** R²(τ) is largest at τ = 09:30 or 09:31 among the eight checkpoints.
- No claim about other vendors' SPX opens (TradingView's included) follows from this; it is one vendor's daily file.

## PD-T5 Spot ← futures at 1m (the reverse direction of the PD-T1 MBT ← BTC row)

- **Data and method:** exactly the PD-T1 `oos()` routine with a = BTC (Bitstamp spot 1m), b = MBT (CME Micro Bitcoin
  1m), BTC loaded 2026-02-20 → 2026-03-29, same synchronous grid, K = 5 own and cross lags, fit on H1 days and evaluate on
  H2 days. Also the PD-T1 cross-correlation table with the day-block bootstrap (B = 2000).
- **Prediction P26 (weak, exploratory):** OOS R² relative to own lags for BTC ← MBT is **smaller** than the +0.0166
  measured for MBT ← BTC. Reason: MBT is a thin micro contract with a 5-dollar tick, so its last-trade price is staler than
  Bitstamp's; error correction should run mostly from spot to futures in this pair. Bitstamp is not the dominant spot venue,
  so no conclusion about "futures vs the spot market as a whole" is drawn either way.
