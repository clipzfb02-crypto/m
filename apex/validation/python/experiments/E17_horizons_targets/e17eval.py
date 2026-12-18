"""E17 evaluation. Stage 'dev' computes every WF-dev metric and freezes the style choices (A7) by hash in
out/dev_choices.json; stage 'test' verifies that hash, then computes the TEST metrics once.
Usage: e17eval.py dev | test"""
import hashlib
import json
import os
import sys
import time

import numpy as np
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import apexstats as S  # noqa: E402
import e17data  # noqa: E402

OUT = os.path.join(HERE, "out")
HS = np.array([5, 10, 20, 40, 60, 80, 100, 120])
LMH = (20, 60, 120)
B = 1000
SEED = 20261128
FAMS = ["1m", "5m", "15m", "1h"]
DIR_M = ["D1_clim", "D2_trend", "D3_mom", "D4_meanrev", "D5_bias", "D6_logit"]
LIQ_M = ["L0_clim", "L1_brownian", "L2_surface", "L3_logit"]
FP_M = ["F0_clim", "F1_martingale", "F2_brownian_race", "F3_logit"]
MAG_M = ["G0_clim", "G1_brownian", "G2_terc", "G3_blended"]
PATH_M = ["P0_RW", "P1_OLS_raw", "P2_OLS_shrunk", "P3_Kalman_raw", "P4_Kalman_shrunk", "P5_regime_raw",
          "P6_regime_shrunk"]
BAND_M = ["U0", "U3", "U4"]
RULES = ["I1_struct_break", "I2_opp_sweep_disp", "I3_vol_shock", "I4_regime_change", "I5_persistence_expl"]
TAUS = np.array([0.1, 0.5, 0.9])


def load_family(fam):
    rows = []
    for nm in e17data.FAMILIES[fam]:
        p = os.path.join(OUT, f"{nm}.npz")
        if not os.path.exists(p):
            continue
        z = dict(np.load(p, allow_pickle=False))
        meta = eval(str(z.pop("meta")[0]).replace("np.float64", "float"))
        z.pop("kalman", None)
        rows.append((nm, z, meta))
    if not rows:
        return None
    keys = [k for k in rows[0][1].keys()]
    cat = {k: np.concatenate([r[1][k] for r in rows]) for k in keys}
    cat["ds"] = np.concatenate([np.full(len(r[1]["t"]), i) for i, r in enumerate(rows)])
    cat["stride"] = np.concatenate([np.full(len(r[1]["t"]), r[2]["stride"]) for r in rows])
    names = [r[0] for r in rows]
    metas = [r[2] for r in rows]
    return cat, names, metas


class Boot:
    def __init__(self, days, L, seed=SEED):
        self.ud, self.idx = np.unique(days, return_inverse=True)
        D = len(self.ud)
        self.D = D
        rng = np.random.default_rng(seed + int(L))
        nblk = int(np.ceil(D / L))
        st = rng.integers(0, D, size=(B, nblk))
        seq = ((st[:, :, None] + np.arange(L)[None, None, :]) % D).reshape(B, -1)[:, :D]
        flat = seq + (np.arange(B) * D)[:, None]
        self.W = np.bincount(flat.ravel(), minlength=B * D).reshape(B, D).astype(float)

    def run(self, X):
        """X (rows, m) -> point (m,), boot (B, m) of column sums."""
        X = np.asarray(X, float)
        Sd = np.zeros((self.D, X.shape[1]))
        for j in range(X.shape[1]):
            Sd[:, j] = np.bincount(self.idx, weights=X[:, j], minlength=self.D)
        return Sd.sum(0), self.W @ Sd


def blk_len(fam, H):
    return int(max(2, np.ceil(1.5 * H * e17data.MINUTES[fam] / 1380.0)))


def ci(v):
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return [np.nan, np.nan]
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


def p_one(v):
    v = v[np.isfinite(v)]
    return float((1 + (v <= 0).sum()) / (len(v) + 1))


def p_two(v):
    v = v[np.isfinite(v)]
    return float(min(1.0, 2 * min((1 + (v <= 0).sum()) / (len(v) + 1), (1 + (v >= 0).sum()) / (len(v) + 1))))


def prob_block(p, y, p0, days, L):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    p0 = np.clip(p0, 1e-6, 1 - 1e-6)
    bs = (p - y) ** 2
    bs0 = (p0 - y) ** 2
    ll = -(y * np.log(p) + (1 - y) * np.log(1 - p))
    ll0 = -(y * np.log(p0) + (1 - y) * np.log(1 - p0))
    bins = np.clip((p * 10).astype(int), 0, 9)
    oh = np.zeros((len(p), 10))
    oh[np.arange(len(p)), bins] = 1
    X = np.column_stack([bs, bs0, ll, ll0, p, y, np.ones_like(p), oh, oh * p[:, None], oh * y[:, None]])
    bt = Boot(days, L)
    pt, bb = bt.run(X)

    def stats(s):
        s = np.atleast_2d(s)
        bss = 1 - s[:, 0] / s[:, 1]
        lls = 1 - s[:, 2] / s[:, 3]
        citl = (s[:, 4] - s[:, 5]) / s[:, 6]
        ece = np.abs(s[:, 17:27] - s[:, 27:37]).sum(1) / s[:, 6]
        return bss, lls, citl, ece

    b1, l1, c1, e1 = stats(pt)
    b2, l2, c2, e2 = stats(bb)
    try:
        auc = float(roc_auc_score(y, p)) if 0 < y.mean() < 1 else np.nan
    except ValueError:
        auc = np.nan
    cs = S.calibration_slope(p, y)
    return dict(n=int(len(y)), base=float(y.mean()), mean_p=float(p.mean()), bss=float(b1[0]), bss_ci=ci(b2),
                bss_p=p_one(b2), lls=float(l1[0]), lls_ci=ci(l2), citl=float(c1[0]), citl_ci=ci(c2),
                ece=float(e1[0]), ece_ci=ci(e2), auc=auc, slope=float(cs.get("slope", np.nan)),
                intercept=float(cs.get("intercept", np.nan)), brier=float(bs.mean()), brier0=float(bs0.mean()))


def ratio_block(num, den, days, L):
    """sum(num)/sum(den) - 1 style: returns ratio point, CI and one-sided p for ratio < 1."""
    bt = Boot(days, L)
    pt, bb = bt.run(np.column_stack([num, den]))
    r = pt[0] / pt[1]
    rb = bb[:, 0] / bb[:, 1]
    return float(r), ci(rb), p_one(1 - rb)


def mean_block(x, days, L):
    bt = Boot(days, L)
    pt, bb = bt.run(np.column_stack([x, np.ones_like(x)]))
    m = bb[:, 0] / bb[:, 1]
    return float(pt[0] / pt[1]), ci(m), p_one(m), p_two(m)


def diff_block(o, f, days, L):
    f = f.astype(float)
    bt = Boot(days, L)
    pt, bb = bt.run(np.column_stack([o * f, f, o * (1 - f), 1 - f]))
    d = pt[0] / pt[1] - pt[2] / pt[3]
    db = bb[:, 0] / bb[:, 1] - bb[:, 2] / bb[:, 3]
    return dict(diff=float(d), ci=ci(db), p2=p_two(db), mean_f=float(pt[0] / pt[1]) if pt[1] else np.nan,
                mean_nf=float(pt[2] / pt[3]) if pt[3] else np.nan, n_f=int(pt[1]), n_nf=int(pt[3]))


def pinball(y, q):
    out = 0.0
    for i, tau in enumerate(TAUS):
        d = y - q[:, i]
        out = out + np.maximum(tau * d, (tau - 1) * d)
    return out / len(TAUS)


def per_ds(cat, names, m, fn):
    out = {}
    for i, nm in enumerate(names):
        mm = m & (cat["ds"] == i)
        if mm.sum() > 0:
            out[nm] = fn(mm)
    return out


def eval_group(fam, cat, names, metas, grp):
    sel = (cat["split"] == 4) if grp == "test" else (cat["split"] < 4)
    days = cat["day"]
    R = {}
    # ---------- T1 directional
    R["dir"] = {}
    for hi, H in enumerate(HS):
        L = blk_len(fam, H)
        y = cat["ydir"][:, hi]
        m0 = sel & np.isfinite(y)
        d = {"ties_excluded": int((sel & ~np.isfinite(y) & np.isfinite(cat["ZH"][:, hi])).sum())}
        for mi in range(1, 6):
            p = cat["pdir"][:, hi, mi]
            m = m0 & np.isfinite(p)
            d[DIR_M[mi]] = prob_block(p[m], y[m], cat["pdir"][m, hi, 0], days[m], L)
            d[DIR_M[mi]]["per_ds_bss"] = per_ds(cat, names, m, lambda mm: float(
                1 - ((cat["pdir"][mm, hi, mi] - y[mm]) ** 2).mean() / ((cat["pdir"][mm, hi, 0] - y[mm]) ** 2).mean()))
            d[DIR_M[mi]]["per_ds_neff"] = per_ds(cat, names, m, lambda mm: float(mm.sum() * cat["stride"][mm][0] / H))
        p = cat["pdir"][:, hi, 0]
        m = m0 & np.isfinite(p)
        d["D1_clim"] = dict(base=float(y[m].mean()), mean_p=float(p[m].mean()), n=int(m.sum()),
                            ece=float(abs(p[m].mean() - y[m].mean())))
        R["dir"][int(H)] = d
    # ---------- T2 liquidity, T3 first passage
    for key, ykey, pkey, names_m in (("liq", "yliq", "pliq", LIQ_M), ("fp", "yfp", "pfp", FP_M)):
        R[key] = {}
        for hi, H in enumerate(HS):
            L = blk_len(fam, H)
            y = cat[ykey][:, hi]
            p0 = cat[pkey][:, hi, 0]
            m0 = sel & np.isfinite(y) & np.isfinite(p0)
            d = {}
            for mi in range(0, 4):
                p = cat[pkey][:, hi, mi]
                m = m0 & np.isfinite(p)
                if m.sum() < 50:
                    continue
                d[names_m[mi]] = prob_block(p[m], y[m], p0[m], days[m], L)
                d[names_m[mi]]["per_ds_bss"] = per_ds(cat, names, m, lambda mm: float(
                    1 - ((cat[pkey][mm, hi, mi] - y[mm]) ** 2).mean() / ((p0[mm] - y[mm]) ** 2).mean()))
                d[names_m[mi]]["per_ds_neff"] = per_ds(cat, names, m, lambda mm: float(
                    mm.sum() * cat["stride"][mm][0] / H))
            R[key][int(H)] = d
    # ---------- T4 magnitude
    R["mag"] = {}
    for hi, H in enumerate(HS):
        L = blk_len(fam, H)
        y = cat["ymag"][:, hi]
        m = sel & np.isfinite(y)
        q0 = cat["qmag"][m, hi, 0, :]
        pl0 = pinball(y[m], q0)
        d = {}
        for mi in range(4):
            q = cat["qmag"][m, hi, mi, :]
            pl = pinball(y[m], q)
            cov = ((y[m] >= q[:, 0]) & (y[m] <= q[:, 2])).astype(float)
            ex50 = (y[m] > q[:, 1]).astype(float)
            r, rci, rp = ratio_block(pl, pl0, days[m], L)
            cm, cci, _, _ = mean_block(cov, days[m], L)
            terc = {g: float(cov[cat["terc"][m] == g].mean()) for g in range(3)}
            d[MAG_M[mi]] = dict(pinball=float(pl.mean()), skill=float(1 - r), skill_ci=[1 - rci[1], 1 - rci[0]],
                                skill_p=rp, cov80=cm, cov80_ci=cci, exceed50=float(ex50.mean()), cov80_terc=terc)
            # per-dataset skill
            dd = {}
            for i, nm in enumerate(names):
                mm = cat["ds"][m] == i
                if mm.sum():
                    dd[nm] = float(1 - pl[mm].mean() / pl0[mm].mean())
            d[MAG_M[mi]]["per_ds_skill"] = dd
        d["n"] = int(m.sum())
        d["median_abs_move_atr"] = float(np.median(y[m]))
        R["mag"][int(H)] = d
    # ---------- T5 path
    R["path"] = {}
    R["bands"] = {}
    for hi, H in enumerate(HS):
        L = blk_len(fam, H)
        e0 = cat["pmae"][:, hi, 0]
        m = sel & np.isfinite(e0)
        d = {"n": int(m.sum()), "pmae_rw_atr": float(e0[m].mean()), "tmae_rw_atr": float(cat["tmae"][m, hi, 0].mean())}
        for mi in range(1, 7):
            em = cat["pmae"][:, hi, mi]
            mm = m & np.isfinite(em)
            r, rci, rp = ratio_block(em[mm], e0[mm], days[mm], L)
            tr_, tci, tp = ratio_block(cat["tmae"][mm, hi, mi], cat["tmae"][mm, hi, 0], days[mm], L)
            dd = {}
            for i, nm in enumerate(names):
                q = mm & (cat["ds"] == i)
                if q.sum():
                    dd[nm] = float(em[q].mean() / e0[q].mean())
            d[PATH_M[mi]] = dict(pmae_ratio=r, pmae_ci=rci, p_better=rp, tmae_ratio=tr_, tmae_ci=tci, tmae_p=tp,
                                 per_ds_pmae_ratio=dd)
        R["path"][int(H)] = d
        b = {}
        for bi in range(3):
            v = cat["interm"][:, hi, bi]
            mm = sel & np.isfinite(v)
            cm, cci, _, _ = mean_block(v[mm], days[mm], L)
            b[BAND_M[bi]] = dict(cov_terminal=cm, cov_terminal_ci=cci,
                                 cov_terminal_terc={g: float(v[mm & (cat["terc"] == g)].mean()) for g in range(3)},
                                 cov_path_mean=float(np.nanmean(cat["covm"][mm, hi, bi])),
                                 cov_path_mean_terc={g: float(np.nanmean(cat["covm"][mm & (cat["terc"] == g), hi, bi]))
                                                     for g in range(3)},
                                 whole_path_inside=float(np.nanmean(cat["inall"][mm, hi, bi])))
        R["bands"][int(H)] = b
    # ---------- T6 trade
    R["trade"] = {}
    for hi, H in enumerate(HS):
        L = blk_len(fam, H)
        nr = cat["tr_netR"][:, hi]
        m = sel & np.isfinite(nr)
        if m.sum() < 30:
            continue
        gr = cat["tr_grossR"][:, hi]
        d = dict(n=int(m.sum()), n_invalid_fill=int((sel & cat["scen"] & (cat["tr_st"] == 2)).sum()))
        d["gross_R"] = mean_block(gr[m], days[m], L)[:2]
        mn, mci, mp, _ = mean_block(nr[m], days[m], L)
        d["net_R"], d["net_R_ci"], d["net_R_p_pos"] = mn, mci, mp
        d["gross_ATR"] = float(np.mean(cat["tr_grossA"][m, hi]))
        d["net_ATR"] = float(np.mean(cat["tr_netA"][m, hi]))
        d["p_net_pos"] = float((nr[m] > 0).mean())
        oc = cat["tr_out"][m, hi]
        d["share_target"], d["share_stop"], d["share_time"] = (float((oc == 1).mean()), float((oc == -1).mean()),
                                                              float((oc == 0).mean()))
        d["tie_share"] = float(cat["tr_tie"][m].mean())
        rn = cat["rand_netR"][:, hi]
        mm = m & np.isfinite(rn)
        em, eci, ep, _ = mean_block(nr[mm] - rn[mm], days[mm], L)
        d["edge_vs_random"], d["edge_ci"], d["edge_p"] = em, eci, ep
        d["random_net_R"] = float(rn[mm].mean())
        mi_ = cat["mi_netR"][:, hi]
        mm2 = m & np.isfinite(mi_)
        d["mirror_net_R"] = float(mi_[mm2].mean())
        d["fp_success_rate"] = float(np.nanmean(cat["yfp"][m, hi]))
        # F3 first-passage probability used as P(net > 0)
        pw = cat["pfp"][:, hi, 3]
        pc = cat["pwin_clim"][:, hi]
        mm3 = m & np.isfinite(pw) & np.isfinite(pc)
        yw = (nr[mm3] > 0).astype(float)
        d["F3_as_win_prob"] = prob_block(pw[mm3], yw, pc[mm3], days[mm3], L)
        # cost burden: round-trip cost / median |move| at H
        cb = {}
        for i, nm in enumerate(names):
            q = sel & (cat["ds"] == i) & np.isfinite(cat["ZH"][:, hi])
            if q.sum() == 0:
                continue
            mv = np.abs(cat["ZH"][q, hi]) * cat["atr"][q]
            cost = metas[i]["cost_rt"] * cat["c"][q] if metas[i]["pct"] else np.full(q.sum(), metas[i]["cost_rt"])
            cb[nm] = float(np.median(cost) / np.median(mv))
        d["cost_burden"] = cb
        # non-overlapping greedy series
        ser = []
        for i in range(len(names)):
            q = np.flatnonzero(m & (cat["ds"] == i))
            last = -10 ** 12
            for r in q:
                if cat["t"][r] >= last + H + 1:
                    ser.append(nr[r])
                    last = cat["t"][r]
        ser = np.array(ser)
        d["nonoverlap_n"] = int(len(ser))
        d["nonoverlap_mean_net_R"] = float(ser.mean()) if len(ser) else np.nan
        d["nonoverlap_sr"] = float(ser.mean() / ser.std(ddof=1)) if len(ser) > 2 else np.nan
        sk, ku = S.sample_skew_kurt(ser) if len(ser) > 3 else (0.0, 3.0)
        d["_ser_stats"] = [float(sk), float(ku)]
        R["trade"][int(H)] = d
    # ---------- invalidation (landmark)
    R["inval"] = {}
    for H in LMH:
        L = blk_len(fam, H)
        pend = cat[f"lm{H}_pend"].astype(bool) & sel
        reach = cat[f"lm{H}_reach"]
        phat = cat[f"lm{H}_phat"]
        o2 = cat[f"lm{H}_o2"]
        co = cat[f"lm{H}_co"]
        cr = cat[f"lm{H}_cr"]
        fired = cat[f"lm{H}_fired"]
        dH = {"n_pending": int(pend.sum()), "mean_reach": float(reach[pend].mean()),
              "mean_phat": float(phat[pend].mean())}
        for ri, rn in enumerate(RULES):
            f = fired[:, ri]
            ok = pend & np.isfinite(o2) & np.isfinite(co) & np.isfinite(cr)
            dd = {"fire_rate": float(f[ok].mean())}
            if f[ok].sum() < 20 or (~f[ok]).sum() < 20:
                dd["skipped"] = True
                dH[rn] = dd
                continue
            dd["O1_excess"] = diff_block(reach[ok] - phat[ok], f[ok], days[ok], L)
            dd["O1_raw_reach"] = diff_block(reach[ok], f[ok], days[ok], L)
            dd["O2_signed_ret"] = diff_block(o2[ok], f[ok], days[ok], L)
            dd["O3_orig_cov"] = diff_block(co[ok], f[ok], days[ok], L)
            dd["O3_reanchored_cov"] = diff_block(cr[ok], f[ok], days[ok], L)
            dH[rn] = dd
        R["inval"][int(H)] = dH
    return R


def transfer(fam, cat):
    sel = cat["split"] == 4
    T = {}
    for key, ykey, pkey, mi in (("L2", "yliq", "pliq", 2), ("F3", "yfp", "pfp", 3), ("D6", "ydir", "pdir", 5)):
        mat = {}
        for fi, Hf in enumerate(HS):
            for ei, He in enumerate(HS):
                y = cat[ykey][:, ei]
                p = cat[pkey][:, fi, mi]
                p0 = cat[pkey][:, ei, 0]
                m = sel & np.isfinite(y) & np.isfinite(p) & np.isfinite(p0)
                if m.sum() < 50:
                    continue
                pp = np.clip(p[m], 1e-6, 1 - 1e-6)
                yy = y[m]
                bins = np.clip((pp * 10).astype(int), 0, 9)
                ece = sum(abs(pp[bins == b].sum() - yy[bins == b].sum()) for b in range(10)) / len(pp)
                bss = 1 - ((pp - yy) ** 2).mean() / ((p0[m] - yy) ** 2).mean()
                cs = S.calibration_slope(pp, yy)
                mat[f"{Hf}->{He}"] = dict(ece=float(ece), citl=float(pp.mean() - yy.mean()), bss=float(bss),
                                          slope=float(cs.get("slope", np.nan)), n=int(m.sum()))
        T[key] = mat
    bm = {}
    for fi, Hf in enumerate(HS):
        for ei, He in enumerate(HS):
            z = cat["ZH"][:, ei]
            q = cat["u3term"][:, fi, :]
            m = sel & np.isfinite(z) & np.isfinite(q[:, 0])
            if m.sum() < 50:
                continue
            raw = ((z[m] >= q[m, 0]) & (z[m] <= q[m, 1])).mean()
            sc = np.sqrt(He / Hf)
            res = ((z[m] >= q[m, 0] * sc) & (z[m] <= q[m, 1] * sc)).mean()
            terc_raw = {g: float(((z[m] >= q[m, 0] * sc) & (z[m] <= q[m, 1] * sc))[cat["terc"][m] == g].mean())
                        for g in range(3)}
            bm[f"{Hf}->{He}"] = dict(cov_raw=float(raw), cov_sqrt_rescaled=float(res), cov_rescaled_terc=terc_raw,
                                     n=int(m.sum()))
    T["U3band"] = bm
    return T


def pbo(fam, cat):
    """CSCV PBO for picking the best path method and the best directional model at H = 60, on all OOS rows."""
    hi = int(np.flatnonzero(HS == 60)[0])
    out = {}
    m = np.isfinite(cat["pmae"][:, hi, :]).all(1)
    ud, idx = np.unique(cat["day"][m], return_inverse=True)
    M = np.zeros((len(ud), 7))
    cnt = np.bincount(idx, minlength=len(ud))
    for j in range(7):
        M[:, j] = -np.bincount(idx, weights=cat["pmae"][m, hi, j], minlength=len(ud)) / np.maximum(cnt, 1)
    try:
        r = S.pbo_cscv(M, n_blocks=16, metric="mean")
        out["path_H60"] = {k: (float(v) if np.isscalar(v) else None) for k, v in r.items() if np.isscalar(v)}
    except Exception as e:  # noqa: BLE001
        out["path_H60"] = {"error": str(e)}
    y = cat["ydir"][:, hi]
    m = np.isfinite(y) & np.isfinite(cat["pdir"][:, hi, :]).all(1)
    ud, idx = np.unique(cat["day"][m], return_inverse=True)
    cnt = np.bincount(idx, minlength=len(ud))
    M = np.zeros((len(ud), 6))
    for j in range(6):
        M[:, j] = -np.bincount(idx, weights=(cat["pdir"][m, hi, j] - y[m]) ** 2, minlength=len(ud)) / np.maximum(cnt, 1)
    try:
        r = S.pbo_cscv(M, n_blocks=16, metric="mean")
        out["dir_H60"] = {k: (float(v) if np.isscalar(v) else None) for k, v in r.items() if np.isscalar(v)}
    except Exception as e:  # noqa: BLE001
        out["dir_H60"] = {"error": str(e)}
    return out


def style_choices(dev, fams_loaded):
    ch = {}
    for fam in fams_loaded:
        R = dev[fam]
        prim = e17data.PRIMARY[fam]
        usable = []
        detail = {}
        for H in HS:
            H = int(H)
            b = R["bands"][H]["U3"]
            a_ok = abs(b["cov_terminal"] - 0.8) <= 0.05 and all(abs(v - 0.8) <= 0.08 for v in
                                                              b["cov_terminal_terc"].values())
            l2 = R["liq"][H].get("L2_surface", {})
            b_ok = bool(l2) and l2["ece"] <= 0.05 and abs(l2["citl"]) <= 0.03
            cb = R["trade"].get(H, {}).get("cost_burden", {})
            c_ok = bool(cb) and all(v <= 0.10 for v in cb.values())
            neff = R["liq"][H].get("L2_surface", {}).get("per_ds_neff", {}).get(prim, 0.0)
            neff_all = R["dir"][H]["D6_logit"]["per_ds_neff"].get(prim, 0.0)
            d_ok = neff_all >= 50
            detail[H] = dict(band_ok=a_ok, liq_cal_ok=b_ok, cost_ok=c_ok, neff_ok=d_ok, neff_primary=neff_all,
                             l2_bss=l2.get("bss", np.nan), cost_burden=cb)
            if a_ok and b_ok and c_ok and d_ok:
                usable.append(H)
        default = None
        if usable:
            default = max(usable, key=lambda h: (detail[h]["l2_bss"], -h))
        ch[fam] = dict(style=e17data.STYLE[fam], usable=usable, default=default, detail=detail)
    return ch


def dev_bands(cat, names):
    """A7.3: the DEV-fitted U3 per-tercile [q10, q90] of z_H at each H (read from the parameters stored with the
    TEST-split rows, which were fitted on DEV training origins only; no TEST outcome is read) and a power-law
    summary q90 - q10 = a * H^alpha fitted over the 8 horizons."""
    out = {}
    m4 = cat["split"] == 4
    A = np.column_stack([np.ones(len(HS)), np.log(HS)])
    for i, nm in enumerate(names):
        q = m4 & (cat["ds"] == i)
        d = {}
        for g in range(3):
            r = np.flatnonzero(q & (cat["terc"] == g))
            if len(r) == 0:
                continue
            u = cat["u3term"][r[0]]
            w = u[:, 1] - u[:, 0]
            coef = np.linalg.lstsq(A, np.log(w), rcond=None)[0]
            d[g] = dict(q10={int(H): float(u[hi, 0]) for hi, H in enumerate(HS)},
                        q90={int(H): float(u[hi, 1]) for hi, H in enumerate(HS)},
                        width_a=float(np.exp(coef[0])), width_alpha=float(coef[1]))
        out[nm] = d
    return out


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main(stage):
    t0 = time.time()
    res = {}
    loaded = []
    for fam in FAMS:
        x = load_family(fam)
        if x is None:
            continue
        cat, names, metas = x
        loaded.append(fam)
        res[fam] = dict(datasets=names, eval=eval_group(fam, cat, names, metas, "dev" if stage == "dev" else "test"))
        if stage == "test":
            res[fam]["transfer"] = transfer(fam, cat)
            res[fam]["pbo"] = pbo(fam, cat)
        else:
            res[fam]["dev_bands"] = dev_bands(cat, names)
        del cat
        print(f"{stage} {fam} done {time.time()-t0:.0f}s", flush=True)
    if stage == "dev":
        ch = style_choices({f: res[f]["eval"] for f in loaded}, loaded)
        for f in loaded:
            ch[f]["bands_dev"] = res[f]["dev_bands"]
        js = json.dumps(jsonable(ch), indent=1, sort_keys=True)
        with open(os.path.join(OUT, "dev_choices.json"), "w") as fh:
            fh.write(js)
        h = hashlib.sha256(js.encode()).hexdigest()
        with open(os.path.join(OUT, "dev_choices.sha256"), "w") as fh:
            fh.write(f"{h}  dev_choices.json  {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")
        print("dev choices frozen", h)
    else:
        js = open(os.path.join(OUT, "dev_choices.json")).read()
        h = hashlib.sha256(js.encode()).hexdigest()
        stored = open(os.path.join(OUT, "dev_choices.sha256")).read().split()[0]
        assert h == stored, "dev_choices.json changed after freezing"
        # DSR over the 32 trade trials (families x H)
        srs = []
        for fam in loaded:
            for H, d in res[fam]["eval"]["trade"].items():
                if np.isfinite(d.get("nonoverlap_sr", np.nan)):
                    srs.append((fam, H, d["nonoverlap_sr"], d["nonoverlap_n"], d["_ser_stats"]))
        v = np.var([x[2] for x in srs], ddof=1)
        dsr = {}
        for fam, H, sr, nn, (sk, ku) in srs:
            dsr[f"{fam}_H{H}"] = S.deflated_sharpe_ratio(sr, nn, 32, v, sk, ku)
        res["dsr_trade"] = dsr
    with open(os.path.join(OUT, f"results_{stage}.json"), "w") as fh:
        json.dump(jsonable(res), fh, indent=1)
    print(f"saved results_{stage}.json {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main(sys.argv[1])
