"""R10 (pass 3, 2026-12-03): three outcome-free checks that no earlier pass made.

(1) GC exclusion evidence (A.1), recomputed from the RAW CSV files with pandas only (no e16data code), with the other
    CME symbols of the same vendor and span as controls: interleaved "in-out" bars (gap into and out of the bar both
    > 2.5 median ranges, opposite signs), how well the two gaps cancel (an interleaved contract month leaves and returns
    to the same level), one-print bars (O = H = L = C), and jump-and-back gaps > 4 ATR.
(2) Random-match coverage quoted in B.0 ("k = 1: 3.6-10.0% have fewer than 10, and 31 traded events have none"),
    recounted per dataset and split for k = 1 and k = 2, setups only and setups + baselines.
(3) The test instrument cell with a net-R CI above 0 that B.10 counts but does not name."""
import glob

import numpy as np
import pandas as pd

from r10_common import FAMS, OUT, SET

CME = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study/amt_data/cme/"

print("(1) raw 1h files, own code")
for sym in ("ES", "NQ", "YM", "RTY", "CL", "GC"):
    f = sorted(glob.glob(f"{CME}{sym}/{sym}_1h_*.csv"))[0]
    d = pd.read_csv(f)
    o, h, l, c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    rng_ = h - l
    med = np.median(rng_)
    gin = np.r_[np.nan, o[1:] - c[:-1]]
    gout = np.r_[o[1:] - c[:-1], np.nan]
    io = (np.abs(gin) > 2.5 * med) & (np.abs(gout) > 2.5 * med) & (np.sign(gin) != np.sign(gout))
    canc = np.abs(gin + gout)[io] / np.maximum(np.abs(gin), np.abs(gout))[io]
    one = (rng_ == 0)
    tr = np.maximum(rng_, np.maximum(np.abs(h - np.r_[np.nan, c[:-1]]), np.abs(l - np.r_[np.nan, c[:-1]])))
    atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    a1 = np.r_[np.nan, atr[:-1]]
    jb = (np.abs(gin) > 4 * a1) & (np.abs(gout) > 4 * atr) & (np.sign(gin) != np.sign(gout))
    print(f"  {sym}_1h: n {len(d)}, median range {med:.3g}; in-out bars {int(io.sum())} ({io.mean():.2%}); median "
          f"|g_in + g_out| / max|g| of in-out bars {np.median(canc) if len(canc) else np.nan:.3f}; one-print bars "
          f"{int(one.sum())} ({one.mean():.2%}); jump-and-back > 4 ATR {int(np.nansum(jb))}")
    if sym == "GC":
        k = np.flatnonzero(io)[:6]
        print("   GC examples (UTC, prev close, open, close, next open):",
              [(d.datetime[i], c[i - 1], o[i], c[i], o[i + 1]) for i in k])

print("(2) random-match coverage (A.5 M = 10), per dataset")
rows = []
for fam, dss in FAMS.items():
    for ds in dss:
        for suf, sp in (("", "dev"), ("_TEST", "test")):
            e = pd.read_pickle(f"{OUT}/events_{ds}{suf}.pkl")
            for k in (1, 2):
                v = f"k{k}_S_24"
                tr = e[e[f"st_{v}"] == 0]
                trs = tr[tr.setup_name.isin(SET)]
                rows.append(dict(fam=fam, ds=ds, split=sp, k=k, n_all=len(tr), lt10_all=int((tr[f"rcnt_{v}"] < 10).sum()),
                                 zero_all=int((tr[f"rcnt_{v}"] == 0).sum()), n_set=len(trs),
                                 lt10_set=int((trs[f"rcnt_{v}"] < 10).sum()), zero_set=int((trs[f"rcnt_{v}"] == 0).sum())))
C = pd.DataFrame(rows)
for k in (1, 2):
    for sp in ("dev", "test"):
        g = C[(C.k == k) & (C.split == sp)]
        sh_all = g.lt10_all / g.n_all
        sh_set = g.lt10_set / g.n_set
        print(f"  k={k} {sp}: share < 10 per dataset, all events {sh_all.min():.1%}-{sh_all.max():.1%} "
              f"(pooled {g.lt10_all.sum() / g.n_all.sum():.1%}), setups only {sh_set.min():.1%}-{sh_set.max():.1%}; "
              f"none: all events {int(g.zero_all.sum())}, setups only {int(g.zero_set.sum())}")
    g = C[C.k == k]
    print(f"  k={k} both splits: none, all events {int(g.zero_all.sum())}, setups only {int(g.zero_set.sum())}")

print("(3) instrument cells (n >= 30 in both splits) with a net-R CI above 0")
bD, bT = pd.read_csv(f"{OUT}/dev_by_dataset.csv"), pd.read_csv(f"{OUT}/test_by_dataset.csv")
B = bD.merge(bT, on=["fam", "ds", "setup"], suffixes=("_d", "_t"))
B = B[B.setup.isin(SET) & (B.n_d >= 30) & (B.n_t >= 30)]
print(f"  cells {len(B)}")
for lab, col in (("dev", "d"), ("test", "t")):
    x = B[B[f"nR_lo_{col}"] > 0]
    print(f"  {lab} net-R CI > 0:", x[["ds", "setup", "n_d", "nR_d", "nR_lo_d", "nR_hi_d", "n_t", "nR_t", "nR_lo_t",
                                       "nR_hi_t", "edge_t", "edge_lo_t", "edge_hi_t"]].round(3).to_dict("records"))
print(f"  expected under a zero-mean null, one-sided 2.5% per cell: {len(B) * 0.025:.1f} per split")
