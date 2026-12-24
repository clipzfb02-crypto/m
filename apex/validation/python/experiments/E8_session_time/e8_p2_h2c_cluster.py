"""E8 Part 2, H2c deviation check (Part C).

A.3 pre-registered the H2c CIs as a day-block bootstrap. e8_p2_membership.anchoring() resamples days i.i.d. within each
DST class (two-sample bootstrap). DST classes are runs of consecutive days (the mismatch weeks), so day-level
dependence (e.g. a weekly volume regime) would make the i.i.d. CI too narrow. This script recomputes the two
pre-registered NQL contrasts with the same per-day statistic and resamples WHOLE ISO WEEKS within each class (a
cluster bootstrap, more conservative than a 2-5 day block). It also reports a moving-block (5-day) version that keeps
the pre-registered wording.

Output: out/p2_h2c_cluster.txt
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e8data as D  # noqa: E402

OUT = D.OUT
N_BOOT = 5000


def per_day(m1):
    d = m1[["ts_utc", "ts_et", "volume", "tday"]].copy()
    d = d[d.volume > 0]
    d["nv"] = d.volume / d.groupby("tday").volume.transform("mean")
    d["m"] = d.ts_et.dt.hour * 60 + d.ts_et.dt.minute
    d["date_et"] = d.ts_et.dt.normalize()
    piv = d.pivot_table(index="date_et", columns="m", values="nv", aggfunc="sum").reindex(columns=range(1440))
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

    us = np.asarray(us, bool)
    uk = np.asarray(uk, bool)
    wk = (dates - pd.to_timedelta(dates.dayofweek, unit="D")).values.astype("datetime64[D]")
    return dict(dates=dates, us=us, uk=uk, wk=wk,
                lon=logstep(240) - logstep(180),   # step(04:00) - step(03:00) ET
                tok=logstep(1200) - logstep(1140))  # step(20:00) - step(19:00) ET


def cluster_boot(x, g1, g0, wk, rng):
    ok = np.isfinite(x)
    out = {}
    for lab, g in (("g1", g1 & ok), ("g0", g0 & ok)):
        w = wk[g]
        u = np.unique(w)
        idx = [np.flatnonzero(w == k) for k in u]
        out[lab] = (x[g], idx)
    est = out["g1"][0].mean() - out["g0"][0].mean()
    bs = np.empty(N_BOOT)
    for b in range(N_BOOT):
        m = []
        for lab in ("g1", "g0"):
            vals, idx = out[lab]
            pick = rng.integers(0, len(idx), len(idx))
            m.append(np.concatenate([vals[idx[i]] for i in pick]).mean())
        bs[b] = m[0] - m[1]
    return est, np.percentile(bs, [2.5, 97.5]), max(2 * min((bs <= 0).mean(), (bs >= 0).mean()), 1 / N_BOOT), \
        len(out["g1"][1]), len(out["g0"][1])


def block_boot(x, g1, g0, rng, L=5):
    res = []
    for g in (g1, g0):
        v = x[g & np.isfinite(x)]
        n = len(v)
        nb = int(np.ceil(n / L))
        starts = rng.integers(0, max(n - L + 1, 1), (N_BOOT, nb))
        idx = (starts[:, :, None] + np.arange(L)[None, None, :]).reshape(N_BOOT, -1)[:, :n]
        idx = np.minimum(idx, n - 1)
        res.append(v[idx].mean(1))
    bs = res[0] - res[1]
    return np.percentile(bs, [2.5, 97.5])


def main():
    rng = np.random.default_rng(0)
    m1 = D.load_1m("NQL")
    P = per_day(m1)
    lines = []
    mism = P["us"] & ~P["uk"]
    aligned = P["us"] == P["uk"]
    for lab, x, g1, g0 in (("London open: step(04:00)-step(03:00), mismatch minus aligned", P["lon"], mism, aligned),
                           ("Tokyo open: step(20:00)-step(19:00), US daylight minus US standard", P["tok"], P["us"],
                            ~P["us"])):
        est, ci, p, k1, k0 = cluster_boot(x, g1, g0, P["wk"], rng)
        bci = block_boot(x, g1, g0, rng)
        lines.append(f"NQL {lab}: contrast {est:+.3f}; week-cluster bootstrap 95% CI [{ci[0]:+.3f}, {ci[1]:+.3f}] "
                     f"p={p:.4f} (weeks {k1} vs {k0}); 5-day moving-block CI [{bci[0]:+.3f}, {bci[1]:+.3f}]")
    txt = "\n".join(lines)
    print(txt)
    with open(os.path.join(OUT, "p2_h2c_cluster.txt"), "w") as f:
        f.write(txt + "\n")


if __name__ == "__main__":
    main()
