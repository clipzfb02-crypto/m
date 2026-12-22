"""Unit tests of the shown target under R-142 (tool 3.1): hold_replay.py and start_point_check.py's "hold phase (R-142)"
class (ARCH §20.2 R-142, R-144, R-148, R-150; VALIDATION_PLAN DEV-73…DEV-75), the PC-HOLD1 analogue, DEV-66's side-flip
report, "SUT-R hold pending", and the S20 probe's titles.

SYNTHETIC only: a hand-built world of a few levels over hand-built bars. The exports come from this file's own R-142
simulator (`World.sim`), written from the ARCH R-142 text; it shares no code with the tool.

World: DolPair n = 200, d = 40, H = 5, tail 50, BALANCED (N_hold 2) unless said; close 95, bars 94.5-95.5, tick 0.25, so
ATR14 = 1 from each run's bar 13 (until a wide bar) and a level at P is |P − 95| ATR away. Prior(d) = 1 / (1 + e^(0.8·d − 1.9)): 0.82 at
0.5 ATR, 0.75 at 1, 0.57 at 2, 0.38 at 3, 0.21 at 4 (strictly falling). A level is seen by a run on [from, to).

Run: $PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_hold.py -v
"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)

import hold_replay as HR  # noqa: E402
import start_point_check as S  # noqa: E402
import test_start_point_check as B  # noqa: E402
import test_start_point_dol as D  # noqa: E402

CONTRACT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "validation", "stress", "contracts", "apex.json"))
TICK = 0.25
CAUSE = "hold phase (R-142)"


def prior(d):
    return 1.0 / (1.0 + math.exp(0.8 * d - 1.9))


class Lv:
    """A level: name, side, price, key parts; seen by the earlier run on `e` = [from, to), by the later on `l`."""

    def __init__(self, name, side, price, key, e=(0, 10**9), l=(0, 10**9)):  # noqa: E741
        self.name, self.side, self.price, self.e, self.l = name, side, price, e, l
        self.kind, self.keyTk, self.formT = (0 if side > 0 else 1), key, B.T(1)

    @property
    def hid(self):
        return (self.keyTk * 16 + self.kind) * 40_000_000 + self.formT // 60_000


class World(D.DolPair):
    def __init__(self, levels, n=200, d=40, H=5, tail=50, mode="BALANCED"):
        super().__init__(n=n, d=d, H=H, tail=tail, mode=mode)
        self.levels = levels

    def cross(self, i, high=None, low=None):
        """Bar i trades to `high` / `low` (both runs see it; the exported units are recomputed)."""
        self.bar(i, high, low)
        return self

    def sim(self, plant=None, delta=0.20, need=None, flags_on=True, engine_off=(), hold_T=None):
        """Fill both runs' exports by R-142, step by step. `plant` {run: bar index of the run} adds 1 to hCh on that
        engine bar (PC-HOLD1); `delta` / `need` / `flags_on` plant other defects; `hold_T` {side: name} keeps T_σ on that
        level while it lives (F-30b's incumbent); `engine_off` = bars (earlier index) that are not engine bars."""
        need = need or (2 if self.mode == "BALANCED" else 1)
        for run, rec, lo in (("e", self.E, 0), ("l", self.L, self.d)):
            m = self.n - lo
            cols = {}

            def put(t, k, v, cols=cols, m=m):
                cols.setdefault(k, [None] * m)[t] = v
            shown, h, why, start, p1, prev = None, 0, 0, None, None, None
            hit = set()
            hi, lw = -1e9, 1e9
            for j in range(m):
                i = lo + j
                hi, lw = max(hi, self.ohlc["high"][i]), min(lw, self.ohlc["low"][i])
                eng = j >= 13 and i not in engine_off
                put(j, "engine", 1 if eng else 0)
                put(j, "t5 mintick", TICK)
                if not eng:
                    if j:
                        for k in list(cols):
                            if k not in ("engine", "t5 mintick"):
                                cols[k][j] = cols[k][j - 1]
                    continue
                c = self.ohlc["close"][i]
                live = [x for x in self.levels if (x.e if run == "e" else x.l)[0] <= i < (x.e if run == "e" else x.l)[1]]
                dist = {x.name: x.side * (x.price - c) / rec["atr14"][j] for x in live}
                near = {s: [x for x in live if x.side == s and 0 <= dist[x.name] <= 6.6] for s in (1, -1)}
                ended, riv = 0, None
                old = shown
                if shown is not None:
                    if (hi > p1) if shown.side > 0 else (lw < p1):
                        ended = 2
                        if flags_on:
                            hit.add(shown.name)
                    elif shown not in near[shown.side]:
                        ended = 3
                hi, lw = -1e9, 1e9
                C, T, cs = {}, {}, {}
                for s in (1, -1):
                    el = sorted((x for x in near[s] if 0.25 <= dist[x.name] <= 6), key=lambda x: (dist[x.name], x.keyTk))
                    C[s] = el[0] if el else None
                    T[s] = C[s]
                    inc = next((x for x in near[s] if hold_T and hold_T.get(s) == x.name), None)
                    if inc is not None:
                        T[s] = inc
                    cs[s] = T[s] if T[s] is not None and T[s].name not in hit else next(
                        (x for x in el if x.name not in hit), None)
                cand = [cs[s] for s in (1, -1) if cs[s] is not None]
                if shown is not None and not ended:
                    others = [x for x in cand if x is not shown]
                    if others:
                        riv = sorted(others, key=lambda x: (-prior(dist[x.name]), dist[x.name], -x.side))[0]
                    if riv is not None and prior(dist[riv.name]) >= prior(dist[shown.name]) + delta:
                        h += 1
                    else:
                        h = 0
                    if plant is not None and plant.get(run) == j:
                        h += 1
                    if h >= need:
                        shown, h, why, start = riv or shown, 0, 5, j
                else:
                    shown = None
                    if len(cand) == 2:
                        a, b = cand
                        pa, pb = prior(dist[a.name]), prior(dist[b.name])
                        shown = a if pa > pb + 1e-6 else b if pb > pa + 1e-6 else (a if dist[a.name] <= dist[b.name] else b)
                    elif cand:
                        shown = cand[0]
                    h = 0
                    if ended:
                        why = ended
                    if shown is not None:
                        start = j
                        why = ended or 1
                p1 = shown.price if shown is not None else None

                def sel(tag, x):
                    put(j, f"t5 {tag} hid", None if x is None else x.hid)
                sel("T", shown)
                put(j, "t5 T price", p1)
                put(j, "t5 dolP1", p1)
                put(j, "t5 T pPrior", None if shown is None else prior(dist[shown.name]))
                put(j, "t5 T dAtr", None if shown is None else dist[shown.name])
                put(j, "t5 czSide", 0 if shown is None else shown.side)
                put(j, "dolSide", 0 if shown is None else shown.side)
                put(j, "t5 hCh", h)
                put(j, "t5 dolWhy", why)
                put(j, "t5 hStartB", start)
                sel("Pv", old)
                seen = old is not None and old.name in dist
                put(j, "t5 Pv pPrior", prior(dist[old.name]) if seen else None)
                put(j, "t5 Pv dAtr", dist[old.name] if seen else None)
                for s, a, b in ((1, "u", "cP"), (-1, "d", "cM")):
                    sel(f"T{a}", T[s])
                    sel(f"C{a}", C[s])
                    sel(b, cs[s])
                    put(j, f"t5 {b} pPrior", None if cs[s] is None else prior(dist[cs[s].name]))
                    put(j, f"t5 {b} dAtr", None if cs[s] is None else dist[cs[s].name])
                    put(j, "t5 nsUp" if s > 0 else "t5 nsDn", len(near[s]))
                    for k in range(32):
                        x = near[s][k] if k < len(near[s]) else None
                        put(j, f"t5 nk{a.upper()}{k}", None if x is None else x.hid)
                        put(j, f"t5 nq{a.upper()}{k}", None if x is None else
                            ((6 * 16 + x.kind) * 64 + 4) * 1_000_000_000 + round(x.price / TICK))
                put(j, "t5 rivSide", 0 if riv is None else riv.side)
                put(j, "t5 riv keyTk", None if riv is None else riv.keyTk)
                put(j, "t5 riv kind", None if riv is None else riv.kind)
                put(j, "t5 riv formT", None if riv is None else riv.formT)
                put(j, "t5 rivP", None if riv is None else prior(dist[riv.name]))
                put(j, "leadSide", 0 if shown is None else shown.side)
            for k, v in cols.items():
                if k in ("t5 czSide", "dolSide", "t5 hCh", "t5 dolWhy", "t5 rivSide", "t5 nsUp", "t5 nsDn", "leadSide"):
                    v = [0 if x is None else x for x in v]
                rec[k] = v
        return self

    def check(self, **kw):
        kw.setdefault("hold", "r142")
        return super().check(**kw)

    def replay(self, which="e"):
        rec = self.E if which == "e" else self.L
        lo = 0 if which == "e" else self.d
        o = self.ohlc
        return HR.HoldReplay(rec, o["high"][lo:], o["low"][lo:], o["close"][lo:], self.mode).run()


def tgt(r):
    return r["outputs"]["dolSide"]["series"]["dolTarget"]


def side(r):
    return r["outputs"]["dolSide"]["series"]["dolSide"]


def att_j(s):
    return [x["j"] for x in s["disagreements"] if x["attributed"]]


def un_j(s):
    return [x["j"] for x in s["disagreements"] if not x["attributed"]]


def phase_world(end=70, both=True, **kw):
    """The full run holds BSL X (98: prior 0.38 at 3 ATR); from bar 30 SSL Y (92.5: 2.5 ATR, 0.475) is more likely by
    less than 0.20, so the full run keeps X. The later run (from bar 40; targets from bar 53) starts on Y. On bar `end`
    both are traded through (or X alone when both=False) and Z / W give the next targets."""
    X, Y = Lv("X", 1, 98.0, 11), Lv("Y", -1, 92.5, 12, e=(30, 10**9), l=(30, 10**9))
    Z = Lv("Z", 1, 97.0, 13, e=(end, 10**9), l=(end, 10**9))
    X.e = X.l = (0, end + 1)
    Y.e = Y.l = (30, end + 1 if both else 10**9)
    w = World([X, Y, Z], **kw)
    w.cross(end, high=98.25, low=92.25 if both else None)
    return w.sim()


# =====================================================================================================================


class TestReplay(unittest.TestCase):
    def test_simulated_runs_replay_without_a_mismatch(self):
        w = phase_world()
        for run in ("e", "l"):
            r = w.replay(run).report()
            self.assertEqual(r["n_mismatch"], 0, r["first"])
        self.assertEqual(w.replay("e").report()["start_codes"], {"reached": 1, "start": 1})

    def test_replacement_after_two_bars_and_fast_after_one(self):
        """Y arrives at 0.5 ATR (0.82) against X at 3 ATR (0.38): replaced on the second bar (BALANCED), first (FAST)."""
        for mode, bar in (("BALANCED", 61), ("FAST", 60)):
            w = World([Lv("X", 1, 98.0, 11), Lv("Y", -1, 94.25, 12, e=(60, 10**9))], mode=mode)
            for i in range(60, w.n):
                w.cross(i, low=94.5)
            w.sim()
            r = w.replay("e")
            self.assertEqual(r.mismatch, {})
            self.assertEqual(sorted(r.starts), [13, bar])
            self.assertEqual(w.E["t5 dolWhy"][bar], 5)
            self.assertEqual(w.E["t5 hCh"][60], 1 if mode == "BALANCED" else 0)

    def test_equality_is_not_a_hit(self):
        w = World([Lv("X", 1, 98.0, 11)]).cross(80, high=98.0).sim()
        self.assertEqual(w.replay().reached, {})
        w = World([Lv("X", 1, 98.0, 11)]).cross(80, high=98.25).sim()
        r = w.replay()
        self.assertEqual((r.mismatch, list(r.reached)), ({}, [80]))
        self.assertIsNone(r.key[80])                              # flagged, so never shown again although it stays live
        self.assertIsNone(r.key[199])
        # a run that ignores the reach (or shows it a tick early) is caught
        w = World([Lv("X", 1, 98.0, 11)]).cross(80, high=98.0).sim()
        w.ohlc["high"][80] = 98.25
        self.assertIn(80, w.replay().mismatch)

    def test_hit_between_engine_bars_counts_on_the_next(self):
        """R-56: a trade-through on a bar that is not an engine bar is the next engine bar's outcome."""
        w = World([Lv("X", 1, 98.0, 11), Lv("Z", 1, 99.0, 13)]).cross(80, high=98.5).sim(engine_off=(80,))
        r = w.replay()
        self.assertEqual((r.mismatch, list(r.reached)), ({}, [81]))

    def test_state_moving_on_a_non_engine_bar(self):
        w = World([Lv("X", 1, 98.0, 11)]).sim(engine_off=(80,))
        w.E["t5 hCh"][80] = 1
        self.assertIn("t5 hCh moved on a bar that is not an engine bar", w.replay().mismatch[80])

    def test_each_planted_rule_defect_is_caught(self):
        lv = lambda: [Lv("X", 1, 98.0, 11), Lv("Y", -1, 92.75, 12, e=(60, 10**9)), Lv("V", -1, 94.25, 14, e=(90, 10**9)),  # noqa: E731
                      Lv("Z", 1, 99.0, 13)]
        clean = World(lv()).cross(120, high=98.25, low=94.0).sim()
        self.assertEqual(clean.replay().mismatch, {})
        for kw in ({"delta": 0.05}, {"delta": 0.45}, {"need": 3}, {"need": 1}, {"flags_on": False}, {"plant": {"e": 70}}):
            w = World(lv()).cross(120, high=98.25, low=94.0).sim(**kw)
            self.assertTrue(w.replay().mismatch, kw)

    def test_margin_near_tie_takes_the_exported_branch_and_is_counted(self):
        """The rival's prior exactly at +0.20 within the export's 10 decimals: both branches are admissible."""
        w = World([Lv("X", 1, 98.0, 11), Lv("Y", -1, 94.0, 12, e=(60, 10**9))]).sim()
        p = w.E["t5 Pv pPrior"][60] + 0.20
        for eps, want in ((5e-11, 0), (-5e-11, 0), (-1e-6, 1)):
            v = copy.deepcopy(w)
            for t in range(60, 62):
                v.E["t5 cM pPrior"][t] = v.E["t5 rivP"][t] = p + eps
            r = v.replay()
            self.assertEqual(len([t for t in r.mismatch if t == 60]), want, (eps, r.mismatch))
            self.assertEqual(r.counts["near_tie_p"] > 0, want == 0)

    def test_candidate_checks_R150(self):
        """T_σ flagged: the candidate must be the nearest unflagged in-band object, also below rank 1."""
        lv = [Lv("X", 1, 97.0, 11), Lv("Z", 1, 98.0, 13), Lv("Q", 1, 99.0, 14)]
        w = World(lv).cross(80, high=97.25).sim(hold_T={1: "X"})
        self.assertEqual(w.replay().mismatch, {})
        self.assertGreater(w.replay().counts["flagged_side_bars"], 0)
        self.assertEqual(w.E["t5 cP hid"][100], lv[1].hid)         # c's rank 1 (X) is flagged too
        w.E["t5 cP hid"][100] = lv[2].hid                          # PC-HOLD8: the last instead of the first unflagged
        self.assertTrue(any("nearest unflagged" in x for x in w.replay().mismatch[100]))
        w.E["t5 cP hid"][100] = None                               # missing although one exists
        self.assertIn(100, w.replay().mismatch)
        w.E["t5 cP hid"][100] = lv[0].hid                          # the flagged object itself
        self.assertIn(100, w.replay().mismatch)

    def test_unreadable_near_set_fails_closed(self):
        for f, v in (("t5 nsUp", 33), ("t5 nsUp", 2), ("t5 nsUp", 0), ("t5 nkU0", None), ("t5 nsUp", None)):
            w = World([Lv("X", 1, 98.0, 11)]).sim()
            w.E[f][100] = v
            self.assertIn(100, w.replay().mismatch, (f, v))

    def test_dolP1_must_be_the_objects_near_price(self):
        w = World([Lv("X", 1, 98.0, 11)]).sim()
        w.E["t5 dolP1"][100] = 98.25
        self.assertIn(100, w.replay().mismatch)

    def test_pack_key(self):
        x = Lv("X", 1, 98.0, 11)
        self.assertEqual(HR.pack_key(x.kind, x.keyTk, x.formT), x.hid)
        self.assertEqual(HR.split_key(x.hid), (x.kind, x.keyTk, x.formT // 60000))


class TestHoldPhase(unittest.TestCase):
    """R-148's three conditions, each failing alone."""

    def test_attributed_when_all_three_hold(self):
        r = phase_world().check(details=99)
        s = tgt(r)
        self.assertEqual(un_j(s), list(range(13)))                 # the later run shows nothing yet: never attributed
        self.assertEqual(att_j(s), list(range(13, 30)))            # bars 53-69; both restart on bar 70
        self.assertEqual(s["attributed"]["causes"], {CAUSE: 17})
        self.assertTrue(r["outputs"]["dolSide"]["replay"]["pass"])
        self.assertEqual(att_j(side(r)), list(range(13, 30)))      # X is above, Y below: the DOL side differs too
        self.assertTrue(s["converge_pass"] is False)               # 2·H = 10 < 13 unattributed start bars
        self.assertFalse(s["gates"]["cap"]["pass"])                # 17 / 147 > 2%: attribution never passes the cap

    def test_condition_1_alone(self):
        """X leaves the LATER run's pool on bar 60 (the full run still shows it): bars up to 60 are not attributed."""
        w = phase_world()
        X = w.levels[0]
        X.l = (0, 60)
        w.sim()
        r = w.check(details=99)
        self.assertEqual(r["outputs"]["dolSide"]["replay"]["mismatch_bars"], {"earlier": 0, "later": 0})
        self.assertEqual(att_j(tgt(r)), [])
        why = next(x for x in tgt(r)["disagreements"] if x["j"] == 25)["detail"]["why"]
        self.assertEqual(why, [S.HOLD_WHY["(1)"]])
        self.assertEqual(tgt(r)["rule"]["episodes"][0]["fails"], ["(1)"])

    def test_condition_1_on_the_other_side(self):
        """The later run's Y is not in the FULL run's pool until bar 60: the same rule, the other pool."""
        w = phase_world()
        w.levels[1].e = (61, 999)
        r = w.sim().check(details=99)
        self.assertEqual(r["outputs"]["dolSide"]["replay"]["mismatch_bars"], {"earlier": 0, "later": 0})
        self.assertEqual((tgt(r)["mismatches"], att_j(tgt(r))), (30, list(range(21, 30))))

    def test_condition_1_is_judged_to_the_end_of_the_disagreement(self):
        """X is missing from the later run's pool on bar 60 only: bars 61-69 are attributed, bars 53-60 are not."""
        w = phase_world()
        gone = Lv("X", 1, 98.0, 11)
        X = w.levels[0]
        X.l = (61, 71)
        gone.l, gone.e = (0, 60), (0, 0)
        w.levels.append(gone)
        r = w.sim().check(details=99)
        self.assertEqual(att_j(tgt(r)), list(range(21, 30)))
        self.assertEqual(un_j(tgt(r)), list(range(21)))

    def test_condition_2_alone(self):
        """One hCh off by one in the later run (no key changes): the disagreement is no longer attributed, and FAIL."""
        w = phase_world()
        w.L["t5 hCh"][20] += 1
        r = w.check(details=99)
        self.assertEqual(att_j(tgt(r)), [])
        self.assertEqual(tgt(r)["disagreements"][15]["detail"]["why"], [S.HOLD_WHY["(2)"]])
        self.assertFalse(r["outputs"]["dolSide"]["replay"]["pass"])
        w = phase_world()                                          # the same defect in the full run
        w.E["t5 hCh"][60] += 1
        r = w.check(details=99)
        self.assertEqual(r["outputs"]["dolSide"]["replay"]["mismatch_bars"], {"earlier": 1, "later": 0})
        self.assertEqual(att_j(tgt(r)), [])
        # after the disagreement: the class stands, the replay gate still fails
        w = phase_world()
        w.L["t5 hCh"][100] += 1
        r = w.check(details=99)
        self.assertEqual(att_j(tgt(r)), list(range(13, 30)))
        self.assertIn("dolSide", r["failed"])

    def test_condition_3_one_run_restarts_alone(self):
        """Only X is reached on bar 70: the full run restarts (on Y) and the later run keeps Y: the disagreement ends,
        but not on a common start."""
        w = phase_world(both=False)
        w.levels[2].e = w.levels[2].l = (0, 0)                     # no Z: the full run falls back on Y
        r = w.sim().check(details=99)
        s = tgt(r)
        self.assertEqual((s["mismatches"], att_j(s)), (30, []))
        self.assertEqual(s["disagreements"][20]["detail"]["why"], [S.HOLD_WHY["(3)"]])
        self.assertIsNone(s["rule"]["episodes"][0]["both_start_j"])

    def test_condition_3_common_start_that_does_not_end_it(self):
        """Both runs start on bar 70 but pick different targets (Z is in the full run's pool only) and agree again on
        bar 90 after another common start: the first common start did not end the disagreement."""
        w = phase_world()
        Z = w.levels[2]
        Z.l, Z.e = (0, 0), (70, 91)
        w.levels += [Lv("V", -1, 92.0, 15, e=(70, 90), l=(70, 91)), Lv("W", 1, 99.0, 16, e=(90, 999), l=(90, 999))]
        w.cross(90, high=97.25, low=91.75)
        r = w.sim().check(details=99)
        s = tgt(r)
        self.assertEqual([(x["j_a"], x["j_b"], x["both_start_j"]) for x in s["rule"]["episodes"]], [(0, 49, 30)])
        self.assertEqual(att_j(s), [])
        self.assertEqual(r["outputs"]["dolSide"]["replay"]["mismatch_bars"], {"earlier": 0, "later": 0})

    def test_condition_3_common_start_on_the_first_bar(self):
        """Both replace X on bar 70, by different targets (Z reaches the later run's pool on bar 75 only), and meet on
        the common start of bar 100. The start that began the disagreement is the first common one: unattributed."""
        w = World([Lv("X", 1, 98.0, 11, e=(0, 71), l=(0, 71)), Lv("Z", 1, 97.0, 13, e=(70, 101), l=(75, 100)),
                   Lv("Y", -1, 92.5, 12, e=(70, 100), l=(70, 101)), Lv("V", 1, 99.0, 14, e=(100, 999), l=(100, 999))])
        w.cross(70, high=98.25)
        w.cross(100, high=97.25, low=92.25)
        r = w.sim().check(details=99)
        x = tgt(r)["rule"]["episodes"][-1]
        self.assertEqual(r["outputs"]["dolSide"]["replay"]["mismatch_bars"], {"earlier": 0, "later": 0})
        self.assertEqual((x["j_a"], x["j_b"], x["both_start_j"], x["live_from_j"], x["fails"]), (30, 59, 30, 35, ["(3)"]))
        self.assertEqual(att_j(tgt(r)), [])

    def test_condition_3_open_at_the_end_of_the_data(self):
        w = phase_world(end=199)
        w.cross(199, high=95.5, low=94.5)
        r = w.sim().check(details=300)
        s = tgt(r)
        self.assertTrue(s["rule"]["episodes"][-1]["at_data_end"])
        self.assertEqual(att_j(s), [])
        self.assertFalse(s["tail_pass"])

    def test_tail_counts_attributed_bars(self):
        """Attribution never helps the 98% tail."""
        r = phase_world(end=170).check(details=300)
        s = tgt(r)
        self.assertGreater(s["attributed"]["n"], 100)
        self.assertEqual(s["tail_mismatches"], 20)
        self.assertFalse(s["tail_pass"])

    def test_agreeing_runs_pass(self):
        X = Lv("X", 1, 98.0, 11)
        w = World([X, Lv("Y", -1, 92.0, 12)], H=10).sim()
        r = w.check(details=20)
        self.assertEqual(un_j(tgt(r)), list(range(13)))            # 13 <= 2·H
        self.assertTrue(r["outputs"]["dolSide"]["pass"], tgt(r)["gates"])
        self.assertNotIn("dolSide", r["failed"])

    def test_same_key_other_side_plot(self):
        """The "DOL side" plot departing from the hold's side is caught although the target agrees."""
        w = World([Lv("X", 1, 98.0, 11)], H=10).sim()
        w.L["dolSide"][100] = -1
        r = w.check()
        self.assertEqual(r["outputs"]["dolSide"]["replay"]["dol_side_plot_differs"], {"earlier": 0, "later": 1})
        self.assertFalse(r["outputs"]["dolSide"]["pass"])


class TestPcHold1(unittest.TestCase):
    """PC-HOLD1 (R-148; DEV-73): hCh off by one on one bar must FAIL, whether or not a shown key changes."""

    def world(self, plant=None):
        X, Y = Lv("X", 1, 98.0, 11), Lv("Y", -1, 92.0, 12)
        far = Lv("V", -1, 94.0, 14, e=(120, 121), l=(120, 121))    # one bar over the margin: hCh 1, then 0
        return World([X, Y, far], H=10).sim(plant=plant)

    def test_clean_twin_passes_and_each_plant_fails(self):
        clean = self.world().check()
        self.assertTrue(clean["outputs"]["dolSide"]["pass"])
        for plant, keys_move in (({"l": 60}, False), ({"e": 100}, False), ({"l": 80}, True), ({"e": 100, "l": 60}, False)):
            r = self.world(plant).check()
            self.assertEqual(r["verdict"], "FAIL", plant)
            self.assertIn("dolSide", r["failed"])
            self.assertFalse(r["outputs"]["dolSide"]["replay"]["pass"])
            self.assertEqual(tgt(r)["mismatches"] > tgt(clean)["mismatches"], keys_move, plant)
            out = S.control_outcome(r, clean)
            self.assertTrue(out["detected"], plant)
            self.assertEqual(out["clean_hold_replay_mismatch_bars"], {"earlier": 0, "later": 0})
            self.assertGreater(sum(out["hold_replay_mismatch_bars"].values()), 0)

    def test_a_failing_twin_is_no_evidence(self):
        """An unmodified copy that itself FAILS: the copy against itself is not "detected"; PC-HOLD1 against it still is."""
        w = World([Lv("X", 1, 98.0, 11)], H=10).sim()
        w.L["dolSide"][100] = -1                                     # both the copy and the control carry this
        bad = w.check()
        self.assertEqual(bad["verdict"], "FAIL")
        same = S.control_outcome(bad, bad)
        self.assertFalse(same["detected"])
        self.assertTrue(same["status"].startswith("NOT DETECTED"))
        w.L["t5 hCh"][100] += 1
        out = S.control_outcome(w.check(), bad)
        self.assertEqual(out["newly_failed_clauses"], [])
        self.assertTrue(out["new_hold_replay_mismatch"])
        self.assertTrue(out["detected"])

    def test_one_plant_is_one_mismatch_bar(self):
        r = self.world({"l": 60}).check()
        self.assertEqual(r["outputs"]["dolSide"]["replay"]["mismatch_bars"], {"earlier": 0, "later": 1})


class TestVerifierRound(unittest.TestCase):
    """Adversarial cases of the independent verifier (2026-12-22). Each one read as clean, PASS or "detected" before."""

    KW = {"identity": False, "w_cal": 10}

    def world(self, *lv, **kw):
        return World(list(lv) or [Lv("X", 1, 98.0, 11), Lv("Y", -1, 92.0, 12)], n=700, d=40, H=10, **kw).sim()

    def test_stale_prior_of_the_held_target(self):
        """The engine keeps the held target's prior of an old bar, decides on it and exports it: the replay's decisions
        agree with the engine's, so only the prior-against-distance check sees it."""
        w = self.world(Lv("X", 1, 98.0, 11), Lv("Y", -1, 93.5, 12, e=(60, 10**9), l=(60, 10**9)))
        self.assertEqual(w.replay().mismatch, {})
        self.assertEqual(w.E["t5 dolWhy"][61], 5)                       # Y replaces X on the second bar
        v = World([Lv("X", 1, 98.0, 11)], n=700, d=40, H=10).sim()      # an engine that never lets Y replace X
        for t in range(60, 700):
            for tag in ("cM", "Cd", "Td"):
                v.E[f"t5 {tag} hid"][t] = w.levels[1].hid
            v.E["t5 cM pPrior"][t] = v.E["t5 rivP"][t] = prior(1.5)
            v.E["t5 cM dAtr"][t], v.E["t5 rivSide"][t], v.E["t5 nsDn"][t] = 1.5, -1, 1
            v.E["t5 riv keyTk"][t], v.E["t5 riv kind"][t], v.E["t5 riv formT"][t] = 12, 1, w.levels[1].formT
            for f in ("t5 nkD0", "t5 nqD0"):
                v.E[f][t] = w.E[f][t]
            v.E["t5 Pv pPrior"][t] = v.E["t5 T pPrior"][t] = prior(1.0)      # stale: X is 3 ATR away
        bad = v.replay().mismatch
        self.assertEqual(sorted(bad), list(range(60, 700)))
        self.assertTrue(all(x.endswith("the exported priors do not fall with the distance") for b in bad.values() for x in b))

    def test_wrong_distance_of_the_shown_target(self):
        for f in ("t5 T dAtr", "t5 Pv dAtr"):
            w = self.world()
            w.E[f][100] += 0.01
            self.assertEqual(w.replay().mismatch[100], [f"{f[3:].split()[0]}: the exported d is not the near price's distance"])
            w.E[f][100] = None
            self.assertEqual(w.replay().mismatch[100], [f"{f[3:].split()[0]}: no prior or distance exported for a live target"])

    def test_priors_tie_only_beyond_the_clamp(self):
        """§8.2 reads d clamped to [0.25, 6]: 0.05 and 0.2 ATR have one prior, 0.5 and 0.6 ATR must not rise."""
        w = self.world(Lv("X", 1, 95.5, 11), Lv("Y", -1, 94.25, 12))
        w.E["t5 cM pPrior"][100] = w.E["t5 cP pPrior"][100] + 0.01      # Y is farther (0.75 against 0.5) and "likelier"
        self.assertTrue(any("do not fall" in x for x in w.replay().mismatch[100]))
        r = w.replay()
        r.rec = dict(r.rec, **{"t5 T dAtr": [0.05] * 700, "t5 cP dAtr": [0.2] * 700, "t5 cM dAtr": [None] * 700,
                               "t5 Pv hid": [None] * 700})
        r.dist = lambda side, tick, t: 0.05
        bad = []
        r.rec["t5 Pv dAtr"] = [0.05] * 700
        r._prior_checks(99, bad)
        self.assertEqual(bad, [])

    def test_a_dead_engine_is_not_a_pass(self):
        w = self.world()
        self.assertEqual(w.check(**self.KW)["verdict"], "PASS")
        for rec in (w.E, w.L):
            n = len(rec["engine"])
            for k in ("engine", "t5 czSide", "dolSide", "t5 hCh", "t5 dolWhy"):
                rec[k] = [0] * n
            for k in ("t5 T hid", "t5 T price", "t5 dolP1", "t5 hStartB"):
                rec[k] = [None] * n
        r = w.check(**self.KW)
        self.assertEqual((r["verdict"], r["failed"]), ("FAIL", ["dolSide"]))
        self.assertEqual(r["outputs"]["dolSide"]["replay"]["runs"]["later"]["first"][0]["what"],
                         ["no engine bar in the run: nothing was replayed"])

    def test_no_target_ever_shown_is_incomplete(self):
        r = World([], n=700, d=40, H=10).sim().check(**self.KW)
        self.assertEqual((r["verdict"], r["incomplete"]),
                         ("INCOMPLETE", ["neither run ever shows a target: the shown-target class compared nothing"]))

    def test_a_copy_that_never_ran_the_class_is_no_evidence(self):
        w = self.world()
        w.L["t5 hCh"][100] += 1
        ctl = w.check(**self.KW)
        self.assertEqual(ctl["failed"], ["dolSide"])
        v = copy.deepcopy(w)
        v.L.pop("t5 rivP")
        out = S.control_outcome(ctl, v.check(**self.KW))
        self.assertEqual((out["detected"], out["not_run_in_clean"]), (False, ["dolSide"]))
        self.assertTrue(out["status"].startswith("NOT DETECTED"))
        self.assertTrue(S.control_outcome(ctl, self.world().check(**self.KW))["detected"])

    def test_control_and_copy_graded_alike(self):
        w = self.world()
        a = w.check(**self.KW)
        for kw in ({"tail": 100}, {"min_agree": 0.5}, {"hold": "r19"}, {"whole_file": False}):
            with self.assertRaises(S.InputError, msg=kw):
                S.control_outcome(w.check(**{**self.KW, **kw}), a)

    def test_r19_never_passes_an_r142_build(self):
        r = self.world().check(hold="r19", **self.KW)
        self.assertEqual(r["verdict"], "INCOMPLETE")
        self.assertIn("superseded rule", r["incomplete"][0])


class TestNotRun(unittest.TestCase):
    def test_sutr_without_the_hold_is_not_run_never_pass(self):
        """A run without the hold fields (SUT-R before R-142): NOT RUN with DEV-73's cause, verdict INCOMPLETE."""
        w = World([Lv("X", 1, 98.0, 11)], n=700, d=40, H=10).sim()
        kw = {"identity": False, "w_cal": 10}
        self.assertEqual(w.check(**kw)["verdict"], "PASS")
        for drop in (HR.HOLD_COMPARED + HR.HOLD_INPUTS, ("t5 hCh",), ("t5 rivP",), ("t5 nkD31",)):
            v = copy.deepcopy(w)
            for f in drop:
                v.L.pop(f)
            r = v.check(**kw)
            o = r["outputs"]["dolSide"]
            self.assertEqual((o["status"], o["cause"], o["pass"]), ("NOT RUN", "SUT-R hold pending", None))
            self.assertEqual(o["missing_n"], {"earlier": 0, "later": len(drop)})
            self.assertEqual(r["verdict"], "INCOMPLETE")
            self.assertEqual(S.EXIT[r["verdict"]], 3)
            self.assertTrue(any(x.startswith("shown target and DOL side NOT RUN (SUT-R hold pending") for x in r["incomplete"]))
            self.assertEqual(r["side_flip"]["status"], "NOT RUN")
            self.assertIn("NOT RUN | cause SUT-R hold pending", S.summary(r))

    def test_a_probe_without_the_fields_names_its_own_cause(self):
        w = World([Lv("X", 1, 98.0, 11)]).sim()
        w.E.pop("t5 hCh")
        e, lt = S.load_run(w.run("e")), S.load_run(w.run("l"))
        e.kind = "plots"
        self.assertEqual(S.hold_not_run(e, lt)["cause"], "R-148 hold fields not exported")

    def test_r19_class_is_never_the_default(self):
        r = D.w_scenario().check(hold="r142")
        self.assertEqual(r["outputs"]["dolSide"]["status"], "NOT RUN")
        r = D.w_scenario().check()                                 # that file's fixture asks for r19
        self.assertTrue(any("superseded R-19 class" in x for x in r["notes"]))
        with self.assertRaises(S.InputError):
            D.w_scenario().check(hold="auto")


class TestSideFlip(unittest.TestCase):
    def test_counts(self):
        r = phase_world().check(labels={"tf": "60", "dataset": "synthetic"}, sut="SUT-P")
        f = r["side_flip"]
        self.assertTrue(f["report_only"])
        self.assertEqual((f["compared_bars"], f["side_differs"], f["side_differs_attributed"]), (160, 30, 17))
        self.assertEqual(f["side_differs_share"], round(30 / 160, 6))
        self.assertEqual(f["opposite_sides_of_price"], 17)         # 98 above, 92.5 below the close 95
        self.assertEqual((f["tf"], f["dataset"], f["sut"], f["later_start"]), ("60", "synthetic", "SUT-P", 40))
        self.assertIn("sideflip report only", S.summary(r))
        agg = S.aggregate_m20([r])
        self.assertEqual(agg["side_flip"], [f])

    def test_report_only(self):
        """The side-flip numbers gate nothing: with equal verdict inputs the report has no `pass`."""
        self.assertNotIn("pass", phase_world().check()["side_flip"])


class TestS20Titles(unittest.TestCase):
    def test_every_needed_title_is_a_contract_title(self):
        with open(CONTRACT, encoding="utf-8") as fh:
            c = json.load(fh)
        have = set(_leaves(c["probe_titles"])) | set(c["data_window_plots"])
        self.assertEqual([t for t in HR.required_titles() if t not in have], [])
        self.assertEqual([t for t in S.TITLE_TO_FIELD if t.startswith("t5 ") and t not in have], [])
        self.assertIn(S.H_TITLE, have)
        self.assertIn(S.WCAL_TITLE, have)
        # the exact R-96 titles are read as they are: no "t5 …" alias of one is mapped onto it
        for t in ("engine", "etaStarUp", "eta50Dn", "atr14", "atr200", "atrE"):
            self.assertIn(t, have)
            self.assertFalse([k for k, v in S.TITLE_TO_FIELD.items() if k.startswith("t5 ") and v == t])

    def test_settings_from_the_probe(self):
        plots = {"DOL side −1/0/+1 [K2·L4]": [0, 1], "t5 m20 H": [60, 60], "t5 CAL_W": [None, 10000], "t5 m20 st": [0, 1],
                 "t5 pUp": [0.5, 0.6]}
        r = S.load_run({"plots": plots})
        self.assertEqual((r.H, r.w_cal, r.rec["coneStatus"], r.rec["pPriorUp"]), (60, 10000, [0, 1], [0.5, 0.6]))
        with self.assertRaises(S.InputError):
            S.load_run({"plots": plots, "meta": {"H": 20}})
        with self.assertRaises(S.InputError):
            S.load_run({"plots": {**plots, "t5 m20 H": [60, 20]}})

    def test_an_argument_does_not_override_an_exported_H(self):
        w = World([Lv("X", 1, 98.0, 11)]).sim()
        for rec in (w.E, w.L):
            rec["t5 m20 H"] = [5] * len(rec["engine"])
        w.check()
        w.H = 20
        with self.assertRaises(S.InputError):
            w.check()

    def test_plots_beside_records(self):
        w = World([Lv("X", 1, 98.0, 11)]).sim()
        r = w.run("e")
        r["plots"] = {k: r["records"].pop(k) for k in list(r["records"]) if k.startswith("t5 ")}
        self.assertEqual(S.hold_missing(S.load_run(r)), [])


class TestCli(unittest.TestCase):
    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            def write(w, tag):
                out = []
                for which in ("e", "l"):
                    p = os.path.join(d, f"{tag}_{which}.json")
                    with open(p, "w", encoding="utf-8") as fh:
                        json.dump({**w.run(which), "meta": {"skip": 0 if which == "e" else w.d}}, fh)
                    out.append(p)
                return out
            w = World([Lv("X", 1, 98.0, 11)], H=10).sim()
            for f in ("t5 T hid", "t5 hCh"):
                w.L.pop(f)
            args = write(w, "a") + ["--H", "10", "--mode", "BALANCED", "--tail", "50", "--no-identity", "--whole-file",
                                    "--w-cal", "10"]
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(S.main(args), 3)
            self.assertIn("SUT-R hold pending", buf.getvalue())


def _leaves(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _leaves(v)
    elif isinstance(x, list):
        for v in x:
            yield from _leaves(v)


if __name__ == "__main__":
    unittest.main()
