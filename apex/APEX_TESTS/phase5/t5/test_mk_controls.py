#!/usr/bin/env python3
"""Unit tests of mk_controls.py, the planted-control builder of the R-67 milestone control stage (ARCH §20.2 R-67;
VALIDATION_PLAN DEV-50, DEV-52; STEP_LOG "FOLLOW-UP for the S9 fixer" item 7).

Run: python -I apex/APEX_TESTS/phase5/t5/test_mk_controls.py   (the Phase 5 venv; pure standard library)

The real engine (apex/APEX_ULTIMATE.pine, the S10 era) and the S9 snapshot (apex/APEX_TESTS/phase5/snapshots/S9.pine,
the S9 era) are the bases: every anchor must occur in each exactly once. On the S9 snapshot the controls the lead built
(t5_analysis/lead/mk_controls.py) must come out byte-identical, so that their runs keep their keys; on the S10 engine
the planted lines of PC-1, PC-5, PC-HD5, PC-HD8 and the cap are the lead's, and PC-3, PC-HD7, D1 and D2 are the same
defects on S10's anchors.
"""
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mk_controls as M  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
ENGINE = os.path.join(ROOT, "apex", "APEX_ULTIMATE.pine")
S9SNAP = os.path.join(ROOT, "apex", "APEX_TESTS", "phase5", "snapshots", "S9.pine")
LEAD = os.path.join(HERE, "..", "t5_analysis", "lead", "mk_controls.py")
ALL_IDS = ["PC-1", "PC-3", "PC-5", "PC-HD5", "PC-HD7", "PC-HD8", "D1", "D2"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def planted(base, text):
    return [ln for ln in text.splitlines() if ln not in set(base.splitlines())]


class TestBuild(unittest.TestCase):
    """The S10 engine (the gate's base from S10 on)."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(ENGINE)
        cls.files = M.build(cls.src)

    def test_era(self):
        self.assertEqual(M.era(self.src), "S10")

    def test_every_variant_is_built(self):
        self.assertEqual(sorted(self.files), sorted(M.MANIFEST))
        self.assertEqual(sorted(v["id"] for v in M.MANIFEST.values() if v["role"] == "control"), sorted(ALL_IDS))

    def test_unmodified_copy_is_byte_identical(self):
        self.assertEqual(self.files["unmod"], self.src)

    def test_each_control_differs_from_its_twin_only_by_its_planted_lines(self):
        for k, ent in M.MANIFEST.items():
            if ent["role"] != "control":
                continue
            twin = self.files[ent["twin"]]
            add, rem = M.line_delta(twin, self.files[k])
            self.assertGreater(add, 0, k)
            plus = [ln for ln in self.files[k].splitlines() if ln not in set(twin.splitlines())]
            self.assertTrue(any("PLANTED " + ent["id"] in ln for ln in plus), (k, plus))

    def test_twin_of_pc_hd7_lowers_the_cap_only(self):
        self.assertEqual(M.line_delta(self.src, self.files["unmodc16"]), (1, 1))
        self.assertIn("const int   POOL_CAP    = 16 ", self.files["unmodc16"])
        self.assertIn("const int   POOL_CAP    = 16 ", self.files["hd7c16"])

    def test_d1_and_d2_text(self):
        d1, d2 = self.files["d1"], self.files["d2"]
        self.assertIn("var int          pcFirst  = time  // PLANTED D1", d1)
        self.assertIn("if l.dAtr >= BAND_LO and l.dAtr <= BAND_HI and l.formT >= pcFirst  // PLANTED D1", d1)
        self.assertEqual(M.line_delta(self.src, d1), (2, 1))
        self.assertIn("(bar_index % 2 == 0 ? ch + 1 : ch) : 1  // PLANTED D2", d2)
        self.assertEqual(M.line_delta(self.src, d2), (1, 1))

    def test_pc3_and_hd7_keep_both_protected_ids(self):
        pc3 = planted(self.src, self.files["pc3"])
        self.assertEqual(sum(1 for ln in pc3 if ln.rstrip().endswith("false, 0, na, false, -1, -1)")), 2)
        hd7 = planted(self.files["unmodc16"], self.files["hd7c16"])
        # S17 added dolId to the trim's protected ids; the S17-era branch keeps it and drops only the lead's check
        dol = " and l.id != dolId" if "l.id != dolId" in self.src else ""
        self.assertEqual(hd7, ["            if l.id != keepA and l.id != keepB" + dol + " and wI < 0  // PLANTED PC-HD7 (scratch only; oldest first)"])

    def test_other_planted_lines_are_the_leads(self):
        s9 = read(S9SNAP)
        f9 = M.build(s9)
        for k in ("pc1", "pc5", "hd5", "hd8", "unmodc16"):
            self.assertEqual(planted(self.src, self.files[k]), planted(s9, f9[k]), k)
        # PC-3: the lead's lines with the second protected id
        self.assertEqual(planted(self.src, self.files["pc3"]),
                         [ln.replace("false, -1)", "false, -1, -1)") for ln in planted(s9, f9["pc3"])])


class TestBuildS9(unittest.TestCase):
    """The S9 snapshot: the lead's controls byte-identical (their run keys unchanged)."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(S9SNAP)
        cls.files = M.build(cls.src)

    def test_era(self):
        self.assertEqual(M.era(self.src), "S9")

    def test_d1_and_d2_text(self):
        d1, d2 = self.files["d1"], self.files["d2"]
        self.assertIn("var int   pcFirst     = time  // PLANTED D1", d1)
        self.assertIn("and lv.dAtr < bD and lv.formT >= pcFirst  // PLANTED D1", d1)
        self.assertEqual(M.line_delta(self.src, d1), (2, 1))
        self.assertIn("(bar_index % 2 == 0 ? challN + 1 : challN)", d2)
        self.assertEqual(M.line_delta(self.src, d2), (1, 1))

    def test_lead_controls_unchanged(self):
        spec = importlib.util.spec_from_file_location("lead_mk_controls", LEAD)
        lead = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(lead)
        lf = lead.build(self.src)
        for k in ("unmod", "pc1", "pc3", "pc5", "hd5", "hd8", "unmodc16", "hd7c16"):
            self.assertEqual(lf[k], self.files[k], k)


class TestAnchors(unittest.TestCase):
    def setUp(self):
        self.src = read(ENGINE)

    def test_missing_anchor_stops(self):
        with self.assertRaises(M.AnchorError):
            M.build(self.src.replace(M.REG, "    if lqReg.size() > 0\n"))

    def test_duplicate_anchor_stops(self):
        with self.assertRaises(M.AnchorError):
            M.build(self.src + "\n" + M.CAP)

    def test_planted_base_stops(self):
        with self.assertRaises(M.AnchorError):
            M.build(self.src + "\n// PLANTED leftover\n")


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def man(self, out):
        with open(os.path.join(out, "manifest.json")) as f:
            return json.load(f)

    def test_all_and_manifest(self):
        out = os.path.join(self.dir, "all")
        self.assertEqual(M.main(["--base", ENGINE, "--out", out]), 0)
        m = self.man(out)
        self.assertEqual(sorted(m["variants"]), sorted(M.MANIFEST))
        self.assertEqual(m["base_sha256"], hashlib.sha256(read(ENGINE).encode()).hexdigest())
        for k, v in m["variants"].items():
            self.assertEqual(v["sha256"], hashlib.sha256(read(v["file"]).encode()).hexdigest(), k)
            self.assertEqual(v["role"], M.MANIFEST[k]["role"])
            if v["role"] == "control":
                self.assertIn(v["twin"], m["variants"])
        self.assertEqual(m["variants"]["hd7c16"]["twin"], "unmodc16")
        self.assertEqual(m["variants"]["hd7c16"]["datasets"], ["NQ60"])
        self.assertEqual(m["variants"]["d1"]["datasets"], ["NQ60", "ES5"])
        self.assertEqual(m["variants"]["unmod"]["sha256"], m["base_sha256"])
        self.assertEqual(m["era"], "S10")

    def test_subset_includes_twins(self):
        out = os.path.join(self.dir, "sub")
        self.assertEqual(M.main(["--base", ENGINE, "--out", out, "--controls", "PC-HD7,D2"]), 0)
        self.assertEqual(sorted(self.man(out)["variants"]), ["d2", "hd7c16", "unmod", "unmodc16"])

    def test_gate_line_controls(self):
        out = os.path.join(self.dir, "gate")
        self.assertEqual(M.main(["--base", ENGINE, "--out", out, "--controls", ",".join(ALL_IDS)]), 0)
        self.assertEqual(sorted(self.man(out)["variants"]), sorted(M.MANIFEST))

    def test_usage_errors(self):
        out = os.path.join(self.dir, "bad")
        self.assertEqual(M.main(["--base", ENGINE, "--out", out, "--controls", "PC-9"]), 2)
        self.assertEqual(M.main(["--base", ENGINE]), 2)
        self.assertEqual(M.main(["--bogus"]), 2)
        self.assertFalse(os.path.exists(os.path.join(out, "manifest.json")))



DS_IDS = ["PC-DS1", "PC-DS2", "PC-DS3", "PC-DS4", "PC-DS5", "PC-DS6"]


class TestBuildDS(unittest.TestCase):
    """R-94's Draw Score ring controls (STEP_LOG "ARCHITECT RULING R-94 (2026-12-11)", work list item 3)."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(ENGINE)
        cls.files = M.build_ds(cls.src)

    def test_every_ds_control_is_built(self):
        self.assertEqual(sorted(self.files), sorted(M.DS_MANIFEST))
        self.assertEqual(sorted(v["id"] for v in M.DS_MANIFEST.values()), DS_IDS)

    def test_manifest_clauses_and_datasets(self):
        want = {"ds1": "C1", "ds2": "C1", "ds3": "C1", "ds4": "C4", "ds5": "C1", "ds6": "C4-target"}
        for k, c in want.items():
            ent = M.DS_MANIFEST[k]
            self.assertEqual((ent["role"], ent["twin"], ent["clause"]), ("control", "unmod", c), k)
            self.assertEqual(ent["datasets"], ["ES5F"] if k == "ds4" else ["NQ60", "ES5F"], k)

    def test_each_control_differs_only_by_its_planted_lines(self):
        want = {"ds1": (1, 1), "ds2": (1, 1), "ds3": (3, 3), "ds4": (2, 1), "ds5": (1, 1), "ds6": (1, 1)}
        for k, text in self.files.items():
            self.assertEqual(M.line_delta(self.src, text), want[k], k)
            for ln in planted(self.src, text):
                self.assertIn("PLANTED " + M.DS_MANIFEST[k]["id"] + " ", ln, k)

    def test_planted_text(self):
        f = self.files
        self.assertIn("m.binary_search_leftmost(v)  // PLANTED PC-DS1", f["ds1"])
        self.assertIn("        if m.get(r) < v  // PLANTED PC-DS2", f["ds2"])
        self.assertEqual(f["ds3"].count("array.new<float>(DS_RING + 1, na)  // PLANTED PC-DS3"), 2)
        self.assertIn("m17.head := (m17.head + 1) % (DS_RING + 1)  // PLANTED PC-DS3", f["ds3"])
        self.assertIn("float pcA1k  = ta.rma(trB, 1000)  // PLANTED PC-DS4", f["ds4"])
        self.assertIn("math.log(atr14 / pcA1k) : na  // PLANTED PC-DS4", f["ds4"])
        self.assertIn("f_dsSlot(bar_index % 7 == 0 ? na : m17.eUp, bar_index % 7 == 0 ? na : m17.eDn)  // PLANTED PC-DS5",
                      f["ds5"])
        self.assertIn("(bar_index % 7 != 0 ? ch + 1 : ch) : 1  // PLANTED PC-DS6", f["ds6"])

    def test_s9_base_and_planted_base_stop(self):
        with self.assertRaises(M.AnchorError):
            M.build_ds(read(S9SNAP))
        with self.assertRaises(M.AnchorError):
            M.build_ds(self.src + "\n// PLANTED leftover\n")

    def test_missing_anchor_stops(self):
        with self.assertRaises(M.AnchorError):
            M.build_ds(self.src.replace("        if m.get(r) <= v\n", "        if v >= m.get(r)\n"))


class TestCliDS(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def man(self, out):
        with open(os.path.join(out, "manifest.json")) as f:
            return json.load(f)

    def test_ds_controls_only_when_named(self):
        out = os.path.join(self.dir, "ds")
        self.assertEqual(M.main(["--base", ENGINE, "--out", out, "--controls", ",".join(DS_IDS)]), 0)
        m = self.man(out)
        self.assertEqual(sorted(m["variants"]), sorted(["unmod"] + list(M.DS_MANIFEST)))
        self.assertEqual(m["variants"]["unmod"]["datasets"], ["NQ60", "ES5F"])
        self.assertEqual(m["variants"]["unmod"]["sha256"], m["base_sha256"])
        self.assertEqual(m["variants"]["ds6"]["clause"], "C4-target")
        for k, v in m["variants"].items():
            self.assertEqual(v["sha256"], hashlib.sha256(read(v["file"]).encode()).hexdigest(), k)

    def test_default_build_has_no_ds_control(self):
        out = os.path.join(self.dir, "all")
        self.assertEqual(M.main(["--base", ENGINE, "--out", out]), 0)
        m = self.man(out)
        self.assertFalse(set(m["variants"]) & set(M.DS_MANIFEST))
        self.assertEqual(m["variants"]["unmod"]["datasets"], ["NQ60", "ES5"])

    def test_mixed_stages_merge_the_unmod_datasets(self):
        out = os.path.join(self.dir, "mix")
        self.assertEqual(M.main(["--base", ENGINE, "--out", out, "--controls", "PC-1,PC-DS2"]), 0)
        m = self.man(out)
        self.assertEqual(sorted(m["variants"]), ["ds2", "pc1", "unmod"])
        self.assertEqual(m["variants"]["unmod"]["datasets"], ["NQ60", "ES5", "ES5F"])

    def test_ds_controls_on_the_s9_base_fail(self):
        out = os.path.join(self.dir, "s9")
        self.assertEqual(M.main(["--base", S9SNAP, "--out", out, "--controls", "PC-DS1"]), 2)


S16SNAP = os.path.join(ROOT, "apex", "APEX_TESTS", "phase5", "snapshots", "S16.pine")


class TestCZ1(unittest.TestCase):
    """PC-CZ1 (ARCH §20.2 R-106 item 9; BUILD_PLAN S16b): the hold length of R-19 reads bar_index parity. S17 removed
    R-19's hold (R-142), so PC-CZ1 is built on the S16 snapshot only (obsolete from S17; S20 logs it, not run)."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(S16SNAP)

    def test_not_buildable_on_the_current_engine(self):
        with self.assertRaises(M.AnchorError):
            M.make(read(ENGINE), ["PC-CZ1"])

    def test_built_only_when_named(self):
        self.assertNotIn("cz1", M.make(self.src, []))
        self.assertNotIn("cz1", M.make(self.src, ["PC-DS1"]))
        out = M.make(self.src, ["PC-CZ1"])
        self.assertEqual(sorted(out), ["cz1", "unmod"])
        self.assertEqual(out["unmod"][1]["datasets"], ["NQ60", "ES5"])

    def test_planted_line_and_manifest(self):
        text, ent = M.make(self.src, ["PC-CZ1"])["cz1"]
        p = planted(self.src, text)
        self.assertEqual(p, ["            if m17.czCh >= (bar_index % 2 == 0 ? CZ_BARS : CZ_BARS + 1)  // PLANTED PC-CZ1 "
                             "(scratch only; hold 2 or 3 bars by bar_index parity)"])
        self.assertEqual((ent["lines_added"], ent["lines_removed"]), (1, 1))
        self.assertEqual((ent["id"], ent["twin"], ent["datasets"]), ("PC-CZ1", "unmod", ["NQ60", "ES5"]))
        self.assertEqual(ent["must_detect"], ["NQ60 s1009", "ES5 s1009"])

    def test_gate_line_set_with_cz1(self):
        ids = ALL_IDS + ["PC-CZ1"]
        out = M.make(self.src, ids)
        self.assertEqual(sorted(out), sorted(list(M.MANIFEST) + ["cz1"]))
        self.assertTrue(all(out[k][0] == M.build(self.src)[k] for k in M.MANIFEST))

    def test_anchor_must_occur_once(self):
        with self.assertRaises(M.AnchorError):
            M.build_cz(self.src.replace(M.CZ_ANCHOR, ""))
        with self.assertRaises(M.AnchorError):
            M.build_cz(self.src + "\n" + M.CZ_ANCHOR)
        with self.assertRaises(M.AnchorError):
            M.build_cz(M.build_cz(self.src)["cz1"])


class TestHOLD1(unittest.TestCase):
    """PC-HOLD1 (ARCH §20.2 R-148; BUILD_PLAN S20): hCh off by one on one bar."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(ENGINE)

    def test_built_only_when_named(self):
        self.assertNotIn("hold1", M.make(self.src, []))
        out = M.make(self.src, ["PC-HOLD1"])
        self.assertEqual(sorted(out), ["hold1", "unmod"])
        self.assertEqual(out["unmod"][1]["datasets"], ["NQ60", "ES5"])

    def test_planted_lines_and_manifest(self):
        text, ent = M.make(self.src, ["PC-HOLD1"])["hold1"]
        p = planted(self.src, text)
        self.assertEqual(len(p), 4)
        self.assertTrue(all("PLANTED PC-HOLD1" in x for x in p))
        self.assertIn("m17.hCh += 1", "\n".join(p))
        self.assertEqual((ent["lines_added"], ent["lines_removed"]), (4, 0))
        self.assertEqual((ent["id"], ent["twin"], ent["datasets"]), ("PC-HOLD1", "unmod", ["NQ60", "ES5"]))
        self.assertEqual(ent["must_detect"], ["NQ60 s1009", "ES5 s1009"])
        self.assertEqual(ent["clause"], "DOL side −1/0/+1 [K2·L4]")

    def test_gate_line_set_with_hold1(self):
        out = M.make(self.src, ALL_IDS + ["PC-HOLD1"])
        self.assertEqual(sorted(out), sorted(list(M.MANIFEST) + ["hold1"]))
        self.assertTrue(all(out[k][0] == M.build(self.src)[k] for k in M.MANIFEST))

    def test_anchor_must_occur_once(self):
        with self.assertRaises(M.AnchorError):
            M.build_hold(self.src.replace(M.HOLD_ANCHOR, ""))
        with self.assertRaises(M.AnchorError):
            M.build_hold(M.build_hold(self.src)["hold1"])


class TestHOLDS(unittest.TestCase):
    """PC-HOLD2 ... PC-HOLD7 (ARCH §20.2 R-149; BUILD_PLAN S17b): one-anchor edits of the R-142 / R-144 code, run on
    the synthetic walks ("WALK") with probes/S17_hold_probe.pine and scored by tools/dol_hold_eval.py replay."""

    IDS = ["PC-HOLD%d" % i for i in range(2, 9)]

    @classmethod
    def setUpClass(cls):
        cls.src = read(ENGINE)
        cls.out = M.make(cls.src, cls.IDS)

    def test_built_only_when_named(self):
        self.assertFalse(any(k in M.make(self.src, []) for k in M.HOLDS_MANIFEST))
        self.assertEqual(sorted(self.out), sorted(list(M.HOLDS_MANIFEST) + ["unmod"]))
        self.assertEqual(self.out["unmod"][1]["datasets"], ["WALK"])
        one = M.make(self.src, ["PC-HOLD3"])
        self.assertEqual(sorted(one), ["hold3", "unmod"])

    def test_each_differs_from_its_twin_and_is_marked(self):
        for k in M.HOLDS_MANIFEST:
            text, ent = self.out[k]
            p = planted(self.src, text)
            self.assertTrue(p, k)
            self.assertTrue(all("PLANTED " + ent["id"] in x for x in p), k)
            self.assertEqual((ent["twin"], ent["datasets"]), ("unmod", ["WALK"]))
            self.assertGreater(ent["lines_added"], 0)

    def test_planted_text(self):
        g = lambda k: "\n".join(planted(self.src, self.out[k][0]))
        self.assertIn("N_HOLD   = N_CH + 1", g("hold2"))
        self.assertIn("HOLD_DELTA   = 0.15", g("hold3"))
        self.assertIn("rv.id != pcRiv4 ? 1 : m17.hCh + 1", g("hold4"))
        self.assertIn("rv.pPrior >= pcP5 + HOLD_DELTA", g("hold5"))
        self.assertIn("(bestLv.oTop + bestLv.oBot) / 2.0", g("hold6"))
        self.assertIn("hPrev.hit := false", g("hold7"))
        self.assertIn("? f_rankFirst(c, l) : f_rankFirst(l, c)", g("hold8"))
        self.assertEqual((self.out["hold8"][1]["lines_added"], self.out["hold8"][1]["lines_removed"]), (1, 1))
        self.assertEqual((self.out["hold7"][1]["lines_added"], self.out["hold7"][1]["lines_removed"]), (1, 1))

    def test_gate_line_set_unchanged(self):
        out = M.make(self.src, ALL_IDS + ["PC-HOLD1"])
        self.assertFalse(any(k in out for k in M.HOLDS_MANIFEST))

    def test_anchors_must_occur_once(self):
        for a in (M.NHOLD_ANCHOR, M.DELTA_ANCHOR, M.HOLD_ANCHOR, M.REACH_ANCHOR, M.HIT_ANCHOR):
            self.assertEqual(self.src.count(a), 1, a)
            with self.assertRaises(M.AnchorError):
                M.build_holds(self.src.replace(a, ""))
        with self.assertRaises(M.AnchorError):
            M.build_holds(self.out["hold2"][0])


if __name__ == "__main__":
    unittest.main(verbosity=1)
