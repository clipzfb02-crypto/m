"""explain_c4c5.py: the two causes of DEV-102 d are found, and nothing else passes as one of them (planted controls)."""
import copy
import json
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import explain_c4c5 as X  # noqa: E402

C, TICK = X.C, 0.25


def flat():
    """100 bars with a range of 10, then 60 dead ones; a target 20 points away; the script's ATR decays as Wilder's does."""
    c, atr, a = [], [], 10.0
    for i in range(160):
        r = 5.0 if i < 100 else 0.0
        c.append({"open": 1000.0, "high": 1000.0 + r, "low": 1000.0 - r, "close": 1000.0})
        a = (a * 13 + 2 * r) / 14
        atr.append(max(a, TICK))
    t = [1020.0 if 20 <= 6.6 * x else None for x in atr]
    return c, {"t5 atr14": atr, "t5 T price": t}


def hazen(q, p):
    k = p * len(q) - 0.5
    i = max(0, min(len(q) - 1, int(k)))
    return q[0] if k <= 0 else q[-1] if k >= len(q) - 1 else q[i] * (1 - (k - i)) + q[i + 1] * (k - i)


def legs(n=5000, seed=5, h=60):
    """Strong legs of 3-12 bars, as in S46, calm or wild for 400 bars at a time, with the honest 80% range by volatility third."""
    g, c, p, left, s = random.Random(seed), [], 20000.0, 0, 1
    for i in range(n):
        if not left:
            left, s = g.randint(3, 12), -s if g.random() < 0.5 else s
        size = 24 if i // 400 % 2 else 8
        q = p + s * size + g.gauss(0, size)
        c.append({"open": p, "high": max(p, q) + 3, "low": min(p, q) - 3, "close": q})
        p, left = q, left - 1
    a, rings, third, lo, hi = C.atr14_series(c, TICK), {0: [], 1: [], 2: []}, [], [], []
    psi = [x / r["close"] for x, r in zip(a, c)]
    for i in range(n):
        rank = 100 * sum(y <= psi[i] for y in psi[i - 500: i]) / 500 if i >= 500 else None
        third.append(None if rank is None else 0 if rank < 33.33 else 1 if rank < 66.67 else 2)
        if i >= h and third[i - h] is not None:
            rings[third[i - h]] = (rings[third[i - h]] + [(c[i]["close"] - c[i - h]["close"]) / a[i - h]])[-33 * h:]
        q = rings[third[i]] if third[i] is not None else []
        q = sorted(q if len(q) >= 10 * h else sum(rings.values(), []))
        ok = third[i] is not None and len(q) >= 10 * h
        lo.append(c[i]["close"] + a[i] * hazen(q, 0.1) if ok else None)
        hi.append(c[i]["close"] + a[i] * hazen(q, 0.9) if ok else None)
    return c, {"t5 atr14": a, X.LO: lo, X.HI: hi}


def flags(c, P):
    """The number of range ends that the check calls out of bounds, by its own rule."""
    a, n = C.atr14_series(c, TICK), 0
    for i in range(len(c)):
        w = c[max(0, i - 499): i + 1]
        for k in (X.LO, X.HI):
            v = P[k][i]
            n += v is not None and not min(r["low"] for r in w) - 10 * a[i] <= v <= max(r["high"] for r in w) + 10 * a[i]
    return n


class T(unittest.TestCase):
    def run_one(self, check, c, P, v, D=None):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "r", "t"))
            for name, o in (("c.json", c), ("m.json", {"scenarios": [{"id": "Z", "files": {"json": "c.json"}, "tick": TICK}]}),
                            ("r/t/Z.json", {"full": {"plots": P, "drawings": D or {}}}), ("r/t/summary.json", {"results": {"Z": {check: dict(v, status="FAIL")}}})):
                with open(os.path.join(d, name), "w") as f:
                    json.dump(o, f)
            return X.main(["--results", os.path.join(d, "r"), "--tag", "t", "--manifest", os.path.join(d, "m.json")])

    def test_c4(self):
        c, P = flat()
        a = C.atr14_series(c, TICK)
        n = sum(1 for i, t in enumerate(P["t5 T price"]) if t is not None and abs(t - 1000) > 50 * a[i])
        self.assertGreater(n, 0)
        self.assertEqual(self.run_one("C4_target_side", c, P, {"d_beyond_50atr": n}), 0)
        self.assertEqual(self.run_one("C4_target_side", c, P, {"d_beyond_50atr": n + 1}), 1)                      # another count
        self.assertEqual(self.run_one("C4_target_side", c, P, {"d_beyond_50atr": n, "b_wrong_side": 1}), 1)       # another clause
        far = copy.deepcopy(P)
        far["t5 T price"][50] = 1000.0 + 501 * a[50]                                                              # a target that is really far
        self.assertEqual(self.run_one("C4_target_side", c, far, {"d_beyond_50atr": n + 1}), 1)
        late = copy.deepcopy(P)
        late["t5 T price"][-1] = 1020.0                                                                           # kept after the band
        self.assertGreater(20, 6.6 * P["t5 atr14"][-1])
        self.assertEqual(self.run_one("C4_target_side", c, late, {"d_beyond_50atr": n + 1}), 1)

    def test_c5(self):
        c, P = legs()
        a, n = P["t5 atr14"], flags(c, P)
        self.assertGreater(n, 50)
        v = {"projection_out_of_bounds": n}
        self.assertEqual(self.run_one("C5_bounds", c, P, v), 0)
        self.assertEqual(self.run_one("C5_bounds", c, P, dict(v, out_of_bounds=1)), 1)                            # a drawing is out too
        self.assertEqual(self.run_one("C5_bounds", c, P, {"projection_out_of_bounds": n + 1}), 1)                 # another count
        wide = dict(P, **{k: [None if x is None else r["close"] + 1.1 * (x - r["close"]) for x, r in zip(P[k], c)] for k in (X.LO, X.HI)})
        self.assertEqual(self.run_one("C5_bounds", c, wide, {"projection_out_of_bounds": flags(c, wide)}), 1)     # 1.1 times too wide
        moved = dict(P, **{k: [None if x is None else x + 2 * q for x, q in zip(P[k], a)] for k in (X.LO, X.HI)})
        self.assertEqual(self.run_one("C5_bounds", c, moved, {"projection_out_of_bounds": flags(c, moved)}), 1)   # 2 ATR too high
        one = copy.deepcopy(P)
        one[X.HI][3000] = c[3000]["close"] + 200 * a[3000]                                                        # one runaway value
        self.assertEqual(self.run_one("C5_bounds", c, one, {"projection_out_of_bounds": flags(c, one)}), 1)
        calm = [dict(r, open=20000.0, high=20005.0, low=19995.0, close=20000.0 + (i % 3)) for i, r in enumerate(c)]
        Q = {k: [None if x is None else calm[i]["close"] + (x - c[i]["close"]) for i, x in enumerate(P[k])] for k in (X.LO, X.HI)}
        Q["t5 atr14"] = a
        self.assertEqual(self.run_one("C5_bounds", calm, Q, {"projection_out_of_bounds": flags(calm, Q)}), 1)     # no such move ever happened

    def test_c5_drawings(self):
        """DEV-103: the drawn range and old printed levels, and what must not pass as one of them."""
        h = 60
        c, P = legs(3000)
        c[100] = dict(c[100], high=max(r["high"] for r in c) + 5000.25)                                           # an old high, far away
        P = {"t5 atr14": P["t5 atr14"], X.LO: [None] * 3000, X.HI: [None] * 3000}
        level = lambda y: {"lines": [{"x1": 1, "y1": y, "x2": 9, "y2": y}], "labels": [{"x": 9, "y": y, "yloc": "pr"}]}          # noqa: E731
        old = c[100]["high"]
        self.assertEqual(self.run_one("C5_bounds", c, P, {"out_of_bounds": 3}, level(old)), 0)
        self.assertEqual(self.run_one("C5_bounds", c, P, {"out_of_bounds": 2}, level(old)), 1)                    # another count
        self.assertEqual(self.run_one("C5_bounds", c, P, {"out_of_bounds": 3}, level(old - 0.25)), 1)             # one tick beside it
        self.assertEqual(self.run_one("C5_bounds", c, P, {"out_of_bounds": 3, "over_cap": {"lines": [9, 1]}}, level(old)), 1)

        def cone(lo, hi, over=0.0, shift=0.0):
            C0, up, dn = c[-1]["close"], [], []
            for k in range(h + 1):
                up.append({"index": 2999 + k, "price": C0 + (hi - C0) * k / h + shift + (over if k == h // 2 else 0.0)})
                dn.append({"index": 2999 + k, "price": C0 + (lo - C0) * k / h + shift})
            return {"polylines": [{"points": up + dn[::-1]}]}

        def out(D):
            a, w = C.atr14_series(c, TICK)[-1], c[-500:]
            b0, b1 = min(r["low"] for r in w) - 10 * a, max(r["high"] for r in w) + 10 * a
            return sum(not b0 <= q["price"] <= b1 for q in D["polylines"][0]["points"])
        c, P = legs()                                                                                             # a last bar whose honest range is out
        i = next(i for i in range(len(c) - 1, 0, -1) if P[X.HI][i] is not None and flags(c[:i + 1], {k: [None] * i + [P[k][i]] for k in (X.LO, X.HI)}) > 0)
        c, P = c[: i + 1], {k: x[: i + 1] for k, x in P.items()}
        m = i - 2999
        base = lambda **k: {"polylines": [{"points": [dict(q, index=q["index"] + m) for q in cone(P[X.LO][-1], P[X.HI][-1], **k)["polylines"][0]["points"]]}]}   # noqa: E731
        n, D = flags(c, P), base()
        self.assertGreater(out(D), 0)
        self.assertEqual(self.run_one("C5_bounds", c, P, {"projection_out_of_bounds": n, "out_of_bounds": out(D)}, D), 0)
        far = base(over=1e6)                                                                                      # one point beyond the range's end
        self.assertEqual(self.run_one("C5_bounds", c, P, {"projection_out_of_bounds": n, "out_of_bounds": out(far)}, far), 1)
        off = base(shift=1.0)                                                                                     # a polyline that is not the range
        self.assertEqual(self.run_one("C5_bounds", c, P, {"projection_out_of_bounds": n, "out_of_bounds": out(off)}, off), 1)
        wide = dict(P, **{k: P[k][:-1] + [P[k][-1] + 0.2 * (P[k][-1] - c[-1]["close"])] for k in (X.LO, X.HI)})   # drawn as exported, but too wide
        W = cone(wide[X.LO][-1], wide[X.HI][-1])
        W = {"polylines": [{"points": [dict(q, index=q["index"] + m) for q in W["polylines"][0]["points"]]}]}
        self.assertEqual(self.run_one("C5_bounds", c, wide, {"projection_out_of_bounds": flags(c, wide), "out_of_bounds": out(W)}, W), 1)


if __name__ == "__main__":
    unittest.main()
