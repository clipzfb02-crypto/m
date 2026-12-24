"""Unit tests of start_point_check.py's DEV-56 / DEV-57 P6-S1 classes (tool 3.0): the struck clauses (OUT OF SCOPE),
"DOL side" as carried hold state (R-19), the M20 binding rule ("PASS (M20 NOT RUN)"), the PC-CZ1 analogue, the
title map and ARCH §20.2 R-119's floor beside R-68's frozen reading.

SYNTHETIC record pairs only (hand-built per-bar records over hand-built bars; no market data, no SUT run).
The hold sequences are produced by this file's own simulator (`sim_hold`), written from the VALIDATION_PLAN DEV-56 (iii)
sentence, not from the tool or any SUT.

Fixture (DolPair, on test_start_point_check.Pair): n = 200, d = 10, H = 5, tail = 50 (tail window [150, 200), later
bar j0 = 140), FAST; both targets present and equal in both runs (tgtUp 100, tgtDn 90); leadSide +1, DOL side +1;
M20: S = 1, N_cov = 125, W_g = 165, rings full from later bar 0 (full for 140 >= 130 bars at j0: binds).

Run: $PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_dol.py -v
"""
from __future__ import annotations

import contextlib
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

import start_point_check as S  # noqa: E402
import test_start_point_check as B  # noqa: E402  (its synthetic Pair, bars and RMA)

NAN = float("nan")


def sim_hold(lead, has_up, has_dn, need=lambda b: 2):
    """DEV-56 (iii), independently: the leading side is shown; another leading side takes over after need(b)
    consecutive engine bars (R-19: 2), at once when nothing is shown or the shown side has no T; with no leading side
    the shown side is kept while its T exists. b = the run's own bar_index. Returns (shown, czCh, czChSide) lists."""
    shown, k, cs = 0, 0, 0
    out_s, out_k, out_c = [], [], []
    for b, L in enumerate(lead):
        has = {1: has_up[b], -1: has_dn[b], 0: False}
        if L != 0 and not has[L]:
            L = 0
        if shown == 0 or not has[shown]:
            shown, k, cs = L, 0, 0
        elif L == 0 or L == shown:
            k, cs = 0, 0
        else:
            k = k + 1 if cs == L else 1
            cs = L
            if k >= need(b):
                shown, k, cs = L, 0, 0
        out_s.append(shown)
        out_k.append(k)
        out_c.append(cs)
    return out_s, out_k, out_c


class DolPair(B.Pair):
    """B.Pair plus the DEV-56 fields; `hold()` re-derives each run's DOL side and probe counts from its own leads."""

    def __init__(self, n=200, d=10, H=5, tail=50, **kw):
        super().__init__(n=n, d=d, H=H, tail=tail, **kw)
        for rec, m in ((self.E, n), (self.L, n - d)):
            rec.update({"dolSide": [1] * m, "leadSide": [1] * m, "czCh": [0] * m, "czChSide": [0] * m,
                        "volPct": [50.0] * m, "rangeQ10": [-1.0] * m, "rangeQ90": [1.0] * m, "covHat": [0.8] * m,
                        "q10H": [-1.2] * m, "q90H": [1.2] * m, "covN": [125] * m,
                        "q10Ring": [-1.2] * m, "q50Ring": [0.0] * m, "q90Ring": [1.2] * m,
                        "nH0": [33 * H] * m, "nH1": [33 * H] * m, "nH2": [33 * H] * m})

    def hold(self, need=lambda b: 2):
        for rec in (self.E, self.L):
            up = [not _na(x) for x in rec["tgtUp"]]
            dn = [not _na(x) for x in rec["tgtDn"]]
            rec["dolSide"], rec["czCh"], rec["czChSide"] = sim_hold(rec["leadSide"], up, dn, need)
        return self

    def check(self, **kw):
        kw.setdefault("whole_file", True)
        kw.setdefault("identity", False)
        kw.setdefault("hold", "r19")                 # this file covers the superseded R-19 class (R-142: ..._hold.py)
        return super().check(**kw)


def _na(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def hook_P(bars):
    """A target hook that attributes the given earlier-run bars as R-67 P (every other disagreement unattributed)."""
    def hook(c, name, dis):
        return S.TargetAttribution({i: "P" for i in dis if i in bars and name in ("tgtUp", "tgtDn")}, {}, {}, {})
    hook.__doc__ = "test hook (P on chosen bars)"
    return hook


def dol(r):
    return r["outputs"]["dolSide"]["series"]["dolSide"]


def rows(s):
    return {row["j"]: row for row in s["disagreements"]}


def w_scenario(later_delay=None, lead_e_13=None):
    """The later run lacks T▲ on j 0..2 (W) and leads -1 there; from bar 13 both lead +1. Earlier shows +1 throughout;
    the later run shows -1 from its start and is taken over by +1 after 2 bars (bar 14), or after `later_delay`."""
    p = DolPair()
    for i in range(10, 13):
        p.la("tgtUp", i, None).la("leadSide", i, -1)
    if lead_e_13 is not None:
        p.e("leadSide", 13, lead_e_13)
    p.hold()
    if later_delay is not None:                    # a 3-bar hold in the later run: still -1 on bar 14
        p.la("dolSide", 14, -1).la("czCh", 14, 2).la("czChSide", 14, 1)
    return p


# =====================================================================================================================


class TestHoldReplay(unittest.TestCase):
    def test_two_bar_takeover(self):
        has = lambda s: True                                         # noqa: E731
        st = (1, 0, 0)
        st = S.hold_step(*st, -1, has)
        self.assertEqual(st, (1, 1, -1))                             # one bar: still +1, challenger counted
        st = S.hold_step(*st, -1, has)
        self.assertEqual(st, (-1, 0, 0))                             # second consecutive bar: -1 takes over
        st = S.hold_step(1, 1, -1, 1, has)                           # the challenge breaks off
        self.assertEqual(st, (1, 0, 0))
        st = S.hold_step(1, 1, -1, 0, has)                           # no leading side ends it too (consecutive)
        self.assertEqual(st, (1, 0, 0))

    def test_nothing_shown_takes_the_lead_at_once(self):
        self.assertEqual(S.hold_step(0, 0, 0, -1, lambda s: True), (-1, 0, 0))
        self.assertEqual(S.hold_step(0, 0, 0, 0, lambda s: True), (0, 0, 0))

    def test_shown_side_without_T_is_replaced_at_once(self):
        has = lambda s: s == -1                                      # noqa: E731
        self.assertEqual(S.hold_step(1, 0, 0, -1, has), (-1, 0, 0))
        self.assertEqual(S.hold_step(1, 0, 0, 0, has), (0, 0, 0))    # no leading side and no T: nothing shown

    def test_no_leading_side_keeps_the_shown_side_while_its_T_exists(self):
        self.assertEqual(S.hold_step(-1, 0, 0, 0, lambda s: True), (-1, 0, 0))

    def test_replay_reproduces_the_simulated_runs(self):
        p = w_scenario()
        c = S.Comparison(S.load_run(p.run("e")), S.load_run(p.run("l")), offset=p.d, H=p.H, mode="FAST",
                         range_needed=S.RANGE_PROV, w_cal=None, tail=p.tail, min_agree=0.98, tol=1e-9, codes=S.Codes())
        self.assertIsNone(S.replay_hold(c, "earlier", 12, 199))
        self.assertIsNone(S.replay_hold(c, "later", 12, 199))
        self.assertEqual(p.L["dolSide"][:5], [-1, -1, -1, -1, 1])   # j 0..3 show -1, +1 from j 4 (bar 14)

    def test_nothing_shown_and_no_T_in_the_replay(self):
        """'Nothing shown' and 'the shown side has no T' inside (i, j]: the replay switches at once."""
        p = DolPair()
        for i in range(60, 62):                                       # the earlier run loses T▲ on bars 60-61
            p.e("tgtUp", i, None).e("leadSide", i, -1)
        p.e("tgtDn", 61, None).e("leadSide", 61, 0)                   # bar 61: no T at all -> nothing shown
        p.hold()
        self.assertEqual(p.E["dolSide"][59:63], [1, -1, 0, 1])        # -1 at once, 0, then +1 at once
        r = p.check(target_hook=hook_P({60, 61}), details=20)
        s = dol(r)
        self.assertEqual(sorted(rows(s)), [50, 51])
        self.assertTrue(all(row["attributed"] for row in s["disagreements"]))   # i == j: the target's verdict (P)
        self.assertEqual(s["unattributed"]["n"], 0)


class TestDolSideClass(unittest.TestCase):
    def test_carried_hold_state_is_attributed_W(self):
        r = w_scenario().check(details=20)
        s = dol(r)
        self.assertEqual(sorted(rows(s)), [0, 1, 2, 3])
        self.assertEqual(rows(s)[3]["attributed"], "W:hold@2")       # i = bar 12 (j 2), carried to bar 13
        self.assertEqual(s["unattributed"]["n"], 0)
        self.assertTrue(s["pass"])
        self.assertEqual(s["gates"]["cap"]["non_W"], 0)

    def test_i_fails_alone(self):
        """The same carried state behind an UNATTRIBUTED target difference (j >= 13): (ii) and (iii) hold."""
        p = DolPair()
        for i in range(40, 43):
            p.la("tgtUp", i, None).la("leadSide", i, -1)
        p.hold()
        s = dol(p.check(details=20))
        self.assertEqual(sorted(rows(s)), [30, 31, 32, 33])
        self.assertTrue(all(row["attributed"] is None for row in s["disagreements"]))
        self.assertEqual(rows(s)[33]["detail"]["why"], "(i) the target difference on i is unattributed")
        s2 = dol(p.check(details=20, target_hook=hook_P({40, 41, 42})))     # the twin: the difference is P
        self.assertEqual(rows(s2)[33]["attributed"], "P:hold@32")
        self.assertEqual(s2["unattributed"]["n"], 0)

    def test_ii_fails_alone(self):
        """The earlier run has no leading side on bar 13 (its hold keeps +1, so (iii) still holds)."""
        s = dol(w_scenario(lead_e_13=0).check(details=20))
        self.assertEqual(rows(s)[3]["attributed"], None)
        self.assertEqual(rows(s)[3]["detail"]["why"], "(ii) leadSide differs on (i, j]")

    def test_iii_fails_alone(self):
        """The later run holds 3 bars: bar 13 is still reproduced, bar 14 is not."""
        s = dol(w_scenario(later_delay=3).check(details=20))
        self.assertEqual(rows(s)[3]["attributed"], "W:hold@2")
        self.assertIsNone(rows(s)[4]["attributed"])
        self.assertEqual(rows(s)[4]["detail"]["why"], "(iii) the hold replay does not reproduce the exported DOL side")

    def test_equal_target_leadSide_difference_fails_closed(self):
        """DEV-57: targets equal, the earlier run's leadSide -1 on bars 60-61 (it takes over on 61 and is taken back
        on 63): unattributed, listed, and late."""
        p = DolPair()
        p.e("leadSide", 60, -1).e("leadSide", 61, -1)
        p.hold()
        r = p.check(details=20)
        s = dol(r)
        self.assertEqual(sorted(rows(s)), [51, 52])
        self.assertEqual(s["unattributed"]["n"], 2)
        self.assertFalse(s["converge_pass"])                         # j 52 + 1 > 2·H
        self.assertFalse(s["pass"])
        eq = s["rule"]["lead_diff_equal_targets"]
        self.assertEqual([b["j"] for b in eq["bars"]], [50, 51])
        self.assertEqual(eq["bars"][0]["leadSide"], [-1, 1])
        self.assertIn("dolSide", r["failed"])

    def test_cap_not_applicable_unless_whole_file(self):
        p = w_scenario()
        r = p.check(whole_file=None)
        s = dol(r)
        self.assertEqual(s["cap_status"], "NOT APPLICABLE")
        self.assertNotIn("cap", s["gates"])
        self.assertTrue(any(x.startswith("DOL side cap NOT APPLICABLE") for x in r["incomplete"]))
        self.assertNotEqual(r["verdict"], "PASS")
        self.assertEqual(s["rule"]["break_even"]["tail_max_disagreements"], 1)    # tail 50 at 98%
        r2 = p.check(whole_file=None, file_rows=p.n)                 # the earlier run reads every row from row 0
        self.assertEqual(dol(r2)["cap_status"], "PASS")

    def test_W_carried_past_bar_13_counts_in_the_cap(self):
        """W is later bar j < 13: the hold carried from the W bar j 12 onto j 13 is attributed, but not exempt."""
        p = DolPair()
        for i in range(20, 23):                                     # later bars 10-12 (W)
            p.la("tgtUp", i, None).la("leadSide", i, -1)
        p.hold()
        s = dol(p.check(details=20))
        self.assertEqual({j: r["attributed"] for j, r in rows(s).items()},
                         {10: "W:hold@10", 11: "W:hold@11", 12: "W:hold@12", 13: "W:hold@12"})
        self.assertEqual(s["gates"]["cap"]["non_W"], 1)
        self.assertTrue(s["gates"]["cap"]["pass"])                  # 1 / 177 <= 2%

    def test_cap_counts_attributed_non_W(self):
        """P-anchored carried state on 4 bars of 177 compared bars j >= 13 (2.26%) fails the cap, whole file."""
        p = DolPair()
        for i in range(40, 43):
            p.la("tgtUp", i, None).la("leadSide", i, -1)
        p.hold()
        s = dol(p.check(target_hook=hook_P({40, 41, 42})))
        self.assertEqual(s["gates"]["cap"]["non_W"], 4)
        self.assertFalse(s["gates"]["cap"]["pass"])
        self.assertFalse(s["pass"])


class TestStruckClauses(unittest.TestCase):
    def test_out_of_scope_never_pass(self):
        p = DolPair()
        p.e("markEvt", 50, 1).e("sgState", 50, 1).e("stop", 50, 95.0).e("crrP", 50, 2.0)
        r = p.check()
        self.assertEqual(r["rule_in_force"], "dev56")
        for out in ("marker", "state", "stop", "crrP"):
            self.assertEqual(r["outputs"][out]["status"], "OUT OF SCOPE (DEV-56)")
            self.assertIsNone(r["outputs"][out]["pass"])
            self.assertNotIn(out, r["failed"])
        self.assertNotIn("series", r["outputs"]["marker"])

    def test_dev56_needs_no_struck_fields(self):
        p = DolPair()
        for f in ("markEvt", "sgState", "stop", "crrP", "reasonCode", "vState", "coneStatus"):
            del p.E[f], p.L[f]
        r = p.check()
        self.assertEqual(r["rule_in_force"], "dev56")
        self.assertTrue(r["outputs"]["dolSide"]["pass"])

    def test_legacy_only_on_request_or_without_dol_fields(self):
        p = DolPair()
        p.e("markEvt", 50, 1)
        r = p.check(rule="legacy")
        self.assertEqual(r["rule_in_force"], "legacy")
        self.assertIn("marker", r["failed"])
        self.assertIsNone(r["m20"])
        q = B.Pair()                                              # a pre-DEV-56 pair: no dolSide, no leadSide
        r2 = q.check()
        self.assertEqual(r2["rule_in_force"], "legacy")
        self.assertTrue(any("LEGACY" in n for n in r2["notes"]))
        with self.assertRaises(S.InputError):
            q.check(rule="dev56")                                 # the DEV-56 rule needs the DOL side

    def test_dev50_marker_clause_not_in_verdict(self):
        """A marker disagreement next to a P target difference moves nothing in a DEV-56 report."""
        p = DolPair()
        p.e("markEvt", 50, 1).la("tgtUp", 50, 101.0)
        r = p.check(target_hook=hook_P({50}))
        self.assertNotIn("marker", r["failed"])
        self.assertEqual(r["outputs"]["marker"]["status"], S.OUT_OF_SCOPE)


class TestM20(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(S.m20_stride(5), 1)
        self.assertEqual(S.m20_stride(30), 3)                       # Pine round(2.5) = 3, not Python's 2
        self.assertEqual(S.m20_stride(40), 3)
        self.assertEqual(S.n_cov(40, 3), 334)                       # ARCH §9: rounded up
        self.assertEqual(S.n_cov(20, 2), 250)

    def full_from(self, f0):
        p = DolPair()
        for g in ("nH0", "nH1", "nH2"):
            p.L[g] = [0] * f0 + [33 * p.H] * (len(p.L[g]) - f0)
        return p

    def test_binding_boundary(self):
        need = S.n_cov(5, 1) * 1 + 5                                # 130
        j0 = 150 - 10
        m = self.full_from(j0 - need).check()["m20"]
        self.assertTrue(m["binding"])
        self.assertEqual((m["full_since_bars"], m["status"]), (need, "PASS"))
        m = self.full_from(j0 - need + 1).check()["m20"]
        self.assertFalse(m["binding"])
        self.assertEqual((m["full_since_bars"], m["status"]), (need - 1, "PASS (M20 NOT RUN)"))
        self.assertFalse(m["pass"])

    def test_one_ring_short_does_not_bind(self):
        p = DolPair()
        p.L["nH2"][140] = 33 * p.H - 1
        m = p.check()["m20"]
        self.assertFalse(m["binding"])
        self.assertIn("not full", m["why_not_run"])

    def test_binding_pair_fails_on_disagreement(self):
        p = DolPair()
        for i in range(150, 172):                                   # 22 of 50 tail bars
            p.la("rangeQ10", i, -1.1)
        m = p.check()["m20"]
        self.assertEqual(m["status"], "FAIL")
        self.assertEqual(m["last_differing_j"], 161)

    def test_not_run_carries_share_and_last_bar(self):
        p = self.full_from(100)
        p.la("covHat", 170, 0.7)
        m = p.check()["m20"]
        self.assertEqual(m["status"], S.M20_NOT_RUN)
        self.assertEqual(m["agree_pct_min"], 98.0)
        self.assertEqual(m["last_differing_j"], 160)

    def test_no_ring_fields_is_not_run(self):
        p = DolPair()
        for g in ("nH0", "nH1", "nH2"):
            del p.E[g], p.L[g]
        m = p.check()["m20"]
        self.assertEqual(m["status"], S.M20_NOT_RUN)


class TestPassM20NotRun(unittest.TestCase):
    """Large fixture: the K4 identity runs, so a clean pair reads PASS and an M20-only gap reads PASS (M20 NOT RUN)."""

    N, H, TAIL, WCAL = 2600, 5, 1000, 30

    def pair(self, d, need=lambda b: 2, m20_full=True):
        p = DolPair(n=self.N, d=d, H=self.H, tail=self.TAIL)
        for rec in (p.E, p.L):
            m = len(rec["leadSide"])
            off = 0 if rec is p.E else d
            rec["leadSide"] = [1 if ((off + b) // 25) % 2 == 0 else -1 for b in range(m)]   # switches every 25 bars
            if not m20_full:
                for g in ("nH0", "nH1", "nH2"):
                    rec[g] = [0] * m
        return p.hold(need)

    def chk(self, p, **kw):
        kw.setdefault("identity", True)
        kw.setdefault("w_cal", self.WCAL)
        return p.check(**kw)

    def test_clean_pass_and_m20_not_run(self):
        r = self.chk(self.pair(1009))
        self.assertEqual(r["verdict"], "PASS", (r["failed"], r["incomplete"]))
        r2 = self.chk(self.pair(1009, m20_full=False))
        self.assertEqual(r2["verdict"], "PASS (M20 NOT RUN)")
        self.assertNotEqual(r2["verdict"], "PASS")
        self.assertEqual(S.EXIT[r2["verdict"]], 4)
        agg = S.aggregate_m20([{**r2, "params": {**r2["params"], "sut": "SUT-R"}}])
        self.assertFalse(agg["pass"])                               # no pair binds: the clause does not pass
        self.assertEqual(agg["per_sut"]["SUT-R"]["why"], "no pair binds")
        agg2 = S.aggregate_m20([{**x, "params": {**x["params"], "sut": "SUT-R"}} for x in (r, r2)])
        self.assertTrue(agg2["pass"])                               # one binding pair that passes

    def test_pc_cz1_analogue(self):
        """PC-CZ1: the hold length reads bar_index parity (2 or 3 bars). Only the parity-changing (full, skip 1,009)
        pair fails, on the DOL side clause alone, with every target agreeing; the clean script passes all three."""
        parity = lambda b: 2 if b % 2 == 0 else 3                   # noqa: E731
        for d in (250, 1000, 1009):
            clean = self.chk(self.pair(d))
            self.assertEqual(clean["verdict"], "PASS", (d, clean["failed"], clean["incomplete"]))
            r = self.chk(self.pair(d, need=parity), details=5)
            tg = r["outputs"]["targets"]["series"]
            self.assertTrue(all(s["mismatches"] == 0 for s in tg.values()))     # every target agrees
            if d == 1009:
                self.assertEqual(r["verdict"], "FAIL")
                self.assertEqual(r["failed"], ["dolSide"])
                s = dol(r)
                self.assertGreater(s["unattributed"]["n"], 20)
                self.assertFalse(s["tail_pass"])
                self.assertFalse(s["converge_pass"])
            else:                                                   # expected not to detect it (recorded, not a miss)
                self.assertEqual(r["verdict"], "PASS", (d, r["failed"]))


class TestR119(unittest.TestCase):
    def test_floor_never_binds_on_unit_size_bars(self):
        p = DolPair()
        p.la("dUp", 30, 1.6)                                        # one unattributed Dist difference
        s = p.check()["outputs"]["targets"]["series"]["dUp"]
        self.assertEqual(s["rule"]["r119"]["floor_binds"]["bars_n"], 0)
        self.assertFalse(s["rule"]["r119"]["differs_from_frozen"])

    def test_floor_reported_beside_the_frozen_reading(self):
        """Units of 0.01 price (a small-unit file), exports rounded to 10 decimals; the later run has no targets on
        j < 13 (W). The frozen unit identity and seed law (1e-9·U = 1e-11) fail on the rounding alone; the floored ones
        (q, 2q) hold. The floored n* (|D| <= 2q) comes before the frozen one, so the floored reading leaves the X
        differences on [n*_floored, n*_frozen) unattributed ("from n* on, X is strict"): fail-closed, reported (README
        R-119 note). The frozen verdict is never replaced."""
        n, d, k = 600, 20, 100.0
        o = B.flat_ohlc(n)
        for f in ("open", "high", "low", "close"):
            o[f] = [x / k for x in o[f]]
        c0 = 95 / k
        for i in range(d):                                          # TR 0.05 before d, 0.01 from d
            o["high"][i], o["low"][i] = c0 + 2.5 / k, c0 - 2.5 / k
        p = DolPair(n=n, d=d, ohlc=o)
        P, Q = c0 + 5 / k, c0 - 5 / k
        for rec in (p.E, p.L):
            m = len(rec["tgtUp"])
            rec["tgtUp"], rec["tgtDn"] = [P] * m, [Q] * m
            for u in ("atr14", "atr200", "atrE"):
                rec[u] = [x if _na(x) else round(x, 10) for x in rec[u]]
            rec["dUp"] = [NAN if _na(a) else round(abs(P - c0) / a, 10) for a in rec["atr14"]]
            rec["dDn"] = [NAN if _na(a) else round(abs(Q - c0) / a, 10) for a in rec["atr14"]]
        for j in range(13):
            p.L["tgtUp"][j] = p.L["tgtDn"][j] = None
        p.hold()
        r = p.check(tail=50)
        s = r["outputs"]["targets"]["series"]["dUp"]
        f = s["rule"]["r119"]
        frozen_why = s["rule"]["unattributed_why"]
        self.assertGreater(frozen_why.get("earlier unit != recomputed", 0), 0)
        self.assertGreater(frozen_why.get("seed law", 0), 0)
        self.assertEqual(set(f["unattributed_why"]), {"j >= n*"})
        self.assertLess(f["n_star"], s["rule"]["n_star"])
        self.assertGreater(f["attributed_n"], s["attributed"]["n"])
        self.assertTrue(f["differs_from_frozen"])
        for form in ("unit", "seed", "x"):
            self.assertEqual(f["floor_binds"][form]["n"], n - d)    # E > tau on every compared bar
        self.assertFalse(s["pass"])                                 # the frozen verdict stands
        self.assertIn("targets", r["failed"])

    def test_floored_unit_identity(self):
        class R:  # a stand-in R67Data
            def exported(self, run, unit):
                return [0.0100000000449]

            units = {"earlier": {"atr14": [0.01]}}
        self.assertTrue(S._unit_ok_floored(R(), "earlier", "atr14", 0))          # 4.49e-11 <= max(1e-11, 1e-10)
        self.assertFalse(S.rel_eq(0.0100000000449, 0.01))                         # the frozen form fails


class TestTitleMap(unittest.TestCase):
    def test_sutr_names_and_probe_titles(self):
        p = DolPair()
        e = p.run("e")
        e["records"] = dict(e["records"])
        e["records"]["classicSide"] = e["records"].pop("dolSide")             # SUT-R before G4
        run = S.load_run(e)
        self.assertIn("dolSide", run.rec)
        self.assertNotIn("classicSide", run.rec)
        plots = {"DOL side −1/0/+1 [K2·L4]": [1, 1], "_p leadSide": [1, -1], "_p czCh": [0, 1],
                 "_p nH g0": [5, 5], "Range coverage [R]": [0.8, 0.8], "_p FQS": [70, 70], "probe band": [2, 2]}
        run = S.load_run({"plots": plots}, title_map={"probe band": "m20Band"})
        self.assertEqual(sorted(run.rec), sorted(["dolSide", "leadSide", "czCh", "nH0", "covHat", "fqs", "m20Band"]))


class TestCLI(unittest.TestCase):
    def write(self, d, name, run, meta):
        path = os.path.join(d, name + ".json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({**run, "meta": meta}, fh)
        return path

    def test_exit_codes_rule_flags_and_aggregate(self):
        meta = {"H": 5, "mode": "FAST", "hc": {"W_cal": 10}}
        with tempfile.TemporaryDirectory() as d:
            p = DolPair(n=700)                                       # 690 bars >= W_cal + H + 513 = 528
            for g in ("nH0", "nH1", "nH2"):
                p.L[g] = [0] * len(p.L[g])
            fe = self.write(d, "e", p.run("e"), {**meta, "skip": 0})
            fl = self.write(d, "l", p.run("l"), {**meta, "skip": 10})
            out = os.path.join(d, "r.json")
            args = [fe, fl, "--tail", "50", "--quiet", "--no-identity", "--whole-file", "--hold", "r19", "--sut", "SUT-R",
                    "--out", out]
            self.assertEqual(S.main(args), 4)                       # PASS (M20 NOT RUN): never exit 0
            with open(out, encoding="utf-8") as fh:
                rep = json.load(fh)
            self.assertEqual(rep["verdict"], "PASS (M20 NOT RUN)")
            self.assertEqual(rep["params"]["sut"], "SUT-R")
            self.assertEqual(S.main(args[:-2] + ["--legacy"]), 0)    # the superseded rule, on request only
            self.assertEqual(S.main([fe, fl, "--tail", "50", "--quiet", "--no-identity", "--hold", "r19"]), 3)   # cap NOT APPLICABLE
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(S.main(["aggregate", out]), 1)
            self.assertIn("no pair binds", json.dumps(S.aggregate_m20([rep])))
            self.assertIn("M20 CLAUSE FAIL", buf.getvalue())
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                S.main([fe, fl, "--tail", "50", "--no-identity", "--whole-file", "--hold", "r19"])
            self.assertIn("OUT OF SCOPE (DEV-56)", buf.getvalue())
            self.assertIn("PASS (M20 NOT RUN)", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
