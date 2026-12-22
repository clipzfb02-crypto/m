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
    $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data BTC_5m --since 2017-01-01 --digest-only   # bounded memory
    $PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data ES_5m --stream-dir /path/rec   # records kept on disk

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

Streaming records (long histories, e.g. BTC 5m 2017-2026 at about 6 GB in memory): `--digest-only` writes every
record field to disk in chunks of STREAM_CHUNK values while the engine runs (StreamEngine / StreamField: one pickle
file per field, appended chunk by chunk, read back in bar order), computes the summary and the digest from those
files one chunk at a time (digest_stream: the same bytes as digest()), and deletes them at the end. Memory then
holds the engine state, the Phase A series, the alerts and the drawings, plus at most STREAM_CHUNK values per
field. `--stream-dir DIR` does the same and keeps the files in DIR (with manifest.json; read_stream(DIR) opens
them again). `--since YYYY-MM-DD` keeps the rows from that UTC date on (before --last / --skip / --bars).

`--dump PATH` writes the run as the start-point checker's input (records, meta with skip = the later start or 0, the
run's own OHLC from the loaded window; tools/README.md). It only writes the file: the checker is never run here, and
on real data a full-run dump and a later-start dump are inputs of P6-S1 / VP-R3, run only in Phase 6.

`--vpdx auto|on|off` (default auto = on with --dump or --stream-dir) adds the VP-D analyser's exports
(sutr_vpdx: per-probe O5 records, per-object M06 lifecycle events, session levels with EXACT/APPROX and r7From, the
per-bar first-touch triple, the M20 k = H ring push log, the m17_prior_cell arm) as a separate key: `vpdx` in the
dump, `vpdx.json` + `vpdx_*.pkl` in a stream directory, which also gets `meta.json` and `ohlc.json.gz`. The records
and the digest are byte-identical with and without it (README "vpd exports"); the summary's "vpdx" holds its row
counts only (no outcome or statistic is printed).

`--prior none` sets the SUT-R scenario switch `m17_prior_cell = "none"` (the NONE cell p0 on every bar, an ablation
switch for VALIDATION_PLAN §2 "prior with vs without ..."; the default "arch" is ARCH §8.2's cell).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import pickle
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (P5, REF):
    if p not in sys.path:
        sys.path.insert(0, p)

import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_hold as HX  # noqa: E402
import sutr_vpdx as VX  # noqa: E402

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


def _chunks(vals):
    """The values of one record field chunk by chunk: a StreamField's disk chunks, or a list as one chunk."""
    if hasattr(vals, "chunks"):
        yield from vals.chunks()
    else:
        yield vals


def digest_stream(out) -> str:
    """digest() computed one chunk at a time, never holding a whole field: json.dumps of a list is '[' + the items'
    encodings joined by ', ' + ']', so each chunk contributes json.dumps(chunk)[1:-1]. Equal to digest(out) bit for bit
    (tests/test_engine_plain.TestStreaming; NQ 1h and ES 5m full in README "Run instructions")."""
    h = hashlib.sha256()

    def field(vals):
        h.update(b"[")
        first = True
        for chunk in _chunks(vals):
            if not len(chunk):
                continue
            body = json.dumps([_enc(x) for x in chunk])[1:-1]
            h.update(((", " if not first else "") + body).encode())
            first = False
        h.update(b"]")

    for name in sorted(out["records"]):
        h.update(name.encode())
        field(out["records"][name])
    for title in sorted(out["plots"]):
        h.update(title.encode())
        field(out["plots"][title])
    h.update(json.dumps(out["alerts"], sort_keys=True, default=_enc).encode())
    h.update(json.dumps(out["drawings"], sort_keys=True, default=_enc).encode())
    return h.hexdigest()


STREAM_CHUNK = 4096        # values per field held in memory before a chunk is appended to the field's file
_UNSET = object()


class StreamField:
    """One record field written to disk in chunks: append() buffers, every STREAM_CHUNK values the buffer is pickled
    and appended to the field's file. Reads (iteration in bar order, chunks(), len(), [-1], [i]) go through the file
    then the open buffer, so a field is never held whole. Values are the engine's record values (int, float, str,
    None, tuples of those: immutable, so a chunk written early equals the value at the end of the run)."""

    __slots__ = ("path", "buf", "n", "last", "chunk")

    def __init__(self, path: str, chunk: int = STREAM_CHUNK, n: int = 0, last=_UNSET) -> None:
        self.path, self.buf, self.n, self.last, self.chunk = path, [], n, last, int(chunk)

    def append(self, v) -> None:
        self.buf.append(v)
        self.n += 1
        self.last = v
        if len(self.buf) >= self.chunk:
            self.flush()

    def flush(self) -> None:
        if self.buf:
            with open(self.path, "ab") as f:
                pickle.dump(self.buf, f, protocol=pickle.HIGHEST_PROTOCOL)
            self.buf = []

    def chunks(self):
        if os.path.exists(self.path):
            with open(self.path, "rb") as f:
                while True:
                    try:
                        yield pickle.load(f)
                    except EOFError:
                        break
        if self.buf:
            yield list(self.buf)

    def __iter__(self):
        for c in self.chunks():
            yield from c

    def __len__(self) -> int:
        return self.n

    def __getitem__(self, i):
        if isinstance(i, slice):
            return list(self)[i]
        if i < 0:
            i += self.n
        if not 0 <= i < self.n:
            raise IndexError(i)
        if i == self.n - 1 and self.last is not _UNSET:
            return self.last
        for k, v in enumerate(self):
            if k == i:
                return v
        raise IndexError(i)


def load(data: str, bars=None, skip=None, last=None, since=None):
    df = rc.load(data)
    if since:
        t0 = int(datetime.datetime.strptime(since, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)
        df = df[df["time"] >= t0]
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


class StreamEngine(OpsEngine):
    """OpsEngine whose per-bar record goes to disk (one StreamField per field in stream_dir) instead of lists; the
    engine's schedule and values are unchanged (only Engine.rec's containers differ). After run(), out["records"] and
    out["plots"] hold the StreamFields; finish() flushes them and writes manifest.json."""

    def __init__(self, ctx, stream_dir: str, chunk: int = STREAM_CHUNK, **kw):
        super().__init__(ctx, **kw)
        os.makedirs(stream_dir, exist_ok=True)
        self.stream_dir, self.chunk = stream_dir, int(chunk)
        self.rec = {}
        for k, f in enumerate(self.fields):
            path = os.path.join(stream_dir, f"{k:03d}_{f.name}.pkl")
            open(path, "wb").close()                  # a fresh file: chunks are appended
            self.rec[f.name] = StreamField(path, chunk)

    def finish(self) -> None:
        for sf in self.rec.values():
            sf.flush()
        man = {"fields": [{"name": n, "file": os.path.basename(sf.path), "n": sf.n} for n, sf in self.rec.items()],
               "plots": {f.title: f.name for f in self.fields if f.plot}, "chunk": self.chunk,
               "sutr_version": E.SUTR_VERSION}
        with open(os.path.join(self.stream_dir, "manifest.json"), "w") as f:
            json.dump(man, f, indent=1)


class VpdxOpsEngine(VX.VpdxMixin, OpsEngine):
    """OpsEngine plus the vpd exports (out["vpdx"]); records unchanged."""


class VpdxStreamEngine(VX.VpdxMixin, StreamEngine):
    """StreamEngine plus the vpd exports, streamed to vpdx_*.pkl in the same directory; finish() also writes
    vpdx.json (the export's meta and file list)."""

    def __init__(self, ctx, stream_dir: str, chunk: int = STREAM_CHUNK, **kw):
        os.makedirs(stream_dir, exist_ok=True)

        def make(name):
            path = os.path.join(stream_dir, f"vpdx_{name}.pkl")
            open(path, "wb").close()
            return StreamField(path, chunk)
        super().__init__(ctx, stream_dir, chunk, vpdx_make=make, **kw)

    def finish(self) -> None:
        super().finish()
        vx = self.vpdx
        for sf in list(vx.bars.values()) + list(vx.tables.values()):
            sf.flush()
        res = vx.finish(self.es)
        man = {"meta": VX.jsonable(res["meta"]), "chunk": self.chunk,
               "bars": {f: {"file": os.path.basename(sf.path), "n": sf.n} for f, sf in vx.bars.items()},
               "tables": {}}
        for name, t in res["tables"].items():
            rows = t["rows"]
            if hasattr(rows, "path"):
                man["tables"][name] = {"fields": t["fields"], "file": os.path.basename(rows.path), "n": rows.n}
            else:                                   # the R7 intrabars (a plain list, shipped data only)
                man["tables"][name] = {"fields": t["fields"], "rows": VX.jsonable(rows), "n": len(rows)}
        with open(os.path.join(self.stream_dir, "vpdx.json"), "w") as f:
            json.dump(man, f)


def write_stream_extras(stream_dir: str, out, df, later_start: int) -> None:
    """--stream-dir: the run's meta (the dump's meta keys + skip + m17_prior_cell) and its own OHLC (the loaded
    window's rows [later_start, later_start + n)), so a stream directory carries what a --dump file does."""
    import gzip
    keep = ("H", "mode", "inputs", "hc", "n", "tf", "symbol", "sutr_version", "firstTime", "dsCount")
    meta = {k: out["meta"][k] for k in keep if k in out["meta"]}
    meta["skip"] = int(later_start)
    vx = out.get("vpdx")
    if vx is not None:
        meta["m17_prior_cell"] = vx["meta"]["m17_prior_cell"]
    with open(os.path.join(stream_dir, "meta.json"), "w") as f:
        json.dump(VX.jsonable(meta), f, indent=1)
    n = int(out["meta"]["n"])
    s0 = int(later_start)
    cols = {"time": [int(x) for x in df["time"].iloc[s0:s0 + n]]}
    for c in ("open", "high", "low", "close", "volume"):
        if c in df:
            cols[c] = [float(x) for x in df[c].iloc[s0:s0 + n]]
    if cols["time"] and int(out["meta"]["firstTime"]) != cols["time"][0]:
        raise ValueError("stream OHLC: the run's first bar time is not the window's row --later-start")
    with gzip.open(os.path.join(stream_dir, "ohlc.json.gz"), "wt", encoding="utf-8") as f:
        json.dump(cols, f)


def read_stream_vpdx(stream_dir: str):
    """The vpd exports of a --stream-dir run (vpdx.json + vpdx_*.pkl) as plain lists, or None when absent."""
    p = os.path.join(stream_dir, "vpdx.json")
    if not os.path.isfile(p):
        return None
    with open(p) as f:
        man = json.load(f)
    bars = {k: list(StreamField(os.path.join(stream_dir, x["file"]), man["chunk"], n=int(x["n"])))
            for k, x in man["bars"].items()}
    tables = {}
    for k, x in man["tables"].items():
        rows = x["rows"] if "rows" in x else list(StreamField(os.path.join(stream_dir, x["file"]), man["chunk"],
                                                              n=int(x["n"])))
        tables[k] = {"fields": x["fields"], "rows": rows}
    return {"meta": man["meta"], "bars": bars, "tables": tables}


def read_stream(stream_dir: str) -> dict:
    """The records a --stream-dir run left: {name: StreamField} in record order (read-only use)."""
    with open(os.path.join(stream_dir, "manifest.json")) as f:
        man = json.load(f)
    out = {}
    for x in man["fields"]:
        out[x["name"]] = StreamField(os.path.join(stream_dir, x["file"]), man["chunk"], n=int(x["n"]))
    return out


def run_once(df, symbol: str, tf: str, inputs, scenario_extra, stream_dir=None, vpdx: bool = False):
    """One plain run. stream_dir: the records go to disk there (StreamEngine) instead of staying in memory.
    vpdx: also collect the vpd exports (sutr_vpdx; out["vpdx"]); the records are the same either way."""
    sc = {"symbol": symbol, "tf": tf}
    sc.update(scenario_extra)
    ctx = E.build_context(df, sc, True, inputs)
    if vpdx:
        eng = VpdxOpsEngine(ctx) if stream_dir is None else VpdxStreamEngine(ctx, stream_dir)
    else:
        eng = OpsEngine(ctx) if stream_dir is None else StreamEngine(ctx, stream_dir)
    t0 = time.time()
    out = eng.run()
    if stream_dir is not None:
        eng.finish()
    dt = time.time() - t0
    return out, eng, dt


def write_dump(out, df, later_start: int, path: str) -> dict:
    """The start-point checker's input for one run (tools/start_point_check.sutr_dump): `df` is the loaded window the
    run was made on and `later_start` the run's ECR-1 start row in it (0 = a full run), so a full-window dump and a
    later-start dump of the same window align on the window's row index (the checker's offset d = later_start).
    Single-run export only: comparing a full and a later run on real data is P6-S1 / VP-R3 (pre-registered)."""
    tools = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import start_point_check as SP           # noqa: E402  (lazy: only --dump needs the checker module)
    # additive: the checker's dump, plus the hold export under the contract's "t5 ..." titles (R-148; sutr_hold), and,
    # with the vpd exports, meta.m17_prior_cell and "vpdx"
    d = SP.sutr_dump(E.dump_records(out), int(later_start), None, candles=df)
    ticks = [v for v in out["records"]["mintick"] if v]
    if ticks and any(v is not None for v in out["records"]["hold"]):
        d["plots"] = HX.contract_plots(out, float(ticks[0]))
    if out.get("vpdx") is not None:
        ex = VX.dump_extras(out)
        d["meta"]["m17_prior_cell"] = ex["m17_prior_cell"]
        d["vpdx"] = ex["vpdx"]
    if path:
        import gzip
        op = gzip.open if path.endswith(".gz") else open
        with op(path, "wt", encoding="utf-8") as fh:
            json.dump(d, fh)
    return d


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
            "recordFields": len(rec), "plots": len(out["plots"]), "objectsNonMarker": objs,
            "digest": digest_stream(out) if isinstance(eng, StreamEngine) else digest(out),
            "skip": out["meta"].get("skip", 0), "r67": r67_summary(rec),
            "vpdx": dict(out["vpdx"]["meta"]["counts"]) if out.get("vpdx") is not None else None}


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
    ap.add_argument("--vpdx", default="auto", choices=("auto", "on", "off"),
                    help="the vpd exports (sutr_vpdx): auto = on with --dump or --stream-dir; records unchanged")
    ap.add_argument("--display", default=None)
    ap.add_argument("--input", action="append", default=[], help="extra input override name=value (repeatable)")
    ap.add_argument("--lower", action="append", default=[],
                    help="lower-TF data-lab file for the R7 session reader, TF=NAME (e.g. 5=NQ_5m; repeatable)")
    ap.add_argument("--twice", action="store_true", help="run twice and require identical digests")
    ap.add_argument("--json", default=None, help="write the summary as JSON here")
    ap.add_argument("--since", default=None, help="keep the rows from this UTC date on (YYYY-MM-DD)")
    ap.add_argument("--digest-only", action="store_true", dest="digest_only",
                    help="stream the records to a temporary directory (bounded memory), print the summary and the "
                         "digest, delete the files")
    ap.add_argument("--stream-dir", default=None, dest="stream_dir",
                    help="stream the records to this directory and keep them (manifest.json; read_stream(DIR))")
    ap.add_argument("--dump", default=None,
                    help="write the run as a start-point checker input (tools/start_point_check.sutr_dump: records, "
                         "meta with skip = --later-start or 0, the run's own OHLC; .gz compresses). Writes only: the "
                         "checker is never run here")
    a = ap.parse_args(argv)
    if a.dump and (a.digest_only or a.stream_dir):
        ap.error("--dump needs the records in memory (not with --digest-only / --stream-dir)")
    sym = a.symbol or a.data.split("_")[0]
    tf = next((TF_OF_SUFFIX[p] for p in reversed(a.data.split("_")) if p in TF_OF_SUFFIX), None)
    if tf is None:
        ap.error(f"no TF suffix ({', '.join(TF_OF_SUFFIX)}) in the data name {a.data}")
    df = load(a.data, a.bars, a.skip, a.last, a.since)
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
        f" later start {a.later_start}" if a.later_start else "") + (f" since {a.since}" if a.since else "")
    tmp = []

    def sdir(k):
        """The stream directory of run k (None: records in memory)."""
        if a.stream_dir:
            return a.stream_dir if k == 1 else a.stream_dir.rstrip("/") + f"_run{k}"
        if a.digest_only:
            d = tempfile.mkdtemp(prefix=f"sutr_stream{k}_")
            tmp.append(d)
            return d
        return None

    try:
        return _main_runs(a, df, sym, tf, inputs, extra, label, sdir)
    finally:
        for d in tmp:
            shutil.rmtree(d, ignore_errors=True)


def _main_runs(a, df, sym, tf, inputs, extra, label, sdir) -> int:
    vx = a.vpdx == "on" or (a.vpdx == "auto" and bool(a.dump or a.stream_dir))
    try:
        out, eng, dt = run_once(df, sym, tf, inputs, extra, sdir(1), vpdx=vx)
        if a.stream_dir and isinstance(eng, StreamEngine):
            write_stream_extras(eng.stream_dir, out, df, int(a.later_start or 0))
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        print(f"FAILED {label}: {type(e).__name__}: {e}")
        return 1
    s = summary(out, eng, dt)
    s["label"] = label
    if a.dump:
        write_dump(out, df, int(a.later_start or 0), a.dump)
        s["dump"] = a.dump
    s["records"] = "memory" if not isinstance(eng, StreamEngine) else (
        "stream (deleted)" if a.digest_only and not a.stream_dir else f"stream {eng.stream_dir}")
    del out, eng                                  # run 2 (--twice) starts from the same memory
    ok = not s["invNonZero"] and s["invHitsLast"] == 0
    aud = s["audit"] or {}
    bad_audit = {k: v for k, v in aud.items() if v and k not in ("pathChecked", "coneChecked", "anchorNotLastConfirmed")}
    ok = ok and not bad_audit
    if a.twice:
        out2, eng2, dt2 = run_once(df, sym, tf, inputs, extra, sdir(2), vpdx=vx)
        d2 = digest_stream(out2) if isinstance(eng2, StreamEngine) else digest(out2)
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
