"""E8 Part 1, post-hoc robustness check (Part C, NOT pre-registered; written after reading out/p1_results.txt and
out/p1_diag_tod.txt).

Why: the pre-registered reach baseline stratifies by 8 three-hour ET blocks x lvr terciles. The diagnostic
(e8_p1_diag_tod.py) shows +/-10 pp swings of the edge INSIDE a block that are shared by every level type, swing
pivots included (e.g. 10:30-12:00 ET: all types -7 to -14 pp on NQL 5m). Level types are live at different times of
day, so a coarse clock can create or hide apparent type effects. This script re-scores the SAME events (same y, same
d, same split) against a finer clock and re-runs the P1a type table and the P1b hierarchy contrasts.

Clock used per dataset x TF x H (decided by IS sample size only, never by outcomes):
  'hour x lvr'  24 ET hours x lvr terciles, if every cell has >= 100 IS bars;
  'hour'        24 ET hours, if every hour has >= 100 IS bars;
  'block'       the pre-registered 3-hour blocks x terciles otherwise (no change).
Everything else (IS-only fit, strict excursion > d, bootstrap, block length, Holm family) is as pre-registered.

Outputs: out/p1_robust_hourly.txt, out/p1_robust_hourly.csv.
"""
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e8data as D  # noqa: E402
import e8_p1_levels as P  # noqa: E402
from apexstats import holm  # noqa: E402

OUT = D.OUT
GROUPS = {"NQL": ["NQL"], "CME1m": ["ES", "NQ", "YM", "RTY", "CL"],
          "CME1h": ["ES_1h", "NQ_1h", "YM_1h", "RTY_1h", "CL_1h"], "BTC1h": ["BTC_1h"]}
TFS = {"NQL": [5, 15, 60], "CME1m": [5, 15, 60], "CME1h": [60], "BTC1h": [60]}
MIN_CELL = 100


def hourly_p0(ds, tf):
    base, dec, info = P.load(ds, tf)
    hour = pd.to_datetime(dec.ts_et).dt.hour.values.astype(int)
    E = pd.read_parquet(os.path.join(OUT, f"p1_events_{ds}_{tf}.parquet"))
    outs, used = [], []
    for H in P.HS:
        F = P.decision_frame(dec, H, info)
        m = F["valid"] & (F["split"] == "IS")
        cuts = np.nanpercentile(F["lvr"][m], [100 / 3, 200 / 3])
        terc = np.digitize(F["lvr"], cuts)
        cand = [("hour x lvr", hour * 3 + terc, 72), ("hour", hour, 24), ("block", F["blk"] * 3 + terc, 24)]
        for name, strat, ns in cand:
            counts = np.bincount(strat[m], minlength=ns)
            present = counts[counts > 0]
            if name == "block" or (len(present) and present.min() >= MIN_CELL):
                break
        tabs = {s: (np.sort(F["u_up"][m & (strat == s)]), np.sort(F["u_dn"][m & (strat == s)])) for s in range(ns)}
        e = E[E.H == H].copy()
        e["p0h"] = P.p0_of(strat[e.t.values], e.side.values, e.d.values, tabs)
        e["edge_h"] = e.y - e.p0h
        e["hour"] = hour[e.t.values]
        outs.append(e)
        used.append(dict(ds=ds, tf=tf, H=H, clock=name, min_cell=int(present.min()) if len(present) else 0))
    return pd.concat(outs, ignore_index=True), used


def with_ses(E):
    s = E[E.type.isin(P.SES)].copy()
    s["type"] = "SES"
    return pd.concat([E, s], ignore_index=True)


def main():
    lines = []

    def Pr(s=""):
        print(s, flush=True)
        lines.append(s)

    rows, boots, used_all = [], {}, []
    for g, dss in GROUPS.items():
        for tf in TFS[g]:
            fr = []
            for ds in dss:
                f = os.path.join(OUT, f"p1_events_{ds}_{tf}.parquet")
                if not os.path.exists(f):
                    continue
                e, used = hourly_p0(ds, tf)
                fr.append(e)
                used_all += used
            E = pd.concat(fr, ignore_index=True)
            for H in P.HS:
                blk = int(np.ceil(H * tf / 1440.0)) + 1
                for split in ("IS", "OOS"):
                    x = with_ses(E[(E.H == H) & (E.split == split)].dropna(subset=["edge_h"]))
                    for col, lab in (("edge_h", "hourly"), ("edge", "prereg")):
                        st, bm, cats = P.boot_cells(x, col, keys=("type",), block=blk)
                        if len(st) == 0:
                            continue
                        st = st.assign(group=g, tf=tf, H=H, split=split, clock=lab)
                        rows.append(st)
                        boots[(g, tf, H, split, lab)] = (bm, cats, st.set_index("key"))
    S = pd.concat(rows, ignore_index=True)
    S.to_csv(os.path.join(OUT, "p1_robust_hourly.csv"), index=False)
    U = pd.DataFrame(used_all)
    Pr("== Clock used per dataset x TF x H (by IS cell size only) ==")
    Pr(U.groupby(["tf", "H", "clock"]).ds.apply(lambda s: ",".join(s)).to_string())

    # P1a re-run, NQL OOS H = 60, Holm over 33
    for H in P.HS:
        fam = S[(S.group == "NQL") & (S.H == H) & (S.split == "OOS") & (S.clock == "hourly") &
                S.key.isin(P.TYPES)].copy()
        fam["holm"] = holm(fam.p.values)[1]
        Pr(f"\n== P1a re-scored with the hourly clock: NQL OOS edge (pp), H = {H}; Holm over {len(fam)} ==")
        isd = S[(S.group == "NQL") & (S.H == H) & (S.split == "IS") & (S.clock == "hourly")].set_index(["key", "tf"])
        for typ in P.TYPES + ["SES"]:
            cells = []
            for tf in (5, 15, 60):
                r = S[(S.group == "NQL") & (S.H == H) & (S.split == "OOS") & (S.clock == "hourly") & (S.key == typ) &
                      (S.tf == tf)]
                if len(r) == 0:
                    continue
                r = r.iloc[0]
                hv = fam[(fam.key == typ) & (fam.tf == tf)].holm
                ri = isd.loc[(typ, tf)] if (typ, tf) in isd.index else None
                cells.append(f"{tf}m {100 * r.est:+.2f} [{100 * r.lo:+.2f},{100 * r.hi:+.2f}]"
                             + (f" Holm={hv.iloc[0]:.2f}" if len(hv) else "")
                             + (f" (IS {100 * ri.est:+.2f})" if ri is not None else ""))
            Pr(f"  {typ:5s} " + " | ".join(cells))
        Pr(f"  Holm-significant: {int((fam.holm < 0.05).sum())} of {len(fam)}")

    # every group, H = 60: hourly vs prereg, OOS
    Pr("\n== OOS edge (pp) by type, H = 60: pre-registered clock -> hourly clock ==")
    for (g, tf), sub in S[(S.H == 60) & (S.split == "OOS")].groupby(["group", "tf"], sort=False):
        a = sub[sub.clock == "prereg"].set_index("key")
        b = sub[sub.clock == "hourly"].set_index("key")
        cells = []
        for k in P.TYPES + ["SES"]:
            if k in a.index and k in b.index:
                star = "*" if (b.loc[k].lo > 0 or b.loc[k].hi < 0) else ""
                cells.append(f"{k} {100 * a.loc[k].est:+.1f}->{100 * b.loc[k].est:+.1f}{star}")
        Pr(f"  {g:5s} {tf:2d}m  " + "  ".join(cells))

    # P1b contrasts, paired, hourly clock
    Pr("\n== P1b contrasts with the hourly clock (pp, paired day-block bootstrap), H = 60 ==")
    from scipy.stats import norm
    hier = []
    for (g, tf, H, split, lab), (bm, cats, st) in boots.items():
        if lab != "hourly" or H != 60:
            continue
        ix = {c: i for i, c in enumerate(cats)}
        for a_, b_ in (("PW", "PD"), ("PD", "SES"), ("PM", "PW"), ("PD", "SW"), ("SES", "SW")):
            if a_ in ix and b_ in ix:
                dd = bm[:, ix[a_]] - bm[:, ix[b_]]
                est = st.loc[a_].est - st.loc[b_].est
                se = dd.std(ddof=1)
                hier.append(dict(group=g, tf=tf, split=split, contrast=f"{a_}-{b_}", est=100 * est,
                                 lo=100 * np.percentile(dd, 2.5), hi=100 * np.percentile(dd, 97.5),
                                 p=2 * (1 - norm.cdf(abs(est) / se)) if se > 0 else np.nan))
    Hh = pd.DataFrame(hier)
    pd.set_option("display.width", 200)
    Pr(Hh.round(3).to_string(index=False))
    nq = Hh[(Hh.group == "NQL") & (Hh.split == "OOS")]
    pwpd = int(((nq.contrast == "PW-PD") & (nq.lo > 0)).sum())
    pdses = int(((nq.contrast == "PD-SES") & (nq.lo > 0)).sum())
    Pr(f"P1b with hourly clock: PW-PD > 0 (CI excl. 0) on {pwpd}/3 NQL TFs; PD-SES > 0 on {pdses}/3 -> "
       f"{'pass' if pwpd >= 2 and pdses >= 2 else 'fail'}")
    with open(os.path.join(OUT, "p1_robust_hourly.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
