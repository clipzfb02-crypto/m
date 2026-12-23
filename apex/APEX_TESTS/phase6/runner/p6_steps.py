#!/usr/bin/env python3
"""p6_steps.py: small steps the Phase 6 runner starts as tasks of their own. Each prints what it did and fails closed.

    python -I p6_steps.py cuts --ref REF.csv.gz --data DATA.csv.gz --span 500 --out CUTS.txt --json CUTS.json
        VALIDATION_PLAN DEV-2: phase5/probes/s4_cuts.py --pick chooses the 6 prefix cuts, then the same tool verifies
        them (strictly inside a bucket of 240, D and W, with a leak visible). CUTS.txt holds the comma list, or is not
        written. rc 0 = at least --min-cuts (2) cuts and every cut verified; 1 = not; 2 = input error.
    python -I p6_steps.py hook --base APEX.pine --out HOOKED.pine --json HOOKED.json
        R-151: phase5/t5/t5_hooks.py writes the scratch copy the S20 probe needs. The step then proves that the copy is
        the base plus the hook lines only, and records both SHA-256 values. rc 0 / 1 (not insert-only) / 2 (refused).
    python -I p6_steps.py sim-verdict --dir SIM_OUT --H 60 --out FAMILY.json
        P6-P1 from the simulator's finished streams (sim/p6p1_sim.py p1_verdict). rc 0 PASS, 1 FAIL, 3 NOT RUN.
    python -I p6_steps.py apex-part --tool check_apex.py --tag T --variant V --ids S01,... --results DIR --manifest M --out PART.json
        check_apex.py on one result folder, one scenario per process: it keeps every file it has read in memory, and a
        full suite does not fit. The tick-size trio S33-S35 runs together (X-SCALE compares the three).
    python -I p6_steps.py apex-merge --tool check_apex.py --results DIR --part PART.json ... --out ALL.json
        the parts in check_apex.py's own output form; the 60 red-team rows come from its own redteam_rows().
        X-LEARN compares the default run with the V-LEARN run, so it is NOT APPLICABLE on the other variants.
    python -I p6_steps.py parity-merge --tool parity.py --manifest M --part PART.json ... [--not-run TAG=WHY] --out ALL.json
        parity.py's per-tag stress reports rolled up by the rule of its own stress mode over all tags together.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P6 = os.path.dirname(HERE)
P5 = os.path.join(os.path.dirname(P6), "phase5")
HOOK_TAG = "test-time patch t5_hooks.py; R-151"
# DEV-78: the contract's confirmed_plot. One plot line at the end of the test-time copy, never in the shipped file.
CONFIRMED_LINE = ('plot(barstate.isconfirmed ? 1 : 0, "_p confirmed", display = display.data_window)'
                  '  // test-time patch p6_steps.py hook; DEV-78')


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def cmd_cuts(argv):
    ap = argparse.ArgumentParser(prog="p6_steps.py cuts")
    for k in ("--ref", "--data", "--out", "--json"):
        ap.add_argument(k, required=True)
    ap.add_argument("--span", type=int, default=500)
    ap.add_argument("--min-cuts", type=int, default=2)
    ap.add_argument("--tool", default=os.path.join(P5, "probes", "s4_cuts.py"))
    a = ap.parse_args(argv)
    for p in (a.out, a.json):
        if os.path.exists(p):
            os.remove(p)

    def tool(*x):
        r = subprocess.run([sys.executable, "-I", a.tool, a.ref, a.data] + list(x), capture_output=True, text=True)
        print(r.stdout, end="")
        if r.stderr:
            print(r.stderr.strip()[-600:])
        return r.returncode, r.stdout
    rc, out = tool("--pick", str(a.span))
    m = re.search(r"^CUTS ([0-9,]+)\s*$", out, re.M)
    if rc != 0 or not m:
        print(f"cuts: s4_cuts.py --pick {a.span} chose no cut set (rc {rc})")
        return 2 if rc == 2 else 1
    cuts = m.group(1)
    vrc, vout = tool(cuts)
    rows = {}
    for ln in vout.splitlines():
        c = re.match(r"\s*cut\s+(\d+) .*?: (ok|FAIL)\s", ln)
        if c:
            rows[int(c.group(1))] = {tf: {"inside": i == "True", "leak_visible": v == "True"} for tf, i, v in
                                     re.findall(r"(240|D|W) inside (True|False), leak visible (True|False)", ln)}
    want = [int(x) for x in cuts.split(",")]
    good = [n for n in want if set(rows.get(n) or {}) == {"240", "D", "W"} and all(x["inside"] and x["leak_visible"] for x in rows[n].values())]
    ok = vrc == 0 and good == want and len(want) >= a.min_cuts
    _write(a.json, json.dumps({"cuts": want, "verified": good, "ok": ok, "span": a.span, "per_cut": rows,
                               "htf": ["240", "D", "W"], "tool_sha256": _sha(open(a.tool, "rb").read())}, indent=1))
    if ok:
        _write(a.out, cuts + "\n")
    print(f"cuts: {len(good)} of {len(want)} verified strictly inside 240, D and W with the leak visible: {'OK' if ok else 'NOT OK'}")
    return 0 if ok else 1


def cmd_hook(argv):
    ap = argparse.ArgumentParser(prog="p6_steps.py hook")
    for k in ("--base", "--out", "--json"):
        ap.add_argument(k, required=True)
    ap.add_argument("--tool", default=os.path.join(P5, "t5", "t5_hooks.py"))
    a = ap.parse_args(argv)
    for p in (a.out, a.json):
        if os.path.exists(p):
            os.remove(p)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    r = subprocess.run([sys.executable, "-I", a.tool, "--base", a.base, "--out", a.out], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    if r.returncode != 0 or not os.path.isfile(a.out):
        return 2
    t5 = open(a.out, encoding="utf-8").read()
    if '"_p confirmed"' in t5:
        os.remove(a.out)
        print("hook: the base already has a plot named _p confirmed: refused")
        return 1
    tail = ("" if t5.endswith("\n") else "\n") + CONFIRMED_LINE + "\n"
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write(t5 + tail)
    base, hooked = open(a.base, "rb").read(), open(a.out, "rb").read()
    bl, hl = base.decode("utf-8").split("\n"), hooked.decode("utf-8").split("\n")
    # every base line is still there in its order, and every other line is new text (nothing removed, nothing changed)
    i, added = 0, []
    for ln in hl:
        if i < len(bl) and ln == bl[i]:
            i += 1
        else:
            added.append(ln)
    # and taking the tool's own insertions out again gives the base back, byte for byte
    sys.path.insert(0, os.path.dirname(os.path.abspath(a.tool)))
    spec = importlib.util.spec_from_file_location("t5_hooks_tool", a.tool)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    back = hooked.decode("utf-8")
    back = back[:-len(tail)] if back.endswith(tail) else ""
    for _, _, ins, _ in reversed(mod.EDITS):
        if back.count(ins) != 1:
            back = ""
            break
        back = back.replace(ins, "")
    tagged = sum(HOOK_TAG in x for x in added)
    ok = i == len(bl) and tagged > 0 and back.encode("utf-8") == base
    rep = {"ok": ok, "base": a.base, "base_sha256": _sha(base), "hooked_sha256": _sha(hooked), "lines_added": len(added),
           "tagged_lines": tagged, "confirmed_plot": "_p confirmed", "base_lines_matched": f"{i}/{len(bl)}", "undo_gives_base": back.encode("utf-8") == base,
           "added": added, "t5_hooks_sha256": _sha(open(a.tool, "rb").read())}
    _write(a.json, json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "added"}))
    if not ok:
        os.remove(a.out)
        print("hook: the copy is not the base plus the hook lines only: refused")
        return 1
    return 0


def cmd_blind(argv):
    """DEV-66, DEV-85: the blind controls. Each patch script is checked against SHA256SUMS and applied to the build under
    test; the hook step then adds the test-time plots to the copy. This step runs no evaluator."""
    ap = argparse.ArgumentParser(prog="p6_steps.py blind")
    for k in ("--base", "--dir", "--out", "--json"):
        ap.add_argument(k, required=True)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    out, base = {}, _sha(open(a.base, "rb").read())
    for ln in open(os.path.join(a.dir, "SHA256SUMS"), encoding="utf-8"):
        want, name = ln.split()
        name = name.lstrip("*")
        src = os.path.join(a.dir, name)
        if not name.startswith("bc") or not name.endswith(".py"):
            continue
        if _sha(open(src, "rb").read()) != want:
            print(f"blind: {name} is not the file of SHA256SUMS: refused")
            return 1
        n = name[:-3]
        raw, hooked, js = (os.path.join(a.out, n + x) for x in (".raw.pine", ".pine", ".hook.json"))
        r = subprocess.run([sys.executable, "-I", src, "--pine", a.base, "--out", raw], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.isfile(raw):
            print(f"blind: {name} rc {r.returncode}: {(r.stdout + r.stderr).strip()[-300:]}")
            return 1
        c = _sha(open(raw, "rb").read())
        if c == base or cmd_hook(["--base", raw, "--out", hooked, "--json", js]):
            print(f"blind: {name}: the copy is unchanged or takes no hooks")
            return 1
        out[n] = {"script_sha256": want, "control_sha256": c, "hooked_sha256": _sha(open(hooked, "rb").read())}
    if len(out) < 3:
        print(f"blind: {len(out)} controls, DEV-66 needs three")
        return 1
    _write(a.json, json.dumps({"base_sha256": base, "controls": out}, indent=1))
    print(json.dumps(out))
    return 0


def cmd_sim_verdict(argv):
    ap = argparse.ArgumentParser(prog="p6_steps.py sim-verdict")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--H", type=int, default=60)
    ap.add_argument("--min-streams", type=int, default=400)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.path[:0] = [os.path.join(P6, "sim"), os.path.join(P6, "ref")]
    import p6p1_sim as S  # noqa: E402
    meta = json.load(open(os.path.join(a.dir, "meta.json"), encoding="utf-8"))
    rows = S.load_results(os.path.join(a.dir, "streams.jsonl"))
    tab = S.summarize(rows)
    cids = sorted({d["cid"] for d in rows})
    st, why, v = "NOT RUN", "", None
    if meta.get("label") != "DECISIVE":
        why = f"the simulator labels this run {meta.get('label')!r}, not DECISIVE"
    elif meta.get("cmd") != "run" or int(meta.get("H", -1)) != a.H or len(cids) != 1:
        why = f"unexpected run: cmd {meta.get('cmd')}, H {meta.get('H')}, configurations {cids}"
    else:
        v = S.p1_verdict(tab, cids[0])
        want = len(S.parse_seeds(meta["seeds"]))
        short = [k for k, x in tab.items() if x["decisive"] and x["streams"] < max(a.min_streams, want)]
        if not v["complete"] or short:
            why = f"decisive patterns {v['decisive_patterns']}; {len(short)} with fewer than {max(a.min_streams, want)} streams"
        else:
            st = "PASS" if v["pass_FLR"] else "FAIL"
            why = f"worst decisive pattern {v['worst']}"
    rep = {"families": {"P6-P1": {"status": st, "reason": why}}, "verdict": v, "label": meta.get("label"),
           "p1b": [S.p1b_verdict(rows, c) for c in cids], "table": tab,
           "note": "P6-P1b (the ECE veto) is an adoption decision, not a pass rule. A FAIL starts falsifier W4 (sim README)."}
    _write(a.out, json.dumps(rep, indent=1, default=str))
    print(f"P6-P1 {st}: {why}")
    return {"PASS": 0, "FAIL": 1}.get(st, 3)


def _module(path):
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3] + "_tool", path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


def _json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def cmd_apex_part(argv):
    ap = argparse.ArgumentParser(prog="p6_steps.py apex-part")
    for k in ("--tool", "--tag", "--variant", "--ids", "--results", "--manifest", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--pair-tag")
    ap.add_argument("--learn-tag")
    a = ap.parse_args(argv)
    ids = a.ids.split(",")
    trio = [i for i in ids if i.split("_")[0] in ("S33", "S34", "S35")]
    groups = ([trio] if trio else []) + [[i] for i in ids if i not in trio]
    out = {"tag": a.tag, "variant": a.variant, "verdicts": {}, "runlevel": {}, "absent": []}
    tmp = a.out + ".tmp.json"
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    for g in groups:
        if os.path.exists(tmp):
            os.remove(tmp)
        cmd = [sys.executable, "-I", a.tool, "--tag", a.tag, "--variant", a.variant, "--results", a.results, "--manifest", a.manifest,
               "--only", ",".join(g), "--brief", "--json", tmp]
        cmd += (["--pair-tag", a.pair_tag] if a.pair_tag else []) + (["--learn-tag", a.learn_tag] if a.learn_tag else [])
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode not in (0, 1) or not os.path.isfile(tmp):
            print(f"{','.join(g)}: check_apex rc {r.returncode}\n{r.stdout[-800:]}{r.stderr[-1500:]}")
            return 2
        d = _json(tmp)
        v = (d.get("verdicts") or {}).get(a.tag) or {}
        out["verdicts"].update(v)
        out["absent"] += [i for i in g if i not in v]
        if g is trio:
            out["runlevel"] = (d.get("runlevel") or {}).get(a.tag) or {}
        print(f"{','.join(g)}: {len(v)} of {len(g)} checked, rc {r.returncode}")
    if os.path.exists(tmp):
        os.remove(tmp)
    out["tool_sha256"] = _sha(open(a.tool, "rb").read())
    _write(a.out, json.dumps(out, indent=1))
    return 0


def cmd_apex_merge(argv):
    ap = argparse.ArgumentParser(prog="p6_steps.py apex-merge")
    for k in ("--tool", "--results", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--part", action="append", default=[])
    a = ap.parse_args(argv)
    M = _module(a.tool)
    tags, verdicts, runlevel, summaries, absent = {}, {}, {}, {}, []
    for p in a.part:
        if not os.path.isfile(p):
            absent.append(f"part {os.path.basename(p)[:-5]}")      # no verdict at all: every family reads NOT RUN
            continue
        d = _json(p)
        if d["variant"] not in ("default", "V-LEARN"):
            for v in d["verdicts"].values():
                if (v.get("X-LEARN") or {}).get("status") == M.NOTRUN:
                    v["X-LEARN"] = M.verdict(M.NA, "X-LEARN compares the default run with the V-LEARN run")
                    v["VP-C5"] = M.combine({k: {"status": v[k]["status"], **({"reason": v[k]["reason"]} if v[k].get("reason") else {})}
                                            for k in M.VPC5}, note="X-PERM struck (DEV-56); X-LEARN on the default run")
        tags[d["variant"]] = d["tag"]
        verdicts[d["tag"]], runlevel[d["tag"]] = d["verdicts"], d["runlevel"]
        absent += [f"{d['tag']}/{i}" for i in d["absent"]]
        s = os.path.join(a.results, d["tag"], "summary.json")
        if os.path.isfile(s):
            summaries[d["tag"]] = _json(s)
    rows = M.redteam_rows(M.load_json(M.REDTEAM_MAP), tags, verdicts, summaries, runlevel)
    _write(a.out, json.dumps({"tags": tags, "verdicts": verdicts, "runlevel": runlevel, "redteam": rows, "absent": absent}, indent=1, default=str))
    st = [x["status"] for t in verdicts.values() for v in t.values() for x in v.values()] + [x["status"] for t in runlevel.values() for x in t.values()]
    print(f"{len(verdicts)} result folders, {sum(map(len, verdicts.values()))} scenarios, {len(absent)} without a verdict; "
          + ", ".join(f"{k} {st.count(k)}" for k in sorted(set(st))))
    return 1 if M.FAIL in st else 0


def _tallies(M, runs):
    """R-157: rows per verdict over all runs, for the reason text of X-PAR and VP-R7."""
    def add(ts):
        c = {}
        for t in ts:
            for k, n in (t or {}).items():
                c[k] = c.get(k, 0) + n
        return M.tally_text({**M.tally([]), **c})
    r15 = M.r15_text(runs)                                 # DEV-95: beside the family, by series; no "; ", which separates reasons
    return {"X-PAR": add(r.get("tally") for r in runs) + (", " + r15 if r15 else ""), "VP-R7": add((r.get("vp_r7") or {}).get("tally") for r in runs)}


def cmd_parity_merge(argv):
    ap = argparse.ArgumentParser(prog="p6_steps.py parity-merge")
    for k in ("--tool", "--manifest", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--part", action="append", default=[])
    ap.add_argument("--not-run", action="append", default=[], dest="not_run")
    a = ap.parse_args(argv)
    M = _module(a.tool)
    runs, same, notes, lost = [], {}, [], [x.partition("=") for x in a.not_run]
    for p in a.part:
        if not os.path.isfile(p):
            lost.append((os.path.basename(p), "=", "no report"))
            continue
        d = _json(p)
        runs += d["runs"]
        same.update(d["verdicts_identical"])
        notes += [n for n in d.get("notes") or [] if "coverage" not in n and n not in notes]
    # the rule of parity.py cmd_stress, on the union of the tags
    xs = [r["x_par"] for r in runs]
    bar = M.verdict_of(xs) if xs else M.NOT_RUN
    got = {r["run"].rsplit("/", 1)[-1].strip() for r in runs if r.get("run")}
    missing = sorted({s["id"] for s in _json(a.manifest)["scenarios"]} - got)
    vpc4 = M.FAIL if same and not all(same.values()) else (M.INCOMPLETE if bar in (M.PASS, M.P14) and (len(same) < len(runs) or missing) else bar)
    r7 = [r["vp_r7"].get("verdict", M.NOT_RUN) for r in runs if r.get("vp_r7")]
    fam = {"X-PAR": bar, "VP-C4": vpc4, "VP-R7": M.verdict_of(r7) if r7 else M.NOT_RUN, "VP-C3": M.NOT_RUN}
    if lost:                                                       # a tag without a comparison is never part of a PASS
        fam = {k: (M.INCOMPLETE if v in (M.PASS, M.P14) else v) for k, v in fam.items()}
        notes += [f"{t}: not compared ({why})" for t, _, why in lost]
    idle = {"X-PAR": M.unexercised(runs), "VP-R7": M.unexercised(runs, "vp_r7")}      # DEV-92: judged by parity-datasets, over all pairs
    notes += [f"{f}, stress pairs alone: {M.idle_text(i)}" for f, i in idle.items() if i]
    if missing:
        notes.append(f"{len(missing)} manifest scenario(s) not compared: {', '.join(missing[:8])}{' ...' if len(missing) > 8 else ''}")
    _write(a.out, json.dumps({"schema": getattr(M, "SCHEMA", None), "families": fam, "tallies": _tallies(M, runs), "explained_md": M.explained_md(M.explained(runs), full=False), "verdicts_identical": same, "notes": notes, "runs": runs}, indent=1))
    print(json.dumps({"families": fam, "runs": len(runs), "notes": notes[:6]}, ensure_ascii=False))
    return M.exit_code(fam)


def cmd_parity_data(argv):
    """DEV-87: SUT-R in process on one dataset window, compared by parity.py with the SUT-P run of the same window."""
    ap = argparse.ArgumentParser(prog="p6_steps.py parity-data")
    for k in ("--tool", "--data", "--dataset", "--tf", "--symbol", "--p", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--p2", default=None, help="the same run with parity/p2_probe.pine (DEV-89)")
    ap.add_argument("--csv", default=None, help="a file outside the data lab: the synthetic series of parity/exercise_pair.py (DEV-92)")
    ap.add_argument("--last", type=int, default=None)
    ap.add_argument("--lower", action="append", default=[], help="TF=data-lab name")
    a = ap.parse_args(argv)
    M = _module(a.tool)
    if a.csv:                                                      # the loader reads NAME.csv.gz of one folder
        if os.path.basename(a.csv) != a.data + ".csv.gz":
            raise SystemExit("--csv must be named after --data")
        os.environ["APEX_DATA"] = os.path.dirname(os.path.abspath(a.csv))
    sys.path[:0] = [os.path.join(os.path.dirname(HERE), x) for x in ("ref", "ref/tests")]
    import run_plain  # noqa: E402  (the loader of every other SUT-R data run)
    rows = run_plain.load(a.data, last=a.last).to_dict("records")
    sc = {"symbol": a.symbol, "tf": a.tf}
    if a.lower:
        sc["lower"] = [dict(zip(("tf", "data"), x.split("=", 1))) for x in a.lower]
    tmp = [a.out + ".candles", a.out + ".scenario"]
    for q, d in zip(tmp, (rows, sc)):
        _write(q, json.dumps(d))
    try:
        return M.main(["compare", "--p", a.p, "--candles", tmp[0], "--scenario", tmp[1], "--dataset", a.dataset, "--label", a.dataset, "--warmup", "513", "--out", a.out] + (["--p2", a.p2] if a.p2 else []))
    finally:
        for q in tmp:
            os.remove(q)


def cmd_parity_datasets(argv):
    """DEV-87: VP-C3 by parity.py's own rule over the dataset reports; VP-R7 over these and the stress reports: any FAIL
    fails, and each --r7 dataset must PASS with its 275 D checks. X-PAR: a difference on a dataset fails it; its pass is
    never read from here, because dataset runs export no drawings."""
    ap = argparse.ArgumentParser(prog="p6_steps.py parity-datasets")
    for k in ("--tool", "--stress", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--report", action="append", default=[])
    ap.add_argument("--r7", action="append", default=[])
    ap.add_argument("--extra", action="append", default=[], help="a further pair's report: judged like a stress pair (DEV-92)")
    ap.add_argument("--controls", help="counter_controls.py's report (DEV-93)")
    ap.add_argument("--script", help="the script under test, for the report's sha256")
    a = ap.parse_args(argv)
    M = _module(a.tool)
    lost = [os.path.basename(p) for p in a.report + a.extra + [a.stress] if not os.path.isfile(p)]
    reps = [r for p in a.report if os.path.isfile(p) for r in _json(p)["runs"]]
    stress = _json(a.stress)["runs"] if os.path.isfile(a.stress) else []
    extra = [r for p in a.extra if os.path.isfile(p) for r in _json(p)["runs"]]
    stress = stress + extra
    v3 = M.vpc3(reps, stress)
    idle = {"X-PAR": M.unexercised(reps + stress), "VP-R7": M.unexercised(reps + stress, "vp_r7"), "VP-C3": v3["not_exercised"]}      # DEV-92
    proven = M.counters_proven(_json(a.controls), _sha(open(a.script, "rb").read())) if a.controls and a.script and os.path.isfile(a.controls) else {}      # DEV-93
    by_control = {i: proven[i] for i in idle["X-PAR"] if i in proven}
    idle["X-PAR"] = [i for i in idle["X-PAR"] if i not in proven]
    r7 = {r["dataset"]: r["vp_r7"].get("verdict", M.NOT_RUN) for r in reps}
    short = [r["vp_r7"].get("verdict") for r in stress if r.get("vp_r7")]
    bar = M.FAIL if M.FAIL in list(r7.values()) + short else M.PASS if a.r7 and all(r7.get(d) == M.PASS for d in a.r7) else M.INCOMPLETE
    fam = {"VP-C3": v3["verdict"], "VP-R7": M.no_plain_pass(bar, idle["VP-R7"])}
    if lost:
        fam = {k: (M.INCOMPLETE if v in (M.PASS, M.P14) else v) for k, v in fam.items()}
    bad = sorted(r["dataset"] for r in reps + extra if r["x_par"] == M.FAIL)
    fam["X-PAR"] = {"status": M.FAIL if bad else "REPORTED", "reason": f"differences on {', '.join(bad)}" if bad else "no drawings on dataset runs: never a pass"}
    if not bad and (idle["X-PAR"] or lost):                        # no plain pass while a row was exercised nowhere, or a report is lost
        fam["X-PAR"] = {"status": M.INCOMPLETE, "reason": "; ".join(x for x in (M.idle_text(idle["X-PAR"]), "missing: " + ", ".join(lost) if lost else "") if x)}
    fam = {f: ({"status": x, "reason": M.idle_text(idle[f])} if isinstance(x, str) and idle.get(f) and x != M.FAIL else x) for f, x in fam.items()}
    st = lambda x: x["status"] if isinstance(x, dict) else x                                                # noqa: E731
    xs = {r["dataset"]: {"x_par": r["x_par"], "alerts": {k: r["alerts"].get(k) for k in ("verdict", "n_common", "n_equal_r14")}} for r in reps + extra}
    t = _tallies(M, reps + stress)
    v3t = M.tally_text(M.tally(o["verdict"] for o in v3["outputs"].values()))
    _write(a.out, json.dumps({"families": fam, "tallies": {"VP-R7": t["VP-R7"], "VP-C3": "outputs " + v3t + "".join(", " + x for x in [M.r15_text(reps)] if x), "X-PAR": _tallies(M, reps)["X-PAR"]}, "explained_md": M.explained_md(M.explained(reps + extra), full=False), "vp_r7": r7, "x_par": xs, "not_exercised": idle, "by_control": by_control, "missing": lost, "vpc3": v3}, indent=1))
    print(json.dumps({"families": fam, "missing": lost, "modules": v3["modules"]}, ensure_ascii=False))
    return 1 if bad or M.FAIL in map(st, fam.values()) else 3 if lost or idle["X-PAR"] or any(st(fam[k]) != M.PASS for k in ("VP-C3", "VP-R7")) else 0


CMDS = {"parity-data": cmd_parity_data, "parity-datasets": cmd_parity_datasets, "apex-part": cmd_apex_part, "apex-merge": cmd_apex_merge, "parity-merge": cmd_parity_merge, "cuts": cmd_cuts, "hook": cmd_hook, "blind": cmd_blind, "sim-verdict": cmd_sim_verdict}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in CMDS:
        print(__doc__)
        return 2
    return CMDS[argv[0]](argv[1:])


if __name__ == "__main__":
    sys.exit(main())
