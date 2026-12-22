"""Unit tests of SUT-R's native ARCH §20.2 R-94 / VALIDATION_PLAN DEV-53 export (record rows 134-137).

R-94: "When S20 removes the PARITY S10 plots, the T5 probe exports eta*+, eta*- and the engine-bar flag. SUT-R
exports them natively." DEV-53 builds the Draw Score ring class from those values (C1: the exported DS equals a
brute force over the run's own eta* on bar_index [t - 499, t], warm from bar 513, na below 100 values, round half up;
C2: eta* equals the reference formula at the run's own d of T). R-94 also gives ETA50 a verdict, so ETA50 is exported
per side.

Cases, all on SYNTHETIC bar series (no real data, no start-point check, no pre-registered statistic):
  * the declaration: record-only, eta* EVENT (NaN off engine bars), ETA50 PERSIST;
  * eta* on every engine bar equals the phase5 reference S10.f_eta at the bar's own d, lvr and prior cell, and is NaN
    exactly where the side has no target or the engine did not run;
  * ETA50 equals the reference S10.eta50 code at the bar's own d (999 = "> 120"), NaN with no target, carried on a
    non-engine (unconfirmed) bar;
  * C1 on SUT-R's own export: the reference brute force over (etaStarUp, etaStarDn, warm, engine) with SUT-R's count
    form (tv9_fix) reproduces dsUp / dsDn on every warm engine bar of a run long enough for the 500-bar window to
    evict (1,100 bars), and the brute force with the run's window differs from a full-history count (the window is
    live in the case);
The other record fields are unchanged by rows 134-137 (per-field digests on real-data single runs before and after,
notes/followups.md §4 item 8).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_r94_export.py -v
"""
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for _p in (P5, REF, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402

import ref_s10_prior as S10  # noqa: E402
import sutr_engine as E  # noqa: E402
from test_r67_export import walk  # noqa: E402

R94 = ("etaStarUp", "etaStarDn", "eta50Up", "eta50Dn")


def _isnan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


class TestR94Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = walk(1100, seed=5)
        cls.sc = {"symbol": "BTC", "tf": "60"}
        cls.out = E.run(cls.c, cls.sc, True)
        cls.rt = E.run(cls.c[:700], cls.sc, False)          # unconfirmed last bar: no engine run on it

    def test_declaration(self):
        by = E.RECORD_BY_NAME
        names = [f.name for f in E.RECORD_FIELDS]
        self.assertEqual(names[133:137], list(R94))           # rows 134-137, after the R-67 export; later rows append
        for n in R94:
            self.assertFalse(by[n].plot, n)
        self.assertEqual((by["etaStarUp"].kind, by["etaStarDn"].kind), (E.EVENT, E.EVENT))
        self.assertEqual((by["eta50Up"].kind, by["eta50Dn"].kind), (E.PERSIST, E.PERSIST))

    def test_eta_star_matches_reference_formula(self):
        r, H = self.out["records"], int(self.out["meta"]["H"])
        n_checked = 0
        for i in range(len(self.c)):
            for side in ("Up", "Dn"):
                e, d = r["etaStar" + side][i], r["d" + side][i]
                if not r["engine"][i] or _isnan(d):
                    self.assertTrue(_isnan(e), (i, side))
                    continue
                res = r["priorCell"][i] == 1
                want = float(S10.f_eta(np.array([d]), r["lvr"][i] if res else 0.0, res, H)[0])
                self.assertEqual(e, want, (i, side))
                n_checked += 1
        self.assertGreater(n_checked, 1500)

    def test_eta50_matches_reference_code(self):
        r = self.out["records"]
        seen = set()
        for i in range(len(self.c)):
            for side in ("Up", "Dn"):
                v, d = r["eta50" + side][i], r["d" + side][i]
                if _isnan(d):
                    self.assertTrue(_isnan(v), (i, side))
                    continue
                want = float(S10.eta50(np.array([d]), "nr", "tv9")[0])
                self.assertEqual(v, 999.0 if want == S10.ETA_GT120 else want, (i, side))
                seen.add(v)
        self.assertTrue(seen >= {5.0, 10.0}, seen)

    def test_non_engine_bar(self):
        r = self.rt["records"]
        self.assertEqual(r["engine"][-1], 0)
        self.assertTrue(_isnan(r["etaStarUp"][-1]) and _isnan(r["etaStarDn"][-1]))
        self.assertEqual((r["eta50Up"][-1], r["eta50Dn"][-1]), (r["eta50Up"][-2], r["eta50Dn"][-2]))

    def test_c1_brute_force_over_own_eta_reproduces_ds(self):
        r = self.out["records"]
        eu, ed = np.array(r["etaStarUp"], float), np.array(r["etaStarDn"], float)
        warm, eng = np.array(r["warm"], bool), np.array(r["engine"], bool)
        bf = S10.draw_score_bruteforce(eu, ed, warm, eng, count="tv9_fix")
        full = S10.draw_score_bruteforce(eu, ed, warm, eng, ring_bars=10 ** 6, count="tv9_fix")
        n_ds, differs = 0, 0
        for i in range(len(self.c)):
            if not (warm[i] and eng[i]):
                continue
            for side, b, f in (("dsUp", bf["ds_up"], full["ds_up"]), ("dsDn", bf["ds_dn"], full["ds_dn"])):
                got = r[side][i]
                self.assertEqual(_isnan(got), math.isnan(b[i]), (i, side))
                if not _isnan(got):
                    self.assertEqual(got, b[i], (i, side))
                    n_ds += 1
                    differs += int(f[i] != b[i])
        self.assertGreater(n_ds, 500)
        self.assertGreater(differs, 0)                         # the 500-bar window evicted values in this case


class TestDump(unittest.TestCase):
    """run_plain --dump (write_dump): a full-window dump and a later-start dump of the same SYNTHETIC window load in
    the checker with skip 0 / S, their own OHLC and the R-94 fields; the checker aligns them at offset d = S."""

    def test_full_and_later_dump_align(self):
        import tempfile
        import run_plain as RP
        sys.path.insert(0, os.path.normpath(os.path.join(REF, "..", "tools")))
        import start_point_check as SP
        c, sc, s = walk(300, seed=7), {"symbol": "BTC", "tf": "60"}, 120
        full = E.run(c, sc, True)
        late = E.run(c, {**sc, "skip": s}, True)
        with tempfile.TemporaryDirectory() as d:
            pf, pl = os.path.join(d, "full.json.gz"), os.path.join(d, "late.json")
            RP.write_dump(full, c, 0, pf)
            RP.write_dump(late, c, s, pl)
            a, b = SP.load_run(pf, "full"), SP.load_run(pl, "late")
        self.assertEqual((a.n, a.skip, b.n, b.skip), (300, 0, 300 - s, s))
        self.assertEqual(b.first_time, c[s]["openTime"])
        self.assertEqual(b.ohlc["time"][0], c[s]["openTime"])
        self.assertEqual(b.ohlc["close"][-1], c[-1]["close"])
        for n in R94:
            self.assertIn(n, a.rec)
        self.assertEqual(SP.Comparison._offset(a, b, None), s)
        with self.assertRaises(SP.InputError):                  # a wrong start row is refused (first bar time)
            RP.write_dump(late, c, s + 1, None)


class TestRingClassOnSutr(unittest.TestCase):
    """The checker's DEV-53 ring class on two SUT-R runs of one SYNTHETIC walk (a full run and an ECR-1 later start):
    C1 (each run's DS == the brute force over its own native eta*, SUT-R's tv9_fix count via meta.dsCount) and C2
    (eta* == ref_s10_prior's formula at the run's own d, lvr recomputed from OHLC) hold for both runs. No verdict
    on real data is computed anywhere."""

    def test_c1_c2_hold_on_native_exports(self):
        import tempfile
        import run_plain as RP
        sys.path.insert(0, os.path.normpath(os.path.join(REF, "..", "tools")))
        import start_point_check as SP
        c, sc, s = walk(1250, seed=9), {"symbol": "BTC", "tf": "60"}, 60
        with tempfile.TemporaryDirectory() as d:
            pf, pl = os.path.join(d, "full.json"), os.path.join(d, "late.json")
            RP.write_dump(E.run(c, sc, True), c, 0, pf)
            RP.write_dump(E.run(c, {**sc, "skip": s}, True), c, s, pl)
            rep = SP.check(pf, pl, tail=150, ring="on")
        rg = rep["identity"]["drawScore"]["ring"]
        self.assertEqual(rg["counts"], {"earlier": "tv9_fix", "later": "tv9_fix"})
        for k in ("earlier", "later"):
            self.assertTrue(rg["C1"][k]["pass"], rg["C1"])
            self.assertTrue(rg["C2"][k]["pass"], rg["C2"])
            self.assertGreater(rg["C2"][k]["checked"], 1000)
        self.assertIn("eta50", rep["outputs"])


if __name__ == "__main__":
    unittest.main()
