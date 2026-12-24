"""E15 descriptive extra (no decision depends on it; report section C15): why the (a) LR15 sign-stability check failed.

For target (a), H = 20: (1) the standardised LR15 coefficient of every feature that failed the A9 sign rule, in each of
the 5 fits (wf2..wf5, final); (2) the Dev correlation between hz and log_d (both encode the distance to the level);
(3) the pooled LR15-UNI standardised coefficients. Reads out/analysis.pkl and out/rows15_<ds>.pkl.
Writes out/lr15_diag.md. Usage: python -I e15lr15diag.py
"""
import os
import pickle

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
A = pickle.load(open(os.path.join(OUT, "analysis.pkl"), "rb"))
L = ["### (1) Coefficients that failed the sign rule, standardised, per fit (wf2, wf3, wf4, wf5, final)", "",
     "| Dataset | corr(hz, log_d) on Dev | feature | wf2 | wf3 | wf4 | wf5 | final |", "|---|---|---|---|---|---|---|---|"]
for ds in A["datasets"]:
    cf = A["lr15"].get(ds, {}).get("a20")
    if not cf or "test" not in cf:
        continue
    r = pickle.load(open(os.path.join(OUT, f"rows15_{ds}.pkl"), "rb"))["a20"]
    dev = r[r.dev]
    rho = float(np.corrcoef(dev.hz.values, dev.log_d.values)[0, 1])
    folds = [k for k in ("wf2", "wf3", "wf4", "wf5", "test") if k in cf]
    cols = cf["test"]["cols"]
    C = np.array([cf[k]["coef"] for k in folds])
    fin = C[-1]
    big = np.abs(fin) >= 0.05
    agree = (np.sign(C) == np.sign(fin)[None, :]).sum(0)
    need = int(np.ceil(0.8 * len(folds)))
    bad = np.flatnonzero(big & (agree < need))
    if len(bad) == 0:
        L.append(f"| {ds} | {rho:+.3f} | (none) | | | | | |")
    for j in bad:
        vals = {k: C[i, j] for i, k in enumerate(folds)}
        L.append(f"| {ds} | {rho:+.3f} | {cols[j]} | " + " | ".join(
            f"{vals[k]:+.3f}" if k in vals else "n/a" for k in ("wf2", "wf3", "wf4", "wf5", "test")) + " |")
U = A["uni"]["a20"]
L += ["", "### (2) Pooled LR15-UNI (a, H = 20) standardised coefficients (Dev rows of all 12 datasets)", "",
      "| feature | coef (standardised) |", "|---|---|"]
for c, b in zip(U["cols"], U["coef_std"]):
    L.append(f"| {c} | {b:+.3f} |")
L.append(f"| intercept | {U['intercept_std']:+.3f} |")
with open(os.path.join(OUT, "lr15_diag.md"), "w") as fh:
    fh.write("\n".join(L))
print("\n".join(L))
