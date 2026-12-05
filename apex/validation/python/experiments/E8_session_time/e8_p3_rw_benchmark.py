"""E8 Part 3 (exploratory, Part C.5): random-walk benchmark for the 'front-loaded extremes' statistic.

e8_p3_explore.py measures, for 20-minute windows of 1-minute bars, the share of windows in which the EARLIER of
argmax(high) and argmin(low) (bar index 0..19) falls in bars 0-4. This script gives the value of that statistic under a
zero-drift Gaussian random walk with the same bar construction (each 1-minute bar's high/low = max/min of a finely
sampled path, the bar's open included), so the observed 0.757 / 0.713 at the cash open can be compared with a
model-free benchmark instead of the wrong '~0.33' label printed by e8_p3_explore.py (that is the argmax-only value).

Output: out/p3_rw_benchmark.txt. Deterministic (seed 0).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")


def simulate(n_paths=20000, bars=20, sub=30, seed=0, chunk=2000):
    rng = np.random.default_rng(seed)
    first_le4 = 0
    argmax_le4 = 0
    for c0 in range(0, n_paths, chunk):
        n = min(chunk, n_paths - c0)
        inc = rng.standard_normal((n, bars * sub))
        path = np.concatenate([np.zeros((n, 1)), np.cumsum(inc, axis=1)], axis=1)  # length bars*sub + 1
        # bar b covers path[b*sub : (b+1)*sub + 1] (open = previous close)
        idx = np.arange(bars)[:, None] * sub + np.arange(sub + 1)[None, :]
        seg = path[:, idx]  # n x bars x (sub+1)
        hi = seg.max(axis=2)
        lo = seg.min(axis=2)
        am = hi.argmax(axis=1)
        an = lo.argmin(axis=1)
        first = np.minimum(am, an)
        first_le4 += int((first <= 4).sum())
        argmax_le4 += int((am <= 4).sum())
    return first_le4 / n_paths, argmax_le4 / n_paths


def main():
    lines = []
    for sub in (30, 60):
        p_first, p_max = simulate(sub=sub)
        se = np.sqrt(p_first * (1 - p_first) / 20000)
        lines.append(f"zero-drift RW, 20 bars x {sub} sub-steps, 20,000 paths, seed 0: "
                     f"P(earlier of argmax/argmin in bars 0-4) = {p_first:.4f} (MC SE {se:.4f}); "
                     f"P(argmax in bars 0-4) = {p_max:.4f}")
    lines.append("Observed (e8_p3_explore.py, NQL 2022-12..2025-12): start 09:30 0.757, 09:40 0.713, 11:40 0.675, "
                 "13:20 0.676")
    txt = "\n".join(lines)
    print(txt)
    with open(os.path.join(OUT, "p3_rw_benchmark.txt"), "w") as f:
        f.write(txt + "\n")


if __name__ == "__main__":
    sys.exit(main())
