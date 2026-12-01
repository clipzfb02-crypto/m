"""T5: ES - SPX basis vs time to expiry (PREREG T5, P5.1, P5.2). Implied annual carry (r - q) per contract segment."""
import numpy as np
import pandas as pd
from k4lib import ad, write, OUT

es = ad.load("ES", "1h", clean=True)
t = pd.to_datetime(es.time, unit="ms", utc=True).dt.tz_convert("America/New_York")
es = es.assign(ny=t)
e15 = es[(es.ny.dt.hour == 15) & (es.ny.dt.minute == 0)].copy()     # bar 15:00-16:00 NY, close at 16:00
e15["date"] = e15.ny.dt.date
spx = ad.load("SPX", "1D", clean=True)
spx["date"] = pd.to_datetime(spx.time, unit="ms", utc=True).dt.tz_convert("America/New_York").dt.date
m = e15.merge(spx[["date", "close"]].rename(columns={"close": "spx"}), on="date")
m["basis"] = m.close - m.spx
m["bS"] = m.basis / m.spx
# segments: confirmed vendor switches (meta rolls) and contract expiries (3rd Fridays)
rolls = [pd.Timestamp(r["time"]).tz_convert("America/New_York") for r in ad.meta("ES")["rolls"] if r["status"] == "confirmed"]
bounds = [pd.Timestamp("2025-03-01", tz="America/New_York")] + rolls + [pd.Timestamp("2026-12-31", tz="America/New_York")]
expiry = ["2025-06-20", "2025-09-19", "2025-12-19", "2026-03-20", "2026-06-19"]
assert len(expiry) == len(bounds) - 1, (len(expiry), len(bounds))
seg = np.full(len(m), -1)
for i in range(len(bounds) - 1):
    seg[(m.ny >= bounds[i]) & (m.ny < bounds[i + 1])] = i
m["seg"] = seg
m["exp"] = [pd.Timestamp(expiry[s]) for s in seg]
m["tau"] = (m.exp - pd.to_datetime(m.date)).dt.days / 365.0
lines = ["T5 ES(16:00 NY close of the 15:00 1h bar) - SPX daily close; per vendor contract segment", ""]
rows, allres, ok = [], [], True
for s, g in m.groupby("seg"):
    if len(g) < 20:
        lines.append(f"segment {s} (exp {expiry[s]}): n={len(g)} < 20, skipped")
        continue
    X = np.c_[np.ones(len(g)), g.tau]
    beta, *_ = np.linalg.lstsq(X, g.bS.to_numpy(), rcond=None)
    res = g.bS.to_numpy() - X @ beta
    r2 = 1 - res.var() / g.bS.var()
    se = np.sqrt(res.var(ddof=2) / ((g.tau - g.tau.mean()) ** 2).sum())
    impl = beta[1]
    good = (impl > 0) and (0.01 <= impl <= 0.05)
    ok &= good
    allres.append(res)
    rows.append({"segment": s, "expiry": expiry[s], "n_days": len(g), "from": str(g.date.min()), "to": str(g.date.max()),
                 "tau_range_days": f"{g.tau.min()*365:.0f}-{g.tau.max()*365:.0f}", "implied_r_minus_q_%": impl * 100,
                 "se_%": se * 100, "intercept_bp": beta[0] * 1e4, "R2": r2, "basis_pts_median": g.basis.median(),
                 "resid_sd_bp": res.std() * 1e4})
R = pd.DataFrame(rows)
lines.append(R.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
pooled_res = np.concatenate(allres)
mm = m[m.seg.isin(R.segment)]
within_r2 = 1 - pooled_res.var() / (mm.bS - mm.groupby("seg").bS.transform("mean")).var()
lines.append(f"\nP5.1 slope > 0 and implied (r-q) in [1%,5%] in every segment with >= 20 days: {'PASS' if ok else 'FAIL'}")
lines.append(f"P5.2 pooled within-segment R^2 = {within_r2:.3f} (need >= 0.5): {'PASS' if within_r2 >= 0.5 else 'FAIL'}")
lines.append(f"Descriptive: median |daily change of basis| = {m.basis.diff().abs().median():.2f} pts; days n={len(m)}")
m[["date", "close", "spx", "basis", "bS", "seg", "tau"]].to_csv(f"{OUT}/t5_basis_daily.csv", index=False)
# roll steps in ATR1h units (confirmed tables)
lines.append("\nConfirmed vendor roll steps (loader roll table) and their size in 1h ATR14 at the switch:")
for root in ["ES", "NQ", "CL", "SI"]:
    d = ad.load(root, "1h", clean=True)
    from k4lib import atr
    a = atr(d)
    for r in ad.meta(root).get("rolls", []):
        if r.get("status") != "confirmed":
            continue
        tt = pd.Timestamp(r["time"]).value // 10**6
        i = int(np.searchsorted(d.time.to_numpy(), tt))
        av = a.iloc[max(i - 1, 0)]
        px = d.close.iloc[max(i - 1, 0)]
        lines.append(f"  {root} {r['time']}: {r['size_points']:+.3f} pts = {r['size_points']/av:+.2f} ATR1h = {r['size_points']/px*1e4:+.1f} bp; evidence {r.get('evidence')}")
write("t5_carry_basis.txt", "\n".join(lines))
