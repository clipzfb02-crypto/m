"""K6 shared helpers: 1m return frames, synchronous grids, lagged cross-correlation with HAC and day-block bootstrap,
VECM information shares (Hasbrouck IS, Gonzalo-Granger CS, ILS). See PREREG.md for the fixed design."""
import os, sys, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import apexdata as A  # noqa: E402

OUT = os.path.join(HERE, "out")
SEED = 20261204
NY = "America/New_York"


def dump(name, obj):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w") as f:
        json.dump(obj, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))


def mad_sigma(x):
    x = x[np.isfinite(x)]
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def ret_frame(sym, tf="1m", start=None, end=None, guard=50.0, clean=True, **kw):
    """1m frame on its own bars: time (ms, bar open), close, volume, r (valid log return or NaN), gday, et_min, rth."""
    df = A.load(sym, tf, clean=clean, start=start, end=end, **kw).reset_index(drop=True)
    t = df["time"].to_numpy(np.int64)
    et = pd.to_datetime(t, unit="ms", utc=True).tz_convert(NY)
    et_min = (et.hour * 60 + et.minute).to_numpy()
    # Globex day: 18:00 ET belongs to the next calendar day
    gday = (et + pd.Timedelta(hours=6)).normalize().tz_localize(None).to_numpy()
    c = df["close"].to_numpy(float)
    r = np.full(len(df), np.nan)
    ok = np.zeros(len(df), bool)
    ok[1:] = (np.diff(t) == 60_000) & (gday[1:] == gday[:-1]) & (c[1:] > 0) & (c[:-1] > 0)
    r[1:][ok[1:]] = np.log(c[1:][ok[1:]] / c[:-1][ok[1:]])
    s = mad_sigma(r)
    n_guard = 0
    if guard and np.isfinite(s) and s > 0:
        bad = np.abs(r) > guard * s
        n_guard = int(np.nansum(bad))
        r[bad] = np.nan
    out = pd.DataFrame({"time": t, "close": c, "volume": df["volume"].to_numpy(float), "r": r,
                        "gday": gday, "et_min": et_min, "dow": et.dayofweek.to_numpy()})
    out["rth"] = (out.et_min >= 570) & (out.et_min < 960)
    out.attrs.update(sym=sym, n_guard=n_guard, mad_sigma=float(s))
    return out


def grid_pair(a, b, cols=("r",)):
    """Put two frames on a common contiguous 1-minute grid (from max start to min end). Returns dict of arrays.
    sync[t] = both returns valid. run[t] = id of the contiguous run of synchronous minutes."""
    t0 = max(a.time.iloc[0], b.time.iloc[0]); t1 = min(a.time.iloc[-1], b.time.iloc[-1])
    T = np.arange(t0, t1 + 60_000, 60_000, dtype=np.int64)
    n = len(T)
    res = {"time": T}
    for tag, f in (("a", a), ("b", b)):
        f = f[(f.time >= t0) & (f.time <= t1)]
        idx = ((f.time.to_numpy() - t0) // 60_000).astype(np.int64)
        for c in ("r", "close", "volume"):
            arr = np.full(n, np.nan); arr[idx] = f[c].to_numpy(float); res[f"{c}_{tag}"] = arr
        g = np.full(n, np.datetime64("NaT"), dtype="datetime64[ns]"); g[idx] = f.gday.to_numpy(); res[f"gday_{tag}"] = g
        em = np.full(n, -1); em[idx] = f.et_min.to_numpy(); res[f"etmin_{tag}"] = em
    sync = np.isfinite(res["r_a"]) & np.isfinite(res["r_b"])
    res["sync"] = sync
    brk = ~sync
    res["run"] = np.cumsum(brk)  # constant inside a run of synchronous minutes
    res["gday"] = np.where(sync, res["gday_a"], np.datetime64("NaT"))
    res["etmin"] = res["etmin_a"]
    return res


def lag_pairs(G, k, mask=None):
    """indices t such that (x=r_a[t], y=r_b[t-k]) are valid and in the same synchronous run. k may be negative."""
    n = len(G["time"])
    t = np.arange(max(0, k), n + min(0, k))
    s = t - k
    ok = G["sync"][t] & G["sync"][s] & (G["run"][t] == G["run"][s])
    if mask is not None:
        ok &= mask[t]
    return t[ok], s[ok]


def day_codes(gd):
    u, codes = np.unique(gd.astype("datetime64[D]"), return_inverse=True)
    return u, codes


def corr_from_sums(S):
    n, sx, sy, sxx, syy, sxy = S
    cov = sxy - sx * sy / n
    vx = sxx - sx * sx / n
    vy = syy - sy * sy / n
    return cov / np.sqrt(vx * vy)


def hac_slope_t(x, y, L=10):
    """t-stat of the slope of y on x (standardised) with Newey-West HAC (Bartlett, L lags)."""
    x = (x - x.mean()) / x.std(); y = (y - y.mean()) / y.std()
    b = (x @ y) / (x @ x)
    u = (y - b * x) * x
    n = len(x)
    s = u @ u
    for l in range(1, L + 1):
        w = 1 - l / (L + 1)
        s += 2 * w * (u[l:] @ u[:-l])
    se = np.sqrt(s) / (x @ x)
    return b, b / se


def xcorr(G, lags=range(-10, 11), mask=None, B=2000, seed=SEED, hac=True, day_index=None):
    """rho(k) = corr(r_a[t], r_b[t-k]). Returns DataFrame + bootstrap replicate matrix (B x len(lags))."""
    gd = G["gday_a"]
    days, codes_all = day_codes(np.where(np.isnat(gd), np.datetime64("1970-01-01"), gd))
    D = len(days)
    rng = np.random.default_rng(seed)
    W = rng.multinomial(D, np.ones(D) / D, size=B).astype(float) if B else None
    rows, reps = [], []
    for k in lags:
        t, s = lag_pairs(G, k, mask)
        x = G["r_a"][t]; y = G["r_b"][s]
        n = len(x)
        rho = np.corrcoef(x, y)[0, 1] if n > 2 else np.nan
        row = {"k": k, "n": n, "rho": rho, "iid_band": 1.96 / np.sqrt(n) if n else np.nan}
        if hac and n > 50:
            b, tt = hac_slope_t(y, x)  # regressor = lagged r_b, dependent = r_a
            from scipy.stats import norm
            row["hac_t"] = tt; row["hac_p"] = 2 * norm.sf(abs(tt))
        if B and n > 50:
            c = codes_all[t]
            S = np.vstack([np.bincount(c, minlength=D) * 1.0,
                           np.bincount(c, x, D), np.bincount(c, y, D),
                           np.bincount(c, x * x, D), np.bincount(c, y * y, D), np.bincount(c, x * y, D)])
            R = corr_from_sums(S @ W.T)  # 6 x B
            reps.append(R)
            row["ci_lo"], row["ci_hi"] = np.percentile(R, [2.5, 97.5])
        else:
            reps.append(np.full(B or 1, np.nan))
        rows.append(row)
    df = pd.DataFrame(rows)
    if "hac_p" in df:
        df["holm_reject"] = holm(df["hac_p"].where(df.k != 0))
    return df, np.vstack(reps).T


def holm(p, alpha=0.05):
    p = pd.Series(p)
    ok = p.notna()
    out = pd.Series(False, index=p.index)
    ps = p[ok].sort_values()
    m = len(ps)
    for i, (ix, pv) in enumerate(ps.items()):
        if pv <= alpha / (m - i):
            out[ix] = True
        else:
            break
    return out.to_numpy()


def leadership(df, reps, K=5):
    ks = df.k.to_numpy()
    pos = [np.where(ks == k)[0][0] for k in range(1, K + 1)]
    neg = [np.where(ks == -k)[0][0] for k in range(1, K + 1)]
    r = df.rho.to_numpy()
    A_ = r[pos].sum() - r[neg].sum()
    LLR = (r[pos] ** 2).sum() / (r[neg] ** 2).sum()
    Ab = reps[:, pos].sum(1) - reps[:, neg].sum(1)
    Lb = (reps[:, pos] ** 2).sum(1) / (reps[:, neg] ** 2).sum(1)
    q = lambda v: [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]
    return {"A": float(A_), "A_ci": q(Ab), "LLR": float(LLR), "LLR_ci": q(Lb)}


# ---------------------------------------------------------------- VECM information shares
def vecm_design(p1, p2, valid, run, p):
    """rows t with Delta p_t, z_{t-1}, Delta p_{t-1..t-p} all valid inside one run. valid[t] = both returns at t valid."""
    n = len(p1)
    dp = np.vstack([np.r_[np.nan, np.diff(p1)], np.r_[np.nan, np.diff(p2)]]).T
    dp[~valid] = np.nan
    z = p1 - p2
    t = np.arange(p + 1, n)
    ok = valid[t] & np.isfinite(z[t - 1])
    for j in range(1, p + 1):
        ok &= valid[t - j] & (run[t - j] == run[t])
    ok &= run[t - 1] == run[t]
    t = t[ok]
    X = [np.ones(len(t)), z[t - 1]]
    for j in range(1, p + 1):
        X += [dp[t - j, 0], dp[t - j, 1]]
    return t, np.column_stack(X), dp[t]


def shares_from(alpha, Omega):
    a1, a2 = alpha
    perp = np.array([a2, -a1])
    cs1 = perp[0] / perp.sum()
    def is_order(order):
        Om = Omega[np.ix_(order, order)]
        F = np.linalg.cholesky(Om)
        psi = perp[order]
        v = psi @ F
        return (v ** 2) / (psi @ Om @ psi), order
    s12, _ = is_order([0, 1])
    s21, _ = is_order([1, 0])
    is1 = np.array([s12[0], s21[1]])  # IS of variable 1 when first / when second
    lo, hi = is1.min(), is1.max(); mid = (lo + hi) / 2
    cs2 = 1 - cs1

    def ils(is1):
        is2 = 1 - is1
        with np.errstate(divide="ignore", invalid="ignore"):
            a = abs(is1 / is2 * cs2 / cs1); b = abs(is2 / is1 * cs1 / cs2)
            return a / (a + b)
    # ILS from the IS midpoint (pre-registered) and, for transparency, from each IS bound (added after MATH case ii)
    return {"alpha1": float(a1), "alpha2": float(a2), "CS1": float(cs1), "IS1_lo": float(lo), "IS1_hi": float(hi),
            "IS1_mid": float(mid), "ILS1": float(ils(mid)), "ILS1_at_IS_lo": float(ils(lo)), "ILS1_at_IS_hi": float(ils(hi)),
            "innov_corr": float(Omega[0, 1] / np.sqrt(Omega[0, 0] * Omega[1, 1]))}


def vecm_fit(X, Y):
    XtX = X.T @ X; XtY = X.T @ Y
    Bh = np.linalg.solve(XtX, XtY)
    E = Y - X @ Bh
    Om = E.T @ E / (len(Y) - X.shape[1])
    return Bh, Om


def vecm_bic(p1, p2, valid, run, pmax=10):
    best = None
    for p in range(1, pmax + 1):
        t, X, Y = vecm_design(p1, p2, valid, run, pmax)  # common sample for BIC comparability
        X = X[:, : 2 + 2 * p]
        Bh, Om = vecm_fit(X, Y)
        n = len(Y); k = X.shape[1] * 2
        bic = n * np.log(np.linalg.det(Om)) + k * np.log(n)
        if best is None or bic < best[1]:
            best = (p, bic)
    return best[0]


def vecm_shares(p1, p2, valid, run, p, day_code=None, B=0, seed=SEED):
    t, X, Y = vecm_design(p1, p2, valid, run, p)
    Bh, Om = vecm_fit(X, Y)
    res = shares_from(Bh[1], Om)
    res.update(n=int(len(Y)), p=int(p))
    if B and day_code is not None:
        c = day_code[t]
        D = c.max() + 1
        k = X.shape[1]
        # per-day cross-product blocks
        XX = np.zeros((D, k, k)); XY = np.zeros((D, k, 2)); YY = np.zeros((D, 2, 2)); N = np.bincount(c, minlength=D)
        for d in np.unique(c):
            m = c == d
            Xd, Yd = X[m], Y[m]
            XX[d] = Xd.T @ Xd; XY[d] = Xd.T @ Yd; YY[d] = Yd.T @ Yd
        rng = np.random.default_rng(seed)
        out = []
        for _ in range(B):
            w = rng.multinomial(D, np.ones(D) / D).astype(float)
            sXX = np.tensordot(w, XX, 1); sXY = np.tensordot(w, XY, 1); sYY = np.tensordot(w, YY, 1)
            Bb = np.linalg.solve(sXX, sXY)
            SSE = sYY - sXY.T @ Bb
            Omb = SSE / (w @ N - k)
            try:
                out.append(shares_from(Bb[1], Omb))
            except np.linalg.LinAlgError:
                pass
        o = pd.DataFrame(out)
        for col in ("CS1", "IS1_lo", "IS1_hi", "IS1_mid", "ILS1"):
            res[col + "_ci"] = [float(np.nanpercentile(o[col], 2.5)), float(np.nanpercentile(o[col], 97.5))]
    return res
