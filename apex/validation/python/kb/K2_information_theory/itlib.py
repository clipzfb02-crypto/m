"""K2_information_theory: estimators, causal complexity features and data loaders.

Everything here is written from the published definitions (no third-party code copied):
  - discrete entropy: plug-in, Miller-Madow (1955), Grassberger (2003) digamma form, James-Stein shrinkage
    (Hausser & Strimmer 2009);
  - KSG mutual information, estimator I(1) (Kraskov, Stoegbauer & Grassberger 2004, eq. 8), max norm;
  - KSG conditional MI (Frenzel & Pompe 2007 form, as used by Runge 2018);
  - discrete-continuous MI (Ross 2014), following the counting convention of scikit-learn 1.9's
    _compute_mi_cd (read locally) but WITHOUT clipping negative estimates at 0;
  - permutation entropy (Bandt & Pompe 2002; ties ordered by occurrence, the original convention);
  - sample entropy (Richman & Moorman 2000; m, r = 0.2 SD, self-matches excluded, N-m templates);
  - Lempel-Ziv 1976 complexity (Kaspar-Schuster counting), normalised c*log2(n)/n.
Causality: every feature at bar t uses returns r_{t-W+1..t} only (r_t = ln C_t - ln C_{t-1}).
"""
import glob
import math
import os

import numpy as np
import pandas as pd
from numba import njit, prange
from scipy.spatial import cKDTree
from scipy.special import digamma

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
NQ1M = SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv"
CME = SP + "/brief/study/amt_data/cme/"
BTC = SP + "/brief/study/classic_tools/btc_1h.csv"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
ROLL_UTC = ["2025-06-08 22:00", "2025-09-01 00:00", "2025-12-14 23:00", "2026-03-15 22:00"]

DATASETS = ["BTC_1h", "BTC_4h", "NQ_L5m", "NQ_L15m", "NQ_L1h",
            "ES_5m", "YM_5m", "RTY_5m", "ES_1h", "YM_1h", "RTY_1h"]
FAMILY = {"BTC_1h": "F1_btc", "BTC_4h": "F1_btc",
          "NQ_L5m": "F2_nqlong", "NQ_L15m": "F2_nqlong", "NQ_L1h": "F2_nqlong",
          "ES_5m": "F3_cme26_5m", "YM_5m": "F3_cme26_5m", "RTY_5m": "F3_cme26_5m",
          "ES_1h": "F4_cme_1h", "YM_1h": "F4_cme_1h", "RTY_1h": "F4_cme_1h"}


# =====================================================================================  discrete entropy
def h_plugin(counts):
    c = np.asarray(counts, float); n = c.sum(); p = c[c > 0] / n
    return float(-(p * np.log(p)).sum())


def h_mm(counts):
    """Miller-Madow: plug-in + (K_obs - 1)/(2n), K_obs = number of non-empty bins."""
    c = np.asarray(counts, float); n = c.sum()
    return h_plugin(c) + (np.count_nonzero(c) - 1) / (2.0 * n)


def h_grassberger(counts):
    """Grassberger (2003) estimator H = ln n - (1/n) sum n_i G(n_i), with G(n) = psi(n) + 0.5*(-1)^n
    (psi(n/2+1/2) - psi(n/2)). Stated in physics/0307138; implemented from the formula."""
    c = np.asarray(counts, float); c = c[c > 0]; n = c.sum()
    G = digamma(c) + 0.5 * (-1.0) ** c * (digamma((c + 1) / 2.0) - digamma(c / 2.0))
    return float(np.log(n) - (c * G).sum() / n)


def h_shrink(counts):
    """James-Stein shrinkage toward uniform (Hausser & Strimmer 2009)."""
    c = np.asarray(counts, float); n = c.sum(); K = len(c)
    u = c / n; t = 1.0 / K
    den = (n - 1) * ((t - u) ** 2).sum()
    lam = 1.0 if den == 0 else max(0.0, min(1.0, (1 - (u ** 2).sum()) / den))
    p = lam * t + (1 - lam) * u; p = p[p > 0]
    return float(-(p * np.log(p)).sum())


# =====================================================================================  k-NN MI / CMI
def copula(x, rng=None):
    """rank transform to (0,1) with random tie-breaking (monotone-invariant marginals).
    A tiny jitter is added AFTER ranking: on the exact rank lattice (r+0.5)/n many k-NN distances tie
    exactly, which biases KSG upward (+0.006 nats at n=5000, +0.017 at n=300 under independence; checked
    in T1 section 6b)."""
    rng = np.random.default_rng(0) if rng is None else rng
    x = np.asarray(x, float)
    j = x + rng.uniform(-1e-12, 1e-12, len(x)) * (np.nanstd(x) + 1e-300)
    r = np.argsort(np.argsort(j, kind="stable"), kind="stable")
    return (r + 0.5) / len(x) + rng.uniform(-1e-9, 1e-9, len(x))


def copula_lattice(x):
    """the exact rank lattice WITHOUT jitter (kept only to document the bias in T1)."""
    r = np.argsort(np.argsort(np.asarray(x, float), kind="stable"), kind="stable")
    return (r + 0.5) / len(x)


def _count_1d_strict(xs_sorted, x, eps):
    """number of points with |x_j - x_i| < eps_i, excluding i itself.
    The radius is shrunk by 8 ulps before comparing x_j with x_i +/- radius: without that margin,
    floating-point rounding of x_i + eps can re-include the neighbour that defines eps (a bug found in
    T1 section 8 for the Ross estimator: bias -0.11 nats). Points closer than 8 ulps to the boundary are
    a measure-zero event for jittered/continuous data."""
    r = eps - 8 * np.spacing(np.abs(x) + eps)
    lo = np.searchsorted(xs_sorted, x - r, side="left")
    hi = np.searchsorted(xs_sorted, x + r, side="right")
    return np.maximum(hi - lo - 1, 0)


def mi_ksg(x, y, k=5):
    """KSG estimator I(1) in nats; x, y 1-D (use copula() first for invariance); max norm; not clipped."""
    x = np.asarray(x, float); y = np.asarray(y, float); n = len(x)
    pts = np.c_[x, y]
    d, _ = cKDTree(pts).query(pts, k=k + 1, p=np.inf)
    eps = d[:, -1]
    nx = _count_1d_strict(np.sort(x), x, eps)
    ny = _count_1d_strict(np.sort(y), y, eps)
    return float(digamma(k) + digamma(n) - np.mean(digamma(nx + 1) + digamma(ny + 1)))


def _count_ball(Z, eps):
    t = cKDTree(Z)
    return t.query_ball_point(Z, r=np.nextafter(eps, 0), p=np.inf, return_length=True) - 1


def cmi_ksg(x, y, z, k=5):
    """I(X;Y|Z) = psi(k) - < psi(n_xz+1) + psi(n_yz+1) - psi(n_z+1) > (Frenzel & Pompe 2007), max norm."""
    x = np.asarray(x, float).reshape(len(x), -1); y = np.asarray(y, float).reshape(len(y), -1)
    z = np.asarray(z, float).reshape(len(z), -1)
    xyz = np.hstack([x, y, z])
    d, _ = cKDTree(xyz).query(xyz, k=k + 1, p=np.inf)
    eps = d[:, -1]
    nxz = _count_ball(np.hstack([x, z]), eps)
    nyz = _count_ball(np.hstack([y, z]), eps)
    nz = _count_ball(z, eps)
    return float(digamma(k) - np.mean(digamma(nxz + 1) + digamma(nyz + 1) - digamma(nz + 1)))


def mi_ross(c, dlab, k=5):
    """MI between continuous c (1-D) and discrete labels (Ross 2014); nats; not clipped."""
    c = np.asarray(c, float); dlab = np.asarray(dlab)
    n = len(c); radius = np.empty(n); lab_n = np.empty(n); k_all = np.empty(n)
    for lab in np.unique(dlab):
        m = dlab == lab; cnt = m.sum()
        lab_n[m] = cnt
        if cnt > 1:
            kk = min(k, cnt - 1)
            dd, _ = cKDTree(c[m, None]).query(c[m, None], k=kk + 1)
            radius[m] = np.nextafter(dd[:, -1], 0); k_all[m] = kk
    keep = lab_n > 1
    c, radius, lab_n, k_all = c[keep], radius[keep], lab_n[keep], k_all[keep]
    # points strictly closer than the k-th same-label neighbour, self included (scikit-learn convention);
    # pass continuous c through copula() first so that there are no duplicate values
    m_all = _count_1d_strict(np.sort(c), c, radius) + 1
    return float(digamma(keep.sum()) + np.mean(digamma(k_all)) - np.mean(digamma(lab_n)) - np.mean(digamma(m_all)))


def mi_binned(x, y, bins=10, mm=False):
    """plug-in (or Miller-Madow corrected) MI on equal-frequency bins."""
    qx = np.quantile(x, np.linspace(0, 1, bins + 1)[1:-1]); qy = np.quantile(y, np.linspace(0, 1, bins + 1)[1:-1])
    bx = np.searchsorted(qx, x, side="right"); by = np.searchsorted(qy, y, side="right")
    joint = np.zeros((bins, bins)); np.add.at(joint, (bx, by), 1)
    f = h_mm if mm else h_plugin
    return f(joint.sum(1)) + f(joint.sum(0)) - f(joint.ravel())


def local_perm_null(x, y, z, k=5, kperm=5, nperm=200, seed=0):
    """Runge (2018) local-permutation null for I(X;Y|Z): permute x among the kperm nearest neighbours in Z,
    drawing without replacement where possible."""
    rng = np.random.default_rng(seed)
    z = np.asarray(z, float).reshape(len(z), -1)
    _, nb = cKDTree(z).query(z, k=kperm, p=np.inf)
    n = len(x); out = np.empty(nperm)
    for b in range(nperm):
        order = rng.permutation(n); used = np.zeros(n, bool); perm = np.empty(n, int)
        for i in order:
            cand = nb[i][rng.permutation(kperm)]
            free = cand[~used[cand]]
            j = free[0] if len(free) else cand[0]
            perm[i] = j; used[j] = True
        out[b] = cmi_ksg(np.asarray(x)[perm], y, z, k)
    return out


def shift_null(x, y, est, nnull=200, seed=0, min_frac=0.1):
    """circular-shift surrogates of y relative to x (keeps both autocorrelations)."""
    rng = np.random.default_rng(seed); n = len(y)
    lo = max(1, int(min_frac * n)); hi = n - lo
    out = np.empty(nnull)
    for b in range(nnull):
        s = int(rng.integers(lo, hi))
        out[b] = est(x, np.roll(y, s))
    return out


# =====================================================================================  rolling complexity
@njit(cache=True)
def _lehmer(v, m):
    # rank vector of v with stable tie-breaking (earlier index = smaller), then Lehmer code in [0, m!)
    code = 0
    for i in range(m):
        # rank of element i
        smaller = 0
        for j in range(m):
            if v[j] < v[i] or (v[j] == v[i] and j < i):
                smaller += 1
        # Lehmer digit: count of later elements with lower rank -> use permutation index via factorial base
        cnt = 0
        for j in range(i + 1, m):
            if v[j] < v[i] or (v[j] == v[i] and j < i):
                cnt += 1
        f = 1
        for q in range(1, m - i):
            f *= q
        code += cnt * f
    return code


@njit(cache=True)
def pattern_codes(r, m):
    n = len(r); out = np.full(n, -1, np.int64); v = np.empty(m)
    for i in range(m - 1, n):
        ok = True
        for j in range(m):
            v[j] = r[i - m + 1 + j]
            if np.isnan(v[j]):
                ok = False
        if ok:
            out[i] = _lehmer(v, m)
    return out


@njit(cache=True)
def rolling_pe(r, m, W):
    """normalised permutation entropy of returns r over window W (patterns fully inside the window).
    Also returns the monotone-pattern share (codes 0 and m!-1) and the tie share of the window."""
    n = len(r); K = 1
    for q in range(2, m + 1):
        K *= q
    codes = pattern_codes(r, m)
    pe = np.full(n, np.nan); mono = np.full(n, np.nan); ties = np.full(n, np.nan)
    cnt = np.zeros(K); npat = W - m + 1; lnK = math.log(K)
    eq = np.zeros(n)
    for i in range(1, n):
        if r[i] == r[i - 1]:
            eq[i] = 1.0
    for t in range(W - 1 + 1, n):  # window of returns r[t-W+1..t]; r[0] is nan by construction
        if t == W:  # first full window
            for i in range(t - W + m, t + 1):
                if codes[i] >= 0:
                    cnt[codes[i]] += 1
        else:
            old = codes[t - W + m - 1]; new = codes[t]
            if old >= 0:
                cnt[old] -= 1
            if new >= 0:
                cnt[new] += 1
        tot = 0.0
        for c in range(K):
            tot += cnt[c]
        if tot < npat:
            continue
        h = 0.0
        for c in range(K):
            if cnt[c] > 0:
                p = cnt[c] / tot
                h -= p * math.log(p)
        pe[t] = h / lnK
        mono[t] = (cnt[0] + cnt[K - 1]) / tot
        s = 0.0
        for i in range(t - W + 2, t + 1):
            s += eq[i]
        ties[t] = s / (W - 1)
    return pe, mono, ties


@njit(cache=True)
def _sampen_window(x, m, tol):
    N = len(x); B = 0; A = 0
    for i in range(N - m):
        for j in range(i + 1, N - m):
            ok = True
            for k in range(m):
                if abs(x[i + k] - x[j + k]) > tol:
                    ok = False
                    break
            if ok:
                B += 1
                if abs(x[i + m] - x[j + m]) <= tol:
                    A += 1
    return A, B


@njit(parallel=True, cache=True)
def rolling_sampen(r, m, W, rfrac):
    n = len(r); out = np.full(n, np.nan)
    for t in prange(W, n):
        x = r[t - W + 1: t + 1]
        if np.any(np.isnan(x)):
            continue
        sd = np.std(x) * math.sqrt(W / (W - 1.0))
        if sd <= 0:
            continue
        A, B = _sampen_window(x, m, rfrac * sd)
        if A > 0 and B > 0:
            out[t] = math.log(B / A)
    return out


@njit(cache=True)
def lz76(s):
    """Lempel-Ziv (1976) complexity c(n) via the Kaspar-Schuster scheme."""
    n = len(s)
    if n < 2:
        return n
    c = 1; l = 1; i = 0; k = 1; kmax = 1
    while True:
        if s[i + k - 1] == s[l + k - 1]:
            k += 1
            if l + k > n:
                c += 1
                break
        else:
            if k > kmax:
                kmax = k
            i += 1
            if i == l:
                c += 1
                l += kmax
                if l + 1 > n:
                    break
                i = 0; k = 1; kmax = 1
            else:
                k = 1
    return c


@njit(parallel=True, cache=True)
def rolling_lz(r, W):
    """normalised LZ76 complexity of the window's median-binarised returns (1 if r > window median)."""
    n = len(r); out = np.full(n, np.nan); norm = math.log(W) / math.log(2.0) / W
    for t in prange(W, n):
        x = r[t - W + 1: t + 1]
        if np.any(np.isnan(x)):
            continue
        med = np.median(x)
        s = np.zeros(W, np.int64)
        for i in range(W):
            if x[i] > med:
                s[i] = 1
        out[t] = lz76(s) * norm
    return out


# =====================================================================================  data
def _resample(d, rule):
    r = d.set_index("ts").resample(rule, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna(subset=["open"])
    return r.reset_index()


def panama(d, roll_ts):
    d = d.copy(); log = []
    for r in sorted(pd.to_datetime(roll_ts), reverse=True):
        idx = np.where(d.ts_utc.values >= np.datetime64(r))[0]
        if len(idx) == 0 or idx[0] == 0:
            continue
        k = idx[0]
        if abs((d.ts_utc.iloc[k] - r).total_seconds()) > 3600:
            continue
        gap = d.open.iloc[k] - d.close.iloc[k - 1]
        for c in ("open", "high", "low", "close"):
            d.loc[: k - 1, c] = d.loc[: k - 1, c] + gap
        log.append((str(r), float(gap)))
    return d, log


_C = {}


def load(name):
    """OHLCV with ts (ET wall clock for CME, UTC for BTC), session anchor, bars_per_session."""
    if name in _C:
        return _C[name]
    info = {"name": name, "family": FAMILY[name]}
    if name.startswith("NQ_L"):
        if "nq" not in _C:
            d = pd.read_csv(NQ1M, usecols=[0, 1, 2, 3, 4, 5]); d.columns = ["ts", "open", "high", "low", "close", "volume"]
            d["ts"] = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
            _C["nq"] = d
        d = _resample(_C["nq"], {"5m": "5min", "15m": "15min", "1h": "1h"}[name[4:]])
        fut = True
    elif name.startswith("BTC"):
        b = pd.read_csv(BTC); b["ts"] = pd.to_datetime(b.datetime)
        b = b[["ts", "open", "high", "low", "close", "volume"]]
        d = b if name == "BTC_1h" else _resample(b, "4h")
        fut = False
    else:
        sym, tf = name.split("_")
        f = glob.glob(CME + f"{sym}/{sym}_{'1h' if tf == '1h' else '1min'}_*.csv")[0]
        d = pd.read_csv(f); d["ts_utc"] = pd.to_datetime(d.datetime)
        d = d.sort_values("ts_utc").drop_duplicates("ts_utc").reset_index(drop=True)
        d, info["panama"] = panama(d, ROLL_UTC)
        if tf == "5m":
            d["ts"] = d.ts_utc
            d = _resample(d[["ts", "open", "high", "low", "close", "volume"]], "5min")
            d["ts_utc"] = d.ts
        d["ts"] = d.ts_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
        fut = True
    d = d[["ts", "open", "high", "low", "close", "volume"]].reset_index(drop=True)
    d["volume"] = d.volume.fillna(0.0).astype(float)
    d["anchor"] = ((d.ts + pd.Timedelta(hours=6)) if fut else d.ts).dt.normalize()
    info["bars_per_session"] = float(d.groupby("anchor").size().median())
    info["n"] = len(d); info["start"] = str(d.ts.iloc[0]); info["end"] = str(d.ts.iloc[-1])
    _C[name] = (d, info)
    return d, info


# =====================================================================================  causal features
def _roll_mean(x, w):
    return pd.Series(x).rolling(w, min_periods=w).mean().values


def _rma(x, n):
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    s = np.nanmean(x[:n]); out[n - 1] = s; a = 1.0 / n
    for i in range(n, len(x)):
        s = s + a * (x[i] - s); out[i] = s
    return out


def features(d, W=120, tod_bucket_min=None):
    """all candidate features at the close of bar t (bars <= t only). Returns a DataFrame."""
    O, Hh, L, C, V = (d[c].values.astype(float) for c in ("open", "high", "low", "close", "volume"))
    n = len(C); lc = np.log(C)
    r = np.r_[np.nan, np.diff(lc)]
    f = pd.DataFrame(index=d.index)
    r2 = r ** 2
    floor = np.nanmedian(np.abs(r[r != 0])) * 1e-3 if np.any(r != 0) else 1e-12
    for w in (5, 20, 120):
        f[f"lrv{w}"] = 0.5 * np.log(_roll_mean(r2, w) + floor ** 2)
    f["vratio"] = f.lrv5 - f.lrv120
    pc = np.r_[np.nan, C[:-1]]
    tr = np.maximum(Hh - L, np.maximum(np.abs(Hh - pc), np.abs(L - pc))); tr[0] = Hh[0] - L[0]
    atr14 = _rma(tr, 14); atr200 = _rma(tr, 200)
    f["latr_ratio"] = np.log(atr14 / atr200)
    hl = np.log(np.maximum(Hh, L * (1 + 1e-12)) / L)
    f["lpark20"] = 0.5 * np.log(_roll_mean(hl ** 2, 20) / (4 * np.log(2)) + floor ** 2)
    absd = np.r_[np.nan, np.abs(np.diff(C))]
    for w in (20, 120):
        net = np.r_[np.full(w, np.nan), C[w:] - C[:-w]]
        path = pd.Series(absd).rolling(w, min_periods=w).sum().values
        ser = np.where(path > 0, net / np.where(path > 0, path, 1), 0.0)
        f[f"ser{w}"] = ser; f[f"er{w}"] = np.abs(ser)
    rv20 = np.exp(f.lrv20.values)
    mom = np.r_[np.full(20, np.nan), lc[20:] - lc[:-20]]
    f["mom20"] = mom / (rv20 * np.sqrt(20))
    # RSI 14 (Wilder)
    ch = np.r_[0.0, np.diff(C)]
    g = _rma(np.maximum(ch, 0), 14); lo = _rma(np.maximum(-ch, 0), 14)
    f["rsi14c"] = np.where(lo == 0, 50.0, 50.0 - 100.0 / (1.0 + g / np.where(lo == 0, 1, lo)))
    e20 = pd.Series(C).ewm(span=20, adjust=False).mean().values
    f["dist20"] = (C - e20) / atr14
    hh = pd.Series(Hh).rolling(20).max().values; ll = pd.Series(L).rolling(20).min().values
    f["rangepos"] = np.where(hh > ll, (C - ll) / np.where(hh > ll, hh - ll, 1), 0.5)
    vm = _roll_mean(V, 120)
    f["lrvol"] = np.log((V + 1.0) / (vm + 1.0))
    rng_ = Hh - L
    f["body"] = np.where(rng_ > 0, np.abs(C - O) / np.where(rng_ > 0, rng_, 1), 0.0)
    f["disp"] = np.abs(C - O) / atr14
    rv20_prev = np.r_[np.nan, rv20[:-1]]
    f["zabs"] = np.abs(r) / rv20_prev
    f["surprise"] = 0.5 * (r / rv20_prev) ** 2 + np.log(rv20_prev * np.sqrt(2 * np.pi))  # Gaussian surprisal
    # DOL geometry (E9 A2 simplified swing levels, pivot p=3, usable from i+3)
    dup, ddn = _dol_dist(Hh, L, C, atr14)
    f["dup"], f["ddn"] = dup, ddn
    f["dol"] = (ddn - dup) / (ddn + dup)
    # entropy / complexity family
    rr = r.copy()
    pe3, mono3, ties = rolling_pe(rr, 3, W)
    pe4, _, _ = rolling_pe(rr, 4, 2 * W)
    f["pe3"], f["pe4"], f["ordpers"], f["ties"] = pe3, pe4, mono3 - 1.0 / 3.0, ties
    f["sampen"] = rolling_sampen(np.where(np.isnan(rr), np.nan, rr), 2, W, 0.2)
    f["lz"] = rolling_lz(rr, W)
    f["r"] = r
    return f


@njit(cache=True)
def _dol_core(H, L, C, A, p, cap, nkeep):
    n = len(C); dup = np.full(n, np.nan); ddn = np.full(n, np.nan)
    highs = np.full(nkeep, np.nan); lows = np.full(nkeep, np.nan); hi_i = 0; lo_i = 0
    for t in range(n):
        i = t - p
        if i - p >= 0:
            ish = True; isl = True
            for j in range(i - p, i):
                if H[j] >= H[i]:
                    ish = False
                if L[j] <= L[i]:
                    isl = False
            for j in range(i + 1, i + p + 1):
                if H[j] > H[i]:
                    ish = False
                if L[j] < L[i]:
                    isl = False
            if ish:
                highs[hi_i % nkeep] = H[i]; hi_i += 1
            if isl:
                lows[lo_i % nkeep] = L[i]; lo_i += 1
        for q in range(nkeep):
            if not np.isnan(highs[q]) and H[t] >= highs[q]:
                highs[q] = np.nan
            if not np.isnan(lows[q]) and L[t] <= lows[q]:
                lows[q] = np.nan
        if np.isnan(A[t]) or A[t] <= 0:
            continue
        bu = cap; bd = cap
        for q in range(nkeep):
            if not np.isnan(highs[q]) and highs[q] > C[t]:
                bu = min(bu, (highs[q] - C[t]) / A[t])
            if not np.isnan(lows[q]) and lows[q] < C[t]:
                bd = min(bd, (C[t] - lows[q]) / A[t])
        dup[t] = bu; ddn[t] = bd
    return dup, ddn


def _dol_dist(H, L, C, A):
    return _dol_core(H.astype(float), L.astype(float), C.astype(float), A.astype(float), 3, 10.0, 5)


def outcomes(d, H):
    C = d.close.values.astype(float); lc = np.log(C); n = len(C)
    R = np.full(n, np.nan); R[: n - H] = lc[H:] - lc[: n - H]
    r = np.r_[np.nan, np.diff(lc)]
    cs = np.r_[0.0, np.cumsum(np.nan_to_num(r ** 2))]
    frv = np.full(n, np.nan); frv[: n - H] = 0.5 * np.log(cs[H + 1: n + 1] - cs[1: n - H + 1] + 1e-18)
    return R, frv


def tod_feature(d, f, train_mask, bucket_min):
    """seasonal mean of log|r| by time-of-day bucket (and nothing else), estimated on train rows only."""
    mins = d.ts.dt.hour.values * 60 + d.ts.dt.minute.values
    b = (mins // bucket_min).astype(int)
    lr = np.log(np.abs(f.r.values) + np.nanmedian(np.abs(f.r.values[f.r.values != 0])) * 1e-2)
    s = pd.Series(lr[train_mask]).groupby(b[train_mask]).mean()
    out = pd.Series(b).map(s).values
    return np.where(np.isnan(out), np.nanmean(lr[train_mask]), out)


def block_boot_mean(x, B, nboot=2000, seed=0):
    """non-overlapping-start moving-block bootstrap (circular) of the mean; returns array of boot means."""
    rng = np.random.default_rng(seed); x = np.asarray(x, float); n = len(x)
    B = max(1, min(int(B), n // 4)); nb = int(np.ceil(n / B))
    xx = np.r_[x, x[:B]]
    cs = np.r_[0.0, np.cumsum(xx)]
    starts = rng.integers(0, n, size=(nboot, nb))
    sums = (cs[starts + B] - cs[starts]).sum(1)
    return sums / (nb * B)
