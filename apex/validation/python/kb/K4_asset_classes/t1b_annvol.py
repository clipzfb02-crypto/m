"""T1b (addendum, descriptive): annualised volatility from 1h bars (2026-01-20..04-15) where 1D files are too short.
Daily RV = sum of squared 1h log returns per CME trading day (18:00 NY start; gap returns included);
ann vol = sqrt(252 * mean daily RV) (365 for BTC, UTC days). Also median price and tick in bp."""
import numpy as np, pandas as pd
from k4lib import ad, class_of, write
rows = []
ids = [k for k, v in ad.catalog()["datasets"].items() if v.get("asset_class") in ("futures", "crypto") and "1h" in v.get("files", {})
       and k not in ("NQL", "MNQ_SK", "MES_SK", "MGC_SK", "SIL_SK")] + ["BTC"]
for sid in ids:
    d = ad.load(sid, "1h", clean=True, start="2026-01-20", end="2026-04-15 23:59")
    if len(d) < 200: continue
    t = pd.to_datetime(d.time, unit="ms", utc=True)
    day = t.dt.date if sid == "BTC" else (t.dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.date
    r2 = np.log(d.close).diff() ** 2
    rv = r2.groupby(day).sum()
    ann = 365 if sid == "BTC" else 252
    tick = float(ad.meta(sid).get("tick") or 1.0)
    rows.append({"id": sid, "class": "crypto_spot" if sid == "BTC" else class_of(sid), "price_med": float(d.close.median()),
                 "tick_bp": tick / float(d.close.median()) * 1e4, "ann_vol_%": float(np.sqrt(ann * rv.iloc[1:].mean()) * 100), "days": len(rv)})
T = pd.DataFrame(rows).sort_values(["class", "id"])
write("t1b_annvol.txt", "T1b annualised volatility from 1h bars, 2026-01-20..2026-04-15\n" + T.to_string(index=False, float_format=lambda x: f"{x:.4g}"))
