"""Unit tests of start_point_check.py (P6-S1 / VP-R3 start-point checker: ARCH §20.2 R-65, R-67, R-68; VALIDATION_PLAN
DEV-49, DEV-50, DEV-52).

SYNTHETIC record fixtures only: every case is a hand-built pair of per-bar records over a hand-built bar series (no
market data, no SUT run), so no pre-registered statistic is computed (VALIDATION_PLAN is frozen; P6-S1 is read only
in Phase 6).

Fixture convention: the earlier run starts at bar 0 and holds n bars; the later run starts at bar d and holds n - d
bars, identical to the earlier run until a test changes a value. Bars are given in the earlier run's index i (the
later run's bar is j = i - d). Defaults: n = 200, d = 10, H = 5 (2·H = 10, window [t - 6, t]), FAST, tail = 50
(tail window [150, 200)), plot 17 = N9 (a code that never attributes), Hys-B NORMAL, cone NORMAL; a flat bar series
(close 95, high 95.5, low 94.5: TR = 1, so ATR14 = 1 from each run's bar 13); hourly bar times from T_BASE; no
selection inputs, empty recorded near sets, no decision records, re-entry not run, ejection run, every bar an engine
bar. The units (ATR14, ATR200, atrE) are computed by this file's own RMA (`units`), independently of the tool's.

Run: $PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_check.py -v
"""
from __future__ import annotations

import contextlib
import csv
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
KD_BSL, KD_SSL, KD_FVG_UP, KD_FVG_DN, KD_RNG_H = 0, 1, 2, 3, 8     # R-50 kinds
SRC_SWING, SRC_HTF, SRC_PD, SRC_PW, SRC_RANGE, SRC_IMB = 0, 2, 6, 7, 12, 13
ACTIVE, TOUCHED = 4, 6                                              # LiqState
T_BASE, STEP = 1_700_000_000_000, 3_600_000


def T(i):
    """Open time of bar i (earlier-run index)."""
    return T_BASE + STEP * i


def flat_ohlc(n):
    return {"time": [T(i) for i in range(n)], "open": [95.0] * n, "high": [95.5] * n, "low": [94.5] * n,
            "close": [95.0] * n}


def gap_ohlc(n, d=20, pre_range=5.0):
    """True range pre_range before bar d, 1 from bar d on (close 95): the later run's ATR14 is 1 from its bar 13,
    the full run's decays from pre_range to 1 by 13/14 per bar."""
    o = flat_ohlc(n)
    for i in range(d):
        o["high"][i] = 95.0 + pre_range / 2
        o["low"][i] = 95.0 - pre_range / 2
    return o


def units(o, start=0):
    """ATR14, ATR200, atrE of a run whose first bar is `start` (Pine: first TR = high - low, RMA seeded with the SMA
    of the first n TRs; atrE = A while ATR200 is na, else max). Lists over the run's own bars [start, len)."""
    h, lo, c = o["high"][start:], o["low"][start:], o["close"][start:]
    n = len(h)
    tr = [h[0] - lo[0]] + [max(h[k] - lo[k], abs(h[k] - c[k - 1]), abs(lo[k] - c[k - 1])) for k in range(1, n)]

    def rma(length):
        out, prev = [NAN] * n, None
        for k in range(n):
            if k == length - 1:
                prev = sum(tr[:length]) / length
                out[k] = prev
            elif k >= length:
                prev = (tr[k] + (length - 1) * prev) / length
                out[k] = prev
        return out

    a14, a200 = rma(14), rma(200)
    ae = [a if math.isnan(b) else max(a, b) for a, b in zip(a14, a200)]
    return {"atr14": a14, "atr200": a200, "atrE": ae}


def base_records(n, o=None):
    rec = {"markEvt": [0] * n, "sgState": [0] * n, "stop": [NAN] * n, "crrP": [NAN] * n,
           "tgtUp": [100.0] * n, "tgtDn": [90.0] * n, "dUp": [1.5] * n, "dDn": [2.5] * n,
           "reasonCode": [9] * n, "vState": [NORMAL_V] * n, "coneStatus": [CONE_NORMAL] * n,
           "dsUp": [40] * n, "dsDn": [60] * n, "k4On": [0] * n, "engine": [1] * n,
           "r67Dec": [()] * n, "r67DecN": [0] * n, "r67DecOvf": [0] * n, "r67ReRan": [0] * n, "r67EjRan": [1] * n}
    for side in ("Up", "Dn"):
        for f in ("T", "C", "K"):
            rec[f"r67{f}{side}"] = [None] * n
        rec[f"r67Near{side}"] = [()] * n
        rec[f"r67NearN{side}"] = [0] * n
        rec[f"r67NearOvf{side}"] = [0] * n
        rec[f"r67Ch{side}"] = [0] * n
    if o is not None:
        rec.update(units(o))
    return rec


def lvl(key=1, formT=None, wS=None, price=100.0, src=SRC_PD, kind=KD_BSL, state=ACTIVE, *opt):
    """An R-93 selection-input tuple (kind, keyTk, formT, wS, state, price, src[, aT, oTop, oBot])."""
    formT = T(2) if formT is None else formT
    return (kind, key, formT, formT if wS is None else wS, state, price, src) + tuple(opt)


class Pair:
    """Two aligned synthetic runs (earlier from bar 0, later from bar d) over one bar series."""

    def __init__(self, n=200, d=10, H=5, mode="FAST", tail=50, ohlc=None):
        self.n, self.d, self.H, self.mode, self.tail = n, d, H, mode, tail
        self.ohlc = ohlc or flat_ohlc(n)
        self.E = base_records(n)
        self.L = base_records(n - d)
        self.refresh_units()

    def refresh_units(self):
        self.E.update(units(self.ohlc, 0))
        self.L.update(units(self.ohlc, self.d))
        return self

    def bar(self, i, high=None, low=None):
        """Change bar i's high / low (both runs see it) and recompute the exported units."""
        if high is not None:
            self.ohlc["high"][i] = high
        if low is not None:
            self.ohlc["low"][i] = low
        return self.refresh_units()

    def e(self, f, i, v):
        self.E[f][i] = v
        return self

    def la(self, f, i, v):                     # i in the earlier run's index
        self.L[f][i - self.d] = v
        return self

    def set(self, run, f, i, v):
        return self.e(f, i, v) if run == "e" else self.la(f, i, v)

    def sel(self, run, i, x, slot="T", side="Up"):
        return self.set(run, f"r67{slot}{side}", i, x)

    def near(self, run, i, members, side="Up"):
        members = None if members is None else tuple(members)
        if members is not None:                # the export's count field matches its slots (R-93)
            self.set(run, f"r67NearN{side}", i, len(members))
        return self.set(run, f"r67Near{side}", i, members)

    def dec(self, run, i, records):
        records = None if records is None else tuple(records)
        if records is not None:                # the export's count field matches its slots (R-93)
            self.set(run, "r67DecN", i, len(records))
        return self.set(run, "r67Dec", i, records)

    def unit(self, run, i, name="atrE"):
        return (self.E if run == "e" else self.L)[name][i - (0 if run == "e" else self.d)]

    def run(self, which, **extra):
        o = self.ohlc if which == "e" else {k: v[self.d:] for k, v in self.ohlc.items()}
        rec = self.E if which == "e" else self.L
        return {"records": rec, "ohlc": {k: list(v) for k, v in o.items()}, **extra}

    def check(self, **kw):
        kw.setdefault("offset", self.d)
        kw.setdefault("H", self.H)
        kw.setdefault("mode", self.mode)
        kw.setdefault("tail", self.tail)
        return S.check(self.run("e"), self.run("l"), **kw)


def ser(r, out, field=None):
    s = r["outputs"][out]["series"]
    return s[field] if field else next(iter(s.values()))


def causes_by_j(s):
    """{j: cause} of the attributed disagreements and the unattributed j list (needs details)."""
    return ({row["j"]: row["attributed"] for row in s["disagreements"] if row["attributed"]},
            [row["j"] for row in s["disagreements"] if not row["attributed"]])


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

    def test_rel_eq_is_pure_relative(self):
        """R-67 / R-68 unit equality: 1e-9 relative without the max(1, ...) floor; na == na."""
        self.assertTrue(S.rel_eq(NAN, None))
        self.assertFalse(S.rel_eq(1.0, NAN))
        self.assertTrue(S.rel_eq(1e-3, 1e-3 * (1 + 9e-10)))
        self.assertFalse(S.rel_eq(1e-3, 1e-3 * (1 + 2e-9)))          # same() would accept it (floor 1)
        self.assertTrue(S.same(1e-3, 1e-3 * (1 + 2e-9)))

    def test_identical_runs_pass(self):
        """No disagreement anywhere: every output passes; with the P6-S1 length and the DEV-48 K4 window met, PASS."""
        p = Pair(n=600, tail=40)
        r = p.check(w_cal=1)          # need W_cal + H + 513 = 519 after the start (590); K4: 2 + 5 + 513 = 520 (550)
        for out in S.OUTPUTS:
            self.assertTrue(r["outputs"][out]["pass"], out)
        self.assertEqual(r["identity"]["k4On"]["status"], "PASS")
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(r["params"]["two_H"], 10)
        self.assertEqual(r["params"]["T0"], T(10))
        self.assertEqual(ser(r, "marker")["compared"], 590)
        self.assertEqual(r["target_rule"], "R-67/R-68 (DEV-50, DEV-52)")
        self.assertTrue(r["target_rule_final"])


class TestAlignment(unittest.TestCase):
    def test_offset_from_meta_skip(self):
        p = Pair()
        r = S.check(p.run("e", meta={"skip": 0, "H": 5, "mode": "FAST"}),
                    p.run("l", meta={"skip": 10, "H": 5, "mode": "FAST"}), tail=50)
        self.assertEqual(r["params"]["offset"], 10)
        self.assertEqual(r["params"]["H"], 5)

    def test_offset_from_times(self):
        p = Pair()
        t = [T(i) for i in range(p.n)]
        r = S.check(p.run("e", times=t), p.run("l", times=t[p.d:]), H=5, mode="FAST", tail=50)
        self.assertEqual(r["params"]["offset"], 10)
        r = S.check(p.run("e"), p.run("l"), H=5, mode="FAST", tail=50)      # the OHLC times align the runs too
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
        p = Pair()
        del p.L["r67NearUp"]                              # the default target rule reads the R-93 export
        with self.assertRaises(S.InputError):
            p.check()
        self.assertEqual(ser(p.check(target_fields=("tgtDn",)), "targets", "tgtDn")["mismatches"], 0)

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
            S.check(p.run("e"), p.run("l"), offset=10, mode="FAST")
        with self.assertRaises(S.InputError):
            S.check(p.run("e"), p.run("l"), offset=10, H=5)

    def test_pinets_plots_by_title(self):
        """A PineTS export: plots keyed by the README titles (fields without a title by name), na as null."""
        p = Pair().e("tgtUp", 30, 101.0)
        inv = {v: k for k, v in S.TITLE_TO_FIELD.items()}

        def export(rec, skip, o):
            plots = {inv.get(f, f): [None if (isinstance(x, float) and math.isnan(x)) else x for x in v]
                     for f, v in rec.items()}
            return {"meta": {"skip": skip}, "plots": plots, "ohlc": o}

        r = S.check(export(p.E, 0, p.run("e")["ohlc"]), export(p.L, 10, p.run("l")["ohlc"]), H=5, mode="FAST",
                    tail=50)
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
        self.assertIsNone(run.ohlc)

    def test_sutr_dump_candles(self):
        """sutr_dump(candles=...) stores the run's own bars: rows [skip, skip + n) of the data (or exactly n rows)."""
        o = flat_ohlc(12)
        o["close"] = [95.0 + i for i in range(12)]
        bars = [{"time": o["time"][i], "open": 95.0, "high": 95.5, "low": 94.5, "close": o["close"][i]}
                for i in range(12)]
        rec = base_records(5)
        rec["r67TUp"][2] = lvl()                                       # a tuple: written as a JSON list
        out = {"meta": {"H": 7, "mode": "FAST", "firstTime": T(3)}, "records": rec}
        d = S.sutr_dump(out, skip=3, candles=bars)
        self.assertEqual(d["ohlc"]["close"], [98.0, 99.0, 100.0, 101.0, 102.0])
        run = S.load_run(json.loads(json.dumps(d)))
        self.assertEqual((run.first_time, run.times[0], run.ohlc["close"][0]), (T(3), T(3), 98.0))
        self.assertEqual(run.rec["r67TUp"][2], list(lvl()))
        with self.assertRaises(S.InputError):                          # firstTime is not the candles' row 4
            S.sutr_dump(out, skip=4, candles=bars)
        with self.assertRaises(S.InputError):
            S.sutr_dump(out, skip=9, candles=bars)                     # rows 9..13 do not exist

    def test_ohlc_required_and_consistent(self):
        """The default target rule needs OHLC and times (R-67 P(ii) and U, R-68); both runs' bars must agree."""
        p = Pair()
        with self.assertRaises(S.InputError) as cm:
            S.check({"records": p.E}, {"records": p.L}, offset=10, H=5, mode="FAST")
        self.assertIn("OHLC", str(cm.exception))
        r = S.check({"records": p.E}, {"records": p.L}, offset=10, H=5, mode="FAST", target_fields=())
        self.assertEqual(r["outputs"]["targets"]["series"], {})
        r = S.check({"records": p.E}, {"records": p.L}, offset=10, H=5, mode="FAST", ohlc=p.ohlc, ohlc_offset=0)
        self.assertTrue(r["outputs"]["targets"]["pass"])
        lo = p.run("l")
        lo["ohlc"]["high"][50] = 96.0
        with self.assertRaises(S.InputError):
            S.check(p.run("e"), lo, offset=10, H=5, mode="FAST")
        with self.assertRaises(S.InputError):                          # firstTime is not bar d's time
            S.check(p.run("e"), p.run("l", meta={"firstTime": T(11)}), offset=10, H=5, mode="FAST")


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
        r = S.check(p.run("e", meta={"inputs": {"rangeNeeded": "Full"}}),
                    p.run("l", meta={"inputs": {"rangeNeeded": "Full"}}), offset=10, H=5, mode="FAST", tail=50)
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

    def test_target_tail_counts_attributed(self):
        """R-67: the tail gate stays on all disagreements; an attributed W/P/U/S bar in the tail still counts."""
        p = Pair(n=1010, tail=1000)
        for i in range(600, 621):                      # 21 bars, the input on the bar itself: P each
            p.e("tgtUp", i, 101.0).sel("e", i, lvl())
        s = ser(p.check(), "targets", "tgtUp")
        self.assertEqual((s["attributed"]["n"], s["tail_mismatches"]), (21, 21))
        self.assertFalse(s["tail_pass"])


# =====================================================================================================================
# R-67 / R-68 (targets)
# =====================================================================================================================


class TestTargets(unittest.TestCase):
    """The targets output: R-67 for the prices, R-68 for the ATR-unit distances; the hook stays replaceable."""

    def test_strict_2h_on_unattributed(self):
        r = Pair().e("tgtUp", 22, 101.0).check()                     # j = 12: W
        s = ser(r, "targets", "tgtUp")
        self.assertEqual(s["attributed"]["causes"], {"W": 1})
        self.assertTrue(s["pass"])
        r = Pair().e("tgtUp", 23, 101.0).check()                     # j = 13: no cause; btc 14 > 2·H
        s = ser(r, "targets", "tgtUp")
        self.assertEqual((s["unattributed"]["n"], s["unattributed"]["bars_to_converge"]), (1, 14))
        self.assertEqual(s["unattributed"]["j"], [13])
        self.assertFalse(s["pass"])
        self.assertFalse(r["outputs"]["targets"]["pass"])
        self.assertTrue(r["target_rule_final"])

    def test_no_pre_start_or_marker_attribution_for_targets(self):
        """R-65's pre-start window and marker window never attribute a target; only W, P, U, S do."""
        r = Pair().e("markEvt", 50, 1).la("reasonCode", 50, 0).e("tgtDn", 12, 89.0).e("tgtDn", 51, 89.0).check()
        s = ser(r, "targets", "tgtDn")
        self.assertEqual((s["attributed"]["n"], s["unattributed"]["n"]), (1, 1))
        self.assertEqual(s["attributed"]["causes"], {"W": 1})

    def test_distance_plots_are_in_the_target_class(self):
        r = Pair().e("dDn", 20, 2.6).check()                         # j = 10, the target agrees: never W (R-68)
        self.assertFalse(r["outputs"]["targets"]["pass"])
        self.assertEqual(list(r["outputs"]["targets"]["series"]), ["tgtUp", "tgtDn", "dUp", "dDn"])
        self.assertEqual(ser(r, "targets", "dDn")["unattributed"]["n"], 1)
        r = Pair().e("dDn", 20, 2.6).check(target_fields=("tgtUp", "tgtDn"))
        self.assertTrue(r["outputs"]["targets"]["pass"])

    def test_roles(self):
        self.assertEqual(S.parse_role("swUp=swept:tgtUp"), ("swUp", S.TargetRole("swept", 0, "tgtUp")))
        self.assertEqual(S.parse_role("p=price:-1"), ("p", S.TargetRole("price", -1)))
        self.assertEqual(S.parse_role("x=dist:p:atrE"), ("x", S.TargetRole("dist", 0, "p", "atrE")))
        self.assertEqual(S.parse_role("x=dist:p"), ("x", S.TargetRole("dist", 0, "p", "atr14")))
        for bad in ("x", "x=price", "x=other:1", "x=price:up"):
            with self.assertRaises(S.InputError):
                S.parse_role(bad)
        p = Pair()
        p.E["foo"] = [1.0] * p.n
        p.L["foo"] = [1.0] * (p.n - p.d)
        with self.assertRaises(S.InputError):                          # a target field needs a role
            p.check(target_fields=("tgtUp", "foo"))
        with self.assertRaises(S.InputError):                          # a distance needs a price plot
            p.check(target_fields=("foo",), roles={"foo": S.TargetRole("dist", 0, "dDn", "atr14")})
        with self.assertRaises(S.InputError):
            p.check(target_fields=("foo",), roles={"foo": S.TargetRole("dist", 0, "tgtUp", "atr7")})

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
        self.assertIsNone(r["target_rule_final"])
        r = p.check(target_hook=failing_gate)
        self.assertFalse(r["outputs"]["targets"]["pass"])
        self.assertFalse(ser(r, "targets", "tgtUp")["gates"]["cap"]["pass"])
        with self.assertRaises(ValueError):
            p.check(target_hook=bad)
        r = S.check({"records": p.E}, {"records": p.L}, offset=10, H=5, mode="FAST", target_hook=all_attributed)
        self.assertTrue(r["outputs"]["targets"]["pass"])              # a custom hook needs no OHLC

    def test_distance_hook_reads_the_price_result(self):
        """A custom hook still sees the price results first (c.target_results)."""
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


class TestUnits(unittest.TestCase):
    """The tool's own recomputation of ATR14 / ATR200 / atrE and the R-68 constants."""

    def test_recompute_hand_example(self):
        """Pine ta.atr: first TR = high - low; ATR14 = SMA of TR[0..13] on bar 13, then RMA; na before."""
        n = 30
        high = [10.0 + (i % 3) for i in range(n)]
        low = [8.0 - (i % 2) for i in range(n)]
        close = [9.0 + (i % 4) * 0.5 for i in range(n)]
        u = S.recompute_units(high, low, close, 0)
        tr = [high[0] - low[0]] + [max(high[k] - low[k], abs(high[k] - close[k - 1]), abs(low[k] - close[k - 1]))
                                   for k in range(1, n)]
        self.assertTrue(all(math.isnan(x) for x in u["atr14"][:13]))
        self.assertAlmostEqual(u["atr14"][13], sum(tr[:14]) / 14, places=12)
        self.assertAlmostEqual(u["atr14"][14], (13 * sum(tr[:14]) / 14 + tr[14]) / 14, places=12)
        self.assertTrue(all(math.isnan(x) for x in u["atr200"]))
        self.assertTrue(all(S.rel_eq(a, b) for a, b in zip(u["atrE"], u["atr14"])))     # ATR200 na: atrE = A
        v = S.recompute_units(high, low, close, 5)                     # a run starting at bar 5
        self.assertTrue(all(math.isnan(x) for x in v["atr14"][:18]))
        self.assertAlmostEqual(v["atr14"][18], (high[5] - low[5] + sum(tr[6:19])) / 14, places=12)

    def test_recompute_matches_the_fixture_units(self):
        o = gap_ohlc(260, 20)
        for start in (0, 20):
            u = S.recompute_units(o["high"], o["low"], o["close"], start)
            mine = units(o, start)
            for k in ("atr14", "atr200", "atrE"):
                self.assertTrue(all(S.rel_eq(a, b) for a, b in zip(u[k][start:], mine[k])), (start, k))
        self.assertTrue(S.rel_eq(units(o, 0)["atr200"][199], (20 * 5 + 180 * 1) / 200))

    def test_ceilings(self):
        """R-68: 13 + ceil(ln(10/1e-9)/ln(14/13)) = 324 and 199 + ceil(ln(10/1e-9)/ln(1/0.995)) = 4,793."""
        self.assertEqual(S.n_star_ceiling(13, 13 / 14), 324)
        self.assertEqual(S.n_star_ceiling(199, 0.995), 4793)
        self.assertEqual((S.UNIT_LAWS["atr14"].ceiling, S.UNIT_LAWS["atr200"].ceiling), (324, 4793))
        self.assertEqual((S.UNIT_LAWS["atr14"].law_from, S.UNIT_LAWS["atr200"].law_from), (14, 200))

    def test_export_field_order(self):
        """The tuple layouts the tool reads are the R-93 export's (sutr_engine.R67_*)."""
        sys.path.insert(0, S.REF_DIR)
        try:
            import sutr_engine
        except Exception as ex:                                        # pragma: no cover
            self.skipTest(f"sutr_engine not importable: {ex}")
        self.assertEqual(S.SEL_FIELDS, tuple(sutr_engine.R67_SEL_FIELDS))
        self.assertEqual(S.NEAR_FIELDS, tuple(sutr_engine.R67_NEAR_FIELDS))
        self.assertEqual(S.DEC_FIELDS, tuple(sutr_engine.R67_DEC_FIELDS))


class TestCauseW(unittest.TestCase):
    def test_boundary(self):
        p = Pair()
        for i in (10, 15, 22, 23, 26):                                 # j = 0, 5, 12, 13 (S after 12), 16
            p.e("tgtUp", i, 101.0)
        s = ser(p.check(details=10), "targets", "tgtUp")
        att, un = causes_by_j(s)
        self.assertEqual(att, {0: "W", 5: "W", 12: "W", 13: "S"})
        self.assertEqual(un, [16])
        self.assertEqual(s["attributed"]["by_cause"]["W"]["n"], 3)
        self.assertEqual(s["gates"]["cap"]["non_W"], 1)
        s = ser(Pair().e("tgtUp", 23, 101.0).check(details=10), "targets", "tgtUp")     # j = 13 alone
        self.assertEqual(causes_by_j(s), ({}, [13]))


class TestCauseP(unittest.TestCase):
    """R-67 P: a selection input with wS < T0 on j or j - 1, absent from the other run's near set (on src, kind,
    price, state) and live by the holding run's own bars."""

    def pair(self, i=40, run="e", x=None, at=None):
        p = Pair().e("tgtUp", i, 101.0)
        return p.sel(run, i if at is None else at, x or lvl())

    def verdict(self, p, i=40, field="tgtUp"):
        s = ser(p.check(details=20), "targets", field)
        row = next(r for r in s["disagreements"] if r["i"] == i)
        return row["attributed"], s

    def test_basic_earlier_holder(self):
        cause, s = self.verdict(self.pair())
        self.assertEqual(cause, "P")
        self.assertTrue(s["pass"])
        d = s["disagreements"][0]["detail"]
        self.assertEqual((d["run"], d["slot"], d["j_b"], d["input"]["src"]), ("earlier", "T", 30, SRC_PD))
        self.assertEqual(s["attributed"]["by_cause"]["P"]["bars_to_converge"], 31)

    def test_ws_boundary(self):
        self.assertEqual(self.verdict(self.pair(x=lvl(formT=T(10))))[0], None)            # wS = T0: not pre-start
        self.assertEqual(self.verdict(self.pair(x=lvl(formT=T(10) - 1)))[0], "P")        # 1 ms before T0
        self.assertEqual(self.verdict(self.pair(x=lvl(formT=T(5), wS=None)))[0], "P")
        x = (KD_BSL, 1, T(5), None, ACTIVE, 100.0, SRC_PD)             # wS na (OB / breaker / gap): never P
        self.assertEqual(self.verdict(self.pair(x=x))[0], None)
        x = (KD_BSL, 1, None, T(2), ACTIVE, 100.0, SRC_PD)             # formT na: liveness from the run's first bar
        self.assertEqual(self.verdict(self.pair(x=x))[0], "P")
        self.assertEqual(self.verdict(self.pair(x=x).bar(1, high=100.5))[0], None)

    def test_slots_and_bars(self):
        for slot in ("T", "C", "K"):
            p = Pair().e("tgtUp", 40, 101.0).sel("e", 40, lvl(), slot=slot)
            self.assertEqual(self.verdict(p)[0], "P", slot)
        self.assertEqual(self.verdict(self.pair(at=39))[0], "P")                        # j - 1
        self.assertEqual(self.verdict(self.pair(at=38))[0], None)                       # j - 2
        self.assertEqual(self.verdict(self.pair(at=41))[0], None)                       # j + 1
        p = Pair().e("tgtUp", 40, 101.0).sel("e", 40, lvl(), side="Dn")                 # the other side
        self.assertEqual(self.verdict(p)[0], None)

    def test_later_holder(self):
        """A registry / prior-period level with wS < T0 may be held by the later run (not chart-sourced)."""
        self.assertEqual(self.verdict(self.pair(run="l"))[0], "P")

    def test_presence_in_the_other_near_set(self):
        member = (SRC_PD, KD_BSL, ACTIVE, 100.0)
        for m, want in ((member, None),                                # present: same src, kind, state, price
                        ((SRC_PD, KD_BSL, TOUCHED, 100.0), "P"),       # another state (DEV-52)
                        ((SRC_PD, KD_BSL, ACTIVE, 100.5), "P"),        # another price
                        ((SRC_PW, KD_BSL, ACTIVE, 100.0), "P"),        # another source
                        ((SRC_PD, KD_RNG_H, ACTIVE, 100.0), "P"),      # another kind
                        ((SRC_PD, KD_BSL, ACTIVE, 100.0 + 5e-8), None)):   # price by the harness comparison
            with self.subTest(m=m):
                p = self.pair().near("l", 40, [m])
                self.assertEqual(self.verdict(p)[0], want)
        p = self.pair().near("l", 40, [member], side="Dn")             # the other side's near set: absent
        self.assertEqual(self.verdict(p)[0], "P")
        p = self.pair(run="l").near("e", 40, [member])                 # later holder, earlier near set
        self.assertEqual(self.verdict(p)[0], None)

    def test_d1_analogue_key_is_never_matched(self):
        """D1 analogue: the same prior-week level (another formT, another key) is in the later run's near set but
        dropped from its selection. Presence on (src, kind, price, state) finds it, so the disagreement stays
        unattributed; key matching would have called it P."""
        full = lvl(key=11, formT=T(3), src=SRC_PW)
        later_twin = (SRC_PW, KD_BSL, ACTIVE, 100.0)                   # the later run's copy (key 12, formT T(5))
        p = Pair().e("tgtUp", 40, 100.0).la("tgtUp", 40, 102.0)
        p.sel("e", 40, full).sel("l", 40, lvl(key=99, formT=T(30), price=102.0, src=SRC_HTF))
        p.near("l", 40, [later_twin, (SRC_HTF, KD_BSL, ACTIVE, 102.0)])
        p.near("e", 40, [(SRC_PW, KD_BSL, ACTIVE, 100.0)])
        cause, s = self.verdict(p)
        self.assertIsNone(cause)
        self.assertFalse(s["pass"])

    def test_chart_sourced_pre_start_in_the_later_run_is_a_defect(self):
        swing = lvl(key=5, formT=T(7), wS=T(2), price=102.0, src=SRC_SWING)
        cause, s = self.verdict(self.pair(run="l", x=swing))
        self.assertIsNone(cause)
        self.assertEqual(s["rule"]["chart_prestart_defects"], {"bars": 1, "first_j": 30})
        self.assertEqual(s["rule"]["stats"]["defect_reads"], 1)
        self.assertEqual(self.verdict(self.pair(run="e", x=swing))[0], "P")      # in the full run: allowed
        for x in (lvl(key=5, formT=T(7), wS=T(6), src=SRC_IMB, kind=KD_FVG_DN),         # chart FVG
                  lvl(key=5, formT=T(1), src=SRC_RANGE, kind=KD_RNG_H),                 # NR7 edge
                  lvl(key=5, formT=T(7), wS=T(2), src=SRC_PD)):                          # wS < formT
            with self.subTest(x=x):
                self.assertIsNone(self.verdict(self.pair(run="l", x=x))[0])

    def test_liveness_point(self):
        """(ii) no trade-through (strict) from the bar after formT (or the run's first bar) to j."""
        for i, high, want in ((5, 100.5, None),       # traded through after formT
                              (5, 100.0, "P"),        # a touch is not a trade-through
                              (2, 100.5, "P"),        # the formT bar itself is not read
                              (40, 100.5, None),      # on j
                              (41, 100.5, "P")):      # after j
            with self.subTest(i=i, high=high):
                p = self.pair().bar(i, high=high)
                self.assertEqual(self.verdict(p)[0], want)
        p = self.pair(run="l").bar(5, high=100.5)      # before the later run's first bar: not its own bar
        self.assertEqual(self.verdict(p)[0], "P")
        p = self.pair(run="l").bar(12, high=100.5)
        self.assertEqual(self.verdict(p)[0], None)
        cause, s = self.verdict(self.pair().bar(5, high=100.5))
        self.assertEqual(s["rule"]["stats"]["not_live"], 1)

    def test_liveness_down_side(self):
        x = lvl(price=90.0, kind=KD_SSL)
        p = Pair().e("tgtDn", 40, 89.0).sel("e", 40, x, side="Dn")
        self.assertEqual(self.verdict(p, field="tgtDn")[0], "P")
        p.bar(20, low=89.9)
        self.assertEqual(self.verdict(p, field="tgtDn")[0], None)

    def test_liveness_zone_at_ce(self):
        """A zone is live until delivered at CE. With the optional range (oTop, oBot) the tool tests CE exactly;
        without it, it tests the held near edge (fail-closed after a partial fill, SP-20)."""
        ranged = lvl(7, T(3), None, 100.0, SRC_HTF, KD_FVG_DN, ACTIVE, None, 102.0, 100.0)     # CE 101
        bare = lvl(7, T(3), None, 100.0, SRC_HTF, KD_FVG_DN)
        self.assertEqual(self.verdict(self.pair(x=ranged).bar(5, high=100.5))[0], "P")          # partial fill
        self.assertEqual(self.verdict(self.pair(x=ranged).bar(5, high=101.0))[0], None)         # delivered at CE
        self.assertEqual(self.verdict(self.pair(x=bare).bar(5, high=100.5))[0], None)           # fail-closed
        self.assertEqual(self.verdict(self.pair(x=bare))[0], "P")

    def test_liveness_from_arrival(self):
        x = lvl(7, T(3), None, 100.0, SRC_PD, KD_BSL, ACTIVE, T(6))                 # aT = bar 6
        self.assertEqual(self.verdict(self.pair(x=x).bar(5, high=100.5))[0], "P")
        self.assertEqual(self.verdict(self.pair(x=x).bar(6, high=100.5))[0], "P")    # the arrival bar is not read
        self.assertEqual(self.verdict(self.pair(x=x).bar(7, high=100.5))[0], None)

    def test_near_set_overflow_fails_closed(self):
        cause, s = self.verdict(self.pair().near("l", 40, None))
        self.assertIsNone(cause)
        self.assertGreaterEqual(s["rule"]["stats"]["overflow_reads"], 1)
        p = self.pair().la("r67NearOvfUp", 40, 1)                      # the overflow flag alone
        self.assertIsNone(self.verdict(p)[0])
        p = self.pair().near("l", 39, None)                            # another bar's overflow does not matter
        self.assertEqual(self.verdict(p)[0], "P")


class TestCauseU(unittest.TestCase):
    """R-67 U on a gap series (n = 340, d = 20): before the later start TR = 5, after it TR = 1, so the later run's
    atrE is 1 and the full run's is 1 + 4·(13/14)^(i - 19) on bar i (1.84 on bar 40)."""

    OBJ = lvl(key=7, formT=T(25))                                      # wS >= T0: never P

    def pair(self, bars=(40, 41, 42, 43), t=40, rule=3, q=20.0, decider="l", u=None):
        p = Pair(n=340, d=20, ohlc=gap_ohlc(340, 20))
        for i in bars:
            p.e("tgtUp", i, 100.0).la("tgtUp", i, 102.0).sel("e", i, self.OBJ)
            p.sel("l", i, lvl(key=8, formT=T(25), price=102.0))
        if rule is not None:
            uu = p.unit(decider, t) if u is None else u
            p.dec(decider, t, [(KD_BSL, 7, T(25), rule, q, uu)])
        if rule == 1:
            p.e("r67ReRan", t, 1).la("r67ReRan", t, 1)
        return p

    def att(self, p, field="tgtUp"):
        s = ser(p.check(details=50), "targets", field)
        return causes_by_j(s), s

    def test_fixture_units(self):
        p = self.pair()
        self.assertEqual(p.unit("l", 40), 1.0)
        self.assertAlmostEqual(p.unit("e", 40), 1 + 4 * (13 / 14) ** 21, places=12)

    def test_ejection_straddle(self):
        (att, un), s = self.att(self.pair())
        self.assertEqual((att, un), ({20: "U", 21: "U", 22: "U", 23: "U"}, []))
        d = s["disagreements"][0]["detail"]
        self.assertEqual((d["decider"], d["keeper"], d["rule"], d["decided_j"]), ("later", "earlier", 3, 20))
        self.assertTrue(s["pass"])
        self.assertEqual(s["rule"]["u_objects"], 1)

    def test_ejection_boundary(self):
        self.assertEqual(self.att(self.pair(q=15.0))[0][1], [20, 21, 22, 23])          # q = 15·u: no ejection
        self.assertEqual(self.att(self.pair(q=15.0 + 1e-9))[0][0][20], "U")
        self.assertEqual(self.att(self.pair(q=28.0))[0][1], [20, 21, 22, 23])          # both runs would eject

    def test_reentry_straddle(self):
        """Registry re-entry (rule 1) by the full run: q <= 10·1.84 but not <= 10·1; both runs ran re-entry."""
        (att, un), _ = self.att(self.pair(rule=1, q=15.0, decider="e"))
        self.assertEqual(un, [])
        (att, un), _ = self.att(self.pair(rule=1, q=10.0, decider="e"))                # 10 <= 10·1: no straddle
        self.assertEqual(un, [20, 21, 22, 23])
        (att, un), _ = self.att(self.pair(rule=2, q=15.0, decider="e"))                # park re-entry: ejRan
        self.assertEqual(un, [])

    def test_reentry_needs_both_runs_to_have_run_it(self):
        p = self.pair(rule=1, q=15.0, decider="e").la("r67ReRan", 40, 0)
        (att, un), s = self.att(p)
        self.assertEqual(un, [20, 21, 22, 23])
        self.assertEqual(s["rule"]["u_rejected"]["not_ran"], 1)
        p = self.pair().e("r67EjRan", 40, 0)                           # ejection: the keeper did not run it
        self.assertEqual(self.att(p)[0][1], [20, 21, 22, 23])

    def test_same_decision_in_both_runs_is_not_a_straddle(self):
        p = self.pair()
        p.dec("e", 40, [(KD_BSL, 7, T(24), 3, 20.0, p.unit("e", 40))])             # another formT: same object
        (att, un), s = self.att(p)
        self.assertEqual(un, [20, 21, 22, 23])
        self.assertEqual(s["rule"]["u_rejected"]["same_decision"], 2)

    def test_unit_checks(self):
        self.assertEqual(self.att(self.pair(u=1.0 + 1e-6))[0][1], [20, 21, 22, 23])     # u is not atrE
        self.assertEqual(self.att(self.pair(u=1.0 + 5e-10))[0][1], [])                  # within 1e-9
        p = self.pair()
        p.e("atrE", 40, p.unit("e", 40) * (1 + 1e-6))                  # the full run's export is not recomputed
        (att, un), s = self.att(p)
        self.assertEqual(un, [20, 21, 22, 23])
        self.assertEqual(s["rule"]["unit_mismatches"]["earlier.atrE"], {"n": 1, "first_i": 40})

    def test_unrecorded_decisions_fail_closed(self):
        p = self.pair()
        p.dec("e", 40, None)                                           # the keeper's record overflowed
        self.assertEqual(self.att(p)[0][1], [20, 21, 22, 23])
        p = self.pair().la("r67DecOvf", 40, 1)                         # the decider's overflow flag
        self.assertEqual(self.att(p)[0][1], [20, 21, 22, 23])

    def test_cause_starts_on_the_decision_bar(self):
        (att, un), _ = self.att(self.pair(t=41))
        self.assertEqual((un, att[21], att[22], att[23]), ([20], "U", "U", "U"))

    def test_cause_ends_when_the_keeper_drops_it(self):
        bars = (40, 41, 42, 43, 44, 45)
        (att, un), s = self.att(self.pair(bars=bars))
        self.assertEqual(un, [])
        self.assertEqual(set(att.values()), {"U"})
        p = self.pair(bars=bars)
        for i in (42, 43, 44, 45):                                     # the keeper shows another level from 42
            p.sel("e", i, lvl(key=9, formT=T(25), price=103.0)).e("tgtUp", i, 103.0)
            p.sel("l", i, self.OBJ, slot="C")                          # still a selection input of the later run
        (att, un), s = self.att(p)
        self.assertEqual((att, un), ({20: "U", 21: "U", 22: "S", 23: "S"}, [24, 25]))
        p = self.pair(bars=bars)
        for i in (42, 43, 44, 45):                                     # ... but holds it in its near set
            p.sel("e", i, lvl(key=9, formT=T(25), price=103.0)).e("tgtUp", i, 103.0)
            p.sel("l", i, self.OBJ, slot="C").near("e", i, [(SRC_PD, KD_BSL, TOUCHED, 100.0)])
        self.assertEqual(self.att(p)[0][1], [])

    def test_keeper_overflow_is_not_attributed(self):
        p = self.pair(bars=(40, 41, 45))
        p.sel("e", 45, lvl(key=9, formT=T(25), price=103.0)).e("tgtUp", 45, 103.0)
        p.sel("l", 45, self.OBJ, slot="C").near("e", 45, None)
        (att, un), _ = self.att(p)
        self.assertEqual((att, un), ({20: "U", 21: "U"}, [25]))


class TestCauseS(unittest.TestCase):
    def run_bars(self, bars, input_at=39):
        p = Pair()
        for i in bars:
            p.e("tgtUp", i, 101.0)
        p.sel("e", input_at, lvl())
        s = ser(p.check(details=20), "targets", "tgtUp")
        return causes_by_j(s), s

    def test_two_bars_after(self):
        (att, un), _ = self.run_bars((40, 41, 42, 43))
        self.assertEqual((att, un), ({30: "P", 31: "S", 32: "S"}, [33]))

    def test_no_chaining(self):
        """An S bar opens no window: j = 33 is 2 bars after S bars only."""
        (att, un), _ = self.run_bars((40, 41, 42, 43, 44))
        self.assertEqual(un, [33, 34])

    def test_same_episode_only(self):
        (att, un), _ = self.run_bars((40, 42))
        self.assertEqual((att, un), ({30: "P"}, [32]))

    def test_after_p_on_j_minus_1(self):
        (att, un), _ = self.run_bars((40, 41, 42, 43, 44), input_at=40)    # P on 40 and 41 (as j - 1)
        self.assertEqual((att, un), ({30: "P", 31: "P", 32: "S", 33: "S"}, [34]))

    def test_after_w(self):
        (att, un), s = self.run_bars((21, 22, 23, 24, 25), input_at=5)    # j = 11..15
        self.assertEqual((att, un), ({11: "W", 12: "W", 13: "S", 14: "S"}, [15]))
        self.assertEqual(s["gates"]["cap"]["non_W"], 2)
        self.assertEqual(s["attributed"]["by_cause"]["S"]["n"], 2)


class TestSwept(unittest.TestCase):
    """'Swept DOL Price' on j is attributed iff 'DOL Price' on j - 1 is."""

    def check(self, sw_bars, tgt_bars=(40,), input_at=40):
        p = Pair()
        p.E["swUp"] = [100.0] * p.n
        p.L["swUp"] = [100.0] * (p.n - p.d)
        for i in tgt_bars:
            p.e("tgtUp", i, 101.0)
        for i in sw_bars:
            p.e("swUp", i, 101.0)
        p.sel("e", input_at, lvl())
        r = p.check(target_fields=("tgtUp", "swUp"), roles={"swUp": S.TargetRole("swept", 0, "tgtUp")}, details=20)
        return causes_by_j(ser(r, "targets", "swUp"))

    def test_lag(self):
        att, un = self.check((40, 41, 42))
        self.assertEqual((att, un), ({31: "lag:P"}, [30, 32]))

    def test_lag_of_w_and_s(self):
        att, un = self.check((23, 42, 43, 44), tgt_bars=(22, 40, 41, 42), input_at=39)    # 40 P, 41-42 S
        self.assertEqual(att, {13: "lag:W", 32: "lag:S", 33: "lag:S"})
        self.assertEqual(un, [34])

    def test_price_needed(self):
        p = Pair()
        p.E["swUp"] = [1.0] * p.n
        p.L["swUp"] = [1.0] * (p.n - p.d)
        r = p.check(target_fields=("swUp",), roles={"swUp": S.TargetRole("swept", 0, "tgtUp")})
        self.assertTrue(r["outputs"]["targets"]["pass"])
        self.assertEqual(list(r["outputs"]["targets"]["series"]), ["swUp"])


class TestCap(unittest.TestCase):
    """Attributed bars other than W <= 2% of the compared bars with j >= 13 (n = 273, d = 10: 250 bars, 5 allowed)."""

    def check(self, k, w=0):
        p = Pair(n=273)
        for m in range(k):
            i = 50 + 10 * m
            p.e("tgtUp", i, 101.0).sel("e", i, lvl())
        for j in range(w):
            p.e("tgtUp", 10 + j, 101.0)
        return ser(p.check(), "targets", "tgtUp")

    def test_edge(self):
        s = self.check(5)
        self.assertEqual((s["attributed"]["causes"], s["gates"]["cap"]["compared_j13"]), ({"P": 5}, 250))
        self.assertEqual(s["gates"]["cap"]["share"], 0.02)
        self.assertTrue(s["gates"]["cap"]["pass"])
        self.assertTrue(s["pass"])
        s = self.check(6)
        self.assertFalse(s["gates"]["cap"]["pass"])
        self.assertTrue(s["converge_pass"])
        self.assertFalse(s["pass"])

    def test_w_is_not_capped(self):
        s = self.check(5, w=13)
        self.assertEqual(s["attributed"]["causes"], {"P": 5, "W": 13})
        self.assertEqual(s["gates"]["cap"]["non_W"], 5)
        self.assertTrue(s["pass"])


class TestSeedLaw(unittest.TestCase):
    """R-68 on X = abs(P - C)/ATR14 over the gap series: the later unit is 1 from its bar 13, the full one decays to it
    by 13/14 per bar; P agrees from later bar 13 (before it the later run has no target: W)."""

    def pair(self, n=340, pre_range=5.0, price=100.0, unit="atr14"):
        p = Pair(n=n, d=20, ohlc=gap_ohlc(n, 20, pre_range))
        for run, rec, lo in (("e", p.E, 0), ("l", p.L, 20)):
            for k in range(len(rec["tgtUp"])):
                u = rec[unit][k]
                c = p.ohlc["close"][lo + k]
                rec["tgtUp"][k] = NAN if (run == "l" and k < 13) else price
                rec["dUp"][k] = NAN if (math.isnan(u) or math.isnan(rec["tgtUp"][k])) else abs(price - c) / u
        return p

    def expected_n_star(self, p, unit="atr14"):
        for j in range(13, p.n - p.d):
            uf, ul = p.E[unit][j + p.d], p.L[unit][j]
            if abs(ul - uf) <= 1e-9 * abs(uf):
                return j
        return None

    def evaluate(self, p, **kw):
        kw.setdefault("tail", 20)                                      # the last 20 bars (j >= 300) agree
        r = p.check(target_fields=("tgtUp", "dUp"), details=400, **kw)
        s = ser(r, "targets", "dUp")
        return s, causes_by_j(s)

    def test_obeys_the_law(self):
        p = self.pair()
        s, (att, un) = self.evaluate(p)
        n_star = self.expected_n_star(p)
        self.assertTrue(250 < n_star < 324)
        self.assertEqual((s["rule"]["n_star"], s["rule"]["ceiling"], s["rule"]["alpha"]), (n_star, 324, 13 / 14))
        self.assertEqual(un, [])
        self.assertEqual({v for j, v in att.items() if j < 13}, {"target:W"})
        self.assertEqual({v for j, v in att.items() if j >= 13}, {"seed"})
        self.assertEqual(s["rule"]["seed_n"], sum(1 for j in att if j >= 13))
        self.assertTrue(s["pass"])
        self.assertLess(max(att), n_star)

    def test_breaks_by_one_bar(self):
        """The later unit off by +0.8e-9 on later bar 100 and -0.8e-9 on bar 99: each passes the 1e-9 unit check,
        but D_100 - (13/14)·D_99 = 1.54e-9 > 1e-9·U_F: only bar 100 leaves the class."""
        p = self.pair()
        p.la("atr14", 119, p.L["atr14"][99] * (1 - 0.8e-9))
        p.la("atr14", 120, p.L["atr14"][100] * (1 + 0.8e-9))
        s, (att, un) = self.evaluate(p)
        self.assertEqual(un, [100])
        row = next(r for r in s["disagreements"] if r["j"] == 100)
        self.assertEqual(row["detail"]["why"], "seed law")
        self.assertFalse(s["pass"])
        self.assertEqual(s["rule"]["unattributed_why"], {"seed law": 1})

    def test_unit_and_identity_defects(self):
        p = self.pair()
        p.la("atr14", 120, p.L["atr14"][100] * (1 + 2e-9))             # not the recomputed unit
        s, (att, un) = self.evaluate(p)
        self.assertIn(100, un)
        self.assertEqual(next(r for r in s["disagreements"] if r["j"] == 100)["detail"]["why"],
                         "later unit != recomputed")
        p = self.pair()
        p.la("dUp", 120, p.L["dUp"][100] + 1e-6)                       # a numerator defect
        s, (att, un) = self.evaluate(p)
        self.assertEqual(un, [100])
        self.assertEqual(s["rule"]["unattributed_why"], {"later numerator identity": 1})

    def test_n_star_boundary(self):
        """j < n*: with a tighter comparison the disagreements run past n*, and from n* on they stay unattributed."""
        p = self.pair()
        n_star = self.expected_n_star(p)
        s, (att, un) = self.evaluate(p, tol=1e-15)
        self.assertEqual(un[0], n_star)
        self.assertEqual(max(att), n_star - 1)
        self.assertEqual(s["rule"]["unattributed_why"], {"j >= n*": len(un)})

    def test_ceiling(self):
        """A seed error of 5,000 units: n* is beyond 324, so no bar is attributed by the law."""
        p = self.pair(n=430, pre_range=5000.0)
        s, (att, un) = self.evaluate(p)
        self.assertGreater(s["rule"]["n_star"], 324)
        self.assertFalse(s["rule"]["n_star_ok"])
        self.assertNotIn("seed", set(att.values()))
        self.assertTrue(un)
        p = self.pair(n=200)                                           # n* not reached in the data: fail-closed
        s, (att, un) = self.evaluate(p)
        self.assertIsNone(s["rule"]["n_star"])
        self.assertNotIn("seed", set(att.values()))

    def test_target_verdict(self):
        """Where the price disagrees, X takes its verdict: attributed exactly when the price is."""
        p = self.pair()
        p.e("tgtUp", 70, 101.0).sel("e", 70, lvl(price=101.0))         # P on later bar 50
        p.e("tgtUp", 90, 101.0)                                        # unattributed on later bar 70
        for i in (70, 90):
            p.e("dUp", i, abs(101.0 - 95.0) / p.E["atr14"][i])
        s, (att, un) = self.evaluate(p)
        self.assertEqual(att[50], "target:P")
        self.assertEqual(un, [70])

    def test_atr_e_branches(self):
        """atrE follows its active branch: where the full run is on ATR200 and the later on ATR14, nothing is
        attributed; the ceiling is ATR200's once that branch is active."""
        p = self.pair(unit="atrE", n=260)
        r = p.check(target_fields=("tgtUp", "dUp"), roles={"dUp": S.TargetRole("dist", 1, "tgtUp", "atrE")},
                    details=400)
        s = ser(r, "targets", "dUp")
        self.assertEqual(s["rule"]["ceiling"], 4793)
        rows = {row["j"]: row for row in s["disagreements"]}
        self.assertEqual(rows[185]["detail"]["why"], "unit branches differ")        # bar 205: ATR200 vs ATR14


class TestMarkerClause(unittest.TestCase):
    """R-67 (from S14): a marker disagreement is attributed when the target of its side disagrees on q or e and that
    disagreement is P, U or S."""

    def pair(self, mode="FAST", tgt_bars=(40,), input_at=40, side="Up", e=40, marker=1):
        p = Pair(mode=mode).e("markEvt", e, marker)
        f = "tgtUp" if side == "Up" else "tgtDn"
        for i in tgt_bars:
            p.e(f, i, 101.0 if side == "Up" else 89.0)
        p.sel("e", input_at, lvl() if side == "Up" else lvl(price=90.0, kind=KD_SSL), side=side)
        return p

    def test_p_on_e(self):
        s = ser(self.pair().check(), "marker")
        self.assertEqual(s["attributed"]["causes"], {"tgtUp:P": 1})

    def test_side(self):
        self.assertEqual(ser(self.pair(side="Dn").check(), "marker")["unattributed"]["n"], 1)
        s = ser(self.pair(side="Dn", marker=-1).check(), "marker")
        self.assertEqual(s["attributed"]["causes"], {"tgtDn:P": 1})

    def test_s_counts_w_does_not(self):
        s = ser(self.pair(tgt_bars=(38, 39, 40), input_at=38).check(), "marker")      # 40 is S after 39 (P)
        self.assertEqual(s["attributed"]["causes"], {"tgtUp:S": 1})
        s = ser(self.pair(tgt_bars=(15,), input_at=15, e=15).check(), "marker")      # W only
        self.assertEqual(s["unattributed"]["n"], 1)

    def test_q_in_balanced(self):
        s = ser(self.pair(mode="BALANCED", tgt_bars=(39,), input_at=39).check(), "marker")
        self.assertEqual(s["attributed"]["causes"], {"tgtUp:P": 1})
        s = ser(self.pair(mode="FAST", tgt_bars=(39,), input_at=39).check(), "marker")
        self.assertEqual(s["unattributed"]["n"], 1)

    def test_unattributed_target_does_not_count(self):
        p = Pair().e("markEvt", 40, 1).e("tgtUp", 40, 101.0)
        self.assertEqual(ser(p.check(), "marker")["unattributed"]["n"], 1)


class TestControls(unittest.TestCase):
    """Planted-control analogues (R-67, DEV-52): each control FAILS; the unmodified copy PASSES. n = 600, d = 20,
    tail 40, W_cal = 1 (P6-S1 length and the DEV-48 K4 window met)."""

    KW = {"w_cal": 1, "tail": 40}

    def clean(self, gap=False):
        o = gap_ohlc(600, 20) if gap else flat_ohlc(600)
        p = Pair(n=600, d=20, tail=40, ohlc=o)
        for i in (100, 101):                                           # P: a live prior-day level the later run lacks
            p.e("tgtUp", i, 101.0)
        p.sel("e", 100, lvl(key=3, formT=T(4)))
        if gap:                                                        # U: an R-53 re-entry straddle on bar 40
            obj = lvl(key=7, formT=T(25))
            p.dec("e", 40, [(KD_BSL, 7, T(25), 1, 15.0, p.unit("e", 40))]).e("r67ReRan", 40, 1).la("r67ReRan", 40, 1)
            for i in (40, 41, 42):
                p.e("tgtUp", i, 100.0).la("tgtUp", i, 102.0).sel("e", i, obj)
        return p

    def outcome(self, ctrl, clean_pair, **kw):
        kw = {**self.KW, **kw}
        rc, rk = ctrl.check(**kw), clean_pair.check(**kw)
        return S.control_outcome(rc, rk), rc, rk

    def test_clean_pairs_pass(self):
        for gap in (False, True):
            with self.subTest(gap=gap):
                r = self.clean(gap).check(**self.KW)
                self.assertEqual(r["verdict"], "PASS", r["failed"])
                causes = ser(r, "targets", "tgtUp")["attributed"]["causes"]
                self.assertEqual(causes, {"P": 2, "U": 3} if gap else {"P": 2})
                out = S.control_outcome(r, r)
                self.assertFalse(out["detected"])
                self.assertTrue(out["status"].startswith("PASSES"))

    def test_bar_index_parity_defect(self):
        """PC-1 / PC-5 analogue: the full run re-enters on a bar where the later run did not run re-entry."""
        ctrl = self.clean(gap=True).la("r67ReRan", 40, 0)
        out, rc, rk = self.outcome(ctrl, self.clean(gap=True))
        self.assertEqual(rk["verdict"], "PASS")
        self.assertTrue(out["detected"])
        self.assertEqual(out["new_unattributed_j"], {"tgtUp": [20, 21, 22]})

    def test_phantom_pre_start_level(self):
        """PC-3 analogue: the later run shows a chart swing level dated before its start, at its first ATR bar."""
        ctrl = self.clean()
        phantom = lvl(key=66, formT=T(18), wS=T(13), price=101.0, src=SRC_SWING)
        for i in (33, 34, 35):
            ctrl.la("tgtUp", i, 101.0).sel("l", i, phantom)
        out, rc, rk = self.outcome(ctrl, self.clean())
        self.assertTrue(out["detected"])
        self.assertEqual(rc["verdict"], "FAIL")
        self.assertEqual(out["new_unattributed_j"], {"tgtUp": [13, 14, 15]})
        self.assertEqual(ser(rc, "targets", "tgtUp")["rule"]["chart_prestart_defects"]["first_j"], 13)

    def test_sticky_state_defect(self):
        """PC-HD8 analogue: the later run keeps a prior-day level that its own bars traded through."""
        def series():
            p = self.clean()
            p.bar(50, high=99.5)
            return p
        ctrl = series()
        for i in (60, 61, 62):
            ctrl.la("tgtUp", i, 99.0).sel("l", i, lvl(key=4, formT=T(5), price=99.0))
        out, rc, rk = self.outcome(ctrl, series())
        self.assertEqual(rk["verdict"], "PASS")
        self.assertTrue(out["detected"])
        self.assertEqual(out["new_unattributed_j"], {"tgtUp": [40, 41, 42]})
        unswept = self.clean()                                         # the same level, never traded through: P
        for i in (60, 61, 62):
            unswept.la("tgtUp", i, 99.0).sel("l", i, lvl(key=4, formT=T(5), price=99.0))
        self.assertEqual(ser(unswept.check(**self.KW), "targets", "tgtUp")["attributed"]["causes"], {"P": 5})

    def test_control_detected_even_when_its_verdict_passes(self):
        """The 2·H allowance never passes a control: a new unattributed bar j >= 13 is enough."""
        ctrl = self.clean()
        for i in (33, 34, 35):
            ctrl.la("tgtUp", i, 101.0).sel("l", i, lvl(key=66, formT=T(18), wS=T(13), price=101.0, src=SRC_SWING))
        out, rc, rk = self.outcome(ctrl, self.clean(), H=60, identity=False)
        self.assertEqual(rc["verdict"], "PASS")
        self.assertTrue(out["detected"])

    def test_params_must_match(self):
        r1 = self.clean().check(**self.KW)
        r2 = Pair(n=600, d=30, tail=40).check(**self.KW)
        with self.assertRaises(S.InputError):
            S.control_outcome(r1, r2)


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
    META = {"H": 5, "mode": "FAST", "hc": {"W_cal": 1}, "inputs": {"rangeNeeded": "Provisional allowed"}}

    def write(self, d, name, run_dict, meta, gz=False, ohlc=True):
        path = os.path.join(d, name + (".json.gz" if gz else ".json"))
        op = gzip.open if gz else open
        body = {"meta": meta, "records": run_dict["records"]}
        if ohlc:
            body["ohlc"] = run_dict["ohlc"]
        with op(path, "wt", encoding="utf-8") as fh:
            json.dump(body, fh)
        return path

    def read(self, path):
        with open(path, encoding="utf-8") as fh:
            return json.loads(fh.read(), parse_constant=lambda c: self.fail(f"non-JSON constant {c}"))

    def test_exit_codes_and_report(self):
        meta = self.META
        with tempfile.TemporaryDirectory() as d:
            p = Pair(n=600, tail=40)
            fe = self.write(d, "early", p.run("e"), {**meta, "skip": 0})
            fl = self.write(d, "late", p.run("l"), {**meta, "skip": 10}, gz=True)
            out = os.path.join(d, "rep.json")
            self.assertEqual(S.main([fe, fl, "--tail", "40", "--out", out, "--quiet"]), 0)
            rep = self.read(out)
            self.assertEqual(rep["verdict"], "PASS")
            self.assertEqual(rep["target_rule"], "R-67/R-68 (DEV-50, DEV-52)")
            p.e("tgtUp", 30, 101.0).e("stop", 30, 95.0)                     # the later run's stop is na there
            fe = self.write(d, "early", p.run("e"), {**meta, "skip": 0})
            self.assertEqual(S.main([fe, fl, "--tail", "40", "--quiet", "--details", "3", "--out", out]), 1)
            rep = self.read(out)
            row = rep["outputs"]["stop"]["series"]["stop"]["disagreements"][0]
            self.assertEqual((row["i"], row["earlier"], row["later"]), (30, 95.0, None))     # NaN written as null
            self.assertEqual(rep["failed"], ["stop", "targets"])
            self.assertEqual(rep["outputs"]["targets"]["series"]["tgtUp"]["unattributed"]["j"], [20])
            fe2 = self.write(d, "early2", p.run("e"), {"skip": 0})
            fl2 = self.write(d, "late2", p.run("l"), {"skip": 10})
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(S.main([fe2, fl2, "--quiet"]), 2)         # no H, no mode
            self.assertIn("H is unknown", err.getvalue())
            fe3 = self.write(d, "early3", Pair(n=600).run("e"), {**meta, "skip": 0})
            self.assertEqual(S.main([fe3, fl, "--tail", "80", "--quiet"]), 3)  # K4 NOT RUN, nothing failed

    def test_ohlc_file_roles_and_target_fields(self):
        meta = self.META
        with tempfile.TemporaryDirectory() as d:
            p = Pair(n=600, tail=40)
            p.E["swUp"] = [100.0] * p.n
            p.L["swUp"] = [100.0] * (p.n - p.d)
            p.e("tgtUp", 100, 101.0).e("swUp", 101, 101.0).sel("e", 100, lvl())
            fe = self.write(d, "early", p.run("e"), {**meta, "skip": 0}, ohlc=False)
            fl = self.write(d, "late", p.run("l"), {**meta, "skip": 10}, ohlc=False)
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(S.main([fe, fl, "--tail", "40", "--quiet"]), 2)
            self.assertIn("OHLC", err.getvalue())
            self.assertEqual(S.main([fe, fl, "--tail", "40", "--quiet", "--target-fields", ""]), 0)
            csv_path = os.path.join(d, "bars.csv")
            with open(csv_path, "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["time", "open", "high", "low", "close"])
                for i in range(p.n):
                    w.writerow([p.ohlc[k][i] for k in ("time", "open", "high", "low", "close")])
            out = os.path.join(d, "rep.json")
            args = [fe, fl, "--tail", "40", "--quiet", "--ohlc", csv_path, "--target-fields", "tgtUp,swUp",
                    "--role", "swUp=swept:tgtUp", "--out", out]
            self.assertEqual(S.main(args), 0)
            rep = self.read(out)
            self.assertEqual(rep["outputs"]["targets"]["series"]["swUp"]["attributed"]["causes"], {"lag:P": 1})
            self.assertEqual(rep["params"]["target_roles"]["swUp"]["kind"], "swept")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(S.main(args[:-2] + ["--role", "swUp=bogus"]), 2)

    def test_control_mode(self):
        meta = self.META
        with tempfile.TemporaryDirectory() as d:
            clean = Pair(n=600, tail=40)
            ctrl = Pair(n=600, tail=40)
            for i in (40, 41):
                ctrl.la("tgtUp", i, 101.0).sel("l", i, lvl(key=66, formT=T(8), wS=T(3), price=101.0,
                                                            src=SRC_SWING))
            ce = self.write(d, "ce", clean.run("e"), {**meta, "skip": 0})
            cl = self.write(d, "cl", clean.run("l"), {**meta, "skip": 10})
            ke = self.write(d, "ke", ctrl.run("e"), {**meta, "skip": 0})
            kl = self.write(d, "kl", ctrl.run("l"), {**meta, "skip": 10})
            crep = os.path.join(d, "clean.json")
            self.assertEqual(S.main([ce, cl, "--tail", "40", "--quiet", "--out", crep]), 0)
            out = os.path.join(d, "ctrl.json")
            self.assertEqual(S.main([ke, kl, "--tail", "40", "--quiet", "--clean", crep, "--out", out]), 0)
            rep = self.read(out)
            self.assertTrue(rep["control"]["detected"])
            self.assertEqual(rep["control"]["new_unattributed_j"], {"tgtUp": [30, 31]})
            self.assertEqual(S.main([ce, cl, "--tail", "40", "--quiet", "--clean", crep]), 1)   # not detected
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                S.main([ke, kl, "--tail", "40", "--clean", crep])
            self.assertIn("CONTROL FAILS (detected)", buf.getvalue())
            self.assertIn("R-67/R-68 (DEV-50, DEV-52) (final)", buf.getvalue())

    def test_script_runs_isolated(self):
        r = subprocess.run([sys.executable, "-I", os.path.join(TOOLS, "start_point_check.py"), "--help"],
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("R-65", r.stdout)
        self.assertIn("R-67", r.stdout)


if __name__ == "__main__":
    unittest.main()
