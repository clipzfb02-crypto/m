"""K8 red-team checks R5-R6 (R10_PREREG.md), run in E16's environment (numba) like t2_rc_spa.py.

R5 design effect: the code's form sum_j S_j^2 / sum_i (x_i - xbar)^2 vs the written form n Var(S_j) / sum_i (x_i - xbar)^2.
R6 which variant attains White's RC maximum (largest raw daily mean) vs SPA's (largest t) in each U1 cell, block 5.

Run:  cd apex/validation/python/kb/K8_signal_bt_data && nice -n 10 $SCRATCH/venv_E16_setups/bin/python r10_redteam_e16.py
Writes out/r10_redteam_e16.json.
"""
import json
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
E16 = os.path.abspath(os.path.join(HERE, "..", "..", "experiments", "E16_setups"))
sys.path.insert(0, HERE)
sys.path.insert(0, E16)
warnings.simplefilter("ignore")
import k8lib as K  # noqa: E402
import e16analysis as A  # noqa: E402
import t2_rc_spa as T2  # noqa: E402

OUT = os.path.join(HERE, "out")


def r5(ev):
    v = A.V0
    tr = ev[(ev[f"st_{v}"] == 0) & ev.setup_name.isin(A.SETUPS)]
    x = tr[f"nR_{v}"].values.astype(float)
    d = tr.date.values
    dev = x - x.mean()
    s_c = pd.Series(dev).groupby(d).sum().values
    n, J = len(x), len(s_c)
    deff_code = float(np.sum(s_c ** 2) / np.sum(dev ** 2))
    deff_written = float(n * np.var(s_c) / np.sum(dev ** 2))
    # Monte Carlo check of the code's form: iid outcomes with the same cluster sizes give deff ~ 1
    rng = np.random.default_rng(1)
    xs = rng.standard_normal(n)
    sc = pd.Series(xs - xs.mean()).groupby(d).sum().values
    deff_iid = float(np.sum(sc ** 2) / np.sum((xs - xs.mean()) ** 2))
    return dict(n=n, J=J, n_over_J=n / J, deff_code=deff_code, deff_written=deff_written,
                ratio=deff_written / deff_code, deff_code_iid_null=deff_iid)


def r6(ev, days, col):
    cal, D, keys = T2.daily(ev, days, A.SETUPS, A.VARS, col)
    keep = D.std(0) > 0
    D = D[:, keep]
    keys = [k for k, m in zip(keys, keep) if m]
    r = K.reality_check_spa(D, B=T2.B, mean_block=5.0, seed=T2.SEED)
    m = D.mean(0)
    T = D.shape[0]
    j = int(np.argmax(m))
    return dict(rc_best=list(keys[j]), rc_best_mean=float(m[j]), rc_best_t=float(math.sqrt(T) * m[j] /
                np.std(np.sqrt(T) * (K.boot_means(D, B=T2.B, mean_block=5.0, seed=T2.SEED)[:, j] - m[j]), ddof=1)),
                spa_best=list(keys[r["best"]]), spa_best_t=r["best_t"], p_rc=r["p_rc"], p_spa_c=r["p_spa_c"],
                V_rc=r["V_rc"])


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {"R5": {}, "R6": []}
    for fam in ("5m", "15m", "1h"):
        for mode in ("dev", "test"):
            ev, days = A.load(fam, mode)
            ev = ev.copy()
            if mode == "dev":
                res["R5"][fam] = r5(ev)
                print(fam, res["R5"][fam], flush=True)
            for col in ("nR", "gR", "edge"):
                x = dict(fam=fam, split=mode, stat=col, **r6(ev, days, col))
                res["R6"].append(x)
                print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in x.items()}, flush=True)
    with open(os.path.join(OUT, "r10_redteam_e16.json"), "w") as f:
        json.dump(res, f, indent=1, default=float)


if __name__ == "__main__":
    main()
