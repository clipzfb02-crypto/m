"""E8 Part 2: session membership correctness (bar-open vs exact) by TF / session / alignment / algorithm / DST class,
the definition error of NY-anchored vs home-anchored sessions (H2d), and where the market's clock is (H2c).
Pre-registered in E8_session_time.md A.3. Truth = 1-minute bars (open in [start, end) in the session's time zone).
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e8data as D  # noqa: E402

OUT = D.OUT
SESS = [  # name, tz, start minute, end minute (local)
    ("ASIA_ET", "America/New_York", 1200, 1440),
    ("LON_ET", "America/New_York", 120, 300),
    ("NYAM", "America/New_York", 570, 720),
    ("NYPM", "America/New_York", 810, 960),
    ("RTH", "America/New_York", 570, 960),
    ("OR15", "America/New_York", 570, 585),
    ("OR30", "America/New_York", 570, 600),
    ("LON_UK", "Europe/London", 420, 600),
    ("TOKYO", "Asia/Tokyo", 540, 780),
]
TFS = [1, 5, 15, 60, 240]
ALGOS = ["A1_open", "A2_overlap", "A3_contained", "A4_mid", "A5_ltf"]


def local_minutes(ts_utc, tz):
    loc = pd.DatetimeIndex(ts_utc).tz_localize("UTC").tz_convert(tz)
    return (loc.hour * 60 + loc.minute).values, loc.tz_localize(None).normalize().values


def session_instances(m1, name, tz, s, e):
    """Truth per instance from 1m bars. Returns DataFrame: date, S_utc, E_utc (instants), hi, lo, cov."""
    lm, ld = local_minutes(m1.ts_utc.values, tz)
    inn = (lm >= s) & (lm < e)
    sub = m1.loc[inn, ["ts_utc", "high", "low"]].copy()
    sub["date"] = ld[inn]
    g = sub.groupby("date").agg(hi=("high", "max"), lo=("low", "min"), n=("high", "size"))
    g = g[g.n >= 0.6 * (e - s)].reset_index()
    loc0 = pd.DatetimeIndex(g.date) + pd.to_timedelta(s, unit="m")
    loc1 = pd.DatetimeIndex(g.date) + pd.to_timedelta(e, unit="m")
    g["S_utc"] = loc0.tz_localize(tz, ambiguous="NaT", nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
    g["E_utc"] = loc1.tz_localize(tz, ambiguous="NaT", nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
    g = g.dropna(subset=["S_utc", "E_utc"])
    g["dst"] = D.dst_regime(g.S_utc.values)
    g["us_dst"] = D._dst_fast(pd.Series(g.S_utc.values), "America/New_York")
    return g.reset_index(drop=True)


def bars(m1, tf, anchor):
    if tf == 1:
        b = m1[["ts_utc", "ts_et", "open", "high", "low", "close"]].copy()
    else:
        b = D.resample(m1, tf, anchor=anchor)
    b = b.sort_values("ts_utc").reset_index(drop=True)
    return b


def sparse_max(a, fn):
    """Sparse table for range max/min over a (float)."""
    n = len(a)
    K = max(1, int(np.floor(np.log2(max(n, 1)))) + 1)
    st = [a.copy()]
    for k in range(1, K):
        prev = st[-1]
        w = 1 << (k - 1)
        cur = prev.copy()
        cur[:n - w] = fn(prev[:n - w], prev[w:])
        st.append(cur)
    return st


def range_q(st, fn, lo, hi):
    """max/min over [lo, hi) for arrays of lo, hi (hi > lo)."""
    ln = hi - lo
    k = np.floor(np.log2(np.maximum(ln, 1))).astype(int)
    out = np.full(len(lo), np.nan)
    for kk in np.unique(k):
        m = k == kk
        a = st[kk]
        out[m] = fn(a[lo[m]], a[hi[m] - (1 << kk)])
    return out


def evaluate(m1, sym, tick):
    rows = []
    t1 = m1.ts_utc.values.astype("datetime64[m]").astype(np.int64)
    H1, L1 = m1.high.values.astype(float), m1.low.values.astype(float)
    stH, stL = sparse_max(H1, np.fmax), sparse_max(L1, np.fmin)
    inst = {nm: session_instances(m1, nm, tz, s, e) for nm, tz, s, e in SESS}
    for tf in TFS:
        for anchor in (["et18"] if tf not in (60, 240) else ["et18", "utc0"]):
            b = bars(m1, tf, anchor)
            bo = b.ts_utc.values.astype("datetime64[m]").astype(np.int64)
            bc = bo + tf
            bH, bL = b.high.values.astype(float), b.low.values.astype(float)
            sbH, sbL = sparse_max(bH, np.fmax), sparse_max(bL, np.fmin)
            for nm, tz, s, e in SESS:
                I = inst[nm]
                if len(I) == 0:
                    continue
                S = I.S_utc.values.astype("datetime64[m]").astype(np.int64)
                E = I.E_utc.values.astype("datetime64[m]").astype(np.int64)
                for algo in ALGOS:
                    if algo == "A1_open":
                        lo_i = np.searchsorted(bo, S, "left")
                        hi_i = np.searchsorted(bo, E, "left")
                    elif algo == "A2_overlap":
                        lo_i = np.searchsorted(bc, S, "right")  # first bar with close > S
                        hi_i = np.searchsorted(bo, E, "left")   # bars with open < E
                    elif algo == "A3_contained":
                        lo_i = np.searchsorted(bo, S, "left")
                        hi_i = np.searchsorted(bc, E, "right")  # bars with close <= E
                    elif algo == "A4_mid":
                        mid = bo + tf / 2.0
                        lo_i = np.searchsorted(mid, S, "left")
                        hi_i = np.searchsorted(mid, E, "left")
                    else:  # A5: exact from intrabars (1m here), always available offline
                        lo_i = np.searchsorted(t1, S, "left")
                        hi_i = np.searchsorted(t1, E, "left")
                    empty = hi_i <= lo_i
                    ok = ~empty
                    if algo == "A5_ltf":
                        aH = np.full(len(I), np.nan)
                        aL = np.full(len(I), np.nan)
                        aH[ok] = range_q(stH, np.fmax, lo_i[ok], hi_i[ok])
                        aL[ok] = range_q(stL, np.fmin, lo_i[ok], hi_i[ok])
                        last_close = E.astype(float)
                    else:
                        aH = np.full(len(I), np.nan)
                        aL = np.full(len(I), np.nan)
                        aH[ok] = range_q(sbH, np.fmax, lo_i[ok], hi_i[ok])
                        aL[ok] = range_q(sbL, np.fmin, lo_i[ok], hi_i[ok])
                        last_close = np.where(ok, bc[np.maximum(hi_i - 1, 0)], np.nan).astype(float)
                    tH, tL = I.hi.values, I.lo.values
                    rng = np.maximum(tH - tL, tick)
                    eH = np.where(ok, aH - tH, np.nan)
                    eL = np.where(ok, tL - aL, np.nan)  # >0 contamination (approx lower than true low)
                    wH = ok & (np.abs(eH) > 1e-9)
                    wL = ok & (np.abs(eL) > 1e-9)
                    lag = last_close - E
                    # downstream: traded through within 24 h after availability (truth from E, approx from last_close)
                    avail_a = np.where(ok, np.maximum(last_close, E), np.nan)
                    dsH = np.full(len(I), np.nan)
                    dsL = np.full(len(I), np.nan)
                    if algo in ("A1_open", "A2_overlap") and tf >= 15:
                        a0 = np.searchsorted(t1, E, "left")
                        a1 = np.searchsorted(t1, E + 1440, "left")
                        q0 = np.searchsorted(t1, np.nan_to_num(avail_a, nan=0).astype(np.int64), "left")
                        q1 = np.searchsorted(t1, np.nan_to_num(avail_a + 1440, nan=0).astype(np.int64), "left")
                        v = ok & (a1 > a0) & (q1 > q0)
                        trH = range_q(stH, np.fmax, a0[v], a1[v]) > tH[v]
                        trL = range_q(stL, np.fmin, a0[v], a1[v]) < tL[v]
                        apH = range_q(stH, np.fmax, q0[v], q1[v]) > aH[v]
                        apL = range_q(stL, np.fmin, q0[v], q1[v]) < aL[v]
                        dsH[v] = (trH != apH).astype(float)
                        dsL[v] = (trL != apL).astype(float)
                    for cls in ("all", "aligned", "mismatch"):
                        cm = np.ones(len(I), bool) if cls == "all" else (I.dst.values == cls)
                        if cm.sum() == 0:
                            continue
                        k = cm & ok
                        nk = int(k.sum())
                        if nk == 0:
                            rows.append(dict(sym=sym, sess=nm, tf=tf, anchor=anchor, algo=algo, dst=cls,
                                             n=int(cm.sum()), empty=1.0))
                            continue
                        either = (wH | wL)[k]
                        rows.append(dict(
                            sym=sym, sess=nm, tf=tf, anchor=anchor, algo=algo, dst=cls, n=int(cm.sum()),
                            empty=float(empty[cm].mean()), p_wrongH=float(wH[k].mean()), p_wrongL=float(wL[k].mean()),
                            p_either=float(either.mean()),
                            contamH=float((eH[k] > 1e-9).mean()), omitH=float((eH[k] < -1e-9).mean()),
                            contamL=float((eL[k] > 1e-9).mean()), omitL=float((eL[k] < -1e-9).mean()),
                            med_err_ticks=float(np.nanmedian(np.r_[np.abs(eH[k & wH]), np.abs(eL[k & wL])] / tick))
                            if (wH | wL)[k].any() else 0.0,
                            mean_err_frac=float(np.nanmean(np.r_[np.abs(eH[k & wH]) / rng[k & wH],
                                                                np.abs(eL[k & wL]) / rng[k & wL]]))
                            if (wH | wL)[k].any() else 0.0,
                            lag_med=float(np.nanmedian(lag[k])), lag_min=float(np.nanmin(lag[k])),
                            lag_max=float(np.nanmax(lag[k])),
                            ds_disagree=float(np.nanmean(np.r_[dsH[k], dsL[k]])) if np.isfinite(dsH[k]).any()
                            else np.nan))
    return pd.DataFrame(rows), inst


def definition_error(inst, sym, tick):
    """H2d: LON_ET vs LON_UK (same local date) and ASIA_ET(D) vs TOKYO(D+1)."""
    out = []
    a, b = inst["LON_ET"], inst["LON_UK"]
    j = a.merge(b, on="date", suffixes=("_et", "_uk"))
    for cls in ("aligned", "mismatch"):
        m = j.dst_et == cls
        if m.sum():
            dH = (j.hi_et != j.hi_uk)[m]
            dL = (j.lo_et != j.lo_uk)[m]
            rngv = (j.hi_uk - j.lo_uk)[m].clip(lower=tick)
            out.append(dict(sym=sym, pair="LON_ET vs LON_UK", cls=cls, n=int(m.sum()), p_diffH=dH.mean(),
                            p_diffL=dL.mean(), p_either=(dH | dL).mean(),
                            mean_absdiff_frac=float(np.r_[(j.hi_et - j.hi_uk).abs()[m] / rngv,
                                                          (j.lo_et - j.lo_uk).abs()[m] / rngv].mean())))
    a, b = inst["ASIA_ET"], inst["TOKYO"].copy()
    b["date"] = b.date - np.timedelta64(1, "D")
    j = a.merge(b, on="date", suffixes=("_et", "_tk"))
    for cls, m in (("US daylight", j.us_dst_et.values), ("US standard", ~j.us_dst_et.values)):
        if m.sum():
            dH = (j.hi_et != j.hi_tk)[m]
            dL = (j.lo_et != j.lo_tk)[m]
            rngv = (j.hi_tk - j.lo_tk)[m].clip(lower=tick)
            out.append(dict(sym=sym, pair="ASIA_ET vs TOKYO", cls=cls, n=int(m.sum()), p_diffH=dH.mean(),
                            p_diffL=dL.mean(), p_either=(dH | dL).mean(),
                            mean_absdiff_frac=float(np.r_[(j.hi_et - j.hi_tk).abs()[m] / rngv,
                                                          (j.lo_et - j.lo_tk).abs()[m] / rngv].mean())))
    return pd.DataFrame(out)


def anchoring(m1, sym, n_boot=2000, seed=0):
    """H2c: per-day log step of normalised volume at candidate ET times, compared across DST classes."""
    d = m1[["ts_utc", "ts_et", "volume", "tday"]].copy()
    d = d[d.volume > 0]
    d["nv"] = d.volume / d.groupby("tday").volume.transform("mean")
    d["m"] = d.ts_et.dt.hour * 60 + d.ts_et.dt.minute
    d["date_et"] = d.ts_et.dt.normalize()
    piv = d.pivot_table(index="date_et", columns="m", values="nv", aggfunc="sum")
    piv = piv.reindex(columns=range(1440))
    dates = piv.index
    us = D._dst_fast(pd.Series(dates + pd.Timedelta(hours=12)), "America/New_York")
    uk = D._dst_fast(pd.Series(dates + pd.Timedelta(hours=12)), "Europe/London")
    A = piv.values

    def logstep(T, w=15):
        a_ = np.nansum(A[:, T:T + w], axis=1)
        b_ = np.nansum(A[:, T - w:T], axis=1)
        n_a = np.isfinite(A[:, T:T + w]).sum(1)
        n_b = np.isfinite(A[:, T - w:T]).sum(1)
        v = (n_a >= w * 0.6) & (n_b >= w * 0.6)
        return np.where(v, np.log((a_ / np.maximum(n_a, 1) + 1e-6) / (b_ / np.maximum(n_b, 1) + 1e-6)), np.nan)

    def spike(T):
        c_ = A[:, T - 3:T + 3]
        r_ = np.c_[A[:, T - 33:T - 3], A[:, T + 3:T + 33]]
        return np.log((np.nanmean(c_, 1) + 1e-6) / (np.nanmean(r_, 1) + 1e-6))

    rng = np.random.default_rng(seed)
    res = []

    def contrast(lab, x_alt, x_base, g1, g0):
        dlt = x_alt - x_base
        a1 = dlt[g1 & np.isfinite(dlt)]
        a0 = dlt[g0 & np.isfinite(dlt)]
        if len(a1) < 3 or len(a0) < 3:
            return
        est = a1.mean() - a0.mean()
        bs = np.array([rng.choice(a1, len(a1)).mean() - rng.choice(a0, len(a0)).mean() for _ in range(n_boot)])
        lo, hi = np.percentile(bs, [2.5, 97.5])
        res.append(dict(sym=sym, test=lab, n_g1=len(a1), n_g0=len(a0), mean_g1=a1.mean(), mean_g0=a0.mean(),
                        contrast=est, lo=lo, hi=hi, p=max(2 * min((bs <= 0).mean(), (bs >= 0).mean()), 1 / n_boot)))

    mism = us & ~uk
    alig = us == uk
    contrast("London open: logstep(04:00)-logstep(03:00), mismatch minus aligned", logstep(240), logstep(180),
             mism, alig)
    contrast("Tokyo open: logstep(20:00)-logstep(19:00), US daylight minus US standard", logstep(1200),
             logstep(1140), us, ~us)
    contrast("WM/R fix: logspike(12:00)-logspike(11:00), mismatch minus aligned", spike(720), spike(660), mism, alig)
    contrast("LBMA PM: logspike(11:00)-logspike(10:00), mismatch minus aligned", spike(660), spike(600), mism, alig)
    return pd.DataFrame(res)


def main():
    allrows, defs, anch = [], [], []
    for nm in ["NQL", "ES", "NQ", "YM", "RTY", "CL", "GC", "6E", "6B"]:
        m1 = D.load_1m(nm)
        tick = D.TICK[nm]
        R, inst = evaluate(m1, nm, tick)
        allrows.append(R)
        defs.append(definition_error(inst, nm, tick))
        anch.append(anchoring(m1, nm))
        print(nm, "done", len(R), flush=True)
    R = pd.concat(allrows, ignore_index=True)
    R.to_csv(os.path.join(OUT, "p2_membership.csv"), index=False)
    Dd = pd.concat(defs, ignore_index=True)
    Dd.to_csv(os.path.join(OUT, "p2_definition.csv"), index=False)
    A = pd.concat(anch, ignore_index=True)
    A.to_csv(os.path.join(OUT, "p2_anchoring.csv"), index=False)
    lines = []
    P = lambda s="": (print(s), lines.append(s))  # noqa: E731
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    pd.set_option("display.max_rows", 500)
    # Main table: NQL, A1, et18, all DST
    q = R[(R.sym == "NQL") & (R.dst == "all") & (R.anchor == "et18")]
    for algo in ALGOS:
        P(f"\n== NQL {algo} (et18): P(either extreme wrong) by session x TF ==")
        P(q[q.algo == algo].pivot_table(index="sess", columns="tf", values="p_either").round(3).to_string())
    P("\n== NQL A1 details ==")
    P(q[q.algo == "A1_open"][["sess", "tf", "n", "empty", "p_wrongH", "p_wrongL", "p_either", "contamH", "omitH",
                              "med_err_ticks", "mean_err_frac", "lag_med", "lag_max", "ds_disagree"]].round(3)
      .to_string(index=False))
    P("\n== NQL A2 overlap details ==")
    P(q[q.algo == "A2_overlap"][["sess", "tf", "n", "p_either", "contamH", "omitH", "med_err_ticks", "mean_err_frac",
                                 "lag_med", "ds_disagree"]].round(3).to_string(index=False))
    q2 = R[(R.sym == "NQL") & (R.dst == "all") & (R.anchor == "utc0")]
    P("\n== NQL utc0 alignment, A1: P(either) ==")
    P(q2[q2.algo == "A1_open"].pivot_table(index="sess", columns="tf", values="p_either").round(3).to_string())
    q3 = R[(R.sym == "NQL") & (R.dst != "all") & (R.algo == "A1_open")]
    P("\n== NQL A1 by DST class (et18 / utc0): P(either) ==")
    P(q3.pivot_table(index=["sess", "dst"], columns=["anchor", "tf"], values="p_either").round(3).to_string())
    P("\n== All datasets, A1 et18, P(either) for tf=60 and 240 ==")
    q4 = R[(R.dst == "all") & (R.algo == "A1_open") & (R.anchor == "et18") & R.tf.isin([15, 60, 240])]
    P(q4.pivot_table(index="sess", columns=["tf", "sym"], values="p_either").round(2).to_string())
    P("\n== H2d definition error ==")
    P(Dd.round(3).to_string(index=False))
    P("\n== H2c anchoring ==")
    P(A.round(4).to_string(index=False))
    with open(os.path.join(OUT, "p2_membership.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
