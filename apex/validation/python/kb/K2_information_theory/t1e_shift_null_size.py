"""T1e: how anti-conservative is T3's circular-shift MI null at the persistence of the REAL thinned series?
(T1c found 12% rejections at nominal 5% when both series are AR(1) with phi = 0.9.)
Part 1: lag-1 autocorrelation of the thinned OOS series used in T3 (every H-th bar of the test segment), per dataset.
Part 2: size of the shift-null KSG test for independent AR(1) pairs at those persistence levels, n = 1500 and 400,
200 replications, 100 shifts each. Writes out/t1e_shift_null_size.txt."""
import math

import numpy as np
import pandas as pd

import itlib as L

rng = np.random.default_rng(31)
lines = []


def P(s):
    print(s, flush=True); lines.append(s)


def acf1(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; x = x - x.mean()
    return float((x[1:] * x[:-1]).sum() / (x * x).sum())


P("== Part 1: lag-1 ACF of thinned OOS series (as used in T3) ==")
P("dataset   H   n     pe3    sampen  lrv20  lrv120  er20   |R_H|   D1")
acfs = {}
for name in L.DATASETS:
    f = pd.read_pickle(f"{L.OUT}/feat_{name}.pkl"); n = len(f); cut = int(0.6 * n)
    for H in (20, 5):
        g = f.iloc[np.arange(cut, n - H, H)]
        R = g[f"R{H}"].values
        vals = [acf1(g[c].values) for c in ("pe3", "sampen", "lrv20", "lrv120", "er20")] + \
               [acf1(np.abs(R)), acf1((R > 0).astype(float))]
        acfs[(name, H)] = vals
        P(f"{name:<9} {H:<3} {len(g):<5} " + "  ".join(f"{v:+.2f}" for v in vals))
a = np.array(list(acfs.values()))
P(f"median over datasets x H: pe3 {np.median(a[:, 0]):+.2f}, sampen {np.median(a[:, 1]):+.2f}, lrv20 {np.median(a[:, 2]):+.2f},"
  f" lrv120 {np.median(a[:, 3]):+.2f}, |R_H| {np.median(a[:, 5]):+.2f}, D1 {np.median(a[:, 6]):+.2f}")


def ar1(n, phi):
    e = rng.standard_normal(n); x = np.empty(n); x[0] = e[0]
    s = math.sqrt(1 - phi ** 2)
    for i in range(1, n):
        x[i] = phi * x[i - 1] + s * e[i]
    return x


P("\n== Part 2: size of the circular-shift null (KSG k=5, copula), independent AR(1) pairs, 200 reps x 100 shifts ==")
P("phi_x  phi_y  n     reject@5%  [95% CI]        reject@1%")
for n, pairs in ((1500, ((0.8, 0.0), (0.8, 0.3), (0.95, 0.3), (0.95, 0.6), (0.9, 0.9))), (400, ((0.8, 0.3), (0.95, 0.6)))):
    for px, py in pairs:
        R = 200; r5 = r1 = 0
        for rep in range(R):
            x = L.copula(ar1(n, px), rng); y = L.copula(ar1(n, py), rng)
            est = lambda u, v: L.mi_ksg(u, v, 5)
            mi = est(x, y); nl = L.shift_null(x, y, est, 100, seed=rep)
            p = (1 + (nl >= mi).sum()) / 101
            r5 += p < 0.05; r1 += p < 0.01
        q = r5 / R; se = math.sqrt(max(q * (1 - q), 1e-9) / R)
        P(f"{px:<6} {py:<6} {n:<5} {q:.3f}      [{max(0, q - 1.96 * se):.3f}, {q + 1.96 * se:.3f}]  {r1 / R:.3f}")
open(f"{L.OUT}/t1e_shift_null_size.txt", "w").write("\n".join(lines) + "\n")
