"""Positive controls for apex/APEX_TESTS/phase6/check_apex.py (VALIDATION_PLAN §4.2 X-assertions, §7).

For every assertion: at least one clean fixture that must PASS, at least one planted violation that must FAIL, and a
missing field that must give NOT RUN. The hold (X-DOL, X-HOLD), the alert classes and the label texts run on the synthetic
world of hold_fixture.py. Plus the frozen-plan hash guard, the title map against the probes, the ARCH strings read at run
time, the red-team map and a CLI smoke.

Run:  python -I apex/APEX_TESTS/phase6/xassert/tests/test_check_apex.py      (stdlib unittest only)
"""
import contextlib
import copy
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import sys
import tempfile
import unittest
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
P6 = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, P6)
sys.path.insert(0, HERE)
import check_apex as ca  # noqa: E402
import hold_fixture as hf  # noqa: E402

PASS, FAIL, PARTIAL, NA, NOTRUN, NOTBUILT, OOS = ca.PASS, ca.FAIL, ca.PARTIAL, ca.NA, ca.NOTRUN, ca.NOTBUILT, ca.OOS
TM = ca.DEFAULT_TITLEMAP
# the default map with a fixture title for every role no probe exports yet (what --titlemap would supply)
TMX = copy.deepcopy(TM)
for _k, _v in TMX["plots"].items():
    if not _v:
        _v.append("fixture " + _k)
A = ca.arch_strings()
UTC = dt.timezone.utc
T0 = int(dt.datetime(2024, 1, 2, 1, tzinfo=UTC).timestamp() * 1000)
HOUR = 3600000
LINE = A["not_signal_line"]
VP = os.path.join(P6, "..", "..", "APEX_KNOWLEDGE_BASE", "33_VALIDATION", "VALIDATION_PLAN.md")
VP_HASH = "95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3"


def title(role):
    return TMX["plots"][role][0]


def series(n, v):
    return list(v) if isinstance(v, (list, tuple)) else [v] * n


def mk_res(n, plots=None, alerts=(), draw=None, sid="S06_fixture", tick=0.25, impl="python", times=None):
    """A result JSON from {role or title: value or series}. Unless given: every bar is an engine bar, and with "dol_side"
    the shown target's fields follow it (T of its side: key 440 above, 360 below)."""
    p = dict(plots or {})
    p.setdefault("engine", 1)
    if "dol_side" in p:
        # a side without a target exports neither its price nor its key
        p.setdefault("up_key", [None if x is None else 440 for x in series(n, p.get("tgt_up"))])
        p.setdefault("dn_key", [None if x is None else 360 for x in series(n, p.get("tgt_dn"))])
        sd = series(n, p["dol_side"])
        up, dn = series(n, p.get("tgt_up")), series(n, p.get("tgt_dn"))
        pick = lambda a, b: [x if q == 1 else y if q == -1 else None for q, x, y in zip(sd, series(n, a), series(n, b))]
        for k, v in (("sh_side", sd), ("sh_price", pick(up, dn)), ("sh_key", pick(p["up_key"], p["dn_key"]))):
            p.setdefault(k, v)
    pl = {title(k) if k in TMX["plots"] else k: series(n, v) for k, v in p.items()}
    return {"id": sid, "mintick": tick, "implementation": impl,
            "full": {"ok": True, "times": times or [T0 + HOUR * i for i in range(n)], "plots": pl,
                     "alerts": [dict(a) for a in alerts], "drawings": copy.deepcopy(draw or {})}}


def mk(n, plots=None, alerts=(), draw=None, candles=None, sid="S06_fixture", tick=0.25, impl="python", times=None,
       sc=None, tm=None):
    res = mk_res(n, plots, alerts, draw, sid, tick, impl, times)
    return ca.Run(res, tm or TMX, sc or {"id": sid}, candles)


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


def bits(*cls):
    return sum(1 << (c - 8) for c in cls)          # ARCH §20.2 R-129: bit (class - 8)


def st(v, clause=None):
    return v["clauses"][clause]["status"] if clause else v["status"]


DEFAULT = ca.Ctx()
VALERTS = ca.Ctx(variant="V-ALERTS")
FAST = ca.Ctx(variant="V-FAST", class8=True)
LOCK = ca.Ctx(variant="V-ALERTS", mode="LOCK")               # R-169: no rival replaces the shown target
_W = {}


def world(**kw):
    """hold_fixture.world, cached: the clean worlds are read many times."""
    k = json.dumps(kw, sort_keys=True, default=str)
    if k not in _W:
        _W[k] = hf.world(**kw)
    return _W[k]


def run_w(source="S20", drop=(), edit=None, **kw):
    """A world as a Run: drop = titles removed, edit(result) = a planted change of the exported result."""
    keep = {k: kw.pop(k) for k in ("s16", "impl", "dumps", "sid") if k in kw}
    w = world(**kw)
    res = hf.result(w, source=source, **keep)
    for t in drop:
        res["full"]["plots"].pop(t, None)
    if edit:
        edit(res)
    return ca.Run(res, None, {"id": res["id"]}, w["candles"])


def clauses(v, status):
    return sorted(k for k, c in v["clauses"].items() if c["status"] == status)


OPEN_S20 = ("cause_3_or_4",)              # what the S20 T5 probe alone cannot decide on a clean world
NO_HELD = [f"late_events_{c}" for c in (10, 11, 12, 15, 9)]


def open_clauses(v):
    """Clauses that did not pass, but for the provisional prefix of a run that sent no provisional alert."""
    return sorted(k for k, c in v["clauses"].items() if c["status"] != PASS and (k, c["status"]) != ("provisional_prefix", NA))


# ---------------------------------------------------------------------------------------------------------------
class TestTitles(unittest.TestCase):
    """Every default title is exported by apex.json or a probe; the checker has no names of its own."""

    def exported(self):
        P5 = os.path.join(P6, "..", "phase5", "probes")
        out = set()
        with open(os.path.join(ca.STRESS, "contracts", "apex.json"), encoding="utf-8") as f:
            c = json.load(f)
        out |= set(re.findall(r'"((?:t5 |DOL side|Target|Dist|Draw Score|Reach|Range|Vol perc|K4 gate)[^"]*)"',
                              json.dumps(c, ensure_ascii=False)))
        for f in ("S20_t5_probe", "S16_alert_probe", "S17_hold_probe", "S17_text_probe"):
            with open(os.path.join(P5, f + ".pine"), encoding="utf-8") as fh:
                out |= set(re.findall(r'^\s*plot\(.*?"((?:t5|s16|h|t) [^"]+|atr14|engine)"', fh.read(), re.M))
        return out

    def test_default_titles_exist(self):
        ex = self.exported()
        self.assertGreater(len(ex), 200)
        for role, ts in TM["plots"].items():
            for t in ts:
                self.assertNotIn("_p ", t)
                self.assertTrue(t in ex or t in ("atr14", "engine"), f"{role}: {t!r} is exported by no contract or probe")
        for t in TM["size_titles"] + ca.T_NEED:
            self.assertIn(t, ex, t)
        for t in ca.H_NEED:
            self.assertIn(t, ex, t)

    def test_retired_names_are_not_read(self):
        r = ca.Run(mk_res(3, {"_p alert mask": 256, "_p shown side": 1, "K4 gate on": 1}), None)
        for role in ("alert_mask", "sh_side", "k4on"):
            self.assertIsNone(r.title(role), role)

    def test_r129_bits(self):
        # ARCH §20.2 R-129: "s16 alMask" / "s16 alHeld" use bit (class - 8)
        r = mk(2, {"s16 alMask": [2, 0], "s16 alHeld": [1 << 6, 0]})
        self.assertEqual(r.classes(0), {9})
        self.assertEqual(r.classes(0, "held_mask"), {14})

    def test_engine_bars_need_the_flag(self):
        self.assertEqual(mk(5, {"engine": [0, 1, 0, 1, 1]}).engine_bars(), [1, 3, 4])
        r = mk(5, {"atr": [None, None, 1.0, 1.0, 1.0]})
        del r.plots[title("engine")]
        self.assertRaises(ca.MissingField, r.engine_bars)


class TestMissingFieldsNotRun(unittest.TestCase):
    """An assertion whose field is missing is NOT RUN, never a pass (nor NOT APPLICABLE)."""

    def test_no_field_at_all(self):
        # the sessions, the merge pools and the volume control are read on their own scenarios only
        for sid, skip in (("S06_fixture", {"X-VOLINV", "X-DST"}), ("S30_fixture", {"X-VOLINV"}), ("S42_fixture", {"X-VOLINV", "X-DST"}),
                          ("S15_fixture", {"X-DST"}), ("S50_fixture", {"X-VOLINV", "X-DST"})):
            res = {"id": sid, "mintick": 0.25, "implementation": "pinets", "full": {"ok": True, "times": [T0 + HOUR * i for i in range(20)],
                   "plots": {}, "alerts": [], "drawings": {"labels": [], "lines": [], "boxes": [], "polylines": []}}}
            v = ca.check_scenario(ca.Run(res, None, {"id": sid}, candles(20)), DEFAULT)
            for k, x in v.items():
                if x["status"] in (OOS, NOTBUILT) or k in skip:
                    continue
                self.assertNotEqual(x["status"], FAIL, (sid, k, x))
                self.assertNotEqual(x["status"], PASS, (sid, k, x))
                if k not in ("X-LIFE",):
                    self.assertIn(x["status"], (NOTRUN, PARTIAL), (sid, k, x))

    def test_dropping_one_field_never_passes(self):
        read = {"X-DOL": ("t5 T hid", "t5 dolP1", "t5 dolWhy", "t5 czSide", "t5 T price", "t5 hStartB", "DOL side −1/0/+1 [K2·L4]", "t5 nkU3",
                          "t5 rivP", "t5 engine"),
                "X-HOLD": ("t5 T hid", "t5 dolWhy", "t5 cP pPrior", "t5 rivSide", "t5 hStartB", "t5 dolP1", "t5 engine"),
                "X-CHAL": ("t5 kCUp", "t5 pCDn", "t5 whyUp", "t5 Tu hid", "t5 pDn"),
                "X-WHY": ("t5 whyUp", "t5 whyDn", "t5 Td hid", "Target ▲ price [L1]"),
                "X-ALERT": ("t5 T hid", "s16 selTo up", "s16 selFt dn", "s16 ifvgFt up"),
                "VP-R6": ("t5 T hid", "s16 selTo dn", "s16 selRanked up", "s16 ifvg dn", "t5 dolP1")}
        for k, ts in read.items():
            self.assertEqual(open_clauses(ca.check_scenario(run_w("S17" if k in ("X-DOL", "X-HOLD") else "S20", dumps=True), VALERTS)[k]), [], k)
            for t in ts:
                # an identity is read from hid or from its triple: both go; "s16 engine" stands in for "t5 engine"
                more = (t[:-3] + "kind",) if t.endswith(" hid") else ("s16 engine",) if t == "t5 engine" else ()
                r = run_w("S20", drop=(t,) + more)
                v = ca.check_scenario(r, VALERTS)[k]
                self.assertIn(v["status"], (NOTRUN, PARTIAL), (k, t, v["status"]))
                self.assertTrue("clauses" not in v or clauses(v, NOTRUN), (k, t))
                self.assertTrue(any(x in json.dumps(v, ensure_ascii=False) for x in (t,) + more), (k, t))

    def test_missing_candles(self):
        r = run_w("S20")
        r.candles = None
        v = ca.check_scenario(r, VALERTS)
        for k in ("X-DOL", "X-HOLD", "VP-R6", "X-ALERT"):
            self.assertIn(v[k]["status"], (NOTRUN, PARTIAL), k)
        self.assertEqual(v["X-GAP"]["status"], NOTRUN)

    def test_sut_r_hold_pending_is_named(self):
        r = run_w("S20", drop=("t5 T hid", "t5 dolWhy", "t5 dolP1", "t5 czSide", "t5 T kind"))
        self.assertIn("SUT-R hold pending", json.dumps(ca.x_dol(r, DEFAULT)))

    def test_violation_wins_over_a_missing_input(self):
        self.assertEqual(ca.clause([{"x": 1}], 1, nr="a field")["status"], FAIL)
        self.assertEqual(ca.clause([], 5, nr="a field")["status"], NOTRUN)
        self.assertEqual(ca.combine({"a": ca.clause([], 1), "b": ca.clause([], 0, nr="z")})["status"], PARTIAL)
        v = ca.combine({"a": ca.clause([], 1), "b": ca.clause([], 0, na="no subject")})
        self.assertEqual(v["status"], PARTIAL)
        self.assertIn("b: NOT APPLICABLE", v["reason"])
        self.assertEqual(ca.combine({"b": ca.clause([], 0, na="no subject")})["status"], NA)


class TestFrozenPlanAndArch(unittest.TestCase):
    def test_validation_plan_head_hash(self):
        with open(VP, "rb") as f:
            head = b"".join(f.readlines()[:482])
        self.assertEqual(hashlib.sha256(head).hexdigest(), VP_HASH)

    def test_arch_strings_all_found(self):
        for k in ("tested", "tested_old", "not_signal_tooltip", "not_signal_line", "r94", "ds_sentence", "ds_old",
                  "no_target", "reached_old", "ds_warm", "ds_warm_classic", "label_up", "label_dn", "label_classic", "colour_old", "zone_old", "zone",
                  "line2", "line2_classic", "line3_other", "hold_tip", "cone_tip", "cone_92", "nonstd_label", "nonstd_words", "r7",
                  "vol_tip"):
            self.assertTrue(A[k], f"ARCH anchor {k} not found")
        self.assertEqual(set(A["caps"]), {"lines", "boxes", "labels", "polylines"})
        for slot in ("chart type", "volatility", "events", "volume", "feed"):
            self.assertTrue(A["dq_words"][slot], f"ARCH words for {slot} not found")
        self.assertEqual([w[0] for w in A["sessions"]], ["Asia", "London", "NY AM", "NY PM"])
        self.assertIn("<n>", A["ds_sentence"])
        self.assertEqual(sorted(k for k, x in A["outcome"].items() if x), [2, 3, 4, 5])
        self.assertEqual(A["outcome_reasons"], ["data gap", "too many levels nearby", "no longer valid"])
        # R-139 against the texts typed out in hold_fixture.py
        self.assertEqual(A["alertconditions"], hf.COND)

    def test_words_regex(self):
        import re
        self.assertRegex("x · ○ warming 301/513 [L1]", ca.words_regex("○ warming <n>/513 [L1]") + r"\s*$")
        self.assertIsNone(re.search(ca.words_regex("○ warming <n>/513 [L1]"), "○ warming n/513 [L1]"))


# ---------------------------------------------------------------------------------------------------------------
class TestHelpers(unittest.TestCase):
    def test_dq_slot(self):
        code = 3 * 4 + 1 * 4 ** 3
        self.assertEqual([ca.dq_slot(code, j) for j in range(6)], [0, 3, 0, 1, 0, 0])

    def test_scope_rules(self):
        # R1: the same key not within 10 engine bars; R2: at most 3 of any 5 engine bars; the late one is held, not deferred
        self.assertEqual(ca.scope_rules({0: ["a"], 10: ["a"], 11: ["a"]}), ({0, 11}, {10}))
        self.assertEqual(ca.scope_rules({k: [k] for k in range(6)}), ({0, 1, 2, 5}, {3, 4}))
        # two events on one bar: one repeats its key, the class still fires and the bar is flagged held
        self.assertEqual(ca.scope_rules({0: ["a"], 3: ["a", "b"]}), ({0, 3}, {3}))

    def test_hid_key(self):
        self.assertEqual(ca.hid_key(49901469587050), (0, 77971, 29587050))
        self.assertRaises(ca.MissingField, ca.hid_key, 2 ** 53)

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
        r = self.base(tgt_up=[110.0] * 5 + [111.0] * 5, up_key=[440] * 5 + [444] * 5, dist_up=[2.0] * 5 + [6.3] * 5)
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
    def pair(self, other_life, key=440):
        p = {"life_dn": 0, "life_key_up": key, "life_key_dn": None}
        r = mk(6, dict(p, life_up=[0, 4, 0, 7, 0, 0]))
        o = mk(6, dict(p, life_up=other_life, life_key_up=440))
        return r, ca.Ctx(lookup=lambda kind, sid: o if kind == "pair" else None)

    def test_clean(self):
        r, ctx = self.pair([0, 4, 0, 7, 0, 0])
        self.assertEqual(st(ca.x_life(r, ctx)), PASS)

    def test_planted_divergent_sequence(self):
        r, ctx = self.pair([0, 4, 0, 0, 7, 0])
        self.assertEqual(st(ca.x_life(r, ctx)), FAIL)
        r, ctx = self.pair([0, 4, 0, 7, 0, 0], key=441)
        self.assertEqual(st(ca.x_life(r, ctx)), FAIL)

    def test_needs_pair_and_scenario(self):
        r, _ = self.pair([0] * 6)
        self.assertEqual(st(ca.x_life(r, DEFAULT)), NOTRUN)
        self.assertEqual(st(ca.x_life(mk(3, {"life_up": 0, "life_dn": 0}, sid="S02_x"), DEFAULT)), NA)


class TestXLearn(unittest.TestCase):
    ROLES = ("tgt_up", "tgt_dn", "ds_up", "ds_dn", "dol_side", "up_key", "dn_key", "sh_key", "sh_price", "dolwhy", "hch",
             "cand_key_up", "cand_key_dn", "p_up", "p_dn", "flags")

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
        r, ctx = self.pair(sh_key=[1.0, 1.0, 1.0, 2.0, 1.0])          # the shown target changes, its side does not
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

    def test_planted_other_quality_slot_changes(self):
        r, ctx = self.pair(dq=256 + 64)
        self.assertEqual(st(ca.x_volinv(r, ctx), "dq_other_slots_equal"), FAIL)
        # a data-quality word under another title is compared the same way: its volume digit alone may differ
        for w, want in ((256, PASS), (256 + 4, FAIL)):
            r, ctx = self.pair()
            r.plots["s16 dqCode"] = [w] * r.n
            ctx.lookup("control", "x").plots["s16 dqCode"] = [0] * r.n
            v = ca.x_volinv(r, ctx)
            self.assertEqual((st(v, "price_only_equal"), st(v, "dq_other_slots_equal")), (PASS, want))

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

    def test_the_whitelisted_band_name(self):                       # DEV-81; ARCH §17 L-PCT
        self.assertEqual(ca.arch_strings()["band_txt"], "80% range")
        for text in ("80% range", "80% range · [R]", "H 60 · 80% range\nn 4000"):
            v = ca.x_k4(self.run_(text=text), DEFAULT)
            self.assertEqual((st(v, "percent_typed"), v["clauses"]["percent_typed"]["band_names"]), (PASS, 1), text)
        self.assertEqual(st(ca.x_k4(self.run_(text="80% range · Reach 40% ± 6 (n 120)"), DEFAULT), "percent_typed"), PASS)

    def test_planted_percent_beside_or_like_the_band_name(self):
        for text in ("180% range", "80% ranges", "80 % range", "90% range", "80%", "80% chance", "1.80% range", "−80% range",
                     "80% range · Reach 45%", "Reach 45%\n80% range"):
            self.assertEqual(st(ca.x_k4(self.run_(text=text), DEFAULT), "percent_typed"), FAIL, text)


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
        tm["htf_rows"] = [{"tf_minutes": 60, "q": "fixture htf q 60"}]
        return mk(5, {"fixture htf q 60": q}, sc={"id": "S12_fixture", "tf": tf}, sid="S12_fixture", tm=tm)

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
        mask = [d + 2 * w + 4 for d, w in zip(dnew or self.dnew, self.wnew)]      # newM and the other bits are not read
        return mk(n, {"sess": sess or self.sess, "newmask": mask}, sid="S30_fixture",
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
    def run_(self, end=105.0, q10=95.0, q10H=-10.0, status=None, raw=None, cap=0):
        n, H = 4, 20
        c = candles(n)
        c[3]["close"] = 105.0
        p = {"q10": q10, "q90": 115.0, "q50": 0.5, "q10H": q10H, "q90H": 10.0, "horizon": H, "terc": [0, 1, 2, 0],
             "cone_status": status or [3, 2, 0, 1], "cone_raw": raw or status or [3, 2, 0, 1], "cone_code": 1000 * cap,
             "nh0": [30 * H, 0, 1 * H, 5 * H], "nh1": [0, 15 * H, 1 * H, 5 * H], "nh2": [0, 0, 5 * H, 2 * H]}
        return mk(n, p, candles=c, draw={"polylines": [{"role": "path", "points": [{"price": 100.0}, {"price": end}]}]})

    def test_clean(self):
        v = ca.x_path(self.run_(), DEFAULT)
        self.assertEqual(st(v), PASS, v.get("reason"))

    def test_planted_path_end(self):
        self.assertEqual(st(ca.x_path(self.run_(end=104.0), DEFAULT), "path_end"), FAIL)

    def test_planted_quantile_order(self):
        self.assertEqual(st(ca.x_path(self.run_(q10=120.0), DEFAULT), "quantile_order"), FAIL)
        self.assertEqual(st(ca.x_path(self.run_(q10H=[-10.0, -10.0, 0.75, -10.0]), DEFAULT), "quantile_order"), FAIL)

    def test_planted_status(self):
        self.assertEqual(st(ca.x_path(self.run_(status=[3, 2, 3, 1]), DEFAULT), "cone_status"), FAIL)

    def test_cap(self):
        v = ca.x_path(self.run_(status=[2, 2, 0, 1], raw=[3, 2, 0, 1], cap=1), DEFAULT)
        self.assertEqual(st(v, "cone_status"), PASS)
        self.assertEqual(v["clauses"]["cone_status"]["capped_reported"], 1)
        # a capped status without a cap, and a cap that is not applied
        self.assertEqual(st(ca.x_path(self.run_(status=[2, 2, 0, 1], raw=[3, 2, 0, 1]), DEFAULT), "cone_status"), FAIL)
        self.assertEqual(st(ca.x_path(self.run_(cap=2), DEFAULT), "cone_status"), FAIL)


class TestXWhy(unittest.TestCase):
    def run_(self, why):
        return mk(10, {"tgt_up": [110.0] * 5 + [115.0] * 5, "tgt_dn": None, "up_key": [440] * 5 + [460] * 5, "dn_key": None,
                       "why_up": why, "why_dn": 0})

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
        return mk(5, {"dol_side": 1, "tgt_up": 110.0, "tgt_dn": None, "t5 nPool": size, "t5 ringN": 5, "t5 rN": 5}, draw=draw)

    def test_clean(self):
        v = ca.x_caps(self.run_(), DEFAULT)
        self.assertEqual(clauses(v, PASS), ["arrays", "live_target_drawn", "object_counts"])
        # the script's other collections have no exported size: that part of the clause is NOT RUN, so X-CAPS is not a PASS
        self.assertEqual(clauses(v, NOTRUN), ["arrays_not_exported"])
        self.assertEqual(st(v), PARTIAL)

    def test_planted_labels_over_arch_worst_case(self):
        self.assertEqual(st(ca.x_caps(self.run_(labels=A["caps"]["labels"] + 1), DEFAULT), "object_counts"), FAIL)

    def test_planted_polylines(self):
        self.assertEqual(st(ca.x_caps(self.run_(polylines=9), DEFAULT), "object_counts"), FAIL)

    def test_planted_array(self):
        self.assertEqual(st(ca.x_caps(self.run_(size=100000), DEFAULT), "arrays"), FAIL)

    def test_planted_target_not_drawn(self):
        self.assertEqual(st(ca.x_caps(self.run_(drawn=False), DEFAULT), "live_target_drawn"), FAIL)


# ---------------------------------------------------------------------------------------------------------------
def shift_bit(res, cl, to_held=False, bar=None, by=1):
    """Moves one event of class cl by `by` bars in the fired mask and the alertcondition records (or into the held mask)."""
    P = res["full"]["plots"]
    m = P["s16 alMask"]
    b = 1 << (cl - 8)
    i = bar if bar is not None else next(k for k, x in enumerate(m) if x and x & b and not (m[k + by] or 0) & b)
    m[i] -= b
    a = next(x for x in res["full"]["alerts"] if x["type"] == "alertcondition" and x["bar"] == i and x["title"] == hf.COND[cl][0])
    if to_held:
        P["s16 alHeld"][i] = (P["s16 alHeld"][i] or 0) | b
        res["full"]["alerts"].remove(a)
    else:
        m[i + by] = (m[i + by] or 0) + b
        a["bar"] = i + by
    return i


def add_alert(res, msg, bar=None):
    al = res["full"]["alerts"]
    bar = bar if bar is not None else next(a["bar"] for a in al if a["type"] == "alert")
    al.append({"type": "alert", "bar": bar, "message": msg})


class TestXAlert(unittest.TestCase):
    def test_clean(self):
        for ctx, kw in ((DEFAULT, {"class8_on": False}), (VALERTS, {}), (FAST, {"n_hold": 1}), (VALERTS, {"skip": (150, 151, 152, 200)})):
            v = ca.x_alert(run_w(**kw), ctx)
            self.assertEqual(open_clauses(v), [], v.get("reason"))
            if ctx is DEFAULT:
                self.assertEqual(st(v), PASS, v.get("reason"))

    def test_both_masks_absent_reads_alertconditions(self):
        v = ca.x_alert(run_w(drop=("s16 alMask", "s16 alHeld")), VALERTS)
        self.assertEqual(clauses(v, FAIL), [])
        # the fired events are judged from the records, but the held flag DEV-58 asks for is not on the run
        self.assertEqual(open_clauses(v), sorted(NO_HELD), v.get("reason"))
        self.assertIn("s16 alHeld", v["clauses"]["late_events_9"]["reason"] if "reason" in v["clauses"]["late_events_9"]
                      else json.dumps(v["clauses"]["late_events_9"]))
        # SUT-R with neither the mask nor any record: nothing says whether a class fired

        def none(res):
            res["full"]["alerts"] = []
        v = ca.x_alert(run_w(drop=("s16 alMask", "s16 alHeld"), edit=none), VALERTS)
        self.assertEqual(st(v, "dedupe_10"), NOTRUN)

    def test_planted_two_bundles(self):
        r = run_w(edit=lambda x: add_alert(x, "b · " + LINE))
        self.assertEqual(st(ca.x_alert(r, VALERTS), "one_bundle_per_bar"), FAIL)

    def test_planted_late_event_per_class(self):
        for c in (9, 10, 11, 12, 15):
            v = ca.x_alert(run_w(edit=lambda x: shift_bit(x, c)), VALERTS)
            self.assertEqual(st(v, f"late_events_{c}"), FAIL, c)

    def test_planted_event_flagged_held_without_a_rule(self):
        for c in (9, 10, 15):
            v = ca.x_alert(run_w(edit=lambda x: shift_bit(x, c, to_held=True)), VALERTS)
            self.assertEqual(st(v, f"late_events_{c}"), FAIL, c)

    def test_planted_held_event_not_flagged(self):
        def edit(res):
            h = res["full"]["plots"]["s16 alHeld"]
            i = next(k for k, x in enumerate(h) if x and x & 4)
            h[i] -= 4
        self.assertEqual(st(ca.x_alert(run_w(edit=edit), VALERTS), "late_events_10"), FAIL)

    def test_planted_storm(self):
        def edit(res):
            for i in range(200, 204):
                res["full"]["plots"]["s16 alMask"][i] |= 1 << 7
        self.assertEqual(st(ca.x_alert(run_w(edit=edit), VALERTS), "no_4_of_5"), FAIL)

    def test_planted_mask_without_alertcondition(self):
        def edit(res):
            al = res["full"]["alerts"]
            al.remove(next(a for a in al if a.get("title") == hf.COND[11][0]))
        self.assertEqual(st(ca.x_alert(run_w(edit=edit), VALERTS), "alertcondition_matches_mask"), FAIL)

    def test_planted_dedupe(self):
        def edit(res):                      # the held repeats of class 10 are sent after all
            P = res["full"]["plots"]
            for i, h in enumerate(P["s16 alHeld"]):
                if h and h & 4:
                    P["s16 alMask"][i] |= 4
        self.assertEqual(st(ca.x_alert(run_w(edit=edit), VALERTS), "dedupe_10"), FAIL)

    def test_planted_class8_message_on_default(self):
        self.assertEqual(st(ca.x_alert(run_w(), DEFAULT), "class8_off_default"), FAIL)
        # DEV-71 is about messages: the class 8 flag and its alertcondition() are not gated by the toggle
        v = ca.x_alert(run_w(class8_on=False), DEFAULT)
        self.assertEqual(st(v, "class8_off_default"), PASS)

    def test_planted_second_alert_mentioning_provisional(self):
        # only a message that starts with the prefix is the separate provisional alert(); another one still counts
        r = run_w(edit=lambda x: add_alert(x, "sweep ▲ · live · provisional · " + LINE))
        self.assertEqual(st(ca.x_alert(r, VALERTS), "one_bundle_per_bar"), FAIL)
        self.assertEqual(st(ca.x_alert(r, VALERTS), "provisional_prefix"), FAIL)
        r = run_w(edit=lambda x: add_alert(x, "PROVISIONAL APEX DOL ▲ target traded through · live · provisional [L1] · " + LINE))
        v = ca.x_alert(r, VALERTS)
        self.assertEqual((st(v, "one_bundle_per_bar"), st(v, "provisional_prefix")), (PASS, PASS))
        self.assertEqual(st(ca.x_alert(r, DEFAULT), "provisional_opt_in"), FAIL)

    def test_class14(self):
        def move(res):
            shift_bit(res, 14, by=5)
        self.assertEqual(st(ca.x_alert(run_w(edit=move), VALERTS), "class14_transitions"), FAIL)

        def recover(res):                   # events OK from bar 150, DEGRADED again from bar 160: a second transition
            for i in range(150, 160):
                res["full"]["plots"]["t5 dqCode"][i] = 0
        self.assertEqual(st(ca.x_alert(run_w(edit=recover), VALERTS), "class14_transitions"), FAIL)

    def test_class13(self):
        def fire(res):
            res["full"]["plots"]["s16 alMask"][200] |= 1 << 5
        self.assertEqual(st(ca.x_alert(run_w(edit=fire), VALERTS), "late_events_13"), FAIL)   # no event list on the run

        def with_list(res):
            fire(res)
            res["full"]["plots"]["t5 dqCode"] = [0 if x is not None else None for x in res["full"]["plots"]["t5 dqCode"]]
        v = ca.x_alert(run_w(edit=with_list), VALERTS)
        self.assertEqual((st(v, "late_events_13"), st(v, "dedupe_10")), (NOTRUN, NOTRUN))

    def test_class8_key(self):
        def edit(res):
            a = res["full"]["plots"]["s16 ann8 keyTk"]
            i = next(k for k, x in enumerate(a) if x is not None)
            a[i] += 1
        self.assertEqual(st(ca.x_alert(run_w(edit=edit), VALERTS), "class8_key"), FAIL)


# R-142 / R-144 defects built into the world, and the X-DOL / X-HOLD clauses that must fail
HOLD_PLANTS = {
    "n_hold_plus_1": ("replaced_after_n_hold", "bars_behind"), "n_hold_minus_1": ("replaced_after_n_hold", "no_two_replacements"),
    "delta_015": ("replaced_after_n_hold",), "count_reset_on_new_rival": ("bars_behind",), "zone_at_midpoint": ("causes",),
    "equality_hit": ("causes",), "no_dolhit": ("reached_never_again",), "band_6": (), "time_exit": (), "reads_trend": (),
    "why_missing": ("causes",)}
TIE = {"path": [(80000, 80001, 79999, 80000)] * 130, "objs": [(100, 1, 0, 80020, 10), (100, -1, 0, 79980, 10)]}


class TestXDol(unittest.TestCase):
    def test_clean(self):
        for kw, ctx in (({}, VALERTS), ({"n_hold": 1}, FAST), ({"n_hold": math.inf}, LOCK), ({"skip": (140, 141, 260)}, VALERTS),
                        ({"seed": 11}, VALERTS), (TIE, VALERTS)):
            v = ca.x_dol(run_w("S17", dumps=True, **kw), ctx)
            self.assertEqual(st(v), PASS, v.get("reason"))
            self.assertEqual(v["clauses"]["hold_replay"]["replay"]["source"], "S17")
            # the S20 T5 probe alone: the same replay from the near sets, the keys and the candles; no flag events
            v = ca.x_dol(run_w("S20", dumps=True, **kw), ctx)
            left = v["clauses"]["hold_replay"]["replay"]["cause_3_4_undecided"]
            self.assertEqual(clauses(v, NOTRUN), ["cause_3_or_4"] * bool(left) + ["hold_flag_events"])
            self.assertEqual(clauses(v, FAIL), [])
            self.assertEqual(v["clauses"]["hold_replay"]["replay"]["source"], "S20")

    def test_the_fixture_is_not_trivial(self):
        v = ca.x_dol(run_w("S17"), VALERTS)["clauses"]
        why = v["hold_replay"]["replay"]["causes"]
        self.assertTrue(all(why.get(w, 0) > 0 for w in (1, 2, 4, 5)), why)
        self.assertGreater(v["hold_replay"]["replay"]["flagged_T_bars"], 10)
        self.assertGreater(v["class9_placement"]["triggers"], 20)
        w = world()
        self.assertTrue(any(cur is not None and cur.zone for _, cur, _, _ in w["log"]))
        # R-142: the shown target is not always T of its side
        P = w["plots"]
        off = [i for i in range(w["n"]) if P["t5 T hid"][i] not in (None, P["t5 Tu hid"][i], P["t5 Td hid"][i])]
        self.assertGreater(len(off), 5)

    def test_planted_hold_defects(self):
        for p in HOLD_PLANTS:
            for src in ("S20", "S17"):
                v = ca.x_dol(run_w(src, plant=p), VALERTS)
                self.assertEqual(st(v, "hold_replay"), FAIL, (p, src))

    def test_test31_equal_priors(self):
        # red-team test 31: equal priors start the nearer target, equal distances the upper one
        r = run_w("S20", **TIE)
        self.assertEqual({r.side(i) for i in r.engine_bars()}, {1})
        v = ca.x_dol(run_w("S20", plant="start_not_nearest", **TIE), VALERTS)
        self.assertEqual(st(v, "hold_replay"), FAIL)

    def test_planted_wrong_mode(self):
        self.assertEqual(st(ca.x_dol(run_w("S20", n_hold=1), VALERTS), "hold_replay"), FAIL)
        self.assertEqual(st(ca.x_dol(run_w("S20"), FAST), "hold_replay"), FAIL)
        self.assertEqual(st(ca.x_dol(run_w("S20"), LOCK), "hold_replay"), FAIL)
        self.assertEqual(st(ca.x_dol(run_w("S20", n_hold=math.inf), VALERTS), "hold_replay"), FAIL)

    def test_planted_flag_events(self):
        def edit(res):
            c = res["full"]["plots"]["h c9raw"]
            c[c.index(1)] = 0
        self.assertEqual(st(ca.x_dol(run_w("S17", edit=edit), VALERTS), "hold_flag_events"), FAIL)

    def test_planted_hch(self):
        def edit(res):
            c = res["full"]["plots"]["t5 hCh"]
            c[c.index(1)] = 0
        self.assertEqual(st(ca.x_dol(run_w("S20", edit=edit), VALERTS), "hold_replay"), FAIL)

    def test_undecided_removal_is_reported_not_failed(self):
        # beyond 6.6 ATR the S20 near set cannot tell "removed" (3) from "left the band" (4)
        def edit(res):
            P = res["full"]["plots"]
            i = next(k for k in range(1, len(P["t5 dolWhy"])) if P["t5 dolWhy"][k] == 4 and P["t5 dolWhy"][k - 1] != 4)
            while i < len(P["t5 dolWhy"]) and P["t5 dolWhy"][i] == 4:
                P["t5 dolWhy"][i] = 3
                i += 1
        v = ca.x_dol(run_w("S20", edit=edit), VALERTS)
        self.assertNotEqual(st(v, "hold_replay"), FAIL)
        self.assertTrue(v["clauses"]["hold_replay"]["replay"]["cause_3_4_undecided_bars"])
        # it is NOT RUN whichever of the two codes the engine wrote, so a wrong one can never sit under a PASS
        self.assertEqual(st(v, "cause_3_or_4"), NOTRUN)
        self.assertEqual(st(ca.x_hold(run_w("S20", edit=edit), VALERTS), "cause_3_or_4"), NOTRUN)
        self.assertEqual(st(ca.x_dol(run_w("S20"), VALERTS), "cause_3_or_4"), NOTRUN)
        v = ca.x_dol(run_w("S17", edit=edit), VALERTS)         # h Pv live decides it
        self.assertNotIn("cause_3_or_4", v["clauses"])

    def test_planted_dol_side(self):
        def edit(res):
            P = res["full"]["plots"]["DOL side −1/0/+1 [K2·L4]"]
            P[200] = -P[200]
        self.assertEqual(st(ca.x_dol(run_w("S20", edit=edit), VALERTS), "dol_side"), FAIL)

    def test_planted_drawn_dol(self):
        def moved(res):
            for l in res["full"]["drawings"]["lines"]:
                l["y1"] = l["y2"] = l["y1"] + 5
            for b in res["full"]["drawings"]["boxes"]:
                b["top"], b["bottom"] = b["top"] + 50, b["bottom"] + 50
        self.assertEqual(st(ca.x_dol(run_w("S20", edit=moved), VALERTS), "drawn_dol"), FAIL)

        def grey(res):
            res["full"]["drawings"]["labels"] = [{"text": A["no_target"]}]
        self.assertEqual(st(ca.x_dol(run_w("S20", edit=grey), VALERTS), "drawn_dol"), FAIL)

        def two(res):
            res["full"]["drawings"]["labels"] *= 2
        self.assertEqual(st(ca.x_dol(run_w("S20", edit=two), VALERTS), "drawn_dol"), FAIL)

    def test_no_target_at_the_end(self):
        r = run_w("S20", levels=False, n=140)
        v = ca.x_dol(r, VALERTS)
        self.assertEqual(clauses(v, FAIL), [])
        self.assertEqual(st(v, "drawn_dol"), PASS)
        self.assertEqual(st(ca.x_hold(r, VALERTS), "causes"), NA)

    def test_class8(self):
        self.assertEqual(st(ca.x_dol(run_w("S20", class8_on=False), DEFAULT), "class8_placement"), NA)
        for held in (False, True):
            v = ca.x_dol(run_w("S20", edit=lambda x: shift_bit(x, 8, to_held=held)), VALERTS)
            self.assertEqual(st(v, "class8_placement"), FAIL)

    def test_planted_class9(self):
        for p in ("class9_at_zone_midpoint", "class9_twice", "class9_next_bar", "zone_at_midpoint", "equality_hit"):
            for drop in ((), ("s16 alMask", "s16 alHeld")):         # from the mask, and from the alertcondition() records
                v = ca.x_dol(run_w("S20", plant=p, drop=drop), VALERTS)
                self.assertEqual(st(v, "class9_placement"), FAIL, (p, drop))

    def test_planted_outcome_line(self):
        def end(txt):
            def edit(res):
                res["full"]["drawings"]["labels"][0]["text"] = txt
            return edit
        w = world()
        i, cur, prev, why = next(x for x in w["log"][5:] if x[1] is not x[2] and x[3] == 2 and x[1] is not None)
        cut = {k: v[: i + 1] for k, v in w["plots"].items()}

        def upto(txt):                      # the same world ending on the bar of the change
            def edit(res):
                F = res["full"]
                F["plots"], F["times"] = copy.deepcopy(cut), F["times"][: i + 1]
                F["alerts"] = [a for a in F["alerts"] if a["bar"] <= i]
                F["drawings"]["labels"] = [{"text": txt}]
            return edit
        good = w["dumps"][i]
        self.assertIn("reached ✓ [L1]", good)
        for txt, want in ((good, PASS), (good.replace("reached ✓", "Reached ✓"), FAIL), (good.replace("reached ✓", "dropped (no longer valid)"), FAIL),
                          (re.sub("previous: .*\n", "", good), FAIL)):
            r = run_w("S20", edit=upto(txt))
            r.candles = r.candles[: i + 1]
            self.assertEqual(st(ca.x_dol(r, VALERTS), "outcome_line"), want, txt)
        # a label cut at 80 characters by run_stress.mjs is NOT RUN
        r = run_w("S20", impl="pinets", edit=upto(good[:80]))
        r.candles = r.candles[: i + 1]
        self.assertEqual(st(ca.x_dol(r, VALERTS), "outcome_line"), NOTRUN)

    def test_outcome_line_never_captured_is_not_run(self):
        # only the end label is there, bars after the last change: nothing shows that the line is ever drawn
        w = world()
        ends = [x[0] for x in w["log"] if x[1] is not x[2] and x[2] is not None]
        self.assertGreater(w["log"][-1][0] - ends[-1], 0)
        self.assertEqual(st(ca.x_dol(run_w("S20"), VALERTS), "outcome_line"), NOTRUN)
        self.assertEqual(st(ca.x_dol(run_w("S20", dumps=True), VALERTS), "outcome_line"), PASS)

    def test_planted_outcome_line_kept_too_long(self):
        def edit(res):                      # the S17 text probe's dumps: the line stays on a 4th engine bar
            w = world()
            i = next(x[0] for x in w["log"] if x[1] is not x[2] and x[2] is not None and all(
                y[1] is x[1] for y in w["log"] if x[0] < y[0] <= x[0] + 4))
            line = next(q for q in w["dumps"][i].split("\n") if q.startswith("previous:"))
            a = next(a for a in res["full"]["alerts"] if a["message"].startswith(f"HTX|{i + 3}|"))
            a["message"] = a["message"].replace("\nnot a trade", f"\n{line}\nnot a trade")
        self.assertEqual(st(ca.x_dol(run_w("S20", dumps=True), VALERTS), "outcome_line"), PASS)
        self.assertEqual(st(ca.x_dol(run_w("S20", dumps=True, edit=edit), VALERTS), "outcome_line"), FAIL)


class TestXHold(unittest.TestCase):
    def test_clean(self):
        for kw, ctx in (({}, DEFAULT), ({"n_hold": 1}, ca.Ctx(variant="V-FAST")), ({"seed": 9}, DEFAULT), ({"skip": (140, 141, 260)}, DEFAULT)):
            for src in ("S20", "S17"):
                v = ca.x_hold(run_w(src, **kw), ctx)
                self.assertEqual([c for c in open_clauses(v) if src == "S17" or c not in OPEN_S20], [], (kw, src, v.get("reason")))
                self.assertEqual(len([c for c in v["clauses"] if c not in OPEN_S20]), 6)
        self.assertGreater(v["clauses"]["replaced_after_n_hold"]["checked"], 5)
        self.assertGreater(v["clauses"]["reached_never_again"]["checked"], 5)

    def test_from_the_hold_probe_alone(self):
        t5 = [t for t in world()["plots"] if t.startswith("t5 ") and t != "t5 engine"]
        v = ca.x_hold(run_w("S17", drop=t5 + ["t5 engine"]), DEFAULT)
        self.assertEqual(clauses(v, FAIL), [])
        self.assertEqual(st(v), PASS, v.get("reason"))

    def test_planted_defects(self):
        for p, want in HOLD_PLANTS.items():
            v = ca.x_hold(run_w("S20", plant=p), DEFAULT)
            self.assertEqual(st(v), FAIL, p)
            self.assertIn("reads_only_its_inputs", clauses(v, FAIL), p)
            for k in want:
                self.assertIn(k, clauses(v, FAIL), p)

    def test_planted_unexplained_change(self):
        def edit(res):
            w = res["full"]["plots"]["t5 dolWhy"]
            for i, x in enumerate(w):
                if x == 5:
                    w[i] = 0
        self.assertEqual(st(ca.x_hold(run_w("S20", edit=edit), DEFAULT), "causes"), FAIL)

    def test_planted_cause_code_drifts(self):
        def edit(res):
            w = res["full"]["plots"]["t5 dolWhy"]
            i = next(k for k in range(150, 400) if w[k] == w[k - 1] == 2 and res["full"]["plots"]["t5 T hid"][k] == res["full"]["plots"]["t5 T hid"][k - 1])
            w[i] = 3
        self.assertEqual(st(ca.x_hold(run_w("S20", edit=edit), DEFAULT), "causes"), FAIL)

    def test_lock(self):
        """R-169 (f): in LOCK a rival's lead has no limit and a cause-5 change is a defect, also where the lead is unknown."""
        for src in ("S20", "S17"):
            r = run_w(src, n_hold=math.inf)
            self.assertNotIn(5, r.plots["t5 dolWhy"])
            self.assertGreater(max(x or 0 for x in r.plots["t5 hCh"]), 2)      # a rival led for more than N_hold bars
            v = ca.x_hold(r, LOCK)
            nothing = {"bars_behind", "no_two_replacements", "replaced_after_n_hold"}      # no replacement: not applicable
            self.assertEqual({k for k in nothing if st(v, k) == NA}, nothing)
            self.assertEqual([c for c in open_clauses(v) if c not in OPEN_S20 and c not in nothing], [], (src, v.get("reason")))
            json.dumps(v, allow_nan=False)                                     # the report stays valid JSON
            # the same world read as BALANCED: the missing replacements fail
            self.assertIn("bars_behind", clauses(ca.x_hold(r, VALERTS), FAIL))
            for kw in ({}, {"n_hold": 1}, {"plant": "n_hold_plus_1"}):
                bad = clauses(ca.x_hold(run_w(src, **kw), LOCK), FAIL)
                for k in ("replaced_after_n_hold", "no_two_replacements", "reads_only_its_inputs"):
                    self.assertIn(k, bad, (src, kw))

        def one(res):                                                          # a single replacement, its prior not exported
            P = res["full"]["plots"]
            i = next(k for k in range(150, 400) if P["t5 T hid"][k] is not None and P["t5 T hid"][k - 1] is not None
                     and P["t5 T hid"][k] != P["t5 T hid"][k - 1])
            P["t5 dolWhy"][i] = 5
        self.assertIn("no_two_replacements", clauses(ca.x_hold(run_w("S20", n_hold=math.inf, edit=one), LOCK), FAIL))

    def test_unknown_mode(self):
        self.assertEqual(st(ca.x_hold(run_w("S20"), ca.Ctx(mode="CUSTOM"))), NOTRUN)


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

    def test_lock_keeps_n_ch_2(self):                                        # R-169 (f)
        two, one = self.run_([None] * 4 + [480, 480] + [None] * 2), self.run_([None] * 5 + [480] + [None] * 2)
        self.assertEqual((st(ca.x_chal(two, LOCK)), st(ca.x_chal(one, LOCK))), (PASS, FAIL))

    def test_planted_balanced_takeover_after_one_bar(self):
        r = self.run_([None] * 5 + [480] + [None] * 2)
        self.assertEqual(st(ca.x_chal(r, ca.Ctx())), FAIL)

    def test_planted_balanced_no_takeover_after_two_bars(self):
        r = self.run_([None] * 4 + [480, 480] + [None] * 2, up=[110.0] * 8, why=[0] * 8)
        self.assertEqual(st(ca.x_chal(r, ca.Ctx())), FAIL)

    def test_planted_fast_waits(self):
        r = self.run_([None] * 4 + [480, 480] + [None] * 2)
        self.assertEqual(st(ca.x_chal(r, ca.Ctx(variant="V-FAST"))), FAIL)


def h3_run(edit=None, **kw):
    kw.setdefault("source", "S20")
    return run_w(edit=edit, **kw)


def on_label(f, key="text"):
    def edit(res):
        lab = res["full"]["drawings"]["labels"][0]
        lab[key] = f(lab[key])
    return edit


def on_alert(f):
    def edit(res):
        a = next(a for a in res["full"]["alerts"] if a["type"] == "alert")
        a["message"] = f(a["message"])
    return edit


SUF = " · ◐ event risk unknown [L1]"


class TestVPH3(unittest.TestCase):
    def check(self, clause, edit, ctx=VALERTS, want=FAIL, **kw):
        v = ca.vp_h3(h3_run(edit, **kw), ctx)
        if want == NA:
            self.assertIn(clause, v["no_subject"])
        else:
            self.assertEqual(st(v, clause), want, (clause, v["clauses"].get(clause)))

    def test_clean(self):
        for kw in ({}, {"seed": 9}, {"seed": 10}):
            v = ca.vp_h3(h3_run(**kw), VALERTS)
            self.assertEqual(st(v), PASS, v.get("reason"))
            for k in ("tooltip", "label_line2", "label_line3", "label_last_line", "alert_suffix", "alertcondition_texts",
                      "alerts_not_a_trade_signal"):
                self.assertEqual(st(v, k), PASS, k)
        self.assertTrue(v["external"])

    def test_replaced_sentences(self):
        for k in ("tested_old", "ds_old", "zone_old", "colour_old"):
            self.check(f"absent:{k}", on_label(lambda t: A[k] + "\n" + t, "tooltip"))
        self.check("absent:reached_old", on_label(lambda t: t.replace("\nnot a", "\nReached ✓ [L1]\nnot a")))
        # without tooltips the scan cannot see where the sentences stood

        def no_tip(res):
            res["full"]["drawings"]["labels"][0].pop("tooltip")
        self.check("absent:tested_old", no_tip, want=NOTRUN)
        self.check("tooltip", no_tip, want=NOTRUN)

    def test_planted_tooltip_sentences(self):
        for a, b in ((A["tested"], A["tested_old"]), (A["r94"], ""), ("\nNot a trade signal.", "\nnot a trade signal"), (A["not_signal_tooltip"], A["not_signal_tooltip"] + "\nx"),
                     ("at or above", "above"), ("disappears or", "disappears, or"), (" bars) [L1]. Chances", "0 bars) [L1]. Chances"), ("next 20 bars", "next 60 bars")):
            self.check("tooltip", on_label(lambda t: t.replace(a, b, 1) if a in t else self.fail(a), "tooltip"))

    def test_planted_n_hold_in_the_tooltip(self):
        # R-147's sentence names N_hold: 2 BALANCED, 1 FAST
        n = re.compile(r"nearer for \d+ bars? in a row")
        tip = h3_run().dol_labels()[0][2]["tooltip"]
        self.assertRegex(tip, n)
        self.check("tooltip", on_label(lambda t: re.sub(n, "nearer for 7 bars in a row", t), "tooltip"))
        self.check("tooltip", None, ctx=ca.Ctx(variant="V-ALERTS", mode="FAST"))

    def test_hold_sentence_per_mode(self):
        # the script's words: "2 bars in a row", "1 bar in a row", and "(LOCK mode)" without a wait (R-169)
        fast = ca.Ctx(variant="V-ALERTS", mode="FAST")
        worlds = ((2, VALERTS, "for 2 bars in a row"), (1, fast, "for 1 bar in a row"), (math.inf, LOCK, "6.6 ATR away (LOCK mode) [L1]."))
        for n, own, words in worlds:
            self.assertIn(words, h3_run(n_hold=n).dol_labels()[0][2]["tooltip"])
            for _, ctx, _ in worlds:
                self.check("tooltip", None, ctx=ctx, source="S17", n_hold=n, want=PASS if ctx is own else FAIL)
        self.check("tooltip", on_label(lambda t: t.replace("1 bar in a row", "1 bars in a row"), "tooltip"), ctx=fast, source="S17", n_hold=1)
        self.check("tooltip", on_label(lambda t: t.replace(" (LOCK mode)", ""), "tooltip"), ctx=LOCK, source="S17", n_hold=math.inf)

    def test_zone_sentence_only_on_zones(self):
        kinds = {}
        for sd in range(6, 30):
            e = world(seed=sd)["log"][-1][1]
            if e is not None:
                kinds.setdefault(e.zone, sd)
        self.assertEqual(set(kinds), {True, False})
        self.check("tooltip", None, seed=kinds[True], want=PASS)
        self.check("tooltip", on_label(lambda t: t.replace("\n" + A["zone"], ""), "tooltip"), seed=kinds[True])
        self.check("tooltip", on_label(lambda t: t.replace("\nNot a", "\n" + A["zone"] + "\nNot a"), "tooltip"), seed=kinds[False])

    def test_planted_draw_score_while_warming(self):
        def warm(keep):
            def edit(res):
                P = res["full"]["plots"]
                for t in ("Draw Score ▲ [K2·L4]", "Draw Score ▼ [K2·L4]"):
                    P[t] = [None] * len(P[t])
                lab = res["full"]["drawings"]["labels"][0]
                lab["text"] = re.sub(r"Draw Score \d+/100.*", "DS — (rank warms up)", lab["text"])
                if not keep:
                    lab["tooltip"] = re.sub(r"\nDraw Score \d+: .*", "", lab["tooltip"])
            return edit
        self.check("tooltip", warm(False), want=PASS)
        self.check("label_line2", warm(False), want=PASS)
        self.check("tooltip", warm(True))
        self.check("label_line2", lambda res: (warm(False)(res), on_label(lambda t: t.replace("DS —", "Draw Score —"))(res)))

    def test_planted_line2(self):
        self.check("label_line2", on_label(lambda t: t.replace(", not a chance", "")))
        self.check("label_line2", on_label(lambda t: re.sub(r"Draw Score (\d+)", lambda m: f"Draw Score {int(m.group(1)) + 1}", t)))
        self.check("label_line2", on_label(lambda t: re.sub(r"\n(\d+\.\d) ATR", lambda m: f"\n{float(m.group(1)) + 0.2:.1f} ATR", t)))
        # cut by run_stress.mjs: the visible start is still compared; intact it is NOT RUN, wrong it fails
        self.check("label_line2", on_label(lambda t: t[:80]), impl="pinets", want=NOTRUN)
        self.check("label_line2", on_label(lambda t: t.replace("ATR away", "ATR off")[:80]), impl="pinets")

    def test_draw_score_of_the_shown_target(self):
        # R-146: where the shown target is not T of its side the per-side plot is not its Draw Score
        def other(res):
            P = res["full"]["plots"]
            s_ = P["t5 czSide"][-1]
            P["t5 Tu hid" if s_ == 1 else "t5 Td hid"][-1] += 16 * ca.HID_MUL
        self.check("label_line2", other, want=NOTRUN)
        self.check("label_line2", other, source="S17", want=PASS)        # "t dsDol" exported

    def test_line3(self):
        pot, other = "Est(20) 41% ±6 [K4·L4]", A["line3_other"]

        def edit(reach, line, moved=False):
            def f(res):
                P = res["full"]["plots"]
                s_ = P["t5 czSide"][-1]
                P["Reach ▲ H [K4·L4, na until calibrated]" if s_ == 1 else "Reach ▼ H [K4·L4, na until calibrated]"][-1] = reach
                if moved:
                    P["t5 Tu hid" if s_ == 1 else "t5 Td hid"][-1] += 16 * ca.HID_MUL
                if line:
                    lab = res["full"]["drawings"]["labels"][0]
                    x = lab["text"].split("\n")
                    lab["text"] = "\n".join(x[:2] + [line] + x[2:])
            return f
        for reach, line, moved, want in ((0.41, pot, False, PASS), (0.41, None, False, FAIL), (None, pot, False, FAIL), (0.41, other, True, PASS),
                                         (0.41, pot, True, FAIL), (0.41, None, True, FAIL), (0.41, other, False, FAIL),
                                         # the retired name (R-169 (h)) fails wherever it stands
                                         (0.41, "PoT" + pot[3:], False, FAIL), (None, "PoT" + pot[3:], False, FAIL), (0.41, "PoT" + pot[3:], True, FAIL)):
            self.check("label_line3", edit(reach, line, moved), want=want)

    def test_last_line_both_looks(self):
        self.check("label_last_line", on_label(lambda t: t.replace("\nnot a trade signal", "")))
        self.check("label_last_line", on_label(lambda t: t + "\nx"))

        def classic(res):
            lab = res["full"]["drawings"]["labels"][0]
            x = lab["text"].split("\n")
            ds = re.search(r"Draw Score (\d+)", x[1]).group(1)
            lab["text"] = "\n".join(["Target: " + x[0][6:], f"Draw Score {ds}/100 (nearness, not a chance) [K2·L4]"] + x[2:])
        mo = ca.Ctx(variant="V-MAXOBJ")
        for k in ("label_last_line", "label_line2", "tooltip"):
            self.check(k, classic, ctx=mo, want=PASS)
        self.check("label_last_line", lambda r: (classic(r), on_label(lambda t: t.replace("\nnot a trade signal", ""))(r)), ctx=mo)
        self.check("label_line2", lambda r: (classic(r), on_label(lambda t: t.replace("nearness, ", ""))(r)), ctx=mo)
        self.check("label_last_line", on_label(lambda t: t[:80]), impl="pinets", want=NOTRUN)

    def test_classic_warm_up_words(self):
        """ARCH R-156 (e): Clean "DS — (rank warms up)", Classic "Draw Score — (rank warms up)"."""
        def warm(words):
            def edit(res):
                for t in ("Draw Score ▲ [K2·L4]", "Draw Score ▼ [K2·L4]"):
                    res["full"]["plots"][t] = [None] * len(res["full"]["plots"][t])
                lab = res["full"]["drawings"]["labels"][0]
                x = lab["text"].split("\n")
                lab["text"] = "\n".join(["Target: " + x[0][6:], words] + x[2:])
            return edit
        mo = ca.Ctx(variant="V-MAXOBJ")
        self.assertNotEqual(A["ds_warm"], A["ds_warm_classic"])
        self.check("label_line2", warm(A["ds_warm_classic"]), ctx=mo, want=PASS)
        for x in (A["ds_warm"], "Draw Score 0/100 (nearness, not a chance) [K2·L4]", "Draw Score — (warming up)"):
            self.check("label_line2", warm(x), ctx=mo)

    def test_grey_label(self):
        g = {"levels": False, "n": 140}
        v = ca.vp_h3(h3_run(**g), VALERTS)
        self.assertEqual(st(v, "grey_label_no_line"), PASS)
        self.check("grey_label_no_line", on_label(lambda t: t + "\n" + LINE), **g)

    def test_alert_lines(self):
        self.check("alerts_not_a_trade_signal", on_alert(lambda m: m.replace(" · " + LINE, "")))
        self.check("alerts_not_a_trade_signal", on_alert(lambda m: m + "\nx" + SUF))
        self.check("alert_suffix", on_alert(lambda m: m.replace("event risk unknown", "volume unavailable")))
        self.check("alert_suffix", on_alert(lambda m: f"a · {LINE}\n" + m))                       # R-123: every line
        self.check("alert_suffix", on_alert(lambda m: m.replace(SUF, " · " + A["dq_words"]["feed"][0] + SUF)))
        # R-138: the provisional sweep carries no suffix
        self.check("alert_suffix", lambda r: add_alert(r, "PROVISIONAL APEX DOL ▲ target traded through · " + LINE), want=PASS)

    def test_suffix_worst_subsystem_ties(self):
        def edit(dq, words):
            def f(res):
                P = res["full"]["plots"]
                P["t5 dqCode"] = [dq if x is not None else None for x in P["t5 dqCode"]]
                for a in res["full"]["alerts"]:
                    if a["type"] == "alert":
                        a["message"] = a["message"].replace("◐ event risk unknown [L1]", words)
            return f
        vol, ev = "◐ volume unavailable [L1]", "◐ event risk unknown [L1]"
        self.check("alert_suffix", edit(64 + 256, vol), want=PASS)       # DEGRADED ties take the highest j (volume)
        self.check("alert_suffix", edit(64 + 256, ev))
        self.check("alert_suffix", edit(2 * 16 + 3 * 4, A["dq_words"]["chart type"][0]), want=PASS)   # BLOCKED beats WARMING
        self.check("alert_suffix", edit(0, ev))                          # nothing to report: no suffix

    def test_alertcondition_texts(self):
        def edit(res):
            a = next(a for a in res["full"]["alerts"] if a["type"] == "alertcondition")
            a["message"] = a["message"].replace("not a trade signal", "")
        self.check("alertcondition_texts", edit)

        def old_title(res):
            next(a for a in res["full"]["alerts"] if a["type"] == "alertcondition")["title"] = "DOL target reached"
        self.check("alertcondition_texts", old_title)

    def test_cone_tooltip(self):
        good = A["cone_92"] + ": x\n" + A["cone_tip"]

        def edit(t):
            def f(res):
                P = res["full"]["plots"]
                P["t5 m20 st"][-1] = 2
                if t:
                    res["full"]["drawings"]["labels"].append({"text": "end", "tooltip": t})
            return f
        self.check("cone_tooltip", None, want=NA)
        self.check("cone_tooltip", edit(good), want=PASS)
        self.check("cone_tooltip", edit(A["cone_92"]))
        self.check("cone_tooltip", edit(A["cone_tip"] + "\n" + A["cone_92"]))
        self.check("cone_tooltip", edit(None), want=NOTRUN)

    def test_nonstandard_and_volume_words(self):
        def add(t, tip=None):
            return lambda res: res["full"]["drawings"]["labels"].append({"text": t, **({"tooltip": tip} if tip else {})})
        self.check("nonstandard_words", add(A["nonstd_label"]), want=PASS)
        self.check("nonstandard_words", add("● non-standard chart: no DOL"))
        self.check("volume_tooltip", add("x", A["vol_tip"]), want=PASS)
        self.check("volume_tooltip", add("x", A["vol_tip"].replace("60 minutes", "30 minutes")))

    def test_r7_sentence(self):
        mo = ca.Ctx(variant="V-MAXOBJ")

        def edit(from_, k, cell):
            def f(res):
                n = len(res["full"]["times"])
                res["full"]["plots"].update({"t5 r7From": [from_] * n, "t5 r7k": [k] * n})
                res["full"]["drawings"]["tables"] = [{"cells": [{"text": cell}]}]
            return f
        s_ = "history starts · " + A["r7"].replace("<date>", "2024-01-05")
        late = T0 + 50 * HOUR
        self.check("r7_sentence", None, want=NA)
        self.check("r7_sentence", edit(late, 2, s_), mo, PASS)
        self.check("r7_sentence", edit(late, 2, "history starts"), mo)
        self.check("r7_sentence", edit(hf.T0, 2, s_), mo)
        self.check("r7_sentence", edit(late, 1, s_), mo)
        self.check("r7_sentence", None, mo, NOTRUN)


    def test_detailed_cells(self):
        mo = ca.Ctx(variant="V-MAXOBJ")
        hist = f"History starts 2024-01-02 01:00 NY [L1]. {A['history']}\n{A['r94']}"
        rng = f"At n_eff 25 only a share at or below {A['range_limits']} or at or above {A['range_limits_hi']} is distinguishable from 0.80."

        def edit(*cells):
            def f(res):
                res["full"]["drawings"]["tables"] = [{"cells": [{"text": x, "tooltip": y} for x, y in cells]}]
            return f
        good = (("History starts 2024-01-02 01:00 NY [L1]", hist), ("range check: calibrating [L1]", rng))
        for k in ("history_cell", "range_check_tooltip"):
            self.check(k, None, want=NA)
            self.check(k, None, ctx=mo, want=NOTRUN)
            self.check(k, edit(*good), ctx=mo, want=PASS)
        for bad in (hist.replace(A["r94"], ""), hist.replace("an older untraded", "another"), "x"):
            self.check("history_cell", edit((good[0][0], bad), good[1]), ctx=mo)
        for bad in (rng.replace(A["range_limits"], "0.700"), rng.replace(A["range_limits_hi"], "0.90"), "x"):
            self.check("range_check_tooltip", edit(good[0], (good[1][0], bad)), ctx=mo)

    def test_bias_sentence(self):
        add = lambda x: on_label(lambda t: t + "\n" + x, "tooltip")

        def classic(res):
            lab = res["full"]["drawings"]["labels"][0]
            lab["text"] = "Target: " + lab["text"][6:]
        self.check("bias_sentence", None, want=NA)
        self.check("bias_sentence", add(A["bias_tip"]))                      # R-145: the Classic label only
        self.check("bias_sentence", classic, want=NOTRUN)                     # its trigger is not exported
        self.check("bias_sentence", lambda r: (classic(r), add(A["bias_tip"].replace("reliably ", ""))(r)))


class TestVPR6(unittest.TestCase):
    def test_clean(self):
        for kw, ctx in (({}, VALERTS), ({}, DEFAULT), ({"n_hold": 1}, FAST)):       # the flags are not gated by the toggles
            v = ca.vp_r6(run_w(**kw), ctx)
            self.assertEqual(st(v), PASS, v.get("reason"))
            self.assertEqual(len(v["clauses"]), 6)
            self.assertGreater(min(c.get("triggers", 99) for c in v["clauses"].values()), 10)

    def test_planted_class9_rule(self):
        for p in ("class9_at_zone_midpoint", "class9_twice", "class9_next_bar", "zone_at_midpoint", "equality_hit"):
            self.assertEqual(st(ca.vp_r6(run_w(plant=p), DEFAULT), "class9"), FAIL, p)

    def test_class9_held_by_r2(self):
        # four targets reached on four engine bars in a row: the fourth class 9 is held back and flagged, never sent late
        up = [(80000 + 12 * max(0, i - 104), 80012 + 12 * max(0, i - 104), 79999 + 12 * max(0, i - 104), 80011 + 12 * max(0, i - 104))
              for i in range(125)]
        objs = [(100, 1, 0, 80020 + 12 * k, 10) for k in range(8)]
        r = run_w(path=up, objs=objs)
        v = ca.vp_r6(r, DEFAULT)
        self.assertEqual(st(v, "class9"), PASS)
        self.assertGreater(v["clauses"]["class9"]["held"], 0)

        def unflag(res):
            P = res["full"]["plots"]
            P["s16 alHeld"] = [None if x is None else x & ~2 for x in P["s16 alHeld"]]
        self.assertEqual(st(ca.vp_r6(run_w(path=up, objs=objs, edit=unflag), DEFAULT), "class9"), FAIL)

    def test_planted_unranked_sweep_alerted(self):
        def edit(res):
            P = res["full"]["plots"]
            i = next(k for k, x in enumerate(P["s16 alMask"]) if x and x & 4 and sum((P["s16 selTo " + u][k] or 0) == 8 for u in ("up", "dn")) == 1)
            P["s16 selRanked up"][i] = P["s16 selRanked dn"][i] = 0
        self.assertEqual(st(ca.vp_r6(run_w(edit=edit), DEFAULT), "class10"), FAIL)

    def test_planted_missing_and_misplaced(self):
        for c in (8, 10, 11, 12, 15):
            for held in (False, True):
                v = ca.vp_r6(run_w(edit=lambda x: shift_bit(x, c, to_held=held)), DEFAULT)
                self.assertEqual(st(v, f"class{c}"), FAIL, (c, held))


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

    def test_the_built_parity_tool_is_found(self):
        # parity.py stands without an __init__.py: X-PAR runs it, never "not built"
        self.assertTrue(os.path.isfile(os.path.join(ca.PARITY_DIR, "parity.py")))
        a, b, c = (run_w(impl=x) for x in ("pinets", "python", "python"))
        self.assertEqual(st(ca.x_par(a, DEFAULT)), NOTRUN)
        self.assertEqual(st(ca.x_par(b, ca.Ctx(lookup=lambda k, s: c))), NOTRUN)                 # two SUT-R results
        # one probe's columns only: whatever is equal, the contract is not covered, so never a PASS

        def moved(res):                     # one alert a bar late on SUT-R
            al = next(a for a in res["full"]["alerts"] if a["type"] == "alert")
            al["bar"] += 1
        v = ca.x_par(a, ca.Ctx(lookup=lambda k, s: b))
        self.assertEqual(st(v), PARTIAL)
        w = ca.x_par(a, ca.Ctx(lookup=lambda k, s: run_w(impl="python", edit=moved)))
        self.assertEqual(st(w), FAIL)
        self.assertEqual((v["alerts"], w["alerts"]), (PASS, FAIL))

    def test_row_aggregation(self):
        self.assertEqual(ca._agg([NOTBUILT, NA]), NOTRUN)
        self.assertEqual(ca._agg([PASS, NA]), PARTIAL)


class TestScenarioDriver(unittest.TestCase):
    def test_all_ids_and_out_of_scope(self):
        v = ca.check_scenario(run_w(), DEFAULT)
        for name, _ in ca.SCENARIO_ASSERTIONS:
            self.assertIn(name, v)
        for k in ("X-RARE", "X-PERM", "X-SCEN", "X-CONF", "X-REGIME", "X-NEUTRAL"):
            self.assertEqual(v[k]["status"], OOS)
        self.assertIn("VP-C5", v)
        for k, x in v.items():
            self.assertIn(x["status"], (PASS, FAIL, PARTIAL, NA, NOTRUN, NOTBUILT, OOS), k)

    def test_failed_run_is_not_run(self):
        r = run_w()
        r.ok = False
        self.assertTrue(all(x["status"] == NOTRUN for x in ca.check_scenario(r, DEFAULT).values()))

    def test_checker_crash_is_a_fail(self):
        saved = ca.SCENARIO_ASSERTIONS
        try:
            ca.SCENARIO_ASSERTIONS = [("X-BOOM", lambda r, c: 1 / 0)] + [x for x in saved if x[0] in ca.VPC5]
            v = ca.check_scenario(run_w(), DEFAULT)
            self.assertEqual(v["X-BOOM"]["status"], FAIL)
            self.assertIn("checker error", v["X-BOOM"]["reason"])
        finally:
            ca.SCENARIO_ASSERTIONS = saved


class TestXScale(unittest.TestCase):
    def runs(self, ds_c=None, form_c=None, n=100):
        out = {}
        for sid, ds, form in (("S33_a", None, None), ("S34_b", None, None), ("S35_c", ds_c, form_c)):
            p = {"tgt_up": 110.0, "tgt_dn": None, "up_kind": 3, "up_formT": form or 1000.0, "dn_kind": None, "dn_formT": None, "ds_up": ds or 50.0,
                 "ds_dn": None, "dist_up": 2.0, "dist_dn": None, "dol_side": 1}
            out[sid] = mk(n, p, sid=sid)
        return out

    def man(self, runs):
        return {"scenarios": [{"id": s, "group": "trio"} for s in runs]}

    def test_clean_tick_trio(self):
        r = self.runs()
        v = ca.x_scale(r, self.man(r), ca.Ctx(), TMX)
        self.assertEqual(st(v, "tick_trio"), PASS)
        self.assertEqual(st(v, "exact_trio"), NOTRUN)

    def test_planted_identity_break(self):
        r = self.runs(form_c=[1000.0] * 97 + [2000.0] * 3)
        self.assertEqual(st(ca.x_scale(r, self.man(r), ca.Ctx(), TMX), "tick_trio"), FAIL)

    def test_tick_trio_ds_within_one(self):
        r = self.runs(ds_c=51.0)
        self.assertEqual(st(ca.x_scale(r, self.man(r), ca.Ctx(), TMX), "tick_trio"), PASS)

    def test_exact_trio(self):
        d = tempfile.mkdtemp()
        for name, ds in (("X33e_exact_fx", 50.0), ("X34e_exact_nq", 50.0), ("X35e_exact_btc", 50.0)):
            with open(os.path.join(d, name + ".json"), "w") as f:
                json.dump(mk_res(20, {"tgt_up": 110.0, "tgt_dn": None, "up_kind": 3, "up_formT": 1.0, "dn_kind": None,
                                      "dn_formT": None, "ds_up": ds, "ds_dn": None, "dol_side": 1}), f)
        ctx = ca.Ctx(exact_trio=d)
        self.assertEqual(st(ca.x_scale({}, {"scenarios": []}, ctx, TMX), "exact_trio"), PASS)
        with open(os.path.join(d, "X35e_exact_btc.json"), "w") as f:
            json.dump(mk_res(20, {"tgt_up": 110.0, "tgt_dn": None, "up_kind": 3, "up_formT": 1.0, "dn_kind": None,
                                  "dn_formT": None, "ds_dn": None, "ds_up": [50.0] * 19 + [51.0],
                                  "dol_side": 1}), f)
        self.assertEqual(st(ca.x_scale({}, {"scenarios": []}, ctx, TMX), "exact_trio"), FAIL)


# ---------------------------------------------------------------------------------------------------------------
def na(*titles, when=None):
    """An edit that blanks titles: on every bar, or on the bars where when(plots, bar) holds."""
    def edit(res):
        P = res["full"]["plots"]
        for t in titles:
            P[t] = [None if when is None or when(P, i) else x for i, x in enumerate(P[t])]
    return edit


class TestPresentButNa(unittest.TestCase):
    """A title that is on the run but na says as little as a missing one: never a PASS of the clause that reads it."""

    def never_pass(self, fn, edit, clause, src="S17", ctx=VALERTS, **kw):
        clean = fn(run_w(src, **kw), ctx)
        self.assertNotIn(st(clean, clause), (FAIL, NOTRUN), clause)
        v = fn(run_w(src, edit=edit, **kw), ctx)
        self.assertNotEqual(st(v), PASS, clause)
        self.assertEqual(st(v, clause) if "clauses" in v and clause in v["clauses"] else st(v), NOTRUN, (clause, v.get("reason")))

    def test_held_mask_na(self):
        self.never_pass(ca.vp_r6, na("s16 alHeld"), "class9", ctx=DEFAULT)
        self.never_pass(ca.vp_r6, na("s16 alHeld", when=lambda P, i: i == 200), "class10", ctx=DEFAULT)
        self.never_pass(ca.vp_r6, na("s16 alMask", when=lambda P, i: i == 200), "class9", ctx=DEFAULT)

    def test_held_mask_missing(self):
        v = ca.vp_r6(run_w(drop=("s16 alHeld",)), DEFAULT)
        self.assertEqual(clauses(v, FAIL), [])
        for c in (9, 10, 11, 12, 15):
            self.assertEqual(st(v, f"class{c}"), NOTRUN, c)

    def test_event_key_na(self):
        for t, c in (("s16 selKind up", 10), ("s16 selTk dn", 10), ("s16 selFt up", 11), ("s16 ifvgFt up", 15)):
            self.never_pass(ca.vp_r6, na(t), f"class{c}", ctx=DEFAULT)

    def test_target_identity_na(self):
        for u, t in (("Tu", "Target ▲ price [L1]"), ("Td", "Target ▼ price [L1]")):
            for fn in (ca.x_chal, ca.x_why, ca.x_band):
                self.assertEqual(clauses(fn(run_w("S20"), VALERTS), FAIL), [])
                for x in (f"t5 {u} hid", t):
                    v = ca.check_scenario(run_w("S20", edit=na(x)), VALERTS)[{"x_chal": "X-CHAL", "x_why": "X-WHY", "x_band": "X-BAND"}[fn.__name__]]
                    self.assertNotEqual(st(v), PASS, (x, fn.__name__))
        # the key says a target is there: a Target plot without it is a wrong export, not "no target"
        self.assertEqual(st(ca.x_band(run_w("S20", edit=na("Target ▲ price [L1]")), VALERTS), "band"), FAIL)

    def test_why_na(self):
        for t in ("t5 whyUp", "t5 whyDn"):
            self.assertNotEqual(st(ca.x_chal(run_w("S20", edit=na(t)), VALERTS)), PASS, t)

    def test_replay_inputs_na(self):
        for src, ts in (("S17", ("h T dAtr", "h Tu dAtr", "h cM dAtr", "h cell")), ("S20", ("t5 T dAtr", "t5 cP dAtr", "t5 flags"))):
            for t in ts:
                self.never_pass(ca.x_dol, na(t), "hold_replay", src)
                self.never_pass(ca.x_hold, na(t), "reads_only_its_inputs", src)

        # the RESEARCH cell's prior needs lvr; the NONE cell's does not
        def research(res):
            P = res["full"]["plots"]
            P["h cell"] = [None if x is None else ca.hold_eval().CELL_RES for x in P["h cell"]]
            P["h lvr"] = [None] * len(P["h cell"])
        self.never_pass(ca.x_dol, research, "hold_replay")

    def test_shown_prior_na(self):
        self.never_pass(ca.x_hold, na("h T pPrior", "t5 T pPrior"), "bars_behind")

    def test_dq_code_na(self):
        # one na bar: a data-quality transition there would go unseen
        self.never_pass(ca.x_alert, na("t5 dqCode", when=lambda P, i: i == 200), "class14_transitions")

    def test_cone_status_na(self):
        v = ca.vp_h3(h3_run(na("t5 m20 st")), VALERTS)
        self.assertEqual(st(v, "cone_tooltip"), NOTRUN)
        self.assertNotIn("cone_tooltip", v["no_subject"])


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
        self.assertEqual([c["id"] for c in T_["36"]["checks"] if not c.get("struck")], ["X-WHY", "X-DOL", "X-HOLD", "X-PAR"])
        self.assertIn({"id": "X-CHAL", "variant": "V-FAST"}, T_["43"]["checks"])
        self.assertEqual([c["id"] for c in T_["47"]["checks"] if not c.get("struck")], ["X-DOL", "X-HOLD", "X-ALERT"])
        self.assertIn("S43b", T_["41"]["scenarios"])
        for k in ("5", "22", "31", "35", "36", "38", "39", "41", "42", "43", "47", "48", "49", "51", "55"):
            self.assertIn("DEV-56", T_[k]["devs"], k)

    def test_dev73_rows(self):
        T_ = self.m["tests"]
        for k in ("31", "35", "36", "47", "48"):
            self.assertIn("X-HOLD", [c["id"] for c in T_[k]["checks"] if not c.get("struck")], k)
            self.assertTrue({"DEV-73", "DEV-74"} <= set(T_[k]["devs"]), k)
            self.assertNotIn("R-19", T_[k]["expectation"], k)
        self.assertIn("previous: … reached ✓ [L1]", T_["47"]["expectation"])
        self.assertNotIn("midpoint", T_["47"]["expectation"])
        self.assertIn("smaller raw d", T_["31"]["expectation"])

    def full(self, t, ids):
        """Every listed scenario of test t with PASS for the given assertions."""
        return {s_ + "_x": {k: {"status": PASS} for k in ids} for s_ in self.m["tests"][str(t)]["scenarios"]}

    def test_dev73_rows_follow_x_hold(self):
        ok = ("X-WHY", "X-DOL", "X-HOLD", "X-PAR", "X-ALERT")
        for t, sid in ((36, "S11_x"), (47, "S50_x"), (48, "S50_x")):
            verd = {"tA": self.full(t, ok)}
            rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, {}, {})}
            self.assertEqual(rows[t]["result"], PASS, t)
            verd["tA"][sid]["X-HOLD"] = {"status": FAIL}
            rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, {}, {})}
            self.assertEqual(rows[t]["result"], FAIL, t)
            verd["tA"][sid]["X-HOLD"] = {"status": NOTRUN}
            rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, {}, {})}
            self.assertEqual(rows[t]["result"], ca.INCOMPLETE, t)

    def test_a_listed_scenario_without_a_result_is_not_a_pass(self):
        # VP §4.3-§4.8: a test is its listed scenarios; the ones that ran cannot speak for one that did not
        ok = ("X-WHY", "X-DOL", "X-HOLD", "X-PAR", "X-ALERT", "X-LIFE")
        tag = {"default": "tA"}
        for t in (42, 47, 48):
            whole = self.full(t, ok)
            summ = {"tA": {"results": {s_: {"C3_alerts": {"status": "PASS"}} for s_ in whole}}}
            row = lambda v, z: {r["test"]: r for r in ca.redteam_rows(self.m, tag, {"tA": v}, z, {})}[t]
            self.assertEqual(row(whole, summ)["result"], PASS, t)
            self.assertGreater(len(whole), 1)
            for gone in whole:
                r = row({k: v for k, v in whole.items() if k != gone}, summ)
                self.assertEqual(r["result"], ca.INCOMPLETE, (t, gone))
                self.assertIn(gone[:-2], json.dumps(r), (t, gone))
        whole = self.full(34, ("X-PATH",))                  # the same for the C-ids of check_stress.py: C4b, C5 on three
        names = [ca.C_NAMES[c] for c in ("C4", "C5")]
        summ = {"tA": {"results": {k: {x: {"status": "PASS"} for x in names} for k in whole}}}
        row = lambda: {r["test"]: r for r in ca.redteam_rows(self.m, tag, {"tA": whole}, summ, {})}[34]
        self.assertEqual(row()["result"], PASS)
        del summ["tA"]["results"]["S10_x"]
        self.assertEqual(row()["result"], ca.INCOMPLETE)

    def test_rows(self):
        verd = {"tA": {"S11_x": {"X-WHY": {"status": PASS}, "X-DOL": {"status": PASS}, "X-HOLD": {"status": PASS},
                                 "X-PAR": {"status": PASS}, "X-LIFE": {"status": PASS}},
                       "S06_x": {"X-PATH": {"status": PASS}, "X-LIFE": {"status": FAIL}}}}
        rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, {}, {})}
        self.assertEqual(rows[36]["result"], PASS)
        self.assertEqual(rows[19]["result"], FAIL)       # X-LIFE on S06
        self.assertEqual(rows[26]["result"], PASS)       # X-LIFE on S11 only
        self.assertEqual(rows[57]["result"], NOTRUN)
        self.assertEqual(rows[60]["result"], NOTRUN)
        self.assertEqual(rows[46]["result"], ca.INCOMPLETE)   # X-PATH on S06 only: S11 has no verdict
        verd["tA"]["S11_x"]["X-PATH"] = {"status": PASS}
        rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, {}, {})}
        self.assertEqual(rows[46]["result"], PASS)       # X-PATH on S06, S11 (X-REGIME struck)
        verd["tA"]["S11_x"]["X-DOL"] = {"status": PARTIAL}
        rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, {}, {})}
        self.assertEqual(rows[36]["result"], ca.INCOMPLETE)
        summ = {"tA": {"results": {"S11_x": {"C3_alerts": {"status": "PASS"}}}}}
        verd["tA"]["S11_x"]["X-DOL"] = {"status": PASS}
        rows = {r["test"]: r for r in ca.redteam_rows(self.m, {"default": "tA"}, verd, summ, {})}
        self.assertEqual(rows[42]["result"], ca.INCOMPLETE)   # X-WHY, X-LIFE, X-DOL on S11, S50 (S50 absent)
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
        w = world(class8_on=False)
        res = hf.result(w, source="S20")
        with open(os.path.join(d, "S11.json"), "w") as f:
            json.dump(w["candles"], f)
        with open(os.path.join(d, "results", tag, "S11_fixture.json"), "w") as f:
            json.dump(res, f)
        with open(os.path.join(d, "results", tag, "summary.json"), "w") as f:
            json.dump({"results": {"S11_fixture": {"C3_alerts": {"status": "PASS"}}}}, f)
        man = os.path.join(d, "manifest.json")
        with open(man, "w") as f:
            json.dump({"scenarios": [{"id": "S11_fixture", "files": {"json": "S11.json"}}]}, f)
        out = os.path.join(d, "out.json")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = ca.main(["--tag", tag, "--results", os.path.join(d, "results"), "--manifest", man, "--json", out,
                          "--brief", "--redteam"])
        self.assertIn(rc, (0, 1))
        with open(out) as f:
            o = json.load(f)
        v = o["verdicts"][tag]["S11_fixture"]
        self.assertEqual(v["X-GAP"]["status"], NOTRUN)      # no probe exports GAP(t)
        self.assertIn("gap", v["X-GAP"]["reason"])
        for k in ("X-WHY", "X-ALERT", "VP-R6"):
            self.assertEqual(v[k]["status"], PASS, k)
        self.assertEqual(open_clauses(v["X-HOLD"]), list(OPEN_S20))
        self.assertIn(v["X-DOL"]["status"], (PARTIAL,))     # the flag events need the S17 hold probe
        self.assertEqual(len(o["redteam"]), 60)
        self.assertIn("red-team tests 1-60", buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=1)
