# K7 risk mathematics: pre-registration

Written 2026-12-04 09:20 UTC, before any data test was run. The SHA-256 of this file is stored in
`out/prereg.sha256`. Any later change is an addendum below the line "ADDENDA", dated, and never edits the text
above it.

Owner: R4c (risk mathematics). Code: this folder. Python: `$SP/apexvenv`. Loader: `apexdata.load(..., clean=True)`.
Costs: `apexstats.SPECS` + `cost_scenario` (E12 A3 BASE / LOW / STRESS). Seeds are fixed in each script.

## T0. Mathematical checks (closed forms vs exact numerics or Monte Carlo)

No data. Pass = every listed check within its tolerance; a failure is reported and the closed form is
either corrected or labelled "approximation, error x".

| ID | Closed form | Check | Tolerance |
|---|---|---|---|
| 0a | binary Kelly f* = p - q/b | numeric argmax of g(f) = p ln(1+fb) + q ln(1-f) | 1e-6 |
| 0b | fractional Kelly g(c f*) ~ (2c - c^2) g* | exact g on a grid of (p, b, c) | report the error |
| 0c | P(wealth ever <= x W0) = x^(2/c - 1) (GBM, fraction c of Kelly) | MC, fine time step | 2 pp |
| 0d | E[MDD] of driftless BM = sqrt(pi/2) sigma sqrt(T) | random walk, n = 10,000 steps | 2 % relative |
| 0e | infinite-horizon ruin of BM with drift: exp(-2 mu x / sigma^2); discrete bets: Lundberg root | MC | 3 pp or 15 % relative |
| 0f | finite-horizon first passage (reflection with drift) | MC | 2 pp |
| 0g | P(running max gains y before a drawdown of a) = exp(-y/m(a)), m(a) = sigma^2 (e^{2 mu a/sigma^2} - 1)/(2 mu) (m = a at mu = 0) | MC, continuous and discrete trades | 2 pp (continuous) |
| 0h | Cornish-Fisher quantile; domain |S| <= 2.485, K in [0, 8] at S = 0 | exact quantiles of Student t and skewed laws | report the error |
| 0i | Lo (2002) SR(q) = SR q / sqrt(q + 2 sum_{k=1}^{q-1} (q-k) rho_k) | MC with AR(1) returns | 3 % relative |
| 0j | downside deviation DD_T = sqrt(mean(min(r - T, 0)^2)) over ALL observations | numeric comparison with sd(negatives) | report |
| 0k | n equal-risk bets with pairwise rho: sd = sigma sqrt(n (1 + (n-1) rho)), n_eff = n/(1 + (n-1) rho) | MC | 1 % relative |
| 0l | PF and EV identities; sampling distribution of PF at zero edge | MC | report |
| 0m | integer-contract floor: realised risk fraction vs target | arithmetic | report |

## T1. "High win rate but negative EV" on real data

**Data** (`clean=True`): 1m NQL (2022-12-26 .. 2025-12-11), NQ, ES, YM, RTY, CL, GC (Jan-Apr 2026);
1h NQL (derived), NQ, ES, CL (2025-03/06 .. 2026-04), BTC (2015-01-01 .. 2026-11-29). Costs: NQL uses NQ's spec,
BTC uses `SPECS['BTC']` (12.5 bp round trip). GC 1h vendor file is not used (corrupted); GC enters on 1m only.

**Trade rule** (sequential, non-overlapping, no look-ahead):
- Decision at the close of bar t; ATR = Wilder ATR14 of bars <= t. Entry: market at O_{t+1}.
- Direction: primary = seeded coin flip (seed 7, drawn per trade); secondary = long-only and short-only.
- Target D = k ATR and stop S = m ATR from the entry price. Bars scanned from t+1 (entry bar included).
- Fills: a bar opening beyond the stop fills at its open (gap); a bar opening beyond the target fills at its
  open. If one bar touches both: primary rule STOP FIRST (conservative); sensitivity rule TARGET FIRST.
- Time exit at the close of bar t+H (H = 60 on 1m, 24 on 1h). The next decision is the exit bar.
- Costs: entry and stop/time exits are market fills; a target exit is a limit fill (`InstrumentSpec.side_cost`).
- Net R = (side (exit - entry) - cost_entry - cost_exit)/S (unit R = S, the O7 convention of the architecture).
  Gross R omits costs.

**Configurations** (k, m): C1 (0.25, 1.0), C2 (0.5, 1.5), C3 (0.5, 1.0), C4 (1.0, 1.0), C5 (2.0, 1.0).

**Outputs per cell** (dataset x config x direction rule x intrabar rule x cost scenario): n, win rate (net R > 0)
with Wilson CI, average net win, average net loss, mean gross R, mean net R with a stationary-bootstrap 95% CI
(mean block 10 trades, 2,000 resamples), break-even win rate BE = avgLoss/(avgWin + avgLoss), net profit factor,
the 1st/99th percentile of net R, and the same statistics in each chronological half.

**Hypotheses** (coin-flip direction, stop-first rule, BASE costs; a cell is evaluable when n >= 100):
- **H1 (headline).** In C1-C3 (R:R <= 0.5) every evaluable cell has a win rate >= 0.60, and mean net R < 0
  with the CI upper bound < 0 in >= 80% of evaluable cells. Supported only if the same holds (CI upper < 0) in
  both chronological halves for >= 70% of the evaluable cells.
- **H2 (mechanism).** In every evaluable C1-C3 cell the realised win rate is below the realised break-even win
  rate BE (equivalent to mean net R < 0 given the realised average win and loss).
- **H3 (costs are the margin).** Mean gross R under the TARGET-FIRST rule (the optimistic bound) has a CI
  that includes 0 or lies above it in >= 70% of evaluable C1-C3 cells, i.e. without costs and with the
  favourable intrabar assumption the bracket is near zero-edge; the negative net EV is then attributable to
  costs plus intrabar/gap asymmetry. Reported, not a pass/fail for H1.
- **H4 (tails).** On 1h cells, the 1st percentile of net R is below -(1 + c_R) - 0.10, i.e. gaps through the
  stop produce losses beyond the nominal 1R + costs, in >= 50% of evaluable 1h cells. Descriptive.

## T2. Monte Carlo: risk of ruin and drawdown distributions

**Representative statistics** (per trade, unit R = stop; costs included):
- S1 zero gross edge, R:R 2, CRR 0.05: win +1.95 R (p = 1/3), loss -1.05 R. E = -0.05 R.
- S2 zero gross edge, R:R 0.5, CRR 0.05: win +0.45 R (p = 2/3), loss -1.05 R. E = -0.05 R.
- S3 small positive edge, R:R 1.5: win +1.45 R, loss -1.05 R, p = 0.44. E = +0.05 R.
- S4 positive edge, R:R 1: win +0.95 R, loss -1.05 R, p = 0.575. E = +0.10 R.
- S5 empirical: stationary bootstrap (mean block 10) of the T1 C4 coin-flip BASE net-R sequences of NQL 1m and
  BTC 1h (includes gap tails).

**Sizing:** fixed fraction f of current equity, f in {0.5, 1, 2, 5}%; fixed dollar f E0; drawdown-aware
linear f E max(0, 1 - DD/0.25); Grossman-Zhou style risk = f (W - 0.8 M)/0.2 (floor at 80% of peak).
**Horizons:** N in {100, 250, 1000} trades. **Ruin events:** R1 equity <= 50% of start; R2 drawdown from peak
>= 20%. 20,000 paths per cell, seeded.

**Outputs:** P(R1), P(R2) with Wilson CIs; MDD p50/p90/p99 (% of peak); longest drawdown (trades) p50/p90;
P(equity_N < E0). Closed-form approximations (diffusion on log-wealth; reflection formula) are compared with MC.

**Kelly estimation error:** true (p, b) in {(0.55, 1) f* = 0.10, (0.5, 1) f* = 0, (1/3, 2) f* = 0}. Estimate p
from n_est in {50, 100, 250, 1000} trades, bet f = max(0, p_hat - q_hat/b) times c in {1, 0.5, 0.25} over 1,000
further trades; 20,000 paths. Report median log-growth per trade, P(final < initial), P(MDD >= 50%).
Pre-registered expectations: (K1) at n_est <= 100 the plug-in full-Kelly median growth is below the plug-in
half-Kelly median growth for (0.55, 1); (K2) for the zero-edge laws, P(f_hat > 0) is near 0.5 and every
positive bet has negative expected log growth.

**Martingale (doubling) illustration:** base risk 0.5% of E0, double after each loss, reset after a win, cap 6
doublings; R:R 1 with zero gross edge and CRR 0.05. Report the share of winning sessions vs mean outcome.

## T3. VaR and ES backtest on real daily returns

**Data:** SPX 1999-01-04 .. 2026-11-25; BTC (Bitstamp, UTC days) 2015-01-01 .. 2026-11-29; IXIC 1999-2018
(second equity series); NQL 2022-12 .. 2025-12 (short). Close-to-close log returns.
**Forecast:** for day t, every estimate uses returns t-W .. t-1 only; W in {250, 500}.
**Positions:** long (loss = -r) and short (loss = +r).
**Methods:** HS (empirical quantile, linear interpolation); Normal (sample mean, sd); Cornish-Fisher (sample
skewness and excess kurtosis; days whose parameters fall outside the CF domain are counted and the formula is
still applied); EWMA-Normal (lambda 0.94, zero mean); FHS (EWMA-standardised residuals of the window, rescaled
by today's EWMA sigma). Levels 95% and 99%; ES at 97.5% (HS: mean loss beyond the VaR; Normal: closed form;
CF and FHS: tail average of the quantile function on a 200-point grid).
**Tests:** Kupiec POF (chi2(1)), Christoffersen independence (chi2(1)) and conditional coverage (chi2(2)).
ES: mean of realised loss / predicted ES on 97.5%-VaR exceedance days, with a stationary-bootstrap CI.
Reported on the full sample and each chronological third.
**Hypotheses:**
- V1: Normal 99% VaR exceeds 1% (Kupiec rejects at 5%) for the long loss on SPX and on BTC.
- V2: at 99%, HS and CF have a smaller |exceedance rate - 1%| than Normal in >= 2 of 3 long series (SPX, IXIC,
  BTC).
- V3: on SPX at 95% and 99%, every static-window method (HS, Normal, CF) rejects independence at 5%, and both
  EWMA methods have a higher Christoffersen p-value than every static method.
- V4: Normal ES_97.5 under-predicts realised tail loss (ratio > 1, CI excluding 1) on SPX and BTC long.

## T4. Sharpe, Sortino and Calmar pitfalls on real data (descriptive)

- 4a Overlapping trades: NQL 1m, long-only entries at every 5th minute, each held 60 one-minute bars (exit at
  the close of the 60th bar; a trade is skipped if its window contains a gap of more than 5 minutes). Naive
  SR = mean/sd of per-trade returns x sqrt(trades per year) vs the SR of the book's daily P&L x sqrt(252),
  where the book holds every open trade with equal notional. Expectation: naive/true near sqrt(12) = 3.46.
- 4b Bar-frequency annualisation: SR of NQL buy-and-hold from 1m, 1h and daily returns, each x sqrt(observed
  bars per year), and Lo's correction with the estimated autocorrelations (q = bars per day). Also the factor
  error from using a 6.5-hour (RTH) bar count on a 23-hour series, and 365 vs 252 days on BTC.
- 4c Sortino: target 0; proper downside deviation (all N in the denominator) vs sd of negative returns vs
  semideviation below the mean, on SPX and BTC daily.
- 4d Calmar: SPX buy-and-hold annualised return / MDD on rolling 36-month windows vs the full sample.

## T5. Correlated risk on real data

- 5a Correlation matrix of 1h log returns (NQ, ES, YM, RTY, CL, GC on their common 2026 window; NQ, ES, CL on
  2025-06 .. 2026-04); n_eff for equal-risk same-direction positions.
- 5b Exceedance correlation (Longin-Solnik style): corr of (r1, r2) on observations with both returns below
  -q sd (joint down) and both above +q sd, q in {0.5, 1.0}, vs the same statistic for a bivariate normal with the
  same correlation (simulated, 200,000 draws). NQ/ES 1h; SPX/BTC daily (2015 .. 2026, common dates).
- 5c Joint stop-outs: one coin flip (seed 11) sets the SAME direction for NQ and ES; simultaneous brackets at
  1 ATR stop and 1 ATR target, H = 24, 1h, stop-first rule, entries every 24 bars. Report P(both stopped),
  P(ES stopped | NQ stopped) and the 99% VaR/ES of the two-position sum vs the sum under independence
  (resampled pairs). Expectation: P(ES stopped | NQ stopped) >= 0.80.

---
ADDENDA

**Addendum A1 (2026-12-04 09:33 UTC, before any T1-T5 data run).** Computation only, no change of definitions
or hypotheses. (1) The stationary bootstrap of a mean is computed with `k7lib.fast_stationary_mean_ci` (exact
Politis-Romano resampling via circular prefix sums; checked against `apexstats.bootstrap_mean_ci` on an AR(1)
sample of 30,000: CI (-0.0276, 0.0027) vs (-0.0276, 0.0032)), because the library routine takes about 100 s at
n = 300,000. (2) Secondary T1 cells (LOW/STRESS costs, long-only/short-only, target-first) report a
Newey-West HAC 95% CI of the mean instead of the bootstrap; the primary hypothesis cells (coin flip, stop first,
BASE, full sample and halves) keep the stationary bootstrap.
