"""Unit tests of sutr_foundation (M02 Instrument Normalisation and M01 Data Integrity, ARCH §4.2 E0).

Every expected value is worked out by hand from ARCH (§3.1 rows 01-02, §4.2 E0, §6.3, §11.1, §11.3, §13.1, §14 class
14, §20.2 R-22, R-25, R-30, R-38, R-47, R-53, R-60), MATH (§0.3, F-01..F-07, F-22) and REG DQ-02; the comment on each
test names the rule. Readings RF-1..RF-15 are the ones listed in the sutr_foundation docstring. The cross-checks at
the end compare the parts SUT-R adapts (rather than imports) with the Phase 5 references on real data-lab windows:
bit-identical or within 1e-9 relative (README rule; VALIDATION_PLAN §1.1).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_foundation.py -v
"""
import datetime as _dt
import math
import os
import sys
import unittest
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5_REF = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, HERE, P5_REF):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import sutr_engine as E  # noqa: E402
import sutr_foundation as F  # noqa: E402
import sutr_types as T  # noqa: E402

H1 = 3_600_000
M1 = 60_000
NAN = float("nan")
NY = ZoneInfo("America/New_York")
DATA = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "data"))
T0 = 1_767_571_200_000          # 2026-01-05 00:00 UTC (a Monday); continuous 1h bars for the CRYPTO fixtures


def et(y, mo, d, hh, mm=0):
    """Epoch ms of a New York wall-clock time (DST from the IANA database)."""
    return int(_dt.datetime(y, mo, d, hh, mm, tzinfo=NY).timestamp() * 1000)


def bar(o, h, l, c, t, v=1.0, ct=None):
    return {"open": o, "high": h, "low": l, "close": c, "volume": v, "openTime": t,
            "closeTime": t + H1 if ct is None else ct}


def flat_bars(n, r=1.0, t0=T0, close=100.0):
    """Close constant, range r: TR = r on every bar (|h - C[1]| = r/2 < r), bar 0 TR = h - l = r (F-01)."""
    return [bar(close, close + r / 2, close - r / 2, close, t0 + i * H1) for i in range(n)]


def make_ctx(candles, symbol="BTC", tf="60", symbol_info=None, inputs=None, extra=None):
    sc = {"symbol": symbol, "tf": tf}
    if symbol_info:
        sc["symbol_info"] = symbol_info
    sc.update(extra or {})
    ctx = E.build_context(candles, sc, True, inputs)
    for name, v in F.series_m02(ctx).items():
        ctx.series[name] = v
        ctx.seriesOwner[name] = "M02"
    for name, v in F.series_m01(ctx).items():
        ctx.series[name] = v
        ctx.seriesOwner[name] = "M01"
    return ctx


def run_steps(ctx, es=None):
    """The E0 call sites of sutr_engine (step_m02 then step_m01 on every confirmed dataOK bar)."""
    es = es or T.EngineState()
    if es.m01 is None:
        es.m01 = F.init_m01(ctx)
    outs = {}
    for i in range(ctx.n):
        if bool(ctx.confirmed[i]) and bool(ctx.series["dataOK"][i]):
            bv = T.BarView(ctx, i)
            bo = T.BarOutputs(i=i)
            bo.m02 = F.step_m02(ctx, es, bv, bo)
            bo.m01 = F.step_m01(ctx, es, bv, bo)
            outs[i] = bo
    return es, outs


def rma_hand(x, n):
    """Pine ta.rma by hand (MATH F-02; REF ta.rma): na before the n-th value, then the SMA seed, then
    alpha * src + (1 - alpha) * prev with alpha = 1/n."""
    out, s = [NAN] * len(x), None
    for k, v in enumerate(x):
        if k == n - 1:
            s = sum(x[:n]) / n
            out[k] = s
        elif k >= n:
            s = (1.0 / n) * v + (1.0 - 1.0 / n) * s
            out[k] = s
    return out


def rel(a, b):
    return abs(a - b) / max(abs(b), 1e-300)


# =====================================================================================================================
# M02: TR, ATR14 / ATR100 / ATR200 seeding, atrE, lvr, uBl (MATH F-01..F-03; ARCH §20.2 R-53)
# =====================================================================================================================


class TestM02Series(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # r_k = 1 + (k mod 3) = 1, 2, 3, 1, 2, 3, ...; close constant so TR_k = r_k (F-01)
        cls.r = [1.0 + (k % 3) for k in range(260)]
        cls.ctx = make_ctx([bar(100, 100 + r / 2, 100 - r / 2, 100, T0 + k * H1) for k, r in enumerate(cls.r)])
        cls.s = cls.ctx.series

    def test_tr_bar0_and_later(self):
        # F-01: TR = ta.tr(true): bar 0 = high - low; later max(h - l, |h - C1|, |l - C1|) = r_k here
        self.assertEqual(self.s["tr"][0], 1.0)
        self.assertEqual(list(self.s["tr"][:6]), [1.0, 2.0, 3.0, 1.0, 2.0, 3.0])

    def test_atr14_seed_and_first_update(self):
        # F-02: A first valid at bar 13 = SMA of TR_0..13 = (4 * 6 + 1 + 2) / 14 = 27/14; bar 14: 3/14 + 13/14 * 27/14
        # = 393/196 (Wilder RMA seeded as Pine)
        a = self.s["atr14"]
        self.assertTrue(np.isnan(a[12]))
        self.assertAlmostEqual(a[13], 27 / 14, places=14)
        self.assertAlmostEqual(a[14], 393 / 196, places=14)
        hand = rma_hand(self.r, 14)
        for k in range(13, 260):
            self.assertLess(rel(a[k], hand[k]), 1e-12)

    def test_atr100_atr200_seed(self):
        # F-02: A-bar first valid at bar 99 = (33 * 6 + 1) / 100 = 1.99; ATR200 at bar 199 = (66 * 6 + 1 + 2) / 200
        self.assertTrue(np.isnan(self.s["atr100"][98]))
        self.assertAlmostEqual(self.s["atr100"][99], 1.99, places=14)
        self.assertTrue(np.isnan(self.s["atr200"][198]))
        self.assertAlmostEqual(self.s["atr200"][199], 399 / 200, places=14)

    def test_atrE_fallback(self):
        # R-53 (RF-14): atrE = A while ATR200 is na (bars 13-198), then max(A, ATR200); na while A is na
        a, f, e = self.s["atr14"], self.s["atr200"], self.s["atrE"]
        self.assertTrue(np.isnan(e[12]))
        self.assertEqual(e[13], a[13])
        self.assertEqual(e[198], a[198])
        self.assertEqual(e[199], max(a[199], f[199]))
        self.assertEqual(e[259], max(a[259], f[259]))

    def test_lvr_ubl(self):
        # F-03: lvr = ln(A / A-bar), uBl = sqrt(A A-bar), na until A-bar is valid (bar 99)
        a, b = self.s["atr14"], self.s["atr100"]
        self.assertTrue(np.isnan(self.s["lvr"][98]) and np.isnan(self.s["uBl"][98]))
        self.assertLess(rel(self.s["lvr"][99], math.log(a[99] / 1.99)), 1e-12)
        self.assertLess(rel(self.s["uBl"][99], math.sqrt(a[99] * 1.99)), 1e-12)
        self.assertLess(rel(self.s["lvr"][200], math.log(a[200] / b[200])), 1e-12)

    def test_lvr_na_when_atr_zero(self):
        # F-03 guard (MATH §0.3): A = 0 (flat bars) -> lvr and uBl na, never -inf
        ctx = make_ctx([bar(100, 100, 100, 100, T0 + k * H1) for k in range(120)])
        self.assertEqual(ctx.series["atr14"][119], 0.0)
        self.assertTrue(np.isnan(ctx.series["lvr"][119]) and np.isnan(ctx.series["uBl"][119]))

    def test_na_high_is_skipped_by_rma(self):
        # F-02 / REF ta.rma: an na TR (high na) leaves the average unchanged and gives na on that bar
        bars = flat_bars(40)
        bars[20]["high"] = None
        ctx = make_ctx(bars)
        a = ctx.series["atr14"]
        self.assertTrue(np.isnan(ctx.series["tr"][20]))
        self.assertTrue(np.isnan(a[20]))
        self.assertEqual(a[21], (1.0 / 14) * 1.0 + (1.0 - 1.0 / 14) * a[19])


class TestM02Step(unittest.TestCase):

    def _m02(self, symbol, tf="60", symbol_info=None):
        ctx = make_ctx(flat_bars(30), symbol=symbol, tf=tf, symbol_info=symbol_info)
        _, outs = run_steps(ctx)
        return ctx, outs

    def test_binds_bar_values(self):
        # ARCH §3.1 row 02: the E0 output binds the Phase A values of the bar; atrE through atr_e (R-53)
        ctx, outs = self._m02("NQ")
        o = outs[20].m02
        self.assertIsInstance(o, T.M02Out)
        self.assertEqual(o.atr14, ctx.series["atr14"][20])
        self.assertEqual(o.atrE, T.atr_e(ctx.series["atr14"][20], NAN))
        self.assertEqual(o.tr, 1.0)
        self.assertTrue(math.isnan(o.lvr))           # A-bar na before bar 99

    def test_tick_value_and_tf_group(self):
        # MATH §0.2 TV = mintick * pointvalue (NQ 0.25 * 20 = 5); F-05 TF group <= 900 s
        _, outs = self._m02("NQ")
        self.assertEqual(outs[13].m02.tickVal, 5.0)
        self.assertFalse(outs[13].m02.tfGroupLe15)
        for tf, want in (("15", True), ("5", True), ("30", False), ("240", False)):
            _, o = self._m02("NQ", tf=tf)
            self.assertEqual(o[13].m02.tfGroupLe15, want, tf)

    def test_asset_class_r22(self):
        # F-05 / R-22: root sets only for syminfo.type == "futures"; a stock whose root is CL is OTHER
        cases = [("NQ", None, T.AssetClass.EQIDX), ("CL", None, T.AssetClass.ENERGY), ("GC", None, T.AssetClass.METALS),
                 ("BTC", None, T.AssetClass.CRYPTO), ("EURUSD", None, T.AssetClass.OTHER),
                 ("CL", {"type": "stock", "prefix": "NYSE"}, T.AssetClass.OTHER),
                 ("ES", {"prefix": "EUREX", "root": "FDAX"}, T.AssetClass.OTHER)]
        for sym, over, want in cases:
            _, o = self._m02(sym, symbol_info=over)
            self.assertEqual(o[13].m02.assetClass, int(want), (sym, over))


# =====================================================================================================================
# M01 Phase A: dataOK, warm, GAP (MATH F-06, F-07; ARCH §4.2 E0; RT_pine P-20)
# =====================================================================================================================


class TestM01Series(unittest.TestCase):

    def test_dataok_starts_with_atr_and_excludes_warmup(self):
        # ARCH §4.2 E0 / P-20: dataOK = OHLC and time valid and A valid and > 0; no warm-up inside it
        ctx = make_ctx(flat_bars(600))
        d = ctx.series["dataOK"]
        self.assertFalse(d[12])
        self.assertTrue(d[13])
        self.assertTrue(d[100])
        self.assertTrue(d[599])
        self.assertFalse(ctx.series["warm"][100])

    def test_dataok_false_when_atr_zero_or_na_input(self):
        # MATH §0.3: A = 0 -> dataOK false (division guard); an na close -> dataOK false on that bar only
        bars = [bar(100, 100, 100, 100, T0 + k * H1) for k in range(30)] + flat_bars(20, t0=T0 + 30 * H1)
        ctx = make_ctx(bars)
        d = ctx.series["dataOK"]
        self.assertEqual(ctx.series["atr14"][29], 0.0)
        self.assertFalse(d[29])
        self.assertTrue(d[30])                       # TR_30 = 1 -> A_30 = 1/14 > 0
        bars = flat_bars(40)
        bars[25]["close"] = None
        ctx = make_ctx(bars)
        self.assertFalse(ctx.series["dataOK"][25])
        self.assertTrue(ctx.series["dataOK"][24] and ctx.series["dataOK"][26])

    def test_warm_512_513(self):
        # F-07: warm = bar_index >= 513 (0-based)
        ctx = make_ctx(flat_bars(520))
        w = ctx.series["warm"]
        self.assertFalse(w[512])
        self.assertTrue(w[513])

    def test_gap_strict_tv9_and_na(self):
        # F-06: GAP_t = abs(O_t - C_{t-1}) > 4 A_{t-1} (strict); tv9 nine-digit compare (RF-15); false while A[1] na
        n = 120
        bars = flat_bars(n)
        bars[5]["open"] = 150.0                     # huge gap, but A_4 is na -> no GAP
        bars[5]["high"] = 150.5

        def a_prev(k):
            sub = make_ctx(bars[:k])
            return float(sub.series["atr14"][k - 1]), float(sub.close[k - 1])

        for k, extra in ((30, 0.0), (60, 1e-12), (90, 1e-6)):
            a, c = a_prev(k)
            o = c + 4.0 * a + extra
            bars[k] = bar(o, o + 0.5, o - 0.5, o, bars[k]["openTime"])
            for j in range(k + 1, n):              # keep the later bars at the new level
                bars[j] = bar(o, o + 0.5, o - 0.5, o, bars[j]["openTime"])
        g = make_ctx(bars).series["gapBar"]
        self.assertFalse(g[0])
        self.assertFalse(g[5])
        self.assertFalse(g[30])                     # exactly 4 A[1]: not a GAP (strict)
        self.assertFalse(g[60])                     # 4 A[1] + 1e-12: equal after nine-digit rounding
        self.assertTrue(g[90])                      # 4 A[1] + 1e-6
        self.assertEqual(int(g.sum()), 1)
        import ref_s3_atr as S3                     # the fixture pins tv9: a raw float compare flags bar 60
        ctx = make_ctx(bars)
        self.assertTrue(S3.gap_bar(ctx.open, ctx.close, ctx.series["atr14"], 4.0, "raw")[60])

    def test_engine_start_not_implemented(self):
        # RF-13: Inputs.engineStart has no ARCH-defined interaction with the seeds and the warm-up
        ctx = E.build_context(flat_bars(20), {"symbol": "BTC", "tf": "60"}, True, {"engineStart": T0 + 5 * H1})
        for name, v in F.series_m02(ctx).items():
            ctx.series[name] = v
        with self.assertRaises(NotImplementedError):
            F.series_m01(ctx)


# =====================================================================================================================
# HOLE (MATH F-06; REG DQ-02; ARCH §20.2 R-25 as corrected by R-60; RF-1, RF-2)
# =====================================================================================================================


def holes(opens, template, closes=None):
    o = np.array(opens, dtype=np.int64)
    c = o + H1 if closes is None else np.array(closes, dtype=np.int64)
    return [bool(x) for x in F.hole_flags(o, c, template)]


class TestHole(unittest.TestCase):

    def test_cme_daily_halt_is_scheduled(self):
        # CME Mon 16:00 bar closes 17:00, next opens 18:00: the gap is the 17:00-18:00 ET halt -> net 0
        t = [et(2026, 3, 2, 15), et(2026, 3, 2, 16), et(2026, 3, 2, 18)]
        self.assertEqual(holes(t, "CME"), [False, False, False])
        self.assertEqual(holes(t, None), [False, False, False])     # 1 h raw

    def test_exactly_four_hours_is_not_a_hole(self):
        # "> 4 h" is strict (R-60): close 02:00 -> open 06:00 = 4.0 h; 06:01 -> 4 h 1 min is a HOLE
        self.assertEqual(holes([et(2026, 3, 3, 1), et(2026, 3, 3, 6)], "CME"), [False, False])
        self.assertEqual(holes([et(2026, 3, 3, 1), et(2026, 3, 3, 6, 1)], "CME"), [False, True])
        self.assertEqual(holes([et(2026, 3, 3, 1), et(2026, 3, 3, 6, 1)], "CRYPTO"), [False, True])

    def test_cme_holiday_halt_nets_four_hours(self):
        # R-60: trading stops 12:00 CT (13:00 ET), resumes at the usual 18:00 ET reopen: 5 h raw - 1 h halt = 4.0 h
        t = [et(2026, 3, 4, 12), et(2026, 3, 4, 18)]
        self.assertEqual(holes(t, "CME"), [False, False])
        self.assertEqual(holes(t, None), [False, True])               # no template: every > 4 h gap

    def test_full_day_closure_is_a_hole(self):
        # R-60: Wed 13:00 ET close -> Thu 18:00 ET = 29 h raw - Wed and Thu halts (2 h) = 27 h > 4 h
        self.assertEqual(holes([et(2026, 3, 4, 12), et(2026, 3, 5, 18)], "CME"), [False, True])

    def test_dst_weekends_are_scheduled(self):
        # CME weekend Fri 17:00 ET -> Sun 18:00 ET across both DST switches (48 h in spring, 50 h in autumn): net 0
        spring = [et(2026, 3, 6, 16), et(2026, 3, 8, 18)]
        autumn = [et(2025, 10, 31, 16), et(2025, 11, 2, 18)]
        self.assertEqual((spring[1] - spring[0] - H1) // H1, 48)
        self.assertEqual((autumn[1] - autumn[0] - H1) // H1, 50)
        self.assertEqual(holes(spring, "CME"), [False, False])
        self.assertEqual(holes(autumn, "CME"), [False, False])
        self.assertEqual(holes(spring, None), [False, True])

    def test_close_inside_halt(self):
        # trading time is flat inside a break: a bar closing at 17:30 ET (inside the halt) and an 18:00 open -> 0
        t = [et(2026, 3, 2, 16, 30), et(2026, 3, 2, 18)]
        self.assertEqual(holes(t, "CME", closes=[et(2026, 3, 2, 17, 30), et(2026, 3, 2, 19)]), [False, False])

    def test_fx_has_no_daily_halt(self):
        # FX: weekend Fri 17:00 -> Sun 17:00 New York only; close 16:00 -> open 21:00 = 5 h is a HOLE on FX but nets
        # 4 h on CME (17:00-18:00 halt)
        self.assertEqual(holes([et(2026, 3, 6, 16), et(2026, 3, 8, 17)], "FX"), [False, False])
        self.assertEqual(holes([et(2026, 3, 6, 16), et(2026, 3, 8, 18)], "FX"), [False, False])   # 1 h net
        self.assertEqual(holes([et(2026, 3, 2, 15), et(2026, 3, 2, 21)], "FX"), [False, True])
        self.assertEqual(holes([et(2026, 3, 2, 15), et(2026, 3, 2, 21)], "CME"), [False, False])

    def test_equity_early_close_and_closure(self):
        # EQUITY: overnight 16:00 -> 09:30; a 13:00 early close nets 3.0 h (R-60 example), a missing day 6.5 h
        self.assertEqual(holes([et(2026, 3, 4, 12), et(2026, 3, 5, 9, 30)], "EQUITY"), [False, False])
        self.assertEqual(holes([et(2026, 3, 4, 15), et(2026, 3, 5, 9, 30)], "EQUITY"), [False, False])
        self.assertEqual(holes([et(2026, 3, 4, 15), et(2026, 3, 6, 9, 30)], "EQUITY"), [False, True])
        self.assertEqual(holes([et(2026, 3, 6, 15), et(2026, 3, 9, 9, 30)], "EQUITY"), [False, False])   # weekend

    def test_bar0_never(self):
        self.assertEqual(holes([et(2026, 3, 2, 15)], "CME"), [False])
        self.assertEqual(holes([], "CME"), [])

    def test_series_uses_template_input_and_close_time(self):
        # RF-1: HOLE reads time_close[t-1] from the bars: open 01:00, close 01:30 (truncated), next open 05:45 ->
        # 4 h 15 min (HOLE); with time + tf (02:00) it would be 3 h 45 min
        t0 = et(2026, 3, 3, 1)
        bars = [bar(100, 100.5, 99.5, 100, t0, ct=t0 + 30 * M1), bar(100, 100.5, 99.5, 100, t0 + 285 * M1)]
        self.assertEqual(list(make_ctx(bars).series["holeBar"]), [False, True])
        bars[0]["closeTime"] = t0 + H1
        self.assertEqual(list(make_ctx(bars).series["holeBar"]), [False, False])
        # RF-2: NQ (CME by the R-30 map) vs the same bars with a EUREX prefix (no template) vs the input "crypto"
        t = [et(2026, 3, 4, 11), et(2026, 3, 4, 12), et(2026, 3, 4, 18)]
        bars = [bar(100, 100.5, 99.5, 100, x) for x in t]
        self.assertEqual(list(make_ctx(bars, symbol="NQ").series["holeBar"]), [False, False, False])
        self.assertEqual(list(make_ctx(bars, symbol="NQ", symbol_info={"prefix": "EUREX"}).series["holeBar"]),
                         [False, False, True])
        self.assertEqual(list(make_ctx(bars, symbol="NQ", inputs={"sessTemplate": "crypto"}).series["holeBar"]),
                         [False, False, True])
        self.assertEqual(list(make_ctx(bars, symbol="BTC", inputs={"sessTemplate": "CME"}).series["holeBar"]),
                         [False, False, False])


# =====================================================================================================================
# M01 E0 step: integrity window, warm text, stdChart, dq states (ARCH §3.1 row 01, §6.3, §11.1, §11.3, §13.1, §14)
# =====================================================================================================================


class TestM01Step(unittest.TestCase):

    def test_integ_window_counts_non_engine_bars(self):
        # MATH F-06 integInH on (t - H, t]; RF-3: a HOLE on bar 5 (dataOK false: A na) still counts; R-38: the
        # share's denominator is H from the start. H = 20 (horizon 20).
        bars = flat_bars(80)
        for k in range(5, 80):
            bars[k]["openTime"] += 5 * H1             # 5 h gap before bar 5 -> HOLE (CRYPTO: raw > 4 h)
            bars[k]["closeTime"] += 5 * H1
        bars[40] = bar(105, 105.5, 104.5, 105, bars[40]["openTime"], ct=bars[40]["closeTime"])   # GAP at 40
        for k in range(41, 80):
            bars[k] = bar(105, 105.5, 104.5, 105, bars[k]["openTime"], ct=bars[k]["closeTime"])
        ctx = make_ctx(bars, inputs={"horizon": "20"})
        self.assertEqual(ctx.H, 20)
        self.assertTrue(ctx.series["holeBar"][5] and ctx.series["gapBar"][40])
        self.assertFalse(ctx.series["dataOK"][5])
        _, outs = run_steps(ctx)
        self.assertTrue(outs[13].m01.integInH)        # bars 0..13 include bar 5
        self.assertEqual(outs[13].m01.integShareH, 1 / 20)
        self.assertTrue(outs[24].m01.integInH)        # (4, 24] holds bar 5
        self.assertFalse(outs[25].m01.integInH)       # (5, 25] does not
        self.assertFalse(outs[39].m01.integInH)
        self.assertTrue(outs[40].m01.integInH)
        self.assertTrue(outs[59].m01.integInH)
        self.assertFalse(outs[60].m01.integInH)
        self.assertEqual(outs[59].m01.integShareH, 1 / 20)

    def test_warm_text_and_std_chart(self):
        # F-07 / RF-11: "warming up {bar_index}/513" until bar 513; RF-12: stdChart from the scenario (R-47)
        ctx = make_ctx(flat_bars(515))
        _, outs = run_steps(ctx)
        self.assertEqual(outs[412].m01.warmText, "warming up 412/513")
        self.assertFalse(outs[512].m01.warm)
        self.assertEqual(outs[512].m01.warmText, "warming up 512/513")
        self.assertTrue(outs[513].m01.warm)
        self.assertEqual(outs[513].m01.warmText, "")
        self.assertTrue(outs[513].m01.stdChart)
        self.assertEqual(outs[100].m01.dq["volatility"], int(T.DQ.WARMING))
        self.assertEqual(outs[513].m01.dq["volatility"], int(T.DQ.OK))
        for v, want in ((False, False), ("false", False), (True, True), (0, False)):
            ctx = make_ctx(flat_bars(20), extra={"chart_is_standard": v})
            _, outs = run_steps(ctx)
            self.assertEqual(outs[13].m01.stdChart, want, v)

    def test_dq_costs(self):
        # §11.1 / §6.3 / §13.1 (RF-6): futures preset -> ESTIMATED (DEGRADED); crypto -> DEGRADED; FX on Auto ->
        # INCOMPLETE (BLOCKED, "enter costs"); Manual -> OK; a stock with root ES gets no preset (R-22 rule of §11.1)
        cases = [("NQ", None, None, T.DQ.DEGRADED), ("BTC", None, None, T.DQ.DEGRADED),
                 ("EURUSD", None, None, T.DQ.BLOCKED), ("EURUSD", None, {"costSource": "Manual"}, T.DQ.OK),
                 ("ES", {"type": "stock", "prefix": "NYSE"}, None, T.DQ.BLOCKED),
                 ("ES", {"prefix": "EUREX", "root": "FDAX"}, None, T.DQ.BLOCKED),
                 ("ES", None, {"costSource": "Manual"}, T.DQ.OK),
                 ("ES", {"mintick": 0.0}, {"costSource": "Manual"}, T.DQ.BLOCKED)]
        for sym, over, inp, want in cases:
            ctx = make_ctx(flat_bars(20), symbol=sym, symbol_info=over, inputs=inp)
            _, outs = run_steps(ctx)
            self.assertEqual(outs[13].m01.dq["costs"], int(want), (sym, over, inp))

    def test_dq_blocked_now_once(self):
        # §14 class 14 (RF-10): EURUSD on Auto costs is BLOCKED from its first engine bar; reported once (bar 13)
        ctx = make_ctx(flat_bars(40), symbol="EURUSD")
        es, outs = run_steps(ctx)
        self.assertEqual(outs[13].m01.dqBlockedNow, ["costs"])
        self.assertTrue(all(outs[i].m01.dqBlockedNow == [] for i in range(14, 40)))
        self.assertEqual(es.m01.blockedEvents, 1)
        # a state already BLOCKED on the previous engine bar is not a change
        es2 = T.EngineState()
        es2.m01 = F.init_m01(ctx)
        es2.m01.dq = {"costs": int(T.DQ.BLOCKED)}
        _, outs2 = run_steps(ctx, es2)
        self.assertEqual(outs2[13].m01.dqBlockedNow, [])
        # NQ defaults never reach BLOCKED
        _, outs3 = run_steps(make_ctx(flat_bars(40), symbol="NQ"))
        self.assertTrue(all(o.m01.dqBlockedNow == [] for o in outs3.values()))

    def test_dq_events(self):
        # §6.3 / §11.3 / R-30 (RF-7): empty list -> DEGRADED; OK while some event e >= the bar's open; STALE (every
        # e < open) -> DEGRADED; invalid lines only -> EMPTY
        bars = flat_bars(40)
        e_ms = bars[20]["openTime"]
        e_ny = _dt.datetime.fromtimestamp(e_ms / 1000, NY).strftime("%Y-%m-%d %H:%M")
        _, outs = run_steps(make_ctx(bars))
        self.assertEqual(outs[13].m01.dq["events"], int(T.DQ.DEGRADED))
        ctx = make_ctx(bars, inputs={"eventList": f"  {e_ny}   a \n\nbad line\n"})
        es, outs = run_steps(ctx)
        self.assertEqual(es.m01.evReport["kept"], 1)
        self.assertEqual(len(es.m01.evReport["rejected"]), 1)
        self.assertEqual(outs[19].m01.dq["events"], int(T.DQ.OK))
        self.assertEqual(outs[20].m01.dq["events"], int(T.DQ.OK))      # e == open: not every e < open
        self.assertEqual(outs[21].m01.dq["events"], int(T.DQ.DEGRADED))
        es, outs = run_steps(make_ctx(bars, inputs={"eventList": "2026-13-01 08:30 A\nfoo"}))
        self.assertEqual(es.m01.evMax, None)
        self.assertEqual(outs[13].m01.dq["events"], int(T.DQ.DEGRADED))

    def test_dq_volume(self):
        # F-22 / X-VOLINV (RF-8): na volume or no volume over 50 bars -> DEGRADED; present volume before bar 99 ->
        # WARMING (INSUFFICIENT); then OK; wFeed 0 types (index) -> DEGRADED; never BLOCKED
        bars = flat_bars(160)
        bars[120]["volume"] = None
        for k in range(60, 115):
            bars[k]["volume"] = 0.0
        _, outs = run_steps(make_ctx(bars))
        v = {i: outs[i].m01.dq["volume"] for i in outs}
        self.assertEqual(v[50], int(T.DQ.WARMING))
        self.assertEqual(v[98], int(T.DQ.WARMING))    # bars 49..98 hold volume; bar 98 < 99
        self.assertEqual(v[108], int(T.DQ.OK))        # bar 59 still in the 50-bar window (bars 59..108)
        self.assertEqual(v[109], int(T.DQ.DEGRADED))  # bars 60..109 all zero
        self.assertEqual(v[114], int(T.DQ.DEGRADED))
        self.assertEqual(v[115], int(T.DQ.OK))        # bar 115 has volume again
        self.assertEqual(v[120], int(T.DQ.DEGRADED))  # na on this bar
        self.assertEqual(v[121], int(T.DQ.OK))
        _, outs = run_steps(make_ctx(flat_bars(120), symbol_info={"type": "index"}))
        self.assertEqual(outs[110].m01.dq["volume"], int(T.DQ.DEGRADED))
        bars = flat_bars(120)
        for b in bars:
            b["volume"] = None
        _, outs = run_steps(make_ctx(bars))
        self.assertTrue(all(o.m01.dq["volume"] == int(T.DQ.DEGRADED) for o in outs.values()))

    def test_dq_shape_and_price_feed(self):
        # ARCH §6.3: the six subsystems of DQ_SUBSYSTEMS, in that order; price and feed OK on engine bars (RF-4, RF-9)
        _, outs = run_steps(make_ctx(flat_bars(30), symbol="NQ"))
        o = outs[13].m01
        self.assertEqual(list(o.dq), list(T.DQ_SUBSYSTEMS))
        self.assertEqual(o.dq["price"], int(T.DQ.OK))
        self.assertEqual(o.dq["feed"], int(T.DQ.OK))
        self.assertIsNot(outs[13].m01.dq, outs[14].m01.dq)

    def test_engine_e0_contract(self):
        # sutr_engine E0 call sites: step_m02 then step_m01 on every confirmed dataOK bar; record fields from Phase A
        bars = flat_bars(40)
        bars[25]["close"] = None
        trace = []
        out = E.run(bars, {"symbol": "NQ", "tf": "60"}, upto="E0", trace=trace)
        rec = out["records"]
        self.assertEqual(out["meta"]["engineBars"], 40 - 13 - 1)
        self.assertEqual(rec["engine"][25], 0)
        self.assertEqual(rec["dataOK"][:14], [0] * 13 + [1])
        e0 = [(m, f) for i, s, m, f in trace if i == 13 and s == "E0"]
        self.assertEqual(e0, [("M02", "step_m02"), ("M01", "step_m01")])
        self.assertEqual(out["meta"]["seriesOwner"]["holeBar"], "M01")
        self.assertEqual(out["meta"]["seriesOwner"]["atrE"], "M02")


# =====================================================================================================================
# Cross-checks against the Phase 5 references on real data-lab windows (adapted parts; bit-identical)
# =====================================================================================================================


def _have(name):
    return os.path.isfile(os.path.join(DATA, name + ".csv.gz"))


@unittest.skipUnless(_have("NQ_1h"), "data lab NQ_1h not present")
class TestCrossCheckNQ1h(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import refcommon as rc
        cls.df = rc.load("NQ_1h")
        cls.ctx = make_ctx(cls.df, symbol="NQ")

    def test_m02_series_vs_ref_s3(self):
        import ref_s3_atr as S3
        ref = S3.m02_series(self.df.high.to_numpy(), self.df.low.to_numpy(), self.df.close.to_numpy())
        for k in F.M02_SERIES:
            self.assertTrue(np.array_equal(self.ctx.series[k], ref[k], equal_nan=True), k)

    def test_hole_vs_ref_s6_and_ref_s11(self):
        # RF-1 adapts ref_s6 / ref_s11 hole_flags (time_close read from the bars): identical on data-lab bars; the
        # ref_s6 card lists 5 holiday reopens at 18:00 ET (2025-04-20, 11-30, 12-25, 2026-01-01, 04-05)
        import ref_s11_cone as S11
        import ref_s6_sessions as S6
        t = self.ctx.time
        h = self.ctx.series["holeBar"]
        self.assertTrue(np.array_equal(h, S6.hole_flags(t, 60, "CME").astype(bool)))
        self.assertTrue(np.array_equal(h, S11.hole_flags(t, H1, "CME")))
        days = [_dt.datetime.fromtimestamp(x / 1000, NY).strftime("%Y-%m-%d %H:%M") for x in t[h]]
        self.assertEqual(days, ["2025-04-20 18:00", "2025-11-30 18:00", "2025-12-25 18:00", "2026-01-01 18:00",
                                "2026-04-05 18:00"])

    def test_gap_dataok_warm_vs_ref_s3(self):
        import ref_s3_atr as S3
        d = self.df
        a = self.ctx.series["atr14"]
        self.assertTrue(np.array_equal(self.ctx.series["gapBar"], S3.gap_bar(d.open, d.close, a)))
        self.assertTrue(np.array_equal(self.ctx.series["dataOK"],
                                       S3.data_ok(d.open, d.high, d.low, d.close, d.time, a)))
        self.assertTrue(np.array_equal(self.ctx.series["warm"], S3.warm_flag(len(d))))
        self.assertEqual(int(self.ctx.series["gapBar"].sum()), 3)

    def test_integ_vs_ref_s3_and_ref_s11_qdata(self):
        # RF-3 adapts ref_s3 integ_in_h and ref_s11's qData = 1 - #(GAP or HOLE on bars max(0, t-H+1)..t) / H
        import ref_s3_atr as S3
        _, outs = run_steps(self.ctx)
        H = self.ctx.H
        flags = self.ctx.series["gapBar"] | self.ctx.series["holeBar"]
        inh = S3.integ_in_h(flags, H)
        cs = np.concatenate([[0], np.cumsum(flags.astype(np.int64))])
        n_bad = 0
        for i, bo in outs.items():
            q = 1.0 - (cs[i + 1] - cs[max(0, i - H + 1)]) / H
            n_bad += int(bo.m01.integInH != bool(inh[i])) + int(abs((1.0 - bo.m01.integShareH) - q) > 1e-12)
        self.assertEqual(n_bad, 0)
        self.assertGreater(sum(bo.m01.integInH for bo in outs.values()), 0)

    def test_events_vs_ref_s6(self):
        # RF-7 adapts ref_s6 event_state's list state (R-30 STALE iff every e < open) bar by bar
        import ref_s6_sessions as S6
        t = self.ctx.time
        lines = [_dt.datetime.fromtimestamp(int(t[k]) / 1000, NY).strftime("%Y-%m-%d %H:%M") + " " + tier
                 for k, tier in ((2000, "A"), (3000, "B"), (3100, "A-FOMC"))]
        evs, _ = S6.parse_events("\n".join(lines))
        lst = S6.event_state(t, 60, self.ctx.H, evs)["evList"]
        name = {S6.EV_LIST_OK: "OK", S6.EV_LIST_EMPTY: "EMPTY", S6.EV_LIST_STALE: "STALE"}
        ev_max = max(e for e, _ in evs)
        mism = sum(F.event_list_state(ev_max, int(t[i])).name != name[int(lst[i])] for i in range(len(t)))
        self.assertEqual(mism, 0)
        self.assertEqual(F.event_list_state(None, int(t[0])), T.EventListState.EMPTY)


class TestCrossCheckCosts(unittest.TestCase):

    def test_cost_state_vs_ref_s13(self):
        # RF-6 adapts ref_s13_risk.cost_model's state (ARCH §11.1): every harness preset, both sources, and the
        # R-22-style overrides
        import ref_s13_risk as S13
        names = {S13.COST_INCOMPLETE: "INCOMPLETE", S13.COST_ESTIMATED: "ESTIMATED", S13.COST_MANUAL: "MANUAL"}
        syms = [T.SYMBOL_PRESETS[k] for k in sorted(T.SYMBOL_PRESETS)]
        from dataclasses import replace
        syms += [replace(T.SYMBOL_PRESETS["CL"], type="stock", prefix="NYSE"),
                 replace(T.SYMBOL_PRESETS["ES"], prefix="EUREX", root="FDAX"),
                 replace(T.SYMBOL_PRESETS["ES"], mintick=0.0), replace(T.SYMBOL_PRESETS["BTC"], type="spot")]
        n = 0
        for s in syms:
            info = {"type": s.type, "root": s.root, "prefix": s.prefix, "mintick": s.mintick,
                    "pointvalue": s.pointvalue}
            for src, p in (("Auto preset", "preset"), ("Manual", "manual")):
                want = names[S13.cost_model(info, {"cost_source": p}).state]
                self.assertEqual(F.cost_state(s, src).name, want, (s.tickerid, s.type, src))
                n += 1
        self.assertEqual(n, 2 * len(syms))


@unittest.skipUnless(_have("ES_5m"), "data lab ES_5m not present")
class TestCrossCheckES5m(unittest.TestCase):

    def test_hole_es5m(self):
        # ref_s6 card: ES 5m full history has 1 HOLE, the 2026-04-05 18:00 ET reopen (7.75 h net)
        import refcommon as rc
        import ref_s6_sessions as S6
        df = rc.load("ES_5m")
        ctx = make_ctx(df, symbol="ES", tf="5")
        h = ctx.series["holeBar"]
        self.assertTrue(np.array_equal(h, S6.hole_flags(ctx.time, 5, "CME").astype(bool)))
        days = [_dt.datetime.fromtimestamp(x / 1000, NY).strftime("%Y-%m-%d %H:%M") for x in ctx.time[h]]
        self.assertEqual(days, ["2026-04-05 18:00"])


if __name__ == "__main__":
    unittest.main()
