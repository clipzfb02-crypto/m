"""I2 check for KB 08 (ICT and SMC): re-baseline the study's premium/discount race with the horizon-conditioned null.

Background. The ict_pd study (dev-notes/study/ict_pd.final.md §2.6, test "E4") measured, from position
p = (C - L) / (H - L) inside a dealing range, P(range high is reached before range low) and compared it with p,
the driftless gambler's-ruin value. Its sampler keeps only DECIDED races (a range extreme was hit within the cap
of 400 bars on CME 1h, 1,500 on BTC 1h) and drops the rest. Check I1 shows that p is the right null only for an
unbounded horizon: conditional on a decision within H bars, the nearer extreme is favoured beyond p
(MATH F-34). This check rebuilds the study's sample with the study's rules and adds the zero-drift F-34 baseline
for every sampled bar:

    base_F34 = P_top(T) / (P_top(T) + P_bot(T)),  x = p * W, W = (H - L) / A_s, T = bars left in the cap,
    per-bar sd s1 = 0.625 * A_s (A_s = Wilder ATR14 at the sampled close), continuous monitoring (bar highs and
    lows see the path extreme, so the continuous series is the matching null).

Sample rules copied from the study (re-implemented, not imported): every 3rd bar from bar 50; ranges "pivot"
(last confirmed 5/5 fractal high and low, each extended by later highs/lows) and "ipda20" (prior 20 completed
trading days; CME trading day starts 18:00 ET); price strictly inside the range; touches count (high >= H);
same-bar double hits score 0.5. CME symbols ES, NQ, RTY, YM, CL (the study left GC out); no roll guard (the
study had none). Standard errors are cluster-robust over blocks of 200 sampled-bar indices, as in the study.

Sensitivity: s1 x 0.8 and x 1.25 (realised volatility over the next 400 bars need not equal 0.625 * ATR14).

Run:  python3 i2_pd_horizon_rebaseline.py --data-root DIR   (or set I2_DATA_ROOT, or SP = the session scratchpad)
      DIR holds amt_data/cme/<SYM>/<SYM>_1h_*.csv and classic_tools/btc_1h.csv (the study's local copies;
      by default $SP/brief/study/, the same files the E-series loaders read).
"""
import argparse
import glob
import math
import os

import numpy as np
import pandas as pd

DEFAULT_ROOT = os.environ.get("I2_DATA_ROOT") or os.path.join(os.environ.get("SP", "."), "brief", "study") + os.sep
S1 = 0.625
ZONES = [(0.0, 0.25, "deep DISC"), (0.25, 0.5, "DISC"), (0.5, 0.75, "PREM"), (0.75, 1.0, "deep PREM")]


def p_top_by_T(x, L, T, s, nmax=600):
    """Vectorised: P(top at L hit before bottom at 0, and by time T), start x, per-step sd s (arrays)."""
    r = x / L
    tot = r.copy()
    k = (math.pi * s) ** 2 * T / (2.0 * L * L)
    for n in range(1, nmax + 1):
        tot -= 2.0 * (-1) ** (n + 1) / (n * math.pi) * np.sin(n * math.pi * r) * np.exp(-n * n * k)
    return np.clip(tot, 0.0, 1.0)


def atr14(h, l, c):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    a = np.full(len(c), np.nan)
    if len(c) > 14:
        a[14] = tr[1:15].mean()
        for i in range(15, len(c)):
            a[i] = a[i - 1] + (tr[i] - a[i - 1]) / 14.0
    return a


def pivots(H_, L_, p=5):
    n = len(H_)
    ph, pl = np.full(n, np.nan), np.full(n, np.nan)
    hs, ls = pd.Series(H_), pd.Series(L_)
    lmaxH = hs.shift(1).rolling(p).max().values
    rmaxH = hs[::-1].shift(1).rolling(p).max().values[::-1]
    lminL = ls.shift(1).rolling(p).min().values
    rminL = ls[::-1].shift(1).rolling(p).min().values[::-1]
    for c in np.flatnonzero((H_ > lmaxH) & (H_ >= rmaxH)):
        if c + p < n:
            ph[c + p] = H_[c]
    for c in np.flatnonzero((L_ < lminL) & (L_ <= rminL)):
        if c + p < n:
            pl[c + p] = L_[c]
    return ph, pl


def ranges(df, kind, cme):
    Hh, Ll = df.high.values.astype(float), df.low.values.astype(float)
    n = len(Hh)
    if kind == "pivot":
        ph, pl = pivots(Hh, Ll, 5)
        rH, rL = np.full(n, np.nan), np.full(n, np.nan)
        cH = cL = np.nan
        for i in range(n):
            if not np.isnan(ph[i]):
                cH = ph[i]
            if not np.isnan(pl[i]):
                cL = pl[i]
            if not np.isnan(cH):
                cH = max(cH, Hh[i])
            if not np.isnan(cL):
                cL = min(cL, Ll[i])
            rH[i], rL[i] = cH, cL
        return rH, rL
    day = (df.t + pd.Timedelta(hours=6)).dt.date.values if cme else df.t.dt.date.values
    dd = pd.DataFrame({"day": day, "h": Hh, "l": Ll}).groupby("day").agg(h=("h", "max"), l=("l", "min"))
    dd["H20"] = dd.h.shift(1).rolling(20).max()
    dd["L20"] = dd.l.shift(1).rolling(20).min()
    m = pd.DataFrame({"day": day}).merge(dd[["H20", "L20"]], left_on="day", right_index=True, how="left")
    return m.H20.values, m.L20.values


def first_idx(mask):
    w = np.flatnonzero(mask)
    return int(w[0]) if len(w) else -1


def sample(df, tag, kind, cap, cme):
    Hh, Ll, C = (df[k].values.astype(float) for k in ("high", "low", "close"))
    A = atr14(Hh, Ll, C)
    rH, rL = ranges(df, kind, cme)
    n = len(C)
    rows, undecided = [], 0
    for s in range(50, n - 2, 3):
        hi, lo = rH[s], rL[s]
        if not (np.isfinite(hi) and np.isfinite(lo)) or hi <= lo or not (lo < C[s] < hi) or not np.isfinite(A[s]):
            continue
        e = min(n, s + 1 + cap)
        a = first_idx(Hh[s + 1:e] >= hi)
        b = first_idx(Ll[s + 1:e] <= lo)
        if a < 0 and b < 0:
            undecided += 1
            continue
        y = 1.0 if (a >= 0 and (b < 0 or a < b)) else 0.0 if (b >= 0 and (a < 0 or b < a)) else 0.5
        rows.append((tag, (C[s] - lo) / (hi - lo), y, (hi - lo) / A[s], e - s - 1, f"{tag}{s // 200}"))
    return rows, undecided


def summ(r, clu):
    m = r.mean()
    g = pd.Series(r - m).groupby(clu).sum().values
    se = math.sqrt((g ** 2).sum()) / len(r)
    return m, (m / se if se > 0 else float("nan"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=DEFAULT_ROOT)
    root = os.path.join(ap.parse_args().data_root, "")
    sets = []
    for sym in ("ES", "NQ", "RTY", "YM", "CL"):
        d = pd.read_csv(glob.glob(root + f"amt_data/cme/{sym}/{sym}_1h_*.csv")[0])
        d["t"] = pd.to_datetime(d.datetime).dt.tz_localize("UTC").dt.tz_convert("America/New_York")
        sets.append(("CME1h", sym, d.reset_index(drop=True), 400, True))
    b = pd.read_csv(root + "classic_tools/btc_1h.csv")
    b["t"] = pd.to_datetime(b.datetime)
    sets.append(("BTC1h", "BTC", b.reset_index(drop=True), 1500, False))

    print("I2. Premium/discount race re-baselined: study null p vs zero-drift horizon-conditioned F-34 null")
    print("    edge = mean(y) - mean(null), pp; z cluster-robust (200-bar blocks). s1 = 0.625 ATR14 per bar.")
    for grp in ("CME1h", "BTC1h"):
        for kind in ("pivot", "ipda20"):
            rows, und = [], 0
            for g, tag, d, cap, cme in sets:
                if g != grp:
                    continue
                r, u = sample(d, tag, kind, cap, cme)
                rows += r
                und += u
            R = pd.DataFrame(rows, columns=["tag", "p", "y", "W", "Tb", "clu"])
            W, T, p = R.W.values, R.Tb.values.astype(float), R.p.values
            base = {}
            for f in (0.8, 1.0, 1.25):
                s = S1 * f
                up = p_top_by_T(p * W, W, T, s)
                dn = p_top_by_T((1 - p) * W, W, T, s)
                base[f] = np.where(up + dn > 0, up / np.maximum(up + dn, 1e-300), p)
            tau = (S1 ** 2) * T / W ** 2
            print(f"\n{grp} {kind}: decided n = {len(R)}, undecided dropped = {und} "
                  f"({100 * und / (und + len(R)):.1f}%); W/ATR median {np.median(W):.1f} "
                  f"[p10 {np.percentile(W, 10):.1f}, p90 {np.percentile(W, 90):.1f}]; "
                  f"tau = s1^2 T / W^2 median {np.median(tau):.3f}")
            print("  zone       n      hit    null p  edge_p (z)      null F34  edge_F34 (z)    "
                  "F34 edge at s1 x0.8 / x1.25")
            for lo_, hi_, name in ZONES:
                k = (p > lo_) & (p <= hi_)
                if k.sum() < 30:
                    continue
                y, clu = R.y.values[k], R.clu.values[k]
                ep, zp = summ(y - p[k], clu)
                ef, zf = summ(y - base[1.0][k], clu)
                e08, _ = summ(y - base[0.8][k], clu)
                e125, _ = summ(y - base[1.25][k], clu)
                print(f"  {name:9s} {k.sum():6d}  {100 * y.mean():5.1f}  {100 * p[k].mean():5.1f}   "
                      f"{100 * ep:+5.1f} ({zp:+.1f})    {100 * base[1.0][k].mean():5.1f}    "
                      f"{100 * ef:+5.1f} ({zf:+.1f})      {100 * e08:+5.1f} / {100 * e125:+5.1f}")


if __name__ == "__main__":
    main()
