#!/usr/bin/env python3
"""Tests with stub commands for the parts of the runner added for the release candidate: the memory guard, --resume after
a stop, the DEV-2 cut rule, the hooked copy (R-151), the reports, the plan and the registry of X-HOLD, PC-HOLD1, RT-21
and RT-22. No real dataset is read and no PineTS run is started.

Run from the repo root:  python -I apex/APEX_TESTS/phase6/runner/tests/test_guard_resume.py
"""
import argparse
import gzip
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import p6_run as R  # noqa: E402
from test_runner import S11, TmpMixin, load_suite, make_ctx  # noqa: E402

G, PL, RP = R.G, R.PL, R.RP
STEPS = os.path.join(R.HERE, "p6_steps.py")
RC = os.path.join(R.ROOT, "apex", "APEX_ULTIMATE.pine")
GBF = 1024 ** 3


def task(tid, ram=0.1, **kw):
    return R.Task(id=tid, family=kw.pop("family", "S4.1-RUNS"), stage=4, ram_gb=ram, **kw)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def dump(path, obj):
    return write(path, json.dumps(obj))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def ctx_for(tmp, resume=False, runid="r1", jobs=4, pine=S11, dry=False, suite=None, **kw):
    a = argparse.Namespace(pine=pine, out=tmp, dry_run=dry, only=None, jobs=jobs, resume=resume, suite=None, list=False, plan=False, runid=runid,
                           mem_limit_gb=kw.get("limit"), mem_wait_min=kw.get("wait"))
    ctx = R.Ctx(a, suite or load_suite())
    ctx.header = {"data": {}, "data_declared_not_used": []}
    return ctx


class TestGuard(TmpMixin, unittest.TestCase):
    def guard(self, avail=100.0, limit=14.0):
        return G.Guard(limit, avail=lambda: avail)

    def test_two_heavy_never_overlap(self):
        g = self.guard(limit=1000.0)                              # even with memory and limit to spare
        a, b = task("a", 8.0), task("b", 6.0)
        self.assertIsNone(g.why_not(a, []))
        self.assertEqual(g.why_not(b, [(a, 0.0)]), G.HEAVY_WAIT)
        self.assertEqual(g.why_not(b, [], [a]), G.HEAVY_WAIT)     # admitted in the same pass
        self.assertIsNone(g.why_not(task("c", 5.9), [(a, 0.0)]))

    def test_limit_never_and_available(self):
        g = self.guard()
        self.assertIn("above the admission limit", g.never(task("x", 14.1)))
        self.assertIsNone(g.never(task("x", 14.0)))
        self.assertIn("limit", g.why_not(task("b", 5.0), [(task("a", 9.5), 0.0)]))
        g = self.guard(avail=6.0)                                 # 6 GB free, a running task still wants 3 of them
        self.assertIsNone(g.why_not(task("b", 2.5), [(task("a", 4.0), 1.0)]))
        self.assertIn("available", g.why_not(task("b", 2.8), [(task("a", 4.0), 1.0)]))

    def test_drain(self):
        g = self.guard()
        t = task("big", 5.0)
        g.track({"big": (t, G.HEAVY_WAIT)}, now=0.0)
        self.assertIsNone(g.draining(now=1e6))                    # waiting for another heavy task drains nothing
        g.track({"big": (t, "available 1 GB")}, now=0.0)
        self.assertIsNone(g.draining(now=G.DRAIN_S - 1))
        self.assertEqual(g.draining(now=G.DRAIN_S), "big")
        g.track({}, now=G.DRAIN_S)
        self.assertIsNone(g.draining(now=1e6))

    def test_run_all_serialises_heavy_and_reports_impossible(self):
        ctx = ctx_for(self.tmp, limit=14.0)
        ctx.guard.avail = lambda: 100.0
        live, peak, lock = [], [], threading.Lock()

        def fake(c, t, done, cached_only=False):
            if cached_only:
                return None
            with lock:
                live.append(t)
                peak.append((sum(x.ram_gb >= G.HEAVY_GB for x in live), sum(x.ram_gb for x in live)))
            time.sleep(0.05)
            with lock:
                live.remove(t)
            return {"id": t.id, "families": t.families, "status": R.DONE, "step": False, "mode": "run"}
        ts = [task(f"h{i}", 8.0, cmd=["x"]) for i in range(4)] + [task(f"s{i}", 2.0, cmd=["x"]) for i in range(6)] + [task("huge", 20.0, cmd=["x"])]
        old, R.execute = R.execute, fake
        try:
            done = R.run_all(ctx, ts, progress=False)
        finally:
            R.execute = old
        self.assertEqual(max(h for h, _ in peak), 1)
        self.assertLessEqual(max(s for _, s in peak), 14.0)
        self.assertEqual(done["huge"]["status"], R.NOT_RUN)
        self.assertIn("above the admission limit", done["huge"]["reason"])
        self.assertEqual({r["status"] for k, r in done.items() if k != "huge"}, {R.DONE})

    def test_memory_held_by_others_is_not_run(self):
        ctx = ctx_for(self.tmp, limit=14.0, wait=0.002)
        ctx.guard.avail = lambda: 0.5
        done = R.run_all(ctx, [task("a", 3.0, cmd=[sys.executable, "-c", "raise SystemExit(9)"])], progress=False)
        self.assertEqual(done["a"]["status"], R.NOT_RUN)
        self.assertIn("other programs", done["a"]["reason"])

    def test_background_waits_for_the_heavy_runs(self):
        ctx = ctx_for(self.tmp, limit=14.0)
        ctx.guard.avail = lambda: 100.0
        order = []

        def fake(c, t, done, cached_only=False):
            if not cached_only:
                order.append(t.id)
                time.sleep(0.02)
                return {"id": t.id, "families": t.families, "status": R.DONE, "step": False, "mode": "run"}
        old, R.execute = R.execute, fake
        try:
            R.run_all(ctx, [task("live", 4.0, cmd=["x"], background=True)] + [task(f"h{i}", 11.0, cmd=["x"]) for i in range(3)], progress=False)
        finally:
            R.execute = old
        self.assertEqual(order[-1], "live")

    def test_child_timeout_group_and_peak(self):
        # the time limit ends the whole process group of the child, and nothing else
        mark = os.path.join(self.tmp, "pid")
        t0 = time.time()
        with open(os.devnull, "w") as nul:
            r = G.run_child(["sh", "-c", f"sleep 60 & echo $! > {mark}; wait"], self.tmp, nul, 1.0)
            self.assertTrue(r["timed_out"])
            self.assertLess(time.time() - t0, 20)
            time.sleep(0.2)
            with open(f"/proc/{read(mark).strip()}/stat") if os.path.exists(f"/proc/{read(mark).strip()}/stat") else open(os.devnull) as f:
                self.assertIn((f.read().rpartition(")")[2].split() or ["gone"])[0], ("gone", "Z"))
            r = G.run_child([sys.executable, "-c", "x = b'1' * 200_000_000; raise SystemExit(3)"], self.tmp, nul, 60.0)
        self.assertEqual((r["rc"], r["timed_out"]), (3, False))
        self.assertGreater(r["peak_rss_gb"], 200_000_000 / GBF)

    def test_probed_runs_declare_more(self):
        d = lambda rate, n: R.declared_ram({"rate": rate, "span": n})
        self.assertGreater(d("pinets_probe", 1243) - 0.3, 1.2)     # 1.0 GB of heap was not enough for the probed S48b
        self.assertGreater(d("pinets_probe", 2600), 3.81)          # S43b with its 15-minute file; a 2.79 GB heap was not enough
        self.assertGreater(d("pinets_probe", 6271), 3.744)         # recorded peak, NQ 1h with the probe
        self.assertGreater((d("pinets_probe", 16786) - 0.3) * 1024, 11000)   # recorded heap, ES 5m with the probe
        self.assertLessEqual(max(d("pinets_probe", 20000), d("pinets", 20000)), 14.2)

    def test_registry_declares_memory(self):
        # the full registry: every ES 5m run of SUT-P is heavy, nothing is above the default limit of a 15.7 GB machine
        tasks = R.build_tasks(ctx_for(self.tmp, pine=S11))
        es = [t for t in tasks if t.cmd and t.cmd[0].endswith("node") and any(x.endswith("/ES_5m.csv.gz") for x in t.cmd)
              and any(x == S11 or x.endswith(("hooked.pine", "hold1.pine")) for x in t.cmd)
              and t.eval.get("bars") != "400"]                    # DEV-62's companion runs compute 400 bars of the file
        self.assertGreater(len(es), 5)
        for t in es:
            self.assertGreaterEqual(t.ram_gb, G.HEAVY_GB, t.id)
        self.assertLessEqual(max(t.ram_gb for t in tasks), 14.2)
        t = es[0]
        heap = int(R.child_env(t, t.cmd)["NODE_OPTIONS"].split("--max-old-space-size=")[1])
        self.assertLess(heap / 1024, t.ram_gb)


COUNT = "import sys,os\nopen(sys.argv[1]+'.n','a').write('x')\nopen(sys.argv[2],'w').write(sys.argv[3])\n"


class TestResume(TmpMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.py = write(os.path.join(self.tmp, "src", "stub.py"), COUNT)

    def tasks(self, val="1"):
        o = os.path.join(self.tmp, "runner", "r1", "o")
        mk = lambda n, dep=(): task(n, cmd=[sys.executable, self.py, os.path.join(self.tmp, n), os.path.join(o, n), val],
                                    cwd=self.tmp, outputs=[os.path.join(o, n)], after=list(dep))
        return [mk("a"), mk("b", ["a"])]

    def test_build_changed_during_the_run_is_an_error(self):
        pine = write(os.path.join(self.tmp, "src", "b.pine"), "one")
        ctx = ctx_for(self.tmp, pine=pine)
        t = task("a", cmd=[sys.executable, "-c", f"open({pine!r}, 'w').write('two')"], cwd=self.tmp)
        r = R.run_all(ctx, [t], progress=False)["a"]
        self.assertEqual(r["status"], R.ERROR)
        self.assertIn("changed while", r["reason"])
        self.assertNotIn("a", ctx.cache)

    def n(self, x):
        p = os.path.join(self.tmp, x + ".n")
        return len(read(p)) if os.path.exists(p) else 0

    def go(self, resume=True, val="1"):
        ctx = ctx_for(self.tmp, resume=resume)
        return R.run_all(ctx, self.tasks(val), progress=False)

    def test_reuse_and_what_ends_it(self):
        d = self.go(resume=False)
        self.assertEqual([r["status"] for r in d.values()], [R.DONE] * 2, d)
        d = self.go()
        self.assertTrue(all(r["resumed"] for r in d.values()))
        self.assertEqual((self.n("a"), self.n("b")), (1, 1))
        write(os.path.join(self.tmp, "runner", "r1", "o", "b"), "tampered")      # an output that changed
        d = self.go()
        self.assertEqual((d["a"]["resumed"], d["b"]["resumed"], self.n("a"), self.n("b")), (True, False, 1, 2))
        write(self.py, COUNT + "# changed\n")                                  # a changed tool
        self.go()
        self.assertEqual((self.n("a"), self.n("b")), (2, 3))
        write(os.path.join(self.tmp, "runner", "r1", "cache.json"), '{"a": {"key"')   # a torn cache reuses nothing
        self.go()
        self.assertEqual((self.n("a"), self.n("b")), (3, 4))

    def test_the_hooked_copy_is_reused(self):
        # the hook step writes the file that the heavy runs read: its own output must not change its key (R-151)
        def go(resume):
            ctx = ctx_for(self.tmp, resume=resume)
            hk = ctx.vars["HOOKED"]
            return R.run_all(ctx, [task("hook", cmd=[sys.executable, self.py, os.path.join(self.tmp, "h"), hk, "1"], cwd=self.tmp, outputs=[hk]),
                                   task("run", cmd=[sys.executable, self.py, os.path.join(self.tmp, "r"), os.path.join(ctx.outd, "o", "r"), hk], cwd=self.tmp,
                                        after=["hook"], outputs=[os.path.join(ctx.outd, "o", "r")])], progress=False)
        go(False)
        self.assertEqual([r["resumed"] for r in go(True).values()], [True, True])
        self.assertEqual((self.n("h"), self.n("r")), (1, 1))

    def test_packed_outputs_are_reused(self):
        self.go(resume=False)
        f = os.path.join(self.tmp, "runner", "r1", "o", "a")
        with open(f, "rb") as a, gzip.open(f + ".gz", "wb") as b:
            b.write(a.read())
        os.remove(f)
        self.assertTrue(self.go()["a"]["resumed"])
        self.assertEqual(self.n("a"), 1)
        d = self.go(val="2")                                                   # a reader after a change gets fresh files
        self.assertEqual((d["a"]["resumed"], read(f)), (False, "2"))

    def test_error_is_never_stored(self):
        bad = [task("e", cmd=[sys.executable, "-c", f"open({os.path.join(self.tmp, 'e.n')!r},'a').write('x'); raise SystemExit(2)"], cwd=self.tmp)]
        for i in (1, 2):
            self.assertEqual(R.run_all(ctx_for(self.tmp, resume=i > 1), bad, progress=False)["e"]["status"], R.ERROR)
            self.assertEqual(self.n("e"), i)

    def test_killed_runner(self):
        """kill -9 of the runner in the middle of the second task = a container stop. The finished task is reused, the cut-off
        one runs again, and a child that survived the runner is seen before a new run starts."""
        drv = write(os.path.join(self.tmp, "drv.py"), f"""
import argparse, sys
sys.path.insert(0, {R.HERE!r}); sys.path.insert(0, {HERE!r})
import p6_run as R, test_guard_resume as T
ctx = T.ctx_for({self.tmp!r}, resume=len(sys.argv) > 1)
a = T.task("a", cmd=[sys.executable, {self.py!r}, {self.tmp!r} + "/a", ctx.outd + "/o/a", "1"], cwd={self.tmp!r}, outputs=[ctx.outd + "/o/a"])
b = T.task("b", cmd=[sys.executable, "-c", "import os,time; open({self.tmp + '/b.n'!r},'a').write('x'); time.sleep(0 if os.path.exists({self.tmp + '/quick'!r}) else 60)"],
           cwd={self.tmp!r}, after=["a"])
d = R.run_all(ctx, [a, b], progress=False)
print(d["a"]["resumed"], d["b"]["resumed"], d["b"]["status"])
""")
        p = subprocess.Popen([sys.executable, "-I", drv], stdout=subprocess.PIPE, text=True)
        t0 = time.time()
        while self.n("b") < 1 and time.time() - t0 < 60:
            time.sleep(0.05)
        p.kill()
        p.communicate()
        orph = R._orphans(os.path.join(self.tmp, "runner"))
        self.assertEqual([o["id"] for o in orph], ["b"])
        rc = subprocess.run([sys.executable, "-I", os.path.join(R.HERE, "p6_run.py"), "--pine", S11, "--out", self.tmp, "--dry-run"], capture_output=True, text=True)
        self.assertEqual(rc.returncode, R.EXIT_BUSY, rc.stderr)
        os.killpg(orph[0]["pid"], signal.SIGKILL)                              # started by this test
        t0 = time.time()
        while R._orphans(os.path.join(self.tmp, "runner")) and time.time() - t0 < 10:
            time.sleep(0.05)
        write(os.path.join(self.tmp, "quick"), "")
        r = subprocess.run([sys.executable, "-I", drv, "resume"], capture_output=True, text=True)
        self.assertEqual(r.stdout.split(), ["True", "False", R.DONE], r.stderr)
        self.assertEqual((self.n("a"), self.n("b")), (1, 2))

    def test_run_lock(self):
        a, b = (G.RunLock(os.path.join(self.tmp, "runner", ".lock")) for _ in range(2))
        self.assertTrue(a.acquire())
        self.assertFalse(b.acquire())
        self.assertEqual(R.main(["--pine", S11, "--out", self.tmp, "--dry-run"]), R.EXIT_BUSY)
        a.release()
        self.assertTrue(b.acquire())
        b.release()

    def test_disk_guard_and_read(self):
        old, G.MIN_FREE_DISK_GB = G.MIN_FREE_DISK_GB, 1e9
        try:
            self.assertEqual(self.go(resume=False)["a"]["status"], R.NOT_RUN)
        finally:
            G.MIN_FREE_DISK_GB = old
        f = write(os.path.join(self.tmp, "cuts.txt"), "10,20,30\n")
        self.assertEqual(R._substitute(["--cuts", "@read:" + f]), ["--cuts", "10,20,30"])
        write(f, "")
        with self.assertRaises(ValueError):
            R._substitute(["@read:" + f])

    def test_checkpoint_folder(self):
        # a tool that resumes from its own folder keeps it for the same inputs and starts clean for others
        def run(val, resume):
            ctx = ctx_for(self.tmp, resume=resume)
            ck = os.path.join(ctx.outd, "ck")
            code = "import sys,os; p=sys.argv[1]+'/n'; n=len(open(p).read()) if os.path.exists(p) else 0; open(p,'a').write('x'); raise SystemExit(0 if n else 2)"
            return R.run_all(ctx, [task("c", cmd=[sys.executable, "-c", code, ck, val], cwd=self.tmp, checkpoint=ck)], progress=False)["c"]["status"]
        self.assertEqual([run("1", False), run("1", True), run("2", True)], [R.ERROR, R.DONE, R.ERROR])


class TestDev2(TmpMixin, unittest.TestCase):
    CUTS = [100, 200]

    def files(self, leak=5, clean=0, main_cuts=None, drop=None, cuts=None):
        cuts = self.CUTS if cuts is None else cuts
        sig = {}
        for tf in ("240", "D", "W"):
            for x in ("high", "low"):
                sig[f"leak {tf} {x}"] = {"mismatches": leak if tf != drop else 0}
                sig[f"clean {tf} {x}"] = {"mismatches": clean}
        P = lambda n: os.path.join(self.tmp, n)
        dump(P("c"), {"ok": len(cuts) >= 2, "verified": cuts})
        dump(P("l"), {"results": [{"mode": "prefix", "cuts": cuts, "runs": [{"prefix": c, "signals": sig} for c in cuts]}]})
        dump(P("m"), {"results": [{"mode": "prefix", "cuts": main_cuts or cuts, "runs": []}]})
        return R.Task(id="x", family="VP-R1", stage=3, eval={"kind": "dev2", "cuts": P("c"), "leak": P("l"), "main": P("m")})

    def test_verdicts(self):
        ev = lambda **k: R.ev_dev2(None, self.files(**k), 1, None)[:2]
        self.assertEqual(ev()[0], R.PASS)
        for tf in ("240", "D", "W"):                               # the leak must be seen for each HTF
            st, why = ev(drop=tf)
            self.assertEqual(st, R.FAIL)
            self.assertIn(f"planted {tf} leak", why)
        self.assertEqual(ev(clean=1)[0], R.FAIL)
        self.assertEqual(ev(main_cuts=[1, 2])[0], R.FAIL)          # the build must run the same cuts
        self.assertEqual(ev(cuts=[100])[0], R.FAIL)
        self.assertEqual(R.ev_dev2(None, self.files(), 2, None)[0], R.ERROR)

    def test_registry_uses_the_shipped_file_and_the_picked_cuts(self):
        ctx = ctx_for(self.tmp)
        ts = {t.id: t for t in R.build_tasks(ctx)}
        t = ts["VP-R1/NQ_1h"]
        self.assertIn(S11, t.cmd)
        self.assertNotIn(ctx.vars["HOOKED"], t.cmd)
        self.assertTrue(t.cmd[t.cmd.index("--cuts") + 1].startswith("@read:"))
        self.assertIn("--lower", t.cmd)                            # DEV-62
        self.assertNotIn("--lower", ts["VP-R1/ES_5m"].cmd)
        for x in ("VP-R3/P/run/ES_5m/0", "stress/P/default/run/S01_lowvol_synth"):   # R-151: only the probed runs read the hooked copy
            self.assertIn(ctx.vars["HOOKED"], ts[x].cmd, x)
            self.assertTrue(any("S20_t5_probe" in str(c) for c in ts[x].cmd) or "--contract" in ts[x].cmd, x)
        hooked = {t.id for t in ts.values() if t.cmd and ctx.vars["HOOKED"] in t.cmd and t.id != "R-151/hooked-copy"}
        self.assertTrue(all(h.startswith(("VP-R3/", "VP-C3/P/run/", "VP-C3/SYN/run", "VP-C3/SYN-NQ/run", "stress/P/")) for h in hooked), hooked)
        for h in hooked:
            self.assertIn("R-151/hooked-copy", ts[h].deps, h)

    def test_second_probe_runs(self):
        """DEV-89: each stress scenario and each parity dataset once more with p2_probe.pine, on the shipped script, before
        the parity step that reads it."""
        ctx = ctx_for(self.tmp)
        tasks = R.build_tasks(ctx)
        ts = {t.id: t for t in tasks}
        p1 = {i[len("stress/P/"):] for i in ts if re.match(r"stress/P/[^/]+/run/S", i)}
        p2 = {i[len("stress/P2/"):] for i in ts if re.match(r"stress/P2/[^/]+/run/S", i)}
        self.assertTrue(p1)
        self.assertEqual(p1, p2)
        self.assertEqual({i.rsplit("/", 1)[1] for i in ts if i.startswith("VP-C3/P2/run/")}, {"NQ_1h", "ES_5m", "GC_1h", "BTC_1h_last20000"})
        for i, t in ts.items():
            if re.match(r"(stress/P2|VP-C3/P2)/.*run/", i):
                self.assertNotIn(ctx.vars["HOOKED"], t.cmd, i)
                self.assertIn(ctx.pine, t.cmd, i)
                self.assertTrue(ctx.paths["PROBE2"] in t.cmd or "p2_apex" in t.cmd[t.cmd.index("--contract") + 1], i)
        for d in ("NQ_1h", "ES_5m", "GC_1h", "BTC_1h"):
            t = ts["VP-C3/data/compare/" + d]
            self.assertIn(t.cmd[t.cmd.index("--p2") + 1], ts["VP-C3/P2/run/" + (d + "_last20000" if d[0] == "B" else d)].outputs)
        parts = [t for i, t in ts.items() if i.startswith("plugin/parity/part/")]
        self.assertTrue(parts)
        read = {d for t in parts for d in list(t.after) + list(t.soft_after)}
        self.assertTrue({"stress/P2/" + x for x in p2} <= read)


class TestHoldAndRt(TmpMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.ts = {t.id: t for t in R.build_tasks(ctx_for(self.tmp))}
        self.s = load_suite()

    def test_pc_hold1_gates_p6s1(self):
        g = "VP-R3/PC-HOLD1/check/NQ_1h"
        self.assertTrue(self.ts[g].step)
        for i, t in self.ts.items():
            if i.startswith("VP-R3/P/check/"):
                self.assertIn(g, t.after, i)
        done = {d: {"id": d, "families": ["VP-R3"], "status": R.DONE, "step": True, "mode": "run"} for d in self.ts["VP-R3/P/check/ES_5m/250"].deps}
        done[g] = {"id": g, "families": ["VP-R3"], "status": R.FAIL, "reason": "not detected", "step": True, "mode": "run"}
        self.assertEqual(R.execute(ctx_for(self.tmp), self.ts["VP-R3/P/check/ES_5m/250"], done)["status"], R.NOT_RUN)

    def test_control_must_be_detected(self):
        rep = dump(os.path.join(self.tmp, "r.json"), {})
        log = write(os.path.join(self.tmp, "l"), "x\n")
        t = R.Task(id="x", family="VP-R3", eval={"kind": "control_detected", "report": rep})
        self.assertEqual([R.ev_control_detected(None, t, rc, log)[0] for rc in (0, 1, 2)], [R.PASS, R.FAIL, R.ERROR])

    def test_x_hold_registry(self):
        fam = {f["id"]: f for f in self.s["families"]}
        ac = {a["id"]: a for a in self.s["acs"]}
        self.assertIn("X-HOLD", ac["AC-7"]["families"])
        self.assertEqual(len([i for i in self.ts if i.startswith("X-HOLD/replay/")]), 8)
        self.assertEqual(len([i for i in self.ts if i.startswith("X-HOLD/causes/")]), 8)
        fast = self.ts["X-HOLD/run/1/FAST"].cmd
        self.assertEqual(json.loads(fast[fast.index("--inputs") + 1]), {"modeIn": "FAST"})
        for i in ("RT-21", "RT-22"):
            self.assertIn("report-only, non-blocking", fam[i]["title"])
            self.assertFalse([a["id"] for a in self.s["acs"] if i in a["families"]], i)

    def test_json_verdict(self):
        L = lambda x: write(os.path.join(self.tmp, "l"), x)
        t = R.Task(id="x", family="X-HOLD", eval={"kind": "json_verdict", "need_verdict": True})
        self.assertEqual(R.ev_json_verdict(None, t, 0, L('{"verdict": "PASS"}'))[0], R.PASS)
        self.assertEqual(R.ev_json_verdict(None, t, 0, L("nothing"))[0], R.FAIL)
        self.assertEqual(R.ev_json_verdict(None, t, 1, L('{"verdict": "FAIL"}'))[0], R.FAIL)
        self.assertEqual(R.ev_json_verdict(None, t, 2, L("usage"))[0], R.ERROR)

    def test_pinets_run_meta(self):
        t = R.Task(id="x", family="VP-R3", eval={"kind": "pinets_run", "result": os.path.join(self.tmp, "o.json"), "bars": "6271-1009"})
        ev = lambda m: (dump(t.eval["result"], {"meta": m}), R.ev_pinets_run(None, t, 0, None)[0])[1]
        ok = {"bars": 5262, "missing_timeframes": [], "unknown_tickers": []}
        self.assertEqual(ev(ok), R.DONE)
        self.assertEqual(ev(dict(ok, bars=5000)), R.ERROR)
        self.assertEqual(ev(dict(ok, missing_timeframes=["5"])), R.NOT_RUN)        # DEV-62
        self.assertEqual(ev({"bars": 5262}), R.ERROR)


class TestDev62(TmpMixin, unittest.TestCase):
    def test_missing_timeframe_reaches_every_reader(self):
        run, chk, ver, plug = (task(i, after=a, cmd=["x"]) for i, a in (("run", []), ("check", ["run"]), ("verdict", ["check"]), ("plugin/check_apex/apex", ["check"])))
        base = lambda t, st, **det: {"id": t.id, "families": ["RT60"], "status": st, "reason": "ok", "step": False, "mode": "run", "details": det}

        def go(missing, st=R.PASS):
            ctx, old = ctx_for(self.tmp), R.execute
            res = {"run": base(run, R.DONE, full_ok=True, missing_timeframes=missing), "check": base(chk, R.DONE), "verdict": base(ver, st),
                   plug.id: base(plug, R.PASS, families={"RT60": {"status": R.PASS}})}
            R.execute = lambda c, t, d, cached_only=False: None if cached_only else res[t.id]
            try:
                d = R.run_all(ctx, [run, chk, ver, plug], progress=False)
            finally:
                R.execute = old
            return d["verdict"]["status"], next(f["status"] for f in R.family_rows(ctx, d) if f["family"] == "RT60")
        self.assertEqual(go([]), (R.PASS, R.PASS))
        self.assertEqual(go(["30"]), (R.NOT_RUN, R.NOT_RUN))
        self.assertEqual(go(["30"], R.FAIL), (R.FAIL, R.FAIL))


class TestReports(TmpMixin, unittest.TestCase):
    def hdr(self):
        return {"runid": "r", "pine": {"sha256": "0" * 64}}

    def test_redteam_60_rows(self):
        mp = os.path.join(R.ROOT, "apex/APEX_TESTS/phase6/xassert/redteam_map.json")
        j = dump(os.path.join(self.tmp, "a.json"), {"redteam": [{"test": 2, "result": "PASS", "checks": []}, {"test": 3, "result": "FAIL", "checks": [{"id": "X-1", "status": "FAIL"}]},
                                                               {"test": 57, "result": "PASS", "checks": []}]})
        rows = RP.redteam_rows(mp, {"SUT-P": j, "SUT-R": None})
        self.assertEqual([r["test"] for r in rows], list(range(1, 61)))
        self.assertEqual([rows[n - 1]["SUT-P"][0] for n in (2, 3, 4, 57)], ["PASS", "FAIL", "NOT RUN", "NOT RUN"])
        self.assertEqual({r["SUT-R"][0] for r in rows}, {"NOT RUN"})
        p = os.path.join(self.tmp, "REDTEAM_60.md")
        self.assertEqual(RP.write_redteam(p, rows, self.hdr(), "DRY RUN")["SUT-P"], {"PASS": 1, "FAIL": 1, "NOT RUN": 58})
        self.assertEqual(sum(ln.startswith("| ") and ln.split("|")[1].strip().isdigit() for ln in read(p).splitlines()), 60)
        self.assertIn("redteam/3/SUT-P", [e["id"] for e in RP.failure_entries({}, rows)])

    def test_failures_keep_the_triage(self):
        res = {"VP-R1/x": {"id": "VP-R1/x", "families": ["VP-R1"], "status": R.FAIL, "stage": 3, "reason": "2 mismatches", "evidence": ["e.json"], "cmd": "node x"}}
        ent, p = RP.failure_entries(res), os.path.join(self.tmp, "FAILURES.md")
        self.assertEqual(list(RP.write_failures(p, ent, self.hdr())), ["VP-R1/x"])
        human = "\n### VP-R1/x\n- Root cause: SUT-P defect: wrong index\n- Fix: abc\n- Re-run: r2\n- Remaining limitation: none\n"
        write(p, read(p) + human)
        self.assertEqual(RP.write_failures(p, ent, self.hdr(), previous=read(p)), {})
        self.assertTrue(read(p).endswith(human))
        write(p, read(p).replace("- Fix: abc", "- Fix: TBD"))
        self.assertEqual(RP.write_failures(p, ent, self.hdr(), previous=read(p)), {"VP-R1/x": ["Fix"]})

    def test_family_not_pass_with_open_triage(self):
        ctx = ctx_for(self.tmp)
        ctx.header.update(self.hdr())
        ctx.paths["P6"] = os.path.join(self.tmp, "p6")
        os.makedirs(os.path.join(self.tmp, "p6", "xassert"))
        write(os.path.join(self.tmp, "p6", "xassert", "redteam_map.json"), read(os.path.join(R.ROOT, "apex/APEX_TESTS/phase6/xassert/redteam_map.json")))
        bad = {"q": {"id": "q", "families": ["VP-R1"], "status": R.FAIL, "stage": 3, "reason": "r", "evidence": []}}
        self.assertEqual(R.in_vp7_reports(ctx, None, bad)[0], R.NOT_RUN)
        self.assertEqual(R.in_vp7_reports(ctx, None, {})[0], R.PASS)
        self.assertTrue(all(os.path.isfile(os.path.join(ctx.outd, f)) for f in ("REDTEAM_60.md", "FAILURES.md")))
        self.assertFalse(os.path.exists(os.path.join(ctx.paths["P6"], "FAILURES.md")))    # published by a complete full run only


class TestPlanAndContract(TmpMixin, unittest.TestCase):
    def test_unknown_stays_unknown(self):
        tm = {"rates": {"pinets": {"ms_per_bar": [10.0, 20.0], "source": "s"}}, "fixed": {}}
        k, u = task("k", 1.0, cmd=["x"], cost={"rate": "pinets", "bars": 1000}), task("u", 1.0, cmd=["x"])
        self.assertEqual(PL.estimate(k, tm)[:2], (10.0, 20.0))
        self.assertIsNone(PL.estimate(u, tm))
        txt = PL.text(PL.plan([k, u], 2, 14.0, 6.0, tm))
        self.assertIn("unknown", txt)
        self.assertIn("u", txt.split("No recorded time (unknown):")[1])

    def test_every_rate_exists(self):
        tm = PL.load()
        for t in R.build_tasks(ctx_for(self.tmp)):
            if t.cost.get("rate"):
                self.assertIn(t.cost["rate"], tm["rates"], t.id)
        self.assertTrue(all(v.get("source") for v in list(tm["rates"].values()) + list(tm["fixed"])))

    def test_probe_resolution(self):
        ctx = ctx_for(self.tmp)
        p, note = R.resolve_probe(ctx, os.path.join(ctx.paths["STRESS"], "contracts", "apex.json"), json.loads(read(os.path.join(ctx.paths["STRESS"], "contracts", "apex.json"))).get("probe"))
        self.assertEqual(os.path.basename(p), "S20_t5_probe.pine")
        self.assertTrue(os.path.isfile(p))
        self.assertIsNone(R.resolve_probe(ctx, os.path.join(ctx.paths["STRESS"], "contracts", "apex.json"), "no_such_probe.pine")[0])

    def test_variant_titles_exist_in_the_release_candidate(self):
        ins = R.pine_inputs(read(RC))
        for v in load_suite()["stress"]["variants"]:
            if v.get("pine"):
                bad = R.resolve_overrides(v["pine"], ins)[2]
                self.assertFalse(bad, f"{v['id']}: {bad}")

    def test_harness_files_exist(self):
        s = load_suite()
        self.assertFalse([k for k, v in s["harness_files"].items() if not os.path.isfile(os.path.join(R.ROOT, v))])
        for k in ("apex.json", "S20_t5_probe.pine", "t5_hooks.py", "s4_cuts.py", "check_apex.py", "p6_guard.py", "p6_steps.py", "p6_plan.py", "p6_reports.py"):
            self.assertIn(k, s["harness_files"])

    def test_parity_merge_never_passes_a_missing_tag(self):
        man = dump(os.path.join(self.tmp, "m.json"), {"scenarios": [{"id": "S1"}]})
        part = dump(os.path.join(self.tmp, "p.json"), {"runs": [{"run": "t/S1", "x_par": "PASS", "vp_r7": {"verdict": "PASS"}}], "verdicts_identical": {"S1": True}, "notes": []})
        out, tool = os.path.join(self.tmp, "o.json"), os.path.join(R.ROOT, "apex/APEX_TESTS/phase6/parity/parity.py")

        def go(*x):
            r = subprocess.run([sys.executable, "-I", STEPS, "parity-merge", "--tool", tool, "--manifest", man, "--out", out, "--part", part, *x], capture_output=True, text=True)
            self.assertIn(r.returncode, (0, 1, 3), r.stderr)
            return json.loads(read(out))["families"]
        self.assertEqual({k: go()[k] for k in ("X-PAR", "VP-C4", "VP-R7")}, {"X-PAR": "PASS", "VP-C4": "PASS", "VP-R7": "PASS"})
        for x in (("--not-run", "V=why"), ("--part", os.path.join(self.tmp, "none.json"))):
            self.assertNotIn("PASS", go(*x).values())
        man2 = json.loads(read(man))
        dump(man, {"scenarios": man2["scenarios"] + [{"id": "S2"}]})
        self.assertNotEqual(go()["VP-C4"], "PASS")

    def test_parity_merge_under_r14(self):
        """The label obeys every rule a PASS obeys: a scenario or a tag that is not compared leaves INCOMPLETE."""
        p14, tool = "PASS under R-14", os.path.join(R.ROOT, "apex/APEX_TESTS/phase6/parity/parity.py")
        man, out = os.path.join(self.tmp, "m.json"), os.path.join(self.tmp, "o.json")
        part = dump(os.path.join(self.tmp, "p.json"), {"runs": [{"run": "t/S1", "x_par": p14, "vp_r7": {}}], "verdicts_identical": {"S1": True}, "notes": []})

        def go(ids, *x):
            dump(man, {"scenarios": [{"id": i} for i in ids]})
            r = subprocess.run([sys.executable, "-I", STEPS, "parity-merge", "--tool", tool, "--manifest", man, "--out", out, "--part", part, *x], capture_output=True, text=True)
            self.assertEqual(r.returncode, 3, r.stderr)
            f = json.loads(read(out))["families"]
            return f["X-PAR"], f["VP-C4"]
        self.assertEqual(go(["S1"]), (p14, p14))
        self.assertEqual(go(["S1", "S2"]), (p14, "INCOMPLETE"))
        self.assertEqual(go(["S1"], "--not-run", "V=why"), ("INCOMPLETE", "INCOMPLETE"))

    def test_the_r14_label_counts_and_keeps_its_name(self):
        """DEV-86: only parity's label with both counts passes; every other exit 3 reads NOT RUN as before."""
        ctx = ctx_for(self.tmp, pine=S11)
        p14, js = R.PASS_R14, os.path.join(self.tmp, "x.json")

        def row(fam, runs, rc=3, r14=("X-PAR", "VP-C4")):
            ev = {"json": dump(js, {"families": fam, "runs": runs})}
            t = task("plugin/parity", family=["VP-C4", "X-PAR"], eval=dict(ev, r14_families=list(r14)) if r14 else ev)
            st, why, det = R.ev_plugin(ctx, t, rc, None)
            fr = {f["family"]: f for f in R.family_rows(ctx, {"p": {"id": "plugin/parity", "families": t.families, "status": st, "step": False, "mode": "run", "details": det}})}
            return st, why, fr["X-PAR"], fr["VP-C4"]
        al = [{"alerts": {"n_common": 7, "n_equal_r14": 2}}, {"alerts": {"n_common": 1, "n_equal_r14": 1}}]
        st, why, x, c = row({"X-PAR": p14, "VP-C4": p14}, al)
        self.assertEqual((st, x["status"], c["status"]), (p14, p14, p14))
        for text in (why, x["why"]):
            self.assertIn("equal as printed: 8, equal under R-14: 3", text)
        st, _, x, c = row({"X-PAR": p14, "VP-C4": "INCOMPLETE"}, al)
        self.assertEqual((st, x["status"], c["status"]), (R.NOT_RUN, p14, R.NOT_RUN))
        self.assertEqual([y["status"] for y in row({"X-PAR": R.FAIL, "VP-C4": p14}, al, rc=1)[2:]], [R.FAIL, R.NOT_RUN])
        for case in ((dict.fromkeys(("X-PAR", "VP-C4"), p14), []), (dict.fromkeys(("X-PAR", "VP-C4"), "INCOMPLETE"), al), ({}, al),
                     (dict.fromkeys(("X-PAR", "VP-C4"), p14), al, 3, None), (dict.fromkeys(("X-PAR", "VP-C4"), "PASS under R-15"), al)):
            st, _, x, c = row(*case)
            self.assertEqual((st, x["status"], c["status"]), (R.NOT_RUN,) * 3, case)
        self.assertEqual(R._agg([R.PASS, p14]), p14)
        self.assertEqual(R._agg([R.NOT_RUN, p14]), R.NOT_RUN)
        fams = [{"family": f["id"], "status": R.PASS, "why": "w"} for f in ctx.suite["families"]]
        for f in fams:
            if f["family"] == "X-PAR":
                f.update(status=p14, why="counts 8 and 3")
        ac = {a["ac"]: a for a in R.ac_rows(ctx, fams)}["AC-3"]
        self.assertEqual(ac["status"], p14)
        self.assertIn("counts 8 and 3", ac["why"])

    def test_a_twin_change_drops_every_stored_twin_result(self):
        """DEV-92: the --resume key holds the content of SUT-R's files, so no older record dump or statistic can be reused."""
        ctx = ctx_for(self.tmp, pine=S11)
        ts = {t.id: t for t in R.build_tasks(ctx)}
        old = R._sha_memo

        def key(i, seen):
            deps = {d: {"key": key(d, seen)} for d in (ts[i].after or []) + (ts[i].soft_after or []) if d in ts}
            return seen.setdefault(i, R._cache_key(ctx, ts[i], ts[i].cmd or [], deps))

        want = [i for i in ts if i.startswith(("dumps/", "VP-R3/R/", "VP-C3/data/")) or i in ("plugin/vpd", "plugin/rt", "plugin/parity-datasets")]
        self.assertGreater(len(want), 40)
        a = {i: key(i, {}) for i in want[:2] + want[-8:]}
        R._sha_memo = lambda f: "other" if f.endswith("ref/sutr_sessions.py") else old(f)
        try:
            self.assertEqual([i for i in a if key(i, {}) == a[i]], [])
        finally:
            R._sha_memo = old

    def test_the_data_use_audit_guards_the_start(self):
        """DEV-96: VP-0b and the shard plan run `data_touch_audit.py check` themselves; a non-zero exit fails both."""
        sys.path.insert(0, os.path.join(HERE, "..", "..", "shard"))
        import plan as PLAN
        ctx, old = ctx_for(self.tmp, pine=S11), R.DATA_AUDIT
        t = {t.id: t for t in R.build_tasks(ctx)}["VP-0b/data-touch"]
        argv, sys.argv = sys.argv, ["plan.py", "--pine", S11]
        try:
            for rc, want in ((0, R.PASS), (1, R.FAIL)):
                R.DATA_AUDIT = os.path.join(self.tmp, f"audit{rc}.py")
                with open(R.DATA_AUDIT, "w") as f:
                    f.write(f"import sys; assert sys.argv[1:] == ['check']; print('last line'); sys.exit({rc})")
                st, why, _, _ = R.INTERNAL[t.internal](ctx, t, {})
                self.assertEqual((st, "last line" in why), (want, rc == 1))
            PLAN.R.DATA_AUDIT = R.DATA_AUDIT
            self.assertEqual(PLAN.main(), 1)
        finally:
            R.DATA_AUDIT = PLAN.R.DATA_AUDIT = old
            sys.argv = argv

    def test_dataset_parity_roll_up(self):
        """DEV-87: VP-C3 and VP-R7 from the dataset runs. Drawings are not exported there, so X-PAR can fail but never pass."""
        tool, out = os.path.join(R.ROOT, "apex/APEX_TESTS/phase6/parity/parity.py"), os.path.join(self.tmp, "o.json")
        ds = ("NQ_1h", "ES_5m", "GC_1h", "BTC_1h")

        def go(r7, m17=None, xpar=None, stress="INCOMPLETE", drop=(), more=None, rid="a", control=None):
            if more:                                                             # a further pair, or none
                dump(os.path.join(self.tmp, "more.json"), {"runs": [{"dataset": "SYN", "x_par": "FAIL" if more == "FAIL" else "INCOMPLETE", "alerts": {},
                                                                      "vp_r7": {}, "series": [{"id": "a", "module": "M17", "verdict": more}]}]})
            for d in ds:
                f = os.path.join(self.tmp, d + ".json")
                dump(f, {"runs": [{"dataset": d, "x_par": (xpar or {}).get(d, "INCOMPLETE"), "vp_r7": {"verdict": r7.get(d, "INCOMPLETE")}, "alerts": {},
                                   "series": [{"id": rid, "module": "M17", "vp_c3": rid == "a", "verdict": (m17 or {}).get(d, "PASS")}]}]})
                if d in drop:
                    os.remove(f)
            s = dump(os.path.join(self.tmp, "s.json"), {"runs": [{"vp_r7": {"verdict": stress}}]})
            if control:
                dump(os.path.join(self.tmp, "ctl.json"), control)
            r = subprocess.run([sys.executable, "-I", STEPS, "parity-datasets", "--tool", tool, "--stress", s, "--r7", "NQ_1h", "--r7", "BTC_1h", "--out", out]
                               + (["--extra", os.path.join(self.tmp, "more.json")] if more else [])
                               + (["--controls", os.path.join(self.tmp, "ctl.json"), "--script", S11] if control else []) + [y for d in ds for y in ("--report", os.path.join(self.tmp, d + ".json"))], capture_output=True, text=True)
            f = json.loads(read(out))["families"]
            return (r.returncode,) + tuple(x["status"] if isinstance(x, dict) else x for x in (f["VP-C3"], f["VP-R7"], f["X-PAR"]))
        ok = {"NQ_1h": "PASS", "BTC_1h": "PASS"}
        self.assertEqual(go(ok), (0, "PASS", "PASS", "REPORTED"))
        self.assertEqual(go({"NQ_1h": "PASS"})[:3], (3, "PASS", "INCOMPLETE"))
        self.assertEqual(go(dict(ok, GC_1h="FAIL"))[:3], (1, "PASS", "FAIL"))
        self.assertEqual(go(ok, stress="FAIL")[2], "FAIL")
        self.assertEqual(go(ok, m17={"GC_1h": "FAIL"})[:2], (1, "FAIL"))
        self.assertEqual(go(ok, m17={"GC_1h": "NOT RUN"})[:2], (3, "NOT RUN"))
        self.assertEqual(go(ok, xpar={"ES_5m": "FAIL"}), (1, "PASS", "PASS", "FAIL"))
        self.assertNotIn("PASS", go(ok, drop=("ES_5m",)))
        idle = {d: "NOT EXERCISED" for d in ds}                                  # DEV-92: agreement without a value anywhere is no pass
        self.assertEqual(go(ok, m17=idle), (3, "INCOMPLETE", "PASS", "INCOMPLETE"))
        self.assertIn("NOT EXERCISED on any pair: a", json.loads(read(out))["families"]["VP-C3"]["reason"])
        self.assertEqual(go(ok, m17=idle, more="PASS"), (0, "PASS", "PASS", "REPORTED"))           # one pair with a value is enough
        self.assertEqual(go(ok, more="FAIL"), (1, "FAIL", "PASS", "FAIL"))                          # and one difference fails
        self.assertEqual(go(ok, m17=dict(idle, GC_1h="PASS")), (0, "PASS", "PASS", "REPORTED"))
        sha = R._sha_memo(S11)                                                    # DEV-93: 0 = 0 of an assertion counter needs its planted fault
        ctl = lambda sha=sha, u=0, p=3, i="invHits": {"script_sha256": sha, "counters": {i: {"fault": "x", "unmodified": u, "planted": p}}}      # noqa: E731
        for i, c, want in (("invHits", None, "INCOMPLETE"), ("invHits", ctl(), "REPORTED"), ("invHits", ctl(sha="0" * 64), "INCOMPLETE"), ("invHits", ctl(p=0), "INCOMPLETE"),
                           ("invHits", ctl(p=None), "INCOMPLETE"), ("invHits", ctl(u=1), "INCOMPLETE"), ("unit", ctl(i="unit"), "INCOMPLETE")):
            self.assertEqual(go(ok, m17=idle, rid=i, control=c)[3], want, (i, c))
        self.assertIn("counted 3", (go(ok, m17=idle, rid="invHits", control=ctl()), json.loads(read(out))["by_control"]["invHits"])[1])
        det = {"families": {"X-PAR": {"status": "REPORTED"}, "VP-C3": "PASS", "VP-R7": "PASS"}}
        rows = {"d": {"id": "plugin/parity-datasets", "families": ["VP-C3", "VP-R7", "X-PAR"], "status": R.PASS, "step": False, "mode": "run", "details": det}}
        fr = {f["family"]: f["status"] for f in R.family_rows(ctx_for(self.tmp, pine=S11), rows)}
        self.assertEqual((fr["VP-C3"], fr["X-PAR"]), (R.PASS, R.NOT_BUILT))            # it adds nothing to X-PAR


class TestDryPlan(TmpMixin, unittest.TestCase):
    def test_no_new_task_reads_real_data_in_a_dry_run(self):
        ctx = ctx_for(self.tmp, dry=True)
        for t in R.build_tasks(ctx):
            if t.dry_mode == "plumb" and t.dry_cmd:
                self.assertFalse(R._touches_real(ctx, t.dry_cmd, t.cwd), t.id)
            if t.dry_mode == "run" and t.cmd:
                self.assertFalse(R._touches_real(ctx, t.cmd, t.cwd), t.id)


if __name__ == "__main__":
    unittest.main(verbosity=1)
