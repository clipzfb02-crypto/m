"""Smoke run of M06 (sutr_lifecycle.py) through the SUT-R engine on a short real window (preparation only).

Not a unittest and not a statistic: it checks that M06 runs at E3 on real bars, that every transition path is reached
and that the Debug invariant counters stay 0. It prints no lifecycle shares (VP-D6 is pre-registered; VALIDATION_PLAN
§3: preparation never computes it) and no per-type counts.

Only M06 is real. Every other module is a STAND-IN defined below, because no other provider file exists yet:
  - M02/M01 Phase A series from the Phase 5 references (ref_s3_atr.m02_series, data_ok, gap_bar, warm_flag;
    ref_s11_cone.hole_flags with the symbol's session template);
  - E1/E2/E4/E5 steps return default outputs;
  - a simplified M04 feeder: p = 5 fractal pivots (BSL/SSL) and 3-bar FVGs inserted in state 3, merge within
    0.10·A (no shift), dead-key check, promotion 3 -> 4 (zones after the 3-bar / 1·A lockout), ejection beyond
    15·atrE (zones -> imPark), park re-entry within 10·atrE, a 40-candidate budget trim, pivots pushed to lqReg, and a
    distance rank per side standing in for M17's rank (so the aggregate's rank rule is exercised).
The stand-ins are fixtures of this script; they are not SUT-R and never leave it.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_lifecycle.py [--symbol NQ --tf 1h --bars 2000]
"""
import argparse
import os
import sys
import time
import types

REF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import refcommon as rc  # noqa: E402
import ref_s3_atr as s3  # noqa: E402
import ref_s11_cone as s11  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_lifecycle as L  # noqa: E402
import sutr_types as T  # noqa: E402

TF_MAP = {"1h": "60", "15m": "15", "5m": "5", "4h": "240", "1d": "D"}


def stand_ins(symbol: str, real_liquidity: bool = False):
    """Stand-in providers for every file except sutr_lifecycle.py (and sutr_liquidity.py when real_liquidity)."""
    mods = {}
    keep = {"sutr_lifecycle.py"} | ({"sutr_liquidity.py"} if real_liquidity else set())

    def step_m03(ctx, es, bar, bo):
        """Stand-in M03 (E4): p = 5 fractal pivots confirmed at i = j + 5 (fed to the real M04 only)."""
        out = T.M03Out()
        i, j, H, Lo = bar.i, bar.i - 5, ctx.high, ctx.low
        if j >= 5:
            win = slice(j - 5, j + 6)
            if H[j] == np.max(H[win]) and np.sum(H[win] == H[j]) == 1:
                out.pivots.append(T.PivotEvent(p=5, side=1, price=float(H[j]), formT=int(ctx.time[j]),
                                               confT=bar.timeClose, pivotBar=j, tfSec=ctx.tfSec))
            if Lo[j] == np.min(Lo[win]) and np.sum(Lo[win] == Lo[j]) == 1:
                out.pivots.append(T.PivotEvent(p=5, side=-1, price=float(Lo[j]), formT=int(ctx.time[j]),
                                               confT=bar.timeClose, pivotBar=j, tfSec=ctx.tfSec))
        return out

    def series_m02(ctx):
        return s3.m02_series(ctx.high, ctx.low, ctx.close)

    def series_m01(ctx):
        a = ctx.series["atr14"]
        return {"dataOK": s3.data_ok(ctx.open, ctx.high, ctx.low, ctx.close, ctx.time, a),
                "warm": s3.warm_flag(ctx.n),
                "gapBar": s3.gap_bar(ctx.open, ctx.close, a),
                "holeBar": s11.hole_flags(ctx.time, ctx.tfMs, s11._template_of(symbol))}

    def step_m02(ctx, es, bar, bo):
        g = bar.s
        return T.M02Out(tr=g("tr"), atr14=g("atr14"), atr100=g("atr100"), atrE=g("atrE"), lvr=g("lvr"),
                        uBl=g("uBl"), tickVal=ctx.sym.tickVal, assetClass=int(T.asset_class(ctx.sym)),
                        tfGroupLe15=ctx.tfSec <= 900)

    def step_m01(ctx, es, bar, bo):
        return T.M01Out(warm=bool(bar.s("warm")), integInH=False, integShareH=0.0)

    def step_m04(ctx, es, bar, bo):
        m4, m6 = es.m04, es.m06
        i, n = bar.i, ctx.n
        A, aE, C = bar.s("atr14"), bar.s("atrE"), bar.close
        out = T.M04Out()
        if not (A > 0):
            return out
        tick = ctx.sym.mintick
        H, Lo = ctx.high, ctx.low

        def new(kind, side, price, top, bottom, formT, anchor):
            m4.idCounter += 1
            return T.new_liq(m4.idCounter, kind, T.SRC_SWING, side, ctx.tfSec, price, top, bottom, formT,
                             bar.timeClose, anchor, i, tick)

        # promotion of candidates inserted on an earlier bar (L2 / Z1)
        for x in m4.lqPool:
            if x.st == 3 and x.confBar < i:
                if not L.is_lifecycle_zone(x) or (i - x.confBar >= 3 and x.maxAway >= 1.0):
                    x.st = 4
        cands = []
        j = i - 5
        if j >= 5:
            win = slice(j - 5, j + 6)
            if H[j] == np.max(H[win]) and np.sum(H[win] == H[j]) == 1 and H[i] <= H[j]:
                cands.append((T.KD_BSL, 1, float(H[j]), float(H[j]), float(H[j]) - 0.2 * A, int(ctx.time[j]), j))
            if Lo[j] == np.min(Lo[win]) and np.sum(Lo[win] == Lo[j]) == 1 and Lo[i] >= Lo[j]:
                cands.append((T.KD_SSL, -1, float(Lo[j]), float(Lo[j]) + 0.2 * A, float(Lo[j]), int(ctx.time[j]), j))
        if i >= 2:
            if H[i] < Lo[i - 2] and Lo[i - 2] - H[i] >= 0.15 * A:          # bearish FVG above price
                cands.append((T.KD_FVG_DN, 1, float(H[i]), float(Lo[i - 2]), float(H[i]), int(ctx.time[i - 1]), i - 1))
            if Lo[i] > H[i - 2] and Lo[i] - H[i - 2] >= 0.15 * A:          # bullish FVG below price
                cands.append((T.KD_FVG_UP, -1, float(Lo[i]), float(Lo[i]), float(H[i - 2]), int(ctx.time[i - 1]), i - 1))
        for kind, side, px, top, bot, formT, anchor in cands:
            x = new(kind, side, px, top, bot, formT, anchor)
            if L.is_dead(m6, x.key()) or any(y.key() == x.key() for y in m4.lqPool):
                m4.idCounter -= 1
                continue
            if kind in T.MERGE_CLASS:
                near = [y for y in m4.lqPool if y.kind in T.MERGE_CLASS and T.MERGE_CLASS[y.kind] == T.MERGE_CLASS[kind]
                        and abs(y.price - px) <= T.MERGE_TOL_ATR * A]
                if near:
                    out.merged.append(near[0].key())
                    m4.idCounter -= 1
                    continue
                m4.lqReg.append(T.Ext(kind=kind, src=T.SRC_SWING, side=side, price=px, tfSec=ctx.tfSec,
                                      formT=formT, confT=bar.timeClose, keyTk=x.keyTk, anchorT=formT))
            m4.lqPool.append(x)
            out.inserted.append(x.key())
        # park re-entry, ejection, budget trim, caps
        if aE > 0:
            for k in range(len(m4.imPark) - 1, -1, -1):
                z = m4.imPark[k]
                if abs(z.price - C) / aE <= T.REENTRY_ATRE and len(m4.lqPool) < T.CAP["lqPool"]:
                    if z.st == 13:
                        z.st = 4
                    m4.lqPool.append(m4.imPark.pop(k))
            for k in range(len(m4.lqPool) - 1, -1, -1):
                x = m4.lqPool[k]
                if abs(x.price - C) / aE > T.EJECT_ATRE:
                    m4.lqPool.pop(k)
                    if L.is_lifecycle_zone(x):
                        x.st = 13
                        m4.imPark.append(x)
        while len(m4.lqPool) > T.CAP["lqPool"]:
            far = max(range(len(m4.lqPool)), key=lambda k: abs(m4.lqPool[k].price - C))
            m4.lqPool.pop(far).st = 14
        while len(m4.imPark) > T.CAP["imPark"]:
            m4.imPark.pop(max(range(len(m4.imPark)), key=lambda k: abs(m4.imPark[k].price - C)))
        while len(m4.lqReg) > T.CAP["lqReg"]:
            m4.lqReg.pop(max(range(len(m4.lqReg)), key=lambda k: abs(m4.lqReg[k].price - C)))
        # stand-in for M17's within-side rank (E10): distance order of the live targets per side
        for side in (1, -1):
            live = sorted((x for x in m4.lqPool if x.side == side and x.st in (4, 5, 6, 11)),
                          key=lambda x: abs(x.price - C))
            for x in m4.lqPool:
                if x.side == side:
                    x.rank = None
            for r, x in enumerate(live, 1):
                x.rank = r
        return out

    special = {"series_m02": series_m02, "series_m01": series_m01, "step_m02": step_m02, "step_m01": step_m01,
               "step_m04": step_m04, "step_m03": step_m03, "init_m04": lambda ctx: T.M04State(), "init_m07": lambda ctx: T.M07State(),
               "init_m01": lambda ctx: T.M01State(),
               "series_m21": lambda ctx: {"hiH": ctx.high.copy(), "loH": ctx.low.copy()}}
    outs = {fname: typ for _, _, fname, _, typ in E.SCHEDULE if typ is not None}
    for prov in E.PROVIDERS.values():
        if prov.excluded or prov.file in keep:
            continue
        mod = mods.setdefault(prov.file[:-3], types.ModuleType(prov.file[:-3]))
        for fn in prov.fns:
            if not fn.engine or hasattr(mod, fn.name):
                continue
            if fn.name in special:
                f = special[fn.name]
            elif fn.name.startswith("series_"):
                f = (lambda ctx: {})
            elif fn.name.startswith("init_"):
                f = (lambda ctx: None)
            elif fn.name in outs:
                f = (lambda typ: (lambda ctx, es, bar, bo: typ()))(outs[fn.name])
            else:
                continue
            setattr(mod, fn.name, f)
    return mods


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--symbol", default="NQ")
    ap.add_argument("--tf", default="1h")
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--real-liquidity", action="store_true",
                    help="use sutr_liquidity.py (M07 E5, M04 E6, M05 E7) instead of the stand-in M04; run to E7")
    ap.add_argument("--plain", action="store_true",
                    help="every module from its SUT-R provider file (no stand-ins); the full engine E0-E17")
    a = ap.parse_args(argv)
    df = rc.load((a.symbol, a.tf), bars=a.bars)
    sc = {"symbol": a.symbol, "tf": TF_MAP[a.tf], "m06_event_log": True}
    ov = {} if a.plain else stand_ins(a.symbol, a.real_liquidity)
    ctx = E.build_context(df, sc, True, None, E.Registry(overrides=ov))
    eng = E.Engine(ctx, upto=None if a.plain else ("E7" if a.real_liquidity else "E6"))
    if a.plain:
        print("providers: every module from its SUT-R file (--plain, no stand-ins); E0-E17 and Phase C")
    else:
        print("providers: M06 sutr_lifecycle.py" + (", M04/M05/M07 sutr_liquidity.py" if a.real_liquidity else "")
              + "; every other module a stand-in")
    t0 = time.time()
    out = eng.run()
    dt = time.time() - t0
    st = eng.es.m06
    rec = out["records"]
    log = st.eventLog or []
    to_states = sorted({e.toSt for e in log})
    rules = sorted({e.rule for e in log})
    multi = sum(1 for i in range(ctx.n) for side in (1, -1)
                if len({e.key for e in log if e.bar == i and e.side == side and e.toSt in L.AGG_STATES}) > 1)
    print(f"data {a.symbol}_{a.tf}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt:.2f} s through "
          f"E0-{eng.upto or 'E17'}")
    print(f"Phase A: HOLE bars {int(np.sum(ctx.series['holeBar']))}, M01 GAP bars {int(np.sum(ctx.series['gapBar']))}")
    print(f"M06 events total {len(log)}; destination states reached {to_states}; rules reached {rules}")
    print(f"bars x sides where the one-event aggregate chose among >= 2 candidates: {multi}")
    print(f"max nWatch {max(rec['nWatch'])}, watch evictions {st.watchEvicted}, dead-keys ring {len(st.deadKeys)}, "
          f"max nPool {max(rec['nPool'])}, max nPark {max(rec['nPark'])}")
    print(f"invariant counters {st.inv}")
    print("no lifecycle shares or per-type counts are printed (VP-D6 is pre-registered)")
    return 0 if all(v == 0 for v in st.inv.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
