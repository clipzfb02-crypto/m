"""R10 (6): TC_RETEST 1h across the 12 declared variants (E16 stored results), a check that R10's independent simulator
(r10_retest.py) reproduces E16's gross R trade by trade, the edge by data subset (BTC / ex-BTC / CME only), and an
EXPLORATORY outcome decomposition (event vs geometry-matched random: stop / time / target shares and mean R)."""
import numpy as np
import pandas as pd
from numba import njit

import r10_retest as RR
from r10_common import OUT, R10OUT, VARS, sboot

DS1H = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h"]
R = pd.read_pickle(f"{R10OUT}/r10_retest_1h.pkl")
for mode in ("", "_TEST"):
    lab = "TEST" if mode else "DEV"
    E = pd.concat([pd.read_pickle(f"{OUT}/events_{ds}{mode}.pkl") for ds in DS1H], ignore_index=True)
    E["date"] = pd.to_datetime(E.sday).values.astype("datetime64[D]")
    g = E[E.setup_name == "TC_RETEST"]
    m = g.merge(R, left_on=["ds", "t", "dir"], right_on=["ds", "t", "d"], how="inner")
    for tg, v in (("S", "k0_S_24"), ("R2", "k0_R2_24")):
        a, b = m[f"gR_{v}"].values, m[f"gR_{tg}"].values
        ok = np.isfinite(a) | np.isfinite(b)
        print(f"{lab} {tg}: R10 simulator vs E16 gross R on {int(ok.sum())} trades: max |diff| "
              f"{np.nanmax(np.abs(a[ok] - b[ok])):.3g}, traded/not-traded disagreements {int((np.isfinite(a) != np.isfinite(b)).sum())}")
    for v in VARS:
        tr = g[g[f"st_{v}"] == 0]
        ok = np.isfinite(tr[f"rgR_{v}"].values)
        n, mu, lo, hi, _ = sboot((tr[f"gR_{v}"] - tr[f"rgR_{v}"]).values[ok], tr.date.values[ok])
        hd = ((tr[f"oc_{v}"] == 1).astype(float) - tr[f"rhit_{v}"]).values[ok].mean()
        print(f"{lab} {v}: n {n} gross edge vs matched random {mu:+.3f} [{lo:+.3f}, {hi:+.3f}] hit diff {hd:+.3f}")
    tr = g[g["st_k0_S_24"] == 0]
    for sub, msk in (("all 1h", np.ones(len(tr), bool)), ("BTC_1h only", tr.ds.values == "BTC_1h"),
                     ("ex-BTC (NQL + CME)", tr.ds.values != "BTC_1h"), ("CME only", ~tr.ds.isin(["BTC_1h", "NQL_1h"]).values)):
        x = tr[msk]
        ok = np.isfinite(x["rgR_k0_S_24"].values)
        n, mu, lo, hi, _ = sboot((x["gR_k0_S_24"] - x["rgR_k0_S_24"]).values[ok], x.date.values[ok])
        print(f"{lab} k0_S_24 {sub}: n {n} ({msk.mean():.0%}) gross edge {mu:+.3f} [{lo:+.3f}, {hi:+.3f}]")


@njit(cache=True)
def trade_oc(o, h, l, c, flat, t, d, I, T, H, tick):
    """Same A.4 engine as r10_retest.trade, also returning the outcome (+1 target, -1 stop, 0 time)."""
    n = len(c)
    e = t + 1
    if e >= n or flat[t]:
        return 0, 0.0, 0.0, 9
    ent = o[e]
    if d * (ent - I) <= 0 or d * (T - ent) <= 0:
        return 0, 0.0, 0.0, 9
    b = e
    while b < n:
        if b > e:
            if d * (o[b] - I) <= 0:
                return 1, ent, o[b], -1
            if d * (o[b] - T) >= 0:
                return 1, ent, o[b], 1
        stp = (l[b] <= I) if d == 1 else (h[b] >= I)
        tgt = (h[b] >= T + tick) if d == 1 else (l[b] <= T - tick)
        if stp:
            return 1, ent, I, -1
        if tgt:
            return 1, ent, T, 1
        if b == e + H - 1 or flat[b]:
            return 1, ent, c[b], 0
        b += 1
    return 1, ent, c[n - 1], 0


rows = []
for name in DS1H:
    df, meta = RR.e16data.load(name)
    o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    seg = df.seg.values.astype(np.int64)
    flat = df.flat_before.values.astype(np.bool_)
    tick = float(meta["tick"])
    n = len(c)
    atr, pos, vr, st, brk, lvl = RR.feats(o, h, l, c, seg)
    hr = df.ts.dt.hour.values
    sess = np.select([(hr >= 18) | (hr < 2), hr < 8, hr < 12, hr < 16], [0, 1, 2, 3], 4)
    E = pd.concat([pd.read_pickle(f"{OUT}/events_{name}.pkl"), pd.read_pickle(f"{OUT}/events_{name}_TEST.pkl")])
    E = E[E.setup_name == "TC_RETEST"]
    sp_all = np.array([RR.split_of(t, n) for t in range(n)])
    okbar = (pos >= 100) & np.isfinite(atr) & (atr > 0)
    rng = np.random.default_rng(99)
    for r in E.itertuples():
        t, d, I, T, S, A = r.t, r.dir, r.I, r.T, r.S, r.A
        ok, ent, ex, oc = trade_oc(o, h, l, c, flat, t, d, I, T, 24, tick)
        if not ok:
            continue
        rows.append(dict(ds=name, split=r.split, who="EVENT", oc=oc, R=d * (ex - ent) / S, structural=r.fb == 0))
        pool = np.flatnonzero(okbar & (sp_all == r.split) & (sess == sess[t]) & (vr == vr[t]))
        k = 0
        for tp in pool[rng.integers(0, len(pool), 60)]:
            Ap = atr[tp]
            Sp = S / A * Ap
            okp, ep, xp, ocp = trade_oc(o, h, l, c, flat, tp, d, c[tp] - d * Sp, c[tp] + (T - c[t]) / A * Ap, 24, tick)
            if not okp:
                continue
            rows.append(dict(ds=name, split=r.split, who="RAND", oc=ocp, R=d * (xp - ep) / Sp, structural=r.fb == 0))
            k += 1
            if k >= 10:
                break
D = pd.DataFrame(rows)
D["sp"] = np.where(D.split < 2, "DEV", "TEST")
D.to_pickle(f"{R10OUT}/r10_retest_decomp.pkl")
print("EXPLORATORY decomposition, primary variant geometry (event vs 10 geometry-matched random entries each):")
for (sp, btc), g0 in D.groupby(["sp", D.ds == "BTC_1h"]):
    for who, g in g0.groupby("who"):
        sh = g.oc.value_counts(normalize=True)
        mr = g.groupby("oc").R.mean()
        print(f"  {sp} {'BTC  ' if btc else 'exBTC'} {who:5s} n={len(g):6d} mean gross R {g.R.mean():+.3f} | stop/time/target "
              f"{sh.get(-1, 0):.3f}/{sh.get(0, 0):.3f}/{sh.get(1, 0):.3f} | mean R on target hits {mr.get(1, np.nan):+.3f}")
