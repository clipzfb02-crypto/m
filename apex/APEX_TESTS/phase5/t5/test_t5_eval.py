#!/usr/bin/env python3
"""Unit tests of t5_eval.py (ARCH §20.2 R-67, R-68, R-31; VALIDATION_PLAN DEV-50, DEV-52) on synthetic run pairs.

Run: python -I apex/APEX_TESTS/phase5/t5/test_t5_eval.py   (the Phase 5 venv; pure standard library)

Every pair is built here from a synthetic chart: a full run (chart bar 0) and a later run (chart bar SKIP) with the
probe plots of apex/APEX_TESTS/phase5/probes/S9_t5_probe.pine (K = 32 near-set slots, M = 16 record slots) and the
gated plots. The exported units are the evaluator's own recomputation unless a test breaks them on purpose; the
recomputation itself is checked against Pine's ta.atr on real runs (STEP_LOG "S9 fix part A").
"""
import gzip
import json
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_eval as E  # noqa: E402

T_BASE = 1_700_000_000_000
STEP = 60_000
SKIP = 40
MINTICK = 0.25
CLOSE = 100.0


def sq(src, kind, st, price):
    # the probe's f_t5sq: ((src * 16 + kind) * 64 + st) * 1e9 + round(P / mintick)
    return ((src * 16.0 + kind) * 64.0 + st) * 1e9 + round(price / MINTICK)


def hid(kind, key, formT):
    # the engine hook's f_t5hid
    return (key * 16.0 + kind) * 40000000.0 + math.floor(formT / 60000.0)


def mk_chart_lists(n, early=0, big=10.0, small=2.0):
    """Flat close 100; bars < early have range `big`, the rest `small` (TR = the range on every bar)."""
    t = [T_BASE + STEP * i for i in range(n)]
    rg = [big if i < early else small for i in range(n)]
    h = [CLOSE + r / 2 for r in rg]
    lo = [CLOSE - r / 2 for r in rg]
    return {"t": t, "o": [CLOSE] * n, "h": h, "l": lo, "c": [CLOSE] * n}


def chart_of(L):
    return E.Chart(L["t"], L["o"], L["h"], L["l"], L["c"], "synthetic")


def mk_run(chart, i0, n, K=32, M=16, target=110.0):
    """A probe run on chart bars [i0, i0 + n): every selection input na, empty near sets and records, the units as
    recomputed, "DOL Price" = target from the run's bar 13 (as in the engine, no target before ATR14 exists, so every
    later run has 13 W disagreements), "Swept DOL Price" na, "DOL Dist ATR [L2]" = |P - C| / ATR14."""
    col = lambda v=None: [v] * n  # noqa: E731
    P = {}
    for tg in E.INPUT_TAGS:
        for f in E.INPUT_FIELDS:
            P[f"t5 {tg} {f}"] = col()
    for i in range(K):
        P[f"t5 nq{i}"], P[f"t5 nk{i}"] = col(), col()
    for k in ("t5 nsN", "t5 nsUp", "t5 nsDn", "t5 rN", "t5 regRan", "t5 parkRan", "t5 ejRan", "t5 nPool"):
        P[k] = col(0.0)
    for i in range(M):
        for f in E.REC_FIELDS:
            P[f"t5 r{i} {f}"] = col()
    U = E.units(chart, i0, n)
    P["t5 atr14"], P["t5 atr200"], P["t5 atrE"] = list(U["atr14"]), list(U["atr200"]), list(U["atrE"])
    P["DOL Price"] = [None if a is None else target for a in U["atr14"]]
    P["Swept DOL Price"] = col()
    P["DOL Dist ATR [L2]"] = [None if a is None else abs(target - chart.c[i0 + x]) / a for x, a in enumerate(U["atr14"])]
    P["PARITY S9 vState [L4]"] = col(1.0)
    return {"times": chart.t[i0:i0 + n], "plots": P, "offsets": {}}


def obj(chart, src=6, kind=0, side=1, key=1, form_bar=0, wT0_bar=0, price=110.0, ce=None, conf_bar=0, st=4):
    formT = chart.t[form_bar]
    return {"hid": hid(kind, key, formT), "q": sq(src, kind, st, price), "kind": kind, "src": src, "side": side,
            "keyTk": key, "formT": formT, "wT0": chart.t[wT0_bar], "price": price, "ce": ce, "confT": chart.t[conf_bar],
            "st": st}


def set_inp(J, tag, x, o):
    for f in E.INPUT_FIELDS:
        J["plots"][f"t5 {tag} {f}"][x] = o[f]


def set_ns(J, x, objs, nsN=None):
    for i, o in enumerate(objs):
        J["plots"][f"t5 nq{i}"][x] = o["q"]
        J["plots"][f"t5 nk{i}"][x] = o["hid"]
    J["plots"]["t5 nsN"][x] = float(len(objs) if nsN is None else nsN)


def add_rec(J, x, rule, h, raw, unit, px=110.0):
    i = int(J["plots"]["t5 rN"][x])
    for f, v in zip(E.REC_FIELDS, (float(rule), h, raw, unit, px)):
        J["plots"][f"t5 r{i} {f}"][x] = v
    J["plots"]["t5 rN"][x] = float(i + 1)


def disagree(F, L, j, plot="DOL Price", delta=5.0):
    """Make `plot` disagree on later bar j (the later run's value moves)."""
    v = F["plots"][plot][SKIP + j]
    L["plots"][plot][j] = (v if v is not None else 0.0) + delta
    if plot == "DOL Price":   # keep the R-68 numerator identity in the later run
        a = L["plots"]["t5 atr14"][j]
        L["plots"]["DOL Dist ATR [L2]"][j] = None if a is None else abs(L["plots"][plot][j] - CLOSE) / a


class Pair:
    # 1,100 bars: the later run's 1,060 bars put its W bars outside the last 1,000 (the tail)
    def __init__(self, n_full=1100, early=0, big=10.0, chart_lists=None):
        self.L = chart_lists or mk_chart_lists(n_full, early, big)
        self.chart = chart_of(self.L)
        self.n = n_full
        self.F = mk_run(self.chart, 0, n_full)
        self.Lr = mk_run(self.chart, SKIP, n_full - SKIP)

    def ev(self, **kw):
        kw.setdefault("tail_only", ())
        return E.evaluate_pair(self.F, self.Lr, self.chart, **kw)

    def fx(self, j):
        return SKIP + j


def cause(rep, j, plot="DOL Price"):
    return rep["plots"][plot]["causes"].get(str(j))


class TestBasics(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(E.UNITS["atr14"]["ceil"], 324)
        self.assertEqual(E.UNITS["atr200"]["ceil"], 4793)
        self.assertEqual((E.W0, E.CSEL, E.CAP, E.TAIL, E.MIN_AGREE), (13, 2, 0.02, 1000, 0.98))

    def test_units_rma_seed(self):
        c = chart_of(mk_chart_lists(60))
        U = E.units(c, 0, 60)
        self.assertIsNone(U["atr14"][12])
        self.assertAlmostEqual(U["atr14"][13], 2.0, places=12)
        self.assertIsNone(U["atr200"][59])
        self.assertAlmostEqual(U["atrE"][20], 2.0, places=12)        # nz(atr200, atr14)
        self.assertEqual(U["atrE"][5], 0.0)                           # max(nz(na), nz(na, nz(na)))

    def test_identical_pair_passes(self):
        p = Pair()
        r = p.ev()
        self.assertTrue(r["pass"])
        self.assertEqual(r["plots"]["DOL Price"]["by_cause"], {"W": 13})
        self.assertEqual(r["plots"]["DOL Price"]["unattributed"], 0)
        self.assertEqual(r["plots"]["DOL Dist ATR [L2]"]["by_cause"], {"tgt:W": 13})   # the later run's na

    def test_not_a_probe_run(self):
        p = Pair()
        p.Lr = mk_run(p.chart, SKIP, p.n - SKIP, K=16)
        with self.assertRaises(E.EvalError):
            p.ev()
        p.Lr = mk_run(p.chart, SKIP, p.n - SKIP, M=8)
        with self.assertRaises(E.EvalError):
            p.ev()

    def test_not_a_suffix(self):
        p = Pair()
        p.Lr = mk_run(p.chart, SKIP, p.n - SKIP - 1)
        with self.assertRaises(E.EvalError):
            p.ev()

    def test_offset_on_gated_plot_is_an_error(self):
        p = Pair()
        p.F["offsets"] = {"DOL Price": 1}
        with self.assertRaises(E.EvalError):
            p.ev()


class TestW(unittest.TestCase):
    def test_W_before_13_not_in_cap(self):
        p = Pair()
        for j in range(13):
            disagree(p.F, p.Lr, j)
        r = p.ev()
        d = r["plots"]["DOL Price"]
        self.assertEqual(d["by_cause"], {"W": 13})
        self.assertEqual(d["unattributed"], 0)
        self.assertEqual(d["cap_share_pct"], 0.0)
        self.assertTrue(r["pass"])

    def test_bar_13_is_not_W(self):
        # every later run has W disagreements on bars 0-12 (no target before ATR14): bar 13 continues that episode
        # and is S; bar 16 starts a new episode and is unattributed
        p = Pair()
        disagree(p.F, p.Lr, 13)
        disagree(p.F, p.Lr, 16)
        r = p.ev()
        self.assertEqual(cause(r, 12), "W")
        self.assertEqual(cause(r, 13), "S")
        self.assertIsNone(cause(r, 16))
        self.assertEqual(r["plots"]["DOL Price"]["unatt_btc"], 17)


class TestP(unittest.TestCase):
    J = 50

    def base(self, **ok):
        p = Pair()
        o = obj(p.chart, **ok)
        set_inp(p.F, "T", p.fx(self.J), o)
        disagree(p.F, p.Lr, self.J)
        return p, o

    def test_P_full_run_prestart_object(self):
        p, _ = self.base()                       # PD level (src 6), wT0 = chart bar 0 < T0, absent, live
        r = p.ev()
        self.assertTrue(cause(r, self.J).startswith("P:FT:src6"))

    def test_P_on_j_minus_1(self):
        p = Pair()
        set_inp(p.F, "N", p.fx(self.J - 1), obj(p.chart))
        disagree(p.F, p.Lr, self.J)
        r = p.ev()
        self.assertTrue(cause(r, self.J).startswith("P:FN"))

    def test_P_on_j_minus_1_needs_liveness_through_j(self):
        # R-67 (ii) "between its arrival ... and j": an input found on j - 1 whose level is traded through on bar j
        # itself is not P on j (S9 fix review); a trade-through after j does not matter
        p = Pair()
        set_inp(p.F, "N", p.fx(self.J - 1), obj(p.chart))
        disagree(p.F, p.Lr, self.J)
        p.L["h"][SKIP + self.J] = 110.5
        p.chart = chart_of(p.L)
        self.assertIsNone(cause(p.ev(), self.J))
        p.L["h"][SKIP + self.J] = CLOSE + 1.0
        p.L["h"][SKIP + self.J + 1] = 110.5
        p.chart = chart_of(p.L)
        self.assertTrue(cause(p.ev(), self.J).startswith("P:FN"))

    def test_not_P_on_j_minus_2(self):
        p = Pair()
        set_inp(p.F, "C", p.fx(self.J - 2), obj(p.chart))
        disagree(p.F, p.Lr, self.J)
        self.assertIsNone(cause(p.ev(), self.J))

    def test_not_P_when_wS_not_before_T0(self):
        p, _ = self.base(wT0_bar=SKIP)          # wS = T0: the later run can see it
        self.assertIsNone(cause(p.ev(), self.J))

    def test_identity_match_not_key(self):
        # DEV-52: presence is matched on (src, kind, state, price), never on the key
        p, o = self.base()
        twin = dict(o)
        twin["hid"] = hid(o["kind"], 99, p.chart.t[SKIP + 3])    # another key, same (src, kind, st, price)
        set_ns(p.Lr, self.J, [twin])
        self.assertIsNone(cause(p.ev(), self.J))

    def test_identity_state_differs_is_P(self):
        p, o = self.base()
        other = obj(p.chart, st=5)                # same key, src, kind and price; state 5 instead of 4
        self.assertEqual(other["hid"], o["hid"])
        set_ns(p.Lr, self.J, [other])
        self.assertTrue(cause(p.ev(), self.J).startswith("P:"))

    def test_identity_price_differs_is_P(self):
        p, o = self.base()
        set_ns(p.Lr, self.J, [obj(p.chart, price=110.25)])
        self.assertTrue(cause(p.ev(), self.J).startswith("P:"))

    def test_sticky_point_level_not_P(self):
        # (ii) a level traded through after its confirmation is not live: never P
        p, _ = self.base()
        p.L["h"][20] = 110.5
        p.chart = chart_of(p.L)
        self.assertIsNone(cause(p.ev(), self.J))

    def test_point_level_touch_is_live(self):
        p, _ = self.base()
        p.L["h"][20] = 110.0                     # hi == P: not traded through
        p.chart = chart_of(p.L)
        self.assertIsNotNone(cause(p.ev(), self.J))

    def test_liveness_starts_at_confT(self):
        p, _ = self.base(conf_bar=25)
        p.L["h"][20] = 111.0                     # before confT: ignored
        p.chart = chart_of(p.L)
        self.assertIsNotNone(cause(p.ev(), self.J))

    def test_liveness_below(self):
        p, _ = self.base(side=-1, kind=1, price=90.0)
        self.assertIsNotNone(cause(p.ev(), self.J))
        p.L["l"][SKIP + 10] = 89.75
        p.chart = chart_of(p.L)
        self.assertIsNone(cause(p.ev(), self.J))

    def test_zone_ce(self):
        # a zone is live until delivered at its CE (hi >= CE above)
        p, _ = self.base(kind=4, price=108.0, ce=112.0)
        p.L["h"][30] = 111.75
        p.chart = chart_of(p.L)
        self.assertIsNotNone(cause(p.ev(), self.J))
        p.L["h"][30] = 112.0
        p.chart = chart_of(p.L)
        self.assertIsNone(cause(p.ev(), self.J))

    def test_later_run_prestart_input_is_P(self):
        # a non-chart object (PD) in the LATER run that the full run does not hold
        p = Pair()
        set_inp(p.Lr, "T", self.J, obj(p.chart))
        disagree(p.F, p.Lr, self.J)
        r = p.ev()
        self.assertTrue(cause(r, self.J).startswith("P:LT:src6"))
        self.assertEqual(r["later_chart_prestart_inputs"], 0)

    def test_later_chart_sourced_prestart_is_defect_not_P(self):
        p = Pair()
        set_inp(p.Lr, "T", self.J, obj(p.chart, src=0, form_bar=SKIP + 2, wT0_bar=SKIP + 2))   # swing: wS = formT - 5 bars < T0
        disagree(p.F, p.Lr, self.J)
        r = p.ev()
        self.assertIsNone(cause(r, self.J))
        self.assertGreater(r["later_chart_prestart_inputs"], 0)

    def test_swing_wS_is_formT_minus_SW_P(self):
        p = Pair()
        set_inp(p.F, "T", p.fx(self.J), obj(p.chart, src=0, form_bar=SKIP + 4, wT0_bar=SKIP + 4))
        disagree(p.F, p.Lr, self.J)
        self.assertIsNotNone(cause(p.ev(), self.J))        # wS = bar SKIP - 1 < T0
        p = Pair()
        set_inp(p.F, "T", p.fx(self.J), obj(p.chart, src=0, form_bar=SKIP + 5, wT0_bar=0))
        disagree(p.F, p.Lr, self.J)
        self.assertIsNone(cause(p.ev(), self.J))           # wS = T0 (wT0 is not used for a swing)

    def test_chart_fvg_wS_is_formT_minus_1(self):
        p = Pair()
        set_inp(p.F, "T", p.fx(self.J), obj(p.chart, src=13, kind=2, form_bar=SKIP, wT0_bar=SKIP, price=108.0, ce=112.0))
        disagree(p.F, p.Lr, self.J)
        self.assertIsNotNone(cause(p.ev(), self.J))
        p = Pair()
        set_inp(p.F, "T", p.fx(self.J), obj(p.chart, src=13, kind=2, form_bar=SKIP + 1, wT0_bar=0, price=108.0, ce=112.0))
        disagree(p.F, p.Lr, self.J)
        self.assertIsNone(cause(p.ev(), self.J))

    def test_overflow_is_fail_closed(self):
        p, o = self.base()
        set_ns(p.Lr, self.J, [], nsN=33)          # K = 32: unrecorded near set
        r = p.ev()
        self.assertIsNone(cause(r, self.J))
        self.assertGreater(r["p_inputs_skipped_ns_overflow"], 0)
        self.assertEqual(r["ns_overflow_bars"]["later"], 1)


class TestU(unittest.TestCase):
    # chart bars < SKIP + 5 have range 40, the rest 2: the full run's ATR14 (its atrE while ATR200 is na) decays from
    # 40 and stays above the later run's (seeded by the SMA of 5 x 40 and 9 x 2), so one raw distance straddles a
    # threshold
    def mk(self):
        return Pair(n_full=600, early=SKIP + 5, big=40.0)

    def units_at(self, p, j):
        return p.F["plots"]["t5 atrE"][p.fx(j)], p.Lr["plots"]["t5 atrE"][j]

    def test_eject_keeper_is_other_run(self):
        p = self.mk()
        x0, j = 60, 70
        uF, uL = self.units_at(p, x0)
        self.assertGreater(uF, uL)
        raw = 15.5 * uL
        self.assertLessEqual(raw / uF, 15)
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)   # not a P candidate
        add_rec(p.Lr, x0, 1, o["hid"], raw, uL, o["price"])
        set_inp(p.F, "T", p.fx(j), o)
        disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertEqual(len(r["U_objects"]), 1)
        self.assertEqual(r["U_objects"][0]["keeper"], "full")
        self.assertTrue(cause(r, j).startswith("U:eject@60:FT"))

    def test_record_pass_flag_consistency_reported(self):
        # a rule-1 record on a bar whose ejection pass did not run is a hook inconsistency: counted, not gating
        p = self.mk()
        x0, j = 60, 70
        uF, uL = self.units_at(p, x0)
        raw = 15.5 * uL
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        add_rec(p.Lr, x0, 1, o["hid"], raw, uL, o["price"])
        r = p.ev()
        self.assertEqual(r["records_without_pass_flag"], 1)
        self.assertFalse(r["U_objects"][0]["keeper_ej_ran"])
        p.Lr["plots"]["t5 ejRan"][x0] = 1.0
        p.F["plots"]["t5 ejRan"][p.fx(x0)] = 1.0
        r = p.ev()
        self.assertEqual(r["records_without_pass_flag"], 0)
        self.assertTrue(r["U_objects"][0]["keeper_ej_ran"])

    def test_eject_object_before_x0_not_U(self):
        p = self.mk()
        x0 = 60
        uF, uL = self.units_at(p, x0)
        raw = 15.5 * uL
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        add_rec(p.Lr, x0, 1, o["hid"], raw, uL)
        set_inp(p.F, "T", p.fx(55), o)
        disagree(p.F, p.Lr, 55)
        self.assertIsNone(cause(p.ev(), 55))

    def test_eject_held_via_keeper_near_set(self):
        # "either run": the object is the LATER run's input on j while the keeper (full) holds it in its near set
        p = self.mk()
        x0, j = 60, 70
        uF, uL = self.units_at(p, x0)
        raw = 15.5 * uL
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        add_rec(p.Lr, x0, 1, o["hid"], raw, uL)
        set_inp(p.Lr, "C", j, o)
        disagree(p.F, p.Lr, j)
        self.assertIsNone(cause(p.ev(), j))       # the keeper does not hold it
        set_ns(p.F, p.fx(j), [o])
        self.assertTrue(cause(p.ev(), j).startswith("U:eject@60:LC"))

    def test_eject_both_above_threshold_not_U(self):
        p = self.mk()
        x0, j = 60, 70
        uF, uL = self.units_at(p, x0)
        raw = 15.5 * uF
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        add_rec(p.Lr, x0, 1, o["hid"], raw, uL)
        set_inp(p.F, "T", p.fx(j), o)
        disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertEqual(r["U_objects"], [])
        self.assertIsNone(cause(r, j))

    def test_unit_must_match_recompute(self):
        p = self.mk()
        x0, j = 60, 70
        uF, uL = self.units_at(p, x0)
        raw = 15.5 * uL
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        add_rec(p.Lr, x0, 1, o["hid"], raw, uL * (1 + 1e-6))
        set_inp(p.F, "T", p.fx(j), o)
        disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertEqual(r["record_unit_mismatch"], 1)
        self.assertIsNone(cause(r, j))

    def test_other_run_unit_must_match_recompute(self):
        # R-67's unit check binds both runs: the keeper's exported atrE on x0 must equal its recomputed one (S9 fix
        # review); otherwise the straddle is not shown and the decision is not U
        p = self.mk()
        x0, j = 60, 70
        uF, uL = self.units_at(p, x0)
        raw = 15.5 * uL
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        add_rec(p.Lr, x0, 1, o["hid"], raw, uL, o["price"])
        set_inp(p.F, "T", p.fx(j), o)
        disagree(p.F, p.Lr, j)
        p.F["plots"]["t5 atrE"][p.fx(x0)] = uF * (1 + 1e-6)
        r = p.ev()
        self.assertEqual(r["record_unit_mismatch"], 1)
        self.assertEqual(r["U_objects"], [])
        self.assertIsNone(cause(r, j))

    def test_reentry_keeper_is_reentering_run(self):
        p = self.mk()
        x0, j = 60, 66
        uF, uL = self.units_at(p, x0)
        raw = 9.5 * uF                    # <= 10 by the full run's unit, > 10 by the later run's
        self.assertGreater(raw / uL, 10)
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        add_rec(p.F, p.fx(x0), 2, o["hid"], raw, uF)
        p.F["plots"]["t5 regRan"][p.fx(x0)] = 1.0
        p.Lr["plots"]["t5 regRan"][x0] = 1.0
        set_inp(p.F, "T", p.fx(j), o)
        disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertEqual(r["U_objects"][0]["keeper"], "full")
        self.assertTrue(cause(r, j).startswith("U:reentry@60"))

    def test_reentry_needs_both_passes(self):
        p = self.mk()
        x0, j = 60, 66
        uF, uL = self.units_at(p, x0)
        raw = 9.5 * uF
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        add_rec(p.F, p.fx(x0), 3, o["hid"], raw, uF)
        p.F["plots"]["t5 parkRan"][p.fx(x0)] = 1.0
        set_inp(p.F, "T", p.fx(j), o)
        disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertEqual(r["U_objects"], [])
        self.assertIsNone(cause(r, j))
        p.Lr["plots"]["t5 parkRan"][x0] = 1.0
        self.assertTrue(cause(p.ev(), j).startswith("U:park@60"))

    def test_record_overflow_is_unrecorded(self):
        p = self.mk()
        x0, j = 60, 70
        uF, uL = self.units_at(p, x0)
        raw = 15.5 * uL
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        add_rec(p.Lr, x0, 1, o["hid"], raw, uL)
        p.Lr["plots"]["t5 rN"][x0] = 17.0          # M = 16: the bar's decisions are unrecorded
        set_inp(p.F, "T", p.fx(j), o)
        disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertEqual(r["U_objects"], [])
        self.assertIsNone(cause(r, j))
        self.assertEqual(r["record_overflow_later_bars"], 1)

    def test_unrecorded_decision_is_unattributed(self):
        # the engine decided differently but left no record and no P input: fail-closed
        p = self.mk()
        j = 70
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20)
        set_inp(p.F, "T", p.fx(j), o)
        disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertIsNone(cause(r, j))
        self.assertEqual(r["plots"]["DOL Price"]["unattributed"], 1)


class TestS(unittest.TestCase):
    def test_S_window_and_no_chain(self):
        p = Pair()
        j0 = 50
        set_inp(p.F, "T", p.fx(j0), obj(p.chart))
        for j in range(j0, j0 + 6):
            disagree(p.F, p.Lr, j)
        r = p.ev()
        c = [cause(r, j) for j in range(j0, j0 + 6)]
        self.assertTrue(c[0].startswith("P:"))
        self.assertTrue(c[1].startswith("P:"))           # P on j - 1 reaches j
        self.assertEqual(c[2:4], ["S", "S"])             # <= 2 bars after the last W/P/U bar
        self.assertEqual(c[4:], [None, None])            # S never chains
        self.assertEqual(r["plots"]["DOL Price"]["unattributed"], 2)

    def test_S_after_W(self):
        p = Pair()
        for j in range(10, 18):
            disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertEqual([cause(r, j) for j in range(10, 18)], ["W", "W", "W", "S", "S", None, None, None])

    def test_S_needs_same_episode(self):
        p = Pair()
        set_inp(p.F, "T", p.fx(50), obj(p.chart))
        disagree(p.F, p.Lr, 50)
        disagree(p.F, p.Lr, 52)            # bar 51 agrees: 52 starts a new episode
        r = p.ev()
        self.assertTrue(cause(r, 50).startswith("P:"))
        self.assertIsNone(cause(r, 52))


class TestLagAndVerdict(unittest.TestCase):
    def test_swept_lag(self):
        p = Pair()
        set_inp(p.F, "T", p.fx(50), obj(p.chart))
        disagree(p.F, p.Lr, 50)
        p.F["plots"]["Swept DOL Price"] = [None] * p.n
        disagree(p.F, p.Lr, 51, plot="Swept DOL Price")
        disagree(p.F, p.Lr, 80, plot="Swept DOL Price")
        r = p.ev()
        self.assertEqual(cause(r, 51, "Swept DOL Price"), "lag:P")
        self.assertIsNone(cause(r, 80, "Swept DOL Price"))
        self.assertIsNone(cause(r, 50, "Swept DOL Price"))

    def test_unattributed_btc_limit(self):
        p = Pair()
        disagree(p.F, p.Lr, 119)
        self.assertTrue(p.ev()["pass"])                    # btc 120 <= 2H
        disagree(p.F, p.Lr, 120)
        r = p.ev()
        self.assertEqual(r["plots"]["DOL Price"]["unatt_btc"], 121)
        self.assertFalse(r["pass"])

    def test_cap(self):
        p = Pair()
        n_cmp = p.n - SKIP - 13                            # 1,047 compared bars
        k = int(0.02 * n_cmp)                              # 20 P bars: 1.91 %
        for j in range(100, 100 + k):
            set_inp(p.F, "T", p.fx(j), obj(p.chart))
            disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertLessEqual(r["plots"]["DOL Price"]["cap_share_pct"], 2.0)
        self.assertTrue(r["pass"])
        for j in range(300, 302):                          # 22 P bars: 2.10 %
            set_inp(p.F, "T", p.fx(j), obj(p.chart))
            disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertEqual(r["plots"]["DOL Price"]["unattributed"], 0)
        self.assertGreater(r["plots"]["DOL Price"]["cap_share_pct"], 2.0)
        self.assertFalse(r["pass"])

    def test_tail(self):
        p = Pair(n_full=1300)
        # 21 attributed (P) disagreements in the last 1,000 bars: tail 97.9 % < 98 %; cap 21/1247 = 1.7 %
        for j in range(400, 421):
            set_inp(p.F, "T", p.fx(j), obj(p.chart))
            disagree(p.F, p.Lr, j)
        r = p.ev()
        d = r["plots"]["DOL Price"]
        self.assertEqual(d["unattributed"], 0)
        self.assertLessEqual(d["cap_share_pct"], 2.0)
        self.assertEqual(d["tail_agree_pct"], 97.9)
        self.assertFalse(r["pass"])

    def test_tail_only_class(self):
        p = Pair(n_full=1300)
        for j in range(100, 130):                           # the last 1,000 later bars are 260..1259
            p.Lr["plots"]["PARITY S9 vState [L4]"][j] = 2.0
        r = p.ev(tail_only=["PARITY S9 vState [L4]"])
        d = r["plots"]["PARITY S9 vState [L4]"]
        self.assertTrue(d["pass"])                          # all 30 before the last 1,000 bars
        self.assertEqual((d["episodes"], d["longest_episode"]), (1, 30))
        for j in range(1100, 1121):
            p.Lr["plots"]["PARITY S9 vState [L4]"][j] = 2.0
        self.assertFalse(p.ev(tail_only=["PARITY S9 vState [L4]"])["plots"]["PARITY S9 vState [L4]"]["pass"])


def seed_pair(n_full=1400, big=4.0):
    """Chart bars < SKIP have range `big`, the rest 2: the later run's ATR14 is 2 from its bar 13, the full run's
    decays from `big` (1,400 bars: the tail starts after n*)."""
    return Pair(n_full=n_full, early=SKIP, big=big)


class TestSeedLaw(unittest.TestCase):
    X = "DOL Dist ATR [L2]"

    def test_seed_law_attributes_atr_float(self):
        p = seed_pair()
        r = p.ev()
        d = r["plots"][self.X]
        self.assertGreater(d["n_dis"], 100)
        self.assertEqual(d["by_cause"].get("tgt:W"), 13)
        self.assertGreater(d["by_cause"].get("seed", 0), 200)
        # bar 13 is the later run's seed bar: the law runs from bar 14, so a disagreement there is unattributed
        self.assertEqual(d["unattributed_reasons"], {"before the seed-law start": 1})
        self.assertEqual(d["unatt_episodes"], [[13, 13]])
        self.assertIsNotNone(d["nstar"])
        self.assertLessEqual(d["nstar"], 324)
        self.assertLessEqual(d["btc_all"], d["nstar"])     # every disagreement j < n*
        self.assertTrue(d["pass"])

    def test_numerator_identity(self):
        p = seed_pair()
        p.Lr["plots"][self.X][60] *= 1.0 + 1e-6
        d = p.ev()["plots"][self.X]
        self.assertEqual(d["unattributed_reasons"].get("numerator identity"), 1)
        self.assertIn([60, 60], d["unatt_episodes"])

    def test_disagreement_after_nstar_unattributed(self):
        p = seed_pair()
        ns = p.ev()["plots"][self.X]["nstar"]
        p.Lr["plots"][self.X][ns + 5] *= 1.001
        d = p.ev()["plots"][self.X]
        self.assertIn([ns + 5, ns + 5], d["unatt_episodes"])
        self.assertNotIn(str(ns + 5), d["causes"])

    def test_nstar_above_ceiling(self):
        # a seed error of about 700 x the unit takes more than 324 bars to decay below 1e-9
        p = seed_pair(big=4000.0)
        d = p.ev()["plots"][self.X]
        self.assertGreater(d["nstar"], 324)
        self.assertNotIn("seed", d["by_cause"])
        self.assertIn("j >= n* or n* above the ceiling", d["unattributed_reasons"])
        self.assertFalse(d["pass"])

    def test_exported_unit_must_match(self):
        p = seed_pair()
        p.Lr["plots"]["t5 atr14"][70] *= 1.0 + 1e-7
        d = p.ev()["plots"][self.X]
        self.assertEqual(d["unattributed_reasons"].get("exported unit != recomputed"), 1)

    def test_target_disagreement_takes_target_verdict(self):
        p = seed_pair()
        disagree(p.F, p.Lr, 400)                            # unattributed target bar (n* < 400)
        set_inp(p.F, "T", p.fx(60), obj(p.chart))
        disagree(p.F, p.Lr, 60)                             # P target bar
        r = p.ev()
        d = r["plots"][self.X]
        self.assertEqual(cause(r, 60, self.X), "tgt:P")
        self.assertIsNone(cause(r, 400, self.X))
        self.assertIn([400, 400], d["unatt_episodes"])


def write_chart_csv(path, L):
    with gzip.open(path, "wt") as f:
        f.write("time,open,high,low,close,volume\n")
        for i in range(len(L["t"])):
            f.write(f"{L['t'][i]},{L['o'][i]},{L['h'][i]},{L['l'][i]},{L['c'][i]},1\n")


class TestControlStage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.L = mk_chart_lists(1100)
        self.chart = chart_of(self.L)
        self.csv = os.path.join(self.dir, "X.csv.gz")
        write_chart_csv(self.csv, self.L)
        self.skip = SKIP

    def tearDown(self):
        self.tmp.cleanup()

    def runs(self):
        return mk_run(self.chart, 0, 1100), mk_run(self.chart, self.skip, 1100 - self.skip)

    def save(self, v, F, L):
        for s, J in ((0, F), (self.skip, L)):
            with open(os.path.join(self.dir, f"{v}_X_s{s}.json"), "w") as f:
                json.dump(J, f)

    def ms(self, variants):
        logs = []
        st, res = E.milestone({"variants": variants}, self.dir, {"X": self.csv}, [self.skip],
                              E.parse_targets(E.DEFAULT_TARGETS), E.parse_seed(E.DEFAULT_SEED), (), 120, log=logs.append)
        return st, res, logs

    def test_control_detection_new_unattributed(self):
        F, L = self.runs()
        twin = E.evaluate_pair(F, L, self.chart)
        Fc, Lc = self.runs()
        set_inp(Fc, "T", SKIP + 60, obj(self.chart, src=2, form_bar=SKIP + 1, wT0_bar=SKIP + 1))
        disagree(Fc, Lc, 60)                                # unattributed, btc 61 <= 120: the verdict passes
        ctrl = E.evaluate_pair(Fc, Lc, self.chart)
        self.assertTrue(ctrl["pass"])
        det, new = E.control_detection(ctrl, twin, ["DOL Price", "Swept DOL Price"])
        self.assertTrue(det)
        self.assertEqual(new["DOL Price"], [60])
        # the same unattributed bar in the twin: not detected
        disagree(F, L, 60)
        twin2 = E.evaluate_pair(F, L, self.chart)
        self.assertFalse(E.control_detection(ctrl, twin2, ["DOL Price"])[0])

    def test_milestone_pass_block_and_not_exercised(self):
        F, L = self.runs()
        self.save("unmod", F, L)
        Fc, Lc = self.runs()
        set_inp(Fc, "T", SKIP + 60, obj(self.chart, src=2, form_bar=SKIP + 1, wT0_bar=SKIP + 1))
        disagree(Fc, Lc, 60)
        self.save("pca", Fc, Lc)
        Fn, Ln = self.runs()                                # identical to the twin: not exercised
        self.save("pcn", Fn, Ln)
        base = {"unmod": {"role": "unmodified", "datasets": ["X"], "id": "UNMOD"},
                "pca": {"role": "control", "twin": "unmod", "datasets": ["X"], "id": "PC-A"}}
        st, res, logs = self.ms(base)
        self.assertEqual(st, "PASS", logs)
        self.assertEqual(res["controls"]["PC-A"]["status"], "FAILS (as required)")
        self.assertLess(next(i for i, s in enumerate(logs) if "PC-A:" in s),
                        next(i for i, s in enumerate(logs) if s.startswith("Unmodified copy")))
        st, res, logs = self.ms(dict(base, pcn={"role": "control", "twin": "unmod", "datasets": ["X"], "id": "PC-N"}))
        self.assertEqual(st, "BLOCKED")
        self.assertEqual(res["controls"]["PC-N"]["status"], "NOT EXERCISED")

    def test_milestone_control_that_passes_blocks(self):
        F, L = self.runs()
        self.save("unmod", F, L)
        Fc, Lc = self.runs()                                # selection differs, outputs agree
        set_inp(Fc, "N", SKIP + 70, obj(self.chart, src=2, form_bar=SKIP + 1, wT0_bar=SKIP + 1))
        self.save("pcp", Fc, Lc)
        st, res, _ = self.ms({"unmod": {"role": "unmodified", "datasets": ["X"], "id": "UNMOD"},
                              "pcp": {"role": "control", "twin": "unmod", "datasets": ["X"], "id": "PC-P"}})
        self.assertEqual(res["controls"]["PC-P"]["status"], "PASSES (rule too wide)")
        self.assertEqual(st, "BLOCKED")

    def test_milestone_twin_must_pass(self):
        F, L = self.runs()
        self.save("unmod", F, L)
        Ft, Lt = self.runs()
        disagree(Ft, Lt, 200)                               # unattributed btc 201: the twin fails
        self.save("twn", Ft, Lt)
        Fc, Lc = self.runs()
        set_inp(Fc, "T", SKIP + 60, obj(self.chart, src=2, form_bar=SKIP + 1, wT0_bar=SKIP + 1))
        disagree(Fc, Lc, 60)
        disagree(Fc, Lc, 200)
        self.save("pct", Fc, Lc)
        st, res, _ = self.ms({"unmod": {"role": "unmodified", "datasets": ["X"], "id": "UNMOD"},
                              "twn": {"role": "twin", "datasets": ["X"], "id": "TWIN"},
                              "pct": {"role": "control", "twin": "twn", "datasets": ["X"], "id": "PC-T"}})
        self.assertEqual(st, "BLOCKED")
        self.assertTrue(any("twin twn FAILS" in b for b in res["blocked"]))

    def test_milestone_unmodified_fail(self):
        F, L = self.runs()
        disagree(F, L, 200)
        self.save("unmod", F, L)
        Fc, Lc = self.runs()
        disagree(Fc, Lc, 200)
        set_inp(Fc, "T", SKIP + 60, obj(self.chart, src=2, form_bar=SKIP + 1, wT0_bar=SKIP + 1))
        disagree(Fc, Lc, 60)
        self.save("pca", Fc, Lc)
        st, _, _ = self.ms({"unmod": {"role": "unmodified", "datasets": ["X"], "id": "UNMOD"},
                            "pca": {"role": "control", "twin": "unmod", "datasets": ["X"], "id": "PC-A"}})
        self.assertEqual(st, "FAIL")

    def test_cli_pair_exit_codes(self):
        F, L = self.runs()
        pf, pl = os.path.join(self.dir, "f.json"), os.path.join(self.dir, "l.json")
        for path, J in ((pf, F), (pl, L)):
            with open(path, "w") as f:
                json.dump(J, f)
        self.assertEqual(E.main(["pair", pf, pl, "--data", self.csv]), 0)
        disagree(F, L, 200)
        with open(pl, "w") as f:
            json.dump(L, f)
        self.assertEqual(E.main(["pair", pf, pl, "--data", self.csv]), 1)
        self.assertEqual(E.main(["pair", pf, "--data", self.csv]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
