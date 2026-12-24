"""tests/test_r106_engine: Phase 6 G4, the SUT-R engine and contract alignment with ARCH §20.2 R-106 (items 5, 8, 9, 12),
R-19, R-111 and R-113 (VALIDATION_PLAN DEV-56 §1.1/§1.3, DEV-57; BUILD_PLAN S12 interfaces).

Every expected value is derived here from ARCH / MATH / VALIDATION_PLAN text, never from APEX_ULTIMATE.pine:

* TestPlotSet: the 14 data-window plots in R-106's order with the exact ARCH §13.6 titles; rows 1, 2, 11, 12 and 17
  (sgState, markEvt, stop, crrP, reasonCode) are record-only legacy fields; every new probe field exists with its title.
* TestHoldSynthetic: R-19's hold (DEV-56 P6-S1 clause (iii) wording) on constructed sequences, equal priors included.
* TestRun (NQ 1h, 800 bars, PLAIN): the exported `DOL side` replayed from the run's own `leadSide` and target presence
  (clause (iii)); the challenger probe; F-31's leading side, equal priors giving 0; the shown target's probes; dqCode
  per R-106 item 12 recomputed slot by slot; the M20 / M21 probe fields; the class 8 / 9 probes mirror M24's mask.
* TestR111: chart_is_standard false -> DOL side 0, every target and Reach plot na, the chart-type slot BLOCKED, and
  every engine field outside the alert layer equal to the standard run's (the engine is unchanged).
* TestR113: W_cal = max(input, 100 H) under Custom (fixture: Custom 5,000 at H = 120 -> W_cal 12,000, W_blk 480), Auto
  unchanged, the ARCH §17.5 ⑪ input titles, and the engine's CAL_W / CAL_WBLK probes.
* TestK4Half: MATH F-53 next to a shown Reach value, na where Reach is na.

Single runs only (VALIDATION_PLAN §1.1 preparation): no comparison of a full and a later-start run, no statistic.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_r106_engine.py
"""
import math
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (P5, REF, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import refcommon as rc  # noqa: E402
import sutr_calibration as C  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_ranking as R  # noqa: E402
import sutr_types as T  # noqa: E402

BARS = 800

#: ARCH §13.6 as amended by R-106: "DOL side; Target ▲/▼ price; Dist ▲/▼; Draw Score ▲/▼; Reach ▲/▼ H; Range q10/q90 at
#: H; Range coverage; Vol percentile; K4 gate on = 14 plots", titles from the §13.6 table and the R-106 note
TITLES14 = ["DOL side −1/0/+1 [K2·L4]", "Target ▲ price [L1]", "Target ▼ price [L1]", "Dist ▲ ATR [L2]",
            "Dist ▼ ATR [L2]", "Draw Score ▲ [K2·L4]", "Draw Score ▼ [K2·L4]",
            "Reach ▲ H [K4·L4, na until calibrated]", "Reach ▼ H [K4·L4, na until calibrated]",
            "Range q10 at H [L2]", "Range q90 at H [L2]", "Range coverage [R]", "Vol percentile [L2]", "K4 gate on [—]"]
#: R-106: rows 1, 2, 11, 12 and 17 are REMOVED from the data window (kept here as record-only legacy fields)
LEGACY = {"sgState": "APEX state −1/0/+1 [L4]", "markEvt": "APEX marker event −1/0/+1 [L4]", "stop": "Stop price [L3]",
          "crrP": "CRR′ [L2]", "reasonCode": "Reason code N [—]"}
#: R-111: "DOL side reads 0, and every other data-window plot of the target or its Reach reads na"
R111_NA = TITLES14[1:9]
#: the probe fields G4 adds or exposes (record name -> plot title)
PROBES = {"leadSide": "_p leadSide", "czCh": "_p czCh", "czChSide": "_p czChSide", "pPriorUp": "_p pUp",
          "pPriorDn": "_p pDn", "dqCode": "_p dqCode", "dolPx": "_p dol price", "dolTop": "_p dol top",
          "dolBot": "_p dol bottom", "dolKey0": "_p dol key0", "slotMin": "_p slotMin", "hH": "_p H",
          "calW": "_p CAL_W", "calWblk": "_p CAL_WBLK", "nH0": "_p nH g0", "nH1": "_p nH g1", "nH2": "_p nH g2",
          "covN": "_p covN", "covIn": "_p covIn", "covBelow": "_p covBelow", "covAbove": "_p covAbove",
          "fqs": "_p FQS", "mHg": "_p M_Hg", "q10H": "_p q10H", "q50H": "_p q50H", "q90H": "_p q90H",
          "emH": "_p EM_H", "k4HalfUp": "_p k4Half up", "k4HalfDn": "_p k4Half dn", "class8": "_p class8 event",
          "class9": "_p class9 event"}
PROBES.update({f"oeShift{j}": f"_p oeShift b{j}" for j in range(1, 8)})
PROBES.update({f"k4G{j}": f"_p k4G b{j}" for j in range(1, 8)})

LEAD_EPS = 1e-6     # MATH F-31 / ARCH §8.3: the strict margin of the leading side
HOLD = 2            # R-19 / R-106 item 5: another leading side takes over after 2 consecutive engine bars


def isna(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


def same(a, b):
    return (isna(a) and isna(b)) or (not isna(a) and not isna(b) and a == b)


def replay_hold(lead, has_t):
    """R-19's hold from DEV-56 P6-S1 clause (iii): "the leading side is shown; another leading side takes over after 2
    consecutive engine bars, and at once when nothing is shown or the shown side has no T; with no leading side, the
    shown side is kept while its T exists." lead[i] in {-1, 0, 1}; has_t[i] = {1: bool, -1: bool}. Returns, per engine
    bar, (shown side, challenger count, challenger side) after the bar (the probe's czCh / czChSide)."""
    shown, ch_side, ch_n, out = 0, 0, 0, []
    for ld, ht in zip(lead, has_t):
        if ld != 0 and (shown == 0 or not ht[shown]):
            shown, ch_side, ch_n = ld, 0, 0                      # at once: nothing shown / shown side has no T
        elif ld != 0 and ld == shown:
            ch_side, ch_n = 0, 0                                 # the leading side is shown
        elif ld != 0:
            ch_n = ch_n + 1 if ch_side == ld else 1              # consecutive bars of another leading side
            ch_side = ld
            if ch_n >= HOLD:
                shown, ch_side, ch_n = ld, 0, 0
        else:
            ch_side, ch_n = 0, 0                                 # no leading side: keep while its T exists
            if shown != 0 and not ht[shown]:
                shown = 0
        out.append((shown, ch_n, ch_side))
    return out


class _Lv:
    """A stand-in target with a key (sutr_ranking._classic reads only key())."""
    def __init__(self, k):
        self.k = k

    def key(self):
        return self.k


# =====================================================================================================================
class TestPlotSet(unittest.TestCase):
    def test_fourteen_plots_in_r106_order(self):
        titles = [f.title for f in E.plot_fields()]
        self.assertEqual(titles[:14], TITLES14)
        self.assertEqual(list(E.DW14), [E.RECORD_BY_NAME[n].name for n in E.DW14])
        self.assertEqual([E.RECORD_BY_NAME[n].title for n in E.DW14], TITLES14)
        # then the probe plots: "_p ..." (VP §1.3) and the shared "t5 ..." titles of the hold export (R-148)
        self.assertTrue(all(t.startswith(("_p ", "t5 ")) for t in titles[14:]))
        self.assertEqual(len(titles), len(set(titles)))

    def test_legacy_fields_are_record_only(self):
        for name, title in LEGACY.items():
            f = E.RECORD_BY_NAME[name]
            self.assertEqual(f.title, title)
            self.assertFalse(f.plot, name)
        self.assertEqual(set(E.LEGACY_R106), set(LEGACY))
        self.assertTrue(set(LEGACY.values()).isdisjoint(f.title for f in E.plot_fields()))

    def test_probe_fields_present(self):
        for name, title in PROBES.items():
            self.assertIn(name, E.RECORD_BY_NAME, name)
            f = E.RECORD_BY_NAME[name]
            self.assertTrue(f.plot, name)
            self.assertEqual(f.title, title, name)

    def test_dq_slots_are_r106_item_12(self):
        self.assertEqual(E.DQ_SLOTS_R106, ("price", "volatility", "chart type", "events", "volume", "feed"))


# =====================================================================================================================
class TestHoldSynthetic(unittest.TestCase):
    """sutr_ranking._classic (M17's R-19 hold) against replay_hold on constructed sequences."""

    def run_seq(self, lead, has_t):
        st = R.M17StateX()
        got = []
        for ld, ht in zip(lead, has_t):
            best = {s: (_Lv(("k", s)) if ht[s] else None) for s in (1, -1)}
            R._classic(st, ld, best)
            got.append((st.classicSide, st.classicChalCount, st.classicChalSide))
        return got

    def check(self, lead, has_t, want_sides):
        got = self.run_seq(lead, has_t)
        self.assertEqual(got, replay_hold(lead, has_t))
        self.assertEqual([g[0] for g in got], want_sides)
        return got

    B = {1: True, -1: True}

    def test_nothing_shown_takes_the_leading_side_at_once(self):
        self.check([1], [self.B], [1])

    def test_takeover_after_two_consecutive_bars(self):
        got = self.check([1, -1, -1], [self.B] * 3, [1, 1, -1])
        self.assertEqual(got[1][1:], (1, -1))          # czCh 1, czChSide -1 after the first challenging bar
        self.assertEqual(got[2][1:], (0, 0))

    def test_equal_priors_keep_the_shown_side_and_reset_the_challenger(self):
        # lead 0 = equal priors (F-31): the shown side is kept while its T exists; the count restarts afterwards
        got = self.check([1, -1, 0, -1, -1], [self.B] * 5, [1, 1, 1, 1, -1])
        self.assertEqual(got[2][1:], (0, 0))
        self.assertEqual(got[3][1:], (1, -1))

    def test_equal_priors_from_the_start_show_nothing(self):
        self.check([0, 0, 0], [self.B] * 3, [0, 0, 0])

    def test_interrupted_challenger_resets(self):
        self.check([1, -1, 1, -1, 1], [self.B] * 5, [1, 1, 1, 1, 1])

    def test_shown_side_without_t_is_replaced_at_once(self):
        self.check([1, -1], [self.B, {1: False, -1: True}], [1, -1])

    def test_no_leading_side_and_no_t_shows_nothing(self):
        self.check([1, 0], [self.B, {1: False, -1: True}], [1, 0])

    def test_no_leading_side_keeps_side_while_t_exists(self):
        self.check([-1, 0, 0, 0], [self.B, self.B, {1: True, -1: True}, {1: True, -1: False}], [-1, -1, -1, 0])


# =====================================================================================================================
def _load():
    return rc.load(("NQ", "1h"), bars=BARS)


class TestRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = _load()
        cls.out = E.run_df(cls.df, "NQ", "60")
        cls.rec = cls.out["records"]
        cls.eng = [i for i, v in enumerate(cls.rec["engine"]) if v]

    def test_plots_dict_holds_the_14_then_probes(self):
        plots = self.out["plots"]
        self.assertEqual(list(plots)[:14], TITLES14)
        self.assertEqual(list(plots), [f.title for f in E.plot_fields()])
        for t in LEGACY.values():
            self.assertNotIn(t, plots)
        for name in LEGACY:
            self.assertEqual(len(self.rec[name]), BARS)       # recorded, at their defaults (G13: M22 / M23 off)
            d = E.RECORD_BY_NAME[name].default
            self.assertTrue(all(same(v, d) for v in self.rec[name]), name)
        self.assertEqual(self.rec["invHits"][-1], 0)

    def test_dol_side_is_the_shown_target(self):                  # R-142: czSide; tests/hold_proof.py replays it
        r = self.rec
        self.assertEqual(r["dolSide"], r["czSide"])
        self.assertTrue(all(same(a, b) for a, b in zip(r["dolPx"], r["dolTPrice"])))
        self.assertGreater(sum(1 for i in self.eng if r["dolSide"][i] != r["r19Side"][i]), 0)

    def test_r19_replica_side(self):                              # RT-21's other arm on the same T+ / T-
        r = self.rec
        lead = [int(r["leadSide"][i]) for i in self.eng]
        has_t = [{1: not isna(r["tgtUp"][i]), -1: not isna(r["tgtDn"][i])} for i in self.eng]
        want = replay_hold(lead, has_t)
        got = [(int(r["r19Side"][i]), int(r["czCh"][i]), int(r["czChSide"][i])) for i in self.eng]
        self.assertEqual(got, want)
        sides = {g[0] for g in got}
        self.assertTrue({1, -1} <= sides, sides)                # the window exercises both sides
        self.assertGreater(sum(1 for g in got if g[1] == 1), 0)  # and the challenger
        # the plot is carried on non-engine bars (PERSIST)
        for i in range(1, BARS):
            if not r["engine"][i]:
                self.assertEqual(r["dolSide"][i], r["dolSide"][i - 1], i)
        self.assertEqual(self.out["plots"][TITLES14[0]], r["dolSide"])

    def test_leading_side_is_f31_and_equal_priors_give_none(self):
        r = self.rec
        checked = 0
        for i in self.eng:
            up, dn = not isna(r["tgtUp"][i]), not isna(r["tgtDn"][i])
            pu, pd_ = r["pPriorUp"][i], r["pPriorDn"][i]
            if up and dn and abs(abs(pu - pd_) - LEAD_EPS) < 1e-9:
                continue                                          # a nine-digit tie at the margin (R-72), not judged
            want = 1 if up and (not dn or pu > pd_ + LEAD_EPS) else (-1 if dn and (not up or pd_ > pu + LEAD_EPS) else 0)
            self.assertEqual(r["leadSide"][i], want, i)
            if up and dn and pu == pd_:
                self.assertEqual(r["leadSide"][i], 0, i)
            checked += 1
        self.assertGreater(checked, 0.9 * len(self.eng))

    def test_shown_target_probes(self):
        r = self.rec
        n_not_t = 0
        for i in range(BARS):
            s = r["dolSide"][i]
            src = {1: "tgtUp", -1: "tgtDn"}.get(s)
            if src is None:
                for k in ("dolPx", "dolTop", "dolBot", "dolKey0"):
                    self.assertTrue(isna(r[k][i]), (k, i))
                continue
            sfx = "Up" if s == 1 else "Dn"
            # R-142: the shown target is dolLv, which need not be T of its side
            self.assertEqual((r["dolPx"][i], r["czSide"][i], r["dolTSide"][i]), (r["dolTPrice"][i], s, s), i)
            t = r["r67T" + sfx][i]
            if t is None or tuple(t[:3]) != (r["dolTKind"][i], r["dolTKeyTk"][i], r["dolTFormT"][i]):
                n_not_t += 1
                continue
            self.assertEqual(r["dolPx"][i], r[src][i], i)
            self.assertTrue(same(r["dolTop"][i], r["tgtTop" + sfx][i]), i)
            self.assertTrue(same(r["dolBot"][i], r["tgtBot" + sfx][i]), i)
            self.assertTrue(same(r["dolKey0"][i], r["tgtKey0" + sfx][i]), i)
        self.assertGreater(n_not_t, 0)                           # the run holds a target beside T at least once

    def test_dq_code_r106_item_12(self):
        r, df = self.rec, self.df
        vol = df["volume"].to_numpy(dtype=float)
        for i in self.eng:
            code = int(r["dqCode"][i])
            self.assertLess(code, 4 ** 6)
            slots = [(code >> (2 * j)) & 3 for j in range(6)]
            v_warm = (not r["warm"][i]) or r["vState"][i] == -1  # WARMING: `warm` false or vState WARMUP
            w = vol[max(0, i - 49):i + 1]
            unavailable = math.isnan(vol[i]) or float(np.nansum(w)) == 0.0
            v_slot = 1 if unavailable else (3 if i < 99 else 0)
            want = [0, 3 if v_warm else 0, 0, 1, v_slot, 0]   # events: the default empty list -> DEGRADED
            self.assertEqual(slots, want, i)

    def test_m20_m21_probe_fields(self):
        r, hc = self.rec, self.out["meta"]["hc"]
        for i in range(BARS):
            self.assertEqual(r["calW"][i], hc["W_cal"])
            self.assertEqual(r["calWblk"][i], hc["W_blk"])
            self.assertEqual(r["hH"][i], hc["H"])
            self.assertEqual(r["covIn"][i] + r["covBelow"][i] + r["covAbove"][i], r["covN"][i], i)
            for g in range(3):
                self.assertTrue(0 <= r[f"nH{g}"][i] <= hc["W_g"], (g, i))
            for j in range(1, 8):
                self.assertIn(r[f"k4G{j}"][i], (0, 1))
            for side in ("Up", "Dn"):
                if isna(r["reach" + side][i]):
                    self.assertTrue(isna(r["k4Half" + side][i]), (side, i))   # na where Reach is na
            self.assertTrue(isna(r["mHg"][i]) or r["mHg"][i] >= 0)
        self.assertTrue(any(r["nH0"][i] + r["nH1"][i] + r["nH2"][i] > 0 for i in range(BARS)))

    def test_class_probes_mirror_the_alert_mask(self):
        r = self.rec
        for i in range(BARS):
            m = int(r["alertMask"][i])
            self.assertEqual(r["class8"][i], (m >> 7) & 1, i)
            self.assertEqual(r["class9"][i], (m >> 8) & 1, i)


# =====================================================================================================================
class TestHoldVersusChallenger(unittest.TestCase):
    """Two different rules (G4 verifier, 2026-12-18): R-19's cross-side hold takes 2 engine bars in every mode (DEV-56
    clause (iii) says "after 2 consecutive engine bars", with no mode), while X-CHAL's within-side challenger N_CH is
    1 in FAST and 2 in BALANCED (ARCH §8.3, MATH F-30b; R-106: "the mode now sets only the within-side challenger")."""

    @classmethod
    def setUpClass(cls):
        df = _load()
        cls.runs = {m: E.run_df(df, "NQ", "60", inputs={"mode": m})["records"] for m in ("FAST", "BALANCED")}

    def test_side_hold_is_two_bars_in_both_modes(self):
        for m, r in self.runs.items():
            eng = [i for i, v in enumerate(r["engine"]) if v]
            lead = [int(r["leadSide"][i]) for i in eng]
            has_t = [{1: not isna(r["tgtUp"][i]), -1: not isna(r["tgtDn"][i])} for i in eng]
            got = [(int(r["r19Side"][i]), int(r["czCh"][i]), int(r["czChSide"][i])) for i in eng]
            self.assertEqual(got, replay_hold(lead, has_t), m)
            self.assertGreater(sum(1 for g in got if g[1] == 1), 0, m)     # a 1-bar challenger exists in FAST too

    def test_within_side_challenger_n_ch(self):
        # F-30b: the count is reset when it reaches N_CH, so after a bar it stays below N_CH (FAST: always 0)
        mx = {m: max(max(r["r67ChUp"]), max(r["r67ChDn"])) for m, r in self.runs.items()}
        self.assertEqual(mx["FAST"], 0)
        self.assertEqual(mx["BALANCED"], 1)


# =====================================================================================================================
class TestR111(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        df = _load()
        cls.std = E.run_df(df, "NQ", "60")
        cls.ns = E.run_df(df, "NQ", "60", scenario={"chart_is_standard": False})

    def test_dol_side_zero_and_target_plots_na(self):
        p = self.ns["plots"]
        self.assertTrue(all(v == 0 for v in p[TITLES14[0]]))
        for t in R111_NA:
            self.assertTrue(all(isna(v) for v in p[t]), t)
        for t in R111_NA + ["_p dol price", "_p dol top", "_p dol bottom", "_p dol key0", "_p k4Half up",
                            "_p k4Half dn"]:
            self.assertTrue(all(isna(v) for v in p[t]), t)
        # the standard run of the same window has targets (the test is not vacuous)
        self.assertTrue(any(not isna(v) for v in self.std["plots"]["Target ▲ price [L1]"]))
        self.assertTrue(any(v != 0 for v in self.std["plots"][TITLES14[0]]))

    def test_other_plots_unchanged(self):
        for t in TITLES14[9:]:
            self.assertTrue(all(same(a, b) for a, b in zip(self.std["plots"][t], self.ns["plots"][t])), t)

    def test_engine_otherwise_unchanged(self):
        gated = {"dolSide", "tgtUp", "tgtDn", "dUp", "dDn", "dsUp", "dsDn", "reachUp", "reachDn", "dolPx", "dolTop",
                 "dolBot", "dolKey0", "k4HalfUp", "k4HalfDn", "dqCode", "dsShown"}   # dsShown: R-146, gated as dsUp/dsDn
        a, b = self.std["records"], self.ns["records"]
        for f in E.RECORD_FIELDS:
            # E16 = the alert layer (R-111 gates classes 8-12 and 15 there)
            if f.name in gated or f.step == "E16":
                continue
            self.assertTrue(all(same(x, y) for x, y in zip(a[f.name], b[f.name])), f.name)

    def test_chart_type_slot_blocked(self):
        a, b = self.std["records"], self.ns["records"]
        for i, e in enumerate(a["engine"]):
            if not e:
                continue
            ca, cb = int(a["dqCode"][i]), int(b["dqCode"][i])
            self.assertEqual((ca >> 4) & 3, 0, i)
            self.assertEqual((cb >> 4) & 3, 2, i)                # BLOCKED
            self.assertEqual(ca & ~(3 << 4), cb & ~(3 << 4), i)   # the other five slots unchanged


# =====================================================================================================================
class TestR113(unittest.TestCase):
    GRID = (20, 40, 60, 80, 100, 120)
    TFS = (60, 300, 900, 3600, 14400, 86400)

    def test_fixture_custom_5000_at_h120(self):
        hc = T.derive_constants(120, 3600, 0.68, 5000, "Custom")
        self.assertEqual(hc.W_cal, 12_000)
        self.assertEqual(hc.W_blk, 480)

    def test_custom_floor_and_auto_unchanged(self):
        for H in self.GRID + (5, 10):
            for tf in self.TFS:
                S_p = max(1, T.pine_round(H / 12))
                auto = T.derive_constants(H, tf, 1.0, None, "Auto")
                self.assertEqual(auto.W_cal, max(10_000, 1_300 * S_p))
                self.assertEqual(auto.W_cal, T.derive_constants(H, tf, 1.0).W_cal)   # Auto = the S12 default
                self.assertGreaterEqual(auto.W_cal, 100 * H)                      # "Auto already meets it"
                for w in range(5_000, 20_001, 1_000):
                    hc = T.derive_constants(H, tf, 1.0, w, "Custom")
                    self.assertEqual(hc.W_cal, max(w, 100 * H))
                    self.assertGreaterEqual(hc.W_blk, 4 * H)                      # MATH F-48: W_blk >= 4H
        self.assertEqual(T.derive_constants(60, 3600, 1.0, 5000, "Custom").W_cal, 6_000)
        self.assertEqual(T.derive_constants(120, 3600, 1.0, 20000, "Custom").W_cal, 20_000)

    def test_input_titles_and_setting(self):
        self.assertEqual(T.INPUT_TITLES["wCalMode"], "Calibration window W_cal")
        self.assertEqual(T.INPUT_TITLES["wCalIn"], "Custom calibration window")
        inp = T.Inputs().with_overrides({"Calibration window W_cal": "Custom", "Custom calibration window": 5000})
        self.assertEqual(T.w_cal_setting(inp), ("Custom", 5000))
        self.assertEqual(T.w_cal_setting(T.Inputs()), ("Auto", None))
        self.assertEqual(T.w_cal_setting(T.Inputs(wCal=7000)), ("Custom", 7000))   # legacy field = Custom
        for bad in (4_999, 20_001):
            with self.assertRaises(ValueError):
                T.w_cal_setting(T.Inputs(wCalMode="Custom", wCalIn=bad))
        with self.assertRaises(ValueError):
            T.w_cal_setting(T.Inputs(wCalMode="Manual"))

    def test_engine_probe_under_custom(self):
        df = _load().iloc[:300].reset_index(drop=True)
        out = E.run_df(df, "NQ", "60", inputs={"Calibration window W_cal": "Custom", "Custom calibration window": 5000,
                                                "horizon": "120"})
        hc = out["meta"]["hc"]
        self.assertEqual((hc["H"], hc["W_cal"], hc["W_blk"]), (120, 12_000, 480))
        self.assertTrue(all(v == 12_000 for v in out["plots"]["_p CAL_W"]))
        self.assertTrue(all(v == 480 for v in out["plots"]["_p CAL_WBLK"]))
        out2 = E.run_df(df, "NQ", "60", inputs={"horizon": "120"})
        self.assertEqual(out2["meta"]["hc"]["W_cal"], max(10_000, 1_300 * 10))   # Auto at H = 120: 13,000


# =====================================================================================================================
class TestK4Half(unittest.TestCase):
    def test_f53_from_the_resolve_snapshot(self):
        r = types.SimpleNamespace(nbSnap=[0.0, 200.0, 50.0, 1e9, 0.0, 0.0, 0.0], deffSnap=1.5)
        want = max(0.05, 1.96 * math.sqrt(1.5 * 0.3 * 0.7 / 200.0))
        self.assertAlmostEqual(C.k4_half_of(r, 2, 0.3), want, places=15)
        self.assertEqual(C.k4_half_of(r, 4, 0.3), 0.05)                  # the floor
        self.assertTrue(isna(C.k4_half_of(r, 1, 0.3)))                    # n_b = 0
        self.assertTrue(isna(C.k4_half_of(r, 2, float("nan"))))           # no Reach shown
        self.assertTrue(isna(C.k4_half_of(r, None, 0.3)))
        self.assertTrue(isna(C.k4_half_of(types.SimpleNamespace(nbSnap=[1.0] * 7, deffSnap=float("nan")), 2, 0.3)))

    def _engine_half(self, k4on=True, gb=True, std=True, d=1.0, p=0.4):
        calls = []

        def fake(es, outcome, b, pp):
            calls.append((outcome, b, pp))
            return 0.123

        reg = types.SimpleNamespace(fn=lambda m, n, required=None: fake if (m, n) == ("M21", "k4_half") else None)
        c = types.SimpleNamespace(scenario={}, providers={"_registry": reg})
        b = T.bucket_of(min(max(d, 0.25), 6.0))
        o = types.SimpleNamespace(
            m01=types.SimpleNamespace(stdChart=std),
            m17=types.SimpleNamespace(bestUp=types.SimpleNamespace(dAtr=d), bestDn=None, pDispUp=p,
                                      pDispDn=float("nan")),
            m21r=types.SimpleNamespace(k4On=k4on, gBucket={b: gb}))
        return E._k4_half(c, None, o, 1), E._k4_half(c, None, o, -1), calls, b

    def test_engine_reads_m21_api_only_where_reach_is_shown(self):
        up, dn, calls, b = self._engine_half()
        self.assertEqual(up, 0.123)
        self.assertEqual(calls, [(int(T.Outcome.O1), b, 0.4)])
        self.assertTrue(isna(dn))                                          # no T-
        for kw in ({"k4on": False}, {"gb": False}, {"std": False}):
            up, _, calls, _ = self._engine_half(**kw)
            self.assertTrue(isna(up), kw)
            self.assertEqual(calls, [], kw)


if __name__ == "__main__":
    unittest.main()
