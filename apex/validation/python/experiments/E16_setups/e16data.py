"""E16_setups data layer: loaders, integrity guards, segmentation, sessions and costs.

Standalone: apex/validation/python/apexdata.py does not exist (checked 2026-11-28), so this follows the
E2 / E4 / E12 conventions and cites them.

Every loader returns (df, meta). df is indexed 0..n-1 with columns
  ts      naive bar-OPEN time in America/New_York (BTC: converted from UTC as well, for session buckets)
  open, high, low, close, volume
  sday    trading-day label (futures: ET date of ts + 6 h, Globex opens 18:00 ET; BTC: UTC date)
  seg     segment id; a new segment starts at a guard bar or a data hole (state is reset per segment)
  gap_h   hours since the previous bar
  flat_before  True if the NEXT bar starts after a gap > 4 h or a new segment (trades are flattened at this
               bar's close: calendar-known weekend / holiday closures, or a data break)
meta: name, sym, tf, tick, cost_rt (BASE round trip, price units; pct=True -> fraction of price),
      cost_rt_stress, pct
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
NQ1M = SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv"
CME = SP + "/brief/study/amt_data/cme/"
BTC = SP + "/brief/study/classic_tools/btc_1h.csv"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")

# Roll reopen bars of the unadjusted CME equity-index 1h files (UTC); E2 A6 / E12 A6.
ROLL_UTC = ["2025-06-08 22:00", "2025-09-01 00:00", "2025-12-14 23:00", "2026-03-15 22:00"]

# E12 A3 cost model. BASE round trip (price units) and STRESS (spread x2, slip 1.5 ticks per side).
# tick, tick_value, commission per side (USD), spread RT (ticks), slip per side (ticks)
_SPEC = {
    "ES": (0.25, 12.50, 2.88, 1.00, 0.5),
    "NQ": (0.25, 5.00, 2.88, 1.50, 0.5),
    "YM": (1.00, 5.00, 2.88, 1.00, 0.5),
    "RTY": (0.10, 5.00, 2.88, 1.25, 0.5),
    "GC": (0.10, 10.00, 3.15, 1.50, 0.5),
    "CL": (0.01, 10.00, 3.00, 1.00, 0.5),
}


def cost_model(sym):
    if sym == "BTC":
        return dict(tick=0.01, cost_rt=0.00125, cost_rt_stress=0.0017, pct=True)
    tick, tv, comm, spr, slip = _SPEC[sym]
    base = spr + 2 * slip + 2 * comm / tv
    stress = 2 * spr + 2 * 1.5 + 2 * comm / tv
    return dict(tick=tick, cost_rt=base * tick, cost_rt_stress=stress * tick, pct=False)


def _resample(d, rule):
    r = d.set_index("ts").resample(rule, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna(
        subset=["open"])
    return r.reset_index()


def inout_stale_mask(o, h, l, c):
    """E2 guard_v2 (a)+(b): bars from another contract month interleaved ('in-out': the open gap into the bar
    and the gap out of it are both > 2.5 median ranges with opposite signs) and stale bars (range < 0.15 median
    range followed by a > 2 median-range gap). The bar and the next bar are marked."""
    med = np.median(h - l)
    g1 = np.r_[np.nan, o[1:] - c[:-1]] / med
    g2 = np.r_[o[1:] - c[:-1], np.nan] / med
    inout = (np.abs(g1) > 2.5) & (np.abs(g2) > 2.5) & (np.sign(g1) != np.sign(g2))
    stale = ((h - l) < 0.15 * med) & (np.abs(np.nan_to_num(g2)) > 2.0)
    m = inout | stale
    return m | np.r_[False, m[:-1]], inout, stale


def _finish(d, name, sym, tf, futures, guard=None, hole_h=100.0):
    d = d.reset_index(drop=True)
    if futures:
        d["sday"] = (d.ts + pd.Timedelta(hours=6)).dt.normalize()
    else:
        d["sday"] = d["ts_utc"].dt.normalize()
    tsrc = d["ts_utc"] if "ts_utc" in d.columns else d["ts"]
    d["gap_h"] = tsrc.diff().dt.total_seconds().fillna(0).values / 3600.0
    if guard is None:
        guard = np.zeros(len(d), bool)
    newseg = guard | (d.gap_h.values > hole_h)
    newseg[0] = True
    d["guard"] = guard
    d["seg"] = np.cumsum(newseg) - 1
    nxt_gap = np.r_[d.gap_h.values[1:], np.inf]
    nxt_new = np.r_[newseg[1:], True]
    d["flat_before"] = (nxt_gap > 4.0) | nxt_new
    meta = dict(name=name, sym=sym, tf=tf)
    meta.update(cost_model(sym))
    return d, meta


_NQ1M = {}


def load_nq1m():
    if "d" not in _NQ1M:
        d = pd.read_csv(NQ1M, usecols=[0, 1, 2, 3, 4, 5])
        d.columns = ["ts", "open", "high", "low", "close", "volume"]
        # ET bar-END stamps (first bar 18:01) -> bar-open time (E2 A1, E6 A.1)
        d["ts"] = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
        _NQ1M["d"] = d
    return _NQ1M["d"]


def load_nql(tf):
    d = load_nq1m()
    r = _resample(d, {"5m": "5min", "15m": "15min", "1h": "1h"}[tf])
    return _finish(r, f"NQL_{tf}", "NQ", tf, True)


def _read_cme(sym, kind):
    f = sorted(glob.glob(CME + f"{sym}/{sym}_{kind}_*.csv"))[0]
    d = pd.read_csv(f)
    t_utc = pd.to_datetime(d.datetime)
    d["ts_utc"] = t_utc
    d["ts"] = t_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    return d[["ts", "ts_utc", "open", "high", "low", "close", "volume"]].copy()


def load_cme1h(sym):
    d = _read_cme(sym, "1h")
    o, h, l, c = (d[k].values.astype(float) for k in ("open", "high", "low", "close"))
    guard, _, _ = inout_stale_mask(o, h, l, c)
    if sym in ("ES", "NQ", "YM", "RTY"):
        guard = guard | d.ts_utc.isin(set(pd.to_datetime(ROLL_UTC))).values
    if sym == "CL":
        g = np.log(d.open / d.close.shift()).values
        oc = np.log(d.close / d.open).values
        sig = 1.4826 * np.nanmedian(np.abs(oc))
        guard = guard | (np.abs(np.nan_to_num(g)) > 8 * sig)
    return _finish(d, f"{sym}_1h", sym, "1h", True, guard)


def load_cme1m(sym, tf):
    d = _read_cme(sym, "1min")
    r = d.drop(columns=["ts_utc"]).set_index("ts").resample(
        {"5m": "5min", "15m": "15min"}[tf], label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna(
        subset=["open"]).reset_index()
    o, h, l, c = (r[k].values.astype(float) for k in ("open", "high", "low", "close"))
    guard, _, _ = inout_stale_mask(o, h, l, c)
    tu = r.ts.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC")
    if sym in ("ES", "NQ", "YM", "RTY"):
        roll = pd.Timestamp("2026-03-15 22:00", tz="UTC")
        k = int(np.searchsorted(tu.dropna().values, roll.to_datetime64()))
        if 0 < k < len(r):
            guard[k] = True
    if sym in ("CL", "GC"):
        g = np.log(r.open / r.close.shift()).values
        oc = np.log(r.close / r.open).values
        sig = 1.4826 * np.nanmedian(np.abs(oc))
        guard = guard | (np.abs(np.nan_to_num(g)) > 10 * sig)
    return _finish(r, f"{sym}_{tf}", sym, tf, True, guard)


def load_btc():
    d = pd.read_csv(BTC)
    t_utc = pd.to_datetime(d.datetime)
    d["ts_utc"] = t_utc
    d["ts"] = t_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    d = d[["ts", "ts_utc", "open", "high", "low", "close", "volume"]].copy()
    return _finish(d, "BTC_1h", "BTC", "1h", False, None, hole_h=6.0)


def load(name):
    sym, tf = name.split("_")
    if sym == "NQL":
        return load_nql(tf)
    if sym == "BTC":
        return load_btc()
    if tf == "1h":
        return load_cme1h(sym)
    return load_cme1m(sym, tf)


# Primary analysis datasets (decided in the pre-registration). NQ_1h (CME) overlaps NQL_1h in time and is
# excluded from pooling; GC is excluded on every TF (see qc() and the report, section A1).
FAMILIES = {
    "5m": ["NQL_5m", "ES_5m", "NQ_5m", "YM_5m", "RTY_5m", "CL_5m"],
    "15m": ["NQL_15m", "ES_15m", "NQ_15m", "YM_15m", "RTY_15m", "CL_15m"],
    "1h": ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h"],
}


def atr_wilder(h, l, c, n=14):
    tr = np.maximum(h - l, np.maximum(np.abs(h - np.r_[np.nan, c[:-1]]), np.abs(l - np.r_[np.nan, c[:-1]])))
    tr[0] = h[0] - l[0]
    a = np.full(len(tr), np.nan)
    if len(tr) >= n:
        a[n - 1] = tr[:n].mean()
        for i in range(n, len(tr)):
            a[i] = a[i - 1] + (tr[i] - a[i - 1]) / n
    return a, tr


def qc_one(name, df):
    """Structure-only checks (no outcome)."""
    o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    a, tr = atr_wilder(h, l, c)
    gap = np.abs(o - np.r_[np.nan, c[:-1]])
    jb = (gap > 4 * np.r_[np.nan, a[:-1]]) & (np.abs(np.r_[o[1:] - c[:-1], np.nan]) > 4 * a) & \
         (np.sign(o - np.r_[np.nan, c[:-1]]) != np.sign(np.r_[o[1:] - c[:-1], np.nan]))
    _, inout, stale = inout_stale_mask(o, h, l, c)
    bad_ohlc = int(((h < np.maximum(o, c)) | (l > np.minimum(o, c))).sum())
    return dict(
        name=name, n=len(df), start=str(df.ts.iloc[0]), end=str(df.ts.iloc[-1]),
        dup_ts=int(df.ts.duplicated().sum()), bad_ohlc=int(bad_ohlc),
        zero_vol_share=float((df.volume.values <= 0).mean()),
        gaps_gt4h=int((df.gap_h > 4).sum()), holes_gt50h=int((df.gap_h > 50).sum()),
        max_gap_h=float(df.gap_h.max()),
        jump_and_back_4atr=int(np.nansum(jb)), inout=int(inout.sum()), stale=int(stale.sum()),
        guard_bars=int(df.guard.sum()), segments=int(df.seg.max() + 1),
        seg_min_bars=int(df.groupby("seg").size().min()),
        flat_before=int(df.flat_before.sum()),
    )


def qc():
    rows = []
    names = ["NQL_5m", "NQL_15m", "NQL_1h", "ES_1h", "NQ_1h", "YM_1h", "RTY_1h", "CL_1h", "GC_1h", "BTC_1h"]
    for s in ["ES", "NQ", "YM", "RTY", "CL", "GC"]:
        names += [f"{s}_5m", f"{s}_15m"]
    for nm in names:
        if nm == "GC_1h":
            d = _read_cme("GC", "1h")
            d, m = _finish(d, "GC_1h", "GC", "1h", True, None)
        else:
            d, m = load(nm)
        r = qc_one(nm, d)
        r["cost_rt"] = m["cost_rt"]
        rows.append(r)
        print(json.dumps(r))
    # roll check on the 2026 1-minute files: open gap at the 2026-03-15 roll vs median bar range
    extra = {}
    for s in ["ES", "NQ", "YM", "RTY"]:
        d = _read_cme(s, "1min")
        k = int(np.searchsorted(d.ts_utc.values, np.datetime64("2026-03-15T22:00")))
        g = float(d.open.iloc[k] - d.close.iloc[k - 1])
        med = float(np.median(d.high - d.low))
        h1 = _read_cme(s, "1h")
        k1 = int(np.searchsorted(h1.ts_utc.values, np.datetime64("2026-03-15T22:00")))
        g1 = float(h1.open.iloc[k1] - h1.close.iloc[k1 - 1])
        # level check: same timestamp close in 1m vs 1h (does the 1m file follow the same contract?)
        extra[s] = dict(roll_gap_1m=g, med_range_1m=med, roll_gap_1h=g1, ts_1m=str(d.ts_utc.iloc[k]))
    print(json.dumps(extra))
    with open(os.path.join(OUT, "qc_data.json"), "w") as f:
        json.dump(dict(rows=rows, roll_check_1m=extra), f, indent=1)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "qc":
        qc()
