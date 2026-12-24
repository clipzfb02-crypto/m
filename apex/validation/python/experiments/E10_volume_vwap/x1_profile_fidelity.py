"""E10 EXPLORATORY X1 (NOT pre-registered; added 2026-11-28, labelled as such in section D):
How well do session volume profiles built from COARSER bars reproduce the POC / VAH / VAL of a FINER reference?
This is the question a Pine script faces: request.security_lower_tf can supply 1m/5m/15m/60m intrabars, never trades.
Reference A: NQ RTH sessions from 1-minute bars (uniform spread).  Estimates: 5m/15m/30m/60m bars (uniform spread),
             1m close-only allocation, 1m hlc3-point allocation, 60m engine-style 60% range / 40% body.
Reference B: 6E ETH sessions from 1-SECOND bars (82 % single-price seconds: close to a true volume-at-price).
             Estimates: 1m/5m/15m/60m uniform spread.
Metrics: |error| in rows and in ATR_D (daily ATR), share within 1 row, Jaccard overlap of the VA intervals.
"""
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import q3_profiles as Q3  # noqa: E402

OUT = L.OUT + "x1_profile_fidelity.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def prof_point(px, v, rs):
    a = np.floor(px / rs + 1e-9).astype(np.int64)
    r0 = a.min(); prof = np.bincount(a - r0, weights=v)
    return r0, prof


def prof_rangebody(o, h, l, c, v, rs):
    r0a, pa = Q3.profile(l, h, 0.6 * v, rs)
    r0b, pb = Q3.profile(np.minimum(o, c), np.maximum(o, c), 0.4 * v, rs)
    r0 = min(r0a, r0b); n = max(r0a + len(pa), r0b + len(pb)) - r0
    p = np.zeros(n); p[r0a - r0:r0a - r0 + len(pa)] += pa; p[r0b - r0:r0b - r0 + len(pb)] += pb
    return r0, p


def levels(r0, prof, rs, mid):
    poc, vah, val, _ = Q3.poc_va(r0, prof, rs, mid)
    return poc, vah, val


def jacc(a_hi, a_lo, b_hi, b_lo):
    inter = max(0.0, min(a_hi, b_hi) - max(a_lo, b_lo)); uni = max(a_hi, b_hi) - min(a_lo, b_lo)
    return inter / uni if uni > 0 else np.nan


def compare_sessions(name, ref_bars, est_sets, rs, atr_by_sess):
    res = {k: [] for k in est_sets}
    for s, g in ref_bars.groupby("sess"):
        if s not in atr_by_sess or np.isnan(atr_by_sess[s]) or len(g) < 50:
            continue
        mid = 0.5 * (g.high.max() + g.low.min())
        r0, p = Q3.profile(g.low.values, g.high.values, g.volume.values.astype(float), rs)
        R = levels(r0, p, rs, mid)
        for k, (frame, mode) in est_sets.items():
            e = frame[frame.sess == s]
            if len(e) == 0:
                continue
            if mode == "uniform":
                r0e, pe = Q3.profile(e.low.values, e.high.values, e.volume.values.astype(float), rs)
            elif mode == "close":
                r0e, pe = prof_point(e.close.values, e.volume.values.astype(float), rs)
            elif mode == "hlc3":
                r0e, pe = prof_point(((e.high + e.low + e.close) / 3).values, e.volume.values.astype(float), rs)
            else:
                r0e, pe = prof_rangebody(e.open.values, e.high.values, e.low.values, e.close.values,
                                         e.volume.values.astype(float), rs)
            E = levels(r0e, pe, rs, mid)
            res[k].append((abs(E[0] - R[0]) / rs, abs(E[0] - R[0]) / atr_by_sess[s], abs(E[1] - R[1]) / rs,
                           abs(E[2] - R[2]) / rs, jacc(R[1], R[2], E[1], E[2])))
    for k, v in res.items():
        a = np.array(v)
        if len(a) == 0:
            continue
        say(f"  {name:6s} {k:24s} n={len(a):4d}  POC |err| median {np.median(a[:,0]):.1f} rows (mean {a[:,0].mean():.1f}), "
            f"within 1 row {np.mean(a[:,0] <= 1)*100:5.1f}%, median {np.median(a[:,1]):.3f} ATR_D, p90 {np.percentile(a[:,1],90):.3f} ATR_D; "
            f"VAH med {np.median(a[:,2]):.1f} rows, VAL med {np.median(a[:,3]):.1f} rows; VA Jaccard median {np.nanmedian(a[:,4]):.3f}")


def main():
    say("E10 EXPLORATORY X1 profile fidelity (not pre-registered)")
    # ---- A: NQ RTH, 1-minute reference
    d = L.load_nq1m()[["ts", "open", "high", "low", "close", "volume", "sess"]]
    hr = d.ts.dt.hour + d.ts.dt.minute / 60.0
    rth = d[(hr >= 9.5) & (hr < 16.0)].copy()
    full = rth.groupby("sess").size(); keep = full[full >= 300].index
    rth = rth[rth.sess.isin(keep)]
    # daily ATR from ETH sessions (prior sessions only)
    g = d.groupby("sess")
    S = pd.DataFrame({"h": g.high.max(), "l": g.low.min(), "c": g.close.last()})
    tr = np.maximum(S.h - S.l, np.maximum((S.h - S.c.shift()).abs(), (S.l - S.c.shift()).abs()))
    atrD = tr.shift(1).ewm(alpha=1 / 14, adjust=False).mean()
    atr_by = atrD.to_dict()
    sets = {}
    for rule in ["5min", "15min", "30min", "60min"]:
        b = rth.set_index("ts").groupby("sess", group_keys=False).apply(
            lambda x: x.resample(rule, label="left", closed="left", origin="start").agg(
                {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna(subset=["open"]))
        b = b.reset_index(); b["sess"] = (b.ts + pd.Timedelta(hours=6)).dt.normalize()
        sets[f"{rule} uniform"] = (b, "uniform")
        if rule == "60min":
            sets["60min 60/40 range/body"] = (b, "rangebody")
    sets["1min close-only"] = (rth, "close")
    sets["1min hlc3-point"] = (rth, "hlc3")
    say("\n== A. NQ RTH, reference = 1-minute uniform spread, row 5.0 pts (20 ticks)")
    compare_sessions("NQ", rth, sets, 5.0, atr_by)
    say("\n== A2. same with row 1.0 pt (4 ticks): finer rows magnify coarse-bar error")
    compare_sessions("NQ", rth, {k: v for k, v in sets.items() if "uniform" in k or "point" in k or "close" in k}, 1.0, atr_by)
    # ---- B: 6E ETH, 1-second reference
    s1 = L.load_1s("6E")[["ts", "open", "high", "low", "close", "volume", "sess"]]
    g = s1.groupby("sess")
    S = pd.DataFrame({"h": g.high.max(), "l": g.low.min(), "c": g.close.last()})
    tr = np.maximum(S.h - S.l, np.maximum((S.h - S.c.shift()).abs(), (S.l - S.c.shift()).abs()))
    atr_b = tr.shift(1).rolling(5, min_periods=3).mean().to_dict()  # short history: 5-session mean TR
    sets = {}
    for rule in ["1min", "5min", "15min", "60min"]:
        b = s1.set_index("ts").resample(rule, label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna(subset=["open"]).reset_index()
        b["sess"] = (b.ts + pd.Timedelta(hours=6)).dt.normalize()
        sets[f"{rule} uniform"] = (b, "uniform")
    say("\n== B. 6E ETH sessions, reference = 1-second bars, row 0.0002 (4 ticks); ATR_D = 5-session mean TR")
    compare_sessions("6E", s1, sets, 0.0002, atr_b)
    open(OUT, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
