"""Unit tests of start_point_check.py (P6-S1 / VP-R3 start-point checker, ARCH §20.2 R-65, VALIDATION_PLAN DEV-49).

SYNTHETIC record fixtures only: every case is a hand-built pair of per-bar records (no market data, no SUT run), so
no pre-registered statistic is computed (VALIDATION_PLAN is frozen; P6-S1 is read only in Phase 6).

Fixture convention: the earlier run starts at bar 0 and holds n bars; the later run starts at bar d and holds n - d
bars, identical to the earlier run until a test changes a value. Bars are given in the earlier run's index i (the
later run's bar is j = i - d). Defaults: n = 200, d = 10, H = 5 (2·H = 10, window [t - 6, t]), FAST, tail = 50
(tail window [150, 200)), plot 17 = N9 (a code that never attributes), Hys-B NORMAL, cone NORMAL.

Run: $PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_check.py -v
"""
from __future__ import annotations

import contextlib
import gzip
import io
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)

import start_point_check as S  # noqa: E402

NAN = float("nan")
NORMAL_V, COMPRESSED_V, WARMUP_V, EXPANDED_V = 1, 0, -1, 2         # exported vState codes (R-73)
CONE_NONE, CONE_U0, CONE_PROV, CONE_NORMAL = 0, 1, 2, 3            # sutr_types.ConeStatus


def base_records(n):
    return {"markEvt": [0] * n, "sgState": [0] * n, "stop": [NAN] * n, "crrP": [NAN] * n,
            "tgtUp": [100.0] * n, "tgtDn": [90.0] * n, "dUp": [1.5] * n, "dDn": [2.5] * n,
            "reasonCode": [9] * n, "vState": [NORMAL_V] * n, "coneStatus": [CONE_NORMAL] * n,
            "dsUp": [40] * n, "dsDn": [60] * n, "k4On": [0] * n}


class Pair:
    """Two aligned synthetic runs (earlier from bar 0, later from bar d)."""

    def __init__(self, n=200, d=10, H=5, mode="FAST", tail=50):
        self.n, self.d, self.H, self.mode, self.tail = n, d, H, mode, tail
        self.E = base_records(n)
        self.L = base_records(n - d)

    def e(self, f, i, v):
        self.E[f][i] = v
        return self

    def la(self, f, i, v):                     # i in the earlier run's index
        self.L[f][i - self.d] = v
        return self

    def check(self, **kw):
        kw.setdefault("offset", self.d)
        kw.setdefault("H", self.H)
        kw.setdefault("mode", self.mode)
        kw.setdefault("tail", self.tail)
        return S.check({"records": self.E}, {"records": self.L}, **kw)


def ser(r, out, field=None):
    s = r["outputs"][out]["series"]
    return s[field] if field else next(iter(s.values()))


# =====================================================================================================================


class TestCompare(unittest.TestCase):
    def test_same_is_the_harness_rule(self):
        """repaint_test.mjs same(): na == na, relative 1e-9 of max(1, |a|, |b|)."""
        self.assertTrue(S.same(None, NAN))
        self.assertTrue(S.same(NAN, None))
        self.assertFalse(S.same(None, 0))
        self.assertFalse(S.same(0.0, NAN))
        self.assertTrue(S.same(0.0, 1e-10))                  # max(1, ...) floor
        self.assertFalse(S.same(0.0, 2e-9))
        self.assertTrue(S.same(1e6, 1e6 + 5e-4))             # 1e-9 * 1e6 = 1e-3
        self.assertFalse(S.same(1e6, 1e6 + 2e-3))
        self.assertTrue(S.same(5, 5.0))

    def test_identical_runs_pass(self):
        """No disagreement anywhere: every output passes; with the P6-S1 length and the DEV-48 K4 window met, PASS."""
        p = Pair(n=600, tail=40)
        r = p.check(w_cal=1)          # need W_cal + H + 513 = 519 after the start (590); K4: 2 + 5 + 513 = 520 (550)
        for out in S.OUTPUTS:
            self.assertTrue(r["outputs"][out]["pass"], out)
        self.assertEqual(r["identity"]["k4On"]["status"], "PASS")
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(r["params"]["two_H"], 10)
        self.assertEqual(ser(r, "marker")["compared"], 590)


class TestAlignment(unittest.TestCase):
    def test_offset_from_meta_skip(self):
        p = Pair()
        r = S.check({"records": p.E, "meta": {"skip": 0, "H": 5, "mode": "FAST"}},
                    {"records": p.L, "meta": {"skip": 10, "H": 5, "mode": "FAST"}}, tail=50)
        self.assertEqual(r["params"]["offset"], 10)
        self.assertEqual(r["params"]["H"], 5)

    def test_offset_from_times(self):
        p = Pair()
        t = [1_700_000_000_000 + 3_600_000 * i for i in range(p.n)]
        r = S.check({"records": p.E, "times": t}, {"records": p.L, "times": t[p.d:]}, H=5, mode="FAST", tail=50)
        self.assertEqual(r["params"]["offset"], 10)

    def test_times_mismatch_raises(self):
        p = Pair()
        t = [1000 * i for i in range(p.n)]
        tl = t[p.d:]
        tl[30] += 1
        with self.assertRaises(S.InputError):
            S.check({"records": p.E, "times": t}, {"records": p.L, "times": tl}, H=5, mode="FAST")

    def test_later_run_must_start_later(self):
        p = Pair()
        with self.assertRaises(S.InputError):
            p.check(offset=0)

    def test_missing_field_raises(self):
        p = Pair()
        del p.L["reasonCode"]
        with self.assertRaises(S.InputError):
            p.check()

    def test_meta_disagreement_raises(self):
        p = Pair()
        with self.assertRaises(S.InputError):
            S.check({"records": p.E, "meta": {"H": 5, "mode": "FAST"}},
                    {"records": p.L, "meta": {"H": 6, "mode": "FAST"}}, offset=10)
        with self.assertRaises(S.InputError):
            S.check({"records": p.E, "meta": {"H": 5, "mode": "FAST"}},
                    {"records": p.L, "meta": {"H": 5, "mode": "BALANCED"}}, offset=10)

    def test_unknown_H_or_mode_raises(self):
        p = Pair()
        with self.assertRaises(S.InputError):
            S.check({"records": p.E}, {"records": p.L}, offset=10, mode="FAST")
        with self.assertRaises(S.InputError):
            S.check({"records": p.E}, {"records": p.L}, offset=10, H=5)

    def test_pinets_plots_by_title(self):
        """A PineTS export: plots keyed by the README titles, na as null, meta.skip."""
        p = Pair().e("tgtUp", 30, 101.0)
        inv = {v: k for k, v in S.TITLE_TO_FIELD.items()}

        def export(rec, skip):
            plots = {inv[f]: [None if (isinstance(x, float) and math.isnan(x)) else x for x in v]
                     for f, v in rec.items()}
            return {"meta": {"skip": skip}, "plots": plots}

        r = S.check(export(p.E, 0), export(p.L, 10), H=5, mode="FAST", tail=50)
        self.assertEqual(ser(r, "targets", "tgtUp")["mismatches"], 1)
        self.assertEqual(ser(r, "stop")["mismatches"], 0)         # null == null

    def test_sutr_dump_meta(self):
        """sutr_dump keeps H, mode, inputs.rangeNeeded, hc.W_cal and adds the start offset."""
        rec = base_records(5)
        out = {"meta": {"H": 7, "mode": "BALANCED", "inputs": {"rangeNeeded": "Full"}, "hc": {"W_cal": 1234}, "n": 5},
               "records": rec, "plots": {}}
        run = S.load_run(S.sutr_dump(out, skip=42))
        self.assertEqual((run.H, run.mode, run.range_needed, run.w_cal, run.skip, run.n),
                         (7, "BALANCED", "Full", 1234, 42, 5))


class TestMarkerAttribution(unittest.TestCase):
    """R-65 / DEV-49: a marker-event disagreement at e (q = e FAST, e - 1 BALANCED)."""

    def test_unattributed_marker(self):
        p = Pair().e("markEvt", 50, 1)                    # later run lacks it and shows N9 on e
        s = ser(p.check(), "marker")
        self.assertEqual((s["mismatches"], s["attributed"]["n"], s["unattributed"]["n"]), (1, 0, 1))
        self.assertEqual(s["unattributed"]["bars_to_converge"], 41)      # 50 + 1 - 10
        self.assertFalse(s["converge_pass"])
        self.assertFalse(s["pass"])

    def test_each_listed_code_attributes(self):
        for code in (0, 5, 7, 8, 15, 16, 19):
            with self.subTest(code=code):
                p = Pair().e("markEvt", 50, 1).la("reasonCode", 50, code)
                s = ser(p.check(), "marker")
                self.assertEqual((s["attributed"]["n"], s["unattributed"]["n"]), (1, 0))
                self.assertEqual(s["attributed"]["causes"], {f"N{code}": 1})
                self.assertEqual(s["attributed"]["bars_to_converge"], 41)
                self.assertTrue(s["pass"])

    def test_other_codes_do_not_attribute(self):
        for code in (1, 2, 3, 4, 6, 9, 10, 11, 12, 13, 14, 17, 18, None):
            with self.subTest(code=code):
                p = Pair().e("markEvt", 50, 1).la("reasonCode", 50, code)
                self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)

    def test_n18_never_attributes_on_q_or_e(self):
        p = Pair(mode="BALANCED").e("markEvt", 50, 1).la("reasonCode", 49, 18).la("reasonCode", 50, 18)
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)

    def test_code_of_the_run_with_the_marker_does_not_count(self):
        p = Pair().e("markEvt", 50, 1).e("reasonCode", 50, 5)     # the earlier run HAS the marker
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)

    def test_earlier_run_without_the_marker(self):
        p = Pair().la("markEvt", 50, -1).e("reasonCode", 50, 16)
        s = ser(p.check(), "marker")
        self.assertEqual(s["attributed"]["n"], 1)

    def test_codes_as_floats(self):
        p = Pair().e("markEvt", 50, 1.0).la("reasonCode", 50, 5.0)
        self.assertEqual(ser(p.check(), "marker")["attributed"]["n"], 1)

    def test_balanced_q_is_e_minus_1(self):
        p = Pair(mode="BALANCED").e("markEvt", 50, 1).la("reasonCode", 49, 5)
        self.assertEqual(ser(p.check(), "marker")["attributed"]["n"], 1)
        p = Pair(mode="BALANCED").e("markEvt", 50, 1).la("reasonCode", 50, 5)      # code on e
        self.assertEqual(ser(p.check(), "marker")["attributed"]["n"], 1)
        p = Pair(mode="BALANCED").e("markEvt", 50, 1).la("reasonCode", 48, 5)      # e - 2: outside {q, e}
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)
        p = Pair(mode="FAST").e("markEvt", 50, 1).la("reasonCode", 49, 5)          # FAST: q = e, e - 1 unread
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)

    def test_opposite_markers_need_both_attributed(self):
        """+1 vs -1 on one bar: each run lacks the other's marker; both must be attributed (SP-2)."""
        def pair():
            return (Pair(mode="BALANCED").e("markEvt", 50, 1).la("markEvt", 50, -1)
                    .e("reasonCode", 50, None).la("reasonCode", 50, None))   # na on emission bars (R-47)
        p = pair().e("reasonCode", 49, 5)                                    # only the earlier run's q
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)
        p = pair().e("reasonCode", 49, 5).la("reasonCode", 49, 7)
        s = ser(p.check(), "marker", None)
        self.assertEqual(s["attributed"]["n"], 1)

    def test_hysb_part(self):
        """V check: Hys-B in or out of {EXPANDED, WARMUP} differs."""
        p = Pair().e("markEvt", 50, 1).la("vState", 50, EXPANDED_V)          # NORMAL vs EXPANDED
        s = ser(p.check(), "marker")
        self.assertEqual(s["attributed"]["causes"], {"HysB": 1})
        p = Pair().e("markEvt", 50, 1).la("vState", 50, COMPRESSED_V)        # both outside the block
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)
        p = Pair().e("markEvt", 50, 1).e("vState", 50, WARMUP_V).la("vState", 50, EXPANDED_V)   # both inside
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)
        p = Pair().e("markEvt", 50, 1).e("vState", 50, None).la("vState", 50, EXPANDED_V)       # na: SP-4
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)

    def test_hysb_on_q(self):
        p = Pair(mode="BALANCED").e("markEvt", 50, 1).la("vState", 49, WARMUP_V)
        self.assertEqual(ser(p.check(), "marker")["attributed"]["n"], 1)
        p = Pair(mode="FAST").e("markEvt", 50, 1).la("vState", 49, WARMUP_V)
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)

    def test_cone_part_provisional_allowed(self):
        p = Pair().e("markEvt", 50, 1).la("coneStatus", 50, CONE_PROV)           # NORMAL vs PROVISIONAL: both allowed
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)
        p = Pair().e("markEvt", 50, 1).e("coneStatus", 50, CONE_PROV).la("coneStatus", 50, CONE_U0)
        s = ser(p.check(), "marker")
        self.assertEqual(s["attributed"]["causes"], {"cone": 1})                # U0 never allowed (R-47)
        p = Pair().e("markEvt", 50, 1).e("coneStatus", 50, CONE_NONE).la("coneStatus", 50, CONE_U0)
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)

    def test_cone_part_full(self):
        p = Pair().e("markEvt", 50, 1).la("coneStatus", 50, CONE_PROV)
        self.assertEqual(ser(p.check(range_needed="Full"), "marker")["attributed"]["n"], 1)
        r = S.check({"records": p.E, "meta": {"inputs": {"rangeNeeded": "Full"}}},
                    {"records": p.L, "meta": {"inputs": {"rangeNeeded": "Full"}}}, offset=10, H=5, mode="FAST",
                    tail=50)
        self.assertEqual(r["params"]["range_needed"], "Full")
        self.assertEqual(ser(r, "marker")["attributed"]["n"], 1)

    def test_probe_numbering_override(self):
        p = Pair().e("markEvt", 50, 1).la("vState", 50, 4)        # a probe whose EXPANDED is 4
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)
        codes = S.Codes(vstate_block=frozenset({0, 4}))
        self.assertEqual(ser(p.check(codes=codes), "marker")["attributed"]["n"], 1)

    def test_na_versus_zero_marker(self):
        """A disagreement with no marker shown (na vs 0): no 'run without the marker'; only the V clause."""
        p = Pair().e("markEvt", 50, None)
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)
        p = Pair().e("markEvt", 50, None).la("vState", 50, EXPANDED_V)
        self.assertEqual(ser(p.check(), "marker")["attributed"]["n"], 1)

    def test_q_before_the_later_start(self):
        """BALANCED e = d: the later run has no bar q (SP-3); its plot 17 is read on e only."""
        p = Pair(mode="BALANCED").e("markEvt", 10, 1).e("reasonCode", 9, 5)    # code of the run WITH the marker
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)
        p = Pair(mode="BALANCED").e("markEvt", 10, 1).la("reasonCode", 10, 0)
        self.assertEqual(ser(p.check(), "marker")["attributed"]["n"], 1)
        p = Pair(mode="BALANCED").la("markEvt", 10, 1).e("reasonCode", 9, 5)    # earlier run lacks it: q exists
        self.assertEqual(ser(p.check(), "marker")["attributed"]["n"], 1)


class TestStateWindow(unittest.TestCase):
    """A state disagreement on t is attributed by a marker-event disagreement in [t - H - 1, t] (H = 5: [t - 6, t])."""

    def pair(self, t):
        return Pair().e("markEvt", 50, 1).la("reasonCode", 50, 0).e("sgState", t, 1)

    def test_window_boundaries(self):
        for t, want in ((50, 1), (56, 1), (57, 0), (49, 0)):
            with self.subTest(t=t):
                s = ser(self.pair(t).check(), "state")
                self.assertEqual(s["attributed"]["n"], want)
                self.assertEqual(s["unattributed"]["n"], 1 - want)
                if want:
                    self.assertEqual(s["attributed"]["causes"], {"marker": 1})

    def test_unattributed_marker_still_attributes_the_state(self):
        """R-65 reads 'a marker disagreement', attributed or not (SP-5); the marker is judged on its own."""
        p = Pair().e("markEvt", 50, 1).e("sgState", 53, 1)
        r = p.check()
        self.assertEqual(ser(r, "marker")["unattributed"]["n"], 1)
        self.assertEqual(ser(r, "state")["attributed"]["n"], 1)

    def test_pre_start_window(self):
        """Bars before the later run's first bar count as marker disagreements: t <= d + H is attributed."""
        s = ser(Pair().e("sgState", 15, 1).check(), "state")
        self.assertEqual(s["attributed"]["causes"], {"pre-start": 1})
        s = ser(Pair().e("sgState", 16, 1).check(), "state")
        self.assertEqual(s["unattributed"]["n"], 1)


class TestStopCrr(unittest.TestCase):
    """Stop / CRR′ on t: attributed only when either run is LIVE on t and a marker disagreement is in [t - H - 1, t]."""

    def base(self):
        return Pair().e("markEvt", 50, 1).la("reasonCode", 50, 0).e("stop", 53, 95.0)

    def test_not_live(self):
        s = ser(self.base().check(), "stop")
        self.assertEqual(s["unattributed"]["n"], 1)

    def test_earlier_live(self):
        s = ser(self.base().e("sgState", 53, 1).check(), "stop")
        self.assertEqual(s["attributed"]["causes"], {"LIVE+marker": 1})

    def test_later_live_only(self):
        s = ser(self.base().la("sgState", 53, -1).check(), "stop")
        self.assertEqual(s["attributed"]["n"], 1)

    def test_both_live_same_side(self):
        s = ser(self.base().e("sgState", 53, 1).la("sgState", 53, 1).check(), "stop")
        self.assertEqual(s["attributed"]["n"], 1)

    def test_live_without_marker_in_window(self):
        p = Pair().e("stop", 80, 95.0).e("sgState", 80, 1).la("sgState", 80, 1)
        self.assertEqual(ser(p.check(), "stop")["unattributed"]["n"], 1)
        p = self.base().e("stop", 53, NAN).e("stop", 57, 95.0).e("sgState", 57, 1).la("sgState", 57, 1)   # 57-6 = 51
        self.assertEqual(ser(p.check(), "stop")["unattributed"]["n"], 1)

    def test_pre_start(self):
        p = Pair().e("stop", 12, 95.0).e("sgState", 12, 1).la("sgState", 12, 1)
        self.assertEqual(ser(p.check(), "stop")["attributed"]["causes"], {"LIVE+pre-start": 1})
        p = Pair().e("stop", 12, 95.0)
        self.assertEqual(ser(p.check(), "stop")["unattributed"]["n"], 1)

    def test_crr(self):
        p = Pair().e("markEvt", 50, 1).la("reasonCode", 50, 0).e("crrP", 52, 0.03).e("sgState", 52, 1)
        self.assertEqual(ser(p.check(), "crrP")["attributed"]["n"], 1)
        p = Pair().e("markEvt", 50, 1).la("reasonCode", 50, 0).e("crrP", 52, 0.03)
        self.assertEqual(ser(p.check(), "crrP")["unattributed"]["n"], 1)


class TestConvergence(unittest.TestCase):
    """The strict rule on unattributed disagreements: bars_to_converge = last + 1 - d <= 2·H."""

    def test_two_h_boundary(self):
        s = ser(Pair().e("sgState", 19, 1).check(), "state")          # 19 + 1 - 10 = 10 = 2·H
        self.assertEqual(s["unattributed"]["bars_to_converge"], 10)
        self.assertTrue(s["converge_pass"])
        self.assertTrue(s["pass"])
        s = ser(Pair().e("sgState", 20, 1).check(), "state")          # 11
        self.assertEqual(s["unattributed"]["bars_to_converge"], 11)
        self.assertFalse(s["pass"])

    def test_attributed_beyond_two_h_reported_not_gated(self):
        s = ser(Pair().e("markEvt", 100, 1).la("reasonCode", 100, 15).check(), "marker")
        self.assertTrue(s["pass"])
        self.assertEqual(s["attributed"]["bars_to_converge"], 91)
        self.assertEqual(s["bars_to_converge_all"], 91)
        self.assertEqual(s["unattributed"]["bars_to_converge"], 0)
        self.assertEqual((s["attributed"]["first"]["i"], s["attributed"]["first"]["j"]), (100, 90))

    def test_episodes(self):
        p = Pair()
        for t in (30, 31, 32, 40):
            p.e("sgState", t, 1)
        s = ser(p.check(), "state")
        self.assertEqual((s["unattributed"]["episodes"], s["unattributed"]["longest"]), (2, 3))
        self.assertEqual(s["unattributed"]["bars_to_converge"], 31)
        self.assertEqual(S.episodes([]), (0, 0))
        self.assertEqual(S.episodes([5, 7, 6, 9]), (2, 3))


class TestTail(unittest.TestCase):
    """>= 98% agreement over the last 1,000 bars, every disagreement counted (attributed ones too)."""

    def run_with(self, k):
        p = Pair(n=1010, tail=1000)                   # compared [10, 1010): exactly the 1,000-bar tail
        for i in range(100, 100 + k):
            p.e("markEvt", i, 1).la("reasonCode", i, 0)
        return ser(p.check(), "marker")

    def test_threshold(self):
        s = self.run_with(20)                          # 980 / 1,000 = 98.0%
        self.assertEqual((s["tail_compared"], s["tail_mismatches"], s["tail_agree_pct"]), (1000, 20, 98.0))
        self.assertTrue(s["tail_pass"])
        self.assertTrue(s["pass"])
        s = self.run_with(21)                          # 97.9%
        self.assertFalse(s["tail_pass"])
        self.assertTrue(s["converge_pass"])           # all attributed
        self.assertFalse(s["pass"])

    def test_default_tail_is_1000_and_98(self):
        self.assertEqual((S.TAIL, S.MIN_AGREE), (1000, 0.98))

    def test_tail_window_bounds(self):
        s = ser(Pair().e("markEvt", 149, 1).la("reasonCode", 149, 0).check(), "marker")
        self.assertEqual(s["tail_mismatches"], 0)
        s = ser(Pair().e("markEvt", 150, 1).la("reasonCode", 150, 0).check(), "marker")
        self.assertEqual(s["tail_mismatches"], 1)


class TestTargets(unittest.TestCase):
    """Targets: the hook; today the strict 2·H placeholder (the S9 T5 ruling is not in ARCH yet)."""

    def test_placeholder_is_strict(self):
        r = Pair().e("tgtUp", 19, 101.0).check()
        s = ser(r, "targets", "tgtUp")
        self.assertTrue(s["pass"])
        self.assertEqual(s["unattributed"]["bars_to_converge"], 10)
        r = Pair().e("tgtUp", 20, 101.0).check()
        self.assertFalse(ser(r, "targets", "tgtUp")["pass"])
        self.assertFalse(r["outputs"]["targets"]["pass"])
        self.assertFalse(r["target_rule_final"])
        self.assertIn("PLACEHOLDER", r["target_rule"])

    def test_no_pre_start_or_marker_attribution_for_targets(self):
        r = Pair().e("markEvt", 50, 1).la("reasonCode", 50, 0).e("tgtDn", 12, 89.0).e("tgtDn", 51, 89.0).check()
        s = ser(r, "targets", "tgtDn")
        self.assertEqual((s["attributed"]["n"], s["unattributed"]["n"]), (0, 2))

    def test_distance_plots_are_in_the_target_class(self):
        r = Pair().e("dDn", 20, 2.6).check()
        self.assertFalse(r["outputs"]["targets"]["pass"])
        self.assertEqual(list(r["outputs"]["targets"]["series"]), ["tgtUp", "tgtDn", "dUp", "dDn"])
        r = Pair().e("dDn", 20, 2.6).check(target_fields=("tgtUp", "tgtDn"))
        self.assertTrue(r["outputs"]["targets"]["pass"])

    def test_hook_replaces_the_rule(self):
        def all_attributed(c, name, dis):
            """test hook"""
            return S.TargetAttribution({i: "test" for i in dis})

        def failing_gate(c, name, dis):
            return S.TargetAttribution({i: "test" for i in dis}, {"cap": {"pass": False, "share": 0.5}})

        def bad(c, name, dis):
            return S.TargetAttribution({c.d + 3: "x"})

        p = Pair().e("tgtUp", 60, 101.0)
        r = p.check(target_hook=all_attributed)
        self.assertTrue(r["outputs"]["targets"]["pass"])
        self.assertEqual(ser(r, "targets", "tgtUp")["attributed"]["causes"], {"test": 1})
        r = p.check(target_hook=failing_gate)
        self.assertFalse(r["outputs"]["targets"]["pass"])
        self.assertFalse(ser(r, "targets", "tgtUp")["gates"]["cap"]["pass"])
        with self.assertRaises(ValueError):
            p.check(target_hook=bad)

    def test_distance_hook_reads_the_price_result(self):
        """R-68: a distance plot takes its side's price verdict where the price disagrees; prices are evaluated
        first and their results are visible in c.target_results."""
        seen = []

        def hook(c, name, dis):
            seen.append((name, sorted(c.target_results)))
            if name.startswith("tgt"):
                return S.TargetAttribution({i: "P" for i in dis})
            price = c.target_results["tgtUp" if name == "dUp" else "tgtDn"]
            return S.TargetAttribution({i: "target" for i in dis if i in price.attributed})

        r = Pair().e("tgtUp", 60, 101.0).e("dUp", 60, 1.6).e("dUp", 70, 1.6).check(target_hook=hook)
        self.assertEqual([n for n, _ in seen], ["tgtUp", "tgtDn", "dUp", "dDn"])
        self.assertEqual(seen[2][1], ["tgtDn", "tgtUp"])
        s = ser(r, "targets", "dUp")
        self.assertEqual((s["attributed"]["n"], s["unattributed"]["n"]), (1, 1))       # bar 70: price agrees


class TestIdentityAndVerdict(unittest.TestCase):
    def test_draw_score(self):
        """VP W9: Draw Score identical on the last 1,000 bars (here the 50-bar tail)."""
        r = Pair().e("dsUp", 160, 41).check()
        self.assertFalse(r["identity"]["drawScore"]["pass"])
        self.assertIn("drawScore", r["failed"])
        self.assertEqual(r["verdict"], "FAIL")
        r = Pair().e("dsUp", 100, 41).check()
        self.assertTrue(r["identity"]["drawScore"]["pass"])

    def test_k4_dev48(self):
        """DEV-48: identity needs >= 2·W_cal + H + 513 bars of the later run before the window, else NOT RUN."""
        p = Pair(n=600, tail=40)                       # before the window: 560 - 10 = 550 >= 520
        self.assertEqual(p.check(w_cal=1)["identity"]["k4On"]["status"], "PASS")
        p.e("k4On", 590, 1)
        r = p.check(w_cal=1)
        self.assertEqual(r["identity"]["k4On"]["status"], "FAIL")
        self.assertEqual(r["verdict"], "FAIL")
        r = Pair(n=600, tail=80).check(w_cal=1)        # 520 - 10 = 510 < 520
        self.assertEqual(r["identity"]["k4On"]["status"], "NOT RUN")
        self.assertEqual(r["verdict"], "INCOMPLETE")
        r = Pair(n=600, tail=40).check(w_cal=5)        # 2·5 + 5 + 513 = 528 <= 550: RUN
        self.assertEqual(r["identity"]["k4On"]["status"], "PASS")
        r = Pair(n=600, tail=40).check(w_cal=20)       # 558 > 550
        self.assertEqual(r["identity"]["k4On"]["status"], "NOT RUN")

    def test_length_precondition(self):
        r = Pair(n=400).check(w_cal=1)                 # 390 < W_cal + H + 513 = 519
        self.assertIs(r["preconditions"]["length_met"], False)
        self.assertEqual(r["verdict"], "INCOMPLETE")
        r = Pair(n=600, tail=40).check()               # W_cal unknown
        self.assertIsNone(r["preconditions"]["length_met"])
        self.assertEqual(r["verdict"], "INCOMPLETE")

    def test_short_tail(self):
        r = Pair(n=600, tail=1000).check(w_cal=1)
        self.assertFalse(r["preconditions"]["tail_full"])
        self.assertEqual(r["verdict"], "INCOMPLETE")

    def test_fail_beats_incomplete(self):
        r = Pair().e("sgState", 40, 1).check()
        self.assertEqual(r["verdict"], "FAIL")
        self.assertEqual(r["failed"], ["state"])

    def test_report_only_fields(self):
        p = Pair()
        p.E["volPct"] = [50.0] * p.n
        p.L["volPct"] = [50.0] * (p.n - p.d)
        p.e("volPct", 120, 51.0)
        r = p.check(report_fields=["volPct"])
        self.assertEqual(r["report_only"]["volPct"]["bars_to_converge_all"], 111)
        self.assertNotIn("pass", r["report_only"]["volPct"])
        self.assertTrue(all(v["pass"] for v in r["outputs"].values()))

    def test_details(self):
        r = Pair(mode="BALANCED").e("markEvt", 50, 1).la("reasonCode", 49, 5).check(details=5)
        row = ser(r, "marker")["disagreements"][0]
        self.assertEqual((row["i"], row["j"], row["detail"]["q"], row["detail"]["missing"]), (50, 40, 49, ["later"]))
        self.assertTrue(row["attributed"].startswith("N5@q"))


class TestCli(unittest.TestCase):
    def write(self, d, name, rec, meta, gz=False):
        path = os.path.join(d, name + (".json.gz" if gz else ".json"))
        op = gzip.open if gz else open
        with op(path, "wt", encoding="utf-8") as fh:
            json.dump({"meta": meta, "records": rec}, fh)
        return path

    def test_exit_codes_and_report(self):
        meta = {"H": 5, "mode": "FAST", "hc": {"W_cal": 1}, "inputs": {"rangeNeeded": "Provisional allowed"}}
        with tempfile.TemporaryDirectory() as d:
            p = Pair(n=600, tail=40)
            fe = self.write(d, "early", p.E, {**meta, "skip": 0})
            fl = self.write(d, "late", p.L, {**meta, "skip": 10}, gz=True)
            out = os.path.join(d, "rep.json")
            self.assertEqual(S.main([fe, fl, "--tail", "40", "--out", out, "--quiet"]), 0)
            with open(out, encoding="utf-8") as fh:
                rep = json.loads(fh.read(), parse_constant=lambda c: self.fail(f"non-JSON constant {c}"))
            self.assertEqual(rep["verdict"], "PASS")
            p.e("tgtUp", 30, 101.0).e("stop", 30, 95.0)                     # the later run's stop is na there
            fe = self.write(d, "early", p.E, {**meta, "skip": 0})
            self.assertEqual(S.main([fe, fl, "--tail", "40", "--quiet", "--details", "3", "--out", out]), 1)
            with open(out, encoding="utf-8") as fh:
                rep = json.loads(fh.read(), parse_constant=lambda c: self.fail(f"non-JSON constant {c}"))
            row = rep["outputs"]["stop"]["series"]["stop"]["disagreements"][0]
            self.assertEqual((row["i"], row["earlier"], row["later"]), (30, 95.0, None))     # NaN written as null
            self.assertEqual(rep["failed"], ["stop", "targets"])
            fe2 = self.write(d, "early2", p.E, {"skip": 0})
            fl2 = self.write(d, "late2", p.L, {"skip": 10})
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(S.main([fe2, fl2, "--quiet"]), 2)         # no H, no mode
            self.assertIn("H is unknown", err.getvalue())
            fe3 = self.write(d, "early3", Pair(n=600).E, {**meta, "skip": 0})
            self.assertEqual(S.main([fe3, fl, "--tail", "80", "--quiet"]), 3)  # K4 NOT RUN, nothing failed

    def test_script_runs_isolated(self):
        r = subprocess.run([sys.executable, "-I", os.path.join(TOOLS, "start_point_check.py"), "--help"],
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("R-65", r.stdout)


if __name__ == "__main__":
    unittest.main()
