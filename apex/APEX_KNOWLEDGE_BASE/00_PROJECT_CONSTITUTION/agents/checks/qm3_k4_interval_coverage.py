"""Agent-05 check QM3: exact coverage of the interval printed next to a K4 number (MATH F-53) against Wilson.

F-53 (ARCH §10.5): hw = max(0.05, 1.96 * sqrt(deff * p * (1 - p) / n_b)), printed as p +/- hw, where p is the displayed
(calibrated) value of the target's bucket and n_b its resolved count. The display exists only under the K4 gate, whose
clause (g) requires n_b / deff >= 150 (MATH B12.3). Atlas 13 §3.18 instead prints the gate's certified +/-5 and no
per-level interval; atlas 11 §3.19 and MATH F-66 use Wilson on the effective count (k/deff, n/deff).

This check computes, by exact binomial sums (no simulation), the coverage of three intervals for a true rate p0 when
k ~ Binomial(m, p0) with m = n_b / deff effective independent outcomes (the effective-count model of MATH §A8):
  F53    p_hat +/- max(0.05, 1.96 sqrt(p_hat (1 - p_hat) / m))      (F-53 with p = p_hat, the bucket's own rate)
  WALD   p_hat +/- 1.96 sqrt(p_hat (1 - p_hat) / m)                 (the same without the floor)
  WILSON the Wilson score interval on (k, m), z = 1.96
Also printed: the share of outcomes at which the 5 pp floor binds, and the floor's break-even p(1 - p) <= m * 0.05^2 / 1.96^2.
Limits: F-53's p is the OE50-shifted display, not the raw bucket rate; the effective-count model treats dependence as a
pure variance inflation. Both are stated in 05_QUANTITATIVE_MATHEMATICS.md §T9.

Run from the repository root (pure Python, standard library only; < 1 s):
  python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm3_k4_interval_coverage.py \
      > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm3_k4_interval_coverage.out.txt
"""
import math

Z = 1.96
FLOOR = 0.05


def log_binom_pmf(k, m, p):
    if p <= 0.0:
        return 0.0 if k == 0 else -math.inf
    if p >= 1.0:
        return 0.0 if k == m else -math.inf
    return (math.lgamma(m + 1) - math.lgamma(k + 1) - math.lgamma(m - k + 1)
            + k * math.log(p) + (m - k) * math.log1p(-p))


def f53(k, m):
    ph = k / m
    hw = max(FLOOR, Z * math.sqrt(ph * (1 - ph) / m))
    return ph - hw, ph + hw, hw == FLOOR


def wald(k, m):
    ph = k / m
    hw = Z * math.sqrt(ph * (1 - ph) / m)
    return ph - hw, ph + hw, False


def wilson(k, m):
    ph = k / m
    den = 1 + Z * Z / m
    c = (ph + Z * Z / (2 * m)) / den
    h = Z * math.sqrt(ph * (1 - ph) / m + Z * Z / (4 * m * m)) / den
    return c - h, c + h, False


def coverage(fn, m, p0):
    cov = 0.0
    floor_share = 0.0
    width = 0.0
    for k in range(m + 1):
        w = math.exp(log_binom_pmf(k, m, p0))
        if w == 0.0:
            continue
        lo, hi, fl = fn(k, m)
        if lo <= p0 <= hi:
            cov += w
        if fl:
            floor_share += w
        width += w * (hi - lo)
    return cov, floor_share, width


def self_test():
    # Wilson at k = 0 contains 0 and has the known upper bound z^2/(m + z^2); Wald at k = 0 has zero width.
    lo, hi, _ = wilson(0, 100)
    assert abs(lo) < 1e-12 and abs(hi - Z * Z / (100 + Z * Z)) < 1e-12
    lo, hi, _ = wald(0, 100)
    assert lo == 0.0 and hi == 0.0
    # pmf sums to 1
    s = sum(math.exp(log_binom_pmf(k, 150, 0.37)) for k in range(151))
    assert abs(s - 1.0) < 1e-12
    # F-53 floor binds exactly when p(1-p) <= m*0.05^2/1.96^2
    m = 300
    thr = m * FLOOR ** 2 / Z ** 2
    k_bind = next(k for k in range(m + 1) if (k / m) * (1 - k / m) > thr) - 1
    assert f53(k_bind, m)[2] and not f53(k_bind + 1, m)[2]
    print("Self-test: PASS (Wilson and Wald edge values, pmf normalisation, F-53 floor threshold)")


def main():
    self_test()
    print("Agent-05 check QM3 - exact coverage of the F-53 interval (Wald with a 5 pp floor) vs Wald and Wilson,")
    print("k ~ Binomial(m, p0), m = n_b/deff effective outcomes; nominal 95%")
    ms = [150, 300, 600, 1500]
    ps = [0.50, 0.70, 0.80, 0.90, 0.95, 0.97, 0.99]
    for m in ms:
        thr = m * FLOOR ** 2 / Z ** 2
        print(f"\n=== m = {m} (clause (g) minimum is 150); floor binds when p_hat(1 - p_hat) <= {thr:.4f}")
        print("   p0    F53 cover  floor share  mean width |  Wald cover  mean width |  Wilson cover  mean width")
        for p0 in ps:
            c1, fs, w1 = coverage(f53, m, p0)
            c2, _, w2 = coverage(wald, m, p0)
            c3, _, w3 = coverage(wilson, m, p0)
            print(f"  {p0:.2f}    {c1:.4f}     {fs:.3f}        {w1:.4f}    |  {c2:.4f}      {w2:.4f}    |  {c3:.4f}        {w3:.4f}")
    print("\nMinimum coverage over p0 in [0.50, 0.99] (grid step 0.01):")
    grid = [0.50 + 0.01 * i for i in range(50)]
    for m in ms:
        mins = []
        for fn in (f53, wald, wilson):
            vals = [(coverage(fn, m, p0)[0], p0) for p0 in grid]
            mins.append(min(vals))
        print(f"  m {m:5d}: F53 {mins[0][0]:.4f} at p0 {mins[0][1]:.2f} | Wald {mins[1][0]:.4f} at p0 {mins[1][1]:.2f}"
              f" | Wilson {mins[2][0]:.4f} at p0 {mins[2][1]:.2f}")


if __name__ == "__main__":
    main()
