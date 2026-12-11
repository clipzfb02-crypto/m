"""S1 check for KB 06 (market structure): how many fractal pivots pure geometry produces, and how often the tie
rule matters.

No market data is read. Two questions:

 (1) Density. A bar is a fractal swing high of order p when its high is above the p highs to its left and not below
     the p highs to its right (MATH F-08, leftmost wins). Under a driftless random walk, how many such pivots per 100
     bars should we expect? For a walk with continuous, symmetric, i.i.d. increments the answer is exact
     (Sparre Andersen): P(S_1 > 0, ..., S_n > 0) = C(2n, n) / 4^n, so the centre of 2p+1 points is the strict maximum
     with probability u_p^2, u_p = C(2p, p) / 4^p. Highs and lows of Brownian bars are not such a walk (consecutive
     bar highs share the path between them), so the bar case is simulated.

 (2) Ties. On a tick grid two highs can be equal. MATH F-08 lets the leftmost equal bar be the pivot; TradingView's
     ta.pivothigh appears to let the newest equal bar win (LEDGER C-23). How often do the two rules disagree, as a
     function of the bar ATR in ticks?

Simulation: Brownian bars from N_SUB Gaussian sub-steps per bar, per-bar sd s1 = 1 (so ATR ~ 1.6 s1, the MATH F-28
convention s1 = 0.625 ATR); highs and lows are the sub-step path extremes. For (2) prices are rounded to a tick grid
of size ATR / k ticks. Seeded; numpy only.

Run:  python3 s1_pivot_density_ties.py
"""
import math
import numpy as np

SEED = 20261211
N_BARS = 200_000
N_SUB = 32
S1_TO_ATR = 1.0 / 0.625          # MATH F-28: s1 = 0.625 ATR


def sparre_andersen(p):
    u = math.comb(2 * p, p) / 4 ** p
    return u * u


def brownian_bars(rng, n, nsub, s1=1.0):
    inc = rng.standard_normal((n, nsub)) * (s1 / math.sqrt(nsub))
    path = np.cumsum(inc.ravel()).reshape(n, nsub)
    start = np.concatenate([[0.0], path[:-1, -1]])
    hi = np.maximum(path.max(axis=1), start)
    lo = np.minimum(path.min(axis=1), start)
    close = path[:, -1]
    return hi, lo, close


def pivots(x, p, rule):
    """Boolean array: bar i is a pivot high of order p in series x (use -x for lows).
    rule 'left'  : x_i > left p, x_i >= right p  (MATH F-08, leftmost equal wins)
    rule 'right' : x_i >= left p, x_i > right p  (newest equal wins)
    rule 'strict': x_i > left p, x_i > right p   (no pivot on a tie)"""
    n = len(x)
    ok = np.zeros(n, dtype=bool)
    core = slice(p, n - p)
    c = x[core]
    left_gt = np.ones(n - 2 * p, dtype=bool)
    left_ge = np.ones(n - 2 * p, dtype=bool)
    right_gt = np.ones(n - 2 * p, dtype=bool)
    right_ge = np.ones(n - 2 * p, dtype=bool)
    for j in range(1, p + 1):
        lft = x[p - j:n - p - j]
        rgt = x[p + j:n - p + j]
        left_gt &= c > lft
        left_ge &= c >= lft
        right_gt &= c > rgt
        right_ge &= c >= rgt
    if rule == "left":
        ok[core] = left_gt & right_ge
    elif rule == "right":
        ok[core] = left_ge & right_gt
    else:
        ok[core] = left_gt & right_gt
    return ok


def main():
    rng = np.random.default_rng(SEED)
    print("S1 check, KB 06. Seed", SEED, "| bars", N_BARS, "| sub-steps per bar", N_SUB)

    print("\n(1) Pivot density per 100 bars, highs + lows, driftless")
    print(f"{'p':>3} {'closed form (walk of closes)':>30} {'sim: closes':>12} {'sim: bar highs/lows':>20}")
    hi, lo, cl = brownian_bars(rng, N_BARS, N_SUB)
    for p in (1, 2, 3, 5, 8):
        cf = 2 * 100 * sparre_andersen(p)
        sc = 100 * (pivots(cl, p, "left").sum() + pivots(-cl, p, "left").sum()) / N_BARS
        sb = 100 * (pivots(hi, p, "left").sum() + pivots(-lo, p, "left").sum()) / N_BARS
        print(f"{p:>3} {cf:>30.2f} {sc:>12.2f} {sb:>20.2f}")
    print("Reference measurements: E7 F3 19.91 per 100 bars (pooled 1h); atlas 04 R1-T1 p = 3 ~19, p = 5 ~12.")

    print("\n(2) Tie rule on a tick grid (p = 3 and p = 5, highs + lows)")
    print(f"{'ATR in ticks':>13} {'p':>3} {'pivots (left)':>14} {'share differing left vs newest':>32} "
          f"{'share lost by strict':>22}")
    hi, lo, cl = brownian_bars(rng, N_BARS, N_SUB)
    atr = S1_TO_ATR * 1.0
    for k in (2, 4, 8, 16, 40, 100):
        tick = atr / k
        h = np.round(hi / tick)
        l_ = np.round(lo / tick)
        for p in (3, 5):
            a_h, b_h, s_h = pivots(h, p, "left"), pivots(h, p, "right"), pivots(h, p, "strict")
            a_l, b_l, s_l = pivots(-l_, p, "left"), pivots(-l_, p, "right"), pivots(-l_, p, "strict")
            n_left = a_h.sum() + a_l.sum()
            diff = (a_h & ~b_h).sum() + (a_l & ~b_l).sum()
            lost = (a_h & ~s_h).sum() + (a_l & ~s_l).sum()
            print(f"{k:>13} {p:>3} {n_left:>14} {diff / n_left:>32.3f} {lost / n_left:>22.3f}")
    print("'share differing' = pivots the leftmost rule marks on a bar where the newest-equal rule does not "
          "(it marks a later equal bar instead, or none).")


if __name__ == "__main__":
    main()
