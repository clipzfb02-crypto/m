"""PD-T4: does the cash index's daily OPEN (SPX 1D, one vendor) reflect the overnight discovery already in ES futures?
PD-T5: BTC (Bitstamp spot) <- MBT (CME micro bitcoin futures) at 1m, the reverse of the PD-T1 MBT <- BTC row.
Design fixed in PREREG_ADDENDUM_PD_T4_T5.md (sha256 in out/prereg_addendum.sha256), written before this script ran."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from k6common import A, ret_frame, grid_pair, xcorr, leadership, dump, SEED, NY
from pd_t1_leadlag import oos

TAUS = ["09:25", "09:30", "09:31", "09:32", "09:35", "09:40", "09:45", "10:00"]


def es_price_at(es, hhmm):
    """price 'at' hh:mm = close of the 1m bar opening one minute earlier. Returns Series indexed by ET date."""
    h, m = map(int, hhmm.split(":"))
    tgt = h * 60 + m - 1
    x = es[es.et_min == tgt]
    return pd.Series(x.close.to_numpy(), index=x.et_date.to_numpy())


def ols(x, y):
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    res = y - X @ b
    r2 = 1 - (res @ res) / ((y - y.mean()) @ (y - y.mean()))
    return b, r2, float(np.sqrt(np.mean(res ** 2)))


def pd_t4(B=2000):
    es = A.load("ES", "1m", clean=True).reset_index(drop=True)
    et = pd.to_datetime(es.time, unit="ms", utc=True).dt.tz_convert(NY)
    es["et_min"] = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    es["et_date"] = et.dt.date.to_numpy()
    spx = A.load("SPX", "1D", clean=False).reset_index(drop=True)
    spx["et_date"] = pd.to_datetime(spx.time, unit="ms", utc=True).dt.tz_convert(NY).dt.date
    spx["prev_close"] = spx.close.shift(1)
    spx["prev_date"] = spx.et_date.shift(1)
    lo, hi = es.et_date.min(), es.et_date.max()
    spx = spx[(spx.et_date > lo) & (spx.et_date <= hi) & spx.prev_date.notna() & (spx.prev_date >= lo)].copy()
    p1600 = es_price_at(es, "16:00")
    base = spx.prev_date.map(p1600)
    spx["g_spx"] = 1e4 * np.log(spx.open / spx.prev_close)
    spx["c_spx"] = 1e4 * np.log(spx.close / spx.prev_close)
    spx["c_es"] = 1e4 * np.log(spx.et_date.map(p1600) / base)
    for tau in TAUS:
        spx["g_es_" + tau] = 1e4 * np.log(spx.et_date.map(es_price_at(es, tau)) / base)
    rng = np.random.default_rng(SEED)
    out = {"n_days_window": int(len(spx)), "first": str(spx.et_date.min()), "last": str(spx.et_date.max()),
           "descr": {"median_abs_g_spx_bp": float(np.nanmedian(np.abs(spx.g_spx))),
                     "median_abs_g_es_0930_bp": float(np.nanmedian(np.abs(spx["g_es_09:30"])))}}

    def fit_with_ci(xcol, ycol):
        d = spx[[xcol, ycol]].dropna()
        x, y = d[xcol].to_numpy(), d[ycol].to_numpy()
        (a, b), r2, rmse = ols(x, y)
        diff_rmse = float(np.sqrt(np.mean((y - x) ** 2)))
        bs = []
        for _ in range(B):
            i = rng.integers(0, len(x), len(x))
            (aa, bb), rr, ee = ols(x[i], y[i])
            bs.append((bb, rr, ee, np.sqrt(np.mean((y[i] - x[i]) ** 2)), np.corrcoef(x[i], y[i])[0, 1]))
        bs = np.array(bs)
        q = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
        return {"n": int(len(x)), "a_bp": float(a), "b": float(b), "b_ci": q(bs[:, 0]), "R2": float(r2), "R2_ci": q(bs[:, 1]),
                "resid_rmse_bp": rmse, "diff_rmse_bp": diff_rmse, "diff_rmse_ci": q(bs[:, 3]),
                "corr": float(np.corrcoef(x, y)[0, 1]), "corr_ci": q(bs[:, 4])}

    out["close"] = fit_with_ci("c_es", "c_spx")
    out["open"] = {tau: fit_with_ci("g_es_" + tau, "g_spx") for tau in TAUS}
    r2s = {tau: v["R2"] for tau, v in out["open"].items()}
    best = max(r2s, key=r2s.get)
    o930 = out["open"]["09:30"]
    out["verdicts"] = {
        "P23": bool(out["close"]["corr"] >= 0.98 and out["close"]["b_ci"][0] >= 0.90 and out["close"]["b_ci"][1] <= 1.10),
        "P24": bool(o930["b"] < 1 and o930["b_ci"][1] < 1),
        "P25": bool(best in ("09:30", "09:31")), "best_tau_by_R2": best}
    # descriptive: per-day table for the record
    cols = ["et_date", "prev_close", "open", "close", "g_spx", "c_spx", "c_es"] + ["g_es_" + t for t in TAUS]
    out["days"] = spx[cols].assign(et_date=spx.et_date.astype(str)).round(3).to_dict(orient="records")
    return out


def pd_t5():
    fa = ret_frame("BTC", start="2026-02-20", end="2026-03-29")
    fb = ret_frame("MBT")
    G = grid_pair(fa, fb)
    df, reps = xcorr(G, B=2000)
    res = {"pair": "BTC<-MBT", "convention": "rho(k)=corr(r_BTC,t , r_MBT,t-k); k>0: MBT leads BTC",
           "n_sync": int(G["sync"].sum()), "table": df.round(6).to_dict(orient="records"),
           "leadership": leadership(df, reps), "oos": oos(G, 0.01)}
    res["verdicts"] = {"P26": bool(res["oos"]["OOS_R2_rel_own"] < 0.0166)}
    return res


if __name__ == "__main__":
    out = {"PD_T4": pd_t4(), "PD_T5": pd_t5()}
    dump("pd_t4_t5.json", out)
    t4 = out["PD_T4"]
    print("PD-T4 days", t4["n_days_window"], t4["first"], "..", t4["last"], t4["descr"])
    print(" close:", {k: v for k, v in t4["close"].items()})
    for tau, v in t4["open"].items():
        print(f" open vs ES@{tau}: n={v['n']} b={v['b']:.3f} {np.round(v['b_ci'], 3)} R2={v['R2']:.3f} "
              f"{np.round(v['R2_ci'], 3)} resid_rmse={v['resid_rmse_bp']:.1f}bp diff_rmse={v['diff_rmse_bp']:.1f}bp "
              f"corr={v['corr']:.3f}")
    print(" verdicts:", t4["verdicts"])
    t5 = out["PD_T5"]
    f = pd.DataFrame(t5["table"])
    print("\nPD-T5", t5["pair"], "n_sync", t5["n_sync"])
    print(f[f.k.abs() <= 3][["k", "n", "rho", "hac_t", "ci_lo", "ci_hi", "holm_reject"]].to_string(index=False))
    print(" leadership:", t5["leadership"])
    print(" oos:", t5["oos"])
    print(" verdicts:", t5["verdicts"])
