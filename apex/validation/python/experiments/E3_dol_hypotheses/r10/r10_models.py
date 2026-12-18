# R10: robustness checks on the E3 H3-H6 model claims, on E3's own (audited) candidate table.
#  (1) What does "BASE vs distance-only" (+59.8e-4 on 1h, +31.5e-4 on 5m) actually measure? BASE adds lvr, side AND
#      dataset intercepts; decompose the gain term by term.
#  (2) Is the 1h H4b barrier coefficient robust to coarser clustering (week, 20-day blocks, level id), to a
#      calendar-block bootstrap refit, and to dropping roll-contaminated windows?
#  (3) Is the 5m session effect an artefact of 60-bar windows that span the daily halt / weekend gap?
#  (4) How much do i.i.d. Wilson CIs understate uncertainty for overlapping rows/events?
import sys, math, json
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E3_dol_hypotheses")
import e3lib as L, common_load as C, models as M
import r10lib as R

out = []


def log(s):
    print(s, flush=True); out.append(s)


def oos_dbrier(y, p0, p1, B):
    m, lo, hi, se = B.mean(M.brier(p0, y) - M.brier(p1, y))
    return f"{1e4*m:+.2f}e-4 [{1e4*lo:+.2f},{1e4*hi:+.2f}] p={L.p_from_ci(m, se):.4f}"


def newton_logit(X, y, b, it=8):
    """Lean Newton-Raphson logistic fit (O(n p) memory; statsmodels refits in a loop exhausted memory)."""
    b = b.copy()
    for _ in range(it):
        p = 1 / (1 + np.exp(-(X @ b)))
        w = p * (1 - p)
        b += np.linalg.solve((X * w[:, None]).T @ X + 1e-9 * np.eye(X.shape[1]), X.T @ (y - p))
    return b


def roll_flag(Rr, tf):
    f = np.zeros(len(Rr), bool)
    for ds in Rr.ds.unique():
        m = (Rr.ds == ds).values
        df = C.get(ds, tf)["df"]
        cal = df.t.dt.normalize().values
        bad = np.zeros(len(df), bool)
        for a, b in R.ROLL_BAD.get((ds, tf), []):
            bad |= (cal >= np.datetime64(a)) & (cal <= np.datetime64(b))
        cs = np.r_[0, np.cumsum(bad)]
        t = Rr.t.values[m]
        f[m] = (cs[np.minimum(t + 61, len(df))] - cs[t]) > 0
    return f


def gap_flag(Rr, tf):
    """True if the 60-bar outcome window spans more clock time than 60 bars (daily halt, weekend, holiday)."""
    f = np.zeros(len(Rr), bool)
    step = np.timedelta64(60 if tf == "1h" else 5, "m")
    for ds in Rr.ds.unique():
        m = (Rr.ds == ds).values
        tt = C.get(ds, tf)["df"].t.values
        t = Rr.t.values[m]
        f[m] = (tt[t + 60] - tt[t]) > 60 * step
    return f


for tf in ("1h", "5m"):
    Rr, T, Lb = M.load_tf(tf)
    D = Rr.reset_index(drop=True)
    ism, oom = D.is_.values, D.oos.values
    y = D.hit60.values.astype(float); dk = D.dk.values
    des = M.Design(D, ism)
    B = M.Boot(dk[oom], Lb, seed=41)
    S = M.rcs_basis(np.log(D.d.values), des.knots)
    one = np.ones((len(D), 1))
    dsm, _ = M.dummies(D.ds.values, des.dss[1:], "ds")
    side = D.side.values[:, None].astype(float); lvr = D.lvr.values[:, None]
    specs = {"dist": [one, S], "dist+ds": [one, S, dsm], "dist+ds+side": [one, S, dsm, side],
             "dist+ds+side+lvr(=BASE)": [one, S, dsm, side, lvr], "dist+lvr": [one, S, lvr], "dist+ds+lvr": [one, S, dsm, lvr]}
    P = {}
    for k, cols in specs.items():
        X = np.column_stack(cols)
        P[k] = M.predict(M.fit(X[ism], y[ism]), X[oom])
    log(f"\n##### {tf}: decomposition of 'BASE vs distance-only' (pools+FVG rows, OOS n={oom.sum()}, calendar block {Lb} d)")
    for a, b in (("dist", "dist+ds+side+lvr(=BASE)"), ("dist", "dist+ds"), ("dist+ds", "dist+ds+side"),
                 ("dist+ds+side", "dist+ds+side+lvr(=BASE)"), ("dist", "dist+lvr"), ("dist+ds", "dist+ds+lvr")):
        log(f"  {b:26s} vs {a:16s} dBrier {oos_dbrier(y[oom], P[a], P[b], B)}  dAUC {M.auc(P[b], y[oom]) - M.auc(P[a], y[oom]):+.4f}")

    if tf == "1h":
        # ---- (2) H4b barrier coefficient robustness, pool rows
        Pp = D[D.kind != L.FVG].reset_index(drop=True)
        ism2 = Pp.is_.values
        d2 = M.Design(Pp, ism2); X0, n0 = d2.base()
        em, emn = M.factor(Pp, "mom"); es, esn = M.factor(Pp, "stack")
        X1, n1 = d2.add(X0, n0, [(em, emn), (es, esn), (Pp.n_opp.values.astype(float), ["n_opp_fvg"])])
        y2 = Pp.hit60.values.astype(float)
        j = n1.index("n_opp_fvg")
        wk = (Pp.dk.values + 3) // 7                       # calendar week of the trading day
        blk20 = Pp.dk.values // 20
        lvlid = Pp.ds.astype(str).values + ":" + Pp.lvl.astype(str).values
        log(f"\n##### 1h H4b opposing-FVG coefficient (IS n={ism2.sum()}), cluster choice:")
        for lab, g in (("date (E3)", Pp.dk.values), ("ISO-ish week", wk), ("20-day block", blk20), ("level id", lvlid)):
            r = M.fit(X1[ism2], y2[ism2], groups=g[ism2])
            log(f"  cluster={lab:14s} b={r.params[j]:+.4f} se={r.bse[j]:.4f} p={r.pvalues[j]:.4g}  (clusters {len(np.unique(g[ism2]))})")
        rb = roll_flag(Pp, tf)
        mk = ism2 & ~rb
        r = M.fit(X1[mk], y2[mk], groups=Pp.dk.values[mk])
        log(f"  excluding roll-contaminated windows (drops {int((ism2 & rb).sum())} IS rows): b={r.params[j]:+.4f} se={r.bse[j]:.4f} p={r.pvalues[j]:.4g}")
        def fit_sub(mk, cl):
            # rebuild the design inside the subset (its own knots and dataset dummies, so no dummy set is collinear
            # with the constant), then fit on the masked rows
            sub = Pp[mk].reset_index(drop=True)
            dsb = M.Design(sub, np.ones(len(sub), bool)); Xs0, ns0 = dsb.base()
            ems, _ = M.factor(sub, "mom"); ess, _ = M.factor(sub, "stack")
            Xs = np.column_stack([Xs0, ems, ess, sub.n_opp.values.astype(float)])
            r = M.fit(Xs, sub.hit60.values.astype(float), groups=cl[mk])
            return r.params[-1], r.bse[-1], r.pvalues[-1]
        oos2 = Pp.oos.values
        for lab, mk in (("CME only (no BTC)", Pp.ds.values != "BTC"), ("BTC only", Pp.ds.values == "BTC")):
            for part, pm in (("IS", ism2), ("OOS refit", oos2)):
                b_, se_, p_ = fit_sub(mk & pm, Pp.dk.values)
                bw, sew, pw = fit_sub(mk & pm, wk)
                log(f"  {lab:18s} {part:9s} n={int((mk & pm).sum()):6d}: b={b_:+.4f} se={se_:.4f} p={p_:.4g} | week-clustered se={sew:.4f} p={pw:.4g}")
        for dsx in ("NQ", "ES", "YM", "RTY", "CL"):
            mk = ism2 & (Pp.ds.values == dsx)
            try:
                b_, se_, p_ = fit_sub(mk, Pp.dk.values)
                log(f"     {dsx:4s} IS n={int(mk.sum()):6d}: b={b_:+.4f} se={se_:.4f} p={p_:.4g}")
            except Exception as ex:                      # single small dataset: clustered Hessian can be singular
                log(f"     {dsx:4s} IS n={int(mk.sum()):6d}: not estimable ({type(ex).__name__})")
        # calendar moving-block bootstrap refit of the IS coefficient (blocks of 20 calendar days, 200 reps)
        ud, inv = np.unique(Pp.dk.values[ism2] // 20, return_inverse=True)
        Xi, yi = X1[ism2], y2[ism2]
        order = np.argsort(inv, kind="stable"); st = np.searchsorted(inv[order], np.arange(len(ud)))
        en = np.r_[st[1:], len(order)]
        rng = np.random.default_rng(3); bs = []
        beta0 = M.fit(Xi, yi).params                     # warm start for the lean refits below
        for _ in range(200):
            pick = rng.integers(0, len(ud), size=len(ud))
            idx = np.concatenate([order[st[b]:en[b]] for b in pick])
            bs.append(newton_logit(Xi[idx], yi[idx], beta0)[j])
        bs = np.array(bs)
        log(f"  20-day-block bootstrap refit ({len(bs)} reps): b 95% CI [{np.percentile(bs, 2.5):+.4f}, {np.percentile(bs, 97.5):+.4f}], "
            f"share of reps with b >= 0: {np.mean(bs >= 0):.3f}")

    if tf == "5m":
        # ---- (3) session effect vs windows that span a clock gap
        gf = gap_flag(D, tf)
        log(f"\n##### 5m session effect. Share of rows whose 60-bar window spans a clock gap: IS {gf[ism].mean():.3f}, OOS {gf[oom].mean():.3f}")
        for lab, keep in (("all rows", np.ones(len(D), bool)), ("no-gap windows only", ~gf), ("NQL only", D.ds.values == "NQL"),
                          ("CME 5m only", D.ds.values != "NQL")):
            sub = D[keep].reset_index(drop=True)
            si, so = sub.is_.values, sub.oos.values
            dd = M.Design(sub, si)
            Xa, _ = dd.base()
            es_, _ = M.factor(sub, "session")
            Xs = np.column_stack([Xa, es_])
            ys, dks = sub.hit60.values.astype(float), sub.dk.values
            r0 = M.fit(Xa[si], ys[si]); r1 = M.fit(Xs[si], ys[si], groups=dks[si])
            Bk = M.Boot(dks[so], Lb, seed=43)
            log(f"  {lab:20s} OOS n={so.sum():6d} dBrier(+session) {oos_dbrier(ys[so], M.predict(r0, Xa[so]), M.predict(r1, Xs[so]), Bk)}  "
                f"IS coefs LON {r1.params[-2]:+.3f} NY {r1.params[-1]:+.3f}")

    # ---- (4) Wilson (i.i.d.) vs calendar-block CI for a raw OOS hit rate with heavily overlapping rows
    Pp = D[D.kind != L.FVG]
    for a_ in (1, -1):
        mm = (Pp.oos.values) & (Pp.htf.values == a_)
        yy = Pp.hit60.values[mm].astype(float)
        w = L.wilson(int(yy.sum()), len(yy))
        m_, lo_, hi_, _ = M.Boot(Pp.dk.values[mm], Lb, seed=44).mean(yy)
        log(f"  {tf} OOS raw hit, htf={a_:+d}: {yy.mean():.4f}  Wilson [{w[0]:.4f},{w[1]:.4f}] (width {w[1]-w[0]:.4f})  "
            f"calendar-block [{lo_:.4f},{hi_:.4f}] (width {hi_-lo_:.4f})")

# H2 raw REV rate: Wilson vs block bootstrap, from E3's own event rows
H2 = pd.read_pickle(L.OUT + "h2_rows.pkl")
for tf in ("1h", "5m"):
    for cls in ("W", "R3"):
        s = H2[(H2.tf == tf) & (H2.pen == "tick") & H2.oos & (H2.cls == cls) & H2.race.isin([1, -1])]
        w = L.wilson(int(s.rev.sum()), len(s))
        m_, lo_, hi_, _ = L.block_boot_mean(s.rev.values, s.dk.values, block_len=3, seed=9)
        log(f"  H2 {tf} OOS {cls} raw REV {s.rev.mean():.4f}: Wilson [{w[0]:.4f},{w[1]:.4f}]  calendar-block [{lo_:.4f},{hi_:.4f}]")
open(R.OUT + "r10_models.txt", "w").write("\n".join(out))
