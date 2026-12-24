"""POST-HOC, descriptive (written after T4): which months make up each VIX regime, and ES-CL / ES-NQ rho by month.
Run: python -I t7_posthoc_months.py > out/t7_posthoc_months.txt"""
import numpy as np
import pandas as pd
import t4_corr as t4

R = {s: t4.returns(s) for s in ["ES", "NQ", "CL", "BTC"]}
v, q, _ = t4.regimes(R["ES"])
for a, b in [("ES", "CL"), ("ES", "NQ"), ("ES", "BTC")]:
    j = pd.concat([R[a], R[b]], axis=1, join="inner").dropna()
    t = pd.to_datetime(j.index, unit="ms", utc=True).tz_convert("America/New_York")
    j["d"] = pd.to_datetime(t.date)
    j["m"] = t.strftime("%Y-%m")
    j["vix"] = t4.vix_regime_for(j["d"].to_numpy(), v, q)
    print(f"\n{a}-{b}: month | hours LOW/MID/HIGH | rho(month) | ES 1h sd (bp)")
    for m, g in j.groupby("m"):
        c = g.vix.value_counts()
        print(f"  {m} | {c.get('LOW', 0):4d}/{c.get('MID', 0):4d}/{c.get('HIGH', 0):4d} | {np.corrcoef(g[a], g[b])[0, 1]:+.2f} | {g[a].std() * 1e4:.1f}")
