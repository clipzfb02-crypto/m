"""T3: abnormal-move detector vs the fetched calendar (atlas 15 I19). See PREREG.md T3.
Run: python -I t3_detector.py > out/t3_detector.txt

z = g / median(g at the same NY minute over the previous 20 weekdays in the data, strictly earlier).
Implementation notes (fixed before the first outcome run of this script):
- the trailing median needs >= 15 of the 20 previous weekday values; a zero median gives z = NaN (no flag).
- "release bar" = the 1m bar opening at t0 (08:30 CPI/NFP, 14:00 FOMC).
- A flag at the release bar fires at that bar's CLOSE (t0 + 1 min), the earliest a causal bar rule can act.
"""
import numpy as np
import pandas as pd

from k5lib import OUT, S1, fmt, load_1m, mod_of
from k5_events import load_events

EV = load_events()
MINS = np.arange(0, 1440)


def main():
    d = load_1m(S1[0], S1[1], S1[2])
    x = d[d.wd < 5]
    G = x.pivot_table(index="date", columns="mod", values="g", aggfunc="first").reindex(columns=MINS)
    dates = G.index
    med = G.rolling(20, min_periods=15).median().shift(1)   # strictly earlier weekdays
    Z = (G / med.where(med > 0)).to_numpy(float)
    ev = EV[(EV.date >= S1[1]) & (EV.date <= S1[2])]
    t830, t1400 = mod_of("08:30"), mod_of("14:00")
    cpi_nfp = set(ev[ev.kind.isin(["CPI", "NFP"])].date)
    fomc = set(ev[ev.kind == "FOMC"].date)
    listed = set(ev[ev.kind.isin(["CPI", "NFP", "FOMC"])].date)
    minutes_days = set(ev[ev.kind == "FOMC_MINUTES"].date)
    is_cpi = np.array([dd in cpi_nfp for dd in dates])
    is_fomc = np.array([dd in fomc for dd in dates])
    ctl = np.array([(dd not in listed) and (dd not in minutes_days) for dd in dates])
    warm = np.arange(len(dates)) >= 20
    m930, m1600 = mod_of("09:30"), mod_of("16:00")
    print("T3 abnormal-move detector (S1 NQL 1m, weekdays). z = g / trailing-20-weekday median at the same minute.")
    print(f"  days={len(dates)} (after 20-day warm-up: {warm.sum()}); CPI/NFP days {is_cpi[warm].sum()}, FOMC days {is_fomc[warm].sum()}, control days {ctl[warm].sum()}")
    rows = []
    for k in [3, 4, 6]:
        F = Z >= k
        rec_830 = np.nanmean(F[is_cpi & warm, t830])
        n830 = int((is_cpi & warm).sum())
        rec_1400 = np.nanmean(F[is_fomc & warm, t1400])
        n1400 = int((is_fomc & warm).sum())
        rec_all = (F[is_cpi & warm, t830].sum() + F[is_fomc & warm, t1400].sum()) / (n830 + n1400)
        # first 5 bars of the event: any flag in [t0, t0+5)
        rec5_830 = np.mean(F[is_cpi & warm, t830:t830 + 5].any(axis=1))
        rec5_1400 = np.mean(F[is_fomc & warm, t1400:t1400 + 5].any(axis=1))
        fr_ctl_830 = np.mean(F[ctl & warm, t830])
        fr_ctl_1400 = np.mean(F[ctl & warm, t1400])
        ff = F[ctl & warm, m930:m1600].sum(axis=1)
        ff_mean = ff.mean()
        # share of all flags (any minute, weekdays after warm-up) inside [t0, t0+5) of a listed event
        tot = F[warm].sum()
        inwin = F[is_cpi & warm, t830:t830 + 5].sum() + F[is_fomc & warm, t1400:t1400 + 5].sum()
        share = inwin / tot if tot else np.nan
        # flags per day by hour (all weekdays) to show where false flags cluster
        usable = (rec_all >= 0.6) and (ff_mean <= 1.0)
        print(f"\n  k={k}: recall release bar CPI/NFP {fmt(rec_830)} (n={n830}), FOMC {fmt(rec_1400)} (n={n1400}), pooled {fmt(rec_all)};"
              f" recall within [t0,t0+5): CPI/NFP {fmt(rec5_830)}, FOMC {fmt(rec5_1400)}")
        print(f"        control-day flag rate at 08:30 {fmt(fr_ctl_830, 3)}, at 14:00 {fmt(fr_ctl_1400, 3)};"
              f" false flags per control day 09:30-16:00: mean {fmt(ff_mean)} (median {fmt(np.median(ff), 1)}, p90 {fmt(np.percentile(ff, 90), 1)})")
        print(f"        share of ALL weekday flags (00:00-24:00) inside [t0,t0+5) of a listed event: {fmt(share, 3)} (total flags {int(tot)})")
        print(f"        usability rule (pooled recall >= 0.6 AND false flags <= 1 per control day): {'MET' if usable else 'NOT MET'}")
        # where do control-day flags fall (top minutes)
        cnt = F[ctl & warm].sum(axis=0)
        top = np.argsort(-cnt)[:10]
        print("        top control-day flag minutes: " + ", ".join(f"{m // 60:02d}:{m % 60:02d}({int(cnt[m])})" for m in top))
        rows.append(dict(k=k, recall_830=rec_830, recall_1400=rec_1400, recall_pooled=rec_all, recall5_830=rec5_830,
                         recall5_1400=rec5_1400, ctl_rate_830=fr_ctl_830, ctl_rate_1400=fr_ctl_1400,
                         false_per_ctl_day=ff_mean, share_flags_in_event=share, usable=usable))
    pd.DataFrame(rows).to_csv(f"{OUT}/t3_detector.csv", index=False)
    # how much of the release-bar excess happens before a close-of-bar detector can act: from T2 C(1)
    try:
        C = pd.read_csv(f"{OUT}/t2_decay_C.csv", index_col=0)
        print("\n  From T2 (S1): share of 3-hour excess variance inside the release bar itself, C(1): "
              + ", ".join(f"{c} {fmt(C[c].iloc[0])}" for c in ["CPI", "NFP", "FOMC"]))
    except Exception as e:  # noqa
        print("  T2 decay file not available yet:", e)


if __name__ == "__main__":
    main()
