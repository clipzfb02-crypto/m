# R10: does the uncertainty of the random-level baseline itself change the H1a / H2 primary tests?
# E3's edge CIs resample the OOS decisions/events but treat the RaceSurface (built from <= 6,000 overlapping IS random
# starts per dataset, or ALL IS bars when fewer exist) as fixed. Here the surface is rebuilt from a moving-block
# bootstrap of IS trading days (3-day blocks; same start rule, same 6,000 cap, same RaceSurface code as E3) and the
# pooled OOS edges are re-scored. Surface SD and event SD are independent (IS starts vs OOS rows), so
# se_total = sqrt(se_event^2 + sd_surface^2).
import sys, math, json
import numpy as np, pandas as pd
from scipy.stats import norm
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E3_dol_hypotheses")
import e3lib as L, common_load as C
import h2 as H2mod
import r10lib as R

NREP = int(sys.argv[1]) if len(sys.argv) > 1 else 30
E3O = L.OUT
h1 = pd.read_pickle(E3O + "h1_rows.pkl")
h2 = pd.read_pickle(E3O + "h2_rows.pkl")
out = []


def log(s):
    print(s, flush=True); out.append(s)


def race_h(tf, name):
    return 552 if tf == "5m" else (48 if name == "BTC" else 46)


def boot_surfaces(df, H, tick, rng, nrep):
    day = df.day.values
    first_bar = np.r_[0, np.flatnonzero(np.diff(day)) + 1]
    oos0 = L.split_days(df)
    is_end = first_bar[oos0]
    cand = np.arange(200, max(201, is_end - H - 1))
    cday = day[cand]
    ud = np.unique(cday)
    by_day = {d: cand[cday == d] for d in ud}
    nb = len(ud); Lb = 3; k = math.ceil(nb / Lb)
    for _ in range(nrep):
        st = rng.integers(0, nb - Lb + 1, size=k)
        days = ud[(st[:, None] + np.arange(Lb)).ravel()]
        s = np.concatenate([by_day[d] for d in days])
        if len(s) > 6000:
            s = rng.choice(s, size=6000, replace=False)
        yield L.RaceSurface(df, np.sort(s), H, tick)


rng = np.random.default_rng(1010)
rep_h1 = {}   # (tf, ev) -> list of per-rep arrays of p_near for the OOS resolved rows (concatenated over datasets)
rep_h2 = {}
for tf, names in (("1h", L.DATASETS_1H), ("5m", L.DATASETS_5M)):
    for nm in names:
        o = C.get(nm, tf); df = o["df"]
        # ---- H1a rows of this dataset
        a = h1[(h1.tf == tf) & (h1.ds == nm) & h1.oos & h1.race.isin([1, -1])]
        b = h2[(h2.tf == tf) & (h2.ds == nm) & (h2.pen == "tick") & h2.oos & h2.race.isin([1, -1]) & h2.cls.isin(["R3", "W"])]
        P1, P2 = [], []
        for S in boot_surfaces(df, race_h(tf, nm), o["tick"], rng, NREP):
            pu = S.p_up_first(a.du.values, a.dd.values)
            P1.append(np.where(a.near_up.values, pu, 1 - pu))
        for S in boot_surfaces(df, 60, o["tick"], rng, NREP):
            pu = np.where(b.side.values > 0, S.p_up_first(b.d_ext.values, b.d_opp.values), S.p_up_first(b.d_opp.values, b.d_ext.values))
            P2.append(np.where(b.side.values > 0, 1 - pu, pu))
        rep_h1[(tf, nm)] = (a, np.array(P1))
        rep_h2[(tf, nm)] = (b, np.array(P2))
        print(tf, nm, "H1 rows", len(a), "H2 rows", len(b), flush=True)

prim = {r["test"]: r for r in json.load(open(E3O + "primary_tests.json"))}
res = []
for tf in ("1h", "5m"):
    names = L.DATASETS_1H if tf == "1h" else L.DATASETS_5M
    for ev in ("E_open", "E_ny"):
        A = pd.concat([rep_h1[(tf, nm)][0] for nm in names])
        Pn = np.concatenate([rep_h1[(tf, nm)][1] for nm in names], axis=1)
        sel = (A.ev == ev).values
        nf = (((A.race == 1) & A.near_up) | ((A.race == -1) & ~A.near_up)).values[sel].astype(float)
        p_e3 = np.where(A.near_up, A.p_up_emp, 1 - A.p_up_emp)[sel]
        blk = A.ds.astype("category").cat.codes.astype("int64").values[sel] * 100000 + A.day.values[sel]
        m, lo, hi, se_ev = L.block_boot_mean(nf - p_e3, blk, block_len=3)
        edges = (nf[None, :] - Pn[:, sel]).mean(1)
        res.append(("H1a", f"{tf} {ev} OOS race edge vs RaceSurface", m, se_ev, edges))
    B = pd.concat([rep_h2[(tf, nm)][0] for nm in names])
    Pr = np.concatenate([rep_h2[(tf, nm)][1] for nm in names], axis=1)
    r3 = (B.cls == "R3").values; w = (B.cls == "W").values
    rev = B.rev.values.astype(float)
    blk = B.ds.astype("category").cat.codes.astype("int64").values * 100000 + B.day.values
    m, lo, hi, se_ev = L.block_boot_mean(rev[r3] - B.p_rev.values[r3], blk[r3], block_len=3)
    res.append(("H2", f"{tf} R3 REV edge vs RaceSurface", m, se_ev, (rev[None, r3] - Pr[:, r3]).mean(1)))
    md, lod, hid, sed = H2mod.joint_boot_diff(rev[r3] - B.p_rev.values[r3], blk[r3], rev[w] - B.p_rev.values[w], blk[w])
    diffs = (rev[None, r3] - Pr[:, r3]).mean(1) - (rev[None, w] - Pr[:, w]).mean(1)
    res.append(("H2", f"{tf} (R3 - W) edge diff", md, sed, diffs))

log(f"Surface bootstrap: {NREP} reps per dataset (3-day IS day blocks, <= 6,000 starts each). Edges in pp.")
log(f"{'family':5s} {'test':40s} {'E3 edge':>8s} {'E3 p':>7s} | {'se_event':>8s} {'sd_surf':>8s} {'mean edge(boot surf)':>20s} {'se_total':>8s} {'p_total':>8s}")
pt = {}
for fam, lab, m, se_ev, edges in res:
    sd = edges.std(ddof=1)
    se_t = math.sqrt(se_ev ** 2 + sd ** 2)
    p_t = 2 * (1 - norm.cdf(abs(m / se_t)))
    pt[lab] = (fam, p_t)
    e3p = prim[lab]["p"]
    log(f"{fam:5s} {lab:40s} {100*m:+8.2f} {e3p:7.4f} | {100*se_ev:8.2f} {100*sd:8.2f} {100*edges.mean():+20.2f} {100*se_t:8.2f} {p_t:8.4f}")
for fam in ("H1a", "H2"):
    labs = [k for k, v in pt.items() if v[0] == fam]
    adj = L.holm([pt[k][1] for k in labs])
    log(f"  Holm within {fam} (with surface uncertainty): " + "; ".join(f"{k}: {a:.3f}" for k, a in zip(labs, adj)))
open(R.OUT + "r10_surface_unc.txt", "w").write("\n".join(out))
