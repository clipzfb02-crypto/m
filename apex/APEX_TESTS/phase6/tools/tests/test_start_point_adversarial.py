"""Independent adversarial tests of start_point_check.attribute_targets() (ARCH §20.2 R-67, R-68, R-93; VALIDATION_PLAN
DEV-50 as corrected by DEV-52). Written by the independent verifier of SUT-R round 2 (followups.md §4 item 2), not
by the checker's writer, with its own fixture and its own Wilder RMA.

SYNTHETIC record pairs over synthetic bar series only: no market data, no SUT run, no pre-registered statistic.

Each case states the verdict the ARCH / VALIDATION_PLAN text gives and checks the tool against it. The cases target
what the writer's tests (test_start_point_check.py) do not cover:
    U   - the cause follows *the* decided object, not a later object with the same (kind, keyTk) (R-67 "the object
          then counts as a cause ... for as long as the run that kept it still holds it");
        - the decider's record u and the keeper's exported atrE each off by 2e-9 relative (R-67 unit check, 1e-9);
        - a decision list whose count m exceeds the slots, or with an unreadable record, without the overflow flag
          (R-93 "m > M ... no decision on t counts as recorded"; R-67 fail-closed);
        - S after U; the marker clause through a U target bar.
    P   - unreadable values (na price, na member of the other run's near set, na src / formT in the later run) never
          attribute (R-67 fail-closed; the tool's own SP-18 promise);
        - a near set whose count n differs from its slots is unrecorded (R-93 overflow rule);
        - one side's near set overflowed, the other side's recorded (fail-closed per read);
        - an input held on j - 1 and traded through on j (liveness runs to j);
        - a side -1 zone delivered at CE (low <= CE) by the holding run.
    cap - exactly 2% with a mix of P and S passes, one more bar fails, and the other side's plot does not count.
    Swept - j = 0 (no price bar j - 1) stays unattributed; the lag holds at the price episode's last bar + 1 only.
    R-68 - a seed-law break on n* - 1 read through a bad export on n* - 2.

Fixture: the earlier run starts at bar 0 (n bars), the later run at bar d (n - d bars); bars are indexed i in the
earlier run, j = i - d in the later run. Close 100 on every bar, high / low 100 +/- 0.5 from bar d (TR = 1), and
100 +/- pre/2 before d. Targets 105 (up) / 95 (down) in both runs unless a case changes them. Hourly bar times.

Run: $PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_adversarial.py -v
"""
from __future__ import annotations

import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import start_point_check as S  # noqa: E402

NAN = float("nan")
T_BASE, STEP = 1_765_000_800_000, 3_600_000
# R-50 numbers (sutr_types), written out here
BSL, SSL, FVG_UP, FVG_DN = 0, 1, 2, 3
SRC_SWING, SRC_HTF, SRC_PD, SRC_SWING_INT = 0, 2, 6, 14
ACTIVE = 4
EJECT, REG = 3, 1


def T(i):
    return T_BASE + STEP * i


def wilder(tr, length):
    """Pine ta.rma(tr, length) with its SMA seed, as a list over the same bars (NaN before the seed)."""
    out, prev = [NAN] * len(tr), None
    for k, x in enumerate(tr):
        if k == length - 1:
            prev = math.fsum(tr[:length]) / length
        elif k >= length:
            prev = (prev * (length - 1) + x) / length
        else:
            continue
        out[k] = prev
    return out


def run_units(high, low, close):
    """ATR14, ATR200, atrE of a run over its own bars (first TR = high - low; atrE = A while ATR200 is na, R-53)."""
    tr = [high[0] - low[0]] + [max(high[k] - low[k], abs(high[k] - close[k - 1]), abs(low[k] - close[k - 1]))
                               for k in range(1, len(high))]
    a14, a200 = wilder(tr, 14), wilder(tr, 200)
    return {"atr14": a14, "atr200": a200,
            "atrE": [a if math.isnan(b) else max(a, b) for a, b in zip(a14, a200)]}


def lv(key=7, formT="bar2", wS="formT", price=105.0, src=SRC_PD, kind=BSL, state=ACTIVE, *tail):
    """An R-93 selection input (kind, keyTk, formT, wS, state, price, src[, aT, oTop, oBot]); formT defaults to bar
    2's open (before T0), wS to formT (a window level)."""
    formT = T(2) if formT == "bar2" else formT
    return (kind, key, formT, formT if wS == "formT" else wS, state, price, src) + tuple(tail)


class Rig:
    def __init__(self, n=150, d=20, pre=1.0, H=5, mode="FAST", tail=40):
        self.n, self.d, self.H, self.mode, self.tail = n, d, H, mode, tail
        self.o = {"time": [T(i) for i in range(n)], "open": [100.0] * n, "close": [100.0] * n,
                  "high": [100.0 + (pre if i < d else 1.0) / 2 for i in range(n)],
                  "low": [100.0 - (pre if i < d else 1.0) / 2 for i in range(n)]}
        self.R = {"e": self._records(n), "l": self._records(n - d)}
        self.units()

    @staticmethod
    def _records(n):
        r = {"markEvt": [0] * n, "sgState": [0] * n, "stop": [NAN] * n, "crrP": [NAN] * n,
             "tgtUp": [105.0] * n, "tgtDn": [95.0] * n, "dUp": [1.0] * n, "dDn": [1.0] * n,
             "reasonCode": [9] * n, "vState": [1] * n, "coneStatus": [3] * n, "dsUp": [50] * n, "dsDn": [50] * n,
             "k4On": [0] * n, "engine": [1] * n, "r67Dec": [()] * n, "r67DecN": [0] * n, "r67DecOvf": [0] * n,
             "r67ReRan": [0] * n, "r67EjRan": [1] * n}
        for s in ("Up", "Dn"):
            r.update({f"r67T{s}": [None] * n, f"r67C{s}": [None] * n, f"r67K{s}": [None] * n,
                      f"r67Near{s}": [()] * n, f"r67NearN{s}": [0] * n, f"r67NearOvf{s}": [0] * n,
                      f"r67Ch{s}": [0] * n})
        return r

    def units(self):
        for run, lo in (("e", 0), ("l", self.d)):
            self.R[run].update(run_units(self.o["high"][lo:], self.o["low"][lo:], self.o["close"][lo:]))
        return self

    def k(self, run, i):
        return i - (0 if run == "e" else self.d)

    def set(self, run, f, i, v):
        self.R[run][f][self.k(run, i)] = v
        return self

    def get(self, run, f, i):
        return self.R[run][f][self.k(run, i)]

    def sel(self, run, i, x, slot="T", side="Up"):
        return self.set(run, f"r67{slot}{side}", i, x)

    def near(self, run, i, members, side="Up", n=None, ovf=None):
        """A near-set export with its count n (default: the number of members) and overflow flag."""
        self.set(run, f"r67Near{side}", i, None if members is None else tuple(members))
        self.set(run, f"r67NearN{side}", i, (0 if members is None else len(members)) if n is None else n)
        return self.set(run, f"r67NearOvf{side}", i, int(members is None) if ovf is None else ovf)

    def dec(self, run, i, records, m=None, ovf=None):
        """Decision records with their count m (default: the number of records) and overflow flag."""
        self.set(run, "r67Dec", i, None if records is None else tuple(records))
        self.set(run, "r67DecN", i, (0 if records is None else len(records)) if m is None else m)
        return self.set(run, "r67DecOvf", i, int(records is None) if ovf is None else ovf)

    def bar(self, i, high=None, low=None):
        if high is not None:
            self.o["high"][i] = high
        if low is not None:
            self.o["low"][i] = low
        return self.units()

    def payload(self, run):
        lo = 0 if run == "e" else self.d
        return {"records": self.R[run], "ohlc": {k: v[lo:] for k, v in self.o.items()}}

    def check(self, **kw):
        kw.setdefault("offset", self.d)
        kw.setdefault("H", self.H)
        kw.setdefault("mode", self.mode)
        kw.setdefault("tail", self.tail)
        kw.setdefault("details", 500)
        return S.check(self.payload("e"), self.payload("l"), **kw)


def series(r, field, out="targets"):
    return r["outputs"][out]["series"][field]


def verdicts(s):
    """({j: cause} attributed, [j] unattributed) of one series report (needs details)."""
    rows = s["disagreements"]
    return ({x["j"]: x["attributed"] for x in rows if x["attributed"]},
            [x["j"] for x in rows if not x["attributed"]])


# =====================================================================================================================
# U (unit straddle)
# =====================================================================================================================
class TestU(unittest.TestCase):
    """Gap series n = 150, d = 20, pre-start TR 5: the later run's atrE is exactly 1 from its bar 13, the earlier
    run's is 1 + 4·(13/14)^(i - 19) on bar i (no ATR200 in either run, n < 200). The later run ejects OBJ on bar 40
    with q = 20: 20 > 15·1 but not > 15·1.84 (the earlier run keeps it). OBJ's formT is after T0, so it is never P."""

    OBJ = lv(key=7, formT=T(25))

    def rig(self, bars=(40, 41, 42), u=None, rule=EJECT, q=20.0):
        g = Rig(n=150, d=20, pre=5.0)
        for i in bars:
            g.set("e", "tgtUp", i, 105.0).set("l", "tgtUp", i, 106.0)
            g.sel("e", i, self.OBJ).sel("l", i, lv(key=8, formT=T(25), price=106.0))
        g.dec("l", 40, [(BSL, 7, T(25), rule, q, g.get("l", "atrE", 40) if u is None else u)])
        return g

    def att(self, g, field="tgtUp"):
        return verdicts(series(g.check(), field))

    def test_fixture(self):
        g = self.rig()
        self.assertEqual(g.get("l", "atrE", 40), 1.0)
        self.assertAlmostEqual(g.get("e", "atrE", 40), 1.0 + 4.0 * (13 / 14) ** 21, places=12)
        self.assertEqual(self.att(g), ({20: "U", 21: "U", 22: "U"}, []))

    def test_cause_does_not_pass_to_a_later_object_with_the_same_key_ticks(self):
        """R-67: 'the object' is the decided one. After bar 42 neither run shows it; on bars 70-72 the keeper shows a
        NEW level at the same kind and keyTk, formed on bar 65 (after the decision on bar 40). Those disagreements are
        not U (and not P: wS >= T0): unattributed."""
        g = self.rig()
        new = lv(key=7, formT=T(65))
        for i in (70, 71, 72):
            g.set("e", "tgtUp", i, 105.0).set("l", "tgtUp", i, 106.0)
            g.sel("e", i, new).sel("l", i, lv(key=8, formT=T(25), price=106.0))
        att, un = self.att(g)
        self.assertEqual(att, {20: "U", 21: "U", 22: "U"})
        self.assertEqual(un, [50, 51, 52])

    def test_record_unit_off_by_2e9(self):
        """The record's u must be the deciding run's exported atrE within 1e-9 relative: 2e-9 off is no U."""
        g = self.rig(u=1.0 * (1 + 2e-9))
        self.assertEqual(self.att(g), ({}, [20, 21, 22]))
        g = self.rig(u=1.0 * (1 + 0.5e-9))
        self.assertEqual(self.att(g)[0], {20: "U", 21: "U", 22: "U"})

    def test_keeper_export_off_by_2e9(self):
        """Both runs' exported atrE must equal the one recomputed from OHLC (1e-9 relative). The keeper's export
        2e-9 off on the decision bar: no U, and the mismatch is reported."""
        g = self.rig()
        g.set("e", "atrE", 40, g.get("e", "atrE", 40) * (1 + 2e-9))
        r = g.check()
        s = series(r, "tgtUp")
        self.assertEqual(verdicts(s), ({}, [20, 21, 22]))
        self.assertEqual(s["rule"]["unit_mismatches"]["earlier.atrE"], {"n": 1, "first_i": 40})
        self.assertEqual(s["rule"]["u_rejected"]["unit"], 1)

    def test_keeper_decision_count_beyond_its_slots(self):
        """R-93: m > M means no decision on t counts as recorded. The keeper's export says m = 1 but holds no slot
        (and no overflow flag): its decisions on bar 40 are unrecorded, so U fails closed."""
        g = self.rig().dec("e", 40, [], m=1, ovf=0)
        self.assertEqual(self.att(g), ({}, [20, 21, 22]))

    def test_keeper_unreadable_record(self):
        """An unreadable record in the keeper's list (kind na) could be the same decision: fail closed."""
        g = self.rig().dec("e", 40, [(None, 7, T(25), EJECT, 20.0, g_unit_e40())])
        self.assertEqual(self.att(g), ({}, [20, 21, 22]))

    def test_s_after_u(self):
        """S counts 2 bars after a U bar of the same episode, and an S bar opens no window."""
        g = self.rig(bars=(40,))
        for i in (41, 42, 43, 44):
            g.set("e", "tgtUp", i, 105.0).set("l", "tgtUp", i, 106.0)
        self.assertEqual(self.att(g), ({20: "U", 21: "S", 22: "S"}, [23, 24]))

    def test_marker_clause_through_u(self):
        """R-67 markers: the target of the marker's side disagrees on e and is U: the marker is attributed. The
        other side's target never attributes it."""
        g = self.rig()
        g.set("e", "markEvt", 41, 1)
        s = series(g.check(), "markEvt", out="marker")
        self.assertEqual(s["attributed"]["causes"], {"tgtUp:U": 1})
        g = self.rig()
        g.set("e", "markEvt", 41, -1)
        self.assertEqual(series(g.check(), "markEvt", out="marker")["unattributed"]["n"], 1)


def g_unit_e40():
    return Rig(n=150, d=20, pre=5.0).get("e", "atrE", 40)


# =====================================================================================================================
# P (pre-start provenance)
# =====================================================================================================================
class TestP(unittest.TestCase):
    """Flat series n = 150, d = 20 (T0 = T(20)). The earlier run's T▲ on bar 40 is a prior-day level at 105 formed on
    bar 2 (wS < T0) that the later run lacks: P, unless a case removes a condition."""

    def rig(self, x=None, at=40, holder="e", side="Up"):
        g = Rig(n=150, d=20)
        f = "tgtUp" if side == "Up" else "tgtDn"
        g.set("e", f, 40, 105.0 if side == "Up" else 95.0).set("l", f, 40, 106.0 if side == "Up" else 94.0)
        g.sel(holder, at, lv() if x is None else x, side=side)
        return g

    def cause(self, g, field="tgtUp"):
        s = series(g.check(), field)
        att, un = verdicts(s)
        return att.get(20), s

    def test_fixture(self):
        self.assertEqual(self.cause(self.rig())[0], "P")

    def test_na_price_never_attributes(self):
        """An input whose price is na cannot be tested for liveness or presence: never P."""
        c, s = self.cause(self.rig(lv(price=NAN)))
        self.assertIsNone(c)
        c, s = self.cause(self.rig(lv(price=None)))
        self.assertIsNone(c)

    def test_unreadable_member_of_the_other_near_set_fails_closed(self):
        """The other run's near set holds a member with an na price (or na src): it may be this input, so the (i)
        test cannot read the set: fail-closed, like an overflow."""
        for m in ((SRC_PD, BSL, ACTIVE, NAN), (None, BSL, ACTIVE, 105.0), (SRC_PD, BSL, None, 105.0)):
            with self.subTest(m=m):
                c, s = self.cause(self.rig().near("l", 40, [m]))
                self.assertIsNone(c)
        c, s = self.cause(self.rig().near("l", 40, [(SRC_PD, BSL, ACTIVE, 104.0)]))   # readable, another price
        self.assertEqual(c, "P")

    def test_near_count_beyond_its_slots_fails_closed(self):
        """R-93: n > K is an overflow (unrecorded). A near set whose count n is larger than its slots, without the
        overflow flag, is unrecorded too."""
        c, s = self.cause(self.rig().near("l", 40, [], n=1, ovf=0))
        self.assertIsNone(c)

    def test_later_run_input_with_unreadable_provenance(self):
        """In the later run a chart-sourced input with wS < T0 is a defect, never P. With src na, or formT na (wS <
        formT cannot be read), the input may be chart-sourced: never P."""
        for x in (lv(src=None), lv(formT=None, wS=T(2)), lv(kind=None), lv(src=SRC_SWING_INT, formT=T(9), wS=T(4))):
            with self.subTest(x=x):
                self.assertIsNone(self.cause(self.rig(x, holder="l"))[0])
        self.assertEqual(self.cause(self.rig(lv(), holder="l"))[0], "P")              # a readable registry level

    def test_ws_na_float_is_never_p(self):
        """wS na (written as NaN, not None) is 'no window start': never P, and no crash."""
        self.assertIsNone(self.cause(self.rig(lv(wS=NAN)))[0])

    def test_one_side_overflow(self):
        """The later run's ▲ near set overflowed on bar 40, its ▼ near set is recorded: ▲ fails closed, ▼ is P."""
        g = Rig(n=150, d=20)
        g.set("e", "tgtUp", 40, 105.0).set("l", "tgtUp", 40, 106.0)
        g.set("e", "tgtDn", 40, 95.0).set("l", "tgtDn", 40, 94.0)
        g.sel("e", 40, lv()).sel("e", 40, lv(key=9, price=95.0, kind=SSL), side="Dn")
        g.near("l", 40, None, n=41)
        r = g.check()
        up, dn = series(r, "tgtUp"), series(r, "tgtDn")
        self.assertEqual(verdicts(up), ({}, [20]))
        self.assertGreaterEqual(up["rule"]["stats"]["overflow_reads"], 1)
        self.assertEqual(verdicts(dn), ({20: "P"}, []))

    def test_input_on_j_minus_1_traded_through_on_j(self):
        """(ii) runs to j: an input held on j - 1 whose level is traded through (strictly) on j is not live."""
        g = self.rig(at=39).bar(40, high=105.25)
        self.assertIsNone(self.cause(g)[0])
        g = self.rig(at=39).bar(40, high=105.0)                        # a touch is not a trade-through
        self.assertEqual(self.cause(g)[0], "P")
        g = self.rig(at=39).bar(41, high=105.25)                       # after j
        self.assertEqual(self.cause(g)[0], "P")

    def test_p_on_j_minus_2_only(self):
        """P reads the selection inputs on j and j - 1 only: a pre-start input held only on j - 2 gives no P on j.
        When the target also disagrees on j - 1, that bar is P (its own j - 1 holds the input) and j is S."""
        self.assertIsNone(self.cause(self.rig(at=38))[0])
        g = self.rig(at=38)
        g.set("e", "tgtUp", 39, 105.0).set("l", "tgtUp", 39, 106.0)
        att, un = verdicts(series(g.check(), "tgtUp"))
        self.assertEqual((att, un), ({19: "P", 20: "S"}, []))

    def test_side_minus_1_zone_delivered_at_ce(self):
        """A ▼ zone (bullish FVG below price, near edge = top 95, CE 94) is dead once a bar's low reaches CE (DOL
        Z3, delta 0.5); a fill short of CE keeps it live."""
        z = lv(9, T(2), "formT", 95.0, SRC_HTF, FVG_UP, ACTIVE, None, 95.0, 93.0)
        g = self.rig(z, side="Dn").bar(30, low=94.0)
        self.assertIsNone(self.cause(g, "tgtDn")[0])
        g = self.rig(z, side="Dn").bar(30, low=94.25)
        self.assertEqual(self.cause(g, "tgtDn")[0], "P")


# =====================================================================================================================
# Cap, Swept, R-68
# =====================================================================================================================
class TestCap(unittest.TestCase):
    """n = 273, d = 10: 250 compared bars with j >= 13, so 5 attributed non-W bars are exactly 2%."""

    def rig(self, episodes):
        g = Rig(n=273, d=10, tail=50)
        for start, length in episodes:                                 # P on the first bar, S after it
            g.sel("e", start, lv())
            for i in range(start, start + length):
                g.set("e", "tgtUp", i, 105.0).set("l", "tgtUp", i, 106.0)
        return g

    def test_exactly_two_percent_with_p_and_s(self):
        """Episode 40-42: P on 40, P on 41 (the input on j - 1), S on 42; episode 80-81: P, P. 5 / 250 = 2%."""
        s = series(self.rig([(40, 3), (80, 2)]).check(), "tgtUp")
        self.assertEqual(s["attributed"]["causes"], {"P": 4, "S": 1})
        self.assertEqual((s["gates"]["cap"]["non_W"], s["gates"]["cap"]["compared_j13"]), (5, 250))
        self.assertTrue(s["gates"]["cap"]["pass"])
        self.assertTrue(s["pass"])

    def test_one_more_bar_fails(self):
        s = series(self.rig([(40, 3), (80, 2), (120, 1)]).check(), "tgtUp")
        self.assertEqual(s["gates"]["cap"]["non_W"], 6)
        self.assertFalse(s["gates"]["cap"]["pass"])
        self.assertTrue(s["tail_pass"] and s["converge_pass"])
        self.assertFalse(s["pass"])

    def test_the_cap_is_per_plot(self):
        """Ten P bars on ▼ do not count against ▲'s 2%."""
        g = self.rig([(40, 3), (80, 2)])
        for i in range(150, 160):
            g.set("e", "tgtDn", i, 95.0).set("l", "tgtDn", i, 94.0)
            g.sel("e", i, lv(key=9, price=95.0, kind=SSL), side="Dn")
        r = g.check()
        self.assertTrue(series(r, "tgtUp")["gates"]["cap"]["pass"])
        self.assertFalse(series(r, "tgtDn")["gates"]["cap"]["pass"])


class TestSweptEdge(unittest.TestCase):
    def test_lag_at_the_episode_edges(self):
        """'Swept' on j is attributed iff the price plot on j - 1 is. j = 0 has no price bar j - 1 in the later run:
        unattributed although the price is W there. The price episode on bar 40 (P) ends on 40: Swept on 41 is
        lag:P, Swept on 42 (price agrees on 41) is unattributed."""
        g = Rig(n=150, d=20)
        for run in ("e", "l"):
            g.R[run]["swUp"] = [105.0] * len(g.R[run]["tgtUp"])
        g.set("e", "tgtUp", 20, 104.0).set("e", "swUp", 20, 104.0)    # j = 0 on both plots
        g.set("e", "tgtUp", 40, 104.0).sel("e", 40, lv(price=104.0))
        for i in (41, 42):
            g.set("e", "swUp", i, 104.0)
        r = g.check(target_fields=("tgtUp", "swUp"), roles={"swUp": S.TargetRole("swept", 0, "tgtUp")})
        self.assertEqual(verdicts(series(r, "tgtUp")), ({0: "W", 20: "P"}, []))
        self.assertEqual(verdicts(series(r, "swUp")), ({21: "lag:P"}, [0, 22]))


class TestSeedLawEdge(unittest.TestCase):
    """R-68 on dUp = abs(P - C)/ATR14 over a gap series (pre-start TR 5, n = 340, d = 20): the target agrees from j =
    13 and dUp follows each run's own unit, so every disagreement before n* is 'seed'."""

    def rig(self):
        g = Rig(n=340, d=20, pre=5.0, tail=20)
        for run in ("e", "l"):
            rec = g.R[run]
            for k, u in enumerate(rec["atr14"]):
                late_na = run == "l" and k < 13
                rec["tgtUp"][k] = NAN if late_na else 105.0
                rec["dUp"][k] = NAN if (late_na or math.isnan(u)) else 5.0 / u
        return g

    @staticmethod
    def n_star(g):
        for j in range(13, g.n - g.d):
            uf, ul = g.R["e"]["atr14"][j + g.d], g.R["l"]["atr14"][j]
            if abs(ul - uf) <= 1e-9 * abs(uf):
                return j
        return None

    def test_break_on_n_star_minus_1(self):
        """The later run's exported ATR14 on n* - 2 is 5e-9 off (that bar fails the unit check). On n* - 1 the unit
        check passes, but the law reads D on n* - 2: D_(n*-1) - (13/14)·D_(n*-2) is 4.6e-9·U: unattributed. Every
        other bar in [13, n*) is seed."""
        g = self.rig()
        ns = self.n_star(g)
        self.assertTrue(250 < ns < 324)
        k = ns - 2
        g.R["l"]["atr14"][k] *= 1 - 5e-9                               # away from the full run's unit (D more negative)
        r = g.check(target_fields=("tgtUp", "dUp"))
        s = series(r, "dUp")
        self.assertEqual(s["rule"]["n_star"], ns)
        rows = {x["j"]: x for x in s["disagreements"]}
        self.assertEqual(rows[ns - 2]["detail"]["why"], "later unit != recomputed")
        self.assertEqual(rows[ns - 1]["detail"]["why"], "seed law")
        att, un = verdicts(s)
        self.assertEqual(un, [ns - 2, ns - 1])
        self.assertEqual({v for j, v in att.items() if j >= 13}, {"seed"})
        self.assertEqual(max(att), ns - 3)


if __name__ == "__main__":
    unittest.main()
