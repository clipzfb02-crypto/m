"""R10 check 4 (R10 second pass): reproduce the E17 evaluation end to end in a sandbox.

The unchanged e17eval.py and e17summ.py are run with OUT pointed at out/r10/evalrepro/, which holds symlinks to the
stored per-dataset arrays out/<name>.npz (themselves shown bit-identical to a fresh e17run.py rerun by r10_rerun.py).
  1. stage 'dev'  -> a fresh dev_choices.json; its SHA-256 must equal the frozen hash in out/dev_choices.sha256
                     (the DEV choices are a deterministic function of the WF-dev rows and the frozen code);
  2. stage 'test' -> a fresh results_test.json, compared value by value with out/results_test.json
                     (bootstrap seeds are fixed, so every CI and p-value must reproduce);
  3. e17summ dev/test -> fresh decisions_{dev,test}.json, compared with out/decisions_{dev,test}.json.
Usage: r10_eval_repro.py  -> out/r10/evalrepro.txt"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import e17data  # noqa: E402
import e17eval  # noqa: E402
import e17summ  # noqa: E402

SB = os.path.join(EXP, "out", "r10", "evalrepro")
os.makedirs(SB, exist_ok=True)


def walk(a, b, path, diffs, tol=0.0):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                diffs.append((path + "/" + str(k), "missing"))
                continue
            walk(a[k], b[k], path + "/" + str(k), diffs, tol)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append((path, "len"))
            return
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", diffs, tol)
    elif isinstance(a, float) and isinstance(b, float):
        if not (a == b or (math.isnan(a) and math.isnan(b)) or abs(a - b) <= tol * max(1.0, abs(a))):
            diffs.append((path, a, b))
    elif a != b:
        diffs.append((path, a, b))


def main():
    for fam, names in e17data.FAMILIES.items():
        for nm in names:
            dst = os.path.join(SB, f"{nm}.npz")
            if not os.path.exists(dst):
                os.symlink(os.path.join(EXP, "out", f"{nm}.npz"), dst)
    e17eval.OUT = SB
    e17summ.OUT = SB
    lines = []
    e17eval.main("dev")
    h_new = open(os.path.join(SB, "dev_choices.sha256")).read().split()[0]
    h_old = open(os.path.join(EXP, "out", "dev_choices.sha256")).read().split()[0]
    lines.append(f"dev_choices.json SHA-256 fresh {h_new[:12]}... frozen {h_old[:12]}... equal: {h_new == h_old}")
    e17eval.main("test")
    for stage in ("dev", "test"):
        a = json.load(open(os.path.join(EXP, "out", f"results_{stage}.json")))
        b = json.load(open(os.path.join(SB, f"results_{stage}.json")))
        d0 = []
        walk(a, b, "", d0, 0.0)
        d1 = []
        walk(a, b, "", d1, 1e-9)
        lines.append(f"results_{stage}.json: {len(d0)} values differ exactly, {len(d1)} beyond 1e-9 relative; "
                     f"examples {d1[:5]}")
    for stage in ("dev", "test"):
        e17summ.main(stage)
        a = json.load(open(os.path.join(EXP, "out", f"decisions_{stage}.json")))
        b = json.load(open(os.path.join(SB, f"decisions_{stage}.json")))
        d1 = []
        walk(a, b, "", d1, 1e-9)
        lines.append(f"decisions_{stage}.json: {len(d1)} values differ beyond 1e-9; examples {d1[:5]}")
    print("\n".join(lines), flush=True)
    with open(os.path.join(EXP, "out", "r10", "evalrepro.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
