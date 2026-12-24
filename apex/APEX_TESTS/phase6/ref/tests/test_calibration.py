"""Unit tests of sutr_calibration.py (SUT-R M21 Calibration Engine). stdlib unittest; `python -I`.

Hand-computed fixtures cite the ARCH / MATH section they check. Section 3 cross-checks the provider, driven bar by bar
as the engine schedules it (E2 resolve, E15 issue on confirmed dataOK bars), against the Phase 5 reference
ref_s12_calib.run_engine (path A) on real windows, both fed the same probe stream (ref_s12.surrogate_issuer: a
SURROGATE pool, not APEX's candidates) and the same M01 / M09 / M12 inputs: every compared value is bit-identical.
Section 4 checks that the engine's M12 session bucket equals MATH F-45's bar-open rule (ref_s12.session_bucket)
across DST changes. No pre-registered statistic is computed or printed (VALIDATION_PLAN §3).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_calibration.py
"""
import math
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ref_s12_calib as S12  # noqa: E402
import refcommon as rc  # noqa: E402
import sutr_calibration as C  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_foundation as F  # noqa: E402
import sutr_ranking as R  # noqa: E402
import sutr_sessions as SS  # noqa: E402
import sutr_types as T  # noqa: E402
import sutr_volatility as V  # noqa: E402

HOUR = 3_600_000
TAU0 = 399_600                      # bar 0's tau: a multiple of 600 = lcm(24, 40, 50) (block / slope boundaries)
TF_STR = {"1h": "60", "5m": "5", "4h": "240"}
O1, O2A, O5, O6, O7 = (int(T.Outcome.O1), int(T.Outcome.O2A), int(T.Outcome.O5), int(T.Outcome.O6),
                       int(T.Outcome.O7))
ACTIVE = int(T.LiqState.ACTIVE)
NaN = float("nan")


# =====================================================================================================================
# Fixtures
# =====================================================================================================================
def synth_ctx(n, H=5, tf="1h", high=None, low=None, inputs=None, sym="BTC", terc=1.0):
    """Synthetic crypto bars (no session breaks): tau(i) = TAU0 + i (1h). close 100, high 100.5, low 99.5 unless
    given. Phase A series the M21 steps read are set directly: hiH/loH from series_m21, holeBar none, warm =
    bar >= 513 (F-07), m09_terc constant (test fixtures, not SUT-R)."""
    tf_ms = int(TF_STR[tf]) * 60_000
    t = (TAU0 + np.arange(n, dtype=np.int64)) * tf_ms
    c = np.full(n, 100.0)
    h = np.full(n, 100.5) if high is None else np.asarray(high, float)
    lo = np.full(n, 99.5) if low is None else np.asarray(low, float)
    df = pd.DataFrame({"time": t, "open": c, "high": h, "low": lo, "close": c, "volume": np.ones(n)})
    inp = {"style": "Custom", "horizon": str(H), **(inputs or {})}
    ctx = E.build_context(df, {"symbol": sym, "tf": TF_STR[tf]}, True, inp, E.Registry())
    ctx.series.update(C.series_m21(ctx))
    ctx.series["holeBar"] = np.zeros(n, dtype=bool)
    ctx.series["gapBar"] = np.zeros(n, dtype=bool)
    ctx.series["warm"] = np.arange(n) >= T.WARMUP_BARS
    ctx.series["m09_terc"] = np.full(n, float(terc))
    return ctx


_ids = iter(range(1, 10 ** 9))


def liq(side, P, d, pPrior, st=ACTIVE):
    j = next(_ids)
    return T.Liq(id=j, kind=0, src=0, side=side, tfSec=3600, price=float(P), top=float(P), bottom=float(P), formT=j,
                 confT=0, anchorBar=0, confBar=0, keyTk=j, st=st, dAtr=float(d), pPrior=float(pPrior))


class Drv:
    """Drives M21 alone as the engine schedules it: E2 resolve_m21 then E15 issue_m21 on each engine bar."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.es = T.EngineState()
        self.es.m21 = C.init_m21(ctx)
        self.res, self.iss = {}, {}

    @property
    def st(self):
        return self.es.m21

    def bar(self, i, cands=None, m17=None, sess=T.SB_OTHER, g=1):
        ctx = self.ctx
        bar = T.BarView(ctx, i)
        bo = T.BarOutputs(i=i)
        bo.m01 = T.M01Out(warm=bool(ctx.series["warm"][i]), integInH=False, integShareH=0.0)
        bo.m12 = T.M12Out(sessBucket=sess)
        r = C.resolve_m21(ctx, self.es, bar, bo)
        bo.m09 = T.M09Out(g=g)
        if m17 is None:
            m17 = T.M17Out(probeCands=dict(cands or {}))
        bo.m17 = m17
        s = C.issue_m21(ctx, self.es, bar, bo)
        self.res[i], self.iss[i] = r, s
        return r, s

    def run(self, lo, hi, plan=None, engine=None):
        for i in range(lo, hi):
            if engine is not None and not engine(i):
                continue
            self.bar(i, **((plan or {}).get(i, {})))


# =====================================================================================================================
# 1. Pure pieces: constants, statistics (hand-computed), series
# =====================================================================================================================
class TestConstantsAndStatistics(unittest.TestCase):
    def test_ex21_nq_1h_h60(self):
        # MATH EX-21 / F-47 / F-48 (R-40): NQ 1h, H 60: S_p 5, W_cal 10,000, W_blk 240 bars, W_blkTau ceil(240/0.68)
        # = 353 tau units (CME rho 0.68, ARCH §10.4), B_max ceil(10,000/240) + 3 = 45, pending 14 (12 + 1) = 182.
        df = rc.load(("NQ", "1h"), bars=600)
        ctx = E.build_context(df, {"symbol": "NQ", "tf": "60"}, True, None, E.Registry())
        st = C.init_m21(ctx)
        self.assertEqual((st.H, st.S_p, st.W_cal, st.W_blkTau, st.B_max, st.pendingMax, st.sessApplies),
                         (60, 5, 10_000, 353, 45, 182, True))
        self.assertEqual(ctx.hc.W_blk, 240)

    def test_constants_equal_reference(self):
        # AC-6: ctx.hc (sutr_types.derive_constants) = ref_s12.horizon_constants on the charts used below.
        for sym, tf, bars, inp in (("NQ", "1h", 600, None), ("NQ", "1h", 600, {"wCal": 5000}), ("ES", "5m", 600, None),
                                   ("BTC", "1h", 600, None), ("NQ", "4h", 600, None),
                                   ("BTC", "1h", 600, {"style": "Custom", "horizon": "5", "wCal": 20000})):
            df = rc.load((sym, tf), bars=bars)
            ctx = E.build_context(df, {"symbol": sym, "tf": TF_STR[tf]}, True, inp, E.Registry())
            ref = S12.horizon_constants(ctx.H, ctx.tfSec, S12._template_of(sym), W_cal=ctx.hc.W_cal)
            st = C.init_m21(ctx)
            self.assertEqual((st.S_p, st.W_cal, st.W_blkTau, st.B_max, st.pendingMax),
                             (ref["S_p"], ref["W_cal"], ref["W_blk_tau"], ref["B_max"], ref["pending_bound"]),
                             f"{sym} {tf} {inp}")
            self.assertEqual(float(ctx.hc.W_blk), float(ref["W_blk"]))
            self.assertEqual(st.sessApplies, ctx.tfSec <= 3600)

    def test_custom_h5_daily_floor(self):
        # ARCH §10.4 floor W_blk >= ceil(W_cal / 250): Custom H 5 on 4h with W_cal 20,000 -> W_blk 80, B_max 253.
        ctx = synth_ctx(600, H=5, tf="4h", inputs={"wCal": 20000})
        st = C.init_m21(ctx)
        self.assertEqual(ctx.hc.W_blk, 80)
        self.assertEqual(st.B_max, 253)
        self.assertFalse(st.sessApplies)                       # (e') only on charts <= 1h (ARCH §10.5)

    def test_ex18_oe50_and_pav(self):
        # MATH EX-18 / F-50: n_b 200, K_b 130, E_b 120 -> shift (130 - 120)/(50 + 200) = +0.040.
        raw, proj = S12.oe50_shifts([200] + [0] * 6, [130] + [0] * 6, [120] + [0] * 6)
        self.assertAlmostEqual(raw[0], 0.04, places=15)
        # weighted PAV, non-increasing (ARCH §10.3): bucket 1 empty (shift 0, weight 50) below bucket 2's +0.04
        # (weight 250) -> both pooled at (0 x 50 + 0.04 x 250) / 300 = 1/30.
        raw, proj = S12.oe50_shifts([0, 200, 0, 0, 0, 0, 0], [0, 130, 0, 0, 0, 0, 0], [0, 120, 0, 0, 0, 0, 0])
        np.testing.assert_allclose(proj, [1 / 30, 1 / 30, 0, 0, 0, 0, 0], rtol=0, atol=1e-15)

    def test_ex19_u_and_ex20_interval(self):
        # MATH EX-19: u(10) 11.56, u(100) 30.38, u(1,000) 103.50, u(10,000) 359.35 (rho 10, alpha 0.05).
        for v, want in ((10, 11.56), (100, 30.38), (1000, 103.50), (10000, 359.35)):
            self.assertAlmostEqual(S12.u_cs(v), want, places=2)
        # MATH EX-20 / F-53 through the read API: p 0.64, n_b 900, deff 5 -> +-7.0 pp; n_b 2,000 -> 5.0 (floor);
        # n_b 3,000, deff 2 -> 5.0.
        es = T.EngineState()
        es.m21 = C.M21StateX()
        es.m21.nbSnap = [900.0, 2000.0, 3000.0, 0.0, 0.0, 0.0, 0.0]
        es.m21.deffSnap = 5.0
        self.assertAlmostEqual(C.k4_half(es, O1, 1, 0.64), 1.96 * math.sqrt(5 * 0.64 * 0.36 / 900), places=15)
        self.assertAlmostEqual(round(C.k4_half(es, O5, 1, 0.64), 3), 0.070, places=12)
        self.assertEqual(C.k4_half(es, O1, 2, 0.64), 0.05)
        es.m21.deffSnap = 2.0
        self.assertEqual(C.k4_half(es, O1, 3, 0.64), 0.05)
        self.assertTrue(math.isnan(C.k4_half(es, O1, 4, 0.64)))          # n_b = 0 -> na
        es.m21.deffSnap = NaN
        self.assertTrue(math.isnan(C.k4_half(es, O1, 1, 0.64)))          # deff na (G < 2) -> na

    def test_series_hiH_loH(self):
        # ARCH §10.2: hiH = ta.highest(high, H) includes the current bar; na until H values exist.
        ctx = synth_ctx(10, H=5, high=[1, 3, 2, 7, 4, 5, 6, 1, 1, 1], low=[5, 4, 6, 3, 9, 9, 9, 9, 2, 9])
        s = C.series_m21(ctx)
        self.assertTrue(np.isnan(s["hiH"][:4]).all() and np.isnan(s["loH"][:4]).all())
        self.assertEqual(s["hiH"][4:].tolist(), [7, 7, 7, 7, 6, 6])
        self.assertEqual(s["loH"][4:].tolist(), [3, 3, 3, 3, 2, 2])
        # na highs are skipped by the Pine window (AC-9; refcommon window 'nonna')
        h = np.array([1, 3, np.nan, 2, 5, 4, 1, 1, 1, 1], float)
        ctx = synth_ctx(10, H=3, high=h, inputs={"style": "Custom", "horizon": "5"})
        ctx.H = 3
        got = C.series_m21(ctx)["hiH"]
        np.testing.assert_array_equal(got, rc.highest(h, 3, window="nonna"))
        self.assertEqual(got[3], 3.0)                                    # bars 0, 1, 3 (the na bar skipped)


# =====================================================================================================================
# 2. The engine steps on hand-built probe streams
# =====================================================================================================================
class TestResolution(unittest.TestCase):
    def setUp(self):
        n = 560
        h, lo = np.full(n, 100.5), np.full(n, 99.5)
        h[513], lo[513] = 110.0, 90.0          # the issue bar is outside (t0, t0 + H] (ARCH §10.2)
        h[516] = 101.0                         # max high over bars 514..518
        lo[515] = 99.0                         # min low over bars 514..518
        h[519], lo[519] = 120.0, 80.0          # after the window
        self.ctx = synth_ctx(n, H=5, high=h, low=lo)
        self.c = {(1, 2): liq(1, 101.0, 1.0, 0.6), (1, 3): liq(1, 100.75, 1.5, 0.5),
                  (-1, 2): liq(-1, 99.0, 1.0, 0.4), (-1, 3): liq(-1, 99.25, 1.5, 0.3)}

    def test_strict_trade_through_and_window(self):
        d = Drv(self.ctx)
        m17 = T.M17Out(probeCands=self.c, bestUp=self.c[(1, 2)], bestDn=None)
        d.bar(512, cands=self.c)                                         # not warm: no issue (ARCH §10.2, E0)
        self.assertFalse(d.iss[512].issueBar)
        self.assertEqual(d.iss[512].nIssued, 0)
        d.bar(513, m17=m17)
        self.assertTrue(d.iss[513].issueBar)                              # S_p = 1
        self.assertEqual([(p.side, p.b) for p in d.iss[513].probes], [(1, 2), (1, 3), (-1, 2), (-1, 3)])
        self.assertEqual([p.role for p in d.iss[513].probes], [1, 0, 0, 0])   # plain M17Out: role 1 = bestUp
        for i in range(514, 518):
            d.bar(i)
            self.assertEqual(d.res[i].nResolved, 0, i)                    # resolves exactly H bars after issue
        d.bar(518)
        r = d.res[518]
        self.assertEqual(r.nResolved, 4)
        # O5 / O1 strict (ARCH §10.1): 101.0 == P -> 0; 101.0 > 100.75 -> 1; 99.0 == P -> 0; 99.0 < 99.25 -> 1
        self.assertEqual([(x.status, x.y, x.lag) for x in r.records], [(0, 0, 0), (0, 1, 0), (0, 0, 0), (0, 1, 0)])
        st = d.st
        a = st.acc
        # ARCH §10.4 statistics (hand): n 4, k 2, S = -0.6 + 0.5 - 0.4 + 0.7 = 0.2, SV = .24 + .25 + .24 + .21
        self.assertEqual((a[S12.I_N], a[S12.I_K]), (4.0, 2.0))
        self.assertAlmostEqual(a[S12.I_S], 0.2, places=15)
        self.assertAlmostEqual(a[S12.I_SV], 0.94, places=15)
        ib2, ib3 = S12.I_BUCKET + 3, S12.I_BUCKET + 6
        self.assertEqual(a[ib2:ib2 + 2].tolist(), [2.0, 0.0])
        self.assertAlmostEqual(a[ib2 + 2], 1.0, places=15)                  # E_2 = 0.6 + 0.4 (sum p_prior)
        self.assertEqual(a[ib3:ib3 + 2].tolist(), [2.0, 2.0])
        self.assertAlmostEqual(a[ib3 + 2], 0.8, places=15)
        self.assertEqual(a[S12.I_DISTINCT], 1.0)                          # one issue bar
        self.assertEqual(a[S12.I_ROLE], 1.0)                              # role-1 subset n
        self.assertAlmostEqual(a[S12.I_ROLE + 1], -0.6, places=15)
        it1 = S12.I_TERC + 3                                              # tercile 1 (g frozen at issue)
        self.assertEqual(a[it1], 4.0)
        self.assertEqual(a[S12.I_SESS + 3 * T.SB_OTHER], 4.0)
        self.assertEqual(len(st.ring), 1)
        self.assertEqual(st.ring[0].idx, (TAU0 + 513) // st.W_blkTau)      # block = floor(tau0 / W_blkTau)
        self.assertEqual((st.ring[0].first, st.ring[0].last), (513.0, 513.0))
        # OE50 + PAV (F-50, AI-2), hand: raw b2 = (0 - 1.0)/52, b3 = (2 - 0.8)/52; b1 0 (weight 50) < pooled b2-b3
        # -> b1..b3 pooled: (0 x 50 - 1.0 + 1.2) / 154 = 0.2/154; b4..b7 = 0.
        self.assertTrue(r.updated)
        np.testing.assert_allclose(r.oeShiftRaw, [0, -1 / 52, 1.2 / 52, 0, 0, 0, 0], rtol=0, atol=1e-15)
        np.testing.assert_allclose(r.oeShift, [0.2 / 154] * 3 + [0] * 4, rtol=0, atol=1e-15)
        for b in (1, 2, 3):
            self.assertEqual(C.f_shift(d.es, O5, b), r.oeShift[b - 1])
            self.assertEqual(C.f_shift(d.es, O1, b), r.oeShift[b - 1])     # AC-2
        # a probe issued after this E2 freezes pDisp = clamp(pPrior + shift_b) (F-50; edge E-1)
        d.bar(519, cands={(1, 2): liq(1, 130.0, 1.0, 0.5), (-1, 7): liq(-1, 60.0, 6.0, 0.995)})
        p1, p2 = d.iss[519].probes
        self.assertEqual(p1.pDisp, 0.5 + r.oeShift[1])
        self.assertEqual(p2.pDisp, 0.99)                                   # clamp (ARCH §10.3)
        self.assertEqual(p2.b, 7)                                          # b = 7 includes d = 6 (F-44)
        self.assertEqual(d.res[519].calN, 4)
        self.assertEqual(d.res[519].nPending, 0)
        self.assertEqual(d.iss[519].nPending, 2)

    def test_gap_windows_kept(self):
        # ARCH §10.2: GAP windows are kept (only HOLE discards); M21 never reads gapBar.
        self.ctx.series["gapBar"][515] = True
        d = Drv(self.ctx)
        d.bar(513, cands=self.c)
        for i in range(514, 519):
            d.bar(i)
        self.assertEqual([x.status for x in d.res[518].records], [0, 0, 0, 0])

    def _one(self, engine, hole=()):
        ctx = synth_ctx(1000, H=5)
        for j in hole:
            ctx.series["holeBar"][j] = True
        d = Drv(ctx)
        d.bar(513, cands={(1, 2): liq(1, 101.0, 1.0, 0.6)})
        d.run(514, 1000, engine=engine)
        return d, [x for r in d.res.values() for x in r.records]

    def test_late_and_hole(self):
        # ARCH §10.2 / §4.2 E2: a non-engine due bar -> the first later engine bar resolves with lag = j' - H;
        # lag <= 400 kept, > 400 discarded (code 1, late first, D8); a HOLE on a bar in bar0+1..bar0+H discards
        # (code 2, MATH F-46); a HOLE on the issue bar itself does not.
        d, rec = self._one(lambda i: i >= 918)                       # 918 - 513 - 5 = 400
        self.assertEqual([(x.status, x.lag) for x in rec], [(C.STATUS_KEPT, 400)])
        self.assertEqual(d.st.cnt["resolved"], 1)
        d, rec = self._one(lambda i: i >= 919)
        self.assertEqual([(x.status, x.lag, x.y) for x in rec], [(C.STATUS_LATE, 401, None)])
        self.assertEqual((d.st.discarded, d.st.cnt["discLate"], d.res[919].nDiscarded), (1, 1, 1))
        self.assertEqual(d.st.acc[S12.I_N], 0.0)
        for hole, want in (((516,), C.STATUS_HOLE), ((518,), C.STATUS_HOLE), ((514,), C.STATUS_HOLE),
                           ((513,), C.STATUS_KEPT), ((519,), C.STATUS_KEPT)):
            d, rec = self._one(None, hole)
            self.assertEqual(rec[0].status, want, hole)
        d, rec = self._one(lambda i: i >= 919, hole=(516,))         # both: late is tested first (D8)
        self.assertEqual(rec[0].status, C.STATUS_LATE)
        self.assertEqual(d.st.cnt["discHole"], 0)


class TestIssue(unittest.TestCase):
    def test_stride_tau_not_bar_index(self):
        # ARCH §10.2: issue when tau mod S_p = 0 (H 20 -> S_p 2), tau = floor(time / tf_ms), never bar_index; and
        # only from bar 513 (E0 warm). tau(i) = TAU0 + i here, then a 1-hour hole shifts tau's parity.
        n = 560
        tf_ms = HOUR
        t = (TAU0 + np.arange(n, dtype=np.int64)) * tf_ms
        t[520:] += tf_ms                                             # skip one hour after bar 519
        c = np.full(n, 100.0)
        df = pd.DataFrame({"time": t, "open": c, "high": c + 0.5, "low": c - 0.5, "close": c, "volume": np.ones(n)})
        ctx = E.build_context(df, {"symbol": "BTC", "tf": "60"}, True, {"horizon": "20"}, E.Registry())
        ctx.series.update(C.series_m21(ctx))
        ctx.series["holeBar"] = np.zeros(n, dtype=bool)
        ctx.series["warm"] = np.arange(n) >= T.WARMUP_BARS
        ctx.series["m09_terc"] = np.full(n, NaN)
        d = Drv(ctx)
        self.assertEqual(d.st.S_p, 2)
        flags = {}
        for i in range(510, 526):
            d.bar(i, cands={(1, 2): liq(1, 200.0, 1.0, 0.5)})
            flags[i] = d.iss[i].issueBar
            self.assertEqual(d.iss[i].nIssued, 1 if flags[i] else 0)
        self.assertEqual([i for i in flags if flags[i]], [514, 516, 518, 521, 523, 525])

    def test_role1_r64_and_pdisp_check(self):
        # R-64 / F-45: role 1 = T_sigma in its own bucket (M17OutX.role1), challenger periods included; M21 checks
        # the candidates (AC-12) and M17's pDispByKey (AC-14) and counts, never repairs.
        ctx = synth_ctx(600, H=5)
        d = Drv(ctx)
        Tp = liq(1, 103.0, 1.6, 0.55)                    # T+ in bucket 3, not the nearest there
        near = liq(1, 101.0, 1.3, 0.6)
        x1 = liq(1, 100.6, 0.3, 0.7)
        m = R.M17OutX(bestUp=Tp, probeCands={(1, 3): Tp, (1, 1): x1}, role1={1: Tp.key(), -1: None})
        m.pDispByKey = {Tp.key(): 0.55, x1.key(): 0.7}
        d.bar(513, m17=m)
        self.assertEqual([(p.b, p.role, p.key) for p in d.iss[513].probes], [(1, 0, x1.key()), (3, 1, Tp.key())])
        self.assertEqual((d.iss[513].pDispMismatch, d.iss[513].candViolations), (0, 0))
        m = R.M17OutX(bestUp=Tp, probeCands={(1, 3): near}, role1={1: near.key(), -1: None})   # role 1 not T
        m.pDispByKey = {near.key(): 0.123}
        d.bar(514, m17=m)
        self.assertEqual(d.iss[514].pDispMismatch, 1)
        self.assertEqual(d.st.cnt["candRole1NotT"], 1)
        bad = liq(1, 101.0, 1.3, 0.6, st=int(T.LiqState.SWEPT))
        d.bar(515, cands={(1, 2): bad})                   # wrong state and wrong bucket key (1.3 -> b 3)
        self.assertEqual((d.st.cnt["candBadState"], d.st.cnt["candBadBucket"]), (1, 1))
        self.assertEqual(d.iss[515].nIssued, 1)

    def test_na_prior_and_frozen_fields(self):
        ctx = synth_ctx(600, H=5)
        d = Drv(ctx)
        d.bar(513, cands={(1, 2): liq(1, 101.0, 1.0, NaN), (-1, 4): liq(-1, 98.0, 2.0, 0.3)}, sess=T.SB_NY, g=None)
        self.assertEqual(d.iss[513].skippedNaPrior, 1)                      # AC-13
        (p,) = d.iss[513].probes
        self.assertEqual((p.side, p.b, p.P, p.d, p.pPrior, p.pDisp, p.tau0, p.bar0, p.issueT, p.g, p.s, p.role),
                         (-1, 4, 98.0, 2.0, 0.3, 0.3, TAU0 + 513, 513, (TAU0 + 513) * HOUR, None, T.SB_NY, 0))
        self.assertEqual(len(d.st.pending), 1)
        for i in range(514, 519):
            d.bar(i)
        a = d.st.acc                                   # g na: no tercile cell; session NY cell
        self.assertEqual(a[S12.I_TERC:S12.I_TERC + 9].tolist(), [0.0] * 9)
        self.assertEqual(a[S12.I_SESS + 3 * T.SB_NY], 1.0)


class TestBlocksAndGate(unittest.TestCase):
    def test_close_then_window_eviction(self):
        # ARCH §10.4 / D2 / D3 with W_cal 5,000 (input), H 5, crypto 1h: W_blk = max(10, min(max(20, 24), 200)) = 24
        # (floor ceil(5,000/250) = 20 does not bind), W_blkTau = 24, block of tau0 = TAU0 + 513 is
        # [TAU0 + 504, TAU0 + 528): it closes on the first engine bar with tau >= TAU0 + 528 (bar 528) once no pending
        # probe was issued before that end, and leaves the window when t - 513 > 5,000 (bar 5,514).
        ctx = synth_ctx(5600, H=5, inputs={"wCal": 5000})
        d = Drv(ctx)
        self.assertEqual((d.st.W_blkTau, d.st.W_cal), (24, 5000))
        d.bar(513, cands={(1, 2): liq(1, 101.0, 1.0, 0.6), (-1, 2): liq(-1, 99.0, 1.0, 0.4)})
        d.run(514, 530)
        st = d.st
        close_bar = next(i for i in sorted(d.res) if d.res[i].closedNow)
        self.assertEqual(close_bar, 528)
        self.assertEqual(d.res[527].G, 0)
        self.assertEqual(d.res[528].G, 1)
        # the closed block's variance terms [S_g^2, S_g N_g, N_g^2] (§10.4 running sums): group "all" has
        # S_g = (0 - 0.6) + (0 - 0.4) = -1.0, N_g = 2 -> [1, -2, 4]; the running sums hold exactly that.
        self.assertAlmostEqual(d.res[528].calS, -1.0, places=15)
        np.testing.assert_allclose(st.ring[0].terms[0], [1.0, -2.0, 4.0], rtol=0, atol=1e-15)
        np.testing.assert_array_equal(st.Q, st.ring[0].terms)
        d.run(530, 5600)
        evict_bar = next(i for i in sorted(d.res) if d.res[i].evictedWinNow)
        self.assertEqual(evict_bar, 5514)
        self.assertEqual((d.res[5513].nBlk, d.res[5513].G, d.res[5513].calN), (1, 1, 2))
        self.assertEqual((d.res[5514].nBlk, d.res[5514].G, d.res[5514].calN), (0, 0, 0))
        self.assertEqual(st.evicted, 1)
        self.assertEqual(float(np.max(np.abs(st.acc))), 0.0)
        self.assertEqual(float(np.max(np.abs(st.Q))), 0.0)

    def test_close_waits_for_the_fifo_head(self):
        # D2: a block closes only once the FIFO head was issued at or after its end. With a probe issued on every
        # bar and H 5, the head after E2 of bar t is the probe of bar t - 4, so the block [504, 528) closes at
        # t = 532 (head issued at 528), not at 528.
        ctx = synth_ctx(600, H=5, inputs={"wCal": 5000})
        d = Drv(ctx)
        plan = {i: {"cands": {(1, 2): liq(1, 1000.0, 1.0, 0.5)}} for i in range(513, 540)}
        d.run(513, 560, plan=plan)
        self.assertEqual(next(i for i in sorted(d.res) if d.res[i].closedNow), 532)
        self.assertEqual(d.st.ring[0].closedBar, 532)

    def test_full_ring_hard_guard(self):
        # ARCH §10.4 hard guard: when a block opens on a full ring the oldest block is evicted and counted.
        ctx = synth_ctx(700, H=5, inputs={"wCal": 5000})
        d = Drv(ctx)
        d.st.B_max = 2
        plan = {b: {"cands": {(1, 2): liq(1, 1000.0, 1.0, 0.5)}} for b in (513, 513 + 24, 513 + 48)}
        d.run(513, 600, plan=plan)
        st = d.st
        self.assertEqual(st.cnt["evictFull"], 1)
        self.assertEqual(len(st.ring), 2)
        self.assertEqual(st.acc[S12.I_N], 2.0)
        au = C.audit_window(st)
        self.assertEqual((au["G"], au["sorted"], au["size"], au["synced"]), (True, True, True, True))
        self.assertLessEqual(max(au["accDiff"], au["QDiff"]), 1e-12)       # running sums vs a full recompute
        self.assertEqual(C.flat_ring(st).shape, (2 * T.BLOCK_STRIDE,))

    def test_gate_wiring_and_read_apis(self):
        ctx = synth_ctx(600, H=5)
        d = Drv(ctx)
        d.bar(513, cands={(1, 2): liq(1, 101.0, 1.0, 0.6)})
        for i in range(514, 519):
            d.bar(i)
        r = d.res[518]
        self.assertTrue(r.updated)
        self.assertIs(r.gate["O1"], r.gate["O5"])                         # AC-1: one gate per H
        g = r.gate["O5"]
        for k in ("a", "c", "d", "e", "e2", "f", "g", "deff", "n", "S", "V", "k4On", "bits"):
            self.assertIn(k, g)
        self.assertFalse(g["a"])                                           # 1 record: clause (a) fails
        self.assertTrue(math.isnan(g["V"]) and math.isnan(r.calDeff))      # G < 2 -> V na (D4)
        self.assertEqual(r.gBucket, {b: False for b in range(1, 8)})       # deff na -> (g) false
        self.assertFalse(r.k4On)
        self.assertEqual(d.st.gate, {O1: 0, O5: 0})
        self.assertEqual((C.f_isK4(d.es, O1), C.f_isK4(d.es, O5), C.f_isK4(d.es, O2A)), (False, False, False))
        d.st.k4On = True                                                    # the API reads the state
        self.assertEqual((C.f_isK4(d.es, O1), C.f_isK4(d.es, O5), C.f_isK4(d.es, O2A)), (True, True, False))
        with self.assertRaises(ValueError):
            C.f_isK4(d.es, O6)
        with self.assertRaises(ValueError):
            C.f_shift(d.es, O2A, 1)
        for b in (0, 8, None, 2.5, True):
            with self.assertRaises(ValueError):
                C.f_shift(d.es, O5, b)
        with self.assertRaises(ValueError):
            C.k4_half(d.es, O7, 1, 0.5)
        with self.assertRaises(NotImplementedError) as cm:                  # AC-3
            C.k4_half(d.es, O1, 1)
        self.assertIn("p", str(cm.exception))
        self.assertEqual(C.f_shift(T.EngineState(m21=T.M21State()), O5, 3), 0.0)   # base state readable
        for f, args in ((C.f_shift, (O5, 3)), (C.f_isK4, (O1,)), (C.k4_half, (O1, 3, 0.5))):   # AC-19
            with self.assertRaises(NotImplementedError):
                f(T.EngineState(), *args)

    def test_session_clause_and_na_tercile(self):
        # ARCH §10.5 (e): a na tercile at E2 fails (e) (bit 8 clear); (e') is True (bit 16) on a 4h chart where it
        # does not apply.
        ctx = synth_ctx(600, H=5, tf="4h", terc=NaN)
        d = Drv(ctx)
        d.bar(513, cands={(1, 2): liq(1, 1000.0, 1.0, 0.5)})
        d.run(514, 519)
        bits = d.res[518].gateBits
        self.assertEqual(bits & 8, 0)
        self.assertEqual(bits & 16, 16)

    def test_missing_inputs_raise(self):
        ctx = synth_ctx(600, H=5)
        del ctx.series["m09_terc"]
        d = Drv(ctx)
        d.bar(513, cands={(1, 2): liq(1, 1000.0, 1.0, 0.5)})
        d.run(514, 518)
        with self.assertRaises(NotImplementedError) as cm:
            d.bar(518)
        self.assertIn("m09_terc", str(cm.exception))
        ctx = synth_ctx(600, H=5)
        del ctx.series["holeBar"]
        with self.assertRaises(NotImplementedError):
            Drv(ctx).bar(513)
        with self.assertRaises(TypeError):
            C.resolve_m21(ctx, T.EngineState(m21=T.M21State()), T.BarView(ctx, 0), T.BarOutputs(i=0))

    def test_engine_contract(self):
        # sutr_engine: the provider resolves through the registry; outputs are the declared types.
        reg = E.Registry()
        for name in ("series_m21", "init_m21", "resolve_m21", "issue_m21", "f_shift", "f_isK4", "k4_half"):
            self.assertIs(reg.fn("M21", name), getattr(C, name))
        self.assertTrue(issubclass(C.M21ResolveOutX, T.M21ResolveOut))
        self.assertTrue(issubclass(C.M21IssueOutX, T.M21IssueOut))
        self.assertTrue(issubclass(C.M21StateX, T.M21State))
        st = C.M21StateX()
        self.assertEqual((len(st.acc), st.gate, st.shift), (T.BLOCK_STATS, {O1: 0, O5: 0}, [0.0] * 7))


# =====================================================================================================================
# 3. Cross-check with ref_s12_calib.run_engine on real windows (bit-identical)
# =====================================================================================================================
def _same(a, b):
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    eq = (np.isnan(a) & np.isnan(b)) | (a == b)
    bad = np.flatnonzero(~eq)
    return len(bad) == 0, (int(bad[0]) if len(bad) else None)


def real_run(sym, tf, bars=None, skip=None, inputs=None):
    """SUT-R's real Phase A series (M02, M01, M12, M09, M21) on a real window, the ref_s12 surrogate probe stream
    run through ref_s12.run_engine with the same engine / warm / hole / tercile / session arrays, and the same probe
    stream (as M17 probe candidates per issue bar) through the SUT-R provider."""
    df = rc.load((sym, tf), bars=bars, skip=skip)
    ctx = E.build_context(df, {"symbol": sym, "tf": TF_STR[tf]}, True, inputs, E.Registry())
    for f in (F.series_m02, F.series_m01, SS.series_m12, V.series_m09, C.series_m21):
        ctx.series.update(f(ctx))
    S = ctx.series
    H, tf_ms, tf_s = ctx.H, ctx.tfMs, ctx.tfSec
    sess = S12.session_bucket(ctx.time)
    p = {"compare": "raw"}
    bars_ = S12.build_bars(df, tf_ms, sym, p, terc=S["m09_terc"], hole=S["holeBar"])
    hole_own = bars_["hole_own"]
    bars_.update(engine=np.asarray(S["dataOK"], bool), warm=np.asarray(S["warm"], bool), sess=sess)
    consts = S12.horizon_constants(H, tf_s, bars_["template"], W_cal=ctx.hc.W_cal)
    cls = S12.s3.symbol_constants(sym, tf_ms).get("assetClass") or "OTHER"
    research = S12.s10.prior_cell(S12.s10.prior_cell_static(cls, tf_s, H), bars_["lvr"]).astype(bool)
    issuer = S12.surrogate_issuer(bars_, H, research, p)
    ref = S12.run_engine(bars_, consts, p, issuer=issuer)
    probes = ref["probes"]
    plan = {}
    for b0, grp in probes.groupby("bar0", sort=True):
        cands, best = {}, {1: None, -1: None}
        for row in grp.itertuples(index=False):
            x = liq(int(row.side), float(row.P), float(row.d), float(row.pPrior))
            cands[(int(row.side), int(row.b))] = x
            if int(row.role) == 1:
                best[int(row.side)] = x
        plan[int(b0)] = T.M17Out(probeCands=cands, bestUp=best[1], bestDn=best[-1])
    es = T.EngineState()
    es.m21 = C.init_m21(ctx)
    res, iss = {}, {}
    terc = S["m09_terc"]
    for i in range(ctx.n):
        if not (bool(ctx.confirmed[i]) and bool(S["dataOK"][i])):
            continue
        bar = T.BarView(ctx, i)
        bo = T.BarOutputs(i=i)
        bo.m01 = T.M01Out(warm=bool(S["warm"][i]), integInH=False, integShareH=0.0)
        bo.m12 = T.M12Out(sessBucket=int(sess[i]))
        res[i] = C.resolve_m21(ctx, es, bar, bo)
        bo.m09 = T.M09Out(g=None if np.isnan(terc[i]) else int(terc[i]))
        bo.m17 = plan.get(i, T.M17Out())
        iss[i] = C.issue_m21(ctx, es, bar, bo)
    return {"ctx": ctx, "ref": ref, "res": res, "iss": iss, "es": es, "hole_own": hole_own, "consts": consts}


class TestCrossCheckReference(unittest.TestCase):
    COLS = (("calN", "n"), ("calK", "k"), ("calS", "S"), ("calSV", "SV"), ("calV", "V"), ("calDeff", "deff"),
            ("G", "G"), ("nBlk", "nBlk"), ("span", "span"), ("gateBits", "gateBits"), ("k4On", "k4On"),
            ("driftFired", "driftFired"))

    def check(self, sym, tf, bars=None, skip=None, inputs=None, want_evict=False):
        run = real_run(sym, tf, bars, skip, inputs)
        ref, res, iss, es = run["ref"], run["res"], run["iss"], run["es"]
        pb = ref["perbar"]
        eng = sorted(res)
        self.assertEqual(eng, np.flatnonzero(pb["engine"].to_numpy() == 1).tolist(), f"{sym} {tf} engine bars")
        rv = pb.iloc[eng]
        for mine, theirs in self.COLS:
            got = [float(getattr(res[i], mine)) for i in eng]
            self.assertEqual(_same(got, rv[theirs]), (True, None), f"{sym} {tf} {mine}")
        self.assertEqual(_same([iss[i].nPending for i in eng], rv["pend"]), (True, None), f"{sym} {tf} pend")
        for b in range(7):
            self.assertEqual(_same([res[i].oeShift[b] for i in eng], rv[f"shift{b + 1}"]), (True, None),
                             f"{sym} {tf} shift{b + 1}")
            self.assertEqual(_same([res[i].oeShiftRaw[b] for i in eng], rv[f"shiftRaw{b + 1}"]), (True, None))
        cum = np.cumsum([res[i].discLate for i in eng])
        self.assertEqual(_same(cum, rv["discLate"]), (True, None))
        cum = np.cumsum([res[i].discHole for i in eng])
        self.assertEqual(_same(cum, rv["discHole"]), (True, None))
        cum = np.cumsum([res[i].evictedWinNow for i in eng])
        self.assertEqual(_same(cum, rv["evictWin"]), (True, None))
        self.assertEqual(_same([float(res[i].updated) for i in eng], rv["upd"]), (True, None))
        # probes: same order, same frozen fields, same outcome
        mine = [p for i in eng for p in iss[i].probes]
        pr = ref["probes"]
        self.assertEqual(len(mine), len(pr))
        self.assertEqual(_same([p.pDisp for p in mine], pr["pDisp"]), (True, None), "pDisp frozen at issue")
        self.assertEqual([(p.bar0, p.side, p.b, p.role, p.s, -1 if p.g is None else p.g) for p in mine],
                         list(zip(pr["bar0"], pr["side"], pr["b"], pr["role"], pr["s"], pr["g"])))
        out = {}
        for i in eng:
            for x in res[i].records:
                out[id(x.probe)] = (x.status, -1 if x.y is None else x.y, i)
        got = [out.get(id(p), (S12.PENDING, -1, -1)) for p in mine]
        self.assertEqual(got, list(zip(pr["status"], pr["y"], pr["resBar"])))
        # window audit and counters
        st = es.m21
        au = C.audit_window(st)
        self.assertTrue(au["G"] and au["sorted"] and au["size"] and au["synced"] and au["pav"] and au["firstLast"])
        self.assertLessEqual(au["accDiff"], 1e-9 * max(1.0, au["accScale"]))
        self.assertLessEqual(au["QDiff"], 1e-9 * max(1.0, au["QScale"]))
        c = ref["diag"]["counters"]
        self.assertEqual((st.cnt["evictFull"], st.cnt["outOfOrder"], st.cnt["queueMax"]),
                         (c["evictFull"], c["outOfOrder"], c["queueMax"]))
        self.assertEqual((st.cnt["pDispMismatch"], st.cnt["candBadState"], st.cnt["candBadBucket"],
                          st.cnt["candRole1Extra"], st.cnt["candRole1NotT"], st.cnt["queueOver"]), (0,) * 6)
        if want_evict:
            self.assertGreater(st.cnt["evictWin"], 0)
        self.assertGreater(st.cnt["blocksClosed"], 2)
        # M01's holeBar = ref_s12's own HOLE rule on this window (AC-7)
        self.assertEqual(_same(run["ctx"].series["holeBar"], run["hole_own"]), (True, None))
        return run

    def test_nq_1h_custom_window(self):
        # R-113: a Custom W_cal is max(the input, 100 H) = 6,000 here, nearly the whole file: no window eviction
        run = self.check("NQ", "1h", inputs={"wCalMode": "Custom", "wCalIn": 5000})
        self.assertEqual(run["ctx"].hc.W_cal, 6000)

    def test_es_5m_with_window_eviction(self):
        run = self.check("ES", "5m", inputs={"wCalMode": "Custom", "wCalIn": 5000}, want_evict=True)
        self.assertEqual(run["ctx"].hc.W_cal, 6000)

    def test_es_5m(self):
        self.check("ES", "5m", bars=12000, skip=8000)

    def test_btc_1h(self):
        self.check("BTC", "1h", skip=-5000)

    def test_nq_4h_session_clause_off(self):
        run = self.check("NQ", "4h")
        self.assertFalse(run["es"].m21.sessApplies)


# =====================================================================================================================
# 4. The engine's session bucket (M12 at E1) = MATH F-45's bar-open rule, across DST changes
# =====================================================================================================================
class TestSessionBucketThroughEngine(unittest.TestCase):
    def capture(self, sym, tf, bars=None, skip=None):
        df = rc.load((sym, tf), bars=bars, skip=skip)
        got = {}

        def resolve(ctx, es, bar, bo):
            got[bar.i] = int(bo.m12.sessBucket)
            return C.resolve_m21(ctx, es, bar, bo)

        ns = types.SimpleNamespace(series_m21=C.series_m21, init_m21=C.init_m21, resolve_m21=resolve,
                                   issue_m21=C.issue_m21, f_shift=C.f_shift, f_isK4=C.f_isK4, k4_half=C.k4_half)
        out = E.run_df(df, sym, TF_STR[tf], providers={"sutr_calibration": ns}, upto="E2")
        want = S12.session_bucket(df["time"].to_numpy())
        idx = sorted(got)
        eng = np.flatnonzero(np.asarray(out["records"]["engine"], dtype=float) == 1).tolist()
        self.assertEqual(idx, eng)                                        # E2 ran on every engine bar
        self.assertGreater(len(idx), 0.9 * len(df))
        self.assertEqual(int(np.nansum(np.asarray(out["records"]["k4On"], dtype=float))), 0)   # no probe in E0-E2
        return out, idx, np.asarray([got[i] for i in idx]), want[idx], df

    def test_nq_1h_full(self):
        # NQ 1h 2025-03-21 .. 2026-04-15: US DST ends 2025-11-02 and starts 2026-03-08; London 2025-10-26, 2026-03-29.
        out, idx, got, want, df = self.capture("NQ", "1h")
        self.assertEqual(got.tolist(), want.tolist())
        self.assertEqual(sorted(set(got.tolist())), [0, 1, 2, 3])

    def test_es_5m_dst_window(self):
        # ES 5m bars 8,000-14,000 (early March .. early April 2026): US DST 2026-03-08 and London 2026-03-29 both
        # move the session windows in UTC.
        out, idx, got, want, df = self.capture("ES", "5m", bars=14000, skip=8000)
        t = pd.to_datetime(df["time"], unit="ms", utc=True)
        self.assertTrue(t.iloc[0] < pd.Timestamp("2026-03-08", tz="UTC") < pd.Timestamp("2026-03-29", tz="UTC")
                        < t.iloc[-1])
        self.assertEqual(got.tolist(), want.tolist())
        self.assertEqual(sorted(set(got.tolist())), [0, 1, 2, 3])


# =====================================================================================================================
# 5. Independent verification (notes/calibration.md "Verification"): expected values computed by hand from ARCH §10 /
#    MATH B12, never from ref_s12_calib, plus the regression test of the verifier's fix.
# =====================================================================================================================
class TestVerifierHandCases(unittest.TestCase):
    def test_issue_without_m12_raises_not_implemented(self):
        # Verifier fix: issue_m21 read bo.m12.sessBucket unguarded (AttributeError); like resolve_m21 (AC-11) it now
        # names the gap with NotImplementedError. A bar that issues nothing does not need M12.
        d = Drv(synth_ctx(600, H=5))
        bar, bo = T.BarView(d.ctx, 513), T.BarOutputs(i=513)
        bo.m01 = T.M01Out(warm=True, integInH=False, integShareH=0.0)
        bo.m09 = T.M09Out(g=1)
        bo.m17 = T.M17Out(probeCands={(1, 2): liq(1, 1000.0, 1.0, 0.5)})
        with self.assertRaises(NotImplementedError) as cm:
            C.issue_m21(d.ctx, d.es, bar, bo)
        self.assertIn("M12", str(cm.exception))
        bo.m01 = T.M01Out(warm=False, integInH=False, integShareH=0.0)
        self.assertFalse(C.issue_m21(d.ctx, d.es, T.BarView(d.ctx, 512), bo).issueBar)

    def test_constants_by_hand(self):
        # F-44..F-48 + R-40 by hand: BTC 1h H40: S_p round(40/12) = 3, W_blk max(80, min(160, 400)) = 160 (rho 1),
        # B_max ceil(62.5) + 3 = 66, pending 14 (ceil(40/3) + 1) = 210 (EX-21 worst case). BTC 5m H100: S_p 8,
        # W_cal max(10,000, 104 H) = 10,400, B_d 288, W_blk max(200, min(max(400, 288), 416)) = 400, B_max 26 + 3 = 29,
        # pending 14 (13 + 1) = 196. BTC 4h H120: S_p 10, W_cal 13,000, B_d 6, W_blk max(240, min(480, 520)) = 480,
        # B_max ceil(27.08) + 3 = 31, pending 182, clause (e') off above 1h.
        for H, tf, want in ((40, "1h", (3, 10_000, 160, 66, 210, True)), (100, "5m", (8, 10_400, 400, 29, 196, True)),
                            (120, "4h", (10, 13_000, 480, 31, 182, False))):
            st = C.init_m21(synth_ctx(50, H=H, tf=tf))
            self.assertEqual((st.S_p, st.W_cal, st.W_blkTau, st.B_max, st.pendingMax, st.sessApplies), want, (H, tf))

    def test_k4_half_and_u_by_hand(self):
        # F-53 / EX-20: p 0.64, n_b 900, deff 5 -> 1.96 sqrt(5 * 0.2304 / 900) = 1.96 * 0.0357771 = 0.0701231
        # (+-7.0 pp); the 0.05 floor binds at n_b 2000; na at n_b 0. MATH §A8: u(v) = sqrt((v + 10) ln((v + 10) /
        # 0.025)): u(10) = sqrt(20 ln 800) = 11.5625, u(1000) = sqrt(1010 ln 40400) = 103.50.
        d = Drv(synth_ctx(50, H=60))
        d.st.nbSnap[2], d.st.deffSnap = 900.0, 5.0
        self.assertAlmostEqual(C.k4_half(d.es, O1, 3, 0.64), 0.0701231, places=7)
        d.st.nbSnap[2] = 2000.0
        self.assertEqual(C.k4_half(d.es, O5, 3, 0.64), 0.05)
        d.st.nbSnap[2] = 0.0
        self.assertTrue(math.isnan(C.k4_half(d.es, O1, 3, 0.64)))
        self.assertAlmostEqual(S12.u_cs(10), 11.5625, places=4)
        self.assertAlmostEqual(S12.u_cs(1000), 103.50, places=2)

    def test_oe50_pav_end_to_end_by_hand(self):
        # 300 role-0 BSL probes per bucket b1..b7 (one per bar, H 5), hits planted from the future highs: 150 hits
        # everywhere; pPrior 0.5 except b4 (125.5/300). By hand (F-50): raw b4 = (150 - 125.5)/(50 + 300) = 0.07,
        # others 0; PAV non-increasing with equal weights 350 pools b1..b4 -> 0.07/4 = 0.0175, b5..b7 stay 0.
        n, H = 823, 5
        rng = np.random.RandomState(5)
        high, low = 100.5 + rng.uniform(0, 1, n), 99.5 - rng.uniform(0, 1, n)
        d = Drv(synth_ctx(n, H=H, high=high, low=low))
        hits = {b: rng.permutation([1] * 150 + [0] * 150) for b in range(1, 8)}
        for i in range(n):
            cands = {}
            if 513 <= i < 813:
                mx = float(np.max(high[i + 1:i + H + 1]))
                for b in range(1, 8):
                    P = mx - 0.01 if hits[b][i - 513] else mx + 0.01
                    dd = (T.BUCKET_EDGES[b - 1] + T.BUCKET_EDGES[b]) / 2
                    cands[(1, b)] = liq(1, P, dd, 125.5 / 300 if b == 4 else 0.5)
            d.bar(i, cands=cands)
        self.assertEqual(d.st.cnt["resolved"], 2100)
        self.assertAlmostEqual(d.st.shiftRaw[3], 0.07, places=12)
        self.assertEqual([round(x, 12) for x in d.st.shift], [0.0175] * 4 + [0.0] * 3)

    def _probe(self, P_of, side=1, hole=(), skip=(), compare=None):
        n, H = 1100, 5
        rng = np.random.RandomState(3)
        # highs / lows on a 1/256 grid: exact binary floats with 8 decimals, so round9(extreme) = extreme
        high = 100.5 + np.round(256 * rng.uniform(0, 1, n)) / 256
        low = 99.5 - np.round(256 * rng.uniform(0, 1, n)) / 256
        ctx = synth_ctx(n, H=H, high=high, low=low)
        if compare is not None:
            ctx.scenario["m21_compare"] = compare
        for j in hole:
            ctx.series["holeBar"][j] = True
        d = Drv(ctx)
        for i in range(n):
            if i in skip:
                continue
            r, _ = d.bar(i, cands={(side, 3): liq(side, P_of(high, low), 1.5, 0.5)} if i == 600 else None)
            if r.records:
                x = r.records[0]
                return i, x.status, x.y, x.lag
        return None

    def test_timing_ties_late_hole_by_hand(self):
        # ARCH §10.2 / §4.2 E2: issued at 600 (H 5) -> due 605; y over bars 601..605 (the issue bar excluded);
        # strict trade-through (equality is no hit); lag 400 kept with y from the window ending at 605, 401 late
        # (late tested before HOLE, D8); a HOLE at 606 lies outside (600, 605] even when resolution is late.
        mx = lambda h, lo: float(np.max(h[601:606]))                 # noqa: E731
        mn = lambda h, lo: float(np.min(lo[601:606]))                # noqa: E731
        K, L, HO = C.STATUS_KEPT, C.STATUS_LATE, C.STATUS_HOLE
        self.assertEqual(self._probe(mx), (605, K, 0, 0))
        self.assertEqual(self._probe(lambda h, lo: mx(h, lo) - 1e-9), (605, K, 1, 0))
        self.assertEqual(self._probe(mn, side=-1), (605, K, 0, 0))
        self.assertEqual(self._probe(lambda h, lo: mn(h, lo) + 1e-9, side=-1), (605, K, 1, 0))
        self.assertEqual(self._probe(mx, hole=(600,))[1], K)
        self.assertEqual(self._probe(mx, hole=(601,))[1], HO)
        self.assertEqual(self._probe(mx, hole=(605,))[1], HO)
        self.assertEqual(self._probe(mx, hole=(606,), skip=(605, 606))[:2], (607, K))
        self.assertEqual(self._probe(lambda h, lo: mx(h, lo) - 1e-9, skip=set(range(605, 1005))), (1005, K, 1, 400))
        self.assertEqual(self._probe(mx, skip=set(range(605, 1006))), (1006, L, None, 401))
        self.assertEqual(self._probe(mx, hole=(603,), skip=set(range(605, 1006)))[1], L)

    def test_tv9_compare_by_hand(self):
        # AC-8 [m21_compare]: "raw" compares the float extreme with P; "tv9" (the default, R-72) compares both rounded to nine decimals.
        # With the extreme on a 1/256 grid and P 1e-11 inside it: raw -> trade-through (y 1); tv9 -> both round to
        # the extreme, equality, no hit (y 0). A 1e-9 margin is a hit under both.
        mx = lambda h, lo: float(np.max(h[601:606]))                 # noqa: E731
        mn = lambda h, lo: float(np.min(lo[601:606]))                # noqa: E731
        K = C.STATUS_KEPT
        for side, P_of in ((1, lambda h, lo: mx(h, lo) - 1e-11), (-1, lambda h, lo: mn(h, lo) + 1e-11)):
            self.assertEqual(self._probe(P_of, side=side, compare="raw"), (605, K, 1, 0), side)
            self.assertEqual(self._probe(P_of, side=side), (605, K, 0, 0), side)       # R-72: tv9 is the default
            self.assertEqual(self._probe(P_of, side=side, compare="tv9"), (605, K, 0, 0), side)
        self.assertEqual(self._probe(lambda h, lo: mx(h, lo) - 1e-9, compare="tv9"), (605, K, 1, 0))
        self.assertEqual(self._probe(lambda h, lo: mn(h, lo) + 1e-9, side=-1, compare="tv9"), (605, K, 1, 0))


if __name__ == "__main__":
    unittest.main()
