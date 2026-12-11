"""K7 T3: VaR and ES backtests on real daily returns (PREREG T3, V1-V4).

Run: nice -n 10 $SP/apexvenv/bin/python t3_var.py -> out/t3_var.txt, out/t3_cells.csv
"""
import math
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k7lib as K  # noqa: E402

out = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.append(s)

SERIES = [("SPX", "SPX", None), ("IXIC", "IXIC", None), ("BTC", "BTC", "2015-01-01"), ("NQL", "NQL", None)]
LEVELS = [0.95, 0.99]
ES_LEVEL = 0.975
LAM = 0.94
GRID = (np.arange(200) + 0.5) / 200.0          # tail grid for ES by quantile averaging


def ewma_sigma(L):
    """sigma_t from losses up to t-1 (zero mean). Seed: variance of the first 30 observations."""
    s2 = np.empty(L.size)
    s2[0] = np.var(L[:30])
    for t in range(1, L.size):
        s2[t] = LAM * s2[t - 1] + (1 - LAM) * L[t - 1] ** 2
    return np.sqrt(s2)


def forecasts(L, W):
    """Per day t >= W: VaR at LEVELS and ES at ES_LEVEL for each method, using L[t-W:t] only."""
    n = L.size
    sig = ewma_sigma(L)
    eps = L / sig                                   # sig[j] uses info < j, so eps[j] is a causal standardised loss
    res = {m: {a: np.full(n, np.nan) for a in LEVELS + ["ES"]} for m in ("HS", "N", "CF", "EWMA", "FHS")}
    cf_out = np.zeros(n, bool)
    zs = {a: st.norm.ppf(a) for a in LEVELS}
    zES = st.norm.ppf(ES_LEVEL)
    ug = ES_LEVEL + (1 - ES_LEVEL) * GRID          # u grid in (0.975, 1)
    zg = st.norm.ppf(ug)
    for t in range(W, n):
        w = L[t - W:t]
        mu, sd = w.mean(), w.std(ddof=1)
        S = st.skew(w); Kx = st.kurtosis(w)
        cf_out[t] = not K.cf_in_domain(S, Kx)
        for a in LEVELS:
            res["HS"][a][t] = np.quantile(w, a)
            res["N"][a][t] = mu + sd * zs[a]
            res["CF"][a][t] = mu + sd * K.cf_z(zs[a], S, Kx)
            res["EWMA"][a][t] = sig[t] * zs[a]
            res["FHS"][a][t] = sig[t] * np.quantile(eps[t - W:t], a)
        q = np.quantile(w, ES_LEVEL)
        res["HS"]["ES"][t] = w[w >= q].mean()
        res["N"]["ES"][t] = mu + sd * st.norm.pdf(zES) / (1 - ES_LEVEL)
        res["CF"]["ES"][t] = mu + sd * K.cf_z(zg, S, Kx).mean()
        res["EWMA"]["ES"][t] = sig[t] * st.norm.pdf(zES) / (1 - ES_LEVEL)
        e = eps[t - W:t]
        res["FHS"]["ES"][t] = sig[t] * np.quantile(e, ug).mean()
    # VaR at the ES level (for the ES-exceedance days)
    var975 = {}
    for m in res:
        v = np.full(n, np.nan)
        for t in range(W, n):
            w = L[t - W:t]
            if m == "HS":
                v[t] = np.quantile(w, ES_LEVEL)
            elif m == "N":
                v[t] = w.mean() + w.std(ddof=1) * zES
            elif m == "CF":
                v[t] = w.mean() + w.std(ddof=1) * K.cf_z(zES, st.skew(w), st.kurtosis(w))
            elif m == "EWMA":
                v[t] = sig[t] * zES
            else:
                v[t] = sig[t] * np.quantile(eps[t - W:t], ES_LEVEL)
        var975[m] = v
    return res, var975, cf_out


rows = []
t0 = time.time()
for lab, sid, start in SERIES:
    df = K.load(sid, "1D", start=start)
    c = df.close.to_numpy(float)
    ok = c > 0
    r = np.diff(np.log(c[ok]))
    dates = pd.to_datetime(df.time.to_numpy()[ok][1:], unit="ms")
    P(f"\n### {lab}: {r.size} daily log returns {dates[0].date()} .. {dates[-1].date()}; "
      f"skew {st.skew(r):+.2f} excess kurt {st.kurtosis(r):.1f}  ({time.time()-t0:.0f}s)")
    for side, L in (("long", -r), ("short", r)):
        for W in (250, 500):
            if r.size < W + 250:
                continue
            res, v975, cfo = forecasts(L, W)
            idx = np.arange(W, r.size)
            thirds = np.array_split(idx, 3)
            P(f"  {side} W={W}: test days {idx.size}; CF parameters outside the Maillard domain on "
              f"{cfo[idx].mean():.1%} of days")
            for part, ii in [("all", idx), ("T1", thirds[0]), ("T2", thirds[1]), ("T3", thirds[2])]:
                for m in res:
                    for a in LEVELS:
                        I = (L[ii] > res[m][a][ii]).astype(int)
                        x = int(I.sum()); nn = ii.size
                        lr_uc, p_uc = K.kupiec(x, nn, 1 - a)
                        lr_ind, p_ind = K.christoffersen(I)
                        lr_cc = lr_uc + lr_ind
                        rows.append({"series": lab, "side": side, "W": W, "part": part, "method": m, "level": a,
                                     "n": nn, "x": x, "rate": x / nn, "p_uc": p_uc, "p_ind": p_ind,
                                     "p_cc": float(1 - st.chi2.cdf(lr_cc, 2))})
                    # ES check on 97.5% VaR exceedance days
                    ex = ii[L[ii] > v975[m][ii]]
                    if ex.size >= 5:
                        ratio = L[ex] / res[m]["ES"][ex]
                        lo, hi = K.fast_stationary_mean_ci(ratio, 5.0, 2000, seed=3)
                        rows.append({"series": lab, "side": side, "W": W, "part": part, "method": m, "level": "ES",
                                     "n": ii.size, "x": int(ex.size), "rate": ex.size / ii.size,
                                     "es_ratio": float(ratio.mean()), "es_lo": lo, "es_hi": hi})
            sub = [z for z in rows if z["series"] == lab and z["side"] == side and z["W"] == W and z["part"] == "all"]
            for m in res:
                cells = [z for z in sub if z["method"] == m]
                txt = []
                for z in cells:
                    if z["level"] == "ES":
                        txt.append(f"ES97.5 ratio {z['es_ratio']:.3f} [{z['es_lo']:.3f},{z['es_hi']:.3f}] "
                                   f"(n_exc {z['x']}, rate {z['rate']:.4f})")
                    else:
                        txt.append(f"{z['level']}: rate {z['rate']:.4f} p_uc {z['p_uc']:.3f} p_ind {z['p_ind']:.3f} "
                                   f"p_cc {z['p_cc']:.3f}")
                P(f"    {m:4s}: " + " | ".join(txt))

cells = pd.DataFrame(rows)
cells.to_csv(os.path.join(K.OUT, "t3_cells.csv"), index=False)

P("\n================ HYPOTHESES (evaluated at W = 250 and W = 500; supported only if it holds at both) ================")
a = cells[(cells.part == "all") & (cells.side == "long")]
def cell(s, m, lvl, W):
    z = a[(a.series == s) & (a.method == m) & (a.level == lvl) & (a.W == W)]
    return z.iloc[0] if len(z) else None
v1 = []
for W in (250, 500):
    for s in ("SPX", "BTC"):
        z = cell(s, "N", 0.99, W)
        v1.append(z is not None and z.rate > 0.01 and z.p_uc < 0.05)
        P(f"V1 {s} W={W}: Normal 99% rate {z.rate:.4f} p_uc {z.p_uc:.4f}")
P(f"V1: {'SUPPORTED' if all(v1) else 'NOT SUPPORTED'}")
v2 = []
for W in (250, 500):
    k = 0
    for s in ("SPX", "IXIC", "BTC"):
        zn, zh, zc = cell(s, "N", 0.99, W), cell(s, "HS", 0.99, W), cell(s, "CF", 0.99, W)
        good = abs(zh.rate - .01) < abs(zn.rate - .01) and abs(zc.rate - .01) < abs(zn.rate - .01)
        k += good
        P(f"V2 {s} W={W}: |err| N {abs(zn.rate-.01):.4f} HS {abs(zh.rate-.01):.4f} CF {abs(zc.rate-.01):.4f} -> {good}")
    v2.append(k >= 2)
P(f"V2: {'SUPPORTED' if all(v2) else 'NOT SUPPORTED'}")
v3 = []
for W in (250, 500):
    for lvl in (0.95, 0.99):
        stat = [cell("SPX", m, lvl, W) for m in ("HS", "N", "CF")]
        dyn = [cell("SPX", m, lvl, W) for m in ("EWMA", "FHS")]
        ok = all(z.p_ind < 0.05 for z in stat) and all(d.p_ind > max(z.p_ind for z in stat) for d in dyn)
        v3.append(ok)
        P(f"V3 SPX W={W} {lvl}: p_ind HS {stat[0].p_ind:.4f} N {stat[1].p_ind:.4f} CF {stat[2].p_ind:.4f} | "
          f"EWMA {dyn[0].p_ind:.4f} FHS {dyn[1].p_ind:.4f} -> {ok}")
P(f"V3: {'SUPPORTED' if all(v3) else 'NOT SUPPORTED'}")
v4 = []
for W in (250, 500):
    for s in ("SPX", "BTC"):
        z = a[(a.series == s) & (a.method == "N") & (a.level == "ES") & (a.W == W)].iloc[0]
        v4.append(z.es_ratio > 1 and z.es_lo > 1)
        P(f"V4 {s} W={W}: Normal ES ratio {z.es_ratio:.3f} [{z.es_lo:.3f},{z.es_hi:.3f}]")
P(f"V4: {'SUPPORTED' if all(v4) else 'NOT SUPPORTED'}")
P(f"\nrun time {time.time()-t0:.0f}s")
open(os.path.join(K.OUT, "t3_var.txt"), "w").write("\n".join(out) + "\n")
