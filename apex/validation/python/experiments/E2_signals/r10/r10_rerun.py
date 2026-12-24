"""R10 red-team: re-run the original E2 pipeline unchanged into out/r10/rerun/ and diff every numeric value
against the stored out/res_*.json. Usage: E2_GUARD=1 python r10_rerun.py [DATASET ...]"""
import json
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
E2 = os.path.dirname(HERE)
sys.path.insert(0, E2)
import run_e2  # noqa: E402
import e2data as D  # noqa: E402

DST = os.path.join(E2, "out", "r10", "rerun")
os.makedirs(DST, exist_ok=True)
run_e2.OUT = DST


def flat(x, p=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from flat(v, f"{p}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from flat(v, f"{p}[{i}]")
    else:
        yield p, x


if __name__ == "__main__":
    todo = sys.argv[1:] or D.DATASETS
    tot = same = 0
    for nm in todo:
        run_e2.run(nm)
        suf = run_e2.SUFFIX
        a = dict(flat(json.load(open(os.path.join(E2, "out", f"res_{nm}{suf}.json")))))
        b = dict(flat(json.load(open(os.path.join(DST, f"res_{nm}{suf}.json")))))
        diffs = []
        for k, va in a.items():
            if k.endswith("runtime_s"):
                continue
            vb = b.get(k, "MISSING")
            if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                ok = abs(va - vb) <= 1e-9 * max(1.0, abs(va))
            else:
                ok = va == vb
            tot += 1; same += ok
            if not ok:
                diffs.append((k, va, vb))
        extra = [k for k in b if k not in a]
        print(nm + suf, "values", len(a) - 1, "diffs", len(diffs), "extra keys", len(extra), diffs[:5], flush=True)
    print("TOTAL", same, "of", tot, "identical")
