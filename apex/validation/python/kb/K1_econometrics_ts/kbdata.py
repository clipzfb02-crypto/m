"""K1 econometrics/time-series: shared data loading (causal, documented).

All timestamps in the raw CME files are UTC (verified by E1). BTC 1h is UTC.
"""
import os
import numpy as np
import pandas as pd

S = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study"
CME = os.path.join(S, "amt_data", "cme")
BTC = os.path.join(S, "classic_tools", "btc_1h.csv")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

SYM_1H = ["NQ", "ES", "YM", "RTY", "CL", "BTC"]      # GC 1h excluded (interleaved contracts)
SYM_5M = ["NQ", "ES", "YM", "RTY", "CL", "GC"]


def _read(path):
    df = pd.read_csv(path)
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
    df = df.drop_duplicates("datetime").sort_values("datetime").set_index("datetime")
    return df[["open", "high", "low", "close", "volume"]].astype(float)


def _find(sym, tag):
    d = os.path.join(CME, sym)
    for f in sorted(os.listdir(d)):
        if f.startswith(f"{sym}_{tag}_"):
            return os.path.join(d, f)
    raise FileNotFoundError(sym + tag)


def load_1h(sym):
    if sym == "BTC":
        return _read(BTC)
    if sym == "GC":
        raise ValueError("GC 1h is excluded (interleaved contract months)")
    return _read(_find(sym, "1h"))


def load_1m(sym):
    return _read(_find(sym, "1min"))


def load_5m(sym, with_rv=True):
    """5-minute UTC left-labelled bins from 1-minute bars; empty bins skipped.
    rv1m = sum of squared 1-minute close-to-close log returns whose END minute lies in the bin."""
    m = load_1m(sym)
    g = m.resample("5min", label="left", closed="left")
    df = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                       "close": g["close"].last(), "volume": g["volume"].sum()}).dropna(subset=["close"])
    if with_rv:
        r1 = np.log(m["close"]).diff()
        rv = (r1 ** 2).resample("5min", label="left", closed="left").sum()
        df["rv1m"] = rv.reindex(df.index).fillna(0.0)
    return df


def add_returns(df):
    df = df.copy()
    df["r"] = np.log(df["close"]).diff()
    return df.dropna(subset=["r"])


def ny_time(idx):
    return idx.tz_convert("America/New_York")


def cme_day(idx):
    """CME trading day label: the session starting 18:00 New York belongs to the next calendar date."""
    ny = ny_time(idx)
    d = (ny + pd.Timedelta(hours=6)).normalize()
    return pd.Index(d.date)


def daily_rv(sym):
    df = add_returns(load_1h(sym))
    if sym == "BTC":
        key = pd.Index(df.index.date)
    else:
        key = cme_day(df.index)
    rv = (df["r"] ** 2).groupby(key).sum()
    cnt = df["r"].groupby(key).count()
    rv = rv[cnt >= (20 if sym == "BTC" else 15)]  # drop partial days
    return rv


def wilder_atr(df, n=14):
    pc = df["close"].shift(1)
    tr = np.maximum(df["high"] - df["low"], np.maximum((df["high"] - pc).abs(), (df["low"] - pc).abs()))
    tr.iloc[0] = df["high"].iloc[0] - df["low"].iloc[0]
    return tr.ewm(alpha=1.0 / n, adjust=False).mean()


def tod_bucket(idx, minutes):
    ny = ny_time(idx)
    return (ny.hour * 60 + ny.minute) // minutes


def nw_se_mean(d, lag):
    """Newey-West (Bartlett) HAC standard error of the mean of d."""
    d = np.asarray(d, float)
    d = d[np.isfinite(d)]
    n = len(d)
    u = d - d.mean()
    s = u @ u / n
    for k in range(1, lag + 1):
        w = 1.0 - k / (lag + 1.0)
        s += 2 * w * (u[k:] @ u[:-k]) / n
    return np.sqrt(max(s, 1e-300) / n)


def dm_test(l1, l2, lag):
    """Diebold-Mariano on loss differential l1 - l2 (negative mean => model 1 better). Returns (mean, t, n)."""
    d = np.asarray(l1) - np.asarray(l2)
    d = d[np.isfinite(d)]
    se = nw_se_mean(d, max(1, lag))
    return d.mean(), d.mean() / se, len(d)
