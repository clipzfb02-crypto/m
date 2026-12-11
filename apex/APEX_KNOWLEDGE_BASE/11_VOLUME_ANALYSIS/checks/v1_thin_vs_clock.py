"""V1: what does the RVOL-based THIN flag actually flag?

Question. M10's THIN flag is RVOL_t <= 0.3 against the same clock slot (MATH F-22, ARCH R-33).
M22's cost multiplier uses a clock window instead (THIN_WINDOW, 16:00-18:00 ET, CME only;
REGISTRY RI-5). Because RVOL is relative to the slot's own history, a structurally quiet hour
is not "thin" by RVOL. This check measures where THIN bars fall and how they relate to the
clock window and to short sessions (holidays, early closes).

Definitions (as written in MATH F-22 / ARCH R-28, R-33):
- 30-minute slots on the America/New_York clock; trading day = CME Globex day starting 18:00 ET;
- each (trading day, slot) occurrence stores its mean volume per bar;
- RVOL_t = volume_t / median of the slot's last 20 stored means from previous trading days (>= 10);
- THIN_t = RVOL_t <= 0.3.
- "short day": a trading day whose bar count is < 80% of the median bar count of all trading days.

Data: NQL 5m (NQ continuous, back-adjusted), 2022-12 -> 2025-12.
Run: python3 -I apex/APEX_KNOWLEDGE_BASE/11_VOLUME_ANALYSIS/checks/v1_thin_vs_clock.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "validation", "python"))
import apexdata as ad  # noqa: E402


def main():
    df = ad.load("NQL", "5m")
    ts = pd.to_datetime(df.time, unit="ms", utc=True).dt.tz_convert("America/New_York")
    v = df.volume.to_numpy(dtype=float)
    hour = ts.dt.hour.to_numpy()
    minute = ts.dt.minute.to_numpy()
    slot = hour * 2 + (minute >= 30)
    # trading day: bars at or after 18:00 ET belong to the next calendar day
    tday = (ts + pd.to_timedelta((hour >= 18).astype(int), unit="D")).dt.date.to_numpy()
    d = pd.DataFrame({"tday": tday, "slot": slot, "v": v})
    occ = d.groupby(["tday", "slot"])["v"].mean().rename("m").reset_index()
    days = np.array(sorted(occ.tday.unique()))
    day_idx = {x: i for i, x in enumerate(days)}
    occ["di"] = occ.tday.map(day_idx)
    # baseline per (tday, slot): median of the previous 20 stored means of that slot (>= 10)
    base = {}
    for s, g in occ.groupby("slot"):
        g = g.sort_values("di")
        ms = g.m.to_numpy()
        dis = g.di.to_numpy()
        for k in range(len(g)):
            prev = ms[max(0, k - 20):k]
            base[(dis[k], s)] = np.median(prev) if len(prev) >= 10 else np.nan
    di = np.array([day_idx[x] for x in tday])
    b = np.array([base.get((a, s), np.nan) for a, s in zip(di, slot)])
    rvol = np.where(b > 0, v / b, np.nan)
    ok = np.isfinite(rvol)
    thin = ok & (rvol <= 0.3)
    win = (hour >= 16) & (hour < 18)  # THIN_WINDOW clock (16:00-18:00 ET)
    nbars = d.groupby("tday").size()
    short_days = set(nbars[nbars < 0.8 * nbars.median()].index)
    short = np.array([x in short_days for x in tday])

    n = ok.sum()
    print("V1 THIN (RVOL <= 0.3) vs clock window, NQL 5m")
    print(f"bars with RVOL defined: {n} of {len(v)}")
    print(f"THIN share of RVOL-defined bars: {thin.sum() / n:.4f} ({thin.sum()})")
    print(f"clock-window bars (16:00-18:00 ET) among RVOL-defined: {(win & ok).sum()}")
    print(f"P(THIN | clock window) = {(thin & win).sum() / max(1, (win & ok).sum()):.4f}")
    print(f"P(THIN | outside window) = {(thin & ~win).sum() / max(1, (~win & ok).sum()):.4f}")
    print(f"P(clock window | THIN) = {(thin & win).sum() / max(1, thin.sum()):.4f}")
    print(f"short trading days: {len(short_days)} of {len(nbars)} "
          f"(median bars/day {int(nbars.median())})")
    print(f"P(THIN | short day) = {(thin & short).sum() / max(1, (short & ok).sum()):.4f}")
    print(f"P(THIN | normal day) = {(thin & ~short).sum() / max(1, (~short & ok).sum()):.4f}")
    print(f"P(short day | THIN) = {(thin & short).sum() / max(1, thin.sum()):.4f}")
    # concentration: share of THIN bars on the 5% of trading days with the most THIN bars
    per_day = pd.Series(thin.astype(int)).groupby(tday).sum().sort_values(ascending=False)
    top = max(1, int(round(0.05 * len(per_day))))
    print(f"share of THIN bars on the top 5% of days ({top} days): "
          f"{per_day.iloc[:top].sum() / max(1, thin.sum()):.4f}")
    # absolute quietness of the clock window vs the NY AM window (median volume per bar)
    nyam = (hour * 60 + minute >= 570) & (hour * 60 + minute < 720)
    print(f"median volume per bar: clock window {np.median(v[win]):.0f}, "
          f"NY AM 09:30-12:00 {np.median(v[nyam]):.0f}, all {np.median(v):.0f}")
    print(f"median RVOL: clock window {np.nanmedian(rvol[win & ok]):.3f}, "
          f"NY AM {np.nanmedian(rvol[nyam & ok]):.3f}, all {np.nanmedian(rvol[ok]):.3f}")
    # THIN by ET hour
    hrs = pd.Series(thin[ok]).groupby(hour[ok]).mean()
    print("THIN share by ET hour: " + ", ".join(f"{h:02d}:{x:.3f}" for h, x in hrs.items()))

    # Within-slot position: a 30-minute slot holds six 5m bars with different typical volume.
    pos = (minute % 30) // 5
    pm = pd.Series(rvol[ok]).groupby(pos[ok]).median()
    print("30-min-slot RVOL, median by bar position in slot (0 = first 5m bar): "
          + ", ".join(f"{p}:{x:.3f}" for p, x in pm.items()))
    for hh, mm in ((9, 30), (16, 0), (18, 0), (8, 30)):
        sel = ok & (hour == hh) & (minute >= mm) & (minute < mm + 30)
        by = pd.Series(rvol[sel]).groupby(minute[sel]).median()
        th = pd.Series(thin[sel]).groupby(minute[sel]).mean()
        print(f"slot {hh:02d}:{mm:02d} median RVOL by minute: "
              + ", ".join(f"{m:02d}:{x:.2f}" for m, x in by.items())
              + " | THIN share: " + ", ".join(f"{m:02d}:{x:.3f}" for m, x in th.items()))

    # Comparison: E10-style per-HH:MM slot (each bar's own minute of day), median baseline.
    mod = hour * 60 + minute
    d2 = pd.DataFrame({"di": di, "mod": mod, "v": v})
    rv2 = np.full(len(v), np.nan)
    for _, g in d2.groupby("mod"):
        g = g.sort_values("di")
        vals = g.v.to_numpy()
        idx = g.index.to_numpy()
        for k in range(len(g)):
            prev = vals[max(0, k - 20):k]
            if len(prev) >= 10:
                med = np.median(prev)
                if med > 0:
                    rv2[idx[k]] = vals[k] / med
    ok2 = np.isfinite(rv2)
    thin2 = ok2 & (rv2 <= 0.3)
    print(f"HH:MM-slot RVOL: THIN share {thin2.sum() / ok2.sum():.4f} ({thin2.sum()} of {ok2.sum()}); "
          f"P(THIN | clock window) {(thin2 & win).sum() / max(1, (win & ok2).sum()):.4f}; "
          f"P(short day | THIN) {(thin2 & short).sum() / max(1, thin2.sum()):.4f}")
    both = ok & ok2
    print(f"agreement of THIN flags where both defined: {(thin[both] == thin2[both]).mean():.4f}; "
          f"THIN(30-min) and not THIN(HH:MM): {(thin & ~thin2 & both).sum()}; "
          f"THIN(HH:MM) and not THIN(30-min): {(thin2 & ~thin & both).sum()}")
    rho = pd.Series(rvol[both]).rank().corr(pd.Series(rv2[both]).rank())
    print(f"Spearman(RVOL 30-min slot, RVOL HH:MM slot) = {rho:.3f}")
    hrs2 = pd.Series(thin2[ok2]).groupby(hour[ok2]).mean()
    print("HH:MM-slot THIN share by ET hour: "
          + ", ".join(f"{h:02d}:{x:.3f}" for h, x in hrs2.items()))


if __name__ == "__main__":
    main()
