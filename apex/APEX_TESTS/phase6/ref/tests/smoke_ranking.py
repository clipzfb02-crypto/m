"""Smoke run of M17 (sutr_ranking.py) through the SUT-R engine on a short real window (preparation only).

Not a unittest and not a statistic: it checks that E10 runs on real bars after the real E3 (sutr_lifecycle.py) and
E5-E7 (sutr_liquidity.py), and that the ranking invariants hold on every engine bar:
  rank order = distance order (S10 assert), every T live and eligible or retained (DOL §8.3), every new T eligible
  (rule 4), T equal to ref_s10_prior.challenger_step (MATH F-30b) replayed from the exported rank-1 key and pPrior
  (ARCH §20.2 R-23; verifier addition), the leading side equal to F-31 recomputed, st 5 <=> pPrior >= 0.5 on states
  4/5 (ARCH §6.2), DS equal to a brute-force count over the ring and inside [0, 100] (S10), ring <= 1,000 values,
  probe candidates eligible and one per (side, bucket) with T in T's bucket (DOL §10.3), every change of T with a
  cause code (X-WHY: unexplained = 0),
  and the lifecycle's invariant 4 (no transition writes pPrior/rank) still 0.
It prints operation counts only: no Draw Score distribution or count, no outcome rate, no warm-up timing and no pre-registered
statistic (VALIDATION_PLAN §3: VP-D1, VP-D10 and the P6 statistics are not computed in preparation).

Real modules: sutr_ranking.py (M17), sutr_lifecycle.py (M06), sutr_liquidity.py (M04, M05, M07). Every other module
is a STAND-IN: those of tests/smoke_liquidity.py (M02/M01 from ref_s3_atr and ref_s11_cone.hole_flags, M03 from
ref_s5_structure, M13 from ref_s4_htf_levels, M12 from ref_s6_sessions, M14/M21 inert), plus default outputs for
M08/M09/M10/M16 (E8-E9, nothing M17 reads) and M21's read API f_shift = 0 (the BUILD_PLAN S10 stub "f_shift returns 0
until S12"). The stand-ins are fixtures of this script; they are not SUT-R and never leave it.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_ranking.py [--symbol NQ --tf 1h --bars 2000]
    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_ranking.py --plain   # what a plain run reaches
"""
import argparse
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

import ref_s10_prior as S10  # noqa: E402  (challenger_step: MATH F-30b written separately, for the R-23 replay)
import refcommon as rc  # noqa: E402
import smoke_liquidity as SL  # noqa: E402  (its stand-ins; importing it runs nothing)
import sutr_engine as E  # noqa: E402
import sutr_ranking as R  # noqa: E402
import sutr_types as T  # noqa: E402

LIVE = {4, 5, 6, 11}


def stand_ins(symbol, info):
    mods = SL.stand_ins(symbol, info, real_m06=True)
    ns = types.SimpleNamespace
    mods["sutr_structure"].step_m08 = lambda ctx, es, bar, bo: T.M08Out()
    mods["sutr_volatility"] = ns(init_m09=lambda ctx: ns(), step_m09=lambda ctx, es, bar, bo: T.M09Out(),
                                 init_m10=lambda ctx: ns(), step_m10=lambda ctx, es, bar, bo: T.M10Out(),
                                 step_m16=lambda ctx, es, bar, bo: T.M16Out())
    mods["sutr_calibration"].f_shift = lambda es, outcome, b: 0.0      # BUILD_PLAN S10 stub
    return mods


class CheckedEngine(E.Engine):
    """The engine with the ranking invariants checked after E10 of every engine bar."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.viol = {k: 0 for k in ("rankOrder", "tNotLive", "tNotRetained", "newTNotEligible", "leadSide",
                                    "approachState", "dsRange", "ringSize", "probe", "unexplained", "replayF30b")}
        self.tot = {"engineBars": 0, "barsT+": 0, "barsT-": 0, "challengerPeriodBars": 0, "retainedBelow": 0,
                    "retainedAbove": 0, "dsValues": 0, "newLead": 0, "approachingT": 0, "probeCands": 0,
                    "state5Objects": 0, "barsResearchCell": 0, "barsNoneCell": 0, "keptAtD0": 0,
                    "priorSweepSideBars": 0, "routeBitsOnT": 0}
        self.rep = {1: (None, 0), -1: (None, 0)}          # replay's own (kappa, ch) per side
        self.why = {k: 0 for k in R.WHY_NAMES}
        self.max_ring = 0
        self.first_bad = []
        self.last_geom = None

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 8:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def _engine_bar(self, bar, bo):
        prev = {1: R._key(self.es.m17.bestUp) if self.es.m17 else None,
                -1: R._key(self.es.m17.bestDn) if self.es.m17 else None}
        super()._engine_bar(bar, bo)
        o = bo.m17
        if o is None:
            return
        i, es, tot = bar.i, self.es, self.tot
        pool = es.m04.lqPool
        tot["engineBars"] += 1
        tot["barsResearchCell" if o.cell == int(T.PriorCell.RESEARCH) else "barsNoneCell"] += 1
        if o.rankViol:
            self._bad("rankOrder", i, str(o.ranks))
        for s, T_ in ((1, o.bestUp), (-1, o.bestDn)):
            if T_ is None:
                continue
            tot["barsT+" if s == 1 else "barsT-"] += 1
            if not any(x is T_ for x in pool) or int(T_.st) not in LIVE:
                self._bad("tNotLive", i, str(T_.key()))
            if not (0.0 <= T_.dAtr <= R.RETAIN_HI):       # ARCH §20.2 R-16: d = 0 included
                self._bad("tNotRetained", i, f"{T_.key()} d {T_.dAtr}")
            if T_.dAtr == 0.0:
                tot["keptAtD0"] += 1
            if T_.dAtr < 0.25:
                tot["retainedBelow"] += 1
            elif T_.dAtr > 6.0:
                tot["retainedAbove"] += 1
            if R._key(T_) != prev[s] and not (0.25 <= T_.dAtr <= 6.0):
                self._bad("newTNotEligible", i, f"{T_.key()} d {T_.dAtr}")
            if o.ranks[s] and o.ranks[s][0] != T_.key():
                tot["challengerPeriodBars"] += 1
        nch = T.CHALLENGER_BARS[T.Mode(self.ctx.mode)]
        byk = {x.key(): x for x in pool}
        for s in (1, -1):
            inc = None
            if prev[s] is not None:
                x = byk.get(prev[s])
                inc = (S10.Target(prev[s], x.pPrior, x.dAtr, int(x.st)) if x is not None
                       else S10.Target(prev[s], float("nan"), float("nan"), 13))
            cand = S10.Target(o.rank1Key[s], o.rank1P[s]) if o.rank1Key[s] is not None else None
            kap, ch = self.rep[s]
            r = S10.challenger_step(inc, cand, kap, ch, nch, compare="raw")
            got = R._key(o.bestUp if s == 1 else o.bestDn)
            if got != (None if r.T is None else r.T.key) or o.chalCount[s] != r.ch:
                self._bad("replayF30b", i, f"side {s}: {got} vs {None if r.T is None else r.T.key}")
            self.rep[s] = (r.chKey, r.ch)
        for s in (1, -1):
            if o.tgtChgWhy[s]:
                self.why[o.tgtChgWhy[s]] += 1
            if o.tgtChgWhy[s] == R.WHY_UNEXPLAINED:
                self._bad("unexplained", i, f"side {s}")
            tot["newLead"] += int(o.newLead[s])
        pu = o.bestUp.pPrior if o.bestUp else float("nan")
        pd_ = o.bestDn.pPrior if o.bestDn else float("nan")
        lead = 1 if (o.bestUp and (o.bestDn is None or pu > pd_ + 1e-6)) else (
            -1 if (o.bestDn and (o.bestUp is None or pd_ > pu + 1e-6)) else 0)
        if lead != o.leadSide:
            self._bad("leadSide", i, f"{o.leadSide} vs {lead}")
        for x in pool:
            if int(x.st) in (4, 5) and (int(x.st) == 5) != (x.pPrior >= 0.5):
                self._bad("approachState", i, f"{x.key()} st {x.st} p {x.pPrior}")
            tot["state5Objects"] += int(int(x.st) == 5)
        tot["approachingT"] += int(o.approachingUp) + int(o.approachingDn)
        tot["priorSweepSideBars"] += int(o.priorSweep[1]) + int(o.priorSweep[-1])
        tot["routeBitsOnT"] += sum(int(v) for rt in o.route.values() if rt is not None for v in rt if v)
        for ds in (o.dsUp, o.dsDn):
            if ds is not None:
                tot["dsValues"] += 1
                if not 0 <= ds <= 100:
                    self._bad("dsRange", i, str(ds))
        self.max_ring = max(self.max_ring, o.ringN)
        if o.ringN > 1000:
            self._bad("ringSize", i, str(o.ringN))
        tot["probeCands"] += len(o.probeCands)
        if len(o.probeCands) > 14:
            self._bad("probe", i, f"{len(o.probeCands)} candidates")
        for (s, b), x in o.probeCands.items():
            T_ = o.bestUp if s == 1 else o.bestDn
            if x.side != s or int(x.st) not in LIVE or T.bucket_of(x.dAtr) != b:
                self._bad("probe", i, f"{(s, b)} {x.key()} d {x.dAtr}")
            if T_ is not None and 0.25 <= T_.dAtr <= 6.0 and T.bucket_of(T_.dAtr) == b and x is not T_:
                self._bad("probe", i, f"{(s, b)} is not T")
        if o.geom is not None and not np.isnan(o.geom.ftUp):
            self.last_geom = (i, o.geom)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--symbol", default="NQ")
    ap.add_argument("--tf", default="1h")
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--mode", default="BALANCED", choices=("BALANCED", "FAST"))
    ap.add_argument("--display", default="Detailed", choices=("Clean", "Detailed", "Debug"))
    ap.add_argument("--plain", action="store_true", help="only try a plain engine run (no stand-ins) and report")
    a = ap.parse_args(argv)
    df = rc.load((a.symbol, a.tf), bars=a.bars)
    sc = {"symbol": a.symbol, "tf": SL.TF_MAP[a.tf], "m17_verify_ds": True}
    inputs = {"mode": a.mode, "display": a.display}
    name = f"{a.symbol}_{a.tf}"
    if a.plain:
        for upto in ("E10", None):
            try:
                E.run(df, sc, inputs=inputs, upto=upto)
                print(f"{name}: plain engine run through {upto or 'E17 + Phase C'} completed")
            except NotImplementedError as e:
                print(f"{name}: plain engine run (upto {upto}) stops: NotImplementedError: {str(e).splitlines()[0]}")
        return 0
    ctx = E.build_context(df, sc, True, inputs, E.Registry(overrides=stand_ins(a.symbol, {})))
    eng = CheckedEngine(ctx, upto="E10")
    t0 = time.time()
    out = eng.run()
    dt = time.time() - t0
    st = eng.es.m17
    rec = out["records"]
    print(f"data {name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt:.2f} s through E0-E10; H {ctx.H}; "
          f"mode {a.mode}; display {a.display}")
    print("real: M17 sutr_ranking.py, M06 sutr_lifecycle.py, M04/M05/M07 sutr_liquidity.py; every other module a "
          "stand-in (f_shift = 0, the S10 stub)")
    print("operation counts " + ", ".join(f"{k} {v}" for k, v in eng.tot.items() if k != "dsValues"))
    print("T changes by cause " + ", ".join(f"{R.WHY_NAMES[k]} {v}" for k, v in eng.why.items() if k))
    print(f"max ring size {eng.max_ring}; DS brute-force mismatches {st.dsVerifyMismatch}; rank-violation bars "
          f"{st.rankViolBars}; unexplained {st.unexplained}; d_app fallback bound {st.fallbackBound}; "
          f"cell flips after warm-up {st.cellFlipsWarm}; asset-class mismatches {st.classMismatch}")
    if eng.last_geom is not None:
        i, g = eng.last_geom
        print(f"geometry computed on bar {i} (last confirmed bar) only: triple sums to "
              f"{g.ftUp + g.ftDn + g.ftNeither:.12f}")
    inv = getattr(eng.es.m06, "inv", None)
    if inv is not None:
        print(f"M06 invariant counters {inv}")
    print(f"record fields present: {sorted(k for k in rec if k in ('tgtUp', 'tgtDn', 'dUp', 'dDn', 'dsUp', 'dsDn', 'leadSide', 'pDispUp', 'pDispDn', 'tgtChgWhyUp', 'tgtChgWhyDn'))}")
    print(f"invariant violations {eng.viol}")
    for s in eng.first_bad:
        print("  " + s)
    print("no Draw Score distribution, outcome rate or pre-registered statistic is printed")
    bad = any(v for v in eng.viol.values()) or st.dsVerifyMismatch or st.unexplained or st.rankViolBars or (
        inv is not None and any(v for v in inv.values()))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
