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
        self.assertEqual(hd7, ["            if l.id != keepA and l.id != keepB and wI < 0  // PLANTED PC-HD7 (scratch only; oldest first)"])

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


if __name__ == "__main__":
    unittest.main(verbosity=1)
