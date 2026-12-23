"""Unit tests of sutr_htf.py (SUT-R M13 Higher-Timeframe Engine). stdlib unittest; run with `python -I`.

Hand-computed fixtures cite the ARCH / MATH section they check. The cross-checks compare the provider with the Phase 5
reference ref_s4_htf_levels (verified against PineTS) on real windows: the D/W/M levels, the flags and the STF/EXE
request times must be bit-identical.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_sutr_htf.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5):
    if p not in sys.path:
        sys.path.insert(0, p)

import datetime as dt  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ref_s4_htf_levels as s4  # noqa: E402
import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_htf as H  # noqa: E402
import sutr_types as T  # noqa: E402

HOUR = 3_600_000
T0 = int(dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)   # Monday 00:00 UTC


def frame(times, highs, lows, closes=None):
    highs = np.asarray(highs, float)
    lows = np.asarray(lows, float)
    closes = (highs + lows) / 2 if closes is None else np.asarray(closes, float)
    return pd.DataFrame({"time": np.asarray(times, np.int64), "open": closes, "high": highs, "low": lows,
                         "close": closes, "volume": np.ones(len(highs))})


def ctx_of(df, sym, tf, inputs=None):
    return E.build_context(df, {"symbol": sym, "tf": tf}, True, inputs, E.Registry())


def run_steps(ctx):
    """series_m13 + step_m13 on every bar (all bars engine bars); returns (series, outputs, state)."""
    S = H.series_m13(ctx)
    ctx.series.update(S)
    es = T.EngineState()
    es.m13 = H.init_m13(ctx)
    outs = [H.step_m13(ctx, es, T.BarView(ctx, i), T.BarOutputs(i=i)) for i in range(ctx.n)]
    return S, outs, es.m13


def htf_fixture(hb_high, hb_low, hb_close=None, per=4):
    """A BTC 1h chart whose 4h (UTC grid, 24x7) bars have the given high/low/close: every 1h sub-bar repeats them."""
    m = len(hb_high)
    hb_close = (np.asarray(hb_high, float) + np.asarray(hb_low, float)) / 2 if hb_close is None else hb_close
    hi = np.repeat(np.asarray(hb_high, float), per)
    lo = np.repeat(np.asarray(hb_low, float), per)
    cl = np.repeat(np.asarray(hb_close, float), per)
    t = T0 + np.arange(m * per, dtype=np.int64) * HOUR
    return frame(t, hi, lo, cl)


CUSTOM_240 = {"style": "Custom", "htfTf": "240", "stfTf": "120", "exeTf": "30", "autoFit": False}


class TestRows(unittest.TestCase):
    """ARCH §17.2 rows and the AI-H1 auto-fit ladder."""

    def rows(self, style, tf, **kw):
        inp = T.Inputs().with_overrides({"style": style, **kw})
        return H.resolve_rows(inp, tf)

    def test_style_defaults(self):
        self.assertEqual(self.rows("Day Trading", "60"), (("D", "240", "60"), 2, False))
        self.assertEqual(self.rows("Scalping", "5"), (("60", "15", "5"), 0, False))
        self.assertEqual(self.rows("Swing", "60"), (("W", "D", "240"), 3, False))

    def test_auto_fit_steps_up(self):
        # Day Trading on a 4h chart: STF 240 <= chart -> lowest rung with STF and HTF above 4h = (W, D, 240)
        self.assertEqual(self.rows("Day Trading", "240"), (("W", "D", "240"), 3, True))
        # Scalping on 1h: HTF 60 <= chart -> (D, 240, 60)
        self.assertEqual(self.rows("Scalping", "60"), (("D", "240", "60"), 2, True))
        # Swing on D: STF D <= chart -> (M, W, D)
        self.assertEqual(self.rows("Swing", "D"), (("M", "W", "D"), 4, True))
        # no rung above a W chart -> the top rung
        self.assertEqual(self.rows("Swing", "W"), (("M", "W", "D"), 4, True))

    def test_exe_is_not_a_trigger_and_auto_fit_off(self):
        # Day Trading on 1h: EXE 60 == chart is discarded, not stepped (ARCH §16.1 R3; R-54 D5)
        self.assertEqual(self.rows("Day Trading", "60")[0], ("D", "240", "60"))
        self.assertEqual(self.rows("Day Trading", "240", autoFit=False), (("D", "240", "60"), 2, False))

    def test_custom_and_unknown(self):
        self.assertEqual(self.rows("Custom", "15", htfTf="4H", stfTf="1H", exeTf="15"), (("240", "60", "15"), 1, False))
        with self.assertRaises(ValueError):
            self.rows("Turbo", "60")


class TestLevels(unittest.TestCase):
    """R4-R6 (ARCH §16.1; MATH F-26; §15 rule 3) on a hand-built 24x7 chart (UTC calendar days)."""

    @classmethod
    def setUpClass(cls):
        n = 24 * 5                       # Monday .. Friday, 1h bars
        k = np.arange(n)
        d, h = k // 24, k % 24
        cls.df = frame(T0 + k * HOUR, 1000 + 10 * d + h, 900 + 10 * d - h)
        cls.ctx = ctx_of(cls.df, "BTC", "60")
        cls.S, cls.outs, cls.st = run_steps(cls.ctx)

    def test_first_day_is_na(self):
        o = self.outs[5]
        self.assertFalse(o.pdValid)
        self.assertIsNone(o.pdT)
        self.assertTrue(np.isnan(o.pdH))
        self.assertFalse(o.newD)

    def test_previous_day_values(self):
        # bar 24 (day 1 00:00): day 0 high = 1000 + 23, low = 900 - 23, time = T0
        o = self.outs[24]
        self.assertTrue(o.pdValid)
        self.assertEqual((o.pdH, o.pdL, o.pdT), (1023.0, 877.0, T0))
        self.assertIsInstance(o.pdT, int)
        # bar 48: day 1 -> 1033 / 887 / T0 + 24h
        o = self.outs[48]
        self.assertEqual((o.pdH, o.pdL, o.pdT), (1033.0, 887.0, T0 + 24 * HOUR))
        self.assertEqual(self.outs[70].pdT, T0 + 24 * HOUR)

    def test_new_period_flag(self):
        # na compares false: the first transition (na -> day 0) is not new; the next ones are (MATH F-26)
        new = [i for i, o in enumerate(self.outs) if o.newD]
        self.assertEqual(new, [48, 72, 96])
        self.assertEqual(self.st.counts["newD"], 3)

    def test_week_and_month_na(self):
        o = self.outs[-1]
        self.assertFalse(o.pwValid)
        self.assertIsNone(o.pwT)
        self.assertFalse(o.pmValid)
        self.assertIsNone(o.pmT)
        self.assertEqual(float(self.S["m13_pdRel"][0]), 2.0)

    def test_equal_relation_uses_own_bar(self):
        # D chart: D == chart -> the chart's own high[1]/low[1]/time[1] (ARCH §16.1 last bullet)
        k = np.arange(10)
        df = frame(T0 + k * 24 * HOUR, 100 + k, 90 - k)
        ctx = ctx_of(df, "BTC", "D")
        S, outs, st = run_steps(ctx)
        self.assertEqual(float(S["m13_pdRel"][0]), 1.0)
        self.assertFalse(outs[0].pdValid)
        self.assertEqual((outs[3].pdH, outs[3].pdL, outs[3].pdT), (102.0, 88.0, T0 + 2 * 24 * HOUR))
        self.assertEqual([i for i, o in enumerate(outs) if o.newD], list(range(2, 10)))
        # rows auto-fit to (M, W, D); the EXE row D == chart is discarded (q why 1)
        self.assertEqual(st.rows, ("M", "W", "D"))
        self.assertTrue(all(o.qWhyE == 1 and o.qE == 0 for o in outs))

    def test_below_relation_is_off(self):
        # a monthly chart: D and W are below -> off (na, flag 0)
        k = np.arange(6)
        times = [int(dt.datetime(2023, 1 + j, 1, tzinfo=dt.timezone.utc).timestamp() * 1000) for j in k]
        ctx = ctx_of(frame(times, 100 + k, 90 - k), "BTC", "M")
        S, outs, _ = run_steps(ctx)
        self.assertEqual(float(S["m13_pdRel"][0]), 0.0)
        self.assertTrue(all(not o.pdValid and o.pdT is None and not o.newD for o in outs))
        self.assertTrue(outs[3].pmValid)


class TestPivotsAndQuality(unittest.TestCase):
    """HTF pivots (MATH F-08, p = 3; AI-H5; R-11 row) and q_k (AI-H3) on a hand-built 4h series."""

    HB = [10, 11, 12, 20, 12, 11, 10, 9, 8, 7, 8, 9, 10, 11, 12, 13]

    @classmethod
    def setUpClass(cls):
        hb_h = np.array(cls.HB, float)
        cls.df = htf_fixture(hb_h, hb_h - 5)
        cls.ctx = ctx_of(cls.df, "BTC", "60", CUSTOM_240)
        cls.S, cls.outs, cls.st = run_steps(cls.ctx)

    def test_rows(self):
        self.assertEqual(self.st.rows, ("240", "120", "30"))
        self.assertFalse(self.st.fitted)

    def test_pivot_high(self):
        # HTF bar 3 (high 20) is a p = 3 pivot confirmed on HTF bar 6; the [1] read delivers it on the first chart bar
        # of HTF bar 7 = chart bar 28; formT = open of HTF bar 3, confT = close of HTF bar 6
        ev = [(i, p) for i, o in enumerate(self.outs) for p in o.pivots if p.row == "HTF" and p.side == 1]
        self.assertEqual(len(ev), 1)
        i, p = ev[0]
        self.assertEqual(i, 28)
        self.assertEqual((p.p, p.price, p.formT, p.confT, p.pivotBar, p.tfSec),
                         (3, 20.0, T0 + 3 * 4 * HOUR, T0 + 7 * 4 * HOUR, -1, 14400))

    def test_pivot_low(self):
        # lows = highs - 5: HTF bar 9 (low 2) confirmed on bar 12, delivered on chart bar 13 * 4 = 52
        ev = [(i, p) for i, o in enumerate(self.outs) for p in o.pivots if p.row == "HTF" and p.side == -1]
        self.assertEqual([(i, p.price, p.formT) for i, p in ev], [(52, 2.0, T0 + 9 * 4 * HOUR)])

    def test_every_pivot_has_a_row(self):
        # ARCH §20.2 R-11: every M13 pivot carries its row
        rows = {p.row for o in self.outs for p in o.pivots}
        self.assertTrue(rows <= {"HTF", "STF"})
        self.assertTrue(all(p.row for o in self.outs for p in o.pivots))

    def test_q_htf(self):
        why = [o.qWhyH for o in self.outs]
        # chart bars 0-3 read HTF bar -1 (na: 2); warming (3) until the first p = 3 pivot pair is on HTF bars <= i - 1
        self.assertEqual(why[:4], [2] * 4)
        self.assertEqual(set(why[4:52]), {3})
        self.assertEqual(set(why[52:]), {0})
        self.assertTrue(all(o.qH == (1.0 if o.qWhyH == 0 else 0.0) for o in self.outs))

    def test_new_htf_flag(self):
        new = [i for i, o in enumerate(self.outs) if o.newHTF]
        self.assertEqual(new, list(range(8, 64, 4)))


class TestStale(unittest.TestCase):
    """AI-H3 stale rule (R-54 HTF_AGE = 2.0) across a data hole (gaps/holes edge case)."""

    def test_hole_makes_the_row_stale(self):
        hb = np.array([10, 11, 12, 20, 12, 11, 10, 9, 8, 7, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39], float)
        df = htf_fixture(hb, hb - 5)
        keep = np.ones(len(df), bool)
        keep[64:68] = False              # HTF bar 16 missing: a 4h hole
        df2 = df[keep].reset_index(drop=True)
        ctx = ctx_of(df2, "BTC", "60", CUSTOM_240)
        S, outs, _ = run_steps(ctx)
        # chart bars of HTF bar 17 read HTF bar 15 (the grid has no bar 16): age = t - open(15) = 8h .. 11h
        j = 64                           # first chart bar after the hole (time T0 + 68h)
        self.assertEqual(int(ctx.time[j]), T0 + 68 * HOUR)
        self.assertEqual(int(S["m13_t1H"][j]), T0 + 60 * HOUR)
        # age 8h is not > 2 * 4h (not stale); 9h .. 11h is stale
        self.assertEqual([outs[j + m].qWhyH for m in range(4)], [0, 4, 4, 4])
        # ARCH §20.2 R-161 (b): no state while stale, the state again when the row is valid (j + 4: HTF bar 17 is
        # read); the held values of R-157 keep the state throughout
        held = [int(S["m13_swH"][i]) or int(S["m13_inH"][i]) for i in range(j, j + 8)]
        self.assertTrue(all(held), held)
        self.assertEqual([o.qH for o in outs[j:j + 8]], [1.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0])
        self.assertEqual([o.sH for o in outs[j:j + 8]], held[:1] + [0] * 3 + held[4:])

    def test_raw_fvg_time_from_the_second_row_bar(self):
        # ARCH §20.2 R-163 (b): the open of the previous row bar with one predecessor; row bar j is read on 4 (j + 1) ..
        hb = np.array([10, 11, 12, 20, 12], float)
        S, _, _ = run_steps(ctx_of(htf_fixture(hb, hb - 5), "BTC", "60", CUSTOM_240))
        want = [np.nan] * 8 + [T0 + j * 4 * HOUR for j in (0, 1, 2) for _ in range(4)]
        np.testing.assert_array_equal(S["m13_rfvT"], want)       # none yet, bar 0: na; bars 1, 2, 3: bars 0, 1, 2
        np.testing.assert_array_equal(S["m13_rfvDir"][4:12], [0.0] * 8)          # no gap on row bars 0 and 1
        self.assertTrue(np.all(np.isnan(S["m13_fvT"][:12])))     # the event form is unchanged

    def test_no_state_while_warming_or_discarded(self):
        # R-161 (b): the close breaks the only pivot (high 20, HTF bar 3) on HTF bar 10, so the internal machine has a
        # state before the first pivot low (HTF bar 9, confirmed on 12) makes the row warm
        hb = np.array([10, 11, 12, 20, 12, 11, 10, 9, 8, 7, 30, 31, 32, 33, 34, 35], float)
        S, outs, _ = run_steps(ctx_of(htf_fixture(hb, hb - 5), "BTC", "60", CUSTOM_240))
        held = [int(S["m13_swH"][i] or S["m13_inH"][i] or 0) for i in range(44, 56)]
        self.assertEqual(held, [1] * 12)
        self.assertEqual([o.qWhyH for o in outs[44:56]], [3] * 8 + [0] * 4)
        self.assertEqual([o.sH for o in outs[44:56]], [0] * 8 + [1] * 4)
        self.assertTrue(all((o.qWhyE, o.sE) == (1, 0) for o in outs))        # EXE 30 on 1h: discarded
        self.assertTrue(all(o.sH == 0 and o.sS == 0 for o in outs[:4]))      # na
        for k in "HSE":
            self.assertTrue(np.all(S["m13_s" + k][S["m13_q" + k] == 0] == 0))


class TestTradingAge(unittest.TestCase):
    """ARCH §20.2 R-82: the HTF age is (time - t1) minus its overlap with the template's scheduled breaks; no template
    and CRYPTO: calendar time; stale iff age > 2.0 tf."""

    NY = ZoneInfo("America/New_York")

    def ms(self, *a):
        return int(dt.datetime(*a, tzinfo=self.NY).timestamp() * 1000)

    def test_cme_monday_d_row(self):
        # Monday 10:00 ET reads Friday's D bar (open Thursday 18:00 ET): calendar 88 h (stale, > 48 h); the weekend
        # Fri 17:00 - Sun 18:00 (49 h) is scheduled, so the trading age is 39 h (current)
        now, t1 = self.ms(2024, 7, 15, 10), self.ms(2024, 7, 11, 18)
        self.assertEqual(H.trading_age([now], [t1], None)[0], 88 * HOUR)
        self.assertEqual(H.trading_age([now], [t1], "CRYPTO")[0], 88 * HOUR)
        self.assertEqual(H.trading_age([now], [t1], "CME")[0], 39 * HOUR)
        self.assertLessEqual(H.trading_age([now], [t1], "CME")[0], H.HTF_AGE * 86_400_000)
        # the daily halt 17:00 - 18:00 ET: a 1h row read at 18:00 whose t1 is 16:00 is one trading hour old
        self.assertEqual(H.trading_age([self.ms(2024, 7, 11, 18)], [self.ms(2024, 7, 11, 16)], "CME")[0], HOUR)
        self.assertTrue(np.isnan(H.trading_age([now], [float("nan")], "CME")[0]))

    def test_stale_flag_on_nq_d_row(self):
        # an NQ 1h chart (CME): with trading-time age the D row is not stale on the Monday bars
        t = [self.ms(2024, 7, 1, 0) + k * HOUR for k in range(24 * 21)]
        t = [x for x in t if pd.Timestamp(x, unit="ms", tz="UTC").tz_convert(self.NY).weekday() < 5
             or (pd.Timestamp(x, unit="ms", tz="UTC").tz_convert(self.NY).weekday() == 6
                 and pd.Timestamp(x, unit="ms", tz="UTC").tz_convert(self.NY).hour >= 18)]
        c = 100.0 + np.sin(np.arange(len(t)) / 5.0) * 5
        ctx = ctx_of(frame(t, c + 1, c - 1, c), "NQ", "60", {"style": "Custom", "htfTf": "D", "stfTf": "240",
                                                              "exeTf": "15", "autoFit": False})
        S = H.series_m13(ctx)
        ages = S["m13_ageCalH"]
        why = S["m13_qWhyH"]
        mon = [i for i, x in enumerate(t) if pd.Timestamp(x, unit="ms", tz="UTC").tz_convert(self.NY).weekday() == 0
               and 9 <= pd.Timestamp(x, unit="ms", tz="UTC").tz_convert(self.NY).hour <= 16 and i > 24 * 8]
        self.assertTrue(mon)
        self.assertTrue(all(ages[i] > 2 * 86_400_000 for i in mon))      # calendar-stale on Mondays
        self.assertTrue(all(why[i] != 4 for i in mon))                    # but not stale in trading time


class TestHtfFvg(unittest.TestCase):
    """HTF FVG (MATH F-11 on HTF bars; AI-H4): A = ta.atr(14) of the HTF series (Wilder RMA, seeded as Pine)."""

    def test_bull_fvg(self):
        hb_h = [101.0] * 15 + [105.0, 110.0, 108.0, 108.0]
        hb_l = [99.0] * 15 + [100.0, 104.0, 103.0, 103.0]
        hb_c = [100.0] * 15 + [102.5, 107.0, 105.5, 105.5]
        ctx = ctx_of(htf_fixture(hb_h, hb_l, np.array(hb_c)), "BTC", "60", CUSTOM_240)
        S, outs, st = run_steps(ctx)
        z = [(i, x) for i, o in enumerate(outs) for x in o.htfFvg]
        self.assertEqual(len(z), 1)
        i, x = z[0]
        # c = 16: lo_16 = 104 > hi_14 = 101; delivered on the first chart bar of HTF bar 17
        self.assertEqual(i, 17 * 4)
        # TR = 2 for bars 0-14, ATR_13 = 2 (SMA seed), ATR_14 = 2, TR_15 = 5 -> 31/14, TR_16 = 7.5 -> 508/196
        self.assertAlmostEqual(x.formAtr, 508.0 / 196.0, places=12)
        self.assertEqual((x.kind, x.dir, x.top, x.bottom, x.formT, x.confT, x.confBar, x.tfSec),
                         (T.KD_FVG_UP, 1, 104.0, 101.0, T0 + 15 * 4 * HOUR, T0 + 17 * 4 * HOUR, 68, 14400))
        self.assertEqual(x.ce, 102.5)
        self.assertEqual(st.counts["fvg"], 1)

    def test_m13_compare_switch(self):
        # ARCH §20.2 R-72 (rulings F-4): "m13_compare" = "raw" compares the HTF FVG operands as raw doubles (PineTS),
        # "tv9" (default) rounds both to nine digits first; na compares false in both
        a = np.array([1.0 + 1e-11, 1.0 + 1e-6, np.nan, 2.0])
        b = np.array([1.0, 1.0, 1.0, np.nan])
        np.testing.assert_array_equal(H._cmp_raw(a, ">", b), [True, True, False, False])
        np.testing.assert_array_equal(rc.cmp9(a, ">", b), [False, True, False, False])
        np.testing.assert_array_equal(H._cmp_raw(b, ">=", a), [False, False, False, False])
        np.testing.assert_array_equal(rc.cmp9(b, ">=", a), [True, False, False, False])
        hb_h = [101.0] * 15 + [105.0, 110.0, 108.0, 108.0]
        hb_l = [99.0] * 15 + [100.0, 104.0, 103.0, 103.0]
        hb_c = [100.0] * 15 + [102.5, 107.0, 105.5, 105.5]
        df = htf_fixture(hb_h, hb_l, np.array(hb_c))
        tv9 = ctx_of(df, "BTC", "60", CUSTOM_240)
        raw = E.build_context(df, {"symbol": "BTC", "tf": "60", "m13_compare": "raw"}, True, CUSTOM_240, E.Registry())
        S0, S1 = H.series_m13(tv9), H.series_m13(raw)
        self.assertEqual(int(np.sum(~np.isnan(S0["m13_fvDir"]))), 4)          # one HTF FVG, read on its 4 chart bars
        for k in ("m13_fvDir", "m13_fvTop", "m13_fvBot"):
            np.testing.assert_array_equal(S0[k], S1[k], k)
        self.assertEqual(set(S0), set(S1))
        for k in S0:                        # pivots, structure state, levels: no near-tie on this grid either
            np.testing.assert_array_equal(S0[k], S1[k], k)
        bad = E.build_context(df, {"symbol": "BTC", "tf": "60", "m13_compare": "tv8"}, True, CUSTOM_240, E.Registry())
        with self.assertRaises(ValueError):
            H.series_m13(bad)

    def test_no_fvg_while_atr_is_na(self):
        # a geometric gap on HTF bar 2 (lo 102 > hi_0 101) before ta.atr(14) exists: na comparisons are false (§0.3)
        hb_h = [101.0, 103.0, 106.0, 107.0, 108.0, 109.0]
        hb_l = [99.0, 100.0, 102.0, 103.0, 104.0, 105.0]
        ctx = ctx_of(htf_fixture(hb_h, hb_l), "BTC", "60", CUSTOM_240)
        S, outs, _ = run_steps(ctx)
        self.assertEqual(sum(len(o.htfFvg) for o in outs), 0)
        self.assertTrue(np.all(np.isnan(S["m13_fvDir"])))


class TestDstAndNotImplemented(unittest.TestCase):

    def test_cme_daily_open_across_dst(self):
        """The CME D request (run_pinets.mjs --agg session, 17:00 America/Chicago) keeps its local open across the
        2025-11-02 DST change: every pdT is 17:00 Chicago (ARCH §16.1; ref_s4 SessionClock)."""
        full = rc.load(("NQ", "1h"))
        t = full["time"].to_numpy(np.int64) if "time" in full.columns else full["openTime"].to_numpy(np.int64)
        a = int(np.searchsorted(t, int(dt.datetime(2025, 10, 20, tzinfo=dt.timezone.utc).timestamp() * 1000)))
        b = int(np.searchsorted(t, int(dt.datetime(2025, 11, 15, tzinfo=dt.timezone.utc).timestamp() * 1000)))
        df = full.iloc[a:b].reset_index(drop=True)
        ctx = ctx_of(df, "NQ", "60")
        S, outs, _ = run_steps(ctx)
        chi = ZoneInfo("America/Chicago")
        pdts = sorted({o.pdT for o in outs if o.pdT is not None})
        # the first D bar is partial (the window starts mid-session): its open is the window's first chart bar
        self.assertEqual(pdts[0], int(ctx.time[0]))
        pdts = pdts[1:]
        self.assertGreater(len(pdts), 15)
        loc = {dt.datetime.fromtimestamp(x / 1000, chi).strftime("%H:%M") for x in pdts}
        self.assertEqual(loc, {"17:00"})
        utc = {dt.datetime.fromtimestamp(x / 1000, dt.timezone.utc).strftime("%H:%M") for x in pdts}
        self.assertEqual(utc, {"22:00", "23:00"})          # CDT before, CST after the change

    def test_ref_symbol_not_implemented(self):
        ctx = ctx_of(htf_fixture([10.0] * 4, [9.0] * 4), "BTC", "60", {"refSymbol": True})
        with self.assertRaises(NotImplementedError) as cm:
            H.series_m13(ctx)
        self.assertIn("R8", str(cm.exception))

    def test_step_requires_state(self):
        ctx = ctx_of(htf_fixture([10.0] * 4, [9.0] * 4), "BTC", "60")
        ctx.series.update(H.series_m13(ctx))
        with self.assertRaises(TypeError):
            H.step_m13(ctx, T.EngineState(), T.BarView(ctx, 0), T.BarOutputs(i=0))


class TestRowStateP3(unittest.TestCase):
    """Verifier regression (AI-H2): s_k = the C-16 swing machine on p = 3 HTF pivots, or I(3) while it is 0 (ARCH
    §17.4 "HTF bias p = 3", MATH F-08 "HTF rows use p = 3", REG HTF-01, ledger C-16). The first version ran the
    swing machine on p = 5 pivots; on this fixture S(5) INITs bearish on HTF bar 13 while S(3) stays bullish."""

    # HTF (4h) bars (high, low, close). p = 3 highs: bar 3 (17), bar 8 (16; not p = 5: bar 3 is higher);
    # p = 3 / p = 5 low: bar 5 (10). Bar 12 closes 17 > 16 (latest p = 3 high, visible from bar 12) -> S(3) INIT +1,
    # protected low P_L = min(low[8..12]) = 8.5. Bar 13 closes 9: not < 8.5, S(3) stays +1; S(5) has no swing high
    # and its latest swing low is bar 5 (10), so 9 < 10 INITs S(5) at -1 (and I(3) breaks the p = 3 low: -1).
    BARS = [(15, 13, 14), (16, 14, 15), (16.5, 14, 15), (17, 13, 14), (14, 12, 13), (13, 10, 11), (14, 11, 13),
            (15, 12, 14), (16, 13, 15), (15, 12, 13), (14, 11, 12), (13, 8.5, 12), (18, 12, 17), (13, 8, 9),
            (12, 9, 10), (12, 9, 10), (12, 9, 10)]

    def test_swing_machine_uses_p3(self):
        hb_h, hb_l, hb_c = (np.array([b[k] for b in self.BARS], float) for k in range(3))
        ctx = ctx_of(htf_fixture(hb_h, hb_l, hb_c), "BTC", "60", CUSTOM_240)
        S, outs, _ = run_steps(ctx)
        s = [o.sH for o in outs]
        # [1] read: chart bars of HTF bar j report the state after HTF bar j - 1
        self.assertEqual(s[:52], [0] * 52)          # HTF bars 0-11: no break yet
        self.assertEqual(s[52:56], [1] * 4)         # HTF bar 12: S(3) INIT +1
        self.assertEqual(s[56:68], [1] * 12)        # HTF bars 13-15: S(3) = +1 (S(5) would give -1)
        self.assertTrue(all(o.qWhyH == 0 for o in outs[52:]))
        self.assertEqual(H.STATE_SWING_P, 3)

    def test_real_data_matches_s3_or_i3(self):
        # NQ 1h, 2,000 bars, D and 240 rows: the state is (S(3) if S(3) != 0 else I(3)) of HTF bar i - 1, built here from
        # the HTF bars the request model sees (ref_s4 HtfProvider, find_sec_context_idx)
        import ref_s5_structure as s5
        df = rc.load(("NQ", "1h"), bars=2000)
        ctx = ctx_of(df, "NQ", "60")
        S = H.series_m13(ctx)
        prov = s4.HtfProvider(H._chart_bars(ctx), "60", H._info(ctx))
        for k, row in (("H", "D"), ("S", "240")):
            hb = prov.full(row)
            p3 = s5.pivots_f08(hb.high, hb.low, 3)
            ss = s5.structure_swing(hb.high, hb.low, hb.close, p3)["st"]
            si = s5.structure_internal(hb.high, hb.low, hb.close, p3)["st"]
            s3 = np.where(ss != 0, ss, si)
            d = s4.find_sec_context_idx(ctx.time, ctx.closeTime, hb.open_time, hb.close_time) - 1
            want = np.where(d >= 0, s3[np.maximum(d, 0)], 0).astype(float)
            # R-161 (b): s_k is that state while q_k = 1 and 0 otherwise; the held machines (R-157) give it on every bar
            sw, si_ = np.nan_to_num(S[f"m13_sw{k}"]), np.nan_to_num(S[f"m13_in{k}"])
            np.testing.assert_array_equal(np.where(sw != 0, sw, si_), want, err_msg=row)
            np.testing.assert_array_equal(np.asarray(S[f"m13_s{k}"], float), np.where(S[f"m13_q{k}"] == 1, want, 0.0),
                                          err_msg=row)


class TestCrossCheckS4(unittest.TestCase):
    """Bit-identical cross-check against ref_s4_htf_levels.htf_levels on real windows (D/W/M levels and flags, the
    240 and 60 requests' time[1] and new-period flags of the STF / EXE rows)."""

    def check(self, sym, tf, ptf, n=2000):
        df = rc.load((sym, tf), bars=n)
        ctx = ctx_of(df, sym, ptf)
        S, outs, st = run_steps(ctx)
        ref, _ = s4.htf_levels(df, ptf, s4.symbol_info(sym))
        for pre, flag in (("pd", "newD"), ("pw", "newW"), ("pm", "newM")):
            for c in ("H", "L", "T"):
                np.testing.assert_array_equal(S[f"m13_{pre}{c}"], ref[pre + c].to_numpy(float), err_msg=pre + c)
            np.testing.assert_array_equal(S[f"m13_{pre}New"] > 0, ref[flag].to_numpy() == 1, err_msg=flag)
            got = np.array([getattr(o, flag) for o in outs])
            np.testing.assert_array_equal(got, ref[flag].to_numpy() == 1)
        for k, tfx in zip(("H", "S", "E"), st.rows):
            col = f"t1_{tfx}"
            if col in ref.columns and s4.tf_relation(tfx, ptf) == "above":
                np.testing.assert_array_equal(S[f"m13_t1{k}"], ref[col].to_numpy(float), err_msg=col)
                np.testing.assert_array_equal(S[f"m13_new{k}"] > 0, ref[f"new_{tfx}"].to_numpy() == 1)
        # pdT is the int of the request's time[1] wherever the level is valid
        for o, t1 in zip(outs, ref["pdT"].to_numpy(float)):
            if o.pdValid:
                self.assertEqual(o.pdT, int(t1))
        return st

    def test_nq_1h(self):
        st = self.check("NQ", "1h", "60")
        self.assertGreater(st.counts["pivHTF"], 0)

    def test_es_5m(self):
        self.check("ES", "5m", "5")

    def test_btc_1h(self):
        self.check("BTC", "1h", "60")


if __name__ == "__main__":
    unittest.main(verbosity=1)
