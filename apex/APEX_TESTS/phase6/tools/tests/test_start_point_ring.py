"""Unit tests of start_point_check.py's DEV-53 / ARCH §20.2 R-94 additions: the Draw Score ring class (Σ, the hybrid
ring, C1-C4, attribution within 499 bars of a Σ slot), the ETA50 verdict, the flattened R-93 probe export
(`unflatten_r93`) and the CLI options (--ring, --ds-count, --prior-static, --ds-from, --eta50, --title-map).

SYNTHETIC record pairs only (VALIDATION_PLAN is frozen; P6-S1 is read only in Phase 6): the Pair fixture of
test_start_point_check (flat bars, TR = 1), lengthened to n = 1,400 with the later run at d = 100, so the compared
tail (200 bars, later bars j = 1,100 ... 1,299) lies after j = 1,012, where every ring slot is warm in both runs. eta*
is ref_s10_prior's formula at each run's own d (NONE cell unless a case says RESEARCH); each run's exported Draw Score
comes from this file's own naive brute force (`naive_ds`, a sort per bar), independent of the tool's sliding mirror.
Target attribution is injected with a target hook where a case needs R-67 causes (the R-67 rule itself is tested in
test_start_point_check.py).

Run: $PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_ring.py -v
"""
from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
for _p in (TOOLS, HERE, os.path.normpath(os.path.join(TOOLS, "..", "..", "phase5", "ref"))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402

import ref_s10_prior as S10  # noqa: E402
import start_point_check as S  # noqa: E402
from test_start_point_check import NAN, Pair  # noqa: E402

N, D, TAIL, H = 1400, 100, 200, 5


def eta_of(d, research=False, lvr=NAN):
    if d is None or (isinstance(d, float) and math.isnan(d)):
        return NAN
    res = research and not math.isnan(lvr)
    return float(S10.f_eta(np.array([d]), lvr if res else 0.0, res, H)[0])


def naive_ds(eu, ed, eng, count="raw"):
    """DS per own bar: ring = present slots (u >= 513, engine, eta not na) with u in [t - 499, t]; DS on engine bars
    t >= 513 with a present own slot and >= 100 values, else na; carried on non-engine bars."""
    n = len(eu)
    pres = lambda e, u: u >= 513 and eng[u] and not math.isnan(e[u])  # noqa: E731
    out_u, out_d, lu, ld = [NAN] * n, [NAN] * n, NAN, NAN
    for t in range(n):
        if eng[t]:
            ring = sorted([eu[u] for u in range(max(0, t - 499), t + 1) if pres(eu, u)]
                          + [ed[u] for u in range(max(0, t - 499), t + 1) if pres(ed, u)])
            res = []
            for e in (eu, ed):
                if t >= 513 and pres(e, t) and len(ring) >= 100:
                    c = sum(1 for x in ring if x <= e[t]) if count == "raw" else S10.count_le(ring, e[t], "tv9_fix")
                    res.append(float(math.floor(100.0 * c / len(ring) + 0.5)))
                else:
                    res.append(NAN)
            lu, ld = res
        out_u[t], out_d[t] = lu, ld
    return out_u, out_d


def d_up(i):
    return 1.0 + 0.037 * (i % 41)


def d_dn(i):
    return 1.2 + 0.029 * (i % 53)


class RingPair(Pair):
    """Pair with per-bar distances, eta* and Draw Scores consistent with them (C1, C2 hold by construction)."""

    def __init__(self, research=False):
        super().__init__(n=N, d=D, H=H, mode="FAST", tail=TAIL)
        self.research = research
        for i in range(N):
            self.e("dUp", i, d_up(i)).e("dDn", i, d_dn(i))
            if i >= D:
                self.la("dUp", i, d_up(i)).la("dDn", i, d_dn(i))
        self.E["priorCell"] = [int(research and i >= 99) for i in range(N)]     # SUT-R's export (C2's static clause)
        self.L["priorCell"] = [int(research and j >= 99) for j in range(N - D)]
        self.refresh()

    def refresh(self):
        for rec, first in ((self.E, 0), (self.L, D)):
            n = len(rec["dUp"])
            lvr = [0.0 if t >= 99 else NAN for t in range(n)]          # flat bars: ATR14 = ATR100 = 1 from bar 99
            for side in ("Up", "Dn"):
                rec["etaStar" + side] = [eta_of(rec["d" + side][t], self.research, lvr[t]) for t in range(n)]
            rec["dsUp"], rec["dsDn"] = naive_ds(rec["etaStarUp"], rec["etaStarDn"], [bool(x) for x in rec["engine"]])
        return self

    def fullrun_target(self, u0, u1, price=89.0, d=3.3):
        """The full run alone sees another T- (a pre-start level) on later bars [u0, u1)."""
        for u in range(u0, u1):
            self.e("tgtDn", u + D, price).e("dDn", u + D, d)
        return self.refresh()


def hook(causes):
    """A target hook: attributes every disagreement of the listed fields with the given cause."""
    def h(c, name, dis):
        return S.TargetAttribution(attributed={i: causes[name] for i in dis} if name in causes else {})
    return h


def ring(r):
    return r["identity"]["drawScore"]["ring"]


class TestBruteForce(unittest.TestCase):
    def test_matches_naive_in_both_count_modes(self):
        rng = np.random.default_rng(3)
        n = 1300
        eu = [float(x) for x in rng.normal(0, 1, n)]
        ed = [NAN if k % 9 == 0 else float(x) for k, x in enumerate(rng.normal(-0.5, 1, n))]
        eng = [k % 17 != 0 for k in range(n)]
        for cnt in ("raw", "tv9_fix"):
            got = S.ds_bruteforce({1: eu, -1: ed}, eng, cnt)
            want = naive_ds(eu, ed, eng, cnt)
            self.assertEqual([(a == b) or (math.isnan(a) and math.isnan(b)) for a, b in zip(got[1], want[0])].count(False), 0)
            self.assertEqual([(a == b) or (math.isnan(a) and math.isnan(b)) for a, b in zip(got[-1], want[1])].count(False), 0)
        self.assertTrue(math.isnan(S.ds_bruteforce({1: eu, -1: ed}, eng, "raw")[1][512]))     # warm from 513

    def test_count_modes(self):
        """The two count forms differ only when the ranked value is not itself in the list (DOL §9's equality fix
        looks at one element); with the bar's own slot in the ring they agree, so C1 / C4 report a raw / tv9 split
        only through that path."""
        srt = [0.0, 1.0, 2.0, 3.0, 4.0]
        v = 3.0 - 1e-12                            # below 3.0 in double, equal at nine digits
        self.assertEqual((S._count_le(srt, v, "raw"), S._count_le(srt, v, "tv9_fix")), (3, 4))
        n = 651
        eu = [NAN] * 551 + [float(u - 551) for u in range(551, 650)] + [v]
        ed = [NAN] * n
        eng = [True] * n
        self.assertEqual(S.ds_bruteforce({1: eu, -1: ed}, eng, "raw")[1][650],
                         S.ds_bruteforce({1: eu, -1: ed}, eng, "tv9_fix")[1][650])
        with self.assertRaises(S.InputError):
            S.ds_bruteforce({1: eu, -1: ed}, eng, "half")


class TestRingClass(unittest.TestCase):
    def test_identical_targets_pass_with_empty_sigma(self):
        r = RingPair().check(ring="on")
        rg = ring(r)
        self.assertTrue(rg["pass"], rg)
        self.assertEqual(rg["sigma"], {"dsUp": 0, "dsDn": 0})
        self.assertEqual(r["identity"]["drawScore"]["series"]["dsUp"]["mismatches"], 0)
        self.assertTrue(r["identity"]["drawScore"]["pass"])
        self.assertEqual(rg["counts"], {"earlier": "raw", "later": "raw"})   # no SUT-R meta: B2's raw

    def test_research_cell_c2(self):
        p = RingPair(research=True)
        r = p.check(ring="on")
        self.assertTrue(ring(r)["C2"]["pass"], ring(r)["C2"])
        self.assertTrue(ring(r)["C2"]["earlier"]["prior_static"])
        r = p.check(ring="on", prior_static=False)                    # the NONE formula is not what was exported
        self.assertFalse(ring(r)["C2"]["pass"])
        self.assertFalse(r["identity"]["drawScore"]["pass"])

    def test_attributed_target_slots_attribute_the_ds_differences(self):
        p = RingPair().fullrun_target(700, 720)
        r = p.check(ring="on", target_hook=hook({"tgtDn": "P", "dDn": "target:P"}))
        rg, ds = ring(r), r["identity"]["drawScore"]
        self.assertTrue(all(rg[k]["pass"] for k in ("C1", "C2", "C3", "C4")), rg)
        self.assertEqual(rg["sigma"], {"dsUp": 0, "dsDn": 20})
        self.assertEqual(rg["last_sigma_j"], 719)
        n_dis = ds["series"]["dsUp"]["mismatches"] + ds["series"]["dsDn"]["mismatches"]
        self.assertGreater(n_dis, 0)                                    # both sides move (one ring)
        self.assertGreater(ds["series"]["dsUp"]["mismatches"], 0)
        self.assertEqual(ds["series"]["dsUp"]["unattributed"] + ds["series"]["dsDn"]["unattributed"], 0)
        self.assertLessEqual(max(rg["attributed"]["dsUp"]["last_j"], rg["attributed"]["dsDn"]["last_j"]), 719 + 499)
        self.assertTrue(ds["pass"])
        # W9 strict identity (ring off) fails the same pair
        self.assertFalse(p.check(ring="off", target_hook=hook({"tgtDn": "P", "dDn": "target:P"}))
                         ["identity"]["drawScore"]["pass"])

    def test_w_cause_is_not_in_sigma(self):
        p = RingPair().fullrun_target(700, 720)
        r = p.check(ring="on", target_hook=hook({"tgtDn": "W", "dDn": "target:W"}))
        self.assertEqual(ring(r)["sigma"]["dsDn"], 0)
        self.assertFalse(ring(r)["C4"]["pass"])
        self.assertFalse(r["identity"]["drawScore"]["pass"])

    def test_partial_sigma_fails_c4(self):
        p = RingPair().fullrun_target(700, 720)
        att = {"tgtDn": "P", "dDn": "target:P"}

        def h(c, name, dis):                                            # only u < 710 attributed
            return S.TargetAttribution(attributed={i: att[name] for i in dis if i - D < 710} if name in att else {})
        r = p.check(ring="on", target_hook=h)
        self.assertFalse(ring(r)["C3"]["pass"])                         # unattributed target bars fail R-67
        self.assertFalse(ring(r)["C4"]["pass"])
        ds = r["identity"]["drawScore"]
        self.assertFalse(ds["pass"])
        self.assertEqual(ds["series"]["dsDn"]["attributed_ring"], 0)    # fail-closed: nothing attributed
        self.assertIn("drawScore", r["failed"])

    def test_seed_residue_in_d_fails_c4_only(self):
        """PC-DS4-like: the full run's d of an equal target differs (a unit residue): eta* differs legitimately (C2
        holds), the target price agrees (C3 holds, Σ empty), so the hybrid ring cannot reproduce F's DS (C4)."""
        p = RingPair()
        for u in range(800, 810):
            p.e("dUp", u + D, d_up(u + D) + 0.4)
        p.refresh()
        r = p.check(ring="on", target_hook=hook({"dUp": "seed:R-68"}))
        rg = ring(r)
        self.assertEqual([rg[k]["pass"] for k in ("C1", "C2", "C3", "C4")], [True, True, True, False])
        self.assertFalse(r["identity"]["drawScore"]["pass"])

    def test_c1_detects_a_wrong_exported_ds(self):
        p = RingPair()
        p.L["dsUp"][700] = p.L["dsUp"][700] + 1.0                      # not in the tail: C1 still fails the pair
        r = p.check(ring="on")
        rg = ring(r)
        self.assertFalse(rg["C1"]["later"]["pass"])
        self.assertTrue(rg["C1"]["earlier"]["pass"])
        self.assertEqual(rg["C1"]["later"]["first"][0], {"bar": 700, "side": 1})
        self.assertFalse(r["identity"]["drawScore"]["pass"])

    def test_c1_uses_the_window_and_carries_on_non_engine_bars(self):
        p = RingPair()
        p.L["engine"][650] = 0                                          # a non-engine bar: no slot, DS carried
        p.refresh()
        self.assertEqual(p.L["dsUp"][650], p.L["dsUp"][649])
        self.assertTrue(ring(p.check(ring="on"))["C1"]["later"]["pass"])

    def test_c2_detects_a_wrong_eta(self):
        p = RingPair()
        p.L["etaStarUp"][900] += 1e-6
        p.L["dsUp"], p.L["dsDn"] = naive_ds(p.L["etaStarUp"], p.L["etaStarDn"], [True] * (N - D))
        r = p.check(ring="on")
        self.assertTrue(ring(r)["C1"]["pass"])
        self.assertFalse(ring(r)["C2"]["later"]["pass"])
        self.assertEqual(ring(r)["C2"]["later"]["first"][0]["bar"], 900)

    def test_count_mode_from_meta(self):
        p = RingPair()
        for rec in (p.E, p.L):
            rec["dsUp"], rec["dsDn"] = naive_ds(rec["etaStarUp"], rec["etaStarDn"], [True] * len(rec["dsUp"]),
                                                "tv9_fix")
        r = S.check(p.run("e", meta={"sutr_version": "x"}), p.run("l", meta={"dsCount": "tv9_fix"}), offset=D, H=H,
                    mode="FAST", tail=TAIL, ring="on")
        self.assertEqual(ring(r)["counts"], {"earlier": "tv9_fix", "later": "tv9_fix"})
        self.assertTrue(ring(r)["pass"])

    def test_ds_from(self):
        p = RingPair()
        r = p.check(ring="on", ds_from=1013)
        self.assertEqual(ring(r)["C4"]["compared_from"], 1013 + D)
        self.assertTrue(ring(r)["pass"])
        r = p.check(ring="on", ds_from=600)                             # j < 1,012: the rings differ in warm-up
        self.assertFalse(ring(r)["C4"]["pass"])

    def test_auto_without_eta_is_noted(self):
        p = RingPair()
        for rec in (p.E, p.L):
            del rec["etaStarUp"], rec["etaStarDn"]
        r = p.check()
        self.assertEqual(r["identity"]["drawScore"]["ring"]["status"], "NOT RUN")
        self.assertTrue(any("ring class NOT RUN" in x for x in r["notes"]))
        with self.assertRaises(S.InputError):
            p.check(ring="on")


class TestEta50(unittest.TestCase):
    def pair(self):
        p = RingPair()
        for rec in (p.E, p.L):
            for s in ("Up", "Dn"):
                rec["eta50" + s] = [10.0] * len(rec["dUp"])
        return p

    def test_identical_passes(self):
        r = self.pair().check(ring="off")
        self.assertTrue(r["outputs"]["eta50"]["pass"])

    def test_takes_the_target_verdict(self):
        p = self.pair().fullrun_target(700, 720)
        for u in range(700, 720):
            p.e("eta50Dn", u + D, 40.0)
        r = p.check(ring="off", target_hook=hook({"tgtDn": "P", "dDn": "target:P"}))
        s = r["outputs"]["eta50"]["series"]["eta50Dn"]
        self.assertEqual((s["mismatches"], s["attributed"]["n"], s["identity_breaches"]), (20, 20, 0))
        self.assertTrue(r["outputs"]["eta50"]["pass"])

    def test_identity_breach_fails(self):
        p = self.pair()
        p.la("eta50Up", 1250, 999.0)                                    # nothing else differs on that bar
        r = p.check(ring="off")
        s = r["outputs"]["eta50"]["series"]["eta50Up"]
        self.assertEqual((s["identity_breaches"], s["identity_breach_first_j"]), (1, [1150]))
        self.assertFalse(r["outputs"]["eta50"]["pass"])
        self.assertIn("eta50", r["failed"])


class TestFlattenedProbe(unittest.TestCase):
    def test_unflatten_round_trip(self):
        n = 3
        sel = [(0, 400, 1000, 900, 4, 100.0, 6), None, (1, 360, 2000, 2000, 6, 90.0, 0)]
        near = [((0, 0, 4, 100.0), (6, 1, 5, 95.0)), None, ()]
        dec = [((0, 400, 1000, 3, 31.0, 2.0),), (), ()]
        plots = {"r67NearNUp": [2, 41, 0], "r67NearOvfUp": [0, 1, 0], "r67DecN": [1, 0, 0], "r67DecOvf": [0, 0, 0]}
        for k, e in enumerate(S.SEL_FIELDS):
            plots[f"r67TUp.{e}"] = [None if x is None else x[k] for x in sel]
        for slot in (0, 1):
            for k, e in enumerate(S.NEAR_FIELDS):
                plots[f"r67NearUp.{slot}.{e}"] = [m[slot][k] if m and len(m) > slot else None for m in near]
        for k, e in enumerate(S.DEC_FIELDS):
            plots[f"r67Dec.0.{e}"] = [m[0][k] if m else None for m in dec]
        run = S.load_run({"plots": plots, "meta": {"skip": 0}}, "probe")
        self.assertEqual(run.rec["r67TUp"], sel)
        self.assertEqual(run.rec["r67NearUp"], [tuple(sorted(near[0])), None, ()])
        self.assertEqual(run.rec["r67Dec"], dec)
        self.assertIsInstance(run.rec["r67TUp"][0][0], int)
        bad = dict(plots)
        del bad["r67TUp.wS"]
        with self.assertRaises(S.InputError):
            S.load_run({"plots": bad}, "probe")

    def test_cli_title_map_and_ring_flags(self):
        p = RingPair()
        tm = {"PARITY eta up": "etaStarUp", "PARITY eta dn": "etaStarDn"}
        def probe(rec, extra):
            plots = {k: list(v) for k, v in rec.items() if k not in ("etaStarUp", "etaStarDn")}
            plots["PARITY eta up"], plots["PARITY eta dn"] = list(rec["etaStarUp"]), list(rec["etaStarDn"])
            return {"plots": plots, **extra}
        with tempfile.TemporaryDirectory() as d:
            fe, fl, ft = (os.path.join(d, x) for x in ("e.json", "l.json", "tm.json"))
            for path, run in ((fe, probe(p.E, p.run("e"))), (fl, probe(p.L, p.run("l")))):
                run = {k: v for k, v in run.items() if k != "records"}
                with open(path, "w") as fh:
                    json.dump(S.clean(run), fh)
            with open(ft, "w") as fh:
                json.dump(tm, fh)
            args = [fe, fl, "--offset", str(D), "--H", str(H), "--mode", "FAST", "--tail", str(TAIL), "--quiet",
                    "--w-cal", "1"]
            self.assertEqual(S.main(args + ["--ring", "on"]), 2)                    # eta* under unknown titles
            out = os.path.join(d, "r.json")
            rc = S.main(args + ["--ring", "on", "--title-map", ft, "--ds-count", "raw", "--prior-static", "none",
                                "--out", out])
            with open(out) as fh:
                rep = json.load(fh)
            self.assertTrue(rep["identity"]["drawScore"]["ring"]["pass"], rep["identity"]["drawScore"]["ring"])
            self.assertIn(rc, (0, 3))


if __name__ == "__main__":
    unittest.main(verbosity=1)
