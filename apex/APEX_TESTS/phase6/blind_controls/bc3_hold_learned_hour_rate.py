#!/usr/bin/env python3
"""BC3 (M17, the shown-target hold): a new hold is weighted by a reach rate learned since the first bar.

DEFECT
When the shown target ends, R-142 step 4 starts the candidate with the higher pPrior. This patch multiplies each
candidate's pPrior by the record of its side in this New York hour, (reached + 1) / (ended + 2), counted over all holds
since the chart's first bar and never reset ("let the indicator learn which side delivers at this hour"). Pre-start
holds stay in the 48 cells, so near a tie the two runs start opposite sides, and each such start then feeds its own
run's cells. Target up / Target down, their distances and their Draw Scores are untouched: only the SHOWN target
("DOL side", dolLv) depends on the start.

WHY NO RULE EXCUSES IT
- R-67 / DEV-50 W: only j < 13. The counters have no window and each cell fills slowly.
- P: needs a selection input with wS < T0 that is absent from the other run. Here both runs can hold the same
  candidates, all formed after T0, and still show different ones.
- U: no unit is involved. S: only 2 bars after a W, P or U bar.
- R-68: a side is not a ratio N/U. R-94 / DEV-53: neither ring nor eta* changes, so no Sigma slot exists.
- R-106 item 9 and DEV-56 make "DOL side" a compared output; no item names a learned record as a cause.
- R-142 / R-148 / DEV-73 "hold phase": needs each run's R-142 replay to reproduce its target. Step 4 as written reads
  pPrior, d and the side only, so the replay does not reproduce a start that the record decided. A checker that
  accepts "both targets live in both pools" without the replay would wrongly excuse this control.

AUTHOR'S STATEMENT (VALIDATION_PLAN DEV-66)
The author has not read the evaluators (t5_eval.py, start_point_check.py) or their tests, nor any file under
phase5/t5, phase6/tools or phase6/runner. Read: APEX_ARCHITECTURE.md section 20.2 R-67, R-68, R-94, R-106, R-142,
R-148 (and the intro bullets beside them); VALIDATION_PLAN.md section 3.4 P6-S1 and DEV-3, 48, 50, 52-56 (the
P6-S1 parts), 66, 72-74 (parts); parts of APEX_ULTIMATE.pine; the header of run_pinets.mjs.
"""
import argparse
import os
import sys

EDITS = [
    ("""var M04State      s04       = M04State.new()
""",
     """var M04State      s04       = M04State.new()
var array<int>    recEnd    = array.new<int>(48, 0)   // holds ended, by New York hour of the start (up 0-23, down 24-47)
var array<int>    recHit    = array.new<int>(48, 0)   // of these, reached
"""),
    ("""        hNow := na(cP) ? cM : na(cM) ? cP : cP.pPrior > cM.pPrior + LEAD_EPS ? cP : cM.pPrior > cP.pPrior + LEAD_EPS ? cM : cM.dAtr < cP.dAtr ? cM : cP
""",
     """        if not na(hPrev) and not na(m17.hStartT)
            int rc0 = hour(m17.hStartT, "America/New_York") + (hPrev.side == 1 ? 0 : 24)
            recEnd.set(rc0, recEnd.get(rc0) + 1)
            recHit.set(rc0, recHit.get(rc0) + (hWhy == DW_REACHED ? 1 : 0))
        int   rcH = hour(time, "America/New_York")
        float wP  = na(cP) ? na : cP.pPrior * (recHit.get(rcH) + 1.0) / (recEnd.get(rcH) + 2.0)
        float wM  = na(cM) ? na : cM.pPrior * (recHit.get(rcH + 24) + 1.0) / (recEnd.get(rcH + 24) + 2.0)
        hNow := na(cP) ? cM : na(cM) ? cP : wP > wM + LEAD_EPS ? cP : wM > wP + LEAD_EPS ? cM : cM.dAtr < cP.dAtr ? cM : cP
"""),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pine", required=True, help="the unmodified script (read only)")
    ap.add_argument("--out", required=True, help="the patched copy to write")
    a = ap.parse_args()
    if os.path.realpath(a.pine) == os.path.realpath(a.out):
        sys.exit("refused: --out is the --pine file")
    with open(a.pine, encoding="utf-8", newline="") as f:
        src = f.read()
    for i, (old, new) in enumerate(EDITS, 1):
        n = src.count(old)
        if n != 1:
            sys.exit(f"anchor {i} found {n} times, expected exactly 1; nothing written:\n{old}")
        src = src.replace(old, new)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write(src)
    print(f"{os.path.basename(sys.argv[0])}: {len(EDITS)} edits -> {a.out}")


if __name__ == "__main__":
    main()
