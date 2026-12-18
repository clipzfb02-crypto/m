"""T1c: re-verification after the Ross-estimator counting fix in itlib._count_1d_strict (the original T1 section 8
was run before the fix and showed a -0.11 nat bias), plus size checks of the two null procedures that T3 uses:
  (a) circular-shift null for MI between two AUTOCORRELATED but independent series;
  (b) local-permutation null for KSG-CMI, drawn WITH replacement among the 5 nearest Z-neighbours (T3's fast
      variant; the pre-registration named Runge's without-replacement scheme), under conditional independence
      X _|_ Y | Z with strong X-Z and Y-Z dependence.
No market data. Writes out/t1c_recheck.txt.
"""
import math
import time

import numpy as np
from scipy.integrate import quad
from scipy.spatial import cKDTree
from scipy.stats import norm

import itlib as L

rng = np.random.default_rng(20261129)
lines = []


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True); lines.append(s)


t0 = time.time()
P("== 8 (re-run). Ross discrete-continuous MI after the fix; binary Y (p=.5), X|Y ~ N(+/-delta, 1), n=3000, 100 reps ==")
for delta in (0.0, 0.05, 0.2, 0.5):
    def f(x):
        p1 = norm.pdf(x, delta); p0 = norm.pdf(x, -delta); m = 0.5 * (p1 + p0)
        return 0.5 * (p1 * math.log(p1 / m) + p0 * math.log(p0 / m))
    tru = quad(f, -12, 12)[0]
    raw, cop = [], []
    for _ in range(100):
        yy = rng.integers(0, 2, 3000); xx = rng.standard_normal(3000) + np.where(yy == 1, delta, -delta)
        raw.append(L.mi_ross(xx, yy, 5)); cop.append(L.mi_ross(L.copula(xx), yy, 5))
    P(f"delta={delta:<5} true {tru:.5f}  Ross(raw) mean {np.mean(raw):+.5f} SD {np.std(raw):.5f}"
      f"  Ross(copula) mean {np.mean(cop):+.5f} SD {np.std(cop):.5f}")
P("unbalanced labels p=0.3, delta=0, n=1500, 100 reps:")
e = []
for _ in range(100):
    yy = (rng.random(1500) < 0.3).astype(int); xx = rng.standard_normal(1500)
    e.append(L.mi_ross(L.copula(xx), yy, 5))
P(f"  Ross(copula) mean {np.mean(e):+.5f} SD {np.std(e):.5f}")


def ar1(n, phi):
    x = np.empty(n); x[0] = rng.standard_normal()
    for i in range(1, n):
        x[i] = phi * x[i - 1] + math.sqrt(1 - phi ** 2) * rng.standard_normal()
    return x


P("\n== (a) circular-shift null: size of the test at nominal 5% and 1%; X, Y independent AR(1) with phi=0.9 ==")
P("   (phi=0.9 is far more persistent than the thinned features; the iid-permutation null would over-reject here)")
for n in (1500, 4000):
    rej5 = rej1 = 0; rej5_iid = 0; R = 60
    for rep in range(R):
        x = L.copula(ar1(n, 0.9)); y = L.copula(ar1(n, 0.9))
        est = lambda a, b: L.mi_ksg(a, b, 5)
        mi = est(x, y)
        nl = L.shift_null(x, y, est, 100, seed=rep)
        p = (1 + (nl >= mi).sum()) / 101
        rej5 += p < 0.05; rej1 += p < 0.01
        perm = np.array([est(x, rng.permutation(y)) for _ in range(40)])
        rej5_iid += ((1 + (perm >= mi).sum()) / 41) < 0.05
    P(f"   n={n}: rejection rate shift-null p<.05 {rej5 / R:.2f}, p<.01 {rej1 / R:.2f};"
      f" iid-permutation null p<.05 {rej5_iid / R:.2f}")


def lp_fast(x, y, z, k=5, kperm=5, nperm=100, seed=0):
    r = np.random.default_rng(seed)
    _, nb = cKDTree(z).query(z, k=kperm + 1, p=np.inf); nb = nb[:, 1:]
    out = np.empty(nperm); n = len(x)
    for b in range(nperm):
        out[b] = L.cmi_ksg(x[nb[np.arange(n), r.integers(0, kperm, n)]], y, z, k)
    return out


P("\n== (b) local-permutation CMI null (with replacement, T3 variant): size under X _|_ Y | Z ==")
P("   z (3-D Gaussian); x = 0.7 z1 + 0.3 z2 + e; y = 0.6 z1 + 0.4 z3 + e'; all margins copula-transformed")
for n in (1000, 2000):
    rej5 = rej1 = 0; R = 40; vals = []
    for rep in range(R):
        z = rng.standard_normal((n, 3))
        x = 0.7 * z[:, 0] + 0.3 * z[:, 1] + rng.standard_normal(n)
        y = 0.6 * z[:, 0] + 0.4 * z[:, 2] + rng.standard_normal(n)
        zc = np.c_[L.copula(z[:, 0]), L.copula(z[:, 1]), L.copula(z[:, 2])]
        xc, yc = L.copula(x), L.copula(y)
        c = L.cmi_ksg(xc, yc, zc, 5); vals.append(c)
        nl = lp_fast(xc, yc, zc, nperm=100, seed=rep)
        p = (1 + (nl >= c).sum()) / 101
        rej5 += p < 0.05; rej1 += p < 0.01
    P(f"   n={n}: mean CMI estimate {np.mean(vals):+.5f} (true 0); rejection p<.05 {rej5 / R:.2f}, p<.01 {rej1 / R:.2f}")
P("   power check, same design plus y += 0.15 x (true partial dependence):")
for n in (1000, 2000):
    rej5 = 0; R = 20
    for rep in range(R):
        z = rng.standard_normal((n, 3))
        x = 0.7 * z[:, 0] + 0.3 * z[:, 1] + rng.standard_normal(n)
        y = 0.6 * z[:, 0] + 0.4 * z[:, 2] + 0.15 * x + rng.standard_normal(n)
        zc = np.c_[L.copula(z[:, 0]), L.copula(z[:, 1]), L.copula(z[:, 2])]
        xc, yc = L.copula(x), L.copula(y)
        c = L.cmi_ksg(xc, yc, zc, 5)
        nl = lp_fast(xc, yc, zc, nperm=100, seed=1000 + rep)
        rej5 += ((1 + (nl >= c).sum()) / 101) < 0.05
    P(f"   n={n}: rejection p<.05 {rej5 / R:.2f}")
P(f"\nruntime {time.time() - t0:.0f}s")
open(f"{L.OUT}/t1c_recheck.txt", "w").write("\n".join(lines) + "\n")
