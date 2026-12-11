"""KB14 check S1: interval coverage and the design effect of overlapping outcomes.

Part 1  Exact coverage of the Wald and Wilson 95% intervals for a binomial proportion (iid outcomes), computed by
        summing the binomial pmf over every k whose interval contains p. Reproduces the atlas 11 §3.19 pair
        (n = 20, p = 0.97: Wald 0.456, Wilson 0.979) and reports the minimum coverage over p in [0.01, 0.99].
Part 2  Design effect deff = Var(mean of n overlapping outcomes) / (Var(one outcome)/n) when an H-bar outcome is
        issued at every bar of one driftless Gaussian path:
          sum   : C_{t+H} - C_t                (theory: deff -> H)
          sign  : 1{C_{t+H} > C_t}               (theory: 1 + 2*sum_{j<H} (2/pi)*asin(1 - j/H) ~ 1 + 2H(1 - 2/pi))
          touch : 1{max high over (t, t+H] > C_t + d}, d = 0.6745*sqrt(H) (continuous p = 0.5), highs from 8
                  Brownian sub-steps per bar (no closed form; E5 reports deff 4-28 on real 1h data)
        True deff = across-stream variance of the stream mean, divided by the iid variance / n.
        Estimated deff = the engine's block statistic (MATH §A8): V = G/(G-1)*sum_g (E_g - N_g*ebar)^2 with
        E_g the block residual sum, deff_hat = max(1, V / sum p(1-p)), blocks of W_blk = 2H and 4H origins.
        Pure synthetic model (unit-variance Gaussian increments): it isolates overlap from fat tails and clustering.

Run (from the repository root):
  python3 -I apex/APEX_KNOWLEDGE_BASE/14_STATISTICS/checks/dependence_and_intervals.py \
      > apex/APEX_KNOWLEDGE_BASE/14_STATISTICS/checks/dependence_and_intervals.out.txt
Seed 20261211; runtime about 3 seconds.
"""
import math

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

Z95 = 1.959964


def wald(k, n, z=Z95):
    p = k / n
    m = z * math.sqrt(p * (1 - p) / n)
    return p - m, p + m


def wilson(k, n, z=Z95):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - m, c + m


def binom_pmf(n, p):
    out = []
    for k in range(n + 1):
        lg = math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
        lg += (k * math.log(p) if k else 0.0) + ((n - k) * math.log1p(-p) if n - k else 0.0)
        out.append(math.exp(lg))
    return out


def exact_cov(n, p, f):
    pmf = binom_pmf(n, p)
    return sum(pmf[k] for k in range(n + 1) if f(k, n)[0] <= p <= f(k, n)[1])


def part1():
    print("PART 1  Exact coverage of nominal 95% intervals (iid binomial)")
    print(f"{'n':>5} {'p':>6} {'Wald':>7} {'Wilson':>7}")
    for n in (20, 50, 100, 200):
        for p in (0.5, 0.8, 0.9, 0.97):
            print(f"{n:>5} {p:>6.2f} {exact_cov(n, p, wald):>7.3f} {exact_cov(n, p, wilson):>7.3f}")
    print()
    print("Minimum coverage over p = 0.010, 0.011, ..., 0.990")
    grid = [i / 1000 for i in range(10, 991)]
    for n in (20, 50, 100, 200, 500):
        cw = [exact_cov(n, p, wald) for p in grid]
        cs = [exact_cov(n, p, wilson) for p in grid]
        iw, is_ = int(np.argmin(cw)), int(np.argmin(cs))
        print(f"  n {n:>4}: Wald min {cw[iw]:.3f} at p {grid[iw]:.3f}; Wilson min {cs[is_]:.3f} at p {grid[is_]:.3f}; "
              f"mean over grid Wald {np.mean(cw):.3f} Wilson {np.mean(cs):.3f}")
    print()


def block_deff(y, w):
    """Engine block statistic on one stream with a constant forecast p = mean(y)."""
    n = (len(y) // w) * w
    y = y[:n]
    ybar = y.mean()
    g = n // w
    eg = (y - ybar).reshape(g, w).sum(axis=1)
    v = g / (g - 1) * np.sum(eg ** 2)
    denom = n * ybar * (1 - ybar)
    return max(1.0, v / denom) if denom > 0 else float("nan")


def block_deff_cont(y, w):
    n = (len(y) // w) * w
    y = y[:n]
    g = n // w
    eg = (y - y.mean()).reshape(g, w).sum(axis=1)
    v = g / (g - 1) * np.sum(eg ** 2)
    return v / (n * y.var())


def part2():
    print("PART 2  Design effect of every-bar overlapping H-bar outcomes on one driftless Gaussian path")
    rng = np.random.default_rng(20261211)
    n_orig, n_streams, m_sub = 5000, 400, 8
    for H in (20, 60):
        d = 0.6745 * math.sqrt(H)
        means = {"sum": [], "sign": [], "touch": []}
        pooled = {"sum": [], "sign": [], "touch": []}
        est = {(o, w): [] for o in ("sum", "sign", "touch") for w in (2, 4)}
        for _ in range(n_streams):
            nb = n_orig + H
            sub = rng.standard_normal(nb * m_sub) / math.sqrt(m_sub)
            path = np.concatenate([[0.0], np.cumsum(sub)])
            close = path[m_sub::m_sub]                       # close of bars 0..nb-1
            hi = np.maximum.reduceat(path[1:], np.arange(0, nb * m_sub, m_sub))  # bar highs from sub-steps
            c0 = close[:n_orig]
            fwd = close[H:H + n_orig]
            mx = sliding_window_view(hi[1:], H)[:n_orig].max(axis=1)  # highs of bars t+1..t+H
            ys = {"sum": fwd - c0, "sign": (fwd > c0).astype(float), "touch": (mx > c0 + d).astype(float)}
            for o, y in ys.items():
                means[o].append(y.mean())
                pooled[o].append(y)
                for w in (2, 4):
                    f = block_deff_cont if o == "sum" else block_deff
                    est[(o, w)].append(f(y, w * H))
        theory_sign = 1 + 2 * sum((2 / math.pi) * math.asin(1 - j / H) * (1 - j / n_orig) for j in range(1, H))
        theory_sum = 1 + 2 * sum((1 - j / H) * (1 - j / n_orig) for j in range(1, H))
        print(f"H = {H}: {n_streams} streams x {n_orig} origins, {m_sub} sub-steps per bar, touch distance d = {d:.3f} sd")
        for o in ("sum", "sign", "touch"):
            allv = np.concatenate(pooled[o])
            var1 = allv.var() if o == "sum" else allv.mean() * (1 - allv.mean())
            true = np.var(means[o], ddof=1) / (var1 / n_orig)
            se = true * math.sqrt(2 / (n_streams - 1))
            th = {"sum": f"{theory_sum:.2f}", "sign": f"{theory_sign:.2f}", "touch": "none"}[o]
            e2, e4 = np.mean(est[(o, 2)]), np.mean(est[(o, 4)])
            extra = f" p = {allv.mean():.3f}" if o != "sum" else ""
            print(f"  {o:>5}: true deff {true:6.2f} (+-{se:4.2f} sampling sd), theory {th:>6}; block estimate mean "
                  f"W=2H {e2:6.2f} ({100 * (e2 / true - 1):+.0f}%), W=4H {e4:6.2f} ({100 * (e4 / true - 1):+.0f}%);"
                  f" n_eff = {n_orig / true:6.0f} of {n_orig}{extra}")
        print(f"  deff/H: sum {np.var(means['sum'], ddof=1) / (np.concatenate(pooled['sum']).var() / n_orig) / H:.3f}, "
              f"sign theory (1 + 2H(1 - 2/pi))/H = {(1 + 2 * H * (1 - 2 / math.pi)) / H:.3f}")
        print()


if __name__ == "__main__":
    part1()
    part2()
