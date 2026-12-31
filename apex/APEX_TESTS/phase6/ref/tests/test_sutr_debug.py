"""Unit tests of sutr_debug.py (SUT-R M26 Debug & Diagnostics). stdlib unittest; run with `python -I`.

One fixture per counter, hand-computed in the comments, citing ARCH §6.2 / §6.4 / §9.5 / §16.3 / §20.2 R-8, R-16, R-21,
R-44, DOL §5.5 and the VALIDATION_PLAN §4.2 X-* rows. No Phase 5 reference exists for M26. The real-data test runs
the whole SUT-R engine (every provider file) on 2,000 ES 5m bars and asserts that every invariant counter stays 0
(BUILD_PLAN S19); it prints nothing and computes no marker count or rate (VALIDATION_PLAN §3).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_sutr_debug.py -v
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import sutr_debug as D  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_forecast as F  # noqa: E402
import sutr_ranking as K  # noqa: E402
import sutr_signal as SG  # noqa: E402
import sutr_types as T  # noqa: E402
import sutr_visual as V  # noqa: E402

NaN = float("nan")
T0 = 1_700_000_000_000
HOUR = 3_600_000
LS = T.LiqState


# =====================================================================================================================
# Fixture builders
# =====================================================================================================================
def mk_ctx(n=700, edits=None, inputs=None):
    """n 1h NQ bars at O = C = 100, H = 101, L = 99 (H = 60, tick 0.25); `edits` {i: (o, h, l, c)}."""
    rows = []
    for i in range(n):
        o, h, l, c = (edits or {}).get(i, (100.0, 101.0, 99.0, 100.0))
        rows.append({"openTime": T0 + i * HOUR, "closeTime": T0 + (i + 1) * HOUR, "open": o, "high": h, "low": l,
                     "close": c, "volume": 10.0})
    return E.build_context(rows, {"symbol": "NQ", "tf": "60"}, True, inputs, E.Registry())


def mk_es(ctx):
    es = T.EngineState()
    es.m04, es.m06, es.m07, es.m17 = T.M04State(), T.M06State(), T.M07State(), T.M17State()
    es.m23 = SG.M23StateX()
    es.m25 = V.init_m25(ctx)
    es.m26 = D.init_m26(ctx)
    return es


def mk_bo(i, a=2.0, **kw):
    bo = T.BarOutputs(i=i, m02=T.M02Out(tr=a, atr14=a, atr100=a, atrE=a, lvr=0.0, uBl=a, tickVal=5.0, assetClass=1,
                                       tfGroupLe15=False),
                      m04=T.M04Out(), m06=T.M06Out(), m17=T.M17Out(), m23=SG.M23OutX(), m21r=T.M21ResolveOut())
    for k, v in kw.items():
        setattr(bo, k, v)
    return bo


def liq(price, side=1, kind=None, lid=1, st=4):
    kind = kind if kind is not None else (T.KD_BSL if side > 0 else T.KD_SSL)
    x = T.new_liq(lid, kind, T.SRC_PD, side, 3600, price, price, price, T0 + lid, T0 + lid, 5, 5, 0.25)
    x.st = st
    return x


def snap(side, key, dec, Tp=103.5, I=98.0):
    return SG.Snap(side=side, key=key, T=Tp, I=I, C=100.0, A=2.0, decBar=dec, decT=T0, name="PDH", a=1.75, b=1.0,
                   c=0.06, S=2.0, crrP=0.03, crrPfix=NaN, costState=1, rrG=NaN, rrN=NaN, be=NaN,
                   tradeState=int(T.TradeState.OK), rangeQ10=95.0, rangeQ90=105.0, coneStatus=2, listState=0,
                   evInH=False, H=60, mode=0)


def scen(side=1, emit=600, state=T.ScenState.LIVE, end=None, Tp=103.5, I=98.0, key=(T.KD_BSL, 414, T0 + 1)):
    return SG.ScenX(side=side, key=key, T=Tp, I=I, C_emit=100.0, emitT=T0 + emit * HOUR, emitBar=emit, H=60,
                    state=int(state), endBar=end, snap=snap(side, key, emit, Tp, I), upto=emit)


def step(ctx, es, i, **kw):
    return D.step_m26(ctx, es, T.BarView(ctx, i), mk_bo(i, **kw))


def mark(ctx, es, i, side, key, dec=None, ended=None, **kw):
    """A marker bar (FAST decision bar = emission bar unless `dec` says otherwise)."""
    o = SG.M23OutX(markEvt=side)
    o.marker = snap(side, key, i if dec is None else dec)
    if ended is not None:
        o.ended = ended
    return step(ctx, es, i, m23=o, **kw)


KA, KB, KC = (T.KD_BSL, 400, T0 + 1), (T.KD_BSL, 404, T0 + 2), (T.KD_SSL, 380, T0 + 3)


# =====================================================================================================================
# Shape, cumulative counters, log ring (README; sutr_types M26Out "invariant counters after this bar"; ARCH §13.1)
# =====================================================================================================================
class TestShape(unittest.TestCase):
    def test_clean_bar(self):
        ctx = mk_ctx(20)
        es = mk_es(ctx)
        o = step(ctx, es, 10)
        self.assertIsInstance(o, T.M26Out)
        self.assertEqual(set(o.inv), set(D.INV_KEYS))
        self.assertEqual(sum(o.inv.values()), 0)
        self.assertEqual(o.hits, {})
        self.assertEqual(o.reports, {k: 0 for k in D.REPORT_KEYS})

    def test_m06_pass_through_is_cumulative(self):
        ctx = mk_ctx(20)
        es = mk_es(ctx)
        m06 = T.M06Out(invariantHits={"inv1_stateMono": 2})
        o1 = step(ctx, es, 10, m06=m06)
        o2 = step(ctx, es, 11, m06=T.M06Out(invariantHits={"inv1_stateMono": 1}))
        self.assertEqual((o1.hits, o1.inv["m06_inv1_stateMono"]), ({"m06_inv1_stateMono": 2}, 2))
        self.assertEqual((o2.hits, o2.inv["m06_inv1_stateMono"]), ({"m06_inv1_stateMono": 1}, 3))
        self.assertEqual(sum(o1.inv.values()), 2)                          # the engine's invHits on bar 10
        self.assertEqual(o2.inv is not es.m26.inv, True)                   # a snapshot, not the live dict

    def test_rank_violation(self):
        ctx = mk_ctx(20)
        es = mk_es(ctx)
        m17 = T.M17Out()
        m17.rankViol = 1
        self.assertEqual(step(ctx, es, 10, m17=m17).hits, {"m17_rankViol": 1})

    def test_log_ring_is_64_fifo(self):
        ctx = mk_ctx(100)
        es = mk_es(ctx)
        for i in range(70):
            m17 = T.M17Out(tgtChgWhy={1: 2, -1: 0})
            o = step(ctx, es, i, m17=m17)
            self.assertEqual(o.logAdded, 1)
        ring = es.m26.logRing
        self.assertEqual(len(ring), 64)
        self.assertTrue(ring[0].startswith("6 T▲ why 2"))                  # bars 0..5 dropped
        self.assertTrue(ring[-1].startswith("69 T▲ why 2"))

    def test_first_bad_keeps_ten(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        for i in range(15):
            step(ctx, es, i, m17=T.M17Out(tgtChgWhy={1: 7, -1: 0}))
        self.assertEqual(len(es.m26.firstBad), 10)
        self.assertEqual(es.m26.inv["xWhy"], 15)


# =====================================================================================================================
# X-EVT (DOL §5.5 1; ARCH §6.2 3) and X-WHY (R-21)
# =====================================================================================================================
class TestEvents(unittest.TestCase):
    def setUp(self):
        self.ctx = mk_ctx(20)
        self.es = mk_es(self.ctx)

    def ev(self, key, fr, to):
        return T.LifeEvent(key=key, side=1, fromSt=int(fr), toSt=int(to))

    def test_sweep_twice(self):
        m06 = T.M06Out(events=[self.ev(KA, LS.ACTIVE, LS.SWEPT)])
        m06.evSweep[1], m06.evCode[1] = True, int(LS.SWEPT)
        self.assertEqual(step(self.ctx, self.es, 5, m06=m06).hits, {})
        m06b = T.M06Out(events=[self.ev(KA, LS.TOUCHED, LS.REJECTED), self.ev(KA, LS.SWEPT, LS.REJECTED)])
        m06b.evSweep[1] = m06b.evReject[1] = True
        m06b.evCode[1] = int(LS.REJECTED)
        o = step(self.ctx, self.es, 6, m06=m06b)                           # 6 -> 8 is a first sweep (L6); 7 -> 8 is not
        self.assertEqual(o.hits, {"xEvt_sweepTwice": 1})

    def test_lifecycle_rule_names_win(self):
        import sutr_lifecycle as L
        e = L.LifeEventX(key=KB, side=1, fromSt=int(LS.ACTIVE), toSt=int(LS.SWEPT), rule="L7")
        m06 = T.M06Out(events=[e, e])
        m06.evSweep[1], m06.evCode[1] = True, int(LS.SWEPT)
        self.assertEqual(step(self.ctx, self.es, 5, m06=m06).hits, {"xEvt_sweepTwice": 1})
        e2 = L.LifeEventX(key=KC, side=-1, fromSt=int(LS.ACTIVE), toSt=int(LS.INVALIDATED), rule="HOLE")
        m06 = T.M06Out(events=[e2])
        m06.evCode[-1] = int(LS.INVALIDATED)                               # no flag: INVALIDATED is flag-free
        self.assertEqual(step(self.ctx, self.es, 6, m06=m06).hits, {})

    def test_aggregate_flags(self):
        cases = [
            (dict(evSweep=True), 0, 1),                                    # a flag without a code
            (dict(evReject=True, evAccept=True), int(LS.REJECTED), 1),     # two aggregates on one side
            (dict(), int(LS.ACCEPTED), 1),                                 # a code without a flag
            (dict(evSweep=True, evReject=True), int(LS.REJECTED), 0),      # L6 sets both: one aggregate
            (dict(evZonePartial=True), int(LS.PARTIAL), 0),
            (dict(), int(LS.INVALIDATED), 0),
        ]
        for i, (flags, code, want) in enumerate(cases):
            m06 = T.M06Out()
            for f, v in flags.items():
                getattr(m06, f)[1] = v
            m06.evCode[1] = code
            o = step(self.ctx, self.es, i, m06=m06)
            self.assertEqual(o.hits.get("xEvt_aggFlags", 0), want, (flags, code))

    def test_why_unexplained(self):
        o = step(self.ctx, self.es, 5, m17=T.M17Out(tgtChgWhy={1: 3, -1: 7}))
        self.assertEqual(o.hits, {"xWhy": 1})
        self.assertEqual(o.logAdded, 3)                                    # two T changes + the INV line


# =====================================================================================================================
# X-MERGE (R-8 as amended by DEV-44), X-ARRIVE, X-CAPS (ARCH §6.4, §16.3)
# =====================================================================================================================
class TestPoolChecks(unittest.TestCase):
    def setUp(self):
        self.ctx = mk_ctx(20)                                              # bars: high 101, low 99; A = 2: tol 0.2
        self.es = mk_es(self.ctx)

    def run_with(self, pool, new=(), i=5, watch=(), a=2.0):
        self.es.m04.lqPool = list(pool)
        self.es.m06.lqWatch = list(watch)
        return step(self.ctx, self.es, i, a=a, m04=T.M04Out(inserted=[x.key() for x in new]))

    def test_creation_merge_tolerance(self):
        old = liq(102.0, lid=1)                                           # M04Out.inserted names keys
        n1 = liq(102.15, lid=2)
        self.assertEqual(self.run_with([old, n1], [n1]).hits, {"xMerge_creation": 1})   # 0.15 <= 0.2
        n2 = liq(102.25, lid=3)
        self.assertEqual(self.run_with([old, n2], [n2]).hits, {})                       # 0.25 > 0.2
        n3 = liq(102.25, lid=4)                                           # boundary at A = 2.5: tol = 0.25 exactly
        self.assertEqual(self.run_with([old, n3], [n3], a=2.5).hits, {"xMerge_creation": 1})   # 0.25 <= 0.25
        n4 = liq(98.15, side=-1, lid=5)
        o = self.run_with([liq(98.0, side=-1, lid=6), n4, liq(98.1, lid=7, kind=T.KD_RNG_H)], [n4])
        self.assertEqual(o.hits, {"xMerge_creation": 1})                   # SSL with SSL; RNG_H is the other class

    def test_later_pairs_are_reported_not_counted(self):
        o = self.run_with([liq(102.0, lid=1), liq(102.1, lid=2)])
        self.assertEqual(o.hits, {})
        self.assertEqual(o.reports["mergePairsLater"], 1)
        o = self.run_with([liq(102.0, lid=1), liq(102.1, lid=2)], i=6)
        self.assertEqual(o.reports["mergePairsLater"], 2)                  # cumulative

    # verifier fix AI-D10 (DEV-44 "an outward merge moved a price"); found on CL 1h bar 2406 and NQ 1h bar 5482
    def run_merge(self, pool, i, new=(), merged=()):
        self.es.m04.lqPool = list(pool)
        return step(self.ctx, self.es, i, m04=T.M04Out(inserted=[x.key() for x in new],
                                                       merged=[x.key() for x in merged]))

    def test_new_candidate_moved_by_an_outward_merge_is_reported(self):
        q = liq(98.0, side=-1, lid=1)
        self.run_merge([q], 4)                                            # Q lives since bar 4 at 98.00
        p = liq(98.5, side=-1, lid=2)                                     # created at 98.50: 0.50 > tol 0.2
        p.price = 98.15                                                   # then an SSL print at 98.15 merged in
        o = self.run_merge([q, p], 5, new=[p], merged=[p])                # (outward = down), key frozen
        self.assertEqual((o.hits, o.reports["mergePairsLater"]), ({}, 1))
        r = liq(98.1, side=-1, lid=3)                                     # control: unmoved new P2 0.10 from Q
        o = self.run_merge([q, p, r], 6, new=[r])
        self.assertEqual(o.hits, {"xMerge_creation": 1})

    def test_old_candidate_moved_on_the_creation_bar_is_reported(self):
        q = liq(98.5, side=-1, lid=1)
        self.run_merge([q], 4)                                            # prevPx: Q at 98.50
        q.price = 98.15                                                   # bar 5: Q shifted outward by a merge
        r = liq(98.0, side=-1, lid=2)                                     # and R created (0.50 from Q's 98.50)
        o = self.run_merge([q, r], 5, new=[r], merged=[q])
        self.assertEqual((o.hits, o.reports["mergePairsLater"]), ({}, 1))
        s = liq(98.3, side=-1, lid=3)                                     # bar 6: Q unmoved since bar 5 (98.15)
        o = self.run_merge([q, r, s], 6, new=[s])                         # S 0.15 from Q: a creation violation
        self.assertEqual(o.hits, {"xMerge_creation": 1})

    def test_only_live_points_are_merge_partners(self):
        q = liq(102.0, lid=1, st=int(T.LiqState.SWEPT))                   # not a POOL_STATES member
        n = liq(102.1, lid=2)
        o = self.run_merge([q, n], 5, new=[n])
        self.assertEqual((o.hits, o.reports["mergePairsLater"]), ({}, 0))

    def test_na_atr_skips_the_tolerance(self):
        self.es.m04.lqPool = [liq(102.0, lid=1), liq(102.1, lid=2)]
        o = step(self.ctx, self.es, 5, a=NaN, m04=T.M04Out(inserted=[self.es.m04.lqPool[1].key()]))
        self.assertEqual((o.hits, o.reports["mergePairsLater"]), ({}, 0))

    def test_duplicate_keys(self):
        x = liq(102.0, lid=1)
        self.assertEqual(self.run_with([x, x]).hits, {"xMerge_dupKey": 1})
        self.es.m04.imPark = [x]
        self.assertEqual(self.run_with([x]).hits, {"xMerge_dupKey": 1})    # pool and park share a key
        self.es.m04.imPark = []

    def test_arrival_is_strict(self):
        a = liq(100.75, lid=1)                                             # high 101 > 100.75: already traded
        self.assertEqual(self.run_with([a], [a]).hits, {"xArrive": 1})
        b = liq(101.0, lid=2)                                              # high 101 = P: not a trade-through
        self.assertEqual(self.run_with([b], [b]).hits, {})
        c = liq(99.25, side=-1, lid=3)                                     # low 99 < 99.25
        self.assertEqual(self.run_with([c], [c]).hits, {"xArrive": 1})
        self.assertEqual(self.run_with([a]).hits, {})                      # not inserted this bar: not checked

    def test_collection_caps(self):
        pool = [liq(110.0 + j, lid=j + 1, kind=T.KD_FVG_DN) for j in range(41)]
        self.assertEqual(self.run_with(pool).hits, {"xCaps_lqPool": 1})
        self.assertEqual(self.run_with(pool[:40]).hits, {})
        self.es.m04.imPark = [liq(200.0 + j, lid=100 + j, kind=T.KD_FVG_DN) for j in range(31)]
        self.assertEqual(self.run_with([]).hits, {"xCaps_imPark": 1})
        self.es.m04.imPark = []
        self.es.m07.imIfvg = list(range(11))
        self.assertEqual(self.run_with([]).hits, {"xCaps_imIfvg": 1})
        self.es.m07.imIfvg = []

    def test_array_cap(self):
        self.es.m17.dsSorted = [0.0] * 99_999
        self.assertEqual(step(self.ctx, self.es, 5).hits, {})
        self.es.m17.dsSorted.append(0.0)                                   # 100,000 elements: Pine's array limit
        self.assertEqual(step(self.ctx, self.es, 6).hits, {"xCaps_array": 1})

    def test_object_caps(self):
        lab = {"x": 0, "y": 0.0, "yloc": "price", "text": "", "role": "status"}
        self.es.m25.disp["labels"] = [dict(lab) for _ in range(156)]       # §16.3 worst case 156 labels
        self.assertEqual(step(self.ctx, self.es, 5).hits, {})
        self.es.m25.disp["labels"].append(dict(lab))
        self.assertEqual(step(self.ctx, self.es, 6).hits, {"xCaps_objects": 1})


# =====================================================================================================================
# Markers: X-RARE (§6.4 marked set; AI-D2), X-WARM (513), X-REGIME (ARCH §12.3 N5/N6), X-CONF (§12.4)
# =====================================================================================================================
class TestMarkers(unittest.TestCase):
    def setUp(self):
        self.ctx = mk_ctx(900, inputs={"mode": "FAST"})
        self.es = mk_es(self.ctx)

    def test_dup_key_per_side(self):
        self.assertEqual(mark(self.ctx, self.es, 600, 1, KA).hits, {})
        self.assertEqual(mark(self.ctx, self.es, 610, -1, KA).hits, {})   # the other side: another (side, key)
        self.assertEqual(mark(self.ctx, self.es, 620, 1, KA).hits, {"xRare_dupKey": 1})

    def test_dup_key_forgotten_after_200_markers(self):
        mark(self.ctx, self.es, 520, 1, KA)
        self.es.m26.marked.extend((1, (T.KD_BSL, 1000 + j, T0)) for j in range(200))
        self.assertEqual(mark(self.ctx, self.es, 700, 1, KA).hits, {})    # AI-D2

    def test_cooldown(self):
        mark(self.ctx, self.es, 600, 1, KA)
        self.assertEqual(mark(self.ctx, self.es, 605, 1, KB).hits, {"xRare_cooldown": 1})   # 5 < 6
        self.assertEqual(mark(self.ctx, self.es, 611, 1, (T.KD_BSL, 408, T0)).hits, {})     # 6 bars: allowed
        self.assertEqual(mark(self.ctx, self.es, 612, -1, KC).hits, {})   # the other side has its own clock

    def test_live_scenario_on_the_side(self):
        sc = scen(1, emit=600)
        self.es.m23.scen = sc
        mark(self.ctx, self.es, 600, 1, KA)                                # prevLive = sc after this bar
        self.assertEqual(mark(self.ctx, self.es, 620, 1, KB).hits, {"xRare_live": 1})
        self.es.m23.scen = sc
        step(self.ctx, self.es, 630)
        sc.state, sc.endBar = int(T.ScenState.TARGET), 640
        self.assertEqual(mark(self.ctx, self.es, 640, 1, KC, ended=sc).hits, {})   # it ended before the emission
        self.es.m23.scen = scen(1, emit=650)
        step(self.ctx, self.es, 650)
        self.assertEqual(mark(self.ctx, self.es, 660, -1, (T.KD_SSL, 1, T0)).hits, {})   # other side: allowed

    def test_warmup(self):
        self.assertEqual(mark(self.ctx, self.es, 512, 1, KA).hits, {"xWarm_marker": 1})
        self.assertEqual(mark(self.ctx, self.es, 520, -1, KC).hits, {})   # 513 is the first permitted bar
        self.assertEqual(step(self.ctx, self.es, 100, m21i=T.M21IssueOut(nIssued=1)).hits, {"xWarm_probe": 1})
        self.assertEqual(step(self.ctx, self.es, 513, m21i=T.M21IssueOut(nIssued=1)).hits, {})
        o = SG.M23OutX(opened=[object()])
        self.assertEqual(step(self.ctx, self.es, 101, m23=o).hits, {"xWarm_ledger": 1})

    def test_regime(self):
        # shockWin = ceil(60 / 4) = 15
        cases = [(T.VState.EXPANDED, None, 1), (T.VState.WARMUP, None, 1), (T.VState.NORMAL, 14, 1),
                 (T.VState.NORMAL, 15, 0), (T.VState.COMPRESSED, None, 0)]
        for j, (vs, age, want) in enumerate(cases):
            o = mark(self.ctx, self.es, 600 + 10 * j, 1, (T.KD_BSL, 500 + j, T0),
                     m09=T.M09Out(vState=int(vs), shockAge=age))
            self.assertEqual(o.hits.get("xRegime", 0), want, (vs, age))
        self.assertEqual(self.ctx.hc.shockWin, 15)

    def test_conf_fast(self):
        self.assertEqual(mark(self.ctx, self.es, 600, 1, KA, dec=599).hits, {"xConf": 1})
        o = step(self.ctx, self.es, 700, m23=SG.M23OutX(markEvt=-1))       # no snapshot: reported
        self.assertEqual((o.hits, o.reports["xConfUnchecked"]), ({}, 1))


class TestConfBalanced(unittest.TestCase):
    """BALANCED (§12.4 E16 A.6): emission = decision bar + 1 with close beyond C_t and inside (I, T)."""
    def setUp(self):
        self.ctx = mk_ctx(900, edits={601: (100.0, 101.0, 99.0, 100.5), 611: (100.0, 101.0, 99.0, 99.5),
                                      621: (100.0, 103.5, 99.0, 100.5)})
        self.es = mk_es(self.ctx)

    def test_balanced(self):
        self.assertEqual(self.ctx.mode, int(T.Mode.BALANCED))
        self.assertEqual(mark(self.ctx, self.es, 601, 1, KA, dec=600).hits, {})              # 100.5 > 100
        self.assertEqual(mark(self.ctx, self.es, 611, 1, KB, dec=610).hits, {"xConf": 1})    # close fell
        self.assertEqual(mark(self.ctx, self.es, 621, 1, KC, dec=620).hits, {"xConf": 1})    # high 103.5 = T: out
        self.assertEqual(mark(self.ctx, self.es, 640, -1, (T.KD_SSL, 1, T0), dec=640).hits, {"xConf": 1})


# =====================================================================================================================
# X-SCEN (§9.5, R-44): resolution and the tag at the resolution bar
# =====================================================================================================================
class TestScenario(unittest.TestCase):
    def ctx_with(self, edits):
        return mk_ctx(700, edits=edits, inputs={"mode": "FAST"})

    def end(self, ctx, state, end, i=None, tag=False, mk=0):
        i = end if i is None else i
        es = mk_es(ctx)
        sc = scen(1, emit=600, state=state, end=end)
        if tag:
            es.m25.tags.append({"emitBar": 600, "endBar": end, "x": end, "text": "✓", "role": "tag"})
        o = SG.M23OutX(markEvt=mk)
        o.scenEnd, o.ended = (1, int(state)), sc
        if mk:
            o.marker = snap(mk, KC, i)
        return D.step_m26(ctx, es, T.BarView(ctx, i), mk_bo(i, m23=o))

    def test_target_needs_one_tick(self):
        ctx = self.ctx_with({604: (100.0, 103.6, 99.0, 100.0), 605: (100.0, 103.75, 99.0, 100.0)})
        self.assertEqual(self.end(ctx, T.ScenState.TARGET, 605).hits, {})          # 103.75 = T + tick
        self.assertEqual(self.end(ctx, T.ScenState.TARGET, 604).hits, {"xScen_end": 1})   # 103.6 < T + tick
        self.assertEqual(self.end(ctx, T.ScenState.TARGET, 605, i=607).hits, {})   # seen two bars later

    def test_stop_first_when_both(self):
        ctx = self.ctx_with({605: (100.0, 104.0, 98.0, 100.0)})
        self.assertEqual(self.end(ctx, T.ScenState.INVALIDATED, 605).hits, {})
        self.assertEqual(self.end(ctx, T.ScenState.TARGET, 605).hits, {"xScen_end": 1})

    def test_expiry_at_emission_plus_H(self):
        ctx = self.ctx_with({})
        self.assertEqual(self.end(ctx, T.ScenState.EXPIRED, 660).hits, {})
        self.assertEqual(self.end(ctx, T.ScenState.EXPIRED, 659).hits, {"xScen_end": 1})

    def test_replaced(self):
        ctx = self.ctx_with({})
        self.assertEqual(self.end(ctx, T.ScenState.REPLACED, 630, mk=-1).hits, {})
        self.assertEqual(self.end(ctx, T.ScenState.REPLACED, 630, mk=0).hits, {"xScen_end": 1})   # no new marker
        ctx = self.ctx_with({620: (100.0, 101.0, 97.0, 100.0)})
        self.assertEqual(self.end(ctx, T.ScenState.REPLACED, 630, mk=-1).hits, {"xScen_end": 1})  # already stopped

    def test_no_tag_or_marker_object(self):                                    # R-106: DOL only
        ctx = self.ctx_with({})
        self.assertEqual(self.end(ctx, T.ScenState.EXPIRED, 660, tag=True).hits, {"xScen_tag": 1})

    def test_with_the_visual_engine(self):
        """E16 then E17 on the same bar: M25 draws no marker or tag for M23's output (R-106)."""
        ctx = self.ctx_with({605: (100.0, 103.75, 99.0, 100.0)})
        es = mk_es(ctx)
        o = SG.M23OutX(markEvt=1)
        o.marker = snap(1, KA, 600)
        bo = mk_bo(600, m23=o)
        V.events_m25(ctx, es, T.BarView(ctx, 600), bo)
        self.assertEqual(D.step_m26(ctx, es, T.BarView(ctx, 600), bo).hits, {})
        sc = scen(1, emit=600, state=T.ScenState.TARGET, end=605, key=KA)
        o = SG.M23OutX()
        o.scenEnd, o.ended = (1, int(sc.state)), sc
        bo = mk_bo(605, m23=o)
        V.events_m25(ctx, es, T.BarView(ctx, 605), bo)
        self.assertEqual(D.step_m26(ctx, es, T.BarView(ctx, 605), bo).hits, {})


# =====================================================================================================================
# X-PATH (MATH F-40), X-BAND (AI-V10), X-K4 (VP-H2), X-GAP (AI-D3), X-ALERT
# =====================================================================================================================
class TestOutputs(unittest.TestCase):
    def setUp(self):
        self.ctx = mk_ctx(20)
        self.es = mk_es(self.ctx)

    def test_cone_order(self):
        o = step(self.ctx, self.es, 5, m20=T.M20Out(q10H=1.0, q50H=0.0, q90H=2.0))
        self.assertEqual(o.hits, {"xPath_order": 1})
        o = step(self.ctx, self.es, 6, m20=T.M20Out(rangeQ10=105.0, rangeQ90=95.0))
        self.assertEqual(o.hits, {"xPath_order": 1})
        self.assertEqual(o.reports["xPathUnchecked"], 2)                    # base M20Out: no ring sizes

    def test_cone_status(self):
        S = T.ConeStatus
        cases = [((1500, 0, 0), 0, 0, S.NORMAL), ((1499, 0, 0), 0, 0, S.PROVISIONAL), ((600, 0, 0), 0, 0, S.PROVISIONAL),
                 ((599, 1, 0), 0, 0, S.U0), ((300, 200, 99), 0, 0, S.NONE), ((1500, 0, 0), 0, 1, S.PROVISIONAL),
                 ((1500, 0, 0), None, 0, S.NONE)]                           # 25 H = 1500, 10 H = 600 at H = 60
        for j, (nH, g, cap, want) in enumerate(cases):
            for st in S:
                m20 = F.M20OutX(coneStatus=int(st), nH=nH, terc=g, coneCap=cap)
                o = step(self.ctx, self.es, j, m20=m20)
                self.assertEqual(o.hits.get("xPath_status", 0), int(st != want), (nH, g, cap, st))

    def band(self, d, retained, state="target"):
        self.es.m25.disp["lines"] = [{"role": "target", "state": state, "side": 1, "x1": 0, "x2": 1, "y1": 1.0,
                                      "y2": 1.0}]
        m17 = T.M17Out(dAtrUp=d)
        m17.retained = {1: retained, -1: False}
        return step(self.ctx, self.es, 5, m17=m17)

    def test_band(self):
        self.assertEqual(self.band(0.25, False).hits, {})
        self.assertEqual(self.band(6.0, False).hits, {})
        self.assertEqual(self.band(0.2, False).hits, {"xBand": 1})
        o = self.band(0.2, True)
        self.assertEqual((o.hits, o.reports["xBandRetained"]), ({}, 1))      # R-16 incumbent: reported
        self.assertEqual(self.band(6.5, True).hits, {})
        self.assertEqual(self.band(6.7, True).hits, {"xBand": 1})             # beyond R-16's 6.6
        self.assertEqual(self.band(0.2, False, state="live").hits, {})       # the frozen plan is not T_sigma
        self.assertEqual(self.band(NaN, False).hits, {"xBand": 1})

    def test_band_reads_the_held_target(self):
        """R-142: the shown object's own d; a held target may be outside the band up to 6.6, a new one may not."""
        x = liq(103.5)
        for d, changed, want in ((3.0, True, {}), (0.1, False, {}), (6.5, False, {}), (6.7, False, {"xBand": 1}),
                                 (0.1, True, {"xBand": 1})):
            x.dAtr = d
            for kind, role in (("lines", "target"), ("boxes", "targetZone")):
                self.es.m25.disp = {"lines": [], "labels": [], "boxes": []}
                self.es.m25.disp[kind] = [{"role": role, "state": "target", "side": 1}]
                m17 = K.M17OutX(dAtrUp=99.0, hold=K.HoldOut(target=x, side=1, changed=changed))
                self.assertEqual(step(self.ctx, self.es, 5, m17=m17).hits, want, (d, changed, role))

    def test_k4(self):
        self.es.m25.disp["labels"] = [{"text": "PDH ▲ 1.8 ATR · PoT 60b 64% ±6 [K4·L4]", "role": "targetLabel"}]
        self.assertEqual(step(self.ctx, self.es, 5).hits, {"xK4_reach": 1})
        self.assertEqual(step(self.ctx, self.es, 6, m21r=T.M21ResolveOut(k4On=True)).hits, {})
        self.es.m25.disp["labels"] = [{"text": "DOL ▲ PDH\n1.8 ATR away [L2]\nEst(60) 64% ±6 [K4·L4]", "role": "dolLabel"}]
        self.assertEqual(step(self.ctx, self.es, 9).hits, {"xK4_reach": 1})
        self.assertEqual(step(self.ctx, self.es, 10, m21r=T.M21ResolveOut(k4On=True)).hits, {})
        self.es.m25.disp["labels"] = [{"text": "reach 64%", "role": "status"}, {"text": "pct 74", "role": "status"},
                                      {"text": "stop 1 · 80% range 2–3", "role": "status"}]
        self.assertEqual(step(self.ctx, self.es, 7).hits, {"xK4_pct": 1})
        m24 = T.M24Out(alerts=[T.AlertEvent(type="alert", id="a", message="64% chance", freq="once_per_bar_close")])
        self.assertEqual(step(self.ctx, self.es, 8, m24=m24).hits, {"xK4_pct": 2})

    def test_alert_bundles(self):
        a = T.AlertEvent(type="alert", id="a", message="x", freq="once_per_bar_close")
        c = T.AlertEvent(type="alertcondition", id="c", message="y", freq=None, title="t")
        self.assertEqual(step(self.ctx, self.es, 5, m24=T.M24Out(alerts=[a, c, c])).hits, {})
        self.assertEqual(step(self.ctx, self.es, 6, m24=T.M24Out(alerts=[a, a])).hits, {"xAlert_bundles": 1})


class TestGap(unittest.TestCase):
    """X-GAP: gapBar_i = abs(O_i - C_{i-1}) > 4 A_{i-1} (ARCH §6.3 GAP; AI-D3)."""
    def setUp(self):
        self.ctx = mk_ctx(12, edits={3: (108.0, 109.0, 99.0, 100.0), 5: (108.25, 109.0, 99.0, 100.0),
                                     7: (91.0, 101.0, 90.0, 100.0)})
        n = self.ctx.n
        self.ctx.series["atr14"] = np.full(n, 2.0)
        self.ctx.series["atr14"][8] = NaN
        self.ctx.series["gapBar"] = np.zeros(n)
        self.es = mk_es(self.ctx)

    def test_oracle(self):
        g = self.ctx.series["gapBar"]
        self.assertEqual(step(self.ctx, self.es, 3).hits, {})              # |108 - 100| = 8 = 4 A: not a gap
        self.assertEqual(step(self.ctx, self.es, 5).hits, {"xGap": 1})     # 8.25 > 8 but flag 0
        g[5] = 1.0
        self.assertEqual(step(self.ctx, self.es, 5).hits, {})
        g[7] = 1.0
        self.assertEqual(step(self.ctx, self.es, 7).hits, {})              # down gap 9 > 8
        g[4] = 1.0
        self.assertEqual(step(self.ctx, self.es, 4).hits, {"xGap": 1})     # flagged without a gap
        o = step(self.ctx, self.es, 9)                                     # A_8 na: reported, not checked
        self.assertEqual((o.hits, o.reports["gapUnchecked"]), ({}, 1))
        self.assertEqual(step(self.ctx, self.es, 0).hits, {})              # no previous bar


# =====================================================================================================================
# audit_m26: X-PATH path end, X-CAPS objects (end of run)
# =====================================================================================================================
class TestAudit(unittest.TestCase):
    def setUp(self):
        self.ctx = mk_ctx(40)
        self.es = mk_es(self.ctx)
        self.ctx.inputs.show = {"path": True}                              # ② toggle, OFF by default (item 5)
        b = liq(103.5)
        bo = T.BarOutputs(i=39, m02=mk_bo(39).m02, m17=K.M17OutX(bestUp=b, dAtrUp=1.75, classicSide=1, classicTarget=b),
                          m21r=T.M21ResolveOut())
        V.events_m25(self.ctx, self.es, T.BarView(self.ctx, 39), bo)
        V.v1_m25(self.ctx, self.es, T.BarView(self.ctx, 39), bo)
        V.v23_m25(self.ctx, self.es, T.BarView(self.ctx, 39), bo)

    def test_clean(self):
        a = D.audit_m26(self.ctx, self.es)
        self.assertEqual(a, {"xPath_end": 0, "xPath_points": 0, "xPath_cone": 0, "xCaps_objects": 0,
                             "xCaps_polylines": 0, "xCaps_targetLost": 0, "pathChecked": 1, "coneChecked": 0,
                             "anchorNotLastConfirmed": 0})

    def test_path_end_and_points(self):
        self.es.m25.path["points"][-1]["price"] += 0.25
        self.assertEqual(D.audit_m26(self.ctx, self.es)["xPath_end"], 1)
        self.es.m25.path["points"][-1]["price"] -= 0.25
        self.es.m25.path["points"].pop()
        self.assertEqual(D.audit_m26(self.ctx, self.es)["xPath_points"], 1)

    def test_cone_shape(self):
        H = int(self.ctx.H)
        up = [{"index": 39 + k, "price": 100.0 + k} for k in range(H + 1)]
        self.es.m25.cone = {"points": up + [{"index": 39 + k, "price": 100.0 - k} for k in range(H, -1, -1)]}
        self.assertEqual(D.audit_m26(self.ctx, self.es)["xPath_cone"], 0)
        self.es.m25.cone["points"][1]["price"] = 98.0                      # upper below lower at k = 1
        self.assertEqual(D.audit_m26(self.ctx, self.es)["xPath_cone"], 1)
        self.es.m25.cone["points"].pop()
        self.assertEqual(D.audit_m26(self.ctx, self.es)["xPath_cone"], 1)  # not 2 (H + 1) points
        self.es.m25.cone = {"points": []}
        self.es.m25.path = dict(self.es.m25.path)
        self.assertEqual(D.audit_m26(self.ctx, self.es)["xCaps_polylines"], 0)

    def test_target_lost(self):
        self.es.m25.fixed["lines"] = [o for o in self.es.m25.fixed["lines"] if o["role"] != "target"]
        self.assertEqual(D.audit_m26(self.ctx, self.es)["xCaps_targetLost"], 1)

    def test_target_lost_zone_box(self):                                   # a zone is drawn as a box (V-R2)
        z = liq(103.5, kind=T.KD_FVG_UP)
        bo = T.BarOutputs(i=39, m02=mk_bo(39).m02, m17=K.M17OutX(bestUp=z, dAtrUp=1.75, classicSide=1, classicTarget=z),
                          m21r=T.M21ResolveOut())
        V.events_m25(self.ctx, self.es, T.BarView(self.ctx, 39), bo)
        V.v23_m25(self.ctx, self.es, T.BarView(self.ctx, 39), bo)
        self.assertEqual(D.audit_m26(self.ctx, self.es)["xCaps_targetLost"], 0)
        self.es.m25.fixed["boxes"] = []
        self.assertEqual(D.audit_m26(self.ctx, self.es)["xCaps_targetLost"], 1)

    def test_anchor_not_last_confirmed(self):
        self.es.m25.anchorBar = 38
        self.es.m25.path["points"] = [{"index": 38 + k, "price": float(self.ctx.close[38])}
                                      for k in range(int(self.ctx.H) + 1)]
        a = D.audit_m26(self.ctx, self.es)
        self.assertEqual((a["anchorNotLastConfirmed"], a["xPath_end"], a["xPath_points"]), (1, 0, 0))


# =====================================================================================================================
# Real data: ES 5m, 2,000 bars, the whole SUT-R engine (every provider file)
# =====================================================================================================================
class TestRealRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import refcommon as rc
        df = rc.load(("ES", "5m"), bars=2000)
        cls.ctx = E.build_context(df, {"symbol": "ES", "tf": "5"}, True, None, E.Registry())
        cls.ctx.inputs.show = {"path": True}                               # ② toggle, OFF by default (item 5)
        cls.eng = E.Engine(cls.ctx)
        cls.res = cls.eng.run()

    def test_every_counter_zero(self):
        st = self.eng.es.m26
        self.assertEqual({k: v for k, v in st.inv.items() if v}, {})
        self.assertEqual(st.firstBad, [])
        self.assertEqual(set(self.res["records"]["invHits"]), {0})
        self.assertTrue(set(D.INV_KEYS) <= set(st.inv))
        self.assertLessEqual(len(st.logRing), 64)

    def test_audit_zero(self):
        a = D.audit_m26(self.ctx, self.eng.es)
        self.assertEqual({k: v for k, v in a.items() if k not in ("pathChecked", "coneChecked") and v}, {})
        self.assertEqual(a["pathChecked"], 1)

    def test_checks_ran(self):
        st = self.eng.es.m26
        self.assertEqual(st.reports["xPathUnchecked"], 0)                  # M20OutX exports nH: X-PATH checked
        self.assertGreater(st.engineBars, 1900)


# =====================================================================================================================
# R-72 (ARCH §20.2, MATH §0.3; AI-D11): oracles that mirror a module's Pine operator compare nine-digit operands
# under "tv9" (default); scenario "m26_compare" = "raw" is the PineTS diagnostic. Each near tie sits 3e-10 away.
# =====================================================================================================================
E9 = 3e-10


def with_mode(ctx, mode):
    if mode is not None:
        ctx.scenario = dict(ctx.scenario or {}, m26_compare=mode)
    return ctx


class TestR72(unittest.TestCase):
    def test_key(self):
        self.assertEqual(D.m26_compare(mk_ctx(5)), "tv9")
        self.assertEqual(D.m26_compare(with_mode(mk_ctx(5), "raw")), "raw")
        with self.assertRaises(ValueError):
            D.init_m26(with_mode(mk_ctx(5), "TV9"))
        self.assertFalse(D._traded(1, 101.0 - E9, 101.0, 99.0))                    # high 101 vs P 101 - 3e-10: a tie
        self.assertTrue(D._traded(1, 101.0 - E9, 101.0, 99.0, "raw"))
        self.assertFalse(D._traded(1, NaN, 101.0, 99.0, "raw"))                     # na operand: false
        self.assertFalse(D._traded(-1, 99.0 + E9, 101.0, 99.0))                   # low 99 vs P 99 + 3e-10: a tie
        self.assertTrue(D._traded(-1, 99.0 + E9, 101.0, 99.0, "raw"))

    def pool(self, mode, pool, new, a=2.0):
        ctx = with_mode(mk_ctx(20), mode)
        es = mk_es(ctx)
        es.m04.lqPool = list(pool)
        return step(ctx, es, 5, a=a, m04=T.M04Out(inserted=[x.key() for x in new]))

    def test_arrival_near_tie(self):                                             # X-ARRIVE: high 101 > P
        for mode, want in (("tv9", {}), ("raw", {"xArrive": 1})):
            a = liq(101.0 - E9, lid=1)
            self.assertEqual(self.pool(mode, [a], [a]).hits, want, mode)

    def test_merge_tolerance_near_tie(self):                                     # |P - Q| <= 0.10 A = 0.2
        for mode, want in (("tv9", {"xMerge_creation": 1}), ("raw", {})):
            old, n1 = liq(102.0, lid=1), liq(102.2 + E9, lid=2)
            self.assertEqual(self.pool(mode, [old, n1], [n1]).hits, want, mode)
        for mode, want in (("tv9", {}), ("raw", {"xMerge_creation": 1})):      # A = 3e-10: A > 0 fails under tv9
            old, n1 = liq(102.0, lid=1), liq(102.0, lid=2)
            n1.price = 102.0 + 1e-11
            self.assertEqual(self.pool(mode, [old, n1], [n1], a=E9).hits, want, mode)

    def test_scenario_resolution_near_tie(self):                                 # high >= T + tick (103.75)
        ctx = mk_ctx(700, edits={605: (100.0, 103.75 - E9, 99.0, 100.0)}, inputs={"mode": "FAST"})
        sc = scen(1, emit=600)
        self.assertEqual(D.scen_resolution(ctx, sc, 610, "tv9"), (int(T.ScenState.TARGET), 605))
        self.assertEqual(D.scen_resolution(ctx, sc, 610, "raw"), (None, None))
        self.assertEqual(D.scen_resolution(ctx, sc, 610), (int(T.ScenState.TARGET), 605))   # key default tv9
        for mode, want in (("tv9", {}), ("raw", {"xScen_end": 1})):
            c = with_mode(mk_ctx(700, edits={605: (100.0, 103.75 - E9, 99.0, 100.0)}, inputs={"mode": "FAST"}),
                          mode)
            es = mk_es(c)
            o = SG.M23OutX()
            o.scenEnd, o.ended = (1, int(T.ScenState.TARGET)), scen(1, emit=600, state=T.ScenState.TARGET, end=605)
            self.assertEqual(D.step_m26(c, es, T.BarView(c, 605), mk_bo(605, m23=o)).hits, want, mode)

    def test_conf_close_beyond_near_tie(self):                                   # BALANCED s·(C_t+1 − C_t) > 0
        for mode, want in (("tv9", {"xConf": 1}), ("raw", {})):
            ctx = with_mode(mk_ctx(900, edits={601: (100.0, 101.0, 99.0, 100.0 + E9)}), mode)
            self.assertEqual(ctx.mode, int(T.Mode.BALANCED))
            self.assertEqual(mark(ctx, mk_es(ctx), 601, 1, KA, dec=600).hits, want, mode)

    def test_band_near_tie(self):                                                # 0.25 <= d <= 6; R-16 d <= 6.6
        for d, ret, raw_hits in ((6.0 + E9, False, {"xBand": 1}), (0.25 - E9, False, {"xBand": 1}),
                                 (6.6 + E9, True, {"xBand": 1})):
            for mode, want in (("tv9", {}), ("raw", raw_hits)):
                ctx = with_mode(mk_ctx(20), mode)
                es = mk_es(ctx)
                es.m25.disp["lines"] = [{"role": "target", "state": "target", "side": 1, "x1": 0, "x2": 1,
                                         "y1": 1.0, "y2": 1.0}]
                m17 = T.M17Out(dAtrUp=d)
                m17.retained = {1: ret, -1: False}
                self.assertEqual(step(ctx, es, 5, m17=m17).hits, want, (d, mode))

    def test_gap_near_tie(self):                                                 # |O - C1| > 4 A1 = 8
        for mode, want in (("tv9", {}), ("raw", {"xGap": 1})):
            ctx = with_mode(mk_ctx(12, edits={5: (108.0 + E9, 109.0, 99.0, 100.0)}), mode)
            ctx.series["atr14"] = np.full(ctx.n, 2.0)
            ctx.series["gapBar"] = np.zeros(ctx.n)                               # M01 (tv9) flagged no gap
            self.assertEqual(step(ctx, mk_es(ctx), 5).hits, want, mode)

    def test_property_checks_stay_raw(self):
        # xPath_order is a property of exported values (R-91: check_apex.py), not a mirrored operator: raw in
        # both modes, so a q10 above q50 by 3e-10 is a violation under tv9 too (round9 is monotone)
        ctx = mk_ctx(20)
        o = step(ctx, mk_es(ctx), 5, m20=T.M20Out(q10H=1.0 + E9, q50H=1.0, q90H=2.0))
        self.assertEqual(o.hits, {"xPath_order": 1})


if __name__ == "__main__":
    unittest.main()
