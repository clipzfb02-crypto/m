#!/usr/bin/env python3
"""Acceptance tests for the Phase 6 runner (p6_run.py + suite.json), gap G1 of P6_READINESS.md.

Run from the repo root:  python -I apex/APEX_TESTS/phase6/runner/tests/test_runner.py
Standard library only. Nothing here reads the real data lab or runs PineTS; temporary output goes to a temp dir.

What is checked (task G1):
  1. the registry covers every VP family, including the DEV-56 out-of-scope list (ids typed here independently);
  2. OUT OF SCOPE (and USER / NOT RUN scopes) never become PASS, even when every test reports PASS;
  3. a missing plug-in gives NOT BUILT, and NOT BUILT is never a pass;
  4. a header hash mismatch aborts (exit 3, ABORT.txt, no RESULTS);
  plus unit checks of the evaluators and helpers the verdicts depend on.
"""
import argparse
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RUNNER = os.path.dirname(HERE)
sys.path.insert(0, RUNNER)
import p6_run as R  # noqa: E402

ROOT = R.ROOT
S11 = os.path.join(ROOT, "apex", "APEX_TESTS", "phase5", "snapshots", "S11.pine")

# Typed independently of suite.json: the VP families (VALIDATION_PLAN §3.0-§7 as restated by DEV-54/55/56) ...
IN_SCOPE = {
    "VP-0a", "VP-0b", "VP-0c", "VP-0d", "VP-0e",                      # §3.0 pre-flight
    "VP-C1", "VP-C2", "VP-C3", "VP-C4", "VP-C5",                      # §3.1 correctness
    "VP-R1", "VP-R2", "VP-R3", "VP-R4", "VP-R5", "VP-R6", "VP-R7",    # §3.2 repaint
    "VP-H1", "VP-H2", "VP-H3", "VP-H4", "VP-H5",                      # §3.3 honesty
    "P6-P1", "P6-F1", "VP-D1", "VP-D4",                               # §3.4-§3.6 (DOL-only restatement)
    "S3.7-FORECAST", "S4.1-RUNS", "S4.2-X", "X-HOLD", "X-PAR", "RT60", "RT-1..7", "RT-21", "RT-22",
    "S5-PROTECT", "S7-OUTPUTS", "AC-8-BUDGETS",
}
# ... and DEV-56's out-of-scope list.
DEV56_OOS = {
    "P6-M1", "P6-M2", "P6-M3", "P6-B1", "S3.4-NOTATION-O7", "VP-D8", "VP-D11",
    "X-RARE", "X-PERM", "X-SCEN", "X-CONF", "X-REGIME", "X-NEUTRAL",
    "V-COST", "V-COST0", "V-STRESS", "S3.7-TRADE", "S4-MARKER-CLAUSES", "S6.2-MARKER-LINES",
    "S5-ITEMS-9-10", "S8-AI-V", "S9-ROWS", "DEV-49-MARKER",
}
USER_FAMS = {"P6-R1", "S6.3-USER"}
OOS_ACS = {"AC-9", "AC-10", "AC-14"}
BLOCKING_ACS = {"PRE", "AC-1", "AC-2", "AC-3", "AC-4", "AC-5", "AC-6", "AC-7", "AC-8", "AC-11", "AC-12", "AC-15"}


def load_suite():
    return R.load_json(R.SUITE_PATH)


def make_ctx(suite, out, dry=False, pine=S11):
    a = argparse.Namespace(pine=pine, out=out, dry_run=dry, only=None, jobs=1, resume=False, suite=None, list=False)
    return R.Ctx(a, suite)


def all_pass_results(suite):
    """A results dict in which one fake test per family (every scope) reports PASS."""
    res = {}
    for f in suite["families"]:
        tid = f"fake/{f['id']}"
        res[tid] = {"id": tid, "families": [f["id"]], "status": R.PASS, "step": False, "mode": "run", "details": {}}
    return res


class TmpMixin:
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="p6run_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestRegistry(unittest.TestCase):
    def setUp(self):
        self.s = load_suite()
        self.fam = {f["id"]: f for f in self.s["families"]}

    def test_every_vp_family_registered(self):
        missing = (IN_SCOPE | DEV56_OOS | USER_FAMS) - set(self.fam)
        self.assertFalse(missing, f"families missing from suite.json: {sorted(missing)}")

    def test_scopes(self):
        for fid in IN_SCOPE:
            self.assertEqual(self.fam[fid]["scope"], "IN", fid)
        for fid in DEV56_OOS:
            self.assertTrue(self.fam[fid]["scope"].startswith("OUT OF SCOPE (DEV-56)"), fid)
        for fid in USER_FAMS:
            self.assertEqual(self.fam[fid]["scope"], "USER", fid)
        for f in self.s["families"]:
            sc = f["scope"]
            self.assertTrue(sc in ("IN", "USER") or sc.startswith("OUT OF SCOPE (DEV-56)") or sc.startswith("NOT RUN ("),
                            f"{f['id']}: bad scope {sc!r}")
            self.assertTrue(f.get("vp"), f"{f['id']}: no VP reference")
            self.assertIn("title", f)

    def test_acs(self):
        acs = {a["id"]: a for a in self.s["acs"]}
        for a in BLOCKING_ACS:
            self.assertIn(a, acs)
            self.assertTrue(acs[a].get("blocking"), a)
            self.assertEqual(acs[a].get("scope", "IN"), "IN", a)
        for a in OOS_ACS:
            self.assertTrue(acs[a]["scope"].startswith("OUT OF SCOPE"), a)
        self.assertEqual(acs["AC-16"]["scope"], "USER")
        for a in acs.values():
            for f in a["families"]:
                self.assertIn(f, self.fam, f"{a['id']} names unknown family {f}")

    def test_every_in_scope_family_has_a_task(self):
        tmp = tempfile.mkdtemp(prefix="p6run_reg_")
        try:
            ctx = make_ctx(self.s, tmp, dry=False)
            R.build_header(ctx)
            tasks = R.build_tasks(ctx)
            covered = {f for t in tasks for f in t.families}
            no_task = {f["id"] for f in self.s["families"] if f["scope"] == "IN"} - covered
            self.assertFalse(no_task, f"IN families with no task, plug-in or NOT BUILT placeholder: {sorted(no_task)}")
            for t in tasks:     # no OUT OF SCOPE family is ever run
                for f in t.families:
                    self.assertFalse(self.fam[f]["scope"].startswith("OUT OF SCOPE"), f"{t.id} runs OOS family {f}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestNeverPass(TmpMixin, unittest.TestCase):
    def test_oos_user_notrun_never_pass(self):
        s = load_suite()
        ctx = make_ctx(s, self.tmp, dry=False)
        fam = R.family_rows(ctx, all_pass_results(s))
        by = {r["family"]: r for r in fam}
        for f in s["families"]:
            st = by[f["id"]]["status"]
            if f["scope"] == "IN":
                self.assertEqual(st, R.PASS, f["id"])
            else:
                self.assertNotIn(st, R.PASSING, f"{f['id']} ({f['scope']}) became {st}")
                if f["scope"].startswith("OUT OF SCOPE"):
                    self.assertEqual(st, R.OOS)
        acs = R.ac_rows(ctx, fam)
        for a in acs:
            if a["scope"] != "IN":
                self.assertNotEqual(a["status"], R.PASS, a["ac"])
                self.assertFalse(a["blocking"], a["ac"])
        self.assertEqual({a["ac"]: a["status"] for a in acs if a["ac"] in OOS_ACS}, {a: R.OOS for a in OOS_ACS})
        self.assertEqual(R.exit_code(ctx, acs), R.EXIT_OK)   # every in-scope family PASS -> exit 0

    def test_one_not_built_blocks(self):
        s = load_suite()
        ctx = make_ctx(s, self.tmp, dry=False)
        res = all_pass_results(s)
        res["fake/VP-R3"]["status"] = R.NOT_BUILT
        acs = R.ac_rows(ctx, R.family_rows(ctx, res))
        bad = [a for a in acs if "VP-R3" in a["families"]]
        self.assertTrue(bad)
        for a in bad:
            self.assertNotEqual(a["status"], R.PASS, a["ac"])
        self.assertEqual(R.exit_code(ctx, acs), R.EXIT_NOT_PASSED)

    def test_preflight_gates_everything(self):
        s = load_suite()
        ctx = make_ctx(s, self.tmp, dry=False)
        res = all_pass_results(s)
        res["fake/VP-0c"]["status"] = R.FAIL
        acs = {a["ac"]: a for a in R.ac_rows(ctx, R.family_rows(ctx, res))}
        for a in BLOCKING_ACS:
            self.assertNotEqual(acs[a]["status"], R.PASS, a)

    def test_dry_run_never_passes(self):
        s = load_suite()
        ctx = make_ctx(s, self.tmp, dry=True)
        res = all_pass_results(s)
        fam = R.family_rows(ctx, res)
        self.assertFalse([r for r in fam if r["status"] in R.PASSING])
        acs = R.ac_rows(ctx, fam)
        self.assertFalse([a for a in acs if a["status"] == R.PASS])
        self.assertEqual(R.exit_code(ctx, acs), R.EXIT_DRY)
        for r in fam:                                        # every family and test verdict is labelled
            if r["scope"] == "IN":
                self.assertTrue(r["status"].startswith(R.DRY), r)
        for st in (R.PASS, R.FAIL, R.NOT_BUILT, R.NOT_RUN, R.ERROR, R.DONE, "NOT RUN (x)"):
            self.assertTrue(R._show({"status": st, "mode": "run"}, True).startswith(R.DRY), st)
            self.assertTrue(R._show({"status": st, "mode": "preset"}, True).startswith(R.DRY), st)

    def test_only_unselected_family_not_run_not_pass(self):
        s = load_suite()
        a = argparse.Namespace(pine=S11, out=self.tmp, dry_run=False, only="VP-C1", jobs=1, resume=False, suite=None,
                               list=False)
        ctx = R.Ctx(a, s)
        tasks = R.build_tasks(ctx)
        self.assertIn("VP-R1", ctx.registered)
        self.assertFalse([t for t in tasks if "VP-R1" in t.families and t.stage != 0])
        res = {"fake/VP-C1": {"id": "fake/VP-C1", "families": ["VP-C1"], "status": R.PASS, "step": False,
                              "mode": "run", "details": {}}}
        fam = {r["family"]: r for r in R.family_rows(ctx, res)}
        self.assertEqual(fam["VP-C1"]["status"], R.PASS)
        self.assertTrue(fam["VP-R1"]["status"].startswith(R.NOT_RUN), fam["VP-R1"])
        self.assertIn("--only", fam["VP-R1"]["status"])
        # an unselected family whose rows ran only as dependencies (VP-C1 lint/validate for VP-R5) is never PASS
        a2 = argparse.Namespace(pine=S11, out=self.tmp, dry_run=False, only="VP-R5", jobs=1, resume=False, suite=None, list=False)
        ctx2 = R.Ctx(a2, s)
        R.build_tasks(ctx2)
        res2 = {"VP-C1/lint-all": {"id": "VP-C1/lint-all", "families": ["VP-C1"], "status": R.PASS, "step": False, "mode": "run"},
                "VP-R5/lints": {"id": "VP-R5/lints", "families": ["VP-R5"], "status": R.PASS, "step": False, "mode": "run"}}
        fam2 = {r["family"]: r for r in R.family_rows(ctx2, res2)}
        self.assertTrue(fam2["VP-C1"]["status"].startswith(R.NOT_RUN), fam2["VP-C1"])
        self.assertEqual(fam2["VP-R5"]["status"], R.PASS)
        acs = R.ac_rows(ctx, list(fam.values()))
        self.assertFalse([x for x in acs if x["status"] == R.PASS and x["ac"] != "PRE"])
        self.assertEqual(R.exit_code(ctx, acs), R.EXIT_NOT_PASSED)

    def test_longest_first_scheduling_keeps_dependencies(self):
        s = load_suite()
        ctx = make_ctx(s, self.tmp, dry=True)
        order = []
        real_exec = R.execute

        def fake(ctx_, t, done):
            for d in t.deps:
                self.assertIn(d, done, f"{t.id} started before {d}")
            order.append(t.id)
            return {"id": t.id, "families": t.families, "status": R.DONE, "step": False, "mode": "run"}
        tasks = [R.Task(id="VP-C1/a", family="VP-C1", stage=2), R.Task(id="stress/P/default/run", family="S4.1-RUNS", stage=4),
                 R.Task(id="stress/P/default/check", family="S4.1-RUNS", stage=4, after=["stress/P/default/run"]),
                 R.Task(id="VP-R1/x", family="VP-R1", stage=3)]
        R.execute = fake
        try:
            ctx.jobs = 1
            R.run_all(ctx, tasks, progress=False)
        finally:
            R.execute = real_exec
        self.assertEqual(order[0], "stress/P/default/run")          # the critical path starts first
        self.assertLess(order.index("stress/P/default/run"), order.index("stress/P/default/check"))
        self.assertEqual(sorted(order), sorted(t.id for t in tasks))
        ready = [tasks[0], tasks[1], tasks[3]]                      # jobs 2: one worker stays free for short tasks
        self.assertEqual([t.id for t in R.pick_tasks(ready, [], 2, {})], ["stress/P/default/run", "VP-C1/a"])
        self.assertEqual([t.id for t in R.pick_tasks(ready, [], 4, {})],
                         ["stress/P/default/run", "VP-R1/x", "VP-C1/a"])
        self.assertEqual([t.id for t in R.pick_tasks([tasks[3]], [tasks[1]], 2, {})], ["VP-R1/x"])  # no short waits
        self.assertEqual(R.pick_tasks(ready, [tasks[1], tasks[3]], 2, {}), [])                   # no free worker
        self.assertEqual([t.id for t in R.pick_tasks(ready, [], 1, {"VP-C1/a": 900.0})], ["VP-C1/a"])  # history wins
        mid = R.Task(id="stress/P/V-H5/run", family="S4.1-RUNS", stage=4)                       # 50 s by history
        got = R.pick_tasks([mid, tasks[0], tasks[3], tasks[1]], [], 2, {"stress/P/V-H5/run": 50.0})
        self.assertEqual([t.id for t in got], ["stress/P/default/run", "VP-C1/a"])  # kept worker: shortest first

    def test_plugin_cannot_pass_oos_family(self):
        s = load_suite()
        ctx = make_ctx(s, self.tmp, dry=False)
        res = {"plugin/x": {"id": "plugin/x", "families": ["X-RARE", "V-COST"], "status": R.PASS, "step": False,
                            "mode": "run", "details": {"families": {"X-RARE": R.PASS, "V-COST": R.PASS}}}}
        by = {r["family"]: r["status"] for r in R.family_rows(ctx, res)}
        self.assertEqual(by["X-RARE"], R.OOS)
        self.assertEqual(by["V-COST"], R.OOS)


class TestPlugins(TmpMixin, unittest.TestCase):
    def _suite_with(self, entry, cmd=None):
        s = load_suite()
        s["plugins"] = [{"id": "fakeplug", "gap": "GX", "entry": [entry], "families": ["VP-D1", "VP-D4"],
                         "cmd": cmd or ["{PY}", "-I", "{entry}", "--out", "{OUTD}/plugins/fakeplug.json"]}]
        return s

    def test_missing_plugin_not_built(self):
        s = self._suite_with(os.path.join(self.tmp, "nope", "run_nope.py"))
        ctx = make_ctx(s, self.tmp, dry=False)
        tasks = R.build_plugin_tasks(ctx, [])
        self.assertEqual(sorted(t.id for t in tasks), ["plugin/fakeplug/VP-D1", "plugin/fakeplug/VP-D4"])
        res = {t.id: R.execute(ctx, t, {}) for t in tasks}
        for r in res.values():
            self.assertEqual(r["status"], R.NOT_BUILT)
            self.assertIn("absent", r["reason"])
        by = {r["family"]: r["status"] for r in R.family_rows(ctx, res)}
        self.assertEqual(by["VP-D1"], R.NOT_BUILT)
        self.assertEqual(by["VP-D4"], R.NOT_BUILT)
        acs = R.ac_rows(ctx, R.family_rows(ctx, dict(all_pass_results(s), **{
            k: v for k, v in res.items()})))
        self.assertTrue(any(a["status"] != R.PASS for a in acs if "VP-D1" in a["families"]))

    def test_shipped_suite_missing_plugins_not_built(self):
        s = load_suite()
        ctx = make_ctx(s, self.tmp, dry=False)
        for t in R.build_plugin_tasks(ctx, []):
            p = next(p for p in s["plugins"] if t.id.startswith(f"plugin/{p['id']}"))
            present = any(os.path.isfile(R.fmt(e, ctx.vars)) for e in p["entry"])
            if not present:
                self.assertEqual(t.preset[0], R.NOT_BUILT, t.id)

    def test_present_plugin_maps_families(self):
        plug = os.path.join(self.tmp, "plug.py")
        with open(plug, "w") as f:
            f.write("import json,sys\nout=sys.argv[sys.argv.index('--out')+1]\n"
                    "json.dump({'families':{'VP-D1':'PASS','VP-D4':'NOT RUN'}},open(out,'w'))\nsys.exit(0)\n")
        s = self._suite_with(plug)
        ctx = make_ctx(s, self.tmp, dry=False)
        os.makedirs(os.path.join(ctx.outd, "plugins"), exist_ok=True)
        ctx.header = {"data": {}, "data_declared_not_used": []}
        (t,) = R.build_plugin_tasks(ctx, [])
        r = R.execute(ctx, t, {})
        self.assertEqual(r["status"], R.PASS, r)
        by = {x["family"]: x["status"] for x in R.family_rows(ctx, {t.id: r})}
        self.assertEqual(by["VP-D1"], R.PASS)
        self.assertEqual(by["VP-D4"], R.NOT_RUN)


class TestHeaderAbort(TmpMixin, unittest.TestCase):
    def test_vp_hash_mismatch_aborts(self):
        s = load_suite()
        s["vp"]["sha256"] = "0" * 64
        sp = os.path.join(self.tmp, "suite.json")
        with open(sp, "w") as f:
            json.dump(s, f)
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            rc = R.main(["--pine", S11, "--out", self.tmp, "--suite", sp, "--dry-run"])
        self.assertEqual(rc, R.EXIT_ABORT)
        self.assertIn("ABORT", err.getvalue())
        runs = os.path.join(self.tmp, "runner")
        (d,) = [x for x in os.listdir(runs) if not x.startswith(".")]       # .lock is the run lock
        self.assertTrue(os.path.isfile(os.path.join(runs, d, "ABORT.txt")))
        self.assertFalse(os.path.exists(os.path.join(runs, d, "RESULTS.json")))
        self.assertFalse(os.path.exists(os.path.join(runs, d, "RESULTS.md")))

    def test_build_header_raises(self):
        s = load_suite()
        s["vp"]["sha256"] = "f" * 64
        ctx = make_ctx(s, self.tmp, dry=True)
        with self.assertRaises(R.Abort):
            R.build_header(ctx)

    def test_frozen_hash_matches(self):
        s = load_suite()
        self.assertEqual(s["vp"]["sha256"], "95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3")
        ctx = make_ctx(s, self.tmp, dry=True)
        R.build_header(ctx)
        h = ctx.header
        for k in ("vp", "git", "pine", "harness", "node", "pinets", "data"):
            self.assertIn(k, h)
        self.assertTrue(h["vp"]["match"])
        self.assertEqual(h["pine"]["sha256"], R.sha256_file(S11))
        self.assertTrue(all(len(x["sha256"] or "") == 64 for x in h["harness"].values()))


class TestEvaluators(TmpMixin, unittest.TestCase):
    def _t(self, **ev):
        return R.Task(id="x", family="VP-C1", stage=2, eval=ev)

    def _log(self, text):
        p = os.path.join(self.tmp, "log.txt")
        with open(p, "w") as f:
            f.write(text)
        return p

    def test_lint_parse(self):
        log = self._log("  L-PCT    BLOCK     0 finding(s)  pass\n  L-TAG    BLOCK     9 finding(s)  FAIL\n")
        st, why, _ = R.ev_lint(None, self._t(lints=["L-PCT"]), 1, log)
        self.assertEqual(st, R.PASS)
        st, why, _ = R.ev_lint(None, self._t(lints=["L-PCT", "L-TAG"]), 1, log)
        self.assertEqual(st, R.FAIL)
        st, _, _ = R.ev_lint(None, self._t(lints=["L-NEW"]), 1, log)
        self.assertEqual(st, R.ERROR)            # a lint that is not reported is never a pass
        st, _, _ = R.ev_lint(None, self._t(lints=["L-PCT"]), 2, self._log("usage"))
        self.assertEqual(st, R.ERROR)

    def _sp(self, rep, **ev):
        p = os.path.join(self.tmp, "sp.json")
        with open(p, "w") as f:
            json.dump(rep, f)
        return R.ev_start_point(None, self._t(report=p, **ev), 0, None)

    def test_start_point(self):
        two = {"pre_results": {"status": "PASS", "failed": [], "not_run": []}}
        self.assertEqual(self._sp({"verdict": "PASS", **two})[0], R.PASS)
        self.assertEqual(self._sp({"verdict": "PASS"})[0], R.NOT_RUN)                      # DEV-66: both readings or no pass
        self.assertEqual(self._sp({"verdict": "FAIL", "failed": ["K1"]})[0], R.FAIL)
        k4 = {"verdict": "INCOMPLETE", "incomplete": ["K4 identity NOT RUN: no prior static"], "pre_results": {"status": "NOT RUN"}}
        self.assertEqual(self._sp(k4, k4_required="False")[0], R.PASS_K4)
        self.assertEqual(self._sp(k4, k4_required="True")[0], R.NOT_RUN)     # BTC 1h: K4 must pass (DEV-54)
        other = {"verdict": "INCOMPLETE", "incomplete": ["K4 identity NOT RUN", "K2 window short"]}
        self.assertEqual(self._sp(other)[0], R.NOT_RUN)

    def test_start_point_missing_fields_not_built(self):
        log = self._log("# cmd\nstart_point_check: input error: missing record fields earlier:stop, later:stop\n")
        st, why, _ = R.ev_start_point(None, self._t(report=os.path.join(self.tmp, "none.json")), 2, log)
        self.assertEqual(st, R.NOT_BUILT)
        st, _, _ = R.ev_start_point(None, self._t(report=os.path.join(self.tmp, "none.json")), 2, self._log("boom\n"))
        self.assertEqual(st, R.ERROR)

    def test_r10_controls(self):
        p = os.path.join(self.tmp, "summary.json")
        ev = {"summary": p, "expect": {"leakD": ["C6_repaint", "C7_realtime"]}, "clean": ["cleanD"]}

        def run(results):
            with open(p, "w") as f:
                json.dump({"results": results}, f)
            return R.ev_r10_controls(None, self._t(**ev), 0, None)[0]

        def c7(*parity, early=(), n=None):
            """A C7 FAIL entry as check_stress.c7_realtime writes it: names stand in text, "flicker" lists every live plot."""
            ex = [f"bar {800 + i}: {p}: hist 1 vs live-confirmed 2" for i, p in enumerate(parity)]
            return {"status": "FAIL", "emulation_valid": True, "parity_mismatches": len(ex) if n is None else n, "parity_examples": ex[:6],
                    "confirmed_events_on_unconfirmed_ticks": len(early), "early_examples": [f"bar 800 seq 3: {p}" for p in early][:6],
                    "flicker": {"800": {"cleanD": {"changes": 0, "values": [1]}, "devD": {"changes": 1, "values": [1]}}}}
        c6 = {"status": "FAIL", "per_plot": {"leakD": 3}}
        self.assertEqual(run({"S01": {"C6_repaint": c6, "C7_realtime": {"status": "n/a"}}}), R.NOT_RUN)
        self.assertEqual(run({"S01": {"C6_repaint": c6}, "S47": {"C7_realtime": c7("leakD")}}), R.PASS)
        self.assertEqual(run({"S01": {"C6_repaint": {"status": "PASS"}}, "S47": {"C7_realtime": c7("leakD")}}), R.FAIL)
        self.assertEqual(run({"S01": {"C6_repaint": {"status": "FAIL", "per_plot": {"leakD": 1, "cleanD": 2}}},
                              "S47": {"C7_realtime": c7("leakD")}}), R.FAIL)

        # what only the real S47 shows (VALIDATION_PLAN DEV-105): the names stand inside text, and the list can be cut short
        self.assertEqual(run({"S01": {"C6_repaint": c6}, "S47": {"C7_realtime": c7("lastDep")}}), R.FAIL)
        self.assertEqual(run({"S01": {"C6_repaint": c6}, "S47": {"C7_realtime": c7("leakD", "cleanD")}}), R.FAIL)
        self.assertEqual(run({"S01": {"C6_repaint": c6}, "S47": {"C7_realtime": c7("leakD", n=9)}}), R.ERROR)
        self.assertEqual(run({"S01": {"C6_repaint": c6}, "S47": {"C7_realtime": c7("leakD", early=["evUnconf"] * 28)}}), R.PASS)
        self.assertEqual(R._flagged({"results": {"S47": {"C7_realtime": c7("leakD", early=["evUnconf"])}}}, "C7_realtime"),
                         {"leakD": {"S47"}, "evUnconf": {"S47"}})

        def devsig(entry):
            with open(p, "w") as f:
                json.dump({"results": {"S47": {"C7_realtime": entry}}}, f)
            return R.ev_r10_devsig(None, self._t(summary=p, plot="devD", check="C7_realtime"), 0, None)[0]
        self.assertEqual([devsig(c7("leakD")), devsig(c7("leakD", "devD")), devsig(c7("leakD", n=9))], [R.PASS, R.FAIL, R.ERROR])
        for name in ("r10_planted", "r10_planted_devsig"):             # the reader's assumption on the second kind of example
            with open(os.path.join(R.ROOT, "apex/validation/stress/contracts", name + ".json")) as f:
                self.assertEqual(json.load(f)["confirmed_events"], ["evUnconf"])

    def test_combine(self):
        self.assertEqual(R._combine([R.PASS, "NOT APPLICABLE"])[0], R.PASS)
        self.assertEqual(R._combine([R.PASS, "PARTIAL"])[0], R.NOT_RUN)
        self.assertEqual(R._combine([R.PASS, R.FAIL])[0], R.FAIL)
        self.assertEqual(R._combine(["OUT OF SCOPE"])[0], R.NOT_RUN)
        self.assertEqual(R._combine(["NOT APPLICABLE"])[0], R.NOT_RUN)
        self.assertEqual(R._combine([])[0], R.NOT_RUN)

    def test_check_apex_eval(self):
        p = os.path.join(self.tmp, "ca.json")
        with open(p, "w") as f:
            json.dump({"verdicts": {"apex_py": {"S01": {"X-CAPS": {"status": "PASS"}, "X-DOL": {"status": "PARTIAL"},
                                                        "VP-H2": {"status": "PASS"}, "X-RARE": {"status": "OUT OF SCOPE"}}}},
                       "runlevel": {"apex_py": {"X-SCALE": {"status": "PASS"}}}, "redteam": [{"result": "INCOMPLETE"}]}, f)
        t = R.Task(id="plugin/check_apex/apex_py", families=["VP-H2", "S4.2-X", "AC-8-BUDGETS", "RT60", "VP-H3"], stage=6,
                   eval={"json": p, "family_keys": {"VP-H2": ["VP-H2"], "S4.2-X": ["X-*"], "AC-8-BUDGETS": ["X-CAPS"],
                                                    "RT60": ["redteam"], "VP-H3": ["VP-H3"]}})
        st, _, det = R.ev_check_apex(None, t, 0, None)
        f = det["families"]
        self.assertEqual(f["VP-H2"]["status"], R.PASS)
        self.assertEqual(f["AC-8-BUDGETS"]["status"], R.PASS)
        self.assertEqual(f["S4.2-X"]["status"], R.NOT_RUN)       # PARTIAL is not a pass
        self.assertEqual(f["RT60"]["status"], R.NOT_RUN)
        self.assertEqual(f["VP-H3"]["status"], R.NOT_RUN)        # no verdict reported
        self.assertNotEqual(st, R.PASS)
        st, _, _ = R.ev_check_apex(None, t, 1, None)
        self.assertEqual(st, R.FAIL)

    def test_check_apex_leaves_x_par_to_parity(self):
        """DEV-102 c: check_apex.py's X-PAR does not decide S4.2-X; every other FAIL still does, alone or beside it."""
        def run(**x):
            p = os.path.join(self.tmp, "cx.json")
            with open(p, "w") as f:
                json.dump({"verdicts": {"apex": {"S01": {k.replace("_", "-"): {"status": v} for k, v in x.items()}}}, "runlevel": {}, "redteam": []}, f)
            t = R.Task(id="plugin/check_apex/apex", families=["S4.2-X"], stage=6,
                       eval={"json": p, "family_keys": {"S4.2-X": ["X-*", "!X-PAR"]}})
            st, _, det = R.ev_check_apex(None, t, 1 if "FAIL" in x.values() else 0, None)
            return st, det["families"]["S4.2-X"]["status"]
        self.assertEqual(run(X_PAR="FAIL", X_CAPS="PASS"), (R.PASS, R.PASS))
        self.assertEqual(run(X_PAR="FAIL", X_CAPS="FAIL"), (R.FAIL, R.FAIL))
        self.assertEqual(run(X_PAR="PASS", X_CAPS="FAIL"), (R.FAIL, R.FAIL))
        self.assertEqual(run(X_PAR="FAIL", VP_H2="FAIL", X_CAPS="PASS"), (R.FAIL, R.PASS))     # a FAIL outside the family keeps the row red
        self.assertEqual(run(X_PAR="PASS"), (R.NOT_RUN, R.NOT_RUN))                          # nothing left to judge
        with open(os.path.join(os.path.dirname(R.__file__), "suite.json"), encoding="utf-8") as f:
            s = json.load(f)
        fam = [p for p in s["plugins"] if "X-PAR" in (p.get("families") or [])]
        self.assertTrue(fam and all("check_apex" not in p["id"] for p in fam))               # X-PAR keeps its own judge

    def test_resolve_overrides(self):
        src = ('x = input.string("Balanced", "Operating Mode", options=["Balanced", "Fast"])\n'
               'h = input.string("60", "Horizon", options=["20", "60", "120", "5 (Custom style)"])\n')
        inputs = R.pine_inputs(src)
        out, notes, probs = R.resolve_overrides({"Operating mode": "FAST", "Horizon": "5"}, inputs)
        self.assertEqual(out, {"Operating Mode": "Fast", "Horizon": "5 (Custom style)"})
        self.assertFalse(probs)
        out, notes, probs = R.resolve_overrides({"Alert class 8: sweep": True}, inputs)
        self.assertTrue(probs)                                   # an absent title is a problem, never dropped silently

    def test_fmt(self):
        v = {"A": "x", "L": ["1", "2"]}
        self.assertEqual(R.fmt(["{A}", "{L}", "p{A}"], v), ["x", "1", "2", "px"])
        with self.assertRaises(KeyError):
            R.fmt("{NOPE}", v)

    def test_pine_counts_s11(self):
        with open(S11, encoding="utf-8") as fh:
            c = R.pine_counts(fh.read())
        self.assertIn("alertcondition", c)


class TestDrySafety(TmpMixin, unittest.TestCase):
    def test_dry_never_runs_real_data_commands(self):
        """Any dry-run command that names a file in the data lab is printed, never run (VP §2.2)."""
        s = load_suite()
        ctx = make_ctx(s, self.tmp, dry=True)
        R.build_header(ctx)
        checked = 0
        for t in R.build_tasks(ctx):
            if t.preset or t.internal or t.uses or t.dry_mode == "print":
                continue
            cmd = t.dry_cmd if t.dry_mode in ("plumb", "plugin") and t.dry_cmd else t.cmd
            if cmd and R._touches_real(ctx, cmd, t.cwd):
                checked += 1
                done = {d: {"status": R.DONE, "mode": "run", "reason": ""} for d in t.deps}
                r = R.execute(ctx, t, done)
                self.assertIn(r["mode"], ("print", "skipped", "preset"), t.id)
                self.assertNotIn(r["status"], R.PASSING, t.id)

    def test_dry_label(self):
        s = load_suite()
        self.assertIn("DRY RUN, not a Phase 6 result", s["dry_run"]["label"])


class TestVerifierFixes(TmpMixin, unittest.TestCase):
    """VP DEV-2, DEV-5 and DEV-29 wiring and the --resume key (G1 verifier)."""
    def _t(self, **ev):
        return R.Task(id="x", family="VP-R5", stage=2, eval=ev)

    def _log(self, text):
        p = os.path.join(self.tmp, "log.txt")
        with open(p, "w") as f:
            f.write(text)
        return p

    def test_ac4_reads_vp_r5(self):
        # DEV-29: AC-4 gains VP-R5 (static commit-vs-reload lints), so a VP-R5 FAIL can never leave AC-4 PASS
        s = load_suite()
        acs = {a["id"]: a for a in s["acs"]}
        self.assertEqual(set(acs["AC-4"]["families"]), {"VP-0c", "VP-R1", "VP-R2", "VP-R4", "VP-R5", "VP-R6", "VP-R7"})
        ctx = make_ctx(s, self.tmp)
        fam = [{"family": f["id"], "status": R.PASS} for f in s["families"]]
        for r in fam:
            if r["family"] == "VP-R5":
                r["status"] = R.FAIL
        rows = {a["ac"]: a for a in R.ac_rows(ctx, fam)}
        self.assertEqual(rows["AC-4"]["status"], R.FAIL)

    def test_vp_r1_dev2_fail_closed(self):
        # DEV-2: without the cut set or the leak report the row is ERROR, and VP-R1 is not PASS
        s = load_suite()
        ctx = make_ctx(s, self.tmp)
        R.build_header(ctx)
        tasks = {x.id: x for x in R.build_tasks(ctx)}
        t = tasks["VP-R1/dev2-htf-cuts/NQ_1h"]
        self.assertEqual({x for x in tasks if x.startswith("VP-R1/dev2-htf-cuts/")},
                         {f"VP-R1/dev2-htf-cuts/{d}" for d in ("NQ_1h", "ES_5m", "GC_1h", "BTC_1h_last20000")})
        ok = {d: {"id": d, "families": ["VP-R1"], "status": R.DONE, "step": True, "mode": "run"} for d in t.deps}
        res = R.execute(ctx, t, ok)
        self.assertEqual(res["status"], R.ERROR)
        done = {t.id: res, "VP-R1/x": {"id": "VP-R1/x", "families": ["VP-R1"], "status": R.PASS, "mode": "run"}}
        row = next(r for r in R.family_rows(ctx, done) if r["family"] == "VP-R1")
        self.assertNotEqual(row["status"], R.PASS)
        self.assertEqual(R.execute(ctx, t, {})["status"], R.NOT_RUN)

    def test_r5_positive_control(self):
        ctl = os.path.join(self.tmp, "ctl.pine")
        with open(ctl, "w") as f:
            f.write('//@version=6\nindicator("c")\nfloat leakD = request.security(syminfo.tickerid, "D", close, lookahead = barmerge.lookahead_on)\n'
                    'var float rtCount = 0.0\nif barstate.isrealtime\n    rtCount += 1\nplot(leakD, "leakD")\n')
        js = os.path.join(self.tmp, "v.json")
        with open(js, "w") as f:
            json.dump({"reports": [{"findings": [{"checkId": "APX3", "line": 3}, {"checkId": "APX4", "line": 5}]}]}, f)
        ev = dict(control=ctl, json=js, lints=["L-LBI", "L-TIME", "L-REQ"], ids=["APX3", "APX6", "APX7"], expect=["leakD", "rtCount"])
        log = self._log("--- L-TIME (BLOCK): 1 finding(s)\n  L5: realtime-only construct\n        > if barstate.isrealtime\n"
                        "--- L-TAG (BLOCK): 1 finding(s)\n  L3: plot without a tag\nRESULT: FAIL\n")
        st, why, det = R.ev_r5_control(None, self._t(**ev), 1, log)
        self.assertEqual(st, R.PASS, why)
        self.assertEqual(det["flagged_by"], {"leakD": ["APX3"], "rtCount": ["L-TIME"]})
        # an unflagged planted name (only L-TAG or APX4 hit it) fails: no demonstrated sensitivity
        log2 = self._log("--- L-TAG (BLOCK): 1 finding(s)\n  L5: x\n")
        st, why, _ = R.ev_r5_control(None, self._t(**ev), 1, log2)
        self.assertEqual(st, R.FAIL)
        self.assertIn("rtCount", why)
        self.assertNotIn("leakD", why)

    def test_apx5_must_be_explained(self):
        js = os.path.join(self.tmp, "v.json")
        with open(js, "w") as f:
            json.dump({"reports": [{"validator": {"errors": 0}, "findings": [{"checkId": "APX5", "line": 1508}]}]}, f)
        doc = os.path.join(self.tmp, "FAILURES.md")
        t = self._t(json=js, ids=["APX3"], apx2=False, no_errors=False, apx5_explained=doc)
        self.assertEqual(R.ev_validate(None, t, 0, None)[0], R.FAIL)       # no FAILURES.md
        with open(doc, "w") as f:
            f.write("APX5 note at line 1508: PineTS marks the last bar realtime; no effect on history\n")
        self.assertEqual(R.ev_validate(None, t, 0, None)[0], R.PASS)

    def test_resume_key_covers_imported_sources(self):
        # a module next to (or one level above) the test file is part of the key, so --resume never reuses a stale PASS
        s = load_suite()
        ctx = make_ctx(s, self.tmp)
        R.build_header(ctx)
        pkg = os.path.join(self.tmp, "pkg")
        os.makedirs(os.path.join(pkg, "tests"))
        tf = os.path.join(pkg, "tests", "test_m.py")
        mod = os.path.join(pkg, "m.py")
        for p_, txt in ((tf, "import m\n"), (mod, "X = 1\n")):
            with open(p_, "w") as f:
                f.write(txt)
        t = R.Task(id="u", family="VP-0e", stage=1, cmd=["python", tf], cwd=self.tmp)
        k1 = R._cache_key(ctx, t, t.cmd, {})
        with open(mod, "w") as f:
            f.write("X = 2\n")
        self.assertNotEqual(k1, R._cache_key(ctx, t, t.cmd, {}))


if __name__ == "__main__":
    unittest.main(verbosity=1)
