"""E5_statslib EXPLORATORY (not pre-registered): does a longer block fix the stationary bootstrap's under-coverage?

Motivation: pre-registered T3 (95% percentile CI of the mean, AR(1) phi = 0.5, n = 500) covered 0.9175, and
T29 (the centred bootstrap mean test) rejected at 0.100 against a nominal 0.05. Both passed their criteria, but
both are anti-conservative. This script measures the size and coverage when the automatic Politis-White block
is multiplied by m in {1, 2, 3}, at n in {500, 2000}, plus an iid control (phi = 0).

Variants: 2 n x 3 m on AR(1) phi = 0.5, plus 1 control = 7 cells. 400 replications each, B = 499, fixed seed.
The output is descriptive guidance for users, not a hypothesis test.

Run:
    nice -n 10 <venv>/bin/python explore_block_size.py
"""
import json
import math
import os
import sys

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import apexstats as ax  # noqa: E402

REPS, B, SEED = 400, 499, 5150


def ar1(n, phi, rng, burn=200):
    e = rng.standard_normal(n + burn) * math.sqrt(1 - phi * phi)
    return signal.lfilter([1.0], [1.0, -phi], e)[burn:]


def cell(n, phi, mult, rng):
    rej = cov = 0
    blocks = []
    for _ in range(REPS):
        x = ar1(n, phi, rng)
        b = max(1.0, ax.optimal_block_length(x)["stationary"]) * mult
        blocks.append(b)
        r = ax.block_bootstrap(x, "mean", B, "stationary", b, rng=rng)
        cov += int(r.ci_low <= 0.0 <= r.ci_high)
        dev = r.distribution - float(r.estimate)
        p = (1 + np.sum(np.abs(dev) >= abs(float(r.estimate)))) / (B + 1)
        rej += int(p <= 0.05)
    lo_s, hi_s = ax.wilson_ci(rej, REPS)
    lo_c, hi_c = ax.wilson_ci(cov, REPS)
    return {"n": n, "phi": phi, "mult": mult, "size": rej / REPS, "size_wilson": [lo_s, hi_s],
            "coverage": cov / REPS, "coverage_wilson": [lo_c, hi_c], "median_block": float(np.median(blocks))}


def main():
    rng = np.random.default_rng(SEED)
    rows = [cell(500, 0.0, 1, rng)]
    for n in (500, 2000):
        for m in (1, 2, 3):
            rows.append(cell(n, 0.5, m, rng))
    for r in rows:
        print(json.dumps(r))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with open(os.path.join(HERE, "out", "explore_block_size.json"), "w") as f:
        json.dump({"reps": REPS, "B": B, "seed": SEED, "rows": rows}, f, indent=1)


if __name__ == "__main__":
    main()
