"""E10 EXPLORATORY X3 (not pre-registered; written 2026-11-30 after E4(c) showed RVOL of 0.003-0.007 after two vendor
rolls). Question: how often and how long does a continuous-futures volume series collapse (the series switched to a
contract that is not yet liquid), and does a simple RVOL-collapse gate catch it without firing on clean data?
Ground truth (daily): a session whose total volume is < 10% of the median of the previous 20 sessions' totals, with
holiday-type sessions (fewer than 50% of the usual bar count) excluded from the truth.
Candidate gate (bar level, known at t): median of RVOLmed (median slot baseline) over the last W bars < 0.2, W = one
session of bars (23 on 1h, 276 on 5m, 1380 on 1m).
Run: python3 -I x3_volume_collapse.py -> out/x3_volume_collapse.txt
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import common as C  # noqa: E402
from x2_rvol_variants import tod_rvol_median  # noqa: E402

OUT = L.OUT + "x3_volume_collapse.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def run(name, d, fmt, W):
    d = d.reset_index(drop=True).copy()
    d["slot"] = d.ts.dt.strftime(fmt)
    rv = tod_rvol_median(d, "slot", 20, 10)
    gate = pd.Series(rv).rolling(W, min_periods=W // 2).median().values < 0.2
    g = d.groupby("sess").agg(v=("volume", "sum"), n=("volume", "size"))
    base = g.v.shift(1).rolling(20, min_periods=10).median()
    nmed = g.n.shift(1).rolling(20, min_periods=10).median()
    full = g.n >= 0.5 * nmed
    truth_s = (g.v < 0.1 * base) & full
    runs = []
    cur = []
    for s, t in truth_s.items():
        if t:
            cur.append(s)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    truth = d.sess.map(truth_s).fillna(False).values.astype(bool)
    valid = ~np.isnan(rv)
    sens = gate[truth & valid].mean() if (truth & valid).any() else np.nan
    fp = gate[~truth & valid].mean()
    # detection lag: bars from the first bar of a collapse run to the first gate bar inside it
    lags = []
    for r in runs:
        idx = np.nonzero(d.sess.isin(r).values)[0]
        hit = np.nonzero(gate[idx])[0]
        lags.append(int(hit[0]) if len(hit) else len(idx))
    multi = d.sess.isin([x for r in runs if len(r) >= 2 for x in r]).values
    sens_m = gate[multi & valid].mean() if (multi & valid).any() else np.nan
    say(f"  {name:14s} sessions {len(g):4d}; collapse runs {len(runs)} "
        + (f"({', '.join(r[0].strftime('%Y-%m-%d') + f' x{len(r)}' for r in runs)})" if runs else "")
        + f"; gate on collapse bars {sens*100 if sens == sens else float('nan'):.1f}%, on other bars {fp*100:.3f}%; "
        f"lag to first flag (bars) {lags if lags else '-'}; gate on bars of multi-session runs only "
        f"{sens_m*100 if sens_m == sens_m else float('nan'):.1f}%")


if __name__ == "__main__":
    say("E10 EXPLORATORY X3: continuous-futures volume collapse and an RVOL-collapse gate (median RVOLmed over 1 session < 0.2)")
    for s in ["ES", "NQ", "YM", "RTY", "CL"]:
        run(f"C2 {s} 1h", C.c2_1h(s), "%H", 23)
    run("N1 NQ 1h", C.n1("1h"), "%H", 23)
    run("N1 NQ 5m", C.n1("5min"), "%H:%M", 276)
    for s in ["ES", "NQ", "YM", "RTY", "CL"]:
        run(f"C1 {s} 1m", L.load_cme(s, "1min"), "%H:%M", 1380)
    open(OUT, "w").write("\n".join(lines) + "\n")
