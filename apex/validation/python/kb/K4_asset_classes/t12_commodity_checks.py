"""T12 Commodity data checks (descriptive; PREREG2 T12)."""
import numpy as np
import pandas as pd

import k4lib as k

lines = ["T12 commodity data checks (descriptive)", ""]

# 1. Micro vs parent on common 1m stamps
lines.append("Micro vs parent, common 1m stamps: share equal close, median |close diff| (parent ticks), p90, "
             "median 1m volume micro/parent")
for micro, parent in [("MCL", "CL"), ("QM", "CL"), ("MGC", "GC"), ("SIL", "SI"), ("MNG", "NG"), ("QG", "NG"),
                      ("MHG", "HG")]:
    try:
        a = k.load(micro, "1m")[["time", "close", "volume"]]
        b = k.load(parent, "1m")[["time", "close", "volume"]]
    except Exception as e:  # noqa: BLE001
        lines.append(f"  {micro}/{parent}: n/a ({e})")
        continue
    m = a.merge(b, on="time", suffixes=("_m", "_p"))
    tk = k.tick_of(parent)
    dif = (m["close_m"] - m["close_p"]).abs() / tk
    lines.append(f"  {micro:3s}/{parent:2s}: n {len(m):6d}  equal {np.mean(dif < 0.5):.3f}  median {np.median(dif):.1f}"
                 f"  p90 {np.percentile(dif, 90):.1f} ticks  vol ratio {np.median(m['volume_m']) / np.median(m['volume_p']):.3f}"
                 f"  (micro tick {k.tick_of(micro)}, parent tick {tk})")

# 2. CL / MCL unconfirmed level shifts
lines += ["", "CL/MCL unconfirmed candidate level shifts (1h vendor files): close 5 trading days before, first open "
          "after, close 5 trading days after"]
for sym in ["CL", "MCL"]:
    h = k.load(sym, "1h")
    t = k.utc(h)
    for ts in ["2025-07-13 22:00", "2025-08-10 22:00"]:
        T = pd.Timestamp(ts, tz="UTC")
        i = int(np.searchsorted(t.values, T.to_datetime64()))
        if i <= 0 or i >= len(h):
            lines.append(f"  {sym} {ts}: outside data")
            continue
        before = h["close"].iloc[max(0, i - 5 * 23)]
        last = h["close"].iloc[i - 1]
        first = h["open"].iloc[i]
        after = h["close"].iloc[min(len(h) - 1, i + 5 * 23)]
        lines.append(f"  {sym:3s} {ts}: close -5d {before:.2f}, last close {last:.2f} ({t.iloc[i - 1]:%a %m-%d %H:%M}), "
                     f"first open {first:.2f} ({t.iloc[i]:%a %m-%d %H:%M}), close +5d {after:.2f}; "
                     f"jump {first - last:+.2f} ({(first / last - 1) * 100:+.1f}%), reversed within 5d: "
                     f"{'yes' if abs(after - last) < abs(first - last) / 2 else 'no'}")

# 3. Unit check: zero-crossing price path
rng = np.random.default_rng(7)
n = 400
p = 20 + np.cumsum(rng.normal(-0.12, 1.0, n))  # drifts through zero
df = pd.DataFrame({"open": p, "close": p + rng.normal(0, 0.3, n)})
df["high"] = df[["open", "close"]].max(axis=1) + 0.2
df["low"] = df[["open", "close"]].min(axis=1) - 0.2
a = k.atr(df)
with np.errstate(divide="ignore", invalid="ignore"):
    lr = np.log(df["close"] / df["close"].shift(1))
    pct = (df["close"] - df["close"].shift(1)) / df["close"].shift(1)
neg = int((df["close"] <= 0).sum())
lines += ["", f"Unit check zero-crossing path: bars with close <= 0: {neg}; ATR finite on {np.isfinite(a[13:]).mean():.3f} "
          f"of bars after warm-up; log return finite on {np.isfinite(lr[1:]).mean():.3f}; "
          f"max |pct change| {np.nanmax(np.abs(pct[1:])):.1f} (x100%) -> "
          f"{'PASS' if np.isfinite(a[13:]).all() and np.isfinite(lr[1:]).mean() < 1 else 'FAIL'}"]

k.write("t12_commodity_checks.txt", "\n".join(lines))

# 4. POST-HOC (added after seeing section 2): T4 "weekend" events (>= 40 h gap) that are longer than any real weekend
#    or holiday weekend (> 80 h) are data holes; recompute the T4 class medians without them.
ev = pd.read_csv(f"{k.OUT}/t4_gap_events.csv")
w = ev[ev["kind"] == "weekend"].copy()
dur = []
cache = {}
for root, t in zip(w["root"], w["t"]):
    if root not in cache:
        h = k.load(root, "1h")
        cache[root] = h["time"].to_numpy()
    tt = cache[root]
    i = int(np.searchsorted(tt, t))
    dur.append((tt[i] - tt[i - 1]) / 3.6e6 if 0 < i < len(tt) and tt[i] == t else np.nan)
w["hours"] = dur
w["hole"] = w["hours"] > 80
lines += ["", "POST-HOC: T4 weekend events whose closed interval exceeds 80 h (data holes, not weekends):"]
for _, r in w[w["hole"]].sort_values("hours").iterrows():
    lines.append(f"  {r['root']:4s} {pd.to_datetime(r['t'], unit='ms', utc=True):%Y-%m-%d %H:%M} closed {r['hours']:.0f} h, "
                 f"|gap| {abs(r['g']):.2f} ATR1h")
lines.append("  class: weekend median |gap| ATR1h all -> without holes (n holes / n), max without holes")
for cls, g in w.groupby("cls"):
    a = g["g"].abs()
    b = g.loc[~g["hole"], "g"].abs()
    lines.append(f"  {cls:13s} {a.median():.3f} -> {b.median():.3f}  ({int(g['hole'].sum())}/{len(g)}), max {b.max():.2f}")
k.write("t12_commodity_checks.txt", "\n".join(lines))
