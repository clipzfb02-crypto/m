"""apexstats: the APEX ULTIMATE validation statistics library.

This module is the shared statistical toolkit for every APEX experiment (spec sections 15, 16 and 20).
It depends only on numpy, pandas and scipy.

Conventions:
- Arrays are time-ordered, oldest first. Index ``t`` is a bar.
- "Decision at bar t" means bar t's close is known and nothing later is used.
- Fills happen at ``open[t + 1]`` or later. See ``backtest``.
- Sharpe ratios are per observation (not annualised) unless ``periods_per_year`` is given.
- Kurtosis is RAW kurtosis (a normal distribution has 3), as in Bailey & Lopez de Prado.
- Skewness and kurtosis use the biased moment estimators (``scipy.stats.skew(bias=True)``).
- Random number generation: every random function takes ``rng``, which is a seed or a ``numpy.random.Generator``.

Sections:
1. Proportions: ``wilson_ci``, ``binomial_test``.
2. Bootstrap:
   - ``stationary_bootstrap_indices``, ``circular_block_bootstrap_indices``, ``moving_block_bootstrap_indices``;
   - ``optimal_block_length``, ``block_bootstrap``, ``bootstrap_mean_ci``, ``bootstrap_sharpe_ci``, ``bootstrap_mean_test``.
3. HAC and forecast comparison: ``autocovariances``, ``newey_west_lrv``, ``hac_mean_test``, ``diebold_mariano``.
4. Probability scoring:
   - ``brier_score``, ``brier_decomposition`` (Murphy), ``brier_skill_score``, ``log_loss``;
   - ``reliability_table``, ``expected_calibration_error``, ``calibration_slope``.
5. Classification: ``confusion_metrics`` (precision, recall, FPR and more, with Wilson CIs).
6. Sharpe family:
   - ``sharpe_ratio``, ``sharpe_se``, ``probabilistic_sharpe_ratio``, ``psr_from_returns``;
   - ``expected_max_sharpe``, ``deflated_sharpe_ratio``, ``deflated_sharpe_from_trials``;
   - ``effective_number_of_trials``, ``min_track_record_length``.
7. Backtest overfitting: ``pbo_cscv`` (Bailey, Borwein, Lopez de Prado & Zhu 2017).
8. Multiple testing: ``holm``, ``benjamini_hochberg`` (BH and BY).
9. Splitting: ``walk_forward_splits``, ``purged_kfold_splits``, ``purge_embargo``.
10. Backtest engine: ``InstrumentSpec``, ``SPECS``, ``cost_scenario``, ``backtest``, ``backtest_df``, ``trade_summary``.
11. Labelling:
    - ``atr``, ``first_passage``, ``first_passage_at``, ``forward_excursion``;
    - ``hit_rate_by_distance``, ``distance_matched_random_levels``.

The validation evidence for every function is in ``apex/research/experiments/E5_statslib.md``.
The tests are in ``test_apexstats.py``.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field, replace
from typing import Callable, Iterable, Sequence

import numpy as np
import pandas as pd
from scipy import stats as _st

__all__ = [
    "wilson_ci", "binomial_test",
    "stationary_bootstrap_indices", "circular_block_bootstrap_indices", "moving_block_bootstrap_indices",
    "bootstrap_indices", "optimal_block_length", "BootstrapResult", "block_bootstrap", "bootstrap_mean_ci",
    "bootstrap_sharpe_ci", "bootstrap_mean_test",
    "autocovariances", "nw_lags", "andrews_lags", "newey_west_lrv", "hac_mean_test", "diebold_mariano",
    "brier_score", "brier_decomposition", "brier_skill_score", "log_loss", "reliability_table",
    "expected_calibration_error", "calibration_slope",
    "confusion_metrics",
    "sample_skew_kurt", "sharpe_ratio", "sharpe_se", "probabilistic_sharpe_ratio", "psr_from_returns",
    "expected_max_sharpe", "deflated_sharpe_ratio", "deflated_sharpe_from_trials",
    "effective_number_of_trials", "min_track_record_length",
    "pbo_cscv",
    "holm", "benjamini_hochberg",
    "Fold", "walk_forward_splits", "purged_kfold_splits", "purge_embargo",
    "InstrumentSpec", "SPECS", "cost_scenario", "BacktestResult", "backtest", "backtest_df", "trade_summary",
    "max_drawdown",
    "atr", "first_passage", "first_passage_at", "forward_excursion", "hit_rate_by_distance",
    "distance_matched_random_levels",
]

EULER_GAMMA = 0.5772156649015329


def _rng(rng) -> np.random.Generator:
    return rng if isinstance(rng, np.random.Generator) else np.random.default_rng(rng)


def _as1d(x, name="x") -> np.ndarray:
    a = np.asarray(x, dtype=float)
    if a.ndim != 1:
        raise ValueError(f"{name} must be 1-D, got shape {a.shape}")
    return a


def _scalarize(a):
    a = np.asarray(a)
    return a.item() if a.ndim == 0 else a


# =====================================================================================================
# 1. Proportions
# =====================================================================================================
def wilson_ci(k, n, alpha: float = 0.05, deff: float = 1.0):
    """Wilson score interval for a binomial proportion.

    Parameters
    ----------
    k, n : scalars or arrays
        The successes and trials.
    alpha : float
        Two-sided level. 0.05 gives a 95% interval.
    deff : float
        The design effect (variance inflation from overlap or clustering).
        The interval is computed on (k/deff, n/deff), the Kish effective sample.
        Estimate deff, for example, as (block-bootstrap SE / iid SE)^2.

    Returns
    -------
    (lo, hi)
        Floats or arrays. The result is NaN where n == 0.

    Formula
    -------
    centre = (p + z^2/(2n)) / (1 + z^2/n)
    half   = z * sqrt(p(1-p)/n + z^2/(4n^2)) / (1 + z^2/n)
    """
    k = np.asarray(k, dtype=float)
    n = np.asarray(n, dtype=float)
    if deff != 1.0:
        if deff <= 0:
            raise ValueError("deff must be > 0")
        k = k / deff
        n = n / deff
    z = _st.norm.isf(alpha / 2.0)
    z2 = z * z
    with np.errstate(invalid="ignore", divide="ignore"):
        p = k / n
        denom = 1.0 + z2 / n
        centre = (p + z2 / (2.0 * n)) / denom
        half = z * np.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / denom
        lo = np.where(n > 0, centre - half, np.nan)
        hi = np.where(n > 0, centre + half, np.nan)
    return _scalarize(lo), _scalarize(hi)


def binomial_test(k: int, n: int, p0: float, alternative: str = "two-sided") -> float:
    """Exact binomial test p-value of k successes in n trials against the rate p0 (a thin scipy wrapper)."""
    return float(_st.binomtest(int(k), int(n), p0, alternative=alternative).pvalue)


# =====================================================================================================
# 2. Bootstrap
# =====================================================================================================
def stationary_bootstrap_indices(n: int, mean_block: float, n_boot: int, rng=None) -> np.ndarray:
    """Politis & Romano (1994) stationary-bootstrap index matrix of shape (n_boot, n).

    Blocks have geometric length with mean ``mean_block`` (p = 1/mean_block) and wrap circularly.
    ``mean_block = 1`` gives the iid bootstrap.
    """
    if mean_block < 1:
        raise ValueError("mean_block must be >= 1")
    g = _rng(rng)
    p = 1.0 / float(mean_block)
    starts = g.integers(0, n, size=(n_boot, n))
    jump = g.random((n_boot, n)) < p
    jump[:, 0] = True
    pos = np.arange(n)
    last = np.where(jump, pos, 0)
    np.maximum.accumulate(last, axis=1, out=last)
    return (np.take_along_axis(starts, last, axis=1) + (pos - last)) % n


def circular_block_bootstrap_indices(n: int, block: int, n_boot: int, rng=None) -> np.ndarray:
    """Circular block bootstrap (Politis & Romano 1992): fixed-length blocks that wrap circularly.

    Returns an index matrix of shape (n_boot, n).
    """
    b = int(max(1, round(block)))
    g = _rng(rng)
    nb = -(-n // b)
    starts = g.integers(0, n, size=(n_boot, nb))
    idx = (starts[:, :, None] + np.arange(b)[None, None, :]).reshape(n_boot, nb * b)[:, :n]
    return idx % n


def moving_block_bootstrap_indices(n: int, block: int, n_boot: int, rng=None) -> np.ndarray:
    """Moving (non-circular) block bootstrap of Kunsch (1989): block starts are uniform on [0, n - block]."""
    b = int(max(1, min(round(block), n)))
    g = _rng(rng)
    nb = -(-n // b)
    starts = g.integers(0, n - b + 1, size=(n_boot, nb))
    return (starts[:, :, None] + np.arange(b)[None, None, :]).reshape(n_boot, nb * b)[:, :n]


def bootstrap_indices(n: int, n_boot: int, method: str = "stationary", block: float = 1.0, rng=None) -> np.ndarray:
    """Dispatch to an index generator. ``method`` is one of 'stationary', 'circular', 'moving' or 'iid'."""
    if method == "stationary":
        return stationary_bootstrap_indices(n, block, n_boot, rng)
    if method == "circular":
        return circular_block_bootstrap_indices(n, int(round(block)), n_boot, rng)
    if method == "moving":
        return moving_block_bootstrap_indices(n, int(round(block)), n_boot, rng)
    if method == "iid":
        return _rng(rng).integers(0, n, size=(n_boot, n))
    raise ValueError(f"unknown bootstrap method {method!r}")


def optimal_block_length(x) -> dict:
    """Politis & White (2004) automatic block length, with the Patton, Politis & White (2009) correction.

    Steps:
    - Autocorrelations rho_k use the full-sample autocovariances gamma_k = n^-1 sum (x_t - xbar)(x_{t-k} - xbar).
    - K_N = max(5, sqrt(log10 n)) and m_max = ceil(sqrt(n)) + K_N. The band is c * sqrt(log10(n)/n) with c = 2.
    - m_hat is the first lag that starts a run of K_N consecutive autocorrelations inside the band.
      If there is no such run, m_hat is the last lag outside the band. Then M = min(2*m_hat, m_max).
    - The flat-top window is lam(s) = 1 for |s| <= 1/2, 2(1 - |s|) for 1/2 < |s| <= 1, and 0 otherwise.
    - G = sum_{|k|<=M} lam(k/M) |k| gamma_k and g0 = sum_{|k|<=M} lam(k/M) gamma_k.
    - D_SB = 2 g0^2 and D_CB = (4/3) g0^2.
    - b = (2 G^2 / D)^(1/3) n^(1/3), capped at b_max = ceil(min(3 sqrt(n), n/3)).

    Returns
    -------
    dict
        'stationary' (the mean block length for the stationary bootstrap), 'circular', 'M' and 'm_hat'.
    """
    a = _as1d(x)
    a = a[np.isfinite(a)]
    n = a.size
    if n < 11:
        raise ValueError("need at least 11 observations")
    k_n = max(5, int(math.ceil(math.sqrt(math.log10(n)))))
    m_max = int(math.ceil(math.sqrt(n))) + k_n
    b_max = math.ceil(min(3.0 * math.sqrt(n), n / 3.0))
    c = 2.0
    acv = autocovariances(a, m_max)
    if not acv[0] > 0:  # constant series: no dependence to model (E5 R10 fix D2; it used to divide by zero)
        return {"stationary": 1.0, "circular": 1.0, "M": 0, "m_hat": 0}
    rho = acv[1:] / acv[0]
    band = c * math.sqrt(math.log10(n) / n)
    insig = np.abs(rho) < band
    m_hat = None
    for m in range(1, m_max - k_n + 2):
        if insig[m - 1:m - 1 + k_n].all():
            m_hat = m
            break
    if m_hat is None:
        sig = np.flatnonzero(~insig)
        m_hat = int(sig[-1] + 1) if sig.size else 1
    M = min(2 * m_hat, m_max)
    k = np.arange(-M, M + 1)
    s = np.abs(k) / M
    lam = np.where(s <= 0.5, 1.0, np.where(s <= 1.0, 2.0 * (1.0 - s), 0.0))
    g_k = acv[np.abs(k)]
    G = float(np.sum(lam * np.abs(k) * g_k))
    g0 = float(np.sum(lam * g_k))
    d_sb = 2.0 * g0 ** 2
    d_cb = (4.0 / 3.0) * g0 ** 2
    if not d_sb > 0:
        return {"stationary": 1.0, "circular": 1.0, "M": M, "m_hat": m_hat}
    b_sb = (2.0 * G ** 2 / d_sb) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
    b_cb = (2.0 * G ** 2 / d_cb) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
    return {"stationary": float(min(b_sb, b_max)), "circular": float(min(b_cb, b_max)), "M": M, "m_hat": m_hat}


@dataclass
class BootstrapResult:
    estimate: float | np.ndarray
    se: float | np.ndarray
    ci_low: float | np.ndarray
    ci_high: float | np.ndarray
    alpha: float
    method: str
    block: float
    n_boot: int
    ci_type: str
    distribution: np.ndarray = field(repr=False)

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if k != "distribution"}


def _sharpe_rows(a: np.ndarray, axis: int = -1) -> np.ndarray:
    m = a.mean(axis=axis)
    s = a.std(axis=axis, ddof=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return m / s


def block_bootstrap(data, statistic="mean", n_boot: int = 2000, method: str = "stationary", block=None,
                    alpha: float = 0.05, ci: str = "percentile", rng=None, vectorized: bool = False,
                    max_cells: int = 4_000_000) -> BootstrapResult:
    """Dependent-data bootstrap of any statistic.

    Parameters
    ----------
    data : array (n,) or (n, k)
        Rows are time. With a 2-D array the rows are resampled jointly, which keeps paired series aligned
        (for example forecast and outcome).
    statistic : 'mean', 'sharpe' or a callable
        A callable gets the resampled data, with the same shape as ``data``, and returns a scalar or 1-D array.
        With ``vectorized=True`` it gets a batch of shape (b, n[, k]) and must return shape (b,) or (b, m).
    method : 'stationary', 'circular', 'moving' or 'iid'
    block : number or None
        The (mean) block length. If None, it is estimated with ``optimal_block_length`` on the first column.
    ci : 'percentile', 'basic' or 'normal'
    max_cells : int
        A memory cap. The resamples are generated in chunks of at most this many index cells.
    """
    x = np.asarray(data, dtype=float)
    n = x.shape[0]
    g = _rng(rng)
    if method == "iid":
        block = 1.0
    elif block is None:
        col = x if x.ndim == 1 else x[:, 0]
        block = optimal_block_length(col)[method if method in ("stationary", "circular") else "circular"]
        block = max(1.0, block)
    if isinstance(statistic, str):
        if statistic == "mean":
            fn = lambda arr: arr.mean(axis=1)  # noqa: E731
        elif statistic == "sharpe":
            fn = lambda arr: _sharpe_rows(arr, axis=1)  # noqa: E731
        else:
            raise ValueError(f"unknown statistic {statistic!r}")
        est = fn(x[None, ...])[0]
        batch_fn = fn
    else:
        est = np.asarray(statistic(x[None, ...])[0] if vectorized else statistic(x), dtype=float)
        if vectorized:
            batch_fn = statistic
        else:
            batch_fn = lambda arr: np.stack([np.asarray(statistic(r), dtype=float) for r in arr])  # noqa: E731
    chunk = max(1, int(max_cells // max(1, n)))
    out = []
    done = 0
    while done < n_boot:
        b = min(chunk, n_boot - done)
        idx = bootstrap_indices(n, b, method, block, g)
        out.append(np.asarray(batch_fn(x[idx]), dtype=float))
        done += b
    dist = np.concatenate(out, axis=0)
    est = np.asarray(est, dtype=float)
    se = np.nanstd(dist, axis=0, ddof=1)
    q_lo, q_hi = np.nanquantile(dist, [alpha / 2.0, 1.0 - alpha / 2.0], axis=0)
    if ci == "percentile":
        lo, hi = q_lo, q_hi
    elif ci == "basic":
        lo, hi = 2 * est - q_hi, 2 * est - q_lo
    elif ci == "normal":
        z = _st.norm.isf(alpha / 2.0)
        lo, hi = est - z * se, est + z * se
    else:
        raise ValueError(f"unknown ci {ci!r}")
    return BootstrapResult(_scalarize(est), _scalarize(se), _scalarize(lo), _scalarize(hi), alpha, method,
                           float(block), int(n_boot), ci, dist)


def bootstrap_mean_ci(x, n_boot: int = 2000, method: str = "stationary", block=None, alpha: float = 0.05,
                      rng=None, ci: str = "percentile") -> BootstrapResult:
    """A block-bootstrap CI of the mean of x. NaNs are dropped first, which breaks contiguity where they sit."""
    a = _as1d(x)
    a = a[np.isfinite(a)]
    return block_bootstrap(a, "mean", n_boot, method, block, alpha, ci, rng)


def bootstrap_sharpe_ci(x, n_boot: int = 2000, method: str = "stationary", block=None, alpha: float = 0.05,
                        rng=None, ci: str = "percentile") -> BootstrapResult:
    """A block-bootstrap CI of the per-observation Sharpe ratio mean/sd (ddof = 1)."""
    a = _as1d(x)
    a = a[np.isfinite(a)]
    return block_bootstrap(a, "sharpe", n_boot, method, block, alpha, ci, rng)


def bootstrap_mean_test(x, mu0: float = 0.0, n_boot: int = 2000, method: str = "stationary", block=None,
                        alternative: str = "two-sided", rng=None) -> dict:
    """A block-bootstrap test of H0: E[x] = mu0, using the bootstrap distribution centred at the estimate.

    The p-value is (1 + #{|m*_b - m| >= |m - mu0|}) / (B + 1) for the two-sided test.
    'greater' tests H1: mean > mu0, and 'less' tests H1: mean < mu0.
    """
    r = bootstrap_mean_ci(x, n_boot, method, block, 0.05, rng)
    m = float(r.estimate)
    dev = r.distribution - m
    obs = m - mu0
    if alternative == "two-sided":
        cnt = np.sum(np.abs(dev) >= abs(obs))
    elif alternative == "greater":
        cnt = np.sum(dev >= obs)
    elif alternative == "less":
        cnt = np.sum(dev <= obs)
    else:
        raise ValueError(alternative)
    return {"mean": m, "p_value": float((1 + cnt) / (n_boot + 1)), "se": float(r.se), "block": r.block,
            "n": int(np.isfinite(_as1d(x)).sum())}


# =====================================================================================================
# 3. HAC long-run variance, HAC mean test, Diebold-Mariano
# =====================================================================================================
def autocovariances(x, max_lag: int) -> np.ndarray:
    """gamma_k = n^-1 sum_{t>k} (x_t - xbar)(x_{t-k} - xbar) for k = 0..max_lag (biased, full-sample)."""
    a = _as1d(x)
    a = a - a.mean()
    n = a.size
    max_lag = int(min(max_lag, n - 1))
    out = np.empty(max_lag + 1)
    for k in range(max_lag + 1):
        out[k] = np.dot(a[k:], a[:n - k]) / n
    return out


def nw_lags(n: int) -> int:
    """Newey & West (1994) rule of thumb: floor(4 (n/100)^(2/9))."""
    return int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))


def andrews_lags(x) -> int:
    """Andrews (1991) AR(1) plug-in bandwidth for the Bartlett kernel.

    S = 1.1447 (alpha n)^(1/3) with alpha = 4 rho^2 / ((1 - rho)^2 (1 + rho)^2). Returns floor(S) lags.
    rho is clipped to +-0.97.
    """
    a = _as1d(x)
    a = a - a.mean()
    rho = float(np.dot(a[1:], a[:-1]) / np.dot(a, a))
    rho = max(-0.97, min(0.97, rho))
    alpha = 4.0 * rho ** 2 / ((1.0 - rho) ** 2 * (1.0 + rho) ** 2)
    return int(math.floor(1.1447 * (alpha * a.size) ** (1.0 / 3.0)))


def newey_west_lrv(x, lags=None, kernel: str = "bartlett") -> float:
    """Long-run variance Omega = gamma_0 + 2 sum_{j=1..L} w_j gamma_j of a series.

    Var(mean) is approximately Omega / n.

    Parameters
    ----------
    lags : int, None, 'nw94' or 'andrews'
        None is the same as 'nw94'.
    kernel : 'bartlett' or 'uniform'
        'bartlett' is Newey-West, with w_j = 1 - j/(L+1); the result is always >= 0.
        'uniform' uses w_j = 1, the truncated kernel of the original Diebold-Mariano; the result can be negative.
    """
    a = _as1d(x)
    if lags is None or lags == "nw94":
        L = nw_lags(a.size)
    elif lags == "andrews":
        L = andrews_lags(a)
    else:
        L = int(lags)
    g = autocovariances(a, L)
    L = g.size - 1
    j = np.arange(1, L + 1)
    if kernel == "bartlett":
        w = 1.0 - j / (L + 1.0)
    elif kernel == "uniform":
        w = np.ones(L)
    else:
        raise ValueError(f"unknown kernel {kernel!r}")
    return float(g[0] + 2.0 * np.sum(w * g[1:]))


def hac_mean_test(x, mu0: float = 0.0, lags=None, kernel: str = "bartlett") -> dict:
    """A t-test of H0: E[x] = mu0 with a Newey-West standard error. Two-sided normal p-value."""
    a = _as1d(x)
    a = a[np.isfinite(a)]
    n = a.size
    lrv = newey_west_lrv(a, lags, kernel)
    se = math.sqrt(max(lrv, 0.0) / n)
    t = (a.mean() - mu0) / se if se > 0 else np.nan
    return {"mean": float(a.mean()), "se": se, "t": float(t), "p_value": float(2 * _st.norm.sf(abs(t))), "n": n,
            "lrv": lrv}


def diebold_mariano(e1, e2, h: int = 1, loss="squared", lags=None, kernel: str = "bartlett", hln: bool = True,
                    alternative: str = "two-sided") -> dict:
    """The Diebold & Mariano (1995) test of equal predictive accuracy.

    The loss differential is d_t = L(e1_t) - L(e2_t). DM = mean(d) / sqrt(Omega_hat / T), where Omega_hat is
    the HAC long-run variance of d.

    Parameters
    ----------
    e1, e2 : arrays
        Forecast errors, or losses if loss='none'.
    h : int
        Forecast horizon. Under optimal h-step forecasts d is MA(h-1).
    loss : 'squared', 'absolute', 'none' or a callable
        A callable maps errors to losses. 'none' means e1 and e2 are already losses (e.g. Brier contributions).
    lags : int, None, 'nw94' or 'andrews'
        The default (None) is h-1 for the uniform kernel, and max(h-1, nw94(T)) for the Bartlett kernel.
    kernel : 'bartlett' or 'uniform'
        'bartlett' is the Newey-West HAC (the default, always >= 0).
        'uniform' is the original DM truncated kernel. If its variance is <= 0, the function falls back to
        Bartlett with the same lags and sets 'fallback'.
    hln : bool
        Apply the Harvey, Leybourne & Newbold (1997) small-sample correction:
        DM * sqrt((T + 1 - 2h + h(h-1)/T) / T), with Student-t(T-1) p-values. Without it, normal p-values.
    alternative : 'two-sided', 'less' or 'greater'
        'less' tests H1: E[d] < 0 (model 1 more accurate). 'greater' tests H1: E[d] > 0 (model 2 more accurate).

    Returns
    -------
    dict
        stat, p_value, mean_d, lrv, lags, n, kernel_used, fallback.

    Note (measured in E5_statslib.md, T7d)
    -------------------------------------
    With overlapping h-step targets, d is MA(h-1) or worse, and the Bartlett kernel's slow convergence makes
    the test over-reject.

    Nominal 5% size at h = 5, T = 500, 2000 MC:
    - Bartlett with the default lags = max(h-1, nw94) = 5: 0.102;
    - Bartlett with lags = 4h = 20: 0.070;
    - uniform kernel with h-1 lags + HLN: 0.0525.

    For h > 1, pass kernel='uniform', or block-bootstrap d with ``bootstrap_mean_test``.
    For h = 1 the default size was 0.0505 (T = 250).
    """
    a1 = np.asarray(e1, dtype=float)
    a2 = np.asarray(e2, dtype=float)
    if a1.shape != a2.shape:
        raise ValueError("e1 and e2 must have the same shape")
    if callable(loss):
        d = loss(a1) - loss(a2)
    elif loss == "squared":
        d = a1 ** 2 - a2 ** 2
    elif loss == "absolute":
        d = np.abs(a1) - np.abs(a2)
    elif loss == "none":
        d = a1 - a2
    else:
        raise ValueError(f"unknown loss {loss!r}")
    d = d[np.isfinite(d)]
    T = d.size
    if lags is None:
        L = h - 1 if kernel == "uniform" else max(h - 1, nw_lags(T))
    elif lags == "nw94":
        L = nw_lags(T)
    elif lags == "andrews":
        L = andrews_lags(d)
    else:
        L = int(lags)
    lrv = newey_west_lrv(d, L, kernel)
    used = kernel
    fallback = False
    if lrv <= 0:
        lrv = newey_west_lrv(d, L, "bartlett")
        used = "bartlett"
        fallback = True
    stat = d.mean() / math.sqrt(lrv / T) if lrv > 0 else np.nan
    if hln:
        stat = stat * math.sqrt((T + 1 - 2 * h + h * (h - 1) / T) / T)
        dist = _st.t(T - 1)
    else:
        dist = _st.norm
    if alternative == "two-sided":
        p = 2 * dist.sf(abs(stat))
    elif alternative == "less":
        p = dist.cdf(stat)
    elif alternative == "greater":
        p = dist.sf(stat)
    else:
        raise ValueError(alternative)
    return {"stat": float(stat), "p_value": float(p), "mean_d": float(d.mean()), "lrv": float(lrv), "lags": L,
            "n": T, "kernel_used": used, "fallback": fallback, "hln": hln}


# =====================================================================================================
# 4. Probability scoring
# =====================================================================================================
def _py(p, y):
    p = _as1d(p, "p")
    y = _as1d(y, "y")
    if p.shape != y.shape:
        raise ValueError("p and y must have the same length")
    m = np.isfinite(p) & np.isfinite(y)
    return p[m], y[m]


def brier_score(p, y) -> float:
    """B = mean((p - y)^2), with y in {0, 1}."""
    p, y = _py(p, y)
    return float(np.mean((p - y) ** 2))


def log_loss(p, y, eps: float = 1e-15) -> float:
    """LL = -mean(y ln p + (1 - y) ln(1 - p)), with p clipped to [eps, 1 - eps]."""
    p, y = _py(p, y)
    q = np.clip(p, eps, 1 - eps)
    return float(-np.mean(y * np.log(q) + (1 - y) * np.log(1 - q)))


def brier_skill_score(p, y, p_ref) -> float:
    """BSS = 1 - B(p)/B(p_ref).

    p_ref is a scalar (such as climatology) or a per-row array (such as a distance-matched p0).
    """
    p = _as1d(p)
    y = _as1d(y)
    ref = np.broadcast_to(np.asarray(p_ref, dtype=float), p.shape)
    m = np.isfinite(p) & np.isfinite(y) & np.isfinite(ref)
    return float(1.0 - np.mean((p[m] - y[m]) ** 2) / np.mean((ref[m] - y[m]) ** 2))


def _assign_bins(p: np.ndarray, bins, strategy: str):
    """Return (bin_id per row, edges or unique values)."""
    if strategy == "unique":
        vals, inv = np.unique(p, return_inverse=True)
        return inv, vals
    if strategy == "uniform":
        nb = int(bins)
        edges = np.linspace(0.0, 1.0, nb + 1)
        ids = np.clip(np.floor(p * nb).astype(int), 0, nb - 1)
        return ids, edges
    if strategy == "quantile":
        nb = int(bins)
        edges = np.unique(np.quantile(p, np.linspace(0, 1, nb + 1)))
        if edges.size < 2:  # constant forecasts: one bin (E5 fix F3; it used to give bin id -1 and crash)
            return np.zeros(p.size, dtype=int), np.array([edges[0], edges[0]]) if edges.size else np.array([0.0, 1.0])
        ids = np.clip(np.searchsorted(edges, p, side="right") - 1, 0, len(edges) - 2)
        return ids, edges
    raise ValueError(f"unknown strategy {strategy!r}")


def brier_decomposition(p, y, bins=10, strategy: str = "uniform") -> dict:
    """The Murphy (1973) decomposition of the Brier score, with the two extra binning terms of
    Stephenson, Coelho & Jolliffe (2008).

    Exact identity:
        BS = REL - RES + UNC + WBV - 2*WBC
    where:
        REL = 1/N sum_k n_k (pbar_k - obar_k)^2            reliability (lower is better)
        RES = 1/N sum_k n_k (obar_k - obar)^2              resolution  (higher is better)
        UNC = obar (1 - obar)                              uncertainty
        WBV = 1/N sum_k sum_{i in k} (p_i - pbar_k)^2      within-bin forecast variance
        WBC = 1/N sum_k sum_{i in k} (p_i - pbar_k)(y_i - obar_k)   within-bin covariance

    With strategy='unique' (one bin per distinct forecast value), WBV = WBC = 0 and the classic three-term
    Murphy decomposition is exact.
    """
    p, y = _py(p, y)
    N = p.size
    ids, _ = _assign_bins(p, bins, strategy)
    nb = int(ids.max()) + 1 if N else 0
    nk = np.bincount(ids, minlength=nb).astype(float)
    sp = np.bincount(ids, weights=p, minlength=nb)
    sy = np.bincount(ids, weights=y, minlength=nb)
    used = nk > 0
    pbar = np.zeros(nb)
    obar = np.zeros(nb)
    pbar[used] = sp[used] / nk[used]
    obar[used] = sy[used] / nk[used]
    ob = float(y.mean())
    rel = float(np.sum(nk * (pbar - obar) ** 2) / N)
    res = float(np.sum(nk * (obar - ob) ** 2) / N)
    unc = ob * (1 - ob)
    dp = p - pbar[ids]
    wbv = float(np.sum(dp ** 2) / N)
    wbc = float(np.sum(dp * (y - obar[ids])) / N)
    bs = float(np.mean((p - y) ** 2))
    return {"brier": bs, "reliability": rel, "resolution": res, "uncertainty": unc, "wbv": wbv, "wbc": wbc,
            "identity_residual": bs - (rel - res + unc + wbv - 2 * wbc), "base_rate": ob, "n": int(N),
            "n_bins_used": int(used.sum())}


def reliability_table(p, y, bins=10, strategy: str = "uniform", alpha: float = 0.05) -> pd.DataFrame:
    """A reliability-curve table, one row per non-empty bin.

    Columns: bin, p_lo, p_hi, n, mean_p, obs_rate, ci_lo, ci_hi (Wilson, iid), gap = obs_rate - mean_p.

    The Wilson CI assumes independent rows. With overlapping horizons, widen it using wilson_ci(deff=...).
    """
    p, y = _py(p, y)
    ids, edges = _assign_bins(p, bins, strategy)
    rows = []
    for b in np.unique(ids):
        m = ids == b
        n = int(m.sum())
        k = float(y[m].sum())
        lo, hi = wilson_ci(k, n, alpha)
        if strategy == "unique":
            plo = phi = float(edges[b])
        else:
            plo, phi = float(edges[b]), float(edges[b + 1])
        rows.append({"bin": int(b), "p_lo": plo, "p_hi": phi, "n": n, "mean_p": float(p[m].mean()),
                     "obs_rate": k / n, "ci_lo": lo, "ci_hi": hi, "gap": k / n - float(p[m].mean())})
    return pd.DataFrame(rows)


def expected_calibration_error(p, y, bins=10, strategy: str = "uniform") -> dict:
    """ECE = sum_k (n_k/N) |obar_k - pbar_k| and MCE = max_k |obar_k - pbar_k| over non-empty bins.

    ECE depends on the binning, so always report the bins and the strategy with it.
    """
    t = reliability_table(p, y, bins, strategy)
    w = t.n / t.n.sum()
    gaps = (t.obs_rate - t.mean_p).abs()
    return {"ece": float(np.sum(w * gaps)), "mce": float(gaps.max()), "bins": bins, "strategy": strategy,
            "n": int(t.n.sum())}


def calibration_slope(p, y, eps: float = 1e-9, max_iter: int = 100, tol: float = 1e-12) -> dict:
    """Logistic recalibration y ~ Bernoulli(sigmoid(a + b * logit(p))), fitted by Newton-IRLS.

    A perfectly calibrated forecast has a = 0 and b = 1. b < 1 means over-confident (spread too wide);
    b > 1 means under-confident.

    If the maximum-likelihood estimate does not exist (perfect separation, a singular Hessian, or no
    convergence), the coefficients and SEs are NaN and 'converged' is False (E5 R10 fix D4; it used to raise
    LinAlgError).
    """
    p, y = _py(p, y)
    q = np.clip(p, eps, 1 - eps)
    X = np.column_stack([np.ones_like(q), np.log(q / (1 - q))])
    beta = np.array([0.0, 1.0])
    converged = False
    H = None
    step = np.array([np.inf, np.inf])
    for _ in range(max_iter):
        eta = X @ beta
        mu = 1.0 / (1.0 + np.exp(-eta))
        W = mu * (1 - mu)
        grad = X.T @ (y - mu)
        H = X.T @ (X * W[:, None])
        try:
            step = np.linalg.solve(H, grad)
        except np.linalg.LinAlgError:
            break
        if not np.all(np.isfinite(step)):
            break
        beta = beta + step
        if np.max(np.abs(step)) < tol:
            converged = True
            break
    else:  # max_iter reached: accept only if the last Newton step was already negligible
        converged = bool(np.max(np.abs(step)) < 1e-6 and np.all(np.isfinite(beta)))
    nan = float("nan")
    if not converged:
        return {"intercept": nan, "slope": nan, "se_intercept": nan, "se_slope": nan, "n": int(p.size),
                "converged": False}
    try:
        cov = np.linalg.inv(H)
    except np.linalg.LinAlgError:
        return {"intercept": nan, "slope": nan, "se_intercept": nan, "se_slope": nan, "n": int(p.size),
                "converged": False}
    return {"intercept": float(beta[0]), "slope": float(beta[1]), "se_intercept": float(math.sqrt(cov[0, 0])),
            "se_slope": float(math.sqrt(cov[1, 1])), "n": int(p.size), "converged": True}


# =====================================================================================================
# 5. Classification metrics
# =====================================================================================================
def confusion_metrics(y_true, y_pred, alpha: float = 0.05) -> dict:
    """The binary confusion matrix plus precision, recall (TPR), FPR, specificity, NPV, F1, accuracy and
    prevalence.

    Precision, recall and FPR come with Wilson CIs. Undefined ratios (zero denominators) are NaN.
    """
    t = np.asarray(y_true).astype(bool)
    pr = np.asarray(y_pred).astype(bool)
    tp = int(np.sum(t & pr))
    fp = int(np.sum(~t & pr))
    tn = int(np.sum(~t & ~pr))
    fn = int(np.sum(t & ~pr))

    def ratio(a, b):
        return a / b if b > 0 else float("nan")

    prec = ratio(tp, tp + fp)
    rec = ratio(tp, tp + fn)
    fpr = ratio(fp, fp + tn)
    f1 = ratio(2 * tp, 2 * tp + fp + fn)
    out = {"tp": tp, "fp": fp, "tn": tn, "fn": fn, "precision": prec, "recall": rec, "fpr": fpr,
           "specificity": ratio(tn, tn + fp), "npv": ratio(tn, tn + fn), "f1": f1,
           "accuracy": ratio(tp + tn, tp + fp + tn + fn), "prevalence": ratio(tp + fn, tp + fp + tn + fn)}
    out["precision_ci"] = wilson_ci(tp, tp + fp, alpha)
    out["recall_ci"] = wilson_ci(tp, tp + fn, alpha)
    out["fpr_ci"] = wilson_ci(fp, fp + tn, alpha)
    return out


# =====================================================================================================
# 6. Sharpe, PSR, DSR, MinTRL
# =====================================================================================================
def sample_skew_kurt(r) -> tuple[float, float]:
    """(skewness, RAW kurtosis) using the biased moment estimators. A normal distribution gives (0, 3)."""
    a = _as1d(r)
    a = a[np.isfinite(a)]
    return float(_st.skew(a, bias=True)), float(_st.kurtosis(a, fisher=False, bias=True))


def sharpe_ratio(r, periods_per_year: float | None = None, ddof: int = 1) -> float:
    """mean(r)/sd(r). It is multiplied by sqrt(periods_per_year) when that is given. Excess returns are expected."""
    a = _as1d(r)
    a = a[np.isfinite(a)]
    s = a.std(ddof=ddof)
    sr = a.mean() / s if s > 0 else float("nan")
    return float(sr * math.sqrt(periods_per_year)) if periods_per_year else float(sr)


def sharpe_se(sr: float, T: int, skew: float = 0.0, kurt: float = 3.0) -> float:
    """The asymptotic SE of a per-period SR under non-normal iid returns (Mertens 2002; Bailey & LdP 2012):
    sqrt((1 - skew*SR + (kurt - 1)/4 * SR^2) / (T - 1))."""
    return math.sqrt((1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr) / (T - 1.0))


def probabilistic_sharpe_ratio(sr: float, T: int, skew: float = 0.0, kurt: float = 3.0,
                               sr_benchmark: float = 0.0) -> float:
    """PSR(SR*) = Phi[(SR - SR*) sqrt(T-1) / sqrt(1 - skew*SR + (kurt-1)/4*SR^2)].

    All Sharpe ratios are per period, with the same frequency as T.
    """
    den = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    if den <= 0:
        return float("nan")
    return float(_st.norm.cdf((sr - sr_benchmark) * math.sqrt(T - 1.0) / math.sqrt(den)))


def psr_from_returns(r, sr_benchmark: float = 0.0) -> dict:
    """The PSR computed from a return series, with the sample skewness and raw kurtosis."""
    a = _as1d(r)
    a = a[np.isfinite(a)]
    sr = sharpe_ratio(a)
    sk, ku = sample_skew_kurt(a)
    return {"sr": sr, "T": int(a.size), "skew": sk, "kurt": ku,
            "psr": probabilistic_sharpe_ratio(sr, a.size, sk, ku, sr_benchmark)}


def expected_max_sharpe(n_trials: float, var_sr: float, mean_sr: float = 0.0) -> float:
    """The expected maximum of N independent SR estimates (Bailey & Lopez de Prado 2014, eq. 1):

    E[max] ~ mean + sqrt(V) * ((1 - g) Phi^-1(1 - 1/N) + g Phi^-1(1 - 1/(N e))), where g is the Euler-Mascheroni
    constant.

    var_sr is the variance of the SR estimates across trials, in the same per-period units as the SR.
    For iid trials of length T under the null, var_sr is about 1/(T-1). N <= 1 returns mean_sr.
    """
    N = float(n_trials)
    if N <= 1:
        return float(mean_sr)
    z1 = _st.norm.ppf(1.0 - 1.0 / N)
    z2 = _st.norm.ppf(1.0 - 1.0 / (N * math.e))
    return float(mean_sr + math.sqrt(var_sr) * ((1.0 - EULER_GAMMA) * z1 + EULER_GAMMA * z2))


def deflated_sharpe_ratio(sr: float, T: int, n_trials: float, var_sr: float, skew: float = 0.0,
                          kurt: float = 3.0, mean_sr: float = 0.0) -> dict:
    """The Deflated Sharpe Ratio (Bailey & Lopez de Prado 2014, eq. 2): DSR = PSR(SR0), with
    SR0 = expected_max_sharpe(N, V, mean).

    Parameters
    ----------
    sr : float
        The selected strategy's per-period SR.
    T : int
        The number of return observations. Use the effective count when returns overlap.
    n_trials : float
        The number of INDEPENDENT trials. See ``effective_number_of_trials``.
    var_sr : float
        The variance of the SR estimates across trials (per period).
    skew, kurt : float
        The selected strategy's skewness and RAW kurtosis.

    Returns
    -------
    dict
        dsr, sr0, z.
    """
    sr0 = expected_max_sharpe(n_trials, var_sr, mean_sr)
    den = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    z = (sr - sr0) * math.sqrt(T - 1.0) / math.sqrt(den) if den > 0 else float("nan")
    return {"dsr": float(_st.norm.cdf(z)), "sr0": sr0, "z": float(z), "n_trials": float(n_trials),
            "var_sr": float(var_sr), "T": int(T)}


def effective_number_of_trials(corr=None, returns=None) -> dict:
    """Implied independent trials N_hat = rho_bar + (1 - rho_bar) M (Bailey & LdP 2014, Appendix 3, eq. 9).

    rho_bar is the equal-weighted average off-diagonal correlation (eq. 8).
    Pass either a correlation matrix or a T x M returns matrix.
    Caveat (from the paper): with T < M(M-1)/2, the correlation matrix is ill-conditioned and rho_bar may be
    overfit.
    """
    if corr is None:
        if returns is None:
            raise ValueError("pass corr or returns")
        corr = np.corrcoef(np.asarray(returns, dtype=float), rowvar=False)
    C = np.atleast_2d(np.asarray(corr, dtype=float))
    M = C.shape[0]
    if M == 1:
        return {"n_eff": 1.0, "rho_bar": 1.0, "M": 1}
    rho = (C.sum() - np.trace(C)) / (M * (M - 1))
    return {"n_eff": float(rho + (1.0 - rho) * M), "rho_bar": float(rho), "M": int(M)}


def deflated_sharpe_from_trials(R, n_trials: float | None = None) -> dict:
    """The DSR of the best column of a T x N matrix of per-period trial returns.

    var_sr is the cross-sectional variance (ddof = 1) of the N column SRs. n_trials defaults to the
    average-correlation implied N_hat. Skewness and kurtosis are those of the selected column.
    """
    X = np.asarray(R, dtype=float)
    srs = _sharpe_rows(X.T, axis=1)
    best = int(np.nanargmax(srs))
    if n_trials is None:
        n_trials = effective_number_of_trials(returns=X)["n_eff"]
    sk, ku = sample_skew_kurt(X[:, best])
    out = deflated_sharpe_ratio(float(srs[best]), X.shape[0], n_trials, float(np.var(srs, ddof=1)), sk, ku)
    out.update({"best": best, "sr_best": float(srs[best]), "skew": sk, "kurt": ku})
    return out


def min_track_record_length(sr: float, sr_benchmark: float = 0.0, skew: float = 0.0, kurt: float = 3.0,
                            alpha: float = 0.05) -> float:
    """MinTRL = 1 + (1 - skew*SR + (kurt-1)/4*SR^2) * (z_{1-alpha} / (SR - SR*))^2 (Bailey & LdP 2012).

    This is the number of observations needed for PSR(SR*) >= 1 - alpha. Infinite if SR <= SR*.
    """
    if sr <= sr_benchmark:
        return float("inf")
    z = _st.norm.ppf(1 - alpha)
    return float(1.0 + (1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr) * (z / (sr - sr_benchmark)) ** 2)


# =====================================================================================================
# 7. Probability of Backtest Overfitting (CSCV)
# =====================================================================================================
def pbo_cscv(M, n_blocks: int = 16, metric="sharpe", purge: int = 0) -> dict:
    """PBO by combinatorially symmetric cross-validation (Bailey, Borwein, Lopez de Prado & Zhu 2017, Alg. 2.3).

    Parameters
    ----------
    M : array (T, N)
        The per-period performance (P&L or returns) of N configurations on the same T bars.
    n_blocks : int
        S, the number of disjoint contiguous row blocks. It must be even. The first T mod S rows are dropped
        so the blocks are equal.
    metric : 'sharpe', 'mean', 'sum' or a callable
        The selection metric, computed per column on a row subset. A callable gets a (rows, N) array and
        returns (N,).
    purge : int
        Rows removed from each TRAINING block at every boundary it shares with a test block (head and tail).
        Use purge >= H when the per-period values carry H-bar labels.

    Returns
    -------
    dict with:
        pbo         share of combinations with logit <= 0 (phi = int_{-inf}^0 f(lambda) d lambda);
        logits      lambda_c, one per combination;
        is_best     IS metric of n* per combination;
        oos_of_best OOS metric of n*;
        slope, intercept   the performance-degradation regression of OOS on IS;
        prob_oos_loss      P[OOS metric of n* < 0];
        n_combinations, n_blocks, rows_used.

    Ranks are average ranks (1 = worst, N = best), and omega = rank/(N+1).

    Degenerate case (R10): when the OOS metrics of all configurations tie (e.g. identical columns), every
    rank is the median, every logit is 0, and logit <= 0 counts as overfit, so PBO = 1. Remove duplicate
    configurations before calling.
    """
    X = np.asarray(M, dtype=float)
    T, N = X.shape
    S = int(n_blocks)
    if S % 2 or S < 2:
        raise ValueError("n_blocks must be even and >= 2")
    bl = T // S
    if bl < 2 + 2 * purge:
        raise ValueError("blocks too short for this purge")
    X = X[T - bl * S:]
    blocks = X.reshape(S, bl, N)
    combos = np.array(list(itertools.combinations(range(S), S // 2)))
    C = combos.shape[0]
    train = np.zeros((C, S), dtype=bool)
    train[np.arange(C)[:, None], combos] = True
    test = ~train

    fast = isinstance(metric, str)
    if fast:
        s1 = blocks.sum(axis=1)
        s2 = (blocks ** 2).sum(axis=1)
        cnt = np.full(S, float(bl))
        if purge > 0:
            h1 = blocks[:, :purge].sum(axis=1)
            h2 = (blocks[:, :purge] ** 2).sum(axis=1)
            t1 = blocks[:, -purge:].sum(axis=1)
            t2 = (blocks[:, -purge:] ** 2).sum(axis=1)
            prev_test = np.zeros_like(train)
            prev_test[:, 1:] = test[:, :-1]
            next_test = np.zeros_like(train)
            next_test[:, :-1] = test[:, 1:]
            drop_head = (train & prev_test).astype(float)
            drop_tail = (train & next_test).astype(float)
        tr = train.astype(float)
        te = test.astype(float)
        S1_tr = tr @ s1
        S2_tr = tr @ s2
        n_tr = tr @ cnt
        if purge > 0:
            S1_tr -= drop_head @ h1 + drop_tail @ t1
            S2_tr -= drop_head @ h2 + drop_tail @ t2
            n_tr -= (drop_head.sum(axis=1) + drop_tail.sum(axis=1)) * purge
        S1_te = te @ s1
        S2_te = te @ s2
        n_te = te @ cnt

        def _metric(s1_, s2_, n_):
            n_ = n_[:, None]
            mean = s1_ / n_
            if metric == "mean":
                return mean
            if metric == "sum":
                return s1_
            if metric == "sharpe":
                var = (s2_ - n_ * mean ** 2) / (n_ - 1)
                with np.errstate(invalid="ignore", divide="ignore"):
                    return mean / np.sqrt(np.maximum(var, 0))
            raise ValueError(f"unknown metric {metric!r}")

        R_is = _metric(S1_tr, S2_tr, n_tr)
        R_oos = _metric(S1_te, S2_te, n_te)
    else:
        R_is = np.empty((C, N))
        R_oos = np.empty((C, N))
        for c in range(C):
            tr_rows = []
            for b in range(S):
                if not train[c, b]:
                    continue
                lo, hi = 0, bl
                if purge > 0:
                    if b > 0 and test[c, b - 1]:
                        lo = purge
                    if b < S - 1 and test[c, b + 1]:
                        hi = bl - purge
                tr_rows.append(blocks[b, lo:hi])
            R_is[c] = metric(np.concatenate(tr_rows, axis=0))
            R_oos[c] = metric(blocks[test[c]].reshape(-1, N))

    n_star = np.nanargmax(R_is, axis=1)
    ranks = _st.rankdata(R_oos, axis=1, method="average")
    omega = ranks[np.arange(C), n_star] / (N + 1.0)
    logits = np.log(omega / (1.0 - omega))
    is_best = R_is[np.arange(C), n_star]
    oos_best = R_oos[np.arange(C), n_star]
    ok = np.isfinite(is_best) & np.isfinite(oos_best)
    if ok.sum() > 2 and np.ptp(is_best[ok]) > 0:
        slope, intercept = np.polyfit(is_best[ok], oos_best[ok], 1)
    else:
        slope = intercept = float("nan")
    return {"pbo": float(np.mean(logits <= 0)), "logits": logits, "is_best": is_best, "oos_of_best": oos_best,
            "slope": float(slope), "intercept": float(intercept), "prob_oos_loss": float(np.mean(oos_best < 0)),
            "n_combinations": int(C), "n_blocks": S, "rows_used": int(bl * S), "purge": int(purge)}


# =====================================================================================================
# 8. Multiple testing
# =====================================================================================================
def holm(pvals, alpha: float = 0.05):
    """The Holm (1979) step-down FWER procedure.

    Returns (reject, p_adjusted). NaNs are ignored and come back as NaN / False.
    Adjusted p_(i) = max_{j <= i} min(1, (m - j + 1) p_(j)).
    """
    p = np.asarray(pvals, dtype=float)
    out = np.full(p.shape, np.nan)
    rej = np.zeros(p.shape, dtype=bool)
    m_ok = np.isfinite(p)
    q = p[m_ok]
    m = q.size
    if m == 0:
        return rej, out
    order = np.argsort(q, kind="mergesort")
    adj = np.minimum(1.0, (m - np.arange(m)) * q[order])
    adj = np.maximum.accumulate(adj)
    res = np.empty(m)
    res[order] = adj
    out[m_ok] = res
    rej[m_ok] = res <= alpha
    return rej, out


def benjamini_hochberg(pvals, q: float = 0.05, method: str = "bh"):
    """The Benjamini-Hochberg (1995) step-up FDR procedure, or Benjamini-Yekutieli (2001) with method='by'.

    Returns (reject, p_adjusted). Adjusted p_(i) = min_{j >= i} min(1, c(m) * m/j * p_(j)), where
    c(m) = 1 for BH and c(m) = sum_{k=1..m} 1/k for BY (valid under arbitrary dependence).
    """
    p = np.asarray(pvals, dtype=float)
    out = np.full(p.shape, np.nan)
    rej = np.zeros(p.shape, dtype=bool)
    m_ok = np.isfinite(p)
    x = p[m_ok]
    m = x.size
    if m == 0:
        return rej, out
    cm = 1.0 if method == "bh" else float(np.sum(1.0 / np.arange(1, m + 1)))
    if method not in ("bh", "by"):
        raise ValueError(method)
    order = np.argsort(x, kind="mergesort")
    ranked = x[order] * m * cm / np.arange(1, m + 1)
    adj = np.minimum.accumulate(ranked[::-1])[::-1]
    adj = np.minimum(adj, 1.0)
    res = np.empty(m)
    res[order] = adj
    out[m_ok] = res
    rej[m_ok] = res <= q
    return rej, out


# =====================================================================================================
# 9. Walk-forward / purged splits
# =====================================================================================================
@dataclass
class Fold:
    fold: int
    train: np.ndarray
    test: np.ndarray

    def __repr__(self):
        tr = f"[{self.train.min()}..{self.train.max()}] n={self.train.size}" if self.train.size else "[]"
        return f"Fold({self.fold}, train={tr}, test=[{self.test.min()}..{self.test.max()}] n={self.test.size})"


def _t1(n: int, horizon: int, t1) -> np.ndarray:
    if t1 is None:
        return np.arange(n) + int(horizon)
    a = np.asarray(t1, dtype=np.int64)
    if a.shape != (n,):
        raise ValueError("t1 must have length n")
    if np.any(a < np.arange(n)):
        raise ValueError("t1[i] must be >= i")
    return a


def purge_embargo(train_idx, test_idx, t1, embargo: int = 0) -> np.ndarray:
    """Remove from train_idx every sample whose label window overlaps the test label span, plus an embargo.

    - Sample i's label window is [i, t1[i]]. The test span is [min(test), max(t1[test])].
    - Purge: drop train i if i <= span_end and t1[i] >= span_start (the windows intersect).
    - Embargo: also drop train i in (span_end, span_end + embargo], where span_end = max(t1[test]) is the
      test's last LABEL end (Lopez de Prado 2018, ch. 7, Snippet 7.3: the right train set starts at
      maxT1Idx + embargo). The embargo therefore adds to the purge instead of being swallowed by it.
      (E5 R10 fix D1: before 2026-11-28 the embargo was measured from max(test), so any embargo <= horizon
      had no effect.)
    - For non-contiguous test sets the test is processed per contiguous segment.
    """
    tr = np.asarray(train_idx, dtype=np.int64)
    te = np.sort(np.asarray(test_idx, dtype=np.int64))
    t1 = np.asarray(t1, dtype=np.int64)
    keep = np.ones(tr.size, dtype=bool)
    if te.size == 0:
        return tr
    cuts = np.flatnonzero(np.diff(te) > 1) + 1
    for seg in np.split(te, cuts):
        s0 = seg[0]
        s1 = int(t1[seg].max())
        overlap = (tr <= s1) & (t1[tr] >= s0)
        emb = (tr > s1) & (tr <= s1 + embargo)
        keep &= ~(overlap | emb)
    return tr[keep]


def walk_forward_splits(n: int, train_size: int, test_size: int, step: int | None = None, horizon: int = 0,
                        embargo: int = 0, anchored: bool = False, start: int = 0, t1=None,
                        drop_incomplete: bool = True) -> list[Fold]:
    """Chronological walk-forward folds with purging.

    Fold k:
    - test = [s_k, s_k + test_size), with s_k = start + train_size + k*step (step defaults to test_size);
    - train = [s_k - train_size, s_k) (rolling) or [start, s_k) (anchored);
    - then train samples whose label window [i, t1_i] reaches into the test span are purged.

    With t1 = i + horizon, this drops the last ``horizon`` training rows. The embargo is applied too,
    although with train strictly before test it only matters if t1 is irregular.
    With drop_incomplete, test samples whose label end t1 >= n (not yet resolved) are dropped.
    """
    t1a = _t1(n, horizon, t1)
    step = int(step or test_size)
    folds = []
    k = 0
    s = start + train_size
    while s + 1 <= n:
        te = np.arange(s, min(s + test_size, n))
        if drop_incomplete:
            te = te[t1a[te] < n]
        if te.size == 0:
            break
        tr0 = start if anchored else s - train_size
        tr = purge_embargo(np.arange(tr0, s), te, t1a, embargo)
        folds.append(Fold(k, tr, te))
        k += 1
        s += step
        if s >= n:
            break
    return folds


def purged_kfold_splits(n: int, n_splits: int = 5, horizon: int = 0, embargo: int = 0, t1=None) -> list[Fold]:
    """Purged k-fold CV with an embargo (Lopez de Prado 2018).

    The test folds are contiguous and unshuffled. The training data includes samples both before and after
    the test fold; purge and embargo are applied as in ``purge_embargo``. Use it only for model selection
    where training on later data is acceptable; walk-forward is the default for APEX reporting.
    """
    t1a = _t1(n, horizon, t1)
    bounds = np.linspace(0, n, n_splits + 1).astype(int)
    allidx = np.arange(n)
    folds = []
    for k in range(n_splits):
        te = np.arange(bounds[k], bounds[k + 1])
        tr = np.setdiff1d(allidx, te, assume_unique=True)
        folds.append(Fold(k, purge_embargo(tr, te, t1a, embargo), te))
    return folds


# =====================================================================================================
# 10. Bar-based backtest engine
# =====================================================================================================
@dataclass(frozen=True)
class InstrumentSpec:
    """Contract specification and cost model.

    Costs per side, in price units:
        market fill = (spread_ticks_rt/2 + slippage_ticks_per_side) * tick_size
                      + (spread_pct_rt/2 + slip_pct_per_side) * price
                      + commission_per_side / point_value + fee_pct_per_side * price
        limit fill  = commission_per_side / point_value + fee_pct_per_side * price
    Market, stop, horizon and forced exits are market fills. A target exit is a limit fill.
    """
    symbol: str
    tick_size: float
    tick_value: float  # currency per tick per contract (use 1.0 with point_value 1 for spot / % models)
    commission_per_side: float = 0.0
    spread_ticks_rt: float = 0.0
    slippage_ticks_per_side: float = 0.0
    fee_pct_per_side: float = 0.0
    spread_pct_rt: float = 0.0
    slip_pct_per_side: float = 0.0

    @property
    def point_value(self) -> float:
        return self.tick_value / self.tick_size

    def side_cost(self, price: float, kind: str = "market") -> float:
        c = self.commission_per_side / self.point_value + self.fee_pct_per_side * price
        if kind == "market":
            c += (self.spread_ticks_rt / 2.0 + self.slippage_ticks_per_side) * self.tick_size
            c += (self.spread_pct_rt / 2.0 + self.slip_pct_per_side) * price
        elif kind != "limit":
            raise ValueError(kind)
        return float(c)

    def round_trip_cost(self, price: float = 0.0, entry: str = "market", exit: str = "market") -> float:
        return self.side_cost(price, entry) + self.side_cost(price, exit)


# BASE cost scenario from E12_tradeability (apex/research/experiments/E12_tradeability.md, table A3).
# Commission is all-in per side in USD. Spread is one full bid-ask paid once per round trip. Slippage is per
# side beyond the touch. NQ BASE round trip = 1.5 + 2*0.5 + 2*2.88/5 = 3.652 ticks.
SPECS: dict[str, InstrumentSpec] = {
    "ES": InstrumentSpec("ES", 0.25, 12.50, 2.88, 1.0, 0.5),
    "MES": InstrumentSpec("MES", 0.25, 1.25, 0.91, 1.0, 0.5),
    "NQ": InstrumentSpec("NQ", 0.25, 5.00, 2.88, 1.5, 0.5),
    "MNQ": InstrumentSpec("MNQ", 0.25, 0.50, 0.91, 1.5, 0.5),
    "YM": InstrumentSpec("YM", 1.0, 5.00, 2.88, 1.0, 0.5),
    "RTY": InstrumentSpec("RTY", 0.10, 5.00, 2.88, 1.25, 0.5),
    "GC": InstrumentSpec("GC", 0.10, 10.00, 3.15, 1.5, 0.5),
    "CL": InstrumentSpec("CL", 0.01, 10.00, 3.00, 1.0, 0.5),
    # BTC spot: 0.05% taker fee per side, a 0.5 bp round-trip spread and 1 bp slippage per side
    # (12.5 bp round trip). P&L is per 1 coin.
    "BTC": InstrumentSpec("BTC", 0.01, 0.01, 0.0, 0.0, 0.0, 0.0005, 0.00005, 0.0001),
}


def cost_scenario(spec: InstrumentSpec, scenario: str = "base") -> InstrumentSpec:
    """The E12 scenarios.

    - 'low': commission and fees only. This understates real cost (no non-fills, no adverse selection).
    - 'base': the spec as given.
    - 'stress': spread x2 and slippage 1.5 ticks per side (percentage models: 3 bp per side).
    """
    if scenario == "base":
        return spec
    if scenario == "low":
        return replace(spec, spread_ticks_rt=0.0, slippage_ticks_per_side=0.0, spread_pct_rt=0.0,
                       slip_pct_per_side=0.0)
    if scenario == "stress":
        if spec.fee_pct_per_side > 0 or spec.spread_pct_rt > 0:
            return replace(spec, spread_pct_rt=spec.spread_pct_rt * 2, slip_pct_per_side=0.0003)
        return replace(spec, spread_ticks_rt=spec.spread_ticks_rt * 2, slippage_ticks_per_side=1.5)
    raise ValueError(scenario)


@dataclass
class BacktestResult:
    trades: pd.DataFrame
    equity: np.ndarray  # cumulative net P&L in currency, marked to market at each bar close
    position: np.ndarray  # position held at each bar close (+1/-1/0, times contracts)
    skipped: dict
    spec: InstrumentSpec

    def summary(self, alpha: float = 0.05) -> dict:
        return trade_summary(self.trades, self.equity, alpha)


def _arr_or_nan(a, n):
    if a is None:
        return np.full(n, np.nan)
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        return np.full(n, float(a))
    if a.shape != (n,):
        raise ValueError("per-bar arrays must have the same length as the price series")
    return a


def backtest(open_, high, low, close, signal, spec: InstrumentSpec, horizon: int | None = None,
             stop_price=None, target_price=None, stop_dist=None, target_dist=None, same_bar: str = "stop_first",
             entry_blocked=None, force_exit=None, contracts: float = 1.0, index=None) -> BacktestResult:
    """A simple bar-based backtest with no lookahead.

    Timing:
    - ``signal[t]`` is +1 (long), -1 (short) or 0. It is decided at bar t's close using data <= t.
    - Entry is a market order at ``open[t+1]`` (bar e = t+1). A signal on the last bar is not executed.
    - One position at a time. Signals while a position is open are skipped and counted.
    - After an exit at open[x] a new entry may fill at open[x]. After an intrabar or close exit on bar x,
      the earliest new fill is open[x+1].

    Exits, whichever comes first:
    - Stop / target: levels known at t. Use ``stop_price``/``target_price`` (absolute levels), or
      ``stop_dist``/``target_dist`` (price distances applied to the actual entry fill).
      - They are checked on every bar from e onward with high/low.
      - Gap-through: if a bar (after e) opens beyond the stop, the fill is that open (worse). If it opens
        beyond the target, the fill is that open (better).
      - If an absolute stop is already breached at the entry open, the trade exits immediately at that open.
        If an absolute target is already reached at the entry open, it also exits at that open (reason
        'target', limit cost): a resting limit fills at the open. In both cases MFE = MAE = 0.
      - If both are inside the same bar's range and neither gapped, the bar order is unknown.
        ``same_bar='stop_first'`` (the conservative default) or 'target_first'.
    - Fixed horizon H: the position is held for H bars (e .. e+H-1) and exits at market at open[e+H].
      With no horizon and no stop/target hit, the exit is at the last close ('end_of_data').
    - ``force_exit[j]`` True: any open position exits at close[j] (e.g. the bar before a futures roll or a
      session end). Entries whose fill bar is a force-exit bar are blocked automatically.
    - ``entry_blocked[j]`` True: no entry may fill on bar j.

    Costs come from ``spec``: market cost on entry and on stop/horizon/forced/end exits, limit cost on target
    exits. Fill prices are recorded raw; costs are in separate columns (cost_pts), and net = gross - cost.

    Prices must be finite. A NaN open on an entry bar gives a NaN trade and turns the whole equity curve into
    NaN from that bar on (R10 probe); drop or block such bars with ``entry_blocked`` first.
    Futures rolls: the bar at which the data vendor switches contract must come from the data itself (volume
    and price jumps), not from the calendar. The CME 1h files switch early, e.g. ES on 2025-05-22 00:00 UTC
    but NQ on 2025-06-08 22:00 UTC (E5 R10.2).

    Returns
    -------
    BacktestResult
        trades (DataFrame), equity (cumulative net currency at each close), position, skipped counts, spec.
    """
    o = _as1d(open_, "open")
    h = _as1d(high, "high")
    lo = _as1d(low, "low")
    c = _as1d(close, "close")
    n = c.size
    sig = np.nan_to_num(np.asarray(signal, dtype=float), nan=0.0)
    if sig.shape != (n,):
        raise ValueError("signal must have the same length as prices")
    if same_bar not in ("stop_first", "target_first"):
        raise ValueError(same_bar)
    if horizon is not None and int(horizon) < 1:
        raise ValueError("horizon must be >= 1 bar")
    sp_abs = _arr_or_nan(stop_price, n)
    tp_abs = _arr_or_nan(target_price, n)
    sp_d = _arr_or_nan(stop_dist, n)
    tp_d = _arr_or_nan(target_dist, n)
    fx = np.zeros(n, dtype=bool) if force_exit is None else np.asarray(force_exit, dtype=bool)
    blk = np.zeros(n, dtype=bool) if entry_blocked is None else np.asarray(entry_blocked, dtype=bool)
    blk = blk | fx
    pv = spec.point_value
    skipped = {"busy": 0, "last_bar": 0, "blocked": 0}
    rows = []
    pnl_bar = np.zeros(n)
    pos = np.zeros(n)
    free_from = 0
    for t in np.flatnonzero(sig != 0):
        e = t + 1
        if e >= n:
            skipped["last_bar"] += 1
            continue
        if e < free_from:
            skipped["busy"] += 1
            continue
        if blk[e]:
            skipped["blocked"] += 1
            continue
        side = 1.0 if sig[t] > 0 else -1.0
        entry = o[e]
        sp = sp_abs[t] if np.isfinite(sp_abs[t]) else (entry - side * sp_d[t] if np.isfinite(sp_d[t]) else np.nan)
        tp = tp_abs[t] if np.isfinite(tp_abs[t]) else (entry + side * tp_d[t] if np.isfinite(tp_d[t]) else np.nan)
        last = n - 1 if horizon is None else min(e + int(horizon) - 1, n - 1)
        exit_bar = None
        exit_price = np.nan
        reason = None
        at_entry_open = False
        # An absolute stop already breached at the entry open exits at that open (stop first: conservative).
        # An absolute target already reached at the entry open also exits at that open: a resting limit order
        # fills at the open, not at the worse target price (E5 fix F1).
        if np.isfinite(sp) and side * (entry - sp) <= 0:
            exit_bar, exit_price, reason, at_entry_open = e, entry, "stop", True
        elif np.isfinite(tp) and side * (entry - tp) >= 0:
            exit_bar, exit_price, reason, at_entry_open = e, entry, "target", True
        else:
            seg = slice(e, last + 1)
            hh, ll, oo = h[seg], lo[seg], o[seg]
            if side > 0:
                s_hit = ll <= sp if np.isfinite(sp) else np.zeros(hh.size, bool)
                t_hit = hh >= tp if np.isfinite(tp) else np.zeros(hh.size, bool)
            else:
                s_hit = hh >= sp if np.isfinite(sp) else np.zeros(hh.size, bool)
                t_hit = ll <= tp if np.isfinite(tp) else np.zeros(hh.size, bool)
            f_hit = fx[seg]
            any_hit = s_hit | t_hit | f_hit
            if any_hit.any():
                j = int(np.argmax(any_hit))
                b = e + j
                gap_s = j > 0 and np.isfinite(sp) and side * (oo[j] - sp) <= 0
                gap_t = j > 0 and np.isfinite(tp) and side * (oo[j] - tp) >= 0
                if gap_s:
                    exit_bar, exit_price, reason = b, oo[j], "stop"
                elif gap_t:
                    exit_bar, exit_price, reason = b, oo[j], "target"
                elif s_hit[j] and t_hit[j]:
                    if same_bar == "stop_first":
                        exit_bar, exit_price, reason = b, sp, "stop"
                    else:
                        exit_bar, exit_price, reason = b, tp, "target"
                elif s_hit[j]:
                    exit_bar, exit_price, reason = b, sp, "stop"
                elif t_hit[j]:
                    exit_bar, exit_price, reason = b, tp, "target"
                else:
                    exit_bar, exit_price, reason = b, c[b], "forced"
        if exit_bar is None:
            if horizon is not None and e + int(horizon) <= n - 1:
                exit_bar, exit_price, reason = e + int(horizon), o[e + int(horizon)], "horizon"
            else:
                exit_bar, exit_price, reason = n - 1, c[n - 1], "end_of_data"
        # bars the position is exposed to (for MFE/MAE and mark-to-market)
        last_exposed = exit_bar - 1 if reason == "horizon" else exit_bar
        xh = h[e:last_exposed + 1]
        xl = lo[e:last_exposed + 1]
        if at_entry_open:
            mfe = mae = 0.0  # closed at the entry open: no exposure to bar e's range (E5 fix F2)
        elif side > 0:
            mfe, mae = float(xh.max() - entry), float(entry - xl.min())
        else:
            mfe, mae = float(entry - xl.min()), float(xh.max() - entry)
        c_in = spec.side_cost(entry, "market")
        c_out = spec.side_cost(exit_price, "limit" if reason == "target" else "market")
        gross = side * (exit_price - entry)
        cost = c_in + c_out
        net = gross - cost
        risk = abs(entry - sp) if np.isfinite(sp) else np.nan
        rows.append({
            "signal_bar": int(t), "entry_bar": int(e), "exit_bar": int(exit_bar), "side": int(side),
            "entry_price": float(entry), "exit_price": float(exit_price), "exit_reason": reason,
            "stop": float(sp), "target": float(tp), "bars_held": int(exit_bar - e + (0 if reason == "horizon" else 1)),
            "gross_pts": float(gross), "cost_pts": float(cost), "net_pts": float(net),
            "net_ccy": float(net * pv * contracts), "risk_pts": float(risk),
            "r_multiple": float(net / risk) if np.isfinite(risk) and risk > 0 else np.nan,
            "mfe_pts": mfe, "mae_pts": mae,
        })
        # mark-to-market increments (points) at each close
        if reason == "horizon":
            if exit_bar - 1 >= e:
                pnl_bar[e] += side * (c[e] - entry)
                if exit_bar - 1 > e:
                    pnl_bar[e + 1:exit_bar] += side * np.diff(c[e:exit_bar])
                pnl_bar[exit_bar] += side * (exit_price - c[exit_bar - 1])
            else:  # H == 0 is not allowed, but kept for safety
                pnl_bar[exit_bar] += side * (exit_price - entry)
            pos[e:exit_bar] += side * contracts
        else:
            if exit_bar == e:
                pnl_bar[e] += side * (exit_price - entry)
            else:
                pnl_bar[e] += side * (c[e] - entry)
                if exit_bar - 1 > e:
                    pnl_bar[e + 1:exit_bar] += side * np.diff(c[e:exit_bar])
                pnl_bar[exit_bar] += side * (exit_price - c[exit_bar - 1])
            pos[e:exit_bar] += side * contracts
        pnl_bar[e] -= c_in
        pnl_bar[exit_bar] -= c_out
        free_from = exit_bar if reason == "horizon" else exit_bar + 1
    trades = pd.DataFrame(rows, columns=[
        "signal_bar", "entry_bar", "exit_bar", "side", "entry_price", "exit_price", "exit_reason", "stop", "target",
        "bars_held", "gross_pts", "cost_pts", "net_pts", "net_ccy", "risk_pts", "r_multiple", "mfe_pts", "mae_pts"])
    if index is not None and len(trades):
        idx = pd.Index(index)
        trades["entry_time"] = idx[trades.entry_bar.values]
        trades["exit_time"] = idx[trades.exit_bar.values]
    equity = np.cumsum(pnl_bar * pv * contracts)
    return BacktestResult(trades, equity, pos, skipped, spec)


def backtest_df(df: pd.DataFrame, signal, spec: InstrumentSpec, time_col: str | None = "ts", **kw) -> BacktestResult:
    """``backtest`` on a frame with open/high/low/close columns, plus optional entry/exit timestamps."""
    idx = df[time_col].values if time_col and time_col in df else None
    return backtest(df["open"].values, df["high"].values, df["low"].values, df["close"].values, signal, spec,
                    index=idx, **kw)


def max_drawdown(equity) -> float:
    """The largest peak-to-trough decline of a cumulative P&L curve, in the same units. Returned as a
    positive number."""
    e = _as1d(equity)
    if e.size == 0:
        return 0.0
    peak = np.maximum.accumulate(np.concatenate([[0.0], e]))[1:]
    return float(np.max(peak - e))


def trade_summary(trades: pd.DataFrame, equity=None, alpha: float = 0.05) -> dict:
    """Summary statistics of a trade log: n, win rate with Wilson CI, mean/sd/iid-SE of net points,
    profit factor, Sharpe per trade, max drawdown, costs and exit-reason counts.

    The iid SE assumes independent trades. For clustered trades use bootstrap_mean_ci on net_pts.
    """
    n = len(trades)
    if n == 0:
        return {"n": 0}
    net = trades.net_pts.values
    wins = int(np.sum(net > 0))
    gp = net[net > 0].sum()
    gl = -net[net < 0].sum()
    out = {
        "n": n, "n_long": int(np.sum(trades.side > 0)), "n_short": int(np.sum(trades.side < 0)),
        "win_rate": wins / n, "win_ci": wilson_ci(wins, n, alpha),
        "mean_net_pts": float(net.mean()), "median_net_pts": float(np.median(net)),
        "sd_net_pts": float(net.std(ddof=1)) if n > 1 else float("nan"),
        "se_iid": float(net.std(ddof=1) / math.sqrt(n)) if n > 1 else float("nan"),
        "mean_gross_pts": float(trades.gross_pts.mean()), "mean_cost_pts": float(trades.cost_pts.mean()),
        "total_net_ccy": float(trades.net_ccy.sum()),
        "profit_factor": float(gp / gl) if gl > 0 else float("inf"),
        "sharpe_per_trade": sharpe_ratio(net) if n > 1 else float("nan"),
        "avg_bars_held": float(trades.bars_held.mean()),
        "exit_reasons": trades.exit_reason.value_counts().to_dict(),
    }
    if equity is not None:
        out["max_drawdown_ccy"] = max_drawdown(equity)
    return out


# =====================================================================================================
# 11. Labelling: ATR, first passage, excursions, distance-matched random baseline
# =====================================================================================================
def atr(high, low, close, length: int = 14, method: str = "wilder") -> np.ndarray:
    """A causal ATR. TR_t = max(h-l, |h-c_{t-1}|, |l-c_{t-1}|); TR_0 = h_0 - l_0.

    - 'wilder' is Pine's ta.atr: seeded by the SMA of the first ``length`` TRs, then RMA with alpha = 1/length.
    - 'sma' is a simple rolling mean.
    The first length-1 values are NaN.
    """
    h = _as1d(high)
    lo = _as1d(low)
    c = _as1d(close)
    pc = np.concatenate([[np.nan], c[:-1]])
    tr = np.fmax(h - lo, np.fmax(np.abs(h - pc), np.abs(lo - pc)))
    tr[0] = h[0] - lo[0]
    n = tr.size
    out = np.full(n, np.nan)
    if n < length:
        return out
    if method == "sma":
        cs = np.cumsum(np.concatenate([[0.0], tr]))
        out[length - 1:] = (cs[length:] - cs[:-length]) / length
        return out
    if method != "wilder":
        raise ValueError(method)
    out[length - 1] = tr[:length].mean()
    a = 1.0 / length
    for i in range(length, n):
        out[i] = out[i - 1] + a * (tr[i] - out[i - 1])
    return out


def first_passage_at(high, low, bars, levels, side: str, horizon: int, ref=None, censor: bool = True):
    """The first-passage label for a set of (bar, level) pairs.

    Rules:
    - The level must be known at the bar's close. The search window is bars t+1 .. t+H; bar t itself never
      counts.
    - side='buy' (buy-side liquidity above): hit when high[t+k] >= level.
    - side='sell' (sell-side liquidity below): hit when low[t+k] <= level.
    - ref (optional, e.g. close): a level on the wrong side of ref[t] (buy level <= ref, sell level >= ref)
      is already reached and is invalid, so it gets NaN.
    - censor: when no hit occurs and the window is truncated by the end of data, the label is NaN.
      A window that contains a missing bar (non-finite high for buy-side, low for sell-side) and no observed
      hit is also censored to NaN, because the missing bar could have been the hit (E5 R10 fix D3; it used
      to be labelled 0, a silent miss). A hit observed before or after the gap still counts; bars_to_hit is
      then the first OBSERVED hit.

    Returns
    -------
    (hit, bars_to_hit)
        Float arrays: hit is 1.0 / 0.0 / NaN, and bars_to_hit is k in 1..H or NaN.
    """
    h = _as1d(high, "high")
    lo = _as1d(low, "low")
    n = h.size
    t = np.asarray(bars, dtype=np.int64)
    lev = np.asarray(levels, dtype=float)
    if side not in ("buy", "sell"):
        raise ValueError("side must be 'buy' or 'sell'")
    valid = np.isfinite(lev) & (t >= 0) & (t < n)
    if ref is not None:
        r = _as1d(ref)[np.clip(t, 0, n - 1)]
        valid &= (lev > r) if side == "buy" else (lev < r)
    first = np.full(t.size, np.nan)
    gap = np.zeros(t.size, dtype=bool)
    for k in range(1, int(horizon) + 1):
        j = t + k
        inb = valid & (j < n) & np.isnan(first)
        if not inb.any():
            continue
        jj = j[inb]
        px = h[jj] if side == "buy" else lo[jj]
        gap[np.flatnonzero(inb)[~np.isfinite(px)]] = True
        if side == "buy":
            hit = px >= lev[inb]
        else:
            hit = px <= lev[inb]
        idx = np.flatnonzero(inb)[hit]
        first[idx] = k
    hit = np.where(np.isfinite(first), 1.0, 0.0)
    incomplete = (t + int(horizon)) > (n - 1)
    if censor:
        hit[(incomplete | gap) & np.isnan(first)] = np.nan
    hit[~valid] = np.nan
    first[~valid] = np.nan
    return hit, first


def first_passage(high, low, level, side: str, horizon: int, ref=None, censor: bool = True):
    """The dense version of ``first_passage_at``: level[t] is the level known at bar t (NaN = none).

    Returns (hit, bars_to_hit) aligned to t.
    """
    lev = _as1d(level, "level")
    return first_passage_at(high, low, np.arange(lev.size), lev, side, horizon, ref, censor)


def forward_excursion(high, low, close, horizon: int, scale=None):
    """Maximum favourable forward excursions from close[t] over bars t+1 .. t+H.

    up[t]   = max(high[t+1..t+H]) - close[t]
    down[t] = close[t] - min(low[t+1..t+H])

    Both are divided by scale[t] (e.g. ATR at t) if given, and are NaN where the window is incomplete.
    A buy-side level at close + d*scale is reached within H bars iff up >= d (and likewise for sell-side).
    """
    h = _as1d(high)
    lo = _as1d(low)
    c = _as1d(close)
    n = c.size
    H = int(horizon)
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    if n > H:
        from numpy.lib.stride_tricks import sliding_window_view
        mh = sliding_window_view(h[1:], H).max(axis=1)  # window starting at t+1, for t = 0..n-H-1
        ml = sliding_window_view(lo[1:], H).min(axis=1)
        up[:n - H] = mh - c[:n - H]
        dn[:n - H] = c[:n - H] - ml
    if scale is not None:
        s = _as1d(scale)
        with np.errstate(invalid="ignore", divide="ignore"):
            up = up / s
            dn = dn / s
    return up, dn


def hit_rate_by_distance(high, low, close, scale, horizon: int, dists: Sequence[float], side: str = "buy",
                         eligible=None, alpha: float = 0.05, n_boot: int = 0, block=None, rng=None) -> pd.DataFrame:
    """The distance-matched base rate p0(d) = P(a level at close +- d*scale is reached within H bars).

    It is computed over eligible bars only. Restrict eligible to the TRAINING window when p0 is used as a
    reference forecast.

    The Wilson CI assumes independent bars and is too narrow because the H-bar windows overlap. With
    n_boot > 0, a stationary-bootstrap CI (mean block = ``block``, default 2H) is added. The table also
    reports the implied design effect.
    """
    up, dn = forward_excursion(high, low, close, horizon, scale)
    x = up if side == "buy" else dn
    m = np.isfinite(x)
    if eligible is not None:
        m &= np.asarray(eligible, dtype=bool)
    xs = x[m]
    rows = []
    g = _rng(rng)
    for d in dists:
        y = (xs >= d).astype(float)
        k = int(y.sum())
        nn = int(y.size)
        lo_, hi_ = wilson_ci(k, nn, alpha)
        row = {"side": side, "H": int(horizon), "d": float(d), "n": nn, "p0": k / nn if nn else np.nan,
               "wilson_lo": lo_, "wilson_hi": hi_}
        if n_boot and nn > 20:
            r = block_bootstrap(y, "mean", n_boot, "stationary", block or 2 * horizon, alpha, rng=g)
            se_iid = math.sqrt(max(row["p0"] * (1 - row["p0"]), 1e-300) / nn)
            row.update({"boot_lo": float(r.ci_low), "boot_hi": float(r.ci_high), "boot_se": float(r.se),
                        "deff": float((r.se / se_iid) ** 2) if se_iid > 0 else np.nan})
        rows.append(row)
    return pd.DataFrame(rows)


def distance_matched_random_levels(high, low, close, scale, event_bars, event_dists, side: str, horizon: int,
                                   n_draws: int = 20, eligible=None, rng=None, exclude_radius: int = 0) -> pd.DataFrame:
    """A distance-matched random-level baseline generator.

    For each real event e (a level at distance d_e = |level - close| / scale at bar t_e), draw ``n_draws``
    random bars t' from the eligible pool. At each t', place a baseline level at the SAME normalised distance:
    close[t'] + d_e*scale[t'] for buy-side, close[t'] - d_e*scale[t'] for sell-side. Then label it with the
    same first-passage rule.

    The baseline answers "how often would a level at this distance be reached anyway?". A real-level hit rate
    must beat it.

    Parameters
    ----------
    eligible : bool array, optional
        The bars that may be drawn, e.g. the same split, a full window available, or no roll in the window.
        Bars with a non-finite scale are always excluded.
    exclude_radius : int
        Skip draws within +-radius bars of the event bar (avoids re-using the event's own window).

    Returns
    -------
    DataFrame
        Long format, columns event, event_bar, d, bar, level, hit, bars_to_hit. Average 'hit' per event to get
        the per-event baseline probability.
    """
    c = _as1d(close)
    s = _as1d(scale)
    n = c.size
    ev_b = np.asarray(event_bars, dtype=np.int64)
    ev_d = np.asarray(event_dists, dtype=float)
    pool_mask = np.isfinite(s) & (s > 0) & (np.arange(n) + int(horizon) <= n - 1)
    if eligible is not None:
        pool_mask &= np.asarray(eligible, dtype=bool)
    pool = np.flatnonzero(pool_mask)
    if pool.size == 0:
        raise ValueError("empty eligible pool")
    g = _rng(rng)
    draws = pool[g.integers(0, pool.size, size=(ev_b.size, n_draws))]
    if exclude_radius > 0:
        for _ in range(100):
            bad = np.abs(draws - ev_b[:, None]) <= exclude_radius
            if not bad.any():
                break
            draws[bad] = pool[g.integers(0, pool.size, size=int(bad.sum()))]
    bars = draws.ravel()
    d_rep = np.repeat(ev_d, n_draws)
    sign = 1.0 if side == "buy" else -1.0
    levels = c[bars] + sign * d_rep * s[bars]
    hit, k = first_passage_at(high, low, bars, levels, side, horizon, ref=None, censor=True)
    return pd.DataFrame({"event": np.repeat(np.arange(ev_b.size), n_draws), "event_bar": np.repeat(ev_b, n_draws),
                         "d": d_rep, "bar": bars, "level": levels, "hit": hit, "bars_to_hit": k})
