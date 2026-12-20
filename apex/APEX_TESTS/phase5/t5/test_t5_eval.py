#!/usr/bin/env python3
"""Unit tests of t5_eval.py (ARCH §20.2 R-67, R-68, R-31; VALIDATION_PLAN DEV-50, DEV-52) on synthetic run pairs.

Run: python -I apex/APEX_TESTS/phase5/t5/test_t5_eval.py   (the Phase 5 venv; pure standard library)

Every pair is built here from a synthetic chart: a full run (chart bar 0) and a later run (chart bar SKIP) with the
probe plots of apex/APEX_TESTS/phase5/probes/S9_t5_probe.pine (K = 32 near-set slots, M = 16 record slots) and the
gated plots; the R-93 tests (TestR93) use the layout of probes/S10_t5_probe.pine (per-side tags and near sets, R-93
rule codes, t5 ruleset, t5 mintick). The exported units are the evaluator's own recomputation unless a test breaks them on purpose; the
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


def chart_of(L, milestone=True):
    # milestone=True: the synthetic chart stands for a whole milestone file (R-103), so R-67's tail and cap are read
    return E.Chart(L["t"], L["o"], L["h"], L["l"], L["c"], "synthetic", milestone=milestone)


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


def mk_run93(chart, i0, n, K=32, M=16, target=110.0):
    """The S10 probe layout (R-93): tags T, Tu, Td, Cu, Cd, Ku, Kd; per-side near sets; t5 ruleset 93; t5 mintick."""
    J = mk_run(chart, i0, n, K=0, M=M, target=target)
    P = J["plots"]
    for tg in E.INPUT_TAGS:
        for f in E.INPUT_FIELDS:
            del P[f"t5 {tg} {f}"]
    for tg in E.R93_TAGS:
        for f in E.INPUT_FIELDS:
            P[f"t5 {tg} {f}"] = [None] * n
    for sd in "UD":
        for i in range(K):
            P[f"t5 nq{sd}{i}"], P[f"t5 nk{sd}{i}"] = [None] * n, [None] * n
    for k in ("t5 chUp", "t5 chDn"):
        P[k] = [0.0] * n
    P["t5 ruleset"] = [93.0] * n
    P["t5 mintick"] = [MINTICK] * n
    return J


def set_ns93(J, x, side, objs, n=None):
    sd = "U" if side == 1 else "D"
    for i, o in enumerate(objs):
        J["plots"][f"t5 nq{sd}{i}"][x] = o["q"]
        J["plots"][f"t5 nk{sd}{i}"][x] = o["hid"]
    J["plots"]["t5 nsUp" if side == 1 else "t5 nsDn"][x] = float(len(objs) if n is None else n)
    J["plots"]["t5 nsN"][x] = (J["plots"]["t5 nsUp"][x] or 0.0) + (J["plots"]["t5 nsDn"][x] or 0.0)


class Pair93(Pair):
    def __init__(self, n_full=1100, early=0, big=10.0):
        self.L = mk_chart_lists(n_full, early, big)
        self.chart = chart_of(self.L)
        self.n = n_full
        self.F = mk_run93(self.chart, 0, n_full)
        self.Lr = mk_run93(self.chart, SKIP, n_full - SKIP)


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
        # a zone (an HTF FVG: windowed, wS = wT0) is live until delivered at its CE (hi >= CE above)
        p, _ = self.base(src=2, kind=2, price=108.0, ce=112.0)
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


class TestR119Floors(unittest.TestCase):
    """ARCH §20.2 R-119: every R-68 tolerance tau is read as max(tau, E) on a small-unit file whose exports carry 10
    decimals; the floor's binding bars are reported, and the frozen form (V-6) beside it."""
    X = "DOL Dist ATR [L2]"

    def pair(self):
        p = Pair(n_full=1400, chart_lists=mk_chart_lists(1400, early=SKIP, big=0.004, small=0.002))
        for J in (p.F, p.Lr):
            P = J["plots"]
            # the engine's target 100.001 (d = 0.5 unit) and 10-decimal exports, as PineTS stores them
            P["DOL Price"] = [None if v is None else 100.001 for v in P["DOL Price"]]
            P["t5 atr14"] = [None if a is None else round(a, 10) for a in P["t5 atr14"]]
            P[self.X] = [None if a is None else round(abs(100.001 - CLOSE) / a, 10) for a in E.units(p.chart, p.F["times"] and
                         p.chart.ix[J["times"][0]], len(J["times"]))["atr14"]]
        return p

    def test_floor_binds_and_attributes(self):
        d = self.pair().ev()["plots"][self.X]
        self.assertGreater(d["r119_floor_binds_bars"], 0)
        self.assertGreater(d["by_cause"].get("seed", 0), 50)
        self.assertNotIn("exported unit != recomputed", d["unattributed_reasons"])
        fr = d["frozen_reading"]                           # V-6: the frozen form is reported beside the floored one
        self.assertGreater(fr["unattributed"], d["unattributed"])

    def test_floor_changes_nothing_on_a_normal_unit(self):
        d = seed_pair().ev()["plots"][self.X]
        self.assertEqual(d["r119_floor_binds_bars"], 0)
        self.assertNotIn("frozen_reading", d)


def r7_pair(r7_full=0, r7_later=0, k=1.0, lower=None):
    """A Pair93 with the S20 probe's R-112 / DEV-62 fields: r7From at the run's bar r7_* (None: never), t5 r7k = k."""
    p = Pair93()
    for J, b in ((p.F, r7_full), (p.Lr, r7_later)):
        m = len(J["times"])
        J["plots"]["t5 r7From"] = [None if b is None or x < b else J["times"][b] for x in range(m)]
        J["plots"]["t5 r7k"] = [k] * m
        J["meta"] = {"missing_timeframes": [], "unknown_tickers": [], "lower": lower or []}
    return p


class TestR112R7Coverage(unittest.TestCase):
    """ARCH §20.2 R-112: session-derived disagreements are compared only where both runs' r7From are at or before the
    later run's first bar; otherwise those bars are NOT RUN "R7 coverage", never a pass (STEP_LOG S20a deviation 3: the
    bars, not the pair; the pair verdict names them)."""

    def session_disagreement(self, p):
        o = obj(p.chart, src=3, side=1, key=7, form_bar=SKIP + 500, wT0_bar=SKIP + 500, price=112.0)   # ASIA, after T0
        set_inp(p.F, "T", SKIP + 600, o)
        disagree(p.F, p.Lr, 600)

    def test_covered_pair_reads_the_disagreement(self):
        p = r7_pair(0, 0)
        self.session_disagreement(p)
        r = p.ev()
        self.assertTrue(r["r7_coverage"]["ok"])
        self.assertEqual(r["plots"]["DOL Price"]["status"], "FAIL")
        self.assertEqual(r["status"], "FAIL")

    def test_uncovered_session_bar_is_not_run(self):
        p = r7_pair(SKIP + 300, 300)                       # r7From after the later run's first bar
        self.session_disagreement(p)
        r = p.ev()
        self.assertFalse(r["r7_coverage"]["ok"])
        self.assertEqual(r["r7_coverage"]["not_run_bars"], {"DOL Price": 1})
        pl = r["plots"]["DOL Price"]
        self.assertEqual(pl["r7_coverage_not_run_bars"], 1)
        self.assertEqual(pl["by_cause"].get("R7"), 1)
        self.assertEqual(pl["unattributed"], 0)
        self.assertEqual(r["r7_not_run"], {"DOL Price": 1, "DOL Dist ATR [L2]": 1})   # R-68: X takes its target's bar
        self.assertIn(E.R7_COVERAGE + " NOT RUN on 2 plot bar(s)", r["verdict"])
        self.assertNotEqual(r["verdict"], "PASS")          # never reported as a plain pass

    def test_uncovered_pair_still_fails_on_a_non_session_disagreement(self):
        p = r7_pair(SKIP + 300, 300)
        self.session_disagreement(p)
        o = obj(p.chart, src=1, side=1, key=9, form_bar=SKIP + 500, wT0_bar=SKIP + 500, price=113.0)
        set_inp(p.F, "T", SKIP + 700, o)
        disagree(p.F, p.Lr, 700)
        r = p.ev()
        self.assertEqual(r["plots"]["DOL Price"]["status"], "FAIL")
        self.assertEqual(r["status"], "FAIL")

    def test_uncovered_pair_without_session_disagreement_passes(self):
        r = r7_pair(SKIP + 300, 300).ev()
        self.assertFalse(r["r7_coverage"]["ok"])
        self.assertEqual(r["status"], "PASS")

    def test_never_covered_is_not_ok(self):
        self.assertFalse(r7_pair(None, 0).ev()["r7_coverage"]["ok"])


class TestDEV62MissingTimeframe(unittest.TestCase):
    """VALIDATION_PLAN DEV-62: a pair is NOT RUN "missing timeframe" on a meta missing timeframe or unknown ticker, or
    when R7 requests a lower timeframe (k > 1) and the run has no --lower file."""

    def test_clean_pair_runs(self):
        self.assertEqual(r7_pair().ev()["status"], "PASS")
        self.assertEqual(r7_pair(k=2.0, lower=[{"file": "x", "tf": "5"}]).ev()["status"], "PASS")

    def test_missing_timeframes(self):
        p = r7_pair()
        p.Lr["meta"]["missing_timeframes"] = ["30"]
        r = p.ev()
        self.assertEqual(r["status"], E.NOT_RUN)
        self.assertTrue(r["why_not_run"].startswith(E.MISSING_TF))

    def test_unknown_tickers(self):
        p = r7_pair()
        p.F["meta"]["unknown_tickers"] = ["CME_MINI:XX1!"]
        self.assertEqual(p.ev()["status"], E.NOT_RUN)

    def test_lower_tf_without_lower_file(self):
        r = r7_pair(k=2.0).ev()
        self.assertEqual(r["status"], E.NOT_RUN)
        self.assertIn("no --lower file", r["why_not_run"])


def write_chart_csv(path, L):
    with gzip.open(path, "wt") as f:
        f.write("time,open,high,low,close,volume\n")
        for i in range(len(L["t"])):
            f.write(f"{L['t'][i]},{L['o'][i]},{L['h'][i]},{L['l'][i]},{L['c'][i]},1\n")


def sha256_of(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class TestControlStage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.L = mk_chart_lists(1100)
        self.chart = chart_of(self.L)
        self.csv = os.path.join(self.dir, "X.csv.gz")
        write_chart_csv(self.csv, self.L)
        self.skip = SKIP
        # R-103: the synthetic file is a milestone file here (name and SHA-256), so R-67's tail and cap are read
        self._ms_files = E.MILESTONE_FILES
        E.MILESTONE_FILES = dict(E.MILESTONE_FILES, **{"X.csv.gz": sha256_of(self.csv)})

    def tearDown(self):
        E.MILESTONE_FILES = self._ms_files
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
        # R-103: the same pair on a file that is not a milestone file is NOT APPLICABLE (exit 3), never PASS
        E.MILESTONE_FILES = self._ms_files
        self.assertEqual(E.main(["pair", pf, pl, "--data", self.csv]), 3)
        disagree(F, L, 200)
        with open(pl, "w") as f:
            json.dump(L, f)
        self.assertEqual(E.main(["pair", pf, pl, "--data", self.csv]), 1)   # unattributed btc 201 > 120 fails anywhere
        E.MILESTONE_FILES = dict(self._ms_files, **{"X.csv.gz": sha256_of(self.csv)})
        self.assertEqual(E.main(["pair", pf, pl, "--data", self.csv]), 1)
        self.assertEqual(E.main(["pair", pf, "--data", self.csv]), 2)


class TestR93(unittest.TestCase):
    """The S10 probe layout (ARCH §20.2 R-93; STEP_LOG S10 items 32 and 35)."""
    J = 50

    def mk(self):
        return Pair93(n_full=600, early=SKIP + 5, big=40.0)

    def units_at(self, p, j):
        return p.F["plots"]["t5 atrE"][p.fx(j)], p.Lr["plots"]["t5 atrE"][j]

    def test_layout_detected_and_identical_pair_passes(self):
        p = Pair93()
        r = p.ev()
        self.assertTrue(r["pass"])
        self.assertEqual(r["layout"], "R-93")
        self.assertEqual(r["tags"], list(E.R93_TAGS))
        self.assertEqual(r["K"], 32)

    def test_mixed_layouts_are_an_error(self):
        p = Pair93()
        p.Lr = mk_run(p.chart, SKIP, p.n - SKIP)
        with self.assertRaises(E.EvalError):
            p.ev()

    def test_missing_side_slots_or_mintick_is_not_a_probe_run(self):
        p = Pair93()
        p.Lr = mk_run93(p.chart, SKIP, p.n - SKIP, K=16)
        with self.assertRaises(E.EvalError):
            p.ev()
        p = Pair93()
        p.Lr["plots"]["t5 mintick"] = [None] * (p.n - SKIP)
        with self.assertRaises(E.EvalError):
            p.ev()

    def test_P_through_each_side_tag(self):
        for tag, side in (("Tu", 1), ("Td", -1), ("Cu", 1), ("Cd", -1), ("Ku", 1), ("Kd", -1)):
            p = Pair93()
            price = 110.0 if side == 1 else 90.0
            set_inp(p.F, tag, p.fx(self.J), obj(p.chart, side=side, price=price))
            disagree(p.F, p.Lr, self.J)
            self.assertTrue(cause(p.ev(), self.J).startswith(f"P:F{tag}:src6"), tag)

    def test_presence_is_read_on_the_inputs_side(self):
        # the other run holds the same (src, kind, state, price) on side -1 only: absent from its side +1 near set, so P;
        # held on side +1: not P
        p = Pair93()
        o = obj(p.chart)
        set_inp(p.F, "Tu", p.fx(self.J), o)
        set_ns93(p.Lr, self.J, -1, [o])
        disagree(p.F, p.Lr, self.J)
        self.assertIsNotNone(cause(p.ev(), self.J))
        set_ns93(p.Lr, self.J, 1, [o])
        self.assertIsNone(cause(p.ev(), self.J))

    def test_side_overflow_is_fail_closed_on_that_side_only(self):
        p = Pair93()
        set_inp(p.F, "Tu", p.fx(self.J), obj(p.chart))
        disagree(p.F, p.Lr, self.J)
        set_ns93(p.Lr, self.J, -1, [], n=33)            # side -1 overflows: the side +1 input is still read
        r = p.ev()
        self.assertIsNotNone(cause(r, self.J))
        self.assertEqual(r["ns_overflow_bars"]["later"], 1)
        set_ns93(p.Lr, self.J, 1, [], n=33)             # side +1 overflows: unusable
        r = p.ev()
        self.assertIsNone(cause(r, self.J))
        self.assertGreater(r["p_inputs_skipped_ns_overflow"], 0)

    def test_rule_codes_are_R93s(self):
        # rule 3 is the ejection; a rule-1 record (registry re-entry) with an ejection straddle is not U
        p = self.mk()
        x0, j = 60, 70
        uF, uL = self.units_at(p, x0)
        raw = 15.5 * uL
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        set_inp(p.F, "Tu", p.fx(j), o)
        disagree(p.F, p.Lr, j)
        p.Lr["plots"]["t5 ejRan"][x0] = 1.0
        add_rec(p.Lr, x0, 3, o["hid"], raw, uL, o["price"])
        r = p.ev()
        self.assertEqual([u["rule"] for u in r["U_objects"]], ["eject"])
        self.assertTrue(cause(r, j).startswith("U:eject@60:FTu"))
        self.assertEqual(r["records_without_pass_flag"], 0)
        p = self.mk()
        set_inp(p.F, "Tu", p.fx(j), o)
        disagree(p.F, p.Lr, j)
        add_rec(p.Lr, x0, 1, o["hid"], raw, uL, o["price"])
        r = p.ev()
        self.assertEqual(r["U_objects"], [])
        self.assertEqual(r["records_without_pass_flag"], 1)       # rule 1 needs t5 regRan

    def test_registry_and_park_reentry_codes(self):
        for rule, flag, name in ((1, "t5 regRan", "reentry"), (2, "t5 parkRan", "park")):
            p = self.mk()
            x0, j = 60, 66
            uF, uL = self.units_at(p, x0)
            raw = 9.5 * uF
            o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
            add_rec(p.F, p.fx(x0), rule, o["hid"], raw, uF, o["price"])
            p.F["plots"][flag][p.fx(x0)] = 1.0
            p.Lr["plots"][flag][x0] = 1.0
            set_inp(p.F, "Cu", p.fx(j), o)
            disagree(p.F, p.Lr, j)
            r = p.ev()
            self.assertEqual([u["rule"] for u in r["U_objects"]], [name])
            self.assertTrue(cause(r, j).startswith(f"U:{name}@60:FCu"), name)
            p.Lr["plots"][flag][x0] = 0.0                  # the other run did not run that pass: not U
            self.assertEqual(p.ev()["U_objects"], [])

    def test_keeper_price_must_be_the_records(self):
        # residual 1: the keeper holds the object at the record's P (same raw quantity abs(P - C) in both runs)
        p = self.mk()
        x0, j = 60, 70
        uF, uL = self.units_at(p, x0)
        raw = 15.5 * uL
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        p.Lr["plots"]["t5 ejRan"][x0] = 1.0
        add_rec(p.Lr, x0, 3, o["hid"], raw, uL, o["price"])
        moved = dict(o, price=o["price"] + MINTICK)
        set_inp(p.F, "Tu", p.fx(j), moved)                # the keeper (full) holds it one tick away
        disagree(p.F, p.Lr, j)
        r = p.ev()
        self.assertIsNone(cause(r, j))
        self.assertGreater(r["U_keeper_price_mismatch"], 0)
        set_inp(p.F, "Tu", p.fx(j), o)
        r = p.ev()
        self.assertTrue(cause(r, j).startswith("U:eject@60:FTu"))
        self.assertEqual(r["U_keeper_price_mismatch"], 0)

    def test_keeper_price_via_near_set_slot(self):
        # the object is the later run's input on j; the keeper (full) holds its key in its side +1 near set: the slot's
        # price ticks must be the record's
        p = self.mk()
        x0, j = 60, 70
        uF, uL = self.units_at(p, x0)
        raw = 15.5 * uL
        o = obj(p.chart, src=2, form_bar=SKIP + 20, wT0_bar=SKIP + 20, price=CLOSE + raw)
        p.Lr["plots"]["t5 ejRan"][x0] = 1.0
        add_rec(p.Lr, x0, 3, o["hid"], raw, uL, o["price"])
        set_inp(p.Lr, "Cu", j, o)
        disagree(p.F, p.Lr, j)
        moved = dict(o, q=sq(o["src"], o["kind"], o["st"], o["price"] + MINTICK))
        set_ns93(p.F, p.fx(j), 1, [moved])
        r = p.ev()
        self.assertIsNone(cause(r, j))
        self.assertGreater(r["U_keeper_price_mismatch"], 0)
        set_ns93(p.F, p.fx(j), 1, [o])
        self.assertTrue(cause(p.ev(), j).startswith("U:eject@60:LCu"))
        set_ns93(p.F, p.fx(j), 1, [])
        set_ns93(p.F, p.fx(j), -1, [o])                   # held on the other side only: not held
        self.assertIsNone(cause(p.ev(), j))

    def test_session_cut_by_the_start_is_P_not_a_defect(self):
        # residual 2 (aligned with R-67): a later-run session level (src 3) with wS = wT0 < T0 can be P
        p = Pair93()
        set_inp(p.Lr, "Tu", self.J, obj(p.chart, src=3, form_bar=0, wT0_bar=0))
        disagree(p.F, p.Lr, self.J)
        r = p.ev()
        self.assertTrue(cause(r, self.J).startswith("P:LTu:src3"))
        self.assertEqual(r["later_chart_prestart_inputs"], 0)

    def test_later_chart_fvg_prestart_is_a_defect(self):
        p = Pair93()
        set_inp(p.Lr, "Tu", self.J, obj(p.chart, src=13, kind=2, form_bar=SKIP, wT0_bar=SKIP, price=108.0, ce=112.0))
        disagree(p.F, p.Lr, self.J)
        r = p.ev()
        self.assertIsNone(cause(r, self.J))
        self.assertGreater(r["later_chart_prestart_inputs"], 0)

    def test_ob_has_no_wS(self):
        p = Pair93()
        set_inp(p.F, "Tu", p.fx(self.J), obj(p.chart, src=13, kind=4, form_bar=0, wT0_bar=0, price=108.0, ce=112.0))
        disagree(p.F, p.Lr, self.J)
        self.assertIsNone(cause(p.ev(), self.J))

    def test_selection_diff_reads_tags_and_challenger_counts(self):
        p = Pair93()
        A = mk_run93(p.chart, 0, p.n)
        B = mk_run93(p.chart, 0, p.n)
        self.assertEqual(E.selection_diff(A, B), (0, None))
        B["plots"]["t5 chUp"][7] = 1.0
        self.assertEqual(E.selection_diff(A, B), (1, 7))
        set_inp(B, "Kd", 9, obj(p.chart, side=-1, price=90.0))
        self.assertEqual(E.selection_diff(A, B), (2, 7))
        with self.assertRaises(E.EvalError):
            E.selection_diff(A, mk_run(p.chart, 0, p.n))



# ---- R-94: the Draw Score ring class (ARCH §20.2 R-94; VALIDATION_PLAN DEV-53) ----
REF_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ref")
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")


def eta_at(i, side):
    # a deterministic eta* stream on chart bar i (distinct values, with a few exact ties between the two sides)
    return ((i * 37 + 11) % 101) / 101.0 if side == 1 else ((i * 53 + 7) % 97) / 97.0


def push_list(P, x0, n, lg, warm, eng):
    return [P[lg][x] if x >= warm and P[eng][x] is not None and P[lg][x] is not None else None
            for x in range(x0, x0 + n)]


class RingPair:
    """A small ring pair for ring_eval: ring 10 bars, warm 3, DS_MIN 4, skip 7, later run 60 bars, b 20. Plots: eng (the
    engine mask), Tu / Td (the target prices), Eu / Ed (eta*), DSu / DSd (the exported DS, recomputed by export())."""
    RB, WARM, DMIN, S, NL, B = 10, 3, 4, 7, 60, 20
    RING = [("DSu", "Tu", "Eu"), ("DSd", "Td", "Ed")]

    def __init__(self):
        nF = self.S + self.NL
        self.F = {"eng": [1.0] * nF, "Tu": [110.0] * nF, "Td": [90.0] * nF,
                  "Eu": [eta_at(i, 1) for i in range(nF)], "Ed": [eta_at(i, -1) for i in range(nF)]}
        self.L = {k: list(v[self.S:]) for k, v in self.F.items()}
        self.tcause = {"Tu": {}, "Td": {}}
        self.tpass = {"Tu": True, "Td": True}
        self.export()

    def export(self):
        for P in (self.F, self.L):
            n = len(P["eng"])
            bu, bd, _, _ = E.ds_bruteforce(push_list(P, 0, n, "Eu", self.WARM, "eng"),
                                           push_list(P, 0, n, "Ed", self.WARM, "eng"), self.RB, self.DMIN)
            P["DSu"], P["DSd"] = bu, bd

    def ev(self):
        return E.ring_eval(self.F, self.L, self.S, self.RING, self.B, self.tcause, self.tpass, ring_bars=self.RB,
                           warm=self.WARM, ds_min=self.DMIN, engine="eng")

    def target_moves(self, u, eta=0.995, cause="P:FTu:src6"):
        # the later run's up target moves on later slot u, with a new eta* (pushed): the rank of the slot changes
        self.L["Tu"][u] = 111.0
        self.L["Eu"][u] = eta
        if cause:
            self.tcause["Tu"][u] = cause
        self.export()

    def residue(self, u, eta=0.996):
        # eta* differs on later slot u where both targets agree (a non-Sigma slot)
        self.L["Eu"][u] = eta
        self.export()


class TestRing(unittest.TestCase):
    def test_identical_pair_passes_with_empty_sigma(self):
        p = RingPair()
        r = p.ev()
        self.assertTrue(r["pass"], r["failed"])
        self.assertEqual(r["sigma"], {"Tu": 0, "Td": 0})
        self.assertIsNone(r["sigma_last"])
        self.assertEqual(r["ds"]["DSu"]["diff_post"] + r["ds"]["DSd"]["diff_post"], 0)
        self.assertEqual(r["compared"], RingPair.NL - RingPair.B)
        self.assertGreater(r["ds"]["DSu"]["nonna_post"], 0)

    def test_attributed_target_slot_that_moves_DS_is_attributed(self):
        p = RingPair()
        u = 25
        p.target_moves(u)
        r = p.ev()
        self.assertTrue(r["pass"], r["failed"])
        self.assertEqual(r["sigma"], {"Tu": 1, "Td": 0})
        self.assertEqual(r["sigma_slots"]["Tu"], [u])
        d = r["ds"]["DSu"]
        self.assertGreater(d["diff_post"], 0)
        self.assertEqual(d["attributed"], d["diff_post"])
        self.assertEqual(r["unattributed_ds_bars"], 0)
        # the slot leaves the ring after ring_bars bars: no difference after u + ring_bars - 1
        self.assertLessEqual(r["last_attributed"], u + RingPair.RB - 1)
        self.assertEqual(r["C4"]["DSu"]["mismatch"], 0)
        self.assertEqual(r["C4"]["DSd"]["mismatch"], 0)

    def test_the_same_slot_unattributed_fails_C4(self):
        p = RingPair()
        u = 25
        p.target_moves(u, cause=None)          # R-67 leaves the target disagreement unattributed
        r = p.ev()
        self.assertFalse(r["pass"])
        self.assertIn("C4", r["failed"])
        self.assertEqual(r["sigma"], {"Tu": 0, "Td": 0})
        self.assertEqual(r["unatt_target_slots"]["Tu"], 1)
        self.assertGreater(r["c4_bars_with_unatt_target_slot"], 0)
        self.assertEqual(r["ds"]["DSu"]["attributed"], 0)
        self.assertGreater(r["unattributed_ds_bars"], 0)
        # a W (or any non-P/U/S) cause does not put the slot in Sigma either
        p = RingPair()
        p.target_moves(u, cause="W")
        r = p.ev()
        self.assertFalse(r["pass"])
        self.assertEqual(r["sigma"]["Tu"], 0)

    def test_a_DS_difference_beyond_the_last_sigma_slot_plus_ring_is_unattributed(self):
        p = RingPair()
        u0, u1 = 22, 40                         # u1 > u0 + ring_bars - 1
        p.target_moves(u0)
        p.residue(u1)
        r = p.ev()
        self.assertFalse(r["pass"])
        self.assertIn("C4", r["failed"])
        self.assertEqual(r["sigma_last"], u0)
        self.assertEqual(r["ds"]["DSu"]["attributed"], 0)
        self.assertIn(u1, r["unatt_ds_bars"])
        self.assertIn(u1, r["unatt_ds_no_sigma"])
        self.assertGreater(r["unatt_ds_no_sigma_bars"], 0)

    def test_a_residue_on_a_non_sigma_slot_inside_the_window_fails_C4(self):
        p = RingPair()
        u0, u1 = 25, 27                         # the residue sits inside the Sigma slot's window, at j >= b
        p.target_moves(u0)
        p.residue(u1)
        r = p.ev()
        self.assertFalse(r["pass"])
        self.assertEqual(r["failed"], ["C4"])
        self.assertTrue(r["clauses"]["C1"])
        self.assertEqual(r["C4"]["DSu"]["first"][0], u1)
        self.assertEqual(r["sigma"], {"Tu": 1, "Td": 0})
        self.assertEqual(r["ds"]["DSu"]["attributed"], 0)

    def test_a_residue_before_b_is_not_compared(self):
        p = RingPair()
        p.residue(RingPair.B - RingPair.RB - 1)   # its window closes before b
        r = p.ev()
        self.assertTrue(r["pass"], r["failed"])
        self.assertGreater(r["ds"]["DSu"]["diff_pre"], 0)
        self.assertEqual(r["ds"]["DSu"]["diff_post"], 0)

    def test_an_engine_DS_that_differs_from_the_brute_force_fails_C1(self):
        p = RingPair()
        j = 30
        p.L["DSu"][j] = p.L["DSu"][j] + 1
        r = p.ev()
        self.assertFalse(r["pass"])
        self.assertEqual(r["failed"], ["C1"])
        self.assertEqual(r["C1"]["later"]["DSu"]["mismatch"], 1)
        self.assertEqual(r["C1"]["later"]["DSu"]["first"], [j])
        self.assertEqual(r["C1"]["full"]["DSu"]["mismatch"], 0)
        self.assertEqual(r["unattributed_ds_bars"], 1)
        # an na where the brute force has a value is a C1 mismatch too
        p = RingPair()
        p.F["DSd"][p.S + j] = None
        r = p.ev()
        self.assertIn("C1", r["failed"])
        self.assertEqual(r["C1"]["full"]["DSd"]["mismatch"], 1)

    def test_C3_failure_fails_the_pair(self):
        p = RingPair()
        u = 25
        p.target_moves(u)
        p.tpass["Tu"] = False
        r = p.ev()
        self.assertFalse(r["pass"])
        self.assertEqual(r["failed"], ["C3"])
        self.assertEqual(r["ds"]["DSu"]["attributed"], 0)

    def test_a_raw_tv9_split_is_a_checker_defect_and_fails_the_pair(self):
        # R-101: the ranked value is always in the ring in C1 and C4, so the nine-digit count equals the raw one; the
        # split count is a sentinel. A faulty nine-digit count (one short) must fail the pair, never be class (c).
        p = RingPair()
        r = p.ev()
        self.assertTrue(r["pass"], r["failed"])
        self.assertEqual(r["tv9_split_bars"], {"full": 0, "later": 0, "hybrid": 0})
        orig = E._count9
        try:
            E._count9 = lambda srt, v: orig(srt, v) - 1
            r = p.ev()
        finally:
            E._count9 = orig
        self.assertFalse(r["pass"])
        self.assertIn("tv9-sentinel", r["failed"])
        self.assertTrue(r["clauses"]["C1"] and r["clauses"]["C4"])
        self.assertEqual(r["ds"]["DSu"]["attributed"], 0)

    def test_a_key_only_difference_at_an_equal_price_is_not_in_sigma(self):
        p = RingPair()
        u = 30
        p.tcause["Tu"][u] = "P:FTu:src6"        # attributed on another plot (the key); the price plot agrees
        r = p.ev()
        self.assertTrue(r["pass"], r["failed"])
        self.assertEqual(r["sigma"], {"Tu": 0, "Td": 0})
        p.residue(u)                            # and an eta* that moves there is not carried by Sigma
        r = p.ev()
        self.assertFalse(r["pass"])
        self.assertIn("C4", r["failed"])
        self.assertEqual(r["sigma"], {"Tu": 0, "Td": 0})

    def test_na_equals_na_only_on_the_target(self):
        p = RingPair()
        u = 25
        p.L["Td"][u] = None                     # the down target becomes na in the later run: a disagreement
        p.L["Ed"][u] = None                     # the side has no T: no push
        p.tcause["Td"][u] = "U:eject"
        p.export()
        r = p.ev()
        self.assertTrue(r["pass"], r["failed"])
        self.assertEqual(r["sigma"], {"Tu": 0, "Td": 1})

    def test_sigma_starts_at_warm_and_engine_mask_gates_pushes(self):
        p = RingPair()
        p.L["Tu"][1] = 111.0                    # below warm by the later run's count: never in Sigma
        p.tcause["Tu"][1] = "P:FTu:src6"
        r = p.ev()
        self.assertEqual(r["sigma"]["Tu"], 0)
        p = RingPair()
        for P, x in ((p.F, p.S + 30), (p.L, 30)):
            P["eng"][x] = None                  # a bar the engine did not run: no push in either run
            P["Eu"][x] = 0.5                    # an exported value there is not pushed
        p.export()
        self.assertIsNone(p.L["DSu"][30])
        self.assertTrue(p.ev()["pass"])

    def test_suffix_and_plot_checks(self):
        p = RingPair()
        with self.assertRaises(E.EvalError):
            E.ring_eval(p.F, p.L, p.S + 1, p.RING, p.B, p.tcause, p.tpass, ring_bars=p.RB, warm=p.WARM,
                        ds_min=p.DMIN, engine="eng")
        del p.L["Ed"]
        with self.assertRaises(E.EvalError):
            p.ev()

    def test_parse_ring(self):
        r = E.parse_ring("A@B/C, D@E/F")
        self.assertEqual(r, [("A", "B", "C"), ("D", "E", "F")])
        for bad in ("A@B/C", "A@B/C,D@E", "A@B/C,D@E/F,G@H/I", "A/B@C,D@E/F"):
            with self.assertRaises(E.EvalError):
                E.parse_ring(bad)

    def test_bruteforce_ring_window_rounding_and_ties(self):
        # ring of 3 bars, DS_MIN 2: hand-counted values
        vu = [0.5, 0.2, None, 0.5, 0.9]
        vd = [0.1, 0.5, 0.3, None, None]
        du, dd, rn, _ = E.ds_bruteforce(vu, vd, ring_bars=3, ds_min=2)
        self.assertEqual(rn, [2, 4, 5, 4, 3])
        # bar 0: {0.1, 0.5}: up 0.5 -> 2/2 = 100, down 0.1 -> 1/2 = 50
        self.assertEqual((du[0], dd[0]), (100, 50))
        # bar 1: {0.1, 0.5, 0.2, 0.5}: up 0.2 -> 2/4 = 50; down 0.5 -> 4/4 (ties counted: x <= v) = 100
        self.assertEqual((du[1], dd[1]), (50, 100))
        # bar 2: {0.1, 0.5, 0.2, 0.5, 0.3}: up none; down 0.3 -> 3/5 = 60
        self.assertEqual((du[2], dd[2]), (None, 60))
        # bar 3: bar 0 left: {0.2, 0.5, 0.3, 0.5}: up 0.5 -> 4/4 = 100
        self.assertEqual(du[3], 100)
        # bar 4: {0.3, 0.5, 0.9}: up 0.9 -> 3/3 = 100
        self.assertEqual(du[4], 100)
        # half up: 1/8 = 12.5 -> 13
        du, _, _, _ = E.ds_bruteforce([0.0] + [1.0] * 7, [None] * 8, ring_bars=8, ds_min=8)
        self.assertIsNone(du[6])
        self.assertEqual(du[7], 100)
        du, _, _, _ = E.ds_bruteforce([1.0] * 7 + [0.0], [None] * 8, ring_bars=8, ds_min=8)
        self.assertEqual(du[7], 13)
        # below DS_MIN: na
        du, _, _, _ = E.ds_bruteforce([0.1, 0.2], [None, None], ring_bars=5, ds_min=3)
        self.assertEqual(du, [None, None])

    def test_bruteforce_against_ref_s10_prior(self):
        # the stdlib brute force against ref_s10_prior.draw_score_bruteforce: a synthetic stream with exact ties, na
        # gaps and non-engine bars, and the S10 runs' exported logits (when the runs exist)
        sys.path.insert(0, REF_DIR)
        try:
            import ref_s10_prior as RS  # noqa: E402
        except ImportError as e:  # pragma: no cover - the Phase 5 venv has numpy
            self.skipTest(f"ref_s10_prior not importable: {e}")
        import numpy as np

        def check(eu, ed, warm, eng, rb, dm):
            ref = RS.draw_score_bruteforce(np.array([np.nan if v is None else v for v in eu], dtype=float),
                                           np.array([np.nan if v is None else v for v in ed], dtype=float),
                                           np.array(warm, dtype=bool), np.array(eng, dtype=bool),
                                           ring_bars=rb, ds_min=dm)
            pu = [v if w and e and v is not None else None for v, w, e in zip(eu, warm, eng)]
            pd = [v if w and e and v is not None else None for v, w, e in zip(ed, warm, eng)]
            bu, bd, rn, _ = E.ds_bruteforce(pu, pd, rb, dm)
            bad = 0
            for mine, theirs in ((bu, ref["ds_up"]), (bd, ref["ds_dn"])):
                for a, b2 in zip(mine, theirs):
                    if (a is None) != (b2 != b2) or (a is not None and a != int(b2)):
                        bad += 1
            bad += sum(1 for a, b2 in zip(rn, ref["ring_n"]) if a != int(b2))
            return bad

        n = 900
        eu = [None if i % 13 == 0 else round(eta_at(i, 1), 2) for i in range(n)]    # rounded: many exact ties
        ed = [None if i % 17 == 0 else round(eta_at(i, -1), 2) for i in range(n)]
        warm = [i >= 50 for i in range(n)]
        eng = [i % 29 != 0 for i in range(n)]
        self.assertEqual(check(eu, ed, warm, eng, 200, 60), 0)
        ran = 0
        for nm in ("S10P_NQ60.json", "S10P_NQ60_s250.json"):
            fp = os.path.join(OUT_DIR, nm)
            if not os.path.exists(fp):
                continue
            with open(fp) as f:
                J = json.load(f)
            P = J["plots"]
            eng_t = E.RING_ENGINE if E.RING_ENGINE in P else "PARITY S10 unit [L1]"   # the S10 runs predate S20's probe title
            m = len(P[eng_t])
            eng = [v is not None for v in P[eng_t]]
            warm = [i >= E.RING_WARM for i in range(m)]
            self.assertEqual(check(P["PARITY S10 logitUp [K3·L4]"], P["PARITY S10 logitDn [K3·L4]"], warm, eng,
                                   E.RING_BARS, E.RING_MIN), 0, nm)
            ran += 1
        if not ran:
            self.skipTest("no S10 run in out/ (behavioural/S10.sh writes them)")


class TestRingPair(unittest.TestCase):
    """The ring class through evaluate_pair: R-67's verdict and causes on the target plots are carried into Sigma."""
    RING = [("DSu", "DOL Price", "Eu"), ("DSd", "TPd", "Ed")]
    TARGETS = "DOL Price,TPd"
    U = 900                 # a warm later slot whose ring window reaches past b = 1,013 (later run: 1,060 bars)

    def mk(self, attributed=True):
        p = Pair93()
        for J, i0 in ((p.F, 0), (p.Lr, SKIP)):
            P = J["plots"]
            n = len(P["DOL Price"])
            P[E.RING_ENGINE] = [1.0] * n
            P["TPd"] = [90.0] * n
            P["Eu"] = [eta_at(i0 + x, 1) for x in range(n)]
            P["Ed"] = [eta_at(i0 + x, -1) for x in range(n)]
        if attributed:
            set_inp(p.F, "Tu", p.fx(self.U), obj(p.chart, side=1, price=110.0))
        disagree(p.F, p.Lr, self.U)
        p.Lr["plots"]["Eu"][self.U] = 0.995
        for J in (p.F, p.Lr):
            P = J["plots"]
            n = len(P["Eu"])
            bu, bd, _, _ = E.ds_bruteforce(push_list(P, 0, n, "Eu", E.RING_WARM, E.RING_ENGINE),
                                           push_list(P, 0, n, "Ed", E.RING_WARM, E.RING_ENGINE))
            P["DSu"], P["DSd"] = bu, bd
        return p

    def ev(self, p, static="NONE", **kw):
        # R-104: b is derived from the declared prior-cell static clause (NONE: 513 + 500 = 1,013 at any skip)
        return p.ev(targets=E.parse_targets(self.TARGETS), ring=self.RING, prior_static=static, **kw)

    def test_attributed_target_carries_the_DS_differences(self):
        p = self.mk()
        r = self.ev(p)
        self.assertTrue(cause(r, self.U).startswith("P:FTu"))
        g = r["ring"]
        self.assertTrue(g["pass"], g["failed"])
        self.assertTrue(r["pass"])
        self.assertEqual(g["sigma"], {"DOL Price": 1, "TPd": 0})
        self.assertGreater(g["ds"]["DSu"]["diff_post"] + g["ds"]["DSd"]["diff_post"], 0)
        self.assertEqual(g["ds"]["DSu"]["attributed"], g["ds"]["DSu"]["diff_post"])
        self.assertEqual(g["ds"]["DSd"]["attributed"], g["ds"]["DSd"]["diff_post"])
        # before b the warm-up of the later run's own count shows as DS differences that are never compared
        self.assertGreater(g["ds"]["DSu"]["diff_pre"], 0)

    def test_b_is_derived_never_passed(self):
        # R-104 (1): b = 1,013 on a NONE pair at any skip; a given --ring-from must equal it, else an input error
        p = self.mk()
        g = self.ev(p, ring_from=1013)["ring"]
        self.assertEqual(g["b"], 1013)
        self.assertEqual(g["b_derived"]["b"], 1013)
        self.assertEqual(g["b_derived"]["prior_static"], "NONE")
        with self.assertRaises(E.EvalError):
            self.ev(p, ring_from=700)
        with self.assertRaises(E.EvalError):
            self.ev(p, ring_from=1349)
        # a RESEARCH pair on a file with no stated bound (the synthetic chart) is an input error, at any skip
        with self.assertRaises(E.EvalError):
            self.ev(p, static="RESEARCH")

    def test_unattributed_target_fails_C3_and_C4(self):
        p = self.mk(attributed=False)
        r = self.ev(p)
        g = r["ring"]
        self.assertFalse(r["pass"])
        self.assertIn("C3", g["failed"])
        self.assertIn("C4", g["failed"])
        self.assertEqual(g["sigma"]["DOL Price"], 0)

    def test_ring_needs_b_and_primary_targets(self):
        p = self.mk()
        with self.assertRaises(E.EvalError):
            p.ev(targets=E.parse_targets(self.TARGETS), ring=self.RING)
        with self.assertRaises(E.EvalError):
            p.ev(targets=E.parse_targets("DOL Price"), ring=self.RING, prior_static="NONE")
        with self.assertRaises(E.EvalError):
            p.ev(targets=E.parse_targets(self.TARGETS), ring=self.RING, prior_static="SOMETIMES")
        del p.Lr["plots"][E.RING_ENGINE]
        with self.assertRaises(E.EvalError):
            self.ev(p)


# ---- R-103 / R-104 / R-105 (S12 tools follow-up; ARCH §20.2) ----
ES_SHA = "f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c"


def tiny_chart(name, sha256=None, milestone=False):
    return E.Chart([T_BASE, T_BASE + STEP], [1.0, 1.0], [1.0, 1.0], [1.0, 1.0], [1.0, 1.0], name, sha256, milestone)


class TestR104Bound(unittest.TestCase):
    """R-104 (1): b is derived from the declared prior-cell static clause and the skip, never passed."""

    def test_none_any_skip(self):
        for skip in (1, 250, 1000, 1009, 4000):
            self.assertEqual(E.derive_ring_bound("NONE", skip, tiny_chart("NQ_1h.csv.gz"))[0], 1013)

    def test_research_on_the_stated_file(self):
        es = tiny_chart("ES_5m.csv.gz", ES_SHA)
        self.assertEqual(E.derive_ring_bound("RESEARCH", 1000, es)[0], 1349)
        self.assertEqual(E.derive_ring_bound("RESEARCH", 1009, es)[0], 1349)
        self.assertEqual(E.derive_ring_bound("RESEARCH", 1009, es, ring_from=1349)[0], 1349)

    def test_research_input_errors(self):
        es = tiny_chart("ES_5m.csv.gz", ES_SHA)
        with self.assertRaises(E.EvalError):            # skip below 1,000
            E.derive_ring_bound("RESEARCH", 250, es)
        with self.assertRaises(E.EvalError):            # a file with no stated bound
            E.derive_ring_bound("RESEARCH", 1000, tiny_chart("NQ_5m.csv.gz", "0" * 64))
        with self.assertRaises(E.EvalError):            # the stated file's name with other bytes (a cut)
            E.derive_ring_bound("RESEARCH", 1000, tiny_chart("ES_5m.csv.gz", "0" * 64))
        with self.assertRaises(E.EvalError):            # a mismatched --ring-from
            E.derive_ring_bound("RESEARCH", 1000, es, ring_from=1013)
        with self.assertRaises(E.EvalError):
            E.derive_ring_bound("NONE", 250, es, ring_from=1349)
        for bad in (None, "", "none?", 1013):           # an undeclared clause
            with self.assertRaises(E.EvalError):
                E.derive_ring_bound(bad, 1000, es)

    def test_prior_static_of_and_unknown_symbol(self):
        try:
            got = {k: E.prior_static_of(*k.split("/")) for k in ("NQ/60/60", "ES/5/60", "BTC/60/60", "GC/60/60")}
        except E.EvalError as e:
            self.skipTest(f"references unavailable: {e}")
        self.assertEqual(got, {"NQ/60/60": "NONE", "ES/5/60": "RESEARCH", "BTC/60/60": "NONE", "GC/60/60": "NONE"})
        with self.assertRaises(E.EvalError):            # R-100: an unknown symbol is an input error
            E.prior_static_of("ZZZ", "60", "60")
        with self.assertRaises(E.EvalError):
            E.prior_static_of("NQ", "7x", "60")

    def test_parse_plan(self):
        pl = E.parse_plan("NQ60:NONE:250;ES5F:RESEARCH:1000,1009")
        self.assertEqual(pl["NQ60"], {"decl": "NONE", "static": "NONE", "skips": [250]})
        self.assertEqual(pl["ES5F"]["static"], "RESEARCH")
        self.assertEqual(pl["ES5F"]["skips"], [1000, 1009])
        for bad in ("NQ60:1013:250", "NQ60:250", "NQ60:NQ/60:250", ""):
            with self.assertRaises(E.EvalError):
                E.parse_plan(bad)
        try:
            pl = E.parse_plan("NQ60:NQ/60/60:250;ES5F:ES/5/60:1000,1009")
        except E.EvalError as e:
            self.skipTest(f"references unavailable: {e}")
        self.assertEqual((pl["NQ60"]["static"], pl["ES5F"]["static"]), ("NONE", "RESEARCH"))


class TestR104Presence(unittest.TestCase):
    """R-104 (2): on every warm engine bar of each run, per side, eta* is present iff the target is not na (in C1)."""

    def test_eta_without_target_fails_C1(self):
        p = RingPair()
        u = 30
        p.F["Tu"][p.S + u] = None                # the target is na in both runs (no disagreement), eta* exported
        p.L["Tu"][u] = None
        r = p.ev()
        self.assertFalse(r["pass"])
        self.assertEqual(r["failed"], ["C1", "presence"])
        self.assertTrue(r["clauses"]["C1_ds"])
        self.assertFalse(r["clauses"]["C1_presence"])
        self.assertTrue(r["clauses"]["C4"])
        for nm in ("full", "later"):
            self.assertEqual(r["C1_presence"][nm]["Tu"]["eta_without_target"], 1)
            self.assertEqual(r["C1_presence"][nm]["Tu"]["target_without_eta"], 0)
        self.assertEqual(r["C1_presence"]["later"]["Tu"]["first"], [u])

    def test_target_without_eta_fails_C1(self):
        p = RingPair()
        u = 31
        p.L["Ed"][u] = None                      # the later run shows the down target but exports no eta*
        p.export()
        r = p.ev()
        self.assertFalse(r["pass"])
        self.assertIn("C1", r["failed"])
        self.assertIn("presence", r["failed"])
        self.assertEqual(r["C1_presence"]["later"]["Td"]["target_without_eta"], 1)
        self.assertEqual(r["C1_presence"]["full"]["Td"]["target_without_eta"], 0)

    def test_presence_is_read_on_warm_engine_bars_only(self):
        p = RingPair()
        p.L["Tu"][1] = None                      # before warm by the later run's count (F's bar 8 is warm in F: kept)
        for P, x in ((p.F, p.S + 40), (p.L, 40)):
            P["eng"][x] = None                   # not an engine bar: eta* there is not read
            P["Tu"][x] = None
        p.export()
        r = p.ev()
        self.assertTrue(r["clauses"]["C1_presence"], r["C1_presence"])


class TestR105Sentinels(unittest.TestCase):
    """R-105: the window assert and the no-sigma count are checker sentinels; their tests use a faulty checker (a
    substitution set that differs from Sigma)."""

    def test_faulty_substitution_set_fires_the_window_assert(self):
        p = RingPair()
        u = 27
        p.residue(u)                             # eta* differs on a slot where both targets agree (not in Sigma)
        r = p.ev()
        self.assertEqual(r["failed"], ["C4"])    # the true checker: C4 fails, no sentinel
        self.assertFalse(r["sentinels"]["window-assert"]["fired"])
        self.assertIsNone(r["checker_defect"])
        r = E.ring_eval(p.F, p.L, p.S, p.RING, p.B, p.tcause, p.tpass, ring_bars=p.RB, warm=p.WARM, ds_min=p.DMIN,
                        engine="eng", subst={"Tu": {u}, "Td": set()})
        self.assertTrue(r["substitution_set_differs_from_sigma"])
        self.assertTrue(r["clauses"]["C1"] and r["clauses"]["C4"])
        self.assertFalse(r["pass"])
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["failed"], ["window-assert"])
        self.assertTrue(r["sentinels"]["window-assert"]["fired"])
        self.assertIn("R-105", r["checker_defect"])
        self.assertGreater(r["sentinels"]["no-sigma"]["count"], 0)
        self.assertTrue(r["sentinels"]["no-sigma"]["checker_defect"])
        self.assertEqual(r["ds"]["DSu"]["attributed"], 0)

    def test_true_substitution_set_is_silent(self):
        p = RingPair()
        p.target_moves(25)
        r = E.ring_eval(p.F, p.L, p.S, p.RING, p.B, p.tcause, p.tpass, ring_bars=p.RB, warm=p.WARM, ds_min=p.DMIN,
                        engine="eng", subst={"Tu": {25}, "Td": set()})
        self.assertFalse(r["substitution_set_differs_from_sigma"])
        self.assertTrue(r["pass"], r["failed"])
        self.assertFalse(r["sentinels"]["window-assert"]["fired"])
        self.assertEqual(r["sentinels"]["no-sigma"]["count"], 0)

    def test_reported_clause_is_labelled_and_never_gated(self):
        p = RingPair()
        p.target_moves(25)
        r = p.ev()
        self.assertTrue(r["pass"], r["failed"])
        rep = r["reported"]["last attributed <= last Sigma slot + %d" % (p.RB - 1)]
        self.assertEqual(rep["class"], "reported (implied by C1 and C4)")
        self.assertTrue(rep["holds"])
        self.assertEqual(rep["sigma_last"], 25)
        self.assertNotIn("reported", r["failed"])


class TestR103NotApplicable(unittest.TestCase):
    """R-103: R-67's tail and cap are read only when F covers a whole milestone file (name and SHA-256)."""

    def test_breakevens(self):
        b = E.breakevens([], 74, 3000)
        self.assertEqual(b["cap_breakeven"], 3713)          # ceil(74 / 0.02) + 13
        self.assertEqual(b["tail_breakeven"], 1000)         # 20 or fewer disagreements
        bad = [2276] + list(range(2900, 2920))              # 21 disagreements: the 21st-latest at later bar 2,276
        self.assertEqual(E.breakevens(bad, 0, 3000)["tail_breakeven"], 3277)
        self.assertEqual(E.breakevens(bad[1:], 0, 3000)["tail_breakeven"], 1000)
        self.assertEqual(E.breakevens([], 65, 2978)["cap_breakeven"], 3263)

    def test_non_milestone_chart_is_not_applicable(self):
        p = Pair()
        p.chart = chart_of(p.L, milestone=False)
        p.F, p.Lr = mk_run(p.chart, 0, p.n), mk_run(p.chart, SKIP, p.n - SKIP)
        r = p.ev()
        self.assertEqual(r["status"], E.NA)
        self.assertFalse(r["pass"])
        self.assertEqual(r["r67_reading"]["tail_and_cap"], E.NA)
        self.assertIn("not a milestone file", r["r67_reading"]["why"])
        self.assertEqual(r["plots"]["DOL Price"]["tail_cap"], E.NA)
        self.assertIn("breakevens", r["plots"]["DOL Price"])
        # an unattributed episode beyond R-31's 120 bars fails anywhere (FAIL beats NOT APPLICABLE)
        disagree(p.F, p.Lr, 200)
        r = p.ev()
        self.assertEqual(r["status"], "FAIL")

    def test_a_cut_of_a_milestone_file_is_not_applicable(self):
        L = mk_chart_lists(1100)
        p = Pair(chart_lists=L)
        p.chart = chart_of(L)                               # the whole file is a milestone file...
        p.F = mk_run(p.chart, 10, p.n - 10)                 # ...but F starts at chart bar 10
        p.Lr = mk_run(p.chart, SKIP, p.n - SKIP)
        r = p.ev()
        self.assertEqual(r["status"], E.NA)
        self.assertIn("not the whole file", r["r67_reading"]["why"])

    def test_ring_C3_not_applicable_and_fail_beats_it(self):
        p = RingPair()
        p.tpass = {"Tu": E.NA, "Td": "PASS"}
        r = p.ev()
        self.assertEqual(r["status"], E.NA)
        self.assertFalse(r["pass"])
        self.assertEqual(r["failed"], [])
        self.assertEqual(r["clauses"]["C3"], E.NA)
        p.residue(27)                                       # C4 fails: FAIL beats NOT APPLICABLE
        r = p.ev()
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["failed"], ["C4"])

    def test_ring_pair_off_the_milestone_files(self):
        t = TestRingPair()
        p = t.mk()
        p.chart = chart_of(p.L, milestone=False)
        for J in (p.F, p.Lr):
            J["chart_note"] = "same series"
        r = t.ev(p)
        self.assertEqual(r["status"], E.NA)
        self.assertEqual(r["ring"]["status"], E.NA)
        self.assertEqual(r["ring"]["clauses"]["C3"], E.NA)
        self.assertTrue(r["ring"]["clauses"]["C1"] and r["ring"]["clauses"]["C4"])


SIDE_T = "DOL side −1/0/+1 [K2·L4]"
TUP, TDN = "Target ▲ price [L1]", "Target ▼ price [L1]"
SIDE_SPEC = f"DOL Price,Swept DOL Price@DOL Price,{TUP},{TDN},{SIDE_T}@side:{TUP}/{TDN}"


def set_hold(J, x, T, hCh=0.0, why=1.0, hs=None, riv=None, cP=None, cM=None, Pv=None, p1=None):
    """One bar of the probe's R-142 fields: T the shown object (or None), riv (side, obj, pPrior), cP / cM / Pv
    (obj, pPrior, dAtr)."""
    P = J["plots"]
    P["t5 engine"][x] = 1.0
    P["t5 T hid"][x] = None if T is None else T["hid"]
    P["t5 czSide"][x] = 0.0 if T is None else float(T["side"])
    P[SIDE_T][x] = P["t5 czSide"][x]
    P["t5 hCh"][x], P["t5 dolWhy"][x], P["t5 hStartB"][x] = hCh, why, hs
    P["t5 dolP1"][x] = p1 if p1 is not None else (None if T is None else T["price"])
    rs, ro, rp = riv if riv else (0, None, None)
    P["t5 rivSide"][x], P["t5 rivP"][x] = float(rs), rp
    for f in ("kind", "keyTk", "formT"):
        P[f"t5 riv {f}"][x] = None if ro is None else ro[f]
    for tg, c in (("cP", cP), ("cM", cM), ("Pv", Pv)):
        P[f"t5 {tg} hid"][x] = None if c is None else c[0]["hid"]
        P[f"t5 {tg} pPrior"][x] = None if c is None else c[1]
        P[f"t5 {tg} dAtr"][x] = None if c is None else c[2]


def side_runs(p):
    """Both runs: an up target UP (110, prior 0.8, d 5) and a down target DN (90, prior 0.6, d 5) in Tu / Td and in
    the near sets on every bar; the shown target is UP from each run's bar 0 (a start, dolWhy 1, hStartB 0) and DN is
    its rival (no lead: 0.6 < 0.8 + 0.2), every bar an engine bar. Also returns X (a third up object, 105, prior 0.7)."""
    up = obj(p.chart, src=6, side=1, key=1, price=110.0)
    dn = obj(p.chart, src=6, side=-1, key=2, price=90.0)
    X = obj(p.chart, src=6, side=1, key=3, price=105.0, form_bar=200)
    for J in (p.F, p.Lr):
        m = len(J["times"])
        P = J["plots"]
        P[TUP], P[TDN] = [110.0] * m, [90.0] * m
        for k in E.SIDE_FIELDS:
            if k not in ("t5 nsUp", "t5 nsDn"):
                P[k] = [None] * m
        P[SIDE_T] = [None] * m
        for x in range(m):
            set_inp(J, "Tu", x, up)
            set_inp(J, "Td", x, dn)
            set_ns93(J, x, 1, [up])
            set_ns93(J, x, -1, [dn])
            if x == 0:
                set_hold(J, x, up, why=1.0, hs=0.0, cP=(up, 0.8, 5.0), cM=(dn, 0.6, 5.0))
            else:
                set_hold(J, x, up, why=1.0, hs=0.0, riv=(-1, dn, 0.6), cP=(up, 0.8, 5.0), cM=(dn, 0.6, 5.0),
                         Pv=(up, 0.8, 5.0))
    return up, dn, X


def hold_phase(p, up, dn, X, keep_dn=False):
    """The later run's prior of UP falls to 0.3 on bars 299-300, so DN leads by >= 0.20 for N_HOLD = 2 bars and replaces
    UP on 300 (dolWhy 5); the full run keeps UP. On 303 the full run's UP is reached (the chart's high 111) and the
    later run's DN leaves its pool (removed), and both start a new hold on X (prior 0.7 against DN's 0.6). keep_dn:
    the later run keeps DN instead (the disagreement runs to the end)."""
    L = p.Lr
    p.chart.h[SKIP + 303] = 111.0
    for x in (299, 300):
        L["plots"]["t5 Pv pPrior"][x] = 0.3
    set_hold(L, 299, up, hCh=1.0, why=1.0, hs=0.0, riv=(-1, dn, 0.6), cP=(up, 0.3, 5.0), cM=(dn, 0.6, 5.0), Pv=(up, 0.3, 5.0))
    set_hold(L, 300, dn, hCh=0.0, why=5.0, hs=300.0, riv=(-1, dn, 0.6), cP=(up, 0.3, 5.0), cM=(dn, 0.6, 5.0), Pv=(up, 0.3, 5.0))
    for x in (301, 302):
        set_hold(L, x, dn, why=5.0, hs=300.0, riv=(1, up, 0.3), cP=(up, 0.3, 5.0), cM=(dn, 0.6, 5.0), Pv=(dn, 0.6, 5.0))
    for J, off in ((p.F, SKIP), (L, 0)):
        for x in range(303, len(L["times"])):
            jx = off + x
            set_ns93(J, jx, 1, [X])
            set_inp(J, "Tu", jx, X)
            J["plots"][TUP][jx] = 110.0
    F = p.F
    set_hold(F, SKIP + 303, X, why=2.0, hs=float(SKIP + 303), cP=(X, 0.7, 3.0), cM=(dn, 0.6, 5.0), Pv=(up, 0.8, 5.0), p1=105.0)
    for x in range(SKIP + 304, len(F["times"])):
        set_hold(F, x, X, why=2.0, hs=float(SKIP + 303), riv=(-1, dn, 0.6), cP=(X, 0.7, 3.0), cM=(dn, 0.6, 5.0),
                 Pv=(X, 0.7, 3.0), p1=105.0)
    m = len(L["times"])
    if keep_dn:
        for x in range(303, m):
            set_hold(L, x, dn, why=5.0, hs=300.0, riv=(1, X, 0.7), cP=(X, 0.7, 3.0), cM=(dn, 0.6, 5.0), Pv=(dn, 0.6, 5.0))
        return
    set_ns93(L, 303, -1, [])
    set_hold(L, 303, X, why=3.0, hs=303.0, cP=(X, 0.7, 3.0), cM=None, Pv=(dn, 0.6, 5.0), p1=105.0)
    for x in range(304, m):
        set_ns93(L, x, -1, [])
        set_hold(L, x, X, why=3.0, hs=303.0, cP=(X, 0.7, 3.0), cM=None, Pv=(X, 0.7, 3.0), p1=105.0)


class TestDOLSide(unittest.TestCase):
    """R-106 item 9 with R-148's start point (S20): the DOL side class and the R-142 replay."""

    def ev(self, p):
        return p.ev(targets=E.parse_targets(SIDE_SPEC))

    def test_spec_parsing(self):
        self.assertEqual(E.side_spec(f"side:{TUP}/{TDN}"), (TUP, TDN))
        self.assertIsNone(E.side_spec(None))
        self.assertIsNone(E.side_spec("DOL Price"))
        with self.assertRaises(E.EvalError):
            E.side_spec("side:onlyone")

    def test_identical_pair_passes(self):
        p = Pair93()
        side_runs(p)
        r = self.ev(p)
        d = r["plots"][SIDE_T]
        self.assertEqual(d["replay_mismatch"]["full"] + d["replay_mismatch"]["later"], 0, d["replay_mismatch"])
        self.assertTrue(r["pass"], d)
        self.assertEqual(d["n_dis"], 0)

    def test_hold_phase_is_attributed(self):
        p = Pair93()
        up, dn, X = side_runs(p)
        hold_phase(p, up, dn, X)
        r = self.ev(p)
        d = r["plots"][SIDE_T]
        self.assertEqual(d["replay_mismatch"]["full"] + d["replay_mismatch"]["later"], 0, d["replay_mismatch"])
        self.assertEqual(d["n_dis"], 3)
        self.assertEqual(d["by_cause"], {"H": 3})
        self.assertEqual(d["unattributed"], 0)
        self.assertEqual(d["episodes_attributed"], 1)
        self.assertEqual(d["status"], "PASS")

    def test_hCh_off_by_one_fails(self):
        # R-148's planted control (PC-HOLD1): hCh off by one on one bar fails the class with every target agreeing
        p = Pair93()
        side_runs(p)
        p.Lr["plots"]["t5 hCh"][500] = 1.0
        r = self.ev(p)
        d = r["plots"][SIDE_T]
        self.assertEqual(d["n_dis"], 0)
        self.assertEqual(d["replay_mismatch"]["later"], 1)
        self.assertEqual(d["replay_mismatch"]["first_later"][0]["bar"], 500)
        self.assertEqual(d["status"], "FAIL")
        self.assertFalse(r["pass"])

    def test_wrong_replacement_fails(self):
        p = Pair93()
        up, dn, X = side_runs(p)
        hold_phase(p, up, dn, X)
        p.Lr["plots"]["t5 Pv pPrior"][300] = 0.45                 # DN leads by 0.15 < 0.20: no replacement
        d = self.ev(p)["plots"][SIDE_T]
        self.assertEqual(d["status"], "FAIL")
        self.assertIn(300, [r["bar"] for r in d["replay_mismatch"]["first_later"]])

    def test_disagreement_to_the_end_is_unattributed(self):
        p = Pair93()
        up, dn, X = side_runs(p)
        hold_phase(p, up, dn, X, keep_dn=True)
        d = self.ev(p)["plots"][SIDE_T]
        self.assertEqual(d["replay_mismatch"]["full"] + d["replay_mismatch"]["later"], 0, d["replay_mismatch"])
        self.assertEqual(d["by_cause"], {})
        self.assertEqual(d["unattributed_reasons"], {"(iii) the episode does not end before the last bar": d["n_dis"]})
        self.assertEqual(d["status"], "FAIL")

    def test_target_not_live_in_the_other_pool_is_unattributed(self):
        p = Pair93()
        up, dn, X = side_runs(p)
        hold_phase(p, up, dn, X)
        set_ns93(p.F, SKIP + 301, -1, [])                          # the later run's DN is not in the full run's pool
        d = self.ev(p)["plots"][SIDE_T]
        self.assertEqual(d["unattributed_reasons"], {"(i) a shown target is not live in both runs' pools": 3})

    def test_replay_reached_and_band(self):
        p = Pair93()
        up, dn, X = side_runs(p)
        P = p.F["plots"]
        hi, lo = list(p.chart.h), list(p.chart.l)
        hi[700] = 111.0                                            # UP traded through by one tick of 110 on bar 700
        set_hold(p.F, 700, X, why=2.0, hs=700.0, cP=(X, 0.7, 3.0), cM=(dn, 0.6, 5.0), Pv=(up, 0.8, 5.0))
        for x in range(701, len(p.F["times"])):
            set_ns93(p.F, x, 1, [X])
            set_hold(p.F, x, X, why=2.0, hs=700.0, riv=(-1, dn, 0.6), cP=(X, 0.7, 3.0), cM=(dn, 0.6, 5.0), Pv=(X, 0.7, 3.0))
        Rn = E.Run(p.F, p.chart, "full")
        near = lambda x, sd: (lambda ns: None if ns is None else ns[1])(Rn.nearset(x, sd))
        self.assertEqual(E.hold_replay(P, hi, lo, MINTICK, near), {})
        hi[700] = 110.0                                            # equality is not a hit
        self.assertIn(700, E.hold_replay(P, hi, lo, MINTICK, near))
        hi[700] = 111.0
        P["t5 Pv dAtr"][900] = 6.7                                 # X leaves the band on 900 and nothing replaces it
        self.assertEqual(sorted(E.hold_replay(P, hi, lo, MINTICK, near)), [900])

    def test_selection_diff_counts_hCh(self):
        p = Pair93()
        side_runs(p)
        import copy
        J2 = copy.deepcopy(p.F)
        J2["plots"]["t5 hCh"][77] = 1.0
        self.assertEqual(E.selection_diff(p.F, J2)[0], 1)

    def test_W_bars(self):
        p = Pair93()
        side_runs(p)
        p.Lr["plots"][SIDE_T][5] = 0.0
        d = self.ev(p)["plots"][SIDE_T]
        self.assertEqual(d["by_cause"], {"W": 1})

    # ---- S20a deviation 2 (STEP_LOG): (iii) read as "by which each run has started a new hold", R-67's causes of the
    # side targets, and the hold carry; the replay is stubbed (it has its own tests above) ----
    def ev_noreplay(self, p):
        from unittest import mock
        with mock.patch.object(E, "hold_replay", lambda *a, **k: {}):
            return self.ev(p)

    def lagged_restart(self, p, full_start, later_start):
        """Later bars 600..: the later run switches to DN (a start at 600); the full run keeps UP. The full run starts a
        new hold on UP at full_start and the later run on UP at later_start (both >= 601); from max(...) on both show UP."""
        up, dn, X = side_runs(p)
        m = len(p.Lr["times"])
        for x in range(600, m):
            if x < later_start:
                set_hold(p.Lr, x, dn, why=5.0, hs=600.0)
            else:
                set_hold(p.Lr, x, up, why=2.0, hs=float(later_start))
            if x >= full_start:
                set_hold(p.F, SKIP + x, up, why=2.0, hs=float(SKIP + full_start))
        return up, dn

    def test_iii_runs_restarting_on_consecutive_bars(self):
        # the later run starts DN at 600 and UP again at 603; the full run restarts on 603 (or on 602)
        p = Pair93()
        self.lagged_restart(p, 603, 603)
        d = self.ev_noreplay(p)["plots"][SIDE_T]
        self.assertEqual((d["n_dis"], d["by_cause"], d["status"]), (3, {"H": 3}, "PASS"))
        p = Pair93()
        self.lagged_restart(p, 602, 603)                    # the full run restarts first (602), the later run on 603
        d = self.ev_noreplay(p)["plots"][SIDE_T]
        self.assertEqual((d["by_cause"], d["status"]), ({"H": 3}, "PASS"))

    def test_iii_no_restart_by_the_end_bar_is_unattributed(self):
        p = Pair93()
        self.lagged_restart(p, 10 ** 6, 603)                # the full run never starts a new hold
        d = self.ev_noreplay(p)["plots"][SIDE_T]
        self.assertEqual(d["unattributed_reasons"],
                         {"(iii) the episode does not end where both runs have started a new hold": 3})

    def test_iii_both_restarting_inside_the_episode(self):
        # both runs start a new hold on 601 and still differ (the hold's own memory can do that), then the later run
        # restarts on UP on 603: attributed; without the later run's start on 603 the episode runs on to the end
        p = Pair93()
        up, dn = self.lagged_restart(p, 601, 603)
        set_hold(p.F, SKIP + 601, up, why=2.0, hs=float(SKIP + 601))
        set_hold(p.Lr, 601, dn, why=2.0, hs=601.0)
        set_hold(p.Lr, 602, dn, why=5.0, hs=601.0)
        d = self.ev_noreplay(p)["plots"][SIDE_T]
        self.assertEqual((d["by_cause"], d["status"]), ({"H": 3}, "PASS"))
        p = Pair93()
        up, dn = self.lagged_restart(p, 601, 10 ** 6)
        set_hold(p.F, SKIP + 601, up, why=2.0, hs=float(SKIP + 601))
        d = self.ev_noreplay(p)["plots"][SIDE_T]
        self.assertEqual(d["unattributed_reasons"], {"(iii) the episode does not end before the last bar": d["n_dis"]})
        self.assertEqual(d["status"], "FAIL")

    def test_carry_counts_the_start_on_the_last_R67_bar(self):
        # the later run's DN hold starts on 600 (a P bar); on 602-603 it is carried; the later run restarts on 604 and the
        # full run's UP hold began on 602: each run has a start in [601, 604] counted from k = 601
        d = self.ev_noreplay(self.carry_pair(604))["plots"][SIDE_T]
        self.assertEqual(d["hold_carry"]["sub_episodes"][0]["why"], None)

    def carry_pair(self, later_back):
        """Later bars 600-601: the full run shows Z (an up object formed before the later run's first bar, only in the
        full run: R-67's P on Tu and on the Target ▲ plot) and the later run DN (a start on 600); 602 on: the full run
        starts UP again and the later run keeps DN until later_back, where it starts UP."""
        p = Pair93()
        up, dn, X = side_runs(p)
        Z = obj(p.chart, src=6, side=1, key=9, price=120.0)
        m = len(p.Lr["times"])
        for x in (600, 601):
            set_inp(p.F, "Tu", SKIP + x, Z)
            set_hold(p.F, SKIP + x, Z, why=2.0, hs=float(SKIP + 600))
            p.F["plots"][TUP][SKIP + x] = 120.0
        for x in range(602, m):
            set_hold(p.F, SKIP + x, up, why=2.0, hs=float(SKIP + 602))
        for x in range(600, m):
            if x < later_back:
                set_hold(p.Lr, x, dn, why=5.0, hs=600.0)
            else:
                set_hold(p.Lr, x, up, why=2.0, hs=float(later_back))
        return p

    def test_side_target_cause_and_hold_carry(self):
        d = self.ev_noreplay(self.carry_pair(604))["plots"][SIDE_T]
        self.assertEqual(d["n_dis"], 4)
        self.assertEqual(d["by_cause"], {"P": 2, "H-carry": 2})
        self.assertEqual(d["hold_carry"]["bars"], 2)
        self.assertEqual(d["hold_carry"]["sub_episodes"], [{"a": 602, "b": 603, "why": None}])
        self.assertEqual(d["status"], "PASS")

    def test_hold_carry_to_the_end_is_unattributed(self):
        d = self.ev_noreplay(self.carry_pair(10 ** 6))["plots"][SIDE_T]
        self.assertEqual(d["by_cause"], {"P": 2})
        self.assertEqual(set(d["unattributed_reasons"]), {"hold carry (iii) the episode does not end before the last bar"})
        self.assertEqual(d["status"], "FAIL")

    def test_hold_carry_needs_both_targets_live(self):
        p = self.carry_pair(604)
        set_ns93(p.F, SKIP + 603, -1, [])                   # the later run's DN is not in the full run's pool on 603
        d = self.ev_noreplay(p)["plots"][SIDE_T]
        self.assertEqual(d["by_cause"], {"P": 2})
        self.assertEqual(d["unattributed_reasons"], {"hold carry (i) a shown target is not live in both runs' pools": 2})

    def test_side_targets_must_be_primary_targets(self):
        p = Pair93()
        side_runs(p)
        with self.assertRaises(E.EvalError):
            p.ev(targets=E.parse_targets(f"DOL Price,{SIDE_T}@side:{TUP}/{TDN}"))

    def test_missing_probe_field_is_an_error(self):
        p = Pair93()
        side_runs(p)
        del p.Lr["plots"]["t5 hCh"]
        with self.assertRaises(E.EvalError):
            self.ev(p)


M20_PLOT = "Range q10 at H [L2]"


def add_m20(J, full_from, H=2, WG=66, S=1, Ncov=50, val=-1.5):
    """Probe M20 fields: the three k = H rings fill linearly and are full (WG) from run bar full_from on."""
    m = len(J["times"])
    P = J["plots"]
    for k, v in (("t5 m20 H", H), ("t5 m20 WG", WG), ("t5 m20 S", S), ("t5 m20 Ncov", Ncov)):
        P[k] = [float(v)] * m
    sz = [float(WG if x >= full_from else max(0, WG - (full_from - x))) for x in range(m)]
    for k in ("t5 m20 nH0", "t5 m20 nH1", "t5 m20 nH2"):
        P[k] = list(sz)
    P[M20_PLOT] = [val] * m


class TestM20Length(unittest.TestCase):
    """R-106 item 8: the M20 plots' tail binds only under the length condition read from the later run's probe."""

    def pair(self, later_full_from):
        p = Pair(n_full=1300)                                      # later run 1,260 bars: the tail starts at later bar 260
        add_m20(p.F, later_full_from + SKIP)
        add_m20(p.Lr, later_full_from)
        return p

    def test_parse_tail(self):
        self.assertEqual(E.parse_tail(["A", "B@m20", "C@notrun", "D@x"]), [("A", None), ("B", "m20"), ("C", "notrun"), ("D@x", None)])

    def test_binds_when_full_long_enough(self):
        p = self.pair(260 - 52)                                    # N_cov·S + H = 52 bars before the tail start
        r = p.ev(tail_only=[M20_PLOT + "@m20"])
        self.assertTrue(r["m20_length"]["binds"])
        self.assertEqual(r["m20_length"]["full_for"], 52)
        self.assertEqual(r["plots"][M20_PLOT]["status"], "PASS")
        for j in range(1000, 1021):                                # 21 tail disagreements: 97.9 %
            p.Lr["plots"][M20_PLOT][j] = 0.0
        r = p.ev(tail_only=[M20_PLOT + "@m20"])
        self.assertEqual(r["plots"][M20_PLOT]["status"], "FAIL")
        self.assertFalse(r["pass"])

    def test_full_too_recently_is_not_run(self):
        p = self.pair(260 - 51)
        r = p.ev(tail_only=[M20_PLOT + "@m20"])
        self.assertFalse(r["m20_length"]["binds"])
        self.assertEqual(r["plots"][M20_PLOT]["status"], E.NOT_RUN)

    def test_rings_fill_after_the_tail_starts_is_not_run_and_never_passes(self):
        p = self.pair(400)
        for j in range(1000, 1021):
            p.Lr["plots"][M20_PLOT][j] = 0.0
        r = p.ev(tail_only=[M20_PLOT + "@m20"])
        d = r["plots"][M20_PLOT]
        self.assertFalse(r["m20_length"]["binds"])
        self.assertIsNone(r["m20_length"]["full_from"])
        self.assertEqual((d["status"], d["pass"], d["tail_result"]), (E.NOT_RUN, False, "FAIL"))
        self.assertTrue(r["pass"])                                 # NOT RUN neither fails nor passes the pair
        # DEV-56: the pair verdict is "PASS (M20 NOT RUN)", never PASS, with the agreement share and the last differing bar
        self.assertEqual(d["last_diff_bar"], 1020)
        self.assertEqual(r["m20_not_run"], {"min_tail_agree_pct": d["tail_agree_pct"], "last_diff_bar": 1020})
        self.assertTrue(r["verdict"].startswith("PASS (M20 NOT RUN: lowest M20 tail agreement 97.9 %"), r["verdict"])
        self.assertIn("last differing later bar 1020", r["verdict"])

    def test_binding_pair_verdict_is_plain_pass(self):
        r = self.pair(0).ev(tail_only=[M20_PLOT + "@m20"])
        self.assertTrue(r["m20_length"]["binds"])
        self.assertEqual(r["verdict"], "PASS")
        self.assertNotIn("m20_not_run", r)

    def test_a_gap_in_fullness_restarts_the_count(self):
        p = self.pair(100)
        for k in ("t5 m20 nH0", "t5 m20 nH1", "t5 m20 nH2"):
            p.Lr["plots"][k][230] = 65.0                           # one short bar 30 bars before the tail start
        self.assertFalse(p.ev(tail_only=[M20_PLOT + "@m20"])["m20_length"]["binds"])

    def test_notrun_kind(self):
        p = self.pair(0)
        r = p.ev(tail_only=[M20_PLOT + "@notrun"])
        self.assertEqual(r["plots"][M20_PLOT]["status"], E.NOT_RUN)
        self.assertEqual(r["plots"][M20_PLOT]["tail_result"], "PASS")
        self.assertNotIn("m20_length", r)

    def test_missing_probe_field_is_an_error(self):
        p = self.pair(0)
        del p.Lr["plots"]["t5 m20 nH1"]
        with self.assertRaises(E.EvalError):
            p.ev(tail_only=[M20_PLOT + "@m20"])


class TestMilestoneS16(TestControlStage):
    """The S16 additions to the milestone stage: the M20 clause needs a binding pair, and a control's must_detect."""

    def runs(self, full_from=None):
        F, L = mk_run(self.chart, 0, 1100), mk_run(self.chart, self.skip, 1100 - self.skip)
        if full_from is not None:
            add_m20(F, full_from + self.skip)
            add_m20(L, full_from)
        return F, L

    def ms2(self, variants, tail):
        logs = []
        st, res = E.milestone({"variants": variants}, self.dir, {"X": self.csv}, [self.skip],
                              E.parse_targets(E.DEFAULT_TARGETS), E.parse_seed(E.DEFAULT_SEED), tail, 120, log=logs.append)
        return st, res, logs

    def test_m20_clause_needs_a_binding_pair(self):
        un = {"unmod": {"role": "unmodified", "datasets": ["X"], "id": "UNMOD"}}
        F, L = self.runs(full_from=0)                               # tail start at later bar 60: full for 60 >= 52
        self.save("unmod", F, L)
        st, res, logs = self.ms2(un, [M20_PLOT + "@m20"])
        self.assertEqual(st, "PASS", logs)
        self.assertEqual(res["m20_pairs_binding"], [1, 1])
        F, L = self.runs(full_from=30)                              # full for 30 bars only: NOT RUN everywhere
        self.save("unmod", F, L)
        st, res, logs = self.ms2(un, [M20_PLOT + "@m20"])
        self.assertEqual(st, "FAIL", logs)
        self.assertEqual(res["m20_pairs_binding"], [0, 1])

    def test_must_detect_pair_missed_blocks(self):
        F, L = self.runs()
        self.save("unmod", F, L)
        Fc, Lc = self.runs()
        set_inp(Fc, "T", SKIP + 60, obj(self.chart, src=2, form_bar=SKIP + 1, wT0_bar=SKIP + 1))
        disagree(Fc, Lc, 60)
        self.save("pcz", Fc, Lc)
        v = {"unmod": {"role": "unmodified", "datasets": ["X"], "id": "UNMOD"},
             "pcz": {"role": "control", "twin": "unmod", "datasets": ["X"], "id": "PC-Z", "must_detect": [f"X s{SKIP}"]}}
        st, res, _ = self.ms2(v, ())
        self.assertEqual(res["controls"]["PC-Z"]["status"], "FAILS (as required)")
        self.assertEqual(st, "PASS")
        v["pcz"]["must_detect"] = ["X s9999"]
        st, res, _ = self.ms2(v, ())
        self.assertEqual(res["controls"]["PC-Z"]["status"], "PASSES (rule too wide)")
        self.assertEqual(res["controls"]["PC-Z"]["must_detect_missed"], ["X s9999"])
        self.assertEqual(st, "BLOCKED")

    def test_named_clause_control(self):
        """PC-CZ1 (DEV-56): detected only by its named clause, with its agreeing targets adding no unattributed bar."""
        F, L = self.runs()
        self.save("unmod", F, L)
        Fc, Lc = self.runs()
        set_inp(Fc, "T", SKIP + 60, obj(self.chart, src=2, form_bar=SKIP + 1, wT0_bar=SKIP + 1))
        disagree(Fc, Lc, 60)                                        # "DOL Price" disagrees, unattributed
        self.save("pcz", Fc, Lc)
        v = {"unmod": {"role": "unmodified", "datasets": ["X"], "id": "UNMOD"},
             "pcz": {"role": "control", "twin": "unmod", "datasets": ["X"], "id": "PC-Z", "must_detect": [f"X s{SKIP}"],
                     "clause": "DOL Price", "targets_agree": ["Swept DOL Price"]}}
        st, res, logs = self.ms2(v, ())
        self.assertEqual(res["controls"]["PC-Z"]["status"], "FAILS (as required)", logs)
        self.assertEqual(res["controls"]["PC-Z"]["clause_misses"], [])
        self.assertEqual(st, "PASS")
        v["pcz"]["clause"], v["pcz"]["targets_agree"] = "Swept DOL Price", []   # detected, but not by the named clause
        st, res, _ = self.ms2(v, ())
        self.assertEqual(res["controls"]["PC-Z"]["status"], "PASSES (rule too wide)")
        self.assertEqual(res["controls"]["PC-Z"]["clause_misses"], [f"X s{SKIP}: not by its clause"])
        self.assertEqual(st, "BLOCKED")
        v["pcz"]["clause"], v["pcz"]["targets_agree"] = "DOL Price", ["DOL Price"]   # its agreeing target disagrees
        st, res, _ = self.ms2(v, ())
        self.assertEqual(res["controls"]["PC-Z"]["clause_misses"], [f"X s{SKIP}: its targets disagree"])
        self.assertEqual(st, "BLOCKED")

    def test_m20_not_run_pairs_are_labelled_in_the_result(self):
        un = {"unmod": {"role": "unmodified", "datasets": ["X"], "id": "UNMOD"}}
        F, L = self.runs(full_from=0)
        self.save("unmod", F, L)
        st, res, logs = self.ms2(un, [M20_PLOT + "@m20"])
        self.assertEqual((st, res["m20_not_run_pairs"]), ("PASS", []))
        self.assertTrue(any(x.strip().endswith("pair verdict: PASS") for x in logs), logs)
        self.assertEqual(logs[-1], "T5 MILESTONE (R-67/R-68/R-31): PASS")


if __name__ == "__main__":
    unittest.main(verbosity=1)
