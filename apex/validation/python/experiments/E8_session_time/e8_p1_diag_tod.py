"""E8 Part 1, post-hoc diagnostic (Part C, NOT pre-registered; written after reading out/p1_results.txt).

Observation that prompted it: at the secondary horizon H = 12, OR15/OR30 (and pooled session levels) on 5m are reached
3-4 pp LESS often than the stratified random-level baseline, in IS and OOS, on NQL and on CME 1m. Candidate
explanation: the baseline's clock has 3-hour ET blocks, but the volatility right after the 09:30 cash open decays
within the block; OR levels are live mostly in the post-open hours when ATR14 still carries the opening burst, so a
level at d ATR is 'further' in future-volatility units than the block average implies. If that is the mechanism, a
swing level (SW) live at the same time of day should show the same deficit, and the TYPE contrast (OR - SW within the
same ET bucket) should vanish.

Output: out/p1_diag_tod.txt. Uses the saved event files only (no new outcomes, no new parameters).
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import e8data as D  # noqa: E402
import e8_p1_levels as P  # noqa: E402

OUT = D.OUT
BUCKETS = [(0, 570, "pre-09:30"), (570, 630, "09:30-10:30"), (630, 720, "10:30-12:00"), (720, 960, "12:00-16:00"),
           (960, 1440, "16:00-24:00")]
TYPES = ["OR15", "OR30", "NYAM", "SES", "PD", "ON", "SW"]


def et_minutes(ds, tf):
    b = D.load_1m(ds)
    dec = D.resample(b, tf, anchor="et18").reset_index(drop=True)
    et = pd.to_datetime(dec.ts_et)
    return (et.dt.hour * 60 + et.dt.minute).values


def bucket(m):
    out = np.empty(len(m), dtype=object)
    for lo, hi, nm in BUCKETS:
        out[(m >= lo) & (m < hi)] = nm
    return out


def main():
    lines = []
    frames = []
    for ds in ["NQL", "ES", "NQ", "YM", "RTY", "CL"]:
        E = pd.read_parquet(os.path.join(OUT, f"p1_events_{ds}_5.parquet"))
        etm = et_minutes(ds, 5)
        E["bkt"] = bucket(etm[E.t.values])
        frames.append(E)
    A = pd.concat(frames, ignore_index=True)
    A["grp"] = np.where(A.ds == "NQL", "NQL", "CME1m")
    s = A[A.type.isin(P.SES)].copy()
    s["type"] = "SES"
    A = pd.concat([A, s], ignore_index=True)
    A = A[A.type.isin(TYPES)]
    for H in (12, 60):
        for grp in ("NQL", "CME1m"):
            for split in ("IS", "OOS"):
                X = A[(A.H == H) & (A.grp == grp) & (A.split == split)].dropna(subset=["edge"])
                st, bm, cats = P.boot_cells(X, "edge", keys=("type", "bkt"), block=2)
                if len(st) == 0:
                    continue
                st = st.set_index("key")
                lines.append(f"\n== {grp} 5m H={H} {split}: edge (pp) by type x ET bucket [95% CI] n ==")
                for b in [x[2] for x in BUCKETS]:
                    row = []
                    for t in TYPES:
                        k = f"{t}|{b}"
                        if k in st.index and st.loc[k].n >= 100:
                            r = st.loc[k]
                            row.append(f"{t} {100 * r.est:+.1f} [{100 * r.lo:+.1f},{100 * r.hi:+.1f}] n={r.n}")
                    if row:
                        lines.append(f"  {b:12s} " + " | ".join(row))
                # paired type - SW contrasts in the same bucket
                ix = {c: i for i, c in enumerate(cats)}
                lines.append("  type - SW in the same bucket (paired day-block bootstrap):")
                for b in ("09:30-10:30", "10:30-12:00", "12:00-16:00"):
                    for t in ("OR15", "OR30", "SES"):
                        ka, kb = f"{t}|{b}", f"SW|{b}"
                        if ka in ix and kb in ix and st.loc[ka].n >= 100:
                            dd = bm[:, ix[ka]] - bm[:, ix[kb]]
                            est = st.loc[ka].est - st.loc[kb].est
                            lines.append(f"    {b:12s} {t:5s}-SW {100 * est:+.2f} "
                                         f"[{100 * np.percentile(dd, 2.5):+.2f}, {100 * np.percentile(dd, 97.5):+.2f}]")
    txt = "\n".join(lines)
    print(txt)
    with open(os.path.join(OUT, "p1_diag_tod.txt"), "w") as f:
        f.write(txt + "\n")


if __name__ == "__main__":
    main()
