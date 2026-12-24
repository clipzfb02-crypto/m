#!/usr/bin/env python3
"""DEV-88, DEV-93, DEV-97: the mechanical R-15 tests (parity.r15_setup, parity.stored_setup). Synthetic numbers only."""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import parity as M  # noqa: E402

N = 3000


def world(research, h=60, **edit):
    rng, c, bars = random.Random(3), 20000.0, []
    for _ in range(N):
        o, c = c, c + rng.choice((-1, 1)) * 0.25 * rng.randint(1, 60)
        bars.append({"high": max(o, c) + 1.0, "low": min(o, c) - 1.25, "close": c, "open": o})
    M.r15_setup(M.Side("P", 1, plots={}), M.Side("R", 1, plots={}), None)            # puts the reference modules on the path
    import numpy as np
    import pinets_store as ps
    import ref_s10_prior as s10
    col = [[b[k] for b in bars] for k in ("high", "low", "close")]
    lv = ps.lvr_series(*col)
    d = [0.02 + 7.0 * rng.random() for _ in range(N)]
    res = [research and not math.isnan(x) for x in lv]
    rv = [float(s10.f_eta(np.array([a]), x if r else 0.0, r, h)[0]) for a, x, r in zip(d, lv, res)]
    pv = [ps.eta_star(a, x if r else 0.0, r, h, s10) for a, x, r in zip(d, lv, res)]
    dp = list(d)
    if edit:
        i = edit["bar"]
        pv[i] *= 1 + edit.get("eta", 0.0)
        dp[i] *= 1 + edit.get("d", 0.0)
        rv[i] *= 1 + edit.get("r", 0.0)
    P = M.Side("P", N, plots={"t5 etaStarUp": pv, "t5 dUp": dp}, kind="pinets", meta={"pinets": edit.get("version", "0.13.1")})
    R = M.Side("R", N, records={"etaStarUp": rv, "dUp": d, "lvr": lv}, kind="sutr-engine", meta={"H": h})
    e = {"id": "etaStarUp", "module": "M17", "kind": "float", "r": "etaStarUp", "p": "t5 etaStarUp"}
    row = M._series_row(P, R, e, None, [(i, i, i) for i in range(N)], None, M.Residuals(), {}, M.r15_setup(P, R, bars))
    return row["verdict"], row["classes"]


class TestR15(unittest.TestCase):
    def test_storage_residuals_are_named_and_nothing_else(self):
        for research in (False, True):
            v, c = world(research)
            self.assertEqual((v, set(c)), (M.P15, {"c:R-15"}), (research, c))         # the walk does hold such residuals
            for edit in ({"eta": 3e-9}, {"eta": -1e-6}, {"d": 1e-7, "eta": 3e-9}, {"r": 1e-7}):
                v, c = world(research, bar=120, **edit)
                self.assertEqual((v, c.get("unclassified")), (M.FAIL, 1), (research, edit, c))

    def test_another_version_has_no_rule(self):
        v, c = world(False, bar=120, version="0.13.2", eta=1e-6)
        self.assertEqual((v, set(c)), (M.FAIL, {"unclassified"}))
        self.assertGreater(c["unclassified"], 1)


class TestStoredSum(unittest.TestCase):
    """DEV-93: calS. SUT-P's values are made by SUT-R with PineTS's storage; the real tool is compared on the synthetic pairs."""

    @classmethod
    def setUpClass(cls):
        import numpy as np
        rng = np.random.default_rng(5)
        x = np.round((20000 + np.cumsum(rng.standard_normal(1100 * 20) * 6.0)) * 4) / 4
        x, prev, cls.bars = x.reshape(1100, 20), 20000.0, []
        for i, w in enumerate(x):
            cls.bars.append({"time": 1767571200000 + 3600000 * i, "openTime": 1767571200000 + 3600000 * i, "open": float(prev), "high": float(max(prev, w.max())),
                             "low": float(min(prev, w.min())), "close": float(w[-1]), "volume": 500.0})
            prev = w[-1]
        cls.sc = {"symbol": "BTC", "tf": "60", "Horizon": "20"}
        cls.R = M.sutr_side(cls.bars, cls.sc)
        M.r15_setup(cls.R, cls.R, None)
        import pinets_store as ps
        with ps.stored_run():
            cls.S = M.sutr_side(cls.bars, cls.sc)

    def row(self, p, version="0.13.1", scenario=True, field="calS", eta=None):
        eta = {"t5 " + f: list(eta or self.S.rec(f)) for f in ("etaStarUp", "etaStarDn")}
        eta.update({"t5 dUp": self.R.rec("dUp"), "t5 dDn": self.R.rec("dDn")})
        P = M.Side("P", self.R.n, plots={"s": p, **eta}, kind="pinets", meta={"pinets": version})
        f = M.stored_setup(P, self.R, self.bars, self.sc if scenario else None, M.r15_setup(P, self.R, self.bars))
        e = {"id": field, "module": "M21", "kind": M.STORED[field], "r": field, "p": "s"}
        return M._series_row(P, self.R, e, None, [(i, i, i) for i in range(513, self.R.n)], None, M.Residuals(), {}, None, f)

    def test_calS(self):
        s = [M.nv(x) for x in self.S.rec("calS")]
        r = self.row(s)
        self.assertEqual((r["verdict"], set(r["classes"])), (M.P15, {"c:R-15"}), r)
        self.assertEqual(M.verdict_of([M.PASS, r["verdict"]]), M.PASS)              # the label stays on the series ...
        self.assertIn(f"calS ({r['classes']['c:R-15']} bars, at most", M.r15_text([{"series": [r]}]))      # ... and in every report
        self.assertGreater(r["max_abs_diff"], 1e-9)                                 # the raw difference stays in the report
        for f in (1.5, -1.5, 1000.0):                                               # just above §1.2's tolerance, where both runs agree
            i = min((k for k in range(600, self.R.n) if s[k]), key=lambda k: abs(s[k] - self.R.rec("calS")[k]))
            d = f * 1e-9 * max(1.0, abs(s[i]))
            r = self.row(s[:i] + [s[i] + d] + s[i + 1:])
            self.assertEqual((r["verdict"], r["classes"].get("unclassified")), (M.FAIL, 1), (d, r))
        i = next(k for k in range(600, self.R.n) if s[k] and abs(s[k] - self.R.rec("calS")[k]) > 2e-9)
        r = self.row(s[:i] + [s[i] + 1e-6] + s[i + 1:])                             # on a bar that does hold a storage residual
        self.assertEqual((r["verdict"], r["classes"].get("unclassified")), (M.FAIL, 1), r)
        self.assertEqual(self.row(s, eta=[1.0] * self.R.n)["verdict"], M.FAIL)      # eta* itself unexplained: no R-15 for the sum
        self.assertEqual(self.row(s, version="0.13.2")["verdict"], M.FAIL)
        self.assertEqual(self.row(s, scenario=False)["verdict"], M.FAIL)

    def test_draw_score(self):
        """On these bars no two ring values are near-equal, so the tie is made: SUT-R gets the DS without it."""
        s, keep = [M.nv(x) for x in self.S.rec("dsUp")], self.R.records["dsUp"]
        r = self.row(s, field="dsUp")
        self.assertIn(r["verdict"], (M.PASS, M.P15))
        i, k = [t for t in range(700, self.R.n) if s[t] not in (None, 0, 1, 2)][:2]
        try:
            self.R.records["dsUp"] = keep[:i] + [s[i] - 1] + keep[i + 1:]           # bar i: a near tie
            r = self.row(s, field="dsUp")
            self.assertEqual((r["verdict"], r["classes"].get("unclassified"), r["max_abs_diff"]), (M.P15, None, 1), r)
            for t, d in ((k, 1), (k, -1), (i, 1), (i, -1), (i, -2)):                # off by one without a tie; by two with one
                r = self.row(s[:t] + [s[t] + d] + s[t + 1:], field="dsUp")
                if not (t == i and d == -1):                                        # there SUT-P would equal SUT-R: no difference
                    self.assertEqual((r["verdict"], r["classes"].get("unclassified")), (M.FAIL, 1), (t, d, r))
            self.assertEqual(self.row(s, field="dsUp", eta=[1.0] * self.R.n)["verdict"], M.FAIL)
        finally:
            self.R.records["dsUp"] = keep

    def test_store_array(self):
        import numpy as np
        import pinets_store as ps
        x = [0.0, -0.0, 5e-11, -5e-11, 1.23456789015, -1.23456789015, 900719.9, 900720.123456789012, -3e9 + 1 / 3, math.nan, math.inf, 0.1 + 0.2]
        a = ps.store_array(np.array(x))
        self.assertTrue(all(ps.store(v) == w or v != v and w != w for v, w in zip(x, a)), (a, [ps.store(v) for v in x]))

    def test_nothing_stays_patched(self):
        again = M.sutr_side(self.bars, self.sc)
        self.assertEqual([M.nv(x) for x in again.rec("calS")], [M.nv(x) for x in self.R.rec("calS")])


class TestStoredAtr(unittest.TestCase):
    """DEV-97: the float rows that read a distance in ATR, at an ATR near 0.003. SUT-P's values are SUT-R's with PineTS's storage."""

    @classmethod
    def setUpClass(cls):
        import numpy as np
        rng = np.random.default_rng(6)
        x = np.round(1.085 + np.cumsum(rng.standard_normal(1000 * 20) * 4e-4 * 0.8), 5).reshape(1000, 20)
        cls.bars, prev = [], 1.085
        for i, w in enumerate(x):
            cls.bars.append({"time": 1767571200000 + 3600000 * i, "openTime": 1767571200000 + 3600000 * i, "open": float(prev), "high": float(max(prev, w.max())),
                             "low": float(min(prev, w.min())), "close": float(w[-1]), "volume": 500.0})
            prev = w[-1]
        cls.sc = {"symbol": "EURUSD", "tf": "60", "Horizon": "20"}
        cls.R = M.sutr_side(cls.bars, cls.sc)
        M.r15_setup(cls.R, cls.R, None)
        import pinets_store as ps
        with ps.stored_run():
            cls.S = M.sutr_side(cls.bars, cls.sc)
        cls.rule = {}
        cls.ent = {e["id"]: e for e in M.read_json(os.path.join(M.HERE, "title_map_sutr.json"))["series"]}

    def row(self, rid, edit=None, R=None, version="0.13.1", as_id=None):
        R, e = R or self.R, self.ent[rid]
        col = [M.nv(v) for v in self.S.rec(e["r"])]
        if edit:
            col[edit[0]] = edit[1]
        plots = {"t5 " + f: self.S.rec(f) for f in ("etaStarUp", "etaStarDn", "dUp", "dDn")}
        P = M.Side("P", self.R.n, plots={**plots, "x": col}, kind="pinets", meta={"pinets": version})
        f = self.rule.setdefault((id(R), version), M.stored_setup(P, R, self.bars, self.sc, None))      # one re-run per twin and version
        x = {"id": as_id or rid, "module": "M17", "kind": "float", "r": e["r"], "p": "x"}
        return M._series_row(P, R, x, None, [(i, i, i) for i in range(513, R.n)], None, M.Residuals(), {}, None, f)

    def test_listed_rows_and_their_controls(self):
        used = 0
        for rid in (i for i, k in M.STORED.items() if k == "float" and self.ent.get(i)):
            r = self.row(rid)
            self.assertIn(r["verdict"], (M.P15, M.PASS, M.NEX), (rid, r))
            used += r["verdict"] == M.P15
            if rid not in ("dUp", "lvr", "pPriorUp", "q10H", "mHg", "calV"):
                continue
            self.assertEqual(r["verdict"], M.P15, rid)
            self.assertGreater(r["max_rel_diff"], 1e-9)
            s = [M.nv(v) for v in self.S.rec(self.ent[rid]["r"])]
            t = [M.nv(v) for v in self.R.rec(self.ent[rid]["r"])]
            i = next(k for k in range(600, self.R.n) if None not in (s[k], t[k]) and not M.same("float", s[k], t[k]))
            away = math.copysign(1.0, s[i] - t[i])                              # away from SUT-R, so the bar stays a difference
            for d in (1e-6, 1.5e-9 * max(1.0, abs(s[i]))):
                r = self.row(rid, (i, s[i] + away * d))
                self.assertEqual((r["verdict"], r["classes"].get("unclassified")), (M.FAIL, 1), (rid, d, r))
            self.assertEqual(self.row(rid, (i, None))["verdict"], M.FAIL)        # na against a number
            self.assertEqual(self.row(rid, version="0.13.2")["verdict"], M.FAIL)
            self.assertEqual(self.row(rid, as_id="another row")["verdict"], M.FAIL)      # the same difference on a row off the list
        self.assertGreater(used, 25)

    def test_the_higher_timeframe_series_use_the_runs_own_settings(self):
        """DEV-103: V-H5 (Trading style = Custom) reads other timeframes than the default; the series must follow the settings."""
        import sutr_htf
        E, plain = M._sutr(), dict(self.sc, tf="15", inputs={"Horizon": "20"})                                    # on 1h both styles fit to the same rows
        custom = dict(plain, inputs={"Trading style": "Custom", "Horizon": "5"})
        bars = [dict(b, time=1767571200000 + 900000 * i, openTime=1767571200000 + 900000 * i) for i, b in enumerate(self.bars)]
        got, base = M.sutr_side(bars, custom).htf, M.sutr_side(bars, plain).htf
        num = lambda d: {k: [M.nv(x) for x in v] for k, v in d.items()}                                         # noqa: E731
        want = sutr_htf.series_m13(E.build_context(bars, custom, True, custom["inputs"], E.Registry(None, None)))
        self.assertTrue(num(got) == num(want), "not the series of the run's own settings")
        self.assertTrue(num(got) != num(base), "both settings read the same rows")

    def test_the_list_is_closed_and_holds_no_barred_row(self):
        self.assertEqual(len(M.STORED), 57)
        for i in M.STORED:
            e = self.ent[i]
            self.assertEqual(e["kind"], "float", i)
            self.assertFalse(any(k in i.lower() for k in ("price", "tgt", "reach", ".ce", "eta50", "prot", "p1")), i)

    def test_rows_never_seen_to_differ(self):
        """A listed row without a natural difference: SUT-R's value is moved on one bar, so that the bar needs the rule."""
        for rid in ("oeShift1", "emH", "atr14"):
            e = self.ent[rid]
            s, keep = [M.nv(v) for v in self.S.rec(e["r"])], self.R.records[e["r"]]
            i = next(k for k in range(700, self.R.n) if s[k])
            tol = 1e-9 * max(1.0, abs(s[i]))
            try:
                self.R.records[e["r"]] = keep[:i] + [s[i] - 3 * tol] + keep[i + 1:]
                r = self.row(rid)
                self.assertEqual((r["verdict"], r["classes"].get("unclassified")), (M.P15, None), (rid, r))
                for d in (1e-6, 1.5 * tol):
                    r = self.row(rid, (i, s[i] + d))
                    self.assertEqual((r["verdict"], r["classes"].get("unclassified")), (M.FAIL, 1), (rid, d, r))
                self.assertEqual(self.row(rid, as_id="another row")["verdict"], M.FAIL)
                self.assertEqual(self.row(rid, version="0.13.2")["verdict"], M.FAIL)
            finally:
                self.R.records[e["r"]] = keep

    def test_a_wrong_atr_length_is_not_storage(self):
        import sutr_foundation as fnd
        keep = fnd.S3_PARAMS["atr_len"]
        try:
            fnd.S3_PARAMS["atr_len"] = 13
            bad = M.sutr_side(self.bars, self.sc)
            for rid in ("dUp", "lvr", "pPriorUp", "q10H", "mHg", "oeShift7", "atr14", "emH"):
                self.assertEqual(self.row(rid, R=bad)["verdict"], M.FAIL, rid)
        finally:
            fnd.S3_PARAMS["atr_len"] = keep


if __name__ == "__main__":
    unittest.main()
