"""K8 helper library: crossing-rate theory, stationary bootstrap weights, White's Reality Check and Hansen's SPA,
Wilder ATR, confirmed pivots, day-block bootstrap of shares. numpy + scipy only (runs in apexvenv and in
venv_E16_setups).

References (see the KB documents for verification status):
  White (2000), Econometrica 68(5): Reality Check, max of sqrt(T)*mean, bootstrap recentred at the sample means.
  Hansen (2005), JBES 23(4): SPA, studentized, recentring functions g_l, g_c, g_u.
  Politis & Romano (1994), JASA 89: stationary bootstrap (geometric block lengths).
"""
import math

import numpy as np
from scipy import stats


# ---------------------------------------------------------------- crossing theory (T0.1)
def phi2(u, v, rho):
    """Bivariate standard normal CDF P(X <= u, Y <= v) with correlation rho."""
    cov = np.array([[1.0, rho], [rho, 1.0]])
    return float(stats.multivariate_normal(mean=[0.0, 0.0], cov=cov).cdf([u, v]))


def upcross_prob(u, rho):
    """Per-step probability P(X_{t-1} < u <= X_t) for a stationary Gaussian sequence with lag-1 correlation rho."""
    return float(stats.norm.cdf(u) - phi2(u, u, rho))


def mean_run_above(u, rho):
    """Expected length of a run with X >= u: P(X >= u) / P(up-crossing)."""
    return float((1.0 - stats.norm.cdf(u)) / upcross_prob(u, rho))


# ---------------------------------------------------------------- price helpers
def atr_wilder(high, low, close, n=14):
    high, low, close = (np.asarray(a, float) for a in (high, low, close))
    tr = np.empty_like(high)
    tr[0] = high[0] - low[0]
    pc = close[:-1]
    tr[1:] = np.maximum(high[1:] - low[1:], np.maximum(np.abs(high[1:] - pc), np.abs(low[1:] - pc)))
    out = np.full_like(tr, np.nan)
    if len(tr) < n:
        return out
    out[n - 1] = tr[:n].mean()
    for i in range(n, len(tr)):
        out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def pivots(high, low, p=3):
    """Confirmed fractal pivots (E2 A2): swing high at i if H_i > max(H[i-p:i]) and H_i >= max(H[i+1:i+p+1]);
    usable from bar i + p. Returns boolean arrays (sh, sl) indexed by the pivot bar i."""
    h = np.asarray(high, float); l = np.asarray(low, float)
    n = len(h)
    sh = np.zeros(n, bool); sl = np.zeros(n, bool)
    for i in range(p, n - p):
        if h[i] > h[i - p:i].max() and h[i] >= h[i + 1:i + p + 1].max():
            sh[i] = True
        if l[i] < l[i - p:i].min() and l[i] <= l[i + 1:i + p + 1].min():
            sl[i] = True
    return sh, sl


# ---------------------------------------------------------------- bootstrap
def stationary_indices(T, B, mean_block, rng):
    """B x T index matrix of the Politis-Romano stationary bootstrap (circular wrap)."""
    p = 1.0 / mean_block
    newb = rng.random((B, T)) < p
    newb[:, 0] = True
    starts = rng.integers(0, T, size=(B, T))
    pos = np.where(newb, np.arange(T)[None, :], 0)
    last = np.maximum.accumulate(pos, axis=1)                       # position of the current block's start
    st = np.take_along_axis(starts, last, axis=1)
    return (st + (np.arange(T)[None, :] - last)) % T


def weights_from_indices(idx, T):
    """Count matrix W (B x T): W[b, t] = number of times t appears in bootstrap sample b."""
    B = idx.shape[0]
    flat = (idx + (np.arange(B) * T)[:, None]).ravel()
    return np.bincount(flat, minlength=B * T).reshape(B, T).astype(float)


def boot_means(D, B=2000, mean_block=5.0, seed=20261204):
    """Bootstrap means (B x N) of the columns of D (T x N) under the stationary bootstrap."""
    D = np.asarray(D, float)
    T = D.shape[0]
    rng = np.random.default_rng(seed)
    out = np.empty((B, D.shape[1]))
    chunk = 250
    for s in range(0, B, chunk):
        b = min(chunk, B - s)
        W = weights_from_indices(stationary_indices(T, b, mean_block, rng), T)
        out[s:s + b] = W @ D / T
    return out


def reality_check_spa(D, B=2000, mean_block=5.0, seed=20261204):
    """White's RC and Hansen's SPA (c, l, u) for H0: max_k E[D_k] <= 0 (benchmark = 0, larger = better).

    D: T x N matrix of performance differentials (strategy minus benchmark), one row per period.
    Columns with zero variance are dropped (they can never reject and break studentization).
    Returns dict with the statistics, p-values, N used, T, and the best column's index and t-stat.
    """
    D = np.asarray(D, float)
    keep = D.std(0) > 0
    D = D[:, keep]
    T, N = D.shape
    m = D.mean(0)
    mb = boot_means(D, B=B, mean_block=mean_block, seed=seed)       # B x N
    dev = math.sqrt(T) * (mb - m[None, :])                         # sqrt(T)(mean* - mean)
    omega = dev.std(0, ddof=1)
    omega = np.where(omega > 0, omega, np.nan)
    # White RC (unstudentized, recentred at the sample mean = least favourable configuration)
    V = math.sqrt(T) * m.max()
    Vb = dev.max(1)
    p_rc = float(np.mean(Vb >= V))
    # Hansen SPA (studentized)
    tstat = math.sqrt(T) * m / omega
    T_spa = max(0.0, float(np.nanmax(tstat)))
    thr = -math.sqrt(2.0 * math.log(math.log(T)))
    mu_c = np.where(tstat >= thr, 0.0, m)          # recentring: clearly poor models keep their (negative) mean
    mu_l = np.minimum(m, 0.0)
    out = dict(T=T, N=N, N_dropped=int((~keep).sum()), V_rc=V, p_rc=p_rc, T_spa=T_spa,
               best=int(np.nanargmax(tstat)), best_t=float(np.nanmax(tstat)), best_mean=float(m[np.nanargmax(tstat)]),
               n_poor=int(np.sum(tstat < thr)), keep_mask=keep)
    for name, mu in (("c", mu_c), ("l", mu_l), ("u", np.zeros_like(m))):
        Tb = np.maximum(0.0, np.nanmax((dev + math.sqrt(T) * mu[None, :]) / omega[None, :], axis=1))
        out[f"p_spa_{name}"] = float(np.mean(Tb >= T_spa)) if T_spa > 0 else 1.0
    return out


def day_block_share_ci(flags, B=2000, block=5, seed=20261204, alpha=0.05):
    """Share of True in a day-ordered boolean vector with a moving-block bootstrap CI over days."""
    x = np.asarray(flags, float)
    n = len(x)
    rng = np.random.default_rng(seed)
    nb = int(math.ceil(n / block))
    starts = rng.integers(0, n, size=(B, nb))
    idx = ((starts[:, :, None] + np.arange(block)[None, None, :]) % n).reshape(B, -1)[:, :n]
    bs = x[idx].mean(1)
    lo, hi = np.percentile(bs, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(x.mean()), float(lo), float(hi)
