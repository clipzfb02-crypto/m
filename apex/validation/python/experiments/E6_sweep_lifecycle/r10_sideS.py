# R10 red-team check (2026-12-01): the reach baseline S(d, H).
# Part A (A.2) pre-registers a SIDE-SPECIFIC baseline: S_up(d, H) = P(max(high[t+1..t+H]) - close[t] > d*ATR[t]),
# mirrored for SSL. build.py implements a side-POOLED S (up and down excursions concatenated), which is undisclosed in
# the report. With drift (BTC 2016-2025, the 2025-26 index rally) the up and down curves differ, and the BSL / SSL mix of
# sampled live levels changes with age (surviving old levels sit on the against-trend side). This script recomputes:
#   (1) the expiry (a) reach edge by age in trading days with S pooled (pipeline), S side-specific (pre-registered) and
#       S side x ET-hour (side-specific version of the exploratory C8 control), and applies the A.4-6 rule;
#   (2) the approach-band reach edge (level - S) by distance band and H, pooled vs side-specific;
#   (3) d50 / d80 of the level curve and beta, with its own binning / isotonic / crossing code (reproduction).
# Bootstrap: the same day-block scheme as analyze.py (block 2 days at 1h/15m, 1 at 5m, 1,000 reps, seed 0).
# Usage: python r10_sideS.py [tf ...] -> out/r10/sideS.txt (stdout) and out/r10/sideS.json
import json, pickle, sys
import numpy as np, pandas as pd
import e6lib as L
from analyze import Boot, ratio, AGE_DAYS, HS


def surv(sorted_u, d):
    """P(excursion > d) from a sorted sample (strict, as analyze.S_lookup)."""
    return 1.0 - np.searchsorted(sorted_u, d, side="right") / len(sorted_u)


def iso_dec(y, w):
    """Own weighted non-increasing isotonic fit (block merging), independent of e6lib.pava_dec."""
    blocks = []  # [mean, weight, count]
    for v, wt in zip(y, w):
        blocks.append([v, wt, 1])
        while len(blocks) > 1 and blocks[-2][0] < blocks[-1][0]:
            m2, w2, c2 = blocks.pop(); m1, w1, c1 = blocks.pop()
            blocks.append([(m1 * w1 + m2 * w2) / (w1 + w2), w1 + w2, c1 + c2])
    return np.concatenate([np.full(c, m) for m, _, c in blocks])


def cross(x, f, lev):
    j = np.flatnonzero(f <= lev)
    if not len(j):
        return np.nan
    j = j[0]
    if j == 0:
        return float(x[0])
    return float(x[j - 1] + (f[j - 1] - lev) * (x[j] - x[j - 1]) / (f[j - 1] - f[j]))


def d_level(d, r, lev, nb=60, width=0.1):
    k = np.clip((d / width).astype(int), 0, nb - 1)
    n = np.bincount(k, minlength=nb).astype(float); s = np.bincount(k, weights=r, minlength=nb)
    ok = n > 0
    xc = (np.arange(nb) + 0.5) * width
    f = iso_dec(s[ok] / n[ok], n[ok])
    return cross(xc[ok], f, lev)


def run(tf):
    objs = {nm: pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb")) for nm in L.DATASETS[tf]}
    alld = np.unique(np.concatenate([o["bars"]["dates"] for o in objs.values()]))
    B = Boot(alld, 1 if tf == "5m" else 2)
    rows = []
    for nm, o in objs.items():
        b = o["bars"]; h, l, c, atr, seg = b["high"], b["low"], b["close"], b["atr"], b["seg"]
        hr = L.load(nm, tf).t.dt.hour.values
        sm = o["sm"]
        for H in HS:
            fmx, fmn = L.fwd_ext(h, l, seg, H)
            up = (fmx - c) / atr; dn = (c - fmn) / atr
            for sp in (0, 1):
                m = (b["bar_split"] == sp) & np.isfinite(up) & np.isfinite(dn)
                u_up = np.sort(up[m]); u_dn = np.sort(dn[m]); u_pool = np.sort(np.r_[up[m], dn[m]])
                s = sm[(sm.split.values == sp) & (sm[f"r{H}"].values >= 0)]
                d = s.d.values.astype(float); side = s.side.values
                S_pool = surv(u_pool, d)
                S_side = np.where(side == 1, surv(u_up, d), surv(u_dn, d))
                S_sh = np.full(len(d), np.nan)
                if H == 20:
                    hs = hr[s.t.values]
                    for hh in np.unique(hs):
                        mh = m & (hr == hh)
                        if mh.sum() < 30:
                            continue
                        uu = np.sort(up[mh]); dd = np.sort(dn[mh]); q = hs == hh
                        S_sh[q] = np.where(side[q] == 1, surv(uu, d[q]), surv(dd, d[q]))
                rows.append(pd.DataFrame({"ds": nm, "H": H, "sp": sp, "d": d, "side": side,
                                          "r": s[f"r{H}"].values.astype(float), "S_pool": S_pool, "S_side": S_side,
                                          "S_sh": S_sh, "age_days": s.age_days.values, "date": s.date.values}))
    X = pd.concat(rows, ignore_index=True)
    out = {"tf": tf, "expiry": {}, "approach": {}}
    print(f"\n===== {tf}")
    # (1) expiry (a): H = 20, 0.25-4 ATR
    E = X[(X.H == 20) & (X.d >= 0.25) & (X.d <= 4.0)]
    for base in ("S_pool", "S_side", "S_sh"):
        res = {}
        for spl, sp in (("IS", 0), ("OOS", 1)):
            x = E[(E.sp == sp) & np.isfinite(E[base])]
            rr = []
            for lo, hi, lab in AGE_DAYS:
                mm = (x.age_days.values >= lo) & (x.age_days.values <= hi)
                if mm.sum() < 30:
                    rr.append({"bucket": lab, "n": int(mm.sum())}); continue
                e, eb = ratio(B, x.date.values[mm], x.r.values[mm] - x[base].values[mm], np.ones(mm.sum()))
                rr.append({"bucket": lab, "n": int(mm.sum()), "edge": e, "ci": L.pci(eb),
                           "p": L.p_from_boot(e, eb), "bsl_share": float((x.side.values[mm] == 1).mean())})
            res[spl] = rr
        # A.4-6 rule: first bucket with edge <= -2 pp and CI upper < 0 in BOTH IS and OOS
        hit = None
        for i, (lo, hi, lab) in enumerate(AGE_DAYS):
            a, bb = res["IS"][i], res["OOS"][i]
            if all("edge" in z and z["edge"] <= -0.02 and z["ci"][1] < 0 for z in (a, bb)):
                hit = lab; break
        res["expiry_age_rule"] = hit
        out["expiry"][base] = res
        print(f"  expiry (a) baseline {base}: A.4-6 expiry age = {hit}")
        for i, (lo, hi, lab) in enumerate(AGE_DAYS):
            a, bb = res["IS"][i], res["OOS"][i]
            f = lambda z: (f"{100 * z['edge']:+5.1f} [{100 * z['ci'][0]:+5.1f},{100 * z['ci'][1]:+5.1f}] BSL {100 * z['bsl_share']:4.1f}%"
                           if "edge" in z else f"n={z['n']}")
            print(f"    age {lab:>4}: IS {f(a)} | OOS {f(bb)}")
    # (2) approach edge by distance band, pooled vs side-specific; (3) d50 / d80 / beta reproduction
    for spl, sp in (("IS", 0), ("OOS", 1)):
        d50 = {}
        for H in HS:
            x = X[(X.H == H) & (X.sp == sp)]
            r = {"n": int(len(x)), "d50": d_level(x.d.values, x.r.values, 0.5), "d80": d_level(x.d.values, x.r.values, 0.8),
                 "bsl_share": float((x.side.values == 1).mean())}
            d50[H] = r["d50"]
            for lo_, hi_ in ((0, 0.5), (0.5, 1), (1, 2), (2, 4), (4, 6)):
                mm = (x.d.values >= lo_) & (x.d.values < hi_)
                for base in ("S_pool", "S_side"):
                    e, eb = ratio(B, x.date.values[mm], x.r.values[mm] - x[base].values[mm], np.ones(mm.sum()))
                    r[f"edge_{base}_{lo_}-{hi_}"] = {"edge": e, "ci": L.pci(eb)}
            out["approach"][f"{spl}|H{H}"] = r
            eds = " ".join(f"{lo_}-{hi_}: {100 * r[f'edge_S_pool_{lo_}-{hi_}']['edge']:+.1f}/{100 * r[f'edge_S_side_{lo_}-{hi_}']['edge']:+.1f}"
                           for lo_, hi_ in ((0, 0.5), (0.5, 1), (1, 2), (2, 4), (4, 6)))
            print(f"  approach {spl} H={H:2d}: d50 {r['d50']:.3f} d80 {r['d80']:.3f} BSL {100 * r['bsl_share']:.1f}% | "
                  f"edge pooled/side (pp) {eds}")
        lh = np.log(np.array(HS, float)); y = np.log([d50[H] for H in HS])
        bt, ic = np.polyfit(lh, y, 1)
        out["approach"][f"{spl}|beta"] = {"beta": float(bt), "c": float(np.exp(ic))}
        print(f"  approach {spl}: d50 = {np.exp(ic):.3f} * H^{bt:.3f}")
    return out


if __name__ == "__main__":
    res = {}
    for tf in (sys.argv[1:] or L.TFS):
        res[tf] = run(tf)
    json.dump(res, open(L.OUT + "r10/sideS.json", "w"), default=lambda v: v.tolist() if hasattr(v, "tolist") else str(v))
