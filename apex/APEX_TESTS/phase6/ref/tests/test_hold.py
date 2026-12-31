"""Tests of the shown-target hold in SUT-R: ARCH §20.2 R-142 (hold), R-144 (one hit rule, dolHit), R-146 (Draw Score of
the shown target), R-147 (outcome line), R-148 / R-150 (export) and VALIDATION_PLAN DEV-74's "SUT-R implements" check on a
small synthetic walk (the full proof is hold_proof.py).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_hold.py -v

Pools are hand-made (close 100, A = 1, NQ's 0.25 tick); the walk is generated. No market data is read.
"""
import json
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
P6TOOLS = os.path.normpath(os.path.join(REF, "..", "tools"))
CONTRACTS = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "stress", "contracts"))
for _p in (P6TOOLS, HERE, REF):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hold_proof as HP  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_hold as HX  # noqa: E402
import sutr_liquidity as L  # noqa: E402
import sutr_ranking as R  # noqa: E402
import sutr_types as T  # noqa: E402
import sutr_visual as V  # noqa: E402
from test_ranking import Rig, ev, make_ctx  # noqa: E402


class HRig(Rig):
    """Rig with a bar range: step(hi=, lo=) sets the bar's high / low before M17 runs."""

    def step(self, hi=100.0, lo=100.0, **kw):
        i = kw.get("i")
        i = self.i if i is None else i
        self.ctx.high[i], self.ctx.low[i] = hi, lo
        self.ctx.series["high"][i], self.ctx.series["low"][i] = hi, lo
        return super().step(**kw)


def rig(mode="BALANCED", n=40, **sc):
    ctx = make_ctx(n=n, inputs={"mode": mode}, scenario=sc)
    if "high" not in ctx.series:
        ctx.series["high"], ctx.series["low"] = ctx.high, ctx.low
    return HRig(ctx)


class TestHoldSteps(unittest.TestCase):
    def test_start_uses_f31_then_first_cause(self):
        g = rig()
        a, b = g.liq(1, 103.0), g.liq(-1, 98.0)
        h = g.step().hold
        self.assertIs(h.target, b)                              # d 2 beats d 3 on the prior
        self.assertEqual((h.why, h.side, h.hCh, h.startB, h.prevKey), (R.DW_FIRST, -1, 0, 0, None))
        self.assertEqual(h.dolP1, 98.0)
        self.assertIsNot(h.target, a)

    def test_start_tie_goes_to_buy_side(self):
        g = rig()
        a, _ = g.liq(1, 102.0), g.liq(-1, 98.0)
        self.assertIs(g.step().hold.target, a)                  # equal priors, equal d: +1

    def test_nothing_to_show(self):
        g = rig()
        g.liq(1, 107.0)
        o = g.step()
        self.assertEqual((o.hold.target, o.hold.side, o.classicSide, o.hold.why), (None, 0, 0, R.DW_NONE))
        self.assertTrue(math.isnan(o.hold.dolP1))

    def test_equality_is_not_a_hit_one_tick_is(self):
        for side, p, eq, hit in ((1, 102.0, {"hi": 102.0}, {"hi": 102.25}), (-1, 98.0, {"lo": 98.0}, {"lo": 97.75})):
            g = rig()
            x = g.liq(side, p)
            g.step()
            h = g.step(**eq).hold
            self.assertFalse(h.reached)
            self.assertIs(h.target, x)
            h = g.step(**hit).hold
            self.assertTrue(h.reached)
            self.assertEqual((h.why, h.hitKey, h.target), (R.DW_REACHED, x.key(), None))

    def test_zone_is_reached_at_its_near_edge_and_never_shown_again(self):
        g = rig()
        z = g.liq(1, 102.0, kind=T.KD_FVG_DN)
        g.step()
        g.step()
        # one tick into the zone; M06 has already cropped it (Z4) at E3 of the same bar: the test reads dolP1 of t-1
        z.price = 102.25
        h = g.step(hi=102.25).hold
        self.assertTrue(h.reached)
        self.assertEqual((h.prevP1, h.hitKey), (102.0, z.key()))
        self.assertIsNone(h.target)                             # still live and T of its side, but flagged (R-144)
        for _ in range(3):
            o = g.step()
            self.assertIs(o.bestUp, z)
            self.assertIsNone(o.hold.target)
            self.assertFalse(o.hold.reached)
        self.assertEqual(o.hold.hitN, 1)

    def test_moved_edge_is_first_tested_on_the_next_bar(self):
        g = rig()
        z = g.liq(1, 102.0, kind=T.KD_FVG_DN)
        g.step()
        z.price = 101.0                                        # moved at E3 of t (hypothetical); P for t is still 102
        self.assertFalse(g.step(hi=101.5).hold.reached)
        self.assertTrue(g.step(hi=101.5).hold.reached)

    def test_hit_on_a_skipped_bar_counts(self):
        g = rig()
        g.liq(1, 102.0)
        g.step()
        g.ctx.high[1] = 103.0                                  # bar 1 is no engine bar; the window of step 1 covers it
        self.assertTrue(g.step(i=2).hold.reached)

    def test_flagged_t_hands_over_to_the_next_object(self):
        g = rig()
        z = g.liq(1, 101.0, kind=T.KD_FVG_DN)
        y = g.liq(1, 104.0)
        self.assertIs(g.step().hold.target, z)
        h = g.step(hi=101.25).hold
        self.assertTrue(h.reached)
        self.assertIs(h.cand[1], y)
        self.assertIs(h.target, y)                              # same bar: step 4 runs after step 1
        self.assertEqual(h.eligN[1], 2)                         # DEV-76: the eligible set, flagged or not
        self.assertEqual([k for k, _ in h.elig[1]], [z.key(), y.key()])
        self.assertIs(h.rank1[1], z)                            # R-150: F-30b's c, flagged or not

    def test_flagged_object_is_no_rival(self):
        g = rig()
        z = g.liq(1, 101.0, kind=T.KD_FVG_DN)
        y = g.liq(1, 104.0)
        g.step()
        g.step(hi=101.25)
        for _ in range(5):
            h = g.step().hold
            self.assertIs(h.target, y)
            self.assertIsNone(h.rival)
        self.assertIs(g.es.m17.bestUp, z)

    def test_removed_and_reasons(self):
        for kw, want in (({}, R.RM_INVALID), ({"st": T.LiqState.INVALIDATED}, R.RM_CROWDED)):
            g = rig()
            x = g.liq(1, 102.0)
            y = g.liq(-1, 95.0)
            g.step()
            g.drop(x)
            e = [ev(x, kw["st"])] if kw else []
            h = g.step(m04ev=e).hold
            self.assertEqual((h.why, h.reason), (R.DW_REMOVED, want))
            self.assertIs(h.target, y)
        g = rig()
        x = g.liq(1, 102.0)
        g.step()
        g.drop(x)
        e = ev(x, T.LiqState.INVALIDATED)
        e.rule = "HOLE"
        self.assertEqual(g.step(m06ev=[e]).hold.reason, R.RM_GAP)

    def test_left_the_band(self):
        g = rig()
        x = g.liq(1, 106.0)
        self.assertIs(g.step().hold.target, x)
        self.assertIs(g.step(A=6.0 / 6.6).hold.target, x)       # d = 6.6 is retained
        h = g.step(A=6.0 / 6.7).hold
        self.assertEqual((h.why, h.target), (R.DW_BAND, None))

    def test_below_the_band_is_retained(self):
        g = rig()
        x = g.liq(1, 101.0)
        g.step()
        h = g.step(A=8.0).hold                                 # d = 0.125 < 0.25
        self.assertIs(h.target, x)

    def test_reach_goes_before_removal(self):
        g = rig()
        x = g.liq(1, 102.0)
        g.step()
        g.drop(x)
        self.assertEqual(g.step(hi=103.0).hold.why, R.DW_REACHED)


class TestRival(unittest.TestCase):
    def pair(self, mode, d_held, d_rival):
        g = rig(mode)
        x = g.liq(1, 100.0 + d_held)
        g.step()
        y = g.liq(-1, 100.0 - d_rival)
        return g, x, y

    def test_margin_and_n_ch(self):
        for mode, n in (("BALANCED", 2), ("FAST", 1)):
            g, x, y = self.pair(mode, 5.0, 0.5)
            for k in range(1, n):
                h = g.step().hold
                self.assertEqual((h.target, h.hCh), (x, k))
                self.assertIs(h.rival, y)
            h = g.step().hold
            self.assertGreaterEqual(y.pPrior - x.pPrior, 0.20)
            self.assertEqual((h.target, h.why, h.hCh), (y, R.DW_REPLACED, 0))
            self.assertTrue(h.changed)

    def test_lock_never_replaces(self):
        """R-169 (f): in LOCK no rival replaces the shown target and hCh counts on; outcome, removal and band as before."""
        g, x, y = self.pair("LOCK", 5.0, 0.5)
        for k in range(1, 12):
            h = g.step().hold
            self.assertGreaterEqual(y.pPrior - x.pPrior, 0.20)
            self.assertEqual((h.target, h.hCh, h.changed), (x, k, False))
            self.assertIs(h.rival, y)
        h = g.step(hi=105.25).hold                             # one tick beyond the target: reached, then the rival starts
        self.assertEqual((h.reached, h.why, h.target, h.hCh), (True, R.DW_REACHED, y, 0))
        g, x, y = self.pair("LOCK", 5.0, 0.5)
        g.step()
        g.drop(x)
        self.assertEqual((g.step().hold.why, g.es.m17.hold.target), (R.DW_REMOVED, y))
        g, x, y = self.pair("LOCK", 5.0, 0.5)
        g.step()
        x.price = 106.7
        self.assertEqual((g.step().hold.why, g.es.m17.hold.target), (R.DW_BAND, y))
        self.assertEqual(T.CHALLENGER_BARS[T.Mode.LOCK], 2)

    def test_under_the_margin_never_replaces(self):
        g, x, y = self.pair("BALANCED", 2.0, 1.5)
        for _ in range(10):
            h = g.step().hold
            self.assertLess(y.pPrior - x.pPrior, 0.20)
            self.assertGreater(y.pPrior, x.pPrior)
            self.assertEqual((h.target, h.hCh), (x, 0))

    def test_same_side_t_is_a_rival(self):
        g = rig("FAST")
        x = g.liq(1, 105.0)
        g.step()
        y = g.liq(1, 100.5)
        o = g.step()
        self.assertIs(o.bestUp, y)
        self.assertIs(o.hold.target, y)

    def test_count_resets_when_the_lead_is_lost(self):
        g, x, y = self.pair("BALANCED", 5.0, 0.5)
        self.assertEqual(g.step().hold.hCh, 1)
        y.price = 96.0
        self.assertEqual(g.step().hold.hCh, 0)
        y.price = 99.5
        h = g.step().hold
        self.assertEqual((h.hCh, h.target), (1, x))

    def test_count_goes_on_when_the_rival_changes(self):
        """R-142 step 3 counts bars on which the rival condition holds, not bars of one rival (PC-HOLD4)."""
        g, x, y = self.pair("BALANCED", 5.0, 0.5)
        self.assertEqual(g.step().hold.hCh, 1)
        g.drop(y)
        z = g.liq(-1, 99.25)
        h = g.step().hold
        self.assertEqual((h.target, h.why), (z, R.DW_REPLACED))

    def test_boundary_uses_nine_digits(self):
        """tv9: a lead of 0.20 less one float dust counts; raw: it does not (R-72)."""
        self.assertEqual(R.HOLD_DELTA, 0.20)
        a, b = 0.5, 0.7 - 1e-12
        self.assertTrue(R._cmp(b, ">=", a + R.HOLD_DELTA, "tv9"))
        self.assertFalse(R._cmp(b, ">=", a + R.HOLD_DELTA, "raw"))


class TestAround(unittest.TestCase):
    def test_r19_option(self):
        """VP RT-21: the superseded side hold stays reachable, and is replayed beside R-142."""
        g, h = rig("FAST", m17_hold="r19"), rig("FAST")
        for q in (g, h):
            q.liq(1, 103.0)
            q.liq(-1, 98.0)
        for _ in range(6):
            a, b = g.step(), h.step()
            self.assertIsNone(a.hold)
            self.assertEqual(a.classicSide, a.r19Side)
            self.assertEqual(a.r19Side, b.r19Side)
            self.assertIs(a.classicTarget, a.bestUp if a.classicSide > 0 else a.bestDn)
        with self.assertRaises(ValueError):
            rig(m17_hold="r20").step()

    def test_shown_target_is_protected_from_the_trim(self):
        g = rig()
        x = g.liq(1, 105.0)
        g.step()
        y = g.liq(1, 104.0)                                    # T may move to y; x stays shown
        g.step()
        g.step()
        self.assertIs(g.es.m17.hold.target, x)
        keys = L._incumbents(g.es)
        self.assertIn(x.key(), keys)
        self.assertIn(g.es.m17.bestUp.key(), keys)
        self.assertIs(g.es.m17.bestUp, y)

    def test_draw_score_of_the_shown_target(self):
        g = rig(n=120)
        x = g.liq(1, 105.0)
        for _ in range(R.DS_MIN_VALUES):
            g.step(warm=True)
        y = g.liq(1, 104.0)
        for _ in range(3):
            o = g.step(warm=True)
        self.assertIs(o.hold.target, x)
        self.assertIs(o.bestUp, y)
        self.assertEqual(o.etaStarShown, R.eta_star(g.ctx, x.dAtr, 0.0, g.ctx.H))
        self.assertNotEqual(o.etaStarShown, o.etaStarUp)

    def test_outcome_texts(self):
        def f(why, reason=0):                  # one text for both looks (R-153)
            return V._outcome_text({"why": why, "reason": reason, "name": "PDH"})
        self.assertEqual(f(R.DW_REACHED), "previous: PDH reached ✓ [L1]")
        self.assertEqual(f(R.DW_REMOVED, R.RM_GAP), "previous: PDH dropped (data gap) [L1]")
        self.assertEqual(f(R.DW_REMOVED, R.RM_CROWDED), "previous: PDH dropped (too many levels nearby) [L1]")
        self.assertEqual(f(R.DW_REMOVED, R.RM_INVALID), "previous: PDH dropped (no longer valid) [L1]")
        self.assertEqual(f(R.DW_BAND), "previous: PDH dropped (now too far away) [L1]")
        self.assertEqual(f(R.DW_REPLACED), "previous: PDH dropped, this target is much nearer [L1]")
        self.assertEqual(f(R.DW_FIRST), "")


class TestExportAndReplay(unittest.TestCase):
    """The R-148 export of one engine run (synthetic walk seed 1, 1,500 5m bars, FAST and BALANCED)."""

    @classmethod
    def setUpClass(cls):
        cls.rows = HP.nq_walk(1500, 1)
        cls.out = {m: HP.run(cls.rows, m) for m in ("BALANCED", "FAST")}
        cls.dir = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def ev(self, out, mode):
        return HP.evaluate(out, self.rows, mode, os.path.join(self.dir.name, "r.json"))

    def test_replay_agrees_on_every_engine_bar(self):
        for m, out in self.out.items():
            rep, cz, _ = self.ev(out, m)
            self.assertEqual((rep["verdict"], cz["verdict"]), ("PASS", "PASS"), (m, rep["rows"][:3]))
            self.assertGreater(rep["changes"], 50)
            self.assertEqual(rep["engine_bars"], out["meta"]["engineBars"])

    def test_planted_constant_and_prior_fail(self):
        for name in ("nhold+1", "prior-of-T"):
            out = HP.run(self.rows, "BALANCED", providers={"sutr_ranking": HP.planted(name)})
            self.assertEqual(self.ev(out, "BALANCED")[0]["verdict"], "FAIL", name)

    def test_every_planted_anchor_occurs_once(self):
        for name in HP.CONTROLS:
            HP.planted(name)

    def test_dol_side_is_the_hold_and_class9_is_its_reach(self):
        for m, out in self.out.items():
            r = out["records"]
            self.assertEqual(r["czSide"], r["dolSide"], m)
            reached = [w == R.DW_REACHED and c for w, c in zip(r["dolWhy"], self.changed(r))]
            fired = [bool(x) for x in r["class9"]]
            self.assertTrue(all(reached[i] for i, f in enumerate(fired) if f), m)
            self.assertGreater(sum(fired), 20)

    @staticmethod
    def changed(r):
        """New hold, or the hold ended with nothing to show."""
        k = list(zip(r["dolTKind"], r["dolTKeyTk"], r["dolTFormT"]))
        k = [None if x[0] is None or x[0] != x[0] else x for x in k]
        return [k[i] != (k[i - 1] if i else None) for i in range(len(k))]

    def test_titles_come_from_the_contract(self):
        """Exact titles: each one is quoted in the S20 probe, and named (whole) in contracts/apex.json."""
        with open(os.path.join(CONTRACTS, "apex.json"), encoding="utf-8") as f:
            contract = f.read()
        with open(os.path.join(REF, "..", "..", "phase5", "probes", "S20_t5_probe.pine"), encoding="utf-8") as f:
            probe = f.read()
        for _, title, _, _ in HX.FIELDS:
            self.assertIn(f'"{title}"', probe)
            self.assertIn(f'"{title}"', contract)

    def test_start_point_export_replays_too(self):
        """tools/hold_replay.py (the P6-S1 hold phase check, written from the ARCH text by another author) reads
        contract_plots and reproduces the hold as well."""
        try:
            import hold_replay as HR
        except ImportError:
            self.skipTest("NOT RUN: tools/hold_replay.py is not there")
        hi, lo, cl = ([x[k] for x in self.rows] for k in ("high", "low", "close"))
        for m, out in self.out.items():
            rec = dict(HX.contract_plots(out, 0.25))
            for t in HR.HOLD_RECORDS:
                rec[t] = [None if isinstance(v, float) and v != v else v for v in out["records"][t]]
            self.assertEqual(HR.missing_titles(rec), [])
            rp = HR.HoldReplay(rec, hi, lo, cl, m)
            rp.run()
            self.assertEqual(rp.mismatch, {}, m)
            self.assertGreater(len(rp.starts), 50)

    def test_pack_key(self):
        self.assertTrue(math.isnan(HX.pack_key(None)))
        self.assertEqual(HX.pack_key((3, 80000, 1_700_000_040_000)),
                         (80000 * 16 + 3) * 40_000_000 + 1_700_000_040_000 // 60_000)

    def test_swept_levels_are_priced_in_their_lines(self):
        # R-92: classes 10-12 name and price the level as shown at t-1, also one that only M06's watch list still holds
        out = E.run(self.rows[:600], {"symbol": "NQ", "tf": "5"}, inputs={"alerts": {c: True for c in range(8, 16)}})
        lines = [x for a in out["alerts"] if a["type"] == "alert" for x in a["message"].split("\n")]
        for word in ("liquidity sweep", "reclaim", "accepted beyond"):
            got = [x for x in lines if f" {word} · " in x]
            self.assertTrue(got, word)
            self.assertEqual([x for x in got if "n/a" in x], [])

    def test_r19_run_exports_no_hold(self):
        out = HP.run(self.rows[:400], "BALANCED", m17_hold="r19")
        self.assertTrue(all(v is None for v in out["records"]["hold"]))
        self.assertEqual(out["records"]["dolSide"], out["records"]["r19Side"])


if __name__ == "__main__":
    unittest.main()
