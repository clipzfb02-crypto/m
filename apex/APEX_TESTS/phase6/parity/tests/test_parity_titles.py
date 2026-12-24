#!/usr/bin/env python3
"""Unit tests of parity.py's title coverage, probe layout and R-148 hold rows (stdlib unittest; synthetic values only).

    $PY -I apex/APEX_TESTS/phase6/parity/tests/test_parity_titles.py -v

The SUT-P side is written by this file's own encoder of the probe layout (hid, q, coneCode, nHPack, covPack, flags and
the slot families), from hand-made level objects; parity.py's derivations are never used to build it. Each test then
plants one fault and names the row that must see it.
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
OUT = os.path.join(P6, "out")
PROBE = os.path.join(P6, "..", "phase5", "probes", "S20_t5_probe.pine")
sys.dont_write_bytecode = True
sys.path.insert(0, PARITY)
import parity as PA  # noqa: E402

N = 12
T0 = 1767571200000
TIMES = [T0 + 300000 * i for i in range(N)]
ENG = [0, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1]                      # bars 0, 1 and 7 are not engine bars
TICK = 0.25
# Fields SUT-R exports for the parity rows only (DEV-90; `sutr_engine.PARITY_FIELDS`). world() is a run without them, so their
# rows must read NOT RUN here; test_probe2.py compares them on a real pair of runs.
LATER = {"coneStyle", "coneText", "coneCap", "coneStatusRaw", "calDisc", "qReg", "m03rc", "r7From", "r7k", "ringN", "apprUp", "apprDn", "pCUp", "pCDn", "dIncUp",
         "dIncDn", "nkUp", "nkDn", "decPx", "dolTWT0", "dolTConfT"} | {f"{x}{s}{f}" for x in "TCK" for s in "ud" for f in ("WT0", "Ce", "ConfT")}


def contract():
    with open(PA.CONTRACT_PATH, encoding="utf-8") as fh:
        return json.load(fh)


class L:
    """One level as both sides describe it."""

    def __init__(self, kind, keytk, side, price, st=4, src=1, form=T0 - 3600000):
        self.kind, self.keytk, self.side, self.price, self.st, self.src, self.form = kind, keytk, side, price, st, src, form

    def hid(self):                                              # the probe's f_calKey
        return (self.keytk * 16 + self.kind) * 40000000 + self.form // 60000

    def q(self):                                                # the probe's f_t5sq
        return ((self.src * 16 + self.kind) * 64 + self.st) * 1000000000 + int(self.price / TICK + 0.5)

    def sel(self):                                              # SUT-R's selection tuple
        return (self.kind, self.keytk, self.form, self.form - 60000, self.st, self.price, self.src)

    def near(self):
        return (self.src, self.kind, self.st, self.price)


UP, DN = L(1, 80049, 1, 20012.25), L(2, 79990, -1, 19997.5, st=5, src=3)
UP2, DN2 = L(6, 80100, 1, 20025.0, src=4), L(5, 79900, -1, 19975.0)
DEC = [(1, 80049, T0 - 7200000, 1, 12.5, 9.75), (6, 80100, T0 - 3600000, 3, 27.25, 9.75)]


def world():
    """(SUT-P plots under the contract's titles, SUT-R records); equal by construction wherever both export a value."""
    p, r = {}, {}

    def both(rn, titles, col, mask=False):
        r[rn] = list(col)
        for t in titles:
            p[t] = [v if (not mask or ENG[i]) else None for i, v in enumerate(col)]

    ramp = [10.0 + 0.125 * i for i in range(N)]
    both("engine", ["t5 engine", "engine", "t5 parkRan"], ENG)
    both("mintick", ["t5 mintick"], [TICK] * N)
    for k, name in enumerate(("atr14", "atr200", "atrE")):
        both(name, ["t5 " + name, name], [x + k for x in ramp])
    both("hH", ["t5 m20 H"], [60] * N)
    p["t5 m20 WG"], p["t5 m20 S"], p["t5 m20 Ncov"] = [1980] * N, [5] * N, [300] * N
    p["t5 ruleset"] = [93] * N
    p["t5 unit"], p["t5 rankViol"] = [0 if e else None for e in ENG], [0 if e else None for e in ENG]
    singles = {"calW": "CAL_W", "calWblk": "CAL_WBLK", "mHg": "m20 M_Hg", "fqs": "m20 FQS", "q10Ring": "m20 q10H", "q50Ring": "m20 q50H",
               "q90Ring": "m20 q90H", "emH": "m20 EM_H", "calN": "s12 n", "calK": "s12 k", "calS": "s12 S", "calV": "s12 V",
               "calG": "s12 G", "calDeff": "s12 deff", "nBlk": "s12 nBlk", "pDispUp": "pDispUp", "pDispDn": "pDispDn",
               "nPool": "nPool", "vState": "vState", "terc": "terc", "leadSide": "leadSide", "r67ChUp": "chUp", "r67ChDn": "chDn"}
    for j, (rn, t) in enumerate(singles.items()):
        both(rn, ["t5 " + t], [(i + j) % 2 for i in range(N)])
    both("dqCode", ["t5 dqCode"], [3 + 2 * 64 + 1 * 1024] * N)
    both("newMask", ["t5 newMask"], [1 + 32 * (i % 2) for i in range(N)])
    both("gateBits", ["t5 gateBits"], [5] * N)
    for g in range(3):
        both(f"nH{g}", [f"t5 m20 nH{g}"], [100 * g + i for i in range(N)])
    p["t5 m20 nHPack"] = [i + (100 + i) * 10 ** 4 + (200 + i) * 10 ** 8 for i in range(N)]
    for j, (rn, t) in enumerate((("covN", "nCov"), ("covIn", "nIn"), ("covBelow", "nBel"), ("covAbove", "nAbv"))):
        both(rn, ["t5 m20 " + t], [7 - j] * N)
    p["t5 m20 covPack"] = [7 + 6 * 10 ** 3 + 5 * 10 ** 6 + 4 * 10 ** 9] * N
    both("coneStatus", ["t5 m20 st"], [2] * N)
    p["t5 m20 coneCode"] = [2 + 10 * 1 + 100 * 3 + 1000 * 1 + 10000 * 4] * N
    both("warm", [], [int(i > 5) for i in range(N)])
    both("priorCell", [], [int(i > 3) for i in range(N)])
    p["t5 flags"] = [(r["leadSide"][i] + 1) + 3 * 1 + 6 * 0 + 12 * r["priorCell"][i] + 24 * r["warm"][i] if ENG[i] else None
                     for i in range(N)]
    both("confirmed", ["_p confirmed"], [1] * N)                # DEV-78: the hook step's own plot
    for rn, own, probes, masked in (("k4On", "K4 gate on [—]", ["t5 k4On"], []),
                                    ("dolSide", "DOL side −1/0/+1 [K2·L4]", [], []),
                                    ("rangeQ10", "Range q10 at H [L2]", [], []), ("rangeQ90", "Range q90 at H [L2]", [], []),
                                    ("covHat", "Range coverage [R]", [], []), ("volPct", "Vol percentile [L2]", [], [])):
        both(rn, [own] + probes, [i % 2 for i in range(N)])
    for sd, ar, s, lv, lv2, w in (("Up", "▲", "u", UP, UP2, 1), ("Dn", "▼", "d", DN, DN2, -1)):
        both("tgt" + sd, [f"Target {ar} price [L1]"], [lv.price] * N)
        both("d" + sd, [f"Dist {ar} ATR [L2]", "t5 d" + sd], ramp)
        both("ds" + sd, [f"Draw Score {ar} [K2·L4]"], [40 + i for i in range(N)])
        both("reach" + sd, [f"Reach {ar} H [K4·L4, na until calibrated]", "t5 reach" + sd], [None] * N)
        both("pPrior" + sd, ["t5 p" + sd], [0.5 + 0.01 * i for i in range(N)])
        p["t5 s10 p" + sd] = [v if ENG[i] else None for i, v in enumerate(r["pPrior" + sd])]
        both("etaStar" + sd, ["t5 etaStar" + sd, "etaStar" + sd], [0.1 * i if ENG[i] else None for i in range(N)])
        both("eta50" + sd, ["t5 eta50" + sd, "eta50" + sd], [20 + i for i in range(N)], mask=True)
        both("tgtChgWhy" + sd, ["t5 why" + sd], [0] * N, mask=True)
        r["tgtKind" + sd], r["tgtKey0" + sd], r["tgtFormT" + sd] = [lv.kind] * N, [lv.keytk] * N, [lv.form] * N
        # T exists from bar 2; the kept target K is absent (na) on even bars
        for X, on in (("T", [i >= 2 for i in range(N)]), ("C", [True] * N), ("K", [i % 2 == 1 for i in range(N)])):
            o = lv2 if X == "C" else lv
            on = [True] * N if X == "T" else on
            r[f"r67{X}{sd}"] = [o.sel() if a else None for a in on]
            for f, v in zip(("kind", "keyTk", "formT", "wS", "state", "price", "src"), o.sel()):
                p[f"r67{X}{sd}.{f}"] = [v if a else None for a in on]
            for f, v in (("kind", o.kind), ("keyTk", o.keytk), ("formT", o.form), ("st", o.st), ("price", o.price),
                         ("src", o.src), ("side", w), ("hid", o.hid()), ("q", o.q())):
                p[f"t5 {X}{s} {f}"] = [v if a else None for a in on]
        p["t5 kT" + sd] = [lv.hid() if e else None for e in ENG]
        p["t5 kC" + sd] = [lv2.hid() if e else None for e in ENG]
        # near sets: two members, pool order differs from SUT-R's sorted order; bar 9 has 33 (overflow)
        r["r67Near" + sd] = [tuple(sorted([lv.near()] * 16 + [lv2.near()] * 17)) if i == 9 else tuple(sorted((lv.near(), lv2.near()))) for i in range(N)]
        n = [33 if i == 9 else 2 for i in range(N)]
        both("r67NearN" + sd, [f"r67NearN{sd}", "t5 ns" + sd], n)
        both("r67NearOvf" + sd, [f"r67NearOvf{sd}"], [int(x > 32) for x in n])
        mem = [lv2, lv]
        for k in range(32):
            for j, f in enumerate(("src", "kind", "state", "price")):
                p[f"r67Near{sd}.{k}.{f}"] = [(mem[k % 2].near()[j] if k < min(x, 32) else None) for x in n]
            p[f"t5 nq{sd[0]}{k}"] = [(mem[k % 2].q() if k < min(x, 32) else None) for x in n]
    p["t5 nsN"] = [a + b for a, b in zip(r["r67NearNUp"], r["r67NearNDn"])]
    # decisions: two on bar 4, none elsewhere
    r["r67Dec"] = [tuple(DEC) if i == 4 else () for i in range(N)]
    both("r67DecN", ["t5 rN", "r67DecN"], [2 if i == 4 else 0 for i in range(N)])
    both("r67DecOvf", ["r67DecOvf"], [0] * N)
    both("r67ReRan", ["t5 regRan", "r67ReRan"], [int(i == 4) for i in range(N)])
    both("r67EjRan", ["t5 ejRan", "r67EjRan"], ENG)
    for k in range(32):
        d = DEC[k] if k < 2 else None
        for j, f in enumerate(("kind", "keyTk", "formT", "rule", "q", "u")):
            p[f"r67Dec.{k}.{f}"] = [d[j] if (d and i == 4) else None for i in range(N)]
        lv = L(d[0], d[1], 1, 0.0, form=d[2]) if d else None
        for f, v in (("rule", d and d[3]), ("hid", d and lv.hid()), ("raw", d and d[4]), ("unit", d and d[5])):
            p[f"t5 r{k} {f}"] = [v if (d and i == 4) else None for i in range(N)]
    # R-148 hold: the shown target is UP to bar 5, then DN; previous target as the probe carries it (previous bar's)
    T = [None, None] + [UP] * 4 + [DN] * 6
    prev = [None] + T[:-1]
    hold = {"czSide": ("czSide", lambda i: T[i].side if T[i] else 0), "hCh": ("hCh", lambda i: int(i == 5)),
            "dolWhy": ("dolWhy", lambda i: int(i in (2, 6))), "dolTKeyTk": ("T keyTk", lambda i: T[i] and T[i].keytk),
            "dolTKind": ("T kind", lambda i: T[i] and T[i].kind), "dolTFormT": ("T formT", lambda i: T[i] and T[i].form),
            "dolTSrc": ("T src", lambda i: T[i] and T[i].src), "dolTSide": ("T side", lambda i: T[i] and T[i].side),
            "dolTSt": ("T st", lambda i: T[i] and T[i].st), "dolTPrice": ("T price", lambda i: T[i] and T[i].price),
            "dolTCe": ("T ce", lambda i: T[i] and T[i].price), "dolTPPrior": ("T pPrior", lambda i: T[i] and 0.7),
            "dolTDAtr": ("T dAtr", lambda i: T[i] and 1.5), "rivSide": ("rivSide", lambda i: -1 if i == 5 else 0),
            "rivKeyTk": ("riv keyTk", lambda i: DN.keytk if i == 5 else None), "rivKind": ("riv kind", lambda i: DN.kind if i == 5 else None),
            "rivFormT": ("riv formT", lambda i: DN.form if i == 5 else None), "rivP": ("rivP", lambda i: 0.95 if i == 5 else None),
            "hStartB": ("hStartB", lambda i: None if i < 2 else 2 if i < 6 else 6), "dolP1": ("dolP1", lambda i: T[i] and 0.7),
            "dolPvPPrior": ("Pv pPrior", lambda i: prev[i] and 0.7), "dolPvDAtr": ("Pv dAtr", lambda i: prev[i] and 1.5),
            "cPPPrior": ("cP pPrior", lambda i: 0.7), "cPDAtr": ("cP dAtr", lambda i: 1.5),
            "cMPPrior": ("cM pPrior", lambda i: 0.8), "cMDAtr": ("cM dAtr", lambda i: 1.25)}
    for rn, (t, f) in hold.items():
        both(rn, ["t5 " + t], [f(i) for i in range(N)])
    p["t5 T hid"], p["t5 T q"] = [t and t.hid() for t in T], [t and t.q() for t in T]
    p["t5 Pv hid"], p["t5 cP hid"], p["t5 cM hid"] = ([t and t.hid() for t in prev],
                                                       [None] * 2 + [UP.hid()] * 10, [None] * 2 + [DN.hid()] * 10)

    def key(o):
        return None if o is None else (o.kind, o.keytk, o.form)
    snap, last = [], None
    for i in range(N):                                          # one tuple per engine bar, kept in between (SUT-R)
        if ENG[i]:
            last = (key(prev[i]), 1, 1.5, 0.7, None, 0, 0, i, (key(UP), 1.5, 0.7, 0.0, 0.0), (key(DN), 1.25, 0.8, 0.0, 0.0))
        snap.append(last)
    r["hold"] = snap
    # what SUT-R does not export: any value will do on SUT-P's side
    for t in PA.contract_titles(contract()):
        p.setdefault(t, [None if t.startswith(("t5 nk", "t5 r")) else 1] * N)
    for sd, a, b in (("U", UP2, UP), ("D", DN2, DN)):
        for k in range(32):
            p[f"t5 nk{sd}{k}"] = [((a, b)[k % 2].hid() if k < (32 if i == 9 else 2) else None) for i in range(N)]
    for k in range(2):
        p[f"t5 r{k} px"] = [20000.0 if i == 4 else None for i in range(N)]
    return p, r


def sides(p, r):
    return PA.Side("SUT-P", N, times=TIMES, plots=p), PA.Side("SUT-R", N, times=TIMES, records=r)


def row(rep, sid):
    return next(x for x in rep["series"] if x["id"] == sid)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map, cls.contract = PA.load_map(), contract()
        cls.p0, cls.r0 = world()

    def setUp(self):
        self.p, self.r = copy.deepcopy(self.p0), copy.deepcopy(self.r0)

    def compare(self, tmap=None, **kw):
        P, R = sides(self.p, self.r)
        return PA.compare_runs(P, R, tmap or self.map, contract=kw.pop("contract", self.contract), **kw)

    def fails(self, rep):
        return sorted(x["id"] for x in rep["series"] if x["verdict"] == PA.FAIL)


class TestLayout(Base):
    def test_every_mapped_row_agrees(self):
        rep = self.compare()
        self.assertEqual(self.fails(rep), [])
        self.assertEqual((rep["unmapped_p_plots"], rep["contract_unmapped"], rep["contract_missing_in_run"]), ([], [], []))
        by = {}
        for x in rep["series"]:
            by.setdefault(x["status"], []).append(x["id"])
        self.assertGreater(len(by["compared"]), 230)
        self.assertNotIn(PA.HOLD_PENDING, by)
        p2 = {e["id"] for e in self.map["series"] if e.get("p_src")}           # DEV-89: their titles are the second run's
        self.assertFalse([i for i in by.get("title-map miss (SUT-P)", []) if i not in p2])
        for e in self.map["series"]:                            # the only rows not compared are the declared gaps
            if e.get("p") and not e.get("p_src") and e.get("scope", "IN") == "IN" and e["r"] and e["r"] not in LATER and not (e.get("r_title") or "").startswith("_p"):
                st = [x["status"] for x in rep["series"] if x["id"].split(".")[0] == e["id"].split(".")[0]]
                self.assertIn("compared", st, e["id"])
        self.assertNotEqual(rep["x_par"], PA.PASS)              # outputs SUT-R does not export stay NOT RUN

    def plant(self, title, bar, value, want):
        self.p[title][bar] = value
        rep = self.compare()
        self.assertEqual(self.fails(rep), sorted(want), title)
        x = row(rep, want[0])
        self.assertEqual((x["ndiff"], x["first"]), (1, bar))
        self.assertEqual(rep["x_par"], PA.FAIL)

    def test_each_hold_field_is_compared(self):
        """R-148 / DEV-73: one wrong bar of any hold field fails its own row and X-PAR."""
        for e in [e for e in self.map["series"] if e.get("hold")]:
            with self.subTest(title=e["p"]):
                self.setUp()
                v = self.p[e["p"]][8]
                self.plant(e["p"], 8, 1.0 if v is None else v + 1, [e["id"]])

    def test_packed_keys_and_codes(self):
        b = 6
        for t, delta, want in (("t5 Tu hid", 1, ["Tu.hid"]), ("t5 Cd q", 1, ["Cd.q"]), ("t5 Tu q", 10 ** 9, ["Tu.q"]),
                               ("t5 m20 nHPack", 10 ** 8, ["nHPack"]), ("t5 m20 covPack", 1000, ["covPack"]),
                               ("t5 m20 coneCode", 1, ["coneCode.st"]), ("t5 flags", 24, ["flags.warm"]),
                               ("t5 flags", -12, ["flags.cellRes"]), ("t5 kTUp", 1, ["kTUp"]), ("t5 m20 WG", 1, ["WG"]),
                               ("t5 m20 S", 1, ["Scov"]), ("t5 m20 Ncov", 1, ["Ncov"]), ("t5 ruleset", -1, ["ruleset"]),
                               ("t5 rankViol", 1, ["rankViol"]), ("t5 unit", 1, ["unit"]), ("t5 Td side", 2, ["Td.side"]),
                               ("r67CUp.wS", 1, ["r67CUp.wS"]), ("t5 nsN", 1, ["nsN"]), ("t5 dqCode", 16, ["dqCode.chart"]),
                               ("t5 atr14", 1e-6, ["atr14"]), ("atr14", 1e-6, ["r96.atr14"])):
            with self.subTest(title=t):
                self.setUp()
                self.p[t][b] += 0
                self.plant(t, b, self.p[t][b] + delta, want)

    def test_unread_digits_are_not_run_not_pass(self):
        rep = self.compare()
        for i in ("coneCode.style", "coneCode.text", "coneCode.cap", "coneCode.stRaw", "flags.apprUp", "flags.apprDn", "Tu.wT0",
                  "nkUp", "t5DecPx", "m03rc", "qReg", "r7From", "calDisc", "ringN"):
            self.assertEqual((row(rep, i)["verdict"], row(rep, i)["status"]), (PA.NOT_RUN, "title-map miss (SUT-R)"), i)

    def test_engine_mask(self):
        """Off the engine bars SUT-P must be na: a value there is a difference, SUT-R's kept value is not."""
        self.assertIsNotNone(self.r["eta50Up"][7])
        self.plant("t5 eta50Up", 7, 27, ["eta50Up"])

    def test_previous_target_off_the_engine(self):
        self.assertEqual(self.p["t5 Pv hid"][6], UP.hid())      # the change bar shows the old target
        self.assertEqual(self.p["t5 Pv hid"][7], DN.hid())      # bar 7 is not an engine bar
        self.plant("t5 Pv hid", 7, UP.hid(), ["dolPv.hid"])


    def test_an_ended_target_has_no_prior(self):
        """H-10: on the bar where the target of t-1 was reached or removed SUT-P still prints its last prior and
        distance and SUT-R has none. That, and only that, is read as na."""
        ids = ["dolPvDAtr", "dolPvPPrior"]
        for i in ids:
            self.r[i][6] = None
        self.assertNotEqual(self.p["t5 T hid"][6], self.p["t5 Pv hid"][6])
        for why, want in ((2, []), (3, []), (4, ids), (5, ids), (0, ids)):      # left the band / outranked: still in the pool
            self.p["t5 dolWhy"][6] = self.r["dolWhy"][6] = why
            rep = self.compare()
            self.assertEqual(sorted(set(self.fails(rep)) & set(ids)), want, why)
            self.assertEqual(row(rep, ids[0])["ended_bars"], 0 if want else 1)
        self.p["t5 dolWhy"][6] = self.r["dolWhy"][6] = 2
        self.r["dolPvPPrior"][6] = 0.7                                         # SUT-R has a value: it is compared
        self.p["t5 Pv pPrior"][6] = 0.8
        self.assertIn("dolPvPPrior", self.fails(self.compare()))
        self.r["dolPvPPrior"][6] = None
        keep, self.p["t5 T hid"][6] = self.p["t5 T hid"][6], self.p["t5 Pv hid"][6]      # SUT-P still shows the target
        self.assertIn("dolPvPPrior", self.fails(self.compare()))
        self.p["t5 T hid"][6] = keep
        del self.p["t5 dolWhy"]                                                # without SUT-P's own evidence: a difference
        self.assertIn("dolPvPPrior", self.fails(self.compare()))

    def test_ring_quantile_is_not_the_displayed_band(self):
        """ARCH R-87: the probe exports the ring's quantile; the band (na in NONE) has no SUT-P title."""
        self.r["q10H"] = [None] * N
        rep = self.compare()
        self.assertEqual((row(rep, "q10H")["verdict"], row(rep, "band.q10")["verdict"]), (PA.PASS, PA.NOT_RUN))
        self.plant("t5 m20 q10H", 3, 99.0, ["q10H"])


class TestSlots(Base):
    def test_order_does_not_matter_membership_does(self):
        for f in ("src", "kind", "state", "price"):
            a, b = (f"r67NearUp.{k}.{f}" for k in (0, 1))
            self.p[a][5], self.p[b][5] = self.p[b][5], self.p[a][5]
        self.assertEqual(self.fails(self.compare()), [])
        self.p["r67NearUp.1.price"][5] += TICK
        rep = self.compare()
        self.assertEqual(self.fails(rep), ["r67NearUp"])
        self.assertEqual(row(rep, "r67NearUp")["first"], 5)

    def test_member_twice_is_not_two_members(self):
        for f in ("src", "kind", "state", "price"):
            self.p[f"r67NearDn.1.{f}"][3] = self.p[f"r67NearDn.0.{f}"][3]
        self.assertEqual(self.fails(self.compare()), ["r67NearDn"])

    def test_swapped_fields_between_members(self):
        """Every column holds the right values, but the tuples do not."""
        self.p["r67NearUp.0.state"][3], self.p["r67NearUp.0.kind"][3] = 4, UP.kind
        self.p["r67NearUp.1.kind"][3] = UP2.kind
        self.assertEqual(self.fails(self.compare()), ["r67NearUp"])

    def test_count_and_slots_must_agree(self):
        self.p["r67NearUp.2.price"][5] = 1.0                    # a filled slot beyond the count
        self.assertEqual(self.fails(self.compare()), ["r67NearUp"])
        self.setUp()
        for f in ("rule", "hid", "raw", "unit"):
            self.p[f"t5 r1 {f}"][4] = None                      # an empty slot below the count
        self.assertEqual(self.fails(self.compare()), ["t5Dec"])
        self.setUp()
        self.p["t5 nsUp"][5] = None
        self.assertEqual(self.fails(self.compare()), ["nqUp", "nsUp"])

    def test_overflow(self):
        """DEV-94, bar 9: 33 members, 32 of them exported (UP2 at the even slots, UP at the odd ones; SUT-R has 17 and 16)."""
        rep = self.compare()
        self.assertEqual(self.fails(rep), [])
        for i in ("r67NearUp", "nqUp", "r67NearDn", "nqDn"):
            self.assertEqual(row(rep, i)["partly_recorded"], {"bars": 1, "uncompared_members": 1})
        full, one = list(self.r["r67NearUp"]), self.r["r67NearUp"][9]

        def r_set(v):
            self.setUp()
            self.r["r67NearUp"][9] = v
            return self.fails(self.compare())
        self.assertEqual(r_set(full[9]), [])
        for v in (one[:-1], one + one[-1:], None, (UP.near(),) * 33, tuple(sorted([UP.near()] * 18 + [UP2.near()] * 15))):      # a count off by one, SUT-R's own
            self.assertEqual(r_set(v), ["nqUp", "r67NearUp"], v and len(v))                                                    # loss, a wrong multiplicity
        self.setUp()
        self.p["r67NearUp.31.price"][9] += 0.25                                         # one wrong entry among the 32
        self.assertEqual(self.fails(self.compare()), ["r67NearUp"])
        self.setUp()
        for k in (1, 3):                                                                # an exported entry twice too often: UP2 18 times
            for f in ("src", "kind", "state", "price"):
                self.p[f"r67NearUp.{k}.{f}"][9] = self.p[f"r67NearUp.0.{f}"][9]
        self.assertEqual(self.fails(self.compare()), ["r67NearUp"])
        self.setUp()
        for f in ("src", "kind", "state", "price"):                                     # an empty slot on an overflow bar
            self.p[f"r67NearUp.31.{f}"][9] = None
        self.assertEqual(self.fails(self.compare()), ["r67NearUp"])
        self.setUp()
        self.p["r67NearOvfUp"][9] = 0                                                   # the flag is missing
        self.assertEqual(self.fails(self.compare()), ["r67NearOvfUp"])
        self.setUp()
        self.p["r67NearNUp"][9] = 34                                                    # the count is off by one on SUT-P's side
        self.assertEqual(self.fails(self.compare()), ["r67NearNUp", "r67NearUp"])

    def test_the_flag_at_exactly_32(self):
        """DEV-94: 32 members fill the slots and are no overflow."""
        for c in (self.p["r67NearNUp"], self.p["t5 nsUp"], self.r["r67NearNUp"]):
            c[9] = 32
        self.p["t5 nsN"][9] = 32 + 33
        self.r["r67NearUp"][9] = tuple(sorted([UP.near()] * 16 + [UP2.near()] * 16))
        self.p["r67NearOvfUp"][9] = 0
        rep = self.compare()
        self.assertEqual((self.fails(rep), "partly_recorded" in row(rep, "r67NearUp")), ([], False))
        self.p["r67NearOvfUp"][9] = 1
        self.assertEqual(self.fails(self.compare()), ["r67NearOvfUp"])

    def test_decision_values(self):
        self.p["r67Dec.1.q"][4] += 1e-6
        self.assertEqual(self.fails(self.compare()), ["r67Dec"])
        self.setUp()
        self.p["t5 r0 rule"][4] = 2
        self.assertEqual(self.fails(self.compare()), ["t5Dec"])

    def test_missing_slot_title(self):
        del self.p["r67NearUp.31.price"]
        x = row(self.compare(), "r67NearUp")
        self.assertEqual((x["verdict"], x["missing_sutp"]), (PA.NOT_RUN, ["r67NearUp.31.price"]))

    def test_same_set(self):
        self.assertTrue(PA.same("set", (), ()))
        self.assertTrue(PA.same("set", ((1, 2.0), (3, 4.0)), ((3, 4.0 + 1e-10), (1, 2.0))))
        self.assertFalse(PA.same("set", ((1, 2.0),), ((1, 2.0), (1, 2.0))))
        self.assertFalse(PA.same("set", (10 ** 13 + 1,), (10 ** 13,)))     # a key inside the relative tolerance
        self.assertFalse(PA.same("set", ("malformed: count", "None"), ("malformed: count", "None")))
        self.assertTrue(PA.same("set", PA.OVERFLOW, PA.OVERFLOW))
        self.assertFalse(PA.same("set", PA.OVERFLOW, ()))


class TestHoldPending(Base):
    def test_not_run_with_the_cause(self):
        """DEV-73: a SUT-R run without the hold fields is NOT RUN with its cause, never PASS and never FAIL."""
        for e in self.map["series"]:
            if e.get("hold"):
                for f in PA.r_fields(e, self.map):
                    if f not in ("mintick", "engine"):
                        self.r.pop(f, None)
        rep = self.compare()
        rows = [x for x in rep["series"] if x.get("hold")]
        self.assertEqual(len(rows), 31)
        self.assertEqual({(x["status"], x["verdict"]) for x in rows}, {("SUT-R hold pending", PA.NOT_RUN)})
        self.assertEqual(self.fails(rep), [])
        self.assertNotEqual(rep["modules"]["M17"]["verdict"], PA.PASS)

    def test_one_missing_field_stays_not_run(self):
        self.r.pop("hCh")
        rep = self.compare()
        self.assertEqual((row(rep, "hCh")["status"], row(rep, "hCh")["missing_sutr"]), (PA.HOLD_PENDING, ["hCh"]))
        self.assertEqual(row(rep, "czSide")["verdict"], PA.PASS)

    def test_plot_title_lookup(self):
        """A SUT-R file that carries plots only is read under the contract's own title."""
        P, R = sides(self.p, self.r)
        R.plots["t5 hCh"] = R.records.pop("hCh")
        rep = PA.compare_runs(P, R, self.map, contract=self.contract)
        self.assertEqual(row(rep, "hCh")["verdict"], PA.PASS)

    def test_snapshot_layout_is_sutrs(self):
        try:
            PA._sutr()
            import sutr_hold
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"SUT-R without sutr_hold: {e}")
        n = len(self.map["snap_fields"])
        self.assertEqual(list(sutr_hold.SNAP_FIELDS[:n]), self.map["snap_fields"])


class TestCoverage(Base):
    """An exported title without a mapping is listed and blocks PASS."""

    @classmethod
    def fixture(cls):
        cls.setUpClass()
        t = cls("small")
        t.setUp()
        return t

    def small(self):
        """A map with one title and a run that agrees: PASS, so that only the coverage rule can change the verdict."""
        m = {"series": [{"id": "atr14", "module": "M02", "kind": "float", "r": "atr14", "p": "t5 atr14"}], "overlay": None,
             "drawings": {}, "vp_r7": {"series": []}, "unpack": {}}
        P = PA.Side("P", N, times=TIMES, plots={"t5 atr14": self.p["t5 atr14"]}, alerts=[], drawings={})
        R = PA.Side("R", N, times=TIMES, records={"atr14": self.r["atr14"]}, alerts=[], drawings={})
        return m, P, R

    def test_pass_is_possible_then_blocked(self):
        m, P, R = self.small()
        c = {"data_window_plots": ["t5 atr14"]}
        self.assertEqual(PA.compare_runs(P, R, m, contract=c)["x_par"], PA.PASS)
        P.plots["t5 brand new"] = [0] * N
        rep = PA.compare_runs(P, R, m, contract=c)
        self.assertEqual((rep["x_par"], rep["unmapped_p_plots"]), (PA.INCOMPLETE, ["t5 brand new"]))
        self.assertIn("t5 brand new", PA.md_report([rep]))
        self.assertEqual(PA.compare_runs(P, R, m)["x_par"], PA.INCOMPLETE)          # with no contract too

    def test_contract_title_not_mapped_or_not_exported(self):
        m, P, R = self.small()
        rep = PA.compare_runs(P, R, m, contract={"data_window_plots": ["t5 atr14"], "probe_titles": {"g": ["t5 hCh"]}})
        self.assertEqual((rep["x_par"], rep["contract_unmapped"], rep["contract_missing_in_run"]),
                         (PA.INCOMPLETE, ["t5 hCh"], ["t5 hCh"]))
        self.assertEqual(len(rep["pass_blocked_by"]), 2)

    def test_a_difference_still_fails(self):
        m, P, R = self.small()
        P.plots["x"] = [0] * N
        P.plots["t5 atr14"] = [v + 1 for v in P.plots["t5 atr14"]]
        self.assertEqual(PA.compare_runs(P, R, m)["x_par"], PA.FAIL)

    def test_out_of_scope_entry_does_not_cover_a_title(self):
        """Verifier: moving a compared row out of scope would silence it; its title must read as unmapped."""
        m = copy.deepcopy(self.map)
        next(e for e in m["series"] if e["id"] == "hCh")["scope"] = "OUT OF SCOPE (x)"
        self.assertEqual(PA.coverage(m, self.contract)["unmapped"], ["t5 hCh"])
        rep = self.compare(m)
        self.assertEqual((rep["unmapped_p_plots"], rep["contract_unmapped"]), (["t5 hCh"], ["t5 hCh"]))
        self.assertTrue(rep["pass_blocked_by"])

    def test_short_sutp_run_is_not_a_pass(self):
        """Verifier: a SUT-P run that stopped early, or that skips a bar, agrees on every bar it has."""
        c = {"data_window_plots": ["t5 atr14"]}
        for keep in (range(N - 4), [i for i in range(N) if i != 5]):
            m, P, R = self.small()
            P = PA.Side("P", len(keep), times=[TIMES[i] for i in keep], alerts=[], drawings={},
                        plots={"t5 atr14": [P.plots["t5 atr14"][i] for i in keep]})
            rep = PA.compare_runs(P, R, m, contract=c)
            self.assertEqual((rep["x_par"], rep["bars"]["r_missing_in_p"]), (PA.INCOMPLETE, N - len(keep)))
        m, P, R = self.small()
        self.assertEqual(PA.compare_runs(P, R, m, contract=c, warmup=3)["x_par"], PA.PASS)      # the warm-up is no gap

    def test_skipped_title_check_blocks_pass(self):
        m, P, R = self.small()
        rep = PA.compare_runs(P, R, m, title_check=False)
        self.assertEqual(rep["x_par"], PA.INCOMPLETE)
        self.assertIn("--contract none", rep["pass_blocked_by"][0])
        with tempfile.TemporaryDirectory() as d:                        # and from the command line
            f = {}
            for k, v in (("m", {**m, "overlays": {}}), ("p", {"times": TIMES, "plots": P.plots, "alerts": [], "meta": {}}),
                         ("r", {"records": R.records, "plots": {}, "meta": {}, "times": TIMES})):
                f[k] = os.path.join(d, k + ".json")
                with open(f[k], "w", encoding="utf-8") as fh:
                    json.dump(v, fh)
            o = os.path.join(d, "o.json")
            self.assertEqual(PA.main(["compare", "--map", f["m"], "--p", f["p"], "--r", f["r"], "--contract", "none",
                                      "--out", o]), 3)
            with open(o, encoding="utf-8") as fh:
                self.assertIn("title check was skipped", json.load(fh)["runs"][0]["pass_blocked_by"][0])

    def test_extra_high_digit_of_a_packed_code_is_seen(self):
        """Verifier: a seventh dqCode digit or newMask bit was dropped by every digit row."""
        for t, add in (("t5 dqCode", 4 ** 6), ("t5 newMask", 2 ** 6), ("t5 gateBits", 2 ** 6)):
            self.setUp()
            self.assertEqual(self.fails(self.compare()), [])
            self.p[t][4] += add
            self.assertEqual(len(self.fails(self.compare())), 6, t)

    def test_probe_titles_of_assigned_and_indented_plots(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "x.pine")
            with open(f, "w", encoding="utf-8") as fh:
                fh.write('p1 = plot(close, "a")\nplot p2 = plot(open, "b")\n  plot(high, "c")\n// p3 = plot(low, "no")\n'
                         'x = f_plot(1, "no")\n')
            self.assertEqual(PA.probe_file_titles(f), ["a", "b", "c"])

    def test_real_map_names_every_title(self):
        cov = PA.coverage(self.map, self.contract, PA.probe_file_titles(PROBE))
        self.assertEqual({k: cov[k] for k in ("unmapped", "map_only", "probe_unmapped", "probe_not_in_contract",
                                              "contract_not_in_probe", "probe_duplicates")},
                         dict.fromkeys(("unmapped", "map_only", "probe_unmapped", "probe_not_in_contract",
                                        "contract_not_in_probe", "probe_duplicates"), []))
        self.assertTrue(cov["complete"])
        self.assertEqual([e["p"] for e in self.map["series"] if (e.get("p") or "").startswith("_p")],
                         [self.contract["confirmed_plot"]])                                                 # DEV-78

    def test_every_removed_entry_is_noticed(self):
        """Dropping any one map entry leaves a contract title unnamed, except where a second entry reads the title."""
        S = [e for e in self.map["series"] if not e.get("p_src")]              # the second probe's: test_probe2.py
        use = {}
        for e in S:
            for t in ([e["p"]] if e.get("p") else PA.slot_titles(e["p_slots"]) if e.get("p_slots") else []):
                use.setdefault(t, []).append(e["id"])
        for e in S:
            own = [t for t, ids in use.items() if ids == [e["id"]]]
            if own:
                m = dict(self.map, series=[x for x in S if x is not e])
                un = PA.coverage(m, self.contract)["unmapped"]
                counts = {x["p_slots"]["n"] for x in m["series"] if x.get("p_slots")}
                self.assertEqual(sorted(un), sorted(t for t in own if t not in counts), e["id"])
        shared = {t for t, ids in use.items() if len(ids) > 1}
        self.assertEqual(shared, {"t5 flags", "t5 m20 coneCode"})

    def test_coverage_against_probe_and_run(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "x.pine")
            with open(f, "w", encoding="utf-8") as fh:
                fh.write('// plot(1, "not a plot")\nplot(close, "t5 hCh", display = display.data_window)\nplot(1, "t5 zzz")\n')
            titles = PA.probe_file_titles(f)
            self.assertEqual(titles, ["t5 hCh", "t5 zzz"])
            cov = PA.coverage(self.map, self.contract, titles, sides(self.p, self.r)[0])
            self.assertEqual((cov["probe_unmapped"], cov["probe_not_in_contract"], cov["complete"]), (["t5 zzz"], ["t5 zzz"], False))
            self.assertEqual((cov["run_unmapped"], cov["contract_not_in_run"]), ([], []))
            with open(f, "w", encoding="utf-8") as fh:
                fh.write("plot(close, title)\n")
            with self.assertRaises(PA.ParityError):
                PA.probe_file_titles(f)

    def test_cli(self):
        os.makedirs(OUT, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=OUT) as d:
            o = os.path.join(d, "cov.json")
            self.assertEqual(PA.main(["coverage", "--probe", PROBE, "--out", o]), 0)
            with open(o, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["n_contract"], 1001)
            c = copy.deepcopy(self.contract)
            c["probe_titles"]["new"] = ["t5 unknown"]
            cp = os.path.join(d, "c.json")
            with open(cp, "w", encoding="utf-8") as fh:
                json.dump(c, fh)
            self.assertEqual(PA.main(["coverage", "--contract", cp]), 1)
            self.assertEqual(PA.main(["coverage", "--contract", os.path.join(d, "none.json")]), 2)

    def test_duplicate_contract_title_is_an_input_error(self):
        with self.assertRaises(PA.ParityError):
            PA.contract_titles({"data_window_plots": ["a"], "probe_titles": {"g": ["a"]}})


class TestLaterStart(unittest.TestCase):
    """Verifier: a SUT-P run made with run_pinets.mjs --skip. SUT-R starts there too and keeps the HTF history (ECR-1)."""

    @staticmethod
    def candles(n=150):
        out, p = [], 20000.0
        for i in range(n):
            q = p + ((i * 37) % 23 - 11) * 1.5
            out.append({"openTime": T0 + i * 300_000, "closeTime": T0 + (i + 1) * 300_000, "open": p, "high": max(p, q) + 2.0,
                        "low": min(p, q) - 2.0, "close": q, "volume": 100.0 + i % 7})
            p = q
        return out

    def test_side_starts_at_skip_with_history(self):
        c = self.candles()
        full, late = (PA.sutr_side(c, {"tf": "5", "symbol": "NQ", **kw}) for kw in ({}, {"skip": 50}))
        cut = PA.sutr_side(c[50:], {"tf": "5", "symbol": "NQ"})
        self.assertEqual((late.n, late.times, late.meta["skip"]), (100, [x["openTime"] for x in c[50:]], 50))
        self.assertTrue(all(len(v) == 100 for v in late.htf.values()))
        same = lambda a, b: all(PA.nv(x) == PA.nv(y) for x, y in zip(a, b))
        self.assertTrue(same(late.htf["m13_t1E"], full.htf["m13_t1E"][50:]))
        self.assertFalse(same(late.htf["m13_t1E"], cut.htf["m13_t1E"]))          # a cut file has lost the first periods

    def test_different_starts_are_an_input_error(self):
        m, P, R = TestCoverage.small(TestCoverage.fixture())
        P.meta, R.meta = {"skip": 250}, {"skip": 0}
        with self.assertRaisesRegex(PA.ParityError, "skip 250 vs 0"):
            PA.compare_runs(P, R, m)
        R.meta = {"skip": 250}
        self.assertEqual(PA.compare_runs(P, R, m, contract={"data_window_plots": ["t5 atr14"]})["x_par"], PA.PASS)


class TestPinetsFile(unittest.TestCase):
    """run_pinets.mjs output: alerts name their bar "bar_index"; drawings are counts unless --drawings was given."""

    def run_file(self, **kw):
        return dict({"meta": {}, "times": TIMES, "plots": {"a": [1] * N}, "alerts": [
            {"type": "alert", "message": "m", "bar_index": 3, "time": TIMES[3]}], "drawings": {"lines": 1, "labels": 0}}, **kw)

    def test_alert_bars_and_counts(self):
        s = PA.load_side(self.run_file(), "P")
        self.assertEqual(s.alerts[0]["bar"], 3)
        self.assertIsNone(s.drawings)                           # counts are not an object set: NOT RUN
        s = PA.load_side(self.run_file(drawings={"lines": [], "labels": []}), "P")
        self.assertEqual(s.drawings, {"lines": [], "labels": []})
        with self.assertRaises(PA.ParityError):
            PA.load_side(self.run_file(alerts=[{"message": "m"}]), "P")


if __name__ == "__main__":
    unittest.main()
