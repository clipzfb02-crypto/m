"""Unit tests of DEV-80 (C2 of the Draw Score ring class: the reference formula through PineTS 0.13.1's storage,
pinets_store.py) and DEV-82 (the M20 ring quantiles and the displayed band are different quantities, ARCH R-87).
Synthetic values only. GOLD holds (distance, exported eta*) pairs of a PineTS 0.13.1 run of the S20 build on the generated
stress file S01 (NONE cell, H = 60).

Run: $PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_store.py -v
"""
from __future__ import annotations

import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
for _p in (TOOLS, HERE, os.path.normpath(os.path.join(TOOLS, "..", "..", "phase5", "ref"))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pinets_store as PS  # noqa: E402
import ref_s10_prior as S10  # noqa: E402
import start_point_check as S  # noqa: E402
import test_start_point_dol as TD  # noqa: E402
import test_start_point_ring as TR  # noqa: E402

GOLD = [[0.6521328574807171, 2.1201460581], [1.0122051373991234, 1.6170339329], [1.1095914927671735, 1.5076753279], [1.1218740128029892, 1.494449646], [1.6407001439469584, 1.0185183718], [1.6797253650282373, 0.9876294402], [1.9097832859513044, 0.8152370306], [2.0095191747576497, 0.7449623331], [3.4125156320004195, -0.0765131864], [5.303546621374166, -0.9779463254]]


class TestStorage(unittest.TestCase):
    def test_store(self):
        self.assertEqual(PS.store(0.12345678905), 0.1234567891)     # half goes up
        self.assertEqual(PS.store(-0.00000000005), 0.0)
        self.assertEqual(PS.store(900720.12345678912), 900720.12345678912)   # at or above 2^53 / 1e10: kept
        self.assertTrue(math.isnan(PS.store(math.nan)))

    def test_gold_values_are_reproduced_exactly(self):
        for d, e in GOLD:
            self.assertEqual(PS.eta_star(d, 0.0, False, 60, S10), e)

    def test_plain_formula_misses_some_of_them(self):
        far = [d for d, e in GOLD if not S.rel_eq(e, float(S10.f_eta([d], 0.0, False, 60)[0]), S.ETA_TOL)]
        self.assertTrue(far)

    def test_storage_never_moves_the_formula_far(self):
        for k in range(1, 600):
            d = k / 100.0
            for res in (False, True):
                a = PS.eta_star(d, 0.13, res, 60, S10)
                b = float(S10.f_eta([d], 0.13 if res else 0.0, res, 60)[0])
                self.assertLess(abs(a - b), 1e-8)

    def test_lvr_matches_the_reference_within_storage(self):
        n = 300
        cl = [100 + math.sin(i * 1.3) + i * 0.01 for i in range(n)]
        hi, lo = [c + 0.5 + 0.1 * math.cos(i) for i, c in enumerate(cl)], [c - 0.4 for c in cl]
        a, b = PS.lvr_series(hi, lo, cl), S._lvr({"high": hi, "low": lo, "close": cl}, 0)
        self.assertTrue(all(math.isnan(x) == math.isnan(y) for x, y in zip(a, b)))
        self.assertLess(max(abs(x - y) for x, y in zip(a, b) if x == x), 1e-9)


class TestC2(unittest.TestCase):
    """C2 on a pair whose eta* is PineTS's, with the run's meta naming the tool."""

    def pair(self, meta, eta):
        p = TR.RingPair()
        for rec in (p.E, p.L):
            for s in ("Up", "Dn"):
                rec["etaStar" + s] = [math.nan if math.isnan(e) else eta(d) for d, e in
                                      zip(rec["d" + s], rec["etaStar" + s])]
        return S.check(p.run("e", meta=dict(meta)), p.run("l", meta=dict(meta)), offset=TR.D, H=TR.H, mode="FAST",
                       tail=TR.TAIL, ring="on")

    def c2(self, meta, eta):
        return TR.ring(self.pair(meta, eta))["C2"]

    def test_pinets_run(self):
        st = lambda d: PS.eta_star(d, 0.0, False, TR.H, S10)       # noqa: E731
        self.assertTrue(self.c2({"pinets": "0.13.1"}, st)["pass"])

    def test_planted_defects_just_above_the_tolerance(self):
        st = lambda d: PS.eta_star(d, 0.0, False, TR.H, S10)       # noqa: E731
        for bad in (lambda d: st(d) * (1 + 1.5e-9),                      # relative 1.5e-9
                    lambda d: PS.store(PS.eta_star(d * (1 + 1e-8), 0.0, False, TR.H, S10)),
                    lambda d: PS.store(1.000001 * st(d))):
            r = self.c2({"pinets": "0.13.1"}, bad)
            self.assertFalse(r["pass"])

    def test_unknown_version_and_sutr_use_the_plain_formula(self):
        plain = lambda d: TR.eta_of(d)                             # noqa: E731
        for meta in ({}, {"pinets": "9.9.9"}, {"sutr_version": "x", "pinets": "0.13.1"}):
            r = self.c2(meta, plain)
            self.assertTrue(r["pass"])
            self.assertEqual(r["earlier"]["reference"], "formula")


class TestM20Quantities(unittest.TestCase):
    def test_probe_title_names_the_ring(self):
        self.assertEqual(S.TITLE_TO_FIELD["t5 m20 q10H"], "q10Ring")
        self.assertEqual(S.TITLE_TO_FIELD["_p q10H"], "q10H")

    def test_ring_quantile_difference_fails_and_absence_is_not_run(self):
        p = TD.DolPair(n=2200, d=10, H=5, tail=50)
        self.assertEqual(p.hold().check()["m20"]["status"], "PASS")
        q = TD.DolPair(n=2200, d=10, H=5, tail=50)
        q.L["q50Ring"] = [0.1] * len(q.L["q50Ring"])
        self.assertEqual(q.hold().check()["m20"]["status"], "FAIL")
        r = TD.DolPair(n=2200, d=10, H=5, tail=50)
        del r.L["q50Ring"]
        m = r.hold().check()["m20"]
        self.assertEqual((m["binding"], m["status"]), (False, S.M20_NOT_RUN))
        self.assertIn("q50Ring", m["fields_not_compared"])


if __name__ == "__main__":
    unittest.main()
