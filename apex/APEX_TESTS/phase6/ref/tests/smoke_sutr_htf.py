"""Smoke run of M13 (sutr_htf.py) through the SUT-R engine, bar by bar (preparation only).

Not a unittest and not a statistic. Part 1 runs E0-E7 on the first 2,000 bars of NQ 1h, ES 5m and BTC 1h, so that
the real M04/M07 (sutr_liquidity.py) consume the M13 levels, pivots and HTF FVGs; part 2 runs E0-E1 to completion on
the stress scenarios that concern M13 (S12 conflicting HTF, S19 12 bars, S22 data holes, S30/S32 DST, S37 FX,
S39 weekly and S40 daily BTC). On every engine bar it checks:
  pivots   row in {HTF, STF} (R-11), p = 3, pivotBar = -1, tfSec = the row's in_seconds, formT < confT <= time
           (no look-ahead), delivered only on a new period of their row;
  FVGs     top > bottom, formT < confT <= time, delivered only on newHTF, tfSec = in_seconds(HTF);
  levels   valid <=> pdT/pwT/pmT not None; pdT < time; high >= low; a new-period flag changes pdT; no valid level
           returns to na later (AI-H7: the last-valid-tuple hold never changes a value);
  q_k      in {0, 1}; 1 <=> the q-why code is 0; a row <= chart TF has q = 0.
It prints operation counts and invariant counters only: no pre-registered statistic.

Real modules: sutr_htf.py (M13), sutr_sessions.py (M12, M14), sutr_foundation.py (M01, M02), sutr_lifecycle.py (M06),
sutr_liquidity.py (M04, M05, M07). STAND-INS (part 1 only, from tests/smoke_liquidity.py; fixtures of the smoke runs,
not SUT-R): M03 from ref_s5_structure (pivots p = 5 / 3 and the NR7 box) and M21 inert. Part 2 needs no stand-in.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_sutr_htf.py [--bars 2000] [--no-stress]
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
STRESS_OUT = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "stress", "out"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import refcommon as rc  # noqa: E402
import smoke_liquidity as SL  # noqa: E402  (its stand-ins; importing it runs nothing)
import sutr_engine as E  # noqa: E402
import sutr_htf as H  # noqa: E402
import sutr_types as T  # noqa: E402

REAL = ("sutr_foundation", "sutr_htf", "sutr_sessions")
STRESS = ("S12_conflicting_htf_synth", "S19_short_12_real", "S22_data_holes_real", "S30_dst_fall_1h_real",
          "S32_dst_spring_5m_real", "S37_fx_synth", "S39_tf_weekly_btc", "S40_tf_daily_btc")


#: --plain: every module from its SUT-R provider file (no stand-ins); set by main()
PLAIN = False


def overrides(symbol):
    """smoke_liquidity's stand-ins minus every module whose SUT-R file exists (those load from their files)."""
    if PLAIN:
        return {}
    mods = SL.stand_ins(symbol, {}, real_m06=True)
    for k in REAL:
        if os.path.isfile(os.path.join(REF, k + ".py")):
            mods.pop(k, None)
    return mods


class CheckedEngine(E.Engine):
    """The engine with the M13 invariants checked after E1 of every engine bar."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.viol = {k: 0 for k in ("pivRow", "pivShape", "pivCausal", "pivOffPeriod", "fvgShape", "fvgCausal",
                                    "fvgOffPeriod", "lvlValid", "lvlOrder", "lvlNewSame", "lvlHoldNa", "qShape")}
        self.tot = {k: 0 for k in ("engineBars", "pivHTF", "pivSTF", "fvg", "newD", "newW", "newM", "newHTF",
                                   "newSTF", "newEXE", "qH1", "qS1", "qE1", "htfFvgAtM07")}
        self.why = {k: {c: 0 for c in H.QWHY} for k in "HSE"}
        self.prevT = {"pd": None, "pw": None, "pm": None}
        self.seen = {"pd": False, "pw": False, "pm": False}
        self.first_bad = []

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 8:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def _engine_bar(self, bar, bo):
        super()._engine_bar(bar, bo)
        o, i, t = bo.m13, bar.i, bar.time
        if o is None:
            return
        tot = self.tot
        tot["engineBars"] += 1
        rows = {"HTF": o.htfTf, "STF": o.stfTf}
        for p in o.pivots:
            if p.row not in rows:
                self._bad("pivRow", i, repr(p.row))
                continue
            tot["piv" + p.row] += 1
            if p.p != 3 or p.pivotBar != -1 or p.tfSec != H._sec(rows[p.row]):
                self._bad("pivShape", i, str(p))
            if not (p.formT < p.confT <= t):
                self._bad("pivCausal", i, f"{p.formT} {p.confT} {t}")
            if not getattr(o, "new" + p.row):
                self._bad("pivOffPeriod", i, p.row)
        for z in o.htfFvg:
            tot["fvg"] += 1
            if not (z.top > z.bottom) or z.tfSec != H._sec(o.htfTf) or z.confBar != i:
                self._bad("fvgShape", i, str(z))
            if not (z.formT < z.confT <= t):
                self._bad("fvgCausal", i, f"{z.formT} {z.confT} {t}")
            if not o.newHTF:
                self._bad("fvgOffPeriod", i, "")
        for flag, pre in (("newD", "pd"), ("newW", "pw"), ("newM", "pm")):
            v, ft = getattr(o, pre + "Valid"), getattr(o, pre + "T")
            tot[flag] += int(getattr(o, flag))
            if v != (ft is not None):
                self._bad("lvlValid", i, pre)
            if v:
                if not (ft < t and getattr(o, pre + "H") >= getattr(o, pre + "L")):
                    self._bad("lvlOrder", i, pre)
                if getattr(o, flag) and self.prevT[pre] is not None and ft == self.prevT[pre]:
                    self._bad("lvlNewSame", i, pre)
                self.seen[pre] = True
            elif self.seen[pre]:
                self._bad("lvlHoldNa", i, pre)
            self.prevT[pre] = ft
        for k in "HSE":
            tot["new" + H.ROW_NAMES[k]] += int(getattr(o, "new" + H.ROW_NAMES[k]))
            q, w = getattr(o, "q" + k), getattr(o, "qWhy" + k)
            self.why[k][w] += 1
            tot[f"q{k}1"] += int(q == 1.0)
            if q not in (0.0, 1.0) or (q == 1.0) != (w == 0):
                self._bad("qShape", i, f"{k} {q} {w}")
        if bo.m07 is not None:
            tot["htfFvgAtM07"] += len(bo.m07.toInsertHtf)


def report(name, ctx, eng, dt, upto):
    st = eng.es.m13
    print(f"{name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt:.2f} s through E0-{upto}; rows {st.rows} "
          f"(rung {st.rung}{', auto-fit' if st.fitted else ''})")
    print("  operation counts " + ", ".join(f"{k} {v}" for k, v in eng.tot.items()))
    print("  q-why counts " + "; ".join(f"{k}: " + ", ".join(f"{H.QWHY[c].split(' (')[0]} {v}"
                                                            for c, v in eng.why[k].items() if v)
                                         for k in "HSE"))
    print(f"  invariant violations {eng.viol}")
    for s in eng.first_bad:
        print("    " + s)
    return all(v == 0 for v in eng.viol.values())


def run_real(sym, tf, bars):
    df = rc.load((sym, tf), bars=bars)
    ctx = E.build_context(df, {"symbol": sym, "tf": SL.TF_MAP[tf]}, True, None, E.Registry(overrides=overrides(sym)))
    eng = CheckedEngine(ctx, upto="E7")
    t0 = time.time()
    eng.run()
    return report(f"{sym}_{tf}", ctx, eng, time.time() - t0, "E7")


def run_stress(sid):
    man = json.load(open(os.path.join(STRESS_OUT, "manifest.json")))
    meta = next(x for x in man["scenarios"] if x["id"] == sid)
    bars = json.load(open(os.path.join(STRESS_OUT, sid + ".json")))
    sc = {"symbol": meta["symbol"], "tf": meta["tf"]}
    for k in ("symbol_info", "lower"):
        if meta.get(k):
            sc[k] = meta[k]
    ctx = E.build_context(bars, sc, True, None, E.Registry())
    eng = CheckedEngine(ctx, upto="E1")
    t0 = time.time()
    eng.run()
    return report(sid, ctx, eng, time.time() - t0, "E1")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--no-stress", action="store_true")
    ap.add_argument("--plain", action="store_true",
                    help="the same checks with every module from its SUT-R provider file (no stand-ins)")
    a = ap.parse_args(argv)
    global PLAIN
    PLAIN = bool(a.plain)
    if PLAIN:
        print("--plain: every module from its SUT-R provider file; the stand-ins named below are NOT used")
    print("real: M13 sutr_htf.py, M12/M14 sutr_sessions.py, M01/M02 sutr_foundation.py, M06 sutr_lifecycle.py, "
          "M04/M05/M07 sutr_liquidity.py; stand-ins (part 1): M03 ref_s5_structure, M21 inert")
    ok = True
    for sym, tf in (("NQ", "1h"), ("ES", "5m"), ("BTC", "1h")):
        ok &= run_real(sym, tf, a.bars)
    if not a.no_stress:
        for sid in STRESS:
            ok &= run_stress(sid)
    print("no pre-registered statistic is computed or printed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
