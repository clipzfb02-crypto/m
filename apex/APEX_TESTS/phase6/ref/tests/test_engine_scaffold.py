"""Tests of the sutr_engine scaffold: schedule order (ARCH §3.2, §4.2-§4.3), NotImplementedError for providers that
are not written yet, output types, the record semantics, and the run_python_ref.py output schema.

The stub providers below are test fixtures that let the schedule run; their values are placeholders for the
schedule test only and never leave this file. Run:

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_engine_scaffold.py -v
"""
import math
import os
import sys
import tempfile
import types
import unittest

REF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.normpath(os.path.join(REF, "..", "..", ".."))
STRESS = os.path.join(ROOT, "validation", "stress")
for p in (REF, STRESS):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import sutr_engine as E  # noqa: E402
import sutr_types as T  # noqa: E402

NAN = float("nan")


def candles(n=6, t0=1_700_000_100_000, step=300_000):
    out = []
    for i in range(n):
        o = 100.0 + i
        out.append({"open": o, "high": o + 1.0, "low": o - 1.0, "close": o + 0.5, "volume": None if i == 2 else 10.0,
                    "openTime": t0 + i * step, "closeTime": t0 + (i + 1) * step})
    return out


def stub_modules(data_ok=None, bad=None, live=False, collide=False):
    """One stub module per provider file, exposing every engine function of PROVIDERS."""
    outs = {fname: typ for _, _, fname, _, typ in E.SCHEDULE if typ is not None}
    mods = {}

    def factory(m, fn):
        n = m.lower()
        if fn.name == f"series_{n}":
            def series(ctx):
                z = np.zeros(ctx.n)
                if m == "M02":
                    d = {k: np.ones(ctx.n) for k in E.REQUIRED_SERIES["M02"]}
                    if collide:
                        d["hiH"] = z
                    return d
                if m == "M01":
                    ok = np.ones(ctx.n, dtype=bool) if data_ok is None else np.asarray(data_ok, dtype=bool)
                    return {"dataOK": ok, "warm": z.astype(bool), "gapBar": z.astype(bool), "holeBar": z.astype(bool)}
                if m == "M21":
                    return {"hiH": ctx.high.copy(), "loH": ctx.low.copy()}
                return {k: z.copy() for k in E.REQUIRED_SERIES.get(m, ())}
            return series
        if fn.name == f"init_{n}":
            def init(ctx):
                want = E.STATE_TYPES.get(m)
                if want is not None:
                    return want()
                if m == "M21":
                    return T.M21State()
                return types.SimpleNamespace(module=m)
            return init
        if fn.name.startswith("pre_bar_"):
            return lambda ctx, es, bar: {"pctDs": float(bar.i)} if m == "M09" else {}
        if fn.name == "live_m06":
            return lambda ctx, es, bar: T.M06Live()
        if fn.name == "live_m24":
            return lambda ctx, es, bar, lv: [T.AlertEvent(type="alert", id="alert", message="PROVISIONAL sweep",
                                                          freq="once_per_bar", classes=(16,))]
        if fn.name == "drawings_m25":
            return lambda ctx, es: T.Drawings()
        if fn.name == "audit_m26":
            return lambda ctx, es: {"xPath_end": 0, "stub": 1}
        if fn.name in ("events_m25", "v1_m25", "v23_m25"):
            return lambda ctx, es, bar, bo: None
        typ = outs[fn.name]

        def step(ctx, es, bar, bo):
            if bad == fn.name:
                return object()
            if typ is T.M02Out:
                return T.M02Out(tr=1.0, atr14=1.0, atr100=1.0, atrE=1.0, lvr=0.0, uBl=1.0, tickVal=12.5,
                                assetClass=1, tfGroupLe15=True)
            if typ is T.M01Out:
                return T.M01Out(warm=False, integInH=False, integShareH=0.0)
            o = typ()
            if typ is T.M23Out:
                o.sgState = 1
                o.markEvt = 1 if bar.i == 1 else 0
            if typ is T.M17Out:
                o.bestUp = T.new_liq(1, T.KD_BSL, T.SRC_SWING, 1, 300, 110.0, 110.1, 109.9, 5, 6, 0, 0, 0.25)
                o.dAtrUp = float(bar.i)
            if typ is T.M24Out and bar.i == 1:
                o.alerts = [T.AlertEvent(type="alert", id="alert", message="BUY", freq="once_per_bar_close",
                                         classes=(1,), keys=((1, 1, (0, 440, 5)),))]
                o.classMask = 1
            return o
        return step

    for prov in E.PROVIDERS.values():
        if prov.excluded:
            continue
        stem = prov.file[:-3]
        mod = mods.setdefault(stem, types.ModuleType(stem))
        for fn in prov.fns:
            if not fn.engine:
                continue
            if fn.name.startswith("live_") and not live:
                continue
            if not hasattr(mod, fn.name):
                setattr(mod, fn.name, factory(prov.module, fn))
    return mods


class TestNotImplemented(unittest.TestCase):
    def test_missing_files_raise_naming_module_and_file(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(NotImplementedError) as cm:
                E.run(candles(), {"symbol": "ES", "tf": "5"}, ref_dir=d)
        msg = str(cm.exception)
        self.assertIn("M01 Data Integrity", msg)
        self.assertIn("sutr_foundation.py", msg)
        self.assertIn("init_m01(ctx: RunContext)", msg)
        self.assertIn("never returns fake values", msg)

    def test_every_engine_function_reports_its_file(self):
        reg = E.Registry(ref_dir=tempfile.gettempdir() + "/sutr-no-such-dir")
        for prov in E.PROVIDERS.values():
            if prov.excluded:
                with self.assertRaises(NotImplementedError) as cm:
                    reg.fn(prov.module, "step_x")
                self.assertIn("excluded", str(cm.exception))
                continue
            for fn in prov.fns:
                got = None
                try:
                    got = reg.fn(prov.module, fn.name)
                except NotImplementedError as e:
                    self.assertTrue(fn.required)
                    self.assertIn(prov.module, str(e))
                    self.assertIn(fn.file or prov.file, str(e))
                    self.assertIn(fn.signature, str(e))
                else:
                    self.assertFalse(fn.required)
                    self.assertIsNone(got)

    def test_read_api_lives_in_its_declared_file(self):
        mods = stub_modules()
        mods["sutr_ranking"].f_pPrior = lambda ctx, d, lvr, H: (0.5, int(T.PriorCell.NONE))
        reg = E.Registry(ref_dir=tempfile.gettempdir() + "/sutr-no-such-dir", overrides=mods)
        self.assertEqual(reg.fn("M21", "f_pPrior")(None, 1.0, 0.0, 60), (0.5, 0))
        with self.assertRaises(NotImplementedError) as cm:
            reg.fn("M21", "f_shift")
        self.assertIn("sutr_calibration.py has no `f_shift`", str(cm.exception))

    def test_missing_function_in_existing_file(self):
        mods = stub_modules()
        del mods["sutr_liquidity"].step_m04
        with self.assertRaises(NotImplementedError) as cm:
            E.run(candles(), {"symbol": "ES", "tf": "5"}, providers=mods)
        self.assertIn("sutr_liquidity.py has no `step_m04`", str(cm.exception))
        self.assertIn("module writer (liquidity)", str(cm.exception))

    def test_import_errors_inside_a_provider_propagate(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "sutr_foundation.py"), "w") as f:
                f.write("import sutr_no_such_helper_module\n")
            with self.assertRaises(ModuleNotFoundError):
                E.run(candles(), {"symbol": "ES", "tf": "5"}, ref_dir=d)
        self.assertNotIn("sutr_foundation", sys.modules)

    def test_auction_input_is_refused(self):
        with self.assertRaises(NotImplementedError):
            E.run(candles(), {"symbol": "ES", "tf": "5"}, providers=stub_modules(), inputs={"auction": True})


class TestSchedule(unittest.TestCase):
    def test_schedule_is_arch_order(self):
        modules = [m for _, m, _, _, _ in E.SCHEDULE if m != "M25"]
        arch = ["M02", "M01", "M13", "M12", "M14", "M21", "M06", "M03", "M07", "M04", "M05", "M08", "M09", "M10",
                "M11", "M16", "M15", "M17", "M18", "M19", "M20", "M22", "M23", "M21", "M24", "M26"]
        self.assertEqual(modules, arch)                      # ARCH §3.2 topological order
        steps = [s for s, _, _, _, _ in E.SCHEDULE]
        self.assertEqual(steps, sorted(steps, key=lambda s: int(s[1:])))
        self.assertEqual(sorted(set(steps), key=lambda s: int(s[1:])), list(E.STEPS))
        self.assertEqual({m for _, m, _, _, _ in E.SCHEDULE}, set(T.MODULE_NAMES))
        slots = {f for f in T.BarOutputs.__dataclass_fields__} - {"i"}
        self.assertEqual({s for _, _, _, s, _ in E.SCHEDULE if s}, slots)

    def test_call_sites_follow_the_schedule(self):
        tr = []
        out = E.run(candles(4), {"symbol": "ES", "tf": "5", E.LEGACY_KEY: True}, providers=stub_modules(), trace=tr)
        bar0 = [(s, m, f) for i, s, m, f in tr if i == 0 and s not in ("A", "V1", "V2-V3")]
        self.assertEqual(bar0, E.call_order())
        self.assertEqual(out["meta"]["engineBars"], 4)
        # Phase A per-bar hooks (edge E-6) run before the engine of the same bar
        first = [(s, m) for i, s, m, f in tr if i == 1][:3]
        self.assertEqual(first, [("A", "M09"), ("A", "M10"), ("E0", "M02")])
        # V1 and V2-V3 only on the last bar when it is confirmed
        self.assertEqual([(i, s) for i, s, _, _ in tr if s.startswith("V")], [(3, "V1"), (3, "V2-V3")])
        # the M26 end-of-run audit runs once after the drawings and lands in meta['audit'] (ECR-V3)
        self.assertEqual([(i, s, m, f) for i, s, m, f in tr if s == "end"], [(3, "end", "M26", "audit_m26")])
        self.assertEqual(out["meta"]["audit"], {"xPath_end": 0, "stub": 1})

    def test_m22_m23_off_by_default(self):
        """G13 (P6_READINESS): R-106 removed M22 and M23; by default they are neither loaded, initialised nor called,
        and their record fields hold the defaults."""
        mods = stub_modules()
        del mods["sutr_risk"]                               # a missing M22 file must not matter
        tr = []
        out = E.run(candles(4), {"symbol": "ES", "tf": "5"}, providers=mods, trace=tr)
        bar0 = [(s, m, f) for i, s, m, f in tr if i == 0 and s not in ("A", "V1", "V2-V3")]
        self.assertEqual(bar0, [(s, m, "(off)" if s in E.LEGACY_STEPS else f) for s, m, f in E.call_order()])
        for f in E.RECORD_FIELDS:
            if f.step in E.LEGACY_STEPS:
                self.assertTrue(all(v == f.default or (v != v and f.default != f.default)
                                    for v in out["records"][f.name]), f.name)
        self.assertIs(out["meta"]["legacyM22M23"], False)
        with self.assertRaises(ValueError):
            E.run(candles(3), {"symbol": "ES", "tf": "5", E.LEGACY_KEY: 1}, providers=stub_modules())

    def test_realtime_last_bar(self):
        tr = []
        out = E.run(candles(5), {"symbol": "ES", "tf": "5", E.LEGACY_KEY: True}, False, providers=stub_modules(live=True),
                    inputs={"provSweep": True}, trace=tr)
        self.assertEqual(out["meta"]["engineBars"], 4)
        self.assertFalse(any(i == 4 and s.startswith("E") for i, s, _, _ in tr))
        self.assertEqual([(i, s) for i, s, _, _ in tr if s.startswith("V")], [(3, "V1"), (4, "V2-V3")])
        self.assertEqual([(i, m) for i, s, m, _ in tr if s == "live"], [(4, "M06"), (4, "M24")])
        rec = out["records"]
        self.assertEqual(rec["engine"], [1, 1, 1, 1, 0])
        self.assertEqual(rec["confirmed"], [1, 1, 1, 1, 0])
        self.assertEqual(rec["dUp"][4], rec["dUp"][3])        # PERSIST: anchored at the last confirmed bar
        self.assertEqual(rec["sgState"][4], 1)
        self.assertEqual(rec["markEvt"], [0, 1, 0, 0, 0])      # EVENT: default on non-engine bars
        prov = [a for a in out["alerts"] if a["freq"] == "once_per_bar"]
        self.assertEqual([a["bar"] for a in prov], [4])

    def test_live_section_needs_live_functions(self):
        with self.assertRaises(NotImplementedError) as cm:
            E.run(candles(5), {"symbol": "ES", "tf": "5"}, False, providers=stub_modules(live=False),
                  inputs={"provSweep": True})
        self.assertIn("live_m06", str(cm.exception))

    def test_data_not_ok_skips_engine(self):
        out = E.run(candles(4), {"symbol": "ES", "tf": "5"}, providers=stub_modules(data_ok=[0, 1, 1, 1]))
        rec = out["records"]
        self.assertEqual(rec["engine"], [0, 1, 1, 1])
        self.assertTrue(math.isnan(rec["tgtUp"][0]))
        self.assertEqual(rec["tgtUp"][1:], [110.0, 110.0, 110.0])
        self.assertEqual(rec["sgState"][0], 0)                  # var default

    def test_upto_partial_run(self):
        tr = []
        out = E.run(candles(4), {"symbol": "ES", "tf": "5"}, providers=stub_modules(), upto="E6", trace=tr)
        self.assertEqual(max(E.STEPS.index(s) for _, s, _, _ in tr if s.startswith("E")), 6)
        self.assertFalse(any(s.startswith("V") for _, s, _, _ in tr))
        self.assertIn("nPool", out["records"])
        self.assertNotIn("tgtUp", out["records"])
        self.assertEqual(out["meta"]["upto"], "E6")
        self.assertEqual(out["drawings"], {"lines": [], "boxes": [], "labels": [], "polylines": []})


class TestContracts(unittest.TestCase):
    def test_wrong_output_type(self):
        with self.assertRaises(E.ContractError) as cm:
            E.run(candles(3), {"symbol": "ES", "tf": "5"}, providers=stub_modules(bad="step_m17"))
        self.assertIn("M17Out", str(cm.exception))

    def test_series_have_one_owner(self):
        with self.assertRaises(E.ContractError) as cm:
            E.run(candles(3), {"symbol": "ES", "tf": "5"}, providers=stub_modules(collide=True))
        self.assertIn("two owners", str(cm.exception))

    def test_required_series(self):
        mods = stub_modules()
        mods["sutr_calibration"].series_m21 = lambda ctx: {"hiH": ctx.high.copy()}
        with self.assertRaises(E.ContractError) as cm:
            E.run(candles(3), {"symbol": "ES", "tf": "5"}, providers=mods)
        self.assertIn("loH", str(cm.exception))

    def test_bad_confirmed_flags(self):
        with self.assertRaises(ValueError):
            E.run(candles(3), {"symbol": "ES", "tf": "5"}, [True, False, True], providers=stub_modules())


class TestOutputs(unittest.TestCase):
    def test_plot_titles_are_arch_13_6(self):
        want = ["DOL side −1/0/+1 [K2·L4]", "Target ▲ price [L1]",
                "Target ▼ price [L1]", "Dist ▲ ATR [L2]", "Dist ▼ ATR [L2]", "Draw Score ▲ [K2·L4]",
                "Draw Score ▼ [K2·L4]", "Reach ▲ H [K4·L4, na until calibrated]",
                "Reach ▼ H [K4·L4, na until calibrated]", "Range q10 at H [L2]", "Range q90 at H [L2]",
                "Range coverage [R]", "Vol percentile [L2]", "K4 gate on [—]"]            # R-106 item 9: 14 plots
        titles = [f.title for f in E.plot_fields()]
        self.assertEqual(titles[:14], want)
        self.assertTrue(all(t.startswith(("_p ", "t5 ")) for t in titles[14:]))
        self.assertEqual(len(titles), len(set(titles)))
        self.assertEqual(len(E.RECORD_BY_NAME), len(E.RECORD_FIELDS))

    def test_run_python_ref_schema(self):
        import run_python_ref as R
        c = candles(5)
        out = E.run(c, {"symbol": "ES", "tf": "5"}, [True] * 5, providers=stub_modules())
        plots, alerts, dr = R.normalise(out, len(c), [x["openTime"] for x in c])
        self.assertEqual(len(plots["Dist ▲ ATR [L2]"]), 5)
        self.assertEqual(plots["Dist ▲ ATR [L2]"], [0.0, 1.0, 2.0, 3.0, 4.0])
        self.assertIsNone(plots["Reach ▲ H [K4·L4, na until calibrated]"][0])   # K4 off: na
        self.assertEqual([(a["bar"], a["message"]) for a in alerts], [(1, "BUY")])
        self.assertEqual(set(dr), {"lines", "boxes", "labels", "polylines"})
        self.assertEqual(out["meta"]["H"], 60)
        self.assertEqual(out["meta"]["symbol"], "CME_MINI:ES1!")

    def test_apex_ref_reexports_run(self):
        import apex_ref
        self.assertIs(apex_ref.run, E.run)

    def test_context_from_dataframe(self):
        import pandas as pd
        df = pd.DataFrame({"time": [x["openTime"] for x in candles(4)], "open": [1.0] * 4, "high": [2.0] * 4,
                           "low": [0.5] * 4, "close": [1.5] * 4})
        ctx = E.build_context(df, {"symbol": "BTC"})
        self.assertEqual((ctx.tf, ctx.tfSec, ctx.n), ("5", 300, 4))
        self.assertTrue(np.isnan(ctx.volume).all())
        self.assertEqual(int(ctx.closeTime[0] - ctx.time[0]), 300_000)
        self.assertEqual(ctx.hc.H, 60)
        self.assertEqual(ctx.hc.rhoTpl, 1.0)

    def test_monthly_close_is_the_next_calendar_month(self):
        # foundation V-5: without closeTime a monthly bar closes one calendar month later (same UTC clock, day
        # clamped), not time + 2,628,003 s; an unknown session template is refused with the allowed values
        import datetime as dt
        import pandas as pd
        utc = dt.timezone.utc
        t = [int(dt.datetime(2023, m, d, h, tzinfo=utc).timestamp() * 1000) for m, d, h in ((1, 1, 0), (1, 31, 5),
                                                                                             (12, 1, 0))]
        df = pd.DataFrame({"time": t, "open": [1.0] * 3, "high": [2.0] * 3, "low": [0.5] * 3, "close": [1.5] * 3})
        ctx = E.build_context(df, {"symbol": "BTC", "tf": "M"})
        want = [dt.datetime(2023, 2, 1, 0, tzinfo=utc), dt.datetime(2023, 2, 28, 5, tzinfo=utc),
                dt.datetime(2024, 1, 1, 0, tzinfo=utc)]
        self.assertEqual([int(x) for x in ctx.closeTime], [int(w.timestamp() * 1000) for w in want])
        ctx3 = E.build_context(df, {"symbol": "BTC", "tf": "3M"})
        self.assertEqual(int(ctx3.closeTime[0]), int(dt.datetime(2023, 4, 1, tzinfo=utc).timestamp() * 1000))
        with self.assertRaises(ValueError):
            E.build_context(df, {"symbol": "BTC", "tf": "M"}, True, {"sessTemplate": "Tokyo"})

    def test_readme_lists_every_signature(self):
        with open(os.path.join(REF, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        for prov in E.PROVIDERS.values():
            for fn in prov.fns:
                self.assertIn(fn.signature, readme, f"{prov.module} {fn.name}")
        for rf in E.RECORD_FIELDS:
            if rf.plot:
                self.assertIn(rf.title, readme, rf.name)


class TestStressMintick(unittest.TestCase):
    """run_stress_sutr.py writes the tick the run used, so check_stress.py floors the ATR at the same tick."""
    def test_mintick(self):
        import contextlib
        import io
        import json
        import tempfile
        import run_stress_sutr as RS
        rows = [{"openTime": 1_700_000_000_000 + i * 3_600_000, "closeTime": 1_700_003_600_000 + i * 3_600_000,
                 "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "volume": 10.0} for i in range(30)]
        with tempfile.TemporaryDirectory() as d:
            sc = [{"id": "A_synth", "symbol": "NQ", "symbol_info": {}, "tick": None},
                  {"id": "B_synth", "symbol": "NQ", "symbol_info": {"mintick": 0.5}, "tick": None}]
            with open(os.path.join(d, "a.json"), "w") as f:
                json.dump(rows, f)
            with open(os.path.join(d, "manifest.json"), "w") as f:
                json.dump({"scenarios": [dict(s, tf="60", files={"json": "a.json"}, checks=[]) for s in sc]}, f)
            with contextlib.redirect_stdout(io.StringIO()):
                RS.main(["--tag", "t", "--manifest", os.path.join(d, "manifest.json"), "--results", d])
            got = {}
            for s in sc:
                with open(os.path.join(d, "t", s["id"] + ".json")) as f:
                    got[s["id"]] = json.load(f)["mintick"]
        self.assertEqual(got, {"A_synth": 0.25, "B_synth": 0.5})
        self.assertIs(RS.run_python_ref.json, json)


if __name__ == "__main__":
    unittest.main()
