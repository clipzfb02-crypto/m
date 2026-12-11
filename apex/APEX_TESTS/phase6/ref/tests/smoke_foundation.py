"""Smoke run of sutr_foundation (M02, M01) through sutr_engine, bar by bar, up to engine step E0.

Datasets: the first 2,000 bars of NQ 1h, ES 5m and BTC 1h from the data lab, and the E0-relevant stress scenarios
(S15/S16/S17 missing volume, S22 data holes, S30/S32 DST, S37 FX) run to completion. Providers: the real
sutr_foundation.py (M01 and M02 have no upstream module; no stand-ins are used). The step functions are wrapped only
to collect their outputs. Prints operation counts and invariant counters only (no pre-registered statistic).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_foundation.py [--plain]

--plain runs the whole engine (E0-E17, Phase C) with every other module from its SUT-R provider file, so M01/M02 are
checked inside a plain run; the default stops at E0.
"""
import argparse
import json
import os
import sys
import time
from collections import Counter
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5_REF = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5_REF):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_foundation as F  # noqa: E402
import sutr_types as T  # noqa: E402

STRESS = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "stress", "out"))
BARS = 2000
UPTO = "E0"           # --plain: None (the full engine with every provider file)


def collecting_provider(store):
    def step_m02(ctx, es, bar, bo):
        out = F.step_m02(ctx, es, bar, bo)
        store["m02"][bar.i] = out
        return out

    def step_m01(ctx, es, bar, bo):
        out = F.step_m01(ctx, es, bar, bo)
        store["m01"][bar.i] = out
        return out

    return SimpleNamespace(series_m02=F.series_m02, step_m02=step_m02, series_m01=F.series_m01,
                           init_m01=F.init_m01, step_m01=step_m01)


def check(label, candles, scenario):
    store = {"m02": {}, "m01": {}}
    trace = []
    t0 = time.perf_counter()
    out = E.run(candles, scenario, upto=UPTO, providers={"sutr_foundation": collecting_provider(store)}, trace=trace)
    dt = time.perf_counter() - t0
    rec = out["records"]
    n = out["meta"]["n"]
    ctx = E.build_context(candles, scenario, True, None)
    s2 = F.series_m02(ctx)
    ctx.series.update(s2)
    s1 = F.series_m01(ctx)
    a, ae = s2["atr14"], s2["atrE"]
    gap, hole, ok, warm = s1["gapBar"], s1["holeBar"], s1["dataOK"], s1["warm"]
    H = ctx.H
    inv = Counter()
    # Phase A invariants
    inv["series_len"] += sum(len(v) != n for v in list(s1.values()) + list(s2.values()))
    inv["dataOK_without_A>0"] += int(np.sum(ok & ~(a > 0)))
    inv["dataOK_before_bar13"] += int(np.sum(ok[:13]))
    inv["warm_not_barindex>=513"] += int(np.sum(warm != (np.arange(n) >= 513)))
    inv["gap_or_hole_on_bar0"] += int(gap[0]) + int(hole[0])
    raw = np.zeros(n, dtype=bool)
    raw[1:] = (ctx.time[1:] - ctx.closeTime[:-1]) > T.HOLE_MS
    inv["hole_not_raw_gap>4h"] += int(np.sum(hole & ~raw))
    both = ~np.isnan(a) & ~np.isnan(ae)
    inv["atrE<A"] += int(np.sum(ae[both] < a[both]))
    inv["atrE!=A_before_199"] += int(np.sum(both[:199] & (ae[:199] != a[:199])))
    inv["record_mismatch"] += sum(int(rec[k][i]) != int(bool(s1[k][i])) for k in ("gapBar", "holeBar", "dataOK", "warm")
                                  for i in range(n))
    # Phase B invariants
    eng = [i for i in range(n) if rec["engine"][i]]
    inv["engine!=dataOK"] += int(len(eng) != int(ok.sum()))
    e0 = [(i, m) for i, s, m, f in trace if s == "E0"]
    inv["E0_order"] += sum(1 for k in range(0, len(e0), 2) if [m for _, m in e0[k:k + 2]] != ["M02", "M01"])
    flags = gap | hole
    dq_hist = {k: Counter() for k in T.DQ_SUBSYSTEMS}
    blocked_events = 0
    for i in eng:
        m1, m2 = store["m01"][i], store["m02"][i]
        lo = max(0, i - H + 1)
        nf = int(flags[lo:i + 1].sum())
        inv["integInH"] += int(m1.integInH != (nf > 0))
        inv["integShareH"] += int(abs(m1.integShareH - nf / H) > 1e-12)
        inv["warm_field"] += int(m1.warm != bool(warm[i]))
        inv["warmText"] += int((m1.warmText == "") != m1.warm)
        inv["dq_keys"] += int(list(m1.dq) != list(T.DQ_SUBSYSTEMS))
        inv["dq_price_feed_not_OK"] += int(m1.dq["price"] != 0) + int(m1.dq["feed"] != 0)
        inv["volatility_vs_warm"] += int((m1.dq["volatility"] == int(T.DQ.WARMING)) == m1.warm)
        inv["volume_BLOCKED"] += int(m1.dq["volume"] == int(T.DQ.BLOCKED))
        inv["blockedNow_not_BLOCKED"] += sum(m1.dq[k] != int(T.DQ.BLOCKED) for k in m1.dqBlockedNow)
        inv["m02_atr_mismatch"] += int(m2.atr14 != a[i]) + int(m2.atrE != ae[i])
        blocked_events += len(m1.dqBlockedNow)
        for k, v in m1.dq.items():
            dq_hist[k][T.DQ(v).name] += 1
    bad = {k: v for k, v in inv.items() if v}
    calls = Counter(f for _, _, _, f in trace)
    print(f"{label}: n={n} H={H} engineBars={len(eng)} GAP={int(gap.sum())} HOLE={int(hole.sum())} "
          f"integInH_bars={sum(store['m01'][i].integInH for i in eng)} dqBlockedNow={blocked_events} "
          f"calls={dict(calls)} {dt:.2f}s")
    print("    dq: " + "; ".join(f"{k} " + ",".join(f"{s}:{c}" for s, c in sorted(h.items()))
                                 for k, h in dq_hist.items()))
    print(f"    invariants: {sum(inv.values())} violations" + (f" {bad}" if bad else ""))
    return sum(inv.values())


def main(argv=None):
    global UPTO
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plain", action="store_true",
                    help="run the full engine (E0-E17) with every module from its SUT-R provider file")
    a = ap.parse_args(argv)
    UPTO = None if a.plain else "E0"
    if a.plain:
        print("--plain: the full engine E0-E17 with every provider file (M01/M02 outputs collected)")
    total = 0
    for sym_tf, sym, tf in (("NQ_1h", "NQ", "60"), ("ES_5m", "ES", "5"), ("BTC_1h", "BTC", "60")):
        try:
            df = rc.load(sym_tf)
        except FileNotFoundError:
            print(f"{sym_tf}: data lab file missing, skipped")
            continue
        df = df.iloc[:BARS].reset_index(drop=True)
        total += check(f"{sym_tf} first {len(df)}", df, {"symbol": sym, "tf": tf})
    man = json.load(open(os.path.join(STRESS, "manifest.json")))
    want = ("S15_", "S16_", "S17_", "S22_", "S30_", "S32_", "S37_")
    for sc in man["scenarios"]:
        if not sc["id"].startswith(want):
            continue
        candles = json.load(open(os.path.join(STRESS, sc["files"]["json"])))
        scen = {"symbol": sc["symbol"], "tf": sc["tf"], "symbol_info": sc.get("symbol_info") or {}}
        total += check(sc["id"], candles, scen)
    print(f"TOTAL invariant violations: {total}")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
