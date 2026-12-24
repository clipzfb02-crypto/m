"""K8 T0: synthetic checks of the mathematics (PREREG.md section T0). No market data.

T0.1 discrete up-crossing rate and mean run length of a stationary Gaussian sequence vs the bivariate-normal formula.
T0.2 hysteresis entry rate vs plain up-crossings (descriptive, one prediction).
T0.3 size and power of White's Reality Check and Hansen's SPA (k8lib.reality_check_spa) by Monte Carlo.

Run:  nice -n 10 $APEXVENV/bin/python -I t0_synthetic.py  [--reps 500]
Writes out/t0_synthetic.json and prints a summary.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import k8lib as K  # noqa: E402

OUT = os.path.join(HERE, "out")


def z_walk(n, w=20, seed=1):
    rng = np.random.default_rng(seed)
    s = np.cumsum(rng.standard_normal(n + w))
    return (s[w:] - s[:-w]) / math.sqrt(w)          # lag-1 correlation (w-1)/w = 0.95 exactly


def crossings(z, u):
    above = z >= u
    up = (~above[:-1]) & above[1:]
    p_up = up.mean()
    # runs above u
    d = np.diff(np.r_[0, above.astype(np.int8), 0])
    starts = np.flatnonzero(d == 1); ends = np.flatnonzero(d == -1)
    runs = ends - starts
    return float(p_up), float(runs.mean()), int(len(runs))


def hysteresis_entries(z, u_in, u_out):
    st = False; n = 0
    for x in z:
        if not st and x >= u_in:
            st = True; n += 1
        elif st and x < u_out:
            st = False
    return n


def t0_1_2():
    z = z_walk(2_000_000)
    rho_emp = float(np.corrcoef(z[:-1], z[1:])[0, 1])
    res = {"n": len(z), "rho_true": 0.95, "rho_emp": rho_emp, "cells": []}
    for u in (1.0, 1.5):
        p_sim, run_sim, nruns = crossings(z, u)
        p_th = K.upcross_prob(u, 0.95)
        L_th = K.mean_run_above(u, 0.95)
        res["cells"].append(dict(u=u, p_up_sim=p_sim, p_up_formula=p_th, rel_err_p=p_sim / p_th - 1,
                                 run_sim=run_sim, run_formula=L_th, rel_err_run=run_sim / L_th - 1, n_runs=nruns,
                                 pass_=bool(abs(p_sim / p_th - 1) <= 0.03 and abs(run_sim / L_th - 1) <= 0.03)))
    # T0.2
    up1 = int(((z[:-1] < 1.0) & (z[1:] >= 1.0)).sum())
    hy = hysteresis_entries(z, 1.0, 0.5)
    res["t0_2"] = dict(upcross_per_1000=1000 * up1 / len(z), hyst_entries_per_1000=1000 * hy / len(z),
                       ratio=hy / up1, pass_=bool(hy <= 0.6 * up1))
    # extra (descriptive): the same ratio for other hysteresis widths
    res["t0_2_widths"] = {str(w): hysteresis_entries(z[:500_000], 1.0, 1.0 - w) /
                          max(1, int(((z[:500_000][:-1] < 1.0) & (z[:500_000][1:] >= 1.0)).sum()))
                          for w in (0.0, 0.25, 0.5, 0.75, 1.0)}
    return res


def sim_matrix(rng, T, means, corr=0.3):
    N = len(means)
    z0 = rng.standard_normal((T, 1))
    zk = rng.standard_normal((T, N))
    return math.sqrt(corr) * z0 + math.sqrt(1 - corr) * zk + np.asarray(means)[None, :]


def t0_3(reps=500, B=999, T=750, block=5.0):
    scen = {
        "S1_size_N50": [0.0] * 50,
        "S2_poor_alts": [0.0] + [-0.10] * 99,
        "S3_power_mixed": [0.10] + [-0.10] * 99,
        "S4_power_simple": [0.15] + [0.0] * 49,
    }
    SEEDS = {"S1_size_N50": 101, "S2_poor_alts": 202, "S3_power_mixed": 303, "S4_power_simple": 404}
    out = {}
    for name, means in scen.items():
        rng = np.random.default_rng(SEEDS[name])
        rej = {"rc": 0, "c": 0, "l": 0, "u": 0}
        t0 = time.time()
        for r in range(reps):
            D = sim_matrix(rng, T, means)
            res = K.reality_check_spa(D, B=B, mean_block=block, seed=10_000 + r)
            rej["rc"] += res["p_rc"] < 0.05
            for k in ("c", "l", "u"):
                rej[k] += res[f"p_spa_{k}"] < 0.05
        rates = {k: v / reps for k, v in rej.items()}
        se = {k: math.sqrt(max(v * (1 - v), 1e-12) / reps) for k, v in rates.items()}
        out[name] = dict(reps=reps, rates=rates, se=se, secs=round(time.time() - t0, 1))
        print(name, rates, flush=True)
    s = out
    s["checks"] = {
        "S1_pass": bool(0.02 <= s["S1_size_N50"]["rates"]["rc"] <= 0.08 and
                        0.02 <= s["S1_size_N50"]["rates"]["c"] <= 0.08),
        "S2_pass": bool(0.01 <= s["S2_poor_alts"]["rates"]["c"] <= 0.08 and
                        s["S2_poor_alts"]["rates"]["rc"] <= s["S2_poor_alts"]["rates"]["c"]),
        "S3_pass": bool(s["S3_power_mixed"]["rates"]["c"] > s["S3_power_mixed"]["rates"]["rc"]),
        "S4_pass": bool(s["S4_power_simple"]["rates"]["c"] >= 0.80),
    }
    return out


def main():
    reps = 500
    if "--reps" in sys.argv:
        reps = int(sys.argv[sys.argv.index("--reps") + 1])
    os.makedirs(OUT, exist_ok=True)
    t = time.time()
    r12 = t0_1_2()
    print(json.dumps(r12, indent=1))
    r3 = t0_3(reps=reps)
    print(json.dumps(r3["checks"], indent=1))
    res = {"t0_1_2": r12, "t0_3": r3, "secs": round(time.time() - t, 1)}
    with open(os.path.join(OUT, "t0_synthetic.json"), "w") as f:
        json.dump(res, f, indent=1, default=float)


if __name__ == "__main__":
    main()
