"""E10 extension (section E) shared helpers: data-lab loader and small statistics.

apexdata.load() needs apex/validation/data_catalog.json, which is absent in this checkout (2026-11-30), so the
standardised files are read directly with the same conventions apexdata documents:
  data/<ID>_<tf>.csv.gz : time (UTC epoch ms, bar OPEN), open, high, low, close, volume (NaN = none)
  data/qc/<ID>_<tf>.flags.csv.gz : time, flags (bitmask, non-zero rows only)
The data lab's `clean` rule drops bars flagged off_contract (2), excluded (128) or stale (256).
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402

DATA = "/home/user/m/apex/validation/data/"
F_OFF_CONTRACT, F_LEVEL_SHIFT, F_ZERO_VOL, F_EXCLUDED, F_STALE = 2, 4, 32, 128, 256
CLEAN_DROP = F_OFF_CONTRACT | F_EXCLUDED | F_STALE


def load_lab(sid, tf="1m", clean=True, tz="America/New_York", start_ms=None, end_ms=None):
    """Returns ts (naive local), ts_utc, open..volume, flags; clean drops off-contract/excluded/stale bars."""
    d = pd.read_csv(DATA + f"{sid}_{tf}.csv.gz")
    if start_ms is not None:
        d = d[d.time >= start_ms]
    if end_ms is not None:
        d = d[d.time < end_ms]
    fp = DATA + f"qc/{sid}_{tf}.flags.csv.gz"
    if os.path.exists(fp):
        f = pd.read_csv(fp)
        d = d.merge(f, on="time", how="left")
        d["flags"] = d["flags"].fillna(0).astype(int)
    else:
        d["flags"] = 0
    if clean:
        d = d[(d["flags"] & CLEAN_DROP) == 0]
    t = pd.to_datetime(d.time, unit="ms")
    d["ts_utc"] = t
    d["ts"] = t.dt.tz_localize("UTC").dt.tz_convert(tz).dt.tz_localize(None) if tz != "UTC" else t
    d = d.sort_values("ts").drop_duplicates("ts").reset_index(drop=True)
    return d[["ts", "ts_utc", "open", "high", "low", "close", "volume", "flags"]]


def to_5m_segments(d1, futures=True):
    """1-minute (already cleaned) -> 5m bars; a 5m bar containing a level_shift-flagged minute starts a new segment."""
    d1 = d1.copy()
    d1["ls"] = ((d1["flags"] & F_LEVEL_SHIFT) > 0).astype(int)
    r = d1.set_index("ts").resample("5min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "ls": "max"})
    r = r.dropna(subset=["open"]).reset_index()
    r = L.add_sess(r, futures)
    r["seg"] = np.cumsum(r.ls.values)
    r["blk"] = r.sess.values.astype("datetime64[D]").astype(np.int64)
    return r


def ols(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return b


def r2_oos(y, yhat, ybar_is):
    return 1.0 - np.sum((y - yhat) ** 2) / np.sum((y - ybar_is) ** 2)
