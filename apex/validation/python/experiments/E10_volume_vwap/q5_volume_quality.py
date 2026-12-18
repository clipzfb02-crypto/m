"""E10 Q5: tick-count vs real volume, cross-venue BTC volume, FX tick-volume seasonality shape, and feed-quality
detection rules (pre-registration A7)."""
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import common as C  # noqa: E402
import q1_volume_events as Q1  # noqa: E402

OUT = L.OUT + "q5_volume_quality.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def spearman(a, b):
    m = ~np.isnan(a) & ~np.isnan(b)
    ra = pd.Series(a[m]).rank().values; rb = pd.Series(b[m]).rank().values
    return np.corrcoef(ra, rb)[0, 1], int(m.sum())


def kappa(a, b):
    m = ~np.isnan(a) & ~np.isnan(b)
    x = a[m].astype(bool); y = b[m].astype(bool)
    po = (x == y).mean(); pe = x.mean() * y.mean() + (1 - x.mean()) * (1 - y.mean())
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


def rvol_series(df, col, hourly):
    t = df[["ts", col]].rename(columns={col: "volume"}).copy()
    t["slot"] = t.ts.dt.strftime("%H") if hourly else t.ts.dt.strftime("%H:%M")
    return L.tod_rvol(t, "slot", 20, 10)


def compare(name, df, a, b, hourly):
    la = np.log(df[a].values.astype(float)); lb = np.log(df[b].values.astype(float))
    m = np.isfinite(la) & np.isfinite(lb)
    r = np.corrcoef(la[m], lb[m])[0, 1]
    ra = rvol_series(df, a, hourly); rb = rvol_series(df, b, hourly)
    sp, n = spearman(ra, rb)
    ka = kappa(np.where(np.isnan(ra), np.nan, ra >= 1.5), np.where(np.isnan(rb), np.nan, rb >= 1.5))
    ok = sp >= 0.8 and ka >= 0.6
    say(f"  {name:34s} corr(log) {r:+.3f}  Spearman(RVOL) {sp:+.3f} (n {n})  kappa(RVOL>=1.5) {ka:+.3f}  -> "
        f"{'ACCEPT as substitute' if ok else 'REJECT as substitute'}")
    return ra, rb


def main():
    say("E10 Q5 volume quality")
    say("\n(a) tick count vs real volume (CME 1-second bars; tick = 1s bar whose close differs from the previous close)")
    for sym in ["6E", "6B", "M6E", "M6B", "MBT", "MET"]:
        d = L.load_1s(sym)
        d["tick"] = (d.close.diff().fillna(0) != 0).astype(float)
        d["active"] = 1.0
        for rule, hourly in [("5min", False), ("1h", True)]:
            r = d.set_index("ts").resample(rule, label="left", closed="left").agg(
                {"volume": "sum", "tick": "sum", "active": "sum"})
            r = r[r.active > 0].reset_index()
            r["tick"] = r.tick.replace(0, np.nan)
            nsess = d.sess.nunique()
            compare(f"{sym} {rule} ticks vs volume ({nsess} sess)", r, "volume", "tick", hourly)
            compare(f"{sym} {rule} active-seconds vs volume", r, "volume", "active", hourly)
    b2 = L.load_btc_binance()
    compare("BTC Binance 1h trades vs volume", b2, "volume", "ntrades", True)

    say("\n(b) cross-venue BTC 1h: B1 (btc_1h.csv) vs B2 (Binance BTCUSDC), overlap")
    b1 = L.load_btc_csv()
    m = b1.merge(b2[["ts", "volume", "close"]], on="ts", suffixes=("_b1", "_b2"))
    say(f"  overlap bars {len(m)} {m.ts.min()} -> {m.ts.max()}; median close ratio {np.median(m.close_b1/m.close_b2):.6f}")
    ra, rb = compare("B1 vs B2 volume", m, "volume_b1", "volume_b2", True)
    # Q1 events on B2 (overlap period) -> RVOL class under each venue's volume
    bb = b2[b2.ts.isin(m.ts)].reset_index(drop=True)
    bb = C._finish(bb[["ts", "open", "high", "low", "close", "volume"]], False, None, True); bb["seg"] = 0
    mm = m.set_index("ts")
    bb["rvol_b2"] = pd.Series(rb, index=m.ts).reindex(bb.ts).values
    bb["rvol_b1"] = pd.Series(ra, index=m.ts).reindex(bb.ts).values
    bb["rvol"] = bb.rvol_b2; bb["vpct"] = np.nan
    E = Q1.events(bb, 24)

    def cls(x):
        return np.where(np.isnan(x), np.nan, np.where(x >= 1.5, 2, np.where(x < 0.8, 0, 1)))
    c2 = cls(bb.rvol_b2.values[E.t.values]); c1 = cls(bb.rvol_b1.values[E.t.values])
    ok = ~np.isnan(c1) & ~np.isnan(c2)
    say(f"  Q1 events on the overlap: {len(E)}; RVOL class (low/mid/high) differs between venues for "
        f"{(c1[ok] != c2[ok]).mean()*100:.1f}% (n {ok.sum()}); high-vs-low flips {((c1[ok]-c2[ok])**2 == 4).mean()*100:.1f}%")

    say("\n(c) intraday seasonality shape: EURUSD spot broker tick volume (2017-18) vs 6E real volume (2026), mean log volume by hour")
    fx = L.load_eurusd_spot()
    d6 = L.load_smt_bars("6E", "1h")
    fx["hu"] = fx.ts.dt.hour  # file is UTC (asset study convention)
    d6["hu"] = d6.ts_utc.dt.hour
    fx["he"] = fx.ts.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.hour
    d6["he"] = d6.ts.dt.hour
    for lab, k in [("UTC hour", "hu"), ("ET hour", "he")]:
        pf = np.log(fx.volume.clip(lower=1)).groupby(fx[k]).mean()
        p6 = np.log(d6.volume.clip(lower=1)).groupby(d6[k]).mean()
        j = pf.index.intersection(p6.index)
        r = np.corrcoef(pf.loc[j], p6.loc[j])[0, 1]
        rs, _ = spearman(pf.loc[j].values, p6.loc[j].values)
        say(f"  by {lab}: Pearson {r:+.3f}  Spearman {rs:+.3f} over {len(j)} hours; peak hour spot {pf.idxmax()} vs 6E {p6.idxmax()}; "
            f"trough spot {pf.idxmin()} vs 6E {p6.idxmin()}")

    say("\n(d) feed-quality detection rules (window 100 bars)")
    def rules(v, close=None):
        v = pd.Series(v, dtype=float)
        r_na = v.isna().mean()
        zero = (v.fillna(0) == 0).astype(float).rolling(100, min_periods=100).mean()
        const = (v.rolling(100, min_periods=100).std() == 0)
        same = (v.diff() == 0).astype(int)
        run = same.groupby((same == 0).cumsum()).cumsum().max()
        out = dict(na_share=r_na, max_zero_share100=float(zero.max()) if zero.notna().any() else np.nan,
                   const_windows=float(const.mean()), max_identical_run=int(run) if not np.isnan(run) else 0)
        if close is not None:
            c = pd.Series(close, dtype=float); r1 = c.pct_change()
            big = r1.abs() > 0.005
            rev = big & (r1.shift(-1).abs() > 0.005) & (np.sign(r1.shift(-1)) == -np.sign(r1)) & \
                ((r1 + r1.shift(-1)).abs() < 0.2 * r1.abs())
            out["full_reversals_per_1k_bars"] = 1000 * rev.sum() / len(c)
        return out

    def verdict(o):
        f = []
        if o["na_share"] > 0.5: f.append("NO-VOLUME")
        elif o["na_share"] > 0: f.append("PARTIAL-NA")
        if o.get("max_zero_share100", 0) > 0.10: f.append("ZERO-HEAVY")
        if o["const_windows"] > 0 or o["max_identical_run"] >= 20: f.append("CONSTANT")
        if o.get("full_reversals_per_1k_bars", 0) > 1.0: f.append("INTERLEAVED?")
        return ",".join(f) or "OK"
    sets = []
    nq5 = C.n1("5min"); sets.append(("N1 NQ 5m", nq5))
    for s in ["ES", "NQ", "CL", "GC"]:
        sets.append((f"C2 {s} 1h", L.load_cme(s, "1h")))
        sets.append((f"C1 {s} 1min", L.load_cme(s, "1min")))
    sets.append(("B1 BTC 1h", L.load_btc_csv())); sets.append(("B2 BTC 1h", b2)); sets.append(("EURUSD spot 1h", fx))
    rng = np.random.default_rng(3)
    v0 = nq5.volume.values.astype(float)
    syn = [("synthetic: NQ 5m 20% zeros", np.where(rng.random(len(v0)) < 0.2, 0.0, v0)),
           ("synthetic: NQ 5m constant volume", np.full(len(v0), 1.0)),
           ("synthetic: NQ 5m no volume (na)", np.full(len(v0), np.nan))]
    for name, d in sets:
        o = rules(d.volume.values, d.close.values)
        say(f"  {name:32s} {verdict(o):14s} " + " ".join(f"{k}={v:.3g}" for k, v in o.items()))
    for name, v in syn:
        o = rules(v, nq5.close.values)
        say(f"  {name:32s} {verdict(o):14s} " + " ".join(f"{k}={v:.3g}" for k, v in o.items()))
    open(OUT, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
