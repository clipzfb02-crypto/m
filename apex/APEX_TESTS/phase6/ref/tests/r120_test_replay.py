"""Unit tests of r120_replay (R-120 / VALIDATION_PLAN DEV-65; Phase 6 readiness gap G11).

Every case is SYNTHETIC: hand-built M04 steps (test_liquidity's Rig), hand-built record and report dicts, and SUT-R runs
on a synthetic random walk (test_r67_export.walk, BTC 24x7). No data-lab file is read, no real-data pair is compared
and no pre-registered statistic is computed. Known answers:

  * Rig (M04 merge-at-creation, DOL §3.3): a pre-start BSL P = 131.0 (pivot bar 6) exists only in the full run; a
    post-start BSL Y = 130.25 (bar 20, A = 5, merge tolerance 0.5 < 0.75) is created in both runs; an entrant
    Z = 130.75 (bar 25, A = 10, tolerance 1.0) merges into P in the full run (distance 0.25 < 0.5) and into Y in the
    later run (P absent), where the outer print moves Y to 130.75. So Y's price set is {130.25} in the full run and
    {130.25, 130.75} in the later one (RA5's EURUSD pattern), the one asymmetric decision is Z's, and its pre-start
    partner is P, named from the record;
  * the recorder is transparent: the Rig pool and a full SUT-R run's output (records, plots, alerts, drawings) are
    identical with and without it, and every point-level selection input of a run has a "create" record in that
    run's log;
  * classification: an unattributed target bar whose selection input Y is touched by Z's asymmetric decision is an
    indirect-P candidate naming P; an input whose price set differs with no partner record is "(no partner record)";
    an unrelated bar is "unexplained"; a "DOL side" bar with equal targets where the full run is one bar into R-19's
    2-bar hold is a carry-over candidate, and is not once the hold's count says the challenger takes over;
  * controls: "agree" / "unattributed" / "attributed:<cause>" per bar, the derived "DOL Price" (dolPrice) status,
    BEHAVES / MISBEHAVES / NOT EXERCISED, post-ruling cause prefixes, the spec checks, DEV-65's precondition;
  * the CLI: plan, run refused without --phase6 on plan data (exit 2, no file written), evaluate and precondition.

    $PY -I apex/APEX_TESTS/phase6/ref/tests/r120_test_replay.py -v
"""
import copy
import gzip
import hashlib
import io
import json
import math
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
for _p in (REF, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import r120_replay as R  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_types as T  # noqa: E402
import test_liquidity as TL  # noqa: E402  (its Rig / pv / tm fixtures; its TestCases are not collected here)
from test_r67_export import walk  # noqa: E402

NAN = float("nan")
SC = {"symbol": "BTC", "tf": "60"}


# =====================================================================================================================
# helpers
# =====================================================================================================================
def rig_runs():
    """The Rig pair of the module docstring. Returns {name: (rig, recorder)}."""
    out = {}
    for name, pre in (("full", True), ("later", False)):
        r = TL.Rig()
        with R.DecisionRecorder() as rec:
            if pre:
                r.step(11, pivots=[TL.pv(1, 131.0, 6, 11)])
            r.step(20, A=5.0, pivots=[TL.pv(1, 130.25, 15, 20)])
            r.step(25, A=10.0, pivots=[TL.pv(1, 130.75, 22, 25)])
        out[name] = (r, rec)
    return out


RIG_T0 = TL.tm(10)        # the "later start": P (pivot bar 6, wS = bar 1) is pre-start; Y (wS = bar 10), Z are not


def _enc(v):
    if isinstance(v, float) and math.isnan(v):
        return None
    if isinstance(v, tuple):
        return [_enc(x) for x in v]
    return v


def digest(out):
    h = hashlib.sha256()
    for k in sorted(out["records"]):
        h.update(k.encode())
        h.update(json.dumps([_enc(x) for x in out["records"][k]], default=str).encode())
    for k in sorted(out["plots"]):
        h.update(k.encode())
        h.update(json.dumps([_enc(x) for x in out["plots"][k]], default=str).encode())
    h.update(json.dumps(out["alerts"], sort_keys=True, default=str).encode())
    h.update(json.dumps(out["drawings"], sort_keys=True, default=str).encode())
    return h.hexdigest()


def sel(kind, keyTk, formT, wS, price, src, state=4):
    return (kind, keyTk, formT, wS, state, price, src)


def run_dict(n, **fields):
    """A hand-built dump: {"records": {field: list of n}} with defaults for the fields the readings touch."""
    rec = {"tgtUp": [NAN] * n, "tgtDn": [NAN] * n, "dolSide": [0] * n, "leadSide": [0] * n, "czCh": [0] * n,
           "czChSide": [0] * n, "engine": [1] * n}
    for s in ("Up", "Dn"):
        for slot in ("T", "C", "K"):
            rec[f"r67{slot}{s}"] = [None] * n
    for k, v in fields.items():
        rec[k] = list(v)
    return {"records": rec, "meta": {}}


def report(series):
    """A hand-built checker report: series = {field: [(j, cause or None), ...]}."""
    out = {"targets": {"series": {}}, "dolSide": {"series": {}}}
    for f, rows in series.items():
        s = {"mismatches": len(rows), "disagreements": [{"j": j, "attributed": c} for j, c in rows]}
        if f == "dolSide":
            out["dolSide"]["series"][f] = s
        else:
            out["targets"]["series"][f] = s
    return {"outputs": out}


# =====================================================================================================================
# 1. M04 decision records on the Rig (known answer)
# =====================================================================================================================
class TestRigDecisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = rig_runs()
        cls.logs = {k: v[1].export() for k, v in cls.runs.items()}

    def test_pools(self):
        full, later = self.runs["full"][0], self.runs["later"][0]
        self.assertEqual(sorted(x.price for x in full.pool), [130.25, 131.0])
        self.assertEqual([x.price for x in later.pool], [130.75])          # Y moved by the outer print
        self.assertEqual(later.pool[0].key(), full.find(T.KD_BSL, 130.25).key())   # the same key (frozen)

    def test_log_rows(self):
        f = [(r["op"], r["bar"]) for r in self.logs["full"]["log"]]
        lt = [(r["op"], r["bar"]) for r in self.logs["later"]["log"]]
        self.assertEqual(f, [("create", 11), ("create", 20), ("merge", 25)])
        self.assertEqual(lt, [("create", 20), ("merge", 25)])
        mf, ml = self.logs["full"]["log"][2], self.logs["later"]["log"][1]
        for m in (mf, ml):
            self.assertEqual((m["entrant"]["price"], m["entrant"]["kind"], m["entrant"]["formT"]),
                             (130.75, T.KD_BSL, TL.tm(22)))
            self.assertTrue(m["effectual"])
        self.assertEqual((mf["target"]["price"], mf["after"]["price"], mf["outer"]), (131.0, 131.0, False))
        self.assertEqual((ml["target"]["price"], ml["after"]["price"], ml["outer"]), (130.25, 130.75, True))
        self.assertEqual(mf["target"]["formT"], TL.tm(6))
        self.assertEqual(mf["target"]["wS"], TL.tm(1))                      # chart swing: time[pivot bar - 5]

    def test_asymmetric_decision_names_the_prestart_partner(self):
        rows = R.asymmetric_decisions(self.logs["full"], self.logs["later"], RIG_T0, 0)
        self.assertEqual([x["entrant"]["price"] for x in rows], [131.0, 130.75])
        p = rows[0]                    # P's own arrival (bar 11 >= T0, wS < T0): the later chart never sees it
        self.assertEqual(([b["op"] for b in p["full"]], p["later"], p["prestart_partners"]), (["create"], ["absent"], []))
        r = rows[1]
        self.assertEqual(r["entrant"]["price"], 130.75)
        self.assertEqual(r["full"][0]["target"]["price"], 131.0)
        self.assertEqual(r["later"][0]["target"]["price"], 130.25)
        self.assertEqual([(p["run"], p["price"], p["formT"]) for p in r["prestart_partners"]],
                         [("full", 131.0, TL.tm(6))])
        y = self.runs["later"][0].pool[0].key()
        self.assertIn(tuple(int(x) for x in y), R._keys_of(r))

    def test_no_asymmetry_when_both_runs_hold_the_partner(self):
        rows = R.asymmetric_decisions(self.logs["full"], copy.deepcopy(self.logs["full"]), RIG_T0, 0)
        self.assertEqual(rows, [])

    def test_partner_before_T0_only(self):
        # with T0 at bar 1 P (wS = bar 1) is not pre-start: the asymmetry stays, no partner is named
        rows = R.asymmetric_decisions(self.logs["full"], self.logs["later"], TL.tm(1), 0)
        self.assertEqual([len(r["prestart_partners"]) for r in rows if r["entrant"]["price"] == 130.75], [0])

    def test_recorder_is_transparent_and_restores(self):
        orig = (R.L._Bar04.insert_point, R.L._Bar04.merge_into, R.L.step_m04, R.L.step_m05)
        plain = TL.Rig()
        plain.step(11, pivots=[TL.pv(1, 131.0, 6, 11)])
        plain.step(20, A=5.0, pivots=[TL.pv(1, 130.25, 15, 20)])
        plain.step(25, A=10.0, pivots=[TL.pv(1, 130.75, 22, 25)])
        rec = self.runs["full"][0]
        fields = ("price", "top", "bottom", "eqCount", "rc", "src", "st", "anchorBar")
        self.assertEqual([tuple(getattr(x, f) for f in fields) for x in plain.pool],
                         [tuple(getattr(x, f) for f in fields) for x in rec.pool])
        self.assertEqual(orig, (R.L._Bar04.insert_point, R.L._Bar04.merge_into, R.L.step_m04, R.L.step_m05))
        with self.assertRaises(RuntimeError):
            r = R.DecisionRecorder()
            with r:
                with r:
                    pass
        self.assertEqual(orig, (R.L._Bar04.insert_point, R.L._Bar04.merge_into, R.L.step_m04, R.L.step_m05))

    def test_refused_key_live(self):
        r = TL.Rig()
        with R.DecisionRecorder() as rec:
            r.step(11, pivots=[TL.pv(1, 131.0, 6, 11)])
            r.step(12, pivots=[TL.pv(1, 131.0, 6, 12)])          # the same key again
        self.assertEqual([(x["op"], x.get("why")) for x in rec.log], [("create", None), ("refused", "key live")])


# =====================================================================================================================
# 2. The readings on hand-built records and reports
# =====================================================================================================================
class TestReadings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        runs = rig_runs()
        cls.logs = {k: v[1].export() for k, v in runs.items()}
        cls.asym = R.asymmetric_decisions(cls.logs["full"], cls.logs["later"], RIG_T0, 0)
        cls.Y = runs["later"][0].pool[0]                     # key (BSL, 521, tm(15)), wS tm(10)
        cls.P = runs["full"][0].find(T.KD_BSL, 131.0)

    def ysel(self, price):
        y = self.Y
        return sel(y.kind, y.keyTk, y.formT, y.wS, price, T.SRC_SWING)

    def test_identity_price_sets(self):
        d, T0 = 2, TL.tm(14)
        full = run_dict(8, r67TUp=[None] * 4 + [self.ysel(130.25)] * 4)
        later = run_dict(6, r67TUp=[None] * 2 + [self.ysel(130.25)] * 2 + [self.ysel(130.75)] * 2,
                         r67CDn=[None] * 5 + [sel(T.KD_SSL, 400, TL.tm(16), TL.tm(16), 100.0, T.SRC_PD)])
        out = R.differing_identities(full, later, T0, d)
        self.assertEqual(out["key"]["in_both"], 1)
        self.assertEqual(out["key"]["later_only"], 1)
        self.assertEqual(out["key"]["price_sets_differ"],
                         [{"identity": [self.Y.kind, self.Y.keyTk, self.Y.formT], "full": [130.25],
                           "later": [130.25, 130.75]}])
        self.assertEqual(out["src"]["price_sets_differ"][0]["identity"], [T.SRC_SWING, self.Y.kind, self.Y.formT])
        # an identity formed before T0 is not read
        out2 = R.differing_identities(full, later, self.Y.formT + 1, d)
        self.assertEqual(out2["key"]["in_both"], 0)

    def test_classify_indirect_p_no_record_carry_unexplained(self):
        d, n = 0, 8
        z = sel(T.KD_SSL, 300, TL.tm(13), TL.tm(13), 90.0, T.SRC_SWING)
        w = sel(T.KD_SSL, 301, TL.tm(14), TL.tm(14), 91.0, T.SRC_SWING)
        full = run_dict(n, r67TUp=[None, None, self.ysel(130.25)] + [None] * 5,
                        r67TDn=[None] * 4 + [z, z] + [None] * 2,
                        tgtUp=[130.0] * n, tgtDn=[90.0] * n,
                        dolSide=[1, 1, 1, 1, 1, -1, -1, -1], leadSide=[1, 1, 1, 1, 1, -1, -1, 1],
                        czCh=[0] * n)
        later = run_dict(n, r67TUp=[None, None, self.ysel(130.75)] + [None] * 5,
                         r67TDn=[None] * 4 + [w, w] + [None] * 2,
                         tgtUp=[130.0] * n, tgtDn=[90.0] * n,
                         dolSide=[1, 1, 1, 1, 1, -1, 1, 1], leadSide=[1, 1, 1, 1, 1, -1, 1, 1],
                         czCh=[0] * n)
        diff = {"key": {"price_sets_differ": [{"identity": [T.KD_SSL, 300, TL.tm(13)], "full": [90.0],
                                               "later": [90.5]}]}}
        rep = report({"tgtUp": [(2, None), (3, "P")], "tgtDn": [(5, None), (7, None)],
                      "dolSide": [(6, "P:hold@5"), (7, None)]})
        # "DOL side" j = 7: targets agree, leadSide +1 in both; the full run shows -1 (on j - 1 it showed -1 with
        # czCh 0 and its lead was -1, so j = 7 is the 1st challenger bar: hold), the later run shows +1 (+1 on j - 1)
        out = R.classify_unattributed(rep, full, later, TL.tm(12), d, self.asym, diff)
        up = {r["j"]: r for r in out["tgtUp"]}
        self.assertEqual(sorted(up), [2])                                   # j 3 is attributed: not read
        self.assertEqual(up[2]["reading"], "indirect-P candidate")
        self.assertEqual([(p["price"], p["formT"]) for p in up[2]["partners"]], [(131.0, TL.tm(6))])
        dn = {r["j"]: r for r in out["tgtDn"]}
        self.assertEqual(dn[5]["reading"], "indirect-P candidate (no partner record)")
        self.assertEqual(dn[5]["identities"], [[T.KD_SSL, 300, TL.tm(13)]])
        self.assertEqual(dn[7]["reading"], "unexplained")
        ds = {r["j"]: r for r in out["dolSide"]}
        self.assertEqual(sorted(ds), [7])                                   # j 6 is attributed: not read
        self.assertEqual(ds[7]["reading"], "carry-over candidate")
        self.assertEqual(ds[7]["carry"]["holding_run"], ["full"])
        self.assertEqual(ds[7]["carry"]["full"], {"dolSide": -1, "prev": -1, "czCh_prev": 0, "leadSide": 1})

    def test_dol_side_indirect_p_row_also_shows_carry_over(self):
        # RA5L's PC-EU2 shape: a "DOL side" bar whose selection input differs (indirect-P reading) while both runs'
        # hold step also reproduces their side: the row keeps the indirect-P reading and carries the carry-over
        n = 3
        z = sel(T.KD_SSL, 300, TL.tm(13), TL.tm(13), 90.0, T.SRC_SWING)
        full = run_dict(n, r67TDn=[None, None, z], tgtUp=[1.2] * n, tgtDn=[1.0] * n,
                        dolSide=[1, 1, 1], leadSide=[1, 1, -1], czCh=[0] * n)
        later = run_dict(n, tgtUp=[1.2] * n, tgtDn=[1.0] * n, dolSide=[1, -1, -1], leadSide=[1, -1, -1],
                         czCh=[0] * n)
        diff = {"key": {"price_sets_differ": [{"identity": [T.KD_SSL, 300, TL.tm(13)], "full": [90.0],
                                               "later": [90.5]}]}}
        out = R.classify_unattributed(report({"dolSide": [(2, None)]}), full, later, TL.tm(12), 0, [], diff)
        row = out["dolSide"][0]
        self.assertEqual(row["reading"], "indirect-P candidate (no partner record)")
        self.assertEqual(row["also_carry_over"]["holding_run"], ["full"])
        # without the differing input the same bar reads as a plain carry-over
        out = R.classify_unattributed(report({"dolSide": [(2, None)]}), full, later, TL.tm(12), 0, [], {})
        self.assertEqual(out["dolSide"][0]["reading"], "carry-over candidate")
        self.assertNotIn("also_carry_over", out["dolSide"][0])

    def test_carry_over_fails_when_the_hold_would_have_ended(self):
        n = 4
        full = run_dict(n, tgtUp=[1.2] * n, tgtDn=[1.0] * n, dolSide=[-1, -1, -1, -1], leadSide=[1, 1, 1, 1],
                        czCh=[0, 0, 1, 0], czChSide=[0, 0, 1, 0])
        later = run_dict(n, tgtUp=[1.2] * n, tgtDn=[1.0] * n, dolSide=[1, 1, 1, 1], leadSide=[1, 1, 1, 1])
        # j = 3: the full run had one challenger bar (czCh 1, side +1) on j - 1: the 2nd bar takes over -> +1, not -1
        self.assertIsNone(R._carry_over(full, later, 3, 3))
        # j = 2: count 0 on j - 1: one bar into the hold -> -1 reproduced
        self.assertIsNotNone(R._carry_over(full, later, 2, 2))
        # a target difference on j: not a carry-over
        later["records"]["tgtDn"][2] = 0.9
        self.assertIsNone(R._carry_over(full, later, 2, 2))
        # leadSide differs on j: not a carry-over
        later["records"]["tgtDn"][2] = 1.0
        later["records"]["leadSide"][2] = -1
        self.assertIsNone(R._carry_over(full, later, 2, 2))

    def test_carry_over_non_engine_bar_carries(self):
        n = 3
        full = run_dict(n, tgtUp=[1.2] * n, tgtDn=[1.0] * n, dolSide=[-1, -1, -1], leadSide=[1, 1, 1],
                        engine=[1, 1, 0])
        later = run_dict(n, tgtUp=[1.2] * n, tgtDn=[1.0] * n, dolSide=[1, 1, 1], leadSide=[1, 1, 1])
        self.assertIsNotNone(R._carry_over(full, later, 2, 2))

    def test_bar_causes_needs_details(self):
        rep = report({"tgtUp": [(4, None)]})
        rep["outputs"]["targets"]["series"]["tgtUp"]["mismatches"] = 3
        with self.assertRaises(R.InputError):
            R.bar_causes(rep, "tgtUp")
        with self.assertRaises(R.InputError):
            R.bar_causes(rep, "tgtDn")


# =====================================================================================================================
# 3. The controls and DEV-65's precondition (hand-built)
# =====================================================================================================================
class TestControls(unittest.TestCase):
    def pair(self):
        n = 6
        full = run_dict(n, tgtUp=[2.0, 2.0, 2.0, 2.1, 2.0, 2.0], tgtDn=[1.0] * n, dolSide=[1, 1, 1, 1, 1, -1])
        later = run_dict(n, tgtUp=[2.0, 2.0, 2.0, 2.0, 2.0, 2.0], tgtDn=[1.0] * n, dolSide=[1, 1, -1, 1, 1, -1])
        rep = report({"tgtUp": [(3, None)], "dolSide": [(2, "P:hold@1")]})
        return full, later, rep

    def test_bar_status_and_dol_price(self):
        full, later, rep = self.pair()
        st = lambda f, j: R.bar_status(rep, full, later, 0, f, j)     # noqa: E731
        self.assertEqual(st("tgtUp", 3), "unattributed")
        self.assertEqual(st("tgtUp", 4), "agree")
        self.assertEqual(st("dolSide", 2), "attributed:P:hold@1")
        self.assertEqual(st("dolPrice", 2), "attributed:P:hold@1")     # sides differ: DOL side's status
        self.assertEqual(st("dolPrice", 3), "unattributed")            # same side (+1), its target differs
        self.assertEqual(st("dolPrice", 5), "agree")                   # both show -1 at the same price

    def spec(self, items, cid="PC-EU1"):
        return {"id": cid, "items": items}

    def test_verdicts(self):
        full, later, rep = self.pair()
        ev = lambda items, phase="pre-ruling": R.evaluate_control(self.spec(items), rep, full, later, 0, phase)  # noqa
        a = ev([{"field": "tgtUp", "j": [3], "expect": "unattributed"}])
        self.assertEqual((a["verdict"], a["blocks_p6s1"]), ("BEHAVES", False))
        self.assertEqual(a["pair_unattributed_j"], {"tgtUp": [3], "dolSide": []})
        b = ev([{"field": "dolPrice", "j": [2, 3], "expect": "unattributed"}])
        self.assertEqual((b["verdict"], b["blocks_p6s1"]), ("MISBEHAVES", True))
        self.assertEqual([x["ok"] for x in b["items"][0]["bars"]], [False, True])
        c = ev([{"field": "tgtUp", "j": [3, 4], "expect": "unattributed"}])
        self.assertEqual(c["verdict"], "NOT EXERCISED")
        d = ev([{"field": "dolPrice", "j": [2], "expect": {"cause_prefix": "P:hold"}}], "post-ruling")
        self.assertEqual((d["verdict"], d["phase"]), ("BEHAVES", "post-ruling"))
        e = ev([{"field": "dolPrice", "j": [2], "expect": {"cause_prefix": "indirectP"}}], "post-ruling")
        self.assertEqual(e["verdict"], "MISBEHAVES")
        f = ev([{"field": "tgtUp", "j": [4], "expect": "agree"}])
        self.assertEqual(f["verdict"], "BEHAVES")
        with self.assertRaises(R.InputError):
            ev([{"field": "tgtUp", "j": [3], "expect": "maybe"}])

    def test_shipped_spec_is_dev65(self):
        s = R.load_spec()
        self.assertEqual((s["phase"], s["ruling"]), ("pre-ruling", None))
        c1, c2 = R.control_by_id(s, "PC-EU1"), R.control_by_id(s, "PC-EU2")
        self.assertEqual((c1["pair"]["data"], c1["pair"]["skip"], c1["pair"]["lower"]), ("EURUSD_1H_1h", 1000, []))
        self.assertEqual((c2["pair"]["data"], c2["pair"]["skip"]), ("EURUSD_15M_1h", 2000))
        self.assertEqual(c2["pair"]["lower"], [{"tf": "15", "data": "EURUSD_15M_15m"}])
        self.assertEqual([(i["field"], i["j"], i["expect"]) for i in c1["items"]],
                         [("tgtUp", [163, 172, 173, 174], "unattributed"), ("dolPrice", [172], "unattributed")])
        self.assertEqual([(i["field"], i["j"], i["expect"]) for i in c2["items"]],
                         [("dolPrice", [567, 568], "unattributed")])

    def test_spec_checks(self):
        s = R.load_spec()
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "s.json")
            bad = dict(s, phase="post-ruling", ruling=None)
            json.dump(bad, open(p, "w"))
            with self.assertRaises(R.InputError):
                R.load_spec(p)
            bad = dict(s, controls=s["controls"][:1])
            json.dump(bad, open(p, "w"))
            with self.assertRaises(R.InputError):
                R.load_spec(p)
            ok = dict(s, phase="post-ruling", ruling="R-12x (test)")
            json.dump(ok, open(p, "w"))
            self.assertEqual(R.load_spec(p)["ruling"], "R-12x (test)")

    @staticmethod
    def _result(spec, cid, verdict="BEHAVES"):
        """A result as `evaluate` writes it for control `cid` under `spec` (items as evaluate_control lists them)."""
        c = R.control_by_id(spec, cid)
        items = [{"plot": it.get("plot"), "field": it["field"], "expect": it.get("expect", "unattributed"),
                  "bars": [{"j": j, "status": "unattributed", "ok": True} for j in it["j"]]} for it in c["items"]]
        return {"control": {"verdict": verdict, "phase": spec["phase"], "items": items},
                "ruling": spec.get("ruling"), "data": {"id": c["pair"]["data"]},
                "readings": {"skip": c["pair"]["skip"]}}

    def test_dev65_precondition(self):
        pre = R.load_spec()
        post = copy.deepcopy(pre)
        post.update(phase="post-ruling", ruling="R-12x")
        ok = {cid: self._result(post, cid) for cid in ("PC-EU1", "PC-EU2")}
        bad = self._result(post, "PC-EU2", "MISBEHAVES")
        self.assertFalse(R.dev65_precondition({}, post)["met"])
        self.assertFalse(R.dev65_precondition({"PC-EU1": ok["PC-EU1"]}, post)["met"])
        pre_ok = {cid: self._result(pre, cid) for cid in ("PC-EU1", "PC-EU2")}
        r = R.dev65_precondition(pre_ok, pre)
        self.assertFalse(r["met"])
        self.assertTrue(any("no ruling" in w for w in r["why_not"]))
        self.assertFalse(R.dev65_precondition({"PC-EU1": ok["PC-EU1"], "PC-EU2": bad}, post)["met"])
        self.assertTrue(R.dev65_precondition(ok, post)["met"])

    def test_dev65_precondition_needs_results_under_the_ruled_spec(self):
        # Known answer: both controls BEHAVE under the pre-ruling spec (their bars unattributed); the ruling then
        # re-specifies PC-EU2 as {"cause_prefix": "P:hold"}. The pre-ruling results say nothing about the ruled
        # controls, so the precondition is NOT MET until both are re-evaluated under the ruled spec.
        pre = R.load_spec()
        post = copy.deepcopy(pre)
        post.update(phase="post-ruling", ruling="R-12x")
        for it in R.control_by_id(post, "PC-EU2")["items"]:
            it["expect"] = {"cause_prefix": "P:hold"}
        pre_ok = {cid: self._result(pre, cid) for cid in ("PC-EU1", "PC-EU2")}
        r = R.dev65_precondition(pre_ok, post)
        self.assertFalse(r["met"])
        self.assertTrue(any("PC-EU1: evaluated under the pre-ruling spec" in w for w in r["why_not"]))
        self.assertTrue(any("PC-EU2: the result's control items differ" in w for w in r["why_not"]))
        # a result under another ruling, or for another file / later start, is not counted either
        other = {cid: self._result(post, cid) for cid in ("PC-EU1", "PC-EU2")}
        other["PC-EU1"]["ruling"] = "R-12y"
        self.assertFalse(R.dev65_precondition(other, post)["met"])
        moved = {cid: self._result(post, cid) for cid in ("PC-EU1", "PC-EU2")}
        moved["PC-EU2"]["data"] = {"id": "EURUSD_1H_1h"}
        moved["PC-EU1"]["readings"] = {"skip": 2000}
        w = R.dev65_precondition(moved, post)["why_not"]
        self.assertEqual(sorted(x.split(":")[0] for x in w), ["PC-EU1", "PC-EU2"])
        self.assertTrue(R.dev65_precondition({cid: self._result(post, cid) for cid in ("PC-EU1", "PC-EU2")},
                                             post)["met"])


# =====================================================================================================================
# 4. SUT-R end to end on a synthetic walk
# =====================================================================================================================
class TestEngineReplay(unittest.TestCase):
    SKIP = 250

    @classmethod
    def setUpClass(cls):
        cls.c = walk(900, seed=5)
        cls.rp = R.replay(cls.c, cls.SKIP, SC, m05_j=[40])
        cls.rep = R.check_pair(cls.rp)

    def test_transparent_on_a_full_run(self):
        c = self.c[:400]
        plain = E.run(c, SC, True)
        with R.DecisionRecorder(m05_bars=range(0, 400, 7)) as rec:
            logged = E.run(c, SC, True)
        self.assertEqual(digest(plain), digest(logged))
        self.assertTrue(rec.log and rec.regions)

    def test_replay_shape(self):
        rp = self.rp
        self.assertEqual(rp["T0"], self.c[self.SKIP]["openTime"])
        self.assertEqual(rp["later"]["meta"]["skip"], self.SKIP)
        self.assertEqual(rp["full"]["meta"]["skip"], 0)
        self.assertEqual(len(rp["later"]["ohlc"]["time"]), len(self.c) - self.SKIP)
        bars = {int(k) for k in rp["dec"]["later"]["regions"]}
        self.assertTrue(bars and bars <= set(range(40 - R.M05_MARGIN, 40 + R.M05_MARGIN + 1)))
        fb = {int(k) for k in rp["dec"]["full"]["regions"]}
        self.assertTrue(fb <= {self.SKIP + j for j in range(40 - R.M05_MARGIN, 40 + R.M05_MARGIN + 1)})
        # the later run's log holds no bar before its own first bar; times are the run's bar times
        for r in rp["dec"]["later"]["log"]:
            self.assertEqual(r["time"], self.c[self.SKIP + r["bar"]]["openTime"])

    def test_every_point_selection_input_was_created_in_its_run(self):
        for name in ("full", "later"):
            run, log = self.rp[name], self.rp["dec"][name]["log"]
            created = {(r["obj"]["kind"], r["obj"]["keyTk"], r["obj"]["formT"]) for r in log if r["op"] == "create"}
            n = len(run["records"]["tgtUp"])
            seen = set()
            for i in range(n):
                for s in (1, -1):
                    for x in R.sel_inputs(run, i, s):
                        if int(x["kind"]) in R.POINT_KINDS:
                            seen.add(R._key(x))
            self.assertTrue(seen, name)
            self.assertEqual(seen - created, set(), name)

    def test_merge_rows_consistent(self):
        for name in ("full", "later"):
            for r in self.rp["dec"][name]["log"]:
                if r["op"] != "merge":
                    continue
                self.assertEqual(r["outer"], r["after"]["price"] != r["target"]["price"])
                if r["outer"]:
                    self.assertTrue(r["effectual"])
                    self.assertEqual(r["after"]["price"], r["entrant"]["price"])
                self.assertEqual(r["entrant"]["side"], r["target"]["side"])

    def test_report_lists_every_disagreement(self):
        for f in ("tgtUp", "tgtDn", "dolSide"):
            s = R._series(self.rep, f)
            cz = R.bar_causes(self.rep, f)
            self.assertEqual(len(cz), s["mismatches"])
            self.assertEqual(sum(1 for v in cz.values() if v is None), s["unattributed"]["n"]
                             if "n" in s["unattributed"] else len(s["unattributed"]["j"]))

    def test_analyse_and_controls_on_the_pair(self):
        ana = R.analyse(self.rp, self.rep)
        self.assertEqual(set(ana["identities"]), {"key", "src"})
        self.assertEqual(set(ana["unattributed"]), {"tgtUp", "tgtDn", "dolSide"})
        for r in ana["asymmetric_decisions"]:
            self.assertGreaterEqual(r["time"], self.rp["T0"])
            for p in r["prestart_partners"]:
                self.assertLess(R._start(p), self.rp["T0"])
        cz = R.bar_causes(self.rep, "tgtUp")
        att = sorted(j for j, c in cz.items() if c is not None)
        self.assertTrue(att)
        j_a = att[-1]
        j_ok = next(j for j in range(100, 600) if j not in cz)
        full, later = self.rp["full"], self.rp["later"]
        spec = {"id": "PC-EU1", "items": [{"field": "tgtUp", "j": [j_a], "expect": "unattributed"}]}
        self.assertEqual(R.evaluate_control(spec, self.rep, full, later, self.SKIP)["verdict"], "MISBEHAVES")
        spec["items"][0]["j"] = [j_ok]
        self.assertEqual(R.evaluate_control(spec, self.rep, full, later, self.SKIP)["verdict"], "NOT EXERCISED")
        spec["items"][0].update(j=[j_a], expect={"cause_prefix": cz[j_a]})
        self.assertEqual(R.evaluate_control(spec, self.rep, full, later, self.SKIP, "post-ruling")["verdict"],
                         "BEHAVES")

    def test_cli_evaluate_and_precondition(self):
        with tempfile.TemporaryDirectory() as td:
            rp = dict(self.rp, control_id="PC-EU2", data={"rows": len(self.c)})
            p = os.path.join(td, "r120_PC-EU2_replay.json.gz")
            R._write(p, rp)
            out = os.path.join(td, "r120_PC-EU2.json")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = R.main(["evaluate", p, "--out", out])
            self.assertIn(rc, (0, 1))
            res = R._read(out)
            self.assertEqual(res["control_id"], "PC-EU2")
            self.assertEqual([b["j"] for b in res["control"]["items"][0]["bars"]], [567, 568])
            self.assertIn("PC-EU2:", buf.getvalue())
            with redirect_stdout(io.StringIO()):
                self.assertEqual(R.main(["precondition", td]), 1)          # PC-EU1 missing, no ruling


class TestCli(unittest.TestCase):
    def test_plan(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(R.main(["plan"]), 0)
        self.assertIn("PC-EU1: data EURUSD_1H_1h", buf.getvalue())
        self.assertIn("later start +2000", buf.getvalue())

    def test_run_refused_without_phase6(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "o")
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(R.main(["run", "--pair", "PC-EU1", "--out", out]), 2)
            self.assertIn("REFUSED", err.getvalue())
            self.assertFalse(os.path.exists(out))

    def test_plan_data_guard(self):
        self.assertTrue(R._is_plan_data("EURUSD_1H_1h"))
        self.assertTrue(R._is_plan_data(["EURUSD", "15m"]))
        with tempfile.NamedTemporaryFile(suffix=".csv") as fh:
            self.assertFalse(R._is_plan_data(fh.name))
        # a file in $APEX_DATA (where refcommon.load resolves data-lab ids) is plan data, also through a symlink
        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as other:
            f = os.path.join(td, "X_1h.csv")
            open(f, "w").close()
            ln = os.path.join(other, "link.csv")
            os.symlink(f, ln)
            old = os.environ.get("APEX_DATA")
            os.environ["APEX_DATA"] = td
            try:
                self.assertTrue(R._is_plan_data(f))
                self.assertTrue(R._is_plan_data(ln))
            finally:
                if old is None:
                    os.environ.pop("APEX_DATA", None)
                else:
                    os.environ["APEX_DATA"] = old
            self.assertFalse(R._is_plan_data(f))

    def test_run_refused_on_a_plan_lower_file(self):
        # a synthetic chart with a data-lab lower-TF entry still reads plan data: refused without --phase6
        s = R.load_spec()
        with tempfile.TemporaryDirectory() as td:
            chart = os.path.join(td, "syn.csv")
            open(chart, "w").close()
            for c in s["controls"]:
                c["pair"].update(data=chart, lower=[{"tf": "15", "data": "EURUSD_15M_15m"}])
            p = os.path.join(td, "spec.json")
            json.dump(s, open(p, "w"))
            out = os.path.join(td, "o")
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(R.main(["run", "--pair", "PC-EU2", "--out", out, "--spec", p]), 2)
            self.assertIn("EURUSD_15M_15m", err.getvalue())
            self.assertFalse(os.path.exists(out))


class TestCliRunSynthetic(unittest.TestCase):
    """`run` -> `evaluate` -> `precondition` end to end on a synthetic CSV (walk(600, seed=5), skip 250; not plan
    data, so no --phase6). Known answers: `run` writes r120_<id>.json with the file's identity and the spec's later
    start; the pre-ruling results never satisfy a post-ruling spec (NOT MET, exit 1); after `evaluate` re-reads the
    kept replays under that ruled spec, both controls BEHAVE and the precondition is MET (exit 0)."""

    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory()
        td = cls.td.name
        c = walk(600, seed=5)
        cls.csv = os.path.join(td, "syn.csv")
        with open(cls.csv, "w") as f:
            f.write("time,open,high,low,close,volume\n")
            for r in c:
                f.write(f"{r['openTime']},{r['open']},{r['high']},{r['low']},{r['close']},{r['volume']}\n")
        s = R.load_spec()
        for ctl in s["controls"]:
            ctl["pair"].update(data=cls.csv, symbol="BTC", skip=250, lower=[])
        cls.pre = os.path.join(td, "pre.json")
        json.dump(s, open(cls.pre, "w"))
        cls.out = os.path.join(td, "run")
        with redirect_stdout(io.StringIO()):
            cls.rc = R.main(["run", "--pair", "PC-EU1", "--pair", "PC-EU2", "--out", cls.out, "--spec", cls.pre,
                             "--keep-runs"])

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def test_run_writes_results(self):
        self.assertEqual(self.rc, 1)                     # the S11 bars are not reproduced here: the controls block
        for cid in ("PC-EU1", "PC-EU2"):
            res = R._read(os.path.join(self.out, f"r120_{cid}.json"))
            self.assertEqual((res["control_id"], res["spec_phase"], res["data"]["id"]), (cid, "pre-ruling", self.csv))
            self.assertEqual(res["data"]["rows"], 600)
            self.assertEqual(res["readings"]["skip"], 250)
            self.assertTrue(res["control"]["blocks_p6s1"])
            self.assertTrue(os.path.isfile(os.path.join(self.out, f"r120_{cid}_replay.json.gz")))

    def test_precondition_only_on_results_under_the_ruled_spec(self):
        td = self.td.name
        s = R.load_spec(self.pre)
        s.update(phase="post-ruling", ruling="R-12x (synthetic)")
        for cid in ("PC-EU1", "PC-EU2"):
            un = R._read(os.path.join(self.out, f"r120_{cid}.json"))["control"]["pair_unattributed_j"]
            f, js = next((f, js) for f, js in sorted(un.items()) if js)
            R.control_by_id(s, cid)["items"] = [{"plot": "synthetic", "field": f, "j": js[:2],
                                                 "expect": "unattributed"}]
        post = os.path.join(td, "post.json")
        json.dump(s, open(post, "w"))
        with redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(R.main(["precondition", self.out, "--spec", post]), 1)
        self.assertIn("evaluated under the pre-ruling spec", buf.getvalue())
        ruled = os.path.join(td, "ruled")
        os.makedirs(ruled, exist_ok=True)
        for cid in ("PC-EU1", "PC-EU2"):
            with redirect_stdout(io.StringIO()):
                rc = R.main(["evaluate", os.path.join(self.out, f"r120_{cid}_replay.json.gz"), "--spec", post,
                             "--out", os.path.join(ruled, f"r120_{cid}.json")])
            self.assertEqual(rc, 0, cid)
            self.assertEqual(R._read(os.path.join(ruled, f"r120_{cid}.json"))["data"]["id"], self.csv)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(R.main(["precondition", ruled, "--spec", post]), 0)
            self.assertEqual(R.main(["precondition", ruled, "--spec", self.pre]), 1)   # no ruling

    def test_bad_input_exit_2(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "x.json")
            json.dump({"a": 1}, open(p, "w"))
            with redirect_stderr(io.StringIO()):
                self.assertEqual(R.main(["evaluate", p, "--id", "PC-EU1"]), 2)


if __name__ == "__main__":
    unittest.main()
