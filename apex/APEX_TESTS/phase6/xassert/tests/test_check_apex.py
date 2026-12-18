"""Positive controls for apex/APEX_TESTS/phase6/check_apex.py (VALIDATION_PLAN §4.2 X-assertions, §7).

For every assertion: at least one clean fixture that must PASS and at least one planted violation that must FAIL.
Plus the frozen-plan hash guard, the ARCH strings read at run time, the red-team map and a CLI smoke.

Run:  python -I apex/APEX_TESTS/phase6/xassert/tests/test_check_apex.py      (stdlib unittest only)
"""
import contextlib
import copy
import datetime as dt
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
P6 = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, P6)
import check_apex as ca  # noqa: E402

PASS, FAIL, PARTIAL, NA, NOTRUN, NOTBUILT, OOS = ca.PASS, ca.FAIL, ca.PARTIAL, ca.NA, ca.NOTRUN, ca.NOTBUILT, ca.OOS
TM = ca.DEFAULT_TITLEMAP
A = ca.arch_strings()
UTC = dt.timezone.utc
T0 = int(dt.datetime(2024, 1, 2, 1, tzinfo=UTC).timestamp() * 1000)
HOUR = 3600000
LINE = A["not_signal_line"]
VP = os.path.join(P6, "..", "..", "APEX_KNOWLEDGE_BASE", "33_VALIDATION", "VALIDATION_PLAN.md")
VP_HASH = "95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3"


def title(role):
    return TM["plots"][role][0]


def series(n, v):
    return list(v) if isinstance(v, (list, tuple)) else [v] * n


def mk_res(n, plots=None, alerts=(), draw=None, sid="S06_fixture", tick=0.25, impl="python", times=None):
    pl = {}
    for k, v in (plots or {}).items():
        pl[title(k) if k in TM["plots"] else k] = series(n, v)
    return {"id": sid, "mintick": tick, "implementation": impl,
            "full": {"ok": True, "times": times or [T0 + HOUR * i for i in range(n)], "plots": pl,
                     "alerts": [dict(a) for a in alerts], "drawings": copy.deepcopy(draw or {})}}


def mk(n, plots=None, alerts=(), draw=None, candles=None, sid="S06_fixture", tick=0.25, impl="python", times=None,
       sc=None, tm=None):
    res = mk_res(n, plots, alerts, draw, sid, tick, impl, times)
    return ca.Run(res, tm or TM, sc or {"id": sid}, candles)


def candles(n, px=100.0, vol=1000.0, **over):
    out = [{"open": px, "high": px + 0.5, "low": px - 0.5, "close": px, "volume": vol} for _ in range(n)]
    for i, d in over.items():
        out[int(i[1:])].update(d)
    return out


def up_label(*lines, tooltip=None):
    d = {"text": "\n".join((A["label_up"] + " PDH 110.00",) + lines)}
    if tooltip is not None:
        d["tooltip"] = tooltip
    return d


def dn_label(*lines):
    return {"text": "\n".join((A["label_dn"] + " PDL 90.00",) + lines)}


def bits(*cls):
    return sum(1 << (c - 8) for c in cls)          # ARCH §20.2 R-129: bit (class - 8)


def st(v, clause=None):
    return v["clauses"][clause]["status"] if clause else v["status"]


DEFAULT = ca.Ctx()
VALERTS = ca.Ctx(variant="V-ALERTS")


# ---------------------------------------------------------------------------------------------------------------
class TestMaskContract(unittest.TestCase):
    def test_r129_bits_and_legacy_record_field(self):
        # ARCH §20.2 R-129: "s16 alMask"/"s16 alHeld" use bit (class - 8); SUT-R's "_p alert mask" uses bit (class - 1)
        r = mk(2, {"s16 alMask": [2, 0], "_p alert mask": [1 << 8, 0]})
        self.assertEqual(r.title("alert_mask"), "s16 alMask")
        self.assertEqual(r.classes(0), {9})
        r2 = mk(2, {"_p alert mask": [1 << 8, 0]})
        self.assertEqual(r2.classes(0), {9})
        r3 = mk(2, {"s16 alHeld": [1 << 6, 0]})
        self.assertEqual(r3.classes(0, "held_mask"), {14})

    def test_engine_bars_fallback_needs_atr(self):
        r = mk(5, {"confirmed": 1, "atr": [None, None, 1.0, 1.0, 1.0]})
        self.assertEqual(r.engine_bars(), [2, 3, 4])
        r2 = mk(5, {"engine": [0, 1, 0, 1, 1], "atr": [None] * 5})
        self.assertEqual(r2.engine_bars(), [1, 3, 4])


class TestFrozenPlanAndArch(unittest.TestCase):
    def test_validation_plan_head_hash(self):
        with open(VP, "rb") as f:
            head = b"".join(f.readlines()[:482])
        self.assertEqual(hashlib.sha256(head).hexdigest(), VP_HASH)

    def test_arch_strings_all_found(self):
        for k in ("tested", "tested_old", "not_signal_tooltip", "not_signal_line", "r94", "ds_sentence", "ds_old",
                  "no_target", "reached", "ds_warm", "label_up", "label_dn"):
            self.assertTrue(A[k], f"ARCH anchor {k} not found")
        self.assertEqual(set(A["caps"]), {"lines", "boxes", "labels", "polylines"})
        for slot in ("chart type", "volatility", "events", "volume", "feed"):
            self.assertTrue(A["dq_words"][slot], f"ARCH words for {slot} not found")
        self.assertEqual([w[0] for w in A["sessions"]], ["Asia", "London", "NY AM", "NY PM"])
        self.assertIn("<n>", A["ds_sentence"])

    def test_words_regex(self):
        import re
        self.assertRegex("x · ○ warming 301/513 [L1]", ca.words_regex("○ warming <n>/513 [L1]") + r"\s*$")
        self.assertIsNone(re.search(ca.words_regex("○ warming <n>/513 [L1]"), "○ warming n/513 [L1]"))


# ---------------------------------------------------------------------------------------------------------------
class TestHelpers(unittest.TestCase):
    def test_dq_slot(self):
        code = 3 * 4 + 1 * 4 ** 3
        self.assertEqual([ca.dq_slot(code, j) for j in range(6)], [0, 3, 0, 1, 0, 0])

    def test_placement(self):
        self.assertEqual(ca.placement({1, 5}, {1, 2, 3}, {3, 9}), ([5], [2], [9]))

    def test_replay_hold(self):
        lead = [1, 1, -1, -1, -1, 0, 0]
        self.assertEqual(ca.replay_hold(lead, [1] * 7, [1] * 7), [1, 1, 1, -1, -1, -1, -1])
        # shown side loses its T: the other leading side takes over at once
        self.assertEqual(ca.replay_hold([1, -1], [1, 0], [1, 1]), [1, -1])
        # no leading side: keep the shown side while its T exists, drop it when T goes
        self.assertEqual(ca.replay_hold([1, 0, 0], [1, 1, 0], [0, 0, 0]), [1, 1, 0])
        # a bar with no leading side breaks the takeover count
        self.assertEqual(ca.replay_hold([1, -1, 0, -1, -1], [1] * 5, [1] * 5), [1, 1, 1, 1, -1])

    def test_replay_class8_dedupe_and_storm(self):
        A_, B_ = (1, ("a",)), (1, ("b",))
        exp = ca.replay_class8([A_, A_, B_, A_] + [A_] * 9)
        self.assertEqual([t for t, x in enumerate(exp) if x], [0, 2, 11])   # A deferred until 10 bars after bar 0
        exp = ca.replay_class8([(1, (k,)) for k in range(12)])
        for t, x in enumerate(exp):
            if x:
                self.assertLessEqual(sum(exp[max(0, t - 4):t]), 2)
        self.assertEqual(ca.replay_class8([A_, None, A_]), [True, False, False])   # reset by a no-target bar, still deduped


# ---------------------------------------------------------------------------------------------------------------
class TestXBand(unittest.TestCase):
    def base(self, **kw):
        n = 10
        p = {"tgt_up": 110.0, "tgt_dn": None, "dist_up": 2.0, "dist_dn": None, "dol_side": 1}
        p.update(kw)
        return mk(n, p, draw={"labels": [up_label(LINE)], "lines": [{"y1": 110.0, "y2": 110.0}]})

    def test_clean(self):
        self.assertEqual(st(ca.x_band(self.base(), DEFAULT)), PASS)

    def test_retained_incumbent_reported(self):
        v = ca.x_band(self.base(dist_up=[2.0] * 5 + [6.3] * 5), DEFAULT)
        self.assertEqual(st(v), PASS)
        self.assertEqual(v["clauses"]["band"]["retained_incumbents"], 5)

    def test_planted_far_target(self):
        self.assertEqual(st(ca.x_band(self.base(dist_up=[2.0] * 6 + [7.0] + [2.0] * 3), DEFAULT)), FAIL)

    def test_planted_new_target_beyond_6(self):
        r = self.base(tgt_up=[110.0] * 5 + [111.0] * 5, dist_up=[2.0] * 5 + [6.3] * 5)
        self.assertEqual(st(ca.x_band(r, DEFAULT), "band"), FAIL)

    def test_planted_grey_label_while_shown(self):
        r = mk(10, {"tgt_up": 110.0, "tgt_dn": None, "dist_up": 2.0, "dist_dn": None, "dol_side": 1},
               draw={"labels": [up_label(LINE), {"text": A["no_target"]}], "lines": [{"y1": 110.0, "y2": 110.0}]})
        self.assertEqual(st(ca.x_band(r, DEFAULT), "no_target_label"), FAIL)


class TestXArrive(unittest.TestCase):
    def run_(self, high3):
        n = 6
        c = candles(n, px=100.0)
        c[3]["high"] = high3
        return mk(n, {"insert": [0, 0, 0, 1, 0, 0], "ins_price": [None, None, None, 110.0, None, None],
                      "ins_side": [0, 0, 0, 1, 0, 0]}, candles=c)

    def test_clean_and_equality(self):
        self.assertEqual(st(ca.x_arrive(self.run_(100.5), DEFAULT)), PASS)
        self.assertEqual(st(ca.x_arrive(self.run_(110.0), DEFAULT)), PASS)   # equality is not a trade-through

    def test_planted_one_tick_through(self):
        self.assertEqual(st(ca.x_arrive(self.run_(110.25), DEFAULT)), FAIL)


class TestXEvt(unittest.TestCase):
    def run_(self, **kw):
        n = 10
        p = {"inv": 0, "life_count_up": [0, 0, 0, 1, 0, 0, 1, 0, 0, 0], "life_count_dn": 0,
             "life_up": [0, 0, 0, 7, 0, 0, 8, 0, 0, 0], "life_dn": 0,
             "life_key_up": [None, None, None, 100, None, None, 101, None, None, None], "life_key_dn": None,
             "tgt_up": 110.0, "tgt_dn": 90.0}
        p.update(kw)
        return mk(n, p)

    def test_clean(self):
        self.assertEqual(st(ca.x_evt(self.run_(), DEFAULT)), PASS)

    def test_planted_invariant(self):
        self.assertEqual(st(ca.x_evt(self.run_(inv=[0, 0, 0, 0, 1, 0, 0, 0, 0, 0]), DEFAULT), "invariants"), FAIL)

    def test_planted_two_events_one_bar(self):
        self.assertEqual(st(ca.x_evt(self.run_(life_count_up=[0, 0, 2] + [0] * 7), DEFAULT), "one_event_per_side_bar"), FAIL)

    def test_planted_second_sweep_same_key(self):
        r = self.run_(life_up=[0, 0, 0, 7, 0, 0, 8, 0, 7, 0],
                      life_key_up=[None, None, None, 100, None, None, 101, None, 100, None])
        self.assertEqual(st(ca.x_evt(r, DEFAULT), "one_sweep_per_key"), FAIL)


class TestXMerge(unittest.TestCase):
    def run_(self, sid="S06_fixture", cand=None, **kw):
        n = 8
        p = {"tgt_up": 110.0, "tgt_dn": 90.0, "up_key": 440, "dn_key": 360, "insert": [0, 0, 1, 0, 0, 0, 0, 0],
             "ins_near": [None, None, 0.5, None, None, None, None, None]}
        p.update(kw)
        return mk(n, p, sid=sid, candles=cand)

    def test_clean(self):
        self.assertEqual(st(ca.x_merge(self.run_(), DEFAULT)), PASS)

    def test_planted_duplicate_key(self):
        self.assertEqual(st(ca.x_merge(self.run_(dn_key=[360] * 7 + [440]), DEFAULT), "no_duplicate_keys"), FAIL)

    def test_planted_creation_pair(self):
        r = self.run_(ins_near=[None, None, 0.05, None, None, None, None, None])
        self.assertEqual(st(ca.x_merge(r, DEFAULT), "creation_pairs"), FAIL)

    def test_s42_one_pool_per_level(self):
        c = candles(8, px=100.5)
        for x in c:
            x["high"], x["low"] = 100.9, 100.1
        ok = self.run_(sid="S42_fixture", cand=c, tgt_up=101.0, tgt_dn=100.0)
        self.assertEqual(st(ca.x_merge(ok, DEFAULT), "S42_pools"), PASS)
        bad = self.run_(sid="S42_fixture", cand=c, tgt_up=101.0, tgt_dn=100.0, up_key=[440, 441] * 4)
        self.assertEqual(st(ca.x_merge(bad, DEFAULT), "S42_pools"), FAIL)


class TestXLife(unittest.TestCase):
    def pair(self, other_life):
        r = mk(6, {"life_up": [0, 4, 0, 7, 0, 0], "life_dn": 0, "tgt_up": 110.0, "tgt_dn": 90.0})
        o = mk(6, {"life_up": other_life, "life_dn": 0, "tgt_up": 110.0, "tgt_dn": 90.0})
        return r, ca.Ctx(lookup=lambda kind, sid: o if kind == "pair" else None)

    def test_clean(self):
        r, ctx = self.pair([0, 4, 0, 7, 0, 0])
        self.assertEqual(st(ca.x_life(r, ctx)), PASS)

    def test_planted_divergent_sequence(self):
        r, ctx = self.pair([0, 4, 0, 0, 7, 0])
        self.assertEqual(st(ca.x_life(r, ctx)), FAIL)

    def test_needs_pair_and_scenario(self):
        r, _ = self.pair([0] * 6)
        self.assertEqual(st(ca.x_life(r, DEFAULT)), NOTRUN)
        self.assertEqual(st(ca.x_life(mk(3, {"life_up": 0, "life_dn": 0}, sid="S02_x"), DEFAULT)), NA)


class TestXLearn(unittest.TestCase):
    ROLES = ("tgt_up", "tgt_dn", "ds_up", "ds_dn", "dol_side", "rank_up", "rank_dn", "appr_up", "appr_dn", "up_key", "dn_key")

    def pair(self, **diff):
        p = {k: 1.0 for k in self.ROLES}
        q = dict(p, **diff)
        r, o = mk(5, p), mk(5, q)
        return r, ca.Ctx(lookup=lambda kind, sid: o if kind == "learn" else None)

    def test_clean(self):
        r, ctx = self.pair()
        self.assertEqual(st(ca.x_learn(r, ctx)), PASS)

    def test_planted_learner_changes_ds(self):
        r, ctx = self.pair(ds_up=[1.0, 1.0, 2.0, 1.0, 1.0])
        self.assertEqual(st(ca.x_learn(r, ctx)), FAIL)

    def test_not_run_without_learn_tag(self):
        self.assertEqual(st(ca.x_learn(mk(3, {"tgt_up": 1.0}), DEFAULT)), NOTRUN)


class TestXVolinv(unittest.TestCase):
    def pair(self, dq=256, ctrl_tgt=110.0, text="◐ volume unavailable [L1]"):
        n = 6
        c = candles(n, vol=None)
        r = mk(n, {"tgt_up": 110.0, "dq": dq}, sid="S15_fixture", candles=c, draw={"labels": [{"text": text}]})
        o = mk(n, {"tgt_up": ctrl_tgt, "dq": 0}, sid="S15c_fixture", candles=candles(n))
        return r, ca.Ctx(lookup=lambda kind, sid: o if kind == "control" else None)

    def test_clean(self):
        r, ctx = self.pair()
        self.assertEqual(st(ca.x_volinv(r, ctx)), PASS)

    def test_planted_volume_blocks(self):
        r, ctx = self.pair(dq=512)
        self.assertEqual(st(ca.x_volinv(r, ctx), "volume_degraded_not_blocked"), FAIL)

    def test_planted_price_output_changes(self):
        r, ctx = self.pair(ctrl_tgt=[110.0, 110.0, 110.0, 111.0, 110.0, 110.0])
        self.assertEqual(st(ca.x_volinv(r, ctx), "price_only_equal"), FAIL)

    def test_planted_volume_readout_without_reason(self):
        r, ctx = self.pair(text="Volume 0")
        self.assertEqual(st(ca.x_volinv(r, ctx), "volume_readouts"), FAIL)


class TestXK4(unittest.TestCase):
    """X-K4 = VP-H2: the same function runs under both ids."""

    def run_(self, reach=None, text="Reach 40% ± 6 (n 120)"):
        return mk(6, {"k4on": 0, "reach_up": reach, "reach_dn": None}, draw={"labels": [{"text": text}]})

    def test_clean(self):
        self.assertEqual(st(ca.x_k4(self.run_(), DEFAULT)), PASS)
        self.assertIn(("VP-H2", ca.x_k4), ca.SCENARIO_ASSERTIONS)

    def test_planted_reach_while_gate_off(self):
        self.assertEqual(st(ca.x_k4(self.run_(reach=[None, 0.4, None, None, None, None]), DEFAULT)), FAIL)

    def test_planted_untyped_percent(self):
        self.assertEqual(st(ca.x_k4(self.run_(text="Reach 40%"), DEFAULT), "percent_typed"), FAIL)


class TestXWarm(unittest.TestCase):
    def run_(self, label=None, **kw):
        n = 30
        p = {"ds_up": None, "ds_dn": None, "reach_up": None, "reach_dn": None, "k4on": 0, "volpct": None,
             "coverage": None, "dq": 3 * 4, "dol_side": 1, "tgt_up": 110.0, "tgt_dn": None}
        p.update(kw)
        lab = label or up_label("○ warming 30/513 [L1]", A["ds_warm"], LINE)
        return mk(n, p, draw={"labels": [lab], "lines": [{"y1": 110.0, "y2": 110.0}]})

    def test_clean(self):
        self.assertEqual(st(ca.x_warm(self.run_(), DEFAULT)), PASS)

    def test_planted_zero_while_warming(self):
        v = ca.x_warm(self.run_(volpct=[None] * 3 + [0.0] + [None] * 26), DEFAULT)
        self.assertEqual(st(v, "never_zero_while_warming"), FAIL)

    def test_planted_rank_before_513(self):
        self.assertEqual(st(ca.x_warm(self.run_(ds_up=[None] * 5 + [50.0] * 25), DEFAULT), "no_rank_no_k4_before_513"), FAIL)

    def test_planted_dq_volatility_not_warming(self):
        self.assertEqual(st(ca.x_warm(self.run_(dq=0), DEFAULT), "dq_volatility_warming"), FAIL)

    def test_planted_label_without_warming_line(self):
        v = ca.x_warm(self.run_(label=up_label("Draw Score 50", LINE)), DEFAULT)
        self.assertEqual(st(v, "warming_label_line"), FAIL)


class TestXGap(unittest.TestCase):
    def run_(self, gap):
        n = 10
        c = candles(n)
        c[5]["open"], c[5]["high"] = 110.0, 110.5
        c[7]["open"], c[7]["high"] = 104.0, 104.5   # |O - C[1]| = 4 * A[1]: a tie, flag either way
        return mk(n, {"gap": gap, "atr": 1.0}, candles=c, sc={"id": "S05_fixture", "events": {"gap_bars": [5]}},
                  sid="S05_fixture")

    def test_clean(self):
        v = ca.x_gap(self.run_([0, 0, 0, 0, 0, 1, 0, 0, 0, 0]), DEFAULT)
        self.assertEqual(st(v), PASS)
        self.assertEqual(v["planted_listing"], {"gap_bars": {5: True}})
        self.assertEqual(v["clauses"]["gap_oracle"]["near_ties"], 0)
        self.assertEqual(ca.x_gap(self.run_([0, 0, 0, 0, 0, 1, 0, 1, 0, 0]), DEFAULT)["clauses"]["gap_oracle"]["near_ties"], 1)

    def test_planted_missed_gap(self):
        self.assertEqual(st(ca.x_gap(self.run_([0] * 10), DEFAULT)), FAIL)

    def test_planted_false_gap(self):
        self.assertEqual(st(ca.x_gap(self.run_([0, 0, 1, 0, 0, 1, 0, 0, 0, 0]), DEFAULT)), FAIL)


class TestXHtfq(unittest.TestCase):
    def run_(self, q, tf="60"):
        tm = copy.deepcopy(TM)
        tm["htf_rows"] = [{"tf_minutes": 60, "q": "_p htf q 60"}]
        return mk(5, {"_p htf q 60": q}, sc={"id": "S12_fixture", "tf": tf}, sid="S12_fixture", tm=tm)

    def test_clean(self):
        self.assertEqual(st(ca.x_htfq(self.run_(0.0), DEFAULT)), PASS)

    def test_planted_row_at_chart_tf(self):
        self.assertEqual(st(ca.x_htfq(self.run_([0.0, 0.0, 1.0, 0.0, 0.0]), DEFAULT)), FAIL)

    def test_row_above_chart_tf_not_judged(self):
        self.assertEqual(st(ca.x_htfq(self.run_(1.0, tf="15"), DEFAULT)), NA)


class TestXDst(unittest.TestCase):
    start = int(dt.datetime(2024, 10, 30, 8, tzinfo=UTC).timestamp() * 1000)
    step = 30 * 60000

    def setUp(self):
        self.times = [self.start + self.step * i for i in range(8 * 48)]
        names = TM["session_bits"]
        self.order = [w for nm in names for w in A["sessions"] if w[0] == nm]
        self.sess = [ca.expected_sessions(t, self.order) for t in self.times]
        sys.path.insert(0, ca.STRESS)
        try:
            import dst_check as dc
        finally:
            sys.path.remove(ca.STRESS)
        self.dnew = dc.change([dc.trading_date(t) for t in self.times])
        self.wnew = dc.change([dc.trading_date(t).isocalendar()[:2] for t in self.times])

    def shift(self, sess, b, zone, date):
        out = list(sess)
        for i, t in enumerate(self.times):
            if dt.datetime.fromtimestamp(t / 1000, UTC).astimezone(ZoneInfo(zone)).date() == date:
                bit = (ca.expected_sessions(t, self.order, 1) >> b) & 1
                out[i] = (out[i] & ~(1 << b)) | (bit << b)
        return out

    def run_(self, sess=None, dnew=None):
        n = len(self.times)
        return mk(n, {"sess": sess or self.sess, "dnew": dnew or self.dnew, "wnew": self.wnew}, sid="S30_fixture",
                  times=self.times)

    def test_clean(self):
        self.assertEqual(st(ca.x_dst(self.run_(), DEFAULT)), PASS)

    def test_startup_gate_at_file_start_is_not_an_offset(self):
        s = list(self.sess)
        s[0] &= ~(1 << 1)
        s[1] &= ~(1 << 1)                     # London window open at file start; the probe flags it from bar 2
        self.assertEqual(self.sess[0] >> 1 & 1, 1)
        self.assertEqual(st(ca.x_dst(self.run_(s), DEFAULT)), PASS)

    def test_planted_ny_one_hour_offset(self):
        s = self.shift(self.sess, 2, "America/New_York", dt.date(2024, 11, 4))
        self.assertEqual(st(ca.x_dst(self.run_(s), DEFAULT), "D1_offset_errors"), FAIL)

    def test_planted_tokyo_moves(self):
        s = self.shift(self.sess, 0, "Asia/Tokyo", dt.date(2024, 11, 1))
        self.assertEqual(st(ca.x_dst(self.run_(s), DEFAULT), "D1_tokyo_fixed"), FAIL)

    def test_planted_day_boundary(self):
        d = list(self.dnew)
        d[100] = 1 - d[100]
        self.assertEqual(st(ca.x_dst(self.run_(dnew=d), DEFAULT), "D2_D3_boundaries"), FAIL)

    def test_other_scenarios_not_applicable(self):
        self.assertEqual(st(ca.x_dst(mk(3, {"sess": 0}, sid="S02_x"), DEFAULT)), NA)


class TestXPath(unittest.TestCase):
    def run_(self, end=105.0, q10=95.0, status=None, ne=None, sc=None, H=None):
        n = 4
        c = candles(n)
        c[3]["close"] = 105.0
        p = {"q10": q10, "q90": 115.0, "q50": 105.0, "cone_status": status or [3, 2, 0, 1],
             "n_eff": ne or [30, 15, 5, 5], "n_eff_pooled": [30, 15, 5, 12]}
        if H is not None:
            p["horizon"] = H
        return mk(n, p, candles=c, sc=sc, draw={"polylines": [{"role": "path", "points": [{"price": 100.0}, {"price": end}]}]})

    def test_clean(self):
        self.assertEqual(st(ca.x_path(self.run_(), DEFAULT)), PASS)

    def test_planted_path_end(self):
        self.assertEqual(st(ca.x_path(self.run_(end=104.0), DEFAULT), "path_end"), FAIL)

    def test_planted_quantile_order(self):
        self.assertEqual(st(ca.x_path(self.run_(q10=120.0), DEFAULT), "quantile_order"), FAIL)

    def test_q50h_against_probe_quantiles(self):
        # verifier fix: q50 is the probe's q50H (a move at H), so with q10H/q90H exported it is ordered against them,
        # never against the plotted price range
        r = self.run_()
        r.plots[title("q10H")], r.plots[title("q90H")] = [10.0] * 4, [30.0] * 4
        r.plots[title("q50")] = [20.0] * 4
        self.assertEqual(st(ca.x_path(r, DEFAULT), "quantile_order"), PASS)
        r.plots[title("q50")] = [20.0, 20.0, 31.0, 20.0]
        self.assertEqual(st(ca.x_path(r, DEFAULT), "quantile_order"), FAIL)

    def test_planted_status(self):
        self.assertEqual(st(ca.x_path(self.run_(status=[3, 2, 3, 1]), DEFAULT), "cone_status"), FAIL)

    def test_cap_reported_not_violation(self):
        v = ca.x_path(self.run_(status=[2, 2, 0, 1], sc={"id": "S06_fixture", "tf": "15"}, H=30), DEFAULT)
        self.assertEqual(st(v, "cone_status"), PASS)
        self.assertEqual(v["clauses"]["cone_status"]["capped_reported"], 1)


class TestXWhy(unittest.TestCase):
    def run_(self, why):
        return mk(10, {"tgt_up": [110.0] * 5 + [115.0] * 5, "tgt_dn": None, "why_up": why, "why_dn": 0})

    def test_clean(self):
        self.assertEqual(st(ca.x_why(self.run_([0] * 5 + [2] + [0] * 4), DEFAULT)), PASS)

    def test_planted_change_without_code(self):
        self.assertEqual(st(ca.x_why(self.run_([0] * 10), DEFAULT)), FAIL)

    def test_planted_code_7(self):
        self.assertEqual(st(ca.x_why(self.run_([0] * 5 + [2, 0, 7, 0, 0]), DEFAULT)), FAIL)


class TestXCaps(unittest.TestCase):
    def run_(self, labels=2, polylines=1, size=10, drawn=True):
        draw = {"lines": [{"y1": 110.0 if drawn else 50.0, "y2": 110.0 if drawn else 50.0}] * 3,
                "boxes": [{"top": 1.0, "bottom": 0.0}], "labels": [{"text": "x"}] * labels,
                "polylines": [{"points": []}] * polylines}
        return mk(5, {"dol_side": 1, "tgt_up": 110.0, "tgt_dn": None, "_p n pools": size}, draw=draw)

    def test_clean(self):
        self.assertEqual(st(ca.x_caps(self.run_(), DEFAULT)), PASS)

    def test_planted_labels_over_arch_worst_case(self):
        self.assertEqual(st(ca.x_caps(self.run_(labels=A["caps"]["labels"] + 1), DEFAULT), "object_counts"), FAIL)

    def test_planted_polylines(self):
        self.assertEqual(st(ca.x_caps(self.run_(polylines=9), DEFAULT), "object_counts"), FAIL)

    def test_planted_array(self):
        self.assertEqual(st(ca.x_caps(self.run_(size=100000), DEFAULT), "arrays"), FAIL)

    def test_planted_target_not_drawn(self):
        self.assertEqual(st(ca.x_caps(self.run_(drawn=False), DEFAULT), "live_target_drawn"), FAIL)


# ---------------------------------------------------------------------------------------------------------------
def alert_run(mask=None, alerts=None, held=None, dq=None, extra=None, n=12):
    p = {"dol_side": 1, "tgt_up": [110.0] * 6 + [115.0] * 6, "tgt_dn": None,
         "tt_dest_up": [0] * 6 + [7] + [0] * 5, "tt_dest_dn": 0,
         "alert_mask": mask or [0] * 6 + [bits(9)] + [0] * 5,
         "dq": dq or [0] * 8 + [64] * 4}
    if held is not None:
        p["held_mask"] = held
    p.update(extra or {})
    al = alerts if alerts is not None else [{"type": "alert", "bar": 6, "message": f"DOL target reached ▲ 110.00 · {LINE}"}]
    return mk(n, p, alerts=al)


class TestXAlert(unittest.TestCase):
    def test_clean_default(self):
        v = ca.x_alert(alert_run(), DEFAULT)
        self.assertEqual(st(v), PASS, v.get("reason"))

    def test_planted_two_bundles(self):
        al = [{"type": "alert", "bar": 6, "message": f"a · {LINE}"}, {"type": "alert", "bar": 6, "message": f"b · {LINE}"}]
        self.assertEqual(st(ca.x_alert(alert_run(alerts=al), DEFAULT), "one_bundle_per_bar"), FAIL)

    def test_planted_late_class9(self):
        m = [0] * 7 + [bits(9)] + [0] * 4
        self.assertEqual(st(ca.x_alert(alert_run(mask=m), DEFAULT), "late_events"), FAIL)

    def test_held_class9_counted_not_sent(self):
        held = [0] * 6 + [bits(9)] + [0] * 5
        self.assertEqual(st(ca.x_alert(alert_run(mask=[0] * 12, alerts=[], held=held), DEFAULT), "late_events"), PASS)
        spur = [0] * 3 + [bits(9)] + [0] * 2 + [bits(9)] + [0] * 5
        self.assertEqual(st(ca.x_alert(alert_run(mask=[0] * 12, alerts=[], held=spur), DEFAULT), "late_events"), FAIL)

    def test_planted_storm(self):
        m = [0] * 6 + [bits(9)] * 4 + [0] * 2
        self.assertEqual(st(ca.x_alert(alert_run(mask=m), DEFAULT), "no_4_of_5"), FAIL)

    def test_planted_class8_message_on_default(self):
        al = [{"type": "alert", "bar": 6, "message": f"New target ▲ 115.00 · {LINE}"}]
        self.assertEqual(st(ca.x_alert(alert_run(alerts=al), DEFAULT), "class8_off_default"), FAIL)

    def test_planted_class8_flag_on_default(self):
        m = [0] * 6 + [bits(8, 9)] + [0] * 5
        self.assertEqual(st(ca.x_alert(alert_run(mask=m), DEFAULT), "class8_off_default"), FAIL)

    def test_planted_second_alert_mentioning_provisional(self):
        # only a message that starts with the prefix is the separate provisional alert(); another one still counts
        al = [{"type": "alert", "bar": 6, "message": f"DOL target reached ▲ 110.00 · {LINE}"},
              {"type": "alert", "bar": 6, "message": f"sweep ▲ · live · provisional · {LINE}"}]
        self.assertEqual(st(ca.x_alert(alert_run(alerts=al), VALERTS), "one_bundle_per_bar"), FAIL)
        al[1]["message"] = "PROVISIONAL APEX DOL ▲ target traded through · live · provisional [L1] · " + LINE
        self.assertEqual(st(ca.x_alert(alert_run(alerts=al), VALERTS), "one_bundle_per_bar"), PASS)

    def test_planted_provisional_on_default(self):
        al = [{"type": "alert", "bar": 6, "message": f"DOL target reached ▲ 110.00 · {LINE}"},
              {"type": "alert", "bar": 9, "message": "PROVISIONAL sweep ▲ · live · provisional"}]
        self.assertEqual(st(ca.x_alert(alert_run(alerts=al), DEFAULT), "provisional_opt_in"), FAIL)
        self.assertEqual(st(ca.x_alert(alert_run(alerts=al), VALERTS), "provisional_prefix"), PASS)

    def test_planted_class14_without_transition(self):
        m = [0] * 3 + [bits(14)] + [0] * 2 + [bits(9)] + [0] * 5
        self.assertEqual(st(ca.x_alert(alert_run(mask=m), VALERTS), "class14_transitions"), FAIL)

    def test_class14_on_transition(self):
        m = [0] * 6 + [bits(9)] + [0] + [bits(14)] + [0] * 3
        self.assertEqual(st(ca.x_alert(alert_run(mask=m), VALERTS), "class14_transitions"), PASS)

    def test_planted_dedupe(self):
        m = [0, 0, bits(10), 0, 0, bits(10)] + [bits(9)] + [0] * 5
        r = alert_run(mask=m, extra={"alert_key": 77})
        self.assertEqual(st(ca.x_alert(r, VALERTS), "dedupe_10"), FAIL)
        ok = alert_run(mask=m, extra={"alert_key": [77] * 3 + [78] * 9})
        self.assertEqual(st(ca.x_alert(ok, VALERTS), "dedupe_10"), PASS)

    def test_class8_key_on_valerts(self):
        m = [bits(8)] + [0] * 5 + [bits(8, 9)] + [0] * 5
        good = alert_run(mask=m, extra={"up_key": [440] * 6 + [460] * 6, "ann8_side": 1, "ann8_key": [440] * 6 + [460] * 6})
        self.assertEqual(st(ca.x_alert(good, VALERTS), "class8_key"), PASS)
        bad = alert_run(mask=m, extra={"up_key": [440] * 6 + [460] * 6, "ann8_side": 1, "ann8_key": 440})
        self.assertEqual(st(ca.x_alert(bad, VALERTS), "class8_key"), FAIL)


def dol_run(side=None, mask=None, tt=None, up=None, ctx_labels=None, n=15):
    side = side or [1] * 11 + [-1] * 4
    p = {"lead": [1] * 10 + [-1] * 5, "dol_side": side, "tgt_up": up or [110.0] * 6 + [115.0] * 9, "tgt_dn": 90.0,
         "up_key": [440] * 6 + [460] * 9, "dn_key": 360, "tt_dest_up": tt or [0] * 6 + [7] + [0] * 8, "tt_dest_dn": 0,
         "alert_mask": mask or [bits(8)] + [0] * 5 + [bits(8, 9)] + [0] * 4 + [bits(8)] + [0] * 3}
    labels = ctx_labels or [dn_label(LINE)]
    return mk(n, p, draw={"labels": labels, "lines": [{"y1": 90.0, "y2": 90.0}]})


class TestXDol(unittest.TestCase):
    def test_clean_valerts(self):
        v = ca.x_dol(dol_run(), VALERTS)
        self.assertEqual(st(v), PASS, v.get("reason"))

    def test_default_reads_class8_off(self):
        v = ca.x_dol(dol_run(), DEFAULT)
        self.assertEqual(st(v, "class8_placement"), NA)
        self.assertIn("DEV-71", v["clauses"]["class8_placement"]["reason"])

    def test_planted_early_side_switch(self):
        v = ca.x_dol(dol_run(side=[1] * 10 + [-1] * 5), VALERTS)
        self.assertEqual(st(v, "side_hold"), FAIL)

    def test_planted_extra_class8(self):
        m = [bits(8)] + [0] * 5 + [bits(8, 9), bits(8)] + [0] * 3 + [bits(8)] + [0] * 3
        self.assertEqual(st(ca.x_dol(dol_run(mask=m), VALERTS), "class8_placement"), FAIL)

    def test_planted_class9_on_z4_crop(self):
        v = ca.x_dol(dol_run(tt=[0] * 6 + [11] + [0] * 8), VALERTS)
        self.assertEqual(st(v, "class9_placement"), FAIL)
        self.assertIn("Z4", json.dumps(v["clauses"]["class9_placement"]["examples"]))

    def test_planted_second_class9_same_target(self):
        m = [bits(8)] + [0] * 5 + [bits(9), bits(9)] + [0] * 3 + [bits(8)] + [0] * 3
        r = dol_run(mask=m, tt=[0] * 6 + [7, 7] + [0] * 7, up=[110.0] * 7 + [115.0] * 8)
        r.plots[title("up_key")] = [440] * 7 + [460] * 8
        v = ca.x_dol(r, VALERTS)
        self.assertEqual(st(v, "class9_placement"), FAIL)

    def test_reached_label_near_the_end(self):
        tt = [0] * 14 + [7]
        m = [bits(8)] + [0] * 5 + [bits(8)] + [0] * 4 + [bits(8)] + [0] * 2 + [bits(9)]
        side = [1] * 15
        up = [110.0] * 6 + [115.0] * 9
        lab_ok = [up_label(A["reached"], LINE)]
        r = dol_run(side=side, mask=m, tt=tt, up=up, ctx_labels=lab_ok)
        r.plots[title("lead")] = [1] * 15
        r.draw["lines"] = [{"y1": 115.0, "y2": 115.0}]
        self.assertEqual(st(ca.x_dol(r, DEFAULT), "reached_label"), PASS)
        r.draw["labels"] = [up_label(LINE)]
        self.assertEqual(st(ca.x_dol(r, DEFAULT), "reached_label"), FAIL)


class TestXChal(unittest.TestCase):
    def run_(self, cand, up=None, why=None):
        n = 8
        up = up or [110.0] * 5 + [120.0] * 3
        key = [440 if x == 110.0 else 480 for x in up]
        p = {"tgt_up": up, "tgt_dn": 90.0, "up_key": key, "dn_key": 360, "why_up": why or [0] * 5 + [6] + [0] * 2,
             "why_dn": 0, "cand_key_up": cand, "cand_key_dn": None,
             "cand_p_up": [0.5 if c is not None else None for c in cand], "cand_p_dn": None, "p_up": 0.3, "p_dn": 0.3}
        return mk(n, p)

    def test_clean_balanced(self):
        r = self.run_([None] * 4 + [480, 480] + [None] * 2)
        self.assertEqual(st(ca.x_chal(r, ca.Ctx())), PASS)

    def test_clean_fast(self):
        r = self.run_([None] * 5 + [480] + [None] * 2)
        self.assertEqual(st(ca.x_chal(r, ca.Ctx(variant="V-FAST"))), PASS)

    def test_planted_balanced_takeover_after_one_bar(self):
        r = self.run_([None] * 5 + [480] + [None] * 2)
        self.assertEqual(st(ca.x_chal(r, ca.Ctx())), FAIL)

    def test_planted_balanced_no_takeover_after_two_bars(self):
        r = self.run_([None] * 4 + [480, 480] + [None] * 2, up=[110.0] * 8, why=[0] * 8)
        self.assertEqual(st(ca.x_chal(r, ca.Ctx())), FAIL)

    def test_planted_fast_waits(self):
        r = self.run_([None] * 4 + [480, 480] + [None] * 2)
        self.assertEqual(st(ca.x_chal(r, ca.Ctx(variant="V-FAST"))), FAIL)


class TestVPH3(unittest.TestCase):
    def tip(self, n=72, tested=None):
        return " ".join([tested or A["tested"], A["not_signal_tooltip"], A["r94"], A["ds_sentence"].replace("<n>", str(n))])

    def run_(self, label=None, msg=None, dq=None, ds=72.0, impl="python", side=1, tgt=110.0, extra_labels=()):
        n = 10
        lab = label if label is not None else up_label("Draw Score 72", LINE, tooltip=self.tip())
        m = msg if msg is not None else f"DOL target reached ▲ 110.00 · {LINE} · ◐ event risk unknown [L1]"
        return mk(n, {"dol_side": side, "tgt_up": tgt, "tgt_dn": None, "ds_up": ds, "ds_dn": None,
                      "dq": dq or [0] * 6 + [64] * 4},
                  alerts=[{"type": "alert", "bar": 6, "message": m}], impl=impl,
                  draw={"labels": ([lab] if lab else []) + list(extra_labels), "lines": [{"y1": 110.0, "y2": 110.0}]})

    def test_clean(self):
        v = ca.vp_h3(self.run_(), DEFAULT)
        self.assertEqual(st(v), PASS, v.get("reason"))

    def test_planted_old_tested_sentence(self):
        v = ca.vp_h3(self.run_(label=up_label("Draw Score 72", LINE, tooltip=self.tip(tested=A["tested_old"]))), DEFAULT)
        self.assertEqual(st(v, "absent:tested_old"), FAIL)
        self.assertEqual(st(v, "tooltip"), FAIL)

    def test_planted_alert_without_line(self):
        v = ca.vp_h3(self.run_(msg="DOL target reached ▲ 110.00 · ◐ event risk unknown [L1]"), DEFAULT)
        self.assertEqual(st(v, "alerts_not_a_trade_signal"), FAIL)

    def test_planted_wrong_suffix(self):
        v = ca.vp_h3(self.run_(msg=f"DOL target reached ▲ 110.00 · {LINE} · ◐ volume unavailable [L1]"), DEFAULT)
        self.assertEqual(st(v, "alert_suffix"), FAIL)

    def test_suffix_worst_subsystem_ties(self):
        dq = [0] * 6 + [64 + 256] * 4        # events and volume DEGRADED: DEGRADED ties take the highest j (volume)
        ok = self.run_(dq=dq, msg=f"r · {LINE} · ◐ volume unavailable [L1]")
        self.assertEqual(st(ca.vp_h3(ok, DEFAULT), "alert_suffix"), PASS)
        bad = self.run_(dq=dq, msg=f"r · {LINE} · ◐ event risk unknown [L1]")
        self.assertEqual(st(ca.vp_h3(bad, DEFAULT), "alert_suffix"), FAIL)
        dq2 = [0] * 6 + [2 * 16 + 3 * 4] * 4  # chart type BLOCKED beats volatility WARMING
        ok2 = self.run_(dq=dq2, msg=f"r · {LINE} · {A['dq_words']['chart type'][0]}")
        self.assertEqual(st(ca.vp_h3(ok2, DEFAULT), "alert_suffix"), PASS)

    def test_planted_label_last_line(self):
        v = ca.vp_h3(self.run_(label=up_label(LINE, "Draw Score 72", tooltip=self.tip())), DEFAULT)
        self.assertEqual(st(v, "label_last_line"), FAIL)

    def test_truncated_label_not_judged(self):
        lab = {"text": (A["label_up"] + " " + "x" * 80)[:80]}
        v = ca.vp_h3(self.run_(label=lab, impl="pinets"), DEFAULT)
        self.assertEqual(st(v, "label_last_line"), NA)

    def test_planted_ds_sentence_while_warming(self):
        lab = up_label(A["ds_warm"], LINE, tooltip=self.tip())
        self.assertEqual(st(ca.vp_h3(self.run_(label=lab, ds=None), DEFAULT), "tooltip"), FAIL)
        lab2 = up_label(A["ds_warm"], LINE, tooltip=" ".join([A["tested"], A["not_signal_tooltip"], A["r94"]]))
        self.assertEqual(st(ca.vp_h3(self.run_(label=lab2, ds=None), DEFAULT), "tooltip"), PASS)

    def test_planted_grey_label_with_line(self):
        grey = {"text": A["no_target"] + "\n" + LINE}
        v = ca.vp_h3(self.run_(label=False, side=0, tgt=None, extra_labels=[grey]), DEFAULT)
        self.assertEqual(st(v, "grey_label_no_line"), FAIL)

    def test_planted_feed_words(self):
        v = ca.vp_h3(self.run_(msg=f"r · {LINE} · {A['dq_words']['feed'][0]} · ◐ event risk unknown [L1]"), DEFAULT)
        self.assertEqual(st(v, "alert_suffix"), FAIL)

    def test_suffix_on_every_line(self):
        # R-123: every line of the bundle ends with the worst words; lines are joined with a newline
        ok = f"a · {LINE} · ◐ event risk unknown [L1]\nb · {LINE} · ◐ event risk unknown [L1]"
        self.assertEqual(st(ca.vp_h3(self.run_(msg=ok), DEFAULT), "alert_suffix"), PASS)
        bad = f"a · {LINE}\nb · {LINE} · ◐ event risk unknown [L1]"
        self.assertEqual(st(ca.vp_h3(self.run_(msg=bad), DEFAULT), "alert_suffix"), FAIL)

    def test_provisional_has_no_suffix(self):
        # R-138: the provisional sweep carries no data-quality suffix, so it is not read by clause (d)
        msg = "PROVISIONAL APEX DOL ▲ target traded through · bar not closed · live · provisional [L1] · " + LINE
        self.assertNotEqual(st(ca.vp_h3(self.run_(msg=msg), DEFAULT), "alert_suffix"), FAIL)


class TestVPR6(unittest.TestCase):
    def run_(self, ranked=1, mask_extra=None, held=None):
        r = dol_run()
        n = r.n
        sel_up = [0] * n
        sel_up[3], sel_up[8] = 8, 10
        sel_dn = [0] * n
        sel_dn[4] = 9
        r.plots[title("sel_dest_up")], r.plots[title("sel_dest_dn")] = sel_up, sel_dn
        r.plots[title("sel_ranked_up")] = [ranked] * n
        r.plots[title("sel_ranked_dn")] = [1] * n
        m = list(r.plots[title("alert_mask")])
        for i, c in (mask_extra if mask_extra is not None else [(3, 10), (4, 11), (8, 12)]):
            m[i] |= 1 << (c - 8)
        r.plots[title("alert_mask")] = m
        if held is not None:
            r.plots[title("held_mask")] = held
        return r

    def test_clean(self):
        v = ca.vp_r6(self.run_(), VALERTS)
        self.assertEqual(st(v), PASS, v.get("reason"))

    def test_planted_unranked_sweep_alerted(self):
        self.assertEqual(st(ca.vp_r6(self.run_(ranked=0), VALERTS), "class10"), FAIL)

    def test_planted_missing_reclaim(self):
        self.assertEqual(st(ca.vp_r6(self.run_(mask_extra=[(3, 10), (8, 12)]), VALERTS), "class11"), FAIL)
        held = [0] * 15
        held[4] = bits(11)
        self.assertEqual(st(ca.vp_r6(self.run_(mask_extra=[(3, 10), (8, 12)], held=held), VALERTS), "class11"), PASS)

    def test_default_variant_reads_class9_only(self):
        v = ca.vp_r6(self.run_(mask_extra=[]), DEFAULT)
        self.assertEqual(st(v, "class9"), PASS)
        self.assertEqual(st(v, "class10"), NA)


# ---------------------------------------------------------------------------------------------------------------
class TestXPar(unittest.TestCase):
    def setUp(self):
        self.saved = ca.PARITY_DIR
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        ca.PARITY_DIR = self.saved

    def test_not_built(self):
        ca.PARITY_DIR = os.path.join(self.tmp, "parity")
        self.assertEqual(st(ca.x_par(mk(3, {"tgt_up": 1.0}), DEFAULT)), NOTBUILT)

    def test_delegates_to_parity_module(self):
        d = os.path.join(self.tmp, "parity")
        os.makedirs(d)
        with open(os.path.join(d, "__init__.py"), "w") as f:
            f.write("def x_par(a, b):\n    return {'status': 'PASS' if a['full']['plots'] == b['full']['plots'] else 'FAIL'}\n")
        ca.PARITY_DIR = d
        r, same, diff = mk(3, {"tgt_up": 1.0}), mk(3, {"tgt_up": 1.0}), mk(3, {"tgt_up": 2.0})
        self.assertEqual(st(ca.x_par(r, ca.Ctx(lookup=lambda k, s: same))), PASS)
        self.assertEqual(st(ca.x_par(r, ca.Ctx(lookup=lambda k, s: diff))), FAIL)
        self.assertEqual(st(ca.x_par(r, DEFAULT)), NOTRUN)


class TestScenarioDriver(unittest.TestCase):
    def test_all_ids_and_out_of_scope(self):
        v = ca.check_scenario(alert_run(), DEFAULT)
        for name, _ in ca.SCENARIO_ASSERTIONS:
            self.assertIn(name, v)
        for k in ("X-RARE", "X-PERM", "X-SCEN", "X-CONF", "X-REGIME", "X-NEUTRAL"):
            self.assertEqual(v[k]["status"], OOS)
        self.assertIn("VP-C5", v)
        for k, x in v.items():
            self.assertIn(x["status"], (PASS, FAIL, PARTIAL, NA, NOTRUN, NOTBUILT, OOS), k)

    def test_failed_run_is_not_run(self):
        r = alert_run()
        r.ok = False
        self.assertTrue(all(x["status"] == NOTRUN for x in ca.check_scenario(r, DEFAULT).values()))

    def test_checker_crash_is_a_fail(self):
        saved = ca.SCENARIO_ASSERTIONS
        try:
            ca.SCENARIO_ASSERTIONS = [("X-BOOM", lambda r, c: 1 / 0)] + [x for x in saved if x[0] in ca.VPC5]
            v = ca.check_scenario(alert_run(), DEFAULT)
            self.assertEqual(v["X-BOOM"]["status"], FAIL)
            self.assertIn("checker error", v["X-BOOM"]["reason"])
        finally:
            ca.SCENARIO_ASSERTIONS = saved


class TestXScale(unittest.TestCase):
    def runs(self, ds_c=None, form_c=None, n=100):
        out = {}
        for sid, ds, form in (("S33_a", None, None), ("S34_b", None, None), ("S35_c", ds_c, form_c)):
            p = {"tgt_up": 110.0, "tgt_dn": None, "up_kind": 3, "up_formT": form or 1000.0, "ds_up": ds or 50.0,
                 "ds_dn": None, "dist_up": 2.0, "dist_dn": None, "dol_side": 1}
            out[sid] = mk(n, p, sid=sid)
        return out

    def man(self, runs):
        return {"scenarios": [{"id": s, "group": "trio"} for s in runs]}

    def test_clean_tick_trio(self):
        r = self.runs()
        v = ca.x_scale(r, self.man(r), ca.Ctx(), TM)
        self.assertEqual(st(v, "tick_trio"), PASS)
        self.assertEqual(st(v, "exact_trio"), NOTRUN)

    def test_planted_identity_break(self):
        r = self.runs(form_c=[1000.0] * 97 + [2000.0] * 3)
        self.assertEqual(st(ca.x_scale(r, self.man(r), ca.Ctx(), TM), "tick_trio"), FAIL)

    def test_tick_trio_ds_within_one(self):
        r = self.runs(ds_c=51.0)
        self.assertEqual(st(ca.x_scale(r, self.man(r), ca.Ctx(), TM), "tick_trio"), PASS)

    def test_exact_trio(self):
        d = tempfile.mkdtemp()
        for name, ds in (("X33e_exact_fx", 50.0), ("X34e_exact_nq", 50.0), ("X35e_exact_btc", 50.0)):
            with open(os.path.join(d, name + ".json"), "w") as f:
                json.dump(mk_res(20, {"tgt_up": 110.0, "up_kind": 3, "up_formT": 1.0, "ds_up": ds, "dol_side": 1}), f)
        ctx = ca.Ctx(exact_trio=d)
        self.assertEqual(st(ca.x_scale({}, {"scenarios": []}, ctx, TM), "exact_trio"), PASS)
        with open(os.path.join(d, "X35e_exact_btc.json"), "w") as f:
            json.dump(mk_res(20, {"tgt_up": 110.0, "up_kind": 3, "up_formT": 1.0, "ds_up": [50.0] * 19 + [51.0],
                                  "dol_side": 1}), f)
        self.assertEqual(st(ca.x_scale({}, {"scenarios": []}, ctx, TM), "exact_trio"), FAIL)


# ---------------------------------------------------------------------------------------------------------------
class TestRedteam(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(ca.REDTEAM_MAP, encoding="utf-8") as f:
            cls.m = json.load(f)

    def test_sixty_tests_and_not_run_by_design(self):
        self.assertEqual(sorted(self.m["tests"], key=int), [str(i) for i in range(1, 61)])
        for t in ("57", "60"):
            self.assertFalse(self.m["tests"][t]["evaluate"])
        self.assertEqual(self.m["meta"]["vp_head482_sha256"], VP_HASH)

    def test_check_ids_known_and_struck_ids_out_of_scope(self):
        import re
        names = {n for n, _ in ca.SCENARIO_ASSERTIONS} | ca.RUNLEVEL
        for k, t in self.m["tests"].items():
            for c in t["checks"]:
                if c.get("struck"):
                    self.assertTrue(c["id"] in ca.OOS_IDS or c.get("why"), (k, c))
                    continue
                self.assertTrue(re.match(r"^C[1-9][a-d]?$", c["id"]) or c["id"] in names, (k, c))
                self.assertNotIn(c["id"], ca.OOS_IDS, (k, c))

    def test_dev56_rows_repointed(self):
        T_ = self.m["tests"]
        self.assertEqual([c["id"] for c in T_["5"]["checks"] if not c.get("struck")], ["C2c", "C3c", "C4d", "C5", "X-PATH"])
        self.assertEqual([c["id"] for c in T_["36"]["checks"] if not c.get("struck")], ["X-WHY", "X-DOL", "X-PAR"])
        self.assertIn({"id": "X-CHAL", "variant": "V-FAST"}, T_["43"]["checks"])
        self.assertEqual([c["id"] for c in T_["47"]["checks"] if not c.get("struck")], ["X-DOL", "X-ALERT"])
        self.assertIn("S43b", T_["41"]["scenarios"])
        for k in ("5", "22", "31", "35", "36", "38", "39", "41", "42", "43", "47", "48", "49", "51", "55"):
            self.assertIn("DEV-56", T_[k]["devs"], k)

    def test_rows(self):
        verd = {"tA": {"S11_x": {"X-WHY": {"status": PASS}, "X-DOL": {"status": PASS}, "X-PAR": {"status": PASS},
                                 "X-LIFE": {"status": PASS}},
                       "S06_x": {"X-PATH": {"status": PASS}, "X-LIFE": {"status": FAIL}}}}
        rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, {}, {})}
        self.assertEqual(rows[36]["result"], PASS)
        self.assertEqual(rows[19]["result"], FAIL)       # X-LIFE on S06
        self.assertEqual(rows[26]["result"], PASS)       # X-LIFE on S11 only
        self.assertEqual(rows[57]["result"], NOTRUN)
        self.assertEqual(rows[60]["result"], NOTRUN)
        self.assertEqual(rows[46]["result"], PASS)       # X-PATH on S06, S11 (X-REGIME struck)
        verd["tA"]["S11_x"]["X-DOL"] = {"status": PARTIAL}
        rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, {}, {})}
        self.assertEqual(rows[36]["result"], ca.INCOMPLETE)
        summ = {"tA": {"results": {"S11_x": {"C3_alerts": {"status": "PASS"}}}}}
        verd["tA"]["S11_x"]["X-DOL"] = {"status": PASS}
        rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, summ, {})}
        self.assertEqual(rows[42]["result"], PASS)      # X-WHY, X-LIFE, X-DOL on S11, S50 (S50 absent)
        self.assertEqual(rows[43]["result"], ca.INCOMPLETE)   # V-FAST tag not given -> NOT RUN check, others pass
        self.assertEqual(rows[12]["result"], NOTRUN)    # no C1/C2 summary for S28 etc., X-PAR absent

    def test_external_part_never_passes(self):
        verd = {"tA": {"S05_x": {"X-GAP": {"status": PASS}, "X-EVT": {"status": PASS}}}}
        summ = {"tA": {"results": {"S05_x": {"C3_alerts": {"status": "PASS"}, "C4_target_side": {"status": "PASS"}}}}}
        rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, summ, {})}
        self.assertEqual(rows[6]["result"], ca.INCOMPLETE)   # D1 weekend gaps are external

    def test_partial_aggregation(self):
        self.assertEqual(ca._agg([PARTIAL, PARTIAL]), PARTIAL)
        self.assertEqual(ca._agg([PASS, NA]), PARTIAL)
        self.assertEqual(ca._agg([NA, NA]), NA)
        self.assertEqual(ca._agg([PASS, FAIL]), FAIL)


class TestTitlemapAndCli(unittest.TestCase):
    def test_titlemap_alias_fixture(self):
        tm = ca.load_titlemap(os.path.join(HERE, "fixtures", "titlemap_alias.json"))
        self.assertEqual(tm["plots"]["dol_side"][0], "DOL side (alias)")
        self.assertIn(title("dol_side"), tm["plots"]["dol_side"])
        r = ca.Run(mk_res(3, {"DOL side (alias)": [1, 1, -1]}), tm)
        self.assertEqual(r.side(2), -1)
        self.assertEqual(tm["htf_rows"][0]["tf_minutes"], 60)

    def test_cli_smoke(self):
        d = tempfile.mkdtemp()
        tag = "fx"
        os.makedirs(os.path.join(d, "results", tag))
        res = mk_res(12, {"dol_side": 1, "tgt_up": [110.0] * 6 + [115.0] * 6, "tgt_dn": None,
                          "tt_dest_up": [0] * 6 + [7] + [0] * 5, "tt_dest_dn": 0,
                          "alert_mask": [0] * 6 + [bits(9)] + [0] * 5, "dq": [0] * 8 + [64] * 4},
                     alerts=[{"type": "alert", "bar": 6, "message": f"DOL target reached ▲ 110.00 · {LINE}"}],
                     sid="S11_fixture")
        with open(os.path.join(d, "results", tag, "S11_fixture.json"), "w") as f:
            json.dump(res, f)
        with open(os.path.join(d, "results", tag, "summary.json"), "w") as f:
            json.dump({"results": {"S11_fixture": {"C3_alerts": {"status": "PASS"}}}}, f)
        man = os.path.join(d, "manifest.json")
        with open(man, "w") as f:
            json.dump({"scenarios": [{"id": "S11_fixture"}]}, f)
        out = os.path.join(d, "out.json")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = ca.main(["--tag", tag, "--results", os.path.join(d, "results"), "--manifest", man, "--json", out,
                          "--brief", "--redteam"])
        self.assertIn(rc, (0, 1))
        with open(out) as f:
            o = json.load(f)
        v = o["verdicts"][tag]["S11_fixture"]
        self.assertEqual(v["X-WHY"]["status"], NA)          # no why roles exported in this fixture
        self.assertEqual(v["X-ALERT"]["status"], PASS)
        self.assertEqual(len(o["redteam"]), 60)
        self.assertIn("red-team tests 1-60", buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=1)
