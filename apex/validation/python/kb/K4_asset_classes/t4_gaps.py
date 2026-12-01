"""T4: gaps by class in units of the pre-gap 1h ATR14 (PREREG T4, P4.1) + MBT/MET vs BTC spot + EURUSD spot."""
import numpy as np
import pandas as pd
from k4lib import ad, atr, CLASSES, write, OUT

rows, per = [], []
for cls, roots in CLASSES.items():
    for r in roots:
        try:
            d = ad.load(r, "1h", clean=True)
        except Exception:
            continue
        a = atr(d).shift(1)
        dt = d.time.diff() / 60_000.0
        g = (d.open - d.close.shift(1)).abs() / a
        kind = np.where(dt >= 40 * 60, "weekend", np.where(dt > 120, "break_2_40h", np.where(dt >= 30, "halt_30_120m", "")))
        f = pd.DataFrame({"kind": kind, "g": g, "t": d.time}).dropna()
        f = f[f.kind != ""]
        f["root"], f["cls"] = r, cls
        per.append(f)
P = pd.concat(per, ignore_index=True)
P.to_csv(f"{OUT}/t4_gap_events.csv", index=False)
lines = ["T4 gaps: |open - prev close| / ATR14(1h, pre-gap bar); 1h files (vendor 1h back to 2025-03 where available)", ""]
S = P.groupby(["cls", "kind"]).g.agg(n="size", median="median", p90=lambda x: x.quantile(.9),
                                      gt05=lambda x: (x > 0.5).mean(), gt1=lambda x: (x > 1).mean(), mx="max")
lines.append(S.round(3).to_string())
lines.append("")
ok = True
for cls in CLASSES:
    sub = P[P.cls == cls]
    wk = sub[sub.kind == "weekend"]
    nwk = wk.groupby("root").size().max() if len(wk) else 0
    hl = sub[sub.kind == "halt_30_120m"]
    if nwk >= 8 and len(hl):
        res = wk.g.median() > hl.g.median()
        ok &= bool(res)
        lines.append(f"P4.1 {cls:13s}: weekend median {wk.g.median():.3f} (max weekends/root {nwk}) vs halt median {hl.g.median():.3f}: {'PASS' if res else 'FAIL'}")
    else:
        lines.append(f"P4.1 {cls:13s}: not evaluable (weekends/root {nwk}, halts {len(hl)})")
lines.append(f"P4.1 overall: {'PASS' if ok else 'FAIL'}")
lines.append("\nPer-root weekend gap medians (ATR1h): " + ", ".join(
    f"{r}:{v:.2f}(n{n})" for r, v, n in P[P.kind == 'weekend'].groupby('root').g.agg(['median', 'size']).itertuples()))

# MBT / MET weekend gap vs Bitstamp BTC over the same closed window
btc = ad.load("BTC", "1m", clean=True, start="2026-02-15", end="2026-04-01")
bt = pd.Series(btc.close.to_numpy(), index=btc.time.to_numpy())
for r in ["MBT", "MET"]:
    d = ad.load(r, "1h", clean=True)
    dt = d.time.diff() / 60_000.0
    idx = np.flatnonzero(dt.to_numpy() >= 40 * 60)
    out = []
    for i in idx:
        t0, t1 = int(d.time.iloc[i - 1]) + 3_600_000, int(d.time.iloc[i])   # close time of last bar, open of next
        c0 = bt.asof(t0) if r == "MBT" else np.nan
        c1 = bt.asof(t1) if r == "MBT" else np.nan
        gap = d.open.iloc[i] - d.close.iloc[i - 1]
        out.append((pd.to_datetime(t1, unit="ms"), gap, gap / d.close.iloc[i - 1] * 1e4, (c1 - c0) / c0 * 1e4 if r == "MBT" else np.nan))
    o = pd.DataFrame(out, columns=["reopen", "gap_pts", "gap_bp", "btc_spot_bp_same_window"])
    lines.append(f"\n{r} weekend gaps vs Bitstamp BTC change over the same closed window:")
    lines.append(o.round(1).to_string(index=False))
    if r == "MBT" and len(o) >= 3:
        lines.append(f"  corr(gap_bp, spot_bp) = {np.corrcoef(o.gap_bp, o.btc_spot_bp_same_window)[0,1]:.3f}, n={len(o)}")

# EURUSD spot weekend gaps
for sid in ["EURUSD_1H", "EURUSD_15M"]:
    d = ad.load(sid, "1h", clean=True)
    a = atr(d).shift(1)
    dt = d.time.diff() / 60_000.0
    g = ((d.open - d.close.shift(1)).abs() / a)[dt >= 40 * 60].dropna()
    gp = ((d.open - d.close.shift(1)).abs() / 1e-4)[dt >= 40 * 60].dropna()
    lines.append(f"\n{sid} weekend gaps: n={len(g)}, median {g.median():.3f} ATR1h (p90 {g.quantile(.9):.3f}); median {gp.median():.1f} pips (p90 {gp.quantile(.9):.1f})")
write("t4_gaps.txt", "\n".join(lines))
