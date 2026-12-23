"""NY opening-range breakout (9:30-9:45) in the direction of BOTH the DOL and the market structure (sStr).
First qualifying 5m close outside the range per NY day, 9:45 to 12:00, close in the breakout half of its own candle.
Stop: 75% of the way back through the range. Target: 3R from entry (allowed by the brief), else flat at 15:55 NY."""
import numpy as np, pandas as pd
OPTS = {"flat": 955}
def rule(df):
    o, h, l, c = [df[k].values.astype(float) for k in ("open", "high", "low", "close")]
    m = df["min"].values; day = df.ny.dt.normalize().values
    w = (m >= 570) & (m < 585)                                   # the three range bars
    H = pd.Series(np.where(w, h, np.nan)).groupby(day).cummax().groupby(day).ffill().values
    L = pd.Series(np.where(w, l, np.nan)).groupby(day).cummin().groupby(day).ffill().values
    full = pd.Series(w.astype(int)).groupby(day).cumsum().values == 3
    ok = full & (m >= 585) & (m < 720); rg = H - L
    pos = (c - l) / np.maximum(h - l, 1e-9)                      # where the bar closed in its candle
    s = np.where(ok & (c > H) & (c > o) & (pos >= .5), 1, np.where(ok & (c < L) & (c < o) & (pos <= .5), -1, 0))
    stop = np.where(s > 0, H, L) - s * .75 * rg
    r = (c - stop) * s
    tgt = c + s * (3.05 * r + 2)                                 # 3R plus a small allowance for the next open
    q = (s != 0) & (df.dolside.values == s) & (df.sStr.values == s) & (r >= 5)
    q &= pd.Series(q.astype(int)).groupby(day).cumsum().values == 1   # one signal a day
    return np.where(q, s, 0).astype(float), stop, tgt
