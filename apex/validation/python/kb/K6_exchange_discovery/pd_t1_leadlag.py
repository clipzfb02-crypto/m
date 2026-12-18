"""PD-T1 (required): 1m lead-lag cross-correlation ES/NQ (+ robustness pairs). Design fixed in PREREG.md."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from k6common import (ret_frame, grid_pair, xcorr, leadership, lag_pairs, hac_slope_t, day_codes, corr_from_sums,
                      dump, SEED)
from scipy.stats import norm

TICK = {"ES": 0.25, "NQ": 0.25, "YM": 1.0, "RTY": 0.1, "MES": 0.25, "MNQ": 0.25, "MES_SK": 0.25, "MNQ_SK": 0.25,
        "MBT": 5.0, "BTC": 0.01}
PAIRS = [("ES", "NQ"), ("NQ", "ES"), ("ES", "YM"), ("ES", "RTY"), ("NQ", "RTY"), ("MES_SK", "MNQ_SK"), ("ES", "MES"),
         ("MBT", "BTC")]
_cache = {}


def frame(sym, start=None, end=None):
    key = (sym, start, end)
    if key not in _cache:
        _cache[key] = ret_frame(sym, start=start, end=end)
    return _cache[key]


def masks(G):
    gd = G["gday_a"]
    days = np.unique(gd[G["sync"]].astype("datetime64[D]"))
    half = days[len(days) // 2]
    g = gd.astype("datetime64[D]")
    em = G["etmin"]
    rth = (em >= 570) & (em < 960)
    return {"full": None, "H1": g < half, "H2": g >= half, "RTH": rth, "ETH": ~rth & (em >= 0)}, str(half)


def oos(G, tick, K=5):
    """r_a,t on r_b,t-1..t-K and r_a,t-1..t-K; fit on H1, evaluate on H2."""
    n = len(G["time"]); t = np.arange(K, n)
    ok = G["sync"][t].copy()
    for j in range(1, K + 1):
        ok &= G["sync"][t - j] & (G["run"][t - j] == G["run"][t])
    t = t[ok]
    y = G["r_a"][t]
    Xo = np.column_stack([np.ones(len(t))] + [G["r_a"][t - j] for j in range(1, K + 1)])
    Xf = np.column_stack([Xo] + [G["r_b"][t - j] for j in range(1, K + 1)])
    g = G["gday_a"][t].astype("datetime64[D]")
    days = np.unique(g); half = days[len(days) // 2]
    tr, te = g < half, g >= half
    bo = np.linalg.lstsq(Xo[tr], y[tr], rcond=None)[0]
    bf = np.linalg.lstsq(Xf[tr], y[tr], rcond=None)[0]
    fo, ff = Xo[te] @ bo, Xf[te] @ bf
    yt = y[te]
    sse0 = (yt ** 2).sum(); sso = ((yt - fo) ** 2).sum(); ssf = ((yt - ff) ** 2).sum()
    price = G["close_a"][t[te] - 1]
    ticks = np.abs(ff) * price / tick
    # in-sample R2 of the full model on H1 for reference
    is_r2 = 1 - ((y[tr] - Xf[tr] @ bf) ** 2).sum() / ((y[tr] - y[tr].mean()) ** 2).sum()
    # sign hit rate of the cross terms on H2 (forecast sign vs realised sign, non-zero both)
    nz = (ff != 0) & (yt != 0)
    return {"n_train": int(tr.sum()), "n_test": int(te.sum()), "IS_R2_full": float(is_r2),
            "OOS_R2_vs_zero": float(1 - ssf / sse0), "OOS_R2_own_vs_zero": float(1 - sso / sse0),
            "OOS_R2_rel_own": float(1 - ssf / sso), "median_abs_forecast_ticks": float(np.median(ticks)),
            "p95_abs_forecast_ticks": float(np.percentile(ticks, 95)),
            "sign_hit": float(np.mean(np.sign(ff[nz]) == np.sign(yt[nz]))),
            "coef_cross_lags": [float(v) for v in bf[1 + K:]]}


def epps(G, B=2000, seed=SEED):
    gd = G["gday_a"]
    days, codes_all = day_codes(np.where(np.isnat(gd), np.datetime64("1970-01-01"), gd))
    D = len(days)
    rng = np.random.default_rng(seed)
    W = rng.multinomial(D, np.ones(D) / D, size=B).astype(float)
    out = {}
    T = G["time"]
    for dm in (1, 2, 5, 15, 30, 60):
        blk = T // (dm * 60_000)
        s = G["sync"]
        df = pd.DataFrame({"blk": blk[s], "a": G["r_a"][s], "b": G["r_b"][s], "c": codes_all[s]})
        agg = df.groupby("blk").agg(a=("a", "sum"), b=("b", "sum"), n=("a", "size"), c=("c", "first"))
        agg = agg[agg.n == dm]
        x, y, c = agg.a.to_numpy(), agg.b.to_numpy(), agg.c.to_numpy()
        S = np.vstack([np.bincount(c, minlength=D) * 1.0, np.bincount(c, x, D), np.bincount(c, y, D),
                       np.bincount(c, x * x, D), np.bincount(c, y * y, D), np.bincount(c, x * y, D)])
        R = corr_from_sums(S @ W.T)
        out[dm] = {"n": int(len(x)), "rho0": float(np.corrcoef(x, y)[0, 1]),
                   "ci": [float(np.nanpercentile(R, 2.5)), float(np.nanpercentile(R, 97.5))]}
    return out


def large_move(G, q=0.99):
    t, s = lag_pairs(G, 1)
    x = G["r_a"][t]; y = G["r_b"][s]
    thr = np.quantile(np.abs(y), q)
    m = np.abs(y) >= thr
    b, tt = hac_slope_t(y[m], x[m])
    # raw slope (unstandardised) of r_a,t on r_b,t-1 in the tail, for economic size
    slope = np.polyfit(y[m], x[m], 1)[0]
    return {"q": q, "threshold_abs_r": float(thr), "n": int(m.sum()), "rho1_tail": float(np.corrcoef(x[m], y[m])[0, 1]),
            "hac_t": float(tt), "hac_p": float(2 * norm.sf(abs(tt))), "raw_slope": float(slope)}


def run_pair(a, b, full=True):
    t0 = time.time()
    if (a, b) == ("MBT", "BTC"):
        fa = frame("MBT"); fb = frame("BTC", start="2026-02-20", end="2026-03-29")
    else:
        fa, fb = frame(a), frame(b)
    G = grid_pair(fa, fb)
    M, half = masks(G)
    res = {"pair": f"{a}<-{b}", "convention": "rho(k)=corr(r_a,t , r_b,t-k); k>0: b leads a",
           "n_sync": int(G["sync"].sum()), "half_split_day": half,
           "guard_dropped": {a: fa.attrs["n_guard"], b: fb.attrs["n_guard"]}, "splits": {}}
    for nm, mk in M.items():
        if not full and nm in ("H1", "H2", "ETH"):
            continue
        df, reps = xcorr(G, mask=mk, B=2000 if nm in ("full", "RTH", "H1", "H2") else 500)
        res["splits"][nm] = {"table": df.round(6).to_dict(orient="records"), "leadership": leadership(df, reps)}
    res["oos"] = oos(G, TICK[a])
    res["epps"] = epps(G) if full or (a, b) in (("ES", "MES"), ("MBT", "BTC")) else None
    res["large_move"] = large_move(G)
    res["secs"] = round(time.time() - t0, 1)
    return res


if __name__ == "__main__":
    allres = {}
    for a, b in PAIRS:
        full = (a, b) in (("ES", "NQ"), ("NQ", "ES"))
        r = run_pair(a, b, full=True if full else False)
        allres[f"{a}<-{b}"] = r
        f = pd.DataFrame(r["splits"]["full"]["table"])
        print(f"\n== {a}<-{b}  n_sync={r['n_sync']}  guard={r['guard_dropped']}  ({r['secs']}s)")
        print(f[["k", "n", "rho", "iid_band", "hac_t", "ci_lo", "ci_hi", "holm_reject"]].to_string(index=False))
        for nm, v in r["splits"].items():
            fr = pd.DataFrame(v["table"])
            r0 = fr.loc[fr.k == 0, "rho"].iloc[0]
            nz = fr[fr.k != 0]
            mx = nz.loc[nz.rho.abs().idxmax()]
            print(f"  [{nm}] rho0={r0:.4f} max|rho(k!=0)|={mx.rho:+.4f}@k={int(mx.k)} holm_rejects="
                  f"{nz[nz.holm_reject].k.tolist()} lead={v['leadership']}")
        print("  OOS:", r["oos"])
        if r["epps"]:
            print("  Epps:", {k: round(v["rho0"], 4) for k, v in r["epps"].items()})
        print("  large:", r["large_move"])
        dump("pd_t1_leadlag.json", allres)
