"""K7 risk mathematics: shared helpers (causal, documented).

Everything here is research code for the knowledge base, not production code.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats as st

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.abspath(os.path.join(HERE, "..", ".."))
if PY not in sys.path:
    sys.path.insert(0, PY)
import apexdata as ad  # noqa: E402
import apexstats as ax  # noqa: E402

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)


# ----------------------------------------------------------------------------------------------------------
# data
# ----------------------------------------------------------------------------------------------------------
def load(sym: str, tf: str, start=None, end=None) -> pd.DataFrame:
    df = ad.load(sym, tf, clean=True, start=start, end=end)
    return df[["time", "open", "high", "low", "close"]].reset_index(drop=True)


def wilder_atr(h, l, c, n=14):
    return ax.atr(h, l, c, n, method="wilder")


# ----------------------------------------------------------------------------------------------------------
# bracket simulator (T1, T5c)
# ----------------------------------------------------------------------------------------------------------
def bracket_trades(o, h, l, c, atr, k, m, H, side_fn, rule="stop_first", t_start=20, step=None,
                   max_gap_bars=None):
    """Sequential non-overlapping bracket trades.

    Decision at the close of bar t (atr[t] uses bars <= t); market entry at o[t+1]; target k*atr[t], stop m*atr[t]
    from the entry price; bars t+1 .. t+H scanned; a bar opening beyond a level fills at its open; both levels
    in one bar -> stop first ("stop_first") or target first ("target_first"); time exit at c[t+H].
    The next decision bar is the exit bar (step=None) or t+step (fixed schedule, may overlap when step < H).
    side_fn(i) -> +1/-1 for the i-th trade.
    Returns a DataFrame: t_dec, t_exit, side, entry, exit, S, reason ('T','S','time').
    """
    n = len(c)
    o, h, l, c, atr = (np.asarray(v, float).tolist() for v in (o, h, l, c, atr))
    rows = []
    t = t_start
    i = 0
    while t + 1 < n:
        a = atr[t]
        if not (a == a) or a <= 0:
            t += 1
            continue
        side = side_fn(i)
        e = o[t + 1]
        S = m * a
        D = k * a
        if side > 0:
            tgt, stp = e + D, e - S
        else:
            tgt, stp = e - D, e + S
        end = min(n - 1, t + H)
        if end <= t:
            break
        ex = None
        reason = None
        te = end
        for j in range(t + 1, end + 1):
            oj, hj, lj = o[j], h[j], l[j]
            if j > t + 1:                       # gap rules apply from the second bar (entry bar opens at e)
                if side > 0:
                    if oj <= stp:
                        ex, reason, te = oj, "S", j
                        break
                    if oj >= tgt:
                        ex, reason, te = oj, "T", j
                        break
                else:
                    if oj >= stp:
                        ex, reason, te = oj, "S", j
                        break
                    if oj <= tgt:
                        ex, reason, te = oj, "T", j
                        break
            if side > 0:
                hit_s = lj <= stp
                hit_t = hj >= tgt
            else:
                hit_s = hj >= stp
                hit_t = lj <= tgt
            if hit_s and hit_t:
                if rule == "stop_first":
                    ex, reason, te = stp, "S", j
                else:
                    ex, reason, te = tgt, "T", j
                break
            if hit_s:
                ex, reason, te = stp, "S", j
                break
            if hit_t:
                ex, reason, te = tgt, "T", j
                break
        if ex is None:
            ex, reason, te = c[end], "time", end
        rows.append((t, te, side, e, ex, S, reason))
        i += 1
        t = te if step is None else t + step
    return pd.DataFrame(rows, columns=["t_dec", "t_exit", "side", "entry", "exit", "S", "reason"])


def add_costs(tr: pd.DataFrame, spec) -> pd.DataFrame:
    tr = tr.copy()
    ce = np.array([spec.side_cost(p, "market") for p in tr.entry.values])
    cx = np.array([spec.side_cost(p, "limit" if r == "T" else "market") for p, r in zip(tr.exit.values, tr.reason.values)])
    tr["gross_R"] = tr.side * (tr.exit - tr.entry) / tr.S
    tr["cost_R"] = (ce + cx) / tr.S
    tr["net_R"] = tr.gross_R - tr.cost_R
    return tr


# ----------------------------------------------------------------------------------------------------------
# statistics
# ----------------------------------------------------------------------------------------------------------
def boot_mean_ci(x, block=10.0, n_boot=2000, seed=1, alpha=0.05):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if x.size < 5:
        return (float("nan"), float("nan"))
    r = ax.bootstrap_mean_ci(x, n_boot=n_boot, method="stationary", block=block, alpha=alpha,
                             rng=np.random.default_rng(seed))
    return float(r.ci_low), float(r.ci_high)


def wilson(k, n, alpha=0.05):
    lo, hi = ax.wilson_ci(k, n, alpha)
    return float(lo), float(hi)


def max_dd_frac(eq):
    """Max drawdown as a fraction of the running peak (eq > 0). eq is a 1-D array or 2-D (paths x time)."""
    eq = np.asarray(eq, float)
    peak = np.maximum.accumulate(eq, axis=-1)
    return np.max(1.0 - eq / peak, axis=-1)


def max_dd_abs(cum, axis=-1, start_zero=True):
    """Max drawdown of a cumulative P&L curve in its own units (2-D: paths x time)."""
    cum = np.asarray(cum, float)
    if start_zero:
        z = np.zeros(cum.shape[:-1] + (1,))
        cum = np.concatenate([z, cum], axis=-1)
    peak = np.maximum.accumulate(cum, axis=axis)
    return np.max(peak - cum, axis=axis)


def longest_dd(cum):
    """Longest stretch (in steps) spent below a previous peak, per path (2-D)."""
    cum = np.atleast_2d(np.asarray(cum, float))
    z = np.zeros((cum.shape[0], 1))
    cum = np.concatenate([z, cum], axis=1)
    peak = np.maximum.accumulate(cum, axis=1)
    under = cum < peak - 1e-12
    out = np.zeros(cum.shape[0], dtype=int)
    run = np.zeros(cum.shape[0], dtype=int)
    for j in range(cum.shape[1]):
        run = np.where(under[:, j], run + 1, 0)
        out = np.maximum(out, run)
    return out


def downside_dev(r, target=0.0):
    r = np.asarray(r, float)
    return float(np.sqrt(np.mean(np.minimum(r - target, 0.0) ** 2)))


def kupiec(x, n, p):
    """Kupiec POF LR for x exceedances in n days at expected rate p."""
    if n == 0:
        return float("nan"), float("nan")
    ph = x / n
    def ll(q):
        q = min(max(q, 1e-12), 1 - 1e-12)
        return (n - x) * math.log(1 - q) + x * math.log(q)
    lr = -2.0 * (ll(p) - ll(ph)) if 0 < x < n else -2.0 * (ll(p) - (0.0 if x == 0 else ll(ph)))
    if x == 0:
        lr = -2.0 * n * math.log(1 - p)
    return float(lr), float(1 - st.chi2.cdf(lr, 1))


def christoffersen(I):
    """Independence LR (first-order Markov) for a 0/1 hit sequence. Returns (LR_ind, p_ind)."""
    I = np.asarray(I, int)
    a, b = I[:-1], I[1:]
    n00 = int(np.sum((a == 0) & (b == 0)))
    n01 = int(np.sum((a == 0) & (b == 1)))
    n10 = int(np.sum((a == 1) & (b == 0)))
    n11 = int(np.sum((a == 1) & (b == 1)))
    def xlogy(x, y):
        return 0.0 if x == 0 else x * math.log(y)
    p01 = n01 / max(n00 + n01, 1)
    p11 = n11 / max(n10 + n11, 1)
    p1 = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)
    l0 = xlogy(n00 + n10, 1 - p1) + xlogy(n01 + n11, p1)
    l1 = xlogy(n00, 1 - p01) + xlogy(n01, p01) + xlogy(n10, 1 - p11) + xlogy(n11, p11)
    lr = -2.0 * (l0 - l1)
    return float(lr), float(1 - st.chi2.cdf(lr, 1))


def cf_z(z, S, K):
    """Cornish-Fisher quantile transform (K = excess kurtosis parameter)."""
    return z + (z * z - 1) * S / 6 + (z ** 3 - 3 * z) * K / 24 - (2 * z ** 3 - 5 * z) * S * S / 36


def cf_in_domain(S, K):
    """Maillard (2012) bijectivity domain of the CF transform (in parameter space)."""
    s, k = S / 6.0, K / 24.0
    return (9 * k * k - (3 + 33 * s * s) * k + 30 * s ** 4 + 7 * s * s) <= 0 and abs(S) <= 6 * (math.sqrt(2) - 1)


def fast_stationary_mean_ci(x, block=10.0, n_boot=2000, seed=1, alpha=0.05):
    """Exact Politis-Romano stationary bootstrap of the MEAN (circular, geometric block lengths with mean
    `block`), computed with circular prefix sums so that each replicate costs O(n/block). Percentile CI."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = x.size
    if n < 5:
        return (float("nan"), float("nan"))
    r = np.random.default_rng(seed)
    P_ = np.concatenate([[0.0], np.cumsum(np.concatenate([x, x]))])      # prefix sums of the doubled series
    p = 1.0 / block
    nb = int(n * p * 1.5) + 50                                             # blocks drawn per replicate (enough)
    means = np.empty(n_boot)
    for b in range(n_boot):
        L = r.geometric(p, size=nb)
        cl = np.cumsum(L)
        k = int(np.searchsorted(cl, n))                                    # block index that crosses n
        while k >= nb:                                                     # rare: draw more
            L = np.concatenate([L, r.geometric(p, size=nb)])
            cl = np.cumsum(L)
            nb = L.size
            k = int(np.searchsorted(cl, n))
        L = L[: k + 1].copy()
        L[-1] -= cl[k] - n                                                 # truncate the last block
        L = np.minimum(L, n)                                               # a block never wraps more than once
        s = r.integers(0, n, size=L.size)
        means[b] = (P_[s + L] - P_[s]).sum() / n
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)
