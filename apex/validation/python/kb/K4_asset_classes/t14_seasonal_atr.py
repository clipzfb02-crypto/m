"""T14 Seasonal (clock-deseasonalised) ATR vs plain ATR14 on BTC 1h (24/7) and NQL 1h (PREREG2 T14).

Causality: the clock used in calendar year y is estimated from year y-1 (NQL 2023: in-sample, calibration only);
A* for bar t-1 uses bars <= t-1; the clock factor of bar t is known from its timestamp alone.
"""
import numpy as np
import pandas as pd

import k4lib as k


def clock_table(df, slot_col, years):
    """{year: Series slot->c} with c estimated on the previous calendar year (mean over slots = 1)."""
    out = {}
    for y in years:
        prev = df[df["year"] == y - 1]
        med = prev.groupby(slot_col)["ar"].median()
        out[y] = med / med.mean()
    return out


def clock_atr(df, slot_col, tab, n=14):
    c = np.array([tab[y].get(s, np.nan) if y in tab else np.nan for y, s in zip(df["year"], df[slot_col])])
    c = np.where(np.isfinite(c) & (c > 0), c, 1.0)
    trn = df["tr"].to_numpy() / c
    astar = k.rma(trn, n)
    thr = c * pd.Series(astar).shift(1).to_numpy()   # c of bar t times A* up to t-1
    return thr


def evaluate(df, norms, calib_mask, oos_mask, group_cols):
    res = {}
    y = df["y"].to_numpy()
    for name, n in norms.items():
        ratio = y / n
        ok = np.isfinite(ratio)
        kq = np.nanpercentile(ratio[calib_mask & ok], 90)
        exc = (y > kq * n).astype(float)
        exc[~ok] = np.nan
        sub = df.loc[oos_mask & ok].assign(exc=exc[oos_mask & ok])
        r = {"k": kq, "overall": sub["exc"].mean()}
        for g in group_cols:
            e = sub.groupby(g)["exc"].mean()
            r[g] = e
            r[g + "_spread"] = e.max() - e.min()
            r[g + "_score"] = (e - 0.10).abs().mean()
        res[name] = r
    return res


lines = ["T14 seasonal ATR: exceedance of k * normaliser (k = calibration-period 90th pct), OOS", ""]

# ---------------- BTC ----------------
b = k.load("BTC", "1h")
t = k.utc(b)
b = b.assign(year=t.dt.year, wd=t.dt.dayofweek, hr=t.dt.hour)
b["slot"] = b["wd"] * 24 + b["hr"]
b["ar"] = np.log(b["close"] / b["close"].shift(1)).abs()
b["tr"] = k.true_range(b)
b["y"] = (b["close"] - b["close"].shift(1)).abs()
b = b[b["year"] >= 2015].reset_index(drop=True)

# P14.1 weekend / weekday ratio by year
lines.append("P14.1 BTC median |1h log r| weekend / weekday by UTC year:")
ok1 = True
for yv, g in b[b["year"] >= 2016].groupby("year"):
    we = g.loc[g["wd"] >= 5, "ar"].median()
    wk = g.loc[g["wd"] < 5, "ar"].median()
    rr = we / wk
    if 2018 <= yv <= 2026 and not rr < 0.85:
        ok1 = False
    lines.append(f"  {yv}: {rr:.3f}")
lines.append(f"P14.1 ratio < 0.85 in every year 2018-2026: {'PASS' if ok1 else 'FAIL'}")

tab_wh = clock_table(b, "slot", range(2016, 2027))
tab_h = clock_table(b, "hr", range(2016, 2027))
a14 = k.atr(b).shift(1).to_numpy()
norms = {"N1_ATR14": a14, "N2_clock_wd_hour": clock_atr(b, "slot", tab_wh), "N3_clock_hour": clock_atr(b, "hr", tab_h)}
calib = ((b["year"] >= 2016) & (b["year"] <= 2019)).to_numpy()
oos = (b["year"] >= 2020).to_numpy()
res = evaluate(b, norms, calib, oos, ["wd", "hr"])
lines += ["", "BTC OOS 2020-01-01..2026-11-29 (calibration 2016-2019):"]
for nm, r in res.items():
    lines.append(f"  {nm:17s} k {r['k']:.3f} overall {r['overall']*100:5.2f}%  weekday spread {r['wd_spread']*100:5.2f} pp "
                 f"(score {r['wd_score']*100:.2f})  hour spread {r['hr_spread']*100:5.2f} pp (score {r['hr_score']*100:.2f})")
    lines.append("     by weekday (Mon..Sun) %: " + " ".join(f"{v*100:.1f}" for v in r["wd"].values))
n1, n2, n3 = res["N1_ATR14"], res["N2_clock_wd_hour"], res["N3_clock_hour"]
p2 = n1["wd_spread"] >= 0.04 and n2["wd_spread"] <= 0.5 * n1["wd_spread"]
p3 = n1["hr_spread"] >= 0.04 and min(n2["hr_spread"], n3["hr_spread"]) <= 0.5 * n1["hr_spread"]
lines += [f"P14.2 weekday spread N1 >= 4 pp and N2 <= 0.5 x N1: {'PASS' if p2 else 'FAIL'}",
          f"P14.3 hour spread N1 >= 4 pp and min(N2, N3) <= 0.5 x N1: {'PASS' if p3 else 'FAIL'}"]

# ---------------- NQL ----------------
q = k.load("NQL", "1h")
tq = k.ny(q)
q = q.assign(year=tq.dt.year, hr=tq.dt.hour)
q["ar"] = np.log(q["close"] / q["close"].shift(1)).abs()
q["tr"] = k.true_range(q)
q["y"] = (q["close"] - q["close"].shift(1)).abs()
q = q[q["year"] >= 2023].reset_index(drop=True)
tab_q = clock_table(q, "hr", [2024, 2025])
med23 = q[q["year"] == 2023].groupby("hr")["ar"].median()
tab_q[2023] = med23 / med23.mean()          # in-sample clock for the calibration year only
nq = {"N1_ATR14": k.atr(q).shift(1).to_numpy(), "N2_clock_hour": clock_atr(q, "hr", tab_q)}
calq = (q["year"] == 2023).to_numpy()
oosq = (q["year"] >= 2024).to_numpy()
rq = evaluate(q, nq, calq, oosq, ["hr"])
lines += ["", "NQL 1h OOS 2024-01-01..2025-12-11 (calibration 2023):"]
for nm, r in rq.items():
    lines.append(f"  {nm:14s} k {r['k']:.3f} overall {r['overall']*100:5.2f}%  hour spread {r['hr_spread']*100:5.2f} pp "
                 f"(score {r['hr_score']*100:.2f})")
    lines.append("     by NY hour %: " + " ".join(f"{h}:{v*100:.0f}" for h, v in r["hr"].items()))
m1, m2 = rq["N1_ATR14"], rq["N2_clock_hour"]
p4 = m1["hr_spread"] >= 0.10 and m2["hr_spread"] <= 0.5 * m1["hr_spread"] and 0.08 <= m2["overall"] <= 0.12
lines.append(f"P14.4 NQL hour spread N1 >= 10 pp, N2 <= 0.5 x N1, N2 overall in [8,12]%: {'PASS' if p4 else 'FAIL'}")
lines.append(f"  NQL clock 2024 (from 2023), peak/trough: {tab_q[2024].max():.2f} / {tab_q[2024].min():.2f}; "
             f"BTC 2025 weekday-hour clock peak/trough {tab_wh[2025].max():.2f} / {tab_wh[2025].min():.2f}")
k.write("t14_seasonal_atr.txt", "\n".join(lines))
