"""Unit tests for sutr_forecast.py (SUT-R M20 Forecast Engine; README rule 1). stdlib unittest, run with python -I:

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_sutr_forecast.py

Hand-computed fixtures on synthetic bars (the ARCH / MATH section each assertion checks is named in the test), edge
cases (warm-up / g na, HOLE skips and coverage discards, the tau stride across a time gap, caps per TF / class / H,
"Range needed"), and the cross-check of the ADAPTED per-bar loop against ref_s11_cone.run_cone on real NQ 1h (H = 20,
6,000 bars across both 2025-26 DST changes; H = 60, 2,500 bars under the CME cap) and ES 5m windows with the same
inputs: every output bit-identical on every engine bar. No pre-registered statistic is computed.
"""
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ref_s11_cone as S11  # noqa: E402
import ref_s9_vol as s9  # noqa: E402
import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_forecast as F  # noqa: E402
import sutr_types as T  # noqa: E402

NaN = float("nan")
HOUR = 3_600_000
T0 = 1_767_571_200_000          # 2026-01-05 00:00 UTC (a Monday)


def synth(n, tf="60", sym="NQ", inputs=None, close=None, times=None, info=None):
    step = int(tf) * 60_000
    t = np.asarray(times if times is not None else T0 + step * np.arange(n), dtype=np.int64)
    c = np.asarray(close if close is not None else 100.0 + 0.5 * np.arange(n), dtype=float)
    df = pd.DataFrame({"time": t, "open": c, "high": c + 0.25, "low": c - 0.25, "close": c,
                       "volume": np.ones(n)})
    sc = {"symbol": sym, "tf": tf}
    if info:
        sc["symbol_info"] = info
    return E.build_context(df, sc, True, inputs or {})


def bo_of(i, atr=1.0, g=0, share=0.0, qreg=1.0):
    return T.BarOutputs(i=i, m01=T.M01Out(warm=True, integInH=share > 0, integShareH=share),
                        m02=T.M02Out(tr=atr, atr14=atr, atr100=atr, atrE=atr, lvr=0.0, uBl=atr, tickVal=5.0,
                                     assetClass=1, tfGroupLe15=False),
                        m09=T.M09Out(g=g), m16=T.M16Out(qReg=qreg))


def run(ctx, terc, hole=None, atr=None, share=None, qreg=None, engine=None, upto=None):
    """Drive init_m20 / step_m20 bar by bar (the engine's E12 call on engine bars); returns {bar: M20OutX}."""
    n = ctx.n
    A = np.full(n, 1.0) if atr is None else np.asarray(atr, float)
    ctx.series["atr14"] = A
    ctx.series["holeBar"] = np.zeros(n) if hole is None else np.asarray(hole, float)
    if terc is not None:
        ctx.series[F.TERC_SERIES] = np.asarray(terc, float)
    es = T.EngineState()
    es.m20 = F.init_m20(ctx)
    outs = {}
    for i in range(n if upto is None else upto):
        if engine is not None and not engine[i]:
            continue
        g = None if terc is None or terc[i] != terc[i] else int(terc[i])
        b = bo_of(i, float(A[i]), g, 0.0 if share is None else float(share[i]),
                  1.0 if qreg is None else float(qreg[i]))
        outs[i] = F.step_m20(ctx, es, T.BarView(ctx, i), b)
    return es, outs


class TestConstants(unittest.TestCase):
    def test_anchors_and_constants(self):
        """F-37 anchors (Pine math.round), W_g = 33 H, S = max(1, round(H/12)), N_cov = ceil(25 H / S)."""
        ctx = synth(10, inputs={"style": "Custom", "horizon": "5"})
        st = F.init_m20(ctx)
        self.assertEqual(st.anchors, (1, 2, 3, 4, 5))
        self.assertEqual((st.W_g, st.S, st.N_cov), (165, 1, 125))
        ctx = synth(10, inputs={"horizon": "60"})
        st = F.init_m20(ctx)
        self.assertEqual(st.anchors, (1, 3, 10, 20, 30, 40, 50, 60))
        self.assertEqual((st.W_g, st.S, st.N_cov), (1980, 5, 300))
        self.assertAlmostEqual(st.emc, 0.42156 * math.sqrt(60), 15)
        self.assertEqual(len(st.rings), 24)
        self.assertTrue(st.rings[(60, 2)].mirrorOn)
        self.assertFalse(st.rings[(50, 2)].mirrorOn)
        ctx = synth(10, inputs={"horizon": "20"})      # round(20/12) = round(1.667) = 2; round(10/3) = 3
        st = F.init_m20(ctx)
        self.assertEqual(st.anchors, (1, 3, 7, 10, 13, 17, 20))
        self.assertEqual((st.S, st.N_cov), (2, 250))

    def test_caps(self):
        """ARCH §6.3 caps; SPEC_RECONCILIATION: CME cap on EQIDX/ENERGY 5m-1h at H >= 40; 15m-30m cap wins."""
        cases = [("NQ", "60", {}, None, F.S11.CAP_CME), ("ES", "5", {}, None, F.S11.CAP_CME),
                 ("CL", "60", {}, None, F.S11.CAP_CME), ("NQ", "60", {"horizon": "20"}, None, F.S11.CAP_NONE),
                 ("NQ", "60", {"horizon": "40"}, None, F.S11.CAP_CME),
                 ("NQ", "15", {"horizon": "40"}, None, F.S11.CAP_15_30),
                 ("BTC", "15", {"horizon": "40"}, None, F.S11.CAP_15_30),
                 ("NQ", "15", {}, None, F.S11.CAP_NONE),          # Auto H = 20 on 15m: not > 20
                 ("NQ", "240", {}, None, F.S11.CAP_NONE), ("GC", "60", {}, None, F.S11.CAP_NONE),
                 ("BTC", "60", {}, None, F.S11.CAP_NONE),
                 ("CL", "60", {}, {"type": "stock", "prefix": "NYSE"}, F.S11.CAP_NONE)]   # R-22: stock CL is OTHER
        for sym, tf, inp, info, want in cases:
            ctx = synth(5, tf=tf, sym=sym, inputs=inp, info=info)
            self.assertEqual(F.init_m20(ctx).cap, want, (sym, tf, inp, info))


class TestSyntheticH5(unittest.TestCase):
    """Custom H = 5 on 1h bars, C_t = 100 + 0.5 t, A = 1, tercile 0 everywhere: every z at k = 5 is 2.5 exactly."""

    @classmethod
    def setUpClass(cls):
        cls.ctx = synth(700, inputs={"style": "Custom", "horizon": "5"})
        cls.es, cls.o = run(cls.ctx, np.zeros(700))

    def test_ring_sizes_and_quantiles(self):
        """ARCH §9.2: push until 33 H = 165, then overwrite the oldest; F-38 Hazen of a constant ring."""
        o = self.o
        self.assertEqual(o[4].nH, (0, 0, 0))
        self.assertEqual(o[5].nH, (1, 0, 0))
        self.assertEqual(o[100].nH, (96, 0, 0))
        self.assertEqual(o[300].nH, (165, 0, 0))
        self.assertEqual(o[300].appended, 5)
        self.assertEqual(o[2].appended, 2)              # k = 1, 2 only (s >= 0)
        self.assertEqual((o[300].q10T, o[300].q50T, o[300].q90T), (2.5, 2.5, 2.5))
        self.assertEqual(o[300].M_Hg, 2.5)
        self.assertEqual(self.es.m20.counts["evicted"], sum(535 - k for k in range(1, 6)))  # full at t = k + 164

    def test_status_thresholds(self):
        """F-40: n_T = t - 4; PROVISIONAL at n_T >= 10 H = 50 (t = 54), NORMAL at 25 H = 125 (t = 129); NONE before,
        with noneWait = 10 H - pooled (AF-4) and N7's 3 (10 H - n_T)."""
        o = self.o
        self.assertEqual(o[53].coneStatus, int(T.ConeStatus.NONE))
        self.assertEqual(o[53].coneText, 5)
        self.assertEqual(o[53].needBarsPooled, 1)
        self.assertEqual(o[53].needBarsTercile, 3)
        self.assertIn("needs", o[53].coneTextStr)
        self.assertEqual(o[54].coneStatus, int(T.ConeStatus.PROVISIONAL))
        self.assertEqual((o[54].coneText, o[54].coneStyle), (1, 2))
        self.assertIsNone(o[54].needBarsTercile)
        self.assertIsNone(o[54].needBarsPooled)
        self.assertEqual(o[128].coneStatus, int(T.ConeStatus.PROVISIONAL))
        self.assertEqual(o[129].coneStatus, int(T.ConeStatus.NORMAL))
        self.assertEqual((o[129].coneText, o[129].coneStyle), (0, 1))
        self.assertTrue(o[129].rangeOk and o[54].rangeOk and not o[53].rangeOk)

    def test_range_and_em(self):
        """§9.3 range = C + A band (NONE na); EM_H = A M_{H,g} once n_T >= 10 H, else A 0.42156 sqrt(H) (R-37)."""
        o, c = self.o, self.ctx.close
        self.assertTrue(math.isnan(o[53].rangeQ10) and math.isnan(o[53].q10H))
        self.assertEqual(o[54].rangeQ10, c[54] + 2.5)
        self.assertEqual(o[54].rangeQ90, c[54] + 2.5)
        self.assertTrue(o[53].emFallback)
        self.assertEqual(o[53].EM_H, 1.0 * (0.42156 * math.sqrt(5)))
        self.assertFalse(o[54].emFallback)
        self.assertEqual(o[54].EM_H, 2.5)

    def test_coverage_and_fqs(self):
        """F-42: origins every S = 1 tau from bar 513 with status NORMAL/PROVISIONAL, scored at t0 + H (z = 2.5 inside
        [2.5, 2.5]); covHat na until n_eff,cov = n S / H >= 25 (n = 125 = N_cov, at bar 642). F-43 FQS."""
        o = self.o
        self.assertFalse(o[512].covOrigin)
        self.assertTrue(o[513].covOrigin)
        self.assertEqual(o[517].covN, 0)
        self.assertEqual((o[518].covN, o[518].covScored), (1, 1))
        self.assertEqual(o[518].covHatRaw, 1.0)
        self.assertTrue(math.isnan(o[641].covHat))
        self.assertEqual((o[642].covN, o[642].covHat, o[642].covNeff), (125, 1.0, 25.0))
        self.assertEqual(o[699].covN, 125)                # the ring keeps the last N_cov
        self.assertEqual(o[699].covIn, 125)
        # before any score: c_s = 0.80, Q_cov = 1; Q_n = min(1, 33/25) = 1 -> FQS = 100 Q_data Q_reg
        self.assertEqual((o[517].qCov, o[517].qN, o[517].fqs), (1.0, 1.0, 100.0))
        # n_eff,cov = 25, c-hat = 1: c_s = (25 + 20)/50 = 0.9 -> Q_cov = 1 - 0.1/0.1 = 0 (to rounding)
        self.assertAlmostEqual(o[642].cS, 0.9, 15)
        self.assertAlmostEqual(o[642].qCov, 0.0, 12)
        self.assertAlmostEqual(o[642].fqs, 0.0, 9)
        lo, hi = o[642].covLo, o[642].covHi
        self.assertTrue(lo < 1.0 and abs(hi - 1.0) < 1e-12)


class TestEdges(unittest.TestCase):
    def test_hole_skip_and_discard(self):
        """ARCH §9.2: a HOLE on s+1..t skips the k-window (GAP windows are kept); F-42: an origin with a HOLE on
        bar0+1..bar0+H is discarded."""
        n = 700
        hole = np.zeros(n)
        hole[200] = 1.0
        hole[600] = 1.0
        ctx = synth(n, inputs={"style": "Custom", "horizon": "5"})
        es, o = run(ctx, np.zeros(n), hole=hole)
        self.assertEqual([o[t].appended for t in range(199, 206)], [5, 0, 1, 2, 3, 4, 5])
        self.assertEqual(es.m20.counts["skipHole"], 2 * 15)
        self.assertEqual(o[603].covDiscard, 4)            # origins 595..599 resolve (discarded) on 600..604
        self.assertEqual(o[604].covDiscard, 5)
        self.assertEqual(o[605].covDiscard, 5)            # origin 600 (bars 601..605) is scored on 605
        self.assertEqual(o[604].covN, o[599].covN)
        self.assertEqual(o[605].covN, o[599].covN + 1)

    def test_g_na_warmup(self):
        """MATH AI-6 / R-38: while g is na nothing is appended, the status is NONE, FQS na, EM the fallback."""
        n = 120
        terc = np.zeros(n)
        terc[:40] = np.nan
        ctx = synth(n, inputs={"style": "Custom", "horizon": "5"})
        es, o = run(ctx, terc)
        self.assertEqual(o[30].coneStatus, int(T.ConeStatus.NONE))
        self.assertIsNone(o[30].terc)
        self.assertTrue(math.isnan(o[30].fqs) and math.isnan(o[30].qN) and math.isnan(o[30].nEffH))
        self.assertTrue(o[30].emFallback)
        self.assertEqual(o[30].EM_H, 0.42156 * math.sqrt(5))
        self.assertEqual(o[30].nH, (0, 0, 0))
        self.assertEqual(o[44].nH, (0, 0, 0))             # s = t - 5 >= 40 first at t = 45
        self.assertEqual(o[45].nH, (1, 0, 0))
        self.assertGreater(es.m20.counts["skipG"], 0)

    def test_u0_pooled_band(self):
        """ARCH §6.3 U0 and R-36: the current tercile's ring < 10 H while the pooled count >= 10 H: the band is the
        Hazen of the merged three k = H mirrors; text 4; EM fallback (n_T < 10 H)."""
        n = 320
        terc = np.ones(n)
        terc[300:] = 0.0
        ctx = synth(n, inputs={"style": "Custom", "horizon": "5"})
        es, o = run(ctx, terc)
        x = o[302]
        self.assertEqual(x.nH, (0, 165, 0))
        self.assertEqual(x.coneStatus, int(T.ConeStatus.U0))
        self.assertEqual((x.coneText, x.coneStyle), (4, 1))   # pooled >= 25 H and no cap: solid
        self.assertEqual(x.needBarsTercile, 150)
        self.assertEqual((x.q10H, x.q90H), (2.5, 2.5))
        self.assertTrue(math.isnan(x.q10T))
        self.assertEqual(x.rangeQ90, ctx.close[302] + 2.5)
        self.assertTrue(x.emFallback)
        self.assertFalse(x.rangeOk)                        # R-47: U0 fails N7
        self.assertEqual(o[305].nH, (1, 165, 0))           # s = 300 is the first origin in tercile 0

    def test_tau_stride_across_gap(self):
        """FORECAST §4.1: origins are tau-keyed (tau = floor(time / tf)), not bar-keyed: after a one-bar time gap the
        origins move to the other bar parity (S = 2 at H = 20)."""
        n = 800
        times = T0 + HOUR * np.arange(n)
        times[600:] += HOUR
        ctx = synth(n, inputs={"horizon": "20"}, times=times)
        es, o = run(ctx, np.zeros(n))
        tau = times // HOUR
        for t in range(513, n):
            self.assertEqual(o[t].covOrigin, bool(tau[t] % 2 == 0), t)
        self.assertTrue(o[598].covOrigin and o[601].covOrigin and not o[600].covOrigin)

    def test_cap_keeps_provisional_and_range_needed(self):
        """ARCH §6.3 CME cap: NQ 1h H = 60 stays PROVISIONAL at n_eff >= 25 (text 3); 'Range needed = Full' then
        refuses it (AF-5); BTC 1h H = 60 reaches NORMAL (text 0)."""
        n = 1600
        for sym, want_st, want_txt in (("NQ", T.ConeStatus.PROVISIONAL, 3), ("BTC", T.ConeStatus.NORMAL, 0)):
            for need, ok in (("Provisional allowed", True), ("Full", want_st == T.ConeStatus.NORMAL)):
                ctx = synth(n, sym=sym, inputs={"rangeNeeded": need})
                es, o = run(ctx, np.zeros(n))
                x = o[n - 1]
                self.assertEqual(x.nH[0], n - 60)
                self.assertEqual(x.coneStatusRaw, int(T.ConeStatus.NORMAL))
                self.assertEqual((x.coneStatus, x.coneText, x.rangeOk), (int(want_st), want_txt, ok), (sym, need))

    def test_series_fallback_and_mismatch(self):
        """AF-1: without M09's series M20 reads the engine-bar g history (non-engine bars na) and counts it."""
        n = 80
        ctx = synth(n, inputs={"style": "Custom", "horizon": "5"})
        ctx.series["atr14"] = np.ones(n)
        ctx.series["holeBar"] = np.zeros(n)
        es = T.EngineState()
        es.m20 = F.init_m20(ctx)
        for i in range(n):
            if i == 50:
                continue                                   # a non-engine bar
            F.step_m20(ctx, es, T.BarView(ctx, i), bo_of(i, g=0))
        self.assertGreater(es.m20.counts["fallbackG"], 0)
        self.assertEqual(es.m20.counts["skipG"], 5)        # s = 50 read na for k = 1..5
        with self.assertRaises(ValueError):
            F.step_m20(ctx, es, T.BarView(ctx, 10), bo_of(10))

    def test_missing_inputs(self):
        ctx = synth(10, inputs={"style": "Custom", "horizon": "5"})
        es = T.EngineState()
        es.m20 = F.init_m20(ctx)
        with self.assertRaises(RuntimeError):
            F.step_m20(ctx, es, T.BarView(ctx, 0), bo_of(0))   # no holeBar / atr14 series
        with self.assertRaises(TypeError):
            F.step_m20(ctx, T.EngineState(), T.BarView(ctx, 0), bo_of(0))

    def test_cone_q(self):
        """BUILD_PLAN S11 coneQ: the other anchors sorted on demand, the k = H ring from its mirror."""
        ctx = synth(200, inputs={"style": "Custom", "horizon": "5"})
        es, o = run(ctx, np.zeros(200))
        self.assertEqual(F.cone_q(es.m20, 3, 0, 50.0), 1.5)
        self.assertEqual(F.cone_q(es.m20, 5, 0, 90.0), 2.5)
        self.assertTrue(math.isnan(F.cone_q(es.m20, 5, 2, 50.0)))


def ref_crosscheck(test, sym, tf_lbl, tf_min, bars, H, skip=None):
    """Same inputs to ref_s11_cone.run_cone and to step_m20 bar by bar; every output on every engine bar must be
    bit-identical (the per-bar loop is ADAPTED from run_cone)."""
    df = rc.load((sym, tf_lbl), bars=bars, skip=skip)
    inp = S11.build_inputs(df, tf_min, sym, {"H": H})
    cols, _ = S11.run_cone(inp["close"], inp["atr14"], inp["terc"], inp["hole"], inp["engine"], inp["tau"], H,
                           tf_min, {"H": H}, gap=inp["gap"], asset_class=S11._symbol_class(sym))
    ctx = E.build_context(df, {"symbol": sym, "tf": str(tf_min)}, True, {"horizon": str(H)})
    test.assertEqual(ctx.H, H)
    n = ctx.n
    integ = (np.asarray(inp["hole"], bool) | np.asarray(inp["gap"], bool)).astype(np.int64)
    intc = np.concatenate([[0], np.cumsum(integ)])
    share = np.array([(intc[t + 1] - intc[max(0, t - H + 1)]) / H for t in range(n)])
    qreg = s9.q_reg(s9.tercile_age(inp["terc"]), H)
    es, o = run(ctx, inp["terc"], hole=inp["hole"].astype(float), atr=inp["atr14"], share=share, qreg=qreg,
                engine=inp["engine"])
    pairs = [("q10T", "q10H"), ("q50T", "q50H"), ("q90T", "q90H"), ("q10H", "bandQ10H"), ("q50H", "bandQ50H"),
             ("q90H", "bandQ90H"), ("rangeQ10", "rangeQ10"), ("rangeQ90", "rangeQ90"), ("coneStatus", "coneStatus"),
             ("coneStatusRaw", "coneStatusRaw"), ("coneCap", "coneCap"), ("coneStyle", "coneStyle"),
             ("coneText", "coneText"), ("nEffH", "nEffH"), ("nEffPooled", "nEffPool"), ("EM_H", "EM_H"),
             ("emFallback", "emModel"), ("M_Hg", "M_Hg"), ("covHat", "covHat"), ("covHatRaw", "covHatRaw"),
             ("covNeff", "covNeff"), ("covN", "covN"), ("covIn", "covIn"), ("covBelowN", "covBelowN"),
             ("covAboveN", "covAboveN"), ("covPending", "covPending"), ("covDiscard", "covDiscard"),
             ("covOrigin", "covOrigin"), ("covScored", "covScored"), ("covLo", "covLo"), ("covHi", "covHi"),
             ("qN", "qN"), ("qCov", "qCov"), ("qData", "qData"), ("qReg", "qReg"), ("fqs", "fqs"),
             ("needBarsTercile", "n7Wait"), ("needBarsPooled", "noneWait")]
    bad = {}
    for t, x in o.items():
        for mine, ref in pairs:
            a = getattr(x, mine)
            a = NaN if a is None else float(a)
            b = float(cols[ref][t])
            if not ((a != a and b != b) or a == b):
                bad.setdefault(mine, (t, a, b))
    test.assertEqual(bad, {})
    seen = {int(x.coneStatus) for x in o.values()}
    return o, seen, len(o)


class TestRefCrossCheck(unittest.TestCase):
    """ARCH §4.2 E12 per bar vs ref_s11_cone.run_cone (whole run) on real windows, same inputs (README rule 2)."""

    def test_nq_1h_h20_dst(self):
        o, seen, n_eng = ref_crosscheck(self, "NQ", "1h", 60, 6000, 20)
        self.assertEqual(seen, {0, 1, 2, 3})               # NONE, U0, PROVISIONAL and NORMAL all reached
        self.assertTrue(any(x.covOrigin for x in o.values()))
        self.assertTrue(any(x.covHat == x.covHat for x in o.values()))
        self.assertGreater(n_eng, 5900)

    def test_nq_1h_h60_cme_cap(self):
        o, seen, _ = ref_crosscheck(self, "NQ", "1h", 60, 2500, 60)
        self.assertNotIn(int(T.ConeStatus.NORMAL), seen)
        self.assertTrue(all(x.coneCap == F.S11.CAP_CME for x in o.values()))

    def test_es_5m_h60(self):
        o, seen, n_eng = ref_crosscheck(self, "ES", "5m", 5, 3000, 60)
        self.assertIn(int(T.ConeStatus.NONE), seen)
        self.assertGreater(n_eng, 2900)


def _hz(x, p):
    """Verifier route: numpy's Hazen percentile (Hyndman-Fan type 5), not ref_s11."""
    return float(np.percentile(np.asarray(x, float), p, method="hazen")) if len(x) else NaN


def _own_rings(C, A, terc, hole, anchors, W, upto):
    """Verifier route for ARCH §9.2: per bar t <= upto, the k = max(anchors) ring contents {g: [z]} after t's appends
    (skip A_s na / <= 0, g_s na, a HOLE in (s, t]; FIFO at W = 33 H). Returns a list indexed by bar."""
    rings, out = {}, []
    H = max(anchors)
    for t in range(upto + 1):
        for k in anchors:
            s = t - k
            if s < 0 or not (A[s] > 0) or terc[s] != terc[s] or any(hole[s + 1: t + 1]):
                continue
            r = rings.setdefault((k, int(terc[s])), [])
            r.append((C[t] - C[s]) / A[s])
            if len(r) > W:
                r.pop(0)
        out.append({g: list(rings.get((H, g), [])) for g in range(3)})
    return out


class TestVerifierHandCases(unittest.TestCase):
    """Independent verification (2026-12-11; notes/forecast_risk.md "Verification"): expected values from ARCH §9.2-9.3,
    MATH F-37..F-43 (EX-13, EX-22) and FORECAST FI-13 with numpy's Hazen percentile and the verifier's own rings.
    numpy interpolates as x_i + f (x_i+1 - x_i), F-38 as x_i (1 - f) + x_i+1 f: the two agree to the last bit or two,
    so interpolated values compare at 1e-12 relative."""

    def near(self, got, want, msg=None):
        for g, w in zip(np.atleast_1d(got), np.atleast_1d(want)):
            self.assertLessEqual(abs(g - w), 1e-12 * max(1.0, abs(w)), msg)

    def test_ex13_shuffled(self):
        """EX-13's eleven z (in time order shuffled) as the k = H ring at Custom H 5: q10 -2.56, q50 0.20, q90 3.28,
        median |z| 1.40; NONE (11 < 10 H): band na, needs 39 pooled / 117 tercile bars, EM_H = 0.42156 sqrt(5) A."""
        zs = [1.1, -3.1, 2.8, -0.3, 4.0, -1.4, 0.2, -2.2, 1.9, -0.9, 0.6]
        C = [100.0] * 5
        for t in range(5, 16):
            C.append(C[t - 5] + zs[t - 5])
        _, o = run(synth(16, inputs={"style": "Custom", "horizon": "5"}, close=C), np.zeros(16))
        x = o[15]
        self.assertEqual(x.nH, (11, 0, 0))
        self.assertEqual([round(v, 10) for v in (x.q10T, x.q50T, x.q90T, x.M_Hg)], [-2.56, 0.2, 3.28, 1.4])
        self.assertEqual(x.coneStatus, int(T.ConeStatus.NONE))
        self.assertTrue(math.isnan(x.q10H) and math.isnan(x.rangeQ10) and math.isnan(x.rangeQ90))
        self.assertEqual((x.needBarsPooled, x.needBarsTercile), (39, 117))
        self.assertEqual((x.EM_H, x.emFallback), (0.42156 * math.sqrt(5), True))

    def test_rings_status_coverage_fqs_own_route(self):
        """Non-linear closes, varying A, one HOLE at bar 600 (Custom H 5, tercile 0): k = H readouts and status at
        the 10 H / 25 H thresholds, the 33 H cap, then F-42 coverage (origins from bar 513, S = 1, HOLE discards 5,
        ring 125, Wilson on n_eff with z = 1.959964) and F-43 FQS on the last bar."""
        n = 700
        tt = np.arange(n)
        C = 100.0 + 3.0 * np.sin(0.7 * tt) + 0.1 * tt
        A = 1.0 + 0.5 * np.cos(0.3 * tt) ** 2
        terc, hole = np.zeros(n), np.zeros(n)
        hole[600] = 1
        _, o = run(synth(n, inputs={"style": "Custom", "horizon": "5"}, close=C), terc, hole=hole, atr=A)
        own = _own_rings(C, A, terc, hole, (1, 2, 3, 4, 5), 165, n - 1)
        for b, want in ((53, T.ConeStatus.NONE), (54, T.ConeStatus.PROVISIONAL), (128, T.ConeStatus.PROVISIONAL),
                        (129, T.ConeStatus.NORMAL), (400, T.ConeStatus.NORMAL), (604, T.ConeStatus.NORMAL)):
            z, x = own[b][0], o[b]
            self.assertEqual((x.nH[0], x.coneStatus), (len(z), int(want)), b)
            self.near([x.q10T, x.q50T, x.q90T], [_hz(z, 10), _hz(z, 50), _hz(z, 90)], b)
            self.near(x.M_Hg, _hz(np.abs(z), 50), b)
            if want == T.ConeStatus.NONE:
                self.assertEqual(x.needBarsPooled, 50 - len(z))
                self.assertEqual(x.EM_H, A[b] * 0.42156 * math.sqrt(5))
            else:
                self.near([x.rangeQ10, x.rangeQ90], [C[b] + A[b] * _hz(z, 10), C[b] + A[b] * _hz(z, 90)], b)
                self.near(x.EM_H, A[b] * _hz(np.abs(z), 50), b)
                self.assertFalse(x.emFallback)
        self.assertEqual(o[400].nH[0], 165)
        rec, disc = [], 0
        for b0 in range(513, n - 5):
            if any(hole[b0 + 1: b0 + 6]):
                disc += 1
                continue
            zz = (C[b0 + 5] - C[b0]) / A[b0]
            rec.append(_hz(own[b0][0], 10) <= zz <= _hz(own[b0][0], 90))
        win = rec[-125:]
        last = o[n - 1]
        self.assertEqual((last.covDiscard, disc), (5, 5))
        self.assertEqual((last.covN, last.covIn), (len(win), sum(win)))
        chat, neff = sum(win) / len(win), len(win) / 5
        self.assertEqual(last.covHat, chat)
        zq = 1.959964
        den = 1 + zq * zq / neff
        cen = (chat + zq * zq / (2 * neff)) / den
        hw = zq * math.sqrt(chat * (1 - chat) / neff + zq * zq / (4 * neff * neff)) / den
        self.assertAlmostEqual(last.covLo, cen - hw, 12)
        self.assertAlmostEqual(last.covHi, cen + hw, 12)
        cs = (neff * chat + 25 * 0.80) / (neff + 25)
        self.assertAlmostEqual(last.fqs, 100 * min(1.0, last.nH[0] / 5 / 25) * max(0.0, 1 - abs(cs - 0.80) / 0.10), 12)

    def test_ex22_fqs_arithmetic(self):
        """MATH EX-22: n_eff 14, c 0.77 -> c_s 0.7892, Q_n 0.56, Q_cov 0.892 -> FQS 50.0 (F-43, own arithmetic)."""
        cs = (14 * 0.77 + 25 * 0.80) / (14 + 25)
        self.assertEqual(round(cs, 4), 0.7892)
        self.assertEqual(round(100 * (14 / 25) * (1 - abs(cs - 0.80) / 0.10), 1), 50.0)

    def test_u0_pooled_and_g_na(self):
        """R-36 / R-37: g na for 20 warm-up bars and on bar 120; tercile 0 then 1 from bar 100. Bar 110: U0 with the
        pooled Hazen band and the model EM_H; bar 120 (g_t na): NONE, band na, EM_H model; skipG counted."""
        n = 140
        tt = np.arange(n)
        C = 100.0 + 2.0 * np.sin(1.3 * tt) + 0.05 * tt
        terc = np.where(tt < 100, 0.0, 1.0)
        terc[:20] = NaN
        terc[120] = NaN
        es, o = run(synth(n, inputs={"style": "Custom", "horizon": "5"}, close=C), terc)
        own = _own_rings(C, np.ones(n), terc, np.zeros(n), (1, 2, 3, 4, 5), 165, n - 1)
        x = o[110]
        pooled = own[110][0] + own[110][1]
        self.assertEqual(x.nH, (len(own[110][0]), len(own[110][1]), 0))
        self.assertEqual(x.coneStatus, int(T.ConeStatus.U0))
        self.near([x.q10H, x.q50H, x.q90H], [_hz(pooled, p) for p in (10, 50, 90)])
        self.assertEqual((x.EM_H, x.emFallback), (0.42156 * math.sqrt(5), True))
        self.assertEqual(x.needBarsTercile, 3 * (50 - len(own[110][1])))
        self.assertEqual(min(b for b in range(n) if o[b].nH[0] > 0), 25)
        x = o[120]
        self.assertEqual((x.coneStatus, x.emFallback, x.EM_H), (int(T.ConeStatus.NONE), True, 0.42156 * math.sqrt(5)))
        self.assertTrue(math.isnan(x.q10H))
        self.assertEqual(es.m20.counts["skipG"],
                         sum(1 for t in range(n) for k in (1, 2, 3, 4, 5) if t - k >= 0 and terc[t - k] != terc[t - k]))

    def test_tau_stride_gap_own(self):
        """FI-13 / F-42: H 20 -> S 2; one missing hour before bar 550; origins exactly where floor(time / tf) is even,
        bar >= 513 and the status NORMAL / PROVISIONAL."""
        n = 700
        idx = np.arange(n)
        times = T0 + HOUR * (idx + (idx >= 550))
        C = 100.0 + 2.0 * np.sin(0.9 * idx) + 0.02 * idx
        es, o = run(synth(n, inputs={"horizon": "20"}, close=C, times=times), np.zeros(n))
        tau = times // HOUR
        want = [b for b in range(n) if b >= 513 and tau[b] % 2 == 0 and o[b].coneStatus in (2, 3)]
        self.assertEqual([b for b in range(n) if o[b].covOrigin], want)
        self.assertGreater(len(want), 50)
        self.assertEqual((es.m20.S, es.m20.N_cov), (2, 250))


class TestR72AtrGuards(unittest.TestCase):
    """ARCH §20.2 R-72 (critic round 2): the ATR guards A_t > 0 and A_s > 0 of step_m20 read "m20_compare"."""

    def test_pos(self):
        self.assertFalse(F._pos(1e-10, "tv9"))
        self.assertTrue(F._pos(1e-10, "raw"))
        self.assertTrue(F._pos(2e-9, "tv9"))
        self.assertFalse(F._pos(float("nan"), "raw"))
        self.assertFalse(F._pos(0.0, "raw"))

if __name__ == "__main__":
    unittest.main(verbosity=1)
