"""tests/test_engine_plain: a PLAIN SUT-R run (every provider file, no stand-ins) on 500 bars of NQ 1h.

Checks that the run completes through E0-E17, the live section, Phase C, the drawings and the M26 end-of-run audit;
that every record field (README "The per-bar record") holds one value per bar and every data-window plot of ARCH
§13.6 is exported; that every M26 invariant counter is 0 and the audit has no violation; and that two identical runs
give identical records, plots, alerts and drawings (run_plain.digest). Also the realtime variant (last bar
unconfirmed, provisional sweep on) and the m17_prior_cell = "none" ablation switch. Preparation only: no
pre-registered statistic (VALIDATION_PLAN §1.1), no marker, tag, alert or outcome count.

TestRawCompareRegistry: sutr_engine.R72_KEYS / RAW_COMPARE list every R-72 comparison key a module reads (a scan of
the sutr_*.py sources and a plain run per key). TestStreaming: run_plain's streaming record writer gives the in-memory
digest and records. TestRawComparePreRound2 is retired (stale digests after ARCH §20.2 R-161, R-162, R-163; see its
docstring) and always skipped.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_engine_plain.py
"""
import ast
import contextlib
import glob
import io
import math
import os
import re
import shutil
import sys
import tempfile
import tokenize
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (P5, REF, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import refcommon as rc  # noqa: E402
import run_plain as RP  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_types as T  # noqa: E402

BARS = 500
#: audit keys that are flags or notes, not violations (sutr_debug.audit_m26)
AUDIT_INFO = ("pathChecked", "coneChecked", "anchorNotLastConfirmed")


def _have(name):
    try:
        rc.data_path(name)
        return True
    except (FileNotFoundError, OSError, ValueError):
        return False


@unittest.skipUnless(_have("NQ_1h"), "data lab NQ_1h not present")
class TestPlainRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = rc.load("NQ_1h").iloc[:BARS].reset_index(drop=True)
        cls.out, cls.eng, _ = RP.run_once(cls.df, "NQ", "60", {}, {})
        cls.out2, _, _ = RP.run_once(cls.df, "NQ", "60", {}, {})

    def test_completes_every_step(self):
        meta = self.out["meta"]
        self.assertEqual(meta["n"], BARS)
        self.assertIsNone(meta["upto"])
        self.assertEqual(meta["sutr_version"], E.SUTR_VERSION)
        self.assertGreater(meta["engineBars"], BARS - 20)          # bars 0-12 have no ATR14 (dataOK false)
        es = self.eng.es
        for n in ("m01", "m03", "m04", "m06", "m07", "m09", "m10", "m12", "m13", "m14", "m16", "m17", "m20", "m21",
                  "m24", "m25", "m26"):
            self.assertIsNotNone(getattr(es, n, None), n)
        self.assertEqual((getattr(es, "m22", None), getattr(es, "m23", None)), (None, None))     # G13: off by default
        self.assertFalse(meta["legacyM22M23"])
        self.assertEqual(set(self.out["drawings"]), {"lines", "boxes", "labels", "polylines"})

    def test_every_record_field_and_plot(self):
        rec, plots = self.out["records"], self.out["plots"]
        self.assertEqual(set(rec), {f.name for f in E.RECORD_FIELDS})
        for name, vals in rec.items():
            self.assertEqual(len(vals), BARS, name)
        want = [f.title for f in E.plot_fields()]
        self.assertEqual(list(plots), want)
        self.assertEqual(sorted(want), sorted(f.title for f in E.RECORD_FIELDS if f.plot))
        self.assertEqual(len([t for t in want if not t.startswith(("_p ", "t5 "))]), 14)     # ARCH §13.6 as amended by R-106
        # the kinds: SERIES on every bar, ENGINE 0/1, EVENT default off engine bars (newMask: R-162 (b)), PERSIST carried
        eng = rec["engine"]
        self.assertEqual(sum(eng), self.out["meta"]["engineBars"])
        for f in E.RECORD_FIELDS:
            if f.kind == E.EVENT:
                for i in range(BARS):
                    if not eng[i]:
                        v, d = rec[f.name][i], f.default
                        if f.name == "newMask":              # ARCH §20.2 R-162 (b): what Phase A delivers on the bar
                            d = sum(int(self.eng.ctx.series[f"m13_{k}"][i] > 0) << j for j, k in
                                    enumerate(("pdNew", "pwNew", "pmNew", "newH", "newS", "newE")))
                        same = (v == d) or (isinstance(v, float) and isinstance(d, float) and math.isnan(v)
                                            and math.isnan(d))
                        self.assertTrue(same, (f.name, i, v))
        # the ATR14 probe is the Phase A series
        a = self.eng.ctx.series["atr14"]
        self.assertTrue(all((math.isnan(x) and math.isnan(y)) or x == y for x, y in zip(rec["atr14"], a)))

    def test_invariants_zero_and_audit_clean(self):
        inv = self.eng.es.m26.inv
        self.assertEqual({k: v for k, v in inv.items() if v}, {})
        self.assertTrue(all(v == 0 for v in self.out["records"]["invHits"]))
        self.assertEqual({k: v for k, v in self.eng.es.m06.inv.items() if v}, {})
        aud = self.out["meta"]["audit"]
        self.assertIsNotNone(aud)
        self.assertEqual({k: v for k, v in aud.items() if v and k not in AUDIT_INFO}, {})

    def test_deterministic(self):
        self.assertEqual(RP.digest(self.out), RP.digest(self.out2))

    def test_realtime_last_bar_and_prior_switch(self):
        sc = {"symbol": "NQ", "tf": "60"}
        out = E.run(self.df, sc, False, inputs={"provSweep": True})
        rec = out["records"]
        self.assertEqual(rec["confirmed"][-1], 0)
        self.assertEqual(rec["engine"][-1], 0)
        for f in E.RECORD_FIELDS:                                 # PERSIST fields carry the last engine bar
            if f.kind == E.PERSIST:
                a, b = rec[f.name][-1], rec[f.name][-2]
                self.assertTrue(a == b or (a != a and b != b), f.name)
        none = E.run(self.df, dict(sc, m17_prior_cell="none"), True)
        self.assertTrue(all(c == int(T.PriorCell.NONE) for c in none["records"]["priorCell"]))
        self.assertEqual(none["meta"]["n"], BARS)

    def test_raw_compare_scenario(self):
        # ARCH §20.2 R-72 / DEV-51 (rulings F-4): RAW_COMPARE switches every comparison key to PineTS's raw rule; the
        # run completes with the same record schema and invariants 0. On tick-grid NQ prices the two modes agree on
        # the selection outputs of these 500 bars (no near-tie within 5e-10 decides anything here).
        self.assertEqual(sorted(E.RAW_COMPARE), sorted(set(E.RAW_COMPARE)))
        self.assertTrue(all(v == "raw" for v in E.RAW_COMPARE.values()))
        out = E.run(self.df, {"symbol": "NQ", "tf": "60", **E.RAW_COMPARE}, True)
        rec = out["records"]
        self.assertEqual(set(rec), set(self.out["records"]))
        self.assertTrue(all(v == 0 for v in rec["invHits"]))
        for name in ("sgState", "tgtKey0Up", "tgtKey0Dn", "engine", "dataOK", "gapBar"):
            self.assertEqual(rec[name], self.out["records"][name], name)


@unittest.skipUnless(_have("NQ_1h"), "NQ_1h data missing")
class TestLevelLearner(unittest.TestCase):
    """VALIDATION_PLAN V-LEARN / X-LEARN, ARCH §17.5 group 11 (sutr_calibration AC-20): level learner Off.

    1,500 NQ 1h bars, the first span on which the OE50 shift is non-zero (Auto: p_disp != clamp(p_prior) on 791
    bars). Off: p_disp = clamp(p_prior, 0.01, 0.99) on every bar; targets, DS, distances, markers, states, reasons
    and alerts are bit-identical to Auto; only pDisp and the K3 / K4 readouts (calS, calV, calDeff, reach) may move.
    Preparation only: nothing is counted or scored."""
    N = 1500
    MAY_DIFFER = {"pDispUp", "pDispDn", "calS", "calV", "calDeff", "calG", "calN", "calK", "k4On", "reachUp",
                  "reachDn", "gateBits"}

    @classmethod
    def setUpClass(cls):
        df = rc.load("NQ_1h").iloc[:cls.N].reset_index(drop=True)
        cls.auto, _, _ = RP.run_once(df, "NQ", "60", {}, {})
        cls.off, cls.eng, _ = RP.run_once(df, "NQ", "60", {"levelLearner": "Off"}, {})

    @staticmethod
    def _same(a, b):
        return all(x == y or (isinstance(x, float) and isinstance(y, float) and math.isnan(x) and math.isnan(y))
                   for x, y in zip(a, b)) and len(a) == len(b)

    def test_off_freezes_prior(self):
        ra, ro = self.auto["records"], self.off["records"]
        self.assertFalse(self.eng.es.m21.learnerOn)
        cl = lambda q: min(max(q, 0.01), 0.99)
        shifted = sum(1 for p, q in zip(ra["pDispUp"], ra["pPriorUp"])
                      if not (math.isnan(p) or math.isnan(q)) and p != cl(q))
        self.assertGreater(shifted, 0)                               # the learner is live on this span under Auto
        for s in ("Up", "Dn"):
            for p, q in zip(ro["pDisp" + s], ro["pPrior" + s]):
                if math.isnan(p) or math.isnan(q):
                    self.assertTrue(math.isnan(p) and math.isnan(q))
                else:
                    self.assertEqual(p, cl(q))
        self.assertTrue(all(v == 0 for v in ro["invHits"]))

    def test_x_learn_identity(self):
        ra, ro = self.auto["records"], self.off["records"]
        self.assertEqual(set(ra), set(ro))
        moved = sorted(k for k in ra if not self._same(ra[k], ro[k]))
        self.assertTrue(set(moved) <= self.MAY_DIFFER, moved)
        for k in ("sgState", "markEvt", "tgtUp", "tgtDn", "tgtKey0Up", "tgtKey0Dn", "dsUp", "dsDn", "dUp", "dDn",
                  "alertMask", "reasonCode", "tradeStateUp", "tradeStateDn"):
            self.assertTrue(self._same(ra[k], ro[k]), k)
        self.assertEqual(self.auto["alerts"], self.off["alerts"])
        self.assertEqual(RP.digest({"plots": {}, "alerts": [], "records": {}, "drawings": self.auto["drawings"]}),
                         RP.digest({"plots": {}, "alerts": [], "records": {}, "drawings": self.off["drawings"]}))

    def test_bad_value_raises(self):
        import types
        import sutr_calibration as C
        self.assertTrue(C.learner_on(types.SimpleNamespace(inputs=T.Inputs())))
        self.assertTrue(C.learner_on(types.SimpleNamespace(inputs=T.Inputs(levelLearner="On"))))
        self.assertFalse(C.learner_on(types.SimpleNamespace(inputs=T.Inputs(levelLearner="Off"))))
        with self.assertRaises(ValueError):
            C.learner_on(types.SimpleNamespace(inputs=T.Inputs(levelLearner="Validated")))


# =====================================================================================================================
# R-72 comparison-key registry (ARCH §20.2 R-72, DEV-51 class (c); notes/r72_coverage.md)
# =====================================================================================================================
#: every scenario comparison key of the R-72 conversion with the module that reads it (group A, B and C notes)
R72_EXPECTED = {"m01_compare": "M01", "m02_compare": "M02", "m03_compare": "M03", "m04_compare": "M04",
                "m05_compare": "M05", "m06_compare": "M06", "m07_compare": "M07", "m08_compare": "M08",
                "m09_compare": "M09", "m10_compare": "M10", "m13_compare": "M13", "m17_compare": "M17",
                "m17_ds_count": "M17", "m18_compare": "M18", "m20_compare": "M20", "m21_compare": "M21",
                "m22_compare": "M22", "m23_compare": "M23", "m24_compare": "M24", "m25_compare": "M25",
                "m26_compare": "M26"}
#: pre-round-2 SUT-R (commit ecef1cd, record rows 1-114): run_plain.digest of a plain run on the full data-lab file.
#: There RAW_COMPARE and the default gave the same digest on both files (notes/r72_coverage.md group C).
PRE_ROUND2 = {"NQ_1h": ("NQ", "60", "d9663eb0e5962db63d243ed24576d987d0371f790d83d79628269b03b6da7559"),
              "ES_5m": ("ES", "5", "38d669b3b04a458d5b0473ab6a800f51dd8843a88e555b94e39a5056126c2bea")}
PRE_ROUND2_FIELDS = 114          # rows 115-133 are the R-67 export (ARCH §20.2 R-93), record-only
R94_FIELDS = ("etaStarUp", "etaStarDn", "eta50Up", "eta50Dn")   # rows 134-137 (ARCH §20.2 R-94), record-only


class TestRawCompareRegistry(unittest.TestCase):
    def test_registry_lists_every_switched_module(self):
        self.assertEqual(E.R72_KEYS, {k: (m,) for k, m in R72_EXPECTED.items()})
        self.assertEqual(E.RAW_COMPARE, {k: "raw" for k in R72_EXPECTED})
        self.assertEqual(sorted({m for ms in E.R72_KEYS.values() for m in ms}),
                         ["M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08", "M09", "M10", "M13", "M17", "M18",
                          "M20", "M21", "M22", "M23", "M24", "M25", "M26"])

    def test_every_key_read_in_the_sources_is_registered(self):
        # string tokens that are exactly a key (docstrings and comments name keys only inside longer text); the
        # registry file itself is left out
        found = {}
        for path in sorted(glob.glob(os.path.join(REF, "sutr_*.py"))):
            if os.path.basename(path) == "sutr_engine.py":
                continue
            with open(path, "rb") as f:
                for tok in tokenize.tokenize(f.readline):
                    if tok.type != tokenize.STRING:
                        continue
                    try:
                        v = ast.literal_eval(tok.string)
                    except (ValueError, SyntaxError):
                        continue
                    if isinstance(v, str) and re.fullmatch(r"m\d\d_(compare|ds_count)", v):
                        found.setdefault(v, set()).add(os.path.basename(path))
        self.assertEqual(set(found), set(E.R72_KEYS), found)

    @unittest.skipUnless(_have("NQ_1h"), "NQ_1h data missing")
    def test_raw_compare_reaches_every_module(self):
        # each key with an invalid value stops a plain run with a ValueError naming it: the module reads the key on
        # a plain run (80 NQ 1h bars, 67 engine bars); with RAW_COMPARE the run completes, invariants 0
        df = rc.load("NQ_1h").iloc[:80].reset_index(drop=True)
        sc = {"symbol": "NQ", "tf": "60", E.LEGACY_KEY: True}     # m22_ / m23_compare are read by M22 / M23 only (G13)
        for key in R72_EXPECTED:
            with self.assertRaisesRegex(ValueError, key):
                E.run(df, dict(sc, **{key: "bogus"}), True)
        out = E.run(df, dict(sc, **E.RAW_COMPARE), True)
        self.assertTrue(all(v == 0 for v in out["records"]["invHits"]))


class TestReachBucketCompare(unittest.TestCase):
    """R-72 verification: plots 9-10 bucket the displayed target's d with the K4 label rule, so they follow
    scenario m25_compare (before the fix they used tv9 whatever the scenario, and RAW_COMPARE left them in tv9)."""

    def _plot(self, name, scenario, d):
        from types import SimpleNamespace as NS
        fld = {f.name: f for f in E.RECORD_FIELDS}[name]
        side = "Up" if name == "reachUp" else "Dn"
        best = NS(dAtr=d)
        # bucket 3 = [1.25, 1.75) is off, bucket 4 = [1.75, 2.5) is on
        m21r = NS(k4On=True, gBucket={3: False, 4: True})
        m17 = NS(**{"pDisp" + side: 0.62, "best" + side: best})
        return fld.get(NS(scenario=scenario), None, None, NS(m21r=m21r, m17=m17))

    def test_near_tie_bucket_edge_follows_m25_compare(self):
        d = 1.75 - 3e-10                   # raw: bucket 3; nine digits: 1.75 -> bucket 4
        self.assertLess(d, 1.75)
        self.assertEqual(T.round9(d), 1.75)
        for name in ("reachUp", "reachDn"):
            self.assertEqual(self._plot(name, {}, d), 0.62)
            self.assertEqual(self._plot(name, {"m25_compare": "tv9"}, d), 0.62)
            self.assertTrue(math.isnan(self._plot(name, {"m25_compare": "raw"}, d)))
            self.assertTrue(math.isnan(self._plot(name, dict(E.RAW_COMPARE), d)))
            # away from the edge both modes agree
            self.assertEqual(self._plot(name, dict(E.RAW_COMPARE), 2.0), 0.62)
            self.assertTrue(math.isnan(self._plot(name, {}, 1.5)))
            with self.assertRaisesRegex(ValueError, "m25_compare"):
                self._plot(name, {"m25_compare": "bogus"}, d)


@unittest.skip("retired 2026-12-23: the stored pre-round-2 digests are stale after ARCH §20.2 R-161, R-162 and R-163; "
               "not re-based")
class TestRawComparePreRound2(unittest.TestCase):
    """RETIRED (2026-12-23), always skipped, also with SUTR_LONG=1. It compared a RAW_COMPARE run with stored digests of
    the SUT-R before R-72 round 2 (commit ecef1cd). ARCH §20.2 R-161 (hole test, s_k), R-162 (export on non-engine bars)
    and R-163 (HTF FVG arrival) change those fields on purpose, so the digests are stale. They are not re-based: a digest
    of the present code would prove nothing about that commit. Kept as the record of the proof in
    notes/r72_coverage.md; it is not a pass."""

    def test_pre_existing_fields_reproduce_the_pre_round2_digests(self):
        names = [f.name for f in E.RECORD_FIELDS]
        self.assertEqual(names[PRE_ROUND2_FIELDS - 1], "atr200")
        self.assertTrue(all(n.startswith("r67") or n in R94_FIELDS for n in names[PRE_ROUND2_FIELDS:]))
        self.assertFalse(any(f.plot for f in E.RECORD_FIELDS[PRE_ROUND2_FIELDS:]))
        keep = names[:PRE_ROUND2_FIELDS]
        for data, (sym, tf, want) in PRE_ROUND2.items():
            out, eng, _ = RP.run_once(RP.load(data), sym, tf, None, dict(E.RAW_COMPARE))
            self.assertEqual({k: v for k, v in eng.es.m26.inv.items() if v}, {}, data)
            out["records"] = {k: out["records"][k] for k in keep}
            self.assertEqual(RP.digest(out), want, data)


# =====================================================================================================================
# Streaming record writer (run_plain --digest-only / --stream-dir; notes/followups.md §4 item 5)
# =====================================================================================================================
@unittest.skipUnless(_have("NQ_1h"), "NQ_1h data missing")
class TestStreaming(unittest.TestCase):
    N = 300

    @classmethod
    def setUpClass(cls):
        cls.df = rc.load("NQ_1h").iloc[:cls.N].reset_index(drop=True)
        cls.mem, cls.eng_mem, dt = RP.run_once(cls.df, "NQ", "60", {}, {})
        cls.sum_mem = RP.summary(cls.mem, cls.eng_mem, dt)
        cls.dir = tempfile.mkdtemp(prefix="sutr_stream_test_")
        ctx = E.build_context(cls.df, {"symbol": "NQ", "tf": "60"}, True, {})
        cls.eng = RP.StreamEngine(ctx, cls.dir, chunk=37)       # 37: many chunks and a partial last one
        cls.out = cls.eng.run()
        cls.eng.finish()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_stream_digest_equals_the_in_memory_digest(self):
        want = RP.digest(self.mem)
        self.assertEqual(RP.digest_stream(self.mem), want)          # the chunked hash of in-memory lists
        self.assertEqual(RP.digest_stream(self.out), want)          # the streamed records
        self.assertEqual(RP.digest(self.out), want)                 # digest() iterates a StreamField too

    def test_streamed_records_and_summary(self):
        rec = self.out["records"]
        self.assertEqual(list(rec), [f.name for f in E.RECORD_FIELDS])
        for name, vals in self.mem["records"].items():
            sf = rec[name]
            self.assertIsInstance(sf, RP.StreamField)
            self.assertEqual(len(sf), self.N)
            self.assertEqual(RP.digest_stream({"records": {name: sf}, "plots": {}, "alerts": [], "drawings": {}}),
                             RP.digest({"records": {name: vals}, "plots": {}, "alerts": [], "drawings": {}}), name)
        for title, vals in self.out["plots"].items():
            self.assertIsInstance(vals, RP.StreamField, title)
        s = RP.summary(self.out, self.eng, 0.0)
        for k in ("n", "engineBars", "invHitsLast", "maxSizes", "r67", "digest", "recordFields", "plots",
                  "objectsNonMarker", "ops"):
            self.assertEqual(s[k], self.sum_mem[k], k)

    def test_stream_field_access_and_reader(self):
        sf, ref = self.out["records"]["nPool"], self.mem["records"]["nPool"]
        self.assertEqual((sf[-1], sf[0], sf[100], sf[-2], sf[5:9]), (ref[-1], ref[0], ref[100], ref[-2], ref[5:9]))
        with self.assertRaises(IndexError):
            sf[self.N]
        back = RP.read_stream(self.dir)
        self.assertEqual(list(back), list(self.out["records"]))
        self.assertEqual(list(back["nPool"]), ref)
        self.assertEqual(back["nPool"][-1], ref[-1])                # the reader scans for the last value
        self.assertEqual(len(back["r67Dec"]), self.N)
        self.assertEqual(list(back["r67Dec"]), self.mem["records"]["r67Dec"])

    def test_digest_only_cli(self):
        before = set(glob.glob(os.path.join(tempfile.gettempdir(), "sutr_stream1_*")))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_ = RP.main(["--data", "NQ_1h", "--bars", str(self.N), "--digest-only"])
        self.assertEqual(rc_, 0)
        txt = buf.getvalue()
        self.assertIn(RP.digest(self.mem), txt)
        self.assertIn('"records": "stream (deleted)"', txt)
        self.assertEqual(set(glob.glob(os.path.join(tempfile.gettempdir(), "sutr_stream1_*"))), before)


if __name__ == "__main__":
    unittest.main()
