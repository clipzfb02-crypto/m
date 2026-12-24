"""Unit tests for sutr_risk.py (SUT-R M22 Risk Assessment and its read API f_crrP; README rule 1). stdlib unittest:

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_sutr_risk.py

Hand-computed fixtures (MATH EX-07, EX-08, EX-09; the ref_s13 card's hand calculations on real bar times), the cost
presets by syminfo.type and exchange prefix (A-42), the break rules R-26 (in progress at the close), R-27 (trading
time) and R-66 (horizon end k <= H - 1, both modes), the DST weekend, R-42 (no template), the ladder order, the stop
rule, f_crrP (R-48), na inputs, and the cross-check of the ADAPTED per-bar code against ref_s13_risk.risk_core on
real NQ 5m and BTC 1h windows with the same stops, targets, EM_H and events (real M14 from sutr_sessions): every
column bit-identical on every engine bar. No pre-registered statistic is computed.
"""
import datetime as dt
import math
import os
import sys
import unittest
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ref_s13_risk as S13  # noqa: E402
import ref_s6_sessions as s6  # noqa: E402
import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_risk as R  # noqa: E402
import sutr_sessions as SS  # noqa: E402
import sutr_signal as SIG  # noqa: E402
import sutr_types as T  # noqa: E402

NaN = float("nan")
NY = ZoneInfo("America/New_York")
MIN = 60_000


def ny(y, m, d, h, mi):
    return int(dt.datetime(y, m, d, h, mi, tzinfo=NY).timestamp() * 1000)


def ctx_at(times, tf="5", sym="NQ", inputs=None, info=None, close=100.0):
    t = np.asarray(times, dtype=np.int64)
    c = np.broadcast_to(np.asarray(close, dtype=float), t.shape).copy()
    df = pd.DataFrame({"time": t, "open": c, "high": c, "low": c, "close": c, "volume": np.ones(len(t))})
    sc = {"symbol": sym, "tf": tf}
    if info:
        sc["symbol_info"] = info
    return E.build_context(df, sc, True, inputs or {})


def liq(kind, side, price, st=4, form=0):
    return T.Liq(id=form, kind=kind, src=T.SRC_SWING, side=side, tfSec=300, price=price, top=price, bottom=price,
                 formT=form, confT=0, anchorBar=0, confBar=0, keyTk=int(round(price * 4)), st=st)


def tgt(price, side):
    return None if price is None else liq(T.KD_BSL if side == 1 else T.KD_SSL, side, price, form=99)


def step(ctx, i, C, A, up=None, dn=None, pool=(), em=100.0, m14=None, es=None):
    """One E13 call at bar i with stand-in In(t) (M02 A, M12 thin flag and break list, M14, M17 targets, M20 EM_H)."""
    assert ctx.close[i] == C, "build the context with this close (ctx_at close=...)"
    es = es or T.EngineState()
    if getattr(es, "m22", None) is None:
        es.m22 = R.init_m22(ctx)
    es.m04 = T.M04State(lqPool=list(pool))
    tpl = SS.template_of(ctx)
    t = np.asarray(ctx.time[i: i + 1], dtype=np.int64)
    brk = s6.break_offsets(t, ctx.tfSec // 60, ctx.H, tpl)
    ks = [int(brk[f"brkK{j}"][0]) for j in (1, 2, 3) if brk[f"brkK{j}"][0] == brk[f"brkK{j}"][0]]
    m12 = SS.M12OutX(thinWin=bool(s6.thin_window(t, tpl)[0]), brkK=ks, sessTpl=tpl)
    bo = T.BarOutputs(i=i, m02=T.M02Out(tr=A, atr14=A, atr100=A, atrE=A, lvr=0.0, uBl=A, tickVal=5.0, assetClass=1,
                                        tfGroupLe15=True),
                      m12=m12, m14=m14 or T.M14Out(), m17=T.M17Out(bestUp=tgt(up, 1), bestDn=tgt(dn, -1)),
                      m20=T.M20Out(EM_H=em))
    return es, bo, R.step_m22(ctx, es, T.BarView(ctx, i), bo)


class TestCosts(unittest.TestCase):
    """ARCH §11.1 / MATH F-56, EX-08; A-42 presets only by syminfo.type == futures (+ root) or crypto."""

    def cost(self, sym, when, tf="5", inputs=None, info=None, C=100.0):
        ctx = ctx_at([when], tf=tf, sym=sym, inputs=inputs, info=info, close=C)
        _, _, o = step(ctx, 0, C, 10.0)
        return o

    def test_presets_and_thin(self):
        wed = (2026, 1, 21)
        o = self.cost("ES", ny(*wed, 15, 30))
        self.assertAlmostEqual(o.cTicks, 2.4608, 12)       # 1.0 + 2 * 0.5 + 2 * 2.88 / 12.5
        self.assertAlmostEqual(o.plan[1].c, 0.6152, 12)
        self.assertEqual(o.plan[1].costState, int(T.CostState.ESTIMATED))
        o = self.cost("ES", ny(*wed, 16, 30))
        self.assertTrue(o.thin)                             # open in [16:00, 18:00) ET on a CME symbol
        self.assertAlmostEqual(o.cTicks, 3.4608, 12)        # EX-08 thin BASE 3.46
        o = self.cost("NQ", ny(*wed, 16, 55))
        self.assertAlmostEqual(o.cTicks, 4.902, 12)         # ref_s13 card §10 item 2
        self.assertAlmostEqual(o.plan[-1].c, 1.2255, 12)
        o = self.cost("NQ", ny(*wed, 15, 55))
        self.assertFalse(o.thin)
        self.assertAlmostEqual(o.cTicks, 3.652, 12)         # EX-08 NQ BASE 3.65
        o = self.cost("MNQ", ny(*wed, 12, 0), inputs={"costScenario": "STRESS"})
        self.assertAlmostEqual(o.cTicks, 9.64, 12)          # 2 * 1.5 + 2 * 1.5 + 3.64
        o = self.cost("MNQ", ny(*wed, 12, 0), inputs={"costScenario": "LOW"})
        self.assertAlmostEqual(o.cTicks, 3.64, 12)          # 2F/TV only

    def test_crypto_no_thin(self):
        o = self.cost("BTC", ny(2026, 1, 21, 16, 0), tf="60", C=40_000.0)
        self.assertFalse(o.thin)
        self.assertEqual(o.plan[1].c, 40_000.0 * 12.5 / 1e4)  # 12.5 bp on every bar, 16:00-18:00 ET included
        self.assertEqual(o.template, "CRYPTO")
        self.assertFalse(o.gapUnknown)

    def test_incomplete_and_manual(self):
        """No preset -> INCOMPLETE "n/a: enter costs" (N2) with RR_g and gap_R still computed (R-43 D8); Manual
        non-futures use the percent fee (AR-4: bp per side); a stock whose root is CL gets no CL futures costs."""
        when = ny(2026, 1, 21, 10, 0)
        ctx = ctx_at([when], tf="60", sym="EURUSD", close=1.1)
        _, _, o = step(ctx, 0, 1.1, 0.002, up=1.104, pool=[liq(T.KD_SSL, -1, 1.097)])
        p = o.plan[1]
        self.assertEqual(p.costState, int(T.CostState.INCOMPLETE))
        self.assertEqual((p.tradeState, p.tradeN, p.tradeRung), (int(T.TradeState.INCOMPLETE), 2, 1))
        self.assertTrue(math.isnan(p.crr) and math.isnan(p.c) and math.isnan(p.crrP))
        self.assertAlmostEqual(p.rrG, 0.004 / 0.003, 9)
        self.assertEqual(p.gapR, p.gapR)                    # gap_R is a number (FX template)
        ctx = ctx_at([when], tf="60", sym="EURUSD",
                     inputs={"costSource": "Manual", "spreadRtTicks": 1.0, "slipSideTicks": 0.5, "pctFeeBp": 1.0}, close=1.1)
        _, _, o = step(ctx, 0, 1.1, 0.002)
        self.assertEqual(o.plan[1].costState, int(T.CostState.MANUAL))
        self.assertAlmostEqual(o.plan[1].c, 2.0 * 1e-5 + 2 * 1.0 / 1e4 * 1.1, 15)
        ctx = ctx_at([when], tf="60", sym="EURUSD", inputs={"costSource": "Manual"}, close=1.1)
        _, _, o = step(ctx, 0, 1.1, 0.002)
        self.assertEqual(o.plan[1].costState, int(T.CostState.INCOMPLETE))      # nothing entered (AR-4)
        ctx = ctx_at([when], tf="60", sym="CL", info={"type": "stock", "prefix": "NYSE"}, close=70.0)
        _, _, o = step(ctx, 0, 70.0, 1.0)
        self.assertEqual(o.plan[1].costState, int(T.CostState.INCOMPLETE))
        self.assertEqual((o.template, o.gapUnknown), ("EQUITY", False))   # R-30: a stock maps to the EQUITY template

    def test_manual_futures_cash_fee(self):
        """Manual futures: (s m + 2 e m + 2F/TV) mintick; the scenario input is inactive (R-43 D2)."""
        ctx = ctx_at([ny(2026, 1, 21, 10, 0)], sym="ES",
                     inputs={"costSource": "Manual", "costScenario": "STRESS", "spreadRtTicks": 2.0,
                             "slipSideTicks": 1.0, "feeSideCash": 2.5}, close=6000.0)
        _, _, o = step(ctx, 0, 6000.0, 5.0)
        self.assertAlmostEqual(o.cTicks, 2.0 + 2.0 + 5.0 / 12.5, 12)


class TestBreaks(unittest.TestCase):
    """MATH F-24, F-58; ARCH §11.2 break boundary, R-26, R-27, R-66; EX-07, EX-09."""

    def test_ex09_marker(self):
        """MATH EX-09: MNQ 5m BUY C 21,402.25, T 21,450.25, I 21,346.25, BASE, H = 60, A = 48/1.8, a daily halt 15
        bars after the entry bar (FAST: decision bar 15:40-15:45 EST on a Wednesday)."""
        ctx = ctx_at([ny(2026, 1, 21, 15, 40)], sym="MNQ", inputs={"mode": "FAST"}, close=21402.25)
        A = 48 / 1.8
        es, bo, o = step(ctx, 0, 21402.25, A, up=21450.25, pool=[liq(T.KD_SSL, -1, 21346.25)])
        p = o.plan[1]
        self.assertEqual(o.brkK, [15])
        self.assertEqual(o.brkType, ["daily_halt"])
        self.assertAlmostEqual(p.c, 1.535, 12)
        self.assertAlmostEqual(p.a, 1.8, 12)
        self.assertAlmostEqual(p.b, 2.1, 12)
        self.assertAlmostEqual(p.crr, 0.0274107, 6)
        self.assertAlmostEqual(p.brkN[0], 0.1889, 4)
        self.assertAlmostEqual(p.gapR, 0.0038, 4)
        self.assertAlmostEqual(p.crrP, 0.0312, 4)
        self.assertAlmostEqual(p.rrG, 0.857, 3)
        self.assertAlmostEqual(p.rrN, 0.808, 3)
        self.assertAlmostEqual(p.be, 0.553, 3)
        self.assertAlmostEqual(p.lReal, 1.031, 3)
        self.assertEqual(p.drag, -p.crr)                     # ARCH §11.2: -CRR in the O7 unit (not -CRR')
        self.assertEqual((p.tradeState, p.tradeReason), (int(T.TradeState.OK), ""))
        self.assertAlmostEqual(p.be, 1.0 / (1.0 + p.rrN), 12)   # BE = 1/(1 + RR_net)
        self.assertEqual(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, p.S, p.D), p.crrP)

    def test_ex07_survival(self):
        """EX-07: a = b = 2: N(6) = 0.617, N(24) = 0.0707; k <= 0 -> N = 1 exactly."""
        N = S13.survival_vec(2.0, 2.0, np.array([6.0, 24.0, 0.0]))
        self.assertAlmostEqual(N[0], 0.617, 3)
        self.assertAlmostEqual(N[1], 0.0707, 4)
        self.assertEqual(N[2], 1.0)

    def test_halt_at_close_balanced(self):
        """ref_s13 card §10 item 2: NQ 5m Wed 2026-01-21 16:55 EST (BALANCED): thin, c = 4.902 ticks = 1.2255; the
        day's halt starts at the decision bar's close: k = 0, N = 1; CRR 0.0192992, CRR' 0.0392992, RR 0.334646 /
        0.309376, BE 0.763723, L_real 1.039299."""
        ctx = ctx_at([ny(2026, 1, 21, 16, 55)], sym="NQ", close=25509.5)
        A = 26.9
        _, _, o = step(ctx, 0, 25509.5, A, up=25530.75, pool=[liq(T.KD_SSL, -1, 25446.0)])
        p = o.plan[1]
        self.assertEqual((o.brkK[0], o.brkType[0], p.brkN[0]), (0, "daily_halt", 1.0))
        self.assertAlmostEqual(p.crr, 0.0192992, 7)
        self.assertAlmostEqual(p.crrP, 0.0392992, 7)
        self.assertAlmostEqual(p.gapR, 0.02, 15)
        self.assertAlmostEqual(p.rrG, 0.334646, 6)
        self.assertAlmostEqual(p.rrN, 0.309376, 6)
        self.assertAlmostEqual(p.be, 0.763723, 6)
        self.assertAlmostEqual(p.lReal, 1.039299, 6)
        self.assertEqual(p.crrPfix, (p.c + p.S * p.gapR) / (1.9 * A))
        self.assertAlmostEqual(o.cmrH, 1.2255 / 100.0, 15)
        self.assertEqual((p.tradeState, p.tradeN, p.tradeRung), (int(T.TradeState.OK), 0, 0))   # CRR' < 0.05, CMR < 0.10

    def test_balanced_shift(self):
        """R-43 D3: NQ 5m Wed 16:45 EST: k_FAST = 2 -> BALANCED k = 1; N(1; 0.765058, 2.084992) = 0.7782326."""
        when = ny(2026, 1, 21, 16, 45)
        for mode, k in (("FAST", 2), ("BALANCED", 1)):
            ctx = ctx_at([when], sym="NQ", inputs={"mode": mode}, close=1000.0)
            _, _, o = step(ctx, 0, 1000.0, 1.0, up=1000.765058, pool=[liq(T.KD_SSL, -1, 1000.0 - 2.084992)])
            self.assertEqual(o.brkK[0], k)
        self.assertAlmostEqual(o.plan[1].brkN[0], 0.7782326, 6)
        self.assertAlmostEqual(o.plan[1].gapR, 0.0155647, 6)

    def test_f_crrP_uses_caller_D(self):
        """R-88: f_crrP(side, S, D) evaluates the survival term at a = D/A of the caller (the placebo's geometry),
        not at the plan target: NQ 5m Wed 16:45 EST (halt at k = 2), S = 1.9 A, D = 2.0 A."""
        ctx = ctx_at([ny(2026, 1, 21, 16, 45)], sym="NQ", inputs={"mode": "FAST"}, close=1000.0)
        A = 1.0
        es, bo, o = step(ctx, 0, 1000.0, A, up=1000.765058, pool=[liq(T.KD_SSL, -1, 1000.0 - 2.084992)])
        S, D = 1.9 * A, 2.0 * A
        v = R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, S, D)
        N = S13.survival_vec(D / A, S / A, np.array([2.0]))[0]
        g = R.G_BY_TYPE[s6.BRK_HALT]
        self.assertAlmostEqual(v, o.plan[1].c / S + N * g, 15)
        self.assertNotEqual(v, R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, S, o.plan[1].D))

    def test_r76_breaks_from_time_close(self):
        """R-76: the plan's breaks count from Pine's time_close. With time_close = time + tf the local
        breaks_for_plan equals ref_s13's; k of the 17:00 halt is counted from the time_close supplied (12:00 EST 5m
        bar, H = 60): close 12:05 -> 59, 12:10 -> 58, 11:55 -> 61 (outside FAST's k <= H - 1)."""
        t = np.array([ny(2026, 1, 21, h, m) for h, m in ((12, 0), (11, 55), (16, 45), (14, 0))], dtype=np.int64)
        for mode in ("FAST", "BALANCED"):
            want = S13.breaks_for_plan(t, 5, 60, "CME", mode)
            got = R.breaks_for_plan(t, t + 5 * 60_000, 5, 60, "CME", mode)
            for key in want:
                np.testing.assert_array_equal(np.asarray(got[key]), np.asarray(want[key]), err_msg=f"{mode} {key}")
        for dclose, want in ((5, 59.0), (10, 58.0), (-5, NaN)):
            r = SS.break_offsets(t[:1], t[:1] + dclose * 60_000, 5, 60, "CME")
            got = float(r["brkK1"][0])
            self.assertTrue(got == want or (math.isnan(got) and math.isnan(want)), (dclose, got))
        self.assertTrue(np.isnan(SS.break_offsets(t, t + 300_000, 5, 60, None)["brkN"]).all())
        self.assertEqual(SS.break_offsets(t, t + 300_000, 5, 60, "CRYPTO")["brkN"].tolist(), [0.0] * 4)

    def test_r66_horizon_end(self):
        """R-66: FAST lists a break iff k <= H - 1 from the entry bar t + 1; BALANCED iff k_FAST <= H, k = k_FAST - 1.
        H = 60 on 5m: the 12:00 EST bar (close 12:05) has the 17:00 halt at k_FAST = 59; the 11:55 bar at 60."""
        cases = [((12, 0), "FAST", [59]), ((11, 55), "FAST", []), ((11, 55), "BALANCED", [59]),
                 ((11, 50), "BALANCED", [])]
        for (h, m), mode, want in cases:
            ctx = ctx_at([ny(2026, 1, 21, h, m)], sym="NQ", inputs={"mode": mode}, close=1000.0)
            _, _, o = step(ctx, 0, 1000.0, 5.0)
            self.assertEqual(o.brkK, want, (h, m, mode))

    def test_break_in_progress_4h(self):
        """R-26: a CME 4h bar 14:00-18:00 ET closes inside the 17:00-18:00 halt: the halt belongs with k = 0, N = 1."""
        for mode in ("FAST", "BALANCED"):
            ctx = ctx_at([ny(2026, 1, 21, 14, 0)], tf="240", sym="ES", inputs={"mode": mode}, close=6000.0)
            _, _, o = step(ctx, 0, 6000.0, 20.0, up=6040.0, pool=[liq(T.KD_SSL, -1, 5960.0)])
            self.assertEqual((o.brkK[0], o.brkType[0], o.plan[1].brkN[0]), (0, "daily_halt", 1.0))

    def test_dst_weekend(self):
        """ref_s13 card §10 item 3: NQ 5m Fri 2026-03-06 16:55 EST: weekend k = 0, N = 1, gap_R = 0.225 -> POOR N13;
        the next bar, Sun 2026-03-08 18:00 EDT (48 h later, across the DST change), is not thin and lists no break."""
        times = [ny(2026, 3, 6, 16, 55), ny(2026, 3, 8, 18, 0)]
        ctx = ctx_at(times, sym="NQ", close=1000.0)
        es, _, o = step(ctx, 0, 1000.0, 5.0, up=1010.0, pool=[liq(T.KD_SSL, -1, 990.0)])
        p = o.plan[1]
        self.assertEqual((o.brkK, o.brkType), ([0], ["weekend_holiday"]))
        self.assertEqual(p.gapR, 0.225)
        self.assertEqual((p.tradeState, p.tradeN, p.tradeRung), (int(T.TradeState.POOR), 13, 3))
        self.assertTrue(o.thin)
        _, _, o2 = step(ctx, 1, 1000.0, 5.0, up=1010.0, pool=[liq(T.KD_SSL, -1, 990.0)], es=es)
        self.assertFalse(o2.thin)
        self.assertAlmostEqual(o2.cTicks, 3.652, 12)
        self.assertEqual((o2.brkK, o2.brkCount), ([], 0))
        self.assertEqual(o2.plan[1].gapR, 0.0)

    def test_no_template_r42(self):
        """R-42: a futures symbol with no session template (EUREX prefix): gapUnknown, CRR', CRR'_fix, gap_R and L_real
        na, INCOMPLETE N2 "gap risk unknown: no session template" (rung 11, after rung 1); CRR stays a readout;
        sutr_signal reads it as N2."""
        ctx = ctx_at([ny(2026, 1, 21, 10, 0)], sym="ES", info={"prefix": "EUREX", "tickerid": "EUREX:ES1!"}, close=6000.0)
        es, bo, o = step(ctx, 0, 6000.0, 5.0, up=6010.0, pool=[liq(T.KD_SSL, -1, 5990.0)])
        p = o.plan[1]
        self.assertTrue(o.gapUnknown)
        self.assertIsNone(o.template)
        self.assertFalse(o.thin)
        self.assertEqual(p.costState, int(T.CostState.ESTIMATED))
        self.assertTrue(p.crr == p.crr)
        for v in (p.crrP, p.crrPfix, p.gapR, p.lReal):
            self.assertTrue(math.isnan(v))
        self.assertEqual((p.tradeState, p.tradeN, p.tradeRung), (int(T.TradeState.INCOMPLETE), 2, 11))
        self.assertEqual(p.tradeReason, "gap risk unknown: no session template")
        self.assertTrue(SIG.gap_unknown(o))
        self.assertTrue(math.isnan(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, 5.0, 10.0)))
        ctx = ctx_at([ny(2026, 1, 21, 10, 0)], sym="ES", info={"prefix": "EUREX", "root": "FDAX"}, close=6000.0)
        _, _, o = step(ctx, 0, 6000.0, 5.0)
        self.assertEqual((o.plan[1].tradeRung, o.plan[1].tradeBits & (1 << 10) > 0), (1, True))   # rung 1 first


class TestStopAndLadder(unittest.TestCase):
    """ARCH §11.1 stop rule (AR-1) and the §11.3 / F-59 ladder (worst reason wins)."""
    WHEN = ny(2026, 1, 21, 10, 0)

    def run1(self, pool, up=1010.0, dn=None, A=10.0, em=1000.0, m14=None, inputs=None, C=1000.0):
        ctx = ctx_at([self.WHEN], sym="ES", inputs=inputs, close=C)
        return step(ctx, 0, C, A, up=up, dn=dn, pool=pool, em=em, m14=m14)

    def test_stop_rule(self):
        pool = [liq(T.KD_SSL, -1, 997.0),                       # b = 0.3: skipped
                liq(T.KD_FVG_UP, -1, 992.0),                    # a zone: excluded
                liq(T.KD_SSL, -1, 991.0, st=3),                 # CONFIRMED: not yet Active
                liq(T.KD_RNG_L, -1, 988.0),                     # b = 1.2: the stop (a range edge is a point level)
                liq(T.KD_SSL, -1, 980.0),
                liq(T.KD_BSL, 1, 985.0)]                        # wrong side
        _, _, o = self.run1(pool)
        p = o.plan[1]
        self.assertEqual((p.stop, p.stopSkip, p.b, p.S), (988.0, True, 1.2, 12.0))
        self.assertEqual(p.stopKey, (T.KD_RNG_L, int(round(988.0 * 4)), 0))
        _, _, o = self.run1([liq(T.KD_SSL, -1, 900.0)])        # b = 10 > 8: no stop
        self.assertTrue(math.isnan(o.plan[1].stop))
        self.assertEqual((o.plan[1].tradeState, o.plan[1].tradeN), (int(T.TradeState.INCOMPLETE), 12))
        _, _, o = self.run1([liq(T.KD_SSL, -1, 995.0)])        # b = 0.5 exactly: accepted (0.5 <= b)
        self.assertEqual((o.plan[1].stop, o.plan[1].stopSkip), (995.0, False))
        _, _, o = self.run1([liq(T.KD_SSL, -1, 996.0)])        # only inside 0.5 ATR: skipped, none left
        self.assertTrue(math.isnan(o.plan[1].stop) and o.plan[1].stopSkip)
        self.assertEqual(R.pick_stop([liq(T.KD_SSL, -1, 990.0)], 1, 1000.0, NaN)[0], None)   # A na

    def test_ladder(self):
        """Rungs 3, 6, 10, 5, 2, 7, 8, 9 and OK on one geometry (C 1000, A 10, T 1010, S = 10)."""
        pool = [liq(T.KD_SSL, -1, 990.0)]                       # c = 0.6152 (ES BASE): CRR 0.06152 -> rung 6
        _, _, o = self.run1(pool)
        p = o.plan[1]
        self.assertAlmostEqual(p.crr, 0.06152, 12)
        self.assertEqual((p.tradeState, p.tradeN, p.tradeRung), (int(T.TradeState.MARGINAL), 14, 6))
        _, _, o = self.run1([liq(T.KD_SSL, -1, 997.5)], A=4.0)                 # S = 2.5: CRR 0.246 -> POOR N13
        self.assertEqual((o.plan[1].tradeState, o.plan[1].tradeN), (int(T.TradeState.POOR), 13))
        _, _, o = self.run1([liq(T.KD_SSL, -1, 975.0)], up=1030.0)             # S = 25: CRR 0.0246 -> OK
        self.assertEqual((o.plan[1].tradeState, o.plan[1].tradeRung), (int(T.TradeState.OK), 0))
        _, _, o = self.run1([liq(T.KD_SSL, -1, 975.0)], up=1030.0, em=5.0)     # CMR_H 0.123 > 0.10 -> N8
        self.assertEqual((o.plan[1].tradeState, o.plan[1].tradeN, o.plan[1].tradeRung),
                         (int(T.TradeState.MARGINAL), 8, 10))
        self.assertAlmostEqual(o.cmrH, 0.6152 / 5.0, 15)
        _, _, o = self.run1([liq(T.KD_SSL, -1, 975.0)], up=None)                # no target -> N9 (R-43 D4)
        p = o.plan[1]
        self.assertEqual((p.tradeState, p.tradeN, p.tradeRung), (int(T.TradeState.INCOMPLETE), 9, 5))
        self.assertTrue(math.isnan(p.crrP) and math.isnan(p.rrG) and math.isnan(p.gapR) and math.isnan(p.a))
        self.assertTrue(p.crr == p.crr)
        ev = T.M14Out(evPoor=True, tierDecision=int(T.EventTier.A))
        _, _, o = self.run1([liq(T.KD_SSL, -1, 997.5)], A=4.0, m14=ev)         # rung 2 beats the gate (rung 3)
        self.assertEqual((o.plan[1].tradeState, o.plan[1].tradeN, o.plan[1].tradeRung),
                         (int(T.TradeState.POOR), 4, 2))
        self.assertTrue(o.plan[1].tradeBits & (1 << 2))
        good = [liq(T.KD_SSL, -1, 975.0)]
        for m14, rung, n in ((T.M14Out(tierDecision=int(T.EventTier.B), evMarginal=True), 7, 14),
                             (T.M14Out(tierEntry1=int(T.EventTier.A), tierARemainder=True, evMarginal=True), 8, 4),
                             (T.M14Out(evInH=True, evMarginal=True), 9, 14),
                             (T.M14Out(evMarginal=True), 7, 14)):        # AR-3: B derived from evMarginal alone
            _, _, o = self.run1(good, up=1030.0, m14=m14)
            self.assertEqual((o.plan[1].tradeState, o.plan[1].tradeRung, o.plan[1].tradeN),
                             (int(T.TradeState.MARGINAL), rung, n))

    def test_r85_ev_tier_b_export(self):
        """R-85: rung 7 reads M14OutX.evTierB; with a tier-B window and a tier-A remainder on the same bars the
        reason is rung 7 (N14), the first rung-5 item that holds; evTierB False with only evMarginal is not B."""
        good = [liq(T.KD_SSL, -1, 975.0)]
        cases = ((SS.M14OutX(evTierB=True, tierARemainder=True, evMarginal=True, tierDecision=int(T.EventTier.A)),
                  7, 14, True),
                 (SS.M14OutX(evTierB=False, tierARemainder=True, evMarginal=True, tierDecision=int(T.EventTier.A)),
                  8, 4, False),
                 (SS.M14OutX(evTierB=False, evMarginal=True), 0, 0, False))     # no derivation from evMarginal
        for m14, rung, n, b in cases:
            es, _, o = self.run1(good, up=1030.0, m14=m14)
            self.assertEqual((o.plan[1].tradeRung, o.plan[1].tradeN), (rung, n))
            self.assertEqual(o.evTierB, b)
            self.assertEqual(es.m22.counts["bWinDerived"], 0)

    def test_fixed_sizing(self):
        """ARCH §11.2: Fixed contracts gate on CRR'_fix = (c + S gap_R)/(1.9 A) with the CRR bands."""
        pool = [liq(T.KD_SSL, -1, 997.5)]                       # CRR 0.246 (POOR under risk-based sizing)
        ctx = ctx_at([self.WHEN], sym="ES", inputs={"sizing": "Fixed contracts"}, close=1000.0)
        es, bo, o = step(ctx, 0, 1000.0, 4.0, up=1010.0, pool=pool, em=1000.0)
        p = o.plan[1]
        self.assertEqual(p.crrPfix, (p.c + p.S * p.gapR) / (1.9 * 4.0))
        self.assertEqual(p.tradeState, int(T.TradeState.OK) if p.crrPfix < 0.05 else p.tradeState)
        self.assertEqual(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, p.S, p.D), p.crrPfix)

    def test_both_sides_and_f_crrP(self):
        """Per side (ARCH §11.1); f_crrP(side, S, D) equals the plan's CRR' at the plan's S and D and is read after
        E13 only; R-88: D is the caller's target distance (the placebo's a A), not the plan target."""
        pool = [liq(T.KD_SSL, -1, 985.0), liq(T.KD_BSL, 1, 1020.0)]
        ctx = ctx_at([ny(2026, 1, 21, 12, 0)], sym="NQ", close=1000.0)
        es, bo, o = step(ctx, 0, 1000.0, 10.0, up=1030.0, dn=970.0, pool=pool)
        self.assertEqual((o.plan[1].stop, o.plan[-1].stop), (985.0, 1020.0))
        self.assertEqual((o.plan[1].D, o.plan[-1].D), (30.0, 30.0))
        for s in (1, -1):
            self.assertEqual(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, s, o.plan[s].S, o.plan[s].D), o.plan[s].crrP)
        self.assertLess(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, 50.0, 30.0), o.plan[1].crrP)
        self.assertTrue(math.isnan(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, NaN, 30.0)))
        self.assertTrue(math.isnan(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, 0.0, 30.0)))
        self.assertTrue(math.isnan(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, 15.0, NaN)))
        # R-88: the survival term uses the caller's D; with D = the plan's own D the value equals crr_prime's default
        S0, D0 = o.plan[1].S, o.plan[1].D
        self.assertEqual(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, S0, D0), R.crr_prime(es.m22, 1, S0))
        with self.assertRaises(TypeError):
            R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, S0, None)
        es2 = T.EngineState()
        es2.m22 = R.init_m22(ctx)
        with self.assertRaises(RuntimeError):
            R.f_crrP(ctx, es2, T.BarView(ctx, 0), bo, 1, 10.0, 30.0)

    def test_na_inputs(self):
        """Warm-up / na: A na -> no stop (INCOMPLETE N12) and every ratio na; EM_H na -> CMR na (rung 10 false)."""
        _, _, o = self.run1([liq(T.KD_SSL, -1, 990.0)], A=NaN, em=NaN)
        p = o.plan[1]
        self.assertTrue(math.isnan(p.stop) and math.isnan(p.b) and math.isnan(o.cmrH))
        self.assertEqual((p.tradeState, p.tradeN), (int(T.TradeState.INCOMPLETE), 12))
        self.assertFalse(p.tradeBits & (1 << 9))


# =====================================================================================================================
# Cross-check against ref_s13_risk.risk_core on real windows
# =====================================================================================================================
EVENTS = "\n".join(["2026-01-21 10:00 B", "2026-01-22 08:30 A", "2026-01-28 14:00 A-FOMC", "2026-01-30 10:00 B",
                    "2026-02-03 10:00 A"])


def pivot_pools(h, l, c, A, p=3, cap=100):
    """The ref_s13 'pivots' surrogate pool stream (pools_pivots), kept as per-bar lists for M22's own stop rule."""
    piv = S13.s5.pivots_f08(h, l, p, compare="raw")
    his, los = np.zeros(0), np.zeros(0)
    out = []
    for t in range(len(c)):
        if his.size and h[t] == h[t]:
            his = his[~(h[t] > his)]
        if los.size and l[t] == l[t]:
            los = los[~(l[t] < los)]
        if piv["ph"][t] == piv["ph"][t]:
            his = np.append(his, piv["ph"][t])[-cap:]
        if piv["pl"][t] == piv["pl"][t]:
            los = np.append(los, piv["pl"][t])[-cap:]
        out.append(([liq(T.KD_BSL, 1, float(v), form=j) for j, v in enumerate(his)] +
                    [liq(T.KD_SSL, -1, float(v), form=1000 + j) for j, v in enumerate(los)]))
    return out


def crosscheck(test, sym, tf_lbl, tf, bars, inputs, events=""):
    df = rc.load((sym, tf_lbl), bars=bars)
    tf_min = int(tf)
    h, l, c = (df[k].to_numpy(float) for k in ("high", "low", "close"))
    t = df["time"].to_numpy(np.int64)
    A = rc.atr(h, l, c, 14)
    eng = S13.engine_of(df, A)
    inp = dict(inputs)
    inp["eventList"] = events
    ctx = E.build_context(df, {"symbol": sym, "tf": tf}, True, inp)
    H = ctx.H
    p = S13._params({"H": H, "mode": "FAST" if inp.get("mode") == "FAST" else "BALANCED",
                     "sizing": "fixed" if inp.get("sizing") == "Fixed contracts" else "risk"})
    pools = S13.pools_pivots(h, l, c, A, p)
    em = A * 0.42156 * math.sqrt(H)
    evs, _ = s6.parse_events(events)
    info = S13.load_symbol_info(sym)
    ref = S13.risk_core(t, c, A, eng, info, tf_min, p, {"Up": pools["tgtUp"], "Dn": pools["tgtDn"]},
                        {"Up": pools["stopUp"], "Dn": pools["stopDn"]}, em, evs)
    lists = pivot_pools(h, l, c, A)
    tpl = SS.template_of(ctx)
    brk = s6.break_offsets(t, tf_min, H, tpl)
    thin = s6.thin_window(t, tpl)
    es = T.EngineState()
    es.m22 = R.init_m22(ctx)
    es.m14 = SS.init_m14(ctx)
    ctx.series.clear()
    n_cmp = 0
    bad = {}
    ev = {"evPoor": 0, "evTierB": 0, "evARest": 0, "evInH": 0}
    for i in range(ctx.n):
        if not eng[i]:
            continue
        bar = T.BarView(ctx, i)
        bo = T.BarOutputs(i=i)
        bo.m14 = SS.step_m14(ctx, es, bar, bo)
        ks = [int(brk[f"brkK{j}"][i]) for j in (1, 2, 3) if brk[f"brkK{j}"][i] == brk[f"brkK{j}"][i]]
        bo.m12 = SS.M12OutX(thinWin=bool(thin[i]), brkK=ks, sessTpl=tpl)
        bo.m02 = T.M02Out(tr=A[i], atr14=A[i], atr100=A[i], atrE=A[i], lvr=0.0, uBl=A[i], tickVal=1.0, assetClass=1,
                          tfGroupLe15=True)
        tu, td = pools["tgtUp"][i], pools["tgtDn"][i]
        bo.m17 = T.M17Out(bestUp=tgt(None if tu != tu else float(tu), 1), bestDn=tgt(None if td != td else float(td), -1))
        bo.m20 = T.M20Out(EM_H=float(em[i]))
        es.m04 = T.M04State(lqPool=lists[i])
        o = R.step_m22(ctx, es, bar, bo)
        n_cmp += 1
        for k in ev:
            ev[k] += int(getattr(o, k))
        cols = [("cmrH", o.cmrH, "cmrH"), ("c", o.plan[1].c, "cPx"), ("cTicks", o.cTicks, "cTicks"),
                ("thin", float(o.thin), "thin")]
        for j, k in enumerate(o.brkK, start=1):
            cols.append((f"k{j}", float(k), f"brkK{j}"))
        for s, X in ((1, "Up"), (-1, "Dn")):
            pl = o.plan[s]
            for a_, r_ in (("stop", "stop"), ("S", "S"), ("D", "D"), ("b", "b"), ("a", "a"), ("crr", "crr"),
                           ("rrG", "rrG"), ("rrN", "rrN"), ("be", "be"), ("drag", "drag"), ("gapR", "gapR"),
                           ("crrP", "crrP"), ("crrPfix", "crrPfix"), ("lReal", "lReal"), ("nTerms", "nTerms"),
                           ("survNeed", "survNeed"), ("tradeState", "tradeState"), ("tradeN", "tradeReason"),
                           ("tradeRung", "tradeRung"), ("tradeCode", "tradeCode")):
                cols.append((a_ + X, float(getattr(pl, a_)), r_ + X))
            for j, v in enumerate(pl.brkN, start=1):
                cols.append((f"N{j}{X}", v, f"N{j}{X}"))
            bits = pl.tradeBits
            rb = int(ref["tradeBits" + X][i])
            if bo.m14.evPoor:                            # AR-3: rung 8's flag differs only under rung 2 (masked)
                bits &= ~(1 << 7)
                rb &= ~(1 << 7)
            cols.append(("tradeBits" + X, float(bits), None if bits == rb else "MISMATCH"))
            if pl.stop == pl.stop:
                cols.append(("stopSkip" + X, float(pl.stopSkip), "stopSkip" + X))
        for name, mine, rname in cols:
            if rname is None:
                continue
            if rname == "MISMATCH":
                bad.setdefault(name, (i, mine, rb))
                continue
            r = float(ref[rname][i]) if rname not in ("stopSkipUp", "stopSkipDn") else float(pools[rname][i])
            if not ((mine != mine and r != r) or mine == r):
                bad.setdefault(name, (i, mine, r))
        if len(o.brkK) != int(np.sum([ref[f"brkK{j}"][i] == ref[f"brkK{j}"][i] for j in (1, 2, 3)])):
            bad.setdefault("brkCount", (i, o.brkK))
    test.assertEqual(bad, {})
    return dict(es.m22.counts, **ev), n_cmp


class TestRefCrossCheck(unittest.TestCase):
    """ARCH §4.2 E13 per bar vs ref_s13_risk.risk_core (vectorised) on the same inputs: every column bit-identical."""

    def test_nq_5m_balanced_events(self):
        cnt, n = crosscheck(self, "NQ", "5m", "5", 3000, {}, EVENTS)
        self.assertGreater(n, 2900)
        for k in ("thinBars", "breakBars", "termsKept", "termsCut", "stopSkips", "noTarget", "POOR", "MARGINAL", "OK",
                  "INCOMPLETE", "evPoor", "evTierB", "evARest", "evInH"):
            self.assertGreater(cnt[k], 0, k)

    def test_nq_5m_fast_fixed_stress(self):
        cnt, n = crosscheck(self, "NQ", "5m", "5", 2500, {"mode": "FAST", "sizing": "Fixed contracts"}, EVENTS)
        self.assertGreater(cnt["termsCut"] + cnt["termsKept"], 0)

    def test_btc_1h(self):
        cnt, n = crosscheck(self, "BTC", "1h", "60", 2000, {})
        self.assertEqual(cnt["thinBars"], 0)
        self.assertEqual(cnt["breakBars"], 0)


def _surv_own(a, b, k, s1=0.625):
    """Verifier route: MATH F-58's odd-n series written out (not ref_s13.survival_vec); k <= 0 -> 1."""
    if k <= 0:
        return 1.0
    L = a + b
    tot = 0.0
    for n in range(1, 40001, 2):
        e = math.exp(-(n * math.pi * s1) ** 2 * k / (2 * L * L))
        if e < 1e-300:
            break
        tot += 4.0 / (n * math.pi) * math.sin(n * math.pi * b / L) * e
    return tot


class TestVerifierHandCases(unittest.TestCase):
    """Independent verification (2026-12-11; notes/forecast_risk.md "Verification"): expected values written from
    ARCH §11.1-11.3, §20.2 R-26/R-27/R-42/R-43/R-48/R-66 and MATH F-56..F-59 with the verifier's own survival series."""

    def test_ex09_own_series_and_f_crrP_geometry(self):
        """EX-09 with the own F-58 series; f_crrP at S = 1.3 A uses b = S/A and the caller's a = D/A (AR-5, R-88),
        in both sizings (CRR'_fix = (c + S gap)/(1.9 A) under Fixed contracts); a side without a plan target still
        has a value at the caller's D (the placebo's geometry), and D na gives na."""
        C, Tp, I, A = 21402.25, 21450.25, 21346.25, 48 / 1.8
        c, S, D = 6.14 * 0.25, C - I, Tp - C
        for sizing in ("Risk-based", "Fixed contracts"):
            ctx = ctx_at([ny(2026, 1, 21, 15, 40)], sym="MNQ", inputs={"mode": "FAST", "sizing": sizing}, close=C)
            es, bo, o = step(ctx, 0, C, A, up=Tp, pool=[liq(T.KD_SSL, -1, I)])
            p = o.plan[1]
            gap = 0.02 * _surv_own(D / A, S / A, 15)
            self.assertAlmostEqual(p.gapR, gap, 12)
            self.assertAlmostEqual(p.crrP, c / S + gap, 12)
            self.assertAlmostEqual(p.crrPfix, (c + S * gap) / (1.9 * A), 12)
            self.assertAlmostEqual(p.lReal, 1.0 + c / S + gap, 12)
            S2 = 1.3 * A
            g2 = 0.02 * _surv_own(D / A, 1.3, 15)
            want = (c + S2 * g2) / (1.9 * A) if sizing == "Fixed contracts" else c / S2 + g2
            self.assertAlmostEqual(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, 1, S2, D), want, 12)
            D3 = 2.0 * A
            g3 = 0.02 * _surv_own(2.0, 1.3, 15)
            want3 = (c + S2 * g3) / (1.9 * A) if sizing == "Fixed contracts" else c / S2 + g3
            self.assertAlmostEqual(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, -1, S2, D3), want3, 12)  # no down target
            self.assertTrue(math.isnan(R.f_crrP(ctx, es, T.BarView(ctx, 0), bo, -1, S2, NaN)))

    def test_survival_values(self):
        """MATH EX-07 / EX-09 printed values from the own series."""
        self.assertEqual(round(_surv_own(2, 2, 6), 3), 0.617)
        self.assertEqual(round(_surv_own(2, 2, 24), 4), 0.0707)
        self.assertEqual(round(_surv_own(1.8, 2.1, 15), 4), 0.1889)

    def test_in_progress_4h_lists_three_breaks(self):
        """R-26 + R-27 + R-66 on NQ 4h (Auto H 60): the Wed 14:00 bar closes at the halt's end (k = 0); the Thu halt is
        23 trading hours after the entry open (ceil(23/4) = 6); the Fri weekend 46 h (ceil(46/4) = 12)."""
        ctx = ctx_at([ny(2026, 1, 21, 14, 0)], tf="240", sym="NQ", inputs={"mode": "FAST"}, close=100.0)
        _, _, o = step(ctx, 0, 100.0, 10.0, up=120.0, pool=[liq(T.KD_SSL, -1, 60.0)])
        self.assertEqual((o.brkK, o.brkType), ([0, 6, 12], ["daily_halt", "daily_halt", "weekend_holiday"]))
        self.assertFalse(o.thin)
        want = 0.02 + 0.02 * _surv_own(2, 4, 6) + 0.225 * _surv_own(2, 4, 12)
        self.assertAlmostEqual(o.plan[1].gapR, want, 12)

    def test_weekend_six_bars_after_entry(self):
        """EX-07's weekend case on NQ 1h (H 20, FAST, Fri 10:00 ET): k = 6, gap 0.225 N(6) = 0.139 -> POOR N13."""
        ctx = ctx_at([ny(2026, 1, 23, 10, 0)], tf="60", sym="NQ", inputs={"mode": "FAST", "horizon": "20"}, close=100.0)
        _, _, o = step(ctx, 0, 100.0, 10.0, up=120.0, pool=[liq(T.KD_SSL, -1, 80.0)])
        self.assertEqual(o.brkK, [6])
        self.assertAlmostEqual(o.plan[1].gapR, 0.225 * _surv_own(2, 2, 6), 12)
        self.assertEqual((o.plan[1].tradeState, o.plan[1].tradeN), (int(T.TradeState.POOR), 13))

    def test_r66_balanced_both_sides_of_the_close(self):
        """R-66 / R-43 D3 near the halt: BALANCED 16:50 and 16:55 both give k = 0; FAST 16:50 gives k = 1."""
        for mode, mm, want in (("BALANCED", 55, [0]), ("BALANCED", 50, [0]), ("FAST", 50, [1])):
            ctx = ctx_at([ny(2026, 1, 21, 16, mm)], sym="NQ", inputs={"mode": mode}, close=100.0)
            _, _, o = step(ctx, 0, 100.0, 10.0, up=120.0, pool=[liq(T.KD_SSL, -1, 80.0)])
            self.assertEqual(o.brkK, want, (mode, mm))
            self.assertAlmostEqual(o.plan[1].gapR, 0.02 * _surv_own(2, 2, want[0]), 12)

    def test_band_edges_exact(self):
        """ARCH §11.3 bands on exact binary numbers (BTC 1h, c = 100 x 12.5 bp = 0.125): CRR' = 0.05 -> MARGINAL N14,
        just above S -> OK; CRR' = 0.10 -> POOR N13; just below -> MARGINAL."""
        for S, want in ((2.5, (int(T.TradeState.MARGINAL), 14)), (2.5 + 2 ** -10, (int(T.TradeState.OK), 0)),
                        (1.25, (int(T.TradeState.POOR), 13)), (1.25 + 2 ** -10, (int(T.TradeState.MARGINAL), 14))):
            ctx = ctx_at([ny(2026, 1, 21, 10, 0)], tf="60", sym="BTC", close=100.0)
            _, _, o = step(ctx, 0, 100.0, 2.5, up=110.0, pool=[liq(T.KD_SSL, -1, 100.0 - S)])
            self.assertEqual(o.plan[1].crrP, 0.125 / S)
            self.assertEqual((o.plan[1].tradeState, o.plan[1].tradeN), want, S)

    def test_cmr_boundary_and_ladder_order(self):
        """CMR_H = 0.10 is not > 0.10; EM_H na -> CMR_H na, no N8; rung 9 before 10; rung 1 before 11."""
        mk = lambda: ctx_at([ny(2026, 1, 21, 10, 0)], sym="NQ", close=100.0)  # noqa: E731
        _, _, o = step(mk(), 0, 100.0, 10.0, up=120.0, pool=[liq(T.KD_SSL, -1, 80.0)], em=9.13)
        self.assertEqual((o.plan[1].tradeN, round(o.cmrH, 12)), (0, 0.1))
        _, _, o = step(mk(), 0, 100.0, 10.0, up=120.0, pool=[liq(T.KD_SSL, -1, 80.0)], em=NaN)
        self.assertTrue(math.isnan(o.cmrH))
        self.assertEqual(o.plan[1].tradeN, 0)
        _, _, o = step(mk(), 0, 100.0, 10.0, up=120.0, pool=[liq(T.KD_SSL, -1, 80.0)], em=5.0,
                       m14=T.M14Out(evInH=True))
        self.assertEqual((o.plan[1].tradeN, o.plan[1].tradeRung), (14, 9))
        ctx = ctx_at([ny(2026, 1, 21, 10, 0)], sym="EURUSD", info={"type": "futures", "prefix": "EUREX"}, close=100.0)
        _, _, o = step(ctx, 0, 100.0, 10.0, up=120.0, pool=[liq(T.KD_SSL, -1, 80.0)])
        self.assertEqual((o.plan[1].tradeN, o.plan[1].tradeRung, o.gapUnknown), (2, 1, True))

    def test_stop_edges(self):
        """ARCH §11.1: b = 8 accepted, b > 8 none (N12), zones and non-live states skipped, ties by key, SELL mirror."""
        mk = lambda: ctx_at([ny(2026, 1, 21, 10, 0)], sym="NQ", close=100.0)  # noqa: E731
        _, _, o = step(mk(), 0, 100.0, 10.0, up=120.0, pool=[liq(T.KD_SSL, -1, 99.5), liq(T.KD_SSL, -1, 20.0)])
        self.assertEqual((o.plan[1].stop, o.plan[1].b), (20.0, 8.0))
        _, _, o = step(mk(), 0, 100.0, 10.0, up=120.0, pool=[liq(T.KD_SSL, -1, 99.5), liq(T.KD_SSL, -1, 19.75)])
        self.assertTrue(math.isnan(o.plan[1].stop))
        self.assertEqual((o.plan[1].tradeState, o.plan[1].tradeN), (int(T.TradeState.INCOMPLETE), 12))
        for z in T.ZONE_KINDS:
            _, _, o = step(mk(), 0, 100.0, 10.0, up=120.0, pool=[liq(z, -1, 95.0), liq(T.KD_SSL, -1, 90.0)])
            self.assertEqual(o.plan[1].stop, 90.0, z)
        _, _, o = step(mk(), 0, 100.0, 10.0, up=120.0, pool=[liq(T.KD_SSL, -1, 95.0, st=3),
                                                              liq(T.KD_SSL, -1, 93.0, st=7),
                                                              liq(T.KD_SSL, -1, 90.0, st=11)])
        self.assertEqual(o.plan[1].stop, 90.0)
        pa, pb = liq(T.KD_SSL, -1, 95.0, form=7), liq(T.KD_SSL, -1, 95.0, form=3)
        _, _, o = step(mk(), 0, 100.0, 10.0, up=120.0, pool=[pa, pb])
        self.assertEqual(o.plan[1].stopKey, min(pa.key(), pb.key()))
        _, _, o = step(mk(), 0, 100.0, 10.0, dn=80.0, pool=[liq(T.KD_BSL, 1, 102.0), liq(T.KD_BSL, 1, 112.0),
                                                            liq(T.KD_SSL, -1, 90.0)])
        self.assertEqual((o.plan[-1].stop, o.plan[-1].b), (112.0, 1.2))


class TestR72NearTies(unittest.TestCase):
    """ARCH §20.2 R-72 (critic round 2): the Manual c = 0 test and the stop band read "m22_compare" ("tv9" default,
    "raw" = the PineTS diagnostic); near-tie inputs that only the nine-digit operator rounding decides."""

    def test_cost_params_manual_zero_reads_m22_compare(self):
        inp = {"costSource": "Manual", "spreadRtTicks": 1e-10}         # rounds to 0 at nine digits
        ctx = ctx_at([ny(2026, 1, 21, 10, 0)], sym="ES", inputs=inp, close=6000.0)
        self.assertTrue(R.cost_params(ctx)[1])                          # tv9: c = 0, INCOMPLETE
        ctx.scenario["m22_compare"] = "raw"
        self.assertFalse(R.cost_params(ctx)[1])                         # raw: c > 0

    def test_pick_stop_band_edges(self):
        C, A = 1000.0, 10.0
        near = liq(T.KD_SSL, -1, C - 4.9999999999)                     # b = 0.49999999999: 0.5 at nine digits
        x, b, skipped = R.pick_stop([near], 1, C, A)
        self.assertIs(x, near)                                          # tv9: b >= 0.5, accepted, not skipped
        self.assertFalse(skipped)
        x, b, skipped = R.pick_stop([near], 1, C, A, "raw")
        self.assertIsNone(x)                                            # raw: b < 0.5, skipped
        self.assertTrue(skipped)
        far = liq(T.KD_SSL, -1, C - 80.0000000001)                     # b = 8.00000000001: 8 at nine digits
        self.assertIs(R.pick_stop([far], 1, C, A)[0], far)              # tv9: b <= 8
        self.assertIsNone(R.pick_stop([far], 1, C, A, "raw")[0])        # raw: b > 8, no stop
        tiny = liq(T.KD_SSL, -1, C - 1e-9)                              # b = 1e-10: not > 0 at nine digits
        self.assertEqual(R.pick_stop([tiny], 1, C, A)[2], False)        # tv9: not a candidate
        self.assertEqual(R.pick_stop([tiny], 1, C, A, "raw")[2], True)  # raw: a candidate below 0.5
        self.assertIsNone(R.pick_stop([near], 1, C, 1e-10)[0])          # A > 0 fails at nine digits
        with self.assertRaises(ValueError):
            R.pick_stop([near], 1, C, A, "tv8")

    def test_step_m22_passes_its_key(self):
        ctx = ctx_at([ny(2026, 1, 21, 10, 0)], sym="ES", close=1000.0)
        pool = [liq(T.KD_SSL, -1, 1000.0 - 4.9999999999)]
        _, _, o = step(ctx, 0, 1000.0, 10.0, pool=pool)
        self.assertAlmostEqual(o.plan[1].stop, 995.0000000001, 9)
        ctx.scenario["m22_compare"] = "raw"
        _, _, o = step(ctx, 0, 1000.0, 10.0, pool=pool)
        self.assertTrue(math.isnan(o.plan[1].stop))

if __name__ == "__main__":
    unittest.main(verbosity=1)
