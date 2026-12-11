"""R10 check 1: rerun the unchanged e17run.py on a set of datasets into out/r10/rerun/ and compare every stored
array with the original out/<name>.npz (bit-identical expected). Usage: r10_rerun.py NAME [NAME ...]"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import e17run  # noqa: E402

RR = os.path.join(EXP, "out", "r10", "rerun")
os.makedirs(RR, exist_ok=True)
e17run.OUT = RR


def compare(name):
    a = np.load(os.path.join(EXP, "out", f"{name}.npz"))
    b = np.load(os.path.join(RR, f"{name}.npz"))
    diff = []
    for k in a.files:
        x, y = a[k], b[k]
        if x.shape != y.shape:
            diff.append((k, "shape", x.shape, y.shape))
            continue
        if x.dtype.kind in "fc":
            same = np.array_equal(x, y, equal_nan=True)
            if not same:
                d = np.nanmax(np.abs(x.astype(float) - y.astype(float)))
                diff.append((k, "maxabs", float(d)))
        elif not np.array_equal(x, y):
            diff.append((k, "differs"))
    missing = sorted(set(a.files) ^ set(b.files))
    return len(a.files), diff, missing


if __name__ == "__main__":
    lines = []
    for nm in sys.argv[1:]:
        e17run.run(nm)
        n, diff, missing = compare(nm)
        line = f"{nm}: {n} arrays compared; differing {diff if diff else 'none'}; key mismatch {missing or 'none'}"
        print(line, flush=True)
        lines.append(line)
    with open(os.path.join(EXP, "out", "r10", "rerun_compare.txt"), "a") as fh:
        fh.write("\n".join(lines) + "\n")
