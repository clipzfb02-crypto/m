"""T19-T22 (PREREG3.md, SHA-256 in out/prereg3.sha256).

T19 calendar spread read from interleaved off-contract prints of vendor 1h files (GC: the known-corrupt file).
T20 GOOG daily: are the largest overnight gaps earnings-month events?
T21 implied-volatility percentile of the 2026-01-20..2026-04-15 window (OVX, GVZ, VIX, DVOL).
T22 Bitstamp BTC: weekend share of USD volume by year; 13-21 UTC share.
"""
import numpy as np
import pandas as pd
from k4lib import ad, atr, write

B = 10_000
rng = np.random.default_rng(7)
L = []

# ---------------------------------------------------------------- T19
L.append("T19 calendar spread from interleaved off-contract prints (vendor 1h files, loader flag off_contract)")


def spread_events(df, max_lag=3):
    off = (df["flags"].to_numpy() & ad.F_OFF_CONTRACT) != 0
    c = df["close"].to_numpy()
    on_idx = np.flatnonzero(~off)
    out = []
    for i in np.flatnonzero(off):
        k = np.searchsorted(on_idx, i)
        if k == 0 or k >= len(on_idx):
            continue
        b, a = on_idx[k - 1], on_idx[k]
        if i - b > max_lag or a - i > max_lag:
            continue
        ref = 0.5 * (c[b] + c[a])
        out.append((i, np.log(c[i] / ref), b))
    return out, off


ids_done = []
for rid in ["GC"] + [x for x in ad.datasets() if x != "GC"]:
    try:
        m = ad.meta(rid)
    except Exception:
        continue
    files = m.get("files", {})
    for tf in ("1h_vendor", "1h"):
        if tf not in files:
            continue
        try:
            df = ad.load(rid, tf, flags=True, allow_excluded=True)
        except Exception:
            continue
        if not ((df["flags"] & ad.F_OFF_CONTRACT) != 0).any():
            continue
        ev, off = spread_events(df)
        n_off = int(off.sum())
        if rid == "GC" and tf == "1h_vendor":
            d = np.array([e[1] for e in ev])
            if len(d) < 20:
                L.append(f"GC 1h_vendor: off-contract bars {n_off}, usable {len(d)} -> NOT EVALUABLE")
                continue
            maj = max((d > 0).mean(), (d < 0).mean())
            med = float(np.median(np.abs(d)) * 1e4)
            bs = np.array([np.median(np.abs(rng.choice(d, len(d)))) * 1e4 for _ in range(2000)])
            L.append(f"GC 1h_vendor: bars {len(df)}, off-contract {n_off}, usable events {len(d)}")
            L.append(f"  share positive d {np.mean(d > 0):.3f}; majority-sign share {maj:.3f}")
            L.append(f"P19.1 majority sign >= 0.80: {'PASS' if maj >= 0.80 else 'FAIL'}")
            L.append(f"  median |d| = {med:.1f} bp, bootstrap CI [{np.percentile(bs, 2.5):.1f}, {np.percentile(bs, 97.5):.1f}]")
            L.append(f"P19.2 median |d| in [30, 120] bp: {'PASS' if 30 <= med <= 120 else 'FAIL'}")
            L.append(f"  implied annual carry if the months are 2 months apart: {med * 6 / 100:.2f}%")
            a14 = atr(df[~off].reset_index(drop=True)).to_numpy()
            c_on = df[~off]["close"].to_numpy()
            pos_on = {j: k for k, j in enumerate(np.flatnonzero(~off))}
            r_atr = [abs(e[1]) / (a14[pos_on[e[2]]] / c_on[pos_on[e[2]]]) for e in ev
                     if e[2] in pos_on and np.isfinite(a14[pos_on[e[2]]])]
            L.append(f"  median |d| / (ATR14/close) of the followed series = {np.median(r_atr):.2f} ATR1h")
            t = pd.to_datetime(df["time"].to_numpy()[[e[0] for e in ev]], unit="ms", utc=True)
            s = pd.Series(d * 1e4, index=t)
            by = s.groupby(s.index.to_period("M")).agg(["count", "median"])
            L.append("  median d (bp) by month: " + "; ".join(f"{p}: {r['median']:+.0f} (n {int(r['count'])})"
                                                          for p, r in by.iterrows()))
            ids_done.append(rid)
        else:
            d = np.array([e[1] for e in ev])
            if len(d):
                L.append(f"  descriptive {rid} {tf}: off-contract {n_off}, usable {len(d)}, share positive "
                         f"{np.mean(d > 0):.2f}, median |d| {np.median(np.abs(d)) * 1e4:.1f} bp")

# ---------------------------------------------------------------- T20
L.append("\nT20 single-stock overnight gaps (GOOG daily) vs earnings months (Jan/Apr/Jul/Oct, [unverified] calendar)")


def gap_frame(rid, real_open_only=False):
    df = ad.load(rid, "1D", clean=True).reset_index(drop=True)
    df["ts"] = pd.to_datetime(df.time, unit="ms", utc=True).dt.tz_convert("America/New_York")
    a = atr(df).shift(1)
    pc = df.close.shift(1)
    df["g"] = np.abs(np.log(df.open / pc)) / (a / pc)
    df["gapshare"] = (np.maximum(df.high, pc) - np.minimum(df.low, pc) - (df.high - df.low)) / \
        (np.maximum(df.high, pc) - np.minimum(df.low, pc))
    if real_open_only:
        df = df[np.abs(df.open - pc) > 0.005]
    return df.dropna(subset=["g"])


EM = {1, 4, 7, 10}
for rid, roo in (("GOOG", False), ("SPX", True), ("IXIC", False)):
    g = gap_frame(rid, roo)
    if rid == "SPX":
        g = g[g.ts.dt.year >= 2000]
    thr = g.g.quantile(0.95)
    top = g[g.g >= thr]
    inm = top.ts.dt.month.isin(EM).to_numpy()
    sh = inm.mean()
    bs = np.array([rng.choice(inm, len(inm)).mean() for _ in range(B)])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    late = (top[inm].ts.dt.day >= 15).mean() if inm.any() else np.nan
    L.append(f"{rid}: days {len(g)} ({g.ts.min():%Y-%m-%d}..{g.ts.max():%Y-%m-%d}), top-5% threshold {thr:.2f} ATR, "
             f"n top {len(top)}; share in earnings months {sh:.3f} [{lo:.3f}, {hi:.3f}] (base 0.333); "
             f"share day>=15 within earnings months {late:.3f}; median gap share of TR on top days "
             f"{top.gapshare.median():.2f} vs all days {g.gapshare.median():.2f}")
    if rid == "GOOG":
        L.append(f"P20.1 share >= 0.60 and CI lo > 1/3: {'PASS' if (sh >= 0.60 and lo > 1 / 3) else 'FAIL'}")
        L.append(f"P20.2 share day >= 15 within earnings months >= 0.6: {'PASS' if late >= 0.6 else 'FAIL'}")
        t10 = g.sort_values("g", ascending=False).head(10)
        L.append("  largest 10 GOOG gaps (date, gap ATR, ln gap %): " + "; ".join(
            f"{r.ts:%Y-%m-%d} {r.g:.1f} {100 * np.log(r.open / g.close.shift(1).loc[r.Index]) if r.Index in g.index else float('nan'):+.1f}"
            for r in t10.itertuples()))

# ---------------------------------------------------------------- T21
L.append("\nT21 implied-volatility percentile of the 2026-01-20..2026-04-15 window (history = dates < 2026-01-01)")
w = ad.load_aux("VOL_INDICES")
w["date"] = pd.to_datetime(w["date"])
win = (w.date >= "2026-01-20") & (w.date <= "2026-04-15")
hist = w.date < "2026-01-01"
res21 = {}
for col in ("OVX", "GVZ", "VIX", "DVOL_4pm_ET"):
    h = w.loc[hist, col].dropna()
    x = w.loc[win, col].dropna()
    if not len(x) or not len(h):
        L.append(f"{col}: no data in window or history")
        continue
    med = float(x.median())
    pct = float((h < med).mean() * 100)
    res21[col] = (med, pct)
    L.append(f"{col}: history {h.index.size} days ({w.loc[h.index, 'date'].min():%Y}..{w.loc[h.index, 'date'].max():%Y}), "
             f"history median {h.median():.1f}, p80 {h.quantile(0.8):.1f}; window n {len(x)} median {med:.1f} -> "
             f"percentile {pct:.1f}")
L.append(f"P21.1 OVX window median > p80: {'PASS' if res21.get('OVX', (0, 0))[1] > 80 else 'FAIL'}")
L.append(f"P21.2 GVZ window median > p80: {'PASS' if res21.get('GVZ', (0, 0))[1] > 80 else 'FAIL'}")
L.append(f"P21.3 VIX window median < p80: {'PASS' if res21.get('VIX', (0, 100))[1] < 80 else 'FAIL'}")
yr = w.assign(y=w.date.dt.year).groupby("y")[["VIX", "OVX", "GVZ", "DVOL_4pm_ET"]].median()
L.append("Yearly medians (2007+):\n" + yr.loc[2007:].round(1).to_string())
real = {"OVX": ("CL", 86.14), "GVZ": ("GC", 44.18), "VIX": ("ES", 17.75), "DVOL_4pm_ET": ("BTC", 53.22)}
L.append("Realised (K4-T1b, 1h, window) / implied (window median): " + "; ".join(
    f"{real[k][0]} {real[k][1]:.1f}% / {k} {res21[k][0]:.1f} = {real[k][1] / res21[k][0]:.2f}" for k in res21))

# ---------------------------------------------------------------- T22
L.append("\nT22 Bitstamp BTC 1m: weekend share of USD volume by year (UTC days)")
btc = ad.load("BTC", "1m", clean=True, start="2014-01-01")
ts = pd.to_datetime(btc.time, unit="ms", utc=True)
usd = btc.volume * btc.close
f = pd.DataFrame({"y": ts.dt.year, "wd": ts.dt.weekday, "h": ts.dt.hour, "d": ts.dt.floor("D"), "usd": usd,
                  "nz": (btc.volume > 0).astype(int)})
rows = []
for y, g in f.groupby("y"):
    tot = g.usd.sum()
    wk = g.loc[g.wd >= 5, "usd"].sum() / tot
    nzs = g.loc[g.wd >= 5, "nz"].sum() / g.nz.sum()
    daily = g.groupby("d").agg(usd=("usd", "sum"), wd=("wd", "first"))
    ratio = daily.loc[daily.wd >= 5, "usd"].median() / daily.loc[daily.wd < 5, "usd"].median()
    us = g.loc[(g.h >= 13) & (g.h < 21), "usd"].sum() / tot
    rows.append((y, len(daily), wk, nzs, ratio, us))
t22 = pd.DataFrame(rows, columns=["year", "days", "wkend_usd_share", "wkend_active_min_share",
                                  "wkend_wkday_daily_ratio", "usd_share_13_21utc"]).set_index("year")
L.append(t22.round(3).to_string())
ok = (t22.loc[2018:2026, "wkend_usd_share"] < 2 / 7).all()
L.append(f"P22.1 weekend USD share < 0.286 in every year 2018-2026: {'PASS' if ok else 'FAIL'}")

write("t19_t22_addendum3.txt", "\n".join(L))
