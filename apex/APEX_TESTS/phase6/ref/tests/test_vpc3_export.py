"""Tests of the parity export: the VP-C3 sets, the X-PAR probe fields and the VP-R7 request values (README "Parity
export").

Synthetic candles only (test_r67_export.walk and the 20-bar R-154 fixture). Expected values are recomputed here from
the candles, or read from the engine state right after M17 (E10), never from the exported field itself."""
import datetime as dt
import dataclasses
import math
import os
import sys
import unittest
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for _p in (P5, REF, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ref_s11_cone as S11  # noqa: E402
import run_plain as RP  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_htf as H  # noqa: E402
import sutr_liquidity as LQ  # noqa: E402
import sutr_sessions as S  # noqa: E402
from sutr_types import SRC_IMB, SRC_SWING  # noqa: E402
from test_r67_export import walk  # noqa: E402

N = 1200
SC = {"symbol": "BTC", "tf": "60"}
FIXTURE = os.path.normpath(os.path.join(REF, "..", "parity", "fixtures", "r79_tracker_before_engine.csv"))
LIVE = (4, 5, 6, 11)


def same(a, b):
    return a == b or (isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b))


class Spy(E.Engine):
    """The engine, with the state read as step E10 leaves it."""

    def _call(self, step, mod, fn, *a, **k):
        r = super()._call(step, mod, fn, *a, **k)
        if fn == "step_m17":
            bar, bo = a[-2], a[-1]
            es, atr = self.es, float(bo.m02.atr14)
            pool = {q.key(): q for q in es.m04.lqPool}
            tgt = {1: r.bestUp, -1: r.bestDn}
            self.snap[bar.i] = {
                "pool": {k: (int(q.side), int(q.src), q.wT0, (q.oTop + q.oBot) / 2.0, int(q.confT), float(q.price),
                             int(q.st), abs(q.price - bar.close) / atr, float(q.pPrior)) for k, q in pool.items()},
                "tgt": {s: None if t is None else t.key() for s, t in tgt.items()},
                "fvg": [(int(j), z.dir, z.top, z.bottom, z.ce, z.formT, z.mitig, z.oTop, z.oBot)
                        for j, zs in ((0, es.m07.imFvg), (1, es.m07.imIfvg)) for z in zs]}
        return r


def spy_run(c, sc, confirmed=True):
    e = Spy(E.build_context(c, dict(sc), confirmed, None, E.Registry()))
    e.snap = {}
    return e, e.run()


def pivots(c, p):
    """MATH F-08 by its definition: bar i is a pivot high iff its high is > the p highs before and >= the p after."""
    out = {}
    for t in range(2 * p, len(c)):
        i = t - p
        for side, k, sg in ((1, "high", 1.0), (-1, "low", -1.0)):
            x = [sg * c[j][k] for j in range(i - p, i + p + 1)]
            if all(x[p] > v + 1e-9 for v in x[:p]) and all(x[p] >= v - 1e-9 for v in x[p + 1:]):
                out.setdefault(t, []).append((p, side, c[i][k], c[i]["openTime"]))
    return out


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not hasattr(Base, "out"):
            Base.c = walk(N, seed=7)
            Base.eng, Base.out = spy_run(Base.c, SC)
            Base.r = Base.out["records"]
            Base.ran = [i for i in range(N) if Base.r["engine"][i] == 1]

    def cand(self, i, s):
        """[(d, key)] of the live pool objects of side s on bar i, nearest first, then the smaller key."""
        return sorted((v[7], k) for k, v in self.eng.snap[i]["pool"].items() if v[0] == s and v[6] in LIVE)


class TestSets(Base):
    def test_one_value_per_bar_record_only(self):
        for f in E.PARITY_FIELDS:
            self.assertEqual(len(self.r[f]), N, f)
            self.assertFalse(E.RECORD_BY_NAME[f].plot, f)
        for f in E.VPC3_FIELDS:
            self.assertEqual(E.RECORD_BY_NAME[f].default, (), f)
            self.assertTrue(all(isinstance(v, tuple) and all(isinstance(m, tuple) for m in v) for v in self.r[f]), f)
            self.assertTrue(any(self.r[f]), f)
        self.assertEqual(E.PARITY_FIELDS[:6], E.VPC3_FIELDS)
        self.assertEqual([f.name for f in E.RECORD_FIELDS[-len(E.PARITY_FIELDS):]], list(E.PARITY_FIELDS))

    def test_pivot_events_are_f08_at_the_confirmation_bar(self):
        want, n = {}, 0
        for p in (3, 5):
            for t, v in pivots(self.c, p).items():
                want.setdefault(t, []).extend(v)
        for i in range(N):
            w = sorted(want.get(i, [])) if self.r["engine"][i] == 1 else []
            self.assertEqual(self.r["m03PivotEvents"][i], tuple(w), i)
            n += len(w)
        self.assertGreater(n, 200)

    def test_pool_keys_leave_e10(self):
        for i in self.ran:
            v = self.r["m04Keys"][i]
            self.assertEqual(set(v), set(self.eng.snap[i]["pool"]), i)
            self.assertEqual(len(v), self.r["nPool"][i], i)

    def test_fvg_records(self):
        seen, mit = {0: 0, 1: 0}, set()
        for i in self.ran:
            v, st = self.r["m07Records"][i], self.eng.snap[i]["fvg"]
            self.assertEqual(sorted(v), sorted(x[:7] for x in st), i)
            self.assertEqual(len(v), self.r["nFvg"][i] + self.r["nIfvg"][i], i)
            for x in st:
                self.assertAlmostEqual(x[4], (x[7] + x[8]) / 2.0, places=9)     # CE of the whole gap
                self.assertTrue(x[8] - 1e-9 <= x[3] <= x[2] + 1e-9 <= x[7] + 2e-9, x)   # live bounds inside it
                seen[x[0]] += 1
                mit.add(x[6])
        self.assertTrue(seen[0] and seen[1])
        self.assertTrue({0, 1} <= mit <= {0, 1, 2, 3}, mit)

    def test_fvg_member_from_the_candles(self):
        c, hit = self.c, 0                       # a new record: (high two bars ago, low now) for a bullish gap
        for i in self.ran:
            for f, d, top, bot, ce, form, m in self.r["m07Records"][i]:
                if f == 0 and form == c[i - 1]["openTime"] and m == 0:
                    lo, hi = (c[i - 2]["high"], c[i]["low"]) if d > 0 else (c[i]["high"], c[i - 2]["low"])
                    self.assertAlmostEqual(top, hi, places=9)
                    self.assertAlmostEqual(bot, lo, places=9)
                    self.assertAlmostEqual(ce, (hi + lo) / 2.0, places=9)
                    hit += 1
        self.assertGreater(hit, 20)

    def test_ranks(self):
        """§8.3 / R-17: the in-band candidates of a side in rank order are nearest first, then the smaller key; at most
        one ranked key is outside the band, the retained target (§8.1)."""
        many = 0
        for i in self.ran:
            sn, got = self.eng.snap[i], {1: {}, -1: {}}
            for *k, rank in self.r["m17Ranks"][i]:
                got[sn["pool"][tuple(k)][0]][rank] = tuple(k)
            for s in (1, -1):
                order = [got[s][j] for j in range(1, len(got[s]) + 1)]              # ranks are 1..n, no gap
                band = [k for d, k in self.cand(i, s) if 0.25 <= d <= 6.0]
                extra = [k for k in order if k not in band]
                self.assertEqual([k for k in order if k in band], band, i)
                self.assertIn(extra, ([], [sn["tgt"][s]]), i)
                many += len(band) > 2
        self.assertGreater(many, 100)

    def test_session_values_from_the_candles(self):
        """Asia and London start and end on the hour: high and low over the bars inside [start, end), shown from the
        first bar whose close is >= the end, EXACT on a 1h chart."""
        self.assertEqual(dict(E.SESSION_SRC), S.SESS_SRC)
        for src, tz, a, b in ((3, "Asia/Tokyo", 9, 13), (4, "Europe/London", 7, 10)):
            z = ZoneInfo(tz)
            last, inst, n = None, {}, 0
            for i, r in enumerate(self.c):
                loc = dt.datetime.fromtimestamp(r["openTime"] / 1000, z)
                if a <= loc.hour < b:
                    h = inst.setdefault(loc.date(), [-math.inf, math.inf])
                    h[0], h[1] = max(h[0], r["high"]), min(h[1], r["low"])
                    if loc.hour == b - 1:
                        last = tuple(h)
                if self.r["engine"][i] == 1 and last is not None:
                    self.assertEqual({m[0]: m[1:] for m in self.r["m12SessHL"][i]}.get(src), last, (src, i))
                    self.assertEqual(dict(self.r["m12Exact"][i])[src], 1)
                    n += 1
            self.assertGreater(n, 1000)

    def test_approx_flag_and_same_sessions(self):
        for i in range(N):
            self.assertEqual([m[0] for m in self.r["m12SessHL"][i]], [m[0] for m in self.r["m12Exact"][i]])
        self.assertIn(0, {dict(v).get(5) for v in self.r["m12Exact"]})      # NY AM 09:30 on 1h bars, no intrabars

    def test_non_engine_bars(self):
        _e, o = spy_run(self.c[:300], SC, [True] * 299 + [False])
        r = o["records"]
        self.assertEqual(r["engine"][-1], 0)
        first = r["engine"].index(1)
        self.assertGreater(first, 0)
        for f in E.PARITY_FIELDS:
            rf = E.RECORD_BY_NAME[f]
            if rf.kind == E.SERIES:
                continue
            want = math.nan if f in ("ringN", "apprUp", "apprDn") else rf.default       # ARCH §20.2 R-162 (b)
            self.assertTrue(all(same(v, want) for v in r[f][:first]), f)
            self.assertTrue(same(r[f][-1], rf.default if rf.kind == E.EVENT else r[f][-2]), f)

    def test_equal_sets_share_one_object(self):
        v = self.r["m04Keys"]
        self.assertTrue(all(v[i] is v[i - 1] for i in range(1, N) if v[i] == v[i - 1]))

    def test_dumps_leave_the_parity_fields_out(self):
        d = RP.write_dump(self.out, self.c, 0, "")
        self.assertEqual(set(d["records"]), set(self.r) - set(E.PARITY_FIELDS))
        self.assertTrue(set(E.PARITY_FIELDS) <= set(self.out["records"]))


class TestProbeFields(Base):
    def test_targets_candidates_and_challengers(self):
        n = 0
        for i in self.ran:
            sn = self.eng.snap[i]
            for s, u, sd in ((1, "u", "Up"), (-1, "d", "Dn")):
                band = [k for d, k in self.cand(i, s) if 0.25 <= d <= 6.0]
                c = band[0] if band else None
                self.assertTrue(same(float(sn["pool"][c][8]) if c else math.nan, self.r[f"pC{sd}"][i]), i)
                ch = self.r[f"r67K{sd}"][i]
                for nm, key in (("T", sn["tgt"][s]), ("C", c), ("K", None if ch is None else ch[:3])):
                    if key is None:
                        want = (math.nan,) * 3
                    else:
                        _s, src, w0, ce, conf, *_ = sn["pool"][key]
                        want = (float(key[2]), ce, float(conf))                # R-93, R-159 (a): wT0 is formT
                        if src in (SRC_SWING, SRC_IMB):                        # no window of its own: Liq.wT0 stays None
                            self.assertIsNone(w0)
                    got = tuple(self.r[f"{nm}{u}{f}"][i] for f in ("WT0", "Ce", "ConfT"))
                    self.assertTrue(all(map(same, want, got)), (i, nm, want, got))
                    n += nm == "K" and key is not None
        self.assertGreater(n, 20)

    def test_chart_swing_and_fvg_window_start(self):
        n = {5: 0, 1: 0}
        for i in self.ran:
            for u, sd in (("u", "Up"), ("d", "Dn")):
                t = self.r[f"r67T{sd}"][i]
                if t is not None and (t[6] == SRC_SWING or t[0] in (2, 3) and t[6] == SRC_IMB):
                    k = 5 if t[6] == SRC_SWING else 1                          # R-159 (a): wS stays R-93's
                    self.assertEqual((self.r[f"T{u}WT0"][i], t[3]), (t[2], t[2] - k * 3_600_000))
                    if k == 5:
                        self.assertEqual(self.r[f"T{u}ConfT"][i], t[2] + 6 * 3_600_000)
                    n[k] += 1
        self.assertTrue(n[5] > 20 and n[1] > 20, n)

    def test_d_inc(self):
        """R-159 (c): |P - C| / A on t of the target of the previous engine bar while it is live in lqPool, else na."""
        n = {"far": 0, "dead": 0, "live": 0}
        for a, i in zip(self.ran, self.ran[1:]):
            for s, sd in ((1, "Up"), (-1, "Dn")):
                k, got = self.eng.snap[a]["tgt"][s], self.r[f"dInc{sd}"][i]
                v = None if k is None else self.eng.snap[i]["pool"].get(k)
                if v is None or v[6] not in LIVE:
                    self.assertTrue(math.isnan(got), i)
                    n["dead"] += k is not None
                else:
                    self.assertEqual(got, v[7], i)
                    n["live"] += 1
                    if got > 6.6:                                             # not kept, still exported
                        self.assertNotEqual(self.eng.snap[i]["tgt"][s], k)
                        n["far"] += 1
        self.assertTrue(n["dead"] and n["live"], n)

    def test_d_inc_states(self):
        import sutr_ranking as RK
        from sutr_types import new_liq
        ctx = E.build_context(self.c[:30], SC, True, None, E.Registry(None, None))

        def one(st, d, in_pool=True):
            q = new_liq(1, 0, SRC_SWING, 1, 3600, 110.0, 110.0, 110.0, 1, 2, 0, 0, 0.01)
            q.st, q.dAtr, q.pPrior = st, d, 0.4
            stx, out = RK.M17StateX(), RK.M17OutX()
            stx.bestUp = q
            bo = type("B", (), {"m04": None, "m06": None})()
            t = RK._select_side(ctx, stx, 1, [q] if in_pool else [], bo, out, "tv9")
            return out.dInc[1], t is q
        for st in LIVE:
            self.assertEqual(one(st, 2.0), (2.0, True), st)
            self.assertEqual(one(st, 6.7), (6.7, False), st)                    # exported when d > 6.6
        for st in (3, 7, 8, 9, 10, 12, 13, 14):
            self.assertTrue(math.isnan(one(st, 2.0)[0]), st)
        self.assertTrue(math.isnan(one(4, 2.0, False)[0]))

    def test_protected_levels_exist_only_in_their_state(self):
        """R-158 (a), on every bar: protH only while S(5) is -1, protL only while it is +1, else na."""
        n = {1: 0, -1: 0}
        for i in range(N):
            st, h, lo = (self.r[f][i] for f in ("sStr", "protH", "protL"))
            self.assertTrue(st == -1 or math.isnan(h), i)
            self.assertTrue(st == 1 or math.isnan(lo), i)
            n[1] += st == 1 and not math.isnan(lo)
            n[-1] += st == -1 and not math.isnan(h)
        self.assertTrue(n[1] and n[-1])

    def test_shown_target(self):
        n = 0
        for i in self.ran:
            key = tuple(self.r[f"dolT{f}"][i] for f in ("Kind", "KeyTk", "FormT"))
            if math.isnan(key[0]):
                want = (math.nan, math.nan)
            else:
                v = self.eng.snap[i]["pool"][tuple(int(x) for x in key)]
                want = (float(key[2]), float(v[4]))
                n += 1
            self.assertTrue(same(self.r["dolTWT0"][i], want[0]) and same(self.r["dolTConfT"][i], want[1]), i)
        self.assertGreater(n, 500)

    def test_near_set_keys(self):
        for i in self.ran:
            for s, sd in ((1, "Up"), (-1, "Dn")):
                want = sorted(k for d, k in self.cand(i, s) if d <= 6.6)
                self.assertEqual(self.r[f"nk{sd}"][i], tuple(want), i)
                self.assertEqual(len(want), self.r[f"r67NearN{sd}"][i])

    def test_near_set_overflow_is_unrecorded(self):
        _e, o = spy_run(self.c[:300], dict(SC, r67_near_k=1, r67_dec_m=1))
        r = o["records"]
        for a, b in (("nkUp", "r67NearOvfUp"), ("nkDn", "r67NearOvfDn"), ("decPx", "r67DecOvf")):
            self.assertIn(1, r[b])
            self.assertEqual([v is None for v in r[a]], [v == 1 for v in r[b]], a)

    def test_decision_prices(self):
        n = 0
        for i in self.ran:
            dec, px = self.r["r67Dec"][i], self.r["decPx"][i]
            self.assertEqual(len(dec), len(px))
            for d, (p,) in zip(dec, px):
                self.assertAlmostEqual(abs(p - self.c[i]["close"]), d[4], places=9)      # q = abs(P - C_t)
                n += 1
        self.assertGreater(n, 50)

    def test_ring_approaching_and_reason_bits(self):
        ring = []
        for i in range(N):
            if self.r["engine"][i] == 1:
                ring += [(i, 1)] * (not math.isnan(self.r["etaStarUp"][i]))
                ring += [(i, 1)] * (not math.isnan(self.r["etaStarDn"][i]))
                ring = [x for x in ring if x[0] > i - 500]
                self.assertEqual(self.r["ringN"][i], len([x for x in ring if x[0] >= 513]), i)
                for sd in ("Up", "Dn"):
                    p = self.r[f"pPrior{sd}"][i]
                    self.assertEqual(self.r[f"appr{sd}"][i], int(p >= 0.5), i)
                rc = self.r["m03rc"][i]
                self.assertTrue(0 <= rc < 64)
        self.assertTrue(any(self.r["m03rc"]))

    def test_q_reg(self):
        """F-43: 1 once the tercile is unchanged for >= ceil(H / 6) bars, else 0.8."""
        g, age, h = None, 0, int(self.r["hH"][0])
        for i in self.ran:
            t = self.r["terc"][i]
            age = age + 1 if t == g else 1
            g = t
            if t in (0, 1, 2) and i > self.ran[0] + 200:
                self.assertIn(self.r["qReg"][i], (0.8, 1.0))
                if age > math.ceil(h / 6) + 1 or age < math.ceil(h / 6) - 1:
                    self.assertEqual(self.r["qReg"][i], 1.0 if age > math.ceil(h / 6) else 0.8, i)

    def test_cone_codes(self):
        for i in self.ran:
            st, raw, cap = self.r["coneStatus"][i], self.r["coneStatusRaw"][i], self.r["coneCap"][i]
            self.assertEqual(cap, 0)
            self.assertEqual(st, raw)                                            # no cap on BTC 1h
            if st == S11.NONE:
                self.assertEqual((self.r["coneStyle"][i], self.r["coneText"][i]), (0, 5))
            else:
                self.assertIn(self.r["coneStyle"][i], (1, 2))
                self.assertEqual(self.r["coneText"][i], S11.cone_text(st, cap))

    def test_cone_cap_constant_on_every_bar(self):
        o = E.run(self.c[:60], {"symbol": "NQ", "tf": "60"})["records"]           # EQIDX 1h, H = 60
        self.assertEqual(set(o["coneCap"]), {2})

    def test_discards_are_counted(self):
        n = 0                                       # a HOLE in the walk: every pending probe over it is discarded
        c = self.c[:800] + [dict(r, openTime=r["openTime"] + 72 * 3_600_000, closeTime=r["closeTime"] + 72 * 3_600_000)
                            if r.get("closeTime") else dict(r, openTime=r["openTime"] + 72 * 3_600_000)
                            for r in self.c[800:1000]]
        r = E.run(c, SC)["records"]
        for i in range(len(c)):
            n += r["calDiscBar"][i]
            self.assertEqual(r["calDisc"][i], n, i)
        self.assertGreater(n, 0)


class TestR7(unittest.TestCase):
    def rows(self, c, k, frm):
        """k intrabars per chart bar, from chart bar `frm` on."""
        step = 3_600_000 // k
        return [{"time": r["openTime"] + j * step, "open": r["open"], "high": r["high"], "low": r["low"],
                 "close": r["close"], "volume": 1.0} for r in c[frm:] for j in range(k)]

    def test_from_and_k(self):
        c = walk(60, seed=7)
        ctx = E.build_context(c, SC, True, None, E.Registry(None, None))
        s = S.series_m12(ctx)
        self.assertTrue(np.all(np.isnan(s["m12_r7From"])))                       # no lower-TF bars supplied
        self.assertEqual(set(s["m12_r7k"]), {2.0})                               # R-112: 1h with the :30 grid
        ctx.lower = lambda tf: self.rows(c, 2, 7) if tf == "30" else None
        s = S.series_m12(ctx)["m12_r7From"]
        self.assertTrue(np.all(np.isnan(s[:7])))
        self.assertEqual(set(s[7:]), {float(c[7]["openTime"])})

    def test_unused_request_has_one_intrabar_per_bar(self):
        for tf, ms in (("5", 300_000), ("240", 14_400_000)):
            c = walk(40, tf_ms=ms, seed=7)
            s = S.series_m12(E.build_context(c, {"symbol": "BTC", "tf": tf, "inputs": {}}, True, {"sources": {
                "sessions": False}} if tf == "240" else None, E.Registry(None, None)))
            self.assertEqual(set(s["m12_r7k"]), {1.0})
            self.assertEqual(set(s["m12_r7From"]), {float(c[0]["openTime"])})


class TestSessionBeforeTheEngine(unittest.TestCase):
    def test_r154_tracker_starts_before_the_first_engine_bar(self):
        rows = pd.read_csv(FIXTURE)
        c = [dict(openTime=int(r.time), closeTime=int(r.time) + 300_000, open=float(r.open), high=float(r.high),
                  low=float(r.low), close=float(r.close), volume=float(r.volume)) for r in rows.itertuples()]
        o = E.run(c, {"symbol": "NQ", "tf": "5"})
        got = [v for v in o["records"]["m12SessHL"] if v]
        self.assertTrue(got)
        self.assertIn(20233.5, [m[1] for m in got[-1]])


class TestRequestValues(unittest.TestCase):
    """VP-R7 (R-157): the elements the R1-R6 calls return, as series_m13 series in held form."""
    @classmethod
    def setUpClass(cls):
        cls.ctx = E.build_context(walk(4000, seed=7), SC, True, {"style": "Day Trading"}, E.Registry(None, None))
        cls.m = H.series_m13(cls.ctx)

    def test_state_elements(self):
        for k in "HSE":
            sw, it, s = (self.m[f"m13_{c}{k}"] for c in ("sw", "in", "s"))
            has = ~np.isnan(self.m[f"m13_t1{k}"])                  # a value once the row has a completed bar
            np.testing.assert_array_equal(~np.isnan(sw), has)
            np.testing.assert_array_equal(~np.isnan(it), has)
            np.testing.assert_array_equal(np.where(sw != 0, sw, it)[has], s[has])
        self.assertTrue(np.any(self.m["m13_swS"] != self.m["m13_inS"]))

    def test_fvg_request_form(self):
        """R-158 (b), rebuilt from the daily bars of the 1h candles (BTC day = UTC day)."""
        day = {}
        for t, h, lo, cl in zip(self.ctx.time, self.ctx.high, self.ctx.low, self.ctx.close):
            x = day.setdefault(int(t) // 86_400_000, [int(t), float(h), float(lo), float(cl)])
            x[1], x[2], x[3] = max(x[1], h), min(x[2], lo), float(cl)
        ids = sorted(day)
        b = [day[j] for j in ids]
        atr = H.rc.atr(*(np.array([x[j] for x in b]) for j in (1, 2, 3)), 14)
        val = []
        for j, x in enumerate(b):
            d, top, bot, t = 0.0, math.nan, math.nan, math.nan
            if j >= 1:
                t = ids[j - 1] * 86_400_000.0        # R-163 (b); a D bar opens at 00:00 UTC, also the first, cut one
            if j >= 2:
                h2, l2, k = b[j - 2][1], b[j - 2][2], 0.15 * atr[j]
                if x[2] > h2 and x[2] - h2 >= k:
                    d, top, bot = 1.0, x[2], h2
                elif x[1] < l2 and l2 - x[1] >= k:
                    d, top, bot = -1.0, l2, x[1]
            val.append((d, top, bot, t))
        at, seen = {j: n for n, j in enumerate(ids)}, set()
        for i, t in enumerate(self.ctx.time):
            j = at[int(t) // 86_400_000] - 1
            want = (math.nan,) * 4 if j < 0 else val[j]
            got = tuple(float(self.m[f"m13_rfv{c}"][i]) for c in ("Dir", "Top", "Bot", "T"))
            self.assertTrue(all(map(same, want, got)), (i, want, got))
            seen.add(got[0])
        self.assertTrue({0.0, 1.0, -1.0} <= seen, seen)

    def test_held_pivots_and_next_open(self):
        self.ctx.series.update(self.m)
        for k in "HS":
            for p in ("ph", "pl"):
                ev = {c: self.m[f"m13_{p}{c}{k}"] for c in ("", "T", "N")}
                held = {c: self.m[f"m13_h{p}{c}{k}"] for c in ("", "T", "N")}
                last, n = {c: math.nan for c in ev}, 0
                for i in range(self.ctx.n):
                    if not math.isnan(ev[""][i]):
                        last = {c: float(v[i]) for c, v in ev.items()}
                        self.assertEqual(last["N"], LQ.row_open_after(self.ctx, k, int(last["T"]), i))   # R-93 wT1
                        n += 1
                    for c in ev:
                        self.assertTrue(same(float(held[c][i]), last[c]), (k, p, c, i))
                self.assertGreater(n, 0)
            warm = ~np.isnan(self.m[f"m13_hph{k}"]) & ~np.isnan(self.m[f"m13_hpl{k}"])
            np.testing.assert_array_equal(self.m[f"m13_warm{k}"] > 0, warm)

    def test_unswept_rule(self):
        """R-159 (b): an equal print keeps the flag, one tick beyond clears it, a new pivot restarts it."""
        hi = [1, 2, 3, 9, 4, 3, 2, 5, 9, 6, 9.25, 7, 6, 5, 9.0]
        #              p        c     =     x                      pivot bar 3, confirmed on row bar 6
        z = np.zeros(len(hi), bool)
        has, pb = z.copy(), np.full(len(hi), -1)
        has[6], pb[6] = True, 3
        self.assertEqual(H.unswept(hi, pb, has, 1).tolist(), [0] * 6 + [1] * 4 + [0] * 5)
        has[13], pb[13] = True, 10                                              # bar 10 is the new pivot
        self.assertEqual(H.unswept(hi, pb, has, 1).tolist(), [0] * 6 + [1] * 4 + [0] * 3 + [1, 1])
        self.assertEqual(H.unswept([-x for x in hi], pb, has, -1).tolist(), [0] * 6 + [1] * 4 + [0] * 3 + [1, 1])
        has[12], pb[12], has[13] = True, 8, False                               # beyond its price before it confirms
        self.assertEqual(H.unswept(hi, pb, has, 1).tolist(), [0] * 6 + [1] * 4 + [0] * 5)

    def test_held_4h_pivots_from_the_candles(self):
        """The STF row (4h) rebuilt from the 1h candles: on every chart bar the last F-08 pivot confirmed on a completed
        4h bar, i.e. on the bars before the one that holds the chart bar."""
        c = [dict(openTime=int(t), high=float(h), low=float(lo)) for t, h, lo in
             zip(self.ctx.time, self.ctx.high, self.ctx.low)]
        b4 = {}
        for r in c:
            x = b4.setdefault(r["openTime"] // 14_400_000, dict(openTime=r["openTime"], high=r["high"], low=r["low"]))
            x["high"], x["low"] = max(x["high"], r["high"]), min(x["low"], r["low"])
        ids = sorted(b4)
        pv, at, cur = pivots([b4[j] for j in ids], 3), {j: n for n, j in enumerate(ids)}, {1: math.nan, -1: math.nan}
        done, un, both = 0, {1: False, -1: False}, set()
        for i, r in enumerate(c):
            while done < at[r["openTime"] // 14_400_000]:                 # every 4h bar completed before this bar
                x = b4[ids[done]]
                un[1], un[-1] = un[1] and not x["high"] > cur[1], un[-1] and not x["low"] < cur[-1]
                for _p, side, px, _t in pv.get(done, []):
                    cur[side], un[side] = px, True              # the 3 bars after a pivot bar are never beyond it
                done += 1
            for s, nm in ((1, "hphU"), (-1, "hplU")):
                self.assertEqual(self.m[f"m13_{nm}S"][i], float(un[s]), (nm, i))
                both.add(un[s])
            self.assertTrue(same(float(self.m["m13_hphS"][i]), cur[1]), i)
            self.assertTrue(same(float(self.m["m13_hplS"][i]), cur[-1]), i)
        self.assertEqual(both, {True, False})

    def test_discarded_row_is_empty(self):
        self.assertFalse(np.any(self.m["m13_warmE"]))      # EXE 1h on a 1h chart is discarded (§16.1 R3)
        for c in ("hph", "hpl", "t1", "sw", "in"):
            self.assertTrue(np.all(np.isnan(self.m[f"m13_{c}E"])))

    def test_exe_row_values(self):
        c = walk(900, tf_ms=900_000, seed=7)
        m = H.series_m13(E.build_context(c, {"symbol": "BTC", "tf": "15"}, True, None, E.Registry(None, None)))
        self.assertTrue(np.any(m["m13_swE"]) and not np.all(np.isnan(m["m13_hphE"])))
        warm = ~np.isnan(m["m13_hphE"]) & ~np.isnan(m["m13_hplE"])
        np.testing.assert_array_equal(m["m13_warmE"] > 0, warm)


class TestNonEngineBars(unittest.TestCase):
    """ARCH §20.2 R-162 (b): terc, newMask, ringN and the flags pack (apprUp, apprDn) on a confirmed bar with dataOK
    false. A walk, then no range until ATR14 is 0 under nine digits, then the walk again."""

    OFF = ("newMask", "terc", "ringN", "apprUp", "apprDn")

    def test_export_shows_the_bar_itself(self):
        c = [dict(x) for x in walk(1000, seed=5)]
        flat = float(c[539]["close"])
        for x in c[540:960]:
            x.update(open=flat, high=flat, low=flat, close=flat)
        c[960].update(open=flat, high=flat + 50.0, low=flat, close=flat + 50.0)
        for x in c[961:]:
            x.update(open=flat + 50.0, high=flat + 60.0, low=flat + 40.0, close=flat + 50.0)
        sc = {"symbol": "BTC", "tf": "60"}
        self.assertEqual(tuple(f.name for f in E.RECORD_FIELDS if f.off is not None), self.OFF)
        new = E.run([dict(x) for x in c], sc)
        fields, E.RECORD_FIELDS = E.RECORD_FIELDS, tuple(dataclasses.replace(f, off=None) for f in E.RECORD_FIELDS)
        try:
            old = E.run([dict(x) for x in c], sc)                # the kinds' own rule: the last engine bar's value
        finally:
            E.RECORD_FIELDS = fields
        ran = np.asarray(new["records"]["engine"]) == 1
        off = np.flatnonzero(~ran)
        self.assertTrue(np.any(off > 540) and ran[-1] and ran[539])
        self.assertEqual((new["alerts"], new["drawings"]), (old["alerts"], old["drawings"]))
        for k, v in new["records"].items():
            w = old["records"][k]
            for i in range(len(c)) if k not in self.OFF else np.flatnonzero(ran):
                self.assertTrue(v[i] == w[i] or repr(v[i]) == repr(w[i]), (k, i))
        ctx = E.build_context([dict(x) for x in c], sc, True, None, E.Registry(None, None))
        m = H.series_m13(ctx)
        late = off[off > 540]
        for i in off:
            for k in ("terc", "ringN", "apprUp", "apprDn"):
                self.assertTrue(math.isnan(new["records"][k][i]), (k, i))
            want = sum(int(m[f"m13_{k}"][i] > 0) << j
                       for j, k in enumerate(("pdNew", "pwNew", "pmNew", "newH", "newS", "newE")))
            self.assertEqual(new["records"]["newMask"][i], want, i)
        self.assertTrue(any(new["records"]["newMask"][i] & 1 for i in late))       # a new day on an engine-off bar
        self.assertFalse(any(math.isnan(old["records"]["terc"][i]) for i in late))
        self.assertTrue(all(old["records"]["ringN"][i] > 0 for i in late))


if __name__ == "__main__":
    unittest.main()
