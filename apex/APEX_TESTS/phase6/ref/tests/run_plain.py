#!/usr/bin/env python3
"""run_plain: one PLAIN SUT-R run (every provider file, no stand-ins) on a data-lab window, with operation counts,
invariant counters, runtime per bar and a determinism digest. Preparation tool (VALIDATION_PLAN §1.1); it computes no
pre-registered statistic (P6-M1, M2, M3, P1, F1, B1, R1, S1, VP-D) and prints no marker, tag, alert or outcome count.

    $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data NQ_1h                       # full file, BALANCED
    $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data ES_5m --mode FAST --twice   # + determinism (2 runs)
    $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data BTC_1h --last 10000 --prior none
    $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data NQL_5m --symbol NQ --bars 20000 --json out.json
    $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data GC_1h_vendor --symbol GC     # TF from the "1h" part
    $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data NQ_1h --last 2000 --lower 5=NQ_5m   # R7 intrabars

Printed: bars, engine bars, wall time and ms per bar; operation counts summed over the engine bars (pivots, M04
inserts / merges / arrival refusals / pool events, M06 lifecycle transitions, M07 FVGs and candidates, M12 levels,
M13 new periods, M21 probes issued / resolved / discarded, drift resets); every invariant counter of M26 that is not 0
(and their sum, the record field invHits on the last bar); the end-of-run audit (sutr_debug.audit_m26, meta['audit']); the M26 reports
(not violations); the maximum per-bar collection sizes of the record (nPool, nReg, ...); the first violations M26
logged; the record field count; the peak resident memory (maxRssMB); and the SHA-256 of the whole output (records, plots, alerts, drawings), which two
identical runs must reproduce (--twice). Exit status 1 on an exception, an invariant hit, an audit violation or a
determinism mismatch.

`--skip N` cuts the file: the chart starts at row N with no history at all. `--later-start S` is ECR-1's later start
(sutr_engine `skip`, run_pinets.mjs --skip semantics): the chart starts at row S of the loaded window, and only the
request.security series (M13) see the rows before it. A later-start run is a single run like any other here; its
comparison with a full run on real data is P6-S1 / VP-R3 (pre-registered), which this tool never does.

The R-67 start-point export (ARCH §20.2 R-93) is summarised as "r67": the largest near set per side and of the
decision records per bar, and their overflow counts (n > K, m > M: fail-closed bars).

`--prior none` sets the SUT-R scenario switch `m17_prior_cell = "none"` (the NONE cell p0 on every bar, an ablation
switch for VALIDATION_PLAN §2 "prior with vs without ..."; the default "arch" is ARCH §8.2's cell).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (P5, REF):
    if p not in sys.path:
        sys.path.insert(0, p)

import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402

TF_OF_SUFFIX = {"1m": "1", "5m": "5", "15m": "15", "1h": "60", "4h": "240", "1D": "D", "1W": "W"}
SIZE_FIELDS = ("nPool", "nReg", "nPark", "nWatch", "nRegions", "nFvg", "nIfvg", "nPending", "nOpen")
HIDDEN_ROLES = ("marker", "tag")          # never counted here (P6-M2 rates are pre-registered)


def _enc(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int,)):
        return v
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if math.isnan(f):
        return None
    return repr(f)


def digest(out) -> str:
    """SHA-256 over every record field, plot, alert and drawing (floats by repr, na as null)."""
    h = hashlib.sha256()
    for name in sorted(out["records"]):
        h.update(name.encode())
        h.update(json.dumps([_enc(x) for x in out["records"][name]]).encode())
    for title in sorted(out["plots"]):
        h.update(title.encode())
        h.update(json.dumps([_enc(x) for x in out["plots"][title]]).encode())
    h.update(json.dumps(out["alerts"], sort_keys=True, default=_enc).encode())
    h.update(json.dumps(out["drawings"], sort_keys=True, default=_enc).encode())
    return h.hexdigest()


def load(data: str, bars=None, skip=None, last=None):
    df = rc.load(data)
    if last:
        df = df.iloc[max(0, len(df) - int(last)):]
    if skip:
        df = df.iloc[int(skip):]
    if bars:
        df = df.iloc[:int(bars)]
    return df.reset_index(drop=True)


OPS = ("m03Pivots", "m04Inserted", "m04Merged", "m04ArrivalRejected", "m04Events", "m06Events", "m07NewFvg",
       "m07ToInsert", "m07ToInsertHtf", "m12Levels", "m13NewD", "m13NewW", "m13NewM", "m21Issued", "m21Resolved",
       "m21Discarded", "m21DriftOnBars")


class OpsEngine(E.Engine):
    """The plain engine plus operation counts read from each engine bar's outputs (bo); it changes nothing."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.ops = {k: 0 for k in OPS}

    def _engine_bar(self, bar, bo):
        super()._engine_bar(bar, bo)
        o = self.ops
        o["m03Pivots"] += len(bo.m03.pivots)
        o["m04Inserted"] += len(bo.m04.inserted)
        o["m04Merged"] += len(bo.m04.merged)
        o["m04ArrivalRejected"] += len(bo.m04.arrivalRejected)
        o["m04Events"] += len(bo.m04.events)
        o["m06Events"] += len(bo.m06.events)
        o["m07NewFvg"] += len(bo.m07.newFvg)
        o["m07ToInsert"] += len(bo.m07.toInsert)
        o["m07ToInsertHtf"] += len(bo.m07.toInsertHtf)
        o["m12Levels"] += len(bo.m12.levels)
        o["m13NewD"] += int(bool(bo.m13.newD))
        o["m13NewW"] += int(bool(bo.m13.newW))
        o["m13NewM"] += int(bool(bo.m13.newM))
        o["m21Issued"] += int(bo.m21i.nIssued)
        o["m21Resolved"] += int(bo.m21r.nResolved)
        o["m21Discarded"] += int(bo.m21r.nDiscarded)
        o["m21DriftOnBars"] += int(bool(bo.m21r.driftFired))


def run_once(df, symbol: str, tf: str, inputs, scenario_extra):
    sc = {"symbol": symbol, "tf": tf}
    sc.update(scenario_extra)
    ctx = E.build_context(df, sc, True, inputs)
    eng = OpsEngine(ctx)
    t0 = time.time()
    out = eng.run()
    dt = time.time() - t0
    return out, eng, dt


def summary(out, eng, dt) -> dict:
    es = eng.es
    rec = out["records"]
    n = len(rec["engine"])
    st26 = es.m26
    inv = dict(st26.inv) if st26 is not None else {}
    nz = {k: v for k, v in inv.items() if v}
    sizes = {k: max(rec[k]) if rec[k] else 0 for k in SIZE_FIELDS if k in rec}
    objs = {k: sum(1 for o in v if o.get("role") not in HIDDEN_ROLES) for k, v in out["drawings"].items()}
    return {"n": n, "engineBars": int(sum(rec["engine"])), "sec": round(dt, 2),
            "msPerBar": round(1000.0 * dt / max(1, n), 3), "invHitsLast": rec["invHits"][-1] if n else 0,
            "invNonZero": nz, "audit": out["meta"].get("audit"), "reports": dict(getattr(st26, "reports", {}) or {}),
            "ops": dict(getattr(eng, "ops", {}) or {}),
            "maxSizes": sizes, "firstBad": list(getattr(st26, "firstBad", []) or [])[:10],
            "recordFields": len(rec), "plots": len(out["plots"]), "objectsNonMarker": objs, "digest": digest(out),
            "skip": out["meta"].get("skip", 0), "r67": r67_summary(rec)}


def r67_summary(rec) -> dict:
    """Well-formedness of the R-67 export (ARCH §20.2 R-93) of one run: maxima and overflow counts."""
    if "r67Dec" not in rec:
        return {}
    s = {}
    for sd in ("Up", "Dn"):
        s["nearMax" + sd] = max(rec["r67NearN" + sd], default=0)
        s["nearOvf" + sd] = int(sum(rec["r67NearOvf" + sd]))
    s["decMax"] = max(rec["r67DecN"], default=0)
    s["decOvf"] = int(sum(rec["r67DecOvf"]))
    s["decBars"] = sum(1 for x in rec["r67DecN"] if x)
    return s


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", required=True, help="data-lab name <SYM>_<TF>, e.g. NQ_1h, ES_5m, NQL_5m")
    ap.add_argument("--symbol", default=None, help="symbol preset (default: the data name's prefix)")
    ap.add_argument("--bars", type=int, default=None)
    ap.add_argument("--skip", type=int, default=None)
    ap.add_argument("--last", type=int, default=None, help="keep only the last N bars of the file")
    ap.add_argument("--later-start", type=int, default=None, dest="later_start",
                    help="ECR-1 later start: the chart starts at row S of the window, M13 keeps the rows before it")
    ap.add_argument("--mode", default="BALANCED", choices=("BALANCED", "FAST"))
    ap.add_argument("--prior", default="arch", choices=("arch", "none"))
    ap.add_argument("--display", default=None)
    ap.add_argument("--input", action="append", default=[], help="extra input override name=value (repeatable)")
    ap.add_argument("--lower", action="append", default=[],
                    help="lower-TF data-lab file for the R7 session reader, TF=NAME (e.g. 5=NQ_5m; repeatable)")
    ap.add_argument("--twice", action="store_true", help="run twice and require identical digests")
    ap.add_argument("--json", default=None, help="write the summary as JSON here")
    a = ap.parse_args(argv)
    sym = a.symbol or a.data.split("_")[0]
    tf = next((TF_OF_SUFFIX[p] for p in reversed(a.data.split("_")) if p in TF_OF_SUFFIX), None)
    if tf is None:
        ap.error(f"no TF suffix ({', '.join(TF_OF_SUFFIX)}) in the data name {a.data}")
    df = load(a.data, a.bars, a.skip, a.last)
    inputs = {"mode": a.mode}
    if a.display:
        inputs["display"] = a.display
    for kv in a.input:
        k, v = kv.split("=", 1)
        inputs[k] = v
    extra = {} if a.prior == "arch" else {"m17_prior_cell": "none"}
    if a.lower:
        extra["lower"] = [{"tf": kv.split("=", 1)[0], "data": kv.split("=", 1)[1]} for kv in a.lower]
    if a.later_start:
        extra["skip"] = int(a.later_start)
    label = f"{a.data} ({sym}, tf {tf}) bars {len(df)} mode {a.mode} prior {a.prior}" + (
        f" later start {a.later_start}" if a.later_start else "")
    try:
        out, eng, dt = run_once(df, sym, tf, inputs, extra)
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        print(f"FAILED {label}: {type(e).__name__}: {e}")
        return 1
    s = summary(out, eng, dt)
    s["label"] = label
    ok = not s["invNonZero"] and s["invHitsLast"] == 0
    aud = s["audit"] or {}
    bad_audit = {k: v for k, v in aud.items() if v and k not in ("pathChecked", "coneChecked", "anchorNotLastConfirmed")}
    ok = ok and not bad_audit
    if a.twice:
        out2, eng2, dt2 = run_once(df, sym, tf, inputs, extra)
        d2 = digest(out2)
        s["digest2"] = d2
        s["deterministic"] = d2 == s["digest"]
        s["sec2"] = round(dt2, 2)
        ok = ok and s["deterministic"]
    try:                                          # peak resident memory of this process (Linux: KiB)
        import resource
        s["maxRssMB"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)
    except Exception:  # noqa: BLE001
        s["maxRssMB"] = None
    print(json.dumps(s, indent=1, default=str))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(s, f, indent=1, default=str)
    print(("OK " if ok else "NOT OK ") + label)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
