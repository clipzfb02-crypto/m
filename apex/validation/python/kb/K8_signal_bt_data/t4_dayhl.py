"""K8 T4: day definition and prior-day levels (PREREG.md section T4; spec 27 "session conventions", spec 14).

At the 09:30 ET bar of each CME Globex trading day d (NQL 1m, 2022-12-26 .. 2025-12-11), the prior-day high/low
under five day definitions is compared with the Globex reference (G-day d-1):
  G  CME Globex trading day [18:00 ET previous calendar day, 17:00 ET), labelled by its end date (reference)
  U  UTC calendar day          N  New York calendar day          R  RTH [09:30, 16:00) ET
  D4 calendar day in fixed UTC+4 (a chart/user time zone such as Asia/Dubai)
  C  Chicago calendar day (EXPLORATORY, added after the pre-registration: the default time zone of Pine's
     dayofmonth(time) on a CME symbol)
PDH_X = high of the most recent COMPLETED X-day (end <= the 09:30 bar's open time) that contains data.
Days whose reference day d-1 has < 600 one-minute bars are skipped as partial.

Run:  nice -n 10 $APEXVENV/bin/python -I t4_dayhl.py
Writes out/t4_dayhl.csv and out/t4_dayhl.json.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import k8lib as K  # noqa: E402
import apexdata as ad  # noqa: E402

OUT = os.path.join(HERE, "out")
NY = "America/New_York"


def day_table(df, label, end):
    g = pd.DataFrame({"label": label, "high": df.high.values, "low": df.low.values,
                      "open": df.open.values, "close": df.close.values})
    agg = g.groupby("label", sort=True).agg(high=("high", "max"), low=("low", "min"), open=("open", "first"),
                                            close=("close", "last"), n=("high", "size"))
    agg["end"] = end(agg.index)
    return agg.sort_values("end")


def main():
    os.makedirs(OUT, exist_ok=True)
    df = ad.load("NQL", "1m", start="2022-12-26", end="2025-12-11 23:59")
    t_utc = pd.to_datetime(df.time.values, unit="ms", utc=True)
    t_ny = t_utc.tz_convert(NY)
    t_ch = t_utc.tz_convert("America/Chicago")
    print("bars", len(df), t_utc[0], t_utc[-1], flush=True)

    def ny_ts(dates, hh, mm):          # tz-aware NY timestamps at hh:mm on the given dates (DST-correct)
        return pd.DatetimeIndex([pd.Timestamp(d).tz_localize(None).replace(hour=hh, minute=mm) for d in dates]
                                ).tz_localize(NY).tz_convert("UTC")

    lab_G = (t_ny + pd.Timedelta(hours=6)).normalize().tz_localize(None)
    G = day_table(df, lab_G.values, lambda idx: ny_ts(idx, 17, 0))
    lab_U = t_utc.normalize().tz_localize(None)
    U = day_table(df, lab_U.values, lambda idx: pd.DatetimeIndex(idx).tz_localize("UTC") + pd.Timedelta(days=1))
    lab_N = t_ny.normalize().tz_localize(None)
    N = day_table(df, lab_N.values, lambda idx: pd.DatetimeIndex(
        [pd.Timestamp(d).tz_localize(NY) + pd.DateOffset(days=1) for d in idx]).tz_convert("UTC"))
    hm = t_ny.hour * 60 + t_ny.minute
    rth = (hm >= 570) & (hm < 960)
    R = day_table(df[rth], lab_N.values[rth], lambda idx: ny_ts(idx, 16, 0))
    lab_D4 = (t_utc + pd.Timedelta(hours=4)).normalize().tz_localize(None)
    D4 = day_table(df, lab_D4.values, lambda idx: pd.DatetimeIndex(idx).tz_localize("UTC") + pd.Timedelta(days=1)
                   - pd.Timedelta(hours=4))
    lab_C = t_ch.normalize().tz_localize(None)
    C = day_table(df, lab_C.values, lambda idx: pd.DatetimeIndex(
        [pd.Timestamp(d).tz_localize("America/Chicago") + pd.DateOffset(days=1) for d in idx]).tz_convert("UTC"))

    # ATR14 (Wilder) of G-day bars; value at row i uses days <= i
    atrG = K.atr_wilder(G.high.values, G.low.values, G.close.values, 14)
    G["atr"] = atrG
    # evaluation bars: the 09:30 ET bar of each G-day
    is930 = hm == 570
    ev = pd.DataFrame({"t": t_utc[is930], "G": lab_G.values[is930]})
    gl = list(G.index)
    gpos = {d: i for i, d in enumerate(gl)}
    rows = []
    tables = {"U": U, "N": N, "R": R, "D4": D4, "C": C}
    ends = {k: v["end"].values for k, v in tables.items()}
    for t, gd in zip(ev.t, ev.G):
        i = gpos.get(gd)
        if i is None or i == 0:
            continue
        prev = G.iloc[i - 1]
        if prev.n < 600:
            continue
        atr = G.atr.values[i - 1]
        if not np.isfinite(atr):
            continue
        r = dict(G=pd.Timestamp(gd).date().isoformat(), dow=pd.Timestamp(gd).dayofweek, atr=atr,
                 PDH_G=prev.high, PDL_G=prev.low)
        for k, tb in tables.items():
            j = int(np.searchsorted(ends[k], np.datetime64(t.tz_convert("UTC").tz_localize(None)), side="right")) - 1
            if j < 0:
                r[f"PDH_{k}"] = np.nan; r[f"PDL_{k}"] = np.nan; continue
            r[f"PDH_{k}"] = tb.high.values[j]; r[f"PDL_{k}"] = tb.low.values[j]
            r[f"n_{k}"] = int(tb.n.values[j])
        rows.append(r)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(OUT, "t4_dayhl.csv"), index=False)
    summ = {}
    for k in tables:
        s = {}
        for side in ("PDH", "PDL"):
            d = (out[f"{side}_{k}"] - out[f"{side}_G"]).abs()
            ok = np.isfinite(d)
            dd = d[ok].values; atr = out.atr[ok].values
            neq = dd > 1e-9
            big = dd / atr > 0.25
            s[side] = dict(n=int(ok.sum()), share_diff=K.day_block_share_ci(neq), share_gt_025atr=K.day_block_share_ci(big),
                           median_abs_atr=float(np.median(dd / atr)), p90_abs_atr=float(np.percentile(dd / atr, 90)),
                           median_abs_atr_when_diff=float(np.median((dd / atr)[neq])) if neq.any() else 0.0)
        # Monday vs other days (descriptive)
        mon = out.dow == 0
        dH = (out[f"PDH_{k}"] - out.PDH_G).abs() > 1e-9
        s["PDH_share_diff_monday"] = float(dH[mon].mean()); s["PDH_share_diff_tue_fri"] = float(dH[~mon].mean())
        s["median_bars_in_X_day"] = float(out[f"n_{k}"].median())
        summ[k] = s
    pred = {"R": 0.25, "U": 0.20, "D4": 0.50, "N": 0.10}
    checks = {f"PDH_{k}_ge_{v}": bool(summ[k]["PDH"]["share_diff"][0] >= v) for k, v in pred.items()}
    res = dict(n_days=len(out), summary=summ, checks=checks, all_pass=bool(all(checks.values())))
    with open(os.path.join(OUT, "t4_dayhl.json"), "w") as f:
        json.dump(res, f, indent=1, default=float)
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
