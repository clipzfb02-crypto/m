# UNC (unconfirmed sweep, A.3): the live state between the first intrabar trade-through and the bar close.
# Measured on the 1-minute path inside the chart bar that first trades through the level (real and matched placebo).
# For each event: the minute of the first breach (elapsed share of the bar), the penetration reached by the end of
# that minute, and whether the bar finally closes back inside (same-bar reject) or beyond.
import json, sys
import numpy as np, pandas as pd
from numba import njit
import e6lib as L
from analyze import Boot, ratio

MIN = {"5m": 5, "15m": 15, "1h": 60}


@njit(cache=True)
def scan(t1, h1, l1, c1, t0_a, dur, P_a, s_a, A_a):
    m = len(t0_a)
    frac = np.full(m, np.nan); penb = np.full(m, np.nan); cover = np.zeros(m, np.int64)
    beyond_share = np.full(m, np.nan)
    for e in range(m):
        a = np.searchsorted(t1, t0_a[e]); b = np.searchsorted(t1, t0_a[e] + dur)
        cover[e] = b - a
        if b - a < 1:
            continue
        s = s_a[e]; P = P_a[e]; A = A_a[e]
        first = -1
        nb = 0
        for j in range(a, b):
            br = (h1[j] > P) if s == 1 else (l1[j] < P)
            if br and first < 0:
                first = j
            if first >= 0:
                nb += 1 if ((c1[j] > P) if s == 1 else (c1[j] < P)) else 0
        if first < 0:
            continue
        frac[e] = ((t1[first] - t0_a[e]) / dur)          # 0 = breach in the first minute
        penb[e] = ((h1[first] - P) if s == 1 else (P - l1[first])) / A
        beyond_share[e] = nb / (b - first)                # share of the remaining minutes closing beyond
    return frac, penb, cover, beyond_share


def run(tf):
    E = pd.read_pickle(L.OUT + f"E_{tf}.pkl"); P = pd.read_pickle(L.OUT + f"P_{tf}.pkl")
    rows = []
    for nm in L.DATASETS[tf]:
        if nm == "BTC":
            continue
        df = L.load(nm, tf)
        m1 = L.load_1min(nm)
        t1 = m1.t.values.astype("datetime64[ns]").astype(np.int64)
        dur = np.int64(MIN[tf] * 60 * 10**9)
        tt = df.t.values.astype("datetime64[ns]").astype(np.int64)
        for lab, D in (("real", E[(E.ds == nm) & (~E.gap)]), ("placebo", P[(P.ds == nm) & (~P.gap)])):
            if not len(D):
                continue
            frac, penb, cover, bsh = scan(t1, m1.high.values, m1.low.values, m1.close.values, tt[D.ts.values], dur,
                                          D.price.values.astype(float), D.side.values.astype(np.int64), D.A.values.astype(float))
            ok = (cover >= max(2, MIN[tf] // 2)) & np.isfinite(frac)
            r = pd.DataFrame({"ds": nm, "pop": lab, "frac": frac[ok], "penb": penb[ok], "bsh": bsh[ok],
                              "reject": (D.c0.values[ok] == 0), "pen0": D.pen0.values[ok],
                              "w": D.w.values[ok] if lab == "placebo" else 1.0,
                              "matched": (D.nmatch.values[ok] > 0) if lab == "real" else True,
                              "split": D.split.values[ok] if lab == "real" else D.split_real.values[ok],
                              "date": D.date.values[ok] if lab == "real" else D.date_pair.values[ok],
                              "n_total": len(D)})
            rows.append(r)
    X = pd.concat(rows, ignore_index=True)
    out = {"tf": tf}
    # R10 fix: events that share a sweep bar have identical outcomes (31-42% of real events share their bar with
    # another pool), so i.i.d. Wilson CIs are too narrow. ci_block = day-block bootstrap (same scheme as analyze.py).
    import pickle
    alld = np.unique(np.concatenate([pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb"))["bars"]["dates"]
                                     for nm in L.DATASETS[tf]]))
    B = Boot(alld, 1 if tf == "5m" else 2)

    def bci(xx, mm, ww):
        if mm.sum() == 0:
            return None
        _, rb = ratio(B, xx.date.values[mm], (xx.reject.values[mm] * ww[mm]).astype(float), ww[mm].astype(float))
        return L.pci(rb)
    for lab in ("real_all", "real_matched", "placebo"):
        if lab == "real_all":
            x = X[X["pop"] == "real"]
        elif lab == "real_matched":
            x = X[(X["pop"] == "real") & (X.matched)]
        else:
            x = X[X["pop"] == "placebo"]
        w = x.w.values.astype(float)
        res = {"n": int(len(x)), "coverage_by_ds": x.groupby("ds").size().to_dict(),
               "P_reject": float(np.average(x.reject, weights=w)),
               "P_reject_ci_block": bci(x, np.ones(len(x), bool), w)}
        for lo, hi in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1.01)):
            mm = (x.frac >= lo) & (x.frac < hi)
            k = float((x.reject[mm] * w[mm]).sum()); n = float(w[mm].sum())
            res[f"frac_{lo:.2f}-{min(hi, 1):.2f}"] = {"n": int(mm.sum()), "share_of_events": float(mm.mean()),
                                                     "P_reject": k / n if n else np.nan, "ci": L.wilson(k, n) if n else None,
                                                     "ci_block": bci(x, mm.values, w)}
        for lo, hi in ((0, 0.1), (0.1, 0.25), (0.25, 0.5), (0.5, 1.0), (1.0, 99)):
            mm = (x.penb >= lo) & (x.penb < hi)
            k = float((x.reject[mm] * w[mm]).sum()); n = float(w[mm].sum())
            res[f"penb_{lo}-{hi}"] = {"n": int(mm.sum()), "P_reject": k / n if n else np.nan, "ci": L.wilson(k, n) if n else None,
                                      "ci_block": bci(x, mm.values, w)}
        # joint: late breach (last third) and shallow first-minute penetration
        mm = (x.frac >= 2 / 3) & (x.penb < 0.25)
        k = float((x.reject[mm] * w[mm]).sum()); n = float(w[mm].sum())
        res["late_and_shallow"] = {"n": int(mm.sum()), "P_reject": k / n if n else np.nan}
        mm = (x.frac < 1 / 3) & (x.penb >= 0.25)
        k = float((x.reject[mm] * w[mm]).sum()); n = float(w[mm].sum())
        res["early_and_deep"] = {"n": int(mm.sum()), "P_reject": k / n if n else np.nan}
        res["frac_q25_q50_q75"] = [float(np.percentile(x.frac, q)) for q in (25, 50, 75)]
        res["pen0_over_penb_median"] = float(np.median(x.pen0 / np.maximum(x.penb, 1e-9)))
        out[lab] = res
    # stability: P(reject | frac tercile) IS vs OOS for real events
    for spl, sp in (("IS", 0), ("OOS", 1)):
        x = X[(X["pop"] == "real") & (X.split == sp)]
        out[f"real_{spl}"] = {f"t{i}": float(x.reject[(x.frac >= i / 3) & (x.frac < (i + 1) / 3 + (i == 2) * 0.01)].mean())
                              for i in range(3)}
        out[f"real_{spl}"]["n"] = int(len(x))
    json.dump(out, open(L.OUT + f"unc_{tf}.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    for tf in (sys.argv[1:] or L.TFS):
        run(tf)
