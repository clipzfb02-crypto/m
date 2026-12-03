"""R10 red-team (third pass, 2026-12-03): are the secondary effects the E7 report reads as "outside the null"
present on CME alone, or only on BTC?

Criterion, written before this script was first run:
  For every secondary statistic of e7checks.SEC (pooled 1h OOS), compute the estimate and the circular day-block
  bootstrap CI (block 4 days, 2,000 reps, as E7) separately for
    CME = {NQ_1h, ES_1h, YM_1h, RTY_1h, CL_1h}   and   BTC = {BTC_1h},
  and the 20-copy sign-flip null band of the SAME pool, built from out/null_sec_1h.pkl (per-dataset, per-seed
  sufficient statistics written by e7checks.py; seeds identical to E7).
  A statistic is "outside the null" in a pool when its OOS estimate lies outside that pool's 2.5-97.5% band.
  Reported for every statistic; nothing is dropped. This is post-hoc (it was chosen after reading section B/C),
  so it can narrow a reading but cannot create a new claim.
  Note: R10 had already seen the per-market Q6 hit-rate bands (out/r10_q6hit.md) before writing this.

Run:  python r10c_secondary_by_pool.py  -> out/r10c_secondary_by_pool.md (+ .json)
"""
import os
import sys
import json
import pickle
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e7lib as L  # noqa: E402
from e7checks import SEC, col  # noqa: E402

OUT = L.OUT
SRC = os.environ.get("E7_SRC", os.path.join(HERE, "out"))  # frames + null_sec (read-only)
POOLS = {"CME": ["NQ_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h"], "BTC": ["BTC_1h"]}


def main():
    FR = {n: pickle.load(open(os.path.join(SRC, f"frames_v1_{n}.pkl"), "rb")) for n in L.FAM_1H}
    res = pickle.load(open(os.path.join(SRC, "null_sec_1h.pkl"), "rb"))
    by = {}
    for name, seed, s in res:
        by.setdefault(seed, {})[name] = s
    rows, js = [], {}
    for frm, c in SEC:
        cells = []
        for pn, names in POOLS.items():
            vals = []
            for seed, d in sorted(by.items()):
                if not all(n in d for n in names):
                    continue
                A = np.array([d[n][(frm, c)] for n in names]).sum(0)
                vals.append(A[0] / A[1] if A[1] else np.nan)
            vals = np.array(vals, float)
            df = pd.concat([FR[n][frm] for n in names], ignore_index=True)
            df = df[df.sp == 1].copy()
            df["_v"] = col(df, c)
            r = L.boot_mean(df, "_v", Lb=4)
            lo, hi = np.nanpercentile(vals, [2.5, 97.5])
            mu = float(np.nanmean(vals))
            side = "below" if r["est"] < lo else ("above" if r["est"] > hi else "inside")
            js[f"{frm}|{c}|{pn}"] = dict(est=r["est"], lo=r["lo"], hi=r["hi"], n=r["n"], null_mean=mu,
                                         null_lo=float(lo), null_hi=float(hi), nseeds=int(len(vals)), side=side)
            cells.append(f"{r['est']:+.3f} [{r['lo']:+.3f}, {r['hi']:+.3f}] (n {r['n']}); null {mu:+.3f} "
                         f"[{lo:+.3f}, {hi:+.3f}] **{side}**")
        rows.append(f"| {frm} | {c} | " + " | ".join(cells) + " |")
    hdr = ["| frame | statistic | CME pool (NQ, ES, YM, RTY, CL) OOS [CI]; null mean [band] | "
           "BTC_1h OOS [CI]; null mean [band] |", "|---|---|---|---|"]
    txt = "\n".join(hdr + rows)
    open(os.path.join(OUT, "r10c_secondary_by_pool.md"), "w").write(txt + "\n")
    json.dump(js, open(os.path.join(OUT, "r10c_secondary_by_pool.json"), "w"), indent=1)
    print(txt)


if __name__ == "__main__":
    main()
