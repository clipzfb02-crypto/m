"""K8 T2: White's Reality Check and Hansen's SPA on the E16 variant universe (PREREG.md section T2; spec 28.5).

POST-TEST re-analysis: E16 spent its test split on 2026-11-28. Nothing here can promote a setup (PREREG T2.6).
Uses E16's own loader and daily_matrix so the daily series are bit-identical to E16's DSR/PBO inputs.

Run (E16's venv, which has numba):
    cd apex/validation/python/kb/K8_signal_bt_data
    nice -n 10 $SCRATCH/venv_E16_setups/bin/python t2_rc_spa.py
Writes out/t2_rc_spa.csv, out/t2_mde.csv, out/t2_rc_spa.json.
"""
import json
import math
import os
import sys
import time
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

OUT = os.path.join(HERE, "out")
SEED = 20261204
B = 2000


def daily(ev, days, names, variants, col):
    """E16 daily_matrix, generalised to another per-trade column (gR, or edge = nR - rnR)."""
    if col == "nR":
        return A.daily_matrix(ev, days, names, variants)
    cal = np.array(sorted(set(sum(days.values(), []))), dtype="datetime64[D]")
    pos = {d: i for i, d in enumerate(cal)}
    di = np.array([pos.get(d, -1) for d in ev.date.values])
    cols = []; keys = []
    for s in names:
        ms = (ev.setup_name.values == s) & (di >= 0)
        for v in variants:
            if np.count_nonzero(ev[f"st_{v}"].values[ms] == 0) == 0:
                continue
            if col == "gR":
                x = np.nan_to_num(ev[f"gR_{v}"].values[ms])
            elif col == "edge":
                e = ev[f"nR_{v}"].values[ms] - ev[f"rnR_{v}"].values[ms]
                x = np.where(np.isfinite(e), e, 0.0)
            else:
                raise ValueError(col)
            cols.append(np.bincount(di[ms], weights=x, minlength=len(cal))); keys.append((s, v))
    return cal, np.column_stack(cols), keys


def mde(ev, days):
    """T2.5: minimum detectable edge, primary variant k0_S_24, all setups pooled, development."""
    v = A.V0
    tr = ev[(ev[f"st_{v}"] == 0) & ev.setup_name.isin(A.SETUPS)]
    x = tr[f"nR_{v}"].values.astype(float)
    d = tr.date.values
    n = len(x)
    sd = float(np.std(x, ddof=1))
    dev = x - x.mean()
    s_c = pd.Series(dev).groupby(d).sum().values
    deff = float(np.sum(s_c ** 2) / np.sum(dev ** 2))
    inst_days = sum(len(v_) for v_ in days.values())
    rate = n / inst_days
    rows = []
    for delta in (0.02, 0.05, 0.10):
        nstar = deff * ((1.645 + 0.842) * sd / delta) ** 2
        rows.append(dict(delta=delta, n_star=nstar, inst_days=nstar / rate, years_one_inst=nstar / rate / 252))
    return dict(n=n, sd=sd, deff=deff, n_days=len(s_c), inst_days=inst_days, trades_per_inst_day=rate,
                rows=rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []; mdes = {}
    t_all = time.time()
    for fam in ("5m", "15m", "1h"):
        for mode in ("dev", "test"):
            ev, days = A.load(fam, mode)
            ev = ev.copy()
            if mode == "dev":
                mdes[fam] = mde(ev, days)
            for uni, names in (("U1", A.SETUPS), ("U2", A.SETUPS + A.BASES)):
                for col in ("nR", "gR", "edge"):
                    for block in (5.0, 10.0):
                        if block == 10.0 and not (uni == "U1"):
                            continue
                        cal, D, keys = daily(ev, days, names, A.VARS, col)
                        t0 = time.time()
                        r = K.reality_check_spa(D, B=B, mean_block=block, seed=SEED)
                        kept = [k for k, m in zip(keys, r["keep_mask"]) if m]
                        best = kept[r["best"]]
                        rows.append(dict(fam=fam, split=mode, universe=uni, stat=col, block=block, T=r["T"],
                                         N=r["N"], N_dropped=r["N_dropped"], best_setup=best[0], best_var=best[1],
                                         best_mean=r["best_mean"], best_t=r["best_t"], n_poor=r["n_poor"],
                                         V_rc=r["V_rc"], p_rc=r["p_rc"], T_spa=r["T_spa"], p_spa_c=r["p_spa_c"],
                                         p_spa_l=r["p_spa_l"], p_spa_u=r["p_spa_u"], secs=round(time.time() - t0, 1)))
                        print(rows[-1], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, "t2_rc_spa.csv"), index=False)
    m = []
    for fam, d in mdes.items():
        for r in d["rows"]:
            m.append(dict(fam=fam, n=d["n"], sd=d["sd"], deff=d["deff"], n_days=d["n_days"],
                          trades_per_inst_day=d["trades_per_inst_day"], **r))
    pd.DataFrame(m).to_csv(os.path.join(OUT, "t2_mde.csv"), index=False)
    # predictions
    p = df[(df.block == 5.0)]
    u1 = p[p.universe == "U1"]
    h21 = u1[u1.stat == "nR"]
    h22 = u1[u1.stat == "gR"]
    h23 = u1[u1.stat == "edge"]
    checks = dict(
        H2_1_pass=bool(((h21.p_rc > 0.10) & (h21.p_spa_c > 0.10)).all()),
        H2_1_cells=int(((h21.p_rc > 0.10) & (h21.p_spa_c > 0.10)).sum()),
        H2_2_cells=int((h22.p_spa_c > 0.05).sum()), H2_2_pass=bool((h22.p_spa_c > 0.05).sum() >= 5),
        H2_3_cells=int((h23.p_spa_c > 0.05).sum()), H2_3_pass=bool((h23.p_spa_c > 0.05).sum() >= 5),
    )
    res = dict(checks=checks, mde=mdes, secs=round(time.time() - t_all, 1))
    with open(os.path.join(OUT, "t2_rc_spa.json"), "w") as f:
        json.dump(res, f, indent=1, default=float)
    pd.set_option("display.width", 250)
    print(df.round(4).to_string(index=False))
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
