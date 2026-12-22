#!/usr/bin/env python3
"""plan.py: split a Phase 6 run over N machines (VALIDATION_PLAN DEV-84). It starts no test.

  plan.py --pine apex/APEX_ULTIMATE.pine --machines 20 --out PLAN.json [--dry-run] [--only a,b]
The same checkout and N give the same plan, byte for byte: each machine makes it again and compares its sha256.
Tasks that read each other's raw records stay together. Times are the recorded ones of runner/timings.json; a task without a
recorded time counts as --unknown-s and is listed.
"""
import argparse
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "runner"), HERE]
import p6_run as R  # noqa: E402
import p6_plan as PL  # noqa: E402
import shardlib as SH  # noqa: E402

RAM_GB, CORES = 14.2, 4                       # one helper machine: 15.7 GB less the runner's reserve


def components(tasks):
    by = {t.id: t for t in tasks}
    up = {t.id: t.id for t in tasks}

    def find(x):
        while up[x] != x:
            up[x] = up[up[x]]
            x = up[x]
        return x
    for t in tasks:
        if not SH.is_process(t) or SH.JOINT.match(t.id) or SH.SHARED.match(t.id):
            continue
        todo, seen = list(t.deps), set()
        while todo:                            # through rows without a process, up to a process or a shared task
            d = todo.pop()
            if d in seen or d not in by or SH.SHARED.match(d):
                continue
            seen.add(d)
            if SH.JOINT.match(d):
                raise SystemExit(f"{t.id} reads the joint task {d}")
            if SH.is_process(by[d]):
                up[find(t.id)] = find(d)
            else:
                todo += by[d].deps
    out = {}
    for t in tasks:
        if SH.is_process(t) and not SH.JOINT.match(t.id) and not SH.SHARED.match(t.id):
            out.setdefault(find(t.id), []).append(t)
    return [out[k] for k in sorted(out)]


def level(M, comps, shared_of, wall, size, left):
    """The first packing uses a load formula; this moves or swaps groups off the slowest machine as long as the slowest
    simulated schedule gets shorter. Deterministic; a group is never split."""
    memo = {}

    def w(j, ks):
        ids = sorted({t.id for k in ks for t in comps[k]} | (left if j == 0 else set()))
        key = (j == 0, tuple(ids))
        if key not in memo:
            memo[key] = wall(ids) if ids else 0.0
        return memo[key]
    C = [sorted(m.get("comps", [])) for m in M]
    W = [w(j, c) for j, c in enumerate(C)]
    for _ in range(200):
        a = max(range(len(C)), key=lambda j: (W[j], -j))
        best, cand = None, []
        for b in sorted((j for j in range(len(C)) if j != a), key=lambda j: (W[j], j))[:6]:      # the six shortest take work
            for k in C[a]:
                for q in [None] + C[b]:
                    ca = sorted([x for x in C[a] if x != k] + ([] if q is None else [q]))
                    cb = sorted([x for x in C[b] if x != q] + [k])
                    cand.append((max(sum(size[i] for i in ca), sum(size[i] for i in cb)), b, ca, cb))
        for _, b, ca, cb in sorted(cand)[:60]:                  # the 60 most even splits by size are simulated
            x = max(w(a, ca), w(b, cb))
            if x < W[a] - 30 and (best is None or x < best[0]):
                best = (x, b, ca, cb)
        if best is None:
            break
        _, b, C[a], C[b] = best
        W[a], W[b] = w(a, C[a]), w(b, C[b])
    for j, m in enumerate(M):
        m["tasks"] = [t for k in C[j] for t in comps[k]]
        m["shared"] = set().union(left if j == 0 else set(), *(shared_of[k] for k in C[j]))


def build(ctx, tasks, n, unknown_s, tm=None):
    tm = tm or PL.load()
    est = {}
    for t in tasks:
        e = PL.estimate(t, tm)
        est[t.id] = e if e else (unknown_s, unknown_s, "unknown", None)
    hi = lambda t: est[t.id][1] if not (ctx.dry and t.dry_mode == "print") else 0.0      # noqa: E731
    by = {t.id: t for t in tasks}
    comps, shared_of = components(tasks), {}
    for k, c in enumerate(comps):
        shared_of[k] = {t.id for t in SH.select(tasks, [x.id for x in c]) if SH.is_process(t) and SH.SHARED.match(t.id)}
    left = [t.id for t in tasks if SH.is_process(t) and SH.SHARED.match(t.id) and not any(t.id in s for s in shared_of.values())]
    M = [{"tasks": [], "shared": set()} for _ in range(n)]
    M[0]["shared"] |= set(left)

    def load(m, c=(), sh=()):
        ts = m["tasks"] + list(c) + [by[i] for i in sorted(m["shared"] | set(sh))]
        heavy = sum(hi(t) for t in ts if t.ram_gb >= R.G.HEAVY_GB)
        return max(heavy, sum(hi(t) * t.cpus for t in ts) / CORES)
    weigh = lambda k: (-max(sum(hi(t) for t in comps[k] if t.ram_gb >= R.G.HEAVY_GB) * 2, sum(hi(t) * t.cpus for t in comps[k])), comps[k][0].id)      # noqa: E731
    for k in sorted(range(len(comps)), key=weigh):
        i = min(range(n), key=lambda j: (load(M[j], comps[k], shared_of[k]), load(M[j]), j))
        M[i]["tasks"] += comps[k]
        M[i]["shared"] |= shared_of[k]
        M[i].setdefault("comps", []).append(k)
    if not ctx.dry:
        level(M, comps, shared_of, lambda ids: PL.simulate(SH.select(tasks, ids), est, CORES, RAM_GB, R.G.HEAVY_GB, 1)[0],
              [load({"tasks": comps[k], "shared": shared_of[k]}) for k in range(len(comps))], set(left))
    machines = []
    for j, m in enumerate(M):
        ids = sorted({t.id for t in m["tasks"]} | (set(left) if j == 0 else set()))
        sel = SH.select(tasks, ids)
        wall = [PL.simulate(sel, est, CORES, RAM_GB, R.G.HEAVY_GB, x)[0] for x in (0, 1)] if not ctx.dry else [0, 0]
        machines.append({"name": str(j), "tasks": ids, "processes": sum(map(SH.is_process, sel)), "wall_s": [round(x) for x in wall],
                         "heavy_s": round(sum(hi(t) for t in sel if t.ram_gb >= R.G.HEAVY_GB)), "unknown": sum(1 for t in sel if SH.is_process(t) and est[t.id][2] == "unknown")})
    joint = [t.id for t in tasks if SH.is_process(t) and SH.JOINT.match(t.id)]
    pack = max(comps, key=lambda c: PL.simulate(SH.select(tasks, [t.id for t in c]), est, CORES, RAM_GB, R.G.HEAVY_GB, 1)[0]) if not ctx.dry else comps[0]
    vp = R.sha256_file(os.path.join(R.ROOT, ctx.suite["vp"]["path"]))
    plan = {"schema": "p6-plan/1", "runid": "", "dry": ctx.dry, "machines_n": n, "pine_sha256": ctx.pine_sha, "suite_sha256": R.sha256_file(R.SUITE_PATH), "vp_file_sha256": vp,
            "tasks_sha256": SH.ids_sha(tasks), "machines": machines, "joint": joint,
            "joint_s": round(sum(est[i][1] for i in joint)),
            "longest_group": {"first_task": pack[0].id, "wall_s": round(PL.simulate(SH.select(tasks, [t.id for t in pack]), est, CORES, RAM_GB, R.G.HEAVY_GB, 1)[0]) if not ctx.dry else 0}}
    plan["runid"] = f"shards-{ctx.pine_sha[:12]}-{SH.plan_sha(plan)[:8]}-{'dry' if ctx.dry else 'full'}"
    plan["sha256"] = SH.plan_sha(plan)
    return plan


def context(pine, dry, only=None, scratch=None):
    a = argparse.Namespace(pine=pine, out=scratch, dry_run=dry, only=only, jobs=CORES, resume=False, runid=None, list=True, plan=False, scratch=scratch, mem_limit_gb=RAM_GB, mem_wait_min=1)
    ctx = R.Ctx(a, R.load_json(R.SUITE_PATH))
    return ctx, R.build_tasks(ctx)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pine", required=True)
    ap.add_argument("--machines", type=int, default=20)
    ap.add_argument("--out", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--unknown-s", type=float, default=60.0)
    a = ap.parse_args()
    if not a.dry_run:                                      # DEV-96: no launch, and no shard, while the data-use audit is not clean
        rc, last = R.data_audit()
        if rc:
            print(f"refused: data_touch_audit.py check exits {rc}: {last}", file=sys.stderr)
            return 1
    with tempfile.TemporaryDirectory(prefix="p6plan_") as tmp:
        ctx, tasks = context(a.pine, a.dry_run, None, tmp)
        plan = build(ctx, tasks, a.machines, a.unknown_s)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=1)
    print(f"plan {plan['sha256']}  runid {plan['runid']}")
    for m in plan["machines"]:
        print(f"  shard {m['name']:>2}: {m['processes']:3d} processes, {PL.rng(m['wall_s'])} expected, {m['heavy_s'] / 60:.0f} min of it heavy, {m['unknown']} without a recorded time")
    print(f"  merge: {len(plan['joint'])} joint tasks, about {PL.hm(plan['joint_s'])}")
    print(f"  slowest machine {PL.hm(max(m['wall_s'][1] for m in plan['machines']))}; floor: the largest group that cannot be split ({plan['longest_group']['first_task']} ...) {PL.hm(plan['longest_group']['wall_s'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
