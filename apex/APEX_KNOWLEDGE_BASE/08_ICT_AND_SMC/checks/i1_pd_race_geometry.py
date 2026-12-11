"""I1 check for KB 08 (ICT and SMC): what a premium/discount reading equals under zero drift.

No market data is read. The check asks one question: if price has no drift, what is the probability that the
weak extreme of a dealing range is traded before the protected extreme, as a function of the range position
pos = (C - L) / (H - L), the range width W (ATR) and the horizon H (bars)?

  * Unbounded horizon: P(top first) = pos exactly (gambler's ruin for any continuous martingale).
  * Within H bars: three outcomes (top first, bottom first, neither). Computed by the eigen-series for a
    Brownian motion between two absorbing barriers, per-bar sd s1 = 0.625 ATR (MATH F-28 / F-34 convention):
        P_top(T) = x/L - sum_{n>=1} 2(-1)^(n+1)/(n*pi) * sin(n*pi*x/L) * exp(-n^2 pi^2 s1^2 T / (2 L^2)),
    with x = distance to the bottom barrier, L = W.
  * A Monte Carlo cross-check (numpy, Gaussian increments on a fine sub-grid) of the same quantities.
  * The atlas 00 N2 example: barriers 3 sigma above and 9 sigma below, H = 30 bars of unit sigma; atlas R10 states
    the decided-race probability exceeds the unbounded 0.75 by +11.8 pp (simulated).

Run:  python3 i1_pd_race_geometry.py
"""
import math
import numpy as np

S1 = 0.625


def p_top_by_T(x, L, T, s=S1, nmax=400):
    """P(top barrier at L hit before bottom at 0, and by time T), start x in (0, L)."""
    tot = x / L
    for n in range(1, nmax + 1):
        tot -= 2.0 * (-1) ** (n + 1) / (n * math.pi) * math.sin(n * math.pi * x / L) * \
            math.exp(-(n * math.pi * s) ** 2 * T / (2.0 * L * L))
    return min(max(tot, 0.0), 1.0)


def race(pos, W, H, s=S1):
    x = pos * W
    up = p_top_by_T(x, W, H, s)
    dn = p_top_by_T(W - x, W, H, s)
    nei = max(0.0, 1.0 - up - dn)
    cond = up / (up + dn) if up + dn > 0 else float("nan")
    return up, dn, nei, cond


def mc(pos, W, H, s=S1, n=20000, sub=40, seed=7):
    rng = np.random.default_rng(seed)
    x = np.full(n, pos * W)
    alive = np.ones(n, bool)
    res = np.zeros(n, np.int8)  # +1 top, -1 bottom, 0 neither
    sd = s / math.sqrt(sub)
    for _ in range(H * sub):
        x[alive] += rng.normal(0.0, sd, alive.sum())
        top = alive & (x >= W)
        bot = alive & (x <= 0.0)
        res[top] = 1
        res[bot] = -1
        alive &= ~(top | bot)
    up = (res == 1).mean()
    dn = (res == -1).mean()
    return up, dn, 1 - up - dn, up / (up + dn) if up + dn > 0 else float("nan")


print("Part 1. Dealing-range race under zero drift (s1 = 0.625 ATR per bar)")
print("  W(ATR) pos   H    P(top)  P(bot)  P(neither)  P(top|decided)  minus pos   [MC P(top|decided), P(neither)]")
for W in (2.0, 4.0, 8.0):
    for pos in (0.25, 0.5, 0.75):
        for H in (20, 60):
            up, dn, nei, cond = race(pos, W, H)
            m = mc(pos, W, H)
            print("  %-6g %-5g %-4d %.3f   %.3f   %.3f       %.3f           %+.3f      [%.3f, %.3f]" % (
                W, pos, H, up, dn, nei, cond, cond - pos, m[3], m[2]))

print()
print("Part 2. Atlas 00 N2 example: up barrier 3 sigma, down barrier 9 sigma, H = 30 bars of unit sigma")
up, dn, nei, cond = race(9.0 / 12.0, 12.0, 30, s=1.0)
m = mc(9.0 / 12.0, 12.0, 30, s=1.0, n=40000)
print("  unbounded P(up first) = 0.750; analytic within 30: P(up)=%.3f P(down)=%.3f P(neither)=%.3f;"
      " P(up|decided)=%.3f (%+.1f pp); MC P(up|decided)=%.3f" % (up, dn, nei, cond, 100 * (cond - 0.75), m[3]))

print()
print("Part 3. Monitoring sensitivity of the Part 2 example (MC, 200,000 paths, seed 11)")
print("  sub-steps per bar   P(up|decided)   minus 0.75   P(neither)")
for sub in (1, 4, 40, 200):
    r = mc(9.0 / 12.0, 12.0, 30, s=1.0, n=200000, sub=sub, seed=11)
    print("  %-18d  %.4f          %+.4f      %.4f" % (sub, r[3], r[3] - 0.75, r[2]))
print("  sub = 1 checks the barrier only at bar ends; the analytic series is the continuous limit.")
