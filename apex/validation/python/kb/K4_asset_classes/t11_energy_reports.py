"""T11 Scheduled energy reports: is the 10:30 NY 5m bar larger on the report weekday? (PREREG2 T11)

Causal by construction: each statistic uses only the bar itself (|log return| or range/ATR(prev)).
"""
import numpy as np
import pandas as pd

import k4lib as k

RNG = np.random.default_rng(7)
NB = 10_000


def five_min(sym):
    d = k.load(sym, "5m")
    t = k.ny(d)
    d = d.assign(t=t, wd=t.dt.dayofweek, hm=t.dt.strftime("%H:%M"), date=t.dt.date)
    d["r"] = np.log(d["close"] / d["close"].shift(1))
    return d


def ratio_ci(a, b):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    a = a[np.isfinite(a)]
    b = b[np.isfinite(b)]
    r = np.median(a) / np.median(b)
    ra = RNG.choice(a, (NB, len(a)), replace=True)
    rb = RNG.choice(b, (NB, len(b)), replace=True)
    rs = np.median(ra, axis=1) / np.median(rb, axis=1)
    lo, hi = np.percentile(rs, [2.5, 97.5])
    return r, lo, hi, len(a), len(b)


def slot_test(d, hm, report_wd):
    x = d[(d["hm"] == hm) & (d["wd"] <= 4)].copy()
    x["ar"] = x["r"].abs()
    rep = x.loc[x["wd"] == report_wd, "ar"]
    oth = x.loc[x["wd"] != report_wd, "ar"]
    return ratio_ci(rep, oth)


lines = ["T11 scheduled energy reports: |log r| of the 5m bar opening at the slot, report weekday vs other weekdays",
         "R = median(report)/median(other); 95% bootstrap CI (days resampled within group)", ""]
res = {}
for sym, wd, name in [("CL", 2, "Wed"), ("HO", 2, "Wed"), ("RB", 2, "Wed"), ("NG", 3, "Thu")]:
    d = five_min(sym)
    r, lo, hi, na_, nb_ = slot_test(d, "10:30", wd)
    res[sym] = (r, lo, hi)
    lines.append(f"{sym:3s} 10:30 {name}: R = {r:.2f} [{lo:.2f}, {hi:.2f}]  n_report {na_}, n_other {nb_}")

p1 = res["CL"][0] >= 1.5 and res["CL"][1] > 1
p2 = res["NG"][0] >= 1.5 and res["NG"][1] > 1
p3 = res["HO"][0] > 1 and res["HO"][1] > 1 and res["RB"][0] > 1 and res["RB"][1] > 1
lines += ["", f"P11.1 CL R>=1.5 and CI lo>1: {'PASS' if p1 else 'FAIL'}",
          f"P11.2 NG R>=1.5 and CI lo>1: {'PASS' if p2 else 'FAIL'}",
          f"P11.3 HO and RB R>1 with CI lo>1: {'PASS' if p3 else 'FAIL'}"]

# P11.4 CL vendor 1h, 10:00 NY bar range / ATR14(prev)
h = k.load("CL", "1h")
t = k.ny(h)
a = k.atr(h).shift(1)
h = h.assign(t=t, wd=t.dt.dayofweek, hm=t.dt.strftime("%H:%M"), rng_atr=(h["high"] - h["low"]) / a)
x = h[(h["hm"] == "10:00") & (h["wd"] <= 4)]
r, lo, hi, na_, nb_ = ratio_ci(x.loc[x["wd"] == 2, "rng_atr"], x.loc[x["wd"] != 2, "rng_atr"])
p4 = r >= 1.2 and lo > 1
lines += [f"P11.4 CL 1h 10:00 NY bar range/ATR14(prev), Wed vs other: ratio {r:.2f} [{lo:.2f}, {hi:.2f}] "
          f"n {na_}/{nb_} ({t.iloc[0].date()}..{t.iloc[-1].date()}): {'PASS' if p4 else 'FAIL'}", ""]

# Descriptive
lines.append("Descriptive (no predictions):")
d = five_min("CL")
for wd, nm in [(0, "Mon"), (1, "Tue"), (3, "Thu"), (4, "Fri")]:
    r, lo, hi, na_, nb_ = slot_test(d, "10:30", wd)
    lines.append(f"  CL placebo 10:30 {nm} as report day: R = {r:.2f} [{lo:.2f}, {hi:.2f}] (n {na_})")
lines.append("  10:30 Wednesday R and 10:30 Thursday R on energy/metals roots:")
for sym in ["CL", "HO", "RB", "NG", "GC", "SI", "HG", "PL", "QM", "MCL"]:
    try:
        d = five_min(sym)
    except Exception as e:  # noqa: BLE001
        lines.append(f"    {sym}: n/a ({e})")
        continue
    rw = slot_test(d, "10:30", 2)
    rt = slot_test(d, "10:30", 3)
    x = d[(d["wd"] <= 4)].copy()
    x["ar"] = x["r"].abs()
    r830 = np.median(x.loc[x["hm"] == "08:30", "ar"]) / np.median(x.loc[x["hm"] == "10:30", "ar"])
    lines.append(f"    {sym:3s} Wed R {rw[0]:.2f} [{rw[1]:.2f},{rw[2]:.2f}] | Thu R {rt[0]:.2f} [{rt[1]:.2f},{rt[2]:.2f}]"
                 f" | 08:30 bar / 10:30 bar (all weekdays) {r830:.2f}")

# Size in ATR units on report days (CL, NG): median |r| of the slot / median |r| of all 5m bars 08:00-15:00
for sym, wd in [("CL", 2), ("NG", 3)]:
    d = five_min(sym)
    x = d[(d["wd"] <= 4)].copy()
    x["ar"] = x["r"].abs()
    base = np.nanmedian(x.loc[(x["hm"] >= "08:00") & (x["hm"] < "15:00"), "ar"])
    rep = x.loc[(x["hm"] == "10:30") & (x["wd"] == wd), "ar"]
    lines.append(f"  {sym} report-slot median |r| = {np.nanmedian(rep) / base:.2f} x the median 08:00-15:00 5m bar; "
                 f"p90 {np.nanpercentile(rep, 90) / base:.2f} x")

k.write("t11_energy_reports.txt", "\n".join(lines))
