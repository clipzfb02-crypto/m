"""tests/test_engine_plain: a PLAIN SUT-R run (every provider file, no stand-ins) on 500 bars of NQ 1h.

Checks that the run completes through E0-E17, the live section, Phase C, the drawings and the M26 end-of-run audit;
that every record field (README "The per-bar record") holds one value per bar and every data-window plot of ARCH
§13.6 is exported; that every M26 invariant counter is 0 and the audit has no violation; and that two identical runs
give identical records, plots, alerts and drawings (run_plain.digest). Also the realtime variant (last bar
unconfirmed, provisional sweep on) and the m17_prior_cell = "none" ablation switch. Preparation only: no
pre-registered statistic (VALIDATION_PLAN §1.1), no marker, tag, alert or outcome count.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_engine_plain.py
"""
import math
import os
import sys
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
                  "m23", "m24", "m25", "m26"):
            self.assertIsNotNone(getattr(es, n, None), n)
        self.assertEqual(set(self.out["drawings"]), {"lines", "boxes", "labels", "polylines"})

    def test_every_record_field_and_plot(self):
        rec, plots = self.out["records"], self.out["plots"]
        self.assertEqual(set(rec), {f.name for f in E.RECORD_FIELDS})
        for name, vals in rec.items():
            self.assertEqual(len(vals), BARS, name)
        want = [f.title for f in E.RECORD_FIELDS if f.plot]
        self.assertEqual(list(plots), want)
        self.assertEqual(len([t for t in want if not t.startswith("_p ")]), 18)     # ARCH §13.6
        # the kinds: SERIES on every bar, ENGINE 0/1, EVENT default off engine bars, PERSIST carried
        eng = rec["engine"]
        self.assertEqual(sum(eng), self.out["meta"]["engineBars"])
        for f in E.RECORD_FIELDS:
            if f.kind == E.EVENT:
                for i in range(BARS):
                    if not eng[i]:
                        v, d = rec[f.name][i], f.default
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


if __name__ == "__main__":
    unittest.main()
