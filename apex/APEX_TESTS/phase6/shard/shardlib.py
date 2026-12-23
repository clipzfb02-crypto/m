"""shardlib.py: the parts of a Phase 6 run that know about shards (VALIDATION_PLAN DEV-84). p6_run.py and merge.py call it.

A shard runs whole tasks of the one task list that a single run has, with the same commands. It gives no verdict file. What it
sends back is SHARD.json (its rows, the runner's cache entries and the sha256 of every output) and the files that a later step
reads. The big raw records stay on the machine: their hash, their verdict and their run header travel.
"""
import hashlib
import json
import os
import re

SCHEMA = "p6-shard/1"
GATE_STEP = 20                                # the Phase 5 gate of the finished script
# made again on every machine that needs them (cheap, deterministic). merge.py compares the copies.
SHARED = re.compile(r"^(R-151/hooked-copy|X-HOLD/walks|VP-0[a-e]/.*|sim/P6-P1/(occupancy|truth)|VP-R4/dev62/ES_1h|VP-R3/DEV-66/blind/build"
                    r"|VP-R3/PC-HOLD1/(build|clean-run/NQ_1h/.*|run/NQ_1h/.*|clean-check/NQ_1h|check/NQ_1h))$")
# started once, by merge.py: each reads the results of several machines
JOINT = re.compile(r"^(sim/P6-P1/run|plugin/sim|VP-R4/ES_1h-live|VP-R4/ES_1h-ticks-from-ES_5m|plugin/check_apex/[^/]+|plugin/parity|plugin/parity-datasets)$")
# the outputs of these tasks stay on the machine that made them (never a file that p6_run.py hashes into the key of its readers: merge.py
# could not make those keys again; test_shard.py checks it)
RAW = re.compile(r"^(stress/(P2?|R)/[^/]+/run(/|$)|VP-R3/(P|R)/run/|VP-R3/PC-HOLD1/(clean-)?run/|VP-R3/DEV-66/blind/run/|dumps/|VP-C3/P2?/run/|VP-C3/SYN(-NQ)?/run|X-HOLD/(run/|walks$))")
VOLATILE = re.compile(rb'"(ms|bars_per_s|secs|seconds|started|finished|started_utc|finished_utc|elapsed_s|written_utc)":\s*("[^"]*"|[-0-9.e+]+)')


class Refused(Exception):
    pass


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def gate_record(text, pine_sha, step=GATE_STEP):
    """(True, when) if the LAST entry of that step's gate in STEP_LOG.md for exactly this .pine says GATE: PASS, else (False, why).

    An entry starts at "## S<step> gate · TIME" and ends at the next "## " outside a code block. It counts as PASS only with one
    verdict line, "GATE: PASS", and a snapshot of the same sha256 (step_gate.sh writes both together). Text elsewhere never counts."""
    if not re.fullmatch(r"[0-9a-f]{64}", pine_sha or ""):
        return False, "no .pine sha256 to look for"
    entries, cur, fence = [], None, False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        if not fence and line.startswith("## "):
            m = re.match(rf"## S{step} gate · (\S+)", line)
            cur = {"when": m.group(1), "lines": []} if m else None
            if cur:
                entries.append(cur)
        elif cur is not None and not fence:
            cur["lines"].append(line)
    mine = []
    for e in entries:
        f = [re.match(r"- file: `apex/APEX_ULTIMATE\.pine` sha256 `([0-9a-f]{64})`", x) for x in e["lines"]]
        if [m.group(1) for m in f if m] == [pine_sha]:
            mine.append(e)
    if not mine:
        return False, f"STEP_LOG.md has no S{step} gate record of {pine_sha[:12]} ({len(entries)} of other builds)"
    e = mine[-1]
    v = [m.group(1) for m in (re.match(rf"- \*\*S{step} GATE: (\w+)", x) for x in e["lines"]) if m]
    snap = [x for x in e["lines"] if x.startswith("- G6 record: snapshot ") and f"sha256 `{pine_sha}`" in x]
    if v != ["PASS"] or len(snap) != 1:
        return False, f"the S{step} gate record of {pine_sha[:12]} ({e['when']}) says {', '.join(v) or 'nothing (unfinished)'}, not PASS with its snapshot"
    return True, e["when"]


def other_run(man, plan):
    """"" when a package's MANIFEST.json was written for this plan and .pine, else what it was written for. Nothing else is read."""
    bad = [f"{w} {str(man.get(k))[:12]}, not {plan[p][:12]}" for w, k, p in (("another .pine", "pine_sha256", "pine_sha256"), ("another plan", "plan_sha256", "sha256")) if man.get(k) != plan[p]]
    return "made for " + " and ".join(bad) if bad else ""


def is_process(t):
    return bool(t.cmd) and not t.preset and not t.internal and not t.uses


def plan_sha(plan):
    return sha_bytes(json.dumps({k: v for k, v in plan.items() if k != "sha256"}, sort_keys=True).encode())


def ids_sha(tasks):
    return sha_bytes("\n".join(sorted(t.id for t in tasks)).encode())


def check_plan(R, ctx, tasks, plan):
    if plan.get("schema") != "p6-plan/1" or plan.get("sha256") != plan_sha(plan):
        raise Refused("the plan file is damaged")
    for k, v in (("pine_sha256", ctx.pine_sha), ("suite_sha256", R.sha256_file(R.SUITE_PATH)), ("tasks_sha256", ids_sha(tasks)), ("dry", ctx.dry)):
        if plan.get(k) != v:
            raise Refused(f"the plan is for another run: {k} {str(plan.get(k))[:12]}, here {str(v)[:12]}")


def select(tasks, assigned):
    """The assigned process tasks, everything they read, and the rows without a process whose sources are all here."""
    by = {t.id: t for t in tasks}
    keep, todo = set(), list(assigned)
    while todo:
        i = todo.pop()
        if i in keep:
            continue
        if i not in by:
            raise Refused(f"unknown task {i}")
        keep.add(i)
        todo += by[i].deps
    changed = True
    while changed:
        changed = False
        for t in tasks:
            if t.id not in keep and not is_process(t) and not t.final and t.deps and all(d in keep for d in t.deps if d in by):
                keep.add(t.id)
                changed = True
        for t in tasks:                                # the gzip step waits for readers that are not here: it is not needed for them
            if t.id not in keep and t.internal == "pack" and any(d in keep for d in t.spec["runs"]):
                keep.add(t.id)
                changed = True
    return [t for t in tasks if t.id in keep]


def begin(R, ctx, tasks, plan, name):
    check_plan(R, ctx, tasks, plan)
    m = next((m for m in plan["machines"] if m["name"] == name), None)
    if m is None:
        raise Refused(f"no shard {name} in this plan: {', '.join(m['name'] for m in plan['machines'])}")
    sel = select(tasks, m["tasks"])
    foreign = [t.id for t in sel if is_process(t) and t.id not in m["tasks"] and not SHARED.match(t.id)]
    if foreign:
        raise Refused(f"tasks of other shards are needed here: {foreign[:3]}")
    return sel


def _norm(ctx, p):
    with open(p, "rb") as f:
        b = f.read()
    if p.endswith((".json", ".jsonl", ".log", ".txt")):
        for a in (ctx.outd, ctx.py, ctx.node):
            b = b.replace(a.encode(), b"@")
        b = VOLATILE.sub(b"", b)
    return sha_bytes(b)


def port(ctx, R, p):
    """A path as other machines can read it."""
    a = os.path.join(R.ROOT, p)
    return "{OUTD}/" + os.path.relpath(a, ctx.outd) if a.startswith(ctx.outd + os.sep) else p


def unport(ctx, R, p):
    return R.rel(os.path.join(ctx.outd, p[7:])) if p.startswith("{OUTD}/") else p


def end(R, ctx, tasks, results, plan, name):
    by, cache, files, metas = {t.id: t for t in tasks}, {}, {}, {}
    for i, c in ctx.cache.items():
        if i not in by:
            continue
        cache[i] = dict(c, files={port(ctx, R, p): h for p, h in (c.get("files") or {}).items()})
        raw = {R.rel(x) for x in by[i].outputs} if RAW.match(i) else set()
        for p, h in (c.get("files") or {}).items():
            a = os.path.join(R.ROOT, p)
            e = files.setdefault(port(ctx, R, p), {"sha256": h, "ship": p not in raw and os.path.isfile(a)})
            if SHARED.match(i) and os.path.isfile(a) and not p.endswith(".log"):
                e["norm"] = _norm(ctx, a)
            if not e["ship"] and p.endswith(".json") and os.path.isfile(a) and not i.startswith("stress/"):
                metas[port(ctx, R, p)] = {"meta": R._head_meta(a), "full": R._tail_field(a)}
    known = {os.path.join(R.ROOT, unport(ctx, R, p)) for p in files}
    skip = tuple(os.path.join(ctx.outd, x) + os.sep for x in ("data", "logs", os.path.join("sim", "work"), os.path.join("sim", "truth"), os.path.join("repaint", "ticks")))
    for d, _, fs in os.walk(ctx.outd):                 # what a tool wrote beside its declared outputs (summaries, manifests)
        for f in fs:
            p = os.path.join(d, f)
            if p in known or p.endswith(".gz") and p[:-3] in known or p.startswith(skip) or d == ctx.outd or p.endswith((".tmp", ".part")):
                continue
            files[port(ctx, R, R.rel(p))] = {"sha256": R.sha256_file(p), "ship": True, "beside": True}
    big = [(p, os.path.getsize(os.path.join(R.ROOT, unport(ctx, R, p)))) for p, e in files.items() if e["ship"]]
    rows = {i: {k: v for k, v in r.items() if k != "outputs_sha"} for i, r in results.items()}
    bad = sorted(i for i, r in rows.items() if r["status"] in (R.ERROR,) or r["status"] == R.NOT_RUN and "guard" in str(r.get("reason")))
    out = {"schema": SCHEMA, "shard": name, "plan_sha256": plan["sha256"], "runid": ctx.runid, "dry": ctx.dry, "header": ctx.header,
           "rows": rows, "cache": cache, "files": files, "metas": metas, "unfinished": bad}
    p = os.path.join(ctx.outd, "SHARD.json")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(out, f, default=str)
    os.replace(p + ".tmp", p)
    top = ", ".join(f"{os.path.basename(p)} {n / 1e6:.1f} MB" for p, n in sorted(big, key=lambda x: -x[1])[:3])
    print(f"SHARD {name}: {len(rows)} rows, {len(bad)} unfinished{' (' + ', '.join(bad[:5]) + ')' if bad else ''}; "
          f"{len(big)} files to send, {sum(n for _, n in big) / 1e6:.1f} MB ({top})")
    return 1 if bad else 0
