"""Smoke run of M20 (sutr_forecast.py) through the SUT-R engine, bar by bar (preparation only).

Not a unittest and not a statistic. Part 1 runs E0-E12 on the first 2,000 bars of NQ 1h, ES 5m and BTC 1h with every
provider file that exists (M20 reads the real M01 integrity share, M02 ATR, M09 tercile and M16 Q_reg); part 2 runs
E0-E12 to completion on the stress scenarios that concern the cone (S05 gaps, S13 thin holiday, S19 12 bars, S22 data
holes, S24 ES roll, S30-S32 DST, S37 FX, S38 BTC, S39 weekly, S40 daily). On every engine bar it checks:
  rings     every ring R_{k,g} holds <= W_g = 33 H values; nH = the sizes of R_{H,0..2}; sum of all ring sizes =
            appends - evictions (conservation); appended <= |K(H)|;
  status    coneStatusRaw is the F-40 machine on (n_T, pooled) recomputed here (g na -> NONE; n_T >= 25H NORMAL;
            >= 10H PROVISIONAL; pooled >= 10H U0; else NONE); coneStatus = the raw status with NORMAL -> PROVISIONAL
            under the run's cap; rangeOk as AF-5; nEffH = n_T / H; the counts per status add up to the engine bars;
  range     rangeQ10 <= rangeQ90 when both are numbers; both na iff NONE (or A na); q10H <= q50H <= q90H;
  EM_H      > 0 whenever A > 0 and the tercile median is positive; emFallback iff g na or n_T < 10 H;
  coverage  origins only on tau % S == 0 and bar_index >= 513; covN <= N_cov; covIn + covBelowN + covAboveN = covN;
            origins = scored + discarded + pending; covHat in [0, 1], na iff covNeff < 25;
  FQS       in [0, 100] or na; na iff g na; qData = 1 - M01 integShareH;
  g         gMismatch = 0 (M09 output = M09 series); fallbackG = 0 when the series exists;
  record    rangeQ10 / rangeQ90 / covHat / coneStatus / nEffH equal the last engine-bar output (PERSIST);
  prefix    (part 1) the same run on the first 1,500 bars gives identical M20 outputs on those bars (causality).
Prints operation counts and invariant counters only: no coverage values, no status shares, no FQS levels, no
pre-registered statistic (VALIDATION_PLAN §3).

Real modules: sutr_forecast.py (M20), sutr_foundation.py (M01, M02), sutr_sessions.py (M12, M14), sutr_htf.py (M13),
sutr_structure.py (M03, M08, M18), sutr_volatility.py (M09, M10, M16), sutr_lifecycle.py (M06), sutr_liquidity.py
(M04, M05, M07), sutr_ranking.py (M17). STAND-IN (a fixture of this script, never SUT-R): M21 (resolve inert, f_shift
0: the BUILD_PLAN S10 stub). sutr_calibration.py is another writer's work in progress and is deliberately not loaded:
M20 and M22 read nothing from M21, so these checks do not depend on it.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_sutr_forecast.py [--bars 2000] [--no-stress]
"""
import argparse
import json
import math
import os
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
STRESS_OUT = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "stress", "out"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_forecast as F  # noqa: E402
import sutr_types as T  # noqa: E402

TF_MAP = {"1h": "60", "5m": "5", "15m": "15", "4h": "240"}
STRESS = ("S05_gaps_synth", "S13_thin_holiday_real", "S19_short_12_real", "S22_data_holes_real",
          "S24_roll_ES_midweek_real", "S30_dst_fall_1h_real", "S31_dst_us_spring_1m_real", "S32_dst_spring_5m_real",
          "S37_fx_synth", "S38_btc_1h_real", "S39_tf_weekly_btc", "S40_tf_daily_btc")
CS = T.ConeStatus
PERSIST_M20 = ("rangeQ10", "rangeQ90", "covHat", "coneStatus", "nEffH")


def nan_eq(a, b):
    return (a != a and b != b) or a == b


def m21_stand_in():
    """STAND-IN M21 (BUILD_PLAN S10 stub): inert resolve, f_shift 0. Not SUT-R."""
    ns = types.SimpleNamespace
    return ns(series_m21=lambda ctx: {"hiH": ctx.high.copy(), "loH": ctx.low.copy()}, init_m21=lambda ctx: T.M21State(),
              resolve_m21=lambda ctx, es, bar, bo: T.M21ResolveOut(), f_shift=lambda es, outcome, b: 0.0)


#: --plain: every module from its SUT-R provider file (no stand-ins); set by main()
PLAIN = False


def overrides():
    return {} if PLAIN else {"sutr_calibration": m21_stand_in()}


class ConeChecks:
    """M20 invariants (mixed into the engine subclass)."""

    def init_m20_checks(self):
        self.viol = {k: 0 for k in ("ringCap", "nH", "conserve", "appended", "status", "rangeOk", "nEffH", "range",
                                    "quantiles", "emH", "emFallback", "origin", "covN", "covSplit", "covFlow",
                                    "covHat", "fqs", "qData", "gMismatch", "fallbackG", "record", "prefix")}
        self.ops = {k: 0 for k in ("engineBars", "appends", "origins", "scored", "discarded", "rangeBars",
                                   "emModelBars", "emZeroMedian", "covHatBars", "fqsBars", "capBars")}
        self.first_bad = []
        self.out20 = {}
        self.last20 = None

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 10:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def check_m20(self, bar, bo):
        o, i, st, ctx = bo.m20, bar.i, self.es.m20, self.ctx
        if o is None:
            return
        ops = self.ops
        ops["engineBars"] += 1
        self.out20[i] = repr(o)
        H = st.H
        sizes = {key: r.size() for key, r in st.rings.items()}
        if max(sizes.values()) > st.W_g:
            self._bad("ringCap", i, max(sizes.values()))
        if tuple(sizes[(H, g)] for g in range(3)) != tuple(o.nH):
            self._bad("nH", i, o.nH)
        c = st.counts
        if sum(sizes.values()) != c["appends"] - c["evicted"]:
            self._bad("conserve", i, f"{sum(sizes.values())} != {c['appends']} - {c['evicted']}")
        if not (0 <= o.appended <= len(st.anchors)):
            self._bad("appended", i, o.appended)
        ops["appends"] += o.appended
        # status (F-40)
        g = o.terc
        nT = None if g is None else o.nH[g]
        pooled = sum(o.nH)
        if g is None:
            raw = CS.NONE
        elif nT >= T.CONE_NORMAL_NEFF * H:
            raw = CS.NORMAL
        elif nT >= T.CONE_PROV_NEFF * H:
            raw = CS.PROVISIONAL
        elif pooled >= T.CONE_PROV_NEFF * H:
            raw = CS.U0
        else:
            raw = CS.NONE
        capped = CS.PROVISIONAL if (raw == CS.NORMAL and st.cap) else raw
        ops["capBars"] += int(capped != raw)
        if (o.coneStatusRaw, o.coneStatus) != (int(raw), int(capped)):
            self._bad("status", i, f"{o.coneStatusRaw}/{o.coneStatus} want {int(raw)}/{int(capped)}")
        want_ok = capped == CS.NORMAL or (capped == CS.PROVISIONAL and ctx.inputs.rangeNeeded != "Full")
        if o.rangeOk != want_ok:
            self._bad("rangeOk", i, o.rangeOk)
        if g is not None and o.nEffH != nT / H:
            self._bad("nEffH", i, o.nEffH)
        # range and band
        a = bo.m02.atr14
        a_ok = a == a and a > 0
        lo, hi = o.rangeQ10, o.rangeQ90
        if (lo == lo) != (hi == hi) or (lo == lo) != (capped != CS.NONE and a_ok):
            self._bad("range", i, f"{lo} {hi} status {int(capped)}")
        if lo == lo and hi == hi:
            ops["rangeBars"] += 1
            if not lo <= hi:
                self._bad("range", i, f"{lo} > {hi}")
        if o.q10H == o.q10H and not (o.q10H <= o.q50H <= o.q90H):
            self._bad("quantiles", i, (o.q10H, o.q50H, o.q90H))
        # EM_H (F-41; R-37)
        fb = g is None or nT < T.CONE_PROV_NEFF * H
        if o.emFallback != fb:
            self._bad("emFallback", i, o.emFallback)
        ops["emModelBars"] += int(not fb)
        if a_ok:
            if not fb and not o.M_Hg > 0:
                ops["emZeroMedian"] += 1
            elif not o.EM_H > 0:
                self._bad("emH", i, o.EM_H)
        elif o.EM_H == o.EM_H:
            self._bad("emH", i, f"EM_H {o.EM_H} with A {a}")
        # coverage (F-42; FORECAST §4.1)
        if o.covOrigin and not (bar.tau % st.S == 0 and i >= T.WARMUP_BARS):
            self._bad("origin", i, f"tau {bar.tau} S {st.S}")
        if o.covN > st.N_cov:
            self._bad("covN", i, o.covN)
        if o.covIn + o.covBelowN + o.covAboveN != o.covN:
            self._bad("covSplit", i, (o.covIn, o.covBelowN, o.covAboveN, o.covN))
        if c["origins"] != c["scored"] + c["discarded"] + o.covPending:
            self._bad("covFlow", i, (c["origins"], c["scored"], c["discarded"], o.covPending))
        if o.covHat == o.covHat:
            ops["covHatBars"] += 1
            if not 0.0 <= o.covHat <= 1.0 or o.covNeff < F.FQS_N0:
                self._bad("covHat", i, (o.covHat, o.covNeff))
        elif o.covN and o.covNeff >= F.FQS_N0:
            self._bad("covHat", i, "na at covNeff >= 25")
        # FQS (F-43; R-38)
        if o.fqs == o.fqs:
            ops["fqsBars"] += 1
            if not 0.0 <= o.fqs <= 100.0 or g is None:
                self._bad("fqs", i, o.fqs)
        elif g is not None and o.qData == o.qData and o.qReg == o.qReg:
            self._bad("fqs", i, "na with g")
        if not nan_eq(o.qData, 1.0 - float(bo.m01.integShareH)):
            self._bad("qData", i, o.qData)
        self.last20 = o

    def finish_m20(self):
        c, st = self.es.m20.counts, self.es.m20
        for k in ("origins", "scored", "discarded"):
            self.ops[k] = c[k]
        self.viol["gMismatch"] = c["gMismatch"]
        if st.terc is not None:
            self.viol["fallbackG"] = c["fallbackG"]
        if sum(c[k] for k in ("u0Bars", "noneBars", "provBars", "normalBars")) != c["engineBars"]:
            self._bad("status", -1, "status counts do not add up")
        rec = self.rec
        last = None
        for j in range(self.ctx.n):
            if rec["engine"][j]:
                last = {k: rec[k][j] for k in PERSIST_M20}
                continue
            if last is None:                  # before the first engine bar the record holds the field defaults
                continue
            for k in PERSIST_M20:
                if not nan_eq(rec[k][j], last[k]):
                    self._bad("record", j, f"{k} {rec[k][j]} != {last[k]}")
                    break


class CheckedEngine(ConeChecks, E.Engine):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.init_m20_checks()

    def _engine_bar(self, bar, bo):
        super()._engine_bar(bar, bo)
        self.check_m20(bar, bo)

    def finish(self):
        self.finish_m20()


def report(name, ctx, eng, dt_, upto, extra=""):
    eng.finish()
    st = eng.es.m20
    print(f"{name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt_:.2f} s through E0-{upto}; H {ctx.H}, anchors "
          f"{list(st.anchors)}, W_g {st.W_g}, S {st.S}, N_cov {st.N_cov}, cap {st.cap}{extra}")
    print("  operation counts " + ", ".join(f"{k} {v}" for k, v in eng.ops.items()))
    c = st.counts
    print("  M20 counters " + ", ".join(f"{k} {c[k]}" for k in ("appends", "evicted", "skipA", "skipG", "skipHole",
                                                                   "skipNaZ", "fallbackG", "gMismatch")))
    print(f"  invariant violations {eng.viol}")
    for s in eng.first_bad:
        print("    " + s)
    return all(v == 0 for v in eng.viol.values())


def load_real(sym, tf, bars):
    return rc.load((sym, tf), bars=bars), {"symbol": sym, "tf": TF_MAP[tf]}


def load_stress(sid):
    man = json.load(open(os.path.join(STRESS_OUT, "manifest.json")))
    meta = next(x for x in man["scenarios"] if x["id"] == sid)
    bars = json.load(open(os.path.join(STRESS_OUT, sid + ".json")))
    sc = {"symbol": meta["symbol"], "tf": meta["tf"]}
    for k in ("symbol_info", "lower"):
        if meta.get(k):
            sc[k] = meta[k]
    return bars, sc


def run_one(name, data, sc, engine_cls, upto, inputs=None, prefix=0):
    ctx = E.build_context(data, sc, True, inputs, E.Registry(overrides=overrides()))
    eng = engine_cls(ctx, upto=upto)
    t0 = time.time()
    eng.run()
    dt_ = time.time() - t0
    extra = ""
    if prefix and prefix < ctx.n:
        ctx2 = E.build_context(data.iloc[:prefix].reset_index(drop=True), sc, True, inputs,
                               E.Registry(overrides=overrides()))
        eng2 = engine_cls(ctx2, upto=upto)
        eng2.run()
        diff = [i for i in eng2.out20 if eng2.out20[i] != eng.out20.get(i)]
        if hasattr(eng2, "out22"):
            diff += [i for i in eng2.out22 if eng2.out22[i] != eng.out22.get(i)]
        eng.viol["prefix"] += len(diff)
        if diff:
            eng.first_bad.append(f"prefix run differs first at bar {min(diff)}")
        extra = f"; prefix run {prefix} bars compared on {len(eng2.out20)} engine bars"
    return report(name, ctx, eng, dt_, upto, extra)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--prefix", type=int, default=1500, help="bars of the causality re-run (0 = off)")
    ap.add_argument("--data", nargs="+", default=["NQ_1h", "ES_5m", "BTC_1h"])
    ap.add_argument("--no-stress", action="store_true")
    ap.add_argument("--plain", action="store_true",
                    help="the same checks with every module from its SUT-R provider file (no stand-ins)")
    a = ap.parse_args(argv)
    global PLAIN
    PLAIN = bool(a.plain)
    if PLAIN:
        print("--plain: every module from its SUT-R provider file; the stand-ins named below are NOT used")
    print("real: M20 sutr_forecast.py, M01/M02 sutr_foundation.py, M12/M14 sutr_sessions.py, M13 sutr_htf.py, "
          "M03/M08/M18 sutr_structure.py, M09/M10/M16 sutr_volatility.py, M06 sutr_lifecycle.py, M04/M05/M07 "
          "sutr_liquidity.py, M17 sutr_ranking.py; "
          "STAND-IN: M21 (inert resolve, f_shift 0; sutr_calibration.py not loaded)")
    ok = True
    for name in a.data:
        sym, tf = name.split("_")
        df, sc = load_real(sym, tf, a.bars)
        ok &= run_one(name, df, sc, CheckedEngine, "E12", prefix=a.prefix)
    if not a.no_stress:
        for sid in STRESS:
            bars, sc = load_stress(sid)
            ok &= run_one(sid, bars, sc, CheckedEngine, "E12")
    print("no coverage value, status share, FQS level or pre-registered statistic is computed or printed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
