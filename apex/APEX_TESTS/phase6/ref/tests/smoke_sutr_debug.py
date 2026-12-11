"""Smoke run of M26 (sutr_debug.py) through the whole SUT-R engine, bar by bar (preparation only).

Not a unittest and not a statistic. Part 1 runs the full engine (E0-E17 and Phase C) on the first 2,000 bars of NQ 1h
and ES 5m (and any --data) with EVERY provider file (no stand-ins), then NQ 1h under Debug with an unconfirmed last
bar. Part 2 runs it to completion on stress scenarios (S05 gaps, S19 12 bars, S22 data holes, S24 ES roll, S30 DST
fall 1h). Checks:
  E17 (every engine bar)  bo.m26 is an M26OutX; inv is cumulative (inv_t = inv_{t-1} + hits_t, never decreasing) and
       covers every INV_KEYS name; the log ring holds <= 64 entries and grows by exactly logAdded until full;
       independent recounts of three counters with code of this script: duplicate keys among lqPool + imPark +
       lqWatch (R-8), collection sizes against ARCH §6.4 CAP, and a key inserted this bar already traded through by
       this bar's high / low (X-ARRIVE);
  record  invHits = sum(inv) on engine bars and the previous value elsewhere (PERSIST);
  end  X-GAP recomputed for the whole run with numpy (gapBar_i vs abs(O_i - C_{i-1}) > 4 A_{i-1} on engine bars)
       agrees with M26's counter; audit_m26 (path end = the anchor close, cone shape, object caps) all 0;
  prefix  (part 1, default inputs) the same run on the first 1,500 bars gives the same M26 outputs on those bars.
Prints the invariant counters (all must be 0), the non-violation reports that carry no marker information
(mergePairsLater, xBandRetained, gapUnchecked, xPathUnchecked) and flags only: no marker, tag or outcome count, no
pre-registered statistic (VALIDATION_PLAN §3).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_sutr_debug.py [--bars 2000] [--no-stress]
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

import numpy as np  # noqa: E402

import refcommon as rc  # noqa: E402
import sutr_debug as D  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_types as T  # noqa: E402

TF_MAP = {"1h": "60", "5m": "5", "15m": "15", "4h": "240"}
STRESS = ("S05_gaps_synth", "S19_short_12_real", "S22_data_holes_real", "S24_roll_ES_midweek_real",
          "S30_dst_fall_1h_real")
PRINT_REPORTS = ("mergePairsLater", "xBandRetained", "gapUnchecked", "xPathUnchecked")


class CheckedEngine(E.Engine):
    """The engine with M26's outputs checked after E17 of every engine bar."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.viol = {k: 0 for k in ("type", "keys", "cumulative", "logRing", "dupKey", "caps", "arrive", "record",
                                    "gap", "audit", "prefix")}
        self.first_bad = []
        self.out = {}
        self.invSum = {}
        self._inv = None
        self._ring = 0

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 8:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def _engine_bar(self, bar, bo):
        super()._engine_bar(bar, bo)
        es, i, o = self.es, bar.i, bo.m26
        if not isinstance(o, D.M26OutX):
            self._bad("type", i, type(o).__name__)
            return
        if not set(D.INV_KEYS) <= set(o.inv):
            self._bad("keys", i, "missing counters")
        prev = self._inv or {}
        want = dict(prev)
        for k, v in o.hits.items():
            want[k] = want.get(k, 0) + v
        if any(o.inv.get(k, 0) != want.get(k, 0) for k in set(o.inv) | set(want)) or \
                any(o.inv.get(k, 0) < v for k, v in prev.items()):
            self._bad("cumulative", i, "inv is not the running sum of hits")
        self._inv = dict(o.inv)
        n = len(es.m26.logRing)
        if n > 64 or n != min(64, self._ring + o.logAdded):
            self._bad("logRing", i, f"{n} after {self._ring} + {o.logAdded}")
        self._ring = n
        # independent recounts
        pool, park, watch = list(es.m04.lqPool), list(es.m04.imPark), list(es.m06.lqWatch)
        keys = [x.key() for x in pool + park] + [w.key() for w in watch]
        if (len(keys) - len(set(keys)) > 0) != (o.hits.get("xMerge_dupKey", 0) > 0):
            self._bad("dupKey", i, "recount differs")
        sizes = {"lqPool": len(pool), "imPark": len(park), "lqWatch": len(watch), "lqReg": len(es.m04.lqReg),
                 "deadKeys": len(es.m06.deadKeys), "imFvg": len(es.m07.imFvg), "imOb": len(es.m07.imOb),
                 "imIfvg": len(es.m07.imIfvg), "markers": len(es.m25.markers), "tags": len(es.m25.tags)}
        for k, v in sizes.items():
            if (v > T.CAP[k]) != (o.hits.get(f"xCaps_{k}", 0) > 0):
                self._bad("caps", i, k)
        new = set(bo.m04.inserted)
        arr = sum(1 for x in pool if x.key() in new and
                  (bar.high > x.price if x.side > 0 else bar.low < x.price))
        if arr != o.hits.get("xArrive", 0):
            self._bad("arrive", i, f"{arr} vs {o.hits.get('xArrive', 0)}")
        self.invSum[i] = sum(o.inv.values())
        self.out[i] = repr((sorted(o.inv.items()), sorted(o.hits.items()), sorted(o.reports.items()), o.logAdded))

    def finish(self, res):
        ctx, st = self.ctx, self.es.m26
        rec = res["records"]
        eng = np.asarray(rec["engine"], dtype=bool)
        last = 0
        for i in range(ctx.n):
            if eng[i]:
                last = self.invSum.get(i, last)
            if int(rec["invHits"][i]) != last:
                self._bad("record", i, f"{rec['invHits'][i]} vs {last}")
        if st is not None and "gapBar" in ctx.series:
            O, C, A, g = ctx.open, ctx.close, ctx.series["atr14"], np.asarray(ctx.series["gapBar"], dtype=bool)
            idx = np.flatnonzero(eng[1:]) + 1
            ok = ~np.isnan(A[idx - 1]) & ~np.isnan(C[idx - 1])
            idx = idx[ok]
            oracle = np.abs(O[idx] - C[idx - 1]) > T.GAP_ATR * A[idx - 1]
            if int(np.sum(oracle != g[idx])) != st.inv.get("xGap", 0):
                self._bad("gap", ctx.n - 1, "numpy recount differs from M26")
        a = D.audit_m26(ctx, self.es)
        bad = {k: v for k, v in a.items() if k not in ("pathChecked", "coneChecked") and v}
        if bad:
            self._bad("audit", ctx.n - 1, str(bad))
        self.audit = a


def report(name, ctx, eng, dt_, extra=""):
    st = eng.es.m26
    print(f"{name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt_:.2f} s, H {ctx.H}, display "
          f"{ctx.inputs.display}{extra}")
    if st is None:
        print("  M26 never ran (no engine bar)")
    else:
        nz = {k: v for k, v in st.inv.items() if v}
        print(f"  invariant counters: {len(st.inv)} names ({sum(1 for k in st.inv if k.startswith('m06_'))} from "
              f"M06), all zero: {'yes' if not nz else 'NO ' + str(nz)}")
        print("  reports (not violations) " + ", ".join(f"{k} {st.reports[k]}" for k in PRINT_REPORTS)
              + f", xConfUnchecked>0 {'yes' if st.reports['xConfUnchecked'] else 'no'}; log ring "
              f"{len(st.logRing)}/64; engine bars seen {st.engineBars}")
        a = getattr(eng, "audit", {})
        print(f"  audit_m26: path checked {'yes' if a.get('pathChecked') else 'no'}, cone checked "
              f"{'yes' if a.get('coneChecked') else 'no'}, violations "
              f"{sum(v for k, v in a.items() if k not in ('pathChecked', 'coneChecked'))}")
        for s in st.firstBad:
            print("    M26: " + s)
    print(f"  smoke violations {eng.viol}")
    for s in eng.first_bad:
        print("    " + s)
    clean = st is None or not any(st.inv.values())
    return clean and all(v == 0 for v in eng.viol.values())


def _run(ctx):
    eng = CheckedEngine(ctx)
    t0 = time.time()
    res = eng.run()
    dt_ = time.time() - t0
    eng.finish(res)
    return eng, dt_


def run_real(sym, tf, bars, prefix, inputs=None, confirmed=True, label=""):
    df = rc.load((sym, tf), bars=bars)
    sc = {"symbol": sym, "tf": TF_MAP[tf]}
    ctx = E.build_context(df, sc, confirmed, inputs, E.Registry())
    eng, dt_ = _run(ctx)
    extra = f" [{label}]" if label else ""
    if prefix and prefix < ctx.n:
        ctx2 = E.build_context(df.iloc[:prefix].reset_index(drop=True), sc, True, inputs, E.Registry())
        eng2, _ = _run(ctx2)
        diff = [i for i in eng2.out if eng2.out[i] != eng.out.get(i)]
        eng.viol["prefix"] += len(diff)
        if diff:
            eng.first_bad.append(f"prefix run differs first at bar {diff[0]}")
        extra += f"; prefix run {prefix} bars compared on {len(eng2.out)} engine bars"
    return report(f"{sym}_{tf}", ctx, eng, dt_, extra)


def run_stress(sid):
    man = json.load(open(os.path.join(STRESS_OUT, "manifest.json")))
    meta = next(x for x in man["scenarios"] if x["id"] == sid)
    bars = json.load(open(os.path.join(STRESS_OUT, sid + ".json")))
    sc = {"symbol": meta["symbol"], "tf": meta["tf"]}
    for k in ("symbol_info", "lower"):
        if meta.get(k):
            sc[k] = meta[k]
    ctx = E.build_context(bars, sc, True, None, E.Registry())
    eng, dt_ = _run(ctx)
    return report(sid, ctx, eng, dt_)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--prefix", type=int, default=1500, help="bars of the causality re-run (0 = off)")
    ap.add_argument("--data", nargs="+", default=["NQ_1h", "ES_5m"])
    ap.add_argument("--no-variants", action="store_true")
    ap.add_argument("--no-stress", action="store_true")
    ap.add_argument("--plain", action="store_true",
                    help="accepted for uniformity with the other smokes: this smoke always runs every provider file")
    a = ap.parse_args(argv)
    print("real: every SUT-R provider file (M01-M26; M11, M15, M19 excluded by the engine); no stand-ins")
    ok = True
    for name in a.data:
        sym, tf = name.split("_")
        ok &= run_real(sym, tf, a.bars, a.prefix)
    if not a.no_variants:
        sym, tf = a.data[0].split("_")
        ok &= run_real(sym, tf, a.bars, 0, inputs={"display": "Debug"}, confirmed=False,
                       label="Debug, unconfirmed last bar")
    if not a.no_stress:
        for sid in STRESS:
            ok &= run_stress(sid)
    print("ALL INVARIANTS HOLD" if ok else "INVARIANT VIOLATIONS (see above)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
