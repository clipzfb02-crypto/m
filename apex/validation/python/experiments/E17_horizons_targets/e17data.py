"""E17 data layer. Reuses the E15 loaders (which reuse the E2 roll list and guard v2) and adds 1-minute loaders.

load(name) -> (df, meta). df indexed 0..n-1 with ts (naive ET bar open), open, high, low, close, volume, bad, seg, sess.
meta: name, sym, tf, family, tick, cost_rt (price units, or fraction of price if pct), pct, minutes, stride.
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "E15_ml_models"))
import e15data as D  # noqa: E402

SP = D.SP
CME = D.CME

# E16 BASE round-trip costs (price units), BTC 12.5 bp
COST_RT = {"ES": 0.615, "NQ": 0.913, "YM": 3.15, "RTY": 0.340, "CL": 0.026, "BTC": 0.00125}
TICK = {"ES": 0.25, "NQ": 0.25, "YM": 1.0, "RTY": 0.1, "CL": 0.01, "BTC": 0.01}
MINUTES = {"1m": 1, "5m": 5, "15m": 15, "1h": 60}

FAMILIES = {
    "1m": ["NQL_1m", "ES_1m", "NQ_1m", "YM_1m", "RTY_1m"],
    "5m": ["NQL_5m", "ES_5m", "NQ_5m", "YM_5m", "RTY_5m"],
    "15m": ["NQL_15m"],
    "1h": ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h"],
}
STYLE = {"1m": "Scalping", "5m": "Day", "15m": "Day", "1h": "Swing"}
PRIMARY = {"1m": "NQL_1m", "5m": "NQL_5m", "15m": "NQL_15m", "1h": "NQL_1h"}


def stride_for(name):
    sym, tf = name.split("_")
    if tf == "1m":
        return 5 if sym == "NQL" else 2
    return 1


def _segments(ts, bad_roll, max_gap_h):
    gap = np.r_[0.0, np.diff(ts.values).astype("timedelta64[s]").astype(float) / 3600.0]
    newseg = (gap > max_gap_h) | bad_roll
    return np.cumsum(newseg).astype(int)


def load_nql_1m():
    d0 = pd.read_csv(D.e2data.NQ1M, usecols=[0, 1, 2, 3, 4, 5])
    d0.columns = ["ts", "open", "high", "low", "close", "volume"]
    d0["ts"] = pd.to_datetime(d0.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
    d0 = d0.sort_values("ts").drop_duplicates("ts").reset_index(drop=True)
    d0["bad"] = False
    d0["seg"] = _segments(d0.ts, np.zeros(len(d0), bool), 80.0)
    d0["sess"] = (d0.ts + pd.Timedelta(hours=6)).dt.normalize()
    return d0


def load_cme_1m(sym):
    """Mirror of e15data.load_cme5m without resampling."""
    f = glob.glob(CME + f"{sym}/{sym}_1min_*.csv")[0]
    d = pd.read_csv(f)
    t_utc = pd.to_datetime(d.datetime)
    d["ts"] = t_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    r = d[["ts", "open", "high", "low", "close", "volume"]].copy().sort_values("ts").drop_duplicates("ts")
    r = r.reset_index(drop=True)
    tu = r.ts.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").dt.tz_localize(None)
    roll = np.zeros(len(r), bool)
    if sym in ("ES", "YM", "RTY", "NQ"):
        rr = np.datetime64(pd.Timestamp("2026-03-15 22:00"))
        i = int(np.searchsorted(tu.values, rr))
        if i < len(r):
            roll[i] = True
    g = np.log(r.open / r.close.shift()).values
    oc = np.log(r.close / r.open).values
    sig = 1.4826 * np.nanmedian(np.abs(oc[oc != 0])) if np.any(oc != 0) else 1e-9
    gap_h = np.r_[0.0, np.diff(r.ts.values).astype("timedelta64[s]").astype(float) / 3600.0]
    jump = (np.abs(np.nan_to_num(g)) > 8 * sig) & (gap_h < 0.5)
    bad = roll | jump
    r = D._panama(r, np.flatnonzero(roll))
    r["bad"] = bad
    r["seg"] = _segments(r.ts, roll, 80.0)
    r["sess"] = (r.ts + pd.Timedelta(hours=6)).dt.normalize()
    return r


def load(name):
    sym, tf = name.split("_")
    if tf == "1m":
        df = load_nql_1m() if sym == "NQL" else load_cme_1m(sym)
    else:
        df, _ = D.load(name)
        if "sess" not in df:
            df["sess"] = (df.ts + pd.Timedelta(hours=6)).dt.normalize()
    rsym = "NQ" if sym == "NQL" else sym
    fam = tf
    meta = dict(name=name, sym=rsym, tf=tf, family=fam, tick=TICK[rsym], cost_rt=COST_RT[rsym],
                pct=(rsym == "BTC"), minutes=MINUTES[tf], stride=stride_for(name))
    df = df.reset_index(drop=True)
    for k in ("open", "high", "low", "close"):
        df[k] = df[k].astype(float)
    return df, meta
