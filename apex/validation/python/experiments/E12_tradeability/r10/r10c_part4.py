"""R10 (2026-12-04): independent check of E12 Part 4 (A8) with R10's own loaders and features (r10c_indep.py; no e12lib):
 (1) weekend gap-through of the primary 1h swing stop set at the pre-gap bar: C1H NQ/ES/YM/RTY 1h and NQL NQ 1h;
     per position (E12's unit) and per weekend (either side), by year for NQ;
 (2) FOMC 14:00 and first-Friday 08:30 on NQL 1m: ratio of mean 1m TR in [t, t+5) vs other weekdays; 5m stop hit within
     30 min per position and per day; minute of the first breach; whether the breach bar opened beyond the stop;
 (3) timestamp alignment of the CME 1m files: mean 1m TR at 08:29 / 08:30 / 08:31 on first Fridays and Thursdays (C1M).
usage: r10c_part4.py"""
import glob
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r10c_indep as R  # noqa: E402  (R10's own loaders and features)

TICK = {"NQ": 0.25, "ES": 0.25, "YM": 1.0, "RTY": 0.10}


def c1h(sym):
    x = pd.read_csv(glob.glob(f"{R.ST}/amt_data/cme/{sym}/{sym}_1h_*.csv")[0])
    tu = pd.to_datetime(x.datetime)
    y = pd.DataFrame({"ts": R.et(x.datetime), "o": x.open, "h": x.high, "l": x.low, "c": x.close})
    y["g"] = tu.isin(R.ROLLS).values
    return y.reset_index(drop=True)


def weekend(x, tick, label):
    F = R.features(x, tick)
    ts = x.ts.reset_index(drop=True)
    gh = ts.diff().dt.total_seconds().values / 3600
    rows = []
    for i in range(101, len(x)):
        if 40 <= gh[i] <= 60 and ts[i - 1].dayofweek == 4 and ts[i].dayofweek == 6 and not x.g.iloc[i]:
            sl, ss, o, c = F["sl"][i - 1], F["ss"][i - 1], F["o"][i], F["c"][i - 1]
            rows.append(dict(yr=ts[i - 1].year, has_l=np.isfinite(sl), has_s=np.isfinite(ss),
                             thr_l=np.isfinite(sl) and o <= sl, thr_s=np.isfinite(ss) and o >= ss,
                             exc=((sl - o) / (c - sl)) if (np.isfinite(sl) and o <= sl) else
                             (((o - ss) / (ss - c)) if (np.isfinite(ss) and o >= ss) else np.nan)))
    W = pd.DataFrame(rows)
    k = int(W.thr_l.sum() + W.thr_s.sum()); npos = int(W.has_l.sum() + W.has_s.sum()); kw = int((W.thr_l | W.thr_s).sum())
    print(f"  {label}: weekends {len(W)}, per position {k}/{npos} = {k / npos:.4f}, per weekend (either side) {kw}/{len(W)} = "
          f"{kw / len(W):.3f}, median excess {np.nanmedian(W.exc):.2f}R, both sides gapped on one weekend: "
          f"{int((W.thr_l & W.thr_s).sum())}")
    return W


print("(1) weekend gap-through, primary 1h swing stop at the pre-gap bar (R10 code)")
for s in ("NQ", "ES", "YM", "RTY"):
    weekend(c1h(s), TICK[s], f"C1H {s} 1h")
Wn = weekend(R.rs(R.nql(), "1h"), 0.25, "NQL NQ 1h")
for yr, g in Wn.groupby("yr"):
    print(f"    NQL {yr}: weekends {len(g)}, weekends with a gap-through {int((g.thr_l | g.thr_s).sum())}")

print("(2) events on NQL 1m (R10 code)")
x1 = R.nql()
o, h, l, c = (x1[k].to_numpy(float) for k in "ohlc")
pc = np.r_[np.nan, c[:-1]]
x1["tr"] = (np.maximum(h, pc) - np.minimum(l, pc)) / 0.25
x1["date"] = x1.ts.dt.normalize()
x1["mod"] = x1.ts.dt.hour * 60 + x1.ts.dt.minute
wk = x1[x1.ts.dt.dayofweek <= 4]
piv = wk.pivot_table(index="date", columns="mod", values="tr", aggfunc="first")
x5 = R.rs(R.nql(), "5m")
F5 = R.features(x5, 0.25)
t5 = pd.Series(np.arange(len(x5)), index=x5.ts.values)
ts1 = x1.ts.values
FOMC = pd.to_datetime(["2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20", "2023-11-01",
                       "2023-12-13", "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18",
                       "2024-11-07", "2024-12-18", "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30",
                       "2025-09-17", "2025-10-29", "2025-12-10"])
idx = piv.index
fomc = idx.isin(FOMC)
ff = (idx.dayofweek == 4) & (idx.day <= 7)
rng = np.random.default_rng(777)


def ev(name, evm, ctm, mod, b0, b1):
    win = [m for m in range(mod, mod + 5) if m in piv.columns]
    base = [m for m in range(b0, b1) if m in piv.columns]
    xw = piv[win].mean(1); xb = piv[base].mean(1)
    ok = (xw.notna() & xb.notna()).values
    xe, xc = xw[evm & ok].values, xw[ctm & ok].values
    bi = rng.integers(0, len(xe), (4000, len(xe))); bc = rng.integers(0, len(xc), (4000, len(xc)))
    rr = xe[bi].mean(1) / xc[bc].mean(1)
    npos = hits = 0; per_day = []; inside = 0; open_beyond = 0; up = []
    for dd in idx[evm & ok]:
        tb = np.datetime64(dd + pd.Timedelta(minutes=mod - 5))
        if tb not in t5.index:
            continue
        i5 = t5[tb]
        a = np.searchsorted(ts1, np.datetime64(dd + pd.Timedelta(minutes=mod)))
        b = np.searchsorted(ts1, np.datetime64(dd + pd.Timedelta(minutes=mod + 30)))
        anyp = anyh = False
        for side in (1, -1):
            stp = F5["sl"][i5] if side > 0 else F5["ss"][i5]
            if not np.isfinite(stp) or b <= a:
                continue
            npos += 1; anyp = True
            S = abs(F5["c"][i5] - stp)
            hit = np.flatnonzero(l[a:b] <= stp) if side > 0 else np.flatnonzero(h[a:b] >= stp)
            if len(hit):
                hits += 1; anyh = True
                j = a + hit[0]
                inside += int(x1.ts.iloc[j] == dd + pd.Timedelta(minutes=mod))
                open_beyond += int((o[j] <= stp) if side > 0 else (o[j] >= stp))
                up.append(abs((l[j] if side > 0 else h[j]) - stp) / S)
        if anyp:
            per_day.append(anyh)
    print(f"  {name}: days {len(xe)}, TR ratio {xe.mean() / xc.mean():.2f} [{np.percentile(rr, 2.5):.2f}, {np.percentile(rr, 97.5):.2f}]; "
          f"5m stop hit <=30 min per position {hits}/{npos} = {hits / npos:.3f}, per day {np.mean(per_day):.3f} ({len(per_day)} days); "
          f"first breach in the release minute {inside}/{hits}; breach bar opened beyond the stop {open_beyond}/{hits}; "
          f"median breach-bar excess {np.median(up):.2f}R")


ev("FOMC 14:00", fomc, ~fomc, 840, 780, 810)
ev("08:30 first Friday", ff, ~ff, 510, 480, 510)
ev("control 14:00 (non-FOMC weekdays)", ~fomc, ~fomc, 840, 780, 810)
ev("control 08:30 (not first Friday)", ~ff, ~ff, 510, 480, 510)

print("(3) CME 1m timestamp alignment: mean 1m TR (ticks) at 08:28..08:32 ET")
for s in ("NQ", "ES"):
    y = R.cme1m(s, False)
    o, h, l, c = (y[k].to_numpy(float) for k in "ohlc")
    pc = np.r_[np.nan, c[:-1]]
    y["tr"] = (np.maximum(h, pc) - np.minimum(l, pc)) / TICK[s]
    y["mod"] = y.ts.dt.hour * 60 + y.ts.dt.minute
    y["dow"] = y.ts.dt.dayofweek
    for nm, m in (("Thursdays", y.dow == 3), ("first Fridays", (y.dow == 4) & (y.ts.dt.day <= 7)), ("Mon-Wed", y.dow <= 2)):
        z = y[m].groupby("mod").tr.mean()
        print(f"  C1M {s} {nm}: " + " ".join(f"{mm // 60:02d}:{mm % 60:02d}={z.get(mm, np.nan):.1f}" for mm in range(508, 513)))
