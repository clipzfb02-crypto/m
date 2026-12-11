# E6 analysis: Part A estimands A.3-A.6 per TF family. Calibration on IS only; OOS reports the same estimand.
# Usage: python analyze.py [tf ...]   -> out/res_<tf>.json and out/res_<tf>.txt
import json, math, pickle, sys, time
import numpy as np, pandas as pd
import e6lib as L

NREP = 1000
XS = (0.5, 1.0, 2.0)
HS = (3, 5, 10, 20)
AGE_DAYS = [(0, 0, "0"), (1, 1, "1"), (2, 2, "2"), (3, 4, "3-4"), (5, 9, "5-9"), (10, 10**9, ">=10")]
AGE_BARS = [(0, 9, "0-9"), (10, 24, "10-24"), (25, 49, "25-49"), (50, 99, "50-99"), (100, 249, "100-249"),
            (250, 499, "250-499"), (500, 999, "500-999"), (1000, 2000, "1000-2000")]
SUBS = ["WP", "SR", "UR", "LR", "BA", "FB", "AH"]
FINE = np.r_[np.arange(0, 5.0, 0.005), 5.0]


class Boot:
    """Day-clustered moving-block bootstrap shared by every estimand of one TF family."""

    def __init__(self, dates, block, nrep=NREP, seed=0):
        self.ud, _, self.M = L.block_mult(np.asarray(dates), block, nrep, seed)
        self.nd = len(self.ud)

    def inv(self, dates):
        i = np.searchsorted(self.ud, np.asarray(dates))
        assert (self.ud[i] == np.asarray(dates)).all()
        return i

    def sums(self, dates, vals):
        """(point total, bootstrap totals) of vals summed over the given rows."""
        a = np.bincount(self.inv(dates), weights=np.asarray(vals, float), minlength=self.nd)
        return a.sum(), self.M @ a

    def hist(self, dates, k, nbin, w=None):
        i = self.inv(dates)
        H = np.bincount(i * nbin + np.asarray(k, np.int64), weights=w, minlength=self.nd * nbin).reshape(self.nd, nbin)
        return H.sum(0), self.M @ H


def ratio(B, dates, num, den):
    a, ab = B.sums(dates, num); b, bb = B.sums(dates, den)
    return (a / b if b > 0 else np.nan), ab / np.maximum(bb, 1e-12)


def fmt_ci(est, ci, pct=False, nd=3):
    f = (lambda v: f"{100 * v:+.1f}" if pct else f"{v:.{nd}f}")
    return f"{f(est)} [{f(ci[0])}, {f(ci[1])}]"


# ============================================================================ loading / concatenation
def load_family(tf):
    objs = {}
    for nm in L.DATASETS[tf]:
        objs[nm] = pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb"))
    return objs


def concat_events(objs):
    evs, pls = [], []
    off = 0
    for nm, o in objs.items():
        e = o["ev"].copy(); e["ds"] = nm; e["eid"] = np.arange(len(e)) + off
        p = o["pl"].copy(); p["ds"] = nm; p["eid_real"] = p.real.values + off
        nmatch = p.groupby("real").size()
        p["w"] = 1.0 / nmatch.reindex(p.real.values).values
        p["date_pair"] = e.date.values[p.real.values]
        e["nmatch"] = nmatch.reindex(np.arange(len(e))).fillna(0).values.astype(int)
        p["split_real"] = e.split.values[p.real.values]
        off += len(e)
        evs.append(e); pls.append(p)
    return pd.concat(evs, ignore_index=True), pd.concat(pls, ignore_index=True)


# ============================================================================ calibration (A.4)
def est_N(B, E):
    m = (~E.gap) & (E.navail >= 20) & (E.first_in >= 0) & (E.first_in <= 19)
    h, hb = B.hist(E.date[m], E.first_in[m], 20)
    q = int(L.disc_quantile(h, 0.8)[0]); qb = L.disc_quantile(hb, 0.8)
    return {"n": int(m.sum()), "q80": q, "N": q + 1, "N_ci": L.pci(qb + 1),
            "N_boot_mode": int(np.bincount(qb + 1).argmax()),
            "share_reclaimed_within20": float(m.sum() / max(1, ((~E.gap) & (E.navail >= 20)).sum())),
            "cdf": (np.cumsum(h) / h.sum()).round(4).tolist()[:12]}


def hazard_reclaim(B, E, P, kmax=10):
    """Reclaim hazard per k for real (matched) and placebo (weighted); excess and bootstrap CI."""
    er = E[(~E.gap) & (E.navail >= 20) & (E.nmatch > 0)]
    pr = P[(~P.gap) & (P.navail >= 20)]
    out = []
    for k in range(kmax + 1):
        rs = (er.first_in == k).astype(float); rr = ((er.first_in >= k) | (er.first_in < 0)).astype(float)
        ps = (pr.first_in == k) * pr.w; pp = ((pr.first_in >= k) | (pr.first_in < 0)) * pr.w
        hr, hrb = ratio(B, er.date, rs, rr); hp, hpb = ratio(B, pr.date_pair, ps, pp)
        d, db = hr - hp, hrb - hpb
        out.append({"k": k, "h_real": hr, "h_plac": hp, "excess": d, "ci": L.pci(db), "p": L.p_from_boot(d, db),
                    "n_risk_real": int(rr.sum())})
    return out


def est_p(B, E, N):
    m = (~E.gap) & (E.navail >= N) & (E.first_in >= 0) & (E.first_in < N)
    x = np.clip(E.mp_rec[m].values, 0, 4.99999)
    k = np.searchsorted(FINE, x, side="right") - 1
    h, hb = B.hist(E.date[m], k, len(FINE) - 1)
    p = float(L.hist_quantile(h, FINE, 0.5)[0]); pb = L.hist_quantile(hb, FINE, 0.5)
    return {"n": int(m.sum()), "p": p, "p_ci": L.pci(pb)}


def est_p50x(B, E):
    m = (~E.gap)
    x = np.clip(E.pen0[m].values, 0, 2.9999)
    k = (x / 0.05).astype(int); nb = 60
    hn, hnb = B.hist(E.date[m], k, nb)
    hr, hrb = B.hist(E.date[m], k, nb, w=(E.c0[m].values == 0).astype(float))
    xc = (np.arange(nb) + 0.5) * 0.05

    def cr(hr_, hn_):
        y = np.where(hn_ > 0, hr_ / np.maximum(hn_, 1e-12), np.nan)
        return L.crossing(xc, L.pava_dec(np.nan_to_num(y), hn_), 0.5)
    pt = cr(hr, hn)
    bs = np.array([cr(hrb[r], hnb[r]) for r in range(hnb.shape[0])])
    curve = np.where(hn > 0, hr / np.maximum(hn, 1), np.nan)
    return {"p50x": pt, "ci": L.pci(bs), "curve_0to1": [round(float(v), 3) for v in curve[:20]]}


def pen_quantiles(E):
    e = E[~E.gap]
    r = {}
    for lab, m in (("all", np.ones(len(e), bool)), ("same_bar_reject", e.c0.values == 0)):
        v = e.pen0.values[m]
        r[lab] = {"n": int(m.sum()), **{f"q{q}": float(np.percentile(v, q)) for q in (25, 50, 80, 90)}}
    v = e.mp_rec.values[(e.first_in >= 0) & (e.first_in <= 2)]
    r["reclaimed_k<=2_maxpen"] = {"n": len(v), **{f"q{q}": float(np.percentile(v, q)) for q in (25, 50, 80, 90)}}
    return r


def rules(df):
    """Acceptance rules evaluated on each event (boolean columns)."""
    R = {f"c0>={k}": (df.c0.values >= k) for k in range(1, 7)}
    R["BA2"] = df.ba2.values.astype(bool)
    for a in (0.10, 0.25, 0.50):
        R[f"dist{a:.2f}"] = df.dmax2.values >= a
    return R


def youden(B, dates, R, Z, w):
    out = {}
    Pz, Pzb = B.sums(dates, Z * w); Nz, Nzb = B.sums(dates, (1 - Z) * w)
    for k, r in R.items():
        tp, tpb = B.sums(dates, r * Z * w); fp, fpb = B.sums(dates, r * (1 - Z) * w)
        out[k] = (tp / Pz - fp / Nz, tpb / Pzb - fpb / Nzb, tp / Pz, fp / Nz)
    return out


def est_K(B, E, P):
    m = (~E.gap) & np.isfinite(E.z20)
    e = E[m]
    J = youden(B, e.date, rules(e), e.z20.values, np.ones(len(e)))
    ks = [f"c0>={k}" for k in range(1, 7)]
    jv = np.array([J[k][0] for k in ks]); jb = np.stack([J[k][1] for k in ks], 1)
    K = int(np.argmax(jv)) + 1; Kb = np.argmax(jb, 1) + 1
    em = e[e.nmatch > 0]
    Jm = youden(B, em.date, rules(em), em.z20.values, np.ones(len(em)))
    p = P[(~P.gap) & np.isfinite(P.z20)]
    Jp = youden(B, p.date_pair, rules(p), p.z20.values, p.w.values)
    tab = {}
    for k in J:
        d = Jm[k][0] - Jp[k][0]; db = Jm[k][1] - Jp[k][1]
        tab[k] = {"J": J[k][0], "J_ci": L.pci(J[k][1]), "TPR": J[k][2], "FPR": J[k][3], "J_matched": Jm[k][0],
                  "J_placebo": Jp[k][0], "J_diff": d, "J_diff_ci": L.pci(db), "p": L.p_from_boot(d, db)}
    return {"n": int(m.sum()), "base_rate_Z": float(e.z20.mean()), "K": K,
            "K_boot_share": {int(k): float(np.mean(Kb == k)) for k in range(1, 7)}, "K_ci": L.pci(Kb), "rules": tab}


def est_M(B, E, P, K):
    out = {}
    for lab, D, dcol, w in (("real", E, "date", None), ("placebo", P, "date_pair", "w")):
        acc = (~D.gap) & (D.c0 >= K) & (D.navail >= K + 20)
        d = D[acc]
        ttf = (d.c0 - K + 1).values
        fail = (~d.cens.values) & (ttf <= 20)
        ww = d[w].values if w else np.ones(len(d))
        haz = []
        for j in range(1, 11):
            hj, hjb = ratio(B, d[dcol], (ttf == j) * fail * ww, (ttf >= j) * ww)
            haz.append((j, hj, hjb))
        out[lab] = {"n_acc": int(len(d)), "share_fail20": float(np.average(fail, weights=ww)) if len(d) else np.nan,
                    "haz": haz, "ttf": ttf, "fail": fail, "dates": d[dcol].values, "w": ww}
    r = out["real"]
    h, hb = B.hist(r["dates"][r["fail"]], r["ttf"][r["fail"]], 21)
    q = int(L.disc_quantile(h, 0.8)[0]); qb = L.disc_quantile(hb, 0.8)
    res = {"n_acc": r["n_acc"], "n_fail20": int(r["fail"].sum()), "share_fail20": r["share_fail20"], "q80_ttf": q,
           "M": q + 1, "M_ci": L.pci(qb + 1), "q80_ci": L.pci(qb),
           "share_fail20_placebo": out["placebo"]["share_fail20"], "hazard": []}
    for (j, hr, hrb), (_, hp, hpb) in zip(r["haz"], out["placebo"]["haz"]):
        res["hazard"].append({"j": j, "h_real": hr, "h_plac": hp, "excess": hr - hp, "ci": L.pci(hrb - hpb),
                              "p": L.p_from_boot(hr - hp, hrb - hpb)})
    return res


# ============================================================================ classification and races (A.3)
def classify(D, N, p, K, M):
    """A.3 taxonomy. First classification (td1): WP/SR at the reclaim bar (first close inside within N bars),
    UR at ts+N-1 when neither reclaimed nor accepted by then (only when K > N), BA at ts+K-1 when K <= N.
    Second classification (td2): BA -> FB (close inside within M bars after the acceptance bar) or AH;
    UR -> LR (late reclaim, close inside before K closes beyond) or BA (accepted at ts+K-1) -> FB/AH (sub3)."""
    n = len(D)
    sub = np.full(n, "CENS", dtype=object); sub2 = np.full(n, "", dtype=object); sub3 = np.full(n, "", dtype=object)
    td1 = np.full(n, -1, np.int64); td2 = np.full(n, -1, np.int64); td3 = np.full(n, -1, np.int64)
    ts = D.ts.values; c0 = D.c0.values; fi = D.first_in.values; cens = D.cens.values; na = D.navail.values
    gap = D.gap.values; mp = D.mp_rec.values
    sub[gap] = "GAP"
    rec = (~gap) & (fi >= 0) & (fi < min(N, K))
    sub[rec & (mp < p)] = "WP"; sub[rec & (mp >= p)] = "SR"
    td1[rec] = ts[rec] + fi[rec]
    acc = (~gap) & (c0 >= K)
    ttf = c0 - K + 1
    fb = acc & (~cens) & (ttf <= M)
    ah = acc & (ttf > M) & (na >= K + M)
    if K <= N:
        sub[acc] = "BA"; td1[acc] = ts[acc] + K - 1
        sub2[fb] = "FB"; td2[fb] = ts[fb] + c0[fb]
        sub2[ah] = "AH"; td2[ah] = ts[ah] + K - 1 + M
        sub2[acc & ~fb & ~ah] = "CENS"
    else:
        ur = (~gap) & (~rec) & (c0 >= N) & (na >= N)
        sub[ur] = "UR"; td1[ur] = ts[ur] + N - 1
        lr = ur & (~acc) & (~cens)
        sub2[lr] = "LR"; td2[lr] = ts[lr] + c0[lr]
        sub2[ur & acc] = "BA"; td2[ur & acc] = ts[ur & acc] + K - 1
        sub2[ur & ~acc & cens] = "CENS"
        sub3[fb] = "FB"; td3[fb] = ts[fb] + c0[fb]
        sub3[ah] = "AH"; td3[ah] = ts[ah] + K - 1 + M
        sub3[acc & ~fb & ~ah] = "CENS"
    return sub, sub2, sub3, td1, td2, td3


def subtype_mask(D, s_, K, N):
    """(mask, race column) for a subtype label, whichever classification level it sits on."""
    if s_ == "ALL":
        return (~D.gap).values, "ALL"
    if s_ in ("WP", "SR", "UR"):
        return (D["sub"] == s_).values, "C1"
    if K <= N:
        if s_ == "BA":
            return (D["sub"] == "BA").values, "C1"
        if s_ in ("FB", "AH"):
            return (D.sub2 == s_).values, "C2"
    else:
        if s_ in ("LR", "BA"):
            return (D.sub2 == s_).values, "C2"
        if s_ in ("FB", "AH"):
            return (D.sub3 == s_).values, "C3"
    return np.zeros(len(D), bool), "C1"


def aligned_targets(objs, D):
    """EXPLORATORY (Part C): continuation target measured 20 bars after each rule's own decision bar."""
    for k in range(1, 7):
        D[f"zA{k}"] = np.nan
    for nm, o in objs.items():
        idx = np.flatnonzero(D.ds.values == nm)
        if not len(idx):
            continue
        c, seg = o["bars"]["close"], o["bars"]["seg"]; n = len(c)
        ts = D.ts.values[idx]; Pp = D.price.values[idx]; s = D.side.values[idx]
        for k in range(1, 7):
            j = ts + k - 1 + 20
            ok = j < n
            jj = np.where(ok, j, 0)
            ok &= seg[jj] == seg[ts]
            z = np.where(ok, (s * (c[jj] - Pp) > 0).astype(float), np.nan)
            D.iloc[idx, D.columns.get_loc(f"zA{k}")] = z


def est_K_aligned(B, E, P):
    out = {}
    for lab, D, dcol, wcol in (("real", E[(~E.gap)], "date", None), ("matched", E[(~E.gap) & (E.nmatch > 0)], "date", None),
                               ("placebo", P[(~P.gap)], "date_pair", "w")):
        R_ = rules(D)
        res = {}
        for k in list(R_):
            if k.startswith("c0>="):
                kk = int(k[4:])
            elif k == "BA2":
                kk = 2
            else:
                kk = 3
            Z = D[f"zA{kk}"].values
            m = np.isfinite(Z)
            w = D[wcol].values[m] if wcol else np.ones(m.sum())
            J = youden(B, D[dcol].values[m], {k: R_[k][m]}, Z[m], w)[k]
            res[k] = {"J": J[0], "J_ci": L.pci(J[1]), "TPR": J[2], "FPR": J[3], "decision_bar": kk - 1, "_b": J[1]}
        out[lab] = res
    ks = [f"c0>={k}" for k in range(1, 7)]
    jv = np.array([out["real"][k]["J"] for k in ks]); jb = np.stack([out["real"][k]["_b"] for k in ks], 1)
    Kb = np.argmax(jb, 1) + 1
    tab = {}
    for k in out["real"]:
        d = out["matched"][k]["J"] - out["placebo"][k]["J"]; db = out["matched"][k]["_b"] - out["placebo"][k]["_b"]
        tab[k] = {kk: v for kk, v in out["real"][k].items() if kk != "_b"}
        tab[k].update({"J_matched": out["matched"][k]["J"], "J_placebo": out["placebo"][k]["J"], "J_diff": d,
                       "J_diff_ci": L.pci(db), "p": L.p_from_boot(d, db)})
    return {"K_aligned": int(np.argmax(jv)) + 1, "K_boot_share": {int(k): float(np.mean(Kb == k)) for k in range(1, 7)},
            "rules": tab}


def races(o, D, td, Xs=XS):
    b = o["bars"]; lv = o["lv"]
    keep = ~lv.reason.isin([5, 7]).values
    # R10 fix: opposite levels are priced AS OF the decision bar (creation price + merge shifts at or before td);
    # the final lv.price leaked merges that happen after td.
    lid = np.flatnonzero(keep)
    la = lv.avail.values[keep].astype(np.int64); le = lv.end.values[keep].astype(np.int64)
    ls = lv.side.values[keep].astype(np.int64); lp = lv.price0.values[keep].astype(float)
    order = np.argsort(la, kind="stable"); la, le, ls, lp, lid = la[order], le[order], ls[order], lp[order], lid[order]
    sh = o["lv_shift"]
    first = np.searchsorted(sh.lv.values, lid); last = np.searchsorted(sh.lv.values, lid, side="right")
    sh_start = first.astype(np.int64); sh_cnt = (last - first).astype(np.int64)
    td = np.asarray(td, np.int64)
    lo = np.searchsorted(la, td - L.MAX_AGE - 2).astype(np.int64)
    hi = np.searchsorted(la, td, side="right").astype(np.int64)
    P = D.price.values.astype(float); s = D.side.values.astype(np.int64); A = D.A.values.astype(float)
    O, found = L.opp_level(b["close"], td, P, s, A, la, le, ls, lp, lo, hi, sh_start, sh_cnt,
                           sh.t.values.astype(np.int64), sh.px.values.astype(float))
    res = {"O_found": found}
    for X in Xs:
        code, tt, g = L.race(b["high"], b["low"], b["close"], b["seg"], td, P, s, A, O, X, L.HR)
        res[X] = (code, tt, g)
    return res


def add_races(objs, E, P):
    """Race outcome columns for each classification point: ALL (sweep bar), C1 (first class.), C2 (FB/AH)."""
    for D, key in ((E, "ds"), (P, "ds")):
        for col in ("ALL", "C1", "C2", "C3"):
            for X in XS:
                D[f"code_{col}_{X}"] = -9; D[f"tt_{col}_{X}"] = -1; D[f"g_{col}_{X}"] = np.nan
            D[f"Ofound_{col}"] = False
        for nm, o in objs.items():
            idx = np.flatnonzero(D[key].values == nm)
            if not len(idx):
                continue
            sub = D.iloc[idx]
            for col, tdcol in (("ALL", "ts"), ("C1", "td1"), ("C2", "td2"), ("C3", "td3")):
                td = sub[tdcol].values.copy()
                if col == "ALL":
                    td = np.where(sub.gap.values, -1, td)
                r = races(o, sub, td)
                D.iloc[idx, D.columns.get_loc(f"Ofound_{col}")] = r["O_found"]
                for X in XS:
                    code, tt, g = r[X]
                    D.iloc[idx, D.columns.get_loc(f"code_{col}_{X}")] = code
                    D.iloc[idx, D.columns.get_loc(f"tt_{col}_{X}")] = tt
                    D.iloc[idx, D.columns.get_loc(f"g_{col}_{X}")] = g


def race_stats(B, D, sel, col, X, dcol, w=None):
    code = D[f"code_{col}_{X}"].values[sel]; g = D[f"g_{col}_{X}"].values[sel]
    ww = np.ones(sel.sum()) if w is None else D[w].values[sel]
    dates = D[dcol].values[sel]
    dec = np.isin(code, (1, -1)).astype(float)
    cont = (code == 1).astype(float)
    a, ab = B.sums(dates, cont * dec * ww); gsum, gb = B.sums(dates, np.nan_to_num(g) * dec * ww)
    nd, ndb = B.sums(dates, dec * ww)
    pc = a / nd if nd > 0 else np.nan; gm = gsum / nd if nd > 0 else np.nan
    return {"n": int(sel.sum()), "n_dec": int(dec.sum()), "tie": float(np.mean(code == 0)) if len(code) else np.nan,
            "undecided": float(np.mean(code == 2)) if len(code) else np.nan,
            "censored": float(np.mean(code == 3)) if len(code) else np.nan,
            "P_cont": pc, "g": gm, "excess": pc - gm, "_pb": ab / np.maximum(ndb, 1e-12),
            "_eb": (ab - gb) / np.maximum(ndb, 1e-12), "k_cont": int((cont * dec).sum())}


# ============================================================================ approach band and expiry (A.4 5-6)
def S_lookup(o, sp, H, d):
    u = np.sort(o["S"][(H, sp)]["u"])
    return 1.0 - np.searchsorted(u, d, side="right") / len(u)


def approach(B, objs, sp):
    rows = []
    for nm, o in objs.items():
        sm = o["sm"]
        m = (sm.split.values == sp)
        s = sm[m]
        for H in HS:
            ok = s[f"r{H}"].values >= 0
            t = s[ok]
            rows.append(pd.DataFrame({"H": H, "d": t.d.values, "r": t[f"r{H}"].values.astype(float),
                                      "S": S_lookup(o, sp, H, t.d.values.astype(float)), "date": t.date.values}))
    A_ = pd.concat(rows, ignore_index=True)
    out = {}
    nb = 60; xc = (np.arange(nb) + 0.5) * 0.1
    for H in HS:
        a = A_[A_.H == H]
        k = np.clip((a.d.values / 0.1).astype(int), 0, nb - 1)
        hn, hnb = B.hist(a.date, k, nb); hr, hrb = B.hist(a.date, k, nb, w=a.r.values)
        hs, hsb = B.hist(a.date, k, nb, w=a.S.values)

        def cr(h1, h0, lev):
            y = np.where(h0 > 0, h1 / np.maximum(h0, 1e-12), 0)
            return L.crossing(xc, L.pava_dec(y, h0), lev)
        res = {"n": int(len(a))}
        for lab, h1, h1b in (("level", hr, hrb), ("S", hs, hsb)):
            for lev in (0.5, 0.8):
                pt = cr(h1, hn, lev); bs = np.array([cr(h1b[r], hnb[r], lev) for r in range(hnb.shape[0])])
                res[f"d{int(lev * 100)}_{lab}"] = pt; res[f"d{int(lev * 100)}_{lab}_ci"] = L.pci(bs)
                res[f"_b_d{int(lev * 100)}_{lab}"] = bs
        curve = np.where(hn > 0, hr / np.maximum(hn, 1), np.nan); curS = np.where(hn > 0, hs / np.maximum(hn, 1), np.nan)
        res["curve"] = {f"{xc[j]:.2f}": [round(float(curve[j]), 4), round(float(curS[j]), 4), int(hn[j])]
                        for j in range(0, 40, 2)}
        # reach edge by distance band (level minus S)
        for lo_, hi_ in ((0, 0.5), (0.5, 1), (1, 2), (2, 4), (4, 6)):
            mm = (a.d.values >= lo_) & (a.d.values < hi_)
            e, eb = ratio(B, a.date[mm], a.r.values[mm] - a.S.values[mm], np.ones(mm.sum()))
            res[f"edge_{lo_}-{hi_}"] = {"edge": e, "ci": L.pci(eb), "n": int(mm.sum())}
        out[H] = res
    # scaling d50 = c H^beta
    lh = np.log(np.array(HS, float))
    for lab in ("level", "S"):
        y = np.log([out[H][f"d50_{lab}"] for H in HS])
        beta = np.polyfit(lh, y, 1)[0]
        yb = np.log(np.stack([out[H][f"_b_d50_{lab}"] for H in HS], 1))
        okb = np.isfinite(yb).all(1)
        bb = np.array([np.polyfit(lh, yb[r], 1)[0] for r in np.flatnonzero(okb)])
        out[f"beta_{lab}"] = {"beta": float(beta), "ci": L.pci(bb), "c": float(np.exp(np.polyfit(lh, y, 1)[1]))}
    return out


def expiry_reach(B, objs, sp):
    rows = []
    for nm, o in objs.items():
        sm = o["sm"]
        m = (sm.split.values == sp) & (sm.d.values >= 0.25) & (sm.d.values <= 4.0) & (sm.r20.values >= 0)
        s = sm[m]
        rows.append(pd.DataFrame({"edge": s.r20.values - S_lookup(o, sp, 20, s.d.values.astype(float)),
                                  "age_days": s.age_days.values, "age_bars": s.age_bars.values,
                                  "d": s.d.values, "src": s.src.values, "date": s.date.values}))
    X = pd.concat(rows, ignore_index=True)
    out = {"days": [], "bars": []}
    for axis, buckets, col in (("days", AGE_DAYS, "age_days"), ("bars", AGE_BARS, "age_bars")):
        for lo, hi, lab in buckets:
            mm = (X[col].values >= lo) & (X[col].values <= hi)
            if mm.sum() < 30:
                out[axis].append({"bucket": lab, "n": int(mm.sum())}); continue
            e, eb = ratio(B, X.date[mm], X.edge.values[mm], np.ones(mm.sum()))
            out[axis].append({"bucket": lab, "n": int(mm.sum()), "edge": e, "ci": L.pci(eb), "p": L.p_from_boot(e, eb),
                              "mean_d": float(X.d.values[mm].mean())})
    return out


def expiry_reaction(B, E, P, N, sp):
    """Real-minus-placebo same-bar reclaim and reclaim-within-N by level age (days) at the sweep."""
    out = []
    for lo, hi, lab in AGE_DAYS:
        er = E[(E.split == sp) & (~E.gap) & (E.nmatch > 0) & (E.age_days >= lo) & (E.age_days <= hi) & (E.navail >= N)]
        pr = P[(P.split_real == sp) & (~P.gap) & (P.age_days >= lo) & (P.age_days <= hi) & (P.navail >= N)]
        row = {"bucket": lab, "n_real": int(len(er)), "n_plac": int(len(pr))}
        if len(er) >= 30 and len(pr) >= 30:
            for nmz, fr, fp in (("same_bar", er.c0.values == 0, pr.c0.values == 0),
                                ("within_N", (er.first_in.values >= 0) & (er.first_in.values < N),
                                 (pr.first_in.values >= 0) & (pr.first_in.values < N))):
                a, ab = ratio(B, er.date, fr.astype(float), np.ones(len(er)))
                b_, bb = ratio(B, pr.date_pair, fp * pr.w.values, pr.w.values)
                row[nmz] = {"real": a, "plac": b_, "diff": a - b_, "ci": L.pci(ab - bb), "p": L.p_from_boot(a - b_, ab - bb)}
        out.append(row)
    return out


# ============================================================================ double counting (A.5)
def double_count(objs):
    out = {}
    tot = {"raid_bars": 0, "ge2": 0, "ge3": 0, "ge2_side": 0, "ge2_close": 0, "multi_side_bars": 0}
    sums = {"raw_sum": 0.0, "raw_dd": 0.0, "d_sum": 0.0, "d_dd": 0.0}
    for nm, o in objs.items():
        ev = o["ev"]; lq = o["lq"]
        perbar = ev.groupby("ts").size()
        side = ev.groupby(["ts", "side"]).agg(n=("price", "size"), spr=("spread_atr", "first"))
        r = {"raid_bars": int(len(perbar)), "share_ge2": float((perbar >= 2).mean()), "share_ge3": float((perbar >= 3).mean()),
             "share_side_ge2": float((side.n >= 2).mean()),
             "share_multi_side_within_0.25ATR": float((side.spr[side.n >= 2] <= 0.25).mean()) if (side.n >= 2).any() else np.nan,
             "both_sides_same_bar": float((ev.groupby("ts").side.nunique() == 2).mean())}
        rb = lq[(lq.nB + lq.nS) > 0]
        r["overcount_raw"] = float(rb.raw_sum.abs().sum() / max(rb.raw_dd.abs().sum(), 1e-12))
        r["overcount_realised"] = float(rb.d_sum.abs().sum() / max(rb.d_dd.abs().sum(), 1e-12))
        r["share_bars_differ"] = float((np.abs(rb.d_sum - rb.d_dd) > 1e-9).mean())
        r["sat_sum"] = float((rb.liq_sum.abs() >= 0.999).mean()); r["sat_dd"] = float((rb.liq_dd.abs() >= 0.999).mean())
        flip = lambda pre, post: ((np.sign(pre) * np.sign(post)) < 0)
        r["flip_sum"] = float(flip(rb.pre_sum, rb.liq_sum).mean()); r["flip_dd"] = float(flip(rb.pre_dd, rb.liq_dd).mean())
        dDs = L.W_L * rb.d_sum.abs() / (L.W_S + L.W_M + L.W_L); dDd = L.W_L * rb.d_dd.abs() / (L.W_S + L.W_M + L.W_L)
        r["dD_sum_q50_q90_q99"] = [float(np.percentile(dDs, q)) for q in (50, 90, 99)]
        r["dD_dd_q50_q90_q99"] = [float(np.percentile(dDd, q)) for q in (50, 90, 99)]
        r["share_dD_sum_ge0.15"] = float((dDs >= 0.15).mean()); r["share_dD_dd_ge0.15"] = float((dDd >= 0.15).mean())
        r["max_abs_raw_sum"] = float(rb.raw_sum.abs().max())
        out[nm] = r
        tot["raid_bars"] += len(perbar); tot["ge2"] += int((perbar >= 2).sum()); tot["ge3"] += int((perbar >= 3).sum())
        tot["ge2_side"] += int((side.n >= 2).sum()); tot["multi_side_bars"] += int(len(side))
        tot["ge2_close"] += int((side.spr[side.n >= 2] <= 0.25).sum())
        for k in sums:
            sums[k] += float(rb[k].abs().sum())
    out["_pooled"] = {"raid_bars": tot["raid_bars"], "share_ge2": tot["ge2"] / tot["raid_bars"],
                      "share_ge3": tot["ge3"] / tot["raid_bars"], "share_side_ge2": tot["ge2_side"] / tot["multi_side_bars"],
                      "share_multi_side_within_0.25ATR": tot["ge2_close"] / max(tot["ge2_side"], 1),
                      "overcount_raw": sums["raw_sum"] / sums["raw_dd"], "overcount_realised": sums["d_sum"] / sums["d_dd"]}
    return out


# ============================================================================ main
def run(tf):
    t0 = time.time()
    objs = load_family(tf)
    E, P = concat_events(objs)
    alld = np.unique(np.concatenate([o["bars"]["dates"] for o in objs.values()]))
    B = Boot(alld, 1 if tf == "5m" else 2)
    R = {"tf": tf, "datasets": list(objs), "n_events": int(len(E)), "n_placebo": int(len(P))}
    EI, EO = E[E.split == 0], E[E.split == 1]
    PI, PO = P[P.split_real == 0], P[P.split_real == 1]
    # ---- calibration (IS), stability (OOS)
    cal = {}
    for lab, e, p in (("IS", EI, PI), ("OOS", EO, PO)):
        c = {"N": est_N(B, e)}
        c["p"] = est_p(B, e, c["N"]["N"])
        c["p50x"] = est_p50x(B, e)
        c["pen_q"] = pen_quantiles(e)
        c["K"] = est_K(B, e, p)
        c["M"] = est_M(B, e, p, c["K"]["K"])
        c["haz_reclaim"] = hazard_reclaim(B, e, p)
        cal[lab] = c
    N, p, K, M = cal["IS"]["N"]["N"], cal["IS"]["p"]["p"], cal["IS"]["K"]["K"], cal["IS"]["M"]["M"]
    R["cal"] = cal; R["params"] = {"N": N, "p": p, "K": K, "M": M}
    # per-dataset calibration (heterogeneity)
    R["cal_ds"] = {}
    for nm in objs:
        e = EI[EI.ds == nm]
        if len(e) < 100:
            continue
        cn = est_N(B, e); cp = est_p(B, e, cn["N"]); ck = est_K(B, e, PI[PI.ds == nm])
        cm = est_M(B, e, PI[PI.ds == nm], ck["K"])
        R["cal_ds"][nm] = {"N": cn["N"], "N_ci": cn["N_ci"], "p": cp["p"], "p_ci": cp["p_ci"], "K": ck["K"],
                           "K_ci": ck["K_ci"], "M": cm["M"], "M_ci": cm["M_ci"]}
    # ---- EXPLORATORY: horizon-aligned acceptance target
    aligned_targets(objs, E); aligned_targets(objs, P)
    R["K_aligned"] = {spl: est_K_aligned(B, E[E.split == sp], P[P.split_real == sp]) for spl, sp in (("IS", 0), ("OOS", 1))}
    # ---- classification with the IS-calibrated parameters
    for D in (E, P):
        sub, sub2, sub3, td1, td2, td3 = classify(D, N, p, K, M)
        D["sub"] = sub; D["sub2"] = sub2; D["sub3"] = sub3; D["td1"] = td1; D["td2"] = td2; D["td3"] = td3
    add_races(objs, E, P)
    subs = [s_ for s_ in SUBS if subtype_mask(E, s_, K, N)[0].any()]
    R["subtypes"] = subs
    freq = {}
    for nm in list(objs) + ["_pooled"]:
        e = E if nm == "_pooled" else E[E.ds == nm]
        row = {"n": int(len(e))}
        for s_ in ["GAP", "CENS"] + subs:
            if s_ == "CENS":
                k = int((e["sub"] == "CENS").sum())
            else:
                k = int((e["sub"] == "GAP").sum()) if s_ == "GAP" else int(subtype_mask(e, s_, K, N)[0].sum())
            row[s_] = (k, k / len(e), L.wilson(k, len(e)))
        freq[nm] = row
    R["freq"] = freq
    # time to resolution: bars from ts to the classification bar, and from it to the race resolution (X = 1)
    ttr = {}
    tdcol = {"C1": "td1", "C2": "td2", "C3": "td3"}
    for s_ in subs:
        m, col = subtype_mask(E, s_, K, N)
        tcl = (E[tdcol[col]] - E.ts).values[m]
        tt = E[f"tt_{col}_1.0"].values[m]; cd = E[f"code_{col}_1.0"].values[m]
        dec = np.isin(cd, (1, -1))
        ttr[s_] = {"n": int(m.sum()), "class_bars_q50_q80_q90": [float(np.percentile(tcl, q)) for q in (50, 80, 90)] if m.any() else None,
                   "race_bars_q50_q80_q90": [float(np.percentile(tt[dec], q)) for q in (50, 80, 90)] if dec.any() else None,
                   "race_decided_share": float(dec.mean()) if m.any() else None}
    R["ttr"] = ttr
    outc = {}
    pvals = []
    for X in XS:
        for spl in ("IS", "OOS"):
            e = E[E.split == (0 if spl == "IS" else 1)]; pp = P[P.split_real == (0 if spl == "IS" else 1)]
            for s_ in subs + ["ALL"]:
                selr, col = subtype_mask(e, s_, K, N); selp, _ = subtype_mask(pp, s_, K, N)
                selrm = selr & (e.nmatch.values > 0)
                rs = race_stats(B, e, selr, col, X, "date")
                rm = race_stats(B, e, selrm, col, X, "date")
                ps = race_stats(B, pp, selp, col, X, "date_pair", w="w")
                d = rm["excess"] - ps["excess"]; db = rm["_eb"] - ps["_eb"]
                dp = rm["P_cont"] - ps["P_cont"]; dpb = rm["_pb"] - ps["_pb"]
                key = f"{s_}|{spl}|X{X}"
                outc[key] = {"real": {k: v for k, v in rs.items() if not k.startswith("_")},
                             "real_ci_P": L.pci(rs["_pb"]), "real_ci_excess": L.pci(rs["_eb"]),
                             "real_p_excess": L.p_from_boot(rs["excess"], rs["_eb"]),
                             "real_matched": {k: v for k, v in rm.items() if not k.startswith("_")},
                             "placebo": {k: v for k, v in ps.items() if not k.startswith("_")},
                             "diff_excess": d, "diff_excess_ci": L.pci(db), "diff_excess_p": L.p_from_boot(d, db),
                             "diff_P": dp, "diff_P_ci": L.pci(dpb)}
                if X == 1.0 and s_ in subs:
                    pvals.append((f"{tf}|placebo|{key}", L.p_from_boot(d, db)))
                    pvals.append((f"{tf}|geometry|{key}", L.p_from_boot(rs["excess"], rs["_eb"])))
    R["outcomes"] = outc
    wpsr = {}
    for spl in ("IS", "OOS"):
        e = E[E.split == (0 if spl == "IS" else 1)]
        a_ = race_stats(B, e, (e["sub"] == "WP").values, "C1", 1.0, "date")
        b_ = race_stats(B, e, (e["sub"] == "SR").values, "C1", 1.0, "date")
        d = a_["excess"] - b_["excess"]; db = a_["_eb"] - b_["_eb"]
        wpsr[spl] = {"WP_excess": a_["excess"], "SR_excess": b_["excess"], "diff": d, "ci": L.pci(db), "p": L.p_from_boot(d, db)}
        pvals.append((f"{tf}|WPvsSR|{spl}", wpsr[spl]["p"]))
    R["wp_vs_sr"] = wpsr
    pds = {}
    for nm in objs:
        for spl in ("IS", "OOS"):
            e = E[(E.ds == nm) & (E.split == (0 if spl == "IS" else 1))]
            for s_ in subs + ["ALL"]:
                sel, col = subtype_mask(e, s_, K, N)
                cd = e[f"code_{col}_1.0"].values[sel]; g = e[f"g_{col}_1.0"].values[sel]
                dec = np.isin(cd, (1, -1)); k = int((cd[dec] == 1).sum()); nn = int(dec.sum())
                pds[f"{nm}|{s_}|{spl}"] = {"n": int(sel.sum()), "n_dec": nn,
                                           "P": k / nn if nn else np.nan, "ci": L.wilson(k, nn) if nn else (np.nan, np.nan),
                                           "excess": (k / nn - g[dec].mean()) if nn else np.nan}
    R["per_ds"] = pds
    # ---- approach band, expiry
    R["approach"] = {spl: approach(B, objs, sp) for spl, sp in (("IS", 0), ("OOS", 1))}
    R["expiry_reach"] = {spl: expiry_reach(B, objs, sp) for spl, sp in (("IS", 0), ("OOS", 1))}
    for spl in ("IS", "OOS"):
        for row in R["expiry_reach"][spl]["days"]:
            if "p" in row:
                pvals.append((f"{tf}|expiry_days|{spl}|{row['bucket']}", row["p"]))
    R["expiry_reaction"] = {spl: expiry_reaction(B, E, P, N, sp) for spl, sp in (("IS", 0), ("OOS", 1))}
    # ---- double counting
    R["double"] = double_count(objs)
    R["pvals"] = pvals
    R["n_variants"] = {"X": len(XS), "K_rules": 10, "H": len(HS), "age_axes": 2}
    # drop bootstrap arrays
    for spl in R["approach"]:
        for H in HS:
            for k in list(R["approach"][spl][H]):
                if k.startswith("_b_"):
                    del R["approach"][spl][H][k]
    E.to_pickle(L.OUT + f"E_{tf}.pkl"); P.to_pickle(L.OUT + f"P_{tf}.pkl")
    json.dump(R, open(L.OUT + f"res_{tf}.json", "w"), default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x),
              indent=1)
    print(tf, "done", f"{time.time() - t0:.0f}s", R["params"], flush=True)
    return R


if __name__ == "__main__":
    for tf in (sys.argv[1:] or L.TFS):
        run(tf)
