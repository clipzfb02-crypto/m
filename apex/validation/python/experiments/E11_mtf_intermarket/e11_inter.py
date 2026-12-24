"""E11 intermarket families C1 (lead-lag OOS), C3 (reference-structure agreement), C4 (correlation stability) and
C5 (misalignment / staleness). See prereg.md section 5."""
import json
import time

import numpy as np
import pandas as pd
from scipy import stats as st

import e11lib as E
from e11_mtf import boot_diff

T0 = time.time()
OUT = {}
TICK = {"ES": 0.25, "NQ": 0.25, "YM": 1.0, "RTY": 0.1, "NQL": 0.25, "BTC": 1.0, "GC": 0.1, "CL": 0.01}
W26 = ("2026-01-20", "2026-04-16")
WNB = ("2022-12-26", "2025-12-13")


def log(*a):
    print(f"[{time.time() - T0:5.0f}s]", *a, flush=True)


def rets(df, tf_min):
    """log returns only between consecutive bars exactly tf apart; indexed by bar-open time."""
    t = df["time"].to_numpy(); c = df["close"].to_numpy()
    r = np.full(len(c), np.nan)
    ok = np.r_[False, (t[1:] - t[:-1]) == tf_min * 60_000]
    r[1:] = np.log(c[1:] / c[:-1])
    r[~ok] = np.nan
    return pd.Series(r, index=t), pd.Series(c, index=t)


def get(rid, tf, win):
    return E.load(rid, tf, win[0], win[1])


# ------------------------------------------------------------------------------------------------ C1 lead-lag
def leadlag(fid, lid, tf, win, ffile=None, lfile=None):
    tfm = E.AD.TF_MIN[tf]
    rf, pf = rets(get(ffile or fid, tf, win), tfm)
    rl, _ = rets(get(lfile or lid, tf, win), tfm)
    J = pd.concat([rf.rename("f"), rl.rename("l"), pf.rename("p")], axis=1, sort=True)
    J["f1"] = J["f"].shift(-1)
    # next row must be exactly one bar later (consecutive in the joint index)
    idx = J.index.to_numpy()
    nxt = np.r_[idx[1:] - idx[:-1] == tfm * 60_000, False]
    J.loc[~nxt, "f1"] = np.nan
    J = J.dropna()
    n = len(J)
    cut = J.index[0] + 0.6 * (J.index[-1] - J.index[0])
    isr = (J.index < cut)
    X1 = np.column_stack([np.ones(n), J.f, J.l]); X0 = X1[:, :2]
    y = J.f1.to_numpy()
    b1 = np.linalg.lstsq(X1[isr], y[isr], rcond=None)[0]
    b0 = np.linalg.lstsq(X0[isr], y[isr], rcond=None)[0]
    o = ~isr
    p1 = X1[o] @ b1; p0 = X0[o] @ b0
    e1 = y[o] - p1; e0 = y[o] - p0
    r2 = 1 - np.mean(e1 ** 2) / np.mean(e0 ** 2)
    dm = E.AS.diebold_mariano(e1, e0, h=1, loss="squared", alternative="less")
    nz = (y[o] != 0) & (p1 != 0)
    hit = float(np.mean(np.sign(p1[nz]) == np.sign(y[o][nz])))
    hit0 = float(np.mean(np.sign(p0[nz]) == np.sign(y[o][nz])))
    tick = TICK.get(fid, 0.25)
    dpred_ticks = float(np.mean(np.abs(p1 - p0) * J.p.to_numpy()[o] / tick))
    # IS in-sample fit of the lag coefficient for reference
    return dict(follower=fid, leader=lid, tf=tf, n_is=int(isr.sum()), n_oos=int(o.sum()),
                gamma_is=float(b1[2]), b_own_is=float(b1[1]), R2_rel_oos=float(r2), dm_stat=float(dm["stat"]),
                dm_p_less=float(dm["p_value"]), hit_oos=hit, hit_ownlag_oos=hit0, mean_abs_dpred_ticks=dpred_ticks,
                corr_lag1_oos=float(np.corrcoef(J.l.to_numpy()[o], y[o])[0, 1]))


def c1():
    res = []
    for f, l, tf in (("ES", "NQ", "1m"), ("NQ", "ES", "1m"), ("ES", "NQ", "5m"), ("NQ", "ES", "5m"),
                     ("YM", "ES", "5m"), ("RTY", "ES", "5m")):
        res.append(leadlag(f, l, tf, W26)); log("C1", f, l, tf)
    for f, l, tf in (("NQL", "BTC", "5m"), ("BTC", "NQL", "5m"), ("NQL", "BTC", "1h"), ("BTC", "NQL", "1h")):
        res.append(leadlag(f, l, tf, WNB)); log("C1", f, l, tf)
    rej, padj = E.AS.holm([r["dm_p_less"] for r in res])
    for r, pa, rj in zip(res, padj, rej):
        r["p_holm"] = float(pa)
        r["PASS"] = bool(rj and r["R2_rel_oos"] > 0)
    return res


# ------------------------------------------------------------------------------------------------ C3 ref agreement
def ref_agree(chart, ref, tf, win, block):
    dc = get(chart, tf, win); dr = get(ref, tf, win)
    F, _ = E.build_frame(chart, tf, [], win[0], win[1], block=block)
    hr, lr, cr = dr.high.to_numpy(), dr.low.to_numpy(), dr.close.to_numpy()
    sr = E.bias(hr, lr, cr)[0]
    R = pd.DataFrame({"time": dr.time.to_numpy(), "ref": sr})
    F = pd.merge_asof(F.sort_values("time"), R, on="time", direction="backward")
    F["ref"] = F["ref"].fillna(0).astype(int)
    m = (F.c != 0) & F.v12 & (F.y12 != 0) & F.seg.isin(["IS", "OOS"])
    D = F.loc[m, ["rid", "seg", "blk", "c", "ref", "y12"]].copy()
    D["rid"] = f"{chart}<{ref}"
    pu = D.groupby("seg")["y12"].transform(lambda s: (s > 0).mean())
    D["ex"] = (D.y12 == D.c).astype(float) - np.where(D.c > 0, pu, 1 - pu)
    D["agree"] = D.ref == D.c
    return D


def c3():
    out = {}
    for name, tf, block, pairs, win in (("1h", "1h", "week", [("NQ", "ES"), ("ES", "NQ")], ("2025-03-21", "2026-04-16")),
                                        ("5m", "5m", "day", [("NQ", "ES"), ("ES", "NQ"), ("YM", "ES"), ("RTY", "ES")], W26)):
        D = pd.concat([ref_agree(a, b, tf, win, block) for a, b in pairs], ignore_index=True)
        r = {}
        for seg in ("IS", "OOS"):
            q = D[D.seg == seg]
            r[seg] = boot_diff(q.blk.to_numpy(), q.ex.to_numpy(), q.agree.to_numpy(), ~q.agree.to_numpy())
            r[seg]["share_agree"] = float(q.agree.mean())
            r[seg]["ex_agree"] = float(q.ex[q.agree].mean()); r[seg]["ex_disagree"] = float(q.ex[~q.agree].mean())
            r[seg]["per_pair"] = {k: dict(n=len(g), ex_agree=float(g.ex[g.agree].mean()),
                                          ex_dis=float(g.ex[~g.agree].mean()), share=float(g.agree.mean()))
                                  for k, g in q.groupby("rid")}
        out[name] = r
        log("C3", name)
    ps = [out[k]["OOS"]["p"] for k in ("1h", "5m")]
    rej, padj = E.AS.holm(ps)
    for k, pa, rj in zip(("1h", "5m"), padj, rej):
        out[k]["p_holm"] = float(pa)
        out[k]["PASS"] = bool(rj and out[k]["OOS"]["est"] > 0 and out[k]["IS"]["est"] > 0)
    return out


# ------------------------------------------------------------------------------------------------ C4 correlation
def ewma_std(r, lam=0.94):
    """sigma_t from returns up to t-1 only."""
    s2 = np.empty(len(r)); v = np.nanvar(r[:100]) if len(r) > 100 else np.nanvar(r)
    for i in range(len(r)):
        s2[i] = v
        v = lam * v + (1 - lam) * r[i] ** 2
    return np.sqrt(s2)


def cusum_corr(a, b):
    """CUSUM constancy test on x_t = u_t v_t (EWMA-standardised returns); HAC long-run sd; Kolmogorov p."""
    u = a / ewma_std(a); v = b / ewma_std(b)
    u = u[150:]; v = v[150:]
    x = u * v
    n = len(x)
    S = np.cumsum(x - x.mean())
    lrv = E.AS.newey_west_lrv(x)
    stat = np.max(np.abs(S)) / np.sqrt(lrv * n)
    p = float(st.kstwobign.sf(stat))
    return float(stat), p, int(np.argmax(np.abs(S)) + 150)


def mbb_ci(a, b, blk=24, nb=1000, seed=5):
    n = len(a)
    idx = E.AS.moving_block_bootstrap_indices(n, blk, nb, np.random.default_rng(seed))
    rs = np.array([np.corrcoef(a[i], b[i])[0, 1] for i in idx])
    return [float(x) for x in np.percentile(rs, [2.5, 97.5])], rs


def corr_stats(ra: pd.Series, rb: pd.Series, period="QE", W=100, label=""):
    J = pd.concat([ra.rename("a"), rb.rename("b")], axis=1, sort=True).dropna()
    a = J.a.to_numpy(); b = J.b.to_numpy(); n = len(a)
    rho = float(np.corrcoef(a, b)[0, 1]); sp = float(st.spearmanr(a, b)[0])
    z = np.arctanh(rho); se = 1 / np.sqrt(n - 3)
    iid = [float(np.tanh(z - 1.96 * se)), float(np.tanh(z + 1.96 * se))]
    blkci, _ = mbb_ci(a, b)
    k = n // W
    wr = np.array([np.corrcoef(a[i * W:(i + 1) * W], b[i * W:(i + 1) * W])[0, 1] for i in range(k)])
    zw = np.arctanh(np.clip(wr, -0.999, 0.999))
    stat, p_cusum, at = cusum_corr(a, b)
    # period rho with block bootstrap SE and a heterogeneity Q test
    ts = pd.to_datetime(J.index, unit="ms", utc=True)
    per = ts.to_period({"QE": "Q", "ME": "M", "YE": "Y"}[period]).astype(str)
    rows, zq, wq = [], [], []
    for pname in pd.unique(per):
        m = (per == pname)
        if m.sum() < 200:
            continue
        aa, bb = a[m], b[m]
        r_ = float(np.corrcoef(aa, bb)[0, 1])
        ci, rs = mbb_ci(aa, bb, nb=400)
        sez = np.std(np.arctanh(np.clip(rs, -0.999, 0.999)))
        rows.append(dict(period=pname, n=int(m.sum()), rho=r_, ci=ci))
        zq.append(np.arctanh(r_)); wq.append(1 / sez ** 2)
    zq = np.array(zq); wq = np.array(wq)
    if len(zq) > 1:
        zbar = np.sum(wq * zq) / np.sum(wq)
        Q = float(np.sum(wq * (zq - zbar) ** 2)); pQ = float(st.chi2.sf(Q, len(zq) - 1))
    else:
        Q, pQ = np.nan, np.nan
    return dict(label=label, n=n, start=str(pd.to_datetime(J.index[0], unit="ms")), end=str(pd.to_datetime(J.index[-1], unit="ms")),
                pearson=rho, spearman=sp, iid_ci=iid, block_ci=blkci, ci_width_ratio=(blkci[1] - blkci[0]) / (iid[1] - iid[0]),
                windows=int(k), w_p10=float(np.percentile(wr, 10)) if k else None,
                w_p50=float(np.percentile(wr, 50)) if k else None, w_p90=float(np.percentile(wr, 90)) if k else None,
                w_share_opp=float(np.mean(np.sign(wr) != np.sign(rho))) if k else None,
                w_sd_z=float(np.std(zw)) if k else None, w_sd_z_iid=float(1 / np.sqrt(W - 3)),
                cusum=stat, cusum_p=p_cusum, cusum_at=str(pd.to_datetime(J.index[min(at, n - 1)], unit="ms")),
                periods=rows, Q=Q, Q_p=pQ, Q_df=len(zq) - 1)


def c4():
    res = []
    # BTC-NQ, 3 years, 1h
    ra, _ = rets(get("NQL", "1h", WNB), 60); rb, _ = rets(get("BTC", "1h", WNB), 60)
    res.append(corr_stats(ra, rb, "QE", label="NQ(NQL)-BTC 1h 2022-12..2025-12")); log("C4 BTC-NQ")
    ra, _ = rets(get("NQL", "5m", WNB), 5); rb, _ = rets(get("BTC", "5m", WNB), 5)
    res.append(corr_stats(ra, rb, "QE", label="NQ(NQL)-BTC 5m 2022-12..2025-12")); log("C4 BTC-NQ 5m")
    # index complex and cross-asset, 2026 1m-derived 5m (clean source) and 1h
    R5 = {s: rets(get(s, "5m", W26), 5)[0] for s in ("ES", "NQ", "YM", "RTY", "GC", "CL")}
    R1 = {s: rets(get(s, "1h", W26), 60)[0] for s in ("ES", "NQ", "YM", "RTY", "GC", "CL")}
    for a, b in (("NQ", "ES"), ("ES", "YM"), ("ES", "RTY"), ("NQ", "RTY"), ("NQ", "YM"), ("YM", "RTY"),
                 ("ES", "GC"), ("ES", "CL"), ("GC", "CL")):
        res.append(corr_stats(R5[a], R5[b], "ME", label=f"{a}-{b} 5m 2026-01-20..04-15 (1m-derived)"))
        res.append(corr_stats(R1[a], R1[b], "ME", label=f"{a}-{b} 1h 2026-01-20..04-15 (1m-derived)"))
        log("C4", a, b)
    # 13-month vendor 1h (status ok)
    V = {s: rets(get(s, "1h", ("2025-03-21", "2026-04-16")), 60)[0] for s in ("ES", "NQ", "CL", "SI")}
    for a, b in (("ES", "NQ"), ("ES", "CL"), ("NQ", "CL"), ("ES", "SI")):
        res.append(corr_stats(V[a], V[b], "QE", label=f"{a}-{b} 1h vendor 2025-03..2026-04"))
    log("C4 vendor")
    # sensitivity: R7-T1's YM/RTY vendor 1h rows (file now excluded) raw vs clean vs 1m-derived, same window
    sens = []
    for b in ("YM", "RTY"):
        for mode in ("raw", "clean"):
            d = E.AD.load(b, "1h_vendor", allow_excluded=True, clean=(mode == "clean"))
            d = d[["time", "open", "high", "low", "close"]].dropna()
            rv, _ = rets(d, 60)
            full = corr_stats(V["ES"], rv, "QE", label=f"ES-{b} vendor 1h {mode} 2025-03..2026-04")
            ov = rv[(rv.index >= pd.Timestamp(W26[0]).value // 10**6)]
            sub = corr_stats(V["ES"], ov, "ME", label=f"ES-{b} vendor 1h {mode}, 2026 window")
            sens.append(dict(full=full, w26=sub))
        sens.append(dict(w26=corr_stats(R1["ES"], R1[b], "ME", label=f"ES-{b} 1m-derived 1h 2026 window")))
    log("C4 sensitivity")
    return res, sens


# ------------------------------------------------------------------------------------------------ C5 misalignment
def c5():
    res = []
    hol = E.AD.US_HOLIDAYS
    for chart, ref, tf, win in (("NQ", "ES", "1m", W26), ("ES", "NQ", "1m", W26), ("ES", "YM", "1m", W26),
                                ("ES", "RTY", "1m", W26), ("ES", "GC", "1m", W26), ("ES", "CL", "1m", W26),
                                ("GC", "CL", "1m", W26), ("NQ", "ES", "5m", W26), ("ES", "GC", "5m", W26),
                                ("ES", "NQ", "1h", ("2025-03-21", "2026-04-16")), ("ES", "CL", "1h", ("2025-06-02", "2026-04-16")),
                                ("NQL", "BTC", "1m", ("2024-01-01", "2024-12-31")), ("BTC", "NQL", "1m", ("2024-01-01", "2024-12-31")),
                                ("NQL", "BTC", "1h", WNB), ("BTC", "NQL", "1h", WNB), ("NQL", "BTC", "5m", WNB),
                                ("BTC", "NQL", "5m", WNB)):
        dc = get(chart, tf, win); dr = get(ref, tf, win)
        tc = dc.time.to_numpy(); tr = dr.time.to_numpy()
        tfms = E.AD.TF_MIN[tf] * 60_000
        same = np.isin(tc, tr)
        pos = np.searchsorted(tr, tc, side="right") - 1
        age = np.where(pos >= 0, (tc - tr[np.maximum(pos, 0)]) // tfms, 10**9)
        ts = pd.to_datetime(tc, unit="ms", utc=True)
        hour = ts.hour.to_numpy(); wd = ts.weekday.to_numpy()
        ny_date = ts.tz_convert("America/New_York").normalize().tz_localize(None)
        is_hol = np.asarray(ny_date.isin(list(hol)))
        miss = ~same
        by_hour = pd.Series(miss).groupby(hour).mean()
        r = dict(chart=chart, ref=ref, tf=tf, n_chart=len(tc), n_ref=len(tr), share_missing=float(miss.mean()),
                 share_stale_ge1=float((age >= 1).mean()), share_stale_ge5=float((age >= 5).mean()),
                 share_stale_ge60=float((age >= 60).mean()), max_age=int(age[age < 10**9].max()),
                 missing_weekend=float(miss[wd >= 5].mean()) if (wd >= 5).any() else None,
                 share_weekend_bars=float((wd >= 5).mean()),
                 missing_weekday=float(miss[wd < 5].mean()),
                 missing_holiday=float(miss[is_hol].mean()) if is_hol.any() else None, n_holiday_bars=int(is_hol.sum()),
                 worst_hours_utc={int(k): float(v) for k, v in by_hour.sort_values(ascending=False).head(4).items()})
        # reverse: share of ref bars with no chart bar (session mismatch seen from the other side)
        r["ref_bars_without_chart"] = float((~np.isin(tr, tc)).mean())
        res.append(r)
        log("C5", chart, ref, tf)
    return res


if __name__ == "__main__":
    OUT["C1"] = c1()
    OUT["C3"] = c3()
    OUT["C4"], OUT["C4_sens"] = c4()
    OUT["C5"] = c5()
    json.dump(OUT, open(f"{E.OUT}/inter.json", "w"), indent=1,
              default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    log("done")
