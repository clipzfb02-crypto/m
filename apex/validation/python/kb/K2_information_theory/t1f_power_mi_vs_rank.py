"""T1f (post-hoc methodological check, written 2026-11-30 after T3 had been seen): power of the copula-KSG MI test
versus a Spearman rank-correlation test on the SAME iid samples, with each test's own null quantile.

Motivation: in T3, volatility features with |Spearman| ~ 0.25-0.43 against |R_H| often failed the KSG shift-null at
p < 0.01 (e.g. BTC_1h lrv20, H = 20: Spearman +0.249 at n = 1569, KSG excess MI +0.003, p = 0.39).

Designs (x ~ N(0,1)):
  monotone   y = rho*x + sqrt(1-rho^2)*e                     (Gaussian; Spearman sees it)
  scale      y = exp(b*x) * e, b chosen so that corr_S(x, |y|) ~ target   (dependence only through scale;
             Spearman(x, y) = 0 by symmetry; this is the 'volatility feature vs signed return' case)
Tests at level 1% (one-sided for MI, two-sided |rho_S| for Spearman); null quantiles from 600 independent pairs per n.
KSG k = 5 on copula ranks with jitter (itlib.copula, itlib.mi_ksg). 200 reps per cell.
Writes out/t1f_power.txt."""
import sys
import time

import numpy as np
from scipy.stats import spearmanr

import itlib as L

rng = np.random.default_rng(20261130)
lines = []


def P(s=""):
    print(s, flush=True); lines.append(s)


def stats(x, y):
    return L.mi_ksg(L.copula(x, rng), L.copula(y, rng), 5), abs(spearmanr(x, y)[0])


t0 = time.time()
NS = [113, 323, 1000, 4000]
NNULL, NREP = 600, 200
null = {}
for n in NS:
    v = np.array([stats(rng.standard_normal(n), rng.standard_normal(n)) for _ in range(NNULL)])
    null[n] = (np.quantile(v[:, 0], 0.99), np.quantile(v[:, 1], 0.99), v[:, 0].mean(), v[:, 0].std())
    P(f"null n={n}: KSG mean {null[n][2]:+.4f} SD {null[n][3]:.4f} q99 {null[n][0]:.4f};  |rho_S| q99 {null[n][1]:.4f}")


def b_for(target):
    """b such that Spearman(x, |exp(b x) e|) ~ target (calibrated on 400k draws)."""
    x = rng.standard_normal(400_000); e = np.abs(rng.standard_normal(400_000))
    lo, hi = 0.0, 3.0
    for _ in range(30):
        b = 0.5 * (lo + hi)
        s = spearmanr(x[:50_000], (np.exp(b * x) * e)[:50_000])[0]
        lo, hi = (b, hi) if s < target else (lo, b)
    return 0.5 * (lo + hi)


P("\npower at 1% (share of 200 reps rejecting); 'true MI' for the Gaussian case is -0.5 ln(1 - rho^2)")
P("design    strength  n     KSG_power  Spearman_power  mean_MI  (true MI)  mean|rho_S|")
for design, levels in (("monotone", (0.1, 0.2, 0.3)), ("scale", (0.1, 0.2, 0.3))):
    for lev in levels:
        b = b_for(lev) if design == "scale" else None
        for n in NS:
            res = []
            for _ in range(NREP):
                x = rng.standard_normal(n)
                if design == "monotone":
                    y = lev * x + np.sqrt(1 - lev ** 2) * rng.standard_normal(n)
                else:
                    y = np.exp(b * x) * rng.standard_normal(n)
                res.append(stats(x, y))
            res = np.array(res)
            pk = (res[:, 0] > null[n][0]).mean(); ps = (res[:, 1] > null[n][1]).mean()
            tm = -0.5 * np.log(1 - lev ** 2) if design == "monotone" else float("nan")
            lab = f"rho={lev}" if design == "monotone" else f"rhoS(x,|y|)={lev} (b={b:.3f})"
            P(f"{design:<9} {lab:<26} {n:>5}  {pk:.3f}      {ps:.3f}           {res[:, 0].mean():+.4f}  {tm:.4f}     {res[:, 1].mean():.3f}")
P(f"\nruntime {time.time() - t0:.0f}s")
open(f"{L.OUT}/t1f_power.txt", "w").write("\n".join(lines) + "\n")
