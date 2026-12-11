"""L1 check for KB 07 (liquidity theory): reach geometry from published coefficients.

Standard library only. No market data is read. Every number printed is a recomputation from formulas and
coefficients already published in the project (APEX_MATHEMATICS F-28/F-29, E6 D.1, DOL spec §8.5):

  Part 1  Zero-drift Brownian touch prior p0(d, H) = 2*Phi(-d / (s1*sqrt(H))), s1 = 0.625 ATR (MATH F-28),
          its 50% distance 0.42156*sqrt(H), and the E6 empirical 50% distance d50(H) = 0.33*H^0.57 (E6 D.1).
  Part 2  The RESEARCH prior (MATH F-29, from E3 B.7, 5m-like curve, H = 60):
          eta = 1.548 - 1.053*ln d - 0.174*(ln d)^2 - 0.573*lvr, d clamped to [0.25, 6];
          its values on a grid and its 50% distance d_half(lvr) (DOL spec §8.5).
          For contrast, the 1h-like curve (E3 B.7; not used at launch): 1.494, -1.019, -0.259, -1.341.
  Part 3  What the two curves imply for ranking: both are strictly decreasing in d on [0.25, 6], so the
          within-side rank equals the distance order (turning points printed).

Run:  python3 l1_reach_geometry.py
"""
import math
from statistics import NormalDist

N = NormalDist()
S1 = 0.625  # MATH F-28: Brownian per-bar sd in ATR units (ATR ~ 1.6 sigma)


def p0(d, H):
    return 2.0 * N.cdf(-d / (S1 * math.sqrt(H)))


def d50_p0(H):
    return N.inv_cdf(0.75) * S1 * math.sqrt(H)


def d50_e6(H):
    return 0.33 * H ** 0.57


def eta(d, lvr, a, b1, b2, c):
    dd = min(max(d, 0.25), 6.0)
    L = math.log(dd)
    return a + b1 * L + b2 * L * L + c * lvr


def sig(x):
    return 1.0 / (1.0 + math.exp(-x))


def d_half(lvr, a, b1, b2, c):
    # solve a + b1*L + b2*L^2 + c*lvr = 0 for the root inside the band (b2 < 0)
    disc = b1 * b1 - 4.0 * b2 * (a + c * lvr)
    L = (-b1 - math.sqrt(disc)) / (2.0 * b2)
    return min(max(math.exp(L), 0.25), 6.0)


RES = (1.548, -1.053, -0.174, -0.573)   # 5m-like (RESEARCH prior)
H1 = (1.494, -1.019, -0.259, -1.341)    # 1h-like (not used at launch)

print("Part 1. Zero-drift touch prior p0(d, H) (MATH F-28) and 50% distances")
print("  H     p0(0.5)  p0(1)   p0(2)   p0(4)   d50[p0]  d50[E6 0.33*H^0.57]  E6/p0")
for H in (3, 5, 10, 20, 40, 60, 120):
    print("  %-5d %.3f    %.3f   %.3f   %.3f   %.3f    %.3f                %.3f" % (
        H, p0(0.5, H), p0(1, H), p0(2, H), p0(4, H), d50_p0(H), d50_e6(H), d50_e6(H) / d50_p0(H)))
print("  Note: E6 fitted d50 on H <= 20; values at H >= 40 are extrapolations (DOL spec §8.5).")
for H in (5, 10, 20):
    k_eff = N.inv_cdf(0.75) * math.sqrt(H) / d50_e6(H)
    print("  implied kappa_eff at H=%d (d50 = 0.6745*sqrt(H)/kappa): %.3f  (Brownian kappa = 1.6)" % (H, k_eff))

print()
print("Part 2. RESEARCH prior (MATH F-29) at H = 60; rows lvr, columns d (ATR)")
grid = (0.25, 0.5, 1, 2, 4, 6)
print("  lvr    " + "  ".join("d=%-4g" % d for d in grid) + "   d_half")
for lvr in (-0.3, 0.0, 0.3):
    vals = "  ".join("%.3f " % sig(eta(d, lvr, *RES)) for d in grid)
    print("  %+.1f   %s  %.2f" % (lvr, vals, d_half(lvr, *RES)))
print("  1h-like curve (E3 B.7, not used at launch), same grid:")
for lvr in (-0.3, 0.0, 0.3):
    vals = "  ".join("%.3f " % sig(eta(d, lvr, *H1)) for d in grid)
    print("  %+.1f   %s  %.2f" % (lvr, vals, d_half(lvr, *H1)))
print("  p0 at H = 60 on the same grid:  " + "  ".join("%.3f " % p0(d, 60) for d in grid)
      + "  %.2f" % d50_p0(60))

print()
print("Part 3. Turning points d* = exp(-b1/(2*b2)) (curves decrease in d for d > d*)")
for name, (a, b1, b2, c) in (("RESEARCH 5m-like", RES), ("1h-like", H1)):
    print("  %-17s d* = %.4f ATR  (< 0.25: rank = distance order on [0.25, 6])" % (name, math.exp(-b1 / (2 * b2))))
