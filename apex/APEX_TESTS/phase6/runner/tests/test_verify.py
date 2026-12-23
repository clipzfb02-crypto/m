#!/usr/bin/env python3
"""Adversarial checks of the runner by its independent verifier (2026-12-22). Each one plants a way in which the runner
could report more than was shown. Stubs and synthetic data only; no PineTS run, no real dataset.

Run from the repo root:  python -I apex/APEX_TESTS/phase6/runner/tests/test_verify.py
"""
import csv
import gzip
import os
import shutil
import subprocess
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import p6_run as R  # noqa: E402
from test_guard_resume import G, ctx_for, dump, task, write  # noqa: E402
from test_runner import S11, TmpMixin, load_suite, make_ctx  # noqa: E402

LOW = [{"file": "x/ES_5m.csv.gz", "tf": "5", "sha256": "L"}]
META = {"script_sha256": "S", "data_sha256": "D", "chart_tf": "60", "symbol": "CME_MINI:ES1!", "aggregation": "session", "inputs": {}, "lower": LOW,
        "native_htf": [], "other_symbols": [], "appended": []}


class TestDev62(TmpMixin, unittest.TestCase):
    """repaint_test.mjs does not write missing_timeframes. Absence must not read as an empty list."""

    def ev(self, comp=None, rep=None, ok=True, meta=None, results=None, rc=None):
        p = dump(os.path.join(self.tmp, "rep.json"), {"meta": dict(META, **(meta or {})), "pass": ok,
                                                      "results": [{"mode": "live"}] if results is None else results, **(rep or {})})
        e = {"kind": "repaint", "report": p}
        if comp is not None:
            e["dev62"] = dump(os.path.join(self.tmp, "comp.json"), {"meta": comp})
        return R.ev_repaint(None, task("x", eval=e), rc if rc is not None else (0 if ok else 1), None)

    def good(self, **kw):
        return dict(META, missing_timeframes=[], unknown_tickers=[], bars=400, **kw)

    def test_a_report_without_the_field_never_passes(self):
        st, why, det = self.ev()
        self.assertEqual(st, R.NOT_RUN)
        self.assertIsNone(det["missing_timeframes"])
        self.assertIn("DEV-62 not shown", why)
        self.assertEqual(self.ev(ok=False)[0], R.FAIL)              # what the harness found is not hidden
        self.assertEqual(self.ev(results=[])[0], R.FAIL)            # "pass": true over no mode at all

    def test_the_companion_decides(self):
        self.assertEqual(self.ev(self.good())[0], R.PASS)
        self.assertEqual(self.ev(dict(self.good(), missing_timeframes=["30"]))[0], R.NOT_RUN)
        self.assertEqual(self.ev(dict(self.good(), unknown_tickers=["X"]))[0], R.NOT_RUN)
        c = self.good()
        del c["unknown_tickers"]
        self.assertEqual(self.ev(c)[0], R.NOT_RUN)
        self.assertEqual(self.ev(meta={"missing_timeframes": [], "unknown_tickers": []})[0], R.PASS)   # a harness that reports it

    def test_a_companion_of_another_run_shows_nothing(self):
        for k, v in (("script_sha256", "S2"), ("data_sha256", "D2"), ("chart_tf", "5"), ("inputs", {"a": 1}), ("lower", LOW + [{"tf": "30", "sha256": "N"}]),
                     ("lower", [dict(LOW[0], sha256="L2")]), ("symbol", "Z"), ("appended", ["probe"])):
            st, why, _ = self.ev(dict(self.good(), **{k: v}))
            self.assertEqual(st, R.NOT_RUN, k)
            self.assertIn(k, why)
        self.assertEqual(self.ev(self.good(), meta={"script_sha256": None})[0], R.NOT_RUN)
        moved = [dict(LOW[0], file="elsewhere/ES_5m.csv.gz")]       # the same file under another path is the same file
        self.assertEqual(self.ev(dict(self.good(), lower=moved))[0], R.PASS)

    def test_planted_control(self):
        def go(m, rc=0):
            p = dump(os.path.join(self.tmp, "c.json"), {"meta": m})
            return R.ev_dev62_control(None, task("x", eval={"result": p, "bars": "400"}), rc, None)
        st, _, det = go(dict(self.good(), missing_timeframes=["30"]))
        self.assertEqual((st, det["planted"]), (R.PASS, True))
        self.assertEqual(go(self.good())[0], R.FAIL)                # the plant was not caught
        self.assertEqual(go(dict(META, bars=400))[0], R.ERROR)
        self.assertEqual(go(dict(self.good(), missing_timeframes=["30"]), rc=1)[0], R.ERROR)
        self.assertNotEqual(go(dict(self.good(), unknown_tickers=["X"]))[0], R.PASS)   # NOT RUN for another cause

    def test_the_header_row(self):
        ctx = ctx_for(self.tmp)
        run = dump(os.path.join(self.tmp, "run.json"), {"meta": self.good()})
        ev = [os.path.relpath(run, R.ROOT)]
        ok = {"id": "a", "evidence": ev, "details": {}}
        plant = {"id": "p", "evidence": [os.path.relpath(dump(os.path.join(self.tmp, "pl.json"), {"meta": dict(self.good(), missing_timeframes=["30"])}), R.ROOT)],
                 "details": {"planted": True}}
        self.assertEqual(R.in_missing_tf(ctx, None, {"a": ok, "p": plant})[0], R.PASS)
        self.assertEqual(R.in_missing_tf(ctx, None, {"a": ok, "p": dict(plant, details={})})[0], R.FAIL)
        un = {"id": "u", "evidence": [], "details": {"dev62_unproven": "no field"}}
        self.assertEqual(R.in_missing_tf(ctx, None, {"a": ok, "u": un})[0], R.NOT_RUN)

    def test_registry_wires_every_repaint_row(self):
        ctx = ctx_for(self.tmp, pine=S11)
        ts = {t.id: t for t in R.build_tasks(ctx)}
        rows = [t for t in ts.values() if t.eval.get("kind") == "repaint"]
        self.assertEqual(len(rows), 10)
        for t in rows:
            comp = [x for x in ts.values() if x.eval.get("kind") == "pinets_run" and x.eval["result"] == t.eval["dev62"]]
            self.assertEqual(len(comp), 1, t.id)
            c, main = comp[0], ts[t.uses] if t.uses else t
            self.assertIn(c.id, main.after)
            for flag in ("--script", "--data", "--tf", "--symbol", "--lower"):   # what the two runs must share
                get = lambda q: [q[i + 1] for i, x in enumerate(q) if x == flag]
                self.assertEqual(get(c.cmd), get(main.cmd), (t.id, flag))
        c = ts["VP-0a/dev62-control"]
        self.assertNotIn("--lower", c.cmd)
        self.assertEqual(c.families, ["VP-0a"])

    def test_synthetic_lower_series_rebuilds_the_chart(self):
        ctx = ctx_for(self.tmp, dry=True)
        with gzip.open(ctx.plumb_lower(), "rt") as f:
            low = [[float(x or "nan") for x in r] for r in list(csv.reader(f))[1:]]
        bars = R.load_json(ctx.vars["PLUMB_JSON"])
        self.assertEqual(len(low), 2 * len(bars))
        for b, x, y in zip(bars, low[::2], low[1::2]):
            self.assertEqual((x[0], y[0]), (b["openTime"], b["openTime"] + 1800000))
            self.assertEqual((x[1], max(x[2], y[2]), min(x[3], y[3]), y[4]), (b["open"], b["high"], b["low"], b["close"]))
            for r in (x, y):
                self.assertTrue(r[3] <= min(r[1], r[4]) and max(r[1], r[4]) <= r[2])


class TestScheduler(TmpMixin, unittest.TestCase):
    def run_with(self, ctx, tasks, cached=()):
        order = []

        def fake(c, t, done, cached_only=False):
            if cached_only:
                return {"id": t.id, "families": t.families, "status": R.DONE, "step": False, "mode": "run"} if t.id in cached else None
            order.append(t.id)
            return {"id": t.id, "families": t.families, "status": R.DONE, "step": False, "mode": "run"}
        old, R.execute = R.execute, fake
        try:
            return R.run_all(ctx, tasks, progress=False), order
        finally:
            R.execute = old

    def test_a_background_task_asks_the_guard_too(self):
        # "big" waits for the background task, so the task starts through the fallback: it must still fit
        mk = lambda ram: [task("live", ram, cmd=["x"], background=True), task("big", 5.0, cmd=["x"], after=["live"])]
        ctx = ctx_for(self.tmp, limit=14.0, wait=0.002)
        ctx.guard.avail = lambda: 2.0
        done, order = self.run_with(ctx, mk(4.0))
        self.assertEqual((order, done["live"]["status"]), ([], R.NOT_RUN))
        self.assertIn("other programs", done["live"]["reason"])
        ctx = ctx_for(self.tmp, limit=14.0, runid="r2")
        ctx.guard.avail = lambda: 100.0
        done, order = self.run_with(ctx, mk(15.0))
        self.assertNotIn("live", order)
        self.assertIn("above the admission limit", done["live"]["reason"])
        self.assertEqual(self.run_with(ctx, mk(4.0))[1], ["live", "big"])
        ctx.guard.avail = lambda: 2.0                                       # a stored result needs no memory
        ctx.mem_wait_s = 0.1
        self.assertEqual(self.run_with(ctx, mk(4.0), cached=("live",))[0]["live"]["status"], R.DONE)

    def test_a_task_held_back_for_another_one_is_not_timed_out(self):
        ctx = ctx_for(self.tmp, limit=14.0, wait=0.002)
        ctx.guard.avail = lambda: 3.0
        ctx.guard.blocked_since["big"] = time.time() - 2 * G.DRAIN_S        # "big" is next in line for memory
        done, order = self.run_with(ctx, [task("big", 5.0, cmd=["x"]), task("small", 1.5, cmd=["x"])])
        self.assertEqual((done["big"]["status"], done["small"]["status"], order), (R.NOT_RUN, R.DONE, ["small"]))


class TestBuildAndMemory(TmpMixin, unittest.TestCase):
    def test_nothing_starts_on_a_changed_build(self):
        # A -> B -> A: the .pine is not the build in the header when the command starts and is again when it ends
        pine, mark = write(os.path.join(self.tmp, "b.pine"), "one"), os.path.join(self.tmp, "ran")
        ctx = ctx_for(self.tmp, pine=pine)
        write(pine, "two")
        t = task("a", cmd=[sys.executable, "-c", f"open({mark!r}, 'w'); open({pine!r}, 'w').write('one')"], cwd=self.tmp)
        r = R.run_all(ctx, [t], progress=False)["a"]
        self.assertEqual((r["status"], os.path.exists(mark)), (R.ERROR, False))

    def test_the_sutr_check_declares_the_folder_it_reads(self):
        ts = {t.id: t for t in R.build_tasks(ctx_for(self.tmp, pine=S11))}
        run, chk = ts["stress/R/default/run"], ts["stress/R/default/check"]
        self.assertGreater(run.cost["bars"], 200000)
        self.assertGreater(chk.ram_gb, 0.147 * run.cost["bars"] / 28000)    # the recorded peak, scaled


    def test_a_live_run_declares_two_runs(self):
        live = R.declared_ram({"rate": "pinets_live", "span": 1500})
        self.assertGreater(live - 0.3, 1.3)                                 # a 1.2 GB heap was not enough at 1,500 bars
        ts = {t.id: t for t in R.build_tasks(ctx_for(self.tmp, pine=S11))}
        for i in ("VP-R4/ES_1h-live", "VP-R4/ES_1h-ticks-from-ES_5m"):
            self.assertGreaterEqual(ts[i].ram_gb, 2 * 0.65 * 6270 / 1024)
            self.assertLess(ts[i].ram_gb, 14.2)

    def test_repaint_commands_pass_only_options_the_tool_reads(self):
        tool = R._read(os.path.join(R.ROOT, "apex", "validation", "pine", "repaint_test.mjs")) + R._read(
            os.path.join(R.ROOT, "apex", "validation", "pine", "run_pinets.mjs")).split("async function main()")[0]
        for dry in (False, True):
            for t in R.build_tasks(ctx_for(self.tmp, dry=dry, pine=S11)):
                for c in (t.cmd, t.dry_cmd):
                    if c and "repaint_test.mjs" in c:
                        for o in [x[2:] for x in c if x.startswith("--")]:
                            self.assertTrue(f"a.{o}" in tool or f"a['{o}']" in tool, (t.id, o))


class TestSymbol(TmpMixin, unittest.TestCase):
    def test_every_plain_run_names_a_symbol_that_sut_r_knows(self):
        """2026-12-23: the runs on NQL (the long NQ history) stopped at once, "unknown symbol preset NQL"."""
        sys.path.insert(0, os.path.join(R.HERE, "..", "ref"))
        import sutr_types as T
        ctx = make_ctx(R.load_json(R.SUITE_PATH), self.tmp)
        n = nql = 0
        for t in R.build_tasks(ctx):
            c = [str(x) for x in t.cmd or []]
            if not any(os.path.basename(x) == "run_plain.py" for x in c):
                continue
            data = c[c.index("--data") + 1].split("_")[0]
            sym = c[c.index("--symbol") + 1] if "--symbol" in c else data
            self.assertIn(sym, T.SYMBOL_PRESETS, t.id)
            self.assertEqual(sym, "NQ" if data == "NQL" else data, t.id)
            n, nql = n + 1, nql + (data == "NQL")
        self.assertGreater(n, 40)
        self.assertEqual(nql, 7)

    def test_other_commands_stay_as_they_are(self):
        for c in (None, ["x", "run_plain.py", "--data", "NQ_1h"], ["x", "run_plain.py", "--data", "NQL_1h", "--symbol", "MNQ"], ["x", "other.py", "--data", "NQL_1h"]):
            self.assertIs(R.name_symbol(c), c)


class TestStartPoint(TmpMixin, unittest.TestCase):
    def test_labels_are_not_plain_passes(self):
        for v in ("PASS (M20 NOT RUN)", "PASS (amended rule only)", "PASS (floored tolerance only)"):
            p = dump(os.path.join(self.tmp, "r.json"), {"verdict": v})
            st, why, _ = R.ev_start_point(None, task("x", eval={"report": p}), 4, None)
            self.assertEqual(st, R.NOT_RUN)
            self.assertIn(v, why)

    def rows(self, suite, ctx):
        return {f"f/{f['id']}": {"id": f"f/{f['id']}", "families": [f["id"]], "status": R.PASS, "step": False, "mode": "run", "details": {}} for f in suite["families"]}

    def ac5(self, ctx, res):
        fam = R.family_rows(ctx, res)
        return (next(r for r in fam if r["family"] == "VP-R3")["status"], next(r for r in R.ac_rows(ctx, fam) if r["ac"] == "AC-5")["status"])

    def test_dev66_rows_keep_ac5_from_a_plain_pass(self):
        suite = load_suite()
        ctx = ctx_for(self.tmp, suite=suite, pine=S11)
        ts = {t.id: t for t in R.build_tasks(ctx) if t.id.startswith("VP-R3/DEV-66/")}
        judged = {i for i, t in ts.items() if not t.step}
        bcs = ("bc1_fvg_window_first_bar", "bc2_swept_price_memory", "bc3_hold_learned_hour_rate")
        self.assertEqual(judged, {"VP-R3/DEV-66/pre-results-reading"} | {f"VP-R3/DEV-66/blind/check/{b}/ES_5m/1009" for b in bcs})
        self.assertEqual({i for i in ts if "/run/" in i}, {f"VP-R3/DEV-66/blind/run/{b}/ES_5m/{s}" for b in bcs for s in (0, 1009)})
        for i in judged - {"VP-R3/DEV-66/pre-results-reading"}:
            self.assertIn("VP-R3/DEV-66/blind/build", ts[i].after)                       # the hashes are in the header first
        for t in (ts[i] for i in judged):
            res = self.rows(suite, ctx)
            self.assertEqual(self.ac5(ctx, res), (R.PASS, R.PASS))
            res[t.id] = R.execute(ctx, t, {})                                        # no pair ran
            self.assertNotIn(res[t.id]["status"], R.PASSING)
            self.assertNotEqual(self.ac5(ctx, res)[1], R.PASS)

    def test_a_blind_control_must_fail_under_both_readings(self):
        """DEV-66, DEV-85, on stub reports only: the evaluator is not run on the controls before the real run."""
        ctx = ctx_for(self.tmp, pine=S11)
        p = os.path.join(self.tmp, "b.json")
        ev = lambda v, two, rc=1: R.ev_blind_control(ctx, task("x", eval={"report": dump(p, {"verdict": v, "failed": ["k"], "pre_results": {"status": two}})}), rc, None)[0]      # noqa: E731
        self.assertEqual(ev("FAIL", "FAIL"), R.ERROR)                                    # no hashes in the header yet
        ctx.header["blind_controls"] = {"bc1": {}}
        self.assertEqual(ev("FAIL", "FAIL"), R.PASS)
        for v, two in (("PASS", "PASS"), ("PASS", "FAIL"), ("FAIL", "PASS"), ("PASS (K4)", "FAIL")):
            self.assertEqual(ev(v, two), R.FAIL, (v, two))
        for v, two in (("INCOMPLETE", "FAIL"), ("FAIL", "NOT RUN"), (None, None)):
            self.assertEqual(ev(v, two), R.NOT_RUN, (v, two))
        self.assertEqual(ev("FAIL", "FAIL", rc=2), R.ERROR)

    def test_the_blind_build_step(self):
        """It takes the scripts of SHA256SUMS only, and hands on nothing when one is changed."""
        src, out = os.path.join(R.ROOT, "apex/APEX_TESTS/phase6/blind_controls"), os.path.join(self.tmp, "blind")
        pine, js = os.path.join(R.ROOT, "apex/APEX_ULTIMATE.pine"), os.path.join(self.tmp, "blind", "c.json")
        run = lambda d: subprocess.run([sys.executable, "-I", os.path.join(R.HERE, "p6_steps.py"), "blind", "--base", pine, "--dir", d, "--out", out, "--json", js], capture_output=True, text=True).returncode      # noqa: E731
        self.assertEqual(run(src), 0)
        ctx = ctx_for(self.tmp, pine=pine)
        ctx.header = {}
        st, why, det = R.ev_blind_build(ctx, task("x", eval={"report": js}), 0, None)
        self.assertEqual((st, len(det)), (R.DONE, 3), why)
        self.assertEqual(ctx.header["blind_controls"], det)
        self.assertTrue(os.path.isfile(os.path.join(ctx.outd, "HEADER_BLIND.json")))
        ctx.pine_sha = "0" * 64
        self.assertEqual(R.ev_blind_build(ctx, task("x", eval={"report": js}), 0, None)[0], R.ERROR)
        bad = os.path.join(self.tmp, "bad")
        shutil.copytree(src, bad)
        with open(os.path.join(bad, "bc1_fvg_window_first_bar.py"), "a") as f:
            f.write("\n")
        os.remove(js)
        self.assertEqual(run(bad), 1)
        self.assertFalse(os.path.exists(js))

    def test_the_amended_label_passes_vp_r3_and_fails_ac5(self):
        """DEV-72: the label counts for VP-R3, keeps its name, and AC-5 = FAIL without the user's acceptance."""
        suite = load_suite()
        ctx = ctx_for(self.tmp, suite=suite, pine=S11)
        p = dump(os.path.join(self.tmp, "r.json"), {"verdict": "PASS", "pre_results": {"status": "FAIL", "failed": ["tgtDn"]}})
        st, why, det = R.ev_start_point(None, task("x", eval={"report": p}), 5, None)
        self.assertEqual(st, R.PASS_AMENDED)
        self.assertIn("tgtDn", why)
        res = self.rows(suite, ctx)
        res["pair"] = {"id": "pair", "families": ["VP-R3"], "status": st, "step": False, "mode": "run", "details": det}
        self.assertEqual(self.ac5(ctx, res), (R.PASS_AMENDED, R.FAIL))
        res["pair"]["status"] = R.FAIL
        self.assertEqual(self.ac5(ctx, res), (R.FAIL, R.FAIL))
        self.assertEqual(R._agg([R.PASS_AMENDED, R.NOT_RUN]), R.NOT_RUN)

    def test_the_table_of_both_readings(self):
        ctx = ctx_for(self.tmp, pine=S11)
        t = next(t for t in R.build_tasks(ctx) if t.id == "VP-R3/DEV-66/pre-results-reading")
        ids = {x.id for x in R.build_tasks(ctx)}
        self.assertEqual(len(t.soft_after), 16)                                      # 9 SUT-P and 7 SUT-R pairs (DEV-54)
        self.assertLessEqual(set(t.soft_after), ids)
        row = lambda two, st: {"status": st, "mode": "run", "details": {"verdict": "PASS", "pre_results": {"status": two}}}
        done = {d: row("PASS", R.PASS) for d in t.soft_after}
        done[t.soft_after[3]] = row("FAIL", R.PASS_AMENDED)
        r = R.execute(ctx, t, done)
        self.assertEqual((r["status"], r["details"]["amended_rule_only"]), (R.PASS, [t.soft_after[3]]))
        done[t.soft_after[0]] = {"status": R.FAIL, "mode": "run", "details": {"verdict": None}}
        self.assertEqual(R.execute(ctx, t, done)["status"], R.NOT_RUN)

    def test_sut_p_pairs_get_what_the_checker_needs(self):
        """run_pinets.mjs writes no OHLC, and the cap is read only when the full run covers the plan's N (DEV-54, DEV-55)."""
        want = {"ES_5m": 16786, "NQL_1h": 17488, "BTC_1h_last20000": 20000, "BTC_1h": 86469, "NQ_1h": 6271}
        n = 0
        for t in R.build_tasks(ctx_for(self.tmp, pine=S11)):
            if t.cmd and any(str(x).endswith("start_point_check.py") for x in t.cmd):
                n += 1
                c = [str(x) for x in t.cmd]
                ds = next(k for k in sorted(want, key=len, reverse=True) if k in t.id)
                self.assertEqual(int(c[c.index("--file-rows") + 1]), want[ds], t.id)
                if "/R/check/" not in t.id:
                    self.assertIn(ds.replace("_last20000", ""), c[c.index("--ohlc") + 1], t.id)
        self.assertEqual(n, 9 + 7 + 3 + 3)

    def test_dry_sut_p_pair_takes_the_real_path(self):
        """The dry pair must run the hooked copy with the probe, as the full run does: the bare script has no P6-S1 fields."""
        def shape(c):
            c = [str(x) for x in c]
            return os.path.basename(c[c.index("--script") + 1]), os.path.basename(c[c.index("--append") + 1])
        full = {shape(t.cmd) for t in R.build_tasks(ctx_for(self.tmp, pine=S11)) if t.id.startswith("VP-R3/P/run/")}
        dry = [t for t in R.build_tasks(ctx_for(self.tmp, pine=S11, dry=True)) if t.id.startswith("VP-R3/dry/P-pair-run/")]
        self.assertEqual(len(dry), 2)
        self.assertEqual({shape(t.dry_cmd) for t in dry}, full)
        self.assertTrue(all("R-151/hooked-copy" in t.after for t in dry))


if __name__ == "__main__":
    unittest.main(verbosity=1)
