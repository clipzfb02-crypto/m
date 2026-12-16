"""KB20 check F1: three mechanical properties of an empirical 10-90 cone, on synthetic data.

Part 1  Finite-sample coverage of the Hazen [q10, q90] interval built from n independent reference values, for a new
        independent value: Monte Carlo (Gaussian and Student-t(3)) against the uniform order-statistic expectation,
        which for the Hazen positions used here equals 0.8*n/(n+1) whenever both positions fall strictly inside.
Part 2  The same with the engine's geometry: overlapping H-bar origins. On one path, the reference set holds the z
        values of the W = c*k most recent origins whose outcome is already known, z_s = (C_{s+k} - C_s)/A_s; the
        cone is scored on the next unseen origin (evaluations k bars apart). c = W/k in {5, 10, 25, 33, 50};
        k in {20, 60}. Three increment processes: iid Gaussian (A = 1), iid Student-t(3) (A = 1), and a GARCH(1,1)
        with t(5) shocks (alpha 0.08, beta 0.90) normalised by A_s = Wilder RMA14 of abs(increment) (an ATR stand-in).
        No terciles (a U0-type cone).
Part 3  Deterministic error of the F-39 sqrt(k) interpolation between the F-37 anchors when the true quantile grows
        like k^alpha (alpha 0.39-0.77 is the range E17 B4 reports): maximum relative width error over the non-anchor
        k, and the implied coverage error for a Gaussian 10-90 band, 2*Phi(1.2816*(1+e)) - 1 - 0.80.
Part 4  Wilson 95% interval at n_eff = 25: the coverage estimates that are distinguishable from 0.80, and EX-29.
Part 5  The FQS coverage factor Q_cov (F-43) on one chart: the deviation at which it halves, its mean and the chance
        that it is <= 0.5, against the chance that the self-check's Wilson interval excludes 0.80, for true coverage
        0.80 / 0.75 / 0.72 / 0.70 at n_eff,cov = 25 / 50 / 100 (exact binomial; no random numbers).

Run (from the repository root):
  python3 -I apex/APEX_KNOWLEDGE_BASE/20_FORECASTING/checks/cone_coverage_mechanics.py \
      > apex/APEX_KNOWLEDGE_BASE/20_FORECASTING/checks/cone_coverage_mechanics.out.txt
Seed 20261211.
"""
import math

import numpy as np

Z90 = 1.2815515655446004


def Phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def hazen_pos(p, n):
    return p * n / 100 - 0.5


def uniform_expectation(n):
    """E[F(Q90)] - E[F(Q10)] for iid uniform order statistics, Hazen interpolation (F-38)."""
    def ef(p):
        k = hazen_pos(p, n)
        if k <= 0:
            return 1 / (n + 1)
        if k >= n - 1:
            return n / (n + 1)
        i, f = int(math.floor(k)), k - math.floor(k)
        return ((i + 1) * (1 - f) + (i + 2) * f) / (n + 1)
    return ef(90) - ef(10)


def part1(rng):
    print("PART 1  Coverage of a Hazen [q10, q90] from n iid reference values (new iid value), 200,000 reps")
    print(f"{'n':>5} {'uniform theory':>15} {'0.8n/(n+1)':>11} {'Gaussian MC':>12} {'t(3) MC':>9}")
    for n in (5, 10, 25, 33, 50, 100, 250, 1000):
        reps = 200_000 if n <= 100 else 40_000
        out = []
        for gen in ("g", "t"):
            x = rng.standard_normal((reps, n + 1)) if gen == "g" else rng.standard_t(3, (reps, n + 1))
            ref, new = x[:, :n], x[:, n]
            q10, q90 = np.quantile(ref, [0.1, 0.9], axis=1, method="hazen")
            out.append(np.mean((new >= q10) & (new <= q90)))
        print(f"{n:>5} {uniform_expectation(n):>15.4f} {0.8 * n / (n + 1):>11.4f} {out[0]:>12.4f} {out[1]:>9.4f}")
    print()


def rma(x, n=14):
    out = np.empty_like(x)
    out[:n] = np.nan
    out[n - 1] = x[:n].mean()
    a = 1 / n
    for i in range(n, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def increments(rng, kind, T):
    if kind == "gauss":
        return rng.standard_normal(T), None
    if kind == "t3":
        return rng.standard_t(3, T) / math.sqrt(3), None
    e = rng.standard_t(5, T) / math.sqrt(5 / 3)
    w, al, be = 0.02, 0.08, 0.90
    s2 = np.empty(T)
    r = np.empty(T)
    s2[0] = w / (1 - al - be)
    r[0] = math.sqrt(s2[0]) * e[0]
    for i in range(1, T):
        s2[i] = w + al * r[i - 1] ** 2 + be * s2[i - 1]
        r[i] = math.sqrt(s2[i]) * e[i]
    return r, rma(np.abs(r))


def part2(rng):
    print("PART 2  Overlapping origins on one path: coverage of the trailing U0 cone vs c = W/k")
    print("        (mean over evaluations; evaluations k bars apart; 'iid n=c' = 0.8c/(c+1))")
    n_eval = 40
    for k in (20, 60):
        for kind, nstream in (("gauss", 300), ("t3", 300), ("garch", 120)):
            row = []
            for c in (5, 10, 25, 33, 50):
                W = c * k
                cov = []
                for _ in range(nstream):
                    T = 300 + W + k + n_eval * k + k
                    r, A = increments(rng, kind, T)
                    C = np.concatenate([[0.0], np.cumsum(r)])[1:]
                    if A is None:
                        A = np.ones(T)
                    z = np.full(T, np.nan)
                    z[:T - k] = (C[k:] - C[:T - k]) / A[:T - k]
                    t0 = 300 + W + k
                    for j in range(n_eval):
                        t = t0 + j * k                      # decision bar; origins s <= t - k are resolved
                        ref = z[t - k - W + 1:t - k + 1]
                        q10, q90 = np.quantile(ref, [0.1, 0.9], method="hazen")
                        cov.append(q10 <= z[t] <= q90)
                row.append(np.mean(cov))
            se = math.sqrt(0.16 / (nstream * n_eval))
            print(f"  k {k:>3} {kind:>5}: " + "  ".join(f"c={c}: {v:.3f}" for c, v in zip((5, 10, 25, 33, 50), row))
                  + f"   (se ~{se:.3f} if evaluations were independent)")
        print("        iid n=c : " + "  ".join(f"c={c}: {0.8 * c / (c + 1):.3f}" for c in (5, 10, 25, 33, 50)))
    print()


def anchors(H):
    r = lambda x: int(math.floor(x + 0.5))
    return sorted(set([1, 3, r(H / 6), r(H / 3), r(H / 2), r(2 * H / 3), r(5 * H / 6), H]))


def part3():
    print("PART 3  sqrt(k) interpolation between anchors when the true quantile grows like k^alpha")
    for H in (20, 60, 120):
        K = anchors(H)
        print(f"  H {H}: anchors {K}")
        for alpha in (0.39, 0.5, 0.6, 0.7, 0.77):
            worst, kw, dcs = 0.0, None, []
            for ka, kb in zip(K[:-1], K[1:]):
                for k in range(ka + 1, kb):
                    q = lambda x: x ** alpha
                    qi = q(ka) + (q(kb) - q(ka)) * (math.sqrt(k) - math.sqrt(ka)) / (math.sqrt(kb) - math.sqrt(ka))
                    e = qi / q(k) - 1
                    dcs.append(2 * Phi(Z90 * (1 + e)) - 1 - 0.80)
                    if abs(e) > abs(worst):
                        worst, kw = e, k
            dcov = 2 * Phi(Z90 * (1 + worst)) - 1 - 0.80
            print(f"    alpha {alpha:.2f}: max relative width error {100 * worst:+.2f}% at k = {kw}; "
                  f"Gaussian coverage error there {100 * dcov:+.2f} pp; mean over the {len(dcs)} non-anchor k "
                  f"{100 * np.mean(dcs):+.2f} pp")
    ka, kb, k = 20, 30, 25
    q = lambda x: x ** 0.7
    qi = q(ka) + (q(kb) - q(ka)) * (math.sqrt(k) - math.sqrt(ka)) / (math.sqrt(kb) - math.sqrt(ka))
    print(f"  EX-14 check: k^0.7 between anchors 20 and 30 at k = 25: {100 * (qi / q(k) - 1):+.2f}%")
    print()


def wilson(p, n, z=1.959964):
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - m, c + m


def part4():
    print("PART 4  Wilson 95% interval at n_eff = 25")
    lo = max(p / 10000 for p in range(5000, 8000) if wilson(p / 10000, 25)[1] < 0.80)
    hi = min(p / 10000 for p in range(8000, 10000) if wilson(p / 10000, 25)[0] > 0.80)
    print(f"  0.80 is excluded when c_hat <= {lo:.4f} or c_hat >= {hi:.4f}")
    a, b = wilson(231 / 300, 25)
    print(f"  EX-29: c_hat 231/300 = {231 / 300:.3f} at n_eff 25 -> [{a:.3f}, {b:.3f}]")
    for n in (25, 50, 100, 400):
        a, b = wilson(0.80, n)
        print(f"  n_eff {n:>3}: Wilson half-range around 0.80 is [{a:.3f}, {b:.3f}]")
    print()


def binom_pmf(n, p):
    return [math.comb(n, x) * p ** x * (1 - p) ** (n - x) for x in range(n + 1)]


def part5():
    """F-43's coverage factor on one chart. Exact binomial with n = n_eff,cov independent horizons: an approximation,
    because the scored origins overlap and n_eff,cov = count*S/H only approximates their information."""
    print("PART 5  FQS coverage factor Q_cov = max(0, 1 - |c_s - 0.80|/0.10), c_s = (n*c_hat + 25*0.80)/(n + 25)")
    print("        (exact binomial on n = n_eff,cov independent horizons; an approximation for overlapping origins)")
    for n in (25, 50, 100):
        half = 0.05 * (n + 25) / n
        zero = 0.10 * (n + 25) / n
        print(f"  n_eff,cov {n:>3}: Q_cov = 0.5 at |c_hat - 0.80| = {half:.3f}; Q_cov = 0 at {zero:.3f}")
        for p in (0.80, 0.75, 0.72, 0.70):
            pmf = binom_pmf(n, p)
            qs = [max(0.0, 1 - abs((x + 25 * 0.80) / (n + 25) - 0.80) / 0.10) for x in range(n + 1)]
            mean_q = sum(w * q for w, q in zip(pmf, qs))
            p_half = sum(w for w, q in zip(pmf, qs) if q <= 0.5 + 1e-12)
            excl = sum(w for x, w in enumerate(pmf)
                       if wilson(x / n, n)[1] < 0.80 or wilson(x / n, n)[0] > 0.80)
            print(f"    true coverage {p:.2f}: mean Q_cov {mean_q:.3f}; P(Q_cov <= 0.5) {p_half:.3f}; "
                  f"P(Wilson interval excludes 0.80) {excl:.3f}")
    print()


if __name__ == "__main__":
    rng = np.random.default_rng(20261211)
    part1(rng)
    part2(rng)
    part3()
    part4()
    part5()
