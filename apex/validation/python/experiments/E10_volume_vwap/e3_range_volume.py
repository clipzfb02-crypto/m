"""E10 extension E3 (pre-registered in section E): does volume add to the next-H-bar range forecast beyond volatility
and the clock (VX-08-9), and how much of that survives on substitute volume (tick count, trade count, another venue)?
y_t = ln((max H[t+1..t+H] - min L[t+1..t+H]) / ATR14_t)
B1 = 1, ln(ATR5/ATR14), ln(ATR14/ATR100), clock_t ; B2 = B1 + ln(TR_t/A_t) + ln(TR_t-1/A_t)   (TR floored at 0.01*A)
V  = ln RVOL_t (mean slot baseline), ln RVOL5_t, ln CRVOL_t (all clipped to +/-3)
clock_t = ln mean_{k=1..H} P_d(slot(t+k)); P_d(s) = mean of TR/A_prev at slot s over the 20 sessions before t's session.
Run: python3 -I e3_range_volume.py -> out/e3_range_volume.txt
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import common as C  # noqa: E402
import ext_common as X  # noqa: E402

OUT = L.OUT + "e3_range_volume.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def clock_factor(d, slot, H, A14):
    h, l, c = d.high.values, d.low.values, d.close.values
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.c_[h - l, np.abs(h - pc), np.abs(l - pc)], axis=1)
    a_prev = np.r_[np.nan, A14[:-1]]
    v = tr / a_prev
    tmp = pd.DataFrame({"sess": d.sess.values, "slot": slot, "v": v})
    piv = tmp.pivot_table(index="sess", columns="slot", values="v", aggfunc="mean").sort_index()
    P = piv.rolling(20, min_periods=10).mean().shift(1).values  # sessions x slots, prior sessions only
    di = np.searchsorted(piv.index.values, d.sess.values)
    si = np.searchsorted(piv.columns.values, slot)
    n = len(d)
    out = np.full(n, np.nan)
    step = 20000
    ks = np.arange(1, H + 1)
    for a in range(0, n, step):
        t = np.arange(a, min(n, a + step))
        idx = np.minimum(t[:, None] + ks[None, :], n - 1)
        vals = P[di[t][:, None], si[idx]]
        cnt = np.sum(~np.isnan(vals), axis=1)
        mu = np.nanmean(np.where(cnt[:, None] > 0, vals, 0.0), axis=1)
        mu[cnt < max(1, H // 2)] = np.nan
        out[t] = np.log(mu)
    out[np.arange(n) + H >= n] = np.nan
    return out, tr


def design(d, H, slot_fmt, vol_cols):
    d = d.reset_index(drop=True).copy()
    slot = d.ts.dt.strftime(slot_fmt).values
    d["slot"] = slot
    A14 = L.atr(d, 14); A5 = L.atr(d, 5); A100 = L.atr(d, 100)
    clk, tr = clock_factor(d, slot, H, A14)
    hi = pd.Series(d.high.values).rolling(H).max().shift(-H).values
    lo = pd.Series(d.low.values).rolling(H).min().shift(-H).values
    seg = d.seg.values if "seg" in d else np.zeros(len(d), int)
    same_seg = np.r_[seg[H:] == seg[:-H], np.zeros(H, bool)]
    F = pd.DataFrame({"y": np.where(same_seg, np.log((hi - lo) / A14), np.nan),
                      "c": 1.0, "a5": np.log(A5 / A14), "a100": np.log(A14 / A100), "clk": clk,
                      "tr0": np.log(np.maximum(tr, 0.01 * A14) / A14),
                      "tr1": np.log(np.maximum(np.r_[np.nan, tr[:-1]], 0.01 * A14) / A14),
                      "blk": d.blk.values, "split": d.split.values if "split" in d else "ALL", "ts": d.ts.values})
    for vc in vol_cols:
        tmp = d[["slot"]].copy(); tmp["volume"] = d[vc].astype(float).values
        rv = L.tod_rvol(tmp, "slot", 20, 10)
        base = tmp.volume.values / rv
        rv5 = pd.Series(tmp.volume.values).rolling(5).sum().values / pd.Series(base).rolling(5).sum().values
        cv = tmp.volume.groupby(d.sess.values).cumsum()
        tmp2 = d[["slot"]].copy(); tmp2["volume"] = cv.values
        crv = L.tod_rvol(tmp2, "slot", 20, 10)
        with np.errstate(divide="ignore", invalid="ignore"):
            F[f"rv_{vc}"] = np.clip(np.log(rv), -3, 3)
            F[f"rv5_{vc}"] = np.clip(np.log(rv5), -3, 3)
            F[f"crv_{vc}"] = np.clip(np.log(crv), -3, 3)
    F = F.replace([np.inf, -np.inf], np.nan)
    return F


B1 = ["c", "a5", "a100", "clk"]
B2 = B1 + ["tr0", "tr1"]


def vcols(vc):
    return [f"rv_{vc}", f"rv5_{vc}", f"crv_{vc}"]


def fit_eval(F, is_mask, oos_mask, base, add, n_boot=2000, seed=9):
    cols = base + add
    G = F.dropna(subset=["y"] + cols)
    im = is_mask.reindex(G.index).values; om = oos_mask.reindex(G.index).values
    y = G.y.values
    Xb = G[base].values; Xf = G[cols].values
    bb = X.ols(Xb[im], y[im]); bf = X.ols(Xf[im], y[im])
    ybar = y[im].mean()
    # in-sample Delta R2
    def r2(yv, yh, yb):
        return 1 - np.sum((yv - yh) ** 2) / np.sum((yv - yb) ** 2)
    dis = r2(y[im], Xf[im] @ bf, ybar) - r2(y[im], Xb[im] @ bb, ybar)
    yo = y[om]; eb = (yo - Xb[om] @ bb) ** 2; ef = (yo - Xf[om] @ bf) ** 2; dv = (yo - ybar) ** 2
    r2b = 1 - eb.sum() / dv.sum(); r2f = 1 - ef.sum() / dv.sum()
    ub, inv = np.unique(G.blk.values[om], return_inverse=True); nb = len(ub)
    sb = np.bincount(inv, eb, nb); sf = np.bincount(inv, ef, nb); sd = np.bincount(inv, dv, nb)
    rng = np.random.default_rng(seed); bs = np.empty(n_boot)
    for k in range(n_boot):
        w = np.bincount(rng.integers(0, nb, nb), minlength=nb)
        bs[k] = ((w * sb).sum() - (w * sf).sum()) / (w * sd).sum()
    lo, hi = np.percentile(bs, [2.5, 97.5])
    p = max(2 * min((bs <= 0).mean(), (bs >= 0).mean()), 1.0 / n_boot)
    return dict(r2b=r2b, r2f=r2f, d=r2f - r2b, lo=lo, hi=hi, p=p, dis=dis, n_is=int(im.sum()), n_oos=int(om.sum()),
                coef=dict(zip(cols, bf)))


def primary():
    say("== PRIMARY: N1 NQ (IS < 2024-07-01 <= OOS); OOS R2 vs IS mean; CI = block bootstrap of OOS blocks, frozen coefficients")
    res = {}
    for tf, fmt in [("5min", "%H:%M"), ("1h", "%H")]:
        d = C.n1(tf)
        for H in (12, 60):
            F = design(d, H, fmt, ["volume"])
            ism = F.split == "IS"; oom = F.split == "OOS"
            for bname, base in [("B1", B1), ("B2", B2)]:
                r = fit_eval(F, ism, oom, base, vcols("volume"))
                res[(tf, H, bname)] = r
                say(f"  N1 NQ {tf:4s} H={H:2d} {bname}: OOS R2 base {r['r2b']:.4f}  +V {r['r2f']:.4f}  dR2 {r['d']:+.4f} "
                    f"[{r['lo']:+.4f}, {r['hi']:+.4f}] p={r['p']:.4f}; IS dR2 {r['dis']:+.4f}; n IS {r['n_is']} OOS {r['n_oos']}")
                say("        coefficients (IS fit, +V model): " + ", ".join(f"{k} {v:+.3f}" for k, v in r["coef"].items()))
            # volume-only comparison (descriptive): B1 without clock, to show what the clock absorbs
            r = fit_eval(F, ism, oom, ["c", "a5", "a100"], vcols("volume"))
            say(f"        [descriptive] without clock: base(ATR only) OOS R2 {r['r2b']:.4f}, +V {r['r2f']:.4f}, dR2 {r['d']:+.4f}")
    ps = [res[("5min", 12, "B1")]["p"], res[("1h", 12, "B1")]["p"]]
    adj = L.holm(ps)
    ok = []
    for (tf, pa) in zip(["5min", "1h"], adj):
        r = res[(tf, 12, "B1")]
        ok.append(r["d"] >= 0.02 and r["lo"] > 0 and r["dis"] > 0 and pa < 0.05)
        say(f"  H9.1 {tf}: dR2 {r['d']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}] Holm p {pa:.4f}, IS {r['dis']:+.4f} -> {'meets' if ok[-1] else 'fails'}")
    say(f"  H9.1 (both TFs required): {'PASS' if all(ok) else 'FAIL'}")
    ok2 = []
    for tf in ["5min", "1h"]:
        r = res[(tf, 12, "B2")]
        ok2.append(r["d"] >= 0.01 and (r["lo"] > 0 or r["hi"] < 0))
    say(f"  H9.2 (B2, dR2 >= 0.01 and CI excl. 0 on both TFs): {'PASS' if all(ok2) else 'FAIL'}")
    return res


def degradation():
    say("\n== DEGRADATION: retention = dR2(substitute) / dR2(native), B1 + V, H = 12, same split")
    # (i) CME FX futures from 1-second files: native volume vs tick count vs active seconds
    for sym in ["6E", "6B", "M6E", "M6B"]:
        s = L.load_1s(sym)
        s["chg"] = (s.close.diff() != 0).astype(float)
        s["one"] = 1.0
        b = s.set_index("ts").resample("5min", label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "chg": "sum", "one": "sum"})
        b = b.dropna(subset=["open"]).reset_index()
        b = L.add_sess(b, True)
        b["blk"] = b.sess.values.astype("datetime64[D]").astype(np.int64)
        b["seg"] = 0
        F = design(b, 12, "%H:%M", ["volume", "chg", "one"])
        ok_rows = F.dropna(subset=["y"] + B1 + vcols("volume") + vcols("chg") + vcols("one")).index
        h = ok_rows[len(ok_rows) // 2]
        ism = pd.Series(F.index < h, index=F.index); oom = ~ism
        out = {}
        for vc, lab in [("volume", "native volume"), ("chg", "tick count"), ("one", "active seconds")]:
            G = F.loc[ok_rows]
            r = fit_eval(G, ism.loc[ok_rows], oom.loc[ok_rows], B1, vcols(vc))
            out[vc] = r
            say(f"  {sym:4s} 5m {lab:15s}: OOS R2 base {r['r2b']:.4f} +V {r['r2f']:.4f} dR2 {r['d']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}] "
                f"(n IS {r['n_is']} OOS {r['n_oos']})")
        nat = out["volume"]["d"]
        say(f"       retention tick count {out['chg']['d']/nat if nat != 0 else np.nan:+.2f}, active seconds "
            f"{out['one']['d']/nat if nat != 0 else np.nan:+.2f}  (native CI excludes 0: {out['volume']['lo'] > 0 or out['volume']['hi'] < 0})")
    # (ii) BTC 1h: Binance volume vs Binance trade count vs Bitstamp volume
    b = L.load_btc_binance()
    b = b[(b.ts >= "2023-10-01") & (b.ts < "2025-11-21")]
    st = X.load_lab("BTC", "1h", clean=True, tz="UTC")
    b = b.merge(st[["ts", "volume"]].rename(columns={"volume": "bitstamp"}), on="ts", how="left").reset_index(drop=True)
    iso = b.ts.dt.isocalendar()
    b["blk"] = (iso.year.astype(int) * 100 + iso.week.astype(int)).values
    b["seg"] = 0
    F = design(b, 12, "%H", ["volume", "ntrades", "bitstamp"])
    F = F.dropna(subset=["y"] + B1 + vcols("volume") + vcols("ntrades") + vcols("bitstamp"))  # common rows
    ism = (F.ts >= np.datetime64("2024-01-01")) & (F.ts < np.datetime64("2025-01-01"))
    oom = F.ts >= np.datetime64("2025-01-01")
    out = {}
    for vc, lab in [("volume", "Binance volume"), ("ntrades", "Binance trades"), ("bitstamp", "Bitstamp volume")]:
        r = fit_eval(F, ism, oom, B1, vcols(vc))
        out[vc] = r
        say(f"  BTC 1h {lab:16s}: OOS R2 base {r['r2b']:.4f} +V {r['r2f']:.4f} dR2 {r['d']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}] "
            f"(n IS {r['n_is']} OOS {r['n_oos']})")
    nat = out["volume"]["d"]
    say(f"       retention trade count {out['ntrades']['d']/nat:+.2f}, Bitstamp volume {out['bitstamp']['d']/nat:+.2f} "
        f"(native CI excludes 0: {out['volume']['lo'] > 0 or out['volume']['hi'] < 0})")


if __name__ == "__main__":
    say("E10 extension E3: volume in the range forecast beyond volatility and clock (VX-08-9) + degradation")
    primary()
    degradation()
    open(OUT, "w").write("\n".join(lines) + "\n")
