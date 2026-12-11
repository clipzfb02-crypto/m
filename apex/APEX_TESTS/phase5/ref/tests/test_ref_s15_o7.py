#!/usr/bin/env python3
"""Tests of ref_s15_o7 (BUILD_PLAN S15, M23 ledgers, placebo, verdict).

Groups:
  1 closed forms against apex_math_reference.py / MATH: the F-65 hash (EX-27 statistics and side list, int vs
    double forms), u(v) (EX-19), Wilson (EX-20, the §12.7 mock-up), the paired-block verdict (EX-28, EX-30, the
    mock-up half-width), the W_blk constants against ref_s12_calib, array.median's even rule;
  2 the O7 engine: hand-built bars for every fill rule (F-63, EX-09 arithmetic, D1/D2 alternatives, SELL mirror,
    PENDING), then cross-checks against the E17 T6 kernel (`e17core.trade`) and the R10 independent engine
    (`r10_resim.engine`, FAST and BALANCED k = 1), both loaded from their source with `ast` (no numba here);
  3 ledgers: mirror construction, placebo slots/geometry/flags, ring order and eviction, invalid fills outside the
    ring, default-geometry exclusion, the verdict-word gate, the surrogate's persistence rules;
  4 transport and acceptance: alert stream round trip, check() on synthetic harness JSON (PASS) and planted faults
    (each must FAIL), startpoint across two start points, scan_text rules.
Groups 2 (cross-checks) and 3-4 skip, with a reason, when a data file is missing.
Run: $SP/apexvenv/bin/python -I -m unittest discover -s apex/APEX_TESTS/phase5/ref/tests -p 'test_ref_s15*'
"""
from __future__ import annotations

import ast
import copy
import math
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
sys.path.insert(0, REF)
REPO = os.path.abspath(os.path.join(REF, "..", "..", "..", ".."))
MATH_OUT = os.path.join(REPO, "apex", "APEX_TESTS", "math", "apex_math_examples.out.txt")
E17CORE = os.path.join(REPO, "apex", "validation", "python", "experiments", "E17_horizons_targets", "e17core.py")
R10RESIM = os.path.join(REPO, "apex", "validation", "python", "experiments", "E16_setups", "r10", "r10_resim.py")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ref_s15_o7 as R  # noqa: E402
import refcommon as rc  # noqa: E402

try:
    import ref_s12_calib as S12  # noqa: E402
except Exception:  # pragma: no cover
    S12 = None


def _have(sym_tf: str) -> bool:
    try:
        return os.path.exists(rc.data_path(sym_tf))
    except Exception:
        return False


def _load_function(path: str, name: str, ns: dict):
    """Extract one top-level function from a source file, drop its decorators (numba @njit), exec it in ns."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    fn.decorator_list = []
    mod = ast.Module(body=[fn], type_ignores=[])
    exec(compile(mod, path, "exec"), ns)
    return ns[name]


def bars(rows):
    """DataFrame of (open, high, low, close) rows with a 1h time axis."""
    a = np.asarray(rows, dtype=np.float64)
    return pd.DataFrame({"time": 1_700_000_000_000 + 3_600_000 * np.arange(len(a)), "open": a[:, 0],
                         "high": a[:, 1], "low": a[:, 2], "close": a[:, 3]})


def one(df, bar, side, T, I, c=0.0, H=5, tick=0.25, C=None, **kw):
    o, h, l, cl = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    C = cl[bar] if C is None else C
    return R.o7_trade(o, h, l, cl, bar, side, T, I, c, abs(C - I), H, tick, **kw)


# =====================================================================================================================
# 1 closed forms
# =====================================================================================================================
class TestClosedForms(unittest.TestCase):
    def test_hash_ex27_statistics(self):
        exp = {20: (0.507, -0.008, 14), 60: (0.503, -0.000, 14), 120: (0.500, 0.012, 13)}
        for H, (share, lag, run_) in exp.items():
            q = R.hash_quality(5_600_000, H, 20_000)
            self.assertEqual(f"{q['share_plus']:.3f}", f"{share:.3f}")
            self.assertEqual(f"{q['lag1']:+.3f}", f"{lag:+.3f}")
            self.assertEqual(q["longest_run"], run_)

    def test_hash_side_list_matches_math_output(self):
        want = [R.placebo_side(5_600_000 + 60 * j) for j in range(12)]
        self.assertEqual(want, [1, -1, -1, 1, -1, 1, 1, 1, 1, 1, -1, 1])
        if os.path.exists(MATH_OUT):
            with open(MATH_OUT, encoding="utf-8") as fh:
                txt = fh.read()
            m = re.search(r"first 12 quadratic sides at .*?: (\[[^\]]*\])", txt)
            self.assertIsNotNone(m)
            self.assertEqual(want, [int(x) for x in m.group(1).strip("[]").split(",")])

    def test_hash_int_double_and_vector_agree(self):
        rng = np.random.default_rng(1)
        taus = np.concatenate([rng.integers(0, 2 ** 40, 20_000), np.arange(R.P_H - 50, R.P_H + 50),
                               np.array([0, 1, R.P_H // 2, 2 * R.P_H, 29_000_000, 470_000_000])])
        vec = R.placebo_side(taus)
        pick = np.r_[0:3000, 20000:len(taus)]                                  # random + the P_h boundaries
        for t_, v in zip(taus[pick], vec[pick]):
            self.assertEqual(R.placebo_side(int(t_)), v)
            self.assertEqual(R.placebo_side_float(float(t_)), v)
        # every intermediate < 2^53
        self.assertLess((R.P_H - 1) ** 2 + R.HASH_C2, 2 ** 53)

    def test_hash_bad_linear_alternative_fails(self):
        s = [1 if (t * 48271) % 2147483647 > 1073741823 else -1 for t in 5_600_000 + 60 * np.arange(20000)]
        ac = np.mean(np.array(s[:-1]) * np.array(s[1:]))
        self.assertGreater(ac, 0.99)   # MATH AI-9: why the quadratic hash

    def test_u_cs_ex19(self):
        for v, u in ((10, 11.56), (100, 30.38), (1000, 103.50), (10000, 359.35)):
            self.assertAlmostEqual(R.u_cs(v), u, places=2)
        self.assertTrue(math.isnan(R.u_cs(float("nan"))))
        self.assertEqual(R.u_cs(-5.0), R.u_cs(0.0))
        if S12 is not None:
            for v in (0, 1.5, 33.0, 1e4):
                self.assertEqual(R.u_cs(v), S12.u_cs(v))

    def test_wilson(self):
        lo, hi = R.wilson(412, 950)
        self.assertEqual((round(lo, 3), round(hi, 3)), (0.402, 0.465))           # EX-20 iid
        lo, hi = R.wilson(412 / 2.82, 950 / 2.82)
        self.assertEqual((round(lo, 3), round(hi, 3)), (0.382, 0.487))           # EX-20 deff 2.82
        self.assertEqual(tuple(round(x, 3) for x in R.wilson(11, 26)), (0.255, 0.611))   # ARCH §12.7 mock-up
        self.assertEqual(tuple(round(x, 3) for x in R.wilson(12, 31)), (0.237, 0.562))

    def _ex28_records(self):
        mk = [(-0.9, 2), (0.6, 1), (-1.1, 2), (1.5, 2), (-0.4, 1), (0.2, 2), (-1.0, 1), (0.8, 1), (-0.3, 2),
              (0.1, 1), (-1.2, 2), (0.7, 1), (-0.2, 1), (1.0, 2), (-0.8, 1), (0.3, 1), (-0.6, 2), (0.9, 1),
              (-0.5, 1), (0.4, 2), (-1.0, 2)]
        pl = [(-0.7, 2), (0.5, 2), (-1.0, 1), (0.9, 2), (-0.6, 2), (0.1, 1), (-0.9, 2), (0.6, 1), (-0.4, 2),
              (0.2, 1), (-1.1, 2), (0.8, 2), (-0.3, 1), (0.7, 2), (-0.9, 2), (0.2, 1), (-0.5, 2), (0.8, 1),
              (-0.6, 1), (0.3, 2), (-0.4, 1)]

        def expand(bl):
            r, b = [], []
            for g, (s, c) in enumerate(bl):
                r += [s / c] * c
                b += [g] * c
            return np.array(r), np.array(b)
        return expand(mk) + expand(pl)

    def test_verdict_ex28(self):
        rM, bM, rP, bP = self._ex28_records()
        v = R.verdict_stats(rM, bM, rP, bP)
        self.assertEqual((v["nM"], v["nP"], v["G"]), (31, 33, 21))
        self.assertAlmostEqual(v["dHat"], 0.0213, places=4)
        self.assertAlmostEqual(v["VD"], 0.00131, places=5)
        self.assertEqual((round(v["lo"], 3), round(v["hi"], 3)), (-0.246, 0.289))
        self.assertAlmostEqual(v["mde"], 0.318, places=3)                       # R2-4: margin included
        self.assertAlmostEqual(v["mde"] - R.DELTA, 0.298, places=3)             # EX-28 printed without it
        # n_eff,M = 31/deff < 30 here unless deff = 1: the words gate decides; with the gate off it is INCONCLUSIVE
        v0 = R.verdict_stats(rM, bM, rP, bP, min_neff=0, min_blocks=0)
        self.assertEqual(v0["code"], R.V_INCONC)

    def test_verdict_codes_and_gates(self):
        rng = np.random.default_rng(7)
        n = 4000
        b = np.arange(n) // 50
        base = rng.normal(0, 0.2, n)
        for shift, code in ((0.3, R.V_BEATS), (-0.3, R.V_WORSE), (0.0, R.V_NOMAT)):
            v = R.verdict_stats(base[:n // 2] * (0.01 if code == R.V_NOMAT else 1) + shift, b[:n // 2],
                                base[n // 2:] * (0.01 if code == R.V_NOMAT else 1), b[n // 2:] - b[n // 2] + 0)
            self.assertEqual(v["code"], code, (shift, v))
        # fewer than 30 effective markers or 20 blocks: no words
        v = R.verdict_stats(np.full(29, 1.0) + rng.normal(0, .01, 29), np.arange(29), rng.normal(0, .01, 40),
                            np.arange(40))
        self.assertEqual(v["code"], R.V_NONE)
        v = R.verdict_stats(rng.normal(1, .01, 100), np.arange(100) % 19, rng.normal(0, .01, 100),
                            np.arange(100) % 19)
        self.assertEqual((v["G"], v["code"]), (19, R.V_NONE))
        # numbers need n >= 2 per ledger and G >= 2
        self.assertTrue(math.isnan(R.verdict_stats([1.0], [0], [0.5, 0.2], [0, 1])["dHat"]))

    def test_verdict_ex30_and_mockup(self):
        # independent equal ledgers, unit variance: V_D = 2/n -> h = u(2n)/n (EX-30 paired-block)
        for n, hw in ((30, None), (300, 0.262)):
            h = R.u_cs(n * n * (2.0 / n)) / n
            if hw:
                self.assertAlmostEqual(h, hw, places=3)
        self.assertAlmostEqual(R.u_cs(26 * 0.81) / 26, 0.57, places=2)        # §12.7 "Here" half-width (M-8)

    def test_verdict_constants_match_s12(self):
        if S12 is None:
            self.skipTest("ref_s12_calib not importable")
        for H in (5, 10, 20, 40, 60, 80, 100, 120):
            for tf in ("1", "5", "15", "60", "240", "D"):
                for tpl in ("CME", "CRYPTO", "FX"):
                    a = R.verdict_constants(H, R.tf_ms_of(tf), tpl)
                    b = S12.horizon_constants(H, R.tf_ms_of(tf) // 1000, tpl)
                    self.assertEqual((a["W_blk"], a["W_blk_tau"], a["W_cal"]), (b["W_blk"], b["W_blk_tau"], b["W_cal"]),
                                     (H, tf, tpl))
        c = R.verdict_constants(60, 3_600_000, "CME")
        self.assertEqual((c["W_blk"], c["W_blk_tau"]), (240.0, 353))           # MATH EX-21: 240 bars on 1h

    def test_median_even_rule(self):
        self.assertEqual(R.median_pine([3, 1, 2, 4]), 2.5)                      # PineTS Rh
        self.assertEqual(R.median_pine([3, 1, 2, 4], "lower"), 2.0)
        self.assertEqual(R.median_pine([5, 1, 3]), 3)
        self.assertTrue(math.isnan(R.median_pine([])))


# =====================================================================================================================
# 2 the O7 engine
# =====================================================================================================================
class TestO7Engine(unittest.TestCase):
    # BUY at bar 0, C = 100, T = 104, I = 98 (S = 2), tick 0.25, H = 5
    def test_target_needs_one_tick_through(self):
        df = bars([[100, 101, 99.5, 100], [100, 104.0, 99.5, 103], [103, 104.24, 102, 104], [103.5, 104.25, 103, 104]])
        r = one(df, 0, 1, 104.0, 98.0)
        self.assertEqual((r["status"], r["exitBar"], r["exit"], r["gap"]), (R.TARGET, 3, 104.0, 0))
        self.assertEqual((r["entryBar"], r["fill"]), (1, 100.0))
        self.assertAlmostEqual(r["grossR"], 2.0)

    def test_stop_by_touch_and_tie(self):
        df = bars([[100, 101, 99.5, 100], [100, 101, 98.0, 99], [99, 100, 99, 99.5]])
        r = one(df, 0, 1, 104.0, 98.0)
        self.assertEqual((r["status"], r["exitBar"], r["exit"], r["tie"]), (R.STOP, 1, 98.0, 0))
        df = bars([[100, 101, 99.5, 100], [100, 104.25, 98.0, 99]])
        r = one(df, 0, 1, 104.0, 98.0)
        self.assertEqual((r["status"], r["exit"], r["tie"]), (R.STOP, 98.0, 1))    # stop first

    def test_gaps_at_the_open(self):
        df = bars([[100, 101, 99.5, 100], [100, 101, 99, 99.5], [97.0, 97.5, 96, 97]])
        r = one(df, 0, 1, 104.0, 98.0)
        self.assertEqual((r["status"], r["exitBar"], r["exit"], r["gap"]), (R.STOP, 2, 97.0, 1))
        df = bars([[100, 101, 99.5, 100], [100, 101, 99, 100.5], [104.0, 104.1, 103.5, 104]] +
                  [[103.5, 104.0, 103, 103.5]] * 4)
        r = one(df, 0, 1, 104.0, 98.0)                                           # D2: open == T exits at the open
        self.assertEqual((r["status"], r["exit"], r["gap"]), (R.TARGET, 104.0, 1))
        r = one(df, 0, 1, 104.0, 98.0, target_gap="trade_through")
        self.assertEqual((r["status"], r["exitBar"]), (R.TIME, 5))               # alternative: no exit at 104 / 104.1
        df = bars([[100, 101, 99.5, 100], [100, 101, 99, 100.5], [105.5, 106, 105, 105.2]])
        r = one(df, 0, 1, 104.0, 98.0)
        self.assertEqual((r["status"], r["exit"], r["gap"]), (R.TARGET, 105.5, 1))
        self.assertAlmostEqual(r["netR"], (5.5 - 0.0) / 2.0)

    def test_invalid_fill_rules(self):
        for op, st in ((98.0, R.INVALID), (97.5, R.INVALID), (104.0, R.INVALID), (104.5, R.INVALID),
                       (98.25, R.TIME)):
            df = bars([[100, 101, 99.5, 100]] + [[op, op + 0.1, op - 0.1, op]] * 6)
            df.loc[1:, "low"] = np.maximum(df.loc[1:, "low"], 98.01) if st == R.TIME else df.loc[1:, "low"]
            r = one(df, 0, 1, 104.0, 98.0)
            self.assertEqual(r["status"], st, op)
            if st == R.INVALID:
                self.assertEqual((r["exitBar"], r["entryBar"], r["fill"]), (1, 1, op))
                self.assertTrue(math.isnan(r["netR"]))
        df = bars([[100, 101, 99.5, 100], [98.0, 98.2, 98.0, 98.1], [98.1, 98.2, 97.9, 98]])
        self.assertEqual(one(df, 0, 1, 104.0, 98.0, invalid_rule="strict")["status"], R.STOP)   # open == I fills

    def test_time_exit_fast_and_balanced(self):
        rows = [[100, 100.5, 99.5, 100]] + [[100 + .1 * i, 100.6 + .1 * i, 99.6, 100.1 + .1 * i] for i in range(1, 12)]
        df = bars(rows)
        r = one(df, 0, 1, 104.0, 98.0, H=5)                                      # FAST: emission 0
        self.assertEqual((r["status"], r["entryBar"], r["exitBar"], r["exit"]), (R.TIME, 1, 5, df.close[5]))
        r = one(df, 1, 1, 104.0, 98.0, H=5, C=df.close[0])                        # BALANCED: emission t+1 = 1
        self.assertEqual((r["entryBar"], r["exitBar"]), (2, 6))
        self.assertAlmostEqual(r["netR"], (df.close[6] - df.open[2]) / 2.0)

    def test_sell_mirror_rules(self):
        # SELL: C = 100, T = 96, I = 102; target needs low <= 95.75; stop by high >= 102
        df = bars([[100, 100.5, 99.5, 100], [100, 100.5, 96.0, 97], [97, 97.5, 95.75, 96]])
        r = one(df, 0, -1, 96.0, 102.0)
        self.assertEqual((r["status"], r["exitBar"], r["exit"]), (R.TARGET, 2, 96.0))
        self.assertAlmostEqual(r["grossR"], (100 - 96) / 2.0)
        df = bars([[100, 100.5, 99.5, 100], [100, 101, 99, 100.5], [102.5, 103, 102, 102.5]])
        r = one(df, 0, -1, 96.0, 102.0)
        self.assertEqual((r["status"], r["exit"], r["gap"]), (R.STOP, 102.5, 1))

    def test_pending_at_data_end(self):
        df = bars([[100, 100.5, 99.5, 100], [100, 100.6, 99.6, 100.1]])
        r = one(df, 0, 1, 104.0, 98.0, H=5)
        self.assertEqual((r["status"], r["entryBar"]), (R.PENDING, 1))
        r = one(df, 1, 1, 104.0, 98.0, H=5)
        self.assertEqual((r["status"], r["entryBar"]), (R.PENDING, -1))

    def test_ex09_arithmetic(self):
        # ARCH §12.7 / MATH EX-09: C 21,402.25, T 21,450.25, I 21,346.25 (S 56), MNQ c = 6.14 ticks = 1.535,
        # entry 21,403.00 -> target +0.816 R, stop -1.041 R
        c = 6.14 * 0.25
        T, I = 21450.25, 21346.25
        df = bars([[21400, 21403, 21399, 21402.25], [21403.0, 21404, 21400, 21401], [21401, 21450.5, 21400, 21450]])
        r = one(df, 0, 1, T, I, c=c)
        self.assertEqual(r["status"], R.TARGET)
        self.assertEqual(round(r["netR"], 3), 0.816)
        df = bars([[21400, 21403, 21399, 21402.25], [21403.0, 21404, 21400, 21401], [21401, 21402, 21346.25, 21350]])
        r = one(df, 0, 1, T, I, c=c)
        self.assertEqual((r["status"], round(r["netR"], 3)), (R.STOP, -1.041))
        self.assertAlmostEqual(r["netR"] + c / 56.0, r["grossR"])                  # gross = net + CRR


@unittest.skipUnless(_have("NQ_1h"), "NQ_1h data file missing")
class TestCrossEngines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = rc.load("NQ_1h")
        cls.o, cls.h, cls.l, cls.c = (cls.df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
        cls.A = rc.atr(cls.h, cls.l, cls.c, 14)
        rng = np.random.default_rng(20261206)
        n = len(cls.df)
        cls.H = 20
        cls.t = rng.integers(100, n - 2 * cls.H - 3, 3000)
        cls.s = rng.choice([-1, 1], len(cls.t))
        a = rng.uniform(0.25, 6, len(cls.t))
        b = rng.uniform(0.5, 8, len(cls.t))
        C = cls.c[cls.t]
        cls.T = C + cls.s * a * cls.A[cls.t]
        cls.I = C - cls.s * b * cls.A[cls.t]
        half = np.arange(len(cls.t)) % 2 == 0                                    # tick-aligned levels: exact touches
        cls.T[half] = np.round(cls.T[half] / 0.25) * 0.25
        cls.I[half] = np.round(cls.I[half] / 0.25) * 0.25

    def test_against_e17_trade_kernel(self):
        if not os.path.exists(E17CORE):
            self.skipTest("e17core.py missing")
        trade = _load_function(E17CORE, "trade", {"np": np})
        H = self.H
        validk = np.full(len(self.t), H, np.int64)
        st, ent, kev, pev, tie = trade(self.o, self.h, self.l, self.c, self.t.astype(np.int64),
                                       self.s.astype(np.int64), self.T, self.I, 0.25, validk)
        kinds = {"invalid": 0, "event": 0, "time": 0, "tie": 0}
        for i in range(len(self.t)):
            t = int(self.t[i])
            S = abs(self.c[t] - self.I[i])
            r = R.o7_trade(self.o, self.h, self.l, self.c, t, int(self.s[i]), self.T[i], self.I[i], 0.0, S, H, 0.25)
            if st[i] == 2:
                self.assertEqual(r["status"], R.INVALID, i)
                kinds["invalid"] += 1
                continue
            self.assertEqual(r["fill"], ent[i])
            if kev[i] <= H:
                stop = self.s[i] * (pev[i] - self.I[i]) <= 0
                self.assertEqual((r["exitBar"], r["exit"]), (t + int(kev[i]), pev[i]), i)
                self.assertEqual(r["status"], R.STOP if stop else R.TARGET, i)
                self.assertEqual(r["tie"], int(tie[i]))
                kinds["event"] += 1
                kinds["tie"] += int(tie[i])
            else:
                self.assertEqual((r["status"], r["exitBar"], r["exit"]), (R.TIME, t + H, self.c[t + H]), i)
                kinds["time"] += 1
        self.assertGreater(min(kinds["event"], kinds["time"]), 100, kinds)
        self.assertGreater(min(kinds["invalid"], kinds["tie"]), 0, kinds)

    def test_against_r10_resim_engine(self):
        if not os.path.exists(R10RESIM):
            self.skipTest("r10_resim.py missing")
        ns = {"np": np, "OKS": 0, "UNCONF": 1, "INVALID": 2, "FLAT": 3, "NODATA": 4}
        engine = _load_function(R10RESIM, "engine", ns)
        n = len(self.c)
        flat = np.zeros(n, bool)
        H = self.H
        seen = {0: 0, 1: 0, "unconf": 0}
        for k in (0, 1):
            for i in range(0, len(self.t), 3):
                t, d = int(self.t[i]), int(self.s[i])
                st, res = engine(self.o, self.h, self.l, self.c, flat, flat, False, t, d, self.I[i], self.T[i], k, H,
                                 0.25)
                if st == 1:
                    seen["unconf"] += 1
                    continue
                S = abs(self.c[t] - self.I[i])
                r = R.o7_trade(self.o, self.h, self.l, self.c, t + k, d, self.T[i], self.I[i], 0.0, S, H, 0.25)
                if st == 2:
                    self.assertEqual(r["status"], R.INVALID, (k, i))
                    continue
                self.assertEqual(st, 0)
                xb, ent, px = res
                self.assertEqual((r["exitBar"], r["fill"], r["exit"]), (xb, ent, px), (k, i))
                seen[k] += 1
        self.assertGreater(min(seen[0], seen[1], seen["unconf"]), 50, seen)


# =====================================================================================================================
# 3 ledgers
# =====================================================================================================================
class TestLedgers(unittest.TestCase):
    def test_mirror(self):
        mk = pd.DataFrame({"role": "M", "bar": [10], "side": [1], "C": [100.0], "T": [104.0], "I": [98.0],
                           "mode": [1], "c": [0.5], "A": [2.0]})
        mi = R.mirror_opens(mk)
        self.assertEqual((mi.role[0], mi.side[0], mi["T"][0], mi["I"][0], mi["C"][0], mi.c[0], mi.bar[0]),
                         ("R", -1, 98.0, 104.0, 100.0, 0.5, 10))

    def _flat_df(self, n=2000, tf_ms=3_600_000):
        t = 1_700_000_000_000 - (1_700_000_000_000 % tf_ms) + tf_ms * np.arange(n)
        px = 100 + np.sin(np.arange(n) / 7.0)
        return pd.DataFrame({"time": t, "open": px, "high": px + 0.6, "low": px - 0.6, "close": px + 0.1})

    def test_placebo_slots_geometry_and_flags(self):
        df = self._flat_df()
        A = rc.atr(df.high.to_numpy(), df.low.to_numpy(), df.close.to_numpy(), 14)
        H = 20
        tau = R.tau_of(df.time, 3_600_000)
        slots = R.placebo_slots(df.time.to_numpy(), 3_600_000, H)
        self.assertTrue(np.all(tau[slots] % H == 0) and slots.min() >= R.WARM_BAR)
        self.assertEqual(len(slots), int(np.sum((tau % H == 0) & (np.arange(len(df)) >= R.WARM_BAR))))
        # 35 markers before slot j: geometry from the last 30, slots before the 30th marker default
        j = int(np.searchsorted(slots, 900))
        mb = np.linspace(600, slots[j] - 1, 35).astype(int)
        mk = pd.DataFrame({"role": "M", "bar": mb, "side": 1, "C": 100.0, "T": 100.0 + np.arange(35) * 0.1 + 1,
                           "I": 100.0 - np.arange(35) * 0.05 - 2, "mode": 0, "c": 0.0, "A": 1.0})
        pl, sl = R.placebo_opens(df, A, mk, H, 3_600_000, "NQ", perm_mode="all")
        self.assertEqual(len(pl), len(slots))
        pre = pl[pl.bar < mb[29]]
        self.assertTrue((pre.geo == 0).all() and np.allclose(pre.a, 2.0) and np.allclose(pre.b, 1.9))
        last = pl[pl.bar == slots[j]].iloc[0]
        self.assertEqual(last.geo, 1)
        self.assertAlmostEqual(last.a, np.median(1 + np.arange(5, 35) * 0.1))
        self.assertAlmostEqual(last.b, np.median(2 + np.arange(5, 35) * 0.05))
        for r in pl.itertuples():
            self.assertEqual(r.side, R.placebo_side(int(tau[r.bar])))
            self.assertAlmostEqual(r.T, r.C + r.side * r.a * A[r.bar])
            self.assertAlmostEqual(r.I, r.C - r.side * r.b * A[r.bar])
        # export permission: only listed slots open, the rest are skipped and counted
        perm = {int(slots[0]): R.SLOT_OPENED, int(slots[1]): (R.SLOT_SKIPPED, 2)}
        pl2, sl2 = R.placebo_opens(df, A, mk, H, 3_600_000, "NQ", perm_mode="export", perm=perm)
        self.assertEqual(list(pl2.bar), [slots[0]])
        self.assertEqual(int(sl2.loc[sl2.bar == slots[1], "code"].iloc[0]), 2)
        self.assertEqual(int((sl2.status == R.SLOT_SKIPPED).sum()), len(slots) - 1)

    def test_ring_order_eviction_and_gates(self):
        n_bars = 2000
        rows = []
        rng = np.random.default_rng(3)
        # 310 marker closes (+3 invalid) and 60 placebo closes, 20 of them default geometry
        for j in range(310):
            rows.append({"role": "M", "bar": j * 5, "tau": j * 40, "geo": np.nan, "status": R.TARGET if j % 3 else R.STOP,
                         "entryBar": j * 5 + 1, "exitBar": j * 5 + 3, "grossR": float(j), "netR": float(j) - 0.1})
        for j in range(3):
            rows.append({"role": "M", "bar": 1600 + j, "tau": 99_000, "geo": np.nan, "status": R.INVALID,
                         "entryBar": 1601 + j, "exitBar": 1601 + j, "grossR": np.nan, "netR": np.nan})
        for j in range(60):
            rows.append({"role": "P", "bar": j * 20 + 2, "tau": j * 160, "geo": 0 if j < 20 else 1, "status": R.TIME,
                         "entryBar": j * 20 + 3, "exitBar": j * 20 + 9, "grossR": rng.normal(), "netR": 0.0})
        rec = pd.DataFrame(rows).sort_values("bar", kind="mergesort").reset_index(drop=True)
        consts = {"W_blk_tau": 400}
        tl = R.ledger_timeline(n_bars, rec, consts)
        last = tl.iloc[-1]
        self.assertEqual((last.nM, last.nPall, last.nP, last.invM, last.inv), (300, 60, 40, 3, 3))
        self.assertEqual(last.hereN, 300)
        self.assertAlmostEqual(last.hereMean, np.mean(np.arange(10, 310)) - 0.1)   # oldest 10 evicted
        # verdict words only from n_eff >= 30 and G >= 20
        bad = tl[(tl.verdict != R.V_NONE) & ((tl.neffM < 30) | (tl.G < 20))]
        self.assertEqual(len(bad), 0)
        # open count: opened minus closed (incl. invalid at the entry bar)
        self.assertEqual(tl.open.iloc[-1], 0)
        self.assertEqual(tl.open.iloc[1], 1)                                     # marker 0 open on bars 0..2
        self.assertEqual(tl.open.iloc[2], 2)                                     # + placebo 0 opened at bar 2

    @unittest.skipUnless(_have("NQ_1h"), "NQ_1h data file missing")
    def test_surrogate_persistence_rules(self):
        df = rc.load("NQ_1h")
        A = rc.atr(df.high.to_numpy(), df.low.to_numpy(), df.close.to_numpy(), 14)
        for mode in (R.MODE_FAST, R.MODE_BAL):
            mk = R.surrogate_markers(df, A, 60, "NQ", mode=mode)
            self.assertGreater(len(mk), 20)
            self.assertTrue((mk.bar >= R.WARM_BAR).all())
            self.assertEqual(int(mk.bar.duplicated().sum()), 0)                  # one marker per bar
            for s in (1, -1):
                b = mk[mk.side == s].bar.to_numpy()
                self.assertTrue(np.all(np.diff(b) >= R.COOLDOWN))
            self.assertEqual(int(mk.duplicated(["side", "key"]).sum()), 0)      # 200-key FIFO never wraps here
            self.assertTrue((mk.bar - mk.dbar == (1 if mode == R.MODE_BAL else 0)).all())
            cl, hi, lo = df.close.to_numpy(), df.high.to_numpy(), df.low.to_numpy()
            self.assertTrue(np.all(mk.C.to_numpy() == cl[mk.dbar.to_numpy()]))
            if mode == R.MODE_BAL:                                               # E16 A.6 as ARCH words it
                e = mk.bar.to_numpy()
                s = mk.side.to_numpy()
                self.assertTrue(np.all(s * (cl[e] - mk.C.to_numpy()) > 0))
                up = s == 1
                T_, I_ = mk["T"].to_numpy(), mk["I"].to_numpy()
                self.assertTrue(np.all(hi[e][up] < T_[up]) and np.all(lo[e][up] > I_[up]))
                self.assertTrue(np.all(lo[e][~up] > T_[~up]) and np.all(hi[e][~up] < I_[~up]))
            a, b = R.marker_geometry(mk)
            self.assertTrue(np.all((a >= 0.25) & (a <= 0.42156 * math.sqrt(60) + 1e-12)))
            self.assertTrue(np.all((b >= 0.5) & (b <= 8)))
            self.assertTrue(np.all(mk["c"] / (mk["C"] - mk["I"]).abs() < 0.05))


# =====================================================================================================================
# 4 transport and acceptance
# =====================================================================================================================
def synthetic_run(df, res, tf="60", plots=True):
    run = {"meta": {"data": df.attrs["input"]["path"], "data_sha256": df.attrs["input"]["sha256"],
                    "skip": df.attrs["input"]["skip"] or 0, "bars": len(df), "chart_tf": tf,
                    "symbol": "CME_MINI:NQ1!"},
           "times": df.time.astype(int).tolist(), "plots": {}, "alerts": R.format_alert_stream(res["records"],
                                                                                              res["slots"])}
    if plots:
        tl = res["timeline"]
        for col, titles, _ in R.PLOT_MAP:
            run["plots"][titles[0]] = [None if v != v else float(v) for v in tl[col]]
    return run


@unittest.skipUnless(_have("NQ_1h"), "NQ_1h data file missing")
class TestTransportAndCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = rc.load("NQ_1h", bars=4000)
        A = rc.atr(cls.df.high.to_numpy(), cls.df.low.to_numpy(), cls.df.close.to_numpy(), 14)
        cls.H = 20
        q = dict(R.PARAMS, H=cls.H, sur_pivot_lens=[8])
        mk = R.surrogate_markers(cls.df, A, cls.H, "NQ", mode=R.MODE_BAL, p=q)
        cls.res = R.run_ledgers(cls.df, mk, H=cls.H, tf_ms=3_600_000, symbol="NQ", p=q, A=A)
        cls.hrun = synthetic_run(cls.df, cls.res)
        cls.p = {"H": cls.H}

    def _check(self, run):
        return R.check(run, self.df, H=self.H, tf_ms=3_600_000, symbol="NQ", p=self.p)

    def test_round_trip(self):
        op, sl, info = R.parse_alert_stream(self.hrun["alerts"], self.hrun["times"], 3_600_000)
        self.assertEqual(info["errors"], [])
        rec = self.res["records"]
        self.assertEqual(len(op), len(rec))
        m = op.merge(rec, on=["role", "bar"], suffixes=("_p", ""))
        self.assertEqual(len(m), len(rec))
        for c_ in ("side", "C", "T", "I", "c"):
            self.assertTrue(np.allclose(m[c_ + "_p"], m[c_], rtol=0, atol=1e-12, equal_nan=True), c_)
        self.assertTrue((m.pStatus == m.status).all())
        done = m.status != R.PENDING
        self.assertTrue((m.pExitBar[done] == m.exitBar[done]).all())

    def test_check_passes_on_own_stream(self):
        rep = self._check(self.hrun)
        self.assertEqual(rep["exit"], 0, {k: v for k, v in rep.items() if k not in ("sim", "timeline")})
        o7 = rep["sections"]["o7"]
        self.assertGreater(o7["M"]["records"], 30)
        self.assertGreater(o7["P"]["records"], 30)
        self.assertLess(o7["max_abs_netR_diff"], 1e-12)                       # 16-decimal print round trip
        self.assertEqual(len(rep["sections"]["plots"]), len(R.PLOT_MAP))

    def _mutate(self, fn):
        run = copy.deepcopy(self.hrun)
        for e in run["alerts"]:
            head, body = e["message"].rsplit("|", 1)
            recs = [r for r in body.split(";") if r]
            new = fn(e["bar_index"], recs)
            if new is not None:
                e["message"] = head + "|" + ";".join(new) + ";"
                return run
        raise AssertionError("mutation found no target")

    def test_planted_faults_fail(self):
        def flip_placebo_side(bar, recs):
            for i, r in enumerate(recs):
                if r.startswith("P,"):
                    f = r.split(",")
                    f[1] = str(-int(f[1]))
                    recs[i] = ",".join(f)
                    return recs

        def shift_exit_bar(bar, recs):        # move a marker close one bar later: re-home the whole Z record
            return None

        def perturb_netR(bar, recs):
            for i, r in enumerate(recs):
                if r.startswith("Z,M,") and not r.endswith("NaN"):
                    f = r.split(",")
                    f[6] = repr(float(f[6]) + 1e-6)
                    recs[i] = ",".join(f)
                    return recs

        def wrong_status(bar, recs):
            for i, r in enumerate(recs):
                if r.startswith("Z,P,") and r.split(",")[3] in ("1", "2"):
                    f = r.split(",")
                    f[3] = "3" if f[3] == "1" else "1"
                    recs[i] = ",".join(f)
                    return recs

        def marker_C(bar, recs):
            for i, r in enumerate(recs):
                if r.startswith("M,"):
                    f = r.split(",")
                    f[2] = repr(float(f[2]) + 0.25)
                    recs[i] = ",".join(f)
                    return recs

        def drop_slot(bar, recs):
            for i, r in enumerate(recs):
                if r.startswith("P,"):
                    return recs[:i] + recs[i + 1:] + []

        def mirror_swap(bar, recs):
            for i, r in enumerate(recs):
                if r.startswith("R,"):
                    f = r.split(",")
                    f[3], f[4] = f[4], f[3]
                    recs[i] = ",".join(f)
                    return recs

        for name, fn, key in (("placebo side", flip_placebo_side, "placebo side != F-65 hash"),
                              ("net R 1e-6", perturb_netR, "M net R"),
                              ("status", wrong_status, "P status"),
                              ("marker C", marker_C, "marker C != close[decision bar]"),
                              ("dropped slot", drop_slot, "slot bar without P or K record"),
                              ("mirror", mirror_swap, "mirror != (−s, T = I, I = T, same C, c)")):
            rep = self._check(self._mutate(fn))
            self.assertEqual(rep["exit"], 1, name)
            self.assertIn(key, rep["mismatches"], (name, list(rep["mismatches"])))

    def test_exit_bar_fault_and_plot_fault(self):
        run = copy.deepcopy(self.hrun)
        # move the first marker close record to the next bar's message (exit bar + 1)
        for k, e in enumerate(run["alerts"]):
            head, body = e["message"].rsplit("|", 1)
            recs = [r for r in body.split(";") if r]
            z = [r for r in recs if r.startswith("Z,M,") and r.split(",")[3] in ("1", "2")]
            if z:
                recs.remove(z[0])
                e["message"] = head + "|" + ";".join(recs) + ";"
                b = e["bar_index"] + 1
                run["alerts"].insert(k + 1, {"type": "alert", "message": f"{R.ALERT_TAG}|v1|{b}|{z[0]};",
                                             "bar_index": b})
                break
        rep = self._check(run)
        self.assertEqual(rep["exit"], 1)
        self.assertIn("M exit bar", rep["mismatches"])
        run = copy.deepcopy(self.hrun)
        v = run["plots"]["PARITY S15 nM"]
        j = next(i for i, x in enumerate(v) if x and x > 3)
        v[j] = v[j] + 1
        rep = self._check(run)
        self.assertIn("plot PARITY S15 nM", rep["mismatches"])

    def test_cli_check_extract_records_and_scan(self):
        import contextlib
        import io
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            js = os.path.join(td, "run.json")
            with open(js, "w", encoding="utf-8") as fh:
                json.dump(self.hrun, fh)
            prm = json.dumps({"H": self.H, "sur_pivot_lens": [8]})
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(R.main(["check", "--pinets", js, "--params", prm, "--symbol", "NQ"]), 0)
                rec = os.path.join(td, "run.records.csv.gz")
                self.assertEqual(R.main(["extract", "--pinets", js, "--out", rec]), 0)
                self.assertTrue(os.path.exists(os.path.join(td, "run.records.slots.csv.gz")))
                self.assertEqual(R.main(["check", "--pinets", js, "--records", rec, "--params", prm,
                                         "--symbol", "NQ"]), 0)
                # a marker-only CSV cannot carry the O7 parity: refused, not passed
                mo = os.path.join(td, "markers.csv")
                pd.read_csv(rec).query("role == 'M'")[["bar", "side", "C", "T", "I", "mode"]].to_csv(mo, index=False)
                self.assertEqual(R.main(["check", "--pinets", js, "--records", mo, "--params", prm]), 2)
                # ... it goes to compute --markers instead, and reproduces the marker ledger
                out = os.path.join(td, "cmp.csv.gz")
                self.assertEqual(R.main(["compute", "--data", "NQ_1h", "--bars", "4000", "--markers", mo,
                                         "--params", prm, "--out", out, "--quiet"]), 0)
                got = pd.read_csv(os.path.join(td, "cmp.records.csv.gz"))
                ref = self.res["records"]
                for role in ("M", "R"):
                    g, r_ = got[got.role == role], ref[ref.role == role]
                    self.assertEqual(list(g.status), list(r_.status), role)
                    self.assertTrue(np.allclose(g.netR, r_.netR, equal_nan=True), role)
                # scan-text needs --drawings
                self.assertEqual(R.main(["scan-text", "--pinets", js, "--params", prm]), 2)

    def test_stream_errors_reported(self):
        run = copy.deepcopy(self.hrun)
        run["alerts"].append(copy.deepcopy(run["alerts"][-1]))                    # a duplicated message
        op, sl, info = R.parse_alert_stream(run["alerts"], run["times"], 3_600_000)
        self.assertTrue(any("duplicate" in e or "close records" in e or "two placebo" in e for e in info["errors"]))

    def test_startpoint_sides_identical(self):
        df_b = rc.load("NQ_1h", bars=4000, skip=700)
        A = rc.atr(df_b.high.to_numpy(), df_b.low.to_numpy(), df_b.close.to_numpy(), 14)
        q = dict(R.PARAMS, H=self.H, sur_pivot_lens=[8])
        mk = R.surrogate_markers(df_b, A, self.H, "NQ", mode=R.MODE_BAL, p=q)
        res_b = R.run_ledgers(df_b, mk, H=self.H, tf_ms=3_600_000, symbol="NQ", p=q, A=A)
        run_b = synthetic_run(df_b, res_b, plots=False)
        rep = R.startpoint([self.hrun, run_b], 3_600_000)
        self.assertEqual(rep["exit"], 0, rep)
        self.assertGreater(rep["pairs"][0]["common"], 20)
        # a planted side flip in one run is caught
        bad = copy.deepcopy(run_b)
        for e in bad["alerts"]:
            if ";P," in ";" + e["message"].split("|", 3)[3]:
                body = e["message"].split("|", 3)
                recs = [r for r in body[3].split(";") if r]
                for i, r in enumerate(recs):
                    if r.startswith("P,"):
                        f = r.split(",")
                        f[1] = str(-int(f[1]))
                        recs[i] = ",".join(f)
                e["message"] = "|".join(body[:3]) + "|" + ";".join(recs) + ";"
                break
        self.assertEqual(R.startpoint([self.hrun, bad], 3_600_000)["exit"], 1)


MOCKUP = """QUALIFIED BUY STATE · not a trade signal · not an edge            [L4 · K2 state]
Target   PDH 21,450.25   +1.8 ATR (+48.00 pts) · DS 74 (rank)     [K2·L4]
Stop     21,346.25   −2.1 ATR (structural: nearest sell-side pool ≥ 0.5 ATR)   [L3]
Costs    CRR′ 0.03 OK · MNQ preset ESTIMATED 6.14 ticks RT · breaks in horizon +0.004 · zero-edge drag −0.03 R   [L2]
Geometry R:R gross 0.86 · net 0.81 · break-even hit rate 0.55       [L2 arithmetic]
Range    80% of closes in 60 bars: 21,180 – 21,620 (provisional, n_eff 14)   [L2]
Tested   Rules of this kind showed no edge after costs:            [R, offline]
         • the same target/stop geometry: no positive net R in any of 32 horizon × timeframe cells; below 0 with a CI
           excluding 0 in 22 (the other 10 indistinguishable from 0); on 1h worse than matched random entries
           (CI below 0 at H = 5, 20, 40, 120) [E17 T6]
         • toward the nearer liquidity: −0.086 R per trade [−0.146, −0.029] (trade-level CI), H = 12 bars, n 9,932
           over 8 datasets (53% NQ 5m, 20% BTC 1h) [E2 C3, provisional]
         • 0 of 59 setup variants qualified after costs [E16]
Here     last 300 markers: 11/26 target before stop [26–61%] · mean net −0.07 R [−0.64, +0.50] · n 26   [R]
Placebo  same geometry, deterministic random side: 12/31 · −0.05 R · n 31   [R] · verdict: none before 30 markers
Context  BALANCED · Day Trading · H 60 · events: unknown (no list) · confirmed at the 14:35 ET bar close"""


class TestScanText(unittest.TestCase):
    def test_mockup_passes_with_report(self):
        res = R.scan_text([(10, "tooltip", MOCKUP)])
        self.assertEqual(res["exit"], 0, res)
        self.assertEqual(res["marker_tooltips"], 1)
        self.assertTrue(any("E2 C3 dataset shares" in k for k in res["violations"]))   # ARCH tension, reported

    def test_violations(self):
        cases = [(MOCKUP.replace(" · not an edge", ""), "tooltip lacks 'not an edge'"),
                 (MOCKUP.replace("in 22 (", "in 21 ("), "E17 T6 sentence lacks '22'"),
                 (MOCKUP.replace("H = 5, 20, 40, 120", "H = 5, 20, 120"), "E17 T6 sentence lacks 'H = 5, 20, 40, 120'"),
                 (MOCKUP.replace("[E16]", "[E16 ]"), "tooltip lacks '[E16]'"),
                 (MOCKUP + "\nno positive net R in 32 of 32 cells", "forbidden '32 of 32'"),
                 (MOCKUP.replace("DS 74 (rank)", "DS 74%"), "'%' outside an R interval")]
        for text, key in cases:
            res = R.scan_text([(10, "tooltip", text)])
            self.assertEqual(res["exit"], 1, key)
            self.assertIn(key, res["violations"], (key, list(res["violations"])))
        res = R.scan_text([(3, "alert", "▲ BUY STATE · all 32 cells")])
        self.assertIn("forbidden 'all 32'", res["violations"])

    def test_verdict_words_gate(self):
        neff = np.array([10.0, 31.0, 31.0])
        G = np.array([25, 25, 19])
        txt = MOCKUP.replace("verdict: none before 30 markers", "verdict: INCONCLUSIVE (MDE 0.32 R)")
        res = R.scan_text([(0, "tooltip", txt), (1, "tooltip", txt), (2, "tooltip", txt)], neff, G)
        v = res["violations"]["verdict words while n_eff < 30 or G < 20"]
        self.assertEqual((v["count"], v["first"]), (2, ["bar 0 tooltip", "bar 2 tooltip"]))


if __name__ == "__main__":
    unittest.main()
