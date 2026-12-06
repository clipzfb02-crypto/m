#!/usr/bin/env python3
"""APEX ∞ mathematics: reference formulas and every worked example of apex/APEX_MATHEMATICS.md.

Run (from the repository root, with the project venv; numpy is needed only for the seeded Monte Carlo checks):
    $SP/apexvenv/bin/python -I apex/APEX_TESTS/math/apex_math_reference.py > apex/APEX_TESTS/math/apex_math_examples.out.txt

Every formula below is the Python twin of a formula in APEX_MATHEMATICS.md (section ids in the comments).
The formulas use the `math` module only, so Phase 5 can compare Pine debug plots against them (BUILD_PLAN S10, S11, S16).
Nothing here is fitted to data: coefficients are quoted from the evidence (E3 B.7, E4 §6.3, E6 D.1, E12 C3, E11 §9.2).
Outputs are tagged [EX-nn]; the document cites those tags.

Rulings 2026-12-06 (ARCH §20.2): R-40 B_max = ceil(W_cal/W_blk) + 3 with W_blk >= ceil(W_cal/250) (MATH F-48);
W_blk and B_max take the W_cal input (w_cal), and floor=False, slack=2 keeps the pre-R-40 print for MATH AI-3.
R-37 the fallback constant is 0.42156 = Phi^-1(0.75) * 0.625 everywhere (EX-11 used the rounded 0.4216).
"""
import math

SIGMA1 = 0.625          # per-bar sd in ATR14 units (E4 R4: sigma_bar = ATR/1.6)
H_GRID = [20, 40, 60, 80, 100, 120]
H_CUSTOM = [5, 10]


def hdr(tag, title):
    print()
    print(f"[{tag}] {title}")


# ---------------------------------------------------------------------------------------------- §M0 normal distribution
def erfc_nr(x):
    """v2 f_erfc (Numerical Recipes erfcc), fractional error < 1.2e-7."""
    z = abs(x)
    t = 1.0 / (1.0 + 0.5 * z)
    r = t * math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (
        -0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))))
    return r if x >= 0 else 2.0 - r


def Phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def Phi_nr(x):
    return 0.5 * erfc_nr(-x / math.sqrt(2.0))


def Phi_inv(p):
    lo, hi = -12.0, 12.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if Phi(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def logit(p):
    return math.log(p / (1.0 - p))


def sigm(z):
    return 1.0 / (1.0 + math.exp(-z))


# ---------------------------------------------------------------------------------------------- §M17 priors
def p0(d, H, s=SIGMA1):
    """Zero-drift reflection prior 2·Φ(−d/(σ1·√H)), d in ATR14 (E4 §6.3). Uncapped."""
    if d <= 0:
        return 1.0
    return 2.0 * Phi(-d / (s * math.sqrt(H)))


RESEARCH = dict(b0=1.548, b1=-1.053, b2=-0.174, b3=-0.573)   # E3 B.7 5m-like, side term 0 (C-03)
ONEH = dict(b0=1.494, b1=-1.019, b2=-0.259, b3=-1.341)       # E3 B.7 1h-like (not used at launch, A-9)


def eta_curve(d, lvr, c=RESEARCH):
    dt = min(max(d, 0.25), 6.0)
    x = math.log(dt)
    return c['b0'] + c['b1'] * x + c['b2'] * x * x + c['b3'] * lvr


def p_curve(d, lvr, c=RESEARCH):
    return sigm(eta_curve(d, lvr, c))


def crossing(f, lo=0.25, hi=6.0, target=0.5):
    """d where a decreasing function f(d) crosses target (bisection)."""
    if f(lo) < target:
        return lo
    if f(hi) > target:
        return float('inf')
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) >= target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def d_app(H):
    return 0.33 * H ** 0.57


# ---------------------------------------------------------------------------------------------- §M17 race / §M22 survival
def race_H(a, b, H, s=SIGMA1):
    """Π(a,b;H) = P(+a reached before −b and within H), zero drift (v2 f_raceH with μ = 0, same term count rule)."""
    if a <= 0:
        return 1.0
    if b <= 0:
        return 0.0
    if H <= 0:
        return 0.0
    L = a + b
    pinf = b / L
    nX = L / (math.pi * s) * math.sqrt(80.0 / H)
    nT = 400 if nX >= 400.0 else max(12, int(math.ceil(nX)))
    tail = 0.0
    for n in range(1, nT + 1):
        lam = 0.5 * (n * math.pi * s / L) ** 2
        c = 2.0 / (n * math.pi) * (1.0 if n % 2 == 1 else -1.0) * math.sin(n * math.pi * b / L)
        tail += c * math.exp(-lam * H)
    return min(max(pinf - tail, 0.0), pinf)


def survival(a, b, k, s=SIGMA1):
    """N(k) = 1 − Π(a,b;k) − Π(b,a;k): neither barrier reached by k (zero drift)."""
    if k <= 0:
        return 1.0
    return max(0.0, 1.0 - race_H(a, b, k, s) - race_H(b, a, k, s))


def survival_direct(a, b, k, s=SIGMA1, nT=400):
    L = a + b
    tot = 0.0
    for n in range(1, nT + 1, 2):
        lam = 0.5 * (n * math.pi * s / L) ** 2
        tot += 4.0 / (n * math.pi) * math.sin(n * math.pi * b / L) * math.exp(-lam * k)
    return tot


def eta50(d, grid=(5, 10, 20, 40, 60, 80, 100, 120)):
    for h in grid:
        if p0(d, h) >= 0.5:
            return h
    return None


# ---------------------------------------------------------------------------------------------- §M20 quantiles
def hazen(sorted_vals, p):
    """Hazen-position quantile, p in [0, 100] (E14 P2 `quant`; Hyndman-Fan type 5)."""
    n = len(sorted_vals)
    if n == 0:
        return float('nan')
    k = p * n / 100.0 - 0.5
    if k <= 0:
        return sorted_vals[0]
    if k >= n - 1:
        return sorted_vals[-1]
    i = math.floor(k)
    f = k - i
    return sorted_vals[i] if f == 0 else sorted_vals[i] * (1 - f) + sorted_vals[i + 1] * f


def kth_abs(sorted_z, k):
    """k-th smallest (0-based) of |z| from an ascending z array, by merging the two monotone halves (reference, O(n))."""
    neg = [-v for v in reversed([v for v in sorted_z if v < 0])]
    pos = [v for v in sorted_z if v >= 0]
    i = j = 0
    cur = None
    for _ in range(k + 1):
        if j >= len(pos) or (i < len(neg) and neg[i] <= pos[j]):
            cur = neg[i]
            i += 1
        else:
            cur = pos[j]
            j += 1
    return cur


def median_abs_hazen(sorted_z):
    n = len(sorted_z)
    k = 50.0 * n / 100.0 - 0.5
    i = math.floor(k)
    f = k - i
    lo = kth_abs(sorted_z, i)
    return lo if f == 0 else lo * (1 - f) + kth_abs(sorted_z, i + 1) * f


def rnd(x):
    """Pine math.round: nearest integer, ties up."""
    return int(math.floor(x + 0.5))


def anchors(H):
    return sorted(set([1, 3, rnd(H / 6), rnd(H / 3), rnd(H / 2), rnd(2 * H / 3), rnd(5 * H / 6), H]) - {0})


def sqrtk_interp(k, ka, kb, qa, qb):
    return qa + (qb - qa) * (math.sqrt(k) - math.sqrt(ka)) / (math.sqrt(kb) - math.sqrt(ka))


# ---------------------------------------------------------------------------------------------- §M21 calibration
def u_cs(v, rho=10.0, alpha=0.05):
    """Normal-mixture confidence-sequence radius (Howard et al. 2021 eq. 14 via atlas 13 §3.17)."""
    v = max(v, 0.0)
    return math.sqrt((v + rho) * math.log((v + rho) / (rho * alpha * alpha)))


def n_for_clause_c(deff, citl=0.0, pq=0.21, delta=0.05):
    lo, hi = 1, 10_000_000
    while lo < hi:
        mid = (lo + hi) // 2
        if abs(citl) + u_cs(deff * mid * pq) / mid <= delta:
            hi = mid
        else:
            lo = mid + 1
    return lo


def wilson(k, n, z=1.96):
    if n <= 0:
        return (float('nan'), float('nan'))
    p = k / n
    dn = 1 + z * z / n
    c = (p + z * z / (2 * n)) / dn
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / dn
    return (c - m, c + m)


def pav_nonincreasing(vals, w):
    """Weighted pool-adjacent-violators for a non-increasing fit."""
    blocks = []   # [value, weight, count]
    for v, ww in zip(vals, w):
        blocks.append([v, ww, 1])
        while len(blocks) > 1 and blocks[-2][0] < blocks[-1][0]:
            v2, w2, c2 = blocks.pop()
            v1, w1, c1 = blocks.pop()
            blocks.append([(v1 * w1 + v2 * w2) / (w1 + w2), w1 + w2, c1 + c2])
    out = []
    for v, ww, c in blocks:
        out += [v] * c
    return out


EDGES = [0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5.0, 6.0]
MIDS = [(EDGES[i] + EDGES[i + 1]) / 2 for i in range(7)]


def bucket(d):
    for b in range(7):
        if EDGES[b] <= d < EDGES[b + 1] or (b == 6 and d == 6.0):
            return b
    return None


def S_p(H):
    return max(1, rnd(H / 12))


def W_cal(H):
    return max(10_000, 1_300 * S_p(H))


def W_blk(H, bars_per_day, w_cal=None, floor=True):
    """F-48: max(2H, min(max(4H, B_d), W_cal/25)) bars, floored at ceil(W_cal/250) (ARCH §10.4 RT_pine P-1;
    ARCH §20.2 R-40). w_cal: the W_cal input (default F-47's W_cal(H)). floor=False is the bare formula (pre-R-40)."""
    wc = W_cal(H) if w_cal is None else w_cal
    w = max(2 * H, min(max(4 * H, bars_per_day), wc / 25))
    return max(w, math.ceil(wc / 250)) if floor else w


def B_max(H, bars_per_day, w_cal=None, floor=True, slack=3):
    """F-48: ceil(W_cal / W_blk) + 3 with W_blk floored at ceil(W_cal/250), so B_max <= 253 (ARCH §20.2 R-40).
    floor=False, slack=2 reproduces the pre-R-40 print (+ 2, no floor) that MATH AI-3 and VALIDATION_PLAN AI-V1 cite."""
    wc = W_cal(H) if w_cal is None else w_cal
    return math.ceil(wc / W_blk(H, bars_per_day, wc, floor)) + slack


def pending_bound(H):
    return 14 * (math.ceil(H / S_p(H)) + 1)


# ---------------------------------------------------------------------------------------------- §M22 costs
PRESETS = {  # root: (tick, tick value USD, fee per side USD, spread RT ticks, slip per side ticks)  E12 C3
    'ES': (0.25, 12.50, 2.88, 1.0, 0.5), 'MES': (0.25, 1.25, 0.91, 1.0, 0.5), 'NQ': (0.25, 5.00, 2.88, 1.5, 0.5),
    'MNQ': (0.25, 0.50, 0.91, 1.5, 0.5), 'YM': (1.00, 5.00, 2.88, 1.0, 0.5), 'RTY': (0.10, 5.00, 2.88, 1.25, 0.5),
    'GC': (0.10, 10.00, 3.15, 1.5, 0.5), 'CL': (0.01, 10.00, 3.00, 1.0, 0.5)}


def c_ticks(spread_rt, slip, fee, tv, m=1.0):
    return spread_rt * m + 2 * slip * m + 2 * fee / tv


def scen_ticks(root, scen, m=1.0):
    tick, tv, fee, spr, slp = PRESETS[root]
    if scen == 'LOW':
        return 2 * fee / tv
    if scen == 'STRESS':
        return c_ticks(2 * spr, 1.5, fee, tv, m)
    return c_ticks(spr, slp, fee, tv, m)


def main():
    print("APEX ∞ mathematics reference output (apex/APEX_TESTS/math/apex_math_reference.py)")

    hdr('EX-01', 'v2 Numerical-Recipes erfc vs math.erfc (Φ on a grid of 4,001 points in [-8, 8])')
    errs = [abs(Phi_nr(x / 250.0) - Phi(x / 250.0)) for x in range(-2000, 2001)]
    print(f"max |Φ_NR − Φ| = {max(errs):.2e}")
    print(f"Φ⁻¹(0.75) = {Phi_inv(0.75):.6f};  zero-drift median |move| constant σ1·Φ⁻¹(0.75) = {SIGMA1 * Phi_inv(0.75):.5f} ATR per √bar")
    print(f"Φ⁻¹(0.90) = {Phi_inv(0.90):.4f};  1/Φ⁻¹(0.75) = {1 / Phi_inv(0.75):.4f} (MAD consistency constant)")

    hdr('EX-02', 'Fallback prior p₀(d, H) = 2Φ(−d/(0.625√H)) at d = 0.5 / 1 / 2 / 4 ATR')
    for H in [5, 10, 20, 40, 60, 80, 100, 120]:
        print(f"H={H:>3}: " + " / ".join(f"{p0(d, H):.3f}" for d in (0.5, 1, 2, 4))
              + f"   p₀ = 0.5 at d = {0.6744897501960817 * SIGMA1 * math.sqrt(H):.3f}")
    print(f"p₀(1, 60) = {p0(1, 60):.3f}  (a 1-ATR stop is touched within 60 bars with p ≈ this; A12 §3.14)")

    hdr('EX-03', 'RESEARCH prior (E3 B.7 5m-like, side 0) vs the 1h-like curve (not used) at d = 0.5 / 1 / 2 / 4')
    for lvr in (-0.3, 0.0, 0.3):
        print(f"lvr={lvr:+.1f}: 5m-like " + " / ".join(f"{p_curve(d, lvr):.3f}" for d in (0.5, 1, 2, 4))
              + "   1h-like " + " / ".join(f"{p_curve(d, lvr, ONEH):.3f}" for d in (0.5, 1, 2, 4)))
    for name, c in (('5m-like', RESEARCH), ('1h-like', ONEH)):
        dstar = math.exp(-c['b1'] / (2 * c['b2']))
        print(f"{name}: turning point d* = exp(−β1/(2β2)) = {dstar:.4f} ATR (< 0.25 ⇒ monotone on the band)")
    print(f"RESEARCH p at the band edges, lvr 0: d=0.25 {p_curve(0.25, 0):.4f}, d=6 {p_curve(6, 0):.4f}")
    print(f"logit RESEARCH at d=1.8, lvr=+0.12: η = {eta_curve(1.8, 0.12):.4f}, p = {p_curve(1.8, 0.12):.4f}")

    hdr('EX-04', 'Approaching threshold: where the frozen prior crosses 0.5, and the E6 fallback d_app = 0.33·H^0.57')
    for lvr in (-0.3, 0.0, 0.3):
        print(f"RESEARCH (H=60) lvr={lvr:+.1f}: crosses 0.5 at d = {crossing(lambda d: p_curve(d, lvr)):.3f} ATR")
    for H in [5, 10] + H_GRID:
        pc = crossing(lambda d: p0(d, H), 0.0001, 50.0)
        print(f"H={H:>3}: d_app = {d_app(H):.3f}   p₀ crossing = {pc:.3f}   ratio d_app/p₀ = {d_app(H) / pc:.3f}"
              + ("   (E6 fit range H ≤ 20)" if H <= 20 else "   (extrapolated beyond E6's H ≤ 20)"))

    hdr('EX-05', 'Blended unit identity d_u = d·exp(lvr/2)')
    A, Abar, D = 26.6667, 22.0, 48.0
    lvr = math.log(A / Abar)
    u = math.sqrt(A * Abar)
    print(f"A={A}, Ā={Abar}: lvr = {lvr:.4f}, u = {u:.4f}; D/A = {D / A:.4f}, D/u = {D / u:.4f}, d·e^(lvr/2) = {D / A * math.exp(lvr / 2):.4f}")

    hdr('EX-06', 'Zero-drift race Π(a,b;H) (series, v2 term rule) vs seeded Monte Carlo')
    import numpy as np
    rng = np.random.default_rng(20261203)

    def mc_race(a, b, H, n=200_000, sub=1):
        steps = rng.normal(0.0, SIGMA1 / math.sqrt(sub), size=(n, H * sub))
        path = np.cumsum(steps, axis=1)
        up = path >= a
        dn = path <= -b
        iu = np.where(up.any(axis=1), up.argmax(axis=1), 10 ** 9)
        idn = np.where(dn.any(axis=1), dn.argmax(axis=1), 10 ** 9)
        return float(np.mean(iu < idn)), float(np.mean(idn < iu))

    for (a, b, H) in [(1.0, 2.0, 20), (1.8, 2.1, 60), (2.0, 2.0, 24)]:
        s_up, s_dn = race_H(a, b, H), race_H(b, a, H)
        m1 = mc_race(a, b, H, n=100_000, sub=1)
        m20 = mc_race(a, b, H, n=40_000, sub=20)
        print(f"a={a}, b={b}, H={H}: series Π↑ {s_up:.4f}, Π↓ {s_dn:.4f}, neither {1 - s_up - s_dn:.4f} | "
              f"MC per-bar {m1[0]:.4f}/{m1[1]:.4f} | MC 20 sub-steps {m20[0]:.4f}/{m20[1]:.4f}")
    a, b, H = 1.8, 2.1, 60
    pu, pd = race_H(a, b, H), race_H(b, a, H)
    print(f"first-touch display example (a=1.8 up, b=2.1 down, H=60): P↑ = {pu / (pu + pd):.3f}, neither = {1 - pu - pd:.3f}, "
          f"H→∞ limit b/(a+b) = {b / (a + b):.3f}")

    hdr('EX-07', 'Survival N(k) (zero drift) and the two-sided series identity')
    for (a, b, k) in [(2.0, 2.0, 6), (2.0, 2.0, 24), (1.8, 2.1, 15), (1.8, 2.1, 30)]:
        print(f"a={a}, b={b}, k={k}: N = {survival(a, b, k):.4f} (direct odd-term series {survival_direct(a, b, k):.4f})")
    avg = sum(survival(2.0, 2.0, k) for k in range(1, 24)) / 23
    print(f"a=b=2: mean N(k) over a halt uniformly placed k = 1..23 bars after entry = {avg:.4f} → expected halt cost {avg * 0.02:.4f} R")
    print(f"a=b=2: weekend 6 bars after entry → N(6)·0.225 R = {survival(2, 2, 6) * 0.225:.4f} R")

    hdr('EX-08', 'Cost presets c_ticks = s_RT·m + 2ε·m + 2F/TV (E12 C3): LOW / BASE / STRESS, and BASE in the thin window (m = 1.5)')
    for r in PRESETS:
        tick = PRESETS[r][0]
        print(f"{r:>4}: {scen_ticks(r, 'LOW'):.2f} / {scen_ticks(r, 'BASE'):.2f} / {scen_ticks(r, 'STRESS'):.2f} ticks;"
              f" BASE price {scen_ticks(r, 'BASE') * tick:.4f}; thin BASE {scen_ticks(r, 'BASE', 1.5):.2f} ticks")
    print("crypto: LOW 2·5 = 10.0 bp; BASE 0.5 + 2·1 + 2·5 = 12.5 bp; STRESS 1 + 2·3 + 2·5 = 17.0 bp; c = C·bp/1e4")

    hdr('EX-09', 'Worked marker (ARCH §12.7): MNQ 5m BUY, C=21,402.25, T=21,450.25, I=21,346.25, BASE costs, H=60')
    C, T, I = 21402.25, 21450.25, 21346.25
    A = 48.0 / 1.8
    c = scen_ticks('MNQ', 'BASE') * 0.25
    Dd, S = T - C, C - I
    a_, b_ = Dd / A, S / A
    CRR = c / S
    k_halt = 15
    Nk = survival(a_, b_, k_halt)
    g_halt = 0.02 * 1.0
    CRRp = CRR + Nk * g_halt
    drag = -CRRp / (1 + CRRp)
    RRg = Dd / S
    RRn = (Dd - c) / (S + c)
    BE = (1 + CRR) / (1 + Dd / S)
    print(f"A = {A:.4f} pts; a = D/A = {a_:.3f}; b = S/A = {b_:.3f}; c = {c:.4f} pts")
    print(f"CRR = {CRR:.4f}; halt {k_halt} bars after entry: N = {Nk:.4f}, term = {Nk * g_halt:.4f} R; CRR′ = {CRRp:.4f}; drag = {drag:.4f} R")
    print(f"RR gross = {RRg:.4f}; RR net = {RRn:.4f}; BE = (1+CRR)/(1+D/S) = {BE:.4f}; 1/(1+RR_net) = {1 / (1 + RRn):.4f}")
    print(f"L_real = 1 + CRR + ΣNg = {1 + CRRp:.4f} R; ETA50(d={a_:.2f}) = {eta50(a_)} bars")
    for entry, label in ((21403.00, 'entry 21,403.00'), (21402.25, 'entry 21,402.25')):
        rt = (T - entry - c) / S
        rs = (I - entry - c) / S
        print(f"O7 net R with {label}: target {rt:+.4f} R, stop {rs:+.4f} R")

    hdr('EX-10', 'Break-even worked example (ARCH §11.2): CRR = 0.03, RR_net = 0.81')
    crr, rrn = 0.03, 0.81
    DS = rrn * (1 + crr) + crr
    print(f"D/S = RR_net·(1+CRR) + CRR = {DS:.4f}; BE = (1+CRR)/(1+D/S) = {(1 + crr) / (1 + DS):.4f}; 1/(1+RR_net) = {1 / (1 + rrn):.4f}")
    print(f"POOR example CRR′ = 0.14 → drag = {-0.14 / 1.14:.4f} R; CRR bands: drag at 0.05 = {-0.05 / 1.05:.4f}, at 0.10 = {-0.10 / 1.10:.4f}")
    print("zero-edge expected net R in two R units (E12: R = S + c, drag −CRR/(1+CRR); O7/E16/E17: R = S, drag −CRR):")
    for crr_ in (0.0312, 0.05, 0.10, 0.14):
        print(f"  CRR′ = {crr_:.4f}: E12 unit {-crr_ / (1 + crr_):+.4f} R; O7 unit {-crr_:+.4f} R")

    hdr('EX-11', 'CMR bands: E12 derived them at H = 12 (EM = 1.4·A); APEX uses EM_H = A·M_{H,g}')
    S_med = 1.9
    for H, M in ((12, 1.4), (20, 0.42156 * math.sqrt(20)), (60, 3.3), (120, 5.1)):  # 0.42156: ARCH §20.2 R-37
        k = M / S_med
        print(f"H={H:>3}: M ≈ {M:.2f} ATR → CRR = (M/S)·CMR = {k:.3f}·CMR; CRR 0.05/0.10 ↔ CMR {0.05 / k:.3f}/{0.10 / k:.3f}")
    print("E12's printed bands 0.07 / 0.135 equal CRR 0.05 / 0.10 only at M/S ≈ 0.74 (H = 12).")

    hdr('EX-12', 'ETA50 = smallest grid H′ with p₀(d, H′) ≥ 0.5 (⇔ H′ ≥ (d/0.42156)²)')
    for d in (0.4, 1.0, 1.8, 3.0, 4.6, 4.7):
        print(f"d={d}: (d/0.42156)² = {(d / 0.42156) ** 2:.1f} → ETA50 = {eta50(d) or '> 120 bars'}")

    hdr('EX-13', 'Hazen quantiles (type 5) and the median of |z| on a small sorted ring')
    z = sorted([-3.1, -2.2, -1.4, -0.9, -0.3, 0.2, 0.6, 1.1, 1.9, 2.8, 4.0])
    print("z =", z)
    for p in (10, 50, 90):
        print(f"q{p} = {hazen(z, p):.4f}", end='  ')
    try:
        import numpy as np
        print(" | numpy hazen:", [round(float(np.quantile(z, p / 100, method='hazen')), 4) for p in (10, 50, 90)])
    except TypeError:
        print()
    print(f"median|z| (Hazen) = {median_abs_hazen(z):.4f}; check sorted |z| = {sorted(abs(v) for v in z)} → "
          f"{hazen(sorted(abs(v) for v in z), 50):.4f}")

    hdr('EX-14', 'Cone anchors per H (⌊x⌉ = Pine math.round) and √k interpolation')
    for H in H_CUSTOM + H_GRID:
        print(f"H={H:>3}: anchors {anchors(H)}")
    ka, kb, k = 20, 30, 25
    qa, qb = 1.2816 * SIGMA1 * math.sqrt(ka), 1.2816 * SIGMA1 * math.sqrt(kb)
    print(f"√k law: q90(20) = {qa:.4f}, q90(30) = {qb:.4f}; interp at 25 = {sqrtk_interp(k, ka, kb, qa, qb):.4f}, "
          f"exact = {1.2816 * SIGMA1 * math.sqrt(k):.4f}")
    qa2, qb2 = 1.2816 * SIGMA1 * ka ** 0.7, 1.2816 * SIGMA1 * kb ** 0.7
    ex = 1.2816 * SIGMA1 * k ** 0.7
    print(f"k^0.7 law (E17 B4 α up to 0.77): interp at 25 = {sqrtk_interp(k, ka, kb, qa2, qb2):.4f}, exact = {ex:.4f}, "
          f"rel. error {(sqrtk_interp(k, ka, kb, qa2, qb2) - ex) / ex * 100:+.3f}%")

    hdr('EX-15', 'Cone history needed in the current tercile (n_eff = count/H; terciles ≈ 1/3 of origins)')
    for H in H_GRID:
        print(f"H={H:>3}: NORMAL (n_eff ≥ 25) ≈ {75 * H + 500 + H:,} bars; PROVISIONAL (≥ 10) ≈ {30 * H + 500 + H:,} bars; "
              f"ring cap W_g = 33·H = {33 * H:,}")

    hdr('EX-16', 'Hys-B state machine (lo_in 15, lo_out 35, hi_in 85, hi_out 65, dwell 10) on a synthetic π path')
    seq = [50] * 3 + [90] * 4 + [70] * 8 + [60] * 3 + [10] * 14 + [40] * 2
    st, dw, out = None, 0, []
    for pi in seq:
        if st is None:
            st = 'C' if pi <= 15 else ('E' if pi >= 85 else 'N')
            dw = 0
        elif dw < 10:
            dw += 1
        else:
            new = st
            if st == 'N':
                new = 'C' if pi <= 15 else ('E' if pi >= 85 else 'N')
            elif st == 'C':
                new = 'E' if pi >= 85 else ('N' if pi > 35 else 'C')
            else:
                new = 'C' if pi <= 15 else ('N' if pi < 65 else 'E')
            dw = 0 if new != st else dw + 1
            st = new
        out.append(st)
    print("π   :", ' '.join(f"{v:>2}" for v in seq))
    print("state:", ' '.join(f"{s:>2}" for s in out))
    runs, cur, n = [], out[0], 0
    for s in out:
        if s == cur:
            n += 1
        else:
            runs.append((cur, n))
            cur, n = s, 1
    runs.append((cur, n))
    print("runs:", runs, "(the first state is set at the first valid π; minimum completed run after a switch = 11 bars)")

    hdr('EX-17', 'Draw Score DS = round(100·#{x ∈ 𝓡 : x ≤ η*}/#𝓡) on a deterministic ring (H = 60, p₀ source)')
    ring = []
    for u_ in range(1, 401):
        d = 0.25 + 5.75 * ((u_ * 0.6180339887) % 1.0)
        ring.append(logit(p0(d, 60)))
    for d in (1.0, 1.8, 3.0, 5.0):
        e = logit(p0(d, 60))
        print(f"best target d={d}: p₀={p0(d, 60):.3f}, η*={e:+.3f}, DS = {rnd(100 * sum(1 for x in ring if x <= e) / len(ring))} "
              f"(#𝓡 = {len(ring)})")

    hdr('EX-18', 'OE50 shift, Beta-Binomial identity, and the PAV projection')
    n_b, K_b, E_b = 200, 130, 120.0
    sh = (K_b - E_b) / (50 + n_b)
    pbar = E_b / n_b
    post = (K_b + 50 * pbar) / (n_b + 50)
    print(f"n={n_b}, K={K_b}, E={E_b}: shift = (K−E)/(50+n) = {sh:.4f}; Beta(50·p̄,50·(1−p̄)) posterior mean − p̄ = {post - pbar:.4f}")
    shifts = [0.00, 0.00, 0.00, 0.07, 0.00, 0.00, 0.00]
    lvr0 = 0.0
    q = [p_curve(m, lvr0) + s for m, s in zip(MIDS, shifts)]
    w = [50 + 300] * 7
    qt = pav_nonincreasing(q, w)
    st = [qq - p_curve(m, lvr0) for qq, m in zip(qt, MIDS)]
    print("bucket mids:", [round(m, 3) for m in MIDS])
    print("p_prior(mid):", [round(p_curve(m, lvr0), 4) for m in MIDS])
    print("raw shifts:", shifts, "→ q at mids:", [round(v, 4) for v in q])
    print("PAV(q) at mids:", [round(v, 4) for v in qt], "→ projected shifts:", [round(v, 4) for v in st])
    dl, dr = 1.7499, 1.7501
    pl = p_curve(dl, lvr0) + st[bucket(dl)]
    pr = p_curve(dr, lvr0) + st[bucket(dr)]
    print(f"edge check at 1.75 ATR: p_disp(1.7499) = {pl:.4f} (bucket {bucket(dl) + 1}), p_disp(1.7501) = {pr:.4f} (bucket {bucket(dr) + 1})"
          f" → {'VIOLATION: farther target shows a higher value' if pr > pl else 'monotone'}")
    sh_pav = pav_nonincreasing(shifts, w)
    pl2 = p_curve(dl, lvr0) + sh_pav[bucket(dl)]
    pr2 = p_curve(dr, lvr0) + sh_pav[bucket(dr)]
    print(f"PAV on the shifts themselves: {[round(v, 4) for v in sh_pav]} → p_disp(1.7499) = {pl2:.4f}, p_disp(1.7501) = {pr2:.4f}"
          f" → {'monotone' if pr2 <= pl2 else 'VIOLATION'}")

    hdr('EX-19', 'Anytime CS radius u(v) = √((v+ρ)·ln((v+ρ)/(ρα²))), ρ = 10, α = 0.05; clause (c) sample sizes')
    for v in (10, 100, 1000, 5439, 10000):
        print(f"u({v}) = {u_cs(v):.2f}")
    n5180 = 5180
    print(f"n = 5,180, deff 5, p(1−p)=0.21: u/n = {u_cs(5 * n5180 * 0.21) / n5180:.5f}")
    for citl in (0.0, 0.02):
        print(f"true CITL {citl:.2f}: n needed at deff 1 / 5 / 8 = "
              + " / ".join(f"{n_for_clause_c(d, citl):,}" for d in (1, 5, 8)))

    # RT_math: the n above assume S = 0 exactly. A calibrated display has |S| ~ |N(0, V)|, median 0.6745·√V;
    # clause (c) then passes with probability 1/2 only when 0.6745·√V/n + u(V)/n ≤ 0.05.
    def n_half(deff, pq=0.21, delta=0.05):
        lo, hi = 1, 10_000_000
        while lo < hi:
            mid = (lo + hi) // 2
            V = deff * mid * pq
            if 0.6745 * math.sqrt(V) / mid + u_cs(V) / mid <= delta:
                hi = mid
            else:
                lo = mid + 1
        return lo
    print("[RT_math] calibrated display passes (c) with probability 1/2 at n = "
          + " / ".join(f"{n_half(d):,}" for d in (1, 5, 8)) + " (deff 1 / 5 / 8)")

    hdr('EX-20', 'Design effect, deff-adjusted Wilson, K4 interval and the ECE noise floor')
    blocks = [(-3.0, 40), (5.5, 42), (-1.0, 38), (8.0, 41), (-6.5, 40), (2.0, 39), (0.5, 40), (-4.0, 41)]
    n = sum(nn for _, nn in blocks)
    Ssum = sum(e for e, _ in blocks)
    ebar = Ssum / n
    G = len(blocks)
    V = G / (G - 1) * sum((e - nn * ebar) ** 2 for e, nn in blocks)
    sumpq = n * 0.21
    deff = max(1.0, V / sumpq)
    print(f"toy: G={G}, n={n}, S={Ssum:+.1f}, V={V:.2f}, Σp(1−p)={sumpq:.1f} → deff = {deff:.3f}")
    k_, n_ = 412, 950
    lo, hi = wilson(k_ / deff, n_ / deff)
    lo0, hi0 = wilson(k_, n_)
    print(f"rate {k_}/{n_}: Wilson iid [{lo0:.3f}, {hi0:.3f}]; deff-adjusted (k/deff, n/deff) [{lo:.3f}, {hi:.3f}]")
    for (p, nb, df) in ((0.64, 900, 5.0), (0.64, 2000, 5.0), (0.64, 3000, 2.0)):
        hw = max(0.05, 1.96 * math.sqrt(df * p * (1 - p) / nb))
        print(f"K4 interval p={p}, n_b={nb}, deff={df}: ±{100 * hw:.1f} pp")
    pbars = [0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.92, 0.97]
    nk = 100
    floor = sum((nk / 1000) * math.sqrt(2 / math.pi) * math.sqrt(5 * pb * (1 - pb) / nk) for pb in pbars)
    print(f"ECE noise floor, 10 bins × 100, deff 5, p̄_k {pbars}: {100 * floor:.2f} pp")
    print(f"Wilson 95% for 6/14: [{wilson(6, 14)[0]:.3f}, {wilson(6, 14)[1]:.3f}]  (ARCH §12.7 mock-up prints [24–66%])")

    hdr('EX-21', 'Probe, block and window geometry per H (S_p, W_cal, W_blk, B_max, pending bound) by chart TF')
    tfs = {'1m': 1440, '5m': 288, '15m': 96, '1h': 24, '4h': 6}
    for H in H_CUSTOM + H_GRID:
        row = f"H={H:>3}: S_p={S_p(H):>2} W_cal={W_cal(H):>6,} pending ≤ {pending_bound(H):>3} | "
        row += "  ".join(f"{tf}: W_blk={W_blk(H, bpd):>5.0f} B_max={B_max(H, bpd):>3}" for tf, bpd in tfs.items())
        print(row)
    print(f"floats per block = 4+21+9+12+3+60+30+1+2 = {4 + 21 + 9 + 12 + 3 + 60 + 30 + 1 + 2}")
    worst = max((B_max(H, bpd), H, tf) for H in H_CUSTOM + H_GRID for tf, bpd in tfs.items())
    worst_grid = max((B_max(H, bpd), H, tf) for H in H_GRID for tf, bpd in tfs.items())
    print(f"worst B_max overall {worst} → {worst[0] * 142:,} floats; worst on the H grid {worst_grid} → {worst_grid[0] * 142:,} floats")
    print(f"  at stride 144 (142 + the two F-49 bar stamps): {worst[0] * 144:,} / {worst_grid[0] * 144:,} floats (ARCH §20.2 R-40: + 3, W_blk ≥ ⌈W_cal/250⌉)")
    old = max((B_max(H, bpd, floor=False, slack=2), H, tf) for H in H_CUSTOM + H_GRID for tf, bpd in tfs.items())
    old_grid = max((B_max(H, bpd, floor=False, slack=2), H, tf) for H in H_GRID for tf, bpd in tfs.items())
    print(f"  pre-R-40 print (+ 2, no floor; MATH AI-3): worst {old} → {old[0] * 142:,} floats; grid {old_grid} → {old_grid[0] * 142:,}")
    tfs_in = dict(tfs, **{'1D': 1})
    wc = 20_000
    for tf in ('4h', '1D'):
        bpd = tfs_in[tf]
        b_new, b_old = B_max(5, bpd, wc), B_max(5, bpd, wc, floor=False, slack=2)
        print(f"W_cal input {wc:,}, H=5, {tf}: W_blk formula {W_blk(5, bpd, wc, floor=False):.0f} → floored {W_blk(5, bpd, wc):.0f};"
              f" B_max {b_new} ({b_new * 144:,} floats at stride 144); without the floor (+ 2) {b_old:,} ({b_old * 144:,})")
    rng = max((B_max(H, bpd, wc), H, tf, wc) for wc in (5_000, 10_000, 20_000) for H in H_CUSTOM + H_GRID
              for tf, bpd in tfs_in.items())
    print(f"max B_max over W_cal input 5,000 / 10,000 / 20,000 × H × TF (1D included): {rng} ≤ 253")
    print(f"1,300·S_p ≤ 10,000 ⇔ S_p ≤ 7 ⇔ H < 90 (S_p(89)={S_p(89)}, S_p(90)={S_p(90)})")

    hdr('EX-22', 'Forecast Quality Score FQS = 100·Q_n·Q_cov·Q_data·Q_reg')
    neff, chat = 14, 0.77
    cs = (neff * chat + 25 * 0.80) / (neff + 25)
    Qn, Qcov = min(1, neff / 25), max(0.0, 1 - abs(cs - 0.80) / 0.10)
    print(f"n_eff={neff}, ĉ={chat}: ĉ_s={cs:.4f}, Q_n={Qn:.2f}, Q_cov={Qcov:.4f}, Q_data=1, Q_reg=1 → FQS = {100 * Qn * Qcov:.1f}")

    hdr('EX-23', 'MTF consensus A_c and effective rows n_eff (E11 §9.2)')
    for name, (r1, r2, r3) in (('Day', (0.22, 0.31, 0.06)), ('Scalp', (0.25, 0.36, 0.08))):
        den = 3 + 2 * (r1 + r2 + r3)
        print(f"{name}: n_eff = 9/{den:.2f} = {9 / den:.3f}")
    for s_k in ((-1, -1, -1), (-1, -1, 0), (-1, 1, -1)):
        q_k = [1, 1, 1]
        Ac = 1 * sum(q * s for q, s in zip(q_k, s_k)) / sum(q_k)
        print(f"BUY (c=+1), rows {s_k}: A_c = {Ac:+.3f} → {'BALANCED abstains (N17)' if Ac == -1 else 'no abstention'}")

    hdr('EX-24', 'TR slot-table warm-up (pct_ds) in bars by chart TF (CME 23 h/day; crypto 24 h/day)')
    for tf, mins in (('1m', 1), ('5m', 5), ('15m', 15), ('30m', 30), ('1h', 60)):
        cme, cry = 23 * 60 // mins, 24 * 60 // mins
        print(f"{tf:>3}: bars/session CME {cme:>5}, crypto {cry:>5} | slots warm at 5 sessions: {5 * cme + 514:>6,} bars; "
              f"at 20 sessions: {20 * cme + 514:>6,} bars (CME, + 514 for RMA14 + 500-bar percentile)")

    hdr('EX-25', 'v2 f_pot caps at 0.95: where the cap would bind on the candidate band (the p₀ prior must be uncapped)')
    xcap = -Phi_inv(0.475)
    for H in [5, 10] + H_GRID:
        dcap = xcap * SIGMA1 * math.sqrt(H)
        print(f"H={H:>3}: p₀ ≥ 0.95 for d ≤ {dcap:.3f} ATR" + ("  → binds inside [0.25, 6]" if dcap > 0.25 else ""))

    hdr('EX-26', 'Event-window overlap on 5m bars (A-FOMC at 14:00 ET: pre 5, post 120, POOR part to e+15)')
    e = 14 * 60
    for start in (13 * 60 + 50, 13 * 60 + 55, 14 * 60, 14 * 60 + 15, 16 * 60, 16 * 60 - 5):
        end = start + 5
        inw = start < e + 120 and end > e - 5
        poor = start < e + 15 and end > e - 5
        state = 'POOR' if poor else ('MARGINAL (rest of tier-A window)' if inw else 'clear')
        print(f"bar [{start // 60:02d}:{start % 60:02d}, {end // 60:02d}:{end % 60:02d}) → {state}")

    hdr('EX-27', 'Deterministic placebo side from τ: a linear hash fails, a two-round quadratic hash mod P = 2^26 − 5 works')

    def side_lin(tau):
        h = (tau * 48271) % 2147483647
        return 1 if h > 1073741823 else -1

    PH = 67108859   # 2^26 − 5 (prime); (PH − 1)^2 < 2^53, so every step is exact in int64 and in IEEE double

    def side_quad(tau):
        x = tau % PH
        h = (x * x + 12345) % PH
        h = (h * h + 54321) % PH
        return 1 if h > PH // 2 else -1

    for name, f in (('linear (τ·48271 mod 2^31−1)', side_lin), ('quadratic two-round mod 2^26−5', side_quad)):
        for H in (20, 60, 120):
            s = [f(5_600_000 + j * H) for j in range(20000)]
            frac = sum(1 for v in s if v > 0) / len(s)
            ac = sum(s[i] * s[i + 1] for i in range(len(s) - 1)) / (len(s) - 1)
            mx, cur, n_ = 0, s[0], 0
            for v in s:
                if v == cur:
                    n_ += 1
                else:
                    mx, cur, n_ = max(mx, n_), v, 1
            mx = max(mx, n_)
            print(f"{name:>32} H={H:>3}: share(+1) {frac:.3f}, lag-1 autocorrelation {ac:+.3f}, longest run {mx}")
    print("first 12 quadratic sides at τ = 5,600,000 + 60·j:", [side_quad(5_600_000 + 60 * j) for j in range(12)])
    print(f"(fair-coin longest run in 20,000 draws ≈ log2(20,000) = {math.log2(20000):.1f})")

    hdr('EX-28', 'Three-way verdict on marker − placebo mean net R (two one-ledger CS at α/2 each, union bound)')

    def ledger(blocks_):
        n_ = sum(c for _, c in blocks_)
        s_ = sum(v for v, _ in blocks_)
        mu = s_ / n_
        G_ = len(blocks_)
        V_ = G_ / (G_ - 1) * sum((v - c * mu) ** 2 for v, c in blocks_)
        return n_, mu, V_, G_

    mk = [(-0.9, 2), (0.6, 1), (-1.1, 2), (1.5, 2), (-0.4, 1), (0.2, 2), (-1.0, 1), (0.8, 1), (-0.3, 2), (0.1, 1),
          (-1.2, 2), (0.7, 1), (-0.2, 1), (1.0, 2), (-0.8, 1), (0.3, 1), (-0.6, 2), (0.9, 1), (-0.5, 1), (0.4, 2),
          (-1.0, 2)]
    pl_ = [(-0.7, 2), (0.5, 2), (-1.0, 1), (0.9, 2), (-0.6, 2), (0.1, 1), (-0.9, 2), (0.6, 1), (-0.4, 2), (0.2, 1),
           (-1.1, 2), (0.8, 2), (-0.3, 1), (0.7, 2), (-0.9, 2), (0.2, 1), (-0.5, 2), (0.8, 1), (-0.6, 1), (0.3, 2),
           (-0.4, 1)]
    nm, mm, Vm, Gm = ledger(mk)
    npl, mpl, Vp, Gp = ledger(pl_)
    hm, hp = u_cs(Vm, alpha=0.025) / nm, u_cs(Vp, alpha=0.025) / npl
    dlt = mm - mpl
    lo_, hi_ = dlt - (hm + hp), dlt + (hm + hp)
    if lo_ > 0.02:
        verdict = 'BEATS'
    elif hi_ < -0.02:
        verdict = 'WORSE'
    elif lo_ > -0.02 and hi_ < 0.02:
        verdict = 'NO MATERIAL EDGE'
    else:
        verdict = 'INCONCLUSIVE'
    mde = (hm + hp) + 0.84 * math.sqrt(Vm / nm ** 2 + Vp / npl ** 2)
    print(f"marker n={nm}, mean {mm:+.4f} R, V={Vm:.2f}; placebo n={npl}, mean {mpl:+.4f} R, V={Vp:.2f}; G={Gm}")
    print(f"Δ = {dlt:+.4f} R, CS [{lo_:+.3f}, {hi_:+.3f}] → {verdict} (MDE ≈ {mde:.3f} R); "
          f"verdict words allowed only with n_eff ≥ 30 and G ≥ 20")

    # RT_math: the statistic ARCH §12.8 and P6-M1 specify is ONE CS on the difference, with the cluster variance
    # of the difference over common time blocks: V_Δ = G/(G−1)·Σ_g[(S_Mg − n_Mg·μ_M)/n_M − (S_Pg − n_Pg·μ_P)/n_P]²,
    # half-width h = u(n_M²·V_Δ)/n_M. The union bound above is valid but wider; it is kept for comparison only.
    VD = Gm / (Gm - 1) * sum(((vm_ - cm_ * mm) / nm - (vp_ - cp_ * mpl) / npl) ** 2
                             for (vm_, cm_), (vp_, cp_) in zip(mk, pl_))
    hD = u_cs(nm ** 2 * VD) / nm
    loD, hiD = dlt - hD, dlt + hD
    if loD > 0.02:
        vD = 'BEATS'
    elif hiD < -0.02:
        vD = 'WORSE'
    elif loD > -0.02 and hiD < 0.02:
        vD = 'NO MATERIAL EDGE'
    else:
        vD = 'INCONCLUSIVE'
    mdeD = hD + 0.84 * math.sqrt(VD)
    print(f"[RT_math] paired-block CS (F-67 as amended): V_Δ = {VD:.5f}, CS [{loD:+.3f}, {hiD:+.3f}] → {vD} "
          f"(MDE ≈ {mdeD:.3f} R)")

    hdr('EX-30', 'Resolution of the on-chart verdict: CS half-width of (marker − placebo) with per-trade variance σ_R² = 1 R²')
    for n_ in (30, 100, 300, 3000, 30000):
        h1 = u_cs(1.0 * n_, alpha=0.025) / n_
        print(f"n = {n_:>6} per ledger: half-width per ledger {h1:.3f} R → difference ±{2 * h1:.3f} R "
              f"(NO MATERIAL EDGE needs ±0.020)")
    lo, hi = 1, 10 ** 9
    while lo < hi:
        mid = (lo + hi) // 2
        if 2 * u_cs(1.0 * mid, alpha=0.025) / mid <= 0.02:
            hi = mid
        else:
            lo = mid + 1
    print(f"records per ledger needed for a ±0.02 R difference CS (σ_R = 1, deff 1): {lo:,}")
    # RT_math: the paired-block statistic with independent ledgers of equal size has V_Δ = 2/n, h = u(2n)/n.
    for n_ in (30, 100, 300, 3000, 30000):
        print(f"[RT_math] paired-block, n = {n_:>6} per ledger: difference ±{u_cs(2.0 * n_) / n_:.3f} R")
    lo, hi = 1, 10 ** 9
    while lo < hi:
        mid = (lo + hi) // 2
        if u_cs(2.0 * mid) / mid <= 0.02:
            hi = mid
        else:
            lo = mid + 1
    print(f"[RT_math] paired-block: records per ledger for a ±0.02 R difference CS (σ_R = 1, deff 1): {lo:,}")

    hdr('EX-29', 'Coverage self-check origins and Wilson on n_eff = count·S/H')
    for H in (20, 60, 120):
        S = S_p(H)
        cnt = rnd(25 * H / S)
        k_ = rnd(0.77 * cnt)
        ne = cnt * S / H
        lo, hi = wilson(0.77 * ne, ne)
        print(f"H={H}: S={S}, ring = 25·H/S = {cnt} origins → n_eff = {ne:.1f}; ĉ = {k_}/{cnt} = {k_ / cnt:.3f}, "
              f"Wilson on n_eff [{lo:.3f}, {hi:.3f}]")

    print()
    print("END")


if __name__ == '__main__':
    main()
