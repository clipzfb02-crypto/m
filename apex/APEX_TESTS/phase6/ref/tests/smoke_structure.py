"""Smoke run of M03, M08 and M18 (sutr_structure.py) through the SUT-R engine, bar by bar (preparation only).

Not a unittest and not a statistic. It runs the engine through E11 on the first 2,000 bars of NQ 1h and ES 5m (other
windows by argument) and checks on every engine bar:
  M03  sStr in {-1, 0, +1}; protL present <=> sStr = +1 and protH present <=> sStr = -1 (MATH F-09); the protected
       extreme is never closed through while the state stands (nine-digit operands; an ambiguous bar excepted);
       bos/choch agree with the S(5) label and with the new state (RS-4); every pivot event has pivotBar = t - p,
       formT = time[pivotBar], confT = time_close[t], price = the pivot bar's high/low, the RS-3 order, and the events
       equal the Phase A pivot series on that bar; rcBits = the fb / MSS / EQ bits (RS-6); a range freeze has
       high >= low, formT <= time, and both edges are prices of bars inside [formT, t] (what M04's range-edge insert
       scans for, DOL §3.5); an active box has top >= bottom; each MSS pool <= UNSW_CAP (R-54);
  M08  trState in {None, -1, 0, +1}, None only before the first valid percentile; an na percentile holds state and
       dwell; a state change only after the 5-bar dwell (MATH F-21);
  M18  sStr = M03's sStr (RS-12); A_c na <=> sum q_k = 0, else in [-1, 1] (F-27); n_eff,rows in [1, 3] and its rho
       keyed by the rows in force (R-54); the first-touch tilt in [0, 1], na <=> no K3 geometry (RS-15).
It also compares the M03 pivot events with the M03 stand-in that tests/smoke_liquidity.py gave M04 before this file
existed (ref_s5 pivots on every bar): equal on every engine bar.
It prints operation counts and invariant counters only: no state shares, no A_c distribution, no pre-registered
statistic (VALIDATION_PLAN §3).

Real modules: sutr_structure.py (M03, M08, M18), sutr_foundation.py (M01, M02), sutr_htf.py (M13), sutr_sessions.py
(M12, M14), sutr_lifecycle.py (M06), sutr_liquidity.py (M04, M05, M07), sutr_ranking.py (M17). STAND-INS (fixtures
of this script, never SUT-R): M21 (resolve inert, f_shift = 0, the BUILD_PLAN S10 stub) and M09 / M10 / M16 default
outputs (E8-E9; nothing M17 or M18 reads), as in tests/smoke_ranking.py.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_structure.py [--bars 2000] [--data NQ_1h ES_5m]
"""
import argparse
import math
import os
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import ref_s5_structure as S5  # noqa: E402
import refcommon as rc  # noqa: E402
import smoke_liquidity as SL  # noqa: E402  (its M03 stand-in, for the comparison; importing it runs nothing)
import sutr_engine as E  # noqa: E402
import sutr_structure as ST  # noqa: E402
import sutr_types as T  # noqa: E402

REAL = ("sutr_structure", "sutr_foundation", "sutr_htf", "sutr_sessions", "sutr_lifecycle", "sutr_liquidity",
        "sutr_ranking")


def stand_ins(symbol):
    """M21 and M09/M10/M16 stand-ins (tests/smoke_ranking.py); every other provider is the real file."""
    ns = types.SimpleNamespace
    return {
        "sutr_calibration": ns(series_m21=lambda ctx: {"hiH": ctx.high.copy(), "loH": ctx.low.copy()},
                               init_m21=lambda ctx: T.M21State(),
                               resolve_m21=lambda ctx, es, bar, bo: T.M21ResolveOut(),
                               f_shift=lambda es, outcome, b: 0.0),
        "sutr_volatility": ns(init_m09=lambda ctx: ns(), step_m09=lambda ctx, es, bar, bo: T.M09Out(),
                              init_m10=lambda ctx: ns(), step_m10=lambda ctx, es, bar, bo: T.M10Out(),
                              step_m16=lambda ctx, es, bar, bo: T.M16Out()),
    }


def standin_pivots(ctx):
    """The pivot table of tests/smoke_liquidity.py's M03 stand-in (ref_s5 pivots on every bar)."""
    mods = SL.stand_ins("NQ", {}, real_m06=True)
    mods["sutr_structure"].series_m03(ctx)
    return mods["sutr_structure"].step_m03


class CheckedEngine(E.Engine):
    """The engine with the M03 / M08 / M18 invariants checked after every engine bar."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.viol = {k: 0 for k in (
            "sStrRange", "protPresence", "protClosedThrough", "bosChoch", "pivotFields", "pivotOrder",
            "pivotSeries", "rcBits", "freezeEdges", "boxOrder", "poolCap", "trStateRange", "trNaHold", "trDwell",
            "m18sStr", "m18Ac", "m18nEff", "m18rho", "m18tilt", "standinPivots")}
        self.ops = {k: 0 for k in ("pivotEvents", "rangeFreezes", "m18SumQpos", "m18AcNa", "m18nEffRead",
                                   "m18Tilt", "m18RhoDay", "m18RhoScalp", "m08NaHold")}
        self.first_bad = []
        self._m08prev = None
        self._standin = standin_pivots(self.ctx)

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 10:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def _engine_bar(self, bar, bo):
        st3 = self.es.m03
        amb0 = st3.counts["ambS5"] if st3 is not None else 0
        super()._engine_bar(bar, bo)
        i, ctx = bar.i, self.ctx
        o, o8, o18 = bo.m03, bo.m08, bo.m18
        st3 = self.es.m03
        cm = st3.cmp
        # ---- M03
        if o.sStr not in (-1, 0, 1):
            self._bad("sStrRange", i, o.sStr)
        if (not math.isnan(o.protL)) != (o.sStr == 1) or (not math.isnan(o.protH)) != (o.sStr == -1):
            self._bad("protPresence", i, (o.sStr, o.protH, o.protL))
        amb = st3.counts["ambS5"] != amb0
        c9 = S5._r9(bar.close, cm)
        if not amb and ((o.sStr == 1 and c9 < S5._r9(o.protL, cm)) or (o.sStr == -1 and c9 > S5._r9(o.protH, cm))):
            self._bad("protClosedThrough", i, (o.sStr, bar.close, o.protH, o.protL))
        lab = abs(o.brkS5)
        exp = (0, 0) if o.brkS5 == 0 else ((0, int(np.sign(o.brkS5))) if lab == 3 else (int(np.sign(o.brkS5)), 0))
        if (o.bos, o.choch) != exp or (o.brkS5 != 0 and int(np.sign(o.brkS5)) != o.sStr):
            self._bad("bosChoch", i, (o.brkS5, o.bos, o.choch, o.sStr))
        keys = [(-pv.p, -pv.side) for pv in o.pivots]
        if keys != sorted(keys):
            self._bad("pivotOrder", i, keys)
        for pv in o.pivots:
            j = pv.pivotBar
            px = ctx.high[j] if pv.side > 0 else ctx.low[j]
            if (j != i - pv.p or pv.formT != int(ctx.time[j]) or pv.confT != bar.timeClose or pv.price != px
                    or pv.tfSec != ctx.tfSec or pv.row is not None):
                self._bad("pivotFields", i, pv)
        n_ser = sum(int(ctx.series[f"m03_pv{s}{p}Bar"][i] >= 0) for p in (3, 5) for s in "HL")
        if n_ser != len(o.pivots):
            self._bad("pivotSeries", i, (n_ser, len(o.pivots)))
        self.ops["pivotEvents"] += len(o.pivots)
        theirs = self._standin(ctx, self.es, bar, bo).pivots
        if sorted(map(repr, theirs)) != sorted(map(repr, o.pivots)):
            self._bad("standinPivots", i, (theirs, o.pivots))
        bits = o.fb | (ST.RCB_MSS_BULL if o.mss & 1 else 0) | (ST.RCB_MSS_BEAR if o.mss & 2 else 0) | \
            (ST.RCB_EQH if o.eq & 1 else 0) | (ST.RCB_EQL if o.eq & 2 else 0)
        if bits != o.rcBits:
            self._bad("rcBits", i, (o.rcBits, bits))
        if o.rangeFreeze is not None:
            self.ops["rangeFreezes"] += 1
            hi, lo, ft = o.rangeFreeze
            b0 = int(np.searchsorted(ctx.time, ft))
            ok = hi >= lo and ft <= bar.time and b0 < i and int(ctx.time[b0]) == ft
            ok = ok and bool(np.any(ctx.high[b0:i + 1] == hi)) and bool(np.any(ctx.low[b0:i + 1] == lo))
            if not ok:
                self._bad("freezeEdges", i, o.rangeFreeze)
        if not math.isnan(o.boxTop) and not o.boxTop >= o.boxBot:
            self._bad("boxOrder", i, (o.boxTop, o.boxBot))
        if max(len(st3.unH), len(st3.unL)) > ST.UNSW_CAP:
            self._bad("poolCap", i, (len(st3.unH), len(st3.unL)))
        # ---- M08
        if o8.trState not in (None, -1, 0, 1):
            self._bad("trStateRange", i, o8.trState)
        prev = self._m08prev
        if prev is not None:
            if prev[0] is not None and o8.trState is None:
                self._bad("trStateRange", i, "back to None")
            if math.isnan(o8.erPct):
                self.ops["m08NaHold"] += 1
                if (o8.trState, o8.dwell) != prev:
                    self._bad("trNaHold", i, (prev, o8.trState, o8.dwell))
            elif prev[0] is not None and o8.trState != prev[0] and prev[1] < ST.TR_DWELL:
                self._bad("trDwell", i, (prev, o8.trState))
        self._m08prev = (o8.trState, o8.dwell)
        # ---- M18
        if o18.sStr != o.sStr:
            self._bad("m18sStr", i, (o18.sStr, o.sStr))
        if o18.sumQ > 0:
            self.ops["m18SumQpos"] += 1
            if not (-1.0 <= o18.Ac <= 1.0):
                self._bad("m18Ac", i, o18.Ac)
            try:
                ne = o18.nEff
                self.ops["m18nEffRead"] += 1
                if not (1.0 - 1e-12 <= ne <= 3.0 + 1e-12):
                    self._bad("m18nEff", i, ne)
            except NotImplementedError as e:
                self._bad("m18nEff", i, str(e)[:80])
        else:
            self.ops["m18AcNa"] += 1
            if not math.isnan(o18.Ac):
                self._bad("m18Ac", i, o18.Ac)
        rows = (bo.m13.htfTf, bo.m13.stfTf, bo.m13.exeTf) if hasattr(bo.m13, "htfTf") else None
        want = (ST.RHO_SCALP if rows == ST.SCALP_ROWS else ST.RHO_DAY) if rows else None
        if o18.rho != want:
            self._bad("m18rho", i, (rows, o18.rho))
        self.ops["m18RhoScalp" if o18.rho == ST.RHO_SCALP else "m18RhoDay"] += 1
        geom = getattr(bo.m17, "geom", None) if bo.m17 is not None else None
        if math.isnan(o18.tiltUp):
            if geom is not None and (geom.ftUp + geom.ftDn) > 0:
                self._bad("m18tilt", i, "na with geometry")
        else:
            self.ops["m18Tilt"] += 1
            if geom is None or not (0.0 <= o18.tiltUp <= 1.0):
                self._bad("m18tilt", i, o18.tiltUp)


def run_one(name, bars, style, display, plain=False):
    sym, tf = name.split("_")
    df = rc.load((sym, tf), bars=bars)
    sc = {"symbol": sym, "tf": SL.TF_MAP[tf]}
    inputs = {"display": display, "style": style}
    ctx = E.build_context(df, sc, True, inputs, E.Registry(overrides={} if plain else stand_ins(sym)))
    eng = CheckedEngine(ctx, upto="E11")
    t0 = time.time()
    eng.run()
    dt = time.time() - t0
    es = eng.es
    print(f"data {name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt:.2f} s through E0-E11; style {style}; "
          f"display {display}; rows {es.m13.rows if es.m13 is not None else '?'}")
    if plain:
        print("  real: every module from its SUT-R provider file (--plain, no stand-ins)")
    else:
        print("  real: " + ", ".join(REAL) + "; stand-ins: M21 (inert, f_shift 0), M09/M10/M16 (default outputs)")
    c3 = es.m03.counts
    print("  M03 operation counts " + ", ".join(f"{k} {v}" for k, v in c3.items()))
    c8 = {k: v for k, v in es.m08.counts.items() if k in ("engineBars", "naPct", "switches")}
    print("  M08 operation counts " + ", ".join(f"{k} {v}" for k, v in c8.items()))
    print("  checker operation counts " + ", ".join(f"{k} {v}" for k, v in eng.ops.items()))
    print(f"  invariant violations {eng.viol}")
    for s in eng.first_bad:
        print("    " + s)
    return all(v == 0 for v in eng.viol.values())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--data", nargs="+", default=["NQ_1h", "ES_5m"])
    ap.add_argument("--style", default="Day Trading")
    ap.add_argument("--display", default="Detailed", choices=("Clean", "Detailed", "Debug"))
    ap.add_argument("--scalp-check", action="store_true", help="also run ES_5m with style Scalping (rows 60/15/5)")
    ap.add_argument("--plain", action="store_true",
                    help="the same checks with every module from its SUT-R provider file (no stand-ins)")
    a = ap.parse_args(argv)
    ok = True
    for name in a.data:
        ok &= run_one(name, a.bars, a.style, a.display, a.plain)
    if a.scalp_check:
        ok &= run_one("ES_5m", a.bars, "Scalping", a.display, a.plain)
    print("no state shares, A_c distribution or pre-registered statistics are printed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
