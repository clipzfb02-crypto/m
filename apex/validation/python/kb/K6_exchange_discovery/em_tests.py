"""EM-T1 (two vendors, same contract), EM-T2 (vendor 1h vs sum of 1m), EM-T3 (mechanics visible in OHLCV).
Design fixed in PREREG.md; deviations are recorded in RESULTS.md."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from k6common import A, dump, NY

TICK = {"MES": 0.25, "MNQ": 0.25, "ES": 0.25, "NQ": 0.25, "YM": 1.0, "RTY": 0.1, "CL": 0.01, "MBT": 5.0, "GC": 0.1}


def et(t_ms):
    return pd.to_datetime(t_ms, unit="ms", utc=True).tz_convert(NY)


# ------------------------------------------------------------------ EM-T1
def em_t1(a, b):
    fa = A.load(a, "1m", clean=True); fb = A.load(b, "1m", clean=True)
    t0 = max(fa.time.min(), fb.time.min()); t1 = min(fa.time.max(), fb.time.max())
    fa = fa[(fa.time >= t0) & (fa.time <= t1)].set_index("time"); fb = fb[(fb.time >= t0) & (fb.time <= t1)].copy()
    days = np.unique(et(fb.time.to_numpy()).normalize())
    # shift selection window (deviation: first half of the overlap for both pairs; see RESULTS.md)
    sel_end = int(pd.Timestamp(days[len(days) // 2]).tz_convert("UTC").value // 10 ** 6)
    shifts = {}
    for s in (-2, -1, 0, 1, 2):
        g = fb.copy(); g["time"] = g.time + s * 60_000; g = g.set_index("time")
        m = fa.join(g, how="inner", lsuffix="_a", rsuffix="_b")
        m = m[m.index < sel_end]
        shifts[s] = float((m.close_a == m.close_b).mean())
    best = max(shifts, key=shifts.get)
    g = fb.copy(); g["time"] = g.time + best * 60_000; g = g.set_index("time")
    union = fa.index.union(g.index)
    m = fa.join(g, how="inner", lsuffix="_a", rsuffix="_b")
    tick = TICK[a]
    res = {"pair": f"{a} vs {b}", "overlap": [str(et(t0)), str(et(t1))], "shift_eq_close_share": shifts,
           "best_shift_min": best, "n_union": int(len(union)), "n_matched": int(len(m)),
           "only_a_share": float(len(fa.index.difference(g.index)) / len(union)),
           "only_b_share": float(len(g.index.difference(fa.index)) / len(union))}
    for c in ("open", "high", "low", "close"):
        res[f"eq_{c}"] = float((m[f"{c}_a"] == m[f"{c}_b"]).mean())
    dclose = (m.close_a - m.close_b).abs() / tick
    res["dclose_ticks_median"] = float(dclose.median()); res["dclose_ticks_p99"] = float(dclose.quantile(0.99))
    res["dclose_ticks_max"] = float(dclose.max())
    va, vb = m.volume_a.to_numpy(float), m.volume_b.to_numpy(float)
    res["eq_volume"] = float(np.mean(va == vb))
    pos = (va > 0) & (vb > 0)
    ratio = vb[pos] / va[pos]
    res["vol_ratio_b_over_a"] = {"median": float(np.median(ratio)), "q25": float(np.quantile(ratio, 0.25)),
                                 "q75": float(np.quantile(ratio, 0.75)), "share_within_1pct": float(np.mean(np.abs(ratio - 1) <= 0.01))}
    res["corr_log1p_volume"] = float(np.corrcoef(np.log1p(va), np.log1p(vb))[0, 1])
    # daily totals over the matched minutes and over each vendor's own bars
    dd = pd.DataFrame({"d": (et(m.index.to_numpy()) + pd.Timedelta(hours=6)).normalize(), "va": va, "vb": vb})
    tot = dd.groupby("d").sum()
    tot = tot[(tot.va > 0)]
    r = tot.vb / tot.va
    res["daily_total_ratio_matched"] = {"median": float(r.median()), "min": float(r.min()), "max": float(r.max()), "days": int(len(r))}
    # where do volume mismatches sit: RTH vs ETH
    em = et(m.index.to_numpy()); emin = em.hour * 60 + em.minute
    rth = (emin >= 570) & (emin < 960)
    res["eq_volume_RTH"] = float(np.mean(va[rth] == vb[rth])); res["eq_volume_ETH"] = float(np.mean(va[~rth] == vb[~rth]))
    # minutes present in only one vendor: what volume do they carry?
    oa = fa.loc[fa.index.difference(g.index)]; ob = g.loc[g.index.difference(fa.index)]
    res["only_a_volume_median"] = float(oa.volume.median()) if len(oa) else None
    res["only_b_volume_median"] = float(ob.volume.median()) if len(ob) else None
    return res


# ------------------------------------------------------------------ EM-T2
def em_t2(sym):
    f1 = A.load(sym, "1m", clean=True)
    src = "1h"
    try:
        h = A.load(sym, "1h", clean=True)
        derived = A.meta(sym)["files"]["1h"].get("derived_from")
    except Exception:
        h, derived = None, None
    if derived == "1m":   # the 1h file is rebuilt from 1m; use the excluded vendor variant
        h = A.load(sym, "1h_vendor", clean=False, allow_excluded=True); src = "1h_vendor (excluded variant)"
    h = h[(h.time >= f1.time.min()) & (h.time + 3_600_000 <= f1.time.max() + 60_000)]
    hb = (f1.time // 3_600_000) * 3_600_000
    agg = f1.groupby(hb).agg(v=("volume", "sum"), n=("volume", "size"), c=("close", "last"), lt=("time", "max"))
    m = h.set_index("time").join(agg, how="inner")
    full = m[m.n == 60]
    ratio = full.v / full.volume
    res = {"sym": sym, "h_source": src, "h_derived_from": derived, "hours_matched": int(len(m)), "hours_full60": int(len(full)),
           "ratio_sum1m_over_1h": {"median": float(ratio.median()), "q05": float(ratio.quantile(0.05)),
                                   "q95": float(ratio.quantile(0.95))},
           "share_within_1pct": float(np.mean(np.abs(ratio - 1) <= 0.01)),
           "share_exact": float(np.mean(full.v == full.volume)),
           "close_eq_share": float(np.mean(full.c == full.close)),
           "close_diff_ticks_median": float(((full.c - full.close).abs() / TICK.get(sym, 0.25)).median())}
    return res


# ------------------------------------------------------------------ EM-T3
def halt_and_missing(sym):
    f = A.load(sym, "1m", clean=False)
    e = et(f.time.to_numpy()); emin = (e.hour * 60 + e.minute).to_numpy(); dow = e.dayofweek.to_numpy()
    halt_bars = int(np.sum((emin >= 1020) & (emin < 1080) & (dow <= 3)))
    # expected grid: every minute from first to last bar while Globex is open (Sun 18:00 -> Fri 17:00 ET, minus 17:00-17:59)
    T = np.arange(f.time.min(), f.time.max() + 60_000, 60_000)
    E = et(T); m = (E.hour * 60 + E.minute).to_numpy(); d = E.dayofweek.to_numpy()
    open_ = ~((m >= 1020) & (m < 1080))
    open_ &= ~(d == 5)                                  # Saturday
    open_ &= ~((d == 6) & (m < 1080))                   # Sunday before 18:00
    open_ &= ~((d == 4) & (m >= 1020))                  # Friday after 17:00
    present = np.isin(T, f.time.to_numpy())
    rth = (m >= 570) & (m < 960) & (d <= 4)
    gd = (E + pd.Timedelta(hours=6)).normalize()
    miss = open_ & ~present
    by_day = pd.Series(miss).groupby(gd).sum()
    exp_day = pd.Series(open_).groupby(gd).sum()
    worst = (by_day / exp_day.replace(0, np.nan)).sort_values(ascending=False).head(6)
    # runs of >= 2 consecutive missing minutes inside open time during RTH
    return {"sym": sym, "bars": int(len(f)), "halt_bars_17ET_MonThu": halt_bars,
            "missing_share_all_open": float(miss.sum() / open_.sum()),
            "missing_share_RTH": float((miss & rth).sum() / (open_ & rth).sum()),
            "missing_share_ETH": float((miss & ~rth).sum() / (open_ & ~rth).sum()),
            "worst_days": {str(k)[:10]: round(float(v), 3) for k, v in worst.items()}}


def limit_proximity_1m(sym, offset=None, label=None):
    """ETH excursion from the prior Globex day's 15:59-bar close (proxy for the 16:00 ET reference), and the largest
    trailing-60-minute close-to-close range in ETH. For back-adjusted NQL, an optional constant offset converts to an
    approximate unadjusted level (only valid inside the contract period where it was measured)."""
    f = A.load(sym, "1m", clean=True)
    e = et(f.time.to_numpy()); emin = (e.hour * 60 + e.minute).to_numpy()
    f = f.assign(emin=emin, gday=(e + pd.Timedelta(hours=6)).normalize().tz_localize(None))
    ref = f[f.emin == 959].set_index("gday").close
    days = np.sort(f.gday.unique())
    prev = pd.Series(ref.reindex(days).to_numpy(), index=days).shift(1)  # strictly previous Globex day
    eth = f[(f.emin >= 1080) | (f.emin < 570)]
    g = eth.groupby("gday").agg(hi=("high", "max"), lo=("low", "min"))
    g["ref"] = prev.reindex(g.index)
    g = g.dropna()
    add = offset or 0.0
    g["up_pct"] = 100 * ((g.hi + add) / (g.ref + add) - 1); g["dn_pct"] = 100 * ((g.lo + add) / (g.ref + add) - 1)
    big = g[(g.up_pct.abs() >= 5) | (g.dn_pct.abs() >= 5)]
    # rolling 60-minute close range in ETH (time-based window)
    s = eth.set_index(pd.to_datetime(eth.time, unit="ms"))["close"] + add
    mx = s.rolling("60min").max(); mn = s.rolling("60min").min()
    rng = 100 * (mx / mn - 1)
    top = rng.sort_values(ascending=False)
    flagged = rng[rng >= 3.5]
    # after each first-crossing, are there >= 2 consecutive missing minutes in the next 10 minutes?
    tset = set(f.time.to_numpy().tolist())
    events = []
    last = None
    for ts in flagged.index:
        if last is not None and (ts - last) < pd.Timedelta("60min"):
            continue
        last = ts
        t0 = int(ts.value // 10 ** 6)
        miss = [((t0 + 60_000 * j) not in tset) for j in range(1, 11)]
        run2 = any(miss[j] and miss[j + 1] for j in range(9))
        events.append({"time_utc": str(ts), "range_pct": round(float(rng.loc[ts]), 3), "missing_next10": int(sum(miss)),
                       "two_consecutive_missing": bool(run2)})
    return {"sym": label or sym, "days": int(len(g)), "offset_points": add,
            "max_up_pct": float(g.up_pct.max()), "max_up_day": str(g.up_pct.idxmax())[:10],
            "max_dn_pct": float(g.dn_pct.min()), "max_dn_day": str(g.dn_pct.idxmin())[:10],
            "days_abs_ge_5pct": {str(k)[:10]: [round(u, 2), round(d_, 2)] for k, u, d_ in zip(big.index, big.up_pct, big.dn_pct)},
            "days_reach_7pct": int(((g.up_pct >= 7) | (g.dn_pct <= -7)).sum()),
            "top_60min_ranges_pct": [(str(i), round(float(v), 3)) for i, v in top.head(5).items()],
            "windows_ge_3p5pct_first_crossings": events}


def limit_proximity_1h(sym):
    h = A.load(sym, "1h", clean=True)
    e = et(h.time.to_numpy()); hr = e.hour.to_numpy()
    h = h.assign(hr=hr, gday=(e + pd.Timedelta(hours=6)).normalize().tz_localize(None))
    ref = h[h.hr == 15].set_index("gday").close          # 15:00-16:00 ET bar close = 16:00 ET
    days = np.sort(h.gday.unique())
    prev = pd.Series(ref.reindex(days).to_numpy(), index=days).shift(1)
    eth = h[(h.hr >= 18) | (h.hr < 9)]
    g = eth.groupby("gday").agg(hi=("high", "max"), lo=("low", "min")); g["ref"] = prev.reindex(g.index); g = g.dropna()
    g["up_pct"] = 100 * (g.hi / g.ref - 1); g["dn_pct"] = 100 * (g.lo / g.ref - 1)
    big = g[(g.up_pct.abs() >= 3) | (g.dn_pct.abs() >= 3)]
    return {"sym": sym + "_1h_vendor", "days": int(len(g)), "max_up_pct": float(g.up_pct.max()),
            "max_up_day": str(g.up_pct.idxmax())[:10], "max_dn_pct": float(g.dn_pct.min()),
            "max_dn_day": str(g.dn_pct.idxmin())[:10],
            "days_abs_ge_3pct": {str(k)[:10]: [round(u, 2), round(d_, 2)] for k, u, d_ in zip(big.index, big.up_pct, big.dn_pct)},
            "days_reach_7pct": int(((g.up_pct >= 7) | (g.dn_pct <= -7)).sum())}


if __name__ == "__main__":
    out = {"EM_T1": {}, "EM_T2": {}, "EM_T3": {"halt_missing": {}, "limits": {}}}
    for a, b in (("MES", "MES_SK"), ("MNQ", "MNQ_SK")):
        r = em_t1(a, b); out["EM_T1"][r["pair"]] = r; print(r)
    for s in ("ES", "NQ", "YM", "RTY", "CL"):
        try:
            r = em_t2(s)
        except Exception as ex:  # report, do not hide
            r = {"sym": s, "error": repr(ex)}
        out["EM_T2"][s] = r; print(r)
    for s in ("ES", "NQ", "YM", "RTY", "MES", "MNQ", "MBT", "CL", "GC"):
        r = halt_and_missing(s); out["EM_T3"]["halt_missing"][s] = r; print(r)
    out["EM_T3"]["limits"]["NQL_adjusted"] = limit_proximity_1m("NQL", label="NQL (back-adjusted levels)")
    out["EM_T3"]["limits"]["NQL_offset_-708.5"] = limit_proximity_1m("NQL", offset=-708.5,
                                                                      label="NQL with -708.5 offset (valid only 2025-03..06 contract period)")
    for s in ("ES", "NQ"):
        out["EM_T3"]["limits"][s + "_1m_2026"] = limit_proximity_1m(s)
        out["EM_T3"]["limits"][s + "_1h"] = limit_proximity_1h(s)
    for k, v in out["EM_T3"]["limits"].items():
        print(k, {kk: vv for kk, vv in v.items() if kk != "windows_ge_3p5pct_first_crossings"})
        print("   3.5% windows:", v.get("windows_ge_3p5pct_first_crossings"))
    dump("em_tests.json", out)
