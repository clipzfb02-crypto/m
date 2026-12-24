#!/usr/bin/env python3
"""BC2 (M06 Liquidity Lifecycle): a price that was swept once stays used up for the rest of the chart.

DEFECT
When a point level is traded through, its (side, price tick) enters a map that is never purged. A LATER level of the
same side at the same tick ends as Consumed on its first lifecycle step ("the liquidity there is gone"). The full run
remembers the sweeps before the later start, the later run cannot, so a new level formed after T0 lives in the later
run and dies in the full run. The memory is keyed by price, not by object, and has no age limit.

WHY NO RULE EXCUSES IT
- R-67 / DEV-50 W: only j < 13. The map never forgets.
- P: its cause is a selection input with wS < T0 that is absent from the other run. The level that differs here formed
  after T0 (wS >= T0) in both runs; what lies before T0 is the memory entry, which is not a selection input. Clause
  (ii) also fails to help: the holder's own bars show the level untouched, but it is not a pre-start object.
- U: no unit and no threshold are involved. S: only 2 bars after a W, P or U bar.
- DEV-50 fail-closed: nothing records this removal as a cause.
- R-68: the class needs the target to agree; here the target itself differs.
- R-94 / DEV-53: the ring class covers only target slots that DEV-50 attributes. These are not.
- R-106 items 8-9: they re-point the outputs and set M20's length condition; no cause is added.
- R-142 / R-148 "hold phase" needs both shown targets live in both pools; the full run dropped one.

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
    ("""method stepLife(Liq this, int where, float hi, float lo, float op, float cl, float a1) =>
""",
     """var map<int, int> usedTk = map.new<int, int>()   // side * price tick of every swept point level -> its bar
method stepLife(Liq this, int where, float hi, float lo, float op, float cl, float a1) =>
"""),
    ("""            this.stBar := bar_index
            f_pushDead(this.kind, this.keyTk, this.formT)
            gone := true
    else if where == WH_POOL
""",
     """            this.stBar := bar_index
            f_pushDead(this.kind, this.keyTk, this.formT)
            usedTk.put(sd * int(math.round(p / syminfo.mintick)), bar_index)
            gone := true
    else if this.isPoint() and st0 == ST_CONFIRMED and usedTk.contains(sd * int(math.round(p / syminfo.mintick)))
        f_lifeEv(sd, ST_CONSUMED, rk, this.kind, this.keyTk, this.formT, p, this.src, LB_NONE, false, false, this.id, true)
        this.st    := ST_CONSUMED
        this.stBar := bar_index
        f_pushDead(this.kind, this.keyTk, this.formT)
        gone := true
    else if where == WH_POOL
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
