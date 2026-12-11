"""R10 check 3: independent re-implementation of the E17 core from the Part A text (no import of e17feat, e17core,
e17run or e17eval; only the raw-bar loader e17data.load is shared). For one dataset it rebuilds:
  ATR14/ATR100 (Wilder), vol percentile and tercile, pivots (L = 5, confirmed at p + 5), untaken pools (list scan,
  not a stack), prior-session extremes, structure bias, the scenario (T, I, a, b), valid windows, labels;
  the chronological 70/30 split with the 121-bar purge; the TEST fits of L0, L2 (own binning + own PAV isotonic),
  F3 and D6 (sklearn logistic on own design matrices), the U3 terminal band, P1 rolling OLS, the scenario trade.
It compares all of them with the TEST rows stored in out/<name>.npz and recomputes the per-dataset TEST metrics.
Red-team addition (descriptive): a GENERIC distance surface (touch rate of any level at distance a, from the
max excursions of all training origins, both sides) scored on the same scenario targets, to measure how much of the
L2 'liquidity skill' is generic geometry rather than something specific to the selected pool.
Usage: r10_indep.py NAME [NAME ...] -> out/r10/indep_<NAME>.json and out/r10/indep.txt"""
import json
import os
import sys
import time

import numpy as np
from sklearn.linear_model import LogisticRegression

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import e17data  # noqa: E402  (raw bars only)

HS = [5, 10, 20, 40, 60, 80, 100, 120]
HCHK = [5, 20, 60, 120]
EPS = 1e-4


def wilder(x, n):
    out = np.full(len(x), np.nan)
    out[n - 1] = np.mean(x[:n])
    for i in range(n, len(x)):
        out[i] = out[i - 1] + (x[i] - out[i - 1]) / n
    return out


def ema(x, n):
    a = 2.0 / (n + 1)
    out = np.empty(len(x))
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def pav_decreasing(x, y, w):
    """Weighted pool-adjacent-violators for a non-increasing fit; x sorted ascending."""
    blocks = []  # [sum_wy, sum_w, count]
    for yi, wi in zip(y, w):
        blocks.append([yi * wi, wi, 1])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] < blocks[-1][0] / blocks[-1][1]:
            b = blocks.pop()
            blocks[-1][0] += b[0]
            blocks[-1][1] += b[1]
            blocks[-1][2] += b[2]
    fit = []
    for s, ww, c in blocks:
        fit += [s / ww] * c
    return np.array(fit)


def build(name):
    df, meta = e17data.load(name)
    o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    bad = df.bad.values.astype(bool)
    seg = df.seg.values
    sess = df.sess.values.astype("datetime64[D]").astype(np.int64)
    n = len(c)
    tr = np.empty(n)
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])
    a14, a100 = wilder(tr, 14), wilder(tr, 100)
    pct = np.full(n, np.nan)
    for t in range(500 + 13, n):
        w = a14[t - 500:t]
        pct[t] = 100.0 * np.sum(w <= a14[t]) / 500.0
    terc = np.where(np.isnan(pct), -1, np.where(pct < 100 / 3, 0, np.where(pct < 200 / 3, 1, 2)))
    lvr = np.log(a14 / a100)
    e20 = ema(c, 20)
    # pools, bias, scenario levels at the close of every bar
    L = 5
    hp = np.zeros(0)
    lp = np.zeros(0)
    last_ph = last_pl = np.nan
    ph_used = pl_used = True
    bias = 0
    pdh = pdl = np.nan
    pdh_ok = pdl_ok = False
    ch_, cl_ = h[0], l[0]
    B = np.zeros(n, int)
    TU = np.full(n, np.nan)
    TD = np.full(n, np.nan)
    SU = np.full(n, np.nan)
    SD = np.full(n, np.nan)
    for t in range(n):
        if t > 0 and sess[t] != sess[t - 1]:
            pdh, pdl, pdh_ok, pdl_ok = ch_, cl_, True, True
            ch_, cl_ = h[t], l[t]
        else:
            ch_, cl_ = max(ch_, h[t]), min(cl_, l[t])
        hp = hp[hp >= h[t]]          # a swing high is taken when a later high exceeds it
        lp = lp[lp <= l[t]]
        if pdh_ok and h[t] > pdh:
            pdh_ok = False
        if pdl_ok and l[t] < pdl:
            pdl_ok = False
        p = t - L
        if p >= L:
            if np.all(h[p - L:p] < h[p]) and np.all(h[p + 1:t + 1] <= h[p]):
                hp = np.append(hp, h[p])
                last_ph, ph_used = h[p], False
            if np.all(l[p - L:p] > l[p]) and np.all(l[p + 1:t + 1] >= l[p]):
                lp = np.append(lp, l[p])
                last_pl, pl_used = l[p], False
        if not ph_used and c[t] > last_ph:
            bias, ph_used = 1, True
        if not pl_used and c[t] < last_pl:
            bias, pl_used = -1, True
        B[t] = bias
        a = a14[t]
        if not (a > 0):
            continue
        cu = hp[(hp >= c[t] + 0.25 * a) & (hp <= c[t] + 8 * a)]
        su = cu.min() if len(cu) else np.nan
        tu = su
        if pdh_ok and c[t] + 0.25 * a <= pdh <= c[t] + 8 * a and not (pdh >= tu):
            tu = pdh
        cd = lp[(lp <= c[t] - 0.25 * a) & (lp >= c[t] - 8 * a)]
        sd = cd.max() if len(cd) else np.nan
        td = sd
        if pdl_ok and c[t] - 8 * a <= pdl <= c[t] - 0.25 * a and not (pdl <= td):
            td = pdl
        TU[t], TD[t], SU[t], SD[t] = tu, td, su, sd
    # valid windows: no bad bar and no segment change in (t, t+k]
    nxt = np.full(n, n)
    brk = n
    for t in range(n - 1, -1, -1):
        nxt[t] = brk
        if bad[t] or (t > 0 and seg[t] != seg[t - 1]):
            brk = t
    validk = np.minimum(120, np.minimum(nxt - np.arange(n) - 1, n - 1 - np.arange(n)))
    tt = np.arange(n)
    ok = (tt >= 600) & (tt % meta["stride"] == 0) & ~bad & np.isfinite(a14) & (a14 > 0) & np.isfinite(pct) & \
        np.isfinite(a100) & (validk >= 1)
    orig = tt[ok]
    s = B[orig]
    T = np.where(s == 1, TU[orig], np.where(s == -1, TD[orig], np.nan))
    I = np.where(s == 1, SD[orig], np.where(s == -1, SU[orig], np.nan))
    scen = (s != 0) & np.isfinite(T) & np.isfinite(I)
    at, ct = a14[orig], c[orig]
    A = np.where(scen, s * (T - ct) / at, np.nan)
    Bd = np.where(scen, s * (ct - I) / at, np.nan)
    N = len(orig)
    vk = validk[orig]
    tT = np.full(N, 999)
    tI = np.full(N, 999)
    XU = np.full((N, 8), np.nan)
    XD = np.full((N, 8), np.nan)
    ZH = np.full((N, 8), np.nan)
    for i in range(N):
        t = orig[i]
        k = vk[i]
        hh, ll = h[t + 1:t + k + 1], l[t + 1:t + k + 1]
        for j, H in enumerate(HS):
            if k >= H:
                ZH[i, j] = (c[t + H] - c[t]) / at[i]
                XU[i, j] = (hh[:H].max() - c[t]) / at[i]
                XD[i, j] = (c[t] - ll[:H].min()) / at[i]
        if scen[i]:
            ht = np.flatnonzero(hh >= T[i]) if s[i] == 1 else np.flatnonzero(ll <= T[i])
            hi_ = np.flatnonzero(ll <= I[i]) if s[i] == 1 else np.flatnonzero(hh >= I[i])
            tT[i] = ht[0] + 1 if len(ht) else 999
            tI[i] = hi_[0] + 1 if len(hi_) else 999
    feat = dict(o=o, h=h, l=l, c=c, a14=a14, lvr=lvr, pct=pct, terc=terc, e20=e20, bias=B)
    return df, meta, feat, dict(orig=orig, s=s, scen=scen, T=T, I=I, A=A, Bd=Bd, vk=vk, tT=tT, tI=tI, ZH=ZH,
                                XU=XU, XD=XD, terc=terc[orig], lvr=lvr[orig], at=at, ct=ct)


def logit_fp(Xtr, ytr, Xev):
    mu, sd = Xtr.mean(0), Xtr.std(0)
    sd[sd == 0] = 1
    m = LogisticRegression(C=1.0, max_iter=300).fit((Xtr - mu) / sd, ytr)
    return np.clip(m.predict_proba((Xev - mu) / sd)[:, 1], EPS, 1 - EPS)


def metrics(p, y, p0):
    bs, bs0 = ((p - y) ** 2).mean(), ((p0 - y) ** 2).mean()
    pp = np.clip(p, 1e-6, 1 - 1e-6)
    bins = np.clip((pp * 10).astype(int), 0, 9)
    ece = sum(abs(pp[bins == b].sum() - y[bins == b].sum()) for b in range(10)) / len(y)
    return dict(bss=float(1 - bs / bs0), ece=float(ece), citl=float(p.mean() - y.mean()), n=int(len(y)))


def trade(o, h, l, c, t, s, T, I, tick, H, cost, pct, vk):
    if vk < H or s == 0:
        return np.nan, np.nan
    en = o[t + 1]
    if s * (en - I) <= 0 or s * (T - en) <= 0:
        return np.nan, np.nan
    px = None
    for k in range(1, H + 1):
        b = t + k
        if k > 1 and s * (o[b] - I) <= 0:
            px = o[b]
            break
        if k > 1 and s * (o[b] - T) >= 0:
            px = o[b]
            break
        stop = (l[b] <= I) if s == 1 else (h[b] >= I)
        tgt = (h[b] >= T + tick) if s == 1 else (l[b] <= T - tick)
        if stop:
            px = I
            break
        if tgt:
            px = T
            break
    if px is None:
        px = c[t + H]
    g = s * (px - en)
    cc = cost * en if pct else cost
    den = abs(c[t] - I)
    return g / den, (g - cc) / den


def main(name):
    t0 = time.time()
    df, meta, F, X = build(name)
    z = dict(np.load(os.path.join(EXP, "out", f"{name}.npz")))
    orig = X["orig"]
    N = len(orig)
    e0 = int(0.7 * N)
    ev = np.arange(e0, N)
    tr = np.flatnonzero(orig + 121 <= orig[e0])
    res = {"name": name, "n_origins": N, "n_train": int(len(tr)), "n_test": int(len(ev)),
           "train_last_label_bar": int(orig[tr].max() + 120), "first_test_origin": int(orig[e0])}
    zt = z["split"] == 4
    # --- structural agreement with the stored TEST rows
    res["test_origins_equal"] = bool(np.array_equal(orig[ev], z["t"][zt]))
    sc_me = np.where(X["scen"], X["s"], 0)[ev]
    res["s_equal"] = bool(np.array_equal(sc_me, z["s"][zt]))
    res["scen_equal"] = bool(np.array_equal(X["scen"][ev], z["scen"][zt]))
    res["a_maxdiff"] = float(np.nanmax(np.abs(X["A"][ev] - z["a"][zt])))
    res["b_maxdiff"] = float(np.nanmax(np.abs(X["Bd"][ev] - z["b"][zt])))
    res["terc_equal"] = bool(np.array_equal(X["terc"][ev], z["terc"][zt]))
    res["lvr_maxdiff"] = float(np.nanmax(np.abs(X["lvr"][ev] - z["lvr"][zt])))
    res["tT_equal"] = bool(np.array_equal(np.where(X["scen"], X["tT"], 999)[ev], z["tT"][zt]))
    # --- per H fits and metrics
    s, scen, A, Bd, lvr, terc, ZH = X["s"], X["scen"], X["A"], X["Bd"], X["lvr"], X["terc"], X["ZH"]
    c, at = F["c"], X["at"]
    m5 = lambda L: (c[orig] - c[orig - L]) / (at * np.sqrt(L))  # noqa: E731
    Xd = np.nan_to_num(np.column_stack([m5(5), m5(20), m5(60), s, (c[orig] - F["e20"][orig]) / at,
                                        F["pct"][orig] / 100, lvr]))
    edges = np.arange(0.25, 8.0001, 0.25)
    ctr_ = 0.5 * (edges[:-1] + edges[1:])
    res["H"] = {}
    for H in HCHK:
        hi = HS.index(H)
        d = {}
        lab = X["vk"] >= H
        yl = np.where(scen & lab, (X["tT"] <= H).astype(float), np.nan)
        yf = np.where(scen & lab, ((X["tT"] <= H) & (X["tT"] < X["tI"])).astype(float), np.nan)
        zh = ZH[:, hi]
        yd = np.where(np.isfinite(zh) & (zh != 0), (zh > 0).astype(float), np.nan)
        d["labels_equal"] = bool(np.array_equal(yl[ev], z["yliq"][zt, hi], equal_nan=True) and
                                 np.array_equal(yf[ev], z["yfp"][zt, hi], equal_nan=True) and
                                 np.array_equal(yd[ev], z["ydir"][zt, hi], equal_nan=True))
        # liquidity: L0, L2
        trm = tr[np.isfinite(yl[tr])]
        evm = ev[np.isfinite(yl[ev])]
        bi = np.clip(np.searchsorted(edges, A[trm], side="right") - 1, 0, len(edges) - 2)
        kk = np.bincount(bi, weights=yl[trm], minlength=31)
        nn = np.bincount(bi, minlength=31)
        msk = nn > 0
        fit = np.clip(pav_decreasing(ctr_[msk], kk[msk] / nn[msk], nn[msk]), EPS, 1 - EPS)
        # value per bin (bins with no training data take the fit of the nearest populated centre, as in
        # sklearn's out_of_bounds='clip' + linear interpolation between populated centres)
        surf = np.interp(ctr_, ctr_[msk], fit)
        be = np.clip(np.searchsorted(edges, A[evm], side="right") - 1, 0, len(edges) - 2)
        pL2 = np.clip(surf[be], EPS, 1 - EPS)
        p0 = np.full(len(evm), np.clip(yl[trm].mean(), EPS, 1 - EPS))
        y = yl[evm]
        d["L2"] = metrics(pL2, y, p0)
        zrow = np.searchsorted(z["t"][zt], orig[evm])
        d["L2_pred_maxdiff_vs_npz"] = float(np.max(np.abs(pL2 - z["pliq"][zt][zrow, hi, 2])))
        d["L2_npz_metrics"] = metrics(z["pliq"][zt][zrow, hi, 2], y, z["pliq"][zt][zrow, hi, 0])
        # GENERIC distance surface: touch rate of any level at distance a over H, all training origins, both sides
        ex = np.r_[X["XU"][tr, hi], X["XD"][tr, hi]]
        ex = np.sort(ex[np.isfinite(ex)])
        pg = np.clip(1.0 - np.searchsorted(ex, A[evm], side="left") / len(ex), EPS, 1 - EPS)
        d["GENERIC"] = metrics(pg, y, p0)
        # first passage F3
        q = np.clip(Bd / (A + Bd), EPS, 1 - EPS)
        Xf = np.column_stack([np.log(q / (1 - q)), np.log((A + Bd) / np.sqrt(H)), lvr])
        trf = tr[np.isfinite(yf[tr])]
        evf = ev[np.isfinite(yf[ev])]
        pF3 = logit_fp(Xf[trf], yf[trf], Xf[evf])
        d["F3"] = metrics(pF3, yf[evf], np.full(len(evf), np.clip(yf[trf].mean(), EPS, 1 - EPS)))
        zrow = np.searchsorted(z["t"][zt], orig[evf])
        d["F3_pred_maxdiff_vs_npz"] = float(np.max(np.abs(pF3 - z["pfp"][zt][zrow, hi, 3])))
        # direction D6
        trd = tr[np.isfinite(yd[tr])]
        evd = ev[np.isfinite(yd[ev])]
        pD6 = logit_fp(Xd[trd], yd[trd], Xd[evd])
        d["D6"] = metrics(pD6, yd[evd], np.full(len(evd), np.clip(yd[trd].mean(), EPS, 1 - EPS)))
        zrow = np.searchsorted(z["t"][zt], orig[evd])
        d["D6_pred_maxdiff_vs_npz"] = float(np.max(np.abs(pD6 - z["pdir"][zt][zrow, hi, 5])))
        # U3 terminal band
        trz = tr[np.isfinite(zh[tr])]
        evz = ev[np.isfinite(zh[ev])]
        cov = np.zeros(len(evz), bool)
        for g in range(3):
            mg = terc[trz] == g
            qq = np.quantile(zh[trz][mg], [0.1, 0.9]) if mg.sum() > 50 else np.quantile(zh[trz], [0.1, 0.9])
            me = terc[evz] == g
            cov[me] = (zh[evz][me] >= qq[0]) & (zh[evz][me] <= qq[1])
        d["U3_cov"] = float(cov.mean())
        zrow = np.searchsorted(z["t"][zt], orig[evz])
        d["U3_cov_npz"] = float(np.nanmean(z["interm"][zt][zrow, hi, 1]))
        # P1 rolling OLS vs RW (PMAE)
        w = 100
        xx = np.arange(w) - (w - 1) / 2
        beta = np.array([np.dot(xx, c[t - w + 1:t + 1]) / np.dot(xx, xx) for t in orig[evz]])
        kk_ = np.arange(1, H + 1)
        err1 = err0 = 0.0
        for r, t in enumerate(orig[evz]):
            zz = (c[t + 1:t + H + 1] - c[t]) / at[evz[0] - evz[0] + np.searchsorted(orig, t)]
            err0 += np.abs(zz).mean()
            err1 += np.abs(kk_ * beta[r] / at[np.searchsorted(orig, t)] - zz).mean()
        d["P1_ratio"] = float(err1 / err0)
        d["P1_ratio_npz"] = float(np.nansum(z["pmae"][zt][zrow, hi, 1]) / np.nansum(z["pmae"][zt][zrow, hi, 0]))
        # trade
        g_, n_ = [], []
        for i in ev:
            if not scen[i]:
                continue
            gg, nt = trade(F["o"], F["h"], F["l"], c, orig[i], s[i], X["T"][i], X["I"][i], meta["tick"], H,
                           meta["cost_rt"], meta["pct"], X["vk"][i])
            g_.append(gg)
            n_.append(nt)
        g_, n_ = np.array(g_), np.array(n_)
        d["trade_n"] = int(np.isfinite(n_).sum())
        d["trade_gross_R"] = float(np.nanmean(g_))
        d["trade_net_R"] = float(np.nanmean(n_))
        d["trade_net_R_npz"] = float(np.nanmean(z["tr_netR"][zt][:, hi]))
        d["trade_n_npz"] = int(np.isfinite(z["tr_netR"][zt][:, hi]).sum())
        res["H"][H] = d
    res["sec"] = round(time.time() - t0, 1)
    return res


if __name__ == "__main__":
    for nm in sys.argv[1:]:
        r = main(nm)
        json.dump(r, open(os.path.join(EXP, "out", "r10", f"indep_{nm}.json"), "w"), indent=1)
        lines = [f"== {nm} ({r['sec']} s): origins {r['n_origins']} train {r['n_train']} test {r['n_test']}; "
                 f"last training label bar {r['train_last_label_bar']} < first TEST origin {r['first_test_origin']}: "
                 f"{r['train_last_label_bar'] < r['first_test_origin']}",
                 f"   TEST origins equal {r['test_origins_equal']}; s {r['s_equal']}; scen {r['scen_equal']}; "
                 f"a maxdiff {r['a_maxdiff']:.2e}; b maxdiff {r['b_maxdiff']:.2e}; terc {r['terc_equal']}; "
                 f"lvr maxdiff {r['lvr_maxdiff']:.2e}; tT {r['tT_equal']}"]
        for H, d in r["H"].items():
            lines.append(
                f"   H={H}: labels equal {d['labels_equal']} | L2 BSS {d['L2']['bss']:.4f} (npz preds {d['L2_npz_metrics']['bss']:.4f}) "
                f"ECE {d['L2']['ece']:.4f} pred maxdiff {d['L2_pred_maxdiff_vs_npz']:.1e} | GENERIC BSS {d['GENERIC']['bss']:.4f} "
                f"ECE {d['GENERIC']['ece']:.4f} CITL {d['GENERIC']['citl']:+.4f} | F3 BSS {d['F3']['bss']:.4f} maxdiff "
                f"{d['F3_pred_maxdiff_vs_npz']:.1e} | D6 BSS {d['D6']['bss']:.4f} maxdiff {d['D6_pred_maxdiff_vs_npz']:.1e} | "
                f"U3 cov {d['U3_cov']:.4f} (npz {d['U3_cov_npz']:.4f}) | P1 {d['P1_ratio']:.4f} (npz {d['P1_ratio_npz']:.4f}) | "
                f"trade n {d['trade_n']}/{d['trade_n_npz']} net R {d['trade_net_R']:.4f} (npz {d['trade_net_R_npz']:.4f}) "
                f"gross {d['trade_gross_R']:.4f}")
        print("\n".join(lines), flush=True)
        with open(os.path.join(EXP, "out", "r10", "indep.txt"), "a") as fh:
            fh.write("\n".join(lines) + "\n")
