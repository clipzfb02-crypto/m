"""K5 shared helpers: causal loading with New York clock fields, range/return measures, bootstrap."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))  # apex/validation/python
import apexdata as ad  # noqa: E402

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
NY = "America/New_York"

S1 = ("NQL", "2022-12-27", "2025-12-11")
S2_SYMS = ["ES", "NQ", "YM", "RTY", "CL", "GC", "SI", "HG", "ZN", "ZT", "ZB", "6E", "6J", "HO", "RB"]
S2_RANGE = ("2026-01-20", "2026-04-15")
S3 = ("BTC", "2023-01-01", "2025-12-11")


def load_1m(sym, start=None, end=None, clean=True):
    """1m bars with NY clock fields. Uses apexdata.load(clean=True), which drops off-contract, excluded and stale bars."""
    d = ad.load(sym, "1m", clean=clean)
    t = pd.to_datetime(d["time"], unit="ms", utc=True)
    ny = t.dt.tz_convert(NY)
    d = d.assign(t_utc=t, ny=ny)
    if start is not None:
        d = d[d.ny.dt.date >= pd.Timestamp(start).date()]
    if end is not None:
        d = d[d.ny.dt.date <= pd.Timestamp(end).date()]
    d = d.reset_index(drop=True)
    d["date"] = pd.to_datetime(d.ny.dt.date)
    d["mod"] = d.ny.dt.hour * 60 + d.ny.dt.minute          # NY minute of day of the bar OPEN
    d["wd"] = d.ny.dt.dayofweek
    hi, lo = d.high.astype(float).values, d.low.astype(float).values
    with np.errstate(divide="ignore", invalid="ignore"):
        g = np.log(hi / lo)
    d["g"] = np.where(np.isfinite(g) & (g >= 0), g, np.nan)
    c = d.close.astype(float).values
    prev_ok = np.r_[False, np.diff(d["time"].values) == 60_000]
    r = np.full(len(d), np.nan)
    r[1:] = np.log(c[1:] / c[:-1])
    r[~prev_ok] = np.nan
    d["r"] = r
    return d


def load_1h(sym, start=None, end=None):
    if sym in ("GC", "ZN", "6E", "YM", "RTY"):
        d = ad.load(sym, "1h", clean=True)   # rebuilt from cleaned 1m by the data lab
    else:
        d = ad.load(sym, "1h", clean=True)
    t = pd.to_datetime(d["time"], unit="ms", utc=True)
    d = d.assign(t_utc=t, ny=t.dt.tz_convert(NY))
    if start is not None:
        d = d[d.t_utc >= pd.Timestamp(start, tz="UTC")]
    if end is not None:
        d = d[d.t_utc <= pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)]
    return d.reset_index(drop=True)


def pivot_minutes(d, col, mods=None, weekdays_only=True):
    """day x minute-of-day matrix of `col` (NaN where the bar is missing)."""
    x = d[d.wd < 5] if weekdays_only else d
    if mods is not None:
        x = x[x["mod"].isin(mods)]
    return x.pivot_table(index="date", columns="mod", values=col, aggfunc="first")


def boot_ci(stat_fn, n_items, B=1000, seed=7, alpha=0.05):
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(B):
        idx = rng.integers(0, n_items, n_items)
        vals.append(stat_fn(idx))
    vals = np.asarray(vals, float)
    vals = vals[np.isfinite(vals)]
    if len(vals) < 10:
        return np.nan, np.nan
    return np.percentile(vals, 100 * alpha / 2), np.percentile(vals, 100 * (1 - alpha / 2))


def fmt(x, nd=2):
    return "nan" if x is None or not np.isfinite(x) else f"{x:.{nd}f}"


def hhmm(m):
    return f"{int(m) // 60:02d}:{int(m) % 60:02d}"


def mod_of(hm):
    h, m = hm.split(":")
    return int(h) * 60 + int(m)
