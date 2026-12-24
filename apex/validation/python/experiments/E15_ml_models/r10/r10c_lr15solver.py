"""R10 third pass (2026-12-04), part 3: does the A9 sign-stability verdict for LR15 (a, H=20) depend on the solver?

The frozen runner fits LR15 with sklearn LogisticRegression(C=1.0, max_iter=2000) (lbfgs, default tol 1e-4) and
silences UserWarning (ConvergenceWarning is a subclass). hz and log_d correlate about -0.9, so a loosely converged fit
could flip a small coefficient. For every dataset and every fit (wf2..wf5, final) this refits LR15 on the same rows
(splits re-implemented from A2), (i) exactly as frozen, (ii) lbfgs with tol 1e-10 / max_iter 100,000, and
(iii) newton-cholesky with tol 1e-12, then recomputes the A9 sign rule.
Usage: python -I r10c_lr15solver.py > out/r10/r10c/lr15_solver.txt
"""
import math
import pickle
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E15_ml_models")
import e15models as M  # noqa: E402  (Prep only: median imputation + standardisation with training statistics)

OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]


def splits(n, t, Hlab):
    T0 = int(np.floor(0.75 * n))
    B = [int(np.floor(k * T0 / 5)) for k in range(6)]
    out = {}
    for k in range(2, 6):
        bs, be = B[k - 1], B[k]
        out[f"wf{k}"] = ((t + Hlab < bs), (t >= bs + Hlab) & (t + Hlab < be))
    out["test"] = ((t + Hlab < T0), (t >= T0 + Hlab))
    return out


SOLVERS = {"frozen": dict(C=1.0, max_iter=2000),
           "lbfgs_tight": dict(C=1.0, max_iter=100000, tol=1e-10),
           "newton": dict(C=1.0, solver="newton-cholesky", max_iter=1000, tol=1e-12)}
stable = {k: 0 for k in SOLVERS}
maxdiff = 0.0
for d in DSS:
    R = pickle.load(open(f"{OUT}/run_{d}.pkl", "rb"))
    n = R["n"]
    st = R["runs"]["a20"]["coefs"]["LR15"]
    r15 = pickle.load(open(f"{OUT}/rows15_{d}.pkl", "rb"))["a20"]
    cols = st["test"]["cols"]
    t = r15.t.values
    y = r15.y.values.astype(int)
    sp = splits(n, t, 20)
    coefs = {k: {} for k in SOLVERS}
    iters = {}
    for fd, (tr, ev) in sp.items():
        if fd not in st:
            continue
        pr = M.Prep().fit(r15[cols].values[tr])
        X = pr.transform(r15[cols].values[tr])
        for k, kw in SOLVERS.items():
            m = LogisticRegression(**kw).fit(X, y[tr])
            coefs[k][fd] = m.coef_[0]
            if k == "frozen":
                iters[fd] = int(m.n_iter_[0])
                maxdiff = max(maxdiff, float(np.max(np.abs(m.coef_[0] - np.array(st[fd]["coef"])))))
    line = []
    for k in SOLVERS:
        folds = list(coefs[k])
        fin = coefs[k]["test"]
        need = math.ceil(0.8 * len(folds))
        uns = [cols[j] for j in np.flatnonzero(np.abs(fin) >= 0.05)
               if sum(np.sign(coefs[k][f][j]) == np.sign(fin[j]) for f in folds) < need]
        stable[k] += not uns
        line.append(f"{k}: {'stable' if not uns else 'UNSTABLE ' + ','.join(uns)}")
    dmax = max(float(np.max(np.abs(coefs["frozen"][f] - coefs["newton"][f]))) for f in coefs["frozen"])
    print(f"{d:8s} frozen lbfgs iterations {iters} | max |coef frozen - newton| {dmax:.2e} | " + " | ".join(line))
print(f"\nmax |refit(frozen settings) - stored coef| over all fits: {maxdiff:.2e}")
print("datasets sign-stable (A9 needs >= 8/12): " + ", ".join(f"{k} {v}/12" for k, v in stable.items()))
