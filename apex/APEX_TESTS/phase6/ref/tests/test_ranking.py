"""Unit tests of sutr_ranking (SUT-R M17 DOL Ranking, E10; M21 read API f_pPrior).

Fixtures are hand-checkable: the worked examples of APEX_MATHEMATICS.md (EX-02, EX-03, EX-06, EX-12, EX-17, the
RT_math M-23 triple), the BUILD_PLAN S10 unit asserts, the DOL §10.1 reference table and §10.6 ETA50 table, and small
pools whose distances are exact (close 100, A = 1 or a chosen A, prices on NQ's 0.25 tick grid). Each test names the
ARCH/DOL/MATH rule it checks. Pre-registered statistics are never computed (VALIDATION_PLAN §3).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_ranking.py -v
"""
import math
import os
import sys
import types
import unittest

REF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
MATHREF = os.path.normpath(os.path.join(REF, "..", "..", "math"))
for _p in (REF, P5, MATHREF):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402

import apex_math_reference as MREF  # noqa: E402
import ref_s10_prior as S10  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_ranking as R  # noqa: E402
import sutr_types as T  # noqa: E402

NaN = float("nan")
T0 = 1_700_000_000_000


def make_ctx(n=8, symbol="NQ", tf="60", inputs=None, scenario=None, shift=None, closes=None, with_m21=True):
    """A RunContext on n flat bars (close 100 unless `closes`), with an M21 stand-in exposing only f_shift (the
    BUILD_PLAN S10 stub returns 0)."""
    step = T.tf_seconds(tf) * 1000
    closes = list(closes) if closes is not None else [100.0] * n
    candles = [{"time": T0 + i * step, "open": c, "high": c, "low": c, "close": c, "volume": 1.0}
               for i, c in enumerate(closes)]
    sc = {"symbol": symbol, "tf": tf}
    sc.update(scenario or {})
    over = {}
    if with_m21:
        over["sutr_calibration"] = types.SimpleNamespace(f_shift=shift or (lambda es, outcome, b: 0.0))
    return E.build_context(candles, sc, True, inputs, E.Registry(overrides=over))


class Rig:
    """Minimal engine state around M17: es.m04.lqPool, es.m06, es.m17; one call of step_m17 per engine bar."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.es = T.EngineState()
        self.es.m04 = T.M04State()
        self.es.m06 = T.M06State()
        self.es.m17 = R.init_m17(ctx)
        self.i = 0
        self.nid = 0

    def liq(self, side, price, st=4, kind=None):
        self.nid += 1
        kind = (T.KD_BSL if side > 0 else T.KD_SSL) if kind is None else kind
        x = T.new_liq(self.nid, kind, T.SRC_SWING, side, self.ctx.tfSec, price, price, price, T0 + self.nid,
                      T0 + self.nid, 0, 0, self.ctx.sym.mintick, st=st)
        self.es.m04.lqPool.append(x)
        return x

    def drop(self, x):
        self.es.m04.lqPool.remove(x)

    def step(self, A=1.0, lvr=0.0, warm=False, m04ev=(), m06ev=(), i=None, assetClass=None, m03=None, m12=None):
        ctx = self.ctx
        i = self.i if i is None else i
        bar = T.BarView(ctx, i)
        ac = int(T.asset_class(ctx.sym)) if assetClass is None else assetClass
        bo = T.BarOutputs(i=i)
        bo.m02 = T.M02Out(tr=A, atr14=A, atr100=A, atrE=A, lvr=lvr, uBl=A, tickVal=ctx.sym.tickVal, assetClass=ac,
                          tfGroupLe15=ctx.tfSec <= 900)
        bo.m01 = T.M01Out(warm=warm, integInH=False, integShareH=0.0)
        bo.m04 = T.M04Out(events=list(m04ev))
        bo.m06 = T.M06Out(events=list(m06ev))
        bo.m03 = m03
        bo.m12 = m12
        out = R.step_m17(ctx, self.es, bar, bo)
        self.i = i + 1
        return out


def ev(x, to_st, gap=False):
    return T.LifeEvent(key=x.key(), side=x.side, fromSt=int(x.st), toSt=int(to_st), gap=gap)


def p0(d, H):
    return 2.0 * MREF.Phi(-min(max(d, 0.25), 6.0) / (0.625 * math.sqrt(H)))


# =====================================================================================================================
# The prior, ETA50, race and Draw Score formulas (ARCH §8.2, §8.4, §8.5; MATH F-28..F-35)
# =====================================================================================================================


class TestPrior(unittest.TestCase):
    def test_ex02_p0_uncapped(self):
        """MATH EX-02 / DOL §10.1 table: NONE prior p0(d, H) at H = 20 / 60 / 120 (NQ 1h is a NONE cell)."""
        ctx = make_ctx(tf="60")
        want = {20: (0.858, 0.721, 0.474, 0.152), 60: (0.918, 0.836, 0.680, 0.409),
                120: (0.942, 0.884, 0.770, 0.559)}
        for H, vals in want.items():
            for d, v in zip((0.5, 1.0, 2.0, 4.0), vals):
                p, cell = R.f_pPrior(ctx, d, 0.0, H)
                self.assertEqual(cell, T.PriorCell.NONE)
                self.assertAlmostEqual(p, v, places=3, msg=f"p0({d}, {H})")
        p, _ = R.f_pPrior(ctx, 0.25, 0.0, 60)
        self.assertAlmostEqual(p, 0.959, places=3)
        self.assertGreater(p, 0.95, "S10 assert: the prior is uncapped (v2 f_pot capped at 0.95)")
        self.assertAlmostEqual(R.f_pPrior(ctx, 0.25, 0.0, 120)[0], 0.971, places=3)   # ARCH §8.2: max 0.971

    def test_ex03_research(self):
        """MATH EX-03 / DOL §10.1: RESEARCH curve on NQ 5m at H = 60, lvr 0 / -0.3 / +0.3, band edges."""
        ctx = make_ctx(tf="5")
        rows = {0.0: (0.900, 0.825, 0.676, 0.439), -0.3: (0.914, 0.848, 0.712, 0.481),
                0.3: (0.883, 0.798, 0.637, 0.397)}
        for lvr, vals in rows.items():
            for d, v in zip((0.5, 1.0, 2.0, 4.0), vals):
                p, cell = R.f_pPrior(ctx, d, lvr, 60)
                self.assertEqual(cell, T.PriorCell.RESEARCH)
                self.assertAlmostEqual(p, v, places=3, msg=f"RESEARCH({d}, lvr {lvr})")
        self.assertAlmostEqual(R.f_pPrior(ctx, 0.25, 0.0, 60)[0], 0.935, places=3)
        self.assertAlmostEqual(R.f_pPrior(ctx, 6.0, 0.0, 60)[0], 0.290, places=3)
        # eta at d = 1 is the intercept + c*lvr exactly (ln 1 = 0)
        self.assertAlmostEqual(R.f_pPrior(ctx, 1.0, 0.0, 60)[0], 1.0 / (1.0 + math.exp(-1.548)), places=15)

    def test_r90_approach_distance(self):
        """ARCH §20.2 R-90 / MATH AI-16: N11's live threshold is the d~ where pPrior crosses 0.5. RESEARCH (NQ 5m):
        the root of 1.548 - 1.053 x - 0.174 x^2 - 0.573 lvr = 0, x = ln d (3.40 ATR at lvr 0; from 3.0 to 3.8 as
        lvr moves from +0.3 to -0.3); NONE (NQ 1h): 2 Phi(-d / (0.625 sqrt H)) = 0.5, d = 0.6745 * 0.625 sqrt H,
        capped at 6 (every in-band d approaches)."""
        ctx = make_ctx(tf="5")
        for lvr in (0.3, 0.0, -0.3):
            c0 = 1.548 - 0.573 * lvr
            x = (-1.053 + math.sqrt(1.053 ** 2 + 4 * 0.174 * c0)) / (2 * 0.174)
            got = R.approach_distance(ctx, lvr, 60)
            self.assertAlmostEqual(got, math.exp(x), places=4, msg=f"lvr {lvr}")
            self.assertGreaterEqual(R.f_pPrior(ctx, got, lvr, 60)[0], 0.5)
            self.assertLess(R.f_pPrior(ctx, got + 1e-4, lvr, 60)[0], 0.5)
        self.assertEqual(round(R.approach_distance(ctx, 0.0, 60), 1), 3.4)
        self.assertEqual(round(R.approach_distance(ctx, 0.3, 60), 1), 3.0)
        self.assertEqual(round(R.approach_distance(ctx, -0.3, 60), 1), 3.8)
        ctx = make_ctx(tf="60")
        self.assertAlmostEqual(R.approach_distance(ctx, 0.0, 20), 0.6744897502 * 0.625 * math.sqrt(20), places=4)
        self.assertEqual(R.approach_distance(ctx, 0.0, 240), 6.0)                 # 6.53 > 6

    def test_clamp_both_cells(self):
        """RT_math M-12 / DOL AI-4: both cells read d~ = clamp(d, 0.25, 6); d na -> na."""
        for tf in ("5", "60"):
            ctx = make_ctx(tf=tf)
            self.assertEqual(R.f_pPrior(ctx, 0.1, 0.0, 60)[0], R.f_pPrior(ctx, 0.25, 0.0, 60)[0])
            self.assertEqual(R.f_pPrior(ctx, 0.0, 0.0, 60)[0], R.f_pPrior(ctx, 0.25, 0.0, 60)[0])
            self.assertEqual(R.f_pPrior(ctx, 6.6, 0.0, 60)[0], R.f_pPrior(ctx, 6.0, 0.0, 60)[0])
            self.assertTrue(math.isnan(R.f_pPrior(ctx, NaN, 0.0, 60)[0]))

    def test_cells(self):
        """ARCH §8.2 cell selection: EQIDX/ENERGY futures, chart TF <= 15 min, H = 60, lvr valid."""
        cases = [({"symbol": "NQ", "tf": "5"}, 0.0, 60, T.PriorCell.RESEARCH),
                 ({"symbol": "NQ", "tf": "15"}, 0.1, 60, T.PriorCell.RESEARCH),
                 ({"symbol": "CL", "tf": "15"}, 0.0, 60, T.PriorCell.RESEARCH),
                 ({"symbol": "NQ", "tf": "5"}, NaN, 60, T.PriorCell.NONE),          # lvr warm-up
                 ({"symbol": "NQ", "tf": "5"}, float("inf"), 60, T.PriorCell.NONE),
                 ({"symbol": "NQ", "tf": "5"}, 0.0, 20, T.PriorCell.NONE),          # H != 60
                 ({"symbol": "NQ", "tf": "60"}, 0.0, 60, T.PriorCell.NONE),         # TF > 15 min
                 ({"symbol": "GC", "tf": "5"}, 0.0, 60, T.PriorCell.NONE),          # METALS
                 ({"symbol": "BTC", "tf": "5"}, 0.0, 60, T.PriorCell.NONE),         # CRYPTO
                 ({"symbol": "EURUSD", "tf": "5"}, 0.0, 60, T.PriorCell.NONE)]
        for sc, lvr, H, want in cases:
            ctx = make_ctx(symbol=sc["symbol"], tf=sc["tf"])
            self.assertEqual(R.prior_cell(ctx, lvr, H), want, (sc, lvr, H))
            self.assertEqual(R.f_pPrior(ctx, 1.0, lvr, H)[1], int(want))
        # lvr na in a RESEARCH-static context: the NONE prior p0 (needs no lvr)
        ctx = make_ctx(tf="5")
        self.assertAlmostEqual(R.f_pPrior(ctx, 1.0, NaN, 60)[0], p0(1.0, 60), places=6)
        # the SUT-R ablation switch m17_prior_cell = "none" forces the NONE cell (p0) in a RESEARCH context
        ctx = make_ctx(symbol="NQ", tf="5", scenario={"symbol": "NQ", "tf": "5", "m17_prior_cell": "none"})
        self.assertEqual(R.prior_cell(ctx, 0.0, 60), T.PriorCell.NONE)
        self.assertAlmostEqual(R.f_pPrior(ctx, 1.0, 0.0, 60)[0], p0(1.0, 60), places=6)
        ctx = make_ctx(symbol="NQ", tf="5", scenario={"symbol": "NQ", "tf": "5", "m17_prior_cell": "bogus"})
        with self.assertRaises(ValueError):
            R.prior_cell(ctx, 0.0, 60)

    def test_asset_class_futures_clause(self):
        """ARCH §8.2 / §20.2 R-22: root sets only when syminfo.type == "futures" (NYSE:CL is OTHER). sutr_types.asset_class
        applies the clause since the R-22 follow-up, and asset_class_arch is that function (AI-K21)."""
        ctx = make_ctx(tf="5", scenario={"symbol": "ES", "symbol_info": {"type": "stock"}}, symbol="ES")
        self.assertEqual(ctx.sym.type, "stock")
        self.assertEqual(R.asset_class_arch(ctx.sym), T.AssetClass.OTHER)
        self.assertEqual(T.asset_class(ctx.sym), T.AssetClass.OTHER)     # R-22 follow-up: no deviation left
        self.assertEqual(R.prior_cell(ctx, 0.0, 60), T.PriorCell.NONE)
        self.assertEqual(R.asset_class_arch(make_ctx(symbol="BTC").sym), T.AssetClass.CRYPTO)
        self.assertEqual(R.asset_class_arch(make_ctx(symbol="GC").sym), T.AssetClass.METALS)
        self.assertEqual(R.asset_class_arch(make_ctx(symbol="CL").sym), T.AssetClass.ENERGY)

    def test_crossings(self):
        """S10 unit asserts / DOL §8.5: RESEARCH crosses 0.5 at 3.397 (lvr 0), 3.810 (-0.3), 3.019 (+0.3);
        p0 crosses at 0.42156 sqrt(H)."""
        ctx5, ctx60 = make_ctx(tf="5"), make_ctx(tf="60")

        def cross(ctx, lvr, H):
            lo, hi = 0.25, 6.0
            for _ in range(200):
                mid = 0.5 * (lo + hi)
                if R.f_pPrior(ctx, mid, lvr, H)[0] >= 0.5:
                    lo = mid
                else:
                    hi = mid
            return 0.5 * (lo + hi)

        for lvr, want in ((0.0, 3.397), (-0.3, 3.810), (0.3, 3.019)):
            self.assertAlmostEqual(cross(ctx5, lvr, 60), want, places=3)
        for H in (20, 40, 60, 80, 100):
            self.assertAlmostEqual(cross(ctx60, 0.0, H), 0.42156 * math.sqrt(H), places=4)
            self.assertAlmostEqual(cross(ctx60, 0.0, H), S10.d_half(False, 0.0, H), places=6)
        self.assertAlmostEqual(cross(ctx5, 0.0, 60), S10.d_half(True, 0.0, 60), places=6)

    def test_against_math_reference(self):
        """The prior equals MATH's twin (apex_math_reference.p0 / p_curve): NR erfc within 2e-7 (fractional error
        < 1.2e-7, MATH F-28), the exact erfc and the RESEARCH curve to rounding."""
        ctx, ctx_ex = make_ctx(tf="60"), make_ctx(tf="60", scenario={"m17_phi": "exact"})
        ctx5 = make_ctx(tf="5")
        for d in np.arange(0.25, 6.0001, 0.125):
            for H in (5, 10, 20, 40, 60, 80, 100, 120):
                self.assertLess(abs(R.f_pPrior(ctx, d, 0.0, H)[0] - MREF.p0(d, H)), 2e-7)
                self.assertLess(abs(R.f_pPrior(ctx_ex, d, 0.0, H)[0] - MREF.p0(d, H)), 1e-15)
            for lvr in (-0.4, 0.0, 0.25):
                self.assertLess(abs(R.f_pPrior(ctx5, d, lvr, 60)[0] - MREF.p_curve(d, lvr)), 1e-15)

    def test_eta50(self):
        """MATH EX-12 / DOL §10.6: smallest grid H' with p0(d~, H') >= 0.5 (H' >= 5.627 d~^2), else "> 120"."""
        ctx = make_ctx(tf="60")
        for d, want in ((0.4, 5), (1.0, 10), (1.8, 20), (3.0, 60), (4.6, 120), (4.7, R.ETA50_GT120),
                        (0.94, 5), (0.95, 10), (1.33, 10), (1.34, 20), (4.61, 120), (4.62, R.ETA50_GT120),
                        (0.1, 5), (6.3, R.ETA50_GT120)):
            self.assertEqual(R.eta50(ctx, d), want, d)
        self.assertIsNone(R.eta50(ctx, NaN))
        for d in np.arange(0.25, 6.0, 0.05):
            m = MREF.eta50(float(d))
            self.assertEqual(R.eta50(ctx, float(d)), R.ETA50_GT120 if m is None else m, d)

    def test_race(self):
        """S10 assert Pi(1, 2; 20) = 0.659 +- 0.002; MATH EX-06 triples; ARCH §8.5 example after RT_math M-23."""
        tri = S10.race_triple(1.0, 2.0, 20)
        self.assertAlmostEqual(tri["up"], 0.659, delta=0.002)
        self.assertAlmostEqual(tri["up"], 0.6591, delta=5e-4)
        self.assertAlmostEqual(tri["dn"], 0.3257, delta=5e-4)
        self.assertAlmostEqual(tri["neither"], 0.0152, delta=5e-4)
        tri = S10.race_triple(1.8, 2.1, 60)
        self.assertAlmostEqual(tri["p_up_decided"], 0.538, delta=5e-4)
        self.assertAlmostEqual(tri["neither"], 0.001, delta=5e-4)
        tri = S10.race_triple(3.226, 5.034, 60)
        self.assertAlmostEqual(tri["up"], 0.499, delta=1e-3)
        self.assertAlmostEqual(tri["dn"], 0.281, delta=1e-3)
        self.assertAlmostEqual(tri["neither"], 0.220, delta=1e-3)
        self.assertAlmostEqual(tri["p_up_decided"], 0.64, delta=5e-3)
        self.assertAlmostEqual(tri["up"] + tri["dn"] + tri["neither"], 1.0, places=12)
        self.assertAlmostEqual(S10.race_pi(1.0, 2.0, 20), MREF.race_H(1.0, 2.0, 20), places=14)

    def test_d_app(self):
        """ARCH §8.3 / DOL §8.5: d_app = 0.33 H^0.57 = 1.820 / 2.702 / 3.405 / 4.011 / 4.555 / 5.054."""
        for H, want in zip((20, 40, 60, 80, 100, 120), (1.820, 2.702, 3.405, 4.011, 4.555, 5.054)):
            self.assertAlmostEqual(T.derive_constants(H, 3600).d_app, want, places=3)

    def test_eta_star(self):
        """MATH F-33 / ARCH §20.2 R-18 (AI-K11): logit(clamp(pPrior, 1e-6, 1 - 1e-6)) in both cells by default
        (= the RESEARCH eta up to rounding); the pre-ruling 'arch' form is RESEARCH eta directly."""
        ctx5 = make_ctx(tf="5")
        self.assertEqual(R.option(ctx5, "m17_eta_form"), "dol")
        p1 = R.f_pPrior(ctx5, 1.0, 0.0, 60)[0]
        self.assertEqual(R.eta_star(ctx5, 1.0, 0.0, 60), math.log(p1 / (1.0 - p1)))
        self.assertAlmostEqual(R.eta_star(ctx5, 1.0, 0.0, 60), 1.548, places=12)
        self.assertAlmostEqual(R.eta_star(ctx5, math.e, 0.0, 60), 1.548 - 1.053 - 0.174, places=12)
        self.assertAlmostEqual(R.eta_star(ctx5, 1.0, 0.2, 60), 1.548 - 0.573 * 0.2, places=12)
        self.assertAlmostEqual(R.eta_star(ctx5, 1.0, -40.0, 60), math.log((1 - 1e-6) / 1e-6), places=6)   # clamp
        arch = make_ctx(tf="5", scenario={"m17_eta_form": "arch"})
        self.assertAlmostEqual(R.eta_star(arch, 1.0, 0.0, 60), 1.548, places=15)
        self.assertAlmostEqual(R.eta_star(arch, 1.0, -40.0, 60), 1.548 + 0.573 * 40.0, places=12)
        ctx60 = make_ctx(tf="60")
        p = R.f_pPrior(ctx60, 2.0, 0.0, 60)[0]
        self.assertAlmostEqual(R.eta_star(ctx60, 2.0, 0.0, 60), math.log(p / (1 - p)), places=12)
        self.assertTrue(math.isnan(R.eta_star(ctx60, NaN, 0.0, 60)))

    def test_ds_ex17(self):
        """MATH EX-17: DS on MATH's deterministic 400-value ring (H = 60, p0 source): 87 / 73 / 52 / 18."""
        ring = []
        for u in range(1, 401):
            d = 0.25 + 5.75 * ((u * 0.6180339887) % 1.0)
            ring.append(MREF.logit(MREF.p0(d, 60)))
        srt = sorted(ring)
        for d, want in ((1.0, 87), (1.8, 73), (3.0, 52), (5.0, 18)):
            self.assertEqual(R.draw_score(srt, MREF.logit(MREF.p0(d, 60))), want, d)

    def test_ds_ties_minimum_rounding(self):
        """ARCH §8.4 / DOL §9 / AI-6: #{x <= v} by rightmost (ties counted), "DS -" below 100 values, half up."""
        self.assertEqual(R.draw_score([0.7] * 100, 0.7), 100)       # leftmost + 1 would give 1
        self.assertEqual(R.draw_score([0.7] * 100, 0.7 - 1e-12), 0)
        self.assertEqual(R.draw_score([0.7] * 100, 0.8), 100)
        self.assertIsNone(R.draw_score([0.7] * 99, 0.7))
        self.assertIsNone(R.draw_score([0.7] * 100, NaN))
        ring = [float(k) for k in range(200)]
        self.assertEqual(R.draw_score(ring, 0.0), 1)                 # 100 * 1/200 = 0.5 -> 1 (half up)
        self.assertEqual(R.draw_score(ring, 2.0), 2)                 # 1.5 -> 2
        self.assertEqual(R.draw_score(ring, -1.0), 0)
        self.assertEqual(R.draw_score(ring, 199.0), 100)
        ring = sorted([0.4] * 99 + [0.5 + 1e-12])      # v = 0.5 absent; its neighbour equal at nine digits
        self.assertEqual(R.draw_score(ring, 0.5, "raw"), 99)
        self.assertEqual(R.draw_score(ring, 0.5, "tv9_fix"), 100)   # nine-digit `<=` (DOL §9 Pine form)
        ring = sorted([0.5] * 99 + [0.5 + 1e-12])      # v present: rightmost lands on v, the fix adds nothing
        self.assertEqual(R.draw_score(ring, 0.5, "tv9_fix"), 99)


# =====================================================================================================================
# Ranking, selection memory, leading side, Approaching (ARCH §8.3; DOL §8)
# =====================================================================================================================


class TestRanking(unittest.TestCase):
    def test_rank_is_distance_order_with_ties(self):
        """DOL §8.2: pPrior descending = distance order; ties by smaller d then smaller key (kind first)."""
        rig = Rig(make_ctx())
        a = rig.liq(1, 101.0, kind=T.KD_FVG_DN)        # d 1, kind 3
        b = rig.liq(1, 101.0, kind=T.KD_BSL)           # d 1, kind 0: same prior, smaller key
        c = rig.liq(1, 102.0)                          # d 2
        e = rig.liq(1, 100.25)                         # d 0.25: band edge, eligible
        s3 = rig.liq(1, 100.5, st=3)                   # state 3: live but not eligible
        far = rig.liq(1, 106.25)                       # d 6.25: out of band
        out = rig.step()
        self.assertEqual(out.ranks[1], [e.key(), b.key(), a.key(), c.key()])
        self.assertEqual([e.rank, b.rank, a.rank, c.rank], [1, 2, 3, 4])
        self.assertIsNone(s3.rank)
        self.assertIsNone(far.rank)
        self.assertIs(out.bestUp, e)
        self.assertEqual(out.rankViol, 0)
        self.assertEqual(out.nEligible[1], 4)
        self.assertEqual(a.dAtr, 1.0)
        self.assertEqual(a.dTk, 4)                     # 1.00 / 0.25 tick
        self.assertAlmostEqual(c.pPrior, 0.680, places=3)

    def test_eligible_states(self):
        """DOL §8.1 / AI-1 (AI-K4): states 4, 5, 6, 11 are eligible; 3 is not."""
        rig = Rig(make_ctx())
        xs = {s: rig.liq(-1, 100.0 - k, st=s) for k, s in ((1, 3), (2, 4), (3, 5), (4, 6), (5, 11))}
        out = rig.step()
        self.assertEqual(out.ranks[-1], [xs[4].key(), xs[5].key(), xs[6].key(), xs[11].key()])
        self.assertIs(out.bestDn, xs[4])

    def test_first_selection(self):
        rig = Rig(make_ctx())
        out = rig.step()
        self.assertIsNone(out.bestUp)
        self.assertEqual(out.tgtChgWhy, {1: 0, -1: 0})
        x = rig.liq(1, 102.0)
        out = rig.step()
        self.assertIs(out.bestUp, x)
        self.assertEqual(out.tgtChgWhy[1], R.WHY_FIRST)
        self.assertTrue(out.newLead[1])
        out = rig.step()
        self.assertEqual(out.tgtChgWhy[1], R.WHY_NONE)
        self.assertFalse(out.newLead[1])

    def test_challenger_balanced_two_bars(self):
        """ARCH §8.3 / §12.4: BALANCED replaces the incumbent after the challenger led 2 confirmed bars."""
        rig = Rig(make_ctx())
        a = rig.liq(1, 103.0)
        self.assertIs(rig.step().bestUp, a)
        b = rig.liq(1, 101.0)
        out = rig.step()
        self.assertIs(out.bestUp, a)
        self.assertEqual(out.chalCount[1], 1)
        self.assertEqual(out.ranks[1], [b.key(), a.key()])         # rank is the distance order, T is not rank 1
        self.assertFalse(out.newLead[1])
        out = rig.step()
        self.assertIs(out.bestUp, b)
        self.assertEqual(out.tgtChgWhy[1], R.WHY_CHALLENGER)
        self.assertTrue(out.newLead[1])
        self.assertEqual(rig.es.m17.chalCount[1], 0)

    def test_challenger_fast_one_bar(self):
        rig = Rig(make_ctx(inputs={"mode": "FAST"}))
        a = rig.liq(-1, 97.0)
        self.assertIs(rig.step().bestDn, a)
        b = rig.liq(-1, 99.0)
        out = rig.step()
        self.assertIs(out.bestDn, b)
        self.assertEqual(out.tgtChgWhy[-1], R.WHY_CHALLENGER)

    def test_challenger_reset_and_new_key(self):
        """DOL §8.3 rule 3: a different challenger key restarts the count at 1; no strict challenger -> 0."""
        rig = Rig(make_ctx())
        a = rig.liq(1, 103.0)
        rig.step()
        b = rig.liq(1, 101.0)
        self.assertEqual(rig.step().chalCount[1], 1)
        rig.drop(b)                                    # b leaves (not the incumbent: T unchanged)
        out = rig.step(m06ev=[ev(b, T.LiqState.REJECTED)])
        self.assertIs(out.bestUp, a)
        self.assertEqual(out.chalCount[1], 0)
        c = rig.liq(1, 102.0)
        self.assertEqual(rig.step().chalCount[1], 1)
        d = rig.liq(1, 101.5)                          # a nearer challenger: new key, count 1 again
        out = rig.step()
        self.assertEqual(out.chalCount[1], 1)
        self.assertIs(out.bestUp, a)
        out = rig.step()
        self.assertIs(out.bestUp, d)
        self.assertIsNot(out.bestUp, c)

    def test_equal_prior_is_no_challenge(self):
        """pPrior(c) must exceed pPrior(T) by more than 1e-6: an equal-distance candidate never replaces T."""
        rig = Rig(make_ctx(inputs={"mode": "FAST"}))
        a = rig.liq(1, 101.0, kind=T.KD_FVG_DN)
        rig.step()
        rig.liq(1, 101.0, kind=T.KD_BSL)               # same d, smaller key: rank 1 but not a challenger
        out = rig.step()
        self.assertIs(out.bestUp, a)
        self.assertEqual(out.ranks[1][1], a.key())
        self.assertEqual(out.chalCount[1], 0)

    def test_incumbent_death_lifecycle_immediate(self):
        """DOL §8.3 rule 1: a removed incumbent is replaced at once, the counter resets (X-WHY lifecycle)."""
        rig = Rig(make_ctx())
        a = rig.liq(1, 103.0)
        rig.step()
        b = rig.liq(1, 101.0)
        self.assertEqual(rig.step().chalCount[1], 1)
        rig.drop(a)
        out = rig.step(m06ev=[ev(a, T.LiqState.REJECTED)])
        self.assertIs(out.bestUp, b)
        self.assertEqual(out.tgtChgWhy[1], R.WHY_LIFECYCLE)
        self.assertTrue(out.newLead[1])
        self.assertEqual(out.chalCount[1], 0)

    def test_gap_through_incumbent(self):
        """A gap through T (M06 event 8 with the GAP flag, or 7b) replaces it on that bar."""
        rig = Rig(make_ctx())
        a = rig.liq(-1, 99.0)
        b = rig.liq(-1, 97.0)
        rig.step()
        rig.drop(a)
        out = rig.step(m06ev=[ev(a, T.LiqState.SWEPT, gap=True)])
        self.assertIs(out.bestDn, b)
        self.assertEqual(out.tgtChgWhy[-1], R.WHY_LIFECYCLE)

    def test_hole_segment_break(self):
        """ARCH §4.2 E3 / DOL AI-19: a HOLE invalidates the pool (13 events): both T vanish, cause lifecycle."""
        rig = Rig(make_ctx())
        xs = [rig.liq(1, 101.0), rig.liq(1, 102.0), rig.liq(-1, 99.0)]
        rig.step()
        evs = [ev(x, T.LiqState.INVALIDATED) for x in xs]
        rig.es.m04.lqPool.clear()
        out = rig.step(m06ev=evs)
        self.assertIsNone(out.bestUp)
        self.assertIsNone(out.bestDn)
        self.assertEqual(out.tgtChgWhy, {1: R.WHY_LIFECYCLE, -1: R.WHY_LIFECYCLE})
        self.assertEqual(out.newLead, {1: False, -1: False})
        self.assertEqual(out.leadSide, 0)

    def test_death_eject_trim_unexplained(self):
        """X-WHY causes: M04 13 = ejection, M04 14 = trim, no event = unexplained (counted)."""
        rig = Rig(make_ctx())
        a, b, c, d = rig.liq(1, 101.0), rig.liq(-1, 99.0), rig.liq(1, 102.0), rig.liq(-1, 98.0)
        rig.step()
        rig.drop(a)
        rig.drop(b)
        out = rig.step(m04ev=[ev(a, T.LiqState.INVALIDATED), ev(b, T.LiqState.EXPIRED)])
        self.assertEqual(out.tgtChgWhy, {1: R.WHY_EJECT, -1: R.WHY_TRIM})
        self.assertIs(out.bestUp, c)
        self.assertIs(out.bestDn, d)
        rig.drop(c)
        out = rig.step()
        self.assertEqual(out.tgtChgWhy[1], R.WHY_UNEXPLAINED)
        self.assertEqual(rig.es.m17.unexplained, 1)
        self.assertIsNone(out.bestUp)

    def test_retention_below_band(self):
        """DOL §8.3 rule 2 / AI-4 (AI-K1, AI-K2): a T below 0.25 ATR is retained, ranked first at p(0.25), and
        has no role-1 probe (DOL AI-5); a new selection would come from the band only."""
        rig = Rig(make_ctx())
        a = rig.liq(1, 100.5)                          # d 0.5 at A = 1
        b = rig.liq(1, 101.5)                          # d 1.5
        self.assertIs(rig.step(A=1.0).bestUp, a)
        out = rig.step(A=4.0)                          # d 0.125 and 0.375
        self.assertIs(out.bestUp, a)
        self.assertTrue(out.retained[1])
        self.assertEqual(out.ranks[1], [a.key(), b.key()])
        self.assertEqual(a.rank, 1)
        self.assertEqual(a.pPrior, R.f_pPrior(rig.ctx, 0.25, 0.0, 60)[0])
        self.assertEqual(out.chalCount[1], 0)
        self.assertIsNone(out.role1[1])
        self.assertIs(out.probeCands[(1, 1)], b)
        self.assertTrue(out.imminentUp)                # 0.125 <= 0.18
        self.assertEqual(out.leadSide, 1)

    def test_retention_above_band_and_band_exit(self):
        """Retained while d <= 6.6 (AI-K1); a challenger still takes over after 2 bars; beyond 6.6 = band exit."""
        rig = Rig(make_ctx())
        x = rig.liq(1, 105.0)
        self.assertIs(rig.step(A=1.0).bestUp, x)
        out = rig.step(A=0.8)                          # d 6.25
        self.assertIs(out.bestUp, x)
        self.assertTrue(out.retained[1])
        self.assertIsNone(out.role1[1])                # AI-K15: no role-1 probe outside the band
        out = rig.step(A=0.75)                         # d 6.667 > 6.6: not retained, no eligible left
        self.assertIsNone(out.bestUp)
        self.assertEqual(out.tgtChgWhy[1], R.WHY_BAND)
        self.assertFalse(out.newLead[1])
        rig2 = Rig(make_ctx())
        x = rig2.liq(1, 105.0)
        rig2.step(A=1.0)
        y = rig2.liq(1, 104.0)                         # d 5.0 at A = 0.8: eligible, prior above p(6)
        self.assertEqual(rig2.step(A=0.8).chalCount[1], 1)
        out = rig2.step(A=0.8)
        self.assertIs(out.bestUp, y)
        self.assertEqual(out.tgtChgWhy[1], R.WHY_CHALLENGER)

    def test_zero_distance_retained(self):
        """ARCH §20.2 R-16 (AI-K1): retained while 0 <= d <= 6.6, d = 0 included (a level at d = 0 is touched, not
        traded); d na is not retained (band death, code 5); a challenger still needs 2 bars at d = 0."""
        rig = Rig(make_ctx())
        a = rig.liq(1, 100.5, st=6)
        b = rig.liq(1, 102.0)
        rig.step()
        a.price = 100.0                                # d = 0 (a cropped zone edge or a close on the level)
        out = rig.step()
        self.assertIs(out.bestUp, a)
        self.assertEqual(out.tgtChgWhy[1], 0)
        self.assertTrue(out.retained[1])
        self.assertEqual(out.ranks[1], [a.key(), b.key()])
        self.assertIsNone(out.role1[1])                # outside [0.25, 6]: no role-1 probe (R-20)
        self.assertEqual(out.chalCount[1], 0)          # p(c) = p(2) < p(d~ 0.25): no challenge
        out = rig.step(A=NaN)                          # d na: not retained, no eligible candidate either
        self.assertIsNone(out.bestUp)
        self.assertEqual(out.tgtChgWhy[1], R.WHY_BAND)

    def test_rank1_export_and_f30b_replay(self):
        """ARCH §20.2 R-23 / MATH F-30b: the exported rank-1 key and pPrior per side, and T equal to
        ref_s10_prior.challenger_step (the pure function, written separately) on every engine bar of a random run
        with deaths, band exits, d = 0 closes and challengers, in both modes."""
        import random
        for mode, nch in (("BALANCED", 2), ("FAST", 1)):
            rnd = random.Random(7)
            rig = Rig(make_ctx(n=400, inputs={"mode": mode}))
            self.assertEqual(T.CHALLENGER_BARS[T.Mode(rig.ctx.mode)], nch)
            st = {1: (None, None, 0), -1: (None, None, 0)}         # (T key, kappa, ch) of the replay
            for i in range(400):
                for x in list(rig.es.m04.lqPool):
                    if rnd.random() < 0.05:
                        rig.drop(x)
                    elif rnd.random() < 0.05:
                        x.st = rnd.choice([3, 4, 6, 11, 8])
                for _ in range(rnd.choice([0, 1, 2])):
                    s = rnd.choice([1, -1])
                    rig.liq(s, 100.0 + s * rnd.choice([0.0, 0.25, 1.0, 2.5, 5.0, 6.5, 9.0, rnd.randint(0, 40) / 4]),
                            st=rnd.choice([3, 4, 6, 11]))
                pool = {x.key(): x for x in rig.es.m04.lqPool}
                pre = {k: int(x.st) for k, x in pool.items()}
                A = rnd.choice([1.0, 2.0, 0.5, 1.25])
                for x in pool.values():                           # a close on a level now and then (d = 0)
                    if rnd.random() < 0.02:
                        x.price = 100.0
                out = rig.step(A=A)
                for s in (1, -1):
                    kT, kap, ch = st[s]
                    inc = None
                    if kT is not None:
                        x = pool.get(kT)
                        d = abs(x.price - 100.0) / A if x is not None else NaN
                        inc = S10.Target(kT, x.pPrior if x is not None else NaN, d, pre.get(kT) if x else 13)
                    c = out.rank1Key[s]
                    cand = S10.Target(c, out.rank1P[s]) if c is not None else None
                    if c is not None:
                        self.assertEqual(out.rank1P[s], pool[c].pPrior)
                        self.assertEqual(out.ranks[s][0] if out.ranks[s][0] == c else c, c)
                    r = S10.challenger_step(inc, cand, kap, ch, nch, compare="raw")
                    got = R._key(out.bestUp if s == 1 else out.bestDn)
                    self.assertEqual(got, None if r.T is None else r.T.key, (mode, i, s))
                    self.assertEqual(out.chalCount[s], r.ch, (mode, i, s))
                    if r.why in (1, 5, 6):
                        self.assertEqual(out.tgtChgWhy[s], r.why, (mode, i, s))
                    st[s] = (got, r.chKey, r.ch)

    def test_only_eligible_become_new(self):
        """DOL §8.3 rule 4: after a death only an in-band candidate can be the new T."""
        rig = Rig(make_ctx())
        a = rig.liq(-1, 98.0)
        rig.liq(-1, 99.875)                            # d 0.125: live, below the band
        rig.liq(-1, 93.0)                              # d 7: beyond the band
        rig.step()
        rig.drop(a)
        out = rig.step(m06ev=[ev(a, T.LiqState.SWEPT)])
        self.assertIsNone(out.bestDn)
        self.assertEqual(out.ranks[-1], [])

    def test_lead_side(self):
        """F-31 / ARCH §8.3: the strictly larger prior by 1e-6 leads; equal priors -> no leading side (N10)."""
        rig = Rig(make_ctx())
        up = rig.liq(1, 101.0)
        dn = rig.liq(-1, 98.0)
        self.assertEqual(rig.step().leadSide, 1)
        dn.price = 99.0                                # both d 1
        self.assertEqual(rig.step().leadSide, 0)
        rig.drop(up)
        self.assertEqual(rig.step(m06ev=[ev(up, T.LiqState.SWEPT)]).leadSide, -1)
        rig.drop(dn)
        self.assertEqual(rig.step(m06ev=[ev(dn, T.LiqState.SWEPT)]).leadSide, 0)
        rig2 = Rig(make_ctx())
        u = rig2.liq(1, 100.25)
        rig2.liq(-1, 99.75)
        rig2.step(A=1.0)
        out = rig2.step(A=2.0)                         # retained T+ at 0.125 vs T- ... both below 0.25
        self.assertTrue(out.retained[1] and out.retained[-1])
        self.assertIs(out.bestUp, u)
        self.assertEqual(out.leadSide, 0)              # both priors at d~ = 0.25

    def test_approaching_derived_state(self):
        """ARCH §6.2 row 4 <-> 5, §8.3 (AI-K6): st 5 iff pPrior >= 0.5 (p0 at H = 60 crosses at 3.2654 ATR);
        no hysteresis; states 3 and 6 keep their state; RC_APPROACH / RC_IMMINENT are rewritten each bar."""
        rig = Rig(make_ctx())
        near = rig.liq(1, 103.25)                      # d 3.25: p0 0.501
        far = rig.liq(1, 103.5, st=5)                  # d 3.5: p0 0.481, back to 4
        touched = rig.liq(-1, 99.0, st=6)
        conf = rig.liq(-1, 98.0, st=3)
        out = rig.step()
        self.assertEqual((near.st, far.st, touched.st, conf.st), (5, 4, 6, 3))
        self.assertTrue(T.has_bit(near.rc, T.RC_APPROACH))
        self.assertFalse(T.has_bit(far.rc, T.RC_APPROACH))
        self.assertTrue(T.has_bit(touched.rc, T.RC_APPROACH))
        self.assertFalse(T.has_bit(conf.rc, T.RC_APPROACH))
        self.assertTrue(out.approachingUp)
        self.assertTrue(out.approachingDn)             # a Touched T is Approaching for M23's D check
        near.price = 103.5
        rig.step()
        self.assertEqual(near.st, 4)
        self.assertFalse(T.has_bit(near.rc, T.RC_APPROACH))
        # imminent: d <= 0.18 (ARCH §6.2), reason bit only
        rig2 = Rig(make_ctx())
        x = rig2.liq(1, 100.25)
        rig2.step(A=2.0)                               # d 0.125
        self.assertTrue(T.has_bit(x.rc, T.RC_IMMINENT))
        rig2.step(A=1.0)                               # d 0.25
        self.assertFalse(T.has_bit(x.rc, T.RC_IMMINENT))
        self.assertTrue(R._cmp(0.18, "<=", T.IMMINENT_ATR, "raw"))

    def test_approaching_fallback(self):
        """ARCH §8.3 / MATH AI-7 (AI-K7): d <= d_app only when pPrior is na; it never binds on an engine bar."""
        self.assertEqual(R.approaching(NaN, 1.0, 3.405), (True, True))
        self.assertEqual(R.approaching(NaN, NaN, 3.405), (False, True))
        self.assertEqual(R.approaching(0.5, 9.0, 3.405), (True, False))
        self.assertEqual(R.approaching(0.4999, 0.1, 3.405), (False, False))
        rig = Rig(make_ctx())
        x = rig.liq(1, 101.0, st=5)
        rig.step()
        out = rig.step(A=NaN)                          # A invalid: d na, pPrior na, fallback false
        self.assertTrue(math.isnan(x.dAtr) and math.isnan(x.pPrior))
        self.assertEqual(x.st, 4)
        self.assertIsNone(out.bestUp)
        self.assertEqual(out.tgtChgWhy[1], R.WHY_BAND)  # still live, not retained (na compare is false)
        self.assertEqual(rig.es.m17.fallbackBound, 0)

    def test_research_cell_on_bar_and_lvr_na(self):
        """The bar's cell and pPrior follow lvr (ARCH §8.2): NQ 5m RESEARCH with lvr, NONE when lvr is na."""
        rig = Rig(make_ctx(tf="5"))
        x = rig.liq(1, 102.0)
        out = rig.step(lvr=0.3)
        self.assertEqual(out.cell, int(T.PriorCell.RESEARCH))
        self.assertAlmostEqual(x.pPrior, 0.637, places=3)
        out = rig.step(lvr=NaN)
        self.assertEqual(out.cell, int(T.PriorCell.NONE))
        self.assertAlmostEqual(x.pPrior, p0(2.0, 60), places=6)
        out = rig.step(lvr=0.0, assetClass=int(T.AssetClass.OTHER))
        self.assertEqual(rig.es.m17.classMismatch, 1)

    def test_rc_bits_other_than_m17_untouched(self):
        """DOL §12.3 / ARCH §20.2 R-14: M17 clears and rewrites only its own dynamic bits (M05's REGION_MULTI and
        CONFLUENCE and the static bits stay)."""
        rig = Rig(make_ctx())
        x = rig.liq(1, 105.0)
        x.rc = (T.RC_SRC_SWING + T.RC_REGION_MULTI + T.RC_CONFLUENCE + T.RC_APPROACH + T.RC_IMMINENT
                + T.RC_PRIOR_SWEEP + T.RC_ROUTE_FVG + T.RC_ROUTE_POOL + T.RC_ROUTE_RANGE + T.RC_ROUTE_PROT
                + T.RC_FRESH)
        rig.step()
        self.assertEqual(x.rc, T.RC_SRC_SWING + T.RC_REGION_MULTI + T.RC_CONFLUENCE)

    def test_rc_fresh(self):
        """ARCH §20.2 R-14 (AI-K19; rulings follow-up 2026-12-10): RC_FRESH when confT lies in the current or the
        previous trading day of M12's tdIdx (no template: the UTC date), cleared and rewritten every engine bar."""
        rig = Rig(make_ctx(n=12))
        x = rig.liq(1, 105.0)                                     # confT = T0 + 1
        D = T.trading_day_index(x.confT, None)
        for td, want in ((D, True), (D + 1, True), (D + 2, False), (D - 1, True)):
            rig.step(m12=T.M12Out(tdIdx=td, tdTpl=None))
            self.assertEqual(T.has_bit(x.rc, T.RC_FRESH), want, f"tdIdx {td} vs confT day {D}")
        # CME rule: the 18:00 ET reopen starts the next trading day, Friday precedes Monday
        fri = 1_733_497_200_000                                   # 2024-12-06 10:00 America/New_York (Friday)
        mon = fri + 3 * 86_400_000                                # Monday 10:00
        x.confT = fri
        rig.step(m12=T.M12Out(tdIdx=T.trading_day_index(mon, "CME"), tdTpl="CME"))
        self.assertTrue(T.has_bit(x.rc, T.RC_FRESH))
        rig.step(m12=T.M12Out(tdIdx=T.trading_day_index(mon + 86_400_000, "CME"), tdTpl="CME"))
        self.assertFalse(T.has_bit(x.rc, T.RC_FRESH))
        # no M12 output (a unit fixture): the bit stays unset and the bar is counted; an M12Out without tdIdx raises
        x.confT = T0 + 1
        rig.step(m12=T.M12Out(tdIdx=D, tdTpl=None))
        self.assertTrue(T.has_bit(x.rc, T.RC_FRESH))
        n0 = rig.es.m17.freshNoM12
        rig.step()
        self.assertFalse(T.has_bit(x.rc, T.RC_FRESH))
        self.assertEqual(rig.es.m17.freshNoM12, n0 + 1)
        with self.assertRaises(NotImplementedError):
            rig.step(m12=T.M12Out())

    def test_rc_fresh_roll_instant(self):
        """ARCH §20.2 R-84: RC_FRESH iff tdIdx(confT - 1 ms) >= tdIdx - 1. A crypto level confirmed by the 23:00 UTC
        bar (confT = 00:00 UTC of the next date) belongs to the ending date: fresh on the next date, stale on the
        one after (the instant reading kept it fresh one extra day). The same at the CME 18:00 ET roll."""
        self.assertIs(R.fresh(None, 0, None), False)
        day = 86_400_000
        conf = 1_733_529_600_000                                  # 2024-12-07 00:00 UTC (close of the 23:00 bar)
        d_end = T.trading_day_index(conf - 1, None)               # 2024-12-06
        self.assertEqual(T.trading_day_index(conf, None) - d_end, 1)
        self.assertTrue(R.fresh(conf, d_end + 1, None))           # 2024-12-07: previous day
        self.assertFalse(R.fresh(conf, d_end + 2, None))          # 2024-12-08: two days later (instant reading: fresh)
        roll = 1_733_526_000_000                                  # 2024-12-06 18:00 America/New_York (Friday)
        d_fri = T.trading_day_index(roll - 1, "CME")              # Friday's trading day
        self.assertEqual(T.trading_day_index(roll, "CME"), d_fri + 1)
        self.assertTrue(R.fresh(roll, d_fri + 1, "CME"))
        self.assertFalse(R.fresh(roll, d_fri + 2, "CME"))

    def test_rc_prior_sweep(self):
        """ARCH §20.2 R-14 (AI-K25): a same-side 7b or 8 event of any object in the last 24 engine bars (bar t
        included) sets RC_PRIOR_SWEEP on that side's pool objects; other events and the other side do not."""
        rig = Rig(make_ctx(n=40))
        up, dn = rig.liq(1, 102.0), rig.liq(-1, 98.0)
        gone = (T.KD_BSL, 1, T0)                       # a swept object no longer in the pool ("any object")
        out = rig.step(m06ev=[T.LifeEvent(key=gone, side=-1, fromSt=4, toSt=6)])
        self.assertEqual(out.priorSweep, {1: False, -1: False})
        out = rig.step(m06ev=[T.LifeEvent(key=gone, side=1, fromSt=4, toSt=int(T.LiqState.SWEPT))])
        self.assertTrue(out.priorSweep[1] and T.has_bit(up.rc, T.RC_PRIOR_SWEEP))
        self.assertFalse(out.priorSweep[-1] or T.has_bit(dn.rc, T.RC_PRIOR_SWEEP))
        for _ in range(23):                            # engine bars 2..24 after the sweep bar: 24 bars in all
            out = rig.step()
            self.assertTrue(T.has_bit(up.rc, T.RC_PRIOR_SWEEP))
        out = rig.step()                               # the 25th engine bar: out of the window
        self.assertFalse(out.priorSweep[1] or T.has_bit(up.rc, T.RC_PRIOR_SWEEP))
        out = rig.step(m06ev=[T.LifeEvent(key=dn.key(), side=-1, fromSt=4, toSt=int(T.LiqState.REJECTED))])
        self.assertTrue(out.priorSweep[-1] and T.has_bit(dn.rc, T.RC_PRIOR_SWEEP))

    def test_rc_route_on_t_only(self):
        """ARCH §20.2 R-14 / DOL §7.3 (AI-K26): on T only, counts inside the open route (C, P_T): live opposing FVGs
        by near edge, live same-side point candidates (also below 0.25 ATR), live range edges, M03's protected
        reference. Close 100, A = 2."""
        rig = Rig(make_ctx())
        tu = rig.liq(1, 103.0)                         # d 1.5: T+
        td = rig.liq(-1, 97.0)                         # d 1.5: T-
        rig.liq(1, 100.25, kind=T.KD_FVG_DN)           # bearish FVG near edge, d 0.125 (live, not eligible): FVG
        rig.liq(1, 100.25, st=6)                       # same-side point level, d 0.125: POOL
        rig.liq(1, 100.25, kind=T.KD_RNG_H)            # range edge (a point kind too): RANGE and POOL
        rig.liq(1, 100.25, st=3, kind=T.KD_FVG_DN)     # not live: not counted
        rig.liq(1, 104.0, kind=T.KD_FVG_DN)            # beyond T: not counted
        rig.liq(-1, 99.75, kind=T.KD_FVG_UP)           # bullish FVG below, d 0.125: FVG for T- only
        m03 = T.M03Out(protH=101.0, protL=103.5)       # protL outside T-'s route
        out = rig.step(A=2.0, m03=m03)
        self.assertIs(out.bestUp, tu)
        self.assertIs(out.bestDn, td)
        self.assertEqual(out.route[1], (1, 2, 1, True))
        self.assertEqual(out.route[-1], (1, 0, 0, False))
        for b in (T.RC_ROUTE_FVG, T.RC_ROUTE_POOL, T.RC_ROUTE_RANGE, T.RC_ROUTE_PROT):
            self.assertTrue(T.has_bit(tu.rc, b))
        self.assertTrue(T.has_bit(td.rc, T.RC_ROUTE_FVG))
        self.assertFalse(any(T.has_bit(td.rc, b) for b in (T.RC_ROUTE_POOL, T.RC_ROUTE_RANGE, T.RC_ROUTE_PROT)))
        route_bits = T.RC_ROUTE_FVG + T.RC_ROUTE_POOL + T.RC_ROUTE_RANGE + T.RC_ROUTE_PROT
        for x in rig.es.m04.lqPool:
            if x is not tu and x is not td:
                self.assertEqual(x.rc & route_bits, 0)
        out = rig.step(A=2.0)                          # no M03 output, same pool: PROT off, the rest unchanged
        self.assertEqual(out.route[1], (1, 2, 1, False))
        self.assertFalse(T.has_bit(tu.rc, T.RC_ROUTE_PROT))
        self.assertEqual(R.route_counts(tu, 103.0, rig.es.m04.lqPool, None), (0, 0, 0, False))   # empty route


# =====================================================================================================================
# Probes, p_disp, the Draw Score ring, Classic, geometry (ARCH §8.4, §8.5, §10.2, §10.3, §13.2)
# =====================================================================================================================


class TestOutputs(unittest.TestCase):
    def test_probe_candidates(self):
        """ARCH §10.2 / DOL §10.3 (AI-K16): nearest eligible per (side, bucket); T itself in T's bucket."""
        rig = Rig(make_ctx())
        t = rig.liq(1, 101.5)                          # d 1.5, bucket 3
        rig.step()
        b1 = rig.liq(1, 100.5)                         # 0.5, bucket 1
        b2 = rig.liq(1, 100.75)                        # 0.75, bucket 2 (left edge inclusive)
        rig.liq(1, 101.0)                              # 1.0, bucket 2, farther
        rig.liq(1, 101.25)                             # 1.25, bucket 3, nearer than T
        dn = rig.liq(-1, 94.0)                         # 6.0, bucket 7 (right edge inclusive)
        out = rig.step()
        self.assertIs(out.bestUp, t)                   # challenger period (BALANCED, 1 bar)
        self.assertIs(out.probeCands[(1, 1)], b1)
        self.assertIs(out.probeCands[(1, 2)], b2)
        self.assertIs(out.probeCands[(1, 3)], t)
        self.assertEqual(out.role1[1], t.key())
        self.assertIs(out.probeCands[(-1, 7)], dn)
        self.assertEqual(out.role1[-1], dn.key())
        self.assertEqual(len(out.probeCands), 4)
        self.assertEqual(set(out.pDispByKey), {x.key() for x in out.probeCands.values()})

    def test_p_disp(self):
        """ARCH §10.3 (AI-K17): clamp(pPrior + shift_{b(d~)}, 0.01, 0.99), shift from M21 for O5."""
        seen = []

        def shift(es, outcome, b):
            seen.append((outcome, b))
            return 0.01 * b

        rig = Rig(make_ctx(shift=shift))
        x = rig.liq(1, 102.0)                          # d 2: bucket 4 [1.75, 2.5)
        out = rig.step()
        self.assertAlmostEqual(out.pDispUp, x.pPrior + 0.04, places=15)
        self.assertIn((int(T.Outcome.O5), 4), seen)
        rig = Rig(make_ctx(shift=lambda es, o, b: 0.5))
        rig.liq(1, 100.5)
        self.assertEqual(rig.step().pDispUp, 0.99)
        rig = Rig(make_ctx(shift=lambda es, o, b: -2.0))
        rig.liq(-1, 99.0)
        self.assertEqual(rig.step().pDispDn, 0.01)
        rig = Rig(make_ctx(with_m21=False))
        rig.liq(1, 101.0)
        with self.assertRaises(NotImplementedError):
            rig.step()

    def test_ds_ring_flow(self):
        """ARCH §8.4: pushed only when warm; 2 values per bar; "DS -" until 100; 500-bar window; ties counted."""
        ctx = make_ctx(n=700, scenario={"m17_verify_ds": True})
        rig = Rig(ctx)
        rig.liq(1, 101.0)                              # eta of d 1 (larger)
        dn = rig.liq(-1, 98.0)                         # eta of d 2
        for _ in range(3):
            out = rig.step(warm=False)
            self.assertEqual(out.ringN, 0)
            self.assertIsNone(out.dsUp)
        for k in range(1, 50):
            out = rig.step(warm=True)
            self.assertEqual(out.ringN, 2 * k)
            self.assertIsNone(out.dsUp)
        out = rig.step(warm=True)
        self.assertEqual(out.ringN, 100)
        self.assertEqual((out.dsUp, out.dsDn), (100, 50))
        for _ in range(470):
            out = rig.step(warm=True)
        self.assertEqual(out.ringN, 1000)              # 2 x 500 bars
        self.assertEqual((out.dsUp, out.dsDn), (100, 50))
        rig.drop(dn)
        out = rig.step(warm=True, m06ev=[ev(dn, T.LiqState.SWEPT)])
        self.assertIsNone(out.dsDn)
        self.assertEqual(out.ringN, 999)               # one side empty: one value in, two out
        self.assertEqual(rig.es.m17.dsVerifyMismatch, 0)
        self.assertEqual(len(rig.es.m17.dsRing), 500)

    def test_ds_ring_windows(self):
        """AI-K8: bar_index window (default) vs the last 500 engine bars, after a gap of skipped engine bars."""
        res = {}
        for w in ("bars", "engine"):
            rig = Rig(make_ctx(n=1400, scenario={"m17_ring_window": w}))
            rig.liq(1, 101.0)
            rig.liq(-1, 98.0)
            for i in range(100):
                rig.step(warm=True, i=i)
            out = rig.step(warm=True, i=700)           # 600 bars without an engine run
            res[w] = out.ringN
        self.assertEqual(res, {"bars": 2, "engine": 202})

    def test_ds_matches_s10_bruteforce(self):
        """S10 acceptance: DS equals a brute-force count over the ring on every bar (ties included), here against
        ref_s10_prior.draw_score_bruteforce on a varying RESEARCH stream with exact repeats."""
        n = 760
        ctx = make_ctx(n=n, tf="5", scenario={"m17_verify_ds": True})
        rig = Rig(ctx)
        up = rig.liq(1, 101.0)
        dn = rig.liq(-1, 98.5)
        eu, ed, warm, du, dd = [], [], [], [], []
        for i in range(n):
            A = 0.5 + 0.25 * (i % 13)                  # exact repeats -> exact ties in the ring
            lvr = 0.05 * ((i % 7) - 3)
            if i == 400:
                rig.drop(dn)
                o = rig.step(A=A, lvr=lvr, warm=i >= 150, m06ev=[ev(dn, T.LiqState.SWEPT)])
            elif i == 430:
                dn = rig.liq(-1, 98.75)
                o = rig.step(A=A, lvr=lvr, warm=i >= 150)
            else:
                o = rig.step(A=A, lvr=lvr, warm=i >= 150)
            eu.append(o.etaStarUp)
            ed.append(o.etaStarDn)
            warm.append(i >= 150)
            du.append(NaN if o.dsUp is None else o.dsUp)
            dd.append(NaN if o.dsDn is None else o.dsDn)
        bf = S10.draw_score_bruteforce(eu, ed, warm, [True] * n)
        np.testing.assert_array_equal(np.asarray(du), bf["ds_up"])
        np.testing.assert_array_equal(np.asarray(dd), bf["ds_dn"])
        self.assertGreater(bf["diag"]["exact_tie_bars"], 0)
        self.assertEqual(rig.es.m17.dsVerifyMismatch, 0)
        mi = S10.draw_score_mirror(eu, ed, warm, [True] * n)
        np.testing.assert_array_equal(np.asarray(du), mi["ds_up"])

    def test_classic_side_challenger(self):
        """ARCH §13.2 / DOL §8.4 (AI-K22), the R-19 side hold that R-142 superseded and VP RT-21 compares (scenario
        "m17_hold" = "r19"): 2-bar side challenger in any mode; kept with no leading side while its T lives; immediate
        when nothing is shown."""
        rig = Rig(make_ctx(inputs={"mode": "FAST"}, scenario={"m17_hold": "r19"}))
        up = rig.liq(1, 101.0)
        dn = rig.liq(-1, 98.0)
        out = rig.step()
        self.assertEqual((out.leadSide, out.classicSide), (1, 1))
        self.assertIs(out.classicTarget, up)
        dn.price = 99.5                                # T- nearer: lead -1
        out = rig.step()
        self.assertEqual((out.leadSide, out.classicSide), (-1, 1))
        out = rig.step()
        self.assertEqual((out.leadSide, out.classicSide), (-1, -1))
        self.assertEqual(rig.es.m17.classicKey, dn.key())
        up.price = 100.5                               # equal priors: no leading side, keep -1
        out = rig.step()
        self.assertEqual((out.leadSide, out.classicSide), (0, -1))
        rig.drop(dn)
        out = rig.step(m06ev=[ev(dn, T.LiqState.SWEPT)])    # shown side lost its T: the leading side at once
        self.assertEqual((out.leadSide, out.classicSide), (1, 1))
        rig.drop(up)
        out = rig.step(m06ev=[ev(up, T.LiqState.SWEPT)])
        self.assertEqual((out.leadSide, out.classicSide), (0, 0))
        self.assertIsNone(out.classicTarget)

    def test_geometry_display_gated(self):
        """ARCH §4.2 E10, §8.5: geom only in Detailed/Debug; the race only on the last confirmed bar; P_up of
        decided races only in Debug; ETA50 on every engine bar (AI-K13)."""
        for display in ("Clean", "Detailed", "Debug"):
            rig = Rig(make_ctx(n=3, inputs={"display": display}))
            rig.liq(1, 101.0)
            rig.liq(-1, 98.0)
            o0 = rig.step()
            o1 = rig.step()
            o2 = rig.step()                            # bar 2 = the last bar (confirmed)
            self.assertEqual((o0.etaUp, o0.etaDn), (10, 40))   # d 1 -> 10, d 2 -> 40 (5.627 d^2 = 22.5)
            if display == "Clean":
                self.assertIsNone(o2.geom)
                continue
            self.assertEqual((o1.geom.etaUp, o1.geom.etaDn), (10, 40))
            self.assertTrue(math.isnan(o1.geom.ftUp))
            tri = S10.race_triple(1.0, 2.0, 60)
            self.assertEqual((o2.geom.ftUp, o2.geom.ftDn, o2.geom.ftNeither), (tri["up"], tri["dn"], tri["neither"]))
            if display == "Debug":
                self.assertAlmostEqual(o2.geom.pUpDecided, tri["up"] / (tri["up"] + tri["dn"]), places=15)
            else:
                self.assertTrue(math.isnan(o2.geom.pUpDecided))

    def test_geometry_last_confirmed_history(self):
        """The last confirmed bar before an unconfirmed real-time bar carries the race (AI-K14)."""
        candles_ctx = make_ctx(n=3, inputs={"display": "Detailed"})
        candles_ctx.confirmed[-1] = False
        rig = Rig(candles_ctx)
        rig.liq(1, 101.0)
        rig.liq(-1, 98.0)
        rig.step()
        o1 = rig.step()
        self.assertFalse(math.isnan(o1.geom.ftUp))

    def test_api_and_options(self):
        """M21's read API resolves to this module (sutr_engine.PROVIDERS['M21'] f_pPrior); bad options raise."""
        ctx = make_ctx()
        self.assertIs(ctx.api("M21", "f_pPrior"), R.f_pPrior)
        self.assertIsInstance(R.init_m17(ctx), T.M17State)
        with self.assertRaises(ValueError):
            R.init_m17(make_ctx(scenario={"m17_compare": "bogus"}))
        self.assertFalse(R._cmp(0.2499999999996, ">=", 0.25, "raw"))
        self.assertTrue(R._cmp(0.2499999999996, ">=", 0.25, "tv9"))
        self.assertFalse(R._cmp(NaN, "<=", 1.0, "raw"))


if __name__ == "__main__":
    unittest.main()
