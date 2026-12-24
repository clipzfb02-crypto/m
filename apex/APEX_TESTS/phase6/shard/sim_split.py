#!/usr/bin/env python3
"""sim_split.py: sim/p6p1_sim.py `run` by seed ranges (DEV-84).

  truth --out DIR --H 60 --truth-paths N                                  the truth table, once
  part  --truth DIR --dir D --part-out F.json.gz -- <arguments of `run`>  the streams of --seeds a-b, stored one by one
  join  --part F ... -- <arguments of `run` for all seeds>                streams.jsonl, then the simulator's own `run`

A stream's random numbers come from its seed, pattern and configuration alone, so it is the same in any process. `join`
refuses parts that differ in anything but their seeds, a seed that is missing or there twice, and a wrong truth table. It
writes the streams in the simulator's job order and calls the simulator's own `run`, which finds nothing left to compute
and writes the same meta.json and report as one single run. If a stream were missing, it would be computed there: `join`
stops before that.
"""
import argparse
import gzip
import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "sim"))
import p6p1_sim as S  # noqa: E402

FREE = ("seeds", "label")                       # what may differ between a part's meta.json and the joined run's


def arg(rest, k, d=None):
    return rest[rest.index(k) + 1] if k in rest else d


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def order(meta):
    pat = {p: i for i, p in enumerate(meta["patterns"])}
    cid = {c["cid"]: i for i, c in enumerate(meta["configs"])}
    return lambda d: (cid[d["cid"]], pat[d["pattern"]], d["seed"])


def put_truth(src, dst, H, paths):
    os.makedirs(dst, exist_ok=True)
    a, b = S.truth_path(src, H, paths), S.truth_path(dst, H, paths)
    if not os.path.isfile(a):
        raise SystemExit(f"no truth table {a}")
    shutil.copyfile(a, b + ".tmp")
    os.replace(b + ".tmp", b)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cut = argv.index("--") if "--" in argv else len(argv)
    own, rest = argv[:cut], argv[cut + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["truth", "part", "join"])
    ap.add_argument("--out")
    ap.add_argument("--H", type=int, default=60)
    ap.add_argument("--truth-paths", type=int, default=200_000)
    ap.add_argument("--truth")
    ap.add_argument("--dir")
    ap.add_argument("--part-out")
    ap.add_argument("--part", action="append", default=[])
    a = ap.parse_args(own)
    if a.cmd == "truth":
        _, h = S.load_or_build_truth(a.out, a.H, a.truth_paths)
        print(f"truth table sha256 {h}")
        return 0
    if not rest or rest[0] != "run" or "--no-control" in rest:
        raise SystemExit("the arguments after -- must be a `run` of p6p1_sim.py")
    H, paths, want = int(arg(rest, "--H", 60)), int(arg(rest, "--truth-paths", 200_000)), S.parse_seeds(arg(rest, "--seeds", "1-20"))
    if a.cmd == "part":
        put_truth(a.truth, a.dir, H, paths)
        rc = S.main(rest + ["--out", a.dir])
        if rc:
            return rc
        with open(os.path.join(a.dir, "meta.json"), encoding="utf-8") as f:
            meta = json.load(f)
        rows = sorted(S.load_results(os.path.join(a.dir, "streams.jsonl")), key=order(meta))
        body = json.dumps({"schema": "sim-part/1", "sim_sha256": sha(S.__file__), "meta": meta, "rows": rows}).encode()
        os.makedirs(os.path.dirname(os.path.abspath(a.part_out)), exist_ok=True)
        with open(a.part_out + ".tmp", "wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as g:
            g.write(body)
        os.replace(a.part_out + ".tmp", a.part_out)
        print(f"part {arg(rest, '--seeds')}: {len(rows)} streams")
        return 0
    out = arg(rest, "--out")
    first, rows, seen, truth = None, [], {}, None
    for p in a.part:
        with gzip.open(p, "rb") as f:
            d = json.loads(f.read())
        if d.get("schema") != "sim-part/1" or d["sim_sha256"] != sha(S.__file__):
            raise SystemExit(f"{p}: made by another simulator")
        m = {k: v for k, v in d["meta"].items() if k not in FREE}
        first = first or m
        if m != first:
            raise SystemExit(f"{p}: other settings: {[k for k in m if m[k] != first.get(k)]}")
        for s in S.parse_seeds(d["meta"]["seeds"]):
            if s in seen:
                raise SystemExit(f"seed {s} is in {seen[s]} and {p}")
            seen[s] = p
        n = len(S.parse_seeds(d["meta"]["seeds"])) * len(m["patterns"]) * len(m["configs"])
        if len({r["key"] for r in d["rows"]}) != n or len(d["rows"]) != n or {r["seed"] for r in d["rows"]} != set(S.parse_seeds(d["meta"]["seeds"])):
            raise SystemExit(f"{p}: {len(d['rows'])} streams, {n} expected")
        rows += d["rows"]
    if set(seen) != set(want):
        raise SystemExit(f"seeds missing: {sorted(set(want) - set(seen))[:10]}; not asked for: {sorted(set(seen) - set(want))[:10]}")
    if os.path.isdir(out):
        shutil.rmtree(out)
    put_truth(a.truth, out, H, paths)
    truth = sha(S.truth_path(out, H, paths))
    if any(truth != h for h in first["truth_sha256"].values()):
        raise SystemExit("the parts used another truth table")
    rows.sort(key=order(first))
    with open(os.path.join(out, "streams.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    if int(arg(rest, "--bars")) != first["bars"] or H != first["H"]:
        raise SystemExit("the parts used other bars or another H")
    before = sha(os.path.join(out, "streams.jsonl"))
    real = S._wrun

    def none_left(job):
        raise SystemExit(f"stream {job} is in no part")
    S._wrun = none_left
    try:
        rc = S.main(rest)
    finally:
        S._wrun = real
    with open(os.path.join(out, "meta.json"), encoding="utf-8") as f:
        got = {k: v for k, v in json.load(f).items() if k not in FREE}
    if got != first or sha(os.path.join(out, "streams.jsonl")) != before:
        raise SystemExit("the joined run's settings differ from the parts'")
    return rc


if __name__ == "__main__":
    sys.exit(main())
