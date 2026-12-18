"""T1b: closed-form ordinal-pattern theory for Gaussian processes, checked by simulation, plus the
information <-> correlation <-> R^2 <-> Kelly conversion table. Writes out/t1b_ordinal_theory.txt.

Derivation (m = 3, Gaussian stationary returns with lag correlations rho1, rho2):
  increments D1 = r2 - r1, D2 = r3 - r2 have corr  c = (2 rho1 - 1 - rho2) / (2 (1 - rho1)).
  P(r1 < r2 < r3) = P(D1 > 0, D2 > 0) = 1/4 + arcsin(c) / (2 pi)   (Sheppard's orthant formula)
  P(monotone) = 2 * that. The four non-monotone patterns are equiprobable (time reversal + sign flip).
  AR(1): rho1 = phi, rho2 = phi^2  ->  c = -(1 - phi)/2,  P_mono = 1/2 - arcsin((1 - phi)/2) / pi,
  dP_mono/dphi at 0 = 1/(pi sqrt 3) = 0.1838;  PE3 = [-P ln(P/2) - (1-P) ln((1-P)/4)] / ln 6,
  second-order: 1 - PE3 = (2.25 / ln 6) * (P_mono - 1/3)^2 = 1.256 * delta^2 = 0.0424 phi^2.
"""
import math

import numpy as np

import itlib as L

rng = np.random.default_rng(7)
lines = []


def P(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)


def pmono_gauss(r1, r2):
    c = (2 * r1 - 1 - r2) / (2 * (1 - r1))
    return 2 * (0.25 + math.asin(c) / (2 * math.pi))


def pe_from_pmono(pm):
    return (-pm * math.log(pm / 2) - (1 - pm) * math.log((1 - pm) / 4)) / math.log(6)


P("== AR(1): analytic P_mono, PE3 (infinite window) vs simulation (n=600k, pooled pattern counts) ==")
P("phi    P_mono_th  P_mono_sim  PE3_th     PE3_sim    1-PE3_th  0.0424*phi^2")
for phi in (-0.3, -0.1, -0.05, 0.0, 0.05, 0.1, 0.3, 0.5):
    n = 600_000; e = rng.standard_normal(n); y = np.empty(n); y[0] = e[0]
    for i in range(1, n):
        y[i] = phi * y[i - 1] + e[i]
    codes = L.pattern_codes(y, 3); c = np.bincount(codes[codes >= 0], minlength=6).astype(float); p = c / c.sum()
    pm_sim = p[0] + p[5]; pe_sim = -(p * np.log(p)).sum() / math.log(6)
    pm = pmono_gauss(phi, phi ** 2); pe = pe_from_pmono(pm)
    P(f"{phi:+.2f}  {pm:.5f}    {pm_sim:.5f}     {pe:.6f}  {pe_sim:.6f}  {1-pe:.6f}  {0.0424*phi**2:.6f}")
P("non-monotone pattern probabilities at phi=0.3 (should be equal):", np.round(p[1:5], 4))
P()
P("== Detectability in one rolling window (W=120, PE3 SD under iid = 0.0068 from T1 section 2) ==")
for phi in (0.02, 0.05, 0.1, 0.2):
    P(f"phi={phi:.2f}: PE3 deficit {0.0424*phi**2:.6f} = {0.0424*phi**2/0.0068:.3f} SD;"
      f" ordinal-persistence shift {phi/(math.pi*math.sqrt(3)):.4f} vs its iid SD"
      f" {math.sqrt((1/3)*(2/3)/118):.4f} (binomial approx) = {phi/(math.pi*math.sqrt(3))/math.sqrt((1/3)*(2/3)/118):.2f} SD")
P("phi needed for a 2-SD PE3 deficit:", round(math.sqrt(2 * 0.0068 / 0.0424), 3))
P()
P("== Conversions: correlation (IC) -> Gaussian MI -> R^2; binary accuracy -> MI -> Kelly growth ==")
for ic in (0.01, 0.02, 0.03, 0.05, 0.1, 0.2):
    mi = -0.5 * math.log(1 - ic ** 2)
    P(f"IC {ic:.2f}: R^2 = {ic**2:.4f}; MI = -0.5 ln(1-IC^2) = {mi:.6f} nats = 0.5 ln(1+SNR) with SNR = {ic**2/(1-ic**2):.5f}")
for mi in (0.0005, 0.001, 0.005, 0.01, 0.02):
    P(f"excess MI {mi:.4f} nats -> MI-implied correlation rho_I = {math.sqrt(1-math.exp(-2*mi)):.4f}")
P()
P("== Binned MI bias at independence: (Kx-1)(Ky-1)/(2n) ==")
for K, n in ((10, 1000), (10, 5000), (30, 1000), (30, 5000)):
    sims = []
    for _ in range(200):
        x = rng.standard_normal(n); y = rng.standard_normal(n); sims.append(L.mi_binned(x, y, K))
    P(f"K={K} n={n}: theory {(K-1)**2/(2*n):.5f}  simulated {np.mean(sims):.5f}")
open(L.OUT + "/t1b_ordinal_theory.txt", "w").write("\n".join(lines) + "\n")
