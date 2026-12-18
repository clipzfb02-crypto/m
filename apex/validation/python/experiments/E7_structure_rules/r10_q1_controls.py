"""R10 red-team, Q1 (the main E7 'PASS'): is 'fractal levels hold ~2 pp more than geometry' robust to
(a) time of day and (b) volatility regime, and does the sign-flip null band reproduce with independent code?

Post-hoc robustness check written by R10 before running it (not part of the E7 pre-registration):
  - Statistic: pooled 1h-family OOS D10 = S10 - B10 for F3 (and F5) pivots, as registered (report A3).
  - B10 variants, all EXACT expectations over eligible bars of the same dataset and split:
      B_all  : any bar (= the registered distance-matched random level, without Monte-Carlo noise);
      B_hour : bars with the same clock hour as the pivot's confirmation bar (ET for CME, UTC for BTC);
      B_atr  : bars in the same decile of the causal 500-bar ATR14 percentile rank as the confirmation bar.
  - Null: 20 sign-flip copies (log space, own implementation of A11.2), same pipeline, same baselines.
  - Reading rule (fixed before the run): the Q1 effect is called robust if, for B_hour and B_atr, the real OOS D10
    CI excludes 0 and the real estimate lies below the 2.5% point of its own 20-copy null.
Run: python r10_q1_controls.py   -> out/r10_q1_controls.json / .md
"""
import os
import sys
import json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r10_independent as I  # noqa: E402  (own loader wrapper, fractals, bootstrap)

OUT = I.OUT
NSEED = 20


def pct_rank(x, L=500):
    n = len(x)
    out = np.full(n, np.nan)
    for t in range(L, n):
        w = x[t - L:t]
        if np.isfinite(w).all() and np.isfinite(x[t]):
            out[t] = 100.0 * np.mean(w <= x[t])
    return out


class Arr:
    """minimal container so that the same Q1 code runs on real and sign-flipped bars."""
    def __init__(self, X, o, h, l, c):
        self.name, self.day, self.ts, self.sp_src = X.name, X.day, X.ts, X
        self.o, self.h, self.l, self.c = o, h, l, c
        self.n = len(c)
        self.atr = I.atr_wilder(h, l, c)
        self.sp = X.sp.copy()
        bad = ~(np.isfinite(self.atr) & (self.atr > 0))
        self.sp[bad] = -1
        if X.name == "BTC_1h":
            self.hour = pd.DatetimeIndex(X.ts).hour.values
        else:
            self.hour = pd.DatetimeIndex(X.ts).hour.values  # CME/NQ ts are naive ET
        self.acell = np.clip(np.nan_to_num(pct_rank(self.atr), nan=-10) // 10, -1, 9).astype(int)


def signflip(X, seed):
    rng = np.random.default_rng(seed)
    lo, lh, ll, lc = (np.log(v) for v in (X.o, X.h, X.l, X.c))
    lpc = np.r_[lc[0], lc[:-1]]
    do, dh, dl, dc = lo - lpc, lh - lpc, ll - lpc, lc - lpc
    s = rng.choice([-1.0, 1.0], len(lc)); s[0] = 1
    no = np.where(s > 0, do, -do); nh = np.where(s > 0, dh, -dl); nl = np.where(s > 0, dl, -dh)
    nc = np.where(s > 0, dc, -dc)
    C = lc[0] + np.cumsum(np.r_[0.0, nc[1:]])
    PC = np.r_[C[0], C[:-1]]
    O, H, L = PC + no, PC + nh, PC + nl
    O[0], H[0], L[0] = lo[0], lh[0], ll[0]
    return np.exp(O), np.exp(H), np.exp(L), np.exp(C)


def q1(A, p):
    n, c, h, l, a, sp = A.n, A.c, A.h, A.l, A.atr, A.sp
    hi, lo = I.fractals(h, l, p)
    fmax = I.fwd_ext(h, 10, np.max)
    fmin = I.fwd_ext(l, 10, np.min)
    exc = {1: (fmax - c) / a, -1: (c - fmin) / a}
    # sorted excursion arrays per (split, type, key)
    tabs = {}
    for s in (0, 1):
        m = sp == s
        for typ in (1, -1):
            e = exc[typ]
            tabs[(s, typ, "all", 0)] = np.sort(e[m])
            for hr in range(24):
                mm = m & (A.hour == hr)
                if mm.sum() >= 30:
                    tabs[(s, typ, "hour", hr)] = np.sort(e[mm])
            for q in range(-1, 10):
                mm = m & (A.acell == q)
                if mm.sum() >= 30:
                    tabs[(s, typ, "atr", q)] = np.sort(e[mm])
    rows = []
    for typ, piv in ((1, hi), (-1, lo)):
        cf = piv + p
        cf = cf[cf < n]
        pv = (h if typ > 0 else l)[cf - p]
        k = sp[cf] >= 0
        cf, pv = cf[k], pv[k]
        d = (pv - c[cf]) / a[cf] if typ > 0 else (c[cf] - pv) / a[cf]
        S = (fmax[cf] > pv) if typ > 0 else (fmin[cf] < pv)
        out = dict(day=A.day[cf], sp=sp[cf], S=S.astype(float), typ=np.full(len(cf), typ))
        for key, keyarr in (("all", np.zeros(len(cf), int)), ("hour", A.hour[cf]), ("atr", A.acell[cf])):
            B = np.full(len(cf), np.nan)
            for j in range(len(cf)):
                arr = tabs.get((sp[cf[j]], typ, key, keyarr[j]))
                if arr is not None:
                    B[j] = 1.0 - np.searchsorted(arr, d[j], side="right") / len(arr)
            out["B_" + key] = B
        rows.append(pd.DataFrame(out))
    df = pd.concat(rows, ignore_index=True)
    df["ds"] = A.name
    return df


def pooled_oos(dfs, key):
    d = pd.concat(dfs, ignore_index=True)
    d = d[(d.sp == 1) & d["B_" + key].notna()]
    return float((d.S - d["B_" + key]).mean())


def main():
    res = {}
    real = {3: [], 5: []}
    nulls = {3: {s: [] for s in range(NSEED)}, 5: {s: [] for s in range(NSEED)}}
    for name in I.FAM:
        X = I.D(name)
        A = Arr(X, X.o, X.h, X.l, X.c)
        for p in (3, 5):
            real[p].append(q1(A, p))
        for s in range(NSEED):
            o, h, l, c = signflip(X, 5000 + s)
            As = Arr(X, o, h, l, c)
            for p in (3, 5):
                nulls[p][s].append(q1(As, p))
        print("done", name, flush=True)
    lines = ["| pivots | baseline | real OOS D10 [CI] | n | null mean | null 2.5-97.5% | real − null mean | below band |",
             "|---|---|---|---|---|---|---|---|"]
    for p in (3, 5):
        dreal = pd.concat(real[p], ignore_index=True)
        for key in ("all", "hour", "atr"):
            d = dreal[(dreal.sp == 1) & dreal["B_" + key].notna()]
            r = I.cbb(d.day.values, (d.S - d["B_" + key]).values)
            nv = np.array([pooled_oos(nulls[p][s], key) for s in range(NSEED)])
            band = np.percentile(nv, [2.5, 97.5])
            res[f"F{p}_{key}"] = dict(real=r, null=nv.tolist(), band=band.tolist())
            lines.append(f"| F{p} | B_{key} | {r['est']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}] | {r['n']} | "
                         f"{nv.mean():+.4f} | [{band[0]:+.4f}, {band[1]:+.4f}] | {r['est'] - nv.mean():+.4f} | "
                         f"{'yes' if r['est'] < band[0] else 'no'} |")
        # per market, hour-matched
        for ds in I.FAM:
            d = dreal[(dreal.sp == 1) & (dreal.ds == ds) & dreal.B_hour.notna()]
            res[f"F{p}_hour_{ds}"] = float((d.S - d.B_hour).mean())
    lines.append("")
    lines.append("Per-market OOS D10 with the hour-matched baseline: " + "; ".join(
        f"F{p} {ds} {res[f'F{p}_hour_{ds}']:+.4f}" for p in (3, 5) for ds in I.FAM))
    json.dump(res, open(os.path.join(OUT, "r10_q1_controls.json"), "w"), indent=1)
    open(os.path.join(OUT, "r10_q1_controls.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
