"""Unit tests of sutr_volatility.py (SUT-R M09 Volatility, M10 Volume, M16 Regime). stdlib unittest; `python -I`.

Hand-computed fixtures cite the ARCH / MATH / REG section they check. The cross-checks drive the provider bar by bar as
the engine does (Phase A series, pre_bar on every bar, E8/E9 steps on confirmed dataOK bars) on real windows and
compare it with the Phase 5 reference ref_s9_vol.compute (rulings R-28, R-31..R-34 applied there): every compared
value must be bit-identical.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_sutr_volatility.py
"""
import datetime as dt
import json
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

import ref_s6_sessions as s6  # noqa: E402
import ref_s9_vol as S9  # noqa: E402
import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_foundation as F  # noqa: E402
import sutr_sessions as SS  # noqa: E402
import sutr_types as T  # noqa: E402
import sutr_volatility as V  # noqa: E402

HOUR = 3_600_000
UTC = dt.timezone.utc
TF_MIN = {"1h": 60, "5m": 5, "15m": 15, "4h": 240}
TF_STR = {"1h": "60", "5m": "5", "15m": "15", "4h": "240"}
W, C, N, X = (int(T.VState.WARMUP), int(T.VState.COMPRESSED), int(T.VState.NORMAL), int(T.VState.EXPANDED))


def ms(y, mo, d, hh=0, mm=0):
    return int(dt.datetime(y, mo, d, hh, mm, tzinfo=UTC).timestamp() * 1000)


def frame(times, high, low, close, volume, open_=None):
    n = len(times)
    o = np.asarray(close, float).copy() if open_ is None else np.asarray(open_, float)
    return pd.DataFrame({"time": np.asarray(times, np.int64), "open": o, "high": np.asarray(high, float),
                         "low": np.asarray(low, float), "close": np.asarray(close, float),
                         "volume": np.asarray(volume, float) if volume is not None else np.ones(n)})


def ctx_of(df, sym="NQ", tf="60", inputs=None, scenario=None, confirmed=True):
    sc = {"symbol": sym, "tf": tf, **(scenario or {})}
    return E.build_context(df, sc, confirmed, inputs, E.Registry())


def drive(ctx, m12=True, m08=None):
    """The engine's schedule for these modules: Phase A series (M02, M01, M12, M09, M10), pre_bar_m09/m10 on every bar
    (written into ctx.series as Engine._pre_bar does), step_m09/m10 at E8 and step_m16 at E9 on confirmed dataOK
    bars. m08: optional {bar: M08Out}. Returns (EngineState, {bar: BarOutputs})."""
    ctx.series.update(F.series_m02(ctx))
    ctx.series.update(F.series_m01(ctx))
    if m12:
        ctx.series.update(SS.series_m12(ctx))
    ctx.series.update(V.series_m09(ctx))
    ctx.series.update(V.series_m10(ctx))
    es = T.EngineState()
    es.m09, es.m10, es.m16 = V.init_m09(ctx), V.init_m10(ctx), V.init_m16(ctx)
    outs = {}
    for i in range(ctx.n):
        bar = T.BarView(ctx, i)
        for f in (V.pre_bar_m09, V.pre_bar_m10):
            for k, v in f(ctx, es, bar).items():
                if k not in ctx.series:
                    ctx.series[k] = np.full(ctx.n, np.nan)
                ctx.series[k][i] = v
        if bool(ctx.confirmed[i]) and bool(ctx.series["dataOK"][i]):
            bo = T.BarOutputs(i=i)
            bo.m08 = None if m08 is None else m08.get(i)
            bo.m09 = V.step_m09(ctx, es, bar, bo)
            bo.m10 = V.step_m10(ctx, es, bar, bo)
            bo.m16 = V.step_m16(ctx, es, bar, bo)
            outs[i] = bo
    return es, outs


def same(a, b):
    """Bit-identical arrays (na == na); returns (ok, first differing index)."""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    eq = (np.isnan(a) & np.isnan(b)) | (a == b)
    bad = np.flatnonzero(~eq)
    return (len(bad) == 0, int(bad[0]) if len(bad) else None)


def hourly_crypto(n_days, skip_hours=(), start=None):
    """Hourly UTC bar opens, `n_days` days from 2024-01-01 00:00 UTC, without the hours in skip_hours."""
    t0 = ms(2024, 1, 1) if start is None else start
    return [t0 + h * HOUR for h in range(n_days * 24) if (h % 24) not in skip_hours]


# =====================================================================================================================
# 1. Building blocks (hand fixtures)
# =====================================================================================================================
class TestSlotTable(unittest.TestCase):
    """ARCH §6.4 (rings of 20 sessions per slot), MATH F-17 (one mean per session), R-32 (occurrence key), R-33."""

    def test_mean_table_push_on_next_occurrence(self):
        t = V.SlotTable(20, "mean")
        t.update(3.0, 100, 2.0)
        t.update(3.0, 100, 4.0)
        self.assertEqual(t.read(3.0)[0], 0.0)            # the open occurrence is not readable yet (E-6)
        self.assertTrue(math.isnan(t.read(3.0)[1]))
        t.update(4.0, 101, 10.0)                         # next occurrence pushes (2 + 4) / 2 onto slot 3
        self.assertEqual(t.read(3.0), (1.0, 3.0))
        self.assertEqual(t.read(4.0)[0], 0.0)
        t.update(3.0, 200, float("nan"))                 # pushes 10.0 onto slot 4; opens an occurrence with no value
        self.assertEqual(t.read(4.0), (1.0, 10.0))
        t.update(4.0, 201, 1.0)                          # the empty occurrence is not pushed (RV-4)
        self.assertEqual(t.emptyOcc, 1)
        self.assertEqual(t.read(3.0), (1.0, 3.0))
        self.assertEqual(t.commits, 2)
        r = t.read(float("nan"))
        self.assertTrue(math.isnan(r[0]) and math.isnan(r[1]))

    def test_ring_cap_20_and_same_slot_new_occurrence(self):
        t = V.SlotTable(20, "mean")
        for k in range(1, 27):                           # 26 occurrences of slot 5 in a row (a hole of whole days)
            t.update(5.0, 1000 + k, float(k))
        self.assertEqual(t.read(5.0), (20.0, sum(range(6, 26)) / 20.0))   # 25 pushed, the last 20 kept: 6..25
        self.assertEqual(t.sameSlotNewOcc, 25)

    def test_median_table(self):
        t = V.SlotTable(20, "median")
        for k, v in enumerate((1.0, 10.0, 2.0)):
            t.update(7.0, k, v)
        t.update(8.0, 99, 0.0)
        self.assertEqual(t.read(7.0), (3.0, 2.0))
        t.update(7.0, 100, 4.0)
        t.update(8.0, 101, 0.0)
        self.assertEqual(t.read(7.0), (4.0, 3.0))       # median of 1, 2, 4, 10


class TestRmaPctRank(unittest.TestCase):
    def test_wilder_rma_seed_and_na(self):
        """refcommon.rma / MATH F-02: SMA seed of the first n non-na values, then a v + (1 - a) s; na holds."""
        r = V.WilderRma(3)
        out = [r.step(v) for v in (1.0, float("nan"), 2.0, 3.0, 6.0, float("nan"), 3.0)]
        self.assertTrue(all(math.isnan(x) for x in out[:3]))
        self.assertEqual(out[3], 2.0)
        s = (1.0 / 3) * 6.0 + (1.0 - 1.0 / 3) * 2.0
        self.assertEqual(out[4], s)
        self.assertTrue(math.isnan(out[5]))
        self.assertEqual(out[6], (1.0 / 3) * 3.0 + (1.0 - 1.0 / 3) * s)

    def test_percentrank_docs_rule(self):
        """MATH F-16: previous values only; na while the window reaches before bar 0 or holds an na."""
        p = V.PctRank(4)
        xs = [1.0, 2.0, 3.0, 4.0, 5.0, 0.0, 3.0, float("nan"), 1.0, 1.0, 1.0, 1.0, 2.0]
        out = [p.step(x) for x in xs]
        self.assertTrue(all(math.isnan(x) for x in out[:4]))
        self.assertEqual(out[4:7], [100.0, 0.0, 50.0])  # [1,2,3,4] <= 5; [2,3,4,5] <= 0; [3,4,5,0] <= 3 -> 2
        self.assertTrue(all(math.isnan(x) for x in out[7:12]))   # the na sits in the window of bars 8..11
        self.assertEqual(out[12], 100.0)                 # window [1, 1, 1, 1] <= 2
        ref = rc.percentrank(np.array(xs), 4)
        self.assertEqual(same(out, ref), (True, None))


class TestHysteresis(unittest.TestCase):
    """MATH F-18 / REG VOL-03: Hys-B (15, 35, 85, 65, dwell 10)."""
    P = V.HYS_OF_INPUT["Hys-B"]

    def run_seq(self, seq, p=None):
        st, dw, out = -1, 0, []
        for v in seq:
            st, dw = V.hys_step(st, dw, v, p or self.P)
            out.append((st, dw))
        return out

    def test_first_valid_and_dwell(self):
        o = self.run_seq([float("nan"), 50.0] + [90.0] * 11)
        self.assertEqual(o[0], (-1, 0))                 # undefined while pi is na
        self.assertEqual(o[1], (1, 0))                  # N, dwell 0
        self.assertEqual([x[1] for x in o[2:12]], list(range(1, 11)))   # no transition while dw < 10
        self.assertTrue(all(x[0] == 1 for x in o[2:12]))
        self.assertEqual(o[12], (2, 0))                 # E at the 11th bar of the run (minimum run 11 bars)
        self.assertEqual(self.run_seq([15.0])[0], (0, 0))   # pi <= 15 -> C
        self.assertEqual(self.run_seq([85.0])[0], (2, 0))   # pi >= 85 -> E

    def test_exits(self):
        p = self.P
        self.assertEqual(V.hys_step(2, 10, 70.0, p), (2, 11))   # E holds while pi >= 65
        self.assertEqual(V.hys_step(2, 10, 64.8, p), (1, 0))    # E -> N below 65
        self.assertEqual(V.hys_step(2, 10, 15.0, p), (0, 0))    # E -> C at <= 15
        self.assertEqual(V.hys_step(0, 10, 35.0, p), (0, 11))   # C holds at <= 35
        self.assertEqual(V.hys_step(0, 10, 35.2, p), (1, 0))    # C -> N above 35
        self.assertEqual(V.hys_step(0, 10, 85.0, p), (2, 0))    # C -> E at >= 85
        self.assertEqual(V.hys_step(1, 10, float("nan"), p), (1, 10))   # na holds state and counter
        pa = V.HYS_OF_INPUT["Hys-A"]
        self.assertEqual(V.hys_step(1, 5, 80.0, pa), (2, 0))    # Hys-A enters E at 80 after dwell 5
        self.assertEqual(V.hys_step(1, 4, 80.0, pa), (1, 5))


class TestLabelAndDq(unittest.TestCase):
    def test_regime_label(self):
        """ARCH §3.1 row 16 'volatility · trend · abnormal'; REG VOL-06 (RI-8 ceil(H/4)); TRD-01 INSUFFICIENT."""
        self.assertEqual(V.regime_label(X, 1, 3, 60)[0], "EXPANDED · TREND · abnormal")
        self.assertEqual(V.regime_label(W, None, None, 60)[0], "WARMUP")
        self.assertEqual(V.regime_label(N, -1, 15, 60)[0], "NORMAL · RANGE")           # 15 = ceil(60/4): not <
        self.assertEqual(V.regime_label(C, 0, 4, 20)[0], "COMPRESSED · TRANSITION · abnormal")   # ceil(20/4) = 5

    def test_vol_dq(self):
        """RV-11: availability (RF-8) first, then the R-34 warm-up, then wV = 0 -> DEGRADED."""
        v = np.ones(200)
        self.assertEqual(V.vol_dq(v, 50, "futures", 0.0)[0], T.DQ.WARMING)
        self.assertEqual(V.vol_dq(v, 150, "futures", 1.0)[0], T.DQ.OK)
        self.assertEqual(V.vol_dq(v, 150, "futures", 0.0)[0], T.DQ.DEGRADED)            # constant volume
        self.assertEqual(V.vol_dq(v, 150, "index", 0.0)[0], T.DQ.DEGRADED)              # wFeed 0 type
        v2 = v.copy()
        v2[150] = np.nan
        self.assertEqual(V.vol_dq(v2, 150, "futures", 0.0)[0], T.DQ.DEGRADED)           # na volume (R-34)
        self.assertEqual(V.vol_dq(v2, 20, "crypto", 0.0)[0], T.DQ.WARMING)
        v3 = v.copy()
        v3[:60] = 0.0
        self.assertEqual(V.vol_dq(v3, 40, "crypto", 0.0)[0], T.DQ.DEGRADED)             # Σ50 = 0 wins over warm-up


# =====================================================================================================================
# 2. Synthetic runs with hand-computed values
# =====================================================================================================================
class TestConstantTrRun(unittest.TestCase):
    """Crypto 1h (CRYPTO template, UTC, 24 slots), high-low = 2 and a constant close: TR = A = 2 on every bar.
    Hand values: dataOK from bar 13 (A first valid, F-02); ratio = 1.0 (n < 5) or TR/m = 1.0 (F-17); dsX = 1.0 from bar
    13; pct_ds = 100 (every previous value <= the current) from bar 513, the first bar whose 500-bar window holds no
    na (R-32). slotN at bar 24d + j = completed engine occurrences of slot j: d for j >= 13, d - 1 for j < 13 (bars
    0..12 are not engine bars); the last bar with slotN < 5 is d = 5, j = 12 (bar 132), so the 500-engine-bar minimum
    first reaches 5 at bar 632 (R-32 WARMUP): vState = WARMUP before, EXPANDED (pi 100 >= 85) from 632."""

    @classmethod
    def setUpClass(cls):
        t = hourly_crypto(40)
        n = len(t)
        d = np.arange(n) // 24
        vol = (d + 1) * (1.0 + 0.5 * (np.arange(n) % 2))         # never 20 identical values in a row
        cls.df = frame(t, np.full(n, 101.0), np.full(n, 99.0), np.full(n, 100.0), vol)
        cls.ctx = ctx_of(cls.df, "BTC", "60")
        cls.es, cls.outs = drive(cls.ctx)

    def test_series(self):
        S = self.ctx.series
        self.assertTrue(np.all(np.isnan(S["m09_pctDs"][:513])))
        self.assertTrue(np.all(S["m09_pctDs"][513:] == 100.0))
        self.assertTrue(np.all(S["m09_dsRatio"] == 1.0))
        self.assertTrue(np.all(np.isnan(S["m09_dsX"][:13])) and np.all(S["m09_dsX"][13:] == 1.0))
        i = np.arange(self.ctx.n)
        d, j = i // 24, i % 24
        exp_n = np.minimum(np.where(j >= 13, d, np.maximum(d - 1, 0)), 20)
        self.assertEqual(same(S["m09_slotN"], exp_n), (True, None))
        self.assertTrue(np.all(np.isnan(S["m09_shock"][:14])) and np.all(S["m09_shock"][14:] == 0.0))  # F-20

    def test_warmup_and_state(self):
        o = self.outs
        self.assertEqual(min(o), 13)
        self.assertTrue(all(o[k].m09.vState == W for k in o if k < 632))
        self.assertTrue(all(o[k].m09.vState == X for k in o if k >= 632))
        self.assertEqual(self.es.m09.warmBar, 632)
        self.assertEqual(o[631].m09.slotWarmMin, 4)
        self.assertEqual(o[632].m09.slotWarmMin, 5)
        self.assertEqual(o[632].m09.dwell, 0)
        self.assertEqual(o[650].m09.dwell, 18)
        self.assertEqual(o[632].m09.pct, 100.0)
        self.assertTrue(o[632].m16.expanded and not o[632].m16.regimeChange)   # leaving WARMUP is not a change
        self.assertEqual(o[632].m16.regimeLbl, "EXPANDED")      # no M08 output: trend part omitted
        self.assertIsNone(o[700].m09.shockAge)
        self.assertEqual(o[700].m09.shockWin, False)            # R-32: 0 before the first shock

    def test_tercile_and_qreg(self):
        """F-19 / F-43: psi = percentrank(A/C) = 100 from 513 -> g = 2; gAge = t - 513; Q_reg = 1 from gAge 10."""
        o = self.outs
        self.assertIsNone(o[512].m09.g)
        self.assertEqual(o[513].m09.g, 2)
        self.assertEqual(o[600].m09.gAge, 87)
        self.assertEqual(o[522].m16.qReg, 0.8)
        self.assertEqual(o[523].m16.qReg, 1.0)
        self.assertEqual(o[100].m16.qReg, 0.8)                  # INSUFFICIENT -> 0.8 (VOL-07)

    def test_volume(self):
        """F-22 / R-33 / R-34: wV = 0 until bar 99, then 0.6 (crypto); RVOL = (d + 1) / median(stored d' + 1)."""
        o = self.outs
        self.assertEqual(o[98].m10.wV, 0.0)
        self.assertEqual(o[98].m10.volDq, int(T.DQ.WARMING))
        self.assertEqual(o[99].m10.wV, 0.6)
        self.assertEqual(o[99].m10.volDq, int(T.DQ.OK))
        b = 24 * 10 + 13                                        # d = 10, j = 13: ring holds days 0..9 -> 1..10
        self.assertEqual(o[b].m10.volSlotN, 10.0)
        self.assertEqual(o[b].m10.rvol, 11.0 / 5.5)
        self.assertFalse(o[b].m10.thin)
        self.assertTrue(math.isnan(o[24 * 10 + 12].m10.rvol))  # j = 12 holds days 1..9 only: < 10 sessions
        b = 24 * 11 + 12                                        # d = 11, j = 12: days 1..10 -> 2..11, median 6.5
        self.assertEqual(o[b].m10.rvol, 12.0 / 6.5)

    def test_matches_reference(self):
        ref = S9.compute(self.df, 60, "BTC", {"H": self.ctx.H})
        S = self.ctx.series
        for a, b in (("m09_pi", "pi"), ("m09_slotN", "slotN"), ("m10_rvol", "rvol"), ("m10_wV", "wV")):
            self.assertEqual(same(S[a], ref[b]), (True, None), a)
        eng = sorted(self.outs)
        self.assertEqual(same([self.outs[k].m09.vState for k in eng], ref["vState"].to_numpy()[eng] + 1),
                         (True, None))


class TestNonEngineLatch(unittest.TestCase):
    """RV-5 / ARCH §6.3 / R-32 latch evaluated on a confirmed NON-engine bar. Crypto 1h, slot 05 UTC never traded until
    the probe bar. A bar with na high (TR na -> dsX na) puts an na in pct_ds's window, so pi is first valid 501
    bars later, on bar L, whose open is na (dataOK false: a non-engine bar) while the 500-engine-bar slot minimum
    (held) is already 5: the latch closes on L. The next engine bar is the first 05:00 bar (slotN 0 -> minimum 0), so
    warm_now is false there; only the latch from L lets Hys-B start on it (ref_s9 computes the latch on every bar)."""

    @classmethod
    def setUpClass(cls):
        t = hourly_crypto(60, skip_hours=(5,))
        L = next(k for k in range(950, len(t)) if dt.datetime.fromtimestamp(t[k] / 1000, UTC).hour == 4)
        t = t[:L + 1] + [t[L] + HOUR] + [x for x in t[L + 1:]]
        n = len(t)
        rng = np.random.default_rng(7)
        close = 100.0 + np.cumsum(rng.normal(0.0, 0.5, n))
        rngs = np.abs(rng.normal(1.0, 0.3, n)) + 0.2
        high, low = close + rngs / 2, close - rngs / 2
        k_na = L - 501
        high[k_na] = np.nan
        open_ = close.copy()
        open_[L] = np.nan
        cls.L, cls.k_na = L, k_na
        cls.df = frame(t, high, low, close, np.full(n, 5.0) + (np.arange(n) % 3), open_=open_)
        cls.ctx = ctx_of(cls.df, "BTC", "60")
        cls.es, cls.outs = drive(cls.ctx)

    def test_latch_on_non_engine_bar(self):
        S, L = self.ctx.series, self.L
        self.assertFalse(bool(S["dataOK"][L]))
        self.assertTrue(np.isnan(S["m09_pi"][L - 1]) and not np.isnan(S["m09_pi"][L]))
        self.assertEqual(self.es.m09.warmBar, L)
        self.assertTrue(self.es.m09.warmOnNonEngine)
        o = self.outs[L + 1]
        self.assertEqual(o.m09.slotIdx, 5)
        self.assertEqual(o.m09.slotN, 0.0)
        self.assertEqual(o.m09.slotWarmMin, 0)
        self.assertFalse(o.m09.volWarmNow)
        self.assertTrue(o.m09.volWarm)
        self.assertNotEqual(o.m09.vState, W)

    def test_matches_reference(self):
        ref = S9.compute(self.df, 60, "BTC", {"H": self.ctx.H})
        eng = sorted(self.outs)
        for f, col, add in (("vState", "vState", 1), ("volWarm", "volWarm", 0), ("dwell", "hysDwell", 0)):
            got = [getattr(self.outs[k].m09, f) for k in eng]
            want = ref[col].to_numpy()[eng] + add
            if f == "dwell":
                want = np.nan_to_num(want, nan=0.0)
            self.assertEqual(same(got, want), (True, None), f)
        self.assertEqual(same(self.ctx.series["m09_pi"], ref["pi"]), (True, None))


class TestEdgeCases(unittest.TestCase):
    def test_above_1h_uses_pct_raw(self):
        """R-28 / F-16: above 1h no slots: pi = percentrank(A, 500), RVOL na, no table, slotWarmMin None."""
        df = rc.load(("NQ", "4h"), bars=700)
        ctx = ctx_of(df, "NQ", "240")
        es, outs = drive(ctx)
        o = outs[600]
        self.assertFalse(o.m09.pctIsDs)
        self.assertEqual(o.m09.pct, ctx.series["m09_pctRaw"][600])
        self.assertIsNone(o.m09.slotWarmMin)
        self.assertTrue(math.isnan(o.m10.rvol) and not o.m10.thin and not o.m10.thinValid)
        self.assertEqual(es.m09.table.updates, 0)
        self.assertEqual(es.m09.warmBar, 513)                   # warm = pi valid (no slot condition)

    def test_no_template(self):
        """R-28: a futures symbol without a CME prefix has no template -> slotIdx na, pi = pct_raw, RVOL na."""
        df = rc.load(("NQ", "1h"), bars=700)
        ctx = ctx_of(df, "NQ", "60", scenario={"symbol_info": {"prefix": "EUREX"}})
        es, outs = drive(ctx)
        self.assertFalse(es.m09.useDs)
        self.assertTrue(np.all(np.isnan(ctx.series["m09_occKey"])))
        self.assertEqual(outs[650].m09.pct, ctx.series["m09_pctRaw"][650])
        self.assertTrue(math.isnan(outs[650].m10.rvol))
        self.assertEqual(es.m10.table.updates, 0)

    def test_session_template_input(self):
        """ARCH §17.5 group 5 input: 'crypto' on NQ puts the slots and the occurrence date in UTC (RV-2, RV-3)."""
        df = rc.load(("NQ", "1h"), bars=300)
        ctx = ctx_of(df, "NQ", "60", inputs={"sessTemplate": "crypto"})
        ctx.series.update(F.series_m02(ctx))
        ctx.series.update(SS.series_m12(ctx))
        S = V.series_m09(ctx)
        f = s6.local_fields(np.asarray(ctx.time, np.int64), "Etc/UTC")
        self.assertTrue(np.array_equal(S["m09_occKey"], (f["datekey"] * 100 + f["hour"]).astype(float)))

    def test_dst_fall_back_one_occurrence(self):
        """RV-3: on 2024-11-03 the New York hour 01:00 repeats (05:00 and 06:00 UTC); with the CME template both bars
        are slot 1 of date 20241103, so they form ONE occurrence whose mean is pushed once."""
        t = [ms(2024, 10, 20) + h * HOUR for h in range(20 * 24)]
        n = len(t)
        hl = 1.0 + (np.arange(n) % 5) * 0.25
        df = frame(t, 100 + hl / 2, 100 - hl / 2, np.full(n, 100.0), np.ones(n))
        ctx = ctx_of(df, "NQ", "60")
        es, outs = drive(ctx)
        a, b = t.index(ms(2024, 11, 3, 5)), t.index(ms(2024, 11, 3, 6))
        S = ctx.series
        self.assertEqual(S["m12_slotIdx"][a], 1.0)
        self.assertEqual(S["m12_slotIdx"][b], 1.0)
        self.assertEqual(S["m09_occKey"][a], S["m09_occKey"][b])
        self.assertEqual(S["m09_slotN"][b], S["m09_slotN"][a])     # nothing pushed between the two bars
        k = t.index(ms(2024, 11, 4, 6))                              # next day 01:00 EST
        self.assertEqual(S["m09_slotN"][k], S["m09_slotN"][a] + 1)
        tr = S["tr"]
        ring = es.m09.table.rings[1]
        self.assertIn((tr[a] + tr[b]) / 2.0, list(ring))
        ref = S9.compute(df, 60, "NQ", {"H": ctx.H})
        self.assertEqual(same(S["m09_slotM"], ref["slotM"]), (True, None))

    def test_na_volume_bar(self):
        """R-34: an na volume bar has wV 0 (volDq DEGRADED) and adds nothing to its occurrence (RV-12)."""
        df = rc.load(("ES", "5m"), bars=600).copy()
        df.loc[300, "volume"] = np.nan
        ctx = ctx_of(df, "ES", "5")
        es, outs = drive(ctx)
        self.assertEqual(outs[300].m10.wV, 0.0)
        self.assertEqual(outs[300].m10.volDq, int(T.DQ.DEGRADED))
        self.assertTrue(math.isnan(outs[300].m10.rvol))
        ref = S9.compute(df, 5, "ES", {"H": ctx.H})
        for a, b in (("m10_wV", "wV"), ("m10_volSlotMed", "volSlotMed"), ("m10_rvol", "rvol")):
            self.assertEqual(same(ctx.series[a], ref[b]), (True, None), a)

    def test_unconfirmed_last_bar(self):
        """ARCH §4.3 V5: the unconfirmed real-time bar runs Phase A only; no E8 write, no latch move (RV-5)."""
        df = rc.load(("NQ", "1h"), bars=700)
        conf = [True] * 699 + [False]
        ctx = ctx_of(df, "NQ", "60", confirmed=conf)
        es, outs = drive(ctx)
        self.assertNotIn(699, outs)
        self.assertEqual(es.m09.lastBar, 698)
        self.assertFalse(np.isnan(ctx.series["m09_pi"][699]))
        ctx2 = ctx_of(df.iloc[:699].reset_index(drop=True), "NQ", "60")
        es2, _ = drive(ctx2)
        self.assertEqual(es.m09.table.commits, es2.m09.table.commits)
        self.assertEqual(es.m09.warm, es2.m09.warm)

    def test_m16_trend_and_abnormal(self):
        """REG VOL-06 / TRD-01: the trend part follows M08's trState (None -> omitted); abnormal while shockAge <
        ceil(H/4) (RV-13)."""
        st = T.EngineState()
        st.m16 = V.init_m16(None)
        df = rc.load(("NQ", "1h"), bars=50)
        ctx = ctx_of(df, "NQ", "60")
        bar = T.BarView(ctx, 20)
        bo = T.BarOutputs(i=20)
        bo.m09 = V.M09OutX(vState=N, shockAge=2)
        bo.m08 = T.M08Out(trState=-1)
        o = V.step_m16(ctx, st, bar, bo)
        self.assertEqual(o.regimeLbl, "NORMAL · RANGE · abnormal")
        self.assertFalse(o.regimeChange)                       # WARMUP -> NORMAL is not a change
        bo.m09 = V.M09OutX(vState=X, shockAge=None)
        bo.m08 = types.SimpleNamespace(trState=None)
        o = V.step_m16(ctx, st, bar, bo)
        self.assertEqual(o.regimeLbl, "EXPANDED")
        self.assertTrue(o.regimeChange and o.expanded)
        self.assertEqual(st.m16.changes, 1)


# =====================================================================================================================
# 3. Cross-checks with ref_s9_vol on real windows (bit-identical)
# =====================================================================================================================
class TestCrossCheckReference(unittest.TestCase):
    SERIES = (("m09_pctRaw", "pctRaw"), ("m09_psi", "psi"), ("m09_terc", "terc"), ("m09_gAge", "gAge"),
              ("m09_shock", "shock"), ("m09_pi", "pi"), ("m10_wV", "wV"), ("m10_wFeed", "wFeed"),
              ("m10_rvol", "rvol"), ("m10_thin", "thinFlag"), ("dataOK", "dataOK"), ("tr", "tr"), ("atr14", "atr14"))
    DS = (("m09_slotN", "slotN"), ("m09_slotM", "slotM"), ("m09_dsRatio", "dsRatio"), ("m09_dsX", "dsX"),
          ("m09_pctDs", "pctDs"), ("m10_volSlotN", "volSlotN"), ("m10_volSlotMed", "volSlotMed"))

    def check(self, sym, tf, bars, data=None, params=None, scenario=None, inputs=None):
        df = rc.load((data or sym, tf), bars=bars)
        return self.check_df(df, sym, TF_STR[tf], TF_MIN[tf], params, scenario, inputs)

    def check_df(self, df, sym, tf, tf_min, params=None, scenario=None, inputs=None):
        ctx = ctx_of(df, sym, tf, inputs=inputs, scenario=scenario)
        es, outs = drive(ctx)
        p = {"H": ctx.H, **(params or {})}
        ref = S9.compute(df, tf_min, sym, p)
        S = ctx.series
        for a, b in self.SERIES + (self.DS if es.m09.useDs else ()):
            self.assertEqual(same(S[a], ref[b]), (True, None), f"{sym} {tf} {a}")
        eng = np.flatnonzero(ref["dataOK"].to_numpy() == 1)
        self.assertEqual(sorted(outs), eng.tolist())
        rv = ref.iloc[eng]
        o9 = [outs[k].m09 for k in eng]
        o10 = [outs[k].m10 for k in eng]
        o16 = [outs[k].m16 for k in eng]
        nn = lambda x: np.nan if x is None else float(x)  # noqa: E731
        cols = (([o.vState for o in o9], rv["vState"].to_numpy() + 1),            # RV-1
                ([o.dwell for o in o9], np.nan_to_num(rv["hysDwell"].to_numpy(), nan=0.0)),
                ([o.volWarm for o in o9], rv["volWarm"]), ([o.volWarmNow for o in o9], rv["volWarmNow"]),
                ([nn(o.slotWarmMin) for o in o9], rv["volSlotMin"]), ([nn(o.shockAge) for o in o9], rv["shockAge"]),
                ([nn(o.shockWin) for o in o9], rv["shockWin"]), ([nn(o.g) for o in o9], rv["terc"]),
                ([o.pct for o in o9], rv["pi"]), ([o.regimeChange for o in o16], rv["regimeChg"]),
                ([o.qReg for o in o16], rv["qReg"]), ([o.rvol for o in o10], rv["rvol"]),
                ([o.wV for o in o10], rv["wV"]))
        for k, (got, want) in enumerate(cols):
            self.assertEqual(same(got, want), (True, None), f"{sym} {tf} engine column {k}")
        if es.m09.useDs:
            d = ref.attrs["s9"]["tables"]
            for tb, key in ((es.m09.table, "tr_table"), (es.m10.table, "vol_table")):
                self.assertEqual((tb.commits, tb.sameSlotNewOcc, tb.emptyOcc),
                                 (d[key]["commits"], d[key]["same_slot_new_occ"], d[key]["empty_occ"]))
        return es, outs

    def test_nq_1h(self):
        self.check("NQ", "1h", 2500)

    def test_es_5m(self):
        self.check("ES", "5m", 2500)

    def test_btc_1h(self):
        self.check("BTC", "1h", 2500)

    def test_nq_15m(self):
        self.check("NQ", "15m", 2500)

    def test_nq_4h_raw(self):
        es, _ = self.check("NQ", "4h", 1200)
        self.assertFalse(es.m09.useDs)

    def test_eurusd_tick_volume(self):
        """F-22: forex with syminfo.volumetype 'tick' -> wFeed 0.4 (RI-4)."""
        es, outs = self.check("EURUSD", "1h", 2500, data="EURUSD_1H")
        self.assertEqual(outs[200].m10.wFeed, 0.4)

    def test_tv9_compare(self):
        self.check("NQ", "1h", 2500, params={"compare": "tv9"}, scenario={"m09_compare": "tv9", "m10_compare": "tv9"})

    def test_hys_a(self):
        self.check("NQ", "1h", 2500, params={"hys": "A"}, inputs={"volHysteresis": "Hys-A"})

    def test_m12_series_absent(self):
        """RV-2: without M12's series the provider computes the same slots itself (m09_slotIdx)."""
        df = rc.load(("NQ", "1h"), bars=900)
        a = ctx_of(df, "NQ", "60")
        b = ctx_of(df, "NQ", "60")
        drive(a)
        drive(b, m12=False)
        self.assertNotIn("m12_slotIdx", b.series)
        self.assertEqual(same(a.series["m12_slotIdx"], b.series["m09_slotIdx"]), (True, None))
        for k in ("m09_pi", "m09_slotN", "m10_rvol"):
            self.assertEqual(same(a.series[k], b.series[k]), (True, None), k)


class TestCrossCheckStress(TestCrossCheckReference):
    """The same bit-identical cross-check on the E13 stress scenarios (D8; synthetic or descriptive-only segments)
    that exercise the edge cases: S02 flat line (A = 0: dataOK false, shock na, MATH §0.3), S05 gaps, S16 na volume
    and S17 partial volume (R-34, RV-12), S22 data holes, S30 / S32 DST fall and spring (RV-3), S37 FX (tick volume)."""
    STRESS_OUT = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "stress", "out"))

    def load(self, sid):
        path = os.path.join(self.STRESS_OUT, sid + ".json")
        if not os.path.isfile(path):
            self.skipTest(f"{sid} not generated (apex/validation/stress/make_stress.py)")
        with open(os.path.join(self.STRESS_OUT, "manifest.json")) as fh:
            meta = next(x for x in json.load(fh)["scenarios"] if x["id"] == sid)
        with open(path) as fh:
            rows = json.load(fh)
        df = pd.DataFrame({"time": np.array([r["openTime"] for r in rows], np.int64),
                           **{k: np.array([np.nan if r.get(k) is None else r[k] for r in rows], float)
                              for k in ("open", "high", "low", "close", "volume")}})
        return df, meta["symbol"], str(meta["tf"])

    def stress(self, sid, **kw):
        df, sym, tf = self.load(sid)
        return self.check_df(df, sym, tf, int(tf), **kw)

    def test_s02_flatline(self):
        """A flat line decays A towards 0. M01's dataOK compares A > 0 with the nine-digit rounding (sutr_foundation
        RF-15), so on the bars with 0 < A < 5e-10 the engine does not run and the tables are not written; ref_s9's
        default data_ok compares raw (RV-18). With the "tv9" switch on both sides the two agree bit for bit.
        R-72: ta.percentrank is a built-in and compares raw in every mode, while ref_s9's "tv9" also rounds the
        percentrank operands, so the reference's percentrank is held raw here (a wrapper over refcommon)."""
        from unittest import mock
        pr = rc.percentrank
        raw_pr = lambda *a, **k: pr(*a, **{**k, "round9_compare": False})       # noqa: E731
        with mock.patch.object(S9.rc, "percentrank", raw_pr):
            es, outs = self.stress("S02_flatline_synth", params={"compare": "tv9"},
                                   scenario={"m09_compare": "tv9", "m10_compare": "tv9"})
        self.assertLess(len(outs), es.m09.lastBar + 1)          # A ~ 0 bars are not engine bars

    def test_s02_dataok_reading(self):
        """RV-18: with raw comparisons the only difference from ref_s9 is dataOK on the bars with 0 < A < 5e-10."""
        df, sym, tf = self.load("S02_flatline_synth")
        ctx = ctx_of(df, sym, tf)
        ctx.series.update(F.series_m02(ctx))
        ctx.series.update(F.series_m01(ctx))
        ref = S9.compute(df, int(tf), sym, {"H": ctx.H})
        a = ctx.series["atr14"]
        diff = np.flatnonzero(ctx.series["dataOK"].astype(bool) != ref["dataOK"].to_numpy().astype(bool))
        self.assertGreater(len(diff), 0)
        self.assertTrue(np.all((a[diff] > 0) & (rc.round9(a[diff]) == 0.0)))

    def test_s05_gaps(self):
        self.stress("S05_gaps_synth")

    def test_s16_vol_nan(self):
        es, outs = self.stress("S16_vol_nan_real")
        self.assertEqual(es.m10.table.commits, 0)
        self.assertTrue(all(o.m10.wV == 0.0 and o.m10.volDq == int(T.DQ.DEGRADED) for o in outs.values()))

    def test_s17_vol_partial(self):
        self.stress("S17_vol_partial_real")

    def test_s22_data_holes(self):
        self.stress("S22_data_holes_real")

    def test_s30_dst_fall(self):
        self.stress("S30_dst_fall_1h_real")

    def test_s32_dst_spring_5m(self):
        self.stress("S32_dst_spring_5m_real")

    def test_s37_fx(self):
        self.stress("S37_fx_synth")


# =====================================================================================================================
# 4. Contract: provider functions, output types, bad inputs
# =====================================================================================================================
class TestContract(unittest.TestCase):
    def test_registry_resolves_functions(self):
        reg = E.Registry()
        for m, names in (("M09", ("series_m09", "pre_bar_m09", "init_m09", "step_m09")),
                         ("M10", ("series_m10", "pre_bar_m10", "init_m10", "step_m10")),
                         ("M16", ("init_m16", "step_m16"))):
            for nm in names:
                self.assertIs(reg.fn(m, nm), getattr(V, nm), nm)

    def test_output_types(self):
        df = rc.load(("NQ", "1h"), bars=120)
        ctx = ctx_of(df, "NQ", "60")
        _, outs = drive(ctx)
        o = outs[100]
        self.assertIsInstance(o.m09, T.M09Out)
        self.assertIsInstance(o.m10, T.M10Out)
        self.assertIsInstance(o.m16, T.M16Out)
        self.assertIsInstance(o.m09.vState, int)
        self.assertIsInstance(o.m09.dwell, int)
        self.assertIsInstance(o.m10.thin, bool)
        self.assertEqual(o.m16.regimeLbl, "WARMUP")

    def test_bad_inputs(self):
        df = rc.load(("NQ", "1h"), bars=50)
        with self.assertRaises(ValueError):
            V.init_m09(ctx_of(df, "NQ", "60", scenario={"m09_compare": "tv8"}))
        with self.assertRaises(ValueError):
            V.init_m09(ctx_of(df, "NQ", "60", inputs={"volHysteresis": "Hys-C"}))


# =====================================================================================================================
# 6. Independent verifier regression cases (2026-12-11). Expected values are derived by hand from ARCH / MATH, not from
#    the provider or ref_s9_vol; notes/volatility.md "Verification (independent verifier)" lists the derivations.
# =====================================================================================================================
def _hys_f18(st, dw, v, p):
    """A second transcription of MATH F-18, written from the formula: st None / "C" / "N" / "E"; v na -> hold."""
    lo_in, lo_out, hi_in, hi_out, dwell = p
    if v != v:
        return st, dw
    if st is None:
        return ("C" if v <= lo_in else "E" if v >= hi_in else "N"), 0
    if dw < dwell:
        return st, dw + 1
    if st == "N":
        new = "C" if v <= lo_in else "E" if v >= hi_in else "N"
    elif st == "C":
        new = "E" if v >= hi_in else "N" if v > lo_out else "C"
    else:
        new = "C" if v <= lo_in else "N" if v < hi_out else "E"
    return (new, 0) if new != st else (st, dw + 1)


class TestVerifierHandCases(unittest.TestCase):
    """Verifier regression cases: F-18 grid, R-32 warm bar, E-6 same-slot hole, F-21 RVOL, F-22 / R-34 wV, F-20
    shock boundary, F-43 Q_reg boundary."""

    T0 = ms(2024, 1, 1)

    def test_f18_grid_against_second_transcription(self):
        code = {None: -1, "C": 0, "N": 1, "E": 2}
        inv = {v: k for k, v in code.items()}
        params = {"Hys-B": (15.0, 35.0, 85.0, 65.0, 10), "Hys-A": (20.0, 30.0, 80.0, 70.0, 5)}
        grid = [k * 0.2 for k in range(501)] + [float("nan")]
        for name, pi in params.items():
            p = V.HYS_OF_INPUT[name]
            for st in (None, "C", "N", "E"):
                for dw in range(1 if st is None else 13):
                    for v in grid:
                        a = V.hys_step(code[st], dw, v, p)
                        self.assertEqual((inv[a[0]], a[1]), _hys_f18(st, dw, v, pi), (name, st, dw, v))
        p = V.HYS_OF_INPUT["Hys-B"]
        self.assertEqual(V.hys_step(1, 10, 15.0, p), (0, 0))      # N, pi = enter_lo exactly -> C
        self.assertEqual(V.hys_step(0, 10, 35.0, p), (0, 11))     # C, pi = leave_lo exactly (not > 35) -> stays C
        self.assertEqual(V.hys_step(2, 10, 65.0, p), (2, 11))     # E, pi = leave_hi exactly (not < 65) -> stays E
        self.assertEqual(V.hys_step(2, 9, 0.0, p), (2, 10))       # dwell 9 < 10 blocks the transition

    def test_warm_bar_crypto_5m_constant_tr(self):
        # Crypto 5m (UTC, 30-minute slots). Engine bars from 13 (01:05, slot 2). Phase A slotN(day d, slot j) = d for
        # j >= 2 and d - 1 for j in {0, 1}. Last engine bar with slotN < 5: day 5 slot 1, bar 5 * 288 + 11 = 1451.
        # R-32: all of the last 500 engine bars >= 5 -> first warm bar 1451 + 500 = 1951.
        n = 288 * 9
        t = [self.T0 + k * 300_000 for k in range(n)]
        df = frame(t, np.full(n, 101.0), np.full(n, 99.0), np.full(n, 100.0), 1.0 + (np.arange(n) % 7))
        ctx = ctx_of(df, "BTC", "5")
        es, outs = drive(ctx)
        self.assertEqual(es.m09.warmBar, 1951)
        self.assertEqual(float(ctx.series["m09_slotN"][1451]), 4.0)
        self.assertEqual(float(ctx.series["m09_slotN"][1452]), 5.0)
        self.assertEqual((outs[1950].m09.vState, outs[1951].m09.vState), (W, X))
        self.assertEqual((outs[1950].m09.slotWarmMin, outs[1951].m09.slotWarmMin), (4, 5))

    def test_same_slot_hole_e6(self):
        # Crypto 1h: days 0-9 full, day 10 hours 0-5, a hole to day 12 05:00. Day 10's slot-5 occurrence is pushed at E8
        # of day 12 05:00, so Phase A of that bar reads days 1-9 (day 0 05:00 is bar 5, before the engine): 9.
        # Day 12 06:00: days 1-9 = 9. Day 13 05:00: days 1-10 and 12 = 11. Day 13 04:00: days 1-10 = 10.
        d = 24
        keep = [h for h in range(16 * d) if h < 10 * d + 6 or h >= 12 * d + 5]
        t = [self.T0 + h * HOUR for h in keep]
        n = len(t)
        rng = np.random.default_rng(3)
        c = 100 + np.cumsum(rng.normal(0, 0.3, n))
        r = 0.5 + np.abs(rng.normal(0, 0.3, n))
        df = frame(t, c + r / 2, c - r / 2, c, np.full(n, 10.0) + (np.arange(n) % 4))
        ctx = ctx_of(df, "BTC", "60")
        drive(ctx)
        ix = {h: k for k, h in enumerate(keep)}
        sn = ctx.series["m09_slotN"]
        self.assertEqual([float(sn[ix[h]]) for h in (12 * d + 5, 12 * d + 6, 13 * d + 5, 13 * d + 4)],
                         [9.0, 9.0, 11.0, 10.0])
        self.assertEqual(float(ctx.series["m10_volSlotN"][ix[13 * d + 5]]), 11.0)
        tr = ctx.series["tr"]
        s = 0.0
        for day in list(range(1, 11)) + [12]:                       # one bar per occurrence: the mean is that TR
            s += tr[ix[day * d + 5]]
        self.assertEqual(float(ctx.series["m09_slotM"][ix[13 * d + 5]]), s / 11)

    def test_rvol_ring_and_thin(self):
        # Crypto 1h; slot 20 gets volume 2d + 2 on day d, every other hour 5. Day 9: 9 stored means -> na. Day 10:
        # ring 2..20 (10 values), median 11, volume 22 -> 2.0. Day 11 (volume 3): ring 2..22 (11 values), median 12
        # -> 0.25, THIN. Day 12 (volume 0): ring 2..22 and 3 (12 values), median 11 -> 0.0, THIN.
        d = 24
        n = 14 * d
        t = [self.T0 + h * HOUR for h in range(n)]
        vol = np.full(n, 5.0)
        for day in range(14):
            vol[day * d + 20] = 2.0 * day + 2.0
        vol[11 * d + 20] = 3.0
        vol[12 * d + 20] = 0.0
        rng = np.random.default_rng(4)
        c = 100 + np.cumsum(rng.normal(0, 0.3, n))
        r = 0.5 + np.abs(rng.normal(0, 0.3, n))
        ctx = ctx_of(frame(t, c + r / 2, c - r / 2, c, vol), "BTC", "60")
        _, outs = drive(ctx)
        self.assertTrue(math.isnan(outs[9 * d + 20].m10.rvol))
        self.assertEqual(outs[10 * d + 20].m10.rvol, 2.0)
        self.assertEqual((outs[11 * d + 20].m10.rvol, outs[11 * d + 20].m10.thin), (0.25, True))
        self.assertEqual((outs[12 * d + 20].m10.rvol, outs[12 * d + 20].m10.thin), (0.0, True))
        self.assertEqual(outs[12 * d + 20].m10.volSlotMed, 11.0)

    def test_wv_boundaries(self):
        # Crypto (wFeed 0.6). R-34: 0 before bar 99. Zero share over 100 bars: 10 % keeps 0.6, 11 % halves it.
        # 19 identical values keep it, 20 identical -> constant volume -> 0. An na volume -> 0 and DEGRADED.
        n = 400
        t = [self.T0 + h * HOUR for h in range(n)]
        vol = 1.0 + (np.arange(n) % 9)
        vol[150:160] = 0.0
        vol[250:261] = 0.0
        vol[300:320] = 7.0
        vol[340] = np.nan
        c = 100 + np.cumsum(np.random.default_rng(5).normal(0, 0.3, n))
        ctx = ctx_of(frame(t, c + 0.4, c - 0.4, c, vol), "BTC", "60")
        _, outs = drive(ctx)
        w = ctx.series["m10_wV"]
        got = [float(w[i]) for i in (98, 99, 200, 259, 260, 318, 319, 340, 341, 360)]
        self.assertEqual(got, [0.0, 0.6, 0.6, 0.6, 0.3, 0.3, 0.0, 0.0, 0.3, 0.6])
        self.assertEqual(outs[340].m10.volDq, int(T.DQ.DEGRADED))

    def test_shock_boundary_and_clock(self):
        # Constant range 2 -> A = 2.0 exactly. Bar 100: TR = 103 - 97 = 6 = 3 A[1] -> shock (>=). Bar 200: TR 5.99 ->
        # none. Bar 13: A[12] na -> na. shockAge counts chart bars; abnormal while shockAge < ceil(60 / 4) = 15.
        n = 400
        t = [self.T0 + h * HOUR for h in range(n)]
        hi = np.full(n, 101.0)
        lo = np.full(n, 99.0)
        hi[100], lo[100] = 103.0, 97.0
        hi[200], lo[200] = 102.99, 97.0
        ctx = ctx_of(frame(t, hi, lo, np.full(n, 100.0), 1.0 + (np.arange(n) % 9)), "BTC", "60")
        _, outs = drive(ctx)
        sh = ctx.series["m09_shock"]
        self.assertEqual(float(ctx.series["atr14"][99]), 2.0)
        self.assertTrue(math.isnan(sh[13]))
        self.assertEqual([float(sh[i]) for i in (14, 100, 200)], [0.0, 1.0, 0.0])
        self.assertEqual((outs[99].m09.shockAge, outs[100].m09.shockAge), (None, 0))
        self.assertEqual((outs[114].m09.shockAge, outs[114].m16.abnormal), (14, True))
        self.assertEqual((outs[115].m09.shockAge, outs[115].m16.abnormal), (15, False))

    def test_qreg_boundary(self):
        # F-43: Q_reg 1.0 once g has been unchanged for >= ceil(H / 6) = 10 bars (gAge 0 on a change bar), else 0.8.
        n = 800
        t = [self.T0 + h * HOUR for h in range(n)]
        rng = np.random.default_rng(7)
        c = 100 + np.cumsum(rng.normal(0, 0.5, n))
        r = 0.5 + np.abs(rng.normal(0, 0.4, n))
        ctx = ctx_of(frame(t, c + r / 2, c - r / 2, c, 1.0 + (np.arange(n) % 9)), "BTC", "60")
        _, outs = drive(ctx)
        ga = ctx.series["m09_gAge"]
        seen = set()
        for i, o in outs.items():
            g = float(ga[i])
            want = 1.0 if (g == g and g >= 10) else 0.8
            self.assertEqual(o.m16.qReg, want, i)
            if g == g and g in (9.0, 10.0):
                seen.add(g)
        self.assertEqual(seen, {9.0, 10.0})


class TestR72VolDq(unittest.TestCase):
    """ARCH §20.2 R-72 (critic round 2): vol_dq's float operators ("Σ50 = 0" via volume_dq, "wV > 0") read the run's
    "m10_compare" ("tv9" default, "raw" = the PineTS diagnostic)."""

    def test_wv_near_zero(self):
        v = np.ones(200)
        self.assertEqual(V.vol_dq(v, 150, "futures", 1e-12)[0], T.DQ.DEGRADED)          # tv9: wV rounds to 0
        self.assertEqual(V.vol_dq(v, 150, "futures", 1e-12, "raw")[0], T.DQ.OK)
        self.assertEqual(V.vol_dq(v, 150, "futures", 2e-9, "tv9")[0], T.DQ.OK)          # 2e-9 > 0 at nine digits

    def test_sum50_near_zero(self):
        v = np.full(200, 1e-12)
        self.assertEqual(V.vol_dq(v, 150, "crypto", 1.0)[1], T.DQ.DEGRADED)             # tv9: Σ50 = 5e-11 -> 0
        self.assertEqual(V.vol_dq(v, 150, "crypto", 1.0, "raw")[1], T.DQ.OK)
        with self.assertRaises(ValueError):
            V.vol_dq(v, 150, "crypto", 1.0, "tv8")

if __name__ == "__main__":
    unittest.main(verbosity=1)
