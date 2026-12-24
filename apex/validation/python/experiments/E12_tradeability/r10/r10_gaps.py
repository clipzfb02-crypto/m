"""R10: weekend gap checks on results/p4_gaps.csv.
 (1) NQ: the NQL file (2023-25) and the CME 1h file (2025-26) agree on every overlapping weekend? (rules out a data artefact)
 (2) gap-through rate per position (E12's unit: long and short counted separately) vs per weekend (either side), by source;
 (3) year profile of NQ weekend gaps (regime dependence of the C5 default)."""
import os
import numpy as np, pandas as pd
RES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
A = pd.read_csv(os.path.join(RES, "p4_gaps.csv"), parse_dates=["pre", "reopen"])
w = A[A.cat == "weekend"].copy()
w["wk"] = w.pre.dt.normalize()
nql = w[(w.src == "NQL") & (w.tf == "1h")].set_index("wk")
c1h = w[(w.src == "C1H") & (w.series == "NQ")].set_index("wk")
cols = ["gap_tk", "gap_atr1h", "thr_l", "thr_s"]
j = nql[cols].join(c1h[cols], how="inner", lsuffix="_nql", rsuffix="_c1h")
print(f"(1) NQ overlapping weekends {len(j)} ({j.index.min().date()}..{j.index.max().date()}): corr(gap ticks) "
      f"{np.corrcoef(j.gap_tk_nql, j.gap_tk_c1h)[0, 1]:.4f}, median |tick diff| {(j.gap_tk_nql - j.gap_tk_c1h).abs().median():.2f}, "
      f"gap-throughs NQL {int((j.thr_l_nql | j.thr_s_nql).sum())} vs C1H {int((j.thr_l_c1h | j.thr_s_c1h).sum())}")
print("(2) gap-through of the primary swing stop set at the pre-gap bar")
for (src, ser, tf), g in w.groupby(["src", "series", "tf"]):
    vl, vs = np.isfinite(g.S_l), np.isfinite(g.S_s)
    k = int((g.thr_l & vl).sum() + (g.thr_s & vs).sum()); npos = int(vl.sum() + vs.sum())
    kw = int((g.thr_l | g.thr_s).sum())
    print(f"    {src} {ser} {tf}: weekends {len(g)}, per position {k}/{npos} = {k / npos:.3f}; per weekend (either side) {kw}/{len(g)} = {kw / len(g):.3f}")
print("(3) NQ weekend gaps by year (median |gap| in ATR1h; weekends with a gap-through on either side)")
nq = pd.concat([w[(w.src == "NQL") & (w.tf == "1h")], w[(w.src == "C1H") & (w.series == "NQ") & (w.pre >= "2025-12-12")]])
nq["yr"] = nq.pre.dt.year
for yr, g in nq.groupby("yr"):
    print(f"    {yr}: weekends {len(g)}, median |gap| {g.gap_atr1h.abs().median():.3f} ATR1h, >=1 ATR1h {np.mean(g.gap_atr1h.abs() >= 1):.2f}, "
          f"gap-through weekends {int((g.thr_l | g.thr_s).sum())}")
