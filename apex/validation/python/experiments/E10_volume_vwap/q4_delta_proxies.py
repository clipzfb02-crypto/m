"""E10 Q4: Pine-buildable candle 'delta' proxies vs (a) 1-second tick-rule reference (CME, T1) and (b) Binance true
aggressor delta (BTC, B2). Pre-registration A6. The CME reference is itself a proxy: results are 'agreement with the
1-second tick rule', not accuracy.
"""
import math
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402

OUT = L.OUT + "q4_delta_proxies.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def Phi(x):
    return 0.5 * (1.0 + np.vectorize(math.erf)(x / math.sqrt(2.0)))


def tick_rule_sign(c):
    d = np.sign(np.diff(c, prepend=c[0]))
    s = pd.Series(d).replace(0, np.nan).ffill().fillna(0).values
    return s


def bar_proxies(b):
    """b: bars with open, high, low, close, volume -> P1 sign, P2 close location, P3 BVC (sigma: prior 100 bars)."""
    o, h, l, c, v = (b[k].values.astype(float) for k in ["open", "high", "low", "close", "volume"])
    p1 = v * np.sign(c - o)
    rng = h - l
    p2 = np.where(rng > 0, v * (2 * c - h - l) / np.where(rng > 0, rng, 1), 0.0)
    dc = np.diff(c, prepend=np.nan)
    sig = pd.Series(dc).shift(1).rolling(100, min_periods=30).std().values
    z = np.where((sig > 0) & ~np.isnan(dc), dc / np.where(sig > 0, sig, 1), 0.0)
    p3 = v * (2 * Phi(z) - 1)
    p7 = v * tick_rule_sign(c)
    return p1, p2, p3, p7


def metrics(ref, prx, v, ret):
    m = (v > 0) & ~np.isnan(prx) & ~np.isnan(ref) & ~np.isnan(ret)
    r = ref[m] / v[m]; p = prx[m] / v[m]; x = ret[m]
    pear = np.corrcoef(r, p)[0, 1]
    nz = r != 0
    agree = (np.sign(r[nz]) == np.sign(p[nz])).mean()
    # partial correlation of r and p given x
    def resid(a, b):
        B = np.c_[np.ones(len(b)), b]
        coef, *_ = np.linalg.lstsq(B, a, rcond=None)
        return a - B @ coef
    pc = np.corrcoef(resid(r, x), resid(p, x))[0, 1]
    return pear, agree, pc, int(m.sum())


def run_series(name, base, chart_rules, intrabar_rule, ref_col):
    """base: finest bars (1s for CME, 1h for BTC) with ref per bar in column ref_col."""
    say(f"\n== {name}")
    ib = None
    if intrabar_rule is not None:
        ib = base.set_index("ts").resample(intrabar_rule, label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", ref_col: "sum"}).dropna(subset=["open"])
        q1, q2, q3, q7 = bar_proxies(ib.reset_index())
        ib["i1"], ib["i2"], ib["i3"], ib["i7"] = q1, q2, q3, q7
    else:
        ib = base.set_index("ts").copy()
        q1, q2, q3, q7 = bar_proxies(base)
        ib["i1"], ib["i2"], ib["i3"], ib["i7"] = q1, q2, q3, q7
    for rule in chart_rules:
        agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
        cb = base.set_index("ts").resample(rule, label="left", closed="left").agg({**agg, ref_col: "sum"}).dropna(subset=["open"])
        cb = cb[cb.volume > 0]
        p1, p2, p3, _ = bar_proxies(cb.reset_index())
        A = L.atr(cb.reset_index())
        ret = (cb.close.values - cb.open.values) / A
        ref = cb[ref_col].values; v = cb.volume.values
        rows = [("P1 bar sign", p1), ("P2 close location", p2), ("P3 BVC", p3)]
        if rule != intrabar_rule:
            s = ib[["i1", "i2", "i3", "i7"]].resample(rule, label="left", closed="left").sum().reindex(cb.index)
            n_ib = ib.i1.resample(rule, label="left", closed="left").count().reindex(cb.index)
            rows += [("P4 intrabar sign", s.i1.values), ("P5 intrabar close-loc", s.i2.values),
                     ("P6 intrabar BVC", s.i3.values), ("P7 intrabar tick rule", s.i7.values)]
            say(f"  chart {rule}: bars {len(cb)}, median intrabars per bar {np.nanmedian(n_ib.values):.0f}")
        else:
            say(f"  chart {rule}: bars {len(cb)} (intrabar proxies = chart-bar proxies at this TF)")
        for lab, pr in rows:
            pear, agree, pc, n = metrics(ref, pr, v, ret)
            say(f"    {lab:22s} r={pear:+.3f}  sign agree={agree*100:5.1f}%  partial r|ret={pc:+.3f}  n={n}")
    return ib


def predict(name, cb, ref_col):
    """OLS r[t+1] ~ r[t] + delta[t]/V[t]; first half fit, second half R^2 (vs r[t]-only)."""
    c = cb.close.values; v = cb.volume.values
    r = np.diff(np.log(c), prepend=np.nan)
    dv = cb[ref_col].values / np.where(v > 0, v, np.nan)
    y = np.r_[r[1:], np.nan]
    m = ~np.isnan(r) & ~np.isnan(dv) & ~np.isnan(y)
    X = np.c_[np.ones(m.sum()), r[m], dv[m]]; Y = y[m]
    h = len(Y) // 2
    out = []
    for cols in ([0, 1], [0, 1, 2]):
        b, *_ = np.linalg.lstsq(X[:h][:, cols], Y[:h], rcond=None)
        pred = X[h:][:, cols] @ b
        r2 = 1 - np.sum((Y[h:] - pred) ** 2) / np.sum((Y[h:] - Y[:h].mean()) ** 2)
        out.append((b, r2))
    say(f"  {name}: OOS R2 r-only {out[0][1]*100:+.3f}%  r+delta {out[1][1]*100:+.3f}%  delta coef (fit half) {out[1][0][2]:+.2e}  n={len(Y)}")


def main():
    say("E10 Q4 delta proxies vs reference (CME: 1-second tick rule; BTC: Binance taker-buy delta)")
    for sym in ["6E", "6B", "M6E", "M6B", "MBT", "MET"]:
        d = L.load_1s(sym)
        s = tick_rule_sign(d.close.values.astype(float))
        d["ref"] = s * d.volume.values
        d = d[["ts", "open", "high", "low", "close", "volume", "ref"]]
        run_series(f"{sym} (1-second tick-rule reference)", d, ["1min", "5min", "15min", "1h"], "1min", "ref")
        if sym in ("6E", "6B"):
            cb = d.set_index("ts").resample("5min", label="left", closed="left").agg(
                {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "ref": "sum"}).dropna(subset=["open"])
            predict(f"{sym} 5m reference delta", cb[cb.volume > 0], "ref")
    b = L.load_btc_binance()[["ts", "open", "high", "low", "close", "volume", "delta"]]
    run_series("BTC Binance (true taker delta)", b, ["1h", "4h", "1D"], "1h", "delta")
    predict("BTC 1h true delta", b.set_index("ts"), "delta")
    open(OUT, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
