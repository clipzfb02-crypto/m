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
import json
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
import sutr_liquidity as LQ  # noqa: E402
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
                         "1.8 ATR away [L2] · DS — (rank warms up)")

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
        # R-165 (b): the first two after the shown target and T; no ring here, so "DS —"
        self.assertEqual([o["text"] for o in self.lab(d, "targetExtraLabel")],
                         ["▲ PDH · 1.5 ATR [L2] · DS —", "▲ PDH · 2.0 ATR [L2] · DS —"])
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
# ② Show as an input (Inputs.show) and the four opt-in layers (R-106 item 5; §9.2, §13.2-§13.4, §16.3; R-111)
# =====================================================================================================================
LAYERS = {"otherTarget": True, "path": True, "cone": True, "biasTable": True}
PATH_TXT = "no-drift scenario · not a forecast"
ROLES = ("lines", "boxes", "labels", "polylines")


class TestShowInput(unittest.TestCase):
    def test_overrides(self):
        self.assertEqual(T.Inputs().show, {})
        self.assertEqual(V.show_flags(mk_ctx(5)), T.SHOW_DEFAULTS)
        self.assertEqual([k for k, v in T.SHOW_DEFAULTS.items() if v], ["dolTarget"])       # R-106 item 4
        ov = json.loads(json.dumps({"Look": "Classic DOL look", "show": LAYERS}))
        ctx = mk_ctx(5, inputs=ov)
        self.assertEqual((ctx.inputs.look, ctx.inputs.show), ("Classic DOL look", LAYERS))
        self.assertEqual(V.show_flags(ctx), {**T.SHOW_DEFAULTS, **LAYERS})
        self.assertFalse(V.show_flags(mk_ctx(5, inputs={"show": {"dolTarget": False}}))["dolTarget"])
        self.assertEqual(T.Inputs().show, {})                             # no state shared between instances

    def test_bad_overrides_raise(self):
        for bad, err in (({"othertarget": True}, KeyError), ({"cone": 1}, TypeError), ({"cone": "true"}, TypeError),
                         (["cone"], TypeError), (None, TypeError)):
            with self.assertRaises(err, msg=str(bad)):
                T.Inputs().with_overrides({"show": bad})
        ctx = mk_ctx(5)
        ctx.inputs.show = {"cones": True}                                 # assigned past the constructor
        with self.assertRaises(KeyError):
            V.show_flags(ctx)

    def test_stress_entry_reads_scenario_inputs(self):
        # run_stress_sutr.py -> run_python_ref -> apex_ref.run(candles, scenario, confirmed) reads scenario["inputs"]
        import apex_ref
        rows = [{"openTime": T0 + i * HOUR, "closeTime": T0 + (i + 1) * HOUR, "open": 100.0, "high": 101.0, "low": 99.0,
                 "close": 100.0, "volume": 10.0} for i in range(40)]
        sc = {"symbol": "NQ", "tf": "60", "inputs": {"Look": "Classic DOL look", "show": dict(LAYERS)}}
        r = apex_ref.run(rows, sc, [True] * 40)
        self.assertEqual(r["meta"]["inputs"]["show"], LAYERS)
        with self.assertRaises(KeyError):
            apex_ref.run(rows, dict(sc, inputs={"show": {"tether": True}}), [True] * 40)


class TestLayers(unittest.TestCase):
    def draw(self, inputs, up=None, dn=None, status=T.ConeStatus.PROVISIONAL, text="range provisional (n_eff 14)",
             std=True, a=2.0, style=0):
        ctx = mk_ctx(40, inputs=inputs)
        es = mk_es(ctx)
        es.m20 = F.init_m20(ctx)
        for k in es.m20.anchors:
            for j in (-2, -1, 0, 1, 2):
                es.m20.rings[(k, 1)].push(0.1 * j * k)
        bo = mk_bo(30, up=up, dn=dn, dup=1.75, a=a)
        bo.m01.stdChart = std
        bo.m20 = F.M20OutX(coneStatus=int(status), terc=1, coneTextStr=text, coneStyle=style)
        V.events_m25(ctx, es, bar(ctx, 30), bo)
        V.v1_m25(ctx, es, bar(ctx, 39), T.BarOutputs(i=39))
        V.v23_m25(ctx, es, bar(ctx, 39), T.BarOutputs(i=39))
        return V.drawings_m25(ctx, es)

    @staticmethod
    def end(d):
        return [(o["x"], o["y"], o["text"]) for o in d.labels if o["role"] == "pathEnd"]

    def roles(self, d):
        return sorted(o["role"] + (":other" if o.get("state") == "other" else "") for k in ROLES for o in getattr(d, k))

    def test_each_toggle_adds_only_its_own_objects(self):
        up, dn = liq(103.5), liq(97.0, -1, lid=2)
        for base in ({}, {"display": "Debug"}, {"look": "Classic DOL look"},
                     {"look": "Classic DOL look", "display": "Debug"}):
            d0 = self.draw(base, up, dn)
            classic = "look" in base
            for key, want in (("path", ["path", "pathEnd"]), ("cone", ["cone", "pathEnd"]),
                              ("otherTarget", [] if classic else ["target:other", "targetLabel:other"]), ("biasTable", [])):
                d = self.draw(dict(base, show={key: True}), up, dn)
                self.assertEqual(self.roles(d), sorted(self.roles(d0) + want), (base, key))
                self.assertEqual(d.tables - d0.tables, int(key == "biasTable" and not classic), (base, key))
            d = self.draw(dict(base, show=LAYERS), up, dn)
            self.assertEqual(len(self.end(d)), 1, base)                   # one end label for both layers
            self.assertEqual(len(d.polylines), 2, base)

    def test_other_side_coordinates(self):
        d = self.draw({"show": LAYERS}, liq(103.5), liq(97.0, -1, lid=2))
        o = [x for x in d.lines if x["state"] == "other"][0]
        self.assertEqual((o["x1"], o["y1"], o["x2"], o["y2"], o["side"], o["transp"], o["colour"]),
                         (5, 97.0, 50, 97.0, -1, 60, "#FF1744"))
        z = liq(97.0, -1, kind=min(T.ZONE_KINDS), lid=2)
        d = self.draw({"show": LAYERS}, liq(103.5), z)
        b = [x for x in d.boxes if x["state"] == "other"][0]
        self.assertEqual((b["left"], b["right"], b["top"], b["bottom"]), (5, 50, float(z.top), float(z.bottom)))
        self.assertEqual((b["borderTransp"], b["transp"]), (60, 92))      # R-164
        self.assertEqual(self.roles(self.draw({"show": {"otherTarget": True}}, liq(103.5))), ["dolLabel", "target"])

    def test_end_label_text(self):
        up = liq(103.5)
        S = T.ConeStatus                                                  # R-164: "[L2]" ends the cone line
        none = "not enough history for a range (needs ≈ 100 more bars)"
        for st, words, line in ((S.NORMAL, "", "80% range [L2]"),
                                (S.PROVISIONAL, "range provisional (n_eff 14)", "80% range · range provisional (n_eff 14) [L2]"),
                                (S.U0, "not regime-adjusted", "80% range · not regime-adjusted [L2]"),
                                (S.NONE, none, "80% range · " + none + " [L2]")):
            for show, want in (({"path": True}, PATH_TXT), ({"cone": True}, line),
                               ({"path": True, "cone": True}, PATH_TXT + "\n" + line)):
                d = self.draw({"show": show}, up, status=st, text=words)
                self.assertEqual(self.end(d), [(90, 100.0, want)], (st, show))
                self.assertEqual(any(p["role"] == "cone" for p in d.polylines), "cone" in show and st != S.NONE)
        self.assertEqual(self.end(self.draw({}, up)), [])

    def test_real_status_words_reach_the_label(self):
        # M20's own words, 500 pooled origins at H = 60: 10 * 60 - 500 = 100 more bars (FORECAST §3.6)
        self.assertEqual(F._text(5, NaN, 100), "not enough history for a range (needs ≈ 100 more bars)")
        self.assertEqual([F._text(1, x, None) for x in (14.0, 14.5, 24.99)],                # R-164: floored
                         [f"range provisional (n_eff {n})" for n in (14, 14, 24)])
        self.assertEqual(F._text(5, NaN, 1240), "not enough history for a range (needs ≈ 1240 more bars)")

    def test_end_label_collision(self):
        # §13.3 / R-106: DOL label > path-end label; A = 2, so closer than 1.0 in price moves the end label 10 bars;
        # R-165 (c): never in the Classic look
        for look in ("APEX", "Classic DOL look"):
            for price, side, x in ((100.75, 1, 100), (101.0, 1, 90), (103.5, 1, 90), (99.25, -1, 100), (99.0, -1, 90)):
                lv = liq(price, side)
                d = self.draw({"look": look, "show": {"path": True}}, **{"up" if side > 0 else "dn": lv})
                self.assertEqual(self.end(d), [(x if look == "APEX" else 90, 100.0, PATH_TXT)], (look, price))
                dol = [o for o in d.labels if o["role"] in ("dolLabel", "classicLabel")]
                self.assertEqual((dol[0]["x"], dol[0]["y"]), (50, price))  # the higher priority stays
        d = self.draw({"show": {"path": True, "dolTarget": False}}, liq(100.75))
        self.assertEqual(self.end(d)[0][0], 90)                           # no DOL label, nothing to give way to
        self.assertEqual(self.end(self.draw({"show": {"path": True}}, liq(100.75), a=NaN))[0][0], 90)

    def test_collisions_dol_other_end(self):
        # R-164, A = 2 (0.5 A = 1.0), C = 100: (DOL, other) -> x of the DOL, other-side and end label
        for dol, oth, want in ((103.5, 97.0, (50, 50, 90)),               # none
                               (100.5, 99.75, (50, 60, 100)),             # DOL/other, DOL/end, other/end: one shift each
                               (100.75, 99.5, (50, 50, 100)),             # DOL/end and other/end
                               (100.75, 97.0, (50, 50, 100)),             # DOL/end only
                               (103.5, 99.25, (50, 50, 100)),             # other/end only
                               (103.5, 102.75, (50, 60, 90)),             # DOL/other only (prices only)
                               (101.0, 100.0, (50, 50, 100)),             # DOL/other exactly 0.5 A apart: no shift
                               (101.0, 99.0, (50, 50, 90))):              # both exactly 0.5 A from C: no shift
            d = self.draw({"show": LAYERS}, liq(dol), liq(oth, -1, lid=2))
            x = {o["role"]: o["x"] for o in d.labels}
            self.assertEqual((x["dolLabel"], x["targetLabel"], x["pathEnd"]), want, (dol, oth))
        d = self.draw({"show": LAYERS}, liq(100.5), liq(99.75, -1, lid=2), a=NaN)            # A na counts as 0
        self.assertEqual([(o["role"], o["x"]) for o in d.labels], [("dolLabel", 50), ("targetLabel", 50), ("pathEnd", 90)])
        d = self.draw({"look": "Classic DOL look", "show": LAYERS}, liq(103.5), liq(99.5, -1, lid=2))
        self.assertEqual(self.end(d)[0][0], 90)                           # Classic draws no other side to give way to

    def test_other_side_label(self):
        lab = lambda d: [(o["y"], o["text"]) for o in d.labels if o["role"] == "targetLabel"]  # noqa: E731
        up, dn = liq(103.5), liq(97.0, -1, lid=2)
        self.assertEqual(lab(self.draw({"show": LAYERS}, up, dn)), [(97.0, "other side ▼ PDL\n1.5 ATR away [L2]")])
        ctx = mk_ctx(40, inputs={"show": {"otherTarget": True}})
        es, bo = mk_es(ctx), mk_bo(30, up=up, dn=dn)
        bo.m17.classicSide, bo.m17.classicTarget = -1, dn                 # the shown DOL is below
        V.events_m25(ctx, es, bar(ctx, 30), bo)
        self.assertEqual([o["text"] for o in es.m25.disp["labels"] if o["role"] == "targetLabel"],
                         ["other side ▲ PDH\n1.8 ATR away [L2]"])
        self.assertEqual(lab(self.draw({"show": LAYERS}, up, dn, a=NaN)), [(97.0, "other side ▼ PDL")])

    def test_ranked_list_leaves_out_each_sides_best(self):
        up, dn, dn2 = liq(103.5), liq(97.0, -1, lid=2), liq(96.0, -1, lid=3)
        for show in ({}, {"otherTarget": True}):
            ctx = mk_ctx(40, inputs={"display": "Detailed", "show": show})
            es = mk_es(ctx)
            es.m04.lqPool += [up, dn, dn2]
            V.events_m25(ctx, es, bar(ctx, 30), mk_bo(30, up=up, dn=dn, ranks={1: [up.key()], -1: [dn.key(), dn2.key()]}))
            self.assertEqual([o["text"] for o in es.m25.disp["labels"] if o["role"] == "targetExtraLabel"],
                             ["▼ PDL · 2.0 ATR [L2] · DS —"])

    def test_ranked_list_r165(self):
        # R-165 (b): from the print bar to x0 + 20, label at x0 + 20, DS = the target's own prior on the ring (R-146)
        T1, a, b, c = (liq(p, lid=k, anchor=k) for k, p in ((1, 101.0), (2, 102.0), (3, 104.0), (4, 106.0)))
        ctx = mk_ctx(40, inputs={"display": "Detailed"})
        etas = {}
        for x in (T1, a, b, c):
            x.dAtr = abs(x.price - 100.0) / 2.0
            p = K.f_pPrior(ctx, x.dAtr, 0.0, 60)[0]
            etas[x.id] = math.log(p / (1.0 - p))
        ring = sorted([etas[3] - 0.1] * 20 + [(etas[2] + etas[3]) / 2] * 50 + [etas[2] + 0.1] * 30)
        self.assertGreater(etas[2], etas[3])

        def run(order, best, shown=None, warm=True, hit=()):
            es = mk_es(ctx)
            es.m17 = K.init_m17(ctx)
            es.m17.dsSorted = list(ring)
            es.m17.dolHit = {x.key() for x in hit}
            es.m04.lqPool += [T1, a, b, c]
            bo = mk_bo(30, up=best, ranks={1: [x.key() for x in order], -1: []})
            bo.m01.warm = warm
            if shown is not None:
                bo.m17.classicTarget = shown
            V.events_m25(ctx, es, bar(ctx, 30), bo)
            d = es.m25.disp
            return ([(o["x1"], o["y1"], o["x2"], o["y2"]) for o in d["lines"] if o["role"] == "targetExtra"],
                    [(o["x"], o["y"], o["text"]) for o in d["labels"] if o["role"] == "targetExtraLabel"])

        la = (50, 102.0, "▲ PDH · 1.0 ATR [L2] · DS 70 [K2·L4]")
        lb = (50, 104.0, "▲ PDH · 2.0 ATR [L2] · DS 20 [K2·L4]")
        want = ([(2, 102.0, 50, 102.0), (3, 104.0, 50, 104.0)], [la, lb])
        self.assertEqual(run([T1, a, b, c], T1), want)
        self.assertEqual(run([a, T1, b, c], T1), want)                    # a retained T that is not first (R-23)
        self.assertEqual(run([a, b, c, T1], T1), want)                    # ... or beyond the third place
        lc = (50, 106.0, "▲ PDH · 3.0 ATR [L2] · DS 0 [K2·L4]")
        l3 = (4, 106.0, 50, 106.0)
        self.assertEqual(run([T1, a, b, c], T1, shown=a), ([want[0][1], l3], [lb, lc]))     # the shown one: refilled
        self.assertEqual(run([T1, a, b, c], T1, hit=[a]), ([want[0][1], l3], [lb, lc]))     # traded through: never
        self.assertEqual(run([T1, a, b, c], T1, shown=b, hit=[a, T1]), ([l3], [lc]))
        self.assertEqual([x[2] for x in run([T1, a, b, c], T1, warm=False)[1]],
                         ["▲ PDH · 1.0 ATR [L2] · DS —", "▲ PDH · 2.0 ATR [L2] · DS —"])

    def test_no_target(self):
        for look in ("APEX", "Classic DOL look"):
            d = self.draw({"look": look, "show": LAYERS})
            self.assertEqual(self.roles(d), ["cone", "dolNone", "path", "pathEnd"], look)
            self.assertEqual(d.tables, 1)

    def test_classic_ifvg_boxes_r165(self):
        # R-165 (f): the 3 newest inversions, from the original gap's confirmation bar to x0 + 20; Classic only
        def z(inv, gap, d, top, bot):
            return types.SimpleNamespace(confBar=inv, gapBar=gap, dir=d, top=top, bottom=bot)
        zs = [z(20, 13, 1, 90.0, 89.0), z(21, 7, -1, 110.0, 108.0), z(22, 9, 1, 95.0, 93.0), z(23, 12, -1, 120.0, 119.0)]
        want = [(7, 50, 110.0, 108.0, -1, "#E63C3C", 50, 75), (9, 50, 95.0, 93.0, 1, "#00B478", 50, 75),
                (12, 50, 120.0, 119.0, -1, "#E63C3C", 50, 75)]

        def run(i, up=None, std=True, x=zs, **inputs):
            ctx = mk_ctx(40, inputs=inputs)
            es, bo = mk_es(ctx), mk_bo(i, up=up)
            es.m07 = types.SimpleNamespace(imIfvg=list(x))
            bo.m01.stdChart = std
            V.events_m25(ctx, es, bar(ctx, i), bo)
            return [tuple(o[k] for k in ("left", "right", "top", "bottom", "side", "colour", "borderTransp", "transp"))
                    for o in es.m25.disp["boxes"] if o["role"] == "ifvgBox"]

        look = "Classic DOL look"
        self.assertEqual(run(30, liq(103.5), look=look), want)
        self.assertEqual(run(30, None, look=look), want)                  # also without a target
        self.assertEqual(run(30, liq(103.5), look=look, show={"dolTarget": False}), want)
        self.assertEqual(run(30, liq(103.5), look=look, x=zs[:2]), [(13, 50, 90.0, 89.0, 1, "#00B478", 50, 75), want[0]])
        self.assertEqual(run(30, liq(103.5)), [])                         # the APEX look has its own toggle
        self.assertEqual(run(30, liq(103.5), look=look, std=False), [])   # R-111: only the notice

    def test_classic_ifvg_merged_by_m07(self):
        # bearish gaps (confirmed at bars 15, 5, 2, 17, 18) closed through at 20, 25, 21, 26, 27; the second overlaps
        # the first: one record over the union from bar 5 on, still the oldest, so 3 newer inversions push it out
        ctx = mk_ctx(40, inputs={"look": "Classic DOL look"})
        es = mk_es(ctx)
        es.m07 = LQ.init_m07(ctx)

        def inv(i, conf, top, bot):
            g = LQ.ZoneX(kind=T.KD_FVG_DN, dir=-1, top=top, bottom=bot, oTop=top, oBot=bot, formT=T0 + i, confT=T0 + i,
                         confBar=conf, tfSec=3600, ce=(top + bot) / 2, formAtr=2.0, mitig=0, nMerged=1, isIfvg=False,
                         liqKey=None)
            LQ._invert(es.m07, g, bar(ctx, i), LQ.M07OutX())

        def boxes():
            V.events_m25(ctx, es, bar(ctx, 30), mk_bo(30))
            return [(o["left"], o["top"], o["bottom"], o["side"]) for o in es.m25.disp["boxes"]]

        inv(20, 15, 99.0, 98.0)
        self.assertEqual(boxes(), [(15, 99.0, 98.0, 1)])
        inv(21, 2, 90.0, 89.0)
        inv(25, 5, 98.5, 97.0)
        self.assertEqual(boxes(), [(5, 99.0, 97.0, 1), (2, 90.0, 89.0, 1)])
        inv(26, 17, 88.0, 87.0)
        inv(27, 18, 86.0, 85.0)
        self.assertEqual(boxes(), [(2, 90.0, 89.0, 1), (17, 88.0, 87.0, 1), (18, 86.0, 85.0, 1)])

    def test_non_standard_chart(self):
        for look in ("APEX", "Classic DOL look"):
            for display in ("Clean", "Debug"):
                d = self.draw({"look": look, "display": display, "show": LAYERS}, liq(103.5), liq(97.0, -1, lid=2),
                              std=False)
                self.assertEqual(self.roles(d), ["nonStandard"], (look, display))

    def test_u0_outline(self):
        # FORECAST §3.6: U0 drawn as PROVISIONAL (dashed) or NORMAL (no outline) on the pooled n_eff
        for style, want in ((1, "none"), (2, "dashed")):
            d = self.draw({"show": {"cone": True}}, status=T.ConeStatus.U0, text="not regime-adjusted", style=style)
            self.assertEqual([p["outline"] for p in d.polylines], [want])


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
