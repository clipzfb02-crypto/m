"""R10 red-team (second pass): is the Q1 'fractal levels hold ~2 pp more than geometry' a price-grid (tick) artefact?

Hypothesis written before running (post-hoc for E7, chosen by R10):
  E7 counts a pivot level as traded through only if a later high is STRICTLY above it (S10: fmax10 > level).
  Real prices live on a tick grid, so a later high can equal the pivot exactly (an 'equal high'), which S10 counts
  as 'held'. The distance-matched random level (c + d*ATR) is off the grid, so it is never tied, and the
  sign-flip null (exp of mirrored log moves) is off the grid too. Both references therefore miss the tie mass.
  For a level uniformly placed between grid points the strict and the touch rule average out:
  B = (P(M >= G) + P(M > G)) / 2, so the registered D10 = S_gt - B carries a bias of about -tie/2.
  Reading rule fixed before the run: the Q1 PASS is called a tick artefact if the real pooled OOS D10 falls
  inside the band of a sign-flip null whose prices are rounded to the instrument grid (same 20 seeds as E7),
  or if D_mid = (S_gt + S_ge)/2 - B has a CI that includes 0.
  Correction after the first run (R10): the grid-rounded null is only valid where the sign-flipped price level
  stays near the real one. For BTC (price x200 over 2016-2025) a sign-flipped path ends far below the real price,
  so a $1 grid became a coarse grid (null tie share 5.6% vs 0.1% real) and the pooled grid band was meaningless.
  The grid-rounded null is therefore computed for the five CME datasets only (13-month paths stay within tens of
  percent of the real level); BTC is covered by the direct tie measurement.

Outputs (out/r10_q1_ties.md, .json):
  per dataset and split: n, tie share P(fmax10 == level), S_gt, S_ge, B (exact distance-matched baseline),
  D_gt (registered definition), D_ge, D_mid;
  pooled OOS with the E7 day-block bootstrap; the continuous and the grid-rounded sign-flip null (20 seeds).
Run: python r10_q1_ties.py
"""
import os
import sys
import json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e7lib as L  # noqa: E402  (loader, DS container, pivots, bootstrap: all audited by R10)

OUT = L.OUT
METHODS = ["F2", "F3", "F5", "ZP1.5"]
NSEED = 20
N = 10


def grid_for(ds):
    """price grid per bar: CME meta tick; BTC 0.01 before 2023, 1.0 from 2023 (file prices are whole dollars)."""
    if ds.name.startswith("BTC"):
        yr = pd.DatetimeIndex(ds.ts).year.values
        return np.where(yr >= 2023, 1.0, 0.01)
    return np.full(ds.n, ds.meta["tick"])


def rounded(ds, tick, name):
    o, h, l, c = (np.round(x / tick) * tick for x in (ds.o, ds.h, ds.l, ds.c))
    out = L.DS(name, o, h, l, c, ds.sess, ds.guard)
    return out


def q1_frame(ds, m):
    n, c, a, sp = ds.n, ds.c, ds.atr, ds.sp
    P = L.pivots(ds, m)
    conf, typ, pr = P["conf"], P["typ"], P["price"]
    k = conf < n
    conf, typ, pr = conf[k], typ[k], pr[k]
    k = sp[conf] >= 0
    conf, typ, pr = conf[k], typ[k], pr[k]
    fmax = L.fwd_max(ds.h, N)
    fmin = L.fwd_min(ds.l, N)
    up = (fmax - c) / a
    dn = (c - fmin) / a
    surv = {(s, t): np.sort((up if t > 0 else dn)[sp == s]) for s in (0, 1) for t in (1, -1)}
    d = np.where(typ > 0, pr - c[conf], c[conf] - pr) / a[conf]
    fx = np.where(typ > 0, fmax[conf], fmin[conf])
    s_gt = np.where(typ > 0, fx > pr, fx < pr).astype(float)
    s_ge = np.where(typ > 0, fx >= pr, fx <= pr).astype(float)
    tie = (fx == pr).astype(float)
    B = np.empty(len(conf))
    for s in (0, 1):
        for t in (1, -1):
            mm = (sp[conf] == s) & (typ == t)
            arr = surv[(s, t)]
            B[mm] = 1.0 - np.searchsorted(arr, d[mm], side="right") / len(arr)
    return pd.DataFrame(dict(ds=ds.name, t=conf, day=ds.sess[conf], sp=sp[conf], typ=typ, tie=tie,
                             S_gt=s_gt, S_ge=s_ge, B=B, D_gt=s_gt - B, D_ge=s_ge - B, D_mid=(s_gt + s_ge) / 2 - B))


def main():
    real = {m: [] for m in METHODS}
    nul_c = {m: {s: [] for s in range(NSEED)} for m in METHODS}
    nul_g = {m: {s: [] for s in range(NSEED)} for m in METHODS}
    for name in L.FAM_1H:
        ds = L.load_real(name)
        tick = grid_for(ds)
        for m in METHODS:
            real[m].append(q1_frame(ds, m))
        for s in range(NSEED):
            sf = L.signflip(ds, 1000 + s)          # the same seeds as e7run.py null 1h
            for m in METHODS:
                fc = q1_frame(sf, m)
                nul_c[m][s].append(fc[fc.sp == 1][["D_gt", "tie"]])
            if name != "BTC_1h":                   # grid null only where the null price level stays near the real one
                sfg = rounded(sf, tick, sf.name + "_grid")
                for m in METHODS:
                    fg = q1_frame(sfg, m)
                    nul_g[m][s].append(fg[fg.sp == 1][["D_gt", "tie"]])
        print("done", name, flush=True)
    res = {}
    lines = []
    lines.append("| pivots | split | dataset | n | tie share | S_gt (registered) | S_ge (touch = through) | B exact | "
                 "D_gt | D_ge | D_mid |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for m in METHODS:
        df = pd.concat(real[m], ignore_index=True)
        for s, lab in ((0, "IS"), (1, "OOS")):
            for nm in L.FAM_1H + ["pooled"]:
                d = df[df.sp == s] if nm == "pooled" else df[(df.sp == s) & (df.ds == nm)]
                lines.append(f"| {m} | {lab} | {nm} | {len(d)} | {100 * d.tie.mean():.2f}% | {d.S_gt.mean():.4f} | "
                             f"{d.S_ge.mean():.4f} | {d.B.mean():.4f} | {100 * d.D_gt.mean():+.2f} | "
                             f"{100 * d.D_ge.mean():+.2f} | {100 * d.D_mid.mean():+.2f} |")
    lines.append("")
    lines.append("Pooled 1h OOS with the E7 day-block bootstrap (block 4 days, 2,000 reps), in pp. Null: the 20-seed "
                 "sign-flip null (seeds 1000-1019 as E7, continuous prices as registered); for the five CME datasets "
                 "also the same null with prices rounded to the instrument tick.")
    lines.append("")
    lines.append("| pivots | pool | statistic | real OOS [CI] | null (continuous) mean [band], tie | "
                 "null (tick-rounded) mean [band], tie | real below continuous band | real below tick band |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for m in METHODS:
        df = pd.concat(real[m], ignore_index=True)
        for pool, d1, sel in (("all 1h", df[df.sp == 1], slice(None)),
                              ("without BTC", df[(df.sp == 1) & (df.ds != "BTC_1h")], slice(0, 5))):
            vc = np.array([pd.concat(nul_c[m][s][sel]).D_gt.mean() for s in range(NSEED)])
            tc = np.mean([pd.concat(nul_c[m][s][sel]).tie.mean() for s in range(NSEED)])
            bc = np.percentile(vc, [2.5, 97.5])
            res[f"{m}|{pool}|null_cont"] = vc.tolist()
            if pool == "without BTC":
                vg = np.array([pd.concat(nul_g[m][s]).D_gt.mean() for s in range(NSEED)])
                tg = np.mean([pd.concat(nul_g[m][s]).tie.mean() for s in range(NSEED)])
                bg = np.percentile(vg, [2.5, 97.5])
                res[f"{m}|{pool}|null_grid"] = vg.tolist()
            for col in ("D_gt", "D_mid", "tie"):
                r = L.boot_mean(d1, col, Lb=4, reps=2000)
                res[f"{m}|{pool}|{col}"] = {k: float(v) for k, v in r.items()}
                if col == "D_gt":
                    cc = (f"{100 * vc.mean():+.2f} [{100 * bc[0]:+.2f}, {100 * bc[1]:+.2f}], tie {100 * tc:.2f}%")
                    gc = (f"{100 * vg.mean():+.2f} [{100 * bg[0]:+.2f}, {100 * bg[1]:+.2f}], tie {100 * tg:.2f}%"
                          if pool == "without BTC" else "n/a (BTC price level drifts)")
                    b1 = "yes" if r["est"] < bc[0] else "no"
                    b2 = ("yes" if r["est"] < bg[0] else "no") if pool == "without BTC" else "n/a"
                    lines.append(f"| {m} | {pool} | {col} | {L.fmt(r, 2, pct=True)} | {cc} | {gc} | {b1} | {b2} |")
                else:
                    lines.append(f"| {m} | {pool} | {col} | {L.fmt(r, 2, pct=True)} | | | | |")
    txt = "\n".join(lines)
    json.dump(res, open(os.path.join(OUT, "r10_q1_ties.json"), "w"), indent=1)
    open(os.path.join(OUT, "r10_q1_ties.md"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
