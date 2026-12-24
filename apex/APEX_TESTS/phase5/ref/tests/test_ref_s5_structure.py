#!/usr/bin/env python3
"""Tests for ref_s5_structure.py (stdlib unittest; the Phase 5 venv has no pytest).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_ref_s5_structure.py [-v]

1. Hand-built fixtures: F-08 pivots (leftmost wins, strict left, stamping at i + p, na windows, the Pine form on
   tie-heavy random tick data), machine I (labels, consumption, the t - 1 visibility, ties, ambiguous bars), machine
   S (atlas 04 corrected machine: INIT, leg-extreme BOS reference, FIX protected extreme, W_H max rule, CHoCH via
   P_L/P_H, earliest wins on equal candidates), failed breaks, MSS, EQ marks, ER20 and the F-21 hysteresis, the NR7
   box, the engine mask, parameter validation.
2. An independent brute-force re-derivation of machine S written from the atlas 04 text (full candidate scan, slices
   for the FIX extremes) equals structure_swing on random tick data and on the data lab.
3. Data lab (needs NQ_1h / ES_5m): agreement with the research code (e7lib / e4lib: pivots, machine I, false5, the E7
   engine port, NR7 box, ER, percentrank, E4 classify; all 0 mismatches), causality (a prefix run equals the full
   run's prefix on every output column), --skip restarts the state, the CLI outputs and sidecar.
4. PineTS (needs node + the harness): tests/fixtures/s5_probe.pine, an ARCH-written Pine twin, equals the reference
   on all 27 plots (NQ 1h; ES 5m --bars 8000 = the G4 selection; BTC 1h --bars 3000 --skip 500), and three negative
   controls fail as predicted: ta.pivothigh/ta.pivotlow pivots (PineTS: newest wins), pivots registered before the
   break test (visibility "same"), and an unmasked ta.percentrank (PineTS values from bar 500).
Groups 3-4 are skipped, with a reason, when a data file, node or the harness is missing.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
sys.path.insert(0, REF)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import compare_pinets as cp  # noqa: E402
import ref_s5_structure as s5  # noqa: E402
import refcommon as rc  # noqa: E402

NAN = float("nan")
NODE = shutil.which("node")
PROBE = os.path.join(HERE, "fixtures", "s5_probe.pine")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))
E7_OK = os.path.isfile(os.path.join(s5.E7_DIR, "e7lib.py")) and os.path.isfile(os.path.join(s5.E4_DIR, "e4lib.py"))


def has_data(*ids: str) -> bool:
    return all(os.path.isfile(os.path.join(rc.DATA_DIR, f"{i}.csv.gz")) for i in ids)


def same(a, b) -> bool:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(np.all((a == b) | (np.isnan(a) & np.isnan(b))))


def frame(h, l, c=None, o=None, t0=1_700_000_000_000, step=3_600_000) -> pd.DataFrame:
    h = np.asarray(h, float)
    l = np.asarray(l, float)
    c = (h + l) / 2 if c is None else np.asarray(c, float)
    o = c if o is None else np.asarray(o, float)
    return pd.DataFrame({"time": t0 + step * np.arange(len(h), dtype=np.int64), "open": o, "high": h, "low": l,
                         "close": c, "volume": np.ones(len(h))})


def random_ticks(n, seed, tick=0.25, scale=4):
    """A tick-grid random walk with many equal highs/lows (ties are the point)."""
    rng = np.random.default_rng(seed)
    c = 1000 + tick * np.cumsum(rng.integers(-scale, scale + 1, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + tick * rng.integers(0, 3, n)
    l = np.minimum(o, c) - tick * rng.integers(0, 3, n)
    return o, h, l, c


def piv_at(n, highs=(), lows=()):
    """A pivots_f08-shaped dict with registrations given as (confirmation bar, pivot bar)."""
    d = {"ph_bar": np.full(n, -1, np.int64), "pl_bar": np.full(n, -1, np.int64)}
    for t, i in highs:
        d["ph_bar"][t] = i
    for t, i in lows:
        d["pl_bar"][t] = i
    return d


# =====================================================================================================
# 1. fixtures
# =====================================================================================================
class TestPivots(unittest.TestCase):
    def test_leftmost_wins_and_stamping(self):
        #        0  1  2  3  4  5  6  7  8
        h = [1, 2, 3, 5, 5, 4, 3, 2, 1]
        l = [0] * 9
        pv = s5.pivots_f08(h, l, 3)
        # bar 3 (5) > max(1,2,3) and >= max(5,4,3): pivot, confirmed at 6; bar 4 (5) is not (left 5 is not < 5)
        self.assertEqual(np.flatnonzero(pv["ph_bar"] >= 0).tolist(), [6])
        self.assertEqual(int(pv["ph_bar"][6]), 3)
        self.assertEqual(pv["ph"][6], 5.0)
        self.assertEqual(int(pv["ph_tieR"][6]), 1)            # one equal right-window bar: a tie case
        # newest wins (triage) would pick bar 4, confirmed at 7
        self.assertEqual(np.flatnonzero(~np.isnan(pv["ph_nw"])).tolist(), [7])

    def test_strict_left_and_lows_mirror(self):
        h = [9] * 9
        l = [5, 4, 3, 1, 2, 1, 3, 4, 5]
        pv = s5.pivots_f08(h, l, 3)
        # bar 3 (1) < min(5,4,3) and <= min(2,1,3): pivot at 6. Bar 5 (1) is not (left min 1 not > 1)
        self.assertEqual(np.flatnonzero(pv["pl_bar"] >= 0).tolist(), [6])
        self.assertEqual(pv["pl"][6], 1.0)
        self.assertTrue(np.isnan(pv["ph"]).all())              # flat highs: never strictly above the left

    def test_first_confirmation_at_2p_and_short_series(self):
        for p in (3, 5):
            h = np.r_[np.arange(p, dtype=float), 100.0, np.arange(p, dtype=float)]
            pv = s5.pivots_f08(h, np.zeros_like(h), p)
            self.assertEqual(np.flatnonzero(pv["ph_bar"] >= 0).tolist(), [2 * p])
            short = s5.pivots_f08(h[:2 * p], np.zeros(2 * p), p)
            self.assertTrue((short["ph_bar"] < 0).all())

    def test_na_window_rejects(self):
        h = [1, 2, 3, 9, 2, NAN, 1, 1, 1]
        pv = s5.pivots_f08(h, [0] * 9, 3)
        self.assertTrue((pv["ph_bar"] < 0).all())
        self.assertTrue(pv["ph_naw"][6])                        # rejected only because of the na

    def test_pine_form_equals_f08_on_tie_heavy_data(self):
        for seed in range(6):
            _, h, l, _ = random_ticks(3000, seed)
            for p in (3, 5):
                pv = s5.pivots_f08(h, l, p)
                fH, fL = s5.pivots_pine_form(h, l, p)
                self.assertTrue(np.array_equal(fH, pv["ph_bar"] >= 0))
                self.assertTrue(np.array_equal(fL, pv["pl_bar"] >= 0))
                # independent loop of the F-08 text
                exp = np.zeros(len(h), bool)
                for i in range(p, len(h) - p):
                    if h[i] > max(h[i - p:i]) and h[i] >= max(h[i + 1:i + p + 1]):
                        exp[i + p] = True
                self.assertTrue(np.array_equal(exp, pv["ph_bar"] >= 0))
                self.assertGreater(int((pv["ph_tieR"] > 0).sum()), 0)    # the data does exercise ties

    def test_tv9_rounding_decides_near_equal_highs(self):
        h = [1, 2, 3, 5.0, 5.0 + 4e-10, 4, 3, 2, 1]
        raw = s5.pivots_f08(h, [0] * 9, 3, compare="raw")
        tv9 = s5.pivots_f08(h, [0] * 9, 3, compare="tv9")
        self.assertEqual(np.flatnonzero(raw["ph_bar"] >= 0).tolist(), [7])    # raw: bar 4 is higher
        self.assertEqual(np.flatnonzero(tv9["ph_bar"] >= 0).tolist(), [6])    # nine digits: equal, leftmost wins


class TestInternalMachine(unittest.TestCase):
    def test_labels_consumption_and_visibility(self):
        n = 12
        c = np.array([10, 10, 10, 10, 12, 12, 12, 9, 9, 13, 13, 8], float)
        h, l = c + 0.5, c - 0.5
        # swing high 11 (pivot bar 1) registered at bar 3; swing low 9.5 registered at bar 5; high 11.5 at bar 8
        piv = piv_at(n, highs=[(3, 1), (8, 2)], lows=[(5, 3)])
        h[1], l[3], h[2] = 11.0, 9.5, 11.5
        m = s5.structure_internal(h, l, c, piv)
        self.assertEqual(m["brk"][4], 1)                        # first break: C 12 > 11 (registered at 3, used from 4)
        self.assertEqual(m["lvl"][4], 11.0)
        self.assertEqual(m["brk"][5:7].tolist(), [0, 0])        # consumed: no second break of the same reference
        self.assertEqual(m["brk"][7], -3)                       # C 9 < 9.5: CHoCH against +1
        self.assertEqual(m["brk"][9], 3)                        # C 13 > 11.5 (registered at 8): CHoCH back
        self.assertEqual(m["brk"][11], 0)                       # the low was consumed at 7; no new low registered
        self.assertEqual(m["st"].tolist(), [0, 0, 0, 0, 1, 1, 1, -1, -1, 1, 1, 1])

    def test_pivot_confirmed_at_t_is_not_a_reference_at_t(self):
        n = 6
        c = np.array([1, 1, 1, 1, 5, 5], float)
        h, l = c.copy(), c.copy()
        h[0] = 3.0
        piv = piv_at(n, highs=[(4, 0)])
        prev = s5.structure_internal(h, l, c, piv, visibility="prev")
        same = s5.structure_internal(h, l, c, piv, visibility="same")
        self.assertEqual(prev["brk"].tolist(), [0, 0, 0, 0, 0, 1])     # from t + 1 (E7 S5 "conf <= t - 1")
        self.assertEqual(same["brk"].tolist(), [0, 0, 0, 0, 1, 0])

    def test_close_equal_is_no_break_and_ambiguous_skipped(self):
        n = 6
        c = np.array([5, 5, 5, 7, 5, 5], float)
        h, l = np.array([7, 9, 9, 9, 9, 9], float), np.array([3, 1, 1, 1, 1, 1], float)
        piv = piv_at(n, highs=[(1, 0)], lows=[(1, 0)])
        m = s5.structure_internal(h, l, c, piv)
        self.assertEqual(m["brk"][3], 0)                        # C 7 == refH 7
        self.assertTrue(m["closeTie"][3])
        # one bar closing above the high and below the low is impossible; use two references on the same side test
        c2 = np.array([5, 5, 8, 5, 5, 5], float)
        h2, l2 = np.array([7, 9, 9, 9, 9, 9], float), np.array([9, 1, 1, 1, 1, 1], float)
        m2 = s5.structure_internal(h2, l2, c2, piv_at(n, highs=[(1, 0)], lows=[(1, 0)]))
        self.assertTrue(m2["amb"][2])                           # 8 > 7 and 8 < 9: skipped, nothing consumed
        self.assertEqual(int(m2["brk"][2]), 0)
        self.assertEqual(m2["refH"][3], 7.0)

    def test_engine_mask_gates_registration(self):
        n = 6
        c = np.array([1, 1, 1, 1, 5, 5], float)
        h, l = c.copy(), c.copy()
        h[0] = 3.0
        run = np.array([1, 1, 1, 0, 1, 1], bool)                 # the confirmation bar 3 is not an engine bar
        m = s5.structure_internal(h, l, c, piv_at(n, highs=[(3, 0)]), run=run)
        self.assertEqual(int(np.abs(m["brk"]).sum()), 0)


class TestSwingMachine(unittest.TestCase):
    def build(self):
        """Hand path: SH 110 (pivot 2) -> INIT up at 6; SH 120 (pivot 8) and SH 118 (pivot 11) -> BOS against the
        HIGHEST candidate (120), not the latest (118); then CHoCH down through P_L."""
        n = 20
        h = np.full(n, 100.0)
        l = np.full(n, 95.0)
        c = np.full(n, 98.0)
        h[2] = 110.0
        l[4] = 90.0                                              # the pullback low after the pivot
        c[6], h[6] = 111.0, 112.0                                # close above 110: INIT up
        h[7] = 115.0                                             # a wick probe (W_H max rule)
        h[8], h[11] = 120.0, 118.0
        l[9] = 93.0
        c[14], h[14] = 119.0, 119.5                              # above 118 (latest) but not 120 (highest): no BOS
        c[15], h[15] = 121.0, 122.0                              # BOS through 120
        c[18], l[18] = 92.0, 91.0                                # below P_L = min low since bar 8 = 93: CHoCH
        piv = piv_at(n, highs=[(4, 2), (10, 8), (13, 11)])
        return h, l, c, piv

    def test_init_bos_reference_fix_and_choch(self):
        h, l, c, piv = self.build()
        S = s5.structure_swing(h, l, c, piv)
        ev = {int(t): int(S["brk"][t]) for t in np.flatnonzero(S["brk"])}
        self.assertEqual(ev, {6: 1, 15: 2, 18: -3})
        self.assertEqual(S["lvl"][6], 110.0)
        self.assertEqual(S["lvl"][15], 120.0)                    # leg-extreme reference (atlas 04 defect B fixed)
        self.assertEqual(S["protL"][6], 90.0)                    # FIX: min low over [bar 2, 6]
        self.assertEqual(S["weakH"][6], 112.0)
        self.assertEqual(S["weakH"][7], 115.0)                   # W_H <- max(W_H, H_t)
        self.assertEqual(S["protL"][15], 93.0)                   # FIX: min low over [bar 8, 15]
        self.assertEqual(S["weakH"][15], 122.0)
        self.assertEqual(S["lvl"][18], 93.0)                     # CHoCH level = P_L
        self.assertEqual(S["protH"][18], 122.0)                  # P_H <- W_H
        self.assertEqual(S["weakL"][18], 91.0)                   # W_L <- L_t
        self.assertTrue(np.isnan(S["protH"][15]) and np.isnan(S["protL"][18]))
        self.assertEqual(S["st"][5], 0)
        self.assertEqual(S["lookback"][6], 4)
        self.assertEqual(S["lookback"][15], 7)

    def test_wh_rule_max_vs_bar(self):
        n = 10
        h = np.full(n, 100.0)
        l = np.full(n, 95.0)
        c = np.full(n, 98.0)
        h[1] = 105.0
        h[3] = 109.0                                             # wick probe above the reference before the break
        c[6], h[6] = 106.0, 107.0
        piv = piv_at(n, highs=[(2, 1)])
        mx = s5.structure_swing(h, l, c, piv, wh_rule="max")
        bar = s5.structure_swing(h, l, c, piv, wh_rule="bar")
        self.assertEqual(mx["weakH"][6], 109.0)
        self.assertEqual(bar["weakH"][6], 107.0)

    def test_earliest_wins_on_equal_candidates(self):
        n = 16
        h = np.full(n, 100.0)
        l = np.full(n, 95.0)
        c = np.full(n, 98.0)
        h[1] = 102.0
        c[3] = 103.0                                             # INIT at 3 (tb = 3)
        h[5], h[9] = 110.0, 110.0                                # two equal swing highs of the leg
        l[6], l[10] = 90.0, 92.0
        c[13] = 111.0
        piv = piv_at(n, highs=[(2, 1), (7, 5), (11, 9)])
        S = s5.structure_swing(h, l, c, piv)
        self.assertEqual(int(S["brk"][13]), 2)
        self.assertEqual(S["protL"][13], 90.0)                   # reference = bar 5 (earliest): min over [5, 13]
        self.assertTrue(S["refTie"][13])                         # bar 9 would give 92: a counted tie case


def brute_swing(h, l, c, p, run, wh_max=True):
    """Machine S from the atlas 04 text, coded independently of structure_swing: pivots by loops, a full list of
    registered swings rescanned every bar, FIX extremes by slices. Visibility t - 1, raw comparisons."""
    n = len(c)
    hi_at, lo_at = {}, {}
    for i in range(p, n - p):
        if h[i] > max(h[i - p:i]) and h[i] >= max(h[i + 1:i + p + 1]):
            hi_at[i + p] = i
        if l[i] < min(l[i - p:i]) and l[i] <= min(l[i + 1:i + p + 1]):
            lo_at[i + p] = i
    SH, SL = [], []
    b, PH, PL, WH, WL, tb, ts = 0, NAN, NAN, NAN, NAN, -1, -1
    brk, st = np.zeros(n, int), np.zeros(n, int)
    pH, pL = np.full(n, NAN), np.full(n, NAN)
    for t in range(n):
        if run[t]:
            if b == 1:
                WH = max(WH, h[t])
            if b == -1:
                WL = min(WL, l[t])
            if b == 0:
                RH = SH[-1] if SH else None
                RL = SL[-1] if SL else None
            else:
                ch = [j for j in SH if j >= tb]
                cl = [j for j in SL if j >= ts]
                RH = min(ch, key=lambda j: (-h[j], j)) if (b == 1 and ch) else None
                RL = min(cl, key=lambda j: (l[j], j)) if (b == -1 and cl) else None
            upB = RH is not None and c[t] > h[RH]
            dnB = RL is not None and c[t] < l[RL]
            up = upB or (b == -1 and PH == PH and c[t] > PH)
            dn = dnB or (b == 1 and PL == PL and c[t] < PL)
            if up and not dn:
                if upB:
                    brk[t] = 1 if b == 0 else 2
                    PL, WH = min(l[RH:t + 1]), (max(h[RH:t + 1]) if wh_max else h[t])
                else:
                    brk[t] = 3
                    PL, WH = WL, h[t]
                b, tb = 1, t
            elif dn and not up:
                if dnB:
                    brk[t] = -1 if b == 0 else -2
                    PH, WL = max(h[RL:t + 1]), (min(l[RL:t + 1]) if wh_max else l[t])
                else:
                    brk[t] = -3
                    PH, WL = WH, l[t]
                b, ts = -1, t
            if t in hi_at:
                SH.append(hi_at[t])
            if t in lo_at:
                SL.append(lo_at[t])
        st[t] = b
        if b == 1:
            pL[t] = PL
        if b == -1:
            pH[t] = PH
    return brk, st, pH, pL


class TestSwingBruteForce(unittest.TestCase):
    def test_random_tick_data(self):
        for seed in range(4):
            _, h, l, c = random_ticks(2500, 100 + seed)
            run = np.ones(len(c), bool)
            run[:13] = False
            for p in (3, 5):
                S = s5.structure_swing(h, l, c, s5.pivots_f08(h, l, p, "raw"), run=run, compare="raw")
                brk, st, pH, pL = brute_swing(h, l, c, p, run)
                self.assertTrue(np.array_equal(brk, S["brk"]), (seed, p))
                self.assertTrue(np.array_equal(st, S["st"]))
                self.assertTrue(same(pH, S["protH"]) and same(pL, S["protL"]))
                self.assertGreater(int((S["brk"] != 0).sum()), 20)

    @unittest.skipUnless(has_data("NQ_1h"), "NQ_1h.csv.gz not available")
    def test_nq_1h(self):
        df = rc.load("NQ_1h")
        h, l, c = (df[k].to_numpy(float) for k in ("high", "low", "close"))
        run = s5.engine_mask(df)
        S = s5.structure_swing(h, l, c, s5.pivots_f08(h, l, 5), run=run)
        brk, st, pH, pL = brute_swing(h, l, c, 5, run)
        self.assertTrue(np.array_equal(brk, S["brk"]) and np.array_equal(st, S["st"]))
        self.assertTrue(same(pH, S["protH"]) and same(pL, S["protL"]))


class TestReasonCodes(unittest.TestCase):
    def test_failed_break_strict_and_e7_tie(self):
        n = 10
        c = np.array([0, 0, 11, 11, 10, 11, 9, 0, 0, 0], float)
        brk = np.zeros(n, np.int8)
        brk[2] = 1
        lvl = np.full(n, NAN)
        lvl[2] = 10.0
        st = s5.failed_breaks(c, brk, lvl)
        e7 = s5.failed_breaks(c, brk, lvl, tie="e7")
        self.assertEqual(np.flatnonzero(st["fb"]).tolist(), [6])        # 9 < 10 at t_b + 4; 10 == 10 is "at", not through
        self.assertEqual(np.flatnonzero(e7["fb"]).tolist(), [4])        # e7lib.false_ext counts <=
        self.assertEqual(st["ties_at_level"], 1)
        late = c.copy()
        late[4:8] = 11
        late[8] = 9                                                     # t_b + 6: outside the 5-bar window
        self.assertEqual(int(s5.failed_breaks(late, brk, lvl)["fb"].sum()), 0)

    def test_mss_raid_then_close_through_within_8(self):
        n = 20
        h = np.full(n, 100.0)
        l = np.full(n, 95.0)
        c = np.full(n, 98.0)
        raid = piv_at(n, highs=[(6, 1)])                    # swing (5) high 105 at bar 1, registered at 6
        h[1] = 105.0
        lev = piv_at(n, lows=[(8, 5)])                      # internal (3) low 94 at bar 5, registered at 8
        l[5] = 94.0
        h[10] = 106.0                                       # raid at 10 (105 swept)
        c[17] = 93.0                                        # close < 94 at 10 + 7: bearish MSS
        m = s5.mss_events(h, l, c, raid, lev)
        self.assertEqual(np.flatnonzero(m["mss"]).tolist(), [17])
        self.assertEqual(int(m["mss"][17]), 2)
        self.assertTrue(m["raidUp"][10])
        c2 = c.copy()
        c2[17] = 98.0
        c2[19] = 93.0                                       # 10 + 9: too late
        self.assertEqual(int(s5.mss_events(h, l, c2, raid, lev)["mss"].sum()), 0)
        h3 = h.copy()
        h3[10] = 105.0                                      # equal is not a raid (trade-through is strict)
        self.assertFalse(s5.mss_events(h3, l, c, raid, lev)["raidUp"].any())

    def test_eq_marks_tolerance_and_labels(self):
        n = 30
        A = np.full(n, 10.0)
        h = np.full(n, 50.0)
        h[2], h[10], h[20] = 100.0, 101.0, 103.0
        piv = piv_at(n, highs=[(7, 2), (15, 10), (25, 20)])
        e = s5.eq_marks(piv, h, np.zeros(n), A)
        self.assertEqual(int(e["eq"][15]), 1)               # |101 - 100| = 1 <= 0.10 * 10
        self.assertEqual(e["labH"][15], 0.0)
        self.assertEqual(int(e["eq"][25]), 0)               # |103 - 101| = 2 > 1: HH
        self.assertEqual(e["labH"][25], 1.0)
        self.assertTrue(np.isnan(e["labH"][7]))             # the first swing has no predecessor


class TestTrend(unittest.TestCase):
    def test_er20_by_hand(self):
        c = np.r_[np.zeros(1), np.arange(1, 21, dtype=float), [19.0]]
        er = s5.er20(c)
        self.assertTrue(np.isnan(er[:20]).all())
        self.assertEqual(er[20], 1.0)                       # 20 up-steps of 1
        self.assertAlmostEqual(er[21], 18.0 / 20.0, places=15)   # |19 - 1| / (19 + 1)
        flat = s5.er20(np.full(30, 5.0))
        self.assertEqual(flat[25], 0.0)                     # 0 when the denominator is 0

    def test_f21_hysteresis_and_dwell(self):
        x = np.array([NAN, 50, 80, 80, 80, 80, 80, 80, 65, 59, 59, 59, 59, 59, 59, 20, 20, 20, 20, 20, 20, 35, 41],
                     float)
        st, dw = s5.trend_state(x)
        self.assertTrue(np.isnan(st[0]))
        self.assertEqual(st[1], 0)                           # first valid 50: TRANSITION, dwell 0
        self.assertEqual(st[2:7].tolist(), [0] * 5)          # dwell 1..5: no transition evaluated
        self.assertEqual(st[7], 1)                           # dwell reached 5: 80 > 70 -> TREND
        self.assertEqual(st[8], 1)                           # 65: no exit (exit < 60) - and dwell holds anyway
        self.assertEqual(st[13], 0)                          # 59 < 60 once the dwell is over
        self.assertEqual(st[19], -1)                         # 20 < 30 after the dwell
        self.assertEqual(st[21], -1)                         # 35: not > 40
        self.assertEqual(st[22], -1)                         # 41 > 40, but the dwell counter is 3 < 5: held
        st2, dw2 = s5.trend_state(np.r_[x[:22], [41, 41, 41, 41]])     # bars 22-25
        self.assertEqual(dw2[19:25].tolist(), [0, 1, 2, 3, 4, 5])
        self.assertEqual(st2[24], -1)                        # minimum completed run D + 1 = 6 bars (19-24)
        self.assertEqual(st2[25], 0)                         # first evaluation: 41 > 40 -> TRANSITION

    def test_tie_rules_at_70(self):
        x = np.array([50, 50, 50, 50, 50, 50, 70, 70], float)
        arch, _ = s5.trend_state(x, ties="arch")
        e4, _ = s5.trend_state(x, ties="e4")
        self.assertEqual(arch[-1], 0)                        # F-21: enter > 70
        self.assertEqual(e4[-1], 1)                          # e4lib.classify: >= 70

    def test_na_holds(self):
        st, dw = s5.trend_state(np.array([80, 80, NAN, 80], float))
        self.assertEqual(dw.tolist(), [0, 1, 1, 2])


class TestNR7Box(unittest.TestCase):
    def test_start_extend_freeze_break(self):
        n = 40
        r = 20.0 + 0.5 * np.arange(n)                         # strictly widening ranges: no NR7 except bar 12
        h, l = 100.0 + r / 2, 100.0 - r / 2
        h[12], l[12] = 101.0, 99.0                           # NR7 at 12 -> box over bars 3..12
        c = np.full(n, 100.0)
        c[30] = 200.0                                        # close above the box: break
        bx = s5.nr7_box(h, l, c)
        self.assertEqual(np.flatnonzero(bx["nr7"]).tolist(), [12])
        self.assertEqual(np.flatnonzero(bx["boxEv"]).tolist(), [12, 30])
        self.assertEqual(int(bx["boxEv"][12]), 1)
        self.assertEqual((bx["boxTop"][12], bx["boxBot"][12]), (h[11], l[11]))    # [min L, max H] of bars 3..12
        self.assertEqual((bx["boxTop"][19], bx["boxBot"][19]), (h[19], l[19]))    # extends while 19 - 12 <= 7
        self.assertEqual((bx["boxTop"][25], bx["boxBot"][25]), (h[19], l[19]))    # froze at bar 20
        self.assertEqual(int(bx["boxEv"][30]), 2)
        self.assertTrue(np.isnan(bx["boxTop"][30]))
        c2 = np.full(n, 100.0)
        bx2 = s5.nr7_box(h, l, c2, life=10)
        self.assertEqual(int(bx2["boxEv"][22]), 3)                                # t - t0 >= life: expiry

    def test_nine_digit_compare_decides_nr7(self):
        # BTC 1h 2012 bars 1406 and 1412 (verification 2026-12-06): 5.06 - 5.03 = 0.02999999999999936 and
        # 5.04 - 5.01 = 0.03000000000000025. Raw doubles: bar 12 is no NR7; rounded to nine digits (TYPE 414) the
        # ranges are equal and it is one. compute() must report the decision in its tie counters.
        n = 30
        h = np.full(n, 5.30)
        l = np.full(n, 5.00)                                     # range 0.30 everywhere else
        h[6], l[6] = 5.06, 5.03
        h[12], l[12] = 5.04, 5.01
        self.assertLess(h[6] - l[6], h[12] - l[12])
        c = np.full(n, 5.15)
        tv9 = s5.nr7_box(h, l, c, compare="tv9")
        raw = s5.nr7_box(h, l, c, compare="raw")
        self.assertTrue(bool(tv9["nr7"][12]))
        self.assertFalse(bool(raw["nr7"][12]))
        _, diag = s5.compute(frame(h, l, c))
        self.assertGreaterEqual(diag["nr7_box"]["tie_sensitive_tv9_vs_raw"]["nr7_bars"], 1)


class TestEngineAndParams(unittest.TestCase):
    def test_dataok_starts_at_13(self):
        _, h, l, c = random_ticks(60, 7)
        df = frame(h, l, c)
        run = s5.engine_mask(df)
        self.assertEqual(int(np.argmax(run)), 13)
        self.assertTrue(run[13:].all())
        self.assertTrue(s5.engine_mask(df, engine="all").all())

    def test_params_validation(self):
        with self.assertRaises(ValueError):
            s5._params({"nope": 1})
        with self.assertRaises(ValueError):
            s5._params({"swing_p": 4})
        with self.assertRaises(ValueError):
            s5._params({"fb_tie": "loose"})

    def test_compute_columns(self):
        o, h, l, c = random_ticks(900, 11)
        out, diag = s5.compute(frame(h, l, c, o))
        for col in s5.EXACT + ["time", "erPct", "er20", "atr14"]:
            self.assertIn(col, out.columns)
        for _, col in s5.PLOT_MAP + s5.OPTIONAL_PLOT_MAP:
            self.assertIn(col, out.columns)
        self.assertEqual(diag["engine_first_bar"], 13)
        self.assertEqual(diag["pivots3"]["pine_form_mismatch_bars"], 0)


# =====================================================================================================
# 3. data lab
# =====================================================================================================
@unittest.skipUnless(has_data("NQ_1h", "ES_5m"), "data lab files NQ_1h / ES_5m not available")
class TestDataLab(unittest.TestCase):
    @unittest.skipUnless(E7_OK, "E7/E4 research code not available")
    def test_research_code_agreement(self):
        for src in ("NQ_1h", "ES_5m"):
            r = s5.e7check(rc.load(src), "raw")
            for p in (3, 5):
                self.assertEqual(r[f"pivots{p}"]["only_e7"] + r[f"pivots{p}"]["only_ref"], 0, (src, p))
                ri = r[f"internal{p}"]
                self.assertEqual(ri["brk_mismatch_bars"] + ri["lvl_mismatch_bars"] + ri["state_mismatch_bars"]
                                 + ri["e7_protL_mismatch_bars"] + ri["e7_protH_mismatch_bars"], 0, (src, p))
                self.assertEqual(r[f"failed_break{p}"]["event_mismatch"], 0)
                ee = r[f"e7_engine_swing{p}"]
                self.assertEqual(ee["port_event_mismatch"] + ee["port_state_mismatch"], 0)
            b = r["nr7_box"]
            self.assertEqual(b["nr7_mismatch_bars"] + b["start_mismatch"] + b["break_mismatch"] + b["top0_mismatch"]
                             + b["topb_mismatch"] + b["botb_mismatch"], 0)
            self.assertEqual(b["expired_e7"], b["expired_ref"])
            t = r["trend"]
            self.assertEqual(t["er_mismatch_bars"] + t["pct_vs_e7_percentrank_mismatch_bars"]
                             + t["state_e4ties_vs_e4_classify_mismatch_bars"], 0)

    def test_causal_prefix(self):
        full, _ = s5.compute(rc.load("NQ_1h"))
        for k in (700, 2345):
            part, _ = s5.compute(rc.load("NQ_1h", bars=k))
            for col in part.columns:
                self.assertTrue(same(part[col].to_numpy(float), full[col].to_numpy(float)[:k]), (k, col))

    def test_skip_restarts_the_state(self):
        a, da = s5.compute(rc.load("ES_5m", bars=3000, skip=1000))
        self.assertEqual(len(a), 2000)
        self.assertEqual(da["engine_first_bar"], 13)                     # the chart starts at the skip row
        self.assertTrue(np.isnan(a["erPct"].to_numpy()[:520]).all())
        self.assertEqual(int(a["sStr"].iloc[0]), 0)

    def test_cli_outputs_and_sidecar(self):
        tmp = tempfile.mkdtemp(prefix="ref_s5_cli_")
        try:
            out = os.path.join(tmp, "x.csv.gz")
            self.assertEqual(s5.main(["--data", "NQ_1h", "--bars", "1500", "--out", out, "--quiet"]), 0)
            with open(os.path.join(tmp, "x.meta.json")) as f:
                meta = json.load(f)
            with open(os.path.join(tmp, "x.summary.json")) as f:
                summ = json.load(f)
            self.assertEqual(meta["inputs"][0]["sha256"], rc.sha256_file(rc.data_path("NQ_1h")))
            self.assertEqual(meta["gated_columns"], s5.GATED)
            self.assertEqual(meta["step"], "S5")
            self.assertEqual(summ["rows"], 1500)
            self.assertEqual(summ["tf_ms"], 3_600_000)
            self.assertIn("swing5", summ)
            df = pd.read_csv(out)
            self.assertEqual(len(df), 1500)
            import contextlib
            import io
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                s5.main(["--data", "NQ_1h", "--last", "10", "--skip", "3", "--out", out, "--quiet"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# =====================================================================================================
# 4. PineTS
# =====================================================================================================
PROBE_MAP = s5.PLOT_MAP + s5.OPTIONAL_PLOT_MAP + [("S5 labH5", "labH5"), ("S5 labL5", "labL5"),
                                                  ("S5 boxEv", "boxEv"), ("S5 er20", "er20"), ("S5 dataOK", "dataOK")]
PROBE_EXACT = [c for _, c in PROBE_MAP if c != "er20"]


def run_probe(tmp, data_id, tf, symbol, bars=None, skip=None, script=PROBE, tag=""):
    js = os.path.join(tmp, f"{data_id}{tag}.json")
    cmd = [NODE, rc.RUN_PINETS, "--script", script, "--data", rc.data_path(data_id), "--tf", tf, "--symbol", symbol,
           "--out", js, "--quiet"]
    if bars:
        cmd += ["--bars", str(bars)]
    if skip:
        cmd += ["--skip", str(skip)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError(f"run_pinets.mjs failed: {r.stderr}")
    ref = os.path.join(tmp, f"ref_{data_id}_{bars}_{skip}.csv.gz")
    if not os.path.isfile(ref):
        d = rc.load(data_id, bars=bars, skip=skip)
        out, _ = s5.compute(d)
        rc.write_outputs(out, ref, {"input": d.attrs["input"], "warmup": {}})
    return js, ref


def variant(tmp, name, edits):
    with open(PROBE) as f:
        src = f.read()
    for a, b in edits:
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    path = os.path.join(tmp, name + ".pine")
    with open(path, "w") as f:
        f.write(src)
    return path


@unittest.skipUnless(HARNESS_OK and has_data("NQ_1h", "ES_5m", "BTC_1h"), "node, the harness or data not available")
class TestPineTSProbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s5_probe_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def check(self, *args, **kw):
        js, ref = run_probe(self.tmp, *args, **kw)
        res = cp.compare(js, ref, PROBE_MAP, exact=PROBE_EXACT, warmup=0)
        self.assertTrue(res.ok, res.text())
        return res

    def test_nq_1h_every_bar(self):
        res = self.check("NQ_1h", "60", "NQ")
        self.assertEqual(sum(c.compared for c in res.columns), 6271 * len(PROBE_MAP))

    def test_es_5m_g4_selection(self):
        self.check("ES_5m", "5", "ES", bars=8000)

    def test_btc_1h_with_skip(self):
        self.check("BTC_1h", "60", "BTC", bars=3000, skip=500)

    def test_negative_control_ta_pivothigh(self):
        pine = variant(self.tmp, "pivfn", [
            ("bool  pvH5b = high[5] > hh5[6] and high[5] >= hh5", "bool  pvH5b = not na(ta.pivothigh(high, 5, 5))"),
            ("bool  pvL5b = low[5]  < ll5[6] and low[5]  <= ll5", "bool  pvL5b = not na(ta.pivotlow(low, 5, 5))")])
        js, ref = run_probe(self.tmp, "ES_5m", "5", "ES", bars=8000, script=pine, tag="_pivfn")
        res = cp.compare(js, ref, [("PARITY S5 pvH5", "pvH5"), ("PARITY S5 pvH5", "pvH5_nw"),
                                   ("PARITY S5 pvL5", "pvL5_nw")], exact=["pvH5", "pvH5_nw", "pvL5_nw"], warmup=0)
        cols = {c.column: c for c in res.columns}
        self.assertGreater(cols["pvH5"].na_mismatch, 50)            # F-08 leftmost wins differs on ES 5m ties
        self.assertTrue(cols["pvH5_nw"].ok and cols["pvL5_nw"].ok)  # PineTS ta.pivothigh = newest wins (C-23)

    def test_negative_control_visibility_same(self):
        pine = variant(self.tmp, "vis", [
            ("    bool upI = not na(rHI) and close > rHI",
             "    if pvH3b\n        rHI := high[3]\n    if pvL3b\n        rLI := low[3]\n"
             "    bool upI = not na(rHI) and close > rHI")])
        js, ref = run_probe(self.tmp, "NQ_1h", "60", "NQ", script=pine, tag="_vis")
        res = cp.compare(js, ref, [("PARITY S5 brkI3", "brkI3")], exact=["brkI3"], warmup=0)
        self.assertFalse(res.ok)
        d = s5.compute(rc.load("NQ_1h"))[1]
        self.assertEqual(res.columns[0].value_mismatch, d["internal3"]["events_differ_if_visibility_same"])

    def test_negative_control_unmasked_percentrank(self):
        pine = variant(self.tmp, "pct", [("float erPct  = na(er[500]) ? na : erPctR", "float erPct  = erPctR")])
        js, ref = run_probe(self.tmp, "NQ_1h", "60", "NQ", script=pine, tag="_pct")
        res = cp.compare(js, ref, [("PARITY S5 erPct", "erPct")], exact=["erPct"], warmup=0)
        self.assertEqual(res.columns[0].na_mismatch, 20)              # PineTS: values on bars 500-519
        self.assertTrue(cp.compare(js, ref, [("PARITY S5 erPct", "erPct")], exact=["erPct"], warmup=520).ok)


if __name__ == "__main__":
    unittest.main()
