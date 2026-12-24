"""E8_session_time data layer.

apexdata.py does not exist in the repo, so this module reuses the E2/E15 loaders (roll list, guard v2, Panama
adjustment) for the CME 1h files and adds 1-minute loaders that keep BOTH clocks:

  ts_et   naive America/New_York bar-OPEN time (DST-aware local clock used for every ET session)
  ts_utc  naive UTC bar-open time (the true instant; used for UTC/home-timezone sessions and DST classification)
  open, high, low, close, volume
  bad     bool: roll bar / data defect (no decision row on it; no outcome window may contain it)
  seg     int: segment id (new segment after a hole > 80 h, and at every roll bar)
  tday    trading day (CME/FX: ET date of ts_et + 6 h = Globex day starting 18:00 ET; BTC: UTC date)

Timezone evidence (verified in this experiment, see out/qc_data.txt):
- CME amt_data 1min/1h and smt_data FX 1min: UTC bar-open labels (ES volume spike at 14:30 UTC before and 13:30 UTC
  after the 2026-03-08 US DST change = 09:30 ET bar).
- NQL (Dataset_NQ_1min_2022_2025.csv): America/New_York bar-CLOSE labels (spike at the 09:31 label in summer and
  winter), shifted -1 min to bar-open. DST changes fall inside the weekend close, so no ambiguous minutes exist.
- BTC 1h: UTC bar-open.
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "E15_ml_models"))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import e15data as E15  # noqa: E402

SP = E15.SP
CME = E15.CME
FX = SP + "/brief/study/smt_data/cme/"
NQ1M = E15.e2data.NQ1M
BTC = E15.e2data.BTC
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

TICK = {"ES": 0.25, "NQ": 0.25, "NQL": 0.25, "YM": 1.0, "RTY": 0.1, "CL": 0.01, "GC": 0.1,
        "6E": 0.00005, "6B": 0.0001, "BTC": 0.01}
# RTH (pit / cash) open in ET minutes after midnight, per instrument: the "key open" used for OR and ON.
RTH_OPEN = {"ES": 570, "NQ": 570, "NQL": 570, "YM": 570, "RTY": 570, "CL": 540, "GC": 500, "6E": 500, "6B": 500}
EQ_ROLL_UTC_2026 = pd.Timestamp("2026-03-15 22:00")


def _segments(ts, bad_roll, max_gap_h):
    gap = np.r_[0.0, np.diff(ts.values).astype("timedelta64[s]").astype(float) / 3600.0]
    newseg = (gap > max_gap_h) | bad_roll
    return np.cumsum(newseg).astype(int)


def _panama(d, roll_idx):
    return E15._panama(d, roll_idx)


def _jump_guard(r, k=8.0):
    g = np.log(r.open / r.close.shift()).values
    oc = np.log(r.close / r.open).values
    sig = 1.4826 * np.nanmedian(np.abs(oc[oc != 0])) if np.any(oc != 0) else 1e-9
    gap_h = np.r_[0.0, np.diff(r.ts_utc.values).astype("timedelta64[s]").astype(float) / 3600.0]
    return (np.abs(np.nan_to_num(g)) > k * sig) & (gap_h < 0.5)


def _finish_1m(r, sym, roll):
    r = r.reset_index(drop=True)
    r["bad"] = roll | _jump_guard(r)
    if roll.any():
        r = _panama(r, np.flatnonzero(roll))
    r["seg"] = _segments(r.ts_utc, roll, 80.0)
    r["tday"] = (r.ts_et + pd.Timedelta(hours=6)).dt.normalize()
    r.attrs["sym"] = sym
    r.attrs["tick"] = TICK[sym]
    return r


def load_nql_1m():
    d = pd.read_csv(NQ1M, usecols=[0, 1, 2, 3, 4, 5])
    d.columns = ["ts", "open", "high", "low", "close", "volume"]
    et = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
    d["ts_et"] = et
    d["ts_utc"] = et.dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)
    r = d[["ts_et", "ts_utc", "open", "high", "low", "close", "volume"]].sort_values("ts_utc").drop_duplicates("ts_utc")
    return _finish_1m(r, "NQL", np.zeros(len(r), bool))


def _load_utc_csv(path):
    d = pd.read_csv(path)
    tu = pd.to_datetime(d.datetime)
    d["ts_utc"] = tu
    d["ts_et"] = tu.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    r = d[["ts_et", "ts_utc", "open", "high", "low", "close", "volume"]].sort_values("ts_utc").drop_duplicates("ts_utc")
    return r.reset_index(drop=True)


def gc_repair(r, k=4.0, maxrun=180, tol=0.35, return_pairs=False):
    """Data repair for the GC 1-min file (two contract months interleaved).
    Paired-gap rule: an open gap |O_i - C_{i-1}| > k x the causal local median bar range (240 bars), at a continuous
    time step (<= 5 min), is paired with the next big gap of OPPOSITE sign within `maxrun` bars whose size matches
    (|g_j + g_i| < tol |g_i|). Bars i..j-1 are the other contract month and are DROPPED. Unpaired gaps (real moves)
    are kept. Evidence (out/qc_data.txt): the paired gaps are a constant ~35-point contract spread (IQR 34.8-36.0)
    and the jump-and-back count falls from 104 to 2, the level of the clean index files."""
    o, h, l, c = (r[x].values.astype(float) for x in ("open", "high", "low", "close"))
    tr = np.maximum(h, np.r_[np.nan, c[:-1]]) - np.minimum(l, np.r_[np.nan, c[:-1]])
    sc = pd.Series(tr).rolling(240, min_periods=20).median().values
    a = np.r_[np.nan, sc[:-1]]
    dt = np.r_[np.inf, np.diff(r.ts_utc.values).astype("timedelta64[m]").astype(float)]
    g = np.r_[np.nan, o[1:] - c[:-1]]
    big = (np.abs(g) > k * np.maximum(a, 1e-9)) & (dt <= 5)
    idx = np.flatnonzero(big)
    flag = np.zeros(len(r), bool)
    used = set()
    pairs = []
    for ii, i in enumerate(idx):
        if i in used:
            continue
        for j in idx[ii + 1:]:
            if j - i > maxrun:
                break
            if j in used:
                continue
            if np.sign(g[j]) != np.sign(g[i]) and abs(g[j] + g[i]) < tol * abs(g[i]):
                flag[i:j] = True
                used.update((i, j))
                pairs.append((i, j, g[i]))
                break
    return (flag, pairs) if return_pairs else flag


def load_cme_1m(sym, repair_gc=True):
    if sym in ("6E", "6B"):
        r = _load_utc_csv(glob.glob(FX + f"{sym}/{sym}_1min_*.csv")[0])
    else:
        r = _load_utc_csv(glob.glob(CME + f"{sym}/{sym}_1min_*.csv")[0])
    if sym == "GC" and repair_gc:
        fl = gc_repair(r)
        r = r[~fl].reset_index(drop=True)
        r.attrs["gc_dropped"] = int(fl.sum())
    roll = np.zeros(len(r), bool)
    if sym in ("ES", "YM", "RTY", "NQ"):
        i = int(np.searchsorted(r.ts_utc.values, np.datetime64(EQ_ROLL_UTC_2026)))
        if i < len(r):
            roll[i] = True
    out = _finish_1m(r, sym, roll)
    if "gc_dropped" in r.attrs:
        out.attrs["gc_dropped"] = r.attrs["gc_dropped"]
    return out


def load_1m(name):
    if name == "NQL":
        return load_nql_1m()
    return load_cme_1m(name)


def resample(m1, minutes, anchor="et18"):
    """Aggregate 1-minute bars to `minutes`-minute bars, label = bar open.
    anchor 'et18': bars aligned to the CME session start 18:00 ET (TradingView's CME alignment; for minutes dividing
    60 this equals clock alignment). anchor 'utc0': aligned to 00:00 UTC (crypto / some FX feeds).
    Returns columns ts_et, ts_utc (bar open), open, high, low, close, volume, bad, seg, tday, n1 (1m bars inside)."""
    if anchor == "et18":
        base = m1.ts_et
        off = pd.Timedelta(hours=18)
        key = ((base - off).dt.floor(f"{minutes}min") + off) if minutes <= 60 else None
        if minutes > 60:
            # anchor at 18:00 ET of the trading day: minutes since 18:00 ET of the previous calendar day
            t0 = (m1.tday - pd.Timedelta(hours=6))
            since = (base - t0).dt.total_seconds() // 60
            key = t0 + pd.to_timedelta((since // minutes) * minutes, unit="m")
        g = m1.groupby(key.values)
        b = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                  volume=("volume", "sum"), bad=("bad", "max"), seg=("seg", "last"), n1=("open", "size"),
                  ts_utc_first=("ts_utc", "first"), tday=("tday", "first"))
        b.index.name = "ts_et"
        b = b.reset_index()
        # true UTC bar open for the ET label
        b["ts_utc"] = b.ts_et.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").dt.tz_convert(
            "UTC").dt.tz_localize(None)
        b["ts_utc"] = b.ts_utc.fillna(b.ts_utc_first)
    else:
        key = m1.ts_utc.dt.floor(f"{minutes}min")
        g = m1.groupby(key.values)
        b = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                  volume=("volume", "sum"), bad=("bad", "max"), seg=("seg", "last"), n1=("open", "size"),
                  tday=("tday", "first"))
        b.index.name = "ts_utc"
        b = b.reset_index()
        b["ts_et"] = b.ts_utc.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    b = b.drop(columns=[c for c in ("ts_utc_first",) if c in b]).sort_values("ts_utc").reset_index(drop=True)
    b.attrs.update(m1.attrs)
    return b


def load_1h_native(sym):
    """CME 1h files via the E15 loader (UTC -> ET, guard v2 + Panama for indices, jump guard for CL) and BTC 1h."""
    if sym == "BTC":
        d, _ = E15.load_btc()
        d["ts_utc"] = d.ts.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").dt.tz_convert(
            "UTC").dt.tz_localize(None)
        raw = pd.read_csv(BTC)
        d["ts_utc"] = pd.to_datetime(raw.datetime).values
        d["tday"] = d.ts_utc.dt.normalize()
    else:
        d, _ = E15.load_cme1h(sym)
        raw = pd.read_csv(glob.glob(CME + f"{sym}/{sym}_1h_*.csv")[0])
        d["ts_utc"] = pd.to_datetime(raw.datetime).values
        d["tday"] = (d.ts + pd.Timedelta(hours=6)).dt.normalize()
    d = d.rename(columns={"ts": "ts_et"})
    d.attrs["sym"] = sym
    d.attrs["tick"] = TICK[sym]
    return d.reset_index(drop=True)


# ----------------------------------------------------------------------------------------------- DST calendar
def us_dst(ts_utc):
    """True where America/New_York is on daylight time at the UTC instant."""
    x = pd.DatetimeIndex(ts_utc).tz_localize("UTC").tz_convert("America/New_York")
    return np.array([bool(v.dst()) for v in x]) if len(x) < 50000 else _dst_fast(ts_utc, "America/New_York")


def _dst_fast(ts_utc, tz):
    """DST state of `tz` AT each given UTC instant (lookup over the unique instants).
    R10 fix (2026-12-03): the earlier version normalised every instant to 00:00 UTC before the lookup, so callers that
    pass 'date + 12 h' (dst_regime, the H2c day classes) were evaluated at 00:00 UTC (19:00/20:00 ET of the previous
    evening), not at 12:00 UTC as documented. That misclassified the six US-switch Sunday evenings in the Tokyo H2c
    contrast (out/r10/h2c_sunday.txt). Session instances (S_utc) and the London contrast are unaffected."""
    s = pd.to_datetime(pd.Series(ts_utc)).reset_index(drop=True)
    u = pd.DatetimeIndex(s.unique())
    x = u.tz_localize("UTC").tz_convert(tz)
    lut = dict(zip(u, [bool(v.dst()) for v in x]))
    return s.map(lut).values.astype(bool)


def dst_regime(ts_utc):
    """'aligned' when US and UK are both on standard or both on summer time; 'mismatch' when US is on DST and UK is
    not (2nd Sun Mar .. last Sun Mar, last Sun Oct .. 1st Sun Nov). Evaluated at 12:00 UTC of the UTC date."""
    s = pd.Series(pd.to_datetime(ts_utc)).dt.normalize() + pd.Timedelta(hours=12)
    us = _dst_fast(s, "America/New_York")
    uk = _dst_fast(s, "Europe/London")
    return np.where(us == uk, "aligned", np.where(us & ~uk, "mismatch", "mismatch_rev"))


def qc_jump_and_back(df, atr_len=14):
    o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    tr = np.maximum(h, np.r_[np.nan, c[:-1]]) - np.minimum(l, np.r_[np.nan, c[:-1]])
    atr = pd.Series(tr).ewm(alpha=1 / atr_len, adjust=False).mean().values
    g1 = np.r_[np.nan, o[1:] - c[:-1]]
    g2 = np.r_[o[1:] - c[:-1], np.nan]
    a = np.r_[np.nan, atr[:-1]]
    big = np.abs(g1) > 4 * a
    back = big & (np.abs(g2) > 4 * a) & (np.sign(g1) != np.sign(g2))
    return int(np.nansum(big)), int(np.nansum(back))


if __name__ == "__main__":
    lines = []
    P = lambda s: (print(s, flush=True), lines.append(s))  # noqa: E731
    for nm in ["NQL", "ES", "NQ", "YM", "RTY", "CL", "6E", "6B"]:
        m1 = load_1m(nm)
        big, back = qc_jump_and_back(m1)
        P(f"{nm:4s} 1m bars={len(m1)} {m1.ts_et.iloc[0]} -> {m1.ts_et.iloc[-1]} ET  tdays={m1.tday.nunique()} "
          f"segs={m1.seg.nunique()} bad={int(m1.bad.sum())} gaps>4ATR={big} jump-and-back={back}")
    raw = _load_utc_csv(glob.glob(CME + "GC/GC_1min_*.csv")[0])
    b0 = qc_jump_and_back(raw)
    fl, pairs = gc_repair(raw, return_pairs=True)
    rep = raw[~fl].reset_index(drop=True)
    gsz = np.abs(np.array([p[2] for p in pairs]))
    P(f"GC   paired gaps n={len(pairs)}: size median {np.median(gsz):.1f}, IQR [{np.percentile(gsz, 25):.1f}, "
      f"{np.percentile(gsz, 75):.1f}] points (constant contract-month spread)")
    b1 = qc_jump_and_back(rep)
    P(f"GC   1m raw bars={len(raw)} gaps>4ATR={b0[0]} jump-and-back={b0[1]}")
    P(f"GC   1m repaired: dropped {int(fl.sum())} bars ({100 * fl.mean():.2f}%), median volume dropped "
      f"{np.median(raw.volume[fl]):.0f} vs kept {np.median(rep.volume):.0f}; after: gaps>4ATR={b1[0]} "
      f"jump-and-back={b1[1]}")
    runs = np.diff(np.r_[0, fl.astype(int), 0])
    L = np.flatnonzero(runs == -1) - np.flatnonzero(runs == 1)
    P(f"GC   dropped runs: n={len(L)} max={L.max() if len(L) else 0} median={np.median(L) if len(L) else 0}")
    for s in ["ES", "NQ", "YM", "RTY", "CL", "BTC"]:
        d = load_1h_native(s)
        P(f"{s:4s} 1h native bars={len(d)} {d.ts_et.iloc[0]} -> {d.ts_et.iloc[-1]} bad={int(d.bad.sum())} "
          f"segs={d.seg.nunique()}")
    gc1h = pd.read_csv(glob.glob(CME + "GC/GC_1h_*.csv")[0])
    P(f"GC   1h raw bars={len(gc1h)} gaps>4ATR / jump-and-back={qc_jump_and_back(gc1h)}  -> EXCLUDED (corrupted)")
    with open(os.path.join(OUT, "qc_data.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
