"""P1 check for KB 10 (price action): what the directional-change overshoot law and the leg-reach readout give
under pure geometry, i.e. a driftless Brownian path sampled as bars.

No market data is read. Three questions:

 (A) Overshoot law. A leg is confirmed when price reverses by delta from the running extreme of the previous leg
     (an ATR zigzag with delta = k ATR). The overshoot OS is how far the new leg runs beyond its confirmation price
     before the next delta reversal. For continuous driftless Brownian motion OS ~ Exp(mean delta) (Taylor 1975;
     Lehoczky 1977; the price_action lens cites both). What do Brownian *bars* give when the zigzag runs on bar
     highs and lows, at k = 2 and k = 3 ATR? The lens measured theta = mean OS / delta of 1.05-1.10 on real data
     and 1.17-1.21 in its bar-shuffled null at k = 2, about 1.05 for both at k = 3.

 (B) Leg-reach readout (lens PA-3). At a bar close inside an up-leg, with running extreme M, pullback u = M - C and
     a target y beyond M, the continuous-time answer is
         P(M + y is reached before the leg ends) = ((delta - u) / delta) * exp(-y / delta).
     Is it calibrated on Brownian bars when M, u and the outcome are measured as an engine would measure them?

 (C) The swing-trade identity. With zero drift and no costs, a trade with target distance a and stop distance b
     wins with probability G = b / (a + b), so E[R] = G * (a / b) - (1 - G) = 0 for every a, b. The atlas 04 worked
     example (entry 5,000, stop 4,978, target 5,040) is simulated.

Simulation: Gaussian sub-steps, N_SUB per bar, per-bar sd s1 = 1, ATR = s1 / 0.625 (MATH F-28). The zigzag is run
on the sub-step path (the continuous reference) and on bar highs/lows (high before low inside a bar, a common
zigzag convention; the reverse order is also reported). Seeded; numpy only.

Run:  python3 p1_leg_reach_geometry.py
"""
import math
import numpy as np

SEED = 20261211
N_BARS = 120_000
N_SUB = 32
ATR = 1.0 / 0.625


def path(rng, n_bars, nsub):
    inc = rng.standard_normal(n_bars * nsub) / math.sqrt(nsub)
    x = np.concatenate([[0.0], np.cumsum(inc)])
    return x


def zigzag_points(x, delta):
    """Directional change on a sequence: returns list of (leg_dir, confirm_price, extreme_price)."""
    legs = []
    d = 0
    hi = lo = x[0]
    conf = x[0]
    for v in x[1:]:
        if d >= 0:
            if v > hi:
                hi = v
            if d == 1 and v <= hi - delta:
                legs.append((1, conf, hi))
                d, lo, conf = -1, v, hi - delta
                continue
        if d <= 0:
            if v < lo:
                lo = v
            if d == -1 and v >= lo + delta:
                legs.append((-1, conf, lo))
                d, hi, conf = 1, v, lo + delta
                continue
        if d == 0:
            if v >= lo + delta:
                d, hi, conf = 1, v, lo + delta
            elif v <= hi - delta:
                d, lo, conf = -1, v, hi - delta
    return legs


def zigzag_bars(H, L, delta, high_first=True):
    legs = []
    d = 0
    hi, lo = H[0], L[0]
    conf = None
    for h, l_ in zip(H[1:], L[1:]):
        order = ("h", "l") if high_first else ("l", "h")
        for side in order:
            v = h if side == "h" else l_
            if d == 1:
                if side == "h" and v > hi:
                    hi = v
                elif side == "l" and v <= hi - delta:
                    legs.append((1, conf, hi))
                    d, lo, conf = -1, v, hi - delta
            elif d == -1:
                if side == "l" and v < lo:
                    lo = v
                elif side == "h" and v >= lo + delta:
                    legs.append((-1, conf, lo))
                    d, hi, conf = 1, v, lo + delta
            else:
                hi, lo = max(hi, h), min(lo, l_)
                if hi - lo >= delta:
                    d = 1 if side == "h" else -1
                    conf = lo + delta if d == 1 else hi - delta
    return legs


def overshoot_stats(legs, delta):
    os_ = np.array([abs(e - c) for (_, c, e) in legs[1:]]) / delta
    return len(os_), os_.mean(), (os_ >= 1.0).mean(), np.median(os_)


def readout_calibration(x, nsub, delta):
    """Sample every bar close inside an up- or down-leg of the sub-step zigzag; record u, the leg's running extreme M
    at that close and the leg's final extreme. Outcome(y) = final extreme beyond M + y."""
    n = len(x)
    # sub-step zigzag with per-step state
    d = 0
    hi = lo = x[0]
    runext = np.full(n, np.nan)
    legid = np.full(n, -1)
    dirs = np.zeros(n, dtype=int)
    finals = []
    cur = -1
    for i in range(1, n):
        v = x[i]
        if d == 1:
            if v > hi:
                hi = v
            if v <= hi - delta:
                finals.append(hi)
                d, lo = -1, v
                cur += 1
        elif d == -1:
            if v < lo:
                lo = v
            if v >= lo + delta:
                finals.append(lo)
                d, hi = 1, v
                cur += 1
        else:
            hi, lo = max(hi, v), min(lo, v)
            if hi - lo >= delta:
                d = 1 if v == hi else -1
                hi, lo = v, v
                cur = 0
        if d != 0:
            runext[i] = hi if d == 1 else lo
            legid[i] = cur
            dirs[i] = d
    finals = np.array(finals)
    closes = np.arange(nsub, n, nsub)
    ok = (legid[closes] >= 0) & (legid[closes] < len(finals))
    c = closes[ok]
    d_ = dirs[c]
    M = runext[c]
    u = d_ * (M - x[c])
    fin = finals[legid[c]]
    beyond = d_ * (fin - M)
    return u, beyond


def main():
    rng = np.random.default_rng(SEED)
    print("P1 check, KB 10. Seed", SEED, "| bars", N_BARS, "| sub-steps per bar", N_SUB, "| ATR = s1/0.625")
    x = path(rng, N_BARS, N_SUB)
    closes = x[N_SUB::N_SUB]
    H = np.array([x[i * N_SUB:(i + 1) * N_SUB + 1].max() for i in range(N_BARS)])
    L = np.array([x[i * N_SUB:(i + 1) * N_SUB + 1].min() for i in range(N_BARS)])

    print("\n(A) Overshoot beyond the confirmation price, in units of delta (theory for continuous BM: Exp(1),")
    print("    mean 1.000, median 0.693, P(>= 1) 0.368)")
    print(f"{'k (ATR)':>8} {'zigzag on':>28} {'legs':>7} {'theta = mean':>13} {'median':>7} {'P(>=1)':>7}")
    for k in (2.0, 3.0):
        delta = k * ATR
        rows = [("sub-step path (continuous)", zigzag_points(x, delta)),
                ("bar closes only", zigzag_points(closes, delta)),
                ("bar highs/lows, high first", zigzag_bars(H, L, delta, True)),
                ("bar highs/lows, low first", zigzag_bars(H, L, delta, False))]
        for name, legs in rows:
            n, m, p1, med = overshoot_stats(legs, delta)
            print(f"{k:>8.1f} {name:>28} {n:>7} {m:>13.3f} {med:>7.3f} {p1:>7.3f}")
    print("Lens measurements at k = 2 (price_action §0 item 3): real theta 1.055 (1h), 1.095 (5m), 1.078 (daily);")
    print("bar-shuffled null 1.205 / 1.172 / 1.167; at k = 3 both ~1.05.")

    print("\n(B) Leg-reach readout P = ((delta - u)/delta) * exp(-y/delta), state at bar closes, outcome on the path")
    for k in (2.0, 3.0):
        delta = k * ATR
        u, beyond = readout_calibration(x, N_SUB, delta)
        print(f"  k = {k:.0f}: in-leg bar closes {len(u)}")
        print(f"  {'y/delta':>8} {'mean predicted':>15} {'observed':>9} {'diff (pp)':>10}")
        for yr in (0.25, 0.5, 1.0, 2.0):
            y = yr * delta
            pred = np.clip((delta - u) / delta, 0, 1) * math.exp(-yr)
            obs = (beyond >= y)
            print(f"  {yr:>8.2f} {pred.mean():>15.3f} {obs.mean():>9.3f} {100 * (obs.mean() - pred.mean()):>10.2f}")
        # calibration by predicted decile at y = 0.5 delta
        y = 0.5 * delta
        pred = np.clip((delta - u) / delta, 0, 1) * math.exp(-0.5)
        obs = (beyond >= y).astype(float)
        qs = np.quantile(pred, np.linspace(0, 1, 6))
        print("  y = 0.5 delta, by predicted quintile (predicted -> observed):",
              ", ".join(f"{pred[(pred >= a) & (pred <= b)].mean():.3f}->{obs[(pred >= a) & (pred <= b)].mean():.3f}"
                        for a, b in zip(qs[:-1], qs[1:])))

    print("\n(C) Swing-trade identity, driftless, no costs: entry 5,000, stop 4,978 (b = 22), target 5,040 (a = 40)")
    a, b = 40.0, 22.0
    G = b / (a + b)
    print(f"  G = b/(a+b) = {G:.4f}; RR = a/b = {a / b:.3f}; E[R] = G*RR - (1-G) = {G * a / b - (1 - G):.6f}")
    # simulate with sd 2 points per step from the entry
    rng2 = np.random.default_rng(SEED + 1)
    wins = 0
    trials = 20_000
    sd = 2.0
    for _ in range(trials):
        p = 0.0
        while -b < p < a:
            p += rng2.standard_normal() * sd
        wins += p >= a
    g_sim = wins / trials
    print(f"  simulated (step sd {sd} points, {trials} trades): hit {g_sim:.4f}; "
          f"E[R] = {g_sim * a / b - (1 - g_sim):+.4f} R (discrete steps overshoot both barriers)")


if __name__ == "__main__":
    main()
