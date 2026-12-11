"""KB15 check P1: the probability identities the engine relies on, recomputed independently.

Part 1  Driftless touch prior p0(d, H) = 2*Phi(-d/(sigma1*sqrt(H))), sigma1 = 0.625 ATR (MATH F-28): table and the
        distance at which p0 = 0.5 (0.42156*sqrt(H)).
Part 2  Reflection identity P(max over (0, H] >= d) = 2*P(X_H > d) by Monte Carlo on a Brownian path observed with m
        sub-steps per bar, m in {1, 4, 16, 64}. m = 1 is "touch judged by closes"; large m approaches bar highs.
        Compared with the Broadie-Glasserman-Kou continuity correction: the barrier shifted by 0.5826*sigma_step.
Part 3  Zero-drift two-barrier race (MATH F-34 series): EX-06 values, the H -> infinity limit b/(a+b), and a Monte
        Carlo with 64 sub-steps per bar.
Part 4  "Direction is not profitability" (MATH §A3, spec §8.4): gross R of a target-a / stop-b position with a time
        exit at H under zero drift, by Monte Carlo, with the path order and with the O7 same-bar rule (stop first).
Part 5  OE50 identity (MATH F-50, EX-18): Beta-Binomial posterior mean minus prior mean = (K - E)/(m + n).
Part 6  K3 -> K4 gate clause (c) |S|/n + u(V)/n <= 0.05 with the normal-mixture boundary u(v) (rho = 10, alpha = 0.05):
        u values (EX-19), the n needed at deff 1/5/8 with p(1-p) = 0.21 when S = 0, when the true CITL is 2 pp, and the
        n at which a perfectly calibrated display passes with probability 1/2 (S ~ N(0, V)).
Part 7  ECE of a perfectly calibrated iid forecast (10 equal-width bins) by Monte Carlo, against the F-54 floor
        formula sum_k (n_k/n)*sqrt(2/pi)*sqrt(p_k(1-p_k)/n_k).
All parts are synthetic or analytic; no market data.

Run (from the repository root):
  python3 -I apex/APEX_KNOWLEDGE_BASE/15_PROBABILITY/checks/probability_identities.py \
      > apex/APEX_KNOWLEDGE_BASE/15_PROBABILITY/checks/probability_identities.out.txt
Seed 20261211.
"""
import math

import numpy as np

S1 = 0.625
BGK = 0.5826


def Phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def p0(d, H):
    return 2 * Phi(-d / (S1 * math.sqrt(H)))


def race(a, b, H, s=S1, nterms=4000):
    """P(+a reached before -b and within H), F-34 series."""
    L = a + b
    tot = b / L
    for n in range(1, nterms + 1):
        tot -= 2 * (-1) ** (n + 1) / (n * math.pi) * math.sin(n * math.pi * b / L) * math.exp(
            -n * n * math.pi ** 2 * s * s * H / (2 * L * L))
    return min(max(tot, 0.0), b / L)


def u(v, rho=10.0, alpha=0.05):
    return math.sqrt((v + rho) * math.log((v + rho) / (rho * alpha ** 2)))


def part1():
    print("PART 1  Driftless touch prior p0(d, H), sigma1 = 0.625 ATR")
    print(f"{'H':>4} " + " ".join(f"{'d=' + str(d):>8}" for d in (0.5, 1, 2, 4)) + "   p0 = 0.5 at")
    for H in (20, 60, 120):
        print(f"{H:>4} " + " ".join(f"{p0(d, H):8.3f}" for d in (0.5, 1, 2, 4)) +
              f"   {0.6744897501960817 * S1 * math.sqrt(H):.3f}")
    print(f"  Phi^-1(0.75)*sigma1 = {0.6744897501960817 * S1:.5f}")
    print()


def sim_paths(rng, npath, H, m, s=S1):
    steps = rng.standard_normal((npath, H * m)) * (s / math.sqrt(m))
    return np.cumsum(steps, axis=1)


def part2(rng):
    print("PART 2  Reflection identity and discrete observation (Monte Carlo, 200,000 paths per cell, H = 20)")
    H, npath = 20, 200_000
    print(f"{'d':>4} {'m':>3} {'P(max>=d)':>10} {'2P(X_H>d)':>10} {'ratio':>6} {'p0 cont.':>9} {'BGK-shift':>10}")
    for d in (0.5, 1.0, 2.0, 4.0):
        for m in (1, 4, 16, 64):
            hits, ends = 0, 0
            for _ in range(npath // 20_000):
                pth = sim_paths(rng, 20_000, H, m)
                hits += int((pth.max(axis=1) >= d).sum())
                ends += int((pth[:, -1] > d).sum())
            ph, pe = hits / npath, ends / npath
            shift = BGK * S1 / math.sqrt(m)
            print(f"{d:>4} {m:>3} {ph:>10.4f} {2 * pe:>10.4f} {ph / pe if pe else float('nan'):>6.3f} "
                  f"{p0(d, H):>9.4f} {p0(d + shift, H):>10.4f}")
    print("  (m = sub-steps per bar observed; ratio = P(max>=d)/P(X_H>d); BGK-shift = p0 at d + 0.5826*sigma1/sqrt(m))")
    print()


def part3(rng):
    print("PART 3  Zero-drift two-barrier race (F-34)")
    for a, b, H in ((1, 2, 20), (1.8, 2.1, 60), (3.23, 5.03, 60), (1, 1, 5), (2, 1, 20)):
        up, dn = race(a, b, H), race(b, a, H)
        print(f"  a {a:>4} b {b:>4} H {H:>3}: up-first {up:.4f}, down-first {dn:.4f}, neither {1 - up - dn:.4f}; "
              f"P(up | decided) {up / (up + dn):.4f}; limit b/(a+b) {b / (a + b):.4f}")
    a, b, H, m, npath = 1, 2, 20, 64, 100_000
    upc = dnc = 0
    for _ in range(npath // 10_000):
        pth = sim_paths(rng, 10_000, H, m)
        hu = np.where((pth >= a).any(axis=1), (pth >= a).argmax(axis=1), 10 ** 9)
        hd = np.where((pth <= -b).any(axis=1), (pth <= -b).argmax(axis=1), 10 ** 9)
        upc += int(((hu < hd) & (hu < 10 ** 9)).sum())
        dnc += int(((hd < hu) & (hd < 10 ** 9)).sum())
    print(f"  Monte Carlo (1, 2, 20), {m} sub-steps per bar, {npath} paths: up {upc / npath:.4f}, down {dnc / npath:.4f}, "
          f"neither {1 - (upc + dnc) / npath:.4f}")
    sh = BGK * S1 / math.sqrt(m)
    print(f"  series with both barriers shifted by 0.5826*sigma_step ({sh:.4f}): up {race(a + sh, b + sh, H):.4f}, "
          f"down {race(b + sh, a + sh, H):.4f}")
    print()


def part4(rng):
    print("PART 4  Gross R of a target-a / stop-b position under zero drift, time exit at H = 20 (64 sub-steps per bar)")
    print("  R_fill: exits credited at the price where the observed path crossed (optional stopping -> exactly 0)")
    print("  R_bar : exits credited at the barrier itself; with discrete observation the crossing overshoots, so the")
    print("          expected bias is about 0.5826*sigma_step*(P(stop first) - P(target first))/b")
    print("  O7    : R_bar with the same-bar rule (target and stop inside one bar -> stop first)")
    H, m, npath = 20, 64, 100_000
    beta = BGK * S1 / math.sqrt(m)
    big = 10 ** 9
    for a, b in ((1.0, 1.0), (2.0, 1.0), (1.0, 2.0), (3.0, 1.5), (4.0, 1.0)):
        rf, rb, ro, nu, nd = [], [], [], 0, 0
        for _ in range(npath // 10_000):
            pth = sim_paths(rng, 10_000, H, m)
            hu = np.where((pth >= a).any(axis=1), (pth >= a).argmax(axis=1), big)
            hd = np.where((pth <= -b).any(axis=1), (pth <= -b).argmax(axis=1), big)
            end = pth[:, -1]
            first = np.minimum(hu, hd)
            xt = np.where(first < big, pth[np.arange(len(pth)), np.minimum(first, H * m - 1)], end)
            rf.append(xt / b)
            rb.append(np.where(hu < hd, a / b, np.where(hd < hu, -1.0, end / b)))
            bu, bd = np.where(hu < big, hu // m, big), np.where(hd < big, hd // m, big)
            r2 = np.where(bd <= bu, np.where(bd < big, -1.0, end / b), a / b)
            ro.append(np.where((bu == big) & (bd == big), end / b, r2))
            nu += int((hu < hd).sum())
            nd += int((hd < hu).sum())
        rf, rb, ro = np.concatenate(rf), np.concatenate(rb), np.concatenate(ro)
        pu, pd = nu / npath, nd / npath
        se = rb.std() / math.sqrt(npath)
        print(f"  a {a} b {b}: R_fill {rf.mean():+.4f}; R_bar {rb.mean():+.4f} (se {se:.4f}, predicted bias "
              f"{beta * (pd - pu) / b:+.4f}); O7 {ro.mean():+.4f}; target first {pu:.4f}, stop first {pd:.4f}, "
              f"time exit {1 - pu - pd:.4f}")
    print()


def part5():
    print("PART 5  OE50 identity (EX-18): n 200, K 130, E 120, m 50")
    n, K, E, m = 200, 130, 120, 50
    pbar = E / n
    post = (K + m * pbar) / (n + m)
    print(f"  posterior mean - prior mean = {post - pbar:.4f}; (K - E)/(m + n) = {(K - E) / (m + n):.4f}")
    print()


def solve_n(f, lo=10, hi=10 ** 7):
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if f(mid):
            hi = mid
        else:
            lo = mid
    return hi


def part6():
    print("PART 6  Gate clause (c): |S|/n + u(V)/n <= 0.05, V = deff*n*0.21")
    print("  u(v): " + ", ".join(f"u({v:,}) = {u(v):.2f}" for v in (10, 100, 1000, 10000)))
    for deff in (1, 5, 8):
        n0 = solve_n(lambda n: u(deff * n * 0.21) / n <= 0.05)
        n2 = solve_n(lambda n: 0.02 + u(deff * n * 0.21) / n <= 0.05)
        nh = solve_n(lambda n: (0.05 * n - u(deff * n * 0.21)) / math.sqrt(deff * n * 0.21) >= 0.6744897501960817)
        print(f"  deff {deff}: S = 0 needs n >= {n0:,}; true CITL 2 pp needs n >= {n2:,}; "
              f"P(pass) = 1/2 for a calibrated display at n = {nh:,}")
    print()


def part7(rng):
    print("PART 7  ECE of a perfectly calibrated iid forecast, p ~ U(0.05, 0.95), 10 equal-width bins, 2,000 reps")
    for n in (500, 1000, 2000, 4000):
        eces, floors = [], []
        for _ in range(2000):
            p = rng.uniform(0.05, 0.95, n)
            y = rng.random(n) < p
            b = np.minimum((p * 10).astype(int), 9)
            ece = fl = 0.0
            for k in range(10):
                sel = b == k
                nk = int(sel.sum())
                if nk:
                    pk = p[sel].mean()
                    ece += nk / n * abs(y[sel].mean() - pk)
                    fl += nk / n * math.sqrt(2 / math.pi) * math.sqrt(pk * (1 - pk) / nk)
            eces.append(ece)
            floors.append(fl)
        print(f"  n {n:>5}: median ECE {100 * np.median(eces):.2f} pp (p90 {100 * np.quantile(eces, 0.9):.2f}); "
              f"F-54 floor formula {100 * np.mean(floors):.2f} pp")
    print()


if __name__ == "__main__":
    rng = np.random.default_rng(20261211)
    part1()
    part2(rng)
    part3(rng)
    part4(rng)
    part5()
    part6()
    part7(rng)
