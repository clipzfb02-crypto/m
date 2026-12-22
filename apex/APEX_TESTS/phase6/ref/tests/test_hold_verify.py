"""Independent verification of SUT-R's shown-target hold (ARCH §20.2 R-142, R-144, R-146, R-148, R-150).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_hold_verify.py -v

hold_proof.py's replay (i) reads what SUT-R exports (liveness, dolP1, T, c_sigma, the eligible slots), so a wrong export
that agrees with a wrong decision would pass it. This file recomputes the hold from the POOL instead: a wrapper around
sutr_ranking.step_m17 copies every lqPool object as it leaves E10, and `oracle` (written from the ARCH text; it calls no
sutr_ranking function) decides each engine bar from those copies, the candles, H, the cell and lvr. The walks are
generated: a plain one, one with skipped (na) bars and a time hole, and one on a 0.1 tick whose prices carry float dust.
No market data is read.
"""
import copy
import math
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
for _p in (HERE, REF):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hold_proof as HP  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_hold as HX  # noqa: E402
import sutr_ranking as R  # noqa: E402

NAN = float("nan")
LIVE = (4, 5, 6, 11)                                          # R-142 step 2
B0, B1, B2, BL = 1.548, -1.053, -0.174, -0.573                # MATH F-29, the RESEARCH cell


RAW = [False]                                                 # True: plain float operators (RAW_COMPARE runs)


def r9(x):
    return round(x * 1e9) / 1e9 if abs(x) < 2 ** 53 / 1e9 and not RAW[0] else x


def ge(a, b):
    return a == a and b == b and r9(a) >= r9(b)


def gt(a, b):
    return a == a and b == b and r9(a) > r9(b)


def prior(d, cell, lvr, H):
    if d != d:
        return NAN
    x = min(max(d, 0.25), 6.0)
    if cell == 1:
        q = math.log(x)
        return 1.0 / (1.0 + math.exp(-(B0 + B1 * q + B2 * q * q + BL * lvr)))
    z = x / (0.625 * math.sqrt(H)) / math.sqrt(2.0)                      # p0 = 2 Phi(-d / (sigma1 sqrt H)) = erfc(z), by
    t = 1.0 / (1.0 + 0.5 * z)                                            # MATH F-28's erfc fit (error below 1.2e-7)
    c = (-1.26551223, 1.00002368, 0.37409196, 0.09678418, -0.18628806, 0.27886807, -1.13520398, 1.48851587,
         -0.82215223, 0.17087277)
    return t * math.exp(-z * z + sum(a * t ** k for k, a in enumerate(c)))


def capture(src=R):
    """(provider module, list): sutr_ranking with step_m17 wrapped to copy the pool and the bar's scalars."""
    log = []
    mod = types.ModuleType("sutr_ranking_captured")
    mod.__dict__.update({k: v for k, v in src.__dict__.items() if not k.startswith("__")})
    mod.__file__ = src.__file__

    def step_m17(ctx, es, bar, bo):
        out = src.step_m17(ctx, es, bar, bo)
        pool = [dict(key=x.key(), side=int(x.side), st=int(x.st), P=float(x.price), d=float(x.dAtr))
                for x in es.m04.lqPool]
        log.append(dict(i=int(bar.i), C=float(bar.close), A=float(bo.m02.atr14), lvr=float(bo.m02.lvr),
                        cell=int(out.cell), H=int(ctx.H), pool=pool, up=None if out.bestUp is None else out.bestUp.key(),
                        dn=None if out.bestDn is None else out.bestDn.key(), ring=list(es.m17.dsSorted),
                        warm=bool(bo.m01.warm), ds=out.dsShown))
        return out
    mod.step_m17 = step_m17
    return mod, log


def oracle(log, high, low, tick, n_hold, delta=0.20):
    """R-142's steps per engine bar, from the pool copies. Yields (i, dict) with the fields to compare."""
    cur = side = p1 = last = start = None
    hch = why = 0
    flagged = set()
    for g in log:
        i, pool = g["i"], {}
        for x in g["pool"]:
            d = x["side"] * (x["P"] - g["C"]) / g["A"]                    # MATH F-04, recomputed
            pool[x["key"]] = dict(x, d=d, p=prior(d, g["cell"], g["lvr"], g["H"]))
        live = {k: x for k, x in pool.items() if x["st"] in LIVE}
        ended, hit = 0, None
        if cur is not None:
            lo = i if last is None else max(last + 1, i - 500)            # every bar since the last engine bar
            hs = [h for h in high[lo:i + 1] if h == h]
            ls = [v for v in low[lo:i + 1] if v == v]
            k1 = round(p1 / tick)                                         # whole ticks: one tick beyond, not equality
            if (max(hs) / tick > k1 + 0.5) if side > 0 else (min(ls) / tick < k1 - 0.5):
                ended, hit = 2, cur
                flagged.add(cur)
            elif cur not in live:
                ended = 3
            elif not (ge(live[cur]["d"], 0.0) and ge(6.6, live[cur]["d"])):
                ended = 4
        cand, first, nel = {}, {}, {}
        for s, t in ((1, g["up"]), (-1, g["dn"])):
            el = sorted((x for x in live.values() if x["side"] == s and ge(x["d"], 0.25) and ge(6.0, x["d"])),
                        key=lambda x: (-x["p"], x["d"], x["key"]))
            first[s] = el[0]["key"] if el else None
            nel[s] = len(el)
            if t is None or t not in flagged:
                cand[s] = None if t is None else pool[t]
            else:
                cand[s] = next((x for x in el if x["key"] not in flagged), None)
        new, riv = None, None
        if cur is not None and not ended:
            new = cur
            opts = [x for x in (cand[1], cand[-1]) if x is not None and x["key"] != cur]
            if len(opts) == 2:
                a, b = opts
                riv = a if gt(a["p"], b["p"]) else b if gt(b["p"], a["p"]) else b if gt(a["d"], b["d"]) else a
            elif opts:
                riv = opts[0]
            hch = hch + 1 if riv is not None and ge(riv["p"], live[cur]["p"] + delta) else 0
            if hch >= n_hold:
                new, ended = riv["key"], 5
        else:
            a, b = cand[1], cand[-1]
            if a is None or b is None:
                x = a or b
            else:
                x = a if gt(a["p"], b["p"] + 1e-6) else b if gt(b["p"], a["p"] + 1e-6) else b if gt(a["d"], b["d"]) else a
            new = None if x is None else x["key"]
            if cur is None and new is not None:
                ended = 1
        prev = cur
        if new != cur:
            why, hch, start = ended, 0, None if new is None else i
        elif cur is None:
            hch = 0
        cur = new
        side = 0 if cur is None else pool[cur]["side"]
        p1 = NAN if cur is None else pool[cur]["P"]
        last = i
        ds = None
        if cur is not None and g["warm"] and len(g["ring"]) >= 100:       # R-146, on the ring as it left E10
            p = min(max(pool[cur]["p"], 1e-6), 1 - 1e-6)
            eta = math.log(p / (1 - p))
            ds = math.floor(100.0 * sum(1 for v in g["ring"] if r9(v) <= r9(eta)) / len(g["ring"]) + 0.5)
        yield i, dict(key=cur, side=side, hCh=hch, why=why, p1=p1, start=start, prev=prev, hit=hit,
                      riv=None if riv is None else riv["key"], rivP=NAN if riv is None else riv["p"],
                      cP=cand[1] and cand[1]["key"], cM=cand[-1] and cand[-1]["key"], first=(first[1], first[-1]),
                      nel=tuple(nel[s] if t in flagged else None for s, t in ((1, g["up"]), (-1, g["dn"]))),
                      d=NAN if cur is None else pool[cur]["d"], ds=ds)


def same(a, b):
    if isinstance(a, float) or isinstance(b, float):
        if a is None or b is None:
            return False
        return (a != a and b != b) or abs(a - b) <= 1e-9 * max(1.0, abs(a))
    return a == b


def compare(out, log, rows, tick, n_hold, delta=0.20):
    """Every (bar, field, oracle, record) that differs, and the counts that show the walk exercised the rule."""
    r = out["records"]
    ix = {f: k for k, f in enumerate(HX.SNAP_FIELDS)}
    bad, n = [], dict(bars=0, why={}, flagged=0, skipped=0, not_t=0)
    last = shown = None
    for i, w in oracle(log, [x["high"] for x in rows], [x["low"] for x in rows], tick, n_hold, delta):
        s = r["hold"][i]

        def key(p):
            k = (r[p + "Kind"][i], r[p + "KeyTk"][i], r[p + "FormT"][i])
            return None if k[0] != k[0] else tuple(int(v) for v in k)
        got = dict(key=key("dolT"), side=r["czSide"][i], hCh=r["hCh"][i], why=r["dolWhy"][i], p1=r["dolP1"][i],
                   start=None if r["hStartB"][i] != r["hStartB"][i] else int(r["hStartB"][i]), prev=s[ix["pvKey"]],
                   hit=s[ix["hitKey"]], riv=key("riv"), rivP=r["rivP"][i],
                   cP=s[ix["cP"]] and s[ix["cP"]][0], cM=s[ix["cM"]] and s[ix["cM"]][0],
                   first=(s[ix["cU"]] and s[ix["cU"]][0], s[ix["cD"]] and s[ix["cD"]][0]),
                   nel=(s[ix["nU"]], s[ix["nD"]]), d=r["dolTDAtr"][i])
        bad += [(i, k, w[k], got[k]) for k in got if not same(w[k], got[k])]
        ds = r["dsShown"][i]
        ds = None if ds is None or ds != ds else int(ds)
        if ds != w["ds"] and not RAW[0]:                          # raw floats: the ring holds eta by another formula, ulps apart
            bad.append((i, "ds", w["ds"], ds))
        n["bars"] += 1
        n["flagged"] += sum(v is not None for v in w["nel"])
        n["skipped"] += last is not None and i - last > 1
        n["not_t"] += w["key"] is not None and w["key"] not in (w["cP"], w["cM"])
        if w["key"] != shown:
            n["why"][w["why"]] = n["why"].get(w["why"], 0) + 1
        shown, last = w["key"], i
    return bad, n


def holes(rows):
    """Every 7th bar loses its open and one stretch of 5 in 300 too (dataOK false; high and low stay, so price can trade a
    target on a bar that is no engine bar); a 3-day time hole at bar 911 (an engine bar)."""
    rows = copy.deepcopy(rows)
    for i, x in enumerate(rows):
        if i > 60:
            if i % 7 == 0 or i % 300 < 5:
                x["open"] = NAN
        if i >= 911:
            for k in ("openTime", "closeTime"):
                x[k] += 3 * 86_400_000
    return rows


def dusty(rows):
    """The same walk on a 0.1 tick, every price with a few ulps of float dust."""
    rows = copy.deepcopy(rows)
    for i, x in enumerate(rows):
        for j, k in enumerate(("open", "high", "low", "close")):
            x[k] = round(x[k] / 2.5) * 0.1 + ((i + j) % 3 - 1) * 2e-12
        x["high"], x["low"] = max(x[k] for k in ("open", "high", "low", "close")), \
            min(x[k] for k in ("open", "high", "low", "close"))
    return rows


BARS = 1500


class TestOracle(unittest.TestCase):
    def go(self, rows, mode, src=R, symbol="NQ", raw=False):
        mod, log = capture(src)
        out = E.run(rows, dict({"symbol": symbol, "tf": "5"}, **(E.RAW_COMPARE if raw else {})), inputs={"mode": mode},
                    providers={"sutr_ranking": mod})
        tick = float(next(v for v in out["records"]["mintick"] if v))
        RAW[0] = raw
        try:
            return out, compare(out, log, rows, tick, {"BALANCED": 2, "FAST": 1}[mode])
        finally:
            RAW[0] = False

    def test_pool_oracle_plain_walk(self):
        for mode in ("BALANCED", "FAST"):
            for seed in (11, 12):
                _, (bad, n) = self.go(HP.nq_walk(BARS, seed), mode)
                self.assertEqual(bad[:5], [], (mode, seed, len(bad)))
                self.assertGreater(n["bars"], BARS - 20)
                self.assertTrue({1, 2, 5} <= set(n["why"]), n)
                self.assertGreater(n["flagged"], 0)

    def test_pool_oracle_skipped_bars_and_hole(self):
        rows = holes(HP.nq_walk(BARS, 13))
        for mode in ("BALANCED", "FAST"):
            out, (bad, n) = self.go(rows, mode)
            self.assertEqual(bad[:5], [], (mode, len(bad)))
            self.assertGreater(n["skipped"], 50, n)
            self.assertIn(3, n["why"], n)                             # the time hole removes the shown target
            rep, cz, _ = HP.evaluate(out, rows, mode, os.path.join(self.tmp(), "r.json"))
            self.assertEqual((rep["verdict"], cz["verdict"]), ("PASS", "PASS"), rep["rows"][:3])

    def test_float_dust_is_no_hit(self):
        """R-144 compares on the tick grid: prices a few ulps off a 0.1 grid (GC) never make an equal price a hit."""
        rows = dusty(HP.nq_walk(BARS, 15))
        for raw in (False, True):
            out, (bad, n) = self.go(rows, "FAST", symbol="GC", raw=raw)
            self.assertEqual(bad[:5], [], (raw, len(bad)))
            r, eq = out["records"], 0
            self.assertEqual(r["mintick"][-1], 0.1)
            for i in range(1, BARS):
                if r["czSide"][i - 1]:
                    x = rows[i]["high" if r["czSide"][i - 1] > 0 else "low"]
                    eq += round(x / 0.1) == round(r["dolP1"][i - 1] / 0.1)
            self.assertGreater(eq, 0, "no bar touches the shown price exactly: the case is not tested")

    def test_raw_compare_replays(self):
        """The PineTS comparison mode (RAW_COMPARE) follows the same rule; hold_proof.py runs it only under --compare raw."""
        rows = HP.nq_walk(BARS, 2)
        for mode in ("BALANCED", "FAST"):
            out, (bad, _) = self.go(rows, mode, raw=True)
            self.assertEqual(bad[:5], [], (mode, len(bad)))
            rep, cz, _ = HP.evaluate(out, rows, mode, os.path.join(self.tmp(), "r.json"))
            self.assertEqual((rep["verdict"], cz["verdict"]), ("PASS", "PASS"), rep["rows"][:3])

    def test_planted_defects_fail_the_oracle(self):
        """The oracle is not vacuous: it fails on wrong constants, a wrong prior and a wrong stored price."""
        rows = HP.nq_walk(BARS, 11)
        for name in ("nhold+1", "delta0.15", "prior-of-T", "no-flag", "last-unflagged"):
            _, (bad, _) = self.go(rows, "BALANCED", src=HP.planted(name))
            self.assertTrue(bad, name)

    def test_wrong_stored_price_passes_replay_but_not_the_oracle(self):
        """dolP1 one tick too near: replay (i) takes the exported dolP1 as its input, so only the pool shows it."""
        HP.CONTROLS["_p1"] = ("dolP1 one tick off", [
            ("out.dolP1 = NaN if new is None else float(new.price)",
             "out.dolP1 = NaN if new is None else float(new.price) - 0.25 * new.side")])
        try:
            mod = HP.planted("_p1")
        finally:
            del HP.CONTROLS["_p1"]
        rows = HP.nq_walk(BARS, 11)
        out, (bad, _) = self.go(rows, "BALANCED", src=mod)
        self.assertIn("p1", {b[1] for b in bad})
        rep, _, _ = HP.evaluate(out, rows, "BALANCED", os.path.join(self.tmp(), "r.json"))
        self.assertEqual(rep["verdict"], "PASS")

    def tmp(self):
        import tempfile
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        return d.name


class TestProtection(unittest.TestCase):
    def test_trim_keeps_the_shown_target_that_is_not_t(self):
        """R-142 "Protection" at M04's trim itself: 41 candidates, the shown target the farthest and T of no side. No
        generated walk trims a shown target (dolWhy 3 is 0 there), so only this case and `_incumbents` show the rule."""
        import test_liquidity as TL
        T = TL.T
        for hold, kept in ((True, 182.0), (False, 180.0)):
            r = TL.Rig(n=50)
            pivs = [TL.pv(1, 102.0 + 2 * k, k, 45) for k in range(41)]
            far = T.new_liq(9, T.KD_BSL, T.SRC_SWING, 1, 3600, 182.0, 184.0, 182.0, TL.tm(40), 0, 40, 45, 0.25)
            r.es.m17 = R.M17StateX()
            if hold:
                r.es.m17.hold = R.HoldOut(target=far, side=1)
            r.step(45, pivots=pivs)
            prices = [x.price for x in r.pool]
            self.assertEqual(len(prices), 40)
            self.assertEqual({180.0, 182.0} & set(prices), {kept})


class TestFieldContract(unittest.TestCase):
    def test_no_look_ahead(self):
        """The hold of bar t is the same when the run ends at t + k, for every t (prefix run)."""
        rows = HP.nq_walk(900, 14)
        a = HP.run(rows, "BALANCED")["records"]
        b = HP.run(rows[:640], "BALANCED")["records"]
        for f in [x[0] for x in HX.FIELDS] + ["hold", "dsShown", "class9", "class8", "dolSide"]:
            for i in range(640):
                self.assertTrue(same(a[f][i], b[f][i]) or repr(a[f][i]) == repr(b[f][i]), (f, i))

    def test_every_title_is_literally_in_the_probe(self):
        with open(os.path.join(REF, "..", "..", "phase5", "probes", "S20_t5_probe.pine"), encoding="utf-8") as f:
            probe = f.read()
        for name, title, _, _ in HX.FIELDS:
            self.assertIn(f'"{title}"', probe, name)
        for t in ("t5 Tu hid", "t5 Td hid", "t5 Cu hid", "t5 Cd hid", "t5 nsUp", "t5 nsDn", "t5 nqU0", "t5 nkD31",
                  "t5 mintick"):
            self.assertIn(f'"{t}"', probe)

    def test_class9_once_per_object_and_only_on_its_reach(self):
        rows = HP.nq_walk(BARS, 12)
        for mode in ("BALANCED", "FAST"):
            r = HP.run(rows, mode)["records"]
            ix = {f: k for k, f in enumerate(HX.SNAP_FIELDS)}
            hits = [s[ix["hitKey"]] for s in r["hold"] if s is not None and s[ix["hitKey"]] is not None]
            self.assertGreater(len(hits), 20)
            self.assertEqual(len(hits), len(set(hits)), mode)          # R-144: once per object
            for i, f in enumerate(r["class9"]):
                if f:
                    self.assertEqual(r["hold"][i][ix["c9raw"]], 1, i)


if __name__ == "__main__":
    unittest.main()
