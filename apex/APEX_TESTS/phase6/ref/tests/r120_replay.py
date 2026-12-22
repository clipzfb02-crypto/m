#!/usr/bin/env python3
"""r120_replay: the R-120 / VALIDATION_PLAN DEV-65 replay of the EURUSD 1h later-start pairs on SUT-R, with M04/M05
decision records, and the planted controls PC-EU1 / PC-EU2 (Phase 6 readiness gap G11).

ARCH §20.2 R-120: "Before any binding P6-S1 run, SUT-R replays the EURUSD 1h +1,000 and +2,000 pairs with M04/M05
decision records, and the architect rules between a defect fix and a new cause. Until then R-67's causes W, P, U and S
stand as written. 'Indirect P' is not a cause, so such bars stay unattributed and fail closed. Both cases become
planted controls." DEV-65 names the pairs, the bars and the controls (`r120_controls.json`).

What one replay does (`replay` + `analyse`; the `run` command on the data-lab pairs):
  1. two SUT-R runs on the same candles, the full run and ECR-1's later start (`sutr_engine.run(..., skip=s)`), both
     under the R-19 side hold unless the scenario names `m17_hold` (the hold DEV-65's bars were read on), and each
     under a `DecisionRecorder`: every M04 `insert_point` outcome (create / merge / refused, with the entrant), every
     M04 merge-at-creation (entrant, the target before and after: price, display source, effectual, outer print), the
     M07 void-merge updates M04 applies, and M05 region membership on chosen bars. The recorder only wraps the
     provider functions and calls them unchanged (a test proves the run output is byte-identical with and without it);
  2. `tools/start_point_check.check` on the pair (rule dev56), every disagreement listed with its cause;
  3. the R-120 readings, written for the architect's ruling (none of them attributes anything; R-67 is unchanged):
       a. identities formed at or after T0 whose price set differs between the runs (RA5 (b)'s reading), by the M04
          key (kind, keyTk, formT) and by RA5's (src, kind, formT);
       b. asymmetric decisions: one entrant (kind, formT, src, price, bar time) on a bar t >= T0 whose M04 outcome
          differs between the runs, with the pre-start partner (an object with wS < T0) named from the record;
       c. each unattributed target / "DOL side" bar classified as an indirect-P candidate (an asymmetric decision
          with a pre-start partner touches one of its selection inputs on j or j - 1), an indirect-P candidate
          without a partner record, a carry-over candidate (targets agree on j, both runs' R-19 hold step from their
          own state on j - 1 reproduces their DOL side), or unexplained;
  4. the controls (`evaluate_control`): per named bar "agree", "unattributed" or "attributed:<cause>"; BEHAVES,
     MISBEHAVES or NOT EXERCISED; anything but BEHAVES blocks the P6-S1 verdict (DEV-65, DEV-50, DEV-52);
  5. DEV-65's precondition (`dev65_precondition`): MET only with both replays made and a ruling under which both
     controls BEHAVE.

DATA. The pairs are VP D6 files (EURUSD_1H_1h, EURUSD_15M_1h). Comparing a full and a later-start SUT-R run on real
data is P6-S1 / VP-R3 work (tools/README.md, ref/README.md), so `run` refuses without `--phase6`, and Phase 6
preparation never passes it. The unit tests (`r120_test_replay.py`) use synthetic bars only.

    PY=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/apexvenv/bin/python
    $PY -I apex/APEX_TESTS/phase6/ref/tests/r120_replay.py plan
    $PY -I apex/APEX_TESTS/phase6/ref/tests/r120_replay.py run --pair PC-EU1 --pair PC-EU2 --out DIR --phase6
    $PY -I apex/APEX_TESTS/phase6/ref/tests/r120_replay.py evaluate DIR/r120_PC-EU1.json [--spec RULED.json]
    $PY -I apex/APEX_TESTS/phase6/ref/tests/r120_replay.py precondition DIR [--spec RULED.json]

Exit codes: 0 = done (run / evaluate: every control BEHAVES; precondition: MET), 1 = a control blocks / not met,
2 = input error or refused.
"""
from __future__ import annotations

import argparse
import bisect
import copy
import gzip
import inspect
import json
import math
import os
import sys
import time
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
TOOLS = os.path.normpath(os.path.join(REF, "..", "tools"))
for _p in (P5, REF, TOOLS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import sutr_engine as E  # noqa: E402
import sutr_liquidity as L  # noqa: E402
import start_point_check as SP  # noqa: E402

TOOL_VERSION = "1.0"
CONTROLS_JSON = os.path.join(HERE, "r120_controls.json")
PLAN_DATA_DIR = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "data"))
M05_MARGIN = 30                    # M05 regions are recorded on named control bars +- this many bars
SEL = ("T", "C", "K")              # R-93 selection inputs: target, nearest in-band candidate, challenger
SIDE_SUFFIX = {1: "Up", -1: "Dn"}
TGT = {1: "tgtUp", -1: "tgtDn"}
FIELD_SIDE = {"tgtUp": 1, "tgtDn": -1}
POINT_KINDS = frozenset(L.MERGE_CLASS)          # the point levels that merge at creation (DOL §3.3)
VERDICTS = ("BEHAVES", "MISBEHAVES", "NOT EXERCISED")


class InputError(ValueError):
    """Bad arguments or inputs (exit 2)."""


# =====================================================================================================================
# 1. M04 / M05 decision records (a read-only wrapper around the provider functions)
# =====================================================================================================================
def _obj(j: Any) -> Dict[str, Any]:
    """The identity and state of one pool object: the M04 key (kind, keyTk, formT), the R-93 window start wS, the
    price as held, the display source and the lifecycle state."""
    ws = getattr(j, "wS", None)
    return {"kind": int(j.kind), "keyTk": int(j.keyTk), "formT": int(j.formT),
            "wS": None if ws is None else int(ws), "price": float(j.price), "src": int(j.src),
            "side": int(j.side), "st": int(j.st)}


def _sig(e: Mapping[str, Any]) -> Tuple[int, int, int, float, int]:
    """An entrant's signature across runs: (kind, formT, src, price, bar time). The key ticks are left out (a later
    start never changes a price's ticks, but a re-entry passes its stored key)."""
    return int(e["kind"]), int(e["formT"]), int(e["src"]), float(e["price"]), int(e["time"])


class DecisionRecorder:
    """Context manager that records SUT-R's M04 / M05 decisions during one run.

    Wraps `sutr_liquidity._Bar04.insert_point` and `_Bar04.merge_into` (M04 merge-or-create, DOL §3.3), and
    `sutr_liquidity.step_m04` / `step_m05` (the M07 void-merge updates M04 applies; M05 region membership). Each
    wrapper calls the original with the same arguments and returns its result; the records go to `self.log` and
    `self.regions` only. `m05_bars`: the run's bar indices on which M05 groups with >= 2 members are kept (None: none;
    M05 sets reason-code bits only in SUT-R, notes/r120.md R120-4).

    Rows of `self.log` (bar = the run's bar index, time = its open time, ms):
      {"op": "create", "bar", "time", "entrant", "obj"}            an object entered lqPool under the entrant's key
      {"op": "merge", "bar", "time", "entrant", "target", "after", "effectual", "outer"}
                                                                  the entrant merged into `target` (fields before);
                                                                  effectual = M04Out.merged grew (R-4)
      {"op": "refused", "bar", "time", "entrant", "why"}           "key live" or "no room" (R-L13)
      {"op": "void", "bar", "time", "key", "before", "after"}      an M07 void-merge update of a pool / park zone
    An entrant is {"kind", "side", "src", "price", "formT", "keyTk", "wS", "reentry", "time"}."""

    def __init__(self, m05_bars: Optional[Iterable[int]] = None) -> None:
        self.log: List[Dict[str, Any]] = []
        self.regions: Dict[int, List[Dict[str, Any]]] = {}
        self.m05_bars: Optional[Set[int]] = None if m05_bars is None else {int(b) for b in m05_bars}
        self._orig: Optional[Tuple[Any, Any, Any, Any]] = None

    def __enter__(self) -> "DecisionRecorder":
        if self._orig is not None:
            raise RuntimeError("DecisionRecorder is not re-entrant")
        o_ins, o_mrg, o_s04, o_s05 = L._Bar04.insert_point, L._Bar04.merge_into, L.step_m04, L.step_m05
        self._orig = (o_ins, o_mrg, o_s04, o_s05)
        rec = self

        def insert_point(b: Any, *a: Any, **kw: Any) -> Any:
            mt = b.mt
            price = float(kw["price"])
            ktk = L.key_tk(price, mt) if kw.get("key_ticks") is None else int(kw["key_ticks"])
            t_ms = int(b.ctx.time[b.t])
            ent = {"kind": int(kw["kind"]), "side": int(kw["side"]), "src": int(kw["src"]), "price": price,
                   "formT": int(kw["form_t"]), "keyTk": ktk, "wS": kw.get("w_s"),
                   "reentry": bool(kw.get("reentry", False)), "time": t_ms}
            key = (ent["kind"], ktk, ent["formT"])
            live = key in b.keys_live()
            prev = getattr(b, "_r120_ent", None)
            b._r120_ent = ent
            try:
                res = o_ins(b, *a, **kw)
            finally:
                b._r120_ent = prev
            if res is None:
                rec.log.append({"op": "refused", "bar": int(b.t), "time": t_ms, "entrant": ent,
                                "why": "key live" if live else "no room"})
            elif res.key() == key:
                rec.log.append({"op": "create", "bar": int(b.t), "time": t_ms, "entrant": ent, "obj": _obj(res)})
            return res

        def merge_into(b: Any, j: Any, price: float, src: int, anchor_bar: int, count_eq: bool,
                       rc_extra: int) -> Any:
            before = _obj(j)
            n = len(b.out.merged)
            res = o_mrg(b, j, price, src, anchor_bar, count_eq, rc_extra)
            after = _obj(j)
            ent = getattr(b, "_r120_ent", None)
            t_ms = int(b.ctx.time[b.t])
            if ent is None:          # not reached through insert_point (no such call site today)
                ent = {"kind": None, "side": int(j.side), "src": int(src), "price": float(price), "formT": None,
                       "keyTk": None, "wS": None, "reentry": False, "time": t_ms}
            rec.log.append({"op": "merge", "bar": int(b.t), "time": t_ms, "entrant": ent, "target": before,
                            "after": {"price": after["price"], "src": after["src"]},
                            "effectual": len(b.out.merged) > n, "outer": after["price"] != before["price"]})
            return res

        def step_m04(ctx: Any, es: Any, bar: Any, bo: Any) -> Any:
            vm = list(getattr(bo.m07, "voidMerged", ()) or ()) if bo.m07 is not None else []
            before = {}
            if vm and es.m04 is not None:
                coll = list(es.m04.lqPool) + list(es.m04.imPark)
                for key, *_ in vm:
                    z = next((x for x in coll if x.key() == key), None)
                    if z is not None:
                        before[key] = _obj(z)
            out = o_s04(ctx, es, bar, bo)
            if before:
                coll = list(es.m04.lqPool) + list(es.m04.imPark)
                for key, b0 in before.items():
                    z = next((x for x in coll if x.key() == key), None)
                    rec.log.append({"op": "void", "bar": int(bar.i), "time": int(ctx.time[bar.i]),
                                    "key": [int(k) for k in key], "before": b0,
                                    "after": None if z is None else _obj(z)})
            return out

        def step_m05(ctx: Any, es: Any, bar: Any, bo: Any) -> Any:
            out = o_s05(ctx, es, bar, bo)
            if rec.m05_bars is not None and int(bar.i) in rec.m05_bars and es.m04 is not None:
                groups: Dict[int, List[Dict[str, Any]]] = {}
                for x in es.m04.lqPool:
                    rid = getattr(x, "regionId", -1)
                    if rid is not None and rid >= 0:
                        groups.setdefault(int(rid), []).append(_obj(x))
                rec.regions[int(bar.i)] = [{"region": rid, "members": m} for rid, m in sorted(groups.items())
                                           if len(m) >= 2]
            return out

        L._Bar04.insert_point = insert_point
        L._Bar04.merge_into = merge_into
        L.step_m04 = step_m04
        L.step_m05 = step_m05
        return self

    def __exit__(self, *exc: Any) -> None:
        o_ins, o_mrg, o_s04, o_s05 = self._orig
        L._Bar04.insert_point, L._Bar04.merge_into, L.step_m04, L.step_m05 = o_ins, o_mrg, o_s04, o_s05
        self._orig = None

    def export(self) -> Dict[str, Any]:
        return {"log": self.log, "regions": {str(k): v for k, v in sorted(self.regions.items())}}


# =====================================================================================================================
# 2. The replay (two SUT-R runs, the checker)
# =====================================================================================================================
def _times(candles: Any) -> List[int]:
    return [int(x) for x in SP._norm_ohlc(candles, "candles")["time"]]


def replay(candles: Any, skip: int, scenario: Mapping[str, Any], *, inputs: Optional[Mapping[str, Any]] = None,
           m05_j: Iterable[int] = ()) -> Dict[str, Any]:
    """The full run and ECR-1's later start at `skip` on the same candles, each with a DecisionRecorder. `m05_j`:
    later-chart bars j on which M05 groups are recorded (+- M05_MARGIN). Returns {"full", "later"} (checker dumps
    with the runs' own OHLC), {"dec": {"full", "later"}} (DecisionRecorder exports), skip, T0 (the later chart's
    first bar time) and the wall times."""
    s = int(skip)
    tms = _times(candles)
    if not 0 < s < len(tms):
        raise InputError(f"skip {s} outside (0, {len(tms)})")
    js = sorted({j + k for j in m05_j for k in range(-M05_MARGIN, M05_MARGIN + 1) if j + k >= 0})
    sc = dict(scenario)
    sc.pop("skip", None)
    # R-120 / DEV-65 name their bars and the carry-over reading (c) on the R-19 side hold that was in force then; the
    # R-142 hold's own phase cause is the checker's (R-148). A scenario that names m17_hold keeps its value.
    sc.setdefault("m17_hold", "r19")
    runs: Dict[str, Any] = {}
    dec: Dict[str, Any] = {}
    wall: Dict[str, float] = {}
    for name, sk, bars in (("full", None, [s + j for j in js]), ("later", s, js)):
        t0 = time.time()
        with DecisionRecorder(m05_bars=bars) as r:
            out = E.run(candles, sc, True, inputs=dict(inputs) if inputs else None, skip=sk)
        wall[name] = round(time.time() - t0, 2)
        runs[name] = SP.sutr_dump(E.dump_records(out), 0 if sk is None else sk, None, candles=candles)
        dec[name] = r.export()
    return {"tool": "r120_replay", "version": TOOL_VERSION, "skip": s, "T0": tms[s], "full": runs["full"],
            "later": runs["later"], "dec": dec, "wall_s": wall}


def check_pair(rp: Mapping[str, Any], file_rows: Optional[int] = None, **kw: Any) -> Dict[str, Any]:
    """tools/start_point_check on the replay's pair with every disagreement listed (details), rule dev56."""
    kw.setdefault("rule", "dev56")
    if "hold" in inspect.signature(SP.check).parameters:      # the checker's R-148 option
        kw.setdefault("hold", "r19")                          # `replay`'s default hold rule
    return SP.check(rp["full"], rp["later"], offset=int(rp["skip"]), details=10 ** 9, file_rows=file_rows, **kw)


# =====================================================================================================================
# 3. The R-120 readings
# =====================================================================================================================
def _rec(run: Mapping[str, Any], field: str, i: int) -> Any:
    v = run["records"].get(field)
    return None if v is None or not 0 <= i < len(v) else v[i]


def _tup(v: Any) -> Optional[Tuple[Any, ...]]:
    return None if v is None else tuple(v)


def sel_inputs(run: Mapping[str, Any], i: int, side: int) -> List[Dict[str, Any]]:
    """The R-93 selection inputs (T, C, K) of one side on run bar i, as dicts (kind, keyTk, formT, wS, state, price,
    src) with the slot name."""
    out = []
    for slot in SEL:
        t = _tup(_rec(run, f"r67{slot}{SIDE_SUFFIX[side]}", i))
        if t is None:
            continue
        d = dict(zip(SP.SEL_FIELDS, t[:len(SP.SEL_FIELDS)]))
        d["slot"] = slot
        out.append(d)
    return out


def _key(d: Mapping[str, Any]) -> Tuple[int, int, int]:
    return int(d["kind"]), int(d["keyTk"]), int(d["formT"])


def _start(o: Mapping[str, Any]) -> Optional[int]:
    """An object's start time for the pre-start test: wS (R-93), else formT (a kind without a window: OB, breaker,
    gap, an early chart swing; R-67 never types those P, here they only name a partner)."""
    ws = o.get("wS")
    return int(ws) if ws is not None else (None if o.get("formT") is None else int(o["formT"]))


def prestart(o: Mapping[str, Any], T0: int) -> bool:
    st = _start(o)
    return st is not None and st < int(T0)


def identity_prices(run: Mapping[str, Any], T0: int, lo: int = 0) -> Dict[str, Dict[Tuple[int, ...], Set[float]]]:
    """Every selection input formed at or after T0 (formT >= T0) on run bars >= lo, with the set of prices it held:
    by the M04 key (kind, keyTk, formT) and by RA5's probe identity (src, kind, formT)."""
    n = len(next(iter(run["records"].values())))
    by_key: Dict[Tuple[int, ...], Set[float]] = {}
    by_src: Dict[Tuple[int, ...], Set[float]] = {}
    for i in range(max(0, lo), n):
        for side in (1, -1):
            for d in sel_inputs(run, i, side):
                if d["formT"] is None or int(d["formT"]) < int(T0):
                    continue
                p = float(d["price"])
                by_key.setdefault(_key(d), set()).add(p)
                by_src.setdefault((int(d["src"]), int(d["kind"]), int(d["formT"])), set()).add(p)
    return {"key": by_key, "src": by_src}


def differing_identities(full: Mapping[str, Any], later: Mapping[str, Any], T0: int, d: int) -> Dict[str, Any]:
    """RA5 (b): identities formed at or after T0 seen in both runs whose price sets differ, per view; plus the counts
    seen in both and in one run only."""
    a, b = identity_prices(full, T0, lo=d), identity_prices(later, T0)
    out: Dict[str, Any] = {}
    for view in ("key", "src"):
        both = sorted(set(a[view]) & set(b[view]))
        diff = [{"identity": list(k), "full": sorted(a[view][k]), "later": sorted(b[view][k])}
                for k in both if a[view][k] != b[view][k]]
        out[view] = {"in_both": len(both), "full_only": len(set(a[view]) - set(b[view])),
                     "later_only": len(set(b[view]) - set(a[view])), "price_sets_differ": diff}
    return out


def _outcome(row: Mapping[str, Any]) -> Tuple[Any, ...]:
    """What an insert attempt did to the pool: a new object, an effectual merge into a key, or nothing (a merge that
    changed no field, R-4, or a refusal). Asymmetry is read on these effects only (notes/r120.md R120-5)."""
    if row["op"] == "create":
        return ("create",)
    if row["op"] == "merge" and row.get("effectual"):
        t = row["target"]
        return ("merge", t["kind"], t["keyTk"], t["formT"])
    return ("none",)


def asymmetric_decisions(dec_full: Mapping[str, Any], dec_later: Mapping[str, Any], T0: int,
                         skip: int) -> List[Dict[str, Any]]:
    """Entrants on bars at or after T0 whose M04 effect differs between the runs: a new object in one run only, an
    effectual merge into different keys, or an effect in one run where the other's attempt changed nothing (a no-op
    merge, a refusal, or no attempt: "absent"). Each row lists both runs' records and names the pre-start partners:
    the merge targets (effectual or not) with wS (else formT) < T0, from either run's record."""
    def index(log: Sequence[Mapping[str, Any]]) -> Dict[Tuple[Any, ...], List[Mapping[str, Any]]]:
        m: Dict[Tuple[Any, ...], List[Mapping[str, Any]]] = {}
        for r in log:
            if r["op"] not in ("create", "merge", "refused") or r["entrant"].get("kind") is None:
                continue
            if int(r["time"]) < int(T0):
                continue
            m.setdefault(_sig(r["entrant"]), []).append(r)
        return m
    fi, li = index(dec_full["log"]), index(dec_later["log"])
    rows = []
    for sig in sorted(set(fi) | set(li), key=lambda s: (s[4], s)):
        fo = [o for o in map(_outcome, fi.get(sig, [])) if o != ("none",)]
        lo_ = [o for o in map(_outcome, li.get(sig, [])) if o != ("none",)]
        if fo == lo_:
            continue
        partners = []
        for run, rs in (("full", fi.get(sig, [])), ("later", li.get(sig, []))):
            for r in rs:
                if r["op"] == "merge" and prestart(r["target"], T0):
                    partners.append({"run": run, **r["target"]})
        r0 = (fi.get(sig) or li.get(sig))[0]
        later_bar = li[sig][0]["bar"] if sig in li else (r0["bar"] - skip if sig in fi else None)
        rows.append({"time": sig[4], "j": later_bar, "entrant": dict(r0["entrant"]),
                     "full": [_brief(r) for r in fi.get(sig, [])] or ["absent"],
                     "later": [_brief(r) for r in li.get(sig, [])] or ["absent"],
                     "prestart_partners": partners})
    return rows


def _brief(r: Mapping[str, Any]) -> Dict[str, Any]:
    if r["op"] == "merge":
        return {"op": "merge", "target": r["target"], "after": r["after"], "effectual": r["effectual"],
                "outer": r["outer"]}
    if r["op"] == "create":
        return {"op": "create", "obj": r["obj"]}
    return {"op": "refused", "why": r.get("why")}


def _keys_of(row: Mapping[str, Any]) -> Set[Tuple[int, int, int]]:
    """Every M04 key an asymmetric-decision row touches: the entrant's and each merge target's (before)."""
    ks = set()
    e = row["entrant"]
    if e.get("kind") is not None:
        ks.add((int(e["kind"]), int(e["keyTk"]), int(e["formT"])))
    for side in ("full", "later"):
        for b in row[side]:
            if isinstance(b, dict) and b.get("op") == "merge":
                ks.add(_key(b["target"]))
            if isinstance(b, dict) and b.get("op") == "create":
                ks.add(_key(b["obj"]))
    return ks


def _side_of(v: Any) -> int:
    return SP.side_of(v)


def _carry_over(full: Mapping[str, Any], later: Mapping[str, Any], i: int, j: int) -> Optional[Dict[str, Any]]:
    """The carry-over reading of a "DOL side" disagreement on later bar j (full bar i): both targets agree on j, both
    runs' leadSide agree on j, and in each run one R-19 hold step (tools/start_point_check.hold_step) from that run's
    own exported state on j - 1 (DOL side, czCh, czChSide) with its leadSide and target presence on j reproduces its
    DOL side on j. Returns the reading, or None when any part fails."""
    if j < 1:
        return None
    for s in (1, -1):
        if not SP.same(_rec(full, TGT[s], i), _rec(later, TGT[s], j)):
            return None
    lf, ll = _side_of(_rec(full, "leadSide", i)), _side_of(_rec(later, "leadSide", j))
    if lf != ll:
        return None
    res = {}
    for name, run, b in (("full", full, i), ("later", later, j)):
        shown = _side_of(_rec(run, "dolSide", b - 1))
        k = SP.as_int(_rec(run, "czCh", b - 1)) or 0
        cs = _side_of(_rec(run, "czChSide", b - 1)) if "czChSide" in run["records"] else (
            _side_of(_rec(run, "leadSide", b - 1)) if k else 0)
        def has(s: int, run: Mapping[str, Any] = run, b: int = b) -> bool:
            return not SP.isna(_rec(run, TGT[s], b))
        if "engine" in run["records"] and SP.as_int(_rec(run, "engine", b)) != 1:
            want = shown
        else:
            want = SP.hold_step(shown, k, cs, _side_of(_rec(run, "leadSide", b)), has)[0]
        got = _side_of(_rec(run, "dolSide", b))
        if want != got:
            return None
        res[name] = {"dolSide": got, "prev": shown, "czCh_prev": k, "leadSide": _side_of(_rec(run, "leadSide", b))}
    holder = [n for n in ("full", "later") if res[n]["dolSide"] != res[n]["leadSide"]]
    res["holding_run"] = holder
    return res


def _series(report: Mapping[str, Any], field: str) -> Optional[Mapping[str, Any]]:
    outs = report.get("outputs", {})
    if field == SP.DOL_FIELD:
        return outs.get("dolSide", {}).get("series", {}).get(field)
    return outs.get("targets", {}).get("series", {}).get(field)


def bar_causes(report: Mapping[str, Any], field: str) -> Dict[int, Optional[str]]:
    """{later bar j: cause or None (unattributed)} over every disagreement of a series (check(details=...))."""
    s = _series(report, field)
    if s is None:
        raise InputError(f"the report has no series {field!r}")
    rows = s.get("disagreements")
    if rows is None or len(rows) < int(s.get("mismatches", 0)):
        raise InputError(f"series {field!r}: run the checker with details >= its mismatches (check_pair does)")
    return {int(r["j"]): r.get("attributed") for r in rows}


def classify_unattributed(report: Mapping[str, Any], full: Mapping[str, Any], later: Mapping[str, Any], T0: int,
                          d: int, asym: Sequence[Mapping[str, Any]],
                          diff: Mapping[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """Each unattributed disagreement of tgtUp, tgtDn and "DOL side" with its R-120 reading (attributes nothing):
      "indirect-P candidate": an asymmetric decision with a pre-start partner touches a selection input (formT >= T0)
          of either run on j or j - 1 on the bar's side ("DOL side": either side);
      "indirect-P candidate (no partner record)": such an input's price set differs (RA5 (b)) or an asymmetric
          decision touches it, but no record names a pre-start partner;
      "carry-over candidate": "DOL side" only, `_carry_over` holds (an indirect-P row whose carry-over also holds
          keeps the indirect-P reading and carries the carry-over record as "also_carry_over", so both are shown);
      "unexplained": none of these (the bar stays unattributed for any reason)."""
    diff_keys = {tuple(r["identity"]) for r in diff.get("key", {}).get("price_sets_differ", [])}
    by_key: Dict[Tuple[int, int, int], List[Mapping[str, Any]]] = {}
    for r in asym:
        for k in _keys_of(r):
            by_key.setdefault(k, []).append(r)
    out: Dict[str, List[Dict[str, Any]]] = {}
    for field in ("tgtUp", "tgtDn", SP.DOL_FIELD):
        if _series(report, field) is None:
            continue
        rows = []
        for j, cause in sorted(bar_causes(report, field).items()):
            if cause is not None:
                continue
            i = j + d
            sides = (FIELD_SIDE[field],) if field in FIELD_SIDE else (1, -1)
            inputs = []
            for s in sides:
                for b in (j, j - 1):
                    if b < 0:
                        continue
                    for run, bb, name in ((full, b + d, "full"), (later, b, "later")):
                        for x in sel_inputs(run, bb, s):
                            if x["formT"] is not None and int(x["formT"]) >= int(T0):
                                inputs.append({**x, "run": name, "j": b, "side": s})
            hits = []
            for x in inputs:
                for r in by_key.get(_key(x), []):
                    if r not in hits:
                        hits.append(r)
            partners = [p for r in hits for p in r["prestart_partners"]]
            touched = sorted({_key(x) for x in inputs if _key(x) in diff_keys or by_key.get(_key(x))})
            row: Dict[str, Any] = {"j": j}
            if partners:
                row["reading"] = "indirect-P candidate"
                row["partners"] = _uniq(partners)
                row["decisions"] = hits
            elif touched:
                row["reading"] = "indirect-P candidate (no partner record)"
                row["identities"] = [list(k) for k in touched]
                row["decisions"] = hits
            elif field == SP.DOL_FIELD and _carry_over(full, later, i, j) is not None:
                row["reading"] = "carry-over candidate"
                row["carry"] = _carry_over(full, later, i, j)
            else:
                row["reading"] = "unexplained"
            if field == SP.DOL_FIELD:
                if row["reading"].startswith("indirect-P"):
                    co = _carry_over(full, later, i, j)
                    if co is not None:
                        row["also_carry_over"] = co
                s_rep = _series(report, field)
                det = next((r.get("detail") for r in s_rep.get("disagreements", []) if int(r["j"]) == j), None)
                if det:
                    row["checker"] = det
            rows.append(row)
        out[field] = rows
    return out


def _uniq(xs: Sequence[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    seen, out = set(), []
    for x in xs:
        k = json.dumps(x, sort_keys=True)
        if k not in seen:
            seen.add(k)
            out.append(x)
    return out


def analyse(rp: Mapping[str, Any], report: Mapping[str, Any]) -> Dict[str, Any]:
    """The R-120 readings of one replay (section 3 of the module docstring)."""
    d, T0 = int(rp["skip"]), int(rp["T0"])
    diff = differing_identities(rp["full"], rp["later"], T0, d)
    asym = asymmetric_decisions(rp["dec"]["full"], rp["dec"]["later"], T0, d)
    cls = classify_unattributed(report, rp["full"], rp["later"], T0, d, asym, diff)
    counts = {f: {} for f in cls}
    for f, rows in cls.items():
        for r in rows:
            counts[f][r["reading"]] = counts[f].get(r["reading"], 0) + 1
    return {"T0": T0, "skip": d, "identities": diff, "asymmetric_decisions": asym, "unattributed": cls,
            "unattributed_counts": counts}


# =====================================================================================================================
# 4. The planted controls PC-EU1 / PC-EU2 and DEV-65's precondition
# =====================================================================================================================
def _shown_price(run: Mapping[str, Any], i: int) -> Tuple[int, Any]:
    s = _side_of(_rec(run, SP.DOL_FIELD, i))
    return s, (None if s == 0 else _rec(run, TGT[s], i))


def bar_status(report: Mapping[str, Any], full: Mapping[str, Any], later: Mapping[str, Any], d: int, field: str,
               j: int, _cache: Optional[Dict[str, Dict[int, Optional[str]]]] = None) -> str:
    """'agree', 'unattributed' or 'attributed:<cause>' for one series on later bar j. Field 'dolPrice' is the S11
    "DOL Price" plot R-106 removed: the shown side's target price. It disagrees where the shown prices differ; its
    status is "DOL side"'s where the sides differ, else the shown side's target's (notes/r120.md R120-2)."""
    cache = _cache if _cache is not None else {}

    def causes(f: str) -> Dict[int, Optional[str]]:
        if f not in cache:
            cache[f] = bar_causes(report, f)
        return cache[f]

    if field == "dolPrice":
        sF, pF = _shown_price(full, j + d)
        sL, pL = _shown_price(later, j)
        if sF == sL and SP.same(pF, pL):
            return "agree"
        f = SP.DOL_FIELD if sF != sL else TGT[sF]
    else:
        f = field
    cz = causes(f)
    if j not in cz:
        return "agree"
    return "unattributed" if cz[j] is None else "attributed:" + str(cz[j])


def evaluate_control(spec: Mapping[str, Any], report: Mapping[str, Any], full: Mapping[str, Any],
                     later: Mapping[str, Any], d: int, phase: str = "pre-ruling") -> Dict[str, Any]:
    """One planted control (DEV-65). Each item names a series, later bars j and what each must show: "unattributed"
    (pre-ruling) or {"cause_prefix": P} (post-ruling: attributed with a cause starting with P), or "agree".
    Verdict: NOT EXERCISED if a named bar agrees where a disagreement is expected (the case is not reproduced),
    else BEHAVES if every named bar shows what it must, else MISBEHAVES. Anything but BEHAVES blocks P6-S1."""
    cache: Dict[str, Dict[int, Optional[str]]] = {}
    items, ok_all, not_ex = [], True, False
    for it in spec["items"]:
        exp = it.get("expect", "unattributed")
        bars = []
        for j in it["j"]:
            st = bar_status(report, full, later, d, it["field"], int(j), cache)
            if exp == "agree":
                ok = st == "agree"
            elif st == "agree":
                ok, not_ex = False, True
            elif exp == "unattributed":
                ok = st == "unattributed"
            elif isinstance(exp, Mapping) and "cause_prefix" in exp:
                ok = st.startswith("attributed:" + str(exp["cause_prefix"]))
            else:
                raise InputError(f"{spec.get('id')}: unknown expect {exp!r}")
            ok_all &= ok
            bars.append({"j": int(j), "status": st, "ok": ok})
        items.append({"plot": it.get("plot"), "field": it["field"], "expect": exp, "bars": bars})
    verdict = "NOT EXERCISED" if not_ex else ("BEHAVES" if ok_all else "MISBEHAVES")
    un = {}
    for f in ("tgtUp", "tgtDn", SP.DOL_FIELD):
        if _series(report, f) is not None:
            if f not in cache:
                cache[f] = bar_causes(report, f)
            un[f] = sorted(j for j, c in cache[f].items() if c is None)
    return {"id": spec.get("id"), "phase": phase, "verdict": verdict, "blocks_p6s1": verdict != "BEHAVES",
            "items": items, "pair_unattributed_j": un}


def load_spec(path: Optional[str] = None) -> Dict[str, Any]:
    with open(path or CONTROLS_JSON, encoding="utf-8") as fh:
        spec = json.load(fh)
    if spec.get("phase") not in ("pre-ruling", "post-ruling"):
        raise InputError("spec phase must be 'pre-ruling' or 'post-ruling'")
    if spec["phase"] == "post-ruling" and not spec.get("ruling"):
        raise InputError("a post-ruling spec must name its ruling (DEV-65: 're-specified by the ruling's text')")
    ids = [c["id"] for c in spec.get("controls", [])]
    if sorted(ids) != ["PC-EU1", "PC-EU2"]:
        raise InputError(f"the spec must hold PC-EU1 and PC-EU2 (got {ids})")
    return spec


def control_by_id(spec: Mapping[str, Any], cid: str) -> Mapping[str, Any]:
    for c in spec["controls"]:
        if c["id"] == cid:
            return c
    raise InputError(f"no control {cid!r} in the spec")


def _items_sig(items: Iterable[Mapping[str, Any]]) -> List[Any]:
    """A control's items as (field, bars, expect), the part a ruling re-specifies (JSON-normalised for comparison).
    Takes spec items (with "j") or `evaluate_control` items (with "bars")."""
    return json.loads(json.dumps([[it.get("field"), [int(j) for j in (it["j"] if "j" in it else
                                                                     [b["j"] for b in it.get("bars", [])])],
                                   it.get("expect", "unattributed")] for it in items], sort_keys=True))


def _stale(cid: str, r: Mapping[str, Any], spec: Mapping[str, Any]) -> List[str]:
    """Why a result was not evaluated under `spec` for its control (empty: it was). A result from the pre-ruling
    spec, another ruling, other items, another file or another later start says nothing about the ruled control."""
    out = []
    ctl = r.get("control", {})
    if ctl.get("phase") != spec.get("phase") or r.get("ruling") != spec.get("ruling"):
        out.append(f"{cid}: evaluated under the {ctl.get('phase')} spec (ruling {r.get('ruling')}), not under this "
                   f"{spec.get('phase')} spec (ruling {spec.get('ruling')}): re-run `evaluate` on the kept replay")
    c = control_by_id(spec, cid)
    if _items_sig(ctl.get("items", [])) != _items_sig(c["items"]):
        out.append(f"{cid}: the result's control items differ from the spec's: re-run `evaluate` under this spec")
    data = (r.get("data") or {}).get("id")
    if data != c["pair"]["data"]:
        out.append(f"{cid}: replayed on {data!r}, the spec names {c['pair']['data']!r}")
    skip = (r.get("readings") or {}).get("skip")
    if skip is None or int(skip) != int(c["pair"]["skip"]):
        out.append(f"{cid}: later start +{skip}, the spec names +{c['pair']['skip']}")
    return out


def dev65_precondition(results: Mapping[str, Mapping[str, Any]], spec: Mapping[str, Any]) -> Dict[str, Any]:
    """DEV-65: no binding P6-S1 run is read until (1) both pairs are replayed with M04/M05 decision records and
    (2) the architect has ruled; after the ruling each control, re-specified by the ruling, must give its verdict.
    `results` = {control id: the `evaluate` output of its replay}. MET only when both replays exist, the spec is a
    post-ruling one, both results were evaluated under that same spec (phase, ruling, items) on the spec's file and
    later start, and both controls BEHAVE under it."""
    why = []
    for cid in ("PC-EU1", "PC-EU2"):
        r = results.get(cid)
        if r is None:
            why.append(f"{cid}: not replayed")
            continue
        why.extend(_stale(cid, r, spec))
        if r["control"]["verdict"] != "BEHAVES":
            why.append(f"{cid}: {r['control']['verdict']} under the {r['control']['phase']} spec")
    if spec.get("phase") != "post-ruling":
        why.append("no ruling: the architect has not ruled between a defect fix and a new cause (R-120)")
    return {"rule": "VALIDATION_PLAN DEV-65 (R-120, V-7)", "met": not why, "why_not": why,
            "ruling": spec.get("ruling"), "phase": spec.get("phase")}


def evaluate(rp: Mapping[str, Any], spec: Mapping[str, Any], cid: str, file_rows: Optional[int] = None,
             report: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """The checker report (unless given), the R-120 readings and the control verdict of one replay."""
    rep = report if report is not None else check_pair(rp, file_rows=file_rows)
    ana = analyse(rp, rep)
    ctl = evaluate_control(control_by_id(spec, cid), rep, rp["full"], rp["later"], int(rp["skip"]),
                           phase=spec["phase"])
    keep = {k: rep[k] for k in ("tool", "version", "rule_in_force", "params", "failed", "incomplete", "notes",
                                "verdict")}
    return {"tool": "r120_replay", "version": TOOL_VERSION, "control_id": cid, "control": ctl, "readings": ana,
            "checker": keep, "spec_phase": spec["phase"], "ruling": spec.get("ruling")}


# =====================================================================================================================
# 5. Command line
# =====================================================================================================================
def _is_plan_data(name: Any) -> bool:
    """True for a data-lab id ("SYM_TF" or [SYM, TF]) or a file under a data-lab directory (apex/validation/data or
    $APEX_DATA, which refcommon.load reads ids from; symlinks resolved): the plan datasets D1-D10 live there."""
    if isinstance(name, (list, tuple)):
        return True
    name = str(name)
    if os.path.isfile(name):
        p = os.path.realpath(name)
        dirs = {os.path.realpath(PLAN_DATA_DIR)}
        if os.environ.get("APEX_DATA"):
            dirs.add(os.path.realpath(os.environ["APEX_DATA"]))
        return any(p.startswith(d + os.sep) for d in dirs)
    return True


def _pair_plan_data(pair: Mapping[str, Any]) -> List[Any]:
    """The plan-data inputs a pair reads: its chart file and every lower-TF entry ("data" or "json")."""
    srcs = [pair["data"]] + [x.get("data") or x.get("json") for x in (pair.get("lower") or [])]
    return [s for s in srcs if s is not None and _is_plan_data(s)]


def _write(path: str, obj: Any) -> None:
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "wt", encoding="utf-8") as fh:
        json.dump(obj, fh, default=SP._jsonable)


def _read(path: str) -> Any:
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def summary(res: Mapping[str, Any]) -> str:
    c = res["control"]
    lines = [f"{res['control_id']}: {c['verdict']} ({c['phase']}; blocks P6-S1: {c['blocks_p6s1']})"]
    for it in c["items"]:
        lines.append(f"  {it['plot']} [{it['field']}] expect {it['expect']}: " +
                     ", ".join(f"j {b['j']} {b['status']}" for b in it["bars"]))
    a = res["readings"]
    for view in ("key", "src"):
        idn = a["identities"][view]
        lines.append(f"  identities (formT >= T0) by {view}: {idn['in_both']} in both, price sets differ "
                     f"{len(idn['price_sets_differ'])}; full only {idn['full_only']}, later only {idn['later_only']}")
    lines.append(f"  asymmetric M04 decisions after T0: {len(a['asymmetric_decisions'])}, with a pre-start partner: "
                 f"{sum(1 for r in a['asymmetric_decisions'] if r['prestart_partners'])}")
    for f, cnt in a["unattributed_counts"].items():
        lines.append(f"  unattributed {f}: {dict(sorted(cnt.items())) or 0}")
    lines.append(f"  checker verdict (descriptive here): {res['checker']['verdict']}")
    return "\n".join(lines)


def _cmd_plan(a: argparse.Namespace) -> int:
    spec = load_spec(a.spec)
    print(f"R-120 / DEV-65 replay plan (spec phase {spec['phase']}, ruling {spec.get('ruling')}); no data read")
    for c in spec["controls"]:
        p = c["pair"]
        print(f"- {c['id']}: data {p['data']} (symbol {p['symbol']}, tf {p['tf']}), later start +{p['skip']}, "
              f"lower {p['lower'] or 'none'}; source {p['source']}")
        for it in c["items"]:
            print(f"    {it['plot']} [{it['field']}] j {it['j']} expect {it['expect']}")
    print("Run in Phase 6 only: r120_replay.py run --pair PC-EU1 --pair PC-EU2 --out DIR --phase6")
    return 0


def _cmd_run(a: argparse.Namespace) -> int:
    spec = load_spec(a.spec)
    if not a.phase6:
        for cid in a.pair:
            p = control_by_id(spec, cid)["pair"]
            plan = _pair_plan_data(p)
            if plan:
                print(f"REFUSED: {cid} reads {plan} (VP D6). A full vs later-start SUT-R pair on plan data is "
                      f"P6-S1 / VP-R3 work (DEV-65 precondition); pass --phase6 only in Phase 6.", file=sys.stderr)
                return 2
    import refcommon as rc  # noqa: E402  (phase5/ref)
    os.makedirs(a.out, exist_ok=True)
    rc_all = 0
    for cid in a.pair:
        c = control_by_id(spec, cid)
        p = c["pair"]
        df = rc.load(p["data"])
        sc: Dict[str, Any] = {"symbol": p["symbol"], "tf": p["tf"]}
        if p.get("lower"):
            sc["lower"] = [dict(x) for x in p["lower"]]
        inputs = {"mode": a.mode} if a.mode else None
        js = [j for it in c["items"] for j in it["j"]]
        rp = replay(df, int(p["skip"]), sc, inputs=inputs, m05_j=js)
        rp["data"] = {"id": p["data"], "rows": len(df), "attrs": df.attrs.get("input")}
        rp["control_id"] = cid
        res = evaluate(rp, spec, cid, file_rows=len(df))
        res["data"] = rp["data"]
        res["wall_s"] = rp["wall_s"]
        _write(os.path.join(a.out, f"r120_{cid}.json"), res)
        if a.keep_runs:
            _write(os.path.join(a.out, f"r120_{cid}_replay.json.gz"), rp)
        print(summary(res))
        rc_all = max(rc_all, 1 if res["control"]["blocks_p6s1"] else 0)
    return rc_all


def _cmd_evaluate(a: argparse.Namespace) -> int:
    spec = load_spec(a.spec)
    rp = _read(a.replay)
    if "full" not in rp or "dec" not in rp:
        raise InputError(f"{a.replay}: not a replay file (r120_<id>_replay.json.gz from run --keep-runs)")
    cid = a.id or rp.get("control_id")
    if cid is None:
        raise InputError("pass --id PC-EU1 or PC-EU2")
    res = evaluate(rp, spec, cid, file_rows=(rp.get("data") or {}).get("rows"))
    res["data"] = rp.get("data")          # the replayed file's identity (dev65_precondition checks it)
    res["wall_s"] = rp.get("wall_s")
    if a.out:
        _write(a.out, res)
    print(summary(res))
    return 1 if res["control"]["blocks_p6s1"] else 0


def _cmd_precondition(a: argparse.Namespace) -> int:
    spec = load_spec(a.spec)
    results = {}
    for cid in ("PC-EU1", "PC-EU2"):
        p = os.path.join(a.dir, f"r120_{cid}.json")
        if os.path.isfile(p):
            results[cid] = _read(p)
    pre = dev65_precondition(results, spec)
    print(json.dumps(pre, indent=1))
    return 0 if pre["met"] else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="print the pairs and the controls (reads no data)")
    p.add_argument("--spec", default=None)
    p = sub.add_parser("run", help="replay pairs on SUT-R, check, read, evaluate the controls (Phase 6 only)")
    p.add_argument("--pair", action="append", required=True, choices=("PC-EU1", "PC-EU2"))
    p.add_argument("--out", required=True)
    p.add_argument("--spec", default=None)
    p.add_argument("--mode", default=None, choices=("FAST", "BALANCED"), help="default: SUT-R's input default")
    p.add_argument("--keep-runs", action="store_true", help="also write the replay (runs + decision records)")
    p.add_argument("--phase6", action="store_true", help="required on plan data (DEV-65: a Phase 6 run)")
    p = sub.add_parser("evaluate", help="re-evaluate a kept replay under a (ruled) spec")
    p.add_argument("replay")
    p.add_argument("--id", default=None, choices=("PC-EU1", "PC-EU2"))
    p.add_argument("--spec", default=None)
    p.add_argument("--out", default=None)
    p = sub.add_parser("precondition", help="DEV-65's precondition from a run directory")
    p.add_argument("dir")
    p.add_argument("--spec", default=None)
    a = ap.parse_args(argv)
    try:
        return {"plan": _cmd_plan, "run": _cmd_run, "evaluate": _cmd_evaluate,
                "precondition": _cmd_precondition}[a.cmd](a)
    except (InputError, SP.InputError, FileNotFoundError) as e:
        print(f"input error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
