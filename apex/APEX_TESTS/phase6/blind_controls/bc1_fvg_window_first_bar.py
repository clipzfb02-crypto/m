#!/usr/bin/env python3
"""BC1 (M07 Imbalance Engine): at most two chart FVGs per 12-bar window, windows counted from the first bar.

DEFECT
A clutter limit: in each window of 12 engine bars only the first two gaps with q >= FVG_QMIN become DOL candidates;
the others are tracked but get quality 0. The bar counter starts at the chart's first bar and simply wraps, so the window
edges of a run that starts d bars later are shifted by d mod 12 for good. The two runs then admit different gaps, at
any age. No bar_index is read, so the lint for bar_index moduli (L-BIX) does not see it.
Not exercised when the start offset is a multiple of 12 engine bars: use another skip (250, 1000 and 1009 are fine).

WHY NO RULE EXCUSES IT
- R-67 / DEV-50 W: only j < 13. The phase of the windows never converges.
- P: needs a selection input whose window starts before T0. The gaps that differ here form after T0 (wS >= T0), so a
  disagreement among post-T0 objects has no P cause.
- U: admits only the 15 atrE ejection and the 10 atrE re-entry decision. No unit is involved here: q is equal in both.
- S: only 2 bars after a W, P or U bar.
- R-68: the class needs the target to agree; here the target itself differs.
- R-94 / DEV-53: the ring class covers only target slots that DEV-50 attributes. These are not.
- R-106 items 8-9 re-point the outputs and the M20 length condition; neither names an FVG limit.
- R-142 / R-148 "hold phase" needs both shown targets live in both pools; here one of them is missing from a pool.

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
const int FV_WIN = 12           // clutter limit: two chart FVG candidates per window of 12 engine bars
var int   fvWinB = 0            // engine bars in this window
var int   fvWinK = 0            // candidates admitted in it
"""),
    ("""    Zone fvNew = na
    if bullFVG or bearFVG
""",
     """    fvWinB += 1
    if fvWinB > FV_WIN
        fvWinB := 1
        fvWinK := 0
    Zone fvNew = na
    if bullFVG or bearFVG
"""),
    ("""            fq := (fd == 1 ? close[1] > open[1] : close[1] < open[1]) ? fq : 0.5 * fq
""",
     """            fq := (fd == 1 ? close[1] > open[1] : close[1] < open[1]) ? fq : 0.5 * fq
            if fq >= FVG_QMIN
                fvWinK += 1
                if fvWinK > 2
                    fq := 0.0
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
