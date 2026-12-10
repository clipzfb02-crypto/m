"""Smoke run of M07/M04/M05 (sutr_liquidity.py) through the SUT-R engine on short windows (preparation only).

Not a unittest and not a statistic: it checks that E5-E7 run on real bars after E0-E4, that every insert path is
reached, and that the liquidity invariants hold on every engine bar: caps (X-CAPS), unique keys and the creation-time
merge rule (X-MERGE, DOL §5.5 #2), no traded level inserted (X-ARRIVE), no dead key live (DOL §5.5 #5), region span
<= 0.75·A. It prints operation counts only: no lifecycle shares (VP-D6) and no pre-registered statistic.

Real modules: sutr_liquidity.py (M07, M04, M05) and, when present, sutr_lifecycle.py (M06, written in parallel by
the lifecycle writer; --stand-in-m06 replaces it). Every other module is a STAND-IN defined below, built from the
Phase 5 references (written from ARCH, VALIDATION_PLAN §1.1 allows importing them):
  M02/M01  ref_s3_atr (m02_series, data_ok, warm_flag, gap_bar) and ref_s11_cone.hole_flags;
  M03      ref_s5_structure.pivots_f08 (p = 5 and p = 3) and nr7_box (freeze bar = first active bar off onNR);
  M13      ref_s4_htf_levels.htf_levels (PD/PW/PM with time[1] as pdT/pwT/pmT), HTF pivots p = 3 and HTF FVGs
           (gap >= 0.15 ATR14 of the HTF row) on the D and 240 aggregates, delivered at the first chart bar after
           the confirming HTF bar closes;
  M12      ref_s6_sessions.session_levels instance table (finalised at the containing bar; exact = R7 or grid);
  M14/M21  inert (default outputs; no probe exists before E15).
The stand-ins are fixtures of this script; they are not SUT-R and never leave it.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_liquidity.py [--symbol NQ --tf 1h --bars 2000]
    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_liquidity.py --stress S42_pivot_repeat_synth
"""
import argparse
import json
import os
import sys
import time
import types
from dataclasses import dataclass

REF = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
STRESS_OUT = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "stress", "out"))
for p in (REF, P5):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import refcommon as rc  # noqa: E402
import ref_s11_cone as s11  # noqa: E402
import ref_s3_atr as s3  # noqa: E402
import ref_s4_htf_levels as s4  # noqa: E402
import ref_s5_structure as s5  # noqa: E402
import ref_s6_sessions as s6  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_liquidity as LQ  # noqa: E402
import sutr_types as T  # noqa: E402

TF_MAP = {"1h": "60", "15m": "15", "5m": "5", "4h": "240"}
SESS_SRC = {"asia": T.SRC_ASIA, "london": T.SRC_LDN, "nyam": T.SRC_NYAM, "nypm": T.SRC_NYPM}


@dataclass
class M13OutX(T.M13Out):
    pdT: float = float("nan")
    pwT: float = float("nan")
    pmT: float = float("nan")


def _frame(ctx):
    return pd.DataFrame({"time": ctx.time, "open": ctx.open, "high": ctx.high, "low": ctx.low, "close": ctx.close,
                         "volume": np.nan_to_num(ctx.volume)})


def _htf_events(ctx, prov, tf, n, row):
    """HTF pivots (p = 3, F-08) and FVGs of one HTF row, keyed by the chart bar that first sees them. The pivots
    carry their row ('HTF' / 'STF'; ARCH §20.2 R-11)."""
    hb = prov.full(tf)
    piv, fvg = {}, {}
    if len(hb) < 8:
        return piv, fvg
    tf_sec = s4.tf_in_seconds(tf)
    deliver = np.searchsorted(ctx.time, hb.close_time, "left")       # first chart bar opening at/after the close
    p = s5.pivots_f08(hb.high, hb.low, 3)
    for c in range(len(hb)):
        j = int(deliver[c])
        if j >= n:
            continue
        for side, key in ((1, "ph"), (-1, "pl")):
            if not np.isnan(p[key][c]):
                i = int(p[key + "_bar"][c])
                piv.setdefault(j, []).append(T.PivotEvent(p=3, side=side, price=float(p[key][c]),
                                                          formT=int(hb.open_time[i]), confT=int(hb.close_time[c]),
                                                          pivotBar=-1, tfSec=tf_sec, row=row))
    a = s3.m02_series(hb.high, hb.low, hb.close)["atr14"]
    for c in range(2, len(hb)):
        j = int(deliver[c])
        if j >= n or not a[c] > 0:
            continue
        h2, l2, h, l = hb.high[c - 2], hb.low[c - 2], hb.high[c], hb.low[c]
        z = None
        if l > h2 and l - h2 >= 0.15 * a[c]:
            z = (T.KD_FVG_UP, 1, float(l), float(h2))
        elif h < l2 and l2 - h >= 0.15 * a[c]:
            z = (T.KD_FVG_DN, -1, float(l2), float(h))
        if z is not None:
            kind, d, top, bot = z
            fvg.setdefault(j, []).append(T.Zone(kind=kind, dir=d, top=top, bottom=bot, oTop=top, oBot=bot,
                                                formT=int(hb.open_time[c - 1]), confT=int(hb.close_time[c]),
                                                confBar=-1, tfSec=tf_sec, ce=(top + bot) / 2, formAtr=float(a[c])))
    return piv, fvg


def stand_ins(symbol, symbol_info, real_m06=True):
    S = {}                                                            # per-run event tables (filled in Phase A)
    tpl = s11._template_of(symbol)

    def series_m02(ctx):
        return s3.m02_series(ctx.high, ctx.low, ctx.close)

    def series_m01(ctx):
        a = ctx.series["atr14"]
        return {"dataOK": s3.data_ok(ctx.open, ctx.high, ctx.low, ctx.close, ctx.time, a),
                "warm": s3.warm_flag(ctx.n), "gapBar": s3.gap_bar(ctx.open, ctx.close, a),
                "holeBar": s11.hole_flags(ctx.time, ctx.tfMs, tpl)}

    def step_m02(ctx, es, bar, bo):
        g = bar.s
        return T.M02Out(tr=g("tr"), atr14=g("atr14"), atr100=g("atr100"), atrE=g("atrE"), lvr=g("lvr"), uBl=g("uBl"),
                        tickVal=ctx.sym.tickVal, assetClass=int(T.asset_class(ctx.sym)), tfGroupLe15=ctx.tfSec <= 900)

    def series_m03(ctx):
        n = ctx.n
        piv = {}
        for p in (5, 3):
            pv = s5.pivots_f08(ctx.high, ctx.low, p)
            for t in range(n):
                for side, key in ((1, "ph"), (-1, "pl")):
                    if not np.isnan(pv[key][t]):
                        i = int(pv[key + "_bar"][t])
                        piv.setdefault(t, []).append(T.PivotEvent(p=p, side=side, price=float(pv[key][t]),
                                                                  formT=int(ctx.time[i]),
                                                                  confT=int(ctx.closeTime[t]), pivotBar=i,
                                                                  tfSec=ctx.tfSec))
        bx = s5.nr7_box(ctx.high, ctx.low, ctx.close)
        frz, t0, frozen = {}, -1, False
        for t in range(n):
            if bx["boxEv"][t] == 1:
                t0, frozen = t, False
            active = not np.isnan(bx["boxTop"][t])
            if not active:
                t0, frozen = -1, False
                continue
            if t0 >= 0 and t > t0 and not frozen and not bx["onNR"][t] and bx["boxEv"][t] == 0:
                frozen = True
                frz[t] = (float(bx["boxTop"][t]), float(bx["boxBot"][t]), int(ctx.time[max(t0 - 9, 0)]))
        S["piv"], S["frz"] = piv, frz
        return {}

    def step_m03(ctx, es, bar, bo):
        return T.M03Out(pivots=S["piv"].get(bar.i, []), rangeFreeze=S["frz"].get(bar.i))

    def series_m13(ctx):
        df = _frame(ctx)
        info = s4.symbol_info(symbol, symbol_info or None)
        lv, _ = s4.htf_levels(df, ctx.tf, info, extra_tfs=[])
        S["lv"] = lv
        prov = s4.HtfProvider(s4.bars_from_df(df, ctx.tf), ctx.tf, info)
        piv, fvg = {}, {}
        for tf, row in (("D", "HTF"), ("240", "STF")):          # the Day Trading rows (ARCH §17.2)
            if s4.tf_relation(tf, ctx.tf) != "above":
                continue
            p_, f_ = _htf_events(ctx, prov, tf, ctx.n, row)
            for k, v in p_.items():
                piv.setdefault(k, []).extend(v)
            for k, v in f_.items():
                fvg.setdefault(k, []).extend(v)
        S["hpiv"], S["hfvg"] = piv, fvg
        return {}

    def step_m13(ctx, es, bar, bo):
        r = S["lv"].iloc[bar.i]
        o = M13OutX(pivots=S["hpiv"].get(bar.i, []), htfFvg=S["hfvg"].get(bar.i, []))
        for k, pre, flag in (("D", "pd", "newD"), ("W", "pw", "newW"), ("M", "pm", "newM")):
            h, l, t1 = float(r[pre + "H"]), float(r[pre + "L"]), float(r[pre + "T"])
            setattr(o, pre + "H", h)
            setattr(o, pre + "L", l)
            setattr(o, pre + "T", t1 if not np.isnan(t1) else float("nan"))
            setattr(o, pre + "Valid", bool(int(r[pre + "OK"]) == 1 and not np.isnan(h)))
            setattr(o, flag, bool(int(r[flag]) == 1))
        if np.isnan(o.pdT):
            o.pdT = None
        if np.isnan(o.pwT):
            o.pwT = None
        if np.isnan(o.pmT):
            o.pmT = None
        return o

    def series_m12(ctx):
        lv = {}
        tf_min = ctx.tfSec // 60
        if tpl is not None and tf_min < 1440:
            _, inst = s6.session_levels(_frame(ctx), tf_min)
            for r in inst.itertuples():
                if r.fin_bar < 0 or r.no_value:
                    continue
                lv.setdefault(int(r.fin_bar), []).append(T.SessionLevel(
                    src=SESS_SRC[r.session], high=float(r.high), low=float(r.low), startT=int(r.S), endT=int(r.E),
                    exact=int(r.method) >= s6.METHOD_LTF, tfSec=int((r.E - r.S) // 1000)))
        S["sess"] = lv
        return {}

    td_tpl = tpl if tpl in T.TD_RULES else None

    def step_m12(ctx, es, bar, bo):
        return T.M12Out(levels=S["sess"].get(bar.i, []), tdIdx=T.trading_day_index(bar.time, td_tpl), tdTpl=td_tpl)

    def m06_stand_in_step(ctx, es, bar, bo):
        """--stand-in-m06 only: drop traded-through objects (dead key) and registry entries; maxAway for zones."""
        h, l, a1 = bar.high, bar.low, bar.s("atr14", 1)
        for coll in (es.m04.lqPool, es.m04.imPark):
            for x in list(coll):
                if x.isZone and a1 > 0:
                    x.maxAway = max(x.maxAway, ((x.price - l) if x.side > 0 else (h - x.price)) / a1)
                if x.tradedThrough(h, l):
                    coll.remove(x)
                    es.m06.deadKeys.append(x.key())
        es.m04.lqReg[:] = [e for e in es.m04.lqReg if not ((h > e.price) if e.side > 0 else (l < e.price))]
        return T.M06Out()

    ns = types.SimpleNamespace
    mods = {
        "sutr_foundation": ns(series_m02=series_m02, step_m02=step_m02, series_m01=series_m01,
                              init_m01=lambda ctx: ns(), step_m01=lambda ctx, es, bar, bo: T.M01Out(
                                  warm=bool(bar.s("warm")), integInH=False, integShareH=0.0)),
        "sutr_structure": ns(series_m03=series_m03, init_m03=lambda ctx: ns(), step_m03=step_m03),
        "sutr_htf": ns(series_m13=series_m13, init_m13=lambda ctx: ns(), step_m13=step_m13),
        "sutr_sessions": ns(series_m12=series_m12, init_m12=lambda ctx: ns(), step_m12=step_m12,
                            init_m14=lambda ctx: ns(), step_m14=lambda ctx, es, bar, bo: T.M14Out()),
        "sutr_calibration": ns(series_m21=lambda ctx: {"hiH": ctx.high.copy(), "loH": ctx.low.copy()},
                               init_m21=lambda ctx: T.M21State(),
                               resolve_m21=lambda ctx, es, bar, bo: T.M21ResolveOut()),
    }
    if not real_m06:
        mods["sutr_lifecycle"] = ns(init_m06=lambda ctx: T.M06State(), step_m06=m06_stand_in_step)
    return mods


class CheckedEngine(E.Engine):
    """The engine with the liquidity invariants checked after E7 of every engine bar."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.viol = {k: 0 for k in ("caps", "dupKey", "createMerge", "arrive", "deadLive", "regionSpan",
                                    "regionMissing")}
        self.near_pairs_bars = 0
        self.tot = {k: 0 for k in ("inserted", "merged", "arrivalRejected", "pushed", "reentered", "parked",
                                   "deadSkipped", "holeSkipped", "events3to4", "ejected", "trimmed", "newFvg",
                                   "fvgGated", "voidMerged", "newIfvg", "htfFvg")}
        self.mx = {k: 0 for k in ("lqPool", "lqReg", "imPark", "imFvg", "imIfvg", "regions", "eqCount")}
        self.first_bad = []

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 8:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def _engine_bar(self, bar, bo):
        m4 = self.es.m04
        pre = {x.key(): x.price for x in m4.lqPool} if m4 is not None else {}    # prices before E6
        super()._engine_bar(bar, bo)
        if bo.m05 is None:
            return
        es, i = self.es, bar.i
        m4, m7 = es.m04, es.m07
        A = bo.m02.atr14
        h, l = bar.high, bar.low
        sizes = {"lqPool": len(m4.lqPool), "lqReg": len(m4.lqReg), "imPark": len(m4.imPark), "imFvg": len(m7.imFvg),
                 "imIfvg": len(m7.imIfvg), "regions": len(bo.m05.lqRegions)}
        for k, v in sizes.items():
            self.mx[k] = max(self.mx[k], v)
            if v > T.CAP["lqRegions" if k == "regions" else k]:
                self._bad("caps", i, f"{k} {v}")
        live = list(m4.lqPool) + list(m4.imPark)
        keys = [x.key() for x in live]
        if len(keys) != len(set(keys)):
            self._bad("dupKey", i, "duplicate key in lqPool/imPark")
        dead = set(es.m06.deadKeys)
        for x in live:
            self.mx["eqCount"] = max(self.mx["eqCount"], x.eqCount)
            if x.key() in dead:
                self._bad("deadLive", i, str(x.key()))
        for e in m4.lqReg:
            if e.key() in dead:
                self._bad("deadLive", i, "registry " + str(e.key()))
        o4 = bo.m04
        new = set(o4.inserted)
        for x in live:
            if x.key() in new and x.tradedThrough(h, l):
                self._bad("arrive", i, str(x.key()))
        pts = [x for x in m4.lqPool if not x.isZone]
        near = False
        mt = self.ctx.sym.mintick
        order = {k: n for n, k in enumerate(o4.inserted)}
        for x in pts:
            for y in pts:
                if y is x or LQ.MERGE_CLASS[y.kind] != LQ.MERGE_CLASS[x.kind]:
                    continue
                if abs(x.price - y.price) <= 0.10 * A:
                    near = True
                # creation-time rule (ARCH §20.2 R-8): x created this bar at its key price P0 must not lie within
                # 0.10*A of a member y live at that moment. Merges only move prices outward, so y's price then lay
                # between its price before x's creation (pre-bar, or its own creation price) and its price now; the
                # violation is certain only when both ends are within 0.10*A (a later outward merge is not counted)
                kx, ky = x.key(), y.key()
                if kx not in new:
                    continue
                if ky in new:
                    if order[ky] > order[kx]:
                        continue
                    ys = y.keyTk * mt
                elif ky in pre:
                    ys = pre[ky]
                else:
                    continue
                p0 = x.keyTk * mt
                if max(abs(p0 - ys), abs(p0 - y.price)) <= 0.10 * A or p0 == ys == y.price:
                    self._bad("createMerge", i, f"{kx} vs {ky}")
        self.near_pairs_bars += int(near)
        for g in bo.m05.lqRegions:
            if g.hi - g.lo > 0.75 * A + 1e-9:
                self._bad("regionSpan", i, f"{g.lo}-{g.hi}")
        if len(bo.m05.lqRegions) < T.CAP["lqRegions"]:
            for x in m4.lqPool:
                if x.st in T.POOL_STATES and x.regionId < 0:
                    self._bad("regionMissing", i, str(x.key()))
        t = self.tot
        for k in ("inserted", "merged", "arrivalRejected", "pushed", "reentered", "parked", "deadSkipped",
                  "holeSkipped"):
            t[k] += len(getattr(o4, k))
        for e in o4.events:
            t["events3to4"] += int(e.toSt == 4)
            t["ejected"] += int(e.toSt == 13)
            t["trimmed"] += int(e.toSt == 14)
        t["newFvg"] += len(bo.m07.newFvg)
        t["fvgGated"] += int(getattr(bo.m07, "gated", 0))                 # F-11b quality gate (R-10)
        t["voidMerged"] += len(bo.m07.voidMerged)
        t["newIfvg"] += int(bo.m07.newIfvg)
        t["htfFvg"] += len(bo.m07.toInsertHtf)


def load_window(a):
    if a.stress:
        path = os.path.join(STRESS_OUT, a.stress + ".json")
        man = json.load(open(os.path.join(STRESS_OUT, "manifest.json")))
        meta = next(x for x in man["scenarios"] if x["id"] == a.stress)
        bars = json.load(open(path))
        sc = {"symbol": meta["symbol"], "tf": meta["tf"]}
        if meta.get("symbol_info"):
            sc["symbol_info"] = meta["symbol_info"]
        return bars, sc, meta["symbol"], meta.get("symbol_info") or {}, a.stress
    df = rc.load((a.symbol, a.tf), bars=a.bars)
    return df, {"symbol": a.symbol, "tf": TF_MAP[a.tf]}, a.symbol, {}, f"{a.symbol}_{a.tf}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--symbol", default="NQ")
    ap.add_argument("--tf", default="1h")
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--stress", default=None, help="a stress scenario id, e.g. S42_pivot_repeat_synth")
    ap.add_argument("--stand-in-m06", action="store_true", help="use the minimal M06 stand-in instead of the file")
    ap.add_argument("--plain", action="store_true", help="only try a plain engine run (no stand-ins) and report")
    a = ap.parse_args(argv)
    data, sc, sym, info, name = load_window(a)
    if a.plain:
        try:
            E.run(data, sc, upto="E7")
            print(f"{name}: plain engine run through E7 completed")
        except NotImplementedError as e:
            print(f"{name}: plain engine run stops: NotImplementedError: {str(e).splitlines()[0]}")
        return 0
    real_m06 = not a.stand_in_m06 and os.path.isfile(os.path.join(REF, "sutr_lifecycle.py"))
    ctx = E.build_context(data, sc, True, None, E.Registry(overrides=stand_ins(sym, info, real_m06)))
    eng = CheckedEngine(ctx, upto="E7")
    t0 = time.time()
    out = eng.run()
    dt = time.time() - t0
    rec = out["records"]
    print(f"data {name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt:.2f} s through E0-E7; "
          f"M06 = {'sutr_lifecycle.py' if real_m06 else 'stand-in'}")
    print(f"Phase A: HOLE bars {int(np.sum(ctx.series['holeBar']))}, GAP bars {int(np.sum(ctx.series['gapBar']))}")
    print("operation totals " + ", ".join(f"{k} {v}" for k, v in eng.tot.items()))
    print("max sizes " + ", ".join(f"{k} {v}" for k, v in eng.mx.items()))
    print(f"record fields: max nPool {max(rec['nPool'])}, max nReg {max(rec['nReg'])}, max nPark {max(rec['nPark'])}, "
          f"max nRegions {max(rec['nRegions'])}, max nFvg {max(rec['nFvg'])}, insert bars {sum(rec['insertBar'])}")
    print(f"invariant violations {eng.viol}")
    print(f"bars with a same-class point pair within 0.10*A after creation (outward merges; informational): "
          f"{eng.near_pairs_bars}")
    inv = getattr(eng.es.m06, "inv", None)
    if inv is not None:
        print(f"M06 invariant counters {inv}")
    if a.stress and a.stress.startswith("S42"):
        pool = eng.es.m04.lqPool
        for side, px in ((1, 101.0), (-1, 100.0)):
            at = [x for x in pool if x.side == side and not x.isZone and abs(x.price - px) < 1e-9]
            print(f"S42 live pools at {px:.2f} (side {side:+d}): {len(at)}; eqCount {[x.eqCount for x in at]}")
    for s in eng.first_bad:
        print("  " + s)
    print("no lifecycle shares, merge shares or pre-registered statistics are printed")
    return 0 if all(v == 0 for v in eng.viol.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
