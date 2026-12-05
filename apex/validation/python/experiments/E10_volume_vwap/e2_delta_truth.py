"""E10 extension E2 (pre-registered in section E): Q4b and Q4c.
Q4b: Binance BTCUSDC 1h true taker delta vs proxies built from Bitstamp 1-minute intrabars (cross-venue), compared with
     hourly-candle proxies of both venues.
Q4c: information of each proxy beyond ANY function of the bar's own return: delta/V on 20 quantile-bin dummies of the
     own return x = (C - O)/ATR14 (M0) vs M0 + proxy (M1); first half fit, second half Delta R^2 (CI: block bootstrap
     of the second half with frozen coefficients; CME blocks = days, BTC blocks = ISO weeks).
Run: python3 -I e2_delta_truth.py -> out/e2_delta_truth.txt
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import ext_common as X  # noqa: E402
from q4_delta_proxies import Phi, tick_rule_sign, bar_proxies  # noqa: E402

OUT = L.OUT + "e2_delta_truth.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def basic(r, p, x):
    """r = ref/V, p = proxy/V, x = own return. Pearson, sign agreement (ref != 0; proxy 0 = disagree), linear partial r."""
    m = ~np.isnan(r) & ~np.isnan(p) & ~np.isnan(x)
    r, p, x = r[m], p[m], x[m]
    pear = np.corrcoef(r, p)[0, 1]
    nz = r != 0
    agree = (np.sign(r[nz]) == np.sign(p[nz])).mean()

    def resid(a, b):
        B = np.c_[np.ones(len(b)), b]
        c, *_ = np.linalg.lstsq(B, a, rcond=None)
        return a - B @ c
    pc = np.corrcoef(resid(r, x), resid(p, x))[0, 1]
    return pear, agree, pc, int(m.sum())


def dr2_bins(r, p, x, blk, n_boot=1000, seed=5):
    """Delta R^2 (second half) of M1 = bins(x) + p over M0 = bins(x); coefficients fit on the first half."""
    m = ~np.isnan(r) & ~np.isnan(p) & ~np.isnan(x)
    r, p, x, blk = r[m], p[m], x[m], np.asarray(blk)[m]
    h = len(r) // 2
    edges = np.quantile(x[:h], np.linspace(0, 1, 21)[1:-1])
    b = np.digitize(x, edges)
    D = np.zeros((len(x), 20)); D[np.arange(len(x)), b] = 1.0
    M0 = D; M1 = np.c_[D, p]
    c0 = X.ols(M0[:h], r[:h]); c1 = X.ols(M1[:h], r[:h])
    y = r[h:]; e0 = (y - M0[h:] @ c0) ** 2; e1 = (y - M1[h:] @ c1) ** 2; dev = (y - r[:h].mean()) ** 2
    r2_0 = 1 - e0.sum() / dev.sum(); r2_1 = 1 - e1.sum() / dev.sum()
    ub, inv = np.unique(blk[h:], return_inverse=True); nb = len(ub)
    s0 = np.bincount(inv, e0, nb); s1 = np.bincount(inv, e1, nb); sd = np.bincount(inv, dev, nb)
    rng = np.random.default_rng(seed); bs = np.empty(n_boot)
    for k in range(n_boot):
        w = np.bincount(rng.integers(0, nb, nb), minlength=nb)
        bs[k] = ((w * s0).sum() - (w * s1).sum()) / (w * sd).sum()
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return r2_0, r2_1 - r2_0, lo, hi


def report(lab, r, p, x, blk):
    pear, agree, pc, n = basic(r, p, x)
    r20, d, lo, hi = dr2_bins(r, p, x, blk)
    say(f"    {lab:34s} r={pear:+.3f} sign={agree*100:5.1f}% partial|x={pc:+.3f}  "
        f"R2(bins of x)={r20:.3f}  dR2(+proxy)={d:+.4f} [{lo:+.4f}, {hi:+.4f}]  n={n}")
    return agree, d, lo


# ------------------------------------------------------------------------------------------------ Q4c on CME
def q4c_cme():
    say("Q4c CME: reference = 1-second tick rule (agreement, not accuracy); x = chart-bar (C-O)/ATR14")
    for sym in ["6E", "6B", "M6E", "M6B", "MBT", "MET"]:
        d = L.load_1s(sym)
        d["ref"] = tick_rule_sign(d.close.values.astype(float)) * d.volume.values
        agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "ref": "sum"}
        ib = d.set_index("ts").resample("1min", label="left", closed="left").agg(agg).dropna(subset=["open"])
        q1, q2, q3, q7 = bar_proxies(ib.reset_index())
        ib["i1"], ib["i3"], ib["i7"] = q1, q3, q7
        say(f"\n  == {sym}")
        for rule in ["5min", "15min", "1h"]:
            cb = d.set_index("ts").resample(rule, label="left", closed="left").agg(agg).dropna(subset=["open"])
            cb = cb[cb.volume > 0]
            p1, p2, p3, _ = bar_proxies(cb.reset_index())
            A = L.atr(cb.reset_index())
            v = cb.volume.values.astype(float)
            x = (cb.close.values - cb.open.values) / A
            r = cb.ref.values / v
            s = ib[["i1", "i3", "i7"]].resample(rule, label="left", closed="left").sum().reindex(cb.index)
            blk = cb.index.normalize().values.astype("datetime64[D]").astype(np.int64)
            say(f"   chart {rule} (bars {len(cb)})")
            for lab, pr in [("P1 bar sign", p1), ("P2 close location", p2), ("P3 BVC (chart bar)", p3),
                            ("P4 1m-intrabar sign", s.i1.values), ("P6 1m-intrabar BVC", s.i3.values),
                            ("P7 1m-intrabar tick rule", s.i7.values)]:
                report(lab, r, pr / v, x, blk)


# ------------------------------------------------------------------------------------------------ Q4b BTC
def intrabar_bitstamp(m):
    """Bitstamp 1-minute frame -> per-minute signed quantities (volume-weighted and equal-weighted)."""
    c = m.close.values.astype(float); h = m.high.values.astype(float); l = m.low.values.astype(float)
    v = m.volume.values.astype(float)
    s = tick_rule_sign(c)
    dc = np.diff(c, prepend=np.nan)
    sig = pd.Series(dc).shift(1).rolling(100, min_periods=30).std().values
    z = np.where((sig > 0) & ~np.isnan(dc), dc / np.where(sig > 0, sig, 1), 0.0)
    bvc = 2 * Phi(z) - 1
    rng = h - l
    clv = np.where(rng > 0, (2 * c - h - l) / np.where(rng > 0, rng, 1), 0.0)
    f = pd.DataFrame({"I1": v * s, "I2": v * bvc, "I3": v * clv, "W": v,
                      "I4": s, "I5": bvc, "I6": clv, "N": np.ones(len(c))}, index=m.ts)
    return f


def q4b_btc():
    say("\nQ4b BTC: truth = Binance BTCUSDC taker delta (2*takerBuy - V); intrabars = Bitstamp BTC/USD 1-minute (cross-venue)")
    b = L.load_btc_binance()
    b = b[(b.ts >= "2024-01-01") & (b.ts < "2025-11-21")].reset_index(drop=True)
    t0 = int(pd.Timestamp("2024-01-01").value // 10**6); t1 = int(pd.Timestamp("2025-11-21").value // 10**6)
    m = X.load_lab("BTC", "1m", clean=True, tz="UTC", start_ms=t0 - 200 * 60000, end_ms=t1)
    say(f"  Binance 1h bars {len(b)}; Bitstamp 1m bars {len(m)} (zero-volume minutes {np.mean(m.volume.values == 0)*100:.1f}%)")
    f = intrabar_bitstamp(m)
    f = f[f.index >= "2024-01-01"]
    for rule in ["1h", "4h"]:
        bb = b.set_index("ts")[["open", "high", "low", "close", "volume", "delta"]].resample(rule, label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "delta": "sum"}).dropna(subset=["open"])
        bb = bb[bb.volume > 0]
        sb = m.set_index("ts")[["open", "high", "low", "close", "volume"]]
        sb = sb[sb.index >= "2024-01-01"].resample(rule, label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).reindex(bb.index)
        ib = f.resample(rule, label="left", closed="left").sum().reindex(bb.index)
        v = bb.volume.values.astype(float)
        r = bb.delta.values / v
        A = L.atr(bb.reset_index())
        x = (bb.close.values - bb.open.values) / A
        iso = bb.index.isocalendar()
        blk = (iso.year.astype(int) * 100 + iso.week.astype(int)).values
        p1, p2, p3, _ = bar_proxies(bb.reset_index())
        okS = sb.volume.values > 0
        sbf = sb.copy(); sbf.loc[~okS, "volume"] = np.nan
        q1, q2, q3, _ = bar_proxies(sbf.fillna({"volume": 0}).reset_index())
        vs = sb.volume.values.astype(float)
        rc = np.corrcoef(np.diff(np.log(bb.close.values)), np.nan_to_num(np.diff(np.log(sb.close.values))))[0, 1]
        say(f"\n  chart {rule}: bars {len(bb)}; corr of Binance vs Bitstamp {rule} log returns {rc:.4f}; "
            f"median Bitstamp 1m bars per {rule} {np.nanmedian(ib.N.values):.0f}")
        res = {}
        rows = [("Binance candle P1 sign", p1 / v), ("Binance candle P2 close-loc", p2 / v), ("Binance candle P3 BVC", p3 / v),
                ("Bitstamp candle P1 sign", np.where(vs > 0, q1 / np.where(vs > 0, vs, 1), np.nan)),
                ("Bitstamp candle P2 close-loc", np.where(vs > 0, q2 / np.where(vs > 0, vs, 1), np.nan)),
                ("Bitstamp candle P3 BVC", np.where(vs > 0, q3 / np.where(vs > 0, vs, 1), np.nan)),
                ("I1 Bitstamp 1m tick rule (V-wt)", ib.I1.values / ib.W.values),
                ("I2 Bitstamp 1m BVC (V-wt)", ib.I2.values / ib.W.values),
                ("I3 Bitstamp 1m close-loc (V-wt)", ib.I3.values / ib.W.values),
                ("I4 Bitstamp 1m tick rule (equal)", ib.I4.values / ib.N.values),
                ("I5 Bitstamp 1m BVC (equal)", ib.I5.values / ib.N.values),
                ("I6 Bitstamp 1m close-loc (equal)", ib.I6.values / ib.N.values)]
        for lab, p in rows:
            p = np.where(np.isfinite(p), p, np.nan)
            res[lab] = report(lab, r, p, x, blk)
        best_c = max(res[k][0] for k in res if k.startswith("Binance candle"))
        best_i = max((res[k][0], k) for k in res if k.startswith("I"))
        say(f"  READING ({rule}): best intrabar proxy {best_i[1]} sign {best_i[0]*100:.1f}% vs best Binance candle {best_c*100:.1f}% "
            f"(diff {100*(best_i[0]-best_c):+.1f} pp); its dR2 {res[best_i[1]][1]:+.4f} -> "
            + ("1-minute intrabars recover aggressor information" if (best_i[0] - best_c >= 0.05 and res[best_i[1]][1] >= 0.05)
               else "candle delta = a re-expression of the price path (pre-stated rule not met)"))


if __name__ == "__main__":
    say("E10 extension E2: Q4b (true aggressor delta vs 1-minute intrabar proxies) and Q4c (information beyond own return)")
    q4c_cme()
    q4b_btc()
    open(OUT, "w").write("\n".join(lines) + "\n")
