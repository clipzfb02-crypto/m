"""K4 asset classes: shared helpers (causal by construction).

Data come only through apexdata.load(); every normaliser for bar t uses bars <= t-1.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))   # apex/validation/python
import apexdata as ad  # noqa: E402

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

CLASSES = {
    "equity_index": ["ES", "NQ", "YM", "RTY", "NKD"],
    "energy": ["CL", "NG", "HO", "RB"],
    "metals": ["GC", "SI", "HG", "PL"],
    "fx": ["6E", "6B", "6J", "6A", "6C", "6S", "6N", "6M"],
    "rates": ["ZN", "ZB", "ZF", "ZT", "TN", "UB"],
    "grains": ["ZC", "ZS", "ZW", "ZL", "ZM"],
    "livestock": ["HE", "LE"],
    "crypto_fut": ["MBT", "MET"],
}
MICROS = ["MES", "MNQ", "MYM", "M2K", "MGC", "SIL", "MHG", "MCL", "QM", "MNG", "QG", "M6E", "M6B", "M6A", "E7"]
PARENTS = [r for v in CLASSES.values() for r in v]


def class_of(root):
    for k, v in CLASSES.items():
        if root in v:
            return k
    return "micro/mini"


def load(sym, tf, clean=True, **kw):
    return ad.load(sym, tf, clean=clean, **kw)


def meta(sym):
    return ad.meta(sym)


def tick_of(sym):
    t = ad.meta(sym).get("tick")
    return float(t) if t else None


def true_range(df):
    pc = df["close"].shift(1)
    tr = np.maximum(df["high"] - df["low"], np.maximum((df["high"] - pc).abs(), (df["low"] - pc).abs()))
    tr.iloc[0] = df["high"].iloc[0] - df["low"].iloc[0]
    return tr


def rma(x, n):
    """Wilder RMA, seeded with the SMA of the first n values (as Pine ta.rma)."""
    x = np.asarray(x, float)
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.nanmean(x[:n])
    a = 1.0 / n
    for i in range(n, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def atr(df, n=14):
    return pd.Series(rma(true_range(df).to_numpy(), n), index=df.index)


def ny(df):
    return pd.to_datetime(df["time"], unit="ms", utc=True).dt.tz_convert("America/New_York")


def utc(df):
    return pd.to_datetime(df["time"], unit="ms", utc=True)


def block_boot_ratio(a, b, block, n_boot=2000, seed=7):
    """CI of mean(a)/mean(b) with a moving-block bootstrap on aligned index positions (a subset of b's support).
    a, b: 1-d arrays in time order; resamples blocks of the concatenated index space independently."""
    rng = np.random.default_rng(seed)
    a = np.asarray(a, float)
    b = np.asarray(b, float)

    def bs(x):
        n = len(x)
        nb = int(np.ceil(n / block))
        starts = rng.integers(0, max(1, n - block + 1), nb)
        idx = (starts[:, None] + np.arange(block)[None, :]).ravel()[:n]
        return x[idx].mean()

    r = np.array([bs(a) / bs(b) for _ in range(n_boot)])
    return float(np.mean(a) / np.mean(b)), float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))


def write(name, text):
    p = os.path.join(OUT, name)
    with open(p, "w") as f:
        f.write(text)
    print(text)
    return p
