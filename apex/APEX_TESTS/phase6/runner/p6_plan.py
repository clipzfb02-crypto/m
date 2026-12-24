#!/usr/bin/env python3
"""p6_plan.py: the wall-time plan of a run, from recorded timings only (timings.json).

A task's estimate is (low, high, kind, source):
  recorded  the same task was timed before
  scaled    bars x a recorded ms-per-bar rate of the same tool
  None      no record: the plan prints "unknown" and never counts it as zero without saying so
The schedule simulation starts tasks by the rules of the real scheduler (dependencies, --jobs, declared RAM, one heavy
task at a time, longest first), with an unknown task as 0 s: its wall time is a floor for the known work only.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TIMINGS = os.path.join(HERE, "timings.json")
STAGE_NAMES = {0: "header", 1: "VP-0 pre-flight", 2: "static gates", 3: "repaint (VP-R1, R2, R4)", 4: "stress suite, both SUTs",
               5: "start-point parity (P6-S1) and SUT-R record dumps", 6: "assertions, parity, simulation, statistics, outputs"}


def load(path=TIMINGS):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def estimate(t, tm):
    if t.preset or t.internal or t.uses or not t.cmd:
        return (0.0, 0.0, "none", "no process of its own")
    for r in tm.get("fixed") or []:
        if re.search(r["id"], t.id):
            return (float(r["seconds"][0]), float(r["seconds"][1]), "recorded", r["source"])
    c = t.cost or {}
    rate = (tm.get("rates") or {}).get(c.get("rate"))
    if rate and c.get("bars"):
        lo, hi = rate["ms_per_bar"]
        n = float(c["bars"]) / (t.cpus if rate.get("per_core") else 1)
        return (n * lo / 1000.0, n * hi / 1000.0, "scaled", c["rate"])
    return None


def simulate(tasks, est, jobs, limit_gb, heavy_gb, which):
    """Wall seconds of the known work under the scheduler's admission rules (which = 0 low, 1 high)."""
    dur = {t.id: (est[t.id][which] if est.get(t.id) else 0.0) for t in tasks}
    ids = set(dur)
    pend, run, done, now = list(tasks), [], set(), 0.0
    first, last = {}, {}
    while pend or run:
        ready = sorted((t for t in pend if all(d in done or d not in ids for d in t.deps)),
                       key=lambda t: (t.background, -dur[t.id]))
        for t in ready:
            cpu = sum(x.cpus for _, x in run)
            ram = sum(x.ram_gb for _, x in run)
            if t.background and run and any(not x.background and x.ram_gb >= 1.0 and not x.preset and x.cmd for x in pend):
                continue
            if run and (cpu + t.cpus > jobs or ram + t.ram_gb > limit_gb
                        or (t.ram_gb >= heavy_gb and any(x.ram_gb >= heavy_gb for _, x in run))):
                continue
            pend.remove(t)
            run.append((now + dur[t.id], t))
            first.setdefault(t.stage, now)
        if not run:
            break
        run.sort(key=lambda x: x[0])
        now, t = run.pop(0)
        done.add(t.id)
        last[t.stage] = now
    return now, {s: (first.get(s, 0.0), last.get(s, 0.0)) for s in set(first) | set(last)}


def hm(s):
    if s < 90:
        return f"{s:.0f} s"
    if s < 5400:
        return f"{s / 60:.0f} min"
    return f"{s / 3600:.1f} h"


def plan(tasks, jobs, limit_gb, heavy_gb, tm=None):
    tm = tm or load()
    est = {t.id: estimate(t, tm) for t in tasks}
    procs = [t for t in tasks if not t.preset and not t.internal and not t.uses and t.cmd]
    rows = []
    for s in sorted({t.stage for t in tasks if isinstance(t.stage, int)}):
        g = [t for t in procs if t.stage == s]
        kn = [t for t in g if est[t.id]]
        un = [t.id for t in g if not est[t.id]]
        rows.append({"stage": s, "name": STAGE_NAMES.get(s, ""), "processes": len(g), "known": len(kn), "unknown": un,
                     "core_s": [sum(est[t.id][k] for t in kn) for k in (0, 1)],
                     "heavy": sum(t.ram_gb >= heavy_gb for t in g),
                     "heavy_s": [sum(est[t.id][k] for t in kn if t.ram_gb >= heavy_gb) for k in (0, 1)],
                     "max_ram_gb": max([t.ram_gb for t in g] or [0.0])})
    fore = [t for t in tasks if not t.background]
    bg = [t for t in procs if t.background]
    wall = [simulate(tasks, est, jobs, limit_gb, heavy_gb, k) for k in (0, 1)]
    wall_fg = [simulate(fore, est, jobs, limit_gb, heavy_gb, k)[0] for k in (0, 1)]
    return {"rows": rows, "wall_s": [wall[0][0], wall[1][0]], "wall_foreground_s": wall_fg,
            "stage_span_s": {s: [wall[0][1].get(s), wall[1][1].get(s)] for s in wall[1][1]},
            "background": [t.id for t in bg], "jobs": jobs, "limit_gb": round(limit_gb, 1), "heavy_gb": heavy_gb,
            "tasks": [{"id": t.id, "stage": t.stage, "ram_gb": round(t.ram_gb, 1), "cpus": t.cpus,
                       "seconds": [round(x, 1) for x in est[t.id][:2]] if est[t.id] else "unknown",
                       "basis": est[t.id][2] if est[t.id] else "unknown", "source": est[t.id][3] if est[t.id] else None} for t in procs],
            "rates": tm["rates"]}


def rng(p):
    a, b = hm(p[0]), hm(p[1])
    return a if a == b else f"{a} to {b}"


def text(p):
    L = [f"Plan: --jobs {p['jobs']}, admission limit {p['limit_gb']} GB, one task of {p['heavy_gb']:g} GB or more at a time.",
         "Times come from recorded timings only (timings.json). A process with no record is counted under 'unknown' and adds nothing to the sums.", "",
         "| Stage | Work | Processes | Known work (sum over processes) | Heavy runs (one at a time) | Largest declared RAM | Unknown |",
         "|---|---|---|---|---|---|---|"]
    for r in p["rows"]:
        kn = rng(r["core_s"]) if r["known"] else ("none" if not r["processes"] else "unknown")
        hv = f"{r['heavy']}: {rng(r['heavy_s'])}" if r["heavy"] else "0"
        L.append(f"| {r['stage']} | {r['name']} | {r['processes']} | {kn} | {hv} | {r['max_ram_gb']:.1f} GB | "
                 f"{len(r['unknown'])} of {r['processes']} |")
    L += ["", f"Simulated wall time, known work only: {rng(p['wall_s'])}. The unknown processes come on top."]
    if p["background"]:
        L.append(f"Without the background tasks ({', '.join(p['background'])}): {rng(p['wall_foreground_s'])}.")
    unk = [x for r in p["rows"] for x in r["unknown"]]
    if unk:
        grp = {}
        for x in unk:
            k = "/".join(x.split("/")[:3]) if x.startswith("stress/") else "/".join(x.split("/")[:2])
            grp[k] = grp.get(k, 0) + 1
        L += ["", "No recorded time (unknown): " + ", ".join(k + (f" x{n}" if n > 1 else "") for k, n in sorted(grp.items())) + "."]
    return "\n".join(L)
