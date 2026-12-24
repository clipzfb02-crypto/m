#!/usr/bin/env python3
"""Unit tests of parity.py (stdlib unittest; synthetic runs only, no real data).

    $PY -I apex/APEX_TESTS/phase6/parity/tests/test_parity.py -v

Planted one-bar differences of each kind (int, float beyond tolerance, na mismatch, alert message, drawing y), the
class (c) case that SUT-R's RAW_COMPARE re-run resolves (DEV-51), a title-map miss, the unpacked packings (R-106
item 12, R-73), DEV-51's drawing rules, VP-R7 and VP-C3's dataset rule, the runner plug-in CLI, and one in-process
SUT-R run on a 300-bar synthetic slice (skipped when SUT-R cannot be imported).
"""
import copy
import json
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PARITY = os.path.dirname(HERE)
P6 = os.path.dirname(PARITY)
OUT = os.path.join(P6, "out")                       # git-ignored (phase6/.gitignore)
sys.dont_write_bytecode = True
sys.path.insert(0, PARITY)
import parity as PA  # noqa: E402

NAN = float("nan")
N = 20
T0 = 1767571200000
TIMES = [T0 + 3600000 * i for i in range(N)]

MAP = {
    "unpack": {"dq": {"base": 4, "names": ["price", "volatility", "chart", "events", "volume", "feed"]},
               "newmask": {"base": 2, "names": ["D", "W", "M", "HTF", "STF", "EXE"]}},
    "series": [
        {"id": "tgtUp", "module": "M17", "kind": "float", "r": "tgtUp", "p": "Target ▲ price [L1]", "p_fixed": True, "vp_c3": True},
        {"id": "vState", "module": "M09", "kind": "state", "r": "vState", "p": "_p Hys-B", "vp_c3": True},
        {"id": "dqCode", "module": "M01", "kind": "dq", "r": "dqCode", "p": "_p dq", "vp_c3": True},
        {"id": "newMask", "module": "M13", "kind": "newmask", "r": "newMask", "p": "_p new", "vp_c3": True},
        {"id": "alertKey", "module": "M24", "kind": "key", "r": "alertKey", "p": "_p alert key", "vp_c3": True},
        {"id": "stopUp", "module": "M22", "kind": "float", "r": "stopUp", "p": None, "scope": "OUT OF SCOPE (DEV-56)"},
    ],
    "drawings": {"roles_in": ["target", "targetLabel", "path", "cone"], "label_text_chars": 80},
    "vp_r7": {"min_d_checks": 3, "series": [
        {"id": "R4.D.high1", "kind": "float", "r": "m13_pdH", "p": "_p pdH"},
        {"id": "R4.D.time1", "kind": "int", "r": "m13_pdT", "p": "_p pdT"},
        {"id": "R4.D.new", "kind": "flag", "r": "m13_pdNew", "p": "_p pdNew", "new_from": "R4.D.time1"}]},
}


def jload(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def jdump(obj, path, **kw):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, **kw)


def tmap():
    m = copy.deepcopy(MAP)
    m["overlay"] = None
    return m


def htf():
    """Three D periods of 8 bars: time[1] changes at bars 8 and 16 (new there), na on bars 0-7."""
    t1 = [NAN] * 8 + [T0] * 8 + [T0 + 86400000] * 4
    new = [0] * 8 + [0] + [0] * 7 + [1] + [0] * 3        # bar 8 is the first transition (na neighbour -> not new)
    hi = [NAN] * 8 + [101.0] * 8 + [102.5] * 4
    return {"m13_pdH": hi, "m13_pdT": t1, "m13_pdNew": new}


def r_run():
    rec = {"tgtUp": [100.0 + 0.25 * i for i in range(N)], "vState": [-1] * 5 + [1] * (N - 5),
           "dqCode": [3 * 4 + 0] * N, "newMask": [1 if i % 8 == 0 else 0 for i in range(N)],
           "alertKey": [NAN] * N, "stopUp": [1.0] * N}
    rec["alertKey"][9] = 80021.0
    alerts = [{"type": "alert", "id": "alert_0", "message": "DOL target reached ▲ 101.00", "freq": "once_per_bar_close",
               "bar": 9, "classes": [9], "keys": [[9, 1, 80021]]},
              {"type": "alert", "id": "alert_0", "message": "Liquidity sweep ▼ 99.50", "freq": "once_per_bar_close",
               "bar": 14, "classes": [10], "keys": [[10, -1, 80030]]}]
    drawings = {"lines": [{"x1": 19, "y1": 104.75, "x2": 79, "y2": 104.75, "role": "target", "side": 1},
                          {"x1": 19, "y1": 99.0, "x2": 79, "y2": 99.0, "role": "invalidation"}],
                "boxes": [],
                "labels": [{"x": 79, "y": 104.75, "yloc": "price", "text": "PDH ▲ 1.2 ATR · DS 40 [K2·L4]", "role": "targetLabel"},
                           {"x": 79, "y": 104.0, "yloc": "price", "text": "NEUTRAL", "role": "status"}],
                "polylines": [{"points": [{"index": 19, "price": 104.75}, {"index": 79, "price": 104.75}], "role": "path"}]}
    plots = {"Target ▲ price [L1]": rec["tgtUp"], "_p Hys-B": rec["vState"], "_p alert key": rec["alertKey"]}
    return {"records": rec, "plots": plots, "alerts": alerts, "drawings": drawings, "meta": {"sutr_version": "test"}}


def p_from(r, keyed=False):
    """A run_stress.mjs-shaped SUT-P result carrying the same values (alerts without keys unless keyed)."""
    rec = r["records"]
    plots = {"Target ▲ price [L1]": list(rec["tgtUp"]), "_p Hys-B": list(rec["vState"]), "_p dq": list(rec["dqCode"]),
             "_p new": list(rec["newMask"]), "_p alert key": [None if (isinstance(x, float) and math.isnan(x)) else x
                                                              for x in rec["alertKey"]]}
    al = []
    for a in r["alerts"]:
        b = {k: v for k, v in a.items() if keyed or k not in ("classes", "keys")}
        b["time"] = TIMES[a["bar"]]
        al.append(b)
    dr = {"lines": [dict(o, xloc="bi", id=k) for k, o in enumerate(r["drawings"]["lines"])],
          "boxes": [], "labels": [dict(o, xloc="bi", yloc="pr") for o in r["drawings"]["labels"]],
          "polylines": [{"id": 0, "points": [dict(p, time=None) for p in r["drawings"]["polylines"][0]["points"]]}]}
    for coll in dr.values():
        for o in coll:
            o.pop("role", None)
            o.pop("side", None)
    return {"id": "TEST", "full": {"ok": True, "times": list(TIMES), "plots": plots, "alerts": al, "drawings": dr}}


def sides(p, r, raw=None):
    P = PA.load_side(p, "SUT-P")
    R = PA.side_from_engine(r, "SUT-R", TIMES, htf=htf())
    RAW = PA.side_from_engine(raw, "RAW", TIMES, htf=htf()) if raw is not None else None
    return P, R, RAW


def row(rep, sid):
    return next(x for x in rep["series"] if x["id"] == sid)


class TestValues(unittest.TestCase):
    def test_same_rules(self):
        self.assertTrue(PA.same("float", 1e6, 1e6 + 1e-4))            # 1e-9 * 1e6 = 1e-3
        self.assertFalse(PA.same("float", 1e6, 1e6 + 2e-3))
        self.assertTrue(PA.same("float", 0.5, 0.5 + 9e-10))           # max(1, |x|) floor
        self.assertFalse(PA.same("float", 0.5, 0.5 + 2e-9))
        self.assertTrue(PA.same("float", None, NAN))                  # na == na
        self.assertFalse(PA.same("float", None, 0.0))
        self.assertTrue(PA.same("int", 3, 3.0))
        self.assertFalse(PA.same("int", 3, 3.0000001))                # exact kinds are exact
        self.assertTrue(PA.same("key", [9, 1, [1, 2]], (9, 1, (1, 2))))
        self.assertTrue(PA.same("float", "Inf", math.inf))

    def test_digits(self):
        code = 3 + 1 * 4 + 0 * 16 + 2 * 64            # price 3, volatility 1, chart 0, events 2
        self.assertEqual([PA.digit(code, 4, j) for j in range(6)], [3, 1, 0, 2, 0, 0])
        self.assertIsNone(PA.digit(None, 4, 0))
        self.assertEqual([PA.digit(16 + 8, 2, j) for j in range(6)], [0, 0, 0, 1, 1, 0])


class TestPlanted(unittest.TestCase):
    def setUp(self):
        self.r = r_run()
        self.p = p_from(self.r)

    def compare(self, p=None, r=None, **kw):
        P, R, RAW = sides(p or self.p, r or self.r, kw.pop("raw", None))
        return PA.compare_runs(P, R, kw.pop("m", None) or tmap(), raw=RAW, **kw)

    def test_identical_runs_pass(self):
        rep = self.compare()
        for x in rep["series"]:
            if x["verdict"] != PA.OOS:
                self.assertEqual(x["verdict"], PA.PASS if x["n_value"] else PA.NEX, x)
                self.assertEqual(x["share"], 1.0)
        self.assertEqual(rep["alerts"]["verdict"], PA.PASS)
        self.assertFalse(rep["alerts"]["keyed"])                    # SUT-P carries no keys -> (bar, message)
        self.assertEqual(rep["drawings"]["verdict"], PA.PASS)
        self.assertEqual(rep["drawings"]["r_out_of_list"], 2)       # invalidation line + status label
        self.assertEqual(rep["x_par"], PA.PASS)
        self.assertEqual(row(rep, "stopUp")["verdict"], PA.OOS)     # DEV-56: never compared, never counted

    def test_extra_layers_one_way(self):
        """DEV-101 (V-MAXOBJ): lines, boxes and labels of other layers are counted; all else stays as strict as before."""
        m = tmap()
        m["drawings"] = dict(m["drawings"], extra_layers=True)
        d = self.p["full"]["drawings"]
        d["lines"].append({"x1": 5, "y1": 101.0, "x2": 79, "y2": 101.0, "xloc": "bi"})
        d["labels"].append({"x": 79, "y": 101.0, "xloc": "bi", "yloc": "pr", "text": "Asia H [L1]"})
        self.assertEqual(self.compare()["drawings"]["verdict"], PA.FAIL)                      # without the flag: strict
        x = self.compare(m=m)["drawings"]
        self.assertEqual((x["verdict"], x["extra_layers_not_compared"], x["n_r_only"]), (PA.PASS, {"line": 1, "label": 1}, 0))
        for bad in ("polyline", "DOL", "other side", "scenario", "80% range", "missing", "moved"):
            q = json.loads(json.dumps(self.p))
            e = q["full"]["drawings"]
            if bad == "polyline":
                e["polylines"].append({"id": 9, "points": [{"index": 3, "price": 101.0}, {"index": 9, "price": 102.0}]})
            elif bad == "missing":
                e["lines"] = [o for o in e["lines"] if o["y1"] != 104.75]
            elif bad == "moved":
                next(o for o in e["lines"] if o["y1"] == 104.75)["x1"] += 1
            else:
                e["labels"].append({"x": 70, "y": 101.0, "xloc": "bi", "yloc": "pr", "text": bad + " x"})
            self.assertEqual(self.compare(p=q, m=m)["drawings"]["verdict"], PA.FAIL, bad)

    def test_flat_path_points(self):
        """R-164: the path as H + 1 points equals the path as its two ends; a bend, another end or another price does not."""
        ends = self.r["drawings"]["polylines"][0]["points"]
        self.r["drawings"]["polylines"][0]["points"] = [{"index": i, "price": 104.75} for i in range(19, 80)]
        self.assertEqual(self.compare()["drawings"]["verdict"], PA.PASS)
        for i, dy, cut in ((30, 0.25, 0), (0, 0.0, 1), (60, 0.25, 0)):
            pts = [{"index": k, "price": 104.75} for k in range(19 + cut, 80)]
            pts[i]["price"] += dy
            self.r["drawings"]["polylines"][0]["points"] = pts
            self.assertEqual(self.compare()["drawings"]["verdict"], PA.FAIL, (i, dy, cut))
        self.r["drawings"]["polylines"][0]["points"] = ends

    def test_int_one_bar(self):
        self.p["full"]["plots"]["_p Hys-B"][7] = 2
        rep = self.compare()
        x = row(rep, "vState")
        self.assertEqual((x["verdict"], x["ndiff"], x["first"], x["last"]), (PA.FAIL, 1, 7, 7))
        self.assertAlmostEqual(x["share"], (N - 1) / N)
        self.assertEqual(x["classes"], {"unclassified": 1})
        self.assertEqual(rep["x_par"], PA.FAIL)
        self.assertEqual(rep["modules"]["M09"]["verdict"], PA.FAIL)

    def test_float_beyond_tolerance(self):
        v = self.p["full"]["plots"]["Target ▲ price [L1]"]
        v[5] = v[5] * (1 + 2e-9)                                    # beyond 1e-9 relative
        v[6] = v[6] * (1 + 5e-10)                                   # inside
        x = row(self.compare(), "tgtUp")
        self.assertEqual((x["ndiff"], x["first"], x["last"]), (1, 5, 5))

    def test_na_mismatch(self):
        self.p["full"]["plots"]["Target ▲ price [L1]"][3] = None
        x = row(self.compare(), "tgtUp")
        self.assertEqual((x["ndiff"], x["first"]), (1, 3))
        self.assertEqual(x["sample"][0][1:3], [None, 100.75])

    def test_alert_message(self):
        self.p["full"]["alerts"][0]["message"] = "DOL target reached ▲ 101.25"
        a = self.compare()["alerts"]
        self.assertEqual((a["verdict"], a["n_p_only"], a["n_r_only"], a["first"], a["last"]), (PA.FAIL, 1, 1, 9, 9))
        self.assertEqual(a["n_common"], 1)

    def test_alerts_keyed_when_both_sides_carry_keys(self):
        p = p_from(self.r, keyed=True)
        p["full"]["alerts"][1]["keys"] = [[10, -1, 80031]]
        a = self.compare(p=p)["alerts"]
        self.assertTrue(a["keyed"])
        self.assertEqual((a["verdict"], a["first"]), (PA.FAIL, 14))

    def test_drawing_y(self):
        self.p["full"]["drawings"]["lines"][0]["y1"] = 104.5
        d = self.compare()["drawings"]
        self.assertEqual((d["verdict"], d["n_p_only"], d["n_r_only"]), (PA.FAIL, 1, 1))

    def test_class_c_raw_compare_resolves(self):
        """A one-bar vState difference that SUT-R's RAW_COMPARE re-run reproduces is class (c), and only (c) remains."""
        self.p["full"]["plots"]["_p Hys-B"][4] = 1
        raw = r_run()
        raw["records"]["vState"][4] = 1
        calls = []

        def raw_fn():
            calls.append(1)
            return PA.side_from_engine(raw, "RAW", TIMES, htf=htf())
        P, R, _ = sides(self.p, self.r)
        rep = PA.compare_runs(P, R, tmap(), raw_fn=raw_fn)
        x = row(rep, "vState")
        self.assertEqual(calls, [1])                                # called once, only because a residual exists
        self.assertEqual(x["classes"], {PA.C9: 1})
        self.assertEqual(x["verdict"], PA.PASS)
        self.assertEqual(rep["c_nine_digit_per_module"], {"M09": 1})
        self.assertEqual(rep["x_par"], PA.PASS)
        # without the raw re-run the same residual is unclassified
        self.assertEqual(row(self.compare(), "vState")["verdict"], PA.FAIL)

    def test_raw_not_called_without_residual(self):
        calls = []
        P, R, _ = sides(self.p, self.r)
        PA.compare_runs(P, R, tmap(), raw_fn=lambda: calls.append(1))
        self.assertEqual(calls, [])

    def test_class_c_alert_and_drawing(self):
        self.p["full"]["alerts"][0]["message"] = "DOL target reached ▲ 101.25"
        self.p["full"]["drawings"]["lines"][0]["y1"] = 104.5
        raw = r_run()
        raw["alerts"][0]["message"] = "DOL target reached ▲ 101.25"
        raw["drawings"]["lines"][0]["y1"] = 104.5
        rep = self.compare(raw=raw)
        self.assertEqual(rep["alerts"]["classes"], {PA.C9: 2})
        self.assertEqual(rep["drawings"]["classes"], {PA.C9: 2})
        self.assertEqual(rep["x_par"], PA.PASS)

    def test_title_map_miss(self):
        del self.p["full"]["plots"]["_p Hys-B"]
        rep = self.compare()
        x = row(rep, "vState")
        self.assertEqual((x["status"], x["verdict"]), ("title-map miss (SUT-P)", PA.NOT_RUN))
        self.assertNotEqual(rep["x_par"], PA.PASS)
        self.assertEqual(rep["x_par"], PA.INCOMPLETE)
        m = tmap()
        m["series"][1]["r"] = "noSuchField"
        self.assertEqual(row(self.compare(m=m), "vState")["status"], "title-map miss (SUT-R)")
        m = tmap()
        m["series"][1]["p"] = None
        self.assertEqual(row(self.compare(m=m), "vState")["status"], "no SUT-P title")

    def test_unmapped_plots_listed(self):
        self.p["full"]["plots"]["PARITY S10 flags [L4]"] = [0] * N
        self.assertIn("PARITY S10 flags [L4]", self.compare()["unmapped_p_plots"])

    def test_dq_unpacked_item12(self):
        self.p["full"]["plots"]["_p dq"][11] = 12 + 1 * 16                    # R is 12 (volatility 3); chart (j = 2) differs
        rep = self.compare()
        bad = [x["id"] for x in rep["series"] if x.get("ndiff")]
        self.assertEqual(bad, ["dqCode.chart"])
        self.assertEqual(row(rep, "dqCode.chart")["first"], 11)
        self.assertEqual(row(rep, "dqCode.volatility")["verdict"], PA.PASS)

    def test_newmask_unpacked(self):
        self.p["full"]["plots"]["_p new"][8] = 1 + 16
        rep = self.compare()
        self.assertEqual([x["id"] for x in rep["series"] if x.get("ndiff")], ["newMask.STF"])

    def test_sutr_dq_slot2_check(self):
        self.r["records"]["dqCode"] = [1 * 16] * N
        self.assertEqual(PA.sutr_self_checks(PA.side_from_engine(self.r, "R", TIMES))["dq_slot2_nonzero_bars"], N)

    def test_warmup_excludes_bars(self):
        self.p["full"]["plots"]["_p Hys-B"][2] = 2
        self.assertEqual(row(self.compare(warmup=3), "vState")["verdict"], PA.PASS)

    def test_sutp_bars_without_sutr_bar_not_pass(self):
        """§1.2 covers every SUT-P bar after the warm-up: a SUT-R run that stops early cannot give X-PAR PASS."""
        f = self.p["full"]
        f["times"] = f["times"] + [TIMES[-1] + 3600000 * k for k in (1, 2)]
        for t in f["plots"]:
            f["plots"][t] = f["plots"][t] + [f["plots"][t][-1]] * 2
        rep = self.compare()
        self.assertEqual(rep["bars"]["p_unmatched"], 2)
        self.assertEqual(rep["x_par"], PA.INCOMPLETE)

    def test_named_and_triage(self):
        self.p["full"]["plots"]["_p Hys-B"][7] = 2
        self.p["full"]["plots"]["Target ▲ price [L1]"][9] = 1.0
        res = PA.Residuals({"named": [{"series": "vState", "bars": [7], "register": "R-1", "note": "x"}],
                            "triage": [{"series": "tgt*", "bars": "all", "class": "b", "note": "ARCH §8.4"}]})
        rep = self.compare(res=res)
        self.assertEqual(row(rep, "vState")["classes"], {"c:R-1": 1})
        self.assertEqual(row(rep, "vState")["verdict"], PA.PASS)
        self.assertEqual(row(rep, "tgtUp")["classes"], {"b": 1})
        self.assertEqual(row(rep, "tgtUp")["verdict"], PA.FAIL)
        with self.assertRaises(PA.ParityError):
            PA.Residuals({"named": [{"series": "x", "register": "R-16"}]})
        with self.assertRaises(PA.ParityError):
            PA.Residuals({"triage": [{"series": "x", "class": "c", "note": "n"}]})
        with self.assertRaises(PA.ParityError):
            PA.Residuals({"triage": [{"series": "x", "class": "a"}]})            # a note citing ARCH is required


class TestDrawingRules(unittest.TestCase):
    def test_hidden_label_yloc_text_time(self):
        R = {"lines": [{"x1": 1, "y1": 10.0, "x2": 5, "y2": 10.0, "role": "target"}],
             "labels": [{"x": 3, "y": NAN, "yloc": "belowbar", "text": "x" * 100, "role": "targetLabel"}],
             "polylines": [{"points": [{"index": 1, "price": 10.0}], "role": "cone"}]}
        P = {"lines": [{"x1": TIMES[1], "y1": 10.0, "x2": TIMES[5], "y2": 10.0, "xloc": "bt"},
                       {"x1": 2, "y1": None, "x2": 4, "y2": None, "xloc": "bi"}],          # hidden pool object
             "labels": [{"x": 3, "y": 12.5, "yloc": "bl", "text": "x" * 80, "xloc": "bi"}],  # y not a price
             "polylines": [{"points": [{"index": 1, "price": 10.0 + 1e-12}]}, {"points": []}]}
        pk, _, ph = PA.norm_drawings(P, times=TIMES, roles_in=None)
        rk, rx, rh = PA.norm_drawings(R, times=TIMES, roles_in=["target", "targetLabel", "cone"])
        self.assertEqual((ph, rh, len(rx)), (2, 0, 0))
        self.assertEqual(PA._match(pk, rk), ([], []))

    def test_roles_out_dropped_both_sides(self):
        R = {"labels": [{"x": 3, "y": 1.0, "yloc": "price", "text": "▲ BUY", "role": "marker"}]}
        P = {"labels": [{"x": 3, "y": 1.0, "yloc": "pr", "text": "▲ BUY"}]}
        m = {"drawings": {"roles_in": ["target"]}}
        rep = PA.compare_drawings(PA.Side("P", 1, drawings=P), PA.Side("R", 1, drawings=R), m)
        self.assertEqual((rep["verdict"], rep["n_p_only"], rep["r_out_of_list"]), (PA.PASS, 0, 1))


class TestVPR7(unittest.TestCase):
    def mk(self, mutate=None, n_d=3):
        r = r_run()
        p = p_from(r)
        h = htf()
        p["full"]["plots"].update({"_p pdH": list(h["m13_pdH"]), "_p pdT": list(h["m13_pdT"]),
                                   "_p pdNew": list(h["m13_pdNew"])})
        if mutate:
            mutate(p["full"]["plots"])
        P, R, _ = sides(p, r)
        m = tmap()
        m["vp_r7"]["min_d_checks"] = n_d
        return PA.compare_vp_r7(P, R, m, PA.align(P, R))

    def test_d_checks_and_time1(self):
        v = self.mk(n_d=1)
        self.assertEqual((v["d_checks"], v["verdict"]), (1, PA.PASS))
        self.assertEqual(v["sutr_new_vs_time1_violations"], {"R4.D.new": 0})
        self.assertEqual(self.mk(n_d=275)["verdict"], PA.INCOMPLETE)     # too few D checks is never a pass

    def test_new_flag_not_from_time1(self):
        def bad(pl):
            pl["_p pdNew"][8] = 1                                         # first transition has an na neighbour
        v = self.mk(bad, n_d=1)
        self.assertEqual(v["sutp_new_vs_time1_violations"], {"R4.D.new": 1})
        self.assertEqual(v["verdict"], PA.FAIL)

    def test_value_mismatch(self):
        def bad(pl):
            pl["_p pdH"][17] = 102.75
        v = self.mk(bad, n_d=1)
        r = next(x for x in v["rows"] if x["id"] == "R4.D.high1")
        self.assertEqual((r["verdict"], r["first"]), (PA.FAIL, 17))

    def test_new_from_time1_helper(self):
        self.assertEqual(PA.new_from_time1([0, 0, 1, 0], [None, 1, 2, 2]), [])
        self.assertEqual(PA.new_from_time1([0, 1, 1, 0], [None, 1, 2, 2]), [1])


class TestVPC3(unittest.TestCase):
    def rep(self, ds, verdicts):
        return {"dataset": ds, "series": [{"id": i, "module": m, "vp_c3": True, "verdict": v} for i, m, v in verdicts]}

    def test_dataset_rule(self):
        reps = [self.rep(ds, [("tgtUp", "M17", PA.PASS), ("atr14", "M02", PA.PASS)]) for ds in ("NQ_1h", "ES_5m")]
        v = PA.vpc3(reps)
        self.assertEqual(v["outputs"]["atr14"]["verdict"], PA.PASS)           # >= 2 datasets
        self.assertEqual(v["outputs"]["tgtUp"]["verdict"], PA.INCOMPLETE)     # M17 needs every dataset
        reps += [self.rep(ds, [("tgtUp", "M17", PA.PASS)]) for ds in ("GC_1h", "BTC_1h")]
        self.assertEqual(PA.vpc3(reps)["outputs"]["tgtUp"]["verdict"], PA.PASS)
        reps.append(self.rep("GC_1h", [("atr14", "M02", PA.FAIL)]))
        self.assertEqual(PA.vpc3(reps)["verdict"], PA.FAIL)


class TestMapAndCli(unittest.TestCase):
    def test_real_map(self):
        m = PA.load_map()
        ids = [e["id"] for e in m["series"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(m["unpack"]["dq"]["names"], ["price", "volatility", "chart", "events", "volume", "feed"])
        compared = {e["module"] for e in m["series"] if e.get("scope", "IN") == "IN" and e.get("vp_c3")}
        for mod in ("M01", "M02", "M03", "M04", "M05", "M06", "M07", "M09", "M12", "M13", "M17", "M20", "M21", "M24"):
            self.assertIn(mod, compared)
        self.assertFalse({"M22", "M23"} & compared)                          # DEV-56
        for e in m["series"]:
            if e["module"] in ("M22", "M23"):
                self.assertTrue(e.get("scope", "").startswith("OUT OF SCOPE"))
        s11 = PA.load_map(overlay="S11")
        self.assertTrue(all(e.get("overlay") == "S11" for e in s11["series"]))
        self.assertEqual(row({"series": s11["series"]}, "dsUp")["p"], "Draw Score ▲ [K2·L4]")
        with self.assertRaises(PA.ParityError):
            PA.load_map(overlay="S99")
        with self.assertRaises(PA.ParityError):
            PA.load_map(p_titles={"noSuchId": "x"})
        self.assertEqual(row({"series": PA.load_map(p_titles={"nPool": "N pool [L1]"})["series"]}, "nPool")["p_fixed"], True)
        self.assertGreaterEqual(len(m["vp_r7"]["series"]), 30)
        self.assertEqual(m["vp_r7"]["min_d_checks"], 275)

    def test_stress_cli_without_sutp_results(self):
        os.makedirs(OUT, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=OUT) as d:
            os.makedirs(os.path.join(d, "results"))
            out = os.path.join(d, "plugins", "parity.json")
            rc = PA.main(["--results", os.path.join(d, "results"), "--out", out, "--dry-run"])
            self.assertEqual(rc, 3)
            j = jload(out)
            self.assertEqual(set(j["families"].values()), {PA.NOT_RUN})
            self.assertEqual(j["label"], PA.DRY_LABEL)
            self.assertTrue(os.path.isfile(os.path.join(d, "plugins", "parity.md")))

    def test_compare_cli_planted(self):
        os.makedirs(OUT, exist_ok=True)
        r = r_run()
        p = p_from(r)
        p["full"]["plots"]["_p Hys-B"][7] = 2
        r["ohlc"] = {"time": TIMES}
        with tempfile.TemporaryDirectory(dir=OUT) as d:
            fp, fr = os.path.join(d, "p.json"), os.path.join(d, "r.json")
            jdump(p, fp)
            jdump(r, fr, default=lambda x: None)
            mp = os.path.join(d, "map.json")
            jdump(MAP, mp)
            rc = PA.main(["compare", "--p", fp, "--r", fr, "--map", mp, "--out", os.path.join(d, "rep.json")])
            self.assertEqual(rc, 1)
            rep = jload(os.path.join(d, "rep.json"))["runs"][0]
            self.assertEqual(row(rep, "vState")["first"], 7)
            self.assertTrue(os.path.isfile(os.path.join(d, "rep.md")))

    def test_bad_input_exit_2(self):
        self.assertEqual(PA.main(["compare"]), 2)


def _sutr_available():
    try:
        PA._sutr()
        return True
    except Exception:  # noqa: BLE001
        return False


@unittest.skipUnless(_sutr_available(), "SUT-R not importable")
class TestSutrInProcess(unittest.TestCase):
    """One in-process SUT-R run on a 300-bar slice of the synthetic S01 scenario; SUT-P is played by SUT-R's own
    plots (a self-comparison of the plumbing, not a parity result)."""

    def test_self_comparison(self):
        man = os.path.normpath(os.path.join(P6, "..", "..", "validation", "stress", "out", "manifest.json"))
        if not os.path.isfile(man):
            self.skipTest("stress manifest absent")
        m = jload(man)
        sc = next(s for s in m["scenarios"] if s["id"].startswith("S01_"))
        self.assertEqual(str(sc.get("source")).lower(), "synthetic")
        candles = PA.load_candles(os.path.join(os.path.dirname(man), sc["files"]["json"]))[:300]
        R = PA.sutr_side(candles, sc)
        self.assertIn("m13_pdNew", R.htf)
        P = PA.Side("SUT-P (SUT-R plots)", R.n, times=R.times, plots=R.plots, alerts=[
            {k: v for k, v in a.items() if k not in ("classes", "keys")} for a in R.alerts], drawings=R.drawings)
        rep = PA.compare_runs(P, R, PA.load_map())
        compared = [x for x in rep["series"] if x.get("status") == "compared"]
        self.assertGreaterEqual(len(compared), 30)
        self.assertTrue(all(x["verdict"] == (PA.PASS if x["n_value"] else PA.NEX) for x in compared))
        self.assertEqual(rep["alerts"]["verdict"], PA.PASS)
        self.assertEqual(rep["drawings"]["verdict"], PA.PASS)
        self.assertEqual(sum(rep["vp_r7"]["sutr_new_vs_time1_violations"].values()), 0)
        self.assertNotEqual(rep["x_par"], PA.PASS)               # record-only outputs have no SUT-P title yet


if __name__ == "__main__":
    unittest.main()
