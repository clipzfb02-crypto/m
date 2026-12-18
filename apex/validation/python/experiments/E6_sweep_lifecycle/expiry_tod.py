# EXPLORATORY (Part C): the pre-registered reach baseline S(d) is unconditional on time of day. Levels of a given
# age and source are sampled at characteristic clock times (e.g. a prior-day level at age 0 only on the day's last
# bar), so S(d) can confound age/source with intraday seasonality. This script recomputes the A.4-6(a) expiry edge
# and the approach edges with an hour-of-day-matched baseline S_hod(d, H) (same dataset, split, H and ET bar hour).
import json, pickle, sys
import numpy as np, pandas as pd
import e6lib as L
from analyze import Boot, ratio, S_lookup, AGE_DAYS, AGE_BARS


def hod_tables(o, df, H):
    """Sorted excursions per (split, hour) for S_hod."""
    b = o["bars"]; h, l, c, atr, seg = b["high"], b["low"], b["close"], b["atr"], b["seg"]
    fmx, fmn = L.fwd_ext(h, l, seg, H)
    up = (fmx - c) / atr; dn = (c - fmn) / atr
    hr = df.t.dt.hour.values
    tab = {}
    for sp in (0, 1):
        m = (b["bar_split"] == sp) & np.isfinite(up) & np.isfinite(dn)
        for hh in range(24):
            mm = m & (hr == hh)
            if mm.sum() >= 30:
                tab[(sp, hh)] = np.sort(np.r_[up[mm], dn[mm]])
    return tab, hr


def S_hod(tab, sp, hrs, d):
    out = np.full(len(d), np.nan)
    for hh in np.unique(hrs):
        k = (sp, int(hh))
        if k not in tab:
            continue
        m = hrs == hh
        u = tab[k]
        out[m] = 1.0 - np.searchsorted(u, d[m], side="right") / len(u)
    return out


res = {}
for tf in (sys.argv[1:] or L.TFS):
    objs = {nm: pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb")) for nm in L.DATASETS[tf]}
    alld = np.unique(np.concatenate([o["bars"]["dates"] for o in objs.values()]))
    B = Boot(alld, 1 if tf == "5m" else 2)
    rows = []
    for nm, o in objs.items():
        df = L.load(nm, tf)
        tab20, hr = hod_tables(o, df, 20)
        sm = o["sm"]
        for sp in (0, 1):
            m = (sm.split.values == sp) & (sm.d.values >= 0.25) & (sm.d.values <= 4.0) & (sm.r20.values >= 0)
            s = sm[m]
            d = s.d.values.astype(float)
            hrs = hr[s.t.values]
            rows.append(pd.DataFrame({"ds": nm, "sp": sp, "r": s.r20.values.astype(float), "S": S_lookup(o, sp, 20, d),
                                      "Sh": S_hod(tab20, sp, hrs, d), "age_days": s.age_days.values,
                                      "age_bars": s.age_bars.values, "src": s.src.values, "date": s.date.values,
                                      "d": d}))
    X = pd.concat(rows, ignore_index=True)
    X = X[np.isfinite(X.Sh)]
    out = {}
    for spl, sp in (("IS", 0), ("OOS", 1)):
        x = X[X.sp == sp]
        r = {"n": int(len(x))}
        for axis, buckets, col in (("days", AGE_DAYS, "age_days"), ("bars", AGE_BARS, "age_bars")):
            rr = []
            for lo, hi, lab in buckets:
                mm = (x[col].values >= lo) & (x[col].values <= hi)
                if mm.sum() < 30:
                    rr.append({"bucket": lab, "n": int(mm.sum())}); continue
                e1, b1 = ratio(B, x.date.values[mm], x.r.values[mm] - x.S.values[mm], np.ones(mm.sum()))
                e2, b2 = ratio(B, x.date.values[mm], x.r.values[mm] - x.Sh.values[mm], np.ones(mm.sum()))
                rr.append({"bucket": lab, "n": int(mm.sum()), "edge_S": e1, "ci_S": L.pci(b1), "edge_hod": e2,
                           "ci_hod": L.pci(b2), "p_hod": L.p_from_boot(e2, b2)})
            r[axis] = rr
        srcs = {}
        for gname, codes in (("session", (3, 4, 5)), ("PD_PW", (6, 7)), ("swing", (0, 1, 2))):
            for age_lab, cond in (("age0", x.age_days.values == 0), ("age>=1", x.age_days.values >= 1)):
                mm = cond & np.isin(x.src.values, codes)
                if mm.sum() < 30:
                    continue
                e1, b1 = ratio(B, x.date.values[mm], x.r.values[mm] - x.S.values[mm], np.ones(mm.sum()))
                e2, b2 = ratio(B, x.date.values[mm], x.r.values[mm] - x.Sh.values[mm], np.ones(mm.sum()))
                srcs[f"{gname}|{age_lab}"] = {"n": int(mm.sum()), "edge_S": e1, "ci_S": L.pci(b1), "edge_hod": e2,
                                             "ci_hod": L.pci(b2)}
        r["by_src"] = srcs
        e2, b2 = ratio(B, x.date.values, x.r.values - x.Sh.values, np.ones(len(x)))
        e1, b1 = ratio(B, x.date.values, x.r.values - x.S.values, np.ones(len(x)))
        r["all"] = {"edge_S": e1, "ci_S": L.pci(b1), "edge_hod": e2, "ci_hod": L.pci(b2)}
        out[spl] = r
    res[tf] = out
    pc = lambda v: f"{100 * v:+.1f}"
    print(f"== {tf}: all IS S {pc(out['IS']['all']['edge_S'])} hod {pc(out['IS']['all']['edge_hod'])} | OOS S {pc(out['OOS']['all']['edge_S'])} hod {pc(out['OOS']['all']['edge_hod'])}")
    for spl in ("IS", "OOS"):
        for axis in ("days", "bars"):
            print(f"  {spl} {axis}: " + " | ".join(
                f"{b['bucket']} n{b['n']} S {pc(b['edge_S'])} hod {pc(b['edge_hod'])} [{pc(b['ci_hod'][0])},{pc(b['ci_hod'][1])}]"
                for b in out[spl][axis] if "edge_S" in b))
        print(f"  {spl} by src: " + " | ".join(f"{k} n{v['n']} S {pc(v['edge_S'])} hod {pc(v['edge_hod'])} [{pc(v['ci_hod'][0])},{pc(v['ci_hod'][1])}]"
                                             for k, v in out[spl]["by_src"].items()))
json.dump(res, open(L.OUT + f"expiry_tod_{'_'.join(res)}.json", "w"), indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))
