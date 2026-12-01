"""E11 C5 (revised): reference-symbol misalignment measured only over the two series' common coverage window, with
missing chart bars classified by how stale the carried-forward reference value is:
  thin   = reference's last bar 1-4 bars old (no trade in that bar; Pine carries the last value, gaps_off)
  short  = 5-59 bars old
  closed = >= 60 bars old (reference market closed, daily halt, weekend, holiday, or a data hole)
Data holes = reference gaps longer than 1 day while the chart trades (listed separately)."""
import json

import numpy as np
import pandas as pd

import e11lib as E
from e11_inter import get, W26, WNB


def run():
    res = []
    hol = [pd.Timestamp(d) for d in E.AD.US_HOLIDAYS]
    for chart, ref, tf, win in (("NQ", "ES", "1m", W26), ("ES", "NQ", "1m", W26), ("ES", "YM", "1m", W26),
                                ("ES", "RTY", "1m", W26), ("ES", "GC", "1m", W26), ("ES", "CL", "1m", W26),
                                ("GC", "CL", "1m", W26), ("ES", "6E", "1m", W26), ("NQ", "ES", "5m", W26),
                                ("ES", "GC", "5m", W26), ("ES", "NQ", "1h", ("2025-03-21", "2026-04-16")),
                                ("ES", "CL", "1h", ("2025-06-02", "2026-04-16")), ("ES", "SI", "1h", ("2025-03-21", "2026-04-16")),
                                ("NQL", "BTC", "1m", ("2024-01-01", "2024-12-31")), ("BTC", "NQL", "1m", ("2024-01-01", "2024-12-31")),
                                ("NQL", "BTC", "5m", WNB), ("BTC", "NQL", "5m", WNB),
                                ("NQL", "BTC", "1h", WNB), ("BTC", "NQL", "1h", WNB)):
        dc = get(chart, tf, win); dr = get(ref, tf, win)
        lo = max(dc.time.iloc[0], dr.time.iloc[0]); hi = min(dc.time.iloc[-1], dr.time.iloc[-1])
        dc = dc[(dc.time >= lo) & (dc.time <= hi)]; dr = dr[(dr.time >= lo) & (dr.time <= hi)]
        tc = dc.time.to_numpy(); tr = dr.time.to_numpy()
        tfms = E.AD.TF_MIN[tf] * 60_000
        pos = np.searchsorted(tr, tc, side="right") - 1
        age = np.where(pos >= 0, (tc - tr[np.maximum(pos, 0)]) // tfms, 10**9)
        miss = age >= 1
        ts = pd.to_datetime(tc, unit="ms", utc=True)
        wd = ts.weekday.to_numpy()
        ny = ts.tz_convert("America/New_York").normalize().tz_localize(None)
        is_hol = np.asarray(ny.isin(hol))
        gaps = np.diff(tr)
        holes = [(str(pd.to_datetime(tr[i], unit="ms")), round(float(gaps[i] / 86_400_000), 2))
                 for i in np.flatnonzero(gaps > 86_400_000)
                 if ((tc > tr[i]) & (tc < tr[i + 1])).sum() > 0 and pd.to_datetime(tr[i], unit="ms").weekday() != 4]
        r = dict(chart=chart, ref=ref, tf=tf, window=[str(pd.to_datetime(lo, unit="ms")), str(pd.to_datetime(hi, unit="ms"))],
                 n_chart=len(tc), share_missing=float(miss.mean()),
                 thin_1_4=float(((age >= 1) & (age < 5)).mean()), short_5_59=float(((age >= 5) & (age < 60)).mean()),
                 closed_ge60=float((age >= 60).mean()), max_age_bars=int(age[age < 10**9].max()),
                 weekend_bar_share=float((wd >= 5).mean()),
                 missing_weekend=float(miss[wd >= 5].mean()) if (wd >= 5).any() else None,
                 missing_weekday=float(miss[wd < 5].mean()),
                 holiday_bars=int(is_hol.sum()), missing_holiday=float(miss[is_hol].mean()) if is_hol.any() else None,
                 ref_bars_without_chart=float((~np.isin(tr, tc)).mean()), data_holes_gt1d_not_weekend=holes[:10])
        res.append(r)
        print(chart, ref, tf, f"miss {100 * r['share_missing']:.2f}% thin {100 * r['thin_1_4']:.2f} short {100 * r['short_5_59']:.2f} "
              f"closed {100 * r['closed_ge60']:.2f} max {r['max_age_bars']} wkend {r['missing_weekend']} wkday {100 * r['missing_weekday']:.2f} "
              f"hol {r['missing_holiday']} ({r['holiday_bars']}) refw/o {100 * r['ref_bars_without_chart']:.2f} holes {holes[:4]}", flush=True)
    json.dump(res, open(f"{E.OUT}/c5.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    run()
