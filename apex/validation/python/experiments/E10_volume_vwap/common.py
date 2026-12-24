"""E10 common dataset builders (segments = roll guards), shared by q1/q2 scripts.

Every builder returns a bar frame with: ts (ET for CME, UTC for BTC), open, high, low, close, volume, sess, seg,
blk (bootstrap block: session day for intraday TFs, ISO week for 1h), split ('IS'/'OOS'/'REP').
A segment boundary is a roll (unadjusted CME files) or, for CL, a session-open gap > 1 %. Levels, swings and
forward windows never cross a segment boundary.
"""
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402

N1_SPLIT = pd.Timestamp("2024-07-01")
C2_SPLIT = pd.Timestamp("2025-11-01")
B1_SPLIT = pd.Timestamp("2022-01-01")


def _finish(d, futures, split_ts, weekly_blocks):
    d = d.sort_values("ts").reset_index(drop=True)
    d = L.add_sess(d, futures)
    if weekly_blocks:
        iso = d.ts.dt.isocalendar()
        d["blk"] = (iso.year.astype(int) * 100 + iso.week.astype(int)).values
    else:
        d["blk"] = d.sess.values.astype("datetime64[D]").astype(np.int64)
    if split_ts is None:
        d["split"] = "REP"
    else:
        d["split"] = np.where(d.sess < split_ts, "IS", "OOS")
    return d


def _segments_roll(d, roll_utc_list):
    seg = np.zeros(len(d), int)
    if "ts_utc" in d:
        for r in roll_utc_list:
            seg += (d.ts_utc.values >= np.datetime64(pd.Timestamp(r))).astype(int)
    return seg


def _segments_gap(d, thr=0.01):
    """New segment at a session whose first open differs > thr from the previous session's last close (CL guard)."""
    first = d.groupby("sess").head(1).index.values
    last_close = d.groupby("sess").close.last()
    sess_list = d.sess.drop_duplicates().values
    brk = np.zeros(len(d), int)
    for k in range(1, len(sess_list)):
        i0 = first[k]
        pc = last_close.loc[sess_list[k - 1]]
        if abs(d.open.values[i0] / pc - 1) > thr:
            brk[i0] = 1
    return np.cumsum(brk)


def n1(tf):
    d = L.load_nq1m()
    d = L.resample(d[["ts", "open", "high", "low", "close", "volume"]], tf)
    d = _finish(d, True, N1_SPLIT, tf in ("1h", "60min"))
    d["seg"] = 0
    return d


def c1_5m(sym):
    d = L.load_cme(sym, "1min")
    r = d.set_index("ts").resample("5min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "ts_utc": "first"})
    r = r.dropna(subset=["open"]).reset_index()
    r = _finish(r, True, None, False)
    if sym == "CL":
        r["seg"] = _segments_gap(r)
    else:
        r["seg"] = _segments_roll(r, ["2026-03-15 22:00"])
    return r


def c2_1h(sym):
    d = L.load_cme(sym, "1h")
    d = _finish(d, True, C2_SPLIT, True)
    if sym == "CL":
        d["seg"] = _segments_gap(d)
    else:
        d["seg"] = _segments_roll(d, L.ROLL_UTC)
    return d


def b1_1h():
    d = L.load_btc_csv()
    d = _finish(d, False, B1_SPLIT, True)
    d["seg"] = 0
    return d


def b2_1h():
    d = L.load_btc_binance()
    d = _finish(d, False, None, True)
    d["seg"] = 0
    return d


def datasets(which):
    """which: 'primary' -> N1 5m ; 'rep' -> list of replications (name, frame, futures)"""
    if which == "primary":
        return [("N1 NQ 5m", n1("5min"), True)]
    out = []
    for s in ["ES", "NQ", "YM", "RTY", "CL"]:
        out.append((f"C1 {s} 5m", c1_5m(s), True))
    for s in ["ES", "NQ", "YM", "RTY", "CL"]:
        out.append((f"C2 {s} 1h", c2_1h(s), True))
    out.append(("N1 NQ 1h", n1("1h"), True))
    out.append(("B1 BTC 1h", b1_1h(), False))
    return out


def slot_col(d, futures, tf_is_hour):
    if tf_is_hour:
        return d.ts.dt.strftime("%H")
    return d.ts.dt.strftime("%H:%M")


def strat_boot(y, grp, strat, blocks, n_boot=2000, seed=7):
    """Range-stratified difference high(grp==1) - low(grp==0), weights n_h n_l/(n_h+n_l); block bootstrap.
    Rows with grp not in {0,1} must be removed by the caller."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y, float); grp = np.asarray(grp, int); strat = np.asarray(strat, int)
    ub, inv = np.unique(np.asarray(blocks), return_inverse=True); nb = len(ub)
    K = int(strat.max()) + 1 if len(strat) else 1
    S = np.zeros((nb, K, 2)); N = np.zeros((nb, K, 2))
    np.add.at(S, (inv, strat, grp), y); np.add.at(N, (inv, strat, grp), 1.0)

    def stat(w):
        s = (w[:, None, None] * S).sum(0); n = (w[:, None, None] * N).sum(0)
        with np.errstate(invalid="ignore", divide="ignore"):
            m = s / n
            wk = n[:, 1] * n[:, 0] / (n[:, 1] + n[:, 0])
        ok = (n[:, 1] > 0) & (n[:, 0] > 0)
        if not ok.any():
            return np.nan
        return np.sum(wk[ok] * (m[ok, 1] - m[ok, 0])) / np.sum(wk[ok])

    est = stat(np.ones(nb))
    bs = np.array([stat(np.bincount(rng.integers(0, nb, nb), minlength=nb).astype(float)) for _ in range(n_boot)])
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    p = 2 * min(np.nanmean(bs <= 0), np.nanmean(bs >= 0))
    return est, lo, hi, max(p, 1.0 / n_boot), int(N[:, :, 1].sum()), int(N[:, :, 0].sum())
