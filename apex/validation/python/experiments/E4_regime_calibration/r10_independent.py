"""R10 red-team (2026-11-28): independent re-implementation of the R1 and R2 headline numbers.
Only the raw loaders of e4lib are reused (E.datasets); indicators, percentile ranks, the hysteresis classifier,
outcomes, the survival surfaces, the scoring and the day-block bootstrap are re-written here from the
pre-registration text, so a shared bug in e4lib would show up as a mismatch.
Checks:
  R1  OOS R^2 of the Hys-A ATR14-percentile 3-state mean model for Y = log(range/ATR14) and Ya = log(range/ATR100)
  R2  OOS log loss of P0 (pooled survival of excursion/ATR14) and P1 (per-state survival shrunk to P0 with m = 200),
      dLL% with a calendar-day cluster bootstrap, and calibration-in-the-large by state.
Usage: python3 r10_independent.py [1h|5m|btc ...]"""
import sys, math, json
import numpy as np, pandas as pd
import e4lib as E


def wilder(x, n):
    # Wilder RMA seeded with the SMA of the first n values (pandas ewm seeds differently; we follow Pine)
    out = np.full(len(x), np.nan); s = np.nan
    for i in range(len(x)):
        if i == n - 1:
            s = np.mean(x[:n])
        elif i >= n:
            s = s + (x[i] - s) / n
        out[i] = s
    return out


def tr_(h, l, c):
    pc = np.concatenate([[c[0]], c[:-1]])
    return np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])


def prank(x, w=500):
    # 100 * count(previous w values <= x_t) / w ; written with a sorted-window approach (different from e4lib)
    out = np.full(len(x), np.nan)
    from bisect import bisect_right, insort
    import collections
    win = collections.deque(); srt = []
    for t in range(len(x)):
        if len(win) == w and np.isfinite(x[t]) and all(np.isfinite(srt[:1])):
            out[t] = 100.0 * bisect_right(srt, x[t]) / w
        if np.isfinite(x[t]):
            win.append(x[t]); insort(srt, x[t])
            if len(win) > w:
                old = win.popleft(); del srt[bisect_right(srt, old) - 1]
        else:
            win.clear(); srt = []
    return out


def hys(p, lo_in=20, lo_out=30, hi_in=80, hi_out=70, dwell=5):
    s = np.full(len(p), -1); cur = -1; since = 0
    for t, v in enumerate(p):
        if np.isnan(v):
            s[t] = cur; continue
        if cur < 0:
            cur = 0 if v <= lo_in else 2 if v >= hi_in else 1; since = 0
        else:
            since += 1
            if since > dwell:
                nxt = cur
                if cur == 0:
                    nxt = 2 if v >= hi_in else (1 if v > lo_out else 0)
                elif cur == 2:
                    nxt = 0 if v <= lo_in else (1 if v < hi_out else 2)
                else:
                    nxt = 0 if v <= lo_in else (2 if v >= hi_in else 1)
                if nxt != cur:
                    cur = nxt; since = 0
        s[t] = cur
    return s


def fwd_hl(h, l, H):
    n = len(h); mx = np.full(n, np.nan); mn = np.full(n, np.nan)
    hs = pd.Series(h[::-1]).rolling(H).max().values[::-1]; ls = pd.Series(l[::-1]).rolling(H).min().values[::-1]
    mx[:-1] = hs[1:]; mn[:-1] = ls[1:]   # max over t+1..t+H
    return mx, mn


def cluster_ci(num, den, cl, reps=2000, seed=1):
    u, inv = np.unique(cl, return_inverse=True)
    a = np.bincount(inv, weights=num); b = np.bincount(inv, weights=den)
    rng = np.random.default_rng(seed); k = len(u)
    bs = []
    for _ in range(reps):
        i = rng.integers(0, k, k); bs.append(a[i].sum() / b[i].sum())
    return num.sum() / den.sum(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), k


def run(fam):
    res = {}
    D = np.array([0.5, 1, 1.5, 2, 3, 4, 6]); stride = 2 if fam == "5m" else 1
    for H in (20, 60):
        es, e0, esa, e0a, cl = [], [], [], [], []
        L0, L1, YY, SS, CL2 = [], [], [], [], []
        for name, a, mins in E.datasets(fam):
            h, l, c = a["H"], a["L"], a["C"]; n = len(c)
            tr = tr_(h, l, c); A14 = wilder(tr, 14); A100 = wilder(tr, 100)
            st = hys(prank(A14))
            mx, mn = fwd_hl(h, l, H)
            Y = np.log((mx - mn) / A14); Ya = np.log((mx - mn) / A100)
            cut = 600 + int((n - 600) * 0.6)
            isx = np.arange(600, cut - H); oos = np.arange(cut, n - H)
            ok = np.isfinite(Y) & np.isfinite(Ya) & (st >= 0)
            isx = isx[ok[isx]]; oos = oos[ok[oos]]
            k = max(1, math.ceil(H / E.BPD[fam]))
            day = np.array([d.toordinal() // k for d in a["date"]])
            for tgt, A_, B_ in ((Y, es, e0), (Ya, esa, e0a)):
                m0 = tgt[isx].mean(); mk = np.array([tgt[isx][st[isx] == j].mean() for j in range(3)])
                A_.append((tgt[oos] - mk[st[oos]]) ** 2); B_.append((tgt[oos] - m0) ** 2)
            cl.append(day[oos])
            # R2
            isr = isx[::stride] if stride > 1 else isx
            oor = oos[::stride] if stride > 1 else oos
            # e4lib applies the stride before the validity filter; replicate that ordering
            isr = np.arange(600, cut - H)[::stride]; oor = np.arange(cut, n - H)[::stride]
            eu = (mx - c) / A14; ed = (c - mn) / A14
            okr = np.isfinite(eu) & np.isfinite(ed) & (st >= 0) & np.isfinite(A100) & (A14 > 0)
            # e4lib also requires a finite TOD clock (needs t >= 13 and t + H < n): always true inside these ranges
            isr = isr[okr[isr]]; oor = oor[okr[oor]]
            ei = np.concatenate([eu[isr], ed[isr]]); si = np.concatenate([st[isr], st[isr]])
            srt0 = np.sort(ei); srtk = [np.sort(ei[si == j]) for j in range(3)]; nk = [np.sum(st[isr] == j) for j in range(3)]
            S = lambda srt, x: np.clip(1 - np.searchsorted(srt, x, "left") / len(srt), 1e-3, 1 - 1e-3)
            for e in (eu, ed):
                for dd in D:
                    y = (e[oor] >= dd).astype(float)
                    p0 = np.full(len(oor), S(srt0, dd))
                    p1 = np.array([(nk[j] * S(srtk[j], dd) + 200 * S(srt0, dd)) / (nk[j] + 200) for j in range(3)])[st[oor]]
                    YY.append(y); L0.append(p0); L1.append(p1); SS.append(st[oor]); CL2.append(day[oor])
        cl = np.concatenate(cl)
        out = {}
        for tag, A_, B_ in (("R2_Y", es, e0), ("R2_Ya", esa, e0a)):
            r, lo, hi, k = cluster_ci(np.concatenate(A_), np.concatenate(B_), cl)
            out[tag] = [1 - r, 1 - hi, 1 - lo]
        y = np.concatenate(YY); p0 = np.clip(np.concatenate(L0), 1e-4, 1 - 1e-4); p1 = np.clip(np.concatenate(L1), 1e-4, 1 - 1e-4)
        s = np.concatenate(SS); c2 = np.concatenate(CL2)
        ll = lambda p: -(y * np.log(p) + (1 - y) * np.log(1 - p))
        r, lo, hi, k = cluster_ci(ll(p1), ll(p0), c2)
        out["n_probes"] = int(len(y)); out["blocks"] = int(k)
        out["LL_P0"] = float(ll(p0).mean()); out["LL_P1"] = float(ll(p1).mean())
        out["dLL_P1_P0_pct"] = [100 * (r - 1), 100 * (lo - 1), 100 * (hi - 1)]
        out["CITL_P0_CNE"] = [100 * float(y[s == j].mean() - p0[s == j].mean()) for j in range(3)]
        out["CITL_P1_CNE"] = [100 * float(y[s == j].mean() - p1[s == j].mean()) for j in range(3)]
        res[H] = out
        print(fam, H, json.dumps(out, default=lambda v: round(float(v), 5)), flush=True)
    return res


if __name__ == "__main__":
    fams = sys.argv[1:] or ["1h", "btc"]
    allr = {f: run(f) for f in fams}
    json.dump(allr, open(E.OUT + "/r10_independent_" + "_".join(fams) + ".json", "w"), indent=1, default=float)
