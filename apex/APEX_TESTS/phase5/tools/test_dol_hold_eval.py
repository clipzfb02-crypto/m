#!/usr/bin/env python3
"""Unit tests of dol_hold_eval.py (BUILD_PLAN S17 acceptance; ARCH §20.2 R-142, R-144, R-148, R-149, R-150):
(i) the replay on hand-built probe runs (a correct run passes; every tampered export the replay only compares fails;
N_HOLD and HOLD_DELTA are read from the rule, not the run), (ii) the scores on hand-counted episodes, (iii) the
FX-NQ5-1218 generator's construction. Run: python -I apex/APEX_TESTS/phase5/tools/test_dol_hold_eval.py"""
import copy
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dol_hold_eval as E  # noqa: E402

A = (2, 1000, 111)      # keys (kind, keyTk, formT)
B = (3, 900, 222)
D = (3, 850, 333)
Z = (2, 1200, 444)


class FakeRun(E.Run):
    """A probe run built in memory: rows of {title: value}; missing titles are na."""

    def __init__(self, rows, alerts=()):
        self.path, self.meta, self.alerts = "fake", {}, list(alerts)
        self.n = len(rows)
        self.times = list(range(self.n))
        titles = set(E.H_TITLES)
        for r in rows:
            titles |= set(r)
        self.c = {t: [r.get(t) for r in rows] for t in titles}
        self.plots = self.c


def put(row, pre, key, **kw):
    if key is not None:
        row[pre + " kind"], row[pre + " keyTk"], row[pre + " formT"] = key
    for k, v in kw.items():
        row[pre + " " + k] = v


def slots(row, sd, *objs, n=None):
    """the probe's eligible-set export of side sd ("U" / "D"): (key, d) per slot, and the set's size"""
    for k, (key, d) in enumerate(objs):
        put(row, f"h s{sd}{k}", key, dAtr=d)
    row["h n" + sd] = len(objs) if n is None else n


def P(d, H=60):
    return E.prior(d, E.CELL_NONE, 0.0, H)


def base(i, hi, lo, H=60):
    return {"h engine": 1, "h bix": i, "h high": hi, "h low": lo, "h mintick": 0.25, "h nEng": i + 1,
            "h cell": 0, "h lvr": 0.0, "h H": H, "h hCh": 0, "h dolWhy": 0, "h riv side": 0, "h c9raw": 0,
            "h c9fire": 0, "h out": 0, "h hitN": 0}


def scenario():
    """bar 0: start on A (buy side, d 1.0) over B (sell side, d 2.0); bars 1-2: B leads A by >= 0.20 (d 0.5 vs 3.0),
    hCh 1 then 2 → B replaces A (dolWhy 5); bar 3: B (P 90) traded through by one tick → reached, flagged; D (the
    side's next unflagged candidate) starts; bar 4: D held, A's lead below 0.20."""
    rows = []
    r = base(0, 99.0, 98.0)
    put(r, "h Tu", A, dAtr=1.0, pPrior=P(1.0))
    put(r, "h Td", B, dAtr=2.0, pPrior=P(2.0))
    put(r, "h cP", A, dAtr=1.0, pPrior=P(1.0))
    put(r, "h cM", B, dAtr=2.0, pPrior=P(2.0))
    put(r, "h Cu", A, dAtr=1.0)
    put(r, "h Cd", B, dAtr=2.0)
    put(r, "h T", A, dAtr=1.0, pPrior=P(1.0), price=100.0)
    r.update({"h side": 1, "h dolP1": 100.0, "h dolWhy": 1, "h hStartB": 0, "h chgN": 1})
    rows.append(r)
    for i, hch in ((1, 1), (2, 2)):
        r = base(i, 99.0, 98.5)
        put(r, "h Tu", A, dAtr=3.0, pPrior=P(3.0))
        put(r, "h Td", B, dAtr=0.5, pPrior=P(0.5))
        put(r, "h cP", A, dAtr=3.0, pPrior=P(3.0))
        put(r, "h cM", B, dAtr=0.5, pPrior=P(0.5))
        put(r, "h Cu", A, dAtr=3.0)
        put(r, "h Cd", B, dAtr=0.5)
        r.update({"h Pv live": 1, "h Pv dAtr": 3.0, "h riv side": -1, "h riv pPrior": P(0.5)})
        put(r, "h riv", B)
        if hch == 1:
            put(r, "h T", A, dAtr=3.0, pPrior=P(3.0), price=100.0)
            r.update({"h side": 1, "h dolP1": 100.0, "h hCh": 1, "h dolWhy": 1, "h hStartB": 0, "h chgN": 1})
        else:
            put(r, "h T", B, dAtr=0.5, pPrior=P(0.5), price=90.0)
            r.update({"h side": -1, "h dolP1": 90.0, "h hCh": 0, "h dolWhy": 5, "h hStartB": 2, "h chgN": 3,
                      "h out": 1})
        rows.append(r)
    r = base(3, 92.0, 89.75)              # one tick through B's 90.00
    put(r, "h Tu", A, dAtr=3.0, pPrior=P(3.0))
    put(r, "h Td", B, dAtr=0.4, pPrior=P(0.4))
    put(r, "h cP", A, dAtr=3.0, pPrior=P(3.0))
    put(r, "h cM", D, dAtr=1.5, pPrior=P(1.5))
    put(r, "h Cu", A, dAtr=3.0)
    put(r, "h Cd", B, dAtr=0.4)
    put(r, "h T", D, dAtr=1.5, pPrior=P(1.5), price=85.0)
    put(r, "h hit", B)
    slots(r, "D", (B, 0.4), (D, 1.5))
    r.update({"h Pv live": 1, "h Pv dAtr": 0.4, "h side": -1, "h dolP1": 85.0, "h dolWhy": 2, "h hStartB": 3,
              "h chgN": 4, "h c9raw": 1, "h c9fire": 1, "h out": 1, "h hitN": 1})
    rows.append(r)
    r = base(4, 92.0, 90.0)               # 85.00 not traded; A leads D by less than 0.20
    put(r, "h Tu", A, dAtr=1.4, pPrior=P(1.4))
    put(r, "h Td", B, dAtr=0.6, pPrior=P(0.6))
    put(r, "h cP", A, dAtr=1.4, pPrior=P(1.4))
    put(r, "h cM", D, dAtr=1.5, pPrior=P(1.5))
    put(r, "h Cu", A, dAtr=1.4)
    put(r, "h Cd", B, dAtr=0.6)
    put(r, "h T", D, dAtr=1.5, pPrior=P(1.5), price=85.0)
    put(r, "h riv", A)
    slots(r, "D", (D, 1.5), (B, 0.6))
    r.update({"h Pv live": 1, "h Pv dAtr": 1.5, "h side": -1, "h dolP1": 85.0, "h dolWhy": 2, "h hStartB": 3,
              "h chgN": 4, "h riv side": 1, "h riv pPrior": P(1.4), "h out": 1, "h hitN": 1})
    rows.append(r)
    return rows


ALERTS = [{"type": "alertcondition", "title": E.C9_TITLE, "bar_index": 3}]


class TestPrior(unittest.TestCase):
    def test_p0_matches_the_exact_normal(self):
        for d in (0.25, 0.5, 1.0, 3.0, 6.0):
            for h in (20, 60, 120):
                exact = math.erfc(d / (0.625 * math.sqrt(h)) / math.sqrt(2.0))
                self.assertAlmostEqual(E.p0(d, h), exact, delta=2e-7)

    def test_none_cell_clamps_d(self):
        self.assertEqual(E.prior(0.1, 0, 0.0, 60), E.p0(0.25, 60))
        self.assertEqual(E.prior(9.0, 0, 0.0, 60), E.p0(6.0, 60))
        self.assertIsNone(E.prior(None, 0, 0.0, 60))

    def test_research_cell(self):
        d, lvr = 1.7, -0.2
        x = math.log(d)
        eta = 1.548 - 1.053 * x - 0.174 * x * x - 0.573 * lvr
        self.assertAlmostEqual(E.prior(d, 1, lvr, 60), 1 / (1 + math.exp(-eta)), places=15)

    def test_validated_cell_fails_closed(self):
        with self.assertRaises(E.ValidatedCell):
            E.prior(1.0, 2, 0.0, 60)

    def test_pinets_comparisons(self):
        self.assertFalse(E.gt(1.0 + 5e-11, 1.0))
        self.assertTrue(E.ge(1.0 - 5e-11, 1.0))
        self.assertTrue(E.gt(1.0 + 2e-10, 1.0))
        self.assertFalse(E.gt(None, 1.0))
        self.assertFalse(E.lt(1.0, None))
        self.assertEqual(E.round_to_mintick(100.13, 0.25), 100.25)
        self.assertEqual(E.round_to_mintick(-100.13, 0.25), -100.25)


class TestReplay(unittest.TestCase):
    def run_(self, rows, n_hold=2, alerts=ALERTS):
        return E.replay(FakeRun(rows, alerts), n_hold)

    def test_correct_run_passes(self):
        r = self.run_(scenario())
        self.assertEqual(r["verdict"], "PASS", r["rows"])
        self.assertEqual((r["changes"], r["reached"], r["why"]), (3, 1, {1: 1, 2: 1, 5: 1}))
        self.assertEqual(r["flagged_T_bars"], 2)

    def tamper(self, bar, **kw):
        rows = scenario()
        rows[bar].update(kw)
        return self.run_(rows)

    def test_compared_fields_are_not_inputs(self):
        for bar, kw, field in ((1, {"h hCh": 0}, "hCh"), (2, {"h dolWhy": 3}, "dolWhy"),
                               (2, {"h hStartB": 1}, "hStartB"), (1, {"h riv keyTk": 901}, "riv"),
                               (1, {"h riv side": 1}, "rivSide"), (3, {"h hit keyTk": None}, "hit"),
                               (3, {"h c9raw": 0}, "c9"), (4, {"h riv pPrior": 0.5}, "rivP")):
            r = self.tamper(bar, **kw)
            self.assertEqual(r["verdict"], "FAIL", (bar, kw))
            self.assertIn(field, r["disagreements"], (bar, kw, r["disagreements"]))

    def test_shown_key_and_side(self):
        rows = scenario()
        put(rows[2], "h T", A)
        rows[2]["h side"] = 1
        r = self.run_(rows)
        self.assertEqual(r["first_bad"], 2)
        self.assertIn("key", r["disagreements"])

    def test_n_hold_is_the_rule_not_the_run(self):
        self.assertEqual(self.run_(scenario(), n_hold=3)["verdict"], "FAIL")     # PC-HOLD2's defect, seen the other way
        self.assertEqual(self.run_(scenario(), n_hold=1)["verdict"], "FAIL")
        self.assertEqual(self.run_(scenario(), n_hold=math.inf)["verdict"], "FAIL")   # LOCK (R-169): no rival replaces
        self.assertIn("dolWhy 5 before N_HOLD lead bars", E.causes(FakeRun(scenario(), ALERTS), math.inf)["fails"])
        self.assertEqual((E._nhold("LOCK"), E._nhold("1")), (math.inf, 1))

    def test_lead_below_delta_does_not_count(self):
        rows = scenario()
        for i in (1, 2):                   # B's lead 0.15 (< 0.20): no count, no replacement → the run's 1, 2, 5 fail
            for pre in ("h Td", "h cM", "h Cd"):
                rows[i][pre + " dAtr"] = 2.2
        dA, dB = 3.0, 2.2
        self.assertLess(P(dB) - P(dA), 0.20)
        self.assertEqual(self.run_(rows)["verdict"], "FAIL")

    def test_equality_is_not_a_reach(self):
        rows = scenario()
        rows[3]["h low"] = 90.0
        r = self.run_(rows)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertEqual(r["reached"], 0)

    def test_skipped_bars_window(self):
        rows = scenario()
        gap = base(2, 92.0, 89.5)          # a non-engine bar between 2 and 3 trades through B
        gap["h engine"] = 0
        rows.insert(3, gap)
        for j, r in enumerate(rows):
            r["h bix"] = j
        rows[4]["h low"] = 91.0            # the engine bar itself does not
        r = self.run_(rows)
        self.assertEqual(r["reached"], 1)

    def test_flagged_object_is_never_a_candidate_again(self):
        rows = scenario()
        put(rows[4], "h cM", B, dAtr=0.6, pPrior=P(0.6))     # PC-HOLD7's defect: B offered again after its reach
        r = self.run_(rows)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertIn("cand", r["disagreements"])

    def test_flagged_t_candidate_bound_is_f30b_c(self):
        rows = scenario()
        put(rows[3], "h Cd", D, dAtr=1.5)                       # C unflagged: c must equal it
        self.assertEqual(self.run_(rows)["verdict"], "PASS")
        put(rows[3], "h Cd", (3, 800, 555), dAtr=1.0)           # C unflagged but c ≠ C
        self.assertIn("cand", self.run_(rows)["disagreements"])
        rows = scenario()
        put(rows[3], "h Cd", B, dAtr=1.6)                       # C flagged, c more likely than C
        self.assertIn("cand", self.run_(rows)["disagreements"])

    def test_flagged_t_candidate_recomputed_from_slots(self):
        # S17b review: where C is flagged, R-150's bound accepts any unflagged in-band object no more likely than C;
        # the slots make the replay pick the best unflagged object itself, with its own flag set
        E2 = (1, 870, 666)
        rows = scenario()
        slots(rows[3], "D", (B, 0.4), (E2, 1.0), (D, 1.5))           # E2 is nearer than D and unflagged
        r = self.run_(rows)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertIn("cand", r["disagreements"])
        rows = scenario()
        for k in ("keyTk", "kind", "formT", "dAtr"):
            rows[3].pop("h sD0 " + k)
            rows[3].pop("h sD1 " + k)
        rows[3]["h nD"] = None                                        # no export: fail closed
        self.assertIn("cand", self.run_(rows)["disagreements"])
        rows = scenario()
        slots(rows[3], "D", (B, 0.4), (D, 1.5), n=3)                  # the pick is the last slot of an overflowing set
        self.assertIn("cand", self.run_(rows)["disagreements"])
        rows = scenario()
        slots(rows[3], "D", (B, 0.4), (D, 1.5), (E2, 2.5), n=4)       # overflow, but the pick is nearer than slot 3
        self.assertEqual(self.run_(rows)["verdict"], "PASS")

    def test_removal_and_band(self):
        for kw, why in (({"h Pv live": 0}, 3), ({"h Pv dAtr": 6.7}, 4), ({"h Pv dAtr": None}, 4)):
            rows = scenario()
            rows[1].update(kw)
            # the run that agrees: the change on bar 1 has cause `why`, then F-31 starts B (d 0.5)
            put(rows[1], "h T", B, dAtr=0.5, pPrior=P(0.5), price=90.0)
            rows[1].update({"h side": -1, "h dolP1": 90.0, "h hCh": 0, "h dolWhy": why, "h hStartB": 1,
                            "h riv side": 0, "h riv keyTk": None, "h riv kind": None, "h riv formT": None,
                            "h riv pPrior": None})
            r = E.replay(FakeRun(rows[:2], ALERTS), 2)
            self.assertEqual(r["verdict"], "PASS", (kw, r["rows"]))
            self.assertEqual(r["why"].get(why), 1)

    def test_pprior_export_is_checked(self):
        r = self.tamper(1, **{"h cM pPrior": P(0.5) + 1e-6})
        self.assertIn("pPrior", r["disagreements"])


class TestCauses(unittest.TestCase):
    def test_scenario_passes(self):
        r = E.causes(FakeRun(scenario(), ALERTS), 2)
        self.assertEqual(r["verdict"], "PASS", r["fails"])
        self.assertEqual((r["class9"], r["class9_fired"], r["outcome_reached"]), (1, 1, 1))

    def test_failures(self):
        rows = scenario()
        rows[2]["h dolWhy"] = 0
        self.assertIn("change without dolWhy 1-5", E.causes(FakeRun(rows, ALERTS))["fails"])
        rows = scenario()
        rows[3]["h c9raw"] = 0
        self.assertIn("class 9 != the outcome line 'reached'", E.causes(FakeRun(rows, ALERTS))["fails"])
        self.assertIn("c9fire != the alertcondition", E.causes(FakeRun(scenario(), []))["fails"])
        rows = scenario()
        rows[1]["h riv pPrior"] = P(3.0) + 0.1                  # a replacement after one lead bar only
        self.assertIn("dolWhy 5 before N_HOLD lead bars", E.causes(FakeRun(rows, ALERTS))["fails"])


class TestScore(unittest.TestCase):
    def test_hand_counted(self):
        hi = [10.0] * 30
        lo = [9.0] * 30
        hi[5] = 12.0                                             # trades through 11 (buy side) on bar 5
        eps = [dict(key=(1, 2, 3, 4), side=1, start=0, p_start=11.0, why=5),
               dict(key=(1, 2, 3, 4), side=1, start=3, p_start=11.0, why=2),
               dict(key=(-1, 3, 5, 6), side=-1, start=8, p_start=8.0, why=None)]
        bars = {0: (1, 11.0, 0.5, 0.75), 3: (1, 11.0, 0.6, 0.6), 8: (-1, 8.0, 0.4, 0.5), 25: (-1, 8.0, 0.4, 0.4)}
        s = E.score(eps, bars, hi, lo, H=10, nb=20)
        self.assertAlmostEqual(s["chg100"], 15.0)
        self.assertAlmostEqual(s["reached"], 0.5)
        self.assertAlmostEqual(s["abandoned"], 0.5)              # the first ended replaced, traded within H
        self.assertAlmostEqual(s["ping"], 1 / 3)                 # the second start repeats the first key within 10
        self.assertAlmostEqual(s["perbar"], 2 / 3)               # bars 0, 3 reach 11 by bar 5; bar 8 never; 25 skipped
        self.assertAlmostEqual(s["weak"], 1 / 3)
        self.assertAlmostEqual(s["best"], 1 / 3)
        self.assertAlmostEqual(s["short"], (0.25 + 0 + 0.1) / 3)

    def test_zone_short_counts_a_traded_but_held_zone(self):
        rows = scenario()
        for r in rows:
            put(r, "h T", Z, price=100.0)
            r.update({"h side": 1, "h dolP1": 100.0})
        rows[2]["h high"] = 100.25
        save = E.W0
        E.W0 = 0
        try:
            self.assertEqual(E.zone_short_h(FakeRun(rows)), (1, 1))
            rows[2]["h high"] = 100.0
            self.assertEqual(E.zone_short_h(FakeRun(rows)), (1, 0))
        finally:
            E.W0 = save

    def test_gate_table(self):
        row = dict(chg100=14.0, perbar=0.70, weak=0.09, abandoned=0.17, ping=0.03, zone_short_share=0.0,
                   reached=0.6, best=0.62, short=0.05)
        ok, lines = E.gate_table([row] * 4)
        self.assertTrue(ok)
        bad = dict(row, ping=0.09)
        ok, lines = E.gate_table([row, row, row, bad])
        self.assertTrue(ok)                                      # the mean 0.045 passes
        ok, _ = E.gate_table([dict(row, zone_short_share=0.01)] * 4)
        self.assertFalse(ok)


class TestFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.ma = E.fixture_1218("a")
        cls.b, cls.mb = E.fixture_1218("b")
        cls.c, cls.mc = E.fixture_1218("c")

    def test_deterministic_and_on_the_tick(self):
        a2, _ = E.fixture_1218("a")
        self.assertEqual(self.a, a2)
        for r in self.a + self.c:
            for x in r[1:5]:
                self.assertEqual(round(x / 0.25) * 0.25, x)
            self.assertTrue(r[3] <= min(r[1], r[4]) and r[2] >= max(r[1], r[4]))
        self.assertEqual([r[0] for r in self.a[:2]], [E.T0, E.T0 + E.M5])

    def test_warm_up_drift(self):
        m = self.ma
        self.assertEqual(m["warm"], 9000)
        w = self.a[:9000]
        self.assertLess(w[-1][4] - w[3999][4], -0.04 * m["aw"] * 5000 * 0.5)   # the drift dominates the walk

    def test_x_is_a_p5_swing_high(self):
        a, m = self.a, self.ma
        i = m["X_bar"]
        self.assertEqual(a[i][2], m["X"])
        self.assertTrue(all(a[j][2] < a[i][2] for j in range(i - 5, i + 6) if j != i))
        self.assertTrue(all(r[2] < m["X"] for r in a[i + 1:m["S1_top_bar"] + 1]))
        self.assertEqual(self.b[self.mb["S1_top_bar"]][2], m["X"] + 0.25)        # 1218b: one tick through X

    def test_s1_swing_lows_s2_nr7_s3_fvg(self):
        a, m = self.a, self.ma
        A, C0 = m["A"], m["C0"]
        lows = [j for j in range(m["S1"], m["S1_top_bar"] + 1)
                if all(a[j][3] < a[k][3] for k in range(j - 5, j + 6) if k != j)]
        self.assertEqual(len(lows), 2)
        self.assertAlmostEqual((a[lows[0]][3] - C0) / A, 0.5, delta=0.01)
        self.assertAlmostEqual((a[lows[1]][3] - C0) / A, 1.0, delta=0.01)
        rng = [a[j][2] - a[j][3] for j in range(m["S3"] - 7, m["S3"])]
        self.assertEqual(min(rng), rng[-1])                                       # NR7 on S2's last bar
        s3 = a[m["S3"]:m["S4"]]
        self.assertTrue(any(r[1] - r[4] >= 1.2 * A for r in s3))
        lo1, hi3 = s3[1][3], s3[3][2]
        self.assertEqual((hi3, lo1), m["FVG"])
        self.assertGreaterEqual(lo1 - hi3, 0.15 * A)
        self.assertAlmostEqual((min(r[3] for r in s3) - C0) / A, -0.3, delta=0.01)
        self.assertAlmostEqual((a[m["S4_last"]][2] - C0) / A, 0.9, delta=0.01)

    def test_1218c_entry_and_reversal(self):
        c, m = self.c, self.mc
        e = m["entry_bar"]
        self.assertEqual(c[e][2], m["FVG"][0] + 0.25)
        self.assertLess(c[e][4], m["FVG"][0])
        self.assertTrue(all(r[2] < m["FVG"][0] for r in c[m["S4_last"] + 1:e]))
        lo_, hi_ = m["zone_later"]
        self.assertGreater(max(r[2] for r in c[lo_:hi_ + 1]), m["FVG"][1])       # the later Z4 / Z3 bars
        self.assertLessEqual(e - m["S4_last"] - 1, 60)


class TestTexts(unittest.TestCase):
    def test_parse(self):
        al = [{"type": "alert", "message": "HTX|7|DOL ▲ x\nline"}, {"type": "alert", "message": "HTP|7|tip"},
              {"type": "alert", "message": "other"}]
        r = FakeRun([base(0, 1, 0)], al)
        self.assertEqual(E.texts(r), {7: ["DOL ▲ x\nline", "tip"]})


class TestFixtureTail(unittest.TestCase):
    def test_tail_for_item_i(self):
        self.a, self.ma = E.fixture_1218("a")
        _, self.mc = E.fixture_1218("c")
        m = self.ma
        self.assertEqual(m["tail"], (m["S4_last"] + 1, m["S4_last"] + 13))
        self.assertEqual(m["n"], len(self.a))
        self.assertNotIn("tail", self.mc)
        self.assertEqual(self.mc["ext"], 30)


def _tip(why_txt, zone=False, ds=None, first=False, extra=""):
    t = "Price 1 [L1]"
    if ds is not None:
        t += f"\nDraw Score {ds}: " + E.R109 + f" {ds} of every 100"
    t += "\nformed Mon 05 May 2025 21:00 NY [L1] · age 3 bars [L2]"
    if first:
        t += "\n" + E.FIRST_S + " (…): trades before that bar are not checked [L1]"
    t += "\n" + E.R107 + "\nOther side: no target within 6 ATR [L2]\nWhy this target: " + why_txt + " [L1]"
    t += "\nShown since Mon 05 May 2025 21:00 NY (0 bars) [L1]. x\n" + E.R94
    if zone:
        t += "\n" + E.ZONE_S
    return t + extra + "\nNot a trade signal."


FT0 = 1746493200000      # 2025-05-06 01:00 UTC = Mon 05 May 2025 21:00 New York (EDT)


def _lrow(i, side=1, kind=0, src=6, d=1.25, ds=40, why=1, chg=None, out=0, dqj=3, c9=0):
    r = base(i, 1, 0)
    r.update({"h side": side, "h T src": src, "h T brk": 0, "h T dAtr": d, "h T pPrior": 0.5, "h dolWhy": why,
              "h chgN": i + 1 if chg is None else chg, "h out": out, "t dsDol": ds, "t dqWj": dqj, "t dqWs": 11,
              "t warm": 1, "t slotMin": 5, "t sweepLive": 0, "t tfWarn": 0, "t hFell": 0, "t firstBarT": 100,
              "h c9raw": c9, "h c9fire": c9})
    r["t T confBar"] = i - 3                    # the tooltip's "age 3 bars"
    put(r, "h T", (kind, 1000 + i, FT0))        # formed Mon 05 May 2025 21:00 NY
    return r


class TestLabels(unittest.TestCase):
    def test_level_name(self):
        self.assertEqual(E.level_name(0, 6, False), "PDH")
        self.assertEqual(E.level_name(9, 12, False), "RANGE L")
        self.assertEqual(E.level_name(8, 0, False), "BSL")
        self.assertEqual(E.level_name(1, 5, False), "NY AM L")
        self.assertEqual(E.level_name(3, 2, False), "HTF BEAR FVG")
        self.assertEqual(E.level_name(4, 0, True), "BULL BRK")
        self.assertEqual(E.level_name(0, 11, False), "Off H")      # f_levelName with orIn "Off"

    def test_fmt1_half_steps(self):
        self.assertEqual(E.fmt1(1.25), {"1.2", "1.3"})
        self.assertEqual(E.fmt1(1.24), {"1.2"})
        self.assertEqual(E.fmt1(0.0), {"0.0"})

    def test_dq_words(self):
        self.assertEqual(E.dq_words(1, 12, False, 40, None), "○ warming 40/513 [L1]")
        self.assertEqual(E.dq_words(1, 12, True, 600, 3), "○ volatility slots 3/5 sessions [L1]")
        self.assertEqual(E.dq_words(1, 12, True, 600, 5), "○ volatility warming [L1]")
        self.assertEqual(E.dq_words(4, 11, True, 600, 5), "◐ volume unavailable [L1]")
        self.assertEqual(E.dq_words(4, 12, True, 50, 5), "○ volume warming 50/99 [L1]")
        self.assertEqual(E.dq_words(3, 11, True, 600, 5), "◐ event risk unknown [L1]")

    def _run(self, rows, labs, tips, c9=()):
        al = []
        for i, (lb, tp) in enumerate(zip(labs, tips)):
            al += [{"type": "alert", "message": f"HTX|{i}|{lb}"}, {"type": "alert", "message": f"HTP|{i}|{tp}"}]
        al += [{"type": "alertcondition", "title": E.C9_TITLE, "bar_index": b} for b in c9]
        return FakeRun(rows, al)

    def _good(self):
        rows = [_lrow(0), _lrow(1, side=-1, kind=3, src=0, d=0.5, ds=None, why=2, out=1, c9=1)]
        l0 = ("DOL ▲ PDH\n1.2 ATR away [L2] · Draw Score 40/100 (nearness vs recent targets, not a chance) [K2·L4]"
              "\n◐ event risk unknown [L1]\nnot a trade signal")
        l1 = ("DOL ▼ BEAR FVG\n0.5 ATR away [L2] · DS — (rank warms up)\nprevious: PDH reached ✓ [L1]"
              "\n◐ event risk unknown [L1]\nnot a trade signal")
        t0 = _tip(E.WHY_TXT[1], ds=40)
        t1 = _tip(E.WHY_TXT[2], zone=True)
        return rows, [l0, l1], [t0, t1]

    def test_rebuild_passes(self):
        rows, labs, tips = self._good()
        r = E.labels(self._run(rows, labs, tips, c9=[1]))
        self.assertEqual(r["verdict"], "PASS", r["fails"])
        self.assertEqual(r["counts"]["c9_gain"], 1)

    def test_each_defect_fails(self):
        rows, labs, tips = self._good()
        cases = [
            (0, 0, labs[0].replace("1.2 ATR", "1.4 ATR")),               # d
            (0, 0, labs[0].replace("40/100", "41/100")),                 # DS
            (0, 0, labs[0].replace("DOL ▲ PDH", "DOL ▼ PDH")),           # side
            (0, 0, labs[0].replace("PDH", "PWH", 1)),                    # name
            (0, 0, labs[0].replace("\nnot a trade signal", "")),         # last line (R-108)
            (0, 0, labs[0].replace("◐ event risk unknown [L1]\n", "")),  # data-quality line
            (0, 0, labs[0] + "\nBUY"),                                   # banned word
            (1, 0, labs[1].replace("reached ✓", "dropped (now too far away)")),
            (0, 1, tips[0].replace(E.R94, "")),
            (0, 1, tips[0].replace(E.R107, "H1b says up")),
            (0, 1, tips[0].replace("\n" + E.R94, "\nH1b says up\n" + E.R94)),               # the retired code beside the sentence
            (0, 1, tips[0].replace("\n" + E.R94, "\nThe nearer liquidity wins\n" + E.R94)),  # another wording beside it
            (0, 1, tips[0].replace("Mon 05 May 2025 21:00 NY [L1]", "Mon 05 May 21:00 NY [L1]")),   # no year
            (0, 1, tips[0].replace("Mon 05 May 2025 21:00 NY [L1]", "Mon 05 May 2024 21:00 NY [L1]")),
            (0, 1, tips[0].replace("Price 1", "Price 1 PoT(60) 64% ±6 [K4·L4]")),            # the retired name of Est(H)
            (1, 1, tips[1].replace("\n" + E.ZONE_S, "")),
            (0, 1, tips[0] + "\n" + E.ZONE_S),
            (0, 1, tips[0].replace(E.WHY_TXT[1], E.WHY_TXT[2])),
            (0, 1, tips[0].replace("formed Mon", "built Mon")),
            (0, 1, tips[0].replace("Price 1", "Price 1 50%")),
        ]
        for bar, which, txt in cases:
            L, T = list(labs), list(tips)
            (L if which == 0 else T)[bar] = txt
            r = E.labels(self._run(copy.deepcopy(rows), L, T, c9=[1]))
            self.assertEqual(r["verdict"], "FAIL", txt[:60])

    def test_percent_only_in_the_estimate(self):
        rows, labs, tips = self._good()
        tips[0] = tips[0].replace("Price 1", "Price 1 Est(60) 64% ±6 [K4·L4]")
        r = E.labels(self._run(rows, labs, tips, c9=[1]))
        self.assertEqual(r["verdict"], "PASS", r["fails"])

    def test_lock_has_no_replacement_text(self):
        rows, labs, tips = self._good()
        self.assertEqual(E.labels(self._run(rows, labs, tips, c9=[1]), math.inf)["verdict"], "PASS")
        rows[0]["h dolWhy"] = 5
        t5 = tips[0].replace(E.WHY_TXT[1], "it was much nearer than the previous target for 2 bars in a row")
        self.assertEqual(E.labels(self._run(rows, labs, [t5, tips[1]], c9=[1]), 2)["verdict"], "PASS")
        self.assertEqual(E.labels(self._run(rows, labs, [t5, tips[1]], c9=[1]), math.inf)["verdict"], "FAIL")

    def test_outcome_line_old_name_and_persistence(self):
        # S17b review: the old name must be a name of the previous target's kind, and the line stays as built
        rows, labs, tips = self._good()
        bad = labs[1].replace("previous: PDH reached", "previous: BULL FVG reached")
        self.assertEqual(E.labels(self._run(rows, [labs[0], bad], tips, c9=[1]))["verdict"], "FAIL")
        ok = labs[1].replace("previous: PDH reached", "previous: PWH reached")   # retyped src, same kind: accepted
        r = E.labels(self._run(rows, [labs[0], ok], tips, c9=[1]))
        self.assertEqual(r["verdict"], "PASS", r["fails"])
        self.assertEqual(r["counts"]["old_name_retyped"], 1)
        r2 = _lrow(2, side=-1, kind=3, src=0, d=0.6, ds=None, why=2, chg=2, out=1)
        put(r2, "h T", (3, 1001, FT0))
        l2 = labs[1].replace("0.5 ATR", "0.6 ATR")
        res = E.labels(self._run(rows + [r2], labs + [l2], tips + [tips[1]], c9=[1]))
        self.assertEqual(res["verdict"], "PASS", res["fails"])
        l2b = l2.replace("previous: PDH", "previous: PWH")
        self.assertEqual(E.labels(self._run(rows + [r2], labs + [l2b], tips + [tips[1]], c9=[1]))["verdict"], "FAIL")

    def test_age_and_formed_time(self):
        # S17b review (brief item 18): age = bar_index − confBar; formed = formT in New York time
        rows, labs, tips = self._good()
        self.assertEqual(E._ny(FT0), "Mon 05 May 2025 21:00")
        rows[0]["t T confBar"] = -4                                     # age would be 4
        self.assertEqual(E.labels(self._run(rows, labs, tips, c9=[1]))["verdict"], "FAIL")
        rows, labs, tips = self._good()
        put(rows[0], "h T", (0, 1000, FT0 + 3_600_000))                 # formed an hour later
        self.assertEqual(E.labels(self._run(rows, labs, tips, c9=[1]))["verdict"], "FAIL")

    def test_class9_must_match_the_gained_line(self):
        rows, labs, tips = self._good()
        self.assertEqual(E.labels(self._run(rows, labs, tips, c9=[])).get("verdict"), "FAIL")
        self.assertEqual(E.labels(self._run(rows, labs, tips, c9=[0, 1])).get("verdict"), "FAIL")
        rows2 = copy.deepcopy(rows)
        rows2[1]["h c9fire"] = 0                                         # a held class 9 (X-ALERT): no alert expected
        self.assertEqual(E.labels(self._run(rows2, labs, tips, c9=[]))["verdict"], "PASS")

    def test_first_bar_sentence_follows_formT(self):
        rows, labs, tips = self._good()
        rows[0]["t firstBarT"] = FT0 + 1                                 # formT < first bar
        self.assertEqual(E.labels(self._run(rows, labs, tips, c9=[1]))["verdict"], "FAIL")
        tips[0] = _tip(E.WHY_TXT[1], ds=40, first=True)
        self.assertEqual(E.labels(self._run(rows, labs, tips, c9=[1]))["verdict"], "PASS")

    def test_reach_line3(self):
        rows, labs, tips = self._good()
        rows[0]["Reach ▲ H [K4·L4, na until calibrated]"] = 0.643
        put(rows[0], "h Tu", rows[0] and (0, 1000, FT0))                # the side's F-30b pick is T itself
        L = list(labs)
        L[0] = L[0].replace("\n◐", "\nEst(60) 64% ±6 [K4·L4]\n◐")
        self.assertEqual(E.labels(self._run(rows, L, tips, c9=[1]))["verdict"], "PASS")
        L[0] = L[0].replace("64%", "65%")
        self.assertEqual(E.labels(self._run(rows, L, tips, c9=[1]))["verdict"], "FAIL")
        rows[0]["Reach ▲ H [K4·L4, na until calibrated]"] = None          # line 3 only while Reach is not na
        L[0] = L[0].replace("65%", "64%")
        self.assertEqual(E.labels(self._run(rows, L, tips, c9=[1]))["verdict"], "FAIL")


class TestFvgHolds(unittest.TestCase):
    """the S3 FVG is the kind-3 zone holding the marked gap (near edge = gap low, top covers the gap high): the void
    merge (R-12) joins the fixture's consecutive bearish gaps into one wider zone"""

    def _c(self, k, bt, tp):
        return {"h T kind": [k], "h T bottom": [bt], "h T top": [tp]}

    def test_exact_and_merged(self):
        self.assertTrue(E._fvg_holds(self._c(3, 100.0, 110.0), "h T", 0, 100.0, 110.0, 0.25))
        self.assertTrue(E._fvg_holds(self._c(3, 100.0, 130.0), "h T", 0, 100.0, 110.0, 0.25))

    def test_rejects(self):
        self.assertFalse(E._fvg_holds(self._c(3, 100.25, 130.0), "h T", 0, 100.0, 110.0, 0.25))   # other near edge
        self.assertFalse(E._fvg_holds(self._c(3, 100.0, 109.5), "h T", 0, 100.0, 110.0, 0.25))    # does not cover
        self.assertFalse(E._fvg_holds(self._c(2, 100.0, 110.0), "h T", 0, 100.0, 110.0, 0.25))    # bullish kind
        self.assertFalse(E._fvg_holds(self._c(3, None, None), "h T", 0, 100.0, 110.0, 0.25))


if __name__ == "__main__":
    unittest.main(verbosity=1)
