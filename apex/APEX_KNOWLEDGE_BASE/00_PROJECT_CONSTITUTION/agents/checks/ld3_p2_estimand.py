"""LD3 (agent 03): does the DOL-P2 estimand, as worded, compare calibration or only threshold size?

Context. DOL §14 DOL-P2 pre-registers: "For flagged-Approaching candidates, the realised reach rate within H under
p0 >= 0.5 vs E6's d <= 0.33*H^0.57, at H = 20 and 120, CME 5m/15m/1h. Adopt E6's law on NONE cells only if its
realised rate is closer to 0.5 at both H." A flagged set is every candidate with d at or below the rule's threshold
d_thr. If reach falls with d (E6 B.5: "falls smoothly with distance"), the flagged-set rate R(d_thr) = E[hit | d <=
d_thr] is a decreasing function of d_thr that stays above the rate at the boundary itself. When both rules' flagged
rates exceed 0.5, "closer to 0.5" then picks the LARGER threshold at each H, whatever the calibration: p0 at H = 20
(1.885 > 1.820 ATR) and E6 at H = 120 (5.054 > 4.618 ATR). E6 could then never win "at both H". This check measures
the flagged-set rates and, for contrast, the boundary-local rate (the estimand LD1 used).

FROZEN BEFORE ANY OUTPUT WAS COMPUTED (2026-12-11, written with this file; nothing below was tuned after a run)
- Data, pools and samples: exactly LD1's (`ld1_reach_boundary.collect`: six series, chart-swing pools p = 5, strict
  trade-through, cap 200, every 5th bar t >= 120, 0 <= d <= 6, outcome traded through in t+1..t+H).
- Thresholds: p0 d_half = 0.42156*sqrt(H); E6 d50 = 0.33*H^0.57. H in {20, 120} (DOL-P2's horizons).
- Flagged-set rate (DOL-P2 as worded): mean hit over samples with d <= d_thr.
- Boundary-local rate: mean hit over samples with abs(d - d_thr) <= 0.10 ATR.
- Statement S3 "DOL-P2's estimand as worded selects the larger threshold": on >= 5 of 6 series, at BOTH H, the
  rule whose flagged-set rate is closer to 0.5 is the rule with the larger threshold.
- Reported, not decided: which rule the boundary-local rate puts closer to 0.5 at each H.
- The six series are not DOL-P2's CME 5m/15m/1h set and the pools are chart swings only, so this changes no engine
  decision and is not a Phase 6 test. It tests a property of the estimand, which does not depend on the data set.

Run (from the repository root): python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ld3_p2_estimand.py
Output: ld3_p2_estimand.out.txt next to this file.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ld1_reach_boundary as ld1  # noqa: E402

HS3 = (20, 120)
K = 0.42156


def thr(H):
    return {"p0": K * np.sqrt(H), "E6": 0.33 * H ** 0.57}


def main():
    lines = ["LD3 DOL-P2 estimand (agent 03). Frozen rule in the file header.", ""]
    s3 = 0
    for sym, tf, start, end in ld1.SETS:
        df = ld1.ad.load(sym, tf)
        if start:
            t0 = pd.Timestamp(start, tz="UTC").value // 10**6
            t1 = pd.Timestamp(end, tz="UTC").value // 10**6
            df = df[(df.time >= t0) & (df.time < t1)].reset_index(drop=True)
        Hh = df.high.to_numpy(float)
        Ll = df.low.to_numpy(float)
        Cc = df.close.to_numpy(float)
        A = ld1.wilder(ld1.true_range(Hh, Ll, Cc), 14)
        _, d, hit = ld1.collect(Hh, Ll, Cc, A)
        lines.append(f"-- {sym} {tf}")
        larger_wins = 0
        for H in HS3:
            v = hit[H] >= 0
            dd, yy = d[v], hit[H][v].astype(float)
            th = thr(H)
            fl = {r: yy[dd <= x].mean() for r, x in th.items()}
            nfl = {r: int((dd <= x).sum()) for r, x in th.items()}
            lo = {r: yy[np.abs(dd - x) <= 0.10].mean() for r, x in th.items()}
            nlo = {r: int((np.abs(dd - x) <= 0.10).sum()) for r, x in th.items()}
            win_fl = min(fl, key=lambda r: abs(fl[r] - 0.5))
            win_lo = min(lo, key=lambda r: abs(lo[r] - 0.5))
            bigger = max(th, key=th.get)
            larger_wins += int(win_fl == bigger)
            lines.append(
                f"   H={H:4d}: thr p0 {th['p0']:.3f} E6 {th['E6']:.3f} | flagged rate p0 {fl['p0']:.3f} (n {nfl['p0']}) "
                f"E6 {fl['E6']:.3f} (n {nfl['E6']}) -> closer: {win_fl} (larger thr: {bigger}) | "
                f"boundary +-0.10 rate p0 {lo['p0']:.3f} (n {nlo['p0']}) E6 {lo['E6']:.3f} (n {nlo['E6']}) -> closer: {win_lo}")
        ok = larger_wins == len(HS3)
        s3 += int(ok)
        lines.append(f"   flagged-set winner is the larger threshold at both H: {'yes' if ok else 'no'}")
        lines.append("")
    lines.append(f"VERDICT S3: {'holds' if s3 >= 5 else 'does not hold'} ({s3} of 6 series: the flagged-set rule "
                 f"picks the larger threshold at both H)")
    out = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "ld3_p2_estimand.out.txt"), "w") as f:
        f.write(out)
    print(out)


if __name__ == "__main__":
    main()
