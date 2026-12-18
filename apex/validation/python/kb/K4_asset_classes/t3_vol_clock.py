"""T3: intraday volatility clock by asset class (PREREG T3, P3.1, P3.2).
5m bars; squared log return per 30-min New York slot (gap bars after a >30 min time hole excluded);
clock = mean r^2 per slot normalised to sum 1 (closed slots = 0)."""
import numpy as np
import pandas as pd
from k4lib import ad, CLASSES, write, OUT

SLOTS = 48


def clock(d, tz="America/New_York"):
    t = pd.to_datetime(d.time, unit="ms", utc=True)
    lr = np.log(d.close).diff()
    gap = d.time.diff() > 30 * 60_000
    lt = t.dt.tz_convert(tz)
    slot = (lt.dt.hour * 2 + lt.dt.minute // 30).to_numpy()
    day = (t - pd.Timedelta(hours=6)).dt.tz_convert(tz).dt.date   # trading-day proxy (CME day starts 18:00 NY)
    f = pd.DataFrame({"r2": lr ** 2, "slot": slot, "day": day})[~gap.to_numpy()].dropna()
    return f


def prof(f):
    p = f.groupby("slot").r2.mean().reindex(range(SLOTS)).fillna(0.0)
    return p / p.sum()


roots = [r for v in CLASSES.values() for r in v]
clocks, half_r, desc = {}, {}, []
for r in roots + ["BTC"]:
    try:
        start = "2026-01-20" if r == "BTC" else None
        end = "2026-04-15 23:59" if r == "BTC" else None
        d = ad.load(r, "5m", clean=True, start=start, end=end)
    except Exception as e:
        print("skip", r, e)
        continue
    f = clock(d)
    days = sorted(f.day.unique())
    if len(days) < 30:
        print("skip short", r, len(days))
        continue
    p = prof(f)
    clocks[r] = p
    h1 = prof(f[f.day.isin(days[: len(days) // 2])])
    h2 = prof(f[f.day.isin(days[len(days) // 2:])])
    half_r[r] = float(np.corrcoef(h1, h2)[0, 1])
    pk = int(p.idxmax())
    nz = p[p > 0]
    rth = p[(p.index >= 19) & (p.index < 32)].sum()      # 09:30-16:00 NY = slots 19..31
    desc.append({"root": r, "days": len(days), "split_half_r": half_r[r], "peak_slot_NY": f"{pk//2:02d}:{30*(pk%2):02d}",
                 "peak_over_median": float(p.max() / nz.median()), "RTH_0930_1600_share": float(rth),
                 "top3": ", ".join(f"{i//2:02d}:{30*(i%2):02d}" for i in p.sort_values(ascending=False).index[:3])})
C = pd.DataFrame(clocks)
C.to_csv(f"{OUT}/t3_clocks_NY30.csv")
R = C.corr()
D = pd.DataFrame(desc)
lines = ["T3 volatility clock (30-min New York slots, 5m squared log returns, gap bars excluded)", ""]
lines.append(D.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
fut = [r for r in half_r if r != "BTC"]
ok = np.mean([half_r[r] >= 0.8 for r in fut])
lines.append(f"\nP3.1 split-half r >= 0.80 for {sum(half_r[r] >= 0.8 for r in fut)}/{len(fut)} = {ok:.0%} futures roots (need >= 80%): "
             f"{'PASS' if ok >= 0.8 else 'FAIL'}; failing: " + ", ".join(f"{r}:{half_r[r]:.2f}" for r in fut if half_r[r] < 0.8))
cls = {r: k for k, v in CLASSES.items() for r in v}
within, between = [], []
for i, a in enumerate(fut):
    for b in fut[i + 1:]:
        (within if cls[a] == cls[b] else between).append(R.loc[a, b])
lines.append(f"P3.2 mean within-class r = {np.mean(within):.3f} (n pairs {len(within)}), mean between-class r = {np.mean(between):.3f} "
             f"(n {len(between)}): {'PASS' if np.mean(within) > np.mean(between) else 'FAIL'}")
# class-mean clocks and their correlation
CM = pd.DataFrame({k: C[[r for r in v if r in C]].mean(axis=1) for k, v in CLASSES.items() if any(r in C for r in v)})
CM["crypto_spot_BTC"] = C["BTC"] if "BTC" in C else np.nan
lines.append("\nClass-mean clock correlation matrix:")
lines.append(CM.corr().round(2).to_string())
lines.append("\nClass-mean clock, share of variance per 3-hour NY block (00-03, 03-06, ...):")
blk = CM.groupby(np.arange(SLOTS) // 6).sum()
blk.index = [f"{3*i:02d}-{3*i+3:02d}" for i in blk.index]
lines.append(blk.round(3).to_string())

# BTC by year: share of variance in 13:00-21:00 UTC, weekend share of variance
d = ad.load("BTC", "5m", clean=True, start="2016-01-01")
t = pd.to_datetime(d.time, unit="ms", utc=True)
lr = np.log(d.close).diff()
g = pd.DataFrame({"r2": lr ** 2, "y": t.dt.year, "h": t.dt.hour, "wd": t.dt.day_of_week}).dropna()
by = g.groupby("y").apply(lambda x: pd.Series({
    "us_hours_13_21UTC_share": x[(x.h >= 13) & (x.h < 21)].r2.sum() / x.r2.sum(),
    "uniform_would_be": 8 / 24,
    "weekend_share": x[x.wd >= 5].r2.sum() / x.r2.sum(),
    "weekend_uniform": 2 / 7,
    "sat_over_weekday_mean_r2": x[x.wd == 5].r2.mean() / x[x.wd < 5].r2.mean(),
    "sun_over_weekday_mean_r2": x[x.wd == 6].r2.mean() / x[x.wd < 5].r2.mean()}), include_groups=False)
lines.append("\nBTC (Bitstamp 5m) by year: variance shares")
lines.append(by.round(3).to_string())
write("t3_vol_clock.txt", "\n".join(lines))
