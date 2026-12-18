"""R10 red-team: independent re-derivations and numeric checks for INFORMATION_THEORY.md (K2).
Written from the formulas, without importing the author's test scripts (itlib estimators are used only in check 6).
Writes ../out/r10_math_checks.txt.

1. PE3 under Gaussian AR(1): exact (arcsin) deficit vs the quadratic approximation 0.0424 phi^2; exact phi for a
   2-SD deficit in one W = 120 window (iid SD 0.00682 from T1 section 2).
2. Var ln(|sum r| / sqrt(sum r^2)) for iid Gaussian returns at H = 5, 20 and 1000: simulation, the exact Beta-based
   value (1/4)[psi1(1/2) - psi1(H/2)], and the asymptotic pi^2/8.
3. Kelly / information identities: ln 2 - H_b(p), and -0.5 ln(1 - rho^2) = 0.5 ln(1 + SNR).
4. Sample entropy of iid Gaussian, r = 0.2 SD: -ln P(|X - Y| <= 0.2).
5. Driftless Gaussian walk: E[ER20], P(ER20 >= 0.4).
6. Equal-frequency binned MI at independence: the marginal entropies carry NO bias (fixed counts), yet the MI bias is
   still (K-1)^2/(2n) (G-test: 2n I_hat ~ chi2 with (K-1)^2 df).
7. Counter-example: an out-of-sample incremental log-loss gain is NOT a lower bound on I(X;Y|Z). X = Z^2 carries no
   information beyond Z (I(X;Y|Z) = 0), yet it improves a misspecified linear-logistic base model OOS.
8. Smallest attainable p of an exact circular-shift test with shifts in [0.1 n, 0.9 n) at n = 113, 323, 453.
"""
import math
import os

import numpy as np
from scipy.stats import chi2
from sklearn.linear_model import LogisticRegression

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
rng = np.random.default_rng(20261210)
lines = []


def P(s=""):
    print(s, flush=True); lines.append(s)


# 1 ----------------------------------------------------------------------------------------------
def pe3_exact(phi):
    pm = 0.5 - math.asin((1 - phi) / 2) / math.pi
    p = np.r_[[pm / 2] * 2, [(1 - pm) / 4] * 4]
    return float(-(p * np.log(p)).sum() / math.log(6)), pm


P("== 1. PE3 deficit under AR(1): exact arcsin formula vs 0.0424 phi^2 ==")
SD = 0.00682
for phi in (0.042, 0.1, 0.3, 0.5, 0.57, 0.6):
    pe, pm = pe3_exact(phi)
    P(f"phi {phi:<5} P_mono {pm:.5f}  exact 1-PE3 {1 - pe:.6f} ({(1 - pe) / SD:.3f} SD)  quadratic {0.0424 * phi ** 2:.6f}"
      f" ({0.0424 * phi ** 2 / SD:.3f} SD)")
lo, hi = 0.0, 0.99
for _ in range(60):
    mid = 0.5 * (lo + hi)
    lo, hi = (mid, hi) if (1 - pe3_exact(mid)[0]) < 2 * SD else (lo, mid)
P(f"phi for a 2-SD deficit: exact {0.5 * (lo + hi):.3f}; quadratic approximation {math.sqrt(2 * SD / 0.0424):.3f}")
P("slope of P_mono at phi = 0: 1/(pi sqrt 3) = %.4f" % (1 / (math.pi * math.sqrt(3))))

# 2 ----------------------------------------------------------------------------------------------
P("\n== 2. Var ln(|sum r| / sqrt(sum r^2)), iid Gaussian returns (200k draws; 20k at H = 1000) ==")
# exact: T^2/H ~ Beta(1/2, (H-1)/2), so Var ln|T| = (1/4)[psi1(1/2) - psi1(H/2)]
from scipy.special import polygamma
for H in (5, 20, 1000):
    reps = 200_000 if H < 1000 else 20_000
    r = rng.standard_normal((reps, H))
    z = np.abs(r.sum(1)) / np.sqrt((r ** 2).sum(1))
    exact = 0.25 * (float(polygamma(1, 0.5)) - float(polygamma(1, H / 2)))
    P(f"H={H:<5} simulated var {np.var(np.log(z)):.3f}   exact (1/4)[psi1(1/2) - psi1(H/2)] = {exact:.3f}"
      f"   (asymptotic pi^2/8 = {math.pi ** 2 / 8:.3f})")

# 3 ----------------------------------------------------------------------------------------------
P("\n== 3. Information identities ==")
for p in (0.51, 0.52, 0.55, 0.60):
    hb = -(p * math.log(p) + (1 - p) * math.log(1 - p))
    P(f"accuracy {p}: ln2 - H_b = {math.log(2) - hb:.6f} nats; Kelly growth p ln 2p + (1-p) ln 2(1-p) ="
      f" {p * math.log(2 * p) + (1 - p) * math.log(2 * (1 - p)):.6f}")
P(f"accuracy giving 0.0005 nats: {0.5 + math.sqrt(0.0005 / 2):.4f} (second-order 2(p-1/2)^2 = I)")
for ic in (0.03, 0.05, 0.10):
    snr = ic ** 2 / (1 - ic ** 2)
    P(f"IC {ic}: -0.5 ln(1-rho^2) = {-0.5 * math.log(1 - ic ** 2):.6f}; 0.5 ln(1+SNR) = {0.5 * math.log(1 + snr):.6f}")
P(f"rho_I for 0.001 nats: {math.sqrt(1 - math.exp(-0.002)):.4f}")
for dlt in (0.006, 0.01, 0.024):
    P(f"relative squared-error reduction {dlt:.3f} -> -0.5 ln(1 - delta) = {-0.5 * math.log(1 - dlt):.4f} nats")

# 4 ----------------------------------------------------------------------------------------------
from scipy.stats import norm  # noqa: E402

c = 2 * norm.cdf(0.2 / math.sqrt(2)) - 1
P(f"\n== 4. SampEn iid Gaussian, r = 0.2 SD: P(|X-Y|<=0.2) = {c:.5f}; -ln = {-math.log(c):.4f}")

# 5 ----------------------------------------------------------------------------------------------
r = rng.standard_normal((200_000, 20))
er = np.abs(r.sum(1)) / np.abs(r).sum(1)
P(f"\n== 5. ER20, driftless Gaussian walk (200k windows): mean {er.mean():.4f} (1/sqrt 20 = {1 / math.sqrt(20):.4f});"
  f" P(ER20 >= 0.4) {np.mean(er >= 0.4):.4f}; noise scale sqrt(pi/2)/sqrt(20) = {math.sqrt(math.pi / 2) / math.sqrt(20):.3f}")

# 6 ----------------------------------------------------------------------------------------------
P("\n== 6. Equal-frequency binned MI at independence (K x K, 2,000 reps) ==")


def h(cnt):
    p = cnt[cnt > 0] / cnt.sum()
    return float(-(p * np.log(p)).sum())


for K, n in ((10, 1000), (10, 323), (30, 1000)):
    mis, hx = [], []
    for _ in range(2000):
        x = rng.standard_normal(n); y = rng.standard_normal(n)
        bx = np.searchsorted(np.quantile(x, np.linspace(0, 1, K + 1)[1:-1]), x, side="right")
        by = np.searchsorted(np.quantile(y, np.linspace(0, 1, K + 1)[1:-1]), y, side="right")
        J = np.zeros((K, K)); np.add.at(J, (bx, by), 1)
        hx.append(h(J.sum(1))); mis.append(h(J.sum(1)) + h(J.sum(0)) - h(J.ravel()))
    P(f"K={K} n={n}: mean H_hat(X) - ln K = {np.mean(hx) - math.log(K):+.5f} (marginals fixed by construction);"
      f" mean MI_hat {np.mean(mis):.4f}; (K-1)^2/(2n) = {(K - 1) ** 2 / (2 * n):.4f};"
      f" share of 2n*MI_hat above the chi2((K-1)^2) 95% point {np.mean(2 * n * np.array(mis) > chi2.ppf(0.95, (K - 1) ** 2)):.3f}")

# 7 ----------------------------------------------------------------------------------------------
P("\n== 7. Incremental log-loss gain vs conditional MI (X = Z^2, so I(X;Y|Z) = 0 exactly) ==")


def ll(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


gains = []
for rep in range(50):
    ntr, nte = 20_000, 20_000
    z = rng.standard_normal(ntr + nte); x = z ** 2
    pr = 1 / (1 + np.exp(-(-0.5 + 0.4 * z + 0.5 * z ** 2)))
    y = (rng.uniform(size=len(z)) < pr).astype(int)
    tr, te = slice(0, ntr), slice(ntr, None)
    base = LogisticRegression(C=1e4, max_iter=2000).fit(z[tr, None], y[tr])
    aug = LogisticRegression(C=1e4, max_iter=2000).fit(np.c_[z, x][tr], y[tr])
    gains.append(np.mean(ll(y[te], base.predict_proba(z[te, None])[:, 1]) - ll(y[te], aug.predict_proba(np.c_[z, x][te])[:, 1])))
g = np.array(gains)
P(f"OOS log-loss gain of adding X = Z^2 to a linear-logistic base in Z: mean {g.mean():+.5f} nats/obs"
  f" (SD over 50 reps {g.std():.5f}); true I(X;Y|Z) = 0. The gain is misspecification repair, not information beyond Z.")

# 8 ----------------------------------------------------------------------------------------------
P("\n== 8. Exact circular-shift test, shifts s in [floor(0.1 n), n - floor(0.1 n)) ==")
for n in (113, 323, 453):
    lo_ = max(1, int(0.1 * n)); ns = n - 2 * lo_
    P(f"n={n}: {ns} admissible shifts; smallest attainable p = 1/{ns + 1} = {1 / (ns + 1):.4f}")
open(os.path.join(OUT, "r10_math_checks.txt"), "w").write("\n".join(lines) + "\n")
