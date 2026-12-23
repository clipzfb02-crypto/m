#!/usr/bin/env python3
"""merge_proof.py: shards joined against one single run of the same task list, and the planted faults (DEV-84).

  merge_proof.py --plan PLAN.json --pine FILE --single RUNDIR --shards RUNDIR ... --work DIR
The runs are dry runs (synthetic data). Compared: RESULTS.json with every row, family and acceptance line, RESULTS.md,
REDTEAM_60.md, FAILURES.md and every plug-in verdict file, after the times, the run folder's path and name, the measured
memory and the task keys (they cover the elapsed time inside each run file) are taken out. Nothing else is taken out.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(HERE, "..", "..", "runner")]
import p6_run as R  # noqa: E402
import shardlib as SH  # noqa: E402

DROP_ROW = ("seconds", "peak_rss_gb", "key", "resumed")
DROP_HEAD = ("gate_record", "runid", "started_utc", "finished_utc", "argv", "memory_guard", "shards")
TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)|\d+(\.\d+)? (ms|s)\b|\d+(\.\d+)?s\b")


def clean(text, dirs):
    """Without times and with one name for every run folder: a file made on a shard names that shard's folder."""
    for d in sorted({x for d in dirs for x in (os.path.abspath(d), R.rel(os.path.abspath(d)))}, key=len, reverse=True):
        text = text.replace(d, "@")
    for d in {os.path.basename(d) for d in dirs}:
        text = re.sub(rf"(\brunid\W{{1,4}}|\bRun `|^# Phase 6 RESULTS · ){re.escape(d)}\b", r"\1@run", text, flags=re.M)
    return TIME.sub("#", SH.VOLATILE.sub(b"", text.encode()).decode())


def verdicts(d, dirs):
    r = R.load_json(os.path.join(d, "RESULTS.json"))
    for k in DROP_HEAD:
        r["header"].pop(k, None)
    for t in r["tests"]:
        for k in DROP_ROW:
            t.pop(k, None)
    out = {"RESULTS.json": json.dumps(r, indent=1, sort_keys=True)}
    for p in ["REDTEAM_60.md", "FAILURES.md"] + sorted(os.path.relpath(x, d) for x in glob.glob(os.path.join(d, "plugins", "**", "*.json"), recursive=True)):
        with open(os.path.join(d, p), encoding="utf-8") as f:
            out[p] = f.read()
    with open(os.path.join(d, "RESULTS.md"), encoding="utf-8") as f:
        md = [re.sub(r" \[(resumed: |[\d.]+ s, peak ).*?\]", "", x) for x in f]
    out["RESULTS.md"] = "".join(md)
    return {k: clean(v, dirs) for k, v in out.items()}


def main():
    ap = argparse.ArgumentParser()
    for k in ("--plan", "--pine", "--single", "--work"):
        ap.add_argument(k, required=True)
    ap.add_argument("--shards", nargs="+", required=True)
    a = ap.parse_args()
    merge = [sys.executable, "-I", os.path.join(os.path.dirname(HERE), "merge.py")]
    shutil.rmtree(a.work, True)
    os.makedirs(a.work)
    packs = []
    for k, s in enumerate(a.shards):
        packs.append(os.path.join(a.work, f"p{k}"))
        print(subprocess.run(merge + ["pack", "--run", s, "--out", packs[-1]], capture_output=True, text=True).stdout.strip())

    plan = R.load_json(a.plan)

    def record(name, sha, end):
        """A planted STEP_LOG.md: these runs are dry, and their build may still be waiting for its gate."""
        p = os.path.join(a.work, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(f"## S20 gate · 2026-01-01T00:00:00Z\n\n- file: `apex/APEX_ULTIMATE.pine` sha256 `{sha}` (1 lines)\n- G6 record: snapshot `s` sha256 `{sha}`\n- **S20 GATE: {end}**\n" if sha else "# no record\n")
        return p
    good = record("gate_pass.md", plan["pine_sha256"], "PASS")

    def join(parts, pine=a.pine, plan=a.plan, out="m", gate=good):
        r = subprocess.run(merge + ["join", "--gate-log", gate, "--plan", plan, "--pine", pine, "--out", os.path.join(a.work, out), "--jobs", "2", "--mem-limit-gb", "3.6", "--quiet", "--parts", *parts], capture_output=True, text=True)
        return r.returncode, (r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or [""])[-1][:260], r.stdout
    bad = 0
    rc, why, log = join(packs[::-1])
    print("join:", rc, why, "|", " | ".join(log.strip().splitlines())[:300])
    joined = os.path.join(a.work, "m", "runner", plan["runid"])
    dirs = [a.single, joined] + a.shards
    one, many = verdicts(a.single, dirs), verdicts(joined, dirs)
    for k in sorted(set(one) | set(many)):
        same = one.get(k) == many.get(k)
        bad += not same
        print(f"{'IDENTICAL' if same else 'DIFFERENT':<10} {k} ({len(one.get(k) or '')} characters)")
        if not same:
            x, y = (one.get(k) or "").splitlines(), (many.get(k) or "").splitlines()
            for tag, v in (("single", one), ("merged", many)):               # for a look at the difference
                with open(os.path.join(a.work, f"{os.path.basename(k)}.{tag}"), "w", encoding="utf-8") as f:
                    f.write(v.get(k) or "")
            diff = [(p, q) for p, q in zip(x, y) if p != q]
            print(f"   {len(x)} / {len(y)} lines, {len(diff)} differ; first: {[(p[:200], q[:200]) for p, q in diff[:3]]}")

    def edit(k, f):
        """Shard k with SHARD.json changed by f and packed again (the package's own sha256 is right)."""
        d = os.path.join(a.work, "e")
        shutil.rmtree(d, True)
        shutil.copytree(a.shards[k], d)
        s = R.load_json(os.path.join(d, "SHARD.json"))
        f(s, d)
        with open(os.path.join(d, "SHARD.json"), "w") as g:
            json.dump(s, g)
        subprocess.run(merge + ["pack", "--run", d, "--out", d + "p"], capture_output=True)
        return [d + "p" if i == k else p for i, p in enumerate(packs)]

    def first(s, pred):
        return next(i for i in sorted(s["rows"]) if i in s["cache"] and pred(i, s["rows"][i]))
    other = os.path.join(a.work, "other.pine")
    with open(a.pine, encoding="utf-8") as f, open(other, "w", encoding="utf-8") as g:
        g.write(f.read() + "// x\n")
    cut = os.path.join(a.work, "cut")
    shutil.copytree(packs[1], cut)
    with open(os.path.join(cut, "part-000"), "r+b") as f:
        f.seek(1000)
        f.write(b"\0\0\0\0")

    def verdict(s, d):
        s["rows"][first(s, lambda i, r: r["status"] == "FAIL")].update(status="PASS")

    def key(s, d):
        s["cache"][first(s, lambda i, r: r["status"] in ("PASS", "DONE"))]["key"] = "0" * 64

    def file(s, d):
        p = next(p for p, e in sorted(s["files"].items()) if e["ship"] and p.endswith(".json"))
        with open(os.path.join(d, p[7:]), "a") as f:
            f.write(" ")
    ctl = [("no gate record", lambda: join(packs, gate=record("g0.md", "", ""))), ("a gate record of another build", lambda: join(packs, gate=record("g1.md", "4" * 64, "PASS"))),
           ("a gate record that says FAILED", lambda: join(packs, gate=record("g2.md", plan["pine_sha256"], "FAILED"))),
           ("a missing shard", lambda: join(packs[:-1])), ("a shard twice", lambda: join(packs + packs[:1])),
           ("another .pine here", lambda: join(packs, pine=other)),
           ("a shard of another .pine", lambda: join(edit(0, lambda s, d: s["header"]["pine"].update(sha256="1" * 64)))),
           ("a shard of another plan", lambda: join(edit(1, lambda s, d: s.update(plan_sha256="2" * 64)))),
           ("a shard with another tool", lambda: join(edit(1, lambda s, d: s["header"]["harness"]["parity.py"].update(sha256="3" * 64)))),
           ("a damaged package", lambda: join([packs[0], cut] + packs[2:])), ("an unfinished shard", lambda: join(edit(1, lambda s, d: s.update(unfinished=["x"])))),
           ("a changed result file", lambda: join(edit(1, file))), ("a stale key", lambda: join(edit(1, key))), ("a FAIL turned into PASS", lambda: join(edit(FAILS, verdict)))]
    FAILS = next(k for k, s in enumerate(a.shards) if any(r["status"] == "FAIL" and i in x["cache"] for x in [R.load_json(os.path.join(s, "SHARD.json"))] for i, r in x["rows"].items()))
    for name, f in ctl:
        rc, why, _ = f()
        ok = rc == 3 and why.startswith("REFUSED")
        bad += not ok
        print(f"{'refused' if ok else 'NOT REFUSED':<12} {name}: {why[:200]}")
    print("PROOF", "OK" if not bad else f"FAILED ({bad})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
