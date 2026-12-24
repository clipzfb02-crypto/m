"""RT_math second pass (2026-12-04): reproducible checks behind the second-pass edits.

Run:  $SP/apexvenv/bin/python -I apex/APEX_TESTS/math/rt_math2_checks.py > apex/APEX_TESTS/math/rt_math2_checks.out.txt
Fixed seeds; numpy and scipy only. Every number quoted as "RT_math pass 2" in the Phase 4 documents comes from here.
The simulations are reduced models (zero drift, Brownian paths, iid residuals), not evidence about markets.
"""
import math

import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm

S1 = 0.625  # per-bar sd in ATR (E4 R4)


def p0(d, H):
    return 2.0 * norm.cdf(-d / (S1 * math.sqrt(H)))


def Pi(a, b, H):
    """Zero-drift two-barrier race: P(+a before -b and within H), MATH F-34 (series, continuous monitoring)."""
    if a <= 0:
        return 1.0
    if b <= 0:
        return 0.0
    L = a + b
    x = L / (math.pi * S1) * math.sqrt(80.0 / H)
    nT = 400 if x >= 400 else max(12, math.ceil(x))
    s = b / L
    for n in range(1, nT + 1):
        s -= 2 * (-1) ** (n + 1) / (n * math.pi) * math.sin(n * math.pi * b / L) * math.exp(
            -n * n * math.pi ** 2 * S1 ** 2 * H / (2 * L * L))
    return min(max(s, 0.0), b / L)


def wilson(p, n, z=1.96):
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - m, c + m


def u(v, rho=10.0, a=0.05):
    return math.sqrt((v + rho) * math.log((v + rho) / (rho * a * a)))


print("[R2-1] First-touch race: joint triple vs conditional P-up (ARCH §8.5 display)")
for (a, b, H) in [(3.226, 5.034, 60), (1.8, 2.9, 60), (1.8, 2.1, 60), (1.0, 2.0, 20)]:
    up, dn = Pi(a, b, H), Pi(b, a, H)
    N = 1 - up - dn
    print(f"  a={a}, b={b}, H={H}: up first {up:.4f}, down first {dn:.4f}, neither {N:.4f}; "
          f"conditional P-up = {up / (up + dn):.4f}; 1 - P-up - neither = {1 - up / (up + dn) - N:.4f} (not the down-first share)")

print("\n[R2-2] Zero-drift expected gross R under O7-type fills with a symmetric gap (break term is one-sided, not a drag)")
rng = np.random.default_rng(20261204)
n, H, sub, a, b, kgap, gapsd = 200000, 60, 10, 2.0, 2.0, 6, 1.5
x = np.zeros(n)
alive = np.ones(n, bool)
exitp = np.full(n, np.nan)
excess = np.zeros(n)
for k in range(1, H + 1):
    if k == kgap:  # session break: the open gaps by N(0, gapsd^2) ATR; fills at the open beyond either barrier
        x = np.where(alive, x + rng.normal(0, gapsd, n), x)
        hs, ht = alive & (x <= -b), alive & (x >= a)
        excess[hs] = -b - x[hs]
        exitp[hs] = x[hs]
        exitp[ht] = x[ht]
        alive &= ~(hs | ht)
    for _ in range(sub):
        x = np.where(alive, x + rng.normal(0, S1 * math.sqrt(1.0 / sub), n), x)
        hs, ht = alive & (x <= -b), alive & (x >= a)
        exitp[hs] = -b
        exitp[ht] = a
        alive &= ~(hs | ht)
exitp[alive] = x[alive]
g = exitp / b
print(f"  a = b = 2 ATR, gap sd {gapsd} ATR at bar {kgap}, H = {H}, {n} paths: E[gross R] = {g.mean():+.4f} ± {g.std() / math.sqrt(n):.4f}; "
      f"one-sided expected excess loss beyond the stop = {excess.mean() / b:.4f} R")
print("  => under zero drift the expected net R is -c/S = -CRR; the survival-weighted break term N(k)*g is a loss-tail quantity")

print("\n[R2-3] Per-cell K4 sample sizes (p(1-p) = 0.21; clause (c)/(e) equivalence; ~7 records per issue bar, S_p = 5, H = 60)")
pq = 0.21


def nreq(deff, bias=0.0):
    return brentq(lambda m: abs(bias) + u(deff * pq * m) / m - 0.05, 10, 1e8)


for d in (1, 2, 5, 8):
    print(f"  deff {d}: n per cell {nreq(d):,.0f} (S = 0), {nreq(d, 0.02):,.0f} (true CITL 2 pp)")
for label, wbars in (("5,000-bar chart (window = 5,000 - 573)", 5000 - 573), ("W_cal 10,000", 10000), ("W_cal 20,000", 20000)):
    m = wbars / 5 * 7 / 3
    d0 = brentq(lambda d: u(d * pq * m) / m - 0.05, 0.01, 100)
    f2 = lambda d: 0.02 + u(d * pq * m) / m - 0.05
    d2 = brentq(f2, 0.01, 100) if f2(0.01) < 0 else float("nan")
    print(f"  {label}: {m:,.0f} records per tercile -> max deff {d0:.2f} (S = 0), {d2:.2f} (CITL 2 pp)")
print(f"  bars for CITL 2 pp at deff 1, per tercile: {3 * nreq(1, 0.02) / 7 * 5 + 573:,.0f}")

print("\n[R2-4] Minimum detectable effect including the 0.02 R materiality margin")
VD = 0.00131
lo, hi = -0.246, 0.289
h = (hi - lo) / 2
print(f"  EX-28 paired: h = {h:.4f}, sqrt(V) = {math.sqrt(VD):.4f}: MDE without margin {h + 0.8416 * math.sqrt(VD):.3f}, "
      f"with margin {0.02 + h + 0.8416 * math.sqrt(VD):.3f} R")
for nm in (300, 1000, 3000):
    se = math.sqrt(2.0 / nm)
    print(f"  P6-M1 fixed sample, n_P = n_M = {nm}, sigma_R = 1: MDE = 0.02 + 2.80*se = {0.02 + 2.8016 * se:.3f} R (2.80*se alone {2.8016 * se:.3f})")

print("\n[R2-5] Mock-up intervals (Wilson 95%, iid; anytime CS with per-trade variance 0.81 R^2)")
for k, m in ((11, 26), (12, 31), (6, 14)):
    lo_, hi_ = wilson(k / m, m)
    print(f"  {k}/{m}: [{lo_:.3f}, {hi_:.3f}]")
for m in (26, 31):
    print(f"  CS half-width at n {m}: {u(m * 0.81) / m:.3f} R")
print(f"  coverage 0.77 at n_eff 25: {wilson(0.77, 25)}")

print("\n[R2-6] Cone NONE text: bars until a band appears (U0) vs the per-tercile formula")
H, pooled, terc = 60, 500, 170
print(f"  H = {H}, pooled k=H ring {pooled}, current tercile {terc}: U0 appears after {10 * H - pooled} bars; "
      f"3*(10H - tercile) = {3 * (10 * H - terc)} bars is the estimate for the current tercile's PROVISIONAL status")

print("\n[R2-7] Constants")
print(f"  p0 = 0.95 at d = {-norm.ppf(0.475) * S1 * math.sqrt(60):.4f} ATR (H = 60)")


def N(k, a, b):
    return 1 - Pi(a, b, k) - Pi(b, a, k)


print(f"  survival N(24; 2, 2) = {N(24, 2, 2):.5f}; N(6; 2, 2) = {N(6, 2, 2):.5f}; N(15; 1.8, 2.1) = {N(15, 1.8, 2.1):.5f}")
print(f"  ARCH §9.2 NORMAL history at H = 20: 75*20 + 500 + 20 = {75 * 20 + 520}")

print("\n[R2-8] Sliding-window vs cumulative normal-mixture CS under H0 (iid residuals, variance 0.21, window 14,000 records, look every 280)")
rng = np.random.default_rng(7)
W, blk, sig2 = 14000, 280, 0.21


def uv(v, rho=10.0, a=0.05):
    return np.sqrt((v + rho) * np.log((v + rho) / (rho * a * a)))


for L in (14000, 28000, 56000):
    tot = 2000
    ec = es = 0
    for _ in range(tot // 200):
        xs = rng.normal(0, math.sqrt(sig2), (200, L))
        cs = np.cumsum(xs, axis=1)
        idx = np.arange(blk - 1, L, blk)
        ec += (np.abs(cs[:, idx]) >= uv(sig2 * (idx + 1))).any(axis=1).sum()
        lo_i = np.maximum(idx + 1 - W, 0)
        cs0 = np.concatenate([np.zeros((200, 1)), cs], axis=1)
        ssl = cs0[:, idx + 1] - cs0[:, lo_i]
        es += (np.abs(ssl) >= uv(sig2 * (idx + 1 - lo_i))).any(axis=1).sum()
    print(f"  {L:,} records ({L // W} windows): P(ever cross) cumulative {ec / tot:.4f}, sliding window {es / tot:.4f} (2,000 streams)")

print("\n[R2-9] Placebo null bias from cost selection (identity; illustrative numbers)")
print("  zero drift: E[net R] = -CRR per record, so E[marker - placebo] = E_P[CRR] - E_M[CRR]")
print(f"  e.g. placebo mean CRR 0.045, marker mean CRR 0.030 (markers need CRR' < 0.05): bias +{0.045 - 0.030:.3f} R toward BEATS, "
      "against the 0.02 R materiality margin")

print("\n[R2-10] Placebo vs marker under zero drift when only markers pass the cost check (reduced model)")
rng = np.random.default_rng(20261205)
nrec, H10, sub10 = 40000, 60, 4
A = np.exp(rng.normal(0.0, 0.35, nrec))            # ATR at entry (relative units); varies across time
c = 0.10                                            # round-trip cost in the same units
b10 = 1.9 * np.ones(nrec)
a10 = 1.8 * np.ones(nrec)
crr = c / (b10 * A)


def gross_R(a, b, n, rng):
    x = np.zeros(n)
    out = np.full(n, np.nan)
    alive = np.ones(n, bool)
    for _ in range(H10 * sub10):
        x = np.where(alive, x + rng.normal(0, S1 * math.sqrt(1.0 / sub10), n), x)
        ht, hs = alive & (x >= a), alive & (x <= -b)
        out[ht] = a[ht]
        out[hs] = -b[hs]
        alive &= ~(ht | hs)
    out[alive] = x[alive]
    return out / b


g = gross_R(a10, b10, nrec, rng)
net = g - crr
mk = crr < 0.05                                     # markers: cost OK; placebo: every record (data check only)
d_net = net[mk].mean() - net.mean()
d_gross = g[mk].mean() - g.mean()
se = math.sqrt(net[mk].var() / mk.sum() + net.var() / nrec)
print(f"  {nrec} records, {mk.mean():.2f} pass CRR < 0.05; mean CRR placebo {crr.mean():.4f}, markers {crr[mk].mean():.4f}")
print(f"  marker - placebo: net {d_net:+.4f} R (se ~{se:.4f}), gross {d_gross:+.4f} R; identity predicts net {crr.mean() - crr[mk].mean():+.4f}")
mkP = crr < 0.05
print(f"  placebo gated by the same cost check: E[CRR] identical by construction, net difference = gross difference")

print("\n[R2-11] Minimum detectable harm of the KILL rule (fixed-sample, 80% power, margin 0.02 R, sigma_R = 1, n_P = n_M)")
for nm in (40, 100, 300, 1000, 3000):
    se = math.sqrt(2.0 / nm)
    print(f"  n_M = {nm:5d}: half-width {1.96 * se:.3f} R; KILL needs Delta-hat < {-0.02 - 1.96 * se:.3f}; MDE = 0.02 + 2.80 se = {0.02 + 2.8016 * se:.3f} R")
print(f"  n for MDE 0.10 R: {2 * (2.8016 / 0.08) ** 2:,.0f} per ledger; for 0.05 R: {2 * (2.8016 / 0.03) ** 2:,.0f}")

print("\n[R2-12] Coverage self-check detection limits (Wilson 95%, nominal 0.80)")
for ne in (25, 50):
    lo_c = brentq(lambda p: wilson(p, ne)[1] - 0.80, 0.3, 0.8)
    hi_c = brentq(lambda p: wilson(p, ne)[0] - 0.80, 0.8, 0.9999)
    print(f"  n_eff {ne}: excludes 0.80 iff c-hat <= {lo_c:.3f} or >= {hi_c:.3f}")

print("\n[R2-13] Cone history table (76 H + 500 for NORMAL, 31 H + 500 for PROVISIONAL)")
for H_ in (20, 40, 60, 80, 100, 120):
    print(f"  H = {H_:3d}: NORMAL {76 * H_ + 500:,}  PROVISIONAL {31 * H_ + 500:,}")

print("\n[R2-14] K4 per-tercile availability by plan at H = 60 (7 records per issue bar, S_p = 5, warm-up + H = 573)")
for label, bars in (("Basic 5,000", 5000), ("10,000 (W_cal 10,000)", 10000), ("20,000 with W_cal 10,000", 10573), ("20,000 with W_cal 20,000", 20573)):
    m = (bars - 573) / 5 * 7 / 3
    d0 = brentq(lambda d: u(d * pq * m) / m - 0.05, 0.01, 100)
    f2 = lambda d: 0.02 + u(d * pq * m) / m - 0.05
    d2 = brentq(f2, 0.01, 100) if f2(0.01) < 0 else float("nan")
    print(f"  {label}: {m:,.0f} records per tercile -> max deff {d0:.2f} (S = 0), {d2:.2f} (true CITL 2 pp)")
