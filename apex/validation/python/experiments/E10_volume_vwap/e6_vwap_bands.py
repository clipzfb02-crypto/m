"""E10 extension E6 (pre-registered in section E): VWAP band coverage of traded volume (VX-08-4b).
N1 NQ, full ETH sessions (>= 95% of the median session bar count). Reference = the session's 1-minute volume, each
bar spread uniformly over [L, H]. Bands at the session close from chart TFs 1m, 5m, 1h:
  standard: hlc3 point mass, sigma^2 = sum V p^2 / sum V - VWAP^2
  moment-consistent: sigma_u^2 = sum V [ (H-L)^2/12 + (m - VWAP_u)^2 ] / sum V, m = (H+L)/2
Coverage_k = share of reference volume inside centre +/- k*sigma (k = 1, 2).
Hypothesis: at k = 1, |median cov(1h) - median cov(5m)| <= 5 pp for sigma_u, and > 5 pp for the standard sigma.
Run: python3 -I e6_vwap_bands.py -> out/e6_vwap_bands.txt
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402

OUT = L.OUT + "e6_vwap_bands.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def coverage(lo_r, hi_r, v_r, a, b):
    """share of reference volume (uniform on [lo_r, hi_r]) inside [a, b]."""
    w = hi_r - lo_r
    ov = np.clip(np.minimum(hi_r, b) - np.maximum(lo_r, a), 0, None)
    frac = np.where(w > 0, ov / np.where(w > 0, w, 1), ((lo_r >= a) & (lo_r <= b)).astype(float))
    return np.sum(v_r * frac) / np.sum(v_r)


def bands(o, h, l, c, v):
    p = (h + l + c) / 3.0
    W = v.sum()
    vw = np.sum(v * p) / W
    sd = np.sqrt(max(np.sum(v * p * p) / W - vw * vw, 0.0))
    m = (h + l) / 2.0
    vu = np.sum(v * m) / W
    su = np.sqrt(np.sum(v * ((h - l) ** 2 / 12.0 + (m - vu) ** 2)) / W)
    return vw, sd, vu, su


def main():
    d = L.load_nq1m()
    cnt = d.groupby("sess").size()
    full = cnt[cnt >= 0.95 * cnt.median()].index
    say(f"E10 extension E6: VWAP band coverage, N1 NQ ETH sessions; full sessions {len(full)} of {len(cnt)} "
        f"(median bars per session {cnt.median():.0f})")
    rows = []
    for s, g in d[d.sess.isin(full)].groupby("sess"):
        g = g[g.volume > 0]
        lo_r, hi_r, v_r = g.low.values, g.high.values, g.volume.values.astype(float)
        rec = {"sess": s}
        for tf in ["1min", "5min", "1h"]:
            if tf == "1min":
                b = g
            else:
                b = g.set_index("ts").resample(tf, label="left", closed="left").agg(
                    {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna(subset=["open"])
            vw, sd, vu, su = bands(b.open.values, b.high.values, b.low.values, b.close.values, b.volume.values.astype(float))
            for k in (1, 2):
                rec[f"std_{tf}_{k}"] = coverage(lo_r, hi_r, v_r, vw - k * sd, vw + k * sd)
                rec[f"u_{tf}_{k}"] = coverage(lo_r, hi_r, v_r, vu - k * su, vu + k * su)
            rec[f"sd_{tf}"] = sd; rec[f"su_{tf}"] = su
        rows.append(rec)
    R = pd.DataFrame(rows)
    say("  coverage of the session's 1-minute volume (median [IQR] over sessions); Gaussian reference 68.3% / 95.4%")
    for form in ["std", "u"]:
        for tf in ["1min", "5min", "1h"]:
            s = "  " + ("standard " if form == "std" else "moment-u ") + f"{tf:5s}"
            for k in (1, 2):
                x = R[f"{form}_{tf}_{k}"]
                s += f"  k={k}: {x.median()*100:5.1f}% [{x.quantile(.25)*100:5.1f}, {x.quantile(.75)*100:5.1f}]"
            say(s)
    for tf in ["5min", "1h"]:
        say(f"  sigma ratio to the 1m-chart value, median: standard {np.median(R[f'sd_{tf}'] / R['sd_1min']):.3f}, "
            f"moment-u {np.median(R[f'su_{tf}'] / R['su_1min']):.3f} ({tf})")
    du = abs(R["u_1h_1"].median() - R["u_5min_1"].median())
    ds = abs(R["std_1h_1"].median() - R["std_5min_1"].median())
    ok = du <= 0.05 and ds > 0.05
    say(f"  HYPOTHESIS (k=1): |1h - 5m| moment-u {du*100:.1f} pp (needs <= 5), standard {ds*100:.1f} pp (needs > 5) -> {'PASS' if ok else 'FAIL'}")
    open(OUT, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
