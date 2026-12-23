"""Fresh DOL (age 0-1 bars) at least 40 points away, on the side of the 4-hour trend
(960-bar EMA = 20 four-hour bars: close beyond it and it moved that way over 48 bars),
entered while price is in a small pullback (close on the far side of the 20-bar EMA).
Stop = distance / 3.05, target = the DOL."""
import numpy as np
OPTS = {}
def rule(df):
    c = df["close"]; d = df["dolside"].values.astype(float); C = c.values
    slow = c.ewm(span=960, adjust=False).mean(); fast = c.ewm(span=20, adjust=False).mean().values
    prev = slow.shift(48)
    trend = np.where((c > slow) & (slow > prev), 1, np.where((c < slow) & (slow < prev), -1, 0))
    dist = (df["dol"].values - C) * d
    ok = (d != 0) & (trend == d) & (dist >= 40) & (df["dol_age"].values <= 1) & ((C - fast) * d < 0)
    return np.where(ok, d, 0.0), C - d * dist / 3.05, df["dol"].values
