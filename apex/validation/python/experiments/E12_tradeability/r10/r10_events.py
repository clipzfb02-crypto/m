"""R10 (red team) checks on E12 Part 4 events, NQL NQ 1m 2023-2025. Same definitions as e12_part4.py
(mean 1m TR in [t, t+5), ratio of means vs control days with a day bootstrap; primary 5m swing stop at the bar that closes at t,
hit within 30 min on 1m bars). Adds:
 (1) the 1m-resolution LOWER bound of stop slippage (breach bar opens beyond the stop -> fill at the open, else at the stop),
     next to E12's UPPER bound (extreme of the breach bar beyond the stop);
 (2) per-day hit rate (a long OR a short stop hit) next to E12's per-position rate;
 (3) an NFP-date sensitivity: actual BLS release dates as recalled by the reviewer [UNVERIFIED: bls.gov not reachable here]
     instead of the 'first Friday' proxy."""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import e12lib as L

rng = np.random.default_rng(20261203)
FOMC = pd.to_datetime(["2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20", "2023-11-01",
                       "2023-12-13", "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18",
                       "2024-11-07", "2024-12-18", "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30",
                       "2025-09-17", "2025-10-29", "2025-12-10"])
# first Fridays 2023-01..2025-12 that were NOT NFP release days, and the actual releases that replaced them (reviewer's
# recollection of the BLS schedule; 2025-10/11 releases were cancelled or delayed by the federal shutdown) [UNVERIFIED]
NOT_NFP = pd.to_datetime(["2023-03-03", "2023-12-01", "2024-03-01", "2025-01-03", "2025-07-04", "2025-10-03", "2025-11-07",
                          "2025-12-05"])
EXTRA_NFP = pd.to_datetime(["2023-03-10", "2023-12-08", "2024-03-08", "2025-01-10", "2025-07-03", "2025-11-20"])

d = L.load_series("NQL", "NQ", "1m"); tick = 0.25
h, l, c, o = (d[k].values.astype(float) for k in ("high", "low", "close", "open"))
pc = np.r_[np.nan, c[:-1]]
d["tr"] = (np.maximum(h, pc) - np.minimum(l, pc)) / tick
d["date"] = d.ts.dt.normalize(); d["mod"] = d.ts.dt.hour * 60 + d.ts.dt.minute
wk = d[d.ts.dt.dayofweek <= 4]
piv = wk.pivot_table(index="date", columns="mod", values="tr", aggfunc="first")
idx = piv.index
d5 = L.load_series("NQL", "NQ", "5m"); F5 = L.base_features(d5, tick)
t5 = pd.Series(np.arange(len(d5)), index=d5.ts); ts1 = d.ts.values


def stop_test(days, mod):
    n = 0; hits = 0; up, lo = [], []; per_day = []
    for dd in days:
        tb = dd + pd.Timedelta(minutes=mod - 5)
        if tb not in t5.index:
            continue
        i5 = t5[tb]; any_hit = False; any_pos = False
        for side in (1, -1):
            stp = F5["sl_p3"][i5] if side > 0 else F5["ss_p3"][i5]
            if not np.isfinite(stp):
                continue
            S = abs(F5["c"][i5] - stp)
            a = np.searchsorted(ts1, np.datetime64(dd + pd.Timedelta(minutes=mod)))
            b = np.searchsorted(ts1, np.datetime64(dd + pd.Timedelta(minutes=mod + 30)))
            if b <= a:
                continue
            n += 1; any_pos = True
            hit = np.flatnonzero(l[a:b] <= stp) if side > 0 else np.flatnonzero(h[a:b] >= stp)
            if len(hit):
                hits += 1; any_hit = True; j = a + hit[0]
                up.append(abs((l[j] if side > 0 else h[j]) - stp) / S)
                lo.append(max((stp - o[j]) if side > 0 else (o[j] - stp), 0.0) / S)
        if any_pos:
            per_day.append(any_hit)
    return n, hits, np.array(up), np.array(lo), np.array(per_day)


def ratio(ev_mask, ct_mask, mod):
    win = [m for m in range(mod, mod + 5) if m in piv.columns]
    x = piv[win].mean(1)
    ok = x.notna().values
    xe, xc = x[ev_mask & ok].values, x[ct_mask & ok].values
    bi = rng.integers(0, len(xe), (2000, len(xe))); bc = rng.integers(0, len(xc), (2000, len(xc)))
    r = xe[bi].mean(1) / xc[bc].mean(1)
    return xe.mean() / xc.mean(), np.percentile(r, 2.5), np.percentile(r, 97.5), int((ev_mask & ok).sum())


def decay_below(ev_mask, mod, b0, b1):
    base = piv[[m for m in range(b0, b1) if m in piv.columns]].mean(1)
    med = []
    for k in range(0, 121):
        m = mod + k
        med.append(np.nanmedian((piv.loc[ev_mask, m] / base[ev_mask]).replace([np.inf], np.nan)) if m in piv.columns else np.nan)
    below = (np.array(med) < 1.5).astype(int)
    run = np.convolve(below, np.ones(10, int), "valid")
    k = np.flatnonzero(run == 10)
    return (int(k[0]) if len(k) else None), med


dow = idx.dayofweek
first_fri = (dow == 4) & (idx.day <= 7)
nfp = (first_fri & ~idx.isin(NOT_NFP)) | idx.isin(EXTRA_NFP)
fomc = idx.isin(FOMC)
print(f"days: first Fridays {first_fri.sum()}, of which not NFP (recalled) {int((first_fri & idx.isin(NOT_NFP)).sum())}; "
      f"actual-NFP set {nfp.sum()} (in data)")
rows = []
for name, ev, ct, mod, b0, b1 in (("FOMC 14:00", fomc, ~fomc, 840, 780, 810),
                                  ("08:30 first Friday (E12 proxy)", first_fri, ~first_fri, 510, 480, 510),
                                  ("08:30 NFP actual dates [recalled, unverified]", nfp, ~nfp & ~first_fri, 510, 480, 510),
                                  ("08:30 first Fridays that were not NFP", first_fri & idx.isin(NOT_NFP), ~first_fri & ~nfp, 510, 480, 510)):
    rr, lo_, hi_, ne = ratio(ev, ct, mod)
    n, k, up, lo, pdays = stop_test(idx[ev], mod)
    off, _ = decay_below(ev, mod, b0, b1)
    rows.append(dict(event=name, n_days=ne, tr5_ratio=round(rr, 2), ci=f"[{lo_:.2f}, {hi_:.2f}]",
                     p_hit_per_position=round(k / n, 3) if n else np.nan, p_hit_per_day=round(pdays.mean(), 3) if len(pdays) else np.nan,
                     excess_R_med_upper=round(np.median(up), 2) if len(up) else np.nan,
                     excess_R_med_lower_1m=round(np.median(lo), 2) if len(lo) else np.nan,
                     share_breach_bar_opens_beyond=round(np.mean(lo > 0), 3) if len(lo) else np.nan,
                     below_1p5_from_min=off))
nc, kc, upc, loc, pdc = stop_test(idx[~fomc], 840)
rows.append(dict(event="control 14:00 (non-FOMC weekdays)", n_days=int((~fomc).sum()), p_hit_per_position=round(kc / nc, 3),
                 p_hit_per_day=round(pdc.mean(), 3), excess_R_med_upper=round(np.median(upc), 2),
                 excess_R_med_lower_1m=round(np.median(loc), 2), share_breach_bar_opens_beyond=round(np.mean(loc > 0), 3)))
nc, kc, upc, loc, pdc = stop_test(idx[~first_fri], 510)
rows.append(dict(event="control 08:30 (not first Friday)", n_days=int((~first_fri).sum()), p_hit_per_position=round(kc / nc, 3),
                 p_hit_per_day=round(pdc.mean(), 3), excess_R_med_upper=round(np.median(upc), 2),
                 excess_R_med_lower_1m=round(np.median(loc), 2), share_breach_bar_opens_beyond=round(np.mean(loc > 0), 3)))
R = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(R.to_string(index=False))
