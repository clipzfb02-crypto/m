"""T7: volume quality by class (PREREG T7, P7.1) + exploratory spot-FX activity count and BTC Bitstamp by year."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from k4lib import ad, CLASSES, write, OUT


def deseason_corr(d, tz="America/New_York"):
    t = pd.to_datetime(d.time, unit="ms", utc=True).dt.tz_convert(tz)
    slot = t.dt.hour * 2 + t.dt.minute // 30
    rng = (d.high - d.low)
    ok = (d.volume > 0) & (rng > 0)
    f = pd.DataFrame({"lv": np.log(d.volume[ok]), "lr": np.log(rng[ok]), "slot": slot[ok]})
    f["lv"] -= f.groupby("slot").lv.transform("mean")
    f["lr"] -= f.groupby("slot").lr.transform("mean")
    return float(spearmanr(f.lv, f.lr).statistic), int(len(f)), float(1 - ok.mean())


rows = []
for cls, roots in CLASSES.items():
    for r in roots:
        try:
            d = ad.load(r, "5m", clean=True)
            m1 = ad.load(r, "1m", clean=True)
        except Exception:
            continue
        rho, n, excl = deseason_corr(d)
        rows.append({"root": r, "class": cls, "median_5m_vol": float(d.volume.median()), "rho_vol_range_deseason": rho,
                     "n": n, "share_5m_bars_zero_vol_or_range": excl, "share_1m_zero_vol": float((m1.volume == 0).mean()),
                     "share_1m_flat_HL": float((m1.high == m1.low).mean())})
T = pd.DataFrame(rows)
lines = ["T7 volume quality: Spearman corr of deseasonalised log(volume) and log(high-low) on 5m bars", ""]
lines.append(T.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
liq = T[T.median_5m_vol >= 50]
share = float((liq.rho_vol_range_deseason >= 0.5).mean())
lines.append(f"\nP7.1 rho >= 0.5 for {int((liq.rho_vol_range_deseason>=0.5).sum())}/{len(liq)} = {share:.0%} roots with median 5m volume >= 50 "
             f"(need >= 80%): {'PASS' if share >= 0.8 else 'FAIL'}; rho median {liq.rho_vol_range_deseason.median():.3f}")
lines.append("Class medians of rho: " + ", ".join(f"{k}:{v:.2f}" for k, v in T.groupby('class').rho_vol_range_deseason.median().items()))

# exploratory: spot EURUSD activity count (15m file) vs 6E futures volume (different period)
for sid, tf in [("EURUSD_15M", "15m"), ("EURUSD_1H", "1h")]:
    d = ad.load(sid, tf, clean=True)
    rho, n, excl = deseason_corr(d)
    lines.append(f"\n{sid} ({tf}) spot 'volume' (activity count): rho {rho:.3f}, n {n}, volume integer share "
                 f"{float((d.volume == d.volume.round()).mean()):.3f}, median {d.volume.median():.0f}")
d6 = ad.load("6E", "15m", clean=True)
rho6, n6, _ = deseason_corr(d6)
lines.append(f"6E futures 15m (2026 window): rho {rho6:.3f}, n {n6}")

# BTC Bitstamp by year: zero-volume 1m share, daily volume, deseasonalised rho on 5m
b1 = ad.load("BTC", "1m", clean=True, start="2014-01-01")
b1["y"] = pd.to_datetime(b1.time, unit="ms", utc=True).dt.year
z = b1.groupby("y").apply(lambda g: pd.Series({"share_1m_zero_vol": (g.volume == 0).mean(),
                                                "median_daily_vol_BTC": g.volume.sum() / (len(g) / 1440.0) if len(g) else np.nan}),
                          include_groups=False)
b5 = ad.load("BTC", "5m", clean=True, start="2014-01-01")
b5["y"] = pd.to_datetime(b5.time, unit="ms", utc=True).dt.year
rr = {y: deseason_corr(g.drop(columns="y"), tz="UTC")[0] for y, g in b5.groupby("y")}
z["rho_vol_range_5m"] = pd.Series(rr)
bd = ad.load("BTC", "1D", clean=True, start="2014-01-01")
bd["y"] = pd.to_datetime(bd.time, unit="ms", utc=True).dt.year
z["median_daily_vol_BTC"] = bd.groupby("y").volume.median()
z["median_daily_vol_USDm"] = bd.assign(u=bd.volume * bd.close / 1e6).groupby("y").u.median()
lines.append("\nBTC Bitstamp by year (single venue): share of 1m bars with zero volume, median daily volume (BTC, USD m), rho on 5m")
lines.append(z.round(3).to_string())
# loader flags: zero-volume filled candles (F_ZERO_VOL) and documented outages
try:
    out = ad.bitstamp_outages()
    lines.append(f"\nBitstamp outages listed by the loader: {len(out)}; longest: " +
                 ", ".join(str(x) for x in out.sort_values(out.columns[-1], ascending=False).head(3).to_dict('records')))
except Exception as e:
    lines.append(f"bitstamp_outages unavailable: {e}")
write("t7_volume_quality.txt", "\n".join(lines))
