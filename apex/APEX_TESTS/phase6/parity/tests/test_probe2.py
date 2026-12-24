#!/usr/bin/env python3
"""DEV-89: the second probe reads only, its run is joined to the first run's only when they are the same run, and only the
seven rows of R-157 may read NOT APPLICABLE. The PineTS part runs one synthetic series (about a minute); needs node."""
import csv
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import parity as M  # noqa: E402

APEX = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
PINE, PROBE2 = os.path.join(APEX, "APEX_ULTIMATE.pine"), os.path.join(HERE, "..", "p2_probe.pine")
NODE = os.environ.get("NODE") or shutil.which("node") or "/opt/node22/bin/node"
READS = {"plot", "nz", "na", "f_sessBounds"} | {"str.split", "str.tonumber", "array.new", "int", "float"}      # may be called


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


class TestStatic(unittest.TestCase):
    def test_assigns_and_calls_nothing_of_the_script(self):
        src = "\n".join(ln.split("//")[0] if '"' not in ln.split("//")[0] or "plot(" not in ln else ln for ln in read(PROBE2).splitlines())
        code = re.sub(r'"[^"]*"', '""', src)
        names = set(re.findall(r"^\s*(?:var\s+)?(?:(?:bool|int|float|string|array<\w+>)\s+)?(\w+)\s*(?::=|=)(?!=)", code, re.M))
        known = set(re.findall(r"^(?:var\s+|varip\s+|const\s+)*(?:[\w<>]+\s+)?(\w+)\s*(?::=|=)(?!=)", read(PINE), re.M))
        self.assertTrue(names)
        self.assertEqual({n for n in names if n in known and not n.startswith("p2")} - {"a", "c", "i"}, set())
        for n in names - {"a", "c", "i"}:
            self.assertTrue(n.startswith("p2"), n)
        calls = {c for c in re.findall(r"([\w.]+)(?:<\w+>)?\(", code)}
        own = set(re.findall(r"^(f_p2\w+)\(", code, re.M))
        other = {c for c in calls - own - READS if not re.search(r"\.(get|size|push)$", c)} - {"if", "for", "and", "or", "not"}
        self.assertEqual(other, set())
        self.assertEqual({c for c in calls if c.endswith(".push")} - {"a.push", "p2A.push", "p2S.push", "p2K.push", "p2R.push", "p2F.push"}, set())
        for w in ("alert(", "label.", "line.", "box.", "table.", "strategy.", ".set(", ".clear(", ".remove("):
            self.assertNotIn(w, code)

    def test_titles_match_the_map(self):
        m = M.load_map(os.path.join(HERE, "..", "title_map_sutr.json"), None, None)
        c = M.read_json(os.path.join(APEX, "validation", "stress", "contracts", "apex.json"))
        t = M.probe_file_titles(PROBE2)
        self.assertTrue(M.coverage(m, c, probe2=t)["complete"])
        self.assertFalse(M.coverage(m, c, probe2=t[1:])["complete"])
        self.assertFalse(M.coverage(m, c, probe2=t + ["p2 other"])["complete"])

    def test_not_applicable_is_a_closed_list(self):
        m = M.load_map(os.path.join(HERE, "..", "title_map_sutr.json"), None, None)
        got = [e["id"] for e in m["series"] + m["vp_r7"]["series"] if e.get("not_applicable")]
        self.assertEqual(sorted(got), sorted(M.NOT_APPLICABLE))
        with self.assertRaises(M.ParityError):
            M.na_row({"id": "atr100", "kind": "float", "not_applicable": True})
        self.assertEqual(M.verdict_of([M.NAP]), M.NOT_RUN)                      # never a pass by itself
        self.assertEqual(M.verdict_of([M.PASS, M.NAP]), M.PASS)
        self.assertEqual(M.verdict_of([M.PASS, M.NAP, M.NOT_RUN]), M.INCOMPLETE)
        self.assertIn("2 NOT APPLICABLE", M.tally_text(M.tally([M.PASS, M.NAP, M.NAP])))


class TestJoin(unittest.TestCase):
    def sides(self):
        P = M.Side("P", 3, times=[1, 2, 3], plots={"x": [1.0, None, 3.0]}, alerts=[{"bar": 1}], drawings={"a": 1}, meta={"skip": 0})
        return P, M.Side("Q", 3, times=[1, 2, 3], plots={"x": [1.0, float("nan"), 3.0], "p2 y": [4, 5, 6]}, alerts=[{"bar": 1}], drawings={"a": 1}, meta={"skip": 0})

    def test_same_run_joins(self):
        P, Q = self.sides()
        M.add_probe2(P, Q)
        self.assertEqual((P.plots["p2 y"], P.meta["probe2_shared_plots"]), ([4, 5, 6], 1))

    def test_any_difference_is_refused(self):
        def edit(k):
            P, Q = self.sides()
            {"plot": lambda: Q.plots["x"].__setitem__(2, 3.0 + 1e-12), "na": lambda: Q.plots["x"].__setitem__(0, None), "alert": lambda: Q.alerts.clear(),
             "drawing": lambda: Q.drawings.update(a=2), "bars": lambda: Q.times.__setitem__(0, 0), "skip": lambda: Q.meta.update(skip=5),
             "extra": lambda: Q.plots.update(z=[1, 1, 1]), "none shared": lambda: Q.plots.pop("x"), "no p2": lambda: Q.plots.pop("p2 y")}[k]()
            return P, Q
        for k in ("plot", "na", "alert", "drawing", "bars", "skip", "extra", "none shared", "no p2"):
            with self.subTest(k), self.assertRaises(M.ParityError):
                M.add_probe2(*edit(k))


class TestValidLevel(unittest.TestCase):
    """R-158 (a): SUT-P's raw field read through SUT-P's state against SUT-R's output, na against na included."""
    E = {"id": "protH", "module": "M03", "kind": "float", "r": "protH", "p": "p2 protH", "valid_in": {"p": "p2 sStr", "r": "sStr", "state": -1}}

    def row(self, **edit):
        c = {"pv": [None, 100.0, 100.0, 101.25, 101.25, 101.25], "ps": [0, -1, -1, -1, 1, 1],
             "rv": [None, 100.0, 100.0, 101.25, None, None], "rs": [0, -1, -1, -1, 1, 1]}
        for k, (i, v) in edit.items():
            c[k][i] = v
        P = M.Side("P", 6, plots={"p2 protH": c["pv"], "p2 sStr": c["ps"]})
        R = M.Side("R", 6, records={"protH": c["rv"], "sStr": c["rs"]})
        r = M._series_row(P, R, self.E, None, [(i, i, i) for i in range(6)], None, M.Residuals(), {})
        return r["verdict"], r["ndiff"], r["ndiff_raw"]

    def test_a_level_kept_outside_its_state_is_no_output(self):
        self.assertEqual(self.row(), (M.PASS, 0, 2))                            # the raw count stays visible

    def test_controls_fail(self):
        for k, edit in {"one tick off": {"pv": (3, 101.5)}, "missing on SUT-P": {"pv": (2, None)}, "missing on SUT-R": {"rv": (2, None)},
                        "SUT-R level outside its state": {"rv": (4, 101.25)}, "SUT-P state changed": {"ps": (3, 1)}, "SUT-R state changed": {"rs": (3, 1)},
                        "SUT-P state na": {"ps": (3, None)}, "SUT-P valid too long": {"ps": (4, -1)}}.items():
            with self.subTest(k):
                self.assertEqual(self.row(**edit)[:2], (M.FAIL, 1))


class TestNotExercised(unittest.TestCase):
    """DEV-92: agreement without a value is no pass, and one pair with a value is enough over all pairs."""

    def row(self, p, r, kind="float"):
        e = {"id": "x", "module": "M03", "kind": kind, "r": "x", "p": "x"}
        n = len(p)
        return M._series_row(M.Side("P", n, plots={"x": p}), M.Side("R", n, records={"x": r}), e, None, [(k, k, k) for k in range(n)], None, M.Residuals(), {})["verdict"]

    def test_row(self):
        for p, r, want in (([None, None], [None, None], M.NEX), ([0, None], [0, None], M.NEX), ([None, 2.0], [None, 2.0], M.PASS), ([0, 1], [0, 1], M.PASS),
                           ([None, 0], [None, None], M.FAIL), ([None, 2.0], [None, None], M.FAIL)):
            self.assertEqual(self.row(p, r), want, (p, r))
        self.assertEqual(self.row([(), ()], [(), ()], "set"), M.NEX)

    def test_over_all_pairs(self):
        rep = lambda **v: {"dataset": v.pop("ds", None), "series": [{"id": k, "module": "M03", "vp_c3": True, "verdict": x} for k, x in v.items()]}       # noqa: E731
        a, b = rep(ds="NQ_1h", x=M.PASS, y=M.NEX), rep(ds="GC_1h", x=M.NEX, y=M.NEX)
        self.assertEqual(M.unexercised([a, b]), ["y"])
        self.assertEqual(M.unexercised([a, b, rep(y=M.PASS)]), [])
        v = M.vpc3([a, b])
        self.assertEqual((v["outputs"]["x"]["verdict"], v["outputs"]["y"]["verdict"], v["verdict"], v["not_exercised"]), (M.PASS, M.NEX, M.INCOMPLETE, ["y"]))
        self.assertEqual(M.vpc3([a, b], [rep(y=M.PASS)])["verdict"], M.PASS)     # a stress pair exercised it
        self.assertEqual(M.vpc3([a, b], [rep(y=M.FAIL)])["outputs"]["y"]["verdict"], M.FAIL)      # a difference on any pair fails the output
        self.assertEqual(M.verdict_of([M.PASS, M.FAIL, M.NEX]), M.FAIL)
        self.assertEqual((M.verdict_of([M.NEX]), M.verdict_of([M.PASS, M.NEX]), M.no_plain_pass(M.PASS, ["y"])), (M.NEX, M.PASS, M.INCOMPLETE))
        self.assertEqual(M.exit_code({"X-PAR": M.NEX}), 3)


class TestR159Controls(unittest.TestCase):
    """R-159's three values through the real map entries: equal columns pass, one planted bar fails."""
    MAP = M.load_map(os.path.join(HERE, "..", "title_map_sutr.json"), None, None)

    def series(self, i, p, r):
        e = next(x for x in self.MAP["series"] if x["id"] == i)
        n = len(p)
        x = M._series_row(M.Side("P", n, plots={e["p"]: p}), M.Side("R", n, records={e["r"]: r}), e, None, [(k, k, k) for k in range(n)], None, M.Residuals(), self.MAP)
        return x["verdict"], x["ndiff"]

    def r7(self, i, p, r):
        e = next(x for x in self.MAP["vp_r7"]["series"] if x["id"] == i)
        R = M.Side("R", len(p))
        R.htf = {e["r"]: r}
        out = M.compare_vp_r7(M.Side("P", len(p), plots={e["p"]: p}), R, {"vp_r7": {"series": [e]}}, [(k, k, k) for k in range(len(p))])
        return out["rows"][0]["verdict"], out["rows"][0]["ndiff"]

    def test_wt0_one_bar_off(self):
        t, h = 1770195600000, 3600000
        for i in ("Tu.wT0", "Td.wT0", "Cu.wT0", "Cd.wT0", "Ku.wT0", "Kd.wT0", "dolT.wT0"):
            self.assertEqual(self.series(i, [t, t, None], [t, t, None]), (M.PASS, 0), i)
            self.assertEqual(self.series(i, [t, t + h, None], [t, t, None]), (M.FAIL, 1), i)
            self.assertEqual(self.series(i, [t, t, None], [t, None, None]), (M.FAIL, 1), i)

    def test_flag_flipped_on_an_equal_print(self):
        # pivot high 100; the row highs after it are 99, 100 (equal: still unswept), 100.25 (swept)
        keep = [int(max([99.0, 100.0, 100.25][:k + 1]) <= 100.0) for k in range(3)]
        flip = [int(max([99.0, 100.0, 100.25][:k + 1]) < 100.0) for k in range(3)]
        for i in ("R1.H.hV", "R1.H.lV", "R2.S.hV", "R2.S.lV"):
            self.assertEqual(self.r7(i, keep, keep), (M.PASS, 0), i)
            self.assertEqual(self.r7(i, flip, keep), (M.FAIL, 1), i)

    def test_dinc_in_a_state_that_is_not_live(self):
        d, st = [1.5, 1.25, 0.5, 0.75], [4, 5, 7, 11]
        want = [x if s in (4, 5, 6, 11) else None for x, s in zip(d, st)]
        for i in ("dIncUp", "dIncDn"):
            self.assertEqual(self.series(i, want, want), (M.PASS, 0), i)
            self.assertEqual(self.series(i, d, want), (M.FAIL, 1), i)


class TestNames(unittest.TestCase):
    """The cone's states are compared by ARCH's names, through one code table per side."""
    IDS = {"coneStatus": "status", "coneCode.style": "style", "coneCode.text": "text", "coneCode.cap": "cap", "coneCode.stRaw": "status", "m20StRaw": "status"}

    def verdict(self, tmap, e, codes):
        div = (e.get("digits") or [1])[0]
        x = M._series_row(M.Side("P", len(codes), plots={e["p"]: [c * div for c in codes]}), M.Side("R", len(codes), records={e["r"]: list(codes)}), e,
                          ("P", *e["digits"]) if e.get("digits") else None, [(k, k, k) for k in range(len(codes))], None, M.Residuals(), tmap)
        return x["verdict"], x["ndiff"]

    def test_tables_follow_their_sources(self):
        t = TestR159Controls.MAP["code_names"]
        c = {k: int(v) for k, v in re.findall(r"^const int\s+(C(?:S|STY|AP)_\w+)\s*=\s*(\d+)", read(PINE), re.M)}
        name = {"CS_NONE": "NONE", "CS_U0": "U0", "CS_PROV": "PROVISIONAL", "CS_NORMAL": "NORMAL"}
        self.assertEqual(t["status"]["p"], {str(c[k]): v for k, v in name.items()})
        self.assertEqual(t["style"]["p"], {str(c["CSTY_NONE"]): "none", str(c["CSTY_SOLID"]): "solid", str(c["CSTY_DASH"]): "dashed"})
        self.assertEqual(t["cap"]["p"], {str(c["CAP_NONE"]): "none", str(c["CAP_15_30"]): "15m-30m", str(c["CAP_CME"]): "CME"})
        sys.path.insert(0, os.path.join(HERE, "..", "..", "ref"))
        from sutr_types import ConeStatus
        self.assertEqual(t["status"]["r"], {str(int(x)): x.name for x in ConeStatus})

    def test_two_names_swapped_fail(self):
        base = TestR159Controls.MAP
        for i, k in self.IDS.items():
            e = next(x for x in base["series"] if x["id"] == i)
            codes = sorted(map(int, base["code_names"][k]["p"]))
            self.assertEqual(self.verdict(base, e, codes), (M.PASS, 0), i)
            r = dict(base["code_names"][k]["r"])
            r["0"], r["1"] = r["1"], r["0"]
            bad = dict(base, code_names=dict(base["code_names"], **{k: dict(base["code_names"][k], r=r)}))
            self.assertEqual(self.verdict(bad, e, codes), (M.FAIL, 2), i)
            self.assertEqual(self.verdict(base, e, codes + [9])[0], M.FAIL, i)       # a code without a name on either side is no match

    def test_discard_total(self):
        e = next(x for x in TestR159Controls.MAP["series"] if x["id"] == "calDisc")
        run = lambda p, r: M._series_row(M.Side("P", 2, plots={e["p"]: p}), M.Side("R", 2, records={e["r"]: r}), e, None, [(0, 0, 0), (1, 1, 1)], None, M.Residuals(), {})["verdict"]      # noqa: E731
        self.assertEqual(run([3, 2003], [3, 5]), M.PASS)
        self.assertEqual(run([3, 2003], [3, 6]), M.FAIL)


class TestCodesAndKeys(unittest.TestCase):
    """The session numbers and the packed near-set keys are rewritten one to one; a wrong member still differs."""
    SL = {"t": "s.{k}.{f}", "f": ["id", "H"], "k": 2, "n": "n", "codes": {"f": "id", "to": {"1": 3, "2": 4}}}

    def test_session_codes(self):
        P = M.Side("P", 2, plots={"n": [2, 1], "s.0.id": [1, 7], "s.0.H": [10.0, 9.0], "s.1.id": [2, None], "s.1.H": [11.0, None]})
        col, _ = M.p_column(P, {"p_slots": self.SL})
        self.assertTrue(M.same("set", col[0], ((4, 11.0), (3, 10.0))))
        self.assertFalse(M.same("set", col[0], ((4, 10.0), (3, 11.0))))
        self.assertEqual(col[1], ((-1, 9.0),))                                  # an unknown number equals no code of ARCH

    def test_near_keys(self):
        a, b = (0, 78845, 1770163200000), (3, 79002, 1769461200000)
        got = M._derive(["nkeys"], {"nk": [(a, b), None, ()]}, {"r": "nk"}, {}, 3)
        self.assertEqual(got[1:], [M.OVERFLOW, ()])
        self.assertTrue(M.same("set", (M.cal_key(*b), M.cal_key(*a)), got[0]))
        self.assertFalse(M.same("set", (M.cal_key(*b), M.cal_key(0, 78846, a[2])), got[0]))


@unittest.skipUnless(os.path.isfile(NODE), "node not found: the read-only proof was NOT run")
class TestReadOnly(unittest.TestCase):
    def test_every_output_is_identical_with_and_without_it(self):
        with tempfile.TemporaryDirectory() as d:
            rng, c, t = random.Random(89), 20000.0, 1_700_000_000
            with open(os.path.join(d, "s.csv"), "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["time", "open", "high", "low", "close", "volume"])
                for i in range(620):
                    o, c = c, c + 0.25 * rng.randint(-120, 120)
                    w.writerow([t + 3600 * i, o, max(o, c) + 0.25 * rng.randint(0, 60), min(o, c) - 0.25 * rng.randint(0, 60), c, rng.randint(1, 900)])
            out = []
            for extra in ([], ["--append", PROBE2]):
                js = os.path.join(d, f"{len(out)}.json")
                subprocess.run([NODE, "run_pinets.mjs", "--script", PINE, "--data", os.path.join(d, "s.csv"), "--tf", "60", "--symbol", "NQ", "--drawings",
                                "--colors", "--alert-mode", "all", "--quiet", "--out", js] + extra, cwd=os.path.join(APEX, "validation", "pine"), check=True, timeout=600)
                out.append(M.read_json(js))
        a, b = out
        self.assertEqual({k: v for k, v in b["plots"].items() if not k.startswith("p2 ")}, a["plots"])
        self.assertEqual({k: v for k, v in b["colors"].items() if not k.startswith("p2 ")}, a["colors"])
        self.assertTrue(a["alerts"] and a["drawings"])
        for k in ("times", "offsets", "alerts", "warnings", "drawings"):
            self.assertEqual({t: v for t, v in b[k].items() if not t.startswith("p2 ")} if isinstance(b[k], dict) else b[k], a[k], k)
        self.assertEqual(len(b["plots"]) - len(a["plots"]), len(M.probe_file_titles(PROBE2)))


if __name__ == "__main__":
    unittest.main()
