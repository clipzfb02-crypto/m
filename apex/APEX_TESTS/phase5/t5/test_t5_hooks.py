#!/usr/bin/env python3
"""Unit tests of t5_hooks.py (the test-time T5 hook patch, ARCH §20.2 R-151) and r96_check.py (the R-96 export check,
ARCH §20.2 R-93, R-96) (S20b).

Run: python -I apex/APEX_TESTS/phase5/t5/test_t5_hooks.py   (the Phase 5 venv; standard library only)

t5_hooks: on the shipped engine every hook anchors once and the patch only inserts (removing the insertions gives the
file back byte for byte); a base that already holds hooks, misses an anchor or has no f_calKey is refused (exit 2).
r96_check: a synthetic export that obeys R-93 passes; one planted defect per check class (a missing title, a wrong wS,
a near-set price, a decision record's q, a count, a ran flag) fails by that class. The wS plants include the S20b
review's defect: a chart swing whose display src a merge raised, exported with wT0 instead of its frozen wS.
"""
import copy
import io
import json
import math
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import t5_hooks as H  # noqa: E402
import r96_check as R  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
ENGINE = os.path.join(ROOT, "apex", "APEX_ULTIMATE.pine")
CONTRACT = os.path.join(ROOT, "apex", "validation", "stress", "contracts", "apex.json")
SPC = os.path.join(ROOT, "apex", "APEX_TESTS", "phase6", "tools")


class HookPatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = open(ENGINE, encoding="utf-8").read()

    def test_engine_has_no_hooks(self):
        for w in ("t5R", "t5RK", "f_t5rec", "f_t5hid", "exportS12", "G_TEST", "S12P"):
            self.assertNotIn(w, self.src, w)

    def test_insert_only_and_tagged(self):
        out = H.apply_hooks(self.src)
        self.assertGreater(len(out), len(self.src))
        back = out
        for name, anchor, ins, where in H.EDITS:
            self.assertEqual(back.count(ins), 1, name)
            back = back.replace(ins, "", 1)
        self.assertEqual(back, self.src)
        self.assertTrue(all(H.HOOK_TAG in ins for _, _, ins, _ in H.EDITS))
        for w in ("var float[] t5R", "var array<int> t5RK", "f_t5rec(", "t5RegRan", "t5ParkRan", "t5EjRan"):
            self.assertIn(w.split("[")[0] if w.startswith("var float") else w, out)

    def test_refuses_hooked_copy(self):
        out = H.apply_hooks(self.src)
        with self.assertRaises(ValueError):
            H.apply_hooks(out)

    def test_refuses_missing_anchor(self):
        name, anchor, ins, where = H.EDITS[-1]
        with self.assertRaises(ValueError) as cm:
            H.apply_hooks(self.src.replace(anchor, anchor.replace("EJECT_ATRE", "EJECT_ATRX"), 1)
                          if "EJECT_ATRE" in anchor else self.src.replace(anchor, "", 1))
        self.assertIn("anchor found 0 times", str(cm.exception))

    def test_refuses_no_calkey(self):
        with self.assertRaises(ValueError):
            H.apply_hooks(self.src.replace("f_calKey(int kind, int keyTk, int formT) =>", "f_calKeyX(int kind, int keyTk, int formT) =>"))

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            o = os.path.join(td, "h.pine")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(H.main(["--base", ENGINE, "--out", o]), 0)
            with redirect_stderr(io.StringIO()) as e:
                self.assertEqual(H.main(["--base", o, "--out", os.path.join(td, "h2.pine")]), 2)
            self.assertIn("REFUSED", e.getvalue())
            self.assertFalse(os.path.exists(os.path.join(td, "h2.pine")))


B = 12          # the bar of synth() that carries the objects


def synth():
    """A 20-bar export that obeys R-93, with its chart bars. The chart's only swing(5) pivot is the high of bar 6 (0.75 =
    3 ticks), confirmed at the close of bar 11. Bar 12 has that swing as the up target, the same swing merged with a PDH
    (src 6) as the up candidate, a session level as the up challenger, a down FVG candidate, a near member and a record."""
    titles = R.r96_titles(CONTRACT)
    n = 20
    times = [1700000000000 + 3600000 * i for i in range(n)]
    P = {t: [None] * n for t in titles}
    for c in ("r67NearNUp", "r67NearNDn", "r67NearOvfUp", "r67NearOvfDn", "r67DecN", "r67DecOvf", "r67ReRan", "r67EjRan",
              "engine"):
        P[c] = [0] * n
    t5 = {"t5 mintick": [0.25] * n, "t5 nsUp": [0] * n, "t5 nsDn": [0] * n, "t5 rN": [0] * n, "t5 regRan": [0] * n,
          "t5 ejRan": [0] * n, "t5 engine": [0] * n}
    for s in ("u", "d"):
        for x in ("T", "C", "K"):
            for f in ("kind", "keyTk", "formT", "st", "price", "src", "wT0", "confT"):
                t5[f"t5 {x}{s} {f}"] = [None] * n
    for s in ("Up", "Dn"):
        for x in ("etaStar", "eta50"):
            t5[f"t5 {x}{s}"] = [None] * n
    for u in ("atr14", "atr200", "atrE"):
        t5[f"t5 {u}"] = [None] * n
    for k in range(R.K_NEAR):
        t5[f"t5 nqU{k}"] = [None] * n
        t5[f"t5 nqD{k}"] = [None] * n
    for k in range(R.M_DEC):
        for f in ("rule", "hid", "raw", "unit"):
            t5[f"t5 r{k} {f}"] = [None] * n
    P.update(t5)
    i = B
    close = lambda b: times[b] + 3600000
    # T up: chart swing (src 0, kind 0) formed on bar 6: wS = time of bar 1
    for f, v in (("kind", 0), ("keyTk", 3), ("formT", times[6]), ("state", 4), ("price", 101.25), ("src", 0), ("wS", times[1])):
        P[f"r67TUp.{f}"][i] = v
    for f, v in (("kind", 0), ("keyTk", 3), ("formT", times[6]), ("st", 4), ("price", 101.25), ("src", 0), ("wT0", times[6]), ("confT", close(11))):
        P[f"t5 Tu {f}"][i] = v
    # C up: the same swing after a merge with a PDH: src 6, price moved out, wS still the time of bar 1 (R-93)
    for f, v in (("kind", 0), ("keyTk", 3), ("formT", times[6]), ("state", 4), ("price", 101.5), ("src", 6), ("wS", times[1])):
        P[f"r67CUp.{f}"][i] = v
    for f, v in (("kind", 0), ("keyTk", 3), ("formT", times[6]), ("st", 4), ("price", 101.5), ("src", 6), ("wT0", times[6]), ("confT", close(11))):
        P[f"t5 Cu {f}"][i] = v
    # K up: a session level (src 3) whose window starts on the same bar and at the same price but ends (confirms) on
    # bar 9: its wS is its wT0
    for f, v in (("kind", 0), ("keyTk", 3), ("formT", times[6]), ("state", 4), ("price", 101.25), ("src", 3), ("wS", times[6])):
        P[f"r67KUp.{f}"][i] = v
    for f, v in (("kind", 0), ("keyTk", 3), ("formT", times[6]), ("st", 4), ("price", 101.25), ("src", 3), ("wT0", times[6]), ("confT", close(9))):
        P[f"t5 Ku {f}"][i] = v
    # C down: chart FVG (src 13, kind 3) formed on bar 5: wS = time of bar 4
    for f, v in (("kind", 3), ("keyTk", 1), ("formT", times[5]), ("state", 5), ("price", 99.5), ("src", 13), ("wS", times[4])):
        P[f"r67CDn.{f}"][i] = v
    for f, v in (("kind", 3), ("keyTk", 1), ("formT", times[5]), ("st", 5), ("price", 99.5), ("src", 13), ("wT0", times[5]), ("confT", close(6))):
        P[f"t5 Cd {f}"][i] = v
    # near up: the T object
    P["r67NearNUp"][i] = 1
    P["t5 nsUp"][i] = 1
    for f, v in (("src", 0), ("kind", 0), ("state", 4), ("price", 101.25)):
        P[f"r67NearUp.0.{f}"][i] = v
    P["t5 nqU0"][i] = ((0 * 16 + 0) * 64 + 4) * 1e9 + round(101.25 / 0.25)
    # one ejection record
    P["r67DecN"][i] = 1
    P["t5 rN"][i] = 1
    for f, v in (("kind", 0), ("keyTk", 3), ("formT", times[6]), ("rule", 3), ("q", 7.5), ("u", 2.5)):
        P[f"r67Dec.0.{f}"][i] = v
    P["t5 r0 rule"][i], P["t5 r0 hid"][i], P["t5 r0 raw"][i], P["t5 r0 unit"][i] = 3, R.cal_key(0, 3, times[6]), 7.5, 2.5
    for b in range(n):
        for a, t in R.SCALARS:
            v = {"engine": 1, "r67ReRan": b % 5 == 0, "r67EjRan": 1}.get(a, 1.5 + b)
            P[a][b] = int(v) if isinstance(v, bool) else v
            P[t][b] = P[a][b]
    return {"meta": {}, "times": times, "plots": P}


def chart(times):
    """The chart file of synth(): flat bars (high 0.25, low 0) with one swing(5) high, bar 6 at 0.75."""
    return {t: (0.75 if b == 6 else 0.25, 0.0) for b, t in enumerate(times)}


class R96Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, SPC)
        import start_point_check as spc
        cls.spc = spc
        cls.titles = R.r96_titles(CONTRACT)

    def run_check(self, d, bars=None):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "run.json")
            with open(p, "w") as f:
                json.dump(d, f)
            return R.check(p, self.titles, self.spc, bars or chart(d["times"]))

    def test_titles_count(self):
        self.assertEqual(len(self.titles), 506)
        self.assertIn("r67Dec.31.u", self.titles)
        self.assertNotIn("priorCell", self.titles)

    def test_clean_passes(self):
        r = self.run_check(synth())
        self.assertEqual(r["fails"], {})
        self.assertEqual(r["counts"]["dec_records"], 1)
        self.assertEqual(r["counts"]["sel_nonnone"].get("wS_k5"), 2)
        self.assertEqual(r["counts"]["sel_nonnone"].get("wS_merged"), 1)
        self.assertEqual(r["counts"]["sel_nonnone"].get("wS_k0"), 1)
        self.assertEqual(r["counts"]["sel_nonnone"].get("wS_k1"), 1)

    def plant(self, fn, cls):
        d = synth()
        fn(d["plots"], d["times"])
        r = self.run_check(d)
        self.assertIn(cls, r["fails"], r["fails"])

    def test_missing_title(self):
        d = synth()
        del d["plots"]["r67KDn.src"]
        r = self.run_check(d)
        self.assertEqual(r["fails"]["titles"], ["r67KDn.src"])

    def test_ws_swing_offset(self):
        self.plant(lambda P, T: P["r67TUp.wS"].__setitem__(B, T[2]), "wS")

    def test_ws_fvg_offset(self):
        self.plant(lambda P, T: P["r67CDn.wS"].__setitem__(B, T[5]), "wS")

    def test_selection_field(self):
        self.plant(lambda P, T: P["r67TUp.state"].__setitem__(B, 5), "sel")

    def test_selection_none_mismatch(self):
        self.plant(lambda P, T: P["t5 Ku kind"].__setitem__(3, 0), "sel")

    def test_ws_merged_swing_from_display_src(self):
        """S20b review: src 6 read as the creating source gives wT0 = formT; R-93 freezes the chart swing's wS."""
        self.plant(lambda P, T: P["r67CUp.wS"].__setitem__(B, T[6]), "wS")

    def test_ws_session_as_swing(self):
        self.plant(lambda P, T: P["r67KUp.wS"].__setitem__(B, T[1]), "wS")

    def test_src0_without_a_pivot(self):
        d = synth()
        bars = chart(d["times"])
        bars[d["times"][9]] = (1.0, 0.0)       # bar 6 is no longer a swing(5) high
        self.assertIn("wS", self.run_check(d, bars)["fails"])

    def test_wrong_chart_file(self):
        d = synth()
        self.assertIn("data", self.run_check(d, {t + 1: v for t, v in chart(d["times"]).items()})["fails"])

    def test_near_price(self):
        self.plant(lambda P, T: P["r67NearUp.0.price"].__setitem__(B, 101.5), "near")

    def test_near_count(self):
        self.plant(lambda P, T: P["t5 nsUp"].__setitem__(B, 2), "near")

    def test_dec_q(self):
        self.plant(lambda P, T: P["r67Dec.0.q"].__setitem__(B, 7.25), "dec")

    def test_dec_key(self):
        self.plant(lambda P, T: P["r67Dec.0.formT"].__setitem__(B, T[5]), "dec")

    def test_ran_flag(self):
        self.plant(lambda P, T: P["r67ReRan"].__setitem__(4, 1), "scalar")

    def test_unit(self):
        self.plant(lambda P, T: P["atrE"].__setitem__(2, float("nan")), "scalar")


if __name__ == "__main__":
    unittest.main(verbosity=1)
