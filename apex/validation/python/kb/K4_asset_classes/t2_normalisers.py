"""T2: normaliser stability (PREREG T2, P2.1, P2.2).
y_t = |close_t - close_{t-1}|; normalisers known at t-1: FIXED, PCT, ATR14, ATR100, GM = sqrt(ATR14*ATR100).
k calibrated on the first 25% (90th percentile of y/n); OOS exceedance per block; score = mean |e - 0.10|."""
import numpy as np
import pandas as pd
from k4lib import ad, atr, class_of, write, OUT

NORMS = ["FIXED", "PCT", "ATR14", "ATR100", "GM"]


def frame(d):
    c = d["close"].to_numpy()
    y = np.abs(np.diff(c))
    a14 = atr(d, 14).to_numpy()[:-1]
    a100 = atr(d, 100).to_numpy()[:-1]
    f = pd.DataFrame({"time": d["time"].to_numpy()[1:], "y": y, "FIXED": 1.0, "PCT": c[:-1],
                      "ATR14": a14, "ATR100": a100, "GM": np.sqrt(a14 * a100)})
    return f.dropna().reset_index(drop=True)


def score(f, quarterly):
    n = len(f)
    cal = f.iloc[: n // 4]
    oos = f.iloc[n // 4:].copy()
    if quarterly:
        q = pd.to_datetime(oos.time, unit="ms", utc=True).dt.tz_localize(None).dt.to_period("Q")
        oos["blk"] = q.astype(str).to_numpy()
        cnt = oos.groupby("blk").size()
        keep = cnt[cnt >= 0.5 * cnt.median()].index
        oos = oos[oos.blk.isin(keep)]
    else:
        oos["blk"] = np.repeat(np.arange(4), int(np.ceil(len(oos) / 4)))[: len(oos)]
    res = {}
    for nm in NORMS:
        k = np.quantile(cal.y / cal[nm], 0.90)
        e = oos.groupby("blk").apply(lambda g: float(np.mean(g.y > k * g[nm])), include_groups=False)
        res[nm] = (float(np.mean(np.abs(e - 0.10))), float(e.min()), float(e.max()), len(e))
    return res


SETS = [("NQL", "1h", True, None), ("BTC", "1h", True, "2016-01-01"), ("ES", "1h", False, None),
        ("NQ", "1h", False, None), ("SI", "1h", False, None), ("CL", "1h", False, None),
        ("EURUSD_D", "1D", True, None), ("SPX", "1D", True, None), ("GOOG", "1D", True, None)]
lines = ["T2 normaliser stability: score = mean |OOS block exceedance - 10%| (lower is better); [min,max] block exceedance",
         ""]
win_fixed, win_pct, table = 0, 0, []
for sid, tf, qtr, start in SETS:
    d = ad.load(sid, tf, clean=True, start=start)
    f = frame(d)
    r = score(f, qtr)
    best = min(r, key=lambda k: r[k][0])
    a = min(r["ATR14"][0], r["GM"][0])
    win_fixed += a < r["FIXED"][0]
    win_pct += a < r["PCT"][0]
    row = {"id": sid, "tf": tf, "n": len(f), "blocks": r["ATR14"][3], "best": best}
    row.update({nm: r[nm][0] for nm in NORMS})
    table.append(row)
    lines.append(f"{sid:9s} {tf:3s} n={len(f):6d} blocks={r['ATR14'][3]:3d} best={best:6s} | " +
                 " ".join(f"{nm}:{r[nm][0]*100:5.2f}pp[{r[nm][1]*100:4.1f},{r[nm][2]*100:4.1f}]" for nm in NORMS))
lines.append("")
lines.append(f"P2.1 ATR14-or-GM beats FIXED on {win_fixed}/9 (need 9/9) and PCT on {win_pct}/9 (need >= 6): "
             f"{'PASS' if (win_fixed == 9 and win_pct >= 6) else 'FAIL'}")
pd.DataFrame(table).to_csv(f"{OUT}/t2_scores.csv", index=False)

# P2.2 cross-instrument universal k (common window 2026-01-20..2026-04-15)
ids = [k for k, v in ad.catalog()["datasets"].items() if v.get("asset_class") == "futures" and "1h" in v.get("files", {})
       and k not in ("NQL", "MNQ_SK", "MES_SK", "MGC_SK", "SIL_SK")]
fr = []
for sid in ids:
    if class_of(sid) == "micro/mini":
        continue
    try:
        d = ad.load(sid, "1h", clean=True, start="2025-12-01", end="2026-04-15 23:59")
    except Exception:
        continue
    f = frame(d)
    f = f[f.time >= pd.Timestamp("2026-01-20", tz="UTC").value // 10**6]
    if len(f) < 300:
        continue
    f["id"] = sid
    fr.append(f)
P = pd.concat(fr, ignore_index=True)
lines.append(f"\nP2.2 cross-instrument (1h, 2026-01-20..04-15; ATR100 warmed from 2025-12-01 where data exist): roots={P.id.nunique()}")
shares = {}
for nm in ["PCT", "ATR14", "ATR100", "GM"]:
    k = np.quantile(P.y / P[nm], 0.90)
    e = P.groupby("id").apply(lambda g: float(np.mean(g.y > k * g[nm])), include_groups=False)
    shares[nm] = float(((e >= 0.05) & (e <= 0.15)).mean())
    lines.append(f"  {nm:6s} universal k={k:.4g}: share of roots with exceedance in [5%,15%] = {shares[nm]:.0%}; "
                 f"exceedance range {e.min():.1%}..{e.max():.1%} (min {e.idxmin()}, max {e.idxmax()}); IQR {e.quantile(.25):.1%}-{e.quantile(.75):.1%}")
lines.append(f"P2.2 ATR14 >= 90% and PCT < 50%: {'PASS' if shares['ATR14'] >= 0.9 and shares['PCT'] < 0.5 else 'FAIL'}")
write("t2_normalisers.txt", "\n".join(lines))
