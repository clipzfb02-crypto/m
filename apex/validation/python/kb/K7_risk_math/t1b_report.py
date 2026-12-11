"""K7 T1b: completes the T1 report from out/t1_cells.csv (no new simulation).

Why: t1_hwr.py finished every cell and printed the H1-H4 verdicts, then crashed in its secondary
"cost scenarios" block (it filtered the frame to BASE costs and then asked for LOW: KeyError 'low'), so
out/t1_hwr.txt was never written. The cells CSV was saved before the crash. This script re-derives the
verdicts from the CSV (they must match out/t1_stdout.txt), prints the secondary tables the crash skipped,
and adds descriptive post-hoc tables, which are labelled POST-HOC and decide nothing.

Run: nice -n 10 $SP/apexvenv/bin/python -I t1b_report.py -> out/t1b_report.txt
"""
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
c = pd.read_csv(os.path.join(OUT, "t1_cells.csv"))

out = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    out.append(s)

P("== T1b: verdicts re-derived from t1_cells.csv (pre-registered definitions) ==")
pr = c[(c.dir == "coin") & (c.rule == "stop_first") & (c.cost == "base")]
full = pr[pr.part == "all"]
ev = full[full.cfg.isin(["C1", "C2", "C3"]) & (full.net_n >= 100)]
both = 0
for _, r in ev.iterrows():
    hh = pr[(pr.ds == r.ds) & (pr.cfg == r.cfg) & pr.part.isin(["h1", "h2"])]
    both += int(len(hh) == 2 and (hh.net_hi < 0).all())
win_ok = bool((ev.net_win >= 0.60).all())
P(f"H1: {len(ev)} evaluable cells; all net win >= 0.60: {win_ok} (min {ev.net_win.min():.3f}); "
  f"CI upper < 0: {(ev.net_hi < 0).sum()}/{len(ev)}; both halves CI upper < 0: {both}/{len(ev)}")
P(f"H1 verdict (as pre-registered, all three clauses): "
  f"{'SUPPORTED' if win_ok and (ev.net_hi < 0).mean() >= .8 and both / len(ev) >= .7 else 'NOT SUPPORTED'}")
bad = ev[ev.net_win < 0.60]
P(f"  cells failing the win-rate clause ({len(bad)}): " +
  "; ".join(f"{r.ds} {r.cfg} net win {r.net_win:.3f} (gross win {r.gross_win:.3f}, target share {r.share_T:.3f}, "
            f"cost {r.cR_mean:.3f}R)" for _, r in bad.iterrows()))
P(f"H2: net win < BE in {(ev.net_win < ev.net_BE).sum()}/{len(ev)}")
tf_ = c[(c.dir == "coin") & (c.rule == "target_first") & (c.cost == "base") & (c.part == "all")
        & c.cfg.isin(["C1", "C2", "C3"]) & (c.net_n >= 100)]
P(f"H3: target-first gross CI upper >= 0 in {(tf_.gross_hi >= 0).sum()}/{len(tf_)} = {(tf_.gross_hi >= 0).mean():.1%}")
h4 = full[(full.tf == "1h") & (full.net_n >= 100)]
P(f"H4: 1h p01 < -(1 + cR) - 0.10 in {(h4.net_p01 < -(1 + h4.cR_mean) - 0.10).sum()}/{len(h4)}")

P("\n== Cost scenarios (coin flip, stop first, full sample): mean net R and net win rate, LOW / BASE / STRESS ==")
P("(BASE has a stationary-bootstrap CI; LOW and STRESS have a Newey-West CI, PREREG addendum A1)")
cs = c[(c.dir == "coin") & (c.rule == "stop_first") & (c.part == "all")]
for (ds, cfg), g in cs.groupby(["ds", "cfg"], sort=False):
    d = {r.cost: r for _, r in g.iterrows()}
    P(f"{ds:8s} {cfg}: LOW {d['low'].net_mean:+.4f} (win {d['low'].net_win:.3f}, cost {d['low'].cR_mean:.3f}) | "
      f"BASE {d['base'].net_mean:+.4f} (win {d['base'].net_win:.3f}, cost {d['base'].cR_mean:.3f}) | "
      f"STRESS {d['stress'].net_mean:+.4f} [{d['stress'].net_lo:+.4f},{d['stress'].net_hi:+.4f}] "
      f"(win {d['stress'].net_win:.3f}, cost {d['stress'].cR_mean:.3f})")
low = cs[(cs.cost == "low") & cs.cfg.isin(["C1", "C2", "C3"]) & (cs.net_n >= 100)]
P(f"C1-C3 at LOW cost: CI upper < 0 in {(low.net_hi < 0).sum()}/{len(low)}; min net win {low.net_win.min():.3f}; "
  f"net win >= 0.60 in {(low.net_win >= .6).sum()}/{len(low)}")

P("\n== Long-only / short-only (stop first, BASE, full sample): mean net R [HAC CI] and net win ==")
ls = c[(c.rule == "stop_first") & (c.cost == "base") & (c.part == "all") & c.dir.isin(["long", "short"])]
for (ds, cfg), g in ls.groupby(["ds", "cfg"], sort=False):
    d = {r.dir: r for _, r in g.iterrows()}
    P(f"{ds:8s} {cfg}: long {d['long'].net_mean:+.4f} [{d['long'].net_lo:+.4f},{d['long'].net_hi:+.4f}] win "
      f"{d['long'].net_win:.3f} | short {d['short'].net_mean:+.4f} [{d['short'].net_lo:+.4f},{d['short'].net_hi:+.4f}] "
      f"win {d['short'].net_win:.3f}")
lsx = ls[ls.cfg.isin(["C1", "C2", "C3"])]
P(f"C1-C3 long/short cells with CI upper < 0: {(lsx.net_hi < 0).sum()}/{len(lsx)}")

P("\n== Chronological halves (coin flip, stop first, BASE), C1-C3: mean net R [bootstrap CI] ==")
for _, r in ev.iterrows():
    hh = pr[(pr.ds == r.ds) & (pr.cfg == r.cfg)]
    h1 = hh[hh.part == "h1"].iloc[0]; h2 = hh[hh.part == "h2"].iloc[0]
    P(f"{r.ds:8s} {r.cfg}: h1 {h1.net_mean:+.4f} [{h1.net_lo:+.4f},{h1.net_hi:+.4f}] (n {h1.net_n}, win {h1.net_win:.3f}) | "
      f"h2 {h2.net_mean:+.4f} [{h2.net_lo:+.4f},{h2.net_hi:+.4f}] (n {h2.net_n}, win {h2.net_win:.3f})")

P("\n== POST-HOC (descriptive, decides nothing): gross vs net win rate in C1-C3, coin flip, stop first, BASE ==")
P("gross win = share of trades with gross R > 0; net win = share with net R > 0 (the pre-registered H1 statistic).")
for _, r in ev.iterrows():
    P(f"{r.ds:8s} {r.cfg} RR {r.k/r.m:.2f}: gross win {r.gross_win:.3f} -> net win {r.net_win:.3f}; BE(net) {r.net_BE:.3f}; "
      f"target share {r.share_T:.3f}; cost {r.cR_mean:.3f}R; avg net win {r.net_avg_win:.3f}R vs avg net loss "
      f"{r.net_avg_loss:.3f}R; PF {r.net_PF:.3f}")
P(f"gross win >= 0.60 in {(ev.gross_win >= .6).sum()}/{len(ev)} cells (min {ev.gross_win.min():.3f}); "
  f"net win >= 0.60 in {(ev.net_win >= .6).sum()}/{len(ev)}; every one of the {len(ev)} cells has mean net R < 0 "
  f"with CI upper < 0: {bool((ev.net_hi < 0).all())}")
P("\nPOST-HOC: the single best (highest mean net R) of the 60 coin/stop-first/BASE cells, and of all 480 cells:")
b = full.sort_values("net_mean", ascending=False).iloc[0]
P(f"  primary: {b.ds} {b.cfg} mean net R {b.net_mean:+.4f} [{b.net_lo:+.4f},{b.net_hi:+.4f}] n {b.net_n} win {b.net_win:.3f}")
ba = c[c.part == "all"].sort_values("net_mean", ascending=False).iloc[0]
P(f"  any: {ba.ds} {ba.cfg} {ba.dir} {ba.rule} {ba.cost} mean net R {ba.net_mean:+.4f} [{ba.net_lo:+.4f},{ba.net_hi:+.4f}] "
  f"n {ba.net_n}")
pos = c[(c.part == "all") & (c.net_lo > 0)]
P(f"  cells (of {len(c[c.part=='all'])} full-sample cells) whose net-R CI lies above 0: {len(pos)}" +
  ("" if pos.empty else ": " + "; ".join(f"{r.ds} {r.cfg} {r.dir} {r.rule} {r.cost} {r.net_mean:+.4f}" for _, r in pos.iterrows())))

open(os.path.join(OUT, "t1b_report.txt"), "w").write("\n".join(out) + "\n")
