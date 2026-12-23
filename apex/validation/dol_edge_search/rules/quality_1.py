"""Long only. The first bar of a new DOL that is a swing/session/prior-period HIGH (buy-side liquidity, kind 0 or 1) above price,
while the trend state is up and the target is at least 30 points away. Target = the DOL, stop = distance / 3.05."""
import numpy as np
OPTS = {}
MINPTS = 30.0
def rule(df):
    c, dol = df["close"].values, df["dol"].values
    dist = dol - c
    m = (df["dolside"].values == 1) & df["dol_new"].values.astype(bool) & np.isin(df["dolTKind"].values, [0, 1]) & (df["trState"].values == 1) & (dist >= MINPTS)
    return np.where(m, 1.0, 0.0), c - dist / 3.05, dol
