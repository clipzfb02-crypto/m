"""POST-HOC checks (NOT pre-registered; written after T1-T3/T5 outcomes were seen). Labelled post hoc in MACROECONOMICS.md.
Run: python -I t6_posthoc.py > out/t6_posthoc.txt

P1  NFP slow excess decay: is it a Friday effect? NFP vs Friday-only control days (no listed event).
P2  FOMC: share of the 3-hour excess variance in the press-conference window [14:30, 15:30) vs [14:00, 14:30).
P3  Abnormal-move detector at k = 6 (the only k meeting the usability rule): stability by year 2023 / 2024 / 2025.
P4  Pooled 08:30 (CPI+NFP) window variance multipliers VR(k) and the 5m/15m/30m bar multipliers, for the event-aware
    variance table (Module 22 / forecast cone).
"""
import numpy as np
import pandas as pd

from k5lib import S1, fmt, load_1m, mod_of
from k5_events import load_events
from t2_events import mats, day_sets, win_sum, ratio_boot

EV = load_events()


def main():
    d = load_1m(S1[0], S1[1], S1[2])
    G, R = mats(d)
    dates = list(G.index)
    R2 = R.to_numpy(float) ** 2
    Gm = G.to_numpy(float)
    t830, t1400 = mod_of("08:30"), mod_of("14:00")
    evd, ctl = day_sets(dates, ["NFP"], ["CPI", "NFP", "FOMC"], S1[1], S1[2])
    fri = [x for x in ctl if x.dayofweek == 4]
    ie = [G.index.get_loc(x) for x in evd]
    print("P1 NFP vs Friday-only controls (post hoc)")
    for lab, cc in [("all weekday controls", ctl), ("Friday-only controls", fri)]:
        ic = [G.index.get_loc(x) for x in cc]
        e = np.nanmean(R2[ie, t830:t830 + 180], axis=0) - np.nanmean(R2[ic, t830:t830 + 180], axis=0)
        C = np.nancumsum(e) / np.nansum(e)
        k80 = next((k + 1 for k in range(180) if C[k] >= 0.8), None)
        vr = {k: ratio_boot(win_sum(R2[ie], t830, k), win_sum(R2[ic], t830, k), B=1000, seed=k)[:3] for k in (1, 30, 60, 120)}
        print(f"  {lab}: n_ctl={len(cc)} C(1)={fmt(C[0])} C(30)={fmt(C[29])} C(60)={fmt(C[59])} C(120)={fmt(C[119])} k80={k80}; "
              + "; ".join(f"VR({k}) {fmt(v[0])} [{fmt(v[1])}, {fmt(v[2])}]" for k, v in vr.items()))
        # excess in the 09:30-10:30 cash-open hour on NFP days
        o = ratio_boot(win_sum(R2[ie], mod_of("09:30"), 60), win_sum(R2[ic], mod_of("09:30"), 60), B=1000, seed=3)
        print(f"     09:30-10:30 variance ratio NFP/control {fmt(o[0])} [{fmt(o[1])}, {fmt(o[2])}]")

    print("\nP2 FOMC excess by sub-window (post hoc)")
    evd, ctl = day_sets(dates, ["FOMC"], ["FOMC", "FOMC_MINUTES"], S1[1], S1[2])
    ie = [G.index.get_loc(x) for x in evd]
    ic = [G.index.get_loc(x) for x in ctl]
    e = np.nanmean(R2[ie, t1400:t1400 + 180], axis=0) - np.nanmean(R2[ic, t1400:t1400 + 180], axis=0)
    tot = np.nansum(e)
    for a, b in [(0, 1), (0, 30), (30, 90), (90, 180)]:
        print(f"  [14:00+{a}, 14:00+{b}) share of 3h excess {fmt(np.nansum(e[a:b]) / tot)}")
    for k0, k in [(30, 60), (30, 90)]:
        o = ratio_boot(win_sum(R2[ie], t1400 + k0, k), win_sum(R2[ic], t1400 + k0, k), B=1000, seed=k)
        print(f"  VR over [14:{k0:02d}, +{k} min) {fmt(o[0])} [{fmt(o[1])}, {fmt(o[2])}]")

    print("\nP3 detector k=6 by year (post hoc)")
    x = d[d.wd < 5]
    Gp = x.pivot_table(index="date", columns="mod", values="g", aggfunc="first").reindex(columns=np.arange(1440))
    med = Gp.rolling(20, min_periods=15).median().shift(1)
    Z = (Gp / med.where(med > 0)).to_numpy(float)
    ev = EV[(EV.date >= S1[1]) & (EV.date <= S1[2])]
    cpi_nfp = set(ev[ev.kind.isin(["CPI", "NFP"])].date)
    fomc = set(ev[ev.kind == "FOMC"].date)
    listed = set(ev[ev.kind.isin(["CPI", "NFP", "FOMC", "FOMC_MINUTES"])].date)
    idx = Gp.index
    warm = np.arange(len(idx)) >= 20
    for y in [2023, 2024, 2025]:
        yy = np.array([t.year == y for t in idx]) & warm
        isc = np.array([t in cpi_nfp for t in idx]) & yy
        isf = np.array([t in fomc for t in idx]) & yy
        ctlm = np.array([t not in listed for t in idx]) & yy
        F = Z >= 6
        rec = (F[isc, t830].sum() + F[isf, t1400].sum()) / (isc.sum() + isf.sum())
        ff = F[ctlm, mod_of("09:30"):mod_of("16:00")].sum(axis=1)
        print(f"  {y}: pooled recall {fmt(rec)} (n={isc.sum() + isf.sum()}); false flags per control day 09:30-16:00 mean {fmt(ff.mean())}"
              f" (p90 {fmt(np.percentile(ff, 90), 1)}, max {int(ff.max())}); rule {'MET' if (rec >= .6 and ff.mean() <= 1) else 'NOT MET'}")

    print("\nP4 pooled 08:30 CPI+NFP window variance multipliers (S1, mean-ratio, 95% CI)")
    evd, ctl = day_sets(dates, ["CPI", "NFP"], ["CPI", "NFP", "FOMC"], S1[1], S1[2])
    ie = [G.index.get_loc(x_) for x_ in evd]
    ic = [G.index.get_loc(x_) for x_ in ctl]
    for k in [1, 5, 15, 30, 60]:
        o = ratio_boot(win_sum(R2[ie], t830, k), win_sum(R2[ic], t830, k), B=1000, seed=k)
        print(f"  bar/window [08:30, +{k}m): x{fmt(o[0])} [{fmt(o[1])}, {fmt(o[2])}]  n_ev={len(ie)}")
    for k0, k in [(5, 10), (15, 15), (30, 30), (60, 60)]:
        o = ratio_boot(win_sum(R2[ie], t830 + k0, k), win_sum(R2[ic], t830 + k0, k), B=1000, seed=k0)
        print(f"  later window [08:30+{k0}, +{k}m): x{fmt(o[0])} [{fmt(o[1])}, {fmt(o[2])}]")
    evd, ctl = day_sets(dates, ["FOMC"], ["FOMC", "FOMC_MINUTES"], S1[1], S1[2])
    ie = [G.index.get_loc(x_) for x_ in evd]
    ic = [G.index.get_loc(x_) for x_ in ctl]
    print("  FOMC:")
    for k0, k in [(0, 1), (0, 5), (0, 15), (0, 30), (0, 60), (30, 30), (60, 60), (120, 60)]:
        o = ratio_boot(win_sum(R2[ie], t1400 + k0, k), win_sum(R2[ic], t1400 + k0, k), B=1000, seed=k0 + k)
        print(f"  window [14:00+{k0}, +{k}m): x{fmt(o[0])} [{fmt(o[1])}, {fmt(o[2])}]")


if __name__ == "__main__":
    main()
