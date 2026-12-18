"""P1b, Phase 3b verifier check for KB 10 part (A): how the bar-level overshoot ratio theta depends on the number of
sub-steps used to simulate each Brownian bar.

P1 simulates each bar with 32 Gaussian sub-steps. Its own "sub-step path (continuous)" row gives theta 1.087 (k = 2)
and 1.064 (k = 3), not the 1.000 of continuous Brownian motion, so 32 sub-steps are not yet the continuous limit.
This check repeats the bar-level zigzag (P1's own functions) at 32, 128, 512 and 2,048 sub-steps per bar.

Same conventions as P1: driftless Gaussian sub-steps, per-bar sd s1 = 1, nominal ATR = s1 / 0.625, delta = k * ATR,
zigzag on bar highs/lows with the high taken first, and on bar closes only. The mean true range of the simulated
bars is printed beside each row, because a finer path has a wider bar range (the nominal ATR assumes 1.6 s1).
No market data is read. Bars are generated in chunks, so memory stays bounded at 2,048 sub-steps.

Run:  cd apex/APEX_KNOWLEDGE_BASE/10_PRICE_ACTION/checks && python3 -I p1b_substep_sensitivity.py \
          | tee p1b_substep_sensitivity.out.txt
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p1_leg_reach_geometry as P  # noqa: E402

SEED = 20261211
N_BARS = 200_000


def bars(rng, n, nsub, chunk=20_000):
    H = np.empty(n)
    L = np.empty(n)
    C = np.empty(n)
    last = 0.0
    for s in range(0, n, chunk):
        m = min(chunk, n - s)
        cs = np.cumsum(rng.standard_normal((m, nsub)) / math.sqrt(nsub), axis=1)
        op = np.concatenate([[0.0], cs[:-1, -1]]).cumsum() + last
        pth = cs + op[:, None]
        H[s:s + m] = np.maximum(pth.max(1), op)
        L[s:s + m] = np.minimum(pth.min(1), op)
        C[s:s + m] = pth[:, -1]
        last = pth[-1, -1]
    return H, L, C


def main():
    print(f"P1b check, KB 10. Seed {SEED} | bars {N_BARS} | nominal ATR = s1/0.625 = {P.ATR:.3f} s1")
    print("theta = mean overshoot / delta (continuous Brownian motion: 1.000); se ~ 1/sqrt(legs)")
    print(f"{'sub-steps':>9} {'mean TR/s1':>10} {'delta/TR k2':>11} | {'H/L k2':>14} {'H/L k3':>14} |"
          f" {'closes k2':>14} {'closes k3':>14}")
    for nsub in (32, 128, 512, 2048):
        rng = np.random.default_rng(SEED)
        H, L, C = bars(rng, N_BARS, nsub)
        pc = np.concatenate([[0.0], C[:-1]])
        tr = (np.maximum(H, pc) - np.minimum(L, pc)).mean()
        cells = []
        for fn in ("hl", "cl"):
            for k in (2.0, 3.0):
                d = k * P.ATR
                legs = P.zigzag_bars(H, L, d, True) if fn == "hl" else P.zigzag_points(C, d)
                n, th, _, _ = P.overshoot_stats(legs, d)
                cells.append(f"{th:.3f} ({1 / math.sqrt(n):.3f})")
        print(f"{nsub:>9} {tr:>10.3f} {2 * P.ATR / tr:>11.2f} | {cells[0]:>14} {cells[1]:>14} |"
              f" {cells[2]:>14} {cells[3]:>14}")
    print("Real data (price_action lens T1): k = 2 theta 1.055 (1h), 1.095 (5m), 1.078 (daily); k = 3 1.051 / 1.080 /")
    print("1.038; bar-shuffled real-bar null at k = 2: 1.205 / 1.172 / 1.167.")


if __name__ == "__main__":
    main()
