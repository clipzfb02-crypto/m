"""T1: scale atlas. Median ATR14 in ticks (G), in bp of price, tick in bp, USD per contract, annualised vol;
square-root-of-time scaling slope 5m..4h (PREREG T1, P1.1-P1.3)."""
import json
import numpy as np
import pandas as pd
from k4lib import ad, atr, class_of, write, OUT

TFS = ["1m", "5m", "15m", "1h", "4h", "1D"]
MIN = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "4h": 240, "1D": 1440}
W0, W1 = "2026-01-20", "2026-04-15 23:59"

rows = []
ids = [k for k, v in ad.catalog()["datasets"].items() if v.get("asset_class") in ("futures", "crypto") and "1m" in v.get("files", {})]
ids = [i for i in ids if i not in ("NQL", "MNQ_SK", "MES_SK", "MGC_SK", "SIL_SK")]
ids += ["BTC"]
for sid in ids:
    m = ad.meta(sid)
    tick = float(m["tick"]) if m.get("tick") else 1.0
    pv = float(m.get("point_value") or 1.0)
    rec = {"id": sid, "class": "crypto_spot" if sid == "BTC" else class_of(sid), "tick": tick, "pv": pv}
    for tf in TFS:
        if tf not in m.get("files", {}):
            continue
        try:
            d = ad.load(sid, tf, clean=True, start=W0, end=W1)
        except Exception as e:  # noqa
            continue
        if len(d) < 60:
            continue
        a = atr(d).to_numpy()
        c = d["close"].to_numpy()
        ok = ~np.isnan(a)
        rec[f"G_{tf}"] = float(np.median(a[ok] / tick))
        rec[f"bp_{tf}"] = float(np.median(a[ok] / c[ok]) * 1e4)
        rec[f"usd_{tf}"] = float(np.median(a[ok]) * pv)
        rec[f"n_{tf}"] = int(ok.sum())
        if tf == "1D":
            lr = np.diff(np.log(c))
            ann = 365 if sid == "BTC" else 252
            rec["ann_vol_%"] = float(np.std(lr, ddof=1) * np.sqrt(ann) * 100)
            rec["price_med"] = float(np.median(c))
            rec["tick_bp"] = float(tick / np.median(c) * 1e4)
    # P1.3 slope 5m..4h
    xs = [MIN[t] for t in ["5m", "15m", "1h", "4h"] if f"G_{t}" in rec]
    ys = [rec[f"G_{t}"] for t in ["5m", "15m", "1h", "4h"] if f"G_{t}" in rec]
    if len(xs) == 4:
        rec["slope_5m_4h"] = float(np.polyfit(np.log(xs), np.log(ys), 1)[0])
    if "G_1m" in rec and "G_5m" in rec:
        rec["slope_1m_5m"] = float(np.log(rec["G_5m"] / rec["G_1m"]) / np.log(5))
    rows.append(rec)
    print(sid, {k: round(v, 2) if isinstance(v, float) else v for k, v in rec.items() if k.startswith(("G_", "slope", "ann"))})

df = pd.DataFrame(rows)
df.to_csv(f"{OUT}/t1_scale_atlas.csv", index=False)

# long-history rows: NQL by year (1h), BTC by year (1h), EURUSD spot files, SPX/GOOG daily
long_rows = []
for sid, tf, tick in [("NQL", "1h", 0.25), ("BTC", "1h", 1.0)]:
    d = ad.load(sid, tf, clean=True)
    d["y"] = pd.to_datetime(d.time, unit="ms", utc=True).dt.year
    d["atr"] = atr(d)
    for y, g in d.groupby("y"):
        if sid == "BTC" and y < 2016:
            continue
        g = g.dropna(subset=["atr"])
        long_rows.append({"id": sid, "tf": tf, "year": int(y), "price_med": float(g.close.median()),
                          "atr_pts_med": float(g.atr.median()), "G_med": float((g.atr / tick).median()),
                          "atr_bp_med": float((g.atr / g.close).median() * 1e4), "n": len(g)})
for sid, tfl in [("EURUSD_1H", ["1h", "4h", "1D"]), ("EURUSD_15M", ["15m", "1h", "4h", "1D"])]:
    for tf in tfl:
        d = ad.load(sid, tf, clean=True)
        a = atr(d)
        long_rows.append({"id": sid, "tf": tf, "year": int(pd.to_datetime(d.time.iloc[len(d)//2], unit="ms").year),
                          "price_med": float(d.close.median()), "atr_pts_med": float(a.median()),
                          "G_med": float((a / 1e-5).median()), "G_pips": float((a / 1e-4).median()),
                          "atr_bp_med": float((a / d.close).median() * 1e4), "n": int(a.notna().sum())})
for sid in ["SPX", "GOOG", "EURUSD_D", "BTCUSD_CB_D"]:
    d = ad.load(sid, "1D", clean=True)
    a = atr(d)
    lr = np.diff(np.log(d.close.to_numpy()))
    ann = 365 if "BTC" in sid else (260 if "EUR" in sid else 252)
    long_rows.append({"id": sid, "tf": "1D", "year": -1, "price_med": float(d.close.median()),
                      "atr_pts_med": float(a.median()), "atr_bp_med": float((a / d.close).median() * 1e4),
                      "ann_vol_%": float(np.std(lr, ddof=1) * np.sqrt(ann) * 100), "n": int(a.notna().sum())})
ld = pd.DataFrame(long_rows)
ld.to_csv(f"{OUT}/t1_long.csv", index=False)

# predictions
fut = df[(df["class"] != "crypto_spot") & df["G_1h"].notna()]
par = fut[fut.id.isin([r for r in fut.id if class_of(r) != "micro/mini"])]
g = par["G_1h"]
b = par["bp_1h"]
sl = par["slope_5m_4h"].dropna()
out = []
out.append(f"T1 window {W0}..{W1}; futures parents with 1h: n={len(par)}")
out.append(f"P1.1 median G_1h max/min = {g.max():.1f}/{g.min():.2f} = {g.max()/g.min():.1f}  (pass if >= 10): "
           f"{'PASS' if g.max()/g.min() >= 10 else 'FAIL'}  max={par.loc[g.idxmax(),'id']} min={par.loc[g.idxmin(),'id']}")
out.append(f"P1.2 median ATR_1h bp max/min = {b.max():.1f}/{b.min():.2f} = {b.max()/b.min():.1f}  (pass if >= 5): "
           f"{'PASS' if b.max()/b.min() >= 5 else 'FAIL'}  max={par.loc[b.idxmax(),'id']} min={par.loc[b.idxmin(),'id']}")
share = float(((sl >= 0.40) & (sl <= 0.60)).mean())
out.append(f"P1.3 slope 5m..4h in [0.40,0.60]: {((sl>=0.4)&(sl<=0.6)).sum()}/{len(sl)} = {share:.0%} (pass if >= 80%): "
           f"{'PASS' if share >= 0.8 else 'FAIL'}; slope median {sl.median():.3f}, IQR {sl.quantile(.25):.3f}-{sl.quantile(.75):.3f}, "
           f"min {sl.min():.3f} ({par.loc[sl.idxmin(),'id']}), max {sl.max():.3f} ({par.loc[sl.idxmax(),'id']})")
s15 = par["slope_1m_5m"].dropna()
out.append(f"Descriptive: slope 1m->5m median {s15.median():.3f} (IQR {s15.quantile(.25):.3f}-{s15.quantile(.75):.3f}); "
           f"BTC slope 5m..4h {df.loc[df.id=='BTC','slope_5m_4h'].values}")
pd.set_option("display.width", 250)
cols = ["id", "class", "tick", "pv", "price_med", "tick_bp", "G_1m", "G_5m", "G_15m", "G_1h", "G_4h", "G_1D",
        "bp_5m", "bp_1h", "bp_1D", "usd_1h", "ann_vol_%", "slope_5m_4h"]
out.append(df[[c for c in cols if c in df]].sort_values(["class", "id"]).to_string(index=False, float_format=lambda x: f"{x:.3g}"))
out.append("\nLong-history rows:")
out.append(ld.to_string(index=False, float_format=lambda x: f"{x:.4g}"))
write("t1_scale_atlas.txt", "\n".join(out))
