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


if __name__ == "__main__":
    unittest.main()
