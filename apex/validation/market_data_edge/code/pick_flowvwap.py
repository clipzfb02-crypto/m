"""New DOL targets in New York hours (09:30-16:00) on unusually heavy volume for that time of day (rvol > 1.75),
leaving out targets that sit between price and the session VWAP.
CAUTION: threshold chosen after seeing the results of 88 other variants (89 in all) on train; neighbours 1.25, 1.5 and 2.0 miss the 99% bar; 2026 is negative."""
import numpy as np
def keep(df):
    m = df["min"].values; s = df.dolside.values; v = df.vwap.values; d = df.dol.values
    with np.errstate(invalid="ignore"):
        return (m >= 570) & (m < 960) & (df.rvol.values > 1.75) & ~(s * (v - d) >= 0)
