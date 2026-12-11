"""E16 statistics: day-block bootstrap, Wilson, DSR, PBO (CSCV), BH, Holm.
DSR / PBO / BH / Holm follow E2_signals/e2engine.py (same formulas), re-implemented here to keep E16 standalone."""
import itertools
import math

import numpy as np
from scipy import stats

B_BOOT = 1000
BLOCK = 5
SEED = 20261128


def _day_index(days):
    u, inv = np.unique(np.asarray(days).astype("datetime64[D]"), return_inverse=True)
    return u, inv


def _block_idx(nd, B, block, rng):
    nb = int(math.ceil(nd / block))
    starts = rng.integers(0, nd, size=(B, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % nd
    return idx.reshape(B, -1)[:, :nd]


def boot_mean(x, days, B=B_BOOT, block=BLOCK, seed=SEED):
    """Mean of per-event x with a moving-block bootstrap over trading days. Returns mean, lo, hi, p(mean<=0) one-sided."""
    x = np.asarray(x, float)
    m = np.isfinite(x)
    x = x[m]
    if len(x) < 2:
        return (float(x.mean()) if len(x) else np.nan), np.nan, np.nan, np.nan
    u, inv = _day_index(np.asarray(days)[m])
    nd = len(u)
    s = np.bincount(inv, weights=x, minlength=nd)
    cnt = np.bincount(inv, minlength=nd).astype(float)
    rng = np.random.default_rng(seed)
    idx = _block_idx(nd, B, block, rng)
    bs = s[idx].sum(1) / np.maximum(cnt[idx].sum(1), 1)
    mu = x.mean()
    lo, hi = np.percentile(bs, [2.5, 97.5])
    p = (np.sum(bs <= 0) + 1) / (B + 1)
    return float(mu), float(lo), float(hi), float(p)


def boot_diff_kept(x, keep, days, B=B_BOOT, block=BLOCK, seed=SEED):
    """Paired day-block bootstrap of mean(x[keep]) - mean(x). Returns diff, lo, hi, p(diff<=0)."""
    x = np.asarray(x, float); keep = np.asarray(keep, bool)
    m = np.isfinite(x)
    x, keep = x[m], keep[m]
    if keep.sum() < 2:
        return np.nan, np.nan, np.nan, np.nan
    u, inv = _day_index(np.asarray(days)[m])
    nd = len(u)
    sa = np.bincount(inv, weights=x, minlength=nd); ca = np.bincount(inv, minlength=nd).astype(float)
    sk = np.bincount(inv, weights=x * keep, minlength=nd); ck = np.bincount(inv, weights=keep.astype(float), minlength=nd)
    rng = np.random.default_rng(seed)
    idx = _block_idx(nd, B, block, rng)
    d = sk[idx].sum(1) / np.maximum(ck[idx].sum(1), 1) - sa[idx].sum(1) / np.maximum(ca[idx].sum(1), 1)
    obs = x[keep].mean() - x.mean()
    lo, hi = np.percentile(d, [2.5, 97.5])
    return float(obs), float(lo), float(hi), float((np.sum(d <= 0) + 1) / (B + 1))


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan, np.nan
    p = k / n
    den = 1 + z * z / n
    cen = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, cen - hw, cen + hw


def deflated_sharpe(daily, sr_trials, N):
    """Bailey & Lopez de Prado (2014). daily: per-day returns of the strategy; sr_trials: per-day SRs of all trials."""
    daily = np.asarray(daily, float)
    T = len(daily)
    if T < 10 or daily.std(ddof=1) == 0 or N < 2:
        return np.nan, np.nan, np.nan
    sr = daily.mean() / daily.std(ddof=1)
    g3 = stats.skew(daily)
    g4 = stats.kurtosis(daily, fisher=False)
    V = np.var(np.asarray(sr_trials, float)[np.isfinite(sr_trials)], ddof=1)
    em = 0.5772156649
    sr0 = math.sqrt(V) * ((1 - em) * stats.norm.ppf(1 - 1.0 / N) + em * stats.norm.ppf(1 - 1.0 / (N * math.e)))
    den = 1 - g3 * sr + (g4 - 1) / 4.0 * sr * sr
    if den <= 0:
        return np.nan, sr, sr0
    z = (sr - sr0) * math.sqrt(T - 1) / math.sqrt(den)
    return float(stats.norm.cdf(z)), float(sr), float(sr0)


def pbo_cscv(M, S=16):
    """M: T x N per-day returns. Returns PBO and the median logit (Bailey et al. 2017, CSCV)."""
    M = np.asarray(M, float)
    T, N = M.shape
    bl = T // S
    if bl < 2 or N < 2:
        return np.nan, np.nan
    M = M[:bl * S]
    B1 = M.reshape(S, bl, N).sum(axis=1)
    B2 = (M ** 2).reshape(S, bl, N).sum(axis=1)
    combos = np.array(list(itertools.combinations(range(S), S // 2)))
    mask = np.zeros((len(combos), S))
    mask[np.arange(len(combos))[:, None], combos] = 1.0
    cnt = bl * S // 2

    def sr(mk):
        s1 = mk @ B1; s2 = mk @ B2
        mu = s1 / cnt
        var = s2 / cnt - mu ** 2
        sd = np.sqrt(np.maximum(var, 0))
        return np.where(sd > 0, mu / np.where(sd > 0, sd, 1), 0.0)

    is_sr = sr(mask); oos_sr = sr(1.0 - mask)
    best = is_sr.argmax(axis=1)
    oos_best = oos_sr[np.arange(len(combos)), best]
    rank = (oos_sr < oos_best[:, None]).sum(axis=1) + 0.5 * ((oos_sr == oos_best[:, None]).sum(axis=1) - 1) + 1
    w = rank / (N + 1)
    lam = np.log(w / (1 - w))
    return float((lam <= 0).mean()), float(np.median(lam))


def bh(pvals, q=0.10):
    p = np.asarray(pvals, float)
    ok = np.isfinite(p)
    res = np.zeros(len(p), bool)
    if ok.sum() == 0:
        return res
    pv = p[ok]; m = len(pv)
    order = np.argsort(pv)
    thr = q * np.arange(1, m + 1) / m
    passed = pv[order] <= thr
    kmax = np.max(np.where(passed)[0]) + 1 if passed.any() else 0
    sel = np.zeros(m, bool)
    sel[order[:kmax]] = True
    res[np.where(ok)[0]] = sel
    return res


def holm(pvals, alpha=0.05):
    p = np.asarray(pvals, float)
    ok = np.isfinite(p)
    res = np.zeros(len(p), bool)
    pv = p[ok]; m = len(pv)
    order = np.argsort(pv)
    sel = np.zeros(m, bool)
    for i, j in enumerate(order):
        if pv[j] <= alpha / (m - i):
            sel[j] = True
        else:
            break
    res[np.where(ok)[0]] = sel
    return res


def max_dd(x):
    """Max drawdown of the cumulative sum of x (same units as x)."""
    x = np.asarray(x, float)
    if len(x) == 0:
        return 0.0
    eq = np.cumsum(x)
    peak = np.maximum.accumulate(np.r_[0.0, eq])[1:]
    return float(np.max(peak - eq))
