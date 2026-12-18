"""Unit tests of the SUT-R vpd exports (ref/sutr_vpdx.py; run_plain.py --vpdx; TASK SUTR-X).

The exports are ADDITIVE: they live under out["vpdx"] (dump key "vpdx", stream files vpdx.json + vpdx_*.pkl) and are
read from each engine bar's outputs after the engine step, so the records, plots, alerts and drawings, and their
digests, are the plain run's. Cases, all on the SYNTHETIC random walk of test_r67_export (no real data, no
pre-registered statistic):
  * digest invariance: sutr_engine.run vs run_with_export (whole digest and every record field), and the streamed
    run with and without the export (digest_stream);
  * probe bookkeeping: rows + pending at the end = issued; every row's bar0 < its resolve bar; statuses 0/1/2;
  * lifecycle rows equal the engine's own M06 event log (scenario m06_event_log) one for one;
  * bar fields have one value per bar, None off engine bars; the first-touch triple sums to 1 and P_up is
    up / (up + dn);
  * the dump adds meta.m17_prior_cell and the vpdx key and keeps the checker's keys;
  * the stream directory (run_once(..., stream_dir, vpdx=True) + write_stream_extras) reads back equal to the
    in-memory export, and vpd.load_run reads it with its OHLC and meta.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_vpdx_export.py -v
"""
import gzip
import json
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
VPD = os.path.normpath(os.path.join(REF, "..", "vpd"))
for _p in (P5, REF, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import sutr_engine as E  # noqa: E402
import sutr_vpdx as VX  # noqa: E402
import run_plain as RP  # noqa: E402
from test_r67_export import walk  # noqa: E402

N = 1200
SC = {"symbol": "BTC", "tf": "60"}


def _df(c):
    import pandas as pd
    return pd.DataFrame({"time": [r["openTime"] for r in c], "open": [r["open"] for r in c],
                         "high": [r["high"] for r in c], "low": [r["low"] for r in c],
                         "close": [r["close"] for r in c], "volume": [r["volume"] for r in c]})


class TestVpdxExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = walk(N, seed=7)
        cls.plain = E.run(cls.c, SC, True)
        ctx = E.build_context(cls.c, dict(SC, m06_event_log=True), True, None, E.Registry(None, None))
        cls.eng = VX.VpdxEngine(ctx)
        cls.out = cls.eng.run()
        cls.vx = cls.out["vpdx"]

    def test_digest_invariance(self):
        self.assertEqual(RP.digest(self.plain), RP.digest(self.out))
        ex = VX.run_with_export(self.c, SC, True)
        self.assertEqual(RP.digest(self.plain), RP.digest(ex))
        for f in E.RECORD_FIELDS:
            a, b = self.plain["records"][f.name], self.out["records"][f.name]
            self.assertEqual([RP._enc(x) for x in a], [RP._enc(x) for x in b], f.name)    # NaN-safe encoding
        self.assertNotIn("vpdx", self.plain)

    def test_probe_bookkeeping(self):
        t = self.vx["tables"]["probes"]
        F = {k: i for i, k in enumerate(t["fields"])}
        rows = t["rows"]
        meta = self.vx["meta"]
        self.assertGreater(len(rows), 100)
        self.assertEqual(len(rows) + meta["probes"]["pendingAtEnd"], meta["probes"]["issued"])
        self.assertEqual(meta["counts"]["probeRows"], len(rows))
        for r in rows:
            self.assertLess(r[F["bar0"]], r[F["bar"]])
            self.assertIn(r[F["status"]], (0, 1, 2))
            if r[F["status"]] != 2:
                self.assertIn(r[F["y"]], (0, 1))
            self.assertTrue(0.0 <= r[F["pPrior"]] <= 1.0)
            self.assertEqual(r[F["issueT"]], int(self.c[r[F["bar0"]]]["openTime"]))

    def test_life_rows_equal_event_log(self):
        rows = self.vx["tables"]["life"]["rows"]
        log = self.eng.es.m06.eventLog
        self.assertGreater(len(rows), 50)
        self.assertEqual(len(rows), len(log))
        F = {k: i for i, k in enumerate(self.vx["tables"]["life"]["fields"])}
        for r, e in zip(rows, log):
            self.assertEqual((r[F["fromSt"]], r[F["toSt"]], r[F["label"]], r[F["side"]]),
                             (int(e.fromSt), int(e.toSt), int(e.label), int(e.side)))
            self.assertEqual((r[F["keyTk"]], r[F["formT"]]), (int(e.key[1]), int(e.key[2])))

    def test_bar_fields(self):
        n = len(self.c)
        bars = self.vx["bars"]
        for f in VX.BAR_FIELDS:
            self.assertEqual(len(bars[f]), n, f)
        eng_rec = self.out["records"]
        ran = [i for i in range(n) if bars["ftUp"][i] is not None]
        self.assertGreater(len(ran), N // 2)
        self.assertEqual(len(ran), self.vx["meta"]["counts"]["ftBars"])
        for i in ran:
            u, d, z = bars["ftUp"][i], bars["ftDn"][i], bars["ftNeither"][i]
            self.assertAlmostEqual(u + d + z, 1.0, places=12)
            self.assertAlmostEqual(bars["ftPUp"][i], u / (u + d), places=12)
            self.assertGreater(bars["ftPxUp"][i], bars["ftPxDn"][i])
        self.assertEqual(len(eng_rec[E.RECORD_FIELDS[0].name]), n)
        pushes = [v for v in bars["m20PushZ"] if v is not None]
        self.assertEqual(self.vx["meta"]["counts"]["pushMulti"], 0)         # one k = H push per engine bar at most
        self.assertEqual(len(pushes), self.vx["meta"]["counts"]["pushes"])
        self.assertTrue(all(isinstance(v, float) and math.isfinite(v) for v in pushes))

    def test_dump(self):
        with tempfile.TemporaryDirectory() as td:
            fp = os.path.join(td, "d.json.gz")
            d = RP.write_dump(self.out, self.c, 0, fp)
            with gzip.open(fp, "rt") as fh:
                back = json.load(fh)
            d0 = RP.write_dump(self.plain, self.c, 0, None)
        self.assertEqual(back["meta"]["m17_prior_cell"], "arch")
        self.assertIn("vpdx", back)
        self.assertEqual(back["vpdx"]["meta"]["version"], VX.VPDX_VERSION)
        self.assertEqual(set(d0) | {"vpdx"}, set(d))
        for k in d0:
            if k != "meta":
                self.assertEqual(json.dumps(d0[k], sort_keys=True), json.dumps(d[k], sort_keys=True), k)
        self.assertEqual({k: v for k, v in d["meta"].items() if k != "m17_prior_cell"}, d0["meta"])

    def test_stream_dir(self):
        df = _df(self.c)
        sc = dict(SC)
        with tempfile.TemporaryDirectory() as td:
            s_on, s_off = os.path.join(td, "on"), os.path.join(td, "off")
            out_on, _, _ = RP.run_once(df, "BTC", "60", None, {}, stream_dir=s_on, vpdx=True)
            RP.write_stream_extras(s_on, out_on, df, 0)
            out_off, _, _ = RP.run_once(df, "BTC", "60", None, {}, stream_dir=s_off, vpdx=False)
            self.assertEqual(RP.digest_stream(out_on), RP.digest_stream(out_off))
            self.assertEqual(RP.digest_stream(out_on), RP.digest(self.plain))
            back = RP.read_stream_vpdx(s_on)
            self.assertIsNone(RP.read_stream_vpdx(s_off))
            mem = VX.run_with_export(self.c, sc, True)["vpdx"]
            self.assertEqual(json.dumps(VX.jsonable(back["bars"])), json.dumps(VX.jsonable(mem["bars"])))
            for k in ("probes", "life", "sessions"):
                self.assertEqual(json.dumps(VX.jsonable(back["tables"][k]["rows"])),
                                 json.dumps(VX.jsonable(mem["tables"][k]["rows"])), k)
            self.assertEqual(back["meta"]["counts"], VX.jsonable(mem["meta"]["counts"]))
            with open(os.path.join(s_on, "meta.json")) as f:
                meta = json.load(f)
            self.assertEqual((meta["skip"], meta["m17_prior_cell"], meta["n"]), (0, "arch", N))
            sys.path.insert(0, VPD)
            try:
                import vpd as V
            finally:
                sys.path.remove(VPD)
            r = V.load_run(s_on)
            self.assertEqual(r.n, N)
            self.assertIsNotNone(r.vx_meta())
            self.assertEqual(len(r.vx_table("probes")["bar0"]), len(back["tables"]["probes"]["rows"]))



class TestRingPushLogWrap(unittest.TestCase):
    """Verifier addition: the M20 push log through the FIFO wrap. At H = 20 (W_g = 660) a 1,200-bar walk never fills
    a ring, so the head arithmetic of VpdxCollector (n == cap) is not reached by the cases above. H = 5 (Custom style,
    W_g = 165) wraps every tercile ring; replaying the log into deques of capacity W_g must give the engine's own
    k = H rings, oldest first, value for value, and the per-bar sizes must equal nH0..nH2."""

    def test_replay_equals_engine_rings_after_wrap(self):
        from collections import deque
        c = walk(1400, seed=3)
        ctx = E.build_context(c, dict(SC), True, {"horizon": "5", "style": "Custom"}, E.Registry(None, None))
        eng = VX.VpdxEngine(ctx)
        out = eng.run()
        vx = out["vpdx"]
        H, W = vx["meta"]["H"], vx["meta"]["m20"]["W_g"]
        self.assertEqual((H, W), (5, 165))
        rings = {g: deque(maxlen=W) for g in range(3)}
        pushed = {g: 0 for g in range(3)}
        nH = [out["records"][f"nH{g}"] for g in range(3)]
        eng_bar = out["records"]["engine"]
        for i, (g, z) in enumerate(zip(vx["bars"]["m20PushG"], vx["bars"]["m20PushZ"])):
            if g is not None:
                gs, zs = (g, z) if isinstance(g, (list, tuple)) else ((g,), (z,))
                for a, b in zip(gs, zs):
                    rings[a].append(b)
                    pushed[a] += 1
            if eng_bar[i]:
                for gg in range(3):
                    self.assertEqual(len(rings[gg]), int(nH[gg][i]), (i, gg))
        for g in range(3):
            self.assertGreater(pushed[g], W, g)                              # the ring wrapped
            self.assertEqual(list(rings[g]), list(eng.es.m20.rings[(H, g)].ordered()), g)

if __name__ == "__main__":
    unittest.main()
