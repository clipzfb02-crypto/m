#!/usr/bin/env python3
"""Plain sanity proof of the blind controls, without any evaluator. For the unmodified script and each control:
run the full synthetic file and later starts, compare the plots bar by bar, and count
  dis    later-run bars j >= 13 where the two runs differ
  new    of these, bars where the unmodified script's two runs agree
  tail   new bars inside the last 1,000 bars, and last = the last new bar (j)
  post   new tail bars where the two runs' compared targets all formed at least 5 chart bars after the later start
Usage: sanity.py --pine FILE --work DIR [--skips 250,1000] [--bars 3000] [--seed 66]   (one PineTS run at a time)"""
import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../../.."))
FIELDS = {"DOL side": ("DOL side", ["BC shown formT s"]), "shown price": ("BC shown price", ["BC shown formT s"]),
          "Target up": ("Target ▲ price", ["BC up formT s"]), "Target dn": ("Target ▼ price", ["BC dn formT s"]),
          "DS up": ("Draw Score ▲", ["BC up formT s"]), "DS dn": ("Draw Score ▼", ["BC dn formT s"])}


def sh(*c):
    r = subprocess.run(c, cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"FAILED ({r.returncode}): {' '.join(c)}\n{r.stdout[-800:]}{r.stderr[-800:]}")


def load(pine, data, skip, out):
    if not os.path.exists(out):
        sh("node", "--max-old-space-size=2800", "apex/validation/pine/run_pinets.mjs", "--script", pine, "--append",
           os.path.join(HERE, "sanity_probe.pine"), "--data", data, "--tf", "5", "--symbol", "NQ", "--skip", str(skip),
           "--quiet", "--out", out)
    d = json.load(open(out))
    return d["times"], d["plots"]


def col(plots, prefix):
    k = [x for x in plots if x.startswith(prefix)]
    if len(k) != 1:
        sys.exit(f"plot {prefix!r}: {len(k)} matches")
    v = plots[k[0]]
    return v if isinstance(v, list) else v["data"]


def ne(a, b):
    return (a is None) != (b is None) or (a is not None and abs(a - b) > 1e-9)


ap = argparse.ArgumentParser()
ap.add_argument("--pine", required=True)
ap.add_argument("--work", required=True)
ap.add_argument("--skips", default="250,1000")
ap.add_argument("--bars", default="3000")
ap.add_argument("--seed", default="66")
a = ap.parse_args()
os.makedirs(a.work, exist_ok=True)
sha = hashlib.sha256(open(a.pine, "rb").read()).hexdigest()
tag = f"{sha[:8]}_{a.bars}_{a.seed}"
data = os.path.join(a.work, f"syn_{tag}.csv")
sh(sys.executable, os.path.join(HERE, "gen_data.py"), data, a.bars, a.seed)
print("pine sha256", sha, "\ndata sha256", hashlib.sha256(open(data, "rb").read()).hexdigest())
scripts = {"base": a.pine}
for p in sorted(glob.glob(os.path.join(HERE, "bc[0-9]_*.py"))):
    n = os.path.basename(p)[:3]
    scripts[n] = os.path.join(a.work, f"{n}_{tag}_{hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]}.pine")
    sh(sys.executable, p, "--pine", a.pine, "--out", scripts[n])
bad = {}
for n, pine in scripts.items():
    stem = os.path.join(a.work, os.path.basename(pine)[:-5] + "_" + tag)
    tF, pF = load(pine, data, 0, stem + "_s0.json")
    for k in map(int, a.skips.split(",")):
        tL, pL = load(pine, data, k, f"{stem}_s{k}.json")
        assert tF[k:] == tL, "the two runs' bar times do not line up"
        N = len(tL)
        for f, (title, keys) in FIELDS.items():
            F, L = col(pF, title)[k:], col(pL, title)
            dis = [j for j in range(13, N) if ne(F[j], L[j])]
            if n == "base":
                bad[k, f] = set(dis)
                print(f"base skip {k:5d} {f:12s} dis {len(dis):5d}  tail {sum(j >= N - 1000 for j in dis):4d}  last {max(dis, default=-1):5d} of {N}")
                continue
            new = [j for j in dis if j not in bad[k, f]]
            tail = [j for j in new if j >= N - 1000]
            t0 = tL[0] / 1000.0 + 5 * 300
            forms = [col(p, key)[o:] for key in keys for p, o in ((pF, k), (pL, 0))]
            post = sum(all(x[j] is not None and x[j] >= t0 for x in forms) for j in tail)
            print(f"{n}  skip {k:5d} {f:12s} dis {len(dis):5d}  new {len(new):5d}  tail {len(tail):4d}  post {post:4d}  last {max(new, default=-1):5d} of {N}")
