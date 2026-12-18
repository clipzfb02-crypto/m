"""sutr_vpdx: the SUT-R record exports the Phase 6 VP-D analyser (phase6/vpd, gap G8) needs, as an ADDITIVE layer.

What it adds (one run; VALIDATION_PLAN §3.5 VP-D2, D3, D6, D7, D12 and §3.7 O5 / O6 CRPS; vpd/README.md "Fields SUT-R
does not emit"), read from the engine's own per-bar outputs and state AFTER each engine step, never written back:

    tables.probes    one row per M21 probe resolved or discarded at E2 (ARCH §10.2): resolve bar, issue bar0 and
                     time, side, bucket b, key (kind, keyTk, formT), level P, d, p_prior, p_disp, tercile g, session
                     bucket s, role, status (0 kept, 1 late, 2 HOLE), y (None unless kept), lag. Probes still pending
                     at the end of the run are counted in meta.probes.pendingAtEnd (censored, never a row).
    tables.life      one row per M06 lifecycle transition (DOL §5.4 per-object record, M06OutX.events): bar, kind,
                     keyTk, formT, side, obj (pool / park / watch), rule (L4 ... L11, Z3, Z4, Z4c, HOLE), from / to
                     state, label (LifeLabel), gap, k, j, pen, wasBest.
    tables.sessions  one row per session level M12 finalised (M12Out.levels; sessions and PD / PW / PM): bar, src,
                     window [startT, endT), high, low, exact (EXACT / APPROX).
    tables.ltf       the R7 intrabars M12 read (time, high, low at ltfTf), only when the run shipped lower-TF data.
    bars.*           per bar (None off engine bars): the first-touch inputs and triple of ARCH §8.5 / MATH F-34
                     (ftA = d(T+), ftB = d(T-), ftPxUp, ftPxDn, ftUp = Pi(a,b;H), ftDn = Pi(b,a;H), ftNeither,
                     ftPUp = P_up of races decided), computed on EVERY engine bar where both T+ and T- exist with
                     the Phase 5 reference ref_s10_prior.race_triple (M17 itself computes it on the last confirmed
                     bar only, in Detailed / Debug); and the M20 k = H ring push log (m20PushG, m20PushZ: the tercile
                     g_s and the value z pushed into R_{H,g} on that bar; None when nothing was pushed), from which
                     the k = H ring contents of every bar replay exactly (capacity meta.m20.W_g, FIFO).
    meta             m17_prior_cell (the scenario arm, "arch" by default), H, the M20 ring constants, the R7 coverage
                     of DEV-63 / R-112 (ltfMin, k = chart TF / ltfTf, r7From = the time of the first chart bar whose
                     R7 intrabar array is non-empty, None when none is; k = 1 means R7 unused), the code tables
                     (probe status, session sources and buckets, lifecycle zone kinds), the export's own counters.

Additivity (the task's hard rule): nothing here changes an engine value. The layer is an Engine subclass hook
(VpdxMixin) that calls the engine first and only reads `bo` / `es` afterwards; its output is a separate key
`out["vpdx"]`, never a `records` field, so `run_plain.digest()` (records, plots, alerts, drawings) is byte-identical
with and without it (tests/test_vpdx_export.py; README "vpd exports").

    out = run_with_export(candles, {"symbol": "BTC", "tf": "60"}, True, inputs={"horizon": "20"})
    out["vpdx"]["tables"]["probes"]["rows"][0]       # dict rows are built by rows_as_dicts()
"""
from __future__ import annotations

import math
import os
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P5 = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ref_s10_prior as S10  # noqa: E402
import sutr_calibration as C  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_lifecycle as L  # noqa: E402
import sutr_sessions as SS  # noqa: E402
import sutr_types as T  # noqa: E402

VPDX_VERSION = "1.0"

PROBE_FIELDS = ("bar", "bar0", "issueT", "side", "b", "kind", "keyTk", "formT", "P", "d", "pPrior", "pDisp", "g",
                "s", "role", "status", "y", "lag")
LIFE_FIELDS = ("bar", "kind", "keyTk", "formT", "side", "obj", "rule", "fromSt", "toSt", "label", "gap", "k", "j",
               "pen", "wasBest")
SESSION_FIELDS = ("bar", "src", "startT", "endT", "high", "low", "exact")
LTF_FIELDS = ("time", "high", "low")
BAR_FIELDS = ("ftA", "ftB", "ftPxUp", "ftPxDn", "ftUp", "ftDn", "ftNeither", "ftPUp", "m20PushG", "m20PushZ")
TABLES = {"probes": PROBE_FIELDS, "life": LIFE_FIELDS, "sessions": SESSION_FIELDS}

SESSION_SRC_NAMES = {T.SRC_ASIA: "Asia", T.SRC_LDN: "London", T.SRC_NYAM: "NY AM", T.SRC_NYPM: "NY PM",
                     T.SRC_PD: "PD", T.SRC_PW: "PW", T.SRC_PM: "PM"}
SESSION_BUCKET_NAMES = {T.SB_ASIA: "Asia", T.SB_LONDON: "London", T.SB_NY: "NY", T.SB_OTHER: "other"}
MAX_SESSION_TF_MIN = 420


def _num(x: Any) -> Any:
    """A JSON-safe scalar: NaN / inf -> None, numpy scalars -> Python, bool -> int."""
    if x is None:
        return None
    if isinstance(x, (bool, np.bool_)):
        return int(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        f = float(x)
        return f if math.isfinite(f) else None
    return x


def jsonable(x: Any) -> Any:
    """vpdx output -> plain JSON values (lists for tuples, None for NaN). StreamField-like objects become lists."""
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if hasattr(x, "chunks") and hasattr(x, "__iter__"):
        return [jsonable(v) for v in x]
    return _num(x)


def rows_as_dicts(table: Dict[str, Any]) -> List[Dict[str, Any]]:
    f = list(table["fields"])
    return [dict(zip(f, r)) for r in table["rows"]]


# =====================================================================================================================
# R7 coverage (ARCH §20.2 R-112; VALIDATION_PLAN DEV-63)
# =====================================================================================================================
def r7_coverage(ctx: Any) -> Dict[str, Any]:
    """ltfMin = gcd(session grid, chart minutes) (sutr_sessions.ltf_minutes, AI-M3), k = chart minutes / ltfMin,
    and r7From = the open time of the first chart bar holding at least one R7 intrabar (an intrabar whose open lies
    in [time, time + tf)); None when no chart bar holds one. k = 1: R7 is unused (every session level is final from
    the chart's own bars, EXACT by the grid). Charts above 7 h or below 1 minute carry no sessions here."""
    out: Dict[str, Any] = {"ltfMin": None, "k": None, "r7From": None, "r7Used": False, "intrabarsShipped": False,
                           "note": ""}
    if ctx.tfSec < 60 or ctx.tfSec % 60:
        out["note"] = "seconds chart: no session template (sutr_sessions._tf_min)"
        return out
    tf_min = ctx.tfSec // 60
    if tf_min > MAX_SESSION_TF_MIN:
        out["note"] = "chart above 7 h: no session instance (sutr_sessions AI-M2)"
        return out
    or15 = bool((getattr(ctx.inputs, "sources", None) or {}).get("or"))
    ltf = int(SS.ltf_minutes(tf_min, or15=or15))
    out.update(ltfMin=ltf, k=int(tf_min // ltf), r7Used=ltf != tf_min)
    if ltf == tf_min:
        out["note"] = "k = 1: R7 unused; session levels come from the chart bars (DEV-63: every bar counts)"
        return out
    ib = SS._intrabars(ctx, tf_min)           # read-only: ctx.lower caches its rows; nothing is written to ctx
    if ib is None or len(ib) == 0:
        out["note"] = "k > 1 and no lower-TF data shipped: every straddled session level is APPROX"
        return out
    out["intrabarsShipped"] = True
    it = np.asarray(ib["time"], dtype=np.int64)
    t = np.asarray(ctx.time, dtype=np.int64)
    j = np.searchsorted(it, t, side="left")
    has = (j < it.size) & (it[np.minimum(j, it.size - 1)] < t + int(ctx.tfMs))
    first = np.flatnonzero(has)
    out["r7From"] = int(t[first[0]]) if first.size else None
    out["_ltf"] = ib
    return out


# =====================================================================================================================
# The collector
# =====================================================================================================================
class VpdxCollector:
    """Reads one engine bar's outputs after the engine step. `make(name)` returns an appendable container for a bar
    field or a table (a list by default; run_plain's StreamField in stream mode)."""

    def __init__(self, ctx: Any, make: Optional[Callable[[str], Any]] = None) -> None:
        self.ctx = ctx
        mk = make or (lambda name: [])
        self.bars = {f: mk("bar_" + f) for f in BAR_FIELDS}
        self.tables = {name: mk("tab_" + name) for name in TABLES}
        self.cur: Dict[str, Any] = {}
        self.H = int(ctx.H)
        self.ringPrev = {g: (0, 0) for g in range(3)}
        self.cnt = {"engineBars": 0, "probeRows": 0, "lifeRows": 0, "sessionRows": 0, "ftBars": 0, "pushes": 0,
                    "pushMulti": 0, "probesIssued": 0, "m20Missing": 0}
        self.r7 = r7_coverage(ctx)

    # -- one engine bar -------------------------------------------------------------------------------------------
    def engine_bar(self, es: Any, bar: Any, bo: Any) -> None:
        self.cnt["engineBars"] += 1
        i = int(bar.i)
        cur: Dict[str, Any] = {}
        # M21: every probe resolved or discarded at this bar's E2, FIFO order
        r = getattr(bo, "m21r", None)
        for rec in (getattr(r, "records", None) or []):
            p = rec.probe
            k = tuple(p.key)
            self.tables["probes"].append((i, int(p.bar0), int(p.issueT), int(p.side), int(p.b), int(k[0]), int(k[1]),
                                          int(k[2]), _num(p.P), _num(p.d), _num(p.pPrior), _num(p.pDisp),
                                          None if p.g is None else int(p.g), int(p.s), int(p.role), int(rec.status),
                                          None if rec.y is None else int(rec.y), int(rec.lag)))
            self.cnt["probeRows"] += 1
        iss = getattr(bo, "m21i", None)
        if iss is not None:
            self.cnt["probesIssued"] += int(getattr(iss, "nIssued", 0) or 0)
        # M06: every per-object transition of this bar's E3
        m06 = getattr(bo, "m06", None)
        for e in (getattr(m06, "events", None) or []):
            k = tuple(e.key)
            self.tables["life"].append((i, int(getattr(e, "kind", k[0])), int(k[1]), int(k[2]), int(e.side),
                                        str(getattr(e, "obj", "pool")), str(getattr(e, "rule", "")), int(e.fromSt),
                                        int(e.toSt), int(e.label), int(bool(e.gap)),
                                        _num(getattr(e, "k", None)), _num(getattr(e, "j", None)),
                                        _num(getattr(e, "pen", None)), int(bool(e.wasBest))))
            self.cnt["lifeRows"] += 1
        # M12: session (and PD / PW / PM) levels final on this bar
        m12 = getattr(bo, "m12", None)
        for lv in (getattr(m12, "levels", None) or []):
            self.tables["sessions"].append((i, int(lv.src), int(lv.startT), int(lv.endT), _num(lv.high), _num(lv.low),
                                            int(bool(lv.exact))))
            self.cnt["sessionRows"] += 1
        # M17: the first-touch triple on every engine bar with both targets (ARCH §8.5; MATH F-34)
        m17 = getattr(bo, "m17", None)
        up = getattr(m17, "bestUp", None)
        dn = getattr(m17, "bestDn", None)
        if up is not None and dn is not None:
            a, b = float(up.dAtr), float(dn.dAtr)
            tri = S10.race_triple(a, b, self.H)
            cur.update(ftA=_num(a), ftB=_num(b), ftPxUp=_num(up.price), ftPxDn=_num(dn.price), ftUp=_num(tri["up"]),
                       ftDn=_num(tri["dn"]), ftNeither=_num(tri["neither"]), ftPUp=_num(tri["p_up_decided"]))
            self.cnt["ftBars"] += 1
        # M20: what this bar pushed into the k = H rings (FIFO of capacity W_g; replayed by the analyser)
        st = getattr(es, "m20", None)
        rings = getattr(st, "rings", None)
        if rings is None or getattr(bo, "m20", None) is None:
            self.cnt["m20Missing"] += 1
        else:
            pushed = []
            for g in range(3):
                q = rings.get((self.H, g))
                if q is None:
                    continue
                n0, h0 = self.ringPrev[g]
                n1, h1 = len(q.ring), int(q.head)
                vals = list(q.ring[n0:n1])
                if n1 == q.cap:
                    m = (h1 - h0) % q.cap if n0 == q.cap else h1
                    vals += [q.ring[(h0 + j) % q.cap] for j in range(m)]
                self.ringPrev[g] = (n1, h1)
                pushed += [(g, float(v)) for v in vals]
            if len(pushed) > 1:
                self.cnt["pushMulti"] += 1
            if pushed:
                self.cnt["pushes"] += len(pushed)
                g, z = pushed[-1]
                cur["m20PushG"], cur["m20PushZ"] = (g, z) if len(pushed) == 1 else (
                    tuple(p[0] for p in pushed), tuple(p[1] for p in pushed))
        self.cur = cur

    def bar_done(self) -> None:
        """Called once per bar after the engine's record: one value per bar field (None off engine bars)."""
        cur = self.cur
        for f in BAR_FIELDS:
            self.bars[f].append(cur.get(f))
        self.cur = {}

    # -- end of run -----------------------------------------------------------------------------------------------
    def finish(self, es: Any) -> Dict[str, Any]:
        ctx = self.ctx
        st21 = getattr(es, "m21", None)
        st20 = getattr(es, "m20", None)
        r7 = {k: v for k, v in self.r7.items() if not k.startswith("_")}
        tables = {name: {"fields": list(f), "rows": self.tables[name]} for name, f in TABLES.items()}
        ib = self.r7.get("_ltf")
        if ib is not None:
            tables["ltf"] = {"fields": list(LTF_FIELDS),
                             "rows": [(int(a), float(h), float(lo)) for a, h, lo in
                                      zip(ib["time"], ib["high"], ib["low"])]}
        meta = {
            "version": VPDX_VERSION, "sutr_version": E.SUTR_VERSION,
            "m17_prior_cell": str((ctx.scenario or {}).get("m17_prior_cell", "arch")),
            "levelLearner": getattr(ctx.inputs, "levelLearner", None), "H": self.H, "tfSec": int(ctx.tfSec),
            "m20": {"W_g": int(getattr(st20, "W_g", 0) or 0), "anchors": list(getattr(st20, "anchors", ()) or ()),
                    "S": int(getattr(st20, "S", 1) or 1), "ring": "k = H, per tercile g_s of the origin (ARCH §9.2)"},
            "probes": {"S_p": int(ctx.hc.S_p), "pendingAtEnd": len(getattr(st21, "pending", ()) or ()),
                       "issued": int(self.cnt["probesIssued"]),
                       "status": {str(C.STATUS_KEPT): "kept", str(C.STATUS_LATE): "late > 400", str(C.STATUS_HOLE):
                                  "HOLE in the window"},
                       "sessionBuckets": {str(k): v for k, v in SESSION_BUCKET_NAMES.items()},
                       "bucketEdges": list(T.BUCKET_EDGES) if hasattr(T, "BUCKET_EDGES") else None},
            "life": {"zoneKinds": sorted(int(x) for x in L.LIFE_ZONE_KINDS),
                     "states": {str(int(s)): s.name for s in T.LiqState},
                     "labels": {str(int(s)): s.name for s in T.LifeLabel}},
            "sessions": dict(r7, srcNames={str(k): v for k, v in SESSION_SRC_NAMES.items()},
                             sessionSrcs=[T.SRC_ASIA, T.SRC_LDN, T.SRC_NYAM, T.SRC_NYPM],
                             tfMin=int(ctx.tfSec // 60) if ctx.tfSec >= 60 else None),
            "firstTouch": {"sigma1": S10.SIGMA1, "formula": "ref_s10_prior.race_triple (MATH F-34, RT_math M-23)"},
            "counts": dict(self.cnt),
        }
        return {"meta": meta, "bars": self.bars, "tables": tables}


class VpdxMixin:
    """Mixed in front of sutr_engine.Engine (or run_plain's OpsEngine / StreamEngine): the engine runs first, the
    collector reads afterwards. `vpdx_make` is the container factory (StreamField in stream mode)."""

    def __init__(self, *a: Any, vpdx_make: Optional[Callable[[str], Any]] = None, **kw: Any) -> None:
        super().__init__(*a, **kw)
        self.vpdx = VpdxCollector(self.ctx, vpdx_make)

    def _engine_bar(self, bar: Any, bo: Any) -> None:
        super()._engine_bar(bar, bo)
        self.vpdx.engine_bar(self.es, bar, bo)

    def _record(self, bar: Any, bo: Any, ran: bool) -> None:
        super()._record(bar, bo, ran)
        self.vpdx.bar_done()

    def run(self) -> Dict[str, Any]:
        out = super().run()
        out["vpdx"] = self.vpdx.finish(self.es)
        return out


class VpdxEngine(VpdxMixin, E.Engine):
    pass


def run_with_export(candles: Any, scenario: Optional[Dict[str, Any]] = None, confirmed: Any = True, *,
                    inputs: Any = None, skip: Optional[int] = None) -> Dict[str, Any]:
    """sutr_engine.run() plus out["vpdx"]; records, plots, alerts and drawings are the plain run's."""
    ov = dict((scenario or {}).get("inputs") or {})
    if isinstance(inputs, dict):
        ov.update(inputs)
    inp = inputs if isinstance(inputs, T.Inputs) else (ov or None)
    ctx = E.build_context(candles, scenario, confirmed, inp, E.Registry(None, None), skip=skip)
    return VpdxEngine(ctx).run()


def dump_extras(out: Dict[str, Any]) -> Dict[str, Any]:
    """What a dump file adds for vpd: {'vpdx': ...} as plain JSON values, and the meta key m17_prior_cell."""
    vx = out.get("vpdx")
    if vx is None:
        return {}
    return {"vpdx": jsonable(vx), "m17_prior_cell": vx["meta"]["m17_prior_cell"]}


__all__ = ["VPDX_VERSION", "PROBE_FIELDS", "LIFE_FIELDS", "SESSION_FIELDS", "BAR_FIELDS", "TABLES", "VpdxCollector",
           "VpdxMixin", "VpdxEngine", "run_with_export", "r7_coverage", "jsonable", "rows_as_dicts", "dump_extras"]
