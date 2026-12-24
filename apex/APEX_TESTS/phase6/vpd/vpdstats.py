"""vpdstats: helpers for vpd.py (VALIDATION_PLAN §3.4 P6-F1, §3.5 VP-D, §3.7, §5).

Statistics come from apexstats (apex/validation/python/apexstats.py) where it has them: Wilson intervals, Brier, log
loss, ECE, the logistic calibration slope, Newey-West long-run variance with Andrews lags, Benjamini-Hochberg. This
file adds what the plan needs on top: strict O1 trade-through labels, calendar-week blocks (Monday 00:00 UTC), the
week-block bootstrap, the §5 item 4 rule (every interval uses the larger of the bootstrap SE and the HAC SE), the
Hazen quantile (MATH F-38), Kupiec and Christoffersen likelihood-ratio tests (DEV-69 V-12), the finite-sample cone
reference 0.8c/(c + 1) (DEV-69 V-10) and the descriptive-flag p-value used for Benjamini-Hochberg (§3.5 last line).

Nothing here reads a file. Every function is pure (numpy in, numbers out); randomness takes an explicit seed.
"""
from __future__ import annotations

import math
import os
import sys
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STATS_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "..", "validation", "python"))
if STATS_DIR not in sys.path:
    sys.path.insert(0, STATS_DIR)

import apexstats as AS  # noqa: E402

from scipy import stats as _st  # noqa: E402  (apexstats depends on scipy already)

Z95 = 1.959963984540054
Z_MDE = Z95 + 0.8416212335729143            # two-sided alpha 0.05, power 0.80 -> 2.80 (VP §3.4 P6-M1 convention)
MIN_BLOCKS = 30                              # DEV-22: an interval on < 30 blocks is approximate and supports no
                                             # non-protective verdict before a same-shape null calibration
WEEK_MS = 7 * 86400 * 1000
MONDAY0_MS = 4 * 86400 * 1000                # 1970-01-05 00:00 UTC is the first Monday after the epoch


# ---------------------------------------------------------------------------------------------------------------------
# Small numeric helpers
# ---------------------------------------------------------------------------------------------------------------------

def rhu(x: float) -> int:
    """Pine math.round: floor(x + 0.5)."""
    return int(math.floor(x + 0.5))


def week_id(ms) -> np.ndarray:
    """Calendar week (Monday 00:00 UTC) of epoch-ms bar times (VP §3.4 notation: blocks g = calendar weeks)."""
    a = np.asarray(ms, dtype=np.int64)
    return (a - MONDAY0_MS) // WEEK_MS


def finite(x) -> np.ndarray:
    return np.isfinite(np.asarray(x, dtype=float))


def hazen(sorted_vals: Sequence[float], p: float) -> float:
    """MATH F-38 Hazen quantile (Hyndman-Fan type 5) of an ascending sequence, p in [0, 100]; empty -> nan.
    Same formula as phase5 ref_s11_cone.hazen (tests check the two agree)."""
    n = len(sorted_vals)
    if n == 0:
        return math.nan
    kap = p * n / 100.0 - 0.5
    if kap <= 0:
        return float(sorted_vals[0])
    if kap >= n - 1:
        return float(sorted_vals[n - 1])
    i = int(math.floor(kap))
    f = kap - i
    return float(sorted_vals[i]) * (1.0 - f) + float(sorted_vals[i + 1]) * f


def anchors_for(H: int) -> List[int]:
    """MATH F-37 anchors K(H) = {1, 3, round(H/6), round(H/3), round(H/2), round(2H/3), round(5H/6), H} (Pine round),
    de-duplicated, ascending, inside 1..H (same as phase5 ref_s11_cone.anchors_for; tests check)."""
    H = int(H)
    ks = [1, 3, rhu(H / 6), rhu(H / 3), rhu(H / 2), rhu(2 * H / 3), rhu(5 * H / 6), H]
    return sorted({k for k in ks if 1 <= k <= H})


def finite_sample_cover(c) -> np.ndarray:
    """DEV-69 V-10: the finite-sample expectation of a correct Hazen [q10, q90] band from c effective reference windows,
    0.8 c / (c + 1) (0.769 at c = 25, 0.776 at c = 33)."""
    c = np.asarray(c, dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return 0.8 * c / (c + 1.0)


# ---------------------------------------------------------------------------------------------------------------------
# Outcomes
# ---------------------------------------------------------------------------------------------------------------------

def strict_reach(high, low, t, level, side, H) -> np.ndarray:
    """O1 / O5 label (ARCH §10.1): the level is traded through within H bars after t, strictly (high > level for a
    level above, side +1; low < level for a level below, side -1); equality is not a hit. Window bars t+1 .. t+H.
    A window cut by the end of the data is censored (nan) whether or not a hit was seen in its observed part:
    keeping only the cut windows that hit would select on the outcome and bias every reach rate and CITL upward.
    `side` and `H` may be scalars or per-observation arrays."""
    hi = np.asarray(high, dtype=float)
    lo = np.asarray(low, dtype=float)
    n = hi.size
    t = np.asarray(t, dtype=np.int64)
    lev = np.asarray(level, dtype=float)
    m = t.size
    side = np.broadcast_to(np.asarray(side, dtype=np.int64), (m,))
    Hs = np.broadcast_to(np.asarray(H, dtype=np.int64), (m,))
    hit = np.zeros(m, dtype=bool)
    valid = np.isfinite(lev) & (t >= 0) & (t < n)
    for k in range(1, int(Hs.max(initial=0)) + 1):
        j = t + k
        act = valid & (~hit) & (j < n) & (k <= Hs)
        if not act.any():
            continue
        jj = j[act]
        up = side[act] > 0
        h = np.where(up, hi[jj] > lev[act], lo[jj] < lev[act])
        idx = np.flatnonzero(act)
        hit[idx[h]] = True
    y = hit.astype(float)
    incomplete = (t + Hs) > (n - 1)
    y[incomplete] = np.nan
    y[~valid] = np.nan
    return y


# ---------------------------------------------------------------------------------------------------------------------
# Dependence: HAC and the week-block bootstrap (VP §5 item 4)
# ---------------------------------------------------------------------------------------------------------------------

def se_hac_mean(psi) -> float:
    """HAC (Newey-West, Bartlett kernel, Andrews lags) standard error of the mean of a time-ordered series."""
    x = np.asarray(psi, dtype=float)
    x = x[np.isfinite(x)]
    n = x.size
    if n < 3:
        return math.nan
    if np.allclose(x, x[0]):
        return 0.0
    L = min(AS.andrews_lags(x), n - 1)
    return float(math.sqrt(max(nw_lrv_fft(x, L), 0.0) / n))


def nw_lrv_fft(x, L: int) -> float:
    """Newey-West (Bartlett) long-run variance gamma_0 + 2 sum_{j<=L} (1 - j/(L+1)) gamma_j, with the autocovariances
    (divisor n, as apexstats.autocovariances) from one FFT, so Andrews' bandwidth stays cheap on long, persistent
    series (overlapping-window labels). Equal to apexstats.newey_west_lrv(x, lags=L) (tests check)."""
    a = np.asarray(x, dtype=float)
    a = a - a.mean()
    n = a.size
    L = int(max(0, min(L, n - 1)))
    m = 1 << int(math.ceil(math.log2(2 * n)))
    fa = np.fft.rfft(a, m)
    g = np.fft.irfft(fa * np.conj(fa), m)[: L + 1] / n
    j = np.arange(1, L + 1)
    return float(g[0] + 2.0 * np.sum((1.0 - j / (L + 1.0)) * g[1:]))


def se_iid_mean(psi) -> float:
    x = np.asarray(psi, dtype=float)
    x = x[np.isfinite(x)]
    if x.size < 2:
        return math.nan
    return float(np.std(x, ddof=1) / math.sqrt(x.size))


class WeekBoot:
    """Week-block (cluster) bootstrap: whole calendar weeks are resampled with replacement; observations of a week
    stay together. `weeks` is one week id per observation (pooled across datasets: VP §3.4 "pooled across
    instruments")."""

    def __init__(self, weeks, B: int, seed: int):
        w = np.asarray(weeks, dtype=np.int64)
        self.B, self.seed = int(B), int(seed)
        self.uniq, inv = np.unique(w, return_inverse=True)
        order = np.argsort(inv, kind="mergesort")
        counts = np.bincount(inv, minlength=self.uniq.size)
        self.groups = np.split(order, np.cumsum(counts)[:-1]) if self.uniq.size else []
        self.G = int(self.uniq.size)

    def draws(self):
        rng = np.random.default_rng(self.seed)
        for _ in range(self.B):
            pick = rng.integers(0, self.G, self.G)
            yield np.concatenate([self.groups[i] for i in pick]) if self.G else np.zeros(0, dtype=np.int64)

    def dist(self, stat: Callable[[np.ndarray], float]) -> np.ndarray:
        if self.G < 2 or self.B < 2:
            return np.full(0, np.nan)
        out = np.array([stat(ix) for ix in self.draws()], dtype=float)
        return out[np.isfinite(out)]


def interval(est: float, se_boot: float, se_hac: float, boot: Optional[np.ndarray] = None, n_blocks: int = 0,
             n_eff: float = math.nan) -> Dict[str, object]:
    """VP §5 item 4: the reported 95% interval is est +- 1.96 * max(bootstrap SE, HAC SE); the percentile bootstrap
    interval is shown beside it. Small samples (< 20 blocks or n_eff < 30, VP §5 item 8) are labelled approximate."""
    ses = [s for s in (se_boot, se_hac) if s is not None and np.isfinite(s)]
    se = max(ses) if ses else math.nan
    r: Dict[str, object] = {"est": _f(est), "se_boot": _f(se_boot), "se_hac": _f(se_hac), "se": _f(se),
                            "ci": [_f(est - Z95 * se), _f(est + Z95 * se)] if np.isfinite(se) else [None, None],
                            "mde": _f(Z_MDE * se) if np.isfinite(se) else None, "blocks": int(n_blocks)}
    if boot is not None and boot.size >= 20:
        r["ci_pct"] = [_f(np.quantile(boot, 0.025)), _f(np.quantile(boot, 0.975))]
    approx = (n_blocks and n_blocks < MIN_BLOCKS) or (np.isfinite(n_eff) and n_eff < 30)
    if approx:
        r["label"] = (f"approximate (fewer than {MIN_BLOCKS} blocks or n_eff < 30; VP §5 items 4 and 8 as amended by "
                      "DEV-22: supports no non-protective verdict before a same-shape null calibration)")
    return r


def _f(x) -> Optional[float]:
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def rate_row(y, weeks, B: int, seed: int, n_eff: Optional[float] = None) -> Dict[str, object]:
    """A rate with n and an interval (VP §5 item 8). y: 0/1 time-ordered (nan dropped). Wilson on the effective n:
    n_eff given (e.g. count * S / H for cone origins), else n / deff with deff = max(1, (SE_HAC / SE_iid)^2) (VP §5
    item 4: deff = V / sum p(1 - p)). The HAC/bootstrap interval of §5 item 4 is reported beside it."""
    y = np.asarray(y, dtype=float)
    w = np.asarray(weeks)
    ok = np.isfinite(y)
    y, w = y[ok], w[ok]
    n = int(y.size)
    if n == 0:
        return {"n": 0, "rate": None, "ci": [None, None], "note": "no observations"}
    p = float(y.mean())
    sh, si = se_hac_mean(y), se_iid_mean(y)
    deff = 1.0
    if np.isfinite(sh) and np.isfinite(si) and si > 0:
        deff = max(1.0, (sh / si) ** 2)
    ne = float(n_eff) if n_eff is not None else n / deff
    lo, hi = AS.wilson_ci(p * ne, ne) if ne > 0 else (math.nan, math.nan)
    wb = WeekBoot(w, B, seed)
    bd = wb.dist(lambda ix: float(y[ix].mean()) if ix.size else math.nan)
    sb = float(np.std(bd, ddof=1)) if bd.size > 1 else math.nan
    r = {"n": n, "n_eff": _f(ne), "deff": _f(deff), "rate": p, "ci": [_f(lo), _f(hi)], "ci_kind": "Wilson on n_eff",
         "hac": interval(p, sb, sh, bd, wb.G, ne)}
    if ne < 30:
        r["label"] = "approximate (n_eff < 30)"
    return r


# ---------------------------------------------------------------------------------------------------------------------
# Probability scoring (VP §3.7 forecast metrics; P6-P1b noise floor)
# ---------------------------------------------------------------------------------------------------------------------

def ece10(p, y) -> float:
    return float(AS.expected_calibration_error(p, y, bins=10, strategy="uniform")["ece"])


def ece_noise_floor(p, n_sim: int = 500, seed: int = 20261218) -> float:
    """ECE_0: the median ECE of n_sim perfectly calibrated streams with the same displayed values (y ~ Bernoulli(p)),
    10 uniform bins and the same n (VP §3.4 P6-P1b's definition, reused as §3.7's 'noise floor')."""
    p = np.asarray(p, dtype=float)
    if p.size == 0:
        return math.nan
    rng = np.random.default_rng(seed)
    vals = [ece10(p, (rng.random(p.size) < p).astype(float)) for _ in range(int(n_sim))]
    return float(np.median(vals))


def slope_hac_se(p, y, fit: Dict[str, object]) -> float:
    """HAC SE of the logistic calibration slope (VP §5 item 4: the larger of the bootstrap and the HAC SE is used).
    The MLE's influence values psi_i = n [ (X'WX)^-1 x_i (y_i - mu_i) ]_slope (x_i = (1, logit p_i)) have mean
    b_hat - b to first order, so the Newey-West SE of their mean is the slope's HAC SE (the iid SE from the inverse
    Hessian ignores the overlap of H-bar windows)."""
    if not fit.get("converged"):
        return math.nan
    p = np.asarray(p, dtype=float)
    y = np.asarray(y, dtype=float)
    q = np.clip(p, 1e-9, 1 - 1e-9)
    X = np.column_stack([np.ones_like(q), np.log(q / (1 - q))])
    mu = 1.0 / (1.0 + np.exp(-(X @ np.array([float(fit["intercept"]), float(fit["slope"])]))))
    Hm = X.T @ (X * (mu * (1 - mu))[:, None])
    try:
        infl = np.linalg.solve(Hm, (X * (y - mu)[:, None]).T)      # 2 x n
    except np.linalg.LinAlgError:
        return math.nan
    return se_hac_mean(y.size * infl[1])


def prob_metrics(p, y, weeks, B: int, seed: int, n_sim: int = 500, slope_boot: int = 200) -> Dict[str, object]:
    """Brier, log loss, CITL = mean(y - p) with its §5 interval, the logistic calibration slope (its §5 interval
    est +- 1.96 max(week-block bootstrap SE over `slope_boot` replicates, HAC SE), with the iid SE and the percentile
    bootstrap interval beside it), ECE (10 uniform bins), its noise floor ECE_0 and ECE_deb = ECE - ECE_0."""
    p = np.asarray(p, dtype=float)
    y = np.asarray(y, dtype=float)
    w = np.asarray(weeks)
    ok = np.isfinite(p) & np.isfinite(y)
    p, y, w = np.clip(p[ok], 1e-6, 1 - 1e-6), y[ok], w[ok]
    n = int(p.size)
    if n < 10:
        return {"n": n, "note": "fewer than 10 scored observations: not computed"}
    psi = y - p
    citl = float(psi.mean())
    wb = WeekBoot(w, B, seed)
    bd = wb.dist(lambda ix: float(psi[ix].mean()))
    sb = float(np.std(bd, ddof=1)) if bd.size > 1 else math.nan
    sl = AS.calibration_slope(p, y)
    slope_ci = [None, None]
    sd = np.full(0, np.nan)
    if slope_boot and wb.G >= 2:
        wb2 = WeekBoot(w, slope_boot, seed + 1)
        sd = wb2.dist(lambda ix: AS.calibration_slope(p[ix], y[ix])["slope"] if ix.size > 10 else math.nan)
        if sd.size >= 20:
            slope_ci = [_f(np.quantile(sd, 0.025)), _f(np.quantile(sd, 0.975))]
    se_hac_slope = slope_hac_se(p, y, sl)
    e = ece10(p, y)
    e0 = ece_noise_floor(p, n_sim, seed + 2)
    return {"n": n, "base_rate": float(y.mean()), "mean_p": float(p.mean()),
            "brier": float(AS.brier_score(p, y)), "log_loss": float(AS.log_loss(p, y)),
            "citl": interval(citl, sb, se_hac_mean(psi), bd, wb.G, n),
            "slope": {"est": _f(sl["slope"]), "se_iid": _f(sl["se_slope"]), "ci_week_boot": slope_ci,
                      "converged": bool(sl["converged"]),
                      "interval": interval(sl["slope"], float(np.std(sd, ddof=1)) if sd.size > 1 else math.nan,
                                           se_hac_slope, sd, wb.G, n)},
            "ece": e, "ece0": e0, "ece_deb": e - e0}


# ---------------------------------------------------------------------------------------------------------------------
# Interval-forecast tests (DEV-69 V-12)
# ---------------------------------------------------------------------------------------------------------------------

def _xlogy(x: float, y: float) -> float:
    return 0.0 if x == 0 else x * math.log(y)


def kupiec_pof(fails, p0: float) -> Dict[str, object]:
    """Kupiec (1995) proportion-of-failures LR = -2 ln[(1-p0)^(n-x) p0^x / ((1-x/n)^(n-x) (x/n)^x)] ~ chi2(1)."""
    f = np.asarray(fails, dtype=float)
    f = f[np.isfinite(f)]
    n, x = int(f.size), int(f.sum())
    if n == 0 or not (0 < p0 < 1):
        return {"n": n, "x": x, "lr": None, "p": None}
    ph = x / n
    ll0 = _xlogy(n - x, 1 - p0) + _xlogy(x, p0)
    ll1 = _xlogy(n - x, 1 - ph) + _xlogy(x, ph)
    lr = max(0.0, -2.0 * (ll0 - ll1))
    return {"n": n, "x": x, "p0": p0, "fail_rate": ph, "lr": lr, "p": float(_st.chi2.sf(lr, 1))}


def christoffersen(fails, p0: float) -> Dict[str, object]:
    """Christoffersen (1998): LR_ind (first-order Markov independence of the failure sequence) ~ chi2(1) and
    LR_cc = LR_pof(p0) + LR_ind ~ chi2(2)."""
    f = np.asarray(fails, dtype=float)
    f = f[np.isfinite(f)].astype(int)
    if f.size < 2:
        return {"n": int(f.size), "lr_ind": None, "p_ind": None, "lr_cc": None, "p_cc": None}
    a, b = f[:-1], f[1:]
    n00 = int(np.sum((a == 0) & (b == 0)))
    n01 = int(np.sum((a == 0) & (b == 1)))
    n10 = int(np.sum((a == 1) & (b == 0)))
    n11 = int(np.sum((a == 1) & (b == 1)))
    pi0 = n01 / (n00 + n01) if (n00 + n01) else 0.0
    pi1 = n11 / (n10 + n11) if (n10 + n11) else 0.0
    pi = (n01 + n11) / (n00 + n01 + n10 + n11)
    ll_r = _xlogy(n00 + n10, 1 - pi) + _xlogy(n01 + n11, pi)
    ll_u = _xlogy(n00, 1 - pi0) + _xlogy(n01, pi0) + _xlogy(n10, 1 - pi1) + _xlogy(n11, pi1)
    lr_ind = max(0.0, -2.0 * (ll_r - ll_u))
    pof = kupiec_pof(f, p0)
    lr_cc = (pof["lr"] or 0.0) + lr_ind
    return {"n": int(f.size), "n00": n00, "n01": n01, "n10": n10, "n11": n11, "lr_ind": lr_ind,
            "p_ind": float(_st.chi2.sf(lr_ind, 1)), "lr_cc": lr_cc, "p_cc": float(_st.chi2.sf(lr_cc, 2))}


# ---------------------------------------------------------------------------------------------------------------------
# Rank correlation, run statistics, descriptive flags
# ---------------------------------------------------------------------------------------------------------------------

def spearman(x, y) -> float:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if x.size < 3 or np.all(x == x[0]) or np.all(y == y[0]):
        return math.nan
    rx, ry = _st.rankdata(x), _st.rankdata(y)
    return float(np.corrcoef(rx, ry)[0, 1])


def expected_changes_shuffled(seq) -> float:
    """Expected number of adjacent changes in a uniformly random permutation of the multiset `seq`:
    (N - 1) * (1 - sum n_k (n_k - 1) / (N (N - 1)))."""
    s = np.asarray(seq)
    N = s.size
    if N < 2:
        return math.nan
    _, cnt = np.unique(s, return_counts=True)
    same = float(np.sum(cnt * (cnt - 1))) / (N * (N - 1))
    return (N - 1) * (1.0 - same)


def band_flag_p(est: Optional[float], se: Optional[float], lo: float, hi: float) -> Optional[float]:
    """p-value of a descriptive flag 'outside the reference band [lo, hi]': 1 inside the band; outside it, the
    two-sided normal p of the distance to the nearer edge in SE units. None when est or se is missing."""
    if est is None or se is None or not np.isfinite(est) or not np.isfinite(se):
        return None
    if lo <= est <= hi:
        return 1.0
    d = (lo - est) if est < lo else (est - hi)
    if se <= 0:
        return 0.0
    return float(2.0 * _st.norm.sf(d / se))


def bh(pvals: Sequence[Optional[float]], q: float = 0.10) -> Tuple[List[bool], List[Optional[float]]]:
    """Benjamini-Hochberg at q over the finite p-values (apexstats.benjamini_hochberg); None stays None / False."""
    arr = np.array([np.nan if v is None else float(v) for v in pvals], dtype=float)
    rej, adj = AS.benjamini_hochberg(arr, q=q, method="bh")
    return [bool(r) for r in rej], [_f(a) for a in adj]


def wilson(k: float, n: float) -> Tuple[Optional[float], Optional[float]]:
    if not n or n <= 0:
        return None, None
    lo, hi = AS.wilson_ci(k, n)
    return _f(lo), _f(hi)
