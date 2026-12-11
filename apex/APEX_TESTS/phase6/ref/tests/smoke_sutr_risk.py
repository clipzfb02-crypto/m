"""Smoke run of M22 and its read API f_crrP (sutr_risk.py) through the SUT-R engine, bar by bar (preparation only).

Not a unittest and not a statistic. Runs E0-E13 on the first 2,000 bars of NQ 1h (twice: the defaults, then FAST +
Fixed contracts + STRESS costs), ES 5m and BTC 1h with every provider file that exists, then on the stress scenarios
of tests/smoke_sutr_forecast.py (gaps, thin holiday, 12 bars, data holes, ES roll, DST, FX, BTC, weekly, daily). Every
M20 invariant of that script is checked again (M22 reads EM_H), and on every engine bar and side:
  stop      na, or 0.5 <= b <= 8 with b = S/A, S = abs(C - I), I beyond C on the stop side, the stop an Active point
            pool of es.m04.lqPool (state in {4, 5, 6, 11}, not a zone), stopKey set iff a stop;
  cost      c na iff costState INCOMPLETE, else c >= 0; cTicks * mintick = c; thin only under the CME template;
            cmrH = c / EM_H;
  ratios    crr = c/S, rrG = D/S and rrN = (D - c)/(S + c) when a target, be = (1 + crr)/(1 + D/S) and equal to
            1/(1 + rrN) within 1e-12 relative, drag = -crr;
  breaks    every listed k in [0, H - 1] (R-66), at most 3, ascending; brkCount None iff gapUnknown iff no template;
            gapR na iff stop, target or template is missing, else 0 <= gapR <= sum of the listed g; nTerms <= the
            listed breaks; crrP = crr + gapR, lReal = 1 + crr + gapR, crrPfix = (c + S gapR)/(1.9 A) with a template,
            all three na without one (R-42);
  ladder    the rung flags of rungs 1, 11, 2, 3, 4, 5, 6, 7, 8, 9, 10 recomputed here from the outputs; tradeRung =
            the first set flag in ladder order; tradeState / tradeN / tradeReason = RUNGS[tradeRung]; reason "" iff OK;
            tradeCode = 100 tradeState + tradeN;
  f_crrP    f_crrP(side, plan.S) after E13 = plan.crrP (plan.crrPfix under Fixed contracts), na-equal, bit for bit;
  M12       the break list and template agree with M12Out (m12BrkMismatch = m12TplMismatch = 0);
  record    tradeStateUp / tradeStateDn equal the last engine-bar output (PERSIST);
  prefix    (real data) the same run on the first 1,500 bars gives identical M20 and M22 outputs on those bars.
Prints operation counts and invariant counters only: no trade-state shares, no CRR levels, no pre-registered statistic
(VALIDATION_PLAN §3).

Real modules and the one STAND-IN (M21 inert, f_shift 0; sutr_calibration.py, another writer's work in progress, is
not loaded): as tests/smoke_sutr_forecast.py, plus M22 sutr_risk.py. M14 reads no event list here (input default empty).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_sutr_risk.py [--bars 2000] [--no-stress]
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import ref_s13_risk as S13  # noqa: E402
import smoke_sutr_forecast as SF  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_risk as R  # noqa: E402
import sutr_types as T  # noqa: E402

nan_eq = SF.nan_eq
PERSIST_M22 = ("tradeStateUp", "tradeStateDn")
VARIANT = {"mode": "FAST", "sizing": "Fixed contracts", "costScenario": "STRESS"}


def rel_close(a, b, tol=1e-12):
    return nan_eq(a, b) or abs(a - b) <= tol * max(abs(a), abs(b))


class CheckedEngine(SF.CheckedEngine):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for k in ("stop", "stopKey", "cost", "thin", "cmr", "ratios", "be", "breaks", "gap", "crrP", "ladder",
                  "reason", "fCrrP", "m12", "record22"):
            self.viol[k] = 0
        self.ops22 = {k: 0 for k in ("engineBars", "sides", "fCrrPCalls", "gapUnknownBars", "listedBreaks")}
        self.out22 = {}

    def _engine_bar(self, bar, bo):
        super()._engine_bar(bar, bo)
        if bo.m22 is not None:
            self.check_m22(bar, bo)

    def check_m22(self, bar, bo):
        o, i, ctx, st = bo.m22, bar.i, self.ctx, self.es.m22
        ops = self.ops22
        ops["engineBars"] += 1
        self.out22[i] = repr(o)
        C, A, H = bar.close, float(bo.m02.atr14), int(ctx.H)
        no_tpl = st.tpl is None
        if o.gapUnknown != no_tpl or (o.brkCount is None) != no_tpl or o.template != st.tpl:
            self._bad("breaks", i, f"gapUnknown {o.gapUnknown} brkCount {o.brkCount} tpl {st.tpl}")
        ops["gapUnknownBars"] += int(o.gapUnknown)
        ks = list(o.brkK)
        ops["listedBreaks"] += len(ks)
        if len(ks) > T.MAX_BREAK_TERMS or ks != sorted(ks) or any(not 0 <= k <= H - 1 for k in ks) \
                or len(o.brkType) != len(ks):
            self._bad("breaks", i, ks)
        gsum = sum(T.BREAK_G_R[ty] for ty in o.brkType)
        if o.thin and st.tpl != "CME":
            self._bad("thin", i, st.tpl)
        if not nan_eq(o.cmrH, R._div(o.plan[1].c, bo.m20.EM_H)):
            self._bad("cmr", i, o.cmrH)
        pool = {x.key(): x for x in self.es.m04.lqPool}
        for s in (1, -1):
            p = o.plan[s]
            ops["sides"] += 1
            tg = bo.m17.bestUp if s == 1 else bo.m17.bestDn
            has_t = tg is not None and tg.price == tg.price
            has_i = p.stop == p.stop
            # stop (ARCH §11.1; AR-1)
            if has_i:
                x = pool.get(p.stopKey)
                if (x is None or x.price != p.stop or int(x.st) not in T.LIVE_TARGET_STATES or x.kind in T.ZONE_KINDS
                        or x.side != -s or not s * (C - p.stop) > 0 or p.S != abs(C - p.stop)
                        or not T.STOP_B_MIN <= p.b <= T.STOP_B_MAX or p.b != p.S / A):
                    self._bad("stop", i, f"side {s} stop {p.stop} b {p.b}")
            elif p.stopKey is not None or p.S == p.S:
                self._bad("stopKey", i, f"side {s}")
            # cost (F-56)
            inc = p.costState == int(T.CostState.INCOMPLETE)
            if inc != (p.c != p.c) or (not inc and not p.c >= 0):
                self._bad("cost", i, f"{p.costState} {p.c}")
            if not inc and not rel_close(o.cTicks * ctx.sym.mintick, p.c, 1e-9):
                self._bad("cost", i, f"ticks {o.cTicks} c {p.c}")
            # ratios (ARCH §11.2)
            D = abs(tg.price - C) if has_t else math.nan
            if not nan_eq(p.crr, R._div(p.c, p.S)) or not nan_eq(p.drag, -p.crr) \
                    or not nan_eq(p.c, o.plan[-s].c):
                self._bad("ratios", i, f"side {s} crr {p.crr}")
            if has_t and has_i:
                if p.rrG != D / p.S or not nan_eq(p.rrN, (D - p.c) / (p.S + p.c)) \
                        or not nan_eq(p.be, (1.0 + p.crr) / (1.0 + D / p.S)):
                    self._bad("ratios", i, f"side {s} rr {p.rrG} {p.rrN} be {p.be}")
                if p.be == p.be and not rel_close(p.be, 1.0 / (1.0 + p.rrN)):
                    self._bad("be", i, f"{p.be} vs {1.0 / (1.0 + p.rrN)}")
            elif has_i and (p.rrG == p.rrG or p.be == p.be):
                self._bad("ratios", i, "no target but rr/be set")
            # gap and CRR' (F-58; R-42, R-43)
            need = has_i and has_t and not no_tpl
            if (p.gapR == p.gapR) != need or (need and not (0.0 <= p.gapR <= gsum + 1e-15)) \
                    or p.nTerms > len(ks) or p.survNeed != need:
                self._bad("gap", i, f"side {s} gapR {p.gapR} need {need}")
            if no_tpl:
                if any(v == v for v in (p.crrP, p.crrPfix, p.lReal)):
                    self._bad("crrP", i, "a value without a template")
            elif need:
                if (not nan_eq(p.crrP, p.crr + p.gapR) or not nan_eq(p.lReal, 1.0 + p.crr + p.gapR)
                        or not nan_eq(p.crrPfix, (p.c + p.S * p.gapR) / (T.FIXED_STOP_ATR * A))):
                    self._bad("crrP", i, f"side {s}")
            # ladder (ARCH §11.3; F-59; R-42, R-43 D4)
            gate = p.crrPfix if st.fixed else p.crrP
            flags = {1: inc, 11: no_tpl, 2: o.evPoor, 3: gate >= T.CRR_POOR, 4: not has_i, 5: not has_t,
                     6: T.CRR_OK <= gate < T.CRR_POOR, 7: o.evTierB, 8: o.evARest, 9: o.evInH,
                     10: o.cmrH > T.CMR_H_MAX}
            bits = sum(int(v) << (r - 1) for r, v in flags.items())
            first = next((r for r in S13.RUNG_ORDER if flags[r]), 0)
            if st.compare == "raw" and (bits != p.tradeBits or first != p.tradeRung):
                self._bad("ladder", i, f"side {s} bits {p.tradeBits} != {bits} rung {p.tradeRung} != {first}")
            stt, n, text = S13.RUNGS[p.tradeRung]
            if (p.tradeState, p.tradeN, p.tradeCode) != (int(stt), int(n), 100 * int(stt) + int(n)) \
                    or p.tradeReason != ("" if p.tradeRung == 0 else text) \
                    or (p.tradeReason == "") != (p.tradeState == int(T.TradeState.OK)):
                self._bad("reason", i, f"side {s} {p.tradeState} {p.tradeN} {p.tradeReason!r}")
            # read API (R-48; AR-5)
            v = R.f_crrP(ctx, self.es, bar, bo, s, p.S, p.D)
            ops["fCrrPCalls"] += 1
            want = gate if (has_t and has_i and not inc) else math.nan
            if not nan_eq(v, want):
                self._bad("fCrrP", i, f"side {s} f_crrP {v} plan {want}")

    def finish(self):
        super().finish()
        c = self.es.m22.counts
        self.viol["m12"] = c["m12BrkMismatch"] + c["m12TplMismatch"]
        rec, last = self.rec, None
        for j in range(self.ctx.n):
            if rec["engine"][j]:
                last = {k: rec[k][j] for k in PERSIST_M22}
            elif last is not None and any(rec[k][j] != last[k] for k in PERSIST_M22):
                self._bad("record22", j, "tradeState not held")
        self.ops.update({f"m22_{k}": v for k, v in self.ops22.items()})
        self.ops.update({f"m22_{k}": c[k] for k in ("stops", "stopSkips", "noStop", "noTarget", "thinBars",
                                                     "breakBars", "termsKept", "termsCut", "survCalls",
                                                     "bWinDerived")})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--prefix", type=int, default=1500, help="bars of the causality re-run (0 = off)")
    ap.add_argument("--data", nargs="+", default=["NQ_1h", "ES_5m", "BTC_1h"])
    ap.add_argument("--no-stress", action="store_true")
    ap.add_argument("--plain", action="store_true",
                    help="the same checks with every module from its SUT-R provider file (no stand-ins)")
    a = ap.parse_args(argv)
    SF.PLAIN = bool(a.plain)
    if SF.PLAIN:
        print("--plain: every module from its SUT-R provider file; the stand-ins named below are NOT used")
    print("real: M22 sutr_risk.py, M20 sutr_forecast.py, M01/M02 sutr_foundation.py, M12/M14 sutr_sessions.py, M13 "
          "sutr_htf.py, M03/M08/M18 sutr_structure.py, M09/M10/M16 sutr_volatility.py, M06 sutr_lifecycle.py, "
          "M04/M05/M07 sutr_liquidity.py, M17 sutr_ranking.py; "
          "STAND-IN: M21 (inert resolve, f_shift 0; sutr_calibration.py not loaded)")
    ok = True
    for name in a.data:
        sym, tf = name.split("_")
        df, sc = SF.load_real(sym, tf, a.bars)
        ok &= SF.run_one(name, df, sc, CheckedEngine, "E13", prefix=a.prefix)
        if name == a.data[0]:
            ok &= SF.run_one(name + " FAST/Fixed/STRESS", df, sc, CheckedEngine, "E13", inputs=dict(VARIANT),
                             prefix=a.prefix)
    if not a.no_stress:
        for sid in SF.STRESS:
            bars, sc = SF.load_stress(sid)
            ok &= SF.run_one(sid, bars, sc, CheckedEngine, "E13")
    print("no trade-state share, CRR level or pre-registered statistic is computed or printed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
