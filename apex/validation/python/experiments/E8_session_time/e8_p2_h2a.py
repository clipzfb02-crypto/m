"""E8 Part 2, H2a (pre-registered): A1 (bar-open membership, Pine time()) is exact whenever the TF and alignment put
a bar boundary on both session boundaries; otherwise errors > 0. Checked per INSTANCE (not per cell), because under
the utc0 alignment whether a boundary falls on a bar boundary changes with DST.

Also reports, per instance class, the mechanism of the A1 error: an end boundary inside a bar contaminates the level
with post-session prices (and makes it available late); a start boundary inside a bar omits the session's first
minutes. Output: out/p2_h2a.txt.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e8data as D  # noqa: E402
import e8_p2_membership as M  # noqa: E402


def on_boundary(t_utc_min, tf, anchor):
    """Is the UTC minute a bar boundary for the TF / alignment?"""
    if tf == 1:
        return np.ones(len(t_utc_min), bool)
    if anchor == "utc0":
        return (t_utc_min % tf) == 0
    ts = pd.to_datetime(t_utc_min * 60_000_000_000)
    et = pd.DatetimeIndex(ts).tz_localize("UTC").tz_convert("America/New_York")
    m = et.hour * 60 + et.minute
    return ((m - 1080) % tf) == 0


def main():
    lines = []
    P = lambda s="": (print(s, flush=True), lines.append(s))  # noqa: E731
    rows = []
    for nm in ["NQL", "ES", "CL", "6E"]:
        m1 = D.load_1m(nm)
        inst = {n: M.session_instances(m1, n, tz, s, e) for n, tz, s, e in M.SESS}
        for tf in M.TFS:
            for anchor in (["et18"] if tf not in (60, 240) else ["et18", "utc0"]):
                b = M.bars(m1, tf, anchor)
                bo = b.ts_utc.values.astype("datetime64[m]").astype(np.int64)
                sbH, sbL = M.sparse_max(b.high.values.astype(float), np.fmax), M.sparse_max(
                    b.low.values.astype(float), np.fmin)
                for n, tz, s, e in M.SESS:
                    I = inst[n]
                    S = I.S_utc.values.astype("datetime64[m]").astype(np.int64)
                    E = I.E_utc.values.astype("datetime64[m]").astype(np.int64)
                    lo = np.searchsorted(bo, S, "left")
                    hi = np.searchsorted(bo, E, "left")
                    ok = hi > lo
                    aH = np.full(len(I), np.nan)
                    aL = np.full(len(I), np.nan)
                    aH[ok] = M.range_q(sbH, np.fmax, lo[ok], hi[ok])
                    aL[ok] = M.range_q(sbL, np.fmin, lo[ok], hi[ok])
                    err = ~ok | (np.abs(aH - I.hi.values) > 1e-9) | (np.abs(aL - I.lo.values) > 1e-9)
                    bS = on_boundary(S, tf, anchor)
                    bE = on_boundary(E, tf, anchor)
                    for cls, mk in (("both on boundary", bS & bE), ("start inside a bar", ~bS & bE),
                                    ("end inside a bar", bS & ~bE), ("both inside", ~bS & ~bE)):
                        if mk.sum():
                            rows.append(dict(sym=nm, tf=tf, anchor=anchor, sess=n, cls=cls, n=int(mk.sum()),
                                             err=float(err[mk].mean()), empty=float((~ok)[mk].mean())))
        print(nm, "done", flush=True)
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(D.OUT, "p2_h2a.csv"), index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    P("== H2a: share of instances where A1 (bar-open) differs from the exact level, by boundary class ==")
    agg = R.groupby("cls").apply(lambda g: pd.Series({"cells": len(g), "instances": g.n.sum(),
                                                      "err_rate": (g.err * g.n).sum() / g.n.sum(),
                                                      "min_cell_err": g.err.min(), "max_cell_err": g.err.max()}))
    P(agg.round(4).to_string())
    viol = R[(R.cls == "both on boundary") & (R.err > 0)]
    P(f"\nViolations (both boundaries on bar boundaries but an error): {len(viol)} cells")
    if len(viol):
        P(viol.to_string(index=False))
    zero_other = R[(R.cls != "both on boundary") & (R.err == 0)]
    P(f"Cells with a boundary inside a bar but zero errors: {len(zero_other)}")
    if len(zero_other):
        P(zero_other.to_string(index=False))
    P("\n== Detail (NQL) ==")
    P(R[R.sym == "NQL"].round(3).to_string(index=False))
    with open(os.path.join(D.OUT, "p2_h2a.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
