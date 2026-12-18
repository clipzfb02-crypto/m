"""E7_structure_rules runner. Computes every pre-registered unit-level frame per dataset (section A + A11 of
apex/research/experiments/E7_structure_rules.md) and the sign-flip null.

usage:  python e7run.py real        # primary (E2 loader, guard v1) + repaired (A11.1) frames, descriptives
        python e7run.py null 1h     # 20 sign-flip copies of the 1h family, pooled OOS statistics
        python e7run.py null id     # same for the intraday family (NQ_5m, NQ_15m), per dataset
All features at bar t use bars <= t; pivots enter only from their confirmation bar.
"""
import os
import sys
import pickle
import time
import numpy as np
import pandas as pd
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e7lib as L  # noqa: E402

METH7 = ["F2", "F3", "F5", "ZA1.5", "ZA3", "ZP1.5", "ZP3"]
METH5 = ["F2", "F3", "F5", "ZA1.5", "ZA3"]
RULES = {0: "close", 1: "wick"}
DISP = ["DB1.0", "DB1.5", "DB2.0", "DR90", "DR95", "DCL", "DENG"]
DETS = ["BW", "NR7"]
PDR = ["PD_F3", "PD_F5", "PD_ICT", "PD_ZA3", "PD_N20"]
STATES = ["F3", "F5", "ZA3", "HTF"]
NS = (5, 10, 20)
NSEED = 20

# primary tests: (id, family, kind, frame, column(s))
PRIMARY = []
for m in METH7:
    PRIMARY.append(("Q1_" + m, "Q1", "mean", "Q1_" + m, "D10"))
for m in METH5:
    for r in ("close", "wick"):
        PRIMARY.append((f"Q2_{m}_{r}", "Q2", "mean", f"Q2_{m}_{r}", "ex20"))
for d in DISP:
    PRIMARY.append(("Q3_" + d, "Q3", "mean", "Q3_" + d, "ex20"))
for d in DETS:
    PRIMARY.append(("Q4a_" + d, "Q4", "mean", "Q4_" + d, "wt"))
    PRIMARY.append(("Q4b_" + d, "Q4", "mean", "Q4_" + d, "ex20"))
for r in PDR:
    PRIMARY.append(("Q5_" + r, "Q5", "slope", "Q5_" + r, ("x", "y20")))
for s in STATES:
    PRIMARY.append(("Q6_" + s, "Q6", "mean", "Q6_" + s, "ex20"))
PRIMARY.append(("Q6R_F3", "Q6R", "mean", "Q6R_F3", "exft"))
PRIMARY.append(("A_SCHOCH", "A", "mean", "A_SCHOCH", "exft"))


def segment_et(ts):
    """ET session segment of a bar-open time: 0 Asia 18:00-03:00, 1 London 03:00-09:30, 2 NY 09:30-16:00,
    3 post 16:00-18:00."""
    t = pd.to_datetime(ts)
    m = t.hour * 60 + t.minute
    seg = np.where((m >= 18 * 60) | (m < 3 * 60), 0, np.where(m < 9 * 60 + 30, 1, np.where(m < 16 * 60, 2, 3)))
    return seg


def htf_state(ds, k=4, p=3):
    """F3 close-rule state on k-bar index blocks; at chart bar t the state of the last COMPLETED block."""
    n = ds.n
    nb = n // k
    o = ds.o[: nb * k].reshape(nb, k)[:, 0]
    h = ds.h[: nb * k].reshape(nb, k).max(1)
    l = ds.l[: nb * k].reshape(nb, k).min(1)
    c = ds.c[: nb * k].reshape(nb, k)[:, -1]
    b, cf, pr, ty = L.fractal_pivots(h, l, p)
    oo = np.argsort(cf, kind="stable")
    b, cf, pr, ty = b[oo], cf[oo], pr[oo], ty[oo]
    mh, ml = ty == 1, ty == -1
    st_h = L.structure(h, l, c, cf[mh], pr[mh], cf[ml], pr[ml], 0)[3]
    t = np.arange(n)
    kk = (t + 1) // k - 1
    out = np.zeros(n, np.int64)
    ok = (kk >= 0) & (kk < nb)
    out[ok] = st_h[kk[ok]]
    return out


def analyze(ds, full=True, seed=11):
    F, D = {}, {}
    n = ds.n
    o, h, l, c, atr, sp = ds.o, ds.h, ds.l, ds.c, ds.atr, ds.sp
    elig = sp >= 0
    fmaxH = {N: L.fwd_max(h, N) for N in NS}
    fminL = {N: L.fwd_min(l, N) for N in NS}
    piv = {m: L.pivots(ds, m) for m in METH7}
    sess_elig = len(np.unique(ds.sess[elig]))
    rng = np.random.default_rng(seed)
    pools = {s: np.flatnonzero(sp == s) for s in (0, 1)}

    # ---------------- Q1 pivots
    for m in METH7:
        P = piv[m]
        conf, typ, pr, bar = P["conf"], P["typ"], P["price"], P["bar"]
        cc = np.minimum(conf, n - 1)
        ok = (conf < n) & (sp[cc] >= 0)
        cf, ty, pp, bb = conf[ok], typ[ok], pr[ok], bar[ok]
        s_ = sp[cf]
        d = np.where(ty > 0, pp - c[cf], c[cf] - pp) / atr[cf]
        fr = dict(ds=ds.name, t=cf, day=ds.sess[cf], sp=s_, typ=ty, lag=cf - bb, d=d)
        R = 20
        rb = np.empty((len(cf), R), np.int64)
        for s in (0, 1):
            k = s_ == s
            if k.sum() and len(pools[s]):
                rb[k] = rng.choice(pools[s], size=(k.sum(), R))
        for N in NS:
            S = np.where(ty > 0, fmaxH[N][cf] > pp, fminL[N][cf] < pp).astype(float)
            up = fmaxH[N][rb] > (c[rb] + d[:, None] * atr[rb])
            dn = fminL[N][rb] < (c[rb] - d[:, None] * atr[rb])
            B = np.where(ty[:, None] > 0, up, dn).mean(1)
            fr[f"S{N}"] = S
            fr[f"B{N}"] = B
            fr[f"D{N}"] = S - B
        F["Q1_" + m] = pd.DataFrame(fr)
        if full:
            # descriptive: lag, density, alternation, swing size (pivots whose conf bar is eligible)
            seq_ok = ok
            tyall = typ[seq_ok]; prall = pr[seq_ok]; cfall = conf[seq_ok]
            alt = float(np.mean(tyall[1:] == tyall[:-1])) if len(tyall) > 1 else np.nan
            opp = tyall[1:] != tyall[:-1]
            sw = np.abs(prall[1:] - prall[:-1])[opp] / atr[cfall[1:]][opp]
            D["Q1_" + m] = dict(npiv=int(ok.sum()), lag_mean=float(np.mean(cf - bb)), lag_med=float(np.median(cf - bb)),
                                lag_p90=float(np.percentile(cf - bb, 90)), dens_day=ok.sum() / sess_elig,
                                per100=100.0 * ok.sum() / elig.sum(), alt_viol=alt,
                                swing_mean=float(np.mean(sw)) if len(sw) else np.nan,
                                swing_med=float(np.median(sw)) if len(sw) else np.nan, sessions=sess_elig)
            if ds.ts is not None and ds.name.startswith("NQ"):
                seg = segment_et(ds.ts)
                barsseg = np.bincount(seg[elig], minlength=4)
                pivseg = np.bincount(seg[cf], minlength=4)
                D["Q1seg_" + m] = dict(per100=(100.0 * pivseg / np.maximum(barsseg, 1)).tolist(),
                                       bars=barsseg.tolist(), piv=pivseg.tolist())

    # ---------------- Q2 BOS / CHoCH, close vs wick
    ST = {}
    for m in METH5:
        for rule in (0, 1):
            evdir, evlev, evlab, st, pL, pH, lgH, lgL = L.run_structure(ds, piv[m], rule)
            if rule == 0:
                ST[m] = (st, pL, pH, lgH, lgL)
            idx = np.flatnonzero(evdir != 0)
            dirs = evdir[idx]
            fa, ex = L.false_ext(c, idx, dirs, evlev[idx], 5, rule == 1)
            cu = np.concatenate([[0], np.cumsum(evdir == 1)])
            cd = np.concatenate([[0], np.cumsum(evdir == -1)])
            hi = np.minimum(idx + 11, n)
            opp_up = (cu[hi] - cu[idx + 1]) > 0
            opp_dn = (cd[hi] - cd[idx + 1]) > 0
            flip = np.where(dirs > 0, opp_dn, opp_up).astype(float)
            wonly = ((dirs * (c[idx] - evlev[idx])) <= 0).astype(float)
            extra = dict(lab=evlab[idx], false5=fa.astype(float),
                         ext5=ex.astype(float) if rule == 0 else np.full(len(idx), np.nan),
                         flip10=flip, wickonly=wonly if rule == 1 else np.zeros(len(idx)),
                         gap=dirs * (c[idx] - evlev[idx]) / atr[idx])
            F[f"Q2_{m}_{RULES[rule]}"] = L.event_frame(ds, idx, dirs, extra)
    stF3 = ST["F3"][0]

    # ---------------- Q3 displacement
    body = np.abs(c - o)
    rngb = h - l
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(rngb > 0, body / rngb, 0.0)
        dirc = np.sign(c - o).astype(np.int64)
        cl_dir = np.where(rngb > 0, np.where(dirc > 0, (c - l) / rngb, (h - c) / rngb), 0.0)
    atrp = np.concatenate([[np.nan], atr[:-1]])
    rpct = L.percentrank(rngb.astype(np.float64), 100)
    ratio1 = np.concatenate([[0.0], ratio[:-1]])
    body1 = np.concatenate([[0.0], body[:-1]])
    dir1 = np.concatenate([[0], dirc[:-1]])
    with np.errstate(invalid="ignore"):
        masks = {
            "DB1.0": (body >= 1.0 * atrp) & (ratio >= 0.6),
            "DB1.5": (body >= 1.5 * atrp) & (ratio >= 0.6),
            "DB2.0": (body >= 2.0 * atrp) & (ratio >= 0.6),
            "DR90": (rpct >= 90) & (cl_dir >= 0.75),
            "DR95": (rpct >= 95) & (cl_dir >= 0.75),
            "DCL": (cl_dir >= 0.85) & (rngb >= atrp),
            "DENG": ((body >= 1.2 * atrp) & (ratio >= 0.6)) |
                    ((ratio >= 0.5) & (ratio1 >= 0.5) & (body + body1 >= 1.8 * atrp) & (dir1 == dirc)),
        }
    stprev = np.concatenate([[0], stF3[:-1]])
    for k, mk in masks.items():
        mk = mk & (dirc != 0) & np.isfinite(atrp)
        idx = np.flatnonzero(mk)
        F["Q3_" + k] = L.event_frame(ds, idx, dirc[idx], dict(stwith=stprev[idx] * dirc[idx]), matched_mask=mk)
        if full:
            e = mk & elig
            D["Q3_" + k] = dict(share=float(e.sum() / elig.sum()), per_day=float(e.sum() / sess_elig), n=int(e.sum()))

    # ---------------- Q4 compression / range formation
    bwp = L.bbw_pct(c)
    with np.errstate(invalid="ignore"):
        startBW = np.nan_to_num(bwp, nan=101.0) <= 20
        onBW = np.nan_to_num(bwp, nan=101.0) <= 35
    nr = L.nr7(h, l)
    last = pd.Series(np.where(nr, np.arange(n), np.nan)).ffill().values
    onNR = np.nan_to_num(np.arange(n) - last, nan=1e9) <= 7
    atrpct = L.percentrank(atr.astype(np.float64), 500)
    acell = np.clip(np.nan_to_num(atrpct, nan=-1) // 10, -1, 9).astype(np.int64)
    rr20_all = (fmaxH[20] - fminL[20]) / atr
    rrbase = {}
    for s in (0, 1):
        k = (sp == s) & np.isfinite(rr20_all)
        cm = np.full(10, np.nan)
        for q in range(10):
            kk = k & (acell == q)
            if kk.sum():
                cm[q] = rr20_all[kk].mean()
        rrbase[s] = (float(rr20_all[k].mean()), cm)
    for det, (stt, on) in dict(BW=(startBW, onBW), NR7=(nr, onNR)).items():
        T0, TB, DR, TOP0, BOT0, TOPB, BOTB = L.range_detector(h, l, c, stt, on, 10, 100)
        if full:
            e0 = sp[T0] >= 0
            br = TB >= 0
            dur = np.where(br, TB - T0, np.nan)
            D["Q4_" + det] = dict(nranges=int(e0.sum()), per_day=float(e0.sum() / sess_elig),
                                  br20=float(np.mean(br[e0] & (dur[e0] <= 20))),
                                  br50=float(np.mean(br[e0] & (dur[e0] <= 50))),
                                  br100=float(np.mean(br[e0])),
                                  pup=float(np.mean(DR[e0 & br] > 0)) if (e0 & br).sum() else np.nan,
                                  dur_med=float(np.nanmedian(dur[e0])) if (e0 & br).sum() else np.nan,
                                  width_atr_med=float(np.median((TOP0[e0] - BOT0[e0]) / atr[T0[e0]])) if e0.sum() else np.nan)
        k = (TB >= 0) & (T0 >= 20)
        t0, tb, dr = T0[k], TB[k], DR[k]
        trend = np.sign(c[t0] - c[t0 - 20]).astype(np.int64)
        wt = np.where(trend != 0, (dr == trend).astype(float) - 0.5, np.nan)
        dup, ddn = TOP0[k] - c[t0], c[t0] - BOT0[k]
        near = np.where(dup < ddn, 1, -1)
        geo = np.where(dup < ddn, ddn, dup) / (dup + ddn)
        lev = np.where(dr > 0, TOPB[k], BOTB[k])
        fa, ex = L.false_ext(c, tb, dr, lev, 5, False)
        rr = rr20_all[tb]
        s_tb = np.clip(sp[tb], 0, 1)
        rrb = np.array([rrbase[s][0] for s in s_tb])
        rrm = np.array([rrbase[s][1][q] if q >= 0 else np.nan for s, q in zip(s_tb, acell[tb])])
        extra = dict(trend=trend, wt=wt, hitnear=(dr == near).astype(float) - geo, geo=geo,
                     false5=fa.astype(float), ext5=ex.astype(float), fme=fa.astype(float) - ex.astype(float),
                     rr20=rr, rrx=rr - rrb, rrxm=rr - rrm, dur=tb - t0)
        F["Q4_" + det] = L.event_frame(ds, tb, dr, extra)

    # ---------------- Q5 premium / discount
    bps = int(round(ds.bars_per_sess))
    rngs = {}
    for nm, m in (("PD_F3", "F3"), ("PD_F5", "F5"), ("PD_ZA3", "ZA3")):
        rngs[nm] = (L.last_pivot_series(n, piv[m], -1), L.last_pivot_series(n, piv[m], 1))
    st, pL, pH, lgH, lgL = ST["F3"]
    rngs["PD_ICT"] = (np.where(st == 1, pL, np.where(st == -1, lgL, np.nan)),
                      np.where(st == 1, lgH, np.where(st == -1, pH, np.nan)))
    w = 20 * bps
    rngs["PD_N20"] = (pd.Series(l).rolling(w, min_periods=w).min().values,
                      pd.Series(h).rolling(w, min_periods=w).max().values)
    z20 = np.full(n, np.nan)
    z20[20:] = (c[20:] - c[:-20]) / (atr[20:] * np.sqrt(20))
    spc = np.clip(sp, 0, 1)
    y20 = ds.R[20] - np.array(ds.mu[20])[spc]
    y60 = ds.R[60] - np.array(ds.mu[60])[spc]
    for nm, (lo_, hi_) in rngs.items():
        with np.errstate(invalid="ignore", divide="ignore"):
            pos = (c - lo_) / (hi_ - lo_)
            ok = elig & np.isfinite(pos) & (hi_ > lo_) & (pos >= 0) & (pos <= 1)
        idx = np.flatnonzero(ok)
        F["Q5_" + nm] = pd.DataFrame(dict(ds=ds.name, t=idx, day=ds.sess[idx], sp=sp[idx], x=pos[idx] - 0.5,
                                          y20=y20[idx], y60=y60[idx], z20=z20[idx],
                                          q=np.clip((pos[idx] * 5).astype(int), 0, 4)))
        if full:
            okall = elig & np.isfinite(pos) & (hi_ > lo_)
            D["Q5_" + nm] = dict(inside=float(ok.sum() / max(okall.sum(), 1)), n=int(ok.sum()))

    # ---------------- Q6 which side first vs direction
    ft = L.first_touch(h, l, c, atr, 1.5, 30)
    p1 = {}
    for s in (0, 1):
        k = (sp == s) & ((ft == 1) | (ft == -1))
        p1[s] = float(np.mean(ft[k] == 1))
    sts = dict(F3=ST["F3"][0], F5=ST["F5"][0], ZA3=ST["ZA3"][0], HTF=htf_state(ds))
    for nm, s_ in sts.items():
        idx = np.flatnonzero(elig & (s_ != 0))
        F["Q6_" + nm] = L.event_frame(ds, idx, s_[idx], H_list=(5, 20, 60))
    s_ = sts["F3"]
    idx = np.flatnonzero(elig & (s_ != 0) & ((ft == 1) | (ft == -1)))
    base = np.where(s_[idx] > 0, np.array([p1[x] for x in sp[idx]]), 1 - np.array([p1[x] for x in sp[idx]]))
    F["Q6R_F3"] = pd.DataFrame(dict(ds=ds.name, t=idx, day=ds.sess[idx], sp=sp[idx], dir=s_[idx],
                                    exft=(ft[idx] == s_[idx]).astype(float) - base,
                                    hitft=(ft[idx] == s_[idx]).astype(float)))
    if full:
        D["Q6_p1"] = p1

    # ---------------- A11.3 swing CHoCH (engine f_structure port, len 3)
    sev, slab, slev, sb = L.run_swing(ds, piv["F3"])
    idx = np.flatnonzero((slab == 2) & elig)
    dirs = sev[idx]
    fe = L.event_frame(ds, idx, dirs, dict(lab=slab[idx], ft=ft[idx]))
    fts = fe["ft"].values
    okft = (fts == 1) | (fts == -1)
    sp_e = fe["sp"].values
    base = np.where(fe["dir"].values > 0, np.array([p1[x] for x in sp_e]), 1 - np.array([p1[x] for x in sp_e]))
    fe["exft"] = np.where(okft, (fts == fe["dir"].values).astype(float) - base, np.nan)
    fe["hitft"] = np.where(okft, (fts == fe["dir"].values).astype(float), np.nan)
    F["A_SCHOCH"] = fe
    idx = np.flatnonzero((slab == 1) & elig)
    fe = L.event_frame(ds, idx, sev[idx], dict(ft=ft[idx]))
    fts = fe["ft"].values
    okft = (fts == 1) | (fts == -1)
    sp_e = fe["sp"].values
    base = np.where(fe["dir"].values > 0, np.array([p1[x] for x in sp_e]), 1 - np.array([p1[x] for x in sp_e]))
    fe["exft"] = np.where(okft, (fts == fe["dir"].values).astype(float) - base, np.nan)
    F["A_SBOS"] = fe
    idx = np.flatnonzero(elig & (sb != 0))
    F["A_SBIAS"] = L.event_frame(ds, idx, sb[idx], H_list=(5, 20, 60))
    return F, D


# ------------------------------------------------------------------------------------------------
def suff(F, sel=1):
    """sufficient statistics of every primary test on split `sel` (for pooling sign-flip copies)."""
    out = {}
    for tid, fam, kind, fr, col in PRIMARY:
        df = F[fr]
        df = df[df.sp == sel]
        if kind == "mean":
            v = df[col].dropna().values
            out[tid] = (float(v.sum()), float(len(v)))
        else:
            d = df[list(col)].dropna()
            x, y = d[col[0]].values, d[col[1]].values
            out[tid] = (float(len(x)), float(x.sum()), float(y.sum()), float((x * x).sum()), float((x * y).sum()))
    return out


def pooled_from_suff(list_of_suff):
    res = {}
    for tid, fam, kind, fr, col in PRIMARY:
        A = np.array([s[tid] for s in list_of_suff]).sum(0)
        if kind == "mean":
            res[tid] = A[0] / A[1] if A[1] > 0 else np.nan
        else:
            nn, sx, sy, sxx, sxy = A
            res[tid] = (sxy - sx * sy / nn) / (sxx - sx * sx / nn)
    return res


def job_real(args):
    name, version = args
    t0 = time.time()
    ds = L.load_real(name) if version == "v1" else L.load_repaired(name)
    F, D = analyze(ds, full=True)
    with open(os.path.join(L.OUT, f"frames_{version}_{name}.pkl"), "wb") as f:
        pickle.dump(F, f, protocol=4)
    with open(os.path.join(L.OUT, f"desc_{version}_{name}.pkl"), "wb") as f:
        pickle.dump(D, f, protocol=4)
    return name, version, time.time() - t0


def job_null(args):
    name, seed = args
    ds = L.load_real(name)
    sf = L.signflip(ds, 1000 + seed)
    F, _ = analyze(sf, full=False, seed=11 + seed)
    return name, seed, suff(F, 1), suff(F, 0)


if __name__ == "__main__":
    mode = sys.argv[1]
    nproc = int(os.environ.get("E7_PROC", "3"))
    if mode == "real":
        jobs = [(n, "v1") for n in L.FAM_1H + L.FAM_ID] + [(n, "v2") for n in ["ES_1h", "YM_1h", "RTY_1h", "CL_1h"]]
        if len(sys.argv) > 2:
            jobs = [j for j in jobs if j[0] in sys.argv[2:]]
        with Pool(nproc) as p:
            for r in p.imap_unordered(job_real, jobs):
                print("done", r, flush=True)
    elif mode == "null":
        fam = L.FAM_1H if sys.argv[2] == "1h" else L.FAM_ID
        jobs = [(n, s) for s in range(NSEED) for n in fam]
        res = []
        with Pool(nproc) as p:
            for r in p.imap_unordered(job_null, jobs):
                res.append(r)
                print("null", r[0], r[1], flush=True)
        with open(os.path.join(L.OUT, f"null_{sys.argv[2]}.pkl"), "wb") as f:
            pickle.dump(res, f, protocol=4)
