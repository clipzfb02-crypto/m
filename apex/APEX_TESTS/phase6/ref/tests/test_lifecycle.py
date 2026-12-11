"""Tests of sutr_lifecycle (M06 Liquidity Lifecycle; ARCH §6.2, §3.3 edge E-5, §4.2 E3; DOL §3.4-§3.5, §5, §6;
BUILD_PLAN S8a). Every fixture is hand-checkable: one level at P = 100 (NQ, tick 0.25), ATR14 constant (A' = 10, so
0.33·A' = 3.3 points) unless a test says otherwise. The comments give the rule each assertion checks.

The engine-integration test uses stand-in providers for the other modules; their values are fixtures for this file
only. Run:

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_lifecycle.py -v
"""
import os
import sys
import types
import unittest

REF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
if REF not in sys.path:
    sys.path.insert(0, REF)

import numpy as np  # noqa: E402

import sutr_engine as E  # noqa: E402
import sutr_lifecycle as L  # noqa: E402
import sutr_types as T  # noqa: E402

NAN = float("nan")
T0, HOUR = 1_700_000_000_000, 3_600_000
WP, SR, FB, AH, NONE = (int(x) for x in (T.LifeLabel.WP, T.LifeLabel.SR, T.LifeLabel.FB, T.LifeLabel.AH,
                                        T.LifeLabel.NONE))


def bars_of(rows):
    """rows: (open, high, low, close) per bar -> candle dicts."""
    return [{"open": o, "high": h, "low": l, "close": c, "volume": 1.0, "openTime": T0 + i * HOUR,
             "closeTime": T0 + (i + 1) * HOUR} for i, (o, h, l, c) in enumerate(rows)]


def flat(n, px=90.0):
    return [(px, px + 1.0, px - 1.0, px)] * n


def make_ctx(rows, atr=10.0, hole=(), gapbar=(), scenario=None, inputs=None, confirmed=True):
    sc = {"symbol": "NQ", "tf": "60"}
    sc.update(scenario or {})
    ctx = E.build_context(bars_of(rows), sc, confirmed, inputs, E.Registry())
    n = ctx.n
    a = np.full(n, float(atr)) if np.isscalar(atr) else np.asarray(atr, dtype=float)
    ctx.series["atr14"] = a
    ctx.series["tr"] = ctx.high - ctx.low
    ctx.series["holeBar"] = np.array([i in set(hole) for i in range(n)])
    ctx.series["gapBar"] = np.array([i in set(gapbar) for i in range(n)])
    ctx.series["warm"] = np.zeros(n, dtype=bool)
    return ctx


_ids = iter(range(1, 10_000_000))


def liq(price=100.0, side=1, kind=None, st=4, rank=None, formT=None, top=None, bottom=None, oTop=None, oBot=None):
    kind = (T.KD_BSL if side > 0 else T.KD_SSL) if kind is None else kind
    top = price if top is None else top
    bottom = price if bottom is None else bottom
    kw = {}
    if oTop is not None:
        kw["oTop"] = oTop
    if oBot is not None:
        kw["oBot"] = oBot
    x = T.new_liq(next(_ids), kind, T.SRC_SWING, side, 3600, price, top, bottom, T0 if formT is None else formT,
                  T0 + HOUR, 0, 0, 0.25, **kw)
    x.st = int(st)
    x.rank = rank
    return x


def bear_fvg(bottom=100.0, top=104.0, st=4, **kw):
    """Bearish FVG above price: side +1, near edge = bottom (DOL §3.1 KD_FVG_DN)."""
    return liq(price=bottom, side=1, kind=T.KD_FVG_DN, st=st, top=top, bottom=bottom, oTop=top, oBot=bottom, **kw)


def bull_fvg(top=100.0, bottom=96.0, st=4, **kw):
    """Bullish FVG below price: side -1, near edge = top (DOL §3.1 KD_FVG_UP)."""
    return liq(price=top, side=-1, kind=T.KD_FVG_UP, st=st, top=top, bottom=bottom, oTop=top, oBot=bottom, **kw)


class H:
    """A minimal E3 harness: the pool, park and registry M04 would hold, M17's best targets, and step()."""

    def __init__(self, ctx, pool=(), park=(), reg=(), best_up=None, best_dn=None):
        self.ctx = ctx
        self.es = T.EngineState(m04=T.M04State(lqPool=list(pool), imPark=list(park), lqReg=list(reg)),
                                m06=L.init_m06(ctx), m17=T.M17State(bestUp=best_up, bestDn=best_dn))
        self.outs = {}

    def step(self, i):
        out = L.step_m06(self.ctx, self.es, T.BarView(self.ctx, i), T.BarOutputs(i=i))
        self.outs[i] = out
        return out

    def run(self, frm, to):
        for i in range(frm, to + 1):
            self.step(i)
        return self.outs[to]

    @property
    def st(self):
        return self.es.m06

    @property
    def pool(self):
        return self.es.m04.lqPool

    def events(self, i):
        return [(e.fromSt, e.toSt, e.rule) for e in self.outs[i].events]


class Base(unittest.TestCase):
    def assertNoInv(self, h):
        self.assertEqual({k: v for k, v in h.st.inv.items() if v}, {})


# =====================================================================================================================
# Point levels: L4-L11
# =====================================================================================================================


class TestTouch(Base):
    def test_touch_episode_and_untouch(self):
        # ARCH §6.2 row 4/5 -> 6: high >= P - tick and high <= P; DOL §5.2 episode rule (> 3 bars); L5 6 -> 4
        rows = flat(10)
        rows[1] = (99.0, 99.75, 98.0, 99.0)     # P - tick: touch
        rows[2] = (99.0, 100.0, 98.0, 99.0)     # = P: touch, same episode (2 - 1 <= 3)
        rows[3] = (99.0, 99.5, 98.0, 99.0)      # < P - tick: 6 -> 4
        rows[7] = (99.0, 100.0, 98.0, 99.0)     # touch again, 7 - 2 = 5 > 3: a new episode
        x = liq()
        h = H(make_ctx(rows), pool=[x])
        h.step(1)
        self.assertEqual(h.events(1), [(4, 6, "L4")])
        self.assertEqual((x.st, x.stBar, x.touches, x.lastTouch), (6, 1, 1, 1))
        self.assertTrue(T.has_bit(x.rc, T.RC_TOUCHED))
        self.assertEqual(h.outs[1].evCode, {1: 0, -1: 0})       # touch is per-object only (AI-L3)
        h.step(2)
        self.assertEqual(h.events(2), [])
        self.assertEqual((x.st, x.stBar, x.touches, x.lastTouch), (6, 1, 1, 2))
        h.step(3)
        self.assertEqual(h.events(3), [(6, 4, "L5")])
        self.assertEqual((x.st, x.stBar), (4, 3))
        h.run(4, 7)
        self.assertEqual(h.events(7), [(4, 6, "L4")])
        self.assertEqual((x.touches, x.lastTouch), (2, 7))
        self.assertNoInv(h)

    def test_touch_does_not_move_states_3_and_11(self):
        # AI-L5: L4 is defined for 4/5 only; state 3 (inserted at t-1) and 11 keep their state and attributes
        rows = flat(3)
        rows[1] = (99.0, 100.0, 98.0, 99.0)
        a, z = liq(st=3), bear_fvg(st=11)
        h = H(make_ctx(rows), pool=[a, z])
        h.step(1)
        self.assertEqual(h.events(1), [])
        self.assertEqual((a.st, a.touches, z.st, z.touches), (3, 0, 11, 0))

    def test_equality_is_no_hit_one_tick_is(self):
        # DOL §2: trade-through is high > P; high == P is a touch
        rows = flat(3)
        rows[1] = (99.0, 100.0, 98.0, 99.0)
        rows[2] = (99.0, 100.25, 98.0, 99.0)
        x = liq()
        h = H(make_ctx(rows), pool=[x])
        h.step(1)
        self.assertEqual(x.st, 6)
        h.step(2)
        self.assertEqual(h.events(2), [(6, 8, "L6")])

    def test_cmp_raw_equals_liq_methods(self):
        # README: touch and trade-through as Liq.touched / Liq.tradedThrough (raw comparisons, AI-L18)
        c = L.Cmp("raw")
        for side in (1, -1):
            x = liq(side=side)
            for hi in np.arange(98.0, 102.01, 0.25):
                for lo in np.arange(98.0, 102.01, 0.25):
                    self.assertEqual(c.traded(side, 100.0, hi, lo), x.tradedThrough(hi, lo))
                    self.assertEqual(c.touched(side, 100.0, hi, lo, 0.25), x.touched(hi, lo, 0.25))


class TestFirstTradeThrough(Base):
    def test_L6_rejected_wp_sr_and_boundary(self):
        # L6: high > P and close <= P -> 8; WP if pen0 = (high - P)/A' < 0.33 else SR (A' = ATR14 of bar t-1)
        rows = flat(3)
        rows[1] = (99.0, 108.0, 98.0, 100.0)      # pen0 = 8/25 = 0.32 -> WP; close == P counts as back inside
        rows[2] = (99.0, 108.25, 98.0, 99.0)      # pen0 = 8.25/25 = 0.33 exactly -> SR
        atr = [25.0, 25.0, 25.0]
        a, b = liq(), liq(price=100.0, formT=T0 + 1)
        h = H(make_ctx(rows, atr=atr), pool=[a])
        out = h.step(1)
        e = out.events[0]
        self.assertEqual((e.fromSt, e.toSt, e.rule, e.label, e.gap), (4, 8, "L6", WP, False))
        self.assertAlmostEqual(e.pen, 0.32, places=15)
        self.assertEqual(a.st, 8)
        self.assertEqual(h.pool, [])
        self.assertEqual(list(h.st.deadKeys), [a.key()])                  # dead key at the first trade-through
        self.assertEqual((out.evCode[1], out.evSweep[1], out.evReject[1]), (8, True, True))
        h.pool.append(b)
        out = h.step(2)
        self.assertEqual((out.events[0].label, out.events[0].pen), (SR, 0.33))
        self.assertNoInv(h)

    def test_wpsr_raw_vs_tv9(self):
        # AI-L18: (103.3 - 100)/10 = 0.32999999999999970 in doubles: raw -> WP, TradingView's 9-digit rule -> SR
        rows = flat(2)
        rows[1] = (99.0, 103.3, 98.0, 99.0)
        for mode, want in (("raw", WP), ("tv9", SR)):
            h = H(make_ctx(rows, scenario={"m06_compare": mode}), pool=[liq()])
            self.assertEqual(h.step(1).events[0].label, want, mode)
        with self.assertRaises(ValueError):
            L.init_m06(make_ctx(rows, scenario={"m06_compare": "fuzzy"}))

    def test_r72_a_prime_near_zero(self):
        # AI-L15 / AI-L18: A' > 0 is a Pine operator. A' = 3e-10 rounds to 0 under tv9: pen (and so the WP/SR label)
        # is na; under raw A' is valid and pen = 8 / 3e-10.
        rows = flat(2)
        rows[1] = (99.0, 108.0, 98.0, 100.0)
        got = {}
        for mode in ("tv9", "raw"):
            h = H(make_ctx(rows, atr=[3e-10] * 2, scenario={"m06_compare": mode}), pool=[liq()])
            e = h.step(1).events[0]
            got[mode] = (e.rule, e.label, e.pen)
            self.assertNoInv(h)
        self.assertEqual(got["tv9"][:2], ("L6", NONE))
        self.assertTrue(np.isnan(got["tv9"][2]))
        self.assertEqual(got["raw"][:2], ("L6", SR))
        self.assertAlmostEqual(got["raw"][2], 8.0 / 3e-10, delta=1.0)
        tv9, raw = L.Cmp("tv9"), L.Cmp("raw")
        self.assertFalse(L._valid_a(3e-10, tv9))
        self.assertTrue(L._valid_a(3e-10, raw))
        self.assertTrue(L._valid_a(6e-10, tv9))                            # rounds to 1e-9 > 0
        self.assertFalse(L._valid_a(NAN, raw))
        self.assertTrue(np.isnan(L._away(1, 100.0, 101.0, 99.0, 3e-10, tv9)))
        self.assertAlmostEqual(L._away(1, 100.0, 101.0, 99.0, 3e-10, raw), 1.0 / 3e-10, delta=1.0)
        # displacement's range > 0 (DOL §6.2): a 3e-10 range is 0 under tv9
        self.assertFalse(tv9.gt(99.0 + 3e-10 - 99.0, 0.0))
        self.assertTrue(raw.gt(99.0 + 3e-10 - 99.0, 0.0))
        self.assertEqual(L.M06StateX().compare, "tv9")                     # the _state(es) upgrade path default

    def test_L7_then_L8_reclaim_k1(self):
        # L7: close > P -> 7b with a Watch {ts, A_w = A', pen0}; L8 close <= P at k = 1 -> 9, WP/SR by max pen
        rows = flat(4)
        rows[1] = (99.0, 105.0, 98.0, 101.0)      # pen0 0.5
        rows[2] = (101.0, 106.0, 99.0, 99.75)     # k = 1, pen = max(0.5, 0.6) = 0.6 -> SR
        x = liq(rank=1)
        h = H(make_ctx(rows), pool=[x], best_up=x)
        out = h.step(1)
        self.assertEqual(h.events(1), [(4, 7, "L7")])
        self.assertEqual((out.evCode[1], out.evSweep[1], out.evReject[1], out.tradedBest[1]), (7, True, False, True))
        self.assertTrue(out.events[0].wasBest)
        self.assertEqual(out.events[0].rankPrev, 1)
        w = h.st.lqWatch[0]
        self.assertEqual((w.key(), w.ts, w.Aw, w.pen, w.k, w.st, w.gap), (x.key(), 1, 10.0, 0.5, 0, 7, False))
        self.assertEqual(x.st, 7)
        out = h.step(2)
        e = out.events[0]
        self.assertEqual((e.fromSt, e.toSt, e.rule, e.k, e.label, e.obj), (7, 9, "L8", 1, SR, "watch"))
        self.assertAlmostEqual(e.pen, 0.6)
        self.assertEqual((out.evCode[1], out.evReclaim[1], out.tradedBest[1]), (9, True, False))
        self.assertEqual(h.st.lqWatch, [])
        self.assertEqual(list(h.st.deadKeys), [x.key()])                  # pushed once, at 7b (AI-L1)
        self.assertNoInv(h)

    def test_L8_reclaim_k2_wp(self):
        rows = flat(4)
        rows[1] = (99.0, 101.0, 98.0, 100.5)      # pen0 0.1
        rows[2] = (100.5, 102.0, 100.25, 100.5)   # k = 1, close > P, pen 0.2
        rows[3] = (100.5, 101.5, 99.0, 100.0)     # k = 2, close == P -> 9, pen 0.2 -> WP
        h = H(make_ctx(rows), pool=[liq()])
        h.run(1, 3)
        e = h.outs[3].events[0]
        self.assertEqual((e.toSt, e.rule, e.k, e.label), (9, "L8", 2, WP))
        self.assertAlmostEqual(e.pen, 0.2)

    def test_L9_accept_then_L10_failed_breakout(self):
        # L9: closes > P at k = 0, 1, 2 -> 10, accBar = ts + 2; L10: close <= P at j in 1..11 -> 9 FB
        rows = [(101.0, 102.0, 100.5, 101.5)] * 12
        rows[0] = flat(1)[0]
        rows[1] = (99.0, 102.0, 98.0, 101.0)      # ts = 1
        rows[8] = (101.0, 101.5, 99.0, 99.5)      # j = 5: close <= P
        h = H(make_ctx(rows), pool=[liq()])
        h.run(1, 3)
        self.assertEqual(h.events(3), [(7, 10, "L9")])
        w = h.st.lqWatch[0]
        self.assertEqual((w.st, w.accBar, w.k), (10, 3, 2))
        self.assertEqual((h.outs[3].evCode[1], h.outs[3].evAccept[1]), (10, True))
        h.run(4, 8)
        e = h.outs[8].events[0]
        self.assertEqual((e.fromSt, e.toSt, e.rule, e.label, e.j), (10, 9, "L10", FB, 5))
        self.assertEqual(h.outs[8].evReclaim[1], True)
        self.assertEqual(h.st.lqWatch, [])

    def test_L11_accepted_held_and_j11_boundary(self):
        # L11: no close <= P for j = 1..11 -> 12 AH at ts + 13; a close <= P at j = 11 is still FB
        beyond = (101.0, 102.0, 100.5, 101.5)
        rows = [flat(1)[0], (99.0, 102.0, 98.0, 101.0)] + [beyond] * 14
        h = H(make_ctx(rows), pool=[liq()])
        h.run(1, 15)
        self.assertEqual(h.events(14), [(10, 12, "L11")])        # ts = 1, accBar = 3, j = 11 at bar 14 = ts + 13
        e = h.outs[14].events[0]
        self.assertEqual((e.label, e.j, e.k), (AH, 11, 2))
        self.assertEqual((h.outs[14].evCode[1], h.outs[14].evConsume[1]), (12, True))
        for i in range(4, 14):
            self.assertEqual(h.outs[i].events, [])
        self.assertEqual((h.outs[15].events, h.st.lqWatch), ([], []))
        rows[14] = (101.0, 101.5, 99.0, 100.0)                   # close == P at j = 11 -> FB
        h = H(make_ctx(rows), pool=[liq()])
        h.run(1, 14)
        self.assertEqual((h.outs[14].events[0].rule, h.outs[14].events[0].label, h.outs[14].events[0].j),
                         ("L10", FB, 11))

    def test_side_minus_one_mirror(self):
        # SSL at 100: touch low <= P + tick and low >= P; trade-through low < P; back inside close >= P
        rows = flat(5, px=110.0)
        rows[1] = (101.0, 102.0, 100.25, 101.0)   # touch
        rows[2] = (101.0, 102.0, 100.0, 101.0)    # touch (== P)
        rows[3] = (101.0, 102.0, 95.0, 100.0)     # low < P, close == P -> 8, pen0 = 5/10 = 0.5 -> SR
        x = liq(side=-1)
        h = H(make_ctx(rows), pool=[x])
        h.run(1, 3)
        self.assertEqual(h.events(1), [(4, 6, "L4")])
        self.assertEqual(h.events(3), [(6, 8, "L6")])
        e = h.outs[3].events[0]
        self.assertEqual((e.side, e.label, e.pen), (-1, SR, 0.5))
        self.assertEqual((h.outs[3].evCode, h.outs[3].evReject[-1]), ({1: 0, -1: 8}, True))

    def test_side_minus_one_watch_path(self):
        rows = flat(4, px=110.0)
        rows[1] = (101.0, 102.0, 98.0, 99.0)      # close < P -> 7b
        rows[2] = (99.0, 99.5, 97.0, 99.0)        # k = 1
        rows[3] = (99.0, 101.0, 98.5, 100.25)     # k = 2 close >= P -> 9; pen = max(0.2, 0.3, 0.15) = 0.3 -> WP
        h = H(make_ctx(rows), pool=[liq(side=-1)])
        h.run(1, 3)
        e = h.outs[3].events[0]
        self.assertEqual((e.toSt, e.k, e.label, e.side), (9, 2, WP, -1))
        self.assertAlmostEqual(e.pen, 0.3)

    def test_gap_flag_no_sweep_evidence(self):
        # ARCH §6.2 row 7b / DOL L6: GAP if open > P at ts; carried by the watch's later events
        rows = flat(4)
        rows[1] = (101.0, 102.0, 100.5, 101.0)    # opens beyond P -> 7b with gap
        rows[2] = (101.0, 101.5, 99.0, 99.5)      # k = 1 reclaim
        rows[3] = (101.0, 103.0, 98.0, 99.0)      # second level: opens beyond, closes inside -> 8 with gap
        h = H(make_ctx(rows), pool=[liq()])
        h.run(1, 2)
        self.assertTrue(h.outs[1].events[0].gap)
        self.assertTrue(h.outs[2].events[0].gap)
        h.pool.append(liq(price=100.5, formT=T0 + 7))
        h.step(3)
        self.assertEqual((h.outs[3].events[0].toSt, h.outs[3].events[0].gap), (8, True))

    def test_m01_gap_bar_never_changes_a_transition(self):
        # AI-L7: M01's GAP (abs(O - C[1]) > 4 A[1]) is copied out, the event flag is open vs P
        rows = flat(3)
        rows[1] = (99.0, 101.0, 98.0, 99.0)
        res = []
        for g in ((), (1,)):
            h = H(make_ctx(rows, gapbar=g), pool=[liq()])
            out = h.step(1)
            res.append([(e.fromSt, e.toSt, e.rule, e.label, e.gap) for e in out.events])
            self.assertEqual(out.gapBar, bool(g))
        self.assertEqual(res[0], res[1])

    def test_watch_counts_engine_closes(self):
        # AI-L8: k counts engine closes; a skipped bar (dataOK false: the engine does not call M06) is not a close
        rows = flat(6)
        rows[1] = (99.0, 102.0, 98.0, 101.0)
        for i in (2, 3, 4):
            rows[i] = (101.0, 102.0, 100.5, 101.5)
        h = H(make_ctx(rows), pool=[liq()])
        h.step(1)
        h.step(3)                                  # bar 2 skipped
        self.assertEqual(h.st.lqWatch[0].k, 1)
        h.step(4)
        self.assertEqual(h.events(4), [(7, 10, "L9")])

    def test_inserted_this_bar_enters_next_bar(self):
        # edge E-5: an object M04 inserts at E6 of t is not stepped at t
        rows = flat(4)
        rows[2] = (99.0, 101.0, 98.0, 99.0)
        h = H(make_ctx(rows))
        h.step(2)
        x = liq()                                  # M04 inserts at E6 of bar 2
        h.pool.append(x)
        self.assertEqual(h.outs[2].events, [])
        h.step(3)
        self.assertEqual((h.outs[3].events, x.st), ([], 4))


# =====================================================================================================================
# Zones: Z2-Z4, parking
# =====================================================================================================================


class TestZones(Base):
    def test_Z4_partial_crop_then_Z3_delivery_at_exactly_half(self):
        # Z4: high > P and fill < 0.5 -> 11, bottom = high, P = bottom; Z3: fill >= 0.5 (CE) -> 12; key unchanged
        rows = flat(3)
        rows[1] = (99.0, 101.0, 98.0, 99.0)       # fill (101 - 100)/4 = 0.25
        rows[2] = (99.0, 102.0, 98.0, 99.0)       # fill 0.5 -> delivered
        z = bear_fvg()
        k0 = z.key()
        h = H(make_ctx(rows), pool=[z])
        out = h.step(1)
        self.assertEqual(h.events(1), [(4, 11, "Z4")])
        self.assertEqual((z.st, z.bottom, z.price, z.fill, z.key()), (11, 101.0, 101.0, 0.25, k0))
        self.assertEqual((out.evCode[1], out.evZonePartial[1], out.evSweep[1]), (11, True, False))
        self.assertEqual(list(h.st.deadKeys), [])
        out = h.step(2)
        self.assertEqual(h.events(2), [(11, 12, "Z3")])
        self.assertEqual((z.fill, out.evConsume[1], out.evCode[1]), (0.5, True, 12))
        self.assertEqual(list(h.st.deadKeys), [k0])                       # zone delivery pushes (AI-L1)
        self.assertEqual(h.pool, [])
        self.assertNoInv(h)

    def test_repeated_partial_is_11_to_11(self):
        rows = flat(3)
        rows[1] = (99.0, 100.5, 98.0, 99.0)
        rows[2] = (99.0, 101.0, 98.0, 99.0)
        z = bear_fvg()
        h = H(make_ctx(rows), pool=[z])
        h.run(1, 2)
        self.assertEqual(h.events(2), [(11, 11, "Z4")])                  # AI-L23
        self.assertEqual((z.stBar, z.fill), (1, 0.25))

    def test_zone_side_minus_one(self):
        rows = flat(3, px=110.0)
        rows[1] = (101.0, 102.0, 99.0, 101.0)     # fill (100 - 99)/4 = 0.25 -> crop top = 99
        rows[2] = (101.0, 102.0, 97.0, 101.0)     # fill 0.75 -> 12
        z = bull_fvg()
        h = H(make_ctx(rows), pool=[z])
        h.step(1)
        self.assertEqual((z.st, z.top, z.price), (11, 99.0, 99.0))
        h.step(2)
        self.assertEqual(h.events(2), [(11, 12, "Z3")])
        self.assertEqual(h.outs[2].evCode[-1], 12)

    def test_degenerate_range_and_crop_to_empty(self):
        # Z3 fill = 1 if oTop <= oBot; Z4 crop with top <= bottom -> 12 ("Z4c")
        rows = flat(2)
        rows[1] = (99.0, 101.5, 98.0, 99.0)
        z1 = liq(price=100.0, kind=T.KD_FVG_DN, top=100.0, bottom=100.0, oTop=100.0, oBot=100.0)
        z2 = bear_fvg(formT=T0 + 5)
        z2.top = 101.0                            # an earlier crop left top 101 < oTop 104
        h = H(make_ctx(rows), pool=[z1, z2])
        h.step(1)
        got = {e.key: (e.toSt, e.rule) for e in h.outs[1].events}
        self.assertEqual(got[z1.key()], (12, "Z3"))
        self.assertEqual(got[z2.key()], (12, "Z4c"))
        self.assertEqual(z2.fill, 0.375)

    def test_maxaway_before_events_and_na_atr(self):
        # Z2: maxAway = max(maxAway, (P - low)/A'); A' na -> not updated (AI-L15); kept on zones only, never on a
        # point level (ARCH §20.2 R-1, R-56; AI-L9)
        rows = flat(4)
        rows[1] = (96.0, 97.0, 95.0, 96.0)        # 0.5
        rows[2] = (92.0, 93.0, 90.0, 92.0)        # 1.0
        rows[3] = (85.0, 86.0, 80.0, 85.0)        # A' na -> unchanged
        z, p = bear_fvg(st=3), liq(st=3, formT=T0 + 9)
        h = H(make_ctx(rows, atr=[10.0, 10.0, NAN, 10.0]), pool=[z, p])
        h.step(1)
        self.assertEqual((z.maxAway, p.maxAway), (0.5, 0.0))
        h.step(2)
        self.assertEqual(z.maxAway, 1.0)
        h.step(3)                                  # A' = atr14[2] = na
        self.assertEqual(z.maxAway, 1.0)

    def test_parked_zone_takes_Z2_Z4_only(self):
        # DOL §3.4 / Z6 (AI-L10, AI-L11): parked HTF zones keep crop and delivery, no touch states
        rows = flat(4)
        rows[1] = (99.0, 100.0, 98.0, 99.0)       # touch: nothing for a parked zone
        rows[2] = (99.0, 101.0, 98.0, 99.0)       # Z4
        rows[3] = (99.0, 103.0, 98.0, 99.0)       # Z3
        z = bear_fvg(st=13)
        h = H(make_ctx(rows), park=[z])
        h.step(1)
        self.assertEqual((h.outs[1].events, z.st, z.touches), ([], 13, 0))
        h.step(2)
        self.assertEqual(h.events(2), [(13, 11, "Z4")])
        self.assertEqual(h.outs[2].events[0].obj, "park")
        h.step(3)
        self.assertEqual(h.events(3), [(11, 12, "Z3")])
        self.assertEqual(h.es.m04.imPark, [])

    def test_non_zone_in_park_is_refused(self):
        h = H(make_ctx(flat(2)), park=[liq()])
        with self.assertRaises(ValueError):
            h.step(1)

    def test_kd_gap_is_a_point_level(self):
        # AI-L6: the opening-gap fill level takes L6/L7, not Z3/Z4
        rows = flat(2)
        rows[1] = (99.0, 101.0, 98.0, 101.0)
        g = liq(kind=T.KD_GAP, top=100.0, bottom=96.0, oTop=100.0, oBot=96.0)
        h = H(make_ctx(rows), pool=[g])
        h.step(1)
        self.assertEqual(h.events(1), [(4, 7, "L7")])


# =====================================================================================================================
# HOLE segment break, na / warm-up
# =====================================================================================================================


class TestHoleAndNa(Base):
    def test_hole_first_no_sweep_inside_a_hole(self):
        # DOL §3.4 / AI-19, ARCH §4.2 E3: a HOLE bar sends every pool, park, watch and registry object to 13 before
        # any price event; the trade-through on the HOLE bar is not recorded; no dead keys (AI-L1, AI-L2)
        rows = flat(4)
        rows[1] = (99.0, 105.0, 98.0, 101.0)      # level A -> 7b
        rows[2] = (99.0, 120.0, 80.0, 99.0)       # HOLE bar: trades through everything
        a, b, s = liq(), liq(price=110.0, formT=T0 + 3), liq(price=85.0, side=-1)
        z = bear_fvg(bottom=115.0, top=118.0, st=13)
        e = T.Ext(kind=T.KD_BSL, src=T.SRC_PD, side=1, price=112.0, tfSec=86400, formT=T0, confT=T0, keyTk=448,
                  anchorT=T0)
        h = H(make_ctx(rows, hole=(2,)), pool=[a, b, s], park=[z], reg=[e])
        h.step(1)
        dead1 = list(h.st.deadKeys)
        out = h.step(2)
        self.assertTrue(out.hole)
        self.assertEqual(sorted((ev.fromSt, ev.toSt, ev.rule, ev.obj) for ev in out.events),
                         sorted([(4, 13, "HOLE", "pool"), (4, 13, "HOLE", "pool"), (13, 13, "HOLE", "park"),
                                 (7, 13, "HOLE", "watch")]))
        self.assertFalse(any(ev.tradeThrough for ev in out.events))
        self.assertEqual((h.pool, h.es.m04.imPark, h.es.m04.lqReg, h.st.lqWatch), ([], [], [], []))
        self.assertEqual(out.regInvalidated, [e.key()])
        self.assertEqual(list(h.st.deadKeys), dead1)
        self.assertEqual(out.evCode, {1: 13, -1: 13})
        self.assertEqual((b.st, b.stBar, s.st), (13, 2, 13))
        self.assertFalse(out.evSweep[1] or out.evSweep[-1])
        self.assertNoInv(h)

    def test_na_atr_label_none(self):
        # MATH §0.3 / AI-L15: A' na -> pen na, label NONE; transitions unchanged
        rows = flat(4)
        rows[1] = (99.0, 105.0, 98.0, 99.0)
        rows[2] = (99.0, 105.0, 98.0, 101.0)
        rows[3] = (99.0, 100.0, 98.0, 99.0)
        h = H(make_ctx(rows, atr=[NAN, 0.0, 10.0, 10.0]), pool=[liq()])
        h.step(1)                                  # A' = atr14[0] = na
        e = h.outs[1].events[0]
        self.assertEqual((e.toSt, e.label), (8, NONE))
        self.assertTrue(np.isnan(e.pen))
        h.pool.append(liq(price=100.0, formT=T0 + 2))
        h.step(2)                                  # A' = 0 -> invalid too; 7b with A_w na
        self.assertTrue(np.isnan(h.st.lqWatch[0].Aw))
        h.step(3)                                  # reclaim at k = 1: label NONE (A_w na)
        self.assertEqual((h.outs[3].events[0].toSt, h.outs[3].events[0].label), (9, NONE))

    def test_bar0_and_warm_flag_not_read(self):
        # bar 0 has no A' (na); the lifecycle does not read the warm-up flag (it runs from the first engine bar)
        rows = flat(2)
        rows[0] = (99.0, 101.0, 98.0, 99.0)
        res = []
        for warm in (0, 1):
            ctx = make_ctx(rows)
            ctx.series["warm"][:] = bool(warm)
            h = H(ctx, pool=[liq()])
            out = h.step(0)
            res.append([(e.toSt, e.label) for e in out.events])
        self.assertEqual(res, [[(8, NONE)], [(8, NONE)]])


# =====================================================================================================================
# Aggregates, tradedBest, watch cap, dead keys, registry, invariants
# =====================================================================================================================


class TestAggregate(Base):
    def test_lowest_rank_wins_and_flags_follow_it(self):
        # DOL §5.4: one event per side per bar, the object with the lowest rank at t-1
        rows = flat(2)
        rows[1] = (99.0, 106.0, 98.0, 100.5)
        a = liq(price=100.0, rank=2)               # close 100.5 > 100 -> 7b
        b = liq(price=101.0, rank=1, formT=T0 + 1)  # close 100.5 <= 101 -> 8
        h = H(make_ctx(rows), pool=[a, b])
        out = h.step(1)
        self.assertEqual(out.evCode[1], 8)
        self.assertEqual((out.evSweep[1], out.evReject[1]), (True, True))
        self.assertEqual(out.selected[1].key, b.key())
        self.assertEqual(out.evAny[1], (7, 8))
        self.assertEqual(len(out.events), 2)

    def test_ties_by_smaller_key_and_unranked_last(self):
        rows = flat(2)
        rows[1] = (99.0, 106.0, 98.0, 100.5)
        a = liq(price=100.25)                      # keyTk 401, unranked, close 100.5 > P -> 7
        b = liq(price=101.0, formT=T0 + 1)          # keyTk 404, unranked, -> 8
        h = H(make_ctx(rows), pool=[b, a])
        self.assertEqual(h.step(1).evCode[1], 7)   # smaller key (keyTk 401) wins the tie
        a2, b2 = liq(price=100.25), liq(price=101.0, rank=5, formT=T0 + 1)
        h = H(make_ctx(rows), pool=[a2, b2])
        self.assertEqual(h.step(1).evCode[1], 8)   # ranked before unranked

    def test_touch_does_not_take_the_aggregate(self):
        rows = flat(2)
        rows[1] = (99.0, 100.0, 98.0, 99.0)
        a = liq(price=100.0, rank=1)               # touched
        b = liq(price=99.0, formT=T0 + 1)           # unranked, swept: high 100 > 99, close 99 <= 99 -> 8
        h = H(make_ctx(rows), pool=[a, b])
        out = h.step(1)
        self.assertEqual((out.evCode[1], out.selected[1].key), (8, b.key()))

    def test_select_event_helper(self):
        ev = [T.LifeEvent(key=(0, 5, 1), side=1, fromSt=4, toSt=6, rankPrev=1),
              T.LifeEvent(key=(0, 9, 1), side=1, fromSt=4, toSt=8, rankPrev=3),
              T.LifeEvent(key=(0, 7, 1), side=1, fromSt=4, toSt=7, rankPrev=3),
              T.LifeEvent(key=(0, 1, 1), side=-1, fromSt=4, toSt=8)]
        self.assertEqual(L.select_event(ev, 1).key, (0, 7, 1))
        self.assertEqual(L.select_event(ev, -1).key, (0, 1, 1))

    def test_parked_zone_is_unranked_even_with_a_stale_rank(self):
        # DOL §5.4 / ARCH §20.2 R-5: parked zones come last; M17 ranks lqPool only, so an ejected zone may still hold
        # the rank of its last E10 in the pool, which the aggregate must ignore
        rows = flat(2)
        rows[1] = (99.0, 101.0, 98.0, 99.5)
        x = liq(price=100.0, rank=2)               # pool, rank 2: L6 -> 8
        z = bear_fvg(bottom=100.5, top=110.0, st=3, rank=1)   # parked, stale rank 1: Z4 -> 11
        h = H(make_ctx(rows), pool=[x], park=[z])
        out = h.step(1)
        self.assertEqual(sorted((e.obj, e.rankPrev, e.toSt) for e in out.events), [("park", None, 11),
                                                                                   ("pool", 2, 8)])
        self.assertEqual((out.evCode[1], out.selected[1].key), (8, x.key()))
        self.assertEqual(out.evAny[1], (8, 11))

    def test_traded_best_zone(self):
        # AI-L24: tradedBest includes a zone trade-through (alert 9)
        rows = flat(2)
        rows[1] = (99.0, 101.0, 98.0, 99.0)
        z = bear_fvg(rank=1)
        h = H(make_ctx(rows), pool=[z], best_up=z)
        out = h.step(1)
        self.assertEqual((out.tradedBest, out.events[0].wasBest), ({1: True, -1: False}, True))


class TestCollections(Base):
    def test_watch_fifo_cap_32(self):
        # ARCH §6.4: lqWatch <= 32, FIFO; eviction has no event (AI-L12)
        rows = flat(2)
        rows[1] = (99.0, 200.0, 98.0, 199.0)
        pool = [liq(price=100.0 + q, formT=T0 + q) for q in range(33)]
        h = H(make_ctx(rows), pool=pool)
        out = h.step(1)
        self.assertEqual(len(h.st.lqWatch), 32)
        self.assertEqual((out.watchEvicted, h.st.watchEvicted), (1, 1))
        # the descending loop appends pool[32] first, so it is the one evicted
        self.assertNotIn(pool[32].key(), [w.key() for w in h.st.lqWatch])
        self.assertEqual(len(out.events), 33)

    def test_dead_ring_64_no_duplicates(self):
        st = L.init_m06(make_ctx(flat(2)))
        for q in range(70):
            self.assertTrue(L.push_dead(st, (0, q, 0)))
        self.assertFalse(L.push_dead(st, (0, 69, 0)))
        self.assertEqual(len(st.deadKeys), 64)
        self.assertEqual(st.deadKeys[0], (0, 6, 0))
        self.assertTrue(L.is_dead(st, (0, 6, 0)) and not L.is_dead(st, (0, 5, 0)))

    def test_registry_raid_drop(self):
        # DOL §3.4: each registry entry is dropped on its own trade-through (equality is no hit); no dead key (AI-L2)
        rows = flat(3)
        rows[1] = (99.0, 100.0, 98.0, 99.0)
        rows[2] = (99.0, 100.25, 89.75, 99.0)
        up = T.Ext(kind=T.KD_BSL, src=T.SRC_PD, side=1, price=100.0, tfSec=86400, formT=T0, confT=T0, keyTk=400,
                   anchorT=T0)
        dn = T.Ext(kind=T.KD_SSL, src=T.SRC_PD, side=-1, price=90.0, tfSec=86400, formT=T0, confT=T0, keyTk=360,
                   anchorT=T0)
        keep = T.Ext(kind=T.KD_SSL, src=T.SRC_PW, side=-1, price=80.0, tfSec=604800, formT=T0, confT=T0,
                     keyTk=320, anchorT=T0)
        h = H(make_ctx(rows), reg=[up, dn, keep])
        self.assertEqual(h.step(1).regDropped, [])
        out = h.step(2)
        self.assertEqual(out.regDropped, [dn.key(), up.key()])
        self.assertEqual(h.es.m04.lqReg, [keep])
        self.assertEqual(list(h.st.deadKeys), [])


class TestSkippedBarWindow(Base):
    """ARCH §20.2 R-7 / R-56; DOL §5.3 "Counting and bookkeeping": after bars on which the engine did not run, the
    max high / min low since the last engine bar replace high_t / low_t in every E3 price test (L4, L6-L7, Z2-Z4,
    the watch penetration and the raid-drop); open and close are the engine bar's own; k and j count engine closes."""

    def test_touch_on_a_skipped_bar_is_L4_on_the_next_engine_bar(self):
        rows = flat(4)
        rows[2] = (99.0, 99.75, 98.0, 99.0)       # P - tick on skipped bar 2
        x = liq()
        h = H(make_ctx(rows), pool=[x])
        h.step(1)
        h.step(3)
        self.assertEqual(h.events(3), [(4, 6, "L4")])
        self.assertEqual((x.touches, x.lastTouch, x.stBar), (1, 3, 3))

    def test_L7_on_a_skipped_bar_uses_the_engine_bar_open_and_close(self):
        # bar 2 (skipped) trades through with a gap-open; engine bar 3 opens below P and closes above it: L7 at 3,
        # GAP from open_3 (not open_2), pen0 from the window high 104 with A' = atr14[2] = 10
        rows = flat(6)
        rows[2] = (101.0, 104.0, 99.0, 103.0)
        rows[3] = (99.0, 101.0, 98.0, 100.5)
        rows[4] = (100.5, 102.0, 100.25, 101.0)
        rows[5] = (101.0, 106.0, 98.0, 99.0)      # skipped: its high enters the watch penetration at bar 6
        rows.append((99.0, 101.0, 98.0, 99.75))    # bar 6: close <= P at k = 2 -> L8
        x = liq()
        h = H(make_ctx(rows), pool=[x])
        h.step(1)
        out = h.step(3)
        e = out.events[0]
        self.assertEqual((e.bar, e.fromSt, e.toSt, e.rule, e.gap, e.k), (3, 4, 7, "L7", False, 0))
        self.assertAlmostEqual(e.pen, 0.4)
        self.assertEqual(h.st.lqWatch[0].ts, 3)
        h.step(4)                                  # k = 1, close 101 > P
        out = h.step(6)                            # k = 2 (bar 5 skipped: engine closes), window high 106
        e = out.events[0]
        self.assertEqual((e.rule, e.k, e.label), ("L8", 2, SR))
        self.assertAlmostEqual(e.pen, 0.6)

    def test_zone_Z2_Z4_use_the_window(self):
        # bear FVG [100, 104]: skipped bar 2 low 80 -> maxAway 2.0 at engine bar 3; skipped bar 4 high 101.5 ->
        # fill 0.375 < 0.5 -> Z4 crop to 101.5 at engine bar 5
        rows = flat(6)
        rows[2] = (85.0, 86.0, 80.0, 85.0)
        rows[4] = (99.0, 101.5, 98.0, 99.0)
        z = bear_fvg()
        h = H(make_ctx(rows), pool=[z])
        h.step(1)
        h.step(3)
        self.assertEqual(z.maxAway, 2.0)          # (100 - 80)/10, not (100 - 89)/10 from bar 3 alone
        out = h.step(5)
        self.assertEqual(h.events(5), [(4, 11, "Z4")])
        self.assertEqual((z.bottom, z.price, z.fill), (101.5, 101.5, 0.375))
        self.assertTrue(out.tradedBest[1] is False)

    def test_registry_raid_drop_on_a_skipped_bar(self):
        rows = flat(4)
        rows[2] = (99.0, 100.25, 98.0, 99.0)
        up = T.Ext(kind=T.KD_BSL, src=T.SRC_PD, side=1, price=100.0, tfSec=86400, formT=T0, confT=T0, keyTk=400,
                   anchorT=T0)
        h = H(make_ctx(rows), reg=[up])
        h.step(1)
        self.assertEqual(h.step(3).regDropped, [up.key()])

    def test_no_skipped_bar_reads_only_this_bar(self):
        # bar 2 trades through but bar 3 is the next bar of a contiguous run: nothing beyond bar 3 is read
        self.assertEqual(L._window_extremes(make_ctx(flat(3)), 2, 1), (91.0, 89.0))
        self.assertEqual(L._window_extremes(make_ctx(flat(3)), 2, None), (91.0, 89.0))


class TestInvariants(Base):
    def test_inv1_and_inv5_dead_key_reentry(self):
        # invariant 1 (one sweep per pool) and DOL inv 5 (a dead key never re-enters)
        rows = flat(3)
        rows[1] = (99.0, 101.0, 98.0, 99.0)
        rows[2] = (99.0, 101.0, 98.0, 99.0)
        x = liq()
        h = H(make_ctx(rows), pool=[x])
        h.step(1)
        h.pool.append(liq())                       # the same key re-inserted (an M04 bug)
        out = h.step(2)
        self.assertEqual((out.invariantHits["inv1_sweepTwice"], out.invariantHits["inv5_deadReentry"]), (1, 1))

    def test_inv2_dup_key_and_merge_tolerance(self):
        rows = flat(4)
        h = H(make_ctx(rows), pool=[liq(price=100.0), liq(price=100.0)])
        self.assertEqual(h.step(1).invariantHits["inv2_dupKey"], 1)
        h = H(make_ctx(rows), pool=[liq(price=100.0)])
        h.step(1)
        h.pool.append(liq(price=100.75, formT=T0 + 1))   # 0.75 <= 0.10 A' = 1.0: should have merged
        self.assertEqual(h.step(2).invariantHits["inv2_mergeTol"], 1)
        h.pool.append(liq(price=102.0, formT=T0 + 2))    # 1.25 away from 100.75: fine
        self.assertEqual(h.step(3).invariantHits["inv2_mergeTol"], 0)

    def test_inv2_merge_tolerance_ignores_outward_moves(self):
        # AI-L19 (b), ARCH §20.2 R-8 / DEV-44: a pair brought within 0.10 A by an outward merge on the creation bar is
        # reported, not counted (the integration runs: NQ 1h bar 5483, ES 5m, BTC 1h). New candidate: insPrice.
        import sutr_liquidity as LQ

        def liqx(price, ins, formT):
            x = liq(price=price, formT=formT)              # a BSL (price 90 below; A' = 10, tol = 1.0)
            return LQ.LiqX(**{f: getattr(x, f) for f in x.__dataclass_fields__}, insBar=1, insPrice=ins)

        rows = flat(5)
        h = H(make_ctx(rows), pool=[liq(price=100.0)])
        h.step(1)
        x = liqx(98.75, 98.75, T0 + 1)                    # inserted 1.25 away: no merge ...
        h.pool.append(x)
        x.price = 99.5                                     # ... then an outer print moved it up (BSL: outward)
        self.assertTrue(L._moved(h.st, x))
        self.assertEqual(h.step(2).invariantHits["inv2_mergeTol"], 0)
        # the older candidate moved on the creation bar (its price differs from the one M06 saw at the last E3)
        h2 = H(make_ctx(rows), pool=[liq(price=100.0)])
        h2.step(1)
        h2.pool.append(liqx(101.25, 101.25, T0 + 2))
        h2.pool[0].price = 100.5                           # moved toward it on bar 1, after M06's E3 of bar 1
        self.assertTrue(L._moved(h2.st, h2.pool[0]))
        self.assertEqual(h2.step(2).invariantHits["inv2_mergeTol"], 0)
        # neither moved: still a missed merge, counted; a stand-in Liq without insPrice counts as unmoved
        h3 = H(make_ctx(rows), pool=[liq(price=100.0)])
        h3.step(1)
        h3.pool.append(liqx(100.75, 100.75, T0 + 3))
        self.assertEqual(h3.step(2).invariantHits["inv2_mergeTol"], 1)
        h4 = H(make_ctx(rows), pool=[liq(price=100.0)])
        h4.step(1)
        h4.pool.append(liq(price=100.75, formT=T0 + 4))
        self.assertEqual(h4.step(2).invariantHits["inv2_mergeTol"], 1)

    def test_inv6_trade_through_on_a_skipped_bar(self):
        # ARCH §20.2 R-7 / R-56 (AI-L22): a level traded through on a bar where the engine did not run is tested on
        # the next engine bar against the window's max high, stamped on that bar with its own close; DOL inv 6 stays 0
        rows = flat(4)
        rows[2] = (99.0, 101.0, 98.0, 99.0)
        x = liq()
        h = H(make_ctx(rows), pool=[x])
        h.step(1)
        out = h.step(3)                            # bar 2 not an engine bar
        self.assertEqual(out.invariantHits["inv6_untradedSince"], 0)
        self.assertEqual(h.events(3), [(4, 8, "L6")])   # close_3 = 90 <= P: rejected, pen0 = (101 - 100)/10
        self.assertEqual(out.events[0].bar, 3)
        self.assertAlmostEqual(out.events[0].pen, 0.1)
        self.assertEqual(h.pool, [])
        self.assertEqual(list(h.st.deadKeys), [x.key()])

    def test_inv6_fires_beyond_the_500_bar_history_cap(self):
        # R-7 "history reads <= 500": a trade-through 501 bars back is outside the window; inv 6 reports it
        rows = flat(504)
        rows[1] = (99.0, 101.0, 98.0, 99.0)
        h = H(make_ctx(rows), pool=[liq()])
        h.step(0)
        out = h.step(502)                          # window = bars 2..502; bar 1 (501 back) is not read
        self.assertEqual(out.events, [])
        self.assertEqual(out.invariantHits["inv6_untradedSince"], 1)

    def test_no_score_written_and_counters_accumulate(self):
        rows = flat(3)
        rows[1] = (99.0, 101.0, 98.0, 101.0)
        x = liq(rank=3)
        x.pPrior, x.dAtr, x.dTk = 0.4, 1.0, 40
        h = H(make_ctx(rows), pool=[x])
        h.run(1, 2)
        self.assertEqual((x.pPrior, x.rank, x.dAtr, x.dTk), (0.4, 3, 1.0, 40))
        self.assertNoInv(h)
        self.assertEqual(set(h.st.inv), set(L.INV_NAMES))


# =====================================================================================================================
# live_m06 (7a), shares, engine integration
# =====================================================================================================================


class TestLive(Base):
    def test_provisional_sweep_live_only(self):
        # ARCH §6.2 / DOL §6.4: 7a = high > P on the unconfirmed bar for the displayed targets; writes nothing
        rows = flat(3)
        rows[2] = (99.0, 100.5, 98.0, 99.0)
        x, s = liq(rank=1), liq(price=80.0, side=-1, rank=1)
        for on in (False, True):
            ctx = make_ctx(rows, confirmed=False, inputs={"provSweep": on})
            h = H(ctx, pool=[x, s], best_up=x, best_dn=s)
            live = L.live_m06(ctx, h.es, T.BarView(ctx, 2))
            self.assertIsInstance(live, T.M06Live)
            self.assertEqual(live.provSweepLive, {1: on, -1: False})
            self.assertEqual((x.st, h.st.lqWatch, list(h.st.deadKeys)), (4, [], []))
            if on:
                self.assertAlmostEqual(live.pen[1], 0.05)


class TestShares(Base):
    def _ev(self, key, rule, to, k=None, gap=False, kind=T.KD_BSL, obj="pool"):
        return L.LifeEventX(key=key, side=1, fromSt=4, toSt=to, rule=rule, k=k, gap=gap, kind=kind, obj=obj)

    def test_shares_hand_fixture(self):
        # 8 episodes: GAP, rejected, k1, k2, accepted -> FB, accepted -> AH, accepted pending, 7b pending; zone ignored
        ev = [self._ev((0, 1, 0), "L6", 8, gap=True),
              self._ev((0, 2, 0), "L6", 8),
              self._ev((0, 3, 0), "L7", 7), self._ev((0, 3, 0), "L8", 9, k=1, obj="watch"),
              self._ev((0, 4, 0), "L7", 7), self._ev((0, 4, 0), "L8", 9, k=2, obj="watch"),
              self._ev((0, 5, 0), "L7", 7), self._ev((0, 5, 0), "L9", 10, obj="watch"),
              self._ev((0, 5, 0), "L10", 9, obj="watch"),
              self._ev((0, 6, 0), "L7", 7), self._ev((0, 6, 0), "L9", 10, obj="watch"),
              self._ev((0, 6, 0), "L11", 12, obj="watch"),
              self._ev((0, 7, 0), "L7", 7), self._ev((0, 7, 0), "L9", 10, obj="watch"),
              self._ev((0, 8, 0), "L7", 7),
              self._ev((3, 9, 0), "Z3", 12, kind=T.KD_FVG_DN)]
        s = L.lifecycle_shares(ev)
        c = s["counts"]
        self.assertEqual((s["n"], s["nResolved"], s["unresolved"]), (8, 6, 2))
        self.assertEqual((c["gap"], c["rejected"], c["reclaimedK1"], c["reclaimedK2"], c["accepted"],
                          c["failedBreakout"], c["acceptedHeld"], c["pending7b"], c["pending10"]),
                         (1, 1, 1, 1, 3, 1, 1, 1, 1))
        self.assertEqual((c["reclaimedAll"], c["consumed"]), (3, 1))
        self.assertEqual(s["pct"]["accepted"], 37.5)
        self.assertEqual(s["pctResolved"]["accepted"], 100.0 * 2 / 6)
        self.assertAlmostEqual(sum(s["pctResolved"][k] for k in ("gap", "rejected", "reclaimedK1", "reclaimedK2",
                                                                 "accepted")), 100.0)

    def test_shares_from_a_run_and_compare_e6(self):
        rows = flat(5)
        rows[1] = (99.0, 101.0, 98.0, 99.0)       # level 1: L6
        rows[2] = (99.0, 106.0, 98.0, 105.5)      # level 2: L7
        rows[3] = (105.0, 106.0, 104.0, 104.0)    # k = 1: reclaim of level 2 (P = 105)
        h = H(make_ctx(rows, scenario={"m06_event_log": True}), pool=[liq(), liq(price=105.0, formT=T0 + 1)])
        h.run(1, 3)
        s = L.lifecycle_shares(h.st.eventLog)
        self.assertEqual((s["n"], s["counts"]["rejected"], s["counts"]["reclaimedK1"]), (2, 1, 1))
        e6 = {k: v for k, v in L.E6_SHARES["1h"].items()}
        cmp = L.compare_e6({"pct": e6}, "60")
        self.assertTrue(all(v["diffPP"] == 0.0 and v["insideCrossTf"] for v in cmp.values()))
        self.assertEqual((cmp["rejected"]["e6Min"], cmp["rejected"]["e6Max"]), (48.5, 50.9))
        self.assertEqual(L.E6_SHARES["1h"]["reclaimedAll"], 32.5)
        for lab in L.E6_SHARES.values():         # E6 rows sum to 100 with GAP (15m: 100.1, one-decimal rounding)
            self.assertLessEqual(abs(lab["gap"] + lab["rejected"] + lab["reclaimedK1"] + lab["reclaimedK2"]
                                     + lab["accepted"] - 100.0), 0.1 + 1e-9)
            self.assertAlmostEqual(lab["failedBreakout"] + lab["acceptedHeld"], lab["accepted"], places=6)
        with self.assertRaises(KeyError):
            L.compare_e6({"pct": e6}, "240")


def stand_ins(insert_at=0, price=103.0):
    """Stand-in providers for every file except sutr_lifecycle.py (fixtures; see the module docstring)."""
    import types as _t
    mods = {}

    def series_m02(ctx):
        return {k: np.ones(ctx.n) for k in E.REQUIRED_SERIES["M02"]}

    def series_m01(ctx):
        z = np.zeros(ctx.n, dtype=bool)
        return {"dataOK": ~z, "warm": z, "gapBar": z, "holeBar": z}

    def step_m04(ctx, es, bar, bo):
        for x in es.m04.lqPool:                    # stand-in promotion 3 -> 4
            if x.st == 3:
                x.st = 4
        out = T.M04Out()
        if bar.i == insert_at:
            x = T.new_liq(1, T.KD_BSL, T.SRC_SWING, 1, 300, price, price, price - 0.5, bar.time, bar.timeClose,
                          bar.i, bar.i, ctx.sym.mintick)
            es.m04.lqPool.append(x)
            out.inserted.append(x.key())
        return out

    fns = {"series_m02": series_m02, "series_m01": series_m01, "step_m04": step_m04,
           "init_m04": lambda ctx: T.M04State(), "init_m07": lambda ctx: T.M07State(),
           "series_m21": lambda ctx: {"hiH": ctx.high.copy(), "loH": ctx.low.copy()}}
    outs = {fname: typ for _, _, fname, _, typ in E.SCHEDULE if typ is not None}
    for prov in E.PROVIDERS.values():
        if prov.excluded or prov.file == "sutr_lifecycle.py":
            continue
        mod = mods.setdefault(prov.file[:-3], _t.ModuleType(prov.file[:-3]))
        for fn in prov.fns:
            if not fn.engine or hasattr(mod, fn.name):
                continue
            if fn.name in fns:
                f = fns[fn.name]
            elif fn.name.startswith("series_"):
                f = (lambda ctx: {})
            elif fn.name.startswith("init_"):
                f = (lambda ctx: None)
            elif fn.name.startswith(("pre_bar_", "live_", "drawings_", "events_", "v1_", "v23_", "audit_")):
                continue
            elif fn.name == "step_m02":
                f = (lambda ctx, es, bar, bo: T.M02Out(tr=1.0, atr14=1.0, atr100=1.0, atrE=1.0, lvr=0.0, uBl=1.0,
                                                      tickVal=5.0, assetClass=1, tfGroupLe15=True))
            elif fn.name == "step_m01":
                f = (lambda ctx, es, bar, bo: T.M01Out(warm=False, integInH=False, integShareH=0.0))
            else:
                typ = outs[fn.name]
                f = (lambda typ: (lambda ctx, es, bar, bo: typ()))(typ)
            setattr(mod, fn.name, f)
    return mods


class TestEngine(Base):
    def test_engine_loads_the_file_and_records_events(self):
        # the engine's E3 call site resolves sutr_lifecycle.py through the registry: no engine change needed
        rows = [(100.0 + i, 101.0 + i, 99.0 + i, 100.5 + i) for i in range(6)]
        tr = []
        out = E.run(bars_of(rows), {"symbol": "ES", "tf": "5"}, providers=stand_ins(), upto="E6", trace=tr)
        self.assertIn((1, "E3", "M06", "step_m06"), tr)
        self.assertEqual(os.path.abspath(sys.modules["sutr_lifecycle"].__file__),
                         os.path.join(REF, "sutr_lifecycle.py"))
        rec = out["records"]
        # P = 103: bar 2 high 103 = P touch (4 -> 6, not aggregated); bar 3 high 104, close 103.5 -> 7b;
        # bars 4-5 close beyond -> 10 at k = 2 (bar 5)
        self.assertEqual(rec["lifeEvUp"], [0, 0, 0, 7, 0, 10])
        self.assertEqual(rec["lifeEvDn"], [0] * 6)
        self.assertEqual(rec["nWatch"], [0, 0, 0, 1, 1, 1])
        self.assertEqual(rec["nPool"], [1, 1, 1, 0, 0, 0])


if __name__ == "__main__":
    unittest.main()
