# R10 red-team (E6): re-derive the headline statistics from the pipeline's event / placebo frames (out/E_<tf>.pkl,
# out/P_<tf>.pkl) with an independently written moving-block day bootstrap (own code, seed 2026), then stress them:
#   (1) T4: real-minus-placebo continuation excess per subtype x split (X = 1) and the A.8 decision;
#   (2) block-length sensitivity (2 / 5 / 10 trading days) of the cells the report calls significant;
#   (3) placebo clustering by the placebo's OWN date (the pipeline clusters placebos on the paired real event's date);
#   (4) exclusion of events touched by contract-interleaving "island" bars (r10_islands.py);
#   (5) the 124 pre-registered p-values: Holm within families, BH across all (recount from res_<tf>.json);
#   (6) T3 point estimates (N, p, K, M) recomputed from the frames; M coverage (q80 vs q80 + 1).
# Output: out/r10/stats.txt
import json, pickle, sys
import numpy as np, pandas as pd
from scipy.stats import norm

OUT = "/home/user/m/apex/validation/python/experiments/E6_sweep_lifecycle/out/"
TFS = ("1h", "15m", "5m")
DS = {"1h": ["ES", "NQ", "YM", "RTY", "CL", "NQL", "BTC"], "15m": ["NQL", "ES", "NQ", "YM", "RTY", "CL"],
      "5m": ["NQL", "ES", "NQ", "YM", "RTY", "CL", "6E", "6B"]}
SUBS = ["WP", "SR", "UR", "LR", "BA", "FB", "AH"]
lines = []
P_ = lambda *a: (lines.append(" ".join(str(x) for x in a)), print(" ".join(str(x) for x in a), flush=True))


class MB:
    """Moving-block bootstrap over sorted unique dates; M[r, d] = multiplicity of date d in replicate r."""

    def __init__(self, dates, block, nrep=1000, seed=2026):
        self.ud = np.unique(np.asarray(dates))
        nd = len(self.ud)
        rng = np.random.default_rng(seed)
        nb = int(np.ceil(nd / block))
        self.M = np.zeros((nrep, nd))
        for r in range(nrep):
            st = rng.integers(0, nd - block + 1, nb)
            idx = (st[:, None] + np.arange(block)[None, :]).ravel()[:nd]
            self.M[r] = np.bincount(idx, minlength=nd)

    def tot(self, dates, v):
        i = np.searchsorted(self.ud, np.asarray(dates))
        a = np.bincount(i, weights=np.asarray(v, float), minlength=len(self.ud))
        return a.sum(), self.M @ a


def excess(B, dates, code, g, w):
    dec = np.isin(code, (1, -1)).astype(float)
    a, ab = B.tot(dates, (code == 1) * dec * w)
    gg, gb = B.tot(dates, np.nan_to_num(g) * dec * w)
    n, nb = B.tot(dates, dec * w)
    return (a - gg) / n, (ab - gb) / np.maximum(nb, 1e-12), int(dec.sum())


def mask(D, s_):
    if s_ in ("WP", "SR", "UR"):
        return (D["sub"] == s_).values, "C1"
    if s_ in ("LR", "BA"):
        return (D["sub2"] == s_).values, "C2"
    return (D["sub3"] == s_).values, "C3"


def holm(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p)
    adj = np.empty(m); run = 0.0
    for i, j in enumerate(o):
        run = max(run, (m - i) * p[j]); adj[j] = min(1.0, run)
    return adj


def bh(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p)
    adj = np.empty(m); run = 1.0
    for i in range(m - 1, -1, -1):
        j = o[i]; run = min(run, p[j] * m / (i + 1)); adj[j] = run
    return adj


isl = pickle.load(open(OUT + "r10/islands.pkl", "rb"))
for tf in TFS:
    E = pd.read_pickle(OUT + f"E_{tf}.pkl"); PL = pd.read_pickle(OUT + f"P_{tf}.pkl")
    R = json.load(open(OUT + f"res_{tf}.json"))
    alld = np.unique(np.concatenate([pickle.load(open(OUT + f"obj_{nm}_{tf}.pkl", "rb"))["bars"]["dates"] for nm in DS[tf]]))
    base_block = 1 if tf == "5m" else 2
    Bs = {b: MB(alld, b) for b in sorted({base_block, 5, 10})}
    # island flags on real events and their placebos
    E["island"] = False
    for nm in DS[tf]:
        f = isl[(nm, tf)]["ev_span_island"]
        E.loc[E.ds == nm, "island"] = f
    PL["island_real"] = E.island.values[PL.eid_real.values]
    P_(f"\n===== {tf}: events {len(E)} placebos {len(PL)}; island-touched real events {int(E.island.sum())}")
    # (1) T4 placebo contrast and A.8 decision, base block; (2) block sensitivity; (3) own-date clustering; (4) islands
    a8 = []
    pv_tf = {}
    for s_ in SUBS:
        row = {}
        for spl, sp in (("IS", 0), ("OOS", 1)):
            e = E[(E.split == sp)]; p = PL[PL.split_real == sp]
            me, col = mask(e, s_); mp, _ = mask(p, s_)
            me = me & (e.nmatch.values > 0)
            ce, ge = e[f"code_{col}_1.0"].values[me], e[f"g_{col}_1.0"].values[me]
            cp, gp = p[f"code_{col}_1.0"].values[mp], p[f"g_{col}_1.0"].values[mp]
            res = {}
            for b, B in Bs.items():
                xr, xrb, nr = excess(B, e.date.values[me], ce, ge, np.ones(me.sum()))
                xp, xpb, npl = excess(B, p.date_pair.values[mp], cp, gp, p.w.values[mp])
                d, db = xr - xp, xrb - xpb
                res[b] = (d, np.percentile(db, [2.5, 97.5]), 2 * norm.sf(abs(d) / np.std(db)), nr, npl)
            # own-date clustering of placebos (base block)
            B = Bs[base_block]
            xr, xrb, _ = excess(B, e.date.values[me], ce, ge, np.ones(me.sum()))
            xp2, xpb2, _ = excess(B, p.date.values[mp], cp, gp, p.w.values[mp])
            d2 = xr - xp2; p_own = 2 * norm.sf(abs(d2) / np.std(xrb - xpb2))
            # island exclusion (base block)
            ke = me & (~e.island.values); kp = mp & (~p.island_real.values)
            xr3, xrb3, _ = excess(B, e.date.values[ke], e[f"code_{col}_1.0"].values[ke], e[f"g_{col}_1.0"].values[ke], np.ones(ke.sum()))
            xp3, xpb3, _ = excess(B, p.date_pair.values[kp], p[f"code_{col}_1.0"].values[kp], p[f"g_{col}_1.0"].values[kp], p.w.values[kp])
            d3 = xr3 - xp3; p3 = 2 * norm.sf(abs(d3) / np.std(xrb3 - xpb3))
            pipe = R["outcomes"].get(f"{s_}|{spl}|X1.0", {})
            row[spl] = res[base_block]
            pv_tf[(s_, spl)] = res[base_block][2]
            P_(f"  {s_:2s} {spl:3s} n {res[base_block][3]:5d}/{res[base_block][4]:5d} | Δ {100 * res[base_block][0]:+.2f} "
               f"[{100 * res[base_block][1][0]:+.1f},{100 * res[base_block][1][1]:+.1f}] p {res[base_block][2]:.3f} "
               f"(pipeline Δ {100 * pipe.get('diff_excess', np.nan):+.2f} p {pipe.get('diff_excess_p', np.nan):.3f}) | "
               + " ".join(f"block{b}: p {res[b][2]:.3f}" for b in Bs if b != base_block)
               + f" | placebo own-date p {p_own:.3f} | no-island Δ {100 * d3:+.2f} p {p3:.3f}")
        a8.append((s_, row))
    for spl in ("IS", "OOS"):
        ps = [pv_tf[(s_, spl)] for s_ in SUBS]
        h = holm(ps)
        P_(f"  Holm (7 subtypes) {spl}: " + " ".join(f"{s_} {hh:.3f}" for s_, hh in zip(SUBS, h)))
        if spl == "OOS":
            hO = dict(zip(SUBS, h))
    passed = [s_ for s_, row in a8 if abs(row["OOS"][0]) >= 0.02 and hO[s_] < 0.05 and np.sign(row["OOS"][0]) == np.sign(row["IS"][0])]
    P_(f"  A.8 pass on {tf}: {passed if passed else 'none'}")
    # (6) T3 point estimates from the frames (IS), and M coverage
    ei = E[(E.split == 0) & (~E.gap)]
    q = ei[(ei.navail >= 20) & (ei.first_in >= 0) & (ei.first_in <= 19)].first_in.values
    Nq = int(np.quantile(q, 0.8, method="inverted_cdf")) + 1
    rec = ei[(ei.navail >= Nq) & (ei.first_in >= 0) & (ei.first_in < Nq)]
    z = ei[np.isfinite(ei.z20)]
    J = [((z.c0 >= k)[z.z20 == 1].mean() - (z.c0 >= k)[z.z20 == 0].mean()) for k in range(1, 7)]
    out = {}
    for K in (6, 3):
        acc = ei[(ei.c0 >= K) & (ei.navail >= K + 20)]
        ttf = (acc.c0 - K + 1).values; fl = (~acc.cens.values) & (ttf <= 20)
        q80 = int(np.quantile(ttf[fl], 0.8, method="inverted_cdf"))
        cov = lambda Mw: float((ttf[fl] <= Mw).mean())
        out[K] = (q80, q80 + 1, cov(q80), cov(q80 + 1))
    P_(f"  T3 from frames (IS): N {Nq} (pipeline {R['params']['N']}); p {np.median(rec.mp_rec):.4f} (pipeline {R['params']['p']:.4f}; "
       f"pooled sample median, the pipeline interpolates a 0.005-ATR histogram); J c0>=1..6 {[round(x, 3) for x in J]} -> K {int(np.argmax(J)) + 1}")
    for K, (q80, M, c1, c2) in out.items():
        P_(f"  K={K}: q80(time to failure, 1-based) = {q80} -> M = q80+1 = {M}; share of failures (<=20) covered by "
           f"q80 window {100 * c1:.1f}%, by M {100 * c2:.1f}%")

# (5) multiple testing recount from the pipeline's res json
allp = []
for tf in TFS:
    allp += [tuple(x) for x in json.load(open(OUT + f"res_{tf}.json"))["pvals"]]
names = [a for a, _ in allp]; ps = np.array([b for _, b in allp], float)
fams = {}
for i, nm in enumerate(names):
    pt = nm.split("|")
    if pt[1] in ("placebo", "geometry"):
        fam = f"{pt[0]}|{pt[1]}|{pt[3]}"
    elif pt[1] == "WPvsSR":
        fam = f"WPvsSR|{pt[2]}"        # pooled across TFs, as in summarize.py
    else:
        fam = "|".join(pt[:3])
    fams.setdefault(fam, []).append(i)
H = np.full(len(ps), np.nan)
for f, idx in fams.items():
    H[idx] = holm(ps[idx])
Q = bh(ps)
P_(f"\n===== multiple testing: {len(ps)} p-values, {len(fams)} families; BH q<0.05: {int((Q < 0.05).sum())}; "
   f"Holm<0.05: {int((H < 0.05).sum())}")
for i in np.argsort(ps)[:16]:
    P_(f"  {names[i]:42s} p {ps[i]:.4f} Holm {H[i]:.4f} BH {Q[i]:.4f}")
pl = [i for i, nm in enumerate(names) if "|placebo|" in nm]
P_(f"  real-vs-placebo: {len(pl)} p-values; min Holm {np.nanmin(H[pl]):.3f}; min BH {np.nanmin(Q[pl]):.3f}")
open(OUT + "r10/stats.txt", "w").write("\n".join(lines) + "\n")
