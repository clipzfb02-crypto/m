#!/usr/bin/env python3
"""Independent verification of ref_s15_o7 (verifier, 2026-12-06; the writer's tests are test_ref_s15_o7.py).

Everything compared against the reference here is re-derived in this file from ARCH §12.8, MATH F-48, F-64,
F-65, F-67 (as amended) and D12, not from the reference's code:
  1 hand-built bars for the O7 rules (tie, exact touch vs one-tick trade-through, gap exits after the entry bar
    only, invalid entries and the D1 alternative, SELL, H = 1, PENDING at the data end) against hard-coded
    outcomes and an own first-event engine;
  2 placebo slots on a synthetic clock with a gap (warm-up edge 513 in / 453 out), the F-65 hash, the 29/30-marker
    geometry switch with a marker on the slot bar, the even-count median;
  3 real data (NQ 1h FAST H 60 ring 300; NQ 1h BALANCED H 20 ring 40): toy markers through run_ledgers, compared
    with an own ATR, O7 engine, slots, hash, geometry, rings, paired-block verdict and n_eff on sampled bars;
  4 the fixes of this verification: the n_eff knife-edge guard (D18), exit-price and statistics tolerances in
    check(), the scan-text grammar (ARCH §7.1 R form, §9.3 range check, BAND_TXT, K4, E2 C3 provisional) and
    bar_time labels;
  5 PineTS: tests/fixtures/s15_verifier_twin.pine (NOT APEX) must PASS check on NQ 1h FAST (exit prices written
    with `:=`, rounded by PineTS) and NQ 1h BALANCED H 20 (the n_eff knife-edge occurs), and a copy with a
    touch-only target rule must FAIL on ES 5m.
Groups 3 and 5 skip, with a reason, when data, node or the harness is missing.
Run: $SP/apexvenv/bin/python -I -m unittest discover -s apex/APEX_TESTS/phase5/ref/tests -p 'test_ref_s15*'
"""
from __future__ import annotations

import collections
import json
import math
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
sys.path.insert(0, REF)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ref_s15_o7 as R  # noqa: E402
import refcommon as rc  # noqa: E402

NAN = float("nan")
NODE = shutil.which("node")
TWIN = os.path.join(HERE, "fixtures", "s15_verifier_twin.pine")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))
CODE = {"PENDING": 0, "TARGET": 1, "STOP": 2, "TIME": 3, "INVALID": 4}


def has_data(*ids):
    try:
        return all(os.path.isfile(rc.data_path(i)) for i in ids)
    except Exception:  # noqa: BLE001
        return False


# =====================================================================================================================
# own implementations (verifier's, from ARCH / MATH)
# =====================================================================================================================
def my_atr14(h, l, c):
    """Wilder ATR14: TR0 = high − low; seed = mean of the first 14 TR at bar 13; then A += (TR − A)/14."""
    n = len(c)
    tr = np.empty(n)
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum.reduce([h[1:] - l[1:], np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])])
    A = np.full(n, np.nan)
    A[13] = tr[:14].mean()
    for i in range(14, n):
        A[i] = A[i - 1] + (tr[i] - A[i - 1]) / 14.0
    return A


def my_o7(o, h, l, c, bar, s, T, I, H, tick, strict=False):
    """ARCH §12.8 as a first-event search: entry at O[bar+1]; invalid if s(O − I) <= 0 or s(T − O) <= 0 (strict: < 0);
    after the entry bar an open at/beyond I or T exits at that open; stop by touch, target by a one-tick
    trade-through, stop first; time exit at close[bar + H]; PENDING when the data ends first."""
    n = len(c)
    e = bar + 1
    if e >= n:
        return "PENDING", -1, NAN, NAN
    fill = o[e]
    bad = (s * (fill - I) < 0 or s * (T - fill) < 0) if strict else (s * (fill - I) <= 0 or s * (T - fill) <= 0)
    if bad:
        return "INVALID", e, fill, NAN
    last = bar + H
    for b in range(e, min(last, n - 1) + 1):
        if b > e and s * (o[b] - I) <= 0:
            return "STOP", b, fill, o[b]
        if b > e and s * (o[b] - T) >= 0:
            return "TARGET", b, fill, o[b]
        if (l[b] <= I) if s == 1 else (h[b] >= I):
            return "STOP", b, fill, I
        if (h[b] >= T + tick) if s == 1 else (l[b] <= T - tick):
            return "TARGET", b, fill, T
        if b == last:
            return "TIME", b, fill, c[b]
    return "PENDING", -1, fill, NAN


def my_side(tau):
    P = 2 ** 26 - 5
    x = tau % P
    h1 = (x * x + 12345) % P
    h2 = (h1 * h1 + 54321) % P
    return 1 if h2 > P // 2 else -1


def my_wblk_tau(H, tf_ms, rho):
    """MATH F-48 with the RT_pine floor: S_p = max(1, round(H/12)); W_cal = max(10,000, 1,300 S_p);
    W_blk = max(2H, min(max(4H, B_d), W_cal/25), ceil(W_cal/250)); W_blk,τ = ceil(W_blk/ρ)."""
    Sp = max(1, int(math.floor(H / 12.0 + 0.5)))
    Wcal = max(10_000, 1_300 * Sp)
    Bd = int(math.floor(86_400_000 / tf_ms + 0.5))
    W = max(2 * H, min(max(4 * H, Bd), Wcal / 25.0), math.ceil(Wcal / 250.0))
    return int(math.ceil(W / rho))


def my_u(v):
    v = max(v, 0.0)
    return math.sqrt((v + 10.0) * math.log((v + 10.0) / (10.0 * 0.05 ** 2)))


def my_stats(closed, b, ring):
    """Ring and verdict state at the end of bar b, from scratch: closes ordered by (exit bar, open order), the last
    `ring` per role; M vs P records with median geometry; paired blocks (F-67 amended, gross R); n_eff,M (D12)."""
    cl = [x for x in closed if x["xb"] <= b]
    rings = {ro: [x for x in cl if x["role"] == ro][-ring:] for ro in "MRP"}
    m = rings["M"]
    p = [x for x in rings["P"] if x["geo"] == 1]
    out = {"nM": len(m), "nP": len(p), "dHat": NAN, "h": NAN, "neffM": NAN, "verdict": -1}
    blocks = sorted({x["blk"] for x in m} | {x["blk"] for x in p})
    G = len(blocks)
    out["G"] = G
    if m:
        mu = sum(x["g"] for x in m) / len(m)
        dev = collections.defaultdict(float)
        for x in m:
            dev[x["blk"]] += x["g"] - mu
        ss = sum((x["g"] - mu) ** 2 for x in m)
        VM = len(dev) / (len(dev) - 1) * sum(v * v for v in dev.values()) if len(dev) >= 2 else NAN
        deff = max(1.0, VM / ss) if (VM == VM and ss > 0) else 1.0
        out["neffM"] = len(m) / deff
    if len(m) >= 2 and len(p) >= 2 and G >= 2:
        muM = sum(x["g"] for x in m) / len(m)
        muP = sum(x["g"] for x in p) / len(p)
        dM, dP = collections.defaultdict(float), collections.defaultdict(float)
        for x in m:
            dM[x["blk"]] += x["g"] - muM
        for x in p:
            dP[x["blk"]] += x["g"] - muP
        V = G / (G - 1) * sum((dM[g] / len(m) - dP[g] / len(p)) ** 2 for g in blocks)
        d = muM - muP
        hw = my_u(len(m) ** 2 * V) / len(m)
        out["dHat"], out["h"] = d, hw
        if out["neffM"] >= 30 - 1e-9 and G >= 20:
            lo, hi = d - hw, d + hw
            out["verdict"] = 1 if lo > 0.02 else 2 if hi < -0.02 else 3 if (lo > -0.02 and hi < 0.02) else 4
    return out


def toy_markers(df, A, every, bal, symbol, tick):
    """The twin's toy markers: emission at bar % every == 50 % every (bar >= 20); side alternates by bar // every;
    T, I = C ± 2.2/1.7·A rounded to the tick; FAST decision = emission bar, BALANCED = emission bar − 1."""
    cl = df["close"].to_numpy(float)
    rows = []
    for b in range(20, len(df)):
        if b % every != 50 % every:
            continue
        s = 1 if (b // every) % 2 == 0 else -1
        d = b - 1 if bal else b
        if not A[d] == A[d]:
            continue
        C, Ad = cl[d], A[d]
        T = round((C + s * 2.2 * Ad) / tick) * tick
        I = round((C - s * 1.7 * Ad) / tick) * tick
        rows.append({"bar": b, "side": s, "C": C, "T": T, "I": I, "mode": R.MODE_BAL if bal else R.MODE_FAST,
                     "c": float(R.preset_cost(symbol, np.array([C]))[0]), "A": Ad})
    return pd.DataFrame(rows)


def bars(rows):
    a = np.array(rows, dtype=float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3]


# =====================================================================================================================
# 1 hand-built O7 cases
# =====================================================================================================================
class TestO7HandCases(unittest.TestCase):
    TICK = 0.25

    def run_both(self, rows, s, T, I, H=5, cost=0.5, C=100.0, **kw):
        o, h, l, c = bars(rows)
        S = abs(C - I)
        ref = R.o7_trade(o, h, l, c, 0, s, T, I, cost, S, H, self.TICK, **kw)
        mine = my_o7(o, h, l, c, 0, s, T, I, H, self.TICK, strict=kw.get("invalid_rule") == "strict")
        self.assertEqual(R.STATUS_NAME[ref["status"]], mine[0])
        if mine[0] not in ("PENDING",):
            self.assertEqual(ref["exitBar"], mine[1])
        if mine[0] in ("TARGET", "STOP", "TIME"):
            self.assertEqual(ref["exit"], mine[3])
            self.assertAlmostEqual(ref["netR"], (s * (mine[3] - mine[2]) - cost) / S, places=12)
            self.assertAlmostEqual(ref["grossR"], s * (mine[3] - mine[2]) / S, places=12)
        return ref

    def test_tie_is_stop_at_I(self):
        r = self.run_both([(100, 100, 100, 100), (100, 100.5, 99.5, 100), (100, 102.25, 98, 101)], 1, 102, 98)
        self.assertEqual((r["status"], r["exitBar"], r["exit"], r["tie"]), (R.STOP, 2, 98.0, 1))
        self.assertAlmostEqual(r["netR"], (-2 - 0.5) / 2)

    def test_exact_touch_is_not_a_target(self):
        r = self.run_both([(100, 100, 100, 100), (100, 101, 99.5, 100), (100, 102, 99, 101), (101, 102.25, 100, 102)],
                          1, 102, 98)
        self.assertEqual((r["status"], r["exitBar"], r["exit"], r["gap"]), (R.TARGET, 3, 102.0, 0))

    def test_gap_exits_after_entry_only(self):
        r = self.run_both([(100, 100, 100, 100), (100, 101, 99, 100), (97.5, 98, 97, 97.75)], 1, 102, 98)
        self.assertEqual((r["status"], r["exitBar"], r["exit"], r["gap"]), (R.STOP, 2, 97.5, 1))
        r = self.run_both([(100, 100, 100, 100), (100, 101, 99, 100), (103, 104, 102.5, 103)], 1, 102, 98)
        self.assertEqual((r["status"], r["exitBar"], r["exit"], r["gap"]), (R.TARGET, 2, 103.0, 1))
        # an entry-bar extreme beyond I is a touch at I, not a gap exit (D2)
        r = self.run_both([(100, 100, 100, 100), (99, 99.5, 97, 98)], 1, 102, 98)
        self.assertEqual((r["status"], r["exitBar"], r["exit"], r["gap"]), (R.STOP, 1, 98.0, 0))

    def test_invalid_entries_and_D1_alternative(self):
        r = self.run_both([(100, 100, 100, 100), (98, 99, 97.5, 98.5)], 1, 102, 98)       # open == I
        self.assertEqual((r["status"], r["exitBar"]), (R.INVALID, 1))
        self.assertTrue(math.isnan(r["netR"]))
        r = self.run_both([(100, 100, 100, 100), (102, 102.5, 101, 102)], 1, 102, 98)     # open == T
        self.assertEqual(r["status"], R.INVALID)
        r = self.run_both([(100, 100, 100, 100), (98, 99, 97.5, 98.5)], 1, 102, 98, invalid_rule="strict")
        self.assertEqual((r["status"], r["exitBar"], r["exit"]), (R.STOP, 1, 98.0))      # strict: valid, stopped

    def test_sell_one_tick_through(self):
        r = self.run_both([(100, 100, 100, 100), (100, 100.5, 99, 100), (99, 99.5, 98, 98.5),
                           (98.5, 99, 97.75, 98)], -1, 98, 102)
        self.assertEqual((r["status"], r["exitBar"], r["exit"]), (R.TARGET, 3, 98.0))
        self.assertAlmostEqual(r["grossR"], (100 - 98) / 2)

    def test_time_exit_H1_and_pending(self):
        r = self.run_both([(100, 100, 100, 100), (100, 101, 99, 100.75)], 1, 102, 98, H=1)
        self.assertEqual((r["status"], r["exitBar"], r["exit"]), (R.TIME, 1, 100.75))
        r = self.run_both([(100, 100, 100, 100), (100, 101, 99, 100.5), (100.5, 101, 99, 100)], 1, 102, 98, H=5)
        self.assertEqual((r["status"], r["entryBar"], r["fill"]), (R.PENDING, 1, 100.0))
        r = self.run_both([(100, 100, 100, 100)], 1, 102, 98)
        self.assertEqual((r["status"], r["entryBar"]), (R.PENDING, -1))


# =====================================================================================================================
# 2 placebo slots and geometry on a synthetic clock
# =====================================================================================================================
class TestPlaceboSlotsGeometry(unittest.TestCase):
    def setUp(self):
        H, tf = 60, 3_600_000
        n = 800
        tau = 60 * 1000 - 513 + np.arange(n, dtype=np.int64)
        tau[650:] += 37                                       # a 37-hour gap (session break / missing data)
        self.H, self.tf, self.tau = H, tf, tau
        cl = 20_000 + np.arange(n) * 0.25
        self.df = pd.DataFrame({"time": tau * tf, "open": cl, "high": cl + 5, "low": cl - 5, "close": cl})
        self.A = np.full(n, 10.0)

    def test_slots_warmup_and_gap(self):
        got = R.placebo_slots(self.df["time"].to_numpy(), self.tf, self.H)
        exp = [b for b in range(513, len(self.tau)) if self.tau[b] % self.H == 0]
        self.assertEqual(list(got), exp)
        self.assertEqual(got[0], 513)
        self.assertEqual(self.tau[453] % 60, 0)                # a slot clock tick before the warm-up: excluded
        self.assertNotIn(453, list(got))

    def test_geometry_switch_and_median(self):
        a_vals = np.linspace(1.0, 3.9, 30)[::-1]               # distinct; the 30th marker sits on slot bar 573
        mbars = list(range(100, 129)) + [573]
        rows = []
        for k, b in enumerate(mbars):
            C = float(self.df["close"][b])
            s = 1 if k % 2 == 0 else -1
            rows.append({"bar": b, "side": s, "C": C, "T": C + s * a_vals[k] * 10.0, "I": C - s * (a_vals[k] / 2) * 10.0,
                         "mode": R.MODE_FAST, "c": 1.0, "A": 10.0})
        mk = pd.DataFrame(rows)
        op, sl = R.placebo_opens(self.df, self.A, mk, self.H, self.tf, "NQ", perm_mode="all")
        o513 = op[op.bar == 513].iloc[0]
        o573 = op[op.bar == 573].iloc[0]
        self.assertEqual(int(o513.geo), 0)                     # 29 markers so far: E12 C2 defaults
        self.assertEqual((o513.a, o513.b), (2.0, 1.9))
        self.assertEqual(int(o573.geo), 1)                     # emission bar <= slot bar counts
        srt = sorted(a_vals)
        self.assertAlmostEqual(o573.a, (srt[14] + srt[15]) / 2, places=12)
        self.assertAlmostEqual(o573.a, statistics.median(a_vals), places=12)
        self.assertAlmostEqual(o573.b, statistics.median(a_vals / 2), places=12)
        for r in op.itertuples(index=False):
            s = my_side(int(self.tau[r.bar]))
            self.assertEqual(r.side, s)
            self.assertEqual(r.C, float(self.df["close"][r.bar]))
            self.assertAlmostEqual(r.T, r.C + s * r.a * 10.0, places=9)
            self.assertAlmostEqual(r.I, r.C - s * r.b * 10.0, places=9)


# =====================================================================================================================
# 3 real data: run_ledgers vs the own re-derivation
# =====================================================================================================================
@unittest.skipUnless(has_data("NQ_1h"), "NQ_1h data file missing")
class TestRealDataRederivation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = rc.load("NQ_1h")

    def rederive(self, H, bal, ring, every):
        df, tf, tick = self.df, 3_600_000, 0.25
        o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        t = df["time"].to_numpy(np.int64)
        A = my_atr14(h, l, c)
        A_ref = rc.atr(h, l, c, 14)
        ok = np.isfinite(A)
        self.assertTrue(np.array_equal(ok, np.isfinite(A_ref)))
        self.assertLess(float(np.max(np.abs(A[ok] - A_ref[ok]) / A[ok])), 1e-12)
        mk = toy_markers(df, A, every, bal, "NQ", tick)
        p = {"H": H, "mode": "BALANCED" if bal else "FAST", "placebo_perm": "all", "ring": ring}
        res = R.run_ledgers(df, mk, H=H, tf_ms=tf, symbol="NQ", p=p)
        rec, tl = res["records"], res["timeline"]
        Wt = my_wblk_tau(H, tf, 0.68)
        self.assertEqual(res["consts"]["W_blk_tau"], Wt)
        tau = t // tf
        # placebo slots, sides, geometry
        slots = [b for b in range(513, len(df)) if tau[b] % H == 0]
        P = rec[rec.role == "P"].reset_index(drop=True)
        self.assertEqual(list(P.bar), [b for b in slots if A[b] == A[b]])
        mbar = mk.bar.to_numpy()
        ga = (np.abs(mk["T"] - mk["C"]) / mk["A"]).to_numpy()
        gb = (np.abs(mk["C"] - mk["I"]) / mk["A"]).to_numpy()
        for r in P.itertuples(index=False):
            k = int(np.sum(mbar <= r.bar))
            a_, b_, geo = (statistics.median(ga[k - 30:k]), statistics.median(gb[k - 30:k]), 1) if k >= 30 else \
                (2.0, 1.9, 0)
            s = my_side(int(tau[r.bar]))
            self.assertEqual((r.side, int(r.geo)), (s, geo))
            self.assertLess(abs(r.T - (c[r.bar] + s * a_ * A[r.bar])), 1e-9 * abs(r.T))
            self.assertLess(abs(r.I - (c[r.bar] - s * b_ * A[r.bar])), 1e-9 * abs(r.I))
        # mirror
        M, Rr = rec[rec.role == "M"].reset_index(drop=True), rec[rec.role == "R"].reset_index(drop=True)
        self.assertEqual(len(M), len(Rr))
        self.assertTrue(((Rr.side == -M.side) & (Rr["T"] == M["I"]) & (Rr["I"] == M["T"]) & (Rr.C == M.C)).all())
        # O7 outcomes (all roles) and the closed list in open order
        closed = []
        for i, r in enumerate(rec.itertuples(index=False)):
            st, xb, fill, px = my_o7(o, h, l, c, int(r.bar), int(r.side), float(r.T), float(r.I), H, tick)
            self.assertEqual(int(r.status), CODE[st], (r.role, r.bar))
            if st in ("TARGET", "STOP", "TIME"):
                self.assertEqual((int(r.exitBar), float(r.exit)), (xb, px))
                S = abs(r.C - r.I)
                self.assertAlmostEqual(r.netR, (r.side * (px - fill) - r.c) / S, places=12)
                closed.append({"i": i, "role": r.role, "xb": xb, "g": r.side * (px - fill) / S,
                               "blk": int(tau[r.bar] // Wt), "geo": int(r.geo) if r.geo == r.geo else -1})
        closed.sort(key=lambda x: (x["xb"], x["i"]))
        # rings and verdict on sampled bars
        check_bars = sorted(set(np.linspace(0, len(df) - 1, 40).astype(int)) | {x["xb"] for x in closed[::9]})
        n_words = 0
        for b in check_bars:
            me = my_stats(closed, b, ring)
            ref = tl.iloc[b]
            for k_ in ("nM", "nP", "G", "verdict"):
                self.assertEqual(me[k_], ref[k_], (b, k_))
            for k_ in ("dHat", "h", "neffM"):
                if me[k_] != me[k_]:
                    self.assertTrue(ref[k_] != ref[k_], (b, k_))
                else:
                    self.assertLess(abs(me[k_] - ref[k_]) / max(1.0, abs(ref[k_])), 1e-12, (b, k_))
            n_words += me["verdict"] != -1
        return n_words, int(tl.nM.max()), len(M)

    def test_nq1h_fast_h60_ring300(self):
        n_words, nM_max, n_mk = self.rederive(60, False, 300, 97)
        self.assertGreater(n_words, 0)                     # the verdict words are reached and compared
        self.assertTrue(31 <= nM_max <= min(300, n_mk))     # past the 30-marker gate, within the ring

    def test_nq1h_bal_h20_ring40(self):
        n_words, nM_max, n_mk = self.rederive(20, True, 40, 23)
        self.assertEqual(nM_max, 40)                        # ring eviction is exercised (G < 20: no words here)
        self.assertGreater(n_mk, 200)


# =====================================================================================================================
# 4 the fixes of this verification
# =====================================================================================================================
class TestNeffGuard(unittest.TestCase):
    def test_singleton_blocks_knife_edge(self):
        # every marker in its own block: V_M = G/(G-1)·Σ(r - r̄)² exactly, so n_eff = n - 1; at n = 31 float order
        # decides 29.999999999999996 vs 30 (seed 2 gives the former). D18: words are allowed.
        g = np.random.default_rng(2)
        rM, rP = g.normal(0, 1, 31), g.normal(0, 1, 31)
        out = R.verdict_stats(rM, np.arange(31), rP, np.arange(31))
        self.assertLess(out["neffM"], 30.0)
        self.assertAlmostEqual(out["neffM"], 30.0, places=12)
        self.assertNotEqual(out["code"], R.V_NONE)
        out = R.verdict_stats(rM[:30], np.arange(30), rP[:30], np.arange(30))
        self.assertAlmostEqual(out["neffM"], 29.0, places=12)
        self.assertEqual(out["code"], R.V_NONE)

    def test_scan_gate_uses_guard(self):
        res = R.scan_text([(0, "label", "verdict: INCONCLUSIVE")], np.array([30.0 - 4e-15]), np.array([25]))
        self.assertEqual(res["exit"], 0, res)
        res = R.scan_text([(0, "label", "verdict: INCONCLUSIVE")], np.array([29.9]), np.array([25]))
        self.assertEqual(res["exit"], 1, res)


TIP = ("QUALIFIED BUY STATE · not a trade signal · not an edge\n"
       "Tested • no positive net R; below 0 in 22; worse than matched random entries at H = 5, 20, 40, 120 [E17 T6]\n"
       "       • toward the nearer liquidity: −0.086 R [−0.146, −0.029] [E2 C3, provisional]\n"
       "       • 0 of 59 setup variants qualified after costs [E16]\n"
       "Here   11/26 target before stop [26–61%]")


class TestScanGrammar(unittest.TestCase):
    def scan(self, kind, text):
        return R.scan_text([(5, kind, text)])

    def test_allowed_forms(self):
        self.assertEqual(self.scan("tooltip", TIP)["exit"], 0)
        for txt in ("Reach 51% [40-62] · n 80", "range check: 77% [58-89%] inside the 80% band",
                    "Range 80% range 21,180 – 21,620", "80% of closes in 60 bars", "hit 33% [26–41%]"):
            res = self.scan("label", txt)
            self.assertEqual(res["exit"], 0, (txt, res))
            self.assertEqual(res["violations"], {}, txt)

    def test_k4_report_outside_fail_inside(self):
        res = self.scan("label", "K4 64% ±6 (calibrated)")
        self.assertEqual(res["exit"], 0, res)
        self.assertTrue(any("K4" in k and "(report)" in k for k in res["violations"]))
        res = self.scan("tooltip", TIP + "\nReach 64% ±6")
        self.assertEqual(res["exit"], 1, res)
        self.assertIn("K4 'x% ±y' inside a marker tooltip", res["violations"])

    def test_bare_percent_and_provisional(self):
        res = self.scan("label", "DS 74%")
        self.assertIn("'%' outside an R interval", res["violations"])
        res = self.scan("tooltip", TIP.replace("[E2 C3, provisional]", "[E2 C3]"))
        self.assertEqual(res["exit"], 1)
        self.assertIn("E2 C3 sentence lacks 'provisional' ([P-E2] pending)", res["violations"])
        # 'provisional' elsewhere in the tooltip does not cover the E2 C3 bullet
        res = self.scan("tooltip", TIP.replace("[E2 C3, provisional]", "[E2 C3]") + "\nRange (provisional)")
        self.assertIn("E2 C3 sentence lacks 'provisional' ([P-E2] pending)", res["violations"])

    def test_bar_time_labels(self):
        times = [1_700_000_000_000 + 3_600_000 * i for i in range(5)]
        run = {"times": times, "alerts": [], "drawings": {"labels": [
            {"x": times[3], "xloc": "bt", "text": "verdict: BEATS", "tooltip": ""},
            {"x": 2, "xloc": "bi", "text": "verdict: WORSE", "tooltip": ""}]}}
        items = R.text_items_from_run(run)
        self.assertEqual(sorted(b for b, _, _ in items), [2, 3])
        res = R.scan_text(items, np.array([40.0, 40.0, 40.0, 10.0, 40.0]), np.array([25] * 5))
        self.assertEqual(res["violations"]["verdict words while n_eff < 30 or G < 20"]["first"], ["bar 3 label"])


@unittest.skipUnless(has_data("NQ_1h"), "NQ_1h data file missing")
class TestCheckTolerances(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = rc.load("NQ_1h", bars=3000)
        A = rc.atr(cls.df.high.to_numpy(), cls.df.low.to_numpy(), cls.df.close.to_numpy(), 14)
        mk = toy_markers(cls.df, A, 61, False, "NQ", 0.25)
        cls.res = R.run_ledgers(cls.df, mk, H=60, tf_ms=3_600_000, symbol="NQ",
                                p={"mode": "FAST", "placebo_perm": "all"})

    def run_for(self, recs, tl=None):
        tl = self.res["timeline"] if tl is None else tl
        run = {"times": self.df.time.astype(int).tolist(), "plots": {},
               "alerts": R.format_alert_stream(recs, self.res["slots"])}
        for col, titles, _ in R.PLOT_MAP:
            run["plots"][titles[0]] = [None if v != v else float(v) for v in tl[col]]
        return run

    def check(self, run, **kw):
        return R.check(run, self.df, H=60, tf_ms=3_600_000, symbol="NQ", p={"placebo_perm": "all"}, **kw)

    def test_baseline_pass(self):
        self.assertEqual(self.check(self.run_for(self.res["records"]))["exit"], 0)

    def test_exit_price_within_tol_passes_fill_does_not(self):
        rec = self.res["records"].copy()
        i = rec.index[(rec.role == "P") & rec.status.isin([R.TARGET, R.STOP]) & (rec.gap == 0)][0]
        rec.loc[i, "exit"] = rec.loc[i, "exit"] + 4e-11              # PineTS `:=` rounding to 10 decimals
        rep = self.check(self.run_for(rec))
        self.assertEqual(rep["exit"], 0, rep.get("mismatches"))
        self.assertEqual(rep["sections"]["o7"]["P"]["exit_within_tol_not_equal"], 1)
        self.assertGreater(rep["sections"]["o7"]["max_abs_exit_diff"], 0)
        rec = self.res["records"].copy()
        rec.loc[i, "fill"] = rec.loc[i, "fill"] + 4e-11
        self.assertEqual(self.check(self.run_for(rec))["exit"], 1)
        rec = self.res["records"].copy()
        rec.loc[i, "exit"] = rec.loc[i, "exit"] + 0.25                 # a real price error still fails
        self.assertEqual(self.check(self.run_for(rec))["exit"], 1)

    def test_stats_tolerance(self):
        tl = self.res["timeline"].copy()
        j = int(np.flatnonzero(np.isfinite(tl.h.to_numpy()))[-1])
        tl.loc[j, "h"] = tl.loc[j, "h"] * (1 + 5e-8)
        rep = self.check(self.run_for(self.res["records"], tl))
        self.assertEqual(rep["exit"], 0)
        self.assertGreater(rep["sections"]["plots"]["PARITY S15 h"]["max_rel_diff"], 1e-8)
        self.assertEqual(self.check(self.run_for(self.res["records"], tl), tol_stats=1e-9)["exit"], 1)
        tl.loc[j, "h"] = tl.loc[j, "h"] * 1.001
        self.assertEqual(self.check(self.run_for(self.res["records"], tl))["exit"], 1)


# =====================================================================================================================
# 5 PineTS twin
# =====================================================================================================================
def run_twin(tmp, data_id, tf, symbol, inputs=None, script=TWIN, tag=""):
    js = os.path.join(tmp, f"{data_id}{tag}.json")
    cmd = [NODE, rc.RUN_PINETS, "--script", script, "--data", rc.data_path(data_id), "--tf", tf, "--symbol", symbol,
           "--out", js, "--quiet"]
    if inputs:
        cmd += ["--inputs", json.dumps(inputs)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if res.returncode != 0:
        raise RuntimeError(f"run_pinets.mjs failed: {res.stderr}")
    with open(js, encoding="utf-8") as fh:
        return json.load(fh)


def check_run(run, data_id, H, tf_ms, symbol, extra=None):
    df = rc.load(data_id)
    q = {"H": H}
    q.update(extra or {})
    return R.check(run, df, H=H, tf_ms=tf_ms, symbol=symbol, p=q)


@unittest.skipUnless(HARNESS_OK and has_data("NQ_1h", "ES_5m"), "node, the harness or data not available")
class TestPineTSTwin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s15_verify_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_fixture_target_rule(self):
        with open(TWIN, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("high >= tr.T + tick : low <= tr.T - tick", src)

    def test_nq1h_fast_exit_by_assign(self):
        run = run_twin(self.tmp, "NQ_1h", "60", "NQ")
        rep = check_run(run, "NQ_1h", 60, 3_600_000, "NQ")
        self.assertEqual(rep["exit"], 0, rep.get("mismatches"))
        o7 = rep["sections"]["o7"]
        self.assertGreater(o7["P"]["exit_within_tol_not_equal"], 0)      # PineTS rounded `px := tr.T` etc.
        self.assertLess(o7["max_abs_exit_diff"], 1e-10)
        self.assertGreater(o7["P"]["records"], 50)
        self.assertNotEqual(rep["timeline_final"]["verdict"], R.V_NONE)

    def test_nq1h_bal_h20_knife_edge(self):
        run = run_twin(self.tmp, "NQ_1h", "60", "NQ", {"bal": True, "H": 20, "exitByAssign": False}, tag="_b20")
        rep = check_run(run, "NQ_1h", 20, 3_600_000, "NQ")
        self.assertEqual(rep["exit"], 0, rep.get("mismatches"))
        tl = rep["timeline"]
        edge = tl[(tl.neffM < 30) & (tl.verdict != R.V_NONE)]
        self.assertGreater(len(edge), 0)                              # D18 is exercised by this run

    def test_touch_only_target_fails(self):
        with open(TWIN, encoding="utf-8") as fh:
            src = fh.read()
        bad = src.replace("high >= tr.T + tick : low <= tr.T - tick", "high >= tr.T : low <= tr.T")
        self.assertNotEqual(bad, src)
        path = os.path.join(self.tmp, "twin_touch.pine")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(bad)
        run = run_twin(self.tmp, "ES_5m", "5", "ES", script=path, tag="_touch")
        rep = check_run(run, "ES_5m", 60, 300_000, "ES")
        self.assertEqual(rep["exit"], 1)
        self.assertTrue(any(k.endswith("status") or k.endswith("exit bar") for k in rep["mismatches"]))


if __name__ == "__main__":
    unittest.main()
