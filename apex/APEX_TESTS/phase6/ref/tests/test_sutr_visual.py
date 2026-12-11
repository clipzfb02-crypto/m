"""Unit tests of sutr_visual.py (SUT-R M25 Visual Engine). stdlib unittest; run with `python -I`.

Fixtures are hand-built per ARCH section; the expected values are computed by hand in the comments. The real-data
test (TestRealCone) runs the whole SUT-R engine with every provider file on 2,000 NQ 1h bars and cross-checks the
drawn cone against an independent rebuild of M20's rings from ref_s11_cone.ring_origins (Phase 5 reference),
bit-identical; it prints nothing (no marker count or rate: VALIDATION_PLAN §3).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_sutr_visual.py -v
"""
import math
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import ref_s11_cone as S11  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_forecast as F  # noqa: E402
import sutr_signal as SG  # noqa: E402
import sutr_types as T  # noqa: E402
import sutr_visual as V  # noqa: E402

NaN = float("nan")
T0 = 1_700_000_000_000
HOUR = 3_600_000
TICK = 0.25


# =====================================================================================================================
# Fixture builders
# =====================================================================================================================
def mk_ctx(n=40, close=100.0, inputs=None, overrides=None, closes=None, confirmed=True):
    rows = []
    for i in range(n):
        c = closes[i] if closes is not None else close
        rows.append({"openTime": T0 + i * HOUR, "closeTime": T0 + (i + 1) * HOUR, "open": c, "high": c + 1.0,
                     "low": c - 1.0, "close": c, "volume": 10.0})
    return E.build_context(rows, {"symbol": "NQ", "tf": "60"}, confirmed, inputs, E.Registry(overrides=overrides or {}))


def mk_es(ctx):
    es = T.EngineState()
    es.m25 = V.init_m25(ctx)
    es.m23 = SG.M23StateX()
    es.m04 = T.M04State()
    return es


def liq(price, side=1, src=T.SRC_PD, kind=None, lid=1, st=4, region=-1, anchor=5, form=None):
    kind = kind if kind is not None else (T.KD_BSL if side > 0 else T.KD_SSL)
    x = T.new_liq(lid, kind, src, side, 3600, price, price + 0.1, price - 0.1, form or T0 + lid, T0 + lid, anchor,
                  anchor, TICK)
    x.st, x.regionId = st, region
    return x


def m02(a=2.0):
    return T.M02Out(tr=a, atr14=a, atr100=a, atrE=a, lvr=0.0, uBl=a, tickVal=5.0, assetClass=1, tfGroupLe15=False)


def mk_bo(i, up=None, dn=None, dup=NaN, ddn=NaN, dsUp=74, dsDn=None, k4=False, pUp=NaN, m23=None, m06=None,
          ranks=None, a=2.0):
    m17 = T.M17Out(bestUp=up, bestDn=dn, dAtrUp=dup, dAtrDn=ddn, dsUp=dsUp, dsDn=dsDn, pDispUp=pUp)
    if ranks is not None:
        m17.ranks = ranks
    return T.BarOutputs(i=i, m02=m02(a), m17=m17, m23=m23 or SG.M23OutX(), m06=m06 or T.M06Out(),
                        m21r=T.M21ResolveOut(k4On=k4), m20=T.M20Out(), m22=T.M22Out(),
                        m01=T.M01Out(warm=True, integInH=False, integShareH=0.0))


def snap(side=1, Tp=103.5, I=98.0, C=100.0, dec=10, key=(T.KD_BSL, 414, T0 + 1)):
    return SG.Snap(side=side, key=key, T=Tp, I=I, C=C, A=2.0, decBar=dec, decT=T0, name="PDH" if side > 0 else "PDL",
                   a=abs(Tp - C) / 2.0, b=abs(C - I) / 2.0, c=0.06, S=abs(C - I), crrP=0.03, crrPfix=NaN, costState=1,
                   rrG=NaN, rrN=NaN, be=NaN, tradeState=int(T.TradeState.OK), rangeQ10=95.0, rangeQ90=105.0,
                   coneStatus=2, listState=0, evInH=False, H=60, mode=0)


def scen(side=1, Tp=103.5, I=98.0, emit=10, state=T.ScenState.LIVE, end=None, key=(T.KD_BSL, 414, T0 + 1)):
    sn = snap(side, Tp, I, key=key, dec=emit)
    return SG.ScenX(side=side, key=key, T=Tp, I=I, C_emit=100.0, emitT=T0 + emit * HOUR, emitBar=emit, H=60,
                    state=int(state), endBar=end, snap=sn, upto=emit)


def bar(ctx, i):
    return T.BarView(ctx, i)


def emit(ctx, es, i, side, key=None, ended=None, **kw):
    """One engine bar of M25 with an emission on `side` (and optionally a scenario that ended)."""
    o = SG.M23OutX(markEvt=side)
    o.marker = snap(side, key=key or (T.KD_BSL, 400 + i, T0 + i))
    if ended is not None:
        o.scenEnd, o.ended = (ended.side, ended.state), ended
    V.events_m25(ctx, es, bar(ctx, i), mk_bo(i, m23=o, **kw))


# =====================================================================================================================
# Formatters (ARCH §7.1-§7.3, R-41) and f_x (§13.5)
# =====================================================================================================================
class TestFormatters(unittest.TestCase):
    def test_tostr0_half_away_from_zero(self):
        self.assertEqual([V.tostr0(x) for x in (64.0, 63.5, 2.5, 0.4, 0.5, -0.5, -0.4)],
                         ["64", "64", "3", "0", "1", "−1", "0"])

    def test_f_tag(self):
        # §7.3: (k == NKR ? "R" : k == 0 ? "" : "K" + k) + (k == 0 ? "" : "·") + "L" + lvl
        self.assertEqual(V.f_tag(2, 4), "K2·L4")
        self.assertEqual(V.f_tag(4, 4), "K4·L4")
        self.assertEqual(V.f_tag(0, 3), "L3")
        self.assertEqual(V.f_tag(V.NKR, 4), "R·L4")

    def test_f_fmtProb_k4_only(self):
        self.assertEqual(V.f_fmtProb(0.64, 4, 0.06), "64% ±6")            # §7.1 K4 example
        self.assertEqual(V.f_fmtProb(0.645, 4, 0.055), "65% ±6")          # 64.5 -> 65, 5.5 -> 6 (AI-V12)
        self.assertEqual(V.f_fmtProb(0.64, 3, 0.06), "")                  # K3: never "%"
        self.assertEqual(V.f_fmtProb(NaN, 4, 0.06), "")
        self.assertEqual(V.f_fmtProb(0.64, 4, NaN), "")

    def test_f_fmtR(self):
        self.assertEqual(V.f_fmtR(0.51, 0.40, 0.62, 80), "51% [40–62] · n 80")   # §7.1 R example (R-41)
        self.assertEqual(V.f_fmtR(0.51, NaN, 0.62, 80), "")

    def test_pct_ok_is_the_L_PCT_rule(self):
        for s in ("PoT 60b 64% ±6", "51% [40–62] · n 80", "stop 1 · 80% range 95–105", "no percent"):
            self.assertTrue(V.pct_ok(s), s)
        for s in ("reach 64%", "PDH 1.8 ATR 64%"):
            self.assertFalse(V.pct_ok(s), s)

    def test_f_x(self):
        self.assertEqual(V.f_x(10, 6000), 1001)                           # max(x, bar_index - 4999)
        self.assertEqual(V.f_x(5000, 6000), 5000)


# =====================================================================================================================
# V4: markers and outcome tags (ARCH §4.3 V4, §12.5, §9.5, §13.5; AI-V1 ... AI-V3)
# =====================================================================================================================
class TestPools(unittest.TestCase):
    def setUp(self):
        self.ctx = mk_ctx(60, closes=[100.0 + 0.25 * i for i in range(60)])
        self.es = mk_es(self.ctx)

    def labels(self, role):
        return [o for o in V.drawings_m25(self.ctx, self.es).labels if o["role"] == role]

    def test_marker_at_the_emission_bar(self):
        emit(self.ctx, self.es, 12, 1)
        emit(self.ctx, self.es, 20, -1)
        mk = self.labels("marker")
        self.assertEqual([(m["x"], m["yloc"], m["text"], m["colour"]) for m in mk],
                         [(12, "belowbar", "▲ BUY", "#00C853"), (20, "abovebar", "▼ SELL", "#FF1744")])
        self.assertTrue(all(math.isnan(m["y"]) for m in mk))              # AI-V3: y ignored under belowbar/abovebar

    def test_blue_red_setting(self):
        ctx = mk_ctx(30, inputs={"markerColours": "Blue / Red"})
        es = mk_es(ctx)
        emit(ctx, es, 5, 1)
        self.assertEqual(es.m25.markers[0].colour, "#2962FF")             # §12.5 user decision 3
        with self.assertRaises(ValueError):
            V.init_m25(mk_ctx(5, inputs={"markerColours": "Purple"}))

    def _end(self, state, end, i, Tp=103.5, I=98.0):
        emit(self.ctx, self.es, 10, 1, key=(T.KD_BSL, 414, T0 + 1))
        sc = scen(1, Tp, I, emit=10, state=state, end=end)
        o = SG.M23OutX()
        o.scenEnd, o.ended = (1, int(state)), sc
        V.events_m25(self.ctx, self.es, bar(self.ctx, i), mk_bo(i, m23=o))
        return self.labels("tag")

    def test_target_tag_at_T_on_the_resolution_bar(self):
        tags = self._end(T.ScenState.TARGET, 15, 17)                       # resolved on bar 15, seen at engine bar 17
        self.assertEqual([(t["x"], t["y"], t["text"], t["yloc"]) for t in tags], [(15, 103.5, "✓", "price")])

    def test_invalidated_tag_at_I(self):
        tags = self._end(T.ScenState.INVALIDATED, 14, 14)
        self.assertEqual([(t["x"], t["y"], t["text"]) for t in tags], [(14, 98.0, "✕")])

    def test_expired_tag_at_the_close(self):
        tags = self._end(T.ScenState.EXPIRED, 30, 30)
        self.assertEqual([(t["x"], t["y"], t["text"]) for t in tags], [(30, 100.0 + 0.25 * 30, "EXP")])

    def test_replaced_tag_then_new_marker_same_bar(self):
        emit(self.ctx, self.es, 10, 1, key=(T.KD_BSL, 414, T0 + 1))
        old = scen(1, emit=10, state=T.ScenState.REPLACED, end=16)
        emit(self.ctx, self.es, 16, -1, ended=old)
        tags = self.labels("tag")
        self.assertEqual([(t["x"], t["y"], t["text"], t["emitBar"]) for t in tags], [(16, 104.0, "↺", 10)])
        self.assertEqual([m["x"] for m in self.labels("marker")], [10, 16])
        self.assertIs(self.es.m25.markers[0].tag, self.es.m25.tags[0])    # AI-V1: owned by the old marker

    def test_fifo_deletes_the_marker_with_its_tag(self):
        ctx = mk_ctx(200)
        es = mk_es(ctx)
        emit(ctx, es, 0, 1)
        o = SG.M23OutX()
        sc = scen(1, emit=0, state=T.ScenState.EXPIRED, end=1)
        o.scenEnd, o.ended = (1, int(sc.state)), sc
        V.events_m25(ctx, es, bar(ctx, 1), mk_bo(1, m23=o))
        self.assertEqual(len(es.m25.tags), 1)
        for i in range(2, 51):                                             # markers 2..50 -> 50 alive
            emit(ctx, es, i, 1 if i % 2 else -1)
        self.assertEqual(len(es.m25.markers), 50)
        self.assertEqual(len(es.m25.tags), 1)
        emit(ctx, es, 51, 1)                                               # the 51st: the oldest dies with its tag
        self.assertEqual(len(es.m25.markers), 50)
        self.assertEqual(es.m25.markers[0].emitBar, 2)
        self.assertEqual(len(es.m25.tags), 0)
        self.assertEqual(es.m25.ops["markersDeleted"], 1)
        self.assertEqual(es.m25.ops["tagsDeleted"], 1)

    def test_tag_x_goes_through_f_x(self):
        ctx = mk_ctx(6100)
        es = mk_es(ctx)
        emit(ctx, es, 0, 1)
        sc = scen(1, emit=0, state=T.ScenState.EXPIRED, end=60)
        o = SG.M23OutX()
        o.scenEnd, o.ended = (1, int(sc.state)), sc
        V.events_m25(ctx, es, bar(ctx, 6000), mk_bo(6000, m23=o))
        self.assertEqual(es.m25.tags[0]["x"], 1001)                       # max(60, 6000 - 4999)

    def test_scen_end_without_the_ended_record_raises(self):
        o = T.M23Out(scenEnd=(1, int(T.ScenState.TARGET)))
        with self.assertRaises(NotImplementedError) as cm:
            V.events_m25(self.ctx, self.es, bar(self.ctx, 5), mk_bo(5, m23=o))
        self.assertIn("M23OutX.ended", str(cm.exception))

    def test_orphan_tag_is_counted_not_drawn(self):
        sc = scen(1, emit=3, state=T.ScenState.EXPIRED, end=8)
        o = SG.M23OutX()
        o.scenEnd, o.ended = (1, int(sc.state)), sc
        V.events_m25(self.ctx, self.es, bar(self.ctx, 8), mk_bo(8, m23=o))
        self.assertEqual(len(self.es.m25.tags), 0)
        self.assertEqual(self.es.m25.ops["orphanTags"], 1)


# =====================================================================================================================
# The display model (§13.1-§13.3; AI-V7 ... AI-V16)
# =====================================================================================================================
class TestDisplay(unittest.TestCase):
    def run_bar(self, ctx, es, i, **kw):
        V.events_m25(ctx, es, bar(ctx, i), mk_bo(i, **kw))
        return es.m25.disp

    def lab(self, d, role, side=None):
        return [o for o in d["labels"] if o["role"] == role and (side is None or o.get("side") == side)]

    def test_clean_targets_and_no_target(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        d = self.run_bar(ctx, es, 20, up=liq(103.5), dup=1.75)
        up, dn = self.lab(d, "targetLabel", 1)[0], self.lab(d, "targetLabel", -1)[0]
        # C = 100, A = 2: d = 1.75 -> "1.8" (half up); DS 74; §13.1 + [K2·L4] (AI-V11)
        self.assertEqual((up["x"], up["y"], up["text"]), (35, 103.5, "PDH ▲ 1.8 ATR · DS 74 [K2·L4]"))
        self.assertEqual((dn["x"], dn["y"], dn["text"]), (35, 88.0, "▼ no target within 6 ATR [L2]"))   # 100 - 6 * 2
        ln = [o for o in d["lines"] if o["role"] == "target"]
        self.assertEqual([(o["x1"], o["x2"], o["y1"], o["y2"], o["style"]) for o in ln], [(20, 80, 103.5, 103.5, "dashed")])
        st = self.lab(d, "status")[0]
        self.assertEqual((st["x"], st["y"], st["text"]), (35, 100.0, "NEUTRAL · 60 bars [L4]"))
        pe = self.lab(d, "pathEnd")[0]
        self.assertEqual((pe["x"], pe["y"], pe["text"]), (80, 100.0, "no-drift scenario · not a forecast [L4]"))

    def test_ds_warming(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        d = self.run_bar(ctx, es, 20, up=liq(103.5), dup=1.75, dsUp=None)
        self.assertEqual(self.lab(d, "targetLabel", 1)[0]["text"], "PDH ▲ 1.8 ATR · DS — [K2·L4]")   # DOL §10.5

    def test_k4_reach_replaces_ds(self):
        calls = []

        def k4_half(es, outcome, b, p):
            calls.append((outcome, b, p))
            return 0.06

        ctx = mk_ctx(40, overrides={"sutr_calibration": types.SimpleNamespace(k4_half=k4_half)})
        es = mk_es(ctx)
        d = self.run_bar(ctx, es, 20, up=liq(103.5), dup=1.75, k4=True, pUp=0.64)
        self.assertEqual(self.lab(d, "targetLabel", 1)[0]["text"], "PDH ▲ 1.8 ATR · PoT 60b 64% ±6 [K4·L4]")
        self.assertEqual(calls, [(int(T.Outcome.O1), 4, 0.64)])          # bucket of d = 1.75 is [1.75, 2.5) -> 4
        d = self.run_bar(ctx, es, 21, up=liq(103.5), dup=1.75, k4=True, pUp=NaN)
        self.assertEqual(self.lab(d, "targetLabel", 1)[0]["text"], "PDH ▲ 1.8 ATR · DS 74 [K2·L4]")   # p na

    def test_collision_shifts_the_lower_priority_label(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        d = self.run_bar(ctx, es, 20, up=liq(100.75), dup=0.375)          # 0.75 < 0.5 * A = 1.0 from the status
        self.assertEqual(self.lab(d, "status")[0]["x"], 35)
        self.assertEqual(self.lab(d, "targetLabel", 1)[0]["x"], 45)
        d = self.run_bar(ctx, es, 21, up=liq(101.0), dup=0.5)             # exactly 0.5 A: no collision (< only)
        self.assertEqual(self.lab(d, "targetLabel", 1)[0]["x"], 36)

    def test_live_scenario_plan_lines_and_status(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        b = liq(103.5)
        es.m23.scen = scen(1, 103.5, 98.0, emit=18, key=b.key())
        m20 = T.M20Out(rangeQ10=95.0, rangeQ90=105.0)
        bo = mk_bo(20, up=b, dup=1.75)
        bo.m20 = m20
        V.events_m25(ctx, es, bar(ctx, 20), bo)
        d = es.m25.disp
        tl = [o for o in d["lines"] if o["role"] == "target"][0]
        self.assertEqual((tl["style"], tl["colour"], tl["state"], tl["y1"]), ("solid", "#00C853", "live", 103.5))
        il = [o for o in d["lines"] if o["role"] == "invalidation"][0]
        self.assertEqual((il["x1"], il["x2"], il["y1"]), (20, 80, 98.0))
        self.assertEqual(self.lab(d, "invalidationLabel")[0]["text"], "INVALIDATION 98.00 · 1.0 ATR [L3]")
        self.assertEqual(self.lab(d, "status")[0]["text"],
                         "▲ BUY STATE · not an edge [L4]\nstop 98.00 · CRR′ 0.03 · 80% range 95.00–105.00")

    def test_live_target_that_is_no_longer_T_sigma(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        es.m23.scen = scen(1, 105.0, 98.0, emit=18, key=(T.KD_BSL, 420, T0 + 9))
        d = self.run_bar(ctx, es, 20, up=liq(103.5), dup=1.75, ranks={1: [liq(103.5).key(), (T.KD_BSL, 420, T0 + 9)],
                                                                         -1: []})
        self.assertEqual(self.lab(d, "targetLabel", 1)[0]["text"], "PDH ▲ 2.5 ATR · rank 2 of 2 [K2·L4]")   # AI-V7

    def test_swept_for_three_bars(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        self.run_bar(ctx, es, 20, up=liq(103.5), dup=1.75)               # T+ = PDH 103.5 at t - 1
        m06 = T.M06Out()
        m06.tradedBest[1] = True                                          # traded through at E3 of bar 21; gone
        for i in (21, 22, 23):
            d = self.run_bar(ctx, es, i, up=liq(105.0, lid=2), dup=2.5, m06=m06 if i == 21 else None)
            lb = self.lab(d, "targetLabel", 1)[0]
            self.assertEqual((lb["text"], lb["y"]), ("PDH ✓ swept [L3]", 103.5))
        d = self.run_bar(ctx, es, 24, up=liq(105.0, lid=2), dup=2.5)
        self.assertEqual(self.lab(d, "targetLabel", 1)[0]["text"], "PDH ▲ 2.5 ATR · DS 74 [K2·L4]")

    def test_partially_consumed_zone_is_not_swept(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        z = liq(103.5, kind=T.KD_FVG_DN, st=int(T.LiqState.PARTIAL))
        es.m04.lqPool.append(z)
        self.run_bar(ctx, es, 20, up=z, dup=1.75)
        m06 = T.M06Out()
        m06.tradedBest[1] = True                                          # Z4: still live (state 11)
        d = self.run_bar(ctx, es, 21, up=z, dup=1.75, m06=m06)
        self.assertNotIn("swept", self.lab(d, "targetLabel", 1)[0]["text"])

    def test_invalidated_status_for_ceil_H_over_6_bars(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        emit(ctx, es, 10, 1, key=(T.KD_BSL, 414, T0 + 1))
        sc = scen(1, emit=10, state=T.ScenState.INVALIDATED, end=12)
        o = SG.M23OutX()
        o.scenEnd, o.ended = (1, int(sc.state)), sc
        V.events_m25(ctx, es, bar(ctx, 12), mk_bo(12, m23=o))
        self.assertTrue(self.lab(es.m25.disp, "status")[0]["text"].startswith("✕ BUY state invalidated at 98.00"))
        d = self.run_bar(ctx, es, 21)                                     # 21 - 12 = 9 < ceil(60/6) = 10
        self.assertTrue(self.lab(d, "status")[0]["text"].startswith("✕ BUY state invalidated"))
        d = self.run_bar(ctx, es, 22)                                     # 10 bars: back to NEUTRAL
        self.assertTrue(self.lab(d, "status")[0]["text"].startswith("NEUTRAL · 60 bars"))

    def test_detailed_top3_one_per_region_and_neutral_invalidation(self):
        ctx = mk_ctx(40, inputs={"display": "Detailed"})
        es = mk_es(ctx)
        best = liq(102.0, lid=1, region=0)
        a, b, c = liq(103.0, lid=2, region=1), liq(104.0, lid=3, region=1), liq(105.0, lid=4, region=2)
        es.m04.lqPool += [best, a, b, c]
        o = SG.M23OutX()
        o.leadSide = 1
        bo = mk_bo(20, up=best, dup=1.0, m23=o, ranks={1: [best.key(), a.key(), b.key(), c.key()], -1: []})
        bo.m22.plan[1].stop = 97.0
        V.events_m25(ctx, es, bar(ctx, 20), bo)
        d = es.m25.disp
        ex = self.lab(d, "targetExtraLabel")
        self.assertEqual([o["text"] for o in ex], ["PDH ▲ 1.5 ATR · rank 2 of 4 [K2·L4]",
                                                   "PDH ▲ 2.5 ATR · rank 4 of 4 [K2·L4]"])
        il = [x for x in d["lines"] if x["role"] == "invalidation"][0]
        self.assertEqual((il["y1"], il["state"]), (97.0, "neutral"))

    def test_classic_look_hides_clean_targets(self):
        ctx = mk_ctx(40, inputs={"look": "Classic DOL look"})
        es = mk_es(ctx)
        b = liq(103.5, anchor=5)
        bo = mk_bo(20, up=b, dup=1.75)
        bo.m17 = types.SimpleNamespace(**vars(bo.m17), classicTarget=b)
        V.events_m25(ctx, es, bar(ctx, 20), bo)
        d = es.m25.disp
        self.assertFalse([o for o in d["lines"] if o["role"] == "target"])
        self.assertFalse(self.lab(d, "targetLabel"))
        bx = d["boxes"][0]
        self.assertEqual((bx["left"], bx["right"], bx["top"], bx["bottom"]), (5, 40, 103.6, 103.4))
        self.assertEqual(len([o for o in d["lines"] if o["role"] == "classicGlow"]), 5)
        self.assertEqual(self.lab(d, "classicLabel")[0]["text"], "Target: PDH\nDraw Score 74 (rank) [K2·L4]")

    def test_reason_texts(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        bo = mk_bo(20)
        for c in T.Reason:
            s = V.reason_text(ctx, es, bo, int(c), 20)
            self.assertTrue(s and V.pct_ok(s), c)
        self.assertEqual(V.reason_text(ctx, es, bo, None, 20), "")
        with self.assertRaises(ValueError):
            V.reason_text(ctx, es, bo, 99, 20)

    def test_reason_texts_n4_n11_numbers(self):
        """ARCH §12.3 / §20.2 R-85, R-90: N4 quotes M14's window name and signed minutes; N11 quotes M17's d of T and
        the live approach distance (MATH AI-16)."""
        import sutr_ranking as K
        import sutr_sessions as SS
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        bo = mk_bo(20)
        bo.m14 = SS.M14OutX(n4Name="FOMC", n4Tier=int(T.EventTier.A_FOMC), n4Min=38)
        self.assertEqual(V.reason_text(ctx, es, bo, int(T.Reason.N4_EVENT_A), 20), "event: FOMC +38 min (A)")
        bo.m14 = SS.M14OutX(n4Name="08:30 ET", n4Tier=int(T.EventTier.A), n4Min=-3)
        self.assertEqual(V.reason_text(ctx, es, bo, int(T.Reason.N4_EVENT_A), 20), "event: 08:30 ET -3 min (A)")
        bo.m14 = T.M14Out()
        self.assertEqual(V.reason_text(ctx, es, bo, int(T.Reason.N4_EVENT_A), 20), "event: tier-A window (A)")
        up = liq(110.0)
        bo = mk_bo(20, up=up, dup=4.2)
        bo.m23 = SG.M23OutX(leadSide=1)
        bo.m17 = K.M17OutX(bestUp=up, dAtrUp=4.2, approachD=3.39749)
        self.assertEqual(V.reason_text(ctx, es, bo, int(T.Reason.N11_NOT_APPROACHING), 20),
                         "target not yet approaching (4.2 ATR; needs ≤ 3.4)")
        bo.m17 = K.M17OutX(bestUp=up, dAtrUp=4.2)
        self.assertEqual(V.reason_text(ctx, es, bo, int(T.Reason.N11_NOT_APPROACHING), 20),
                         "target not yet approaching (4.2 ATR)")


# =====================================================================================================================
# V1 polylines (§4.3, §9.1, §9.2, §13.5) and the end-of-run sets
# =====================================================================================================================
class TestPolylines(unittest.TestCase):
    def setUp(self):
        self.ctx = mk_ctx(40)
        self.es = mk_es(self.ctx)

    def test_nothing_before_the_first_engine_bar(self):
        V.v1_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        self.assertIsNone(self.es.m25.path)
        self.assertEqual(V.drawings_m25(self.ctx, self.es).polylines, [])

    def test_path_style_and_signature(self):
        V.events_m25(self.ctx, self.es, bar(self.ctx, 30), mk_bo(30))
        V.v1_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        p = self.es.m25.path
        self.assertEqual(len(p["points"]), 61)                            # §9.1: k = 0..H
        self.assertEqual({(q["price"]) for q in p["points"]}, {100.0})
        self.assertEqual((p["points"][0]["index"], p["points"][-1]["index"]), (30, 90))
        self.assertEqual((p["style"], p["width"], p["colour"]), ("dotted", 2, "#8A8F98"))
        V.v1_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        self.assertEqual(self.es.m25.ops["v1Rebuilds"], 1)                 # same signature: no rebuild
        self.es.m23.scen = scen(-1, 96.0, 102.0, emit=29)
        V.v1_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        self.assertEqual(self.es.m25.ops["v1Rebuilds"], 2)
        self.assertEqual((self.es.m25.path["width"], self.es.m25.path["colour"]), (3, "#FF1744"))

    def test_cone_needs_m20_rings(self):
        bo = mk_bo(30)
        bo.m20 = T.M20Out(coneStatus=int(T.ConeStatus.PROVISIONAL))
        V.events_m25(self.ctx, self.es, bar(self.ctx, 30), bo)
        self.es.m20 = types.SimpleNamespace()
        with self.assertRaises(NotImplementedError):
            V.v1_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        bo.m20.coneStatus = int(T.ConeStatus.NONE)
        V.v1_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        self.assertIsNone(self.es.m25.cone)

    def test_cone_hand_fixture(self):
        # rings R_{k,1} = {-0.2k, -0.1k, 0, 0.1k, 0.2k}: Hazen q90 = 0.2k (kap = 4.0 = n - 1), q10 = -0.2k (kap = 0)
        st = F.init_m20(self.ctx)
        for k in st.anchors:
            for j in (-2, -1, 0, 1, 2):
                st.rings[(k, 1)].push(0.1 * j * k)
        self.es.m20 = st
        bo = mk_bo(30)
        bo.m20 = F.M20OutX(coneStatus=int(T.ConeStatus.PROVISIONAL), terc=1)
        V.events_m25(self.ctx, self.es, bar(self.ctx, 30), bo)
        V.v1_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        c = self.es.m25.cone
        pts = c["points"]
        self.assertEqual(len(pts), 122)                                   # 2 (H + 1)
        up = {p["index"] - 30: p["price"] for p in pts[:61]}
        dn = {p["index"] - 30: p["price"] for p in pts[61:]}
        self.assertEqual((up[0], dn[0]), (100.0, 100.0))                  # Q~_0 = 0
        self.assertAlmostEqual(up[1], 100.4, places=12)                   # C + A * 0.2
        self.assertAlmostEqual(dn[1], 99.6, places=12)
        q2 = 0.2 + (0.6 - 0.2) * (math.sqrt(2) - 1) / (math.sqrt(3) - 1)   # sqrt(k) between anchors 1 and 3
        self.assertAlmostEqual(up[2], 100.0 + 2.0 * q2, places=12)
        self.assertAlmostEqual(up[60], 100.0 + 2.0 * 12.0, places=9)      # k = H: 0.2 * 60
        self.assertEqual((c["outline"], c["status"]), ("dashed", "PROVISIONAL"))

    def test_drawings_schema(self):
        emit(self.ctx, self.es, 12, 1)
        V.events_m25(self.ctx, self.es, bar(self.ctx, 30), mk_bo(30, up=liq(103.5), dup=1.75))
        V.v1_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        V.v23_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        d = V.drawings_m25(self.ctx, self.es)
        self.assertIsInstance(d, T.Drawings)
        self.assertEqual(sorted({o["role"] for o in d.labels}), ["marker", "pathEnd", "status", "targetLabel"])
        self.assertEqual([o["role"] for o in d.lines], ["target"])
        self.assertEqual([o["role"] for o in d.polylines], ["path"])
        for o in d.labels:
            self.assertTrue({"x", "y", "yloc", "text", "role"} <= set(o))
        self.assertEqual(d.tables, 0)                                     # Clean, every subsystem OK
        self.assertEqual(V.object_counts(self.es.m25), {"labels": 5, "lines": 1, "boxes": 0, "polylines": 1})

    def test_tables(self):
        for inp, want in (({}, 0), ({"display": "Detailed"}, 2), ({"display": "Debug"}, 3),
                          ({"look": "Classic DOL look"}, 1)):
            ctx = mk_ctx(5, inputs=inp)
            self.assertEqual(V.count_tables(ctx, V.init_m25(ctx)), want, inp)
        st = V.init_m25(self.ctx)
        st.dqNotOk = True
        self.assertEqual(V.count_tables(self.ctx, st), 1)                 # the DQ chip in Clean


# =====================================================================================================================
# Real data: the whole SUT-R engine, every provider file (NQ 1h, 2,000 bars)
# =====================================================================================================================
class TestRealCone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import refcommon as rc
        df = rc.load(("NQ", "1h"), bars=2000)
        cls.ctx = E.build_context(df, {"symbol": "NQ", "tf": "60"}, True, None, E.Registry())
        cls.eng = E.Engine(cls.ctx)
        cls.res = cls.eng.run()

    def test_cone_equals_an_independent_ring_rebuild(self):
        ctx, es = self.ctx, self.eng.es
        st = es.m25
        x0 = st.anchorBar
        m20 = st.anchorBo.m20
        self.assertIn(int(m20.coneStatus), (1, 2, 3))
        eng = np.asarray(self.res["records"]["engine"], dtype=bool)
        C, A = ctx.close, ctx.series["atr14"]
        terc, hole = ctx.series["m09_terc"], np.asarray(ctx.series["holeBar"], dtype=bool)
        H, W = int(ctx.H), int(es.m20.W_g)
        qh = {p: {} for p in (10.0, 50.0, 90.0)}
        for k in es.m20.anchors:
            z, go = S11.ring_origins(C, A, terc, hole, eng, k)
            per_g = {g: [float(z[s]) for s in range(len(z)) if go[s] == g and s + k <= x0][-W:] for g in range(3)}
            vals = sorted(v for g in range(3) for v in per_g[g]) if int(m20.coneStatus) == 1 else \
                sorted(per_g[int(m20.terc)])
            self.assertEqual(sorted(es.m20.rings[(k, int(m20.terc))].ring), sorted(per_g[int(m20.terc)]))
            for p in qh:
                qh[p][k] = S11.quantile_sorted(vals, p, "hazen")
        up = float(C[x0]) + float(A[x0]) * S11.sqrtk_interp(qh[90.0], H)
        dn = float(C[x0]) + float(A[x0]) * S11.sqrtk_interp(qh[10.0], H)
        want = [(x0 + k, float(up[k])) for k in range(H + 1)] + [(x0 + k, float(dn[k])) for k in range(H, -1, -1)]
        got = [(p["index"], p["price"]) for p in st.cone["points"]]
        self.assertEqual(got, want)                                       # bit-identical

    def test_path_ends_at_the_last_confirmed_close(self):
        p = self.eng.es.m25.path
        self.assertEqual(p["points"][0], {"index": 1999, "price": float(self.ctx.close[1999])})
        self.assertEqual(p["points"][-1]["index"], 1999 + int(self.ctx.H))

    def test_markers_sit_on_their_emission_bars(self):
        # VP-R6: every alive marker's x is its emission bar (plot 2 nonzero there); nothing is counted or printed
        me = np.asarray(self.res["plots"]["APEX marker event −1/0/+1 [L4]"], dtype=float)
        for o in self.res["drawings"]["labels"]:
            if o["role"] == "marker":
                self.assertEqual(int(me[o["x"]]), 1 if o["yloc"] == "belowbar" else -1)
            if o["role"] == "tag":
                self.assertLessEqual(o["x"], 1999)

    def test_no_invariant_hits(self):
        self.assertEqual({k: v for k, v in self.eng.es.m26.inv.items() if v}, {})
        self.assertEqual(set(self.res["records"]["invHits"]), {0})


# =====================================================================================================================
# R-72 (ARCH §20.2, MATH §0.3; AI-V18): M25's float operators compare nine-digit operands under "tv9" (default);
# scenario "m25_compare" = "raw" is the PineTS diagnostic. Each near tie sits 3e-10 from its boundary.
# =====================================================================================================================
def r72_ctx(mode=None, **kw):
    ctx = mk_ctx(40, **kw)
    if mode is not None:
        ctx.scenario = dict(ctx.scenario or {}, m25_compare=mode)
    return ctx


class TestR72(unittest.TestCase):
    E = 3e-10

    def test_key(self):
        self.assertEqual(V.m25_compare(mk_ctx(40)), "tv9")
        self.assertEqual(V.m25_compare(r72_ctx("raw")), "raw")
        with self.assertRaises(ValueError):
            V.init_m25(r72_ctx("nine"))

    def test_collision_near_half_atr(self):
        # status at C = 100, A = 2: |y - y'| = 1 - 3e-10 < 0.5 A = 1 only under raw (tv9 rounds it to 1.0)
        for mode, want in (("tv9", 35), ("raw", 45)):
            ctx = r72_ctx(mode)
            es = mk_es(ctx)
            V.events_m25(ctx, es, bar(ctx, 20), mk_bo(20, up=liq(101.0 - self.E), dup=0.5))
            lab = [o for o in es.m25.disp["labels"] if o["role"] == "targetLabel" and o.get("side") == 1][0]
            self.assertEqual(lab["x"], want, mode)
            self.assertEqual(es.m25.ops["collisions"], int(mode == "raw"))

    def test_n14_crr_near_ok(self):
        # N14 line 2: CRR' >= 0.05 -> "cost MARGINAL (CRR′ x)", else the event / tier-B text
        for mode, want in (("tv9", "cost MARGINAL (CRR′ 0.05)"), ("raw", "tier-B window")):
            ctx = r72_ctx(mode)
            es = mk_es(ctx)
            bo = mk_bo(20, m23=SG.M23OutX(leadSide=1))
            bo.m22 = T.M22Out(plan={1: T.SidePlan(1, crrP=0.05 - self.E), -1: T.SidePlan(-1)})
            self.assertEqual(V.reason_text(ctx, es, bo, int(T.Reason.N14_COST_MARGINAL), 20), want, mode)

    def test_k4_bucket_edge(self):
        # bucket edges are operators: d = 1.75 - 3e-10 is bucket 4 ([1.75, 2.5)) under tv9, bucket 3 under raw
        for mode, want in (("tv9", 4), ("raw", 3)):
            calls = []

            def k4_half(es, outcome, b, p):
                calls.append(b)
                return 0.06

            ctx = r72_ctx(mode, overrides={"sutr_calibration": types.SimpleNamespace(k4_half=k4_half)})
            es = mk_es(ctx)
            V.events_m25(ctx, es, bar(ctx, 20), mk_bo(20, up=liq(103.5), dup=1.75 - self.E, k4=True, pUp=0.64))
            self.assertEqual(calls, [want], mode)

    def test_cone_guard_a_positive(self):
        # V1 draws the cone only when A_t > 0: A = 3e-10 is 0 under tv9 (no cone), valid under raw
        for mode, drawn in (("tv9", False), ("raw", True)):
            ctx = r72_ctx(mode)
            es = mk_es(ctx)
            st = F.init_m20(ctx)
            for k in st.anchors:
                for j in (-2, -1, 0, 1, 2):
                    st.rings[(k, 1)].push(0.1 * j * k)
            es.m20 = st
            bo = mk_bo(30, a=self.E)
            bo.m20 = F.M20OutX(coneStatus=int(T.ConeStatus.PROVISIONAL), terc=1)
            V.events_m25(ctx, es, bar(ctx, 30), bo)
            V.v1_m25(ctx, es, bar(ctx, 39), T.BarOutputs(i=39))
            self.assertEqual(es.m25.cone is not None, drawn, mode)

    def test_label_distance_a_positive(self):
        # b = |C - I| / A of the invalidation label needs A > 0: na under tv9 for A = 3e-10, a number under raw
        got = {}
        for mode in ("tv9", "raw"):
            ctx = r72_ctx(mode)
            es = mk_es(ctx)
            b = liq(103.5)
            es.m23.scen = scen(1, 103.5, 98.0, emit=18, key=b.key())
            bo = mk_bo(20, up=b, dup=1.75, a=self.E)
            V.events_m25(ctx, es, bar(ctx, 20), bo)
            got[mode] = [o["text"] for o in es.m25.disp["labels"] if o["role"] == "invalidationLabel"][0]
        self.assertEqual(got["tv9"], "INVALIDATION 98.00 · " + SG.fmt_num(float("nan"), 1) + " ATR [L3]")
        self.assertEqual(got["raw"], "INVALIDATION 98.00 · " + SG.fmt_num(2.0 / self.E, 1) + " ATR [L3]")
        self.assertNotEqual(got["tv9"], got["raw"])


if __name__ == "__main__":
    unittest.main()
