"""T3b (POST-HOC, deviation from PREREG T3): robust volatility clock.
Reason: the pre-registered mean-r^2 clock is dominated by one cross-asset shock (2026-03-23 07:05 NY; CL -13% in 5 min)
and fails split-half stability. Robust clock = squared median |r| per 30-min NY slot (closed slots = 0), normalised.
Same split-half and within/between-class statistics as T3. Also: the event bar's share of each root's total variance."""
import numpy as np
import pandas as pd
from k4lib import ad, CLASSES, write, OUT
from t3_vol_clock import clock, SLOTS


def rprof(f):
    p = f.assign(a=np.sqrt(f.r2)).groupby("slot").a.median().reindex(range(SLOTS)).fillna(0.0) ** 2
    return p / p.sum()


roots = [r for v in CLASSES.values() for r in v]
clocks, half, rows = {}, {}, []
for r in roots + ["BTC"]:
    s, e = ("2026-01-20", "2026-04-15 23:59") if r == "BTC" else (None, None)
    try:
        d = ad.load(r, "5m", clean=True, start=s, end=e)
    except Exception:
        continue
    f = clock(d)
    days = sorted(f.day.unique())
    if len(days) < 30:
        continue
    clocks[r] = rprof(f)
    h1, h2 = rprof(f[f.day.isin(days[: len(days) // 2])]), rprof(f[f.day.isin(days[len(days) // 2:])])
    half[r] = float(np.corrcoef(h1, h2)[0, 1])
    top1 = f.r2.max() / f.r2.sum()
    top10 = f.r2.nlargest(10).sum() / f.r2.sum()
    p = clocks[r]
    pk = int(p.idxmax())
    rows.append({"root": r, "split_half_r_robust": half[r], "peak_NY": f"{pk//2:02d}:{30*(pk%2):02d}",
                 "peak_over_median": float(p.max() / p[p > 0].median()),
                 "RTH_share": float(p[(p.index >= 19) & (p.index < 32)].sum()),
                 "largest_bar_share_of_total_var": float(top1), "top10_bars_share": float(top10)})
C = pd.DataFrame(clocks)
C.to_csv(f"{OUT}/t3b_robust_clocks_NY30.csv")
R = C.corr()
D = pd.DataFrame(rows)
lines = ["T3b ROBUST clock (POST-HOC): squared median |5m log return| per 30-min NY slot", "", D.to_string(index=False, float_format=lambda x: f"{x:.3f}")]
fut = [r for r in half if r != "BTC"]
ok = np.mean([half[r] >= 0.8 for r in fut])
lines.append(f"\nRobust split-half r >= 0.80: {sum(half[r] >= 0.8 for r in fut)}/{len(fut)} = {ok:.0%}; median r {np.median([half[r] for r in fut]):.3f}")
cls = {r: k for k, v in CLASSES.items() for r in v}
w, b = [], []
for i, a in enumerate(fut):
    for c in fut[i + 1:]:
        (w if cls[a] == cls[c] else b).append(R.loc[a, c])
lines.append(f"Robust within-class r = {np.mean(w):.3f}, between-class r = {np.mean(b):.3f}")
CM = pd.DataFrame({k: C[[r for r in v if r in C]].mean(axis=1) for k, v in CLASSES.items() if any(r in C for r in v)})
CM["crypto_spot_BTC"] = C["BTC"]
lines.append("\nRobust class-mean clock correlations:")
lines.append(CM.corr().round(2).to_string())
blk = CM.groupby(np.arange(SLOTS) // 6).sum()
blk.index = [f"{3*i:02d}-{3*i+3:02d}" for i in blk.index]
lines.append("\nRobust class-mean clock, share per 3-hour NY block:")
lines.append(blk.round(3).to_string())
lines.append("\nTop-3 robust slots per class mean: " + "; ".join(
    f"{k}: " + ", ".join(f"{i//2:02d}:{30*(i%2):02d}" for i in CM[k].sort_values(ascending=False).index[:3]) for k in CM))
write("t3b_robust_clock.txt", "\n".join(lines))
