"""Unit tests of sutr_visual.py (SUT-R M25 Visual Engine). stdlib unittest; run with `python -I`.

R-106 removed the markers, outcome tags, plan lines, scenario status and reason texts, and R-142 ... R-147 changed the
label; the tests of the removed parts were replaced by TestRemoved (M23 output draws nothing) and TestDisplay by the
current texts. The Clean label itself is tested bar by bar in test_r106_alerts.py and test_hold.py.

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
import sutr_ranking as K  # noqa: E402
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
    shown = up if up is not None else dn
    m17 = K.M17OutX(bestUp=up, bestDn=dn, dAtrUp=dup, dAtrDn=ddn, dsUp=dsUp, dsDn=dsDn, pDispUp=pUp,
                    classicSide=0 if shown is None else int(shown.side), classicTarget=shown)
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
# R-106: what M23 returns is never drawn (no marker, tag, plan line, scenario status; ARCH §20.2 R-106 items 1, 5)
# =====================================================================================================================
class TestRemoved(unittest.TestCase):
    def test_m23_output_draws_nothing(self):
        ctx = mk_ctx(60)
        b = liq(103.5)
        out = []
        for m23 in (False, True):
            es = mk_es(ctx)
            for i in range(10, 16):
                o = None
                if m23:
                    es.m23.scen = scen(1, 103.5, 98.0, emit=10, key=b.key())
                    o = SG.M23OutX(markEvt=1 if i % 2 else -1, leadSide=1)
                    o.marker = snap(1, key=(T.KD_BSL, 400 + i, T0 + i))
                    o.ended = scen(1, emit=i - 1, state=T.ScenState.INVALIDATED, end=i)
                    o.scenEnd = (1, int(T.ScenState.INVALIDATED))
                V.events_m25(ctx, es, bar(ctx, i), mk_bo(i, up=b, dup=1.75, m23=o))
            V.v23_m25(ctx, es, bar(ctx, 59), T.BarOutputs(i=59))
            d = V.drawings_m25(ctx, es)
            out.append((d.lines, d.boxes, d.labels, d.polylines))
            self.assertEqual((list(es.m25.markers), list(es.m25.tags)), ([], []))
        self.assertEqual(out[0], out[1])
        self.assertEqual([x["role"] for x in out[0][2]], ["dolLabel"])

    def test_side_colours(self):
        ctx = mk_ctx(30, inputs={"markerColours": "Blue / Red"})
        self.assertEqual((V.side_colour(ctx, 1), V.side_colour(ctx, -1)), ("#2962FF", "#FF1744"))
        self.assertEqual(V.side_colour(mk_ctx(5), 1), "#00C853")
        with self.assertRaises(ValueError):
            V.init_m25(mk_ctx(5, inputs={"markerColours": "Purple"}))


# =====================================================================================================================
# The display model (R-106 items 5 and 7, R-108, R-146; V-R1 ... V-R10)
# =====================================================================================================================
class TestDisplay(unittest.TestCase):
    def run_bar(self, ctx, es, i, **kw):
        V.events_m25(ctx, es, bar(ctx, i), mk_bo(i, **kw))
        return es.m25.disp

    def lab(self, d, role, side=None):
        return [o for o in d["labels"] if o["role"] == role and (side is None or o.get("side") == side)]

    def test_clean_shows_one_target(self):
        ctx = mk_ctx(40)
        d = self.run_bar(ctx, mk_es(ctx), 20, up=liq(103.5), dn=liq(97.0, -1, lid=2), dup=1.75, ddn=1.5)
        # C = 100, A = 2: d = 1.75 -> "1.8" (half up); x = 20 + 20; one target only, no path end label by default
        lb = self.lab(d, "dolLabel", 1)[0]
        self.assertEqual((lb["x"], lb["y"], lb["text"]), (40, 103.5, "DOL ▲ PDH\n1.8 ATR away [L2] · Draw Score 74/100 "
                          "(nearness vs recent targets, not a chance) [K2·L4]\nnot a trade signal"))
        self.assertEqual(len(d["labels"]), 1)
        self.assertEqual([(o["role"], o["x1"], o["x2"], o["y1"], o["style"]) for o in d["lines"]],
                         [("target", 5, 40, 103.5, "dashed")])
        d = self.run_bar(ctx, mk_es(ctx), 20)
        self.assertEqual([(o["role"], o["text"], o["y"]) for o in d["labels"]],
                         [("dolNone", "DOL: no target within 6 ATR [L2]", 100.0)])

    def test_ds_warming(self):
        ctx = mk_ctx(40)
        d = self.run_bar(ctx, mk_es(ctx), 20, up=liq(103.5), dup=1.75, dsUp=None)
        self.assertEqual(self.lab(d, "dolLabel", 1)[0]["text"].split("\n")[1],
                         "1.8 ATR away [L2] · Draw Score — (warms up) [K2·L4]")

    def test_k4_reach_line(self):
        calls = []

        def k4_half(es, outcome, b, p):
            calls.append((outcome, b, p))
            return 0.06

        ctx = mk_ctx(40, overrides={"sutr_calibration": types.SimpleNamespace(k4_half=k4_half)})
        es = mk_es(ctx)
        d = self.run_bar(ctx, es, 20, up=liq(103.5), dup=1.75, k4=True, pUp=0.64)
        t = self.lab(d, "dolLabel", 1)[0]["text"].split("\n")
        self.assertEqual((t[2], len(t)), ("PoT(60) 64% ±6 [K4·L4]", 4))
        self.assertIn("Draw Score 74/100", t[1])                          # item 5: line 3 adds to the Draw Score
        self.assertEqual(calls, [(int(T.Outcome.O1), 4, 0.64)])          # bucket of d = 1.75 is [1.75, 2.5) -> 4
        d = self.run_bar(ctx, es, 21, up=liq(103.5), dup=1.75, k4=True, pUp=NaN)
        self.assertEqual(len(self.lab(d, "dolLabel", 1)[0]["text"].split("\n")), 3)                   # p na

    def test_detailed_top3_without_the_shown_target(self):
        ctx = mk_ctx(40, inputs={"display": "Detailed"})
        es = mk_es(ctx)
        best = liq(102.0, lid=1, region=0)
        a, b, c = liq(103.0, lid=2, region=1), liq(104.0, lid=3, region=1), liq(105.0, lid=4, region=2)
        es.m04.lqPool += [best, a, b, c]
        d = self.run_bar(ctx, es, 20, up=best, dup=1.0,
                         ranks={1: [best.key(), a.key(), b.key(), c.key()], -1: []})
        # R-106 item 7 / V-R10: ranks 1-3 of the side, the shown target (rank 1) left out
        self.assertEqual([o["text"] for o in self.lab(d, "targetExtraLabel")],
                         ["PDH ▲ 1.5 ATR · rank 2 of 4 [K2·L4]", "PDH ▲ 2.0 ATR · rank 3 of 4 [K2·L4]"])
        self.assertFalse([x for x in d["lines"] if x["role"] == "invalidation"])

    def test_classic_look(self):
        ctx = mk_ctx(40, inputs={"look": "Classic DOL look"})
        d = self.run_bar(ctx, mk_es(ctx), 20, up=liq(103.5, anchor=5), dup=1.75)
        self.assertFalse([o for o in d["lines"] if o["role"] == "target"])
        self.assertFalse(self.lab(d, "dolLabel"))
        bx = d["boxes"][0]
        self.assertEqual((bx["left"], bx["right"], bx["top"], bx["bottom"]), (5, 40, 103.6, 103.4))
        self.assertEqual(len([o for o in d["lines"] if o["role"] == "classicGlow"]), 5)
        self.assertEqual(self.lab(d, "classicLabel")[0]["text"],
                         "Target: PDH\nDraw Score 74/100 (nearness, not a chance) [K2·L4]\nnot a trade signal")


# =====================================================================================================================
# V1 polylines (§4.3, §9.1, §9.2, §13.5) and the end-of-run sets
# =====================================================================================================================
class TestPolylines(unittest.TestCase):
    def setUp(self):
        self.ctx = mk_ctx(40)
        self.ctx.inputs.show = {"path": True, "cone": True}               # ② toggles, OFF by default (item 5)
        self.es = mk_es(self.ctx)

    def test_off_by_default(self):
        ctx = mk_ctx(40)
        es = mk_es(ctx)
        V.events_m25(ctx, es, bar(ctx, 30), mk_bo(30))
        V.v1_m25(ctx, es, bar(ctx, 39), T.BarOutputs(i=39))
        self.assertEqual((es.m25.path, es.m25.cone), (None, None))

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
        self.assertEqual(self.es.m25.ops["v1Rebuilds"], 1)                 # R-106: always grey, no scenario branch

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
        V.events_m25(self.ctx, self.es, bar(self.ctx, 30), mk_bo(30, up=liq(103.5), dup=1.75))
        V.v1_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        V.v23_m25(self.ctx, self.es, bar(self.ctx, 39), T.BarOutputs(i=39))
        d = V.drawings_m25(self.ctx, self.es)
        self.assertIsInstance(d, T.Drawings)
        self.assertEqual(sorted(o["role"] for o in d.labels), ["dolLabel", "pathEnd"])
        self.assertEqual([o["role"] for o in d.lines], ["target"])
        self.assertEqual([o["role"] for o in d.polylines], ["path"])
        for o in d.labels:
            self.assertTrue({"x", "y", "yloc", "text", "role"} <= set(o))
        self.assertEqual(d.tables, 0)
        self.assertEqual(V.object_counts(self.es.m25), {"labels": 2, "lines": 1, "boxes": 0, "polylines": 1})

    def test_tables(self):
        for inp, want in (({}, 0), ({"display": "Detailed"}, 2), ({"display": "Debug"}, 3),
                          ({"look": "Classic DOL look"}, 1)):
            ctx = mk_ctx(5, inputs=inp)
            self.assertEqual(V.count_tables(ctx, V.init_m25(ctx)), want, inp)
        st = V.init_m25(self.ctx)
        st.dqNotOk = True
        self.assertEqual(V.count_tables(self.ctx, st), 0)                 # R-106 item 5: no chip table in Clean


# =====================================================================================================================
# Real data: the whole SUT-R engine, every provider file (NQ 1h, 2,000 bars)
# =====================================================================================================================
class TestRealCone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import refcommon as rc
        df = rc.load(("NQ", "1h"), bars=2000)
        cls.ctx = E.build_context(df, {"symbol": "NQ", "tf": "60"}, True, None, E.Registry())
        cls.ctx.inputs.show = {"path": True, "cone": True}                # ② toggles, OFF by default (item 5)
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

    def test_no_marker_or_tag_objects(self):
        self.assertLessEqual({o["role"] for o in self.res["drawings"]["labels"]}, {"dolLabel", "dolNone", "pathEnd"})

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

    def test_k4_bucket_edge(self):
        # bucket edges are operators: d = 1.75 - 3e-10 is bucket 4 ([1.75, 2.5)) under tv9, bucket 3 under raw
        for mode, want in (("tv9", 4), ("raw", 3)):
            calls = []

            def k4_half(es, outcome, b, p):
                calls.append(b)
                return 0.06

            ctx = r72_ctx(mode, overrides={"sutr_calibration": types.SimpleNamespace(k4_half=k4_half)})
            es = mk_es(ctx)
            V.events_m25(ctx, es, bar(ctx, 20), mk_bo(20, up=liq(100.0 + 2.0 * (1.75 - self.E)),
                                                          k4=True, pUp=0.64))
            self.assertEqual(calls, [want], mode)

    def test_cone_guard_a_positive(self):
        # V1 draws the cone only when A_t > 0: A = 3e-10 is 0 under tv9 (no cone), valid under raw
        for mode, drawn in (("tv9", False), ("raw", True)):
            ctx = r72_ctx(mode)
            ctx.inputs.show = {"cone": True}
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
        # d = |P - C| / A of the label's line 2 needs A > 0: under tv9 A = 3e-10 is 0 and the distance part goes
        got = {}
        for mode in ("tv9", "raw"):
            ctx = r72_ctx(mode)
            es = mk_es(ctx)
            V.events_m25(ctx, es, bar(ctx, 20), mk_bo(20, up=liq(103.5), dup=1.75, a=self.E))
            got[mode] = es.m25.disp["labels"][0]["text"].split("\n")[1]
        self.assertTrue(got["tv9"].startswith("Draw Score 74/100"))
        self.assertTrue(got["raw"].startswith(SG.fmt_num(3.5 / self.E, 1) + " ATR away [L2] · Draw Score 74/100"))


if __name__ == "__main__":
    unittest.main()
