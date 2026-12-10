"""Smoke run of M23 and M24 (sutr_signal.py) through the SUT-R engine on a short real window (preparation only).

Not a unittest and not a statistic: it checks that E14 and E16 run on real bars after the real E3 (sutr_lifecycle.py),
E5-E7 (sutr_liquidity.py) and E10 (sutr_ranking.py), and that the signal and alert invariants hold on every engine bar:
  - no marker on a bar whose decision bar failed a check N0-N14 for that side (FAST: the bar itself; BALANCED: the
    armed bar t, with the emission at t + 1 and the A.6 conditions true at t + 1);
  - no (side, key) marked twice while it is in the 200-key set; same-side decision bars >= 6 bars after the last
    emission; no marker while that side's scenario is live; emission bars carry no reason code, other bars one
    code (N18 when armed, N19 while the leading side's scenario is live: ARCH §13.6 / R-47);
  - the scenario and plot 1 agree; every scenario ends within H bars; every closed O7 record has bars <= H, a finite
    net R, an exit not before its fill, and TIME exits exactly at emission + H; mirror opened with every marker;
  - at most one bundled alert() per bar; no class fires the same dedupe key twice in a row; every message line carries
    a type tag, every class 1-12 line "(not an edge)", no ASCII minus before a digit, no thousands separator, no "nan".
It prints which code paths were reached (sets, no counts): no marker count or rate, no reason-code histogram and no
outcome (VALIDATION_PLAN §3: P6-M2 and VP-D11 are pre-registered; preparation never computes them).

Real modules: sutr_signal.py (M23, M24), sutr_ranking.py (M17), sutr_lifecycle.py (M06), sutr_liquidity.py (M04, M05,
M07). Every other module is a STAND-IN: those of tests/smoke_ranking.py (M01/M02, M03, M12, M13, M14 inert, M21
resolve, f_shift = 0, M08/M10/M16 defaults), plus, defined below and labelled as such:
  - M09: vState WARMUP until warm, then EXPANDED / COMPRESSED / NORMAL by lvr > 0.4 / < -0.4; shockAge = bars since
    the last TR >= 3 A[1] (a shape of ARCH §9.2, not its slot tables);
  - M18: A_c = mean of sign(C - C[24]) and sign(C - C[120]) (two rows, q = 1), na before bar 120;
  - M20: cone PROVISIONAL once warm (NONE before), range C -/+ EM_H with EM_H = 0.42156 A sqrt(H) (the S13 fallback);
  - M22: the stop is the nearest opposite-side live point level of the real pool with b in [0.5, 8]; c = the NQ E12 A3
    components (1.5 ticks spread, 0.5 tick slippage per side, 2.88 fee per side); CRR' = c / S; tradeState from a
    subset of the S13 ladder (no stop -> INCOMPLETE, no target -> INCOMPLETE, CRR' >= 0.10 POOR, >= 0.05 or CMR_H
    > 0.10 MARGINAL, else OK); f_crrP(side, S) = c / S;
  - M21 issue, M25 events: inert.
The stand-ins are fixtures of this script; they are not SUT-R and never leave it.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_signal.py [--symbol NQ --tf 1h --bars 2000]
    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_signal.py --plain   # what a plain run reaches
"""
import argparse
import math
import os
import re
import sys
import time
import types
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import refcommon as rc  # noqa: E402
import smoke_liquidity as SL  # noqa: E402  (its stand-ins; importing it runs nothing)
import smoke_ranking as SR  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_types as T  # noqa: E402

NaN = float("nan")
LIVE = {4, 5, 6, 11}
EM_C = 0.42156                       # ref_s13_risk PARAMS["em_fallback_c"]
NQ_COST = (1.5, 0.5, 2.88)           # E12 A3 components (s_RT ticks, slippage ticks per side, fee cash per side)


def stand_ins(symbol, info):
    mods = SR.stand_ins(symbol, info)
    ns = types.SimpleNamespace
    vol = mods["sutr_volatility"]

    def step_m09(ctx, es, bar, bo):
        i = bar.i
        if not bool(bar.s("warm")):
            return T.M09Out(vState=int(T.VState.WARMUP))
        lvr = bar.s("lvr")
        vs = T.VState.EXPANDED if lvr > 0.4 else T.VState.COMPRESSED if lvr < -0.4 else T.VState.NORMAL
        tr, a = ctx.series["tr"], ctx.series["atr14"]
        age = None
        for k in range(0, min(i, 500)):
            j = i - k
            if j >= 1 and a[j - 1] == a[j - 1] and tr[j] >= 3.0 * a[j - 1]:
                age = k
                break
        return T.M09Out(vState=int(vs), shockAge=age)

    vol.step_m09 = step_m09

    def step_m18(ctx, es, bar, bo):
        i, c = bar.i, ctx.close
        if i < 120:
            return T.M18Out()
        return T.M18Out(Ac=float((np.sign(c[i] - c[i - 24]) + np.sign(c[i] - c[i - 120])) / 2.0))

    mods["sutr_structure"].step_m18 = step_m18

    def em_h(ctx, A):
        return EM_C * A * math.sqrt(ctx.H)

    def step_m20(ctx, es, bar, bo):
        if not bool(bar.s("warm")):
            return T.M20Out()
        C, A = bar.close, bo.m02.atr14
        em = em_h(ctx, A)
        return T.M20Out(rangeQ10=C - em, rangeQ90=C + em, coneStatus=int(T.ConeStatus.PROVISIONAL), EM_H=em)

    mods["sutr_forecast"] = ns(init_m20=lambda ctx: ns(), step_m20=step_m20)

    def cost(ctx):
        sp, sl, fee = NQ_COST
        return (sp + 2 * sl) * ctx.sym.mintick + 2 * fee / ctx.sym.pointvalue

    def step_m22(ctx, es, bar, bo):
        C, A = bar.close, bo.m02.atr14
        c = cost(ctx)
        out = T.M22Out(cmrH=c / em_h(ctx, A) if A > 0 else NaN)
        tgt = {1: bo.m17.bestUp, -1: bo.m17.bestDn}
        for s in (1, -1):
            pl = T.SidePlan(side=s, c=c, costState=int(T.CostState.ESTIMATED))
            best = None
            for x in es.m04.lqPool:                         # stop: nearest opposite live point level, b in [0.5, 8]
                if x.side != -s or int(x.st) not in LIVE or x.kind in T.ZONE_KINDS or A <= 0:
                    continue
                b = s * (C - x.price) / A
                if 0.5 <= b <= 8.0 and (best is None or b < best[0]):
                    best = (b, x)
            if best is not None:
                pl.stop, pl.stopKey, pl.b, pl.S = float(best[1].price), best[1].key(), best[0], best[0] * A
                pl.crr = pl.crrP = pl.crrPfix = c / pl.S
            if tgt[s] is not None:
                pl.D = abs(tgt[s].price - C)
            if best is None or tgt[s] is None:
                pl.tradeState = int(T.TradeState.INCOMPLETE)
                pl.tradeReason = "no structural stop" if best is None else "no target"
            else:
                pl.rrG = pl.D / pl.S
                pl.rrN = (pl.D - c) / (pl.S + c)
                pl.be = (pl.S + c) / (pl.D + pl.S)
                pl.tradeState = int(T.TradeState.POOR if pl.crrP >= 0.10 else T.TradeState.MARGINAL
                                    if (pl.crrP >= 0.05 or out.cmrH > 0.10) else T.TradeState.OK)
            out.plan[s] = pl
        return out

    def f_crrP(ctx, es, bar, bo, side, S_):
        return cost(ctx) / S_ if S_ > 0 else NaN

    mods["sutr_risk"] = ns(step_m22=step_m22, f_crrP=f_crrP)
    mods["sutr_calibration"].init_m21 = lambda ctx: T.M21State()
    mods["sutr_calibration"].issue_m21 = lambda ctx, es, bar, bo: T.M21IssueOut()
    mods["sutr_visual"] = ns(init_m25=lambda ctx: ns(), events_m25=lambda ctx, es, bar, bo: None)
    return mods


class CheckedEngine(E.Engine):
    """The engine with the M23/M24 invariants checked after E16 of every engine bar."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.viol = {k: 0 for k in ("markerOnFailedCheck", "balancedTiming", "a6Conditions", "markedTwice",
                                    "cooldown", "liveSameSide", "reasonCode", "plot1", "scenLength", "recordBars",
                                    "recordNetR", "recordOrder", "timeExit", "mirror", "bundles", "dedupe", "tagScan",
                                    "notEdgeScan", "minusScan", "commaScan", "nanScan", "armedWhileLive",
                                    "plot17State")}
        self.paths = {"emission": False, "armed": False, "confirmed": False, "placeboSlot": False,
                      "placeboOpened": False, "replaced": False}
        self.reasons, self.fails, self.ends, self.statuses, self.classes = set(), set(), set(), set(), set()
        self.decision = {}                    # bar -> (leadSide, firstFail) of every engine bar
        self.recent = deque(maxlen=T.MARKED_SET)
        self.lastEmit = {1: None, -1: None}
        self.lastFired = {}
        self.first_bad = []

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 10:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def _engine_bar(self, bar, bo):
        st = self.es.m23
        prev = st.scen if (st is not None and st.scen is not None and st.scen.state == int(T.ScenState.LIVE)) else None
        super()._engine_bar(bar, bo)
        o, a = bo.m23, bo.m24
        if o is None:
            return
        i, H, st = bar.i, self.ctx.H, self.es.m23
        self.decision[i] = (o.leadSide, o.firstFail)
        if o.reasonCode is not None:
            self.reasons.add(int(o.reasonCode))
        if o.pendingFail:
            self.fails.add(o.pendingFail)
        self.paths["armed"] |= o.armed
        self.paths["placeboSlot"] |= o.placeboSlot
        self.paths["placeboOpened"] |= o.placeboOpened
        if o.ended is not None:
            self.ends.add(T.ScenState(o.ended.state).name)
            if o.ended.endBar - o.ended.emitBar > H:
                self._bad("scenLength", i, f"{o.ended.emitBar}->{o.ended.endBar}")
        # markers
        if o.markEvt != 0:
            s, sn = o.markEvt, o.marker
            self.paths["emission"] = True
            if o.reasonCode is not None:
                self._bad("reasonCode", i, "emission bar with a reason code")
            d = sn.decBar
            if self.ctx.mode == int(T.Mode.BALANCED):
                self.paths["confirmed"] = True
                if d != i - 1:
                    self._bad("balancedTiming", i, f"decision bar {d}")
                C1, h1, l1 = bar.close, bar.high, bar.low
                ok = s * (C1 - sn.C) > 0 and ((h1 < sn.T and l1 > sn.I) if s > 0 else (l1 > sn.T and h1 < sn.I))
                if not ok:
                    self._bad("a6Conditions", i, f"C {C1} vs {sn.C}, T {sn.T}, I {sn.I}")
            elif d != i:
                self._bad("balancedTiming", i, f"FAST decision bar {d}")
            ls, ff = self.decision.get(d, (None, None))
            if ls != s or ff is not None:
                self._bad("markerOnFailedCheck", i, f"decision bar {d}: lead {ls}, first failure {ff}")
            if (s, sn.key) in self.recent:
                self._bad("markedTwice", i, str(sn.key))
            self.recent.append((s, sn.key))
            last = self.lastEmit[s]
            if last is not None and d - last < T.COOLDOWN_BARS:
                self._bad("cooldown", i, f"decision {d}, last emission {last}")
            self.lastEmit[s] = i
            if prev is not None and prev.side == s and not (o.ended is prev and o.ended.state != int(T.ScenState.REPLACED)):
                self._bad("liveSameSide", i, "emission while the same side's scenario is live")
            roles = [r.role for r in o.opened[:2]]
            if roles != [int(T.TradeRole.MARKER), int(T.TradeRole.MIRROR)]:
                self._bad("mirror", i, str(roles))
        elif o.reasonCode is None or not 0 <= int(o.reasonCode) <= 19:
            self._bad("reasonCode", i, str(o.reasonCode))
        else:                                 # ARCH §13.6 / R-47: N18 while pending, N19 while the lead side is live
            lead_live = (o.leadSide != 0 and st.scen is not None and st.scen.state == int(T.ScenState.LIVE)
                         and st.scen.side == o.leadSide)
            want = 18 if o.armed else (19 if lead_live else None)
            if want is not None and int(o.reasonCode) != want:
                self._bad("plot17State", i, f"{o.reasonCode} (want {want})")
        if o.ended is not None and o.ended.state == int(T.ScenState.REPLACED):
            self.paths["replaced"] = True
        if o.armed and st.scen is not None and st.scen.state == int(T.ScenState.LIVE) \
                and st.scen.side == st.pending.side:
            self._bad("armedWhileLive", i, "PENDING armed on the live side")
        live = st.scen is not None and st.scen.state == int(T.ScenState.LIVE)
        if o.sgState != (st.scen.side if live else 0):
            self._bad("plot1", i, f"{o.sgState}")
        for r in o.closed:
            self.statuses.add(T.TradeStatus(r.status).name)
            if r.status == int(T.TradeStatus.INVALID_FILL):
                continue
            if r.bars is None or r.bars > r.H or r.bars < 1:
                self._bad("recordBars", i, f"{r.bars}")
            if not np.isfinite(r.netR):
                self._bad("recordNetR", i, f"{r.netR}")
            if r.exitBar < r.entryBar:
                self._bad("recordOrder", i, f"{r.entryBar}->{r.exitBar}")
            if r.status == int(T.TradeStatus.TIME) and r.exitBar != r.emitBar + r.H:
                self._bad("timeExit", i, f"{r.emitBar}+{r.H} vs {r.exitBar}")
        # alerts
        if a is None:
            return
        bundles = [e for e in a.alerts if e.type == "alert"]
        if len(bundles) > 1:
            self._bad("bundles", i, str(len(bundles)))
        for e in a.alerts:                    # every fired class key, in M24's order, against the class's last key
            if e.type != "alertcondition":
                continue
            for k in e.keys:
                c = k[0]
                self.classes.add(c)
                if self.lastFired.get(c) == k:
                    self._bad("dedupe", i, str(k))
                self.lastFired[c] = k
        for e in bundles:
            for line in e.message.split("\n"):
                if not re.search(r"\[(?:[KL]\d(?:·[KL]\d)?|R)\]", line):
                    self._bad("tagScan", i, line[:60])
                if re.match(r"APEX (?!· TIER-A|· DATA QUALITY|· NEW iFVG)", line) and "(not an edge)" not in line:
                    self._bad("notEdgeScan", i, line[:60])
                if re.search(r"-\d", line):
                    self._bad("minusScan", i, line[:60])
                if re.search(r"\d,\d{3}", line):
                    self._bad("commaScan", i, line[:60])
                if re.search(r"\bnan\b", line.lower()):
                    self._bad("nanScan", i, line[:60])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--symbol", default="NQ")
    ap.add_argument("--tf", default="1h")
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--plain", action="store_true", help="only try a plain engine run (no stand-ins) and report")
    a = ap.parse_args(argv)
    df = rc.load((a.symbol, a.tf), bars=a.bars)
    name = f"{a.symbol}_{a.tf}"
    sc = {"symbol": a.symbol, "tf": SL.TF_MAP[a.tf]}
    if a.plain:
        for upto in ("E14", None):
            try:
                E.run(df, sc, upto=upto)
                print(f"{name}: plain engine run through {upto or 'E17 + Phase C'} completed")
            except NotImplementedError as e:
                print(f"{name}: plain engine run (upto {upto}) stops: NotImplementedError: {str(e).splitlines()[0]}")
        return 0
    bad = False
    for mode in ("FAST", "BALANCED"):
        inputs = {"mode": mode}
        ctx = E.build_context(df, sc, True, inputs, E.Registry(overrides=stand_ins(a.symbol, {})))
        eng = CheckedEngine(ctx, upto="E16")
        t0 = time.time()
        out = eng.run()
        dt = time.time() - t0
        st = eng.es.m23
        rec = out["records"]
        print(f"[{mode}] data {name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt:.2f} s through E0-E16; "
              f"H {ctx.H}")
        print(f"[{mode}] paths reached {eng.paths}")
        print(f"[{mode}] reason codes reached (set, no counts) {sorted(eng.reasons)}")
        print(f"[{mode}] confirmation failure kinds reached {sorted(eng.fails)}")
        print(f"[{mode}] scenario ends reached {sorted(eng.ends)}; record statuses reached {sorted(eng.statuses)}")
        print(f"[{mode}] alert classes reached {sorted(eng.classes)}")
        print(f"[{mode}] open records at end {len(st.openTrades)} (cap hits {st.capHits}); ring sizes "
              f"{ {T.TradeRole(r).name: len(v) <= T.LEDGER_RING for r, v in st.closed.items()} } (<= 300)")
        print(f"[{mode}] record fields present: "
              f"{sorted(k for k in rec if k in ('sgState', 'markEvt', 'stop', 'crrP', 'reasonCode', 'alertMask'))}")
        print(f"[{mode}] invariant violations {eng.viol}")
        for s in eng.first_bad:
            print("  " + s)
        bad |= any(v for v in eng.viol.values())
    print("no marker count or rate, reason-code histogram, outcome or pre-registered statistic is printed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
