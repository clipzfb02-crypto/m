#!/usr/bin/env python3
"""merge.py: send one shard's results, and join all shards into one run (VALIDATION_PLAN DEV-84).

  merge.py pack  --run DIR --out DIR                       SHARD.json and the files to send, as one .tar.xz in pieces < 45 MB
  merge.py join  --plan PLAN.json --pine FILE --out OUTROOT (--parts DIR ... | --branches PREFIX) [--real-run]
  merge.py branch --plan PLAN.json --shard K --branch NAME  exit 3 when that branch holds the package of another plan or .pine
  merge.py gate  --plan PLAN.json                           exit 0 when the gate record that `join` needs is there, else 3

Sealed run (DEV-99): the shards may run while the Phase 5 gate still runs on the same bytes. Before it fetches or opens any
package, `join` refuses unless apex/APEX_TESTS/phase5/STEP_LOG.md holds a gate record with GATE: PASS for exactly the plan's
.pine sha256. A plan of a dry run (synthetic data) is held to the same rule; only there may --gate-log name another file.

`join` refuses: a missing shard, a shard twice, one of another plan, .pine, suite, tool or package version, data file or
machine setup, an unfinished shard, a file that differs from its recorded sha256, a task whose key (command, tools, data,
inputs) is not the one computed here, a verdict that differs from the one computed here on the same files, and two copies of a
shared step that differ. Nothing is run again except the joint tasks of the plan, which read several machines' results.
The roll-up, the acceptance table and the report are the runner's own.
"""
import argparse
import glob
import hashlib
import io
import json
import lzma
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "runner"), HERE]
import p6_run as R  # noqa: E402
import shardlib as SH  # noqa: E402
from shardlib import Refused  # noqa: E402

PIECE = 45_000_000
SAME = ("node", "pinets", "python", "python_packages", "harness")            # header entries that must be equal everywhere


def cmd_pack(a):
    with open(os.path.join(a.run, "SHARD.json"), encoding="utf-8") as f:
        d = json.load(f)
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    buf = tempfile.TemporaryFile()
    with lzma.open(buf, "wb", preset=6) as xz, tarfile.open(fileobj=xz, mode="w|") as tar:
        def add(name, path):
            i = tarfile.TarInfo(name)
            i.size = os.path.getsize(path)
            with open(path, "rb") as f:
                tar.addfile(i, f)
        add("SHARD.json", os.path.join(a.run, "SHARD.json"))
        for p, e in sorted(d["files"].items()):
            if e["ship"]:
                if not p.startswith("{OUTD}/"):
                    print(f"pack: {p} is outside the run folder")
                    return 1
                add("files/" + p[7:], os.path.join(a.run, p[7:]))
    buf.seek(0)
    h, n, total = hashlib.sha256(), 0, 0
    while True:
        b = buf.read(PIECE)
        if not b:
            break
        with open(os.path.join(a.out, f"part-{n:03d}"), "wb") as f:
            f.write(b)
        h.update(b)
        n, total = n + 1, total + len(b)
    with open(os.path.join(a.out, "MANIFEST.json"), "w", encoding="utf-8") as f:
        json.dump({"schema": "p6-pack/1", "shard": d["shard"], "plan_sha256": d["plan_sha256"], "pine_sha256": d["header"]["pine"]["sha256"], "pieces": n, "bytes": total, "sha256": h.hexdigest()}, f, indent=1)
    print(f"packed shard {d['shard']}: {total / 1e6:.1f} MB in {n} piece(s)")
    return 0


def git(*a):
    return subprocess.run(["git", "-C", R.ROOT, *a], capture_output=True)


def branch_package(branch, name, plan, remote):
    """The local ref of a remote branch, or None when it does not exist. Refused when its MANIFEST.json names another plan or .pine:
    a stopped run's branches cannot be deleted, so they stay there unread (DEV-99) and a new run takes another prefix."""
    loc = f"refs/p6-shards/{name}"
    r = git("ls-remote", "--exit-code", remote, f"refs/heads/{branch}")
    if r.returncode == 2:
        return None
    if r.returncode or git("fetch", "-q", "--no-tags", "--depth", "1", remote, f"+refs/heads/{branch}:{loc}").returncode:
        raise Refused(f"branch {branch} could not be read from {remote}: {r.stderr.decode()[-200:].strip()}")
    try:
        man = json.loads(git("show", f"{loc}:phase6_shard/MANIFEST.json").stdout)
        why = SH.other_run(man, plan) or ("" if str(man.get("shard")) == name else f"the package of shard {man.get('shard')}, not {name}")
    except (ValueError, AttributeError):
        why = "without a shard package"
    if why:
        raise Refused(f"branch {branch} is {why}; it was not opened")
    return loc


def fetch(prefix, plan, tmp, remote):
    """One folder per shard branch PREFIX<name>, as `pack` wrote it."""
    out = []
    for m in plan["machines"]:
        loc = branch_package(prefix + m["name"], m["name"], plan, remote)
        if loc is None:
            raise Refused(f"shard {m['name']}: no branch {prefix}{m['name']}")
        d = os.path.join(tmp, m["name"])
        os.makedirs(d)
        for f in git("ls-tree", "--name-only", loc, "phase6_shard/").stdout.decode().split():
            with open(os.path.join(d, os.path.basename(f)), "wb") as g:
                g.write(git("show", f"{loc}:{f}").stdout)
        out.append(d)
    return out


def unpack(d, dst, plan):
    try:
        with open(os.path.join(d, "MANIFEST.json"), encoding="utf-8") as f:
            man = json.load(f)
        if SH.other_run(man, plan):
            raise Refused(f"{d}: shard {man.get('shard')} is {SH.other_run(man, plan)}; it was not opened")
        raw = b"".join(open(os.path.join(d, f"part-{k:03d}"), "rb").read() for k in range(man["pieces"]))
    except (OSError, ValueError, KeyError) as e:
        raise Refused(f"{d}: no complete shard package ({type(e).__name__}: {e})")
    if len(glob.glob(os.path.join(d, "part-*"))) != man["pieces"] or hashlib.sha256(raw).hexdigest() != man["sha256"]:
        raise Refused(f"{d}: the package differs from its sha256")
    with tarfile.open(fileobj=io.BytesIO(lzma.decompress(raw))) as tar:
        tar.extractall(dst, filter="data")
    with open(os.path.join(dst, "SHARD.json"), encoding="utf-8") as f:
        s = json.load(f)
    if (s.get("schema"), s.get("shard"), s.get("plan_sha256")) != (SH.SCHEMA, man["shard"], man["plan_sha256"]):
        raise Refused(f"{d}: SHARD.json and MANIFEST.json do not belong together")
    s["dir"] = dst
    return s


def check_shards(ctx, plan, shards):
    names = [s["shard"] for s in shards]
    want = [m["name"] for m in plan["machines"]]
    dup, miss, odd = sorted({x for x in names if names.count(x) > 1}), [x for x in want if x not in names], [x for x in names if x not in want]
    if dup or miss or odd:
        raise Refused("; ".join(f"shard {w}: {', '.join(v)}" for w, v in (("missing", miss), ("there twice", dup), ("not in the plan", odd)) if v))
    for s in shards:
        h, n = s["header"], s["shard"]
        if s["plan_sha256"] != plan["sha256"] or s["runid"] != plan["runid"] or s["dry"] != plan["dry"]:
            raise Refused(f"shard {n} is of another plan")
        if h["pine"]["sha256"] != ctx.pine_sha:
            raise Refused(f"shard {n} ran another .pine: {h['pine']['sha256'][:12]}, not {ctx.pine_sha[:12]}")
        for k in SAME:
            if h.get(k) != ctx.header.get(k):
                x, y = h.get(k), ctx.header.get(k)
                what = [i for i in set(x) | set(y) if x.get(i) != y.get(i)][:3] if isinstance(x, dict) and isinstance(y, dict) else [x, y]
                raise Refused(f"shard {n}: {k} differs from this machine: {what}")
        if h["vp"]["sha256"] != ctx.header["vp"]["sha256"]:
            raise Refused(f"shard {n}: another plan text")
        if s["unfinished"]:
            raise Refused(f"shard {n} is not finished: {', '.join(s['unfinished'][:4])}; start its worker again")


def place(ctx, s):
    """Put a shard's files into the run folder, each checked against its sha256."""
    for p, e in s["files"].items():
        if not e["ship"]:
            continue
        src, dst = os.path.join(s["dir"], "files", p[7:]), os.path.join(ctx.outd, p[7:])
        if not p.startswith("{OUTD}/") or not os.path.isfile(src) or R.sha256_file(src) != e["sha256"]:
            raise Refused(f"shard {s['shard']}: {p} is missing or differs from its sha256")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        if os.path.exists(dst + ".gz"):
            os.remove(dst + ".gz")


def up(ctx, files):
    return {SH.unport(ctx, R, p): h for p, h in files.items()}


def verify(ctx, tasks, plan, s):
    """Every row of a shard, made again here from its stored outputs. Returns the rows."""
    sel = SH.begin(R, ctx, tasks, plan, s["shard"])
    ctx.cache = {i: dict(c, files=up(ctx, c["files"])) for i, c in s["cache"].items()}
    ctx.remote = {SH.unport(ctx, R, p): e["sha256"] for p, e in s["files"].items() if not e["ship"]}
    ctx.remote_meta = {SH.unport(ctx, R, p): m for p, m in s["metas"].items()}
    done, left = {}, list(sel)
    ids = {t.id for t in sel}
    while left:
        ready = [t for t in left if all(d in done or d not in ids for d in t.deps)]
        if not ready:
            raise Refused(f"shard {s['shard']}: dependency cycle")
        for t in ready:
            left.remove(t)
            sent = s["rows"].get(t.id)
            if sent is None:
                raise Refused(f"shard {s['shard']}: no row for {t.id}")
            if t.internal == "pack":
                done[t.id] = sent
                continue
            r = R.execute(ctx, t, done, cached_only=True)
            if r is None:
                raise Refused(f"shard {s['shard']}: {t.id}: the stored result is stale (another command, tool, input or output)")
            r = done[t.id] = R.apply_dev62(t, r, done)
            if (r["status"], r["reason"]) != (sent["status"], sent["reason"]):
                raise Refused(f"shard {s['shard']}: {t.id}: {sent['status']} there, {r['status']} here ({sent['reason']} / {r['reason']})"[:600])
    if set(s["rows"]) != ids:
        raise Refused(f"shard {s['shard']}: rows of other tasks: {sorted(set(s['rows']) - ids)[:3]}")
    return done


def need_gate(plan, gate_log=None):
    """DEV-99. Refuses in code; it runs before a package is fetched or opened."""
    if gate_log and not plan["dry"]:
        raise Refused("--gate-log is for plans of dry runs; a real run reads STEP_LOG.md")
    p = gate_log or os.path.join(R.ROOT, "apex", "APEX_TESTS", "phase5", "STEP_LOG.md")
    try:
        with open(p, encoding="utf-8") as f:
            ok, why = SH.gate_record(f.read(), plan.get("pine_sha256"))
    except OSError as e:
        ok, why = False, f"no gate record: {e}"
    if not ok:
        raise Refused(f"sealed (DEV-99): {why}. No shard was opened")
    return why


def join(a):
    plan = R.load_json(a.plan)
    if not plan["dry"] and not a.real_run:
        raise Refused("the join computes statistics on real data; that needs --real-run")
    if plan.get("sha256") != SH.plan_sha(plan):
        raise Refused("the plan file is damaged")
    gate = need_gate(plan, a.gate_log)
    ns = argparse.Namespace(pine=a.pine, out=a.out, dry_run=plan["dry"], only=None, jobs=a.jobs, resume=True, runid=plan["runid"], list=False, plan=False, mem_limit_gb=a.mem_limit_gb, mem_wait_min=120)
    outd = os.path.join(os.path.abspath(a.out), "runner", plan["runid"])
    if os.path.isdir(outd):
        shutil.rmtree(outd) if os.path.isfile(os.path.join(outd, ".merge")) else None
        if os.path.isdir(outd):
            raise Refused(f"{R.rel(outd)} exists and is not a merge folder")
    os.makedirs(outd)
    open(os.path.join(outd, ".merge"), "w").close()
    ctx = R.Ctx(ns, R.load_json(R.SUITE_PATH))
    R.build_header(ctx)
    tasks = R.build_tasks(ctx)
    SH.check_plan(R, ctx, tasks, plan)
    with tempfile.TemporaryDirectory(prefix="p6merge_", dir=os.path.dirname(outd)) as tmp:
        dirs = a.parts or fetch(a.branches, plan, tmp, a.remote)
        shards = [unpack(d, os.path.join(tmp, f"u{k}"), plan) for k, d in enumerate(dirs)]
        check_shards(ctx, plan, shards)
        order = {m["name"]: k for k, m in enumerate(plan["machines"])}
        done, owner, cache, remote, metas, norm = {}, {}, {}, {}, {}, {}
        for s in sorted(shards, key=lambda s: -order[s["shard"]]):       # the first shard comes last: its copy of a shared step stays
            place(ctx, s)
            for i, r in verify(ctx, tasks, plan, s).items():
                if i in done and (r["status"], r["reason"]) != (done[i]["status"], done[i]["reason"]):
                    raise Refused(f"{i}: shards {owner[i]} and {s['shard']} disagree: {done[i]['status']} / {r['status']}")
                if i in done and not (SH.SHARED.match(i) or done[i].get("mode") != "run"):
                    raise Refused(f"{i} was run by shards {owner[i]} and {s['shard']}")
                done[i], owner[i] = r, s["shard"]
            for p, e in s["files"].items():
                if not e.get("norm"):
                    continue
                n = SH._norm(ctx, os.path.join(s["dir"], "files", p[7:])) if e["ship"] else e["norm"]      # of the shipped copy, by the rule of this checkout (DEV-105)
                if norm.setdefault(p, n) != n:
                    raise Refused(f"{p}: two shards made different copies of this shared file")
            cache.update(ctx.cache)
            remote.update(ctx.remote)
            metas.update(ctx.remote_meta)
        ctx.cache, ctx.remote, ctx.remote_meta = cache, remote, metas
        ctx.save_cache()
        by = {t.id: t for t in tasks}
        lost = [t.id for t in tasks if t.id not in done and SH.is_process(t) and t.id not in plan["joint"]]
        if lost:
            raise Refused(f"in no shard: {', '.join(lost[:5])}")
        ctx.publish = not ctx.dry
        ctx.header["memory_guard"] = {"limit_gb": round(ctx.guard.limit, 1), "heavy_gb": ctx.guard.heavy, "total_gb": round(R.G.total_gb(), 1)}
        blind = next((s["header"]["blind_controls"] for s in shards if s["header"].get("blind_controls")), None)
        if blind and ctx.header.get("blind_controls") != blind:
            raise Refused("the blind controls' hashes differ")
        ctx.header["gate_record"] = {"pine_sha256": plan["pine_sha256"], "gate_utc": gate}
        ctx.header["shards"] = {s["shard"]: {"git": s["header"]["git"]["sha"], "started_utc": s["header"]["started_utc"], "rows": len(s["rows"])} for s in sorted(shards, key=lambda s: order[s["shard"]])}
    assert all(i in by for i in done)
    print(f"merge: {len(shards)} shards verified, {len(done)} rows; {len(tasks) - len(done)} rows left to make here", flush=True)
    results = R.run_all(ctx, tasks, given=done, progress=not a.quiet)
    fam = R.family_rows(ctx, results)
    acs = R.ac_rows(ctx, fam)
    code = R.exit_code(ctx, acs)
    R.write_report(ctx, results, fam, acs, code)
    print(f"RESULTS: {R.rel(os.path.join(ctx.outd, 'RESULTS.md'))} (exit {code})")
    return code


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="c", required=True)
    p = sp.add_parser("pack")
    p.add_argument("--run", required=True)
    p.add_argument("--out", required=True)
    p = sp.add_parser("join")
    for k in ("--plan", "--pine", "--out"):
        p.add_argument(k, required=True)
    p.add_argument("--parts", nargs="*")
    p.add_argument("--branches")
    p.add_argument("--remote", default="origin")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--mem-limit-gb", type=float, default=None)
    p.add_argument("--real-run", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--gate-log", default=None, help="dry plans only: a planted gate record")
    p = sp.add_parser("gate")
    p.add_argument("--plan", required=True)
    p = sp.add_parser("branch")
    p.add_argument("--plan", required=True)
    p.add_argument("--branch", required=True)
    p.add_argument("--shard", required=True)
    p.add_argument("--remote", default="origin")
    a = ap.parse_args()
    if a.c == "pack":
        return cmd_pack(a)
    if a.c == "join" and bool(a.parts) == bool(a.branches):
        ap.error("--parts or --branches")
    try:
        if a.c == "branch":
            print("this run's package" if branch_package(a.branch, a.shard, R.load_json(a.plan), a.remote) else "no such branch yet")
            return 0
        if a.c == "gate":
            print("gate record: PASS,", need_gate(R.load_json(a.plan)))
            return 0
        return join(a)
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
