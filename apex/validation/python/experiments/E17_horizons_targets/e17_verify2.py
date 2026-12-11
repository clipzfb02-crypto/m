"""E17 verification part 2 (added on resume): brute-force re-derivation, on real data, of the stored scenario
geometry and labels for random origins, independent of the numba stack / kernels:
  - target T and invalidation I from first principles (pivots confirmed at p+5, untaken = no later high above it,
    prior-session extreme alive = not exceeded in the current session), distance window [0.25, 8] ATR;
  - touch time of T and I, the liquidity / first-passage labels at every H, Z_H;
  - the window contains no bad bar and no segment change;
  - the I3 (vol shock) and I1 (structure break) landmark flags at H = 60.
Writes out/verify2.txt."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e17data  # noqa: E402
import e17feat  # noqa: E402

HS = [5, 10, 20, 40, 60, 80, 100, 120]
L = 5


def pivot_flags(h, l):
    n = len(h)
    isph = np.zeros(n, bool)
    ispl = np.zeros(n, bool)
    for p in range(L, n - L):
        isph[p] = np.all(h[p - L:p] < h[p]) and np.all(h[p + 1:p + L + 1] <= h[p])
        ispl[p] = np.all(l[p - L:p] > l[p]) and np.all(l[p + 1:p + L + 1] >= l[p])
    return isph, ispl


def brute_levels(h, l, c, atr, sess, t, s, isph, ispl):
    a = atr[t]
    P = np.arange(L, t - L + 1)
    # suffix max / min of h, l over (p, t]
    smax = np.maximum.accumulate(h[t:0:-1])[::-1]   # smax[i] = max(h[i+1 .. t]) for i = 0..t-1
    smin = np.minimum.accumulate(l[t:0:-1])[::-1]
    piv_hi = h[P][isph[P] & (smax[P] <= h[P])]
    piv_lo = l[P][ispl[P] & (smin[P] >= l[P])]
    # prior-session extremes
    t0 = t
    while t0 > 0 and sess[t0 - 1] == sess[t]:
        t0 -= 1
    p0 = t0 - 1
    while p0 > 0 and sess[p0 - 1] == sess[t0 - 1]:
        p0 -= 1
    pdh = h[p0:t0].max() if t0 > 0 else np.nan
    pdl = l[p0:t0].min() if t0 > 0 else np.nan
    pdh_alive = t0 > 0 and h[t0:t + 1].max() <= pdh
    pdl_alive = t0 > 0 and l[t0:t + 1].min() >= pdl

    def nearest_up(levels):
        cand = levels[levels >= c[t] + 0.25 * a] if len(levels) else levels
        if len(cand) == 0:
            return np.nan
        m = cand.min()
        return m if m <= c[t] + 8 * a else np.nan

    def nearest_dn(levels):
        cand = levels[levels <= c[t] - 0.25 * a] if len(levels) else levels
        if len(cand) == 0:
            return np.nan
        m = cand.max()
        return m if m >= c[t] - 8 * a else np.nan

    sw_up, sw_dn = nearest_up(piv_hi), nearest_dn(piv_lo)
    tu = sw_up
    if pdh_alive and c[t] + 0.25 * a <= pdh <= c[t] + 8 * a and (np.isnan(tu) or pdh < tu):
        tu = pdh
    td = sw_dn
    if pdl_alive and c[t] - 8 * a <= pdl <= c[t] - 0.25 * a and (np.isnan(td) or pdl > td):
        td = pdl
    if s == 1:
        return tu, sw_dn
    return td, sw_up


def check(name, nsamp=150, seed=7):
    df, meta = e17data.load(name)
    f = e17feat.compute(df)
    z = np.load(os.path.join(HERE, "out", f"{name}.npz"))
    h, l, c = df.high.values, df.low.values, df.close.values
    bad, seg = df.bad.values.astype(bool), df.seg.values
    sess = df.sess.values
    atr = f["atr14"]
    isph, ispl = pivot_flags(h, l)
    rng = np.random.default_rng(seed)
    rows = np.flatnonzero(z["scen"])
    pick = rng.choice(rows, size=min(nsamp, len(rows)), replace=False)
    errs = {"T": 0, "I": 0, "tT": 0, "tI": 0, "yliq": 0, "yfp": 0, "Z": 0, "window": 0, "I3": 0, "I1": 0}
    for r in pick:
        t = int(z["t"][r])
        s = int(z["s"][r])
        T_b, I_b = brute_levels(h, l, c, atr, sess, t, s, isph, ispl)
        T_s = c[t] + s * z["a"][r] * atr[t]
        I_s = c[t] - s * z["b"][r] * atr[t]
        if not np.isclose(T_b, T_s, rtol=0, atol=1e-6 * max(1, abs(T_s))):
            errs["T"] += 1
        if not np.isclose(I_b, I_s, rtol=0, atol=1e-6 * max(1, abs(I_s))):
            errs["I"] += 1
        vk = int(z["validk"][r])
        w = slice(t + 1, t + vk + 1)
        if bad[w].any() or (seg[w] != seg[t]).any():
            errs["window"] += 1
        hh, ll = h[w], l[w]
        hitT = np.flatnonzero(hh >= T_b) if s == 1 else np.flatnonzero(ll <= T_b)
        hitI = np.flatnonzero(ll <= I_b) if s == 1 else np.flatnonzero(hh >= I_b)
        tT = hitT[0] + 1 if len(hitT) else 999
        tI = hitI[0] + 1 if len(hitI) else 999
        errs["tT"] += int(tT != z["tT"][r])
        errs["tI"] += int(tI != z["tI"][r])
        for hi, H in enumerate(HS):
            if vk < H:
                if np.isfinite(z["yliq"][r, hi]):
                    errs["yliq"] += 1
                continue
            errs["yliq"] += int(float(tT <= H) != z["yliq"][r, hi])
            errs["yfp"] += int(float(tT <= H and tT < tI) != z["yfp"][r, hi])
            errs["Z"] += int(not np.isclose((c[t + H] - c[t]) / atr[t], z["ZH"][r, hi]))
        if vk >= 60:
            j = 15
            prev_atr = atr[t:t + j]
            tr = np.maximum(h[t + 1:t + j + 1], c[t:t + j]) - np.minimum(l[t + 1:t + j + 1], c[t:t + j])
            i3 = bool((tr >= 3 * prev_atr).any())
            i1 = bool((f["bias"][t + 1:t + j + 1] == -s).any())
            errs["I3"] += int(i3 != bool(z["lm60_fired"][r, 2]))
            errs["I1"] += int(i1 != bool(z["lm60_fired"][r, 0]))
    return len(pick), errs


if __name__ == "__main__":
    out = []
    for nm in ("NQL_1h", "ES_5m", "RTY_1m", "BTC_1h"):
        n, e = check(nm)
        out.append(f"{nm}: checked {n} random scenario origins; mismatches {e}")
        print(out[-1], flush=True)
    with open(os.path.join(HERE, "out", "verify2.txt"), "w") as fh:
        fh.write("\n".join(out) + "\n")
