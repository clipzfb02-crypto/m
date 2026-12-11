"""R10 red-team, Q3 DB2.0: does the post-hoc 'size-matched' check (report C2) support "most of the effect is the
bar's own size"?

C2 matched each DB2.0 event to non-DB2.0 bars of the same sign and |1-bar return| bin, but dropped every event whose
bin had < 30 comparison bars. Only 218 of 1,043 OOS events survived, and they are the smaller bars. This script
(post-hoc, R10) reports, on the same 1h family / splits / day-block bootstrap:
  (a) the C2 subset: raw excess ex20 of those same events next to their size-matched excess (same events, two
      baselines), so the two numbers are comparable;
  (b) a full-coverage size match: for every event, the mean R20 of the K = 50 non-event eligible bars of the same
      dataset and split with the nearest signed 1-bar return r1 (ATR units); the median |r1 gap| is reported.
Run: python r10_db2_sizematch.py  -> out/r10_db2_sizematch.md
"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e7lib as L  # noqa: E402

K = 50


def main():
    rows = []
    for n in L.FAM_1H:
        ds = L.load_real(n)
        body = np.abs(ds.c - ds.o)
        rngb = ds.h - ds.l
        ratio = np.where(rngb > 0, body / np.where(rngb > 0, rngb, 1), 0)
        atrp = np.concatenate([[np.nan], ds.atr[:-1]])
        dirc = np.sign(ds.c - ds.o)
        with np.errstate(invalid="ignore"):
            ev = (body >= 2.0 * atrp) & (ratio >= 0.6) & (dirc != 0)
        r1 = ds.r1
        R20 = ds.R[20]
        bins = np.array([0, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, np.inf])   # as in e7checks C2
        b = np.digitize(np.abs(np.nan_to_num(r1)), bins) - 1
        sg = np.sign(np.nan_to_num(r1))
        for s in (0, 1):
            pool = (ds.sp == s) & ~ev & np.isfinite(R20) & np.isfinite(r1)
            pr1, pR = r1[pool], R20[pool]
            o = np.argsort(pr1)
            pr1, pR = pr1[o], pR[o]
            cm = {}
            for bb in range(len(bins) - 1):
                for g in (-1, 1):
                    k = pool & (b == bb) & (sg == g)
                    cm[(bb, g)] = R20[k].mean() if k.sum() >= 30 else np.nan
            mu = ds.mu[20][s]
            for t in np.flatnonzero(ev & (ds.sp == s)):
                d = dirc[t]
                raw = d * R20[t] - d * mu
                m_ = cm[(b[t], sg[t])]
                c2 = d * (R20[t] - m_) if (sg[t] == d and np.isfinite(m_)) else np.nan
                j = np.searchsorted(pr1, r1[t])
                lo, hi = max(0, j - K), min(len(pr1), j + K)
                cand = np.arange(lo, hi)
                near = cand[np.argsort(np.abs(pr1[cand] - r1[t]))[:K]]
                nn = d * (R20[t] - pR[near].mean())
                gap = float(np.median(np.abs(pr1[near] - r1[t])))
                rows.append(dict(ds=n, day=ds.sess[t], sp=s, raw=raw, c2=c2, nn=nn, gap=gap, absr1=abs(r1[t])))
    df = pd.DataFrame(rows)
    out = ["| set | split | n | raw ex20 [CI] | size-matched [CI] | median |r1| of events | median |r1| gap of matches |",
           "|---|---|---|---|---|---|---|"]
    for lab, sel in (("C2 subset (bin matched, as registered C2)", df.c2.notna()), ("all events, K=50 nearest r1", df.nn.notna())):
        for s in (0, 1):
            d = df[sel & (df.sp == s)]
            col = "c2" if lab.startswith("C2") else "nn"
            r_raw = L.boot_mean(d, "raw")
            r_m = L.boot_mean(d, col)
            out.append(f"| {lab} | {'IS' if s == 0 else 'OOS'} | {len(d)} | {L.fmt(r_raw)} | {L.fmt(r_m)} | "
                       f"{d.absr1.median():.2f} | {d.gap.median():.3f} |")
    for lab, sel in (("BTC only", df.ds == "BTC_1h"), ("without BTC", df.ds != "BTC_1h")):
        d = df[sel & (df.sp == 1)]
        out.append(f"| {lab}, K=50 nearest r1 | OOS | {len(d)} | {L.fmt(L.boot_mean(d, 'raw'))} | "
                   f"{L.fmt(L.boot_mean(d, 'nn'))} | {d.absr1.median():.2f} | {d.gap.median():.3f} |")
    txt = "\n".join(out)
    open(os.path.join(L.OUT, "r10_db2_sizematch.md"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
