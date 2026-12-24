"""R10 red-team (2026-11-28): scan for contract-month interleaving (roll-week prints from two contract months) that
the pre-registered integrity rule (>4/6/15 x ATR14) and the study's >1.5% jump-and-back scan cannot see, because the
calendar spread is only 0.6-0.8% of price (YM ~330 pts, RTY ~18 pts, ES ~55 pts, NQ ~250 pts).

Detectors (all on RAW files, before any repair):
  jb  : |O_t - C_{t-1}| > K_GAP x ATR14[t-1] followed within 6 bars by an opposite open/close gap of 0.7-1.3x the size
  wick: a wick (H - max(O,C) or min(O,C) - L) > K_WICK x ATR14[t-1] whose length matches the file's typical spread
Prints the clusters by calendar date so the roll weeks are visible."""
import sys, json
import numpy as np, pandas as pd
import e4lib as E

K_GAP, K_WICK = 1.5, 6.0


def scan(name, d):
    a = E.to_arrays(d, "America/New_York")
    O, H, L, C = a["O"], a["H"], a["L"], a["C"]
    A = E.atr(H, L, C, 14); pa = np.r_[np.nan, A[:-1]]; pc = np.r_[np.nan, C[:-1]]
    g = O - pc
    n = len(C); jb = []
    for t in range(20, n - 1):
        if not np.isfinite(pa[t]) or abs(g[t]) <= K_GAP * pa[t]:
            continue
        for j in range(t + 1, min(t + 7, n)):
            for x in (O[j] - C[j - 1], C[j] - C[j - 1]):
                if np.sign(x) == -np.sign(g[t]) and 0.7 < abs(x) / abs(g[t]) < 1.3:
                    jb.append((t, j)); break
            else:
                continue
            break
    wu = H - np.maximum(O, C); wd = np.minimum(O, C) - L
    wk = np.where((np.maximum(wu, wd) > K_WICK * pa) & np.isfinite(pa))[0]
    T = a["T"]
    days = {}
    for t, j in jb:
        k = str(T[t].date()); days.setdefault(k, []).append(("jb", round(float(g[t]), 2), round(float(g[t] / pa[t]), 1)))
    for t in wk:
        k = str(T[t].date()); w = max(wu[t], wd[t]); days.setdefault(k, []).append(("wick", round(float(w), 2), round(float(w / pa[t]), 1)))
    return dict(n=n, n_jb=len(jb), n_wick=int(len(wk)), days=days,
                jb_idx=[int(t) for t, _ in jb], wick_idx=[int(t) for t in wk])


if __name__ == "__main__":
    res = {}
    for s in ("ES", "NQ", "RTY", "YM", "CL", "GC"):
        for tf in ("1h", "1min"):
            d = E.load_cme(s, tf)
            r = scan(f"{s}_{tf}", d)
            res[f"{s}_{tf}"] = r
            print(f"{s}_{tf}: n={r['n']} jump-and-back={r['n_jb']} wick>{K_WICK}ATR={r['n_wick']}")
            for k in sorted(r["days"]):
                v = r["days"][k]
                if len(v) >= 2 or tf == "1h":
                    print(f"    {k}: {len(v)} {v[:6]}")
    json.dump(res, open(E.OUT + "/r10_roll_scan.json", "w"), indent=1, default=float)
