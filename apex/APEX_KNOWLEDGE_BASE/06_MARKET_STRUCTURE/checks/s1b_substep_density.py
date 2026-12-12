"""S1b, Phase 3b verifier check for KB 06: does S1's Brownian-bar pivot density depend on the number of sub-steps per
bar, and what is the simulated bars' own mean true range?

S1 simulates each bar with 32 Gaussian sub-steps and labels its tie table by "ATR in ticks" with ATR = s1/0.625 =
1.6 s1. This check repeats the bar-high/low pivot density (S1's own `pivots`, leftmost-wins) at 32, 512 and 2,048
sub-steps per bar and prints the mean true range in units of s1. No market data is read. Bars are generated in
chunks, so memory stays bounded.

Run:  cd apex/APEX_KNOWLEDGE_BASE/06_MARKET_STRUCTURE/checks && python3 -I s1b_substep_density.py \
          | tee s1b_substep_density.out.txt
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s1_pivot_density_ties as S  # noqa: E402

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
    print(f"S1b check, KB 06. Seed {SEED} | bars {N_BARS} | pivots per 100 bars on bar highs/lows, leftmost-wins")
    print(f"{'sub-steps':>9} {'mean TR/s1':>10} {'TR / (s1/0.625)':>15} | {'p = 2':>6} {'p = 3':>6} {'p = 5':>6}")
    for nsub in (32, 512, 2048):
        rng = np.random.default_rng(SEED)
        H, L, C = bars(rng, N_BARS, nsub)
        pc = np.concatenate([[0.0], C[:-1]])
        tr = (np.maximum(H, pc) - np.minimum(L, pc)).mean()
        dens = [100 * (S.pivots(H, p, "left").sum() + S.pivots(-L, p, "left").sum()) / N_BARS for p in (2, 3, 5)]
        print(f"{nsub:>9} {tr:>10.3f} {tr * 0.625:>15.3f} | " + " ".join(f"{d:>6.2f}" for d in dens))
    print("Closed form for a symmetric walk of closes (Sparre Andersen): 28.12 / 19.53 / 12.11.")


if __name__ == "__main__":
    main()
