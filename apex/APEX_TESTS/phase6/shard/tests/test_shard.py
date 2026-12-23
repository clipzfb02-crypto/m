#!/usr/bin/env python3
"""Tests of the shard tools (DEV-84): the plan's cover, seed parts, live parts, gate importer. No real data is read.
The proof on a whole dry run, with its planted faults, is merge_proof.py."""
import argparse
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SHARD = os.path.dirname(HERE)
sys.path[:0] = [SHARD, os.path.join(SHARD, "fix"), os.path.join(SHARD, "..", "runner")]
import gate_import as G  # noqa: E402
import merge as MG  # noqa: E402
import merge_dev105 as MF  # noqa: E402
import p6_run as R  # noqa: E402
import plan as P  # noqa: E402
import ram_case as RC  # noqa: E402
import shardlib as SH  # noqa: E402

PINE = os.path.join(R.ROOT, "apex/APEX_ULTIMATE.pine")


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="shard_test_")
        self.addCleanup(shutil.rmtree, self.tmp, True)


class TestPlan(Tmp):
    def test_every_task_has_one_place(self):
        ctx, tasks = P.context(PINE, False, None, self.tmp)
        procs = {t.id for t in tasks if SH.is_process(t)}
        for n in (1, 10, 15, 20):
            p = P.build(ctx, tasks, n, 60.0)
            own = [i for m in p["machines"] for i in m["tasks"] if not SH.SHARED.match(i)]
            self.assertEqual(len(own), len(set(own)))
            here = set()
            for m in p["machines"]:
                sel = SH.begin(R, ctx, tasks, p, m["name"])                              # refuses a task of another shard
                ids = {t.id for t in sel}
                here |= ids
                by = {t.id: t for t in tasks}
                for t in sel:                                                             # whatever it reads is on the machine
                    if t.internal != "pack":
                        self.assertFalse([d for d in t.deps if d in by and d not in ids], t.id)
            self.assertEqual(procs - here, set(p["joint"]))
            if n == 15:                                                                   # the same plan each time
                self.assertEqual(p, P.build(ctx, tasks, n, 60.0))
        self.assertEqual(sum(i.startswith("sim/P6-P1/part/") for i in procs), 200)
        self.assertEqual(sum("/bar/" in i for i in procs), 48)

    def test_the_simulation_waits_for_vp0_and_the_occupancy(self):
        ctx, tasks = P.context(PINE, False, None, self.tmp)
        by = {t.id: t for t in tasks}
        vp0 = {t.id for t in tasks if t.stage == 1}
        self.assertTrue(vp0 and vp0 <= set(by["sim/P6-P1/truth"].after))
        self.assertIn("sim/P6-P1/occupancy", by["sim/P6-P1/truth"].after)
        ok = {i: {"id": i, "status": "PASS"} for i in by["sim/P6-P1/truth"].after}
        for bad in ("FAIL", "ERROR", "NOT RUN", "NOT BUILT"):
            d = dict(ok, **{sorted(vp0)[0]: {"id": "x", "status": bad, "reason": "r"}})
            self.assertIn(R.execute(ctx, by["sim/P6-P1/truth"], d, cached_only=True)["status"], ("NOT RUN", "NOT BUILT"))
        seeds = [i.rsplit("/", 1)[1] for i in by if i.startswith("sim/P6-P1/part/")]
        self.assertEqual(sorted(s for x in seeds for s in range(int(x.split("-")[0]), int(x.split("-")[1]) + 1)), list(range(1, 1001)))

    def test_a_plan_of_another_run_is_refused(self):
        ctx, tasks = P.context(PINE, False, None, self.tmp)
        p = P.build(ctx, tasks, 3, 60.0)
        for k in ("pine_sha256", "suite_sha256", "tasks_sha256"):
            q = dict(p, **{k: "0" * 64})
            with self.assertRaises(SH.Refused):
                SH.begin(R, ctx, tasks, q, "0")                                           # damaged
            q["sha256"] = SH.plan_sha(q)
            with self.assertRaises(SH.Refused):
                SH.begin(R, ctx, tasks, q, "0")                                           # of another run
        with self.assertRaises(SH.Refused):
            SH.begin(R, ctx, tasks, p, "3")

    def test_real_data_needs_the_flag(self):
        plan = os.path.join(self.tmp, "p.json")
        ctx, tasks = P.context(PINE, False, None, self.tmp)
        with open(plan, "w") as f:
            json.dump(P.build(ctx, tasks, 2, 60.0), f)
        r = subprocess.run([sys.executable, "-I", os.path.join(R.HERE, "p6_run.py"), "--pine", PINE, "--out", self.tmp, "--shard", "0", "--shard-plan", plan], capture_output=True, text=True)
        self.assertEqual((r.returncode, "--real-run" in r.stderr), (2, True))
        r = subprocess.run([sys.executable, "-I", os.path.join(SHARD, "merge.py"), "join", "--plan", plan, "--pine", PINE, "--out", self.tmp, "--parts", self.tmp], capture_output=True, text=True)
        self.assertEqual((r.returncode, "--real-run" in r.stderr), (3, True))
        r = subprocess.run(["bash", os.path.join(SHARD, "worker.sh"), "--shard", "0/2", "--pine-sha", "0" * 64, "--plan-sha", "0" * 64], capture_output=True, text=True, env=dict(os.environ, SHARD_OUT=self.tmp))
        self.assertEqual((r.returncode, "refused" in r.stdout), (2, True))


class TestSealed(Tmp):
    """DEV-99: no package is opened before the Phase 5 gate has passed on exactly this .pine."""
    A, B = "a" * 64, "b" * 64

    def entry(self, sha, end="- **S20 GATE: PASS**", snap=None, step=20):
        return (f"## S{step} gate · 2026-12-23T00:00:00Z\n\n- file: `apex/APEX_ULTIMATE.pine` sha256 `{sha}` (7542 lines); G2 baseline `x` sha256 `{self.B}`\n"
                f"### G1\n```\n## S20 gate · inside a block\n- **S20 GATE: PASS**\n```\n### Summary\n- G6 record: snapshot `s` sha256 `{snap or sha}`; log\n{end}\n\n")

    def test_only_the_last_passed_gate_of_these_bytes_counts(self):
        e, bad = self.entry, "- **S20 GATE: FAILED** (no snapshot written)"
        self.assertTrue(SH.gate_record(e(self.B) + e(self.A), self.A)[0])
        self.assertTrue(SH.gate_record(e(self.A, bad) + e(self.A) + "## notes\n- **S20 GATE: FAILED**\n", self.A)[0])
        for name, text in {"no record": "", "a record of another build": e(self.B), "a record that says FAILED": e(self.A, bad),
                           "a later FAILED": e(self.A) + e(self.A, bad), "a later unfinished one": e(self.A) + e(self.A, ""), "a dry run": e(self.A, "- S20 gate (dry run, not recorded): PASS"),
                           "a mention in a note": f"## notes\n{self.A}\n- **S20 GATE: PASS**\n", "another step": e(self.A, "- **S19 GATE: PASS**", step=19),
                           "a snapshot of another build": e(self.A, snap=self.B), "two verdicts": e(self.A, bad + "\n- **S20 GATE: PASS**")}.items():
            self.assertFalse(SH.gate_record(text, self.A)[0], name)
        for sha in ("", None, self.A[:12]):
            self.assertFalse(SH.gate_record(e(self.A), sha)[0])

    def test_a_real_join_reads_the_step_log_first(self):
        pine, plan = os.path.join(self.tmp, "x.pine"), os.path.join(self.tmp, "p.json")
        with open(PINE, encoding="utf-8") as f, open(pine, "w", encoding="utf-8") as g:
            g.write(f.read() + "// no gate has seen this build\n")
        p = {"schema": "p6-plan/1", "dry": False, "pine_sha256": R.sha256_file(pine), "machines": [], "runid": "x"}
        with open(plan, "w") as f:
            json.dump(dict(p, sha256=SH.plan_sha(p)), f)
        log = os.path.join(self.tmp, "log.md")
        with open(log, "w") as f:
            f.write(self.entry(p["pine_sha256"]))
        join = [sys.executable, "-I", os.path.join(SHARD, "merge.py"), "join", "--plan", plan, "--pine", pine, "--out", self.tmp, "--parts", self.tmp, "--real-run"]
        for extra, word in (([], "sealed (DEV-99)"), (["--gate-log", log], "--gate-log is for plans of dry runs")):
            r = subprocess.run(join + extra, capture_output=True, text=True)
            self.assertEqual((r.returncode, word in r.stderr), (3, True), r.stderr)
        r = subprocess.run([sys.executable, "-I", os.path.join(SHARD, "merge.py"), "gate", "--plan", plan], capture_output=True, text=True)
        self.assertEqual((r.returncode, "REFUSED" in r.stderr), (3, True))

    def test_the_gate_pre_run_branches_are_never_read(self):
        """...-shard-gate-K and ...-shard-gate2-K share the shards' prefix: a branch is asked for by its whole name."""
        git = lambda *x: subprocess.run(["git", "-C", self.tmp, "-c", "user.name=t", "-c", "user.email=t@localhost", *x], capture_output=True, text=True, check=True)      # noqa: E731
        git("init", "-q")
        os.makedirs(os.path.join(self.tmp, "phase6_shard"))
        plan = {"sha256": "c" * 64, "pine_sha256": self.A, "machines": [{"name": "0"}, {"name": "10"}]}
        good = {"plan_sha256": plan["sha256"], "pine_sha256": self.A}
        made = {"x-shard-gate-0": {}, "x-shard-gate2-0": {}, "x-shard-gate-1": good, "x-shard-0": good, "x-shard-10": good, "x-shard-2": dict(good, pine_sha256=self.B),
                "x-shard-3": dict(good, plan_sha256=self.B), "x-shard-4": {"plan_sha256": plan["sha256"]}, "x-shard-5": dict(good, shard="6")}
        for b, m in made.items():
            with open(os.path.join(self.tmp, "phase6_shard", "MANIFEST.json"), "w") as f:
                json.dump(dict({"shard": b.rsplit("-", 1)[1], "b": b}, **m), f)
            git("add", "-A")
            git("commit", "-q", "-m", b)
            git("branch", b)
        root, R.ROOT = R.ROOT, self.tmp
        self.addCleanup(setattr, R, "ROOT", root)
        out = os.path.join(self.tmp, "out")
        dirs = MG.fetch("x-shard-", plan, out, self.tmp)
        self.assertEqual([R.load_json(os.path.join(d, "MANIFEST.json"))["b"] for d in dirs], ["x-shard-0", "x-shard-10"])
        self.assertIsNone(MG.branch_package("x-shard-1", "1", plan, self.tmp))                      # only gate-1 exists
        # a stopped run's branch, for the join and for the worker's own check (merge.py branch): refused by name, not opened
        for k, word in (("1", "no branch x-shard-1"), ("2", "x-shard-2 is made for another .pine"), ("3", "x-shard-3 is made for another plan"), ("4", "another .pine"), ("5", "shard 6, not 5")):
            with self.assertRaisesRegex(SH.Refused, word):
                MG.fetch("x-shard-", dict(plan, machines=[{"name": k}]), out + k, self.tmp)
            self.assertFalse(os.path.exists(os.path.join(out + k, k)))
        for d, word in ((dict(good, pine_sha256=self.B), "another .pine"), (dict(good, plan_sha256=self.B), "another plan")):      # --parts
            with open(os.path.join(self.tmp, "MANIFEST.json"), "w") as f:
                json.dump(d, f)
            with self.assertRaisesRegex(SH.Refused, word):
                MG.unpack(self.tmp, out + "u", plan)
        with self.assertRaisesRegex(SH.Refused, "could not be read"):                               # an error is not "no branch"
            MG.branch_package("x-shard-0", "0", plan, os.path.join(self.tmp, "nowhere"))

    def test_the_step_log_itself(self):
        """The log's own records: c48b7274 passed its gate; that says nothing about another build."""
        with open(os.path.join(R.ROOT, "apex/APEX_TESTS/phase5/STEP_LOG.md"), encoding="utf-8") as f:
            log = f.read()
        self.assertEqual(SH.gate_record(log, "c48b7274055e045cc8ddf9031f974bdcff992736ddac897b029e64bf617f63f4"), (True, "2026-12-23T00:30:44Z"))
        cut = log.replace("- **S20 GATE: PASS**", "- **S20 GATE: FAILED** (x)")
        self.assertFalse(SH.gate_record(cut, "c48b7274055e045cc8ddf9031f974bdcff992736ddac897b029e64bf617f63f4")[0])
        self.assertFalse(SH.gate_record(log, "0" * 64)[0])

    def test_a_worker_prints_no_line_of_its_log(self):
        with open(os.path.join(SHARD, "worker.sh"), encoding="utf-8") as f:
            says = [x for x in f if re.search(r'\bfail "|echo "(DONE|FAILED)', x)]
        self.assertTrue(says)
        for x in says:
            self.assertFalse(re.search(r'(tail|cat)[^)]*\$LOG', x) and "bootstrap" not in x, x)


class TestShipped(unittest.TestCase):
    def test_a_file_in_the_key_of_its_readers_is_shipped(self):
        """data/, contracts/, manifests/ and the hooked copy are hashed into the keys of the tasks that read them."""
        found = []

        def walk(o):
            if isinstance(o, dict):
                for p in o.get("outputs") or []:
                    if o.get("id") and (p == "{HOOKED}" or p.startswith(("{OUTD}/data/", "{OUTD}/contracts/", "{OUTD}/manifests/"))):
                        found.append(o["id"])
                o = list(o.values())
            for v in o if isinstance(o, list) else ():
                walk(v)
        with open(R.SUITE_PATH, encoding="utf-8") as f:
            walk(json.load(f))
        self.assertIn("VP-C3/SYN-NQ/series", found)
        self.assertEqual([i for i in found if SH.RAW.match(i)], [])


class TestSharedCopies(Tmp):
    def test_only_the_speed_of_the_machine_may_differ(self):
        """DEV-105: two shards' copies of a shared summary may differ in the timings of C9 and in nothing else."""
        old = SH.VOLATILE, MG.place
        self.addCleanup(lambda: (setattr(SH, "VOLATILE", old[0]), setattr(MG, "place", old[1])))
        MF.patch()
        ctx = types.SimpleNamespace(outd="/run/out", py="/run/py", node="/run/node")
        one = {"results": {"S01": {"C9_perf": {"status": "INFO", "bars": 1500, "ms": 299, "bars_per_s": 5016.7}, "C1": {"status": "PASS"}}}}

        def norm(change):
            d = json.loads(json.dumps(one))
            change(d["results"]["S01"])
            p = os.path.join(self.tmp, "summary.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(d, f)
            return SH._norm(ctx, p)
        base = norm(lambda r: None)
        self.assertEqual(base, norm(lambda r: r["C9_perf"].update(ms=373, bars_per_s=4021.4)))
        for change in (lambda r: r["C1"].update(status="FAIL"), lambda r: r["C9_perf"].update(status="FAIL"), lambda r: r["C9_perf"].update(bars=1501), lambda r: r["C9_perf"].pop("bars_per_s")):
            self.assertNotEqual(base, norm(change))


class TestSimParts(Tmp):
    RUN = ["run", "--H", "60", "--bars", "400", "--patterns", "calibrated,uniform_p10", "--truth-paths", "2000", "--jobs", "1"]

    def split(self, *own, rest=None):
        return subprocess.run([sys.executable, "-I", os.path.join(SHARD, "sim_split.py"), *own] + (["--"] + rest if rest else []), capture_output=True, text=True)

    def test_parts_join_to_the_single_run(self):
        t = self.tmp
        self.assertEqual(self.split("truth", "--out", f"{t}/truth", "--truth-paths", "2000").returncode, 0)
        one = subprocess.run([sys.executable, "-I", os.path.join(SHARD, "..", "sim", "p6p1_sim.py"), *self.RUN, "--seeds", "1-4", "--out", f"{t}/one"], capture_output=True, text=True)
        self.assertEqual(one.returncode, 0, one.stderr)
        for r in ("1-2", "3-3", "4-4"):
            x = self.split("part", "--truth", f"{t}/truth", "--dir", f"{t}/w{r}", "--part-out", f"{t}/{r}.gz", rest=self.RUN + ["--seeds", r])
            self.assertEqual(x.returncode, 0, x.stderr)

        def join(*parts, seeds="1-4", run=None):
            return self.split("join", "--truth", f"{t}/truth", *[y for p in parts for y in ("--part", f"{t}/{p}.gz")], rest=(run or self.RUN) + ["--seeds", seeds, "--out", f"{t}/j"])
        self.assertEqual(join("4-4", "1-2", "3-3").returncode, 0)
        for f in ("report.txt", "meta.json"):
            self.assertEqual(open(f"{t}/one/{f}").read(), open(f"{t}/j/{f}").read(), f)
        rows = [[{k: v for k, v in json.loads(x).items() if k != "secs"} for x in open(f"{t}/{d}/streams.jsonl")] for d in ("one", "j")]
        self.assertEqual(*rows)
        self.assertIn("seeds missing: [3]", join("4-4", "1-2").stderr)
        self.assertIn("seed 3 is in", join("4-4", "1-2", "3-3", "3-3").stderr)
        self.assertIn("other bars", join("4-4", "1-2", "3-3", run=[x if x != "400" else "300" for x in self.RUN]).stderr)
        with gzip.open(f"{t}/3-3.gz") as f:
            d = json.loads(f.read())
        d["rows"].pop()
        with gzip.open(f"{t}/3-3.gz", "wt") as f:
            json.dump(d, f)
        self.assertIn("1 streams, 2 expected", join("4-4", "1-2", "3-3").stderr)


class TestLiveParts(Tmp):
    def test_a_missing_or_foreign_part_stops_the_join(self):
        with open(f"{self.tmp}/p.json", "w") as f:
            json.dump({"schema": "live-part/1", "id": "other", "k": 0, "ticks": []}, f)
        r = subprocess.run(["node", os.path.join(SHARD, "live_split.mjs"), "join", "--parts", f"{self.tmp}/p.json", "--", "--script", PINE, "--mode", "live"], capture_output=True, text=True)
        self.assertEqual((r.returncode, "other inputs or tools" in r.stderr), (2, True), r.stderr)
        r = subprocess.run(["node", os.path.join(SHARD, "live_split.mjs"), "part", "0", "--store", self.tmp, "--part-out", f"{self.tmp}/q", "--", "--script", PINE, "--mode", "prefix"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


class TestGateImport(Tmp):
    def test_only_a_run_of_the_same_inputs_is_placed(self):
        d = os.path.join(self.tmp, "t5_ms_S20")
        os.makedirs(os.path.join(d, "runs"))
        shutil.copy(PINE, os.path.join(d, "unmod.pine"))
        if not os.path.isfile(os.path.join(R.ROOT, G.DATA, "ES_5m.csv.gz")):
            self.skipTest("no ES_5m file on this machine")
        here, dirs = {"node": "v1", "node_modules": "m"}, {"t5_ms_S20": d}
        head = {"script": os.path.join(d, "unmod.pine"), "appended": [G.PROBE], "data_sha256": G.sha(f"{G.DATA}/ES_5m.csv.gz"), "node": "v1", "pinets": "0.13.1", "skip": 250, "bars": 3, "ms": 5,
                "missing_timeframes": [], "unknown_tickers": []}

        def case(m=None, h=None, tail=""):
            raw = json.dumps({"meta": dict(head, **(h or {})), "plots": {"a": [1, 2]}}, separators=(",", ":")).encode() + tail.encode()
            meta = dict({"dir": "t5_ms_S20", "variant": "unmod", "dataset": "ES5", "skip": 250, "test_bars": None, "key": G.key_of(d, "unmod", "ES5", 250), "log": "OK PineTS 0.13.1 | 3 bars\n",
                         "json_sha256": G.hashlib.sha256(raw).hexdigest(), **here}, **(m or {}))
            return G.place(meta, raw, here, dirs)[0]
        for bad in ({"key": "0"}, {"node": "v2"}, {"node_modules": "x"}, {"json_sha256": "0"}, {"log": "Error"}, {"variant": "../x"}, {"dir": "etc"}, {"skip": 1000}, {"test_bars": "400"}):
            self.assertEqual(case(bad), "REFUSED", bad)
        for bad in ({"data_sha256": "0"}, {"skip": 0}, {"pinets": "0.13.2"}, {"missing_timeframes": ["5"]}, {"appended": []}):
            self.assertEqual(case(h=bad), "REFUSED", bad)
        self.assertEqual(case(tail="]"), "REFUSED")
        self.assertEqual(os.listdir(os.path.join(d, "runs")), [])
        self.assertEqual(case(), "PLACED")
        self.assertEqual(sorted(os.listdir(os.path.join(d, "runs"))), [f"unmod_ES5_s250.{x}" for x in ("json", "key", "log")])
        self.assertEqual(case(h={"ms": 77777}), "EQUAL")
        self.assertEqual(case(h={"bars": 4}), "DIFFERENT")


class TestRamCase(Tmp):
    ID = "stress/P/V-MAXOBJ/run/S32_dst_spring_5m_real"

    def ctx_tasks(self, ram=None):
        old = R.build_tasks
        try:
            if ram:
                RC.patch(ram)
            return P.context(PINE, False, None, self.tmp)
        finally:
            R.build_tasks = old

    def test_it_changes_the_need_and_the_heap_and_nothing_else(self):
        heap = lambda t: int(re.search(r"--max-old-space-size=(\d+)", R.child_env(t, t.cmd)["NODE_OPTIONS"]).group(1))      # noqa: E731
        ctx, a = self.ctx_tasks()
        _, b = self.ctx_tasks({self.ID: 11.0})
        self.assertEqual(SH.ids_sha(a), SH.ids_sha(b))
        ctx.header = {}
        for x, y in zip(a, b):
            dx, dy = dict(vars(x)), dict(vars(y))
            rx, ry = dx.pop("ram_gb"), dy.pop("ram_gb")
            self.assertEqual(dx, dy, x.id)
            self.assertEqual((rx < 11.0, ry) if x.id == self.ID else (True, ry), (True, 11.0) if x.id == self.ID else (True, rx), x.id)
        x, y = [next(t for t in z if t.id == self.ID) for z in (a, b)]
        self.assertLess(heap(x), heap(y))
        self.assertEqual(heap(y), int(10.7 * 1024))
        self.assertEqual(R._cache_key(ctx, x, x.cmd, {}), R._cache_key(ctx, y, y.cmd, {}))      # finished results stay valid

    def test_refusals(self):
        for ram in ({self.ID: 1.0}, {"no/such/task": 11.0}):                                    # lower than declared; unknown
            with self.assertRaises(SystemExit):
                self.ctx_tasks(ram)
        ok = ["--ram", self.ID + "=11", "--", "--pine", "x", "--shard", "6", "--resume"]
        self.assertEqual(RC.parse(ok), ({self.ID: 11.0}, ok[3:]))
        for bad in (ok[2:], ok[:2], ok[:-1], ["--ram", self.ID + "=0"] + ok[2:]):
            with self.assertRaises(SystemExit):
                RC.parse(bad)


if __name__ == "__main__":
    unittest.main()
