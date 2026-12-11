"""Unit tests of sutr_structure (M03 Market Structure E4, M08 Trend Engine E8, M18 Directional Engine E11).

Every expected value is worked out by hand from ARCH (§2 principle 3, §3.1 rows 03/08/18, §4.2, §17.2, §17.4, §20.2
R-47, R-54, R-58), MATH (§0.3, F-02, F-08, F-09, F-21, F-27), REG (STR-01..07, TRD-01, HTF-03), E7 S15 (NR7 box) and
DOL T6; the comment on each test names the rule. Readings RS-1..RS-17 are the ones listed in the sutr_structure
docstring. The fixtures drive step_m03 / step_m08 bar by bar exactly as sutr_engine's E4 / E8 call sites do (one call
per engine bar); `run` is the engine-bar mask (ARCH §4.2: confirmed and dataOK). The cross-checks at the end compare the
parts SUT-R adapts (the engine state of ref_s5_structure.compute) with the Phase 5 reference on real data-lab windows,
NQ 1h and ES 5m: bit-identical.

Edge cases: warm-up (first engine bar 13; a pivot confirmed before it is never registered), na inputs (an na high in a
pivot window; dataOK false), engine gaps (a pivot confirmed on a non-engine bar), time gaps (windows are bar_index
differences, RS-5), DST (no M03/M08/M18 rule reads the clock: formT/confT are the bars' own times, checked across the
2026-03-08 US change). Session boundaries and day rolls do not enter these modules (ARCH §3.1 rows 03/08/18).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_structure.py -v
"""
import datetime as _dt
import math
import os
import sys
import unittest
from dataclasses import dataclass
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5_REF = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, HERE, P5_REF):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import ref_s5_structure as S5  # noqa: E402
import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_foundation as F  # noqa: E402
import sutr_structure as ST  # noqa: E402
import sutr_types as T  # noqa: E402

H1 = 3_600_000
NAN = float("nan")
T0 = 1_767_571_200_000          # 2026-01-05 00:00 UTC (a Monday)
DATA = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "data"))
FLAT = (100.5, 99.5, 100.0)


def candles(hlc, t0=T0, times=None):
    out = []
    prev = None
    for i, (h, l, c) in enumerate(hlc):
        t = t0 + i * H1 if times is None else times[i]
        o = c if prev is None else prev
        out.append({"open": o, "high": h, "low": l, "close": c, "volume": 1.0, "openTime": t, "closeTime": t + H1})
        prev = c
    return out


def make_ctx(hlc, extra=None, t0=T0, times=None, foundation=False):
    sc = {"symbol": "BTC", "tf": "60"}
    sc.update(extra or {})
    ctx = E.build_context(candles(hlc, t0, times), sc, True)
    mods = [("M03", ST.series_m03), ("M08", ST.series_m08)]
    if foundation:
        mods = [("M02", F.series_m02), ("M01", F.series_m01)] + mods
    for m, fn in mods:
        for k, v in fn(ctx).items():
            ctx.series[k] = v
            ctx.seriesOwner[k] = m
    return ctx


def m02(A):
    return T.M02Out(tr=A, atr14=A, atr100=A, atrE=A, lvr=0.0, uBl=A, tickVal=1.0, assetClass=0, tfGroupLe15=False)


def drive(ctx, run=None, A=1.0, m08=False):
    """The E4 (and E8) call sites of sutr_engine on every engine bar of `run` (default: every bar)."""
    run = np.ones(ctx.n, bool) if run is None else np.asarray(run, bool)
    es = T.EngineState()
    es.m03 = ST.init_m03(ctx)
    es.m08 = ST.init_m08(ctx)
    outs, outs8 = {}, {}
    for i in range(ctx.n):
        if not run[i]:
            continue
        bv = T.BarView(ctx, i)
        bo = T.BarOutputs(i=i)
        bo.m02 = m02(A if not callable(A) else A(i))
        outs[i] = ST.step_m03(ctx, es, bv, bo)
        if m08:
            outs8[i] = ST.step_m08(ctx, es, bv, bo)
    return outs, es, outs8


# Fixture A (internal machine I(3), failed breaks): flat bars 0-9, then a p = 3 swing high at bar 12 (106, confirmed
# at 15), an up break at 16, a swing low at 15 (100.8, confirmed at 18), a swing high at 16 (107, p = 3 confirmed at
# 19, p = 5 confirmed at 21), a down break at 20.
FIX_A = [FLAT] * 10 + [
    (102, 100, 101), (104, 101, 103), (106, 103, 105), (105, 102, 103), (104, 101, 102),      # 10-14
    (103, 100.8, 101), (107, 101, 106.5), (106.8, 104, 106.0), (106, 104, 105.5),              # 15-18
    (106.5, 103, 104), (104, 100, 100.5), (102, 99, 101), (101.5, 99.8, 100.5)]                # 19-22

# Fixture C (swing machine S(5), ARCH C-16): H1 = 110 at bar 15 (confirmed 20), INIT up at 21, the swing low 101 at
# bar 18, two equal swing highs 114 at bars 23 (confirmed 28) and 30 (confirmed 35) with a dip to 105.5 (bar 26)
# between them, BOS up at 36, CHoCH down at 39 through P_L, CHoCH up at 41 through P_H.
FIX_C = [FLAT] * 10 + [
    (102, 99.8, 101), (104, 100.5, 103), (106, 102, 105), (108, 104, 107), (109, 106, 108),       # 10-14
    (110, 107, 108.5), (109, 105, 106), (108, 103, 104), (107, 101, 102), (106, 101.5, 105),     # 15-19
    (109.5, 104, 109), (112, 108, 111), (113, 109, 112), (114, 110, 112.5), (113, 108, 109),     # 20-24
    (111, 106, 107), (110, 105.5, 106), (112, 107, 111), (113.5, 109, 112), (113, 110, 111),     # 25-29
    (114, 110.5, 112), (113.8, 109, 110), (112, 108, 109), (111, 107.5, 108), (112.5, 108.5, 111),  # 30-34
    (113.9, 110, 113), (115, 112, 114.5), (116, 113, 115.5), (115, 110, 111), (111, 104, 105),   # 35-39
    (108, 103, 107), (117, 106, 116.5)]                                                           # 40-41


class TestPivotSeries(unittest.TestCase):
    """MATH F-08 (leftmost wins, stamped at the confirmation bar i + p), ARCH §4.1 / §6.2 / §15 rule 5."""

    def test_fixture_a_pivots(self):
        ctx = make_ctx(FIX_A)
        s = ctx.series
        # p = 3: high 106 at bar 12 -> t = 15; low 100.8 at bar 15 -> t = 18; high 107 at bar 16 -> t = 19
        self.assertEqual(int(s["m03_pvH3Bar"][15]), 12)
        self.assertEqual(float(s["m03_pvH3"][15]), 106.0)
        self.assertEqual(int(s["m03_pvL3Bar"][18]), 15)
        self.assertEqual(float(s["m03_pvL3"][18]), 100.8)
        self.assertEqual(int(s["m03_pvH3Bar"][19]), 16)
        # p = 5: high 107 at bar 16 -> t = 21 (left 104, 106, 105, 104, 103; right 106.8, 106, 106.5, 104, 102)
        self.assertEqual(int(s["m03_pvH5Bar"][21]), 16)
        # nothing else: flat bars give no pivot (strict left test), and no other window qualifies
        self.assertEqual(sorted(np.flatnonzero(s["m03_pvH3Bar"] >= 0).tolist()), [15, 19])
        self.assertEqual(sorted(np.flatnonzero(s["m03_pvL3Bar"] >= 0).tolist()), [18])
        self.assertEqual(np.flatnonzero(s["m03_pvH5Bar"] >= 0).tolist(), [21])
        self.assertEqual(np.flatnonzero(s["m03_pvL5Bar"] >= 0).tolist(), [])

    def test_leftmost_wins_on_equal_highs(self):
        # F-08: hi_i > max(left) and hi_i >= max(right): of two equal highs 5, 5 the LEFT one is the pivot
        hlc = [(1, 0, 0.5), (2, 1, 1.5), (3, 2, 2.5), (5, 3, 4), (5, 3, 4), (2, 1, 1.5), (1, 0, 0.5), (0.5, 0, 0.2)]
        s = make_ctx(hlc).series
        self.assertEqual(int(s["m03_pvH3Bar"][6]), 3)       # bar 3 confirmed at 6
        self.assertEqual(int(s["m03_pvH3Bar"][7]), -1)      # bar 4 is not a pivot (5 > max(2, 3, 5) fails)

    def test_na_in_window_gives_no_pivot(self):
        # F-08 edge rule / MATH §0.3: an na anywhere in the 2p + 1 window -> no pivot
        hlc = [(1, 0, 0.5), (2, 1, 1.5), (3, 2, 2.5), (5, 3, 4), (4, 3, 3.5), (2, 1, 1.5), (1, 0, 0.5)]
        s = make_ctx(hlc).series
        self.assertEqual(int(s["m03_pvH3Bar"][6]), 3)
        hlc_na = list(hlc)
        hlc_na[5] = (NAN, 1, 1.5)
        s2 = make_ctx(hlc_na).series
        self.assertEqual(int(s2["m03_pvH3Bar"][6]), -1)
        self.assertTrue(math.isnan(float(s2["m03_pvH3"][6])))

    def test_series_are_causal(self):
        # ARCH §4.1 Phase A: value i depends on bars 0..i only (pivots stamped at i + p, never at i)
        ctx = make_ctx(FIX_C)
        cut = make_ctx(FIX_C[:30])
        for k in ST.M03_SERIES:
            a, b = np.asarray(ctx.series[k][:30], float), np.asarray(cut.series[k], float)
            self.assertTrue(np.array_equal(a, b, equal_nan=True), k)


class TestInternalMachine(unittest.TestCase):
    """E7 §E S5/S6 machine I(3) (BUILD_PLAN S5 brkI3/lvlI3), MATH F-09 close rule, R-54 visibility "prev"."""

    def setUp(self):
        self.ctx = make_ctx(FIX_A)
        self.o, self.es, _ = drive(self.ctx)

    def test_breaks_and_labels(self):
        o = self.o
        # bar 16: close 106.5 > refH 106 (registered at 15) -> first up break, label 1
        self.assertEqual((o[16].brkI3, o[16].lvlI3, o[16].sI3), (1, 106.0, 1))
        # bar 20: close 100.5 < refL 100.8 (registered at 18) against state +1 -> CHoCH down, -3
        self.assertEqual((o[20].brkI3, o[20].lvlI3, o[20].sI3), (-3, 100.8, -1))
        others = [i for i, x in o.items() if x.brkI3 != 0 and i not in (16, 20)]
        self.assertEqual(others, [])

    def test_failed_breaks(self):
        o = self.o
        # F-09 / RS-5: bar 17 re-closes exactly AT 106 (a tie: not a failure); bar 18 closes 105.5 < 106 -> fb 1
        self.assertEqual(o[17].fb, 0)
        self.assertEqual(o[18].fb, ST.RCB_FB_UP)
        self.assertTrue(o[18].rcBits & ST.RCB_FB_UP)
        self.assertEqual(self.es.m03.counts["fbTies"], 1)
        # bar 21: the down break of bar 20 (level 100.8) re-closes at 101 > 100.8 -> fb 2
        self.assertEqual(o[21].fb, ST.RCB_FB_DN)
        self.assertTrue(o[21].rcBits & ST.RCB_FB_DN)

    def test_pivot_events(self):
        # ARCH §3.1 row 03: pivot events at the confirmation bar; PivotEvent fields (formT = time of bar i, confT =
        # time_close of bar i + p); p = 5 events before p = 3 events (RS-3)
        ctx, o = self.ctx, self.o
        self.assertEqual(o[15].pivots, [T.PivotEvent(p=3, side=1, price=106.0, formT=int(ctx.time[12]),
                                                     confT=int(ctx.closeTime[15]), pivotBar=12, tfSec=3600)])
        self.assertEqual(o[18].pivots[0].side, -1)
        self.assertEqual(o[21].pivots, [T.PivotEvent(p=5, side=1, price=107.0, formT=int(ctx.time[16]),
                                                     confT=int(ctx.closeTime[21]), pivotBar=16, tfSec=3600)])
        self.assertIsNone(o[21].pivots[0].row)

    def test_visibility_prev(self):
        # R-54 "prev": a pivot confirmed at t is a reference from t + 1. Old refH 103 (bar 11, confirmed 14); a new
        # swing high 106 (bar 15) confirms at 18, where the close 104 > 103 breaks the OLD reference.
        hlc = [FLAT] * 10 + [(101, 100, 100.5), (103, 100.5, 102), (102, 101, 101.5), (101.8, 100.8, 101),
                             (102.5, 100.9, 102), (106, 102, 102.8), (104, 101.5, 102), (103.5, 101, 102.5),
                             (105, 102, 104)]
        ctx = make_ctx(hlc)
        self.assertEqual(int(ctx.series["m03_pvH3Bar"][14]), 11)
        self.assertEqual(int(ctx.series["m03_pvH3Bar"][18]), 15)
        o, es, _ = drive(ctx)
        self.assertEqual((o[18].brkI3, o[18].lvlI3), (1, 103.0))
        self.assertEqual(es.m03.iRefH, 15)              # the new pivot is the reference from bar 19
        # the "same" reading (not ARCH's) would register 106 first and see no break: the reading matters here
        pv = S5.pivots_f08(ctx.high, ctx.low, 3)
        same = S5.structure_internal(ctx.high, ctx.low, ctx.close, pv, visibility="same")
        self.assertEqual(int(same["brk"][18]), 0)

    def test_time_gap_does_not_change_windows(self):
        # RS-5: windows are bar_index differences; a 48 h hole between bars 16 and 17 changes nothing
        times = [T0 + i * H1 + (48 * H1 if i >= 17 else 0) for i in range(len(FIX_A))]
        o2, _, _ = drive(make_ctx(FIX_A, times=times))
        for i in self.o:
            self.assertEqual((self.o[i].brkI3, self.o[i].fb, self.o[i].rcBits), (o2[i].brkI3, o2[i].fb, o2[i].rcBits))

    def test_dst_change_times_verbatim(self):
        # no M03 rule reads the clock: across the US DST start (2026-03-08 07:00 UTC) formT / confT are the bars' own
        t0 = int(_dt.datetime(2026, 3, 8, 0, 0, tzinfo=ZoneInfo("UTC")).timestamp() * 1000)
        ctx = make_ctx(FIX_A, t0=t0)
        o, _, _ = drive(ctx)
        self.assertEqual(o[15].pivots[0].formT, t0 + 12 * H1)
        self.assertEqual(o[15].pivots[0].confT, t0 + 16 * H1)
        self.assertEqual(o[16].brkI3, 1)


class TestSwingMachine(unittest.TestCase):
    """ARCH C-16 corrected machine S(5) (MATH F-09; KB04 FIX rule, leg-extreme reference, [R10] W_H; R-54 earliest
    R^H), M03Out.sStr / protH / protL / bos / choch (RS-4)."""

    @classmethod
    def setUpClass(cls):
        cls.ctx = make_ctx(FIX_C)
        cls.o, cls.es, _ = drive(cls.ctx)

    def test_init_up(self):
        x = self.o[21]
        # close 111 > R^H 110 (b = 0: the latest swing high). FIX: P_L = min low over [15, 21] = 101 (bar 18);
        # W_H = max high over [15, 21] = 112
        self.assertEqual((x.brkS5, x.lvlS5, x.sStr, x.bos, x.choch), (1, 110.0, 1, 1, 0))
        self.assertEqual((x.protL, x.weakH), (101.0, 112.0))
        self.assertTrue(math.isnan(x.protH) and math.isnan(x.weakL))
        for i in range(13, 21):
            self.assertEqual(self.o[i].sStr, 0)
            self.assertTrue(math.isnan(self.o[i].protL) and math.isnan(self.o[i].protH))

    def test_bos_earliest_reference(self):
        x = self.o[36]
        # candidates 114 (bar 23) and 114 (bar 30): the earliest wins; P_L = min low over [23, 36] = 105.5 (the dip
        # at bar 26; the latest candidate would give 107.5); W_H = max high over [23, 36] = 115
        self.assertEqual((x.brkS5, x.lvlS5, x.sStr, x.bos), (2, 114.0, 1, 1))
        self.assertEqual((x.protL, x.weakH), (105.5, 115.0))
        self.assertEqual(self.o[37].weakH, 116.0)       # W_H <- max(W_H, high) while b = +1
        self.assertEqual(self.o[35].protL, 101.0)      # protL between the INIT and the BOS

    def test_choch_down_and_up(self):
        x = self.o[39]
        # close 105 < P_L 105.5 with b = +1 -> CHoCH down; P_H = W_H = 116; W_L = low 104
        self.assertEqual((x.brkS5, x.lvlS5, x.sStr, x.choch, x.bos), (-3, 105.5, -1, -1, 0))
        self.assertEqual((x.protH, x.weakL), (116.0, 104.0))
        self.assertTrue(math.isnan(x.protL))
        self.assertEqual(self.o[40].weakL, 103.0)
        y = self.o[41]
        # close 116.5 > P_H 116 with b = -1 -> CHoCH up; P_L = W_L = 103; W_H = high 117
        self.assertEqual((y.brkS5, y.lvlS5, y.sStr, y.choch), (3, 116.0, 1, 1))
        self.assertEqual((y.protL, y.weakH), (103.0, 117.0))

    def test_failed_breaks_s5(self):
        o = self.o
        # F-09 on the S(5) breaks (extra fbS5): INIT 110 fails at 24 (close 109); BOS 114 at 38 (111); CHoCH down
        # 105.5 at 40 (107 > 105.5)
        self.assertEqual({i: x.fbS5 for i, x in o.items() if x.fbS5}, {24: 1, 38: 1, 40: 2})

    def test_eq_marks(self):
        o = self.o
        # F-09 / RS-16, A = 1: 114 vs 110 -> HH; 114 vs 114 -> EQH (bit 1, rcBits EQH); lows 101 (first: no label),
        # 105.5 vs 101 -> HL, 107.5 vs 105.5 -> HL
        self.assertEqual((o[28].labH5, o[28].eq), (1, 0))
        self.assertEqual((o[35].labH5, o[35].eq), (0, 1))
        self.assertTrue(o[35].rcBits & ST.RCB_EQH)
        self.assertIsNone(o[23].labL5)
        self.assertEqual((o[31].labL5, o[38].labL5), (1, 1))

    def test_matches_reference_functions_on_fixture(self):
        # the adapted machine equals ref_s5.structure_swing on the fixture (every bar an engine bar)
        h, l, c = self.ctx.high, self.ctx.low, self.ctx.close
        ref = S5.structure_swing(h, l, c, S5.pivots_f08(h, l, 5))
        for i, x in self.o.items():
            self.assertEqual(x.brkS5, int(ref["brk"][i]), i)
            self.assertEqual(x.sStr, int(ref["st"][i]), i)
            for k in ("protH", "protL", "weakH", "weakL"):
                a, b = getattr(x, k), float(ref[k][i])
                self.assertTrue(a == b or (math.isnan(a) and math.isnan(b)), (i, k))


class TestEngineBars(unittest.TestCase):
    """ARCH §2 principle 3 / §4.2: the machines move on engine bars only (RS-1)."""

    def test_pivot_on_non_engine_bar_is_not_registered(self):
        ctx = make_ctx(FIX_A)
        run = np.ones(ctx.n, bool)
        run[15] = False                                  # the confirmation bar of the 106 pivot
        o, es, _ = drive(ctx, run)
        self.assertNotIn(15, o)
        self.assertEqual(o[16].brkI3, 0)                 # 106 never became a reference
        self.assertEqual(es.m03.counts["pivotsSkippedNonEngine"], 1)

    def test_warmup_first_engine_bar_13(self):
        # dataOK (ARCH §4.2 E0) first holds on bar 13 (A = ATR14); a pivot confirmed at bar 7 is never registered
        hlc = [(1 + i * 0.1, 0 + i * 0.1, 0.5 + i * 0.1) for i in range(3)] + [(5, 3, 4), (2, 1, 1.5), (1.5, 0.5, 1),
                                                                                (1.2, 0.4, 0.8), (1.1, 0.3, 0.7)]
        hlc += [(1.0, 0.2, 0.6)] * 8 + [(6, 4, 5.5)] + [(6, 5, 5.5)] * 3
        ctx = make_ctx(hlc, foundation=True)
        run = np.asarray(ctx.series["dataOK"], bool)
        self.assertEqual(int(np.argmax(run)), 13)
        self.assertEqual(int(ctx.series["m03_pvH3Bar"][6]), 3)        # 5 at bar 3, confirmed at 6
        o, es, _ = drive(ctx, run)
        self.assertEqual(min(o), 13)
        self.assertTrue(all(x.brkI3 == 0 for x in o.values()))         # close 5.5 > 5 at bar 16: no reference
        self.assertGreaterEqual(es.m03.counts["pivotsSkippedNonEngine"], 1)

    def test_na_bar_is_not_an_engine_bar(self):
        hlc = list(FIX_A)
        hlc[17] = (NAN, NAN, NAN)
        ctx = make_ctx(hlc, foundation=True)
        self.assertFalse(bool(ctx.series["dataOK"][17]))
        o, _, _ = drive(ctx, np.asarray(ctx.series["dataOK"], bool))
        self.assertNotIn(17, o)


    def test_r79_fix_span_takes_the_skipped_bar_window(self):
        """ARCH §20.2 R-79: the FIX span's running min/max takes, on each engine bar, R-56's window (min low / max
        high since the last engine bar, na skipped); a span that starts at the bar (W_H after a CHoCH) starts from
        the bar's own high."""
        st = ST.M03State()
        st.cc = np.array([100.0, 100.0, 111.0])
        st.lastSH = ST._Cand(bar=0, price=110.0, pc=110.0, runLo=101.0, runHi=110.0)
        self.assertEqual(ST._swing(st, 1, 105.0, 100.5, 106.0, 95.0)[0], 0)    # a skipped bar traded 95
        brk, lvl, _ = ST._swing(st, 2, 112.0, 104.0)
        self.assertEqual((brk, lvl, st.PL, st.WH), (ST.LBL_INIT, 110.0, 95.0, 112.0))
        # the window itself: na skipped, the own values with no skipped bar or on the first engine bar
        hlc = [(5.0, 4.0, 4.5), (9.0, 1.0, 5.0), (NAN, NAN, NAN), (6.0, 3.0, 5.5)]
        ctx = make_ctx(hlc)
        self.assertEqual(ST._skip_window(ctx, 3, 0), (9.0, 1.0))
        self.assertEqual(ST._skip_window(ctx, 3, 2), (6.0, 3.0))
        self.assertEqual(ST._skip_window(ctx, 3, -1), (6.0, 3.0))


class TestReasonHelpers(unittest.TestCase):
    """F-09 failed break and MSS windows (RS-5, RS-7), EQ tolerance under the nine-digit compare (RS-9, RS-16)."""

    def test_fb_window_is_five_bars(self):
        st = ST.M03State()
        bits, keep = ST._fb_step([(10, 1, 106.0)], 15, 105.0, st)       # t - t_b = 5: inside
        self.assertEqual((bits, keep), (ST.RCB_FB_UP, []))
        bits, keep = ST._fb_step([(10, 1, 106.0)], 16, 105.0, st)       # 6: expired
        self.assertEqual((bits, keep), (0, []))
        bits, keep = ST._fb_step([(10, -1, 100.0)], 12, 100.0, st)      # a close AT the level: kept, not failed
        self.assertEqual((bits, keep), (0, [(10, -1, 100.0)]))

    def _mss_state(self, highs, lows, closes):
        st = ST.M03State()
        st.hc, st.lc, st.cc = (np.asarray(x, float) for x in (highs, lows, closes))
        return st

    def test_mss_fire_inside_window(self):
        # raid at s = 1 (high 111 > pooled 110), arm with the internal swing low 105 (bar 0); first close < 105 at
        # s + 8 = 9 -> bearish MSS once
        n = 12
        st = self._mss_state([104] + [111] + [108] * (n - 2), [105] + [106] * (n - 1),
                             [106] * 9 + [104.5, 104, 103])
        st.unH, st.lvlL = [110.0], 0
        got = {t: ST._mss(st, t) for t in range(1, n)}
        self.assertEqual({t: v for t, v in got.items() if v}, {9: 2})
        self.assertEqual(st.unH, [])
        self.assertEqual((st.counts["raidsUp"], st.counts["arms"], st.counts["mssBear"]), (1, 1, 1))

    def test_mss_window_expires(self):
        n = 12
        st = self._mss_state([104] + [111] + [108] * (n - 2), [105] + [106] * (n - 1),
                             [106] * 10 + [104, 103])
        st.unH, st.lvlL = [110.0], 0
        self.assertEqual([ST._mss(st, t) for t in range(1, n)], [0] * (n - 1))      # first close < 105 at s + 9

    def test_mss_same_bar_and_no_level(self):
        st = self._mss_state([111, 112], [104, 104], [104.5, 104])
        st.unH, st.lvlL = [110.0, 111.5], -1
        self.assertEqual(ST._mss(st, 0), 0)               # raid without an internal swing low: no arm
        self.assertEqual(st.counts["raidsNoLevel"], 1)
        self.assertEqual(st.unH, [111.5])                 # only the exceeded price leaves the pool
        st.lvlL = 0
        st.lc = np.asarray([104.8, 104.8])
        self.assertEqual(ST._mss(st, 1), 2)               # raid of 111.5 and close 104 < 104.8 on the raid bar

    def test_pool_cap_evicts_oldest(self):
        st = ST.M03State()
        for k in range(ST.UNSW_CAP + 1):
            ST._pool_add(st, st.unH, float(k))
        self.assertEqual(len(st.unH), ST.UNSW_CAP)
        self.assertEqual(st.unH[0], 1.0)
        self.assertEqual(st.counts["poolEvictions"], 1)

    def test_eq_tolerance_nine_digit(self):
        # 100.2 - 100.1 = 0.10000000000000853 in binary: raw > 0.10 * 1.0, but both round to 0.1 under tv9 -> EQH
        self.assertGreater(100.2 - 100.1, 0.1)
        st = ST.M03State(cmp="tv9")
        st.eqPrevH = 100.1
        self.assertEqual(ST._eq(st, 0, 1, 100.2, 1.0), (1, 0))
        st = ST.M03State(cmp="raw")
        st.eqPrevH = 100.1
        self.assertEqual(ST._eq(st, 0, 1, 100.2, 1.0), (0, 1))
        st.eqPrevL = 100.0
        self.assertEqual(ST._eq(st, 0, -1, 99.0, 1.0), (0, -1))          # LL
        st.eqPrevL = NAN
        self.assertEqual(ST._eq(st, 0, -1, 99.0, 1.0), (0, None))        # no previous swing
        self.assertEqual(st.eqPrevL, 99.0)
        st.eqPrevH = 100.0
        self.assertEqual(ST._eq(st, 0, 1, 100.0, NAN), (0, None))        # A na: no mark, previous moves on
        self.assertEqual(st.eqPrevH, 100.0)


class TestRangeBox(unittest.TestCase):
    """E7 S15 NR7 box (REG STR-07), DOL T6 range edges (RS-8, RS-17)."""

    @staticmethod
    def box_bars(extra):
        bars = [(101, 99, 100)] * 10 + [(100.5, 99.5, 100)]                    # bar 10: range 1 = NR7
        return bars + extra

    def test_start_extend_freeze_break(self):
        ext = [(101 + 0.25 * k, 99 - 0.25 * k, 100) for k in range(1, 8)]     # bars 11-17: growing ranges
        hlc = self.box_bars(ext + [(103.5, 96.5, 100), (104, 96, 103)])        # 18: freeze; 19: close > top
        ctx = make_ctx(hlc)
        self.assertTrue(bool(ctx.series["m03_nr7"][10]))
        self.assertFalse(any(bool(ctx.series["m03_nr7"][i]) for i in range(11, 20)))
        o, es, _ = drive(ctx)
        self.assertEqual((o[10].boxEv, o[10].boxTop, o[10].boxBot), (1, 101.0, 99.0))   # bars 1-10
        self.assertEqual((o[17].boxTop, o[17].boxBot), (102.75, 97.25))               # extended through bar 17
        self.assertTrue(all(o[i].rangeFreeze is None for i in o if i != 18))
        self.assertEqual(o[18].rangeFreeze, (102.75, 97.25, int(ctx.time[1])))        # formT = time[t0 - 9]
        self.assertEqual((o[18].boxTop, o[18].boxBot), (102.75, 97.25))               # frozen: 103.5 not taken
        self.assertEqual(o[19].boxEv, 2)
        self.assertTrue(math.isnan(o[19].boxTop))
        self.assertEqual(es.m03.counts["freezes"], 1)

    def test_freeze_on_expiry_bar_emits_nothing(self):
        mid = [(100.5, 99.5, 100)] * 92                                       # bars 11-102: NR7 ties (range 1)
        tail = [(100.5 + 0.25 * k, 99.5 - 0.25 * k, 100) for k in range(1, 9)]   # bars 103-110
        ctx = make_ctx(self.box_bars(mid + tail))
        self.assertTrue(bool(ctx.series["m03_nr7"][102]))
        self.assertFalse(bool(ctx.series["m03_onNR"][110]))                    # 110 - 102 = 8 > 7
        o, es, _ = drive(ctx)
        self.assertEqual(o[110].boxEv, 3)                                    # t - t0 = 100: expiry
        self.assertIsNone(o[110].rangeFreeze)
        self.assertEqual((es.m03.counts["freezes"], es.m03.counts["freezeOnExpiry"]), (0, 1))

    def test_nr7_nine_digit_compare(self):
        # RS-9: high - low is off the binary grid; 20.3 - 20.0 = 0.3000000000000007 vs 100.3 - 100.0 =
        # 0.29999999999999716: NR7 under tv9 (both 0.3), not under raw
        hlc = [(100.3, 100.0, 100.1)] * 6 + [(20.3, 20.0, 20.1)]
        self.assertTrue(bool(make_ctx(hlc).series["m03_nr7"][6]))
        self.assertFalse(bool(make_ctx(hlc, extra={"m03_compare": "raw"}).series["m03_nr7"][6]))
        with self.assertRaises(ValueError):
            make_ctx(hlc, extra={"m03_compare": "tv8"})


class TestTrend(unittest.TestCase):
    """MATH F-21 / REG TRD-01: ER20, its 500-bar percentile, the hysteresis (RS-11)."""

    def test_er20_values(self):
        lin = [(i + 0.5, i - 0.5, float(i)) for i in range(25)]
        s = make_ctx(lin).series
        self.assertTrue(np.isnan(s["m08_er20"][:20]).all())
        self.assertEqual(float(s["m08_er20"][20]), 1.0)                 # |20 - 0| / (20 * 1)
        flat = make_ctx([FLAT] * 25).series
        self.assertEqual(float(flat["m08_er20"][24]), 0.0)              # denominator 0 -> 0
        zig = [(c + 0.5, c - 0.5, c) for c in ([0.0, 1.0] * 11)]
        self.assertEqual(float(make_ctx(zig).series["m08_er20"][20]), 0.0)   # |0 - 0| / 20

    def test_er_pct_na_until_520(self):
        rng = np.random.default_rng(7)
        c = 100 + np.cumsum(rng.choice([-1.0, 1.0], 560))
        s = make_ctx([(x + 0.5, x - 0.5, x) for x in c]).series
        self.assertTrue(np.isnan(s["m08_erPct"][:520]).all())
        self.assertTrue(np.isfinite(s["m08_erPct"][520:]).all())

    def test_hysteresis(self):
        tn = ST.trend_next
        self.assertEqual(tn(None, 0, 50.0), (0, 0))
        self.assertEqual(tn(None, 0, 70.0), (0, 0))          # strict: 70 is not > 70
        self.assertEqual(tn(None, 0, 70.2), (1, 0))
        self.assertEqual(tn(None, 0, 30.0), (0, 0))
        self.assertEqual(tn(None, 0, 29.8), (-1, 0))
        self.assertEqual(tn(None, 0, NAN), (None, 0))
        s, d = 0, 0
        seq = []
        for _ in range(6):
            s, d = tn(s, d, 80.0)
            seq.append((s, d))
        self.assertEqual(seq, [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (1, 0)])   # dwell 5, then TREND
        self.assertEqual(tn(1, 5, 60.0), (1, 6))
        self.assertEqual(tn(1, 5, 59.8), (0, 0))
        self.assertEqual(tn(1, 5, 29.8), (-1, 0))
        self.assertEqual(tn(-1, 5, 40.0), (-1, 6))
        self.assertEqual(tn(-1, 5, 40.2), (0, 0))
        self.assertEqual(tn(-1, 5, 70.2), (1, 0))
        self.assertEqual(tn(0, 5, 29.8), (-1, 0))
        self.assertEqual(tn(1, 3, NAN), (1, 3))               # na holds, dwell does not advance

    def test_step_m08_none_before_first_valid(self):
        ctx = make_ctx([FLAT] * 30)
        _, es, o8 = drive(ctx, m08=True)
        self.assertTrue(all(x.trState is None and x.dwell is None for x in o8.values()))
        self.assertEqual(es.m08.counts["naPct"], 30)
        self.assertIsInstance(o8[0], T.M08Out)


@dataclass
class _M13Rows(T.M13Out):
    htfTf: str = ""
    stfTf: str = ""
    exeTf: str = ""
    rung: int = -1


class TestDirectional(unittest.TestCase):
    """MATH F-27 / REG HTF-03 / ARCH §17.2 + R-54 (rung keying) / R-47 (A_c raw) / ARCH row 18 (RS-12..RS-15)."""

    def test_n_eff_ex23(self):
        self.assertAlmostEqual(ST.n_eff_rows((1.0, 1.0, 1.0), ST.RHO_DAY), 9 / 4.18, places=12)     # 2.15
        self.assertAlmostEqual(ST.n_eff_rows((1.0, 1.0, 1.0), ST.RHO_SCALP), 9 / 4.38, places=12)   # 2.05
        self.assertAlmostEqual(ST.n_eff_rows((1.0, 1.0, 0.0), ST.RHO_DAY), 4 / 2.44, places=12)     # HTF-STF only
        self.assertAlmostEqual(ST.n_eff_rows((0.0, 1.0, 1.0), ST.RHO_DAY), 4 / 2.62, places=12)     # STF-EXE: 0.31
        self.assertAlmostEqual(ST.n_eff_rows((1.0, 0.0, 1.0), ST.RHO_DAY), 4 / 2.12, places=12)     # HTF-EXE: 0.06
        self.assertTrue(math.isnan(ST.n_eff_rows((0.0, 0.0, 0.0), ST.RHO_DAY)))

    def test_consensus_ex23(self):
        q = (1.0, 1.0, 1.0)
        self.assertEqual(ST.consensus(q, (-1, -1, -1))[0], -1.0)
        self.assertAlmostEqual(ST.consensus(q, (-1, -1, 0))[0], -2 / 3, places=15)
        self.assertAlmostEqual(ST.consensus(q, (-1, 1, -1))[0], -1 / 3, places=15)
        self.assertEqual(ST.consensus((1.0, 0.0, 1.0), (1, -1, 0))[0], 0.5)
        self.assertTrue(math.isnan(ST.consensus((0.0, 0.0, 0.0), (1, 1, 1))[0]))

    def _step(self, m13, m17=None, extra=None):
        ctx = make_ctx([FLAT] * 3, extra=extra)
        bo = T.BarOutputs(i=2)
        bo.m03 = T.M03Out(sStr=-1)
        bo.m13 = m13
        bo.m17 = m17
        return ST.step_m18(ctx, T.EngineState(), T.BarView(ctx, 2), bo)

    def test_step_rows_and_rung_keying(self):
        day = self._step(_M13Rows(qH=1.0, qS=1.0, qE=1.0, sH=-1, sS=-1, sE=-1, htfTf="D", stfTf="240", exeTf="60"))
        self.assertIsInstance(day, T.M18Out)
        self.assertEqual((day.sStr, day.Ac, day.rho), (-1, -1.0, ST.RHO_DAY))
        self.assertAlmostEqual(day.nEff, 9 / 4.18, places=12)
        self.assertEqual(day.f_Ac(-1), 1.0)                       # a SELL marker sees full agreement
        scalp = self._step(_M13Rows(qH=1.0, qS=1.0, qE=1.0, htfTf="60", stfTf="15", exeTf="5", rung=0))
        self.assertEqual(scalp.rho, ST.RHO_SCALP)
        self.assertAlmostEqual(scalp.nEff, 9 / 4.38, places=12)
        # R-54: a Scalping chart auto-fitted to D / 4H / 1H reads the Day values (keyed by rung, not by style)
        fitted = self._step(_M13Rows(qH=1.0, qS=1.0, qE=1.0, htfTf="D", stfTf="240", exeTf="60", rung=2),
                            extra={"inputs": {"style": "Scalping"}})
        self.assertEqual(fitted.rho, ST.RHO_DAY)
        rung_only = self._step(_M13Rows(qH=1.0, qS=1.0, qE=1.0, rung=0))
        self.assertEqual(rung_only.rho, ST.RHO_SCALP)

    def test_unknown_rows_raise_on_read(self):
        x = self._step(T.M13Out(qH=1.0, qS=1.0, qE=0.0, sH=1, sS=1))
        self.assertEqual(x.Ac, 1.0)
        with self.assertRaises(NotImplementedError):
            _ = x.nEff
        none = self._step(T.M13Out())
        self.assertTrue(math.isnan(none.Ac))                       # sum q = 0: undefined (no abstention)
        self.assertTrue(math.isnan(none.nEff))

    def test_tilt(self):
        m17 = T.M17Out(geom=T.M17Last(ftUp=0.3, ftDn=0.1, ftNeither=0.6))
        self.assertAlmostEqual(self._step(T.M13Out(), m17).tiltUp, 0.75, places=15)
        self.assertTrue(math.isnan(self._step(T.M13Out(), T.M17Out()).tiltUp))
        self.assertTrue(math.isnan(self._step(T.M13Out(), None).tiltUp))

    def test_needs_m03_and_m13(self):
        ctx = make_ctx([FLAT] * 3)
        bo = T.BarOutputs(i=2)
        bo.m13 = T.M13Out()
        with self.assertRaises(RuntimeError):
            ST.step_m18(ctx, T.EngineState(), T.BarView(ctx, 2), bo)


class TestR72Coverage(unittest.TestCase):
    """ARCH §20.2 R-72 / MATH §0.3 (RS-18, RS-19; notes/r72_coverage.md): every converted operator site of M08 and
    M18 with constructed near-tie operands (within 5e-10 after nine-digit rounding); "tv9" is the default."""

    def test_keys_default_and_validation(self):
        ctx = make_ctx([FLAT] * 3)
        self.assertEqual((ST.m08_compare(ctx), ST.m18_compare(ctx), ST.compare_mode(ctx)), ("tv9", "tv9", "tv9"))
        self.assertEqual(ST.init_m08(ctx).cmp, "tv9")
        self.assertEqual(ST.init_m08(make_ctx([FLAT] * 3, extra={"m08_compare": "raw"})).cmp, "raw")
        for key in ("m08_compare", "m18_compare"):
            with self.assertRaises(ValueError):
                getattr(ST, key)(make_ctx([FLAT] * 3, extra={key: "tv8"}))

    def test_m08_er20_den_near_tie(self):
        # F-21 "0 when the sum is 0" (den > 0, an operator): closes 1 + k 1e-11 give den = 20 steps of ~1e-11
        # = 2e-10, which rounds to 0 under tv9 (ER 0); raw divides (ER ~1). Steps of 1e-10 (den 2e-9) are no tie.
        tiny = [(1.0 + k * 1e-11 + 0.5, 1.0 + k * 1e-11 - 0.5, 1.0 + k * 1e-11) for k in range(25)]
        tv9 = make_ctx(tiny).series["m08_er20"]
        raw = make_ctx(tiny, extra={"m08_compare": "raw"}).series["m08_er20"]
        ref = S5.er20(np.array([c for _, _, c in tiny]), 20)
        np.testing.assert_array_equal(raw, ref)                          # raw = ref_s5.er20 bit for bit
        c = np.array([x for _, _, x in tiny])
        for t in range(20, 25):
            den = sum(abs(c[j] - c[j - 1]) for j in range(t - 19, t + 1))
            self.assertTrue(0 < den < 5e-10 and T.round9(den) == 0.0, den)
            self.assertEqual(float(tv9[t]), 0.0)
            self.assertAlmostEqual(float(raw[t]), 1.0, delta=1e-3)
        self.assertTrue(np.isnan(tv9[:20]).all() and np.isnan(raw[:20]).all())
        step = [(1.0 + k * 1e-10 + 0.5, 1.0 + k * 1e-10 - 0.5, 1.0 + k * 1e-10) for k in range(25)]
        np.testing.assert_array_equal(make_ctx(step).series["m08_er20"],
                                      make_ctx(step, extra={"m08_compare": "raw"}).series["m08_er20"])
        # er20_cmp directly, with an na close inside a window (na stays na in both modes)
        cn = c.copy()
        cn[22] = np.nan
        a, b = ST.er20_cmp(cn, 20, "tv9"), ST.er20_cmp(cn, 20, "raw")
        np.testing.assert_array_equal(np.isnan(a), np.isnan(b))
        self.assertEqual(float(a[21]), 0.0)
        self.assertGreater(float(b[21]), 0.9)

    def test_m08_hysteresis_near_ties(self):
        # F-21 thresholds (strict, RS-11) with v within 1e-12 of the threshold: equal under tv9, not under raw
        e = 1e-12
        cases = [  # (state, dwell, v, tv9 result, raw result)
            (None, 0, 70.0 + e, (0, 0), (1, 0)),         # first valid: > 70 TREND only raw
            (None, 0, 30.0 - e, (0, 0), (-1, 0)),        # first valid: < 30 RANGE only raw
            (0, 5, 70.0 + e, (0, 6), (1, 0)),            # TRANSITION > 70
            (0, 5, 30.0 - e, (0, 6), (-1, 0)),           # TRANSITION < 30
            (-1, 5, 70.0 + e, (0, 0), (1, 0)),           # RANGE > 70 (tv9 still > 40: TRANSITION)
            (-1, 5, 40.0 + e, (-1, 6), (0, 0)),          # RANGE > 40
            (1, 5, 30.0 - e, (0, 0), (-1, 0)),           # TREND < 30 (tv9 still < 60: TRANSITION)
            (1, 5, 60.0 - e, (1, 6), (0, 0)),            # TREND < 60
        ]
        for st, dw, v, want9, wantr in cases:
            self.assertEqual(ST.trend_next(st, dw, v, "tv9"), want9, (st, dw, v))
            self.assertEqual(ST.trend_next(st, dw, v, "raw"), wantr, (st, dw, v))
            self.assertEqual(ST.trend_next(st, dw, v), want9)          # default tv9

    def test_m08_step_reads_the_key(self):
        # E8 end to end: erPct = 70 + 1e-12 from the first engine bar (constructed series) -> TRANSITION (tv9) /
        # TREND (raw) on the first valid bar
        for mode, want in (("tv9", 0), ("raw", 1)):
            ctx = make_ctx([FLAT] * 12, extra={"m08_compare": mode})
            ctx.series["m08_erPct"] = np.array([NAN] * 4 + [70.0 + 1e-12] * 8)
            _, es, o8 = drive(ctx, m08=True)
            self.assertEqual(es.m08.cmp, mode)
            self.assertIsNone(o8[3].trState)
            self.assertEqual(o8[4].trState, want, mode)

    def test_m18_sum_q_near_tie(self):
        # F-27: A_c and n_eff,rows are na unless sum q_k > 0 (operator). q = (1e-10, 0, 0) rounds to 0 under tv9
        q, s = (1e-10, 0.0, 0.0), (1, 0, 0)
        self.assertTrue(math.isnan(ST.consensus(q, s, "tv9")[0]))
        self.assertEqual(ST.consensus(q, s, "raw"), (1.0, 1e-10))
        self.assertTrue(math.isnan(ST.consensus(q, s)[0]))                                  # default tv9
        self.assertTrue(math.isnan(ST.n_eff_rows(q, ST.RHO_DAY, "tv9")))
        self.assertEqual(ST.n_eff_rows(q, ST.RHO_DAY, "raw"), 1.0)
        self.assertEqual(ST.consensus((6e-10, 0.0, 0.0), s, "tv9")[0], 1.0)                 # rounds to 1e-9: no tie
        rows = dict(htfTf="D", stfTf="240", exeTf="60")
        tv9 = TestDirectional._step(self, _M13Rows(qH=1e-10, sH=1, **rows))
        raw = TestDirectional._step(self, _M13Rows(qH=1e-10, sH=1, **rows), extra={"m18_compare": "raw"})
        self.assertEqual((tv9.cmp, raw.cmp), ("tv9", "raw"))
        self.assertTrue(math.isnan(tv9.Ac) and math.isnan(tv9.nEff))
        self.assertEqual((raw.Ac, raw.nEff), (1.0, 1.0))

    def test_m18_tilt_near_tie(self):
        # RS-15: tilt = ftUp / (ftUp + ftDn), na unless ftUp + ftDn > 0 (operator): 2e-10 + 1e-10 rounds to 0
        g = T.M17Last(ftUp=2e-10, ftDn=1e-10, ftNeither=1.0)
        self.assertTrue(math.isnan(ST.tilt_up(g, "tv9")))
        self.assertAlmostEqual(ST.tilt_up(g, "raw"), 2 / 3, places=12)
        m17 = T.M17Out(geom=g)
        self.assertTrue(math.isnan(TestDirectional._step(self, T.M13Out(), m17).tiltUp))
        self.assertAlmostEqual(TestDirectional._step(self, T.M13Out(), m17, extra={"m18_compare": "raw"}).tiltUp,
                               2 / 3, places=12)

    def test_cmp_helper(self):
        # MATH §0.3: an na operand makes every operator false; tv9 compares nine-digit rounded operands
        for op in ("<", "<=", ">", ">=", "==", "!="):
            self.assertFalse(ST._cmp(NAN, op, 0.0, "tv9"))
            self.assertFalse(ST._cmp(0.0, op, NAN, "raw"))
        self.assertTrue(ST._cmp(70.0 + 1e-12, "==", 70.0, "tv9"))
        self.assertFalse(ST._cmp(70.0 + 1e-12, "==", 70.0, "raw"))
        with self.assertRaises(ValueError):
            ST._cmp(1.0, ">", 0.0, "tv8")


def _mirror(hlc, axis=200.0):
    """Reflect bars through `axis`: high' = axis - low, low' = axis - high, close' = axis - close. F-08 and the S(5)
    machine are written for highs and mirrored for lows, so every up-side outcome becomes the down-side one."""
    return [(axis - lo, axis - hi, axis - c) for (hi, lo, c) in hlc]


class TestVerification(unittest.TestCase):
    """Independent verifier (Phase 6 prep, SUT-R group "structure"): edge cases recomputed by hand from ARCH / MATH
    (F-08, F-09, F-21, F-27), E7 S15 and atlas 04, not from the writer's readings. Each comment shows the hand
    computation. The same module was also compared column by column with a separate re-implementation written from
    the spec text (scratchpad, not committed) on NQ / ES / BTC / 6E / 6J / YM / CL / GC windows and synthetic random walks
    with ties, na bars and 48 h holes: no mismatch."""

    def test_v1_low_pivot_leftmost_and_right_tie(self):
        # F-08 mirrored for lows: lo_i < min(left p) strictly and lo_i <= min(right p). Lows 3 2 1 0 0 1 2 3:
        # bar 3: 0 < min(3, 2, 1) = 1 and 0 <= min(0, 1, 2) = 0 -> pivot, confirmed at 3 + 3 = 6;
        # bar 4: 0 < min(2, 1, 0) = 0 fails -> no pivot (confirmation bar 7 stays empty)
        hlc = [(4, 3, 3.5), (3, 2, 2.5), (2, 1, 1.5), (1, 0, 0.5), (1, 0, 0.5), (2, 1, 1.5), (3, 2, 2.5), (4, 3, 3.5)]
        s = make_ctx(hlc).series
        self.assertEqual((int(s["m03_pvL3Bar"][6]), float(s["m03_pvL3"][6])), (3, 0.0))
        self.assertEqual(int(s["m03_pvL3Bar"][7]), -1)
        self.assertEqual(np.flatnonzero(s["m03_pvL3Bar"] >= 0).tolist(), [6])
        self.assertEqual(np.flatnonzero(s["m03_pvH3Bar"] >= 0).tolist(), [])

    def test_v2_swing_machine_mirrored(self):
        # The down side of S(5) by reflection through 200 (FIX_C's hand values x -> 200 - x):
        # 21 INIT down through R^L 90 (bar 15); FIX: P_H = max high over [15, 21] = 200 - 101 = 99,
        #    W_L = min low over [15, 21] = 200 - 112 = 88
        # 36 BOS down: equal swing lows 86 at bars 23 and 30, the EARLIEST is R^L -> P_H = max high over [23, 36]
        #    = 200 - 105.5 = 94.5 (the probe at bar 26), W_L = 85; W_L follows the lows (84 at 37)
        # 39 CHoCH up: close 95 > P_H 94.5 -> P_L = W_L = 84, W_H = high of 39 = 96; then 97 at 40
        # 41 CHoCH down: close 83.5 < P_L 84 -> P_H = W_H = 97, W_L = low of 41 = 83
        # protH is emitted only while b = -1 and protL only while b = +1 (M03Out, ARCH row 03)
        o, _, _ = drive(make_ctx(_mirror(FIX_C)))
        x = o[21]
        self.assertEqual((x.brkS5, x.lvlS5, x.sStr, x.bos, x.choch), (-1, 90.0, -1, -1, 0))
        self.assertEqual((x.protH, x.weakL), (99.0, 88.0))
        self.assertTrue(math.isnan(x.protL) and math.isnan(x.weakH))
        self.assertTrue(all(o[i].sStr == 0 for i in range(13, 21)))
        x = o[36]
        self.assertEqual((x.brkS5, x.lvlS5, x.sStr, x.bos), (-2, 86.0, -1, -1))
        self.assertEqual((x.protH, x.weakL, o[37].weakL, o[35].protH), (94.5, 85.0, 84.0, 99.0))
        x = o[39]
        self.assertEqual((x.brkS5, x.lvlS5, x.sStr, x.choch, x.bos), (3, 94.5, 1, 1, 0))
        self.assertEqual((x.protL, x.weakH, o[40].weakH), (84.0, 96.0, 97.0))
        self.assertTrue(math.isnan(x.protH) and math.isnan(x.weakL))
        x = o[41]
        self.assertEqual((x.brkS5, x.lvlS5, x.sStr, x.choch), (-3, 84.0, -1, -1))
        self.assertEqual((x.protH, x.weakL), (97.0, 83.0))
        # F-09 failed breaks of the S(5) breaks (fbS5) and the EQ marks mirror too: EQL bit at 35, LL / LH labels
        self.assertEqual({i: v.fbS5 for i, v in o.items() if v.fbS5}, {24: 2, 38: 2, 40: 1})
        self.assertEqual((o[28].labL5, o[28].eq), (-1, 0))
        self.assertEqual((o[35].labL5, o[35].eq), (0, 2))
        self.assertTrue(o[35].rcBits & ST.RCB_EQL and not o[35].rcBits & ST.RCB_EQH)
        self.assertEqual((o[31].labH5, o[38].labH5), (-1, -1))

    def test_v3_close_at_swing_level_is_not_a_break(self):
        # F-09 close rule is strict. FIX_C with close 110.0 at bar 21 (= R^H 110): no INIT at 21; bar 22 closes
        # 112 > 110 -> INIT up at 22 with the FIX span [15, 22]: P_L = min low = 101 (bar 18), W_H = max high = 113
        hlc = list(FIX_C)
        hlc[21] = (112, 108, 110.0)
        o, _, _ = drive(make_ctx(hlc))
        self.assertEqual((o[21].brkS5, o[21].sStr), (0, 0))
        self.assertEqual((o[22].brkS5, o[22].lvlS5, o[22].sStr, o[22].protL, o[22].weakH), (1, 110.0, 1, 101.0, 113.0))
        # a close AT P_L (105.5 at bar 39) is no CHoCH either; with b = +1 the only R^H candidates are swing highs
        # at or after the BOS bar 36 (none registered by 41: bar 37's 116 confirms at 42), so bar 41's close 116.5
        # breaks nothing, and W_H keeps rising (117)
        hlc = list(FIX_C)
        hlc[39] = (111, 104, 105.5)
        o, _, _ = drive(make_ctx(hlc))
        self.assertEqual((o[39].brkS5, o[39].sStr, o[39].protL), (0, 1, 105.5))
        self.assertEqual((o[41].brkS5, o[41].sStr, o[41].protL, o[41].weakH), (0, 1, 105.5, 117.0))

    FB = [FLAT] * 10 + [(102, 100, 101), (104, 101, 103), (106, 103, 105), (105, 102, 103), (104, 101, 102),
                        (103, 100.8, 101), (107, 101, 106.5),                                          # 10-16
                        (107.2, 106, 106.2), (107.1, 106, 106.1), (107.3, 106, 106.3), (107.4, 106, 106.4)]   # 17-20

    def test_v4_failed_break_window_end_to_end(self):
        # I(3): refH 106 (bar 12, confirmed 15), up break at t_b = 16 (close 106.5). F-09 failed break = a re-close
        # back through within 5 bars: closes 106.2 .. 106.4 at 17-20 stay above; bar 21 (t - t_b = 5) closes 105.9
        o, _, _ = drive(make_ctx(self.FB + [(107, 105.5, 105.9)]))
        self.assertEqual((o[16].brkI3, o[16].lvlI3), (1, 106.0))
        self.assertEqual([i for i, v in o.items() if v.fb], [21])
        self.assertEqual(o[21].fb, ST.RCB_FB_UP)
        # bar 21 closes AT 106 (a tie, no failure) and bar 22 (t - t_b = 6) closes 105.9: outside the window
        o, es, _ = drive(make_ctx(self.FB + [(107, 105.5, 106.0), (107, 105.5, 105.9)]))
        self.assertEqual([i for i, v in o.items() if v.fb], [])
        self.assertEqual(es.m03.counts["fbTies"], 1)

    @staticmethod
    def _box_bars(second_nr7):
        # bars 0-14: ranges 2 + 0.5 i (strictly growing: no NR7); bar 15: range 1 = NR7 (1 <= 5.5); box start at 15 =
        # [min low, max high] of bars 6..15 = [95.5, 104.5]; bars 16-17 range 1.5; bar 18 range 1 (an NR7 tie: 1 <= 1)
        # or 1.5 (not an NR7); bars 19-25 grow by 0.25 a side; bar 26 is wide. Closes stay at 100 (inside).
        bars = [(101 + 0.25 * i, 99 - 0.25 * i, 100.0) for i in range(15)] + [(100.5, 99.5, 100.0)]
        bars += [(100.75, 99.25, 100.0)] * 2 + [(100.5, 99.5, 100.0) if second_nr7 else (100.75, 99.25, 100.0)]
        bars += [(104.5 + 0.25 * k, 95.5 - 0.25 * k, 100.0) for k in range(1, 8)] + [(107.0, 93.0, 100.0)]
        return bars

    def test_v5_second_nr7_extends_the_box(self):
        # E7 S15: the box extends while within 7 bars of the LATEST NR7, then freezes (T6 range edges); a new NR7
        # inside an active box does not restart it (formT stays time[t0 - 9] = time[6])
        ctx = make_ctx(self._box_bars(False))
        self.assertEqual(np.flatnonzero(ctx.series["m03_nr7"][9:]).tolist(), [6])        # bar 15 only
        o, _, _ = drive(ctx)
        self.assertEqual((o[15].boxEv, o[15].boxTop, o[15].boxBot), (1, 104.5, 95.5))
        # one NR7: freeze at 15 + 8 = 23 with bars 19-22 taken in (104.5 + 4 * 0.25 = 105.5); bar 23 is not
        self.assertEqual([i for i, v in o.items() if v.rangeFreeze], [23])
        self.assertEqual(o[23].rangeFreeze, (105.5, 94.5, int(ctx.time[6])))
        ctx = make_ctx(self._box_bars(True))
        self.assertEqual(np.flatnonzero(ctx.series["m03_nr7"][9:]).tolist(), [6, 9])     # bars 15 and 18
        o, _, _ = drive(ctx)
        self.assertEqual(o[18].boxEv, 0)
        # second NR7 at 18: freeze at 18 + 8 = 26 with bars 19-25 taken in (104.5 + 7 * 0.25 = 106.25)
        self.assertEqual([i for i, v in o.items() if v.rangeFreeze], [26])
        self.assertEqual(o[26].rangeFreeze, (106.25, 93.75, int(ctx.time[6])))

    def test_v6_form_time_across_a_time_hole(self):
        # formT is the time of BAR t0 - 9 (bar_index arithmetic), not time[t0] - 9 bars of clock time: with a 48 h
        # hole (two day rolls) between bars 10 and 11, formT = T0 + 6 h while t0 = 15 sits at T0 + 63 h
        times = [T0 + i * H1 + (48 * H1 if i >= 11 else 0) for i in range(27)]
        ctx = make_ctx(self._box_bars(False), times=times)
        o, _, _ = drive(ctx)
        self.assertEqual(int(ctx.time[15]), T0 + 63 * H1)
        self.assertEqual(o[23].rangeFreeze, (105.5, 94.5, T0 + 6 * H1))

    def test_v7_trend_percentile_and_state(self):
        # F-21: ER20 = |C_t - C_t-20| / sum |dC|; erPct = ta.percentrank(ER, 500) = 100 * #(ER[1..500] <= ER) / 500,
        # na until bar 20 + 500 = 520. Linear closes: ER = 1 everywhere -> erPct 100 at 520 -> first valid > 70: TREND
        lin = [(i + 0.5, i - 0.5, float(i)) for i in range(522)]
        _, _, o8 = drive(make_ctx(lin), m08=True)
        self.assertTrue(all(o8[i].trState is None for i in range(520)))
        self.assertEqual((o8[520].erPct, o8[520].trState, o8[520].dwell), (100.0, 1, 0))
        self.assertEqual((o8[521].trState, o8[521].dwell), (1, 1))
        # linear to 479, then a 2-bar zigzag 479 / 480: ER at 490 = |480 - 470| / 20 = 0.5; ER = 0 from bar 499
        # (both ends in the zigzag, same parity) -> at 520 ER = 0 and 21 of the 500 previous values (499..519) are
        # <= 0: erPct = 4.2 -> first valid < 30: RANGE
        c = [float(i) for i in range(479)] + [479.0 + ((t - 479) % 2) for t in range(479, 522)]
        ctx = make_ctx([(x + 0.5, x - 0.5, x) for x in c])
        self.assertEqual(float(ctx.series["m08_er20"][490]), 0.5)
        _, _, o8 = drive(ctx, m08=True)
        self.assertEqual(o8[520].er20, 0.0)
        self.assertAlmostEqual(o8[520].erPct, 4.2, places=12)
        self.assertEqual((o8[520].trState, o8[520].dwell), (-1, 0))
        self.assertAlmostEqual(o8[521].erPct, 4.4, places=12)                   # 22 zeros among bars 21..520

    def test_v8_consensus_and_n_eff_mixed_weights(self):
        # F-27 by hand, q = (0.5, 1.0, 0.8), s = (+1, -1, +1): sum q = 2.3, A_c = (0.5 - 1.0 + 0.8) / 2.3 = 0.3 / 2.3
        # Day rho (HTF-STF 0.22, STF-EXE 0.31, HTF-EXE 0.06): den = 0.25 + 1 + 0.64 + 2 (0.22 * 0.5 + 0.31 * 0.8 +
        # 0.06 * 0.4) = 1.89 + 0.764 = 2.654 -> n_eff = 5.29 / 2.654 = 1.99322...
        # Scalp rho (0.25, 0.36, 0.08): den = 1.89 + 2 (0.125 + 0.288 + 0.032) = 2.78 -> n_eff = 5.29 / 2.78
        ctx = make_ctx([FLAT] * 3)
        bo = T.BarOutputs(i=2)
        bo.m03 = T.M03Out(sStr=1)
        for rows, den in ((("D", "240", "60"), 2.654), (("60", "15", "5"), 2.78)):
            bo.m13 = _M13Rows(qH=0.5, qS=1.0, qE=0.8, sH=1, sS=-1, sE=1, htfTf=rows[0], stfTf=rows[1], exeTf=rows[2])
            x = ST.step_m18(ctx, T.EngineState(), T.BarView(ctx, 2), bo)
            self.assertAlmostEqual(x.Ac, 0.3 / 2.3, places=12)
            self.assertAlmostEqual(x.f_Ac(-1), -0.3 / 2.3, places=12)
            self.assertAlmostEqual(x.nEff, 5.29 / den, places=12)
            self.assertEqual(x.sStr, 1)

    def test_v9_pivot_confirmed_on_the_first_engine_bar(self):
        # warm-up boundary: dataOK first holds at 13 (ATR14 seeded at 13); a p = 3 high at bar 10 (5 > 1.0 on the
        # left, >= 2, 1.5, 1.2 on the right) confirms AT 13 and is registered (inclusive), so bar 15's close 5.5 > 5
        # is an I(3) break at level 5 (contrast: test_warmup_first_engine_bar_13, confirmation at 6 -> no reference)
        hlc = [(1.0, 0.2, 0.6)] * 10 + [(5, 3, 4), (2, 1, 1.5), (1.5, 0.5, 1), (1.2, 0.4, 0.8), (1.1, 0.3, 0.7),
                                        (6, 4, 5.5)]
        ctx = make_ctx(hlc, foundation=True)
        run = np.asarray(ctx.series["dataOK"], bool)
        self.assertEqual(int(np.argmax(run)), 13)
        o, es, _ = drive(ctx, run)
        self.assertEqual(o[13].pivots, [T.PivotEvent(p=3, side=1, price=5.0, formT=int(ctx.time[10]),
                                                     confT=int(ctx.closeTime[13]), pivotBar=10, tfSec=3600)])
        self.assertEqual((o[15].brkI3, o[15].lvlI3, o[15].sI3), (1, 5.0, 1))
        self.assertEqual(es.m03.counts["pivotsSkippedNonEngine"], 0)


def _have(name):
    return os.path.exists(os.path.join(DATA, name + ".csv.gz"))


class TestCrossCheckPhase5(unittest.TestCase):
    """README rule / VALIDATION_PLAN §1.1: the adapted engine state equals ref_s5_structure.compute (Phase 5 S5
    reference, every PARAMS default) on real data-lab windows, bit for bit, on every engine bar; the emitted pivot
    events equal its pivot columns; the series equal its Phase A columns."""

    COLS = ("brkI3", "lvlI3", "sI3", "brkS5", "lvlS5", "protH", "protL", "weakH", "weakL", "fb", "fbS5", "mss", "eq",
            "boxTop", "boxBot", "boxEv")

    def _check(self, sym, tf, bars, skip):
        df = rc.load(f"{sym}_{tf}", bars=bars, skip=skip)
        ref, _ = S5.compute(df)
        ctx = E.build_context(df, {"symbol": sym, "tf": {"1h": "60", "5m": "5"}[tf]}, True)
        for m, fn in (("M02", F.series_m02), ("M01", F.series_m01), ("M03", ST.series_m03), ("M08", ST.series_m08)):
            for k, v in fn(ctx).items():
                ctx.series[k] = v
                ctx.seriesOwner[k] = m
        run = np.asarray(ctx.series["dataOK"], bool)
        self.assertTrue(np.array_equal(run, ref["dataOK"].to_numpy(bool)))
        es = T.EngineState()
        es.m03, es.m08 = ST.init_m03(ctx), ST.init_m08(ctx)
        got = {k: np.full(ctx.n, np.nan) for k in self.COLS + ("sStr", "labH5", "labL5", "trState", "trDwell")}
        piv = {k: np.full(ctx.n, np.nan) for k in ("pvH3", "pvL3", "pvH5", "pvL5", "pvH5_formT")}
        order_bad = 0
        for i in np.flatnonzero(run):
            bv, bo = T.BarView(ctx, int(i)), T.BarOutputs(i=int(i))
            bo.m02 = F.step_m02(ctx, es, bv, bo)
            o = ST.step_m03(ctx, es, bv, bo)
            o8 = ST.step_m08(ctx, es, bv, bo)
            for k in self.COLS:
                got[k][i] = getattr(o, k)
            got["sStr"][i] = o.sStr
            got["labH5"][i] = NAN if o.labH5 is None else o.labH5
            got["labL5"][i] = NAN if o.labL5 is None else o.labL5
            got["trState"][i] = NAN if o8.trState is None else o8.trState
            got["trDwell"][i] = NAN if o8.dwell is None else o8.dwell
            keys = [(-pv.p, -pv.side) for pv in o.pivots]
            order_bad += keys != sorted(keys)
            for pv in o.pivots:
                nm = f"pv{'H' if pv.side > 0 else 'L'}{pv.p}"
                piv[nm][i] = pv.price
                if nm == "pvH5":
                    piv["pvH5_formT"][i] = pv.formT
                self.assertEqual(pv.confT, int(ctx.closeTime[i]))
        self.assertEqual(order_bad, 0)
        bad = {}
        for k, v in list(got.items()) + list(piv.items()):
            r = ref[k].to_numpy(float)
            ok = (v[run] == r[run]) | (np.isnan(v[run]) & np.isnan(r[run]))
            if not ok.all():
                bad[k] = int((~ok).sum())
        self.assertEqual(bad, {})
        for q in (3, 5):
            for nm in ("H", "L"):
                a = np.asarray(ctx.series[f"m03_pv{nm}{q}"], float)
                self.assertTrue(np.array_equal(a, ref[f"pv{nm}{q}"].to_numpy(float), equal_nan=True))
        self.assertTrue(np.array_equal(ctx.series["m08_erPct"], ref["erPct"].to_numpy(float), equal_nan=True))
        self.assertTrue(np.array_equal(ctx.series["m03_nr7"], ref["nr7"].to_numpy(bool)))
        return es

    @unittest.skipUnless(_have("NQ_1h"), "data-lab file NQ_1h.csv.gz absent")
    def test_nq_1h_2000(self):
        es = self._check("NQ", "1h", 2000, None)
        self.assertEqual(es.m03.counts["engineBars"], 1987)
        self.assertGreater(es.m03.counts["brkS5"], 0)

    @unittest.skipUnless(_have("ES_5m"), "data-lab file ES_5m.csv.gz absent")
    def test_es_5m_window(self):
        es = self._check("ES", "5m", 6000, 2000)
        self.assertGreater(es.m03.counts["mssBull"] + es.m03.counts["mssBear"], 0)


if __name__ == "__main__":
    unittest.main()
