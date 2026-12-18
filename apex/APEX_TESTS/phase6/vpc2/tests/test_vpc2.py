"""Known-answer unit tests for phase6/vpc2/vpc2.py (VP-C2 SUT-P constructed-input fixtures, gap G9).

Synthetic only (DATA_TOUCH): no file under apex/validation/data/ is read. The end-to-end cases run PineTS on
tests/fixtures/twin.pine (a small script written from the specification) and on planted-defect copies of it, with the
tool's own seeded synthetic bars; the S12 cases run the frozen S12 snapshot (read only; a mutated copy goes to a temp
dir). Node cases are skipped when node or apex/validation/pine/run_pinets.mjs is absent.

Run: <venv python> -I apex/APEX_TESTS/phase6/vpc2/tests/test_vpc2.py -v        (about 1-2 min, most of it PineTS)
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
VPC2 = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, VPC2)

import vpc2 as V  # noqa: E402

TWIN = os.path.join(HERE, "fixtures", "twin.pine")
S12 = V.DEFAULT_PINE
HAVE_NODE = shutil.which("node") is not None and os.path.isfile(V.RUN_PINETS)
ITEMS = {it.iid: it for it in V.build_items(V.build_configs(True))}


def item(iid):
    return ITEMS[iid]


class TestReferenceTable(unittest.TestCase):
    """The fixture references reproduce the values the VP-C2 row and the EX lines print."""

    def test_vp_row_values(self):
        self.assertEqual(round(item("p0_root_H60").ref, 3), 3.265)
        self.assertAlmostEqual(item("p0_root_H60").ref, V.MR.Phi_inv(0.75) * 0.625 * math.sqrt(60), places=12)
        self.assertEqual(round(item("res_root_lvr0").ref, 3), 3.397)
        self.assertEqual(round(item("dapp_H60").ref, 3), 3.405)
        self.assertAlmostEqual(item("dapp_H60").ref, 0.33 * 60 ** 0.57, places=14)
        self.assertEqual(round(item("dstar").ref, 4), 0.0485)
        self.assertEqual(round(item("u_over_n_5180").ref, 4), 0.0500)
        self.assertEqual(round(item("u_over_n_5180").ref, 5), 0.04996)          # EX-19's print
        self.assertAlmostEqual(item("p0_at_root_H60").ref, 0.5, places=12)
        self.assertAlmostEqual(item("res_at_root_lvr0").ref, 0.5, places=12)

    def test_binding_set(self):
        b = [it for it in ITEMS.values() if it.binding]
        ids = {it.iid for it in b}
        for k in ("p0_root_H60", "p0_at_root_H60", "res_root_lvr0", "res_at_root_lvr0", "dapp_H60", "dstar",
                  "u_over_n_5180", "eta50_0.4", "eta50_4.7", "eta50_edge80_lo", "eta50_clamp_7.5"):
            self.assertIn(k, ids)
        for k in ("p0_root_H20", "res_root_lvrp03", "u_10", "u_na", "sp_H60_1h", "wcal_H60_1h", "cfg_H_H60_1h",
                  "eta50_na", "res_monotone", "dapp_H20"):
            self.assertFalse(item(k).binding, k)
        n_geo = len(V.build_configs(True))
        self.assertEqual(n_geo, 42)                                            # 8 H × 5 TF + 2 Custom W_cal rows
        self.assertEqual(sum(1 for i in ids if i.startswith(("wblk_", "bmax_", "qmax_"))), 3 * n_geo)
        self.assertEqual(len(b), 158)        # 7 for the five VP-row formulas (2 roots + 2 at-root) + 126 EX-21 + 25 ETA50
        self.assertFalse(any("be" in i and "example" in i for i in ids))      # DEV-56: no BE example
        self.assertEqual(V.OOS_ITEMS[0]["status"], V.OOS)

    def test_ex21_matches_published_text(self):
        """Every W_blk / B_max / pending reference equals the EX-21 row printed in apex_math_examples.out.txt."""
        with open(V.MATH_OUT) as fh:
            txt = fh.read()
        rows = re.findall(r"^H=\s*(\d+): S_p=\s*(\d+) W_cal=([\d,]+) pending ≤\s*(\d+) \| (.*)$", txt, flags=re.M)
        self.assertEqual(len(rows), 8)
        seen = 0
        for H, sp, wc, pend, rest in rows:
            H = int(H)
            for tf, wblk, bmax in re.findall(r"(\w+): W_blk=\s*(\d+) B_max=\s*(\d+)", rest):
                cid = f"H{H}_{tf}"
                self.assertEqual(item(f"wblk_{cid}").ref, float(wblk), cid)
                self.assertEqual(item(f"bmax_{cid}").ref, float(bmax), cid)
                self.assertEqual(item(f"qmax_{cid}").ref, float(pend), cid)
                self.assertEqual(item(f"sp_{cid}").ref, float(sp), cid)
                self.assertEqual(item(f"wcal_{cid}").ref, float(wc.replace(",", "")), cid)
                seen += 1
        self.assertEqual(seen, 40)
        for tf in ("4h", "1D"):                                                 # the W_cal 20,000 lines
            m = re.search(rf"W_cal input 20,000, H=5, {tf}: W_blk formula \d+ → floored (\d+); B_max (\d+)", txt)
            self.assertIsNotNone(m, tf)
            self.assertEqual(item(f"wblk_H5_{tf}_W20000").ref, float(m.group(1)))
            self.assertEqual(item(f"bmax_H5_{tf}_W20000").ref, float(m.group(2)))
        # AI-V1: the pending bound is 210 at H = 40, 182 at H = 60; B_max <= 253 everywhere
        self.assertEqual(item("qmax_H40_1h").ref, 210.0)
        self.assertEqual(item("qmax_H60_1h").ref, 182.0)
        self.assertTrue(all(it.ref <= 253 for k, it in ITEMS.items() if k.startswith("bmax_")))

    def test_eta50_matches_ex12(self):
        with open(V.MATH_OUT) as fh:
            txt = fh.read()
        rows = re.findall(r"^d=([\d.]+): .* → ETA50 = (> 120 bars|\d+)$", txt, flags=re.M)
        self.assertEqual(len(rows), 6)
        for d, e in rows:
            want = 999.0 if e.startswith(">") else float(e)
            self.assertEqual(item(f"eta50_{float(d):g}").ref, want, d)

    def test_eta50_edges_and_clamp(self):
        c = V.MR.Phi_inv(0.75) * 0.625
        self.assertAlmostEqual(c, 0.42156, places=5)                          # R-37's literal
        grid = [5, 10, 20, 40, 60, 80, 100, 120, 999]
        for k, h in enumerate(V.H_GRID_ALL):
            self.assertEqual(item(f"eta50_edge{h}_lo").ref, float(h))
            self.assertEqual(item(f"eta50_edge{h}_hi").ref, float(grid[k + 1]))
        self.assertEqual(V.ref_eta50(0.1), 5)
        self.assertEqual(V.ref_eta50(6.0), 999)
        self.assertEqual(V.ref_eta50(7.5), 999)
        self.assertIsNone(V.ref_eta50(None))
        self.assertEqual(sum(1 for k in ITEMS if k.startswith("eta50_edge")), 16)    # every edge is in the band

    def test_inputs_for_h(self):
        self.assertEqual(V.h_inputs(60), {"Horizon": "60"})
        self.assertEqual(V.h_inputs(5), {"Trading Style": "Custom", "Horizon": "5 (Custom style)"})
        c = V.Config("x", "4h", 5, wcal_custom=20000)
        self.assertEqual(c.inputs()["Calibration Window"], "Custom")
        self.assertEqual(c.inputs()["Window Bars"], 20000)


class TestCompare(unittest.TestCase):
    def mk(self, ref, kind="float", printed=None):
        return V.Item("t", "vp", "w", "x", (), ref, "c", kind=kind, printed=printed)

    def test_relative_boundary(self):
        it = self.mk(2.0)
        self.assertEqual(V.compare(it, 2.0 * (1 + 0.999e-6))[0], V.PASS)
        self.assertEqual(V.compare(it, 2.0 * (1 - 0.999e-6))[0], V.PASS)
        self.assertEqual(V.compare(it, 2.0 * (1 + 1.01e-6))[0], V.FAIL)
        self.assertEqual(V.compare(it, 2.0 * (1 - 1.01e-6))[0], V.FAIL)

    def test_printed_rounding(self):
        it = self.mk(3.26535946, printed=(3.265, 3))
        self.assertEqual(V.compare(it, 3.2653591888)[0], V.PASS)
        it2 = self.mk(3.2656, printed=(3.265, 3))                             # a reference that does not round to it
        self.assertEqual(V.compare(it2, 3.2656)[0], V.FAIL)

    def test_int_exact(self):
        it = self.mk(240.0, kind="int")
        self.assertEqual(V.compare(it, 240)[0], V.PASS)
        self.assertEqual(V.compare(it, 240.0000001)[0], V.FAIL)
        self.assertEqual(V.compare(it, 241)[0], V.FAIL)

    def test_na_and_bad_values(self):
        self.assertEqual(V.compare(self.mk(None), None)[0], V.PASS)
        self.assertEqual(V.compare(self.mk(None), 0.0)[0], V.FAIL)
        self.assertEqual(V.compare(self.mk(1.0), None)[0], V.FAIL)
        self.assertEqual(V.compare(self.mk(1.0), float("nan"))[0], V.FAIL)
        self.assertEqual(V.compare(self.mk(1.0), True)[0], V.FAIL)
        self.assertEqual(V.compare(self.mk(1.0), "1.0")[0], V.FAIL)

    def test_zero_reference(self):
        self.assertEqual(V.compare(self.mk(0.0, kind="int"), 0)[0], V.PASS)
        self.assertEqual(V.compare(self.mk(0.0), 5e-7)[0], V.PASS)
        self.assertEqual(V.compare(self.mk(0.0), 2e-6)[0], V.FAIL)


class TestPineText(unittest.TestCase):
    SRC = "\n".join([
        "//@version=6",
        'indicator("x")',
        "const float PR_B1 = -1.053   // f_calU(float v) => (a comment, not a definition)",
        "float PR_B2=-0.174",
        "int    H       = 60",
        "var float CAL_WBLK = 0.0",
        "f_p0(float d, int h) =>",
        "    d",
        "f_eta50(float d) => d",
        "    CAL_BMAX = 3",                 # indented: not global
        "// CAL_QMAX = 1",
        's = "f_pPrior(x) => // not code"',
        "H_DAPP == 3",                      # a comparison, not a definition
        "array<float> CAL_W = array.new<float>()",
    ])

    def test_strip_comments_keeps_strings(self):
        t = V.strip_comments('a = "x // y" // z\nb = 1 // c')
        self.assertEqual(t, 'a = "x // y"\nb = 1')

    def test_find_bindings(self):
        f = V.find_bindings(self.SRC)
        self.assertTrue(f["PR_B1"])
        self.assertTrue(f["PR_B2"])
        self.assertTrue(f["H"])
        self.assertTrue(f["CAL_WBLK"])
        self.assertTrue(f["f_p0"])
        self.assertTrue(f["f_eta50"])
        self.assertTrue(f["CAL_W"])
        self.assertFalse(f["f_calU"])        # only in a comment
        self.assertFalse(f["CAL_BMAX"])      # indented
        self.assertFalse(f["CAL_QMAX"])      # commented out
        self.assertFalse(f["f_pPrior"])      # only inside a string
        self.assertFalse(f["H_DAPP"])        # == is not =

    def test_s12_has_every_binding(self):
        with open(S12) as fh:
            f = V.find_bindings(fh.read())
        self.assertEqual([k for k, v in f.items() if not v], [])

    def test_probe_text(self):
        have = {k: True for k in V.BINDINGS}
        have["f_calU"] = False
        cfg = V.Config("H60_1h", "1h", 60, primary=True)
        items = V.build_items(V.build_configs(True))
        txt, mine = V.probe_text(items, have, cfg)
        self.assertTrue(all(it.cfg == "H60_1h" for it in mine))
        self.assertFalse(any("f_calU" in it.need for it in mine))
        self.assertNotIn("f_calU", txt)
        self.assertIn('"VPC2|p0_root_H60"', txt)
        self.assertEqual(txt.count("vpc2_root_p0none() =>"), 1)
        self.assertIn("if barstate.islast", txt)
        self.assertEqual(txt.count("plot("), len(mine))
        other = V.Config("H5_4h", "4h", 5)
        txt2, mine2 = V.probe_text(items, have, other)
        self.assertEqual({it.iid for it in mine2},
                         {"wblk_H5_4h", "bmax_H5_4h", "qmax_H5_4h", "sp_H5_4h", "wcal_H5_4h", "floats_H5_4h",
                          "cfg_H_H5_4h", "cfg_BD_H5_4h"})


class TestHarnessPieces(unittest.TestCase):
    def test_synthetic_bars(self):
        a = V.synthetic_bars("1h", 60)
        b = V.synthetic_bars("1h", 60)
        self.assertEqual(a, b)                                                # seeded
        self.assertNotEqual(a, V.synthetic_bars("4h", 60))
        self.assertEqual(len(a), 60)
        for i, r in enumerate(a):
            self.assertLessEqual(r["low"], min(r["open"], r["close"]))
            self.assertGreaterEqual(r["high"], max(r["open"], r["close"]))
            self.assertEqual(r["closeTime"] - r["openTime"], 3_600_000 - 1)
            if i:
                self.assertEqual(r["openTime"] - a[i - 1]["openTime"], 3_600_000)
                self.assertEqual(r["open"], a[i - 1]["close"])

    def test_verdict(self):
        def row(st, b=True):
            return {"binding": b, "status": st, "iid": "x", "reason": "r"}
        self.assertEqual(V.verdict([row(V.PASS), row(V.FAIL, False)], True)[0], V.PASS)
        self.assertEqual(V.verdict([row(V.PASS), row(V.FAIL)], True)[0], V.FAIL)
        self.assertEqual(V.verdict([row(V.MISSING), row(V.ERROR)], True)[0], V.FAIL)
        self.assertEqual(V.verdict([row(V.PASS), row(V.ERROR)], True)[0], V.ERROR)
        self.assertEqual(V.verdict([row(V.PASS), row(V.NOT_RUN)], False)[0], V.NOT_RUN)
        self.assertEqual(V.verdict([row(V.PASS)], False)[0], V.NOT_RUN)

    def test_select_configs(self):
        c, full = V.select_configs(None)
        self.assertTrue(full)
        self.assertEqual(len(c), 42)
        c, full = V.select_configs(["primary", "H5_4h"])
        self.assertFalse(full)
        self.assertEqual([x.cid for x in c], ["H60_1h", "H5_4h"])
        with self.assertRaises(ValueError):
            V.select_configs(["H7_1h"])

    def test_data_lab_paths(self):
        self.assertTrue(V.inside_data_lab(os.path.join(V.DATA_DIR, "NQ_1h.csv.gz")))
        self.assertFalse(V.inside_data_lab(os.path.join(V.P6, "out", "vpc2", "x.json")))

    def test_vp_header(self):
        h = V.vp_header()
        self.assertEqual(h["vp_head482_sha256"], "95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3")
        self.assertTrue(h["frozen_head_matches"])

    def test_cli_no_pine_and_list(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "v.json")
            p = subprocess.run([sys.executable, "-I", os.path.join(VPC2, "vpc2.py"), "--pine",
                                os.path.join(td, "none.pine"), "--out", out], capture_output=True, text=True)
            self.assertEqual(p.returncode, 3, p.stderr)
            with open(out) as fh:
                self.assertEqual(json.load(fh)["families"], {"VP-C2": "NOT RUN"})
            self.assertTrue(os.path.isfile(os.path.join(td, "v.md")))
            p = subprocess.run([sys.executable, "-I", os.path.join(VPC2, "vpc2.py"), "--list"], capture_output=True,
                               text=True)
            self.assertEqual(p.returncode, 0)
            self.assertIn("p0_root_H60", p.stdout)
            self.assertIn(V.OOS, p.stdout)

    def test_refuses_data_lab_out(self):
        if not HAVE_NODE:
            self.skipTest("node absent")
        with self.assertRaises(SystemExit):
            V.run_all(TWIN, os.path.join(V.DATA_DIR, "vpc2_never.json"), only=["primary"])
        self.assertFalse(os.path.exists(os.path.join(V.DATA_DIR, "vpc2_never.json")))


# ------------------------------------------------------------------------------------------- end to end (PineTS)
DEFECTS = {
    # name: (old, new, binding items that must FAIL, items that must still PASS)
    "sigma": ("const float SIGMA1    = 0.625", "const float SIGMA1    = 0.626",
              ["p0_root_H60", "p0_at_root_H60"], ["res_root_lvr0", "dstar", "u_over_n_5180", "bmax_H60_1h"]),
    "bmax_slack": ("math.ceil(CAL_W / CAL_WBLK) + 3", "math.ceil(CAL_W / CAL_WBLK) + 2",
                   ["bmax_H60_1h", "bmax_H5_1m", "bmax_H5_1D_W20000", "bmax_H120_4h"], ["wblk_H60_1h", "qmax_H60_1h"]),
    "wblk_floor": (", math.ceil(CAL_W / 250.0))", ", 0.0)",
                   ["wblk_H5_4h_W20000", "wblk_H5_1D_W20000", "bmax_H5_4h_W20000", "wblk_H5_1h"],
                   ["wblk_H60_1h", "wblk_H10_1h", "bmax_H60_1h"]),
    "pending_floor": ("14 * (math.ceil(H / float(H_SP)) + 1)", "14 * (math.floor(H / float(H_SP)) + 1)",
                      ["qmax_H40_1h", "qmax_H80_5m", "qmax_H100_1m"], ["qmax_H60_1h", "qmax_H20_1h", "qmax_H120_4h"]),
    "eta_rung80": ("f_p0(x, 80) >= 0.5 ? 80 : ", "",
                   ["eta50_edge60_hi", "eta50_edge80_lo"], ["eta50_0.4", "eta50_3", "eta50_4.6", "eta50_4.7"]),
    "research_b2": ("const float PR_B2     = -0.174", "const float PR_B2     = -0.175",
                    ["res_root_lvr0", "dstar"], ["p0_root_H60", "u_over_n_5180"]),
    "cs_alpha": ("const float CAL_CSA   = 0.05", "const float CAL_CSA   = 0.1", ["u_over_n_5180"], ["p0_root_H60"]),
    "dapp_exp": ("0.33 * math.pow(H, 0.57)", "0.33 * math.pow(H, 0.575)", ["dapp_H60"], ["p0_root_H60"]),
}


@unittest.skipUnless(HAVE_NODE, "node or run_pinets.mjs absent")
class TestEndToEndTwin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.mkdtemp(prefix="vpc2_test_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def run_twin(self, name, src, only=None):
        p = os.path.join(self.td, f"{name}.pine")
        with open(p, "w") as fh:
            fh.write(src)
        out = os.path.join(self.td, name, "vpc2.json")
        rc, rep = V.run_all(p, out, jobs=4, only=only, timeout=300)
        return rc, rep, {r["iid"]: r for r in rep["items"]}

    def test_twin_full_pass(self):
        with open(TWIN) as fh:
            src = fh.read()
        rc, rep, rows = self.run_twin("clean", src)
        bad = [(k, r["status"], r["reason"]) for k, r in rows.items() if r["status"] != V.PASS]
        self.assertEqual(bad, [])
        self.assertEqual(rc, V.RC_PASS)
        self.assertEqual(rep["families"], {"VP-C2": "PASS"})
        self.assertEqual(rep["counts"]["binding_pass"], 158)
        self.assertEqual(len(rep["runs"]), 42)
        self.assertTrue(all(r["ok"] for r in rep["runs"]))
        self.assertTrue(all(r["iid"] != "be_example" for r in rep["items"]))
        # the SUT-P p0 root carries the NR erfc error (MATH: fractional error < 1.2e-7), far inside 1e-6
        self.assertLess(rows["p0_root_H60"]["rel_err"], 2e-7)
        self.assertGreater(rows["p0_root_H60"]["rel_err"], 0.0)

    def test_planted_defects(self):
        with open(TWIN) as fh:
            src = fh.read()
        for name, (old, new, must_fail, must_pass) in DEFECTS.items():
            with self.subTest(defect=name):
                self.assertEqual(src.count(old), 1, f"{name}: anchor not unique in twin.pine")
                cids = sorted({ITEMS[i].cfg for i in must_fail + must_pass})
                rc, rep, rows = self.run_twin(name, src.replace(old, new), only=cids)
                self.assertTrue(all(r["ok"] for r in rep["runs"]), rep["runs"])
                for i in must_fail:
                    self.assertEqual(rows[i]["status"], V.FAIL, f"{name}: {i} {rows[i]}")
                for i in must_pass:
                    self.assertEqual(rows[i]["status"], V.PASS, f"{name}: {i} {rows[i]}")
                self.assertEqual(rep["families"]["VP-C2"], V.FAIL)
                self.assertEqual(rc, V.RC_FAIL)

    def test_missing_identifier(self):
        with open(TWIN) as fh:
            src = fh.read().replace("f_calU(", "f_calV(")
        rc, rep, rows = self.run_twin("missing", src, only=["primary"])
        self.assertEqual(rows["u_over_n_5180"]["status"], V.MISSING)
        self.assertEqual(rows["p0_root_H60"]["status"], V.PASS)
        self.assertEqual(rep["families"]["VP-C2"], V.FAIL)
        self.assertEqual(rc, V.RC_FAIL)

    def test_run_error_is_error(self):
        with open(TWIN) as fh:
            src = fh.read().replace('plot(close, "close")', 'plot(close, "close")\nx = runtime.error("planted")')
        rc, rep, rows = self.run_twin("broken", src, only=["primary"])
        self.assertFalse(rep["runs"][0]["ok"])
        self.assertEqual(rows["p0_root_H60"]["status"], V.ERROR)
        self.assertEqual(rep["families"]["VP-C2"], V.ERROR)
        self.assertEqual(rc, V.RC_ERROR)

    def test_input_title_mismatch_is_error(self):
        """A renamed Horizon title leaves H at Auto (60): the H 20 run must not be judged (ERROR, rc 4)."""
        with open(TWIN) as fh:
            src = fh.read().replace('"Auto", "Horizon"', '"Auto", "Horizon (renamed)"')
        rc, rep, rows = self.run_twin("retitled", src, only=["H20_1h"])
        self.assertEqual(rows["cfg_H_H20_1h"]["status"], V.FAIL)
        self.assertEqual(rows["wblk_H20_1h"]["status"], V.ERROR)
        self.assertEqual(rows["qmax_H20_1h"]["status"], V.ERROR)
        self.assertEqual(rep["families"]["VP-C2"], V.ERROR)
        self.assertEqual(rc, V.RC_ERROR)

    def test_partial_is_not_run(self):
        with open(TWIN) as fh:
            src = fh.read()
        rc, rep, rows = self.run_twin("partial", src, only=["primary"])
        self.assertEqual(rep["families"]["VP-C2"], V.NOT_RUN)
        self.assertEqual(rc, V.RC_NOT_RUN)
        self.assertEqual(rows["p0_root_H60"]["status"], V.PASS)
        self.assertEqual(rows["bmax_H5_4h"]["status"], V.NOT_RUN)


@unittest.skipUnless(HAVE_NODE, "node or run_pinets.mjs absent")
class TestEndToEndS12(unittest.TestCase):
    """The S12 snapshot (SUT-P until S20), primary run only (about 3 s per run). The full 42-run grid is the CLI's
    job (README: 139/139 binding values PASS on S12)."""

    def test_s12_primary(self):
        with tempfile.TemporaryDirectory() as td:
            rc, rep = V.run_all(S12, os.path.join(td, "v.json"), only=["primary"], timeout=600)
            rows = {r["iid"]: r for r in rep["items"]}
            bad = [(k, r["status"], r["reason"]) for k, r in rows.items() if r["status"] not in (V.PASS, V.NOT_RUN)]
            self.assertEqual(bad, [])
            self.assertEqual(rc, V.RC_NOT_RUN)                                 # partial selection
            for k in ("p0_root_H60", "res_root_lvr0", "dapp_H60", "dstar", "u_over_n_5180", "wblk_H60_1h",
                      "bmax_H60_1h", "qmax_H60_1h", "eta50_4.7"):
                self.assertEqual(rows[k]["status"], V.PASS, k)

    def test_s12_planted_sigma(self):
        with open(S12) as fh:
            src = fh.read()
        old = "const float SIGMA1       = 0.625"
        self.assertEqual(src.count(old), 1)
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "S12_sigma.pine")
            with open(p, "w") as fh:
                fh.write(src.replace(old, "const float SIGMA1       = 0.6251"))
            rc, rep = V.run_all(p, os.path.join(td, "v.json"), only=["primary"], timeout=600)
            rows = {r["iid"]: r for r in rep["items"]}
            self.assertEqual(rows["p0_root_H60"]["status"], V.FAIL)          # 1.6e-4 relative shift
            self.assertEqual(rows["res_root_lvr0"]["status"], V.PASS)
            self.assertEqual(rep["families"]["VP-C2"], V.FAIL)
            self.assertEqual(rc, V.RC_FAIL)


if __name__ == "__main__":
    unittest.main()
