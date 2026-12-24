"""Tests of sutr_types (constructors, enums, key functions). stdlib unittest; run with the project venv:

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_types.py -v

Cross-checks use apex/APEX_TESTS/math/apex_math_reference.py (the MATH twin) and the PineTS harness presets in
apex/validation/pine/run_pinets.mjs. No Pine source is read (VALIDATION_PLAN §1.1).
"""
import math
import os
import random
import re
import sys
import unittest

REF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.normpath(os.path.join(REF, "..", "..", ".."))
MATHREF = os.path.join(ROOT, "APEX_TESTS", "math")
for p in (REF, MATHREF):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import sutr_types as T  # noqa: E402
import apex_math_reference as MR  # noqa: E402


class TestNaAndRounding(unittest.TestCase):
    def test_isna(self):
        self.assertTrue(T.isna(None))
        self.assertTrue(T.isna(float("nan")))
        self.assertTrue(T.isna(np.nan))
        self.assertTrue(T.isna(np.float32("nan")))
        self.assertTrue(T.isna(np.float64("nan")))
        self.assertFalse(T.isna(0.0))
        self.assertFalse(T.isna(0))
        self.assertFalse(T.isna(False))
        self.assertFalse(T.isna("x"))

    def test_nz(self):
        self.assertEqual(T.nz(None, 5), 5)
        self.assertEqual(T.nz(float("nan")), 0.0)
        self.assertEqual(T.nz(2.5, 9), 2.5)

    def test_pine_round_ties_up(self):
        for x, want in ((0.5, 1), (-0.5, 0), (2.5, 3), (-2.5, -2), (1.4999, 1), (-1.5001, -2), (5.0, 5)):
            self.assertEqual(T.pine_round(x), want, x)
            self.assertEqual(T.pine_round(x), MR.rnd(x))


class TestEnums(unittest.TestCase):
    def test_lifecycle_numbers_are_arch(self):
        want = {1: "DISCOVERED", 2: "PROVISIONAL", 3: "CONFIRMED", 4: "ACTIVE", 5: "APPROACHING", 6: "TOUCHED",
                7: "SWEPT", 8: "REJECTED", 9: "RECLAIMED", 10: "ACCEPTED", 11: "PARTIAL", 12: "CONSUMED",
                13: "INVALIDATED", 14: "EXPIRED"}
        self.assertEqual({int(s): s.name for s in T.LiqState}, want)
        self.assertEqual(T.ST_CONFIRMED, 3)

    def test_state_sets(self):
        S = T.LiqState
        self.assertEqual(set(T.TERMINAL_STATES), {S.REJECTED, S.RECLAIMED, S.CONSUMED, S.INVALIDATED, S.EXPIRED})
        self.assertEqual(set(T.WATCH_STATES), {S.SWEPT, S.ACCEPTED})
        self.assertEqual(set(T.LIVE_TARGET_STATES), {S.ACTIVE, S.APPROACHING, S.TOUCHED, S.PARTIAL})
        self.assertTrue(T.LIVE_TARGET_STATES <= T.POOL_STATES)
        self.assertFalse(T.POOL_STATES & T.TERMINAL_STATES)
        self.assertFalse(T.POOL_STATES & T.WATCH_STATES)
        self.assertFalse(T.WATCH_STATES & T.TERMINAL_STATES)
        covered = T.POOL_STATES | T.WATCH_STATES | T.TERMINAL_STATES
        self.assertEqual({int(s) for s in T.LiqState} - {int(s) for s in covered}, {1, 2})   # display-only states

    def test_reason_codes(self):
        self.assertEqual([int(r) for r in T.Reason], list(range(20)))
        self.assertEqual(set(T.REASON_CHECK), set(T.Reason))
        self.assertEqual(set(T.REASON_CHECK.values()), {"Q", "C", "V", "D", "P", "M"})
        self.assertEqual(T.Reason.N9_NO_TARGET, 9)
        self.assertEqual(T.Reason.N19_SCENARIO_LIVE, 19)

    def test_alert_classes(self):
        self.assertEqual([int(c) for c in T.AlertClass], list(range(1, 17)))
        self.assertEqual({int(c) for c in T.ALERT_DEFAULT_ON}, {1, 2, 3, 4, 5})
        prio = [int(c) for c in T.ALERT_PRIORITY]
        self.assertEqual(len(prio), len(set(prio)))
        # ARCH §14 lists 14 classes in its bundled order; class 9 is not among them (README AI-R5)
        self.assertEqual(set(range(1, 16)) - set(prio), {9})
        self.assertEqual(prio[:5], [3, 4, 5, 1, 2])
        sutr = [int(c) for c in T.ALERT_PRIORITY_SUTR]
        self.assertEqual(sorted(sutr), list(range(1, 16)))
        self.assertEqual(sutr[sutr.index(8) + 1], 9)
        self.assertEqual([c for c in sutr if c != 9], prio)

    def test_other_state_models_have_distinct_values(self):
        for E in (T.FeatState, T.DQ, T.VState, T.ConeStatus, T.GateState, T.Outcome, T.SignalState, T.ScenState,
                  T.TradeState, T.CostState, T.TradeRole, T.TradeStatus, T.EventTier, T.EventListState,
                  T.PriorCell, T.AssetClass, T.Mode, T.LifeLabel):
            vals = [int(x) for x in E]
            self.assertEqual(len(vals), len(set(vals)), E.__name__)
        self.assertEqual((T.GateState.OFF, T.GateState.ON), (0, 1))
        self.assertEqual((int(T.Side.DN), int(T.Side.NONE), int(T.Side.UP)), (-1, 0, 1))
        self.assertEqual(int(T.Outcome.O7), 7)

    def test_kinds_and_merge_classes(self):
        self.assertEqual((T.KD_FVG_UP, T.KD_FVG_DN), (2, 3))     # DOL §3.1 v2 kinds BUFVG = 2, BEFVG = 3
        self.assertEqual(len({T.KD_BSL, T.KD_SSL, T.KD_FVG_UP, T.KD_FVG_DN, T.KD_OB_UP, T.KD_OB_DN, T.KD_RNG_H,
                              T.KD_RNG_L, T.KD_GAP}), 9)
        self.assertEqual(T.MERGE_CLASS[T.KD_BSL], T.MERGE_CLASS[T.KD_RNG_H])
        self.assertEqual(T.MERGE_CLASS[T.KD_SSL], T.MERGE_CLASS[T.KD_RNG_L])
        self.assertNotEqual(T.MERGE_CLASS[T.KD_BSL], T.MERGE_CLASS[T.KD_SSL])
        self.assertFalse(set(T.MERGE_CLASS) & T.ZONE_KINDS)
        self.assertEqual(len(set(T.SRC_DISPLAY_ORDER)), 15)

    def test_r50_built_s3_codes(self):
        # ARCH §20.2 R-50: KD BSL 0, SSL 1, FVG_UP 2, FVG_DN 3, OB_UP 4, OB_DN 5, (6-7 reserved), RNG_H 8, RNG_L 9, GAP 10
        self.assertEqual((T.KD_BSL, T.KD_SSL, T.KD_FVG_UP, T.KD_FVG_DN, T.KD_OB_UP, T.KD_OB_DN, T.KD_RNG_H,
                          T.KD_RNG_L, T.KD_GAP), (0, 1, 2, 3, 4, 5, 8, 9, 10))
        # SRC: SWING 0, STF 1, HTF 2, ASIA 3, LDN 4, NYAM 5, PD 6, PW 7, PM 8, NYPM 9, CUSTOM 10, OR 11, RANGE 12,
        # IMB 13, SWING_INT 14
        self.assertEqual((T.SRC_SWING, T.SRC_STF, T.SRC_HTF, T.SRC_ASIA, T.SRC_LDN, T.SRC_NYAM, T.SRC_PD, T.SRC_PW,
                          T.SRC_PM, T.SRC_NYPM, T.SRC_CUSTOM, T.SRC_OR, T.SRC_RANGE, T.SRC_IMB, T.SRC_SWING_INT),
                         tuple(range(15)))
        # R-56: lifecycle zones KD 2-5; the merge class "zone" KD 2-5 and 10; never "kind >= 2"
        self.assertEqual(T.LIFE_ZONE_KINDS, {2, 3, 4, 5})
        self.assertEqual(T.ZONE_KINDS, {2, 3, 4, 5, 10})
        self.assertNotIn(T.KD_RNG_H, T.ZONE_KINDS)
        import sutr_lifecycle as LC
        self.assertEqual(LC.LIFE_ZONE_KINDS, T.LIFE_ZONE_KINDS)
        # the key compares kind first: a range edge is a larger key than any swing / FVG / OB at the same price
        self.assertGreater((T.KD_RNG_L, 0, 0), (T.KD_OB_DN, 10**9, 10**15))

    def test_reason_bits(self):
        self.assertEqual(T.RC_SRC_SWING, 1)
        self.assertEqual(T.RC_SRC_OR, 1 << 8)
        self.assertEqual(T.RC_EQ, 1 << 9)
        self.assertEqual(T.RC_TOUCHED, 1 << 14)
        self.assertEqual(T.RC_FRESH, 1 << 15)
        self.assertEqual(T.RC_PRIOR_SWEEP, 1 << 20)
        self.assertEqual(T.RC_ROUTE_PROT, 1 << 24)
        self.assertEqual(T.RC_STATIC_MASK & T.RC_DYNAMIC_MASK, 0)
        self.assertEqual(T.RC_STATIC_MASK | T.RC_DYNAMIC_MASK, (1 << 25) - 1)
        rc = 0
        rc = T.set_bit(rc, T.RC_EQ)
        rc = T.set_bit(rc, T.RC_EQ)          # idempotent (DOL §2: add only when not set)
        rc = T.set_bit(rc, T.RC_ROUTE_PROT)
        self.assertEqual(rc, T.RC_EQ + T.RC_ROUTE_PROT)
        self.assertTrue(T.has_bit(rc, T.RC_EQ))
        self.assertTrue(T.has_bit(rc, T.RC_ROUTE_PROT))
        self.assertFalse(T.has_bit(rc, T.RC_APPROX))


class TestKeysAndLiq(unittest.TestCase):
    def mk(self, **kw):
        base = dict(id=1, kind=T.KD_BSL, src=T.SRC_SWING, side=1, tfSec=300, price=100.0, top=100.05,
                    bottom=99.95, formT=1_700_000_000_000, confT=1_700_000_900_000, anchorBar=10, confBar=13,
                    mintick=0.25)
        base.update(kw)
        return T.new_liq(**base)

    def test_key_tk(self):
        self.assertEqual(T.key_tk(4500.25, 0.25), 18001)
        self.assertEqual(T.key_tk(1.10003, 0.00001), 110003)      # float noise resolved by rounding
        self.assertEqual(T.key_tk(0.3, 0.1), 3)
        self.assertEqual(T.key_tk(-12.5, 0.25), -50)

    def test_new_liq_defaults(self):
        q = self.mk()
        self.assertEqual(q.st, T.LiqState.CONFIRMED)
        self.assertEqual(q.keyTk, 400)
        self.assertEqual((q.oTop, q.oBot), (100.05, 99.95))
        self.assertEqual(q.key(), (T.KD_BSL, 400, 1_700_000_000_000))
        self.assertEqual(q.regionId, -1)
        self.assertTrue(math.isnan(q.dAtr) and math.isnan(q.pPrior))
        self.assertIsNone(q.rank)
        self.assertFalse(q.isZone)
        self.assertTrue(self.mk(kind=T.KD_FVG_DN).isZone)

    def test_identity_is_the_key(self):
        a, b = self.mk(id=1), self.mk(id=2)
        self.assertTrue(a.sameAs(b))            # same (kind, keyTk, formT), different run-local id
        self.assertNotEqual(a, b)               # eq=False: Pine objects are references
        self.assertFalse(a.sameAs(self.mk(formT=1_700_000_300_000)))
        self.assertFalse(a.sameAs(self.mk(kind=T.KD_RNG_H)))
        self.assertFalse(a.sameAs(None))
        # the key is frozen: moving the price later does not change keyTk
        a.price = 101.0
        self.assertEqual(a.key()[1], 400)

    def test_touch_and_trade_through_bsl(self):
        q = self.mk()     # side +1 at 100, tick 0.25
        self.assertTrue(q.touched(99.75, 99.0, 0.25))
        self.assertTrue(q.touched(100.0, 99.0, 0.25))
        self.assertFalse(q.tradedThrough(100.0, 99.0))          # equality is no hit
        self.assertTrue(q.tradedThrough(100.25, 99.0))
        self.assertFalse(q.touched(100.25, 99.0, 0.25))         # a trade-through is not a touch
        self.assertFalse(q.touched(99.5, 99.0, 0.25))

    def test_touch_and_trade_through_ssl(self):
        q = self.mk(kind=T.KD_SSL, side=-1, price=100.0)
        self.assertTrue(q.touched(101.0, 100.25, 0.25))
        self.assertTrue(q.touched(101.0, 100.0, 0.25))
        self.assertFalse(q.tradedThrough(101.0, 100.0))
        self.assertTrue(q.tradedThrough(101.0, 99.75))
        self.assertFalse(q.touched(101.0, 99.75, 0.25))
        self.assertFalse(q.touched(101.0, 100.5, 0.25))

    def test_distance(self):
        q = self.mk()
        self.assertAlmostEqual(q.distance(98.0, 4.0), 0.5)
        self.assertAlmostEqual(q.distance(102.0, 4.0), 0.5)
        self.assertTrue(math.isnan(q.distance(98.0, 0.0)))
        self.assertTrue(math.isnan(q.distance(98.0, float("nan"))))
        self.assertTrue(math.isnan(q.distance(float("nan"), 4.0)))

    def test_watch_and_ext_keys(self):
        w = T.Watch(kind=T.KD_BSL, keyTk=400, formT=5, side=1, price=100.0, ts=20, Aw=2.0, pen=0.1)
        self.assertEqual(w.st, T.LiqState.SWEPT)
        self.assertEqual(w.key(), (T.KD_BSL, 400, 5))
        e = T.Ext(kind=T.KD_SSL, src=T.SRC_PD, side=-1, price=99.0, tfSec=86400, formT=7, confT=8, keyTk=396,
                  anchorT=7)
        self.assertEqual(e.key(), (T.KD_SSL, 396, 7))

    def test_bucket_of_matches_math_reference(self):
        for d in (0.25, 0.5, 0.75, 1.0, 1.25, 1.7499, 1.75, 2.4, 2.5, 3.49, 3.5, 4.99, 5.0, 5.99, 6.0):
            self.assertEqual(T.bucket_of(d), MR.bucket(d) + 1, d)
        for d in (0.0, 0.2499, 6.0001, float("nan"), None):
            self.assertIsNone(T.bucket_of(d))


class TestUdts(unittest.TestCase):
    def test_qbuf_ring_and_mirror(self):
        q = T.QBuf(cap=5, mirrorOn=True)
        for x in (3.0, 1.0, 2.0):
            self.assertIsNone(q.push(x))
        self.assertEqual(q.size(), 3)
        self.assertEqual(q.ordered(), [3.0, 1.0, 2.0])
        self.assertEqual(q.sorted, [1.0, 2.0, 3.0])
        for x in (5.0, 4.0):
            q.push(x)
        self.assertEqual(q.push(0.5), 3.0)       # full: overwrite the oldest
        self.assertEqual(q.ordered(), [1.0, 2.0, 5.0, 4.0, 0.5])
        rng = random.Random(7)
        for _ in range(500):
            q.push(round(rng.gauss(0, 1), 3))
            self.assertEqual(q.sorted, sorted(q.ring))
        self.assertEqual(q.size(), 5)
        with self.assertRaises(ValueError):
            q.push(float("nan"))

    def test_qbuf_without_mirror(self):
        q = T.QBuf(cap=2)
        q.push(1.0)
        q.push(2.0)
        q.push(3.0)
        self.assertEqual(q.ordered(), [2.0, 3.0])
        self.assertEqual(q.sorted, [])

    def test_feat_zero_weight(self):
        f = T.Feat(name="rvol", group="volume", L=2)
        self.assertEqual(f.wDir, 0.0)
        with self.assertRaises(ValueError):
            T.Feat(name="x", group="g", L=1, wDir=0.1)

    def test_trade_r_units(self):
        t = T.Trade(role=T.TradeRole.MARKER, side=1, key=(0, 1, 2), emitT=0, emitBar=0, H=60, T=110.0, I=96.0,
                    c=1.0, S=4.0)
        self.assertEqual(t.status, T.TradeStatus.WAIT_FILL)
        self.assertAlmostEqual(t.crr, 0.25)
        self.assertTrue(math.isnan(t.grossR))
        t.netR = 1.0
        self.assertAlmostEqual(t.grossR, 1.25)   # gross = net + CRR (RT_math pass 2)

    def test_containers_construct(self):
        es = T.EngineState()
        self.assertIsNone(es.m04)
        m4 = T.M04State()
        self.assertEqual((m4.lqPool, m4.lqReg, m4.imPark, m4.idCounter), ([], [], [], 0))
        m6 = T.M06State()
        self.assertEqual(m6.deadKeys.maxlen, 64)
        for k in range(70):
            m6.deadKeys.append((0, k, 0))
        self.assertEqual(len(m6.deadKeys), 64)
        m17 = T.M17State()
        self.assertEqual(m17.dsRing.maxlen, T.DS_RING_BARS)
        m23 = T.M23State()
        self.assertEqual(m23.sm, T.SignalState.NEUTRAL)
        self.assertEqual(m23.marked.maxlen, 200)
        self.assertEqual(set(m23.closed), {int(r) for r in T.TradeRole})
        self.assertEqual(m23.closed[0].maxlen, 300)
        m21 = T.M21State()
        self.assertEqual(len(m21.acc), T.BLOCK_STATS)
        self.assertEqual(m21.gate, {1: 0, 5: 0})
        for cls in (T.M13Out, T.M12Out, T.M14Out, T.M21ResolveOut, T.M21IssueOut, T.M03Out, T.M06Out, T.M06Live,
                    T.M07Out, T.M04Out, T.M05Out, T.M08Out, T.M09Out, T.M10Out, T.M16Out, T.M17Out, T.M17Last,
                    T.M18Out, T.M20Out, T.M22Out, T.M23Out, T.M24Out, T.M26Out, T.Drawings):
            cls()
        T.M01Out(warm=False, integInH=False, integShareH=0.0)
        T.M02Out(tr=1.0, atr14=1.0, atr100=1.0, atrE=1.0, lvr=0.0, uBl=1.0, tickVal=12.5, assetClass=1,
                 tfGroupLe15=True)
        self.assertEqual(set(T.M22Out().plan), {1, -1})
        self.assertEqual(T.M06Out().evCode, {1: 0, -1: 0})

    def test_r47_r42_r11_r14_interfaces(self):
        # R-47: M01Out.stdChart, the M14 POOR / MARGINAL split; R-42: M22Out.gapUnknown; R-11: M13 pdT/pwT/pmT and
        # the pivot row; R-14: M12Out.tdIdx
        m01 = T.M01Out(warm=True, integInH=False, integShareH=0.0)
        self.assertTrue(m01.stdChart)
        m14 = T.M14Out()
        self.assertEqual((m14.evPoor, m14.evPoorEntry2, m14.evMarginal), (False, False, False))
        self.assertFalse(T.M22Out().gapUnknown)
        m13 = T.M13Out()
        self.assertEqual((m13.pdT, m13.pwT, m13.pmT), (None, None, None))
        self.assertIsNone(T.PivotEvent(p=5, side=1, price=1.0, formT=0, confT=1, pivotBar=0, tfSec=60).row)
        self.assertEqual((T.M12Out().tdIdx, T.M12Out().tdTpl), (None, None))

    def test_r53_atr_e(self):
        # ARCH §20.2 R-53: atrE = max(A, ATR200), A while ATR200 is na
        self.assertEqual(T.atr_e(2.0, float("nan")), 2.0)
        self.assertEqual(T.atr_e(2.0, 3.0), 3.0)
        self.assertEqual(T.atr_e(4.0, 3.0), 4.0)
        self.assertTrue(math.isnan(T.atr_e(float("nan"), 3.0)))

    def test_r14_trading_day_index(self):
        import datetime as dt
        from zoneinfo import ZoneInfo

        def ny(y, m, d, h, mi=0):
            return int(dt.datetime(y, m, d, h, mi, tzinfo=ZoneInfo("America/New_York")).timestamp() * 1000)
        fri, sun18, mon9, mon18 = ny(2026, 12, 4, 10), ny(2026, 12, 6, 18), ny(2026, 12, 7, 9), ny(2026, 12, 7, 18)
        thu1730 = ny(2026, 12, 3, 17, 30)
        # CME: the 18:00 ET reopen starts the next trading day; Friday precedes Monday (weekday count)
        self.assertEqual(T.trading_day_index(sun18, "CME"), T.trading_day_index(mon9, "CME"))
        self.assertEqual(T.trading_day_index(mon9, "CME") - T.trading_day_index(fri, "CME"), 1)
        self.assertEqual(T.trading_day_index(mon18, "CME") - T.trading_day_index(mon9, "CME"), 1)
        self.assertEqual(T.trading_day_index(fri, "CME") - T.trading_day_index(thu1730, "CME"), 1)
        # equity: the New York calendar date, weekdays; Monday 18:00 is still Monday
        self.assertEqual(T.trading_day_index(mon18, "EQUITY"), T.trading_day_index(mon9, "EQUITY"))
        self.assertEqual(T.trading_day_index(mon9, "EQUITY") - T.trading_day_index(fri, "EQUITY"), 1)
        # FX rolls at 17:00 New York
        self.assertEqual(T.trading_day_index(ny(2026, 12, 7, 16, 59), "FX") + 1,
                         T.trading_day_index(ny(2026, 12, 7, 17, 0), "FX"))
        # no template (and crypto): the UTC date in days since 1970-01-01
        self.assertEqual(T.trading_day_index(86_400_000 * 20_000 + 5, None), 20_000)
        self.assertEqual(T.trading_day_index(86_400_000 * 20_000 + 5, "CRYPTO"), 20_000)
        self.assertEqual(T.trading_day_index(mon9, None) - T.trading_day_index(fri, None), 3)

    def test_excluded_marker(self):
        x = T.Excluded("M11", "optional off")
        with self.assertRaises(AttributeError):
            _ = x.anything
        self.assertIn("M11", repr(x))


class TestInputsAndHorizon(unittest.TestCase):
    def test_defaults(self):
        i = T.Inputs()
        self.assertEqual((i.mode, i.style, i.display, i.horizon), ("BALANCED", "Day Trading", "Clean", "Auto"))
        self.assertEqual({k for k, v in i.alerts.items() if v}, {1, 2, 3, 4, 5})
        self.assertFalse(i.provSweep or i.auction or i.sisterSwept or i.refSymbol or i.randomBaseline)
        self.assertEqual(i.costScenario, "BASE")
        self.assertEqual(i.thinMult, 1.5)
        self.assertTrue(all(v is None for v in i.sources.values()))

    def test_overrides(self):
        i = T.Inputs().with_overrides({"Horizon": "120", "mode": "FAST"})
        self.assertEqual((i.horizon, i.mode), ("120", "FAST"))
        self.assertEqual(T.Inputs().horizon, "Auto")     # defaults untouched
        with self.assertRaises(KeyError):
            T.Inputs().with_overrides({"No such input": 1})
        self.assertEqual(set(T.INPUT_TITLES) - {f for f in T.Inputs.__dataclass_fields__}, set())

    def test_resolve_horizon(self):
        self.assertEqual(T.resolve_horizon("Auto", "Day Trading", 900), (20, ""))
        self.assertEqual(T.resolve_horizon("Auto", "Day Trading", 1800), (20, ""))
        self.assertEqual(T.resolve_horizon("Auto", "Day Trading", 300), (60, ""))
        self.assertEqual(T.resolve_horizon("Auto", "Swing", 3600), (60, ""))
        self.assertEqual(T.resolve_horizon("80", "Swing", 3600), (80, ""))
        h, note = T.resolve_horizon("5", "Day Trading", 300)
        self.assertEqual(h, 20)
        self.assertIn("Custom", note)
        self.assertEqual(T.resolve_horizon("10", "Custom", 300), (10, ""))
        with self.assertRaises(ValueError):
            T.resolve_horizon("70", "Custom", 300)

    def test_derive_constants_h60_cme_5m(self):
        c = T.derive_constants(60, 300, 0.68)
        self.assertEqual((c.S_p, c.W_g, c.W_cal, c.B_d), (5, 1980, 10_000, 288))
        self.assertEqual(c.W_blk, 288)
        self.assertEqual(c.W_blkTau, math.ceil(288 / 0.68))
        self.assertEqual(c.B_max, math.ceil(10_000 / 288) + 3)
        self.assertEqual(c.anchors, (1, 3, 10, 20, 30, 40, 50, 60))
        self.assertEqual((c.shockWin, c.invalWin, c.N_cov, c.pendingMax), (15, 10, 300, 182))
        self.assertAlmostEqual(c.d_app, 0.33 * 60 ** 0.57)

    def test_derive_constants_vs_math_reference(self):
        for H in (5, 10, 20, 40, 60, 80, 100, 120):
            for tf in (60, 300, 900, 3600, 86400):
                c = T.derive_constants(H, tf)
                bd = T.pine_round(86400 / tf)
                self.assertEqual(c.S_p, MR.S_p(H))
                self.assertEqual(c.W_cal, MR.W_cal(H))
                self.assertEqual(list(c.anchors), MR.anchors(H))
                self.assertAlmostEqual(c.d_app, MR.d_app(H))
                self.assertEqual(c.pendingMax, MR.pending_bound(H))
                # ARCH (RT_pine P-1) floors W_blk at ceil(W_cal / 250) and adds 3 to B_max; since ARCH §20.2 R-40
                # (2026-12-06; README AI-R9) the math reference does the same, so W_blk and B_max are equal
                self.assertEqual(c.W_blk, max(MR.W_blk(H, bd), math.ceil(MR.W_cal(H) / 250)))
                if c.W_blk == MR.W_blk(H, bd):
                    self.assertEqual(c.B_max, MR.B_max(H, bd))
                self.assertLessEqual(c.B_max, 253)

    def test_rt_pine_floor_binds(self):
        c = T.derive_constants(5, 86400, 0.71, w_cal_input=20_000)
        self.assertEqual(c.W_blk, 80)            # max(10, min(max(20, 1), 800)) = 20 < ceil(20000/250) = 80
        self.assertEqual(c.B_max, 250 + 3)

    def test_custom_w_cal(self):
        self.assertEqual(T.derive_constants(60, 300, w_cal_input=5_000).W_cal, 5_000)
        self.assertEqual(T.derive_constants(120, 60).W_cal, 13_000)


class TestSymbolsAndTimeframes(unittest.TestCase):
    def test_tf_seconds(self):
        for tf, want in (("1", 60), ("5", 300), ("15", 900), ("60", 3600), ("240", 14400), ("D", 86400),
                         ("1D", 86400), ("W", 604800), ("M", 2628003), ("1M", 2628003), ("30S", 30)):
            self.assertEqual(T.tf_seconds(tf), want, tf)
        with self.assertRaises(ValueError):
            T.tf_seconds("1h")

    def test_presets_match_harness(self):
        with open(os.path.join(ROOT, "validation", "pine", "run_pinets.mjs"), encoding="utf-8") as f:
            js = f.read()
        rows = re.findall(r"^\s+(\w+): fut\('(\w+)', '(\w+)', '[^']*', ([\d.]+), [\d.]+, [\d.]+, ([\d.]+)(.*)$",
                          js, flags=re.M)
        self.assertEqual(len(rows), 8)
        for key, prefix, root, mintick, pv, extra in rows:
            s = T.SYMBOL_PRESETS[key]
            self.assertEqual((s.prefix, s.root, s.type), (prefix, root, "futures"), key)
            self.assertEqual(s.mintick, float(mintick), key)
            self.assertEqual(s.pointvalue, float(pv), key)
            tz = re.search(r"timezone: '([^']+)'", extra)
            self.assertEqual(s.timezone, tz.group(1) if tz else "America/Chicago", key)
            sess = re.search(r"session: '([^']+)'", extra)
            self.assertEqual(s.session, sess.group(1) if sess else "1700-1600", key)
        for key in ("BTC", "EURUSD"):
            blk = re.search(rf"^\s+{key}: \{{(.*?)\}},$", js, flags=re.M | re.S).group(1)
            s = T.SYMBOL_PRESETS[key]
            for fld in ("prefix", "root", "ticker", "tickerid", "type", "timezone", "session"):
                self.assertEqual(getattr(s, fld), re.search(rf"\b{fld}: '([^']+)'", blk).group(1), (key, fld))
            self.assertEqual(s.mintick, float(re.search(r"mintick: ([\d.]+)", blk).group(1)))
            self.assertEqual(s.pointvalue, float(re.search(r"pointvalue: ([\d.]+)", blk).group(1)))

    def test_cost_presets_match_math_reference(self):
        for root, ticks in T.COST_PRESET_TICKS.items():
            self.assertAlmostEqual(ticks, round(MR.scen_ticks(root, "BASE"), 2), places=9, msg=root)
            self.assertAlmostEqual(T.SYMBOL_PRESETS[root].tickVal, MR.PRESETS[root][1], msg=root)
            self.assertEqual(T.SYMBOL_PRESETS[root].mintick, MR.PRESETS[root][0], msg=root)

    def test_symbol_info_of(self):
        self.assertEqual(T.symbol_info_of(None).root, "NQ")
        s = T.symbol_info_of({"symbol": "es", "symbol_info": {"mintick": 0.5, "unknownField": 1}})
        self.assertEqual((s.root, s.mintick, s.pointvalue), ("ES", 0.5, 50))
        with self.assertRaises(KeyError):
            T.symbol_info_of({"symbol": "XYZ"})

    def test_asset_class_and_template(self):
        P = T.SYMBOL_PRESETS
        self.assertEqual(T.asset_class(P["ES"]), T.AssetClass.EQIDX)
        self.assertEqual(T.asset_class(P["MNQ"]), T.AssetClass.EQIDX)
        self.assertEqual(T.asset_class(P["CL"]), T.AssetClass.ENERGY)
        self.assertEqual(T.asset_class(P["GC"]), T.AssetClass.METALS)
        self.assertEqual(T.asset_class(P["BTC"]), T.AssetClass.CRYPTO)
        self.assertEqual(T.asset_class(P["EURUSD"]), T.AssetClass.OTHER)
        # ARCH §8.2 / §20.2 R-22: the root sets apply only to futures (E12 R10 pass 2: NYSE:CL is OTHER)
        self.assertEqual(T.asset_class(T.replace(P["CL"], type="stock")), T.AssetClass.OTHER)
        self.assertEqual(T.asset_class(T.replace(P["ES"], type="stock")), T.AssetClass.OTHER)
        self.assertEqual(T.asset_class(T.replace(P["GC"], type="cfd")), T.AssetClass.OTHER)
        self.assertEqual(T.default_template(P["ES"], 300), "cme")
        self.assertEqual(T.default_template(P["BTC"], 300), "crypto")
        self.assertEqual(T.default_template(P["EURUSD"], 900), "fx")
        self.assertEqual(T.default_template(P["ES"], 86400), "daily_5day")
        self.assertEqual(T.default_template(P["BTC"], 604800), "weekly_plus")
        self.assertEqual(set(T.RHO_TPL), {"crypto", "cme", "fx", "equity_rth", "daily_5day", "weekly_plus", "none"})
        # ARCH §20.2 R-30 map (A-42: CME only for CME/CBOT/COMEX/NYMEX futures) and R-40 / ref_s12 D12 (no template:
        # rho 1.0); the same keys as ref_s12 rho_tpl (verification 2026-12-10)
        self.assertEqual([T.session_template(P[k]) for k in ("NQ", "YM", "GC", "CL", "BTC", "EURUSD")],
                         ["CME", "CME", "CME", "CME", "CRYPTO", "FX"])
        eurex = T.replace(P["ES"], prefix="EUREX", root="FDAX")
        self.assertIsNone(T.session_template(eurex))
        self.assertEqual((T.default_template(eurex, 3600), T.default_template(eurex, 86400)), ("none", "none"))
        self.assertEqual(T.default_template(T.replace(P["ES"], type="cfd"), 3600), "none")
        self.assertEqual(T.default_template(T.replace(P["ES"], type="stock", prefix="NASDAQ"), 300), "equity_rth")
        self.assertEqual(T.default_template(T.replace(P["ES"], type="index", prefix="TVC"), 900), "equity_rth")
        self.assertEqual(T.RHO_TPL[T.default_template(eurex, 3600)], 1.0)
        self.assertEqual((T.rho_key("CME", 86400), T.rho_key("EQUITY", 604800), T.rho_key(None, 300)),
                         ("daily_5day", "weekly_plus", "none"))
        p5 = os.path.join(ROOT, "APEX_TESTS", "phase5", "ref")
        if p5 not in sys.path:
            sys.path.insert(0, p5)
        import ref_s12_calib as S12
        for tpl in ("CME", "FX", "EQUITY", "CRYPTO", None):
            for tf in (60, 300, 900, 3600, 14400, 86400, 604800):
                self.assertEqual(T.RHO_TPL[T.rho_key(tpl, tf)], S12.rho_tpl(tpl, tf), (tpl, tf))


class TestViews(unittest.TestCase):
    def ctx(self, n=4, last_confirmed=True):
        t = np.arange(n, dtype=np.int64) * 300_000 + 1_700_000_100_000
        conf = np.ones(n, dtype=bool)
        conf[-1] = last_confirmed
        x = np.arange(n, dtype=float) + 100.0
        return T.RunContext(n=n, tf="5", tfSec=300, tfMs=300_000, sym=T.SYMBOL_PRESETS["ES"], inputs=T.Inputs(),
                            mode=0, H=60, hNote="", hc=T.derive_constants(60, 300), time=t, closeTime=t + 300_000,
                            open=x, high=x + 1, low=x - 1, close=x + 0.5, volume=np.full(n, np.nan), confirmed=conf,
                            series={"atr14": x / 10})

    def test_hist_and_tau(self):
        c = self.ctx()
        self.assertAlmostEqual(c.hist("atr14", 2), 10.2)
        self.assertAlmostEqual(c.hist("atr14", 2, 2), 10.0)
        self.assertTrue(math.isnan(c.hist("atr14", 2, 3)))
        self.assertEqual(c.tau(1), (1_700_000_100_000 + 300_000) // 300_000)
        b = T.BarView(c, 3)
        self.assertAlmostEqual(b.s("atr14", 1), 10.2)
        self.assertEqual((b.open, b.high, b.close), (103.0, 104.0, 103.5))
        self.assertTrue(math.isnan(b.volume))

    def test_bar_states(self):
        c = self.ctx(last_confirmed=False)
        self.assertTrue(T.BarView(c, 2).isLastConfirmedHistory)
        self.assertFalse(T.BarView(c, 3).isLastConfirmedHistory)
        self.assertTrue(T.BarView(c, 3).isLast)
        self.assertFalse(T.BarView(c, 3).confirmed)
        c2 = self.ctx(last_confirmed=True)
        self.assertFalse(any(T.BarView(c2, i).isLastConfirmedHistory for i in range(4)))
        self.assertTrue(T.BarView(c2, 0).isFirst)


if __name__ == "__main__":
    unittest.main()
