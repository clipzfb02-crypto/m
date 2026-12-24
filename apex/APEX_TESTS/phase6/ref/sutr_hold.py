"""sutr_hold: the ARCH §20.2 R-148 / R-150 export of SUT-R's shown-target hold (record and file format only).

The hold itself (R-142 ... R-146) is sutr_ranking._hold. This file turns its per-bar output into
  1. FIELDS: the scalar plots, under the titles probes/S20_t5_probe.pine and contracts/apex.json fix ("t5 czSide",
     "t5 hCh", ...), appended to sutr_engine.RECORD_FIELDS;
  2. `hold` (record-only): one compact tuple per engine bar (SNAP_FIELDS) with everything else R-148, R-150 and
     VALIDATION_PLAN DEV-75 / DEV-76 ask for: the previous shown target, the flagged key, F-30b's c per side, c_sigma
     per side, and, only while T of a side carries dolHit, that side's 10 nearest eligible objects and their number;
  3. h_plots(out, candles) / write_run_json(...): the "h ..." columns and the RUN.json layout of
     probes/S17_hold_probe.pine and phase5/tools/dol_hold_eval.py, so replay (i) runs on SUT-R's own fields:
         $PY -I apex/APEX_TESTS/phase6/ref/tests/hold_proof.py ...
  4. contract_plots(out): the packed-key and near-set titles tools/hold_replay.py needs ("t5 Tu hid", "t5 nkU0", ...);
     tests/run_plain.py --dump adds them, so P6-S1's hold phase class (R-148) can read a SUT-R run.
No title is SUT-R's invention. "hid" is the contract's packed key, (keyTk * 16 + kind) * 4e7 + floor(formT / 60000), and
"nq" the key-free identity ((src * 16 + kind) * 64 + st) * 1e9 + round(P / tick), as tools/hold_replay.py and the S20
probe's header define them. ARCH does not (R-50: no hash), so the exact triples are exported beside them.
"""
from __future__ import annotations

import json
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

NaN = float("nan")
#: `hold` tuple layout. Keys are (kind, keyTk, formT) or None; *D = raw d, *P = pPrior on this bar.
SNAP_FIELDS = ("pvKey", "pvLive", "pvD", "pvP", "hitKey", "hitN", "chgN", "nEng",
               "cP", "cM", "tU", "tD", "cU", "cD", "nU", "nD", "sU", "sD", "c9raw", "c9fire", "out", "topBot")
C9_TITLE = "APEX DOL target reached"
N_SLOTS = 10


def _h(o: Any) -> Any:
    return getattr(o.m17, "hold", None)


def _t(attr: str) -> Any:
    def g(c: Any, e: Any, b: Any, o: Any) -> Any:
        h = _h(o)
        x = None if h is None else h.target
        return NaN if x is None else getattr(x, attr)
    return g


def pack_key(key: Any) -> Any:
    """The contract's `hid` of a key (kind, keyTk, formT); na for None."""
    return NaN if key is None else (int(key[1]) * 16 + int(key[0])) * 40_000_000 + int(key[2]) // 60_000


def near_keys(c: Any, e: Any, b: Any, o: Any) -> Any:
    nk = getattr(o.m17, "nearKey", None)
    return None if nk is None else (nk[1], nk[-1])


def _ce(c: Any, e: Any, b: Any, o: Any) -> float:
    h = _h(o)
    return NaN if h is None or h.target is None else (float(h.target.oTop) + float(h.target.oBot)) / 2.0


def _s(attr: str, none: Any = NaN) -> Any:
    def g(c: Any, e: Any, b: Any, o: Any) -> Any:
        h = _h(o)
        v = None if h is None else getattr(h, attr)
        return none if v is None else v
    return g


def _riv(j: int) -> Any:
    def g(c: Any, e: Any, b: Any, o: Any) -> Any:
        h = _h(o)
        return NaN if h is None or h.rival is None else h.rival.key()[j]
    return g


def _riv_side(c: Any, e: Any, b: Any, o: Any) -> int:
    h = _h(o)
    return 0 if h is None or h.rival is None else int(h.rival.side)


def _cand(side: int, attr: str) -> Any:
    def g(c: Any, e: Any, b: Any, o: Any) -> Any:
        h = _h(o)
        x = None if h is None else h.cand[side]
        return NaN if x is None else float(getattr(x, attr))
    return g


def _t_hid(c: Any, e: Any, b: Any, o: Any) -> Any:
    h = _h(o)
    return NaN if h is None or h.target is None else pack_key(h.target.key())


def _pv_hid(c: Any, e: Any, b: Any, o: Any) -> Any:
    h = _h(o)
    return NaN if h is None else pack_key(h.prevKey)


def _c_hid(side: int) -> Any:
    def g(c: Any, e: Any, b: Any, o: Any) -> Any:
        h = _h(o)
        x = None if h is None else h.cand[side]
        return NaN if x is None else pack_key(x.key())
    return g


#: (record name, shared title, getter, default). All are read at E10 and kept on non-engine bars (PERSIST).
FIELDS: Tuple[Tuple[str, str, Any, Any], ...] = (
    ("czSide", "t5 czSide", _s("side", 0), 0),
    ("hCh", "t5 hCh", _s("hCh", 0), 0),
    ("dolWhy", "t5 dolWhy", _s("why", 0), 0),
    ("dolTHid", "t5 T hid", _t_hid, NaN),
    ("dolTKeyTk", "t5 T keyTk", _t("keyTk"), NaN),
    ("dolTKind", "t5 T kind", _t("kind"), NaN),
    ("dolTFormT", "t5 T formT", _t("formT"), NaN),
    ("dolTSrc", "t5 T src", _t("src"), NaN),
    ("dolTSide", "t5 T side", _t("side"), NaN),
    ("dolTSt", "t5 T st", _t("st"), NaN),
    ("dolTPrice", "t5 T price", _t("price"), NaN),
    ("dolTCe", "t5 T ce", _ce, NaN),
    ("dolTPPrior", "t5 T pPrior", _t("pPrior"), NaN),
    ("dolTDAtr", "t5 T dAtr", _t("dAtr"), NaN),
    ("rivSide", "t5 rivSide", _riv_side, 0),
    ("rivKeyTk", "t5 riv keyTk", _riv(1), NaN),
    ("rivKind", "t5 riv kind", _riv(0), NaN),
    ("rivFormT", "t5 riv formT", _riv(2), NaN),
    ("rivP", "t5 rivP", _s("rivalP"), NaN),
    ("hStartB", "t5 hStartB", _s("startB"), NaN),
    ("dolP1", "t5 dolP1", _s("dolP1"), NaN),
    ("dolPvHid", "t5 Pv hid", _pv_hid, NaN),
    ("dolPvPPrior", "t5 Pv pPrior", _s("prevP"), NaN),
    ("dolPvDAtr", "t5 Pv dAtr", _s("prevD"), NaN),
    ("cPHid", "t5 cP hid", _c_hid(1), NaN),
    ("cPPPrior", "t5 cP pPrior", _cand(1, "pPrior"), NaN),
    ("cPDAtr", "t5 cP dAtr", _cand(1, "dAtr"), NaN),
    ("cMHid", "t5 cM hid", _c_hid(-1), NaN),
    ("cMPPrior", "t5 cM pPrior", _cand(-1, "pPrior"), NaN),
    ("cMDAtr", "t5 cM dAtr", _cand(-1, "dAtr"), NaN),
)


def _kdp(x: Any) -> Optional[Tuple[Any, ...]]:
    return None if x is None else (x.key(), float(x.dAtr), float(x.pPrior), float(x.top), float(x.bottom))


def snapshot(ctx: Any, es: Any, bar: Any, bo: Any) -> Optional[Tuple[Any, ...]]:
    """The `hold` tuple of an engine bar (SNAP_FIELDS), read after E16; None under "m17_hold" = "r19"."""
    h = _h(bo)
    if h is None:
        return None
    m24, m25 = bo.m24, es.m25
    st = es.m17
    c9 = 0 if m24 is None else (int(m24.classMask) >> 8) & 1
    out = 0
    oc = getattr(m25, "outcome", None)
    if oc is not None and int(oc["why"]) != 1 and m25.nEng - int(oc["n"]) < 3:
        out = 1
    t = h.target
    return (h.prevKey, int(h.prevLive), h.prevD, h.prevP, h.hitKey, h.hitN, h.chgN, st.engineBars,
            _kdp(h.cand[1]), _kdp(h.cand[-1]), _kdp(bo.m17.bestUp), _kdp(bo.m17.bestDn),
            _kdp(h.rank1[1]), _kdp(h.rank1[-1]), h.eligN[1], h.eligN[-1], h.elig[1], h.elig[-1],
            int(h.reached), c9, out, None if t is None else (float(t.top), float(t.bottom)))


# =====================================================================================================================
# The "h ..." columns of probes/S17_hold_probe.pine and the RUN.json that dol_hold_eval.py reads
# =====================================================================================================================
def _n(v: Any) -> Optional[Any]:
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else v


def h_plots(out: Dict[str, Any], high: Sequence[float], low: Sequence[float], mintick: float) -> Dict[str, List[Any]]:
    """The probe's columns from a run's records (sutr_engine.run output) and the chart's own high / low. Non-engine
    bars hold the last engine bar's values ("h engine" = 0 there; no reader uses them)."""
    r = out["records"]
    n = len(r["engine"])
    if not any(s is not None for s in r["hold"]):
        raise ValueError("this run has no R-142 hold export (scenario 'm17_hold' = 'r19'?)")
    p: Dict[str, List[Any]] = {}
    same = {"h engine": "engine", "h side": "czSide", "h T keyTk": "dolTKeyTk", "h T kind": "dolTKind",
            "h T formT": "dolTFormT", "h T src": "dolTSrc", "h T st": "dolTSt", "h T price": "dolTPrice",
            "h T dAtr": "dolTDAtr", "h T pPrior": "dolTPPrior", "h dolP1": "dolP1", "h hCh": "hCh",
            "h dolWhy": "dolWhy", "h hStartB": "hStartB", "h riv side": "rivSide", "h riv keyTk": "rivKeyTk",
            "h riv kind": "rivKind", "h riv formT": "rivFormT", "h riv pPrior": "rivP", "h cell": "priorCell",
            "h lvr": "lvr", "h H": "hH"}
    for title, name in same.items():
        p[title] = [_n(v) for v in r[name]]
    p["h bix"] = list(range(n))
    p["h high"] = [_n(float(v)) for v in high]
    p["h low"] = [_n(float(v)) for v in low]
    p["h mintick"] = [float(mintick)] * n
    ix = {f: k for k, f in enumerate(SNAP_FIELDS)}
    snaps = list(r["hold"])

    def col(fn: Any) -> List[Any]:
        return [None if s is None else _n(fn(s)) for s in snaps]

    def put_key(pre: str, fn: Any) -> None:
        for j, f in ((1, "keyTk"), (0, "kind"), (2, "formT")):
            p[f"{pre} {f}"] = col(lambda s, j=j: None if fn(s) is None else fn(s)[j])

    p["h nEng"] = col(lambda s: s[ix["nEng"]])
    p["h chgN"] = col(lambda s: s[ix["chgN"]])
    p["h Pv live"] = col(lambda s: None if s[ix["pvKey"]] is None else s[ix["pvLive"]])
    p["h Pv dAtr"] = col(lambda s: s[ix["pvD"]])
    put_key("h hit", lambda s: s[ix["hitKey"]])
    p["h hitN"] = col(lambda s: s[ix["hitN"]])
    p["h c9raw"] = col(lambda s: s[ix["c9raw"]])
    p["h c9fire"] = col(lambda s: s[ix["c9fire"]])
    p["h out"] = col(lambda s: s[ix["out"]])
    for k, f in enumerate(("top", "bottom")):
        p[f"h T {f}"] = col(lambda s, k=k: None if s[ix["topBot"]] is None else s[ix["topBot"]][k])
    for pre, f, full in (("h cP", "cP", 0), ("h cM", "cM", 0), ("h Tu", "tU", 1), ("h Td", "tD", 1), ("h Cu", "cU", 2),
                         ("h Cd", "cD", 2)):
        j = ix[f]
        put_key(pre, lambda s, j=j: None if s[j] is None else s[j][0])
        for k, nm in ((1, "dAtr"),) + (((2, "pPrior"),) if full < 2 else ()) + (((3, "top"), (4, "bottom"))
                                                                              if full == 1 else ()):
            p[f"{pre} {nm}"] = col(lambda s, j=j, k=k: None if s[j] is None else s[j][k])
    for sd in ("U", "D"):
        p[f"h n{sd}"] = col(lambda s, j=ix["n" + sd]: s[j])
        j = ix["s" + sd]
        for q in range(N_SLOTS):
            put_key(f"h s{sd}{q}", lambda s, j=j, q=q: s[j][q][0] if len(s[j]) > q else None)
            p[f"h s{sd}{q} dAtr"] = col(lambda s, j=j, q=q: s[j][q][1] if len(s[j]) > q else None)
    return p


def write_run_json(path: str, out: Dict[str, Any], times: Sequence[int], high: Sequence[float], low: Sequence[float],
                   mintick: float) -> None:
    """RUN.json for phase5/tools/dol_hold_eval.py: meta, times, the "h ..." plots and class 9's alertconditions."""
    al = [{"type": a["type"], "title": a.get("title"), "bar_index": int(a["bar"])} for a in out["alerts"]
          if a["type"] == "alertcondition"]
    keep = {k: out["meta"][k] for k in ("sutr_version", "symbol", "tf", "mode", "H", "n", "engineBars")}
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"meta": dict(keep, source="SUT-R (sutr_hold.write_run_json)"), "times": [int(t) for t in times],
                   "plots": h_plots(out, high, low, mintick), "alerts": al}, f)


NEAR_K = 32                                  # R-93's near-set slots; a larger set is an overflow (its slots stay na)


def contract_plots(out: Dict[str, Any], mintick: float) -> Dict[str, List[Any]]:
    """Every "t5 ..." title of the run's own plots plus the titles that are kept as record tuples: T+ / T- / c+ / c- as
    hid, and the near sets with keys (t5 nsUp / nsDn, nqU<k> / nkU<k> / nqD<k> / nkD<k>)."""
    r = out["records"]
    p = {t: [_n(v) for v in vs] for t, vs in out["plots"].items() if t.startswith("t5 ")}
    for t, f in (("t5 Tu hid", "r67TUp"), ("t5 Td hid", "r67TDn"), ("t5 Cu hid", "r67CUp"), ("t5 Cd hid", "r67CDn")):
        p[t] = [None if v is None else pack_key(v[:3]) for v in r[f]]
    near = list(r["holdNear"])
    for j, (s, ns) in enumerate((("U", "t5 nsUp"), ("D", "t5 nsDn"))):
        p[ns] = [0 if v is None else len(v[j]) for v in near]
        for k in range(NEAR_K):
            q: List[Any] = []
            h: List[Any] = []
            for v in near:
                m = v[j][k] if v is not None and k < len(v[j]) <= NEAR_K else None
                q.append(None if m is None else ((m[0][0] * 16 + m[0][1]) * 64 + m[0][2]) * 1_000_000_000
                         + int(math.floor(m[0][3] / mintick + 0.5)))
                h.append(None if m is None else pack_key(m[1]))
            p[f"t5 nq{s}{k}"], p[f"t5 nk{s}{k}"] = q, h
    return p


__all__ = ["FIELDS", "SNAP_FIELDS", "snapshot", "near_keys", "pack_key", "contract_plots", "h_plots", "write_run_json"]
