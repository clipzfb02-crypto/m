#!/usr/bin/env python3
"""counter_controls.py: planted faults that make the script's two assertion counters count (DEV-93, ARCH R-161 (c)).

  counter_controls.py --script APEX_ULTIMATE.pine --node NODE --pine-dir DIR --work DIR --out FILE.json
invHits (the invariant counters) and rankViol (rank order is not distance order) are right only at 0, so 0 = 0 on every parity pair
says nothing by itself. Here a copy of the script gets a fault in the code that a counter watches, never in the counter: each must
count, and the unmodified copy must stay at 0 on the same bars. The bars are the first 1,000 of the synthetic NQ series.
Exit code: 0 both counters shown to work, 1 not, 2 usage or a fault's place not found.
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exercise_pair  # noqa: E402

BARS = 1000
PROBE = ('\nplot(m26.c1 + m26.c2 + m26.cDup + m26.c3 + m26.c4 + m26.c5 + m26.c6 + m26.cBad + m26.c13, "ctl invHits", display = display.data_window)\n'
         'plot(m17.rankViol, "ctl rankViol", display = display.data_window)\n')
FAULTS = {
    "invHits": ("a swept level stays alive", "            this.stBar := bar_index\n            f_pushDead(this.kind, this.keyTk, this.formT)\n            gone := true\n",
                "            this.stBar := bar_index\n            f_pushDead(this.kind, this.keyTk, this.formT)\n            this.st := ST_ACTIVE\n"),
    "rankViol": ("the prior rises with distance", "        lv.pPrior := f_pPrior(lv.dAtr, lvr, pCell, pRow)\n",
                 "        lv.pPrior := f_pPrior(7.0 - lv.dAtr, lvr, pCell, pRow)\n"),
}


def top(path: str, title: str):
    """The counter's largest value; None when the plot is absent or holds no number."""
    with open(path, encoding="utf-8") as f:
        p = json.load(f)["plots"].get(title)
    v = [x.get("value") if isinstance(x, dict) else x for x in ((p.get("data") if isinstance(p, dict) else p) or [])]
    return max((x for x in v if isinstance(x, (int, float)) and x == x), default=None)


def main() -> int:
    ap = argparse.ArgumentParser()
    for k in ("script", "node", "pine-dir", "work", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    with open(a.script, encoding="utf-8", newline="") as f:
        src = f.read()
    work, runs = os.path.abspath(a.work), {}
    os.makedirs(work, exist_ok=True)
    rows = list(csv.reader(exercise_pair.text_nq().decode().splitlines()))[:BARS + 1]
    data = os.path.join(work, "bars.csv.gz")
    with gzip.open(data, "wt", newline="") as f:
        csv.writer(f).writerows(rows)
    texts = {"unmodified": src}
    for c, (_, old, new) in FAULTS.items():
        if src.count(old) != 1:
            print(f"counter_controls: the place of the fault for {c} occurs {src.count(old)} times, not once", file=sys.stderr)
            return 2
        texts[c] = src.replace(old, new)
    for k, t in texts.items():
        s, o = os.path.join(work, k + ".pine"), os.path.join(work, k + ".json")
        with open(s, "w", encoding="utf-8", newline="") as f:
            f.write(t.rstrip("\n") + PROBE)
        r = subprocess.run([a.node, "run_pinets.mjs", "--script", s, "--data", data, "--tf", "60", "--symbol", "NQ", "--skip", "0", "--out", o, "--quiet"],
                           cwd=a.pine_dir, stdout=subprocess.DEVNULL)
        runs[k] = {c: top(o, "ctl " + c) for c in FAULTS} if r.returncode == 0 and os.path.isfile(o) else {}
    out = {"script_sha256": hashlib.sha256(src.encode()).hexdigest(), "bars": BARS, "counters": {
        c: {"fault": f[0], "unmodified": runs["unmodified"].get(c), "planted": runs[c].get(c),
            "works": runs["unmodified"].get(c) == 0 and (runs[c].get(c) or 0) > 0} for c, f in FAULTS.items()}}
    ok = all(x["works"] for x in out["counters"].values())
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(dict(out, status="PASS" if ok else "FAIL"), f, indent=1)
    print("; ".join(f"{c}: unmodified {x['unmodified']}, planted \"{x['fault']}\" {x['planted']}" for c, x in out["counters"].items()))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
