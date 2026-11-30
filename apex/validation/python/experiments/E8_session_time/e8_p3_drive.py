"""E8 Part 3: the US cash-open drive (H3a direct replication by year, H3b causal null, H3c variance ratio) and the
CL/GC key-open analogues (H3e). Pre-registered in E8_session_time.md A.4.

The unit replicates the study's macro_attr.py exactly (20-min windows every 5 min from 01:00 to 15:55 ET; pool = prior
60-min high/low; >= 50 pre bars, >= 16 window bars, >= 900 bars that ET date; z = d / sqrt(V), V = same-day Parkinson
level x in-sample minute clock; logistic in (1, z, z^2, sqrt z, ln(z+0.05)) + symbol dummies on all windows).
It is vectorised on a continuous minute grid (the original looped in pandas); `--check` re-runs the original loop on
one symbol to confirm identical rows.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e8data as D  # noqa: E402

OUT = D.OUT
LN2x4 = 4 * np.log(2)
EXT = D.SP + "/dl_e8/nqes/data/"
MNQ = D.SP + "/i2/dl/data_src/data/mnq_2026_1min.csv"


def load_ext(path, sym):
    d = pd.read_csv(path)
    tu = pd.to_datetime(d.datetime, utc=True).dt.tz_localize(None)
    r = pd.DataFrame({"ts_utc": tu, "open": d.open, "high": d.high, "low": d.low, "close": d.close,
                      "volume": d.volume})
    r["ts_et"] = r.ts_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    r = r.sort_values("ts_utc").drop_duplicates("ts_utc").reset_index(drop=True)
    r["bad"] = D._jump_guard(r)
    r["tday"] = (r.ts_et + pd.Timedelta(hours=6)).dt.normalize()
    r.attrs["sym"] = sym
    return r


def grid(m1):
    """Continuous ET-minute grid. Returns dict of arrays indexed by minute since the first ET midnight."""
    et = m1.ts_et.values.astype("datetime64[m]")
    t0 = et[0].astype("datetime64[D]")
    idx = (et - t0.astype("datetime64[m]")).astype(int)
    n = idx.max() + 1
    g = {}
    for k in ("open", "high", "low", "close"):
        a = np.full(n, np.nan)
        a[idx] = m1[k].values.astype(float)
        g[k] = a
    bad = np.zeros(n, bool)
    bad[idx] = m1.bad.values
    g["bad"] = bad
    g["present"] = ~np.isnan(g["open"])
    g["t0"] = t0
    g["date"] = (t0 + (np.arange(n) // 1440).astype("timedelta64[D]"))
    g["mod"] = np.arange(n) % 1440
    return g


def _roll_sum(x, w):
    c = np.r_[0.0, np.cumsum(np.nan_to_num(x))]
    out = np.full(len(x), np.nan)
    out[w - 1:] = c[w:] - c[:-w]
    return out  # out[i] = sum x[i-w+1..i]


def _roll_max(x, w, fn):
    s = pd.Series(x)
    return getattr(s.rolling(w, min_periods=1), fn)().values


def windows(g, sym, years=None):
    """Rows for every candidate window, with the quantities needed by H3a/H3b. Pre/window aggregations ignore NaN."""
    n = len(g["open"])
    pres = g["present"].astype(float)
    lr2 = np.log(g["high"] / g["low"]) ** 2  # NaN where missing
    # per-ET-date level (mean lr2 over bars that date) and bar counts
    di = np.arange(n) // 1440
    nd = di.max() + 1
    cnt = np.bincount(di, weights=pres, minlength=nd)
    s_lr2 = np.bincount(di, weights=np.nan_to_num(lr2), minlength=nd)
    lvl = np.where(cnt > 0, s_lr2 / np.maximum(cnt, 1), np.nan)
    x = lr2 / lvl[di]  # normalised per-minute variance
    # pre-window (60) and window (20) aggregates, aligned so index s means window starting at minute s
    pre_cnt = np.r_[np.nan, _roll_sum(pres, 60)[:-1]]
    pre_hi = np.r_[np.nan, _roll_max(g["high"], 60, "max")[:-1]]
    pre_lo = np.r_[np.nan, _roll_max(g["low"], 60, "min")[:-1]]
    win_cnt = np.r_[_roll_sum(pres, 20)[19:], np.full(19, np.nan)]
    win_hi = np.r_[_roll_max(g["high"], 20, "max")[19:], np.full(19, np.nan)]
    win_lo = np.r_[_roll_max(g["low"], 20, "min")[19:], np.full(19, np.nan)]
    win_bad = np.r_[_roll_sum(g["bad"].astype(float), 20)[19:], np.full(19, np.nan)]
    pre_bad = np.r_[np.nan, _roll_sum(g["bad"].astype(float), 60)[:-1]]
    # first open inside the window (the original takes win.open.iloc[0])
    nxt = np.full(n, -1)
    last = -1
    for i in range(n - 1, -1, -1):  # next present index >= i
        if g["present"][i]:
            last = i
        nxt[i] = last
    mod = g["mod"]
    cand = np.flatnonzero((mod >= 60) & (mod < 960) & (mod % 5 == 0))
    cand = cand[(cnt[di[cand]] >= 900)]
    cand = cand[(pre_cnt[cand] >= 50) & (win_cnt[cand] >= 16) & (win_bad[cand] == 0) & (pre_bad[cand] == 0)]
    j = nxt[cand]
    ok = (j >= 0) & (j < cand + 20)
    cand, j = cand[ok], j[ok]
    o = g["open"][j]
    hi, lo = pre_hi[cand], pre_lo[cand]
    inside = (lo < o) & (o < hi)
    cand, o, hi, lo, j = cand[inside], o[inside], hi[inside], lo[inside], j[inside]
    y = ((win_hi[cand] > hi) | (win_lo[cand] < lo)).astype(int)
    dist = np.minimum(hi - o, o - lo)
    R = pd.DataFrame({"sym": sym, "i": cand, "date": g["date"][cand], "s": mod[cand], "o": o, "dist": dist, "y": y,
                      "lvl": lvl[di[cand]], "far": np.maximum(hi - o, o - lo)})
    R["year"] = pd.DatetimeIndex(R.date).year
    return R, x, lr2, lvl, di


def clock_insample(x, mod, mask_minutes):
    """mean of x by minute-of-day over the given minutes (in-sample clock)."""
    m = mask_minutes & np.isfinite(x)
    s = np.bincount(mod[m], weights=x[m], minlength=1440)
    c = np.bincount(mod[m], minlength=1440)
    clk = np.where(c > 0, s / np.maximum(c, 1), np.nan)
    return pd.Series(clk).fillna(np.nanmean(clk)).values


def z_insample(R, x, lvl, di, mod, sel_minutes):
    clk = clock_insample(x, mod, sel_minutes)
    csum = np.r_[0.0, np.cumsum(np.tile(clk, 2))]
    s = R.s.values
    win_clk = csum[s + 20] - csum[s]
    V = R.lvl.values * win_clk * R.o.values ** 2 / LN2x4
    return R.dist.values / np.sqrt(V)


def z_causal(R, x, lr2, di, mod, n_prior=20):
    """Causal null: clock = mean x by minute over the prior 20 ET dates (complete days); level = realised Parkinson
    variance over the 120 minutes before the window / the prior clock over those minutes."""
    nd = di.max() + 1
    X = np.full((nd, 1440), np.nan)
    X[di, mod] = x
    S = np.r_[np.zeros((1, 1440)), np.cumsum(np.nan_to_num(X), axis=0)]
    C = np.r_[np.zeros((1, 1440)), np.cumsum(np.isfinite(X).astype(float), axis=0)]
    L2 = np.full(nd * 1440, np.nan)
    L2[di * 1440 + mod] = lr2
    zs = np.full(len(R), np.nan)
    dd = R.i.values // 1440
    for d in np.unique(dd):
        if d < n_prior:
            continue
        sumS = S[d] - S[d - n_prior]
        sumC = C[d] - C[d - n_prior]
        clk = np.where(sumC >= 5, sumS / np.maximum(sumC, 1), np.nan)
        if np.isnan(clk).all():
            continue
        clk = np.where(np.isnan(clk), np.nanmean(clk), clk)
        k = np.flatnonzero(dd == d)
        i = R.i.values[k]
        mins = i[:, None] - 120 + np.arange(120)[None, :]
        l2 = L2[mins]
        ok = np.isfinite(l2)
        cl = clk[mins % 1440]
        num = np.where(ok, l2, 0).sum(1)
        den = np.where(ok, cl, 0).sum(1)
        good = ok.sum(1) >= 60
        s = R.s.values[k]
        wc = clk[(s[:, None] + np.arange(20)[None, :]) % 1440].sum(1)
        V = (num / np.maximum(den, 1e-300)) * wc * R.o.values[k] ** 2 / LN2x4
        zz = R.dist.values[k] / np.sqrt(V)
        zs[k] = np.where(good, zz, np.nan)
    return zs


def feats(z):
    return np.c_[np.ones(len(z)), z, z ** 2, np.sqrt(z), np.log(z + 0.05)]


def logit_fit(X, y, iters=30):
    w = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(X @ w)))
        W = p * (1 - p) + 1e-9
        w += np.linalg.solve((X * W[:, None]).T @ X + 1e-6 * np.eye(X.shape[1]), X.T @ (y - p))
    return w


def design(R, z):
    X = feats(z)
    if R.sym.nunique() > 1:
        X = np.c_[X, pd.get_dummies(R.sym, drop_first=True).values.astype(float)]
    return X


def resid(R, z, fit_mask=None):
    X = design(R, z)
    y = R.y.values.astype(float)
    fm = np.ones(len(R), bool) if fit_mask is None else fit_mask
    w = logit_fit(X[fm], y[fm])
    p = 1 / (1 + np.exp(-(X @ w)))
    return p, y - p


def cl_stat(R, mask, col="res"):
    sub = R[mask]
    if len(sub) == 0:
        return dict(n=0, days=0, obs=np.nan, model=np.nan, resid=np.nan, se=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    g = sub.groupby("date")[col].agg(["sum", "count"])
    m = g["sum"].sum() / g["count"].sum()
    se = np.sqrt(((g["sum"] - m * g["count"]) ** 2).sum()) / g["count"].sum()
    from scipy.stats import norm
    p = 2 * (1 - norm.cdf(abs(m) / se)) if se > 0 else np.nan
    return dict(n=len(sub), days=len(g), obs=sub.y.mean(), model=sub.p.mean(), resid=100 * m, se=100 * se,
                lo=100 * (m - 1.96 * se), hi=100 * (m + 1.96 * se), p=p)


def vr_rows(g, sym):
    """H3c rows: for each date and start s (every 10 min), R^2 of the 20-min close-to-close return and the RV of the
    20 one-minute returns, and RV of the four 5-min returns. Requires all 21 closes present and no bad bar."""
    c = g["close"]
    lc = np.log(c)
    r1 = np.r_[np.nan, np.diff(lc)]
    mod = g["mod"]
    n = len(c)
    cand = np.flatnonzero((mod >= 480) & (mod <= 950) & (mod % 10 == 0))
    cand = cand[cand + 20 < n]
    rows = []
    allp = g["present"]
    badc = np.r_[0, np.cumsum(g["bad"].astype(int))]
    pc = np.r_[0, np.cumsum(allp.astype(int))]
    for s in cand:
        if pc[s + 20] - pc[s - 1] < 21 or badc[s + 20] - badc[s - 1] > 0:
            continue
        R2 = (lc[s + 19] - lc[s - 1]) ** 2
        RV = np.sum(r1[s:s + 20] ** 2)
        k5 = lc[[s - 1, s + 4, s + 9, s + 14, s + 19]]
        RV5 = np.sum(np.diff(k5) ** 2)
        rows.append((sym, g["date"][s], mod[s], R2, RV, RV5))
    V = pd.DataFrame(rows, columns=["sym", "date", "s", "R2", "RV", "RV5"])
    V["year"] = pd.DatetimeIndex(V.date).year
    return V


def vr_diff(V, cand_s, rest_mask_fn, rvcol="RV", n_boot=2000, block=5, seed=0):
    from apexstats import moving_block_bootstrap_indices
    V = V.copy()
    V["c"] = V.s.isin(cand_s)
    V["r"] = rest_mask_fn(V.s)
    days = np.array(sorted(V.date.unique()))
    di = {d: k for k, d in enumerate(days)}
    nd = len(days)
    A = np.zeros((nd, 4))
    for (d, c, r), sub in V.groupby(["date", "c", "r"]):
        if c:
            A[di[d], 0] += sub.R2.sum()
            A[di[d], 1] += sub[rvcol].sum()
        elif r:
            A[di[d], 2] += sub.R2.sum()
            A[di[d], 3] += sub[rvcol].sum()
    vr_c = A[:, 0].sum() / A[:, 1].sum()
    vr_r = A[:, 2].sum() / A[:, 3].sum()
    idx = moving_block_bootstrap_indices(nd, block, n_boot, rng=seed)
    B = A[idx].sum(axis=1)
    diff = B[:, 0] / B[:, 1] - B[:, 2] / B[:, 3]
    lo, hi = np.percentile(diff, [2.5, 97.5])
    p = 2 * min((diff <= 0).mean(), (diff >= 0).mean())
    return dict(days=nd, n_c=int(V.c.sum()), n_r=int(V.r.sum()), vr_cand=vr_c, vr_rest=vr_r, diff=vr_c - vr_r,
                lo=lo, hi=hi, p=max(p, 1.0 / n_boot))


def main():
    lines = []

    def P(s=""):
        print(s, flush=True)
        lines.append(s)

    results = []  # primary family
    # ---------------- NQL by year (H3a, H3b, H3c)
    m1 = D.load_1m("NQL")
    g = grid(m1)
    R, x, lr2, lvl, di = windows(g, "NQL")
    P(f"NQL windows {len(R)} days {R.date.nunique()}")
    mod = g["mod"]
    yr_of_min = pd.DatetimeIndex(g["date"]).year.values
    R["z_c"] = z_causal(R, x, lr2, di, mod)
    V = vr_rows(g, "NQL")
    for yr in (2023, 2024, 2025):
        Ry = R[R.year == yr].copy()
        Ry["z"] = z_insample(Ry, x, lvl, di, mod, yr_of_min == yr)
        Ry["p"], Ry["res"] = resid(Ry, Ry.z.values)
        cash = (Ry.s >= 560) & (Ry.s <= 580)
        st = cl_stat(Ry, cash)
        P(f"H3a NQL {yr}: 09:20-09:40 starts n={st['n']} days={st['days']} obs {st['obs']:.3f} model {st['model']:.3f}"
          f" resid {st['resid']:+.2f} pp [{st['lo']:+.2f}, {st['hi']:+.2f}] p={st['p']:.2g}")
        results.append(dict(test=f"H3a NQL {yr}", **st))
        # 10-min bins table
        for b in range(480, 660, 10):
            stb = cl_stat(Ry, (Ry.s >= b) & (Ry.s < b + 10))
            P(f"    bin {b // 60:02d}:{b % 60:02d} n={stb['n']} obs {stb['obs']:.3f} model {stb['model']:.3f} "
              f"resid {stb['resid']:+.2f} (SE {stb['se']:.2f})")
        for lab, msk in [("placebo 08:20-08:40", (Ry.s >= 500) & (Ry.s <= 520)),
                         ("rest of RTH 10:40-15:40", (Ry.s >= 640) & (Ry.s <= 940))]:
            s2 = cl_stat(Ry, msk)
            P(f"    {lab}: resid {s2['resid']:+.2f} (SE {s2['se']:.2f}) n={s2['n']}")
        # H3b causal
        Rc = Ry[np.isfinite(Ry.z_c) & (Ry.z_c > 0)].copy()
        fit = ~((Rc.s >= 530) & (Rc.s <= 630))
        Rc["p"], Rc["res"] = resid(Rc, Rc.z_c.values, fit_mask=fit.values)
        stc = cl_stat(Rc, (Rc.s >= 560) & (Rc.s <= 580))
        P(f"H3b NQL {yr} causal: 09:20-09:40 resid {stc['resid']:+.2f} pp [{stc['lo']:+.2f}, {stc['hi']:+.2f}] "
          f"p={stc['p']:.2g} n={stc['n']}")
        s3 = cl_stat(Rc, (Rc.s >= 640) & (Rc.s <= 940))
        s4 = cl_stat(Rc, (Rc.s >= 500) & (Rc.s <= 520))
        P(f"    causal rest-of-RTH resid {s3['resid']:+.2f} (SE {s3['se']:.2f}); placebo 08:20-08:40 "
          f"{s4['resid']:+.2f} (SE {s4['se']:.2f})")
        results.append(dict(test=f"H3b NQL {yr}", **stc))
        # H3c VR
        Vy = V[V.year == yr]
        rest = lambda s: (s >= 630) & (s <= 930)  # noqa: E731
        for rv in ("RV", "RV5"):
            vr = vr_diff(Vy, [570, 580], rest, rvcol=rv)
            vp = vr_diff(Vy, [510, 520], rest, rvcol=rv)
            P(f"H3c NQL {yr} [{rv}]: VR(09:30,09:40)={vr['vr_cand']:.3f} VR(rest)={vr['vr_rest']:.3f} diff "
              f"{vr['diff']:+.3f} [{vr['lo']:+.3f}, {vr['hi']:+.3f}] p={vr['p']:.3g} days={vr['days']}; placebo "
              f"VR(08:30,08:40)={vp['vr_cand']:.3f} diff {vp['diff']:+.3f} [{vp['lo']:+.3f}, {vp['hi']:+.3f}]")
            if rv == "RV":
                results.append(dict(test=f"H3c NQL {yr}", n=vr["n_c"], days=vr["days"], resid=vr["diff"],
                                    lo=vr["lo"], hi=vr["hi"], p=vr["p"], obs=vr["vr_cand"], model=vr["vr_rest"]))
    # VR profile by start, all years
    prof = V.groupby("s").apply(lambda s_: s_.R2.sum() / s_.RV.sum())
    P("VR profile NQL (all years), start: " + " ".join(f"{s // 60:02d}:{s % 60:02d}={v:.2f}"
                                                        for s, v in prof.items() if s % 30 == 0 or s in (570, 580)))
    # ---------------- CME 2026 (original sample, my loader) + H3e
    syms = ["ES", "NQ", "YM", "RTY", "CL", "GC"]
    RR, VV = [], []
    for s_ in syms:
        m1 = D.load_1m(s_)
        gg = grid(m1)
        Rs, xs, lr2s, lvls, dis = windows(gg, s_)
        Rs["z"] = z_insample(Rs, xs, lvls, dis, gg["mod"], np.ones(len(xs), bool))
        RR.append(Rs)
        VV.append(vr_rows(gg, s_))
    R6 = pd.concat(RR, ignore_index=True)
    R6["p"], R6["res"] = resid(R6, R6.z.values)
    P(f"CME 2026 windows {len(R6)} base {R6.y.mean():.3f}")
    idx4 = R6.sym.isin(["ES", "NQ", "YM", "RTY"])
    st = cl_stat(R6, idx4 & (R6.s >= 560) & (R6.s <= 580))
    P(f"  replication 2026 indices 09:20-09:40: resid {st['resid']:+.2f} [{st['lo']:+.2f}, {st['hi']:+.2f}] "
      f"(study: +13.11 SE 1.66) n={st['n']} days={st['days']}")
    for s_ in syms:
        st = cl_stat(R6, (R6.sym == s_) & (R6.s >= 560) & (R6.s <= 580))
        P(f"    {s_} 09:20-09:40 resid {st['resid']:+.2f} (SE {st['se']:.2f}) n={st['n']}")
    st = cl_stat(R6, (R6.sym == "CL") & (R6.s >= 530) & (R6.s <= 550))
    P(f"H3e CL 08:50-09:10 starts (09:00 open): resid {st['resid']:+.2f} [{st['lo']:+.2f}, {st['hi']:+.2f}] "
      f"p={st['p']:.2g} n={st['n']}")
    results.append(dict(test="H3e CL 09:00", **st))
    st = cl_stat(R6, (R6.sym == "GC") & (R6.s >= 490) & (R6.s <= 510))
    P(f"H3e GC 08:10-08:30 starts (08:20 open, repaired): resid {st['resid']:+.2f} [{st['lo']:+.2f}, {st['hi']:+.2f}]"
      f" p={st['p']:.2g} n={st['n']}")
    results.append(dict(test="H3e GC 08:20", **st))
    for s_, lo_, hi_ in [("CL", 480, 620), ("GC", 450, 620)]:
        for b in range(lo_, hi_, 10):
            stb = cl_stat(R6, (R6.sym == s_) & (R6.s >= b) & (R6.s < b + 10))
            P(f"    {s_} bin {b // 60:02d}:{b % 60:02d} n={stb['n']} obs {stb['obs']:.3f} model {stb['model']:.3f} "
              f"resid {stb['resid']:+.2f} (SE {stb['se']:.2f})")
    V6 = pd.concat(VV, ignore_index=True)
    rest = lambda s: (s >= 630) & (s <= 930)  # noqa: E731
    for s_ in syms:
        vr = vr_diff(V6[V6.sym == s_], [570, 580], rest)
        extra = ""
        if s_ == "CL":
            v2 = vr_diff(V6[V6.sym == s_], [540, 550], rest)
            extra = f"; key open VR(09:00,09:10)={v2['vr_cand']:.3f} diff {v2['diff']:+.3f} [{v2['lo']:+.3f}, {v2['hi']:+.3f}]"
        if s_ == "GC":
            v2 = vr_diff(V6[V6.sym == s_], [500, 510], rest)
            extra = f"; key open VR(08:20,08:30)={v2['vr_cand']:.3f} diff {v2['diff']:+.3f} [{v2['lo']:+.3f}, {v2['hi']:+.3f}]"
        P(f"  VR 2026 {s_}: VR(09:30,09:40)={vr['vr_cand']:.3f} rest {vr['vr_rest']:.3f} diff {vr['diff']:+.3f} "
          f"[{vr['lo']:+.3f}, {vr['hi']:+.3f}]{extra}")
    # ---------------- EXT fresh holdout (MNQ, MES; MGC cross-check)
    RR = []
    for path, s_ in [(MNQ, "MNQ"), (EXT + "MES_1min.csv", "MES"), (EXT + "MGC_1min.csv", "MGC")]:
        m1 = load_ext(path, s_)
        gg = grid(m1)
        Rs, xs, lr2s, lvls, dis = windows(gg, s_)
        Rs["z"] = z_insample(Rs, xs, lvls, dis, gg["mod"], np.ones(len(xs), bool))
        RR.append(Rs)
    RX = pd.concat(RR, ignore_index=True)
    RX["p"], RX["res"] = resid(RX, RX.z.values)
    fresh = RX.date >= np.datetime64("2026-04-16")
    for s_ in ["MNQ", "MES"]:
        st = cl_stat(RX, fresh & (RX.sym == s_) & (RX.s >= 560) & (RX.s <= 580))
        P(f"  EXT fresh (>= 2026-04-16) {s_} 09:20-09:40: resid {st['resid']:+.2f} [{st['lo']:+.2f}, {st['hi']:+.2f}]"
          f" n={st['n']} days={st['days']}")
    st = cl_stat(RX, fresh & RX.sym.isin(["MNQ", "MES"]) & (RX.s >= 560) & (RX.s <= 580))
    P(f"  EXT fresh MNQ+MES pooled 09:20-09:40: resid {st['resid']:+.2f} [{st['lo']:+.2f}, {st['hi']:+.2f}] "
      f"n={st['n']} days={st['days']}")
    for lab, msk in [("MGC 08:10-08:30", (RX.sym == "MGC") & (RX.s >= 490) & (RX.s <= 510)),
                     ("MGC 09:20-09:40", (RX.sym == "MGC") & (RX.s >= 560) & (RX.s <= 580))]:
        st = cl_stat(RX, msk)
        P(f"  {lab}: resid {st['resid']:+.2f} [{st['lo']:+.2f}, {st['hi']:+.2f}] n={st['n']} days={st['days']}")
    # GC repaired vs MGC on the overlap: share of overlap minutes with |close diff| > 2 points
    gcr = D.load_1m("GC").set_index("ts_utc").close
    mgc = load_ext(EXT + "MGC_1min.csv", "MGC").set_index("ts_utc").close
    j = pd.concat([gcr, mgc], axis=1, join="inner").dropna()
    j.columns = ["gc", "mgc"]
    dif = (j.gc - j.mgc).abs()
    P(f"  GC-repaired vs MGC overlap minutes={len(j)}: median |diff| {dif.median():.2f}, share > 5 pts "
      f"{(dif > 5).mean():.4f}, share > 20 pts {(dif > 20).mean():.4f}")
    # ---------------- multiple testing
    from apexstats import holm, benjamini_hochberg
    T = pd.DataFrame(results)
    T["holm"] = holm(T.p.values)[1]
    T["bh"] = benjamini_hochberg(T.p.values)[1]
    P("\nPRIMARY FAMILY (Holm over 11 tests):")
    for _, r in T.iterrows():
        P(f"  {r.test:16s} effect {r.resid:+.3f} CI [{r.lo:+.3f}, {r.hi:+.3f}] p={r.p:.3g} Holm={r.holm:.3g} "
          f"BH={r.bh:.3g} n={r.n} days={r.days}")
    T.to_csv(os.path.join(OUT, "p3_primary.csv"), index=False)
    with open(os.path.join(OUT, "p3_drive.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


def check_original():
    """Re-run the study's macro_attr.py row builder on ES and compare rows with the vectorised builder."""
    import glob
    df = pd.read_csv(glob.glob(D.CME + "ES/ES_1min_*.csv")[0], parse_dates=["datetime"])
    et = df.datetime.dt.tz_localize("UTC").dt.tz_convert("America/New_York")
    df["m"] = (et.dt.hour * 60 + et.dt.minute).values
    df["d"] = et.dt.date.values
    rec = []
    for d, gdf in df.groupby("d"):
        gdf = gdf.set_index("m")
        if len(gdf) < 900:
            continue
        for s in range(60, 960, 5):
            pre = gdf.loc[(gdf.index >= s - 60) & (gdf.index < s)]
            win = gdf.loc[(gdf.index >= s) & (gdf.index < s + 20)]
            if len(pre) < 50 or len(win) < 16:
                continue
            o = win.open.iloc[0]
            hi, lo = pre.high.max(), pre.low.min()
            if not (lo < o < hi):
                continue
            rec.append((pd.Timestamp(d), s, int(win.high.max() > hi or win.low.min() < lo)))
    A = pd.DataFrame(rec, columns=["date", "s", "y"])
    m1 = D.load_cme_1m("ES")
    m1.loc[:, "bad"] = False  # the original had no guard; compare without it
    B, *_ = windows(grid(m1), "ES")
    B["date"] = pd.to_datetime(B.date)
    M = A.merge(B[["date", "s", "y"]], on=["date", "s"], how="outer", suffixes=("_orig", "_vec"), indicator=True)
    print(M._merge.value_counts().to_dict(), "y agree:", (M.y_orig == M.y_vec).mean())


if __name__ == "__main__":
    if "--check" in sys.argv:
        check_original()
    else:
        main()
