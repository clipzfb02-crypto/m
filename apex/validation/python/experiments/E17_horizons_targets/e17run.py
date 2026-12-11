"""E17 runner: per dataset, build causal features and forward labels, fit every pre-registered model on each split's
training origins (walk-forward folds wf1..wf4 on DEV, then the final DEV -> TEST fit) and store the out-of-sample
predictions and outcomes in out/<name>.npz. Usage: e17run.py NAME [NAME ...]"""
import os
import sys
import time
import warnings

import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e17core as K  # noqa: E402
import e17data  # noqa: E402
import e17feat  # noqa: E402

warnings.filterwarnings("ignore")
OUT = os.path.join(HERE, "out")
HS = np.array([5, 10, 20, 40, 60, 80, 100, 120])
LMH = (20, 60, 120)
SPLITS = [("wf1", 0.3, 0.4), ("wf2", 0.4, 0.5), ("wf3", 0.5, 0.6), ("wf4", 0.6, 0.7), ("test", 0.7, 1.0)]
PURGE = 121
EPS = 1e-4
SEED = 20261128
M_RAND = 3
A_EDGES = np.arange(0.25, 8.0001, 0.25)


def clip(p):
    return np.clip(p, EPS, 1 - EPS)


def cell_rate(ctr, ytr, cev, ncell):
    k = np.bincount(ctr, weights=ytr, minlength=ncell)
    n = np.bincount(ctr, minlength=ncell)
    r = (k + 1.0) / (n + 2.0)
    return r[cev]


def logit_fit_predict(Xtr, ytr, Xev):
    mu = Xtr.mean(0)
    sd = Xtr.std(0)
    sd[sd == 0] = 1.0
    m = LogisticRegression(C=1.0, max_iter=300)
    m.fit((Xtr - mu) / sd, ytr)
    return clip(m.predict_proba((Xev - mu) / sd)[:, 1]), m


def iso_surface(atr_, ytr, aev):
    b = np.clip(np.searchsorted(A_EDGES, atr_, side="right") - 1, 0, len(A_EDGES) - 2)
    be = np.clip(np.searchsorted(A_EDGES, aev, side="right") - 1, 0, len(A_EDGES) - 2)
    nb = len(A_EDGES) - 1
    k = np.bincount(b, weights=ytr, minlength=nb)
    n = np.bincount(b, minlength=nb)
    ctr = 0.5 * (A_EDGES[:-1] + A_EDGES[1:])
    m = n > 0
    iso = IsotonicRegression(increasing=False, out_of_bounds="clip", y_min=EPS, y_max=1 - EPS)
    iso.fit(ctr[m], k[m] / n[m], sample_weight=n[m])
    return clip(iso.predict(ctr[be]))


def brownian_race(a, b, sig, H, nterm=300):
    W = a + b
    x = b
    u = x / W
    nn = np.arange(1, nterm + 1)[:, None]
    term = 2.0 * ((-1.0) ** (nn + 1)) / (nn * np.pi) * np.sin(nn * np.pi * x[None, :] / W[None, :]) * \
        np.exp(-(nn ** 2) * np.pi ** 2 * sig ** 2 * H / (2.0 * W[None, :] ** 2))
    return clip(u - term.sum(0))


def kalman_fit(c, A, bad, t_end):
    burn = 600
    A = A.copy()
    A[~np.isfinite(A)] = A[np.isfinite(A)][0]  # first 13 warm-up bars only (before the 600-bar burn-in)

    def nll(x):
        r, qm, qb = np.exp(x)
        ll, _, _ = K.kalman_llt(c, A, bad, r, qm, qb, t_end, burn)
        return -ll if np.isfinite(ll) else 1e300

    best = None
    for x0 in (np.log([0.3, 0.5, 0.005]), np.log([0.05, 0.9, 0.0005])):
        res = minimize(nll, x0, method="Nelder-Mead", options=dict(maxiter=400, xatol=1e-3, fatol=1e-2))
        if best is None or res.fun < best.fun:
            best = res
    r, qm, qb = np.exp(best.x)
    _, mu, be = K.kalman_llt(c, A, bad, r, qm, qb, t_end, burn)
    return (r, qm, qb, -best.fun), mu, be


def run(name):
    t0 = time.time()
    df, meta = e17data.load(name)
    f = e17feat.compute(df)
    n = len(df)
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    bad = df.bad.values.astype(bool)
    seg = df.seg.values.astype(np.int64)
    atr = f["atr14"]
    nb = K.next_break(bad, seg)
    tt = np.arange(n)
    vk_all = np.minimum(120, np.minimum(nb - tt - 1, n - 1 - tt))
    ok = (tt >= 600) & (tt % meta["stride"] == 0) & ~bad & np.isfinite(atr) & np.isfinite(f["pct"]) & \
        np.isfinite(f["atr100"]) & (vk_all >= 1) & (atr > 0)
    orig = tt[ok]
    validk = vk_all[ok].astype(np.int64)
    N = len(orig)
    s = f["bias"][orig].astype(np.int64)
    T = np.where(s == 1, f["tgt_up"][orig], np.where(s == -1, f["tgt_dn"][orig], np.nan))
    I = np.where(s == 1, f["sw_dn"][orig], np.where(s == -1, f["sw_up"][orig], np.nan))
    scen = (s != 0) & np.isfinite(T) & np.isfinite(I)
    T = np.where(scen, T, np.nan)
    I = np.where(scen, I, np.nan)
    s_sc = np.where(scen, s, 0)
    at = atr[orig]
    ct = c[orig]
    a_d = np.where(scen, s * (T - ct) / at, np.nan)
    b_d = np.where(scen, s * (ct - I) / at, np.nan)
    Z, tT, tI, XU, XD = K.forward(h, l, c, atr, orig, s_sc, T, I, validk)
    print(f"[{name}] n={n} origins={N} scen={scen.sum()} build {time.time()-t0:.1f}s", flush=True)

    # trades: scenario, mirror
    tick = meta["tick"]
    st, ent, kev, pev, tie = K.trade(o, h, l, c, orig, s_sc, T, I, tick, validk)
    stm, entm, kevm, pevm, tiem = K.trade(o, h, l, c, orig, -s_sc, I, T, tick, validk)

    def trade_R(stx, entx, kevx, pevx, sx, Ix, denom_px, origx, vkx, ctx):
        R = len(origx)
        netR = np.full((R, 8), np.nan)
        grossR = np.full((R, 8), np.nan)
        netA = np.full((R, 8), np.nan)
        grossA = np.full((R, 8), np.nan)
        outc = np.full((R, 8), -9, np.int64)
        for hi, H in enumerate(HS):
            m = (stx == 0) & (vkx >= H)
            ev = m & (kevx <= H)
            px = np.where(ev, pevx, c[np.minimum(origx + H, n - 1)])
            g = sx * (px - entx)
            cost = meta["cost_rt"] * entx if meta["pct"] else meta["cost_rt"]
            nt = g - cost
            grossR[m, hi] = g[m] / denom_px[m]
            netR[m, hi] = nt[m] / denom_px[m]
            grossA[m, hi] = g[m] / atr[origx[m]]
            netA[m, hi] = nt[m] / atr[origx[m]]
            stop = ev & (sx * (pevx - Ix) <= 0)
            oc = np.where(ev, np.where(stop, -1, 1), 0)
            outc[m, hi] = oc[m]
        return netR, grossR, netA, grossA, outc

    den_sc = np.abs(ct - I)
    tr_netR, tr_grossR, tr_netA, tr_grossA, tr_out = trade_R(st, ent, kev, pev, s_sc, I, den_sc, orig, validk, ct)
    mi_netR, _, _, _, _ = trade_R(stm, entm, kevm, pevm, -s_sc, T, np.abs(ct - T), orig, validk, ct)

    # matched random entries, sampled within the same evaluation block
    rng = np.random.default_rng(SEED + sum(map(ord, name)))
    block = np.full(N, -1)
    for si, (_, p0, p1) in enumerate(SPLITS):
        e0, e1 = int(p0 * N), (N if p1 >= 1.0 else int(p1 * N))
        block[e0:e1] = si
    rand_netR = np.full((N, 8), np.nan)
    sc_idx = np.flatnonzero(scen & (block >= 0) & (st == 0))
    for si in range(len(SPLITS)):
        rows = sc_idx[block[sc_idx] == si]
        pool = np.flatnonzero((block == si) & (validk >= 120))
        if len(rows) == 0 or len(pool) == 0:
            continue
        pick = rng.choice(pool, size=(len(rows), M_RAND))
        acc = np.zeros((len(rows), 8))
        cnt = np.zeros((len(rows), 8))
        for m_ in range(M_RAND):
            pj = pick[:, m_]
            oj = orig[pj]
            sj = s_sc[rows]
            Tj = c[oj] + sj * a_d[rows] * atr[oj]
            Ij = c[oj] - sj * b_d[rows] * atr[oj]
            stj, entj, kevj, pevj, _ = K.trade(o, h, l, c, oj, sj, Tj, Ij, tick, validk[pj])
            nr, _, _, _, _ = trade_R(stj, entj, kevj, pevj, sj, Ij, np.abs(c[oj] - Ij), oj, validk[pj], c[oj])
            good = np.isfinite(nr)
            acc += np.where(good, nr, 0.0)
            cnt += good
        rand_netR[rows] = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
    print(f"[{name}] trades {time.time()-t0:.1f}s", flush=True)

    # labels per H
    Hidx = HS
    ZH = np.stack([np.where(validk >= H, Z[:, H], np.nan) for H in HS], 1).astype(float)
    ydir = np.where(np.isfinite(ZH) & (ZH != 0), (ZH > 0).astype(float), np.nan)
    yliq = np.full((N, 8), np.nan)
    yfp = np.full((N, 8), np.nan)
    for hi, H in enumerate(HS):
        m = scen & (validk >= H)
        yliq[m, hi] = (tT[m] <= H).astype(float)
        yfp[m, hi] = ((tT[m] <= H) & (tT[m] < tI[m])).astype(float)
    ymag = np.abs(ZH)
    lvr = f["lvr"][orig]
    terc = f["terc"][orig].astype(np.int64)
    regime = f["regime"][orig].astype(np.int64)
    beta100 = K.rolling_slope(c, 100)[orig]
    zema = f["zema"][orig]
    e2050 = (f["e20"][orig] > f["e50"][orig]).astype(np.int64)
    zq_feat = zema
    Xdir = np.column_stack([f["m5"][orig], f["m20"][orig], f["m60"][orig], s, zema, f["pct"][orig] / 100.0, lvr])
    Xdir = np.nan_to_num(Xdir)
    cellreg = np.where(s == 0, -1, regime * 2 + (s > 0))

    # event arrays for invalidation
    biasall = f["bias"]
    ev = dict(I1=((biasall == -1), (biasall == 1)), I2=(f["I2_bull"], f["I2_bear"]),
              I3=(f["vshock"], f["vshock"]), I5=(f["I5_bull"], f["I5_bear"]))
    fired = {}
    for H in LMH:
        j = H // 4
        fr = np.zeros((N, 5), bool)
        for ri, rn in enumerate(("I1", "I2", "I3", "I4", "I5")):
            if rn == "I4":
                rr = f["reg_run"]
                fr[:, ri] = rr[np.minimum(orig + j, n - 1)] != rr[orig]
            else:
                eb, es_ = ev[rn]
                cb = K.fire_count(eb.astype(np.bool_), orig, j)
                ce = K.fire_count(es_.astype(np.bool_), orig, j)
                fr[:, ri] = np.where(s_sc == 1, cb > 0, np.where(s_sc == -1, ce > 0, False))
        fired[H] = fr

    store = {k: [] for k in ("split", "pos")}
    outs = {}

    def put(key, arr):
        outs.setdefault(key, []).append(arr)

    kal_params = []
    for si, (sname, p0, p1) in enumerate(SPLITS):
        e0, e1 = int(p0 * N), (N if p1 >= 1.0 else int(p1 * N))
        ev_ = np.arange(e0, e1)
        tr_ = np.flatnonzero(orig + PURGE <= orig[e0])
        if len(tr_) < 500:
            print(f"[{name}] split {sname}: too few training origins ({len(tr_)}), skipped", flush=True)
            continue
        store["split"].append(np.full(len(ev_), si))
        store["pos"].append(ev_)
        sig1 = np.nanstd(Z[tr_, 1])
        # ---------------- directional
        pdir = np.full((len(ev_), 8, 6), np.nan)
        for hi, H in enumerate(HS):
            yt = ydir[tr_, hi]
            m = np.isfinite(yt)
            trm, ytm = tr_[m], yt[m]
            pdir[:, hi, 0] = clip(np.full(len(ev_), ytm.mean()))
            pdir[:, hi, 1] = cell_rate(e2050[trm], ytm, e2050[ev_], 2)
            msg = np.sign(c[orig] - c[orig - H]).astype(np.int64) + 1
            pdir[:, hi, 2] = cell_rate(msg[trm], ytm, msg[ev_], 3)
            cuts = np.quantile(zq_feat[trm], [0.2, 0.4, 0.6, 0.8])
            zq = np.searchsorted(cuts, zq_feat)
            pdir[:, hi, 3] = cell_rate(zq[trm], ytm, zq[ev_], 5)
            pdir[:, hi, 4] = cell_rate(s[trm] + 1, ytm, s[ev_] + 1, 3)
            pdir[:, hi, 5], _ = logit_fit_predict(Xdir[trm], ytm, Xdir[ev_])
        put("pdir", pdir)
        # ---------------- liquidity and first passage
        pliq = np.full((len(ev_), 8, 4), np.nan)
        pfp = np.full((len(ev_), 8, 4), np.nan)
        pwin_clim = np.full((len(ev_), 8), np.nan)
        se = scen[ev_]
        ae, be_, lve = a_d[ev_][se], b_d[ev_][se], lvr[ev_][se]
        for hi, H in enumerate(HS):
            m = scen[tr_] & np.isfinite(yliq[tr_, hi])
            trm = tr_[m]
            if m.sum() < 200 or se.sum() == 0:
                continue
            yl = yliq[trm, hi]
            yf = yfp[trm, hi]
            atr_, btr_, lvt = a_d[trm], b_d[trm], lvr[trm]
            pl = np.full((se.sum(), 4), np.nan)
            pl[:, 0] = clip(np.full(se.sum(), yl.mean()))
            pl[:, 1] = clip(2 * norm.cdf(-ae / (sig1 * np.sqrt(H))))
            pl[:, 2] = iso_surface(atr_, yl, ae)
            Xl = np.column_stack([np.log(atr_), np.log(atr_) ** 2, lvt])
            Xle = np.column_stack([np.log(ae), np.log(ae) ** 2, lve])
            pl[:, 3], _ = logit_fit_predict(Xl, yl, Xle)
            pliq[se, hi, :] = pl
            pf = np.full((se.sum(), 4), np.nan)
            pf[:, 0] = clip(np.full(se.sum(), yf.mean()))
            pf[:, 1] = clip(be_ / (ae + be_))
            pf[:, 2] = brownian_race(ae, be_, sig1, H)
            q = clip(btr_ / (atr_ + btr_))
            qe = clip(be_ / (ae + be_))
            Xf = np.column_stack([np.log(q / (1 - q)), np.log((atr_ + btr_) / np.sqrt(H)), lvt])
            Xfe = np.column_stack([np.log(qe / (1 - qe)), np.log((ae + be_) / np.sqrt(H)), lve])
            pf[:, 3], _ = logit_fit_predict(Xf, yf, Xfe)
            pfp[se, hi, :] = pf
            nr = tr_netR[trm, hi]
            nr = nr[np.isfinite(nr)]
            if len(nr):
                pwin_clim[se, hi] = (nr > 0).mean()
        put("pliq", pliq)
        put("pfp", pfp)
        put("pwin_clim", pwin_clim)
        # ---------------- magnitude
        qmag = np.full((len(ev_), 8, 4, 3), np.nan)
        taus = np.array([0.1, 0.5, 0.9])
        for hi, H in enumerate(HS):
            yt = ymag[tr_, hi]
            m = np.isfinite(yt)
            trm, ytm = tr_[m], yt[m]
            qmag[:, hi, 0, :] = np.quantile(ytm, taus)[None, :]
            qmag[:, hi, 1, :] = (sig1 * np.sqrt(H) * norm.ppf((1 + taus) / 2))[None, :]
            for g in range(3):
                mg = terc[trm] == g
                qg = np.quantile(ytm[mg], taus) if mg.sum() > 50 else np.quantile(ytm, taus)
                qmag[terc[ev_] == g, hi, 2, :] = qg[None, :]
            yu = ytm * np.exp(lvr[trm] / 2)
            qu = np.quantile(yu, taus)
            qmag[:, hi, 3, :] = qu[None, :] * np.exp(-lvr[ev_] / 2)[:, None]
        put("qmag", qmag)
        # ---------------- bands per k (U0, U3, U4)
        kk = np.arange(1, 121)
        U0 = np.full((121, 3), np.nan)
        U3 = np.full((3, 121, 3), np.nan)
        for k in kk:
            m = validk[tr_] >= k
            zk = Z[tr_[m], k].astype(float)
            U0[k] = np.quantile(zk, taus)
            for g in range(3):
                mg = terc[tr_[m]] == g
                U3[g, k] = np.quantile(zk[mg], taus) if mg.sum() > 50 else U0[k]
        U4 = np.zeros((121, 3))
        U4[:, 0] = -1.2816 * sig1 * np.sqrt(np.arange(121))
        U4[:, 2] = 1.2816 * sig1 * np.sqrt(np.arange(121))
        Ze = Z[ev_, 1:].astype(float)
        bands = {0: (U0[None, 1:, 0], U0[None, 1:, 2]), 1: (U3[terc[ev_], 1:, 0], U3[terc[ev_], 1:, 2]),
                 2: (U4[None, 1:, 0], U4[None, 1:, 2])}
        covm = np.full((len(ev_), 8, 3), np.nan)
        inall = np.full((len(ev_), 8, 3), np.nan)
        interm = np.full((len(ev_), 8, 3), np.nan)
        for bi, (lo, hi_) in bands.items():
            ins = ((Ze >= lo) & (Ze <= hi_)).astype(float)
            ins[~np.isfinite(Ze)] = np.nan
            cs = np.cumsum(np.nan_to_num(ins), 1)
            cm = np.minimum.accumulate(np.nan_to_num(ins, nan=0.0), 1)
            for hi, H in enumerate(HS):
                m = validk[ev_] >= H
                covm[m, hi, bi] = cs[m, H - 1] / H
                inall[m, hi, bi] = cm[m, H - 1]
                interm[m, hi, bi] = ins[m, H - 1]
        put("covm", covm)
        put("inall", inall)
        put("interm", interm)
        u3term = np.stack([U3[terc[ev_]][:, HS, 0], U3[terc[ev_]][:, HS, 2]], -1)
        put("u3term", u3term)
        # ---------------- path methods
        kal, mu, be = kalman_fit(c, atr, bad, int(orig[e0] - 1))
        kal_params.append((sname,) + kal)
        F = {}
        kf = kk[None, :].astype(float)
        F[1] = (kf * (beta100 / at)[:, None])
        F[3] = ((mu[orig] - ct) / at)[:, None] + kf * (be[orig] / at)[:, None]
        gam = {}
        for mth in (1, 3):
            g_ = np.zeros(121)
            for k in kk:
                m = validk[tr_] >= k
                fx = F[mth][tr_[m], k - 1]
                yx = Z[tr_[m], k].astype(float)
                ok2 = np.isfinite(fx) & np.isfinite(yx)
                den = (fx[ok2] ** 2).sum()
                g_[k] = np.clip((fx[ok2] * yx[ok2]).sum() / den, -1, 1) if den > 0 else 0.0
            gam[mth] = g_
        F[2] = F[1] * gam[1][None, 1:]
        F[4] = F[3] * gam[3][None, 1:]
        Mc = np.zeros((6, 121))
        Ms = np.zeros((6, 121))
        for k in kk:
            m = validk[tr_] >= k
            cr = cellreg[tr_[m]]
            zk = Z[tr_[m], k].astype(float)
            for cc in range(6):
                mc = cr == cc
                nc = mc.sum()
                if nc >= 300:
                    Mc[cc, k] = zk[mc].mean()
                    neff = nc / k
                    Ms[cc, k] = Mc[cc, k] * neff / (neff + 25.0)
        cre = cellreg[ev_]
        F[5] = np.where(cre[:, None] >= 0, Mc[np.maximum(cre, 0)][:, 1:], 0.0)
        F[6] = np.where(cre[:, None] >= 0, Ms[np.maximum(cre, 0)][:, 1:], 0.0)
        pm = np.full((len(ev_), 8, 7), np.nan)
        tm = np.full((len(ev_), 8, 7), np.nan)
        for mth in range(7):
            fe = np.zeros_like(Ze) if mth == 0 else (F[mth] if mth in (5, 6) else F[mth][ev_])
            err = np.abs(fe - Ze)
            cs = np.cumsum(np.nan_to_num(err), 1)
            for hi, H in enumerate(HS):
                m = validk[ev_] >= H
                pm[m, hi, mth] = cs[m, H - 1] / H
                tm[m, hi, mth] = err[m, H - 1]
        put("pmae", pm)
        put("tmae", tm)
        put("gam1", np.tile(gam[1][HS], (len(ev_), 1)))
        put("gam3", np.tile(gam[3][HS], (len(ev_), 1)))
        # ---------------- invalidation landmarks
        for H in LMH:
            j = H // 4
            R_ = H - j
            ri = RS_IDX[R_]
            E = np.r_[XU[tr_, ri], XD[tr_, ri]]
            E = np.sort(E[np.isfinite(E)])
            evs = ev_
            L = orig[evs] + j
            Lc = np.minimum(L, n - 1)
            pend = scen[evs] & (validk[evs] >= H) & (tT[evs] > j)
            dL = s_sc[evs] * (T[evs] - c[Lc]) / atr[Lc]
            phat = 1.0 - np.searchsorted(E, dL, side="left") / len(E)
            reach = (tT[evs] <= H).astype(float)
            o2 = s_sc[evs] * (Z[evs, np.minimum(H, 120)] - Z[evs, j]) * at[evs] / atr[Lc]
            # coverage of the original band over k in (j, H], and of the band re-anchored at L
            zz = Z[evs, j + 1:H + 1].astype(float)
            lo_o = U3[terc[evs]][:, j + 1:H + 1, 0]
            hi_o = U3[terc[evs]][:, j + 1:H + 1, 2]
            co = np.nanmean(((zz >= lo_o) & (zz <= hi_o)).astype(float), 1)
            zr = (zz - Z[evs, j][:, None].astype(float)) * (at[evs] / atr[Lc])[:, None]
            tL = f["terc"][Lc].astype(np.int64)
            tL = np.where(tL < 0, 1, tL)
            lo_r = U3[tL][:, 1:R_ + 1, 0]
            hi_r = U3[tL][:, 1:R_ + 1, 2]
            cr_ = np.nanmean(((zr >= lo_r) & (zr <= hi_r)).astype(float), 1)
            put(f"lm{H}_pend", pend)
            put(f"lm{H}_fired", fired[H][evs])
            put(f"lm{H}_reach", reach)
            put(f"lm{H}_phat", phat)
            put(f"lm{H}_o2", o2)
            put(f"lm{H}_co", co)
            put(f"lm{H}_cr", cr_)
        print(f"[{name}] split {sname} done {time.time()-t0:.1f}s kalman r={kal[0]:.3g} qm={kal[1]:.3g} "
              f"qb={kal[2]:.3g}", flush=True)

    pos = np.concatenate(store["pos"])
    res = dict(split=np.concatenate(store["split"]), pos=pos, t=orig[pos], s=s_sc[pos], scen=scen[pos],
               a=a_d[pos], b=b_d[pos], terc=terc[pos], regime=regime[pos], validk=validk[pos], atr=at[pos], c=ct[pos],
               day=(df.sess.values[orig[pos]].astype("datetime64[D]").astype(np.int64)), lvr=lvr[pos],
               ydir=ydir[pos], yliq=yliq[pos], yfp=yfp[pos], ymag=ymag[pos], ZH=ZH[pos],
               tr_netR=tr_netR[pos], tr_grossR=tr_grossR[pos], tr_netA=tr_netA[pos], tr_grossA=tr_grossA[pos],
               tr_out=tr_out[pos], tr_tie=tie[pos], tr_st=st[pos], mi_netR=mi_netR[pos], rand_netR=rand_netR[pos],
               tT=tT[pos], tI=tI[pos])
    for k, v in outs.items():
        res[k] = np.concatenate(v)
    res["kalman"] = np.array([list(map(str, x)) for x in kal_params])
    res["meta"] = np.array([str(meta)])
    np.savez_compressed(os.path.join(OUT, f"{name}.npz"), **res)
    print(f"[{name}] saved, total {time.time()-t0:.1f}s", flush=True)


RS_IDX = {r: i for i, r in enumerate(K.RS)}

if __name__ == "__main__":
    for nm in sys.argv[1:]:
        run(nm)
