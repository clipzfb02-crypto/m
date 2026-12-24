"""R10 red-team: leave-one-market-out (LOMO) re-evaluation of every primary test with the registered pass rule.

For each primary test and each left-out 1h dataset, the pooled OOS estimate, its day-block bootstrap CI, the IS sign
and the 20-copy sign-flip band are recomputed on the remaining five datasets (the null band from the per-dataset
sufficient statistics stored in out/null_1h.pkl, so no new null run is needed). Holm is applied within each question
as registered. Post-hoc (R10); it shows which verdicts depend on a single market (BTC carries ~70% of OOS events)
and whether CL (unadjusted monthly rolls, flagged low quality) decides anything.
Run: python r10_lomo.py   -> out/r10_lomo.md
"""
import os
import sys
import pickle
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e7lib as L  # noqa: E402
import e7run as R  # noqa: E402

OUT = L.OUT


def main():
    FR = {n: pickle.load(open(os.path.join(OUT, f"frames_v1_{n}.pkl"), "rb")) for n in L.FAM_1H}
    null = pickle.load(open(os.path.join(OUT, "null_1h.pkl"), "rb"))
    by_seed = {}
    for name, seed, s_oos, s_is in null:
        by_seed.setdefault(seed, {})[name] = s_oos
    variants = [("none", L.FAM_1H)] + [(x, [n for n in L.FAM_1H if n != x]) for x in L.FAM_1H]
    out = ["| left out | passing tests (registered rule, Holm within question) |", "|---|---|"]
    detail = {}
    for lab, names in variants:
        rows = []
        for tid, fam, kind, fr, col in R.PRIMARY:
            df = pd.concat([FR[n][fr] for n in names], ignore_index=True)
            if kind == "mean":
                ris = L.boot_mean(df[df.sp == 0], col, Lb=4, reps=1000)
                roos = L.boot_mean(df[df.sp == 1], col, Lb=4, reps=1000)
            else:
                ris = L.boot_slope(df[df.sp == 0], col[0], col[1], Lb=4, reps=1000)
                roos = L.boot_slope(df[df.sp == 1], col[0], col[1], Lb=4, reps=1000)
            vals = np.array([R.pooled_from_suff([d[n] for n in names])[tid] for _, d in sorted(by_seed.items())])
            band = np.nanpercentile(vals, [2.5, 97.5])
            rows.append(dict(tid=tid, fam=fam, IS=ris, OOS=roos, band=band, nmean=float(np.nanmean(vals))))
        for f in sorted(set(r["fam"] for r in rows)):
            ix = [i for i, r in enumerate(rows) if r["fam"] == f]
            adj = L.holm([rows[i]["OOS"]["p"] for i in ix])
            for j, i in enumerate(ix):
                rows[i]["holm"] = adj[j]
        passed = []
        for r in rows:
            o, s = r["OOS"], r["IS"]
            c1 = o["lo"] > 0 or o["hi"] < 0
            c2 = np.sign(s["est"]) == np.sign(o["est"])
            c3 = r["holm"] < 0.05
            c4 = o["est"] < r["band"][0] or o["est"] > r["band"][1]
            r["pass"] = bool(c1 and c2 and c3 and c4)
            if r["pass"]:
                passed.append(f"{r['tid']} ({o['est']:+.3f}; null {r['nmean']:+.3f})")
        detail[lab] = rows
        out.append(f"| {lab} | {len(passed)}: " + ", ".join(passed) + " |")
    keys = ["Q1_F2", "Q1_F3", "Q1_F5", "Q1_ZP1.5", "Q3_DB2.0", "Q4a_NR7", "Q6_F3"]
    out += ["", "| test | " + " | ".join(f"without {lab}" for lab, _ in variants[1:]) + " |",
            "|---|" + "---|" * (len(variants) - 1)]
    for k in keys:
        cells = []
        for lab, _ in variants[1:]:
            r = next(x for x in detail[lab] if x["tid"] == k)
            cells.append(f"{r['OOS']['est']:+.3f} [{r['OOS']['lo']:+.3f}, {r['OOS']['hi']:+.3f}] "
                         f"band [{r['band'][0]:+.3f}, {r['band'][1]:+.3f}] {'PASS' if r['pass'] else 'no'}")
        out.append(f"| {k} | " + " | ".join(cells) + " |")
    # full table for the non-BTC pool (index futures + CL)
    out += ["", "Pool without BTC_1h (NQ, ES, YM, RTY, CL), every primary test:", "",
            "| test | IS est | OOS est [CI] | Holm (within question) | null mean | null band | pass |",
            "|---|---|---|---|---|---|---|"]
    for r in detail["BTC_1h"]:
        o = r["OOS"]
        out.append(f"| {r['tid']} | {r['IS']['est']:+.3f} | {o['est']:+.3f} [{o['lo']:+.3f}, {o['hi']:+.3f}] | "
                   f"{r['holm']:.3g} | {r['nmean']:+.3f} | [{r['band'][0]:+.3f}, {r['band'][1]:+.3f}] | "
                   f"{'PASS' if r['pass'] else 'no'} |")
    # per-dataset OOS estimate vs that dataset's own 20-copy null (Q1 and the Q6 hit-rate frame is secondary)
    out += ["", "Per-dataset OOS estimate vs the same dataset's own sign-flip null (mean, 2.5-97.5%):", "",
            "| test | " + " | ".join(L.FAM_1H) + " |", "|---|" + "---|" * len(L.FAM_1H)]
    for k in ["Q1_F2", "Q1_F3", "Q1_F5", "Q1_ZP1.5", "Q3_DB2.0", "Q4a_NR7"]:
        tid, fam, kind, fr, col = next(x for x in R.PRIMARY if x[0] == k)
        cells = []
        for n in L.FAM_1H:
            d = FR[n][fr]
            v = d[d.sp == 1][col].dropna()
            nv = np.array([R.pooled_from_suff([dd[n]])[k] for _, dd in sorted(by_seed.items())])
            lo, hi = np.nanpercentile(nv, [2.5, 97.5])
            flag = "below" if v.mean() < lo else ("above" if v.mean() > hi else "inside")
            cells.append(f"{v.mean():+.3f} vs {np.nanmean(nv):+.3f} [{lo:+.3f}, {hi:+.3f}] {flag}")
        out.append(f"| {k} | " + " | ".join(cells) + " |")
    # the same non-BTC pool on the repaired 1h data (A11.1 frames v2 for ES/YM/RTY/CL; NQ identical)
    FR2 = dict(FR)
    for n in ["ES_1h", "YM_1h", "RTY_1h", "CL_1h"]:
        FR2[n] = pickle.load(open(os.path.join(OUT, f"frames_v2_{n}.pkl"), "rb"))
    names = [n for n in L.FAM_1H if n != "BTC_1h"]
    out += ["", "Pool without BTC_1h on the repaired data (v2), tests that pass or nearly pass above:", "",
            "| test | IS est [CI] | OOS est [CI] |", "|---|---|---|"]
    for k in ["Q1_F2", "Q1_F3", "Q1_F5", "Q1_ZP1.5", "Q1_ZP3", "Q2_F3_wick", "Q2_ZA1.5_close", "Q6_F3", "Q6_F5",
              "Q6_ZA3", "Q6_HTF", "Q5_PD_F3"]:
        tid, fam, kind, fr, col = next(x for x in R.PRIMARY if x[0] == k)
        df = pd.concat([FR2[n][fr] for n in names], ignore_index=True)
        if kind == "mean":
            a = L.boot_mean(df[df.sp == 0], col, Lb=4, reps=1000); b = L.boot_mean(df[df.sp == 1], col, Lb=4, reps=1000)
        else:
            a = L.boot_slope(df[df.sp == 0], col[0], col[1], Lb=4, reps=1000)
            b = L.boot_slope(df[df.sp == 1], col[0], col[1], Lb=4, reps=1000)
        out.append(f"| {k} | {L.fmt(a)} | {L.fmt(b)} |")
    txt = "\n".join(out)
    open(os.path.join(OUT, "r10_lomo.md"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
