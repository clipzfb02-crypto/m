"""E8 Part 1 analysis: reads out/p1_events_*.parquet and out/p1_races_*.parquet written by e8_p1_levels.py and
computes the pre-registered statistics (A.2): per-type reach edges (P1a, Holm over 11 types x 3 TFs on NQL OOS,
H = 60), the hierarchy contrasts PW - PD, PD - SES, PM - PW with a paired day-block bootstrap (P1b), and the race
(P1c): nearer-first edge vs the IS race surface and typed first-reach edges (Holm over 11 x 3).
Everything else printed (H = 12, other datasets, per side, distance bins, geometry baseline) is reported alongside.
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e8data as D  # noqa: E402
import e8_p1_levels as P  # noqa: E402
from apexstats import holm, benjamini_hochberg, wilson_ci  # noqa: E402

OUT = D.OUT
GROUPS = {"NQL": ["NQL"], "CME1m": ["ES", "NQ", "YM", "RTY", "CL"], "CME1h": ["ES_1h", "NQ_1h", "YM_1h", "RTY_1h",
                                                                             "CL_1h"], "BTC1h": ["BTC_1h"]}
TFS = {"NQL": [5, 15, 60], "CME1m": [5, 15, 60], "CME1h": [60], "BTC1h": [60]}
TYPES = P.TYPES
EXT = TYPES + ["SES"]


def block_for(tf, H):
    return int(np.ceil(H * tf / 1440.0)) + 1


def load_events(dss, tf):
    fr = []
    for ds in dss:
        f = os.path.join(OUT, f"p1_events_{ds}_{tf}.parquet")
        if os.path.exists(f):
            fr.append(pd.read_parquet(f))
    return pd.concat(fr, ignore_index=True) if fr else pd.DataFrame()


def load_races(dss, tf):
    fr = []
    for ds in dss:
        f = os.path.join(OUT, f"p1_races_{ds}_{tf}.parquet")
        if os.path.exists(f):
            fr.append(pd.read_parquet(f))
    return pd.concat(fr, ignore_index=True) if fr else pd.DataFrame()


def with_ses(E):
    s = E[E.type.isin(P.SES)].copy()
    s["type"] = "SES"
    return pd.concat([E, s], ignore_index=True)


def reach_stats(E, block):
    """per type (incl. SES): n, y, p0, edge with CI; returns stats and the bootstrap matrix (paired across types)."""
    E = with_ses(E.dropna(subset=["edge"]))
    st, bm, cats = P.boot_cells(E, "edge", keys=("type",), block=block)
    if len(st) == 0:
        return st, None, None
    g = E.groupby("type").agg(y=("y", "mean"), p0=("p0", "mean"), dmed=("d", "median"))
    st = st.merge(g, left_on="key", right_index=True)
    return st, bm, cats


def race_rows(R):
    R = R[R.res.isin(["up", "dn"])].copy()
    R["y_up"] = (R.res == "up").astype(float)
    near_up = R.d_up < R.d_dn
    tie = np.isclose(R.d_up, R.d_dn)
    R = R[~tie]
    near_up = near_up[~tie]
    R["y_near"] = np.where(near_up, R.y_up, 1 - R.y_up)
    R["p_near"] = np.where(near_up, R.p_up, 1 - R.p_up)
    R["geo_near"] = np.where(near_up, R.d_dn / (R.d_up + R.d_dn), R.d_up / (R.d_up + R.d_dn))
    R["e_near"] = R.y_near - R.p_near
    R["e_geo"] = R.y_near - R.geo_near
    rows = []
    for side, col, ycol in (("up", "types_up", "y_up"), ("dn", "types_dn", None)):
        for typ in TYPES:
            m = R[col].str.split("|").apply(lambda s, t=typ: t in s)
            sub = R[m]
            if side == "up":
                e = sub.y_up - sub.p_up
            else:
                e = (1 - sub.y_up) - (1 - sub.p_up)
            rows.append(pd.DataFrame({"type": typ, "day": sub.day.values, "e": e.values, "side": side}))
    T = pd.concat(rows, ignore_index=True)
    return R, T


def fmt(st, key, scale=100.0):
    r = st[st.key == key]
    if len(r) == 0:
        return "n/a"
    r = r.iloc[0]
    return f"{scale * r.est:+.2f} [{scale * r.lo:+.2f}, {scale * r.hi:+.2f}] n={r.n}"


def main():
    lines = []

    def Pr(s=""):
        print(s, flush=True)
        lines.append(s)

    meta = pd.read_csv(os.path.join(OUT, "p1_meta.csv"))
    Pr("== Datasets (decision bars, valid bars, days, IS days, OOS start, events, races) ==")
    Pr(meta.to_string(index=False))
    allrows = []
    boots = {}
    racest = []
    typed = []
    for gname, dss in GROUPS.items():
        for tf in TFS[gname]:
            E = load_events(dss, tf)
            R = load_races(dss, tf)
            if len(E) == 0:
                continue
            for H in P.HS:
                blk = block_for(tf, H)
                for split in ("IS", "OOS"):
                    e = E[(E.H == H) & (E.split == split)]
                    st, bm, cats = reach_stats(e, blk)
                    if len(st) == 0:
                        continue
                    st = st.assign(group=gname, tf=tf, H=H, split=split)
                    allrows.append(st)
                    boots[(gname, tf, H, split)] = (bm, cats)
                    # per side
                    for sd, lab in ((1, "high"), (-1, "low")):
                        s2, _, _ = reach_stats(e[e.side == sd], blk)
                        if len(s2):
                            allrows.append(s2.assign(group=gname, tf=tf, H=H, split=split, key=s2.key + ":" + lab))
                    # race
                    r = R[(R.H == H) & (R.split == split)] if len(R) else R
                    if len(r):
                        cnt = r.res.value_counts().to_dict()
                        RR, T = race_rows(r)
                        s_near, _, _ = P.boot_cells(RR.assign(k="near"), "e_near", keys=("k",), block=blk)
                        s_geo, _, _ = P.boot_cells(RR.assign(k="near"), "e_geo", keys=("k",), block=blk)
                        racest.append(dict(group=gname, tf=tf, H=H, split=split, races=len(r), **cnt,
                                           resolved=len(RR), near_rate=RR.y_near.mean(), surface=RR.p_near.mean(),
                                           geometry=RR.geo_near.mean(),
                                           edge=s_near.est.iloc[0] if len(s_near) else np.nan,
                                           lo=s_near.lo.iloc[0] if len(s_near) else np.nan,
                                           hi=s_near.hi.iloc[0] if len(s_near) else np.nan,
                                           p=s_near.p.iloc[0] if len(s_near) else np.nan,
                                           edge_geo=s_geo.est.iloc[0] if len(s_geo) else np.nan,
                                           lo_geo=s_geo.lo.iloc[0] if len(s_geo) else np.nan,
                                           hi_geo=s_geo.hi.iloc[0] if len(s_geo) else np.nan))
                        st_t, _, _ = P.boot_cells(T, "e", keys=("type",), block=blk)
                        if len(st_t):
                            typed.append(st_t.assign(group=gname, tf=tf, H=H, split=split))
    S = pd.concat(allrows, ignore_index=True)
    S.to_csv(os.path.join(OUT, "p1_reach_stats.csv"), index=False)
    RS = pd.DataFrame(racest)
    RS.to_csv(os.path.join(OUT, "p1_race_stats.csv"), index=False)
    TT = pd.concat(typed, ignore_index=True)
    TT.to_csv(os.path.join(OUT, "p1_race_typed.csv"), index=False)

    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 600)
    pd.set_option("display.max_columns", 40)

    # ---------------- P1a
    Pr("\n== P1a: reach edge (pp) by type, NQL, H = 60 ==")
    fam = S[(S.group == "NQL") & (S.H == 60) & (S.split == "OOS") & S.key.isin(TYPES)].copy()
    fam["holm"] = holm(fam.p.values)[1]
    fam["bh"] = benjamini_hochberg(fam.p.values)[1]
    S.loc[fam.index, "holm"] = fam.holm
    isd = S[(S.group == "NQL") & (S.H == 60) & (S.split == "IS")].set_index(["key", "tf"])
    cme = S[(S.group == "CME1m") & (S.H == 60) & (S.split == "OOS") & (S.tf == 5)].set_index("key")
    verdict = []
    for typ in TYPES:
        f = fam[fam.key == typ].set_index("tf")
        cells = []
        for tf in (5, 15, 60):
            if tf not in f.index:
                cells.append(f"{tf}m: n/a")
                continue
            r = f.loc[tf]
            ri = isd.loc[(typ, tf)] if (typ, tf) in isd.index else None
            cells.append(f"{tf}m OOS {100 * r.est:+.2f} [{100 * r.lo:+.2f}, {100 * r.hi:+.2f}] n={r.n} p={r.p:.3g} "
                         f"Holm={r.holm:.3g} | IS {100 * ri.est:+.2f} [{100 * ri.lo:+.2f}, {100 * ri.hi:+.2f}]"
                         if ri is not None else "")
        Pr(f"  {typ:5s} " + "\n        ".join(cells))
        # pass rule
        sig = f[(f.lo > 0) | (f.hi < 0)]
        signs = np.sign(sig.est)
        best = None
        for sgn in (1, -1):
            tfs = [tf for tf in sig.index if np.sign(sig.loc[tf].est) == sgn and (typ, tf) in isd.index and
                   np.sign(isd.loc[(typ, tf)].est) == sgn]
            if len(tfs) >= 2 and (f.loc[tfs].holm < 0.05).any():
                best = (sgn, tfs)
        rep = cme.loc[typ].est if typ in cme.index else np.nan
        passed = best is not None and np.sign(rep) == best[0]
        verdict.append(dict(type=typ, passed=passed, sign=None if best is None else int(best[0]),
                            tfs=None if best is None else best[1], cme1m_5m_oos=rep))
        Pr(f"        -> pass={passed} (CME1m 5m OOS replication edge {100 * rep:+.2f})")
    V = pd.DataFrame(verdict)
    Pr("P1a verdicts: " + ", ".join(f"{r.type}={'PASS' if r.passed else 'fail'}" for _, r in V.iterrows()))
    n_sig_holm = int((fam.holm < 0.05).sum())
    Pr(f"Holm-significant cells in the 33-test family: {n_sig_holm}; BH q<0.05: {int((fam.bh < 0.05).sum())}")
    Pr(fam[["key", "tf", "n", "y", "p0", "est", "lo", "hi", "p", "holm", "bh"]].assign(
        est=lambda x: 100 * x.est, lo=lambda x: 100 * x.lo, hi=lambda x: 100 * x.hi).round(3).to_string(index=False))

    # ---------------- all groups table
    for H in P.HS:
        Pr(f"\n== Reach edge (pp) by type, every group/TF, H = {H}: IS | OOS ==")
        q = S[(S.H == H) & S.key.isin(EXT)]
        for (g, tf), sub in q.groupby(["group", "tf"], sort=False):
            Pr(f"-- {g} {tf}m")
            a = sub[sub.split == "IS"].set_index("key")
            b = sub[sub.split == "OOS"].set_index("key")
            for k in EXT:
                if k in b.index:
                    ia = a.loc[k] if k in a.index else None
                    bb = b.loc[k]
                    Pr(f"   {k:5s} IS " + (f"{100 * ia.est:+6.2f} [{100 * ia.lo:+6.2f},{100 * ia.hi:+6.2f}] n={ia.n:6d}"
                                           if ia is not None else "   n/a") +
                       f" | OOS y={bb.y:.3f} p0={bb.p0:.3f} edge {100 * bb.est:+6.2f} [{100 * bb.lo:+6.2f},"
                       f"{100 * bb.hi:+6.2f}] n={bb.n:6d} days={bb.days} dmed={bb.dmed:.2f}")

    # ---------------- P1b hierarchy (paired)
    Pr("\n== P1b: hierarchy contrasts at equal distance (edge differences, pp, paired day-block bootstrap) ==")
    hier = []
    for (g, tf, H, split), (bm, cats) in boots.items():
        ix = {c: i for i, c in enumerate(cats)}
        st = S[(S.group == g) & (S.tf == tf) & (S.H == H) & (S.split == split)].set_index("key")
        for a_, b_ in (("PW", "PD"), ("PD", "SES"), ("PM", "PW"), ("PW", "SES"), ("PD", "SW"), ("SES", "SW")):
            if a_ in ix and b_ in ix:
                dd = bm[:, ix[a_]] - bm[:, ix[b_]]
                est = st.loc[a_].est - st.loc[b_].est
                se = dd.std(ddof=1)
                from scipy.stats import norm
                p = 2 * (1 - norm.cdf(abs(est) / se)) if se > 0 else np.nan
                hier.append(dict(group=g, tf=tf, H=H, split=split, contrast=f"{a_}-{b_}", est=100 * est,
                                 lo=100 * np.percentile(dd, 2.5), hi=100 * np.percentile(dd, 97.5), p=p,
                                 n_a=st.loc[a_].n, n_b=st.loc[b_].n))
    HH = pd.DataFrame(hier)
    HH.to_csv(os.path.join(OUT, "p1_hierarchy.csv"), index=False)
    Pr(HH[(HH.H == 60)].round(3).to_string(index=False))
    q = HH[(HH.group == "NQL") & (HH.H == 60) & (HH.split == "OOS")]
    pw_pd = q[q.contrast == "PW-PD"]
    pd_ses = q[q.contrast == "PD-SES"]
    ok1 = int(((pw_pd.lo > 0)).sum())
    ok2 = int(((pd_ses.lo > 0)).sum())
    Pr(f"P1b: PW-PD > 0 with CI excl. 0 on {ok1}/3 NQL TFs; PD-SES > 0 with CI excl. 0 on {ok2}/3 -> "
       f"{'PASS' if ok1 >= 2 and ok2 >= 2 else 'fail'}")
    Pr(f"   reversed: PW-PD < 0 with CI excl. 0 on {int((pw_pd.hi < 0).sum())}/3; PD-SES < 0 on "
       f"{int((pd_ses.hi < 0).sum())}/3")

    # ---------------- distance bins for PD / PW / SES / SW (NQL + CME1h + BTC, OOS, H=60)
    Pr("\n== Edge by distance bin (pp), H = 60, OOS ==")
    bins = [0.25, 0.5, 1, 2, 4, 6.0001]
    for g in GROUPS:
        for tf in TFS[g]:
            E = load_events(GROUPS[g], tf)
            if len(E) == 0:
                continue
            e = with_ses(E[(E.H == 60) & (E.split == "OOS")].dropna(subset=["edge"]))
            e["bin"] = pd.cut(e.d, bins, right=False)
            t = e[e.type.isin(["PD", "PW", "PM", "SES", "SW", "ON", "OR30"])].groupby(["type", "bin"], observed=True).agg(
                n=("edge", "size"), y=("y", "mean"), p0=("p0", "mean"), edge=("edge", "mean"))
            t["edge"] = 100 * t.edge
            Pr(f"-- {g} {tf}m")
            Pr(t.round(3).unstack("bin")["edge"].round(2).to_string())

    # ---------------- by instrument (each dataset alone), H = 60, OOS and IS
    Pr("\n== Reach edge (pp) by instrument and TF, H = 60 (each dataset alone; * = 95% CI excludes 0) ==")
    per = []
    for ds in GROUPS["NQL"] + GROUPS["CME1m"] + GROUPS["CME1h"] + GROUPS["BTC1h"]:
        for tf in ((5, 15, 60) if not ds.endswith("_1h") else (60,)):
            E = load_events([ds], tf)
            if len(E) == 0:
                continue
            for split in ("IS", "OOS"):
                st, _, _ = reach_stats(E[(E.H == 60) & (E.split == split)], block_for(tf, 60))
                if len(st):
                    per.append(st.assign(ds=ds, tf=tf, split=split))
    PP = pd.concat(per, ignore_index=True)
    PP.to_csv(os.path.join(OUT, "p1_reach_by_instrument.csv"), index=False)
    PP["cell"] = PP.apply(lambda r: f"{100 * r.est:+.1f}{'*' if (r.lo > 0 or r.hi < 0) else ''}", axis=1)
    for split in ("IS", "OOS"):
        Pr(f"-- {split}")
        Pr(PP[PP.split == split].pivot_table(index=["ds", "tf"], columns="key", values="cell", aggfunc="first")
           .reindex(columns=EXT).fillna("").to_string())
    Pr("-- OOS n per cell")
    Pr(PP[PP.split == "OOS"].pivot_table(index=["ds", "tf"], columns="key", values="n", aggfunc="first")
       .reindex(columns=EXT).fillna(0).astype(int).to_string())

    # ---------------- P1c race
    Pr("\n== P1c: race (nearest live level above vs below, both 0.25-6 ATR) ==")
    Pr(RS.assign(edge=lambda x: 100 * x.edge, lo=lambda x: 100 * x.lo, hi=lambda x: 100 * x.hi,
                 edge_geo=lambda x: 100 * x.edge_geo, lo_geo=lambda x: 100 * x.lo_geo,
                 hi_geo=lambda x: 100 * x.hi_geo).round(4).to_string(index=False))
    q = RS[(RS.group == "NQL") & (RS.H == 60) & (RS.split == "OOS")]
    nz = int(((q.lo > 0) | (q.hi < 0)).sum())
    Pr(f"P1c nearer-first: CI excludes 0 on {nz}/3 NQL TFs (OOS, H = 60) -> {'PASS' if nz >= 2 else 'fail'}")
    Pr("\n== P1c typed first-reach edges (pp), NQL OOS H = 60, Holm over 11 types x 3 TFs ==")
    tq = TT[(TT.group == "NQL") & (TT.H == 60) & (TT.split == "OOS")].copy()
    tq["holm"] = holm(tq.p.values)[1]
    Pr(tq.assign(est=lambda x: 100 * x.est, lo=lambda x: 100 * x.lo, hi=lambda x: 100 * x.hi)[
        ["key", "tf", "n", "est", "lo", "hi", "p", "holm"]].round(3).to_string(index=False))
    Pr(f"Typed race: Holm-significant {int((tq.holm < 0.05).sum())} of {len(tq)}")
    Pr("\n== Typed first-reach edges (pp), other groups, OOS H = 60 ==")
    o = TT[(TT.group != "NQL") & (TT.H == 60) & (TT.split == "OOS")]
    Pr(o.assign(est=lambda x: 100 * x.est, lo=lambda x: 100 * x.lo, hi=lambda x: 100 * x.hi)[
        ["group", "tf", "key", "n", "est", "lo", "hi", "p"]].round(3).to_string(index=False))
    with open(os.path.join(OUT, "p1_results.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    S.to_csv(os.path.join(OUT, "p1_reach_stats.csv"), index=False)


if __name__ == "__main__":
    main()
