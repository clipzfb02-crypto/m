"""Smoke run of M09, M10 and M16 (sutr_volatility.py) through the SUT-R engine, bar by bar (preparation only).

Not a unittest and not a statistic. Part 1 runs E0-E11 on the first 2,000 bars of NQ 1h, ES 5m and BTC 1h with every
provider file that exists (so M16 reads the real M08 trend state and the downstream M17/M18 run after it); part 2 runs
E0-E9 to completion on the stress scenarios that concern volatility and volume (S02 flat line, S05 gaps, S13 thin
holiday, S15-S18 volume zero / na / partial / spike, S19 12 bars, S22 data holes, S24 ES roll, S30-S32 DST, S37 FX,
S38 BTC, S39 weekly, S40 daily). On every engine bar it checks:
  M09  pct na or in [0, 100] and a multiple of 100/500 (F-16); pctIsDs = (<= 1h and a template, R-28); vState a VState
       and WARMUP <=> not latched or Hys undefined; the latch never reopens; volWarmNow => volWarm; Hys-B (F-18): a
       first state and every transition obey the thresholds, a transition only after the dwell, dwell +1 on a valid
       pi without change and held on an na pi; vStatePrev = the previous engine bar's vState; regimeChg as R-32 /
       VOL-06; g in {0, 1, 2}, None <=> psi na; shock => shockAge 0, else shockAge advances by the bar gap; shockWin =
       shockAge < ceil(H/4) (False before the first shock, None where shock is na); slotN an integer in [0, 20],
       ratio 1.0 while slotN < 5; slotWarmMin in [0, 5]; the TR table holds <= 48 slots of <= 20 values (ARCH §6.4);
  M10  wV in {0, wFeed / 2, wFeed}, 0 before bar 99 and on an na volume (R-34); RVOL na or >= 0, na while < 10
       sessions; thin = thinValid and RVOL <= 0.3; volDq WARMING only before bar 99, OK only with wV > 0; volume
       table <= 48 x 20;
  M16  the label starts with the VState name, names the trend iff M08 gave one, says "abnormal" iff shockAge <
       ceil(H/4); regimeChange = M09's regimeChg; expanded <=> EXPANDED; Q_reg = 1.0 iff gAge >= ceil(H/6), else 0.8;
  record  volPct and vState equal the M09 output on engine bars and hold it on the others (PERSIST);
  prefix  (part 1) the same run on the first 1,500 bars gives the same M09/M10/M16 outputs on those bars (causality).
Prints operation counts and invariant counters only: no state shares, no switch rates, no warm-up timing, no
pre-registered statistic (VALIDATION_PLAN §3).

Real modules: sutr_volatility.py (M09, M10, M16), sutr_foundation.py (M01, M02), sutr_sessions.py (M12, M14),
sutr_structure.py (M03, M08, M18), sutr_htf.py (M13), sutr_lifecycle.py (M06), sutr_liquidity.py (M04, M05, M07),
sutr_ranking.py (M17). STAND-INS (fixtures of this script, never SUT-R): M21 in both parts (resolve inert, f_shift 0:
the BUILD_PLAN S10 stub, as tests/smoke_structure.py); in part 2 also M03-M07 and M13 (default outputs, empty pools),
so that the volatility checks run on every scenario whatever those modules do there.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_sutr_volatility.py [--bars 2000] [--no-stress]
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
import sutr_structure as ST  # noqa: E402
import sutr_types as T  # noqa: E402
import sutr_volatility as V  # noqa: E402

TF_MAP = {"1h": "60", "5m": "5", "15m": "15", "4h": "240"}
STRESS = ("S02_flatline_synth", "S05_gaps_synth", "S13_thin_holiday_real", "S15_vol_zero_real", "S16_vol_nan_real",
          "S17_vol_partial_real", "S18_vol_spike_real", "S19_short_12_real", "S22_data_holes_real",
          "S24_roll_ES_midweek_real", "S30_dst_fall_1h_real", "S31_dst_us_spring_1m_real", "S32_dst_spring_5m_real",
          "S37_fx_synth", "S38_btc_1h_real", "S39_tf_weekly_btc", "S40_tf_daily_btc")
W, EXP = int(T.VState.WARMUP), int(T.VState.EXPANDED)


#: --plain: every module from its SUT-R provider file (no stand-ins); set by main()
PLAIN = False


def _ov(mods):
    return {} if PLAIN else mods


def m21_stand_in():
    ns = types.SimpleNamespace
    return ns(series_m21=lambda ctx: {"hiH": ctx.high.copy(), "loH": ctx.low.copy()}, init_m21=lambda ctx: T.M21State(),
              resolve_m21=lambda ctx, es, bar, bo: T.M21ResolveOut(), f_shift=lambda es, outcome, b: 0.0)


def part2_stand_ins():
    """Part 2: real M01/M02 (foundation), M12/M14 (sessions), M08 (structure), M09/M10/M16; inert M03-M07/M13/M21."""
    ns = types.SimpleNamespace
    return {
        "sutr_calibration": m21_stand_in(),
        "sutr_structure": ns(series_m03=lambda ctx: {}, init_m03=lambda ctx: ns(),
                             step_m03=lambda ctx, es, bar, bo: T.M03Out(),
                             series_m08=ST.series_m08, init_m08=ST.init_m08, step_m08=ST.step_m08),
        "sutr_htf": ns(series_m13=lambda ctx: {}, init_m13=lambda ctx: ns(),
                       step_m13=lambda ctx, es, bar, bo: T.M13Out()),
        "sutr_lifecycle": ns(init_m06=lambda ctx: T.M06State(), step_m06=lambda ctx, es, bar, bo: T.M06Out()),
        "sutr_liquidity": ns(init_m04=lambda ctx: T.M04State(), step_m04=lambda ctx, es, bar, bo: T.M04Out(),
                             step_m05=lambda ctx, es, bar, bo: T.M05Out(), init_m07=lambda ctx: T.M07State(),
                             step_m07=lambda ctx, es, bar, bo: T.M07Out()),
    }


class CheckedEngine(E.Engine):
    """The engine with the M09/M10/M16 invariants checked after every engine bar."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.viol = {k: 0 for k in ("pct", "pctIsDs", "vState", "latch", "hys", "prev", "regimeChg", "terc", "shock",
                                    "slot", "table", "wV", "rvol", "thin", "volDq", "label", "m16", "qReg",
                                    "record", "prefix")}
        self.ops = {k: 0 for k in ("engineBars", "preBarCalls", "pctValid", "hysSteps", "trTableWrites",
                                   "volTableWrites", "rvolValid", "labelWithTrend", "labelAbnormal")}
        self.first_bad = []
        self.prev = None
        self.out = {}

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 10:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def _pre_bar(self, bar):
        super()._pre_bar(bar)
        self.ops["preBarCalls"] += 1

    def _engine_bar(self, bar, bo):
        super()._engine_bar(bar, bo)
        o9, o10, o16, i, ctx = bo.m09, bo.m10, bo.m16, bar.i, self.ctx
        if o9 is None:
            return
        ops, st9 = self.ops, self.es.m09
        ops["engineBars"] += 1
        H = int(ctx.H)
        p = st9.hys
        # ---- M09 -------------------------------------------------------------------------------------------------
        pct = o9.pct
        if pct == pct:
            ops["pctValid"] += 1
            if not (0.0 <= pct <= 100.0) or abs(pct * 5.0 - round(pct * 5.0)) > 1e-9:
                self._bad("pct", i, pct)
        if o9.pctIsDs != (ctx.tfSec <= 3600 and V.template_of(ctx) is not None):
            self._bad("pctIsDs", i, o9.pctIsDs)
        if o9.vState not in {int(v) for v in T.VState}:
            self._bad("vState", i, o9.vState)
        if (o9.vState == W) != ((not o9.volWarm) or o9.hysState == -1):
            self._bad("vState", i, f"{o9.vState} warm {o9.volWarm} hys {o9.hysState}")
        if (o9.volWarmNow and not o9.volWarm) or (self.prev is not None and self.prev.volWarm and not o9.volWarm):
            self._bad("latch", i, f"{o9.volWarmNow} {o9.volWarm}")
        pin = pct if o9.volWarm else float("nan")
        pv = self.prev
        if pv is not None:
            if o9.vStatePrev != pv.vState:
                self._bad("prev", i, f"{o9.vStatePrev} != {pv.vState}")
            if pv.hysState == -1:
                if o9.hysState != -1:
                    ops["hysSteps"] += 1
                    want = 0 if pin <= p["enter_lo"] else (2 if pin >= p["enter_hi"] else 1)
                    if o9.hysState != want or o9.dwell != 0:
                        self._bad("hys", i, f"first {o9.hysState} pi {pin}")
            elif pin != pin:
                if (o9.hysState, o9.dwell) != (pv.hysState, pv.dwell):
                    self._bad("hys", i, "na pi moved the machine")
            else:
                ops["hysSteps"] += 1
                if o9.hysState == pv.hysState:
                    if o9.dwell != pv.dwell + 1:
                        self._bad("hys", i, f"dwell {pv.dwell} -> {o9.dwell}")
                else:
                    ok = pv.dwell >= p["dwell"] and o9.dwell == 0 and {
                        2: pin >= p["enter_hi"], 0: pin <= p["enter_lo"],
                        1: (pin < p["leave_hi"] and pin > p["enter_lo"]) if pv.hysState == 2 else
                           (pin > p["leave_lo"] and pin < p["enter_hi"]) if pv.hysState == 0 else False,
                    }[o9.hysState]
                    if not ok:
                        self._bad("hys", i, f"{pv.hysState}->{o9.hysState} pi {pin} dwell {pv.dwell}")
        chg = o9.vState != o9.vStatePrev and W not in (o9.vState, o9.vStatePrev)
        if o9.regimeChg != chg:
            self._bad("regimeChg", i, o9.regimeChg)
        if (o9.g is None) != (o9.psi != o9.psi) or (o9.g is not None and o9.g not in (0, 1, 2)):
            self._bad("terc", i, f"{o9.g} {o9.psi}")
        if o9.shock and o9.shockAge != 0:
            self._bad("shock", i, f"shock with age {o9.shockAge}")
        if (not o9.shock and pv is not None and pv.shockAge is not None
                and o9.shockAge != pv.shockAge + (i - self.prev_i)):
            self._bad("shock", i, f"age {pv.shockAge} -> {o9.shockAge}")
        k4 = math.ceil(H / 4)
        want_win = None if not o9.shockValid else (o9.shockAge is not None and o9.shockAge < k4)
        if o9.shockWin != want_win or o9.shockValid != (o9.shock is not None):
            self._bad("shock", i, f"win {o9.shockWin}")
        if o9.pctIsDs:
            n = o9.slotN
            if not (n == n and n == int(n) and 0 <= n <= 20) or (n < 5 and o9.dsRatio != 1.0):
                self._bad("slot", i, f"slotN {n} ratio {o9.dsRatio}")
            if o9.slotWarmMin is None or not (0 <= o9.slotWarmMin <= 5):
                self._bad("slot", i, f"slotWarmMin {o9.slotWarmMin}")
        elif o9.slotWarmMin is not None:
            self._bad("slot", i, "slotWarmMin without slots")
        # ---- M10 -------------------------------------------------------------------------------------------------
        if o10 is not None:
            v = float(ctx.volume[i])
            if o10.wV not in (0.0, o10.wFeed * 0.5, o10.wFeed) or ((i < 99 or v != v) and o10.wV != 0.0):
                self._bad("wV", i, f"{o10.wV} wFeed {o10.wFeed}")
            r = o10.rvol
            if (r == r and r < 0) or (r == r and not (o10.volSlotN >= 10)):
                self._bad("rvol", i, f"{r} n {o10.volSlotN}")
            ops["rvolValid"] += int(r == r)
            if o10.thinValid != (r == r) or o10.thin != (r == r and r <= 0.3):
                self._bad("thin", i, f"{o10.thin} {r}")
            if o10.volDq not in {int(d) for d in T.DQ} or (o10.volDq == int(T.DQ.WARMING) and i >= 99) or (
                    o10.volDq == int(T.DQ.OK) and not o10.wV > 0):
                self._bad("volDq", i, f"{o10.volDq} wV {o10.wV}")
        # ---- M16 -------------------------------------------------------------------------------------------------
        if o16 is not None:
            m08 = bo.m08
            trs = getattr(m08, "trState", None) if m08 is not None else None
            lab = o16.regimeLbl
            parts = lab.split(V.LABEL_SEP)
            abn = o9.shockAge is not None and o9.shockAge < k4
            if (parts[0] != T.VState(o9.vState).name or ("abnormal" in parts) != abn
                    or (len(parts) >= 2 and parts[1] in V.TREND_NAME.values()) != (trs is not None)):
                self._bad("label", i, f"{lab!r} trState {trs} age {o9.shockAge}")
            ops["labelWithTrend"] += int(trs is not None)
            ops["labelAbnormal"] += int(abn)
            if o16.regimeChange != o9.regimeChg or o16.expanded != (o9.vState == EXP):
                self._bad("m16", i, f"{o16.regimeChange} {o16.expanded}")
            q = 1.0 if (o9.gAge is not None and o9.gAge >= math.ceil(H / 6)) else 0.8
            if o16.qReg != q:
                self._bad("qReg", i, f"{o16.qReg} gAge {o9.gAge}")
        self.out[i] = (o9.pct, o9.vState, o9.dwell, o9.shockAge, o9.g, None if o10 is None else (o10.wV, o10.rvol),
                       None if o16 is None else (o16.regimeLbl, o16.regimeChange, o16.qReg))
        self.prev, self.prev_i = o9, i

    def finish(self):
        st9, st10 = self.es.m09, self.es.m10
        self.ops["trTableWrites"] = st9.table.updates
        self.ops["volTableWrites"] = st10.table.updates
        for tb in (st9.table, st10.table):
            if len(tb.rings) > 48 or any(len(r) > 20 for r in tb.rings.values()):
                self._bad("table", -1, f"{len(tb.rings)} slots")
        rec = self.rec
        last = (float("nan"), -1)                       # record vState = R-73 code (VState - 1), default -1
        for i in range(self.ctx.n):
            if i in self.out:
                last = (self.out[i][0], T.vstate_code(self.out[i][1]))
            got = (rec["volPct"][i], rec["vState"][i])
            if not (got[1] == last[1] and (got[0] == last[0] or (got[0] != got[0] and last[0] != last[0]))):
                self._bad("record", i, f"{got} != {last}")
                break


def report(name, ctx, eng, dt_, upto, extra=""):
    eng.finish()
    st9, st10 = eng.es.m09, eng.es.m10
    print(f"{name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt_:.2f} s through E0-{upto}; slots "
          f"{'yes' if st9.useDs else 'no (R-28)'}; H {ctx.H}{extra}")
    print("  operation counts " + ", ".join(f"{k} {v}" for k, v in eng.ops.items()))
    t9, t10 = st9.table, st10.table
    print(f"  TR table: commits {t9.commits}, slots {len(t9.rings)}, empty occurrences {t9.emptyOcc}, same-slot new "
          f"occurrences {t9.sameSlotNewOcc}; volume table: commits {t10.commits}, slots {len(t10.rings)}, empty "
          f"occurrences {t10.emptyOcc}; latch catch-up bars {st9.catchUpBars}")
    print(f"  invariant violations {eng.viol}")
    for s in eng.first_bad:
        print("    " + s)
    return all(v == 0 for v in eng.viol.values())


def run_real(sym, tf, bars, prefix):
    df = rc.load((sym, tf), bars=bars)
    sc = {"symbol": sym, "tf": TF_MAP[tf]}
    ctx = E.build_context(df, sc, True, None, E.Registry(overrides=_ov({"sutr_calibration": m21_stand_in()})))
    eng = CheckedEngine(ctx, upto="E11")
    t0 = time.time()
    eng.run()
    dt_ = time.time() - t0
    extra = ""
    if prefix and prefix < ctx.n:
        ctx2 = E.build_context(df.iloc[:prefix].reset_index(drop=True), sc, True, None,
                               E.Registry(overrides=_ov({"sutr_calibration": m21_stand_in()})))
        eng2 = CheckedEngine(ctx2, upto="E9")
        eng2.run()
        diff = [i for i in eng2.out if repr(eng2.out[i]) != repr(eng.out.get(i))]
        eng.viol["prefix"] += len(diff)
        if diff:
            eng.first_bad.append(f"prefix run differs first at bar {diff[0]}")
        extra = f"; prefix run {prefix} bars compared on {len(eng2.out)} engine bars"
    return report(f"{sym}_{tf}", ctx, eng, dt_, "E11", extra)


def run_stress(sid):
    man = json.load(open(os.path.join(STRESS_OUT, "manifest.json")))
    meta = next(x for x in man["scenarios"] if x["id"] == sid)
    bars = json.load(open(os.path.join(STRESS_OUT, sid + ".json")))
    sc = {"symbol": meta["symbol"], "tf": meta["tf"]}
    for k in ("symbol_info", "lower"):
        if meta.get(k):
            sc[k] = meta[k]
    ctx = E.build_context(bars, sc, True, None, E.Registry(overrides=_ov(part2_stand_ins())))
    eng = CheckedEngine(ctx, upto="E9")
    t0 = time.time()
    eng.run()
    return report(sid, ctx, eng, time.time() - t0, "E9")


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
    print("part 1 real: M09/M10/M16 sutr_volatility.py, M01/M02 sutr_foundation.py, M12/M14 sutr_sessions.py, "
          "M03/M08/M18 sutr_structure.py, M13 sutr_htf.py, M06 sutr_lifecycle.py, M04/M05/M07 sutr_liquidity.py, "
          "M17 sutr_ranking.py; STAND-IN: M21 (inert, f_shift 0)")
    ok = True
    for name in a.data:
        sym, tf = name.split("_")
        ok &= run_real(sym, tf, a.bars, a.prefix)
    if not a.no_stress:
        print("part 2 real: M09/M10/M16, M01/M02, M12/M14, M08; STAND-INS: M03-M07, M13, M21 (default outputs)")
        for sid in STRESS:
            ok &= run_stress(sid)
    print("no state shares, switch rates, warm-up timing or pre-registered statistic is computed or printed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
