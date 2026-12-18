"""Known-answer tests for the rt research runners (gap G10). Synthetic data only (VP §2.2: no D1-D10 file is read).

    python -I -m unittest discover -s apex/APEX_TESTS/phase6/rt/tests
or  python -I apex/APEX_TESTS/phase6/rt/tests/test_rt.py
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RT = os.path.dirname(HERE)
REF = os.path.join(os.path.dirname(RT), "ref")
for p in (RT,):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import rtcore as R  # noqa: E402
import rt  # noqa: E402
import rt_cal as C  # noqa: E402
import rt_clock as K  # noqa: E402
import rt_liq as L  # noqa: E402
import rt_struct as S  # noqa: E402
import rt_sweep as W  # noqa: E402
import rt_vol as V  # noqa: E402


def mk_series(bars, sym="ES", tf="1h", start="2026-07-06T20:00Z", ds="SYN"):
    """bars: list of (h, l, c); o = previous close."""
    h, l, c = [np.asarray(x, float) for x in zip(*bars)]
    o = np.r_[c[0], c[:-1]]
    t = R.parse_time_ms(start) + np.arange(len(c), dtype=np.int64) * R.tf_minutes(tf) * 60_000
    return R.Series(sym, tf, t, o, h, l, c, ds=ds)


def walk(sym="ES", tf="5m", n=3000, seed=7, start="2026-06-01"):
    rng = np.random.default_rng(seed)
    t = R.parse_time_ms(start) + np.arange(n, dtype=np.int64) * R.tf_minutes(tf) * 60_000
    c = 100 + np.cumsum(rng.normal(0, 0.1, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.05, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.05, n))
    return R.Series(sym, tf, t, o, h, l, c, ds="SYN")


# =====================================================================================================================
class TestCore(unittest.TestCase):
    def test_wilder_seed_and_recursion(self):
        w = R.wilder(np.array([1, 2, 3, 4, 5.0]), 3)
        self.assertTrue(np.isnan(w[:2]).all())
        self.assertAlmostEqual(w[2], 2.0)
        self.assertAlmostEqual(w[3], 2.0 + (4 - 2.0) / 3)
        self.assertAlmostEqual(w[4], w[3] + (5 - w[3]) / 3)

    def test_true_range(self):
        tr = R.true_range(np.array([2, 5.0]), np.array([1, 4.0]), np.array([1.5, 4.5]))
        self.assertEqual(tr.tolist(), [1.0, 3.5])

    def test_pivots_leftmost_wins(self):
        h = np.array([1, 2, 3, 4, 5, 9, 9, 4, 3, 2, 1, 0.5], float)
        ph, _ = R.pivots(h, h - 1, 5)
        self.assertEqual(np.flatnonzero(ph).tolist(), [5])

    def test_holm(self):
        rej, padj = R.holm([0.01, 0.04, 0.03])
        np.testing.assert_allclose(padj, [0.03, 0.06, 0.06])
        self.assertEqual(list(map(bool, rej)), [True, False, False])

    def test_kappa(self):
        self.assertAlmostEqual(R.cohen_kappa(np.array([0, 0, 1, 1]), np.array([0, 1, 1, 1])), 0.5)

    def test_p0_half_at_k_half(self):
        for H in (20, 120):
            self.assertAlmostEqual(float(R.p0(R.K_HALF * math.sqrt(H), H)), 0.5, places=4)

    def test_logit_recovers_planted_coefficients_and_offset_lift(self):
        rng = np.random.default_rng(1)
        n = 40000
        x = rng.normal(size=n)
        eq = (rng.random(n) < 0.3).astype(float)
        base = -0.5 + 1.2 * x
        y = (rng.random(n) < R.sigmoid(base + 0.4 * eq)).astype(float)
        f = R.fit_logit(np.column_stack([np.ones(n), x, eq]), y)
        np.testing.assert_allclose(f.beta, [-0.5, 1.2, 0.4], atol=0.06)
        # RT-2's lift: logistic on (1, eq) with offset logit(S); S = the true base curve
        g = R.fit_logit(np.column_stack([np.ones(n), eq]), y, offset=base, groups=np.arange(n) // 100)
        self.assertAlmostEqual(g.beta[1], 0.4, delta=0.06)
        self.assertLess(g.p(1), 1e-6)
        self.assertAlmostEqual(g.beta[0], 0.0, delta=0.05)

    def test_session_buckets(self):
        ms = [R.parse_time_ms(x) for x in ("2026-07-01T14:00Z", "2026-01-15T08:00Z", "2026-07-01T01:00Z",
                                           "2026-07-01T17:00Z", "2026-01-15T14:00Z")]
        # 10:00 New York (EDT) | 08:00 London (GMT) | 10:00 Tokyo | 13:00 New York (gap) | 09:00 New York (EST)
        self.assertEqual(R.session_bucket(np.array(ms)).tolist(), [2, 1, 0, 3, 3])

    def test_trading_day_rolls_at_1700_chicago(self):
        a, b = R.trading_day_id(np.array([R.parse_time_ms("2026-07-01T21:59Z"),
                                          R.parse_time_ms("2026-07-01T22:00Z")]))
        self.assertEqual(b - a, 1)
        self.assertEqual(int(R.day_id(np.array([R.parse_time_ms("2026-07-01T21:59Z")]))[0]), a)

    def test_root_of(self):
        self.assertEqual([R.root_of(x) for x in ("NQ1!", "CME_MINI:ES1!", "NQ_SK", "ym_5m", "BTCUSDT")],
                         ["NQ", "ES", "NQ", "YM", "BTCUSDT"])

    def test_d11_auto_fresh(self):
        s = mk_series([(2, 1, 1.5)] * 3, start="2026-12-16T23:00Z")
        self.assertEqual(s.fresh_from, R.D11_CUT_MS)
        self.assertEqual(s.fresh_mask().tolist(), [False, True, True])
        self.assertEqual(R.D11_CUT_MS, R.parse_time_ms("2026-12-17"))

    def test_group_bootstrap_mean(self):
        g = np.repeat(np.arange(50), 4)
        v = np.random.default_rng(0).normal(1.0, 1.0, len(g))
        se, lo, hi = R.group_bootstrap(g, lambda idx: float(v[idx].mean()), n_boot=500)
        self.assertLess(lo, v.mean())
        self.assertGreater(hi, v.mean())
        self.assertAlmostEqual(se, v.std() / math.sqrt(len(v)), delta=0.05)


# =====================================================================================================================
def swing_bars(second_high):
    """Flat warm-up (ATR ~ 1), a swing high at 10.0 (bar 20), then a second pivot high at `second_high` (bar 30)."""
    b = [(5.0, 4.0, 4.5)] * 20
    b += [(10.0, 9.0, 9.5)]
    b += [(9.5, 8.6, 9.0)] * 9
    b += [(second_high, second_high - 1, second_high - 0.5)]
    b += [(9.5, 8.6, 9.0)] * 8
    return b


class TestPoolModel(unittest.TestCase):
    def _run(self, s, cfg=None):
        A = R.atr(s, 14)
        snaps = {}
        st = R.walk_pools(s, A, cfg or R.PoolConfig(), lambda t, live, z: snaps.__setitem__(t, list(live)))
        return st, snaps

    def test_inside_pair_merges(self):
        st, snaps = self._run(mk_series(swing_bars(9.97)))
        buy = [p for p in snaps[37] if p.side == 1]
        self.assertEqual(len(buy), 1)
        self.assertEqual((buy[0].price, buy[0].eq, buy[0].eq_lin), (10.0, 1, 1))
        self.assertEqual((st.pairs_inside, st.pairs_beyond, st.merged), (1, 0, 1))

    def test_beyond_pair_is_sweep_plus_fresh_pool(self):
        st, snaps = self._run(mk_series(swing_bars(10.03)))
        buy = [p for p in snaps[37] if p.side == 1]
        self.assertEqual(len(buy), 1)
        self.assertEqual((buy[0].price, buy[0].eq, buy[0].eq_lin), (10.03, 0, 1))
        self.assertEqual((st.pairs_inside, st.pairs_beyond, st.merged), (0, 1, 0))
        self.assertFalse(any(p.price == 10.0 for p in snaps[30]))        # traded through on bar 30

    def test_far_pair_is_two_pools(self):
        st, snaps = self._run(mk_series(swing_bars(9.6)))
        self.assertEqual(sorted(p.price for p in snaps[37] if p.side == 1), [9.6, 10.0])
        self.assertEqual(st.merged, 0)

    def test_budget_trim(self):
        s = walk(n=2000)
        mx = []
        st = R.walk_pools(s, R.atr(s, 14), R.PoolConfig(cap=3), lambda t, live, z: mx.append(len(live)))
        self.assertLessEqual(max(mx), 3)
        self.assertGreater(st.trims, 0)

    def test_pd_levels(self):
        # 1h bars from Mon 2026-07-06 20:00Z (15:00 CDT; a partial Monday session, skipped), Tuesday's session runs
        # 22:00Z Mon .. 21:00Z Tue, Wednesday's starts 22:00Z Tue (bar 26).
        b = [(10.0, 9.5, 9.7)] * 2 + [(10.0, 9.0, 9.5)] * 24
        b[10] = (10.5, 9.0, 9.5)                  # Tuesday's high
        b[15] = (10.0, 8.5, 9.5)                  # Tuesday's low
        b += [(10.6, 9.2, 9.6)] + [(10.2, 9.2, 9.6)] * 5     # Wednesday's first bar trades above 10.5
        s = mk_series(b)
        st, snaps = self._run(s, R.PoolConfig(pdpw=True))
        self.assertEqual((st.pdpw_inserts, st.pdpw_rejected), (1, 1))
        pd_pools = [p for p in snaps[31] if p.src == "pd"]
        self.assertEqual([(p.side, p.price, p.conf) for p in pd_pools], [(-1, 8.5, 26)])

    def test_regions_bounded_span(self):
        ps = [R.Pool(key=k, side=1, price=d, src="swing", conf=0, form=0) for k, d in enumerate((0.1, 0.5, 0.9, 1.0))]
        self.assertEqual(R.regions(ps, 1, 0.0, 1.0, 0.75), {0: 0, 1: 0, 2: 2, 3: 2})


# =====================================================================================================================
class TestVol(unittest.TestCase):
    def test_hys_step_matches_sutr(self):
        sys.path.insert(0, REF)
        try:
            import sutr_volatility as SV
        finally:
            sys.path.remove(REF)
        rng = np.random.default_rng(3)
        for p, scale in ((V.HYS_B, 100.0), (V.Z_RULE, 1.5)):
            v = rng.random(3000) * scale - (0 if scale == 100.0 else 0.75)
            v[rng.random(3000) < 0.02] = np.nan
            a = b = (-1, 0)
            for x in v:
                a = V.hys_step(*a, float(x), p)
                b = SV.hys_step(*b, float(x), p)
                self.assertEqual(a, b)

    def test_dwell(self):
        st = V.classify(np.array([50.0] + [90.0] * 15), V.HYS_B)
        self.assertEqual(int(np.argmax(st == V.E)), 11)       # dwell 10: N holds bars 1..10, E on bar 11
        st = V.classify(np.array([0.0, 0.5, 0.5, 0.5, 0.5]), V.Z_RULE)
        self.assertEqual(st.tolist(), [1, 1, 1, 1, 2])

    def test_flips_and_kappa(self):
        st = np.array([0, 0, 1, 1, 2, 2, 2, 1])
        self.assertAlmostEqual(V.flips_per_1000(st), 1000 * 3 / 8)
        self.assertAlmostEqual(V.kappa_lag(np.array([0, 1] * 50), 2), 1.0)

    def test_incr_r2_planted(self):
        rng = np.random.default_rng(4)
        n = 6000
        slot = np.arange(n) % 10
        st = rng.integers(0, 3, n)
        y = 0.3 * slot + 1.0 * (st == V.E) + rng.normal(0, 1, n)
        r = V.incr_r2(y, slot, st, np.arange(n) // 50)
        self.assertGreater(r["ci"][0], 0)
        r0 = V.incr_r2(0.3 * slot + rng.normal(0, 1, n), slot, st, np.arange(n) // 50)
        self.assertLess(r0["r2"], 0.005)

    def test_rt1_runs(self):
        r = V.rt1([walk(n=4000)])
        self.assertEqual(r["status"], "RUN")


# =====================================================================================================================
class TestCal(unittest.TestCase):
    def test_bucket_stride_windows(self):
        self.assertEqual([C.bucket(d) for d in (0.2, 0.25, 0.74, 0.75, 4.99, 5.0, 6.0, 6.01)],
                         [0, 1, 1, 2, 6, 7, 7, 0])
        self.assertEqual([C.stride(H) for H in (6, 12, 20, 30, 60)], [1, 1, 2, 3, 5])
        self.assertEqual(C.w_cal_auto(30), 10_000)
        self.assertEqual(C.w_cal_auto(120), 13_000)
        self.assertEqual(C.w_blk(30, 5, 10_000), 288)
        self.assertEqual(C.w_blk(60, 60, 10_000), 240)

    def test_pav(self):
        np.testing.assert_allclose(C.pav_decreasing(np.array([0.1, 0.2, 0.0]), np.ones(3)), [0.15, 0.15, 0.0])
        np.testing.assert_allclose(C.pav_decreasing(np.array([0.1, 0.3, 0.0]), np.array([3.0, 1, 1])),
                                   [0.15, 0.15, 0.0])

    def test_oe50_shift_trim_and_deff(self):
        w = C.OEWindow(W_cal=10, blk=1, pav=False)
        for k in range(10):
            w.add(res_bar=5, b=1, y=1.0 if k < 7 else 0.0, pp=0.5, ph=0.5, ib=0)
        self.assertAlmostEqual(w.shifts()[0], (7 - 5) / (50 + 10))
        self.assertAlmostEqual(w.shifts(m=0.0)[0], 0.2)
        w.trim(15)
        self.assertEqual(w.n[0], 10)
        w.trim(16)
        self.assertEqual(w.n[0], 0)
        d = C.OEWindow(W_cal=100, blk=1)
        for ib, y in ((0, 1), (0, 1), (1, 0), (1, 0)):
            d.add(res_bar=5, b=1, y=float(y), pp=0.5, ph=0.5, ib=ib)
        self.assertAlmostEqual(d.deff(), 2.0)              # V = 1 + 1, sum p(1-p) = 1

    def test_ons_one_step_and_gate(self):
        g = C.GatedPlatt()
        self.assertAlmostEqual(g.map(0.3), 0.3)
        shown, q = g.predict(0.5)
        g.update(0.5, q, 1.0)
        self.assertAlmostEqual(g.a, 10 * 0.5 / 100.25)
        self.assertAlmostEqual(g.b, 1.0)
        g = C.GatedPlatt()
        for k in range(260):
            shown, q = g.predict(0.3)
            if k < 199:
                self.assertEqual(shown, 0.3)
            g.update(0.3, q, 1.0)
        self.assertTrue(g.gate_open())
        self.assertGreater(g.predict(0.3)[0], 0.3)
        self.assertLessEqual(g.a, 1.0)

    def test_level_error_bound(self):
        sc = pd.DataFrame({"p_prior": [0.4] * 10, "y": [1.0] * 5 + [0.0] * 5})
        self.assertAlmostEqual(C.level_error_bound(sc), 0.5 * 0.01 / 0.24)

    def test_run_arms_prequential(self):
        # a stream where the prior is 0.2 below the truth in bucket 1: OE50 must move up, and never use y early
        n = 3000
        pr = pd.DataFrame({"t": np.arange(n) * 2, "time": np.arange(n) * 2 * 300_000, "side": 1, "b": 1,
                           "key": np.arange(n), "d": 0.5, "p_prior": 0.3,
                           "y": (np.random.default_rng(5).random(n) < 0.5).astype(float)})
        pr["day"], pr["week"], pr["fresh"] = pr["t"] // 288, pr["t"] // 2016, False
        sc = C.run_arms(pr, H=10, tf_min=5, W_cal=10_000)
        self.assertTrue(np.all(sc["p_a"].to_numpy()[:5] == 0.3))           # nothing resolved yet
        self.assertAlmostEqual(float(sc["p_a"].iloc[-1]), 0.3 + 0.2 * 2995 / 3045, delta=0.03)
        self.assertGreater(float(sc["p_c"].iloc[-1]), 0.3)

    def test_dev_test_split_is_vp_2_2(self):
        # 10,000 bars, fresh from bar 8,000: n_old = 8,000, DEV = t < 5,600, TEST = t >= 5,600 + 60 + 513 = 6,173,
        # old probes resolving inside the fresh window (t + 60 >= 8,000) are dropped
        s = walk(n=10_000)
        s.fresh_from, s.fresh_reason = int(s.time[8000]), "synthetic"
        t = np.arange(0, 10_000, 7)
        sc = pd.DataFrame({"t": t, "fresh": t >= 8000})
        parts, info = C.dev_test_fresh(sc, s, 60)
        self.assertEqual((info["bars_non_fresh"], info["dev_end_bar"], info["test_start_bar"]), (8000, 5600, 6173))
        self.assertEqual(int(parts["DEV"]["t"].max()), int(t[t < 5600].max()))
        self.assertEqual(int(parts["TEST"]["t"].min()), int(t[t >= 6173].min()))
        self.assertEqual(int(parts["TEST"]["t"].max()), int(t[t + 60 < 8000].max()))
        self.assertEqual(int(parts["FRESH"]["t"].min()), int(t[t >= 8000].min()))
        self.assertFalse(set(parts["DEV"]["t"]) & set(parts["TEST"]["t"]))
        # no fresh window: the whole series is the dataset
        s2 = walk(n=1000)
        sc2 = pd.DataFrame({"t": np.arange(1000), "fresh": False})
        parts, info = C.dev_test_fresh(sc2, s2, 20)
        self.assertEqual((info["dev_end_bar"], info["test_start_bar"], len(parts["FRESH"])), (700, 1233, 0))
        self.assertEqual(len(parts["TEST"]), 0)

    def test_rt5_no_fresh(self):
        r = C.rt5([walk(n=6000)], Hs=(30,))
        self.assertEqual(r["status"], "RUN")
        v = r["decision"]["verdict"]
        self.assertTrue(all(x.startswith("cannot replace OE50") or x == "NOT COMPUTABLE" for x in v.values()), v)


# =====================================================================================================================
class TestLiq(unittest.TestCase):
    def test_thresholds(self):
        t = L.thresholds(20)
        self.assertAlmostEqual(t["p0"], 0.42156 * math.sqrt(20))
        self.assertAlmostEqual(t["E6"], 0.33 * 20 ** 0.57)

    def test_at_threshold(self):
        x = L.thresholds(120)                    # 4.618 and 5.052: the +-0.10 bands do not overlap
        df = pd.DataFrame({"d": [x["p0"] - 0.05, x["p0"] + 0.1, x["p0"] + 0.2, x["E6"], x["E6"] + 0.09],
                           "hit120": [1.0, 0.0, 1.0, 1.0, 1.0]})
        r = L.at_threshold(df, 120)
        self.assertEqual((r["p0"]["n"], r["p0"]["k"]), (2, 1))
        self.assertEqual((r["E6"]["n"], r["E6"]["k"]), (2, 2))

    def test_blind_parts(self):
        df = pd.DataFrame({"time": [R.D11_CUT_MS - 1, R.D11_CUT_MS]})
        ym = mk_series([(2, 1, 1.5)] * 2, sym="YM", start="2026-06-01")
        es = mk_series([(2, 1, 1.5)] * 3, sym="ES", start="2026-12-16T23:00Z")
        bt = mk_series([(2, 1, 1.5)] * 2, sym="BTCUSDT", start="2026-06-01")
        self.assertEqual([c for c, _ in L.blind_parts(ym, df)], ["blind"])
        parts = L.blind_parts(es, df)
        self.assertEqual([(c, len(d)) for c, d in parts], [("blind (D11)", 1), ("not blind", 1)])
        self.assertEqual([c for c, _ in L.blind_parts(bt, df)], ["outside the plan set"])

    def test_blind_parts_d11_is_a_date_not_the_fresh_mark(self):
        # an ES series whose caller-marked FRESH window starts before D11: only bars >= the D11 cut are "blind (D11)"
        df = pd.DataFrame({"time": [R.D11_CUT_MS - 2 * 86_400_000, R.D11_CUT_MS - 1, R.D11_CUT_MS, R.D11_CUT_MS + 1]})
        es = mk_series([(2, 1, 1.5)] * 2, sym="ES", start="2026-06-01")
        es.fresh_from, es.fresh_reason = R.D11_CUT_MS - 3 * 86_400_000, "marked FRESH by the caller"
        self.assertEqual([(c, len(d)) for c, d in L.blind_parts(es, df)], [("blind (D11)", 2), ("not blind", 2)])
        es.fresh_from, es.fresh_reason = None, ""                       # no fresh mark at all: same split
        self.assertEqual([(c, len(d)) for c, d in L.blind_parts(es, df)], [("blind (D11)", 2), ("not blind", 2)])

    def test_split_is_oos_60_40_with_purge(self):
        # sample bars 0..100: cut at bar 60; with H = 10 the IS part keeps t + 10 < 60, i.e. t <= 49
        df = pd.DataFrame({"t": np.arange(101), "hit10": 1.0, "hit5": 0.0})
        is_, oos = L.split_is_oos(df)
        self.assertEqual((int(is_["t"].max()), int(oos["t"].min()), len(oos)), (49, 60, 41))
        is_, oos = L.split_is_oos(df, purge=5)
        self.assertEqual(int(is_["t"].max()), 54)
        is_, oos = L.split_is_oos(df.drop(columns=["hit10", "hit5"]))       # no outcome column: no purge
        self.assertEqual(int(is_["t"].max()), 59)

    def test_rt13_incomplete_blind_set(self):
        r = L.rt13([walk(sym="YM", tf="5m", n=3000)])
        self.assertTrue(r["decision"]["verdict"].startswith("NOT DECIDABLE"))
        self.assertIn("15m H20", r["decision"]["verdict"])
        r = L.rt13([walk(sym="BTCUSDT", tf="5m", n=500)])
        self.assertEqual(r["status"], "NOT RUN")

    def test_select_targets(self):
        g = pd.DataFrame({"d": [2.0, 0.5, 3.0, 1.0], "key": [0, 1, 2, 3]})
        sel = L.select_targets(g, 20)
        self.assertEqual({k: g.loc[v, "d"] for k, v in sel.items()},
                         {"NEAREST": 0.5, "RUNNER-UP": 1.0, "DS_g1": 2.0, "DS_g2": 3.0})

    def test_samples_outcomes(self):
        s = walk(n=1500)
        df, _ = L.collect_samples(s, (20,))
        A = R.atr(s, 14)
        row = df.dropna().iloc[len(df.dropna()) // 2]
        t = int(row["t"])
        self.assertTrue(0 <= row["d"] <= 6)
        price = s.c[t] + row["side"] * row["d"] * A[t]
        hit = (s.h[t + 1:t + 21].max() > price + 1e-9) if row["side"] == 1 else (s.l[t + 1:t + 21].min() < price - 1e-9)
        self.assertEqual(bool(row["hit20"]), bool(hit))

    def test_rt12_report(self):
        r = L.rt12([walk(n=2000)])
        row = r["rows"][0]
        self.assertEqual(r["status"], "RUN")
        self.assertAlmostEqual(row["merge_share"], row["merged"] / row["prints"])
        self.assertGreaterEqual(row["churn_per_1000"], 0)

    def test_rt14_and_rt7_need_fresh(self):
        s = walk(n=3000)
        self.assertEqual(L.rt14([s])["status"], "NOT RUN")
        self.assertEqual(K.rt7([s])["status"], "NOT RUN")
        s.fresh_from, s.fresh_reason = int(s.time[1500]), "synthetic"
        self.assertEqual(L.rt14([s])["status"], "RUN")

    def test_rt2_rt3_rt4_run(self):
        ss = [walk(n=3000), walk(sym="NQ", tf="1h", n=3000, seed=8)]
        for f in (L.rt2, L.rt3, L.rt4):
            self.assertEqual(f(ss)["status"], "RUN")
        self.assertEqual(L.rt3([walk(sym="BTCUSDT", n=1000)])["status"], "NOT RUN")


# =====================================================================================================================
STRUCT_BARS = [(10, 9, 9.5), (11, 10, 10.5), (12, 11, 11.5), (11.5, 10.5, 11), (11.2, 10.4, 10.8),
               (12.5, 11, 12.3), (12.0, 10.0, 10.6), (12.6, 10.8, 12.4), (13.0, 12.0, 12.8), (12.8, 11.5, 11.8),
               (12.5, 11.3, 11.6), (13.5, 11.6, 13.3), (13.2, 11.8, 12.0), (12.2, 11.0, 11.1), (11.5, 10.5, 10.6),
               (10.8, 9.6, 9.7), (10.5, 9.4, 9.5)]


class TestStruct(unittest.TestCase):
    def test_fix_flips_before_eng(self):
        h, l, c = [np.asarray(x, float) for x in zip(*STRUCT_BARS)]
        f = S.swing_machine(h, l, c, "FIX", p=2)
        e = S.swing_machine(h, l, c, "ENG", p=2)
        # second bullish BOS at bar 11: FIX P_L = min L[8..11] = 11.3, ENG P_L = min L[5..11] = 10.0
        self.assertEqual((f["protL"][11], e["protL"][11]), (11.3, 10.0))
        self.assertEqual(np.flatnonzero(f["flip"]).tolist(), [13])
        self.assertEqual(np.flatnonzero(e["flip"]).tolist(), [15])
        self.assertEqual(S.advances(e, f), ([2], 0))

    def test_whipsaw_flags(self):
        fb, ws = S.whipsaw_flags(np.array([0, 1, 0, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1]), 10)
        self.assertEqual(fb.tolist(), [1, 3, 14])
        self.assertEqual(ws.tolist(), [1, 0, 0])

    def test_rt6_runs(self):
        r = S.rt6([walk(n=6000, tf="1h")])
        self.assertEqual(r["status"], "RUN")
        self.assertEqual(r["decision"]["STR-X12b"], "NOT RUN (TradingView)")


# =====================================================================================================================
class TestSweep(unittest.TestCase):
    def test_x_and_window(self):
        s = mk_series([(1.0, 0.0, 0.5)] * 20 + [(3.5, 0.5, 3.0)])
        x = W.bar_x(s)
        self.assertAlmostEqual(x[20], 3.0 / 1.0)
        js = W.window_max(np.array([np.nan, 1.0, 5.0, 2.0, 2.0, 2.0, 1.0]), 3)
        self.assertEqual(js.tolist(), [-1, 1, 2, 2, 2, 2, 3])

    def test_sweep_flags(self):
        s = mk_series(swing_bars(10.03))
        f = W.sweep_flags(s)
        self.assertEqual(f["sweep"][30], 1)
        self.assertEqual(f["closed"][30], 0)          # close 9.53 back below 10.0

    def test_rt15_runs(self):
        r = W.rt15([walk(n=4000)])
        self.assertEqual(r["status"], "RUN")


# =====================================================================================================================
class TestCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rt_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_vp_head_frozen(self):
        self.assertTrue(rt.vp_head_sha()["frozen_head_matches"])

    def test_no_input_not_run(self):
        out = os.path.join(self.tmp, "rt.json")
        self.assertEqual(rt.main(["--out", out]), 3)
        rep = json.load(open(out))
        self.assertEqual(rep["families"], {"RT-1..7": "NOT RUN"})
        self.assertEqual(rep["rows"]["RT-8"]["status"], "DEFERRED")
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "rt.md")))

    def test_data_lab_refused(self):
        p = os.path.join(R.DATA_LAB, "does_not_exist.csv")
        self.assertEqual(rt.main(["--series", f"{p},ES,5m"]), 4)

    def test_usage(self):
        self.assertEqual(rt.main(["--only", "RT-99"]), 2)
        self.assertEqual(rt.main(["--series", "x.csv,ES"]), 2)

    def test_later_fresh_mark_keeps_d11(self):
        s = mk_series([(2, 1, 1.5)] * 4, sym="ES", start="2026-12-16T22:00Z")       # bars 22:00 .. 01:00 UTC
        self.assertEqual(s.fresh_from, R.D11_CUT_MS)
        rt.mark_fresh(s, R.D11_CUT_MS + 3_600_000, "later mark")
        self.assertEqual((s.fresh_from, int(s.fresh_mask().sum())), (R.D11_CUT_MS, 2))
        rt.mark_fresh(s, R.D11_CUT_MS - 3_600_000, "earlier mark")                  # an earlier mark widens it
        self.assertEqual((s.fresh_from, int(s.fresh_mask().sum())), (R.D11_CUT_MS - 3_600_000, 3))
        old = mk_series([(2, 1, 1.5)] * 4, sym="ES", start="2026-06-01")             # no D11 bars: the mark stands
        rt.mark_fresh(old, int(old.time[2]), "mark")
        self.assertEqual(int(old.fresh_mask().sum()), 2)

    def test_row_error_is_family_error(self):
        s = walk(n=1500, seed=3)
        p = os.path.join(self.tmp, "es5.csv")
        pd.DataFrame({"time": s.time, "open": s.o, "high": s.h, "low": s.l, "close": s.c}).to_csv(p, index=False)
        out = os.path.join(self.tmp, "rt.json")
        keep = rt.BUILT["RT-6"]

        def boom(ss, a):
            raise RuntimeError("planted")
        rt.BUILT["RT-6"] = boom
        try:
            rc = rt.main(["--series", f"{p},ES,5m", "--only", "RT-6", "--out", out])
        finally:
            rt.BUILT["RT-6"] = keep
        rep = json.load(open(out))
        self.assertEqual((rc, rep["families"], rep["rows"]["RT-6"]["status"]), (5, {"RT-1..7": "ERROR"}, "ERROR"))

    def test_fresh_arg(self):
        self.assertEqual(rt.parse_fresh_arg("NQ/60=2027-01-04T00:00Z:new download")[1:],
                         ("1h", R.parse_time_ms("2027-01-04T00:00Z"), "new download"))

    def test_full_run_on_synthetic_csv(self):
        s = walk(n=6000, seed=11)
        p = os.path.join(self.tmp, "es5.csv")
        pd.DataFrame({"time": s.time, "open": s.o, "high": s.h, "low": s.l, "close": s.c}).to_csv(p, index=False)
        out = os.path.join(self.tmp, "rt.json")
        rc = rt.main(["--series", f"{p},ES,5m,SYN", "--fresh", f"ES/5m={R._iso(int(s.time[4000]))}:test",
                      "--only", "RT-1,RT-2,RT-3,RT-4,RT-5,RT-6,RT-7", "--out", out])
        rep = json.load(open(out))
        self.assertEqual({k: rep["rows"][k]["status"] for k in ("RT-%d" % i for i in range(1, 8))},
                         {"RT-%d" % i: "RUN" for i in range(1, 8)})
        self.assertEqual(rc, 0)
        self.assertEqual(rep["families"], {"RT-1..7": "PASS"})
        self.assertEqual(rep["header"]["series"][0]["sha256"], R.sha256_file(p))
        self.assertEqual(rep["header"]["series"][0]["fresh_bars"], 2000)


if __name__ == "__main__":
    unittest.main()
