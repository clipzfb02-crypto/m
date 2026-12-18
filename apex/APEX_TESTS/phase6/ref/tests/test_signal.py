"""Unit tests of sutr_signal (SUT-R M23 Signal Engine, E14; M24 Alert Engine, E16).

Fixtures are hand-checkable: APEX_MATHEMATICS.md EX-09 (MNQ 5m BUY, net R +0.816 / -1.041) for the O7 arithmetic, the
MATH F-65 hash by hand (tau = 0), and small flat-price bars (close 100, A = 10, tick 0.25) where every distance in the
D/V/C/Q/M checks is exact. Each test names the ARCH / MATH / ruling text it checks; the readings are the AI-S items of
sutr_signal's docstring. Pre-registered statistics are never computed (VALIDATION_PLAN §3).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_signal.py -v
"""
import copy
import math
import os
import re
import sys
import unittest

REF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
if REF not in sys.path:
    sys.path.insert(0, REF)

import numpy as np  # noqa: E402

import sutr_signal as S  # noqa: E402
import sutr_types as T  # noqa: E402
from sutr_types import (AlertClass, ConeStatus, CostState, EventListState, EventTier, LiqState, Mode, Reason,  # noqa
                        ScenState, SidePlan, SignalState, TradeRole, TradeState, TradeStatus, VState)

NaN = float("nan")
T0 = 1_700_000_000_000          # 2023-11-14 22:13:20 UTC
HOUR = 3_600_000
N = Reason


# ---------------------------------------------------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------------------------------------------------

def liq(side, price, kind=None, st=LiqState.ACTIVE, src=T.SRC_SWING, formT=T0, tick=0.25, eq=0, tfSec=3600):
    kind = (T.KD_BSL if side > 0 else T.KD_SSL) if kind is None else kind
    return T.Liq(id=0, kind=kind, src=src, side=side, tfSec=tfSec, price=price, top=price, bottom=price,
                 formT=formT, confT=formT, anchorBar=0, confBar=0, keyTk=int(round(price / tick)), st=int(st),
                 eqCount=eq)


def plan(side, stop, C=100.0, A=10.0, c=0.5, ts=TradeState.OK, crrP=0.02, cs=CostState.ESTIMATED):
    S_ = abs(C - stop) if not math.isnan(stop) else NaN
    return SidePlan(side=side, stop=stop, b=S_ / A if not math.isnan(stop) else NaN, S=S_, c=c, costState=int(cs),
                    crrP=crrP, crrPfix=crrP * 2, rrG=2.0, rrN=1.9, be=0.34, tradeState=int(ts))


def flat_cfg(n=40, mode=Mode.FAST, H=10, px=100.0, tick=0.25, **kw):
    a = np.full(n, px, dtype=float)
    kw.setdefault("placeboCrrP", lambda side, S_, D_: 1.0)        # placebo slots skip unless a test says otherwise
    return S.SigCfg(H=H, mode=int(mode), tick=tick, open=a.copy(), high=a.copy(), low=a.copy(), close=a.copy(),
                    time=np.array([T0 + k * HOUR for k in range(n)], dtype=np.int64), **kw)


def sig(i=20, side=1, close=100.0, T_up=120.0, T_dn=80.0, stop_up=90.0, stop_dn=110.0, cfg=None, **kw):
    """A bar where the BUY side qualifies (a = 2, b = 1, CRR' 0.02, cone NORMAL), leading side `side`."""
    x = S.SigIn(i=i, time=T0 + i * HOUR, tau=(T0 // HOUR) + i, open=close, high=close, low=close, close=close,
                atr=10.0, coneStatus=int(ConeStatus.NORMAL), rangeQ10=95.0, rangeQ90=105.0, cmrH=0.02,
                listState=int(EventListState.OK), leadSide=side,
                best={1: liq(1, T_up) if T_up is not None else None, -1: liq(-1, T_dn) if T_dn is not None else None},
                dAtr={1: (T_up - close) / 10.0 if T_up is not None else NaN,
                      -1: (close - T_dn) / 10.0 if T_dn is not None else NaN},
                approaching={1: True, -1: True},
                plan={1: plan(1, stop_up, C=close), -1: plan(-1, stop_dn, C=close)})
    for k, v in kw.items():
        if not hasattr(x, k):
            raise AttributeError(k)
        setattr(x, k, v)
    if cfg is not None:                   # keep the history arrays consistent with this bar
        cfg.open[i], cfg.high[i], cfg.low[i], cfg.close[i] = x.open, x.high, x.low, x.close
    return x


def reason(x, cfg=None, st=None):
    cfg = cfg or flat_cfg()
    st = st or S.M23StateX()
    return S.m23_core(st, x, cfg).reasonCode


def ex09_trade(side=1):
    """MATH EX-09: MNQ 5m BUY, C 21402.25, T 21450.25, I 21346.25, c = 1.535, S = 56; entry at 21403.00."""
    return S.TradeX(role=int(TradeRole.MARKER), side=side, key=(0, 1, 2), emitT=T0, emitBar=0, H=12, T=21450.25,
                    I=21346.25, c=1.535, S=56.0, C=21402.25, A=10.0, upto=0)


def bars_cfg(rows, tick=0.25, H=12):
    """cfg from explicit (open, high, low, close) rows; bar 0 is the emission bar."""
    o, h, l, c = (np.array([r[k] for r in rows], dtype=float) for k in range(4))
    return S.SigCfg(H=H, mode=int(Mode.FAST), tick=tick, open=o, high=h, low=l, close=c,
                    time=np.array([T0 + k * 300_000 for k in range(len(rows))], dtype=np.int64))


# ---------------------------------------------------------------------------------------------------------------------
# helpers: hash, geometry, formats
# ---------------------------------------------------------------------------------------------------------------------

class TestHelpers(unittest.TestCase):
    def test_placebo_hash_by_hand(self):
        # MATH F-65, tau = 0: h1 = 12,345; h2 = (12,345^2 + 54,321) mod P = 152,453,346 mod 67,108,859 = 18,235,628
        # <= floor(P/2) = 33,554,429 -> side -1
        P = T.PLACEBO_HASH_P
        self.assertEqual((12_345 ** 2 + 54_321) % P, 18_235_628)
        self.assertEqual(S.placebo_side(0), -1)
        self.assertEqual(S.placebo_side(P), -1)           # x = tau mod P
        for tau in (1, 7, 123_456, 29_000_000, 10 ** 9):
            x = tau % P
            h2 = (((x * x + 12_345) % P) ** 2 + 54_321) % P
            self.assertEqual(S.placebo_side(tau), 1 if h2 > P // 2 else -1)

    def test_placebo_geometry(self):
        self.assertEqual(S.placebo_geometry([(1.0, 1.0)] * 29), (2.0, 1.9, True))
        g = [(float(k), float(100 - k)) for k in range(40)]          # last 30: k = 10..39
        a, b, d = S.placebo_geometry(g)
        self.assertFalse(d)
        self.assertEqual(a, (24 + 25) / 2)                            # even count: mean of the two middle values
        self.assertEqual(b, (75 + 76) / 2)

    def test_formats(self):
        self.assertEqual(S.fmt_px(21402.25, 0.25), "21402.25")        # no thousands separator (R-51)
        self.assertEqual(S.fmt_px(21402.3, 0.25), "21402.25")
        self.assertEqual(S.fmt_px(21402.375, 0.25), "21402.50")       # nearest tick, ties up
        self.assertEqual(S.fmt_px(1.1, 1.0), "1")
        self.assertEqual(S.fmt_px(-3.5, 0.5), "−3.5")                 # U+2212
        self.assertEqual(S.fmt_signed(-1.04, 1), "−1.0")
        self.assertEqual(S.fmt_signed(0.04, 1), "+0.0")
        self.assertEqual(S.fmt_num(0.125, 2), "0.13")                 # half away from zero
        self.assertEqual(S.fmt_num(-0.125, 2), "−0.13")
        self.assertEqual(S.fmt_num(NaN), "n/a")
        # New York clock: T0 = 2023-11-14 22:13:20 UTC = 17:13 EST
        self.assertEqual(S.hhmm(T0), "17:13")
        self.assertEqual(S.tf_text(300), "5m")
        self.assertEqual(S.tf_text(3600), "1h")
        self.assertEqual(S.tf_text(86_400), "D")

    def test_level_names(self):
        self.assertEqual(S.level_name(liq(1, 120.0, src=T.SRC_PD), 3600), "PDH")
        self.assertEqual(S.level_name(liq(-1, 80.0, src=T.SRC_ASIA), 3600), "Asia L")
        self.assertEqual(S.level_name(liq(1, 120.0, src=T.SRC_HTF, tfSec=14_400), 3600), "4H swing H")
        self.assertEqual(S.level_name(liq(1, 120.0, kind=T.KD_FVG_DN, tfSec=14_400), 3600), "4H BEFVG")
        self.assertEqual(S.level_name(liq(1, 120.0, eq=1), 3600), "Swing H · EQx2")
        self.assertEqual(S.level_name(None, 3600), "—")


# ---------------------------------------------------------------------------------------------------------------------
# O7 ledger (ARCH §12.8; MATH F-63, EX-09; R-44)
# ---------------------------------------------------------------------------------------------------------------------

class TestN0Text(unittest.TestCase):
    def test_r74_counter(self):
        """ARCH §20.2 R-74: the bar counter while bar_index < 513, else M09's slot counter."""
        self.assertEqual(S.n0_text(412, 2), "warming up 412/513")
        self.assertEqual(S.n0_text(512, None), "warming up 512/513")
        self.assertEqual(S.n0_text(513, 3), "volatility slots 3/5 sessions")
        self.assertEqual(S.n0_text(9000, 4), "volatility slots 4/5 sessions")
        self.assertEqual(S.n0_text(9000, None), "warming up 513/513")


class TestLedger(unittest.TestCase):
    def test_ex09_target(self):
        tr = ex09_trade()
        cfg = bars_cfg([(21402.25,) * 4, (21403.00, 21450.50, 21400.00, 21449.00)])
        self.assertTrue(S.advance_trade(tr, cfg, 1))
        self.assertEqual(tr.status, int(TradeStatus.TARGET))
        self.assertEqual((tr.entry, tr.exit, tr.entryBar, tr.exitBar, tr.bars), (21403.00, 21450.25, 1, 1, 1))
        self.assertAlmostEqual(tr.netR, (47.25 - 1.535) / 56, places=12)
        self.assertEqual(round(tr.netR, 3), 0.816)

    def test_ex09_stop(self):
        tr = ex09_trade()
        cfg = bars_cfg([(21402.25,) * 4, (21403.00, 21404.00, 21346.25, 21350.00)])
        self.assertTrue(S.advance_trade(tr, cfg, 1))
        self.assertEqual(tr.status, int(TradeStatus.STOP))
        self.assertEqual(round(tr.netR, 3), -1.041)

    def test_target_needs_one_tick_through(self):
        tr = ex09_trade()
        cfg = bars_cfg([(21402.25,) * 4, (21403.00, 21450.25, 21400.00, 21449.00),
                        (21449.00, 21450.50, 21440.00, 21441.00)])
        self.assertFalse(S.advance_trade(tr, cfg, 1))                 # high == T: no target
        self.assertEqual(tr.status, int(TradeStatus.OPEN))
        self.assertTrue(S.advance_trade(tr, cfg, 2))                  # high == T + tick
        self.assertEqual((tr.status, tr.exitBar, tr.bars), (int(TradeStatus.TARGET), 2, 2))

    def test_stop_by_touch_on_entry_bar(self):
        tr = ex09_trade()
        cfg = bars_cfg([(21402.25,) * 4, (21403.00, 21403.00, 21346.25, 21350.00)])
        S.advance_trade(tr, cfg, 1)
        self.assertEqual((tr.status, tr.exit, tr.gap), (int(TradeStatus.STOP), 21346.25, False))

    def test_invalid_fill_at_or_beyond(self):
        for op in (21346.25, 21340.00, 21450.25, 21460.00):          # at I, beyond I, at T, beyond T (AI-S7)
            tr = ex09_trade()
            cfg = bars_cfg([(21402.25,) * 4, (op, op + 1, op - 1, op)])
            self.assertTrue(S.advance_trade(tr, cfg, 1))
            self.assertEqual(tr.status, int(TradeStatus.INVALID_FILL), op)
            self.assertTrue(math.isnan(tr.netR))
        tr = ex09_trade()                                             # one tick inside the stop: a valid fill
        cfg = bars_cfg([(21402.25,) * 4, (21346.50, 21347.00, 21346.50, 21347.00)])
        self.assertFalse(S.advance_trade(tr, cfg, 1))
        self.assertEqual(tr.status, int(TradeStatus.OPEN))

    def test_gaps_after_entry_bar(self):
        tr = ex09_trade()
        cfg = bars_cfg([(21402.25,) * 4, (21403.00, 21410.00, 21400.00, 21405.00),
                        (21340.00, 21345.00, 21330.00, 21335.00)])
        S.advance_trade(tr, cfg, 2)
        self.assertEqual((tr.status, tr.exit, tr.gap, tr.exitBar), (int(TradeStatus.STOP), 21340.00, True, 2))
        self.assertAlmostEqual(tr.netR, (21340.00 - 21403.00 - 1.535) / 56)
        tr = ex09_trade()
        cfg = bars_cfg([(21402.25,) * 4, (21403.00, 21410.00, 21400.00, 21405.00),
                        (21450.25, 21455.00, 21449.00, 21452.00)])            # open == T: target gap at the open
        S.advance_trade(tr, cfg, 2)
        self.assertEqual((tr.status, tr.exit, tr.gap), (int(TradeStatus.TARGET), 21450.25, True))

    def test_both_on_one_bar_stop_first(self):
        tr = ex09_trade()
        cfg = bars_cfg([(21402.25,) * 4, (21403.00, 21460.00, 21340.00, 21400.00)])
        S.advance_trade(tr, cfg, 1)
        self.assertEqual((tr.status, tr.tie, tr.exit), (int(TradeStatus.STOP), True, 21346.25))

    def test_time_exit(self):
        tr = ex09_trade()
        tr.H = 3
        rows = [(21402.25,) * 4] + [(21403.00, 21410.00, 21400.00, 21405.00)] * 2 + [(21405, 21410, 21400, 21408.5)]
        cfg = bars_cfg(rows)
        self.assertTrue(S.advance_trade(tr, cfg, 3))
        self.assertEqual((tr.status, tr.exit, tr.exitBar, tr.bars), (int(TradeStatus.TIME), 21408.5, 3, 3))
        self.assertAlmostEqual(tr.netR, (21408.5 - 21403.00 - 1.535) / 56)

    def test_sell_side(self):
        tr = S.TradeX(role=0, side=-1, key=None, emitT=T0, emitBar=0, H=12, T=90.0, I=110.0, c=0.5, S=10.0, C=100.0,
                      A=10.0, upto=0)
        cfg = bars_cfg([(100.0,) * 4, (99.0, 99.5, 90.0, 91.0), (91.0, 92.0, 89.75, 90.0)], tick=0.25)
        self.assertFalse(S.advance_trade(tr, cfg, 1))                 # low == T: no target
        self.assertTrue(S.advance_trade(tr, cfg, 2))                  # low == T - tick
        self.assertEqual(tr.status, int(TradeStatus.TARGET))
        self.assertAlmostEqual(tr.netR, (-(90.0 - 99.0) - 0.5) / 10.0)


# ---------------------------------------------------------------------------------------------------------------------
# scenario display (ARCH §9.5; R-44)
# ---------------------------------------------------------------------------------------------------------------------

class TestScenario(unittest.TestCase):
    def scen(self, H=5):
        return S.ScenX(side=1, key=(0, 1, 2), T=120.0, I=90.0, C_emit=100.0, emitT=T0, emitBar=0, H=H, upto=0)

    def test_states(self):
        for row, want in (((100, 120.25, 99, 100), ScenState.TARGET), ((100, 120.0, 99, 100), ScenState.LIVE),
                          ((100, 101, 90.0, 100), ScenState.INVALIDATED),
                          ((100, 125, 85, 100), ScenState.INVALIDATED)):           # both: stop first
            sc = self.scen()
            S.advance_scen(sc, bars_cfg([(100,) * 4, row]), 1)
            self.assertEqual(sc.state, int(want), row)
        sc = self.scen(H=2)
        S.advance_scen(sc, bars_cfg([(100,) * 4] * 3), 2)
        self.assertEqual((sc.state, sc.endBar), (int(ScenState.EXPIRED), 2))

    def test_invalid_fill_does_not_end_scenario(self):
        # open == T and high == T: the ledger's fill is invalid (AI-S7), the scenario has no trade-through (AI-S8)
        cfg = flat_cfg(n=30)
        st = S.M23StateX()
        S.m23_core(st, sig(i=10, cfg=cfg), cfg)
        cfg.open[11] = cfg.high[11] = 120.0
        out = S.m23_core(st, sig(i=11, cfg=cfg, open=120.0, high=120.0, low=100.0, close=110.0), cfg)
        self.assertEqual([t.status for t in out.closed if t.role == 0], [int(TradeStatus.INVALID_FILL)])
        self.assertEqual(st.scen.state, int(ScenState.LIVE))
        self.assertEqual(out.sgState, 1)
        self.assertEqual(st.invalidByRole[int(TradeRole.MARKER)], 1)


# ---------------------------------------------------------------------------------------------------------------------
# checks N0-N14 (ARCH §12.2, §12.3)
# ---------------------------------------------------------------------------------------------------------------------

class TestChecks(unittest.TestCase):
    def test_base_qualifies_and_emits(self):
        self.assertIsNone(reason(sig()))

    def test_q_data(self):
        self.assertEqual(reason(sig(warm=False)), N.N0_WARMUP)
        self.assertEqual(reason(sig(vState=int(VState.WARMUP))), N.N0_WARMUP)          # Hys-B WARMUP (R-47)
        self.assertEqual(reason(sig(stdChart=False)), N.N1_NONSTANDARD)
        self.assertEqual(reason(sig(costIncomplete=True)), N.N2_COSTS_UNKNOWN)
        self.assertEqual(reason(sig(gapUnknown=True)), N.N2_COSTS_UNKNOWN)              # R-42
        self.assertEqual(reason(sig(integInH=True)), N.N3_DATA_GAP)

    def test_events_n4(self):
        for kw in ({"tierDecision": int(EventTier.A)}, {"tierEntry1": int(EventTier.A_FOMC)},
                   {"tierARemainder": True}):                                           # AI-S25
            self.assertEqual(reason(sig(**kw)), N.N4_EVENT_A, kw)
        self.assertIsNone(reason(sig(tierDecision=int(EventTier.B))))                   # tier B: C-Cost via M22 only

    def test_v(self):
        self.assertEqual(reason(sig(vState=int(VState.EXPANDED))), N.N5_VOL_EXPANDED)
        self.assertIsNone(reason(sig(vState=int(VState.COMPRESSED))))
        # N6: shockAge < ceil(H/4); H = 10 -> 3
        self.assertEqual(reason(sig(shockAge=2)), N.N6_SHOCK)
        self.assertIsNone(reason(sig(shockAge=3)))
        self.assertIsNone(reason(sig(shockAge=None)))
        # an na shock flag on the bar fails V (REG VOL-05; ARCH §7.5 "not VALID -> NOT-PASSED"; volatility EC-3)
        self.assertEqual(reason(sig(shockAge=None, shockValid=False)), N.N6_SHOCK)
        self.assertEqual(reason(sig(shockAge=5, shockValid=False)), N.N6_SHOCK)

    def test_cone_range_needed(self):
        prov = sig(coneStatus=int(ConeStatus.PROVISIONAL))
        self.assertIsNone(reason(prov))
        self.assertEqual(reason(copy.deepcopy(prov), flat_cfg(fullRange=True)), N.N7_NO_RANGE)
        for cs in (ConeStatus.U0, ConeStatus.NONE):                                      # AI-S6
            self.assertEqual(reason(sig(coneStatus=int(cs))), N.N7_NO_RANGE)
            self.assertEqual(reason(sig(coneStatus=int(cs)), flat_cfg(fullRange=True)), N.N7_NO_RANGE)

    def test_horizon(self):
        self.assertIsNone(reason(sig(cmrH=0.10)))                                       # boundary passes
        self.assertEqual(reason(sig(cmrH=0.1001)), N.N8_H_TOO_SHORT)
        self.assertEqual(reason(sig(cmrH=NaN)), N.N8_H_TOO_SHORT)

    def test_target_distance_band(self):
        self.assertIsNone(reason(sig(T_up=102.5)))                                      # a = 0.25
        self.assertEqual(reason(sig(T_up=102.25)), N.N9_NO_TARGET)                      # a = 0.225
        self.assertIsNone(reason(sig(T_up=160.0)))                                      # a = 6
        self.assertEqual(reason(sig(T_up=160.25)), N.N9_NO_TARGET)
        x = sig()
        x.dAtr[1] = NaN
        self.assertEqual(reason(x), N.N9_NO_TARGET)
        x = sig()
        x.best[1].st = int(LiqState.SWEPT)
        self.assertEqual(reason(x), N.N9_NO_TARGET)
        x = sig()
        x.best[1].st = int(LiqState.PARTIAL)
        self.assertIsNone(reason(x))

    def test_no_lead(self):
        self.assertEqual(reason(sig(side=0)), N.N10_NO_LEAD)
        self.assertEqual(reason(sig(side=0, T_up=None, T_dn=None)), N.N9_NO_TARGET)

    def test_approaching_and_stop(self):
        x = sig()
        x.approaching[1] = False
        self.assertEqual(reason(x), N.N11_NOT_APPROACHING)
        self.assertIsNone(reason(sig(stop_up=95.0)))                                    # b = 0.5
        self.assertEqual(reason(sig(stop_up=95.25)), N.N12_NO_STOP)
        self.assertIsNone(reason(sig(stop_up=20.0)))                                    # b = 8
        self.assertEqual(reason(sig(stop_up=19.75)), N.N12_NO_STOP)
        self.assertEqual(reason(sig(stop_up=NaN)), N.N12_NO_STOP)

    def test_cost_states(self):
        x = sig()
        x.plan[1].tradeState = int(TradeState.POOR)
        self.assertEqual(reason(x), N.N13_COST_POOR)
        x.plan[1].tradeState = int(TradeState.MARGINAL)
        self.assertEqual(reason(x), N.N14_COST_MARGINAL)

    def test_first_failure_wins_and_bits_complete(self):
        x = sig(warm=False, cmrH=0.5, coneStatus=int(ConeStatus.NONE))
        x.approaching[1] = False
        st, cfg = S.M23StateX(), flat_cfg()
        out = S.m23_core(st, x, cfg)
        self.assertEqual(out.reasonCode, N.N0_WARMUP)
        self.assertEqual(out.checkBits, {"Q": False, "V": False, "C": False, "D": False, "P": True, "M": True})
        self.assertEqual(out.qualifying, {1: False, -1: False})

    def test_sell_side_checks(self):
        self.assertIsNone(reason(sig(side=-1)))
        x = sig(side=-1)
        x.plan[-1].tradeState = int(TradeState.POOR)
        self.assertEqual(reason(x), N.N13_COST_POOR)
        self.assertIsNone(reason(sig(side=-1, T_up=None)))                              # the other side's T is irrelevant


# ---------------------------------------------------------------------------------------------------------------------
# persistence, FAST, BALANCED (ARCH §12.3-§12.6, §6.3; R-47)
# ---------------------------------------------------------------------------------------------------------------------

class TestFast(unittest.TestCase):
    def test_emission_and_records(self):
        cfg = flat_cfg()
        st = S.M23StateX()
        out = S.m23_core(st, sig(i=20, cfg=cfg), cfg)
        self.assertEqual((out.markEvt, out.sgState, out.reasonCode), (1, 1, None))
        self.assertEqual([t.role for t in out.opened], [int(TradeRole.MARKER), int(TradeRole.MIRROR)])
        mk, mi = out.opened
        self.assertEqual((mk.T, mk.I, mk.S, mk.c, mk.side), (120.0, 90.0, 10.0, 0.5, 1))
        self.assertEqual((mi.T, mi.I, mi.S, mi.side, mi.key), (90.0, 120.0, 20.0, -1, mk.key))      # F-64
        self.assertEqual(st.sm, int(SignalState.LIVE))
        self.assertEqual(out.marker.decBar, 20)
        self.assertEqual(out.marker.emitBar, 20)
        self.assertEqual((out.stopShown, out.crrPShown), (90.0, 0.02))

    def test_marked_cooldown_live(self):
        cfg = flat_cfg(n=60)
        st = S.M23StateX()
        S.m23_core(st, sig(i=20, cfg=cfg), cfg)
        out = S.m23_core(st, sig(i=21, cfg=cfg), cfg)
        # plot 17: N19 while the leading side's scenario is live (ARCH §13.6, R-47), although N15 also fails
        self.assertEqual(out.reasonCode, N.N19_SCENARIO_LIVE)
        self.assertEqual(out.checkBits["P"], False)
        out = S.m23_core(st, sig(i=22, low=90.0, cfg=cfg), cfg)                          # stop touch: scenario ends
        self.assertEqual(out.ended.state, int(ScenState.INVALIDATED))
        self.assertEqual(out.reasonCode, N.N15_LEVEL_MARKED)                            # same key, no scenario live
        out = S.m23_core(st, sig(i=23, T_up=121.0, cfg=cfg), cfg)
        self.assertEqual(out.reasonCode, N.N16_COOLDOWN)                                 # new key, 3 bars after
        self.assertEqual(out.checkBits["P"], False)
        for i in range(24, 26):
            self.assertEqual(S.m23_core(st, sig(i=i, T_up=121.0, cfg=cfg), cfg).reasonCode, N.N16_COOLDOWN)
        out = S.m23_core(st, sig(i=26, T_up=121.0, cfg=cfg), cfg)                        # 26 - 20 = 6: cooldown over
        self.assertEqual((out.markEvt, out.reasonCode), (1, None))
        out = S.m23_core(st, sig(i=27, T_up=122.0, cfg=cfg), cfg)
        self.assertEqual(out.reasonCode, N.N19_SCENARIO_LIVE)                            # the new BUY scenario
        # the SELL side is not blocked by the BUY scenario or the BUY cooldown; its emission replaces the BUY scenario
        out = S.m23_core(st, sig(i=28, side=-1, cfg=cfg), cfg)
        self.assertEqual(out.markEvt, -1)
        self.assertEqual(out.ended.state, int(ScenState.REPLACED))
        self.assertEqual(out.scenEnd, (1, int(ScenState.REPLACED)))

    def test_marked_set_is_fifo_200(self):
        st = S.M23StateX()
        for k in range(201):
            st.marked.append((1, (0, k, 0)))
        self.assertNotIn((1, (0, 0, 0)), st.marked)
        self.assertEqual(len(st.marked), T.MARKED_SET)

    def test_fast_ignores_htf(self):
        self.assertIsNone(reason(sig(Ac=-1.0)))

    def test_new_marker_after_scenario_ends(self):
        cfg = flat_cfg(n=60, H=10)
        st = S.M23StateX()
        S.m23_core(st, sig(i=20, cfg=cfg), cfg)
        cfg.high[30] = 120.25                                                           # TARGET at bar 30
        for i in range(21, 30):
            S.m23_core(st, sig(i=i, T_up=125.0, cfg=cfg), cfg)
        out = S.m23_core(st, sig(i=30, T_up=125.0, high=120.25, cfg=cfg), cfg)
        self.assertEqual(out.ended.state, int(ScenState.TARGET))
        self.assertEqual(out.markEvt, 1)                                                # same bar: new key emits
        self.assertEqual(out.sgState, 1)


class TestBalanced(unittest.TestCase):
    def setUp(self):
        self.cfg = flat_cfg(n=60, mode=Mode.BALANCED)
        self.st = S.M23StateX()

    def step(self, i, **kw):
        return S.m23_core(self.st, sig(i=i, cfg=self.cfg, **kw), self.cfg)

    def test_arm_then_confirm(self):
        o = self.step(20)
        self.assertEqual((o.armed, o.markEvt, o.reasonCode, o.n18), (True, 0, N.N18_CONFIRMING, "confirming"))
        self.assertEqual(self.st.sm, int(SignalState.PENDING))
        self.assertFalse(o.checkBits["M"])
        o = self.step(21, close=100.25)
        self.assertEqual((o.markEvt, o.reasonCode), (1, None))
        self.assertEqual((o.marker.decBar, o.marker.emitBar, o.marker.C, o.marker.T, o.marker.I),
                         (20, 21, 100.0, 120.0, 90.0))                                  # frozen at t
        mk = o.opened[0]
        self.assertEqual((mk.emitBar, mk.S), (21, 10.0))

    def test_confirmation_failures(self):
        cases = [({"close": 100.0}, "close not beyond C_t"),
                 ({"close": 101.0, "high": 120.0}, "T or I touched"),
                 ({"close": 101.0, "low": 90.0}, "T or I touched"),
                 ({"close": 101.0, "tierEntry1": int(EventTier.A)}, "tier-A window on the entry bar t + 2"),
                 ({"close": 101.0, "Ac": -1.0}, "HTF fully opposed"),
                 ({"close": 101.0, "vState": int(VState.EXPANDED)}, "Q or V check"),
                 ({"close": 101.0, "warm": False}, "Q or V check")]
        for kw, why in cases:
            self.setUp()
            self.step(20)
            o = self.step(21, **kw)
            self.assertEqual((o.markEvt, o.pendingFail), (0, why), kw)
            self.assertIsNone(self.st.pending)

    def test_confirmation_tier_b_and_ac_partial_pass(self):
        for kw in ({"tierEntry1": int(EventTier.B)}, {"Ac": -0.667}, {"Ac": NaN}):
            self.setUp()
            self.step(20)
            self.assertEqual(self.step(21, close=101.0, **kw).markEvt, 1, kw)

    def test_non_consecutive_bar_fails(self):
        self.step(20)
        o = self.step(22, close=101.0)
        self.assertEqual((o.markEvt, o.pendingFail), (0, "next bar not an engine bar"))

    def test_no_rearm_until_qp_drops(self):
        self.step(20)
        o = self.step(21, close=100.0)                                                  # fails
        self.assertEqual((o.reasonCode, o.n18, o.armed), (N.N18_CONFIRMING, "failed", False))
        o = self.step(22)                                                               # QP still holds: no re-arm
        self.assertEqual((o.reasonCode, o.armed), (N.N18_CONFIRMING, False))
        o = self.step(23, approaching={1: False, -1: True})                             # QP drops
        self.assertEqual(o.reasonCode, N.N11_NOT_APPROACHING)
        o = self.step(24)                                                               # QP returns: re-arm
        self.assertTrue(o.armed)

    def test_htf_opposed(self):
        self.assertEqual(self.step(20, Ac=-1.0).reasonCode, N.N17_HTF_OPPOSED)
        self.setUp()
        self.assertEqual(self.step(20, side=-1, Ac=1.0).reasonCode, N.N17_HTF_OPPOSED)
        self.setUp()
        self.assertTrue(self.step(20, side=-1, Ac=-1.0).armed)
        self.setUp()
        self.assertTrue(self.step(20, Ac=-0.667).armed)
        self.setUp()
        self.assertTrue(self.step(20, Ac=NaN).armed)

    def test_same_bar_confirm_and_arm_then_replace(self):
        self.step(20)                                                                   # BUY armed
        o = self.step(21, side=-1, close=100.25)                                         # BUY emits, SELL arms
        self.assertEqual((o.markEvt, o.armed, o.reasonCode), (1, True, None))
        self.assertEqual(self.st.sm, int(SignalState.PENDING))                          # PENDING > LIVE (AI-S22)
        self.assertEqual(o.sgState, 1)
        o = self.step(22, side=-1, close=100.0)                                          # SELL: close < C_t = 100.25
        self.assertEqual(o.markEvt, -1)
        self.assertEqual((o.ended.side, o.ended.state), (1, int(ScenState.REPLACED)))
        self.assertEqual(self.st.sm, int(SignalState.LIVE))

    def test_cooldown_measured_at_qualifying_bar(self):
        self.step(20)
        self.step(21, close=100.25)                                                     # emission at 21
        o = self.step(22, T_up=121.0, low=90.0)                                         # BUY scenario invalidated
        self.assertEqual(o.ended.state, int(ScenState.INVALIDATED))
        for i in range(22, 27):
            o = o if i == 22 else self.step(i, T_up=121.0)
            self.assertEqual(o.reasonCode, N.N16_COOLDOWN, i)                           # 26 - 21 = 5 < 6
        o = self.step(27, T_up=121.0)                                                   # 27 - 21 = 6: arms
        self.assertEqual((o.armed, o.reasonCode, o.n18), (True, N.N18_CONFIRMING, "confirming"))

    def test_plot17_while_live_and_complete_M_bit(self):
        # ARCH §13.6 / R-47: N19 while the leading side's scenario is live, whatever else fails
        self.step(20)
        o = self.step(21, close=100.25)                                                 # BUY emits at 21
        o = self.step(22, vState=int(VState.EXPANDED))
        self.assertEqual((o.reasonCode, o.firstFail), (N.N19_SCENARIO_LIVE, N.N5_VOL_EXPANDED))
        o = self.step(23, side=-1, cmrH=0.5)                                            # SELL leads: its own check
        self.assertEqual(o.reasonCode, N.N8_H_TOO_SHORT)

    def test_failed_confirmation_sets_M_bit_with_earlier_failure(self):
        # R-47 "checkBits are evaluated completely": N18 (confirmation failed) also when N5 fails first
        self.step(20)
        o = self.step(21, close=100.25, vState=int(VState.EXPANDED))
        self.assertEqual((o.markEvt, o.pendingFail, o.reasonCode), (0, "Q or V check", N.N5_VOL_EXPANDED))
        self.assertFalse(o.checkBits["M"])
        self.assertTrue(o.checkBits["P"])


class TestPlotsAndPlacebo(unittest.TestCase):
    def test_plots_without_scenario(self):
        x = sig()
        x.approaching[1] = False
        out = S.m23_core(S.M23StateX(), x, flat_cfg())
        self.assertEqual((out.sgState, out.stopShown, out.crrPShown), (0, 90.0, 0.02))
        out = S.m23_core(S.M23StateX(), sig(side=0), flat_cfg())
        self.assertTrue(math.isnan(out.stopShown) and math.isnan(out.crrPShown))

    def test_plots_frozen_while_live(self):
        cfg = flat_cfg()
        st = S.M23StateX()
        S.m23_core(st, sig(i=20, cfg=cfg), cfg)
        x = sig(i=21, cfg=cfg, side=-1)
        x.plan[-1].tradeState = int(TradeState.POOR)
        out = S.m23_core(st, x, cfg)
        self.assertEqual((out.sgState, out.stopShown, out.crrPShown), (1, 90.0, 0.02))

    def placebo_bar(self, crr):
        H = 10
        cfg = flat_cfg(H=H, placeboCrrP=crr)
        tau = (T0 // HOUR) + 20
        tau -= tau % H                                                                   # a slot
        x = sig(i=20, side=0, tau=tau, cfg=cfg)
        return S.M23StateX(), x, cfg

    def test_placebo_slot_opens_with_default_geometry(self):
        seen = []
        st, x, cfg = self.placebo_bar(lambda s, S_, D_: seen.append((s, S_, D_)) or 0.01)
        out = S.m23_core(st, x, cfg)
        self.assertTrue(out.placeboSlot and out.placeboOpened)
        tr = out.opened[-1]
        s = S.placebo_side(x.tau)
        self.assertEqual((tr.role, tr.side, tr.defaultGeom), (int(TradeRole.PLACEBO), s, True))
        self.assertAlmostEqual(tr.T, 100.0 + s * 2.0 * 10.0)
        self.assertAlmostEqual(tr.I, 100.0 - s * 1.9 * 10.0)
        self.assertEqual(seen, [(s, 19.0, 20.0)])                       # R-88: S = b A, D = a A

    def test_placebo_skips_and_needs_api(self):
        st, x, cfg = self.placebo_bar(lambda s, S_, D_: 0.05)                                # not < 0.05
        out = S.m23_core(st, x, cfg)
        self.assertTrue(out.placeboSlot and not out.placeboOpened)
        self.assertEqual(st.placeboSkipped, 1)
        st, x, cfg = self.placebo_bar(None)
        with self.assertRaises(NotImplementedError):
            S.m23_core(st, x, cfg)
        st, x, cfg = self.placebo_bar(lambda s, S_, D_: 0.0)
        x.tau += 1                                                                       # not a slot
        self.assertFalse(S.m23_core(st, x, cfg).placeboSlot)
        st, x, cfg = self.placebo_bar(lambda s, S_, D_: 0.0)
        x.tierDecision = int(EventTier.B)                                                # tier-B window: skipped
        self.assertFalse(S.m23_core(st, x, cfg).placeboOpened)

    def test_ring_order_and_cap(self):
        cfg = flat_cfg(n=40)
        st = S.M23StateX()
        a = S.TradeX(role=0, side=1, key=None, emitT=T0, emitBar=10, H=10, T=120.0, I=90.0, c=0.0, S=10.0, upto=10)
        b = S.TradeX(role=0, side=1, key=None, emitT=T0, emitBar=10, H=10, T=101.0, I=90.0, c=0.0, S=10.0, upto=10)
        a.seq, b.seq = 0, 1
        st.openTrades[:] = [a, b]
        cfg.high[12] = 101.25                                                            # b: target at bar 12
        cfg.low[13] = 90.0                                                               # a: stop at bar 13
        x = sig(i=14, side=0, cfg=cfg)                                                   # bars 11-14 applied at once
        out = S.m23_core(st, x, cfg)
        self.assertEqual([r.exitBar for r in out.closed], [12, 13])                      # (exit bar, open order)
        self.assertEqual(list(st.closed[0]), [b, a])
        st = S.M23StateX()
        st.openTrades[:] = [S.TradeX(role=2, side=1, key=None, emitT=T0, emitBar=30, H=10, T=200.0, I=1.0, c=0.0,
                                     S=99.0, upto=30) for _ in range(T.LEDGER_OPEN_MAX)]
        S.m23_core(st, sig(i=31, cfg=cfg), cfg)                                          # marker + mirror open
        self.assertEqual(st.capHits, 2)
        self.assertEqual(len(st.openTrades), T.LEDGER_OPEN_MAX + 2)                      # never dropped


# ---------------------------------------------------------------------------------------------------------------------
# M24 (ARCH §14; R-51; R-5)
# ---------------------------------------------------------------------------------------------------------------------

def alert_in(m23=None, **kw):
    a = S.AlertIn(i=20, time=T0 + 20 * HOUR, tick=0.25, ticker="NQ1!", tfText="1h", tfSec=3600, H=10,
                  mode=int(Mode.FAST), toggles={int(c): True for c in AlertClass}, m23=m23 or S.M23OutX(),
                  close=100.0, atr=10.0, timeOf=lambda b: T0 + b * HOUR)
    for k, v in kw.items():
        if not hasattr(a, k):
            raise AttributeError(k)
        setattr(a, k, v)
    return a


def marker_out(fixed=False):
    cfg = flat_cfg(fixed=fixed)
    out = S.m23_core(S.M23StateX(), sig(i=20, cfg=cfg), cfg)
    return out


def ev(key, side, toSt, rankPrev=None, wasBest=False):
    return T.LifeEvent(key=key, side=side, fromSt=int(LiqState.TOUCHED), toSt=int(toSt), wasBest=wasBest,
                       rankPrev=rankPrev)


class TestMessages(unittest.TestCase):
    def test_qualified_message(self):
        o = marker_out()
        msg = S.msg_qualified(o.marker, alert_in(o))
        lines = msg.split("\n")
        self.assertTrue(lines[0].startswith("APEX ▲ QUALIFIED BUY STATE (not an edge) [L4] · NQ1! 1h · 100.00"))
        self.assertIn("→ Swing H 120.00 (+2.0 ATR) · stop 90.00 (−1.0 ATR) · CRR′ 0.02 OK (est.)", lines[1])
        self.assertIn("R:R 2.00 gross / 1.90 net · break-even 0.34 [L2]", lines[1])
        self.assertIn("(E2) [provisional].", lines[2])
        self.assertIn("Here: record: collecting (n = 0) [R].", lines[2])
        self.assertIn("Range 10b: 95.00–105.00 [L2]. Events: none in horizon. FAST H10.", lines[3])
        self.assertNotIn(",", msg.replace("Events: ", "").split("Tested:")[0])          # no thousands separator
        o = marker_out(fixed=True)
        self.assertIn("CRR′fix 0.04 OK", S.msg_qualified(o.marker, alert_in(o)))       # AI-S19

    def test_every_class_message_has_tag_and_not_an_edge(self):
        st = S.M24StateX()
        sc = S.ScenX(side=1, key=(0, 480, T0), T=120.0, I=90.0, C_emit=100.0, emitT=T0, emitBar=10, H=10,
                     state=int(ScenState.INVALIDATED), endBar=14)
        o = marker_out()
        o.ended = sc
        st.prevBest = {1: ((0, 480, T0), "PDH", 120.0, 74), -1: None}
        st.names[(1, 360, T0)] = "Asia L"
        a = alert_in(o, newLead={1: True, -1: False}, best={1: liq(1, 121.0), -1: None}, dAtr={1: 2.1, -1: NaN},
                     tradedBest={1: True, -1: False},
                     events=[ev((0, 480, T0), 1, LiqState.REJECTED, rankPrev=1, wasBest=True),
                             ev((1, 360, T0), -1, LiqState.RECLAIMED, rankPrev=None)],
                     aheadA30=True, dqBlockedNow=["costs"], newIfvg=True)
        cand = S.candidate_events(st, a)
        classes = [c for c, _, _, _ in cand]
        self.assertEqual(sorted(classes), [1, 3, 7, 8, 9, 10, 11, 13, 14, 15])
        for c, _, _, m in cand:
            self.assertIn(S.TAG[c], m, c)
            if c <= 12:
                self.assertIn("(not an edge)", m, c)
            self.assertIsNone(re.search(r"-\d", m), c)                                  # U+2212, never "-"
        msg = dict((c, m) for c, _, _, m in cand)
        self.assertIn("stop 90.00 touched at the", msg[3])
        self.assertIn("ended: invalidated", msg[7])
        self.assertIn("Swing H 121.00 (+2.1 ATR) · DS —", msg[8])
        self.assertIn("PDH 120.00 (+2.0 ATR) · DS 74 (rank)", msg[9])
        self.assertIn("PDH 120.00 (+2.0 ATR) · DS 74 (rank) · rejected", msg[10])
        self.assertIn("Asia L 90.00 (−1.0 ATR) · unranked", msg[11])

    def test_provisional_flag_kept(self):
        self.assertIn("[provisional]", S.TESTED_TEXT)
        for c, (title, text) in S.ALERTCOND.items():
            self.assertIn(S.TAG[c], text)
            if c <= 12:
                self.assertIn("(not an edge)", text)


class TestM24(unittest.TestCase):
    def test_single_bundle_priority_and_dedupe(self):
        st = S.M24StateX()
        o = marker_out()
        o.ended = S.ScenX(side=-1, key=(1, 1, 1), T=80.0, I=110.0, C_emit=100.0, emitT=T0, emitBar=10, H=10,
                          state=int(ScenState.INVALIDATED), endBar=20)
        a = alert_in(o, newLead={1: True, -1: False}, best={1: liq(1, 120.0), -1: None}, dAtr={1: 2.0, -1: NaN},
                     tradedBest={1: True, -1: False})
        st.prevBest = {1: ((0, 470, T0), "Swing H", 117.5, None), -1: None}
        out = S.m24_core(st, a)
        bundles = [e for e in out.alerts if e.type == "alert"]
        self.assertEqual(len(bundles), 1)
        self.assertEqual(bundles[0].freq, "once_per_bar_close")
        self.assertEqual(bundles[0].classes, (3, 1, 7, 8, 9))                            # 3 before 1; 9 right after 8
        conds = sorted(int(e.id.split("_")[1]) for e in out.alerts if e.type == "alertcondition")
        self.assertEqual(conds, [1, 3, 7, 8, 9])
        self.assertEqual(out.classMask, sum(1 << (c - 1) for c in (1, 3, 7, 8, 9)))
        self.assertEqual(out.levelKey, o.marker.key)                                     # first keyed class: 1
        # the same events again (T+ of t-1 unchanged): every class deduped
        st.prevBest = {1: ((0, 470, T0), "Swing H", 117.5, None), -1: None}
        out2 = S.m24_core(st, a)
        self.assertEqual(out2.alerts, [])
        self.assertEqual(out2.classMask, 0)

    def test_toggles_gate_only_the_bundle(self):
        st = S.M24StateX()
        o = marker_out()
        tg = {int(c): False for c in AlertClass}
        out = S.m24_core(st, alert_in(o, toggles=tg))
        self.assertEqual([e.type for e in out.alerts], ["alertcondition"])
        self.assertEqual(out.alerts[0].id, "alertcondition_1")

    def test_dq_suffix_once(self):
        st = S.M24StateX()
        out = S.m24_core(st, alert_in(marker_out(), dq={"price": int(T.DQ.OK), "costs": int(T.DQ.DEGRADED)},
                                      newIfvg=True))
        msg = [e for e in out.alerts if e.type == "alert"][0].message
        self.assertTrue(msg.endswith(" · DQ: costs DEGRADED"))
        self.assertEqual(msg.count("DQ:"), 1)

    def test_lifecycle_selection_r5(self):
        st = S.M24StateX()
        evs = [ev((0, 1, 1), 1, LiqState.RECLAIMED, rankPrev=2), ev((0, 2, 1), 1, LiqState.REJECTED, rankPrev=1),
               ev((0, 3, 1), 1, LiqState.ACCEPTED, rankPrev=None)]
        self.assertEqual(S.select_life_event(evs, 1).key, (0, 2, 1))
        out = S.m24_core(st, alert_in(events=evs))
        self.assertEqual([e.classes for e in out.alerts if e.type == "alert"], [(10,)])  # one event per side
        # an unranked sweep (destination 8) is not class 10; the selection does not fall through to another class
        st = S.M24StateX()
        evs = [ev((0, 1, 1), 1, LiqState.REJECTED, rankPrev=None), ev((0, 2, 1), 1, LiqState.CONSUMED, rankPrev=None)]
        self.assertEqual(S.m24_core(st, alert_in(events=evs)).alerts, [])
        # ties by the smaller key; unranked after ranked
        evs = [ev((0, 9, 1), -1, LiqState.ACCEPTED, rankPrev=None), ev((0, 5, 1), -1, LiqState.RECLAIMED, rankPrev=3),
               ev((0, 4, 1), -1, LiqState.SWEPT, rankPrev=3)]
        self.assertEqual(S.select_life_event(evs, -1).key, (0, 4, 1))
        self.assertIsNone(S.select_life_event(evs, 1))

    def test_scenario_classes(self):
        for state, cls in ((ScenState.TARGET, (4, 7)), (ScenState.EXPIRED, (6, 7)), (ScenState.REPLACED, (5,))):
            st = S.M24StateX()
            o = S.M23OutX()
            o.ended = S.ScenX(side=1, key=(0, 1, 1), T=120.0, I=90.0, C_emit=100.0, emitT=T0, emitBar=10, H=10,
                              state=int(state), endBar=20)
            out = S.m24_core(st, alert_in(o))
            self.assertEqual([e.classes for e in out.alerts if e.type == "alert"], [cls], state)

    def test_class_13_15_keys_per_bar(self):
        st = S.M24StateX()
        self.assertEqual(len(S.m24_core(st, alert_in(aheadA30=True)).alerts), 2)
        self.assertEqual(S.m24_core(st, alert_in(aheadA30=True)).alerts, [])            # same bar time: deduped
        self.assertEqual(len(S.m24_core(st, alert_in(aheadA30=True, time=T0 + 21 * HOUR)).alerts), 2)


class _Ctx:
    def __init__(self, prov, tog):
        self.inputs = T.Inputs(provSweep=prov)
        self.inputs.alerts[int(AlertClass.PROVISIONAL_SWEEP)] = tog
        self.sym = T.SymbolInfo(ticker="NQ1!", tickerid="CME_MINI:NQ1!", root="NQ", prefix="CME_MINI", type="futures",
                                mintick=0.25, pointvalue=20.0, timezone="America/New_York", session="")
        self.tfSec = 3600


class TestLive(unittest.TestCase):
    def test_provisional_sweep_gating(self):
        es = T.EngineState()
        es.m17 = T.M17State(bestUp=liq(1, 120.0))
        live = T.M06Live(provSweepLive={1: True, -1: False})
        self.assertEqual(S.live_m24(_Ctx(False, True), es, None, live), [])
        self.assertEqual(S.live_m24(_Ctx(True, False), es, None, live), [])
        out = S.live_m24(_Ctx(True, True), es, None, live)
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0].type, out[0].freq), ("alert", "once_per_bar"))
        self.assertTrue(out[0].message.startswith("PROVISIONAL · APEX liquidity sweep ▲"))
        self.assertIn("(not an edge) [L3]", out[0].message)
        self.assertEqual(S.live_m24(_Ctx(True, True), es, None, T.M06Live()), [])


class TestGapUnknown(unittest.TestCase):
    def test_r42_reading(self):
        m22 = T.M22Out()
        self.assertFalse(S.gap_unknown(m22))
        m22.plan[1] = plan(1, 90.0, ts=TradeState.INCOMPLETE)
        m22.plan[1].tradeReason = "gap risk unknown: no session template"
        self.assertTrue(S.gap_unknown(m22))
        m22.plan[1].costState = int(CostState.INCOMPLETE)                               # cost model first: N2 anyway
        self.assertFalse(S.gap_unknown(m22))
        m22 = T.M22Out(gapUnknown=True)                                                 # the M22 flag (R-42)
        self.assertTrue(S.gap_unknown(m22))


# ---------------------------------------------------------------------------------------------------------------------
# cross-check with the Phase 5 O7 reference (independent verification, 2026-12-10; written from the same ARCH text)
# ---------------------------------------------------------------------------------------------------------------------

def _ref_s15():
    p5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
    if p5 not in sys.path:
        sys.path.insert(0, p5)
    try:
        import ref_s15_o7
    except ImportError:                                  # pragma: no cover - the Phase 5 reference is in the repo
        return None
    return ref_s15_o7


class TestCrossCheck(unittest.TestCase):
    def setUp(self):
        self.R = _ref_s15()
        if self.R is None:                               # pragma: no cover
            self.skipTest("apex/APEX_TESTS/phase5/ref/ref_s15_o7.py not importable")

    def test_o7_matches_ref_s15_with_engine_skips(self):
        # ARCH §12.8 / R-44 / MATH F-63: SUT-R's bar-by-bar record, advanced with random engine skips, equals
        # ref_s15_o7.o7_trade (status, exit bar, fill, exit, net R, tie, gap) on a seeded random walk
        R = self.R
        rng = np.random.default_rng(11)
        n, tick = 3000, 0.25
        c = 1000.0 + np.cumsum(rng.choice([-1.0, 1.0], n) * rng.choice([0.25, 0.5, 1.0, 2.5], n))
        o = c - rng.choice([-1.0, 1.0], n) * rng.choice([0.0, 0.25, 0.5, 4.0], n)
        h = np.maximum(o, c) + rng.choice([0.0, 0.25, 1.0, 3.0], n)
        l = np.minimum(o, c) - rng.choice([0.0, 0.25, 1.0, 3.0], n)
        st = {R.TARGET: int(TradeStatus.TARGET), R.STOP: int(TradeStatus.STOP), R.TIME: int(TradeStatus.TIME),
              R.INVALID: int(TradeStatus.INVALID_FILL)}
        cfg = S.SigCfg(H=1, mode=int(Mode.FAST), tick=tick, open=o, high=h, low=l, close=c,
                       time=np.arange(n, dtype=np.int64))
        seen = set()
        for k in range(3000):
            H = int(rng.choice([1, 2, 5, 20, 60]))
            bar = int(rng.integers(5, n - H - 2))
            side = int(rng.choice([1, -1]))
            Tp = round((c[bar] + side * rng.uniform(0.5, 12.0)) / tick) * tick
            I = round((c[bar] - side * rng.uniform(0.5, 12.0)) / tick) * tick
            Sx, cost = abs(c[bar] - I), 0.6
            tr = S.TradeX(role=0, side=side, key=(0, 0, 0), emitT=0, emitBar=bar, H=H, T=Tp, I=I, c=cost, S=Sx,
                          upto=bar)
            i, done = bar, False
            while not done and i < bar + H:
                i = min(bar + H, i + int(rng.choice([1, 1, 2, 7])))
                done = S.advance_trade(tr, cfg, i)
            ref = R.o7_trade(o, h, l, c, bar, side, Tp, I, cost, Sx, H, tick)
            self.assertEqual(int(tr.status), st[ref["status"]], (k, bar, side, Tp, I, H))
            self.assertEqual(tr.exitBar, ref["exitBar"], k)
            seen.add(int(tr.status))
            if ref["status"] != R.INVALID:
                self.assertEqual((tr.entry, tr.exit, int(tr.tie), int(tr.gap)),
                                 (ref["fill"], ref["exit"], ref["tie"], ref["gap"]), k)
                self.assertAlmostEqual(tr.netR, ref["netR"], delta=1e-12)
        self.assertEqual(seen, {int(s) for s in st.values()})          # every status reached

    def test_placebo_hash_matches_ref_s15(self):
        rng = np.random.default_rng(5)
        for tau in list(range(500)) + [int(v) for v in rng.integers(0, 10 ** 12, 2000)]:
            self.assertEqual(S.placebo_side(tau), int(self.R.placebo_side(tau)), tau)
            self.assertEqual(S.placebo_side(tau), self.R.placebo_side_float(float(tau)), tau)


# ---------------------------------------------------------------------------------------------------------------------
# R-72: nine-digit operand rounding of every float operator of M23 / M24 (ARCH §20.2 R-72, MATH §0.3; AI-S35).
# Each near tie sits 3e-10 from a boundary: under "tv9" (default) the rounded operands tie, under "raw" they do not.
# ---------------------------------------------------------------------------------------------------------------------

class _Sc:
    def __init__(self, **sc):
        self.scenario = sc


class TestR72(unittest.TestCase):
    E = 3e-10

    def test_pine_cmp(self):
        self.assertTrue(S.pine_cmp(0.1 + self.E, "<=", 0.1))
        self.assertFalse(S.pine_cmp(0.1 + self.E, "<=", 0.1, "raw"))
        self.assertTrue(S.pine_cmp(0.1 + 6e-10, ">", 0.1))                    # 6e-10 rounds to 1e-9: no tie
        for op in ("<", "<=", ">", ">=", "==", "!="):
            self.assertFalse(S.pine_cmp(NaN, op, 1.0), op)                    # na operand: false (`!=` too)
            self.assertFalse(S.pine_cmp(1.0, op, None), op)
        self.assertTrue(S.pine_cmp(-self.E, "==", 0.0))
        with self.assertRaises(ValueError):
            S.pine_cmp(1.0, "<", 2.0, "tv8")

    def test_keys(self):
        self.assertEqual((S.m23_compare(_Sc()), S.m24_compare(_Sc())), ("tv9", "tv9"))
        self.assertEqual(S.m23_compare(_Sc(m23_compare="raw")), "raw")
        self.assertEqual(S.m24_compare(_Sc(m24_compare="raw")), "raw")
        with self.assertRaises(ValueError):
            S.m23_compare(_Sc(m23_compare="round9"))
        with self.assertRaises(ValueError):
            S.init_m24(_Sc(m24_compare=1))

    def test_horizon_n8(self):                                                # CMR_H <= 0.10
        self.assertIsNone(reason(sig(cmrH=0.10 + self.E)))
        self.assertEqual(reason(sig(cmrH=0.10 + self.E), flat_cfg(cmp="raw")), N.N8_H_TOO_SHORT)

    def test_bands_n9_n12(self):                                              # 0.25 <= a <= 6; 0.5 <= b <= 8
        for side_a, want in ((6.0 + self.E, N.N9_NO_TARGET), (0.25 - self.E, N.N9_NO_TARGET)):
            x = sig()
            x.dAtr[1] = side_a
            self.assertIsNone(reason(copy.deepcopy(x)))
            self.assertEqual(reason(x, flat_cfg(cmp="raw")), want)
        for b in (0.5 - self.E, 8.0 + self.E):
            x = sig()
            x.plan[1].b = b
            self.assertIsNone(reason(copy.deepcopy(x)))
            self.assertEqual(reason(x, flat_cfg(cmp="raw")), N.N12_NO_STOP)

    def test_o7_touch_and_open(self):
        I = 21346.25
        for mode, want in (("tv9", int(TradeStatus.STOP)), ("raw", int(TradeStatus.OPEN))):
            tr = ex09_trade()                                                 # low = I + 3e-10: a touch under tv9
            cfg = bars_cfg([(21402.25,) * 4, (21403.00, 21404.00, I + self.E, 21350.00)])
            cfg.cmp = mode
            S.advance_trade(tr, cfg, 1)
            self.assertEqual(tr.status, want, mode)
        for mode, want in (("tv9", int(TradeStatus.INVALID_FILL)), ("raw", int(TradeStatus.OPEN))):
            tr = ex09_trade()                                                 # open = I + 3e-10: at I under tv9
            op = I + self.E
            cfg = bars_cfg([(21402.25,) * 4, (op, op + 1, op, op + 0.5)])
            cfg.cmp = mode
            S.advance_trade(tr, cfg, 1)
            self.assertEqual(tr.status, want, mode)
        # the target needs high >= T + tick: T + tick - 3e-10 is a trade-through under tv9 only
        self.assertEqual(S.bar_stop_target(1, 21450.50 - self.E, 21400.0, I, 21450.25, 0.25), (False, True))
        self.assertEqual(S.bar_stop_target(1, 21450.50 - self.E, 21400.0, I, 21450.25, 0.25, "raw"), (False, False))
        self.assertTrue(S.stop_hit_open(-1, 110.0 - self.E, 110.0))
        self.assertFalse(S.stop_hit_open(-1, 110.0 - self.E, 110.0, "raw"))
        self.assertTrue(S.target_hit_open(1, 120.0 - self.E, 120.0))
        self.assertFalse(S.target_hit_open(1, 120.0 - self.E, 120.0, "raw"))

    def test_scenario_stop(self):
        for mode, want in (("tv9", ScenState.INVALIDATED), ("raw", ScenState.LIVE)):
            sc = S.ScenX(side=1, key=(0, 1, 2), T=120.0, I=90.0, C_emit=100.0, emitT=T0, emitBar=0, H=5, upto=0)
            cfg = bars_cfg([(100,) * 4, (100, 101, 90.0 + self.E, 100)])
            cfg.cmp = mode
            S.advance_scen(sc, cfg, 1)
            self.assertEqual(sc.state, int(want), mode)

    def test_confirm_close_beyond(self):                                     # F-62 s·(C_t+1 − C_t) > 0
        for mode, want in (("tv9", (False, "close not beyond C_t")), ("raw", (True, ""))):
            cfg = flat_cfg(mode=Mode.BALANCED, cmp=mode)
            p = S.Pending(snap=S.snapshot(sig(i=20, cfg=cfg), 1, cfg))
            x = sig(i=21, close=100.0 + self.E, cfg=cfg)
            self.assertEqual(S.confirm(p, x, cfg), want, mode)

    def test_snapshot_a_positive(self):                                      # A > 0 before a = |T − C| / A
        x = sig(atr=self.E)
        self.assertTrue(math.isnan(S.snapshot(x, 1, flat_cfg()).a))
        self.assertTrue(math.isnan(S.snapshot(x, 1, flat_cfg()).b))
        self.assertAlmostEqual(S.snapshot(x, 1, flat_cfg(cmp="raw")).a, 20.0 / self.E)

    def test_net_r_needs_s_positive(self):
        for mode, nan in (("tv9", True), ("raw", False)):
            tr = ex09_trade()
            tr.S = self.E
            cfg = bars_cfg([(21402.25,) * 4, (21403.00, 21450.50, 21400.00, 21449.00)])
            cfg.cmp = mode
            S.advance_trade(tr, cfg, 1)
            self.assertEqual(math.isnan(tr.netR), nan, mode)

    def test_m24_distance(self):                                             # A <= 0 -> "(n/a ATR)"
        self.assertEqual(S._dist(110.0, alert_in(atr=self.E)), "(n/a ATR)")
        self.assertNotEqual(S._dist(110.0, alert_in(atr=self.E, cmp="raw")), "(n/a ATR)")
        self.assertEqual(S._dist(110.0, alert_in()), "(+1.0 ATR)")


if __name__ == "__main__":
    unittest.main()
