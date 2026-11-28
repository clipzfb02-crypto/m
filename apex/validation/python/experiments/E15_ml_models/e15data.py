"""E15_ml_models data layer.

Builds on the E2 loaders (apexdata.py does not exist in the repo): reuses E2's NQ 1-min source, its roll list
and its guard-v2 detector for interleaved / stale bars in the CME equity-index 1h files.

Every loader returns (df, meta). df is indexed 0..n-1 with columns
  ts      naive bar-open time on the clock used for sessions (America/New_York for every dataset, BTC included)
  open, high, low, close, volume
  bad     bool: the bar is a roll bar / data defect; no decision row is taken on it and no label window may contain it
  seg     int: segment id; a new segment starts after a hole (> 80 h CME, > 3 h BTC) and at every roll bar
  sess    session day (CME: ET date of ts + 6 h, Globex day starting 18:00 ET; BTC: UTC calendar date)
Prices of the CME 1h files are Panama-adjusted at the roll bars (the reopen gap is subtracted from all earlier
prices), so features are continuous across rolls. The NQ 1-min source is already back-adjusted.
meta: name, sym, tf, tick, cost_side (price units, or fraction of price when pct), pct, bars_per_day.
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

os.environ.setdefault("E2_GUARD", "2")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "E2_signals"))
import e2data  # noqa: E402

SP = e2data.SP
CME = e2data.CME
ROLL_UTC = pd.to_datetime(e2data.ROLL_UTC)

COST = e2data.COST  # per side: 1 tick slippage + $2.50 commission, in points


def meta_for(sym, tf):
    bpd = {"5m": 276, "15m": 92, "1h": 23}[tf] if sym != "BTC" else 24
    if sym == "BTC":
        return dict(name=f"BTC_{tf}", sym=sym, tf=tf, tick=0.01, pct=True, cost_side=0.0005, bars_per_day=bpd)
    c = COST[sym]
    return dict(name=None, sym=sym, tf=tf, tick=c["tick"], pct=False, cost_side=c["tick"] + c["comm_pts"],
                bars_per_day=bpd)


def _segments(ts, bad_roll, max_gap_h):
    gap = np.r_[0.0, np.diff(ts.values).astype("timedelta64[s]").astype(float) / 3600.0]
    newseg = (gap > max_gap_h) | bad_roll
    return np.cumsum(newseg).astype(int)


def _finish(d, futures):
    d = d.reset_index(drop=True)
    if futures:
        d["sess"] = (d.ts + pd.Timedelta(hours=6)).dt.normalize()
    return d


def _panama(d, roll_idx):
    """Subtract the reopen gap at each roll bar from all earlier prices (causal in the sense that the gap is known
    at the roll bar; only absolute price levels before it shift, every distance/difference feature is invariant)."""
    adj = np.zeros(len(d))
    for i in sorted(roll_idx):
        if i <= 0:
            continue
        g = d.open.values[i] - d.close.values[i - 1]
        adj[:i] += g
    for k in ("open", "high", "low", "close"):
        d[k] = d[k].values + adj
    return d


def load_nql(tf):
    """NQ 1-min 2022-12 .. 2025-12, back-adjusted, ET bar-close labels shifted -1 min (E2 A1)."""
    d0 = pd.read_csv(e2data.NQ1M, usecols=[0, 1, 2, 3, 4, 5])
    d0.columns = ["ts", "open", "high", "low", "close", "volume"]
    d0["ts"] = pd.to_datetime(d0.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
    rule = {"5m": "5min", "15m": "15min", "1h": "1h"}[tf]
    r = d0.set_index("ts").resample(rule, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna().reset_index()
    r["bad"] = False
    r["seg"] = _segments(r.ts, np.zeros(len(r), bool), 80.0)
    m = meta_for("NQ", tf)
    m["name"] = f"NQL_{tf}"
    return _finish(r, True), m


def load_cme1h(sym):
    f = glob.glob(CME + f"{sym}/{sym}_1h_*.csv")[0]
    d = pd.read_csv(f)
    t_utc = pd.to_datetime(d.datetime)
    d["ts"] = t_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    d = d[["ts", "open", "high", "low", "close", "volume"]].copy().reset_index(drop=True)
    roll = np.zeros(len(d), bool)
    bad = np.zeros(len(d), bool)
    if sym in ("ES", "YM", "RTY", "NQ"):
        roll = t_utc.isin(set(ROLL_UTC)).values
        bad = roll | e2data.guard_v2_extra(d[["ts", "open", "high", "low", "close"]].copy(), t_utc)
        d = _panama(d, np.flatnonzero(roll))
    elif sym == "CL":
        g = np.log(d.open / d.close.shift()).values
        oc = np.log(d.close / d.open).values
        sig = 1.4826 * np.nanmedian(np.abs(oc))
        hole = (t_utc.diff().dt.total_seconds() / 3600.0).values > 50.0
        jump = np.abs(np.nan_to_num(g)) > 8 * sig
        roll = jump & ~hole
        bad = jump | hole
        d = _panama(d, np.flatnonzero(roll))
    d["bad"] = bad
    d["seg"] = _segments(d.ts, roll, 80.0)
    m = meta_for(sym, "1h")
    m["name"] = f"{sym}_1h"
    return _finish(d, True), m


def load_cme5m(sym):
    """CME 1-min 2026-01-20 .. 2026-04-15 resampled to 5m (UTC -> ET). The one equity-index roll in the window
    (2026-03-15 22:00 UTC reopen) is Panama-adjusted and marked bad; a generic open-gap jump guard (> 8 robust sigma
    of 5m open-to-close moves, not at a session reopen) marks other defects."""
    f = glob.glob(CME + f"{sym}/{sym}_1min_*.csv")[0]
    d = pd.read_csv(f)
    t_utc = pd.to_datetime(d.datetime)
    d["ts"] = t_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    r = d.set_index("ts")[["open", "high", "low", "close", "volume"]].resample("5min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna().reset_index()
    tu = r.ts.dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)
    roll = np.zeros(len(r), bool)
    if sym in ("ES", "YM", "RTY", "NQ"):
        rr = pd.Timestamp("2026-03-15 22:00")
        i = int(np.searchsorted(tu.values, np.datetime64(rr)))
        if i < len(r):
            roll[i] = True
    g = np.log(r.open / r.close.shift()).values
    oc = np.log(r.close / r.open).values
    sig = 1.4826 * np.nanmedian(np.abs(oc))
    gap_h = np.r_[0.0, np.diff(r.ts.values).astype("timedelta64[s]").astype(float) / 3600.0]
    jump = (np.abs(np.nan_to_num(g)) > 8 * sig) & (gap_h < 0.5)
    bad = roll | jump
    r = _panama(r, np.flatnonzero(roll))
    r["bad"] = bad
    r["seg"] = _segments(r.ts, roll, 80.0)
    m = meta_for(sym, "5m")
    m["name"] = f"{sym}_5m"
    return _finish(r, True), m


def load_btc():
    d = pd.read_csv(e2data.BTC)
    t_utc = pd.to_datetime(d.datetime)
    d["ts"] = t_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    d = d[["ts", "open", "high", "low", "close", "volume"]].copy().reset_index(drop=True)
    d["bad"] = False
    d["seg"] = _segments(d.ts, np.zeros(len(d), bool), 3.0)
    d["sess"] = t_utc.dt.normalize().values  # UTC calendar day
    return d, meta_for("BTC", "1h")


DATASETS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h",
            "NQL_15m",
            "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
INSTRUMENT = {k: k.split("_")[0].replace("NQL", "NQ") for k in DATASETS}


def load(name):
    sym, tf = name.split("_")
    if sym == "NQL":
        return load_nql(tf)
    if sym == "BTC":
        return load_btc()
    if tf == "1h":
        return load_cme1h(sym)
    return load_cme5m(sym)


def qc_gc():
    """Evidence for excluding GC: count open gaps > 4 ATR that jump and come straight back (two contract months
    interleaved), and the volume of the jumped-to bars relative to the median."""
    out = {}
    for tf, pat in (("1h", "GC_1h_*.csv"), ("1min", "GC_1min_*.csv")):
        d = pd.read_csv(glob.glob(CME + "GC/" + pat)[0])
        o, h, l, c, v = (d[k].values.astype(float) for k in ("open", "high", "low", "close", "volume"))
        tr = np.maximum(h, np.r_[np.nan, c[:-1]]) - np.minimum(l, np.r_[np.nan, c[:-1]])
        atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
        g1 = np.r_[np.nan, o[1:] - c[:-1]]
        g2 = np.r_[o[1:] - c[:-1], np.nan]
        big = np.abs(g1) > 4 * np.r_[np.nan, atr[:-1]]
        back = big & (np.abs(g2) > 4 * np.r_[np.nan, atr[:-1]]) & (np.sign(g1) != np.sign(g2))
        out[tf] = dict(bars=len(d), gaps_gt4atr=int(np.nansum(big)), jump_and_back=int(np.nansum(back)),
                       median_volume=float(np.median(v)),
                       median_volume_jump_and_back_bars=float(np.median(v[back])) if back.any() else None,
                       share_jump_and_back_bars_with_volume_below_5pct_of_median=float(
                           np.mean(v[back] < 0.05 * np.median(v))) if back.any() else None)
    return out


if __name__ == "__main__":
    import json
    rows = []
    for nm in DATASETS:
        d, m = load(nm)
        rows.append(dict(name=nm, bars=len(d), start=str(d.ts.iloc[0]), end=str(d.ts.iloc[-1]),
                         segments=int(d.seg.nunique()), bad=int(d.bad.sum()), zero_vol=int((d.volume <= 0).sum()),
                         sessions=int(d.sess.nunique()), tick=m["tick"], cost_side=m["cost_side"]))
        print(rows[-1], flush=True)
    gc = qc_gc()
    print("GC QC", json.dumps(gc, indent=1))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "qc_data.json"), "w") as f:
        json.dump(dict(datasets=rows, gc=gc), f, indent=1)
