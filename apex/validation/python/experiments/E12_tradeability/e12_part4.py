"""E12 Part 4 (pre-registration A8): session gaps and their effect on stops; scheduled-event windows.
Writes results/p4_gaps.csv, p4_gap_stops.csv, p4_rth.csv, p4_events.csv, p4_event_decay.csv, p4_summary.txt."""
import numpy as np
import pandas as pd
import e12lib as L

rng = np.random.default_rng(20261129)
lines = []


def say(s=""):
    print(s, flush=True)
    lines.append(str(s))


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - hw, c + hw


TICK = {"NQ": 0.25, "ES": 0.25, "YM": 1.0, "RTY": 0.10, "GC": 0.10, "CL": 0.01}


def daily_atr_map(d1h):
    """ATR14 of session-day bars (session = date(ts+6h)); value for a session = ATR including that session."""
    g = d1h.groupby("sess").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    a, _ = L.wilder_atr(g.h.values.astype(float), g.l.values.astype(float), g.c.values.astype(float), 14)
    return pd.Series(a, index=g.index)


def classify(pre_ts, re_ts, gap_h):
    wd_pre = pre_ts.dayofweek
    wd_re = re_ts.dayofweek
    if re_ts.hour == 18 and gap_h <= 3.0 and wd_pre <= 3 and wd_re == wd_pre:
        return "daily"
    if wd_pre == 4 and wd_re == 6 and 40 <= gap_h <= 60:
        return "weekend"
    return "holiday/other"


# ------------------------------------------------------------------------------------------- A) gaps on 1h series
gap_rows, stop_rows = [], []
GAP_SETS = [("NQL", "NQ", "1h"), ("C1H", "NQ", "1h"), ("C1H", "ES", "1h"), ("C1H", "YM", "1h"), ("C1H", "RTY", "1h"),
            ("C1H", "CL", "1h"), ("C1M", "GC", "1h"), ("NQL", "NQ", "5m"), ("C1M", "ES", "5m"), ("C1M", "CL", "5m")]
for src, ser, tf in GAP_SETS:
    d = L.load_series(src, ser, tf)
    tick = TICK[ser]
    F = L.base_features(d, tick)
    d1h = d if tf == "1h" else L.load_series(src, ser, "1h")
    a1h, _ = L.wilder_atr(d1h.high.values.astype(float), d1h.low.values.astype(float), d1h.close.values.astype(float), 14)
    a1h_s = pd.Series(a1h, index=d1h.ts + pd.Timedelta(hours=1))  # known at that 1h bar's close
    datr = daily_atr_map(d1h)
    o, c = F["o"], F["c"]
    bar_h = {"1h": 1.0, "5m": 5 / 60}[tf]
    brk = np.flatnonzero(d.gap_h.values >= max(1.5 * bar_h, 0.5))  # 1h: the daily halt is a 2 h step between bar opens
    brk = brk[brk > 100]
    isbrk = np.zeros(len(d), bool)
    isbrk[brk] = True
    for i in brk:
        pre, re = d.ts.iloc[i - 1], d.ts.iloc[i]
        g = o[i] - c[i - 1]
        A = a1h_s.asof(pre + pd.Timedelta(minutes=60 * bar_h))
        DA = datr.get(d.sess.iloc[i - 1], np.nan)
        cat = "roll(guard)" if d.guard.iloc[i] else classify(pre, re, d.gap_h.iloc[i])
        S_l = c[i - 1] - F["sl_p3"][i - 1]
        S_s = F["ss_p3"][i - 1] - c[i - 1]
        gap_rows.append(dict(src=src, series=ser, tf=tf, pre=pre, reopen=re, cat=cat, gap_h=d.gap_h.iloc[i], gap_tk=g / tick,
                             gap_atr1h=g / A if A and A > 0 else np.nan, gap_datr=g / DA if DA and DA > 0 else np.nan,
                             S_l=S_l, S_s=S_s, thr_l=o[i] <= F["sl_p3"][i - 1], thr_s=o[i] >= F["ss_p3"][i - 1],
                             exc_l=(F["sl_p3"][i - 1] - o[i]) / S_l, exc_s=(o[i] - F["ss_p3"][i - 1]) / S_s))
    # comparison: all ordinary consecutive bars (no break, no guard)
    ok = ~isbrk & ~d.guard.values & (np.arange(len(d)) > 100)
    ok[0] = False
    j = np.flatnonzero(ok)
    sl, ss = F["sl_p3"][j - 1], F["ss_p3"][j - 1]
    thr_l = o[j] <= sl
    thr_s = o[j] >= ss
    Sl, Ss = c[j - 1] - sl, ss - c[j - 1]
    vl, vs = np.isfinite(sl), np.isfinite(ss)
    k = int(thr_l[vl].sum() + thr_s[vs].sum())
    nn = int(vl.sum() + vs.sum())
    exc = np.r_[((sl - o[j]) / Sl)[vl & thr_l], ((o[j] - ss) / Ss)[vs & thr_s]]
    stop_rows.append(dict(src=src, series=ser, tf=tf, cat="ordinary bar", n_pos=nn, k_through=k, p_through=k / nn,
                          p_lo=wilson(k, nn)[0], p_hi=wilson(k, nn)[1], exc_R_med=np.median(exc) if len(exc) else np.nan,
                          exc_R_mean=exc.mean() if len(exc) else np.nan))
G = pd.DataFrame(gap_rows)
for (src, ser, tf, cat), g in G.groupby(["src", "series", "tf", "cat"]):
    thr = np.r_[g.thr_l.values[np.isfinite(g.S_l.values)], g.thr_s.values[np.isfinite(g.S_s.values)]]
    exc = np.r_[g.exc_l.values[g.thr_l.values & np.isfinite(g.S_l.values)], g.exc_s.values[g.thr_s.values & np.isfinite(g.S_s.values)]]
    k, nn = int(thr.sum()), len(thr)
    stop_rows.append(dict(src=src, series=ser, tf=tf, cat=cat, n_pos=nn, k_through=k, p_through=k / nn if nn else np.nan,
                          p_lo=wilson(k, nn)[0], p_hi=wilson(k, nn)[1], exc_R_med=np.median(exc) if len(exc) else np.nan,
                          exc_R_mean=exc.mean() if len(exc) else np.nan))
G.to_csv(L.RES + "/p4_gaps.csv", index=False, float_format="%.5g")
SR = pd.DataFrame(stop_rows)
SR.to_csv(L.RES + "/p4_gap_stops.csv", index=False, float_format="%.5g")

gs = []
for (src, ser, tf, cat), g in G.groupby(["src", "series", "tf", "cat"]):
    a = np.abs(g.gap_atr1h.values)
    a = a[np.isfinite(a)]
    gs.append(dict(src=src, series=ser, tf=tf, cat=cat, n=len(g), period=f"{g.pre.min().date()}..{g.pre.max().date()}",
                   abs_tk_med=np.median(np.abs(g.gap_tk)), abs_tk_p90=np.percentile(np.abs(g.gap_tk), 90),
                   abs_atr1h_med=np.median(a) if len(a) else np.nan, abs_atr1h_p90=np.percentile(a, 90) if len(a) else np.nan,
                   abs_datr_med=np.nanmedian(np.abs(g.gap_datr)),
                   f_ge1tick=np.mean(np.abs(g.gap_tk) >= 1), f_ge025=np.mean(a >= 0.25) if len(a) else np.nan,
                   f_ge05=np.mean(a >= 0.5) if len(a) else np.nan, f_ge1=np.mean(a >= 1.0) if len(a) else np.nan))
GS = pd.DataFrame(gs)
GS.to_csv(L.RES + "/p4_gap_summary.csv", index=False, float_format="%.5g")
say("== A8 gaps (session breaks; 1h series, 5m sensitivity) ==")
say(GS.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
say("\n== gap-through of the primary swing stop (p=3, buf max(2tk,0.1ATR)) at the pre-gap bar vs ordinary bars ==")
say(SR.to_string(index=False, float_format=lambda x: f"{x:.4f}"))

# ------------------------------------------------------------------------------------------- RTH gaps (1m sources)
rth_rows = []
for src, ser in (("NQL", "NQ"), ("C1M", "ES"), ("C1M", "NQ"), ("C1M", "YM"), ("C1M", "RTY")):
    d = L.load_series(src, ser, "1m")
    tick = TICK[ser]
    d1h = L.load_series(src, ser, "1h")
    a1h, _ = L.wilder_atr(d1h.high.values.astype(float), d1h.low.values.astype(float), d1h.close.values.astype(float), 14)
    a1h_s = pd.Series(a1h, index=d1h.ts + pd.Timedelta(hours=1))
    datr = daily_atr_map(d1h)
    date = d.ts.dt.normalize()
    mins = d.ts.dt.hour * 60 + d.ts.dt.minute
    opn = d[mins == 570].copy()
    pre = d[mins < 960].groupby(date[mins < 960]).tail(1)
    pre_by_date = pd.Series(pre.close.values, index=date[pre.index].values)
    pre_ts = pd.Series(pre.ts.values, index=date[pre.index].values)
    dates = pre_by_date.index.values
    for _, r in opn.iterrows():
        dd = r.ts.normalize()
        k = np.searchsorted(dates, np.datetime64(dd)) - 1
        if k < 0 or r.ts.dayofweek > 4:
            continue
        pc = pre_by_date.iloc[k]
        pts = pre_ts.iloc[k]
        if (dd - pd.Timestamp(dates[k])).days > 4 or pd.Timestamp(pts).hour < 15:
            continue
        A = a1h_s.asof(r.ts)
        g = r.open - pc
        rth_rows.append(dict(src=src, series=ser, date=dd, gap_tk=g / tick, gap_atr1h=g / A if A > 0 else np.nan,
                             gap_datr=g / datr.asof(dd - pd.Timedelta(hours=1))))
RT = pd.DataFrame(rth_rows)
RT.to_csv(L.RES + "/p4_rth_gaps.csv", index=False, float_format="%.5g")
rs = []
for (src, ser), g in RT.groupby(["src", "series"]):
    a = np.abs(g.gap_atr1h.values)
    a = a[np.isfinite(a)]
    row = dict(src=src, series=ser, n=len(g), period=f"{g.date.min().date()}..{g.date.max().date()}",
               abs_tk_med=np.median(np.abs(g.gap_tk)), abs_atr1h_med=np.median(a), abs_atr1h_p90=np.percentile(a, 90),
               f_ge025=np.mean(a >= .25), f_ge05=np.mean(a >= .5), f_ge1=np.mean(a >= 1), f_ge2=np.mean(a >= 2))
    for kS in (0.5, 1.0, 2.0):  # fixed stop k ATR1h on the side the gap moves against (random direction: half)
        thr = a >= kS
        row[f"p_thr_{kS}ATR_randomdir"] = thr.mean() / 2
        row[f"exc_R_{kS}ATR_med"] = np.median((a[thr] - kS) / kS) if thr.any() else np.nan
    rs.append(row)
RS = pd.DataFrame(rs)
RS.to_csv(L.RES + "/p4_rth_summary.csv", index=False, float_format="%.5g")
say("\n== RTH gaps: O(09:30) - C(last 1m bar before 16:00 of the previous weekday) ==")
say(RS.to_string(index=False, float_format=lambda x: f"{x:.3f}"))

# ------------------------------------------------------------------------------------------- B) scheduled events
FOMC = pd.to_datetime(["2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20", "2023-11-01",
                       "2023-12-13", "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18",
                       "2024-11-07", "2024-12-18", "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30",
                       "2025-09-17", "2025-10-29", "2025-12-10"])
ev_rows, dec_rows = [], []


def boot_ratio(x_ev, x_ct, reps=2000):
    """ratio of means, day-level bootstrap (days independent)."""
    x_ev, x_ct = np.asarray(x_ev), np.asarray(x_ct)
    if len(x_ev) < 3 or len(x_ct) < 3:
        return np.nan, np.nan, np.nan
    bi = rng.integers(0, len(x_ev), (reps, len(x_ev)))
    bc = rng.integers(0, len(x_ct), (reps, len(x_ct)))
    r = x_ev[bi].mean(1) / x_ct[bc].mean(1)
    return x_ev.mean() / x_ct.mean(), np.percentile(r, 2.5), np.percentile(r, 97.5)


for src, ser in (("NQL", "NQ"), ("C1M", "ES"), ("C1M", "NQ"), ("C1M", "YM"), ("C1M", "RTY"), ("C1M", "GC"), ("C1M", "CL")):
    d = L.load_series(src, ser, "1m")
    tick = TICK[ser]
    h, l, c, o = (d[k].values.astype(float) for k in ("high", "low", "close", "open"))
    pc = np.r_[np.nan, c[:-1]]
    tr = np.maximum(h, pc) - np.minimum(l, pc)
    d["tr"] = tr / tick
    d["date"] = d.ts.dt.normalize()
    d["mod"] = d.ts.dt.hour * 60 + d.ts.dt.minute
    d["dow"] = d.ts.dt.dayofweek
    wk = d[d.dow <= 4]
    piv = wk.pivot_table(index="date", columns="mod", values="tr", aggfunc="first")
    dow = pd.Series(piv.index.dayofweek, index=piv.index)
    first_fri = (dow == 4) & (piv.index.day <= 7)
    is_fomc = pd.Series(piv.index.isin(FOMC), index=piv.index)
    # 5m features for stop tests
    d5 = L.load_series(src, ser, "5m")
    F5 = L.base_features(d5, tick)
    t5 = pd.Series(np.arange(len(d5)), index=d5.ts)
    ts1 = d.ts.values

    def stop_test(days, rel_mod):
        """stop set at the 5m bar [rel-5, rel) close; hit within 30 min on 1m bars; excess on the breach bar."""
        hits, exc_R, exc_tk, n = 0, [], [], 0
        for dd in days:
            tb = dd + pd.Timedelta(minutes=rel_mod - 5)
            if tb not in t5.index:
                continue
            i5 = t5[tb]
            for side in (1, -1):
                stp = F5["sl_p3"][i5] if side > 0 else F5["ss_p3"][i5]
                if not np.isfinite(stp):
                    continue
                S = abs(F5["c"][i5] - stp)
                a = np.searchsorted(ts1, np.datetime64(dd + pd.Timedelta(minutes=rel_mod)))
                b = np.searchsorted(ts1, np.datetime64(dd + pd.Timedelta(minutes=rel_mod + 30)))
                if b <= a:
                    continue
                n += 1
                seg_l, seg_h, seg_o = l[a:b], h[a:b], o[a:b]
                hit = np.flatnonzero(seg_l <= stp) if side > 0 else np.flatnonzero(seg_h >= stp)
                if len(hit):
                    hits += 1
                    j = hit[0]
                    worst = seg_l[j] if side > 0 else seg_h[j]
                    e = abs(worst - stp)
                    exc_R.append(e / S)
                    exc_tk.append(e / tick)
        return n, hits, exc_R, exc_tk

    cats = []
    if ser == "NQ" and src == "NQL":
        cats.append(("FOMC 14:00", 840, is_fomc.values, (~is_fomc.values) & (dow.values <= 4), 780, 810))
    cats.append(("08:30 first Friday (NFP proxy)", 510, first_fri.values, (~first_fri.values), 480, 510))
    cats.append(("08:30 Thursday (claims)", 510, (dow == 3).values, (dow <= 2).values, 480, 510))
    cats.append(("08:30 all weekdays", 510, np.ones(len(piv), bool), None, 480, 510))
    for name, mod, ev, ct, b0, b1 in cats:
        win = [m for m in range(mod, mod + 5) if m in piv.columns]
        base = [m for m in range(b0, b1) if m in piv.columns]
        x = piv[win].mean(1)
        xb = piv[base].mean(1)
        okd = x.notna() & xb.notna()
        evd = ev & okd.values
        row = dict(src=src, series=ser, event=name, n_ev_days=int(evd.sum()), tr5_ev_tk=x[evd].mean())
        if ct is not None:
            ctd = ct & okd.values
            rr, lo, hi = boot_ratio(x[evd].values, x[ctd].values)
            row.update(n_ct_days=int(ctd.sum()), tr5_ct_tk=x[ctd].mean(), ratio_vs_otherdays=rr, r_lo=lo, r_hi=hi)
        ratio_same = (x[evd] / xb[evd]).replace([np.inf], np.nan).dropna()
        row["ratio_vs_sameday_pre_med"] = ratio_same.median()
        row["ratio_vs_sameday_pre_mean"] = ratio_same.mean()
        ne, he, xe, xt = stop_test(piv.index[evd], mod)
        row.update(stop_n_ev=ne, stop_p_ev=he / ne if ne else np.nan, stop_p_ev_lo=wilson(he, ne)[0], stop_p_ev_hi=wilson(he, ne)[1],
                   exc_R_med_ev=np.median(xe) if xe else np.nan, exc_tk_med_ev=np.median(xt) if xt else np.nan,
                   exc_tk_p90_ev=np.percentile(xt, 90) if xt else np.nan)
        if ct is not None:
            nc, hc, xc, xct = stop_test(piv.index[ctd], mod)
            row.update(stop_n_ct=nc, stop_p_ct=hc / nc if nc else np.nan, stop_p_ct_lo=wilson(hc, nc)[0], stop_p_ct_hi=wilson(hc, nc)[1],
                       exc_R_med_ct=np.median(xc) if xc else np.nan, exc_tk_med_ct=np.median(xct) if xct else np.nan)
        ev_rows.append(row)
        # decay profile (descriptive, not pre-registered): median ratio of 1m TR at offset k to same-day baseline mean
        for k in list(range(-10, 0)) + list(range(0, 121)):
            m = mod + k
            if m not in piv.columns:
                continue
            rat = (piv.loc[evd, m] / xb[evd]).replace([np.inf], np.nan).dropna()
            dec_rows.append(dict(src=src, series=ser, event=name, offset_min=k, med_ratio=rat.median(), n=len(rat)))
    print(src, ser, "events done", flush=True)
EV = pd.DataFrame(ev_rows)
EV.to_csv(L.RES + "/p4_events.csv", index=False, float_format="%.5g")
DEC = pd.DataFrame(dec_rows)
DEC.to_csv(L.RES + "/p4_event_decay.csv", index=False, float_format="%.4g")
say("\n== A8 scheduled events: mean 1m TR in [release, +5 min) ==")
say(EV.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
# decay summary: first offset after which the median ratio stays below 1.5 (for 10 consecutive minutes)
say("\n== decay (descriptive): first offset >= 0 from which median ratio < 1.5 for 10 consecutive minutes ==")
for (src, ser, ev), g in DEC.groupby(["src", "series", "event"]):
    g = g[g.offset_min >= 0].sort_values("offset_min")
    below = (g.med_ratio.values < 1.5).astype(int)
    run = np.convolve(below, np.ones(10, int), "valid")
    k = np.flatnonzero(run == 10)
    off = g.offset_min.values[k[0]] if len(k) else None
    pk = g.med_ratio.values[:5].max()
    say(f"{src} {ser} {ev}: peak median ratio (first 5 min) {pk:.2f}; below 1.5 from +{off} min")
open(L.RES + "/p4_summary.txt", "w").write("\n".join(lines) + "\n")
