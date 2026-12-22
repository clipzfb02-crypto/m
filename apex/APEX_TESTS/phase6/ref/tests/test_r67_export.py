"""Unit tests of SUT-R's ARCH §20.2 R-67 / R-93 start-point export and of ECR-1's later-start option.

Hand-built cases (every expected value is worked out from ARCH §20.2 R-93 by hand):
  * M04 (sutr_liquidity): the window [wT0, wT1) and the window start wS of every creating source, copied on registry
    re-entry and never changed by a merge; the decision records (rule 1 registry re-entry, 2 park re-entry, 3
    ejection) with their key, q and u, in execution order, one per effectual decision only (no record for a
    full-pool refusal, a dead-key refusal or a no-op re-merge); the ran flags reRan and ejRan;
  * M17 (sutr_ranking): the selection inputs (displayed T, the nearest in-band live candidate c_sigma with its key
    tie-break, F-30b's challenger kappa and ch in BALANCED and FAST) and the near sets (states 4/5/6/11, d <= 6.6,
    na d, the other side);
  * the engine record (sutr_engine): the 19 r67* fields, PERSIST/EVENT behaviour on non-engine bars and on an
    unconfirmed last bar, the K / M overflow (fail-closed), that the caps change no other output.
Later start (ECR-1), on SYNTHETIC bar series only (VALIDATION_PLAN: no later-start run against a full run on real
data): first-bar semantics (bar_index 0, every chart series seeded at the later start, ATR14 / ATR200 / atrE
recomputed here from the later OHLC), the M13 request.security series keeping the pre-start history (checked against
series_m13 on the later chart with ref_s4's native `history`, the run_pinets.mjs --skip model), the D-chart "equal"
level path, scenario['skip'], the validation of skip, and a full engine run from a later start (invariants 0).
No start-point check and no pre-registered statistic is computed here.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_r67_export.py -v
"""
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for _p in (P5, REF, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402

import sutr_engine as E  # noqa: E402
import sutr_htf as HTF  # noqa: E402
import sutr_liquidity as L  # noqa: E402
import sutr_ranking as R  # noqa: E402
import sutr_types as T  # noqa: E402
import test_liquidity as TL  # noqa: E402  (its Rig / pv / tm fixtures; its TestCases are not collected here)
import test_ranking as TR  # noqa: E402

NAN = float("nan")
H1 = 3_600_000
LIVE = {4, 5, 6, 11}


# =====================================================================================================================
# Synthetic bar series (BTC preset: 24x7, so no session template gaps)
# =====================================================================================================================
def walk(n, tf_ms=H1, seed=11, t0=1_700_000_000_000 - (1_700_000_000_000 % (86_400_000)) + 3 * H1):
    """n random-walk candles on a 0.01 grid, opens chained to the previous close."""
    rng = np.random.default_rng(seed)
    c = 30_000 + np.cumsum(rng.normal(0, 40.0, n))
    o = np.r_[30_000.0, c[:-1]]
    hi = np.maximum(o, c) + rng.uniform(0, 30, n)
    lo = np.minimum(o, c) - rng.uniform(0, 30, n)
    q = lambda x: np.round(x * 100) / 100                    # noqa: E731
    return [{"openTime": t0 + i * tf_ms, "closeTime": t0 + (i + 1) * tf_ms, "open": float(q(o[i])),
             "high": float(q(hi[i])), "low": float(q(lo[i])), "close": float(q(c[i])), "volume": 1.0}
            for i in range(n)]


def wilder_atr(rows, length):
    """Pine ta.atr(length) recomputed from OHLC (ta.tr(true): high - low on the first bar; ta.rma seeded with the
    SMA of the first `length` values): the R-67 unit check's recomputation, written here independently."""
    h = np.array([r["high"] for r in rows])
    l = np.array([r["low"] for r in rows])
    c = np.array([r["close"] for r in rows])
    tr = np.empty(len(rows))
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
    out = np.full(len(rows), NAN)
    if len(rows) >= length:
        a = tr[:length].mean()
        out[length - 1] = a
        for i in range(length, len(rows)):
            a = (a * (length - 1) + tr[i]) / length
            out[i] = a
    return out


def same_array(a, b):
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    return a.shape == b.shape and bool(np.all((a == b) | (np.isnan(a) & np.isnan(b))))


def phase_a(candles, sc, skip=None):
    """The Phase A series of a run (no engine bars): ctx.series after Engine.phase_a_series."""
    ctx = E.build_context(candles, sc, True, None, E.Registry(), skip=skip)
    eng = E.Engine(ctx)
    eng.init_states()
    eng.phase_a_series()
    return ctx


def native_m13(candles, sc, skip):
    """series_m13 on the later chart itself, with ref_s4's native HtfProvider `history` (rows [0, end) used only to
    aggregate the HTFs: run_pinets.mjs buildSeries --skip). The independent model of what the engine's cut must give."""
    full_ctx = E.build_context(candles, sc, True, None, E.Registry())
    later_ctx = E.build_context(candles[skip:], sc, True, None, E.Registry())
    hist = HTF._chart_bars(full_ctx)
    base = HTF.s4.HtfProvider

    class WithHistory(base):
        def __init__(self, chart, chart_tf, info, agg=None, history=None):
            super().__init__(chart, chart_tf, info, agg=agg, history=hist)

    HTF.s4.HtfProvider = WithHistory
    try:
        return HTF.series_m13(later_ctx)
    finally:
        HTF.s4.HtfProvider = base


# =====================================================================================================================
# M04: windows and window starts (R-93)
# =====================================================================================================================
class TestWindows(unittest.TestCase):
    def test_chart_swing_ws_is_bar_i_minus_5_and_no_window(self):
        r = TL.Rig()
        r.step(11, pivots=[TL.pv(1, 120.0, 6, 11)])
        l = r.pool[0]
        self.assertEqual((l.wS, l.wT0, l.wT1), (TL.tm(1), None, None))
        r2 = TL.Rig()                                   # a pivot bar < 5 has no bar i - 5: no wS (never P)
        r2.step(5, pivots=[TL.pv(1, 120.0, 0, 5)])
        self.assertIsNone(r2.pool[0].wS)

    def test_chart_fvg_ws_is_the_first_candle(self):
        r = TL.Rig(overrides={9: TL.IMPULSE_UP, 10: (102.0, 104.0, 102.5, 103.0)})
        o = r.m07(10)
        liq = o.toInsert[0]
        self.assertEqual((liq.formT, liq.wS, liq.wT0, liq.wT1), (TL.tm(9), TL.tm(8), None, None))

    def test_range_edge_window(self):
        r = TL.Rig()
        r.step(20, freeze=(103.0, 97.0, TL.tm(5)))
        got = {(x.kind, x.wT0, x.wT1, x.wS) for x in r.pool}
        self.assertEqual(got, {(T.KD_RNG_H, TL.tm(5), TL.tm(21), TL.tm(5)),
                               (T.KD_RNG_L, TL.tm(5), TL.tm(21), TL.tm(5))})

    def test_htf_fvg_window(self):
        zh = T.Zone(kind=T.KD_FVG_DN, dir=-1, top=145.0, bottom=140.0, oTop=145.0, oBot=140.0, formT=TL.tm(0),
                    confT=TL.tm(3), confBar=5, tfSec=86400, ce=142.5, formAtr=10.0)
        r = TL.Rig()                                    # no M13 series (unit fixture): the formT + tfSec fallback
        r.step(5, m13=T.M13Out(htfFvg=[zh]))
        z = r.pool[0]
        self.assertEqual((z.wT0, z.wT1, z.wS), (TL.tm(0), TL.tm(0) + 86_400_000, TL.tm(0)))
        # with the HTF row's t1: wT1 = the third candle's open, a row-bar time (here 3 h after the middle candle's
        # open, not formT + 86,400 s); the same-print window is [wT0, wT1) (R-93 "R-11's same print"), so winEnd = wT1
        r = TL.Rig()
        col = np.full(r.ctx.n, NAN)
        col[2:5], col[5:] = TL.tm(-2), TL.tm(3)
        r.ctx.series["m13_t1H"] = col
        r.step(5, m13=T.M13Out(htfFvg=[zh]))
        z = r.pool[0]
        self.assertEqual((z.wT0, z.wT1, z.wS, z.winEnd), (TL.tm(0), TL.tm(3), TL.tm(0), TL.tm(3)))

    def test_registry_pivot_window_copied_on_reentry(self):
        r = TL.Rig()
        r.step(6, m13=T.M13Out(pivots=[TL.pv(1, 130.0, 0, 6, p=3, tf_sec=86400, row="HTF")]))
        e = r.es.m04.lqReg[0]
        self.assertEqual((e.wT0, e.wT1), (TL.tm(0), TL.tm(0) + 86_400_000))   # fallback: no M13 series
        l = r.pool[0]
        self.assertEqual((l.wT0, l.wT1, l.wS), (e.wT0, e.wT1, e.wT0))

    def test_pivot_wT1_is_the_next_row_bar_open(self):
        # STF row of 4 h bars opening at tm(0), tm(4), tm(12), tm(16) (no row bar at tm(8): a closure); t1 steps
        # through them on the first chart bar of the next row bar. A pivot of the row bar at tm(4) has wT1 = tm(12),
        # not tm(4) + 14,400 s = tm(8); it is copied on re-entry, and the same-print window [winStart, winEnd) is
        # [wT0, wT1) = [tm(4), tm(12)) (R-93: "a time x lies in the window when wT0 <= x < wT1 (R-11's same print)").
        r = TL.Rig()
        col = np.full(r.ctx.n, NAN)
        col[4:12], col[12:16], col[16:20], col[20:] = TL.tm(0), TL.tm(4), TL.tm(12), TL.tm(16)
        r.ctx.series["m13_t1S"] = col
        r.step(20, m13=T.M13Out(pivots=[TL.pv(1, 130.0, 4, 20, p=3, tf_sec=14400, row="STF")]))
        e = r.es.m04.lqReg[0]
        self.assertEqual((e.wT0, e.wT1, e.winEnd), (TL.tm(4), TL.tm(12), TL.tm(12)))
        l = r.pool[0]
        self.assertEqual((l.wT0, l.wT1, l.wS, l.winEnd), (TL.tm(4), TL.tm(12), TL.tm(4), TL.tm(12)))

    def test_same_print_window_is_wT0_wT1(self):
        # R-93 / R-11: a later print at the same price whose bar time lies in [wT0, wT1) is the same print (no EQ).
        # Pivot row bar tm(4) with wT1 = tm(12) (closure at tm(8)): a chart swing printed at bar 9 (tm(9), after
        # formT + tfSec = tm(8), before wT1) is the same print; one printed at bar 13 (tm(13) >= wT1) is not.
        for bar, eq in ((9, 0), (13, 1)):
            r = TL.Rig()
            col = np.full(r.ctx.n, NAN)
            col[4:12], col[12:16], col[16:20], col[20:] = TL.tm(0), TL.tm(4), TL.tm(12), TL.tm(16)
            r.ctx.series["m13_t1S"] = col
            r.step(20, m13=T.M13Out(pivots=[TL.pv(1, 130.0, 4, 20, p=3, tf_sec=14400, row="STF")]))
            r.step(21, pivots=[TL.pv(1, 130.0, bar, 21)])
            l = r.find(T.KD_BSL, 130.0)
            self.assertEqual((len(r.pool), l.eqCount), (1, eq), bar)

    def test_row_open_after(self):
        r = TL.Rig()
        col = np.full(r.ctx.n, NAN)
        col[4:12], col[12:16], col[16:] = TL.tm(0), TL.tm(4), TL.tm(12)
        r.ctx.series["m13_t1S"] = col
        f = L.row_open_after
        self.assertEqual(f(r.ctx, "S", TL.tm(0), 39), TL.tm(4))
        self.assertEqual(f(r.ctx, "S", TL.tm(4), 39), TL.tm(12))
        self.assertEqual(f(r.ctx, "S", TL.tm(3), 39), TL.tm(4))          # a time inside a row bar: the next open
        self.assertIsNone(f(r.ctx, "S", TL.tm(4), 15))                   # causal: tm(12) is not known before bar 16
        self.assertEqual(f(r.ctx, "S", TL.tm(4), 16), TL.tm(12))
        self.assertIsNone(f(r.ctx, "S", TL.tm(12), 39))                  # no later row bar yet
        self.assertIsNone(f(r.ctx, "H", TL.tm(0), 39))                   # no series for that row
        # ECR-1 later start at candle 14: the history's uncut column (offset by the skip) is read, not the cut one
        r.ctx.series["m13_t1S"] = col[14:]
        r.ctx.providers["_history"] = {"skip": 14, "m13T1": {"S": col}}
        self.assertEqual(f(r.ctx, "S", TL.tm(-4), 0), TL.tm(0))          # row bar tm(0) opened before the start
        self.assertIsNone(f(r.ctx, "S", TL.tm(4), 1))                     # history bar 15: tm(12) not known yet
        self.assertEqual(f(r.ctx, "S", TL.tm(4), 2), TL.tm(12))
        del r.ctx.providers["_history"]
        self.assertEqual(f(r.ctx, "S", TL.tm(-4), 0), TL.tm(4))          # the cut column alone would be wrong

    def test_session_and_pd_windows(self):
        lv = [T.SessionLevel(src=T.SRC_LDN, high=125.0, low=75.0, startT=TL.tm(1), endT=TL.tm(4), exact=False,
                             tfSec=10800)]
        r = TL.Rig()
        r.step(6, levels=lv)
        for x in r.pool:
            self.assertEqual((x.wT0, x.wT1, x.wS), (TL.tm(1), TL.tm(4), TL.tm(1)))
        r = TL.Rig()                                    # PD from M13: [the period's open, the arrival bar's time)
        m13 = T.M13Out(newD=True, pdValid=True, pdH=130.0, pdL=70.0)
        m13.pdT = TL.tm(0)
        r.step(6, m13=m13)
        e = [x for x in r.es.m04.lqReg if x.src == T.SRC_PD]
        self.assertEqual({(x.wT0, x.wT1) for x in e}, {(TL.tm(0), TL.tm(6))})

    def test_merge_never_changes_the_window(self):
        r = TL.Rig()
        r.step(11, pivots=[TL.pv(1, 130.5, 6, 11)])
        sw = r.pool[0]
        r.step(12, m13=T.M13Out(pivots=[TL.pv(1, 130.0, 0, 12, p=3, tf_sec=86400, row="HTF")]))
        self.assertEqual(len(r.pool), 1)
        self.assertEqual(sw.src, T.SRC_HTF)                   # the merge took the display source ...
        self.assertEqual((sw.wS, sw.wT0, sw.wT1), (TL.tm(1), None, None))   # ... never the window


class TestRowBarWindowEnds(unittest.TestCase):
    """wT1 of STF / HTF pivots and HTF FVGs in full engine runs: every value M04 / M07 took equals the open time of
    the next bar of the aggregated request row (ref_s4 HtfProvider on the full candles, the harness model), also at
    a later start (the history's row bars). A 30-hour hole makes one D row bar missing: wT1 != formT + tfSec there."""
    C = walk(900, seed=3)
    SC = {"symbol": "BTC", "tf": "60"}

    def logged_run(self, candles, skip=0):
        orig, log = L.row_open_after, []

        def wrap(ctx, row, t_ms, i):
            v = orig(ctx, row, t_ms, i)
            log.append((row, t_ms, i, v))
            return v
        L.row_open_after = wrap
        try:
            out = E.run(candles, self.SC, True, skip=skip)
        finally:
            L.row_open_after = orig
        return out, log

    @staticmethod
    def row_opens(candles, sc):
        ctx = E.build_context(candles, sc, True, None, E.Registry())
        ck = HTF.s4.norm_tf(ctx.tf)
        prov = HTF.s4.HtfProvider(HTF._chart_bars(ctx), ck, HTF._info(ctx))
        rows = HTF.resolve_rows(ctx.inputs, ck)[0]
        return {k: np.asarray(prov.full(tf).open_time, dtype=np.int64) for k, tf in zip(HTF.ROW_KEYS, rows)
                if HTF.s4.tf_relation(tf, ck) == "above"}

    def check(self, log, opens):
        self.assertTrue(log)
        tf = {"S": 4 * H1, "H": 24 * H1}                        # BTC 1h: STF 4 h, HTF D
        irregular = 0
        for row, t_ms, _i, v in log:
            ob = opens[row]
            want = int(ob[np.searchsorted(ob, t_ms, side="right")])
            self.assertEqual(v, want, (row, t_ms))
            irregular += int(v != t_ms + tf[row])
        return irregular

    def test_full_and_later_runs(self):
        c = self.C[:400] + self.C[430:]
        opens = self.row_opens(c, self.SC)
        out, log = self.logged_run(c)
        self.assertEqual(self.check(log, opens), 1)            # the FVG whose third candle follows the hole
        self.assertTrue(all(v == 0 for v in out["records"]["invHits"]))
        out, log = self.logged_run(c, skip=405)                  # a later start just after the hole
        self.assertEqual(self.check(log, opens), 1)              # the same FVG, its rows from the history
        self.assertTrue(any(t_ms < c[405]["openTime"] for _r, t_ms, _i, _v in log))   # pre-start row bars too


# =====================================================================================================================
# M04: decision records (R-93)
# =====================================================================================================================
def recs(bo):
    return list(bo.m04.decisions)


class TestDecisionRecords(unittest.TestCase):
    def test_registry_reentry_insert(self):
        r = TL.Rig()
        bo = r.step(6, m13=T.M13Out(pivots=[TL.pv(1, 130.0, 0, 6, p=3, tf_sec=86400, row="HTF")]))
        self.assertEqual(recs(bo), [(T.KD_BSL, 520, TL.tm(0), L.DEC_REENTRY_REG, 30.0, 10.0)])
        self.assertEqual((bo.m04.reRan, bo.m04.ejRan), (True, True))    # tau mod 5 = 2, but a push

    def test_no_pass_off_cadence_and_noop_remerge(self):
        r = TL.Rig()
        r.step(11, pivots=[TL.pv(1, 130.5, 6, 11)])
        bo = r.step(12, m13=T.M13Out(pivots=[TL.pv(1, 130.0, 0, 12, p=3, tf_sec=86400, row="HTF")]))
        # the merge changed fields (src, rc): a record with the ENTRY's key, not the swing's
        self.assertEqual(recs(bo), [(T.KD_BSL, 520, TL.tm(0), L.DEC_REENTRY_REG, 30.0, 10.0)])
        bo = r.step(13)                                         # tau mod 5 = 1, no push: the pass does not run
        self.assertEqual((recs(bo), bo.m04.reRan, bo.m04.ejRan), ([], False, True))
        bo = r.step(14)                                         # tau mod 5 = 0: a no-op re-merge pushes nothing
        self.assertEqual((recs(bo), bo.m04.reRan, bo.m04.merged), ([], True, []))

    def test_dead_key_refusal_has_no_record(self):
        r = TL.Rig(overrides={i: (110.0, 111.0, 109.0, 110.0) for i in range(7, 40)},
                   inputs={"sources": {"chartFvg": False}})
        r.step(6, m13=T.M13Out(pivots=[TL.pv(1, 205.0, 0, 6, p=3, tf_sec=86400, row="HTF")]))   # d 10.5: registry
        r.es.m06.deadKeys.append((T.KD_BSL, 820, TL.tm(0)))
        bo = r.step(9)                                          # tau mod 5 = 0, d 9.5, but the key is dead
        self.assertEqual((recs(bo), bo.m04.reRan, len(r.pool)), ([], True, 0))

    def test_full_pool_refusal_has_no_record_admission_has_one(self):
        r = TL.Rig(n=50)
        r.step(45, pivots=[TL.pv(1, 102.0 + 2 * k, k + 5, 45) for k in range(40)])
        bo = r.step(46, m13=T.M13Out(pivots=[TL.pv(1, 181.5, 0, 46, p=3, tf_sec=86400, row="HTF")]))
        self.assertEqual((recs(bo), bo.m04.reentered), ([], []))          # R-4 refusal: no record
        bo = r.step(47, A=5.0, m13=T.M13Out(pivots=[TL.pv(1, 103.0, 1, 47, p=3, tf_sec=86400, row="HTF")]))
        self.assertIn((T.KD_BSL, 412, TL.tm(1), L.DEC_REENTRY_REG, 3.0, 10.0), recs(bo))

    def test_ejection_and_park_reentry(self):
        r = TL.Rig()
        bo = r.step(5, AE=20.0, pivots=[TL.pv(1, 400.0, 0, 5), TL.pv(1, 403.0, 1, 5)])   # 15.0 stays, 15.15 goes
        self.assertEqual(recs(bo), [(T.KD_BSL, 1612, TL.tm(1), L.DEC_EJECT, 303.0, 20.0)])
        r = TL.Rig()
        zh = T.Zone(kind=T.KD_FVG_DN, dir=-1, top=145.0, bottom=140.0, oTop=145.0, oBot=140.0, formT=TL.tm(0),
                    confT=TL.tm(3), confBar=5, tfSec=86400, ce=142.5, formAtr=10.0)
        bo = r.step(5, m13=T.M13Out(htfFvg=[zh]))
        self.assertEqual(recs(bo), [])                                    # the arrival split is not a record
        bo = r.step(6, AE=2.0)                                            # d 20 atrE: ejected to the park
        self.assertEqual(recs(bo), [(T.KD_FVG_DN, 560, TL.tm(0), L.DEC_EJECT, 40.0, 2.0)])
        bo = r.step(7)                                                    # d 4 atrE: back from the park
        self.assertEqual(recs(bo), [(T.KD_FVG_DN, 560, TL.tm(0), L.DEC_REENTRY_PARK, 40.0, 10.0)])

    def test_execution_order_rule1_then_rule3(self):
        r = TL.Rig()
        r.step(5, pivots=[TL.pv(1, 200.0, 0, 5)])               # d 10 atrE at AE 10: stays
        bo = r.step(6, AE=6.0, m13=T.M13Out(pivots=[TL.pv(1, 150.0, 0, 6, p=3, tf_sec=86400, row="HTF")]))
        self.assertEqual([d[3] for d in recs(bo)], [L.DEC_REENTRY_REG, L.DEC_EJECT])
        self.assertEqual(recs(bo)[1], (T.KD_BSL, 800, TL.tm(0), L.DEC_EJECT, 100.0, 6.0))

    def test_na_atrE_no_test_but_ejRan(self):
        r = TL.Rig()
        bo = r.step(7, AE=NAN, pivots=[TL.pv(1, 400.0, 2, 7)])
        self.assertEqual((recs(bo), bo.m04.ejRan), ([], True))


# =====================================================================================================================
# M17: selection inputs and near sets (R-93)
# =====================================================================================================================
def sel(x):
    return (x.kind, x.keyTk, x.formT, x.wS, int(x.st), x.price, x.src)


class TestSelectionInputs(unittest.TestCase):
    def test_fields_order_shared_with_the_engine(self):
        self.assertEqual(R.SEL_FIELDS, E.R67_SEL_FIELDS)
        self.assertEqual(R.NEAR_FIELDS, E.R67_NEAR_FIELDS)
        self.assertEqual(E.R67_DEC_FIELDS, ("kind", "keyTk", "formT", "rule", "q", "u"))

    def test_nearest_in_band_live_candidate_and_ties(self):
        r = TR.Rig(TR.make_ctx())
        far = r.liq(1, 104.0)
        a = r.liq(1, 102.0)
        b = r.liq(1, 102.0, kind=T.KD_RNG_H)                    # same d: the smaller key (kind 0 < 8) wins
        r.liq(1, 101.0, st=3)                                   # state 3: never a candidate
        r.liq(1, 100.1)                                         # d 0.1 < 0.25: out of band
        a.wS = 123
        o = r.step()
        self.assertEqual(o.selC[1], sel(a))
        self.assertEqual(o.selC[1][3], 123)
        self.assertEqual(o.selT[1], sel(a))                     # first T = c at once
        self.assertIsNone(o.selC[-1])
        self.assertEqual(R.option(r.ctx, "m17_compare"), "tv9")
        self.assertEqual(r.es.m17.r67CMismatch, 0)
        self.assertNotEqual(sel(b), sel(a))
        del far

    def test_retained_out_of_band_incumbent_is_never_c(self):
        r = TR.Rig(TR.make_ctx())
        x = r.liq(1, 105.0)
        o = r.step()
        self.assertEqual(o.selT[1], sel(x))
        x.price = 106.3                                         # d 6.3: out of band, retained (<= 6.6)
        o = r.step()
        self.assertEqual((o.selT[1], o.selC[1], o.retained[1]), (sel(x), None, True))
        self.assertEqual([m[3] for m in o.near[1]], [106.3])    # still in the near set

    def test_challenger_balanced(self):
        r = TR.Rig(TR.make_ctx())
        inc = r.liq(1, 104.0)
        r.step()
        c = r.liq(1, 102.0)
        o = r.step()                                            # c leads one bar: kappa = key(c), ch = 1
        self.assertEqual((o.selT[1], o.chalKey[1], o.chalCount[1], o.selK[1]), (sel(inc), c.key(), 1, sel(c)))
        o = r.step()                                            # the second bar: T := c, the pair resets
        self.assertEqual((o.selT[1], o.chalKey[1], o.chalCount[1], o.selK[1]), (sel(c), None, 0, None))

    def test_challenger_fast_is_always_none(self):
        r = TR.Rig(TR.make_ctx(inputs={"mode": "FAST"}))
        r.liq(1, 104.0)
        r.step()
        c = r.liq(1, 102.0)
        o = r.step()
        self.assertEqual((o.selT[1], o.chalKey[1], o.chalCount[1], o.selK[1]), (sel(c), None, 0, None))

    def test_near_set_membership(self):
        r = TR.Rig(TR.make_ctx())
        r.liq(1, 106.6)                                         # d = 6.6: member (d <= RETAIN_HI)
        r.liq(1, 106.61)                                        # d 6.61: not
        r.liq(1, 103.0, st=3)                                   # state 3: not
        r.liq(1, 102.0, st=11, kind=T.KD_FVG_DN)                # a zone in state 11: member
        r.liq(-1, 95.0)                                         # the other side
        o = r.step()
        self.assertEqual(o.near[1], ((T.SRC_SWING, T.KD_BSL, 4, 106.6), (T.SRC_SWING, T.KD_FVG_DN, 11, 102.0)))
        self.assertEqual(o.near[-1], ((T.SRC_SWING, T.KD_SSL, 4, 95.0),))

    def test_na_distance_no_member_no_candidate(self):
        r = TR.Rig(TR.make_ctx())
        r.liq(1, 102.0)
        o = r.step(A=NAN)
        self.assertEqual((o.near[1], o.selC[1], o.selT[1]), ((), None, None))

    def test_states_after_approaching_update(self):
        r = TR.Rig(TR.make_ctx())
        x = r.liq(1, 100.5)                                     # d 0.5: Approaching (5) is written at step 4
        o = r.step()
        self.assertEqual(int(x.st), 5)
        self.assertEqual((o.selC[1][4], o.near[1][0][2]), (5, 5))

    def test_unchanged_exports_are_shared(self):
        r = TR.Rig(TR.make_ctx())
        r.liq(1, 102.0)
        r.liq(1, 103.0)
        o1 = r.step()
        o2 = r.step()
        self.assertIs(o1.near[1], o2.near[1])
        self.assertIs(o1.selT[1], o2.selT[1])


# =====================================================================================================================
# Engine record fields
# =====================================================================================================================
R67_NAMES = ("r67TUp", "r67TDn", "r67CUp", "r67CDn", "r67KUp", "r67KDn", "r67ChUp", "r67ChDn", "r67NearUp",
             "r67NearDn", "r67NearNUp", "r67NearNDn", "r67NearOvfUp", "r67NearOvfDn", "r67Dec", "r67DecN",
             "r67DecOvf", "r67ReRan", "r67EjRan")


class TestEngineRecord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = walk(420)
        cls.sc = {"symbol": "BTC", "tf": "60"}
        cls.out = E.run(cls.c, cls.sc, True)
        cls.small = E.run(cls.c, {**cls.sc, "r67_near_k": 1, "r67_dec_m": 1}, True)
        cls.rt = E.run(cls.c, cls.sc, False)

    def test_fields_declared_record_only(self):
        by = E.RECORD_BY_NAME
        for n in R67_NAMES:
            self.assertFalse(by[n].plot, n)
        for n in ("atr14", "atr200", "atrE"):                    # the units already exist (rows 29, 114, 66)
            self.assertEqual(by[n].kind, E.SERIES)
        kinds = {n: by[n].kind for n in R67_NAMES}
        self.assertTrue(all(kinds[n] == E.PERSIST for n in R67_NAMES if not n.startswith(("r67Dec", "r67ReRan",
                                                                                          "r67EjRan"))))
        self.assertTrue(all(kinds[n] == E.EVENT for n in ("r67Dec", "r67DecN", "r67DecOvf", "r67ReRan",
                                                          "r67EjRan")))
        # the export keeps its place, rows 115-133: later fields are only ever appended (R-94, R-112, R-148, ...)
        self.assertEqual([f.name for f in E.RECORD_FIELDS[114:114 + len(R67_NAMES)]], list(R67_NAMES))

    def test_non_engine_bars_and_engine_bars(self):
        r, n = self.out["records"], len(self.c)
        self.assertEqual(r["r67EjRan"], r["engine"])            # ejRan on every engine bar, never elsewhere
        first = next(i for i in range(n) if r["r67EjRan"][i])
        self.assertEqual(first, 13)                              # ATR14 na before bar 13: no engine bar
        for i in range(first):
            self.assertEqual((r["r67TUp"][i], r["r67NearUp"][i], r["r67NearNUp"][i], r["r67Dec"][i],
                              r["r67ReRan"][i], r["r67EjRan"][i]), (None, (), 0, (), 0, 0))
        self.assertEqual(sum(r["r67EjRan"]), self.out["meta"]["engineBars"])
        tf_ms = H1
        for i in range(first, n):
            tau = self.c[i]["openTime"] // tf_ms
            if tau % 5 == 0:
                self.assertEqual(r["r67ReRan"][i], 1, i)
            for s in ("Up", "Dn"):
                near = r["r67Near" + s][i]
                self.assertEqual(len(near), r["r67NearN" + s][i])
                self.assertEqual(r["r67NearOvf" + s][i], 0)
                for m in near:
                    self.assertIn(m[2], LIVE)
                t = r["r67T" + s][i]
                tgt = r["tgt" + s][i]
                self.assertTrue((t is None and math.isnan(tgt)) or (t is not None and t[5] == tgt), (i, s))
                if t is not None:
                    self.assertEqual((t[0], t[1], t[2]), (r["tgtKind" + s][i], r["tgtKey0" + s][i],
                                                          r["tgtFormT" + s][i]))
            dec = r["r67Dec"][i]
            self.assertEqual(len(dec), r["r67DecN"][i])
            for d in dec:
                self.assertIn(d[3], (1, 2, 3))
                self.assertTrue(d[4] <= 10 * d[5] if d[3] in (1, 2) else d[4] > 15 * d[5])
                self.assertEqual(d[5], r["atrE"][i])           # u = the engine's atrE on t
        self.assertTrue(any(r["r67Dec"]))

    def test_overflow_fail_closed_and_caps_change_nothing_else(self):
        a, b = self.out["records"], self.small["records"]
        n_near = n_dec = 0
        for i in range(len(self.c)):
            for s in ("Up", "Dn"):
                if b["r67NearN" + s][i] > 1:
                    n_near += 1
                    self.assertEqual((b["r67Near" + s][i], b["r67NearOvf" + s][i]), (None, 1))
                else:
                    self.assertEqual(b["r67Near" + s][i], a["r67Near" + s][i])
            if b["r67DecN"][i] > 1:
                n_dec += 1
                self.assertEqual((b["r67Dec"][i], b["r67DecOvf"][i]), (None, 1))
        self.assertGreater(n_near, 0)
        self.assertGreater(n_dec, 0)
        for f in E.RECORD_FIELDS:
            if f.name in ("r67NearUp", "r67NearDn", "r67NearOvfUp", "r67NearOvfDn", "r67Dec", "r67DecOvf",
                          "nkUp", "nkDn", "decPx"):              # the same caps (test_vpc3_export)
                continue
            self.assertEqual(repr(a[f.name]), repr(b[f.name]), f.name)
        with self.assertRaises(ValueError):
            E.run(self.c[:30], {**self.sc, "r67_dec_m": 0}, True)

    def test_unconfirmed_last_bar_repeats_selection_no_records(self):
        r = self.rt["records"]
        j = len(self.c) - 1
        for n in R67_NAMES:
            if E.RECORD_BY_NAME[n].kind == E.PERSIST:
                self.assertEqual(r[n][j], r[n][j - 1], n)
        self.assertEqual((r["r67Dec"][j], r["r67DecN"][j], r["r67ReRan"][j], r["r67EjRan"][j]), ((), 0, 0, 0))
        self.assertTrue(math.isnan(r["atr14"][j]) is False)    # the units every bar


# =====================================================================================================================
# ECR-1: later start (synthetic series only)
# =====================================================================================================================
class TestLaterStart(unittest.TestCase):
    N, S = 760, 307
    SC = {"symbol": "BTC", "tf": "60"}

    @classmethod
    def setUpClass(cls):
        cls.c = walk(cls.N, seed=3)
        cls.later = phase_a(cls.c, cls.SC, skip=cls.S)          # the engine's later start
        cls.plain = phase_a(cls.c[cls.S:], cls.SC)              # a chart that truly starts there, no history
        cls.full = phase_a(cls.c, cls.SC)                       # the full run

    def test_first_bar_semantics(self):
        L_, P_ = self.later, self.plain
        self.assertEqual(L_.n, self.N - self.S)
        self.assertEqual(int(L_.time[0]), self.c[self.S]["openTime"])
        self.assertTrue(np.array_equal(L_.time, P_.time) and np.array_equal(L_.closeTime, P_.closeTime))
        # every series a chart reads from its own bars starts at the later start, exactly as on a chart cut there
        for name, owner in L_.seriesOwner.items():
            if owner == "M13":
                continue
            self.assertTrue(same_array(L_.series[name], P_.series[name]), name)

    def test_atr_seeding_from_the_new_first_bar(self):
        rows = self.c[self.S:]
        a14, a200 = wilder_atr(rows, 14), wilder_atr(rows, 200)
        s = self.later.series
        self.assertTrue(np.isnan(s["atr14"][:13]).all() and not np.isnan(s["atr14"][13]))
        self.assertTrue(np.isnan(s["atr200"][:199]).all() and not np.isnan(s["atr200"][199]))
        ok = ~np.isnan(a14)
        self.assertTrue(np.allclose(s["atr14"][ok], a14[ok], rtol=1e-9, atol=0))
        ok2 = ~np.isnan(a200)
        self.assertTrue(np.allclose(s["atr200"][ok2], a200[ok2], rtol=1e-9, atol=0))
        want_e = np.where(np.isnan(a200), a14, np.fmax(a14, a200))      # R-53: A while ATR200 is na
        okE = ~np.isnan(want_e)
        self.assertTrue(np.allclose(s["atrE"][okE], want_e[okE], rtol=1e-9, atol=0))
        # ... and differs from the full run's values on the same candles (the seed moved)
        self.assertFalse(np.allclose(s["atr200"][199:260], self.full.series["atr200"][self.S + 199:self.S + 260]))

    def test_htf_series_keep_the_history(self):
        nat = native_m13(self.c, self.SC, self.S)
        got = {k: v for k, v in self.later.series.items() if self.later.seriesOwner[k] == "M13"}
        self.assertEqual(set(got), set(nat))
        for k in nat:
            self.assertTrue(same_array(got[k], nat[k]), k)
        # the history matters: the chart-only run lacks it (D level and HTF row on the first later bars)
        pl = self.plain.series
        self.assertFalse(same_array(got["m13_pdH"], pl["m13_pdH"]))
        self.assertFalse(same_array(got["m13_qH"], pl["m13_qH"]))
        # pointwise columns are the full run's, cut; new-period flags are never set on the first later bar
        fu = self.full.series
        for k in ("m13_pdH", "m13_pdT", "m13_t1H", "m13_qH", "m13_sH", "m13_t1S"):
            self.assertTrue(same_array(got[k], fu[k][self.S:]), k)
        for k in [k for k in got if k.startswith("m13_new") or k.endswith("New")]:
            self.assertEqual(got[k][0], 0.0, k)
            self.assertTrue(same_array(got[k][1:], fu[k][self.S + 1:]), k)

    def test_equal_relation_levels_on_a_daily_chart(self):
        c = walk(240, tf_ms=86_400_000, seed=5)
        sc = {"symbol": "BTC", "tf": "D"}
        later = phase_a(c, sc, skip=101)
        nat = native_m13(c, sc, 101)
        s = later.series
        self.assertEqual(s["m13_pdRel"][0], float(HTF.REL_CODE["equal"]))
        self.assertEqual(E._REL_EQUAL, float(HTF.REL_CODE["equal"]))
        self.assertTrue(math.isnan(s["m13_pdH"][0]) and not math.isnan(s["m13_pdH"][1]))
        self.assertEqual((s["m13_pdNew"][0], s["m13_pdNew"][1], s["m13_pdNew"][2]), (0.0, 0.0, 1.0))
        for k in nat:
            self.assertTrue(same_array(s[k], nat[k]), k)

    def test_skip_zero_scenario_key_and_validation(self):
        c = self.c[:60]
        a = E.build_context(c, self.SC, True, None, E.Registry(), skip=0)
        self.assertNotIn("_history", a.providers)
        b = E.build_context(c, {**self.SC, "skip": 7}, True, None, E.Registry())
        self.assertEqual((b.n, int(b.time[0]), b.providers["_history"]["skip"]), (53, c[7]["openTime"], 7))
        conf = [True] * 59 + [False]
        d = E.build_context(c, self.SC, conf, None, E.Registry(), skip=7)
        self.assertEqual((len(d.confirmed), bool(d.confirmed[-1]), bool(d.confirmed[0])), (53, False, True))
        for bad in (-1, 60, 1.5, True):
            with self.assertRaises(ValueError):
                E.build_context(c, self.SC, True, None, E.Registry(), skip=bad)

    def test_engine_run_from_a_later_start(self):
        out = E.run(self.c[:560], self.SC, True, skip=self.S)
        m = out["meta"]
        self.assertEqual((m["skip"], m["firstTime"], m["n"]), (self.S, self.c[self.S]["openTime"], 560 - self.S))
        r = out["records"]
        self.assertTrue(all(len(v) == 560 - self.S for v in r.values()))
        self.assertEqual(next(i for i, v in enumerate(r["r67EjRan"]) if v), 13)   # W: j < 13 has no ATR14
        self.assertTrue(all(v == 0 for v in r["invHits"]))
        audit = m["audit"] or {}
        bad = {k: v for k, v in audit.items() if k not in ("pathChecked", "coneChecked", "anchorNotLastConfirmed")
               and v}
        self.assertEqual(bad, {})


if __name__ == "__main__":
    unittest.main()
