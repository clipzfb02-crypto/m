#!/usr/bin/env python3
"""Tests of the shard tools (DEV-84): the plan's cover, seed parts, live parts, gate importer. No real data is read.
The proof on a whole dry run, with its planted faults, is merge_proof.py."""
import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SHARD = os.path.dirname(HERE)
sys.path[:0] = [SHARD, os.path.join(SHARD, "..", "runner")]
import gate_import as G  # noqa: E402
import p6_run as R  # noqa: E402
import plan as P  # noqa: E402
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


if __name__ == "__main__":
    unittest.main()
