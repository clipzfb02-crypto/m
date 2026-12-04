"""R10, second pass (2026-12-04). Independent checks that the first R10 pass (r10_*.py) did not cover.

1. A1-A4 recomputed from the stored frames with independent code: own drift baseline, own 2-parameter logistic
   (Newton-Raphson, not statsmodels), own multinomial block bootstrap with a different seed (2026).
   Block-length sensitivity: the D structure state flips only every 3-5 weeks (report 5.4), so 1-week blocks may
   under-state the dependence of the ALIGNED/rest label. Re-run with 4-week blocks (DAY) and 1-week blocks (SCALP).
   Same for the post-hoc A2 split (BTC / futures).
2. Roll and hole check on NQL (back-adjusted, method undocumented; the data lab reports no roll jumps; NQL was not in
   the first R10 pass's panama set) and on BTC 1h (holes in the Bitstamp file).
3. C2: share of E11's C2 rows that were already in smt_inter's pooled discovery sample, and the pooled estimate
   re-fitted on exactly those rows (does +0.078 = a mix of E11-IS and E11-OOS?).

usage: python r10/r10b_verify.py [A|ROLL|C2|all]   -> r10/out/r10b_*.json
Not pre-registered: robustness checks of a red-team verifier, no new hypothesis.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
MS_D = 86_400_000


def log(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


# ------------------------------------------------------------------------------------------------ 1. A family
def logit2(x, y, it=50):
    """y ~ a + b x by Newton-Raphson (independent of statsmodels)."""
    X = np.c_[np.ones_like(x), x]
    w = np.zeros(2)
    for _ in range(it):
        p = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (y - p)
        Hm = (X * (p * (1 - p))[:, None]).T @ X
        step = np.linalg.solve(Hm, g)
        w += step
        if np.abs(step).max() < 1e-10:
            break
    return w


def lvl(c, r1, r2):
    return np.where((r1 == c) & (r2 == c), 0, np.where((r1 == -c) & (r2 == -c), 2, 1))  # 0 A, 1 M, 2 O


def dir_tab(F, H=12):
    m = (F.c != 0) & F[f"v{H}"] & (F[f"y{H}"] != 0) & F.seg.isin(["IS", "OOS"]) & F.atr.notna()
    D = F.loc[m].copy()
    D["hit"] = (D[f"y{H}"] == D.c).astype(float)
    up = (D[f"y{H}"] > 0).astype(float)
    pu = up.groupby([D.rid, D.seg]).transform("mean")
    D["ex"] = D.hit - np.where(D.c > 0, pu, 1 - pu)
    D["L"] = lvl(D.c.to_numpy(), D.HI_conf.to_numpy(), D.LO_conf.to_numpy())
    return D


def dol_tab(F):
    m = (F.c != 0) & F.race.isin([0, 1]) & F.seg.isin(["IS", "OOS"])
    D = F.loc[m].copy()
    x = np.log(D.d_dn / D.d_up).to_numpy()
    u = (D.race == 1).to_numpy().astype(float)
    pu = np.empty(len(D))
    for rid in D.rid.unique():
        k = (D.rid == rid).to_numpy()
        ki = k & (D.seg == "IS").to_numpy()
        a, b = logit2(x[ki], u[ki])
        pu[k] = 1 / (1 + np.exp(-(a + b * x[k])))
    c = D.c.to_numpy()
    D["hit"] = np.where(c > 0, u, 1 - u)
    D["ex"] = D.hit - np.where(c > 0, pu, 1 - pu)
    D["L"] = lvl(c, D.HI_conf.to_numpy(), D.LO_conf.to_numpy())
    return D


def boot_delta(blk, ex, g1, nboot=2000, seed=2026):
    ub, inv = np.unique(blk, return_inverse=True)
    nb = len(ub)
    S1 = np.bincount(inv[g1], ex[g1], nb); N1 = np.bincount(inv[g1], minlength=nb).astype(float)
    S2 = np.bincount(inv[~g1], ex[~g1], nb); N2 = np.bincount(inv[~g1], minlength=nb).astype(float)
    est = S1.sum() / N1.sum() - S2.sum() / N2.sum()
    W = np.random.default_rng(seed).multinomial(nb, np.full(nb, 1.0 / nb), size=nboot).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        bs = (W @ S1) / (W @ N1) - (W @ S2) / (W @ N2)
    bs = bs[np.isfinite(bs)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    p = max(2 * min((bs <= 0).mean(), (bs >= 0).mean()), 1 / len(bs))
    return dict(est=round(100 * est, 2), lo=round(100 * lo, 2), hi=round(100 * hi, 2), p=round(float(p), 4),
                n1=int(N1.sum()), n2=int(N2.sum()), blocks=int(nb))


def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0.0
    for r, i in enumerate(o):
        run = max(run, (m - r) * ps[i]); adj[i] = min(run, 1.0)
    return adj.round(4).tolist()


def week_of(t):
    return ((t // MS_D) + 3) // 7


def part_A():
    res = {}
    stored = json.load(open(f"{EXP}/out/mtf_L3.json"))
    for hier, f in (("DAY", "frames_DAY_L3.pkl"), ("SCALP", "frames_SCALP_L3.pkl")):
        F = pd.read_pickle(f"{EXP}/out/{f}")
        tabs = {"DIR": dir_tab(F), "DOL": dol_tab(F)}
        for oc, D in tabs.items():
            for seg in ("IS", "OOS"):
                G = D[D.seg == seg]
                t = G.time.to_numpy()
                blocks = {"stored (week / day)": G.blk.to_numpy()}
                if hier == "DAY":
                    blocks["4-week"] = G.blk.to_numpy() // 4
                    blocks["13-week"] = G.blk.to_numpy() // 13
                else:
                    blocks["1-week"] = week_of(t)
                    blocks["4-week"] = week_of(t) // 4
                g1 = (G.L == 0).to_numpy()
                ex = G.ex.to_numpy()
                for bn, b in blocks.items():
                    res[f"{hier}-{oc}|{seg}|{bn}"] = boot_delta(b, ex, g1)
                if hier == "DAY" and oc == "DOL" and seg == "OOS":   # post-hoc split, as e11_posthoc.py
                    for grp, msk in (("BTC", G.rid == "BTC"), ("futures", G.rid != "BTC")):
                        mk = msk.to_numpy()
                        for bn, b in (("week", G.blk.to_numpy()), ("4-week", G.blk.to_numpy() // 4)):
                            res[f"posthoc DAY-DOL {grp}|OOS|{bn}"] = boot_delta(b[mk], ex[mk], g1[mk])
            log(hier, oc, "done")
        del F
    for bn in ("stored (week / day)", "4-week"):
        keys = [f"DAY-DIR|OOS|{bn}", f"DAY-DOL|OOS|{bn}", f"SCALP-DIR|OOS|{bn}", f"SCALP-DOL|OOS|{bn}"]
        res[f"holm|{bn}"] = dict(zip(keys, holm([res[k]["p"] for k in keys])))
    # compare point estimates with the stored primaries
    cmp = {}
    for k in res:
        if k.endswith("|stored (week / day)") and not k.startswith(("holm", "posthoc")):
            h, rest = k.split("-", 1)
            oc, seg = rest.split("|")[:2]
            s = stored[h][oc]["delta_rest"][seg]
            if True:
                cmp[k] = dict(r10b=res[k]["est"], stored=round(100 * s["est"], 2), n_match=(res[k]["n1"] == s["n1"] and res[k]["n2"] == s["n2"]))
    res["compare_with_stored"] = cmp
    json.dump(res, open(f"{OUT}/r10b_A.json", "w"), indent=1)
    for k, v in res.items():
        log(k, v)


# ------------------------------------------------------------------------------------------------ 2. rolls and holes
def part_ROLL():
    import e11lib as E
    res = {}
    for rid, tf in (("NQL", "1h"), ("NQL", "5m"), ("BTC", "1h")):
        df = E.load(rid, tf, start="2019-01-01" if rid == "BTC" else None)
        o, c, h, l, t = (df[k].to_numpy() for k in ("open", "close", "high", "low", "time"))
        a = E.wilder_atr(h, l, c, 14)
        gap = np.r_[np.nan, o[1:] - c[:-1]]
        ga = np.abs(gap) / np.r_[np.nan, a[:-1]]
        dt = np.r_[np.nan, np.diff(t)] / 3_600_000
        top = np.argsort(-np.nan_to_num(ga))[:8]
        res[f"{rid}_{tf}"] = dict(
            n=len(df),
            top_open_gaps_in_ATR=[(str(pd.to_datetime(t[i], unit="ms")), round(float(ga[i]), 2), round(float(dt[i]), 1)) for i in top],
            n_gap_gt_3ATR=int(np.nansum(ga > 3)),
            n_gap_gt_3ATR_within_1h_of_prev_bar=int(np.nansum((ga > 3) & (dt <= (1 if tf == "1h" else 0.1)))),
            holes_gt_3d=[(str(pd.to_datetime(t[i], unit="ms")), round(float(dt[i]) / 24, 1)) for i in np.flatnonzero(dt > 72)][:20],
        )
        log(rid, tf, res[f"{rid}_{tf}"])
        if rid == "NQL" and tf == "1h":
            # largest |open gap| on each quarterly roll Thursday (expiry - 8 d) and expiry Sunday (expiry + 2 d).
            # An unadjusted calendar roll would add about +0.9% (carry) on one of these dates every quarter.
            tt = pd.to_datetime(t, unit="ms"); rel = np.r_[np.nan, (o[1:] / c[:-1] - 1) * 100]
            rr = []
            for y in (2023, 2024, 2025):
                for mo in (3, 6, 9, 12):
                    d15 = pd.Timestamp(y, mo, 15); fri = d15 + pd.Timedelta(days=(4 - d15.weekday()) % 7)
                    for lab, day in (("roll_thu", fri - pd.Timedelta(days=8)), ("expiry_sun", fri + pd.Timedelta(days=2))):
                        ii = np.flatnonzero(((tt >= day) & (tt < day + pd.Timedelta(days=1))))
                        if len(ii):
                            j = ii[np.nanargmax(np.abs(ga[ii]))]
                            rr.append((lab, str(day.date()), round(float(rel[j]), 3), round(float(ga[j]), 2)))
            res["NQL_1h_roll_dates"] = rr
            res["NQL_1h_roll_dates_share_abs_le_0.4pct"] = round(float(np.mean([abs(x[2]) <= 0.4 for x in rr])), 3)
            log("roll dates", rr)
    json.dump(res, open(f"{OUT}/r10b_roll.json", "w"), indent=1)


# ------------------------------------------------------------------------------------------------ 3. C2 overlap
def part_C2():
    import e11_smt as S
    P = S.prep(S.PANELS["L3H12"])
    res = dict(rows=len(P), by_seg=P.seg.value_counts().to_dict(), sP_by_seg=P.groupby("seg").sP.sum().astype(int).to_dict(),
               share_OOS_of_discovery_rows=round(float((P.seg == "OOS").mean()), 4),
               share_OOS_of_discovery_sP_rows=round(float(P.loc[P.sP == 1, "seg"].eq("OOS").mean()), 4),
               days={tf: [str(np.datetime64(int(g.day.min()), "D")), str(np.datetime64(int(g.day.max()), "D"))] for tf, g in P.groupby("tf")})
    log(res)
    m = S.fit(S.BASE + " + sF + sP + sO", P)
    res["pooled_all_rows"] = {k: S.coef(m, k) for k in ("sF", "sP", "sO")}
    log("pooled", res["pooled_all_rows"])
    json.dump(res, open(f"{OUT}/r10b_c2.json", "w"), indent=1, default=str)


# ------------------------------------------------------------------------------------------------ 4. misc spot checks
def part_MISC():
    res = {}
    # (a) BTC holes: chart rows whose 12-bar DIR window spans > 2x its nominal clock length (DAY 1h, SCALP 5m)
    for hier, f, tfm in (("DAY", "frames_DAY_L3.pkl", 60), ("SCALP", "frames_SCALP_L3.pkl", 5)):
        F = pd.read_pickle(f"{EXP}/out/{f}")
        D = dir_tab(F)
        B = F[F.rid == "BTC"]
        tt = B.time.to_numpy()
        span = np.full(len(tt), np.nan)
        span[:-12] = (tt[12:] - tt[:-12]) / 60_000
        sp = pd.Series(span, index=B.index)
        Db = D[(D.rid == "BTC")]
        bad = sp.reindex(Db.index) > 2 * 12 * tfm
        res[f"{hier}_BTC_dir_rows_spanning_hole"] = dict(IS=int(bad[Db.seg == "IS"].sum()), OOS=int(bad[Db.seg == "OOS"].sum()),
                                                         n_IS=int((Db.seg == "IS").sum()), n_OOS=int((Db.seg == "OOS").sum()))
        G = D[(D.seg == "OOS")]
        keep = ~((G.rid == "BTC") & (sp.reindex(G.index) > 2 * 12 * tfm).fillna(False))
        G2 = G[keep]
        blk = G2.blk.to_numpy() if hier == "DAY" else G2.blk.to_numpy()
        res[f"{hier}-DIR OOS without BTC hole rows"] = boot_delta(blk, G2.ex.to_numpy(), (G2.L == 0).to_numpy())
        if hier == "SCALP":      # per-dataset BTC A3 (report: -2.2 [-3.7, -0.9], BH q 0.026, day blocks)
            Gb = G[G.rid == "BTC"]
            for bn, b in (("day", Gb.blk.to_numpy()), ("1-week", week_of(Gb.time.to_numpy()))):
                res[f"SCALP-DIR-BTC OOS|{bn}"] = boot_delta(b, Gb.ex.to_numpy(), (Gb.L == 0).to_numpy())
        del F, D
        log(hier, "misc done")
    # (b) stored C5 entry for BTC / NQL 1h and the leak-family Holm values
    c5 = json.load(open(f"{EXP}/out/c5.json"))
    rows = c5 if isinstance(c5, list) else c5.get("rows", c5.get("C5", []))
    res["c5_BTC_NQL"] = [{k: r.get(k) for k in ("chart", "ref", "tf", "window", "share_missing", "missing_weekday", "missing_weekend",
                                                  "missing_holiday")} for r in rows if isinstance(r, dict) and r.get("chart") == "BTC"]
    bh = json.load(open(f"{EXP}/out/bh.json"))
    res["bh_families"] = list(bh.keys())
    for k in bh:
        if "leak" in k.lower():
            res[f"bh_{k}"] = [{kk: (round(v, 4) if isinstance(v, float) else v) for kk, v in r.items() if kk in ("k", "est", "p", "p_holm", "q_bh")} for r in bh[k]]
    json.dump(res, open(f"{OUT}/r10b_misc.json", "w"), indent=1, default=str)
    for k, v in res.items():
        log(k, v)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what == "MISC":
        part_MISC()
    if what in ("A", "all"):
        part_A()
    if what in ("ROLL", "all"):
        part_ROLL()
    if what in ("C2", "all"):
        part_C2()
    log("done")
