"""T6: tails (P6.1) and limit/halt fingerprints (descriptive)."""
import numpy as np
import pandas as pd
from scipy.stats import kurtosis
from k4lib import ad, atr, CLASSES, write, OUT

lines = ["T6 tails: excess kurtosis of 1h log returns (session gaps included / excluded), extreme moves in ATR units", ""]
rows = []
sets = [r for v in CLASSES.values() for r in v] + ["NQL", "BTC"]
ok = True
for r in sets:
    try:
        d = ad.load(r, "1h", clean=True, start="2016-01-01" if r == "BTC" else None)
    except Exception:
        continue
    if len(d) < 300:
        continue
    lr = np.log(d.close).diff()
    gap = d.time.diff() > 61 * 60_000
    a = atr(d).shift(1)
    z = (d.close.diff().abs() / a)
    k_all = float(kurtosis(lr.dropna(), fisher=True))
    k_ng = float(kurtosis(lr[~gap].dropna(), fisher=True))
    row = {"id": r, "n_1h": len(d), "exkurt_all": k_all, "exkurt_nogap": k_ng, "p_gt4ATR": float((z > 4).mean()),
           "max_move_ATR": float(z.max()), "when_max": str(pd.to_datetime(d.time[z.idxmax()], unit="ms"))[:16] if z.notna().any() else ""}
    if len(d) >= 1000:
        row["P6.1"] = "PASS" if k_all > 3 else "FAIL"
        ok &= k_all > 3
    rows.append(row)
T = pd.DataFrame(rows)
lines.append(T.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
lines.append(f"\nP6.1 excess kurtosis > 3 for every dataset with >= 1000 1h bars: {'PASS' if ok else 'FAIL'} "
             f"({(T['P6.1']=='PASS').sum()}/{T['P6.1'].notna().sum()})")

# 1m extremes in ATR(1m) units for the 2026 window
lines.append("\nLargest 1m move / ATR14(1m, prev) per root (2026 window):")
ext = []
for r in [x for v in CLASSES.values() for x in v]:
    try:
        d = ad.load(r, "1m", clean=True)
    except Exception:
        continue
    a = atr(d).shift(1)
    z = d.close.diff().abs() / a
    i = z.idxmax()
    ext.append((r, float(z.max()), str(pd.to_datetime(d.time[i], unit="ms", utc=True).tz_convert("America/New_York"))[:16], float((z > 10).mean() * 1e4)))
lines.append(", ".join(f"{r}:{m:.1f}@{w}" for r, m, w, _ in ext))
lines.append("bars per 10k with |1m move| > 10 ATR1m: " + ", ".join(f"{r}:{q:.2f}" for r, _, _, q in ext))

# NQL forensic: large overnight moves vs prior 16:00 NY close, and 2-10 minute data holes inside Globex hours
d = ad.load("NQL", "1m", clean=True)
t = pd.to_datetime(d.time, unit="ms", utc=True).dt.tz_convert("America/New_York")
d = d.assign(ny=t, tday=(t + pd.Timedelta(hours=6)).dt.date)
ref = d[(d.ny.dt.hour == 15) & (d.ny.dt.minute == 59)].groupby("tday").close.last()   # last 1m bar before 16:00
ref.index = pd.Index([pd.Timestamp(x) + pd.Timedelta(days=1) for x in ref.index])   # reference for next trading day
dmin = d.groupby("tday").low.min()
dmax = d.groupby("tday").high.max()
idx = pd.Index([pd.Timestamp(x) for x in dmin.index])
mv = pd.DataFrame({"low": dmin.to_numpy(), "high": dmax.to_numpy()}, index=idx).join(ref.rename("ref"), how="left")
mv["down_%"] = (mv.low / mv.ref - 1) * 100
mv["up_%"] = (mv.high / mv.ref - 1) * 100
big = mv[(mv["down_%"] <= -5) | (mv["up_%"] >= 5)]
lines.append("\nNQL trading days whose extreme moved >= 5% from the prior 15:59 NY close (approximate reference, NOT the official settlement):")
lines.append(big.round(2).to_string())
hole = d.time.diff() / 60_000.0
inhours = ~((d.ny.dt.hour == 18) & (d.ny.dt.minute == 0))     # exclude the daily reopen bar
h = pd.DataFrame({"tday": d.tday, "hole": hole, "ok": inhours})
h = h[h.ok & (h.hole >= 3) & (h.hole <= 11)]                  # 2-10 missing minutes
cnt = h.groupby("tday").size()
alld = pd.Series(0, index=sorted(d.tday.unique()))
alld.loc[cnt.index] = cnt
bigd = [x.date() for x in big.index]
lines.append(f"Data holes of 2-10 missing minutes (not at 18:00): mean per day {alld.mean():.3f} on all {len(alld)} days; "
             f"on the {len(bigd)} >=5% days: " + ", ".join(f"{x}:{int(alld.get(x, 0))}" for x in bigd))
# limit-lock style fingerprint: runs of >= 5 consecutive 1m bars with high == low and volume > 0 on big days
d["flat"] = (d.high == d.low) & (d.volume > 0)
runs = d.groupby((~d.flat).cumsum()).agg(n=("flat", "sum"), tday=("tday", "first"))
lines.append("Longest run of flat 1m bars with volume on each >=5% day: " + ", ".join(
    f"{x}:{int(runs[runs.tday == x].n.max()) if (runs.tday == x).any() else 0}" for x in bigd))

# ZC daily moves vs the initial daily limit 30 cents (search-summary source)
z = ad.load("ZC", "1D", clean=True)
z["dc"] = z.close.diff()
z["date"] = pd.to_datetime(z.time, unit="ms", utc=True).dt.tz_convert("America/Chicago").dt.date + pd.Timedelta(days=0)
lines.append(f"\nZC daily: n={len(z)}, max |close-to-close| = {z.dc.abs().max():.2f} cents on {z.loc[z.dc.abs().idxmax(),'date']}; "
             f"days with |dc| >= 25 cents: {int((z.dc.abs() >= 25).sum())}; max daily range {(z.high-z.low).max():.2f} cents")
lines.append("ZC 5 largest |dc| days: " + ", ".join(f"{r.date}:{r.dc:+.2f}" for r in z.reindex(z.dc.abs().sort_values(ascending=False).index[:5]).itertuples()))
write("t6_tails_limits.txt", "\n".join(lines))
