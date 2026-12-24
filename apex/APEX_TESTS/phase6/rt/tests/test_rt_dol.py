#!/usr/bin/env python3
"""Known-answer tests of rt_dol.py (RT-21, RT-22). Hand-made fixtures and seeded toy walks only; no data file is read
and SUT-R is not run (its record table is imported for the title bridge).

    $PY -I -m unittest discover -s apex/APEX_TESTS/phase6/rt/tests
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RT = os.path.dirname(HERE)
if RT not in sys.path:
    sys.path.insert(0, RT)

import rt  # noqa: E402
import rt_dol as D  # noqa: E402
import rtcore as R  # noqa: E402

NAN = float("nan")
K0, K1, K2 = (0, 440, 1), (0, 448, 2), (1, 360, 3)          # R-148 keys: two buy-side levels, one sell-side
PX = {K0: 110.0, K1: 112.0, K2: 90.0}


def text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def load(path):
    return json.loads(text(path))


def fixture(timeline, highs=None, lows=None, n=1000, H=5, tf="5", start="2026-06-01", engine=None, mode="BALANCED",
            pp=0.5, cp=NAN, cm=NAN, lead=None, up=None, dn=None, extra=None, meta=None):
    """timeline: [(first bar, key or None, dolWhy)]; each entry holds until the next. Prices: PX. Bars are flat at 100
    (high = low = 100) except `highs` / `lows` {bar: value}. `cp` / `cm`: the candidates' priors off the start bars."""
    hi, lo = np.full(n, 100.0), np.full(n, 100.0)
    for d, a in ((highs or {}, hi), (lows or {}, lo)):
        for k, v in d.items():
            a[k] = v
    eng = np.ones(n, bool)
    if engine is not None:
        eng[list(engine)] = False
    rec = {t: [None] * n for t in D.HOLD_TITLES}
    rec[D.SIDE] = [0] * n
    rec["t5 dolWhy"] = [0] * n
    for j, (a, key, why) in enumerate(timeline):
        b = timeline[j + 1][0] if j + 1 < len(timeline) else n
        for t in range(a, b):
            rec["t5 dolWhy"][t] = why
            if key is None:
                continue
            rec[D.SIDE][t] = 1 if key[0] == 0 else -1
            for ti, v in zip(D.T_KEY, key):
                rec[ti][t] = v
            rec["t5 T price"][t] = rec["t5 dolP1"][t] = PX[key]
            rec["t5 T dAtr"][t] = abs(PX[key] - 100) / 10
            rec["t5 T pPrior"][t] = pp
            rec["t5 hStartB"][t] = a
    f = lambda v: v if isinstance(v, list) else [v] * n      # noqa: E731
    rec["t5 cP pPrior"], rec["t5 cM pPrior"] = list(f(cp)), list(f(cm))
    for a, key, _ in timeline:                                            # R-142: a hold starts on its side's candidate
        if key is not None:
            rec["t5 cP pPrior" if key[0] == 0 else "t5 cM pPrior"][a] = pp
    rec["engine"] = eng.astype(int).tolist()
    rec["t5 mintick"] = [0.25] * n
    lead_, up_, dn_ = f(1 if lead is None else lead), f(K0 if up is None else up), f(K2 if dn is None else dn)
    rec["t5 leadSide"] = lead_
    for s, a in (("Up", up_), ("Dn", dn_)):
        rec["r67T" + s] = [None if k is None or k == 0 else [k[0], k[1], k[2], None, 4, PX[k], 0] for k in a]
    rec["t5 pUp"] = [None if k is None or k == 0 else 0.5 for k in up_]
    rec["t5 pDn"] = [None if k is None or k == 0 else 0.4 for k in dn_]
    rec.update(extra or {})
    t0 = R.parse_time_ms(start)
    o = {"time": [t0 + i * int(R.tf_minutes(R.tf_label(tf))) * 60_000 for i in range(n)], "open": [100.0] * n,
         "high": hi.tolist(), "low": lo.tolist(), "close": [100.0] * n}
    m = {"symbol": "FIX", "tf": tf, "H": H, "mode": mode, "n": n, "inputs": {"style": "Day Trading", "autoFit": True}}
    m.update(meta or {})
    return D.DolRun(D.VPDM.run_from_dict({"records": rec, "meta": m, "ohlc": o}), "D2")


def part(d, arm="R-142", i=0):
    r = D.rt21([d], B=50)["runs"][0]
    assert r["status"] == "RUN", r["status"]
    return r["parts"][i][arm]


# One timeline with every cause: K0 from bar 0 ... reached at 700 -> K1; replaced at 710 -> K2; removed at 720 -> K1;
# left the band at 730 -> K2 (starts at 710 and 730); shown to the end.
TL = [(0, K0, 1), (700, K1, 2), (710, K2, 5), (720, K1, 3), (730, K2, 4)]


class TestR142Arm(unittest.TestCase):
    def test_causes_changes_and_reach(self):
        d = fixture(TL, highs={700: 110.25, 706: 112.25}, lows={732: 90.0})
        # K1 starts at 700 (112) and is traded through at 706 while shown: that contradicts dolWhy 5 at 710
        r = D.rt21([d], B=50)["runs"][0]
        self.assertIn("reached_vs_ohlc 1", r["status"])
        d = fixture(TL, highs={700: 110.25, 714: 112.25}, lows={732: 90.0})
        p = part(d)
        self.assertEqual((p["holds_started"], p["holds_ended"]), (5, 4))
        self.assertAlmostEqual(p["changes_per_100"]["est"], 100 * 5 / 400)
        self.assertEqual({k: round(v, 6) for k, v in p["cause_shares"].items()},
                         {"reached": 0.25, "removed": 0.25, "left the band": 0.25, "replaced": 0.25})
        self.assertAlmostEqual(p["reached_while_shown"]["est"], 0.25)
        self.assertEqual(p["median_hold_bars"], 10.0)                    # lengths 100, 10, 10, 10 from bar 600
        # per-bar reach (H 5): K0 on 695..699 before the print at 700, and K1 on 709 (the print at 714 is 5 bars on)
        self.assertAlmostEqual(p["per_bar_reach"]["est"] * p["per_bar_reach"]["n"], 6)
        self.assertEqual(p["per_bar_reach"]["n"], 395)                   # the last H bars have no whole window

    def test_abandoned_then_reached_counts_h_from_the_start(self):
        tl = [(0, K0, 1), (700, K1, 5), (702, K2, 5)]
        for bar, want in ((705, 0.5), (706, 0.0)):                       # start 700, H 5: bars 701..705 count
            p = part(fixture(tl, highs={bar: 112.25}))
            self.assertAlmostEqual(p["abandoned_then_reached"]["est"], want)
            self.assertAlmostEqual(p["reached_while_shown"]["est"], 0.0)

    def test_one_tick_rule_equality_is_not_a_hit(self):
        tl = [(0, K0, 1)]
        self.assertEqual(D.holds_r142(fixture(tl, highs={700: 110.0}))["bad"]["reached_vs_ohlc"], 0)
        self.assertEqual(D.holds_r142(fixture(tl, highs={700: 110.25}))["bad"]["reached_vs_ohlc"], 1)
        self.assertEqual(part(fixture(tl, highs={700: 110.0}))["per_bar_reach"]["est"], 0.0)

    def test_reach_window_reads_skipped_bars(self):
        d = fixture([(0, K0, 1), (703, K1, 2)], highs={701: 110.25}, engine=(700, 701, 702))
        self.assertEqual(D.rt21([d], B=50)["runs"][0]["status"], "RUN")   # the print on a skipped bar counts (R-56)

    def test_ping_pong_boundary_is_ten_engine_bars(self):
        for gap, want in ((10, 1 / 4), (11, 0.0)):
            tl = [(0, K0, 1), (700, K1, 5), (703, K2, 5), (700 + gap, K1, 5)]
            self.assertAlmostEqual(part(fixture(tl))["ping_pong"]["est"], want)
        tl = [(0, K0, 1), (700, K1, 5), (703, K2, 5), (712, K1, 5)]       # 12 chart bars, 10 engine bars
        self.assertAlmostEqual(part(fixture(tl, engine=(705, 706)))["ping_pong"]["est"], 0.25)

    def test_ping_pong_uses_the_whole_key(self):
        k = (0, 448, 99)                                                  # K1's price, another formT
        PX[k] = 112.0
        tl = [(0, K0, 1), (700, K1, 5), (703, K2, 5), (706, k, 5)]
        self.assertEqual(part(fixture(tl))["ping_pong"]["est"], 0.0)

    def test_candidate_share_and_shortfall(self):
        n = 1000
        # 0.70 on every other bar: BALANCED replaces the target on a second consecutive bar (R-142 step 3)
        cp = [(0.70 if t % 2 else 0.69) if 600 <= t < 680 else 0.3 for t in range(n)]
        p = part(fixture([(0, K0, 1)], cp=cp))
        self.assertAlmostEqual(p["candidate_share"]["est"], 40 / 395)     # 0.70 >= 0.50 + 0.20 counts, 0.69 not
        self.assertAlmostEqual(p["prior_shortfall"]["est"], (40 * 0.20 + 40 * 0.19) / 395)

    def test_no_target_bars(self):
        p = part(fixture([(0, K0, 1), (700, None, 3), (720, K1, 1)]))
        self.assertEqual((p["bars_with_target"], p["holds_started"], p["engine_bars"]), (380, 2, 400))

    def test_contradictory_exports_are_not_scored(self):
        for tl in ([(0, K0, 1), (700, K1, 1)], [(0, K0, 1), (700, None, 3), (720, K1, 5)]):
            r = D.rt21([fixture(tl)], B=50)
            self.assertEqual(r["status"], "NOT RUN")
            self.assertIn("cause", r["runs"][0]["status"])
        d = fixture(TL[:2], highs={700: 110.25})
        d.run.raw["t5 hStartB"][700:] = [0] * 300                         # a new key without a new hold start
        self.assertIn("key_vs_hStartB", D.rt21([d], B=50)["runs"][0]["status"])


class TestVacuousExports(unittest.TestCase):
    """Verifier 2026-12-22: an export whose values are missing or cannot be R-142's never yields a number."""

    def bad(self, d, what):
        for f in (D.rt21, D.rt22):
            r = f([d], B=20)
            self.assertEqual(r["status"], "NOT RUN", f.__name__)
            self.assertIn(what, r["runs"][0]["status"])

    def fx(self, **kw):
        n = 1000
        ex = {k: [1] * n for k in D.HTF_FIELDS}
        return fixture([(0, K0, 1), (700, K1, 2)], highs={700: 110.25}, extra=ex, **kw)

    def test_the_fixture_itself_runs(self):
        self.assertEqual([f([self.fx()], B=20)["status"] for f in (D.rt21, D.rt22)], ["RUN", "RUN"])

    def test_empty_columns(self):
        for t in ("t5 T price", "t5 T pPrior", "t5 T dAtr"):
            d = self.fx()
            d.run.raw[t] = [None] * d.run.n
            self.bad(d, "target_without_price_prior_or_d 1000")
        d = self.fx()                                                     # one bar is enough
        d.run.raw["t5 T pPrior"][801] = None
        self.bad(d, "target_without_price_prior_or_d 1")
        d = self.fx()
        d.run.raw["t5 dolP1"] = [None] * d.run.n
        self.bad(d, "price_not_dolP1 1000")
        d = self.fx()                                                     # else: candidate share and shortfall 0
        d.run.raw["t5 cP pPrior"] = [None] * d.run.n
        self.bad(d, "start_not_a_candidate 2")

    def test_shifted_candidates(self):
        """The candidates of the bar before (an off-by-one export) do not match the priors holds start on."""
        d = D.DolRun(D.toy_run(n=2000), "D2")
        self.assertEqual(D.rt21([d], B=20)["status"], "RUN")
        for t in ("t5 cP pPrior", "t5 cM pPrior"):
            d = D.DolRun(D.toy_run(n=2000), "D2")
            d.run.raw[t] = [None] + d.run.raw[t][:-1]
            self.bad(d, "start_not_a_candidate")

    def test_margin_kept_past_n_hold(self):
        def run(k, mode):
            return self.fx(cp=[0.75 if 800 <= t < 800 + k else NAN for t in range(1000)], mode=mode)
        self.assertEqual(D.rt21([run(1, "BALANCED")], B=20)["status"], "RUN")
        self.bad(run(2, "BALANCED"), "margin_kept_past_N_hold 1")
        self.bad(run(1, "FAST"), "margin_kept_past_N_hold 1")
        # a wrong N_hold in the engine: the toy hold with one bar more than its mode allows
        self.assertGreater(D.holds_r142(D.DolRun(D.toy_run(n=4000, n_hold=3)))["bad"]["margin_kept_past_N_hold"], 0)

    def test_r19_arm_needs_priors(self):
        d = self.fx()
        d.run.raw["t5 pUp"] = [None] * d.run.n
        self.assertIn("without a prior on 1000 side-bars", D.rt21([d], B=20)["runs"][0]["status"])

    def test_rt22_reads_no_missing_row_state_as_not_opposed(self):
        d = self.fx()
        d.run.raw["sS"] = [None] * d.run.n
        self.assertIn("no state on 1000 row-bars", D.rt22([d], B=20)["runs"][0]["status"])
        d = self.fx()                                                     # no valid row at all: nothing to compare
        for k in ("qH", "qS", "qE"):
            d.run.raw[k] = [0] * d.run.n
        r = D.rt22([d], B=20)
        self.assertEqual(r["status"], "NOT RUN")
        self.assertIn("2 valid bias rows", r["reason"])

    def test_rt22_pools_a_window_once(self):
        kw = dict(n=3000, H=20)
        run = lambda s, **m: D.DolRun(D.toy_run(seed=s, **kw), "D2")      # noqa: E731
        one, two = run(0), run(0)
        off = run(1)
        off.run.meta["inputs"]["levelLearner"] = "Off"
        r = D.rt22([one, two, off], B=20)
        self.assertEqual([x["pooling"].split(":")[0] for x in r["runs"]], ["pooled", "not pooled", "not pooled"])
        self.assertEqual((r["pooled"][0]["runs"], r["pooled"][0]["n"]), (1, r["runs"][0]["parts"][0]["n"]))


class TestSlim(unittest.TestCase):
    def test_slim_changes_no_result_and_hides_no_gap(self):
        mk = lambda: D.DolRun(D.toy_run(n=2000), "D2")                    # noqa: E731
        a, b = mk(), mk()
        b.run.raw["unused"] = [0] * 2000
        b.slim()
        self.assertNotIn("unused", b.run.raw)
        for f in (D.rt21, D.rt22):
            self.assertEqual(json.dumps(f([a], B=20), sort_keys=True), json.dumps(f([b], B=20), sort_keys=True))
        c = mk()
        del c.run.raw["t5 dolWhy"], c.run.raw["sS"], c.run.raw["r67TDn"]
        c.slim()
        self.assertIn("missing: t5 dolWhy", D.rt21([c], B=20)["reason"])
        self.assertIn("missing: t5 dolWhy", D.rt22([c], B=20)["reason"])
        c = mk()
        del c.run.raw["r67TDn"], c.run.raw["engine"]
        self.assertIn("field missing: engine, r67TDn.kind", D.rt21([c.slim()], B=20)["reason"])


class TestLookAhead(unittest.TestCase):
    def test_future_bars_change_only_the_last_h_outcomes(self):
        """Holds, sides and candidates of bars < c do not move when every later bar changes; outcomes move only
        for bars whose H-bar window crosses c."""
        a, b = (D.DolRun(D.toy_run(n=2500, H=30), "D2") for _ in range(2))
        c = 1800
        for k in ("high", "low"):
            b.run.ohlc[k][c:] = b.run.ohlc[k][c:][::-1]
        sa, sb = (D.r19_side(x.col("t5 leadSide"), np.isfinite(x.col("r67TUp.price")),
                             np.isfinite(x.col("r67TDn.price")), x.engine()) for x in (a, b))
        self.assertEqual(sa.tolist(), sb.tolist())
        ha, hb = (D.holds_r19(x) for x in (a, b))
        cut = lambda h: [x for x in h["holds"] if x["end"] < c]          # noqa: E731
        self.assertEqual(cut(ha), cut(hb))
        t = np.arange(600, 2400)
        ya, yb = (D.reach(x.run.ohlc["high"], x.run.ohlc["low"], t, ha["P"][t], ha["side"][t], 30)[0] for x in (a, b))
        self.assertTrue((ya != yb).any())
        self.assertGreaterEqual(int(t[ya != yb].min()), c - 30)


class TestR19Arm(unittest.TestCase):
    def side(self, lead, up=None, dn=None):
        n = len(lead)
        return D.r19_side(np.array(lead, float), np.array(up or [1] * n, bool), np.array(dn or [1] * n, bool),
                          np.ones(n, bool)).tolist()

    def test_side_hold(self):
        self.assertEqual(self.side([1, -1, -1, -1]), [1, 1, -1, -1])      # after 2 consecutive bars
        self.assertEqual(self.side([1, -1, 1, -1, -1]), [1, 1, 1, 1, -1])  # the count restarts
        self.assertEqual(self.side([1, -1, 0, -1, -1]), [1, 1, 1, 1, -1])  # no leading side resets it
        self.assertEqual(self.side([1, 0, 0]), [1, 1, 1])                 # kept while its T exists
        self.assertEqual(self.side([1, -1, -1], up=[1, 0, 0]), [1, -1, -1])   # at once without T
        self.assertEqual(self.side([1, 0, 1], up=[1, 0, 1]), [1, 0, 1])
        self.assertEqual(self.side([0, -1]), [0, -1])                     # at once when nothing is shown

    def test_columns(self):
        n = 1000
        lead = [1] * 700 + [-1] * 300                                     # side turns at 701
        up = [K0] * 650 + [K1] * 350                                      # T+ changes at 650 (F-30b, no side change)
        p = part(fixture([(0, K0, 1)], lead=lead, up=up, lows={800: 89.75, 652: 89.75}), "R-19")
        self.assertEqual((p["holds_started"], p["holds_ended"]), (3, 2))
        self.assertEqual(p["reached_while_shown"]["est"], 0.0)
        # K2 (90, sell-side) is shown from 701; the 800 print is inside its hold and inside 5 bars' windows
        self.assertAlmostEqual(p["per_bar_reach"]["est"] * p["per_bar_reach"]["n"], 5)
        p = part(fixture([(0, K0, 1), (650, K1, 2)], lead=lead, up=up, highs={650: 110.25}), "R-19")
        self.assertAlmostEqual(p["reached_while_shown"]["est"], 0.5)      # tested against the price of bar 649
        self.assertIn("not reached (R-19 has no cause codes)", p["cause_shares"])

    def test_agrees_with_sutr_classic_zone(self):
        """R-19 as this row replays it equals a direct transcription of the ruling's text on random inputs."""
        rng = np.random.default_rng(5)
        for _ in range(200):
            m = 60
            lead, up, dn = rng.integers(-1, 2, m), rng.random(m) < 0.8, rng.random(m) < 0.8
            lead = np.where((lead > 0) & ~up, 0, np.where((lead < 0) & ~dn, 0, lead))
            s, run, want = 0, 0, []
            for t in range(m):
                run = (run + 1 if t and lead[t] == lead[t - 1] else 1) if lead[t] else 0
                has = up[t] if s > 0 else dn[t] if s < 0 else False
                if not has:
                    s, since = int(lead[t]), t
                elif lead[t] and lead[t] != s and min(run, t - since) >= 2:
                    s, since = int(lead[t]), t
                want.append(s)
            self.assertEqual(D.r19_side(lead.astype(float), up, dn, np.ones(m, bool)).tolist(), want)


class TestInput(unittest.TestCase):
    def test_missing_hold_titles_is_not_run(self):
        d = fixture(TL, highs={700: 110.25})
        for t in ("t5 dolWhy", "t5 hStartB"):
            del d.run.raw[t]
        r = D.rt21([d], B=50)
        self.assertEqual(r["status"], "NOT RUN")
        self.assertIn("SUT-R hold pending: 2 R-148 title(s) missing: t5 dolWhy, t5 hStartB", r["reason"])
        self.assertEqual(D.rt21([])["status"], "NOT RUN")
        d = fixture(TL, highs={700: 110.25})
        del d.run.raw["r67TUp"]
        self.assertIn("field missing: r67TUp.kind", D.rt21([d], B=50)["reason"])

    def test_empty_hold_fields_are_not_run(self):
        r = D.rt21([fixture([(0, None, 0)])], B=50)
        self.assertEqual(r["status"], "NOT RUN")
        self.assertIn("no bar shows a target", r["reason"])

    def test_title_bridge_through_sutr_record_names(self):
        import types
        d = fixture(TL, highs={700: 110.25})
        keep = D._sutr_titles
        D._sutr_titles = lambda: {"t5 dolWhy": "aName"}
        try:
            d.run.raw["aName"] = d.run.raw.pop("t5 dolWhy")
            self.assertEqual(D.rt21([d], B=50)["status"], "RUN")
        finally:
            D._sutr_titles = keep
        self.assertIsInstance(keep, types.FunctionType)
        self.assertEqual(keep()["_p leadSide"], "leadSide")

    def test_titles_are_the_shared_ones(self):
        """Every 't5 ...' title rt reads is in contracts/apex.json (R-96, R-148); r67 fields are R-93's."""
        with open(os.path.join(R.ROOT, "apex", "validation", "stress", "contracts", "apex.json"), encoding="utf-8") as f:
            txt = f.read()
        import re
        with open(os.path.join(R.ROOT, "apex", "APEX_TESTS", "phase5", "probes", "S20_t5_probe.pine"),
                  encoding="utf-8") as f:
            probe = set(re.findall(r'"((?:t5|r67)[^"]+)"', f.read()))
        import sutr_engine as E                                           # on the path after _sutr_titles()
        names = {f.name for f in E.RECORD_FIELDS}
        for t in D.HOLD_TITLES + D.R19_TITLES + ("t5 mintick",):
            pre = t.rsplit(" ", 1)[0]
            self.assertTrue(t in txt or t in probe or pre in txt, t)
        self.assertLessEqual(set(D.HTF_FIELDS) | set(D.SUTR_NAME.values()), names)

    def test_d11_split_and_labels(self):
        n = 1400
        d = fixture([(0, K0, 1), (900, K1, 5)], n=n, start="2026-12-14T00:00Z")
        r = D.rt21([d], B=50)["runs"][0]
        cut = 3 * 288                                                    # 2026-12-17 00:00 UTC
        self.assertEqual([(p["dataset"], p["bars"]) for p in r["parts"]], [("D2", [600, cut]), ("D11", [cut, n])])
        self.assertIn("design-in-sample (DATA_TOUCH §5 item 1)", r["parts"][0]["class"])
        self.assertIn("FRESH", r["parts"][1]["class"])
        self.assertEqual([p["R-142"]["holds_started"] for p in r["parts"]], [1, 1])
        self.assertEqual(D.rt21([d], B=50)["plan_datasets_without_a_scored_run"], ["D1", "D3", "D4"])

    def test_arch_values(self):
        a = D.arch_values(60, "BALANCED")
        self.assertEqual((a["R-142"]["changes_per_100"], a["R-19"]["ping_pong"], a["R-19"]["median_hold_bars"]),
                         (14.7, 0.172, 3.0))
        self.assertEqual(D.arch_values(60, "FAST")["R-142"]["changes_per_100"], 19.4)
        self.assertEqual(D.arch_values(20, "BALANCED")["R-142"]["changes_per_100"], 17.6)
        self.assertEqual(D.arch_values(120, "BALANCED")["R-142"]["per_bar_reach"], 0.775)
        self.assertNotIn("R-142", D.arch_values(40, "BALANCED"))
        self.assertIn("no synthetic value", D.arch_values(40, "BALANCED")["status"])


class TestStats(unittest.TestCase):
    def test_fast_bootstrap_equals_weekboot(self):
        rng = np.random.default_rng(0)
        w = np.repeat(np.arange(12), 30)
        y = rng.random(360)
        a, g = D.week_boot_means(y, w, 200, 7)
        b = D.VS.WeekBoot(w, 200, 7).dist(lambda ix: float(y[ix].mean()))
        self.assertEqual(g, 12)
        np.testing.assert_allclose(a, b, atol=1e-12)

    def test_matched_difference_known_answer(self):
        # bin 0: opposed 1/2, not 3/4; bin 1: opposed 0/1, not 1/2; bin 2 holds no opposed bar
        y = [1, 0, 1, 1, 1, 0, 0, 1, 0, 1]
        o = [1, 1, 0, 0, 0, 0, 1, 0, 0, 0]
        b = [0, 0, 0, 0, 0, 0, 1, 1, 1, 2]
        r = D.matched_diff(y, np.array(o, bool), b, [0, 1] * 5, 100, 1)
        self.assertAlmostEqual(r["est"], (2 * (0.5 - 0.75) + 1 * (0 - 0.5)) / 3)
        self.assertAlmostEqual(r["est"], r["opposed_reach_matched"] - r["not_opposed_reach_matched"])
        r = D.matched_diff([1, 0], np.array([1, 0], bool), [0, 1], [0, 1], 100, 1)
        self.assertIsNone(r["est"])

    def test_matched_difference_ignores_a_pure_distance_effect(self):
        rng = np.random.default_rng(3)
        n = 40000
        b = rng.integers(0, 8, n)
        o = rng.random(n) < 0.1 + 0.08 * b                                # opposed bars sit farther away
        y = (rng.random(n) < 0.9 - 0.1 * b).astype(float)                 # reach depends on distance alone
        r = D.matched_diff(y, o, b, np.arange(n) // 1000, 500, 1)
        self.assertLess(y[o].mean() - y[~o].mean(), -0.1)
        self.assertLess(abs(r["est"]), 3 * r["se"])
        self.assertLess(r["se"], 0.02)


class TestRT22(unittest.TestCase):
    def test_opposed_needs_two_valid_rows_against(self):
        n = 1000
        ex = {"qH": [1] * n, "qS": [1] * n, "qE": [1] * n, "sH": [-1] * n, "sS": [-1] * 700 + [0] * 300, "sE": [1] * n}
        ex["qH"][600:650] = [0] * 50                                      # one row invalid: two valid rows, 1 against
        ex["qE"][600:620] = [0] * 20                                      # two invalid: dropped
        d = fixture([(0, K0, 1), (690, K1, 2)], extra=ex, highs={690: 110.25})   # H 5: bars 685..689 reach
        r = D.rt22([d], B=50)
        p = r["runs"][0]["parts"][0]
        self.assertEqual(p["dropped_fewer_than_2_valid_rows"], 20)
        self.assertEqual(p["n"], 375)
        self.assertAlmostEqual(p["opposed_share"], 50 / 375)              # bars 650..699
        self.assertEqual([b["d_atr"] for b in p["bins"]], [[1.0, 1.5]])
        self.assertAlmostEqual(p["difference_matched"]["est"], 5 / 50)
        self.assertEqual(r["runs"][0]["bias_rows"], ("D", "240", "60"))
        self.assertEqual(r["pooled"][0]["n"], 375)

    def test_planted_effect_and_null(self):
        kw = dict(n=9000, H=20)
        run = lambda s, g: D.DolRun(D.toy_run(seed=s, drift_against=g, **kw), "D2")   # noqa: E731
        eff = D.rt22([run(s, 0.25) for s in range(4)], B=300)["pooled"][0]["difference_matched"]
        nul = D.rt22([run(s, 0.0) for s in range(4)], B=300)["pooled"][0]["difference_matched"]
        self.assertLess(eff["ci"][1], 0)
        self.assertLess(abs(nul["est"]), 2.6 * nul["se"])
        self.assertIn("approximate", eff["label"])                        # fewer than 30 weeks
        p = D.rt22([run(0, 0.25)], B=50)["runs"][0]["parts"][0]
        self.assertTrue(p["reading"].startswith("no claim"), p["reading"])

    def test_scope(self):
        d = fixture([(0, K0, 1)], tf="60", extra={k: [1] * 1000 for k in D.HTF_FIELDS})
        self.assertIn("5m only", D.rt22([d])["runs"][0]["status"])
        ex = {k: [1] * 1000 for k in D.HTF_FIELDS}
        d = fixture([(0, K0, 1)], extra=ex, meta={"inputs": {"style": "Scalping", "autoFit": True}})
        self.assertIn("needs D/4H/1H", D.rt22([d])["reason"])
        d = fixture([(0, K0, 1)], extra=ex, meta={"inputs": None})
        self.assertIn("not recorded", D.rt22([d])["reason"])
        d = fixture([(0, K0, 1)])
        self.assertIn("field missing: qH", D.rt22([d])["reason"])


class TestToyAndCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rt_dol_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def dump(self, name, **kw):
        r = D.toy_run(**kw)
        p = os.path.join(self.tmp, name)
        rec = {k: [None if isinstance(x, float) and math.isnan(x) else x for x in v] for k, v in r.raw.items()}
        with open(p, "w") as f:
            json.dump({"records": rec, "meta": r.meta, "ohlc": {k: np.asarray(v).tolist() for k, v in r.ohlc.items()}}, f)
        return p

    def test_toy_hold_is_consistent(self):
        for mode in ("BALANCED", "FAST"):
            a = D.holds_r142(D.DolRun(D.toy_run(n=2000, mode=mode)))
            self.assertFalse(any(a["bad"].values()), a["bad"])

    def test_cli_with_dumps(self):
        p, out = self.dump("a.json", n=1500), os.path.join(self.tmp, "o.json")
        rc = rt.main(["--dumps", p + ",D2", "--only", "RT-21,RT-22", "--out", out])
        rep = load(out)
        self.assertEqual(rc, 3)                                           # the family RT-1..7 did not run
        self.assertEqual(rep["families"], {"RT-1..7": "NOT RUN"})
        self.assertEqual([rep["rows"][k]["status"] for k in ("RT-21", "RT-22")], ["RUN", "RUN"])
        self.assertEqual(rep["header"]["sutr_runs"][0]["ds"], "D2")
        self.assertEqual(rep["header"]["sutr_runs"][0]["sha256"], R.sha256_file(p))
        md = text(os.path.join(self.tmp, "o.md"))
        self.assertIn("## RT-21", md)
        self.assertIn("| ping-pong |", md)

    def test_env_and_manifest(self):
        p = self.dump("a.json", n=1000)
        man = os.path.join(self.tmp, "m.json")
        with open(man, "w") as f:
            json.dump({"series": [], "dumps": [{"path": "a.json", "ds": "D3"}]}, f)
        a = type("A", (), {"dumps": [p], "manifest": man})()
        os.environ["APEX_RT_DUMPS"] = p + ",D1"
        try:
            self.assertEqual(rt.load_dump_specs(a), [(p, ""), (p, "D1"), (p, "D3")])
        finally:
            del os.environ["APEX_RT_DUMPS"]

    def test_no_dumps_and_refusals(self):
        out = os.path.join(self.tmp, "o.json")
        self.assertEqual(rt.main(["--out", out]), 3)
        rep = load(out)
        self.assertEqual([rep["rows"][k]["status"] for k in ("RT-21", "RT-22")], ["NOT RUN"] * 2)
        self.assertIn("no SUT-R run given", rep["rows"]["RT-21"]["reason"])
        self.assertEqual(rt.main(["--data-lab", "--dumps", os.path.join(R.DATA_LAB, "x.json")]), 4)
        self.assertEqual(rt.main(["--dumps", os.path.join(self.tmp, "none.json")]), 2)

    def test_row_error_leaves_the_family_alone(self):
        p, out = self.dump("a.json", n=1000), os.path.join(self.tmp, "o.json")
        keep = rt.BUILT_DUMPS["RT-21"]

        def boom(ds, a):
            raise RuntimeError("planted")
        rt.BUILT_DUMPS["RT-21"] = boom
        try:
            rc = rt.main(["--dumps", p, "--only", "RT-21", "--out", out])
        finally:
            rt.BUILT_DUMPS["RT-21"] = keep
        rep = load(out)
        self.assertEqual((rc, rep["rows"]["RT-21"]["status"], rep["families"]), (3, "ERROR", {"RT-1..7": "NOT RUN"}))


if __name__ == "__main__":
    unittest.main()
