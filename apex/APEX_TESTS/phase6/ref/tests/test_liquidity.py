"""Unit tests of sutr_liquidity (M07 E5, M04 E6, M05 E7) on hand-checkable fixtures.

Every expected value is worked out by hand from ARCH (§4.2 E5-E7, §6.1, §6.2, §6.4, §17.2), DOL (§3.1-§3.5, §4.2-§4.3,
§5.3 Z1, §12.3) and MATH F-11; the comment on each test names the rule. Readings R-L1..R-L19 are the ones listed in
the sutr_liquidity docstring. Fixtures: NQ (mintick 0.25), 1h bars from T0 with tau(0) mod 5 = 1, so bars 4, 9,
14, ... are the tau mod 5 = 0 re-entry bars; default bar (100, 101, 99, 100); A_t = atrE = 10 unless stated.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_liquidity.py -v
"""
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
for p in (REF, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import sutr_engine as E  # noqa: E402
import sutr_foundation as F  # noqa: E402
import sutr_liquidity as L  # noqa: E402
import sutr_types as T  # noqa: E402

H1 = 3_600_000
T0 = 472_221 * H1          # tau(0) = 472221, mod 5 = 1
NAN = float("nan")
FLAT = (100.0, 101.0, 99.0, 100.0)


def tm(i):
    return T0 + i * H1


def make_ctx(bars, inputs=None, hole=None):
    candles = [{"open": o, "high": h, "low": l, "close": c, "volume": 1.0, "openTime": tm(i), "closeTime": tm(i + 1)}
               for i, (o, h, l, c) in enumerate(bars)]
    ctx = E.build_context(candles, {"symbol": "NQ", "tf": "60"}, True, inputs)
    if hole is not None:
        ctx.series["holeBar"] = np.asarray(hole, dtype=bool)
    return ctx


def pv(side, price, pivot_bar, t, p=5, tf_sec=3600, form_t=None, row=None):
    """A pivot event; M13 pivots carry their row ('HTF' / 'STF', ARCH §20.2 R-11), M03 chart pivots none."""
    return T.PivotEvent(p=p, side=side, price=price, formT=tm(pivot_bar) if form_t is None else form_t,
                        confT=tm(t + 1), pivotBar=pivot_bar, tfSec=tf_sec, row=row)


#: a strong middle candle (body 12 = 1.2 A, body/range 1, bullish / bearish): MATH F-11b q >= 0.60 with A'' = 10
IMPULSE_UP = (99.0, 111.0, 99.0, 111.0)
IMPULSE_DN = (101.0, 101.0, 89.0, 89.0)


class NoGate:
    """Switch the F-11b gate off inside a test that isolates another rule (sutr_liquidity.FVG_QUALITY_FILTER)."""

    def __enter__(self):
        self.old, L.FVG_QUALITY_FILTER = L.FVG_QUALITY_FILTER, False
        return self

    def __exit__(self, *exc):
        L.FVG_QUALITY_FILTER = self.old


def zone_liq(ctx, kind, top, bot, conf_bar, htf=False, max_away=0.0):
    side = -1 if kind == T.KD_FVG_UP else 1
    price = top if side < 0 else bot
    return L.LiqX(id=-1, kind=kind, src=T.SRC_HTF if htf else T.SRC_IMB, side=side, tfSec=86400 if htf else 3600,
                  price=price, top=top, bottom=bot, formT=tm(conf_bar - 1), confT=tm(conf_bar + 1),
                  anchorBar=conf_bar - 1, confBar=conf_bar, keyTk=T.key_tk(price, 0.25), oTop=top, oBot=bot,
                  insBar=conf_bar, winStart=tm(conf_bar - 1), winEnd=tm(conf_bar), htfZone=htf, anchorT=tm(conf_bar),
                  maxAway=max_away)


class Rig:
    """ctx + EngineState with the M04/M05/M06/M07/M17 states, and one-bar drivers."""

    def __init__(self, bars=None, n=40, inputs=None, hole=None, overrides=None):
        bars = list(bars) if bars is not None else [FLAT] * n
        for i, b in (overrides or {}).items():
            bars[i] = b
        self.ctx = make_ctx(bars, inputs, hole)
        self.ctx.series["atr14"] = np.full(len(bars), 10.0)    # Phase A ATR14: A' (R-1) and A'' (F-11b) read it
        es = T.EngineState()
        es.m04, es.m05, es.m07 = L.init_m04(self.ctx), L.init_m05(self.ctx), L.init_m07(self.ctx)
        es.m06, es.m17 = T.M06State(), T.M17State()
        self.es = es

    def bo(self, t, A=10.0, AE=10.0, pivots=(), freeze=None, m13=None, levels=()):
        bo = T.BarOutputs(i=t)
        bo.m02 = T.M02Out(tr=2.0, atr14=A, atr100=A, atrE=AE, lvr=0.0, uBl=A, tickVal=5.0, assetClass=1,
                          tfGroupLe15=False)
        bo.m03 = T.M03Out(pivots=list(pivots), rangeFreeze=freeze)
        bo.m13 = m13 if m13 is not None else T.M13Out()
        bo.m12 = T.M12Out(levels=list(levels))
        return bo

    def step(self, t, m07=None, **kw):
        """E5 -> E6 -> E7 of bar t (m07 given: E5 skipped and that M07Out used)."""
        bar, bo = T.BarView(self.ctx, t), self.bo(t, **kw)
        bo.m07 = L.step_m07(self.ctx, self.es, bar, bo) if m07 is None else m07
        bo.m04 = L.step_m04(self.ctx, self.es, bar, bo)
        bo.m05 = L.step_m05(self.ctx, self.es, bar, bo)
        return bo

    def m07(self, t, **kw):
        bar, bo = T.BarView(self.ctx, t), self.bo(t, **kw)
        return L.step_m07(self.ctx, self.es, bar, bo)

    @property
    def pool(self):
        return self.es.m04.lqPool

    def find(self, kind, price, coll=None):
        for x in (self.pool if coll is None else coll):
            if x.kind == kind and x.price == price:
                return x
        return None


# =====================================================================================================================
# M07
# =====================================================================================================================
class TestM07Detection(unittest.TestCase):
    def test_bullish_fvg_at_the_015A_boundary(self):
        # MATH F-11 / DOL T9: low_t > high_{t-2} and gap >= 0.15 A_t; A = 10 -> gap 1.5 qualifies, zone [h_{t-2}, l_t]
        r = Rig(overrides={9: IMPULSE_UP, 10: (102.0, 104.0, 102.5, 103.0)})
        o = r.m07(10)
        self.assertEqual(len(o.newFvg), 1)
        z, liq = o.newFvg[0], o.toInsert[0]
        self.assertEqual((z.kind, z.dir, z.top, z.bottom, z.ce, z.formAtr), (T.KD_FVG_UP, 1, 102.5, 101.0, 101.75, 10.0))
        self.assertEqual((z.formT, z.confT, z.confBar), (tm(9), tm(11), 10))
        # bullish gap = sell-side, near edge = top (DOL §3.1)
        self.assertEqual((liq.kind, liq.side, liq.price, liq.src, liq.anchorBar, liq.confBar), (
            T.KD_FVG_UP, -1, 102.5, T.SRC_IMB, 9, 10))
        self.assertEqual(liq.key(), (T.KD_FVG_UP, 410, tm(9)))
        self.assertEqual(z.liqKey, liq.key())
        # MATH F-11b (R-10): 0.40 min(1, 12/12) + 0.20 * 1 + 0.20 min(1, 1.5/7.5) + 0 = 0.64 >= 0.45
        self.assertAlmostEqual(z.qual, 0.64)

    def test_gap_below_015A_or_touching_is_not_an_fvg(self):
        r = Rig(overrides={10: (102.0, 104.0, 102.25, 103.0)})   # gap 1.25 < 1.5
        self.assertEqual(r.m07(10).newFvg, [])
        r = Rig(overrides={10: (102.0, 104.0, 101.0, 103.0)})    # low_t == high_{t-2}: strict >
        self.assertEqual(r.m07(10).newFvg, [])

    def test_bearish_fvg(self):
        r = Rig(overrides={9: IMPULSE_DN, 10: (98.0, 97.5, 96.0, 97.0)})   # high_t 97.5 < low_{t-2} 99, gap 1.5
        o = r.m07(10)
        z, liq = o.newFvg[0], o.toInsert[0]
        self.assertEqual((z.kind, z.dir, z.top, z.bottom), (T.KD_FVG_DN, -1, 99.0, 97.5))
        self.assertEqual((liq.side, liq.price), (1, 97.5))       # buy-side, near edge = bottom

    def test_na_atr_no_detection_and_warmup_bars(self):
        r = Rig(overrides={10: (102.0, 104.0, 102.5, 103.0), 1: (102.0, 104.0, 102.5, 103.0)})
        self.assertEqual(r.m07(10, A=NAN).newFvg, [])           # na compares false (MATH §0.3)
        self.assertEqual(r.m07(1).newFvg, [])                    # t < 2: no high_{t-2}

    def test_chart_fvg_switch_off(self):
        r = Rig(overrides={10: (102.0, 104.0, 102.5, 103.0)}, inputs={"sources": {"chartFvg": False}})
        self.assertEqual(r.m07(10).newFvg, [])
        r = Rig(overrides={10: (102.0, 104.0, 102.5, 103.0)}, inputs={"style": "Swing"})   # Swing: no chart FVG
        self.assertEqual(r.m07(10).newFvg, [])

    def test_ob_breaker_and_opening_gaps_on_raise(self):
        for k in ("ob", "breakers"):
            r = Rig(inputs={"sources": {k: True}})
            with self.assertRaises(NotImplementedError):
                r.m07(5)
        r = Rig(inputs={"sources": {"openingGaps": True}})
        with self.assertRaises(NotImplementedError):
            r.step(5)


class TestM07VoidMerge(unittest.TestCase):
    def setUp(self):
        self.nogate = NoGate().__enter__()                     # R-L17 in isolation (the gate has its own tests)

    def tearDown(self):
        self.nogate.__exit__()

    def test_consecutive_same_direction_fvgs_merge(self):
        # bars 9, 10: two bullish FVGs in a row (one impulse) -> one zone, nMerged 2, union bounds (R-L17)
        bars = {9: (101.0, 103.0, 102.0, 102.5), 10: (103.0, 105.0, 104.0, 104.5)}
        r = Rig(overrides=bars)
        b9 = r.step(9)                                           # FVG [h7 101, l9 102], gap 1.0 >= 0.15*A (A = 6)
        self.assertEqual(len(b9.m07.newFvg), 0)                  # with A = 10 the gap 1.0 < 1.5 ...
        r = Rig(overrides=bars)
        b9 = r.step(9, A=6.0)                                    # ... so use A = 6: 0.15*6 = 0.9
        self.assertEqual(len(b9.m07.newFvg), 1)
        key = b9.m07.toInsert[0].key()
        b10 = r.step(10, A=6.0)                                  # FVG [h8 101, l10 104] -> void merge
        self.assertEqual(b10.m07.newFvg, [])
        self.assertEqual(len(r.es.m07.imFvg), 1)
        z = r.es.m07.imFvg[0]
        self.assertEqual((z.top, z.bottom, z.oTop, z.oBot, z.nMerged, z.ce), (104.0, 101.0, 104.0, 101.0, 2, 102.5))
        liq = r.pool[0]
        self.assertEqual(liq.key(), key)                         # key frozen (DOL AI-7)
        self.assertEqual((liq.price, liq.top, liq.bottom), (104.0, 104.0, 101.0))
        self.assertTrue(T.has_bit(liq.rc, T.RC_VOID))
        self.assertEqual(len(r.pool), 1)

    def test_no_merge_after_a_gap_bar_or_when_touched(self):
        bars = {9: (101.0, 103.0, 102.0, 102.5), 11: (103.0, 105.0, 104.0, 104.5)}
        r = Rig(overrides=bars)
        r.step(9, A=6.0)
        r.step(10, A=6.0)                                        # bar 10 flat: low 99 <= top 102 -> touched
        b11 = r.step(11, A=6.0)                                  # FVG at 11 is not consecutive (last at 9)
        self.assertEqual(len(b11.m07.newFvg), 1)


class TestM07QualityGate(unittest.TestCase):
    """MATH F-11b / ARCH §20.2 R-10: q >= 0.45 makes a chart FVG a candidate; it is tracked either way."""

    def test_flat_middle_candle_is_tracked_but_not_a_candidate(self):
        # middle candle FLAT (100, 101, 99, 100): body 0, rho 0, gap 1.5/7.5 -> q = 0.04, halved (C = O) = 0.02
        r = Rig(overrides={10: (102.0, 104.0, 102.5, 103.0)})
        o = r.step(10)
        z = o.m07.newFvg[0]
        self.assertAlmostEqual(z.qual, 0.02)
        self.assertEqual((o.m07.toInsert, o.m07.gated, z.liqKey), ([], 1, None))
        self.assertEqual((len(r.es.m07.imFvg), r.pool), (1, []))

    def test_threshold_direction_penalty_and_A2(self):
        # middle candle (100, 106, 100, 106): body 6, rho 1 -> 0.40*0.5 + 0.20 + 0.20*0.2 = 0.44 < 0.45
        r = Rig(overrides={9: (100.0, 106.0, 100.0, 106.0), 10: (102.0, 104.0, 102.5, 103.0)})
        o = r.m07(10)
        self.assertAlmostEqual(o.newFvg[0].qual, 0.44)
        self.assertEqual(o.toInsert, [])
        # A'' = nz(ATR14_{t-2}, ATR14_t): ATR14 at t-2 = 8 -> 0.40*min(1, 6/9.6) + 0.20 + 0.20*min(1, 1.5/6) = 0.50
        r = Rig(overrides={9: (100.0, 106.0, 100.0, 106.0), 10: (102.0, 104.0, 102.5, 103.0)})
        r.ctx.series["atr14"][8] = 8.0
        o = r.m07(10)
        self.assertAlmostEqual(o.newFvg[0].qual, 0.50)
        self.assertEqual(len(o.toInsert), 1)
        # A'' na at t-2 -> A_t (10); the same strong candle closing down is halved: 0.64 / 2 = 0.32
        r = Rig(overrides={9: (111.0, 111.0, 99.0, 99.0), 10: (102.0, 104.0, 102.5, 103.0)})
        r.ctx.series["atr14"][8] = NAN
        o = r.m07(10)
        self.assertAlmostEqual(o.newFvg[0].qual, 0.32)
        self.assertEqual(o.toInsert, [])

    def test_bos_term(self):
        # a chart swing-5 high at 100.5 confirmed at bar 5; bar 8 closes 101 > 100.5 -> BOS up, bosUpBar 8, tracker na.
        # The FVG at 10 (middle candle (100, 106, 100, 106): q 0.44 without BOS) gets + 0.20: 0.64 (10 - 8 <= 3)
        bars = {8: (100.0, 101.0, 99.0, 101.0), 9: (100.0, 106.0, 100.0, 106.0), 10: (102.0, 104.0, 102.5, 103.0)}
        r = Rig(overrides=bars)
        r.step(5, pivots=[pv(1, 100.5, 0, 5)])
        self.assertEqual((r.es.m07.obSwingH, r.es.m07.bosUpBar), (100.5, None))
        r.step(8)
        self.assertEqual(r.es.m07.bosUpBar, 8)
        self.assertTrue(math.isnan(r.es.m07.obSwingH))
        o = r.step(10)
        self.assertAlmostEqual(o.m07.newFvg[0].qual, 0.64)
        self.assertEqual(len(o.m07.toInsert), 1)
        # more than 3 bars after the BOS the term is 0; the tracker tests before this bar's pivot update
        r = Rig(overrides={7: (100.0, 101.0, 99.0, 101.0), 13: (100.0, 106.0, 100.0, 106.0),
                           14: (102.0, 104.0, 102.5, 103.0)})
        r.step(5, pivots=[pv(1, 100.5, 0, 5)])
        r.step(7, pivots=[pv(1, 120.0, 2, 7)])             # close 101 > 100.5 (old tracker) -> BOS, then 120
        self.assertEqual((r.es.m07.bosUpBar, r.es.m07.obSwingH), (7, 120.0))
        o = r.step(14)                                          # 14 - 7 > 3, close 103 < 120: no BOS term
        self.assertEqual(r.es.m07.bosUpBar, 7)
        self.assertAlmostEqual(o.m07.newFvg[0].qual, 0.44)

    def test_htf_fvgs_are_not_gated(self):
        r = Rig()
        zh = T.Zone(kind=T.KD_FVG_DN, dir=-1, top=145.0, bottom=140.0, oTop=145.0, oBot=140.0, formT=tm(0),
                    confT=tm(3), confBar=5, tfSec=86400, ce=142.5, formAtr=10.0)
        o = r.step(5, m13=T.M13Out(htfFvg=[zh]))
        self.assertEqual((len(o.m07.toInsertHtf), o.m07.gated, len(r.pool)), (1, 0, 1))


class TestM07Tracker(unittest.TestCase):
    def setUp(self):
        self.r = Rig(n=700, inputs={"sources": {"chartFvg": False}})   # tracker only: no new detections
        z = L.ZoneX(kind=T.KD_FVG_UP, dir=1, top=110.0, bottom=100.0, oTop=110.0, oBot=100.0, formT=tm(1),
                    confT=tm(3), confBar=2, tfSec=3600, ce=105.0, formAtr=10.0, lastBar=2)
        self.r.es.m07.imFvg.append(z)
        self.z = z

    def bar(self, t, ohlc):
        self.r.ctx.open[t], self.r.ctx.high[t], self.r.ctx.low[t], self.r.ctx.close[t] = ohlc
        return self.r.m07(t)

    def test_mitigation_ladder_and_crop(self):
        # R-L16: touch low <= top (crop top to low), CE low <= ce, full low <= bottom (equality counts)
        self.bar(5, (112.0, 113.0, 109.0, 112.0))
        self.assertEqual((self.z.mitig, self.z.top), (1, 109.0))
        self.bar(6, (112.0, 113.0, 105.0, 112.0))
        self.assertEqual((self.z.mitig, self.z.top), (2, 105.0))
        self.bar(7, (112.0, 113.0, 100.0, 112.0))
        self.assertEqual((self.z.mitig, self.z.top, self.z.bottom), (3, 100.0, 100.0))
        self.assertEqual(len(self.r.es.m07.imFvg), 1)            # full mitigation alone does not remove

    def test_inversion_wins_and_makes_an_ifvg(self):
        o = self.bar(5, (104.0, 108.0, 95.0, 99.75))             # close < far edge 100 -> inverted
        self.assertTrue(o.newIfvg)
        self.assertEqual(self.r.es.m07.imFvg, [])
        y = self.r.es.m07.imIfvg[0]
        self.assertEqual((y.isIfvg, y.dir, y.top, y.bottom, y.confBar), (True, -1, 110.0, 100.0, 5))
        # equality is not "beyond"
        r2 = TestM07Tracker()
        r2.setUp()
        self.assertFalse(r2.bar(5, (104.0, 108.0, 95.0, 100.0)).newIfvg)

    def test_ifvg_upkeep(self):
        self.bar(5, (104.0, 108.0, 95.0, 99.0))
        y = self.r.es.m07.imIfvg[0]
        for t in (6, 7):
            self.bar(t, (104.0, 106.0, 103.0, 105.0))            # body close inside (100 < 105 < 110)
            self.assertEqual(len(self.r.es.m07.imIfvg), 1)
        self.assertEqual(y.nIn, 2)
        o = self.bar(8, (104.0, 106.0, 103.0, 105.0))            # third close inside: > 2 -> removed
        self.assertEqual((self.r.es.m07.imIfvg, o.ifvgRemoved), ([], 1))

    def test_ifvg_close_back_through_and_merge(self):
        self.bar(5, (104.0, 108.0, 95.0, 99.0))
        z2 = L.ZoneX(kind=T.KD_FVG_UP, dir=1, top=104.0, bottom=96.0, oTop=104.0, oBot=96.0, formT=tm(3),
                     confT=tm(5), confBar=4, tfSec=3600, ce=100.0, formAtr=10.0, lastBar=4)
        self.r.es.m07.imFvg.append(z2)
        o = self.bar(6, (97.0, 98.0, 90.0, 95.0))                # inverts z2; overlaps the first iFVG -> merge
        self.assertFalse(o.newIfvg)
        self.assertEqual(len(self.r.es.m07.imIfvg), 1)
        y = self.r.es.m07.imIfvg[0]
        self.assertEqual((y.top, y.bottom, y.nMerged), (110.0, 96.0, 2))
        self.bar(7, (100.0, 112.0, 99.0, 110.25))                # close back above the top -> removed
        self.assertEqual(self.r.es.m07.imIfvg, [])

    def test_age_cap(self):
        self.bar(502, (112.0, 113.0, 111.0, 112.0))              # age 500: kept
        self.assertEqual(len(self.r.es.m07.imFvg), 1)
        o = self.bar(503, (112.0, 113.0, 111.0, 112.0))          # age 501 > 500: removed
        self.assertEqual((len(self.r.es.m07.imFvg), o.expired), (0, 1))


# =====================================================================================================================
# M04
# =====================================================================================================================
class TestM04ChartInserts(unittest.TestCase):
    def test_chart_swing_record_and_promotion(self):
        r = Rig()
        o = r.step(5, pivots=[pv(1, 120.0, 0, 5), pv(1, 119.0, 2, 5, p=3)])   # p = 3: attribute only
        self.assertEqual(len(r.pool), 1)
        l = r.pool[0]
        self.assertEqual(l.key(), (T.KD_BSL, 480, tm(0)))
        self.assertEqual((l.side, l.src, l.price, l.bottom, l.top, l.oTop, l.oBot), (1, T.SRC_SWING, 120.0, 120.0,
                                                                                    122.0, 122.0, 120.0))
        self.assertEqual((l.confBar, l.confT, l.anchorBar, l.st, l.stBar, l.id), (5, tm(6), 0, 3, 5, 0))
        self.assertEqual(l.rc, T.RC_SRC_SWING)
        self.assertEqual(o.m04.inserted, [l.key()])
        self.assertEqual(o.m04.events, [])
        o = r.step(6)                                            # L2: 3 -> 4 at insertion + 1 (points: no lockout)
        self.assertEqual(l.st, 4)
        self.assertEqual([(e.key, e.fromSt, e.toSt) for e in o.m04.events], [(l.key(), 3, 4)])

    def test_arrival_guard_equality_passes_strict_rejects(self):
        r = Rig()
        r.step(5, pivots=[pv(1, 101.0, 0, 5)])                   # high_t == P: no hit
        self.assertEqual(len(r.pool), 1)
        o = r.step(6, pivots=[pv(1, 100.75, 1, 6), pv(-1, 99.25, 2, 6)])   # high 101 > 100.75; low 99 < 99.25
        k1, k2 = (T.KD_BSL, 403, tm(1)), (T.KD_SSL, 397, tm(2))
        self.assertEqual(o.m04.arrivalRejected, [k1, k2])
        self.assertEqual(list(r.es.m06.deadKeys), [k1, k2])
        self.assertEqual(len(r.pool), 1)

    def test_dead_key_is_not_reinserted(self):
        r = Rig()
        k = (T.KD_BSL, 480, tm(0))
        r.es.m06.deadKeys.append(k)
        o = r.step(5, pivots=[pv(1, 120.0, 0, 5)])
        self.assertEqual((r.pool, o.m04.deadSkipped, list(r.es.m06.deadKeys)), ([], [k], [k]))

    def test_dead_ring_holds_64(self):
        r = Rig()
        for i in range(70):
            r.es.m06.deadKeys.append((0, i, 0))
        self.assertEqual(len(r.es.m06.deadKeys), 64)

    def test_hole_inside_the_window_skips_without_dead_key(self):
        r = Rig(hole=[i == 3 for i in range(40)])
        o = r.step(6, pivots=[pv(1, 120.0, 1, 6), pv(1, 130.0, 4, 6)])     # window (1, 6] holds bar 3; (4, 6] not
        self.assertEqual(o.m04.holeSkipped, [(T.KD_BSL, 480, tm(1))])
        self.assertEqual([x.price for x in r.pool], [130.0])
        self.assertEqual(list(r.es.m06.deadKeys), [])


class TestM04Merge(unittest.TestCase):
    def test_outer_equal_print_shifts_and_counts(self):
        r = Rig()
        r.step(5, pivots=[pv(1, 120.0, 0, 5)])
        o = r.step(6, pivots=[pv(1, 120.75, 1, 6)])              # g 0.75 <= 0.10*A = 1.0
        self.assertEqual(len(r.pool), 1)
        l = r.pool[0]
        self.assertEqual(l.key(), (T.KD_BSL, 480, tm(0)))        # key frozen at creation
        self.assertEqual((l.price, l.bottom, l.top, l.oBot, l.oTop, l.anchorBar), (120.75, 120.75, 122.75, 120.75,
                                                                                   122.75, 1))
        self.assertEqual(l.eqCount, 1)
        self.assertTrue(T.has_bit(l.rc, T.RC_EQ))
        self.assertEqual((o.m04.merged, o.m04.inserted), ([l.key()], []))
        r.step(7, pivots=[pv(1, 120.0, 2, 7)])                   # inner print: no shift, eqCount 2
        self.assertEqual((l.price, l.eqCount, l.anchorBar), (120.75, 2, 1))

    def test_tolerance_boundary(self):
        r = Rig()
        r.step(5, pivots=[pv(1, 120.0, 0, 5)])
        r.step(6, pivots=[pv(1, 121.0, 1, 6)])                   # g = 1.0 = 0.10*A: merges
        self.assertEqual(len(r.pool), 1)
        r.step(7, pivots=[pv(1, 122.25, 2, 7)])                  # g = 1.25 from 121: new candidate
        self.assertEqual(len(r.pool), 2)

    def test_tie_goes_to_the_older_candidate(self):
        r = Rig()
        r.step(5, A=5.0, pivots=[pv(-1, 80.0, 0, 5)])
        r.step(6, A=5.0, pivots=[pv(-1, 81.0, 1, 6)])            # g 1.0 > 0.5: separate
        r.step(7, pivots=[pv(-1, 80.5, 2, 7)])                   # g 0.5 to both: the older (80) wins
        a, b = r.find(T.KD_SSL, 80.0), r.find(T.KD_SSL, 81.0)
        self.assertEqual((a.eqCount, b.eqCount), (1, 0))         # inner print for SSL 80 (80.5 is above it)

    def test_same_print_range_edge_merges_without_eq_and_takes_display_src(self):
        r = Rig(overrides={0: (100.0, 120.0, 99.0, 100.0)})
        r.step(5, pivots=[pv(1, 120.0, 0, 5)])
        o = r.step(6, freeze=(120.0, 99.0, tm(0)))               # NR7 box froze; its high was printed by bar 0
        l = r.find(T.KD_BSL, 120.0)
        self.assertEqual(l.eqCount, 0)                           # same print (bar 0 = j.anchorBar)
        self.assertEqual(l.src, T.SRC_RANGE)                     # display order: range > swing
        self.assertTrue(T.has_bit(l.rc, T.RC_SRC_RANGE) and T.has_bit(l.rc, T.RC_SRC_SWING))
        rl = r.find(T.KD_RNG_L, 99.0)                            # low edge: low_t 99 == P passes; new candidate
        self.assertIsNotNone(rl)
        self.assertEqual((rl.src, rl.anchorBar, rl.formT), (T.SRC_RANGE, 0, tm(0)))
        self.assertIn(rl.key(), o.m04.inserted)

    def test_merged_name_is_the_highest_source_and_a_tie_keeps_the_first(self):
        # ARCH §20.2 R-155: PM, PW, PD, session, opening range, HTF swing, STF swing, dealing range, chart swing
        sess = (T.SRC_ASIA, T.SRC_LDN, T.SRC_NYAM, T.SRC_NYPM, T.SRC_CUSTOM)
        order = [(T.SRC_PM,), (T.SRC_PW,), (T.SRC_PD,), sess, (T.SRC_OR,), (T.SRC_HTF,), (T.SRC_STF,), (T.SRC_RANGE,),
                 (T.SRC_SWING, T.SRC_SWING_INT, T.SRC_IMB)]          # R-156 (c): outside the order = lowest, a tie
        self.assertEqual({s for g in order for s in g}, set(T.SRC_DISPLAY_ORDER))
        for i, hi in enumerate(order):
            for a in hi:
                for b in hi:
                    self.assertEqual(L._display_src(a, b), a)                       # a tie: the one there first
                for lo in order[i + 1:]:
                    for b in lo:
                        self.assertEqual((L._display_src(a, b), L._display_src(b, a)), (a, a))

    def test_eq_regions_off_keeps_the_merge(self):
        r = Rig(inputs={"sources": {"eqRegions": False}})
        r.step(5, pivots=[pv(1, 120.0, 0, 5)])
        r.step(6, pivots=[pv(1, 120.5, 1, 6)])
        self.assertEqual((len(r.pool), r.pool[0].eqCount, T.has_bit(r.pool[0].rc, T.RC_EQ)), (1, 0, False))

    def test_zones_never_merge_with_points(self):
        r = Rig()
        r.step(5, pivots=[pv(-1, 90.0, 0, 5)])
        m07 = T.M07Out(toInsert=[zone_liq(r.ctx, T.KD_FVG_UP, 90.0, 88.0, 6)])
        r.step(6, m07=m07)
        self.assertEqual(sorted(x.kind for x in r.pool), [T.KD_SSL, T.KD_FVG_UP])


class TestM04Registry(unittest.TestCase):
    def htf(self, side, price, pivot_bar, t):
        return T.M13Out(pivots=[pv(side, price, pivot_bar, t, p=3, tf_sec=86400, row="HTF")])

    def test_push_and_reentry_on_the_push_bar(self):
        r = Rig()
        o = r.step(6, m13=self.htf(1, 130.0, 0, 6))              # tau mod 5 = 2, but a push -> re-entry pass
        k = (T.KD_BSL, 520, tm(0))
        self.assertEqual(o.m04.pushed, [k])
        self.assertEqual([e.key() for e in r.es.m04.lqReg], [k])
        l = r.pool[0]
        self.assertEqual((l.key(), l.src, l.confBar, l.st), (k, T.SRC_HTF, 6, 3))
        self.assertEqual(l.rc, T.RC_SRC_HTF | T.RC_REENTRY)
        self.assertEqual(o.m04.reentered, [k])

    def test_reentry_distance_and_tau_cadence(self):
        r = Rig(overrides={i: (110.0, 111.0, 109.0, 110.0) for i in range(7, 40)},
                inputs={"sources": {"chartFvg": False}})        # the step up to 110 would print an FVG
        r.step(6, m13=self.htf(1, 205.0, 0, 6))                  # d = 10.5 atrE: registry only
        self.assertEqual((len(r.pool), len(r.es.m04.lqReg)), (0, 1))
        r.step(8)                                                # C 110 -> d 9.5, but tau mod 5 = 4: no pass
        self.assertEqual(len(r.pool), 0)
        o = r.step(9)                                            # tau mod 5 = 0
        self.assertEqual(len(r.pool), 1)
        self.assertEqual(r.pool[0].confBar, 6)                   # knowable at the push bar
        self.assertEqual(o.m04.inserted, [(T.KD_BSL, 820, tm(0))])

    def test_reentry_boundary_10_atrE(self):
        r = Rig()
        r.step(6, m13=self.htf(1, 200.0, 0, 6))                  # d = 10.0 exactly: enters
        self.assertEqual(len(r.pool), 1)

    def test_registry_entries_never_count_eq(self):
        r = Rig()
        r.step(5, pivots=[pv(1, 130.5, 1, 5)])
        r.step(6, m13=self.htf(1, 130.0, 0, 6))                  # merges into the chart swing (countEq false)
        l = r.pool[0]
        self.assertEqual((len(r.pool), l.eqCount, l.src), (1, 0, T.SRC_HTF))
        self.assertTrue(T.has_bit(l.rc, T.RC_SRC_HTF))
        # ARCH §20.2 R-4: RC_REENTRY on every registry entrant, the merge path included (rulings follow-up)
        self.assertTrue(T.has_bit(l.rc, T.RC_REENTRY))

    def late(self, side, price, pivot_bar, t, conf_bar):
        """An HTF pivot whose confirming HTF bar closed at tm(conf_bar), delivered later at bar t (scan fixture)."""
        m13 = self.htf(side, price, pivot_bar, t)
        m13.pivots[0].confT = tm(conf_bar)
        return m13

    def test_anchor_scan(self):
        # DOL §3.3 / ARCH §20.2 R-11: the scan starts at the END of the formation window (the confirming bar's close)
        r = Rig(overrides={4: (100.0, 130.25, 99.0, 100.0)})
        o = r.step(6, m13=self.late(1, 130.0, 0, 6, 3))          # bar 4 traded through 130 after the window
        k = (T.KD_BSL, 520, tm(0))
        self.assertEqual((o.m04.arrivalRejected, list(r.es.m06.deadKeys), r.es.m04.lqReg), ([k], [k], []))
        r = Rig(overrides={2: (100.0, 130.25, 99.0, 100.0)})
        o = r.step(6, m13=self.late(1, 130.0, 0, 6, 3))          # bar 2 lies inside the window: not scanned
        self.assertEqual((o.m04.arrivalRejected, o.m04.pushed), ([], [k]))
        self.assertEqual(r.es.m04.lqReg[0].anchorT, tm(3))
        r = Rig(overrides={2: (100.0, 130.0, 99.0, 100.0)})
        r.step(6, m13=self.late(1, 130.0, 0, 6, 3))              # display anchor = the printing bar (from formT)
        self.assertEqual(r.es.m04.lqReg[0].anchorBar, 2)
        self.assertEqual(r.pool[0].anchorBar, 2)

    def test_anchor_scan_window_level_from_its_end(self):
        # a window level (M12 PD, window [tm(0), tm(3))) pushed late at bar 6: bars 3..5 are scanned, bars 0..2 not
        lv = [T.SessionLevel(src=T.SRC_PD, high=130.0, low=70.0, startT=tm(0), endT=tm(3), exact=True, tfSec=86400)]
        r = Rig(overrides={1: (100.0, 130.25, 99.0, 100.0)})
        o = r.step(6, levels=lv)
        self.assertEqual(sorted(e.price for e in r.es.m04.lqReg), [70.0, 130.0])
        self.assertEqual(o.m04.arrivalRejected, [])
        r = Rig(overrides={3: (100.0, 130.25, 99.0, 100.0)})
        o = r.step(6, levels=lv)
        self.assertEqual(o.m04.arrivalRejected, [(T.KD_BSL, 520, tm(0))])
        self.assertEqual([e.price for e in r.es.m04.lqReg], [70.0])

    def test_session_print_bar_r165(self):
        # R-165 (a): M12's print bar is the anchor, also before the window; key, window and price stay as they are
        def reg(**kw):
            r = Rig(overrides={2: (100.0, 130.0, 99.0, 100.0)})
            r.step(6, levels=[T.SessionLevel(src=T.SRC_NYAM, high=130.0, low=70.0, startT=tm(2), endT=tm(5), exact=True,
                                             tfSec=9000, **kw)])
            return {e.side: e for e in r.es.m04.lqReg}, {x.side: x for x in r.pool}
        a, pa = reg()
        b, pb = reg(hiBar=1, loBar=1)
        self.assertEqual((a[1].anchorBar, a[-1].anchorBar), (2, 2))       # unknown: the scan, else the bar of S
        self.assertEqual((b[1].anchorBar, b[-1].anchorBar), (1, 1))
        self.assertEqual((pb[1].anchorBar, pb[-1].anchorBar), (1, 1))
        for x, y in ((a, b), (pa, pb)):
            for s in (1, -1):
                for f in ("price", "formT", "wT0", "wT1", "winEnd"):
                    self.assertEqual(getattr(x[s], f), getattr(y[s], f), (s, f))

    def test_anchor_scan_looks_back_300_bars(self):
        r = Rig(n=320, overrides={8: (100.0, 130.25, 99.0, 100.0)})
        r.step(309, m13=self.late(1, 130.0, 0, 309, 1))          # the trade at bar 8 < 309 - 300: not seen
        self.assertEqual(len(r.es.m04.lqReg), 1)
        r = Rig(n=320, overrides={9: (100.0, 130.25, 99.0, 100.0)})
        r.step(309, m13=self.late(1, 130.0, 0, 309, 1))          # bar 9 = 309 - 300: seen
        self.assertEqual(len(r.es.m04.lqReg), 0)

    def test_hole_anywhere_in_a_long_window_blocks_the_push(self):
        # ARCH §20.2 R-3: a HOLE inside the formation window (first window bar -> t), however far back, blocks the
        # arrival with no dead key; the 300-bar cap is the anchor scan's only. A HOLE bar opening at the window's
        # start has its gap before the window (R-161 (a); TestHoleWindow).
        lv = [T.SessionLevel(src=T.SRC_PW, high=130.0, low=70.0, startT=tm(0), endT=tm(450), exact=True,
                             tfSec=604800)]
        r = Rig(n=460, hole=[i == 100 for i in range(460)])
        o = r.step(450, levels=lv)
        self.assertEqual((o.m04.pushed, len(o.m04.holeSkipped), list(r.es.m06.deadKeys)), ([], 2, []))
        r = Rig(n=460, hole=[i == 0 for i in range(460)])
        o = r.step(450, levels=lv)
        self.assertEqual(len(o.m04.pushed), 2)

    def test_noop_remerge_is_not_counted(self):
        # ARCH §20.2 R-4 / DOL §3.3: a re-merge that changes no field is not counted as a merge
        r = Rig()
        r.step(5, pivots=[pv(1, 130.5, 1, 5)])
        o = r.step(6, m13=self.htf(1, 130.0, 0, 6))              # first merge sets RC_SRC_HTF and the display src
        sw = r.pool[0].key()
        self.assertEqual(o.m04.merged, [sw])
        o = r.step(9)                                            # tau mod 5 = 0: the same entry merges again
        self.assertEqual((o.m04.merged, len(r.pool)), ([], 1))

    def test_gap_bar_arrival_is_rejected(self):
        r = Rig(overrides={6: (131.0, 132.0, 130.5, 131.5)})     # GAP: opens beyond the level on its arrival bar
        o = r.step(6, m13=self.htf(1, 130.0, 0, 6))
        self.assertEqual(o.m04.arrivalRejected, [(T.KD_BSL, 520, tm(0))])

    def test_stf_row_and_swing_style(self):
        # ARCH §20.2 R-11: M13 pivots carry their row and `src` comes from the row (M13 labels the rows per style)
        m13 = T.M13Out(pivots=[pv(1, 130.0, 0, 6, p=3, tf_sec=14400, row="STF"),
                               pv(-1, 70.0, 1, 6, p=3, tf_sec=86400, row="HTF")])
        r = Rig()
        r.step(6, m13=m13)                                       # Day: 4H = STF row, D = HTF row
        self.assertEqual(sorted((x.src, x.price) for x in r.pool), [(T.SRC_STF, 130.0), (T.SRC_HTF, 70.0)])
        m13 = T.M13Out(pivots=[pv(1, 130.0, 0, 6, p=3, tf_sec=14400, row="EXE"),
                               pv(-1, 70.0, 1, 6, p=3, tf_sec=86400, row="STF")])
        r = Rig(inputs={"style": "Swing"})                       # Swing rows W/D/4H: D = STF (OFF), 4H = EXE
        r.step(6, m13=m13)
        self.assertEqual(r.pool, [])

    def test_src_from_the_row_not_tfsec(self):
        # R-11: a D pivot labelled STF is SRC_STF (tfSec is not read); a pivot without a row is an interface gap
        r = Rig()
        r.step(6, m13=T.M13Out(pivots=[pv(1, 130.0, 0, 6, p=3, tf_sec=86400, row="STF")]))
        self.assertEqual([(x.src, x.price) for x in r.pool], [(T.SRC_STF, 130.0)])
        r = Rig()
        with self.assertRaises(NotImplementedError):
            r.step(6, m13=T.M13Out(pivots=[pv(1, 130.0, 0, 6, p=3, tf_sec=86400)]))

    def test_session_and_pd_levels(self):
        lv = [T.SessionLevel(src=T.SRC_PD, high=130.0, low=70.0, startT=tm(0), endT=tm(5), exact=True, tfSec=86400),
              T.SessionLevel(src=T.SRC_LDN, high=125.0, low=75.0, startT=tm(1), endT=tm(4), exact=False, tfSec=10800)]
        r = Rig()
        r.step(6, levels=lv)
        got = {(x.src, x.kind, x.price) for x in r.pool}
        self.assertEqual(got, {(T.SRC_PD, T.KD_BSL, 130.0), (T.SRC_PD, T.KD_SSL, 70.0),
                               (T.SRC_LDN, T.KD_BSL, 125.0), (T.SRC_LDN, T.KD_SSL, 75.0)})
        ldn = r.find(T.KD_BSL, 125.0)
        self.assertEqual(ldn.rc & T.RC_STATIC_MASK, T.RC_SRC_SESS | T.RC_APPROX | T.RC_REENTRY)
        self.assertEqual(ldn.formT, tm(1))

    def test_pd_from_m13_needs_the_window_start(self):
        r = Rig()
        m13 = T.M13Out(newD=True, pdValid=True, pdH=130.0, pdL=70.0)
        with self.assertRaises(NotImplementedError):
            r.step(6, m13=m13)
        m13.pdT = tm(0)                                          # an M13Out subclass carrying time[1] (R-L7)
        r.step(6, m13=m13)
        self.assertEqual(sorted(x.price for x in r.pool), [70.0, 130.0])

    def test_rejected_arrival_never_kills_a_live_key(self):
        # The key triple is not unique across sources: a chart FVG and an HTF FVG with aligned middle candles and
        # one near edge share (kind, keyTk, formT). A traded arrival with a live object's key is a duplicate: it is
        # rejected and not inserted, but pushes no dead key (DOL §5.5 "no dead key live"; seen on ES 1h bar 2243)
        r = Rig(overrides={6: (100.0, 103.25, 99.0, 100.0)})
        z = zone_liq(r.ctx, T.KD_FVG_DN, 105.0, 103.0, 3)        # chart zone, key (FVG_DN, 412, tm(2))
        z.price = z.bottom = 103.5                               # cropped by an earlier Z4 (state 11)
        z.st, z.id = int(T.LiqState.PARTIAL), 0
        r.es.m04.lqPool.append(z)
        hz = T.Zone(kind=T.KD_FVG_DN, dir=-1, top=106.0, bottom=103.0, oTop=106.0, oBot=103.0, formT=tm(2),
                    confT=tm(5), confBar=-1, tfSec=14400, ce=104.5, formAtr=10.0)
        o = r.step(6, m13=T.M13Out(htfFvg=[hz]))                 # high 103.25 > 103: the HTF zone is traded
        k = (T.KD_FVG_DN, 412, tm(2))
        self.assertEqual(o.m04.arrivalRejected, [k])
        self.assertEqual((list(r.es.m06.deadKeys), [x.key() for x in r.pool]), ([], [k]))
        self.assertIs(r.pool[0], z)

    def test_registry_cap_evicts_the_farthest(self):
        r = Rig(n=70)
        m13 = T.M13Out(pivots=[pv(1, 102.0 + 2 * k, k, 65, p=3, tf_sec=86400, row="HTF") for k in range(61)])
        r.step(65, AE=0.1, m13=m13)                              # d >= 20 atrE: nothing re-enters
        reg = r.es.m04.lqReg
        self.assertEqual(len(reg), 60)
        self.assertNotIn(222.0, [e.price for e in reg])


class TestHoleWindow(unittest.TestCase):
    """ARCH §20.2 R-161 (a): a level is not inserted iff a HOLE bar opening after T0 exists at or before the
    confirmation bar. Bar G is the HOLE bar (M01's own flag): it opens 10 h after the close of bar G - 1."""

    G = 21
    ALL = {"sources": {k: True for k in ("pd", "pw", "pm", "sessions", "or", "stfSwings", "htfSwings", "chartSwings",
                                         "rangeEdges", "chartFvg", "htfFvg")}}
    PERIOD = {"pd": "D", "pw": "W", "pm": "M"}
    LEVEL = {"asia": T.SRC_ASIA, "london": T.SRC_LDN, "nyam": T.SRC_NYAM, "nypm": T.SRC_NYPM, "or": T.SRC_OR}
    WINDOWED = tuple(PERIOD) + tuple(LEVEL) + ("STF", "HTF", "htfFvg")      # T0 need not be a chart bar's open

    def rig(self, n=40):
        r = Rig(n=n, inputs=self.ALL)
        tt = [tm(i) + (10 * H1 if i >= self.G else 0) for i in range(n)]
        ctx = E.build_context([{"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "volume": 1.0,
                                "openTime": x, "closeTime": x + H1} for x in tt], {"symbol": "BTC", "tf": "60"}, True,
                              self.ALL)
        ctx.series["atr14"] = np.full(n, 10.0)
        ctx.series["holeBar"] = F.hole_flags(ctx.time, ctx.closeTime, None)
        self.assertEqual(list(np.flatnonzero(ctx.series["holeBar"])), [self.G])
        r.ctx = ctx
        return r

    def arrive(self, kind, t0, t, n=40):
        """One arrival of `kind` with window start t0, confirmed on bar t: True when inserted (or registered)."""
        r = self.rig(n)
        end = int(r.ctx.time[t])
        kw = {}
        if kind in self.PERIOD:
            f = self.PERIOD[kind]
            kw["m13"] = T.M13Out(**{"new" + f: True, kind + "Valid": True, kind + "H": 130.0, kind + "L": 70.0,
                                    kind + "T": t0})
        elif kind in self.LEVEL:
            kw["levels"] = [T.SessionLevel(src=self.LEVEL[kind], high=130.0, low=70.0, startT=t0, endT=end, exact=True,
                                           tfSec=3600)]
        elif kind in ("STF", "HTF"):
            kw["m13"] = T.M13Out(pivots=[T.PivotEvent(p=3, side=s, price=x, formT=t0, confT=end, pivotBar=-1,
                                                      tfSec=14400, row=kind) for s, x in ((1, 130.0), (-1, 70.0))])
        elif kind == "htfFvg":
            z = zone_liq(r.ctx, T.KD_FVG_DN, 131.0, 130.0, t, htf=True)
            z.formT, z.anchorT = t0, end
            kw["m07"] = L.M07OutX(toInsertHtf=[z])
        elif kind == "swing":
            b = list(r.ctx.time).index(t0)
            kw["pivots"] = [pv(s, x, b, t, form_t=t0) for s, x in ((1, 130.0), (-1, 70.0))]
        elif kind == "nr7":
            kw["freeze"] = (130.0, 70.0, t0)
        else:                                                    # chart FVG: t0 = the first candle's open
            b = list(r.ctx.time).index(t0)
            self.assertEqual(b, t - 2)
            z = zone_liq(r.ctx, T.KD_FVG_DN, 131.0, 130.0, t)
            z.formT = int(r.ctx.time[t - 1])                     # the key's time is the middle candle, not T0
            kw["m07"] = L.M07OutX(toInsert=[z])
        o = r.step(t, **kw).m04
        self.assertEqual(list(r.es.m06.deadKeys), [])            # never a dead key
        want = 1 if kind in ("htfFvg", "chartFvg") else 2
        held = {x.key() for x in list(r.pool) + list(r.es.m04.lqReg) + list(r.es.m04.imPark)}
        self.assertIn((len(held), len(o.holeSkipped)), ((want, 0), (0, want)), kind)
        return bool(held)

    def test_hole_ends_inside_the_window_and_is_its_first_bar(self):
        g = tm(self.G) + 10 * H1
        for kind in self.WINDOWED:
            for back in (1, 2 * H1, 10 * H1 - 1):                # T0 inside the hole: no bar exists before the HOLE bar
                self.assertFalse(self.arrive(kind, g - back, self.G + 12), (kind, back))
            self.assertFalse(self.arrive(kind, g - 1, self.G), kind)         # the HOLE bar is the confirmation bar

    def test_hole_bar_opening_at_the_window_start_or_before_it(self):
        g = tm(self.G) + 10 * H1
        for kind in self.WINDOWED + ("swing", "nr7"):
            self.assertTrue(self.arrive(kind, g, self.G + 12), kind)
            self.assertTrue(self.arrive(kind, g + H1, self.G + 12), kind)
        self.assertTrue(self.arrive("chartFvg", g, self.G + 2))
        self.assertTrue(self.arrive("chartFvg", g + H1, self.G + 3))

    def test_hole_later_in_the_window(self):
        for kind in self.WINDOWED + ("swing", "nr7"):
            for b in (self.G - 1, self.G - 9):
                self.assertFalse(self.arrive(kind, tm(b), self.G + 5), (kind, b))
            self.assertTrue(self.arrive(kind, tm(2), self.G - 1), kind)      # the hole comes after the confirmation
        for t in (self.G, self.G + 1):                           # the third and the middle candle
            self.assertFalse(self.arrive("chartFvg", tm(t - 2), t))
        self.assertTrue(self.arrive("chartFvg", tm(self.G - 3), self.G - 1))

    def test_hole_older_than_300_bars(self):
        g = tm(self.G) + 10 * H1
        for kind in self.WINDOWED + ("swing", "nr7"):            # a chart FVG spans three bars
            self.assertFalse(self.arrive(kind, tm(self.G - 1), self.G + 400, 440), kind)
            self.assertTrue(self.arrive(kind, g, self.G + 400, 440), kind)
            if kind in self.WINDOWED:
                self.assertFalse(self.arrive(kind, g - H1, self.G + 400, 440), kind)


class TestM04Resource(unittest.TestCase):
    def test_ejection_boundary(self):
        r = Rig()
        o = r.step(5, AE=20.0, pivots=[pv(1, 400.0, 0, 5), pv(1, 403.0, 1, 5)])   # d = 15.0 stays, 15.15 ejected
        self.assertEqual([x.price for x in r.pool], [400.0])
        self.assertEqual([(e.key, e.fromSt, e.toSt) for e in o.m04.events], [((T.KD_BSL, 1612, tm(1)), 3, 13)])
        self.assertEqual(list(r.es.m06.deadKeys), [])            # R-L4: no dead key on 13

    def test_htf_zone_park_eject_and_reenter(self):
        r = Rig()
        zh = T.Zone(kind=T.KD_FVG_DN, dir=-1, top=145.0, bottom=140.0, oTop=145.0, oBot=140.0, formT=tm(0),
                    confT=tm(3), confBar=5, tfSec=86400, ce=142.5, formAtr=10.0)
        r.step(5, m13=T.M13Out(htfFvg=[zh]))
        z = r.pool[0]
        self.assertEqual((z.side, z.price, z.src, z.st), (1, 140.0, T.SRC_HTF, 3))
        self.assertAlmostEqual(z.maxAway, 4.1)                   # R-1: (P - low_t)/A' = (140 - 99)/10
        self.assertTrue(T.has_bit(z.rc, T.RC_SRC_HTF))          # R-57: an HTF FVG carries RC_SRC_HTF
        o = r.step(6, AE=2.0)                                    # d = 20 atrE: 3 -> 4, then ejected -> park
        self.assertEqual([(e.fromSt, e.toSt) for e in o.m04.events], [(3, 4), (4, 13)])
        self.assertEqual((r.pool, r.es.m04.imPark, z.st), ([], [z], 3))
        o = r.step(7)                                            # d = 4: back from the park
        self.assertEqual((r.pool, o.m04.reentered, z.insBar), ([z], [z.key()], 7))
        self.assertTrue(T.has_bit(z.rc, T.RC_REENTRY))
        r.step(8)
        self.assertEqual(z.st, 4)                                # maxAway >= 1: lockout clear

    def test_htf_zone_arrival_maxaway_reads_A_prime(self):
        # ARCH §20.2 R-1: the arrival-bar update divides by A' = ATR14[1], not A_t (10 here), floored at 0, and is 0
        # while A' is na or <= 0. Side +1 (P = 140): (140 - low 99)/A'; side -1 (P = 80): (high 101 - 80)/A'
        # (verification 2026-12-10: the other fixtures had A' = A_t)
        for kind, top, bot, a1, want in ((T.KD_FVG_DN, 145.0, 140.0, 4.0, 41.0 / 4.0),
                                         (T.KD_FVG_UP, 80.0, 75.0, 5.0, 21.0 / 5.0),
                                         (T.KD_FVG_DN, 145.0, 140.0, NAN, 0.0),
                                         (T.KD_FVG_DN, 145.0, 140.0, 0.0, 0.0)):
            r = Rig()
            r.ctx.series["atr14"][4] = a1
            zh = T.Zone(kind=kind, dir=1 if kind == T.KD_FVG_UP else -1, top=top, bottom=bot, oTop=top, oBot=bot,
                        formT=tm(0), confT=tm(3), confBar=5, tfSec=86400, ce=(top + bot) / 2, formAtr=10.0)
            r.step(5, m13=T.M13Out(htfFvg=[zh]))
            self.assertAlmostEqual(r.pool[0].maxAway, want, msg=(kind, a1))

    def test_htf_zone_arrival_needs_price_strictly_outside(self):
        # ARCH §20.2 R-163 (a): the arrival bar is FLAT (high 101, low 99). Bullish gap: low > top; bearish: high <
        # bottom. A touch (equality, nine digits) rejects like a trade-through. (near edge, verdict tv9, verdict raw)
        tk = 0.25
        for kind, sgn, edge in ((T.KD_FVG_UP, -1, 99.0), (T.KD_FVG_DN, 1, 101.0)):
            for off, tv9, raw in ((tk, True, True), (0.0, False, False), (-tk, False, False), (EPS, False, True)):
                for mode, enters in (("tv9", tv9), ("raw", raw)):
                    near = edge + sgn * off
                    top, bot = (near, near - 5.0) if sgn < 0 else (near + 5.0, near)
                    r = mode_rig("m04_compare", mode)
                    zh = T.Zone(kind=kind, dir=-sgn, top=top, bottom=bot, oTop=top, oBot=bot, formT=tm(0), confT=tm(5),
                                confBar=5, tfSec=86400, ce=(top + bot) / 2, formAtr=10.0)
                    o = r.step(5, m13=T.M13Out(htfFvg=[zh])).m04
                    k = (kind, T.key_tk(near, 0.25), tm(0))
                    self.assertEqual([x.key() for x in r.pool], [k] if enters else [], (kind, off, mode))
                    self.assertEqual((o.arrivalRejected, list(r.es.m06.deadKeys)),
                                     ([], []) if enters else ([k], [k]), (kind, off, mode))

    def test_htf_touch_does_not_kill_a_live_key(self):
        # R-2 / DOL §5.5: the touched HTF gap shares its key with a live chart zone -> rejected, no dead key
        r = Rig()
        z = zone_liq(r.ctx, T.KD_FVG_UP, 99.0, 95.0, 5)
        r.step(5, m07=T.M07Out(toInsert=[z]))
        zh = T.Zone(kind=T.KD_FVG_UP, dir=1, top=99.0, bottom=95.0, oTop=99.0, oBot=95.0, formT=z.formT, confT=tm(6),
                    confBar=6, tfSec=86400, ce=97.0, formAtr=10.0)
        o = r.step(6, m13=T.M13Out(htfFvg=[zh])).m04
        self.assertEqual((o.arrivalRejected, list(r.es.m06.deadKeys), len(r.pool)), ([z.key()], [], 1))

    def test_htf_touch_after_the_dead_key_and_hole_tests(self):
        zh = T.Zone(kind=T.KD_FVG_UP, dir=1, top=99.0, bottom=95.0, oTop=99.0, oBot=95.0, formT=tm(0), confT=tm(5),
                    confBar=5, tfSec=86400, ce=97.0, formAtr=10.0)
        k = (T.KD_FVG_UP, 396, tm(0))
        r = Rig(hole=[i == 3 for i in range(40)])
        o = r.step(5, m13=T.M13Out(htfFvg=[zh])).m04
        self.assertEqual((o.holeSkipped, o.arrivalRejected, list(r.es.m06.deadKeys)), ([k], [], []))
        r = Rig()
        r.es.m06.deadKeys.append(k)
        o = r.step(5, m13=T.M13Out(htfFvg=[zh])).m04
        self.assertEqual((o.deadSkipped, o.arrivalRejected), ([k], []))

    def test_chart_zone_and_point_level_enter_on_a_touch(self):
        # R-163 (a) is for T10 only: the bar that completes a chart gap touches its near edge
        for kind, top, bot in ((T.KD_FVG_UP, 99.0, 95.0), (T.KD_FVG_DN, 105.0, 101.0)):
            r = Rig()
            r.step(5, m07=T.M07Out(toInsert=[zone_liq(r.ctx, kind, top, bot, 5)]))
            self.assertEqual([x.kind for x in r.pool], [kind])
        r = Rig()
        r.step(6, pivots=[pv(1, 101.0, 1, 6), pv(-1, 99.0, 1, 6)])
        self.assertEqual(sorted(x.price for x in r.pool), [99.0, 101.0])

    def test_htf_zone_with_na_atrE_parks(self):
        r = Rig()
        zh = T.Zone(kind=T.KD_FVG_UP, dir=1, top=80.0, bottom=75.0, oTop=80.0, oBot=75.0, formT=tm(0), confT=tm(3),
                    confBar=5, tfSec=86400, ce=77.5, formAtr=10.0)
        o = r.step(5, AE=NAN, m13=T.M13Out(htfFvg=[zh]))
        self.assertEqual((len(r.pool), len(r.es.m04.imPark), o.m04.parked), (0, 1, [(T.KD_FVG_UP, 320, tm(0))]))

    def test_htf_zone_anchor_scan_from_its_close(self):
        r = Rig(overrides={1: (100.0, 141.0, 99.0, 100.0), 4: (100.0, 140.25, 99.0, 100.0)})
        zh = T.Zone(kind=T.KD_FVG_DN, dir=-1, top=145.0, bottom=140.0, oTop=145.0, oBot=140.0, formT=tm(0),
                    confT=tm(3), confBar=5, tfSec=86400, ce=142.5, formAtr=10.0)
        o = r.step(5, m13=T.M13Out(htfFvg=[zh]))                 # bar 1 (< confT) is ignored, bar 4 traded
        self.assertEqual(o.m04.arrivalRejected, [(T.KD_FVG_DN, 560, tm(0))])

    def test_budget_trim_farthest_first_incumbent_kept(self):
        r = Rig(n=50)
        pivs = [pv(1, 102.0 + 2 * k, k, 45) for k in range(41)]                # 102 .. 182, 2 apart > tol
        far = T.new_liq(9, T.KD_BSL, T.SRC_SWING, 1, 3600, 182.0, 184.0, 182.0, tm(40), 0, 40, 45, 0.25)
        r.es.m17.bestUp = far                                    # T+ at t-1 is never trimmed
        o = r.step(45, pivots=pivs)
        prices = [x.price for x in r.pool]
        self.assertEqual(len(prices), 40)
        self.assertIn(182.0, prices)
        self.assertNotIn(180.0, prices)
        self.assertEqual([(e.fromSt, e.toSt) for e in o.m04.events], [(3, 14)])

    def test_reentry_into_a_full_pool(self):
        r = Rig(n=50)
        r.step(45, pivots=[pv(1, 102.0 + 2 * k, k, 45) for k in range(40)])    # full: 102 .. 180
        o = r.step(46, m13=T.M13Out(pivots=[pv(1, 181.5, 0, 46, p=3, tf_sec=86400, row="HTF")]))
        self.assertEqual(len(r.pool), 40)                        # 181.5 is not nearer than 180: stays out
        self.assertEqual(o.m04.reentered, [])
        o = r.step(47, A=5.0, m13=T.M13Out(pivots=[pv(1, 103.0, 1, 47, p=3, tf_sec=86400, row="HTF")]))
        self.assertEqual(len(r.pool), 40)                        # nearer: enters, 180 trimmed at once (R-L13)
        prices = [x.price for x in r.pool]
        self.assertIn(103.0, prices)
        self.assertNotIn(180.0, prices)
        self.assertNotIn(181.5, prices)
        self.assertEqual([(e.fromSt, e.toSt) for e in o.m04.events if e.toSt == 14], [(4, 14)])

    def test_park_cap(self):
        r = Rig(n=40)
        zs = [T.Zone(kind=T.KD_FVG_DN, dir=-1, top=150.0 + 2 * k + 1, bottom=150.0 + 2 * k, oTop=151.0 + 2 * k,
                     oBot=150.0 + 2 * k, formT=tm(k % 5), confT=tm(5), confBar=6, tfSec=86400 + k, ce=0.0,
                     formAtr=10.0) for k in range(31)]
        o = r.step(6, AE=NAN, m13=T.M13Out(htfFvg=zs))
        park = r.es.m04.imPark
        self.assertEqual(len(park), 30)
        self.assertNotIn(210.0, [x.price for x in park])
        self.assertEqual([(e.toSt) for e in o.m04.events], [14])

    def test_chart_zone_lockout(self):
        r = Rig()
        z = zone_liq(r.ctx, T.KD_FVG_UP, 90.0, 88.0, 5)
        r.step(5, m07=T.M07Out(toInsert=[z]))
        z.maxAway = 5.0                                          # as M06 Z2 would
        for t in (6, 7):
            r.step(t)
            self.assertEqual(z.st, 3)                            # t - confBar < 3
        z.maxAway = 0.99
        r.step(8)
        self.assertEqual(z.st, 3)                                # maxAway < 1
        z.maxAway = 1.0
        r.step(9)
        self.assertEqual(z.st, 4)

    def test_point_lockout_switch(self):
        L.LOCKOUT_ZONES_ONLY = False
        try:
            r = Rig()
            r.step(5, pivots=[pv(1, 120.0, 0, 5)])
            r.step(6)
            self.assertEqual(r.pool[0].st, 3)                    # ARCH §6.2 literal reading: points locked too
        finally:
            L.LOCKOUT_ZONES_ONLY = True


class TestSources(unittest.TestCase):
    def test_style_templates(self):
        s = L.resolve_sources(T.Inputs(style="Scalping"), 300)
        self.assertEqual((s["chartSwings"], s["htfSwings"], s["pw"], s["rangeEdges"], s["chartFvg"], s["htfFvg"]),
                         (True, False, False, False, True, False))
        s = L.resolve_sources(T.Inputs(style="Swing"), 14400)
        self.assertEqual((s["chartSwings"], s["htfSwings"], s["stfSwings"], s["pm"], s["sessions"]),
                         (False, True, False, True, False))
        self.assertTrue(L.resolve_sources(T.Inputs(style="Swing"), 3600)["sessions"])
        # ARCH §20.2 R-11 / DOL T4: sessions OFF above 1h in every style's default; an explicit input still wins
        self.assertFalse(L.resolve_sources(T.Inputs(), 14400)["sessions"])
        self.assertTrue(L.resolve_sources(T.Inputs(), 3600)["sessions"])
        self.assertTrue(L.resolve_sources(T.Inputs(sources={"sessions": True}), 14400)["sessions"])
        s = L.resolve_sources(T.Inputs(style="Custom"), 3600)
        self.assertEqual(s, L.resolve_sources(T.Inputs(), 3600))
        s = L.resolve_sources(T.Inputs(style="Swing", sources={"htfStfSwings": True}), 3600)
        self.assertTrue(s["stfSwings"] and s["htfSwings"])
        for k in L.OFF_EVERYWHERE:
            self.assertFalse(L.resolve_sources(T.Inputs(), 3600)[k])

    def test_chart_swings_off(self):
        r = Rig(inputs={"sources": {"chartSwings": False}})
        r.step(5, pivots=[pv(1, 120.0, 0, 5)])
        self.assertEqual(r.pool, [])


# =====================================================================================================================
# M05
# =====================================================================================================================
class TestM05Regions(unittest.TestCase):
    def regions(self, members, A=10.0, close=100.0):
        r = Rig()
        r.ctx.close[10] = close
        r.es.m04.lqPool.extend(members)
        bar, bo = T.BarView(r.ctx, 10), r.bo(10, A=A)
        return L.step_m05(r.ctx, r.es, bar, bo).lqRegions

    def liq(self, i, price, side=1, src=T.SRC_SWING, form=None, kind=None, st=4, touches=0):
        kind = (T.KD_BSL if side > 0 else T.KD_SSL) if kind is None else kind
        return T.new_liq(i, kind, src, side, 3600, price, price, price, tm(i if form is None else form), 0, 0, 0,
                         0.25, st=st, rc=L.SRC_RC_BIT.get(src, 0), touches=touches)

    def test_bounded_span_boundary_and_attributes(self):
        a = self.liq(0, 102.0, touches=2)
        b = self.liq(1, 109.5, src=T.SRC_PD)                     # 7.5 = 0.75*A from the first member: joins
        c = self.liq(2, 109.75, touches=1)                       # 7.75: opens a new region
        regs = self.regions([c, b, a])
        self.assertEqual(len(regs), 2)
        r0 = regs[0]
        self.assertEqual((r0.side, r0.lo, r0.hi, r0.centre, r0.nMembers, r0.nIndep, r0.touches),
                         (1, 102.0, 109.5, 105.75, 2, 2, 2))
        self.assertEqual(r0.srcMask, T.RC_SRC_SWING | T.RC_SRC_PD)
        self.assertEqual((r0.primaryKey, r0.dAtr), (a.key(), 0.2))
        self.assertEqual((a.regionId, b.regionId, c.regionId), (0, 0, 1))
        for x in (a, b):
            self.assertTrue(T.has_bit(x.rc, T.RC_REGION_MULTI) and T.has_bit(x.rc, T.RC_CONFLUENCE))
        self.assertFalse(T.has_bit(c.rc, T.RC_REGION_MULTI) or T.has_bit(c.rc, T.RC_CONFLUENCE))

    def test_no_chaining(self):
        regs = self.regions([self.liq(0, 102.0), self.liq(1, 108.0), self.liq(2, 114.0)])
        self.assertEqual([(g.lo, g.hi) for g in regs], [(102.0, 108.0), (114.0, 114.0)])

    def test_sides_states_and_zone_family(self):
        z = self.liq(3, 95.0, side=-1, src=T.SRC_IMB, kind=T.KD_FVG_UP)
        s = self.liq(4, 96.0, side=-1, form=3)                   # same formT as the zone: nIndep 1
        dead = self.liq(5, 97.0, side=-1, st=13)
        regs = self.regions([z, s, dead])
        self.assertEqual(len(regs), 1)
        g = regs[0]
        self.assertEqual((g.side, g.nMembers, g.nIndep, g.primaryKey), (-1, 2, 1, s.key()))
        # ARCH §20.2 R-13: a zone member is the imbalance family, the swing the structure family -> 2 families
        self.assertEqual(g.nFam, 2)
        self.assertTrue(T.has_bit(s.rc, T.RC_CONFLUENCE) and T.has_bit(z.rc, T.RC_CONFLUENCE))
        self.assertEqual(dead.regionId, -1)

    def test_r57_families_per_member(self):
        # a lone HTF FVG carrying RC_SRC_HTF is one family (imbalance only; its source bits are not read)
        h = self.liq(3, 105.0, src=T.SRC_HTF, kind=T.KD_FVG_DN)
        self.assertTrue(T.has_bit(h.rc, T.RC_SRC_HTF))
        g = self.regions([h])[0]
        self.assertEqual((g.nFam, g.srcMask), (1, T.RC_SRC_HTF))
        self.assertFalse(T.has_bit(h.rc, T.RC_CONFLUENCE))
        # an HTF FVG and an HTF pivot level: imbalance + structure = 2
        h = self.liq(3, 105.0, src=T.SRC_HTF, kind=T.KD_FVG_DN)
        p = self.liq(4, 106.0, src=T.SRC_HTF)
        self.assertEqual(self.regions([h, p])[0].nFam, 2)
        # one merged point pool spanning swing and PD: 2 families from one member; swing + STF: 1 (structure)
        m = self.liq(5, 105.0)
        m.rc |= T.RC_SRC_PD
        self.assertEqual(self.regions([m])[0].nFam, 2)
        self.assertTrue(T.has_bit(m.rc, T.RC_CONFLUENCE))
        m = self.liq(5, 105.0)
        m.rc |= T.RC_SRC_STF | T.RC_SRC_HTF
        self.assertEqual(self.regions([m])[0].nFam, 1)
        # sessions and OR are one family; a range edge is its own
        a, b = self.liq(6, 105.0, src=T.SRC_LDN), self.liq(7, 106.0, src=T.SRC_OR)
        self.assertEqual(self.regions([a, b])[0].nFam, 1)
        a, b = self.liq(6, 105.0, src=T.SRC_LDN), self.liq(7, 106.0, src=T.SRC_RANGE, kind=T.KD_RNG_H)
        self.assertEqual(self.regions([a, b])[0].nFam, 2)

    def test_na_atr_each_member_alone_and_bits_cleared(self):
        a, b = self.liq(0, 102.0), self.liq(1, 102.0, src=T.SRC_PD)
        a.rc = T.set_bit(a.rc, T.RC_REGION_MULTI)
        regs = self.regions([a, b], A=NAN)
        self.assertEqual(len(regs), 2)
        self.assertTrue(math.isnan(regs[0].dAtr))
        self.assertFalse(T.has_bit(a.rc, T.RC_REGION_MULTI))

    def test_ties_by_key(self):
        a, b = self.liq(1, 105.0), self.liq(0, 95.0, side=1)    # equal distance, same side (synthetic)
        regs = self.regions([a, b], A=1.0)
        self.assertEqual(regs[0].primaryKey, min(a.key(), b.key()))


# =====================================================================================================================
# R-72 operator rounding (ARCH §20.2 R-72, MATH §0.3; notes/r72_coverage.md group C): constructed near ties
# =====================================================================================================================
EPS = 3e-10        # operands EPS apart are equal after nine-digit rounding ("tv9") and different as doubles ("raw")


def mode_rig(key, mode, **kw):
    """A Rig whose scenario sets one comparison key (the module reads it at every step)."""
    r = Rig(**kw)
    r.ctx.scenario[key] = mode
    return r


def fvg_zone(d=1, top=110.0, bot=100.0):
    return L.ZoneX(kind=T.KD_FVG_UP if d > 0 else T.KD_FVG_DN, dir=d, top=top, bottom=bot, oTop=top, oBot=bot,
                   formT=tm(1), confT=tm(3), confBar=2, tfSec=3600, ce=(top + bot) / 2.0, formAtr=10.0, lastBar=2)


class TestR72Keys(unittest.TestCase):
    def test_default_raw_and_bad_values(self):
        r = Rig()
        for key, read, init in (("m04_compare", L.m04_compare, L.init_m04), ("m05_compare", L.m05_compare, L.init_m05),
                                ("m07_compare", L.m07_compare, L.init_m07)):
            self.assertEqual(read(r.ctx), "tv9")                 # R-72 default
            r.ctx.scenario[key] = "raw"
            self.assertEqual(read(r.ctx), "raw")
            r.ctx.scenario[key] = "tv8"
            with self.assertRaisesRegex(ValueError, key):
                init(r.ctx)
            del r.ctx.scenario[key]
        self.assertEqual(L.init_m07(r.ctx).cmp, "tv9")

    def test_bad_value_set_after_init_raises_at_the_step(self):
        for key in ("m04_compare", "m05_compare", "m07_compare"):
            r = mode_rig(key, "bogus")
            with self.assertRaisesRegex(ValueError, key):
                r.step(5)

    def test_engine_registry_lists_the_three_keys(self):
        for key, mod in (("m04_compare", "M04"), ("m05_compare", "M05"), ("m07_compare", "M07")):
            self.assertEqual(E.R72_KEYS[key], (mod,))
            self.assertEqual(E.RAW_COMPARE[key], "raw")

    def test_operator_helper(self):
        a, b = 1.0, 1.0 + EPS
        for op, tv9, raw in (("<", False, True), ("<=", True, True), (">", False, False), (">=", True, False),
                             ("==", True, False), ("!=", False, True)):
            self.assertEqual((L._cmp(a, op, b, "tv9"), L._cmp(a, op, b, "raw")), (tv9, raw), op)
            self.assertEqual(L._cmp(a, op, b), tv9, op)          # default mode
            for x, y in ((NAN, 1.0), (1.0, NAN), (None, 1.0)):    # na compares false, `!=` too (MATH §0.3)
                self.assertFalse(L._cmp(x, op, y, "tv9") or L._cmp(x, op, y, "raw"), (op, x, y))
        self.assertTrue(L._cmp(1.0, "<", 1.0 + 6e-10, "tv9"))    # 1.0000000006 rounds to 1.000000001
        self.assertTrue(L._valid_pos(1e-9, "tv9"))
        self.assertFalse(L._valid_pos(EPS, "tv9"))               # rounds to 0
        self.assertTrue(L._valid_pos(EPS, "raw"))
        with self.assertRaises(ValueError):
            L._cmp(1.0, "<", 2.0, "tv8")


class TestR72M07(unittest.TestCase):
    def test_gap_015A_near_tie(self):
        # (l_t - h_{t-2}) >= 0.15 A: gap 1.5 - 3e-10 equals 1.5 after rounding (tv9 detects), raw misses it
        for mode, n in (("tv9", 1), ("raw", 0)):
            r = mode_rig("m07_compare", mode, overrides={9: IMPULSE_UP, 10: (102.0, 104.0, 102.5 - EPS, 103.0)})
            o = r.m07(10)
            self.assertEqual(len(o.newFvg), n, mode)
            if n:
                self.assertEqual(o.newFvg[0].top, 102.5 - EPS)   # stored values stay raw: only the test rounds

    def test_strict_gap_test_near_tie(self):
        # l_t > h_{t-2} with l_t = h_{t-2} + 3e-10: no gap under tv9; raw sees one (0.15 A = 1.5e-10 here)
        for mode, n in (("tv9", 0), ("raw", 1)):
            r = mode_rig("m07_compare", mode, overrides={10: (102.0, 104.0, 101.0 + EPS, 103.0)})
            self.assertEqual(len(r.m07(10, A=1e-9).newFvg), n, mode)

    def test_A_inside_the_rounding_is_not_positive(self):
        for mode, n in (("tv9", 0), ("raw", 1)):
            r = mode_rig("m07_compare", mode, overrides={9: IMPULSE_UP, 10: (102.0, 104.0, 102.5, 103.0)})
            self.assertEqual(len(r.m07(10, A=EPS).newFvg), n, mode)

    def test_quality_gate_near_tie(self):
        # MATH F-11b gate q >= 0.45 (R-10): with the threshold set 3e-10 above q, tv9 passes and raw gates
        ov = {9: IMPULSE_UP, 10: (102.0, 104.0, 102.5, 103.0)}
        q = Rig(overrides=ov).m07(10).newFvg[0].qual
        old = L.FVG_QMIN
        try:
            L.FVG_QMIN = q + EPS
            for mode, cand in (("tv9", 1), ("raw", 0)):
                o = mode_rig("m07_compare", mode, overrides=ov).m07(10)
                self.assertEqual((len(o.newFvg), len(o.toInsert), o.gated), (1, cand, 1 - cand), mode)
        finally:
            L.FVG_QMIN = old

    def test_bos_tracker_near_tie(self):
        # C_t > obSwingH and C_t < obSwingL with 3e-10 / 1e-10 margins: no BOS under tv9, both BOS under raw
        for mode, bos in (("tv9", None), ("raw", 10)):
            r = mode_rig("m07_compare", mode, overrides={10: (100.0, 101.0, 99.0, 100.0 + EPS)})
            st = r.es.m07
            st.obSwingH, st.obSwingL = 100.0, 100.0 + 4e-10
            r.m07(10)
            self.assertEqual((st.bosUpBar, st.bosDnBar), (bos, bos), mode)

    def test_quality_direction_range_and_A2_guards(self):
        # C_{t-1} > O_{t-1} by 3e-10: tv9 halves q (no direction), raw does not; gap 12 -> 0.20, body ~0
        r = Rig(overrides={9: (100.0, 111.0, 99.0, 100.0 + EPS), 10: (113.0, 114.0, 113.0, 113.5)})
        bar = T.BarView(r.ctx, 10)
        self.assertAlmostEqual(L.fvg_quality(r.ctx, bar, 10.0, 1, None, "tv9"), 0.1, places=7)
        self.assertAlmostEqual(L.fvg_quality(r.ctx, bar, 10.0, 1, None, "raw"), 0.2, places=7)
        # range 3e-10 > 0: tv9 rho = 0 and no direction (0.1); raw rho = 1 and direction (0.4)
        r = Rig(overrides={9: (100.0, 100.0 + EPS, 100.0, 100.0 + EPS), 10: (113.0, 114.0, 113.0, 113.5)})
        bar = T.BarView(r.ctx, 10)
        self.assertAlmostEqual(L.fvg_quality(r.ctx, bar, 10.0, 1, None, "tv9"), 0.1, places=7)
        self.assertAlmostEqual(L.fvg_quality(r.ctx, bar, 10.0, 1, None, "raw"), 0.4, places=7)
        # A'' = ATR14_{t-2} = 3e-10: <= 0 after rounding (q na under tv9), positive under raw
        r.ctx.series["atr14"][8] = EPS
        self.assertTrue(math.isnan(L.fvg_quality(r.ctx, bar, 10.0, 1, None, "tv9")))
        self.assertFalse(math.isnan(L.fvg_quality(r.ctx, bar, 10.0, 1, None, "raw")))

    def test_quality_at_zero_atr(self):
        # ARCH §20.2 R-162 (a), MATH F-11b, §0.3: A'' <= 0 after nine digits -> q na; A'' na -> nz falls back to A_t
        kw = {"overrides": {8: (100.0, 101.0, 99.0, 100.0), 9: (100.0, 112.0, 100.0, 112.0),
                            10: (113.0, 114.0, 113.0, 113.5)}}
        for a2, a_t, want in ((0.0, 10.0, NAN), (4e-10, 10.0, NAN), (NAN, 10.0, 0.8), (NAN, 0.0, NAN),
                              (NAN, 4e-10, NAN), (NAN, NAN, NAN), (6e-10, 10.0, 0.8), (10.0, 0.0, 0.8)):
            r = Rig(**kw)
            r.ctx.series["atr14"][8] = a2                        # body 12 >= 1.2 A'', rho 1, gap 12 >= 0.75 A'', no BOS
            np.testing.assert_equal(round(L.fvg_quality(r.ctx, T.BarView(r.ctx, 10), a_t, 1, None), 12), want,
                                    err_msg=str((a2, a_t)))
        for a2, n in ((0.0, 0), (4e-10, 0), (NAN, 1)):           # q na: tracked, no candidate
            r = Rig(**kw)
            r.ctx.series["atr14"][8] = a2
            o = r.m07(10)
            self.assertEqual((len(r.es.m07.imFvg), len(o.toInsert), o.gated), (1, n, 1 - n), a2)
            self.assertEqual(r.es.m07.imFvg[0].qual != r.es.m07.imFvg[0].qual, n == 0)

    def test_mitigation_edges_near_tie(self):
        # R-L16 ladder: low within 3e-10 above top / CE / bottom counts under tv9 (1 / 2 / 3), one step less raw
        for low, m_tv9 in ((110.0 + EPS, 1), (105.0 + EPS, 2), (100.0 + EPS, 3)):
            got = []
            for mode in ("tv9", "raw"):
                z = fvg_zone(1)
                L._mitigate(z, 113.0, low, mode)
                got.append(z.mitig)
            self.assertEqual(got, [m_tv9, m_tv9 - 1], low)
        for high, m_tv9 in ((100.0 - EPS, 1), (105.0 - EPS, 2), (110.0 - EPS, 3)):   # bearish mirror
            got = []
            for mode in ("tv9", "raw"):
                z = fvg_zone(-1)
                L._mitigate(z, high, 90.0, mode)
                got.append(z.mitig)
            self.assertEqual(got, [m_tv9, m_tv9 - 1], high)
        # crop test low < top: low 3e-10 under the top is "at" the top under tv9 (no crop), raw crops
        z, zr = fvg_zone(1), fvg_zone(1)
        L._mitigate(z, 113.0, 110.0 - EPS, "tv9")
        L._mitigate(zr, 113.0, 110.0 - EPS, "raw")
        self.assertEqual((z.mitig, z.top, zr.mitig, zr.top), (1, 110.0, 1, 110.0 - EPS))

    def test_inversion_near_tie_through_the_step(self):
        # close 3e-10 under the bullish zone's bottom: tv9 keeps the FVG (full mitigation), raw inverts it
        for mode, inv in (("tv9", False), ("raw", True)):
            r = mode_rig("m07_compare", mode, n=40, inputs={"sources": {"chartFvg": False}},
                         overrides={5: (104.0, 108.0, 99.5, 100.0 - EPS)})
            z = fvg_zone(1)
            r.es.m07.imFvg.append(z)
            o = r.m07(5)
            self.assertEqual((o.newIfvg, len(r.es.m07.imFvg), len(r.es.m07.imIfvg)),
                             (inv, int(not inv), int(inv)), mode)
            if not inv:
                self.assertEqual(z.mitig, 3)

    def test_ifvg_upkeep_near_tie(self):
        # resistance iFVG (dir -1): close 3e-10 above the top leaves under raw only; support mirrored
        for d, c in ((-1, 110.0 + EPS), (1, 100.0 - EPS)):
            self.assertEqual((L._ifvg_drop(fvg_zone(d), c, 5, "tv9"), L._ifvg_drop(fvg_zone(d), c, 5, "raw")),
                             (False, True), d)
        # body close inside: bottom < C < top with C 3e-10 above the bottom counts under raw only
        zt, zr = fvg_zone(-1), fvg_zone(-1)
        L._ifvg_drop(zt, 100.0 + EPS, 5, "tv9")
        L._ifvg_drop(zr, 100.0 + EPS, 5, "raw")
        self.assertEqual((zt.nIn, zr.nIn), (0, 1))

    def test_ifvg_merge_overlap_near_tie(self):
        # ARCH §13.2: an inverted bullish FVG [100, 110] merges into an iFVG (dir -1) whose bottom is 3e-10 above 110
        # under tv9 (touching after rounding), not under raw
        r = Rig()
        bar = T.BarView(r.ctx, 10)
        for mode, n in (("tv9", 1), ("raw", 2)):
            st = L.init_m07(r.ctx)
            y = fvg_zone(-1, top=120.0, bot=110.0 + EPS)
            y.isIfvg = True
            st.imIfvg.append(y)
            out = L.M07OutX()
            L._invert(st, fvg_zone(1), bar, out, mode)
            self.assertEqual(len(st.imIfvg), n, mode)
            if n == 1:
                self.assertEqual((y.top, y.bottom, y.nMerged), (120.0, 100.0, 2))

    def test_ifvg_keeps_the_inverted_gaps_own_range(self):
        # ARCH §20.2 R-156 (a): the stored record becomes the union, the first gap's own oBot / oTop stay beside it
        r = Rig()
        st, out, bar = L.init_m07(r.ctx), L.M07OutX(), T.BarView(r.ctx, 10)
        L._invert(st, fvg_zone(1), bar, out, "tv9")
        L._invert(st, fvg_zone(1, top=115.0, bot=108.0), bar, out, "tv9")
        y, = st.imIfvg
        self.assertEqual((y.oBot, y.oTop, y.invBot, y.invTop), (100.0, 115.0, 100.0, 110.0))


class TestR72M04(unittest.TestCase):
    def test_merge_tolerance_near_tie(self):
        # DOL §3.3 g <= 0.10 A: g = 1.0 + 3e-10 merges under tv9, is a new candidate under raw
        for mode, n in (("tv9", 1), ("raw", 2)):
            r = mode_rig("m04_compare", mode)
            r.step(5, pivots=[pv(1, 120.0, 0, 5)])
            r.step(6, pivots=[pv(1, 121.0 + EPS, 1, 6)])
            self.assertEqual(len(r.pool), n, mode)

    def test_outer_print_near_tie(self):
        # outer print (P' - P) side > 0.5 tick: 0.125 + 3e-10 is not outer under tv9 (key and price kept)
        for mode, price in (("tv9", 120.0), ("raw", 120.125 + EPS)):
            r = mode_rig("m04_compare", mode)
            r.step(5, pivots=[pv(1, 120.0, 0, 5)])
            r.step(6, pivots=[pv(1, 120.125 + EPS, 1, 6)])
            self.assertEqual((len(r.pool), r.pool[0].price, r.pool[0].eqCount), (1, price, 1), mode)

    def test_arrival_trade_through_near_tie(self):
        # strict high_t > P with high 3e-10 above P: tv9 equality passes, raw rejects and kills the key
        k = (T.KD_BSL, 404, tm(0))
        for mode, n, dead in (("tv9", 1, []), ("raw", 0, [k])):
            r = mode_rig("m04_compare", mode)
            r.step(5, pivots=[pv(1, 101.0 - EPS, 0, 5)])
            self.assertEqual((len(r.pool), list(r.es.m06.deadKeys)), (n, dead), mode)

    def test_anchor_scan_near_tie(self):
        # DOL §3.3 anchor scan: a high 3e-10 above P on a scanned bar is a print under tv9, a trade-through raw
        r = Rig(overrides={4: (100.0, 130.0 + EPS, 99.0, 100.0)})
        self.assertEqual(L.anchor_scan(r.ctx, 1, 130.0, tm(3), 6, None, "tv9"), (True, 4))
        self.assertEqual(L.anchor_scan(r.ctx, 1, 130.0, tm(3), 6, None, "raw"), (False, 3))
        # on the arrival bar itself only the print test runs (== under tv9, no print under raw)
        r = Rig(overrides={6: (100.0, 130.0 + EPS, 99.0, 100.0)})
        self.assertEqual(L.anchor_scan(r.ctx, 1, 130.0, tm(3), 6, None, "tv9"), (True, 6))
        self.assertEqual(L.anchor_scan(r.ctx, 1, 130.0, tm(3), 6, None, "raw"), (True, 3))

    def test_reentry_10_atrE_near_tie(self):
        # d_E = |P - C|/atrE = 10 + 3e-10 enters under tv9 (<= 10), stays in the registry under raw
        for mode, n in (("tv9", 1), ("raw", 0)):
            r = mode_rig("m04_compare", mode)
            r.step(6, m13=T.M13Out(pivots=[pv(1, 200.0 + 3e-9, 0, 6, p=3, tf_sec=86400, row="HTF")]))
            self.assertEqual((len(r.pool), len(r.es.m04.lqReg)), (n, 1), mode)

    def test_ejection_15_atrE_near_tie(self):
        # d_E = 15 + 3e-10 stays under tv9 (not > 15), is ejected under raw
        for mode, n in (("tv9", 1), ("raw", 0)):
            r = mode_rig("m04_compare", mode)
            r.step(5, AE=20.0, pivots=[pv(1, 400.0 + 6e-9, 0, 5)])
            self.assertEqual(len(r.pool), n, mode)

    def test_zone_lockout_maxaway_near_tie(self):
        # ARCH §6.2 origin lockout maxAway >= 1: 1 - 3e-10 promotes under tv9, not under raw
        for mode, st in (("tv9", 4), ("raw", 3)):
            r = mode_rig("m04_compare", mode)
            z = zone_liq(r.ctx, T.KD_FVG_UP, 90.0, 88.0, 5)
            r.step(5, m07=T.M07Out(toInsert=[z]))
            z.maxAway = 1.0 - EPS
            r.step(8)
            self.assertEqual(z.st, st, mode)

    def test_farthest_near_tie_goes_to_the_larger_key(self):
        # R-L15 / R-L24: distances 50 and 50 + 1e-11 tie after rounding -> the larger key (tv9); raw: the farther
        near = T.new_liq(0, T.KD_BSL, T.SRC_SWING, 1, 3600, 150.0, 152.0, 150.0, tm(5), 0, 5, 5, 0.25)
        far = T.new_liq(1, T.KD_BSL, T.SRC_SWING, 1, 3600, 150.0 + 1e-11, 152.0, 150.0, tm(0), 0, 0, 5, 0.25)
        self.assertGreater(near.key(), far.key())
        self.assertIs(L._farthest([far, near], 100.0, None, "tv9"), near)
        self.assertIs(L._farthest([far, near], 100.0, None, "raw"), far)
        self.assertIs(L._farthest([near, far], 100.0, None, "raw"), far)
        with self.assertRaises(ValueError):
            L._farthest([near], 100.0, None, "tv8")

    def test_budget_trim_near_tie(self):
        # 41 candidates: BSL 180 + 1e-11 and SSL 20 are both 80 from C; the trim removes the larger key (SSL) under
        # tv9 and the farther (BSL) under raw
        for mode, gone in (("tv9", 20.0), ("raw", 180.0 + 1e-11)):
            r = mode_rig("m04_compare", mode, n=50)
            piv = [pv(1, 102.0 + 2 * k, k, 45) for k in range(39)] + [pv(1, 180.0 + 1e-11, 39, 45),
                                                                    pv(-1, 20.0, 40, 45)]
            o = r.step(45, pivots=piv)
            prices = [x.price for x in r.pool]
            self.assertEqual(len(prices), 40, mode)
            self.assertNotIn(gone, prices, mode)
            self.assertEqual([(e.fromSt, e.toSt) for e in o.m04.events], [(3, 14)], mode)

    def test_full_pool_reentry_near_tie(self):
        # R-L13: enter a full pool only when strictly nearer than the farthest (180, d 80): 80 - 3e-10 is not nearer
        # under tv9 and is nearer under raw (180 trimmed)
        for mode, enters in (("tv9", False), ("raw", True)):
            r = mode_rig("m04_compare", mode, n=50)
            r.step(45, pivots=[pv(1, 102.0 + 2 * k, k, 45) for k in range(40)])
            r.step(46, m13=T.M13Out(pivots=[pv(-1, 20.0 + EPS, 0, 46, p=3, tf_sec=86400, row="HTF")]))
            prices = [x.price for x in r.pool]
            self.assertEqual((len(prices), 20.0 + EPS in prices, 180.0 in prices), (40, enters, not enters), mode)


class TestR72M05(unittest.TestCase):
    def regions(self, mode, members, A=10.0):
        r = mode_rig("m05_compare", mode)
        r.ctx.close[10] = 100.0
        r.es.m04.lqPool.extend(members)
        return L.step_m05(r.ctx, r.es, T.BarView(r.ctx, 10), r.bo(10, A=A)).lqRegions

    def liq(self, i, price):
        return T.new_liq(i, T.KD_BSL, T.SRC_SWING, 1, 3600, price, price, price, tm(i), 0, 0, 0, 0.25, st=4)

    def test_bounded_span_near_tie(self):
        # ARCH §6.4: join within 0.75 A of the region's first member; 7.5 + 3e-10 joins under tv9 only
        for mode, n in (("tv9", 1), ("raw", 2)):
            regs = self.regions(mode, [self.liq(0, 102.0), self.liq(1, 109.5 + EPS)])
            self.assertEqual(len(regs), n, mode)

    def test_A_inside_the_rounding(self):
        # A_t = 3e-10: not > 0 under tv9 (each member alone, d na); raw spans 2.25e-10 and joins equal prices
        regs = self.regions("tv9", [self.liq(0, 102.0), self.liq(1, 102.0)], A=EPS)
        self.assertEqual(len(regs), 2)
        self.assertTrue(math.isnan(regs[0].dAtr))
        regs = self.regions("raw", [self.liq(0, 102.0), self.liq(1, 102.0)], A=EPS)
        self.assertEqual((len(regs), regs[0].nMembers), (1, 2))
        self.assertAlmostEqual(regs[0].dAtr, 2.0 / EPS)


# =====================================================================================================================
# Engine call sites and a random-walk invariant run
# =====================================================================================================================
class TestEngineWiring(unittest.TestCase):
    def test_registry_resolves_this_file(self):
        reg = E.Registry()
        self.assertIs(reg.fn("M04", "step_m04").__code__, L.step_m04.__code__)
        self.assertIs(reg.fn("M05", "init_m05").__code__, L.init_m05.__code__)
        self.assertIs(reg.fn("M07", "step_m07").__code__, L.step_m07.__code__)

    def test_engine_runs_liquidity_with_stub_neighbours(self):
        import test_engine_scaffold as SC
        mods = SC.stub_modules()
        del mods["sutr_liquidity"]                                # the real file through the Registry
        out = E.run(SC.candles(8), {"symbol": "ES", "tf": "5"}, providers=mods, upto="E7")
        rec = out["records"]
        self.assertEqual(rec["nPool"], [0] * 8)
        self.assertEqual(rec["nFvg"], [0] * 8)
        self.assertEqual(rec["nRegions"], [0] * 8)


class TestRandomWalkInvariants(unittest.TestCase):
    """600 random-walk bars through M07/M04/M05 with hand-rolled p = 5 pivots and a minimal trade-through removal
    standing in for M06 (test-only): caps, unique keys, X-ARRIVE and the creation-time merge invariant."""

    def test_invariants(self):
        rng = np.random.default_rng(7)
        n = 600
        c = 1000 + np.cumsum(rng.normal(0, 2.5, n))
        o = np.r_[c[0], c[:-1]]
        hi = np.maximum(o, c) + rng.uniform(0, 2, n)
        lo = np.minimum(o, c) - rng.uniform(0, 2, n)
        q = lambda x: np.round(x * 4) / 4                        # noqa: E731
        bars = list(zip(q(o), q(hi), q(lo), q(c)))
        r = Rig(bars=bars)
        h, l = r.ctx.high, r.ctx.low
        tr = np.maximum(h - l, np.abs(h - np.r_[np.nan, r.ctx.close[:-1]]))
        A = 10.0
        for t in range(n):
            # stand-in M06 (E3): remove pool objects traded through at t, dead key
            for x in list(r.pool):
                if x.tradedThrough(h[t], l[t]):
                    r.pool.remove(x)
                    r.es.m06.deadKeys.append(x.key())
            piv = []
            i = t - 5
            if i >= 5:
                if h[i] > h[i - 5:i].max() and h[i] >= h[i + 1:t + 1].max():
                    piv.append(pv(1, float(h[i]), i, t))
                if l[i] < l[i - 5:i].min() and l[i] <= l[i + 1:t + 1].min():
                    piv.append(pv(-1, float(l[i]), i, t))
            before = {x.key() for x in r.pool}
            bo = r.step(t, A=A, AE=A, pivots=piv)
            keys = [x.key() for x in r.pool]
            self.assertEqual(len(keys), len(set(keys)))
            self.assertLessEqual(len(r.pool), 40)
            self.assertLessEqual(len(r.es.m07.imFvg), 60)
            for x in r.pool:                                     # X-ARRIVE: nothing in the pool is traded at t
                if x.key() not in before:
                    self.assertFalse(x.tradedThrough(h[t], l[t]))
            new_pts = [x for x in r.pool if x.key() in bo.m04.inserted and not x.isZone]
            for x in new_pts:                                    # merge invariant at creation (DOL §5.5 #2)
                for y in r.pool:
                    if y is not x and not y.isZone and L.MERGE_CLASS[y.kind] == L.MERGE_CLASS[x.kind]:
                        self.assertGreater(abs(y.price - x.price), 0.10 * A)
        self.assertGreater(r.es.m04.idCounter, 20)
        del tr


if __name__ == "__main__":
    unittest.main()
